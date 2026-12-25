#!/usr/bin/env python3
"""subsurface_dam: 沖縄の地下ダム(米須地下ダムとみられる。README)の止水壁を挟む潮汐応答の計算の入力を作る

  python3 make_init.py      data/ に地図と水位の時系列を、runs/<組>/<計算>/param.txt に設定を書く

組(モデルの形。README の「計算の設定」)
  strip     壁に直交する帯。壁は一様に漏れる。8 本の帯を 1 つの格子に並べ、帯ごとに壁の透水係数を変える
  opening   平面。壁の 1 か所(1 セルの幅)だけが水を通し、ほかは健全な壁。孔の通しやすさは、観測の平均の水位差のときに
            孔を通る流量が、海岸の湧水を保つための流量になるように、帯水層の透水係数ごとに決める
計算の名前は帯水層の透水係数 (m/s)。opening/half は、孔を通る流量を半分とみなした計算

どちらも、北端の 1 行が止水壁の海側で、海側の観測井の水位(obs/wells_2023.csv)を毎時与える。その南の行が内陸側の帯水層。
壁は、2 つの行の境(番号の地図 *_zone.txt の境)に立つ。内陸側は、海側の水位の平均から始める(平均の水位差は与えない)。
"""
import csv
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = 86400.0

# ---- 止水壁と帯水層(出典は README の表)
T_WALL = 0.55               # 止水壁の厚さ (m)
K_DESIGN = 1.0e-8           # 止水壁の透水係数の設計値 (m/s)
CREST = 4.0                 # 天端の標高 (m)
BASE = -40.0                # 帯水層の底の標高 (m)。仮定
SY = 0.09                   # 有効間隙率
SAT0 = 0.9                  # 初めの飽和度。地表の高さを、初めの水位が海側の平均になるように決める
Q_SPRING = 2086.4 / DAY     # 海岸の湧水を保つための流量 (m3/s)
R_WELL = 30.0               # 孔から内陸側の井戸までの距離 (m)。仮定(孔の値を決めるときだけに使う)
MARGIN = 0.15               # 水位を与えるセルの底と、最も低い水位の間 (m)

# ---- 帯: (海側の観測井, 止水壁の透水係数 (m/s))
STRIPS = [("Wd", 6.0e-9), ("Wd", 1.0e-8), ("Ed", 3.0e-8), ("Ed", 1.0e-7), ("Ed", 3.0e-7), ("Ed", 5.4e-7), ("Ed", 1.0e-6), ("Ed", 3.0e-6)]
STRIP = {"dx": 5.0, "nin": 80}                      # 格子の幅 (m) と、内陸側の行の数
OPENING = {"dx": 10.0, "nin": 30, "half": 30}       # half = 孔のセルから東西の端までのセルの数
RUNS = {("strip", "k1.0e-4"): 1.0e-4, ("strip", "k2.2e-4"): 2.2e-4, ("strip", "k1.0e-3"): 1.0e-3,
        ("opening", "k1.0e-3"): 1.0e-3, ("opening", "k2.0e-3"): 2.0e-3, ("opening", "k4.0e-3"): 4.0e-3, ("opening", "half"): 1.0e-3}
TEMPLATE = {"strip": "k2.2e-4", "opening": "k2.0e-3"}   # param_<組>.txt(注釈付きの雛形)が指す計算
DTS = (7.2, 10, 12, 15, 20, 24, 30, 36, 50, 60, 72)      # 時間刻みの候補 (s)。1800 s の約数
SUM_L_DR = 10.0 / 3.0       # 側方流の安定条件の係数 Σ l/Δr(正方形のセルで gw_diagratio = 1/3 のとき)
R_CELL = 0.403              # 壁に接する 1 セルから水が広がるときの、そのセルの水位に当たる半径 ÷ Δx(8 近傍の流れと鏡像の
#                             対数の分布から求めた値。1 本の井戸の値 0.163 の平方根。独自)


