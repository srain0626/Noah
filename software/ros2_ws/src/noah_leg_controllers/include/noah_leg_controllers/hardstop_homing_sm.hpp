#pragma once

#include <array>
#include <cmath>

#include "noah_leg_controllers/noah_leg_kinematics.hpp"

namespace noah_leg_controllers {

enum class HomingState {
    kIdle,
    kKneeFe,
    kHipFe,
    kHipAa,
    kDone,
    kFault,
};

struct HomingConfig {
    double torque_clamp_nm = 0.80;      // Hard abort if |tau_meas| > 0.80 Nm
    double creep_vel_rad_s = 0.50;      // Low-speed contact creep
    double lpf_cutoff_hz = 20.0;        // Velocity low-pass filter
    double stall_vel_thresh_rad_s = 0.05;
    double stall_dwell_s = 0.300;       // 300 ms sustained stall
    double creep_kd = 1.20;
    double creep_tau_cmd_max_nm = 0.65; // Safely below 0.80 Nm abort threshold
};

struct HomingCommand {
    std::array<double, 3> v_des{};
    std::array<double, 3> kp{};
    std::array<double, 3> kd{};
    std::array<double, 3> t_ff{};
    bool disarmed = false;
};

class HardstopHomingSM {
public:
    explicit HardstopHomingSM(double side_sign = 1.0, const HomingConfig& cfg = HomingConfig{})
        : side_sign_(side_sign), cfg_(cfg) {}

    void start() {
        state_ = HomingState::kKneeFe;
        dq_filt_ = {0.0, 0.0, 0.0};
        q_offset_ = {0.0, 0.0, 0.0};
        stall_timer_s_ = 0.0;
    }

    HomingCommand step(
        const Vec3& q_raw,
        const Vec3& dq,
        const Vec3& tau_meas,
        double dt_s) {
        HomingCommand cmd{};
        if (state_ == HomingState::kIdle || state_ == HomingState::kDone || state_ == HomingState::kFault) {
            cmd.disarmed = (state_ == HomingState::kFault);
            cmd.kd = (state_ == HomingState::kFault) ? Vec3{0.0, 0.0, 0.0} : Vec3{0.35, 0.35, 0.35};
            return cmd;
        }

        // First-order 20 Hz velocity LPF
        const double alpha = (2.0 * kPi * cfg_.lpf_cutoff_hz * dt_s) /
                             (1.0 + 2.0 * kPi * cfg_.lpf_cutoff_hz * dt_s);
        for (int i = 0; i < 3; ++i) {
            dq_filt_[i] += alpha * (dq[i] - dq_filt_[i]);
        }

        // Hard torque safety check
        for (int i = 0; i < 3; ++i) {
            if (std::fabs(tau_meas[i]) > cfg_.torque_clamp_nm) {
                state_ = HomingState::kFault;
                cmd.disarmed = true;
                return cmd;
            }
        }

        int active_idx = 2;
        double hardstop_rad = kKneeFeMinRad;  // -155 deg
        double dir = -1.0;
        if (state_ == HomingState::kHipFe) {
            active_idx = 1;
            hardstop_rad = kHipFeMinRad;  // -60 deg
            dir = -1.0;
        } else if (state_ == HomingState::kHipAa) {
            active_idx = 0;
            hardstop_rad = (side_sign_ >= 0.0) ? kHipAaMaxRad : kHipAaMinRad;  // L +45 / R -45 deg
            dir = (side_sign_ >= 0.0) ? 1.0 : -1.0;
        }

        cmd.kd = {0.35, 0.35, 0.35};
        cmd.v_des[active_idx] = dir * cfg_.creep_vel_rad_s;
        cmd.kd[active_idx] = cfg_.creep_kd;
        cmd.t_ff[active_idx] = dir * std::min(cfg_.creep_tau_cmd_max_nm, 0.35);

        if (std::fabs(dq_filt_[active_idx]) < cfg_.stall_vel_thresh_rad_s) {
            stall_timer_s_ += dt_s;
            if (stall_timer_s_ >= cfg_.stall_dwell_s) {
                q_offset_[active_idx] = hardstop_rad - q_raw[active_idx];
                stall_timer_s_ = 0.0;
                if (state_ == HomingState::kKneeFe) {
                    state_ = HomingState::kHipFe;
                } else if (state_ == HomingState::kHipFe) {
                    state_ = HomingState::kHipAa;
                } else {
                    state_ = HomingState::kDone;
                }
            }
        } else {
            stall_timer_s_ = 0.0;
        }

        return cmd;
    }

    HomingState state() const { return state_; }
    const Vec3& joint_offsets() const { return q_offset_; }

private:
    double side_sign_ = 1.0;
    HomingConfig cfg_{};
    HomingState state_ = HomingState::kIdle;
    Vec3 dq_filt_{};
    Vec3 q_offset_{};
    double stall_timer_s_ = 0.0;
};

}  // namespace noah_leg_controllers
