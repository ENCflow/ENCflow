"""ea_2d_benchmark の図の部品(matplotlib)。各テストの plot_results.py と plot_overview.py が使う。データの扱いは ea2d.py

  python3 plot_results.py          日本語の図(figs/)
  python3 plot_results.py en       英語の図(en/figs/)
  python3 plot_results.py tables   数表(標準出力)

色の約束: 幅 = 灰(濃い = 浅水流方程式を省略せずに解くモデル、薄い = 報告書が例外とした計算も含む)、ENCflow = 青、
独立の解・計測 = 黒、感度の対照 = 橙(格子間隔・地形)・緑(数値解法)・紫(支配方程式)
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator

import ea2d
from ea2d import BANDS


def find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって読み込む。見つからなければ(スクリプトをリポジトリの外に写したとき)None"""
    d = ea2d.ROOT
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
MODE = sys.argv[1] if len(sys.argv) > 1 else "ja"             # ja・en(図)か tables(数表)
EN = MODE in ("en", "tables")                               # 端末に出す文は英語
plt.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 8.5
plt.rcParams["axes.edgecolor"] = "#9c9c9c"
plt.rcParams["axes.linewidth"] = 0.7
plt.rcParams["xtick.color"] = plt.rcParams["ytick.color"] = "#666666"
plt.rcParams["xtick.labelsize"] = plt.rcParams["ytick.labelsize"] = 7.5


def L(ja, en):
    return en if EN else ja


