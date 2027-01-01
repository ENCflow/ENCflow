#!/usr/bin/env python3
"""debris_dam の計算の中で、何が、どの順に起こり、どの過程が働いたかを 1 枚にまとめた図(figs/chain.webp)。

前半と後半の基本ケース(base と breach)の結果だけを使う(事前に make run で計算しておく)。図は、入口のページ(README.md)と、
ユーザーガイドの「ENCflow の全体像」(docs/users_guide/overview.md)に載せる。
  (a) 4 つの時刻の地図  (b) 天端・水位と流量  (c) それぞれの過程が働いた時間
(c) の「地表の流れ」と「土砂・地形」は、分布出力の間(2 分)に水深・地盤高が変わった体積を 1 分あたりに直し、2 つのしきい値で塗り分ける。

  python3 plot_chain.py [en] [OUT.pdf]
引数 en で英語ラベル版を en/figs/ に描く。.pdf を付けると、題を外した形で、そのファイルに書く(論文用。字体を埋め込む)。
"""
import sys

import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib import font_manager, patheffects
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

import plot_results as R
from plot_results import M, T

PDF = next((a for a in sys.argv[1:] if a.endswith(".pdf")), None)
W, H = 1500, 1448                     # 図の大きさ(画素)。座標は左上が原点で、下向きが正
INK, MUTED, RULE, FAINT = "#282c30", "#6b6a66", "#c7c6c2", "#e9edf1"
BLUE, ORANGE, MAGENTA = "#2a78d6", "#eb6834", "#a8336b"
TINT = {BLUE: "#dce9f9", ORANGE: "#fce3d8"}
WATER = LinearSegmentedColormap.from_list("w", ["#a9cdf3", "#2a78d6", "#123c72"])
DEPOSIT = LinearSegmentedColormap.from_list("d", ["#efdcae", "#c98a2b", "#7a4710"])
MOVING = LinearSegmentedColormap.from_list("m", ["#f6b08f", "#eb6834", "#a33a10"])
TOP = {"deposit": 14, "water": 12, "moving": 8}                       # 色の上限 (m)
PICK = ((12, T("斜面が崩れ、土石流が川に届く", "a slope has failed; the debris flow reaches the river")),
        (16, T("土砂が川をせき止める(天然ダム)", "the sediment blocks the river (landslide dam)")),
        (200, T("ダムの上流に水がたまる", "water fills the valley behind the dam")),
        (228, T("ダムが崩れ、洪水が集落に届く", "the dam is eroded; the flood reaches the village")))
SEG = ((0, 20, 0.34, [0, 5, 10, 15, 20], T("土石流とせき止め", "debris flow and damming")),     # 始まり・終わり (分)・幅の割合・目盛り・名前
       (20, 212, 0.24, [60, 100, 140, 180], T("水がたまる", "filling")),
       (212, 240, 0.42, [212, 216, 220, 224, 228, 232, 236, 240], T("決壊と洪水", "breach and flood")))
LEFT, RIGHT, GAP = 250, 1452, 14                                       # (b)・(c) の横の範囲と、区間の間のすき間 (画素)
LIMITS = (1.0e3, 1.0e4)                                                # 塗り分けのしきい値 (m³/分)
HALO = [patheffects.withStroke(linewidth=2.6, foreground="white")]


# ---------------------------------------------------------------- 描くための小さな道具
def text(ax, x, y, s, size=9.0, color=INK, ha="left", va="center", **kw):
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, linespacing=1.35, **{"zorder": 20, **kw})


def line(ax, pts, color=INK, lw=1.0, z=5, **kw):
    ax.plot(*zip(*pts), color=color, lw=lw, zorder=z, **kw)


def rect(ax, x, y, w, h, color, z=3):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor="none", zorder=z))


def width(ax, s, size):
    """文字の幅(画素)。"""
    t = ax.text(0, 0, s, fontsize=size)
    w = t.get_window_extent(ax.figure.canvas.get_renderer()).width * W / ax.figure.bbox.width
    t.remove()
    return w


