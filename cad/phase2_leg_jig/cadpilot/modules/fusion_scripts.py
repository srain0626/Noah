"""Pre-verified cm-unit Fusion 360 ghostScript and showMeScript strings for Phase 2A (NOMAD v2.4)."""

from __future__ import annotations

from cad.cadpilot.common import FUSION_GHOST_HDR, FUSION_SHOWME_HDR

_POLY_HELPER = """
def _draw_poly(sk, pts_cm):
    lines = sk.sketchCurves.sketchLines
    first = None
    prev = None
    for i in range(len(pts_cm)):
        x0, y0 = pts_cm[i]
        x1, y1 = pts_cm[(i + 1) % len(pts_cm)]
        p0 = prev.endSketchPoint if (prev is not None and hasattr(prev, 'endSketchPoint')) else adsk.core.Point3D.create(x0, y0, 0)
        p1 = first.startSketchPoint if (i == len(pts_cm) - 1 and first is not None and hasattr(first, 'startSketchPoint')) else adsk.core.Point3D.create(x1, y1, 0)
        seg = lines.addByTwoPoints(p0, p1)
        if first is None:
            first = seg
        prev = seg
"""

_SHOWME_POLY_HDR = FUSION_SHOWME_HDR + _POLY_HELPER

GHOST_2A1 = (
    FUSION_GHOST_HDR
    + """
def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    cg, tb = _ghost_init(design.rootComponent)

    core = _box(tb, -0.6, 0.0, 0.0, 2.8, 10.0, 8.8)
    thigh = _box(tb, 8.0, 0.0, 3.5, 5.9, 19.8, 3.8)
    calf_shell = _box(tb, 17.6, 6.1, 6.2, 8.4, 3.6, 12.2)
    cf_tube = _cyl_y(tb, 17.6, 4.2, 14.2, 7.3, 0.70)
    ankle = _box(tb, 16.7, 14.45, 6.2, 8.4, 3.9, 4.5)
    _add_ghost(cg, core, (95, 165, 225, 40))
    _add_ghost(cg, thigh, (120, 200, 155, 42))
    _add_ghost(cg, calf_shell, (220, 165, 95, 42))
    _add_ghost(cg, cf_tube, (80, 90, 105, 58))
    _add_ghost(cg, ankle, (235, 140, 80, 44))
    if app.activeViewport:
        app.activeViewport.refresh()
"""
)

GHOST_2A2 = (
    FUSION_GHOST_HDR
    + """
def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    cg, tb = _ghost_init(design.rootComponent)

    p20 = _cyl_z(tb, 0.0, 0.0, 0.0, 1.3, 1.15)
    p30 = _cyl_z(tb, 16.0, 0.0, 0.0, 1.3, 1.65)
    tens = _cyl_z(tb, 8.6, 2.0, 0.0, 1.65, 0.9)
    foot = _cyl_z(tb, 16.0, -5.0, 0.0, 2.4, 1.4)
    _add_ghost(cg, p20, (110, 175, 230, 48))
    _add_ghost(cg, p30, (110, 175, 230, 48))
    _add_ghost(cg, tens, (230, 160, 80, 52))
    _add_ghost(cg, foot, (120, 205, 155, 52))
    if app.activeViewport:
        app.activeViewport.refresh()
"""
)

GHOST_2A3 = (
    FUSION_GHOST_HDR
    + """
def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    cg, tb = _ghost_init(design.rootComponent)

    prof = _box(tb, 0.0, 0.0, 0.0, 60.0, 2.0, 2.0)
    rail = _box(tb, 0.0, 1.4, 5.0, 55.0, 1.2, 0.8)
    plate = _box(tb, 0.0, 3.0, 25.0, 34.2, 9.2, 0.8)
    _add_ghost(cg, prof, (140, 150, 165, 36))
    _add_ghost(cg, rail, (100, 170, 225, 45))
    _add_ghost(cg, plate, (120, 205, 155, 52))
    if app.activeViewport:
        app.activeViewport.refresh()
"""
)

