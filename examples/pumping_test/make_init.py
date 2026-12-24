#!/usr/bin/env python3
"""pumping_test: 井戸の揚水試験(USGS の 3 つの試験)の計算の設定を作る

  python3 make_init.py            すべての組の計算の設定を runs/<組>/<計算>/param.txt に書く
  python3 make_init.py <組> ...   指定した組だけ書く(例: test)

組(透水係数 K と比湧水量 Sy の決め方。値は VALUES)
  test   その揚水試験の解析で求められた値                 wichita・grand_island・cape_cod
  other  揚水試験を使わない方法(室内試験・流速計)の値   wichita・grand_island・cape_cod
  pen    井戸が帯水層の一部だけを貫くことを考えた解析の値   grand_island
  sy     test の K で、Sy だけを変える                     grand_island
  dx     test の値で、格子の幅だけを変える                 grand_island

計算の作り方(README の「計算の設定」)
  一様な帯水層の中央のセルに井戸を 1 本置く。入力はすべて設定ファイル 1 つに書き、param.txt(注釈付きの雛形)の行を差し替えて作る。
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 単位の換算
FT = 0.3048                       # 1 ft (m)
GAL = 231 * 0.0254 ** 3           # 1 米ガロン(231 立方インチ。m3)
GPM = GAL / 60.0                  # 1 gal/min (m3/s)


def gpd(k):
    """透水係数の単位 gal/day/ft2(Meinzer の単位)を m/s に直す"""
    return k * GAL / 86400.0 / FT ** 2


# ---- 試験。Q = 揚水量 (m3/s)、tp = 揚水の長さ (分)、tt = 計算時間 (分)、b = 初めの飽和帯の厚さ (m)、depth = 地表から帯水層の底まで (m)、
#      dx = 格子の幅 (m)、half = 井戸から領域の端までの距離の目安 (m)、dt_rec = 記録の間隔 (s)
TESTS = {"wichita": {"Q": 1000 * GPM, "tp": 18 * 1440, "tt": 18 * 1440, "b": 26.8 * FT, "depth": 46.5 * FT,
                     "dx": 20.0, "half": 800.0, "dt_rec": 1800},
         "grand_island": {"Q": 540 * GPM, "tp": 2879, "tt": 4510, "b": 100 * FT, "depth": 110 * FT, "dx": 10.0, "half": 500.0, "dt_rec": 180},
         "cape_cod": {"Q": 42.8 * FT ** 3 / 60.0, "tp": 4360, "tt": 4360, "b": 168.9 * FT, "depth": 187.9 * FT,
                      "dx": 10.0, "half": 500.0, "dt_rec": 100}}

# ---- 透水係数 K (m/s) と比湧水量 Sy。b を書いた計算は、飽和帯の厚さも変える
VALUES = {("test", "wichita"): {"K": gpd(5750), "Sy": 0.30},                        # Jacob (1963) 249〜254 ページ
          ("test", "grand_island"): {"K": gpd(997), "Sy": 0.217},                   # Wenzel (1936, 1942)
          ("test", "cape_cod"): {"K": 0.2331 * FT / 60.0, "Sy": 0.266},             # Moench ほか (2001) 表 7
          ("other", "wichita"): {"K": gpd(2470), "Sy": 0.27},                       # 室内試験(Wenzel 1942、142〜143 ページ)
          ("other", "grand_island"): {"K": gpd(1200), "Sy": 0.245},                 # 室内試験(Wenzel 1936、47・56 ページ)
          ("other", "cape_cod"): {"K": 0.123e-2, "Sy": 0.26, "b": 160 * FT},        # 流速計(Hess ほか 1992)、Johnson (1967) の表
          ("pen", "grand_island"): {"K": gpd(1840), "Sy": 0.18},                    # Jacob (1963) 255〜271 ページ
          ("sy", "sy092"): {"K": gpd(997), "Sy": 0.092},                            # 初めの 6 時間の見かけの値(Wenzel 1936、表 17)
          ("sy", "sy161"): {"K": gpd(997), "Sy": 0.161}}                            # 初めの 24 時間の見かけの値(同じ表)
SETS = {"test": "揚水試験の解析の値", "other": "揚水試験を使わない方法の値", "pen": "井戸が帯水層の一部だけを貫くことを考えた解析の値",
        "sy": "Sy だけを変える", "dx": "格子の幅だけを変える"}
DX_SET = (5.0, 20.0, 40.0, 80.0)  # 組 dx の格子の幅 (m)。計算は揚水を止めるまで
RMAX = 300.0                      # プローブを置く、井戸からの距離の上限 (m)
DTS = (15, 20, 30, 45, 50, 60, 90, 120, 180, 300, 600)   # 時間刻みの候補 (s)
SUM_L_DR = 10.0 / 3.0             # 側方流の安定条件の係数 Σ l/Δr(正方形のセルで gw_diagratio = 1/3 のとき)
TEMPLATE = ("test", "grand_island")   # param.txt(注釈付きの雛形)が指す計算


def dt_limit(run):
    """側方流の安定条件による時間刻みの上限 (s)。Δt ≤ Sy Δx² / (2 K sd0 Σ l/Δr)"""
    return run["Sy"] * run["dx"] ** 2 / (2.0 * run["K"] * run["depth"] * SUM_L_DR)


def plan(names):
    """計算の並び。{(組, 計算の名前): 設定の辞書}。設定 = TESTS の項目 + K・Sy・dx・nx(1 辺のセルの数。奇数)・dt"""
    keys = [k for k in VALUES if k[0] in names]
    runs = {k: dict(TESTS.get(k[1], TESTS["grand_island"]), test=k[1] if k[1] in TESTS else "grand_island") for k in keys}
    for k in keys:
        runs[k].update(VALUES[k])
        runs[k]["depth"] += runs[k]["b"] - TESTS[runs[k]["test"]]["b"]          # 厚さを変えるときは、地下水面までの深さを変えない
    if "dx" in names:
        for dx in DX_SET:
            runs[("dx", f"dx{dx:03.0f}")] = dict(TESTS["grand_island"], test="grand_island", **VALUES[TEMPLATE])
            runs[("dx", f"dx{dx:03.0f}")].update(dx=dx, tt=2880)
    for r in runs.values():
        r["nx"] = 2 * round(r["half"] / r["dx"]) + 1
        r["dt"] = max(d for d in DTS if d <= 0.95 * dt_limit(r))
        r["np"] = round(RMAX / r["dx"]) + 1
    return runs


def write_param(name, run):
    """param.txt(注釈付きの雛形)の行を差し替えて、runs/<組>/<計算>/param.txt を書く"""
    rel = "/".join(("runs",) + name)
    c, tt, q = (run["nx"] + 1) // 2, run["tt"] * 60.0, f"{run['Q']:.6g}"
    rep = {"dt": f"{run['dt']:g}", "tt": f"{tt:.10g}", "dt_disp": f"{tt / 10:.10g}", "dt_file": f"{tt:.10g}",
           "dt_recrd": f"{max(run['dt_rec'], run['dt']):g}", "dir_result": f"'{rel}/result'",
           "nx": f"{run['nx']}", "ny": f"{run['nx']}", "dx": f"{run['dx']:g}", "dy": f"{run['dx']:g}",
           "z0": f"{run['depth']:.7g}", "sd0": f"{run['depth']:.7g}", "sy0": f"{run['Sy']:g}",
           "gw_sat0": f"{run['b'] / run['depth']:.7g}", "gw_ksh_mmh": f"{run['K'] * 3.6e6:.6g}",
           "gwp_cell(:,1,1)": f"{c}, {c}", "gwp_val(:,1,1)": f"0, {q}", "gwp_val(:,2,1)": f"{run['tp']:g}, {q}",
           "gwp_val(:,3,1)": f"{run['tp'] + 0.01:.8g}, 0",
           "pbxy(1,:)": ", ".join(str(c + k) for k in range(run["np"])), "pbxy(2,:)": f"{run['np']}*{c}"}
    out = [f"! このファイルは make_init.py が ../../../param.txt から生成する(組 {name[0]}: {SETS[name[0]]})"]
    done = {}
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        line = line.split("!", 1)[0].rstrip()                       # 注釈は雛形だけに置く
        m = re.match(r"\s*([a-z_0-9]+(?:\([0-9:,]+\))?)\s*=\s*(.*)", line)
        if m and m.group(1) in rep:
            done[m.group(1)] = m.group(2)
            line = f"  {m.group(1)} = {rep[m.group(1)]}"
        if line:
            out.append(line)
    if set(rep) - set(done):
        sys.exit(f"make_init.py: param.txt has no line for {sorted(set(rep) - set(done))}")
    if name == TEMPLATE:                                            # 雛形の値が、表の値から作った値と同じか
        bad = [k for k in rep if k != "dir_result" and done[k] != rep[k]]
        if bad:
            sys.exit("make_init.py: param.txt differs from the tables: " + ", ".join(f"{k} = {done[k]} (expected {rep[k]})" for k in bad))
    ddir = os.path.join(HERE, "runs", *name)
    os.makedirs(ddir, exist_ok=True)
    with open(os.path.join(ddir, "param.txt"), "w", encoding="utf-8") as g:
        g.write("\n".join(out) + "\n")


def main():
    names = sys.argv[1:] or list(SETS)
    unknown = [n for n in names if n not in SETS]
    if unknown:
        sys.exit(f"make_init.py: unknown set {unknown[0]}")
    for name, run in plan(names).items():
        write_param(name, run)
        steps = math.ceil(run["tt"] * 60 / run["dt"])
        print(f"runs/{'/'.join(name)}: K = {run['K']:.3e} m/s, Sy = {run['Sy']:g}, b = {run['b']:.2f} m, dx = {run['dx']:g} m, "
              f"{run['nx']} x {run['nx']} cells, dt = {run['dt']:g} s (limit {dt_limit(run):.0f} s), {steps} steps")


if __name__ == "__main__":
    main()
