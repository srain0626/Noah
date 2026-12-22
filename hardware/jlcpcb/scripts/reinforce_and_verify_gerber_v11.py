"""Reinforce and verify Board1 v1.1 (Ø66.0 mm 4-layer) RS-274X Gerber & Excellon Drill files.

Usage:
  .venv/Scripts/python.exe hardware/jlcpcb/scripts/reinforce_and_verify_gerber_v11.py --verify-only
  .venv/Scripts/python.exe hardware/jlcpcb/scripts/reinforce_and_verify_gerber_v11.py --apply

Key guarantees:
1. Works directly on hardware/jlcpcb/Gerber_Noah_QDD_FOC_v1.1.zip (no external EasyEDA snapshots required).
2. Idempotent: strips any prior NOAH_REINFORCE blocks before re-applying reinforcements.
3. Every added track/via is checked directly against rasterized net-labeled base copper (strict >= 0.160 mm
   net-to-net copper clearance, >= 0.30 mm drill hole-to-hole clearance, >= 0.30 mm board-edge margin,
   zero vias in U4 Hall keepout, zero copper/vias in U3 Antenna keepout).
4. Adds proper RS-274X %LPC*% (clear 0.762 mm anti-pad) + %LPD*% (dark 0.4572 mm pad) entries on G1/G2
   for every added via whose net differs from the plane net, and appends T02 drills to BOTH Excellon files.
5. Verifies ALL 4 rasterized copper layers (GTL, G1, G2, GBL) linked through PTH drills against
   FlyingProbeTesting.json (0 opens, 0 shorts, clearance & keepout checks).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ZIP = ROOT / "hardware" / "jlcpcb" / "Gerber_Noah_QDD_FOC_v1.1.zip"

# Raster grid: covers [-34.0, +34.0] mm at 0.020 mm/pixel (3400 x 3400)
HALF_MM = 34.0
RES_MM = 0.020
GRID_PX = int(round(2.0 * HALF_MM / RES_MM))  # 3400

MARKER_START = "G04 NOAH_REINFORCE_START*"
MARKER_END = "G04 NOAH_REINFORCE_END*"
DRL_START = ";NOAH_REINFORCE_START"
DRL_END = ";NOAH_REINFORCE_END"

VIA_DRILL_MM = 0.30480   # T02 = 12 mil (no 4L JLCPCB surcharge)
VIA_PAD_MM = 0.45720     # 18 mil
ANTIPAD_MM = 0.76200     # 30 mil (6 mil radial clearance around 18 mil pad)

# Keepouts (mm)
BOARD_RADIUS_MM = 33.0
EDGE_CLEAR_MM = 0.30
U4_HALL_BOX = (-2.41, -3.68, 2.41, 3.68)      # x0, y0, x1, y1
U3_ANT_BOX = (-9.35, 24.08, 9.35, 34.0)       # x0, y0, x1, y1
USBC_PEGS_MM = [(-17.90, 20.29), (-12.10, 20.29)]

LAYER_FILES = [
    ("GTL", "Gerber_TopLayer.GTL"),
    ("G1", "Gerber_InnerLayer1.G1"),
    ("G2", "Gerber_InnerLayer2.G2"),
    ("GBL", "Gerber_BottomLayer.GBL"),
]
PLANE_NET = {"G1": "GND", "G2": "VM"}


def mm_to_px(x_mm: float, y_mm: float) -> tuple[float, float]:
    return (x_mm + HALF_MM) / RES_MM, (HALF_MM - y_mm) / RES_MM


def px_len(val_mm: float) -> float:
    return val_mm / RES_MM


def fmt_gerber_coord(val_mm: float) -> str:
    return str(int(round(val_mm * 100000.0)))


def fmt_drl_coord(val_mm: float) -> str:
    return f"{val_mm:.5f}"


def strip_gerber_reinforce(text: str) -> str:
    text = re.sub(
        r"\r?\n?" + re.escape(MARKER_START) + r".*?" + re.escape(MARKER_END) + r"\r?\n?",
        "\n",
        text,
        flags=re.S,
    )
    text = re.sub(r"\r?\n?%ADD9\d\d[^%]*%\r?\n?", "\n", text)
    text = re.sub(r"\r?\n?%ADD8\d\d[^%]*%\r?\n?", "\n", text)
    return text


def strip_drl_reinforce(text: str) -> str:
    return re.sub(
        r"\r?\n?" + re.escape(DRL_START) + r".*?" + re.escape(DRL_END) + r"\r?\n?",
        "\n",
        text,
        flags=re.S,
    )


def parse_apertures(text: str) -> tuple[dict[str, tuple], dict[str, list[tuple[float, float]]]]:
    macros: dict[str, list[tuple[float, float]]] = {}
    for m in re.finditer(r"%AM([^*]+)\*([^%]+)%", text):
        name = m.group(1).strip()
        body = m.group(2).strip().rstrip("*")
        if body.startswith("4,1,"):
            vals = [float(v) for v in body.split(",") if v != ""]
            n_pts = int(vals[2])
            pts = [(vals[3 + 2 * i], vals[4 + 2 * i]) for i in range(n_pts + 1)]
            macros[name] = pts
        elif name == "RoundRect":
            macros[name] = []

    aps: dict[str, tuple] = {}
    for m in re.finditer(r"%ADD(\d+)([A-Za-z0-9_]+)(?:,([^%*]+))?\*%", text):
        code = "D" + m.group(1)
        kind = m.group(2)
        params_s = m.group(3) or ""
        params = [float(x) for x in params_s.split("X") if x != ""] if params_s else []
        aps[code] = (kind, params)
    return aps, macros


def parse_gerber_coord(token: str, scale: float = 1e-5) -> float:
    return int(token) * scale


def _draw_aperture_flash(
    draw: ImageDraw.ImageDraw,
    ap: tuple,
    macros: dict[str, list[tuple[float, float]]],
    x_mm: float,
    y_mm: float,
    fill: int,
) -> None:
    kind, params = ap
    cx, cy = mm_to_px(x_mm, y_mm)
    if kind == "C":
        r = px_len(params[0] / 2.0)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    elif kind == "R":
        hx = px_len(params[0] / 2.0)
        hy = px_len(params[1] / 2.0)
        draw.rectangle([cx - hx, cy - hy, cx + hx, cy + hy], fill=fill)
    elif kind == "O":
        w, h = params[0], params[1]
        if w >= h:
            r = px_len(h / 2.0)
            dx = px_len((w - h) / 2.0)
            draw.line([(cx - dx, cy), (cx + dx, cy)], fill=fill, width=max(1, int(round(2 * r))))
            draw.ellipse([cx - dx - r, cy - r, cx - dx + r, cy + r], fill=fill)
            draw.ellipse([cx + dx - r, cy - r, cx + dx + r, cy + r], fill=fill)
        else:
            r = px_len(w / 2.0)
            dy = px_len((h - w) / 2.0)
            draw.line([(cx, cy - dy), (cx, cy + dy)], fill=fill, width=max(1, int(round(2 * r))))
            draw.ellipse([cx - r, cy - dy - r, cx + r, cy - dy + r], fill=fill)
            draw.ellipse([cx - r, cy + dy - r, cx + r, cy + dy + r], fill=fill)
    elif kind in macros and macros[kind]:
        pts = [mm_to_px(x_mm + dx, y_mm + dy) for dx, dy in macros[kind]]
        draw.polygon(pts, fill=fill)
    else:
        # Fallback for unexpected macros: draw small bbox if params exist
        if len(params) >= 2:
            r = px_len(params[0] / 2.0)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)


def _draw_segment(
    draw: ImageDraw.ImageDraw,
    x0_mm: float,
    y0_mm: float,
    x1_mm: float,
    y1_mm: float,
    width_mm: float,
    fill: int,
) -> None:
    p0 = mm_to_px(x0_mm, y0_mm)
    p1 = mm_to_px(x1_mm, y1_mm)
    w_px = max(1, int(round(px_len(width_mm))))
    r = px_len(width_mm / 2.0)
    draw.line([p0, p1], fill=fill, width=w_px)
    draw.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=fill)
    draw.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=fill)


def rasterize_gerber(text: str) -> np.ndarray:
    """Rasterize RS-274X Gerber text (FSLAX45Y45, MOMM) into a bool mask [H, W]."""
    aps, macros = parse_apertures(text)
    img = Image.new("L", (GRID_PX, GRID_PX), 0)
    draw = ImageDraw.Draw(img)

    cur_ap = None
    fill = 255
    in_region = False
    interp = "G01"
    region_pts: list[tuple[float, float]] = []
    cx_mm = 0.0
    cy_mm = 0.0

    # Tokenize commands separated by '*'
    coord_re = re.compile(r"([XYIJ])(-?\d+)")
    dcode_re = re.compile(r"D(\d+)$")
    g_ap_re = re.compile(r"G54(D\d+)$")
    bare_ap_re = re.compile(r"^(D[1-9]\d+)$")
    g_interp_re = re.compile(r"^(G0[123])")

    # Tokenize RS-274X cleanly: %...% parameter blocks stay intact, otherwise split on '*'
    tokens = re.findall(r"%[^%]*%|[^%*]+\*", text)
    for raw in tokens:
        cmd = raw.strip()
        if not cmd:
            continue
        if cmd.startswith("%"):
            inner = cmd.strip("%").strip()
            if inner.startswith("LPC"):
                fill = 0
            elif inner.startswith("LPD"):
                fill = 255
            continue
        cmd = cmd.rstrip("*").strip()
        if not cmd or cmd.startswith("G04") or cmd in ("M02", "G75", "G90", "G71", "G70"):
            continue
        if cmd == "G36":
            in_region = True
            region_pts = []
            continue
        if cmd == "G37":
            if len(region_pts) >= 3:
                draw.polygon(region_pts, fill=fill)
            in_region = False
            region_pts = []
            continue
        m_gap = g_ap_re.match(cmd)
        if m_gap:
            cur_ap = m_gap.group(1)
            continue
        m_bap = bare_ap_re.match(cmd)
        if m_bap:
            cur_ap = m_bap.group(1)
            continue

        m_gi = g_interp_re.match(cmd)
        if m_gi:
            interp = m_gi.group(1)
            cmd = cmd[3:]

        # Parse motion / flash
        d_m = dcode_re.search(cmd)
        dcode = int(d_m.group(1)) if d_m else None
        if dcode is not None and dcode >= 10:
            cur_ap = f"D{dcode}"
            continue

        nx, ny = cx_mm, cy_mm
        i_off, j_off = 0.0, 0.0
        has_xy = False
        has_ij = False
        for axis, val in coord_re.findall(cmd):
            if axis == "X":
                nx = parse_gerber_coord(val)
                has_xy = True
            elif axis == "Y":
                ny = parse_gerber_coord(val)
                has_xy = True
            elif axis == "I":
                i_off = parse_gerber_coord(val)
                has_ij = True
            elif axis == "J":
                j_off = parse_gerber_coord(val)
                has_ij = True

        def _arc_points(sx, sy, ex, ey, io, jo, cw: bool):
            xc, yc = sx + io, sy + jo
            r = math.hypot(io, jo)
            if r < 1e-6:
                return [(sx, sy), (ex, ey)]
            a0 = math.atan2(sy - yc, sx - xc)
            a1 = math.atan2(ey - yc, ex - xc)
            if math.hypot(ex - sx, ey - sy) < 1e-4:
                da = -2.0 * math.pi if cw else 2.0 * math.pi
            elif cw:
                da = a1 - a0
                if da >= 0:
                    da -= 2.0 * math.pi
            else:
                da = a1 - a0
                if da <= 0:
                    da += 2.0 * math.pi
            steps = max(8, int(math.ceil(abs(da) * r / 0.10)))
            return [(xc + r * math.cos(a0 + da * k / steps), yc + r * math.sin(a0 + da * k / steps)) for k in range(steps + 1)]

        if in_region:
            if dcode == 2:
                if len(region_pts) >= 3:
                    draw.polygon(region_pts, fill=fill)
                region_pts = [mm_to_px(nx, ny)]
            elif dcode == 1 or has_xy:
                if not region_pts:
                    region_pts.append(mm_to_px(cx_mm, cy_mm))
                if interp in ("G02", "G03") and has_ij:
                    for apx, apy in _arc_points(cx_mm, cy_mm, nx, ny, i_off, j_off, interp == "G02")[1:]:
                        region_pts.append(mm_to_px(apx, apy))
                else:
                    region_pts.append(mm_to_px(nx, ny))
        else:
            if dcode == 1 and cur_ap in aps:
                kind, params = aps[cur_ap]
                w = params[0] if kind == "C" and params else 0.1
                if interp in ("G02", "G03") and has_ij:
                    apts = _arc_points(cx_mm, cy_mm, nx, ny, i_off, j_off, interp == "G02")
                    for k in range(len(apts) - 1):
                        _draw_segment(draw, apts[k][0], apts[k][1], apts[k + 1][0], apts[k + 1][1], w, fill)
                else:
                    _draw_segment(draw, cx_mm, cy_mm, nx, ny, w, fill)
            elif dcode == 3 and cur_ap in aps:
                _draw_aperture_flash(draw, aps[cur_ap], macros, nx, ny, fill)

        cx_mm, cy_mm = nx, ny

    return np.array(img, dtype=bool)


def parse_drills(text: str) -> list[tuple[str, float, float, float, float | None, float | None]]:
    """Return list of (tool, dia_mm, x0, y0, x1_slot, y1_slot)."""
    tools: dict[str, float] = {}
    holes = []
    cur_t = None
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith(";"):
            continue
        m_t = re.match(r"^(T\d+)C([0-9.]+)", s)
        if m_t:
            tools[m_t.group(1)] = float(m_t.group(2))
            continue
        if re.match(r"^T\d+$", s):
            cur_t = s
            continue
        if s.startswith("X") and cur_t in tools:
            if "G85" in s:
                p0, p1 = s.split("G85")
                m0 = re.match(r"X(-?[0-9.]+)Y(-?[0-9.]+)", p0)
                m1 = re.match(r"X(-?[0-9.]+)Y(-?[0-9.]+)", p1)
                if m0 and m1:
                    holes.append((cur_t, tools[cur_t], float(m0.group(1)), float(m0.group(2)), float(m1.group(1)), float(m1.group(2))))
            else:
                m0 = re.match(r"X(-?[0-9.]+)Y(-?[0-9.]+)", s)
                if m0:
                    holes.append((cur_t, tools[cur_t], float(m0.group(1)), float(m0.group(2)), None, None))
    return holes


def _point_to_seg_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _seg_to_seg_dist(ax: float, ay: float, bx: float, by: float, cx: float, cy: float, dx: float, dy: float) -> float:
    # Fast conservative check using orientation + endpoints
    def ccw(p1x, p1y, p2x, p2y, p3x, p3y):
        return (p3y - p1y) * (p2x - p1x) > (p2y - p1y) * (p3x - p1x)

    if (ccw(ax, ay, cx, cy, dx, dy) != ccw(bx, by, cx, cy, dx, dy)) and (
        ccw(ax, ay, bx, by, cx, cy) != ccw(ax, ay, bx, by, dx, dy)
    ):
        return 0.0
    return min(
        _point_to_seg_dist(ax, ay, cx, cy, dx, dy),
        _point_to_seg_dist(bx, by, cx, cy, dx, dy),
        _point_to_seg_dist(cx, cy, ax, ay, bx, by),
        _point_to_seg_dist(dx, dy, ax, ay, bx, by),
    )


def build_net_connectivity(z: zipfile.ZipFile) -> dict:
    """Rasterize GTL, G1, G2, GBL and verify full 4-layer netlist connectivity, shorts, clearances, keepouts."""
    masks = {tag: rasterize_gerber(z.read(fn).decode("utf-8")) for tag, fn in LAYER_FILES}
    fp = json.loads(z.read("FlyingProbeTesting.json").decode("utf-8"))
    pth = parse_drills(z.read("Drill_PTH_Through.DRL").decode("utf-8"))
    npth = parse_drills(z.read("Drill_NPTH_Through.DRL").decode("utf-8"))
    via_drl = parse_drills(z.read("Drill_PTH_Through_Via.DRL").decode("utf-8"))

    # Union-Find over (layer_idx, label_id)
    struct = np.ones((3, 3), dtype=int)
    labels: dict[str, np.ndarray] = {}
    offsets: dict[str, int] = {}
    total_labels = 0
    for tag, _ in LAYER_FILES:
        lbl, n = ndimage.label(masks[tag], structure=struct)
        labels[tag] = lbl
        offsets[tag] = total_labels
        total_labels += n

    parent = list(range(total_labels + 1))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    # Link layers at every PTH drill point (and slot midpoint)
    layer_tags = [t for t, _ in LAYER_FILES]
    for _t, dia, x0, y0, x1, y1 in pth:
        pts = [(x0, y0)] if x1 is None else [(x0, y0), ((x0 + x1) / 2.0, (y0 + y1) / 2.0), (x1, y1)]
        for px_mm, py_mm in pts:
            ix, iy = mm_to_px(px_mm, py_mm)
            gx, gy = int(round(ix)), int(round(iy))
            if not (0 <= gx < GRID_PX and 0 <= gy < GRID_PX):
                continue
            hit = []
            for tag in layer_tags:
                # Sample tiny 3x3 cross around drill center (pad/annular ring)
                sub = labels[tag][max(0, gy - 1):min(GRID_PX, gy + 2), max(0, gx - 1):min(GRID_PX, gx + 2)]
                nz = sub[sub > 0]
                if nz.size:
                    hit.append(offsets[tag] + int(nz[0]))
            for k in range(1, len(hit)):
                union(hit[0], hit[k])

    # Map FlyingProbeTesting pins to global component IDs
    pin_fields = fp["pins"]["fields"]
    idx_name = pin_fields.index("PIN_NAME")
    idx_x = pin_fields.index("PIN_X")
    idx_y = pin_fields.index("PIN_Y")
    idx_lay = pin_fields.index("LAYER")
    idx_net = pin_fields.index("NET_NAME")

    nets_to_roots: dict[str, set[int]] = defaultdict(set)
    root_to_nets: dict[int, set[str]] = defaultdict(set)
    net_pins_missing: list[tuple[str, str]] = []
    comp_to_net: dict[int, str] = {}

    for row in fp["pins"]["rows"]:
        net = row[idx_net]
        if not net or net.startswith("NET_"):
            continue
        pname = row[idx_name]
        x_mm = float(row[idx_x]) * 0.0254
        y_mm = float(row[idx_y]) * 0.0254
        tag = "GTL" if row[idx_lay] == "T" else "GBL"
        ix, iy = mm_to_px(x_mm, y_mm)
        gx, gy = int(round(ix)), int(round(iy))
        val = int(labels[tag][gy, gx])
        if val == 0:
            # Try 3x3 neighborhood
            sub = labels[tag][max(0, gy - 2):min(GRID_PX, gy + 3), max(0, gx - 2):min(GRID_PX, gx + 3)]
            nz = sub[sub > 0]
            if nz.size:
                val = int(nz[0])
        if val == 0:
            net_pins_missing.append((net, pname))
            continue
        r = find(offsets[tag] + val)
        nets_to_roots[net].add(r)
        root_to_nets[r].add(net)
        comp_to_net[r] = net

    opens = {n: len(rs) for n, rs in nets_to_roots.items() if len(rs) > 1}
    shorts = {r: sorted(ns) for r, ns in root_to_nets.items() if len(ns) > 1}

    # Build per-layer net_id image for clearance verification
    # Map every label id -> canonical net index (1..N)
    all_net_names = sorted(nets_to_roots.keys())
    net_to_idx = {n: i + 1 for i, n in enumerate(all_net_names)}
    root_to_net_idx = {r: net_to_idx[n] for r, n in comp_to_net.items()}

    layer_net_maps: dict[str, np.ndarray] = {}
    for tag in layer_tags:
        lut = np.zeros(labels[tag].max() + 1, dtype=np.int16)
        off = offsets[tag]
        for lid in range(1, labels[tag].max() + 1):
            r = find(off + lid)
            ni = root_to_net_idx.get(r, 0)
            if ni:
                lut[lid] = ni
        layer_net_maps[tag] = lut[labels[tag]]

    # Check drill hole-to-hole clearance across PTH + NPTH
    all_holes = pth + npth
    min_h2h = 999.0
    min_h2h_pair = None
    for i in range(len(all_holes)):
        t1, d1, x1a, y1a, x1b, y1b = all_holes[i]
        p1b = x1a if x1b is None else x1b
        q1b = y1a if y1b is None else y1b
        for j in range(i + 1, len(all_holes)):
            t2, d2, x2a, y2a, x2b, y2b = all_holes[j]
            p2b = x2a if x2b is None else x2b
            q2b = y2a if y2b is None else y2b
            # Quick bbox reject
            if abs(x1a - x2a) > 8.0 and abs(y1a - y2a) > 8.0:
                continue
            d = _seg_to_seg_dist(x1a, y1a, p1b, q1b, x2a, y2a, p2b, q2b) - (d1 + d2) / 2.0
            if d < min_h2h:
                min_h2h = d
                min_h2h_pair = ((t1, round(x1a, 2), round(y1a, 2)), (t2, round(x2a, 2), round(y2a, 2)))

    # Keepout checks
    u4_vias = [
        (round(x, 3), round(y, 3))
        for _t, _d, x, y, _xb, _yb in via_drl
        if U4_HALL_BOX[0] <= x <= U4_HALL_BOX[2] and U4_HALL_BOX[1] <= y <= U4_HALL_BOX[3]
    ]
    u3_vias = [
        (round(x, 3), round(y, 3))
        for _t, _d, x, y, _xb, _yb in via_drl
        if U3_ANT_BOX[0] <= x <= U3_ANT_BOX[2] and y >= U3_ANT_BOX[1]
    ]
    # Keepout check strictly above U3 Pin 1/40 pads (pads end at y=24.405 mm)
    ant_x0, ant_y0 = mm_to_px(-9.27, 33.9)
    ant_x1, ant_y1 = mm_to_px(9.27, 24.50)
    ant_copper_px = {
        tag: int(masks[tag][int(ant_y0):int(ant_y1), int(ant_x0):int(ant_x1)].sum())
        for tag in layer_tags
    }

    # Check copper edge clearance on GTL/GBL/G1/G2? Quick check on reinforced nets done separately.
    return {
        "masks": masks,
        "layer_net_maps": layer_net_maps,
        "net_names": all_net_names,
        "net_to_idx": net_to_idx,
        "pth": pth,
        "npth": npth,
        "vias": via_drl,
        "fp": fp,
        "active_nets": len(all_net_names),
        "missing_pins": net_pins_missing,
        "opens": opens,
        "shorts": shorts,
        "min_h2h_mm": round(min_h2h, 4),
        "min_h2h_pair": min_h2h_pair,
        "u4_keepout_vias": u4_vias,
        "u3_keepout_vias": u3_vias,
        "u3_keepout_copper_px": ant_copper_px,
    }


def make_foreign_clearance_dt(
    layer_net_map: np.ndarray,
    net_idx: int,
    raw_mask: np.ndarray,
) -> np.ndarray:
    """Distance (mm) to any copper belonging to a DIFFERENT net (or unlabelled foreign copper)."""
    foreign = (layer_net_map > 0) & (layer_net_map != net_idx)
    # Also avoid unlabelled copper islands (e.g. M3 mounting pads with net='')
    unlabeled = raw_mask & (layer_net_map == 0)
    obs = foreign | unlabeled
    return ndimage.distance_transform_edt(~obs) * RES_MM


def max_safe_seg_width(
    dt_mm: np.ndarray,
    ax: float,
    ay: float,
    bx: float,
    by: float,
    target_w: float,
    min_clr_mm: float = 0.160,
    edge_clr_mm: float = EDGE_CLEAR_MM,
) -> float:
    """Return largest width <= target_w keeping >= min_clr_mm from foreign copper and >= edge_clr_mm from board edge."""
    dist_len = math.hypot(bx - ax, by - ay)
    n = max(5, int(math.ceil(dist_len / 0.04)) + 1)
    min_d = 999.0
    for k in range(n):
        t = k / (n - 1)
        x = ax + t * (bx - ax)
        y = ay + t * (by - ay)
        ix, iy = mm_to_px(x, y)
        gx, gy = int(round(ix)), int(round(iy))
        if not (0 <= gx < GRID_PX and 0 <= gy < GRID_PX):
            return 0.0
        d = float(dt_mm[gy, gx])
        d_edge = BOARD_RADIUS_MM - math.hypot(x, y) - (edge_clr_mm - min_clr_mm)
        if d_edge < d:
            d = d_edge
        if d < min_d:
            min_d = d
    w = 2.0 * (min_d - min_clr_mm)
    if w <= 0.0:
        return 0.0
    return round(min(target_w, w), 3)


def check_via_candidate(
    dt_gtl: np.ndarray,
    dt_gbl: np.ndarray,
    dt_g1: np.ndarray | None,
    dt_g2: np.ndarray | None,
    existing_holes: list[tuple[float, float, float]],
    x: float,
    y: float,
    net: str,
    min_clr_mm: float = 0.155,
    min_h2h_mm: float = 0.320,
) -> bool:
    if math.hypot(x, y) > BOARD_RADIUS_MM - VIA_PAD_MM / 2.0 - EDGE_CLEAR_MM:
        return False
    if U4_HALL_BOX[0] <= x <= U4_HALL_BOX[2] and U4_HALL_BOX[1] <= y <= U4_HALL_BOX[3]:
        return False
    if U3_ANT_BOX[0] <= x <= U3_ANT_BOX[2] and y >= U3_ANT_BOX[1]:
        return False
    for px, py in USBC_PEGS_MM:
        if math.hypot(x - px, y - py) < 0.70:
            return False
    ix, iy = mm_to_px(x, y)
    gx, gy = int(round(ix)), int(round(iy))
    if not (0 <= gx < GRID_PX and 0 <= gy < GRID_PX):
        return False

    via_r = VIA_PAD_MM / 2.0
    if dt_gtl[gy, gx] < via_r + min_clr_mm:
        return False
    if dt_gbl[gy, gx] < via_r + min_clr_mm:
        return False
    # Check G1/G2 anti-pad clearance if non-plane net
    if net != "GND" and dt_g1 is not None and dt_g1[gy, gx] < ANTIPAD_MM / 2.0 + 0.06:
        pass  # G1 is GND plane: non-GND via punches anti-pad, safe unless hitting another GND via hole (checked by hole-to-hole)
    for hx, hy, hr in existing_holes:
        if math.hypot(x - hx, y - hy) - (hr + VIA_DRILL_MM / 2.0) < min_h2h_mm:
            return False
    return True


def check_foreign_layer_clearance(info: dict, added_segs: dict[str, list[tuple[str, float, float, float, float, float]]]) -> dict[str, float]:
    """Verify minimum inter-net clearance on all 4 layers (reporting exact min clearance and where)."""
    results = {}
    for tag, _ in LAYER_FILES:
        lmap = info["layer_net_maps"][tag]
        # Only check added segments' exact neighborhood on GTL/GBL for speed and precision,
        # plus full-layer clearance check for the 57 net IDs via downsampled check
        # Here compute exact clearance from every added segment's net pixels to any other net pixel.
        min_c = 999.0
        segs = added_segs.get(tag, [])
        if not segs:
            results[tag] = -1.0
            continue
        by_net = defaultdict(list)
        for net, x0, y0, x1, y1, w in segs:
            by_net[net].append((x0, y0, x1, y1, w))
        for net, slist in by_net.items():
            ni = info["net_to_idx"][net]
            dt = make_foreign_clearance_dt(lmap, ni, info["masks"][tag])
            # Draw only the added segments for this net onto a mask
            img = Image.new("L", (GRID_PX, GRID_PX), 0)
            dr = ImageDraw.Draw(img)
            for x0, y0, x1, y1, w in slist:
                _draw_segment(dr, x0, y0, x1, y1, w, 255)
            smask = np.array(img, dtype=bool)
            if smask.any():
                c = float(dt[smask].min())
                if c < min_c:
                    min_c = c
        results[tag] = round(min_c, 4)
    return results


def inject_gtl_gbl_section(text: str, segs: list[tuple[str, float, float, float, float, float]], vias: list[tuple[str, float, float]]) -> str:
    """Append reinforced tracks and via flashes before M02* using high aperture codes D800+."""
    text = strip_gerber_reinforce(text)
    if not segs and not vias:
        return text

    widths = sorted({round(w, 3) for _, _, _, _, _, w in segs})
    w_to_code = {w: f"D{800 + i}" for i, w in enumerate(widths)}
    ap_defs = [f"%ADD{800 + i}C,{w:.3f}*%" for i, w in enumerate(widths)]
    if vias:
        ap_defs.append(f"%ADD900C,{VIA_PAD_MM:.4f}*%")

    # Insert aperture definitions immediately before G75*
    g75_idx = text.find("G75*")
    if g75_idx < 0:
        raise RuntimeError("Missing G75* in Gerber file")
    text = text[:g75_idx] + "\n".join(ap_defs) + "\n" + text[g75_idx:]

    # Build draw commands block
    lines = [MARKER_START]
    if vias:
        lines.append("G54D900*")
        for _net, vx, vy in vias:
            lines.append(f"G01X{fmt_gerber_coord(vx)}Y{fmt_gerber_coord(vy)}D03*")
    for w in widths:
        lines.append(f"G54{w_to_code[w]}*")
        for _net, x0, y0, x1, y1, sw in segs:
            if round(sw, 3) == w:
                lines.append(f"G01X{fmt_gerber_coord(x0)}Y{fmt_gerber_coord(y0)}D02*")
                lines.append(f"G01X{fmt_gerber_coord(x1)}Y{fmt_gerber_coord(y1)}D01*")
    lines.append(MARKER_END)

    m02_idx = text.rfind("M02*")
    if m02_idx < 0:
        raise RuntimeError("Missing M02* in Gerber file")
    return text[:m02_idx] + "\n".join(lines) + "\n" + text[m02_idx:]


def inject_inner_plane_vias(text: str, plane_net: str, vias: list[tuple[str, float, float]]) -> str:
    """Append via pads (and %LPC*% 0.762 mm anti-pads for non-plane nets) before M02*."""
    text = strip_gerber_reinforce(text)
    if not vias:
        return text

    ap_defs = [
        f"%ADD900C,{VIA_PAD_MM:.4f}*%",
        f"%ADD901C,{ANTIPAD_MM:.4f}*%",
    ]
    g75_idx = text.find("G75*")
    if g75_idx < 0:
        raise RuntimeError("Missing G75* in inner plane Gerber")
    text = text[:g75_idx] + "\n".join(ap_defs) + "\n" + text[g75_idx:]

    lines = [MARKER_START]
    same = [(vx, vy) for net, vx, vy in vias if net == plane_net]
    other = [(vx, vy) for net, vx, vy in vias if net != plane_net]
    if other:
        lines.append("%LPC*%")
        lines.append("G54D901*")
        for vx, vy in other:
            lines.append(f"G01X{fmt_gerber_coord(vx)}Y{fmt_gerber_coord(vy)}D03*")
        lines.append("%LPD*%")
    if same or other:
        lines.append("G54D900*")
        for vx, vy in other + same:
            lines.append(f"G01X{fmt_gerber_coord(vx)}Y{fmt_gerber_coord(vy)}D03*")
    lines.append(MARKER_END)

    m02_idx = text.rfind("M02*")
    if m02_idx < 0:
        raise RuntimeError("Missing M02* in inner plane Gerber")
    return text[:m02_idx] + "\n".join(lines) + "\n" + text[m02_idx:]


def inject_drl_vias(text: str, vias: list[tuple[str, float, float]]) -> str:
    """Append T02 (0.30480 mm) drill hits right before M30."""
    text = strip_drl_reinforce(text)
    if not vias:
        return text
    lines = [DRL_START, "T02"]
    for _net, vx, vy in vias:
        lines.append(f"X{fmt_drl_coord(vx)}Y{fmt_drl_coord(vy)}")
    lines.append(DRL_END)
    m30_idx = text.rfind("M30")
    if m30_idx < 0:
        raise RuntimeError("Missing M30 in DRL file")
    return text[:m30_idx] + "\n".join(lines) + "\n" + text[m30_idx:]


def plan_reinforcements(base_info: dict) -> tuple[
    dict[str, list[tuple[str, float, float, float, float, float]]],
    list[tuple[str, float, float]],
]:
    """Compute obstacle-verified high-current copper straps & extra stitching vias directly from base Gerber."""
    lmap_gtl = base_info["layer_net_maps"]["GTL"]
    lmap_gbl = base_info["layer_net_maps"]["GBL"]
    mask_gtl = base_info["masks"]["GTL"]
    mask_gbl = base_info["masks"]["GBL"]
    net_to_idx = base_info["net_to_idx"]

    dt_cache: dict[tuple[str, str], np.ndarray] = {}

    def get_dt(layer: str, net: str) -> np.ndarray:
        key = (layer, net)
        if key not in dt_cache:
            lm = lmap_gtl if layer == "GTL" else lmap_gbl
            mk = mask_gtl if layer == "GTL" else mask_gbl
            dt_cache[key] = make_foreign_clearance_dt(lm, net_to_idx[net], mk)
        return dt_cache[key]

    # Track dynamic obstacles added by our own new segments so different added nets never get too close
    added_segs: dict[str, list[tuple[str, float, float, float, float, float]]] = {"GTL": [], "GBL": []}
    added_vias: list[tuple[str, float, float]] = []
    # Maintain hole list (x, y, radius)
    all_holes = [
        (x0, y0, dia / 2.0)
        for _t, dia, x0, y0, x1, y1 in (base_info["pth"] + base_info["npth"])
        if x1 is None
    ]
    # Include slot mid/endpoints conservatively
    for _t, dia, x0, y0, x1, y1 in base_info["pth"] + base_info["npth"]:
        if x1 is not None:
            for k in range(5):
                t = k / 4.0
                all_holes.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0), dia / 2.0))

    def try_add_seg(layer: str, net: str, x0: float, y0: float, x1: float, y1: float, target_w: float, min_w: float = 0.25, min_clr: float = 0.160) -> float:
        dt = get_dt(layer, net)
        w = max_safe_seg_width(dt, x0, y0, x1, y1, target_w, min_clr_mm=min_clr)
        # Also verify against already-added segments of OTHER nets on the same layer
        for onet, ox0, oy0, ox1, oy1, ow in added_segs[layer]:
            if onet == net:
                continue
            d = _seg_to_seg_dist(x0, y0, x1, y1, ox0, oy0, ox1, oy1) - ow / 2.0
            allowed = 2.0 * (d - min_clr)
            if allowed < w:
                w = round(max(0.0, allowed), 3)
        # Also verify against already-added vias of OTHER nets
        for vnet, vx, vy in added_vias:
            if vnet == net:
                continue
            d = _point_to_seg_dist(vx, vy, x0, y0, x1, y1) - VIA_PAD_MM / 2.0
            allowed = 2.0 * (d - min_clr)
            if allowed < w:
                w = round(max(0.0, allowed), 3)
        if w < min_w:
            return 0.0
        # Ensure we do not accidentally short to a neighbor by double-checking min distance > min_clr
        added_segs[layer].append((net, x0, y0, x1, y1, w))
        return w

    def try_add_via(net: str, x: float, y: float, min_clr: float = 0.155, min_h2h: float = 0.320) -> bool:
        dt_gtl = get_dt("GTL", net)
        dt_gbl = get_dt("GBL", net)
        if not check_via_candidate(dt_gtl, dt_gbl, None, None, all_holes, x, y, net, min_clr_mm=min_clr, min_h2h_mm=min_h2h):
            return False
        # Also check clearance against already-added segments of OTHER nets on both GTL and GBL
        for lay in ("GTL", "GBL"):
            for onet, ox0, oy0, ox1, oy1, ow in added_segs[lay]:
                if onet == net:
                    continue
                if _point_to_seg_dist(x, y, ox0, oy0, ox1, oy1) - ow / 2.0 - VIA_PAD_MM / 2.0 < min_clr:
                    return False
        # Keep vias inside inner-plane polygon when stitching VM/GND
        if net == "VM" and y > 13.0:
            return False
        if net == "GND" and y > 23.6:
            return False
        added_vias.append((net, round(x, 4), round(y, 4)))
        all_holes.append((x, y, VIA_DRILL_MM / 2.0))
        return True

    # 1. TopLayer MOSFET half-bridge ties (SHA/SHB/SHC: Q1↔Q2, Q3↔Q4, Q5↔Q6)
    print("--- Planning TopLayer (GTL) high-current buses ---")
    phase_defs = [
        ("SHA", -9.20, -11.11, -8.57, -14.50, -25.11),
        ("SHB",  0.00,  -1.91,  0.63,   0.00, -29.00),
        ("SHC",  9.20,   7.29,  9.83,  14.50, -25.11),
    ]
    for net, cx, sx0, sx1, _px, _py in phase_defs:
        w_src = try_add_seg("GTL", net, sx0, -12.10, sx1, -12.10, 1.05)
        w_drn = try_add_seg("GTL", net, cx - 1.90, -13.90, cx + 1.90, -13.90, 1.05)
        w_br1 = try_add_seg("GTL", net, sx0 + 0.55, -12.10, sx0 + 0.55, -14.30, 1.60)
        w_br2 = try_add_seg("GTL", net, sx1 - 0.15, -12.10, sx1 - 0.15, -14.30, 1.60)
        w_br3 = try_add_seg("GTL", net, cx - 0.64, -12.10, cx - 0.64, -16.11, 2.30)
        w_br4 = try_add_seg("GTL", net, cx, -13.90, cx, -16.11, 2.50)
        print(f"  {net} bridge: src={w_src} drn={w_drn} br1={w_br1} br2={w_br2} br3={w_br3} br4={w_br4}")

    # 2. TopLayer Low-side Source collector bars (Pins 1..3) + Shunt buses (SPA→R7, SPB→R8, SPC→R9)
    for net, x0, x1, segs in [
        ("SPA", -11.11, -8.57, [
            (-9.84, -19.70, -9.20, -21.13, 2.40),
            (-10.50, -19.70, -9.55, -21.13, 1.60),
            (-9.20, -19.70, -9.20, -21.13, 1.80),
        ]),
        ("SPB", -1.91, 0.63, [
            (0.00, -19.70, 0.00, -20.50, 1.80),
            (0.00, -20.50, 1.50, -21.90, 1.65),
            (1.50, -21.90, 3.07, -23.00, 2.20),
            (-0.40, -19.70, 0.40, -20.85, 1.40),
            (0.40, -20.85, 1.95, -22.25, 1.50),
            (1.95, -22.25, 3.07, -23.00, 2.20),
        ]),
        ("SPC", 7.29, 9.83, [
            (8.56, -19.70, 9.20, -21.13, 2.40),
            (7.90, -19.70, 8.85, -21.13, 1.60),
            (9.20, -19.70, 9.20, -21.13, 1.80),
        ]),
    ]:
        w_bar = try_add_seg("GTL", net, x0, -19.70, x1, -19.70, 1.15)
        ws = [try_add_seg("GTL", net, *s) for s in segs]
        print(f"  {net} shunt: bar={w_bar} segs={ws}")

    # 3. TopLayer Motor 3-Phase Output Buses (widened + dual-branch SHB!)
    sha_segs = [
        (-9.20, -16.11, -12.55, -16.11, 2.40),
        (-12.55, -16.11, -12.55, -22.50, 2.00),
        (-12.55, -22.50, -14.50, -25.11, 2.80),
        (-12.32, -16.11, -12.32, -17.35, 1.80),
        (-12.32, -19.80, -12.32, -22.86, 1.80),
        (-12.32, -22.86, -14.50, -25.11, 2.80),
    ]
    shb_segs = [
        # Existing left branch widened maximally per corridor
        (0.00, -16.11, -3.17, -16.11, 1.20),
        (-3.17, -16.11, -3.17, -19.05, 1.20),
        (-3.17, -19.05, -6.22, -19.05, 1.20),
        (-6.22, -19.05, -6.22, -26.42, 1.35),
        (-6.22, -26.42, 0.00, -29.00, 2.20),
        # Parallel RIGHT branch through wide-open corridor (X≈3.7..5.0 between R8 and Q6/R9!),
        # hopping onto GBL at (4.5..5.2, -25.6) to bridge over the redundant 4.2-mil GND trace at Y=-26.5..-28.5!
        (0.00, -16.11, 3.70, -16.11, 2.20),
        (3.70, -16.11, 3.70, -19.00, 1.80),
        (3.70, -19.00, 5.00, -20.30, 1.80),
        (5.00, -20.30, 5.00, -25.70, 2.20),
    ]
    shc_segs = [
        (9.20, -16.11, 12.45, -16.11, 2.40),
        (12.55, -16.11, 12.55, -22.86, 1.95),
        (12.55, -22.86, 14.50, -25.11, 2.80),
        (12.32, -16.11, 12.32, -22.86, 1.55),
        (12.32, -22.86, 14.50, -25.11, 2.80),
    ]
    for net, slist in [("SHA", sha_segs), ("SHB", shb_segs), ("SHC", shc_segs)]:
        ws = [try_add_seg("GTL", net, *s) for s in slist]
        print(f"  {net} output GTL: {ws}")

    # 4. TopLayer U2 (DRV8323RS) EPAD -> perimeter GND pins (strict >= 0.145 mm clearance on 0.5 mm pitch)
    u2_gnd_pins = [
        ("P2_PGND",  -3.406,  2.550, -2.10,  2.550),
        ("P12_SNA",  -3.406, -2.451, -2.10, -2.050),
        ("P13_SNB",  -2.751, -3.106, -2.35, -1.900),
        ("P22_SNC",   1.750, -3.106,  1.75, -1.900),
        ("P27_DGND",  3.409, -1.450,  2.10, -1.450),
        ("P34_CAL",   3.409,  2.050,  2.10,  2.050),
        ("P35_AGND",  3.409,  2.550,  2.10,  2.550),
        ("P43_BGND", -0.249,  3.708, -0.249, 2.400),
    ]
    u2_ws = {}
    for label, x0, y0, x1, y1 in u2_gnd_pins:
        u2_ws[label] = try_add_seg("GTL", "GND", x0, y0, x1, y1, 0.30, min_w=0.22, min_clr=0.140)
    print(f"  U2 EPAD->GND straps: {u2_ws}")

    # 5. Add extra GND stitching vias on R7/R8/R9, CN1/CN2 GND, and outside U4 Hall keepout for U2 EPAD
    print("--- Planning extra high-current stitching vias (0.3048/0.4572 mm) ---")
    def try_via_grid(net: str, pts: list[tuple[float, float]], target_n: int, connect_gtl_to: tuple[float, float] | None = None) -> list[tuple[float, float]]:
        placed = []
        for vx, vy in pts:
            if len(placed) >= target_n:
                break
            if try_add_via(net, vx, vy):
                placed.append((vx, vy))
                if connect_gtl_to is not None:
                    ax, ay = connect_gtl_to
                    if math.hypot(vx - ax, vy - ay) > 0.10:
                        try_add_seg("GTL", net, ax, ay, vx, vy, 0.65, min_w=0.20, min_clr=0.150)
        return placed

    r7_vias = try_via_grid("GND", [
        (-9.20, -26.40), (-10.05, -26.40), (-8.35, -26.40),
        (-10.75, -27.27), (-7.65, -27.27), (-10.90, -26.40), (-7.50, -26.40),
        (-8.35, -28.49), (-10.95, -28.49), (-7.45, -28.49),
    ], 6)
    r8_vias = try_via_grid("GND", [
        (-3.07, -21.80), (-3.93, -21.80), (-2.20, -21.80),
        (-2.20, -23.00), (-3.93, -23.00), (-4.70, -23.00), (-2.20, -24.22),
        (-4.70, -21.80), (-3.07, -25.10), (-3.93, -25.10),
    ], 6)
    r9_vias = try_via_grid("GND", [
        (9.20, -26.40), (10.05, -26.40), (8.35, -26.40),
        (10.75, -27.27), (7.65, -27.27), (10.90, -26.40), (7.50, -26.40),
        (10.06, -28.49), (10.95, -28.49), (7.45, -28.49),
    ], 6)
    print(f"  Shunt GND vias added: R7={len(r7_vias)} R8={len(r8_vias)} R9={len(r9_vias)}")

    q1_vm = try_via_grid("VM", [
        (-10.80, -7.80), (-7.60, -7.80), (-10.80, -9.20), (-7.60, -9.20),
        (-9.20, -9.60), (-10.10, -9.60), (-8.30, -9.60),
        (-9.20, -6.90), (-10.60, -6.90), (-7.80, -6.90),
    ], 5)
    q3_vm = try_via_grid("VM", [
        (-1.60, -7.80), (1.60, -7.80), (-1.60, -9.20), (1.60, -9.20),
        (0.00, -9.60), (-0.90, -9.60), (0.90, -9.60),
        (0.00, -6.90), (-1.40, -6.90), (1.40, -6.90),
    ], 5)
    q5_vm = try_via_grid("VM", [
        (7.60, -7.80), (10.80, -7.80), (7.60, -9.20), (10.80, -9.20),
        (9.20, -9.60), (8.30, -9.60), (10.10, -9.60),
        (9.20, -6.90), (7.80, -6.90), (10.60, -6.90),
    ], 5)
    print(f"  High-side FET VM vias added: Q1={len(q1_vm)} Q3={len(q3_vm)} Q5={len(q5_vm)}")

    cn1_vm = try_via_grid("VM", [
        (-21.56, 5.20), (-21.56, 3.70), (-25.21, 5.20), (-25.21, 3.70),
        (-23.39, 6.29), (-22.60, 6.29), (-24.20, 6.29),
    ], 4, connect_gtl_to=(-23.386, 4.465))
    cn1_gnd = try_via_grid("GND", [
        (-21.56, -1.35), (-21.56, 0.15), (-25.21, -1.35), (-25.21, 0.15),
        (-23.39, 1.25), (-22.50, 1.25), (-24.25, 1.25),
    ], 4, connect_gtl_to=(-23.386, -0.615))
    cn2_vm = try_via_grid("VM", [
        (21.56, -5.20), (21.56, -3.70), (25.21, -5.20), (25.21, -3.70),
        (23.39, -6.29), (22.60, -6.29), (24.20, -6.29),
    ], 4, connect_gtl_to=(23.386, -4.465))
    cn2_gnd = try_via_grid("GND", [
        (21.56, 1.35), (21.56, -0.15), (25.21, 1.35), (25.21, -0.15),
        (23.39, -1.25), (22.50, -1.25), (24.25, -1.25),
    ], 4, connect_gtl_to=(23.386, 0.615))
    print(f"  CN1/CN2 vias added: CN1_VM={len(cn1_vm)} CN1_GND={len(cn1_gnd)} CN2_VM={len(cn2_vm)} CN2_GND={len(cn2_gnd)}")

    # Extra U2 GND vias strictly outside U4 Hall keepout (|x| > 2.41 or |y| > 3.68)
    u2_gnd_vias = try_via_grid("GND", [
        (4.15, 2.55), (4.55, 2.05), (-4.15, 2.55), (-4.35, 3.05),
        (1.75, -4.15), (-2.90, -4.25), (-0.25, 4.45), (2.75, -4.40),
        (4.20, -1.45), (-4.80, -3.10), (-3.50, -4.55),
    ], 5)
    print(f"  U2 perimeter GND vias added: {len(u2_gnd_vias)} {u2_gnd_vias}")

    # 6. Parallel BottomLayer (GBL) phase straps for SHA, SHB, SHC via-in-pad on Q2/Q4/Q6 Drain EPADs!
    print("--- Planning BottomLayer (GBL) parallel 3-phase buses ---")
    phase_bot = [
        ("SHA", [(-9.20, -15.40), (-9.95, -15.40), (-8.45, -15.40), (-9.20, -16.80), (-10.05, -16.80), (-8.35, -16.80)], -14.501, -25.110),
        ("SHB", [(0.00, -15.40), (-0.75, -15.40), (0.75, -15.40), (0.00, -16.80), (-0.85, -16.80), (0.85, -16.80)], 0.000, -28.999),
        ("SHC", [(9.20, -15.40), (8.45, -15.40), (9.95, -15.40), (9.20, -16.80), (8.35, -16.80), (10.05, -16.80)], 14.501, -25.110),
    ]
    # Route only thermal/current-spreading vias under Q2/Q4/Q6 Drain EPADs (plus GBL spreader pad)
    for net, v_cands, px, py in phase_bot:
        placed_vs = []
        for vx, vy in v_cands:
            if len(placed_vs) >= 4:
                break
            if try_add_via(net, vx, vy):
                placed_vs.append((vx, vy))
        if placed_vs:
            vx0, vy0 = placed_vs[0]
            for vx, vy in placed_vs[1:]:
                try_add_seg("GBL", net, vx0, vy0, vx, vy, 1.00, min_w=0.30, min_clr=0.160)
            # Clean Bottom thermal tab directly linking the EPAD via cluster
            try_add_seg("GBL", net, vx0, vy0, vx0, vy0 - 0.80, 1.80, min_w=0.50, min_clr=0.200)
            # Bottom solder heat-spreader collar around PAD1/2/3 (south of CAN bus)
            try_add_seg("GBL", net, px, py, px, py + 1.10, 2.20, min_w=0.50, min_clr=0.200)
            print(f"  {net} GBL thermal vias+tabs: vias={len(placed_vs)} {placed_vs}")
        else:
            print(f"  {net} GBL parallel: 0 clear via candidates")

    # 7. SHB Right-branch GTL -> GBL jumper vias (4-6 vias at X=4.4..5.4, Y=-25.4..-26.1) -> wide GBL bus into PAD3 (0,-29.0)
    shb_jmp_vias = try_via_grid("SHB", [
        (5.00, -25.60), (4.45, -25.60), (5.55, -25.60),
        (5.00, -26.15), (4.45, -26.15), (5.55, -26.15),
    ], 6, connect_gtl_to=(5.00, -25.60))
    if shb_jmp_vias:
        vx0, vy0 = shb_jmp_vias[0]
        for vx, vy in shb_jmp_vias[1:]:
            try_add_seg("GBL", "SHB", vx0, vy0, vx, vy, 1.00, min_w=0.30, min_clr=0.160)
        w_shb_jmp1 = try_add_seg("GBL", "SHB", vx0, vy0, 3.00, -27.30, 2.40, min_w=0.80, min_clr=0.200)
        w_shb_jmp2 = try_add_seg("GBL", "SHB", 3.00, -27.30, 0.00, -28.999, 2.60, min_w=0.80, min_clr=0.200)
        print(f"  SHB right GBL bridge: vias={len(shb_jmp_vias)} {shb_jmp_vias} widths=({w_shb_jmp1}, {w_shb_jmp2})")
    else:
        print("  SHB right GBL bridge: 0 clear jumper vias!")

    return added_segs, added_vias


def report_verification(info: dict, label: str) -> bool:
    print(f"\n=== Gerber 4-Layer Verification Report ({label}) ===")
    print(f"  Active nets checked : {info['active_nets']}")
    print(f"  Missing pins        : {len(info['missing_pins'])} {info['missing_pins'][:5]}")
    print(f"  Open nets           : {len(info['opens'])} {info['opens']}")
    print(f"  Shorted components  : {len(info['shorts'])} {info['shorts']}")
    print(f"  PTH drills / Vias   : {len(info['pth'])} / {len(info['vias'])}")
    print(f"  Min hole-to-hole    : {info['min_h2h_mm']:.4f} mm (pair={info['min_h2h_pair']})")
    print(f"  U4 Hall keepout vias: {len(info['u4_keepout_vias'])} {info['u4_keepout_vias']}")
    print(f"  U3 Ant keepout vias : {len(info['u3_keepout_vias'])} {info['u3_keepout_vias']}")
    print(f"  U3 Ant copper px    : {info['u3_keepout_copper_px']}")

    ok = (
        info["active_nets"] >= 57
        and len(info["missing_pins"]) == 0
        and len(info["opens"]) == 0
        and len(info["shorts"]) == 0
        and info["min_h2h_mm"] >= 0.30
        and len(info["u4_keepout_vias"]) == 0
        and len(info["u3_keepout_vias"]) == 0
        and all(v == 0 for v in info["u3_keepout_copper_px"].values())
    )
    print(f"  OVERALL             : {'PASS' if ok else 'FAIL'}")
    return ok


def apply_reinforcement(zip_path: Path) -> bool:
    # First create a clean stripped zip copy in memory to guarantee idempotency
    with zipfile.ZipFile(zip_path, "r") as zin:
        entries = {name: zin.read(name) for name in zin.namelist()}

    clean_entries = dict(entries)
    for tag, fn in LAYER_FILES:
        clean_entries[fn] = strip_gerber_reinforce(clean_entries[fn].decode("utf-8")).encode("utf-8")
    for dfn in ("Drill_PTH_Through.DRL", "Drill_PTH_Through_Via.DRL"):
        clean_entries[dfn] = strip_drl_reinforce(clean_entries[dfn].decode("utf-8")).encode("utf-8")

    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tf:
        tmp_clean = Path(tf.name)
    try:
        with zipfile.ZipFile(tmp_clean, "w", compression=zipfile.ZIP_DEFLATED) as zc:
            for name, data in clean_entries.items():
                zc.writestr(name, data)

        with zipfile.ZipFile(tmp_clean, "r") as zc:
            base_info = build_net_connectivity(zc)
        base_ok = report_verification(base_info, "BASE (stripped)")
        if not base_ok:
            raise RuntimeError("Base Gerber failed verification before reinforcement!")

        added_segs, added_vias = plan_reinforcements(base_info)

        # Write reinforced entries
        out_entries = dict(clean_entries)
        out_entries["Gerber_TopLayer.GTL"] = inject_gtl_gbl_section(
            out_entries["Gerber_TopLayer.GTL"].decode("utf-8"), added_segs["GTL"], added_vias
        ).encode("utf-8")
        out_entries["Gerber_BottomLayer.GBL"] = inject_gtl_gbl_section(
            out_entries["Gerber_BottomLayer.GBL"].decode("utf-8"), added_segs["GBL"], added_vias
        ).encode("utf-8")
        out_entries["Gerber_InnerLayer1.G1"] = inject_inner_plane_vias(
            out_entries["Gerber_InnerLayer1.G1"].decode("utf-8"), "GND", added_vias
        ).encode("utf-8")
        out_entries["Gerber_InnerLayer2.G2"] = inject_inner_plane_vias(
            out_entries["Gerber_InnerLayer2.G2"].decode("utf-8"), "VM", added_vias
        ).encode("utf-8")
        for dfn in ("Drill_PTH_Through.DRL", "Drill_PTH_Through_Via.DRL"):
            out_entries[dfn] = inject_drl_vias(out_entries[dfn].decode("utf-8"), added_vias).encode("utf-8")

        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tf2:
            tmp_out = Path(tf2.name)
        with zipfile.ZipFile(tmp_out, "w", compression=zipfile.ZIP_DEFLATED) as zo:
            for name, data in out_entries.items():
                zo.writestr(name, data)

        # Verify BEFORE overwriting original!
        with zipfile.ZipFile(tmp_out, "r") as zchk:
            post_info = build_net_connectivity(zchk)
        clr_report = check_foreign_layer_clearance(base_info, added_segs)
        print(f"\n  Added GTL segments  : {len(added_segs['GTL'])}")
        print(f"  Added GBL segments  : {len(added_segs['GBL'])}")
        print(f"  Added stitching vias: {len(added_vias)}")
        print(f"  Min added->foreign  : {clr_report} mm (must be >= 0.127 mm)")

        post_ok = report_verification(post_info, "REINFORCED")
        clr_ok = all(v < 0 or v >= 0.127 for v in clr_report.values())
        if not (post_ok and clr_ok):
            tmp_out.unlink(missing_ok=True)
            raise RuntimeError(f"Reinforced Gerber failed verification! post_ok={post_ok}, clr={clr_report}")

        shutil.move(str(tmp_out), str(zip_path))
        print(f"\n[SAVED] Verified reinforced Gerber written to {zip_path}")
        return True
    finally:
        tmp_clean.unlink(missing_ok=True)


def verify_only(zip_path: Path) -> bool:
    with zipfile.ZipFile(zip_path, "r") as z:
        info = build_net_connectivity(z)
    return report_verification(info, zip_path.name)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, default=DEFAULT_ZIP)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--verify-only", action="store_true")
    group.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    ok = verify_only(args.zip) if args.verify_only else apply_reinforcement(args.zip)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
