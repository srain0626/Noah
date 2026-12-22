"""Repository-wide ICD schema invariant & Markdown relative link verifier for Noah."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import yaml

ROOT = Path(__file__).resolve().parents[1]
PARAMS_PATH = ROOT / "contracts" / "system_params.yaml"

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
CODE_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


def verify_system_params() -> list[str]:
    errors: list[str] = []
    if not PARAMS_PATH.exists():
        return [f"Missing {PARAMS_PATH}"]
    data = yaml.safe_load(PARAMS_PATH.read_text(encoding="utf-8"))

    def expect(val: object, expected: object, label: str) -> None:
        if val != expected:
            errors.append(f"system_params {label}: expected {expected!r}, got {val!r}")

    expect(data.get("version"), "2.4.0", "version")
    mass = data.get("mass_budget_kg", {})
    if mass.get("curb_weight_max", 999) > 5.75:
        errors.append(f"curb_weight_max exceeds 5.75 kg: {mass.get('curb_weight_max')}")

    geom = data.get("geometry_m", {})
    expect(geom.get("hip_aa_to_thigh_offset_d1"), 0.039, "geometry_m.hip_aa_to_thigh_offset_d1")
    expect(geom.get("thigh_length_l1"), 0.160, "geometry_m.thigh_length_l1")
    expect(geom.get("calf_length_l2"), 0.160, "geometry_m.calf_length_l2")
    expect(geom.get("foot_sphere_radius"), 0.014, "geometry_m.foot_sphere_radius")

    joints = data.get("joints_per_leg", {})
    expect(joints.get("hip_aa", {}).get("gear_ratio"), 7.0, "joints_per_leg.hip_aa.gear_ratio")
    expect(joints.get("hip_fe", {}).get("gear_ratio"), 7.0, "joints_per_leg.hip_fe.gear_ratio")
    expect(joints.get("knee_fe", {}).get("gear_ratio"), 10.5, "joints_per_leg.knee_fe.gear_ratio")

    inertia = data.get("actuator_qdd", {}).get("inertia_estimate_kg_m2", {})
    expect(inertia.get("reflected_armature_hip_7_0"), 0.00137, "inertia.reflected_armature_hip_7_0")
    expect(inertia.get("reflected_armature_knee_10_5"), 0.00309, "inertia.reflected_armature_knee_10_5")

    buses = data.get("can_topology", {}).get("buses", {})
    node_ids: list[int] = []
    for bus_name in ("can0", "can1", "can2", "can3"):
        bus = buses.get(bus_name, {})
        for jname, jcfg in bus.get("joints", {}).items():
            nid = jcfg.get("node_id")
            if not isinstance(nid, int):
                errors.append(f"Invalid node_id for {jname}: {nid!r}")
                continue
            node_ids.append(nid)
            if jcfg.get("tx_id") != nid or jcfg.get("rx_id") != 0x100 + nid:
                errors.append(
                    f"CAN ID mismatch for {jname}: node={nid} tx={jcfg.get('tx_id')} rx={jcfg.get('rx_id')}"
                )
    if sorted(node_ids) != list(range(1, 13)):
        errors.append(f"Expected 12 leg CAN node IDs 1..12, got {sorted(node_ids)}")

    return errors


def list_markdown_files() -> list[Path]:
    try:
        res = subprocess.run(
            ["git", "ls-files", "*.md"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        paths = [
            ROOT / line.strip()
            for line in res.stdout.splitlines()
            if line.strip() and not line.strip().startswith("tools/cadlearning/")
        ]
        # Also include untracked new repo .md files under our work trees
        return [p for p in paths if p.exists()]
    except (subprocess.SubprocessError, OSError):
        return [
            p
            for p in ROOT.rglob("*.md")
            if "tools/cadlearning" not in p.as_posix() and ".venv" not in p.as_posix()
        ]


def verify_markdown_links() -> list[str]:
    errors: list[str] = []
    for md_path in list_markdown_files():
        text = md_path.read_text(encoding="utf-8", errors="replace")
        # Strip fenced code blocks to avoid example regex/markdown syntax
        stripped = INLINE_CODE_RE.sub("", CODE_FENCE_RE.sub("", text))
        for match in LINK_RE.finditer(stripped):
            raw_target = match.group(1).strip()
            if not raw_target or raw_target.startswith(("#", "http://", "https://", "mailto:", "file:")):
                continue
            # Drop optional link title ("path" "title")
            target = raw_target.split()[0].strip("<>")
            path_part = unquote(target.split("#", 1)[0])
            if not path_part:
                continue
            resolved = (md_path.parent / path_part).resolve()
            if not resolved.exists():
                rel = md_path.relative_to(ROOT).as_posix()
                errors.append(f"Broken link in {rel}: {raw_target} -> {resolved}")
    return errors


def main() -> int:
    param_errs = verify_system_params()
    link_errs = verify_markdown_links()
    all_errs = param_errs + link_errs
    if all_errs:
        for e in all_errs:
            print(f"[FAIL] {e}")
        print(f"Integrity verification failed: {len(param_errs)} param error(s), {len(link_errs)} link error(s).")
        return 1
    print(f"[PASS] system_params.yaml (v2.4.0) invariants OK; {len(list_markdown_files())} Markdown files link-checked (0 broken).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
