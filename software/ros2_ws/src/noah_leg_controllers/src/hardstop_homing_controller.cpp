#include <array>
#include <string>
#include <vector>

#include "controller_interface/controller_interface.hpp"
#include "noah_leg_controllers/hardstop_homing_sm.hpp"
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

class HardstopHomingController : public controller_interface::ControllerInterface {
public:
    controller_interface::CallbackReturn on_init() override {
        try {
            auto_declare<std::string>("leg_prefix", "fl");
            auto_declare<double>("side_sign", 1.0);
            auto_declare<double>("torque_clamp_nm", 0.80);
            auto_declare<double>("creep_velocity_rad_s", 0.50);
            auto_declare<double>("velocity_lpf_cutoff_hz", 20.0);
            auto_declare<double>("stall_velocity_threshold_rad_s", 0.05);
            auto_declare<double>("stall_dwell_ms", 300.0);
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
        joint_names_ = make_leg_joint_names(prefix);

        HomingConfig hcfg{};
        hcfg.torque_clamp_nm = get_node()->get_parameter("torque_clamp_nm").as_double();
        hcfg.creep_vel_rad_s = get_node()->get_parameter("creep_velocity_rad_s").as_double();
        hcfg.lpf_cutoff_hz = get_node()->get_parameter("velocity_lpf_cutoff_hz").as_double();
        hcfg.stall_vel_thresh_rad_s =
            get_node()->get_parameter("stall_velocity_threshold_rad_s").as_double();
        hcfg.stall_dwell_s = get_node()->get_parameter("stall_dwell_ms").as_double() * 0.001;
        sm_ = HardstopHomingSM(side_sign, hcfg);
        return controller_interface::CallbackReturn::SUCCESS;
    }

    controller_interface::CallbackReturn on_activate(
        const rclcpp_lifecycle::State& /*previous_state*/) override {
        if (command_interfaces_.size() != 15u || state_interfaces_.size() != 9u) {
            return controller_interface::CallbackReturn::ERROR;
        }
        sm_.start();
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
        Vec3 q_raw{}, dq{}, tau{};
        for (size_t i = 0; i < 3; ++i) {
            q_raw[i] = state_interfaces_[i * 3u + 0].get_value();
            dq[i] = state_interfaces_[i * 3u + 1].get_value();
            tau[i] = state_interfaces_[i * 3u + 2].get_value();
        }
        const HomingCommand cmd = sm_.step(q_raw, dq, tau, period.seconds());
        for (size_t i = 0; i < 3; ++i) {
            const size_t base = i * 5u;
            command_interfaces_[base + 0].set_value(q_raw[i]);
            command_interfaces_[base + 1].set_value(cmd.disarmed ? 0.0 : cmd.v_des[i]);
            command_interfaces_[base + 2].set_value(cmd.disarmed ? 0.0 : cmd.t_ff[i]);
            command_interfaces_[base + 3].set_value(cmd.disarmed ? 0.0 : cmd.kp[i]);
            command_interfaces_[base + 4].set_value(cmd.disarmed ? 0.0 : cmd.kd[i]);
        }
        return controller_interface::return_type::OK;
    }

private:
    std::array<std::string, 3> joint_names_ = make_leg_joint_names("fl");
    HardstopHomingSM sm_{1.0};
};

}  // namespace noah_leg_controllers

PLUGINLIB_EXPORT_CLASS(
    noah_leg_controllers::HardstopHomingController, controller_interface::ControllerInterface)
