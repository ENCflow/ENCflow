#!/usr/bin/env python3
"""floodplain_forest: Ji ら(2026)の公開データの表計算から、例題が使う計測値の CSV(data_ji/)を作る

  python3 -I extract_ji.py <Hydraulic experimental dataset.xlsx> <Analyzed_data.xlsx>

データ: Ji, U., Ryu, J., Marini, G. and Maio, M. (2026): Dataset associated to Ji et al. Field-scale Analysis of
Flow Dynamics and Turbulent Structures in a Compound Channel with Emergent Rigid Floodplain Vegetation.
Zenodo, doi:10.5281/zenodo.19063367(CC BY 4.0)。
  - Hydraulic experimental dataset.xlsx(記録の直下): 水理の条件(6 断面の水位など)、断面の測量、抗力係数の見積もり
  - Velocity_dataset.rar の Velocity_dataset/Analyzed_data.xlsx: 断面 A・B の 84 点の流速の時間平均と乱れの統計
    (rar の展開には RAR5 を読める展開の道具が要る。例: bsdtar -xf Velocity_dataset.rar)
openpyxl が要る。値は表計算のまま書き写し、単位だけを列名に書く(値は変えない)。流速の時系列(ADV_filtered/ の
.dat。展開して 87 MB)は使わない。

書くファイル(data_ji/):
  hydraulics.csv  断面ごとの水理の条件(シート Hydraulic characteristics)。区間の値(S0・Sw・Sf・C・f・n)は見出しの行
  sections.csv    断面の測量の点(シート Cross-section geometry。A・B は測量、C1〜C4 は A・B からの内挿)
  velocity.csv    断面 A・B の計測点の流速の時間平均と乱れの統計(Analyzed_data.xlsx のシート Secion_A・Secion_B)
  vegetation.csv  円柱の配列の諸元と、8 つの式で見積もった抗力係数(シート Drag coefficients)
"""
import os
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_ji")
SOURCE = ("# source: Ji, U., Ryu, J., Marini, G. and Maio, M. (2026), Dataset associated to Ji et al. Field-scale Analysis "
          "of Flow Dynamics and Turbulent Structures in a Compound Channel with Emergent Rigid Floodplain Vegetation, "
          "Zenodo, doi:10.5281/zenodo.19063367 (CC BY 4.0)\n")


def cell(ws, ref):
    return ws[ref].value


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.10g}"
    return str(v)


def hydraulics(wb, f):
    ws = wb["Hydraulic characteristics"]
    cols = [("section", "A"), ("x_m", "B"), ("Q_m3s", "C"), ("area_m2", "D"), ("perimeter_m", "E"), ("R_m", "F"),
            ("wl_m", "G"), ("zmc_m", "H"), ("zfp_m", "I"), ("hmc_m", "J"), ("hfp_m", "K"), ("Dr", "L"),
            ("U0_ms", "M"), ("Umc_ms", "N"), ("Ufp_ms", "O"), ("Fr", "P"), ("Re_1e5", "Q")]
    reach = {k: cell(ws, c + "6") for k, c in (("S0", "R"), ("Sw", "S"), ("Sf", "T"), ("C", "U"), ("f", "V"),
                                               ("n", "W"))}
    f.write(SOURCE)
    f.write("# sheet 'Hydraulic characteristics'. x = distance from the upstream boundary section; wl = water level "
            "(El. m; A and B interpolated from the adjacent sections by the authors); zmc, zfp = main channel and "
            "floodplain bed elevations; hmc, hfp = depths; Dr = hfp/hmc; U0 = Q/area; Umc, Ufp = mean velocities of "
            "the main channel and floodplain (A and B only)\n")
    f.write("# reach values given on the row of section A: " + ", ".join(f"{k} = {fmt(v)}" for k, v in reach.items())
            + "\n")
    f.write(",".join(k for k, _ in cols) + "\n")
    for r in range(6, 12):
        f.write(",".join(fmt(cell(ws, c + str(r))) for _, c in cols) + "\n")


