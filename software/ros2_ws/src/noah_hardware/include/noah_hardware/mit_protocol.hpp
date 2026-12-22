#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace noah_hardware {

inline constexpr double kPassiveDampDefaultKd = 0.35;
inline constexpr uint32_t kWatchdogTimeoutMs = 200u;
inline constexpr uint32_t kPassiveDampTimeoutMs = 200u;
inline constexpr double kKneeBeltRatio = 1.5;
inline constexpr double kKneeGainScale = kKneeBeltRatio * kKneeBeltRatio;  // 2.25
inline constexpr uint8_t kFaultCanWatchdog = 0x04u;

struct MITLimits {
    double p_min = -12.5;
    double p_max = 12.5;
    double v_min = -45.0;
    double v_max = 45.0;
    double kp_min = 0.0;
    double kp_max = 500.0;
    double kd_min = 0.0;
    double kd_max = 5.0;
    double t_min = -18.0;
    double t_max = 18.0;
};

enum class SpecialFrame : uint8_t {
    kNone = 0x00u,
    kEnterMotorMode = 0xFCu,
    kExitMotorMode = 0xFDu,
    kZeroPosition = 0xFEu,
    kClearFaults = 0xFBu,
};

struct MitCommand {
    double p_des = 0.0;
    double v_des = 0.0;
    double kp = 0.0;
    double kd = kPassiveDampDefaultKd;
    double t_ff = 0.0;
};

struct MitState {
    uint8_t node_id = 1u;
    uint8_t fault_nibble = 0u;
    double pos = 0.0;
    double vel = 0.0;
    double torque = 0.0;
    double vbus_v = 0.0;
    double temp_c = 0.0;
};

struct CanFrame {
    uint32_t id = 0u;
    uint8_t dlc = 8u;
    std::array<uint8_t, 8> data{};
};

inline uint32_t float_to_uint(double x, double x_min, double x_max, int bits) {
    const double clamped = std::clamp(x, x_min, x_max);
    const double span = x_max - x_min;
    const uint32_t max_int = (bits >= 32) ? 0xFFFFFFFFu : ((1u << bits) - 1u);
    const double scaled = ((clamped - x_min) * static_cast<double>(max_int)) / span;
    return static_cast<uint32_t>(scaled + 0.5) & max_int;
}

inline double uint_to_float(uint32_t x_int, double x_min, double x_max, int bits) {
    const uint32_t max_int = (bits >= 32) ? 0xFFFFFFFFu : ((1u << bits) - 1u);
    const double span = x_max - x_min;
    return (static_cast<double>(x_int & max_int) * span) / static_cast<double>(max_int) + x_min;
}

inline CanFrame make_special_frame(uint8_t node_id, SpecialFrame cmd) {
    CanFrame f{};
    f.id = static_cast<uint32_t>(node_id & 0x0Fu);
    f.dlc = 8u;
    f.data.fill(0xFFu);
    f.data[7] = static_cast<uint8_t>(cmd);
    return f;
}

inline SpecialFrame detect_special_frame(const std::array<uint8_t, 8>& data) {
    for (int i = 0; i < 7; ++i) {
        if (data[i] != 0xFFu) {
            return SpecialFrame::kNone;
        }
    }
    switch (data[7]) {
        case 0xFCu: return SpecialFrame::kEnterMotorMode;
        case 0xFDu: return SpecialFrame::kExitMotorMode;
        case 0xFEu: return SpecialFrame::kZeroPosition;
        case 0xFBu: return SpecialFrame::kClearFaults;
        default:    return SpecialFrame::kNone;
    }
}

