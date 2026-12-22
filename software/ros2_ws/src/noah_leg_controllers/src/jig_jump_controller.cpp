#include <array>
#include <string>
#include <vector>

#include "controller_interface/controller_interface.hpp"
#include "noah_leg_controllers/jig_jump_sm.hpp"
#include "pluginlib/class_list_macros.hpp"

namespace noah_leg_controllers {

namespace {
std::array<std::string, 3> make_leg_joint_names(const std::string& prefix) {
    return {
        prefix + "_hip_aa_joint",
        prefix + "_hip_fe_joint",
        prefix + "_knee_fe_joint",
    };
}
}  // namespace

class JigJumpController : public controller_interface::ControllerInterface {
public:
    controller_interface::CallbackReturn on_init() override {
        try {
            auto_declare<std::string>("leg_prefix", "fl");
            auto_declare<double>("side_sign", 1.0);
            auto_declare<int>("squat_cycles", 50);
            auto_declare<double>("drop_height_m", 0.10);
            auto_declare<double>("cycle_period_s", 1.2);
        } catch (...) {
            return controller_interface::CallbackReturn::ERROR;
        }
        return controller_interface::CallbackReturn::SUCCESS;
    }

    controller_interface::InterfaceConfiguration command_interface_configuration() const override {
        controller_interface::InterfaceConfiguration cfg;
        cfg.type = controller_interface::interface_configuration_type::INDIVIDUAL;
        for (const auto& jn : joint_names_) {
            cfg.names.push_back(jn + "/position");
            cfg.names.push_back(jn + "/velocity");
            cfg.names.push_back(jn + "/effort");
            cfg.names.push_back(jn + "/stiffness");
            cfg.names.push_back(jn + "/damping");
        }
        return cfg;
    }

    controller_interface::InterfaceConfiguration state_interface_configuration() const override {
        controller_interface::InterfaceConfiguration cfg;
        cfg.type = controller_interface::interface_configuration_type::INDIVIDUAL;
        for (const auto& jn : joint_names_) {
            cfg.names.push_back(jn + "/position");
            cfg.names.push_back(jn + "/velocity");
            cfg.names.push_back(jn + "/effort");
        }
        return cfg;
    }

    controller_interface::CallbackReturn on_configure(
        const rclcpp_lifecycle::State& /*previous_state*/) override {
        const auto prefix = get_node()->get_parameter("leg_prefix").as_string();
        const double side_sign = get_node()->get_parameter("side_sign").as_double();
        cycle_period_s_ = get_node()->get_parameter("cycle_period_s").as_double();
        joint_names_ = make_leg_joint_names(prefix);
        sm_ = JigMotionSM(side_sign);
        return controller_interface::CallbackReturn::SUCCESS;
    }

    controller_interface::CallbackReturn on_activate(
        const rclcpp_lifecycle::State& /*previous_state*/) override {
        if (command_interfaces_.size() != 15u || state_interfaces_.size() != 9u) {
            return controller_interface::CallbackReturn::ERROR;
        }
        elapsed_s_ = 0.0;
        return controller_interface::CallbackReturn::SUCCESS;
    }

    controller_interface::CallbackReturn on_deactivate(
        const rclcpp_lifecycle::State& /*previous_state*/) override {
        for (size_t i = 0; i < 3; ++i) {
            const size_t base = i * 5u;
            command_interfaces_[base + 0].set_value(state_interfaces_[i * 3u + 0].get_value());
            command_interfaces_[base + 1].set_value(0.0);
            command_interfaces_[base + 2].set_value(0.0);
            command_interfaces_[base + 3].set_value(0.0);
            command_interfaces_[base + 4].set_value(0.35);
        }
        return controller_interface::CallbackReturn::SUCCESS;
    }

    controller_interface::return_type update(
        const rclcpp::Time& /*time*/, const rclcpp::Duration& period) override {
        elapsed_s_ += period.seconds();
        const LegJointCommand cmd = sm_.step_squat(elapsed_s_, cycle_period_s_);
        for (size_t i = 0; i < 3; ++i) {
            const size_t base = i * 5u;
            command_interfaces_[base + 0].set_value(cmd.q_des[i]);
            command_interfaces_[base + 1].set_value(cmd.dq_des[i]);
            command_interfaces_[base + 2].set_value(cmd.t_ff[i]);
            command_interfaces_[base + 3].set_value(cmd.kp[i]);
            command_interfaces_[base + 4].set_value(cmd.kd[i]);
        }
        return controller_interface::return_type::OK;
    }

private:
    std::array<std::string, 3> joint_names_ = make_leg_joint_names("fl");
    JigMotionSM sm_{1.0};
    double elapsed_s_ = 0.0;
    double cycle_period_s_ = 1.2;
};

}  // namespace noah_leg_controllers

PLUGINLIB_EXPORT_CLASS(
    noah_leg_controllers::JigJumpController, controller_interface::ControllerInterface)
