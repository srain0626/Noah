"""Patch Rear_Pcb_Cover.step and actuator_asm_v24.step for Board1 v1.1 physical clearance.

Fixes two subtle interference points detected by 3D vertex classification against Noah_QDD_FOC_v1.1.obj:
1. Widens the 30° / 210° right-angle XT30PW(2+2)-M.G.B radial pockets from 15.0 mm to 16.8 mm
   (housing width is 15.89 mm; adds +0.455 mm clearance per side while keeping 7.6 mm to PCD Ø76 bolts).
2. Trims the 4× M3 PCB standoff boss outer diameter from Ø8.0 mm to Ø6.8 mm
   (preserves Ø4.0 mm heat-set insert bore with 1.4 mm wall while clearing D3 SS36 and SW2 pads).

Idempotent: subtracting the same cutting volumes again produces identical B-Rep geometry.

Usage:
  .venv/Scripts/python.exe cad/phase1b_actuator/scripts/patch_rear_pcb_cover_v11.py
  .venv/Scripts/python.exe cad/phase1b_actuator/scripts/patch_rear_pcb_cover_v11.py --verify-obj hardware/jlcpcb/Noah_QDD_FOC_v1.1.obj
"""

from __future__ import annotations

import argparse
import math
import zipfile
from pathlib import Path

import build123d as bd
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.gp import gp_Pnt

ROOT = Path(__file__).resolve().parents[3]
ACT_DIR = ROOT / "cad" / "phase1b_actuator"
COVER_PATH = ACT_DIR / "Rear_Pcb_Cover.step"
ASM_PATH = ACT_DIR / "actuator_asm_v24.step"
HOUSING_PATH = ACT_DIR / "motor_stator_housing.step"

STANDOFF_CENTERS_MM = [
    (12.92, 23.62),
    (-26.92, 0.62),
    (-12.92, -23.62),
    (26.92, -0.62),
]
# Exact rotated (+30 deg CCW) Board1 v1.1 mounting holes (±23, ±14) -> check against actual bosses
STANDOFF_BOSS_R_OUT_NEW = 3.40   # Ø6.8 mm outer diameter (wall = 1.40 mm around Ø4.0 mm bore)
STANDOFF_BOSS_R_TRIM_MAX = 4.20  # covers original Ø8.0 mm (+ margin)
XT30_POCKET_WIDTH_MM = 16.80     # widens 15.00 mm -> 16.80 mm
XT30_POCKET_R_IN = 24.0
XT30_POCKET_R_OUT = 43.5
Z_COVER_MAX = 11.5


def make_patched_cover(cover_solid: bd.Solid) -> bd.Solid:
    cur = cover_solid

    # 1. Widen 30° / 210° XT30PW radial pockets to 16.80 mm (Z = 0..11.5 mm)
    r_len = XT30_POCKET_R_OUT - XT30_POCKET_R_IN
    r_mid = 0.5 * (XT30_POCKET_R_IN + XT30_POCKET_R_OUT)
    for ang_deg in (30.0, 210.0):
        ang = math.radians(ang_deg)
        box = bd.Solid.make_box(r_len, XT30_POCKET_WIDTH_MM, Z_COVER_MAX + 0.4)
        box = box.translate((-r_len / 2.0, -XT30_POCKET_WIDTH_MM / 2.0, -0.2))
        box = box.translate((r_mid, 0.0, 0.0))
        box = box.rotate(bd.Axis.Z, ang_deg)
        cur = cur.cut(box)
        if hasattr(cur, "solids"):
            cur = cur.solids()[0]

    # 2. Trim 4× M3 standoff bosses from Ø8.0 mm to Ø6.8 mm (Z = 2.00..6.50 mm)
    for sx, sy in STANDOFF_CENTERS_MM:
        outer = bd.Solid.make_cylinder(STANDOFF_BOSS_R_TRIM_MAX, 4.70).translate((sx, sy, 1.95))
        inner = bd.Solid.make_cylinder(STANDOFF_BOSS_R_OUT_NEW, 4.90).translate((sx, sy, 1.85))
        ring = outer.cut(inner)
        if hasattr(ring, "solids"):
            ring = ring.solids()[0]
        cur = cur.cut(ring)
        if hasattr(cur, "solids"):
            cur = cur.solids()[0]

    # Ensure single valid manifold solid
    solids = cur.solids() if hasattr(cur, "solids") else [cur]
    if len(solids) != 1:
        raise RuntimeError(f"Expected 1 solid after patching Rear_Pcb_Cover, got {len(solids)}")
    out = solids[0]
    bb = out.bounding_box()
    assert abs(bb.size.X - 85.0) < 0.15, f"Unexpected cover X size: {bb.size.X}"
    assert abs(bb.size.Y - 85.0) < 0.15, f"Unexpected cover Y size: {bb.size.Y}"
    assert abs(bb.size.Z - 11.5) < 0.15, f"Unexpected cover Z size: {bb.size.Z}"
    return out


