"""Noah Phase 1B 7.0:1 전위 헤링본(Double-Helical) 유성기어 생성 & ISO 21771 검증 스크립트.

이 스크립트는 두 가지 환경에서 모두 동작하도록 설계되었습니다:
1. Fusion 360 내부 (Scripts & Add-Ins -> Run):
   `run(context)` 진입점을 통해 `Noah_1B_Herringbone_7to1` 컴포넌트를 생성하고,
   `Sun_12T`, `Planet_30T_1`, `Ring_72T_Lower` / `Ring_72T_Upper` (Z=+37.5 mm 분할)
   솔리드 바디를 모델링합니다. (모든 길이 mm -> cm, 각도 deg -> rad 변환 준수)
2. 독립 Python 3 CLI (`python generate_noah_herringbone_gears.py --verify`):
   외부 라이브러리 의존성 없이 ISO 21771 기어 제원표, 중심거리, 인접 유성 간섭 여유,
   스테이터 볼트원(PCD Ø76.0 mm) 살두께, 헬릭스 방향 규칙을 출력하고 assert 검증합니다.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Single Source of Truth (contracts/system_params.yaml v2.4 & icd_mechanical.md)
# ---------------------------------------------------------------------------
MT_MM: float = 0.90
ALPHA_N_DEG: float = 20.0
BETA_DEG: float = 22.0
HALF_FACE_WIDTH_MM: float = 5.0
TOTAL_FACE_WIDTH_MM: float = 10.0

Z_SUN: int = 12
Z_PLANET: int = 30
Z_RING: int = 72
NUM_PLANETS: int = 3

XN_SUN: float = 0.28
XN_PLANET: float = 0.00
XN_RING: float = 0.28

DEFAULT_RADIAL_CLEARANCE_MM: float = 0.06  # 3D 프린팅(PA6-CF/PETG-CF) 내치 반경 클리어런스
DEFAULT_BACKLASH_MM: float = 0.06          # 3D 프린팅 접선 방향 백래시 (피치원 치두께/치홈 각 0.06 mm)

# Z-Axis Stackup Coordinates (mm, Z=0.0 at rear cover mounting datum — Act-B 50mm)
Z_MESH_START_MM: float = 32.5
Z_APEX_SPLIT_MM: float = 37.5
Z_MESH_END_MM: float = 42.5
Z_RING_HOUSING_START_MM: float = 30.5
Z_RING_HOUSING_END_MM: float = 42.5

RING_OUTER_DIAMETER_MM: float = 85.0
STATOR_BOLT_PCD_MM: float = 76.0
STATOR_BOLT_HOLE_MM: float = 3.4
SUN_BORE_DIAMETER_MM: float = 5.05
PLANET_BORE_DIAMETER_MM: float = 8.40


@dataclass(frozen=True)
class GearSpec:
    name: str
    teeth: int
    x_n: float
    x_t: float
    is_internal: bool
    d_mm: float
    db_mm: float
    da_mm: float
    df_mm: float
    twist_5mm_deg: float


@dataclass(frozen=True)
class PlanetarySummary:
    mn_mm: float
    alpha_t_deg: float
    alpha_wt_deg: float
    a_std_mm: float
    a_work_mm: float
    carrier_pcd_mm: float
    ratio: float
    assembly_quotient: float
    planet_center_dist_mm: float
    planet_tip_clearance_mm: float
    ring_root_radius_mm: float
    ring_root_radius_with_clear_mm: float
    stator_bolt_inner_radius_mm: float
    stator_wall_thickness_mm: float
    stator_wall_with_clear_mm: float
    sun: GearSpec
    planet: GearSpec
    ring: GearSpec


def involute(angle_rad: float) -> float:
    return math.tan(angle_rad) - angle_rad


def solve_inv(target_inv: float, init_rad: float) -> float:
    alpha = init_rad
    for _ in range(40):
        err = involute(alpha) - target_inv
        if abs(err) < 1e-13:
            break
        deriv = math.tan(alpha) ** 2
        alpha -= err / deriv
    return alpha


def compute_planetary_summary() -> PlanetarySummary:
    alpha_n = math.radians(ALPHA_N_DEG)
    beta = math.radians(BETA_DEG)

    mn = MT_MM * math.cos(beta)
    alpha_t = math.atan(math.tan(alpha_n) / math.cos(beta))

    inv_at = involute(alpha_t)
    inv_awt = inv_at + 2.0 * (XN_SUN + XN_PLANET) * math.tan(alpha_n) / (Z_SUN + Z_PLANET)
    awt = solve_inv(inv_awt, alpha_t)

    a_std = MT_MM * (Z_SUN + Z_PLANET) / 2.0
    a_work = a_std * math.cos(alpha_t) / math.cos(awt)

    #Verify coaxiality with Planet-Ring pair
    inv_awt_pr = inv_at + 2.0 * (XN_RING - XN_PLANET) * math.tan(alpha_n) / (Z_RING - Z_PLANET)
    awt_pr = solve_inv(inv_awt_pr, alpha_t)
    a_work_pr = (MT_MM * (Z_RING - Z_PLANET) / 2.0) * math.cos(alpha_t) / math.cos(awt_pr)
    if abs(a_work - a_work_pr) > 1e-9:
        raise ValueError(f"Non-coaxial center distances: S-P={a_work:.6f}, P-R={a_work_pr:.6f}")

    def build_spec(name: str, z: int, x_n: float, is_internal: bool, hand_sign: float) -> GearSpec:
        d = MT_MM * z
        db = d * math.cos(alpha_t)
        x_t = x_n / math.cos(beta)
        if not is_internal:
            da = d + 2.0 * mn * (1.0 + x_n)
            df = d - 2.0 * mn * (1.25 - x_n)
        else:
            da = d - 2.0 * mn * (1.0 - x_n)
            df = d + 2.0 * mn * (1.25 + x_n)
        twist_deg = hand_sign * math.degrees(2.0 * HALF_FACE_WIDTH_MM * math.tan(beta) / d)
        return GearSpec(
            name=name,
            teeth=z,
            x_n=x_n,
            x_t=x_t,
            is_internal=is_internal,
            d_mm=d,
            db_mm=db,
            da_mm=da,
            df_mm=df,
            twist_5mm_deg=twist_deg,
        )

    # Helix Hand Rule:
    # - Sun (+1) & Planet (-1): opposite hand for external mesh
    # - Planet (-1) & Ring (-1): SAME hand for internal mesh
    sun = build_spec("Sun_12T", Z_SUN, XN_SUN, False, +1.0)
    planet = build_spec("Planet_30T", Z_PLANET, XN_PLANET, False, -1.0)
    ring = build_spec("Ring_72T", Z_RING, XN_RING, True, -1.0)

    planet_center_dist = math.sqrt(3.0) * a_work
    planet_tip_clearance = planet_center_dist - planet.da_mm

    ring_root_r = ring.df_mm / 2.0
    ring_root_r_clear = ring_root_r + DEFAULT_RADIAL_CLEARANCE_MM
    bolt_inner_r = (STATOR_BOLT_PCD_MM - STATOR_BOLT_HOLE_MM) / 2.0

    return PlanetarySummary(
        mn_mm=mn,
        alpha_t_deg=math.degrees(alpha_t),
        alpha_wt_deg=math.degrees(awt),
        a_std_mm=a_std,
        a_work_mm=a_work,
        carrier_pcd_mm=2.0 * a_work,
        ratio=1.0 + Z_RING / Z_SUN,
        assembly_quotient=(Z_SUN + Z_RING) / NUM_PLANETS,
        planet_center_dist_mm=planet_center_dist,
        planet_tip_clearance_mm=planet_tip_clearance,
        ring_root_radius_mm=ring_root_r,
        ring_root_radius_with_clear_mm=ring_root_r_clear,
        stator_bolt_inner_radius_mm=bolt_inner_r,
        stator_wall_thickness_mm=bolt_inner_r - ring_root_r,
        stator_wall_with_clear_mm=bolt_inner_r - ring_root_r_clear,
        sun=sun,
        planet=planet,
        ring=ring,
    )


def verify_summary(summary: PlanetarySummary) -> None:
    assert abs(summary.ratio - 7.0) < 1e-9, "Gear ratio must be 7.0"
    assert abs(summary.assembly_quotient - round(summary.assembly_quotient)) < 1e-9, "Assembly condition failed"
    assert abs(summary.mn_mm - 0.834465) < 1e-4, f"Unexpected mn: {summary.mn_mm}"
    assert abs(summary.alpha_t_deg - 21.4327) < 1e-3, f"Unexpected alpha_t: {summary.alpha_t_deg}"
    assert abs(summary.alpha_wt_deg - 23.0908) < 1e-2, f"Unexpected alpha_wt: {summary.alpha_wt_deg}"
    assert abs(summary.a_work_mm - 19.1252) < 0.01, f"Unexpected working center distance: {summary.a_work_mm}"
    assert summary.planet_tip_clearance_mm > 4.0, f"Planet tip clearance too small: {summary.planet_tip_clearance_mm}"
    assert summary.stator_wall_with_clear_mm > 2.5, f"Stator bolt wall too thin: {summary.stator_wall_with_clear_mm}"
    # Verify Helix Hand Rule
    assert summary.sun.twist_5mm_deg * summary.planet.twist_5mm_deg < 0.0, "Sun & Planet must have opposite helix hands"
    assert summary.planet.twist_5mm_deg * summary.ring.twist_5mm_deg > 0.0, "Planet & Ring must have SAME helix hand"


def print_summary(summary: PlanetarySummary) -> None:
    print("=== Noah Phase 1B 7.0:1 Herringbone Planetary Gear Verification (ISO 21771) ===")
    print(f"m_t = {MT_MM:.4f} mm | m_n = {summary.mn_mm:.4f} mm | alpha_n = {ALPHA_N_DEG:.2f} deg | alpha_t = {summary.alpha_t_deg:.3f} deg")
    print(f"beta = {BETA_DEG:.2f} deg | alpha_wt = {summary.alpha_wt_deg:.3f} deg | a_std = {summary.a_std_mm:.3f} mm | a_work = {summary.a_work_mm:.4f} mm (PCD {summary.carrier_pcd_mm:.3f} mm)")
    print(f"Ratio = {summary.ratio:.2f}:1 | (Zs+Zr)/Np = {summary.assembly_quotient:.0f} | Adjacent planet tip clearance = {summary.planet_tip_clearance_mm:.3f} mm")
    print(f"Stator bolt wall (PCD {STATOR_BOLT_PCD_MM:.1f} vs Ring root): {summary.stator_wall_thickness_mm:.3f} mm (nominal), {summary.stator_wall_with_clear_mm:.3f} mm (with +{DEFAULT_RADIAL_CLEARANCE_MM:.2f} mm clearance)")
    print("-" * 96)
    print(f"{'Gear':<12} {'Z':>4} {'d (mm)':>9} {'db (mm)':>9} {'da (mm)':>9} {'df (mm)':>9} {'x_n':>7} {'x_t':>8} {'5mm Twist':>11}")
    print("-" * 96)
    for g in (summary.sun, summary.planet, summary.ring):
        print(
            f"{g.name:<12} {g.teeth:>4d} {g.d_mm:>9.3f} {g.db_mm:>9.3f} "
            f"{g.da_mm:>9.3f} {g.df_mm:>9.3f} {g.x_n:>+7.2f} {g.x_t:>+8.4f} {g.twist_5mm_deg:>+10.4f}°"
        )
    print("-" * 96)
    print("[PASS] All ISO 21771 geometric, coaxiality, helix-hand, and ICD wall checks passed.")


# ---------------------------------------------------------------------------
# Involute Tooth Profile Point Generation (mm, local gear frame)
# ---------------------------------------------------------------------------
def _involute_polar_points(
    r_base: float,
    r_start: float,
    r_end: float,
    num_pts: int = 8,
) -> List[Tuple[float, float]]:
    """Return [(r, inv_angle_rad), ...] from r_start to r_end."""
    pts: List[Tuple[float, float]] = []
    r0 = max(r_start, r_base)
    for i in range(num_pts):
        t = i / max(1, num_pts - 1)
        r = r0 + t * (r_end - r0)
        cos_a = min(1.0, max(-1.0, r_base / r))
        alpha = math.acos(cos_a)
        pts.append((r, involute(alpha)))
    return pts


def generate_gear_profile_loop_mm(
    spec: GearSpec,
    alpha_t_rad: float,
    phase_deg: float = 0.0,
    radial_clearance_mm: float = 0.0,
    involute_samples: int = 8,
    backlash_mm: float = 0.0,
) -> List[Tuple[float, float]]:
    """Generate a closed 2D tooth boundary [(x_mm, y_mm), ...] for external or internal gear."""
    r_pitch = spec.d_mm / 2.0
    r_base = spec.db_mm / 2.0
    alpha_n_rad = math.radians(ALPHA_N_DEG)

    if not spec.is_internal:
        r_tip = spec.da_mm / 2.0 - radial_clearance_mm
        r_root = spec.df_mm / 2.0 - radial_clearance_mm
        # Transverse circular tooth half-angle at pitch circle
        s_t = MT_MM * (math.pi / 2.0 + 2.0 * spec.x_n * math.tan(alpha_n_rad)) - backlash_mm
        half_tooth_pitch_rad = (s_t / 2.0) / r_pitch
        half_angle_base = half_tooth_pitch_rad + involute(alpha_t_rad)
    else:
        # Internal gear tooth space (cutout) shifted outward by radial_clearance_mm
        r_tip = spec.da_mm / 2.0 + radial_clearance_mm
        r_root = spec.df_mm / 2.0 + radial_clearance_mm
        # Space width at pitch circle matches mating external tooth thickness
        e_t = MT_MM * (math.pi / 2.0 + 2.0 * spec.x_n * math.tan(alpha_n_rad)) + backlash_mm
        half_space_pitch_rad = (e_t / 2.0) / r_pitch
        half_angle_base = half_space_pitch_rad + involute(alpha_t_rad)

    pitch_step = 2.0 * math.pi / spec.teeth
    phase_rad = math.radians(phase_deg)
    boundary: List[Tuple[float, float]] = []

    if not spec.is_internal:
        flank_pts = _involute_polar_points(r_base, max(r_root, r_base), r_tip, involute_samples)
        for i in range(spec.teeth):
            c = phase_rad + i * pitch_step
            # Right root transition if r_root < r_base
            if r_root < r_base:
                ang_r_root = c - half_angle_base
                boundary.append((r_root * math.cos(ang_r_root), r_root * math.sin(ang_r_root)))
            # Right flank (root/base -> tip)
            for r, inv_a in flank_pts:
                ang = c - (half_angle_base - inv_a)
                boundary.append((r * math.cos(ang), r * math.sin(ang)))
            # Left flank (tip -> root/base)
            for r, inv_a in reversed(flank_pts):
                ang = c + (half_angle_base - inv_a)
                boundary.append((r * math.cos(ang), r * math.sin(ang)))
            if r_root < r_base:
                ang_l_root = c + half_angle_base
                boundary.append((r_root * math.cos(ang_l_root), r_root * math.sin(ang_l_root)))
    else:
        # Internal gear: trace space pockets from r_tip (innermost) to r_root (outermost)
        flank_pts = _involute_polar_points(r_base, max(r_tip, r_base), r_root, involute_samples)
        for i in range(spec.teeth):
            c = phase_rad + i * pitch_step
            if r_tip < r_base:
                ang_r_tip = c - half_angle_base
                boundary.append((r_tip * math.cos(ang_r_tip), r_tip * math.sin(ang_r_tip)))
            for r, inv_a in flank_pts:
                ang = c - (half_angle_base - inv_a)
                boundary.append((r * math.cos(ang), r * math.sin(ang)))
            for r, inv_a in reversed(flank_pts):
                ang = c + (half_angle_base - inv_a)
                boundary.append((r * math.cos(ang), r * math.sin(ang)))
            if r_tip < r_base:
                ang_l_tip = c + half_angle_base
                boundary.append((r_tip * math.cos(ang_l_tip), r_tip * math.sin(ang_l_tip)))

    return boundary


# ---------------------------------------------------------------------------
# Fusion 360 Entrypoint (adsk.core / adsk.fusion imported inside run)
# ---------------------------------------------------------------------------
def _mm_to_cm(val_mm: float) -> float:
    return val_mm * 0.1


def _single_poly_mm(
    spec: GearSpec,
    alpha_t_rad: float,
    phase_deg: float = 0.0,
    radial_clearance_mm: float = 0.0,
    backlash_mm: float = DEFAULT_BACKLASH_MM,
    n_inv: int = 4,
) -> Tuple[List[Tuple[float, float]], float, float]:
    """Generate a single closed tooth (external) or tooth-space (internal) polygon in mm."""
    r_pitch = spec.d_mm / 2.0
    r_base = spec.db_mm / 2.0
    alpha_n_rad = math.radians(ALPHA_N_DEG)
    c = math.radians(phase_deg)

    if not spec.is_internal:
        r_tip = spec.da_mm / 2.0 - radial_clearance_mm
        r_root = spec.df_mm / 2.0 - radial_clearance_mm
        s_t = MT_MM * (math.pi / 2.0 + 2.0 * spec.x_n * math.tan(alpha_n_rad)) - backlash_mm
        hab = (s_t / 2.0) / r_pitch + involute(alpha_t_rad)
        flank = _involute_polar_points(r_base, max(r_root, r_base), r_tip, n_inv)
        r_embed = r_root - 0.35
        pts: List[Tuple[float, float]] = [(r_embed * math.cos(c - hab), r_embed * math.sin(c - hab))]
        if r_root < r_base - 1e-4:
            pts.append((r_root * math.cos(c - hab), r_root * math.sin(c - hab)))
        for r, ia in flank:
            ang = c - (hab - ia)
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        for r, ia in reversed(flank):
            ang = c + (hab - ia)
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        if r_root < r_base - 1e-4:
            pts.append((r_root * math.cos(c + hab), r_root * math.sin(c + hab)))
        pts.append((r_embed * math.cos(c + hab), r_embed * math.sin(c + hab)))
        return pts, r_root, r_tip

    r_tip = spec.da_mm / 2.0 + radial_clearance_mm
    r_root = spec.df_mm / 2.0 + radial_clearance_mm
    e_t = MT_MM * (math.pi / 2.0 + 2.0 * spec.x_n * math.tan(alpha_n_rad)) + backlash_mm
    hab = (e_t / 2.0) / r_pitch + involute(alpha_t_rad)
    flank = _involute_polar_points(r_base, max(r_tip, r_base), r_root, n_inv)
    r_in_cut = r_tip - 0.60
    half_ang_tip = hab - flank[0][1]
    pts = [(r_in_cut * math.cos(c - half_ang_tip), r_in_cut * math.sin(c - half_ang_tip))]
    for r, ia in flank:
        ang = c - (hab - ia)
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    for r, ia in reversed(flank):
        ang = c + (hab - ia)
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    pts.append((r_in_cut * math.cos(c + half_ang_tip), r_in_cut * math.sin(c + half_ang_tip)))
    return pts, r_root, r_tip


def _draw_poly_cm(sketch, pts_mm: List[Tuple[float, float]]) -> None:
    import adsk.core

    sketch.isComputeDeferred = True
    try:
        lines = sketch.sketchCurves.sketchLines
        p0 = adsk.core.Point3D.create(_mm_to_cm(pts_mm[0][0]), _mm_to_cm(pts_mm[0][1]), 0.0)
        p1 = adsk.core.Point3D.create(_mm_to_cm(pts_mm[1][0]), _mm_to_cm(pts_mm[1][1]), 0.0)
        first = lines.addByTwoPoints(p0, p1)
        prev = first
        for x, y in pts_mm[2:]:
            prev = lines.addByTwoPoints(
                prev.endSketchPoint,
                adsk.core.Point3D.create(_mm_to_cm(x), _mm_to_cm(y), 0.0),
            )
        lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)
    finally:
        sketch.isComputeDeferred = False


def _create_offset_plane(comp, z_mm: float):
    import adsk.core

    planes = comp.constructionPlanes
    plane_input = planes.createInput()
    plane_input.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(_mm_to_cm(z_mm)))
    return planes.add(plane_input)


def _loft_single_to_temp(comp, tb, pts0_mm, z0_mm: float, pts1_mm, z1_mm: float):
    import adsk.fusion

    pl0 = _create_offset_plane(comp, z0_mm)
    pl1 = _create_offset_plane(comp, z1_mm)
    sk0 = comp.sketches.add(pl0)
    _draw_poly_cm(sk0, pts0_mm)
    sk1 = comp.sketches.add(pl1)
    _draw_poly_cm(sk1, pts1_mm)
    li = comp.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    li.loftSections.add(sk0.profiles.item(0))
    li.loftSections.add(sk1.profiles.item(0))
    li.isSolid = True
    feat = comp.features.loftFeatures.add(li)
    temp = tb.copy(feat.bodies.item(0))
    feat.deleteMe()
    sk1.deleteMe()
    sk0.deleteMe()
    pl1.deleteMe()
    pl0.deleteMe()
    return temp


def _hollow_cyl_cm(tb, z0_cm: float, z1_cm: float, r_out_cm: float, r_in_cm: float):
    import adsk.core
    import adsk.fusion

    outer = tb.createCylinderOrCone(
        adsk.core.Point3D.create(0.0, 0.0, z0_cm), r_out_cm,
        adsk.core.Point3D.create(0.0, 0.0, z1_cm), r_out_cm,
    )
    inner = tb.createCylinderOrCone(
        adsk.core.Point3D.create(0.0, 0.0, z0_cm - 0.02), r_in_cm,
        adsk.core.Point3D.create(0.0, 0.0, z1_cm + 0.02), r_in_cm,
    )
    tb.booleanOperation(outer, inner, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    return outer


def _build_ext_gear_temp(
    comp,
    tb,
    spec: GearSpec,
    alpha_t_rad: float,
    phase_deg: float,
    bore_mm: float,
    dx_mm: float = 0.0,
):
    import adsk.core
    import adsk.fusion

    pts_lo0, r_root, _ = _single_poly_mm(spec, alpha_t_rad, phase_deg=phase_deg)
    pts_apex, _, _ = _single_poly_mm(spec, alpha_t_rad, phase_deg=phase_deg + spec.twist_5mm_deg)
    t_lo = _loft_single_to_temp(comp, tb, pts_lo0, Z_MESH_START_MM, pts_apex, Z_APEX_SPLIT_MM)
    t_hi = _loft_single_to_temp(comp, tb, pts_apex, Z_APEX_SPLIT_MM, pts_lo0, Z_MESH_END_MM)
    combined = tb.copy(t_lo)
    ok_u = tb.booleanOperation(combined, tb.copy(t_hi), adsk.fusion.BooleanTypes.UnionBooleanType)

    hub = tb.createCylinderOrCone(
        adsk.core.Point3D.create(0.0, 0.0, _mm_to_cm(Z_MESH_START_MM)), _mm_to_cm(r_root),
        adsk.core.Point3D.create(0.0, 0.0, _mm_to_cm(Z_MESH_END_MM)), _mm_to_cm(r_root),
    )
    bore = tb.createCylinderOrCone(
        adsk.core.Point3D.create(0.0, 0.0, _mm_to_cm(Z_MESH_START_MM - 0.5)), _mm_to_cm(bore_mm * 0.5),
        adsk.core.Point3D.create(0.0, 0.0, _mm_to_cm(Z_MESH_END_MM + 0.5)), _mm_to_cm(bore_mm * 0.5),
    )
    tb.booleanOperation(hub, bore, adsk.fusion.BooleanTypes.DifferenceBooleanType)

    z_axis = adsk.core.Vector3D.create(0.0, 0.0, 1.0)
    origin = adsk.core.Point3D.create(0.0, 0.0, 0.0)
    for k in range(spec.teeth):
        mat = adsk.core.Matrix3D.create()
        mat.setToRotation(2.0 * math.pi * k / spec.teeth, z_axis, origin)
        if ok_u:
            cp = tb.copy(combined)
            tb.transform(cp, mat)
            tb.booleanOperation(hub, cp, adsk.fusion.BooleanTypes.UnionBooleanType)
        else:
            c1 = tb.copy(t_lo)
            tb.transform(c1, mat)
            tb.booleanOperation(hub, c1, adsk.fusion.BooleanTypes.UnionBooleanType)
            c2 = tb.copy(t_hi)
            tb.transform(c2, mat)
            tb.booleanOperation(hub, c2, adsk.fusion.BooleanTypes.UnionBooleanType)

    if abs(dx_mm) > 1e-6:
        mv = adsk.core.Matrix3D.create()
        mv.translation = adsk.core.Vector3D.create(_mm_to_cm(dx_mm), 0.0, 0.0)
        tb.transform(hub, mv)
    return hub


def run(context) -> None:  # noqa: ARG001
    ui = None
    try:
        import adsk.core
        import adsk.fusion

        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("활성 Fusion 360 디자인 문서를 먼저 여세요.")
            return

        summary = compute_planetary_summary()
        verify_summary(summary)
        alpha_t_rad = math.radians(summary.alpha_t_deg)

        root_comp = design.rootComponent
        occ = root_comp.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        comp = occ.component
        comp.name = "Noah_1B_Herringbone_7to1"
        tb = adsk.fusion.TemporaryBRepManager.get()

        # 1. Sun 12T at (0, 0), Z = +32.5..+42.5 mm
        sun_tb = _build_ext_gear_temp(
            comp, tb, summary.sun, alpha_t_rad,
            phase_deg=0.0, bore_mm=SUN_BORE_DIAMETER_MM, dx_mm=0.0,
        )

        # 2. Planet 30T_1 at X = +a_work (19.1252 mm), phase 180/Zp = 6.0 deg, bore = Ø8.40 mm
        planet_phase_deg = 180.0 / Z_PLANET
        planet_tb = _build_ext_gear_temp(
            comp, tb, summary.planet, alpha_t_rad,
            phase_deg=planet_phase_deg, bore_mm=PLANET_BORE_DIAMETER_MM, dx_mm=summary.a_work_mm,
        )

        # 3. Split Ring 72T: Lower housing Z = +30.5..+37.5 mm (skirt 30.5..32.5 + mesh 32.5..37.5),
        #    Upper housing Z = +37.5..+42.5 mm (split at Z = +37.5 mm apex, phase = 2.5 deg)
        ring_phase_deg = 180.0 / Z_RING
        tw_r = summary.ring.twist_5mm_deg
        pts_r_lo0, r_root_r, r_tip_r = _single_poly_mm(
            summary.ring, alpha_t_rad,
            phase_deg=ring_phase_deg + tw_r * (-0.10 / HALF_FACE_WIDTH_MM),
            radial_clearance_mm=DEFAULT_RADIAL_CLEARANCE_MM,
        )
        pts_r_lo1, _, _ = _single_poly_mm(
            summary.ring, alpha_t_rad,
            phase_deg=ring_phase_deg + tw_r * (5.10 / HALF_FACE_WIDTH_MM),
            radial_clearance_mm=DEFAULT_RADIAL_CLEARANCE_MM,
        )
        sp_lo = _loft_single_to_temp(comp, tb, pts_r_lo0, Z_MESH_START_MM - 0.10, pts_r_lo1, Z_APEX_SPLIT_MM + 0.10)
        ring_lo = _hollow_cyl_cm(
            tb, _mm_to_cm(Z_MESH_START_MM), _mm_to_cm(Z_APEX_SPLIT_MM),
            _mm_to_cm(RING_OUTER_DIAMETER_MM * 0.5), _mm_to_cm(r_tip_r),
        )

        pts_r_hi0, _, _ = _single_poly_mm(
            summary.ring, alpha_t_rad,
            phase_deg=ring_phase_deg + tw_r * (5.10 / HALF_FACE_WIDTH_MM),
            radial_clearance_mm=DEFAULT_RADIAL_CLEARANCE_MM,
        )
        pts_r_hi1, _, _ = _single_poly_mm(
            summary.ring, alpha_t_rad,
            phase_deg=ring_phase_deg + tw_r * (-0.10 / HALF_FACE_WIDTH_MM),
            radial_clearance_mm=DEFAULT_RADIAL_CLEARANCE_MM,
        )
        sp_hi = _loft_single_to_temp(comp, tb, pts_r_hi0, Z_APEX_SPLIT_MM - 0.10, pts_r_hi1, Z_MESH_END_MM + 0.10)
        ring_hi = _hollow_cyl_cm(
            tb, _mm_to_cm(Z_APEX_SPLIT_MM), _mm_to_cm(Z_MESH_END_MM),
            _mm_to_cm(RING_OUTER_DIAMETER_MM * 0.5), _mm_to_cm(r_tip_r),
        )

        z_axis = adsk.core.Vector3D.create(0.0, 0.0, 1.0)
        origin = adsk.core.Point3D.create(0.0, 0.0, 0.0)
        for k in range(Z_RING):
            mat = adsk.core.Matrix3D.create()
            mat.setToRotation(2.0 * math.pi * k / Z_RING, z_axis, origin)
            c_lo = tb.copy(sp_lo)
            tb.transform(c_lo, mat)
            tb.booleanOperation(ring_lo, c_lo, adsk.fusion.BooleanTypes.DifferenceBooleanType)
            c_hi = tb.copy(sp_hi)
            tb.transform(c_hi, mat)
            tb.booleanOperation(ring_hi, c_hi, adsk.fusion.BooleanTypes.DifferenceBooleanType)

        # Lower ring skirt Z = +30.5..+32.5 mm (overlapping 0.05 mm inside solid root wall)
        skirt_lo = _hollow_cyl_cm(
            tb, _mm_to_cm(Z_RING_HOUSING_START_MM), _mm_to_cm(Z_MESH_START_MM + 0.05),
            _mm_to_cm(RING_OUTER_DIAMETER_MM * 0.5), _mm_to_cm(r_root_r),
        )
        tb.booleanOperation(ring_lo, skirt_lo, adsk.fusion.BooleanTypes.UnionBooleanType)

        bf = comp.features.baseFeatures.add()
        bf.startEdit()
        try:
            for name, tb_body in (
                ("Sun_12T", sun_tb),
                ("Planet_30T_1", planet_tb),
                ("Ring_72T_Lower", ring_lo),
                ("Ring_72T_Upper", ring_hi),
            ):
                b = comp.bRepBodies.add(tb_body, bf)
                b.name = name
        finally:
            bf.finishEdit()

        ui.messageBox(
            "Noah Phase 1B 7.0:1 헤링본 기어 세트 생성 완료!\n"
            f"- a' = {summary.a_work_mm:.4f} mm (PCD Ø{summary.carrier_pcd_mm:.2f} mm)\n"
            f"- Sun(+{summary.sun.twist_5mm_deg:.3f}°), Planet({summary.planet.twist_5mm_deg:.3f}°), Ring({summary.ring.twist_5mm_deg:.3f}°)"
        )
    except Exception as exc:  # noqa: BLE001
        if ui:
            ui.messageBox(f"Noah Herringbone Gear Script Error:\n{exc}")
        else:
            raise


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify Noah Phase 1B 7.0:1 herringbone planetary gear parameters (ISO 21771)."
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run strict geometric/ICD assertions and print the ISO 21771 gear table.",
    )
    _ = parser.parse_args(argv)

    summary = compute_planetary_summary()
    verify_summary(summary)
    print_summary(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