def number(ax, x, y, n, r=13):
    ax.add_patch(Circle((x, y), r, facecolor=INK, edgecolor="white", lw=1.2, zorder=30))
    text(ax, x, y + 0.5, str(n), 8.6, color="white", ha="center", weight="bold", zorder=31)


def parts():
    """(b)・(c) の 3 つの区間の左右の端 [(左, 右)]。"""
    out, x = [], LEFT
    for _, _, w, _, _ in SEG:
        w *= RIGHT - LEFT - 2 * GAP
        out.append((x, x + w))
        x += w + GAP
    return out


def at(edge, t):
    """時刻 t (分) の横の位置(画素)。"""
    for (x0, x1), (a, b, *_) in zip(edge, SEG):
        if t <= b:
            return x0 + (t - a) / (b - a) * (x1 - x0)
    return edge[-1][1]


# ---------------------------------------------------------------- 結果から求める量
def activity(c):
    """分布出力の間ごとの変化 [(始め 分, 終わり 分, 水深の変わった体積 m³/分, 地盤高の同 m³/分, 壊れた家屋 棟/分, 斜面の土の水の変化 m/分)]。"""
    hm, area, out, prev = M.house_mask(c.x, c.y, c.dx), c.dx ** 2, [], None
    for src, k, t in c.chain():
        cur = [src.frame(v, k) for v in ("H", "Z", "Bs", "Hg")] + [t / 60.0]
        if prev is not None and cur[4] - prev[4] > 0.01:
            dt = cur[4] - prev[4]
            out.append((prev[4], cur[4], np.abs(cur[0] - prev[0]).sum() * area / dt, np.abs(cur[1] - prev[1]).sum() * area / dt,
                        0.5 * (cur[2] - prev[2])[hm].sum() / dt, (cur[3] - prev[3])[c.slab].mean() / dt))   # 家屋は 1 棟 2 セル
        prev = cur
    return np.array(out)


def spans(a, col, lim):
    """a[:, col] > lim の時間帯 [(始め, 終わり)](続いている間はつなぐ)。"""
    out = []
    for r in a[a[:, col] > lim]:
        if out and abs(out[-1][1] - r[0]) < 1.0e-6:
            out[-1][1] = r[1]
        else:
            out.append([r[0], r[1]])
    return out


