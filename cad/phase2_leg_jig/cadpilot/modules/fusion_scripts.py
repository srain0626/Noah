"""Pre-verified cm-unit Fusion 360 ghostScript and showMeScript strings for Phase 2A (NOMAD v2.4)."""

from __future__ import annotations

from cad.cadpilot.common import FUSION_GHOST_HDR, FUSION_SHOWME_HDR

GHOST_2A1 = (
    FUSION_GHOST_HDR
    + """
def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    cg, tb = _ghost_init(design.rootComponent)

    core = _box(tb, 0.0, 0.0, 0.0, 2.8, 9.0, 9.0)
    thigh = _box(tb, 8.0, 0.0, 3.5, 5.9, 18.6, 3.8)
    calf = _box(tb, 16.0, 8.0, 6.2, 7.8, 2.8, 18.0)
    _add_ghost(cg, core, (95, 165, 225, 40))
    _add_ghost(cg, thigh, (120, 200, 155, 42))
    _add_ghost(cg, calf, (220, 165, 95, 42))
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
    tens = _cyl_z(tb, 8.0, 2.0, 0.0, 1.1, 0.9)
    foot = tb.createSphere(adsk.core.Point3D.create(16.0, -5.0, 1.4), 1.4)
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
    standoff_pts = [(3.5 * math.cos(math.radians(a)), 3.5 * math.sin(math.radians(a)), 0.255) for a in (52, 81, 110)]
    _cut_circles(root, b, 2.8, standoff_pts, -2.8)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _box_body(root, 8.0, 0.0, 3.5, 19.6, 3.8, 2.4, 'Thigh_Shape2')
    pts = [(1.6 * math.cos(math.radians(30 + 60 * k)), 1.6 * math.sin(math.radians(30 + 60 * k)), 0.17) for k in range(6)]
    _cut_circles(root, b, 5.9, pts, -2.4)
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _find_body(root, 'Thigh_Shape2')
    _box_body(root, 8.0, 0.0, 5.9, 13.0, 1.6, -1.8, None, adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    pl = _offset_plane(root, 5.9)
    sk = root.sketches.add(pl)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(16.0, 0.0, 0), 0.8075)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(16.0, 0.0, 0), 0.68)
    ei = root.features.extrudeFeatures.createInput(_ring_profile(sk), adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.52))
    ei.participantBodies = [b]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _box_body(root, 16.0, 1.6, 6.2, 2.8, 6.0, 1.6, 'Calf_Dogleg_Fork')
    _cut_circles(root, b, 7.8, [(16.0, 0.0, 0.40)], -1.6)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _find_body(root, 'Calf_Dogleg_Fork')
    pl1 = _plane_at_y(root, 4.4)
    sk1 = root.sketches.add(pl1)
    sk1.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk1, 16.0, 4.4, 7.0), 1.0)
    _extrude_dir(root, sk1, sk1.profiles.item(0), 4.7, (0, 1, 0), adsk.fusion.FeatureOperations.JoinFeatureOperation, b)
    pl2 = _plane_at_y(root, 9.1)
    sk2 = root.sketches.add(pl2)
    sk2.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk2, 16.0, 9.1, 7.0), 0.7075)
    _extrude_dir(root, sk2, sk2.profiles.item(0), 4.0, (0, -1, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, b)
    pl3 = _plane_at_y(root, 5.1)
    sk3 = root.sketches.add(pl3)
    sk3.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk3, 16.0, 5.1, 7.0), 0.70)
    ext_tube = _extrude_dir(root, sk3, sk3.profiles.item(0), 10.0, (0, 1, 0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    if ext_tube.bodies.count > 0:
        ext_tube.bodies.item(0).name = 'Calf_CF_Tube_Ref'
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    pl = _plane_at_y(root, 14.0)
    sk = root.sketches.add(pl)
    sk.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk, 16.0, 14.0, 7.0), 1.1)
    ext = _extrude_dir(root, sk, sk.profiles.item(0), 2.8, (0, 1, 0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    fm = ext.bodies.item(0) if ext.bodies.count > 0 else _find_body(root, 'Calf_FootA_Mount')
    if fm is not None:
        fm.name = 'Calf_FootA_Mount'
    pl_soc = _plane_at_y(root, 14.0)
    sk_soc = root.sketches.add(pl_soc)
    sk_soc.sketchCurves.sketchCircles.addByCenterRadius(_pt(sk_soc, 16.0, 14.0, 7.0), 0.7075)
    _extrude_dir(root, sk_soc, sk_soc.profiles.item(0), 1.2, (0, 1, 0), adsk.fusion.FeatureOperations.CutFeatureOperation, fm)
    _cut_circles(root, fm, 8.1, [(16.0, 16.0, 0.30)], -2.2)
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
    pts = [(1.6 * math.cos(math.radians(30 + 60 * k)), 1.6 * math.sin(math.radians(30 + 60 * k)), 0.17) for k in range(6)]
    _cyl_body(root, 0.0, 0.0, 0.0, 2.0, 0.4, None, adsk.fusion.FeatureOperations.JoinFeatureOperation, b)
    _cut_circles(root, b, 0.4, pts, -0.4)
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _cyl_body(root, 16.0, 0.0, 0.0, 1.65, 1.3, 'Pulley_30T_Ref')
    _cut_circles(root, b, 1.3, [(16.0, 0.0, 0.40)], -1.3)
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
    b = _cyl_body(root, 8.0, 2.0, 0.0, 0.9, 1.1, 'Tensioner_Eccentric_Cam')
    _cut_circles(root, b, 1.1, [(8.6, 2.0, 0.25)], -1.1)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _box_body(root, 8.0, 2.0, -0.8, 3.6, 2.0, 0.8, 'Tensioner_Mount_Plate')
    _cut_circles(root, b, 0.0, [(8.0, 2.0, 0.22)], -0.8)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    b = _cyl_body(root, 16.0, -5.0, 0.0, 1.4, 2.8, 'FootA_TPU_Pad')
    _cut_circles(root, b, 2.8, [(16.0, -5.0, 0.30)], -1.2)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    _box_body(root, 0.0, -5.0, 0.0, 2.0, 1.6, 0.6, 'Hardstop_Block_PA6')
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
