#!/usr/bin/env python3
"""lava_lab: 計算と実験の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg       実験の配置(斜面に沿う縦断と、障害物の平面)と計測の位置
  advance.svg     前縁の前進と横の広がり(流れに直交する壁の実験。壁に着くまで)
  maps.webp       流れの厚さの分布(3 つの実験。計算の終わり)
  thickness.svg   障害物の手前の厚さ: 障害物のない流れの時間変化と、3 つの実験の値(論文のほかのモデルの値も)
  profile.svg     中心線の厚さの縦断(障害物の手前)

指標の定義(数表と README):
  厚さ       噴火口から 24.5 cm 下流(障害物の 0.5 cm 手前)の中心線の、斜面に垂直な厚さ。まわりの 4 セルから双 1 次で内挿する。
             実験と比べる値は計算の終わり(800 s)のもの
  前縁       厚さ H_FRONT 以上のいちばん先のセルの中の位置を、1 つ手前のセルとの厚さの比から決める(セルより細かく読む)。薄い層の
             前縁の厚さが先端からの距離の 1/3 乗に比例することを使う(outer_edge)
  前進 X     噴火口の中心から、中心線の上の前縁までの距離
  広がり Y   中心線から流れの縁までの横の距離の最大(左右の平均)
  速さ       前縁が X_SPEED の間を進むときの、時刻と X の直線の傾き(実験の前進の、終わりの 60 秒に当たる範囲)
  理論       障害物のない流れの、定常の相似解(Smith 1973)の中心線の厚さ(steady_thickness)
  着く時刻   前縁が 24.5 cm に着く時刻(出力の間は直線で内挿)
  NRMSE      二乗平均平方根の誤差 ÷ 実験の値の平均(論文の式 1)。前進と広がりは、論文の表 2 の値が実験の値の幅(最大 − 最小)で
             割ったものなので、それにそろえる(README の「ほかのモデルとの比較」)
終わった計算の結果だけを扱う(Hl9998 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402

DATA = os.path.join(HERE, "data_dietterich2017")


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


# 色: 計測 = 黒、障害物なし・90°・壁 = 青・橙・緑、論文のほかのモデル = 灰(記号の形で区別)
C_MEAS, C_NOTE, C_GRID, C_EDGE, C_OBST = "#191919", "#555555", "#dddddd", "#4d4d4d", "#7a7a7a"
C_CASE = {"free": "#257de0", "v90": "#f47230", "wall": "#00a47c"}
C_OTHER, C_SYRUP = "#8c8c8c", "#f3d9a4"
MARK = {"OpenFOAM": "o", "FLOW-3D": "s", "VolcFlow": "^", "COMSOL": "D", "MOLASSES": "v"}

H_FRONT = 0.05                   # 前縁のセルを決める厚さ (mm)
X_SPEED = (17.3, 24.5)           # 速さを読む前縁の位置の範囲 (cm)
G = 9.8
T_GROW = ((100.0, 300.0), (300.0, 800.0))         # 広がりの指数を読む時刻の範囲 (s)
NAME = {"free": L("障害物なし", "no obstacle"), "v90": L("90 度の障害物", "90° obstacle"),
        "wall": L("流れに直交する壁", "wall across the flow")}
VARIANTS = [("", "base (0.5 cm)"), ("_d1", "grid 1 cm"), ("_d025", "grid 0.25 cm"), ("_r45", "slope at 45 deg to the grid"),
            ("_diag0", "4 neighbours (lv_diagratio = 0)"), ("_hor", "horizontal distance, vertical thickness"),
            ("_v52", "viscosity 52.0 Pa s"), ("_t3", "wall 3 cm thick")]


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
    """CSV(# の行を飛ばし、1 行目が列名)を列名 → 値の並びの辞書で返す(数値でない列は文字列)"""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
    rows = [ln.split(",") for ln in lines[1:] if ln]
    out = {}
    for k, c in enumerate(lines[0].split(",")):
        vals = [r[k] for r in rows]
        try:
            out[c] = np.array([float(v) for v in vals])
        except ValueError:
            out[c] = np.array(vals)
    return out


ADV, SER, FIN, TAB2 = (read_csv(f) for f in ("advance.csv", "thickness_series.csv", "thickness_final.csv", "table2.csv"))
ROW = {c: k for k, c in enumerate(FIN["case"])}


# ---------------------------------------------------------------- 計算の結果
def result_dir(case):
    return os.path.join(HERE, "result_" + case)


def finished(case):
    return os.path.isfile(os.path.join(result_dir(case), "Hl9998.bil"))


def frames(case):
    """出力の (番号, 時刻 s) の並び"""
    out = []
    for ln in open(os.path.join(result_dir(case), "FILENUMBER.csv")).read().splitlines()[1:]:
        f = ln.split(",")
        if int(f[0]) < 9998:
            out.append((int(f[0]), float(f[2])))
    return out


def thickness(case, no):
    """斜面に垂直な厚さ (mm) の分布(行 0 が南)。_hor の計算は鉛直の厚さなので cosθ を掛ける"""
    g = mi.layout(case)
    h = np.fromfile(os.path.join(result_dir(case), f"Hl{no:04d}.bil"), dtype="<f4").reshape(g.ny, g.nx)[::-1]
    return 1000.0 * h.astype(float) * (math.cos(math.radians(mi.SLOPE)) if "hor" in mi.parse_case(case)[1] else 1.0)


def on_slope(case, h):
    """分布を斜面の座標の格子にそろえて (x, y, h) を返す(回した配置だけ双 1 次で内挿する)"""
    g = mi.layout(case)
    if g.angle == 0.0:
        return g.xg, g.yg, h
    b = mi.Layout("free", g.d)
    x, y = g.to_grid(*np.meshgrid(b.xg, b.yg))
    ax, ay = (x - g.x0) / g.d - 0.5, (y - g.y0) / g.d - 0.5
    i, j = np.floor(ax).astype(int), np.floor(ay).astype(int)
    out = np.zeros_like(x)
    for di, dj, w in ((0, 0, (1 - ax + i) * (1 - ay + j)), (1, 0, (ax - i) * (1 - ay + j)),
                      (0, 1, (1 - ax + i) * (ay - j)), (1, 1, (ax - i) * (ay - j))):
        ok = (i + di >= 0) & (i + di < g.nx) & (j + dj >= 0) & (j + dj < g.ny)
        out += np.where(ok, w * h[np.clip(j + dj, 0, g.ny - 1), np.clip(i + di, 0, g.nx - 1)], 0.0)
    return b.xg, b.yg, out


def outer_edge(s, p, d):
    """外向きの座標 s に沿う厚さ p(1 行目が内側。列ごと)の前縁。H_FRONT 以上のセルがない列は 0。
    先端から ξ だけ内側の厚さが ξ^(1/3) に比例するとき、先端がセルの中に割合 f だけ入ったセルと、その手前のセルの平均の
    厚さの比は r = f^(4/3) / ((1 + f)^(4/3) − f^(4/3)) なので、f = 1 / ((1 + 1/r)^(3/4) − 1) を逆算する(1 で頭打ち)"""
    wet = p >= H_FRONT
    k = len(s) - 1 - np.argmax(wet[::-1], axis=0)
    c = np.arange(p.shape[1])
    inner = p[np.maximum(k - 1, 0), c]
    r = np.maximum(p[k, c], 1e-9) / np.where(inner > 0.0, inner, 1.0)
    fill = np.where((k > 0) & (inner > 0.0), np.minimum(1.0, 1.0 / ((1.0 + 1.0 / r) ** 0.75 - 1.0)), 1.0)
    return np.where(wet.any(axis=0), s[k] - 0.5 * d + d * fill, 0.0)


def center_line(y, h):
    """中心線(Y = 0)の厚さ。中心線がセルの境界に乗る格子では両側の行の平均"""
    k = np.abs(y) < np.abs(y).min() + 1e-6
    return h[k].mean(axis=0)


_SERIES = {}


def series(case):
    """時刻 (s)・前進 X (cm)・広がり Y (cm)・24.5 cm の厚さ (mm) の列"""
    if case not in _SERIES:
        g, out = mi.layout(case), []
        for no, t in frames(case):
            h = thickness(case, no)
            x, y, a = on_slope(case, h)
            X = outer_edge(x, center_line(y, a)[:, None], g.d)[0]
            Y = 0.0
            for sgn in (1.0, -1.0):
                k = np.argsort(sgn * y)
                k = k[(sgn * y)[k] > -1e-6]
                Y += 0.5 * outer_edge((sgn * y)[k], a[k], g.d).max()
            out.append((t, X, Y, g.sample(h, mi.X_MEAS)))
        _SERIES[case] = np.array(out).T
    return _SERIES[case]


def arrival(case):
    """前縁が 24.5 cm に着く時刻 (s)"""
    t, X, _, _ = series(case)
    return float(np.interp(mi.X_MEAS, X, t))


def speed(case):
    """障害物の手前の前縁の速さ (cm/s)"""
    t, X, _, _ = series(case)
    s = (X >= X_SPEED[0]) & (X <= X_SPEED[1]) & (np.arange(len(t)) <= np.argmax(X >= X_SPEED[1]))
    return float(np.polyfit(t[s], X[s], 1)[0])


def final_thickness(case):
    return float(series(case)[3][-1])


def near_thickness(case, X):
    """障害物のすぐ手前 X (cm) の、計算の終わりの中心線の厚さ (mm)。障害物に近い 2 つのセルの中心を通る直線で外へ延ばす"""
    g = mi.layout(case)
    h = center_line(g.yg, thickness(case, frames(case)[-1][0]))
    k = np.flatnonzero(g.xg < mi.X_OBST)[-2:]
    return float(h[k[1]] + (h[k[1]] - h[k[0]]) * (X - g.xg[k[1]]) / g.d)


def growth(case, col, span):
    """広がりのべき指数(時刻が span の間の両対数の傾き)。col = 1 が前進 X、2 が広がり Y"""
    a = series(case)
    s = (a[0] >= span[0]) & (a[0] <= span[1])
    return float(np.polyfit(np.log(a[0][s]), np.log(a[col][s]), 1)[0])


def steady_thickness(X, visc):
    """定常の相似解(Smith 1973)の中心線の厚さ (mm)。X (cm) は点源からの距離。係数は薄い層の式から導いた(README)"""
    th = math.radians(mi.SLOPE)
    m = 3.0 * visc * mi.Q / (mi.RHO * G * math.sin(th))
    return 1000.0 * (35.0 / 32.0 * m * math.sqrt(3.0 * math.tan(th) / 14.0)) ** (2.0 / 7.0) * (0.01 * np.asarray(X)) ** (-1.0 / 7.0)


def rms(d):
    return float(np.sqrt(np.mean(np.asarray(d) ** 2)))


def sheet_speed(case):
    """定常の理論の厚さで一様に流れる速さ ρ g d² sinθ / 3η (cm/s)。d は 24.5 cm 下流の、障害物がないときの厚さ"""
    d = 0.001 * steady_thickness(mi.X_MEAS, mi.viscosity(case))
    return 100.0 * mi.RHO * G * math.sin(math.radians(mi.SLOPE)) * d ** 2 / (3.0 * mi.viscosity(case))


def advance_error(case, div=np.ptp):
    """実験の前進・広がりとの誤差 (X の NRMSE, Y の NRMSE、%)。実験の値の幅で割る(div = np.mean なら平均)"""
    t, X, Y, _ = series(case)
    return tuple(100.0 * rms(np.interp(ADV["t_s"], t, v) - ADV[c]) / div(ADV[c]) for v, c in ((X, "x_cm"), (Y, "y_cm")))


def series_error(case, skip=0):
    """24.5 cm の厚さの時間変化の NRMSE (%。初めの skip 点を除く)と、計測の時刻の計算の値"""
    t, _, _, h = series(case)
    m = np.interp(SER["t_s"] + arrival(case), t, h)
    return 100.0 * rms((m - SER["h_mm"])[skip:]) / SER["h_mm"][skip:].mean(), m


def final_error(suffix=""):
    """3 つの実験の厚さの NRMSE (%)"""
    d = [final_thickness(c + suffix) - FIN["exp_mm"][ROW[c]] for c in ROW]
    return 100.0 * rms(d) / FIN["exp_mm"].mean()


# ---------------------------------------------------------------- 数表
def pct(v, ref):
    return f"{100.0 * (v / ref - 1.0):+6.1f} %"


def tables():
    base = [c for c in ROW if finished(c)]
    print(f"== Thickness {mi.X_OBST - mi.X_MEAS:g} cm upslope of the obstacle, normal to the slope, at the end of the run (mm)")
    print(f"{'':10s} {'measured':>12s} {'ENCflow':>8s} {'diff':>8s}   " + " ".join(f"{m:>8s}" for m in MARK))
    for c in base:
        k, h = ROW[c], final_thickness(c)
        print(f"{c:10s} {FIN['exp_mm'][k]:5.1f} +- {FIN['err2s_mm'][k]:.1f} {h:8.2f} {pct(h, FIN['exp_mm'][k])}   "
              + " ".join(f"{FIN[m][k]:8.2f}" for m in MARK))
    print("without an obstacle, steady theory:  " + "  ".join(f"{c} {steady_thickness(mi.X_MEAS, mi.VISC[c]):.2f}" for c in base))
    near = [c for c in base if c != "free"]
    if near:
        print("ENCflow read 2 mm upslope of the obstacle:  "
              + "  ".join(f"{c} {near_thickness(c, mi.X_OBST - 0.2):.2f}" for c in near))
    print()
    if finished("wall"):
        print("== Normalized RMS errors (%). Other models: Table 2 of the paper. X and Y: divided by the range of the "
              "measured values (this reproduces Table 2); H(t) and the 3 thicknesses: by their mean (Eq. 1)")
        print(f"{'':10s} {'X':>7s} {'Y':>7s} {'H(t)':>7s} {'3 thicknesses':>14s}")
        x, y = advance_error("wall")
        print(f"{'ENCflow':10s} {x:7.2f} {y:7.2f} {series_error('free')[0]:7.2f} {final_error():14.2f}")
        for k, m in enumerate(TAB2["model"]):
            print(f"{m:10s} {TAB2['x'][k]:7.2f} {TAB2['y'][k]:7.2f} {TAB2['h'][k]:7.2f} {TAB2['final'][k]:14.2f}")
        x, y = advance_error("wall", np.mean)
        print(f"ENCflow, X and Y divided by the mean of the measured values:  X {x:.2f}  Y {y:.2f}")
        print(f"ENCflow, H(t) without the first point:  {series_error('free', 1)[0]:.2f}")
        print()
        cs = [c for c in ("wall", "wall_v52") if finished(c)]
        print("== Advance and half width in the experiment with the wall, before the front reaches it (cm)")
        print("time (s)   X meas " + " ".join(f"{'X ' + c:>11s}" for c in cs) + "   Y meas " + " ".join(f"{'Y ' + c:>11s}" for c in cs))
        for k in range(2, len(ADV["t_s"]), 2):
            t = ADV["t_s"][k]
            print(f"{t:8.0f} {ADV['x_cm'][k]:8.2f} " + " ".join(f"{np.interp(t, series(c)[0], series(c)[1]):11.2f}" for c in cs)
                  + f" {ADV['y_cm'][k]:8.2f} " + " ".join(f"{np.interp(t, series(c)[0], series(c)[2]):11.2f}" for c in cs))
        print()
    print(f"== Speed of the front just upslope of the obstacle (X = {X_SPEED[0]:g}-{X_SPEED[1]:g} cm, cm/s) and its arrival "
          f"at {mi.X_MEAS:g} cm (s)")
    s = ADV["x_cm"] >= X_SPEED[0]
    print(f"slope of the measured advance over its last 60 s: {np.polyfit(ADV['t_s'][s], ADV['x_cm'][s], 1)[0]:.4f}")
    for c in base:
        k, v = ROW[c], speed(c)
        print(f"{c:10s} measured {FIN['speed_cms'][k]:.3f} +- {FIN['speed_err_cms'][k]:.3f}  ENCflow {v:.4f} "
              f"{pct(v, FIN['speed_cms'][k])}  arrival {arrival(c):5.0f}  uniform sheet as thick as in the steady theory "
              f"{sheet_speed(c):.4f} (ENCflow {v / sheet_speed(c):.2f}, measured {FIN['speed_cms'][k] / sheet_speed(c):.2f} times)")
    print()
    if finished("free"):
        e, m = series_error("free")
        print("== Thickness at 24.5 cm without an obstacle, time since the front arrived (mm)")
        print("time (s)  " + " ".join(f"{t:6.0f}" for t in SER["t_s"]))
        print("measured  " + " ".join(f"{v:6.2f}" for v in SER["h_mm"]))
        print("ENCflow   " + " ".join(f"{v:6.2f}" for v in m))
        print(f"NRMSE {e:.2f} %" + (f", on the 0.25 cm grid {series_error('free_d025')[0]:.2f} % (first point "
                                   f"{series_error('free_d025')[1][0]:.2f} mm)" if finished("free_d025") else ""))
        for w in T_GROW:
            print(f"growth exponents over {w[0]:g}-{w[1]:g} s: X {growth('free', 1, w):.3f} (theory 7/9 = 0.778), "
                  f"Y {growth('free', 2, w):.3f} (theory 1/3)")
        g = mi.layout("free")
        c = center_line(g.yg, thickness("free", frames("free")[-1][0]))
        xs = (10.0, 15.0, 20.0, 24.5, 30.0, 40.0, 50.0)
        print("== Centre-line thickness without an obstacle at the end of the run and the steady similarity solution (Smith 1973) (mm)")
        print("X (cm)    " + " ".join(f"{x:6.1f}" for x in xs))
        print("ENCflow   " + " ".join(f"{np.interp(x, g.xg, c):6.3f}" for x in xs))
        print("theory    " + " ".join(f"{steady_thickness(x, mi.VISC['free']):6.3f}" for x in xs))
        print()
    print("== Sensitivity: thickness (mm), speed of the front (cm/s), and the advance in the experiment with the wall at 160 s (cm)")
    print(f"{'':40s} {'H free':>7s} {'H v90':>7s} {'H wall':>7s} {'u free':>7s} {'u v90':>7s} {'u wall':>7s} {'X160':>6s} {'Y160':>6s}"
          f" {'X err':>6s} {'Y err':>6s}")
    for suf, label in VARIANTS:
        ok = {c: finished(c + suf) for c in ROW if c + suf in mi.CASES + mi.SENS}
        if not any(ok.values()):
            continue
        out = [f"{final_thickness(c + suf):7.2f}" if ok.get(c) else f"{'-':>7s}" for c in ROW]
        out += [f"{speed(c + suf):7.4f}" if ok.get(c) else f"{'-':>7s}" for c in ROW]
        if ok.get("wall"):
            t, X, Y, _ = series("wall" + suf)
            out += [f"{np.interp(160.0, t, v):6.2f}" for v in (X, Y)] + [f"{v:6.2f}" for v in advance_error("wall" + suf)]
        print(f"{label:40s} " + " ".join(out))


# ---------------------------------------------------------------- 図
def style(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def obstacle(kind):
    """障害物の平面の角 (X, Y)(cm)"""
    if kind == "wall":
        return [(25.0, -4.0), (25.0 + mi.WALL_T, -4.0), (25.0 + mi.WALL_T, 4.0), (25.0, 4.0)]
    a = mi.SIDE * math.cos(math.radians(45.0))
    return [(25.0, 0.0), (25.0 + a, a), (25.0 + a, -a)]


def arrow(ax, p, q, **kw):
    ax.annotate("", q, p, arrowprops=dict(arrowstyle="-|>", lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=9, **kw))


def dim(ax, p, q, text, off=(0, 0), **kw):
    """寸法線"""
    ax.annotate("", q, p, arrowprops=dict(arrowstyle="<->", lw=0.8, color=C_NOTE, shrinkA=0, shrinkB=0, mutation_scale=8))
    ax.text(0.5 * (p[0] + q[0]) + off[0], 0.5 * (p[1] + q[1]) + off[1], text, color=C_NOTE, fontsize=7.5, **kw)


def fig_setup():
    fig = plt.figure(figsize=(8.6, 5.4))
    gs = fig.add_gridspec(2, 2, height_ratios=(1.15, 1.0), hspace=0.12, wspace=0.08)
    # (a) 斜面に沿う縦断(厚さと長さは同じ縮尺)
    ax = fig.add_subplot(gs[0, :])
    th = math.radians(mi.SLOPE)
    c, s = math.cos(th), math.sin(th)

    def P(x, n):                                     # 斜面の座標(X、板からの高さ n)→ 図の座標(下流が右、上が標高)
        return (x * c + n * s, -x * s + n * c)

    ax.add_patch(Polygon([P(-7, 0), P(52, 0), P(52, -1.0), P(-7, -1.0)], closed=True, fc="#d9d9d9", ec=C_EDGE, lw=0.8))
    if finished("wall"):
        no = frames("wall")[-1][0]
        g = mi.layout("wall")
        prof = center_line(g.yg, thickness("wall", no))
        k = (g.xg < mi.X_OBST) & (prof >= H_FRONT)
        x, d = g.xg[k], 0.1 * prof[k]                 # cm
        x, d = np.r_[x[0] - 0.4, x, mi.X_OBST], np.r_[0.0, d, d[-1]]
        ax.add_patch(Polygon([P(a, b) for a, b in zip(x, d)] + [P(mi.X_OBST, 0), P(x[0], 0)], closed=True, fc=C_SYRUP, ec="#b9893a", lw=0.9))
    ax.add_patch(Polygon([P(25, 0), P(26, 0), P(26, 3), P(25, 3)], closed=True, fc=C_OBST, ec=C_EDGE, lw=0.8))
    a, b = P(0, -4.2), P(0, -0.1)
    arrow(ax, a, b, color="#b9893a")
    ax.text(a[0] - 0.4, a[1] - 0.2, L("噴火口(板の穴)から\n毎秒 1 mL", "vent (hole in the board)\n1 mL per second"), ha="right", va="center", fontsize=8)
    ax.text(*P(26.6, 2.2), L("障害物(高さ 3 cm)", "obstacle (3 cm high)"), fontsize=8, va="center")
    a, b = P(24.5, 6.4), P(24.5, 1.5)
    arrow(ax, a, b, color=C_MEAS)
    ax.text(a[0] + 0.3, a[1] + 0.3, L("厚さを測る位置(障害物の 0.5 cm 手前)", "thickness measured here (0.5 cm upslope)"), fontsize=8, ha="center", va="bottom")
    a, b = P(41, 0.4), P(50, 0.4)
    arrow(ax, a, b, color=C_NOTE)
    ax.text(*P(46.5, 0.9), L("X(斜面に沿う)", "X (along the slope)"), color=C_NOTE, fontsize=8, ha="center", rotation=-mi.SLOPE, rotation_mode="anchor")
    a, b = P(41, 0.4), P(41, 4.0)
    arrow(ax, a, b, color=C_NOTE)
    ax.text(b[0] + 0.4, b[1] + 0.2, L("厚さ d(斜面に垂直)", "thickness d (normal to the slope)"), color=C_NOTE, fontsize=8, va="center")
    # 傾きの角度
    o = P(52, -1.0)
    ax.plot([o[0] - 14, o[0]], [o[1], o[1]], color=C_NOTE, lw=0.8)
    t = np.radians(np.linspace(180.0 - mi.SLOPE, 180.0, 20))
    ax.plot(o[0] + 9 * np.cos(t), o[1] + 9 * np.sin(t), color=C_NOTE, lw=0.8)
    ax.text(o[0] - 10.2, o[1] + 0.9, "15°", color=C_NOTE, fontsize=8, ha="center")
    ax.set_xlim(-12.5, 53)
    ax.set_ylim(-15.4, 4.4)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(L("(a) 斜面に沿う縦断(流れは壁の実験の計算の、終わりの厚さ。縦横の縮尺は同じ)", "(a) Section along the slope (flow: computed thickness at the end, experiment with the wall; no exaggeration)"), fontsize=9, loc="left")
    # (b) 障害物の平面
    for k, kind in enumerate(("v90", "wall")):
        ax = fig.add_subplot(gs[1, k])
        ax.axhline(0, color=C_GRID, lw=0.8, zorder=0)
        ax.add_patch(Polygon([(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)], closed=True, fc=C_SYRUP, ec="#b9893a", lw=0.9))
        ax.text(0, 1.1, L("噴火口", "vent"), ha="center", va="bottom", fontsize=8)
        arrow(ax, (8, 0), (17, 0), color="#b9893a")
        ax.text(12.5, 0.6, L("流れ(斜面を下る)", "flow (down the slope)"), ha="center", va="bottom", fontsize=8)
        ax.add_patch(Polygon(obstacle(kind), closed=True, fc=C_OBST, ec=C_EDGE, lw=0.8))
        ax.plot([mi.X_MEAS], [0], marker="+", ms=8, mew=1.4, color=C_MEAS)
        dim(ax, (0, -6.2), (25, -6.2), "25 cm", off=(0, 0.3), ha="center", va="bottom")
        for x in (0, 25):
            ax.plot([x, x], [-6.7, -0.8 if x == 0 else (0 if kind == "v90" else -4)], color=C_NOTE, lw=0.6)
        if kind == "v90":
            r = mi.SIDE * math.cos(math.radians(45.0))
            dim(ax, (24.55, 0.55), (24.55 + r, 0.55 + r), "4 cm", off=(-0.3, 0.3), ha="right", va="bottom")
            ax.text(27.75, 0, "90°", fontsize=6.5, color="white", va="center", ha="right")
        else:
            dim(ax, (26.9, -4), (26.9, 4), "8 cm", off=(0.4, 0), ha="left", va="center")
        ax.set_xlim(-3, 32)
        ax.set_ylim(-7.4, 6.2)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(("(b) " if k == 0 else "(c) ") + L(f"{NAME[kind]}(平面)", f"{NAME[kind]} (plan)"), fontsize=9, loc="left")
    savefig(fig, "setup.svg")


def fig_advance():
    if not finished("wall"):
        return
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.3), sharex=True)
    for ax, col, key, title in ((axs[0], 1, "x_cm", L("(a) 前進 X", "(a) Advance X")), (axs[1], 2, "y_cm", L("(b) 横の広がり Y(片側)", "(b) Half width Y"))):
        style(ax)
        for case, ls, lab in (("wall", "-", L("ENCflow(粘度 43.8 Pa·s)", "ENCflow (viscosity 43.8 Pa s)")),
                              ("wall_v52", (0, (5, 2)), L("ENCflow(粘度 52.0 Pa·s)", "ENCflow (viscosity 52.0 Pa s)"))):
            if finished(case):
                a = series(case)
                ax.plot(a[0], a[col], color=C_CASE["wall"], lw=1.8, ls=ls, label=lab)
        ax.plot(ADV["t_s"], ADV[key], "o", ms=5.5, color=C_MEAS, mec="white", mew=0.7, label=L("実験", "experiment"), zorder=3)
        ax.set_title(title, fontsize=9, loc="left")
        ax.set_xlabel(L("噴出を始めてからの時刻 (s)", "time since the start of the extrusion (s)"))
        ax.set_ylabel(L("噴火口からの距離 (cm)", "distance from the vent (cm)") if col == 1 else L("中心線からの距離 (cm)", "distance from the centre line (cm)"))
    axs[0].axhline(mi.X_OBST, color=C_OBST, lw=1.0)
    axs[0].text(3, mi.X_OBST + 0.4, L("壁の位置", "position of the wall"), color=C_NOTE, fontsize=8, va="bottom")
    axs[0].set_xlim(0, 200)
    axs[0].set_ylim(0, 29)
    axs[1].set_ylim(0, 10)
    axs[0].legend(frameon=False, fontsize=8, loc="lower right")
    fig.tight_layout()
    savefig(fig, "advance.svg")


