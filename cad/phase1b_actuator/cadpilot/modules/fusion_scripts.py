"""Pre-verified cm-unit Fusion 360 ghostScript and showMeScript strings for Phase 1B (Act-B v2.4)."""

from __future__ import annotations

GHOST_1B1 = """import adsk.core, adsk.fusion

def _box(tb, cx, cy, z0, z1, w, d):
    return tb.createBox(
        adsk.core.OrientedBoundingBox3D.create(
            adsk.core.Point3D.create(cx, cy, (z0 + z1) * 0.5),
            adsk.core.Vector3D.create(1, 0, 0),
            adsk.core.Vector3D.create(0, 1, 0),
            w, d, abs(z1 - z0),
        )
    )

def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    cgs = root.customGraphicsGroups
    for i in range(cgs.count - 1, -1, -1):
        if cgs.item(i).id == '__CADPILOT_GHOST__':
            cgs.item(i).deleteMe()
    cg = cgs.add()
    cg.id = '__CADPILOT_GHOST__'
    tb = adsk.fusion.TemporaryBRepManager.get()

    coupon = _box(tb, 0.0, 0.0, 0.0, 0.8, 9.0, 9.0)
    hole = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, -0.05), 3.10, adsk.core.Point3D.create(0, 0, 0.85), 3.10)
    tb.booleanOperation(coupon, hole, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    c1 = adsk.core.Color.create(110, 165, 225, 42)
    e1 = cg.addBRepBody(coupon)
    e1.color = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c1, c1, c1, c1, 0.2, 0.2)
    e1.isSelectable = False

    stator = tb.createCylinderOrCone(adsk.core.Point3D.create(10.5, 0, 0.0), 2.5, adsk.core.Point3D.create(10.5, 0, 2.0), 2.5)
    shaft = tb.createCylinderOrCone(adsk.core.Point3D.create(10.5, 0, -0.6), 0.25, adsk.core.Point3D.create(10.5, 0, 3.6), 0.25)
    c2 = adsk.core.Color.create(210, 145, 95, 50)
    eff2 = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c2, c2, c2, c2, 0.2, 0.22)
    for b in (stator, shaft):
        e = cg.addBRepBody(b)
        e.color = eff2
        e.isSelectable = False
    if app.activeViewport:
        app.activeViewport.refresh()
"""

GHOST_1B2 = """import adsk.core, adsk.fusion

def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    cgs = root.customGraphicsGroups
    for i in range(cgs.count - 1, -1, -1):
        if cgs.item(i).id == '__CADPILOT_GHOST__':
            cgs.item(i).deleteMe()
    cg = cgs.add()
    cg.id = '__CADPILOT_GHOST__'
    tb = adsk.fusion.TemporaryBRepManager.get()

    ring = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 3.05), 4.25, adsk.core.Point3D.create(0, 0, 4.25), 4.25)
    bore = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 3.00), 3.24, adsk.core.Point3D.create(0, 0, 4.30), 3.24)
    tb.booleanOperation(ring, bore, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    c_ring = adsk.core.Color.create(100, 160, 220, 38)
    er = cg.addBRepBody(ring)
    er.color = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c_ring, c_ring, c_ring, c_ring, 0.2, 0.2)
    er.isSelectable = False

    sun = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 3.05), 0.65, adsk.core.Point3D.create(0, 0, 4.25), 0.65)
    c_sun = adsk.core.Color.create(230, 140, 70, 58)
    es = cg.addBRepBody(sun)
    es.color = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c_sun, c_sun, c_sun, c_sun, 0.2, 0.25)
    es.isSelectable = False
    if app.activeViewport:
        app.activeViewport.refresh()
"""

GHOST_1B3 = """import adsk.core, adsk.fusion

def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    cgs = root.customGraphicsGroups
    for i in range(cgs.count - 1, -1, -1):
        if cgs.item(i).id == '__CADPILOT_GHOST__':
            cgs.item(i).deleteMe()
    cg = cgs.add()
    cg.id = '__CADPILOT_GHOST__'
    tb = adsk.fusion.TemporaryBRepManager.get()

    cap = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 4.25), 4.25, adsk.core.Point3D.create(0, 0, 5.0), 4.25)
    hole = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 4.20), 3.10, adsk.core.Point3D.create(0, 0, 5.05), 3.10)
    tb.booleanOperation(cap, hole, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    c_cap = adsk.core.Color.create(105, 165, 225, 38)
    ec = cg.addBRepBody(cap)
    ec.color = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c_cap, c_cap, c_cap, c_cap, 0.2, 0.2)
    ec.isSelectable = False

    hub = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 4.30), 2.499, adsk.core.Point3D.create(0, 0, 5.0), 2.499)
    pilot = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 5.0), 0.9975, adsk.core.Point3D.create(0, 0, 5.2), 0.9975)
    c_hub = adsk.core.Color.create(120, 200, 155, 52)
    eff = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c_hub, c_hub, c_hub, c_hub, 0.2, 0.24)
    for b in (hub, pilot):
        e = cg.addBRepBody(b)
        e.color = eff
        e.isSelectable = False
    if app.activeViewport:
        app.activeViewport.refresh()
"""

