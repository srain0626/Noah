"""Pure-Python parametric URDF generator synchronized with contracts/system_params.yaml.

Generates standalone URDF files under urdf/generated/ without requiring ROS 2 xacro installed,
so CI, MuJoCo conversion, and non-ROS contributors always stay synchronized with v2.4.0 ICDs.
"""

from __future__ import annotations

import argparse
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

PKG_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG_ROOT.parents[3]
PARAMS_PATH = REPO_ROOT / "contracts" / "system_params.yaml"
GEN_DIR = PKG_ROOT / "urdf" / "generated"

BASE_LINK_MASS_KG = 1.703  # 5.595 - 4 * 0.973 = 1.703 kg (curb_weight_nominal_lipo exact match)
HIP_AA_MASS_KG = 0.400
THIGH_MASS_KG = 0.425
CALF_MASS_KG = 0.118
FOOT_MASS_KG = 0.030
ARM_5DOF_MASS_KG = 1.050
TURRET_MASS_KG = 0.450


def load_params() -> dict:
    return yaml.safe_load(PARAMS_PATH.read_text(encoding="utf-8"))


def _add_inertial(
    link: ET.Element,
    mass: float,
    xyz: tuple[float, float, float],
    diag_inertia: tuple[float, float, float],
) -> None:
    inertial = ET.SubElement(link, "inertial")
    ET.SubElement(inertial, "origin", xyz=f"{xyz[0]:.6f} {xyz[1]:.6f} {xyz[2]:.6f}", rpy="0 0 0")
    ET.SubElement(inertial, "mass", value=f"{mass:.6f}")
    ET.SubElement(
        inertial,
        "inertia",
        ixx=f"{diag_inertia[0]:.8f}",
        ixy="0",
        ixz="0",
        iyy=f"{diag_inertia[1]:.8f}",
        iyz="0",
        izz=f"{diag_inertia[2]:.8f}",
    )


