#include <cassert>
#include <cmath>
#include <cstdio>
#include <queue>
#include <string>
#include <vector>

#include "noah_hardware/mit_protocol.hpp"
#include "noah_hardware/socketcan_bus.hpp"

using namespace noah_hardware;

class LoopbackCanTransport : public ICanTransport {
public:
    bool open(const std::string&) override { return true; }
    void close() override {}

    bool send_frame(const CanFrame& f) override {
        tx_history.push_back(f);
        if (respond) {
            MitState st{};
            st.node_id = static_cast<uint8_t>(f.id & 0x0Fu);
            st.pos = 1.5;   // board space (for knee -> 1.0 rad host space)
            st.vel = 3.0;   // board space (for knee -> 2.0 rad/s host space)
            st.torque = 1.0;// board space (for knee -> 1.5 Nm host space)
            st.vbus_v = 24.0;
            st.temp_c = 25.0;
            rx_queue.push(encode_mit_reply(st));
        }
        return true;
    }

    bool recv_frame(CanFrame& out) override {
        if (rx_queue.empty()) {
            return false;
        }
        out = rx_queue.front();
        rx_queue.pop();
        return true;
    }

    bool respond = true;
    std::vector<CanFrame> tx_history;
    std::queue<CanFrame> rx_queue;
};

int main() {
    // 1. Bumpless initialization invariant (kp=0, kd=0.35, position=q_meas)
    const MitCommand init_cmd = make_bumpless_initial_cmd(0.42);
    assert(std::fabs(init_cmd.p_des - 0.42) < 1e-9);
    assert(init_cmd.kp == 0.0);
    assert(std::fabs(init_cmd.kd - 0.35) < 1e-9);
    assert(init_cmd.t_ff == 0.0);

    // 2. Knee 1.5:1 scaling invariant (GUIDE_2B2: kp=4.5 -> 2.0, pos 1.0 -> 1.5)
    MitCommand knee_host{1.0, 2.0, 4.5, 2.25, 3.0};
    MitCommand knee_board = scale_cmd_to_board("fl_knee_fe_joint", knee_host);
    assert(std::fabs(knee_board.p_des - 1.5) < 1e-6);
    assert(std::fabs(knee_board.v_des - 3.0) < 1e-6);
    assert(std::fabs(knee_board.kp - 2.0) < 1e-6);
    assert(std::fabs(knee_board.kd - 1.0) < 1e-6);
    assert(std::fabs(knee_board.t_ff - 2.0) < 1e-6);

    MitCommand hip_board = scale_cmd_to_board("fl_hip_fe_joint", knee_host);
    assert(std::fabs(hip_board.p_des - 1.0) < 1e-6);
    assert(std::fabs(hip_board.kp - 4.5) < 1e-6);

    MitState knee_st_board{3u, 0u, 1.5, 3.0, 1.0, 24.0, 25.0};
    MitState knee_st_host = scale_state_from_board("fl_knee_fe_joint", knee_st_board);
    assert(std::fabs(knee_st_host.pos - 1.0) < 1e-6);
    assert(std::fabs(knee_st_host.vel - 2.0) < 1e-6);
    assert(std::fabs(knee_st_host.torque - 1.5) < 1e-6);

    // 3. Health byte decoding (0x78 -> 24.0 V, 0x19 -> 25 degC)
    assert(std::fabs(unpack_vbus(0x78u) - 24.0) < 1e-6);
    assert(std::fabs(unpack_ntc(0x19u) - 25.0) < 1e-6);

    // 4. Pipelined 3-axis burst + watchdog trip after >400 ms silence
    LoopbackCanTransport tp;
    PipelinedCanBusRunner runner(tp);
    std::vector<JointEndpointState> leg = {
        {"fl_hip_aa_joint", 1u, make_bumpless_initial_cmd(0.0), {}, 0u, false, false},
        {"fl_hip_fe_joint", 2u, make_bumpless_initial_cmd(0.0), {}, 0u, false, false},
        {"fl_knee_fe_joint", 3u, make_bumpless_initial_cmd(0.0), {}, 0u, false, false},
    };
    runner.run_cycle(leg, 100u);
    assert(tp.tx_history.size() == 3u);
    assert(std::fabs(leg[2].state.pos - 1.0) < 1e-3);
    assert(std::fabs(leg[2].state.vbus_v - 24.0) < 0.25);

    tp.respond = false;
    runner.run_cycle(leg, 350u);  // 250 ms silence -> passive damp
    assert(leg[0].passive_damp_active && !leg[0].watchdog_tripped);
    runner.run_cycle(leg, 550u);  // 450 ms silence -> watchdog fault latched
    assert(leg[0].watchdog_tripped && (leg[0].state.fault_nibble & kFaultCanWatchdog) != 0);

    // 5. Epoch-safe watchdog initialization (large non-zero now_ms on cycle 1 before RX arrives)
    LoopbackCanTransport tp_epoch;
    tp_epoch.respond = false;
    PipelinedCanBusRunner runner_epoch(tp_epoch);
    std::vector<JointEndpointState> epoch_leg = {
        {"fl_hip_aa_joint", 1u, make_bumpless_initial_cmd(0.0), {}, 0u, false, false, false},
    };
    const uint32_t t0 = 1700000000u;
    runner_epoch.drain_rx(epoch_leg, t0);
    assert(!epoch_leg[0].passive_damp_active && !epoch_leg[0].watchdog_tripped);
    assert(epoch_leg[0].rx_initialized && epoch_leg[0].last_rx_ms == t0);
    runner_epoch.drain_rx(epoch_leg, t0 + 250u);  // 250 ms silence -> passive damp
    assert(epoch_leg[0].passive_damp_active && !epoch_leg[0].watchdog_tripped);
    runner_epoch.drain_rx(epoch_leg, t0 + 450u);  // 450 ms silence -> watchdog tripped
    assert(epoch_leg[0].watchdog_tripped && (epoch_leg[0].state.fault_nibble & kFaultCanWatchdog) != 0);

    std::printf("[PASS] test_noah_hardware (bumpless, knee 1.5:1, health, 3-axis pipeline, epoch-safe watchdog)\n");
    return 0;
}
