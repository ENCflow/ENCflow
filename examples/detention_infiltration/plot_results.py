#!/usr/bin/env python3
"""detention_infiltration の図と数表(事前に make run で計算しておく)。

小さな流域の出口に近い 4 か所の開発と、その対策(開発地ごとの調整池・同じ量の浸透施設・出口の調節池)で、
開発地と流域の出口の流量がどう変わるかを、雨の大きさと地下水位の深さを変えて比べる。

  figs/setup.png     土地利用(開発前・開発後)と開発地・調整池の捕捉の列、雨の形
  figs/outlet.png    流域の出口の流量(地下水が深い地盤、3 つの雨)
  figs/sites.png     開発地(北西)からの流出と調整池の放流・貯留(計画の雨)
  figs/ground.png    地下水が浅い地盤と深い地盤の、浸透施設の効き方(長い雨と、強い雨が終わりの長い雨)
数表(README の表)は標準出力に Markdown で出す。引数 en で英語ラベル版を en/figs/ に描く(データと描画処理は共通)。
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_inputs import (NX, NY, DX, JC, SITES, ROW_N, ROW_S, I_REG, SOILS, T_END, rain, landuse)  # noqa: E402

EN = "en" in sys.argv[1:]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
matplotlib.rcParams["axes.spines.top"] = False
matplotlib.rcParams["axes.spines.right"] = False
os.makedirs(FIGDIR, exist_ok=True)

RUNS = "runs"
INK, INK2, GRID = "#191919", "#666666", "#e4e3df"
MEAS = ("pre", "dev", "pond", "infil", "regional")
COLOR = {"pre": INK2, "dev": "#257de0", "pond": "#f47230", "infil": "#00b894", "regional": "#f2a600"}
STYLE = {"pre": (0, (4, 2)), "dev": "-", "pond": "-", "infil": "-", "regional": "-"}
LABEL = {"pre": ("開発前(山林)", "before development (forest)"), "dev": ("開発後(対策なし)", "developed (no measure)"),
         "pond": ("開発地ごとの調整池", "on-site detention ponds"), "infil": ("浸透施設(同じ量)", "infiltration (same volume)"),
         "regional": ("出口の調節池", "regional pond at the outlet")}
STORM_LABEL = {"small": ("小さい雨(ピーク 30 mm/h)", "small storm (peak 30 mm/h)"),
               "design": ("計画の雨(ピーク 60 mm/h)", "design storm (peak 60 mm/h)"),
               "extreme": ("大きい雨(ピーク 120 mm/h)", "extreme storm (peak 120 mm/h)"),
               "long": ("長い雨(24 時間、252 mm)", "long storm (24 h, 252 mm)"),
               "late": ("強い雨が終わりの長い雨", "long storm, burst at the end")}
SOIL_LABEL = {"d": ("地下水が深い地盤", "deep water table"), "s": ("地下水が浅い地盤", "shallow water table")}


def rdir(c):
    return os.path.join(RUNS, "result_%s" % c)


def have(c):
    storm = c.split("_")[1]
    return os.path.isfile(os.path.join(rdir(c), "H%04d.bil" % int(T_END[storm] * 2)))


def flux(c, n):
    a = np.loadtxt(os.path.join(rdir(c), "fluxes", "flux%04d.csv" % n), delimiter=",", comments="#")
    return a[:, 0], a[:, 2]


def dam(c, n):
    """列: 0 t(h)、1 t(min)、2 H、3 V、4 Qin、5 Qout(運転の放流)、6 Qspill(天端を越えた分)"""
    a = np.loadtxt(os.path.join(rdir(c), "dams", "dam%04d.csv" % n), delimiter=",", comments="#")
    return a


def sizing():
    out = {}
    with open("data/sizing.txt") as f:
        for line in f:
            if line.startswith("#"):
                continue
            w = line.split()
            out[w[0]] = dict(area=float(w[1]), b=float(w[2]), qa=float(w[3]), qd=float(w[4]), vol=float(w[5]),
                             add=float(w[6]))
    return out


def site_release(c, k):
    """開発地 k(0〜3)から出る流量: 調整池のケースは調整池の放流(天端を越えた分を含む)、ほかは開発地の最も低い行の測線"""
    if c.endswith("_pond") or c.endswith("_pondfarm"):
        a = dam(c, k + 1)
        return a[:, 0], a[:, 5] + a[:, 6]
    return flux(c, 4 + k)


def vol(t, q):
    return float(np.sum(np.maximum(q, 0.0))) * (t[1] - t[0]) * 3600.0


# ---------------------------------------------------------------- 図
def fig_setup():
    fig = plt.figure(figsize=(10.0, 4.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.2])
    cmap = {"forest": "#9ec79a", "farm": "#efe3b0", "urban": "#bdbdbd", "river": "#257de0"}
    for k, dev in enumerate((False, True)):
        ax = fig.add_subplot(gs[0, k])
        img = np.zeros((NY, NX, 3))
        for j in range(1, NY + 1):
            for i in range(1, NX + 1):
                h = cmap[landuse(i, j, dev)].lstrip("#")
                img[j - 1, i - 1] = [int(h[m:m + 2], 16) / 255.0 for m in (0, 2, 4)]
        ax.imshow(img, extent=(0, NX * DX / 1000, 0, NY * DX / 1000), interpolation="nearest")
        if dev:
            for name, (i1, i2, side) in SITES.items():
                jcap = ROW_N[1] if side == "N" else ROW_S[0]
                y = (NY - jcap + 0.5) * DX / 1000
                ax.plot([(i1 - 1) * DX / 1000, i2 * DX / 1000], [y, y], color="#f47230", lw=2.0)
                yt = (NY - (ROW_N[0] + ROW_N[1]) / 2 + 0.5) * DX / 1000 if side == "N" else \
                     (NY - (ROW_S[0] + ROW_S[1]) / 2 + 0.5) * DX / 1000
                ax.text((i1 + i2) / 2 * DX / 1000, yt, name, ha="center", va="center", fontsize=9, color=INK)
            ax.plot([(I_REG - 0.5) * DX / 1000] * 2, [0, NY * DX / 1000], color="#f2a600", lw=2.0)
        ax.set_xlabel("x (km)")
        ax.set_ylabel("y (km)")
        ax.set_title(T("(a) 開発前", "(a) Before development") if not dev else
                     T("(b) 開発後(橙: 調整池の捕捉の列、黄: 出口の調節池)", "(b) Developed (orange: site ponds, yellow: regional pond)"),
                     fontsize=10, loc="left")
    ax = fig.add_subplot(gs[1, :])
    for storm, col, ls in zip(("small", "design", "extreme", "long", "late"),
                              ("#00b894", "#257de0", "#f47230", INK2, INK2), ("-", "-", "-", "-", (0, (4, 2)))):
        t = np.arange(0.0, T_END[storm] + 1e-9, 1.0 / 6.0)
        ax.plot(t, [rain(x, storm) for x in t], color=col, ls=ls, lw=1.5, label=T(*STORM_LABEL[storm]))
    ax.set_xlim(0, 36)
    ax.set_xlabel(T("時刻 (h)", "time (h)"))
    ax.set_ylabel(T("雨 (mm/h)", "rain (mm/h)"))
    ax.set_title(T("(c) 雨(流域に一様)", "(c) Rain (uniform over the catchment)"), fontsize=10, loc="left")
    ax.legend(fontsize=8, frameon=False)
    ax.grid(color=GRID, lw=0.6)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "setup.png"), dpi=150)
    plt.close(fig)


def fig_outlet():
    storms = ("small", "design", "extreme")
    fig, axs = plt.subplots(1, 3, figsize=(12.0, 3.8))
    for ax, storm in zip(axs, storms):
        for m in MEAS:
            c = "d_%s_%s" % (storm, m)
            if not have(c):
                continue
            t, q = flux(c, 1)
            ax.plot(t, q, color=COLOR[m], ls=STYLE[m], lw=1.4, label=T(*LABEL[m]))
        ax.set_xlim(0, 8)
        ax.set_title(T(*STORM_LABEL[storm]), fontsize=10, loc="left")
        ax.set_xlabel(T("時刻 (h)", "time (h)"))
        ax.grid(color=GRID, lw=0.6)
    axs[0].set_ylabel(T("流域の出口の流量 (m³/s)", "discharge at the outlet (m³/s)"))
    axs[0].legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "outlet.png"), dpi=150)
    plt.close(fig)


def fig_sites():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.0, 3.8))
    for m in ("pre", "dev", "pond", "infil"):
        c = "d_design_%s" % m
        if not have(c):
            continue
        t, q = site_release(c, 0)
        a1.plot(t, q, color=COLOR[m], ls=STYLE[m], lw=1.4, label=T(*LABEL[m]))
    a1.set_xlim(0, 12)
    a1.set_xlabel(T("時刻 (h)", "time (h)"))
    a1.set_ylabel(T("北西の開発地から川へ (m³/s)", "from the NW site to the stream (m³/s)"))
    a1.set_title(T("(a) 開発地の流出(計画の雨)", "(a) Outflow of a site (design storm)"), fontsize=10, loc="left")
    a1.legend(fontsize=8, frameon=False)
    a1.grid(color=GRID, lw=0.6)
    for storm, col in zip(("small", "design", "extreme"), ("#00b894", "#257de0", "#f47230")):
        c = "d_%s_pond" % storm
        if not have(c):
            continue
        a = dam(c, 1)
        a2.plot(a[:, 0], a[:, 2], color=col, lw=1.4, label=T(*STORM_LABEL[storm]))
    a2.axhline(2.0, color=INK2, lw=0.8, ls="--")
    a2.axhline(2.5, color=INK2, lw=0.8, ls=":")
    a2.text(11.9, 2.03, T("設計の水深", "design depth"), fontsize=8, color=INK2, ha="right")
    a2.text(11.9, 2.53, T("天端(越えた分は流れる)", "crest (excess passes)"), fontsize=8, color=INK2, ha="right")
    a2.set_xlim(0, 12)
    a2.set_ylim(0, 2.8)
    a2.set_xlabel(T("時刻 (h)", "time (h)"))
    a2.set_ylabel(T("調整池の水深 (m)", "pond depth (m)"))
    a2.set_title(T("(b) 北西の調整池の水深", "(b) Depth of the NW pond"), fontsize=10, loc="left")
    a2.legend(fontsize=8, frameon=False, loc="center right")
    a2.grid(color=GRID, lw=0.6)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "sites.png"), dpi=150)
    plt.close(fig)


def fig_ground():
    panels = (("d", "long"), ("s", "long"), ("s", "late"))
    fig, axs = plt.subplots(1, 3, figsize=(13.0, 3.8), sharey=True)
    for ax, (soil, storm) in zip(axs, panels):
        for m in ("pre", "dev", "infil"):
            c = "%s_%s_%s" % (soil, storm, m)
            if not have(c):
                continue
            t, q = flux(c, 1)
            ax.plot(t, q, color=COLOR[m], ls=STYLE[m], lw=1.4, label=T(*LABEL[m]))
        ax.set_xlim(0, 36)
        ax.set_xlabel(T("時刻 (h)", "time (h)"))
        ax.set_title(T(*STORM_LABEL[storm]) + T("・", ", ") + T(*SOIL_LABEL[soil]), fontsize=10, loc="left")
        ax.grid(color=GRID, lw=0.6)
    axs[0].set_ylabel(T("流域の出口の流量 (m³/s)", "discharge at the outlet (m³/s)"))
    axs[0].legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "ground.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- 数表
def sizing_file(fn):
    out = {}
    if not os.path.isfile(fn):
        return out
    with open(fn) as f:
        for line in f:
            if line.startswith("#"):
                continue
            w = line.split()
            out[w[0]] = dict(area=float(w[1]), b=float(w[2]), qa=float(w[3]), qd=float(w[4]), vol=float(w[5]))
    return out


def tables():
    sz = sizing()
    print("\nTable 1 Sizes of the detention ponds and the infiltration facilities (from the pre- and post-development runs of the design storm with the deep water table)\n")
    print("| Site | Pre-development peak m³/s | Post-development peak m³/s | Pond capacity m³ (m³/ha) | Orifice width m | Infiltration capacity added by the facilities mm/h |")
    print("|---|---:|---:|---:|---:|---:|")
    for name in list(SITES) + ["regional"]:
        s = sz[name]
        if name != "regional":
            area = 288 * DX * DX / 1e4
            per = "{:,.0f}({:.0f})".format(s["vol"], s["vol"] / area)
        else:
            per = "{:,.0f}".format(s["vol"])
        print("| %s | %.2f | %.2f | %s | %.2f | %s |" % (LABEL["regional"][1] if name == "regional" else name, s["qa"],
                                                      s["qd"], per, s["b"],
                                                      "%.1f" % s["add"] if name != "regional" else "—"))

    print("\nTable 2 Peak discharge from the sites to the stream m³/s (mean of the four sites; in parentheses, the ratio to the pre-development peak)\n")
    print("| Storm | " + " | ".join(LABEL[m][1] for m in ("pre", "dev", "pond", "infil")) + " |")
    print("|---|" + "---:|" * 4)
    for storm in ("small", "design", "extreme"):
        base = None
        cells = []
        for m in ("pre", "dev", "pond", "infil"):
            c = "d_%s_%s" % (storm, m)
            if not have(c):
                cells.append("—")
                continue
            pk = np.mean([site_release(c, k)[1].max() for k in range(4)])
            if m == "pre":
                base = pk
            if base:
                r = pk / base
                cells.append("%.2f(%s)" % (pk, "%.0f" % r if r >= 10.0 else "%.2f" % r))
            else:
                cells.append("%.2f" % pk)
        print("| %s | %s |" % (STORM_LABEL[storm][1], " | ".join(cells)))

    print("\nTable 3 Maximum depth of the ponds m and the volume that passed over the crest 10³ m³ (mean of the four sites for the on-site ponds)\n")
    print("| Storm | On-site detention ponds | Regional pond at the outlet |")
    print("|---|---:|---:|")
    for storm in ("small", "design", "extreme"):
        cells = []
        for c, ks in (("d_%s_pond" % storm, range(4)), ("d_%s_regional" % storm, range(1))):
            if not have(c):
                cells.append("—")
                continue
            hs = [dam(c, k + 1)[:, 2].max() for k in ks]
            sp = [float(np.sum(dam(c, k + 1)[:, 6])) * 300.0 / 1e3 for k in ks]
            cells.append("%.2f, %.1f" % (np.mean(hs), np.mean(sp)))
        print("| %s | %s |" % (STORM_LABEL[storm][1], " | ".join(cells)))

    print("\nTable 4 Peak discharge at the catchment outlet m³/s (in parentheses, time h) and runoff volume 10³ m³ (deep water table)\n")
    print("| Storm | " + " | ".join(LABEL[m][1] for m in MEAS) + " |")
    print("|---|" + "---:|" * len(MEAS))
    for storm in ("small", "design", "extreme"):
        cells = []
        for m in MEAS:
            c = "d_%s_%s" % (storm, m)
            if not have(c):
                cells.append("—")
                continue
            t, q = flux(c, 1)
            k = int(np.argmax(q))
            cells.append("%.1f(%.2f), %.0f" % (q[k], t[k], vol(t, q) / 1e3))
        print("| %s | %s |" % (STORM_LABEL[storm][1], " | ".join(cells)))


def table_farm():
    """補足: 開発前が畑(速く流れ出る)の場合"""
    sf = sizing_file("data/sizing_farm.txt")
    cases = ("d_design_prefarm", "d_design_dev", "d_design_pondfarm", "d_design_pre", "d_design_pond")
    if not all(have(c) for c in cases) or not sf:
        return
    print("\nTable 5 Supplement: fields before development (design storm, deep water table). Peak at the catchment outlet m³/s (time h) and peak of the sites m³/s (time h, mean of the four sites)\n")
    print("| Before development | Before development | Developed (no measure) | On-site detention ponds | Pond capacity (mean of the four sites) |")
    print("|---|---:|---:|---:|---:|")
    for lab, pre, pond, szd in (("forest (main)", "d_design_pre", "d_design_pond", sizing()),
                                ("fields (supplement)", "d_design_prefarm", "d_design_pondfarm", sf)):
        cells = []
        for c in (pre, "d_design_dev", pond):
            t, q = flux(c, 1)
            k = int(np.argmax(q))
            sp = [site_release(c, m) for m in range(4)]
            spk = np.mean([x[1].max() for x in sp])
            stk = np.mean([x[0][int(np.argmax(x[1]))] for x in sp])
            cells.append("%.1f(%.2f)/ %.2f(%.2f)" % (q[k], t[k], spk, stk))
        v_avg = np.mean([szd[n]["vol"] for n in SITES])
        print("| %s | %s | {:,.0f} m³ |".format(v_avg) % (lab, " | ".join(cells)))


def signed(v, f):
    """符号付きの数(負は U+2212 のマイナス)"""
    return ("−" if v < 0 else "+") + f % abs(v)


def table_ground():
    """地下水の深さと浸透施設"""
    print("\nTable 6 Depth of the water table and infiltration facilities: peak discharge at the catchment outlet m³/s (in parentheses, time h) and runoff volume 10³ m³\n")
    print("| Ground, storm | " + " | ".join(LABEL[m][1] for m in ("pre", "dev", "infil")) + " | Infiltration − developed (peak, volume) |")
    print("|---|---:|---:|---:|---:|")
    for soil in ("d", "s"):
        for storm in ("design", "long", "late"):
            r = {}
            for m in ("pre", "dev", "infil"):
                c = "%s_%s_%s" % (soil, storm, m)
                if have(c):
                    t, q = flux(c, 1)
                    k = int(np.argmax(q))
                    r[m] = (q[k], t[k], vol(t, q))
            if not r:
                continue
            cells = ["%.1f(%.2f), %.0f" % (r[m][0], r[m][1], r[m][2] / 1e3) if m in r else "—"
                     for m in ("pre", "dev", "infil")]
            eff = "—"
            if "dev" in r and "infil" in r:
                eff = "%s, %s" % (signed(r["infil"][0] - r["dev"][0], "%.1f"),
                                  signed((r["infil"][2] - r["dev"][2]) / 1e3, "%.0f"))
            print("| %s, %s | %s | %s |" % (SOIL_LABEL[soil][1], STORM_LABEL[storm][1], " | ".join(cells), eff))


def main():
    fig_setup()
    fig_outlet()
    fig_sites()
    fig_ground()
    tables()
    table_farm()
    table_ground()


if __name__ == "__main__":
    main()