def _add_leg(
    robot: ET.Element,
    params: dict,
    prefix: str,
    parent: str,
    x_hip: float,
    y_hip: float,
    side_sign: float,
) -> None:
    geom = params["geometry_m"]
    d1 = float(geom["hip_aa_to_thigh_offset_d1"])
    l1 = float(geom["thigh_length_l1"])
    l2 = float(geom["calf_length_l2"])
    r_foot = float(geom["foot_sphere_radius"])
    jcfg = params["joints_per_leg"]

    aa_lo, aa_hi = (math.radians(v) for v in jcfg["hip_aa"]["rom_deg"])
    fe_lo, fe_hi = (math.radians(v) for v in jcfg["hip_fe"]["rom_deg"])
    kf_lo, kf_hi = (math.radians(v) for v in jcfg["knee_fe"]["rom_deg"])

    # Hip AA (+X axis)
    j_aa = ET.SubElement(robot, "joint", name=f"{prefix}_hip_aa_joint", type="revolute")
    ET.SubElement(j_aa, "parent", link=parent)
    ET.SubElement(j_aa, "child", link=f"{prefix}_hip_aa_link")
    ET.SubElement(j_aa, "origin", xyz=f"{x_hip:.6f} {y_hip:.6f} 0.0", rpy="0 0 0")
    ET.SubElement(j_aa, "axis", xyz="1 0 0")
    ET.SubElement(
        j_aa,
        "limit",
        lower=f"{aa_lo:.6f}",
        upper=f"{aa_hi:.6f}",
        effort=f"{jcfg['hip_aa']['peak_torque_nm']:.4f}",
        velocity=f"{jcfg['hip_aa']['max_speed_rad_s']:.4f}",
    )
    ET.SubElement(j_aa, "dynamics", damping="0.02", friction="0.05")

    l_aa = ET.SubElement(robot, "link", name=f"{prefix}_hip_aa_link")
    _add_inertial(l_aa, HIP_AA_MASS_KG, (0.0, side_sign * 0.020, 0.0), (0.00045, 0.00045, 0.00038))
    vis_aa = ET.SubElement(l_aa, "visual")
    ET.SubElement(vis_aa, "origin", xyz=f"0.0 {side_sign * 0.0195:.6f} 0.0", rpy="1.570796 0 0")
    ET.SubElement(ET.SubElement(vis_aa, "geometry"), "cylinder", radius="0.0425", length="0.050")
    col_aa = ET.SubElement(l_aa, "collision")
    ET.SubElement(col_aa, "origin", xyz=f"0.0 {side_sign * 0.0195:.6f} 0.0", rpy="1.570796 0 0")
    ET.SubElement(ET.SubElement(col_aa, "geometry"), "cylinder", radius="0.0425", length="0.050")

    # Hip FE (+Y axis, offset d1 along Y)
    j_fe = ET.SubElement(robot, "joint", name=f"{prefix}_hip_fe_joint", type="revolute")
    ET.SubElement(j_fe, "parent", link=f"{prefix}_hip_aa_link")
    ET.SubElement(j_fe, "child", link=f"{prefix}_thigh_link")
    ET.SubElement(j_fe, "origin", xyz=f"0.0 {side_sign * d1:.6f} 0.0", rpy="0 0 0")
    ET.SubElement(j_fe, "axis", xyz="0 1 0")
    ET.SubElement(
        j_fe,
        "limit",
        lower=f"{fe_lo:.6f}",
        upper=f"{fe_hi:.6f}",
        effort=f"{jcfg['hip_fe']['peak_torque_nm']:.4f}",
        velocity=f"{jcfg['hip_fe']['max_speed_rad_s']:.4f}",
    )
    ET.SubElement(j_fe, "dynamics", damping="0.02", friction="0.05")

    l_th = ET.SubElement(robot, "link", name=f"{prefix}_thigh_link")
    _add_inertial(l_th, THIGH_MASS_KG, (0.0, 0.0, -l1 * 0.45), (0.00120, 0.00125, 0.00028))
    vis_th = ET.SubElement(l_th, "visual")
    ET.SubElement(vis_th, "origin", xyz=f"0.0 0.0 {-l1 * 0.5:.6f}", rpy="0 0 0")
    ET.SubElement(ET.SubElement(vis_th, "geometry"), "box", size=f"0.038 0.024 {l1:.6f}")
    col_th = ET.SubElement(l_th, "collision")
    ET.SubElement(col_th, "origin", xyz=f"0.0 0.0 {-l1 * 0.5:.6f}", rpy="0 0 0")
    ET.SubElement(ET.SubElement(col_th, "geometry"), "box", size=f"0.038 0.024 {l1:.6f}")

    # Knee FE (+Y axis, offset -L1 along Z)
    j_kf = ET.SubElement(robot, "joint", name=f"{prefix}_knee_fe_joint", type="revolute")
    ET.SubElement(j_kf, "parent", link=f"{prefix}_thigh_link")
    ET.SubElement(j_kf, "child", link=f"{prefix}_calf_link")
    ET.SubElement(j_kf, "origin", xyz=f"0.0 0.0 {-l1:.6f}", rpy="0 0 0")
    ET.SubElement(j_kf, "axis", xyz="0 1 0")
    ET.SubElement(
        j_kf,
        "limit",
        lower=f"{kf_lo:.6f}",
        upper=f"{kf_hi:.6f}",
        effort=f"{jcfg['knee_fe']['peak_torque_nm']:.4f}",
        velocity=f"{jcfg['knee_fe']['max_speed_rad_s']:.4f}",
    )
    ET.SubElement(j_kf, "dynamics", damping="0.02", friction="0.06")

    l_ca = ET.SubElement(robot, "link", name=f"{prefix}_calf_link")
    _add_inertial(l_ca, CALF_MASS_KG, (0.0, 0.0, -l2 * 0.48), (0.00032, 0.00033, 0.00004))
    vis_ca = ET.SubElement(l_ca, "visual")
    ET.SubElement(vis_ca, "origin", xyz=f"0.0 0.0 {-l2 * 0.5:.6f}", rpy="0 0 0")
    ET.SubElement(ET.SubElement(vis_ca, "geometry"), "cylinder", radius="0.011", length=f"{l2:.6f}")
    col_ca = ET.SubElement(l_ca, "collision")
    ET.SubElement(col_ca, "origin", xyz=f"0.0 0.0 {-l2 * 0.5:.6f}", rpy="0 0 0")
    ET.SubElement(ET.SubElement(col_ca, "geometry"), "cylinder", radius="0.011", length=f"{l2:.6f}")

    # Foot sphere (R_foot = 0.014 m)
    j_ft = ET.SubElement(robot, "joint", name=f"{prefix}_foot_fixed", type="fixed")
    ET.SubElement(j_ft, "parent", link=f"{prefix}_calf_link")
    ET.SubElement(j_ft, "child", link=f"{prefix}_foot_link")
    ET.SubElement(j_ft, "origin", xyz=f"0.0 0.0 {-l2:.6f}", rpy="0 0 0")

    l_ft = ET.SubElement(robot, "link", name=f"{prefix}_foot_link")
    _add_inertial(l_ft, FOOT_MASS_KG, (0.0, 0.0, 0.0), (0.0000024, 0.0000024, 0.0000024))
    vis_ft = ET.SubElement(l_ft, "visual")
    ET.SubElement(ET.SubElement(vis_ft, "geometry"), "sphere", radius=f"{r_foot:.6f}")
    col_ft = ET.SubElement(l_ft, "collision")
    ET.SubElement(ET.SubElement(col_ft, "geometry"), "sphere", radius=f"{r_foot:.6f}")