SHOWME_2A1 = [
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _cyl_body(root, 0.0, 0.0, 0.0, 4.4, 2.8, 'CoreA_Shoulder')
    pts = [(3.8 * math.cos(math.radians(60 * k)), 3.8 * math.sin(math.radians(60 * k)), 0.17) for k in range(6)]
    _cut_circles(root, b, 0.0, pts, 2.8)
    _box_body(root, -4.1, 0.0, 0.0, 1.0, 4.4, 2.8, None, adsk.fusion.FeatureOperations.JoinFeatureOperation, b)
    _box_body(root, -5.1, 0.0, -0.8, 1.0, 4.4, 4.4, None, adsk.fusion.FeatureOperations.JoinFeatureOperation, b)
    pl_x = _plane_at_x(root, -5.6)
    sk_p = root.sketches.add(pl_x)
    sk_p.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_p, -5.6, 0.0, 1.4), 1.0025)
    _extrude_dir(root, sk_p, sk_p.profiles.item(0), 0.22, (1, 0, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    sk_b = root.sketches.add(pl_x)
    for k in range(6):
        ang = math.radians(30 + 60 * k)
        sk_b.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_b, -5.6, 1.6 * math.cos(ang), 1.4 + 1.6 * math.sin(ang)), 0.17)
    coll = adsk.core.ObjectCollection.create()
    for p in sk_b.profiles:
        coll.add(p)
    _extrude_dir(root, sk_b, coll, 1.0, (1, 0, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _find_body(root, 'CoreA_Shoulder')
    pl = _offset_plane(root, 2.8)
    sk = root.sketches.add(pl)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 2.6075)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 2.35)
    ei = root.features.extrudeFeatures.createInput(_ring_profile(sk), adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.72))
    ei.participantBodies = [b]
    root.features.extrudeFeatures.add(ei)
    _cut_circles(root, b, 2.8, [(0.0, 0.0, 2.01)], -2.8)
    standoff_pts = [(3.5 * math.cos(math.radians(a)), 3.5 * math.sin(math.radians(a)), 0.255) for a in (52, 81, 110)]
    _cut_circles(root, b, 2.8, standoff_pts, -2.8)
    _box_body(root, 2.4, -3.0, 0.0, 4.4, 3.0, 2.8, None, adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _SHOWME_POLY_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    pl = _offset_plane(root, 3.5)
    sk = root.sketches.add(pl)
    pts = []
    for i in range(10):
        a = math.radians(90.0 + 180.0 * i / 9.0)
        pts.append((1.90 * math.cos(a), 1.90 * math.sin(a)))
    for i in range(10):
        a = math.radians(-90.0 + 180.0 * i / 9.0)
        pts.append((16.0 + 1.90 * math.cos(a), 1.90 * math.sin(a)))
    _draw_poly(sk, pts)
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(2.4), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    b = ext.bodies.item(0)
    b.name = 'Thigh_Shape2'
    pts_b = [(1.6 * math.cos(math.radians(30 + 60 * k)), 1.6 * math.sin(math.radians(30 + 60 * k)), 0.17) for k in range(6)]
    _cut_circles(root, b, 5.9, pts_b, -2.4)
    _cut_circles(root, b, 3.5, [(0.0, 0.0, 1.0025)], 0.22)
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _find_body(root, 'Thigh_Shape2')
    _box_body(root, 8.0, 0.0, 5.9, 13.0, 1.6, -1.8, None, adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    for z_pl, dist in ((5.9, -0.52), (3.5, 0.52)):
        pl = _offset_plane(root, z_pl)
        sk = root.sketches.add(pl)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(16.0, 0.0, 0), 0.8075)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(16.0, 0.0, 0), 0.68)
        ei = root.features.extrudeFeatures.createInput(_ring_profile(sk), adsk.fusion.FeatureOperations.CutFeatureOperation)
        ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(dist))
        ei.participantBodies = [b]
        root.features.extrudeFeatures.add(ei)
    _cut_circles(root, b, 5.9, [(16.0, 0.0, 0.41)], -2.4)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _SHOWME_POLY_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    pl = _offset_plane(root, 6.2)
    sk = root.sketches.add(pl)
    pts = [
        (14.60, 0.00), (14.79, -0.70), (15.30, -1.21), (16.00, -1.40),
        (16.70, -1.21), (17.21, -0.70), (17.40, 0.00),
        (18.30, 1.50), (19.35, 3.50), (19.80, 5.80), (19.70, 8.20),
        (19.25, 10.40), (18.70, 12.20),
        (16.55, 12.20), (16.55, 9.00), (16.55, 6.00), (16.55, 3.80),
        (15.60, 2.00), (14.60, 0.60),
    ]
    _draw_poly(sk, pts)
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(2.20), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    b = ext.bodies.item(0)
    b.name = 'Calf_Aero_Shell'
    _cut_circles(root, b, 8.4, [(16.0, 0.0, 0.40)], -2.20)
    pl_pin = _plane_at_x(root, 14.6)
    sk_pin = root.sketches.add(pl_pin)
    sk_pin.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_pin, 14.6, 0.0, 7.3), 0.15)
    _extrude_dir(root, sk_pin, sk_pin.profiles.item(0), 2.8, (1, 0, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    pockets = [
        [(18.60, 3.80), (19.25, 4.40), (19.45, 5.70), (18.60, 5.70)],
        [(18.60, 6.10), (19.45, 6.10), (19.35, 7.90), (18.60, 7.90)],
        [(18.60, 8.30), (19.30, 8.30), (18.95, 9.90), (18.60, 9.60)],
    ]
    pl_t = _offset_plane(root, 8.4)
    for pk in pockets:
        sk_t = root.sketches.add(pl_t)
        _draw_poly(sk_t, pk)
        ei = root.features.extrudeFeatures.createInput(sk_t.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
        ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-2.20))
        ei.participantBodies = [b]
        root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _find_body(root, 'Calf_Aero_Shell')
    pl_soc = _plane_at_y(root, 12.2)
    sk_soc = root.sketches.add(pl_soc)
    sk_soc.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_soc, 17.60, 12.20, 7.30), 0.7075)
    _extrude_dir(root, sk_soc, sk_soc.profiles.item(0), 8.0, (0, -1, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    _cut_circles(root, b, 8.4, [(17.60, 5.40, 0.15)], -2.20)
    pl_t = _plane_at_y(root, 4.2)
    sk_t = root.sketches.add(pl_t)
    sk_t.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_t, 17.60, 4.20, 7.30), 0.70)
    ext_tube = _extrude_dir(root, sk_t, sk_t.profiles.item(0), 10.0, (0, 1, 0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    if ext_tube.bodies.count > 0:
        ext_tube.bodies.item(0).name = 'Calf_CF_Tube_Ref'
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _SHOWME_POLY_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    pl = _offset_plane(root, 6.2)
    sk = root.sketches.add(pl)
    pts = [
        (16.55, 12.20), (18.70, 12.20), (18.70, 14.30), (17.90, 15.10),
        (17.20, 15.55), (16.50, 15.55), (16.50, 15.70), (16.70, 16.00),
        (16.50, 16.49), (16.00, 16.70), (15.50, 16.49), (15.30, 16.00),
        (15.50, 15.70), (15.50, 15.55), (14.80, 15.55), (15.20, 14.60),
        (16.20, 13.60),
    ]
    _draw_poly(sk, pts)
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(2.20), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    fm = ext.bodies.item(0)
    fm.name = 'Calf_Ankle_Cradle'
    pl_soc = _plane_at_y(root, 12.2)
    sk_soc = root.sketches.add(pl_soc)
    sk_soc.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_soc, 17.60, 12.20, 7.30), 0.7075)
    _extrude_dir(root, sk_soc, sk_soc.profiles.item(0), 2.0, (0, 1, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, fm)
    _cut_circles(root, fm, 8.4, [(17.60, 13.20, 0.15), (16.40, 14.80, 0.40), (16.00, 16.00, 0.21)], -2.20)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    for b in root.bRepBodies:
        bb = b.boundingBox
        print(b.name, round((bb.maxPoint.x - bb.minPoint.x) * 10, 2))
    if app.activeViewport:
        app.activeViewport.fit()
""",
]

SHOWME_2A2 = [
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _cyl_body(root, 0.0, 0.0, 0.0, 1.15, 1.3, 'Pulley_20T_Ref')
    _cyl_body(root, 0.0, 0.0, 0.0, 2.0, 0.4, None, adsk.fusion.FeatureOperations.JoinFeatureOperation, b)
    pts = [(1.6 * math.cos(math.radians(30 + 60 * k)), 1.6 * math.sin(math.radians(30 + 60 * k)), 0.17) for k in range(6)]
    _cut_circles(root, b, 0.4, pts, -0.4)
    _cut_circles(root, b, 0.0, [(0.0, 0.0, 1.0025)], 0.22)
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _cyl_body(root, 16.0, 0.0, 0.0, 1.65, 1.3, 'Pulley_30T_Ref')
    _cut_circles(root, b, 1.3, [(16.0, 0.0, 0.40)], -1.3)
    pl_p = _plane_at_y(root, -1.65)
    sk_p = root.sketches.add(pl_p)
    sk_p.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_p, 16.0, -1.65, 0.65), 0.15)
    _extrude_dir(root, sk_p, sk_p.profiles.item(0), 3.3, (0, 1, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = 'HTD3M_405_Belt_Path'
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0.0, 0.0, 0), 0.955)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(16.0, 0.0, 0), 1.4325)
    sk.sketchCurves.sketchLines.addByTwoPoints(adsk.core.Point3D.create(0.0, 0.955, 0), adsk.core.Point3D.create(16.0, 1.4325, 0))
    sk.sketchCurves.sketchLines.addByTwoPoints(adsk.core.Point3D.create(0.0, -0.955, 0), adsk.core.Point3D.create(16.0, -1.4325, 0))
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _box_body(root, 8.6, 2.0, 0.0, 2.4, 1.4, 0.6, 'Tensioner_Swing_Arm')
    _cyl_body(root, 8.6, 2.0, 0.6, 0.40, 1.05, None, adsk.fusion.FeatureOperations.JoinFeatureOperation, b)
    _cut_circles(root, b, 1.65, [(8.0, 2.0, 0.22), (8.6, 2.0, 0.22), (9.2, 2.0, 0.22)], -1.65)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _box_body(root, 8.6, 2.0, -0.8, 3.6, 2.0, 0.8, 'Tensioner_Mount_Plate')
    _cut_circles(root, b, 0.0, [(8.0, 2.0, 0.22), (9.2, 2.0, 0.22)], -0.8)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _SHOWME_POLY_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sk = root.sketches.add(root.xYConstructionPlane)
    cx, cy = 16.0, -5.0
    r_out, r_root, n_lugs = 1.40, 1.22, 13
    pts = [(cx + r_root, cy + 0.45), (cx - r_root, cy + 0.45)]
    step = 180.0 / n_lugs
    for i in range(n_lugs):
        a_mid = 180.0 + (i + 0.5) * step
        a0 = math.radians(a_mid - 4.0)
        a1 = math.radians(a_mid + 4.0)
        pts.append((cx + r_root * math.cos(a0), cy + r_root * math.sin(a0)))
        pts.append((cx + r_out * math.cos(a0), cy + r_out * math.sin(a0)))
        pts.append((cx + r_out * math.cos(a1), cy + r_out * math.sin(a1)))
        pts.append((cx + r_root * math.cos(a1), cy + r_root * math.sin(a1)))
    _draw_poly(sk, pts)
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(2.4), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    b = ext.bodies.item(0)
    b.name = 'FootA_TPU_Tire'
    _cut_circles(root, b, 2.4, [(16.0, -5.0, 0.715)], -2.4)
    _box_body(root, 16.0, -4.75, 2.4, 1.03, 0.50, -2.4, None, adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    blk = _box_body(root, 0.0, -5.0, 0.0, 2.0, 1.6, 0.6, 'Hardstop_Block_PA6')
    _cut_circles(root, blk, 0.6, [(-0.6, -5.0, 0.17), (0.6, -5.0, 0.17)], -0.6)
    _box_body(root, 0.0, -5.0, 0.6, 2.0, 1.6, 0.2, 'Hardstop_Bumper_TPU')
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    print('2A-2 bodies:', root.bRepBodies.count)
    if app.activeViewport:
        app.activeViewport.fit()
""",
]

