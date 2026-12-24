#!/usr/bin/env python3
"""culvert_flume: 計算と実験の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg     計算の水路(縦断・平面)と、実験の 5 つの流入口の形
  rating.svg    鉛直の壁: 流量と上流の水位の関係と、同じ水位での流量の差
  shapes.svg    流入口の形ごとの、流量と上流の水位の関係
  usgs.svg      深い水没と長い管(USGS の係数)、下流の水位を上げたときの上流の水位
  sens.svg      格子・地形による違いと、時間刻みが大きいときの 1 ステップの転送量の上限

量の定義(数表と README):
  Q*         無次元の流量 Q/(BD√(gD))。B = 0.508 m、D = 0.3048 m、g = 9.8 m/s2
  HW         上流の水位(管の底から測った比エネルギー)y + Q²/(2g(Wy)²)。y = 流入口の 5 ft と 9 ft 上流の 6 点の平均の水深、
             W = 水路の幅 1.524 m。報告書の E と同じ作り方で、計算も同じ式で求める
  流量の差   同じ HW での、計算の流量 ÷ 計測の流量 − 1。計算の値は、段ごとの(HW、Q)の間を内挿する(両対数で直線)
  水位の差   同じ流量での、計算の HW − 計測の HW(D で割る)
段の値は、段の終わりの 30 秒の平均。終わった計算の結果だけを扱う(result_<ケース>/done がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Polygon, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402

DATA = os.path.join(HERE, "data_texas")


def find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって読み込む。見つからなければ(スクリプトをリポジトリの外に
    写したとき)None"""
    d = HERE
    while True:
        cand = os.path.join(d, "test", "Scripts")
        if os.path.isfile(os.path.join(cand, "figsave.py")):
            sys.path.insert(0, cand)
            import figsave
            return figsave
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


FIGSAVE = find_figsave()
EN = len(sys.argv) > 1 and sys.argv[1] == "en"
FIGS = os.path.join(HERE, "en", "figs") if EN else os.path.join(HERE, "figs")
plt.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 8.5


def L(ja, en):
    return en if EN else ja


# ---------------------------------------------------------------- 定数
FT, G = mi.FT, mi.G
B, D, W = mi.B * FT, mi.D * FT, mi.W * FT                 # 幅・高さ・水路の幅 (m)
AREA = B * D
RH = AREA / (2.0 * (B + D))                               # 満管の径深 (m)
QN = AREA * math.sqrt(G * D)                              # 流量の基準 BD√(gD) (m3/s)
N_PIPE = 0.0125                                           # 管の粗度係数(param.txt)
LAST = 30.0                                               # 段の終わりの平均の時間 (s)

# 流入口の形: キー → (名前, 比べる計算, 報告書の表 4.3 の係数 Cb・Cc・Cd)
SHAPES = {"box": (("鉛直の壁(翼壁なし)", "vertical headwall (no wingwalls)"), "free", (1.000, 0.667, 0.667)),
          "vertical": (("鉛直の壁(平行な翼壁)", "vertical headwall (parallel wingwalls)"), "free", (0.914, 0.624, 0.571)),
          "mitred3": (("3:1 の斜めの壁", "3:1 mitred headwall"), "free_l3", (0.898, 0.569, 0.511)),
          "mitred6": (("6:1 の斜めの壁", "6:1 mitred headwall"), "free_l3", (0.876, 0.703, 0.615)),
          "flared6": (("6:1 の斜めの壁(翼壁 15 度)", "6:1 mitred headwall (15° flare)"), "free_l3", (0.897, 0.755, 0.677)),
          "skew30": (("3:1 の斜めの壁(斜交 30 度)", "3:1 mitred headwall (30° skew)"), "free_l3", (0.802, 0.614, 0.492))}
BINS = [(0.0, 1.0), (1.0, 1.25), (1.25, 1.5), (1.5, 2.1)]              # HW/D の範囲
# USGS の手引き(TWRI 3-A3。Bodhaine 1968)の流量係数。型 5(流入口支配)は HW/D ごとの値
USGS_HD = (1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0)
USGS5 = {"wall": (0.44, 0.46, 0.47, 0.48, 0.49, 0.50, 0.51, 0.54, 0.55, 0.57, 0.58, 0.59),      # 表 6(鉛直の壁、角が立つ)
         "wing": (0.41, 0.42, 0.43, 0.44, 0.45, 0.46, 0.46, 0.49, 0.50, 0.52, 0.53, 0.54)}      # 表 7(翼壁の角度 90°)
USGS1 = 0.95                      # 型 1〜3(鉛直の壁の箱形)
USGS46 = {"wall": 0.84, "wing": 0.75}                                   # 型 4・6(表 5 と 43 ページ)
H3 = 0.65                         # 型 6 の出口の圧力水頭 / D(35 ページの平均値)
C_CASE = ("#257de0", "#f47230", "#00a47c", "#8a5bd6")                    # 計算(順に使う)
C_MEAS, C_NOTE, C_GRID, C_EDGE, C_REF = "#191919", "#555555", "#dddddd", "#4d4d4d", "#8c8c8c"
C_WATER, C_GROUND = "#b6d5f8", "#c9c1b3"


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 計測
def read_csv(name):
    """CSV(# の行を飛ばし、1 行目が列名)を、行ごとの辞書の並びで返す"""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    keys = lines[0].split(",")
    return [dict(zip(keys, ln.split(","))) for ln in lines[1:]]


TABLE = read_csv("tables_a1_a5.csv")
FIG413 = read_csv("fig413_2002.csv")


def is_outlier(r):
    """比べから外す 1 点(6:1・15° 開き。流量 0.474 ft3/s で水深 0.472 ft。README の「実験とデータ」)"""
    return r["config"] == "flared6" and r["date"] == "2004-08-03" and float(r["Q_cfs"]) < 1.0