def fig_maps():
    cases = [c for c in ROW if finished(c)]
    if not cases:
        return
    fig, axs = plt.subplots(len(cases), 1, figsize=(7.4, 2.35 * len(cases)), sharex=True, squeeze=False)
    lev = np.arange(2, 15, 2)
    for ax, c, n in zip(axs[:, 0], cases, "abc"):
        no, t = frames(c)[-1]
        x, y, h = on_slope(c, thickness(c, no))
        d = mi.layout(c).d
        im = ax.pcolormesh(np.r_[x - d / 2, x[-1] + d / 2], np.r_[y - d / 2, y[-1] + d / 2], np.where(h >= 0.05, h, np.nan),
                           cmap="Oranges", vmin=0, vmax=14)
        w = mi.layout(c).wall
        cs = ax.contour(x, y, np.where(w, np.nan, h), levels=lev, colors="#5b3a10", linewidths=0.6)
        if w.any():                                  # 計算の障害物(セルの集まり)
            ax.pcolormesh(np.r_[x - d / 2, x[-1] + d / 2], np.r_[y - d / 2, y[-1] + d / 2], np.where(w, 1.0, np.nan),
                          cmap=matplotlib.colors.ListedColormap([C_OBST]))
        ax.add_patch(Polygon([(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)], closed=True, fc="none", ec=C_MEAS, lw=0.9))
        ax.plot([mi.X_MEAS], [0], marker="+", ms=7, mew=1.3, color=C_MEAS)
        ax.set_aspect("equal")
        ax.set_xlim(-6, 76)
        ax.set_ylim(-17, 17)
        ax.set_ylabel(L("横の距離 Y (cm)", "Y across the slope (cm)"))
        v = f"{mi.viscosity(c):g}"
        ax.set_title(f"({n}) " + L(f"{NAME[c]}(粘度 {v} Pa·s、t = {t:.0f} s)", f"{NAME[c]} (viscosity {v} Pa s, t = {t:.0f} s)"), fontsize=9, loc="left")
    axs[-1, 0].set_xlabel(L("噴火口から斜面を下る距離 X (cm)", "distance down the slope from the vent, X (cm)"))
    fig.tight_layout()
    cb = fig.colorbar(im, ax=axs[:, 0], shrink=0.6, pad=0.02, extend="max")
    cb.add_lines(cs)
    cb.set_label(L("厚さ (mm。線は 2 mm おき)", "thickness (mm, lines every 2 mm)"))
    savefig(fig, "maps.webp")