GHOST_1B4 = """import adsk.core, adsk.fusion

def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    cgs = root.customGraphicsGroups
    for i in range(cgs.count - 1, -1, -1):
        if cgs.item(i).id == '__CADPILOT_GHOST__':
            cgs.item(i).deleteMe()
    cg = cgs.add()
    cg.id = '__CADPILOT_GHOST__'
    tb = adsk.fusion.TemporaryBRepManager.get()

    cover = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 0.0), 4.25, adsk.core.Point3D.create(0, 0, 1.15), 4.25)
    c_cov = adsk.core.Color.create(95, 160, 225, 38)
    e1 = cg.addBRepBody(cover)
    e1.color = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c_cov, c_cov, c_cov, c_cov, 0.2, 0.2)
    e1.isSelectable = False

    housing = tb.createCylinderOrCone(adsk.core.Point3D.create(0, 0, 1.15), 4.25, adsk.core.Point3D.create(0, 0, 3.05), 4.25)
    c_hs = adsk.core.Color.create(160, 165, 175, 28)
    e2 = cg.addBRepBody(housing)
    e2.color = adsk.fusion.CustomGraphicsBasicMaterialColorEffect.create(c_hs, c_hs, c_hs, c_hs, 0.2, 0.16)
    e2.isSelectable = False
    if app.activeViewport:
        app.activeViewport.refresh()
"""

_COMMON_HDR = """import adsk.core, adsk.fusion, math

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
"""

SHOWME_1B1 = [
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = 'Coupon_Base_Sk'
    sk.sketchCurves.sketchLines.addCenterPointRectangle(adsk.core.Point3D.create(0, 0, 0), adsk.core.Point3D.create(4.5, 4.5, 0))
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(0.8), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ext.bodies.item(0).name = 'Coupon_Base'
    if app.activeViewport:
        app.activeViewport.fit()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Coupon_Base')
    pl = _offset_plane(root, 0.8)
    sk = root.sketches.add(pl)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 3.2575)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 3.10)
    p_in = min(sk.profiles, key=lambda p: p.areaProperties().area)
    p_ring = _ring_profile(sk)
    c_thru = adsk.core.ObjectCollection.create()
    c_thru.add(p_in)
    ei1 = root.features.extrudeFeatures.createInput(c_thru, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei1.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.8))
    ei1.participantBodies = [body]
    root.features.extrudeFeatures.add(ei1)
    ei2 = root.features.extrudeFeatures.createInput(p_ring, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei2.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.72))
    ei2.participantBodies = [body]
    root.features.extrudeFeatures.add(ei2)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Coupon_Base')
    pl = _offset_plane(root, 0.8)
    sk = root.sketches.add(pl)
    for x, d in [(-1.8, 1.010), (0.0, 1.015), (1.8, 1.020)]:
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(x, 3.8, 0), d * 0.5)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.42))
    ei.participantBodies = [body]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Coupon_Base')
    pl = _offset_plane(root, 0.8)
    sk = root.sketches.add(pl)
    for x, d in [(-1.4, 0.505), (0.0, 0.507), (1.4, 0.510)]:
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(x, -3.8, 0), d * 0.5)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.80))
    ei.participantBodies = [body]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Coupon_Base')
    pl_boss = _offset_plane(root, 0.8)
    sk_b = root.sketches.add(pl_boss)
    for x in (-3.8, 3.8):
        sk_b.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(x, 0, 0), 0.45)
    cb = adsk.core.ObjectCollection.create()
    for p in sk_b.profiles:
        cb.add(p)
    eb = root.features.extrudeFeatures.createInput(cb, adsk.fusion.FeatureOperations.JoinFeatureOperation)
    eb.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.4))
    eb.participantBodies = [body]
    root.features.extrudeFeatures.add(eb)
    pl_top = _offset_plane(root, 1.2)
    sk_h = root.sketches.add(pl_top)
    for x in (-3.8, 3.8):
        sk_h.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(x, 0, 0), 0.20)
    ch = adsk.core.ObjectCollection.create()
    for p in sk_h.profiles:
        ch.add(p)
    eh = root.features.extrudeFeatures.createInput(ch, adsk.fusion.FeatureOperations.CutFeatureOperation)
    eh.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.70))
    eh.participantBodies = [body]
    root.features.extrudeFeatures.add(eh)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    body = _find_body(root, 'Coupon_Base')
    edges = adsk.core.ObjectCollection.create()
    for e in body.edges:
        p0, p1 = e.startVertex.geometry, e.endVertex.geometry
        if abs(p0.z - 1.2) < 1e-3 and abs(p1.z - 1.2) < 1e-3 and abs(e.length - 2.0 * math.pi * 0.20) < 0.05:
            edges.add(e)
    if edges.count > 0:
        ci = root.features.chamferFeatures.createInput2()
        ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, adsk.core.ValueInput.createByReal(0.05), False)
        root.features.chamferFeatures.add(ci)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(10.5, 0, 0), 2.5)
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(2.0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    motor = ext.bodies.item(0)
    motor.name = 'Motor_5010_Ref'
    sk_s = root.sketches.add(root.xYConstructionPlane)
    sk_s.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(10.5, 0, 0), 0.25)
    ei_f = root.features.extrudeFeatures.createInput(sk_s.profiles.item(0), adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ei_f.setDistanceExtent(False, adsk.core.ValueInput.createByReal(3.6))
    ei_f.participantBodies = [motor]
    root.features.extrudeFeatures.add(ei_f)
    ei_r = root.features.extrudeFeatures.createInput(sk_s.profiles.item(0), adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ei_r.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.4))
    ei_r.participantBodies = [motor]
    root.features.extrudeFeatures.add(ei_r)
    if app.activeViewport:
        app.activeViewport.fit()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, _root = _init()
    if app.activeViewport:
        app.activeViewport.fit()