def measured(shape, months=None, outlier=False):
    """形ごとの計測の (Q*, HW/D)。months = 測った月(例 ("2003-07",))、outlier = True なら外した点だけ"""
    if shape == "box":
        return np.array([[float(r["Qstar"]), float(r["E_D"])] for r in FIG413])
    rows = [r for r in TABLE if r["config"] == shape and (months is None or r["date"][:7] in months)
            and is_outlier(r) == outlier]
    return np.array([[float(r["Q_cfs"]) * mi.CFS / QN, float(r["E_D"])] for r in rows]).reshape(-1, 2)


MAIN, MAY, JUNE = ("2003-07", "2003-08"), ("2003-05",), ("2003-06",)     # 鉛直の壁の計測の組


def used(shape):
    """比べに使う計測(鉛直の壁は 7・8 月の点)"""
    return measured(shape, MAIN if shape == "vertical" else None)


def q_limit(x):
    """損失も縮流もないときの Q* の上限(開口で限界流。水深が D を超えたら満管)"""
    x = np.asarray(x, float)
    return np.where(x < 1.5, (np.minimum(x, 1.5) / 1.5) ** 1.5, np.sqrt(2.0 * np.maximum(x - 1.0, 0.0)))


def q_report(x, coef):
    """報告書の式の Q*(流入口が水没しないとき Cb(2x/3)^1.5、水没すると Cd√(2(x − Cc)))"""
    cb, cc, cd = coef
    x = np.asarray(x, float)
    return np.where(x < 1.5 * cc, cb * (2.0 * x / 3.0) ** 1.5, cd * np.sqrt(2.0 * np.maximum(x - cc, 0.0)))


# ---------------------------------------------------------------- 流量則(ENCflow の式の写しと、USGS の手引きの式)
def law(h1, h2=0.0, cw=0.35, ce=0.5, length=mi.L_SHORT * FT):
    """カルバートの流量則 (m3/s)。h1・h2 = 上流・下流の代表セルの水位 (m。敷高 0)。ユーザーガイドの水理則の解説 §2"""
    r2g = math.sqrt(2.0 * G)
    if h2 < 2.0 / 3.0 * h1:
        qw = cw * B * r2g * h1 ** 1.5
    else:
        qw = cw * 0.91 / 0.35 * B * r2g * h2 * math.sqrt(max(h1 - h2, 0.0))
    if h1 < D:
        return qw
    dc = min(D, (qw * qw / (G * B * B)) ** (1.0 / 3.0))
    f = 2.0 * G * N_PIPE ** 2 * length / RH ** (4.0 / 3.0)
    return min(qw, AREA * math.sqrt(2.0 * G / (1.0 + ce + f) * max(h1 - max(h2, 0.5 * (dc + D)), 0.0)))


def usgs(kind, x, inlet="wall", length=mi.L_SHORT * FT):
    """USGS の手引きの式の Q*。x = 上流の水位 / D。kind 1 = 型 1(開口で限界水深)、5 = 型 5(流入口支配)、6 = 型 6(満管、出口は大気中)"""
    x = np.asarray(x, float)
    if kind == 1:                # dc = 2C²(x − dc)、Q* = dc^1.5
        return (2.0 * USGS1 ** 2 / (1.0 + 2.0 * USGS1 ** 2) * x) ** 1.5
    if kind == 5:                # Q = C A √(2g h1)
        return np.interp(x, USGS_HD, USGS5[inlet]) * np.sqrt(2.0 * x)
    f = 2.0 * G * N_PIPE ** 2 * length / RH ** (4.0 / 3.0)           # Q = C A √(2g(h1 − h3 − hf))
    return np.sqrt(2.0 * np.maximum(x - H3, 0.0) / (1.0 / USGS46[inlet] ** 2 + f))


def usgs_free(x, inlet="wall"):
    """出口が水没しない短い管の、USGS の手引きの Q*。HW/D 1.2 以下は型 1、1.5 以上は型 5、間は手引き(47 ページ)の勧める直線"""
    x = np.asarray(x, float)
    a, b = float(usgs(1, 1.2)), float(usgs(5, 1.5, inlet))
    return np.where(x <= 1.2, usgs(1, x), np.where(x >= 1.5, usgs(5, x, inlet), a + (b - a) * (x - 1.2) / 0.3))


def usgs_tail(q, t):
    """流量 Q* = q で下流の水位が t(÷D)のときの、USGS の式の上流の水位 / D(翼壁のない鉛直の壁)"""
    if t >= 1.0:                                                     # 型 4: 両端が水没
        c4 = 1.0 / USGS46["wall"] ** 2 + 2.0 * G * N_PIPE ** 2 * mi.L_SHORT * FT / RH ** (4.0 / 3.0)
        return t + 0.5 * c4 * q * q
    x = np.linspace(0.3, 6.0, 5701)
    free = np.interp(q, usgs_free(x), x)
    dc = q ** (2.0 / 3.0)                                            # 限界水深 / D。下流の水位がこれより高いと型 3
    return max(free, t + 0.5 * (q / (USGS1 * t)) ** 2) if free < 1.5 and t > dc else free


# ---------------------------------------------------------------- 計算の結果
def rows_of(path):
    with open(path) as f:
        return np.array([[float(v) for v in ln.split(",")] for ln in f if ln.strip()[:1] in tuple("0123456789-")])


