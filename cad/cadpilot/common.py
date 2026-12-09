"""Shared schema constructors, strict validators, and Fusion 360 cm-unit helpers for Noah CadPilot recipes."""

from __future__ import annotations

import ast
import re
from typing import Any

ALLOWED_ZONES = {
    "sketch_create",
    "sketch_rect",
    "sketch_circle",
    "sketch_line",
    "sketch_dim",
    "sketch_finish",
    "solid_extrude",
    "solid_fillet",
    "solid_chamfer",
    "solid_shell",
    "solid_hole",
    "construct_plane",
    "sketch_pattern",
    "solid_pattern",
    "modify_move",
    "assemble_joint",
    "assemble_motion",
    "custom",
}

ALLOWED_SPATIAL_KINDS = {
    "origin",
    "xy_plane",
    "xz_plane",
    "yz_plane",
    "active_profile",
    "latest_body_top",
    "latest_body_center",
    "point3d",
}

ALLOWED_VERIFY_KINDS = {
    "in_sketch",
    "sketch_profile",
    "sketch_finished",
    "active_command",
    "body_count",
    "timeline_feature",
    "body_volume_decreased",
    "manual_or_timeline",
}

LEGACY_V23_PATTERNS = (
    "±139",
    "Ø85×68",
    "85 × 68",
    "+60, 0, +52",
)

CANONICAL_OPERATION_MODES = (
    "문서 설정",
    "기준 평면",
    "스케치",
    "새 본체",
    "접합",
    "양면 접합",
    "잘라내기",
    "교차",
    "피처 패턴",
    "이동/사본",
    "목깎기/모따기",
    "쉘",
    "구성요소/고정",
    "회전 접합",
    "강체 접합",
    "동작 링크",
    "구동 확인",
)

CANONICAL_PARAM_LABELS = (
    "문서 유형",
    "기준 평면",
    "기준 위치",
    "구성선 기준",
    "외곽 치수",
    "단면 치수",
    "원 지름",
    "외경 · 내경",
    "단턱 치수",
    "다각형 규격",
    "슬롯 치수",
    "보스 · 축",
    "포켓 치수",
    "홀 규격",
    "카운터보어",
    "인서트 홀",
    "소켓 치수",
    "대칭 4홀",
    "원형 배열",
    "직선 배열",
    "돌출 거리",
    "컷 깊이",
    "양면 거리",
    "대칭 폭",
    "벽 두께",
    "모서리 반경",
    "모따기 치수",
    "형상 변환",
    "치형 제원",
    "편심 · 공차",
    "기어 제원",
    "부품 치수",
    "본체 이름",
    "객체 유형",
    "고정 대상",
    "접합 기준",
    "동작 비율",
    "검증 기준",
    "출력 파일",
)

ALLOWED_TOOL_PATH_MARKERS = (
    "새 탭",
    "작성 >",
    "수정 >",
    "구성 >",
    "조립 >",
    "검사 >",
    "유틸리티 >",
    "브라우저 >",
    "오버레이 >",
    "스케치 마무리",
)

ALLOWED_PLANE_KEYWORDS = (
    "평면",
    "윗면",
    "바닥면",
    "하단면",
    "상면",
    "하면",
    "측면",
    "정면",
    "후면",
    "내측",
    "외측",
    "브라우저",
    "오버레이",
    "모서리",
    "원통",
    "단면",
)