def build_quadruped_urdf(params: dict, payload: str) -> ET.ElementTree:
    geom = params["geometry_m"]
    mp = params["modport_v1"]
    hx = float(geom["body_length_hip_to_hip"]) * 0.5
    hy = float(geom["body_width_hip_aa"]) * 0.5

    robot = ET.Element("robot", name="noah")
    base = ET.SubElement(robot, "link", name="base_link")
    _add_inertial(base, BASE_LINK_MASS_KG, (0.0, 0.0, -0.010), (0.012, 0.032, 0.038))
    vis_b = ET.SubElement(base, "visual")
    ET.SubElement(ET.SubElement(vis_b, "geometry"), "box", size="0.408 0.140 0.088")
    col_b = ET.SubElement(base, "collision")
    ET.SubElement(ET.SubElement(col_b, "geometry"), "box", size="0.408 0.140 0.088")

    # Standard TF frames per icd_ros2_interfaces.md §3.1
    j_imu = ET.SubElement(robot, "joint", name="imu_joint", type="fixed")
    ET.SubElement(j_imu, "parent", link="base_link")
    ET.SubElement(j_imu, "child", link="imu_link")
    ET.SubElement(j_imu, "origin", xyz="0 0 0", rpy="0 0 0")
    ET.SubElement(robot, "link", name="imu_link")

    j_cam = ET.SubElement(robot, "joint", name="front_camera_joint", type="fixed")
    ET.SubElement(j_cam, "parent", link="base_link")
    ET.SubElement(j_cam, "child", link="front_camera_link")
    ET.SubElement(j_cam, "origin", xyz=f"{float(geom['front_camera_x']):.6f} 0.0 0.018000", rpy="0 0 0")
    ET.SubElement(robot, "link", name="front_camera_link")

    mp_xyz = mp["xyz_m"]
    j_mp = ET.SubElement(robot, "joint", name="mount_top_front_joint", type="fixed")
    ET.SubElement(j_mp, "parent", link="base_link")
    ET.SubElement(j_mp, "child", link="mount_top_front")
    ET.SubElement(j_mp, "origin", xyz=f"{mp_xyz[0]:.6f} {mp_xyz[1]:.6f} {mp_xyz[2]:.6f}", rpy="0 0 0")
    ET.SubElement(robot, "link", name="mount_top_front")

    for prefix, x, y, sgn in (
        ("fl", hx, hy, 1.0),
        ("fr", hx, -hy, -1.0),
        ("rl", -hx, hy, 1.0),
        ("rr", -hx, -hy, -1.0),
    ):
        _add_leg(robot, params, prefix, "base_link", x, y, sgn)

    if payload == "arm_5dof":
        ja = ET.SubElement(robot, "joint", name="arm_base_fixed", type="fixed")
        ET.SubElement(ja, "parent", link="mount_top_front")
        ET.SubElement(ja, "child", link="arm_base_link")
        ET.SubElement(ja, "origin", xyz="0 0 0.025", rpy="0 0 0")
        la = ET.SubElement(robot, "link", name="arm_base_link")
        _add_inertial(la, ARM_5DOF_MASS_KG, (0.02, 0.0, 0.09), (0.012, 0.014, 0.008))
        va = ET.SubElement(la, "visual")
        ET.SubElement(ET.SubElement(va, "geometry"), "box", size="0.080 0.080 0.180")
    elif payload == "turret":
        jt = ET.SubElement(robot, "joint", name="turret_base_fixed", type="fixed")
        ET.SubElement(jt, "parent", link="mount_top_front")
        ET.SubElement(jt, "child", link="turret_link")
        ET.SubElement(jt, "origin", xyz="0 0 0.030", rpy="0 0 0")
        lt = ET.SubElement(robot, "link", name="turret_link")
        _add_inertial(lt, TURRET_MASS_KG, (0.0, 0.0, 0.04), (0.0012, 0.0012, 0.0015))
        vt = ET.SubElement(lt, "visual")
        ET.SubElement(ET.SubElement(vt, "geometry"), "cylinder", radius="0.045", length="0.060")

    ET.indent(robot, space="  ")
    return ET.ElementTree(robot)


