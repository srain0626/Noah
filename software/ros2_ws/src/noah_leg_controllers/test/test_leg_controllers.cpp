#include <cassert>
#include <cmath>
#include <cstdio>
#include <random>

#include "noah_leg_controllers/hardstop_homing_sm.hpp"
#include "noah_leg_controllers/jig_jump_sm.hpp"
#include "noah_leg_controllers/noah_leg_kinematics.hpp"

using namespace noah_leg_controllers;

static double norm3(const Vec3& a, const Vec3& b) {
    const double dx = a[0] - b[0];
    const double dy = a[1] - b[1];
    const double dz = a[2] - b[2];
    return std::sqrt(dx * dx + dy * dy + dz * dz);
}

int main() {
    // 1. Canonical FK checkpoints (GUIDE_2C2 & system_params.yaml)
    const Vec3 p_zero_fl = forward_kinematics({0.0, 0.0, 0.0}, 1.0);
    assert(norm3(p_zero_fl, {0.0, 0.039, -0.320}) < 1e-6);
    const Vec3 p_stand_fl = forward_kinematics({0.0, 45.0 * kPi / 180.0, -90.0 * kPi / 180.0}, 1.0);
    assert(norm3(p_stand_fl, {0.0, 0.039, -0.226274}) < 1e-5);
    const Vec3 gnd_stand_fl = foot_ground_point({0.0, 45.0 * kPi / 180.0, -90.0 * kPi / 180.0}, 1.0);
    assert(std::fabs(gnd_stand_fl[2] + 0.240274) < 1e-5);

    // 2. 100 random ROM round-trip tests (FL & FR) < 1e-5 m
    std::mt19937 rng(42u);
    std::uniform_real_distribution<double> d_aa(kHipAaMinRad, kHipAaMaxRad);
    std::uniform_real_distribution<double> d_fe(kHipFeMinRad, kHipFeMaxRad);
    std::uniform_real_distribution<double> d_kf(kKneeFeMinRad, kKneeFeMaxRad);
    for (double side : {1.0, -1.0}) {
        for (int i = 0; i < 100; ++i) {
            const Vec3 q{d_aa(rng), d_fe(rng), d_kf(rng)};
            const Vec3 p = forward_kinematics(q, side);
            Vec3 q_sol{};
            const bool ok = inverse_kinematics(p, q_sol, side);
            assert(ok);
            const Vec3 p2 = forward_kinematics(q_sol, side);
            assert(norm3(p, p2) < 1e-5);
            // Exact joint-angle uniqueness holds on the downward half-space (z_sag < -0.01 m)
            const double z_sag = -kThighL1M * std::cos(q[1]) - kCalfL2M * std::cos(q[1] + q[2]);
            if (z_sag < -0.01) {
                assert(norm3(q, q_sol) < 1e-5);
            }

            // Analytical Jacobian vs central finite difference (< 1e-6)
            const Mat3 J = analytical_jacobian(q, side);
            constexpr double eps = 1e-6;
            for (int c = 0; c < 3; ++c) {
                Vec3 qp = q, qm = q;
                qp[c] += eps;
                qm[c] -= eps;
                const Vec3 pp = forward_kinematics(qp, side);
                const Vec3 pm = forward_kinematics(qm, side);
                for (int r = 0; r < 3; ++r) {
                    const double fd = (pp[r] - pm[r]) / (2.0 * eps);
                    assert(std::fabs(J[r][c] - fd) < 1e-6);
                }
            }
        }
    }

    // 3. Unreachable clamp returns false
    Vec3 q_far{};
    assert(!inverse_kinematics({0.0, 0.039, -1.0}, q_far, 1.0));

    // 4. Static equilibrium impedance test (p == p_des, dq == 0, f_ff == 0 -> tau == 0)
    const Vec3 q_eq{0.0, 45.0 * kPi / 180.0, -90.0 * kPi / 180.0};
    const Vec3 tau_eq = compute_cartesian_impedance_torque(
        q_eq, {0.0, 0.0, 0.0}, p_stand_fl, {0.0, 0.0, 0.0}, {100.0, 100.0, 100.0}, {2.0, 2.0, 2.0}, {0.0, 0.0, 0.0}, 1.0);
    assert(norm3(tau_eq, {0.0, 0.0, 0.0}) < 1e-9);

    // 5. Hardstop homing 10-trial repeatability <= +-0.5 deg & >0.80 Nm fault abort
    const Vec3 true_offset{0.12, -0.35, 0.48};
    for (int trial = 0; trial < 10; ++trial) {
        HardstopHomingSM sm(1.0);
        sm.start();
        Vec3 q_true{0.0, 0.2, -1.0};
        Vec3 dq{0.0, 0.0, 0.0};
        for (int step = 0; step < 30000; ++step) {
            Vec3 q_raw{q_true[0] - true_offset[0], q_true[1] - true_offset[1], q_true[2] - true_offset[2]};
            const auto cmd = sm.step(q_raw, dq, {0.2, 0.2, 0.2}, 0.001);
            if (sm.state() == HomingState::kDone) break;
            assert(sm.state() != HomingState::kFault);
            for (int i = 0; i < 3; ++i) {
                dq[i] = cmd.v_des[i];
                q_true[i] += dq[i] * 0.001;
            }
            if (q_true[2] <= kKneeFeMinRad) { q_true[2] = kKneeFeMinRad; dq[2] = 0.0; }
            if (q_true[1] <= kHipFeMinRad)  { q_true[1] = kHipFeMinRad;  dq[1] = 0.0; }
            if (q_true[0] >= kHipAaMaxRad)  { q_true[0] = kHipAaMaxRad;  dq[0] = 0.0; }
        }
        assert(sm.state() == HomingState::kDone);
        const double max_err_deg = std::max({
            std::fabs(sm.joint_offsets()[0] - true_offset[0]),
            std::fabs(sm.joint_offsets()[1] - true_offset[1]),
            std::fabs(sm.joint_offsets()[2] - true_offset[2]),
        }) * 180.0 / kPi;
        assert(max_err_deg <= 0.5);
    }

    HardstopHomingSM sm_fault(1.0);
    sm_fault.start();
    const auto fcmd = sm_fault.step({0.0, 0.0, 0.0}, {0.0, 0.0, 0.0}, {0.0, 0.0, 1.0}, 0.001);
    assert(sm_fault.state() == HomingState::kFault && fcmd.disarmed);

    // 6. Jig Squat / Drop / Jump state machines
    JigMotionSM jsm(1.0);
    const auto sq = jsm.step_squat(0.0);
    assert(sq.q_des[2] < -0.5);
    jsm.step_drop_landing(-1.4, false);
    assert(jsm.landing_mode_active());
    jsm.trigger_jump();
    assert(jsm.jump_state() == JumpState::kPreload);
    jsm.step_jump(0.31, 0.0, 0.0);
    assert(jsm.jump_state() == JumpState::kPush);
    jsm.step_jump(0.10, 0.8, 0.05);
    assert(jsm.jump_state() == JumpState::kTuck);
    jsm.step_jump(0.10, -0.5, 0.01);
    assert(jsm.jump_state() == JumpState::kLanded);

    std::printf("[PASS] test_leg_controllers (FK/IK 100-pt <1e-5, Jacobian, Homing 10x <=0.5deg, Fault >0.8Nm, Jump SM)\n");
    return 0;
}