TOOL_PATHS = {
    "doc": "새 탭 옆 화살표 > 새로운 하이브리드 디자인",
    "plane_offset": "구성 > 간격띄우기 평면",
    "rect_extrude": "작성 > 스케치 작성 → 작성 > 직사각형 > 중심 직사각형(R) → 스케치 마무리 → 작성 > 돌출(E)",
    "two_pt_rect_extrude": "작성 > 스케치 작성 → 작성 > 직사각형 > 2점 직사각형 → 스케치 마무리 → 작성 > 돌출(E)",
    "circle_extrude": "작성 > 스케치 작성 → 작성 > 원 > 중심 지름 원(C) → 스케치 마무리 → 작성 > 돌출(E)",
    "line_extrude": "작성 > 스케치 작성 → 작성 > 선(L) → 스케치 마무리 → 작성 > 돌출(E)",
    "sketch_circle": "작성 > 스케치 작성 → 작성 > 원 > 중심 지름 원(C) → 스케치 마무리",
    "sketch_line": "작성 > 스케치 작성 → 작성 > 선(L) → 스케치 마무리",
    "plane_rect_extrude": "구성 > 간격띄우기 평면 → 작성 > 스케치 작성 → 작성 > 직사각형 > 중심 직사각형(R) → 스케치 마무리 → 작성 > 돌출(E)",
    "plane_circle_extrude": "구성 > 간격띄우기 평면 → 작성 > 스케치 작성 → 작성 > 원 > 중심 지름 원(C) → 스케치 마무리 → 작성 > 돌출(E)",
    "plane_line_extrude": "구성 > 간격띄우기 평면 → 작성 > 스케치 작성 → 작성 > 선(L) → 스케치 마무리 → 작성 > 돌출(E)",
    "poly_extrude": "작성 > 스케치 작성 → 작성 > 폴리곤 > 외접 폴리곤 → 스케치 마무리 → 작성 > 돌출(E)",
    "pattern": "작성 > 패턴 > 원형 패턴",
    "chamfer": "수정 > 모따기",
    "fillet": "수정 > 목깎기(F)",
    "shell": "수정 > 쉘",
    "move": "수정 > 이동/복사(M)",
    "mirror": "작성 > 미러",
    "inspect": "검사 > 측정(I) → 검사 > 단면 분석 → 검사 > 간섭",
    "export": "브라우저 > 본체 우클릭 > 내보내기",
    "overlay_demo": "오버레이 > [시범] 버튼 클릭",
}

FUSION_GHOST_HDR = """import adsk.core, adsk.fusion

def _ghost_init(root):
    cgs = root.customGraphicsGroups
    for i in range(cgs.count - 1, -1, -1):
        if cgs.item(i).id == '__CADPILOT_GHOST__':
            cgs.item(i).deleteMe()
    cg = cgs.add()
    cg.id = '__CADPILOT_GHOST__'
    return cg, adsk.fusion.TemporaryBRepManager.get()

def _box(tb, cx, cy, z0, z1, w, d):
    return tb.createBox(
        adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create(cx, cy, (z0 + z1) * 0.5),
            adsk.core.Vector3D.create(1, 0, 0),
            adsk.core.Vector3D.create(0, 1, 0),
            w, d, abs(z1 - z0),
        )
    )

def _cyl_z(tb, cx, cy, z0, z1, r):
    return tb.createCylinderOrCone(
        adsk.core.Point3D.create(cx, cy, z0), r,
        adsk.core.Point3D.create(cx, cy, z1), r,
    )

def _cyl_x(tb, x0, x1, cy, cz, r):
    return tb.createCylinderOrCone(
        adsk.core.Point3D.create(x0, cy, cz), r,
        adsk.core.Point3D.create(x1, cy, cz), r,
    )

def _cyl_y(tb, cx, y0, y1, cz, r):
    return tb.createCylinderOrCone(
        adsk.core.Point3D.create(cx, y0, cz), r,
        adsk.core.Point3D.create(cx, y1, cz), r,
    )

def _add_ghost(cg, body, rgba=(105, 165, 225, 42)):
    c = adsk.core.Color.create(*rgba)
    ent = cg.addBRepBody(body)
    ent.color = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c, c, c, c, 0.2, 0.22)
    ent.isSelectable = False
    return ent
"""

