#!/usr/bin/env python3
"""tsunami_mangrove: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg        水槽の配置(平面・断面・林と建物のまわり)と、樹木の模型 1 本の前面の幅の高さ分布
  offshore.svg     西の枠に与えた水位(wg1〜wg3 の平均)と、斜面の途中の wg8・wg9 の水位(計測と計算)
  gauges_erf1.webp・gauges_erf2.webp・gauges_erf3.webp
                   林の前(USWG1)・林の背後(USWG5)・建物の間(USWG7)の水深と、林の背後(ADV5)・建物の間(ADV7)の
                   岸沖方向の流速(計測と計算。列は樹林なし・4 列・8 列)
  force.svg        6 分力計の箱の岸沖方向の力(計測と、計算の箱の前後の水深から見積もった静水圧の差)
  peaks.svg        第 1 波の最大(USWG5 の水深・箱の力)と、樹林なしからの減少率(計測・論文の表・計算)
  maps.webp        最大水深・最大流速の分布(ERF2。樹林なし・8 列と、その差)
  sens.svg         感度(ERF2): 林の C_D·a 1/2・2 倍、根の前面の面積の下限、棚の高さ 1.00 m、格子 10 cm

指標の定義(数表と README):
  沖の波    斜面の途中の WG8・WG9 の平均の水位(計算は静水深を引いた水位)の、15〜30 秒の最大と 15〜60 秒の RMSE
  第 1 波   記録の始まりから 20〜40 秒(段波が林と建物に着いて引くまで。次の波は 43 秒ごろから)。論文の表 5・表 6 の
            最大は第 1 波の値
  水深      計算は計測点を囲む 4 つのセル中心のプローブの双 1 次補間(input_dx<格子>/probes.csv の重み)。計測は超音波
            水位計の値(乾いた地面の上で 0 に合わせてあるので水深)
  流速      岸沖方向の u(岸向きが正)。計測の 0 は計測なし(流速計が水面から出ている間と、信号が途切れた間)として除く
  力        計算は箱の前面・背面に接するセル(沿岸方向に箱の幅の数)の水深から、静水圧の差 ρ g Δy Σ (h_前² − h_背²)/2
            (ρ = 1000 kg/m³、g = 9.8 m/s²、Δy = 格子の幅)。計測は 6 分力計の Fx
  減少率    PD = (樹林なし − 樹林あり) / 樹林なし × 100 %(論文の percent difference)。負は増加
  RMSE      25〜55 秒の二乗平均平方根誤差(計測の時刻の値。計測なしの時刻は除く)
  立ち上がり 20 秒より後で水深が 5 mm、箱の力が 3 N を初めて超える時刻(段波の着いた時刻の目安)
計測は data_tomiczek/ の値(0.1 秒の中心移動平均を 0.05 秒ごとに抜き出したもの)で、最大は 100 Hz の記録から求めた
論文の表の値より少し小さい(とがった力の頂点ほど差が大きい)。終わった計算の結果ディレクトリだけを扱う(H9999 がない
ものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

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


def L(ja, en):
    return en if EN else ja


# 色: 計測 = 黒、ENCflow の基準のケース = 青、感度のケース = 橙・水色・黄・桃・緑(この順)
C_MEAS, C_MODEL, C_PAPER = "#191919", "#257de0", "#8c8c8c"
C_SENS = {"cd05": "#f47230", "cd2": "#00b894", "vert": "#f2a600", "zp100": "#ee7fac", "dx10": "#008a17"}
C_TREE_M4, C_TREE_M8 = "#0b6b2a", "#7cc68d"       # 林の図: 4 列の木(陸側)と 8 列でだけ足す木
CFG_NAME = {"m0": L("樹林なし", "no forest"), "m4": L("4 列 50 本", "4 rows, 50 trees"),
            "m8": L("8 列 100 本", "8 rows, 100 trees")}
SENS_NAME = {"cd05": L("C_D·a 1/2", "C_D·a x1/2"), "cd2": L("C_D·a 2 倍", "C_D·a x2"),
             "vert": L("根の前面の下限", "lower-bound root area"), "zp100": L("棚 1.00 m", "platform 1.00 m"),
             "dx10": L("格子 10 cm", "10 cm grid")}
WAVE_NAME = {"erf1": "ERF1", "erf2": "ERF2", "erf3": "ERF3"}
RHO, G = 1000.0, 9.8            # 水の密度、重力加速度(ENCflow の既定 gg)
T_FIRST = (20.0, 40.0)          # 第 1 波の窓 (s)
T_RMSE = (25.0, 55.0)           # RMSE の窓 (s)
T_OFFSHORE = (15.0, 60.0)       # 斜面の途中の WG8・WG9 の RMSE の窓 (s)
T_PLOT = (20.0, 60.0)           # 時系列の図の範囲 (s)
T_SENS = (27.0, 45.0)           # 感度の図の範囲 (s)
ONSET_H, ONSET_F = 0.005, 3.0   # 立ち上がりの時刻の閾値: 水深 (m) と箱の力 (N)
FORCE_YLIM = {"erf1": (-10.0, 80.0), "erf2": (-15.0, 150.0), "erf3": (-30.0, 300.0)}   # 力の図の縦軸 (N)
# 論文の表 5(USWG5 の第 1 波の最大 m と減少率 %)・表 6(6 分力計の Fx の最大 N と減少率 %)
PAPER_H5 = {"erf1": 0.09, "erf2": 0.11, "erf3": 0.12}
PAPER_H5_PD = {("m4", "erf1"): -83, ("m4", "erf2"): -100, ("m4", "erf3"): -128,
               ("m8", "erf1"): -65, ("m8", "erf2"): -66, ("m8", "erf3"): -95}
PAPER_FX = {"erf1": 47.1, "erf2": 110.0, "erf3": 174.9}
PAPER_FX_PD = {("m4", "erf1"): 23, ("m4", "erf2"): 43, ("m4", "erf3"): 22,
               ("m8", "erf1"): 44, ("m8", "erf2"): 57, ("m8", "erf3"): 46}
# 使わない計測の記録: USWG1 は m4_erf2 で波の前から −0.28〜+0.08 m を行き来して −0.56 m まで下がり、m8_erf1 で乾いた
# 地面の上で +3〜+10 cm を示す(ほかの試行の乾いた地面の上の値は ±2 mm)
BAD_RECORDS = {("m4_erf2", "uswg1"), ("m8_erf1", "uswg1")}


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 読み込み
def result_dir(case):
    return os.path.join(HERE, f"result_{case}")


def finished(case):
    return os.path.isfile(os.path.join(result_dir(case), "H9999.bil"))


def grid(case):
    """(nx, ny, dx, 入力のフォルダ, 西の枠の x)"""
    _, _, dx, _ = mi.parse_case(case)
    x_west, nx, ny, _, _ = mi.geometry(dx)
    return nx, ny, dx, os.path.join(HERE, "input_" + mi.grid_tag(dx)), x_west


def read_bil(case, name):
    nx, ny, _, _, _ = grid(case)
    a = np.fromfile(os.path.join(result_dir(case), name + ".bil"), dtype="<f4").reshape(ny, nx)
    return a[::-1].astype(float)        # 行 0 が y = −5 m の側


def read_mask(case):
    _, _, _, ddir, _ = grid(case)
    return np.loadtxt(os.path.join(ddir, "mask.txt"))[::-1] > 0


_PROBES = {}


def probe_series(case):
    """計測点ごとの時系列 {名前: {t, h, eta, u}}: プローブを probes.csv の重みで平均する(front・back は 1 つずつ)"""
    if case in _PROBES:
        return _PROBES[case]
    _, _, _, ddir, _ = grid(case)
    rows = []
    with open(os.path.join(ddir, "probes.csv")) as f:
        for ln in f:
            if ln.startswith("#") or ln.startswith("no,"):
                continue
            n, g, w, _, _ = ln.strip().split(",")
            rows.append((int(n), g, float(w)))
    out = {}
    for n, g, w in rows:
        a = np.loadtxt(os.path.join(result_dir(case), "probes", f"probe{n:04d}.csv"), delimiter=",", comments="#")
        t = np.round(a[:, 1] * 60.0, 4)
        if g not in out:
            out[g] = {"t": t, "h": w * a[:, 3], "eta": w * (a[:, 2] + a[:, 3]), "u": w * a[:, 4]}
        else:
            for k, col in (("h", a[:, 3]), ("eta", a[:, 2] + a[:, 3]), ("u", a[:, 4])):
                out[g][k] = out[g][k] + w * col
    _PROBES[case] = out
    return out


def model_force(case):
    """箱の前後の水深から見積もった岸沖方向の力 (t, F N)"""
    p = probe_series(case)
    _, _, dx, _, _ = grid(case)
    k, f = 1, 0.0
    while f"front{k}" in p:
        f = f + 0.5 * RHO * G * dx * (p[f"front{k}"]["h"] ** 2 - p[f"back{k}"]["h"] ** 2)
        k += 1
    return p["front1"]["t"], f


_MEAS = {}


def meas(trial):
    """計測の時系列(data_tomiczek/<試行>.csv.gz)。流速の 0 と BAD_RECORDS の記録は計測なし(nan)にする"""
    if trial not in _MEAS:
        d = mi.read_csv(os.path.join(mi.DATA, trial + ".csv.gz"))
        for k in list(d):
            if k[0] in "uv" and k[1:].isdigit():
                d[k] = np.where(d[k] == 0.0, np.nan, d[k])
            if (trial, k) in BAD_RECORDS:
                d[k] = np.full(len(d[k]), np.nan)
        _MEAS[trial] = d
    return _MEAS[trial]


def swl(trial):
    tr = mi.read_csv(os.path.join(mi.DATA, "trials.csv"))
    return float(tr["swl"][tr["name"].index(trial)])


def trial_of(case):
    cfg, wave, _, _ = mi.parse_case(case)
    return f"{cfg}_{wave}"


def peak(t, v, win=T_FIRST):
    s = (t >= win[0] - 1e-9) & (t <= win[1] + 1e-9) & np.isfinite(v)
    return float(v[s].max()) if s.any() else float("nan")


def rmse(case, gauge, var):
    """計測の時刻での二乗平均平方根誤差(T_RMSE の窓。計測なしの時刻は除く)"""
    d = meas(trial_of(case))
    p = probe_series(case)[gauge]
    mv = d[{"h": "uswg", "u": "u"}[var] + gauge[-1]] if gauge.startswith(("uswg", "adv")) else None
    s = (d["t"] >= T_RMSE[0]) & (d["t"] <= T_RMSE[1]) & np.isfinite(mv)
    if not s.any():
        return float("nan")
    cv = np.interp(d["t"][s], p["t"], p[var])
    return float(np.sqrt(np.mean((cv - mv[s]) ** 2)))


def first_peaks(case):
    """第 1 波の最大: (計測の USWG5 の水深, 計算の水深, 計測の Fx, 計算の Fx)"""
    d = meas(trial_of(case))
    p = probe_series(case)
    t, f = model_force(case)
    return (peak(d["t"], d["uswg5"]), peak(p["uswg5"]["t"], p["uswg5"]["h"]), peak(d["t"], d["fx"]), peak(t, f))


def pd(base, val):
    return 100.0 * (base - val) / base


def onset(t, v, thr):
    """第 1 波の立ち上がりの時刻: 20 秒より後で v が thr を初めて超える時刻(なければ nan)"""
    s = np.nonzero((t > T_FIRST[0]) & np.isfinite(v) & (v > thr))[0]
    return float(t[s[0]]) if len(s) else float("nan")


def onsets(case):
    """立ち上がりの時刻: (計測, 計算) の組を USWG1・USWG5 の水深(ONSET_H を超える)と箱の力(ONSET_F を超える)の順に"""
    d = meas(trial_of(case))
    p = probe_series(case)
    t, f = model_force(case)
    return [(onset(d["t"], d[g], ONSET_H), onset(p[g]["t"], p[g]["h"], ONSET_H)) for g in ("uswg1", "uswg5")] + \
        [(onset(d["t"], d["fx"], ONSET_F), onset(t, f, ONSET_F))]


def clip(t, v, win=T_PLOT):
    """図の範囲の点だけ(SVG を軽くする)"""
    s = (t >= win[0] - 0.5) & (t <= win[1] + 0.5)
    return t[s], v[s]


# ---------------------------------------------------------------- 図
def draw_layout(ax, cfg="m8", boxes=True, gauges=True, zoom=False, lim=None):
    """建物・樹木・計測点を水槽の座標で描く。lim = (x0, x1, y0, y1) の外の名前は書かない"""
    if boxes:
        st = mi.read_csv(os.path.join(mi.DATA, "structures.csv"))
        for name, bx, by in zip(st["name"], st["x"], st["y"]):
            load = name == mi.LOAD_BOX
            ax.add_patch(plt.Rectangle((bx - mi.BOX_HALF, by - mi.BOX_HALF), 2 * mi.BOX_HALF, 2 * mi.BOX_HALF,
                                       facecolor="#f2a600" if load else "#d9d9d9",
                                       edgecolor="#6b6b6b", lw=0.5, zorder=3))
    trees = mi.read_csv(os.path.join(mi.DATA, "mangroves.csv"))
    if cfg != "m0":
        for tx, ty, r in zip(trees["x"], trees["y"], trees["rows8"]):
            if r >= 5 or cfg == "m8":
                ax.plot(tx, ty, "o", ms=2.6 if zoom else 1.4, color=C_TREE_M4 if r >= 5 else C_TREE_M8,
                        mec="none", zorder=4)
                if zoom:
                    ax.add_patch(plt.Rectangle((tx - mi.TILE_X / 2, ty - mi.TILE_Y / 2), mi.TILE_X, mi.TILE_Y,
                                               fill=False, edgecolor="#b5d8bd", lw=0.4, zorder=2))
    if gauges:
        g = mi.read_csv(os.path.join(mi.DATA, "gauges.csv"))
        for name, gx, gy in zip(g["name"], g["x"], g["y"]):
            inside = lim is None or (lim[0] < gx < lim[1] and lim[2] < gy < lim[3])
            if name.startswith("wg") and name not in ("wg4", "wg5", "wg6", "wg7"):
                ax.plot(gx, gy, "D", ms=3.5, color="#257de0", zorder=5)
                if not zoom:
                    ax.text(gx + 0.3, gy, name.upper(), fontsize=7, va="center", color="#257de0")
            elif name.startswith("uswg"):
                ax.plot(gx, gy, "s", ms=4 if zoom else 2.5, mfc="none", mec="#ec4647", mew=1.0, zorder=6)
                if zoom and inside:
                    ax.text(gx - 0.05, gy + 0.09, name.upper(), fontsize=6.5, ha="right", color="#ec4647", zorder=7)
            elif name.startswith("adv"):
                ax.plot(gx, gy, "v", ms=3.5 if zoom else 2.2, color="#6a4ce2", zorder=6)


def fig_setup():
    fig = plt.figure(figsize=(10.0, 9.6))
    # (a) 平面
    ax = fig.add_axes([0.07, 0.62, 0.88, 0.35])
    ax.add_patch(plt.Rectangle((mi.X_GAUGE - 0.025, -5), mi.X_CREST - mi.X_GAUGE + 0.025, 10, color="#dde9f6", lw=0))
    ax.add_patch(plt.Rectangle((mi.X_CREST, -5), mi.X_END - mi.X_CREST, 10, color="#f3efe4", lw=0))
    ax.text(22.5, 4.0, L("1/20 の斜面", "1:20 slope"), ha="center", fontsize=8)
    ax.text(36.6, 5.35, L("棚(高さ 0.993 m)", "platform (0.993 m high)"), ha="center", fontsize=8, va="bottom")
    draw_layout(ax)
    ax.plot([mi.X_GAUGE - 0.025] * 2, [-5, 5], color="#d62728", lw=3)
    ax.text(14.25, -4.7, L("水位規定(wg1〜wg3 の平均)", "prescribed level (mean of WG1-3)"), color="#d62728",
            fontsize=8, va="bottom")
    ax.plot([mi.X_END] * 2, [-5, 5], color="#6b6b6b", lw=2, ls="--")
    ax.text(mi.X_END + 0.2, 0, L("自由流出\n(貯水槽へ)", "free outflow\n(to reservoir)"), fontsize=8, va="center")
    for yy in (-5, 5):
        ax.plot([mi.X_GAUGE - 0.025, mi.X_END], [yy, yy], color="k", lw=2)
    ax.text(15.0, 5.35, L("導流壁", "guide wall"), fontsize=8, va="bottom")
    ax.add_patch(plt.Rectangle((31.3, -2.4), 4.0, 3.6, fill=False, edgecolor="#6b6b6b", lw=0.8, ls=":"))
    ax.set_xlim(13.6, 44.2)
    ax.set_ylim(-5.6, 6.2)
    ax.set_aspect("equal")
    ax.set_xlabel(L("x (m。造波板から)", "x (m, from the wavemaker)"))
    ax.set_ylabel("y (m)")
    ax.set_title(L("(a) 計算領域(水槽の座標)", "(a) Computational domain (basin coordinates)"), loc="left", fontsize=9)
    hs = [plt.Line2D([], [], marker="D", ls="none", color="#257de0", ms=4, label=L("抵抗線式水位計 WG", "wire wave gauge WG")),
          plt.Line2D([], [], marker="s", ls="none", mfc="none", mec="#ec4647", ms=4, label=L("超音波水位計 USWG",
                                                                                            "ultrasonic gauge USWG")),
          plt.Line2D([], [], marker="v", ls="none", color="#6a4ce2", ms=4, label=L("流速計 ADV", "velocimeter ADV")),
          plt.Rectangle((0, 0), 1, 1, facecolor="#f2a600", edgecolor="#6b6b6b", label=L("6 分力計の箱", "load-cell box")),
          plt.Line2D([], [], marker="o", ls="none", color=C_TREE_M4, ms=4, label=L("樹木(4 列・8 列)",
                                                                                   "trees (4 and 8 rows)")),
          plt.Line2D([], [], marker="o", ls="none", color=C_TREE_M8, ms=4, label=L("樹木(8 列だけ)", "trees (8 rows only)"))]
    fig.legend(handles=hs, loc="center", bbox_to_anchor=(0.51, 0.548), ncol=6, fontsize=7.5, frameon=False)
    # (b) 断面
    ax = fig.add_axes([0.07, 0.395, 0.88, 0.115])
    x = np.linspace(mi.X_GAUGE - 0.025, mi.X_END, 600)
    ax.fill_between(x, 0, mi.bed(x, mi.Z_PLATFORM), color="#d9d9d9", lw=0)
    ax.plot(x, mi.bed(x, mi.Z_PLATFORM), color="#6b6b6b", lw=0.8)
    ax.axhline(0.98, color="#257de0", lw=0.8, ls="--")
    ax.text(15, 1.02, L("静水面 0.979〜0.989 m", "still water 0.979-0.989 m"), color="#257de0", fontsize=7.5,
            va="bottom")
    for k, (gx, lab) in enumerate(((14.05, "WG1-3"), (19.26, "WG8/9"), (31.6, "USWG1-4"), (33.17, "USWG5/6"),
                                   (34.75, "USWG7"), (40.66, "USWG8"))):
        ax.plot([gx, gx], [0.0, 1.25], color="#9c9c9c", lw=0.5, ls=":")
        ax.text(gx, 1.28 + 0.14 * (k % 2), lab, fontsize=6.5, ha="center", va="bottom")
    ax.set_xlim(13.6, 44.2)
    ax.set_ylim(0, 1.6)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(L("高さ (m)", "elevation (m)"))
    ax.set_title(L("(b) 断面(水槽の底から)", "(b) Profile (above the basin floor)"), loc="left", fontsize=9)
    # (c) 林と建物のまわり
    ax = fig.add_axes([0.07, 0.04, 0.40, 0.29])
    lim = (31.3, 35.3, -2.4, 1.2)
    ax.add_patch(plt.Rectangle((31.3, -2.4), mi.X_CREST - 31.3, 3.6, color="#dde9f6", lw=0))
    draw_layout(ax, zoom=True, lim=lim)
    ax.set_xlim(*lim[:2])
    ax.set_ylim(*lim[2:])
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(L("(c) 林と建物のまわり((a) の点線の枠)", "(c) Forest and buildings (dotted box in (a))"),
                 loc="left", fontsize=9)
    ax.text(33.05, -2.3, L("薄い緑の枠 = 1 本の木が\n受け持つ 0.17 m × 0.19 m", "light green = 0.17 m x 0.19 m\nper tree"),
            fontsize=7, va="bottom")
    # (d) 樹木の模型 1 本の前面の幅
    ax = fig.add_axes([0.58, 0.04, 0.37, 0.29])
    zz = np.round(np.arange(0.0, 0.2805, 0.01), 3)
    for vert, col, lab in ((False, C_MODEL, L("根の向きで平均(既定)", "averaged over root azimuth (default)")),
                           (True, "#f2a600", L("根を流れに平行(下限。感度)", "roots parallel to the flow (lower bound)"))):
        ax.stairs(frontal_profile(zz, vert), zz, orientation="horizontal", color=col, lw=0.8, alpha=0.7)
        wl = mi.frontal_width(vert=vert)
        zb = (0.0,) + mi.LAYERS[:-1]
        for k in range(len(mi.LAYERS)):
            ax.plot([wl[k]] * 2, [zb[k], mi.LAYERS[k]], color=col, lw=2.2, label=lab if k == 0 else None)
    for zt in mi.LAYERS:
        ax.axhline(zt, color="#9c9c9c", lw=0.5, ls=":")
    dens = 1.0 / (mi.TILE_X * mi.TILE_Y)
    wl = mi.frontal_width()
    for k, zt in enumerate(mi.LAYERS):
        zb = 0.0 if k == 0 else mi.LAYERS[k - 1]
        ax.text(0.155, 0.5 * (zb + zt), L(f"層 {k + 1}: C_D·a = {mi.CD * wl[k] * dens:.2f} /m",
                                          f"layer {k + 1}: C_D·a = {mi.CD * wl[k] * dens:.2f} /m"),
                fontsize=7.5, va="center", ha="right")
    ax.set_xlim(0, 0.16)
    ax.set_ylim(0, 0.28)
    ax.set_xlabel(L("1 本の前面の幅 (m。高さ 1 m あたりの前面の面積)", "frontal width of one tree (m, area per unit height)"))
    ax.set_ylabel(L("地面からの高さ (m)", "height above the ground (m)"))
    ax.set_title(L("(d) 樹木の模型 1 本の前面の幅(太線 = 層の平均)", "(d) Frontal width of one model tree (thick = layer mean)"),
                 loc="left", fontsize=9)
    ax.legend(loc="upper right", fontsize=7.5, frameon=False)
    savefig(fig, "setup.svg")


def frontal_profile(zz, vert):
    """1 本の前面の幅の高さ分布(zz の区間ごとの平均 m。図だけに使う)"""
    zc = 0.5 * (zz[1:] + zz[:-1])
    w = np.where(zc < mi.H_TRUNK, mi.DBH, 0.0)
    sn = np.abs(np.sin((np.arange(90) + 0.5) * np.pi / 90))
    area = np.zeros(len(zc))
    for hr, xr in zip(mi.HR, mi.XR):
        s = np.linspace(-xr, xr, 8001)
        z = hr * (1.0 - (s / xr) ** 2)
        ds, dz = np.diff(s), np.diff(z)
        zm = 0.5 * (z[1:] + z[:-1])
        seg = np.abs(dz) if vert else np.sqrt((ds[:, None] * sn[None, :]) ** 2 + dz[:, None] ** 2).mean(axis=1)
        k = np.clip(np.searchsorted(zz, zm, side="right") - 1, 0, len(zc) - 1)
        np.add.at(area, k, mi.PHI * seg)
    return w + area / np.diff(zz)


def fig_offshore():
    fig, axs = plt.subplots(3, 3, figsize=(10.0, 6.6), sharex=True)
    for r, wave in enumerate(mi.WAVES):
        for c, cfg in enumerate(mi.CONFIGS):
            ax = axs[r, c]
            case = f"{cfg}_{wave}"
            d = meas(case)
            s0 = swl(case)
            ax.plot(d["t"], (d["wg1"] + d["wg2"] + d["wg3"]) / 3.0, color="#9c9c9c", lw=0.8,
                    label=L("境界(wg1〜3 の平均)", "boundary (mean WG1-3)"))
            ax.plot(d["t"], 0.5 * (d["wg8"] + d["wg9"]), color=C_MEAS, lw=0.8, label=L("wg8・9 の平均(計測)",
                                                                                   "mean WG8/9 (measured)"))
            if finished(case):
                p = probe_series(case)
                ax.plot(p["wg8"]["t"], 0.5 * (p["wg8"]["eta"] + p["wg9"]["eta"]) - s0, color=C_MODEL, lw=0.8,
                        label=L("wg8・9 の平均(計算)", "mean WG8/9 (ENCflow)"))
            ax.set_xlim(0, 60)
            ax.set_ylim(-0.05, 0.25)
            ax.grid(lw=0.3, color="#e0e0e0")
            if r == 0:
                ax.set_title(CFG_NAME[cfg], fontsize=9)
            if c == 0:
                ax.set_ylabel(f"{WAVE_NAME[wave]}\n" + L("水位 (m)", "level (m)"))
            if r == 2:
                ax.set_xlabel(L("時刻 (s)", "time (s)"))
    axs[0, 0].legend(loc="upper left", fontsize=7, frameon=False)
    fig.tight_layout()
    savefig(fig, "offshore.svg")


GAUGE_ROWS = [("uswg1", "h", L("林の前 USWG1\n水深 (m)", "forest front USWG1\ndepth (m)")),
              ("uswg5", "h", L("林の背後 USWG5\n水深 (m)", "behind forest USWG5\ndepth (m)")),
              ("uswg7", "h", L("建物の間 USWG7\n水深 (m)", "between boxes USWG7\ndepth (m)")),
              ("adv5", "u", L("林の背後 ADV5\nu (m/s)", "behind forest ADV5\nu (m/s)")),
              ("adv7", "u", L("建物の間 ADV7\nu (m/s)", "between boxes ADV7\nu (m/s)"))]


def fig_gauges(wave):
    fig, axs = plt.subplots(len(GAUGE_ROWS), 3, figsize=(10.0, 8.2), sharex=True)
    for c, cfg in enumerate(mi.CONFIGS):
        case = f"{cfg}_{wave}"
        d = meas(case)
        p = probe_series(case) if finished(case) else None
        for r, (g, var, lab) in enumerate(GAUGE_ROWS):
            ax = axs[r, c]
            mk = ("uswg" if var == "h" else "u") + g[-1]
            ax.plot(*clip(d["t"], d[mk]), color=C_MEAS, lw=0.8, label=L("計測", "measured"))
            if (case, mk) in BAD_RECORDS:
                ax.text(0.03, 0.9, L("計測の記録の不良(使わない)", "faulty record (not used)"), transform=ax.transAxes,
                        fontsize=7, va="top", color="#6b6b6b")
            if p is not None:
                ax.plot(*clip(p[g]["t"], p[g][var]), color=C_MODEL, lw=0.8, label="ENCflow")
            ax.set_xlim(*T_PLOT)
            ax.set_ylim((0, 0.32) if var == "h" else (-0.7, 2.6))
            ax.grid(lw=0.3, color="#e0e0e0")
            if r == 0:
                ax.set_title(CFG_NAME[cfg], fontsize=9)
            if c == 0:
                ax.set_ylabel(lab, fontsize=8)
            if r == len(GAUGE_ROWS) - 1:
                ax.set_xlabel(L("時刻 (s)", "time (s)"))
    axs[0, 0].legend(loc="upper right", fontsize=7.5, frameon=False)
    fig.suptitle(L(f"{WAVE_NAME[wave]}: 林と建物のまわりの水深と流速", f"{WAVE_NAME[wave]}: depth and velocity "
                   "around the forest and buildings"), fontsize=10)
    fig.text(0.01, 0.005, L("樹林なしの試行の計測の超音波水位計(USWG)の記録は、沖の水位計と箱の力の記録より遅れている"
                            "(README の「実験とデータ」)。",
                            "In the trials without trees, the measured records of the ultrasonic gauges (USWG) lag "
                            "the records of the offshore gauges and of the force on the box (README, \"Experiment and data\")."),
             fontsize=7, color="#6b6b6b", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    savefig(fig, f"gauges_{wave}.webp")


def fig_force():
    fig, axs = plt.subplots(3, 3, figsize=(10.0, 6.4), sharex=True)
    for r, wave in enumerate(mi.WAVES):
        for c, cfg in enumerate(mi.CONFIGS):
            ax = axs[r, c]
            case = f"{cfg}_{wave}"
            d = meas(case)
            ax.plot(*clip(d["t"], d["fx"]), color=C_MEAS, lw=0.8, label=L("計測(6 分力計)", "measured (load cell)"))
            if finished(case):
                ax.plot(*clip(*model_force(case)), color=C_MODEL, lw=0.8, label=L("ENCflow(前後の静水圧の差)",
                                                             "ENCflow (hydrostatic difference)"))
            ax.set_xlim(*T_PLOT)
            ax.set_ylim(*FORCE_YLIM[wave])
            ax.grid(lw=0.3, color="#e0e0e0")
            if r == 0:
                ax.set_title(CFG_NAME[cfg], fontsize=9)
            if c == 0:
                ax.set_ylabel(f"{WAVE_NAME[wave]}\n" + L("岸沖方向の力 (N)", "cross-shore force (N)"))
            if r == 2:
                ax.set_xlabel(L("時刻 (s)", "time (s)"))
    axs[0, 0].legend(loc="upper right", fontsize=7, frameon=False)
    fig.tight_layout()
    savefig(fig, "force.svg")


def fig_peaks():
    fig, axs = plt.subplots(2, 2, figsize=(9.0, 6.4))
    xs = np.arange(3)
    for r, (kind, unit) in enumerate((("h5", "m"), ("fx", "N"))):
        ax, axp = axs[r, 0], axs[r, 1]
        for w_i, wave in enumerate(mi.WAVES):
            off = (w_i - 1) * 0.22
            mvals, cvals = [], []
            for cfg in mi.CONFIGS:
                case = f"{cfg}_{wave}"
                if finished(case):
                    mh, ch, mf, cf = first_peaks(case)
                else:
                    d = meas(case)
                    mh, ch, mf, cf = peak(d["t"], d["uswg5"]), np.nan, peak(d["t"], d["fx"]), np.nan
                mvals.append(mh if kind == "h5" else mf)
                cvals.append(ch if kind == "h5" else cf)
            mk = ("o", "s", "^")[w_i]
            ax.plot(xs + off, mvals, mk, color=C_MEAS, ms=5, label=L(f"計測 {WAVE_NAME[wave]}",
                                                                      f"measured {WAVE_NAME[wave]}"))
            ax.plot(xs + off, cvals, mk, mfc="none", mec=C_MODEL, mew=1.2, ms=6,
                    label=L(f"ENCflow {WAVE_NAME[wave]}", f"ENCflow {WAVE_NAME[wave]}"))
            paper0 = (PAPER_H5 if kind == "h5" else PAPER_FX)[wave]
            ax.plot([off], [paper0], "_", color=C_PAPER, ms=10, mew=1.5)
            # 減少率
            ppd = [(PAPER_H5_PD if kind == "h5" else PAPER_FX_PD)[(cfg, wave)] for cfg in ("m4", "m8")]
            mpd = [pd(mvals[0], v) for v in mvals[1:]]
            cpd = [pd(cvals[0], v) for v in cvals[1:]]
            axp.plot(xs[1:] + off, mpd, mk, color=C_MEAS, ms=5)
            axp.plot(xs[1:] + off, cpd, mk, mfc="none", mec=C_MODEL, mew=1.2, ms=6)
            axp.plot(xs[1:] + off, ppd, "_", color=C_PAPER, ms=10, mew=1.5)
        for a in (ax, axp):
            a.set_xticks(xs)
            a.set_xticklabels([CFG_NAME[c] for c in mi.CONFIGS])
            a.grid(axis="y", lw=0.3, color="#e0e0e0")
        axp.axhline(0, color="#6b6b6b", lw=0.6)
        axp.set_xlim(0.5, 2.5)
        if kind == "h5":
            ax.set_ylabel(L("林の背後 USWG5 の水深の最大 (m)", "max depth behind forest, USWG5 (m)"))
            axp.set_ylabel(L("減少率 PD (%。負は増加)", "percent difference PD (%, negative = increase)"))
            ax.set_title(L("(a) 林の背後の水深(第 1 波)", "(a) Depth behind the forest (first wave)"), loc="left",
                         fontsize=9)
            axp.set_title(L("(b) 樹林なしからの水深の減少率", "(b) Reduction of the depth from no forest"),
                          loc="left", fontsize=9)
        else:
            ax.set_ylabel(L("箱の力の最大 (N)", "max force on the box (N)"))
            axp.set_ylabel(L("減少率 PD (%)", "percent difference PD (%)"))
            ax.set_title(L("(c) 6 分力計の箱の力(第 1 波)", "(c) Force on the load-cell box (first wave)"),
                         loc="left", fontsize=9)
            axp.set_title(L("(d) 樹林なしからの力の減少率", "(d) Reduction of the force from no forest"),
                          loc="left", fontsize=9)
    h, lab = axs[0, 0].get_legend_handles_labels()
    h.append(plt.Line2D([], [], marker="_", ls="none", color=C_PAPER, ms=10, mew=1.5))
    lab.append(L("論文の表 5・表 6", "paper, Tables 5 and 6"))
    fig.legend(h, lab, loc="lower center", ncol=7, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    savefig(fig, "peaks.svg")


def fig_maps(wave="erf2"):
    cases = [f"m0_{wave}", f"m8_{wave}"]
    if not all(finished(c) for c in cases):
        return
    nx, ny, dx, _, x_west = grid(cases[0])
    ext = (x_west, x_west + nx * dx, -mi.Y_WALL, mi.Y_WALL)
    mask = read_mask(cases[0])
    z = mi.bed(x_west + (np.arange(nx) + 0.5) * dx, mi.Z_PLATFORM)
    hm = {c: np.where(mask, read_bil(c, "H9999"), np.nan) for c in cases}
    vm = {c: np.where(mask, read_bil(c, "V9999"), np.nan) for c in cases}
    fig, axs = plt.subplots(2, 3, figsize=(11.0, 4.3), sharex=True, sharey=True, layout="constrained")
    for r, (fld, cmap, vmax, unit, nm) in enumerate(((hm, "Blues", 0.30, "m", L("最大水深", "max depth")),
                                                     (vm, "viridis", 3.0, "m/s", L("最大流速", "max speed")))):
        for c, case in enumerate(cases):
            ax = axs[r, c]
            a = fld[case]
            im = ax.imshow(a, origin="lower", extent=ext, cmap=cmap, vmin=0, vmax=vmax, interpolation="nearest")
            draw_layout(ax, cfg=case[:2], boxes=False, gauges=False)
            ax.set_title(f"{nm}: {CFG_NAME[case[:2]]}", fontsize=9)
        fig.colorbar(im, ax=axs[r, :2].tolist(), shrink=0.85, label=f"{nm} ({unit})")
        ax = axs[r, 2]
        diff = fld[cases[1]] - fld[cases[0]]
        lim = 0.1 if r == 0 else 1.5
        im = ax.imshow(diff, origin="lower", extent=ext, cmap="RdBu_r", norm=TwoSlopeNorm(0, -lim, lim),
                       interpolation="nearest")
        draw_layout(ax, cfg="m8", boxes=False, gauges=False)
        ax.set_title(L(f"{nm}: 8 列 − 樹林なし", f"{nm}: 8 rows - no forest"), fontsize=9)
        fig.colorbar(im, ax=ax, shrink=0.85, label=f"({unit})")
    for ax in axs.flat:
        ax.set_xlim(31.0, mi.X_END)
        ax.set_ylim(-3.0, 2.0)
        ax.set_aspect("equal")
    for ax in axs[1, :]:
        ax.set_xlabel("x (m)")
    for ax in axs[:, 0]:
        ax.set_ylabel("y (m)")
    fig.suptitle(L(f"{WAVE_NAME[wave]}: 棚の上の最大水深・最大流速(0〜60 秒)",
                   f"{WAVE_NAME[wave]}: maximum depth and speed on the platform (0-60 s)"), fontsize=10)
    savefig(fig, "maps.webp")


SENS_SETS = [("m8_erf2", ["cd05", "cd2", "vert"]), ("m4_erf2", ["cd05", "cd2"]),
             ("m8_erf2", ["zp100", "dx10"]), ("m0_erf2", ["zp100", "dx10"])]


def fig_sens():
    fig, axs = plt.subplots(2, len(SENS_SETS), figsize=(10.5, 5.2), sharex=True)
    for c, (base, tags) in enumerate(SENS_SETS):
        d = meas(base)
        axh, axf = axs[0, c], axs[1, c]
        axh.plot(*clip(d["t"], d["uswg5"], T_SENS), color=C_MEAS, lw=0.8, label=L("計測", "measured"))
        axf.plot(*clip(d["t"], d["fx"], T_SENS), color=C_MEAS, lw=0.8)
        for case, col, lab in [(base, C_MODEL, L("基準", "base"))] + [(f"{base}_{t}", C_SENS[t], SENS_NAME[t])
                                                                     for t in tags]:
            if not finished(case):
                continue
            p = probe_series(case)
            axh.plot(*clip(p["uswg5"]["t"], p["uswg5"]["h"], T_SENS), color=col, lw=0.8, label=lab)
            axf.plot(*clip(*model_force(case), T_SENS), color=col, lw=0.8)
        axh.set_title(CFG_NAME[base[:2]] + L("、ERF2", ", ERF2"), fontsize=9)
        axh.legend(loc="upper right", fontsize=7, frameon=False)
        for a in (axh, axf):
            a.set_xlim(*T_SENS)
            a.grid(lw=0.3, color="#e0e0e0")
        axh.set_ylim(0, 0.32)
        axf.set_ylim(-10, 130)
        axf.set_xlabel(L("時刻 (s)", "time (s)"))
    axs[0, 0].set_ylabel(L("林の背後 USWG5 の水深 (m)", "depth behind forest, USWG5 (m)"))
    axs[1, 0].set_ylabel(L("箱の力 (N)", "force on the box (N)"))
    fig.tight_layout()
    savefig(fig, "sens.svg")


# ---------------------------------------------------------------- 数表
def offshore_fit(case):
    """斜面の途中の WG8・WG9 の平均の水位: (計測の第 1 波の最大, 計算の最大, T_OFFSHORE の窓の RMSE)"""
    d = meas(case)
    p = probe_series(case)
    mw = 0.5 * (d["wg8"] + d["wg9"])
    cw = 0.5 * (p["wg8"]["eta"] + p["wg9"]["eta"]) - swl(case)
    s = (d["t"] >= T_OFFSHORE[0]) & (d["t"] <= T_OFFSHORE[1])
    cv = np.interp(d["t"][s], p["wg8"]["t"], cw)
    win = (T_OFFSHORE[0], T_FIRST[0] + 10.0)
    return peak(d["t"], mw, win), peak(p["wg8"]["t"], cw, win), float(np.sqrt(np.mean((cv - mw[s]) ** 2)))


def tables():
    print("Offshore: mean water level of WG8 and WG9 (first peak in t = %g-%g s, RMSE over t = %g-%g s)"
          % (T_OFFSHORE[0], T_FIRST[0] + 10.0, *T_OFFSHORE))
    print("| case | first peak meas (m) | ENCflow (m) | RMSE (m) |")
    print("|---|---|---|---|")
    for case in mi.CASES:
        if finished(case):
            v = offshore_fit(case)
            print(f"| {case} | {v[0]:.3f} | {v[1]:.3f} | {v[2]:.4f} |")
    print()
    print("Peaks of the first wave (t = %g-%g s). Measured = data_tomiczek (0.1 s mean, 0.05 s samples); "
          "paper = Tables 5 and 6" % T_FIRST)
    print("| wave | config | USWG5 depth meas (m) | ENCflow (m) | PD meas (%) | PD paper (%) | PD ENCflow (%) "
          "| Fx meas (N) | ENCflow (N) | PD meas (%) | PD paper (%) | PD ENCflow (%) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for wave in mi.WAVES:
        base = f"m0_{wave}"
        if not finished(base):
            continue
        b = first_peaks(base)
        for cfg in mi.CONFIGS:
            case = f"{cfg}_{wave}"
            if not finished(case):
                continue
            v = first_peaks(case)
            if cfg == "m0":
                cols = [f"{v[0]:.3f}", f"{v[1]:.3f}", "-", "-", "-", f"{v[2]:.1f}", f"{v[3]:.1f}", "-", "-", "-"]
            else:
                cols = [f"{v[0]:.3f}", f"{v[1]:.3f}", f"{pd(b[0], v[0]):.0f}", f"{PAPER_H5_PD[(cfg, wave)]}",
                        f"{pd(b[1], v[1]):.0f}", f"{v[2]:.1f}", f"{v[3]:.1f}", f"{pd(b[2], v[2]):.0f}",
                        f"{PAPER_FX_PD[(cfg, wave)]}", f"{pd(b[3], v[3]):.0f}"]
            print(f"| {WAVE_NAME[wave]} | {cfg} | " + " | ".join(cols) + " |")
    print()
    print("RMSE over t = %g-%g s (depth m, velocity m/s; measured times, missing values excluded)" % T_RMSE)
    print("| case | USWG1 h | USWG5 h | USWG6 h | USWG7 h | ADV5 u | ADV7 u |")
    print("|---|---|---|---|---|---|---|")
    for case in mi.CASES:
        if not finished(case):
            continue
        vals = [rmse(case, g, "h") for g in ("uswg1", "uswg5", "uswg6", "uswg7")] + \
               [rmse(case, g, "u") for g in ("adv5", "adv7")]
        print(f"| {case} | " + " | ".join(f"{v:.3f}" if np.isfinite(v) else "-" for v in vals) + " |")
    print()
    print("Onset times (s): first time after %g s that the depth exceeds %g m or the force exceeds %g N"
          % (T_FIRST[0], ONSET_H, ONSET_F))
    print("| case | USWG1 meas | ENCflow | USWG5 meas | ENCflow | Fx meas | ENCflow |")
    print("|---|---|---|---|---|---|---|")
    for case in mi.CASES:
        if not finished(case):
            continue
        vals = [v for pair in onsets(case) for v in pair]
        print(f"| {case} | " + " | ".join(f"{v:.2f}" if np.isfinite(v) else "-" for v in vals) + " |")
    print()
    print("Sensitivity (ERF2): first-wave peaks of USWG5 depth and Fx, PD from m0_erf2 of the same series, "
          "RMSE over t = %g-%g s, and onset of Fx" % T_RMSE)
    print("| case | USWG5 depth (m) | Fx (N) | PD depth (%) | PD Fx (%) | RMSE USWG5 (m) | RMSE ADV5 u (m/s) "
          "| Fx onset (s) |")
    print("|---|---|---|---|---|---|---|---|")
    for case in ["m0_erf2", "m4_erf2", "m8_erf2"] + mi.SENS:
        if not finished(case):
            continue
        v = first_peaks(case)
        _, _, dx, tags = mi.parse_case(case)
        ref = "m0_erf2" + "".join(f"_{t}" for t in ("zp100", "dx10", "corner") if t in tags)
        if case.startswith("m0") or not finished(ref):
            pds = ["-", "-"]
        else:
            b = first_peaks(ref)
            pds = [f"{pd(b[1], v[1]):.0f}", f"{pd(b[3], v[3]):.0f}"]
        extra = [f"{rmse(case, 'uswg5', 'h'):.3f}", f"{rmse(case, 'adv5', 'u'):.3f}", f"{onsets(case)[2][1]:.2f}"]
        print(f"| {case} | {v[1]:.3f} | {v[3]:.1f} | " + " | ".join(pds + extra) + " |")


def main():
    fig_setup()
    fig_offshore()
    for wave in mi.WAVES:
        fig_gauges(wave)
    fig_force()
    fig_peaks()
    fig_maps()
    fig_sens()
    tables()


if __name__ == "__main__":
    main()
