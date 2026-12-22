"""Pytest verification for Board1 v1.1 (Ø66.0 mm 4-layer) Gerber, Drill, BOM, and CPL files."""

from __future__ import annotations

import csv
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
JLCPCB_DIR = ROOT / "hardware" / "jlcpcb"
sys.path.insert(0, str(JLCPCB_DIR / "scripts"))

import reinforce_and_verify_gerber_v11 as rv  # noqa: E402


def test_bom_and_cpl_parity_and_instock_replacements():
    bom_rows = list(csv.DictReader((JLCPCB_DIR / "BOM_Noah_QDD_FOC_v1.1.csv").open(encoding="utf-8-sig")))
    cpl_all = list(csv.DictReader((JLCPCB_DIR / "CPL_Noah_QDD_FOC_v1.1.csv").open(encoding="utf-8-sig")))
    cpl_top = list(csv.DictReader((JLCPCB_DIR / "CPL_TopOnly_SMT_v1.1.csv").open(encoding="utf-8-sig")))

    bom_des = {}
    for row in bom_rows:
        des_list = [d.strip() for d in row["Designator"].split(",") if d.strip()]
        assert len(des_list) == int(row["Quantity"])
        for d in des_list:
            assert d not in bom_des
            bom_des[d] = row

    all_des = {r["Designator"].strip() for r in cpl_all}
    top_des = {r["Designator"].strip() for r in cpl_top}

    assert set(bom_des.keys()) == all_des
    assert len(all_des) == 64
    assert len(top_des) == 60
    assert sorted(all_des - top_des) == ["C24", "CN1", "CN2", "U4"]

    # Confirm out-of-stock LCSC codes C15849 / C51118 were replaced by C90540 / C23380830
    for c_des in ("C10", "C12", "C13", "C22"):
        assert bom_des[c_des]["LCSC Part #"] == "C90540"
    assert bom_des["U1"]["LCSC Part #"] == "C23380830"
    assert all(r["LCSC Part #"] not in ("C15849", "C51118") for r in bom_rows)


def test_gerber_v11_4layer_connectivity_and_keepouts():
    zip_path = JLCPCB_DIR / "Gerber_Noah_QDD_FOC_v1.1.zip"
    assert zip_path.exists()
    with zipfile.ZipFile(zip_path, "r") as z:
        info = rv.build_net_connectivity(z)

    assert info["active_nets"] == 57
    assert info["missing_pins"] == []
    assert info["opens"] == {}
    assert info["shorts"] == {}
    assert info["min_h2h_mm"] >= 0.30
    assert info["u4_keepout_vias"] == []
    assert info["u3_keepout_vias"] == []
    assert all(px == 0 for px in info["u3_keepout_copper_px"].values())
    assert len(info["vias"]) >= 270
    assert len(info["pth"]) >= 290