FUSION_SHOWME_HDR = """import adsk.core, adsk.fusion, math

def _init():
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    try:
        design.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType
    except Exception:
        pass
    return app, design, design.rootComponent

def _find_body(root, prefix):
    for i in range(root.bRepBodies.count):
        b = root.bRepBodies.item(i)
        if b.name.startswith(prefix):
            return b
    return root.bRepBodies.item(0) if root.bRepBodies.count > 0 else None

def _ring_profile(sk):
    return max(sk.profiles, key=lambda p: p.boundingBox.maxPoint.x - p.boundingBox.minPoint.x)

def _offset_plane(root, z_cm):
    pi = root.constructionPlanes.createInput()
    pi.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(z_cm))
    return root.constructionPlanes.add(pi)

def _offset_xz(root, y_cm):
    pi = root.constructionPlanes.createInput()
    pi.setByOffset(root.xZConstructionPlane, adsk.core.ValueInput.createByReal(y_cm))
    return root.constructionPlanes.add(pi)

def _offset_yz(root, x_cm):
    pi = root.constructionPlanes.createInput()
    pi.setByOffset(root.yZConstructionPlane, adsk.core.ValueInput.createByReal(x_cm))
    return root.constructionPlanes.add(pi)

def _pt(sk, wx, wy, wz):
    return sk.modelToSketchSpace(adsk.core.Point3D.create(wx, wy, wz))

def _plane_at_x(root, x_cm):
    if abs(x_cm) <= 1e-6:
        return root.yZConstructionPlane
    n = root.yZConstructionPlane.geometry.normal
    sign = 1.0 if n.x >= 0 else -1.0
    pi = root.constructionPlanes.createInput()
    pi.setByOffset(root.yZConstructionPlane, adsk.core.ValueInput.createByReal(sign * x_cm))
    return root.constructionPlanes.add(pi)

def _plane_at_y(root, y_cm):
    if abs(y_cm) <= 1e-6:
        return root.xZConstructionPlane
    n = root.xZConstructionPlane.geometry.normal
    sign = 1.0 if n.y >= 0 else -1.0
    pi = root.constructionPlanes.createInput()
    pi.setByOffset(root.xZConstructionPlane, adsk.core.ValueInput.createByReal(sign * y_cm))
    return root.constructionPlanes.add(pi)

def _extrude_dir(root, sk, prof_or_coll, dist_cm, world_dir, op, body=None):
    n = sk.xDirection.crossProduct(sk.yDirection)
    dot = n.x * world_dir[0] + n.y * world_dir[1] + n.z * world_dir[2]
    signed_dist = dist_cm if dot >= 0 else -dist_cm
    ei = root.features.extrudeFeatures.createInput(prof_or_coll, op)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(signed_dist))
    if body is not None and op != adsk.fusion.FeatureOperations.NewBodyFeatureOperation:
        ei.participantBodies = [body]
    return root.features.extrudeFeatures.add(ei)

def _box_body(root, cx, cy, z_cm, w_cm, d_cm, h_cm, name=None, op=adsk.fusion.FeatureOperations.NewBodyFeatureOperation, body=None):
    pl = _offset_plane(root, z_cm) if abs(z_cm) > 1e-6 else root.xYConstructionPlane
    sk = root.sketches.add(pl)
    sk.sketchCurves.sketchLines.addCenterPointRectangle(
        adsk.core.Point3D.create(cx, cy, 0),
        adsk.core.Point3D.create(cx + w_cm * 0.5, cy + d_cm * 0.5, 0),
    )
    ei = root.features.extrudeFeatures.createInput(sk.profiles.item(0), op)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(h_cm))
    if body is not None and op != adsk.fusion.FeatureOperations.NewBodyFeatureOperation:
        ei.participantBodies = [body]
    ext = root.features.extrudeFeatures.add(ei)
    if name and ext.bodies.count > 0:
        ext.bodies.item(0).name = name
    return ext.bodies.item(0) if ext.bodies.count > 0 else body

def _cyl_body(root, cx, cy, z_cm, r_cm, h_cm, name=None, op=adsk.fusion.FeatureOperations.NewBodyFeatureOperation, body=None):
    pl = _offset_plane(root, z_cm) if abs(z_cm) > 1e-6 else root.xYConstructionPlane
    sk = root.sketches.add(pl)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx, cy, 0), r_cm)
    ei = root.features.extrudeFeatures.createInput(sk.profiles.item(0), op)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(h_cm))
    if body is not None and op != adsk.fusion.FeatureOperations.NewBodyFeatureOperation:
        ei.participantBodies = [body]
    ext = root.features.extrudeFeatures.add(ei)
    if name and ext.bodies.count > 0:
        ext.bodies.item(0).name = name
    return ext.bodies.item(0) if ext.bodies.count > 0 else body

def _cut_circles(root, body, z_cm, centers_radii, depth_cm):
    pl = _offset_plane(root, z_cm) if abs(z_cm) > 1e-6 else root.xYConstructionPlane
    sk = root.sketches.add(pl)
    for cx, cy, r in centers_radii:
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx, cy, 0), r)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(depth_cm))
    if body is not None:
        ei.participantBodies = [body]
    root.features.extrudeFeatures.add(ei)
"""