def read_obs():
    """観測の地下水位。{井戸: [(日, 水位 (m)), ...]}"""
    out = {k: [] for k in ("Wd", "Wu", "Ed", "Eu")}
    with open(os.path.join(HERE, "obs", "wells_2023.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(line for line in f if not line.startswith("#")):
            for k in out:
                if r[k]:
                    out[k].append((float(r["day"]), float(r[k])))
    return out


OBS = read_obs()


def mean(well):
    v = [q for _, q in OBS[well]]
    return sum(v) / len(v)


def depth(well):
    """内陸側の土層厚 (m)。初めの飽和度 SAT0 で、初めの水位が海側の水位の平均になる"""
    return (mean(well) - BASE) / SAT0


def bed(well):
    """水位を与えるセルの底の標高 (m)"""
    return round(min(q for _, q in OBS[well]) - MARGIN, 2)


def opening_wall(calc):
    """孔のあるセルの面の (通しやすさ C (m2/s), 漏水係数 (1/s), 帯水層の中の損失の割合)。観測の平均の水位差 ÷ 流量 =
    孔の抵抗 1/C + 帯水層の抵抗(壁を挟む 2 つのセルの間 1/T と、孔のセルから井戸までの広がり ln(r/r0)/(π T))"""
    dx, b, tr = OPENING["dx"], mean("Ed") - BASE, RUNS[("opening", calc)] * (mean("Ed") - BASE)
    total = (mean("Eu") - mean("Ed")) / (Q_SPRING * (0.5 if calc == "half" else 1.0))
    loss = (1.0 + math.log(R_WELL / (R_CELL * dx)) / math.pi) / tr
    if loss >= total:
        sys.exit(f"make_init.py: opening/{calc}: the aquifer alone resists more than the observed flow and level difference")
    c = 1.0 / (total - loss)
    return c, c / (dx * b), loss / total


def write_map(name, rows, fmt):
    with open(os.path.join(HERE, "data", name), "w", encoding="ascii") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def write_leak(name, leak, nin):
    """漏水係数の地図 (1/day) を書く。leak = 列ごとの値 (1/s)"""
    write_map(name, [[0.0] * len(leak)] + [[v * DAY for v in leak]] * nin, "%.6e")


def write_maps(tag, wells, nin):
    """漏水係数のほかの地図を書く。wells = 列ごとの海側の観測井(None = 領域外の仕切り)"""
    sea = lambda f, no: [no if w is None else f(w) for w in wells]
    write_map(tag + "_z.txt", [sea(bed, 0.0)] + [sea(lambda w: depth(w) + BASE, 0.0)] * nin, "%.4f")
    # 水位を与えるセルの土層厚は、水位の平均での飽和帯の厚さ(満ちたセルの飽和帯の厚さは、湛水の深さによらず土層厚になる)
    write_map(tag + "_sd.txt", [sea(lambda w: mean(w) - BASE, 1.0)] + [sea(depth, 1.0)] * nin, "%.4f")
    write_map(tag + "_mask.txt", [sea(lambda w: 1, 0)] * (nin + 1), "%d")
    write_map(tag + "_rw.txt", [sea(lambda w: 1, 0)] + [[0] * len(wells)] * nin, "%d")
    write_map(tag + "_zone.txt", [[0] * len(wells)] + [[1] * len(wells)] * nin, "%d")
    for w in ("Wd", "Ed"):
        cells = [i + 1 for i, q in enumerate(wells) if q == w]
        if cells:
            with open(os.path.join(HERE, "data", f"{tag}_cells_{w}.txt"), "w", encoding="ascii") as f:
                f.writelines(f"{i} 1\n" for i in cells)


def write_series(well):
    """海側の水位の時系列(時刻 (分)、水位 (m))。最初の読み取りより前は、最初の値"""
    s = [(0.0, OBS[well][0][1])] + [q for q in OBS[well] if q[0] > 0.0]
    with open(os.path.join(HERE, "data", f"stage_{well}.txt"), "w", encoding="ascii") as f:
        f.writelines(f"{t * 1440:.3f} {v:.4f}\n" for t, v in s)


def dt_limit(k, dx):
    """側方流の安定条件による時間刻みの上限 (s)。Δt ≤ Sy Δx² / (2 K sd Σ l/Δr)"""
    return SY * dx ** 2 / (2.0 * k * max(depth("Wd"), depth("Ed")) * SUM_L_DR)


def write_param(name, k):
    """param_<組>.txt(注釈付きの雛形)の行を差し替えて、runs/<組>/<計算>/param.txt を書く"""
    tag, calc = name
    dx = STRIP["dx"] if tag == "strip" else OPENING["dx"]
    dt = max(d for d in DTS if d <= dt_limit(k, dx))
    rel = "/".join(("runs",) + name)
    rep = {"dt": f"{dt:g}", "dir_result": f"'{rel}/result'", "gw_ksh_mmh": f"{k * 3.6e6:g}"}
    if tag == "opening":
        rep["fn_gwwall_leak"] = f"'opening_leak_{calc}.txt'"
    out, done = [f"! このファイルは make_init.py が param_{tag}.txt から生成する"], {}
    for line in open(os.path.join(HERE, f"param_{tag}.txt"), encoding="utf-8").read().splitlines():
        line = line.split("!", 1)[0].rstrip()                       # 注釈は雛形だけに置く
        m = re.match(r"\s*([a-z_0-9]+)\s*=\s*(.*)", line)
        if m and m.group(1) in rep:
            done[m.group(1)] = m.group(2)
            line = f"  {m.group(1)} = {rep[m.group(1)]}"
        if line:
            out.append(line)
    if set(rep) - set(done):
        sys.exit(f"make_init.py: param_{tag}.txt has no line for {sorted(set(rep) - set(done))}")
    if calc == TEMPLATE[tag]:                                       # 雛形の値が、表の値から作った値と同じか
        bad = [q for q in rep if q != "dir_result" and done[q] != rep[q]]
        if bad:
            sys.exit(f"make_init.py: param_{tag}.txt differs from the tables: " + ", ".join(f"{q} = {done[q]} (expected {rep[q]})" for q in bad))
    os.makedirs(os.path.join(HERE, "runs", *name), exist_ok=True)
    with open(os.path.join(HERE, "runs", *name, "param.txt"), "w", encoding="utf-8") as g:
        g.write("\n".join(out) + "\n")
    print(f"{rel}: K = {k:.1e} m/s, dt = {dt:g} s (limit {dt_limit(k, dx):.1f} s)")


def main():
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    for w in ("Wd", "Ed"):
        write_series(w)
    wells, leak = [], []
    for n, (w, kw) in enumerate(STRIPS):
        wells += ([None] if n else []) + [w]
        leak += ([0.0] if n else []) + [kw / T_WALL]
    write_maps("strip", wells, STRIP["nin"])
    write_leak("strip_leak.txt", leak, STRIP["nin"])
    n = 2 * OPENING["half"] + 1
    write_maps("opening", ["Ed"] * n, OPENING["nin"])
    for tag, calc in RUNS:                                          # 孔のある列の漏水係数は、計算ごとに違う
        if tag == "opening":
            c, lam, loss = opening_wall(calc)
            leak = [lam if i == OPENING["half"] else K_DESIGN / T_WALL for i in range(n)]
            write_leak(f"opening_leak_{calc}.txt", leak, OPENING["nin"])
            print(f"opening/{calc}: conductance of the opening {c:.4f} m2/s, leakance {lam:.3e} 1/s ({lam * DAY:.2f} 1/day), "
                  f"{100 * loss:.0f} % of the level difference is lost in the aquifer")
    print("mean levels (m): " + ", ".join(f"{w} {mean(w):.3f}" for w in OBS) +
          f"; saturated thickness Wd {mean('Wd') - BASE:.2f} m, Ed {mean('Ed') - BASE:.2f} m")
    for name, k in RUNS.items():
        write_param(name, k)


if __name__ == "__main__":
    main()
