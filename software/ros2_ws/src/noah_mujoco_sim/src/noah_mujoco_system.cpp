#include "noah_mujoco_sim/noah_mujoco_system.hpp"

#include "pluginlib/class_list_macros.hpp"

namespace noah_mujoco_sim {

hardware_interface::CallbackReturn NoahMujocoSystem::on_init(
    const hardware_interface::HardwareInfo& info) {
    if (hardware_interface::SystemInterface::on_init(info) !=
        hardware_interface::CallbackReturn::SUCCESS) {
        return hardware_interface::CallbackReturn::ERROR;
    }

    slots_.clear();
    for (const auto& j : info_.joints) {
        JointMitSlot s{};
        s.name = j.name;
        init_bumpless(s, 0.0);
        slots_.push_back(s);
    }
    return hardware_interface::CallbackReturn::SUCCESS;
}

std::vector<hardware_interface::StateInterface> NoahMujocoSystem::export_state_interfaces() {
    std::vector<hardware_interface::StateInterface> out;
    out.reserve(slots_.size() * 6);
    for (auto& s : slots_) {
        out.emplace_back(s.name, "position", &s.q);
        out.emplace_back(s.name, "velocity", &s.dq);
        out.emplace_back(s.name, "effort", &s.tau_meas);
        out.emplace_back(s.name, "vbus_voltage", &s.vbus_voltage);
        out.emplace_back(s.name, "mosfet_temp", &s.mosfet_temp);
        out.emplace_back(s.name, "fault_code", &s.fault_code);
    }
    return out;
}

std::vector<hardware_interface::CommandInterface> NoahMujocoSystem::export_command_interfaces() {
    std::vector<hardware_interface::CommandInterface> out;
    out.reserve(slots_.size() * 5);
    for (auto& s : slots_) {
        out.emplace_back(s.name, "position", &s.p_des);
        out.emplace_back(s.name, "velocity", &s.v_des);
        out.emplace_back(s.name, "effort", &s.t_ff);
        out.emplace_back(s.name, "stiffness", &s.kp);
        out.emplace_back(s.name, "damping", &s.kd);
    }
    return out;
}

hardware_interface::CallbackReturn NoahMujocoSystem::on_activate(
    const rclcpp_lifecycle::State& /*previous_state*/) {
    for (auto& s : slots_) {
        init_bumpless(s, s.q);
    }
    return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::CallbackReturn NoahMujocoSystem::on_deactivate(
    const rclcpp_lifecycle::State& /*previous_state*/) {
    for (auto& s : slots_) {
        s.kp = 0.0;
        s.t_ff = 0.0;
    }
    return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::return_type NoahMujocoSystem::read(
    const rclcpp::Time& /*time*/, const rclcpp::Duration& /*period*/) {
    return hardware_interface::return_type::OK;
}

hardware_interface::return_type NoahMujocoSystem::write(
    const rclcpp::Time& /*time*/, const rclcpp::Duration& period) {
    const double dt = period.seconds();
    for (auto& s : slots_) {
        const double tau = step_impedance_torque(s);
        // Lightweight fallback integrator when run headless without an attached mjData hook
        const double j_eff = (s.name.find("knee") != std::string::npos) ? 0.008 : 0.005;
        const double acc = (tau - 0.02 * s.dq) / j_eff;
        s.dq += acc * dt;
        s.q += s.dq * dt;
    }
    return hardware_interface::return_type::OK;
}

}  // namespace noah_mujoco_sim

PLUGINLIB_EXPORT_CLASS(noah_mujoco_sim::NoahMujocoSystem, hardware_interface::SystemInterface)