# ---------------------------------------------------------------- 図の 3 つの部分
def maps(fig, ax, c, x0, y0, mw, mh, dx, dy):
    """(a) 4 つの時刻の地図と、色の見本。"""
    hm = M.house_mask(c.x, c.y, c.dx)
    ext = [0.0, c.nx * c.dx, c.yc.min() - c.dx / 2, c.yc.max() + c.dx / 2]
    for i, (tm, cap) in enumerate(PICK):
        src, k, t = c.at(tm)
        if abs(t / 60.0 - tm) > 0.1:
            sys.exit(f"plot_chain: no output at {tm} min (nearest {t / 60:.1f} min)")
        z, h, hs, bs = (src.frame(v, k) for v in ("Z", "H", "Hs", "Bs"))
        px, py = x0 + (i % 2) * dx, y0 + (i // 2) * dy
        m = fig.add_axes([px / W, 1 - (py + mh) / H, mw / W, mh / H])
        kw = dict(extent=ext, interpolation="nearest", vmin=0)
        m.imshow(R.hillshade(z, c.dx), cmap="gray", vmin=-0.9, vmax=1.02, extent=ext)
        m.imshow(np.ma.masked_less(z - c.z0, 0.3), cmap=DEPOSIT, **{**kw, "vmax": TOP["deposit"]})
        m.imshow(np.ma.masked_less(h, 0.1), cmap=WATER, **{**kw, "vmax": TOP["water"]})
        m.imshow(np.ma.masked_less(hs / R.CSTAR, 0.2), cmap=MOVING, **{**kw, "vmax": TOP["moving"]})
        for sel, color in ((hm & (bs < 0.5), INK), (hm & (bs >= 0.5), MAGENTA)):
            m.imshow(np.ma.masked_where(~sel, np.ones_like(z)), cmap=ListedColormap([color]), extent=ext, interpolation="nearest")
        m.set(xlim=ext[:2], ylim=ext[2:], xticks=[], yticks=[])
        for s in m.spines.values():
            s.set_color(RULE)
        number(ax, px + 13, py - 20, i + 1)
        text(ax, px + 36, py - 20, T(f"{tm} 分: ", f"{tm} min: ") + cap, 9.6)
        kw = dict(fontsize=8.6, color=INK, va="center", path_effects=HALO)
        arrow = dict(arrowstyle="-", color=INK, lw=0.9, shrinkA=2, shrinkB=0)
        if i == 0:
            m.annotate(T("崩れた斜面", "failed slope"), (1000, 440), (1230, 520), arrowprops=arrow, **kw)
            m.annotate(T("土石流", "debris flow"), (945, 120), (1230, 200), arrowprops=arrow, **kw)
            m.text(2500, 205, T("集落", "village"), ha="center", **kw)
            m.annotate("", (330, -75), (60, -75), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.5, shrinkA=0, shrinkB=0))
            m.text(370, -75, T("川の流れ", "river flow"), **kw)
            m.plot([2050, 2550], [-75, -75], color=INK, lw=2.2)
            m.text(2590, -75, "500 m", **kw)
        elif i == 1:
            m.annotate(T("天然ダム", "landslide dam"), (1000, 5), (1230, -75), arrowprops=arrow, **kw)
        elif i == 2:
            m.text(330, -75, T("たまった水", "lake"), **kw)
        print(f"map {i + 1}: {t / 60:.0f} min, max depth {h.max():.2f} m, moving sediment {hs.max():.2f} m, "
              f"destroyed houses {(bs[hm] >= 0.5).sum() / 2:.1f}")
    x, y = x0, y0 + mh + dy + 36
    for name, cmap, top in ((T("水深", "water depth"), WATER, TOP["water"]), (T("積もった土砂", "deposited sediment"), DEPOSIT, TOP["deposit"]),
                            (T("流れている土砂", "moving sediment"), MOVING, TOP["moving"]), (T("家屋", "houses"), INK, None),
                            (T("壊れた家屋", "destroyed houses"), MAGENTA, None)):
        if top:
            ax.imshow(np.linspace(0, 1, 90)[None, :], cmap=cmap, extent=[x, x + 90, y + 9, y - 9], aspect="auto", zorder=5)
            text(ax, x, y + 22, "0", 8, color=MUTED)
            text(ax, x + 90, y + 22, f"{top} m", 8, color=MUTED, ha="right")
        else:
            rect(ax, x, y - 8, 16, 16, cmap)
        x += 102 if top else 26
        text(ax, x, y, name, 9.2)
        x += width(ax, name, 9.2) + 40
    ax.set(xlim=(0, W), ylim=(H, 0))


