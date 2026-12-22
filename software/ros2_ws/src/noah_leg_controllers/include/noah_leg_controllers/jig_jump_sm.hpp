#pragma once

#include <algorithm>
#include <cmath>

#include "noah_leg_controllers/noah_leg_kinematics.hpp"

namespace noah_leg_controllers {

enum class JumpState {
    kIdle,
    kPreload,
    kPush,
    kTuck,
    kLanded,
};

struct LegJointCommand {
    Vec3 q_des{};
    Vec3 dq_des{};
    Vec3 kp{};
    Vec3 kd{};
    Vec3 t_ff{};
};

class JigMotionSM {
public:
    explicit JigMotionSM(double side_sign = 1.0) : side_sign_(side_sign) {}

    LegJointCommand step_squat(double time_s, double cycle_period_s = 1.2) const {
        const double phase = (2.0 * kPi * time_s) / cycle_period_s;
        const double z_des = -0.195 - 0.045 * std::cos(phase);  // [-0.240, -0.150] m
        Vec3 q_des{};
        inverse_kinematics({0.0, side_sign_ * kHipOffsetD1M, z_des}, q_des, side_sign_);
        return {
            q_des,
            {0.0, 0.0, 0.0},
            {45.0, 45.0, 60.0},
            {1.2, 1.2, 1.5},
            {0.0, 0.0, 0.0},
        };
    }

    LegJointCommand step_drop_landing(double carriage_vz_m_s, bool foot_contact) {
        if (!landing_mode_ && (carriage_vz_m_s < -1.0 || foot_contact)) {
            landing_mode_ = true;
        }
        Vec3 q_des{};
        inverse_kinematics({0.0, side_sign_ * kHipOffsetD1M, -0.2263}, q_des, side_sign_);
        if (landing_mode_) {
            // Compliant high-damping shock absorption mode (low kp, high kd)
            return {q_des, {0.0, 0.0, 0.0}, {18.0, 18.0, 22.0}, {2.2, 2.2, 2.8}, {0.0, 0.0, 0.0}};
        }
        return {q_des, {0.0, 0.0, 0.0}, {30.0, 30.0, 35.0}, {0.8, 0.8, 1.0}, {0.0, 0.0, 0.0}};
    }

    void trigger_jump() {
        jump_state_ = JumpState::kPreload;
        state_timer_s_ = 0.0;
    }

    LegJointCommand step_jump(double dt_s, double carriage_vz_m_s, double foot_z_world_m) {
        state_timer_s_ += dt_s;
        Vec3 q_des{};
        switch (jump_state_) {
            case JumpState::kPreload:
                inverse_kinematics({0.0, side_sign_ * kHipOffsetD1M, -0.135}, q_des, side_sign_);
                if (state_timer_s_ >= 0.30) {
                    jump_state_ = JumpState::kPush;
                    state_timer_s_ = 0.0;
                }
                return {q_des, {0.0, 0.0, 0.0}, {45.0, 50.0, 65.0}, {1.2, 1.2, 1.5}, {0.0, 0.0, 0.0}};

            case JumpState::kPush:
                inverse_kinematics({0.0, side_sign_ * kHipOffsetD1M, -0.285}, q_des, side_sign_);
                if (foot_z_world_m > 0.02 || state_timer_s_ >= 0.22) {
                    jump_state_ = JumpState::kTuck;
                    state_timer_s_ = 0.0;
                }
                return {q_des, {0.0, 0.0, 0.0}, {60.0, 80.0, 95.0}, {0.6, 0.8, 1.0}, {0.0, 0.0, 0.0}};

            case JumpState::kTuck:
                inverse_kinematics({0.0, side_sign_ * kHipOffsetD1M, -0.180}, q_des, side_sign_);
                if (carriage_vz_m_s < -0.15 && foot_z_world_m <= 0.025) {
                    jump_state_ = JumpState::kLanded;
                    state_timer_s_ = 0.0;
                }
                return {q_des, {0.0, 0.0, 0.0}, {35.0, 35.0, 45.0}, {1.0, 1.0, 1.2}, {0.0, 0.0, 0.0}};

            case JumpState::kLanded:
            case JumpState::kIdle:
            default:
                inverse_kinematics({0.0, side_sign_ * kHipOffsetD1M, -0.2263}, q_des, side_sign_);
                return {q_des, {0.0, 0.0, 0.0}, {24.0, 28.0, 35.0}, {2.0, 2.2, 2.6}, {0.0, 0.0, 0.0}};
        }
    }

    JumpState jump_state() const { return jump_state_; }
    bool landing_mode_active() const { return landing_mode_; }

private:
    double side_sign_ = 1.0;
    bool landing_mode_ = false;
    JumpState jump_state_ = JumpState::kIdle;
    double state_timer_s_ = 0.0;
};

}  // namespace noah_leg_controllers