""",
]

SHOWME_1B2_STEP1 = (
    _COMMON_HDR
    + """
def _inv(a):
    return math.tan(a) - a

def _solve_inv(t, a0):
    a = a0
    for _ in range(40):
        e = _inv(a) - t
        if abs(e) < 1e-13:
            break
        a -= e / (math.tan(a) ** 2)
    return a

def _single_poly_mm(z_teeth, xn, is_int, phase_deg, clr_mm, bl_mm, n_inv=4):
    mt = 0.90
    alpha_n = math.radians(20.0)
    beta = math.radians(22.0)
    mn = mt * math.cos(beta)
    alpha_t = math.atan(math.tan(alpha_n) / math.cos(beta))
    d = mt * z_teeth
    rp = 0.5 * d
    rb = rp * math.cos(alpha_t)
    c = math.radians(phase_deg)
    if not is_int:
        r_tip = 0.5 * (d + 2.0 * mn * (1.0 + xn)) - clr_mm
        r_root = 0.5 * (d - 2.0 * mn * (1.25 - xn)) - clr_mm
        s_t = mt * (math.pi * 0.5 + 2.0 * xn * math.tan(alpha_n)) - bl_mm
        hab = (s_t * 0.5) / rp + _inv(alpha_t)
        r0 = max(r_root, rb)
        flank = [
            (r0 + (r_tip - r0) * i / (n_inv - 1), _inv(math.acos(min(1.0, rb / (r0 + (r_tip - r0) * i / (n_inv - 1))))))
            for i in range(n_inv)
        ]
        r_embed = r_root - 0.35
        pts = [(r_embed * math.cos(c - hab), r_embed * math.sin(c - hab))]
        if r_root < rb - 1e-4:
            pts.append((r_root * math.cos(c - hab), r_root * math.sin(c - hab)))
        for r, ia in flank:
            ang = c - (hab - ia)
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        for r, ia in reversed(flank):
            ang = c + (hab - ia)
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        if r_root < rb - 1e-4:
            pts.append((r_root * math.cos(c + hab), r_root * math.sin(c + hab)))
        pts.append((r_embed * math.cos(c + hab), r_embed * math.sin(c + hab)))
        return pts, r_root, r_tip
    else:
        r_tip = 0.5 * (d - 2.0 * mn * (1.0 - xn)) + clr_mm
        r_root = 0.5 * (d + 2.0 * mn * (1.25 + xn)) + clr_mm
        e_t = mt * (math.pi * 0.5 + 2.0 * xn * math.tan(alpha_n)) + bl_mm
        hab = (e_t * 0.5) / rp + _inv(alpha_t)
        r0 = max(r_tip, rb)
        flank = [
            (r0 + (r_root - r0) * i / (n_inv - 1), _inv(math.acos(min(1.0, rb / (r0 + (r_root - r0) * i / (n_inv - 1))))))
            for i in range(n_inv)
        ]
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

