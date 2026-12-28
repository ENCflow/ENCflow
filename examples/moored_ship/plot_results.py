#!/usr/bin/env python3
"""moored_ship: 計算と実験の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)

  setup.svg    水路と船・桟橋・係留索の配置、綱の伸びと張力の曲線
  series.svg   実験 16 の流速・船の動き・綱の張力の時間の変化
  cases.svg    26 の実験の、桟橋から離れる動き・前後の揺れ・綱の張力(計測と計算)
  break.svg    綱が切れる計算(実験にはない)

量の定義(数表と README。船の軸で見て、船首の向き・桟橋の向き・反時計回りを正とする):
  左右の動き   船の中央の、桟橋から離れる向きの動きの最大(mm)
  前後の揺れ   船の中央の、前後の動きの最大と最小の差の半分(mm)
  綱の張力     係船柱ごとの張力の最大(N。B-2・B-5 は 2 本の合計)と、その破断荷重(1 本 5.5 N、2 本 11.1 N)に対する比
終わった計算の結果だけを扱う(result_<ケース>/drift.csv がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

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


C_CALC, C_ALT, C_THIRD = "#257de0", "#f47230", "#00b894"
C_MEAS, C_NOTE, C_GRID, C_EDGE, C_REF = "#191919", "#555555", "#dddddd", "#4d4d4d", "#8c8c8c"
C_WATER, C_PIER, C_SHIP = "#e8f1fc", "#c9c1b3", "#ffffff"
KIND = {"design": (C_CALC, "o", L("計算(設計の綱の曲線)", "computed (design curve of the lines)")),
        "test": (C_ALT, "s", L("計算(測った綱の曲線)", "computed (tested curve of the lines)")),
        "design_cd16": (C_THIRD, "^", L("計算(設計の曲線、横の抗力係数 1.6 倍)", "computed (design curve, lateral drag x 1.6)"))}


# ---------------------------------------------------------------- 計測
BOLLARDS = tuple("B-%d" % k for k in range(1, 7))
LIMITS = np.array([5.5, 11.1, 5.5, 5.5, 11.1, 5.5])        # 係船柱ごとの、綱の破断荷重 (N。報告書の表-6)
FORCE = {int(r["no"]): np.array([r[b] for b in BOLLARDS]) for r in mi.read_csv("force.csv")}


class Measured:
    def __init__(self, no):
        r = mi.CASES[no]
        self.sway, self.surge = -r["sway_min"], 0.5 * (r["surge_max"] - r["surge_min"])
        self.yaw = max(r["yaw_max"], -r["yaw_min"])
        self.pull = FORCE[no]
        self.load = (self.pull / LIMITS).max()              # いちばん厳しい綱の、破断荷重に対する比


# ---------------------------------------------------------------- 計算
def done(case):
    return os.path.isfile(os.path.join(HERE, "result_" + case, "drift.csv"))


class Run:
    def __init__(self, case):
        self.case = case
        self.no, _, _ = mi.parse_case(case)
        d = os.path.join(HERE, "result_" + case)
        a = np.loadtxt(os.path.join(d, "drift.csv"), delimiter=",", skiprows=1, usecols=(0, 2, 3, 4, 8, 10))
        self.t, q = a[:, 0], math.radians(mi.CASES[self.no]["angle"])
        x, y = a[:, 1] - mi.LENGTH / 2.0, a[:, 2] - mi.WIDTH / 2.0
        self.x, self.y, self.angle = a[:, 1], a[:, 2], a[:, 3]
        self.xs, self.ys = 1000 * (math.cos(q) * x + math.sin(q) * y), 1000 * (-math.sin(q) * x + math.cos(q) * y)  # 前後・左右 (mm)
        self.ya, self.u = a[:, 3] - mi.CASES[self.no]["angle"], a[:, 4]
        with open(os.path.join(d, "tension.csv"), encoding="utf-8") as f:
            rows = [ln.split(",") for ln in f.read().splitlines()[1:]]
        names = [r[0] for r in mi.LINES]
        p = np.array([float(r[3]) for r in rows]).reshape(-1, len(names))
        self.tl = np.array([float(r[0]) for r in rows[::len(names)]])                    # 綱の記録の時刻
        self.lines = p                                      # 時刻 × 綱
        self.parted = np.array([int(r[4]) for r in rows]).reshape(-1, len(names))
        self.pull = np.stack([sum(p[:, k] for k, n in enumerate(names) if n[:3] == b) for b in BOLLARDS], 1)   # 時刻 × 係船柱
        self.sway, self.surge = 0.0 - self.ys.min(), 0.5 * (self.xs.max() - self.xs.min())
        self.yaw = np.abs(self.ya).max()
        self.load = (self.pull.max(0) / LIMITS).max()


def implied_drag(no, pull, sway):
    """綱の張力(係船柱ごとの最大)から逆算した、横の抗力係数。最大が同時に起きたとみなし、張力の、船の横向きの成分の合計が、横の抗力
    ½ρ V² sin θ·長さ·喫水·C_y と釣り合うとする(流れの加速の力と、桟橋・前後の力は数えない)"""
    r = mi.CASES[no]
    s, total = mi.SHIP[r["load"]], 0.0
    for b, p in zip(BOLLARDS, pull):
        c = [(k[2] - k[4] + sway / 1000.0) / math.hypot(k[1] - k[3], k[2] - k[4] + sway / 1000.0) for k in mi.LINES if k[0][:3] == b]
        total += p * sum(c) / len(c)
    return total / (0.5 * 1000.0 * (r["speed"] / 1000.0) ** 2 * math.sin(math.radians(r["angle"])) * s["length"] * s["draft"])


def geo(a):
    """比の幾何平均と範囲"""
    a = np.array(a)
    return "%.2f (%.2f-%.2f)" % (math.exp(np.log(a).mean()), a.min(), a.max())


def tables(runs):
    meas = {n: Measured(n) for n in mi.CASES}
    kinds = [k for k in ("design", "test", "design_cd16") if all(f"{n}_{k}" in runs for n in mi.CASES)]
    print("Each experiment: measured / computed (" + ", ".join(kinds) + ")")
    print("  no angle load  T (s) U (mm/s) | sway (mm)" + " " * 14 + "| surge, half range (mm)  | yaw (deg)" + " " * 14 + "| largest tension / breaking load")
    for n, r in mi.CASES.items():
        m = meas[n]
        cell = lambda a, f: " / ".join([f % a(m)] + [f % a(runs[f"{n}_{k}"]) for k in kinds])   # noqa: E731
        print("  %2d %4g  %s %5g  %4g  | %s | %s | %s | %s" % (
            n, r["angle"], r["load"], r["period"], r["speed"], cell(lambda q: q.sway, "%4.0f"), cell(lambda q: q.surge, "%4.0f"),
            cell(lambda q: q.yaw, "%4.2f"), cell(lambda q: q.load, "%4.2f")))
    print("Table 3 of the README: computed / measured, geometric mean (range)")
    groups = (("sway, 30-90 deg", lambda n: mi.CASES[n]["angle"] > 0, lambda q: q.sway),
              ("sway, 30 deg", lambda n: mi.CASES[n]["angle"] == 30, lambda q: q.sway),
              ("sway, 60 deg", lambda n: mi.CASES[n]["angle"] == 60, lambda q: q.sway),
              ("sway, 90 deg full", lambda n: mi.CASES[n]["angle"] == 90 and mi.CASES[n]["load"] == "full", lambda q: q.sway),
              ("sway, 90 deg half", lambda n: mi.CASES[n]["angle"] == 90 and mi.CASES[n]["load"] == "half", lambda q: q.sway),
              ("tension, 30-90 deg", lambda n: mi.CASES[n]["angle"] > 0, lambda q: q.load),
              ("tension, 30 deg", lambda n: mi.CASES[n]["angle"] == 30, lambda q: q.load),
              ("tension, 60 deg", lambda n: mi.CASES[n]["angle"] == 60, lambda q: q.load),
              ("tension, 90 deg full", lambda n: mi.CASES[n]["angle"] == 90 and mi.CASES[n]["load"] == "full", lambda q: q.load),
              ("tension, 90 deg half", lambda n: mi.CASES[n]["angle"] == 90 and mi.CASES[n]["load"] == "half", lambda q: q.load),
              ("tension, 0 deg", lambda n: mi.CASES[n]["angle"] == 0, lambda q: q.load),
              ("surge, 0 deg", lambda n: mi.CASES[n]["angle"] == 0, lambda q: q.surge),
              ("surge, 30-90 deg", lambda n: mi.CASES[n]["angle"] > 0, lambda q: q.surge))
    print("  %-22s" % "" + "".join("%-24s" % k for k in kinds))
    for lab, sel, f in groups:
        print("  %-22s" % lab + "".join("%-24s" % geo([f(runs[f"{n}_{k}"]) / f(meas[n]) for n in mi.CASES if sel(n)]) for k in kinds))
    print("Table 4 of the README: is the breaking load exceeded?")
    over = {n: meas[n].load > 1 for n in meas}
    print("  measured: %d of 26 (%s)" % (sum(over.values()), " ".join(str(n) for n in over if over[n])))
    for k in kinds:
        c = {n: runs[f"{n}_{k}"].load > 1 for n in meas}
        wrong = [n for n in meas if c[n] != over[n]]
        print("  %-12s %d of 26 exceed; agrees in %d of 26, wrong in %s" % (
            k, sum(c.values()), 26 - len(wrong), ", ".join("%d (measured %.2f, computed %.2f)" % (n, meas[n].load, runs[f"{n}_{k}"].load) for n in wrong) or "none"))


# ---------------------------------------------------------------- 図
def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def style(ax, xlabel="", ylabel="", title=""):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        ax.spines[k].set_color(C_REF)
    ax.tick_params(colors=C_EDGE, length=3)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, loc="left", fontsize=9, color=C_MEAS)


def frame(x, y, angle):
    """船の軸で見た点(船首の向き、左舷の向き)を、中央が (x, y)・向きが angle(度)の船の、計算領域の座標に直す関数"""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return lambda a, b: (x + c * np.asarray(a) - s * np.asarray(b), y + s * np.asarray(a) + c * np.asarray(b))


def hull(place, load, length=None, **kw):
    """船の平面の形(船首をとがらせた五角形。計算は長方形とみなす)。length の省略時は垂線間長"""
    a, b = (length or mi.SHIP[load]["length"]) / 2.0, mi.SHIP[load]["width"] / 2.0
    x, y = place([-a, 0.80 * a, a, 0.80 * a, -a], [-b, -b, 0.0, b, b])
    return Polygon(np.stack([x, y], 1), closed=True, **kw)


def pier(ax, place, load, length=7.46):
    """桟橋(杭の上の床)と防舷材 4 基"""
    b = mi.SHIP[load]["width"] / 2.0
    x, y = place([-length / 2, length / 2, length / 2, -length / 2], [b + 0.05, b + 0.05, b + 0.75, b + 0.75])
    ax.add_patch(Polygon(np.stack([x, y], 1), closed=True, fc=C_PIER, ec="none", zorder=2, alpha=0.75))
    for q in (-0.6, -0.2, 0.2, 0.6):
        x, y = place([q - 0.05, q + 0.05, q + 0.05, q - 0.05], [b, b, b + 0.08, b + 0.08])
        ax.add_patch(Polygon(np.stack([x, y], 1), closed=True, fc=C_EDGE, ec="none", zorder=5))


def fig_setup():
    fig = plt.figure(figsize=(9.4, 7.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.75, 1.0], width_ratios=[1.45, 1.0], hspace=0.3, wspace=0.24)
    ax = fig.add_subplot(gs[0, 0])
    ax.add_patch(Rectangle((0, 0), mi.LENGTH, mi.WIDTH, fc=C_WATER, ec="none", zorder=0))
    for x in (0.0, mi.LENGTH - mi.DX):
        ax.add_patch(Rectangle((x, 0), mi.DX, mi.WIDTH, fc="#b6d5f8", ec="none", zorder=1))
    for y in (0, mi.WIDTH):
        ax.plot([0, mi.LENGTH], [y, y], color=C_EDGE, lw=2.2, solid_capstyle="butt", zorder=3)
    place = frame(mi.LENGTH / 2, mi.WIDTH / 2, 60.0)
    pier(ax, place, "full")
    ax.add_patch(hull(place, "full", fc=C_SHIP, ec=C_MEAS, lw=1.2, zorder=4))
    for r in mi.LINES:
        ax.plot(*place([r[1], r[3]], [r[2], r[4]]), color=C_CALC, lw=1.0, zorder=6)
    ax.plot([mi.LENGTH / 2, 9.3], [mi.WIDTH / 2] * 2, color=C_REF, lw=0.8, ls=(0, (4, 3)), zorder=3)
    q = np.radians(np.linspace(0, 60, 30))
    ax.plot(mi.LENGTH / 2 + 1.35 * np.cos(q), mi.WIDTH / 2 + 1.35 * np.sin(q), color=C_EDGE, lw=0.9, zorder=7)
    ax.text(mi.LENGTH / 2 + 1.6, mi.WIDTH / 2 + 0.62, L("入射角", "angle"), color=C_MEAS, zorder=7)
    for y in (1.0, 6.5):
        ax.annotate("", (3.1, y), (1.0, y), arrowprops=dict(arrowstyle="-|>", color=C_CALC, lw=1.6), zorder=3)
    ax.text(1.0, 1.25, L("引き波", "drawdown"), color=C_MEAS)
    ax.annotate("", (7.6, 1.0), (9.7, 1.0), arrowprops=dict(arrowstyle="-|>", color=C_REF, lw=1.6), zorder=3)
    ax.text(9.7, 1.25, L("押し波", "inflow"), color=C_MEAS, ha="right")
    ax.text(0.62, 3.75, L("水を出し入れする列", "column that adds or removes water"), color=C_NOTE, rotation=90, va="center", ha="left", fontsize=7.5)
    ax.set_xlim(-0.05, mi.LENGTH + 0.05)
    ax.set_ylim(-0.1, mi.WIDTH + 0.1)
    ax.set_aspect("equal")
    style(ax, "x (m)", "y (m)", L("計算する区間(入射角 60 度の配置)", "Computed section (ship at 60 degrees)"))
    ax.grid(False)

    ax = fig.add_subplot(gs[0, 1])
    for name, c, mk, lab in (("design", C_CALC, "", L("設計", "design")), ("test", C_ALT, "o", L("作った綱を測った値", "measured on the model lines"))):
        r = mi.read_csv(f"line_{name}.csv")
        e, t = (np.array([q[k] for q in r]) for k in ("stretch", "tension"))
        ax.plot(e, t, color=c, lw=1.8, marker=mk, ms=4.5, mec="white", mew=0.7, label=lab)
        k = (t[-1] - t[-2]) / (e[-1] - e[-2])
        ax.plot([e[-1], 60], [t[-1], t[-1] + k * (60 - e[-1])], color=c, lw=1.4, ls=(0, (3, 2)))
    ax.axhline(mi.LIMIT, color=C_REF, lw=1.0)
    ax.text(60.0, mi.LIMIT - 0.5, L("破断荷重 5.5 N", "breaking load 5.5 N"), color=C_NOTE, fontsize=7.5, ha="right", va="top")
    ax.text(60.0, 11.2, L("破線は、計算が\n延ばした部分", "dashed: extended\nby the calculation"), color=C_NOTE, fontsize=7.5, ha="right", va="top")
    ax.set_xlim(0, 61)
    ax.set_ylim(0, 34)
    ax.legend(frameon=False, loc="upper left", fontsize=8)
    style(ax, L("伸び (%)", "stretch (%)"), L("張力 (N)", "tension (N)"), L("係留索 1 本の曲線", "Curve of one mooring line"))

    ax = fig.add_subplot(gs[1, :])
    place = frame(0.0, 0.0, 0.0)
    pier(ax, place, "full")
    ax.add_patch(hull(place, "full", length=4.33, fc="none", ec=C_REF, lw=1.0, ls=(0, (3, 2)), zorder=4))
    ax.add_patch(hull(place, "full", fc=C_SHIP, ec=C_MEAS, lw=1.2, zorder=4))
    for r in mi.LINES:
        ax.plot([r[1], r[3]], [r[2], r[4]], color=C_CALC, lw=1.4, zorder=6)
        ax.plot(r[1], r[2], "o", mfc="white", mec=C_CALC, mew=1.4, ms=5.5, zorder=7)
    for name, x, y in (("B-1", 3.75, 0.52), ("B-2", 2.02, 1.10), ("B-3", 0.30, 0.56), ("B-4", -0.30, 0.56), ("B-5", -1.98, 1.10), ("B-6", -3.75, 0.52)):
        ax.text(x, y, name, ha="center", va="bottom", color=C_MEAS, zorder=8)
    ax.text(-0.15, -0.05, L("船(満載。垂線間長 3.87 m、幅 0.63 m、喫水 0.22 m)", "ship (full load: 3.87 m between perpendiculars,\n0.63 m wide, draft 0.22 m)"),
            ha="center", va="center", color=C_MEAS, zorder=8)
    ax.annotate(L("船首(点線は全長 4.33 m)", "bow (dashed: overall length 4.33 m)"), (2.05, -0.06), (2.45, -0.32), color=C_NOTE,
                arrowprops=dict(arrowstyle="-", color=C_REF, lw=0.8), va="center")
    ax.annotate(L("防舷材 4 基", "4 fenders"), (0.62, 0.36), (1.15, 0.72), color=C_NOTE, arrowprops=dict(arrowstyle="-", color=C_REF, lw=0.8), va="center", zorder=8)
    ax.text(-3.65, 0.93, L("桟橋(杭式)", "pier on piles"), color=C_NOTE, va="center", zorder=8)
    ax.set_xlim(-4.15, 4.15)
    ax.set_ylim(-0.48, 1.38)
    ax.set_aspect("equal")
    style(ax, L("船の中央から船首の向きに (m)", "distance from midship toward the bow (m)"), L("左舷の向きに (m)", "toward port (m)"),
          L("船と係留索の配置(丸 = 係船柱)", "Ship and mooring lines (circles: bollards)"))
    ax.grid(False)
    savefig(fig, "setup.svg")


def fig_series(runs, no=16):
    kinds = [k for k in ("design", "test") if f"{no}_{k}" in runs]
    m, r0 = Measured(no), runs[f"{no}_{kinds[0]}"]
    end = 3.0 * mi.CASES[no]["period"]
    fig, axs = plt.subplots(4, 1, figsize=(9.4, 7.8), sharex=True, gridspec_kw=dict(height_ratios=[0.8, 1.25, 1.1, 1.25], hspace=0.32))
    q = r0.t <= end
    axs[0].plot(r0.t[q], 1000 * r0.u[q], color=C_EDGE, lw=1.6)
    axs[0].axhline(0, color=C_REF, lw=0.8)
    style(axs[0], "", "(mm/s)", L("船の位置の流速(+ は桟橋から離す向き = 引き波)", "Flow velocity at the ship (+: away from the pier, drawdown)"))
    rows = ((axs[1], lambda r: (r.t, -r.ys), m.sway, "(mm)", L("左右の動き(+ は桟橋から離れる向き)", "Sway (+: away from the pier)")),
            (axs[2], lambda r: (r.t, r.xs), None, "(mm)", L("前後の動き(+ は船首の向き)", "Surge (+: toward the bow)")),
            (axs[3], lambda r: (r.tl, r.pull[:, 4]), m.pull[4], "(N)", L("綱 B-5(2 本の合計)の張力", "Tension of line B-5 (sum of two lines)")))
    for ax, f, top, unit, ttl in rows:
        for k in kinds:
            c, _, lab = KIND[k]
            t, v = f(runs[f"{no}_{k}"])
            ax.plot(t[t <= end], v[t <= end], color=c, lw=1.5, label=lab)
        levels = [top] if top is not None else [mi.CASES[no]["surge_max"], mi.CASES[no]["surge_min"]]
        for i, v in enumerate(levels):
            ax.axhline(v, color=C_MEAS, lw=1.2, ls=(0, (5, 3)), label=L("計測の最大", "measured maximum") if i == 0 else None)
        style(ax, "", unit, ttl)
        ax.margins(y=0.12)
    axs[3].axhline(LIMITS[4], color=C_REF, lw=1.0)
    axs[3].text(end, LIMITS[4] + 0.8, L("破断荷重 11.1 N", "breaking load 11.1 N"), color=C_NOTE, ha="right", fontsize=7.5)
    axs[0].legend(*axs[1].get_legend_handles_labels(), frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(-0.01, 1.2), fontsize=8, columnspacing=1.8)
    axs[3].set_xlabel(L("時間 (s)", "time (s)"))
    axs[3].set_xlim(0, end)
    savefig(fig, "series.svg")


def fig_cases(runs):
    kinds = [k for k in KIND if all(f"{n}_{k}" in runs for n in mi.CASES)]
    meas = {n: Measured(n) for n in mi.CASES}
    fig, axs = plt.subplots(3, 1, figsize=(9.4, 8.6), sharex=True, gridspec_kw=dict(hspace=0.2))
    groups = [(1, 7, L("0 度 満載", "0 deg, full")), (8, 10, L("0 度 半載", "0 deg, half")), (11, 13, L("30 度 満載", "30 deg, full")),
              (14, 20, L("60 度 満載", "60 deg, full")), (21, 23, L("90 度 満載", "90 deg, full")), (24, 26, L("90 度 半載", "90 deg, half"))]
    rows = (("sway", "(mm)", L("桟橋から離れる動きの最大", "Largest sway away from the pier")),
            ("surge", "(mm)", L("前後の揺れ(最大と最小の差の半分)", "Surge (half of the range)")),
            ("load", "", L("いちばん厳しい綱の張力 ÷ 破断荷重(報告書の表-6)", "Tension of the most loaded line / breaking load (Table 6 of the report)")))
    for ax, (key, unit, ttl) in zip(axs, rows):
        for i, (a, b, _) in enumerate(groups):
            if i % 2 == 0:
                ax.axvspan(a - 0.5, b + 0.5, color="#f5f5f5", lw=0, zorder=0)
        for n in meas:
            ax.plot([n - 0.38, n + 0.38], [getattr(meas[n], key)] * 2, color=C_MEAS, lw=2.2, solid_capstyle="butt", zorder=4,
                    label=L("計測", "measured") if n == 1 else None)
        for i, k in enumerate(kinds):
            c, mk, lab = KIND[k]
            ax.plot([n + 0.22 * (i - 1) for n in meas], [getattr(runs[f"{n}_{k}"], key) for n in meas], mk, color=c, ms=5.2, mec="white", mew=0.6,
                    zorder=5, label=lab)
        style(ax, "", unit, ttl)
        ax.set_ylim(bottom=0)
    axs[2].axhline(1.0, color=C_REF, lw=1.2, zorder=2)
    top = axs[0].get_ylim()[1]
    for a, b, lab in groups:
        axs[0].text((a + b) / 2, 1.13 * top, lab, ha="center", va="top", color=C_NOTE, fontsize=7.5)
    axs[0].set_ylim(0, 1.17 * top)
    axs[0].legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.1), fontsize=8, columnspacing=2.0)
    axs[2].set_xticks(list(meas))
    axs[2].set_xlim(0.4, 26.6)
    axs[2].set_xlabel(L("実験の番号", "experiment number"))
    savefig(fig, "cases.svg")


def parted(r):
    """綱ごとの、切れた時刻(切れない綱は入れない)"""
    return {n[0]: r.tl[np.argmax(r.parted[:, i])] for i, n in enumerate(mi.LINES) if r.parted[:, i].any()}


def fig_break(runs, case="16_design_break"):
    r, load = runs[case], mi.CASES[mi.parse_case(case)[0]]["load"]
    fig, axs = plt.subplots(1, 2, figsize=(9.4, 4.0), gridspec_kw=dict(width_ratios=[1.35, 1.0], wspace=0.22))
    ax = axs[0]
    ax.add_patch(Rectangle((0, 0), mi.LENGTH, mi.WIDTH, fc=C_WATER, ec="none", zorder=0))
    for y in (0, mi.WIDTH):
        ax.plot([0, mi.LENGTH], [y, y], color=C_EDGE, lw=2.2, solid_capstyle="butt", zorder=3)
    pier(ax, frame(mi.LENGTH / 2, mi.WIDTH / 2, mi.CASES[r.no]["angle"]), load)
    show = (0, 12, 17, 22, 27)
    for k, t in enumerate(show):
        i = np.argmin(abs(r.t - t))
        place = frame(r.x[i], r.y[i], r.angle[i])
        ax.add_patch(hull(place, load, fc=C_SHIP if k == 0 else "none", ec=C_MEAS if k == 0 else C_CALC, lw=1.2, zorder=4 + k, alpha=1.0 if k == 0 else 0.45 + 0.1 * k))
        a, b = place(-mi.SHIP[load]["length"] / 2, 0.0)
        ax.text(a, b - 0.14, L(f"{t} 秒", f"{t} s"), ha="center", va="top", color=C_MEAS, zorder=12, fontsize=8)
    ax.plot(r.x, r.y, color=C_ALT, lw=1.4, zorder=11)
    ax.annotate("", (3.0, 6.7), (0.9, 6.7), arrowprops=dict(arrowstyle="-|>", color=C_CALC, lw=1.6), zorder=3)
    ax.text(0.9, 6.95, L("引き波", "drawdown"), color=C_MEAS)
    ax.set_xlim(0, mi.LENGTH + 0.9)
    ax.set_ylim(-0.1, mi.WIDTH + 0.1)
    ax.set_aspect("equal")
    style(ax, "x (m)", "y (m)", L("船の位置(橙は船の中央の軌跡)", "Position of the ship (orange: path of midship)"))
    ax.grid(False)
    ax = axs[1]
    end, cut = 16.0, parted(r)
    ax.axhline(mi.LIMIT, color=C_REF, lw=1.0)
    ax.text(10.4, mi.LIMIT - 0.08, L("綱の強さ 5.5 N", "strength 5.5 N"), color=C_NOTE, fontsize=7.5, ha="center", va="top")
    q = r.tl <= end
    for n, c, side in (("B-2a", C_CALC, "left"), ("B-5a", C_CALC, "right"), ("B-3", C_ALT, "center"), ("B-4", C_ALT, "right"), ("B-1", C_THIRD, "left"),
                       ("B-6", C_THIRD, "left")):
        i = [ln[0] for ln in mi.LINES].index(n)
        on = q & (r.tl < cut.get(n, 1e9))
        ax.plot(r.tl[on], r.lines[on, i], color=c, lw=1.6)
        ax.plot(cut[n], mi.LIMIT, "x", color=c, ms=6, mew=1.8, zorder=5)
        ax.text(cut[n] + {"left": -0.1, "right": 0.1, "center": 0.0}[side], mi.LIMIT + 0.2, n.rstrip("a"), color=C_MEAS, ha=side, va="bottom", fontsize=8)
    ax.set_xlim(0, end)
    ax.set_ylim(0, 6.6)
    style(ax, L("時間 (s)", "time (s)"), L("綱 1 本の張力 (N)", "tension of one line (N)"), L("綱の張力(× = 切れた時刻)", "Line tension (x: parted)"))
    savefig(fig, "break.svg")


def table_drag(runs):
    print("Table 5 of the README: lateral drag coefficient that balances the largest line tensions (period 254 s, the slowest change of the flow)")
    print("  no angle load   from the measured tensions   from the computed tensions   formula")
    for n in (13, 20, 23, 26):
        r, m, c = mi.CASES[n], Measured(n), runs[f"{n}_design"]
        a, b, f = implied_drag(n, m.pull, m.sway), implied_drag(n, c.pull.max(0), c.sway), mi.lateral_drag(r["load"])
        print("  %2d %4g  %s   %.2f (%.2f times the formula)     %.2f (%.2f)                  %.2f" % (n, r["angle"], r["load"], a, a / f, b, b / f, f))


def table_other(runs):
    print("Table 6 of the README: other settings (in parentheses: the standard run of the same experiment)")
    for c in [c for c in mi.SENS if c in runs and not c.endswith("cd16")]:
        b, r = runs.get(c.rsplit("_", 1)[0]), runs[c]
        if b:
            print("  %-16s sway %.0f mm (%.0f), surge %.0f mm (%.0f), largest tension / breaking load %.2f (%.2f), tensions %s N (%s)" % (
                c, r.sway, b.sway, r.surge, b.surge, r.load, b.load, " ".join("%.1f" % q for q in r.pull.max(0)), " ".join("%.1f" % q for q in b.pull.max(0))))
        if parted(r):
            print("    lines parted (s): " + ", ".join("%s %.2f" % q for q in sorted(parted(r).items(), key=lambda q: q[1]))
                  + "; the ship leaves the computed section at %.1f s" % r.t[-1])


def main():
    runs = {c: Run(c) for c in mi.RUNS + mi.SENS if done(c)}
    print(f"{len(runs)} of {len(mi.RUNS + mi.SENS)} runs found")
    if not EN:                                            # 数表は 1 回だけ
        tables(runs)
        table_drag(runs)
        table_other(runs)
    fig_setup()
    fig_series(runs)
    fig_cases(runs)
    if "16_design_break" in runs:
        fig_break(runs)


if __name__ == "__main__":
    main()
