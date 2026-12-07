"""Pre-verified cm-unit Fusion 360 ghostScript and showMeScript strings for Track ENV (ICD Dummies v2.4)."""

from __future__ import annotations

from cad.cadpilot.common import FUSION_GHOST_HDR, FUSION_SHOWME_HDR

GHOST_ENV1 = (
    FUSION_GHOST_HDR
    + """
def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    cg, tb = _ghost_init(design.rootComponent)

    act = _cyl_z(tb, 0.0, 0.0, 0.0, 5.0, 4.25)
    pilot = _cyl_z(tb, 0.0, 0.0, 5.0, 5.2, 1.0)
    _add_ghost(cg, act, (95, 165, 225, 42))
    _add_ghost(cg, pilot, (120, 205, 155, 52))

    modport = _box(tb, 12.0, 0.0, 0.0, 1.0, 8.0, 8.0)
    _add_ghost(cg, modport, (220, 165, 95, 42))
    if app.activeViewport:
        app.activeViewport.refresh()
"""
)

SHOWME_ENV1 = [
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    _cyl_body(root, 0.0, 0.0, 0.0, 4.25, 5.0, 'Actuator_QDD_Env')
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Actuator_QDD_Env')
    _cyl_body(root, 0.0, 0.0, 5.0, 1.0, 0.2, None, adsk.fusion.FeatureOperations.JoinFeatureOperation, body)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Actuator_QDD_Env')
    pts = [(3.8 * math.cos(math.radians(60 * k)), 3.8 * math.sin(math.radians(60 * k)), 0.17) for k in range(6)]
    _cut_circles(root, body, 0.0, pts, 0.8)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Actuator_QDD_Env')
    pts = [(1.6 * math.cos(math.radians(30 + 60 * k)), 1.6 * math.sin(math.radians(30 + 60 * k)), 0.17) for k in range(6)]
    _cut_circles(root, body, 5.0, pts, -0.6)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Actuator_QDD_Env')
    sk = root.sketches.add(_offset_plane(root, 1.15))
    for ang_deg in (30.0, 210.0):
        c, s = math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))
        nx, ny = -s, c
        pts = [
            (3.75 * c - 0.75 * nx, 3.75 * s - 0.75 * ny),
            (4.35 * c - 0.75 * nx, 4.35 * s - 0.75 * ny),
            (4.35 * c + 0.75 * nx, 4.35 * s + 0.75 * ny),
            (3.75 * c + 0.75 * nx, 3.75 * s + 0.75 * ny),
        ]
        for i in range(4):
            p0, p1 = pts[i], pts[(i + 1) % 4]
            sk.sketchCurves.sketchLines.addByTwoPoints(adsk.core.Point3D.create(p0[0], p0[1], 0), adsk.core.Point3D.create(p1[0], p1[1], 0))
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-1.15))
    ei.participantBodies = [body]
    root.features.extrudeFeatures.add(ei)
    sk_u = root.sketches.add(_offset_plane(root, 1.00))
    cu, su = math.cos(math.radians(120.0)), math.sin(math.radians(120.0))
    nxu, nyu = -su, cu
    ux, uy = -0.35, 3.60
    upts = [
        (ux - 0.60 * nxu, uy - 0.60 * nyu),
        (ux + 1.00 * cu - 0.60 * nxu, uy + 1.00 * su - 0.60 * nyu),
        (ux + 1.00 * cu + 0.60 * nxu, uy + 1.00 * su + 0.60 * nyu),
        (ux + 0.60 * nxu, uy + 0.60 * nyu),
    ]
    for i in range(4):
        p0, p1 = upts[i], upts[(i + 1) % 4]
        sk_u.sketchCurves.sketchLines.addByTwoPoints(adsk.core.Point3D.create(p0[0], p0[1], 0), adsk.core.Point3D.create(p1[0], p1[1], 0))
    eu = root.features.extrudeFeatures.createInput(sk_u.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
    eu.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.70))
    eu.participantBodies = [body]
    root.features.extrudeFeatures.add(eu)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    _box_body(root, 12.0, 0.0, 0.0, 8.0, 8.0, 1.0, 'ModPort_TopDeck_Env')
    if app.activeViewport:
        app.activeViewport.fit()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'ModPort_TopDeck_Env')
    m4_pts = [(12.0 + dx, dy, 0.28) for dx in (-2.0, 2.0) for dy in (-2.0, 2.0)]
    _cut_circles(root, body, 1.0, m4_pts, -0.6)
    pin_pts = [(12.0, -2.5, 0.253), (12.0, 2.5, 0.253)]
    _cut_circles(root, body, 1.0, pin_pts, -0.5)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    FUSION_SHOWME_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    for b in root.bRepBodies:
        bb = b.boundingBox
        dx = (bb.maxPoint.x - bb.minPoint.x) * 10.0
        dy = (bb.maxPoint.y - bb.minPoint.y) * 10.0
        dz = (bb.maxPoint.z - bb.minPoint.z) * 10.0
        print(f'{b.name}: {dx:.2f} x {dy:.2f} x {dz:.2f} mm')
    if app.activeViewport:
        app.activeViewport.fit()
""",
]