def _draw_poly_cm(sk, pts_mm):
    sk.isComputeDeferred = True
    try:
        lines = sk.sketchCurves.sketchLines
        p0 = adsk.core.Point3D.create(pts_mm[0][0] * 0.1, pts_mm[0][1] * 0.1, 0)
        p1 = adsk.core.Point3D.create(pts_mm[1][0] * 0.1, pts_mm[1][1] * 0.1, 0)
        first = lines.addByTwoPoints(p0, p1)
        prev = first
        for x, y in pts_mm[2:]:
            prev = lines.addByTwoPoints(prev.endSketchPoint, adsk.core.Point3D.create(x * 0.1, y * 0.1, 0))
        lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)
    finally:
        sk.isComputeDeferred = False

def _loft_single_to_temp(root, tb, pts0, z0_mm, pts1, z1_mm):
    pl0 = _offset_plane(root, z0_mm * 0.1)
    pl1 = _offset_plane(root, z1_mm * 0.1)
    sk0 = root.sketches.add(pl0)
    _draw_poly_cm(sk0, pts0)
    sk1 = root.sketches.add(pl1)
    _draw_poly_cm(sk1, pts1)
    li = root.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    li.loftSections.add(sk0.profiles.item(0))
    li.loftSections.add(sk1.profiles.item(0))
    li.isSolid = True
    feat = root.features.loftFeatures.add(li)
    temp = tb.copy(feat.bodies.item(0))
    feat.deleteMe()
    sk1.deleteMe()
    sk0.deleteMe()
    pl1.deleteMe()
    pl0.deleteMe()
    return temp

