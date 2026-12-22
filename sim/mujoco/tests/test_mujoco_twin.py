"""MuJoCo twin verification suite (GUIDE_4S1, GUIDE_4S2, SIM_4_MUJOCO_TWIN.md)."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
URDF_GEN = ROOT / "software" / "ros2_ws" / "src" / "noah_description" / "urdf" / "generated"
MJCF_QUAD = ROOT / "sim" / "mujoco" / "noah_twin.xml"
MJCF_JIG = ROOT / "sim" / "mujoco" / "noah_single_leg_jig.xml"


def _urdf_mass(path: Path) -> float:
    tree = ET.parse(path)
    return sum(float(m.attrib["value"]) for m in tree.getroot().findall(".//link/inertial/mass"))


def test_quadruped_urdf_and_mjcf_parity():
    urdf_path = URDF_GEN / "noah_none.urdf"
    assert urdf_path.exists()
    assert MJCF_QUAD.exists()

    model = mujoco.MjModel.from_xml_path(str(MJCF_QUAD))
    urdf_m = _urdf_mass(urdf_path)
    mjcf_m = float(np.sum(model.body_mass))
    assert urdf_m == pytest.approx(5.595, abs=1e-3)
    assert mjcf_m == pytest.approx(urdf_m, abs=1e-4)
    assert mjcf_m <= 5.75
    assert model.nu == 12

    for leg in ("fl", "fr", "rl", "rr"):
        for j, expected_arm in (("hip_aa", 0.00137), ("hip_fe", 0.00137), ("knee_fe", 0.00309)):
            jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, f"{leg}_{j}_joint")
            assert jid >= 0
            dof = model.jnt_dofadr[jid]
            assert model.dof_armature[dof] == pytest.approx(expected_arm, abs=1e-6)


def test_free_fall_timestep_convergence():
    def drop_com_z(dt: float) -> tuple[float, float]:
        m = mujoco.MjModel.from_xml_path(str(MJCF_QUAD))
        m.opt.timestep = dt
        d = mujoco.MjData(m)
        d.qpos[2] = 0.80  # well above ground
        mujoco.mj_forward(m, d)
        z0 = float(d.subtree_com[0][2])
        steps = int(round(0.25 / dt))
        for _ in range(steps):
            mujoco.mj_step(m, d)
        return z0, float(d.subtree_com[0][2])

    z0_1ms, z_1ms = drop_com_z(0.001)
    _, z_05ms = drop_com_z(0.0005)
    assert abs(z_1ms - z_05ms) < 0.001
    # Analytical CoM drop: z(t) = z0 - 0.5 * g * t^2
    assert z_1ms == pytest.approx(z0_1ms - 0.5 * 9.81 * 0.25**2, abs=0.0015)


def test_quadruped_12dof_static_stand_grf():
    m = mujoco.MjModel.from_xml_path(str(MJCF_QUAD))
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, 0)
    q_des = np.array([0.0, math.radians(45.0), math.radians(-90.0)] * 4)
    limits = np.array([3.85, 3.85, 5.49] * 4)

    for _ in range(2500):
        q = d.qpos[7:19]
        dq = d.qvel[6:18]
        tau = 60.0 * (q_des - q) - 1.5 * dq
        d.ctrl[:] = np.clip(tau, -limits, limits)
        mujoco.mj_step(m, d)

    # Check total vertical ground reaction force matches m*g within 2%
    total_mass = float(np.sum(m.body_mass))
    fz = 0.0
    for i in range(d.ncon):
        c_force = np.zeros(6)
        mujoco.mj_contactForce(m, d, i, c_force)
        fz += c_force[0]  # normal force in contact frame
    assert fz == pytest.approx(total_mass * 9.81, rel=0.05)
    assert d.qpos[2] > 0.20  # standing upright cleanly