class Run:
    """段ごとの定常の値。q = 流量 (m3/s)、y = 上流の水深、hw = 上流の比エネルギー、up・down = 上流・下流の代表セルの水位(m)"""

    def __init__(self, name):
        d, g, step = os.path.join(HERE, "result_" + name), mi.grid(name), mi.step_length(name)
        led = rows_of(os.path.join(d, "structures", "culvert0001.csv"))
        t = led[:, 1] * 60.0
        w = g.tubes()
        h = {c: rows_of(os.path.join(d, "probes", f"probe{n:04d}.csv"))[:, 3] for n, c in enumerate(g.probes(), 1)}
        y = sum(w[c] * h[c] for c in w)
        self.name, self.q_in = name, np.array(mi.levels(name))
        self.dt = mi.DT.get(name, mi.DT_BASE)
        self.par = dict(ce=mi.CE.get(name, 0.5), length=mi.LENGTH.get(name, mi.L_SHORT * FT))
        self.ah = 0.5 * len(g.open) * (g.d * FT) ** 2                  # A1·A2/(A1 + A2)。両側のセルの面積は同じ
        ends = [(k + 1) * step for k in range(len(self.q_in))]
        sel = [(t > e - LAST) & (t < e - 0.5) for e in ends]
        self.q, self.up, self.down = (np.array([led[s, c].mean() for s in sel]) for c in (2, 5, 6))
        self.y = np.array([y[s].mean() for s in sel])
        self.line = {c[0]: np.array([v[s].mean() for s in sel]) for c, v in h.items() if c[1] == g.open[0]}     # 中心線の水深(列ごと)
        self.hw = self.y + (self.q / (W * self.y)) ** 2 / (2.0 * G)
        # 段の終わりの記録の目標流量を、流量則と 1 ステップの上限から作り直した値と比べる
        last = [led[np.nonzero(s)[0][-1]] for s in sel]
        self.law = np.array([law(r[5], max(r[6], 0.0), **self.par) for r in last])
        self.cap = np.array([0.5 * self.ah * abs(r[5] - r[6]) / self.dt for r in last])
        self.err = np.max(np.abs(np.array([r[4] for r in last]) / np.minimum(self.law, self.cap) - 1.0))

    @property
    def x(self):
        return self.hw / D

    @property
    def qs(self):
        return self.q / QN

    def q_at(self, x):
        if np.max(x) > self.x[-1] or np.min(x) < self.x[0]:
            sys.exit(f"plot_results.py: case {self.name} does not cover the measured range")
        return np.exp(np.interp(np.log(x), np.log(self.x), np.log(self.qs)))

    def x_at(self, qs):
        return np.exp(np.interp(np.log(qs), np.log(self.qs), np.log(self.x)))


_RUN = {}


def run(name):
    if name not in _RUN:
        done = os.path.isfile(os.path.join(HERE, "result_" + name, "done"))
        _RUN[name] = Run(name) if done else None
    return _RUN[name]


def compare(points, r):
    """計測の点ごとの、同じ水位での流量の差(比 − 1)と、同じ流量での水位の差(÷D)"""
    return r.q_at(points[:, 1]) / points[:, 0] - 1.0, r.x_at(points[:, 0]) - points[:, 1]


# ---------------------------------------------------------------- 数表(標準出力。英語)
def cell(points, r, a, b):
    k = (points[:, 1] >= a) & (points[:, 1] < b)
    if not k.any():
        return f"{'-':>20s}"
    dq, dx = compare(points[k], r)
    return f"{k.sum():3d} {100 * dq.mean():+6.1f} % {dx.mean():+6.3f}"


def table_checks():
    print("1. Steady steps: ledger discharge / inflow - 1 (largest, Q >= 0.03 m3/s), target discharge / min(law, cap) - 1 (largest), "
          "steps where the cap on the transfer per time step is smaller than the law")
    for name in mi.CASES + mi.SENS:
        r = run(name)
        if r:
            n, k = int(np.sum(r.cap < r.law)), r.q_in > 0.025
            print(f"  {name:10s} dt = {r.dt:5.3f} s  {100 * np.max(np.abs(r.q / r.q_in - 1)[k]):5.2f} %  {r.err:8.1e}  "
                  f"{n:2d} of {len(r.q)}" + (f" (from Q = {r.q_in[np.argmax(r.cap < r.law)]:.2f} m3/s)" if n else "")
                  + f"; smallest cap/law = {np.min(r.cap / r.law):.2f}")


def table_shapes():
    print("\n2. Calculated against measured, by inlet shape. Each cell: number of points, mean difference of discharge at the "
          "same headwater, mean difference of headwater / D at the same discharge")
    print(f"  {'':24s} {'HW/D':>9s}" + "".join(f"{f'HW/D {a:g}-{b:g}':>22s}" for a, b in BINS) + "   rms dHW/D   scatter around the report's curve")
    rows = [(s, s, None) for s in SHAPES if s != "vertical"]
    rows[1:1] = [("vertical (Jul-Aug 2003)", "vertical", MAIN), ("vertical (Jun 2003)", "vertical", JUNE),
                 ("vertical (May 2003)", "vertical", MAY)]
    for label, s, months in rows:
        r = run(SHAPES[s][1])
        if r:
            p = measured(s, months)
            e = p[:, 0] / q_report(p[:, 1], SHAPES[s][2]) - 1.0
            print(f"  {label:24s} {p[:, 1].min():.2f}-{p[:, 1].max():.2f}" + "".join("  " + cell(p, r, a, b) for a, b in BINS)
                  + f"   {np.sqrt(np.mean(compare(p, r)[1] ** 2)):.3f}       {100 * np.sqrt(np.mean(e ** 2)):.1f} %")
    p = measured("flared6", outlier=True)
    print(f"  left out: flared6 2004-08-03, Q* = {p[0, 0]:.4f} at HW/D = {p[0, 1]:.4f} "
          f"(the report's curve gives {q_report(p[0, 1], SHAPES['flared6'][2]):.4f})")
    fin = {(r["date"], r["Q_cfs"], r["condition"].split()[1]): float(r["E_D"]) for r in TABLE if "fin" in r["condition"]}
    d = np.array([v - fin[k[0], k[1], "without"] for k, v in fin.items() if k[2] == "with"])
    print(f"  mitred3, HW/D with the anti-vortex fin - without it, {len(d)} pairs: {d.min():+.3f} to {d.max():+.3f}, mean {d.mean():+.3f}")
    for label, months in (("May", MAY), ("June", JUNE), ("July-August", MAIN)):
        p = measured("vertical", months)
        ratio = p[:, 0] / q_limit(p[:, 1])
        print(f"  vertical, {label}: {len(p)} points, Q* / (limit without loss or contraction) = {ratio.min():.2f}-{ratio.max():.2f}, "
              f"{int(np.sum(ratio > 1))} points above the limit")