def _hollow_cyl(tb, z0_cm, z1_cm, r_out_cm, r_in_cm):
    outer = tb.createCylinderOrCone(
        adsk.core.Point3D.create(0, 0, z0_cm), r_out_cm,
        adsk.core.Point3D.create(0, 0, z1_cm), r_out_cm,
    )
    inner = tb.createCylinderOrCone(
        adsk.core.Point3D.create(0, 0, z0_cm - 0.02), r_in_cm,
        adsk.core.Point3D.create(0, 0, z1_cm + 0.02), r_in_cm,
    )
    tb.booleanOperation(outer, inner, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    return outer

def _build_ext_gear_temp(root, tb, z_teeth, xn, tw_deg, phase_deg, bore_mm, dx_mm=0.0):
    pts_lo0, r_root, _ = _single_poly_mm(z_teeth, xn, False, phase_deg, 0.0, 0.06)
    pts_apex, _, _ = _single_poly_mm(z_teeth, xn, False, phase_deg + tw_deg, 0.0, 0.06)
    t_lo = _loft_single_to_temp(root, tb, pts_lo0, 32.5, pts_apex, 37.5)
    t_hi = _loft_single_to_temp(root, tb, pts_apex, 37.5, pts_lo0, 42.5)
    combined = tb.copy(t_lo)
    ok_u = tb.booleanOperation(combined, tb.copy(t_hi), adsk.fusion.BooleanTypes.UnionBooleanType)
    hub = tb.createCylinderOrCone(
        adsk.core.Point3D.create(0, 0, 3.25), r_root * 0.1,
        adsk.core.Point3D.create(0, 0, 4.25), r_root * 0.1,
    )
    bore = tb.createCylinderOrCone(
        adsk.core.Point3D.create(0, 0, 3.20), bore_mm * 0.05,
        adsk.core.Point3D.create(0, 0, 4.30), bore_mm * 0.05,
    )
    tb.booleanOperation(hub, bore, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    z_axis = adsk.core.Vector3D.create(0, 0, 1)
    origin = adsk.core.Point3D.create(0, 0, 0)
    for k in range(z_teeth):
        mat = adsk.core.Matrix3D.create()
        mat.setToRotation(2.0 * math.pi * k / z_teeth, z_axis, origin)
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
        mv.translation = adsk.core.Vector3D.create(dx_mm * 0.1, 0, 0)
        tb.transform(hub, mv)
    return hub

def run(_context: str):
    app, _d, root = _init()
    tb = adsk.fusion.TemporaryBRepManager.get()
    alpha_n = math.radians(20.0)
    beta = math.radians(22.0)
    alpha_t = math.atan(math.tan(alpha_n) / math.cos(beta))
    awt = _solve_inv(_inv(alpha_t) + 2.0 * 0.28 * math.tan(alpha_n) / 42.0, alpha_t)
    a_work = (0.90 * 42.0 * 0.5) * math.cos(alpha_t) / math.cos(awt)

    tan_b = math.tan(beta)
    tw_s = math.degrees(5.0 * tan_b / (0.5 * 0.90 * 12))
    tw_p = -math.degrees(5.0 * tan_b / (0.5 * 0.90 * 30))
    tw_r = -math.degrees(5.0 * tan_b / (0.5 * 0.90 * 72))

    sun_tb = _build_ext_gear_temp(root, tb, 12, 0.28, tw_s, 0.0, 5.05, dx_mm=0.0)
    pln_tb = _build_ext_gear_temp(root, tb, 30, 0.00, tw_p, 6.0, 8.40, dx_mm=a_work)

    r_phase = 2.5
    pts_r_lo0, r_root_r, r_tip_r = _single_poly_mm(72, 0.28, True, r_phase + tw_r * (-0.10 / 5.0), 0.06, 0.06)
    pts_r_lo1, _, _ = _single_poly_mm(72, 0.28, True, r_phase + tw_r * (5.10 / 5.0), 0.06, 0.06)
    sp_lo = _loft_single_to_temp(root, tb, pts_r_lo0, 32.40, pts_r_lo1, 37.60)
    ring_lo = _hollow_cyl(tb, 3.25, 3.75, 4.25, r_tip_r * 0.1)

    pts_r_hi0, _, _ = _single_poly_mm(72, 0.28, True, r_phase + tw_r * (5.10 / 5.0), 0.06, 0.06)
    pts_r_hi1, _, _ = _single_poly_mm(72, 0.28, True, r_phase + tw_r * (-0.10 / 5.0), 0.06, 0.06)
    sp_hi = _loft_single_to_temp(root, tb, pts_r_hi0, 37.40, pts_r_hi1, 42.60)
    ring_hi = _hollow_cyl(tb, 3.75, 4.25, 4.25, r_tip_r * 0.1)

    z_axis = adsk.core.Vector3D.create(0, 0, 1)
    origin = adsk.core.Point3D.create(0, 0, 0)
    for k in range(72):
        mat = adsk.core.Matrix3D.create()
        mat.setToRotation(2.0 * math.pi * k / 72.0, z_axis, origin)
        c_lo = tb.copy(sp_lo)
        tb.transform(c_lo, mat)
        tb.booleanOperation(ring_lo, c_lo, adsk.fusion.BooleanTypes.DifferenceBooleanType)
        c_hi = tb.copy(sp_hi)
        tb.transform(c_hi, mat)
        tb.booleanOperation(ring_hi, c_hi, adsk.fusion.BooleanTypes.DifferenceBooleanType)

    skirt_lo = _hollow_cyl(tb, 3.05, 3.255, 4.25, r_root_r * 0.1)
    tb.booleanOperation(ring_lo, skirt_lo, adsk.fusion.BooleanTypes.UnionBooleanType)

    bf = root.features.baseFeatures.add()
    bf.startEdit()
    try:
        for name, tb_body in [
            ('Sun_12T', sun_tb),
            ('Planet_30T_1', pln_tb),
            ('Ring_72T_Lower', ring_lo),
            ('Ring_72T_Upper', ring_hi),
        ]:
            b = root.bRepBodies.add(tb_body, bf)
            b.name = name
    finally:
        bf.finishEdit()
    if app.activeViewport:
        app.activeViewport.fit()
"""
)

SHOWME_1B2 = [
    SHOWME_1B2_STEP1,
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sun = _find_body(root, 'Sun_12T')
    sk = root.sketches.add(_offset_plane(root, 3.25))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 1.60)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 0.40)
    ei = root.features.extrudeFeatures.createInput(_ring_profile(sk), adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.2))
    ei.participantBodies = [sun]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sun = _find_body(root, 'Sun_12T')
    sk = root.sketches.add(_offset_plane(root, 3.05))
    for k in range(4):
        a = math.radians(90.0 * k + 45.0)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(1.25 * math.cos(a), 1.25 * math.sin(a), 0), 0.16)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.2))
    ei.participantBodies = [sun]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    pl_body = _find_body(root, 'Planet_30T_1')
    for z_cm, dist in [(4.25, -0.4), (3.25, 0.4)]:
        sk = root.sketches.add(_offset_plane(root, z_cm))
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(1.91252, 0, 0), 0.5075)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(1.91252, 0, 0), 0.420)
        ei = root.features.extrudeFeatures.createInput(_ring_profile(sk), adsk.fusion.FeatureOperations.CutFeatureOperation)
        ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(dist))
        ei.participantBodies = [pl_body]
        root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    pl_body = _find_body(root, 'Planet_30T_1')
    ents = adsk.core.ObjectCollection.create()
    ents.add(pl_body)
    ci = root.features.circularPatternFeatures.createInput(ents, root.zConstructionAxis)
    ci.quantity = adsk.core.ValueInput.createByReal(3)
    ci.totalAngle = adsk.core.ValueInput.createByReal(math.radians(360))
    ci.isSymmetric = False
    root.features.circularPatternFeatures.add(ci)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    r1, r2 = _find_body(root, 'Ring_72T_Lower'), _find_body(root, 'Ring_72T_Upper')
    sk = root.sketches.add(_offset_plane(root, 4.25))
    for k in range(6):
        a = math.radians(60.0 * k)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(3.8 * math.cos(a), 3.8 * math.sin(a), 0), 0.17)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-1.2))
    ei.participantBodies = [r1, r2]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    r1, r2 = _find_body(root, 'Ring_72T_Lower'), _find_body(root, 'Ring_72T_Upper')
    sk = root.sketches.add(_offset_plane(root, 3.75))
    for deg in (30.0, 210.0):
        a = math.radians(deg)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(3.8 * math.cos(a), 3.8 * math.sin(a), 0), 0.104)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    for target, dist in [(r1, -0.4), (r2, 0.4)]:
        ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
        ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(dist))
        ei.participantBodies = [target]
        root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, _root = _init()
    if app.activeViewport:
        app.activeViewport.fit()
""",
]

SHOWME_1B3 = [
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sk = root.sketches.add(_offset_plane(root, 4.30))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 2.375)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 0.80)
    ext = root.features.extrudeFeatures.addSimple(_ring_profile(sk), adsk.core.ValueInput.createByReal(0.35), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ext.bodies.item(0).name = 'Planet_Carrier'
    if app.activeViewport:
        app.activeViewport.fit()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    car = _find_body(root, 'Planet_Carrier')
    sk_b = root.sketches.add(_offset_plane(root, 4.30))
    for k in range(3):
        a = math.radians(120.0 * k)
        sk_b.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(1.912 * math.cos(a), 1.912 * math.sin(a), 0), 0.33)
    cb = adsk.core.ObjectCollection.create()
    for p in sk_b.profiles:
        cb.add(p)
    eb = root.features.extrudeFeatures.createInput(cb, adsk.fusion.FeatureOperations.JoinFeatureOperation)
    eb.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.05))
    eb.participantBodies = [car]
    root.features.extrudeFeatures.add(eb)
    sk_p = root.sketches.add(_offset_plane(root, 4.65))
    for k in range(3):
        a = math.radians(120.0 * k)
        sk_p.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(1.912 * math.cos(a), 1.912 * math.sin(a), 0), 0.2535)
    cp = adsk.core.ObjectCollection.create()
    for p in sk_p.profiles:
        cp.add(p)
    ep = root.features.extrudeFeatures.createInput(cp, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ep.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.40))
    ep.participantBodies = [car]
    root.features.extrudeFeatures.add(ep)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sk = root.sketches.add(_offset_plane(root, 4.25))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 4.25)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 3.10)
    ext = root.features.extrudeFeatures.addSimple(_ring_profile(sk), adsk.core.ValueInput.createByReal(0.75), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ext.bodies.item(0).name = 'Output_Bearing_Cap'
    if app.activeViewport:
        app.activeViewport.fit()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    cap = _find_body(root, 'Output_Bearing_Cap')
    sk = root.sketches.add(_offset_plane(root, 4.25))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 3.2575)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 3.10)
    ei = root.features.extrudeFeatures.createInput(_ring_profile(sk), adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.70))
    ei.participantBodies = [cap]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    cap = _find_body(root, 'Output_Bearing_Cap')
    sk = root.sketches.add(_offset_plane(root, 5.00))
    for k in range(6):
        a = math.radians(60.0 * k)
        cx, cy = 3.8 * math.cos(a), 3.8 * math.sin(a)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx, cy, 0), 0.17)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(cx, cy, 0), 0.30)
    c_in = adsk.core.ObjectCollection.create()
    c_cb = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        w = p.boundingBox.maxPoint.x - p.boundingBox.minPoint.x
        if w < 0.45:
            c_in.add(p)
        else:
            c_cb.add(p)
    e1 = root.features.extrudeFeatures.createInput(c_in, adsk.fusion.FeatureOperations.CutFeatureOperation)
    e1.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.75))
    e1.participantBodies = [cap]
    root.features.extrudeFeatures.add(e1)
    e2 = root.features.extrudeFeatures.createInput(c_cb, adsk.fusion.FeatureOperations.CutFeatureOperation)
    e2.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.33))
    e2.participantBodies = [cap]
    root.features.extrudeFeatures.add(e2)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    car = _find_body(root, 'Planet_Carrier')
    sk_j = root.sketches.add(_offset_plane(root, 4.30))
    sk_j.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 2.499)
    sk_j.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 2.30)
    ej = root.features.extrudeFeatures.createInput(_ring_profile(sk_j), adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ej.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.35))
    ej.participantBodies = [car]
    root.features.extrudeFeatures.add(ej)
    sk_f = root.sketches.add(_offset_plane(root, 4.65))
    sk_f.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 2.499)
    ef = root.features.extrudeFeatures.createInput(sk_f.profiles.item(0), adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ef.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.35))
    ef.participantBodies = [car]
    root.features.extrudeFeatures.add(ef)
    sk_p = root.sketches.add(_offset_plane(root, 5.00))
    sk_p.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 0.9975)
    ep = root.features.extrudeFeatures.createInput(sk_p.profiles.item(0), adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ep.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.20))
    ep.participantBodies = [car]
    root.features.extrudeFeatures.add(ep)
    car.name = 'Carrier_Output_Hub'
    if app.activeViewport:
        app.activeViewport.fit()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    hub = _find_body(root, 'Carrier_Output_Hub')
    if hub is None:
        hub = _find_body(root, 'Planet_Carrier')
    sk = root.sketches.add(_offset_plane(root, 5.00))
    for k in range(6):
        a = math.radians(30.0 + 60.0 * k)
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(1.6 * math.cos(a), 1.6 * math.sin(a), 0), 0.20)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.65))
    ei.participantBodies = [hub]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, _root = _init()
    if app.activeViewport:
        app.activeViewport.fit()
