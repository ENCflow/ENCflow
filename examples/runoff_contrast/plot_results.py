#!/usr/bin/env python3
"""runoff_contrast の図と数表(事前に make run で計算しておく)

    python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
    python3 plot_results.py en     英語の図(en/figs/)

  setup.webp          流域の地形と河道、舗装した所、雨(入力だけ。計算の結果を使わない)
  lands.svg           5 つの土地の断面の模式図(計算の結果を使わない)
  hydrographs.svg     2 つの雨に対する、出口の流出
  surface_water.webp  短く強い雨が止んだとき(計算の 50 時間後)の、地表の水の深さ
  when_out.svg        雨の水が、いつ出口を通ったか

量の定義(README の表と同じ):
  流出      測線の流量(10 分ごと)を、流域の面積で割った値 (mm/h)
  時刻      その雨の開始から
  出た水    流出を台形則で積算した値。2 回目の雨には、1 回目の雨の残りも入る
  飽和域    土の中の水(Hg)が、土の容量との差 0.1 mm 以内のセルの割合(1 時間ごとの分布から。最大の値)
  残りの水  流域の中にある水(Log.txt の S_total。地表・土・岩の合計)
終わった計算(result_<ケース>/H0096.bil がある)だけを扱う。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import re
import sys

import numpy as np
from matplotlib.colors import LightSource, ListedColormap, LogNorm
from matplotlib.patches import Patch, Polygon, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "test", "Scripts"))
import make_init as M  # noqa: E402
import figlib as F  # noqa: E402

plt, T = F.plt, F.T
CASES = list(M.CHANGE)
NAME = {"forest": T("森林の急な山", "Steep forest"), "bare": T("しみ込みにくい山", "Sealed surface"),
        "town": T("半分を舗装", "Half paved"), "aquifer": T("水を通す岩", "Permeable rock"),
        "gentle": T("緩い丘", "Gentle hills")}
COLOR = {"forest": F.SERIES[5], "bare": F.SERIES[1], "town": F.SERIES[6], "aquifer": F.SERIES[0], "gentle": F.SERIES[3]}
CAP = 0.5 * 0.2                                # 土の容量 (m。param.txt の sd0 × sy0)
SAT_TOL = 1.0e-4                               # 満ちたとみなす、容量との差 (m)
STORMS = ((0.0, 12.0, 10.0), (48.0, 50.0, 30.0))       # 雨の (開始, 終了, 強さ mm/h)。param.txt の prval と同じ
END2 = int(STORMS[1][1])                       # 2 回目の雨が止んだときの、分布ファイルの番号(1 時間ごと)
SPAN = 48.0                                    # 雨 1 回分としてみる時間 (h)
PARTS = ((0.0, 6.0), (6.0, 24.0), (24.0, 48.0))        # 雨の水が出た時間の区切り (h)

os.chdir(HERE)
INFO = dict(re.findall(r"^(\w+) = (.+)$", open("data/catchment.txt", encoding="utf-8").read(), re.M))
NX, NY = int(INFO["nx"]), int(INFO["ny"])
MASK = np.loadtxt("data/mask.txt") > 0
RW = np.loadtxt("data/rw.txt") > 0
PAVED = np.loadtxt("data/paved.txt") > 0
Z = np.loadtxt("data/z.txt")
AREA = MASK.sum() * M.DX ** 2
KM = M.DX / 1000.0
EXTENT = [0.0, NX * KM, 0.0, NY * KM]          # 行 1 が北の端


def done(case):
    return os.path.exists("result_%s/H0096.bil" % case)


def hydro(case):
    """測線の流量を流域の面積で割った流出: 時刻 (h)、流出 (mm/h)。"""
    a = np.loadtxt("result_%s/fluxes/flux0001.csv" % case, delimiter=",", comments="#")
    t, q = a[:, 0], a[:, 2] / AREA * 3.6e6
    return (np.concatenate([[0.0], t]), np.concatenate([[0.0], q])) if t[0] > 0.0 else (t, q)


def field(case, var, k):
    return np.fromfile("result_%s/%s%04d.bil" % (case, var, k), dtype="<f4").reshape(NY, NX).astype(float)


def storage(case):
    """流域の中にある水 (mm): Log.txt の S_total。{時刻 (h): 値}"""
    out = {}
    for line in open("result_%s/Log.txt" % case):
        p = line.split()
        if line.startswith("time"):
            k = [v.strip() for v in line.split(",")].index("S_total(m)")
        elif len(p) > k and p[0].count(":") == 2:
            h, m, s = p[0].split(":")
            out[int(h) + int(m) / 60.0 + float(s) / 3600.0] = 1000.0 * float(p[k])
    return out


def rain_total():
    """計算の間に降った雨 (mm)。param.txt の時系列(分、mm/h)を、点の間を直線として積算する。"""
    p = re.findall(r"^\s*prval\(:,\s*\d+\)\s*=\s*([\d.]+)\s*,\s*([\d.]+)", open("param.txt", encoding="utf-8").read(), re.M)
    t, r = np.array(p, float).T
    return float(np.trapezoid(r, t / 60.0))


def volume(t, q, a, b):
    """時刻 a から b までに出た水 (mm)。"""
    tt = np.unique(np.concatenate([[a, b], t[(t > a) & (t < b)]]))
    return float(np.trapezoid(np.interp(tt, t, q), tt))


def tables():
    """README の数表(英語)。"""
    for t0, t1, r in STORMS:
        total = r * (t1 - t0)
        print("\nStorm of %.0f mm/h for %.0f h (%.0f mm), starting at %.0f h" % (r, t1 - t0, total, t0))
        print("  %-8s %9s %8s %9s %9s  %s  %8s %9s %9s" % (
            "case", "peak", "/rain", "t_peak h", "t_half h", " ".join("%7s" % ("%d-%dh" % p) for p in PARTS),
            "48h/rain", "full max%", "left mm"))
        for c in CASES:
            if not done(c):
                continue
            t, q = hydro(c)
            k = (t >= t0) & (t <= t0 + SPAN)
            tt, qq = t[k] - t0, q[k]
            ip = int(np.argmax(qq))
            rise = tt[np.where(qq >= 0.5 * qq[ip])[0][0]]
            parts = [volume(t, q, t0 + a, t0 + b) for a, b in PARTS]
            full = max(float((field(c, "Hg", h)[MASK] >= CAP - SAT_TOL).mean()) for h in range(int(t0), int(t0 + SPAN) + 1))
            s = storage(c)
            print("  %-8s %9.2f %8.2f %9.1f %9.1f  %s  %8.2f %9.1f %9.1f" % (
                c, qq[ip], qq[ip] / r, tt[ip], rise, " ".join("%7.1f" % v for v in parts), sum(parts) / total,
                100.0 * full, s[t0 + SPAN]))
    print("\nOutflow at selected times (mm/h)")
    hours = (12.0, 24.0, 47.5, 72.0, 95.5)
    print("  %-8s" % "case" + "".join("%9s" % ("%.1f h" % h) for h in hours))
    for c in CASES:
        if done(c):
            t, q = hydro(c)
            print("  %-8s" % c + "".join("%9.3f" % np.interp(h, t, q) for h in hours))
    print("\nWater balance over 96 h (mm): rain, outflow, left in the catchment, difference")
    rain = rain_total()
    for c in CASES:
        if done(c):
            t, q = hydro(c)
            out, left = volume(t, q, 0.0, 96.0), storage(c)[96.0]
            print("  %-8s %8.1f %8.1f %8.1f %8.2f" % (c, rain, out, left, rain - out - left))
    print("\nSurface water at the end of the second storm (share of cells deeper than 1 mm, %; mean depth outside channel cells, mm)")
    for c in CASES:
        if done(c):
            h = field(c, "H", END2)
            print("  %-8s %6.1f %8.2f" % (c, 100.0 * (h[MASK] > 0.001).mean(), 1000.0 * h[MASK & ~RW].mean()))


def map_axis(ax, title):
    ax.set_title(title)
    ax.set_xlabel(T("東西 (km)", "west–east (km)"))
    ax.set_aspect("equal")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)


def shade():
    img = LightSource(azdeg=315, altdeg=40).hillshade(np.where(MASK, Z, np.nan), vert_exag=1.0, dx=M.DX, dy=M.DX)
    return np.where(MASK, img, np.nan)


def fig_setup():
    fig, ax = F.figure(1, 3, width=12.4, height=3.9, gridspec_kw=dict(width_ratios=(1.12, 1.0, 0.95)))
    im = ax[0].imshow(np.where(MASK, Z, np.nan), extent=EXTENT, cmap="terrain", vmin=300.0, vmax=2300.0)
    ax[0].imshow(shade(), extent=EXTENT, cmap="gray", alpha=0.32, vmin=0.0, vmax=1.0)
    ax[0].imshow(np.where(RW & MASK, 1.0, np.nan), extent=EXTENT, cmap=ListedColormap([F.FLOW]))
    map_axis(ax[0], T("(a) 流域の高さ(青は河道)", "(a) Elevation of the catchment (blue: channels)"))
    ax[0].set_ylabel(T("南北 (km)", "south–north (km)"))
    cb = fig.colorbar(im, ax=ax[0], shrink=0.75, pad=0.02)
    cb.ax.set_ylim(750.0, 2130.0)
    cb.set_label(T("高さ (m)", "elevation (m)"))
    i, j = (int(v) for v in INFO["outlet_ij"].split())
    x, y = (i - 0.5) * KM, (NY - j + 0.5) * KM
    ax[0].plot(x, y, "v", color=F.TEXT, ms=6, clip_on=False)
    F.label(ax[0], x - 0.15, y + 0.45, T("出口", "outlet"), ha="right")
    ax[1].imshow(np.where(MASK, 0.0, np.nan), extent=EXTENT, cmap=ListedColormap(["#d9e8d0"]))
    ax[1].imshow(np.where(PAVED, 1.0, np.nan), extent=EXTENT, cmap=ListedColormap(["#8d86b8"]))
    ax[1].imshow(np.where(RW & MASK, 1.0, np.nan), extent=EXTENT, cmap=ListedColormap([F.FLOW]))
    map_axis(ax[1], T("(b) 「半分を舗装」で舗装した所(紫)", "(b) Cells paved in “Half paved” (purple)"))
    ax[1].set_yticklabels([])
    t = [0.0, 0.0]
    r = [0.0, 0.0]
    for a, b, v in STORMS:
        t += [a, a, b, b]
        r += [0.0, v, v, 0.0]
    ax[2].fill_between(t + [96.0], r + [0.0], color=F.WATER, lw=0)
    ax[2].plot(t + [96.0], r + [0.0], color=F.WATER_LINE, lw=1.4)
    F.label(ax[2], 1.0, 14.5, T("10 mm/h を 12 時間\n(120 mm)", "10 mm/h for 12 h\n(120 mm)"))
    F.label(ax[2], 53.0, 28.0, T("30 mm/h を 2 時間\n(60 mm)", "30 mm/h for 2 h\n(60 mm)"), va="top")
    ax[2].set(xlim=(0, 96), ylim=(0, 33), xticks=range(0, 97, 24), xlabel=T("時刻 (h)", "time (h)"),
              ylabel=T("雨の強さ (mm/h)", "rain (mm/h)"))
    ax[2].set_title(T("(c) 全ケースに同じ雨", "(c) The same rain for every case"))
    F.grid(ax[2], "y")
    fig.tight_layout(w_pad=1.6)
    F.save(fig, "setup.webp")


def fig_lands():
    """5 つの土地の断面(模式図。縦は誇張)。"""
    fig, axes = F.figure(1, 5, width=12.4, height=3.1)
    soil, rock, perm = "#c9b18f", "#8c8578", "#cfe0ee"
    for n, (c, ax) in enumerate(zip(CASES, axes)):
        rise = 0.20 if c == "gentle" else 0.62
        x = np.linspace(0.0, 1.0, 60)
        z = 0.30 + rise * x ** 1.15
        ax.add_patch(Polygon(np.r_[np.c_[x, z], [[1.0, 0.0], [0.0, 0.0]]], fc=perm if c == "aquifer" else rock, ec="none"))
        if c == "aquifer":
            ax.add_patch(Rectangle((0.0, 0.0), 1.0, 0.05, fc=rock, ec="none"))
        ax.add_patch(Polygon(np.r_[np.c_[x, z], np.c_[x, z - 0.07][::-1]], fc=soil, ec="none"))
        top = {"forest": "#4f8a4a", "bare": "#b3a89a", "town": "#4f8a4a", "aquifer": "#4f8a4a", "gentle": "#4f8a4a"}[c]
        ax.plot(x, z, color=top, lw=3.0, solid_capstyle="butt")
        if c == "town":
            k = x <= 0.5
            ax.plot(x[k], z[k], color="#6a5fb0", lw=5.0, solid_capstyle="butt")
        ax.add_patch(Rectangle((-0.12, 0.20), 0.12, 0.10, fc=F.WATER, ec="none"))
        ax.plot([-0.12, 0.0], [0.30, 0.30], color=F.WATER_LINE, lw=1.4)
        if c in ("forest", "town", "aquifer", "gentle"):       # しみ込む雨
            for xx in (0.62, 0.82):
                zz = 0.30 + rise * xx ** 1.15
                F.arrow(ax, (xx, zz + 0.16), (xx, zz - 0.045), lw=1.3)
        if c in ("bare", "town"):                             # 地表を流れる雨
            for xx in ((0.62, 0.3) if c == "bare" else (0.42, 0.2)):
                za, zb = 0.30 + rise * xx ** 1.15, 0.30 + rise * (xx - 0.17) ** 1.15
                F.arrow(ax, (xx, za + 0.045), (xx - 0.17, zb + 0.045), lw=1.8, color=F.SERIES[1])
        if c == "aquifer":
            F.arrow(ax, (0.62, 0.42), (0.10, 0.17), lw=1.6)
        elif c != "bare":
            xx = 0.48 if c != "town" else 0.92
            za, zb = 0.30 + rise * xx ** 1.15 - 0.035, 0.30 + rise * (xx - 0.24) ** 1.15 - 0.035
            F.arrow(ax, (xx, za), (xx - 0.24, zb), lw=1.4)
        ax.set(xlim=(-0.14, 1.02), ylim=(0.0, 1.12), xticks=[], yticks=[])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title("(%s) %s" % ("abcde"[n], NAME[c]), fontsize=9.5)
    note = {"forest": T("雨は全部しみ込める\n岩は水を通さない", "all rain can soak in\ntight rock below"),
            "bare": T("しみ込める強さ\n5 mm/h", "soaks in at up to\n5 mm/h"),
            "town": T("河道に近い半分は\nしみ込まない", "nothing soaks in on\nthe lower half"),
            "aquifer": T("岩の中も水が通る\n(厚さ 5 m)", "water also moves in\nthe rock (5 m thick)"),
            "gentle": T("高さを 1/10 に\nした", "heights cut to\none tenth")}
    for c, ax in zip(CASES, axes):
        ax.text(0.0, 1.06, note[c], fontsize=8.5, color=F.TEXT2, va="top")
    fig.tight_layout(w_pad=0.6)
    F.save(fig, "lands.svg")


def fig_hydrographs():
    fig, ax = F.figure(1, 2, width=11.4, height=4.2, gridspec_kw=dict(width_ratios=(1.25, 1.0)))
    for n, ((t0, t1, r), span, top) in enumerate(zip(STORMS, (36.0, 24.0), (12.0, 33.0))):
        ax[n].fill_between([0.0, t1 - t0], [r, r], color=F.BAND, lw=0)
        F.label(ax[n], 0.3 if n == 0 else (t1 - t0) + 0.3, r + (0.25 if n == 0 else 0.0),
                T("雨 %.0f mm/h" % r, "rain %.0f mm/h" % r), color=F.TEXT2, va="bottom" if n == 0 else "center")
        for c in CASES:
            if done(c):
                t, q = hydro(c)
                k = (t >= t0 - 1e-6) & (t <= t0 + span + 1e-6)
                ax[n].plot(t[k] - t0, q[k], color=COLOR[c], lw=1.9, label=NAME[c])
        ax[n].set(xlim=(0.0, span), ylim=(0.0, top), xticks=np.arange(0.0, span + 1.0, 6.0),
                  xlabel=T("雨の始まりからの時間 (h)", "hours since the rain began"))
        F.grid(ax[n])
    ax[0].set_ylabel(T("出口の流出 (mm/h)", "outflow (mm/h)"))
    ax[0].set_title(T("(a) 1 回目: 長く弱い雨(10 mm/h を 12 時間)", "(a) First storm: long, light rain (10 mm/h for 12 h)"))
    ax[1].set_title(T("(b) 2 回目: 短く強い雨(30 mm/h を 2 時間)", "(b) Second storm: short, heavy rain (30 mm/h for 2 h)"))
    ax[1].legend(loc="upper right", bbox_to_anchor=(1.0, 0.99))
    fig.tight_layout(w_pad=1.6)
    F.save(fig, "hydrographs.svg")


def fig_surface_water():
    ready = [c for c in CASES if done(c)]
    fig, axes = F.figure(1, len(ready), width=13.2, height=3.0)
    for n, (c, ax) in enumerate(zip(ready, np.atleast_1d(axes))):
        h = np.where(MASK, 1000.0 * field(c, "H", END2), np.nan)
        ax.imshow(np.where(MASK, 1.0, np.nan), extent=EXTENT, cmap=ListedColormap(["#efece4"]))
        im = ax.imshow(np.where(h >= 1.0, h, np.nan), extent=EXTENT, cmap="Blues", norm=LogNorm(0.4, 1000.0))
        ax.set_title("(%s) %s" % ("abcde"[n], NAME[c]), fontsize=9.5)
        ax.set(xticks=[], yticks=[])
        for s in ax.spines.values():
            s.set_visible(False)
    fig.tight_layout(w_pad=0.4)
    cb = fig.colorbar(im, ax=axes, shrink=0.8, pad=0.01, extend="max", ticks=(1, 10, 100, 1000))
    cb.ax.set_ylim(1.0, 1000.0)
    cb.ax.set_yticklabels(["1", "10", "100", "1000"])
    cb.set_label(T("地表の水の深さ (mm)", "depth of surface water (mm)"))
    F.save(fig, "surface_water.webp")


def fig_when_out():
    fig, ax = F.figure(1, 2, width=11.4, height=3.2, sharey=True)
    tone = ("#104281", "#2a78d6", "#9cc4f1")
    ready = [c for c in CASES if done(c)]
    for n, (t0, t1, r) in enumerate(STORMS):
        for y, c in enumerate(ready):
            t, q = hydro(c)
            left = 0.0
            for (a, b), col in zip(PARTS, tone):
                v = volume(t, q, t0 + a, t0 + b)
                ax[n].barh(y, v, left=left, color=col, height=0.62, lw=0)
                left += v
        total = r * (t1 - t0)
        ax[n].axvline(total, color=F.TEXT, lw=1.2, ls="--")
        ax[n].set(yticks=range(len(ready)), xlabel=T("出口を通った水 (mm)", "water that left through the outlet (mm)"))
        ax[n].set_yticklabels([NAME[c] for c in ready])
        ax[n].set_xlim(0.0, total * 1.24)
        F.note(ax[n], total * 1.01, -0.62, T("雨 %.0f mm" % total, "rain %.0f mm" % total), va="center")
        F.grid(ax[n], "x")
        ax[n].tick_params(axis="y", length=0)
    ax[0].invert_yaxis()
    ax[0].set_title(T("(a) 1 回目: 長く弱い雨", "(a) First storm: long, light rain"))
    ax[1].set_title(T("(b) 2 回目: 短く強い雨", "(b) Second storm: short, heavy rain"))
    lab = [T("%d〜%d 時間" % p, "%d–%d h" % p) for p in PARTS]
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=1.4)
    fig.legend(handles=[Patch(color=c, label=v) for c, v in zip(tone, lab)], loc="upper center", ncol=3,
               title=T("雨の始まりからの時間", "time since the rain began"), title_fontsize=8, bbox_to_anchor=(0.5, 1.02))
    F.save(fig, "when_out.svg")


if __name__ == "__main__":
    if not F.EN:
        tables()
    fig_setup()
    fig_lands()
    if any(done(c) for c in CASES):
        fig_hydrographs()
        fig_surface_water()
        fig_when_out()