def sections(wb, f):
    ws = wb["Cross-section geometry"]
    f.write(SOURCE)
    f.write("# sheet 'Cross-section geometry'. Y = transverse coordinate (m), Z = bed elevation (El. m); points ordered "
            "from the left bank to the right bank. surveyed = 1 for sections A and B (total station); C1-C4 were "
            "interpolated between A and B by the authors along the bed slope\n")
    f.write("section,x_m,point,Y_m,Z_m,surveyed\n")
    blocks = [("A", "A", 5), ("C1", "F", 5), ("C2", "K", 5), ("B", "A", 17), ("C3", "F", 17), ("C4", "K", 17)]
    for name, col, r0 in blocks:
        c0 = openpyxl.utils.column_index_from_string(col)
        for k in range(8):
            r = r0 + k
            lab, x, y, z = (ws.cell(r, c0 + d).value for d in range(4))
            if not str(lab).startswith(name + "-"):
                sys.exit(f"extract_ji.py: unexpected label {lab!r} for section {name}")
            f.write(f"{name},{fmt(x)},{k + 1},{fmt(y)},{fmt(z)},{1 if name in ('A', 'B') else 0}\n")


def velocity(wb, f):
    f.write(SOURCE)
    f.write("# Velocity_dataset/Analyzed_data.xlsx, sheets 'Secion_A' and 'Secion_B' (time averages of the filtered "
            "ADV records, 25 Hz, 600-900 s). y = transverse position (cm), z = height (cm), U = mean streamwise "
            "velocity, TKE = turbulent kinetic energy, cov = velocity covariances. The dataset does not state the "
            "origins of y and z; matching the points to the survey of the section shows y = 0 at the floodplain "
            "edge (survey point 4), y positive towards the main channel, and z above the main channel bed "
            "elevation of hydraulics.csv (README)\n")
    f.write("section,y_cm,z_cm,U_ms,TKE_m2s2,covuv_m2s2,covuw_m2s2,covvw_m2s2\n")
    for name, sheet in (("A", "Secion_A"), ("B", "Secion_B")):
        ws = wb[sheet]
        if [ws.cell(2, c).value for c in range(2, 9)] != ["y (cm)", "z (cm)", "U (m/s)", "TKE (m2/s2)",
                                                          "covuv (m2/s2)", "covuw (m2/s2)", "covvw (m2/s2)"]:
            sys.exit(f"extract_ji.py: unexpected columns in sheet {sheet}")
        n = 0
        for r in range(3, ws.max_row + 1):
            vals = [ws.cell(r, c).value for c in range(2, 9)]
            if vals[0] is None:
                continue
            f.write(f"{name}," + ",".join(fmt(v) for v in vals) + "\n")
            n += 1
        if n != 84:
            sys.exit(f"extract_ji.py: sheet {sheet} has {n} points, expected 84")


def vegetation(wb, f):
    ws = wb["Drag coefficients"]
    f.write(SOURCE)
    f.write("# sheet 'Drag coefficients'. Vegetation: N cylinders of diameter d in a zone of width W and length L; "
            "s = centre-to-centre distance; m = cylinders per unit bed area; phi = solid volume fraction; Vp = pore "
            "velocity (mean velocity of the floodplain at section B). CD_*: drag coefficient estimated by the models "
            "named (D'Ippolito et al. 2019 gives two values)\n")
    f.write("key,value\n")
    for col, key in zip("BCDEFGHI", ("N", "W_m", "L_m", "d_m", "s_m", "m_per_m2", "phi", "Vp_ms")):
        f.write(f"{key},{fmt(cell(ws, col + '6'))}\n")
    for col, key in (("B", "CD_SchlichtingGersten1982"), ("D", "CD_Ishikawa2000"), ("F", "CD_TaninoNepf2008"),
                     ("H", "CD_Kothyari2009"), ("J", "CD_ChengNguyen2011"), ("L", "CD_Cheng2013"),
                     ("N", "CD_LiuZeng2017"), ("P", "CD_DIppolito2019a"), ("Q", "CD_DIppolito2019b")):
        f.write(f"{key},{fmt(cell(ws, col + '19'))}\n")


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python3 -I extract_ji.py <Hydraulic experimental dataset.xlsx> <Analyzed_data.xlsx>")
    os.makedirs(OUT, exist_ok=True)
    hyd = openpyxl.load_workbook(sys.argv[1], data_only=True)
    ana = openpyxl.load_workbook(sys.argv[2], data_only=True)
    for name, fn, wb in (("hydraulics.csv", hydraulics, hyd), ("sections.csv", sections, hyd),
                         ("velocity.csv", velocity, ana), ("vegetation.csv", vegetation, hyd)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            fn(wb, f)
        print(f"wrote data_ji/{name}")


if __name__ == "__main__":
    main()
