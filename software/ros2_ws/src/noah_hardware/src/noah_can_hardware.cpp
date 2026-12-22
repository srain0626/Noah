#include "noah_hardware/noah_can_hardware.hpp"

#include <cstdint>
#include <string>

#include "pluginlib/class_list_macros.hpp"

namespace noah_hardware {

hardware_interface::CallbackReturn NoahCanHardware::on_init(
    const hardware_interface::HardwareInfo& info) {
    if (hardware_interface::SystemInterface::on_init(info) !=
        hardware_interface::CallbackReturn::SUCCESS) {
        return hardware_interface::CallbackReturn::ERROR;
    }

    auto it = info_.hardware_parameters.find("can_interface");
    if (it != info_.hardware_parameters.end()) {
        iface_name_ = it->second;
    }

    joints_.clear();
    for (const auto& j : info_.joints) {
        JointEndpointState ep{};
        ep.name = j.name;
        auto nid_it = j.parameters.find("node_id");
        ep.node_id = (nid_it != j.parameters.end())
            ? static_cast<uint8_t>(std::stoi(nid_it->second))
            : static_cast<uint8_t>(joints_.size() + 1u);
        ep.cmd = make_bumpless_initial_cmd(0.0);
        joints_.push_back(ep);
    }
    fault_doubles_.assign(joints_.size(), 0.0);
    runner_ = std::make_unique<PipelinedCanBusRunner>(bus_);
    return hardware_interface::CallbackReturn::SUCCESS;
}

std::vector<hardware_interface::StateInterface> NoahCanHardware::export_state_interfaces() {
    std::vector<hardware_interface::StateInterface> out;
    out.reserve(joints_.size() * 6);
    for (size_t i = 0; i < joints_.size(); ++i) {
        auto& j = joints_[i];
        out.emplace_back(j.name, "position", &j.state.pos);
        out.emplace_back(j.name, "velocity", &j.state.vel);
        out.emplace_back(j.name, "effort", &j.state.torque);
        out.emplace_back(j.name, "vbus_voltage", &j.state.vbus_v);
        out.emplace_back(j.name, "mosfet_temp", &j.state.temp_c);
        out.emplace_back(j.name, "fault_code", &fault_doubles_[i]);
    }
    return out;
}

std::vector<hardware_interface::CommandInterface> NoahCanHardware::export_command_interfaces() {
    std::vector<hardware_interface::CommandInterface> out;
    out.reserve(joints_.size() * 5);
    for (auto& j : joints_) {
        out.emplace_back(j.name, "position", &j.cmd.p_des);
        out.emplace_back(j.name, "velocity", &j.cmd.v_des);
        out.emplace_back(j.name, "effort", &j.cmd.t_ff);
        out.emplace_back(j.name, "stiffness", &j.cmd.kp);
        out.emplace_back(j.name, "damping", &j.cmd.kd);
    }
    return out;
}

hardware_interface::CallbackReturn NoahCanHardware::on_activate(
    const rclcpp_lifecycle::State& /*previous_state*/) {
    if (!bus_.open(iface_name_)) {
        return hardware_interface::CallbackReturn::ERROR;
    }
    // Bumpless initialization: arm (0xFC), capture any immediate reply, then hold q_meas with kp=0, kd=0.35
    for (auto& j : joints_) {
        bus_.send_frame(make_special_frame(j.node_id, SpecialFrame::kEnterMotorMode));
    }
    if (runner_) {
        runner_->drain_rx(joints_, 0u);
    }
    for (auto& j : joints_) {
        j.cmd = make_bumpless_initial_cmd(j.state.pos);
        j.rx_initialized = false;
    }
    return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::CallbackReturn NoahCanHardware::on_deactivate(
    const rclcpp_lifecycle::State& /*previous_state*/) {
    for (auto& j : joints_) {
        j.cmd.kp = 0.0;
        j.cmd.t_ff = 0.0;
        bus_.send_frame(make_special_frame(j.node_id, SpecialFrame::kExitMotorMode));
    }
    bus_.close();
    return hardware_interface::CallbackReturn::SUCCESS;
}

hardware_interface::return_type NoahCanHardware::read(
    const rclcpp::Time& time, const rclcpp::Duration& /*period*/) {
    const auto now_ms = static_cast<uint32_t>(time.nanoseconds() / 1000000LL);
    if (runner_) {
        runner_->drain_rx(joints_, now_ms);
    }
    for (size_t i = 0; i < joints_.size(); ++i) {
        fault_doubles_[i] = static_cast<double>(joints_[i].state.fault_nibble);
    }
    return hardware_interface::return_type::OK;
}

hardware_interface::return_type NoahCanHardware::write(
    const rclcpp::Time& /*time*/, const rclcpp::Duration& /*period*/) {
    if (runner_) {
        runner_->burst_tx(joints_);
    }
    return hardware_interface::return_type::OK;
}

}  // namespace noah_hardware

PLUGINLIB_EXPORT_CLASS(noah_hardware::NoahCanHardware, hardware_interface::SystemInterface)
