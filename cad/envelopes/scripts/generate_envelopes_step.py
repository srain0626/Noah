"""Generate Track 0 ICD boundary dummy STEP envelopes (NOMAD v2.4.0).

Outputs:
  - cad/envelopes/actuator_qdd_envelope_v24.step  (ICD-ACT-1B: OD85 x 50 mm + OD20x2 pilot)
  - cad/envelopes/modport_top_deck_v10.step       (ICD-MODPORT: 80x80x10 mm, 40x40 M4, 2x D5 pins)

References:
  - contracts/icd_mechanical.md (§1, §3)
  - contracts/system_params.yaml
  - cad/envelopes/cadpilot/fusion_scripts.py (SHOWME_ENV1)
"""

from __future__ import annotations

import math
from pathlib import Path

import build123d as bd

OUT_DIR = Path(__file__).resolve().parents[1]


def build_actuator_envelope() -> bd.Part:
    """Build Act-B QDD outer envelope dummy in mm (Z=0 rear cover face, +Z output)."""
    with bd.BuildPart() as part:
        # Main OD85 x 50 mm cylinder (Z = 0..50 mm)
        bd.Cylinder(
            radius=42.5,
            height=50.0,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        # Front centering pilot boss OD20 x 2 mm (Z = 50..52 mm)
        with bd.Locations((0.0, 0.0, 50.0)):
            bd.Cylinder(
                radius=10.0,
                height=2.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # Rear stator bolt circle: 6x M3 clearance (D3.4) @ PCD OD76.0 (0 + 60k deg)
        rear_locs = [
            (38.0 * math.cos(math.radians(60 * k)), 38.0 * math.sin(math.radians(60 * k)), 0.0)
            for k in range(6)
        ]
        with bd.Locations(*rear_locs):
            bd.Cylinder(
                radius=1.7,
                height=8.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        # Front output bolt circle: 6x M3 clearance (D3.4) @ PCD OD32.0 (30 + 60k deg)
        front_locs = [
            (
                16.0 * math.cos(math.radians(30 + 60 * k)),
                16.0 * math.sin(math.radians(30 + 60 * k)),
                44.0,
            )
            for k in range(6)
        ]
        with bd.Locations(*front_locs):
            bd.Cylinder(
                radius=1.7,
                height=6.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        # Radial XT30PW(2+2) connector pockets at 30 deg and 210 deg (Z = 0..11.5 mm, width 15 mm)
        for ang_deg in (30.0, 210.0):
            with bd.Locations(bd.Location((0.0, 0.0, 5.75), (0.0, 0.0, ang_deg))):
                with bd.Locations((40.5, 0.0, 0.0)):
                    bd.Box(6.0, 15.0, 11.5, mode=bd.Mode.SUBTRACT)
        # Side USB-C access slot along 120 deg sector (width 12 mm, height 7 mm, Z = 3..10 mm)
        with bd.Locations(bd.Location((0.0, 0.0, 6.5), (0.0, 0.0, 99.3))):
            with bd.Locations((40.0, 0.0, 0.0)):
                bd.Box(8.0, 12.0, 7.0, mode=bd.Mode.SUBTRACT)

    part.part.label = "Actuator_QDD_Env_v24"
    return part.part


def build_modport_envelope() -> bd.Part:
    """Build Noah-ModPort-B top-deck docking plate dummy (80x80x10 mm)."""
    with bd.BuildPart() as part:
        bd.Box(
            80.0,
            80.0,
            10.0,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        # 40x40 mm M4 heat-set insert grid (D5.6 x 6.0 mm max depth from top face Z=10)
        m4_locs = [(dx, dy, 4.0) for dx in (-20.0, 20.0) for dy in (-20.0, 20.0)]
        with bd.Locations(*m4_locs):
            bd.Cylinder(
                radius=2.8,
                height=6.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        # 2x D5 H7 dowel pin sockets (D5.06 x 5.0 mm) at (0, +-25.0 mm)
        pin_locs = [(0.0, -25.0, 5.0), (0.0, 25.0, 5.0)]
        with bd.Locations(*pin_locs):
            bd.Cylinder(
                radius=2.53,
                height=5.0,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )

    part.part.label = "ModPort_TopDeck_Env_v10"
    return part.part


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    act = build_actuator_envelope()
    modport = build_modport_envelope()

    act_path = OUT_DIR / "actuator_qdd_envelope_v24.step"
    mp_path = OUT_DIR / "modport_top_deck_v10.step"
    bd.export_step(act, str(act_path))
    bd.export_step(modport, str(mp_path))

    for name, solid, path in (
        ("Actuator_QDD_Env_v24", act, act_path),
        ("ModPort_TopDeck_Env_v10", modport, mp_path),
    ):
        bb = solid.bounding_box()
        print(
            f"[OK] {name} -> {path.name} | "
            f"vol={solid.volume:.1f} mm3 | "
            f"size=({bb.size.X:.2f}, {bb.size.Y:.2f}, {bb.size.Z:.2f}) mm"
        )


if __name__ == "__main__":
    main()
