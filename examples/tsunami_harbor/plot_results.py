#!/usr/bin/env python3
"""tsunami_harbor: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg          水槽の配置(平面と断面): 沖の境界、斜面と棚、移動床、防波堤、水位計、地形変化の計測点と集計の区域
  offshore.webp       沖の計測点の水位(固定床 AA3・移動床 H2。境界に与えた平滑化の前後)と、AA3 の流速の計測と長波の関係
  gauges.webp        固定床実験の港の 9 点の水位・岸沖方向の流速 u・沿岸方向の流速 v(計測と fix)
  gauges_sens.webp   同じ 9 点の水位(fix・沖の水位を平滑化しない fix_raw・格子 5 cm の fix_dx5)
  flow.webp          固定床の港のまわりの流速の分布(30・40・50 秒。fix)
  bedchange.webp     移動床の地形変化(計測 2 回と mov_ik・mov_lin。終わりに浮遊していた砂はその場に沈めて足す)
  bedchange_sens.webp  感度のケースの地形変化(掃流砂だけ・浮遊砂だけ・係数 1/2・2 倍・底面濃度係数 2・格子 5 cm)
  bedchange_sec.webp   二次流の項の感度の地形変化(計測の 2 回の平均、mov_lin、掃流砂の二次流の項 mov_lin_sec、浮遊砂の
                       二次流の輸送 mov_lin_ssec、それに飽和の補正を足した mov_lin_ssec_sat。破線の枠は港の中ほどの
                       集計の 12 点)
  bedchange_beta.webp  沈降の底面濃度係数を濃度の鉛直分布から求めた計算の地形変化(計測の 2 回の平均、mov_ik、mov_ik_beta、
                       巻き上げを van Rijn の巻き上げ関数にした mov_vr_beta)
  bedchange_wide.webp  移動床の外(沖の棚)も含む地形変化(mov_ik・mov_lin。± 3 mm で色を飽和)
  concentration.webp 浮遊砂の体積濃度の分布(40・50・60 秒。mov_ik と mov_lin)
  volumes.svg        区域ごとの侵食量・堆積量(計測点で集計)と、mov_lin の係数と侵食量の関係(校正)

指標の定義(数表と README):
  水位計    計算の値は、点を囲む 4 つのセル中心のプローブの双 1 次補間(input_dx<格子>/probes.csv の重み)。計測の
            時刻(約 0.1 秒おき)へ線形補間して比べる。RMSE は 25〜100 秒の二乗平均平方根誤差。最大は 25〜100 秒の最大
            (計測は 1 秒の中心移動平均で雑音のとがりを除いた値)
  地形変化  計測点(0.5 m 間隔の 15 × 15 点)の値で比べる。防波堤の中に入る 19 点(中心線から厚さの半分以内。堤頭の
            端の点は除く)は、計算に砂のセルがないので計測・計算とも外す(計測の図には描く)。計算の値は点を囲む 4 つの
            セルの平均(防波堤のセルを除く)。
            計測は 2 回の平均(片方が欠測の点はもう片方)。計算の終わり(240 秒)に浮遊していた砂(Hs)は、その場に
            沈めて地形に足す(Hs / (1 − λ))。侵食量・堆積量は計測点の負・正の値の和 × 0.25 m²(かさの体積)
  区域      港内 = 2 本の防波堤と反射壁と港口(2 つの堤頭を結ぶ線)で囲む範囲、堤頭 = 2 つの堤頭から 1 m 以内(港内を
            除く)、港外 = 残り(この例題の区分。論文の図-7 の区域とは同じでない)
  港の中ほど  港の中の渦の中心のあたり(x 28.1〜29.6 m・y 8〜9 m)の 12 点の地形変化の平均
終わった計算の結果ディレクトリだけを扱う(9998 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import math
import os
import sys
import textwrap

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as MPath
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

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


# 色: 計測 = 黒(2 回目は灰)、ENCflow の基準のケース = 青、もう 1 つの巻き上げの式 = 橙、感度 = 緑・紫など
C_MEAS, C_MEAS2 = "#191919", "#8c8c8c"
C_CASE = {"fix": "#257de0", "fix_raw": "#f47230", "fix_dx5": "#0e3d7e",
          "mov_ik": "#257de0", "mov_lin": "#f47230", "mov_bl": "#00b894", "mov_ik_nobl": "#6a4ce2",
          "mov_lin_half": "#f2a600", "mov_lin_dbl": "#c2185b", "mov_lin_b2": "#8d6e63", "mov_lin_dx5": "#0e3d7e",
          "mov_ik_beta": "#00838f", "mov_vr_beta": "#ad1457", "mov_lin_sec": "#2e7d32", "mov_lin_ssec": "#00acc1",
          "mov_lin_ssec_sat": "#9e9d24"}
NAME = {"fix": L("固定床(10 cm)", "fixed bed (10 cm)"),
        "fix_raw": L("平滑化なし", "unsmoothed"),
        "fix_dx5": L("格子 5 cm", "5 cm grid"),
        "mov_ik": L("板倉・岸(校正なし)", "Itakura-Kishi (no calibration)"),
        "mov_lin": L("線形(校正)", "linear (calibrated)"),
        "mov_bl": L("掃流砂だけ", "bedload only"),
        "mov_ik_nobl": L("浮遊砂だけ(板倉・岸)", "suspended only (Itakura-Kishi)"),
        "mov_ik_beta": L("板倉・岸・沈降の係数を濃度分布から", "Itakura-Kishi, settling coefficient from the profile"),
        "mov_vr_beta": L("van Rijn・沈降の係数を濃度分布から", "van Rijn, settling coefficient from the profile"),
        "mov_lin_half": L("線形・係数 1/2", "linear, coefficient x1/2"),
        "mov_lin_dbl": L("線形・係数 2 倍", "linear, coefficient x2"),
        "mov_lin_b2": L("線形・底面濃度係数 2", "linear, bottom concentration factor 2"),
        "mov_lin_dx5": L("線形・格子 5 cm", "linear, 5 cm grid"),
        "mov_lin_sec": L("線形・掃流砂の二次流の項", "linear, bedload secondary flow"),
        "mov_lin_ssec": L("線形・浮遊砂の二次流の輸送", "linear, suspension secondary flow"),
        "mov_lin_ssec_sat": L("線形・浮遊砂の二次流の輸送・飽和の補正", "linear, suspension secondary flow, saturation")}
GAUGES9 = ["A04", "A07", "A12", "A15", "D04", "D07", "D12", "D15", "H07"]
T_CMP = (25.0, 100.0)           # 水位計の比べの時間窓 (s)
T_LATE = (90.0, 120.0)          # 後半の窓 (s)。沖の短い周期の振動が港に届く時間
LAMBDA = 0.4                    # 砂の空隙率(param.txt の fluv_porosity)
CELL_A = 0.25                   # 地形変化の計測点 1 点が代表する面積 (m²)
CENTRE = (28.05, 29.65, 7.95, 9.05)   # 港の中ほど(渦の中心のあたり)の 12 点を囲む x・y の範囲 (m)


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
    _, _, dx, _ = mi.parse_case(case)
    nx, ny = int(round(mi.LX / dx)), int(round(mi.LY / dx))
    ddir = os.path.join(HERE, "input_" + mi.grid_tag(dx))
    return nx, ny, dx, ddir


def read_bil(case, name):
    nx, ny, _, _ = grid(case)
    a = np.fromfile(os.path.join(result_dir(case), name + ".bil"), dtype="<f4").reshape(ny, nx)
    return a[::-1].astype(float)        # 行 0 が南


def read_mask(case):
    _, _, _, ddir = grid(case)
    return np.loadtxt(os.path.join(ddir, "mask.txt"))[::-1] > 0


def file_times(case):
    """FILENUMBER.csv: 番号 → 時刻 (s)"""
    out = {}
    with open(os.path.join(result_dir(case), "FILENUMBER.csv")) as f:
        for ln in f:
            if ln.startswith("#"):
                continue
            p = [v.strip() for v in ln.split(",")]
            out[int(p[0])] = float(p[2])
    return out


def file_at(case, t):
    """時刻 t (s) の分布の番号"""
    ft = file_times(case)
    k = min((k for k in ft if k < 9998), key=lambda k: abs(ft[k] - t))
    return f"{k:04d}"


def probe_series(case):
    """水位計ごとの時系列 (t, eta, u, v_north, hs): プローブを probes.csv の重みで平均する"""
    _, _, _, ddir = grid(case)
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
        t = a[:, 1] * 60.0
        eta = a[:, 2] + a[:, 3]
        u, v = a[:, 4], -a[:, 5]          # プローブの v は南向きが正。計測の v は北向きが正
        hs = a[:, 9]
        if g not in out:
            out[g] = [t, w * eta, w * u, w * v, w * hs]
        else:
            o = out[g]
            o[1] += w * eta
            o[2] += w * u
            o[3] += w * v
            o[4] += w * hs
    return out


def meas():
    off_f = mi.read_csv(os.path.join(mi.DATA, "offshore_fixed.csv.gz"))
    off_m = mi.read_csv(os.path.join(mi.DATA, "offshore_movable.csv.gz"))
    har = mi.read_csv(os.path.join(mi.DATA, "harbor_fixed.csv.gz"))
    bed = mi.read_csv(os.path.join(mi.DATA, "bedchange.csv"))
    return off_f, off_m, har, bed


# ---------------------------------------------------------------- 地形変化の計測点と区域
def harbor_poly():
    """港内の多角形(主堤の中心線・反射壁・副堤の中心線・港口)"""
    m, s = mi.BREAKWATERS["main"], mi.BREAKWATERS["sub"]
    return MPath([m[0], m[1], (mi.LX, m[2][1]), (mi.LX, s[2][1]), s[1], s[0], m[0]])


def regions(X, Y):
    """点の区域: 0 = 港外、1 = 港内、2 = 堤頭(港内を除く)"""
    inside = harbor_poly().contains_points(np.column_stack([X, Y]))
    tips = [mi.BREAKWATERS["main"][0], mi.BREAKWATERS["sub"][0]]
    neartip = np.zeros(len(X), dtype=bool)
    for tx, ty in tips:
        neartip |= np.hypot(X - tx, Y - ty) <= 1.0
    r = np.zeros(len(X), dtype=int)
    r[neartip] = 2
    r[inside] = 1
    return r


REGION_NAMES = [L("港外", "outside"), L("港内", "inside"), L("堤頭", "tips")]


def bed_points():
    _, _, _, bed = meas()
    X = mi.BED[0] + bed["x"]
    Y = mi.BED[2] + bed["y"]
    d1, d2 = bed["dz1"], bed["dz2"]
    mean = np.where(np.isnan(d1), d2, np.where(np.isnan(d2), d1, 0.5 * (d1 + d2)))
    return X, Y, d1, d2, mean


def on_breakwater(X, Y):
    """防波堤の中に入る計測点(中心線から厚さの半分以内)。計算には砂のセルがないので比べない。堤頭の端の点は
    残す(計算の値は堤頭の先のセルから取れる)"""
    on = np.zeros(len(X), dtype=bool)
    for pts in mi.BREAKWATERS.values():
        for k, ((x1, y1), (x2, y2)) in enumerate(zip(pts[:-1], pts[1:])):
            seg = math.hypot(x2 - x1, y2 - y1)
            tx, ty = (x2 - x1) / seg, (y2 - y1) / seg
            s = (X - x1) * tx + (Y - y1) * ty
            n = -(X - x1) * ty + (Y - y1) * tx
            s0 = 1e-6 if k == 0 else 0.0             # 最初の区間の始点が堤頭
            on |= (s >= s0) & (s <= seg) & (np.abs(n) <= mi.BW_HALF)
        for (px, py) in pts[1:-1]:
            on |= np.hypot(X - px, Y - py) <= mi.BW_HALF
    return on


def outside_deposit(case):
    """移動床の外(計測のない固定床)に積もった砂のかさの体積 (m³。浮遊していた分を沈めて足した地形変化の正の和)"""
    nx, ny, dx, _ = grid(case)
    dz, _ = model_bed(case)
    X, Y = np.meshgrid((np.arange(nx) + 0.5) * dx, (np.arange(ny) + 0.5) * dx)
    x0, x1, y0, y1 = mi.BED
    out = ~((X > x0) & (X < x1) & (Y > y0) & (Y < y1)) & np.isfinite(dz) & (dz > 0)
    return float(dz[out].sum() * dx * dx)


def model_bed(case):
    """終わりの地形変化(浮遊していた砂を沈めて足したもの)と、終わりに浮遊していた分のかさの体積 (m³)"""
    _, _, dx, _ = grid(case)
    dz = read_bil(case, "Z9998") - read_bil(case, "Z0000")
    hsf = os.path.join(result_dir(case), "Hs9998.bil")
    hs = read_bil(case, "Hs9998") if os.path.isfile(hsf) else np.zeros_like(dz)
    mask = read_mask(case)
    dz = np.where(mask, dz + hs / (1.0 - LAMBDA), np.nan)
    return dz, float(np.nansum(hs) * dx * dx / (1.0 - LAMBDA))


def at_points(case, field, X, Y):
    """点を囲む 4 つのセルの平均(NaN のセル = 防波堤を除く)"""
    _, _, dx, _ = grid(case)
    out = np.full(len(X), np.nan)
    for k, (x, y) in enumerate(zip(X, Y)):
        i, j = int(round(x / dx)), int(round(y / dx))
        v = field[j - 1:j + 1, i - 1:i + 1]
        if np.isfinite(v).any():
            out[k] = np.nanmean(v)
    return out


def volumes(v, reg):
    """区域ごとの (侵食量, 堆積量) m³(かさ)と全体"""
    out = []
    for r in range(3):
        s = v[(reg == r) & np.isfinite(v)]
        out.append((-s[s < 0].sum() * CELL_A, s[s > 0].sum() * CELL_A))
    s = v[np.isfinite(v)]
    out.append((-s[s < 0].sum() * CELL_A, s[s > 0].sum() * CELL_A))
    return out


# ---------------------------------------------------------------- 図
def draw_breakwaters(ax, lw=2.2, color="k"):
    for pts in mi.BREAKWATERS.values():
        xs = [min(p[0], mi.LX) for p in pts]
        ax.plot(xs, [p[1] for p in pts], "-", color=color, lw=lw, solid_capstyle="butt")


def fig_setup():
    fig = plt.figure(figsize=(10.0, 6.4))
    ax = fig.add_axes([0.06, 0.40, 0.60, 0.55])
    shade = [(0, mi.X_S1, "#c9dcf2", L("水深 0.78 m", "depth 0.78 m")),
             (mi.X_S1, mi.X_SHELF, "#dde9f6", L("斜面 1/10・1/13.3", "slopes 1/10, 1/13.3")),
             (mi.X_SHELF, mi.LX, "#eef4fb", L("棚 水深 0.08 m", "shelf, depth 0.08 m"))]
    for x0, x1, c, lab in shade:
        ax.add_patch(plt.Rectangle((x0, 0), x1 - x0, mi.LY, color=c, lw=0))
        ax.text(0.5 * (x0 + x1), 16.8, lab, ha="center", fontsize=8)
    ax.axvline(mi.X_S2, color="#9bb7d8", lw=0.6, ls=":")
    x0, x1, y0, y1 = mi.BED
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#f4dc96", edgecolor="#b08a2e", lw=0.8))
    ax.text(x0 + 0.2, y1 + 0.3, L("移動床(砂 0.15 m)", "movable bed\n(sand 0.15 m)"), fontsize=8, va="bottom")
    draw_breakwaters(ax)
    ax.plot([0, 0], [0, mi.LY], color="#d62728", lw=3)
    ax.text(0.3, 1.0, L("水位規定(沖の計測の水位)", "prescribed level\n(measured offshore)"), color="#d62728",
            fontsize=8, rotation=90, va="bottom")
    ax.plot([mi.LX, mi.LX], [0, mi.LY], color="k", lw=3)
    ax.text(mi.LX - 0.3, 1.0, L("反射壁", "reflecting\nwall"), fontsize=8, rotation=90, ha="right", va="bottom")
    gx, gy = mi.GAUGES["AA3"]
    ax.plot(gx, gy, "o", color="#d62728", ms=5)
    ax.text(gx + 0.4, gy + 0.3, "AA3 / H2", color="#d62728", fontsize=8)
    for g in GAUGES9:
        ax.plot(*mi.GAUGES[g], "o", color="#257de0", ms=2.5)
    ax.set_xlim(-0.5, mi.LX + 0.5)
    ax.set_ylim(0, mi.LY)
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(L("(a) 平面(南北の枠は導流壁)", "(a) plan (north and south edges: guide walls)"), loc="left",
                 fontsize=9)
    # (b) 港のまわり: 水位計・地形変化の計測点・区域
    ax = fig.add_axes([0.70, 0.40, 0.29, 0.55])
    X, Y, _, _, _ = bed_points()
    reg = regions(X, Y)
    on = on_breakwater(X, Y)
    cols = ["#b5b5b5", "#257de0", "#f47230"]
    for r in range(3):
        ax.plot(X[(reg == r) & ~on], Y[(reg == r) & ~on], ".", color=cols[r], ms=3, label=REGION_NAMES[r])
    ax.plot(X[on], Y[on], "x", color="#d62728", ms=3.5, mew=0.8,
            label=L("防波堤の中(比べない)", "inside a breakwater\n(not compared)"))
    draw_breakwaters(ax)
    for g in GAUGES9:
        x, y = mi.GAUGES[g]
        ax.plot(x, y, "o", mfc="none", mec="#191919", ms=6)
        if g == "H07":                                # 主防波堤の線に重ならないよう右下に
            ax.text(x + 0.15, y - 0.45, g, fontsize=7, ha="left")
        else:
            ax.text(x - 0.15, y + 0.2, g, fontsize=7, ha="right")
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)")
    ax.set_title(L("(b) 港: 水位計 ○ と地形変化の計測点", "(b) harbor: gauges (circles) and bed survey points"),
                 loc="left", fontsize=9)
    ax.legend(loc="lower left", fontsize=7, title=L("集計の区域", "regions"), title_fontsize=7)
    # (c) 断面
    ax = fig.add_axes([0.06, 0.07, 0.93, 0.24])
    x = np.array([0.0, mi.X_S1, mi.X_S2, mi.X_SHELF, mi.LX])     # 断面は折れ線(頂点だけで描く)
    zb = -mi.depth(x)
    ax.fill_between(x, -0.85, zb, color="#c8b48a")
    ax.fill_between(x, zb, 0, color="#c9dcf2")
    ax.add_patch(plt.Rectangle((x0, -mi.H_SHELF - mi.SAND), x1 - x0, mi.SAND, facecolor="#f4dc96",
                               edgecolor="#b08a2e", lw=0.8))
    ax.plot([mi.LX, mi.LX], [-0.85, 0.15], "k", lw=3)
    ax.set_xlim(-0.5, mi.LX + 0.5)
    ax.set_ylim(-0.85, 0.15)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(L("標高 (m)", "elevation (m)"))
    ax.set_title(L("(c) 断面(静水面 = 0。縦を拡大)", "(c) section (still water = 0; vertical exaggerated)"),
                 loc="left", fontsize=9)
    savefig(fig, "setup.svg")


def fig_offshore():
    off_f, off_m, _, _ = meas()
    fig, axs = plt.subplots(3, 1, figsize=(8.0, 7.0), sharex=True)
    for ax, d, gname, case in [(axs[0], off_f, "AA3", "fix"), (axs[1], off_m, "H2", "mov_ik")]:
        ax.plot(d["t"], d["eta"] * 100, color=C_MEAS2, lw=0.5, label=L("計測(生)", "measured (raw)"))
        ts, es, _ = mi.stage_series(case[:3], False)
        ax.plot(ts, es * 100, color=C_MEAS, lw=0.9,
                label=L(f"境界に与えた値({mi.SMOOTH_S:g} 秒の移動平均)", f"prescribed ({mi.SMOOTH_S:g} s moving average)"))
        if finished(case):
            p = probe_series(case)
            ax.plot(p["AA3"][0], p["AA3"][1] * 100, color=C_CASE[case], lw=0.8, ls="--",
                    label=L("計算(計測点の位置)", "computed (at the gauge)"))
        ax.set_ylabel(L(f"{gname} の水位 (cm)", f"level at {gname} (cm)"))
        ax.legend(fontsize=7, loc="upper right")
        ax.grid(lw=0.3)
    ax = axs[2]
    t, eta, u = off_f["t"], off_f["eta"], off_f["u"]
    ulw = eta * math.sqrt(9.8 / mi.H_OFF)
    ax.plot(t, u * 100, color=C_MEAS, lw=0.6, label=L("計測 U-AA3", "measured U-AA3"))
    ax.plot(t, ulw * 100, color="#d62728", lw=0.9, ls="--",
            label=L("進行波の長波の関係 η √(g/h)", "progressive long wave η √(g/h)"))
    ax.set_ylabel(L("AA3 の流速 (cm/s)", "velocity at AA3 (cm/s)"))
    ax.set_xlabel(L("時刻 (s)", "time (s)"))
    ax.legend(fontsize=7, loc="lower right")
    ax.grid(lw=0.3)
    axs[0].set_title(L("(a) 固定床実験の沖 AA3", "(a) offshore AA3, fixed-bed test"), loc="left", fontsize=9)
    axs[1].set_title(L("(b) 移動床実験の沖 H2(AA3 と同じ位置)", "(b) offshore H2 (same place as AA3), movable-bed test"),
                     loc="left", fontsize=9)
    axs[2].set_title(L("(c) AA3 の流速の計測(この例題では使わない)", "(c) measured velocity at AA3 (not used here)"),
                     loc="left", fontsize=9)
    axs[2].set_xlim(0, 240)
    savefig(fig, "offshore.webp")


def gauge_stats(case, har, win=None):
    win = win or T_CMP
    p = probe_series(case)
    out = {}
    for g in GAUGES9:
        t, eta, u, v, _ = p[g]
        tm = har["t"]
        sel = (tm >= win[0]) & (tm <= win[1])
        r = {}
        for key, sim in (("eta", eta), ("u", u), ("v", v)):
            obs = har[f"{key}_{g}"][sel]
            c = np.interp(tm[sel], t, sim)
            r["rmse_" + key] = float(np.sqrt(np.mean((c - obs) ** 2)))
        obs_s = mi.smooth(tm, har[f"eta_{g}"], 1.0)[sel]
        r["max_obs"] = float(obs_s.max())
        r["max_calc"] = float(np.interp(tm[sel], t, eta).max())
        out[g] = r
    return out


def fig_gauges(cases, name, comps=("eta", "u", "v")):
    _, _, har, _ = meas()
    have = [c for c in cases if finished(c)]
    if not have:
        return
    ps = {c: probe_series(c) for c in have}
    nc = len(comps)
    fig, axs = plt.subplots(9, nc, figsize=(3.3 * nc + 0.6, 13.5), sharex=True, squeeze=False)
    lab = {"eta": L("水位 (cm)", "level (cm)"), "u": L("u (m/s)", "u (m/s)"), "v": L("v (m/s)", "v (m/s)")}
    for i, g in enumerate(GAUGES9):
        for k, comp in enumerate(comps):
            ax = axs[i, k]
            sc = 100.0 if comp == "eta" else 1.0
            ax.plot(har["t"], har[f"{comp}_{g}"] * sc, color=C_MEAS, lw=0.5, label=L("計測", "measured"))
            for c in have:
                t, eta, u, v, _ = ps[c][g]
                y = {"eta": eta, "u": u, "v": v}[comp] * sc
                ax.plot(t, y, color=C_CASE[c], lw=0.8, label=NAME[c])
            ax.set_xlim(0, 120)
            if comp == "eta":
                ax.set_ylim(-4, 15)
            else:
                ax.set_ylim(-1.2, 1.2)
            ax.grid(lw=0.3)
            ax.text(0.02, 0.92, g, transform=ax.transAxes, fontsize=8, va="top")
            if i == 0:
                ax.set_title(lab[comp], fontsize=9)
            if i == 8:
                ax.set_xlabel(L("時刻 (s)", "time (s)"))
    axs[0, 0].legend(fontsize=6.5, loc="upper right")    # A04 の右上は 80 秒より後で水位が低く、線に重ならない
    fig.tight_layout(h_pad=0.3, w_pad=0.6)
    savefig(fig, name)


def fig_flow(case="fix"):
    if not finished(case):
        return
    nx, ny, dx, _ = grid(case)
    X = (np.arange(nx) + 0.5) * dx
    Y = (np.arange(ny) + 0.5) * dx
    mask = read_mask(case)
    i0, i1 = int(22.1 / dx), nx
    j0, j1 = int(3.0 / dx), int(13.0 / dx)
    fig, axs = plt.subplots(1, 3, figsize=(11.5, 4.3), sharey=True)
    for ax, t in zip(axs, (30, 40, 50)):
        k = file_at(case, t)
        h = read_bil(case, "H" + k)
        u = read_bil(case, "u" + k)
        v = -read_bil(case, "v" + k)
        sp = np.where(mask & (h > 1e-3), np.hypot(u, v), np.nan)
        im = ax.pcolormesh(X[i0:i1], Y[j0:j1], sp[j0:j1, i0:i1], cmap="viridis", vmin=0, vmax=1.2, shading="nearest")
        st = max(1, int(round(0.4 / dx)))
        sl = (slice(j0, j1, st), slice(i0, i1, st))
        move = (np.isfinite(sp) & (sp >= 0.02))[sl]              # 乾いたセルと 2 cm/s 未満は矢印を描かない
        xq, yq = np.meshgrid(X[i0:i1:st], Y[j0:j1:st])
        ax.quiver(xq[move], yq[move], u[sl][move], v[sl][move], scale=12, width=0.003, color="w")
        draw_breakwaters(ax, color="#d9d9d9")
        ax.set_aspect("equal")
        ax.set_xlim(X[i0], mi.LX)
        ax.set_ylim(Y[j0], Y[j1 - 1])
        ax.set_title(L(f"{t} 秒", f"{t} s"), fontsize=9)
        ax.set_xlabel("x (m)")
    axs[0].set_ylabel("y (m)")
    cb = fig.colorbar(im, ax=axs, shrink=0.8, pad=0.01)
    cb.set_label(L("流速 (m/s)", "speed (m/s)"))
    savefig(fig, "flow.webp")


def bed_panel(ax, field_x, field_y, field, title, levels):
    cmap = plt.get_cmap("RdBu_r")                 # 侵食が青、堆積が赤(データ説明の図-2 と同じ向き)
    im = ax.pcolormesh(field_x, field_y, field * 100, cmap=cmap, vmin=-levels, vmax=levels, shading="nearest")
    draw_breakwaters(ax)
    ax.set_aspect("equal")
    ax.set_xlim(mi.BED[0], mi.BED[1])
    ax.set_ylim(mi.BED[2], mi.BED[3])
    ax.set_title(title, fontsize=8.5)
    return im


def fig_bedchange(cases, name):
    X, Y, d1, d2, mean = bed_points()
    xs = np.unique(X)
    ys = np.unique(Y)
    # 二次流の項と、沈降の係数の感度: 計測の平均と比べ、港の中ほどの枠を描く
    sec = name in ("bedchange_sec.webp", "bedchange_beta.webp")
    if name == "bedchange.webp":
        panels = [(xs, ys, d1.reshape(len(xs), len(ys)).T, L("計測 1 回目", "measured, run 1")),
                  (xs, ys, d2.reshape(len(xs), len(ys)).T, L("計測 2 回目", "measured, run 2"))]
    elif sec:
        panels = [(xs, ys, mean.reshape(len(xs), len(ys)).T, L("計測(2 回の平均)", "measured (mean of 2)"))]
    else:
        panels = []
    for c in cases:
        if not finished(c):
            continue
        nx, ny, dx, _ = grid(c)
        dz, _ = model_bed(c)
        i0, i1 = int(round(mi.BED[0] / dx)), int(round(mi.BED[1] / dx))
        j0, j1 = int(round(mi.BED[2] / dx)), int(round(mi.BED[3] / dx))
        gx = (np.arange(i0, i1) + 0.5) * dx
        gy = (np.arange(j0, j1) + 0.5) * dx
        panels.append((gx, gy, dz[j0:j1, i0:i1], NAME[c]))
    if not panels:
        return
    n = len(panels)
    ncol = min(n, 4 if name == "bedchange.webp" else 3)
    nrow = math.ceil(n / ncol)
    fig, axs = plt.subplots(nrow, ncol, figsize=(3.0 * ncol + 0.8, 3.1 * nrow), squeeze=False, sharex=True, sharey=True)
    for k, (px, py, f, title) in enumerate(panels):
        ax = axs[k // ncol, k % ncol]
        if sec and len(title) > 34 and " " in title:   # 長い英語の題は 2 行に(下の段の 2 つの題が重ならない)
            title = textwrap.fill(title, 34)
        im = bed_panel(ax, px, py, f, title, 3.0)
        if sec:                                    # 港の中ほどの 12 点(計測点の間隔の半分の外まで)
            x0, x1, y0, y1 = CENTRE
            ax.add_patch(plt.Rectangle((x0 - 0.2, y0 - 0.2), x1 - x0 + 0.4, y1 - y0 + 0.4, fill=False, ls="--", lw=1.0,
                                       ec="k"))
    for k in range(n, nrow * ncol):
        axs[k // ncol, k % ncol].axis("off")
        axs[k // ncol - 1, k % ncol].tick_params(labelbottom=True)   # 下が空いた列は上のパネルに x の目盛りを
    cb = fig.colorbar(im, ax=axs, shrink=0.85, pad=0.03 if sec else 0.01)   # sec: 右端のパネルの題がバーに掛からない
    cb.set_label(L("地形変化 (cm。+ 堆積、− 侵食)", "bed change (cm; + deposition, − erosion)"))
    savefig(fig, name)


def fig_bedwide(cases=("mov_ik", "mov_lin")):
    """移動床の外(沖の棚)も含む地形変化。色は ± 3 mm で飽和させ、薄く広く積もる砂を見る"""
    have = [c for c in cases if finished(c)]
    if not have:
        return
    fig, axs = plt.subplots(1, len(have), figsize=(5.6 * len(have) + 0.8, 4.2), squeeze=False, sharey=True)
    for ax, c in zip(axs[0], have):
        nx, ny, dx, _ = grid(c)
        dz, _ = model_bed(c)
        X = (np.arange(nx) + 0.5) * dx
        Y = (np.arange(ny) + 0.5) * dx
        im = ax.pcolormesh(X, Y, dz * 1000, cmap="RdBu_r", vmin=-3, vmax=3, shading="nearest")
        draw_breakwaters(ax)
        x0, x1, y0, y1 = mi.BED
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#00b894", lw=1.2, ls="--"))
        ax.set_xlim(14.0, mi.LX)
        ax.set_ylim(0, mi.LY)
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)")
        ax.set_title(NAME[c], fontsize=9)
    axs[0, 0].set_ylabel("y (m)")
    cb = fig.colorbar(im, ax=axs, shrink=0.85, pad=0.01, extend="both")
    cb.set_label(L("地形変化 (mm。± 3 mm で色を飽和)", "bed change (mm; colours saturate at ± 3 mm)"))
    savefig(fig, "bedchange_wide.webp")


def fig_concentration(cases=("mov_ik", "mov_lin")):
    have = [c for c in cases if finished(c)]
    if not have:
        return
    times = (40, 50, 60)
    fig, axs = plt.subplots(len(have), 3, figsize=(10.5, 3.3 * len(have)), squeeze=False, sharex=True, sharey=True)
    for r, c in enumerate(have):
        nx, ny, dx, _ = grid(c)
        X = (np.arange(nx) + 0.5) * dx
        Y = (np.arange(ny) + 0.5) * dx
        mask = read_mask(c)
        for k, t in enumerate(times):
            n = file_at(c, t)
            h = read_bil(c, "H" + n)
            hs = read_bil(c, "Hs" + n)
            cc = np.where(mask & (h > 1e-3), hs / np.maximum(h + hs, 1e-9) * 100, np.nan)
            ax = axs[r, k]
            im = ax.pcolormesh(X, Y, cc, cmap="YlOrBr", vmin=0, vmax=2.0, shading="nearest")
            draw_breakwaters(ax)
            ax.set_aspect("equal")
            ax.set_xlim(mi.BED[0], mi.BED[1])
            ax.set_ylim(mi.BED[2], mi.BED[3])
            ax.set_title(f"{NAME[c]}  {t} " + L("秒", "s"), fontsize=8.5)
    cb = fig.colorbar(im, ax=axs, shrink=0.85, pad=0.01)
    cb.set_label(L("浮遊砂の体積濃度 (%)", "suspended volume concentration (%)"))
    savefig(fig, "concentration.webp")


def fig_volumes(rows, calib):
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.6), gridspec_kw={"width_ratios": [2.6, 1.0]})
    ax = axs[0]
    labels = [r[0] for r in rows]
    w = 0.8 / len(rows)
    xs = np.arange(3)
    for k, (lab, vol, col) in enumerate(rows):
        e = [vol[r][0] * 1000 for r in range(3)]
        d = [vol[r][1] * 1000 for r in range(3)]
        ax.bar(xs + (k - (len(rows) - 1) / 2) * w, d, w * 0.95, color=col, label=lab)
        ax.bar(xs + (k - (len(rows) - 1) / 2) * w, [-v for v in e], w * 0.95, facecolor="none", edgecolor=col,
               hatch="////", lw=0.8)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(xs)
    ax.set_xticklabels(REGION_NAMES)
    ax.set_ylabel(L("堆積量(上、塗り)・侵食量(下、斜線) (L)", "deposition (up, filled), erosion (down, hatched) (L)"))
    ax.legend(fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.09))
    ax.grid(axis="y", lw=0.3)
    ax.set_title(L("(a) 区域ごとの体積(計測点で集計。かさ)", "(a) volumes by region (at survey points; bulk)"),
                 loc="left", fontsize=9)
    ax = axs[1]
    if calib:
        es, ev, dv, te, td = zip(*calib)
        col = C_CASE["mov_lin"]
        ax.plot(es, [v * 1000 for v in ev], "o-", color=col, label=L("侵食量(計算)", "erosion (computed)"))
        ax.plot(es, [v * 1000 for v in dv], "s--", color=col, mfc="none", label=L("堆積量(計算)", "deposition (computed)"))
        ax.axhline(te[0] * 1000, color=C_MEAS, ls="-", lw=0.8, label=L("侵食量(計測)", "erosion (measured)"))
        ax.axhline(td[0] * 1000, color=C_MEAS, ls=":", lw=1.0, label=L("堆積量(計測)", "deposition (measured)"))
        ax.set_xscale("log")
        ax.set_yscale("log")
        plain = FuncFormatter(lambda v, _: f"{v:g}")          # 対数の軸の目盛りを 10 の累乗でなく数で書く
        ax.xaxis.set_major_locator(FixedLocator(es))
        ax.yaxis.set_major_locator(FixedLocator([10, 20, 30, 50, 70, 100, 150]))
        for a in (ax.xaxis, ax.yaxis):
            a.set_minor_locator(NullLocator())
            a.set_major_formatter(plain)
        ax.set_xlabel("susp_esa")
        ax.set_ylabel(L("体積 (L。計測点で集計)", "volume (L; at survey points)"))
        ax.legend(fontsize=6.5, loc="upper left")
        ax.grid(lw=0.3, which="both")
    else:
        ax.set_axis_off()
        ax.text(0.5, 0.5, L("感度のケース(make sens)の\n計算の後に描く", "drawn after the sensitivity\ncases (make sens)"),
                ha="center", va="center", fontsize=8, transform=ax.transAxes)
    ax.set_title(L("(b) 線形の式の係数と侵食量・堆積量", "(b) coefficient of the linear law and volumes"), loc="left",
                 fontsize=9)
    fig.tight_layout()
    savefig(fig, "volumes.svg")


# ---------------------------------------------------------------- 数表
def main():
    _, _, har, _ = meas()
    print("## Table 1 Water levels and velocities at the 9 points in the harbor (25 to 100 s)")
    fixrows = []                                   # 表 4 の行(9 点の平均)
    for c in ("fix", "fix_raw", "fix_corner", "fix_dx5"):
        if not finished(c):
            continue
        st = gauge_stats(c, har)
        print(f"\n### {c}\n| Point | Max. water level, measured (cm) | computed (cm) | RMSE level (cm) | RMSE u (m/s) | "
              "RMSE v (m/s) |\n|---|---|---|---|---|---|")
        for g in GAUGES9:
            r = st[g]
            print(f"| {g} | {r['max_obs'] * 100:.1f} | {r['max_calc'] * 100:.1f} | {r['rmse_eta'] * 100:.2f} | "
                  f"{r['rmse_u']:.3f} | {r['rmse_v']:.3f} |")
        m = {k: np.mean([st[g][k] for g in GAUGES9]) for k in st[GAUGES9[0]]}
        print(f"| Mean | {m['max_obs'] * 100:.1f} | {m['max_calc'] * 100:.1f} | {m['rmse_eta'] * 100:.2f} | "
              f"{m['rmse_u']:.3f} | {m['rmse_v']:.3f} |")
        late = gauge_stats(c, har, T_LATE)         # 沖の短い周期の振動が港に届く後半
        late_eta = np.mean([late[g]["rmse_eta"] for g in GAUGES9])
        if not fixrows:                            # 計測の行(1 秒の移動平均の最大の水位。どのケースでも同じ)
            fixrows.append(f"| measured | {m['max_obs'] * 100:.1f} | — | — | — | — |")
        fixrows.append(f"| {c} | {m['max_calc'] * 100:.1f} | {m['rmse_eta'] * 100:.2f} | {m['rmse_u']:.3f} | "
                       f"{m['rmse_v']:.3f} | {late_eta * 100:.2f} |")
    X, Y, d1, d2, mean = bed_points()
    reg = regions(X, Y)
    use = ~on_breakwater(X, Y)                     # 防波堤の中の点は計測・計算とも外す
    d1, d2, mean = (np.where(use, d, np.nan) for d in (d1, d2, mean))
    hc = (X >= CENTRE[0]) & (X <= CENTRE[1]) & (Y >= CENTRE[2]) & (Y <= CENTRE[3])   # 港の中ほどの 12 点
    print("\n## Table 2 Volumes of the bed change (summed at the survey points; L = 0.001 m³, bulk)")
    print("| Case | Erosion outside | inside | tips | total | Deposition outside | inside | tips | total |\n"
          "|---|---|---|---|---|---|---|---|---|")
    rows = []
    stats = []                                     # 表 3 の行
    movrows = []                                   # 表 5 の行
    # 計測の行のラベルは図と数表の両方に使うので (ja, en) の組にし、図は L(*組)、数表(端末)は英語の要素を使う
    for pair, v, col in ((("計測 1 回目", "measured run 1"), d1, C_MEAS), (("計測 2 回目", "measured run 2"), d2, C_MEAS2),
                         (("計測(2 回の平均)", "measured (mean of 2)"), mean, None)):
        lab = pair[1]
        vol = volumes(v, reg)
        if col is not None:
            rows.append((L(*pair), vol, col))
        print(f"| {lab} | " + " | ".join(f"{vol[r][0] * 1000:.1f}" for r in range(4)) + " | " +
              " | ".join(f"{vol[r][1] * 1000:.1f}" for r in range(4)) + " |")
        stats.append(f"| {lab} | {np.nanmin(v) * 100:.2f} | {np.nanmax(v) * 100:.2f} | — | — | — | — |")
    movrows.append(f"| {lab} | {vol[3][0] * 1000:.1f} | {vol[3][1] * 1000:.1f} | {vol[1][1] * 1000:.1f} | "
                   f"{np.nanmin(mean) * 100:.2f} | {np.nanmax(mean) * 100:.2f} | {np.nanmean(mean[hc]) * 100:.2f} | — | — |")
    target, target_dep = vol[3]                    # 計測(2 回の平均)の侵食量・堆積量
    calib = []
    for c in ("mov_ik", "mov_lin", "mov_bl", "mov_ik_nobl", "mov_ik_beta", "mov_vr_beta", "mov_lin_half", "mov_lin_dbl",
              "mov_lin_b2", "mov_lin_sec", "mov_lin_ssec", "mov_lin_ssec_sat", "mov_lin_dx5"):
        if not finished(c):
            continue
        dz, susp = model_bed(c)
        v = at_points(c, dz, X, Y)
        ok = np.isfinite(v) & np.isfinite(mean)
        vol = volumes(np.where(ok, v, np.nan), reg)
        if c in ("mov_ik", "mov_lin", "mov_bl", "mov_ik_nobl"):
            rows.append((NAME[c], vol, C_CASE[c]))
        cor = float(np.corrcoef(v[ok], mean[ok])[0, 1])
        rmse = float(np.sqrt(np.mean((v[ok] - mean[ok]) ** 2)))
        print(f"| {c} | " + " | ".join(f"{vol[r][0] * 1000:.1f}" for r in range(4)) + " | " +
              " | ".join(f"{vol[r][1] * 1000:.1f}" for r in range(4)) + " |")
        outside = outside_deposit(c)
        stats.append(f"| {c} | {np.nanmin(v[ok]) * 100:.2f} | {np.nanmax(v[ok]) * 100:.2f} | {cor:.2f} | {rmse * 100:.2f} | "
                     f"{susp * 1000:.1f} | {outside * 1000:.1f} |")
        movrows.append(f"| {c} | {vol[3][0] * 1000:.1f} | {vol[3][1] * 1000:.1f} | {vol[1][1] * 1000:.1f} | "
                       f"{np.nanmin(v[ok]) * 100:.2f} | {np.nanmax(v[ok]) * 100:.2f} | {np.nanmean(v[hc & ok]) * 100:.2f} | "
                       f"{cor:.2f} | {outside * 1000:.1f} |")
        if c in ("mov_lin", "mov_lin_half", "mov_lin_dbl"):
            f = 0.5 if c.endswith("half") else 2.0 if c.endswith("dbl") else 1.0
            calib.append((mi.ESA * f, vol[3][0], vol[3][1], target, target_dep))
    print("\n## Table 3 Indicators of the bed change at the survey points (the correlation and the RMSE are against the mean "
          "of the two measured runs) and the destination of the computed sand")
    print("| Case | Max erosion (cm) | Max deposition (cm) | Correlation | RMSE (cm) | In suspension at the end (L) | "
          "Deposited outside the movable bed (L) |\n"
          "|---|---|---|---|---|---|---|")
    print("\n".join(stats))
    print(f"\n## Table 4 Sensitivity of the fixed bed (mean of the 9 points in the harbor; {T_CMP[0]:g} to {T_CMP[1]:g} s, "
          f"the last column {T_LATE[0]:g} to {T_LATE[1]:g} s; the measured maximum water level is the 1 s moving average)")
    print(f"| Case | Max water level (cm) | RMSE water level (cm) | RMSE u (m/s) | RMSE v (m/s) | "
          f"RMSE water level {T_LATE[0]:g} to {T_LATE[1]:g} s (cm) |\n"
          "|---|---|---|---|---|---|")
    print("\n".join(fixrows))
    print("\n## Table 5 Sensitivity of the movable bed (summed at the survey points; L, bulk; the deposition outside the "
          "movable bed is summed over the cells)")
    print("| Case | Eroded (L) | Deposited (L) | Deposited inside the harbor (L) | Max erosion (cm) | Max deposition (cm) | "
          "Middle of the harbor (cm) | Correlation | Deposited outside the movable bed (L) |\n"
          "|---|---|---|---|---|---|---|---|---|")
    print("\n".join(movrows))
    print(f"\nMeasured eroded volume (mean of the two runs, total): {target * 1000:.1f} L")
    calib.sort()
    fig_setup()
    fig_offshore()
    fig_gauges(["fix"], "gauges.webp")
    fig_gauges(["fix", "fix_raw", "fix_dx5"], "gauges_sens.webp", comps=("eta",))
    fig_flow()
    fig_bedchange(["mov_ik", "mov_lin"], "bedchange.webp")
    fig_bedchange(["mov_bl", "mov_ik_nobl", "mov_lin_half", "mov_lin_dbl", "mov_lin_b2", "mov_lin_dx5"],
                  "bedchange_sens.webp")
    fig_bedchange(["mov_ik", "mov_ik_beta", "mov_vr_beta"], "bedchange_beta.webp")
    fig_bedchange(["mov_lin", "mov_lin_sec", "mov_lin_ssec", "mov_lin_ssec_sat"], "bedchange_sec.webp")
    fig_bedwide()
    fig_concentration()
    fig_volumes(rows, calib)


if __name__ == "__main__":
    main()
