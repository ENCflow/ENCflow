#!/usr/bin/env python3
"""missouri_dye: 計算と計測の比べ(図と数表)

  python3 plot_results.py          日本語の図(figs/)
  python3 plot_results.py en       英語の図(en/figs/)
  python3 plot_results.py tables   数表(標準出力。英語版の README の表はこれを写したもの、日本語の README の表はその訳)

  setup.webp     川の地図と水深、10 断面の位置、流速を測った 2 断面の水深と流速(計測と計算)
  plume.webp     上から見た染料の濃度。計算の分布の上に、計測した点を同じ色の目盛りで重ねる
  profiles.svg   断面 1〜10 の、川幅の方向の濃度の分布(計測と計算)
  spread.svg     分布の重心・広がり・両岸の濃度の、距離による変化
  grid.svg       格子の計算で実際に働く混合の強さと、格子の幅

量の定義(数表と README):
  断面の平均     濃度を川幅の方向に平均した値(流量の重みは付けない)。岸までは、端の点の値で延ばす
  分布の形       濃度 / 断面の平均。染料は途中で失われるので、計測も計算もこの形で比べる
  重心・広がり   分布の重心の、左岸からの距離と、標準偏差
  実際の混合     格子の計算と同じ広がりになる、流管の式(streamtube.py。格子の数値拡散がない)の混合係数 / (h u*)。流れは
                 格子の計算の結果を使う。与えた混合係数に、格子の数値拡散の分が加わった値になる
終わった計算の結果だけを扱う(H9999 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402
import streamtube as st  # noqa: E402

EN = "en" in sys.argv[1:]
FT = mi.FT
CACHE = {}


def L(ja, en):
    return en if EN else ja


# ---------------------------------------------------------------- 計算の結果
def rdir(case):
    return os.path.join(HERE, "result_" + case)


def finished(case):
    return os.path.isfile(os.path.join(rdir(case), "H9999.bil"))


def fields(case, number=9998):
    """(格子, 水深, 流速 u, 流速 v, 濃度 µg/L)。9998 は最後の時刻の出力"""
    key = (case, number)
    if key not in CACHE:
        g = mi.make_grid(mi.ALL[case])
        a = [np.fromfile(os.path.join(rdir(case), f"{q}{number:04d}.bil"), "<f4").reshape(g.ny, g.nx).astype(float) for q in "HuvC"]
        CACHE[key] = (g, a[0], a[1], a[2], 1000 * a[3])
    return CACHE[key]


def along(case, number=9998):
    """川に沿った格子の上の (位置 x, 中心線からの距離 n(右岸から左岸へ), 水深, 流れの方向の流速, 濃度) [n, x]"""
    g, h, u, v, c = fields(case, number)
    if not mi.ALL[case]["map"]:
        return g.x, g.n[::-1], h[::-1], np.where(h > 0, u, 0.0)[::-1], c[::-1]
    x, n = np.arange(-mi.UP + 16, mi.XS[-1] + 400, 16.0), np.arange(-116, 117, 4.0)
    px, py = g.point(x[None, :], n[:, None])
    fi, fj = (px - g.x0) / g.dx - 0.5, (g.y0 - py) / g.dy - 0.5       # 周りの 4 セルの、川のセルだけの重みつき平均
    i, j = np.floor(fi).astype(int), np.floor(fj).astype(int)
    a, b = fi - i, fj - j
    speed, tot, out = np.hypot(u, v), 0.0, [0.0, 0.0, 0.0]
    for dj, di, w in ((0, 0, (1 - a) * (1 - b)), (0, 1, a * (1 - b)), (1, 0, (1 - a) * b), (1, 1, a * b)):
        jj, ii = np.clip(j + dj, 0, g.ny - 1), np.clip(i + di, 0, g.nx - 1)
        w = w * g.wet[jj, ii]
        tot = tot + w
        out = [o + w * q[jj, ii] for o, q in zip(out, (h, speed, c))]
    inside = np.abs(n)[:, None] < mi.width(x)[None, :] / 2
    ok = inside & (tot > 1e-6)
    return x, n, *(np.where(ok, o / np.where(ok, tot, 1.0), 0.0) for o in out)


def across(case, k, number=9998):
    """断面 k の (左岸からの距離 m, 濃度 µg/L, 水深 m, 流速 m/s)。左岸から並べる"""
    x, n, h, v, c = along(case, number)
    i = int(np.searchsorted(x, mi.XS[k - 1])) - 1
    a = (mi.XS[k - 1] - x[i]) / (x[i + 1] - x[i])
    ok = (h[:, i] > 0) & (h[:, i + 1] > 0)
    y = mi.WS[k - 1] / 2 - n
    return tuple(q[ok][::-1] for q in (y, *((1 - a) * q[:, i] + a * q[:, i + 1] for q in (c, h, v))))


# ---------------------------------------------------------------- 分布の指標
def measured(k):
    """断面 k の計測の (左岸からの距離 m, 濃度 µg/L)"""
    p = mi.samples(k)
    return p[:, 0] * FT, p[:, 1]


def stats(y, c, w):
    """断面の平均の濃度と、分布の重心・標準偏差 (m)・ピークと両岸の濃度(平均に対する比)。岸までは、端の点の値で延ばす"""
    a, b = np.r_[0.0, y, w], np.r_[c[0], c, c[-1]]
    area = np.trapezoid(b, a)
    m = np.trapezoid(a * b, a) / area
    mean = area / w
    return {"mean": mean, "centre": m, "sigma": np.sqrt(np.trapezoid(b * (a - m) ** 2, a) / area), "peak": c.max() / mean,
            "left": c[0] / mean, "right": c[-1] / mean}


def compare(case, k, number=9998):
    """断面 k の (計測の指標, 計算の指標, 平均で割った濃度の差の 2 乗平均の平方根)"""
    w = mi.WS[k - 1]
    y, c = measured(k)
    ym, cm, _, _ = across(case, k, number)
    a, b = stats(y, c, w), stats(ym, cm, w)
    d = c / a["mean"] - np.interp(y, ym, cm) / b["mean"]
    return a, b, float(np.sqrt(np.trapezoid(d ** 2, y) / (y[-1] - y[0])))


def scores(case, first=2):
    """断面 first〜10 をまとめた (重心の差の 2 乗平均の平方根 / 幅, 標準偏差の比の平均(対数), 分布の差)"""
    r = [compare(case, k) for k in range(first, 11)]
    w = mi.WS[first - 1:]
    return (float(np.sqrt(np.mean([((b["centre"] - a["centre"]) / q) ** 2 for (a, b, _), q in zip(r, w)]))),
            float(np.exp(np.mean([np.log(b["sigma"] / a["sigma"]) for a, b, _ in r]))),
            float(np.sqrt(np.mean([e ** 2 for _, _, e in r]))))


# ---------------------------------------------------------------- 流れ
def surface(case, number=9998):
    """(位置 x, 断面の平均の水位 m)。断面 1 から断面 10 まで"""
    g, h, _, _, _ = fields(case, number)
    z = np.loadtxt(os.path.join(HERE, mi.input_dir(mi.ALL[case]), "z.txt"))
    k = (g.x >= mi.XS[0]) & (g.x <= mi.XS[-1])
    wet = h > 0.05
    return g.x[k], (np.where(wet, z + h, 0.0).sum(axis=0) / wet.sum(axis=0))[k]


def head_loss(case, number=9998, first=1000.0, last=9500.0):
    """位置 first〜last の (水頭の損失 m, 横断の各点の水深から Manning の式で求めた損失 m, 平均の水深 m)。

    2 つの比が 1 を超える分は、流速の違う流れが混ざり合う抵抗と、格子による余分な抵抗"""
    g, h, u, v, _ = fields(case, number)
    z = np.loadtxt(os.path.join(HERE, mi.input_dir(mi.ALL[case]), "z.txt"))
    xs, dn, row = np.arange(first, last + 1, 50.0), 0.5, []
    for x in xs:
        n = np.arange(-mi.width(x) / 2 + dn / 2, mi.width(x) / 2, dn)
        j, i = g.cell(np.full(n.shape, x), n)
        j, i = j[h[j, i] > 0.05], i[h[j, i] > 0.05]
        d, q, s2 = h[j, i], h[j, i] * np.hypot(u[j, i], v[j, i]), u[j, i] ** 2 + v[j, i] ** 2
        row.append((np.mean(z[j, i] + d) + (q * s2).sum() / q.sum() / (2 * 9.8), (d ** (5 / 3)).sum() * dn / mi.ALL[case]["rn"], d.mean()))
    head, conveyance, depth = np.array(row).T
    return head[0] - head[-1], float(np.trapezoid((mi.DISCHARGE / conveyance) ** 2, xs)), depth.mean()


def section(case, name, number=9998):
    """流速を測った断面の計算の (左岸からの距離 ft, 水深 ft, 流速 ft/s)。マイル 645 は、左岸の 70 ft を除いて計算している"""
    x, n, h, v, _ = along(case, number)
    s = {"upstream": x[0], "mile645": mi.X_645}[name]
    i = int(np.argmin(np.abs(x - s)))
    ok = h[:, i] > 0
    y = (mi.width(x[i]) / 2 - n[ok])[::-1] / FT
    a = mi.CUT if name == "mile645" else mi.profile(name, "depth")[0, 0]
    b = mi.profile(name, "depth")[-1, 0]
    return a + y * FT / mi.width(x[i]) * (b - a), h[ok, i][::-1] / FT, v[ok, i][::-1] / FT


def flow_check(case):
    """(水面の勾配, 想定した水面との差の最小と最大 m, 断面の流量の最小と最大 m3/s, マイル 645 の流速の比べ)"""
    xs, level = surface(case)
    x, n, h, v, _ = along(case)
    q = (h * v).sum(axis=0) * (n[1] - n[0])
    k = (x >= 0) & (x <= mi.XS[-1])
    y, _, u = section(case, "mile645")
    p = mi.profile("mile645", "velocity")
    p = p[(p[:, 0] > mi.CUT) & (p[:, 1] > 0)]
    d = level + mi.SLOPE * (xs + mi.UP)
    return {"slope": -np.polyfit(xs, level, 1)[0], "off": (d.min(), d.max()), "q": (q[k].min(), q[k].max()),
            "points": np.c_[p, np.interp(p[:, 0], y, u)], "umax": float(v.max())}


def ledger(case):
    """染料の台帳(wq.csv)の列の名前と、最後の行"""
    with open(os.path.join(rdir(case), "wq.csv"), encoding="utf-8") as f:
        rows = [r.split(",") for r in f.read().splitlines() if r and not r.startswith("#")]
    return dict(zip([c.strip() for c in rows[0]], [float(v) for v in rows[-1]]))


# ---------------------------------------------------------------- 補助の解(streamtube.py)
def tube(case, mix, start=None):
    """case の流れの上の、流管の式の解。断面 1〜10 の (左岸からの距離 m, 濃度 µg/L) の並び"""
    x, n, h, v, _ = along(case)
    if start is None:
        start = release(case)
    first = 0 if start[0] < mi.XS[0] - 1 else 1
    res = st.march(x, n, h, v, mi.ALL[case]["rn"], mix, start, mi.XS[first:])
    out = [None] * first
    for k, c in zip(range(first, 10), res):
        i = int(np.argmin(np.abs(x - mi.XS[k])))
        ok = h[:, i] > 0
        out.append(((mi.WS[k] / 2 - n)[ok][::-1], 1000 * c[ok][::-1]))
    return out


def release(case):
    """染料を入れる位置と速さ(計算に与えたセルの中心と、そのセルに入れる速さ)"""
    opt = mi.ALL[case]
    if opt["map"]:
        opt = mi.SEC1
    g = mi.make_grid(opt)
    s = mi.source(opt, g)
    return g.x[s[0][0] - 1] - g.dx / 2, [g.n[j - 1] for _, j, _ in s], [q for _, _, q in s]


def fit_mixing(case, ks, to="grid"):
    """断面 ks の標準偏差が、計算(to = "grid"。実際の混合)か計測(to = "measured")と最も近くなる、流管の式の混合係数 / (h u*)"""
    goal = [compare(case, k)[to == "grid"]["sigma"] for k in ks]

    def miss(mix):
        t = tube(case, mix)
        return np.mean([np.log(stats(*t[k - 1], mi.WS[k - 1])["sigma"] / g) for k, g in zip(ks, goal)])

    lo, hi = 0.01, 6.0
    for _ in range(18):
        mid = np.sqrt(lo * hi)
        lo, hi = (mid, hi) if miss(mid) < 0 else (lo, mid)
    return float(np.sqrt(lo * hi))


# ---------------------------------------------------------------- 図
def figure_tools():
    """matplotlib と図の保存(test/Scripts/figsave.py)を用意する"""
    global plt, FIGSAVE, FIGS, HEAT
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    d = HERE
    while not os.path.isfile(os.path.join(d, "test", "Scripts", "figsave.py")):
        if os.path.dirname(d) == d:
            break
        d = os.path.dirname(d)
    sys.path.insert(0, os.path.join(d, "test", "Scripts"))
    try:
        import figsave as FIGSAVE
    except ImportError:                      # リポジトリの外に写したとき
        FIGSAVE = None
    FIGS = os.path.join(HERE, "en", "figs") if EN else os.path.join(HERE, "figs")
    plt.rcParams.update({"font.family": ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"], "axes.unicode_minus": False,
                         "font.size": 8.5, "axes.edgecolor": "#9c9c9c", "axes.linewidth": 0.7, "xtick.color": C_NOTE,
                         "ytick.color": C_NOTE, "axes.titlesize": 9, "axes.titlelocation": "left", "legend.frameon": False,
                         "legend.fontsize": 8, "axes.spines.top": False, "axes.spines.right": False})
    HEAT = LinearSegmentedColormap.from_list("dye", ["#ffffff", "#fbd9c6", "#f7a87f", "#f47230", "#b84a10", "#5e2405"])


# 色: 計測 = 黒、計算 = 青(断面 1 から)・橙(橋から)・緑(まっすぐな水路の混合係数)・灰(補助の線)
C_MEAS, C_NOTE, C_GRID = "#191919", "#666666", "#e4e4e4"
C_SEC1, C_BRIDGE, C_LOW, C_GRAY = "#257de0", "#f47230", "#00b894", "#9c9c9c"
STYLE = {"sec1": (C_SEC1, "-"), "bridge": (C_BRIDGE, "-"), "straight": (C_LOW, "-"), "nomix": (C_GRAY, "--"), "flat": (C_GRAY, ":")}


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                                    # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(os.path.relpath(path, HERE))


def grid(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)


def case_name(case):
    return {"sec1": L("計算: 断面 1 の計測から(0.6 h u*)", "Computed from section 1 (0.6 h u*)"),
            "bridge": L("計算: 橋の 1 点から(0.6 h u*)", "Computed from the bridge (0.6 h u*)"),
            "straight": L("計算: 断面 1 から、0.15 h u*", "Computed from section 1, 0.15 h u*"),
            "nomix": L("計算: 断面 1 から、混合係数なし", "Computed from section 1, no coefficient"),
            "flat": L("計算: 断面 1 から、平らな川底", "Computed from section 1, flat bed")}[case]


def draw_setup(case="sec1"):
    """川の地図と水深、断面の位置、流速を測った 2 断面の水深と流速"""
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.gridspec import GridSpec
    blue = LinearSegmentedColormap.from_list("depth", ["#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
    fig = plt.figure(figsize=(11.2, 6.4))
    gs = GridSpec(3, 3, figure=fig, width_ratios=[1.75, 1, 1], height_ratios=[0.95, 1, 1], wspace=0.24, hspace=0.52)
    # (a) 地図
    ax, m = fig.add_subplot(gs[:, 0]), mi.make_grid(mi.ALL["plan8"])
    ext = [m.x0 / 1000, (m.x0 + m.nx * m.dx) / 1000, (m.y0 - m.ny * m.dy) / 1000, m.y0 / 1000]
    im = ax.imshow(np.where(m.wet, m.h, np.nan), extent=ext, cmap=blue, vmin=0, vmax=6, interpolation="nearest")
    for k, x in enumerate(mi.XS, 1):
        a, b = (m.point(x, side * mi.width(x) * 0.5) for side in (1.0, -1.0))
        ax.plot([a[0] / 1000, b[0] / 1000], [a[1] / 1000, b[1] / 1000], color=C_MEAS, lw=1.4)
        t = m.point(x, 230 if k < 10 else 300)
        ax.text(t[0] / 1000, t[1] / 1000, f"{k}", ha="center", va="center", fontsize=8.5, color=C_MEAS)
    s = m.point(0.0, mi.SOURCE - mi.width(0.0) / 2)
    ax.plot(s[0] / 1000, s[1] / 1000, "o", ms=6, color=C_BRIDGE, mec="white", mew=0.8, zorder=5)
    ax.text(0.2, 0.0, L("橋(染料を入れた所)", "Bridge (dye release)"), va="center", fontsize=8.5, color=C_MEAS)
    a, b = m.point(1850.0, 420), m.point(2600.0, 420)
    ax.annotate("", xy=(b[0] / 1000, b[1] / 1000), xytext=(a[0] / 1000, a[1] / 1000), arrowprops={"arrowstyle": "-|>", "color": C_NOTE, "lw": 1.2})
    ax.text((a[0] + b[0]) / 2000 + 0.12, (a[1] + b[1]) / 2000 + 0.08, L("流れ", "Flow"), va="center", fontsize=8.5, color=C_NOTE)
    ax.set_aspect("equal")
    ax.set_xlim(-0.45, 6.75)
    ax.set_ylim(-7.15, 0.4)
    ax.set_xlabel(L("東へ (km)", "East (km)"))
    ax.set_ylabel(L("北へ (km)", "North (km)"))
    ax.set_title(L("(a) 川の形と水深、断面 1〜10", "(a) Plan of the river, depth, and sections 1-10"))
    fig.colorbar(im, cax=ax.inset_axes([0.55, 0.93, 0.4, 0.022]), orientation="horizontal", label=L("水深 (m)", "Depth (m)"))
    # (b) 計算の格子の上の水深
    ax, g = fig.add_subplot(gs[0, 1:]), mi.make_grid(mi.ALL[case])
    ax.imshow(np.where(g.wet, g.h, np.nan), extent=[-mi.UP / 1000, (g.x[-1] + g.dx / 2) / 1000, -g.ny * g.dy / 2, g.ny * g.dy / 2], cmap=blue,
              vmin=0, vmax=6, interpolation="nearest", aspect="auto")
    for k, x in enumerate(mi.XS, 1):
        ax.plot([x / 1000] * 2, [-mi.width(x) / 2, mi.width(x) / 2], color=C_MEAS, lw=0.9)
        ax.text(x / 1000, mi.width(x) / 2 + 8, f"{k}", ha="center", fontsize=8, color=C_MEAS)
    ax.plot(0, mi.SOURCE - mi.width(0.0) / 2, "o", ms=6, color=C_BRIDGE, mec="white", mew=0.8)
    ax.set_ylim(-125, 145)
    ax.set_xlabel(L("橋からの距離 (km)", "Distance from the bridge (km)"))
    ax.set_ylabel(L("川幅の方向 (m)", "Across (m)"))
    ax.set_title(L("(b) まっすぐに伸ばした計算の川(上が左岸)", "(b) The straightened river of the computation (left bank at the top)"))
    # (c)〜(f) 2 断面の水深と流速
    head = {"upstream": L("橋の 305 m 上流", "305 m above the bridge"), "mile645": L("橋の 5.3 km 下流", "5.3 km below the bridge")}
    for col, name in enumerate(("upstream", "mile645")):
        y, hc, uc = section(case, name)
        for row, (q, val, unit) in enumerate((("depth", hc, L("水深 (m)", "Depth (m)")), ("velocity", uc, L("流速 (m/s)", "Velocity (m/s)")))):
            ax, p = fig.add_subplot(gs[1 + row, 1 + col]), mi.profile(name, q)
            ax.plot(y * FT, val * FT, color=C_SEC1, lw=1.8, label=L("計算", "Computed"))
            ax.plot(p[:, 0] * FT, p[:, 1] * FT, "o", ms=3.6, color=C_MEAS, mec="white", mew=0.4, clip_on=False, label=L("計測", "Measured"))
            ax.set_ylim(0, (6.8 if q == "depth" else 2.9))
            if q == "depth":
                ax.invert_yaxis()
            ax.set_xlim(-3, p[-1, 0] * FT + 3)
            ax.set_ylabel(unit)
            ax.set_title(f"({'cdef'[2 * row + col]}) {head[name]}")
            grid(ax)
            if row == 1:
                ax.set_xlabel(L("左岸からの距離 (m)", "Distance from the left bank (m)"))
            if row == col == 1:
                ax.legend(loc="lower right")
    savefig(fig, "setup.webp")


def draw_profiles(cases=("sec1", "bridge"), number=9998):
    """断面ごとの、濃度 / 断面の平均の分布"""
    fig, axes = plt.subplots(2, 5, figsize=(11.2, 5.0))
    for k, ax in zip(range(1, 11), axes.flat):
        w = mi.WS[k - 1]
        for case in cases:
            y, c, _, _ = across(case, k, number)
            ax.plot(y, c / stats(y, c, w)["mean"], color=STYLE[case][0], ls=STYLE[case][1], lw=1.8, label=case_name(case))
        y, c = measured(k)
        ax.plot(y, c / stats(y, c, w)["mean"], "o", ms=3.4, color=C_MEAS, mec="white", mew=0.4, label=L("計測", "Measured"))
        ax.set_title(L(f"断面 {k}({mi.XS[k - 1] / 1000:.1f} km)", f"Section {k} ({mi.XS[k - 1] / 1000:.1f} km)"))
        ax.set_xlim(0, w)
        ax.set_ylim(0, None)
        grid(ax)
    for ax in axes[1]:
        ax.set_xlabel(L("左岸からの距離 (m)", "Distance from the left bank (m)"))
    for ax in axes[:, 0]:
        ax.set_ylabel(L("濃度 / 断面の平均", "Concentration / section mean"))
    h, t = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, t, loc="upper center", ncol=len(h), bbox_to_anchor=(0.5, 1.045))
    fig.tight_layout()
    savefig(fig, "profiles.svg")


def draw_plume(cases=("bridge", "sec1"), number=9998):
    """上から見た濃度 / 断面の平均の分布と、計測した点"""
    fig, axes = plt.subplots(len(cases), 1, figsize=(11.2, 2.45 * len(cases) + 0.5), sharex=True)
    for ax, case in zip(np.atleast_1d(axes), cases):
        x, n, h, _, c = along(case, number)
        wet = h > 0
        mean = np.where(wet, c, 0).sum(axis=0) / np.maximum(wet.sum(axis=0), 1)
        r = np.where(wet, c / np.maximum(mean, 1e-9), np.nan)
        r[:, x < (0 if case == "bridge" else mi.XS[0])] = np.where(wet[:, x < (0 if case == "bridge" else mi.XS[0])], 0.0, np.nan)
        im = ax.pcolormesh(x / 1000, n, r, cmap=HEAT, vmin=0, vmax=5, shading="nearest", rasterized=True)
        xx = np.linspace(-0.2, 10.4, 400)
        for side in (1, -1):
            ax.plot(xx, side * mi.width(xx * 1000) / 2, color="#8c8578", lw=1.0)
        for k in range(1, 11):
            y, m = measured(k)
            ax.scatter(np.full(len(y), mi.XS[k - 1] / 1000), mi.WS[k - 1] / 2 - y, c=m / stats(y, m, mi.WS[k - 1])["mean"], cmap=HEAT,
                       vmin=0, vmax=5, s=26, edgecolor=C_MEAS, linewidth=0.6, zorder=5)
            ax.text(mi.XS[k - 1] / 1000, mi.WS[k - 1] / 2 + 6, f"{k}", ha="center", fontsize=8, color=C_MEAS)
        ax.set_ylim(-125, 135)
        ax.set_xlim(-0.25, 10.4)
        ax.set_ylabel(L("川幅の方向 (m)", "Across the river (m)"))
        ax.set_title(case_name(case))
        for side, text in ((1, L("左岸", "Left bank")), (-1, L("右岸", "Right bank"))):              # 断面の番号と重ならない、断面 8 と 9 の間に
            ax.text(7.6, side * (mi.width(7600.0) / 2 + 6), text, fontsize=8, color=C_NOTE, ha="center", va="bottom" if side > 0 else "top")
    np.atleast_1d(axes)[-1].set_xlabel(L("橋からの距離 (km)", "Distance from the bridge (km)"))
    fig.colorbar(im, ax=axes, shrink=0.8, pad=0.015, label=L("濃度 / 断面の平均", "Concentration / section mean"))
    savefig(fig, "plume.webp")


def draw_spread(number=9998):
    """重心・広がり・両岸の濃度の、距離による変化"""
    fig, axes = plt.subplots(1, 3, figsize=(11.2, 3.5))
    km, w = mi.XS / 1000, mi.WS
    show = [c for c in ("sec1", "bridge", "straight", "nomix") if finished(c)]
    obs = [stats(*measured(k), w[k - 1]) for k in range(1, 11)]
    val = {c: [compare(c, k, number)[1] for k in range(1, 11)] for c in show + (["flat"] if finished("flat") else [])}
    for case in [c for c in ("sec1", "bridge", "flat") if c in val]:
        axes[0].plot(km, [100 * v["centre"] / q for v, q in zip(val[case], w)], color=STYLE[case][0], ls=STYLE[case][1], lw=1.8,
                     label=case_name(case))
    axes[0].plot(km, [100 * v["centre"] / q for v, q in zip(obs, w)], "o", ms=5, color=C_MEAS, label=L("計測", "Measured"))
    axes[0].set_ylabel(L("左岸からの距離 / 川幅 (%)", "Distance from the left bank / width (%)"))
    axes[0].set_title(L("(a) 帯の中心(濃度の重心)", "(a) Centre of the plume (centroid)"))
    for case in show:
        axes[1].plot(km, [v["sigma"] for v in val[case]], color=STYLE[case][0], ls=STYLE[case][1], lw=1.8, label=case_name(case))
    axes[1].plot(km, [v["sigma"] for v in obs], "o", ms=5, color=C_MEAS)
    axes[1].set_ylabel(L("標準偏差 (m)", "Standard deviation (m)"))
    axes[1].set_title(L("(b) 川幅の方向の広がり", "(b) Spread across the river"))
    for key, mark, ls in (("left", "o", "-"), ("right", "s", "--")):
        axes[2].plot(km, [v[key] for v in val["sec1"]], color=C_SEC1, ls=ls, lw=1.8)
        axes[2].plot(km, [v[key] for v in obs], mark, ms=5, color=C_MEAS, mfc=C_MEAS if key == "left" else "white")
    for mark, ls, face, text in (("o", "-", C_MEAS, L("左岸", "Left bank")), ("s", "--", "white", L("右岸", "Right bank"))):
        axes[2].plot([], [], color=C_SEC1, ls=ls, lw=1.8, marker=mark, ms=5, mfc=face, mec=C_MEAS, label=text)
    axes[2].legend(loc="upper left")
    axes[2].set_ylabel(L("岸の濃度 / 断面の平均", "Concentration at the bank / section mean"))
    axes[2].set_title(L("(c) 両岸の濃度", "(c) Concentration at the banks"))
    for ax in axes:
        ax.set_xlabel(L("橋からの距離 (km)", "Distance from the bridge (km)"))
        ax.set_xlim(0, 10.4)
        ax.set_ylim(0, None)
        grid(ax)
    h, t = axes[0].get_legend_handles_labels()
    h2, t2 = axes[1].get_legend_handles_labels()
    more = [(a, b) for a, b in zip(h2, t2) if b not in t]
    fig.legend(h + [a for a, _ in more], t + [b for _, b in more], loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.13))
    fig.tight_layout()
    savefig(fig, "spread.svg")


GRIDS = {"coarse": "32 m × 8 m", "plan8": "8 m × 8 m", "plan8_flux0": "8 m × 8 m", "long": "32 m × 4 m", "sec1": "16 m × 4 m", "fine": "16 m × 2 m"}     # 流れの方向 × 横断


def draw_grid():
    """格子の幅による、広がりと実際の混合の違い"""
    show = [c for c in GRIDS if finished(c)]
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.7), width_ratios=[1.25, 1])
    km, ax = mi.XS / 1000, axes[0]
    color = {"coarse": "#84b9f3", "sec1": "#257de0", "fine": "#0e3d7e", "plan8": "#f47230", "plan8_flux0": "#f47230"}   # まっすぐに伸ばした格子は濃さで幅を表す
    more = {"plan8": L("(地図の上の形)", " (on the map)"), "plan8_flux0": L("(同じ形。水の流量のまま)", " (same; water's own discharge)")}
    name = {c: GRIDS[c] + more.get(c, "") for c in show}
    for c in [c for c in color if c in show]:
        ax.plot(km, [compare(c, k)[1]["sigma"] for k in range(1, 11)], color=color[c], lw=1.8, ls=(0, (5, 2.5)) if c == "plan8_flux0" else "-", label=name[c])
    t = tube("sec1", mi.MIX)
    ax.plot(km[1:], [stats(*t[k], mi.WS[k])["sigma"] for k in range(1, 10)], "--", color=C_NOTE, lw=1.5,
            label=L("数値拡散のない補助の解", "Auxiliary solution, no numerical diffusion"))
    ax.plot(km, [stats(*measured(k), mi.WS[k - 1])["sigma"] for k in range(1, 11)], "o", ms=5, color=C_MEAS, label=L("計測", "Measured"))
    ax.set_xlabel(L("橋からの距離 (km)", "Distance from the bridge (km)"))
    ax.set_ylabel(L("標準偏差 (m)", "Standard deviation (m)"))
    ax.set_title(L("(a) 川幅の方向の広がり", "(a) Spread across the river"))
    ax.set_xlim(0, 10.4)
    ax.set_ylim(0, None)
    ax.legend(loc="lower right")
    grid(ax)
    ax = axes[1]
    for i, c in enumerate(show[::-1]):
        a, b = mixing(c)
        ax.plot([a, b], [i, i], color="#c9c9c9", lw=2.5, solid_capstyle="round", zorder=1)
        ax.plot(a, i, "o", ms=8, color="white", mec=C_NOTE, mew=1.6, zorder=3, label=L("断面 2〜5(1〜4 km)", "Sections 2-5 (1-4 km)") if i == 0 else None)
        ax.plot(b, i, "o", ms=8, color=C_NOTE, mec="white", zorder=3, label=L("断面 6〜10(5〜10 km)", "Sections 6-10 (5-10 km)") if i == 0 else None)
    ax.axvline(mi.MIX, color=C_MEAS, lw=1.0, ls="--")
    ax.annotate(L("与えた値 0.6", "Input 0.6"), (mi.MIX, len(show) - 0.42), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8,
                color=C_MEAS)
    ax.set_yticks(range(len(show)), [name[c] for c in show[::-1]])
    ax.set_ylim(-0.6, len(show) - 0.2)
    ax.set_xlim(0, None)
    ax.set_xlabel(L("実際の混合 ÷ (h u*)", "Mixing in the run / (h u*)"))
    ax.set_title(L("(b) 格子の計算で実際に働く混合の強さ", "(b) Mixing at work in the grid runs"))
    ax.legend(loc="lower right")
    grid(ax)
    fig.tight_layout()
    savefig(fig, "grid.svg")


# ---------------------------------------------------------------- 数表
def mixing(case):
    """実際の混合(断面 2〜5、断面 6〜10)"""
    key = ("mixing", case)
    if key not in CACHE:
        CACHE[key] = fit_mixing(case, range(2, 6)), fit_mixing(case, range(6, 11))
    return CACHE[key]


def show(title, head, rows):
    """数表を Markdown の表の形で出す(英語版の README の表と同じ)"""
    print(f"\n{title}\n\n| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(r) + " |")


def tables():
    done = [c for c in mi.ALL if finished(c)]
    base = "sec1" if "sec1" in done else done[0]
    f = flow_check(base)
    print(f"{base}: water-surface slope {f['slope']:.6f} (measured {mi.SLOPE}), computed minus assumed water level {f['off'][0]:+.2f} to {f['off'][1]:+.2f} m, "
          f"discharge {f['q'][0]:.1f}-{f['q'][1]:.1f} m3/s (measured {mi.DISCHARGE:.1f}), highest velocity {f['umax']:.2f} m/s")
    p = f["points"]
    show("Velocity 5.3 km below the bridge (m/s; panel (f) of setup.webp)", ["Distance from the left bank (m)", "Measured", "Computed"],
         [[f"{a * FT:.0f}", f"{b * FT:.2f}", f"{c * FT:.2f}"] for a, b, c in p])
    print(f"\nmean of the points {p[:, 1].mean() * FT:.2f} / {p[:, 2].mean() * FT:.2f}, root mean square difference {np.sqrt(((p[:, 1] - p[:, 2]) ** 2).mean()) * FT:.2f} m/s")
    main = [c for c in ("sec1", "bridge") if c in done]
    val = {c: [compare(c, k) for k in range(1, 11)] for c in done}
    obs = [val[base][k][0] for k in range(10)]
    cell = lambda q, k, form, s=1.0: " / ".join(format(v * s, form) for v in [obs[k][q]] + [val[c][k][1][q] for c in main])  # noqa: E731
    names = " / ".join(["measured"] + main)
    show(f"Table 1  Position and spread of the dye ({names})",
         ["Section", "Distance (km)", "Centroid, distance from the left bank / width (%)", "Standard deviation (m)"],
         [[f"{k + 1}", f"{mi.XS[k] / 1000:.2f}", cell("centre", k, ".0f", 100 / mi.WS[k]), cell("sigma", k, ".0f")] for k in range(10)])
    show(f"Table 2  Concentration / section mean ({names})", ["Section", "Distance (km)", "Peak", "Left bank", "Right bank"],
         [[f"{k + 1}", f"{mi.XS[k] / 1000:.2f}", cell("peak", k, ".2f"), cell("left", k, ".2f"), cell("right", k, ".2f")] for k in range(10)])
    for c in main:
        print(f"\n{c}, computed against measured, sections 1-10: centroid (m) " + " ".join(f"{b['centre'] - a['centre']:+.0f}" for a, b, _ in val[c])
              + "; ratio of the standard deviation " + " ".join(f"{b['sigma'] / a['sigma']:.2f}" for a, b, _ in val[c])
              + "; difference in the shape " + " ".join(f"{e:.2f}" for _, _, e in val[c]))
    rows = []
    for c in done:
        a, b, e = scores(c)
        m = mixing(c)
        last = val[c][9][1]
        rows.append([f"`{c}`", f"{100 * a:.1f}", f"{b:.2f}", f"{e:.2f}", f"{m[0]:.2f}", f"{m[1]:.2f}", f"{last['peak']:.2f}", f"{last['left']:.2f}", f"{last['right']:.2f}"])
    show("Table 3  All cases (sections 2-10)", ["Case", "Difference in the centroid (% of the width)", "Standard deviation, ratio to the measurement",
                                                "Difference in the shape", "Mixing at work, sections 2-5", "Mixing at work, sections 6-10",
                                                "Section 10: peak", "Section 10: left bank", "Section 10: right bank"], rows)
    rows = []
    for c in done:
        loss, manning, depth = head_loss(c)
        r = [f"`{c}`", f"{loss:.2f}", f"{manning:.2f}", f"{loss / manning:.2f}", f"{depth:.2f}"]
        if mi.ALL[c]["map"]:
            r += ["-"] * 3
        else:
            f = flow_check(c)
            d = f["points"][:, 1] - f["points"][:, 2]
            r += [f"{f['slope']:.6f}", f"{f['off'][0]:+.2f} to {f['off'][1]:+.2f}", f"{np.sqrt((d ** 2).mean()) * FT:.2f}"]
        rows.append(r)
    show("Flow of all cases (head loss between 1.0 and 9.5 km; velocity 5.3 km below the bridge)",
         ["Case", "Head loss (m)", "Manning formula with the depth at each point (m)", "Ratio", "Mean depth (m)", "Water-surface slope",
          "Computed minus assumed water level (m)", "Velocity, root mean square difference (m/s)"], rows)
    print(f"\nmeasured at section 10: peak {obs[9]['peak']:.2f}, left bank {obs[9]['left']:.2f}, right bank {obs[9]['right']:.2f}")
    print("\nCoefficient with which the auxiliary solution spreads like the measurement (sections 2-10): " + ", ".join(
        f"{c} {fit_mixing(c, range(2, 11), 'measured'):.2f} h u*" for c in main))
    rows = []                                                                       # 目安の幅(0.6 の ±50 %)で変わる量(補助の解)
    for mix in (0.3, 0.6, 0.9):
        t = [stats(*c, w) for c, w in zip(tube(base, mix)[1:], mi.WS[1:])]
        rows.append([f"{mix:g}", f"{np.exp(np.mean([np.log(v['sigma'] / o['sigma']) for v, o in zip(t, obs[1:])])):.2f}", f"{t[-1]['peak']:.2f}"]
                    + [" / ".join(f"{v[key]:.2f}" for v in t[3:]) for key in ("left", "right")])
    rows.append(["(measured)", "1", f"{obs[9]['peak']:.2f}"] + [" / ".join(f"{v[key]:.2f}" for v in obs[4:]) for key in ("left", "right")])
    show(f"Auxiliary solution on the flow of {base} with the range of the guide value, concentration / section mean",
         ["Coefficient / (h u*)", "Standard deviation, ratio to the measurement", "Peak at 10 km",
          "Left bank at " + " / ".join(f"{v / 1000:.1f}" for v in mi.XS[4:]) + " km", "Right bank at the same sections"], rows)
    t = tube(base, mi.MIX, (0.0, [2.0 - mi.width(0.0) / 2], [mi.RATE]))             # 右岸から入れたとき(補助の解だけ)
    print("\nRelease from the right bank at the bridge (auxiliary solution, 0.6 h u*), concentration / section mean at the right / left bank: "
          + ", ".join(f"{mi.XS[k] / 1000:.1f} km {v['right']:.2f} / {v['left']:.3f}"
                      for k, v in ((k, stats(*t[k], mi.WS[k])) for k in (1, 4, 7, 9))))
    print("\nMean concentration (ug/L), measured / computed, and the ratio: " + ", ".join(
        f"{k + 1}: {obs[k]['mean']:.2f} / {val[base][k][1]['mean']:.2f} = {obs[k]['mean'] / val[base][k][1]['mean']:.2f}" for k in range(1, 10)))


def main():
    if "tables" in sys.argv[1:]:
        tables()
        return
    figure_tools()
    draw_setup()
    draw_profiles()
    draw_plume()
    draw_spread()
    draw_grid()


if __name__ == "__main__":
    main()
