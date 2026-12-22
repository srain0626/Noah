"""Generate Phase 2 (Track 2-CAD) 3-DOF leg & MGN12H vertical jig STEP models (NOMAD v2.4.0).

All dimensions are derived from contracts/system_params.yaml, contracts/icd_mechanical.md (§1~2),
and cad/phase2_leg_jig/cadpilot/modules/fusion_scripts.py (SHOWME_2A1..2A3).

Generated standalone parts (mm units):
  2A-1 Links & Shoulder:
    - CoreA_Shoulder.step
    - Thigh_Shape2.step
    - Calf_Aero_Shell.step
    - Calf_CF_Tube_Ref.step
    - Calf_Ankle_Cradle.step
  2A-2 Knee Belt Drivetrain, Foot-A 13-Lug Tire & Hardstops:
    - Pulley_20T_Ref.step
    - Pulley_30T_Ref.step
    - Tensioner_Swing_Arm.step
    - Tensioner_Mount_Plate.step
    - FootA_TPU_Tire.step
    - Hardstop_Bumper_Set.step
  2A-3 Vertical Test Jig & Full 3-DOF Leg Assembly:
    - Jig_Hip_Carriage_Plate.step
    - Jig_Vertical_MGN12H_Asm.step
    - leg_3dof_jig_asm_v24.step
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

import build123d as bd

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "cad" / "envelopes" / "scripts"))
from generate_envelopes_step import build_actuator_envelope  # noqa: E402

# Single-source geometry constants (mm) — contracts/system_params.yaml v2.4.0
D1_MM = 39.0
L1_MM = 160.0
L2_MM = 160.0
FOOT_R_OUT_MM = 14.0
FOOT_R_ROOT_MM = 12.2
FOOT_WIDTH_MM = 24.0
ACT_OD_MM = 85.0
ACT_LEN_MM = 50.0


def _bolt_circle_xy(radius_mm: float, count: int, offset_deg: float = 0.0) -> list[tuple[float, float]]:
    return [
        (
            radius_mm * math.cos(math.radians(offset_deg + 360.0 * k / count)),
            radius_mm * math.sin(math.radians(offset_deg + 360.0 * k / count)),
        )
        for k in range(count)
    ]


def build_core_a_shoulder() -> bd.Part:
    """Core-A shoulder yoke connecting Hip_AA output (+X) to coaxial Hip_FE / Knee_FE stators (+Y).

    Local frame matches assembled FL leg (origin at Hip_FE center (0, 0, 0)):
      - Hip_AA output flange sits at X = -64.0 mm, facing +X (PCD OD32 @ 30+60k deg)
      - Hip_FE rear stator sits at Y = -25.0 mm (PCD OD76 @ 0+60k deg)
      - Knee_FE rear stator sits at Y = +142.0 mm (PCD OD76 @ 0+60k deg; clears Calf-2 Aero Y=+68..+90)
      - Top bridge arch runs at Z = +46.0..+54.0 mm, clearing Hip_FE (R42.5) and thigh ROM [-60, +120 deg]
    """
    with bd.BuildPart() as part:
        # Inner stator ring plate for Hip_FE (Y = -33..-25 mm, axis +Y)
        with bd.Locations(bd.Location((0.0, -29.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=43.0, height=8.0)

        # Rear mounting block bridging to Hip_AA output face at X = -64 mm
        with bd.Locations((-59.0, -14.5, 0.0)):
            bd.Box(10.0, 37.0, 44.0)
        # Side gusset connecting X = -59 block to Hip_FE stator plate (Y = -33..-25)
        with bd.Locations((-35.0, -29.0, 0.0)):
            bd.Box(48.0, 8.0, 44.0)

        # Outer stator ring plate for Knee_FE (Y = +142..+150 mm, axis +Y)
        with bd.Locations(bd.Location((0.0, 146.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=43.0, height=8.0)

        # Top arch bridge connecting Hip_FE stator plate (-29) to Knee_FE stator plate (+146)
        with bd.Locations((0.0, 58.5, 50.0)):
            bd.Box(32.0, 183.0, 8.0)
        # Vertical ears tying top bridge to stator plates
        with bd.Locations((0.0, -29.0, 44.5)):
            bd.Box(32.0, 8.0, 19.0)
        with bd.Locations((0.0, 146.0, 44.5)):
            bd.Box(32.0, 8.0, 19.0)

        # 6808-2RS bore/clearance on Hip_FE center (D40.2 through) + bearing pocket (D52.15 x 7.2)
        with bd.Locations(bd.Location((0.0, -29.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=20.1, height=10.0, mode=bd.Mode.SUBTRACT)
        with bd.Locations(bd.Location((0.0, -28.6, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=26.075, height=7.2, mode=bd.Mode.SUBTRACT)

        # Knee_FE rear clearance bore (D40.2)
        with bd.Locations(bd.Location((0.0, 146.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=20.1, height=10.0, mode=bd.Mode.SUBTRACT)

        # PCD OD76 stator bolt holes (6x D3.4) on both Hip_FE & Knee_FE stator plates
        for y_plate in (-29.0, 146.0):
            for px, pz in _bolt_circle_xy(38.0, 6, 0.0):
                with bd.Locations(bd.Location((px, y_plate, pz), (90.0, 0.0, 0.0))):
                    bd.Cylinder(radius=1.7, height=12.0, mode=bd.Mode.SUBTRACT)

        # Hip_AA output mounting pattern on X = -64 mm face (pilot recess D20.05 x 2.2 + 6x D3.4 @ PCD 32, 30+60k)
        with bd.Locations(bd.Location((-63.0, 0.0, 0.0), (0.0, 90.0, 0.0))):
            bd.Cylinder(radius=10.025, height=3.0, mode=bd.Mode.SUBTRACT)
        for py, pz in _bolt_circle_xy(16.0, 6, 30.0):
            with bd.Locations(bd.Location((-59.0, py, pz), (0.0, 90.0, 0.0))):
                bd.Cylinder(radius=1.7, height=12.0, mode=bd.Mode.SUBTRACT)

    part.part.label = "CoreA_Shoulder"
    return part.part


def build_thigh_shape2() -> bd.Part:
    """Shape-2 thigh link (L1 = 160.0 mm, width 38 mm, thickness 24 mm).

    Local frame: Hip_FE axis at (0, 0, 0) along +Y, link extends along -Z to Knee_FE at (0, 0, -160.0).
    Thickness spans Y = -12..+12 mm (placed at Y = +27..+51 mm in assembly -> center Y = +39.0 mm = d1).
    """
    with bd.BuildPart() as part:
        with bd.BuildSketch(bd.Plane.XZ) as sk:
            with bd.Locations((0.0, -L1_MM / 2.0)):
                bd.SlotCenterToCenter(center_separation=L1_MM, height=38.0, rotation=90.0)
        bd.extrude(amount=12.0, both=True)

        # Belt channel relief pocket on outer (+Y) face
        with bd.Locations((0.0, 7.0, -L1_MM / 2.0)):
            bd.Box(16.0, 14.0, 122.0, mode=bd.Mode.SUBTRACT)

        # Hip_FE proximal flange: pilot recess (D20.05 x 2.2) + 6x M3 @ PCD 32 (30+60k)
        with bd.Locations(bd.Location((0.0, -11.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=10.025, height=3.0, mode=bd.Mode.SUBTRACT)
        for px, pz in _bolt_circle_xy(16.0, 6, 30.0):
            with bd.Locations(bd.Location((px, 0.0, pz), (90.0, 0.0, 0.0))):
                bd.Cylinder(radius=1.7, height=28.0, mode=bd.Mode.SUBTRACT)

        # Knee_FE distal bearing pockets: 2x 688-2RS (D16.15 x 5.2 mm) + D8.2 shaft bore
        with bd.Locations(bd.Location((0.0, 0.0, -L1_MM), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=4.1, height=28.0, mode=bd.Mode.SUBTRACT)
        for y_pk in (-9.4, 9.4):
            with bd.Locations(bd.Location((0.0, y_pk, -L1_MM), (90.0, 0.0, 0.0))):
                bd.Cylinder(radius=8.075, height=5.4, mode=bd.Mode.SUBTRACT)

    part.part.label = "Thigh_Shape2"
    return part.part


def build_calf_aero_shell() -> bd.Part:
    """Calf-2 Aero curved PA6-CF upper shell (0..122 mm along -Z, thickness 22 mm along Y).

    Local frame: Knee_FE axis at (0, 0, 0) along +Y, extends along -Z toward ankle at -160.0 mm.
    Includes 3 truss weight-relief pockets and D14.15 x 80 mm socket for the 3K carbon core tube.
    """
    pts = [
        (-14.0, 0.0),
        (-12.1, -7.0),
        (-7.0, -12.1),
        (0.0, -14.0),
        (7.0, -12.1),
        (12.1, -7.0),
        (14.0, 0.0),
        (23.0, -15.0),
        (33.5, -35.0),
        (38.0, -58.0),
        (37.0, -82.0),
        (32.5, -104.0),
        (27.0, -122.0),
        (5.5, -122.0),
        (5.5, -90.0),
        (5.5, -60.0),
        (5.5, -38.0),
        (-4.0, -20.0),
        (-14.0, -6.0),
    ]
    pockets = [
        [(26.0, -38.0), (32.5, -44.0), (34.5, -57.0), (26.0, -57.0)],
        [(26.0, -61.0), (34.5, -61.0), (33.5, -79.0), (26.0, -79.0)],
        [(26.0, -83.0), (33.0, -83.0), (29.5, -99.0), (26.0, -96.0)],
    ]
    with bd.BuildPart() as part:
        # Mirror sketch X->-X so curved aero arch faces +X (front) in REP-103
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(pts, align=None)
        bd.extrude(amount=11.0, both=True)

        # 3x truss weight-relief pockets
        for pk in pockets:
            with bd.BuildSketch(bd.Plane.XZ):
                bd.Polygon(pk, align=None)
            bd.extrude(amount=12.0, both=True, mode=bd.Mode.SUBTRACT)

        # Knee shaft bore (D8.0) + cross-pin bore (D3.0)
        with bd.Locations(bd.Location((0.0, 0.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=4.0, height=26.0, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.0, 0.0, -10.5)):
            bd.Cylinder(radius=1.5, height=26.0, rotation=(0.0, 90.0, 0.0), mode=bd.Mode.SUBTRACT)

        # Carbon core tube socket D14.15 x 80 mm upward from Z = -122 mm at X = +16.0
        with bd.Locations((16.0, 0.0, -82.0)):
            bd.Cylinder(radius=7.075, height=80.0, mode=bd.Mode.SUBTRACT)
        # Cross-pin bore at Z = -54 mm
        with bd.Locations(bd.Location((16.0, 0.0, -54.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=1.5, height=26.0, mode=bd.Mode.SUBTRACT)

    part.part.label = "Calf_Aero_Shell"
    return part.part


def build_calf_cf_tube() -> bd.Part:
    """Uncut off-the-shelf OD14 x ID12 x 100 mm 3K carbon fiber tube core (Z = -142..-42, X = +16)."""
    with bd.BuildPart() as part:
        with bd.Locations((16.0, 0.0, -92.0)):
            bd.Cylinder(radius=7.0, height=100.0)
            bd.Cylinder(radius=6.0, height=102.0, mode=bd.Mode.SUBTRACT)
    part.part.label = "Calf_CF_Tube_Ref"
    return part.part


def build_calf_ankle_cradle() -> bd.Part:
    """Distal PA6-CF ankle cradle (Z = -167..-122 mm, thickness 22 mm) holding Foot-A at Z = -160 mm."""
    pts = [
        (5.5, -122.0),
        (27.0, -122.0),
        (27.0, -143.0),
        (19.0, -151.0),
        (12.0, -155.5),
        (5.0, -155.5),
        (5.0, -157.0),
        (7.0, -160.0),
        (5.0, -164.9),
        (0.0, -167.0),
        (-5.0, -164.9),
        (-7.0, -160.0),
        (-5.0, -157.0),
        (-5.0, -155.5),
        (-12.0, -155.5),
        (-8.0, -146.0),
        (2.0, -136.0),
    ]
    with bd.BuildPart() as part:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(pts, align=None)
        bd.extrude(amount=11.0, both=True)

        # Carbon tube socket D14.15 x 20 mm downward from Z = -122 at X = +16
        with bd.Locations((16.0, 0.0, -132.0)):
            bd.Cylinder(radius=7.075, height=20.0, mode=bd.Mode.SUBTRACT)
        # Cross-pin D3.0 at Z = -132, lightening bore D8.0, M4 foot axle D4.2 at Z = -160 (L2 = 160 mm)
        for px, pz, r in ((16.0, -132.0, 1.5), (4.0, -148.0, 4.0), (0.0, -160.0, 2.1)):
            with bd.Locations(bd.Location((px, 0.0, pz), (90.0, 0.0, 0.0))):
                bd.Cylinder(radius=r, height=26.0, mode=bd.Mode.SUBTRACT)

    part.part.label = "Calf_Ankle_Cradle"
    return part.part


def build_pulley_20t() -> bd.Part:
    """Aluminum 6061 HTD-3M 20T driver pulley (axis +Y, PCD OD32 @ 30+60k flange)."""
    with bd.BuildPart() as part:
        with bd.Locations(bd.Location((0.0, 0.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=11.5, height=13.0)
        with bd.Locations(bd.Location((0.0, -4.5, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=20.0, height=4.0)
        # Pilot recess & 6x M3 @ PCD 32 (30+60k)
        with bd.Locations(bd.Location((0.0, -5.5, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=10.025, height=2.2, mode=bd.Mode.SUBTRACT)
        for px, pz in _bolt_circle_xy(16.0, 6, 30.0):
            with bd.Locations(bd.Location((px, -4.5, pz), (90.0, 0.0, 0.0))):
                bd.Cylinder(radius=1.7, height=6.0, mode=bd.Mode.SUBTRACT)
    part.part.label = "Pulley_20T_Ref"
    return part.part


def build_pulley_30t() -> bd.Part:
    """Aluminum 6061 HTD-3M 30T driven pulley (axis +Y, D8 shaft bore + D3 cross-pin)."""
    with bd.BuildPart() as part:
        with bd.Locations(bd.Location((0.0, 0.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=16.5, height=13.0)
            bd.Cylinder(radius=4.0, height=15.0, mode=bd.Mode.SUBTRACT)
        bd.Cylinder(radius=1.5, height=36.0, mode=bd.Mode.SUBTRACT)
    part.part.label = "Pulley_30T_Ref"
    return part.part


def build_tensioner_swing_arm() -> bd.Part:
    """F688ZZ x2 swing-arm belt tensioner (24x14x6 mm, e = 6.0 mm eccentricity)."""
    with bd.BuildPart() as part:
        bd.Box(24.0, 6.0, 14.0, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.CENTER))
        with bd.Locations(bd.Location((0.0, 11.25, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=4.0, height=10.5)
        for dx in (-6.0, 0.0, 6.0):
            with bd.Locations(bd.Location((dx, 8.0, 0.0), (90.0, 0.0, 0.0))):
                bd.Cylinder(radius=2.2, height=20.0, mode=bd.Mode.SUBTRACT)
    part.part.label = "Tensioner_Swing_Arm"
    return part.part


def build_tensioner_mount_plate() -> bd.Part:
    """Coaxial 2-point M4 tensioner mounting plate (36x20x8 mm)."""
    with bd.BuildPart() as part:
        bd.Box(36.0, 8.0, 20.0, align=(bd.Align.CENTER, bd.Align.MAX, bd.Align.CENTER))
        for dx in (-6.0, 6.0):
            with bd.Locations(bd.Location((dx, -4.0, 0.0), (90.0, 0.0, 0.0))):
                bd.Cylinder(radius=2.2, height=12.0, mode=bd.Mode.SUBTRACT)
    part.part.label = "Tensioner_Mount_Plate"
    return part.part


def build_foot_a_tpu_tire() -> bd.Part:
    """Foot-A quick-swap 13-lug tire-tread TPU 95A pad (R_out=14.0, R_root=12.2, W=24.0 mm)."""
    n_lugs = 13
    pts: list[tuple[float, float]] = [(FOOT_R_ROOT_MM, 4.5), (-FOOT_R_ROOT_MM, 4.5)]
    step = 180.0 / n_lugs
    for i in range(n_lugs):
        a_mid = 180.0 + (i + 0.5) * step
        a0 = math.radians(a_mid - 4.0)
        a1 = math.radians(a_mid + 4.0)
        pts.extend(
            [
                (FOOT_R_ROOT_MM * math.cos(a0), FOOT_R_ROOT_MM * math.sin(a0)),
                (FOOT_R_OUT_MM * math.cos(a0), FOOT_R_OUT_MM * math.sin(a0)),
                (FOOT_R_OUT_MM * math.cos(a1), FOOT_R_OUT_MM * math.sin(a1)),
                (FOOT_R_ROOT_MM * math.cos(a1), FOOT_R_ROOT_MM * math.sin(a1)),
            ]
        )
    with bd.BuildPart() as part:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(pts, align=None)
        bd.extrude(amount=FOOT_WIDTH_MM / 2.0, both=True)
        # Internal D14.3 core pocket + 10.3 mm anti-rotation neck slot (per GUIDE_2A2)
        with bd.Locations(bd.Location((0.0, 0.0, 0.0), (90.0, 0.0, 0.0))):
            bd.Cylinder(radius=7.15, height=FOOT_WIDTH_MM + 2.0, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.0, 0.0, 2.5)):
            bd.Box(10.3, FOOT_WIDTH_MM + 2.0, 5.0, mode=bd.Mode.SUBTRACT)
    part.part.label = "FootA_TPU_Tire"
    return part.part


def build_hardstop_bumper_set() -> bd.Part:
    """PA6-CF hardstop reaction block (20x16x6 mm) + TPU 95A bumper pad (20x16x2 mm)."""
    with bd.BuildPart() as block:
        bd.Box(20.0, 16.0, 6.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        for dx in (-6.0, 6.0):
            with bd.Locations((dx, 0.0, 0.0)):
                bd.Cylinder(
                    radius=1.7,
                    height=8.0,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )
    with bd.BuildPart() as bumper:
        with bd.Locations((0.0, 0.0, 6.0)):
            bd.Box(20.0, 16.0, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    comp = bd.Compound(children=[block.part, bumper.part])
    comp.label = "Hardstop_Bumper_Set"
    return comp


def build_jig_hip_carriage_plate() -> bd.Part:
    """92x92x8 mm PA6-CF adapter plate: MGN12H (20x15 4xM3 c'bore) <-> Hip_AA (PCD OD76 6xM3)."""
    with bd.BuildPart() as part:
        bd.Box(8.0, 92.0, 92.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER))
        # MGN12H 20x15 mm 4x M3 clearance holes + front D6.0 x 3.3 mm counterbore
        for dy in (-10.0, 10.0):
            for dz in (-7.5, 7.5):
                with bd.Locations(bd.Location((0.0, dy, dz), (0.0, 90.0, 0.0))):
                    bd.Cylinder(radius=1.7, height=12.0, mode=bd.Mode.SUBTRACT)
                with bd.Locations(bd.Location((2.35, dy, dz), (0.0, 90.0, 0.0))):
                    bd.Cylinder(radius=3.0, height=3.4, mode=bd.Mode.SUBTRACT)
        # PCD OD76.0 6x M3 heat-set insert holes (D4.0 x 7.0 mm from front +X face)
        for py, pz in _bolt_circle_xy(38.0, 6, 0.0):
            with bd.Locations(bd.Location((0.6, py, pz), (0.0, 90.0, 0.0))):
                bd.Cylinder(radius=2.0, height=7.0, mode=bd.Mode.SUBTRACT)
        # Dual stiffening side gusset ribs on rear (-X) face clearing carriage width (27 mm)
        for dy in (-35.0, 35.0):
            with bd.Locations((-9.5, dy, 0.0)):
                bd.Box(11.0, 5.0, 92.0)
    part.part.label = "Jig_Hip_Carriage_Plate"
    return part.part