def _norm_params(params: list[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in params:
        if isinstance(item, dict):
            entry: dict[str, Any] = {
                "label": str(item["label"]),
                "value": str(item["value"]),
            }
            if item.get("emphasis"):
                entry["emphasis"] = str(item["emphasis"])
            out.append(entry)
        elif isinstance(item, (tuple, list)):
            if len(item) >= 3 and item[2]:
                out.append({"label": str(item[0]), "value": str(item[1]), "emphasis": str(item[2])})
            else:
                out.append({"label": str(item[0]), "value": str(item[1])})
    return out


def make_op(
    title: str,
    tool: str,
    tool_path: str = "",
    plane_or_face: str = "origin",
    params: list[Any] | None = None,
    *,
    menu_path: str | None = None,
    shortcut: str | None = None,
    selection_note: str | None = None,
    operation_mode: str | None = None,
    hardware_ref: str | None = None,
    caution: str | None = None,
    zone: str = "solid_extrude",
    zone_label: str | None = None,
    spatial_kind: str = "origin",
    spatial_label: str | None = None,
    spatial_sublabel: str | None = None,
    point3d_mm: list[float] | tuple[float, float, float] | None = None,
) -> dict[str, Any]:
    """Build a StepOperation dict matching CadLearning types.ts."""
    op: dict[str, Any] = {
        "title": title,
        "tool": tool,
        "toolPath": tool_path or menu_path or tool,
        "planeOrFace": plane_or_face,
        "params": _norm_params(params or []),
    }
    if shortcut:
        op["shortcut"] = shortcut
    if selection_note:
        op["selectionNote"] = selection_note
    if operation_mode:
        op["operationMode"] = operation_mode
    if hardware_ref:
        op["hardwareRef"] = hardware_ref
    if caution:
        op["caution"] = caution
    if zone:
        op["toolbarHint"] = {
            "zone": zone if zone in ALLOWED_ZONES else "custom",
            "label": zone_label or title,
        }
    st: dict[str, Any] = {
        "kind": spatial_kind if spatial_kind in ALLOWED_SPATIAL_KINDS else "origin",
        "label": spatial_label or title,
    }
    if spatial_sublabel:
        st["sublabel"] = spatial_sublabel
    if point3d_mm is not None:
        st["point3dMm"] = [float(x) for x in point3d_mm]
        if st["kind"] == "origin":
            st["kind"] = "point3d"
    op["spatialTarget"] = st
    return op


def make_step(
    step_id: str,
    title: str,
    concept_why: str,
    action_korean: str,
    menu_path: str,
    english_term: str,
    verify: dict[str, Any],
    *,
    shortcut: str | None = None,
    target_values: list[Any] | None = None,
    checklist: list[str] | None = None,
    zone: str = "solid_extrude",
    zone_label: str | None = None,
    spatial_kind: str = "origin",
    spatial_label: str | None = None,
    spatial_sublabel: str | None = None,
    point3d_mm: list[float] | tuple[float, float, float] | None = None,
    operations: list[dict[str, Any]] | None = None,
    show_me_script: str | None = None,
    tips: list[str] | None = None,
    visibility_prep: dict[str, Any] | None = None,
    verify_check_note: str | None = None,
) -> dict[str, Any]:
    """Build a CadStep dict; index and operation order are finalized by make_recipe."""
    tv_list: list[dict[str, str]] = []
    for tv in target_values or []:
        if isinstance(tv, dict):
            tv_list.append({"label": str(tv["label"]), "value": str(tv["value"])})
        else:
            tv_list.append({"label": str(tv[0]), "value": str(tv[1])})

    cl_list: list[dict[str, str]] = []
    for k, label in enumerate(checklist or [title]):
        if isinstance(label, dict):
            cl_list.append({"id": str(label.get("id", f"c{k+1}")), "label": str(label["label"])})
        else:
            cl_list.append({"id": f"c{k+1}", "label": str(label)})

    st: dict[str, Any] = {
        "kind": spatial_kind if spatial_kind in ALLOWED_SPATIAL_KINDS else "origin",
        "label": spatial_label or title,
    }
    if spatial_sublabel:
        st["sublabel"] = spatial_sublabel
    if point3d_mm is not None:
        st["point3dMm"] = [float(x) for x in point3d_mm]
        if st["kind"] == "origin":
            st["kind"] = "point3d"

    step: dict[str, Any] = {
        "id": step_id,
        "index": 0,
        "title": title,
        "conceptWhy": concept_why,
        "actionKorean": action_korean,
        "menuPath": menu_path,
        "englishTerm": english_term,
        "targetValues": tv_list,
        "checklist": cl_list,
        "spatialTarget": st,
        "toolbarHint": {
            "zone": zone if zone in ALLOWED_ZONES else "custom",
            "label": zone_label or menu_path,
        },
        "verify": verify,
        "operations": operations or [],
    }
    if shortcut:
        step["shortcut"] = shortcut
    if show_me_script:
        step["showMeScript"] = show_me_script
    if tips:
        step["tips"] = list(tips)
    if visibility_prep:
        step["visibilityPrep"] = dict(visibility_prep)
    if verify_check_note:
        step["verifyCheckNote"] = verify_check_note
    return step


def make_recipe(
    recipe_id: str,
    title: str,
    subtitle: str,
    difficulty: str,
    estimated_minutes: int,
    target_dims_mm: tuple[float, float, float] | list[float] | dict[str, float],
    summary: str,
    hardware_specs: list[dict[str, Any]],
    ghost_script: str,
    steps: list[dict[str, Any]],
    created_at: int,
) -> dict[str, Any]:
    """Build a complete PartRecipe dict with normalized indices and operation orders."""
    if isinstance(target_dims_mm, dict):
        dims = {
            "width": float(target_dims_mm["width"]),
            "depth": float(target_dims_mm["depth"]),
            "height": float(target_dims_mm["height"]),
        }
    else:
        dims = {
            "width": float(target_dims_mm[0]),
            "depth": float(target_dims_mm[1]),
            "height": float(target_dims_mm[2]),
        }

    norm_steps: list[dict[str, Any]] = []
    for idx, raw in enumerate(steps):
        st = dict(raw)
        st["index"] = idx
        norm_ops: list[dict[str, Any]] = []
        for op_idx, op in enumerate(st.get("operations", [])):
            op_copy = dict(op)
            op_copy["id"] = f"op-{idx + 1}-{op_idx + 1}"
            op_copy["order"] = op_idx + 1
            norm_ops.append(op_copy)
        st["operations"] = norm_ops
        norm_steps.append(st)

    return {
        "id": recipe_id,
        "title": title,
        "subtitle": subtitle,
        "difficulty": difficulty if difficulty in ("beginner", "intermediate") else "beginner",
        "buildMode": "production",
        "estimatedMinutes": int(estimated_minutes),
        "source": "antigravity",
        "targetDimensionsMm": dims,
        "summary": summary,
        "units": "mm",
        "hardwareSpecs": hardware_specs,
        "ghostScript": ghost_script,
        "steps": norm_steps,
        "createdAt": int(created_at),
    }


def _check_fusion_python(code: str, label: str, errors: list[str]) -> None:
    if not code or "def run(" not in code:
        errors.append(f"{label}: missing 'def run(' entrypoint")
        return
    try:
        ast.parse(code)
    except SyntaxError as exc:
        errors.append(f"{label}: SyntaxError at line {exc.lineno}: {exc.msg}")


def _check_spatial_target(st: dict[str, Any], label: str, errors: list[str]) -> None:
    kind = st.get("kind")
    if kind not in ALLOWED_SPATIAL_KINDS:
        errors.append(f"{label}: invalid spatialTarget.kind '{kind}'")
        return
    if kind == "point3d":
        pt = st.get("point3dMm")
        if not isinstance(pt, list) or len(pt) != 3 or not all(isinstance(v, (int, float)) for v in pt):
            errors.append(f"{label}: spatialTarget.kind='point3d' requires 3-number point3dMm")


def _check_text_guardrails(text: str, label: str, errors: list[str]) -> None:
    for legacy in LEGACY_V23_PATTERNS:
        if legacy in text:
            errors.append(f"{label}: contains legacy v2.3 pattern '{legacy}'")
    if "양면" in text and re.search(r"양면[^.\n]*-\d", text):
        errors.append(f"{label}: '양면' Two-Sides extrude must not specify negative distance")


_CANONICAL_MODE_SET = set(CANONICAL_OPERATION_MODES)
_CANONICAL_LABEL_SET = set(CANONICAL_PARAM_LABELS)


def _check_dimension_value_syntax(val: str, ctx_label: str, errors: list[str]) -> None:
    if not val:
        errors.append(f"[{ctx_label}] empty dimension value")
        return
    if re.search(r"\b(New Body|Join|Cut|Intersect|Two Sides)\b", val, re.I):
        errors.append(f"[{ctx_label}] English mode leak in value: '{val}'")
    if re.search(r"(?:·|\()\s*(새 본체|접합|양면 접합|잘라내기|교차)\s*\)?", val):
        errors.append(f"[{ctx_label}] Korean mode leak in value: '{val}'")
    if re.search(r"(?:지름|직경|파이)\s*Ø", val) or re.search(r"반지름\s*R\d", val):
        errors.append(f"[{ctx_label}] redundant word+symbol in value: '{val}'")
    if re.search(r"[ØR]\s+\d", val):
        errors.append(f"[{ctx_label}] space after Ø/R in value: '{val}'")
    if re.search(r"\b(?:deg|dia|phi)\b", val, re.I):
        errors.append(f"[{ctx_label}] English unit abbr deg/dia/phi in value: '{val}'")
    if re.search(r"×\S", val):
        errors.append(f"[{ctx_label}] missing space after × in value: '{val}'")
    if re.search(r"\S×\s+(?:[+-]?\d+(?:\.\d+)?(?:\s*(?:mm|×|\)|$)|$)|\(|\+|-)", val):
        errors.append(f"[{ctx_label}] orthogonal × must have spaces on both sides: '{val}'")
    if re.search(r"[0-9)],(?=\S)", val):
        errors.append(f"[{ctx_label}] missing space after comma in value: '{val}'")
    if re.search(r"\S@|@\S", val):
        errors.append(f"[{ctx_label}] missing space around @ in value: '{val}'")
    if re.search(r"(?<![\s<>!=])=|=(?![\s=])", val):
        errors.append(f"[{ctx_label}] missing space around = in value: '{val}'")
    without_nm = val.replace("N·m", "Nm")
    if re.search(r"(?<!\s)·|·(?!\s)", without_nm):
        errors.append(f"[{ctx_label}] missing space around · in value: '{val}'")
    if "~" in val:
        errors.append(f"[{ctx_label}] forbidden '~' range in value (use ' → '): '{val}'")
    if re.search(r"\dmm³?\b", val):
        errors.append(f"[{ctx_label}] missing space before mm/mm³ in value: '{val}'")
    if re.search(r"\d\s+°", val):
        errors.append(f"[{ctx_label}] unexpected space before ° in value: '{val}'")
    if re.search(r"\b(?:E|Dr)\d+(?:\.\d+)?\b", val):
        errors.append(f"[{ctx_label}] condensed var E/Dr in value: '{val}'")
    if re.search(r"\(모따기\s*\d+(?:\.\d+)?\)", val):
        errors.append(f"[{ctx_label}] chamfer without C/mm in value: '{val}'")


def _check_labeled_list(items: list[dict[str, Any]], kind_label: str, errors: list[str]) -> None:
    seen: set[str] = set()
    for i, item in enumerate(items):
        ctx_label = f"{kind_label}[{i + 1}]"
        label = str(item.get("label") or "").strip()
        value = str(item.get("value") or "").strip()
        m = re.match(r"^(.+?)(?:\s+[1-4])?$", label)
        base = m.group(1) if m else label
        if base not in _CANONICAL_LABEL_SET:
            errors.append(f"[{ctx_label}] non-canonical param label '{label}'")
        if label in seen:
            errors.append(f"[{ctx_label}] duplicate param label '{label}'")
        elif label:
            seen.add(label)
        _check_dimension_value_syntax(value, f"{ctx_label}:{label}", errors)


def validate_recipe(recipe: dict[str, Any], expected_steps: int = 8) -> None:
    """Strictly validate a PartRecipe against CGSP-1.1 / CDGP-1.0, HUD rules, and NOMAD v2.4.0 ICD."""
    errors: list[str] = []
    required_top = [
        "id",
        "title",
        "subtitle",
        "difficulty",
        "buildMode",
        "estimatedMinutes",
        "source",
        "targetDimensionsMm",
        "summary",
        "units",
        "hardwareSpecs",
        "ghostScript",
        "steps",
        "createdAt",
    ]
    for key in required_top:
        if key not in recipe or recipe[key] is None:
            errors.append(f"top-level missing '{key}'")

    if recipe.get("buildMode") != "production":
        errors.append(f"{recipe.get('id')}: buildMode must be 'production'")
    if recipe.get("units") != "mm":
        errors.append(f"{recipe.get('id')}: units must be 'mm'")
    if not recipe.get("hardwareSpecs"):
        errors.append(f"{recipe.get('id')}: hardwareSpecs must be non-empty")

    ghost = recipe.get("ghostScript") or ""
    _check_fusion_python(ghost, f"{recipe.get('id')}.ghostScript", errors)
    if "__CADPILOT_GHOST__" not in ghost:
        errors.append(f"{recipe.get('id')}.ghostScript: missing '__CADPILOT_GHOST__' group id")
    if "addNewComponent" in ghost:
        errors.append(f"{recipe.get('id')}.ghostScript: must NOT call addNewComponent")
    if re.search(r"Color\.create\(\s*(?:255|228)\s*,\s*(?:107|108)\s*,\s*36\b", ghost):
        errors.append(f"{recipe.get('id')}.ghostScript: forbidden neon orange color")

    steps = recipe.get("steps", [])
    if len(steps) != expected_steps:
        errors.append(f"{recipe.get('id')}: expected {expected_steps} steps, got {len(steps)}")

    for i, step in enumerate(steps):
        sid = step.get("id", f"step-{i}")
        title = str(step.get("title") or "").strip()
        if not (2 <= len(title) <= 28):
            errors.append(f"{sid}: title length {len(title)} invalid (must be 2..28): '{title}'")
        cw = str(step.get("conceptWhy") or "").strip()
        if not (10 <= len(cw) <= 150):
            errors.append(f"{sid}: conceptWhy length {len(cw)} invalid (must be 10..150)")
        ak = str(step.get("actionKorean") or "").strip()
        if not (15 <= len(ak) <= 55):
            errors.append(f"{sid}: actionKorean length {len(ak)} invalid (must be 15..55): '{ak}'")
        if re.search(r"(?:^|\s)[1-9]\)\s", ak):
            errors.append(f"{sid}: actionKorean must not contain numbered list: '{ak}'")
        if step.get("index") != i:
            errors.append(f"{sid}: index={step.get('index')} != {i}")
        tvs = step.get("targetValues") or []
        if not (1 <= len(tvs) <= 4):
            errors.append(f"{sid}: targetValues count {len(tvs)} invalid (must be 1..4)")
        else:
            _check_labeled_list(tvs, f"{sid}.targetValues", errors)
        cls = step.get("checklist") or []
        if not (1 <= len(cls) <= 4):
            errors.append(f"{sid}: checklist count {len(cls)} invalid (must be 1..4)")
        vnote = str(step.get("verifyCheckNote") or "").strip()
        if not (10 <= len(vnote) <= 120):
            errors.append(f"{sid}: verifyCheckNote length {len(vnote)} invalid (must be 10..120)")
        ops = step.get("operations") or []
        if not (1 <= len(ops) <= 5):
            errors.append(f"{sid}: operations count {len(ops)} invalid (must be 1..5)")

        th = step.get("toolbarHint") or {}
        if th.get("zone") not in ALLOWED_ZONES:
            errors.append(f"{sid}: invalid toolbarHint.zone '{th.get('zone')}'")

        st = step.get("spatialTarget") or {}
        _check_spatial_target(st, sid, errors)

        vf = step.get("verify") or {}
        if vf.get("kind") not in ALLOWED_VERIFY_KINDS:
            errors.append(f"{sid}: invalid verify.kind '{vf.get('kind')}'")

        _check_text_guardrails(ak, f"{sid}.actionKorean", errors)
        _check_text_guardrails(cw, f"{sid}.conceptWhy", errors)
        for tip in step.get("tips", []):
            _check_text_guardrails(tip, f"{sid}.tips", errors)

        for k, op in enumerate(ops):
            olabel = f"{sid}.op{k + 1}"
            if op.get("order") != k + 1 or not isinstance(op.get("order"), int):
                errors.append(f"{olabel}: invalid order={op.get('order')} (expected {k + 1})")
            op_title = str(op.get("title") or "").strip()
            if not (3 <= len(op_title) <= 45):
                errors.append(f"{olabel}: op.title length {len(op_title)} invalid (3..45): '{op_title}'")
            mode = str(op.get("operationMode") or "").strip()
            if mode not in _CANONICAL_MODE_SET:
                errors.append(f"{olabel}: invalid operationMode '{mode}'")
            tool_path = str(op.get("toolPath") or "").strip()
            if not tool_path or not any(m in tool_path for m in ALLOWED_TOOL_PATH_MARKERS):
                errors.append(f"{olabel}: toolPath missing Korean UI marker: '{tool_path}'")
            plane = str(op.get("planeOrFace") or "").strip()
            if not plane or not any(kw in plane for kw in ALLOWED_PLANE_KEYWORDS):
                errors.append(f"{olabel}: planeOrFace missing location keyword: '{plane}'")
            else:
                if "~" in plane:
                    errors.append(f"{olabel}: planeOrFace forbidden '~': '{plane}'")
                if re.search(r"[0-9)],(?=\S)", plane):
                    errors.append(f"{olabel}: planeOrFace missing space after comma: '{plane}'")
                if re.search(r"\b[XYZ]=", plane) or re.search(r"(?<![\s<>!=])=|=(?![\s=])", plane):
                    errors.append(f"{olabel}: planeOrFace missing spaces around '=': '{plane}'")
                if re.search(r"\dmm³?\b", plane):
                    errors.append(f"{olabel}: planeOrFace missing space before mm: '{plane}'")
            op_params = op.get("params") or []
            if not (1 <= len(op_params) <= 6):
                errors.append(f"{olabel}: params count {len(op_params)} invalid (must be 1..6)")
            else:
                _check_labeled_list(op_params, f"{olabel}.params", errors)
                if mode == "양면 접합":
                    for p in op_params:
                        pv = str(p.get("value") or "")
                        if re.search(r"(^|[^\d])-\s*\d", pv):
                            errors.append(f"{olabel}: negative number in '양면 접합' param '{pv}'")

            oth = op.get("toolbarHint") or {}
            if oth and oth.get("zone") not in ALLOWED_ZONES:
                errors.append(f"{olabel}: invalid toolbarHint.zone '{oth.get('zone')}'")
            ost = op.get("spatialTarget") or {}
            if ost:
                _check_spatial_target(ost, olabel, errors)
            for p in op_params:
                _check_text_guardrails(f"{p.get('label', '')} {p.get('value', '')}", f"{olabel}.params", errors)

        if step.get("showMeScript"):
            _check_fusion_python(step["showMeScript"], f"{sid}.showMeScript", errors)
        else:
            errors.append(f"{sid}: missing showMeScript")

    if errors:
        raise ValueError("Recipe validation failed:\n  - " + "\n  - ".join(errors))