def fig_thickness():
    cases = [c for c in ROW if finished(c)]
    if "free" not in cases:
        return
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.5), gridspec_kw=dict(width_ratios=(1.0, 1.15)))
    ax = axs[0]
    style(ax)
    t, _, _, h = series("free")
    s = t >= arrival("free") - 4
    ax.plot(t[s] - arrival("free"), h[s], color=C_CASE["free"], lw=1.8, label="ENCflow")
    ax.plot(SER["t_s"], SER["h_mm"], "o", ms=5.5, color=C_MEAS, mec="white", mew=0.7, label=L("実験", "experiment"), zorder=3)
    ax.set_xlim(-6, 520)
    ax.set_ylim(0, 8.4)
    ax.set_xlabel(L("前縁が着いてからの時刻 (s)", "time since the front arrived (s)"))
    ax.set_ylabel(L("厚さ (mm)", "thickness (mm)"))
    ax.set_title(L("(a) 障害物なし(24.5 cm 下流)", "(a) No obstacle (24.5 cm downslope)"), fontsize=9, loc="left")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax = axs[1]
    style(ax)
    for m, mk in MARK.items():
        ax.plot([ROW[c] + 0.20 for c in ROW], [FIN[m][ROW[c]] for c in ROW], ls="none", marker=mk, ms=5, color=C_OTHER, mfc="white", mew=1.1, label=m)
    ax.plot([ROW[c] for c in cases], [final_thickness(c) for c in cases], "D", ms=6.5, color=C_CASE["free"], mec="white", mew=0.7, label="ENCflow", zorder=3)
    ax.errorbar([ROW[c] - 0.20 for c in ROW], FIN["exp_mm"], yerr=FIN["err2s_mm"], fmt="o", ms=6, color=C_MEAS, mec="white", mew=0.7, ecolor=C_MEAS,
                elinewidth=1.0, capsize=2.5, label=L("実験(±2σ)", "experiment (±2σ)"), zorder=3)
    ax.set_xticks(range(3), [NAME[c] for c in ROW])
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(0, 17.5)
    ax.set_ylabel(L("厚さ (mm)", "thickness (mm)"))
    ax.grid(axis="x", visible=False)
    ax.set_title(L("(b) 障害物の 0.5 cm 手前の厚さ", "(b) Thickness 0.5 cm upslope of the obstacle"), fontsize=9, loc="left")
    hd, lb = ax.get_legend_handles_labels()
    k = [lb.index(v) for v in (L("実験(±2σ)", "experiment (±2σ)"), "ENCflow", *MARK)]
    ax.legend([hd[i] for i in k], [lb[i] for i in k], frameon=False, fontsize=7.5, loc="lower right", ncol=2)
    fig.tight_layout()
    savefig(fig, "thickness.svg")