def series(fig, ax, c, edge, y0):
    """(b) 天端とすぐ上流の水位、ダムのすぐ下流と集落の流量。"""
    for (x0, x1), (*_, name) in zip(edge, SEG):
        ax.add_patch(FancyBboxPatch((x0 + 6, y0 + 48), x1 - x0 - 12, 20, boxstyle="round,pad=6,rounding_size=6", facecolor="#ecebe8",
                                    edgecolor="none", zorder=1))
        text(ax, (x0 + x1) / 2, y0 + 58, name, 9.2, ha="center")
    t, q2, q4, lake = c.full_hydro()
    crest = np.array([(tt / 60.0,) + src.dam(src.frame("Z", k))[1:] for src, k, tt in c.chain()])
    crest = crest[crest[:, 2] > 1.0]                                    # 元の河床より 1 m 高くなってから描く
    panels = ((y0 + 90, y0 + 222, (51, 68), [55, 60, 65]), (y0 + 240, y0 + 346, (0, 560), [0, 200, 400]))
    axs = []
    for top, bot, ylim, yt in panels:
        row = []
        for (x0, x1), (a, b, _, tk, _) in zip(edge, SEG):
            p = fig.add_axes([x0 / W, 1 - bot / H, (x1 - x0) / W, (bot - top) / H])
            p.set(xlim=(a, b), ylim=ylim, xticks=tk, yticks=yt)
            p.tick_params(length=0, labelsize=8.6, colors=MUTED, labelbottom=False, labelleft=not row)
            for s in ("top", "right", "left"):
                p.spines[s].set_visible(False)
            p.spines["bottom"].set_color(RULE)
            p.grid(True, axis="y", color=FAINT, lw=0.8)
            p.set_axisbelow(True)
            row.append(p)
        axs.append(row)
    for p in axs[0]:
        p.plot(crest[:, 0], crest[:, 1], color=ORANGE, lw=2.0)
        p.plot(t, lake, color=BLUE, lw=2.0)
    for p in axs[1]:
        p.plot(t, q2, color=MUTED, lw=1.5, ls=(0, (4, 2)))
        p.plot(t, q4, color=BLUE, lw=2.0)
    text(ax, 48, y0 + 156, T("高さ\n(標高 m)", "elevation\n(m)"), 9.2)
    text(ax, 48, y0 + 295, T("流量\n(m³/s)", "discharge\n(m³/s)"), 9.2)
    kw = dict(fontsize=8.8, color=INK, va="center", path_effects=HALO)
    axs[0][1].text(26, 67.1, T("ダムの上端", "crest of the dam"), **kw)
    axs[0][1].text(74, 58.2, T("すぐ上流の水位", "level just upstream"), **kw)
    axs[1][1].text(46, 66, T("下流は、ほぼ 0", "almost 0 downstream"), **kw)
    axs[1][2].text(219.4, 340, T("ダムのすぐ下流", "below the dam"), ha="right", **kw)
    axs[1][2].text(228.6, 512, T("集落", "village"), **kw)
    return y0 + 90, y0 + 346


def bars(ax, over, c, edge, y0):
    """(c) それぞれの過程が働いた時間。"""
    a = activity(c)
    tf = R.fail_time(R.series(c.root()))                               # 崩積土が半分を切る時刻(ここまで、斜面の土に水がたまる)
    rows = ((T("降雨 (2)", "rainfall (2)"), BLUE, [(0.0, 60.0)], None),
            (T("地下水 (9)", "groundwater (9)"), BLUE, spans(a[a[:, 1] < tf + 1.0e-6], 5, 1.0e-4), None),
            (T("地表の流れ (7)", "surface flow (7)"), BLUE, spans(a, 2, LIMITS[1]), spans(a, 2, LIMITS[0])),
            (T("土砂・地形 (13)", "sediment (13)"), ORANGE, spans(a, 3, LIMITS[1]), spans(a, 3, LIMITS[0])),
            (T("家屋・瓦礫 (14)", "houses (14)"), MAGENTA, spans(a, 4, 0.5), None))
    top, dy = y0 + 50, 34
    for i, (name, color, dark, light) in enumerate(rows):
        y = top + i * dy
        text(ax, 48, y, name, 9.2)
        for (x0, x1), (ta, tb, *_) in zip(edge, SEG):
            line(ax, [(x0, y + dy / 2), (x1, y + dy / 2)], FAINT, 0.8, z=1)
            for sp, col, z in ((light or [], TINT.get(color), 3), (dark, color, 4)):
                for p, q in sp:
                    p, q = max(p, ta), min(q, tb)
                    if q > p:
                        u = x0 + (p - ta) / (tb - ta) * (x1 - x0)
                        rect(ax, u, y - 10, (q - p) / (tb - ta) * (x1 - x0), 20, col, z=z)
        print(f"process row {i + 1}:", " ".join(f"{p:.0f}-{q:.0f}" for p, q in dark), "min")
    text(over, at(edge, rows[1][2][-1][1]) + 10, top + dy, T("斜面の土の水が増える", "water in the slope rises"), 8.6, color=MUTED, path_effects=HALO)
    ya = top + len(rows) * dy - 12
    for (x0, x1), (ta, tb, _, tk, _) in zip(edge, SEG):
        line(ax, [(x0, ya), (x1, ya)], RULE, 1.0)
        for s in tk:
            x = x0 + (s - ta) / (tb - ta) * (x1 - x0)
            line(ax, [(x, ya), (x, ya + 6)], RULE, 1.0)
            text(ax, x, ya + 20, str(s), 8.6, color=MUTED, ha="center")
    text(ax, (LEFT + RIGHT) / 2, ya + 46, T("雨の降り始めからの時間(分)。3 つの区間で、目盛りの幅が違います。",
                                             "time since the start of the rain (min); the three parts have different scales"), 9.2, ha="center")
    x, y = LEFT, ya + 82
    for cols, s in (((TINT[BLUE], TINT[ORANGE]), T("水深・地盤高を、1 分間に 1,000 m³ より多く変えた時間", "changing depth or bed level by more than 1,000 m³ per minute")),
                    ((BLUE, ORANGE), T("1 分間に 10,000 m³ より多く変えた時間", "by more than 10,000 m³ per minute"))):
        rect(ax, x, y - 9, 18, 18, cols[0])
        rect(ax, x + 22, y - 9, 18, 18, cols[1])
        text(ax, x + 50, y, s, 8.8)
        x += 50 + width(ax, s, 8.8) + 36
    return top - 16, ya


