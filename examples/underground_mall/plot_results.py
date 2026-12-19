#!/usr/bin/env python3
"""examples/underground_mall の図を描く(先に make run・make fine で計算しておく)。

  python3 plot_results.py        # 日本語版 → figs/
  python3 plot_results.py en     # 英語版   → en/figs/

  figs/setup.png    計算する 1 枚の格子(展開配置)、各階の平面と階段・斜路、階の高さ
  figs/stack.png    各階を同じ場所に重ねた鳥瞰(基本ケースの 30 分と 90 分の水深)
  figs/maps.png     各階の最大水深(基本ケース)
  figs/inflow.png   地上の入口の水深、階段の幅 1 m あたりの流量、各階に入った水の量(基本ケース)
  figs/floors.png   各階の最も高い水位と天井(基本ケース、流入 3 倍の big と、天井で閉じる開度ルールを外した bigopen)
  figs/evac.png     避難の目安と車の浸水に達する時刻(基本ケース)
  figs/cases.png    止水板・堰の係数・格子によって地下に入る水の量がどう変わるか
最後に README の表の数値を画面に書く。
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_data as GD  # noqa: E402

EN = "en" in sys.argv[1:]


def T(ja, en):
    return en if EN else ja


FIGDIR = os.path.join(HERE, "en/figs" if EN else "figs")
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
os.makedirs(FIGDIR, exist_ok=True)

# 色(階は固定の順で塗る。カテゴリの 1〜6 番)
INK, INK2, GRID, BG = "#191919", "#666666", "#d9d9d9", "#efefef"
FCOL = {"G": "#257de0", "B1": "#f47230", "B2": "#00b894", "B3": "#f2a600", "P1": "#ee7fac", "P2": "#008a17"}
FNAME = {"G": T("地上 G", "ground G"), "B1": T("地下街 B1", "mall B1"), "B2": T("改札階 B2", "concourse B2"),
         "B3": T("ホーム B3", "platform B3"), "P1": T("駐車場 P1", "parking P1"), "P2": T("駐車場 P2", "parking P2")}
FLOOR_Z = {"G": 0.0, "B1": GD.ZB1, "B2": GD.ZB2, "B3": GD.ZB3, "P1": GD.ZP1, "P2": GD.ZP2}
DEPTH = plt.get_cmap("Blues")
G_ACC = 9.8
Q_STAIR = 0.11        # 階段の幅 1 m あたりの流量の目安 (m3/s/m。国交省告示第 871 号)
H_EVAC = 0.30         # 水深の目安 (m。同上・石垣ら 2005)
CAR = (0.30, 0.60)    # 車のドアの下端(0.32 m。馬場ら 2010)に近い・セダンが浮き始める(JAF 2014)水深の目安 (m)


def style(ax):
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ---------------------------------------------------------------------- 読み込み
class Case:
    def __init__(self, name):
        self.name = name
        self.dir = os.path.join(HERE, "result_%s" % name)
        self.dx = 1.0 if name == "1m" else 2.0
        self.data = os.path.join(HERE, "data_1m" if name == "1m" else "data_2m")
        self.g = GD.build(self.dx)
        self.ok = os.path.exists(os.path.join(self.dir, "H9999.txt"))
        self._h = {}

    def ledger(self, k):
        a = np.loadtxt(os.path.join(self.dir, "structures", "culvert%04d.csv" % k), delimiter=",", comments="#")
        return a

    def ledgers(self):
        return {ln["name"]: self.ledger(k) for k, ln in enumerate(GD.LINKS, start=1)}

    def times(self):
        out = []
        for line in open(os.path.join(self.dir, "FILENUMBER.csv")):
            if line.startswith("#"):
                continue
            tok = [t.strip() for t in line.split(",")]
            if len(tok) >= 3 and tok[0].isdigit() and int(tok[0]) < 9998:
                out.append((int(tok[0]), float(tok[2])))
        return out

    def h(self, n):
        if n not in self._h:
            self._h[n] = np.loadtxt(os.path.join(self.dir, "H%04d.txt" % n))
        return self._h[n]

    def block(self, a, floor):
        """格子の配列から、階の平面の全体(nyf × nxf)の配列。使う範囲の外は 0"""
        return GD.to_plan(np.asarray(a, dtype=float), floor, self.dx)

    def floor_mask(self, floor):
        return self.block(np.array(self.g["mask"]), floor) > 0

    def floor_z(self, floor):
        return self.block(np.array(self.g["z"]), floor)


def rep_cell(case, ln):
    """リンクの代表セル(取水側のセル群の先頭)の (i, j)(1 スタート)"""
    return GD.rect_cells(ln["src"], case.g)[0]


def stalls(floor):
    """駐車場の区画の中心 (x, y)(m)。区画 2.5 m × 5 m を壁沿いに並べる"""
    pts = []
    rows = {"P1": [(97.0, 166.0, 196.0), (133.0, 146.0, 186.0)],
            "P2": [(97.0, 146.0, 196.0), (133.0, 146.0, 196.0)]}[floor]
    for (yc, x1, x2) in rows:
        x = x1 + 1.25
        while x < x2:
            pts.append((x, yc))
            x += 2.5
    return pts


# ---------------------------------------------------------------------- 図 1: 構成
LABEL_OFF = {("E7", "dst"): (-12, 9), ("S2", "dst"): (3, -4), ("S1", "dst"): (-4, -4), ("S3", "src"): (-10, -4)}

def fig_setup(case):
    fig = plt.figure(figsize=(12, 10.2), dpi=150)
    # (a) 計算する 1 枚の格子
    ax = fig.add_axes([0.05, 0.685, 0.60, 0.265])
    m = np.array(case.g["mask"], float)
    rgb = np.ones(m.shape + (3,)) * np.array(matplotlib.colors.to_rgb(BG))
    for f in GD.FLOORS:
        x0, x1, y0, y1 = GD.BOX[f]
        px, py = GD.PLACE[f]
        i0, j0 = int(round(px / case.dx)), int(round(py / case.dx))
        nbx, nby = int(round((x1 - x0) / case.dx)), int(round((y1 - y0) / case.dx))
        blk = m[j0:j0 + nby, i0:i0 + nbx] > 0
        sub = rgb[j0:j0 + nby, i0:i0 + nbx]
        sub[blk] = matplotlib.colors.to_rgb(FCOL[f])
        ax.text(px + (x1 - x0) / 2, py + (y1 - y0) / 2, FNAME[f], ha="center", va="center", fontsize=9, color=INK,
                bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.0))
    ax.imshow(rgb, extent=(0, m.shape[1] * case.dx, m.shape[0] * case.dx, 0), interpolation="nearest")
    ax.set_xlim(0, m.shape[1] * case.dx); ax.set_ylim(140, 0)
    ax.set_yticks([0, 70, 140])
    ax.set_xlabel(T("x (m)(Δx = 2 m の 1 枚の格子。色のない所は領域マスクの外)", "x (m) (one grid, Δx = 2 m; uncoloured = outside the region mask)"),
                  color=INK2, fontsize=9)
    ax.set_title(T("(a) 計算する 1 枚の格子: 6 つの階を、それぞれの使う範囲を切り出して並べる",
                   "(a) The one grid that is computed: six floors, each cut to the area it uses, placed side by side"),
                 loc="left", fontsize=10.5, color=INK)
    # (b) 階の高さ(床から天井まで)
    ax = fig.add_axes([0.71, 0.685, 0.25, 0.265])
    order = ["G", "P1", "B1", "P2", "B2", "B3"]
    for k, f in enumerate(order):
        lo = FLOOR_Z[f]
        hi = GD.CEIL.get(f, lo + 3.0)
        ax.bar(k, hi - lo, bottom=lo, width=0.6, color=FCOL[f], alpha=0.35 if f != "G" else 0.0,
               edgecolor=FCOL[f], linewidth=1.2)
        ax.plot([k - 0.3, k + 0.3], [lo, lo], color=FCOL[f], lw=2.5)
        if f == "B3":
            ax.plot([k - 0.3, k + 0.3], [GD.ZTR, GD.ZTR], color=FCOL[f], lw=1.2, ls=":")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([FNAME[f].replace(" ", "\n") for f in order], fontsize=T(7.5, 6.5))
    ax.set_ylim(-18, 1)
    ax.set_ylabel(T("標高 (m)", "elevation (m)"), color=INK2, fontsize=9)
    ax.tick_params(axis="y", labelsize=8)
    style(ax); ax.grid(axis="x", visible=False)
    ax.set_title(T("(b) 各階の床(太線)と天井(箱の上)", "(b) Floor (thick line) and ceiling (top of box)"),
                 loc="left", fontsize=10, color=INK)
    # (c) 各階の平面と、階段・斜路
    lv = {ln["name"]: ln for ln in GD.LINKS}
    for k, f in enumerate(GD.FLOORS):
        r, c = divmod(k, 3)
        ax = fig.add_axes([0.05 + c * 0.31, 0.355 - r * 0.30, 0.28, 0.24])
        fm = case.floor_mask(f)
        img = np.where(fm, 1.0, np.nan)
        cm2 = matplotlib.colors.ListedColormap([FCOL[f]]); cm2.set_bad(BG)
        ax.imshow(np.ma.masked_invalid(img), cmap=cm2, alpha=0.35, extent=(0, 200, 140, 0), interpolation="nearest")
        for ln in GD.LINKS:
            for side, mk in (("src", "v"), ("dst", "o")):
                fl, x1, x2, y1, y2 = ln[side]
                if fl != f:
                    continue
                ax.plot((x1 + x2) / 2, (y1 + y2) / 2, mk, ms=6, color=INK, mfc="white" if side == "dst" else INK, mew=1.0)
                dxl, dyl = LABEL_OFF.get((ln["name"], side), (3, -3))
                ax.text((x1 + x2) / 2 + dxl, (y1 + y2) / 2 + dyl, ln["name"], fontsize=7.5, color=INK)
        if f in ("P1", "P2"):
            p = np.array(stalls(f))
            ax.plot(p[:, 0], p[:, 1], "s", ms=2.2, color=INK2)
        ax.set_xlim(0, 200); ax.set_ylim(140, 0)
        ax.set_xticks([0, 100, 200]); ax.set_yticks([0, 70, 140])
        ax.tick_params(labelsize=7.5)
        ceil = GD.CEIL.get(f)
        sub = T("床 %.1f m" % FLOOR_Z[f], "floor %.1f m" % FLOOR_Z[f]) if f != "G" else T("地盤 +0.15〜−0.13 m", "ground +0.15 to −0.13 m")
        if ceil is not None:
            sub += T("、天井 %.1f m" % ceil, ", ceiling %.1f m" % ceil)
        ax.set_title("(%s) %s  %s" % ("cdefgh"[k], FNAME[f], sub), loc="left", fontsize=9, color=INK)
    fig.text(0.05, 0.008, T("▼ 上の階の入口(代表セル)   ○ 下の階の出口   ■ 駐車場の区画(車)。"
                            "E1〜E6 地下街の出入口、E7 地下鉄の出入口、S1〜S4 駅の中の階段、R1・R2 駐車場の斜路",
                            "▼ entrance on the upper floor (representative cell)   ○ outlet on the lower floor   "
                            "■ parking stalls (cars). E1–E6 mall entrances, E7 subway entrance, S1–S4 station stairs, "
                            "R1, R2 parking ramps"), fontsize=8.5, color=INK2)
    fig.savefig(os.path.join(FIGDIR, "setup.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------- 図 2: 重ねた鳥瞰
def fig_stack(case, minutes=(30, 90)):
    """各階を同じ場所に重ねた鳥瞰。階の間隔は実際の高さに比例させず等間隔にする(重なって見えなくなるため)"""
    from mpl_toolkits.mplot3d import proj3d
    times = dict((round(t / 60), n) for n, t in case.times())
    order = ["B3", "B2", "P2", "B1", "P1", "G"]          # 低い階から描く
    dz = {f: -6.0 * k for k, f in enumerate(reversed(order))}
    wet_cm = matplotlib.colors.LinearSegmentedColormap.from_list("wet", DEPTH(np.linspace(0.35, 1.0, 64)))
    norm = Normalize(0, 1.0)
    fig = plt.figure(figsize=(12, 7.6), dpi=150)
    axes = []
    for k, mn in enumerate(minutes):
        ax = fig.add_axes([0.10 + k * 0.45, 0.07, 0.47, 0.88], projection="3d")
        ax.computed_zorder = False
        h = case.h(times[mn])
        zo = 1
        for f in order:
            hb = case.block(h, f)
            fm = case.floor_mask(f)
            st = max(1, int(round(4.0 / case.dx)))         # 4 m ごとに間引いて描く
            hs, ms = hb[::st, ::st], fm[::st, ::st]
            ny, nx = hs.shape
            X, Y = np.meshgrid(np.linspace(0, 200, nx + 1), np.linspace(0, 140, ny + 1))
            Z = np.full(X.shape, dz[f])
            fc = wet_cm(norm(np.clip(hs, 0, 1)))
            dry = hs < 0.01
            fc[dry] = (0.88, 0.88, 0.88, 1.0)
            fc[~ms] = (0, 0, 0, 0)
            ax.plot_surface(X, Y, Z, facecolors=fc, shade=False, rstride=1, cstride=1, linewidth=0,
                            antialiased=False, zorder=zo)
            zo += 1
        ax.set_xlim(0, 200); ax.set_ylim(140, 0); ax.set_zlim(-31, 0.5)
        ax.set_box_aspect((200, 140, 300))
        ax.view_init(elev=22, azim=-58)
        ax.set_axis_off()
        fig.text(0.10 + k * 0.45 + 0.235, 0.90, T("%d 分" % mn, "%d min" % mn), fontsize=12, color=INK, ha="center")
        axes.append(ax)
    fig.canvas.draw()
    ax = axes[0]
    for f in order:
        fm = case.floor_mask(f)
        cols = np.nonzero(fm.any(axis=0))[0]
        rows = np.nonzero(fm.any(axis=1))[0]
        x1 = (cols.max() + 1) * case.dx
        yc = 0.5 * (rows.min() + rows.max() + 1) * case.dx
        xp, yp, _ = proj3d.proj_transform(x1, yc, dz[f], ax.get_proj())
        fx, fy = fig.transFigure.inverted().transform(ax.transData.transform((xp, yp)))
        lab = FNAME[f] + (T("(%.1f m)", " (%.1f m)") % FLOOR_Z[f] if f != "G" else "")
        fig.text(fx + 0.006, fy, lab, fontsize=8, color=INK, ha="left", va="center",
                 bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.5))
    sm = plt.cm.ScalarMappable(norm=norm, cmap=wet_cm)
    cax = fig.add_axes([0.40, 0.045, 0.20, 0.018])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.ax.tick_params(labelsize=8)
    fig.text(0.61, 0.045, T("水深 (m)。灰色 = 乾いた床", "water depth (m); grey = dry floor"), fontsize=9,
             color=INK2, va="bottom")
    fig.text(0.02, 0.965, T("各階を同じ場所に重ねて見る(基本ケース。階の間隔は実際の高さに比例しない)",
                            "Floors stacked at their places (base case; the spacing between floors is not to scale)"),
             fontsize=11, color=INK)
    fig.savefig(os.path.join(FIGDIR, "stack.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------- 図 3: 最大水深
def fig_maps(case):
    hm = np.loadtxt(os.path.join(case.dir, "H9999.txt"))
    fig = plt.figure(figsize=(12, 6.4), dpi=150)
    levels = [0.01, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.5]
    cm = matplotlib.colors.ListedColormap(DEPTH(np.linspace(0.15, 1.0, len(levels) - 1)))
    cm.set_bad(BG); cm.set_under(BG)
    norm = matplotlib.colors.BoundaryNorm(levels, cm.N)
    for k, f in enumerate(GD.FLOORS):
        r, c = divmod(k, 3)
        ax = fig.add_axes([0.05 + c * 0.30, 0.52 - r * 0.45, 0.27, 0.38])
        hb = np.ma.masked_where(~case.floor_mask(f), case.block(hm, f))
        im = ax.imshow(hb, cmap=cm, norm=norm, extent=(0, 200, 140, 0), interpolation="nearest")
        ax.set_xticks([0, 100, 200]); ax.set_yticks([0, 70, 140]); ax.tick_params(labelsize=7.5)
        mx = float(hb.max()) if hb.count() else 0.0
        ax.set_title("(%s) %s  %s" % ("abcdef"[k], FNAME[f], T("最大 %.2f m" % mx, "max %.2f m" % mx)),
                     loc="left", fontsize=9.5, color=INK)
    cax = fig.add_axes([0.94, 0.15, 0.012, 0.7])
    fig.colorbar(im, cax=cax, ticks=levels)
    cax.set_title(T("最大水深 (m)", "max depth\n(m)"), fontsize=8.5, color=INK2, loc="center", pad=6)
    fig.savefig(os.path.join(FIGDIR, "maps.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------- 図 4: 入口
def ground_series(case):
    """地上の入口ごとの (時刻 分, 代表セルの水深, 幅 1 m あたりの流量, 累積体積)"""
    L = case.ledgers()
    z = np.array(case.g["z"])
    out = {}
    for ln in GD.LINKS:
        a = L[ln["name"]]
        i, j = rep_cell(case, ln)
        depth = np.maximum(a[:, 5] - z[j - 1, i - 1], 0.0)
        depth[0] = 0.0
        out[ln["name"]] = (a[:, 1], depth, a[:, 2] / ln["B"], a[:, 3])
    return out


def fig_inflow(case):
    S = ground_series(case)
    fig = plt.figure(figsize=(12, 4.6), dpi=150)
    mall = ["E1", "E2", "E3", "E4", "E5", "E6"]
    col = {n: FCOL["B1"] for n in mall}                # 入口は行き先の階の色
    col.update({"E7": FCOL["B2"], "R1": FCOL["P1"]})
    # (a) 入口の水深
    ax = fig.add_axes([0.06, 0.14, 0.27, 0.72])
    for n in mall + ["E7", "R1"]:
        t, d, q, v = S[n]
        ax.plot(t, d, color=col[n], lw=1.0 if n in mall else 1.8, alpha=0.8 if n in mall else 1.0)
    ax.axhline(H_EVAC, color=INK2, lw=1.0, ls="--")
    ax.text(119, H_EVAC + 0.005, "0.3 m", ha="right", va="bottom", fontsize=8, color=INK2)
    ax.set_xlim(0, 120); ax.set_ylim(0, 0.5)
    ax.set_xlabel(T("時刻 (分)", "time (min)"), color=INK2)
    ax.set_ylabel(T("入口の前の地上の水深 (m)", "water depth on the street at the entrance (m)"), color=INK2)
    style(ax)
    ax.set_title(T("(a) 入口の前の水深", "(a) Depth in front of the entrances"), loc="left", fontsize=10.5, color=INK)
    # (b) 幅 1 m あたりの流量
    ax = fig.add_axes([0.39, 0.14, 0.25, 0.72])
    for n in mall + ["E7", "R1"]:
        t, d, q, v = S[n]
        ax.plot(t, q, color=col[n], lw=1.0 if n in mall else 1.8, alpha=0.8 if n in mall else 1.0)
    ax.axhline(Q_STAIR, color=INK2, lw=1.0, ls="--")
    ax.text(118, Q_STAIR + 0.004, T("0.11 m³/s/m(告示 871 号)", "0.11 m³/s/m (MLIT notice 871)"),
            ha="right", va="bottom", fontsize=8, color=INK2)
    ax.set_xlim(0, 120); ax.set_ylim(0, 0.27)
    ax.set_xlabel(T("時刻 (分)", "time (min)"), color=INK2)
    ax.set_ylabel(T("幅 1 m あたりの流量 (m³/s/m)", "discharge per metre of width (m³/s/m)"), color=INK2)
    style(ax)
    ax.set_title(T("(b) 階段・斜路を下る流量", "(b) Discharge down the stairs and ramp"), loc="left", fontsize=10.5, color=INK)
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], color=col["E1"], lw=1.2, label=T("地下街の出入口 E1〜E6", "mall entrances E1–E6")),
                       Line2D([], [], color=col["E7"], lw=1.8, label=T("地下鉄の出入口 E7(段差 0.3 m)", "subway entrance E7 (step 0.3 m)")),
                       Line2D([], [], color=col["R1"], lw=1.8, label=T("駐車場の斜路 R1", "parking ramp R1"))],
              loc="upper right", frameon=False, fontsize=8)
    # (c) 各階に入った水の量(台帳の累積体積から)
    ax = fig.add_axes([0.745, 0.14, 0.195, 0.72])
    inn = floor_inflows(case)
    ends = {f: inn[f][1][-1] for f in ["B1", "B2", "B3", "P1", "P2"]}
    ylab = spread(ends, 260.0)
    for f in ["B1", "B2", "B3", "P1", "P2"]:
        t, v = inn[f]
        ax.plot(t, v, color=FCOL[f], lw=1.8)
        ax.text(t[-1] + 1, ylab[f], FNAME[f], fontsize=8, color=INK, va="center")
    ax.set_xlim(0, 140)
    ax.set_xlabel(T("時刻 (分)", "time (min)"), color=INK2)
    ax.set_ylabel(T("階に入った水の量 − 出た量 (m³)", "volume in − out of the floor (m³)"), color=INK2)
    style(ax)
    ax.set_title(T("(c) 各階にある水の量", "(c) Volume held on each floor"), loc="left", fontsize=10.5, color=INK)
    fig.savefig(os.path.join(FIGDIR, "inflow.png"), facecolor="white")
    plt.close(fig)


def spread(vals, gap):
    """直接ラベルの縦位置を、重ならないように最小の間隔 gap で広げる"""
    order = sorted(vals, key=lambda k: vals[k])
    out, last = {}, -1e30
    for k in order:
        y = max(vals[k], last + gap)
        out[k] = y
        last = y
    return out


def floor_inflows(case):
    """台帳の累積体積から、各階にある水の量 = 入った量 − 出た量 (m3)"""
    L = case.ledgers()
    t = L["E1"][:, 1]
    vol = {f: np.zeros_like(t) for f in GD.FLOORS}
    for ln in GD.LINKS:
        v = L[ln["name"]][:, 3]
        vol[ln["src"][0]] -= v
        vol[ln["dst"][0]] += v
    return {f: (t, vol[f]) for f in GD.FLOORS}


# ---------------------------------------------------------------------- 図 5: 階の水深と天井
def floor_stats(case, step=1):
    tl = case.times()[::step]
    out = {f: [] for f in GD.FLOORS}
    for n, t in tl:
        h = case.h(n)
        for f in GD.FLOORS:
            fm = case.floor_mask(f)
            if f in ("P1", "P2"):                          # 駐車場は平らな床だけ(斜路は天井の外)
                fm = fm & (np.abs(case.floor_z(f) - FLOOR_Z[f]) < 1e-3)
            hb = case.block(h, f)[fm]
            zb = case.floor_z(f)[fm]
            wet = hb > 0.01
            lvl = float((zb + hb)[wet].max()) if wet.any() else np.nan
            out[f].append((t / 60.0, float(hb.max()), lvl))
    return {f: np.array(v) for f, v in out.items()}


def fig_floors(base, big, bigopen):
    fig = plt.figure(figsize=(12, 6.2), dpi=150)
    fl = ["B1", "B2", "B3", "P1", "P2"]
    runs = [(c, ls, col, lab, floor_stats(c, step=2)) for c, ls, col, lab in
            [(base, "-", None, T("基本", "base")),
             (big, "--", None, T("流入 3 倍(big。天井で閉じる)", "inflow × 3 (big; closed at the ceiling)")),
             (bigopen, ":", INK2, T("流入 3 倍・閉じない(bigopen)", "inflow × 3, not closed (bigopen)"))] if c.ok]
    for k, f in enumerate(fl):
        ax = fig.add_axes([0.06 + k * 0.19, 0.10, 0.155, 0.68])
        top = max([GD.CEIL[f] + 0.8] + [np.nanmax(st[f][:, 2]) + 0.3 for _, _, _, _, st in runs])
        ax.axhspan(GD.CEIL[f], top, color=BG, lw=0)               # 天井より上 = 浅水流では表せない
        ax.text(4, (GD.CEIL[f] + top) / 2, T("天井より上\n(表せない)", "above the ceiling\n(not representable)"),
                ha="left", va="center", fontsize=7.5, color=INK2)
        for c, ls, col, lab, st in runs:
            ax.plot(st[f][:, 0], st[f][:, 2], ls, color=col or FCOL[f], lw=1.8, label=lab)
        ax.axhline(GD.CEIL[f], color=INK, lw=1.2)
        ax.text(2, GD.CEIL[f] - 0.05, T("天井", "ceiling"), fontsize=8.5, color=INK, va="top")
        ax.axhline(FLOOR_Z[f], color=INK2, lw=0.8, ls=":")
        ax.axhline(FLOOR_Z[f] + H_EVAC, color=INK2, lw=0.8, ls="-.")
        lo = FLOOR_Z[f] - (1.6 if f == "B3" else 0.3)
        ax.set_ylim(lo, top)
        ax.set_xlim(0, 120)
        ax.set_xlabel(T("時刻 (分)", "time (min)"), color=INK2, fontsize=9)
        if k == 0:
            ax.set_ylabel(T("階の最も高い水位 (m)", "highest water level on the floor (m)"), color=INK2)
        style(ax)
        ax.tick_params(labelsize=8)
        ax.set_title(FNAME[f], loc="left", fontsize=10.5, color=INK)
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], color=INK2, lw=1.8, ls=ls, label=lab) for _, ls, _, lab, _ in runs]
               + [Line2D([], [], color=INK2, lw=0.8, ls=":", label=T("床", "floor")),
                  Line2D([], [], color=INK2, lw=0.8, ls="-.", label=T("床 + 0.3 m(避難の目安)", "floor + 0.3 m (evacuation criterion)"))],
               loc="upper left", bbox_to_anchor=(0.06, 0.945), ncol=3, frameon=False, fontsize=8.5)
    fig.suptitle(T("各階の最も高い水位と天井(階段と斜路の入口は下の階の天井で閉じる。閉じないと天井より上に水が積み上がる)",
                   "Highest water level on each floor and its ceiling (stair and ramp entrances close at the ceiling of the floor below; without that, water piles up above the ceiling)"),
                 x=0.02, ha="left", fontsize=10.5, color=INK, y=0.985)
    fig.savefig(os.path.join(FIGDIR, "floors.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------- 図 6: 避難と車
def first_time(t, v, thr):
    idx = np.nonzero(v >= thr)[0]
    return float(t[idx[0]]) if len(idx) else np.nan


def intervals(t, v, thr):
    """v >= thr の続く区間の [(始め, 終わり)](終わりは条件を満たす最後の記録の時刻)"""
    on = np.asarray(v) >= thr
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and on[j + 1]:
                j += 1
            out.append((float(t[i]), float(t[j])))
            i = j + 1
        else:
            i += 1
    return out


def evac_rows(case):
    """避難の目安に達する時刻と、駐車場の床の水深の時系列"""
    S = ground_series(case)
    rows = []
    for n in ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "R1"]:
        t, d, q, v = S[n]
        rows.append((n, first_time(t, d, 0.01), intervals(t, d, H_EVAC), intervals(t, q, Q_STAIR)))
    # 地下の階(B1〜B3): 階段の下(出口のセル群の先頭)のどれかの水深が 0.3 m に達する時刻(分布 H。1 分ごと)
    pts = {}
    for ln in GD.LINKS:
        f = ln["dst"][0]
        if f in ("B1", "B2", "B3"):
            pts.setdefault(f, []).append(GD.rect_cells(ln["dst"], case.g)[0])
    park = {}
    for f in ("P1", "P2"):
        p = stalls(f)
        park[f] = [GD.plan_to_cell(f, x, y, case.dx) for (x, y) in p]
    tt, hs, pm = [], {f: [] for f in pts}, {f: [] for f in park}
    for n, t in case.times():
        h = case.h(n)
        tt.append(t / 60.0)
        for f, cl in pts.items():
            hs[f].append(max(h[j - 1, i - 1] for (i, j) in cl))
        for f, cl in park.items():
            pm[f].append(np.mean([h[j - 1, i - 1] for (i, j) in cl]))
    tt = np.array(tt)
    frows = [(f, first_time(tt, np.array(hs[f]), 0.01), intervals(tt, np.array(hs[f]), H_EVAC))
             for f in ("B1", "B2", "B3")]
    cars = {f: (tt, np.array(pm[f]), len(park[f])) for f in park}
    return rows, frows, cars


def fig_evac(case):
    rows, frows, cars = evac_rows(case)
    fig = plt.figure(figsize=(12, 5.4), dpi=150)
    ax = fig.add_axes([0.10, 0.22, 0.47, 0.68])
    labels = []
    y = 0
    for n, t0, ih, iq in rows:
        ax.plot([t0, 120], [y, y], color=GRID, lw=7, solid_capstyle="butt")
        for a, b in ih:
            ax.plot([a, b], [y + 0.2, y + 0.2], color="#f47230", lw=3, solid_capstyle="butt")
        for a, b in iq:
            ax.plot([a, b], [y - 0.2, y - 0.2], color="#6a4ce2", lw=3, solid_capstyle="butt")
        labels.append(n)
        y += 1
    for f, t0, ih in frows:
        ax.plot([t0, 120], [y, y], color=GRID, lw=7, solid_capstyle="butt")
        for a, b in ih:
            ax.plot([a, b], [y + 0.2, y + 0.2], color="#f47230", lw=3, solid_capstyle="butt")
        labels.append(FNAME[f])
        y += 1
    ax.axhline(len(rows) - 0.5, color=INK2, lw=0.8)
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 120)
    ax.set_xlabel(T("時刻 (分)", "time (min)"), color=INK2)
    style(ax); ax.grid(axis="y", visible=False)
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], color=GRID, lw=7, label=T("水が来てから", "after water arrives")),
                        Line2D([], [], color="#f47230", lw=3, label=T("水深 0.3 m 以上", "depth ≥ 0.3 m")),
                        Line2D([], [], color="#6a4ce2", lw=3, label=T("階段の流量 0.11 m³/s/m 以上", "stair discharge ≥ 0.11 m³/s/m"))],
               loc="lower left", bbox_to_anchor=(0.10, 0.0), ncol=3, frameon=False, fontsize=8.5)
    ax.set_title(T("(a) 避難の目安を超えている時間(上: 地上の入口の前、下: 地下の階の階段の下)",
                   "(a) When the evacuation criteria are exceeded"),
                 loc="left", fontsize=10, color=INK)
    ax = fig.add_axes([0.68, 0.22, 0.29, 0.68])
    for f in ("P1", "P2"):
        tt, dm, ntot = cars[f]
        ax.plot(tt, dm, color=FCOL[f], lw=1.8)
        ax.text(tt[-1] + 1, dm[-1], FNAME[f], fontsize=8.5, color=INK, va="center")
    for thr, lab in ((CAR[0], T("0.3 m: ドアの下端に近い", "0.3 m: near the door sill")),
                     (CAR[1], T("0.6 m: セダンが浮き始める", "0.6 m: a sedan starts to float"))):
        ax.axhline(thr, color=INK2, lw=1.0, ls="--")
        ax.text(138, thr + 0.015, lab, fontsize=8, color=INK2, ha="right")
    ax.set_xlim(0, 140); ax.set_ylim(0, 0.9)
    ax.set_xlabel(T("時刻 (分)", "time (min)"), color=INK2)
    ax.set_ylabel(T("駐車区画の平均水深 (m)", "mean depth at the parking stalls (m)"), color=INK2)
    style(ax)
    ax.set_title(T("(b) 駐車場の区画の水深", "(b) Depth at the parking stalls"), loc="left", fontsize=10, color=INK)
    fig.savefig(os.path.join(FIGDIR, "evac.png"), facecolor="white")
    plt.close(fig)
    return rows, frows, cars


# ---------------------------------------------------------------------- 図 7: ケースの比べ
def underground_volume(case):
    inn = floor_inflows(case)
    t = inn["B1"][0]
    tot = sum(inn[f][1] for f in ["B1", "B2", "B3", "P1", "P2"])
    return t, tot, {f: inn[f][1][-1] for f in GD.FLOORS}


def fig_cases(cases):
    fig = plt.figure(figsize=(12, 4.8), dpi=150)
    ax = fig.add_axes([0.07, 0.14, 0.40, 0.72])
    names = [("base", T("対策なし", "no measures")), ("barrier", T("止水板 0.6 m", "barriers 0.6 m")),
             ("gap", T("E3 だけ止水板なし", "barrier missing at E3"))]
    x = np.arange(len(names))
    bottom = np.zeros(len(names))
    for f in ["B1", "B2", "B3", "P1", "P2"]:
        vals = []
        for c, _ in names:
            cs = cases[c]
            vals.append(underground_volume(cs)[2][f] if cs.ok else 0.0)
        vals = np.array(vals)
        ax.bar(x, vals, 0.55, bottom=bottom, color=FCOL[f], edgecolor="white", linewidth=1.5, label=FNAME[f])
        bottom += vals
    for k, b in enumerate(bottom):
        ax.text(k, b + 60, "%.0f m³" % b, ha="center", fontsize=9, color=INK)
    ax.set_xticks(x); ax.set_xticklabels([n for _, n in names], fontsize=9)
    ax.set_ylabel(T("2 時間後に地下にある水の量 (m³)", "volume underground after 2 h (m³)"), color=INK2)
    style(ax); ax.grid(axis="x", visible=False)
    ax.legend(loc="upper right", frameon=False, fontsize=8.5)
    ax.set_title(T("(a) 止水板の効果", "(a) Effect of flood barriers"), loc="left", fontsize=10.5, color=INK)
    ax = fig.add_axes([0.57, 0.14, 0.40, 0.72])
    for c, lab, col, ls in [("base", T("本間公式 C = 0.35(基本)", "Honma C = 0.35 (base)"), INK, "-"),
                            ("cwhigh", T("C = 0.385(段落ち式)", "C = 0.385 (step-drop)"), "#257de0", "--"),
                            ("cwlow", T("C = 0.29(国総研の式に近い)", "C = 0.29 (near NILIM)"), "#f47230", "--"),
                            ("1m", T("格子 1 m(C = 0.35)", "grid 1 m (C = 0.35)"), "#00b894", "-")]:
        cs = cases[c]
        if not cs.ok:
            continue
        t, tot, _ = underground_volume(cs)
        ax.plot(t, tot, ls, color=col, lw=1.8, label=lab)
    ax.set_xlim(0, 120)
    ax.set_xlabel(T("時刻 (分)", "time (min)"), color=INK2)
    ax.set_ylabel(T("地下にある水の量 (m³)", "volume underground (m³)"), color=INK2)
    style(ax)
    ax.legend(loc="upper left", frameon=False, fontsize=8.5)
    ax.set_title(T("(b) 階段の式(堰の係数)と格子による違い", "(b) Differences by the stair formula (weir coefficient) and the grid"),
                 loc="left", fontsize=10.5, color=INK)
    fig.savefig(os.path.join(FIGDIR, "cases.png"), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------- 表の数値
def report(cases):
    base = cases["base"]
    rows, frows, cars = evac_rows(base)
    S = ground_series(base)
    print("== Entrances on the ground (base case): max depth m, max discharge per 1 m width m3/s/m, cumulative volume m3, arrival time, intervals at or above 0.3 m and 0.11 (min)")
    def iv(x):
        return " ".join("%.1f-%.1f" % ab for ab in x) if x else "-"
    for n, t0, ih, iq in rows:
        t, d, q, v = S[n]
        print("  %-3s %.2f  %.3f  %7.0f   %5.1f  0.3m: %-12s 0.11: %s" % (n, d.max(), q.max(), v[-1], t0, iv(ih), iv(iq)))
    print("== Underground floors (base case): arrival time at the foot of the stairs and intervals at or above 0.3 m (min)")
    for f, t0, ih in frows:
        print("  %-3s %5.1f  %s" % (f, t0, iv(ih)))
    for f, (tt, dm, ntot) in cars.items():
        print("== %s, %d stalls: max of the mean depth %.2f m, reached 0.3 m at %.0f min, 0.6 m at %.0f min"
              % (f, ntot, dm.max(), first_time(tt, dm, CAR[0]), first_time(tt, dm, CAR[1])))
    for c, cs in cases.items():
        if not cs.ok:
            continue
        t, tot, per = underground_volume(cs)
        st = floor_stats(cs, step=5)
        top = {f: (np.nanmax(st[f][:, 2]) if np.isfinite(st[f][:, 2]).any() else np.nan) for f in ["B1", "B2", "B3", "P1", "P2"]}
        dep = {f: np.nanmax(st[f][:, 1]) for f in ["B1", "B2", "B3", "P1", "P2"]}
        print("== %-7s water underground %6.0f m3 (%s)  max depth %s  max water level − ceiling %s" %
              (c, tot[-1], " ".join("%s %.0f" % (f, per[f]) for f in ["B1", "B2", "B3", "P1", "P2"]),
               " ".join("%s %.2f" % (f, dep[f]) for f in dep), " ".join("%s %+.2f" % (f, top[f] - GD.CEIL[f]) for f in top)))
        L = cs.ledgers()
        print("   cumulative volume per entrance m3: %s" % " ".join("%s %.0f" % (n, L[n][-1, 3]) for n in GD.GROUND))
        st1 = floor_stats(cs, step=1)
        ceil_t = {f: first_time(st1[f][:, 0], st1[f][:, 2], GD.CEIL[f]) for f in ["B1", "B2", "B3", "P1", "P2"]}
        print("   time the water reached the ceiling (min): %s" % " ".join("%s %s" % (f, "-" if math.isnan(v) else "%.0f" % v) for f, v in ceil_t.items()))
        r2, f2, cars2 = evac_rows(cs)
        tt, dm, ntot = cars2["P2"]
        print("   mean depth in the P2 stalls: max %.2f m, 0.3 m at %s min, 0.6 m at %s min; at or above 0.3 m at the foot of the B2 and B3 stairs: %s" %
              (dm.max(), "%.0f" % first_time(tt, dm, CAR[0]), "%.0f" % first_time(tt, dm, CAR[1]),
               " ".join("%s %s" % (f, " ".join("%.0f-%.0f" % ab for ab in ih) or "-") for f, t0, ih in f2)))


def main():
    names = ["base", "barrier", "gap", "cwhigh", "cwlow", "big", "bigopen", "1m"]
    cases = {n: Case(n) for n in names}
    base = cases["base"]
    if not base.ok:
        sys.exit("result_base not found (make run)")
    fig_setup(base)
    fig_stack(base)
    fig_maps(base)
    fig_inflow(base)
    fig_floors(base, cases["big"], cases["bigopen"])
    fig_evac(base)
    fig_cases(cases)
    if not EN:
        report(cases)
    print("figures in", FIGDIR)


if __name__ == "__main__":
    main()