def fig_profile():
    cases = [c for c in ROW if finished(c)]
    if not cases:
        return
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    style(ax)
    for c in cases:
        x, y, h = on_slope(c, thickness(c, frames(c)[-1][0]))
        p = center_line(y, h)
        s = (x > 8) & (x < (31 if c == "free" else mi.X_OBST))
        ax.plot(x[s], p[s], color=C_CASE[c], lw=1.8, marker=".", ms=4, label=NAME[c])
        if c == "free":
            xt = np.linspace(8, 31, 60)
            ax.plot(xt, steady_thickness(xt, mi.VISC[c]), color=C_MEAS, lw=1.0, ls=(0, (4, 3)), zorder=2.5, label=L("障害物なしの定常の理論(Smith 1973)", "steady theory, no obstacle (Smith 1973)"))
        k = ROW[c]
        ax.errorbar([mi.X_MEAS], [FIN["exp_mm"][k]], yerr=[FIN["err2s_mm"][k]], fmt="o", ms=6, color=C_CASE[c], mec=C_MEAS, mew=1.0, ecolor=C_MEAS,
                    elinewidth=1.0, capsize=2.5, zorder=3)
    ax.axvline(mi.X_OBST, color=C_OBST, lw=1.0)
    ax.text(mi.X_OBST + 0.2, 16.6, L("障害物の先端", "tip of the obstacle"), color=C_NOTE, fontsize=8, va="top")
    ax.set_xlim(8, 31)
    ax.set_ylim(0, 17)
    ax.set_xlabel(L("噴火口から斜面を下る距離 X (cm)", "distance down the slope from the vent, X (cm)"))
    ax.set_ylabel(L("中心線の厚さ (mm)", "thickness on the centre line (mm)"))
    ax.legend(frameon=False, fontsize=8, loc="lower left", title=L("線 = ENCflow、丸 = 実験", "lines: ENCflow, circles: experiments"), title_fontsize=8, alignment="left")
    fig.tight_layout()
    savefig(fig, "profile.svg")


def main():
    if not any(finished(c) for c in ROW):
        sys.exit("plot_results.py: no finished run (make run)")
    tables()
    for f in (fig_setup, fig_advance, fig_maps, fig_thickness, fig_profile):
        f()


if __name__ == "__main__":
    main()