def build_jig_vertical_assembly() -> bd.Compound:
    """2020 (600 mm) + MGN12H rail (500 mm) + carriage + Hip adapter plate + TPU bottom stop.

    Positioned so Hip_AA rear stator mount plane is at X = -114.0 mm, Y = 0, Z = 0,
    and upright bottom sits cleanly on the nominal standing ground plane Z = -240.3 mm.
    """
    ground_z = -240.3
    plate = build_jig_hip_carriage_plate().moved(bd.Location((-118.0, 0.0, 0.0)))
    carriage = bd.Box(10.0, 27.0, 45.4).moved(bd.Location((-127.0, 0.0, 0.0)))
    carriage.label = "MGN12H_Carriage"
    rail = bd.Box(8.0, 12.0, 500.0).moved(bd.Location((-136.0, 0.0, ground_z + 258.0)))
    rail.label = "Rail_MGN12H_500mm"
    profile = bd.Box(20.0, 20.0, 600.0).moved(bd.Location((-150.0, 0.0, ground_z + 300.0)))
    profile.label = "Profile_2020_600mm"
    tpu_stop = bd.Box(14.0, 20.0, 8.0).moved(bd.Location((-133.0, 0.0, ground_z + 4.0)))
    tpu_stop.label = "Jig_Bottom_TPU_Stop"
    base_plate = bd.Box(140.0, 140.0, 8.0).moved(bd.Location((-150.0, 0.0, ground_z - 4.0)))
    base_plate.label = "Jig_Floor_Base_Plate"

    asm = bd.Compound(children=[plate, carriage, rail, profile, tpu_stop, base_plate])
    asm.label = "Jig_Vertical_MGN12H_Asm"
    return asm


