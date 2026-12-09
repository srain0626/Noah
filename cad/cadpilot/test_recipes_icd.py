"""Automated pytest suite verifying all 14 Noah CadPilot recipes against CadLearning schema & NOMAD v2.4.0 ICD."""

from __future__ import annotations

import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import types

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cad.cadpilot.build_all_recipes import (  # noqa: E402
    EMBEDDED_CADLEARNING_DIR,
    TRACK_MODULES,
    _resolve_default_cadlearning_dir,
)
from cad.cadpilot.common import (  # noqa: E402
    CANONICAL_OPERATION_MODES,
    CANONICAL_PARAM_LABELS,
    LEGACY_V23_PATTERNS,
    validate_recipe,
)

ALL_RECIPES = [
    (track, mid, path)
    for track, items in TRACK_MODULES.items()
    for mid, _mod, path in items
]


@pytest.mark.parametrize("track,mid,path", ALL_RECIPES, ids=[f"{t}-{m}" for t, m, _ in ALL_RECIPES])
def test_recipe_schema_and_guardrails(track: str, mid: str, path: Path) -> None:
    assert path.exists(), f"Missing recipe JSON: {path}"
    data = json.loads(path.read_text(encoding="utf-8"))
    validate_recipe(data, expected_steps=8)


def test_unique_recipe_ids_and_total_count() -> None:
    assert len(ALL_RECIPES) == 14
    ids = [json.loads(path.read_text(encoding="utf-8"))["id"] for _, _, path in ALL_RECIPES]
    assert len(set(ids)) == 14, f"Duplicate recipe IDs found: {ids}"


def test_no_legacy_v23_numbers_in_recipes_or_guides() -> None:
    targets = [path for _, _, path in ALL_RECIPES]
    for pattern_dir in ("cad/envelopes", "cad/phase1b_actuator", "cad/phase2_leg_jig", "cad/phase3_chassis", "cad/modules"):
        targets.extend((REPO_ROOT / pattern_dir).rglob("*.md"))

    for file_path in targets:
        text = file_path.read_text(encoding="utf-8")
        for legacy in LEGACY_V23_PATTERNS:
            assert legacy not in text, f"Legacy v2.3 token '{legacy}' found in {file_path}"


def test_system_params_v24_cross_check() -> None:
    params = yaml.safe_load((REPO_ROOT / "contracts/system_params.yaml").read_text(encoding="utf-8"))
    assert params["version"] == "2.4.0"
    assert params["geometry_m"]["body_length_hip_to_hip"] == pytest.approx(0.408)
    assert params["geometry_m"]["body_width_hip_aa"] == pytest.approx(0.140)
    assert params["geometry_m"]["hip_aa_to_thigh_offset_d1"] == pytest.approx(0.039)
    assert params["geometry_m"]["thigh_length_l1"] == pytest.approx(0.160)
    assert params["geometry_m"]["calf_length_l2"] == pytest.approx(0.160)
    assert params["actuator_qdd"]["envelope_icd_mm"]["outer_diameter"] == pytest.approx(85.0)
    assert params["actuator_qdd"]["envelope_icd_mm"]["axial_length_body"] == pytest.approx(50.0)
    assert params["modport_v1"]["xyz_m"] == [0.030, 0.0, 0.052]

    # Verify key v2.4 numbers appear in their authoritative track recipes
    r2a1 = (REPO_ROOT / "cad/phase2_leg_jig/cadpilot/noah-2a1-hip-and-links.json").read_text(encoding="utf-8")
    assert "160.0" in r2a1 and "39.0" in r2a1

    r3b1 = (REPO_ROOT / "cad/phase3_chassis/cadpilot/noah-3b1-chassis-bulkheads.json").read_text(encoding="utf-8")
    assert "204.0" in r3b1 and "408.0" in r3b1 and "140.0" in r3b1

    r3b3 = (REPO_ROOT / "cad/phase3_chassis/cadpilot/noah-3b3-modport-camera.json").read_text(encoding="utf-8")
    assert "+30" in r3b3 and "+52" in r3b3 and "+270" in r3b3

    assert params["actuator_qdd"]["pcb_driver"]["outer_diameter_mm"] == pytest.approx(66.0)
    r1b4 = (REPO_ROOT / "cad/phase1b_actuator/cadpilot/noah-1b4-pcb-cover-assembly.json").read_text(encoding="utf-8")
    assert "66.4" in r1b4 and "66.0" in r1b4
    assert "Ø54.4" not in r1b4 and "16.263" not in r1b4


def test_fusion_scripts_use_cm_scale_not_raw_mm() -> None:
    num_re = re.compile(r"(?:createByReal|Point3D\.create)\(([^)]+)\)")
    for _, _, path in ALL_RECIPES:
        data = json.loads(path.read_text(encoding="utf-8"))
        scripts = [data["ghostScript"]] + [s["showMeScript"] for s in data["steps"]]
        for idx, code in enumerate(scripts):
            for match in num_re.finditer(code):
                for tok in match.group(1).split(","):
                    tok = tok.strip()
                    try:
                        val = abs(float(tok))
                        assert val <= 80.0, f"{path.name} script[{idx}] suspicious large cm literal {val}"
                    except ValueError:
                        pass


def test_embedded_cadlearning_submodule_wired(monkeypatch: pytest.MonkeyPatch) -> None:
    gitmodules = REPO_ROOT / ".gitmodules"
    assert gitmodules.exists(), ".gitmodules must exist for embedded tools/cadlearning"
    gitmodules_text = gitmodules.read_text(encoding="utf-8")
    assert "tools/cadlearning" in gitmodules_text
    assert "https://github.com/srain0626/cadpilot-overlay.git" in gitmodules_text

    assert (EMBEDDED_CADLEARNING_DIR / "package.json").exists()
    assert (EMBEDDED_CADLEARNING_DIR / "scripts/push-guide.mjs").exists()

    monkeypatch.delenv("CADLEARNING_DIR", raising=False)
    assert _resolve_default_cadlearning_dir() == EMBEDDED_CADLEARNING_DIR


# ---------------------------------------------------------------------------
# Headless Fusion 360 3D-geometry mock simulator
# ---------------------------------------------------------------------------