def build_single_leg_jig_urdf(params: dict, carriage_mass_kg: float = 2.500) -> ET.ElementTree:
    robot = ET.Element("robot", name="noah_single_leg_jig")
    ET.SubElement(robot, "link", name="world")
    jb = ET.SubElement(robot, "joint", name="jig_base_fixed", type="fixed")
    ET.SubElement(jb, "parent", link="world")
    ET.SubElement(jb, "child", link="jig_rail_link")
    ET.SubElement(jb, "origin", xyz="0.0 0.0 0.240300", rpy="0 0 0")
    ET.SubElement(robot, "link", name="jig_rail_link")

    jv = ET.SubElement(robot, "joint", name="jig_vertical_joint", type="prismatic")
    ET.SubElement(jv, "parent", link="jig_rail_link")
    ET.SubElement(jv, "child", link="jig_carriage_link")
    ET.SubElement(jv, "origin", xyz="0 0 0", rpy="0 0 0")
    ET.SubElement(jv, "axis", xyz="0 0 1")
    ET.SubElement(jv, "limit", lower="-0.180", upper="0.300", effort="0.0", velocity="5.0")
    ET.SubElement(jv, "dynamics", damping="0.2", friction="0.0")

    lc = ET.SubElement(robot, "link", name="jig_carriage_link")
    _add_inertial(lc, carriage_mass_kg, (0.0, 0.0, 0.0), (0.008, 0.008, 0.006))
    vc = ET.SubElement(lc, "visual")
    ET.SubElement(vc, "origin", xyz="-0.08 0 0", rpy="0 0 0")
    ET.SubElement(ET.SubElement(vc, "geometry"), "box", size="0.060 0.092 0.092")

    _add_leg(robot, params, "fl", "jig_carriage_link", 0.0, 0.0, 1.0)
    ET.indent(robot, space="  ")
    return ET.ElementTree(robot)


def total_urdf_mass(tree: ET.ElementTree) -> float:
    return sum(
        float(m.attrib["value"])
        for m in tree.getroot().findall(".//link/inertial/mass")
    )


def validate_tree(tree: ET.ElementTree, expected_joints: list[str], max_mass: float) -> None:
    root = tree.getroot()
    links = {l.attrib["name"] for l in root.findall("link")}
    joints = root.findall("joint")
    joint_names = [j.attrib["name"] for j in joints]
    for j in joints:
        p = j.find("parent").attrib["link"]
        c = j.find("child").attrib["link"]
        if p not in links or c not in links:
            raise ValueError(f"Joint {j.attrib['name']} references missing link ({p} -> {c})")
    for req in expected_joints:
        if req not in joint_names:
            raise ValueError(f"Missing required joint: {req}")
    mass = total_urdf_mass(tree)
    if mass > max_mass + 1e-6:
        raise ValueError(f"Total URDF mass {mass:.4f} kg exceeds limit {max_mass:.4f} kg")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate & validate Noah URDFs from system_params.yaml")
    parser.add_argument("--check", action="store_true", help="Verify generated URDF files without rewriting")
    args = parser.parse_args()

    params = load_params()
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    quad_joints = [
        f"{leg}_{j}_joint"
        for leg in ("fl", "fr", "rl", "rr")
        for j in ("hip_aa", "hip_fe", "knee_fe")
    ]
    jig_joints = ["jig_vertical_joint", "fl_hip_aa_joint", "fl_hip_fe_joint", "fl_knee_fe_joint"]

    targets = [
        ("noah_none.urdf", build_quadruped_urdf(params, "none"), quad_joints, params["mass_budget_kg"]["curb_weight_max"]),
        ("noah_arm_5dof.urdf", build_quadruped_urdf(params, "arm_5dof"), quad_joints + ["arm_base_fixed"], params["mass_budget_kg"]["gross_weight_dynamic_walk_max"]),
        ("noah_turret.urdf", build_quadruped_urdf(params, "turret"), quad_joints + ["turret_base_fixed"], params["mass_budget_kg"]["gross_weight_dynamic_walk_max"]),
        ("noah_single_leg_jig.urdf", build_single_leg_jig_urdf(params, 2.500), jig_joints, 4.00),
    ]

    for fname, tree, req_joints, max_mass in targets:
        out_path = GEN_DIR / fname
        validate_tree(tree, req_joints, float(max_mass))
        if not args.check:
            tree.write(out_path, encoding="utf-8", xml_declaration=True)
        elif not out_path.exists():
            raise FileNotFoundError(f"Generated URDF missing: {out_path}")
        print(f"[OK] {fname:26s} | mass={total_urdf_mass(tree):.3f} kg (<= {max_mass:.2f} kg)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