def verify_obj_clearance(obj_path: Path, cover_solid: bd.Solid, housing_solid: bd.Solid | None = None) -> int:
    with zipfile.ZipFile(obj_path, "r") as z:
        obj_name = next(n for n in z.namelist() if n.endswith(".obj"))
        verts = []
        for raw in z.open(obj_name):
            s = raw.decode("utf-8", errors="replace")
            if s.startswith("v "):
                ps = s.split()
                verts.append((float(ps[1]), float(ps[2]), float(ps[3])))
    v = np.array(verts)
    th = math.radians(30.0)
    c, s = math.cos(th), math.sin(th)
    x1 = -v[:, 0]
    y1 = v[:, 1]
    x_w = x1 * c - y1 * s
    y_w = x1 * s + y1 * c
    z_w = 6.50 - v[:, 2]

    pts_all = np.column_stack([x_w, y_w, z_w, v[:, 0], v[:, 1], v[:, 2]])
    _, idx = np.unique(np.round(pts_all[:, :3], 2), axis=0, return_index=True)

    cover_shell = cover_solid.shells()[0].wrapped
    clf_c = BRepClass3d_SolidClassifier(cover_solid.wrapped)
    clf_h = BRepClass3d_SolidClassifier(housing_solid.wrapped) if housing_solid is not None else None
    housing_shell = housing_solid.shells()[0].wrapped if housing_solid is not None else None

    hits_c = []
    hits_h = []
    for i in idx:
        px, py, pz, ox, oy, oz = pts_all[i]
        p = gp_Pnt(float(px), float(py), float(pz))
        if pz <= 11.6:
            clf_c.Perform(p, 1e-4)
            if clf_c.State() == 0:
                d = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(p).Shape(), cover_shell).Value()
                if d > 0.01:
                    hits_c.append((round(d, 3), (round(float(ox), 2), round(float(oy), 2), round(float(oz), 2)), (round(float(px), 2), round(float(py), 2), round(float(pz), 2))))
        if clf_h is not None and pz >= 11.4:
            clf_h.Perform(p, 1e-4)
            if clf_h.State() == 0:
                d = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(p).Shape(), housing_shell).Value()
                if d > 0.01:
                    hits_h.append((round(d, 3), (round(float(ox), 2), round(float(oy), 2), round(float(oz), 2)), (round(float(px), 2), round(float(py), 2), round(float(pz), 2))))

    hits_c.sort(reverse=True)
    hits_h.sort(reverse=True)
    print(f"[OBJ QA] Unique 3D vertices checked: {len(idx)}")
    print(f"[OBJ QA] Rear_Pcb_Cover penetrations > 0.01 mm: {len(hits_c)}")
    for h in hits_c[:15]:
        print("  cover_hit:", h)
    if clf_h is not None:
        print(f"[OBJ QA] Motor_Stator_Housing penetrations > 0.01 mm: {len(hits_h)}")
        for h in hits_h[:10]:
            print("  housing_hit:", h)
    return len(hits_c) + len(hits_h)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-obj", type=Path, default=None)
    args = ap.parse_args()

    orig_cover = bd.import_step(str(COVER_PATH)).solids()[0]
    orig_vol = orig_cover.volume
    patched = make_patched_cover(orig_cover)
    new_vol = patched.volume
    print(f"Rear_Pcb_Cover volume: {orig_vol:.2f} -> {new_vol:.2f} mm^3 (removed {orig_vol - new_vol:.2f} mm^3)")

    # Export standalone Rear_Pcb_Cover.step
    patched.label = "Rear_Pcb_Cover"
    bd.export_step(patched, str(COVER_PATH))
    print(f"[SAVED] {COVER_PATH}")

    # Replace solid 0 (Rear_Pcb_Cover: Z in [0, 11.5]) in actuator_asm_v24.step
    asm_solids = bd.import_step(str(ASM_PATH)).solids()
    replaced = False
    new_solids = []
    for i, s in enumerate(asm_solids):
        sb = s.bounding_box()
        if not replaced and abs(sb.min.Z - 0.0) < 0.2 and abs(sb.max.Z - 11.5) < 0.2 and abs(sb.size.X - 85.0) < 0.2:
            p_copy = patched
            new_solids.append(p_copy)
            replaced = True
            print(f"Replaced assembly solid {i} (vol {s.volume:.2f} -> {p_copy.volume:.2f} mm^3)")
        else:
            new_solids.append(s)
    if not replaced:
        raise RuntimeError("Could not locate Rear_Pcb_Cover solid inside actuator_asm_v24.step")

    asm_comp = bd.Compound(children=new_solids)
    asm_bb = asm_comp.bounding_box()
    assert abs(asm_bb.size.X - 85.0) < 0.2 and abs(asm_bb.size.Y - 85.0) < 0.2 and abs(asm_bb.size.Z - 52.0) < 0.2
    bd.export_step(asm_comp, str(ASM_PATH))
    print(f"[SAVED] {ASM_PATH} ({len(new_solids)} solids, bbox={asm_bb.size.X:.2f}x{asm_bb.size.Y:.2f}x{asm_bb.size.Z:.2f} mm)")

    if args.verify_obj is not None and args.verify_obj.exists():
        housing = bd.import_step(str(HOUSING_PATH)).solids()[0] if HOUSING_PATH.exists() else None
        hits = verify_obj_clearance(args.verify_obj, patched, housing)
        if hits > 0:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