C_ALL, C_FULL, C_CALC, C_REF, C_NOTE, C_GRID, C_LAND = "#e2e2e2", "#b9b9b9", "#257de0", "#191919", "#666666", "#ececec", "#d9d9d9"
C_DX, C_SCH, C_EQ = "#f47230", "#00b894", "#6a4ce2"
C_WATER = "#cce3fd"
BLUES = LinearSegmentedColormap.from_list("blues", ["#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])
ORANGES = LinearSegmentedColormap.from_list("oranges", ["#fde3d3", "#fab588", "#f47230", "#b04510", "#6b2503"])
PURPLES = LinearSegmentedColormap.from_list("purples", ["#e6e0fb", "#b7a8f1", "#7f69e8", "#4a30b5", "#24135f"])
HALO = [matplotlib.patheffects.withStroke(linewidth=1.8, foreground="white")]
EDGE = [matplotlib.patheffects.withStroke(linewidth=4, foreground="white")]
UNIT = {"1": ("h", 60), "2": ("h", 60), "3": ("s", 1 / 60), "4": (L("分", "min"), 1), "5": ("h", 60), "6A": ("s", 1 / 60), "6B": ("s", 1 / 60), "7": ("h", 60),
        "8A": (L("分", "min"), 1), "8B": (L("分", "min"), 1)}                   # 図の時間の単位と、その 1 単位の分
WHAT = {"level": L("水位 (m)", "level (m)"), "speed": L("流速 (m/s)", "speed (m/s)"), "discharge": L("流量 (m³/s)", "discharge (m³/s)")}
BAND = L("浅水流方程式を解くモデルの幅", "range of the full shallow-water models")
BAND_ALL = L("報告書が例外とした計算も含む幅", "with the runs the report singles out")


def run(here, figures, tables):
    """各テストの plot_results.py の main: 引数が tables なら数表、ja・en なら図"""
    if MODE == "tables":
        tables()
    elif MODE in ("ja", "en"):
        run.figs = os.path.join(here, "en", "figs") if EN else os.path.join(here, "figs")
        figures()
    else:
        sys.exit("usage: python3 plot_results.py [en|tables]")


def savefig(fig, name, dpi=130):
    os.makedirs(run.figs, exist_ok=True)
    path = os.path.join(run.figs, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=dpi, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print(os.path.relpath(path, ea2d.ROOT))


# ---- 系列(幅と計算)----------------------------------------------------------------------------------------------------
def name_of(key, test=False):
    t, p, q = key
    where = L("マンホール", "manhole") if p == "MH" else L("断面 ", "section ") + p if p[0] == "M" else p if p[0] == "G" else L("点 ", "point ") + p
    what = L("水深 (m)", "depth (m)") if q == "level" and t in ("4", "6A", "6B") else WHAT[q]
    return ("%s  " % t if test else "") + "%s  %s" % (where, what)


def pool(t, B, m=2):
    """幅を m 時刻ずつまとめる(下限は最小、上限は最大。図のファイルを小さくする)。欠測で区切った区間ごとに返す"""
    ok = np.isfinite(B[:, 0])
    for r in np.split(np.arange(len(t)), np.flatnonzero(~ok)):
        r = r[ok[r]]
        if len(r) >= 2:
            c = np.unique(np.r_[r[::m], r[-1]])
            w = [B[a:min(a + m, r[-1]) + 1] for a in c]
            yield t[c], np.array([v[:, 0].min() for v in w]), np.array([v[:, 1].max() for v in w])


def tidy(ax, title=None, x=None, y=None):
    """目盛の線と、図の題・軸の名前"""
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, fontsize=8.5, loc="left", pad=3)
    if x:
        ax.set_xlabel(x, color=C_NOTE, labelpad=1, fontsize=8)
    if y:
        ax.set_ylabel(y, color=C_NOTE, labelpad=2, fontsize=8)


def thin(t, y, n=700):
    """図に描く点を n 個までに間引く(各区間の最初の値)"""
    k = max(len(t) // n, 1)
    return t[::k], y[::k]


def panel(ax, key, runs, ref=None, meas=None, xlim=None, ylim=None, test=False, lw=1.4):
    """1 つの系列: 幅(灰)と計算(線)。runs = [({点: 系列}, 色)]、ref = 独立の解の (時刻 分, 値)、meas = 計測の (時刻 分, 値)"""
    (u, f), (t, A, F) = UNIT[key[0]], BANDS[key]
    t = t / f
    x0, x1 = xlim or (max(t[0], 0) if t[0] > 0.1 * t[-1] else 0, t[-1])
    k = (t >= x0 - 0.02 * (x1 - x0)) & (t <= x1 + 0.02 * (x1 - x0))
    for B, c in ((A, C_ALL), (F, C_FULL)):
        if c == C_FULL or not np.allclose(A, F, equal_nan=True):
            for a, lo, hi in pool(t[k], B[k]):
                ax.fill_between(a, lo, hi, color=c, lw=0)
    if meas is not None:
        ax.plot(meas[0] / f, meas[1], ".", color=C_REF, ms=3, zorder=4)
    if ref is not None:
        m = (ref[0] / f >= x0) & (ref[0] / f <= x1)
        ax.plot(*thin(ref[0][m] / f, ref[1][m]), color=C_REF, lw=0.9, ls=(0, (4, 2)), zorder=4)
    for n, (s, col) in enumerate(runs):
        if s and key[1] in s:
            a = s[key[1]]
            m = (a["t"] / f >= x0 - 1e-9) & (a["t"] / f <= x1 + 1e-9)
            ax.plot(*thin(a["t"][m] / f, a[key[2]][m]), color=col, lw=lw, zorder=3 if n else 3.5)
    lo, hi = np.nanmin(A[k]), np.nanmax(A[k])
    ax.set_xlim(x0, x1)
    ax.set_ylim(ylim or (lo - 0.06 * (hi - lo), hi + 0.12 * (hi - lo)))
    ax.xaxis.set_major_locator(MaxNLocator(6, steps=[1, 2, 3, 4, 5, 6, 10] if u == "h" else [1, 2, 3, 5, 6, 10], integer=True))
    tidy(ax, name_of(key, test))


def handles(both=False, ref=None, meas=None, runs=()):
    """凡例: ENCflow、幅、(例外を含む幅、独立の解、計測)、runs = 感度の対照 [(名前, 色)]"""
    P, Ln = matplotlib.patches.Patch, matplotlib.lines.Line2D
    h = [Ln([], [], color=C_CALC, lw=1.6, label="ENCflow")] + [Ln([], [], color=c, lw=1.6, label=n) for n, c in runs]
    h.append(P(color=C_FULL, label=BAND))
    if both:
        h.append(P(color=C_ALL, label=BAND_ALL))
    if ref:
        h.append(Ln([], [], color=C_REF, lw=1, ls=(0, (4, 2)), label=ref))
    if meas:
        h.append(Ln([], [], color=C_REF, marker=".", ls="", ms=5, label=meas))
    return h


def sheet(name, keys, runs, nc=4, legend=None, ref=None, meas=None, lims=None, w=2.45, hgt=1.75, ncol=4):
    """系列の一覧の図。ref・meas = {系列: (時刻 分, 値)}、lims = {系列: (横軸の範囲, 縦軸の範囲)}"""
    nr, rows = (len(keys) + nc - 1) // nc, -(-len(legend or handles()) // ncol)
    fig, axs = plt.subplots(nr, nc, figsize=(w * nc, hgt * nr + 0.3 * rows), squeeze=False)
    for a in axs.flat[len(keys):]:
        a.axis("off")
    for n, (a, k) in enumerate(zip(axs.flat, keys)):
        x, y = (lims or {}).get(k, (None, None))
        panel(a, k, runs, ref=(ref or {}).get(k), meas=(meas or {}).get(k), xlim=x, ylim=y)
        if n + nc >= len(keys):
            a.set_xlabel(L("時間", "time") + " (%s)" % UNIT[k[0]][0], color=C_NOTE, labelpad=1, fontsize=8)
    fig.tight_layout(h_pad=0.8, w_pad=0.7, rect=(0, 0, 1, 1 - 0.24 * rows / fig.get_figheight()))
    fig.legend(handles=legend or handles(), loc="upper center", ncol=ncol, frameon=False, fontsize=8.5, borderaxespad=0.1)
    savefig(fig, name)


# ---- 平面図と縦断 ------------------------------------------------------------------------------------------------------
def shade(z, dx, exag):
    """陰影をつけた淡い灰色の地形"""
    f = np.where(np.isfinite(z), z, np.nanmean(z))
    a = 0.80 + 0.36 * (LightSource(315, 45).hillshade(f, vert_exag=exag, dx=dx, dy=dx) - 0.5) if exag else np.full(z.shape, 0.86)
    return np.dstack([np.clip(a, 0.45, 1)] * 3 + [np.isfinite(z).astype(float)])


def note(ax, text, xy, dx=3, dy=2, size=7, color=C_REF, **kw):
    ax.annotate(text, xy, xytext=(dx, dy), textcoords="offset points", fontsize=size, color=color, zorder=6, path_effects=HALO, **kw)


def mark(ax, pts, label=True, ms=3.8, offset=None):
    """出力点と番号。offset = {点: 番号の位置 (pt)}"""
    for n, x, y in pts:
        ax.plot(x, y, "o", ms=ms, color=C_REF, mec="white", mew=0.6, zorder=5)
        if label:
            note(ax, n, (x, y), *(offset or {}).get(n, (3, 2)))


def scalebar(ax, win, bar, unit=("m", 1), at=(0.04, 0.035)):
    a, b = win[0] + at[0] * (win[1] - win[0]), win[2] + at[1] * (win[3] - win[2])
    ax.plot([a, a + bar], [b, b], color=C_REF, lw=2, solid_capstyle="butt", zorder=6, path_effects=EDGE)
    note(ax, "%g %s" % (bar / unit[1], unit[0]), (a + bar, b), 3, 0, va="center")


def plan(ax, g, z, f=None, vmax=1.0, vmin=0.0, cmap=BLUES, hmin=0.01, exag=5.0, win=None, title=None, pts=(), inflow=(), bar=None, unit=("m", 1),
         offset=None, at=(0.04, 0.035), label=True, alpha=1.0):
    """平面図: 地形の陰影の上に分布 f(hmin 以下は描かない)、出力点、流入の位置(橙)、縮尺。描いた分布を返す"""
    ax.imshow(shade(z, g.dx, exag), extent=g.ext, interpolation="nearest")
    im = None
    if f is not None:
        im = ax.imshow(np.ma.masked_where(~(f > hmin), f), extent=g.ext, cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest", alpha=alpha)
    for a, b in inflow:
        ax.plot(a, b, color=C_DX, lw=3, marker="^" if len(a) == 1 else None, ms=6, mec="white", mew=0.6, solid_capstyle="butt", zorder=5)
    mark(ax, pts, label, offset=offset)
    win = win or g.ext
    ax.set_xlim(*win[:2])
    ax.set_ylim(*win[2:])
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    if title:
        ax.set_title(title, fontsize=8.5, loc="left", pad=3)
    if bar:
        scalebar(ax, win, bar, unit, at)
    return im


def colorbar(fig, im, axs, label, extend="max", **kw):
    c = fig.colorbar(im, ax=axs, extend=extend, **dict({"orientation": "horizontal", "fraction": 0.035, "pad": 0.02, "aspect": 30}, **kw))
    c.ax.tick_params(labelsize=7, length=2)
    c.outline.set_visible(False)
    c.set_label(label, fontsize=8, color=C_NOTE, labelpad=1)
    return c


def maps(name, g, z, F, label, nc, w, vmax, hgt=None, **kw):
    """同じ量の、いくつかの時刻の分布 F = [(題, 分布)] を、1 つの凡例で並べる"""
    win = kw.get("win") or g.ext
    nr = -(-len(F) // nc)
    hgt = hgt or w * (win[3] - win[2]) / (win[1] - win[0])
    fig, axs = plt.subplots(nr, nc, figsize=(w * nc, (hgt + 0.22) * nr + 0.45), squeeze=False, layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, h_pad=0.03, wspace=0.01, hspace=0.01)
    for a in axs.flat[len(F):]:
        a.axis("off")
    for n, (a, (t, f)) in enumerate(zip(axs.flat, F)):
        im = plan(a, g, z, f, vmax=vmax, title=t, **dict(kw, bar=kw.get("bar") if n == 0 else None, label=n == 0))
    colorbar(fig, im, axs, label, aspect=45, fraction=0.03)
    savefig(fig, name)


def land(ax, x, b, y0, color=C_LAND):
    """縦断の地盤"""
    ax.fill_between(x, y0, b, color=color, lw=0)
    ax.plot(x, b, color=C_NOTE, lw=1)


def mark_profile(ax, x, b, pts):
    for n, a, _ in pts:
        y = np.interp(a, x, b)
        ax.plot(a, y, "o", ms=4, color=C_REF, mec="white", mew=0.6, zorder=5)
        note(ax, n, (a, y), 3, 3)