def _build_mock_adsk():
    class _Point3D:
        def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
            self.x = float(x)
            self.y = float(y)
            self.z = float(z)

        @classmethod
        def create(cls, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> "_Point3D":
            return cls(x, y, z)

        def copy(self) -> "_Point3D":
            return _Point3D(self.x, self.y, self.z)

    class _Vector3D:
        def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
            self.x = float(x)
            self.y = float(y)
            self.z = float(z)

        @classmethod
        def create(cls, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> "_Vector3D":
            return cls(x, y, z)

        @property
        def length(self) -> float:
            return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

        def normalize(self) -> bool:
            mag = self.length
            if mag > 1e-12:
                self.x /= mag
                self.y /= mag
                self.z /= mag
                return True
            return False

        def dotProduct(self, other: "_Vector3D") -> float:
            return self.x * other.x + self.y * other.y + self.z * other.z

        def crossProduct(self, other: "_Vector3D") -> "_Vector3D":
            return _Vector3D(
                self.y * other.z - self.z * other.y,
                self.z * other.x - self.x * other.z,
                self.x * other.y - self.y * other.x,
            )

    class _BoundingBox3D:
        def __init__(self, min_pt: _Point3D, max_pt: _Point3D) -> None:
            self.minPoint = min_pt
            self.maxPoint = max_pt

    class _OrientedBoundingBox3D:
        def __init__(
            self,
            center: _Point3D,
            x_dir: _Vector3D,
            y_dir: _Vector3D,
            length: float,
            width: float,
            height: float,
        ) -> None:
            self.centerPoint = center
            self.lengthDirection = x_dir
            self.widthDirection = y_dir
            self.length = float(length)
            self.width = float(width)
            self.height = float(height)

        @classmethod
        def create(
            cls,
            center: _Point3D,
            x_dir: _Vector3D,
            y_dir: _Vector3D,
            length: float,
            width: float,
            height: float,
        ) -> "_OrientedBoundingBox3D":
            return cls(center, x_dir, y_dir, length, width, height)

    class _ValueInput:
        def __init__(self, real_val: float) -> None:
            self.realValue = float(real_val)

        @classmethod
        def createByReal(cls, val: float) -> "_ValueInput":
            return cls(val)

    class _Color:
        def __init__(self, r: int, g: int, b: int, a: int) -> None:
            self.r, self.g, self.b, self.a = r, g, b, a

        @classmethod
        def create(cls, r: int, g: int, b: int, a: int) -> "_Color":
            return cls(r, g, b, a)

    class _Collection:
        def __init__(self, items: list | None = None) -> None:
            self._items: list = list(items) if items is not None else []

        @classmethod
        def create(cls) -> "_Collection":
            return cls()

        @property
        def count(self) -> int:
            return len(self._items)

        def item(self, idx: int):
            return self._items[idx]

        def add(self, obj) -> None:
            self._items.append(obj)

        def __iter__(self):
            return iter(self._items)

        def __len__(self) -> int:
            return len(self._items)

    class _PlaneGeometry:
        def __init__(self, origin: _Point3D, u_dir: _Vector3D, v_dir: _Vector3D, normal: _Vector3D) -> None:
            self.origin = origin
            self.uDirection = u_dir
            self.vDirection = v_dir
            self.normal = normal

    class _ConstructionPlane:
        def __init__(self, origin: _Point3D, x_dir: _Vector3D, y_dir: _Vector3D, normal: _Vector3D) -> None:
            self.origin = origin
            self.xDirection = x_dir
            self.yDirection = y_dir
            self.geometry = _PlaneGeometry(origin, x_dir, y_dir, normal)

    class _ConstructionPlaneInput:
        def __init__(self) -> None:
            self.base_plane: _ConstructionPlane | None = None
            self.offset: float = 0.0

        def setByOffset(self, plane: _ConstructionPlane, val: _ValueInput) -> None:
            self.base_plane = plane
            self.offset = val.realValue

    class _ConstructionPlanes:
        def __init__(self) -> None:
            self._planes: list[_ConstructionPlane] = []

        def createInput(self) -> _ConstructionPlaneInput:
            return _ConstructionPlaneInput()

        def add(self, pi: _ConstructionPlaneInput) -> _ConstructionPlane:
            assert pi.base_plane is not None
            bp = pi.base_plane
            n = bp.geometry.normal
            new_origin = _Point3D(
                bp.origin.x + pi.offset * n.x,
                bp.origin.y + pi.offset * n.y,
                bp.origin.z + pi.offset * n.z,
            )
            pl = _ConstructionPlane(new_origin, bp.xDirection, bp.yDirection, n)
            self._planes.append(pl)
            return pl

    class _Profile:
        def __init__(self, sketch: "_Sketch", kind: str, data) -> None:
            self._sketch = sketch
            self.kind = kind
            self.data = data
            if kind in ("rect", "poly"):
                us = [p[0] for p in data]
                vs = [p[1] for p in data]
                self.boundingBox = _BoundingBox3D(
                    _Point3D(min(us), min(vs), 0.0),
                    _Point3D(max(us), max(vs), 0.0),
                )
            else:
                cu, cv, r = data
                self.boundingBox = _BoundingBox3D(
                    _Point3D(cu - r, cv - r, 0.0),
                    _Point3D(cu + r, cv + r, 0.0),
                )

    class _SketchLines:
        def __init__(self, sketch: "_Sketch") -> None:
            self._sketch = sketch
            self._poly_pts: list[tuple[float, float]] = []

        def addCenterPointRectangle(self, center: _Point3D, corner: _Point3D) -> None:
            dx = abs(corner.x - center.x)
            dy = abs(corner.y - center.y)
            u0, u1 = center.x - dx, center.x + dx
            v0, v1 = center.y - dy, center.y + dy
            verts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            self._sketch._profiles.add(_Profile(self._sketch, "rect", verts))

        def addTwoPointRectangle(self, p1: _Point3D, p2: _Point3D) -> None:
            u0, u1 = min(p1.x, p2.x), max(p1.x, p2.x)
            v0, v1 = min(p1.y, p2.y), max(p1.y, p2.y)
            verts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            self._sketch._profiles.add(_Profile(self._sketch, "rect", verts))

        def addByTwoPoints(self, p1: _Point3D, p2: _Point3D) -> None:
            a = (float(p1.x), float(p1.y))
            b = (float(p2.x), float(p2.y))
            if self._poly_pts and math.hypot(a[0] - self._poly_pts[-1][0], a[1] - self._poly_pts[-1][1]) <= 1e-5:
                self._poly_pts.append(b)
            else:
                self._poly_pts = [a, b]
            if (
                len(self._poly_pts) >= 4
                and math.hypot(self._poly_pts[-1][0] - self._poly_pts[0][0], self._poly_pts[-1][1] - self._poly_pts[0][1]) <= 1e-5
            ):
                self._sketch._profiles.add(_Profile(self._sketch, "poly", list(self._poly_pts[:-1])))
                self._poly_pts = []

    class _SketchCircles:
        def __init__(self, sketch: "_Sketch") -> None:
            self._sketch = sketch

        def addByCenterRadius(self, center: _Point3D, radius: float) -> None:
            self._sketch._profiles.add(_Profile(self._sketch, "circle", (float(center.x), float(center.y), float(radius))))

    class _SketchCurves:
        def __init__(self, sketch: "_Sketch") -> None:
            self.sketchLines = _SketchLines(sketch)
            self.sketchCircles = _SketchCircles(sketch)

    class _Sketch:
        def __init__(self, plane: _ConstructionPlane) -> None:
            self.name = ""
            self._plane = plane
            self.xDirection = plane.xDirection
            self.yDirection = plane.yDirection
            self._normal = plane.geometry.normal
            self._profiles = _Collection()
            self.sketchCurves = _SketchCurves(self)

        @property
        def profiles(self) -> _Collection:
            return self._profiles

        def modelToSketchSpace(self, pt: _Point3D) -> _Point3D:
            o = self._plane.origin
            dx, dy, dz = pt.x - o.x, pt.y - o.y, pt.z - o.z
            ux = dx * self.xDirection.x + dy * self.xDirection.y + dz * self.xDirection.z
            vy = dx * self.yDirection.x + dy * self.yDirection.y + dz * self.yDirection.z
            nz = dx * self._normal.x + dy * self._normal.y + dz * self._normal.z
            return _Point3D(ux, vy, nz)

        def sketchToModelSpace(self, pt: _Point3D) -> _Point3D:
            o = self._plane.origin
            return _Point3D(
                o.x + pt.x * self.xDirection.x + pt.y * self.yDirection.x + pt.z * self._normal.x,
                o.y + pt.x * self.xDirection.y + pt.y * self.yDirection.y + pt.z * self._normal.y,
                o.z + pt.x * self.xDirection.z + pt.y * self.yDirection.z + pt.z * self._normal.z,
            )

    class _Sketches:
        def __init__(self) -> None:
            self._sketches: list[_Sketch] = []

        def add(self, plane: _ConstructionPlane) -> _Sketch:
            sk = _Sketch(plane)
            self._sketches.append(sk)
            return sk

    class _Body:
        def __init__(self, name: str, aabb: tuple[float, float, float, float, float, float]) -> None:
            self.name = name
            self.aabb = aabb

        @property
        def boundingBox(self) -> _BoundingBox3D:
            x0, y0, z0, x1, y1, z1 = self.aabb
            return _BoundingBox3D(_Point3D(x0, y0, z0), _Point3D(x1, y1, z1))

    class _FeatureOperations:
        NewBodyFeatureOperation = 0
        JoinFeatureOperation = 1
        CutFeatureOperation = 2
        IntersectFeatureOperation = 3

    class _BooleanTypes:
        DifferenceBooleanType = 0
        IntersectionBooleanType = 1
        UnionBooleanType = 2

    class _DesignIntentTypes:
        HybridDesignIntentType = 0

    class _ExtrudeInput:
        def __init__(self, profiles: list[_Profile], op: int) -> None:
            self.profiles = profiles
            self.operation = op
            self.dist = 0.0
            self.participantBodies: list[_Body] = []

        def setDistanceExtent(self, _is_symmetric: bool, dist_val: _ValueInput) -> None:
            self.dist = dist_val.realValue

    class _ExtrudeFeature:
        def __init__(self, bodies: list[_Body]) -> None:
            self.bodies = _Collection(bodies)

    def _union_aabb(
        a: tuple[float, float, float, float, float, float],
        b: tuple[float, float, float, float, float, float],
    ) -> tuple[float, float, float, float, float, float]:
        return (
            min(a[0], b[0]),
            min(a[1], b[1]),
            min(a[2], b[2]),
            max(a[3], b[3]),
            max(a[4], b[4]),
            max(a[5], b[5]),
        )

    def _profile_extrude_aabb(prof: _Profile, dist: float) -> tuple[float, float, float, float, float, float]:
        sk = prof._sketch
        n = sk.xDirection.crossProduct(sk.yDirection)
        ex, ey, ez = dist * n.x, dist * n.y, dist * n.z
        if prof.kind in ("rect", "poly"):
            pts_3d: list[_Point3D] = []
            for u, v in prof.data:
                p0 = sk.sketchToModelSpace(_Point3D(u, v, 0.0))
                p1 = _Point3D(p0.x + ex, p0.y + ey, p0.z + ez)
                pts_3d.extend((p0, p1))
            return (
                min(p.x for p in pts_3d),
                min(p.y for p in pts_3d),
                min(p.z for p in pts_3d),
                max(p.x for p in pts_3d),
                max(p.y for p in pts_3d),
                max(p.z for p in pts_3d),
            )
        cu, cv, r = prof.data
        c0 = sk.sketchToModelSpace(_Point3D(cu, cv, 0.0))
        c1 = _Point3D(c0.x + ex, c0.y + ey, c0.z + ez)
        rx = r * math.sqrt(max(0.0, 1.0 - n.x * n.x))
        ry = r * math.sqrt(max(0.0, 1.0 - n.y * n.y))
        rz = r * math.sqrt(max(0.0, 1.0 - n.z * n.z))
        return (
            min(c0.x, c1.x) - rx,
            min(c0.y, c1.y) - ry,
            min(c0.z, c1.z) - rz,
            max(c0.x, c1.x) + rx,
            max(c0.y, c1.y) + ry,
            max(c0.z, c1.z) + rz,
        )

    class _ExtrudeFeatures:
        def __init__(self, root: "_Component") -> None:
            self._root = root

        def createInput(self, prof_or_coll, op: int) -> _ExtrudeInput:
            if isinstance(prof_or_coll, _Collection):
                profs = list(prof_or_coll)
            else:
                profs = [prof_or_coll]
            assert profs, "createInput received empty profiles"
            return _ExtrudeInput(profs, op)

        def addSimple(self, prof_or_coll, dist_vi: _ValueInput, op: int) -> _ExtrudeFeature:
            ei = self.createInput(prof_or_coll, op)
            ei.setDistanceExtent(False, dist_vi)
            return self.add(ei)

        def add(self, ei: _ExtrudeInput) -> _ExtrudeFeature:
            assert abs(ei.dist) > 1e-6, "Extrude distance must be non-zero"
            feat_aabb = _profile_extrude_aabb(ei.profiles[0], ei.dist)
            for p in ei.profiles[1:]:
                feat_aabb = _union_aabb(feat_aabb, _profile_extrude_aabb(p, ei.dist))

            assert (
                feat_aabb[3] > feat_aabb[0]
                and feat_aabb[4] > feat_aabb[1]
                and feat_aabb[5] > feat_aabb[2]
            ), f"Degenerate extrude AABB: {feat_aabb}"

            op = ei.operation
            if op == _FeatureOperations.NewBodyFeatureOperation:
                b = _Body(f"Body{self._root.bRepBodies.count + 1}", feat_aabb)
                self._root.bRepBodies.add(b)
                return _ExtrudeFeature([b])

            assert ei.participantBodies, f"Operation {op} requires participantBodies"
            if op == _FeatureOperations.CutFeatureOperation:
                for pb in ei.participantBodies:
                    ox = min(feat_aabb[3], pb.aabb[3]) - max(feat_aabb[0], pb.aabb[0])
                    oy = min(feat_aabb[4], pb.aabb[4]) - max(feat_aabb[1], pb.aabb[1])
                    oz = min(feat_aabb[5], pb.aabb[5]) - max(feat_aabb[2], pb.aabb[2])
                    assert ox > 0 and oy > 0 and oz > 0, (
                        f"Cut AABB {feat_aabb} does not overlap participant '{pb.name}' AABB {pb.aabb}"
                    )
                return _ExtrudeFeature(list(ei.participantBodies))

            if op == _FeatureOperations.JoinFeatureOperation:
                for pb in ei.participantBodies:
                    gx = max(0.0, feat_aabb[0] - pb.aabb[3], pb.aabb[0] - feat_aabb[3])
                    gy = max(0.0, feat_aabb[1] - pb.aabb[4], pb.aabb[1] - feat_aabb[4])
                    gz = max(0.0, feat_aabb[2] - pb.aabb[5], pb.aabb[2] - feat_aabb[5])
                    assert gx <= 1e-4 and gy <= 1e-4 and gz <= 1e-4, (
                        f"Join AABB {feat_aabb} is detached from participant '{pb.name}' AABB {pb.aabb} "
                        f"(gaps: {gx:.5f}, {gy:.5f}, {gz:.5f})"
                    )
                    pb.aabb = _union_aabb(pb.aabb, feat_aabb)
                return _ExtrudeFeature(list(ei.participantBodies))

            return _ExtrudeFeature(list(ei.participantBodies))

    class _Features:
        def __init__(self, root: "_Component") -> None:
            self.extrudeFeatures = _ExtrudeFeatures(root)

    class _CustomGraphicsEntity:
        def __init__(self, body: _Body) -> None:
            self.body = body
            self.color = None
            self.isSelectable = True

    class _CustomGraphicsGroup:
        def __init__(self, groups: "_CustomGraphicsGroups") -> None:
            self._groups = groups
            self.id = ""
            self.entities: list[_CustomGraphicsEntity] = []

        def addBRepBody(self, body: _Body) -> _CustomGraphicsEntity:
            ent = _CustomGraphicsEntity(body)
            self.entities.append(ent)
            return ent

        def deleteMe(self) -> None:
            if self in self._groups._items:
                self._groups._items.remove(self)

    class _CustomGraphicsGroups(_Collection):
        def add(self) -> _CustomGraphicsGroup:
            grp = _CustomGraphicsGroup(self)
            self._items.append(grp)
            return grp

    class _CustomGraphicsBasicMaterialColorEffect:
        @classmethod
        def create(cls, *_args) -> object:
            return object()

    class _TemporaryBRepManager:
        _inst = None

        @classmethod
        def get(cls) -> "_TemporaryBRepManager":
            if cls._inst is None:
                cls._inst = cls()
            return cls._inst

        def createBox(self, obb: _OrientedBoundingBox3D) -> _Body:
            x_dir = _Vector3D(obb.lengthDirection.x, obb.lengthDirection.y, obb.lengthDirection.z)
            y_dir = _Vector3D(obb.widthDirection.x, obb.widthDirection.y, obb.widthDirection.z)
            x_dir.normalize()
            y_dir.normalize()
            z_dir = x_dir.crossProduct(y_dir)
            hl, hw, hh = obb.length * 0.5, obb.width * 0.5, obb.height * 0.5
            ex = hl * abs(x_dir.x) + hw * abs(y_dir.x) + hh * abs(z_dir.x)
            ey = hl * abs(x_dir.y) + hw * abs(y_dir.y) + hh * abs(z_dir.y)
            ez = hl * abs(x_dir.z) + hw * abs(y_dir.z) + hh * abs(z_dir.z)
            c = obb.centerPoint
            return _Body("TempBox", (c.x - ex, c.y - ey, c.z - ez, c.x + ex, c.y + ey, c.z + ez))

        def createCylinderOrCone(self, p0: _Point3D, r0: float, p1: _Point3D, r1: float) -> _Body:
            r = max(float(r0), float(r1))
            axis = _Vector3D(p1.x - p0.x, p1.y - p0.y, p1.z - p0.z)
            axis.normalize()
            rx = r * math.sqrt(max(0.0, 1.0 - axis.x * axis.x))
            ry = r * math.sqrt(max(0.0, 1.0 - axis.y * axis.y))
            rz = r * math.sqrt(max(0.0, 1.0 - axis.z * axis.z))
            return _Body(
                "TempCyl",
                (
                    min(p0.x, p1.x) - rx,
                    min(p0.y, p1.y) - ry,
                    min(p0.z, p1.z) - rz,
                    max(p0.x, p1.x) + rx,
                    max(p0.y, p1.y) + ry,
                    max(p0.z, p1.z) + rz,
                ),
            )

        def createSphere(self, center: _Point3D, radius: float) -> _Body:
            r = float(radius)
            return _Body(
                "TempSphere",
                (center.x - r, center.y - r, center.z - r, center.x + r, center.y + r, center.z + r),
            )

        def booleanOperation(self, target: _Body, tool: _Body, bool_type: int) -> None:
            if bool_type == _BooleanTypes.UnionBooleanType:
                target.aabb = _union_aabb(target.aabb, tool.aabb)

    class _Component:
        def __init__(self, flip_xz_yz: bool = False) -> None:
            self.xYConstructionPlane = _ConstructionPlane(
                _Point3D(0.0, 0.0, 0.0), _Vector3D(1.0, 0.0, 0.0), _Vector3D(0.0, 1.0, 0.0), _Vector3D(0.0, 0.0, 1.0)
            )
            if flip_xz_yz:
                self.xZConstructionPlane = _ConstructionPlane(
                    _Point3D(0.0, 0.0, 0.0), _Vector3D(1.0, 0.0, 0.0), _Vector3D(0.0, 0.0, 1.0), _Vector3D(0.0, -1.0, 0.0)
                )
                self.yZConstructionPlane = _ConstructionPlane(
                    _Point3D(0.0, 0.0, 0.0), _Vector3D(0.0, 0.0, 1.0), _Vector3D(0.0, 1.0, 0.0), _Vector3D(-1.0, 0.0, 0.0)
                )
            else:
                self.xZConstructionPlane = _ConstructionPlane(
                    _Point3D(0.0, 0.0, 0.0), _Vector3D(1.0, 0.0, 0.0), _Vector3D(0.0, 0.0, -1.0), _Vector3D(0.0, 1.0, 0.0)
                )
                self.yZConstructionPlane = _ConstructionPlane(
                    _Point3D(0.0, 0.0, 0.0), _Vector3D(0.0, 0.0, -1.0), _Vector3D(0.0, 1.0, 0.0), _Vector3D(1.0, 0.0, 0.0)
                )
            self.constructionPlanes = _ConstructionPlanes()
            self.sketches = _Sketches()
            self.bRepBodies = _Collection()
            self.customGraphicsGroups = _CustomGraphicsGroups()
            self.features = _Features(self)

    class _Design:
        def __init__(self, flip_xz_yz: bool = False) -> None:
            self.rootComponent = _Component(flip_xz_yz=flip_xz_yz)
            self.designIntent = _DesignIntentTypes.HybridDesignIntentType

        @classmethod
        def cast(cls, product):
            return product if isinstance(product, cls) else None

    class _Viewport:
        def refresh(self) -> None:
            pass

        def fit(self) -> None:
            pass

    class _Application:
        _current: "_Application | None" = None

        def __init__(self, flip_xz_yz: bool = False) -> None:
            self.activeProduct = _Design(flip_xz_yz=flip_xz_yz)
            self.activeViewport = _Viewport()

        @classmethod
        def get(cls) -> "_Application":
            assert cls._current is not None
            return cls._current

    adsk_mod = types.ModuleType("adsk")
    core_mod = types.ModuleType("adsk.core")
    fusion_mod = types.ModuleType("adsk.fusion")

    core_mod.Application = _Application
    core_mod.Point3D = _Point3D
    core_mod.Vector3D = _Vector3D
    core_mod.OrientedBoundingBox3D = _OrientedBoundingBox3D
    core_mod.ValueInput = _ValueInput
    core_mod.ObjectCollection = _Collection
    core_mod.Color = _Color

    fusion_mod.Design = _Design
    fusion_mod.DesignIntentTypes = _DesignIntentTypes
    fusion_mod.FeatureOperations = _FeatureOperations
    fusion_mod.BooleanTypes = _BooleanTypes
    fusion_mod.TemporaryBRepManager = _TemporaryBRepManager
    fusion_mod.CustomGraphicsBasicMaterialColorEffect = _CustomGraphicsBasicMaterialColorEffect

    adsk_mod.core = core_mod
    adsk_mod.fusion = fusion_mod

    return adsk_mod, core_mod, fusion_mod, _Application


def test_all_showme_and_ghost_scripts_execute_with_valid_3d_geometry(monkeypatch: pytest.MonkeyPatch) -> None:
    adsk_mod, core_mod, fusion_mod, app_cls = _build_mock_adsk()
    monkeypatch.setitem(sys.modules, "adsk", adsk_mod)
    monkeypatch.setitem(sys.modules, "adsk.core", core_mod)
    monkeypatch.setitem(sys.modules, "adsk.fusion", fusion_mod)

    # 1) Execute every ghostScript across all 14 recipes
    for _track, mid, path in ALL_RECIPES:
        data = json.loads(path.read_text(encoding="utf-8"))
        app = app_cls()
        app_cls._current = app
        ns: dict = {}
        exec(compile(data["ghostScript"], f"{mid}_ghost", "exec"), ns)
        ns["run"]("")

        root = app.activeProduct.rootComponent
        ghost_groups = [g for g in root.customGraphicsGroups if g.id == "__CADPILOT_GHOST__"]
        assert len(ghost_groups) == 1, f"{mid}: missing __CADPILOT_GHOST__ group"
        assert len(ghost_groups[0].entities) > 0, f"{mid}: ghost group has 0 entities"
        for ent in ghost_groups[0].entities:
            x0, y0, z0, x1, y1, z1 = ent.body.aabb
            assert x1 > x0 and y1 > y0 and z1 > z0, f"{mid}: invalid ghost entity AABB {ent.body.aabb}"

    # 2) Execute showMeScript[0..7] sequentially in one simulated document for all 10 new recipes
    #    Verify both standard Fusion 360 plane frames and flipped XZ/YZ normals produce valid identical AABBs.
    new_recipes = [(track, mid, path) for track, mid, path in ALL_RECIPES if track != "1b"]
    assert len(new_recipes) == 10
    for _track, mid, path in new_recipes:
        data = json.loads(path.read_text(encoding="utf-8"))
        aabbs_by_mode: list[list[tuple[str, tuple[float, float, float, float, float, float]]]] = []
        for flip in (False, True):
            app = app_cls(flip_xz_yz=flip)
            app_cls._current = app
            root = app.activeProduct.rootComponent
            for idx, step in enumerate(data["steps"]):
                ns: dict = {}
                exec(compile(step["showMeScript"], f"{mid}_step{idx}", "exec"), ns)
                ns["run"]("")
                vf = step.get("verify", {})
                if vf.get("kind") == "body_count":
                    assert root.bRepBodies.count >= vf["minBodies"], (
                        f"{mid} step[{idx}] ({step['id']}): body count {root.bRepBodies.count} < {vf['minBodies']}"
                    )
            assert root.bRepBodies.count > 0, f"{mid}: no BRepBodies produced"
            snap: list[tuple[str, tuple[float, float, float, float, float, float]]] = []
            for b in root.bRepBodies:
                x0, y0, z0, x1, y1, z1 = b.aabb
                assert x1 > x0 and y1 > y0 and z1 > z0, f"{mid}: body '{b.name}' invalid AABB {b.aabb}"
                snap.append((b.name, b.aabb))
            aabbs_by_mode.append(snap)
        assert len(aabbs_by_mode[0]) == len(aabbs_by_mode[1])
        for (n0, a0), (n1, a1) in zip(aabbs_by_mode[0], aabbs_by_mode[1]):
            assert n0 == n1
            assert a0 == pytest.approx(a1, abs=1e-6), f"{mid} body '{n0}' shifted under flipped normals: {a0} vs {a1}"


def test_no_residual_v23_numbers_in_tier1_docs() -> None:
    mech_1b = (REPO_ROOT / "docs/MECHANICAL_1B_ACTUATOR.md").read_text(encoding="utf-8")
    for stale in ("+15.9..+18.4", "+15.1 mm"):
        assert stale not in mech_1b, f"Stale v2.3 token '{stale}' found in MECHANICAL_1B_ACTUATOR.md"

    guide_0b = (REPO_ROOT / "docs/guides_phase0/GUIDE_0B_ICD_CONTRACTS.md").read_text(encoding="utf-8")
    for stale in ("~303 g", "curb_weight_max 5.65", "5.56 kg"):
        assert stale not in guide_0b, f"Stale v2.3 token '{stale}' found in GUIDE_0B_ICD_CONTRACTS.md"


def test_1b2_herringbone_gear_script_fast_and_meshing_verified() -> None:
    r1b2 = json.loads(
        (REPO_ROOT / "cad/phase1b_actuator/cadpilot/noah-1b2-herringbone-gears.json").read_text(encoding="utf-8")
    )
    step0_code = r1b2["steps"][0]["showMeScript"]
    assert "sketchFittedSplines" not in step0_code
    assert "half_t = (math.pi / z_teeth) - half_t" not in step0_code
    assert "tw_r = math.degrees(" not in step0_code
    assert "+3.572" not in step0_code
    assert "TemporaryBRepManager" in step0_code
    assert "baseFeatures" in step0_code
    assert "isComputeDeferred" in step0_code

    from cad.phase1b_actuator.scripts import generate_noah_herringbone_gears as ghg

    summary = ghg.compute_planetary_summary()
    ghg.verify_summary(summary)
    alpha_t_rad = math.radians(summary.alpha_t_deg)

    def _has_self_int(pts: list[tuple[float, float]]) -> bool:
        def ccw(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> bool:
            return (c[1] - a[1]) * (b[0] - a[0]) > (b[1] - a[1]) * (c[0] - a[0])

        def seg(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]) -> bool:
            return ccw(a, c, d) != ccw(b, c, d) and ccw(a, b, c) != ccw(a, b, d)

        n = len(pts)
        for i in range(n):
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                if seg(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                    return True
        return False

    for spec, ph, clr in ((summary.sun, 0.0, 0.0), (summary.planet, 6.0, 0.0), (summary.ring, 2.5, ghg.DEFAULT_RADIAL_CLEARANCE_MM)):
        pts, _r_root, _r_tip = ghg._single_poly_mm(spec, alpha_t_rad, phase_deg=ph, radial_clearance_mm=clr)
        assert not _has_self_int(pts), f"{spec.name} single polygon self-intersects"

    def _pip(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
        inside = False
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-18) + x1):
                inside = not inside
        return inside

    def _polys_overlap(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> bool:
        def ccw(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> bool:
            return (c[1] - a[1]) * (b[0] - a[0]) > (b[1] - a[1]) * (c[0] - a[0])

        def seg(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float], d: tuple[float, float]) -> bool:
            return ccw(a, c, d) != ccw(b, c, d) and ccw(a, b, c) != ccw(a, b, d)

        for i in range(len(p1)):
            for j in range(len(p2)):
                if seg(p1[i], p1[(i + 1) % len(p1)], p2[j], p2[(j + 1) % len(p2)]):
                    return True
        return any(_pip(x, y, p2) for x, y in p1) or any(_pip(x, y, p1) for x, y in p2)

    def _rot_poly(poly: list[tuple[float, float]], deg: float) -> list[tuple[float, float]]:
        rad = math.radians(deg)
        c, s = math.cos(rad), math.sin(rad)
        return [(x * c - y * s, x * s + y * c) for x, y in poly]

    r_tip_ring = summary.ring.da_mm * 0.5 + ghg.DEFAULT_RADIAL_CLEARANCE_MM
    for p_ang in (0.0, 120.0, 240.0):
        for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
            s_tw = summary.sun.twist_5mm_deg * frac
            p_tw = summary.planet.twist_5mm_deg * frac
            r_tw = summary.ring.twist_5mm_deg * frac
            s_all = [ghg._single_poly_mm(summary.sun, alpha_t_rad, phase_deg=k * 30.0 + s_tw)[0] for k in range(12)]
            p_all = [
                _rot_poly(
                    [
                        (x + summary.a_work_mm, y)
                        for x, y in ghg._single_poly_mm(summary.planet, alpha_t_rad, phase_deg=6.0 + k * 12.0 + p_tw)[0]
                    ],
                    p_ang,
                )
                for k in range(30)
            ]
            r_all = [
                ghg._single_poly_mm(
                    summary.ring,
                    alpha_t_rad,
                    phase_deg=2.5 + k * 5.0 + r_tw,
                    radial_clearance_mm=ghg.DEFAULT_RADIAL_CLEARANCE_MM,
                )[0]
                for k in range(72)
            ]
            for pt in p_all:
                if any(math.hypot(x, y) < summary.sun.da_mm * 0.5 + 0.5 for x, y in pt):
                    assert not any(_polys_overlap(st, pt) for st in s_all), f"Sun-Planet collision at {p_ang}° frac={frac}"
                for x, y in pt:
                    if math.hypot(x, y) > r_tip_ring:
                        assert any(_pip(x, y, rs) for rs in r_all), f"Planet-Ring collision at {p_ang}° frac={frac}"


def test_1b3_carrier_output_hub_monolithic_and_non_overlapping(monkeypatch: pytest.MonkeyPatch) -> None:
    r1b3 = json.loads(
        (REPO_ROOT / "cad/phase1b_actuator/cadpilot/noah-1b3-carrier-hub.json").read_text(encoding="utf-8")
    )
    step5_code = r1b3["steps"][5]["showMeScript"]
    assert "JoinFeatureOperation" in step5_code
    assert "NewBodyFeatureOperation" not in step5_code

    adsk_mod, core_mod, fusion_mod, app_cls = _build_mock_adsk()
    monkeypatch.setitem(sys.modules, "adsk", adsk_mod)
    monkeypatch.setitem(sys.modules, "adsk.core", core_mod)
    monkeypatch.setitem(sys.modules, "adsk.fusion", fusion_mod)

    app = app_cls()
    app_cls._current = app
    root = app.activeProduct.rootComponent
    for idx, step in enumerate(r1b3["steps"]):
        ns: dict = {}
        exec(compile(step["showMeScript"], f"1b3_step{idx}", "exec"), ns)
        ns["run"]("")

    assert root.bRepBodies.count == 2
    by_name = {b.name: b for b in root.bRepBodies}
    assert set(by_name.keys()) == {"Carrier_Output_Hub", "Output_Bearing_Cap"}
    assert by_name["Carrier_Output_Hub"].aabb == pytest.approx(
        (-2.499, -2.499, 4.25, 2.499, 2.499, 5.20), abs=1e-6
    )
    assert by_name["Output_Bearing_Cap"].aabb == pytest.approx(
        (-4.25, -4.25, 4.25, 4.25, 4.25, 5.00), abs=1e-6
    )


def test_1b2_sun_flange_clears_carrier_dowel_pins() -> None:
    r1b2 = json.loads(
        (REPO_ROOT / "cad/phase1b_actuator/cadpilot/noah-1b2-herringbone-gears.json").read_text(encoding="utf-8")
    )
    step1_code = r1b2["steps"][1]["showMeScript"]
    step2_code = r1b2["steps"][2]["showMeScript"]
    assert "1.60" in step1_code and "1.70" not in step1_code
    assert "1.25" in step2_code and "1.50" not in step2_code

    r_pin_in_cm = 1.91252 - 0.25
    r_flange_cm = 1.60
    r_pcd_cm = 1.25
    r_hole_cm = 0.16
    assert r_pin_in_cm - r_flange_cm >= 0.05
    assert r_flange_cm - (r_pcd_cm + r_hole_cm) >= 0.18


def test_1b4_cover_and_stator_housing_production_features(monkeypatch: pytest.MonkeyPatch) -> None:
    r1b4 = json.loads(
        (REPO_ROOT / "cad/phase1b_actuator/cadpilot/noah-1b4-pcb-cover-assembly.json").read_text(encoding="utf-8")
    )
    step6_code = r1b4["steps"][6]["showMeScript"]
    for tok in ("3.95", "4.00", "0.44", "1.60", "0.30", "0.60", "0.95", "1.25", "-2.35", "3.80", "0.17"):
        assert tok in step6_code, f"Missing production bulkhead/bolt token '{tok}' in 1B-4 step 7"
    assert 3.80 + 0.44 < 4.25

    adsk_mod, core_mod, fusion_mod, app_cls = _build_mock_adsk()
    monkeypatch.setitem(sys.modules, "adsk", adsk_mod)
    monkeypatch.setitem(sys.modules, "adsk.core", core_mod)
    monkeypatch.setitem(sys.modules, "adsk.fusion", fusion_mod)

    app = app_cls()
    app_cls._current = app
    root = app.activeProduct.rootComponent
    for idx, step in enumerate(r1b4["steps"]):
        ns: dict = {}
        exec(compile(step["showMeScript"], f"1b4_step{idx}", "exec"), ns)
        ns["run"]("")

    assert root.bRepBodies.count == 3
    by_name = {b.name: b for b in root.bRepBodies}
    assert set(by_name.keys()) == {"Rear_PCB_Cover", "Motor_Stator_Housing", "Board1_Ref"}
    assert by_name["Rear_PCB_Cover"].aabb == pytest.approx(
        (-4.25, -4.25, 0.0, 4.25, 4.25, 1.15), abs=1e-6
    )
    assert by_name["Motor_Stator_Housing"].aabb == pytest.approx(
        (-4.25, -4.25, 1.15, 4.25, 4.25, 3.05), abs=1e-6
    )
    assert by_name["Board1_Ref"].aabb == pytest.approx(
        (-3.30, -3.30, 0.65, 3.30, 3.30, 0.81), abs=1e-6
    )


def test_2a_aero_carbon_calf_tire_foot_and_tensioner_invariants(monkeypatch: pytest.MonkeyPatch) -> None:
    adsk_mod, core_mod, fusion_mod, app_cls = _build_mock_adsk()
    monkeypatch.setitem(sys.modules, "adsk", adsk_mod)
    monkeypatch.setitem(sys.modules, "adsk.core", core_mod)
    monkeypatch.setitem(sys.modules, "adsk.fusion", fusion_mod)

    # 1) Execute 2A-1 in mock 3D and verify Core-A L-cradle, Thigh L1=160, Aero Curved Calf + Carbon Pipe + Ankle Cradle
    r2a1 = json.loads(
        (REPO_ROOT / "cad/phase2_leg_jig/cadpilot/noah-2a1-hip-and-links.json").read_text(encoding="utf-8")
    )
    app = app_cls()
    app_cls._current = app
    root1 = app.activeProduct.rootComponent
    for idx, step in enumerate(r2a1["steps"]):
        ns: dict = {}
        exec(compile(step["showMeScript"], f"2a1_step{idx}", "exec"), ns)
        ns["run"]("")

    by_2a1 = {b.name: b for b in root1.bRepBodies}
    assert set(by_2a1.keys()) == {
        "CoreA_Shoulder",
        "Thigh_Shape2",
        "Calf_Aero_Shell",
        "Calf_CF_Tube_Ref",
        "Calf_Ankle_Cradle",
    }
    assert by_2a1["CoreA_Shoulder"].aabb[0] <= -5.5  # -X orthogonal Hip_AA L-cradle
    assert by_2a1["Thigh_Shape2"].aabb[3] - by_2a1["Thigh_Shape2"].aabb[0] >= 19.5  # L1=160 + 2*19mm ends
    assert "0.7075" in r2a1["steps"][5]["showMeScript"]
    assert by_2a1["Calf_CF_Tube_Ref"].aabb[4] - by_2a1["Calf_CF_Tube_Ref"].aabb[1] == pytest.approx(10.0, abs=1e-4)
    assert by_2a1["Calf_Ankle_Cradle"].aabb[4] >= 16.69

    # Verify -155 deg flexion clearance >= 2.0 mm on rear contour (s >= 38 mm)
    rad25 = math.radians(25.0)
    for s_mm, dx_mm in ((38.0, 5.5), (60.0, 5.5), (90.0, 5.5), (122.0, 5.5)):
        y_world = s_mm * math.sin(rad25) + dx_mm * math.cos(rad25)
        assert y_world - 19.0 >= 2.0, f"-155 deg collision risk at s={s_mm}: clearance={y_world - 19.0:.2f}"

    # 2) Execute 2A-2 and verify Swing Arm Tensioner + 13-Lug Tire-Tread TPU Foot
    r2a2 = json.loads(
        (REPO_ROOT / "cad/phase2_leg_jig/cadpilot/noah-2a2-knee-belt-stops.json").read_text(encoding="utf-8")
    )
    app2 = app_cls()
    app_cls._current = app2
    root2 = app2.activeProduct.rootComponent
    for idx, step in enumerate(r2a2["steps"]):
        ns = {}
        exec(compile(step["showMeScript"], f"2a2_step{idx}", "exec"), ns)
        ns["run"]("")

    by_2a2 = {b.name: b for b in root2.bRepBodies}
    assert {
        "Pulley_20T_Ref",
        "Pulley_30T_Ref",
        "Tensioner_Swing_Arm",
        "Tensioner_Mount_Plate",
        "FootA_TPU_Tire",
        "Hardstop_Block_PA6",
        "Hardstop_Bumper_TPU",
    }.issubset(by_2a2.keys())
    assert "1.40, 1.22, 13" in r2a2["steps"][5]["showMeScript"]
    assert "0.715" in r2a2["steps"][5]["showMeScript"]
    assert "Tensioner_Swing_Arm" in r2a2["steps"][3]["showMeScript"]
    assert "8.0, 2.0" in r2a2["steps"][4]["showMeScript"]

    # 3) Verify 2A-3 carriage counterbore tokens (Ø6.0 mm x 3.3 mm)
    r2a3 = json.loads(
        (REPO_ROOT / "cad/phase2_leg_jig/cadpilot/noah-2a3-vertical-jig.json").read_text(encoding="utf-8")
    )
    assert "0.30" in r2a3["steps"][4]["showMeScript"]
    assert "0.33" in r2a3["steps"][4]["showMeScript"]


def test_all_14_recipes_pass_cgsp11_and_cdgp10_protocol() -> None:
    for _, _, path in ALL_RECIPES:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert len(data["steps"]) == 8, f"{path.name}: expected 8 steps"
        for step in data["steps"]:
            note = step.get("verifyCheckNote", "")
            assert isinstance(note, str) and 10 <= len(note.strip()) <= 120, (
                f"{path.name}:{step['id']} verifyCheckNote invalid: {note!r}"
            )
            for tv in step.get("targetValues", []):
                base_label = re.sub(r"\s+\d+$", "", tv["label"])
                assert base_label in CANONICAL_PARAM_LABELS, (
                    f"{path.name}:{step['id']} non-canonical targetValues label {tv['label']!r}"
                )
            for op_idx, op in enumerate(step.get("operations", [])):
                assert op.get("order") == op_idx + 1, (
                    f"{path.name}:{step['id']} op order={op.get('order')} != {op_idx + 1}"
                )
                assert op.get("operationMode") in CANONICAL_OPERATION_MODES, (
                    f"{path.name}:{step['id']} non-canonical operationMode {op.get('operationMode')!r}"
                )
                for p in op.get("params", []):
                    base_p_label = re.sub(r"\s+\d+$", "", p["label"])
                    assert base_p_label in CANONICAL_PARAM_LABELS, (
                        f"{path.name}:{step['id']} non-canonical param label {p['label']!r}"
                    )

    validator_candidates = [
        EMBEDDED_CADLEARNING_DIR / "scripts/validate-guide.mjs",
        REPO_ROOT.parent / "CadLearning/scripts/validate-guide.mjs",
    ]
    validator_js = next((p for p in validator_candidates if p.exists()), None)
    if validator_js is not None and shutil.which("node") is not None:
        proc = subprocess.run(
            ["node", str(validator_js), *[str(p) for _, _, p in ALL_RECIPES]],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 0, f"validate-guide.mjs failed:\n{proc.stdout}\n{proc.stderr}"
        assert "errors=0" in proc.stdout, f"Unexpected validator output:\n{proc.stdout}"


