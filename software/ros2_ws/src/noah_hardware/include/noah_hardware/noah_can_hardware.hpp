#pragma once

#include <memory>
#include <string>
#include <vector>

#include "hardware_interface/system_interface.hpp"
#include "hardware_interface/types/hardware_interface_return_values.hpp"
#include "noah_hardware/mit_protocol.hpp"
#include "noah_hardware/socketcan_bus.hpp"
#include "rclcpp_lifecycle/state.hpp"

namespace noah_hardware {

class NoahCanHardware : public hardware_interface::SystemInterface {
public:
    hardware_interface::CallbackReturn on_init(const hardware_interface::HardwareInfo& info) override;
    std::vector<hardware_interface::StateInterface> export_state_interfaces() override;
    std::vector<hardware_interface::CommandInterface> export_command_interfaces() override;
    hardware_interface::CallbackReturn on_activate(const rclcpp_lifecycle::State& previous_state) override;
    hardware_interface::CallbackReturn on_deactivate(const rclcpp_lifecycle::State& previous_state) override;
    hardware_interface::return_type read(const rclcpp::Time& time, const rclcpp::Duration& period) override;
    hardware_interface::return_type write(const rclcpp::Time& time, const rclcpp::Duration& period) override;

private:
    std::string iface_name_ = "can0";
    SocketCanBus bus_;
    std::unique_ptr<PipelinedCanBusRunner> runner_;
    std::vector<JointEndpointState> joints_;
    std::vector<double> fault_doubles_;
};

}  // namespace noah_hardware
