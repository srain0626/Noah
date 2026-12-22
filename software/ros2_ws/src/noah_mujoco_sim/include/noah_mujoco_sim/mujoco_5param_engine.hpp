#pragma once

#include <algorithm>
#include <string>
#include <vector>

namespace noah_mujoco_sim {

inline constexpr double kDefaultPassiveKd = 0.35;
inline constexpr double kHipPeakTorqueNm = 3.85;
inline constexpr double kKneePeakTorqueNm = 5.49;

struct JointMitSlot {
    std::string name;
    double q = 0.0;
    double dq = 0.0;
    double tau_meas = 0.0;
    double vbus_voltage = 24.0;
    double mosfet_temp = 28.0;
    double fault_code = 0.0;

    // 5-parameter command interface (identical to noah_hardware)
    double p_des = 0.0;
    double v_des = 0.0;
    double t_ff = 0.0;
    double kp = 0.0;
    double kd = kDefaultPassiveKd;

    double tau_max = kHipPeakTorqueNm;
};

inline double torque_limit_for_joint(const std::string& joint_name) {
    return (joint_name.find("knee") != std::string::npos) ? kKneePeakTorqueNm : kHipPeakTorqueNm;
}

inline void init_bumpless(JointMitSlot& slot, double q_meas) {
    slot.q = q_meas;
    slot.p_des = q_meas;
    slot.v_des = 0.0;
    slot.t_ff = 0.0;
    slot.kp = 0.0;
    slot.kd = kDefaultPassiveKd;
    slot.tau_max = torque_limit_for_joint(slot.name);
}

// Joint-space 5-parameter MIT impedance evaluation (no duplicate 1.5:1 scaling)
inline double step_impedance_torque(JointMitSlot& slot) {
    const double raw = slot.kp * (slot.p_des - slot.q) + slot.kd * (slot.v_des - slot.dq) + slot.t_ff;
    slot.tau_meas = std::clamp(raw, -slot.tau_max, slot.tau_max);
    return slot.tau_meas;
}

inline std::vector<std::string> command_interface_names(const std::string& joint_name) {
    return {
        joint_name + "/position",
        joint_name + "/velocity",
        joint_name + "/effort",
        joint_name + "/stiffness",
        joint_name + "/damping",
    };
}

inline std::vector<std::string> state_interface_names(const std::string& joint_name) {
    return {
        joint_name + "/position",
        joint_name + "/velocity",
        joint_name + "/effort",
        joint_name + "/vbus_voltage",
        joint_name + "/mosfet_temp",
        joint_name + "/fault_code",
    };
}

}  // namespace noah_mujoco_sim