def table_sens():
    print("\n3. Vertical headwall (Jul-Aug 2003): the same comparison for the other cases")
    print(f"  {'':10s}" + "".join(f"{f'HW/D {a:g}-{b:g}':>22s}" for a, b in BINS) + "   rms dHW/D   HW - level of the reference cell (/D)")
    p = measured("vertical", MAIN)
    for name in ("free", "free_ce07", "free_g1", "free_g9", "free_bank", "free_dt"):
        r = run(name)
        if r:
            k = r.q_in <= 0.27
            drop = (r.hw - r.up)[k] / D
            print(f"  {name:10s}" + "".join("  " + cell(p, r, a, b) for a, b in BINS)
                  + f"   {np.sqrt(np.mean(compare(p, r)[1] ** 2)):.3f}       {drop.min():.3f}-{drop.max():.3f}")


    a, b = run("free"), run("free_dt")
    if a and b:
        k = b.q_in > 0.025
        print(f"  free_dt against free: headwater at the same discharge up to {np.max(b.x[k] - a.x_at(b.qs[k])):+.2f} D, "
              f"discharge at the same headwater down to {100 * np.min(b.qs[k] / a.q_at(b.x[k]) - 1):+.1f} %")


def equivalent_ce(x, q, cw=0.35, length=mi.L_SHORT * FT):
    """上流の水位 x(÷D)で、満管の式の流量が Q* = q になる流入損失係数"""
    dc = min(1.0, (cw * math.sqrt(2.0) * x ** 1.5) ** (2.0 / 3.0))
    f = 2.0 * G * N_PIPE ** 2 * length / RH ** (4.0 / 3.0)
    return 2.0 * (x - 0.5 * (dc + 1.0)) / q ** 2 - 1.0 - f


def table_equivalent():
    print("\n4. Coefficients that give the discharge of the report's curves (headwater used as the upstream level of the law)")
    print(f"  {'':10s} culv_cw   culv_ce at HW/D = 1.25   1.5   1.75")
    for s, (_, _, coef) in SHAPES.items():
        length = mi.L_SHORT * FT if s in ("box", "vertical") else 3.0 * FT
        top = measured(s)[:, 1].max()
        v = [f"{equivalent_ce(x, float(q_report(x, coef)), length=length):6.2f}" if x <= top + 0.02 else "     -" for x in (1.25, 1.5, 1.75)]
        print(f"  {s:10s} {coef[0] * (2 / 3) ** 1.5 / math.sqrt(2):.3f}   {'':17s}" + " ".join(v))


def table_usgs():
    print("\n5. Calculated discharge / discharge with the USGS coefficients - 1 (at the same headwater depth y)")
    xs = (1.5, 2.0, 3.0, 4.0, 5.0)
    print(f"  {'':66s}" + "".join(f"  y/D = {x:g}" for x in xs))
    for name, label, f in (("free", "L/D = 1, no wingwalls (type 5), entrance loss 0.5", lambda x: usgs(5, x)),
                           ("free_ce07", "L/D = 1, wingwalls parallel to the flow (type 5), entrance loss 0.7", lambda x: usgs(5, x, "wing")),
                           ("free_long", "L/D = 30, no wingwalls (type 6, C = 0.84), entrance loss 0.5", lambda x: usgs(6, x, "wall", 30 * D))):
        r = run(name)
        if r:
            print(f"  {label:66s}" + "".join(f"{100 * (np.interp(x, r.y / D, r.qs) / float(f(x)) - 1):+7.1f} %" for x in xs))
    for name in ("free", "free_g1"):
        r = run(name)
        if r:
            k = (r.x > 0.3) & (r.x < 1.2)
            v = r.qs[k] / usgs(1, r.x[k]) - 1.0
            print(f"  {name}: type 1 (C = 0.95), HW/D 0.3-1.2: {100 * v.min():+.1f} to {100 * v.max():+.1f} %")
    for s in ("box", "vertical"):                            # 計測どうしの比べ
        p = used(s)
        p = p[p[:, 1] >= 1.5]
        v = p[:, 0] / usgs(5, p[:, 1], "wing" if s == "vertical" else "wall") - 1.0
        print(f"  measured in Texas ({s}), HW/D 1.5-{p[:, 1].max():.1f}: {100 * v.mean():+.1f} % on average ({len(p)} points)")


def table_tail():
    print("\n6. Tailwater raised at a constant discharge: headwater / D, calculated and with the USGS formulas")
    for name in ("tail_q10", "tail_q25"):
        r = run(name)
        if r:
            print(f"  Q = {mi.Q_TAIL[name[5:]]:.2f} m3/s (Q* = {r.qs[-1]:.3f})")
            for t, x in zip(r.down / D, r.x):
                u = usgs_tail(float(r.qs[-1]), float(t))
                print(f"    tailwater/D {t:.3f}  HW/D {x:.3f}  USGS {u:.3f}  difference {x - u:+.3f}")


