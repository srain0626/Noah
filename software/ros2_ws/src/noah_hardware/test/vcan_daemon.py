"""Standalone multi-bus vcan0..vcan4 mock responder daemon for noah_hardware CI.

Deliberately independent of software/leg_controller/ (per AGENTS.md starter-kit isolation).
Supports both Linux SocketCAN (`--backend socketcan`) and in-memory unit-test routing.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

BUS_NODES: dict[int, list[int]] = {
    0: [1, 2, 3],           # vcan0: FL
    1: [4, 5, 6],           # vcan1: FR
    2: [7, 8, 9],           # vcan2: RL
    3: [10, 11, 12],        # vcan3: RR
    4: list(range(1, 16)),  # vcan4: AUX ModPort (1..15)
}

SPECIAL_ENTER = 0xFC
SPECIAL_EXIT = 0xFD
SPECIAL_ZERO = 0xFE
SPECIAL_CLEAR = 0xFB


def float_to_uint(x: float, x_min: float, x_max: float, bits: int) -> int:
    x_c = max(x_min, min(x_max, x))
    max_int = (1 << bits) - 1
    return int(((x_c - x_min) * max_int) / (x_max - x_min) + 0.5) & max_int


def uint_to_float(x_int: int, x_min: float, x_max: float, bits: int) -> float:
    max_int = (1 << bits) - 1
    return (x_int & max_int) * (x_max - x_min) / max_int + x_min


def unpack_mit_cmd(data: bytes) -> tuple[float, float, float, float, float]:
    p_int = (data[0] << 8) | data[1]
    v_int = (data[2] << 4) | (data[3] >> 4)
    kp_int = ((data[3] & 0x0F) << 8) | data[4]
    kd_int = (data[5] << 4) | (data[6] >> 4)
    t_int = ((data[6] & 0x0F) << 8) | data[7]
    return (
        uint_to_float(p_int, -12.5, 12.5, 16),
        uint_to_float(v_int, -45.0, 45.0, 12),
        uint_to_float(kp_int, 0.0, 500.0, 12),
        uint_to_float(kd_int, 0.0, 5.0, 12),
        uint_to_float(t_int, -18.0, 18.0, 12),
    )


def pack_mit_reply(
    node_id: int,
    fault: int,
    q: float,
    dq: float,
    tau: float,
    vbus_v: float = 24.0,
    ntc_c: int = 25,
) -> bytes:
    p_i = float_to_uint(q, -12.5, 12.5, 16)
    v_i = float_to_uint(dq, -45.0, 45.0, 12)
    t_i = float_to_uint(tau, -18.0, 18.0, 12)
    b0 = ((fault & 0x0F) << 4) | (node_id & 0x0F)
    b6 = int(max(0.0, min(51.0, vbus_v)) / 0.2 + 0.5) & 0xFF
    b7 = int(max(0.0, min(255.0, ntc_c)) + 0.5) & 0xFF
    return bytes([
        b0,
        (p_i >> 8) & 0xFF,
        p_i & 0xFF,
        (v_i >> 4) & 0xFF,
        ((v_i & 0x0F) << 4) | ((t_i >> 8) & 0xFF & 0x0F),
        t_i & 0xFF,
        b6,
        b7,
    ])


@dataclass
class MockActuatorNode:
    node_id: int
    armed: bool = False
    fault: int = 0
    q: float = 0.0
    dq: float = 0.0
    tau: float = 0.0
    vbus_v: float = 24.0
    ntc_c: int = 25
    inertia: float = 0.008
    viscous: float = 0.02

    def handle_frame(self, arb_id: int, data: bytes, dt: float = 0.001) -> tuple[int, bytes] | None:
        if arb_id != (self.node_id & 0x0F) or len(data) != 8:
            return None
        if all(b == 0xFF for b in data[:7]):
            code = data[7]
            if code == SPECIAL_ENTER:
                self.armed = True
            elif code == SPECIAL_EXIT:
                self.armed = False
            elif code == SPECIAL_ZERO:
                self.q = 0.0
                self.dq = 0.0
            elif code == SPECIAL_CLEAR:
                self.fault = 0
        else:
            p_des, v_des, kp, kd, t_ff = unpack_mit_cmd(data)
            if self.armed:
                raw_tau = kp * (p_des - self.q) + kd * (v_des - self.dq) + t_ff
                self.tau = max(-3.85, min(3.85, raw_tau))
            else:
                self.tau = 0.0
            acc = (self.tau - self.viscous * self.dq) / self.inertia
            self.dq += acc * dt
            self.q += self.dq * dt
        return 0x100 + self.node_id, pack_mit_reply(
            self.node_id, self.fault, self.q, self.dq, self.tau, self.vbus_v, self.ntc_c
        )


class MultiBusVcanDaemon:
    def __init__(self) -> None:
        self.buses: dict[int, dict[int, MockActuatorNode]] = {
            bus_idx: {nid: MockActuatorNode(node_id=nid) for nid in nodes}
            for bus_idx, nodes in BUS_NODES.items()
        }

    def process_frame(self, bus_idx: int, arb_id: int, data: bytes, dt: float = 0.001) -> tuple[int, bytes] | None:
        node_map = self.buses.get(bus_idx)
        if node_map is None:
            return None
        node = node_map.get(arb_id & 0x0F)
        if node is None:
            return None
        return node.handle_frame(arb_id, data, dt=dt)


def main() -> int:
    parser = argparse.ArgumentParser(description="Noah multi-bus vcan0..vcan4 mock daemon")
    parser.add_argument("--buses", nargs="*", type=int, default=[0, 1, 2, 3, 4])
    args = parser.parse_args()

    import can  # type: ignore

    daemon = MultiBusVcanDaemon()
    sockets = {
        idx: can.interface.Bus(interface="socketcan", channel=f"vcan{idx}")
        for idx in args.buses
    }
    try:
        while True:
            for idx, bus in sockets.items():
                msg = bus.recv(timeout=0.001)
                if msg is None:
                    continue
                reply = daemon.process_frame(idx, msg.arbitration_id, bytes(msg.data))
                if reply is not None:
                    rid, rdata = reply
                    bus.send(can.Message(arbitration_id=rid, data=rdata, is_extended_id=False))
    except KeyboardInterrupt:
        return 0
    finally:
        for bus in sockets.values():
            bus.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