""",
]

SHOWME_1B4 = [
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 4.25)
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(1.15), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ext.bodies.item(0).name = 'Rear_PCB_Cover'
    if app.activeViewport:
        app.activeViewport.fit()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    cov = _find_body(root, 'Rear_PCB_Cover')
    sk = root.sketches.add(_offset_plane(root, 1.15))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 3.32)
    ei = root.features.extrudeFeatures.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.95))
    ei.participantBodies = [cov]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    cov = _find_body(root, 'Rear_PCB_Cover')
    sk = root.sketches.add(_offset_plane(root, 0.20))
    for sx, sy in ((1.292, 2.362), (-2.692, 0.062), (-1.292, -2.362), (2.692, -0.062)):
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(sx, sy, 0), 0.40)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.45))
    ei.participantBodies = [cov]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    cov = _find_body(root, 'Rear_PCB_Cover')
    sk = root.sketches.add(_offset_plane(root, 0.65))
    for sx, sy in ((1.292, 2.362), (-2.692, 0.062), (-1.292, -2.362), (2.692, -0.062)):
        sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(sx, sy, 0), 0.20)
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.45))
    ei.participantBodies = [cov]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    cov = _find_body(root, 'Rear_PCB_Cover')
    sk = root.sketches.add(_offset_plane(root, 1.15))
    for ang_deg in (30.0, 210.0):
        c, s = math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))
        nx, ny = -s, c
        pts = [
            (2.40 * c - 0.75 * nx, 2.40 * s - 0.75 * ny),
            (4.35 * c - 0.75 * nx, 4.35 * s - 0.75 * ny),
            (4.35 * c + 0.75 * nx, 4.35 * s + 0.75 * ny),
            (2.40 * c + 0.75 * nx, 2.40 * s + 0.75 * ny),
        ]
        for i in range(4):
            p0, p1 = pts[i], pts[(i + 1) % 4]
            sk.sketchCurves.sketchLines.addByTwoPoints(adsk.core.Point3D.create(p0[0], p0[1], 0), adsk.core.Point3D.create(p1[0], p1[1], 0))
    coll = adsk.core.ObjectCollection.create()
    for p in sk.profiles:
        coll.add(p)
    ei = root.features.extrudeFeatures.createInput(coll, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-1.15))
    ei.participantBodies = [cov]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    cov = _find_body(root, 'Rear_PCB_Cover')
    sk = root.sketches.add(_offset_plane(root, 1.00))
    c, s = math.cos(math.radians(120.0)), math.sin(math.radians(120.0))
    nx, ny = -s, c
    cx, cy = 0.224, 2.612
    pts = [
        (cx - 0.60 * nx, cy - 0.60 * ny),
        (cx + 2.20 * c - 0.60 * nx, cy + 2.20 * s - 0.60 * ny),
        (cx + 2.20 * c + 0.60 * nx, cy + 2.20 * s + 0.60 * ny),
        (cx + 0.60 * nx, cy + 0.60 * ny),
    ]
    for i in range(4):
        p0, p1 = pts[i], pts[(i + 1) % 4]
        sk.sketchCurves.sketchLines.addByTwoPoints(adsk.core.Point3D.create(p0[0], p0[1], 0), adsk.core.Point3D.create(p1[0], p1[1], 0))
    ei = root.features.extrudeFeatures.createInput(sk.profiles.item(0), adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-0.70))
    ei.participantBodies = [cov]
    root.features.extrudeFeatures.add(ei)
    if app.activeViewport:
        app.activeViewport.refresh()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    cov = None
    for i in range(root.bRepBodies.count):
        if root.bRepBodies.item(i).name.startswith('Rear_PCB_Cover'):
            cov = root.bRepBodies.item(i)
            break
    sk = root.sketches.add(_offset_plane(root, 1.15))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 4.25)
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 3.95)
    ext = root.features.extrudeFeatures.addSimple(_ring_profile(sk), adsk.core.ValueInput.createByReal(1.90), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    housing = ext.bodies.item(0)
    housing.name = 'Motor_Stator_Housing'

    sk_pil = root.sketches.add(_offset_plane(root, 1.45))
    for k in range(6):
        a = math.radians(60.0 * k)
        sk_pil.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(3.80 * math.cos(a), 3.80 * math.sin(a), 0), 0.44)
    coll_pil = adsk.core.ObjectCollection.create()
    for p in sk_pil.profiles:
        coll_pil.add(p)
    epil = root.features.extrudeFeatures.createInput(coll_pil, adsk.fusion.FeatureOperations.JoinFeatureOperation)
    epil.setDistanceExtent(False, adsk.core.ValueInput.createByReal(1.60))
    epil.participantBodies = [housing]
    root.features.extrudeFeatures.add(epil)

    sk_bh = root.sketches.add(_offset_plane(root, 1.15))
    sk_bh.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 4.00)
    ej = root.features.extrudeFeatures.createInput(sk_bh.profiles.item(0), adsk.fusion.FeatureOperations.JoinFeatureOperation)
    ej.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.30))
    ej.participantBodies = [housing]
    root.features.extrudeFeatures.add(ej)

    sk_cut = root.sketches.add(_offset_plane(root, 1.15))
    sk_cut.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 0.60)
    for mx, my in ((-0.95, 0.0), (0.95, 0.0), (0.0, -1.25), (0.0, 1.25)):
        sk_cut.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(mx, my, 0), 0.16)
    sk_cut.sketchCurves.sketchLines.addCenterPointRectangle(
        adsk.core.Point3D.create(0.0, -2.35, 0),
        adsk.core.Point3D.create(0.50, -2.10, 0),
    )
    coll_cut = adsk.core.ObjectCollection.create()
    for p in sk_cut.profiles:
        coll_cut.add(p)
    ec = root.features.extrudeFeatures.createInput(coll_cut, adsk.fusion.FeatureOperations.CutFeatureOperation)
    ec.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.30))
    ec.participantBodies = [housing]
    root.features.extrudeFeatures.add(ec)

    if cov is not None and cov != housing:
        sk_b = root.sketches.add(root.xYConstructionPlane)
        for k in range(6):
            a = math.radians(60.0 * k)
            sk_b.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(3.80 * math.cos(a), 3.80 * math.sin(a), 0), 0.17)
        coll_b = adsk.core.ObjectCollection.create()
        for p in sk_b.profiles:
            coll_b.add(p)
        eb = root.features.extrudeFeatures.createInput(coll_b, adsk.fusion.FeatureOperations.CutFeatureOperation)
        eb.setDistanceExtent(False, adsk.core.ValueInput.createByReal(3.05))
        eb.participantBodies = [cov, housing]
        root.features.extrudeFeatures.add(eb)

        sk_cb = root.sketches.add(root.xYConstructionPlane)
        for k in range(6):
            a = math.radians(60.0 * k)
            sk_cb.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(3.80 * math.cos(a), 3.80 * math.sin(a), 0), 0.30)
        coll_cb = adsk.core.ObjectCollection.create()
        for p in sk_cb.profiles:
            coll_cb.add(p)
        ecb = root.features.extrudeFeatures.createInput(coll_cb, adsk.fusion.FeatureOperations.CutFeatureOperation)
        ecb.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.33))
        ecb.participantBodies = [cov]
        root.features.extrudeFeatures.add(ecb)
    else:
        sk_b = root.sketches.add(_offset_plane(root, 1.15))
        for k in range(6):
            a = math.radians(60.0 * k)
            sk_b.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(3.80 * math.cos(a), 3.80 * math.sin(a), 0), 0.17)
        coll_b = adsk.core.ObjectCollection.create()
        for p in sk_b.profiles:
            coll_b.add(p)
        eb = root.features.extrudeFeatures.createInput(coll_b, adsk.fusion.FeatureOperations.CutFeatureOperation)
        eb.setDistanceExtent(False, adsk.core.ValueInput.createByReal(1.90))
        eb.participantBodies = [housing]
        root.features.extrudeFeatures.add(eb)

    if app.activeViewport:
        app.activeViewport.fit()
""",
    _COMMON_HDR
    + """
def run(_context: str):
    app, _d, root = _init()
    sk = root.sketches.add(_offset_plane(root, 0.65))
    sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 3.30)
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(0.16), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ext.bodies.item(0).name = 'Board1_Ref'
    if app.activeViewport:
        app.activeViewport.fit()
""",
]