# ---------------------------------------------------------------- 図
def style(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def rating_axes(ax, xmax, ymax):
    """水位流量の図の軸(横 = 流量、縦 = 上流の水位)"""
    style(ax)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axhline(1.0, color=C_REF, lw=0.7, ls=(0, (1, 2)))           # 流入口の上端の高さ
    ax.set_xlabel(L("流量 Q* = Q/(BD√(gD))", "discharge Q* = Q/(BD√(gD))"))


def label(ax, xy, text, xytext, **kw):
    """引き出し線の付いた文字"""
    ax.annotate(text, xy, xytext, color=C_NOTE, fontsize=7.6,
                arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.6, shrinkA=1, shrinkB=1), **kw)


def draw_shape(sec, plan, kind):
    """流入口の形の略図。sec = 中心線の縦断、plan = 平面(どちらも長さは ft。流入口の面が x = 0、流れは左から右)"""
    b, wing, slope = 0.5 * mi.B, {"box": 0.0, "vertical": 3.0, "mitred3": 3.0, "skew30": 3.0}.get(kind, 6.0), dict(fc=C_GROUND, ec=C_EDGE, lw=0.7)
    end = 3.4
    # 縦断: 底、翼壁(向こう側に見える面)、開口の上の壁、管
    sec.fill_between([-7, end], -0.35, 0.0, color=C_GROUND, lw=0)
    sec.plot([-7, end], [0, 0], color=C_EDGE, lw=0.8)
    if wing:
        sec.add_patch(Polygon([(-wing, 0), (0, 1), (0, 0)], closed=True, fc="#ece7dd", ec=C_EDGE, lw=0.6))
    if kind in ("box", "vertical"):
        head = [(0, 1), (0, 2.5), (0.25, 2.5), (0.25, 1.12), (end, 1.12), (end, 1)]
    elif kind in ("mitred3", "skew30"):
        head = [(0, 1), (end, 1 + end / 3.0), (end, 1)]
    else:                                              # 6:1 の 2 つは、開口の上が低い縁石
        head = [(0, 1), (0, 1.3), (0.35, 1.3), (0.35, 1.12), (end, 1.12), (end, 1)]
    sec.add_patch(Polygon(head, closed=True, **slope))
    sec.set_xlim(-6.8, end)
    sec.set_ylim(-0.35, 2.6)
    # 平面: 側壁、両脇の盛土の斜面、管
    turn = math.radians(30.0) if kind == "skew30" else 0.0

    def rot(pts):
        return [(x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)) for x, y in pts]
    out = b + 6.0 * math.tan(math.radians(15.0)) if kind == "flared6" else b
    clip = Rectangle((-7, -2.5), 7 + end, 5, transform=plan.transData)
    for sg in (1, -1):
        for pts, fc in (([(-wing, sg * out), (0, sg * b), (0, sg * 6), (-wing, sg * 6)], "#ece7dd"),
                        ([(0, sg * b), (9, sg * b), (9, sg * 6), (0, sg * 6)], C_GROUND)):
            if fc != C_GROUND and not wing:
                continue
            patch = Polygon(rot(pts), closed=True, fc=fc, ec=C_EDGE, lw=0.6)
            plan.add_patch(patch)
            patch.set_clip_path(clip)
    for y in (-2.5, 2.5):
        plan.plot([-7, end], [y, y], color=C_EDGE, lw=1.4)
    plan.annotate("", (-0.4, 0), (-2.6, 0), arrowprops=dict(arrowstyle="-|>", color=C_CASE[0], lw=1.1, mutation_scale=8))
    plan.set_xlim(-6.8, end)
    plan.set_ylim(-2.75, 2.75)
    for ax in (sec, plan):
        ax.set_aspect("equal")
        ax.axis("off")


