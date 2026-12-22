#include <cassert>
#include <cmath>
#include <cstdio>

#include "noah_hardware/mit_protocol.hpp"
#include "noah_mujoco_sim/mujoco_5param_engine.hpp"

int main() {
    // 1. Exact interface name parity with noah_hardware (GUIDE_4S3 DoD)
    const std::string joint = "fl_knee_fe_joint";
    assert(noah_mujoco_sim::command_interface_names(joint) ==
           noah_hardware::standard_interface_names(joint));
    assert(noah_mujoco_sim::state_interface_names(joint) ==
           noah_hardware::standard_state_interface_names(joint));

    // 2. Bumpless init & joint-space torque law + clamp (no duplicate 1.5:1 scaling)
    noah_mujoco_sim::JointMitSlot hip{"fl_hip_fe_joint"};
    noah_mujoco_sim::init_bumpless(hip, 0.25);
    assert(hip.kp == 0.0 && std::fabs(hip.kd - 0.35) < 1e-9);
    assert(std::fabs(noah_mujoco_sim::step_impedance_torque(hip)) < 1e-9);

    hip.kp = 50.0;
    hip.p_des = 0.27;  // error 0.02 rad -> 1.0 Nm
    assert(std::fabs(noah_mujoco_sim::step_impedance_torque(hip) - 1.0) < 1e-9);

    hip.p_des = 2.0;  // clamped to +-3.85 Nm
    assert(std::fabs(noah_mujoco_sim::step_impedance_torque(hip) - 3.85) < 1e-9);

    noah_mujoco_sim::JointMitSlot knee{"fl_knee_fe_joint"};
    noah_mujoco_sim::init_bumpless(knee, 0.0);
    knee.kp = 50.0;
    knee.p_des = -2.0;  // clamped to -5.49 Nm
    assert(std::fabs(noah_mujoco_sim::step_impedance_torque(knee) + 5.49) < 1e-9);

    std::printf("[PASS] test_mujoco_5param (interface parity, bumpless, joint-space clamp)\n");
    return 0;
}