inline CanFrame encode_mit_cmd(
    uint8_t node_id,
    const MitCommand& cmd,
    const MITLimits& lim = MITLimits{}) {
    const uint32_t p_int = float_to_uint(cmd.p_des, lim.p_min, lim.p_max, 16);
    const uint32_t v_int = float_to_uint(cmd.v_des, lim.v_min, lim.v_max, 12);
    const uint32_t kp_int = float_to_uint(cmd.kp, lim.kp_min, lim.kp_max, 12);
    const uint32_t kd_int = float_to_uint(cmd.kd, lim.kd_min, lim.kd_max, 12);
    const uint32_t t_int = float_to_uint(cmd.t_ff, lim.t_min, lim.t_max, 12);

    CanFrame f{};
    f.id = static_cast<uint32_t>(node_id & 0x0Fu);
    f.dlc = 8u;
    f.data[0] = static_cast<uint8_t>((p_int >> 8) & 0xFFu);
    f.data[1] = static_cast<uint8_t>(p_int & 0xFFu);
    f.data[2] = static_cast<uint8_t>((v_int >> 4) & 0xFFu);
    f.data[3] = static_cast<uint8_t>(((v_int & 0x0Fu) << 4) | ((kp_int >> 8) & 0x0Fu));
    f.data[4] = static_cast<uint8_t>(kp_int & 0xFFu);
    f.data[5] = static_cast<uint8_t>((kd_int >> 4) & 0xFFu);
    f.data[6] = static_cast<uint8_t>(((kd_int & 0x0Fu) << 4) | ((t_int >> 8) & 0x0Fu));
    f.data[7] = static_cast<uint8_t>(t_int & 0xFFu);
    return f;
}

inline MitCommand decode_mit_cmd(
    const std::array<uint8_t, 8>& data,
    const MITLimits& lim = MITLimits{}) {
    const uint32_t p_int = (static_cast<uint32_t>(data[0]) << 8) | data[1];
    const uint32_t v_int = (static_cast<uint32_t>(data[2]) << 4) | (data[3] >> 4);
    const uint32_t kp_int = (static_cast<uint32_t>(data[3] & 0x0Fu) << 8) | data[4];
    const uint32_t kd_int = (static_cast<uint32_t>(data[5]) << 4) | (data[6] >> 4);
    const uint32_t t_int = (static_cast<uint32_t>(data[6] & 0x0Fu) << 8) | data[7];

    MitCommand out{};
    out.p_des = uint_to_float(p_int, lim.p_min, lim.p_max, 16);
    out.v_des = uint_to_float(v_int, lim.v_min, lim.v_max, 12);
    out.kp = uint_to_float(kp_int, lim.kp_min, lim.kp_max, 12);
    out.kd = uint_to_float(kd_int, lim.kd_min, lim.kd_max, 12);
    out.t_ff = uint_to_float(t_int, lim.t_min, lim.t_max, 12);
    return out;
}

inline double unpack_vbus(uint8_t health_byte6) {
    return static_cast<double>(health_byte6) * 0.2;
}

inline double unpack_ntc(uint8_t health_byte7) {
    return static_cast<double>(health_byte7);
}

inline CanFrame encode_mit_reply(
    const MitState& st,
    const MITLimits& lim = MITLimits{}) {
    const uint32_t p_int = float_to_uint(st.pos, lim.p_min, lim.p_max, 16);
    const uint32_t v_int = float_to_uint(st.vel, lim.v_min, lim.v_max, 12);
    const uint32_t t_int = float_to_uint(st.torque, lim.t_min, lim.t_max, 12);

    CanFrame f{};
    f.id = 0x100u + static_cast<uint32_t>(st.node_id & 0x0Fu);
    f.dlc = 8u;
    f.data[0] = static_cast<uint8_t>(((st.fault_nibble & 0x0Fu) << 4) | (st.node_id & 0x0Fu));
    f.data[1] = static_cast<uint8_t>((p_int >> 8) & 0xFFu);
    f.data[2] = static_cast<uint8_t>(p_int & 0xFFu);
    f.data[3] = static_cast<uint8_t>((v_int >> 4) & 0xFFu);
    f.data[4] = static_cast<uint8_t>(((v_int & 0x0Fu) << 4) | ((t_int >> 8) & 0x0Fu));
    f.data[5] = static_cast<uint8_t>(t_int & 0xFFu);
    f.data[6] = static_cast<uint8_t>(std::clamp(st.vbus_v * 5.0, 0.0, 255.0) + 0.5);
    f.data[7] = static_cast<uint8_t>(std::clamp(st.temp_c, 0.0, 255.0) + 0.5);
    return f;
}

