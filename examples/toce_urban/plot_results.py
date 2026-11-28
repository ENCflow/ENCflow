#!/usr/bin/env python3
"""toce_urban: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表
  python3 plot_results.py en     英語の図(en/figs/)と数表

  setup.png    実験の配置(2 つの地形と 2 つの配置、水深計、流入部の帯、下流端)と、12 の実験のポンプの流量
  low.png      元の地形・流入 Low の整列と千鳥(文献が計算している実験)の水深計 P2〜P10
  high.png     流入 High の 4 構成の P2〜P10
  inlet.png    給水槽の水位 P1(12 の実験)
  maps.png     水深の分布(元の地形・流入 Low の整列と千鳥、3 つの時刻)
  grid.png     格子間隔 10・5・2.5・1.25 cm(元の地形・流入 Low)
  orient.png   格子の向き 0°・22.5°・45°・元のデータの軸(同)
  neighbors.png  8 近傍(既定)と 4 近傍(p_diagratio = 0)の、向き 0° と 45°(同)
  tank.png     給水槽の貯留を入れた流入(槽の面積 1・2 m²)と、ポンプの流量のままの流入(同)
  diffusion.png  拡散項なし(既定)・ゼロ方程式モデル・定数の渦動粘性 0.01 m²/s(同。2.5 cm)
  porosity.png   建物を空隙率と寸法で表す粗い格子(10・17.5・35 cm)と、建物を穴で表す格子・建物を置かない格子(同)

指標の定義(数表と README):
  RMSE       0〜60 s の計測の時刻(0.2 s おき)での二乗平均平方根誤差 (cm)
  相対誤差   Σ|計測 − 計算| / Σ計測 × 100 (%)(Simons ら 2014 の式 21)
  最大水深   0〜60 s の最大(計測は雑音のとがりを含む生の値)。誤差 (%) = (計算 − 計測) / 計測 × 100
  到達       水深が初めて 1 cm 以上になる時刻 (s)。差 = 計算 − 計測
計測の負の水深(到達前の雑音)は 0 と読む(論文の付録)。計算の水深計の値は、位置を囲む 4 つのセル中心のプローブの
双 1 次補間(probes.csv の重み)。P1 は流入部の帯の水位の、流入断面の最も低い地盤高からの高さ。
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

import make_init as mi

HERE = os.path.dirname(os.path.abspath(__file__))
EN = len(sys.argv) > 1 and sys.argv[1] == "en"
FIGS = os.path.join(HERE, "en", "figs") if EN else os.path.join(HERE, "figs")
plt.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 8.5


def L(ja, en):
    return en if EN else ja


# 色: 計測 = 黒、ENCflow(基準の格子)= 青。格子間隔は青の濃淡(粗い = 淡い)、格子の向きは 4 色の固定の順
C_MEAS = "#191919"
C_MODEL = "#257de0"
C_DX = {"dx10": "#84b9f3", "dx5": "#519ced", "": "#257de0", "dx1p25": "#0e3d7e"}
C_ROT = {"": "#257de0", "r22p5": "#f47230", "r45": "#00b894", "rdtm": "#f2a600"}
LS_ROT = {"": "-", "r22p5": "--", "r45": "-.", "rdtm": ":"}
C_NB = {"": "#257de0", "r45": "#00b894", "4nb": "#6a4ce2", "r45_4nb": "#ee7fac"}       # 8 近傍と 4 近傍
LS_NB = {"": "-", "r45": "-.", "4nb": "-", "r45_4nb": "-."}
C_TA = {"": "#257de0", "ta1": "#f47230", "ta2": "#6a4ce2"}
LS_TA = {"": "-", "ta1": "--", "ta2": "-."}
C_DF = {"": "#257de0", "dfz": "#f47230", "dfc": "#6a4ce2"}                                   # 拡散項
LS_DF = {"": "-", "dfz": "--", "dfc": "-."}
# 建物の表し方: 穴 = 青、建物なし = 灰(破線)、空隙率 = 橙の濃淡(抗力が大きいほど濃い)
C_PV = {"": "#257de0", "dx10": "#84b9f3", "dx17p5": "#84b9f3", "dx35_bare": "#8f8f8f",
        "dx10_pv": "#f4a26e", "dx17p5_pv": "#f4a26e", "dx35_pv": "#f4a26e", "dx35_pv_dg2": "#f47230",
        "dx10_pv_dg4": "#b9471a", "dx17p5_pv_dg4": "#b9471a", "dx35_pv_dg4": "#b9471a", "dx35_pv_dg8": "#7a2c0c"}
LS_PV = {v: ("--" if v == "dx35_bare" else "-") for v in C_PV}
CONF_NAME = {"oa": L("元の地形・整列", "Original, aligned"), "os": L("元の地形・千鳥", "Original, staggered"),
             "ma": L("側壁・整列", "Modified, aligned"), "ms": L("側壁・千鳥", "Modified, staggered")}
HYD_NAME = {"l": "Low", "m": "Medium", "h": "High"}
GAUGES = range(2, 11)
CORE = range(3, 11)            # 文献の指標の対象(P3〜P10)

# ---------------------------------------------------------------- 文献の値
# Simons ら (2014) 表 1: 元の地形・整列・Low(HMS、約 5 cm の三角形 30192 個)の相対誤差 (%)
SIMONS = {2: 16.8, 3: 9.4, 4: 7.3, 5: 51.6, 6: 15.0, 7: 12.6, 8: 14.3, 9: 22.7, 10: 11.1}
# Costabile ら (2017) 表 1・2: P3〜P10 の RMSE の平均 (cm)、最大水深の誤差の絶対値の平均 (%)、誤差の平均 (%)。
# FDW = 浅水流方程式(Roe 型の有限体積法)、DFW = 拡散波。三角形 15223 個(市街地で辺 5 cm)
COSTABILE = {"oa_l": {"FDW": (1.11, 17.2, -0.5), "DFW": (1.20, 24.3, -19.2)},
             "os_l": {"FDW": (0.84, 13.6, -5.5), "DFW": (1.59, 32.8, -31.2)},
             "os_h": {"FDW": (1.5, 14.2, 1.8), "DFW": (2.9, 29.2, -31.2)}}
# Mustafa and Szydłowski (2021) 表 6: HEC-RAS 2D(建物を高い地盤で表す BB、1 cm 格子)の RMSE (cm)。P3〜P10
PEERJ = {"oa_l": (0.82, 1.15, 1.02, 0.48, 0.47, 0.75, 0.69, 0.36), "os_l": (0.80, 1.07, 0.92, 0.85, 0.39, 1.46, 0.26, 0.62)}
# Xia ら (2017) 図 19: 元の地形・千鳥・Low(SRM、2.5 cm の正方格子。建物は 0.15 m 高い地盤)の線を、PDF のベクタの座標から
# 読んだ値。図の計測の線は data_testa の OS_Low と 0.02〜0.05 cm で重なり、時刻だけ 0.28 s 遅れて描かれているので、計算の線も
# 0.28 s 早めて計測と比べた(RMSE は 0〜60 s)。到達の差は、同じ図の計測の線との差(どちらも 1 cm 以上になった最初の点。±0.1 s)。
# P2〜P10: (到達の差 s, 計算の最大 cm, RMSE cm)
XIA = {2: (-0.41, 7.27, 0.72), 3: (-1.64, 8.18, 1.38), 4: (-0.98, 8.99, 1.45), 5: (-1.34, 8.16, 1.27), 6: (-1.71, 5.94, 1.21),
       7: (-1.27, 4.31, 0.54), 8: (-1.24, 4.54, 1.70), 9: (-1.29, 5.03, 0.61), 10: (-0.50, 3.66, 0.62)}


# ---------------------------------------------------------------- データ
def sheet_of(case):
    topo, lay, hyd, dx, rot = mi.parse_case(case)
    return f"{topo.upper()}{lay.upper()}_{mi.HYDRO[hyd]}"


def meas(sheet):
    a = np.loadtxt(os.path.join(HERE, mi.DATA, sheet + ".csv"), delimiter=",", skiprows=4)
    return a[:, 0], a[:, 1], {g: np.maximum(a[:, 1 + g], 0.0) for g in range(1, 11)}


def grid_info(case):
    topo, lay, hyd, dx, rot = mi.parse_case(case)
    ddir = os.path.join(HERE, mi.tag_grid(topo, lay, dx, rot, mi.inlet_kind(case), mi.bldg_mode(case)))
    with open(os.path.join(ddir, "probes.csv")) as f:
        kv = dict(x.split("=") for x in f.readline()[1:].split())
    info = {k: float(v) for k, v in kv.items() if k not in ("topo", "layout")}
    info.update(topo=topo, lay=lay, ddir=ddir, nx=int(info["nx"]), ny=int(info["ny"]))
    return info


_cache = {}


def model(case):
    """水深計ごとの (時刻 s, 水深 cm)。P1 は流入部の帯の水位の、流入断面の最も低い地盤高からの高さ (cm)"""
    if case in _cache:
        return _cache[case]
    res = os.path.join(HERE, "result_" + case)
    if not os.path.exists(os.path.join(res, "H9999.bil")):
        _cache[case] = None
        return None
    info = grid_info(case)
    p = np.genfromtxt(os.path.join(info["ddir"], "probes.csv"), delimiter=",", skip_header=2, names=True)
    out = {}
    for g in range(1, 11):
        acc = None
        for n in np.nonzero(p["gauge"] == g)[0]:
            b = np.loadtxt(os.path.join(res, "probes", "probe%04d.csv" % int(p["no"][n])), delimiter=",", comments="#")
            h = b[:, 3] + (b[:, 2] - info["z_sill"] if g == 1 else 0.0)
            acc = p["w"][n] * h if acc is None else acc + p["w"][n] * h
            t = b[:, 1] * 60.0
        out[g] = (t, acc * 100.0)
    _cache[case] = out
    return out


def arrival(t, h, thr=1.0):
    i = np.nonzero(h >= thr)[0]
    return t[i[0]] if len(i) else np.nan


def metrics(case):
    m = model(case)
    if m is None:
        return None
    t, q, obs = meas(sheet_of(case))
    r = {}
    for g in range(1, 11):
        sim = np.interp(t, *m[g])
        o = obs[g]
        r[g] = dict(rmse=math.sqrt(np.mean((sim - o) ** 2)), rel=np.sum(np.abs(o - sim)) / np.sum(o) * 100.0,
                    pk_o=o.max(), pk_s=sim.max(), pk_e=(sim.max() - o.max()) / o.max() * 100.0,
                    arr_o=arrival(t, o), arr_s=arrival(t, sim))
        r[g]["darr"] = r[g]["arr_s"] - r[g]["arr_o"]
    r["mean_rmse"] = np.mean([r[g]["rmse"] for g in CORE])
    r["mean_abs_pk"] = np.mean([abs(r[g]["pk_e"]) for g in CORE])
    r["mean_pk"] = np.mean([r[g]["pk_e"] for g in CORE])
    r["mean_darr"] = np.mean([r[g]["darr"] for g in CORE])
    r["mean_rel"] = np.mean([r[g]["rel"] for g in CORE])
    return r


def fnum(v, fmt="%5.2f"):
    return fmt % v if v is not None and np.isfinite(v) else " " * (len(fmt % 0.0) - 1) + "-"


# ---------------------------------------------------------------- 図の部品
def gauge_panels(axs, cases_styles, sheet, gauges, ymax=None, title_row=None):
    t, q, obs = meas(sheet)
    for ax, g in zip(axs, gauges):
        ax.plot(t, obs[g], color=C_MEAS, lw=0.6, label=L("計測", "measured"))
        for case, color, ls, lab in cases_styles:
            m = model(case)
            if m is not None:
                ax.plot(*m[g], color=color, ls=ls, lw=1.1, label=lab)
        ax.set_xlim(0, 60)
        vals = [obs[g].max()] + [model(c)[g][1].max() for c, *_ in cases_styles if model(c) is not None]
        top = ymax if ymax else max(2.0, 1.15 * max(vals))
        ax.set_ylim(0, top)
        ax.text(0.97, 0.95, "P%d" % g, transform=ax.transAxes, ha="right", va="top", fontsize=9, fontweight="bold")
        ax.grid(True, lw=0.3, color="#cccccc")
        ax.tick_params(labelsize=7)
    if title_row:
        axs[0].set_ylabel(title_row, fontsize=8)


def house_polys(lay, topo):
    return [c for c in mi.load_houses(lay, topo).values()]


def to_data(info, gx, gy):
    al = math.radians(info["alpha"])
    ca, sa = math.cos(al), math.sin(al)
    return ca * gx + sa * gy, -sa * gx + ca * gy


def cell_xy(info):
    """セルの角の元のデータの座標(pcolormesh 用)"""
    nx, ny, dx = info["nx"], info["ny"], info["dx"]
    gx = info["x0"] + np.arange(nx + 1) * dx
    gy = info["y0"] + (ny - np.arange(ny + 1)) * dx
    GX, GY = np.meshgrid(gx, gy)
    return to_data(info, GX, GY)


def read_field(case, name):
    info = grid_info(case)
    a = np.fromfile(os.path.join(HERE, "result_" + case, name), dtype="<f4")
    return a.reshape(info["ny"], info["nx"])


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    fig.savefig(os.path.join(FIGS, name), dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(L("図: ", "figure: ") + os.path.relpath(os.path.join(FIGS, name), HERE))


# ---------------------------------------------------------------- 図
def fig_setup():
    fig = plt.figure(figsize=(12.5, 8.2))
    gs = fig.add_gridspec(2, 3, width_ratios=(1.25, 1.25, 1.0), hspace=0.28, wspace=0.22)
    for k, (topo, lay, ttl) in enumerate((("o", "a", L("(a) 元の地形・整列配置(建物 20)", "(a) Original topography, aligned (20 buildings)")),
                                          ("m", "s", L("(b) 側壁を置いた地形・千鳥配置(建物 14)", "(b) Modified topography, staggered (14 buildings)")))):
        ax = fig.add_subplot(gs[k, 0:2])
        X0, Y0, Z = mi.load_dtm(topo)
        xs = X0 + (np.arange(Z.shape[1] + 1) - 0.5) * mi.DDTM; ys = Y0 + (np.arange(Z.shape[0] + 1) - 0.5) * mi.DDTM
        PX, PY = np.meshgrid(X0 + np.arange(Z.shape[1]) * mi.DDTM, Y0 + np.arange(Z.shape[0]) * mi.DDTM)
        s_ = (PX - mi.A_IN[0]) * mi.N_IN[0] + (PY - mi.A_IN[1]) * mi.N_IN[1]
        if topo == "o":
            dom = (Z < mi.Z_CROP) & (s_ >= 0)
        else:
            inside = (mi.side(*mi.WALL_L, PX, PY) <= 0) & (mi.side(*mi.WALL_R, PX, PY) >= 0)
            dom = (s_ >= 0) & (inside | (mi.side(mi.WALL_R[1], mi.WALL_L[1], PX, PY) < 0))
        pc = ax.pcolormesh(xs, ys, np.ma.masked_where(np.isnan(Z) | ~dom, Z), cmap="terrain", vmin=7.3, vmax=8.3, shading="flat")
        ax.pcolormesh(xs, ys, np.ma.masked_where(np.isnan(Z) | dom, Z), cmap="terrain", vmin=7.3, vmax=8.3, shading="flat", alpha=0.3)
        for k_, c in mi.load_houses(lay, topo).items():
            ax.fill(*np.r_[c, c[:1]].T, color="#555555", lw=0)
            ax.text(*c.mean(axis=0), str(k_), ha="center", va="center", fontsize=4.5, color="w")
        if topo == "m":
            for w in (mi.WALL_L, mi.WALL_R):
                ax.plot([w[0][0], w[1][0]], [w[0][1], w[1][1]], color="#7a3b00", lw=2.5)
        # 流入部の帯と流入断面
        tr = mi.inlet_trange((X0, Y0, Z), topo)
        corners = [mi.A_IN + mi.T_IN * tr[0], mi.A_IN + mi.T_IN * tr[1], mi.A_IN + mi.T_IN * tr[1] - mi.N_IN * mi.INLET_W,
                   mi.A_IN + mi.T_IN * tr[0] - mi.N_IN * mi.INLET_W]
        ax.add_collection(PolyCollection([corners], facecolor="#257de0", alpha=0.6, edgecolor="#0d3d7a"))
        mid = mi.A_IN + mi.T_IN * (0.25 * tr[0] + 0.75 * tr[1])
        ax.annotate("", xy=mid + mi.N_IN * 0.45, xytext=mid - mi.N_IN * 0.1, arrowprops=dict(arrowstyle="->", color="#0d3d7a", lw=1.5))
        lab = mi.A_IN + mi.T_IN * (0.5 * (tr[0] + tr[1])) - mi.N_IN * 0.3
        ax.text(*lab, L("流入部の帯\n(ポンプの流量)", "inlet strip\n(pump discharge)"), ha="right", va="center", fontsize=7.5,
                bbox=dict(facecolor="w", edgecolor="none", alpha=0.8, pad=1))
        xe = X0 + (Z.shape[1] - 1) * mi.DDTM
        ax.axvline(xe, color="#ec4647", lw=2)
        ax.text(xe - 0.08, Y0 + 0.15, L("完全排水口", "free outlet"), ha="right", va="bottom", fontsize=7.5, color="#ec4647",
                bbox=dict(facecolor="w", edgecolor="none", alpha=0.8, pad=1))
        for g, (px, py) in enumerate(mi.GAUGES, 1):
            ax.plot(px, py, "x", color="#ec4647" if g == 1 else "k", ms=5, mew=1.2)
            ax.text(px + 0.06, py + 0.04, "P%d" % g, fontsize=7.5)
        ax.set_aspect("equal"); ax.set_title(ttl, loc="left", fontsize=9)
        ax.set_xlim(-0.8, 7.1); ax.set_ylim(2.0 if topo == "o" else 4.7, 9.1 if topo == "o" else 8.5)
        ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")
        cb = fig.colorbar(pc, ax=ax, shrink=0.8, pad=0.01); cb.set_label(L("地盤高 (m)", "elevation (m)"))
    for k, topo in enumerate("om"):
        ax = fig.add_subplot(gs[k, 2])
        for lay, color in (("a", "#257de0"), ("s", "#f47230")):
            for hyd, ls in (("l", ":"), ("m", "--"), ("h", "-")):
                t, q, _ = meas(f"{topo.upper()}{lay.upper()}_{mi.HYDRO[hyd]}")
                ax.plot(t, np.maximum(q, 0), color=color, ls=ls, lw=1.1,
                        label=f"{CONF_NAME[topo + lay].split('・')[-1] if not EN else CONF_NAME[topo + lay].split(', ')[-1]} {HYD_NAME[hyd]}")
        ax.set_xlim(0, 60); ax.set_ylim(0, 200); ax.grid(True, lw=0.3, color="#cccccc")
        ax.set_xlabel(L("時刻 (s)", "time (s)")); ax.set_ylabel(L("ポンプの流量 (L/s)", "pump discharge (L/s)"))
        ax.set_title(L("(c) 元の地形のポンプの流量", "(c) Pump discharge, original topography") if topo == "o"
                     else L("(d) 側壁を置いた地形のポンプの流量", "(d) Pump discharge, modified topography"), loc="left", fontsize=9)
        ax.legend(fontsize=7, frameon=False, ncol=2)
    savefig(fig, "setup.png")


def fig_gauges(name, rows, title):
    fig, axs = plt.subplots(len(rows), 9, figsize=(13.5, 1.75 * len(rows) + 0.6), sharex=True)
    axs = np.atleast_2d(axs)
    for r, case in enumerate(rows):
        gauge_panels(axs[r], [(case, C_MODEL, "-", "ENCflow")], sheet_of(case), GAUGES, ymax=None,
                     title_row=CONF_NAME[case[:2]] + "\n" + HYD_NAME[case[3]] + L("(水深 cm)", " (depth cm)"))
    for ax in axs[-1]:
        ax.set_xlabel(L("時刻 (s)", "time (s)"), fontsize=7.5)
    h, lb = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.0 + 0.02 / len(rows)))
    fig.suptitle(title, y=1.0 + 0.09 / len(rows), fontsize=9.5)
    fig.tight_layout(h_pad=0.4, w_pad=0.3)
    savefig(fig, name)


def fig_inlet():
    fig, axs = plt.subplots(4, 3, figsize=(10, 8), sharex=True)
    for r, conf in enumerate(("oa", "os", "ma", "ms")):
        for c, hyd in enumerate("lmh"):
            ax = axs[r, c]; case = f"{conf}_{hyd}"
            t, q, obs = meas(sheet_of(case))
            ax.plot(t, obs[1], color=C_MEAS, lw=0.8, label=L("計測 P1(給水槽の水位)", "measured P1 (tank level)"))
            m = model(case)
            if m is not None:
                ax.plot(*m[1], color=C_MODEL, lw=1.1, label=L("計算(流入部の帯の水位)", "computed (inlet-strip level)"))
            ax.set_xlim(0, 60); ax.set_ylim(0, 20); ax.grid(True, lw=0.3, color="#cccccc")
            ax.set_title(f"{CONF_NAME[conf]} {HYD_NAME[hyd]}", loc="left", fontsize=8.5)
            if c == 0:
                ax.set_ylabel(L("流入断面の最も低い\n地盤高からの高さ (cm)", "height above lowest\nsill (cm)"), fontsize=7.5)
            if r == 3:
                ax.set_xlabel(L("時刻 (s)", "time (s)"))
    h, lb = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout()
    savefig(fig, "inlet.png")


def fig_maps():
    times = (12, 15, 25)
    cases = ("oa_l", "os_l")
    if any(model(c) is None for c in cases):
        return
    fig, axs = plt.subplots(2, 3, figsize=(13, 6.6))
    for r, case in enumerate(cases):
        info = grid_info(case)
        X, Y = cell_xy(info)
        mask = np.loadtxt(os.path.join(info["ddir"], "mask.txt")) > 0
        for c, tt in enumerate(times):
            ax = axs[r, c]
            h = read_field(case, "H%04d.bil" % tt)
            hm = np.ma.masked_where(~mask | (h < 0.002), h * 100)
            pc = ax.pcolormesh(X, Y, hm, cmap="Blues", vmin=0, vmax=12, shading="flat", rasterized=True)
            ax.pcolormesh(X, Y, np.ma.masked_where(mask, np.ones_like(h)), cmap="Greys", vmin=0, vmax=2.5, shading="flat", rasterized=True)
            for g, (px, py) in enumerate(mi.GAUGES[1:], 2):
                ax.plot(px, py, "+", color="#ec4647", ms=5, mew=1)
            ax.set_xlim(2.6, 6.2); ax.set_ylim(4.6, 7.6); ax.set_aspect("equal")
            ax.set_title(f"{CONF_NAME[case[:2]]} Low   t = {tt} s", loc="left", fontsize=9)
            ax.tick_params(labelsize=7)
    fig.tight_layout()
    cb = fig.colorbar(pc, ax=axs, shrink=0.7, pad=0.01); cb.set_label(L("水深 (cm)", "depth (cm)"))
    savefig(fig, "maps.png")


def series_diff(a, b):
    """2 つの計算の水深計 P3〜P10 の時系列の差(0〜60 s の RMSE の、水深計の平均と最大。cm)"""
    ma, mb = model(a), model(b)
    if ma is None or mb is None:
        return np.nan, np.nan, 0
    t = np.arange(0.0, 60.01, 0.2)
    d = [math.sqrt(np.mean((np.interp(t, *ma[g]) - np.interp(t, *mb[g])) ** 2)) for g in CORE]
    return float(np.mean(d)), float(max(d)), list(CORE)[int(np.argmax(d))]


def sens_figure(name, conf_list, variants, colors, styles, labels, short, xlabel, pick=(3, 5, 6, 8, 10), with_masks=False, ref=None):
    """感度の図: (上段)格子の向きのときは建物のまわりの格子、(下段)構成ごとに水深計の時系列と、P3〜P10 の RMSE の
    平均(濃い棒 = 計測との差、淡い棒 = 比べる相手の計算との差。相手は ref[v]、既定は基準 "")"""
    ref = ref or {v: "" for v in variants if v}
    nrow = len(conf_list)
    extra = 1 if with_masks else 0
    fig = plt.figure(figsize=(13.5, 2.3 * nrow + (2.0 if with_masks else 0) + 0.5))
    hr = ([0.85] if with_masks else []) + [1.0] * nrow
    gs = fig.add_gridspec(nrow + extra, len(pick) + 1, height_ratios=hr, hspace=0.38, wspace=0.3)
    if with_masks:
        for k, v in enumerate(variants):
            ax = fig.add_subplot(gs[0, k])
            draw_mask_zoom(ax, "os_l" + ("_" + v if v else ""), labels[v], colors[v])
        ax = fig.add_subplot(gs[0, len(variants):])
        ax.axis("off")
        ax.text(0.0, 0.5, L("上段: 千鳥配置の建物 12〜14 のまわりの 2.5 cm 格子。\n灰 = 領域外のセル(建物)、色の線 = 建物の輪郭。\n"
                            "向き = 格子に対する建物の並びの角度", "Top: the 2.5 cm grid around buildings 12-14\n(staggered). Grey = cells outside the domain\n"
                            "(buildings), coloured line = outline of the building.\nOrientation = angle of the rows of buildings to the grid"),
                fontsize=8, va="center")
    for r, conf in enumerate(conf_list):
        axs = [fig.add_subplot(gs[r + extra, k]) for k in range(len(pick))]
        cs = [(conf + ("_" + v if v else ""), colors[v], styles[v], labels[v]) for v in variants]
        gauge_panels(axs, cs, sheet_of(conf), pick, title_row=CONF_NAME[conf[:2]] + " Low\n" + L("(水深 cm)", "(depth cm)"))
        for ax in axs:
            ax.set_xlim(5, 45)
            if r == nrow - 1:
                ax.set_xlabel(L("時刻 (s)", "time (s)"), fontsize=7.5)
        ax = fig.add_subplot(gs[r + extra, len(pick)])
        xs = np.arange(len(variants)); vals = []; dvals = []
        cname = lambda v: conf + ("_" + v if v else "")
        for v in variants:
            mt = metrics(cname(v))
            vals.append(mt["mean_rmse"] if mt else np.nan)
            dvals.append(series_diff(cname(v), cname(ref[v]))[0] if v in ref else np.nan)
        ax.bar(xs - 0.18, vals, color=[colors[v] for v in variants], width=0.34, label=L("計測との差", "vs measured"))
        ax.bar(xs + 0.18, dvals, color=[colors[v] for v in variants], alpha=0.35, width=0.34, hatch="///", edgecolor="#555555",
               linewidth=0.3, label=L("比べる計算との差", "vs reference run"))
        for x, v, d in zip(xs, vals, dvals):
            if np.isfinite(v):
                ax.text(x - 0.18, v + 0.02, "%.2f" % v, ha="center", va="bottom", fontsize=6)
            if np.isfinite(d):
                ax.text(x + 0.18, d + 0.02, "%.2f" % d, ha="center", va="bottom", fontsize=6)
        ax.set_xticks(xs); ax.set_xticklabels([short[v] for v in variants], fontsize=7)
        ax.set_xlabel(xlabel, fontsize=7.5)
        top = np.nanmax(vals + dvals) if np.any(np.isfinite(vals + dvals)) else 1.0
        ax.set_ylim(0, max(1.6, top * 1.3))
        ax.set_title(L("P3〜P10 の RMSE の平均 (cm)", "mean RMSE P3-P10 (cm)"), fontsize=8, loc="left")
        if r == 0:
            ax.legend(fontsize=6.5, frameon=False, loc="upper left")
        ax.tick_params(labelsize=7); ax.grid(True, axis="y", lw=0.3, color="#cccccc")
    first = fig.axes[len(variants) + 1] if with_masks else fig.axes[0]
    h, lb = first.get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=len(lb), frameon=False, bbox_to_anchor=(0.5, 0.995 if with_masks else 1.02))
    savefig(fig, name)


def draw_mask_zoom(ax, case, label, color):
    """建物 12〜14 のまわりの格子(領域外のセル = 灰)と、元のデータの建物の輪郭"""
    if not os.path.exists(os.path.join(grid_info(case)["ddir"], "mask.txt")):
        return
    info = grid_info(case)
    X, Y = cell_xy(info)
    mask = np.loadtxt(os.path.join(info["ddir"], "mask.txt")) > 0
    ax.pcolormesh(X, Y, np.where(mask, 0.0, 1.0), cmap="Greys", vmin=0, vmax=1.6, shading="flat", edgecolors="#ffffff", linewidth=0.15)
    for c in house_polys("s", "o"):
        ax.plot(*np.r_[c, c[:1]].T, color=color, lw=1.2)
    ax.set_xlim(4.3, 5.25); ax.set_ylim(5.65, 6.45); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(label, fontsize=8, loc="left")


def draw_gv_zoom(ax, case, label, gauges=True):
    """市街地のまわりの格子: 空隙率 gv(1 = 白、0 = 黒)。建物を穴で表す格子は、領域外のセルを黒で。建物の輪郭と水深計も"""
    info = grid_info(case)
    X, Y = cell_xy(info)
    mask = np.loadtxt(os.path.join(info["ddir"], "mask.txt")) > 0
    fgv = os.path.join(info["ddir"], "gv.txt")
    gv = np.loadtxt(fgv) if os.path.exists(fgv) else np.ones(mask.shape)
    val = np.where(mask, gv, 0.0)
    fine = info["dx"] < 0.05                     # 細かい格子はセルの線を描かない(線で灰に見える)
    pc = ax.pcolormesh(X, Y, val, cmap="Greys_r", vmin=0, vmax=1, shading="flat",
                       edgecolors="face" if fine else "#c8c8c8", linewidth=0 if fine else 0.15)
    for c in house_polys(info["lay"], info["topo"]):
        ax.plot(*np.r_[c, c[:1]].T, color="#f47230", lw=0.9)
    if gauges:
        for g in CORE:
            gx, gy = mi.GAUGES[g - 1]
            ax.plot(gx, gy, "o", ms=2.6, color="#257de0", mec="white", mew=0.4)
            ax.text(gx + 0.03, gy + 0.03, str(g), fontsize=6, color="#191919")
    hs = np.vstack(house_polys(info["lay"], info["topo"]))
    ax.set_xlim(hs[:, 0].min() - 0.25, hs[:, 0].max() + 0.25); ax.set_ylim(hs[:, 1].min() - 0.25, hs[:, 1].max() + 0.25)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(label, fontsize=8, loc="left")
    return pc


PV_ALL = ["", "dx10", "dx10_pv", "dx10_pv_dg4", "dx17p5", "dx17p5_pv", "dx17p5_pv_dg4", "dx35_bare", "dx35_pv", "dx35_pv_dg2",
          "dx35_pv_dg4", "dx35_pv_dg8"]


def pv_label(v):
    if v == "":
        return L("2.5 cm・穴(基準)", "2.5 cm, holes (base)")
    g = v.split("_")[0].replace("dx", "").replace("p", ".") + " cm"
    if v.endswith("_bare"):
        return g + L("・建物なし", ", no buildings")
    if "_pv" not in v:
        return g + L("・穴", ", holes")
    f = v.split("_dg")[1] if "_dg" in v else "1"
    return g + L("・空隙率", ", porosity") + ("" if f == "1" else L("・抗力 %s 倍" % f, ", drag ×%s" % f))


def fig_porosity():
    pick = (3, 4, 5, 8, 10)
    lines = ["", "dx35_bare", "dx35_pv", "dx35_pv_dg4"]
    fig = plt.figure(figsize=(15.5, 9.4))
    nb = len(pick) + 1                           # 棒の列(その前の列は棒の名前の余白)
    gs = fig.add_gridspec(3, nb + 1, width_ratios=[1] * len(pick) + [0.62, 1.3], height_ratios=(1.25, 1, 1), hspace=0.36, wspace=0.3)
    for k, (case, lab) in enumerate((("os_l", L("(a) 2.5 cm・建物は穴", "(a) 2.5 cm, buildings as holes")),
                                     ("os_l_dx10_pv", L("(b) 10 cm・空隙率", "(b) 10 cm, porosity")),
                                     ("os_l_dx17p5_pv", L("(c) 17.5 cm・空隙率", "(c) 17.5 cm, porosity")),
                                     ("os_l_dx35_pv", L("(d) 35 cm・空隙率", "(d) 35 cm, porosity")))):
        pc = draw_gv_zoom(fig.add_subplot(gs[0, k]), case, lab)
    ax = fig.add_subplot(gs[0, len(pick):])
    ax.axis("off")
    cax = ax.inset_axes([0.05, 0.80, 0.5, 0.06])
    cb = fig.colorbar(pc, cax=cax, orientation="horizontal")
    cb.set_label(L("空隙率 gv(黒 = 領域外のセル・建物が覆う)", "porosity gv (black = outside / covered by a building)"), fontsize=7)
    cb.ax.tick_params(labelsize=6.5)
    ax.text(0.05, 0.62, L("上段: 千鳥配置の市街地のまわりの格子。橙の線 = 建物の輪郭、\n青の点 = 水深計 P3〜P10。空隙率は、セルの中で建物に\n"
                         "覆われていない面積の割合(fn_gv)。家屋の寸法 fn_bb = 0.15 m。\n"
                         "中・下段: 計測と、2.5 cm の穴の計算、35 cm の建物なし・\n空隙率(既定の抗力・4 倍の抗力)。\n"
                         "右の棒: P3〜P10 の RMSE の平均(計測との差)。\n◆ = 2.5 cm の穴の計算との差(水深計の時系列の RMSE)",
                         "Top: the grid around the staggered district. Orange line =\noutline of a building, blue dot = gauges P3-P10. Porosity\n"
                         "= fraction of the cell not covered by buildings (fn_gv);\nbuilding size fn_bb = 0.15 m.\n"
                         "Middle, bottom: measured, 2.5 cm with holes, 35 cm without\nbuildings and with porosity (default drag, drag ×4).\n"
                         "Bars: mean RMSE P3-P10 vs measured.\n◆ = difference from the 2.5 cm run with holes (RMSE of the series)"),
            fontsize=7.5, va="top", transform=ax.transAxes)
    for r, conf in enumerate(("oa_l", "os_l")):
        axs = [fig.add_subplot(gs[r + 1, k]) for k in range(len(pick))]
        cs = [(conf + ("_" + v if v else ""), C_PV[v], LS_PV[v], pv_label(v)) for v in lines]
        gauge_panels(axs, cs, sheet_of(conf), pick, title_row=CONF_NAME[conf[:2]] + " Low\n" + L("(水深 cm)", "(depth cm)"))
        for ax in axs:
            ax.set_xlim(5, 45)
            if r == 1:
                ax.set_xlabel(L("時刻 (s)", "time (s)"), fontsize=7.5)
        ax = fig.add_subplot(gs[r + 1, nb])
        ys = np.arange(len(PV_ALL))[::-1]
        vals = []; dvals = []
        for v in PV_ALL:
            case = conf + ("_" + v if v else "")
            mt = metrics(case)
            vals.append(mt["mean_rmse"] if mt else np.nan)
            dvals.append(series_diff(case, conf)[0] if v else np.nan)
        ax.barh(ys, vals, color=[C_PV[v] for v in PV_ALL], height=0.62, hatch=None)
        ax.plot(dvals, ys, "D", ms=3.2, color="#191919", ls="none")
        for y, v, d in zip(ys, vals, dvals):
            if np.isfinite(v):
                ax.text(np.nanmax([v, d]) + 0.07, y, "%.2f" % v, va="center", fontsize=6.3)
        ax.set_yticks(ys); ax.set_yticklabels([pv_label(v) for v in PV_ALL], fontsize=6.5)
        ax.set_xlim(0, max(2.6, np.nanmax(vals) * 1.18))
        ax.set_title(L("P3〜P10 の RMSE の平均 (cm)", "mean RMSE P3-P10 (cm)"), fontsize=8, loc="left")
        ax.tick_params(axis="x", labelsize=7); ax.grid(True, axis="x", lw=0.3, color="#cccccc")
    first = fig.axes[5]
    h, lb = first.get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=len(lb), frameon=False, bbox_to_anchor=(0.45, 0.635))
    savefig(fig, "porosity.png")


# ---------------------------------------------------------------- 数表
def table_all():
    print(L("表 1  12 の実験(格子 2.5 cm・向き 0°)。RMSE (cm) と、P3〜P10 の平均(RMSE、最大水深の誤差の絶対値 %、到達の差 s)",
            "Table 1  The 12 experiments (2.5 cm grid, 0°). RMSE (cm) and P3-P10 means (RMSE, |peak error| %, arrival difference s)"))
    print("  %-6s " % "case" + " ".join("%5s" % ("P%d" % g) for g in GAUGES) + " | %6s %6s %6s | %10s" % ("RMSE", "|pk|%", "darr", "P1 max e/c"))
    for conf in ("oa", "os", "ma", "ms"):
        for hyd in "lmh":
            case = f"{conf}_{hyd}"; mt = metrics(case)
            if mt is None:
                print("  %-6s (not computed)" % case); continue
            print("  %-6s " % case + " ".join(fnum(mt[g]["rmse"]) for g in GAUGES) +
                  " | %6.2f %6.1f %+6.2f | %4.1f/%4.1f" % (mt["mean_rmse"], mt["mean_abs_pk"], mt["mean_darr"], mt[1]["pk_o"], mt[1]["pk_s"]))
    print()


def table_detail(case):
    mt = metrics(case)
    if mt is None:
        return
    print(L("表 1-%s  %s の水深計ごとの指標", "Table 1-%s  Per-gauge metrics of %s") % (case, case))
    print("  gauge  RMSE   rel%   peak(e/c)     pk%     arr(e/c)    darr")
    for g in GAUGES:
        r = mt[g]
        print("  P%-4d %5.2f %6.1f  %5.2f/%5.2f %+7.1f  %5.1f/%5.1f %+6.2f" % (g, r["rmse"], r["rel"], r["pk_o"], r["pk_s"], r["pk_e"],
                                                                         r["arr_o"], r["arr_s"], r["darr"]))
    print()


def table_literature():
    print(L("表 2  文献の計算との比べ(同じ実験・同じ指標)", "Table 2  Comparison with published simulations (same experiment, same metric)"))
    mt = metrics("oa_l")
    if mt:
        print(L("  (a) 元の地形・整列・Low の相対誤差 (%)。Simons ら (2014) 表 1 と ENCflow",
                "  (a) Original, aligned, Low: relative error (%). Simons et al. (2014) Table 1 vs ENCflow"))
        print("    %-10s" % "" + " ".join("%5s" % ("P%d" % g) for g in GAUGES))
        print("    %-10s" % "Simons" + " ".join("%5.1f" % SIMONS[g] for g in GAUGES))
        print("    %-10s" % "ENCflow" + " ".join("%5.1f" % mt[g]["rel"] for g in GAUGES))
    print(L("  (b) P3〜P10 の RMSE の平均 (cm)・最大水深の誤差の絶対値の平均 (%)・誤差の平均 (%)。Costabile ら (2017) 表 1・2 と ENCflow",
            "  (b) Mean RMSE P3-P10 (cm), mean |peak error| (%), mean peak error (%). Costabile et al. (2017) Tables 1-2 vs ENCflow"))
    for case, vals in COSTABILE.items():
        mt = metrics(case)
        enc = "%5.2f %6.1f %+6.1f" % (mt["mean_rmse"], mt["mean_abs_pk"], mt["mean_pk"]) if mt else "-"
        print("    %-5s FDW %5.2f %6.1f %+6.1f | DFW %5.2f %6.1f %+6.1f | ENCflow %s" % ((case,) + vals["FDW"] + vals["DFW"] + (enc,)))
    print(L("  (c) RMSE (cm)。Mustafa and Szydłowski (2021) 表 6(HEC-RAS 2D、1 cm)と ENCflow",
            "  (c) RMSE (cm). Mustafa and Szydłowski (2021) Table 6 (HEC-RAS 2D, 1 cm) vs ENCflow"))
    for case, vals in PEERJ.items():
        mt = metrics(case)
        print("    %-5s HEC-RAS " % case + " ".join("%5.2f" % v for v in vals) + "  mean %5.2f" % np.mean(vals))
        if mt:
            print("    %-5s ENCflow " % case + " ".join("%5.2f" % mt[g]["rmse"] for g in CORE) + "  mean %5.2f" % mt["mean_rmse"])
    mt = metrics("os_l")
    if mt:
        print(L("  (d) 元の地形・千鳥・Low の到達の差 (s)・最大水深 (cm)・RMSE (cm)。Xia ら (2017) 図 19 の読み取りと ENCflow(計測の最大は生の値)",
                "  (d) Original, staggered, Low: arrival difference (s), peak (cm) and RMSE (cm). Xia et al. (2017) Fig. 19 (read) vs ENCflow"))
        print("    %-14s" % "" + " ".join("%6s" % ("P%d" % g) for g in GAUGES))
        print("    %-14s" % "darr Xia" + " ".join("%+6.2f" % XIA[g][0] for g in GAUGES))
        print("    %-14s" % "darr ENCflow" + " ".join("%+6.2f" % mt[g]["darr"] for g in GAUGES))
        print("    %-14s" % L("最大 計測", "peak meas.") + " ".join("%6.2f" % mt[g]["pk_o"] for g in GAUGES))
        print("    %-14s" % L("最大 Xia", "peak Xia") + " ".join("%6.2f" % XIA[g][1] for g in GAUGES))
        print("    %-14s" % L("最大 ENCflow", "peak ENCflow") + " ".join("%6.2f" % mt[g]["pk_s"] for g in GAUGES))
        print("    %-14s" % "RMSE Xia" + " ".join("%6.2f" % XIA[g][2] for g in GAUGES) + "  mean P3-P10 %5.2f" % np.mean([XIA[g][2] for g in CORE]))
        print("    %-14s" % "RMSE ENCflow" + " ".join("%6.2f" % mt[g]["rmse"] for g in GAUGES) + "  mean P3-P10 %5.2f" % mt["mean_rmse"])
    print()


def table_sens(title, conf_list, variants, labels, ref=None):
    print(title)
    print("  %-14s %8s %7s %7s %7s | " % ("case", "RMSE", "|pk|%", "pk%", "darr") + " ".join("%5s" % ("P%d" % g) for g in CORE))
    for conf in conf_list:
        base = model(conf)
        for v in variants:
            case = conf + ("_" + v if v else "")
            mt = metrics(case)
            if mt is None:
                print("  %-14s (not computed)" % case); continue
            print("  %-14s %8.2f %7.1f %+7.1f %+7.2f | " % (case, mt["mean_rmse"], mt["mean_abs_pk"], mt["mean_pk"], mt["mean_darr"]) +
                  " ".join("%5.2f" % mt[g]["rmse"] for g in CORE))
        # 比べる計算(既定は基準 = 2.5 cm・0°)との差: 水深計ごとの時系列の差の RMSE (cm) の平均
        if base is not None:
            for v in variants:
                if not v:
                    continue
                rv = (ref or {}).get(v, "")
                mean, mx, g = series_diff(conf + "_" + v, conf + ("_" + rv if rv else ""))
                if np.isfinite(mean):
                    print("    %-24s %s %-24s %5.2f cm (max %5.2f, P%d)" % (labels[v], L("と", "vs"), labels[rv], mean, mx, g))
    print()


def main():
    fig_setup()
    fig_gauges("low.png", ["oa_l", "os_l"], L("元の地形・流入 Low(文献が計算している実験)", "Original topography, Low inflow (the experiments used in the literature)"))
    fig_gauges("high.png", ["oa_h", "os_h", "ma_h", "ms_h"], L("流入 High の 4 構成", "High inflow, four configurations"))
    fig_inlet()
    fig_maps()
    dxv = ["dx10", "dx5", "", "dx1p25"]
    dxl = {"dx10": "10 cm", "dx5": "5 cm", "": L("2.5 cm(基準)", "2.5 cm (base)"), "dx1p25": "1.25 cm"}
    sens_figure("grid.png", ["oa_l", "os_l"], dxv, C_DX, {v: "-" for v in dxv}, dxl,
                {"dx10": "10", "dx5": "5", "": "2.5", "dx1p25": "1.25"}, L("格子間隔 (cm)", "grid spacing (cm)"))
    rv = ["", "r22p5", "r45", "rdtm"]
    rl = {"": L("0°(基準)", "0° (base)"), "r22p5": "22.5°", "r45": "45°", "rdtm": L("−8°(元のデータの軸)", "−8° (data axes)")}
    sens_figure("orient.png", ["oa_l", "os_l"], rv, C_ROT, LS_ROT, rl, {"": "0°", "r22p5": "22.5°", "r45": "45°", "rdtm": "−8°"},
                L("格子の向き", "grid orientation"), with_masks=True)
    nv = ["", "r45", "4nb", "r45_4nb"]
    nl = {"": L("8 近傍・0°(基準)", "8 neighbours, 0° (base)"), "r45": L("8 近傍・45°", "8 neighbours, 45°"),
          "4nb": L("4 近傍・0°", "4 neighbours, 0°"), "r45_4nb": L("4 近傍・45°", "4 neighbours, 45°")}
    sens_figure("neighbors.png", ["oa_l", "os_l"], nv, C_NB, LS_NB, nl, {"": "8/0°", "r45": "8/45°", "4nb": "4/0°", "r45_4nb": "4/45°"},
                L("近傍の数/向き", "neighbours/orientation"), ref={"r45": "", "4nb": "", "r45_4nb": "4nb"})
    tv = ["", "ta1", "ta2"]
    tl = {"": L("ポンプの流量のまま(基準)", "pump discharge (base)"), "ta1": L("給水槽 1 m² の貯留", "tank storage 1 m²"),
          "ta2": L("給水槽 2 m² の貯留", "tank storage 2 m²")}
    sens_figure("tank.png", ["oa_l", "os_l"], tv, C_TA, LS_TA, tl, {"": L("なし", "none"), "ta1": "1 m²", "ta2": "2 m²"},
                L("給水槽の面積", "tank area"))
    dv = ["", "dfz", "dfc"]
    dl = {"": L("拡散項なし(基準)", "no diffusion (base)"), "dfz": L("ゼロ方程式モデル(α = κ/6)", "zero-equation model (α = κ/6)"),
          "dfc": L("定数の渦動粘性 0.01 m²/s", "constant eddy viscosity 0.01 m²/s")}
    sens_figure("diffusion.png", ["oa_l", "os_l"], dv, C_DF, LS_DF, dl, {"": L("なし", "none"), "dfz": L("ゼロ方程式", "zero-eq."),
                "dfc": "ν 0.01"}, L("拡散項", "diffusion term"))
    fig_porosity()
    table_all()
    for case in ("oa_l", "os_l", "os_h"):
        table_detail(case)
    table_literature()
    table_sens(L("表 3  格子間隔(元の地形・流入 Low。向き 0°)", "Table 3  Grid spacing (original topography, Low inflow; 0°)"), ["oa_l", "os_l"], dxv, dxl)
    table_sens(L("表 4  格子の向き(元の地形・流入 Low。2.5 cm)", "Table 4  Grid orientation (original topography, Low inflow; 2.5 cm)"), ["oa_l", "os_l"], rv, rl)
    table_sens(L("表 5  8 近傍と 4 近傍(元の地形・流入 Low。2.5 cm)", "Table 5  Eight and four neighbours (original topography, Low inflow; 2.5 cm)"),
               ["oa_l", "os_l"], nv, nl, ref={"r45": "", "4nb": "", "r45_4nb": "4nb"})
    iv = ["", "rin", "rin_qin", "ta1", "ta2"]
    il = {"": L("帯・0°(基準)", "strip, 0° (base)"), "rin": L("帯・流入の向き", "strip, inflow axes"),
          "rin_qin": L("区間流入・流入の向き", "boundary inflow, inflow axes"),
          "ta1": L("帯・給水槽 1 m²", "strip, tank 1 m²"), "ta2": L("帯・給水槽 2 m²", "strip, tank 2 m²")}
    table_sens(L("表 6  流入の入れ方(元の地形・流入 Low。2.5 cm)。rin = 格子の x 軸を流入の向きに合わせる(建物は 15.4°)、"
                 "qin = 西の枠の区間流入(運動量を持つ流入。断面に沿って均等)",
                 "Table 6  Inflow (original topography, Low inflow; 2.5 cm). rin = grid x axis along the inflow (buildings at 15.4°), "
                 "qin = boundary inflow on the west edge (with momentum, uniform along the section), ta = tank storage of 1 or 2 m² "
                 "subtracted from the pump discharge"), ["oa_l", "os_l"], iv, il)
    table_sens(L("表 7  拡散項(元の地形・流入 Low。2.5 cm)", "Table 7  Diffusion term (original topography, Low inflow; 2.5 cm)"),
               ["oa_l", "os_l"], dv, dl)
    table_sens(L("表 8  建物の表し方と格子(元の地形・流入 Low。向き 0°)。比べる計算は 2.5 cm の穴",
                 "Table 8  Representation of the buildings and grid (original topography, Low inflow; 0°). Reference run: 2.5 cm with holes"),
               ["oa_l", "os_l"], PV_ALL, {v: pv_label(v) for v in PV_ALL})
    for case in ("oa_l", "oa_l_rin", "oa_l_rin_qin", "oa_l_ta1", "oa_l_ta2", "os_l", "os_l_rin", "os_l_rin_qin", "os_l_ta1", "os_l_ta2"):
        mt = metrics(case)
        if mt:
            print("    %-14s P2: max %5.2f cm (meas %5.2f), RMSE %4.2f; P1 max %5.2f (meas %5.2f)" % (
                case, mt[2]["pk_s"], mt[2]["pk_o"], mt[2]["rmse"], mt[1]["pk_s"], mt[1]["pk_o"]))
    print()


if __name__ == "__main__":
    main()