def fig_setup():
    g, r = mi.grid("free"), run("free")
    dx = g.d * FT
    x0, x1, x2 = -mi.UP * FT, g.nwall * dx, (g.nwall + g.ndown) * dx            # 上流端、盛土の下流の面、下流端
    fig = plt.figure(figsize=(10.0, 7.2))
    gs = GridSpec(3, 1, figure=fig, height_ratios=(1.85, 1.50, 1.62), hspace=0.42)
    low = gs[2].subgridspec(2, 6, height_ratios=(0.55, 1.0), hspace=0.02, wspace=0.10)
    # (a) 縦断
    ax = fig.add_subplot(gs[0])
    k = int(np.argmin(np.abs(r.q_in - 0.20)))
    ax.fill_between([x0, x2], -0.07, 0, color=C_GROUND, lw=0)
    for lo, hi in ((1, g.nup), (g.nup + g.nwall + 1, g.nx)):                     # 中心線のセルの計算の水深(セルごとの段)
        for i in range(lo, hi + 1):
            ax.add_patch(Rectangle((x0 + (i - 1) * dx, 0), dx, r.line[i][k], fc=C_WATER, ec=C_WATER, lw=0.4))
    ax.add_patch(Rectangle((0, D), x1, 0.75 - D, fc=C_GROUND, ec=C_EDGE, lw=0.8))
    ax.add_patch(Rectangle((0, 0), x1, D, fc="white", ec=C_EDGE, lw=0.8, ls=(0, (4, 2))))
    ax.annotate("", (x1 + 0.28, 0.12), (-0.28, 0.12), arrowprops=dict(arrowstyle="-|>", color=C_CASE[0], lw=1.6, mutation_scale=12))
    for v, t in ((5.0, L("5 ft 上流", "5 ft upstream")), (9.0, L("9 ft 上流", "9 ft upstream"))):
        ax.plot([-v * FT] * 2, [0.05, 0.60], color=C_MEAS, lw=1.6)
        ax.text(-v * FT, 0.62, t, ha="center", va="bottom", fontsize=7.6, color=C_NOTE)
    label(ax, (x0 + 0.06, 0.20), L("上流端: 流量を階段状に上げる", "upstream end: discharge raised in steps"), (x0 + 0.35, 0.53), va="center")
    label(ax, (0.5 * x1, 0.66), L("盛土(高い地盤のセル)", "embankment (raised cells)"), (x1 + 0.45, 0.66), va="center")
    label(ax, (0.62 * x1, 0.17), L("カルバート: 流量則が、流入口の前の\nセルから流出口の先のセルへ水を移す",
                                  "culvert: the discharge law moves water\nfrom the inlet cell to the outlet cell"),
          (x1 + 0.45, 0.47), va="center")
    label(ax, (x2 - 0.03, 0.06), L("下流端: 水のない排水口", "downstream end: empty drain"), (x2 - (1.98 if EN else 1.45), 0.29), va="center")
    ax.set_xlim(x0 - 0.05, x2 + 0.05)
    ax.set_ylim(-0.07, 0.76)
    ax.set_ylabel(L("底からの高さ (m)", "height above the bed (m)"))
    ax.set_title(L("(a) 計算の水路の縦断(水面は流量 0.20 m³/s の計算。黒い線は水深を測るピトー管の位置)",
                   "(a) Section of the calculated flume (water surface: calculated at 0.20 m³/s; black lines: Pitot tubes that read the depth)"),
                 loc="left", fontsize=8.8)
    # (b) 平面
    ax = fig.add_subplot(gs[1])
    for i in range(g.nx):
        for j in range(g.ny):
            c = C_GROUND if g.nup <= i < g.nup + g.nwall else "white"
            c = C_WATER if i in (0, g.nx - 1) else c
            if j + 1 in g.open and i in (g.nup - 1, g.nup + g.nwall):
                c = C_CASE[0]
            ax.add_patch(Rectangle((x0 + i * dx, j * dx), dx, dx, fc=c, ec="#b0b0b0", lw=0.6))
    ax.annotate("", (x1 - 0.02, 0.5 * W), (0.02, 0.5 * W), arrowprops=dict(arrowstyle="-|>", color=C_CASE[0], lw=1.8, mutation_scale=12))
    for v in mi.TUBE_X:
        ax.plot([-v * FT] * 3, [0.5 * W + y * FT for y in mi.TUBE_Y], ls="", marker="o", ms=4.5, color=C_MEAS)
    ax.set_xlim(x0 - 0.05, x2 + 0.05)
    ax.set_ylim(-0.03, W + 0.03)
    ax.set_yticks([0, 0.508, 1.016, 1.524], ["0", "0.51", "1.02", "1.52"])
    ax.set_ylabel(L("幅方向 (m)", "across the flume (m)"))
    ax.set_xlabel(L("流入口からの距離 (m)", "distance from the inlet (m)"))
    ax.set_title(L("(b) 平面と基本の格子(青 = カルバートの前後のセル、水色 = 流量を入れる列と排水口の列、黒丸 = ピトー管)",
                   "(b) Plan and the base grid (blue: cells joined by the culvert; light blue: inflow and drain columns; black: Pitot tubes)"),
                 loc="left", fontsize=8.8)
    # (c) 流入口の形
    for n, (kind, (name, _, _)) in enumerate(SHAPES.items()):
        sec, plan = fig.add_subplot(low[0, n], anchor="S"), fig.add_subplot(low[1, n], anchor="N")
        draw_shape(sec, plan, kind)
        plan.text(0.5, 0.0, L(*name).replace(" (", "\n(").replace("壁(", "壁\n(").replace("mitred headwall", "mitred headwall" + "\n" * (n in (2, 3)), 1).rstrip(),
                  transform=plan.transAxes, ha="center", va="top", fontsize=7.8, color=C_NOTE)
        if n == 0:
            sec.set_title(L("(c) 実験の流入口の形(上段 = 縦断、下段 = 平面。流れは左から右)",
                            "(c) The inlets in the experiments (upper: section, lower: plan; flow from left to right)"), loc="left", fontsize=8.8)
    savefig(fig, "setup.svg")


def scatter(ax, p, **kw):
    ax.plot(p[:, 0], p[:, 1], ls="", **kw)


