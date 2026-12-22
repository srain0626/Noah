"""Single-direction URDF -> MuJoCo MJCF converter for Noah (v2.4.0).

Automatically synchronizes geometry, mass, inertia, joint axes, limits, reflected rotor inertia
(`armature = 0.00137 / 0.00309 kg*m^2`), spherical foot contact (`R_foot = 0.014 m`), torque
motor actuators (`+-3.85 / +-5.49 Nm`), and sensors from `noah_description/urdf/generated/`.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import yaml

SIM_DIR = Path(__file__).resolve().parent
REPO_ROOT = SIM_DIR.parents[1]
PARAMS_PATH = REPO_ROOT / "contracts" / "system_params.yaml"
URDF_DIR = REPO_ROOT / "software" / "ros2_ws" / "src" / "noah_description" / "urdf" / "generated"


def _parse_vec(text: str, default: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> tuple[float, float, float]:
    vals = [float(v) for v in text.split()] if text else list(default)
    return (vals[0], vals[1], vals[2])


def _urdf_to_mjcf_tree(
    urdf_path: Path,
    params: dict,
    model_name: str,
    floating_base: bool,
    base_spawn_z: float,
    is_jig: bool,
) -> ET.ElementTree:
    urdf_root = ET.parse(urdf_path).getroot()
    inertia_cfg = params["actuator_qdd"]["inertia_estimate_kg_m2"]
    jcfg = params["joints_per_leg"]
    r_foot = float(params["geometry_m"]["foot_sphere_radius"])

    links = {l.attrib["name"]: l for l in urdf_root.findall("link")}
    children_by_parent: dict[str, list[ET.Element]] = {}
    has_parent: set[str] = set()
    for j in urdf_root.findall("joint"):
        p = j.find("parent").attrib["link"]
        c = j.find("child").attrib["link"]
        children_by_parent.setdefault(p, []).append(j)
        has_parent.add(c)
    root_links = [name for name in links if name not in has_parent]
    assert len(root_links) == 1, f"Expected single root link, got {root_links}"
    root_name = root_links[0]

    mj = ET.Element("mujoco", model=model_name)
    ET.SubElement(mj, "compiler", angle="radian", coordinate="local", inertiafromgeom="false")
    ET.SubElement(
        mj,
        "option",
        timestep="0.001",
        integrator="implicitfast",
        gravity="0 0 -9.81",
        iterations="50",
    )

    default = ET.SubElement(mj, "default")
    ET.SubElement(
        default,
        "geom",
        condim="3",
        friction="0.8 0.005 0.0001",
        solref="0.01 1.0",
        solimp="0.9 0.95 0.001",
    )

    worldbody = ET.SubElement(mj, "worldbody")
    ET.SubElement(worldbody, "light", name="sun", pos="0 0 3", dir="0 0 -1", diffuse="0.9 0.9 0.9")
    ET.SubElement(
        worldbody,
        "geom",
        name="ground",
        type="plane",
        size="5 5 0.1",
        rgba="0.85 0.87 0.90 1",
        contype="1",
        conaffinity="1",
    )

    actuated_joints: list[tuple[str, float]] = []

    def emit_link(parent_el: ET.Element, link_name: str, incoming_joint: ET.Element | None) -> None:
        link_el = links[link_name]
        pos_str = "0 0 0"
        euler_str = "0 0 0"
        if incoming_joint is not None:
            orig = incoming_joint.find("origin")
            if orig is not None:
                pos_str = orig.attrib.get("xyz", "0 0 0")
                euler_str = orig.attrib.get("rpy", "0 0 0")
        elif floating_base:
            pos_str = f"0 0 {base_spawn_z:.6f}"

        if incoming_joint is None and link_name == "world":
            for child_joint in children_by_parent.get(link_name, []):
                emit_link(parent_el, child_joint.find("child").attrib["link"], child_joint)
            return

        body_el = ET.SubElement(parent_el, "body", name=link_name, pos=pos_str, euler=euler_str)

        if incoming_joint is None and floating_base:
            ET.SubElement(body_el, "freejoint", name="floating_base")
            ET.SubElement(body_el, "site", name="imu_site", pos="0 0 0", size="0.01")
        elif incoming_joint is not None:
            jtype = incoming_joint.attrib["type"]
            jname = incoming_joint.attrib["name"]
            if jtype in ("revolute", "prismatic"):
                axis_el = incoming_joint.find("axis")
                axis_str = axis_el.attrib["xyz"] if axis_el is not None else "0 0 1"
                lim_el = incoming_joint.find("limit")
                dyn_el = incoming_joint.find("dynamics")
                mj_type = "hinge" if jtype == "revolute" else "slide"
                j_attrs = {
                    "name": jname,
                    "type": mj_type,
                    "axis": axis_str,
                    "damping": dyn_el.attrib.get("damping", "0.02") if dyn_el is not None else "0.02",
                }
                if lim_el is not None:
                    j_attrs["limited"] = "true"
                    j_attrs["range"] = f"{lim_el.attrib['lower']} {lim_el.attrib['upper']}"
                if "knee_fe" in jname:
                    j_attrs["armature"] = f"{float(inertia_cfg['reflected_armature_knee_10_5']):.5f}"
                    actuated_joints.append((jname, float(jcfg["knee_fe"]["peak_torque_nm"])))
                elif "hip_aa" in jname or "hip_fe" in jname:
                    j_attrs["armature"] = f"{float(inertia_cfg['reflected_armature_hip_7_0']):.5f}"
                    actuated_joints.append((jname, float(jcfg["hip_fe"]["peak_torque_nm"])))
                ET.SubElement(body_el, "joint", **j_attrs)

        # Inertial
        inert_el = link_el.find("inertial")
        if inert_el is not None:
            orig_i = inert_el.find("origin")
            m_el = inert_el.find("mass")
            in_el = inert_el.find("inertia")
            i_pos = orig_i.attrib.get("xyz", "0 0 0") if orig_i is not None else "0 0 0"
            mass = float(m_el.attrib["value"])
            diag = f"{in_el.attrib['ixx']} {in_el.attrib['iyy']} {in_el.attrib['izz']}"
            ET.SubElement(body_el, "inertial", pos=i_pos, mass=f"{mass:.6f}", diaginertia=diag)

        # Collision / Visual geoms
        for col_el in link_el.findall("collision"):
            g_el = col_el.find("geometry")
            if g_el is None or len(g_el) == 0:
                continue
            orig_c = col_el.find("origin")
            c_pos = orig_c.attrib.get("xyz", "0 0 0") if orig_c is not None else "0 0 0"
            c_euler = orig_c.attrib.get("rpy", "0 0 0") if orig_c is not None else "0 0 0"
            prim = g_el[0]
            attrs: dict[str, str] = {"name": f"{link_name}_geom", "pos": c_pos, "euler": c_euler}
            if prim.tag == "box":
                sx, sy, sz = _parse_vec(prim.attrib["size"])
                attrs["type"] = "box"
                attrs["size"] = f"{sx * 0.5:.6f} {sy * 0.5:.6f} {sz * 0.5:.6f}"
                attrs["rgba"] = "0.22 0.25 0.30 1"
                attrs["contype"] = "0" if "thigh" in link_name or "hip" in link_name or "calf" in link_name else "1"
                attrs["conaffinity"] = attrs["contype"]
            elif prim.tag == "cylinder":
                attrs["type"] = "cylinder"
                attrs["size"] = f"{float(prim.attrib['radius']):.6f} {float(prim.attrib['length']) * 0.5:.6f}"
                attrs["rgba"] = "0.28 0.32 0.38 1"
                attrs["contype"] = "0"
                attrs["conaffinity"] = "0"
            elif prim.tag == "sphere":
                attrs["type"] = "sphere"
                attrs["size"] = f"{r_foot:.6f}"
                attrs["rgba"] = "0.12 0.12 0.14 1"
                attrs["contype"] = "1"
                attrs["conaffinity"] = "1"
            else:
                continue
            ET.SubElement(body_el, "geom", **attrs)

        if link_name.endswith("_foot_link"):
            ET.SubElement(body_el, "site", name=f"{link_name}_site", pos="0 0 0", size="0.008")

        for child_joint in children_by_parent.get(link_name, []):
            emit_link(body_el, child_joint.find("child").attrib["link"], child_joint)

    emit_link(worldbody, root_name, None)

    actuator_el = ET.SubElement(mj, "actuator")
    for jname, tmax in actuated_joints:
        ET.SubElement(
            actuator_el,
            "motor",
            name=f"{jname}_motor",
            joint=jname,
            ctrllimited="true",
            ctrlrange=f"{-tmax:.4f} {tmax:.4f}",
        )

    sensor_el = ET.SubElement(mj, "sensor")
    if not is_jig:
        ET.SubElement(sensor_el, "gyro", name="imu_gyro", site="imu_site")
        ET.SubElement(sensor_el, "accelerometer", name="imu_accel", site="imu_site")
        ET.SubElement(sensor_el, "framequat", name="imu_quat", objtype="site", objname="imu_site")
    else:
        ET.SubElement(sensor_el, "jointpos", name="jig_height", joint="jig_vertical_joint")
        ET.SubElement(sensor_el, "jointvel", name="jig_vel", joint="jig_vertical_joint")

    # Add nominal standing keyframe (Knee = -90 deg, Hip_FE = +45 deg, Hip_AA = 0)
    keyframe_el = ET.SubElement(mj, "keyframe")
    if not is_jig:
        qpos = [0.0, 0.0, base_spawn_z, 1.0, 0.0, 0.0, 0.0] + [0.0, 0.785398, -1.570796] * 4
    else:
        qpos = [0.0, 0.0, 0.785398, -1.570796]
    ET.SubElement(keyframe_el, "key", name="stand", qpos=" ".join(f"{v:.6f}" for v in qpos))

    ET.indent(mj, space="  ")
    return ET.ElementTree(mj)


def convert_all() -> None:
    params = yaml.safe_load(PARAMS_PATH.read_text(encoding="utf-8"))
    stand_z = float(params["geometry_m"]["stand_height_nominal_kinematic"]) + float(
        params["geometry_m"]["foot_sphere_radius"]
    )

    jobs = [
        ("noah_none.urdf", "noah_twin.xml", "noah_quadruped_v24", True, stand_z, False),
        ("noah_single_leg_jig.urdf", "noah_single_leg_jig.xml", "noah_single_leg_jig_v24", False, 0.0, True),
    ]
    for urdf_name, mjcf_name, model_name, floating, spawn_z, is_jig in jobs:
        urdf_path = URDF_DIR / urdf_name
        out_path = SIM_DIR / mjcf_name
        tree = _urdf_to_mjcf_tree(urdf_path, params, model_name, floating, spawn_z, is_jig)
        tree.write(out_path, encoding="utf-8", xml_declaration=True)
        model = mujoco.MjModel.from_xml_path(str(out_path))
        total_mass = float(sum(model.body_mass))
        print(
            f"[OK] {mjcf_name:24s} | nq={model.nq:2d} nv={model.nv:2d} nu={model.nu:2d} | mass={total_mass:.3f} kg"
        )


if __name__ == "__main__":
    convert_all()
