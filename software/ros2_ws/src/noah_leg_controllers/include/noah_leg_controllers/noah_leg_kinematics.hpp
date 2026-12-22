#pragma once

#include <algorithm>
#include <array>
#include <cmath>

namespace noah_leg_controllers {

inline constexpr double kPi = 3.14159265358979323846;
inline constexpr double kHipOffsetD1M = 0.039;
inline constexpr double kThighL1M = 0.160;
inline constexpr double kCalfL2M = 0.160;
inline constexpr double kFootRadiusM = 0.014;

inline constexpr double kHipAaMinRad = -45.0 * kPi / 180.0;
inline constexpr double kHipAaMaxRad =  45.0 * kPi / 180.0;
inline constexpr double kHipFeMinRad = -60.0 * kPi / 180.0;
inline constexpr double kHipFeMaxRad = 120.0 * kPi / 180.0;
inline constexpr double kKneeFeMinRad = -155.0 * kPi / 180.0;
inline constexpr double kKneeFeMaxRad =  -25.0 * kPi / 180.0;

inline constexpr double kHipPeakTorqueNm = 3.85;
inline constexpr double kKneePeakTorqueNm = 5.49;

using Vec3 = std::array<double, 3>;
using Mat3 = std::array<std::array<double, 3>, 3>;

inline Vec3 forward_kinematics(const Vec3& q, double side_sign = 1.0) {
    const double d = side_sign * kHipOffsetD1M;
    const double c1 = std::cos(q[0]);
    const double s1 = std::sin(q[0]);
    const double x_sag = -kThighL1M * std::sin(q[1]) - kCalfL2M * std::sin(q[1] + q[2]);
    const double z_sag = -kThighL1M * std::cos(q[1]) - kCalfL2M * std::cos(q[1] + q[2]);
    return {
        x_sag,
        d * c1 - z_sag * s1,
        d * s1 + z_sag * c1,
    };
}

inline Vec3 foot_ground_point(const Vec3& q, double side_sign = 1.0) {
    Vec3 p = forward_kinematics(q, side_sign);
    p[2] -= kFootRadiusM;
    return p;
}

inline Mat3 analytical_jacobian(const Vec3& q, double side_sign = 1.0) {
    const double d = side_sign * kHipOffsetD1M;
    const double c1 = std::cos(q[0]);
    const double s1 = std::sin(q[0]);
    const double q23 = q[1] + q[2];
    const double x_sag = -kThighL1M * std::sin(q[1]) - kCalfL2M * std::sin(q23);
    const double z_sag = -kThighL1M * std::cos(q[1]) - kCalfL2M * std::cos(q23);

    const double dx_dq2 = z_sag;
    const double dx_dq3 = -kCalfL2M * std::cos(q23);
    const double dzsag_dq2 = -x_sag;
    const double dzsag_dq3 = kCalfL2M * std::sin(q23);

    return {{
        {0.0, dx_dq2, dx_dq3},
        {-d * s1 - z_sag * c1, -s1 * dzsag_dq2, -s1 * dzsag_dq3},
        { d * c1 - z_sag * s1,  c1 * dzsag_dq2,  c1 * dzsag_dq3},
    }};
}

inline bool inverse_kinematics(const Vec3& p, Vec3& q_out, double side_sign = 1.0) {
    const double d = side_sign * kHipOffsetD1M;
    const double r_yz_sq = p[1] * p[1] + p[2] * p[2] - d * d;
    bool reachable = true;
    double r_yz = 0.0;
    if (r_yz_sq < 0.0) {
        reachable = false;
        r_yz = 0.0;
    } else {
        r_yz = std::sqrt(r_yz_sq);
    }

    auto solve_branch = [&](double z_sign, Vec3& cand, bool& in_rom) {
        const double q1_raw = std::atan2(p[2], p[1]) - std::atan2(z_sign * r_yz, d);
        const double q1 = std::atan2(std::sin(q1_raw), std::cos(q1_raw));
        const double c1 = std::cos(q1);
        const double s1 = std::sin(q1);
        const double z_sag = p[2] * c1 - p[1] * s1;

        const double rho_sq = p[0] * p[0] + z_sag * z_sag;
        const double cos_q3_raw =
            (rho_sq - kThighL1M * kThighL1M - kCalfL2M * kCalfL2M) / (2.0 * kThighL1M * kCalfL2M);
        bool branch_ok = reachable && (cos_q3_raw >= -1.0 && cos_q3_raw <= 1.0);
        const double cos_q3 = std::clamp(cos_q3_raw, -1.0, 1.0);
        // Always select negative knee flexion branch per icd_ros2_interfaces.md §1
        const double q3 = -std::acos(cos_q3);
        const double q2 = std::atan2(-p[0], -z_sag) -
                          std::atan2(kCalfL2M * std::sin(q3), kThighL1M + kCalfL2M * std::cos(q3));

        if (q1 < kHipAaMinRad - 1e-6 || q1 > kHipAaMaxRad + 1e-6 ||
            q2 < kHipFeMinRad - 1e-6 || q2 > kHipFeMaxRad + 1e-6 ||
            q3 < kKneeFeMinRad - 1e-6 || q3 > kKneeFeMaxRad + 1e-6) {
            branch_ok = false;
        }
        cand = {
            std::clamp(q1, kHipAaMinRad, kHipAaMaxRad),
            std::clamp(q2, kHipFeMinRad, kHipFeMaxRad),
            std::clamp(q3, kKneeFeMinRad, kKneeFeMaxRad),
        };
        in_rom = branch_ok;
    };

    Vec3 cand_down{}, cand_up{};
    bool ok_down = false, ok_up = false;
    solve_branch(-1.0, cand_down, ok_down);
    if (ok_down) {
        q_out = cand_down;
        return true;
    }
    solve_branch(1.0, cand_up, ok_up);
    if (ok_up) {
        q_out = cand_up;
        return true;
    }
    q_out = cand_down;
    return false;
}

inline Vec3 compute_cartesian_impedance_torque(
    const Vec3& q,
    const Vec3& dq,
    const Vec3& p_des,
    const Vec3& v_des,
    const Vec3& k_cart,
    const Vec3& d_cart,
    const Vec3& f_ff,
    double side_sign = 1.0) {
    const Vec3 p = forward_kinematics(q, side_sign);
    const Mat3 J = analytical_jacobian(q, side_sign);

    Vec3 v = {0.0, 0.0, 0.0};
    for (int r = 0; r < 3; ++r) {
        v[r] = J[r][0] * dq[0] + J[r][1] * dq[1] + J[r][2] * dq[2];
    }

    Vec3 f = {
        k_cart[0] * (p_des[0] - p[0]) + d_cart[0] * (v_des[0] - v[0]) + f_ff[0],
        k_cart[1] * (p_des[1] - p[1]) + d_cart[1] * (v_des[1] - v[1]) + f_ff[1],
        k_cart[2] * (p_des[2] - p[2]) + d_cart[2] * (v_des[2] - v[2]) + f_ff[2],
    };

    // tau = J^T * f with actuator peak torque clamps
    Vec3 tau = {0.0, 0.0, 0.0};
    for (int c = 0; c < 3; ++c) {
        tau[c] = J[0][c] * f[0] + J[1][c] * f[1] + J[2][c] * f[2];
    }
    tau[0] = std::clamp(tau[0], -kHipPeakTorqueNm, kHipPeakTorqueNm);
    tau[1] = std::clamp(tau[1], -kHipPeakTorqueNm, kHipPeakTorqueNm);
    tau[2] = std::clamp(tau[2], -kKneePeakTorqueNm, kKneePeakTorqueNm);
    return tau;
}

}  // namespace noah_leg_controllers