def fig_rating():
    free, ce07 = run("free"), run("free_ce07")
    main_, june, may = (measured("vertical", m) for m in (MAIN, JUNE, MAY))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.3), width_ratios=(1.15, 1.0))
    x = np.linspace(0.0, 2.2, 221)
    rating_axes(ax, 1.25, 2.2)
    ax.plot(q_limit(x), x, color=C_REF, lw=1.4, ls=(0, (5, 2)), label=L("理論の上限(損失も縮流もない)", "limit without loss or contraction"))
    ax.plot(free.qs, free.x, color=C_CASE[0], lw=2, label=L("計算(流入損失係数 0.5 = 既定)", "calculated, entrance loss 0.5 (default)"))
    ax.plot(ce07.qs, ce07.x, color=C_CASE[1], lw=2, label=L("計算(同 0.7 = この形の設計値)", "calculated, 0.7 (design value for this inlet)"))
    scatter(ax, main_, marker="o", ms=4.6, mfc=C_MEAS, mec="white", mew=0.5, label=L("計測(2003 年 7・8 月。比べる組)", "measured, Jul-Aug 2003 (used)"))
    scatter(ax, june, marker="D", ms=4.2, mfc="#9a9a9a", mec="white", mew=0.5, label=L("計測(6 月)", "measured, June"))
    scatter(ax, may, marker="o", ms=4.6, mfc="white", mec=C_MEAS, mew=0.9, label=L("計測(5 月)", "measured, May"))
    ax.set_ylabel(L("上流の水位 HW/D", "headwater HW/D"))
    ax.legend(loc="upper left", fontsize=7.6, frameon=False)
    ax.text(1.24, 1.01, L("流入口の上端", "top of the inlet"), ha="right", va="bottom", fontsize=7.2, color=C_NOTE)
    ax.set_title(L("(a) 流量と上流の水位", "(a) Discharge and headwater"), loc="left", fontsize=9)
    style(bx)
    bx.axhspan(-2, 2, color="#ececec", lw=0)
    bx.axhline(0, color=C_EDGE, lw=0.8)
    deep = main_[main_[:, 1] >= 1.0]                      # 流入口が水没しないときは、流入損失係数は効かない
    for r, p, c, m, text in ((free, main_, C_CASE[0], "o", L("流入損失係数 0.5(HW/D < 1 では 0.7 も同じ)", "entrance loss 0.5 (0.7 is the same for HW/D < 1)")),
                             (ce07, deep, C_CASE[1], "s", L("流入損失係数 0.7", "entrance loss 0.7"))):
        bx.plot(p[:, 1], 100 * compare(p, r)[0], ls="", marker=m, ms=4.6, mfc=c, mec="white", mew=0.5, label=text)
    bx.plot([], [], color="#ececec", lw=6, label=L("流量の計測のばらつき(標準偏差 2 %)", "scatter of the measured discharge (SD 2 %)"))
    bx.legend(loc="upper left", fontsize=7.6, frameon=False)
    bx.set_xlim(0.35, 1.95)
    bx.set_ylim(-14, 20)
    bx.set_xlabel(L("上流の水位 HW/D", "headwater HW/D"))
    bx.set_ylabel(L("流量の差 (%)(計算 ÷ 計測 − 1、同じ水位で)", "difference of discharge (%) at the same headwater"))
    bx.set_title(L("(b) 7・8 月の点ごとの流量の差", "(b) Difference at each point of Jul-Aug"), loc="left", fontsize=9)
    fig.tight_layout(w_pad=2.0)
    savefig(fig, "rating.svg")


def fig_shapes():
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 6.0), sharex=True, sharey=True)
    for ax, (s, (name, case, _)) in zip(axes.flat, SHAPES.items()):
        r, p = run(case), used(s)
        rating_axes(ax, 1.25, 2.2)
        ax.plot(r.qs, r.x, color=C_CASE[0], lw=2)
        scatter(ax, p, marker="o", ms=4.2, mfc=C_MEAS, mec="white", mew=0.4)
        out = measured(s, outlier=True) if s != "box" else np.empty((0, 2))
        scatter(ax, out, marker="x", ms=5.5, mec=C_MEAS, mew=1.2)
        if len(out):
            label(ax, out[0], L("比べから外した点", "point left out"), (0.22, 0.27), va="center")
        ax.set_title(L(*name) + L(f"({len(p)} 点)", f", n = {len(p)}"), loc="left", fontsize=8.8)
        ax.set_xlabel(ax.get_xlabel() if ax in axes[1] else "")
        if ax in axes[:, 0]:
            ax.set_ylabel(L("上流の水位 HW/D", "headwater HW/D"))
        for a, b in BINS:                                  # 水位の範囲ごとの、流量の差の平均
            k = (p[:, 1] >= a) & (p[:, 1] < b)
            if k.any():
                y = min(0.5 * (max(a, 0.62) + b), 1.8)
                ax.text(1.23, y - 0.20 * (a == 0), f"{100 * compare(p[k], r)[0].mean():+.0f} %".replace("-0 %", "0 %").replace("+0 %", "0 %").replace("-", "−"), ha="right", va="center", fontsize=8, color=C_NOTE)
    axes[0, 0].plot([], [], color=C_CASE[0], lw=2, label=L("計算(既定の係数)", "calculated (default coefficients)"))
    axes[0, 0].plot([], [], ls="", marker="o", ms=4.2, mfc=C_MEAS, mec="white", label=L("計測", "measured"))
    axes[0, 0].legend(loc="upper left", fontsize=7.8, frameon=False)
    fig.tight_layout()
    savefig(fig, "shapes.svg")


