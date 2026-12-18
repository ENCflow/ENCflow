#!/usr/bin/env python3
"""retention_basin の図と数表(事前に make run で計算しておく)。

同じ遊水域に、川の水を入れる入れ方(遊水地なし・自然の遊水・霞堤・越流堤の天端 3 通り)を変えて、5 つの洪水の
危険箇所(x = 6 km)のピーク流量と、遊水域の貯留を比べる。越流堤のケースは、実務の貯留計算(遊水地なしの計算の
越流堤の前の水位と、遊水域の水位—容量の関係と本間公式で遊水地への流入を求め、危険箇所の流量から引く)とも比べる。

  figs/setup.png     平面の配置と、入れ方ごとの川沿いの天端(河床からの高さ)
  figs/hydro.png     危険箇所の流量(洪水ごと。入れ方を重ねる)
  figs/storage.png   遊水域の貯留量(洪水ごと)
  figs/peaks.png     危険箇所のピーク流量(洪水 × 入れ方)
数表(README の表)は標準出力に Markdown で出す。引数 en で英語ラベル版を en/figs/ に描く(データと描画処理は共通)。
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_inputs import (NX, NY, DX, NR, I_B1, I_B2, I_OV1, I_OV2, I_K1, CRESTS, FLOODS, CONFIGS, FLOOR,  # noqa: E402
                         LEVEE, NATURAL, BANK_CW_SENS, T_END, FINE_DX, FINE_CASES, L_RIV, W_RIV, W_BASIN, X_B1,
                         X_B2, xc, zbed, h_normal)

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
Q_CRIT = 1200.0                          # 危険箇所の流下能力 (m3/s)
G = 9.8
L_OV = (I_OV2 - I_OV1 + 1) * DX          # 越流堤の長さ (m)
INK, INK2, GRID = "#191919", "#666666", "#e4e3df"
COLOR = {"none": INK2, "natural": "#257de0", "kasumi": "#f47230", "low": "#00b894", "mid": "#f2a600",
         "high": "#ee7fac"}               # dataviz の既定の分類色の順(遊水地なしは中立の灰色)
STYLE = {"none": (0, (4, 2)), "natural": "-", "kasumi": "-", "low": "-", "mid": "-", "high": "-"}
CFG_LABEL_JA_EN = {"none": ("遊水地なし", "no basin"), "natural": ("自然の遊水", "natural storage"),
                   "kasumi": ("霞堤", "open levee"),
                   "low": ("越流堤 低(%.1f m)" % CRESTS["low"], "overflow levee, low (%.1f m)" % CRESTS["low"]),
                   "mid": ("越流堤 中(%.1f m)" % CRESTS["mid"], "overflow levee, mid (%.1f m)" % CRESTS["mid"]),
                   "high": ("越流堤 高(%.1f m)" % CRESTS["high"], "overflow levee, high (%.1f m)" % CRESTS["high"])}
CFG_LABEL = {k: T(*v) for k, v in CFG_LABEL_JA_EN.items()}
FLOOD_LABEL_JA_EN = {"small": ("小さい洪水", "small flood"), "design": ("計画規模", "design flood"),
                     "long": ("長い洪水", "long flood"), "double": ("二山", "double peak"),
                     "exceed": ("計画超過", "exceeding flood")}
FLOOD_LABEL = {k: T(*v) for k, v in FLOOD_LABEL_JA_EN.items()}


def rdir(c):
    return os.path.join(RUNS, "result_%s" % c)


def have(c):
    return os.path.isfile(os.path.join(rdir(c), "H%04d.bil" % int(T_END * 2)))


def series(c, kind, n):
    """測線(kind = 'fluxes')かプローブ('probes')の n 番目: 時刻 h と配列"""
    a = np.loadtxt(os.path.join(rdir(c), kind, "%s%04d.csv" % (kind[:-2] if kind == "fluxes" else kind[:-1], n)),
                   delimiter=",", comments="#")
    return a


def flux(c, n):
    a = series(c, "fluxes", n)
    return a[:, 0], a[:, 2]


def stage(c, n):
    a = series(c, "probes", n)
    return a[:, 0], a[:, 2] + a[:, 3]


BASIN = np.zeros((NY, NX), dtype=bool)
BASIN[NR:, I_B1 - 1:I_B2] = True


def basin_mask(dx):
    """格子 dx の遊水域のセル(make_inputs.set_grid と同じ数え方)"""
    nx, nr = int(round(L_RIV / dx)), int(round(W_RIV / dx))
    ny = nr + int(round(W_BASIN / dx))
    m = np.zeros((ny, nx), dtype=bool)
    m[nr:, int(round(X_B1 / dx)):int(round(X_B2 / dx))] = True
    return m


def storage(c, dx=DX):
    """遊水域の貯留量 (m3) の時系列(30 分ごとの分布 H から)"""
    mask = BASIN if dx == DX else basin_mask(dx)
    ts, vs = [], []
    n = 0
    while True:
        p = os.path.join(rdir(c), "H%04d.bil" % n)
        if not os.path.isfile(p):
            break
        h = np.fromfile(p, dtype="<f4").reshape(mask.shape)
        ts.append(n * 0.5)
        vs.append(float(h[mask].sum()) * dx * dx)
        n += 1
    return np.array(ts), np.array(vs)


def crossing(t, q, qc):
    """q が qc を初めて超える時刻(線形補間)。超えなければ nan"""
    k = np.nonzero(q > qc)[0]
    if len(k) == 0:
        return float("nan")
    k = k[0]
    if k == 0:
        return t[0]
    return t[k - 1] + (qc - q[k - 1]) / (q[k] - q[k - 1]) * (t[k] - t[k - 1])


def metrics(c):
    t, q = flux(c, 3)
    k = int(np.argmax(q))
    dt_h = t[1] - t[0]
    tv, v = storage(c)
    m = {"qpk": q[k], "tpk": t[k], "t_over": crossing(t, q, Q_CRIT),
         "dur": float(np.sum(q > Q_CRIT)) * dt_h, "vol": float(np.sum(np.maximum(q - Q_CRIT, 0.0))) * dt_h * 3600.0,
         "vmax": v.max(), "tvmax": tv[int(np.argmax(v))], "v_at_pk": float(np.interp(t[k], tv, v)),
         "vend": v[-1]}
    wet = np.nonzero(v > 1e4)[0]
    m["t_wet"] = tv[wet[0]] if len(wet) else float("nan")
    m["wet_h"] = float(len(wet)) * 0.5
    return m


# ---------------------------------------------------------------- 実務の貯留計算
def basin_hv():
    """遊水域の水位—容量(水面が水平として、地盤高の分布から)"""
    z = np.loadtxt("data/z.txt")[BASIN]
    hs = np.linspace(z.min(), z.min() + 8.0, 801)
    vs = np.array([np.sum(np.maximum(hh - z, 0.0)) * DX * DX for hh in hs])
    return hs, vs


def weir(h1, h2, cw=0.35):
    """本間公式の単位幅流量(自由・潜り)"""
    if h1 <= 0.0:
        return 0.0
    h2 = max(h2, 0.0)
    if h2 < h1 * 2.0 / 3.0:
        return cw * h1 * math.sqrt(2.0 * G * h1)
    return cw * 0.91 / 0.35 * h2 * math.sqrt(2.0 * G * (h1 - h2))


def practical(fl, cfg):
    """遊水地なしの計算の越流堤の前の水位で、越流堤からの流入を遊水域の水位—容量で追い、危険箇所の流量から引く
    (流入のときの水位の下がり・遊水域の中の流れ・危険箇所までの時間のずれは入れない。実務の簡便な貯留計算の形)"""
    t, st = stage("%s_none" % fl, 1)
    t3, q3 = flux("%s_none" % fl, 3)
    hs, vs = basin_hv()
    crest = zbed(0.5 * (xc(I_OV1) + xc(I_OV2))) + CRESTS[cfg]
    tt = np.arange(0.0, t[-1], 1.0 / 60.0)
    stt, q3t = np.interp(tt, t, st), np.interp(tt, t3, q3)
    vb, qin, qout = 0.0, [], []
    for k in range(len(tt)):
        hb = float(np.interp(vb, vs, hs))
        q = weir(stt[k] - crest, hb - crest) * L_OV if stt[k] > hb else 0.0
        vb += q * 60.0
        qin.append(q)
        qout.append(q3t[k] - q)
    return max(qout), vb


# ---------------------------------------------------------------- 図
def fig_setup():
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9.0, 6.4), gridspec_kw={"height_ratios": [1.15, 1.0]})
    # (a) 平面
    x_end = NX * DX / 1000.0
    a1.add_patch(plt.Rectangle((0, 0.5), x_end, 0.1, color="#9cc8f6"))
    a1.add_patch(plt.Rectangle(((I_B1 - 1) * DX / 1000, 0.0), (I_B2 - I_B1 + 1) * DX / 1000, 0.5, color="#e9e7df"))
    a1.plot([(I_OV1 - 1) * DX / 1000, I_OV2 * DX / 1000], [0.5, 0.5], color=COLOR["mid"], lw=4, solid_capstyle="butt")
    a1.plot([(I_K1 - 1) * DX / 1000, I_B2 * DX / 1000], [0.5, 0.5], color=COLOR["kasumi"], lw=4, solid_capstyle="butt")
    a1.plot([(I_B2 - 1.5) * DX / 1000], [0.52], marker="v", color=INK, ms=7)
    a1.plot([6.0, 6.0], [0.48, 0.62], color="#c0392b", lw=2)
    a1.annotate("", xy=(0.6, 0.55), xytext=(0.05, 0.55), arrowprops=dict(arrowstyle="->", color=INK, lw=1.2))
    a1.text(0.05, 0.64, T("流入(区間流入)", "inflow"), fontsize=9, color=INK)
    a1.text(x_end - 0.1, 0.64, T("水位規定(等流水深)", "stage (normal depth)"), fontsize=9, color=INK, ha="right")
    a1.text(3.0, 0.22, T("遊水域 2.0 km × 0.5 km\n(地盤 = 河床 + 1.5 m)", "storage area 2.0 km × 0.5 km\n(ground = bed + 1.5 m)"),
            fontsize=9, ha="center", color=INK)
    a1.text(2.5, 0.40, T("越流堤", "overflow levee"), fontsize=9, ha="center", color=INK)
    a1.text(4.05, 0.40, T("霞堤の開口", "open-levee gap"), fontsize=9, ha="left", color=INK)
    a1.text(3.95, 0.68, T("排水門", "drain gate"), fontsize=9, ha="center", color=INK)
    a1.text(6.05, 0.43, T("危険箇所(流下能力 1,200 m³/s)", "weak section (capacity 1,200 m³/s)"), fontsize=9, color="#c0392b")
    a1.set_xlim(0, x_end)
    a1.set_ylim(-0.02, 0.75)
    a1.set_xlabel(T("x (km)", "x (km)"))
    a1.set_ylabel(T("y (km)", "y (km)"))
    a1.set_title(T("(a) 平面(川は幅 100 m、勾配 1/1000、西から東へ)", "(a) Plan (river 100 m wide, slope 1/1000, flowing east)"),
                 fontsize=10, loc="left")
    # (b) 天端
    xs = np.array([xc(i) for i in range(I_B1 - 4, I_B2 + 5)])
    for cfg in CONFIGS:
        cr = []
        for i in range(I_B1 - 4, I_B2 + 5):
            if i < I_B1 or i > I_B2:
                cr.append(LEVEE)
            elif cfg == "natural":
                cr.append(NATURAL)
            elif cfg == "kasumi" and i >= I_K1:
                cr.append(np.nan)
            elif cfg in CRESTS and I_OV1 <= i <= I_OV2:
                cr.append(zbed(0.5 * (xc(I_OV1) + xc(I_OV2))) + CRESTS[cfg] - zbed(xc(i)))
            else:
                cr.append(LEVEE)
        a2.step(xs / 1000, cr, where="mid", color=COLOR[cfg], ls=STYLE[cfg], lw=1.6, label=CFG_LABEL[cfg])
    a2.axvspan((I_K1 - 1) * DX / 1000, I_B2 * DX / 1000, color=COLOR["kasumi"], alpha=0.15, lw=0)
    a2.text((I_K1 - 1) * DX / 1000 - 0.01, 5.6, T("霞堤の開口(壁なし)", "gap of the open levee (no wall)"), fontsize=8,
            color=INK2, ha="right")
    a2.axhline(FLOOR, color=INK2, lw=1.0, ls=":")
    a2.text(xs[0] / 1000 + 0.02, FLOOR + 0.1, T("遊水域の地盤", "ground of the storage area"), fontsize=8, color=INK2)
    for qq, lab in ((1500.0, T("計画規模のピークの等流水深", "normal depth at the design peak")),
                    (Q_CRIT, T("流下能力の等流水深", "normal depth at the capacity"))):
        a2.axhline(h_normal(qq), color=INK2, lw=0.8, ls="--")
        a2.text(xs[-1] / 1000 - 0.02, h_normal(qq) + 0.08, lab, fontsize=8, color=INK2, ha="right")
    a2.set_xlim(xs[0] / 1000, xs[-1] / 1000)
    a2.set_ylim(0, 7.6)
    a2.set_xlabel(T("x (km)", "x (km)"))
    a2.set_ylabel(T("天端 − 河床 (m)", "crest − bed (m)"))
    a2.set_title(T("(b) 川と遊水域の境の天端(入れ方ごと)", "(b) Crest between the river and the storage area"),
                 fontsize=10, loc="left")
    a2.legend(fontsize=8, ncol=3, loc="lower center", frameon=False)
    a2.grid(color=GRID, lw=0.6)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "setup.png"), dpi=150)
    plt.close(fig)


def fig_lines(kind):
    fig, axs = plt.subplots(len(FLOODS), 1, figsize=(8.6, 2.1 * len(FLOODS)), sharex=True)
    for ax, fl in zip(axs, FLOODS):
        for cfg in CONFIGS:
            c = "%s_%s" % (fl, cfg)
            if not have(c):
                continue
            if kind == "hydro":
                t, q = flux(c, 3)
                ax.plot(t, q, color=COLOR[cfg], ls=STYLE[cfg], lw=1.4, label=CFG_LABEL[cfg])
            else:
                t, v = storage(c)
                ax.plot(t, v / 1e6, color=COLOR[cfg], ls=STYLE[cfg], lw=1.4, label=CFG_LABEL[cfg])
        if kind == "hydro":
            ax.axhline(Q_CRIT, color="#c0392b", lw=0.9, ls=":")
            ax.set_ylabel(T("流量 (m³/s)", "Q (m³/s)"))
        else:
            ax.set_ylabel(T("貯留 (百万 m³)", "storage (10⁶ m³)"))
        ax.set_title(FLOOD_LABEL[fl], fontsize=10, loc="left")
        ax.grid(color=GRID, lw=0.6)
    axs[0].legend(fontsize=8, ncol=3, loc="upper right", frameon=False)
    axs[-1].set_xlabel(T("時刻 (h)", "time (h)"))
    axs[-1].set_xlim(0, T_END)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "%s.png" % kind), dpi=150)
    plt.close(fig)


def fig_peaks(M):
    """危険箇所のピーク流量の、遊水地なしからの低減(洪水ごとに入れ方を並べる)"""
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    fls = list(FLOODS)
    cfgs = [c for c in CONFIGS if c != "none"]
    w = 0.15
    for k, cfg in enumerate(cfgs):
        xs = [i + (k - (len(cfgs) - 1) / 2) * w for i in range(len(fls))]
        ys = []
        for fl in fls:
            a, b = M.get("%s_none" % fl), M.get("%s_%s" % (fl, cfg))
            ys.append(a["qpk"] - b["qpk"] if a and b else np.nan)
        ax.bar(xs, ys, width=w * 0.86, color=COLOR[cfg], label=CFG_LABEL[cfg], edgecolor="white", linewidth=0.6)
    ax.axhline(0.0, color=INK2, lw=0.8)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.25)
    ax.set_xticks(range(len(fls)))
    ax.set_xticklabels([FLOOD_LABEL[f] for f in fls])
    ax.set_ylabel(T("ピークの低減 (m³/s)", "peak reduction (m³/s)"))
    ax.set_title(T("危険箇所のピーク流量の、遊水地なしからの低減", "Reduction of the peak at the weak section from the run without the basin"),
                 fontsize=10, loc="left")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.legend(fontsize=8, ncol=3, loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "peaks.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- 数表
def fmt(v, f="%.0f"):
    return "—" if (v is None or (isinstance(v, float) and math.isnan(v))) else f % v


def tables(M):
    cols = [c for c in CONFIGS]
    print("\nTable 1 Peak discharge at the weak section, m³/s (difference from the run without the basin in parentheses)\n")
    print("| Flood | " + " | ".join(CFG_LABEL_JA_EN[c][1] for c in cols) + " |")
    print("|---|" + "---:|" * len(cols))
    for fl in FLOODS:
        base = M.get("%s_none" % fl, {}).get("qpk", np.nan)
        cells = []
        for c in cols:
            m = M.get("%s_%s" % (fl, c))
            if m is None:
                cells.append("—")
            elif c == "none":
                cells.append(fmt(m["qpk"]))
            else:
                d = m["qpk"] - base
                cells.append("%s(%s%.0f)" % (fmt(m["qpk"]), "−" if d < 0 else "+", abs(d)))
        print("| %s | %s |" % (FLOOD_LABEL_JA_EN[fl][1], " | ".join(cells)))

    print("\nTable 2 Time at which the discharge at the weak section exceeds the capacity of 1,200 m³/s, h "
          "(total time above it, h, in parentheses)\n")
    print("| Flood | " + " | ".join(CFG_LABEL_JA_EN[c][1] for c in cols) + " |")
    print("|---|" + "---:|" * len(cols))
    for fl in FLOODS:
        cells = []
        for c in cols:
            m = M.get("%s_%s" % (fl, c))
            if m is None:
                cells.append("—")
            elif math.isnan(m["t_over"]):
                cells.append("never")
            else:
                cells.append("%.1f(%.1f)" % (m["t_over"], m["dur"]))
        print("| %s | %s |" % (FLOOD_LABEL_JA_EN[fl][1], " | ".join(cells)))

    print("\nTable 3 Maximum storage in the storage area, million m³ (storage at the time of the peak at the weak section "
          "in parentheses), and the time with water in the storage area, h\n")
    print("| Flood | " + " | ".join(CFG_LABEL_JA_EN[c][1] for c in cols[1:]) + " |")
    print("|---|" + "---:|" * (len(cols) - 1))
    for fl in FLOODS:
        cells = []
        for c in cols[1:]:
            m = M.get("%s_%s" % (fl, c))
            cells.append("—" if m is None else "%.2f(%.2f), %.0f h" % (m["vmax"] / 1e6, m["v_at_pk"] / 1e6, m["wet_h"]))
        print("| %s | %s |" % (FLOOD_LABEL_JA_EN[fl][1], " | ".join(cells)))

    print("\nTable 4 Simple storage calculation and 2D runs for the overflow levees: peak discharge at the weak section, "
          "m³/s / maximum storage in the storage area, million m³\n")
    short = {"low": "Low", "mid": "Mid", "high": "High"}
    print("| Flood | " + " | ".join("%s, storage calc. | %s, 2D" % (short[c], short[c]) for c in CRESTS) + " |")
    print("|---|" + "---:|" * (2 * len(CRESTS)))
    for fl in FLOODS:
        if not have("%s_none" % fl):
            continue
        cells = []
        for c in CRESTS:
            qp, vb = practical(fl, c)
            m = M.get("%s_%s" % (fl, c))
            cells.append("%.0f / %.2f" % (qp, vb / 1e6))
            cells.append("—" if m is None else "%.0f / %.2f" % (m["qpk"], m["vmax"] / 1e6))
        print("| %s | %s |" % (FLOOD_LABEL_JA_EN[fl][1], " | ".join(cells)))

    print("\nTable 5 Sensitivity to the overflow coefficient (overflow levee mid)\n")
    print("| Flood | Coefficient 0.35 (Honma) | Coefficient %.2f |" % BANK_CW_SENS)
    print("|---|---:|---:|")
    for fl in ("design", "exceed"):
        a, b = M.get("%s_mid" % fl), M.get("%s_mid_cw" % fl)
        if a and b:
            print("| %s | %.0f / %.2f | %.0f / %.2f |" % (FLOOD_LABEL_JA_EN[fl][1], a["qpk"], a["vmax"] / 1e6, b["qpk"], b["vmax"] / 1e6))

    print("\nTable 6 Grid check (design flood; make fine): peak discharge at the weak section, m³/s (maximum river level in "
          "front of the overflow levee, m; maximum storage in the storage area, million m³)\n")
    print("| Grid | No basin | Overflow levee, mid | Peak reduction |")
    print("|---|---:|---:|---:|")
    for dx, pre in ((DX, ""), (FINE_DX, "fine_")):
        a, b = pre + FINE_CASES[0], pre + FINE_CASES[1]
        if not (os.path.isfile(os.path.join(rdir(a), "H0120.bil")) and os.path.isfile(os.path.join(rdir(b), "H0120.bil"))):
            continue
        qa, qb = flux(a, 3)[1].max(), flux(b, 3)[1].max()
        vb = storage(b, dx)[1].max()
        sa, sb = stage(a, 1)[1].max(), stage(b, 1)[1].max()
        print("| Δx = %.0f m%s | %.0f(%.2f) | %.0f(%.2f, %.2f) | %.0f |" % (dx, " (main)" if pre == "" else "", qa, sa, qb, sb,
                                                                       vb / 1e6, qa - qb))

    # 越流堤の前の流れのフルード数(遊水地なしの計算のピーク。横越流の係数の目安)
    print("\nFroude number of the river in front of the overflow levee (probe 1) (peak without the basin):")
    for fl in FLOODS:
        c = "%s_none" % fl
        if have(c):
            a = series(c, "probes", 1)
            k = int(np.argmax(a[:, 3]))
            h, u = a[k, 3], a[k, 6]
            print("  %s: h = %.2f m, |V| = %.2f m/s, F = %.2f" % (fl, h, u, u / math.sqrt(G * h)))


def main():
    M = {}
    names = ["%s_%s" % (f, c) for f in FLOODS for c in CONFIGS] + ["design_mid_cw", "exceed_mid_cw"]
    for c in names:
        if have(c):
            M[c] = metrics(c)
    fig_setup()
    fig_lines("hydro")
    fig_lines("storage")
    fig_peaks(M)
    tables(M)


if __name__ == "__main__":
    main()
