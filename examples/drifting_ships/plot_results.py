#!/usr/bin/env python3
"""drifting_ships: 計算と実験の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)

  setup.svg    水槽の平面と断面、船の大きさ、実験の出発点
  flow.svg     水位と流速の時間の変化(CASE-1)
  maps.webp    流れと、9 隻 × 30 回の船の位置
  share.svg    終わりに船のいた領域の割合(実験、船の計算、瓦礫モデル、論文の著者の計算)
  tracks.webp  実験の出発点から流した船の軌跡と、終わりの位置
  grid.webp    格子の大きさ(8・4・2 cm)と、造波が終わった後の平均の流れ・C の円から出た船の動き(CASE-1。make sens の結果も使う)
  debris.webp  実験の出発点から流した瓦礫(瓦礫モデル)と船の、位置の時間の変化
  place.webp   3 か所の船が通る割合・座礁する割合の地図(drift_ships.py の --map)
  prob.webp    ENCflow の漂流物の機能(fn_drifters)による、3 か所の船の行き先の確率の地図と、実験の終わりの位置
  prob_disp.webp  同じ地図を、広がりの係数 3 通り(2・20・50)で並べたもの(CASE-1、C の円)

量の定義(数表と README):
  出発した領域  A = 防波堤の背後、B = 湾の中央、C = その反対側
  沖            船の中央が、60 秒の間に一度でも、防波堤の岸側の面の線(x = 4.98 m)より沖へ出た船。実験の軌跡も、この線で終わる
  奥            沖へ出ず、終わりに、船の中央が奥の水路(x > 7.36 m)にいた船。残りが「湾」
  瓦礫モデル    終わりに、その領域にある量の割合(一度沖へ出て戻った分は数えられない)
  確率の地図    防波堤の線を越えた分を、そこで取り除いて数える(df_absorb)ので、沖の定義は船と同じ。湾・奥は、終わりにいる確率
  動きの大きさ  x の折り返しの間の距離。岸へ・沖へ・岸へ・沖への 4 回。0.08 m より小さい行き来は数えない(data_heo/tracks.csv と同じ)
終わった計算の結果だけを扱う(result_<ケース>/drift.csv・result_<ケース>/done がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, Patch, Polygon, Rectangle  # noqa: E402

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
C_WATER, C_WALL = "#e8f1fc", "#c9c1b3"
START = {"A": C_CALC, "B": C_ALT, "C": C_THIRD}            # 出発した領域の色
NAME = {"A": L("A(防波堤の背後)", "A (behind the breakwater)"), "B": L("B(湾の中央)", "B (middle of the bay)"),
        "C": L("C(反対側)", "C (other side)")}
AREA = {"AS": "A", "BS": "B", "CS": "C"}
SHARE = {(int(r["case"]), r["start"]): r for r in mi.read_csv("share.csv")}
TRACKS = mi.read_csv("tracks.csv")
FLOW = {k: np.array([r[k] for r in mi.read_csv("flow.csv")]) for k in mi.read_csv("flow.csv")[0]}
T_END = 60.0
SHOREWARD = 6.1                                            # 論文の写真-1 の 9 隻は、どれもこれより岸寄りにある (m)
GRIDS = ((8, "1_ships_dx8"), (4, "1_start"), (2, "1_ships_dx2"))         # 格子の大きさ (cm) と、図-4 の円から船を流した CASE-1 の計算
ALONG = (5.5, 6.5, 0.6)                                    # 側壁に沿う流れを平均する範囲。x の両端と、C の側の側壁からの幅 (m)


# ---------------------------------------------------------------- 計算の結果
def path(case, name):
    return os.path.join(HERE, "result_" + case, name)


def done(case):
    return os.path.isfile(path(case, "done" if "debris" in case or "drifters" in case else "drift.csv"))


class Grid:
    """分布の出力(bil。北の行から)を、行 0 = 南で読む"""

    def __init__(self, case):
        self.case = case
        k, _, tag = mi.parse_case(case)
        self.dx = {"dx8": 0.08, "dx2": 0.02}.get(tag, 0.04)
        self.z, self.mask = mi.basin(self.dx)
        self.ny, self.nx = self.mask.shape
        self.x, self.y = (np.arange(self.nx) + 0.5) * self.dx, (np.arange(self.ny) + 0.5) * self.dx
        rows = [ln.split(",") for ln in open(path(case, "FILENUMBER.csv")) if ln[0] != "#"]
        self.no = {round(float(r[2]), 3): int(r[0]) for r in rows if int(r[0]) < 9000}    # 時刻 (s) → 番号

    def read(self, key, t):
        a = np.fromfile(path(self.case, "%s%04d.bil" % (key, self.no[round(float(t), 3)])), "<f4").reshape(self.ny, self.nx)[::-1]
        return np.where(self.mask & (a > -90.0), a, 0.0).astype(float)


def probe(case, k):
    """計測点の (時刻 (s), 静水面からの水位, u, v。v は北向きが正)"""
    a = np.array([[float(q) for q in ln.split(",") if q.strip()] for ln in open(path(case, "probes/probe%04d.csv" % k)) if ln[0] != "#" and ln.strip()])
    return a[:, 1] * 60.0, a[:, 3] - a[0, 3], a[:, 4], -a[:, 5]


def moves(x, small=0.08):
    """x の折り返しの間の動き(初めの 4 回。岸への動きが正。4 回に満たなければ nan)"""
    turn, sign, hi, lo = [x[0]], 0, x[0], x[0]
    for v in x:
        hi, lo = max(hi, v) if sign >= 0 else hi, min(lo, v) if sign <= 0 else lo
        if sign >= 0 and v < hi - small:
            turn.append(hi)
            sign, lo = -1, v
        elif sign <= 0 and v > lo + small:
            turn.append(lo)
            sign, hi = 1, v
    d = list(np.diff(turn + [x[-1]]))
    if d[0] <= 0 and len(d) > 1:                          # 初めの折り返しが出発点
        d = d[1:]
    return (d + [math.nan] * 4)[:4]


class Swarm:
    """1 回の計算の、すべての船の動き。x・y・angle などは 時刻 × 船。wx・wy は、船のいる所の水の速度"""

    def __init__(self, case):
        self.case = case
        self.k = mi.parse_case(case)[0]
        with open(path(case, "drift.csv"), encoding="utf-8") as f:
            f.readline()
            rows = [ln.split(",") for ln in f]
        n = next((i for i, r in enumerate(rows) if r[0] != rows[0][0]), len(rows))
        assert len(rows) % n == 0, case
        self.name = [r[1] for r in rows[:n]]
        a = np.array([[float(r[c]) for c in (0, 2, 3, 4, 5, 6, 8, 9, 11)] for r in rows]).reshape(-1, n, 9)
        self.t, self.x, self.y, self.angle, self.vx, self.vy, self.wx, self.wy, self.aground = a[:, 0, 0], *(a[:, :, c] for c in range(1, 9))
        self.start = np.array([mi.zone(y) for y in self.y[0]])
        self.off = (self.x < mi.WATER).any(0)
        self.inner = ~self.off & (self.x[-1] > mi.MOUTH)
        self.trial = np.array([int(q.split("/")[1]) if "/" in q else 0 for q in self.name])
        self.fleet = np.array([q[0].isdigit() for q in self.name])      # 名前が、fleet は 船の番号/回、start は 円と出発点/通し番号

    def share(self, pick=None):
        """出発した領域ごとの (沖, 湾, 奥) の割合 (%) と隻数"""
        pick = np.ones(len(self.name), bool) if pick is None else pick
        out = {}
        for k in "ABC":
            q = pick & (self.start == k)
            a, b = 100.0 * self.off[q].mean(), 100.0 * self.inner[q].mean()
            out[k] = np.array((a, 100.0 - a - b, b)), int(q.sum())
        return out

    def until(self, i):
        """船 i の、線より沖へ出る(出なければ、終わり)までの時刻の数"""
        return int(np.argmax(self.x[:, i] < mi.WATER)) + 1 if self.off[i] else len(self.t)

    def last(self, pick):
        """終わりの位置だけで数えた (沖, 湾, 奥) の割合 (%)"""
        x = self.x[-1][pick]
        a, b = 100.0 * (x < mi.WATER).mean(), 100.0 * (x > mi.MOUTH).mean()
        return np.array((a, 100.0 - a - b, b))


def debris(case):
    """瓦礫モデルの 1 ケースの、瓦礫の行き先 (沖, 湾, 奥) (%) と、沖にある量の、途中の最大 (%)"""
    g = Grid(case)
    total, off = None, 0.0
    for t in sorted(g.no):
        q = (g.read("Bf", t) + g.read("Bd", t)).sum(0)
        if q.sum() == 0:
            continue
        total = q.sum() if total is None else total
        off = max(off, 100.0 * q[g.x < mi.WATER].sum() / total)
    a, b = 100.0 * q[g.x < mi.WATER].sum() / total, 100.0 * q[g.x > mi.MOUTH].sum() / total
    return np.array((a, 100.0 * q.sum() / total - a - b, b)), off


def drifters(g, group):
    """漂流物の機能(fn_drifters)の、群 group の終わりの (沖, 湾, 奥) と、座礁している分 (%)。g = Grid。沖へ出た分は、地図に残っていない分"""
    p, inner = g.read(f"Pf{group}_", T_END), g.x > mi.MOUTH
    return 100.0 * np.array([1.0 - p.sum(), p[:, ~inner].sum(), p[:, inner].sum()]), 100.0 * g.read(f"Ps{group}_", T_END).sum()


def reference(k, s, who):
    r = SHARE[k, s]
    return np.array([r[f"{who}_{q}"] for q in ("off", "bay", "inner")])


# ---------------------------------------------------------------- 図
def save(fig, name, dpi=110):
    os.makedirs(FIGS, exist_ok=True)
    f = os.path.join(FIGS, name)
    if FIGSAVE:
        FIGSAVE.save(fig, f, dpi=dpi, bbox_inches="tight")
    else:
        fig.savefig(f, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print(os.path.relpath(f, HERE), file=sys.stderr)


def clean(ax, grid=True):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(C_EDGE)
    ax.tick_params(colors=C_EDGE, labelcolor=C_MEAS, length=3)
    if grid:
        ax.grid(color=C_GRID, lw=0.6)
        ax.set_axisbelow(True)


def outline():
    """水のある所の輪郭(時計回り)"""
    lo, hi = mi.SIDE
    return [(0, mi.WIDTH), (mi.NARROW[0], mi.WIDTH), (mi.NARROW[1], hi), (mi.TOE, hi), (mi.MOUTH, mi.INNER[1]), (mi.END, mi.INNER[1]), (mi.END, mi.INNER[0]),
            (mi.MOUTH, mi.INNER[0]), (mi.TOE, lo), (mi.NARROW[1], lo), (mi.NARROW[0], 0), (0, 0)]


def basin(ax, fill=C_WATER, line=C_EDGE):
    """水槽の平面(壁と防波堤)"""
    ax.add_patch(Polygon(outline(), closed=True, fc=fill, ec=line, lw=0.9, zorder=1 if fill != "none" else 4))
    ax.add_patch(Rectangle((mi.WATER - mi.THICK, mi.SIDE[0]), mi.THICK, mi.INNER[0] - mi.SIDE[0], fc=C_EDGE, ec="none", zorder=5))
    ax.set_aspect("equal")


def boxes(x, y, angle, length, width):
    """船の四角の 4 隅(船 × 4 × 2)"""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    u, v = np.array((-1, 1, 1, -1)) / 2, np.array((-1, -1, 1, 1)) / 2
    a, b = np.outer(length, u), np.outer(width, v)
    return np.stack([x[:, None] + c[:, None] * a - s[:, None] * b, y[:, None] + s[:, None] * a + c[:, None] * b], 2)


def fig_setup():
    fig = plt.figure(figsize=(7.4, 7.3))
    ax = fig.add_axes((0.07, 0.27, 0.92, 0.92 * 7.4 / 7.3 * 7.2 / 9.35))
    basin(ax)
    for x0, x1, y in ((mi.WATER, mi.MOUTH, mi.INNER[0]), (mi.WATER, mi.MOUTH, mi.INNER[1])):
        ax.plot((x0, x1), (y, y), "--", color=C_NOTE, lw=0.9, zorder=3)
    ax.plot((mi.WATER, mi.WATER), (mi.INNER[0], mi.SIDE[1]), "--", color=C_NOTE, lw=0.9, zorder=3)
    ax.plot((mi.MOUTH, mi.MOUTH), mi.INNER, "--", color=C_NOTE, lw=0.9, zorder=3)
    for k, x, y in (("A", 5.25, 1.45), ("B", 5.25, 3.68), ("C", 5.25, 5.55)):
        ax.text(x, y, k, fontsize=13, ha="center", va="center", color=C_MEAS, zorder=6)
    for r in TRACKS:
        ax.plot(r["x0"], r["y0"], "o" if r["case"] == 1 else "^", ms=3.2, mfc=START[AREA[r["area"]]], mec="white", mew=0.3, zorder=5)
    for k, x, y in mi.PLACES:
        ax.add_patch(Circle((x, y), mi.RADIUS, fc="none", ec=C_MEAS, lw=0.9, zorder=6))
    for (p, x, y), (dx, dy) in zip(mi.POINTS, ((-0.12, 0.16), (0.1, 0.16), (-0.12, -0.32))):
        ax.plot(x, y, "s", ms=5, mfc="white", mec=C_MEAS, mew=1.2, zorder=7)
        ax.text(x + dx, y + dy, p, fontsize=8.5, zorder=7)
    ax.text(0.12, 3.5, L("造波板", "wave paddle"), rotation=90, va="center", fontsize=8.5)
    ax.plot((0, 0), (0, mi.WIDTH), color=C_MEAS, lw=3, solid_capstyle="butt", zorder=6)
    ax.annotate(L("防波堤", "breakwater"), (mi.WATER - 0.1, 1.2), (3.55, 1.2), fontsize=8.5, va="center", arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.8))
    ax.text(8.27, 3.2, L("奥の水路", "inner channel"), ha="center", va="center", fontsize=8.5)
    ax.text(7.95, 6.85, L("実験の出発点\n(論文の図-4 から読めた 105 隻)", "starts in the experiment\n(105 ships, read from Figure 4)"), ha="center", va="top", fontsize=8, linespacing=1.4)
    ax.legend(handles=[Line2D([], [], marker="o", ls="", ms=4, color=C_NOTE, label="CASE-1"), Line2D([], [], marker="^", ls="", ms=4, color=C_NOTE, label="CASE-2")],
              loc="upper center", bbox_to_anchor=(7.95, 6.2), bbox_transform=ax.transData, frameon=False, fontsize=8, ncol=2, handletextpad=0.2, columnspacing=1.0)
    # 船の大きさ(同じ縮尺)
    x0 = 0.75
    for n, (i, ja, en) in enumerate(((0, "タグボート", "tug"), (1, "漁船", "fishing boat"), (3, "プレジャーボート(大)", "pleasure boat, large"), (6, "プレジャーボート(小)", "pleasure boat, small"))):
        s = mi.SHIPS[i]
        ax.add_patch(Polygon(boxes(np.array([x0]), np.array([5.6 - 0.42 * n]), np.array([0.0]), np.array([s["length"]]), np.array([s["width"]]))[0], fc="white", ec=C_MEAS, lw=0.9, zorder=6))
        ax.text(x0 + 0.25, 5.6 - 0.42 * n, L(ja, en), va="center", fontsize=8)
    ax.text(0.5, 6.05, L("船の模型(同じ縮尺)", "ship models (same scale)"), fontsize=8, va="center")
    ax.set_xlim(-0.05, 9.3)
    ax.set_ylim(-0.1, 7.1)
    ax.set_ylabel("y (m)")
    clean(ax, False)
    ax.set_xticklabels([])
    # 断面
    ax = fig.add_axes((0.07, 0.06, 0.92, 0.19))
    x = np.array((0, mi.SLOPE, mi.TOE, mi.END))
    z = np.array((0, 0, mi.BED_TOE, mi.BED_END))
    ax.fill_between(x, z, mi.LEVEL[1], color=C_WATER, lw=0)
    ax.fill_between(np.append(x, (mi.END, 9.3)), np.append(z, (0.75, 0.75)), -0.05, color=C_WALL, lw=0)
    for k, ls in ((1, "-"), (2, "--")):
        ax.plot((0, mi.END), (mi.LEVEL[k],) * 2, ls=ls, color=C_CALC, lw=1.3)
        ax.text(0.15, mi.LEVEL[k] + (0.012 if k == 1 else -0.015), L(f"CASE-{k} の静水面", f"still water, CASE-{k}"), color=C_MEAS, fontsize=8, va="bottom" if k == 1 else "top")
    ax.add_patch(Rectangle((mi.WATER - mi.THICK, 0.36), mi.THICK, 0.40, fc=C_EDGE, ec="none"))
    ax.text(4.35, 0.12, "1/3", fontsize=8.5)
    ax.text(7.0, 0.52, "1/100", fontsize=8.5)
    ax.set_xlim(-0.05, 9.3)
    ax.set_ylim(-0.05, 0.83)
    ax.set_xlabel(L("造波板からの距離 x (m)", "distance from the paddle x (m)"))
    ax.set_ylabel(L("高さ (m)", "height (m)"))
    clean(ax, False)
    save(fig, "setup.svg")


def fig_flow():
    fig, axes = plt.subplots(4, 1, figsize=(8.2, 7.2), sharex=True)
    t = FLOW["t"]
    for ax, (k, n, c, lab) in zip(axes, FLOW_ROWS):
        ax.plot(t, FLOW[k + "_exp"], color=C_MEAS, lw=1.2, label=L("実験", "experiment"))
        ax.plot(t, FLOW[k + "_cal"], color=C_REF, lw=1.1, ls="--", label=L("論文の著者の計算", "computation in the paper"))
        q = probe("1_fleet", n)
        ax.plot(q[0], q[c], color=C_CALC, lw=1.4, label=L("この例題の計算", "computed (this example)"))
        ax.set_ylabel(lab)
        ax.axvspan(0, mi.PADDLE["period"], color="#f4f4f4", zorder=0, lw=0)
        clean(ax)
    axes[0].text(mi.PADDLE["period"] / 2, axes[0].get_ylim()[1], L("造波板が動いている間", "paddle moving"), ha="center", va="bottom", fontsize=8, color=C_NOTE)
    axes[0].legend(frameon=False, ncol=3, fontsize=8, loc="lower right", bbox_to_anchor=(1.0, 1.0))
    axes[-1].set_xlabel(L("造波を始めてからの時刻 (s)", "time since the start of the wave (s)"))
    axes[-1].set_xlim(0, 60)
    fig.tight_layout(h_pad=0.6)
    save(fig, "flow.svg")


def fig_maps(times=(0, 10, 20, 30, 60)):
    cases = [c for c in ("1_fleet", "2_fleet") if done(c)]
    fig, axes = plt.subplots(len(cases), len(times), figsize=(9.6, 2.05 * len(cases)), sharex=True, sharey=True, squeeze=False)
    fig.subplots_adjust(left=0.055, right=0.905, top=0.93, bottom=0.115, wspace=0.05, hspace=0.06)
    for n, (row, c) in enumerate(zip(axes, cases)):
        g, s = Grid(c), Swarm(c)
        pick = s.trial <= mi.TRIALS
        size = np.array([(mi.SHIPS[int(q.split("/")[0]) - 1]["length"], mi.SHIPS[int(q.split("/")[0]) - 1]["width"]) for q in s.name])
        for ax, t in zip(row, times):
            if t:
                h, u, v = g.read("H", t), g.read("u", t), -g.read("v", t)
                a = np.ma.masked_where(~g.mask | (h < 1.0e-4), np.hypot(u, v))
                im = ax.imshow(a, origin="lower", extent=(0, mi.NX_M, 0, mi.WIDTH), cmap="Blues", vmin=0, vmax=0.4, interpolation="nearest", zorder=0)
                q = np.s_[3::8, 3::8]
                X, Y = np.meshgrid(g.x, g.y)
                ok = g.mask[q] & (h[q] > 1.0e-3)
                ax.quiver(X[q][ok], Y[q][ok], u[q][ok], v[q][ok], color=C_NOTE, scale=5.0, width=0.004, zorder=2)
            basin(ax, "none" if t else C_WATER)
            i = int(np.argmin(abs(s.t - t)))
            ax.add_collection(PolyCollection(boxes(s.x[i][pick], s.y[i][pick], s.angle[i][pick], size[pick, 0], size[pick, 1]),
                                             facecolors=[START[k] for k in s.start[pick]], edgecolors="white", linewidths=0.25, zorder=6))
            ax.set_xlim(3.0, 9.25)
            ax.set_ylim(0.4, 6.6)
            clean(ax, False)
            if n == 0:
                ax.set_title(L(f"{t} 秒", f"{t} s"), fontsize=9)
        row[0].set_ylabel(f"CASE-{c[0]}\ny (m)")
    for ax in axes[-1]:
        ax.set_xlabel("x (m)")
    cax = fig.add_axes((0.918, 0.18, 0.012, 0.45))
    fig.colorbar(im, cax=cax).set_label(L("流速 (m/s)", "speed (m/s)"))
    fig.legend(handles=[Patch(fc=START[k], label=L(f"{k} から出発", f"started in {k}")) for k in "ABC"], loc="upper left", ncol=1, frameon=False, fontsize=7.5, bbox_to_anchor=(0.903, 0.95), handlelength=1.2)
    save(fig, "maps.webp")


REGION = (("off", L("沖へ出た", "out to sea"), "#f47230"), ("bay", L("湾に残った", "in the bay"), "#d9e6f7"), ("inner", L("奥の水路", "inner channel"), "#257de0"))


def fig_share(tab):
    who = [("exp", L("実験", "experiment")), ("ships", L("船(全体に一様)", "ships, uniform")), ("near", L("船(岸寄り)", "ships, nearshore")), ("debris", L("瓦礫(全体に一様)", "debris, uniform")),
           ("cal", L("論文の計算", "paper's model"))]
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 5.6), sharey=True)
    for ax, k in zip(axes, (1, 2)):
        pos, y = [], 0.0
        for s in "ABC":
            ax.text(0.0, y - 0.72, NAME[s] if k == 1 else "", fontsize=8.5, color=C_MEAS, transform=ax.get_yaxis_transform(), ha="left", va="center")
            for key, lab in who:
                v = tab.get((k, s, key))
                if v is not None:
                    left = 0.0
                    for (r, name, color), w in zip(REGION, v):
                        ax.barh(y, w, left=left, height=0.8, color=color, ec="white", lw=1.0)
                        if w >= 5:
                            ax.text(left + w / 2, y, "%.0f" % w, ha="center", va="center", fontsize=7.5, color=C_MEAS if r != "inner" else "white")
                        left += w
                pos.append((y, lab))
                y += 1.0
            y += 0.95
        ax.set_yticks([p for p, _ in pos], [q for _, q in pos], fontsize=8)
        ax.set_ylim(y - 1.2, -1.05)
        ax.set_xlim(0, 100)
        ax.set_xlabel(L("隻数の割合 (%)", "share of the ships (%)"))
        ax.set_title(L(f"CASE-{k}({'岸側の水深 5.5 cm' if k == 1 else '岸側の水深 0 cm'})", f"CASE-{k} (depth at the shore end {'5.5' if k == 1 else '0'} cm)"), fontsize=9, pad=16)
        clean(ax, False)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    fig.legend(handles=[Patch(fc=c, label=n) for _, n, c in REGION], loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.05))
    fig.tight_layout(w_pad=1.5)
    save(fig, "share.svg")


def fig_tracks():
    cases = [c for c in ("1_start", "2_start") if done(c)]
    fig, axes = plt.subplots(len(cases), 3, figsize=(8.0, 3.45 * len(cases)), sharex=True, sharey=True, squeeze=False)
    fig.subplots_adjust(left=0.075, right=0.99, top=0.95, bottom=0.12, wspace=0.05, hspace=0.06)
    for n, (row, c) in enumerate(zip(axes, cases)):
        s = Swarm(c)
        area = np.array([n[:2] for n in s.name])
        for ax, k in zip(row, ("AS", "BS", "CS")):
            basin(ax)
            for i in np.flatnonzero(area == k):
                m = s.until(i)
                ax.plot(s.x[:m, i], s.y[:m, i], color=C_CALC, lw=0.35, alpha=0.25, zorder=3)
                ax.plot(s.x[m - 1, i], s.y[m - 1, i], ".", color=C_CALC, ms=3.2, mew=0, alpha=0.8, zorder=6)
            q = [r for r in TRACKS if r["case"] == s.k and r["area"] == k]
            ax.plot([r["x0"] for r in q], [r["y0"] for r in q], "o", ms=3.2, mfc="white", mec=C_MEAS, mew=0.8, zorder=7)
            ax.plot([r["x1_exp"] for r in q], [r["y1_exp"] for r in q], "x", ms=5, mec=C_ALT, mew=1.6, zorder=8)
            ax.set_xlim(4.6, 9.25)
            ax.set_ylim(0.5, 6.5)
            clean(ax, False)
            if n == 0:
                ax.set_title(NAME[AREA[k]], fontsize=9)
        row[0].set_ylabel(f"CASE-{s.k}\ny (m)")
    for ax in axes[-1]:
        ax.set_xlabel("x (m)")
    fig.legend(handles=[Line2D([], [], marker="o", ls="", ms=4, mfc="white", mec=C_MEAS, label=L("実験の出発点", "start in the experiment")),
                        Line2D([], [], marker="x", ls="", ms=5, mec=C_ALT, mew=1.6, label=L("実験の終わりの位置", "end in the experiment")),
                        Line2D([], [], color=C_CALC, lw=1.0, alpha=0.6, label=L("計算の軌跡(出発点ごとに 18 通り)", "computed tracks (18 for each start)")),
                        Line2D([], [], marker=".", ls="", ms=6, color=C_CALC, label=L("計算の終わりの位置", "computed end"))],
               loc="lower center", ncol=4, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.015))
    save(fig, "tracks.webp")


def after(t):
    """造波板が止まった後の時刻か"""
    return t > mi.PADDLE["period"] - 0.1


def mean_flow(case):
    """造波板が止まった後の、流速の時間平均 (格子, u, v)。v は北向きが正"""
    g = Grid(case)
    t = [w for w in g.no if after(w)]
    return g, sum(g.read("u", w) for w in t) / len(t), -sum(g.read("v", w) for w in t) / len(t)


def fig_grid():
    """格子の大きさで変わる、平均の流れと、C の円から出た船(出発点ごとに 1 隻)"""
    levels = (-6, -3, -1.5, -0.5, 0.5, 1.5, 3, 6)
    cmap = ListedColormap(("#257de0", "#6aabf1", "#b6d5f8", "#efefef", "#fac7c3", "#f28f8b", "#dc3c3d"))
    norm = BoundaryNorm(levels, cmap.N)
    fig, axes = plt.subplots(1, len(GRIDS), figsize=(9.6, 3.9), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.055, right=0.90, top=0.92, bottom=0.17, wspace=0.05)
    for ax, (cm, c) in zip(axes, GRIDS):
        (g, u, v), f = mean_flow(c), Swarm(c)
        im = ax.imshow(np.ma.masked_where(~g.mask, 100.0 * u), origin="lower", extent=(0, mi.NX_M, 0, mi.WIDTH), cmap=cmap, norm=norm, interpolation="nearest", zorder=2)
        k = round(0.32 / g.dx)
        q = np.s_[k // 2::k, k // 2::k]
        X, Y = np.meshgrid(g.x, g.y)
        ax.quiver(X[q][g.mask[q]], Y[q][g.mask[q]], u[q][g.mask[q]], v[q][g.mask[q]], color=C_NOTE, scale=0.6, width=0.0035, zorder=5)
        basin(ax, "none")
        ax.plot([mi.WATER] * 2, [mi.INNER[0], mi.SIDE[1]], color=C_MEAS, lw=0.9, ls="--", zorder=6)
        area, number = starts_of(f, 1)
        for n in np.unique(number[area == "CS"]):
            i = np.flatnonzero(number == n)[0]
            ax.plot(f.x[after(f.t), i], f.y[after(f.t), i], color=C_MEAS, lw=0.7, alpha=0.7, zorder=7)
            ax.plot(f.x[-1, i], f.y[-1, i], "o", ms=4, mfc=C_MEAS, mec="white", mew=0.6, zorder=8)
        ax.set_xlim(4.4, 9.25)
        ax.set_ylim(0.5, 6.5)
        clean(ax, False)
        ax.set_title(L(f"格子 {cm} cm", f"{cm} cm grid"), fontsize=9)
        ax.set_xlabel("x (m)")
    axes[0].set_ylabel("y (m)")
    cax = fig.add_axes((0.912, 0.25, 0.013, 0.55))
    fig.colorbar(im, cax=cax, ticks=levels, format="%g", spacing="uniform", extend="both").set_label(L("平均の岸沖の流速 (cm/s、岸向きが正)", "mean cross-shore velocity\n(cm/s, + towards the shore)"))
    fig.legend(handles=[Line2D([], [], color=C_MEAS, lw=0.9, alpha=0.7, label=L("C の円から出た船の軌跡(造波が終わった後)", "tracks of ships from circle C (after the wave maker stops)")),
                        Line2D([], [], ls="", marker="o", ms=4, mfc=C_MEAS, mec="white", label=L("終わりの位置", "end")),
                        Line2D([], [], color=C_MEAS, lw=0.9, ls="--", label=L("この線を越えると「沖」", "line that counts as out to sea"))],
               loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.48, -0.02))
    save(fig, "grid.webp")


def fig_debris(times=(12, 18, 23, 60)):
    """同じ出発点から流した、瓦礫の分布(瓦礫モデル)と船の位置。瓦礫は、その回の全量に対する 1 セルの量の割合で描く"""
    cases = [k for k in (1, 2) if done(f"{k}_start") and all(done(f"{k}_debris{s}_start") for s in "ABC")]
    if not cases:
        return
    fig, axes = plt.subplots(len(cases), len(times), figsize=(9.6, 2.45 * len(cases)), sharex=True, sharey=True, squeeze=False)
    fig.subplots_adjust(left=0.055, right=0.905, top=0.93, bottom=0.105, wspace=0.05, hspace=0.06)
    levels = (0.01, 0.03, 0.1, 0.3, 1, 3, 10)
    norm, cmap = BoundaryNorm(levels, len(levels) - 1), ListedColormap(plt.get_cmap("Oranges")(np.linspace(0.18, 0.85, len(levels) - 1)))
    for n, (row, k) in enumerate(zip(axes, cases)):
        g, f = [Grid(f"{k}_debris{s}_start") for s in "ABC"], Swarm(f"{k}_start")
        for ax, t in zip(row, times):
            near = min(g[0].no, key=lambda w: abs(w - t))
            a = sum(q.read("Bf", near) + q.read("Bd", near) for q in g)
            a = 100.0 * a / a.sum()
            im = ax.imshow(np.ma.masked_where(~g[0].mask | (a < levels[0]), a), origin="lower", extent=(0, mi.NX_M, 0, mi.WIDTH), cmap=cmap, norm=norm, interpolation="nearest", zorder=2)
            basin(ax)
            basin(ax, "none")
            i = int(np.argmin(abs(f.t - t)))
            ax.plot(f.x[i], f.y[i], ".", ms=2.2, mew=0, color=C_CALC, zorder=6)
            ax.set_xlim(2.4, 9.25)
            ax.set_ylim(0.4, 6.6)
            clean(ax, False)
            if n == 0:
                ax.set_title(L(f"{t} 秒", f"{t} s"), fontsize=9)
        row[0].set_ylabel(f"CASE-{k}\ny (m)")
    for ax in axes[-1]:
        ax.set_xlabel("x (m)")
    cax = fig.add_axes((0.918, 0.14, 0.012, 0.52))
    fig.colorbar(im, cax=cax, ticks=levels, format="%g", spacing="uniform").set_label(L("瓦礫(1 セルの量 ÷ 全量、%)", "debris (amount in a cell / total, %)"))
    fig.legend(handles=[Line2D([], [], ls="", marker=".", ms=5, mew=0, color=C_CALC, label=L("船", "ships")), Patch(fc=cmap(3), label=L("瓦礫", "debris"))],
               loc="upper left", frameon=False, fontsize=8, bbox_to_anchor=(0.903, 0.95), handlelength=1.2)
    save(fig, "debris.webp")


def fig_place():
    cases = [c for c in ("1_place", "2_place") if done(c)]
    fig, axes = plt.subplots(len(cases), 2, figsize=(8.0, 3.35 * len(cases)), sharex=True, sharey=True, squeeze=False)
    fig.subplots_adjust(left=0.07, right=0.90, top=0.94, bottom=0.07, wspace=0.05, hspace=0.10)
    levels = (0.5, 1, 2, 5, 10, 20, 50, 100)
    norm, cmap = BoundaryNorm(levels, len(levels) - 1), ListedColormap(plt.get_cmap("Oranges")(np.linspace(0.15, 1.0, len(levels) - 1)))
    for n, (row, c) in enumerate(zip(axes, cases)):
        g = Grid(c)
        for ax, key, lab in zip(row, ("pass", "stop"), (L("船が上を通った回の割合", "share of the trials with a ship passing"), L("終わりに船が座礁していた回の割合", "share of the trials with a ship aground at the end"))):
            a = 100.0 * np.fromfile(path(c, f"drift_{key}.bil"), "<f4").reshape(g.ny, g.nx)[::-1]
            im = ax.imshow(np.ma.masked_where(~g.mask | (a <= 0), a), origin="lower", extent=(0, mi.NX_M, 0, mi.WIDTH), cmap=cmap, norm=norm, interpolation="nearest", zorder=2)
            basin(ax)
            basin(ax, "none")
            for k, x, y in mi.PLACES:
                ax.add_patch(Circle((x, y), mi.RADIUS, fc="none", ec=C_MEAS, lw=1.0, zorder=6))
            ax.set_xlim(3.0, 9.25)
            ax.set_ylim(0.4, 6.6)
            clean(ax, False)
            if n == 0:
                ax.set_title(lab, fontsize=9)
        row[0].set_ylabel(f"CASE-{c[0]}\ny (m)")
    for ax in axes[-1]:
        ax.set_xlabel("x (m)")
    cax = fig.add_axes((0.915, 0.30, 0.014, 0.40))
    fig.colorbar(im, cax=cax, ticks=levels, format="%g", spacing="uniform").set_label(L("回の割合 (%)", "share of the trials (%)"))
    save(fig, "place.webp")


PART = ((0.99, "#fdd8b3"), (0.90, "#fda762"), (0.50, "#d94801"))      # 確率の高いセルから順に足した合計と、その範囲の色


def prob_panel(ax, g, group, k, a):
    """群 group の終わりの確率の地図(沖へ出なかった分の 50・90・99 % が入る範囲)と、図-4 の円 a から出た実験の船の終わりの位置"""
    p = g.read(f"Pf{group}_", T_END)
    order = np.argsort(-p, axis=None)
    below = np.empty(p.size)
    below[order] = np.concatenate(([0.0], np.cumsum(p.flat[order])[:-1])) / p.sum()      # より確率の高いセルの合計
    below = np.where(p > 0, below.reshape(p.shape), 9.0)
    c = sum((below < q).astype(int) for q, _ in PART)
    ax.imshow(np.ma.masked_equal(c, 0), origin="lower", extent=(0, g.nx * g.dx, 0, g.ny * g.dx), cmap=ListedColormap([v for _, v in PART]),
              vmin=0.5, vmax=len(PART) + 0.5, interpolation="nearest", zorder=2)
    basin(ax)
    basin(ax, "none")
    x0, y0 = mi.PLACES[list(AREA).index(a)][1:]
    ax.add_patch(Circle((x0, y0), mi.RADIUS, fc="none", ec=C_MEAS, lw=1.0, zorder=6))
    q = [r for r in TRACKS if r["case"] == k and r["area"] == a]
    for out, mark in ((False, "o"), (True, "<")):
        s = [r for r in q if (r["xmin_exp"] < 5.0) == out]
        ax.plot([r["x1_exp"] for r in s], [r["y1_exp"] for r in s], mark, ms=4.2, mfc="white", mec=C_MEAS, mew=0.9, zorder=8)
    ax.text(4.0, 4.0 if a == "AS" else 3.5, L("沖へ出る割合\n計算 %.0f %%\n実験 %.0f %%", "out to sea\nmodel %.0f %%\nexp. %.0f %%") % (drifters(g, group)[0][0], measured(k, a)[0][0]),
            ha="center", va="center", fontsize=7.5, linespacing=1.5, zorder=7)
    ax.set_xlim(3.0, 9.25)
    ax.set_ylim(0.4, 6.6)
    clean(ax, False)


def prob_legend(fig, y):
    fig.legend(handles=[Patch(fc=c, label=L("%.0f %% が入る範囲", "area holding %.0f %%") % (100 * q)) for q, c in PART[::-1]]
               + [Line2D([], [], marker="o", ls="", ms=6, mfc="none", mec=C_MEAS, label=L("出発点の円", "starting circle")),
                  Line2D([], [], marker="o", ls="", ms=4.2, mfc="white", mec=C_MEAS, mew=0.9, label=L("実験の終わりの位置", "end in the experiment")),
                  Line2D([], [], marker="<", ls="", ms=4.2, mfc="white", mec=C_MEAS, mew=0.9, label=L("同(沖へ出た船)", "same, ships that went out to sea"))],
               loc="lower center", ncol=6, frameon=False, fontsize=7.5, bbox_to_anchor=(0.52, y), handletextpad=0.4, columnspacing=1.1)


def fig_prob():
    cases = [c for c in ("1_drifters", "2_drifters") if done(c)]
    fig, axes = plt.subplots(len(cases), 3, figsize=(8.4, 2.95 * len(cases)), sharex=True, sharey=True, squeeze=False)
    fig.subplots_adjust(left=0.07, right=0.995, top=0.95, bottom=0.115, wspace=0.04, hspace=0.05)
    for n, (row, c) in enumerate(zip(axes, cases)):
        g = Grid(c)
        for i, (ax, a) in enumerate(zip(row, AREA)):                      # 群 1〜3 = 既定の広がり、円 A・B・C
            prob_panel(ax, g, i + 1, int(c[0]), a)
            if n == 0:
                ax.set_title(NAME[AREA[a]], fontsize=9)
        row[0].set_ylabel(f"CASE-{c[0]}\ny (m)")
    for ax in axes[-1]:
        ax.set_xlabel("x (m)")
    prob_legend(fig, -0.01)
    save(fig, "prob.webp")


def fig_prob_disp():
    g = Grid("1_drifters")
    fig, axes = plt.subplots(1, 3, figsize=(8.4, 3.2), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.07, right=0.995, top=0.91, bottom=0.205, wspace=0.04)
    for ax, m in zip(axes, sorted(mi.SPREAD)):
        prob_panel(ax, g, 3 * mi.SPREAD.index(m) + 3, 1, "CS")
        ax.set_title(L("広がりの係数 df_disp = %d", "spreading coefficient df_disp = %d") % m + (L("(既定)", " (default)") if m == mi.SPREAD[0] else ""), fontsize=9)
        ax.set_xlabel("x (m)")
    axes[0].set_ylabel("y (m)")
    prob_legend(fig, -0.02)
    save(fig, "prob_disp.webp")


# ---------------------------------------------------------------- 数表
FLOW_ROWS = (("P2", 1, 1, L("P2 の水位 (m)", "level at P2 (m)")), ("P7", 2, 1, L("P7 の水位 (m)", "level at P7 (m)")),
             ("P6u", 3, 2, L("P6 の u (m/s)", "u at P6 (m/s)")), ("P6v", 3, 3, L("P6 の v (m/s)", "v at P6 (m/s)")))


def bins(t, v):
    """計算の時系列を、計測(0.25 秒ごとの平均)と同じ時刻の平均にする"""
    fine = np.arange(0.0, T_END + 1e-9, 0.01)
    f = np.interp(fine, t, v)
    return np.array([f[(fine >= q - 0.1251) & (fine <= q + 0.1251)].mean() for q in FLOW["t"]])


def table_flow(cases):
    print("Flow of CASE-1: root mean square difference / root mean square of the measurement (correlation)")
    print("%-22s" % "" + "".join("%22s" % f"{k}" for k, *_ in FLOW_ROWS))
    rows = [("paper's model", {k: FLOW[k + "_cal"] for k, *_ in FLOW_ROWS})] + [(c, {k: bins(*(lambda q: (q[0], q[i]))(probe(c, n))) for k, n, i, _ in FLOW_ROWS}) for c in cases]
    for name, v in rows:
        for a, b in ((0, 30), (30, 60)):
            m = (FLOW["t"] >= a) & (FLOW["t"] <= b)
            print("%-22s" % f"{name} {a}-{b} s" + "".join("%22s" % "%.2f (%.2f)" % (
                math.sqrt(((v[k] - FLOW[k + "_exp"])[m] ** 2).mean() / (FLOW[k + "_exp"][m] ** 2).mean()), np.corrcoef(v[k][m], FLOW[k + "_exp"][m])[0, 1]) for k, *_ in FLOW_ROWS))


def show(v):
    return "%3.0f/%3.0f/%3.0f" % tuple(v)


def table_share():
    """出発した領域ごとの行き先。図の値を返す"""
    tab = {}
    print("\nWhere the ships end (%): out to sea / in the bay / inner channel")
    for k in (1, 2):
        c = f"{k}_fleet"
        for s in "ABC":
            tab[k, s, "exp"], tab[k, s, "cal"] = reference(k, s, "exp"), reference(k, s, "cal")
        line, last = {}, {}
        if done(c):
            f = Swarm(c)
            every, near = f.share(), f.share(f.x[0] > SHOREWARD)
            sets = [f.share((f.trial - 1) // mi.TRIALS == q) for q in range(mi.SETS)]
            for s in "ABC":
                tab[k, s, "ships"], last[s] = every[s][0], f.last(f.start == s)
                tab[k, s, "near"] = near[s][0]
                line[s] = "%s  (%d ships; out to sea %.0f-%.0f in the 4 sets; by the end position only %s)" % (
                    show(every[s][0]), every[s][1], min(q[s][0][0] for q in sets), max(q[s][0][0] for q in sets), show(last[s]))
        for s in "ABC":
            d = f"{k}_debris{s}"
            extra = ""
            if done(d):
                tab[k, s, "debris"], most = debris(d)
                extra = "  (largest share out to sea at any time %.0f)" % most
            print("CASE-%d from %s: experiment %s | ships %s | started nearer to the shore than x = %.1f m %s | debris model %s%s | paper's model %s" % (
                k, s, show(tab[k, s, "exp"]), line.get(s, "-"), SHOREWARD, "%s (%d ships)" % (show(near[s][0]), near[s][1]) if s in line else "-",
                show(tab[k, s, "debris"]) if done(d) else "-", extra, show(tab[k, s, "cal"])))
        for who in ("ships", "near", "debris", "cal"):
            if all((k, s, who) in tab for s in "ABC"):
                print("   mean difference from the experiment, %-7s %.1f points" % (who, np.mean([abs(tab[k, s, who] - tab[k, s, "exp"]) for s in "ABC"])))
        if last:
            print("   mean difference from the experiment, ships counted by the end position only %.1f points" % np.mean([abs(last[s] - tab[k, s, "exp"]) for s in "ABC"]))
    return tab


def starts_of(f, k):
    """図-4 の出発点から流した船の、(円, 出発点の番号)。番号は TRACKS の、同じケースの中の順"""
    out = np.array([(q[:2], int(q.split("/")[0][2:]) - 1) if q[:2] in AREA else ("", -1) for q in f.name], dtype=object)
    return out[:, 0], out[:, 1].astype(int)


def circles(f, k, last=False):
    """図-4 の円ごとの (沖, 湾, 奥) の割合 (%)。出発点ごとの割合を平均する。last では、終わりの位置だけで数える"""
    area, number = starts_of(f, k)
    sea, land = (f.x[-1] < mi.WATER, f.x[-1] > mi.MOUTH) if last else (f.off, f.inner)
    out = {}
    for a in AREA:
        one = [(sea[number == n].mean(), land[number == n].mean()) for n in np.unique(number[area == a])]
        off, inner = 100.0 * np.mean(one, axis=0)
        out[a] = np.array((off, 100.0 - off - inner, inner))
    return out


def measured(k, a, who="exp"):
    """図-4 の円 a から出た船の (沖, 湾, 奥) の割合 (%) と隻数。who = exp(実験)、cal(論文の著者の計算)"""
    q = [r for r in TRACKS if r["case"] == k and r["area"] == a]
    off, x = np.array([r[f"xmin_{who}"] < 5.0 for r in q]), np.array([r[f"x1_{who}"] for r in q])
    inner = ~off & (x > mi.MOUTH)
    return 100.0 * np.array((off.mean(), 1.0 - off.mean() - inner.mean(), inner.mean())), len(q)


def table_tracks():
    print("\nShips that start in the circles of Figure 4 (out to sea / in the bay / inner channel, %) and the distance between the ends (m, median)")
    for k in (1, 2):
        c = f"{k}_start"
        f = Swarm(c) if done(c) else None
        one = [r for r in TRACKS if r["case"] == k]
        for a in ("AS", "BS", "CS"):
            q = [r for r in one if r["area"] == a]
            s0, e = np.array([(r["x0"], r["y0"]) for r in q]), np.array([(r["x1_exp"], r["y1_exp"]) for r in q])
            i, j = np.triu_indices(len(q), 1)
            near = np.hypot(*(s0[i] - s0[j]).T) < 0.1
            text = "CASE-%d %s (%2d starts): experiment %s | paper's model %s" % (k, a, len(q), show(measured(k, a)[0]), show(measured(k, a, "cal")[0]))
            dist = "paper's model %.2f, pairs of ships that start within 0.1 m in the experiment %.2f (%d pairs)" % (
                np.median([math.hypot(r["x1_exp"] - r["x1_cal"], r["y1_exp"] - r["y1_cal"]) for r in q]), np.median(np.hypot(*(e[i] - e[j]).T)[near]), near.sum())
            if f:
                area, number = starts_of(f, k)
                gap = []
                for n in np.unique(number[area == a]):
                    m = np.flatnonzero(number == n)
                    out = np.array([f.until(i) - 1 for i in m])
                    gap.append(np.median(np.hypot(f.x[out, m] - one[n]["x1_exp"], f.y[out, m] - one[n]["y1_exp"])))
                text += " | ships %s" % show(circles(f, k)[a])
                dist += ", ships %.2f" % np.median(gap)
            print(text)
            print("    distance: " + dist)


def table_debris():
    """瓦礫モデルと、1 隻ずつ動かした計算。どちらも、終わりの位置だけで数える"""
    print("\nDebris model and the ships moved one by one, from the circles of Figure 4, both counted by the end position only (out to sea / in the bay / inner channel, %)")
    for k in (1, 2):
        names = [f"{k}_debris{s}_start" for s in "ABC"]
        if not (done(f"{k}_start") and all(done(c) for c in names)):
            continue
        ships, gap = circles(Swarm(f"{k}_start"), k, last=True), []
        for a, c in zip(AREA, names):
            exp, (d, most) = measured(k, a)[0], debris(c)
            gap.append((abs(d - exp).mean(), abs(ships[a] - exp).mean(), abs(d - ships[a]).mean()))
            print("CASE-%d %s: experiment %s | debris model %s (largest share out to sea at any time %.0f) | ships %s" % (k, a, show(exp), show(d), most, show(ships[a])))
        print("   mean difference: debris model from the experiment %.1f, ships from the experiment %.1f, debris model from the ships %.1f points" % tuple(np.mean(gap, 0)))


def spread(a, b=None):
    """点の組の間の距離の中央値。b があれば、a の点と b の点の組"""
    if b is None:
        i, j = np.triu_indices(len(a), 1)
        return np.median(np.hypot(*(a[i] - a[j]).T))
    return np.median(np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1]))


def table_spread():
    """近い所から出た船の、終わりの位置のばらつき(沖へ出た船は、線を越えた所)"""
    print("\nSpread of the ends of ships that start close together (m, median distance between two ships)")
    for k in (1, 2):
        if not done(f"{k}_start"):
            continue
        f = Swarm(f"{k}_start")
        area, number = starts_of(f, k)
        one = [r for r in TRACKS if r["case"] == k]
        last = np.array([f.until(i) - 1 for i in range(len(f.name))])
        end = np.stack([f.x[last, range(len(last))], f.y[last, range(len(last))]], 1)
        region = np.where(f.off, 0, np.where(f.inner, 2, 1))
        same = np.array([len(set(region[number == n])) == 1 for n in range(len(one))])
        for a in ("AS", "BS", "CS"):
            ns = np.array([n for n, r in enumerate(one) if r["area"] == a])
            s0, e = np.array([(one[n]["x0"], one[n]["y0"]) for n in ns]), np.array([(one[n]["x1_exp"], one[n]["y1_exp"]) for n in ns])
            i, j = np.triu_indices(len(ns), 1)
            near = np.hypot(*(s0[i] - s0[j]).T) < 0.1
            print("CASE-%d %s: starts within 0.1 m of each other (%d pairs): experiment %.2f, computed %.2f | the ships of one start, computed %.2f; all of them end in the same region for %.0f %% of the starts" % (
                k, a, near.sum(), np.median(np.hypot(*(e[i] - e[j]).T)[near]), np.median([spread(end[number == ns[p]], end[number == ns[q]]) for p, q in zip(i[near], j[near])]),
                np.median([spread(end[number == n]) for n in ns]), 100 * same[ns].mean()))
        print("CASE-%d all circles: all the ships of one start end in the same region for %.0f %% of the starts" % (k, 100 * same.mean()))


def table_follow():
    """浮いている船の速度と、船のいる所の水の速度の差"""
    print("\nHow closely the ships follow the water, by the kind of ship (after 5 s, ships that touch the bed left out): rms difference between the two velocities / rms speed of the water (%)")
    for k in (1, 2):
        if done(f"{k}_start"):
            f = Swarm(f"{k}_start")
            model = np.array([(int(q.split("/")[1]) - 1) % 9 for q in f.name])      # 名前の終わりの番号は、9 隻の模型を順に 2 回(make_init.py の starts)
            ok = (f.aground <= 0) & (f.t[:, None] > 5.0)
            d2, w2 = (f.vx - f.wx) ** 2 + (f.vy - f.wy) ** 2, f.wx ** 2 + f.wy ** 2
            out = []
            for name, i in (("tug", (0,)), ("fishing boat", (1, 2)), ("large pleasure boat", (3, 4, 5)), ("small pleasure boat", (6, 7, 8))):
                m = ok & np.isin(model, i)
                out.append("%s %.0f" % (name, 100 * math.sqrt(d2[m].mean() / w2[m].mean())))
            print("CASE-%d: " % k + ", ".join(out))


def table_moves():
    """岸へ・沖へ・岸へ・沖への動きの大きさ(中央値)"""
    print("\nHow far the ships that start in the circles of Figure 4 move towards the shore (+) and out to sea (-), median (m)")
    num = lambda v: math.nan if v == "" else float(v)      # noqa: E731
    for k in (1, 2):
        runs = [c for c in (f"{k}_start", f"{k}_ships_dx8", f"{k}_ships_dx2", f"{k}_ships_t20") if done(c)]
        runs = [(c, Swarm(c)) for c in runs]
        for a in ("AS", "BS", "CS"):
            q = [r for r in TRACKS if r["case"] == k and r["area"] == a]
            rows = [(w, np.array([[num(r[f"m{i}_{w}"]) for i in (1, 2, 3, 4)] for r in q])) for w in ("exp", "cal")]
            rows += [(c, np.array([moves(f.x[:f.until(i), i]) for i in np.flatnonzero(starts_of(f, k)[0] == a)])) for c, f in runs]
            for name, v in rows:
                print("CASE-%d %s %-14s" % (k, a, {"exp": "experiment", "cal": "paper's model"}.get(name, name)) + " ".join("%+6.2f" % w for w in np.nanmedian(v, 0))
                      + ("   (%d of %d tracks end at the line)" % (sum(r["xmin_exp"] < 5.0 for r in q), len(q)) if name == "exp" else ""))


def table_grid():
    """格子の大きさと、CASE-1 の円から出た船の終わりの位置・C の側の側壁に沿う平均の流れ"""
    print("\nGrid size and the ships that start in the circles of Figure 4 in CASE-1: x at the end (m, median of the ships) from A, B, C; where the ships from B end (%%);"
          " mean cross-shore velocity (cm/s, + towards the shore) after the wave maker stops, at x = %g-%g m within %g m of the side wall on the side of C" % ALONG)
    for cm, c in GRIDS:
        if done(c):
            f = Swarm(c)
            area = starts_of(f, 1)[0]
            g, u, _ = mean_flow(c)
            X, Y = np.meshgrid(g.x, g.y)
            m = g.mask & (X > ALONG[0]) & (X < ALONG[1]) & (Y > mi.shore(X)[1] - ALONG[2])
            print("%d cm: x at the end %s | from B %s | mean velocity %+.1f" % (cm, " ".join("%.2f" % np.median(f.x[-1, area == a]) for a in AREA), show(circles(f, 1)["BS"]), 100.0 * u[m].mean()))


def table_place():
    print("\nOne ship in each of the three places, 200 trials (out to sea / in the bay / inner channel, %; aground at the end, %)")
    for k in (1, 2):
        if done(f"{k}_place"):
            f = Swarm(f"{k}_place")
            for s, a in zip("ABC", ("AS", "BS", "CS")):
                m = np.array([n.startswith(s + "/") for n in f.name])
                out, inner = 100 * f.off[m].mean(), 100 * f.inner[m].mean()
                still = (f.aground[-1][m] > 1.0e-3) & (np.hypot(f.vx[-1][m], f.vy[-1][m]) < 1.0e-3)      # drift_ships.py の座礁の判定と同じ
                exp, n = measured(k, a)
                print("CASE-%d %s: %s, aground %3.0f | experiment (%d ships) %s" % (k, s, show((out, 100 - out - inner, inner)), 100 * still.mean(), n, show(exp)))


def table_prob():
    print("\nProbability map of ENCflow (fn_drifters) from each of the three places (out to sea / in the bay / inner channel, %; aground at the end, %)")
    for k in (1, 2):
        c = f"{k}_drifters"
        if done(c):
            g = Grid(c)
            for i, a in enumerate(AREA):
                line = []
                for m in sorted(mi.SPREAD):
                    v, still = drifters(g, 3 * mi.SPREAD.index(m) + i + 1)
                    line.append("spread %2d: %s, aground %3.0f" % (m, show(v), still))
                exp, n = measured(k, a)
                print("CASE-%d %s: %s | experiment (%d ships) %s" % (k, AREA[a], " | ".join(line), n, show(exp)))


def table_sens():
    print("\nSensitivity (the 270 ships of the first 30 trials): out to sea (%) from A, B, C and inner channel (%) from A, B, C;"
          " mean difference from the experiment (points); ships whose region changes (%); distance between the ends of the same ship in the two runs (m, median)")
    for k in (1, 2):
        if not done(f"{k}_fleet"):
            continue
        f = Swarm(f"{k}_fleet")
        first = f.trial <= mi.TRIALS
        base = np.array([f.off, f.inner])[:, first]
        end = lambda s, m: np.array([s.x[-1, m], s.y[-1, m]])                                       # noqa: E731
        moved = lambda s, m: (100 * (1 - (base == np.array([s.off[m], s.inner[m]])).all(0).mean()), np.median(np.hypot(*(end(s, m) - end(f, first)))))      # noqa: E731
        rows = [("standard", f.share(first), (0.0, 0.0))]
        if done(f"{k}_force"):                           # base は、標準と同じ船・同じ係数。一緒に載せた船が違うので、1 刻みを分ける数だけが違う
            g = Swarm(f"{k}_force")
            kind = np.array([n.split("-")[0] for n in g.name])
            rows += [(v, g.share(kind == v), moved(g, kind == v)) for v in mi.VARIANTS]
        for tag in ("dx8", "dx2", "t20"):
            if done(f"{k}_ships_{tag}"):
                g = Swarm(f"{k}_ships_{tag}")
                rows.append((tag, g.share(g.fleet), moved(g, g.fleet)))
        rows.append(("all 1080", f.share(), (0.0, 0.0)))
        for name, s, changed in rows:
            print("CASE-%d %-10s out %3.0f %3.0f %3.0f   inner %3.0f %3.0f %3.0f   difference %4.1f   changed %3.0f   moved %.2f" % (
                k, name, *(s[q][0][0] for q in "ABC"), *(s[q][0][2] for q in "ABC"), np.mean([abs(s[q][0] - reference(k, q, "exp")) for q in "ABC"]), *changed))
    print("The ships that start in the circles of Figure 4 (out to sea / in the bay / inner channel, %):")
    for k in (1, 2):
        for name, c in [("standard", f"{k}_start")] + [(tag, f"{k}_ships_{tag}") for tag in ("dx8", "dx2", "t20")]:
            if done(c):
                print("CASE-%d %-10s" % (k, name) + " | ".join("%s %s" % (a, show(v)) for a, v in circles(Swarm(c), k).items()))


def main():
    if done("1_fleet"):
        table_flow([c for c in ("1_fleet", "1_ships_dx8", "1_ships_dx2", "1_ships_t20") if done(c)])
    tab = table_share()
    table_tracks()
    table_debris()
    table_spread()
    table_follow()
    table_moves()
    table_place()
    table_prob()
    table_sens()
    table_grid()
    fig_setup()
    if done("1_fleet"):
        fig_flow()
        fig_maps()
        fig_share(tab)
    if done("1_start") or done("2_start"):
        fig_tracks()
    if all(done(c) for _, c in GRIDS):
        fig_grid()
    fig_debris()
    if done("1_place") or done("2_place"):
        fig_place()
    if done("1_drifters") or done("2_drifters"):
        fig_prob()
    if done("1_drifters"):
        fig_prob_disp()


if __name__ == "__main__":
    main()