def build_leg_3dof_jig_assembly(
    q_aa_deg: float = 0.0,
    q_fe_deg: float = 45.0,
    q_kf_deg: float = -90.0,
) -> dict[str, bd.Shape]:
    """Assemble FL 3-DOF leg + 3x Act-B actuators + MGN12H vertical jig at (q_aa, q_fe, q_kf).

    REP-103 signs match contracts/icd_ros2_interfaces.md §1:
      - q_aa rotates about +X at (0, 0, 0)
      - q_fe rotates about +Y at (0, +39.0, 0)
      - q_kf rotates about +Y at knee (L1 = 160.0 mm below Hip_FE in leg frame)
    """
    act_base = build_actuator_envelope()

    # Fixed vertical jig + Hip_AA stator actuator (axis +X, X = -114..-64 mm)
    jig = build_jig_vertical_assembly()
    act_aa = act_base.moved(bd.Location((-114.0, 0.0, 0.0), (0.0, 90.0, 0.0)))
    act_aa.label = "ActB_Hip_AA"

    # Rotation transforms matching REP-103 kinematics:
    # Rx(q_aa) about X axis at origin
    tf_aa = bd.Location((0.0, 0.0, 0.0), (q_aa_deg, 0.0, 0.0))
    # Ry(q_fe) about Y axis at Hip_FE center (0, D1, 0)
    tf_fe = tf_aa * bd.Location((0.0, 0.0, 0.0), (0.0, q_fe_deg, 0.0))
    # Knee origin relative to Hip_FE: (0, 0, -L1)
    tf_knee = tf_fe * bd.Location((0.0, 0.0, -L1_MM), (0.0, q_kf_deg, 0.0))

    # Core-A shoulder + coaxial Hip_FE (Y = -25..+25, output +Y) & Knee_FE (Y = +92..+142, output -Y)
    core_a = build_core_a_shoulder().moved(tf_aa)
    act_fe = act_base.moved(tf_aa * bd.Location((0.0, -25.0, 0.0), (-90.0, 0.0, 0.0)))
    act_fe.label = "ActB_Hip_FE"
    act_kf = act_base.moved(tf_aa * bd.Location((0.0, 142.0, 0.0), (90.0, 0.0, 0.0)))
    act_kf.label = "ActB_Knee_FE"

    # Moving Thigh (Y = +27..+51, center Y = +39.0 = D1)
    thigh = build_thigh_shape2().moved(tf_fe * bd.Location((0.0, D1_MM, 0.0)))

    # Pulleys (Y = +53..+66) — 20T coaxial with Knee_FE actuator, 30T coaxial with knee joint
    pulley_20 = build_pulley_20t().moved(tf_fe * bd.Location((0.0, 59.5, 0.0)))
    pulley_30 = build_pulley_30t().moved(tf_knee * bd.Location((0.0, 59.5, 0.0)))

    # Moving Calf-2 Aero + Carbon Tube + Ankle Cradle + Foot-A tire (Y = +68..+90, center Y = +79.0)
    calf_y = 79.0
    calf_shell = build_calf_aero_shell().moved(tf_knee * bd.Location((0.0, calf_y, 0.0)))
    calf_tube = build_calf_cf_tube().moved(tf_knee * bd.Location((0.0, calf_y, 0.0)))
    calf_ankle = build_calf_ankle_cradle().moved(tf_knee * bd.Location((0.0, calf_y, 0.0)))
    foot_tpu = build_foot_a_tpu_tire().moved(tf_knee * bd.Location((0.0, calf_y, -L2_MM)))

    return {
        "Jig_Vertical_MGN12H_Asm": jig,
        "ActB_Hip_AA": act_aa,
        "CoreA_Shoulder": core_a,
        "ActB_Hip_FE": act_fe,
        "ActB_Knee_FE": act_kf,
        "Thigh_Shape2": thigh,
        "Pulley_20T_Ref": pulley_20,
        "Pulley_30T_Ref": pulley_30,
        "Calf_Aero_Shell": calf_shell,
        "Calf_CF_Tube_Ref": calf_tube,
        "Calf_Ankle_Cradle": calf_ankle,
        "FootA_TPU_Tire": foot_tpu,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    parts: dict[str, bd.Shape] = {
        "CoreA_Shoulder": build_core_a_shoulder(),
        "Thigh_Shape2": build_thigh_shape2(),
        "Calf_Aero_Shell": build_calf_aero_shell(),
        "Calf_CF_Tube_Ref": build_calf_cf_tube(),
        "Calf_Ankle_Cradle": build_calf_ankle_cradle(),
        "Pulley_20T_Ref": build_pulley_20t(),
        "Pulley_30T_Ref": build_pulley_30t(),
        "Tensioner_Swing_Arm": build_tensioner_swing_arm(),
        "Tensioner_Mount_Plate": build_tensioner_mount_plate(),
        "FootA_TPU_Tire": build_foot_a_tpu_tire(),
        "Hardstop_Bumper_Set": build_hardstop_bumper_set(),
        "Jig_Hip_Carriage_Plate": build_jig_hip_carriage_plate(),
        "Jig_Vertical_MGN12H_Asm": build_jig_vertical_assembly(),
    }

    for name, shape in parts.items():
        path = OUT_DIR / f"{name}.step"
        bd.export_step(shape, str(path))
        bb = shape.bounding_box()
        solids = shape.solids()
        vol = sum(abs(s.volume) for s in solids)
        print(
            f"[OK] {name:26s} -> {path.name:30s} | "
            f"solids={len(solids):2d} vol={vol:9.1f} mm3 | "
            f"size=({bb.size.X:6.2f}, {bb.size.Y:6.2f}, {bb.size.Z:6.2f}) mm"
        )

    asm_parts = build_leg_3dof_jig_assembly(0.0, 45.0, -90.0)
    asm = bd.Compound(children=list(asm_parts.values()))
    asm.label = "Noah_Leg_3DOF_Jig_Asm_v24"
    asm_path = OUT_DIR / "leg_3dof_jig_asm_v24.step"
    bd.export_step(asm, str(asm_path))
    bb = asm.bounding_box()
    print(
        f"[OK] {'leg_3dof_jig_asm_v24':26s} -> {asm_path.name:30s} | "
        f"solids={len(asm.solids()):2d} | "
        f"size=({bb.size.X:6.2f}, {bb.size.Y:6.2f}, {bb.size.Z:6.2f}) mm"
    )


if __name__ == "__main__":
    main()
