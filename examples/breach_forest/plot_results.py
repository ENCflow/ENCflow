#!/usr/bin/env python3
"""breach_forest: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg      水槽の配置(平面): 貯水槽・隔壁とゲート・氾濫部の台・家屋・水害防備林・計測点
  fronts.webp    氾濫域の輪郭(t = 1.25・1.50・1.75 s): 計測(論文の図 3)と計算(既定・f_front_velocity = 1)
  depth.svg      計測点 a〜e の水深の時間変化(計測は論文の図 4)
  velocity.svg   計測点 a・c・d・e の水深平均の流速 u・v の時間変化(計測は論文の図 5)
  map.webp       t = MAP_T の水深と流速の分布(家屋だけ、家屋と水害防備林)と、流速の大きさの差
  sens.svg       感度: 抗力(樹林なし・C_D = 1.0・C_D·a 2 倍)、f_front_velocity = 1・格子 0.5 cm、移動限界水深 1e-5 m、粗い格子
                 (10・25 cm。家屋は空隙率)の、中心線の先端と点 a の水深・流速
  coarse.webp    粗い格子(10・25 cm。家屋は空隙率と寸法)と格子 1 cm の、t = COARSE_T の水深の分布と計測の輪郭

指標の定義(数表と README):
  計算の氾濫域   台の上で水深がそのケースの移動限界水深 dd 以上のセル(h_front。既定 1 mm、_dd5 は 1e-5 m)と、それに
                 囲まれた穴(家屋と家屋の陰の乾いたセル)
  中心線の先端   ゲートの中心線(y = 0 をはさむ 2 行のセル)で、氾濫域の東の端(セルの東の辺)の x。計測は輪郭が y = 0 を
                 横切る x の最大。台の東の縁(x = 2.875 m)に着いたものは縁の値
  南の端         氾濫域の y の最小(セルの南の辺)。計測は輪郭の y の最小
  面積           氾濫域の面積。計測は輪郭が囲む面積(隔壁の面で閉じる)
  隔壁の脇の幅   x = X_SIDE の線の上の氾濫域の y の幅(ゲートから横へ広がった幅)。計算は x = X_SIDE を含む列のセル
  点の値         点を囲むセルのプローブの値の双 1 次の重みの平均を、計測の時刻に直線で内挿する。v は論文の向き(y の
                 正の向きが正。ENCflow のプローブの v は南が正なので符号を変える)
  RMSE・偏り     計測の時刻での「計算 − 計測」の二乗平均平方根と平均(期間は数表の見出し。10 s までの感度のケースは
                 2〜10 s の表でほかのケースと比べる)
  林の効果       Case 2(家屋と水害防備林)− Case 1(家屋だけ)。点の値は 2〜10 s の計測の時刻の平均の差
終わった計算の結果だけを扱う(H9999 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Rectangle, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402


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
plt.rcParams["hatch.linewidth"] = 0.6


def L(ja, en):
    return en if EN else ja


# 色: 計測 = 黒、家屋と水害防備林(Case 2)= 青、家屋だけ(Case 1)= 橙、感度のケース = 緑・黄・桃(この順)
C_MEAS, C_VEG, C_NOVEG = "#191919", "#257de0", "#f47230"
C_SENS = ("#00b894", "#f2a600", "#ee7fac")
C_FOREST = "#008a17"
C_HOUSE, C_WALL, C_WATER, C_PLAT = "#8c8c8c", "#4d4d4d", "#dcebfa", "#f4f1ea"
CASE_OF = {1: "noveg", 2: "veg"}
CASE_LABEL = {1: L("Case 1(家屋だけ)", "Case 1 (houses only)"), 2: L("Case 2(家屋と水害防備林)",
                                                                  "Case 2 (houses and forest)")}
NAME = {"veg": L("Case 2: 家屋と水害防備林", "Case 2: houses and forest"),
        "noveg": L("Case 1: 家屋だけ", "Case 1: houses only"),
        "veg_cd1": "C_D = 1.0", "veg_x2": L("C_D·a 2 倍", "C_D·a x2"),
        "veg_fv1": L("Case 2・f_front_velocity = 1", "Case 2, f_front_velocity = 1"),
        "noveg_fv1": L("Case 1・f_front_velocity = 1", "Case 1, f_front_velocity = 1"),
        "veg_dx05": L("Case 2・格子 0.5 cm", "Case 2, 0.5 cm grid"),
        "noveg_dx05": L("Case 1・格子 0.5 cm", "Case 1, 0.5 cm grid"),
        "veg_dd5": L("Case 2・dd 1e-5 m", "Case 2, dd 1e-5 m"), "noveg_dd5": L("Case 1・dd 1e-5 m", "Case 1, dd 1e-5 m"),
        "veg_dx10": L("Case 2・格子 10 cm", "Case 2, 10 cm grid"), "noveg_dx10": L("Case 1・格子 10 cm", "Case 1, 10 cm grid"),
        "veg_dx25": L("Case 2・格子 25 cm", "Case 2, 25 cm grid"), "noveg_dx25": L("Case 1・格子 25 cm", "Case 1, 25 cm grid")}
H_FRONT = 0.001                            # 計算の氾濫域の水深の下限 (m。既定の移動限界水深 dd と同じ。h_front)
X_SIDE = 0.10                              # 隔壁の脇の幅をとる x (m。1 列目の円柱の位置)
FRONT_T = (1.25, 1.50, 1.75)               # 論文の図 3 の時刻 (s)
MAP_T = 5.0                                # 分布の図の時刻 (s)
COARSE_T = 1.50                            # 粗い格子の分布の図の時刻 (s。論文の図 3 の時刻の 1 つ)
EFFECT_T = (2.0, 10.0)                     # 林の効果の点の値の平均をとる範囲 (s)
POINTS_UV = ("a", "c", "d", "e")           # 流速の計測がある点(b は気泡で計れなかった)


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 計測
def read_csv(path):
    """data_shigeeda/ の CSV(# の行を飛ばし、1 行目が列名)を列名 → 値の並びの辞書で返す(数値でない列は文字列)"""
    with open(path, encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
    cols = lines[0].split(",")
    rows = [ln.split(",") for ln in lines[1:] if ln]
    out = {}
    for k, c in enumerate(cols):
        vals = [r[k] for r in rows]
        try:
            out[c] = np.array([float(v) for v in vals])
        except ValueError:
            out[c] = np.array(vals)
    return out


FR = read_csv(os.path.join(mi.DATA, "fronts.csv"))
DEP = read_csv(os.path.join(mi.DATA, "depth.csv"))
VEL = read_csv(os.path.join(mi.DATA, "velocity.csv"))


def outline(case, t):
    """計測の輪郭の点 (x, y) の配列"""
    s = (FR["case"] == case) & (np.abs(FR["t_s"] - t) < 1e-6)
    return np.column_stack([FR["x_m"][s], FR["y_m"][s]])


def outline_metrics(p):
    """輪郭から (中心線の先端, 南の端, 面積, 隔壁の脇の幅)"""
    x, y = p[:, 0], p[:, 1]
    xs, ys = [], []
    q = np.vstack([p, p[:1]])                      # 隔壁の面で閉じる
    for k in range(len(q) - 1):
        (x1, y1), (x2, y2) = q[k], q[k + 1]
        if y1 * y2 <= 0.0 and y1 != y2:
            xs.append(x1 + (0.0 - y1) * (x2 - x1) / (y2 - y1))
        if (x1 - X_SIDE) * (x2 - X_SIDE) <= 0.0 and x1 != x2:
            ys.append(y1 + (X_SIDE - x1) * (y2 - y1) / (x2 - x1))
    area = 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    return min(max(xs), mi.X_PLAT), y.min(), area, max(ys) - min(ys)


def measured(tab, case, point, col):
    s = (tab["case"] == case) & (tab["point"] == point)
    o = np.argsort(tab["t_s"][s])
    return tab["t_s"][s][o], tab[col][s][o]


# ---------------------------------------------------------------- 計算
def result_dir(case):
    return os.path.join(HERE, f"result_{case}")


def finished(case):
    return os.path.isfile(os.path.join(result_dir(case), "H9999.bil"))


def h_front(case):
    """計算の氾濫域の水深の下限 (m): そのケースの移動限界水深 dd(_dd5 は make_init.DD_FINE、ほかは既定の 1 mm)"""
    return float(mi.DD_FINE) if "dd5" in mi.parse_case(case)[2] else H_FRONT


_GRID = {}


def grid(case):
    """(nx, ny, dx, xc, yc, 台のマスク(行 0 が南。家屋を除く), 入力のフォルダ)"""
    _, dx, _ = mi.parse_case(case)
    if dx not in _GRID:
        nx, ny, xc, yc = mi.geometry(dx)
        _GRID[dx] = (nx, ny, dx, xc, yc, mi.regions(dx)["plat"], os.path.join(HERE, "input_" + mi.grid_tag(dx)))
    return _GRID[dx]


def file_index(case, t):
    """時刻 t (s) の分布の出力の番号"""
    for ln in open(os.path.join(result_dir(case), "FILENUMBER.csv")).read().splitlines()[1:]:
        f = ln.split(",")
        if int(f[0]) < 9998 and abs(float(f[2]) - t) < 1e-6:
            return int(f[0])
    sys.exit(f"plot_results.py: case {case} has no output at t = {t} s")


def read_map(case, name, t):
    """分布(行 0 が南)。name = H・u・v(v は論文の向き = 北が正)"""
    nx, ny = grid(case)[:2]
    a = np.fromfile(os.path.join(result_dir(case), f"{name}{file_index(case, t):04d}.bil"),
                    dtype="<f4").reshape(ny, nx)[::-1].astype(float)
    return -a if name == "v" else a


def fill_holes(wet):
    """wet に囲まれた穴を埋めた配列。配列の縁から wet でないセルを 4 近傍でたどり、届かないセルを穴とする"""
    free = ~wet
    out = np.zeros_like(wet)
    out[0, :], out[-1, :], out[:, 0], out[:, -1] = free[0, :], free[-1, :], free[:, 0], free[:, -1]
    while True:
        grow = out.copy()
        for _ in range(20):
            grow[1:, :] |= grow[:-1, :] & free[1:, :]
            grow[:-1, :] |= grow[1:, :] & free[:-1, :]
            grow[:, 1:] |= grow[:, :-1] & free[:, 1:]
            grow[:, :-1] |= grow[:, 1:] & free[:, :-1]
        if np.array_equal(grow, out):
            return ~out
        out = grow


def wet_field(case, t):
    """計算の氾濫域(行 0 が南)と、そのうち水深 h_front 未満のセル(穴)のマスク。氾濫域は水深 h_front 以上の台の
    セルと、それに囲まれた穴(家屋と、家屋の陰の乾いたセル)。計測の輪郭は氾濫域の外側の縁を囲むので、面積をそろえる"""
    plat = grid(case)[5]
    wet = (read_map(case, "H", t) >= h_front(case)) & plat
    filled = fill_holes(wet)
    return filled, filled & ~wet


def front_metrics(case, t):
    """計算の (中心線の先端, 南の端, 面積, 隔壁の脇の幅)"""
    nx, ny, dx, xc, yc, plat, _ = grid(case)
    wet = wet_field(case, t)[0]
    axis = np.abs(yc) < dx * 0.99
    tip = xc[np.nonzero(wet[axis].any(axis=0))[0].max()] + dx / 2
    south = yc[np.nonzero(wet.any(axis=1))[0].min()] - dx / 2
    col = np.nonzero(np.abs(xc - X_SIDE) <= dx / 2 + 1e-9)[0][-1]
    side = yc[wet[:, col]]
    return tip, south, wet.sum() * dx * dx, side.max() - side.min() + dx


_PROBE = {}


def probe_series(case):
    """点 → (t, h, u, v)。v は論文の向き(北が正)"""
    if case in _PROBE:
        return _PROBE[case]
    ddir = grid(case)[6]
    pr = read_csv(os.path.join(ddir, "probes.csv"))
    out = {}
    for k in range(len(pr["no"])):
        d = np.loadtxt(os.path.join(result_dir(case), "probes", f"probe{int(pr['no'][k]):04d}.csv"),
                       delimiter=",", comments="#", ndmin=2)
        t = d[:, 1] * 60.0
        w = pr["w"][k]
        val = np.column_stack([d[:, 3], d[:, 4], -d[:, 5]]) * w
        p = pr["point"][k]
        if p in out:
            out[p] = (t, out[p][1] + val)
        else:
            out[p] = (t, val)
    _PROBE[case] = {p: (t, v[:, 0], v[:, 1], v[:, 2]) for p, (t, v) in out.items()}
    return _PROBE[case]


def at_times(case, point, col, ts):
    """計算の点の値(col = 1: h、2: u、3: v)を時刻 ts に直線で内挿する。計算の終わりを読み取りの誤差の 0.1 s までは
    過ぎてよく(終わりの値)、それより後は nan(10 s までの計算と、計測の 10.0x s の読み取り)"""
    s = probe_series(case)[point]
    v = np.interp(ts, s[0], s[col])
    return np.where(np.asarray(ts) > s[0][-1] + 0.1, np.nan, v)


def errors(case, kind, ncase, window=None):
    """計測の Case ncase と比べた (RMSE, 偏り, 点の数) を点ごとと全体で返す。kind = h・u・v。window = (t1, t2) なら
    その範囲の計測の時刻だけ(読み取りの誤差を見込んで ±0.1 s)"""
    out = {}
    alld = []
    pts = mi.POINTS if kind == "h" else POINTS_UV
    for p in pts:
        tab, col, c = (DEP, "h_m", 1) if kind == "h" else (VEL, f"{kind}_ms", 2 if kind == "u" else 3)
        tm, vm = measured(tab, ncase, p, col)
        vc = at_times(case, p, c, tm)
        ok = ~np.isnan(vc)
        if window is not None:
            ok &= (tm >= window[0] - 0.1) & (tm <= window[1] + 0.1)
        d = vc[ok] - vm[ok]
        out[p] = (np.sqrt(np.mean(d ** 2)), d.mean(), ok.sum())
        alld.append(d)
    d = np.concatenate(alld)
    out["all"] = (np.sqrt(np.mean(d ** 2)), d.mean(), len(d))
    return out


def mean_window(ts, vals):
    s = (ts >= EFFECT_T[0] - 0.1) & (ts <= EFFECT_T[1] + 0.1)
    return vals[s].mean()


def point_mean(case_or_meas, point, kind):
    """2〜10 s の計測の時刻の平均(計算は計測の時刻に内挿した値の平均)。case_or_meas = ケース名か ('meas', Case)"""
    tab, col, c = (DEP, "h_m", 1) if kind == "h" else (VEL, f"{kind}_ms", 2 if kind == "u" else 3)
    if isinstance(case_or_meas, tuple):
        tm, vm = measured(tab, case_or_meas[1], point, col)
        return mean_window(tm, vm)
    ncase = 2 if case_or_meas.startswith("veg") else 1
    tm, _ = measured(tab, ncase, point, col)
    return mean_window(tm, at_times(case_or_meas, point, c, tm))


def arrival(case, point, hmin=0.005):
    """計算で点の水深が初めて hmin 以上になる時刻 (s)"""
    t, h = probe_series(case)[point][:2]
    k = np.nonzero(h >= hmin)[0]
    return t[k[0]] if len(k) else np.nan


# ---------------------------------------------------------------- 数表
def tables():
    print("Coarse grids (10 cm, 25 cm) represent the houses as porosity; hd x2 = house drag coefficient cd 2.0 "
          "(default 1.0)\n")
    print("== Front outlines (tip on the gate axis x, southern extent y, flooded area on the platform, side width). "
          f"Model: h >= dd of the case ({H_FRONT * 1000:g} mm; {mi.DD_FINE} m for dd 1e-5 m)")
    variants = (("base", ""), ("fv 1", "_fv1"), ("0.5 cm", "_dx05"), ("dd 1e-5 m", "_dd5"), ("10 cm", "_dx10"),
                ("25 cm", "_dx25"), ("10 cm hd x2", "_dx10_dg2"), ("25 cm hd x2", "_dx25_dg2"))
    print("case  t (s) | measured tip / south / area / side | " + " | ".join(
        f"{lab}: tip / south / area / side" for lab, _ in variants))
    for ncase in (1, 2):
        base = CASE_OF[ncase]
        for t in FRONT_T:
            mt = outline_metrics(outline(ncase, t))
            row = f"{ncase}     {t:.2f}  | {mt[0]:.2f} / {mt[1]:.2f} / {mt[2]:.2f} / {mt[3]:.2f}"
            for _, suf in variants:
                c = base + suf
                if finished(c):
                    m = front_metrics(c, t)
                    row += f" | {m[0]:.2f} / {m[1]:.2f} / {m[2]:.2f} / {m[3]:.2f}"
                else:
                    row += " | -"
            print(row)
    print()
    print("== Arrival time at the points (first time h >= 5 mm, s). Measured: first reading in data_shigeeda/depth.csv")
    for ncase in (1, 2):
        base = CASE_OF[ncase]
        print(f"case {ncase}: " + "; ".join(
            f"{p} meas {measured(DEP, ncase, p, 'h_m')[0][0]:.2f}" + "".join(
                f" / {lab} {arrival(base + suf, p):.2f}" for lab, suf in variants if finished(base + suf))
            for p in mi.POINTS))
    print()
    cases = [c for c in ("noveg", "veg", "veg_cd1", "veg_x2", "noveg_fv1", "veg_fv1", "noveg_dx05", "veg_dx05",
                         "noveg_dd5", "veg_dd5", "noveg_dx10", "veg_dx10", "noveg_dx25", "veg_dx25", "noveg_dx10_dg2",
                         "veg_dx10_dg2", "noveg_dx25_dg2", "veg_dx25_dg2") if finished(c)]
    for title, window, sel in (("whole run (0-30 s; 0-10 s for the 0.5 cm grid and dd 1e-5 m)", None, cases),
                               ("2-30 s", (2.0, 30.0), [c for c in cases if mi.end_time(*mi.parse_case(c)[1:]) >= 30]),
                               ("2-10 s (all cases)", (2.0, 10.0), cases)):
        print(f"== Depth and velocity at the points: RMSE / bias (model - measured) at the measured times, {title}")
        for kind, unit in (("h", "mm"), ("u", "m/s"), ("v", "m/s")):
            fac = 1000.0 if kind == "h" else 1.0
            fmt = "{:.1f}" if kind == "h" else "{:.2f}"
            pts = list(mi.POINTS if kind == "h" else POINTS_UV) + ["all"]
            print(f"-- {kind} ({unit})  " + "  ".join(f"{p:>13s}" for p in pts))
            for c in sel:
                ncase = 2 if c.startswith("veg") else 1
                e = errors(c, kind, ncase, window)
                print(f"{c:14s}  " + "  ".join(f"{(fmt + ' / ' + fmt).format(e[p][0] * fac, e[p][1] * fac):>13s}"
                                              for p in pts))
        print()
    print(f"== Forest effect: Case 2 - Case 1 (point values: mean over the measured times {EFFECT_T[0]:g}-{EFFECT_T[1]:g} s)")
    pairs = [("base", "veg", "noveg"), ("C_D = 1.0", "veg_cd1", "noveg"), ("C_D a x2", "veg_x2", "noveg"),
             ("fv 1", "veg_fv1", "noveg_fv1"), ("0.5 cm", "veg_dx05", "noveg_dx05"),
             ("dd 1e-5 m", "veg_dd5", "noveg_dd5"), ("10 cm", "veg_dx10", "noveg_dx10"),
             ("25 cm", "veg_dx25", "noveg_dx25"), ("10 cm hd x2", "veg_dx10_dg2", "noveg_dx10_dg2"),
             ("25 cm hd x2", "veg_dx25_dg2", "noveg_dx25_dg2")]
    items = [("tip 1.25 s (m)", "front", 0, 1.25), ("south 1.25 s (m)", "front", 1, 1.25),
             ("area 1.25 s (m2)", "front", 2, 1.25), ("side 1.25 s (m)", "front", 3, 1.25),
             ("side 1.50 s (m)", "front", 3, 1.50), ("h_a (mm)", "pt", "a", "h"), ("u_a (m/s)", "pt", "a", "u"),
             ("v_c (m/s)", "pt", "c", "v"), ("v_e (m/s)", "pt", "e", "v"), ("h_b (mm)", "pt", "b", "h")]
    head = "item               measured (C1 / C2 / diff)"
    print(head + "".join(f" | {lab}" for lab, _, _ in pairs))
    for name, kind, a, b in items:
        if kind == "front":
            m1, m2 = outline_metrics(outline(1, b))[a], outline_metrics(outline(2, b))[a]
        else:
            m1, m2 = point_mean(("meas", 1), a, b), point_mean(("meas", 2), a, b)
        fac = 1000.0 if (kind == "pt" and b == "h") else 1.0
        row = f"{name:18s} {m1 * fac:.3f} / {m2 * fac:.3f} / {(m2 - m1) * fac:+.3f}"
        for _, c2, c1 in pairs:
            if not (finished(c1) and finished(c2)):
                row += " | -"
                continue
            if kind == "front":
                v1, v2 = front_metrics(c1, b)[a], front_metrics(c2, b)[a]
            else:
                v1, v2 = point_mean(c1, a, b), point_mean(c2, a, b)
            row += f" | {v1 * fac:.3f} / {v2 * fac:.3f} / {(v2 - v1) * fac:+.3f}"
        print(row)


# ---------------------------------------------------------------- 図
def draw_layout(ax, forest=True, points=True, labels=False):
    """台・家屋・樹林の範囲・隔壁とゲート・計測点を描く(論文の座標 m)"""
    ax.add_patch(Rectangle((mi.X_PART, mi.Y_PLAT[0]), mi.X_PLAT - mi.X_PART, mi.Y_PLAT[1] - mi.Y_PLAT[0],
                           fc="none", ec=C_WALL, lw=0.6, zorder=1))
    for y0, y1 in ((mi.GATE, mi.Y_RES[1]), (mi.Y_RES[0], -mi.GATE)):
        ax.add_patch(Rectangle((0.0, y0), mi.X_PART, y1 - y0, fc=C_WALL, ec="none", zorder=4))
    for x0 in mi.HOUSE_X:
        for y0 in mi.HOUSE_Y:
            ax.add_patch(Rectangle((x0, y0 - mi.HOUSE_W / 2), mi.HOUSE_W, mi.HOUSE_W, fc=C_HOUSE, ec="none",
                                   zorder=4))
    if forest:
        half = mi.S_CYL * math.sqrt(3.0) / 4.0
        ax.add_patch(Rectangle((mi.X_PART, -mi.CYL_Y - mi.S_CYL / 2), mi.CYL_X[-1] + half - mi.X_PART,
                               2 * mi.CYL_Y + mi.S_CYL, fc="none", ec=C_FOREST, lw=0.6, hatch="////", zorder=2))
    if points:
        for p, (x, y) in mi.POINTS.items():
            ax.plot(x, y, "o", ms=3.0, mfc="white", mec=C_MEAS, mew=0.8, zorder=6)
            if labels:
                ax.annotate(p, (x, y), xytext=(3, 3), textcoords="offset points", fontsize=8, zorder=6)


def fig_setup():
    fig, ax = plt.subplots(figsize=(7.4, 4.9))
    ax.add_patch(Rectangle((mi.X_RES, mi.Y_RES[0]), -mi.X_RES, mi.Y_RES[1] - mi.Y_RES[0], fc=C_WATER, ec=C_WALL,
                           lw=0.8))
    ax.add_patch(Rectangle((mi.X_PART, mi.Y_PLAT[0]), mi.X_PLAT - mi.X_PART, mi.Y_PLAT[1] - mi.Y_PLAT[0],
                           fc=C_PLAT, ec="none"))
    ax.add_patch(Rectangle((mi.X_PART, mi.Y_RES[0]), mi.X_PLAT + 0.20 - mi.X_PART, mi.Y_RES[1] - mi.Y_RES[0],
                           fc="none", ec=C_WALL, lw=0.8))
    draw_layout(ax, labels=True)
    half = mi.S_CYL * math.sqrt(3.0) / 4.0
    for k, x in enumerate(mi.CYL_X):
        ny_ = int(round(mi.CYL_Y / mi.S_CYL)) * 2 + (1 if k % 2 == 0 else 0)
        ys = np.linspace(-mi.CYL_Y, mi.CYL_Y, ny_) if k % 2 == 0 else \
            np.linspace(-mi.CYL_Y + mi.S_CYL / 2, mi.CYL_Y - mi.S_CYL / 2, ny_)
        ax.plot(np.full(ny_, x), ys, ".", ms=2.2, color=C_FOREST, zorder=5)
    ax.plot([mi.X_PART, mi.X_PLAT, mi.X_PLAT, mi.X_PART], [mi.Y_PLAT[1], mi.Y_PLAT[1], mi.Y_PLAT[0], mi.Y_PLAT[0]],
            color=C_WALL, lw=1.6, ls=(0, (4, 2)), zorder=3)
    ax.annotate(L("段落ち(台の縁)", "drop at the platform edge"), (2.0, mi.Y_PLAT[0]), xytext=(1.7, -1.75),
                arrowprops=dict(arrowstyle="-", lw=0.6, color=C_MEAS), fontsize=8)
    ax.text(-0.97, -0.75, L("貯水槽\n水深 0.2 m\n1.93 m × 2.98 m", "reservoir\ndepth 0.2 m\n1.93 m × 2.98 m"),
            ha="center", va="center", fontsize=9)
    ax.text(1.48, -1.45, L("氾濫部の台(乾いた水平な床)\n2.79 m × 2.60 m", "platform of the flood area\n(dry, horizontal)\n"
                           "2.79 m × 2.60 m"), ha="center", fontsize=9)
    ax.annotate(L("隔壁とゲート(幅 0.5 m)", "partition and gate (0.5 m wide)"), (0.05, -0.25), xytext=(-1.75, -1.55),
                arrowprops=dict(arrowstyle="-", lw=0.6, color=C_MEAS), fontsize=8)
    ax.annotate(L("水害防備林(円柱 42 本)", "forest (42 cylinders)"), (0.25, 0.45), xytext=(-0.9, 0.92),
                arrowprops=dict(arrowstyle="-", lw=0.6, color=C_FOREST), fontsize=8, color=C_FOREST)
    ax.annotate(L("家屋 10 棟(一辺 0.06 m)", "10 houses (0.06 m square)"), (1.14, 0.30), xytext=(1.45, 0.92),
                arrowprops=dict(arrowstyle="-", lw=0.6, color=C_MEAS), fontsize=8)
    ax.text(0.585, -2.45, L("○ 計測点 a〜e", "○ measuring points a-e"), fontsize=8)
    ax.set_xlim(-2.05, 3.2)
    ax.set_ylim(-2.55, 1.15)
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.grid(lw=0.3, color="#cccccc")
    savefig(fig, "setup.svg")


def model_contour(ax, case, t, **kw):
    """計算の氾濫域の縁(水深 h_front の等値線)。氾濫域に囲まれた家屋は氾濫域として描き、家屋を囲む線を出さない"""
    nx, ny, dx, xc, yc, plat, _ = grid(case)
    h = np.where(plat, read_map(case, "H", t), 0.0)
    hf = h_front(case)
    h[wet_field(case, t)[1]] = 2.0 * hf
    return ax.contour(xc, yc, h, levels=[hf], **kw)


def fig_fronts():
    fig, axs = plt.subplots(2, 3, figsize=(10.5, 5.6), sharex=True, sharey=True)
    for r, ncase in enumerate((1, 2)):
        base = CASE_OF[ncase]
        col = C_NOVEG if ncase == 1 else C_VEG
        for c, t in enumerate(FRONT_T):
            ax = axs[r, c]
            draw_layout(ax, forest=(ncase == 2), points=False)
            p = outline(ncase, t)
            ax.plot(p[:, 0], p[:, 1], color=C_MEAS, lw=1.4, zorder=5)
            if finished(base):
                model_contour(ax, base, t, colors=[col], linewidths=1.4, zorder=5)
            if finished(base + "_fv1"):
                model_contour(ax, base + "_fv1", t, colors=[col], linewidths=1.1, linestyles="--", zorder=5)
            if finished(base + "_dd5"):
                model_contour(ax, base + "_dd5", t, colors=[col], linewidths=1.1, linestyles=":", zorder=5)
            ax.set_xlim(-0.05, 3.0)
            ax.set_ylim(-2.1, 0.62)
            ax.set_aspect("equal")
            ax.grid(lw=0.3, color="#dddddd")
            ax.set_title(f"{CASE_LABEL[ncase]}  t = {t:.2f} s", fontsize=8.5)
            if r == 1:
                ax.set_xlabel("x (m)")
            if c == 0:
                ax.set_ylabel("y (m)")
    hs = [plt.Line2D([], [], color=C_MEAS, lw=1.4), plt.Line2D([], [], color=C_NOVEG, lw=1.4),
          plt.Line2D([], [], color=C_VEG, lw=1.4), plt.Line2D([], [], color="#666666", lw=1.1, ls="--"),
          plt.Line2D([], [], color="#666666", lw=1.1, ls=":")]
    fig.legend(hs, [L("計測(論文の図 3)", "measured (Fig. 3 of the paper)"), L("計算 Case 1", "model Case 1"),
                    L("計算 Case 2", "model Case 2"), L("計算 f_front_velocity = 1(破線)", "model, f_front_velocity = 1 (dashed)"),
                    L(f"計算 dd = {mi.DD_FINE} m(点線)", f"model, dd = {mi.DD_FINE} m (dotted)")],
               loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.02))
    fig.text(0.5, 0.955, L(f"計算の氾濫域は水深が移動限界水深 dd 以上(既定 {H_FRONT * 1000:g} mm、点線は {mi.DD_FINE} m)",
                           f"model: depth of the threshold depth of movement dd or more (default {H_FRONT * 1000:g} mm; "
                           f"{mi.DD_FINE} m for the dotted lines)"),
             ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    savefig(fig, "fronts.webp")


def fig_depth():
    fig, axs = plt.subplots(5, 2, figsize=(9.0, 9.2), sharex=True)
    for c, ncase in enumerate((1, 2)):
        base = CASE_OF[ncase]
        col = C_NOVEG if ncase == 1 else C_VEG
        for r, p in enumerate(mi.POINTS):
            ax = axs[r, c]
            if finished(base):
                s = probe_series(base)[p]
                ax.plot(s[0], s[1] * 100, color=col, lw=1.2, label=L("計算", "model"))
            tm, hm = measured(DEP, ncase, p, "h_m")
            rd = (DEP["case"] == ncase) & (DEP["point"] == p)
            ov = DEP["read"][rd][np.argsort(DEP["t_s"][rd])] == "overlap"
            ax.plot(tm[~ov], hm[~ov] * 100, "o", ms=3.4, mfc=C_MEAS, mec=C_MEAS, label=L("計測", "measured"))
            ax.plot(tm[ov], hm[ov] * 100, "o", ms=3.4, mfc="white", mec=C_MEAS, mew=0.8,
                    label=L("計測(重なった印を 1 つずつ読んだ)", "measured (overlapping marks read one by one)"))
            ax.set_xlim(0, 30.5)
            ax.set_ylim(0, 8)
            ax.grid(lw=0.3, color="#dddddd")
            ax.text(0.98, 0.92, L(f"点 {p}", f"point {p}"), transform=ax.transAxes, ha="right", va="top")
            if c == 0:
                ax.set_ylabel(L("水深 (cm)", "depth (cm)"))
            if r == 0:
                ax.set_title(CASE_LABEL[ncase])
        axs[-1, c].set_xlabel(L("ゲートを開けてからの時間 (s)", "time after the gate opens (s)"))
    axs[0, 1].legend(loc="center right", fontsize=7.5, frameon=False)
    fig.tight_layout()
    savefig(fig, "depth.svg")


def fig_velocity():
    fig, axs = plt.subplots(4, 2, figsize=(9.0, 7.6), sharex=True)
    for c, ncase in enumerate((1, 2)):
        base = CASE_OF[ncase]
        col = C_NOVEG if ncase == 1 else C_VEG
        for r, p in enumerate(POINTS_UV):
            ax = axs[r, c]
            ax.axhline(0, color="#999999", lw=0.5)
            if finished(base):
                s = probe_series(base)[p]
                wet = s[1] >= h_front(base)
                ax.plot(s[0], np.where(wet, s[2], np.nan), color=col, lw=1.2)
                ax.plot(s[0], np.where(wet, s[3], np.nan), color=col, lw=1.0, ls="--")
            tm, um = measured(VEL, ncase, p, "u_ms")
            _, vm = measured(VEL, ncase, p, "v_ms")
            ax.plot(tm, um, "o", ms=3.4, mfc=C_MEAS, mec=C_MEAS)
            ax.plot(tm, vm, "s", ms=3.2, mfc="white", mec=C_MEAS, mew=0.8)
            ax.set_xlim(0, 30.5)
            ax.set_ylim(-1.6, 2.0)
            ax.grid(lw=0.3, color="#dddddd")
            ax.text(0.98, 0.92, L(f"点 {p}", f"point {p}"), transform=ax.transAxes, ha="right", va="top")
            if c == 0:
                ax.set_ylabel(L("流速 (m/s)", "velocity (m/s)"))
            if r == 0:
                ax.set_title(CASE_LABEL[ncase])
        axs[-1, c].set_xlabel(L("ゲートを開けてからの時間 (s)", "time after the gate opens (s)"))
    hs = [plt.Line2D([], [], color="#666666", lw=1.2), plt.Line2D([], [], color="#666666", lw=1.0, ls="--"),
          plt.Line2D([], [], ls="none", marker="o", ms=3.4, mfc=C_MEAS, mec=C_MEAS),
          plt.Line2D([], [], ls="none", marker="s", ms=3.2, mfc="white", mec=C_MEAS)]
    fig.legend(hs, [L("計算 u(x 向き)", "model u (x)"), L("計算 v(y 向き)", "model v (y)"),
                    L("計測 u", "measured u"), L("計測 v", "measured v")], loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    savefig(fig, "velocity.svg")


def fig_map():
    cases = [c for c in ("noveg", "veg") if finished(c)]
    if len(cases) < 2:
        return
    fig, axs = plt.subplots(1, 3, figsize=(11.5, 4.0))
    nx, ny, dx, xc, yc, plat, _ = grid("veg")
    vv = {}
    for ax, c in zip(axs[:2], cases):
        h = read_map(c, "H", MAP_T)
        u, v = read_map(c, "u", MAP_T), read_map(c, "v", MAP_T)
        wet = (h >= h_front(c)) & plat
        vv[c] = np.where(wet, np.hypot(u, v), np.nan)
        im = ax.pcolormesh(xc, yc, np.where(wet, h * 100, np.nan), cmap="Blues", vmin=0, vmax=6,
                           shading="nearest", rasterized=True)
        st = 12
        X, Y = np.meshgrid(xc[::st], yc[::st])
        m = ((h >= 0.005) & plat)[::st, ::st]
        ax.quiver(X[m], Y[m], u[::st, ::st][m], v[::st, ::st][m], scale=40, width=0.0025, color=C_MEAS)
        draw_layout(ax, forest=(c == "veg"), points=False)
        ax.set_title(NAME[c] + f"  t = {MAP_T:g} s", fontsize=8.5)
        fig.colorbar(im, ax=ax, shrink=0.8, label=L("水深 (cm)", "depth (cm)"))
    d = vv["veg"] - vv["noveg"]
    im = axs[2].pcolormesh(xc, yc, d, cmap="RdBu_r", norm=TwoSlopeNorm(0.0, -0.6, 0.6), shading="nearest",
                           rasterized=True)
    draw_layout(axs[2], points=True, labels=True)
    axs[2].set_title(L("流速の大きさの差(Case 2 − Case 1)", "difference of speed (Case 2 - Case 1)"), fontsize=8.5)
    fig.colorbar(im, ax=axs[2], shrink=0.8, label="m/s")
    for ax in axs:
        ax.set_xlim(-0.05, 2.95)
        ax.set_ylim(-2.1, 0.62)
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)")
    axs[0].set_ylabel("y (m)")
    fig.tight_layout()
    savefig(fig, "map.webp")


def tip_series(case, tmax=2.0):
    """0.25 s おきの中心線の先端 (t, x)"""
    ts = np.arange(0.25, tmax + 1e-9, 0.25)
    return ts, np.array([front_metrics(case, t)[0] for t in ts])


def fig_sens():
    sets = [(L("抗力", "drag"), [("noveg", C_NOVEG, "-"), ("veg", C_VEG, "-"), ("veg_cd1", C_SENS[0], "-"),
                                 ("veg_x2", C_SENS[1], "-")]),
            (L("前縁の流速と格子", "front velocity and grid"),
             [("noveg", C_NOVEG, "-"), ("veg", C_VEG, "-"), ("noveg_fv1", C_NOVEG, "--"), ("veg_fv1", C_VEG, "--"),
              ("noveg_dx05", C_NOVEG, ":"), ("veg_dx05", C_VEG, ":")]),
            (L("移動限界水深 dd", "threshold depth of movement dd"),
             [("noveg", C_NOVEG, "-"), ("veg", C_VEG, "-"), ("noveg_dd5", C_NOVEG, "--"), ("veg_dd5", C_VEG, "--")]),
            (L("粗い格子(家屋は空隙率)", "coarse grids (houses as porosity)"),
             [("noveg", C_NOVEG, "-"), ("veg", C_VEG, "-"), ("noveg_dx10", C_NOVEG, "--"), ("veg_dx10", C_VEG, "--"),
              ("noveg_dx25", C_NOVEG, ":"), ("veg_dx25", C_VEG, ":")])]
    fig, axs = plt.subplots(3, 4, figsize=(15.0, 7.6), sharey="row")
    for c, (title, members) in enumerate(sets):
        members = [m for m in members if finished(m[0])]
        for case, col, ls in members:
            t, x = tip_series(case)
            axs[0, c].plot(t, x, color=col, ls=ls, lw=1.2, marker=".", ms=3, label=NAME[case])
            s = probe_series(case)["a"]
            axs[1, c].plot(s[0], s[1] * 100, color=col, ls=ls, lw=1.1)
            axs[2, c].plot(s[0], np.where(s[1] >= h_front(case), s[2], np.nan), color=col, ls=ls, lw=1.1)
        for ncase, mk in ((1, "o"), (2, "s")):
            mf = "white" if ncase == 1 else C_MEAS
            xs = [outline_metrics(outline(ncase, t))[0] for t in FRONT_T]
            axs[0, c].plot(FRONT_T, xs, mk, ms=4, mfc=mf, mec=C_MEAS, ls="none")
            tm, hm = measured(DEP, ncase, "a", "h_m")
            axs[1, c].plot(tm, hm * 100, mk, ms=3.4, mfc=mf, mec=C_MEAS, ls="none")
            tm, um = measured(VEL, ncase, "a", "u_ms")
            axs[2, c].plot(tm, um, mk, ms=3.4, mfc=mf, mec=C_MEAS, ls="none")
        axs[0, c].set_title(title)
        axs[0, c].set_xlim(0, 2.05)
        axs[0, c].set_xticks(np.arange(0.0, 2.01, 0.5))
        axs[0, c].set_ylim(0, 3.0)
        axs[0, c].set_xlabel(L("時間 (s)", "time (s)"))
        axs[1, c].set_ylim(0, 8)
        axs[2, c].set_ylim(0, 2.0)
        for r in (1, 2):
            axs[r, c].set_xlim(0, 10.2)
        axs[2, c].set_xlabel(L("ゲートを開けてからの時間 (s)", "time after the gate opens (s)"))
        for r in range(3):
            axs[r, c].grid(lw=0.3, color="#dddddd")
        axs[0, c].legend(fontsize=7, frameon=False, loc="upper left")
    axs[0, 0].set_ylabel(L("中心線の先端 x (m)", "front tip on the axis x (m)"))
    axs[1, 0].set_ylabel(L("点 a の水深 (cm)", "depth at a (cm)"))
    axs[2, 0].set_ylabel(L("点 a の u (m/s)", "u at a (m/s)"))
    axs[0, -1].text(0.98, 0.04, L("○ 計測 Case 1  ■ 計測 Case 2", "○ measured Case 1  ■ measured Case 2"),
                    transform=axs[0, -1].transAxes, ha="right", fontsize=7.5)
    fig.tight_layout()
    savefig(fig, "sens.svg")


def fig_coarse():
    """粗い格子(家屋は空隙率と寸法)と格子 1 cm の水深の分布(t = COARSE_T。水深 h_front 以上のセル)と計測の輪郭"""
    grids = [("", L("格子 1 cm(家屋は穴)", "1 cm grid (houses as holes)")),
             ("_dx10", L("格子 10 cm(家屋は空隙率)", "10 cm grid (houses as porosity)")),
             ("_dx25", L("格子 25 cm(家屋は空隙率)", "25 cm grid (houses as porosity)"))]
    if not all(finished(CASE_OF[n] + suf) for n in (1, 2) for suf, _ in grids):
        return
    fig, axs = plt.subplots(2, 3, figsize=(11.5, 5.6), sharex=True, sharey=True, constrained_layout=True)
    for r, ncase in enumerate((1, 2)):
        for c, (suf, title) in enumerate(grids):
            case = CASE_OF[ncase] + suf
            ax = axs[r, c]
            nx, ny, dx, xc, yc, plat, ddir = grid(case)
            h = read_map(case, "H", COARSE_T)
            wet = (h >= h_front(case)) & plat
            im = ax.pcolormesh(xc, yc, np.where(wet, h * 100, np.nan), cmap="Blues", vmin=0, vmax=6,
                               shading="nearest", rasterized=True)
            if mi.coarse(dx):                      # セルの境界(台の上)と、家屋の空隙率のあるセル
                xb = mi.X_PART + dx * np.arange(int(round((mi.X_PLAT - mi.X_PART) / dx)) + 1)
                yb = np.arange(-mi.GATE, mi.Y_PLAT[0] - dx / 2, -dx)[::-1]
                yb = np.concatenate([yb, np.arange(-mi.GATE + dx, mi.Y_PLAT[1] + dx / 2, dx)])
                yb = yb[(yb > mi.Y_PLAT[0] - dx / 2) & (yb < mi.Y_PLAT[1] + dx / 2)]
                ax.vlines(xb, yb[0], yb[-1], color="#bbbbbb", lw=0.3, zorder=2)
                ax.hlines(yb, xb[0], xb[-1], color="#bbbbbb", lw=0.3, zorder=2)
                gv = np.loadtxt(os.path.join(ddir, "gv.txt"))[::-1]
                for j, i in zip(*np.nonzero(gv < 1.0 - 1e-9)):
                    ax.add_patch(Rectangle((xc[i] - dx / 2, yc[j] - dx / 2), dx, dx, fc="none", ec=C_WALL, lw=0.9,
                                           ls=(0, (2, 1.5)), zorder=5))
            draw_layout(ax, forest=(ncase == 2), points=False)
            p = outline(ncase, COARSE_T)
            ax.plot(p[:, 0], p[:, 1], color=C_MEAS, lw=1.3, zorder=6)
            ax.set_xlim(-0.05, 3.0)
            ax.set_ylim(-2.1, 0.62)
            ax.set_aspect("equal")
            ax.set_title(f"{CASE_LABEL[ncase]}  {title}", fontsize=8)
            if r == 1:
                ax.set_xlabel("x (m)")
            if c == 0:
                ax.set_ylabel("y (m)")
    fig.colorbar(im, ax=axs, shrink=0.6, label=L("水深 (cm)", "depth (cm)"))
    hs = [plt.Line2D([], [], color=C_MEAS, lw=1.3),
          Rectangle((0, 0), 1, 1, fc="none", ec=C_WALL, lw=0.9, ls=(0, (2, 1.5))),
          Rectangle((0, 0), 1, 1, fc=C_HOUSE, ec="none")]
    fig.legend(hs, [L(f"計測の輪郭(論文の図 3。t = {COARSE_T:.2f} s)", f"measured outline (Fig. 3 of the paper, "
                      f"t = {COARSE_T:.2f} s)"),
                    L("空隙率で家屋を表すセル", "cells with house porosity"), L("家屋(実験)", "houses (experiment)")],
               loc="outside lower center", ncol=3, frameon=False)
    fig.suptitle(L(f"t = {COARSE_T:.2f} s の水深(水深 {H_FRONT * 1000:g} mm 以上のセル)",
                   f"depth at t = {COARSE_T:.2f} s (cells of {H_FRONT * 1000:g} mm or more)"), fontsize=9)
    savefig(fig, "coarse.webp")


def main():
    tables()
    fig_setup()
    if finished("veg") or finished("noveg"):
        fig_fronts()
        fig_depth()
        fig_velocity()
        fig_map()
        fig_sens()
        fig_coarse()


if __name__ == "__main__":
    main()
