#!/usr/bin/env python3
# =====================================================================
# gwseep: wq.csv と濃度の分布の reference 非依存検定(水質 W3。developer.md §30.5・§30.13)
#   closure : 台帳の閉合 to_gw − seep = mass_gw と総質量保存
#             (閉領域なので 地表+地下 = 初期質量 4000 g)、
#             輸送の活性(to_gw > 0 かつ seep > 0)
#   immobile: wq_rg=1e12 の完全不動化(seep ≈ 0、mass_gw = to_gw)
#   許容は es15.7(有効8桁)の出力精度相当の相対 1e-6
#   conc DIR: R = 1 の地表の濃度が初期の 100 mg/L のまま(判定 4)。濃度 C・水深 H の分布
#             (テキストのラスタ。9999 = 最大値の分布を除くすべて)の水深が 1 mm を超えるセル
#             (乾湿の閾値 dd の既定。水深が dd 以下のセルは C = 0 と出力される)で
#             |C − 100| ≤ 1e-3 mg/L(相対 1e-5)。雨がなく、浸透の同伴は地下水の側方の段より前に
#             行うので(§30.13)、水と物質が同じ割合で動き、正しい計算のずれは丸めの大きさになる。
#             許容はほかのビルドの丸めの余裕で、分布の印字(小数 4 桁、0.5e-4)より大きい
# CI のランナーには numpy がないので、標準ライブラリだけで読む(developer.md §10)
# =====================================================================
import csv
import glob
import os
import sys

mode, path = sys.argv[1], sys.argv[2]
m0 = 100.0 * 0.05 * 40 * 20     # 初期質量 = c0 × h0 × 面積 = 4000 g
c0 = 100.0                      # 初期の濃度 (mg/L)
tol = 1.0e-6                    # 出力精度相当の相対許容
ctol = 1.0e-5                   # 濃度の相対許容(判定 4。1e-3 mg/L)
hmin = 1.0e-3                   # 濃度を調べる水深の下限 (m) = dd の既定(dd 以下は C = 0 と出力)
rc = 0
if mode in ("closure", "immobile"):
    rows = list(csv.reader(open(path)))
    d = dict(zip(rows[0], (float(x) for x in rows[-1])))


def chk(label, a, b, scale):
    global rc
    ok = abs(a - b) <= tol * abs(scale)
    print(f"  {label}: {a:.7e} vs {b:.7e} -> {'OK' if ok else 'NG'}")
    if not ok:
        rc = 1


def read_map(p):
    """テキストのラスタ(ヘッダなし、1 行が 1 列の並び)を数の並びにする"""
    return [float(x) for line in open(p) for x in line.split()]


if mode in ("closure", "immobile"):
    print(f"Check_gwseep {mode}: {path} (t = {rows[-1][0]} s)")
if mode == "closure":
    chk("to_gw - seep = mass_gw", d["to_gw_g"] - d["seep_g"], d["mass_gw_g"], d["to_gw_g"])
    chk("mass_surface + mass_gw = init", d["mass_surface_g"] + d["mass_gw_g"], m0, m0)
    if d["to_gw_g"] > 0.0 and d["seep_g"] > 0.0:
        print("  to_gw/seep both positive -> OK")
    else:
        print("  NG: to_gw_g and seep_g must be positive (transport inactive?)")
        rc = 1
elif mode == "immobile":
    chk("mass_gw = to_gw (R=1e12)", d["mass_gw_g"], d["to_gw_g"], d["to_gw_g"])
    if d["seep_g"] <= tol * d["to_gw_g"]:
        print(f"  seep_g = {d['seep_g']:.3e} ~ 0 -> OK")
    else:
        print(f"  NG: seep_g = {d['seep_g']:.3e} (must be ~0 at R=1e12)")
        rc = 1
elif mode == "conc":
    print(f"Check_gwseep conc: {path}")
    names = sorted(f for f in glob.glob(os.path.join(path, "C[0-9][0-9][0-9][0-9].txt"))
                   if not f.endswith("C9999.txt"))
    if not names:
        print("  NG: no concentration maps (C????.txt)")
        rc = 1
    for f in names:
        k = os.path.basename(f)[1:5]
        c = read_map(f)
        h = read_map(os.path.join(path, f"H{k}.txt"))
        wet = [ci for ci, hi in zip(c, h) if hi > hmin]
        if not wet:
            print(f"  map {k}: no wet cell -> NG")
            rc = 1
            continue
        dev = max(abs(ci - c0) for ci in wet)
        ok = dev <= ctol * c0
        print(f"  map {k}: {len(wet)} wet cells, C {min(wet):.4f} .. {max(wet):.4f}, "
              f"max |C - {c0:g}| = {dev:.2e} (tol {ctol * c0:.0e}) -> {'OK' if ok else 'NG'}")
        if not ok:
            rc = 1
else:
    print(f"usage: Check_gwseep.py {{closure|immobile}} wq.csv | conc DIR (got '{mode}')")
    rc = 2
sys.exit(rc)