SHOWME_2A3 = [
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    _box_body(root, 0.0, 0.0, 0.0, 2.0, 2.0, 60.0, 'Profile_2020_600mm')
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    _box_body(root, 0.0, 1.4, 5.0, 1.2, 0.8, 50.0, 'Rail_MGN12H_500mm')
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    _box_body(root, 0.0, 2.05, 27.3, 2.7, 1.0, 4.54, 'MGN12H_Carriage')
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    _box_body(root, 0.0, 2.95, 25.0, 9.2, 0.8, 9.2, 'Hip_Carriage_Plate')
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _find_body(root, 'Hip_Carriage_Plate')
    pl = _plane_at_y(root, 3.35)
    sk = root.sketches.add(pl)
    for dx in (-1.0, 1.0):
        for dz in (-0.75, 0.75):
            sk.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk, dx, 3.35, 29.6 + dz), 0.17)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    _extrude_dir(root, sk, coll, 0.8, (0, -1, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    sk_cb = root.sketches.add(pl)
    for dx in (-1.0, 1.0):
        for dz in (-0.75, 0.75):
            sk_cb.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_cb, dx, 3.35, 29.6 + dz), 0.30)
    coll_cb = adsk.core.ObjectCollection.create()
    for p in sk_cb.profiles:
        coll_cb.add(p)
    _extrude_dir(root, sk_cb, coll_cb, 0.33, (0, -1, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _find_body(root, 'Hip_Carriage_Plate')
    pl = _plane_at_y(root, 3.35)
    sk = root.sketches.add(pl)
    for k in range(6):
        ang = math.radians(60 * k)
        sk.sketchCurves.sketchCircles.addByCenterRadius(
            _pt(sk, 3.8 * math.cos(ang), 3.35, 29.6 + 3.8 * math.sin(ang)),
            0.20,
        )
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    _extrude_dir(root, sk, coll, 0.7, (0, -1, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _find_body(root, 'Hip_Carriage_Plate')
    _box_body(root, -3.5, 2.10, 25.0, 0.5, 1.10, 9.2, None, adsk.fusion.FeatureOperations.JoinFeatureOperation, b)
    _box_body(root, 3.5, 2.10, 25.0, 0.5, 1.10, 9.2, None, adsk.fusion.FeatureOperations.JoinFeatureOperation, b)
    _box_body(root, 0.0, 1.4, 4.2, 2.0, 1.4, 0.8, 'Jig_Bottom_TPU_Stop')
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    print('2A-3 bodies:', root.bRepBodies.count)
    if app.activeViewport:
        app.activeViewport.fit()
""",
]
