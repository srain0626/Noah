"""OpenCASCADE B-Rep validation & ROM interference tests for Phase 1B, Envelopes, and Phase 2 CAD."""

from __future__ import annotations

from pathlib import Path
import sys

import build123d as bd
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cad" / "phase2_leg_jig" / "scripts"))
from generate_phase2_leg_jig_step import build_leg_3dof_jig_assembly  # noqa: E402

PHASE1B_FILES = [
    "actuator_asm_v24.step",
    "Carrier_Output_Hub.step",
    "Output_Bearing_Cap.step",
    "Rear_Pcb_Cover.step",
    "h2d_tolerance_coupon.step",
    "motor_5010_ref.step",
    "motor_stator_housing.step",
    "planet_30t.step",
    "ring_72t_lower.step",
    "ring_72t_split.step",
    "ring_72t_upper.step",
    "sun_12t.step",
]

ENVELOPE_FILES = [
    "actuator_qdd_envelope_v24.step",
    "modport_top_deck_v10.step",
]

PHASE2_FILES = [
    "CoreA_Shoulder.step",
    "Thigh_Shape2.step",
    "Calf_Aero_Shell.step",
    "Calf_CF_Tube_Ref.step",
    "Calf_Ankle_Cradle.step",
    "Pulley_20T_Ref.step",
    "Pulley_30T_Ref.step",
    "Tensioner_Swing_Arm.step",
    "Tensioner_Mount_Plate.step",
    "FootA_TPU_Tire.step",
    "Hardstop_Bumper_Set.step",
    "Jig_Hip_Carriage_Plate.step",
    "Jig_Vertical_MGN12H_Asm.step",
    "leg_3dof_jig_asm_v24.step",
]

# Pairs allowed to mate/overlap (press-fit carbon tube core inside sockets, foot tire around ankle boss)
ALLOWED_MATING_PAIRS = {
    frozenset(("Calf_Aero_Shell", "Calf_CF_Tube_Ref")),
    frozenset(("Calf_Ankle_Cradle", "Calf_CF_Tube_Ref")),
    frozenset(("Calf_Ankle_Cradle", "FootA_TPU_Tire")),
}


def _solid_intersection_volume(a: bd.Shape, b: bd.Shape) -> float:
    bb_a = a.bounding_box()
    bb_b = b.bounding_box()
    if (
        bb_a.max.X <= bb_b.min.X
        or bb_b.max.X <= bb_a.min.X
        or bb_a.max.Y <= bb_b.min.Y
        or bb_b.max.Y <= bb_a.min.Y
        or bb_a.max.Z <= bb_b.min.Z
        or bb_b.max.Z <= bb_a.min.Z
    ):
        return 0.0
    common = a.intersect(b)
    if common is None:
        return 0.0
    return float(sum(abs(s.volume) for s in common.solids()))


def test_phase1b_step_files_valid_and_icd_envelope():
    base = ROOT / "cad" / "phase1b_actuator"
    for fname in PHASE1B_FILES:
        path = base / fname
        assert path.exists(), f"Missing Phase 1B STEP: {path}"
        shape = bd.import_step(str(path))
        solids = shape.solids()
        assert len(solids) >= 1, f"No solids in {fname}"
        assert sum(abs(s.volume) for s in solids) > 100.0, f"Degenerate volume in {fname}"

    asm_bb = bd.import_step(str(base / "actuator_asm_v24.step")).bounding_box()
    assert asm_bb.size.X == pytest.approx(85.0, abs=0.2)
    assert asm_bb.size.Y == pytest.approx(85.0, abs=0.2)
    assert asm_bb.size.Z == pytest.approx(52.0, abs=0.2)


def test_envelopes_step_icd_dimensions():
    base = ROOT / "cad" / "envelopes"
    for fname in ENVELOPE_FILES:
        assert (base / fname).exists(), f"Missing envelope STEP: {fname}"

    act_bb = bd.import_step(str(base / "actuator_qdd_envelope_v24.step")).bounding_box()
    assert act_bb.size.X == pytest.approx(85.0, abs=0.1)
    assert act_bb.size.Y == pytest.approx(85.0, abs=0.1)
    assert act_bb.size.Z == pytest.approx(52.0, abs=0.1)

    mp_bb = bd.import_step(str(base / "modport_top_deck_v10.step")).bounding_box()
    assert mp_bb.size.X == pytest.approx(80.0, abs=0.1)
    assert mp_bb.size.Y == pytest.approx(80.0, abs=0.1)
    assert mp_bb.size.Z == pytest.approx(10.0, abs=0.1)


def test_phase2_step_files_valid_and_key_dimensions():
    base = ROOT / "cad" / "phase2_leg_jig"
    for fname in PHASE2_FILES:
        path = base / fname
        assert path.exists(), f"Missing Phase 2 STEP: {path}"
        shape = bd.import_step(str(path))
        solids = shape.solids()
        assert len(solids) >= 1, f"No solids in {fname}"
        assert sum(abs(s.volume) for s in solids) > 100.0, f"Degenerate volume in {fname}"

    thigh_bb = bd.import_step(str(base / "Thigh_Shape2.step")).bounding_box()
    assert thigh_bb.size.Z == pytest.approx(198.0, abs=0.2)  # L1=160 + 2*R19
    assert thigh_bb.size.Y == pytest.approx(24.0, abs=0.1)

    foot_bb = bd.import_step(str(base / "FootA_TPU_Tire.step")).bounding_box()
    assert foot_bb.size.Y == pytest.approx(24.0, abs=0.1)
    assert foot_bb.min.Z == pytest.approx(-14.0, abs=0.2)


@pytest.mark.parametrize(
    "pose_name,q_aa,q_fe,q_kf",
    [
        ("nominal_stand", 0.0, 45.0, -90.0),
        ("full_crouch", 0.0, -60.0, -155.0),
        ("abduction_outward", 45.0, 45.0, -90.0),
        ("abduction_inward", -45.0, 45.0, -90.0),
    ],
)
def test_phase2_leg_assembly_zero_unintended_interferences(
    pose_name: str, q_aa: float, q_fe: float, q_kf: float
):
    parts = build_leg_3dof_jig_assembly(q_aa, q_fe, q_kf)
    names = list(parts.keys())
    collisions = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            na, nb = names[i], names[j]
            if frozenset((na, nb)) in ALLOWED_MATING_PAIRS:
                continue
            vol = _solid_intersection_volume(parts[na], parts[nb])
            if vol > 1.0:
                collisions.append((na, nb, round(vol, 2)))
    assert not collisions, f"Interferences detected at pose {pose_name}: {collisions}"