def main():
    have = {f.name for f in font_manager.fontManager.ttflist}
    first = "Liberation Sans" if PDF else next((n for n in ("Noto Sans CJK JP", "IPAGothic") if n in have), "DejaVu Sans")
    matplotlib.rcParams.update({"font.family": [first, "DejaVu Sans"], "pdf.fonttype": 42})
    c = R.load()["breach"]
    if not (c.ok and c.src.ok):
        sys.exit("plot_chain: run the cases base and breach first (make run)")
    fig = plt.figure(figsize=(W / 150, H / 150), dpi=150, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, W), ylim=(H, 0))
    ax.set_axis_off()
    over = fig.add_axes([0, 0, 1, 1], zorder=10)                       # 図の上に重ねる番号と点線
    over.set(xlim=(0, W), ylim=(H, 0))
    over.set_axis_off()
    if not PDF:
        text(ax, 48, 48, T("雨が降ってから、下流の家屋が壊れるまでを、1 つの計算で追う",
                           "From rainfall to damaged houses downstream, followed in a single computation"), 14, weight="bold")
        text(ax, 48, 94, T("例題 debris_dam の結果(格子幅 10 m)。与えたのは、地形、土の性質、雨、川の流量、家屋の条件。崩れる時刻も決壊の時刻も、計算の結果。",
                           "Example debris_dam (10 m grid). Given: terrain, soil, rain, river discharge and houses. The times of failure and breach are results."),
             9.5, color=MUTED)
    text(ax, 48, 140, T("(a) 4 つの時刻の地図", "(a) Maps at four times"), 10.5, weight="bold")
    maps(fig, ax, c, 48, 206, 690, 184, 714, 244)
    edge = parts()
    text(ax, 48, 754, T("(b) 水位と流量", "(b) Levels and discharge"), 10.5, weight="bold")
    b0, b1 = series(fig, ax, c, edge, 742)
    text(ax, 48, 1128, T("(c) それぞれの過程が働いた時間", "(c) Periods in which each process was at work"), 10.5, weight="bold")
    c0, c1 = bars(ax, over, c, edge, 1116)
    for i, (tm, _) in enumerate(PICK):
        x = at(edge, tm)
        for y0, y1 in ((b0, b1), (c0, c1)):
            line(over, [(x, y0), (x, y1)], INK, 0.8, ls=(0, (1.5, 2.5)))
        number(over, x, b0 - 2, i + 1, 11)
    if PDF:
        fig.savefig(PDF, dpi=400, metadata={"CreationDate": None}, bbox_inches="tight", pad_inches=0.05)
        print("wrote", PDF)
    elif R.FIGSAVE is not None:
        R.FIGSAVE.save(fig, f"{R.FIGDIR}/chain.webp", dpi=150)
        print("wrote", f"{R.FIGDIR}/chain.webp")
    else:
        fig.savefig(f"{R.FIGDIR}/chain.png", dpi=150)
        print("wrote", f"{R.FIGDIR}/chain.png")


if __name__ == "__main__":
    main()
