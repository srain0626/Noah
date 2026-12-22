"""Cross-platform unit tests for noah_hardware's standalone vcan0..vcan4 mock daemon."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vcan_daemon import BUS_NODES, SPECIAL_CLEAR, SPECIAL_ENTER, SPECIAL_EXIT, SPECIAL_ZERO, MultiBusVcanDaemon, pack_mit_reply, unpack_mit_cmd


def test_all_5_buses_and_12_leg_nodes_respond():
    daemon = MultiBusVcanDaemon()
    for bus_idx, nodes in BUS_NODES.items():
        for nid in nodes:
            enter = bytes([0xFF] * 7 + [SPECIAL_ENTER])
            res = daemon.process_frame(bus_idx, nid, enter)
            assert res is not None
            rid, rdata = res
            assert rid == 0x100 + nid
            assert len(rdata) == 8
            assert (rdata[0] & 0x0F) == nid
            assert rdata[6] * 0.2 == pytest.approx(24.0, abs=0.2)
            assert rdata[7] == 25


def test_special_frames_and_command_response_integration():
    daemon = MultiBusVcanDaemon()
    daemon.process_frame(0, 1, bytes([0xFF] * 7 + [SPECIAL_ENTER]))
    # Golden MIT command matching 1.5 rad, -3.2 rad/s, kp=45, kd=1.25, t_ff=2.4
    cmd_bytes = bytes.fromhex("8F5C76E171400911")
    p_d, v_d, kp, kd, t_ff = unpack_mit_cmd(cmd_bytes)
    assert p_d == pytest.approx(1.5, abs=1e-3)
    assert kp == pytest.approx(45.0, abs=0.2)
    assert kd == pytest.approx(1.25, abs=0.01)

    for _ in range(500):
        res = daemon.process_frame(0, 1, cmd_bytes, dt=0.001)
    assert res is not None
    assert daemon.buses[0][1].q > 0.5

    daemon.process_frame(0, 1, bytes([0xFF] * 7 + [SPECIAL_ZERO]))
    assert daemon.buses[0][1].q == 0.0
    daemon.buses[0][1].fault = 0x05
    daemon.process_frame(0, 1, bytes([0xFF] * 7 + [SPECIAL_CLEAR]))
    assert daemon.buses[0][1].fault == 0
    daemon.process_frame(0, 1, bytes([0xFF] * 7 + [SPECIAL_EXIT]))
    assert not daemon.buses[0][1].armed
    assert pack_mit_reply(3, 5, 0.0, 0.0, 0.0, 24.0, 25)[6] == 120