def fig_usgs():
    free, ce07, lg = run("free"), run("free_ce07"), run("free_long")
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.5), width_ratios=(1.15, 1.0))
    x = np.linspace(0.35, 5.0, 466)
    rating_axes(ax, 2.6, 5.2)
    ax.plot(usgs_free(x), x, color=C_MEAS, lw=1.5, label=L("USGS: 短い管(流入口支配)、翼壁なし", "USGS: short barrel (inlet control), no wingwalls"))
    k = x >= 1.5
    ax.plot(usgs(5, x[k], "wing"), x[k], color=C_MEAS, lw=1.5, ls=(0, (4, 2)), label=L("  同、流れに平行な翼壁", "  same, wingwalls parallel to the flow"))
    ax.plot(usgs(6, x[k], "wall", 30 * D), x[k], color=C_REF, lw=1.5, ls=(0, (1, 1.2)), label=L("USGS: 長い管(満管、L/D = 30)", "USGS: long barrel (full, L/D = 30)"))
    ax.plot(free.qs, free.x, color=C_CASE[0], lw=2, label=L("計算: 短い管、流入損失係数 0.5", "calculated: short barrel, entrance loss 0.5"))
    ax.plot(ce07.qs, ce07.x, color=C_CASE[1], lw=2, label=L("計算: 短い管、同 0.7", "calculated: short barrel, entrance loss 0.7"))
    ax.plot(lg.qs, lg.x, color=C_CASE[2], lw=2, label=L("計算: 長い管、同 0.5", "calculated: long barrel, entrance loss 0.5"))
    scatter(ax, used("box"), marker="D", ms=3.6, mfc="white", mec=C_MEAS, mew=0.8, label=L("テキサス大学の計測、翼壁なし", "Texas data, no wingwalls"))
    scatter(ax, used("vertical"), marker="o", ms=3.6, mfc=C_MEAS, mec="white", mew=0.4, label=L("  同、流れに平行な翼壁", "  same, wingwalls parallel to the flow"))
    ax.set_ylabel(L("上流の水位 HW/D", "headwater HW/D"))
    ax.legend(loc="upper left", fontsize=7.0, frameon=False, labelspacing=0.35)
    ax.set_title(L("(a) 出口が水没しないとき", "(a) Outlet not submerged"), loc="left", fontsize=9)
    style(bx)
    t = np.linspace(0.3, 2.0, 341)
    for name in ("tail_q25", "tail_q10"):
        r, q = run(name), mi.Q_TAIL[name[5:]]
        first = name == "tail_q25"
        bx.plot(t, [usgs_tail(q / QN, v) for v in t], color=C_MEAS, lw=1.3, label=L("USGS の式", "USGS formulas") if first else None)
        bx.plot(r.down / D, r.x, color=C_CASE[0], lw=1.6, marker="o", ms=5, mec="white", mew=0.6,
                label=L("計算: 短い管、流入損失係数 0.5", "calculated: short barrel, entrance loss 0.5") if first else None)
        bx.text(0.34, 1.90 if first else 0.94, f"Q = {q:.2f} m³/s", color=C_NOTE, fontsize=7.8)
    bx.plot(t, t, color=C_REF, lw=0.9, ls=(0, (1, 2)))
    bx.text(2.03, 1.46, L("上流と下流が\n同じ水位", "same level on\nboth sides"), color=C_NOTE, fontsize=7.4, ha="right", va="center")
    bx.axvline(1.0, color=C_REF, lw=0.7, ls=(0, (1, 2)))
    bx.text(1.01, 0.33, L("管の上端", "top of the barrel"), color=C_NOTE, fontsize=7.4)
    bx.set_xlim(0.3, 2.05)
    bx.set_ylim(0.3, 3.0)
    bx.set_xlabel(L("下流の水位 / D", "tailwater / D"))
    bx.legend(loc="upper left", fontsize=7.6, frameon=False)
    bx.set_title(L("(b) 下流の水位を上げたときの上流の水位", "(b) Headwater when the tailwater is raised"), loc="left", fontsize=9)
    fig.tight_layout(w_pad=2.0)
    savefig(fig, "usgs.svg")


def fig_sens():
    free, slow = run("free"), run("free_dt")
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.2))
    style(ax)
    ax.axhline(0, color=C_CASE[0], lw=2)
    x = np.linspace(0.42, 1.95, 154)
    lines = (("free_g1", C_CASE[2], "-", L("セルの幅 1.52 m(水路の幅 = 1 セル)", "cells 1.52 m wide (flume = 1 cell)")),
             ("free_g9", C_CASE[3], "-", L("セルの幅 0.17 m(開口 = 3 セル)", "cells 0.17 m wide (inlet = 3 cells)")),
             ("free_bank", C_REF, (0, (4, 2)), L("両脇の盛土の斜面を地形に入れる", "embankment slopes beside the inlet in the terrain")))
    for name, c, ls, text in lines:
        r = run(name)
        k = x <= r.x[-1]
        ax.plot(x[k], 100 * (r.q_at(x[k]) / free.q_at(x[k]) - 1), color=c, lw=2, ls=ls, label=text)
    ax.plot([], [], color=C_CASE[0], lw=2, label=L("基本(セルの幅 0.51 m)", "base (cells 0.51 m wide)"))
    ax.set_xlim(0.4, 2.0)
    ax.set_ylim(-6, 10)
    ax.set_xlabel(L("上流の水位 HW/D", "headwater HW/D"))
    ax.set_ylabel(L("基本のケースとの流量の差 (%)(同じ水位で)", "difference of discharge from the base case (%)"))
    ax.legend(loc="upper right", fontsize=7.6, frameon=False)
    ax.set_title(L("(a) 格子と地形による違い", "(a) Grid and terrain"), loc="left", fontsize=9)
    rating_axes(bx, 1.25, 2.6)
    cut = slow.cap < slow.law
    bx.plot(free.qs, free.x, color=C_CASE[0], lw=2, label=L("時間刻み 0.04 s(基本)", "time step 0.04 s (base)"))
    bx.plot(slow.qs, slow.x, color=C_CASE[1], lw=2, label=L("時間刻み 0.1 s", "time step 0.1 s"))
    bx.plot(slow.qs[cut], slow.x[cut], ls="", marker="o", ms=5, mfc=C_CASE[1], mec="white", mew=0.6,
            label=L("  1 ステップの上限が効いた段", "  steps where the per-step cap acts"))
    bx.set_ylabel(L("上流の水位 HW/D", "headwater HW/D"))
    bx.legend(loc="upper left", fontsize=7.6, frameon=False)
    bx.set_title(L("(b) 時間刻みが大きいとき", "(b) Large time step"), loc="left", fontsize=9)
    fig.tight_layout(w_pad=2.0)
    savefig(fig, "sens.svg")


FIGURES = ((fig_setup, ("free",)), (fig_rating, ("free", "free_ce07")), (fig_shapes, ("free", "free_l3")),
           (fig_usgs, ("free", "free_ce07", "free_long", "tail_q10", "tail_q25")), (fig_sens, ("free", "free_g1", "free_g9", "free_bank", "free_dt")))


def main():
    table_checks()
    table_shapes()
    table_sens()
    table_equivalent()
    table_usgs()
    table_tail()
    for draw, need in FIGURES:
        lack = [n for n in need if run(n) is None]
        if lack:
            print(f"plot_results.py: {draw.__name__[4:]} is not drawn (no finished result for {', '.join(lack)}; run make sens)")
        else:
            draw()


if __name__ == "__main__":
    main()