inline MitState decode_mit_reply(
    const std::array<uint8_t, 8>& data,
    const MITLimits& lim = MITLimits{}) {
    MitState st{};
    st.fault_nibble = static_cast<uint8_t>((data[0] >> 4) & 0x0Fu);
    st.node_id = static_cast<uint8_t>(data[0] & 0x0Fu);

    const uint32_t p_int = (static_cast<uint32_t>(data[1]) << 8) | data[2];
    const uint32_t v_int = (static_cast<uint32_t>(data[3]) << 4) | (data[4] >> 4);
    const uint32_t t_int = (static_cast<uint32_t>(data[4] & 0x0Fu) << 8) | data[5];

    st.pos = uint_to_float(p_int, lim.p_min, lim.p_max, 16);
    st.vel = uint_to_float(v_int, lim.v_min, lim.v_max, 12);
    st.torque = uint_to_float(t_int, lim.t_min, lim.t_max, 12);
    st.vbus_v = unpack_vbus(data[6]);
    st.temp_c = unpack_ntc(data[7]);
    return st;
}

inline bool is_knee_joint(const std::string& joint_name) {
    return joint_name.find("knee") != std::string::npos;
}

// Host (10.5:1) -> Board (7.0:1) conversion for knee joints only (per icd_electrical_can.md §4)
inline MitCommand scale_cmd_to_board(const std::string& joint_name, const MitCommand& host_cmd) {
    MitCommand board = host_cmd;
    if (is_knee_joint(joint_name)) {
        board.p_des *= kKneeBeltRatio;
        board.v_des *= kKneeBeltRatio;
        board.t_ff /= kKneeBeltRatio;
        board.kp /= kKneeGainScale;
        board.kd /= kKneeGainScale;
    }
    return board;
}

// Board (7.0:1) -> Host (10.5:1) conversion for knee joints only
inline MitState scale_state_from_board(const std::string& joint_name, const MitState& board_st) {
    MitState host = board_st;
    if (is_knee_joint(joint_name)) {
        host.pos /= kKneeBeltRatio;
        host.vel /= kKneeBeltRatio;
        host.torque *= kKneeBeltRatio;
    }
    return host;
}

inline MitCommand make_bumpless_initial_cmd(double q_meas_rad) {
    MitCommand cmd{};
    cmd.p_des = q_meas_rad;
    cmd.v_des = 0.0;
    cmd.kp = 0.0;
    cmd.kd = kPassiveDampDefaultKd;
    cmd.t_ff = 0.0;
    return cmd;
}

struct JointEndpointState {
    std::string name;
    uint8_t node_id = 1u;
    MitCommand cmd{};
    MitState state{};
    uint32_t last_rx_ms = 0u;
    bool watchdog_tripped = false;
    bool passive_damp_active = false;
    bool rx_initialized = false;
};

inline std::vector<std::string> standard_interface_names(const std::string& joint_name) {
    return {
        joint_name + "/position",
        joint_name + "/velocity",
        joint_name + "/effort",
        joint_name + "/stiffness",
        joint_name + "/damping",
    };
}

inline std::vector<std::string> standard_state_interface_names(const std::string& joint_name) {
    return {
        joint_name + "/position",
        joint_name + "/velocity",
        joint_name + "/effort",
        joint_name + "/vbus_voltage",
        joint_name + "/mosfet_temp",
        joint_name + "/fault_code",
    };
}

}  // namespace noah_hardware
