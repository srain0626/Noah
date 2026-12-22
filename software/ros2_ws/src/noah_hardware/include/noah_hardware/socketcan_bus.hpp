#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "noah_hardware/mit_protocol.hpp"

namespace noah_hardware {

class ICanTransport {
public:
    virtual ~ICanTransport() = default;
    virtual bool open(const std::string& iface_name) = 0;
    virtual void close() = 0;
    virtual bool send_frame(const CanFrame& frame) = 0;
    virtual bool recv_frame(CanFrame& out) = 0;
};

// Linux SocketCAN AF_CAN non-blocking pipelined transport (stubbed cleanly on non-Linux hosts)
class SocketCanBus : public ICanTransport {
public:
    SocketCanBus() = default;
    ~SocketCanBus() override;

    bool open(const std::string& iface_name) override;
    void close() override;
    bool send_frame(const CanFrame& frame) override;
    bool recv_frame(CanFrame& out) override;

private:
    int fd_ = -1;
};

// Pipelined 3-axis burst TX -> drain RX cycle with 200 ms watchdog tracking (GUIDE_2B3)
class PipelinedCanBusRunner {
public:
    explicit PipelinedCanBusRunner(ICanTransport& transport) : transport_(transport) {}

    void burst_tx(const std::vector<JointEndpointState>& joints) {
        // 1) Burst TX for all joints on this bus first (0.684..0.828 ms for 3 axes @ 1 Mbps)
        for (const auto& j : joints) {
            const MitCommand board_cmd = scale_cmd_to_board(j.name, j.cmd);
            transport_.send_frame(encode_mit_cmd(j.node_id, board_cmd));
        }
    }

    void drain_rx(std::vector<JointEndpointState>& joints, uint32_t now_ms) {
        // 2) Drain all waiting RX frames and match by node_id
        CanFrame rx{};
        while (transport_.recv_frame(rx)) {
            if (rx.id < 0x100u || rx.id > 0x10Fu) {
                continue;
            }
            const MitState board_st = decode_mit_reply(rx.data);
            for (auto& j : joints) {
                if (j.node_id == board_st.node_id) {
                    j.state = scale_state_from_board(j.name, board_st);
                    j.last_rx_ms = now_ms;
                    j.rx_initialized = true;
                    j.passive_damp_active = false;
                    j.watchdog_tripped = false;
                    break;
                }
            }
        }

        // 3) Epoch-safe watchdog enforcement (>200 ms passive damp -> >200 ms fault latch)
        for (auto& j : joints) {
            if (!j.rx_initialized) {
                j.last_rx_ms = now_ms;
                j.rx_initialized = true;
                continue;
            }
            const uint32_t elapsed = now_ms - j.last_rx_ms;
            if (elapsed > kWatchdogTimeoutMs + kPassiveDampTimeoutMs) {
                j.passive_damp_active = false;
                j.watchdog_tripped = true;
                j.state.fault_nibble |= kFaultCanWatchdog;
            } else if (elapsed > kWatchdogTimeoutMs) {
                j.passive_damp_active = true;
                j.watchdog_tripped = false;
            }
        }
    }

    void run_cycle(std::vector<JointEndpointState>& joints, uint32_t now_ms) {
        burst_tx(joints);
        drain_rx(joints, now_ms);
    }

private:
    ICanTransport& transport_;
};

}  // namespace noah_hardware
