#!/usr/bin/env python3
"""floodplain_forest: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg      水路の配置(平面)と、断面 A・B の横断形・水位・流速の計測点
  levels.svg     主流路の中央の水位の縦断(計算)と、C1〜C4 の水位(計測)
  profiles.svg   断面 A・B の水深平均の流速の横断分布(計測と計算)
  map.webp       流速の大きさの分布(樹林あり・なしと、その差)
  sens.svg       感度: 断面 A・B の流速の横断分布と水位の縦断(抗力、渦動粘性の係数と粗度、格子)

指標の定義(数表と README):
  時間平均    プローブの記録(5 秒おき)の最後の AVG 分の平均。その前の AVG 分の平均との差と、最後の AVG 分の
              標準偏差で定常を確かめる
  水深平均の流速(計測)
              鉛直ごとに、河床から最下点までを 1/6 乗則(最下点の値 × 最下点の高さ × 6/7)、点の間を台形、最上点から
              水面までを最上点の値で積分して水深で割る。河床は測量の 8 点を直線で結んだ横断形、水面は
              hydraulics.csv の水位(A・B は著者の内挿)
  高水敷      高水敷の縁(測量の点 4。計測の y = 0)より左岸の側(y < 0)。主流路は縁より右岸の側(縁の法面を含む)
  流量の割合  高水敷の流量 / 断面の流量。計測は中間断面法(各鉛直が隣の鉛直との中点まで、両端の鉛直が水際までを受け持ち、
              縁の鉛直 y = 0 の受け持ちは縁で分ける)。計算は断面の列のセルの単位幅流量の時間平均にセルの幅を掛けて
              足す(縁にかかるセルは縁で分ける)
  U_FP・U_MC  高水敷・主流路の流量 / 面積(計算の面積はセルの水深 × 幅の和)
  RMSE・偏り  計測の鉛直の位置に直線で内挿した計算の水深平均の流速と、計測の値の差の二乗平均平方根と平均(高水敷の
              鉛直と主流路の鉛直に分けて)
終わった計算の結果ディレクトリだけを扱う(H9999 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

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
plt.rcParams["hatch.linewidth"] = 0.6


def L(ja, en):
    return en if EN else ja


# 色: 計測 = 黒、樹林あり(基準)= 青、樹林なし = 橙、感度のケース = 緑・黄・桃(この順)
C_MEAS, C_VEG, C_NOVEG = "#191919", "#257de0", "#f47230"
C_SENS = ("#00b894", "#f2a600", "#ee7fac")
C_FOREST = "#008a17"                       # 林の範囲(平面・断面の網掛け)
C_FP_BG, C_MC_BG, C_WATER, C_GROUND = "#eef3e8", "#e3edf8", "#dcebfa", "#d9d2c5"
CASE_NAME = {"veg": L("樹林あり(C_D = 1)", "forest (C_D = 1)"), "noveg": L("樹林なし", "no forest"),
             "veg_cd074": "C_D = 0.74", "veg_cd128": "C_D = 1.28",
             "veg_cd5": L("C_D·a 5 倍", "C_D·a x5"), "veg_a03": L("渦動粘性 α = 0.3", "eddy viscosity α = 0.3"),
             "veg_nuni": L("粗度を一様 n = %g" % mi.RN_UNI, "uniform n = %g" % mi.RN_UNI),
             "veg_dx40": L("格子 40 cm", "40 cm grid"), "veg_dx10": L("格子 10 cm", "10 cm grid")}
SENS_SETS = [(L("抗力", "drag"), ["noveg", "veg_cd074", "veg_cd128", "veg_cd5"]),
             (L("渦動粘性と粗度", "eddy viscosity and roughness"), ["veg_a03", "veg_nuni"]),
             (L("格子", "grid"), ["veg_dx40", "veg_dx10"])]
SECTIONS = ("A", "C1", "C2", "B", "C3", "C4")
SENSORS = ("C1", "C2", "C3", "C4")
H_DRY = 0.01                               # 図の濡れたセルの水深の下限 (m)


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 計測
PTS = mi.survey()
HYD = mi.read_csv(os.path.join(mi.DATA, "hydraulics.csv"))
VEL = mi.read_csv(os.path.join(mi.DATA, "velocity.csv"))


def hyd(sec, col):
    return HYD[col][HYD["section"].index(sec)]


def section_yz(sec):
    """断面の測量の 8 点を計測の横断の座標 y (m。高水敷の縁から主流路の向きに正)で昇順に並べた (y, Z)"""
    y_s, z_s = PTS[sec]
    y = y_s[3] - y_s
    o = np.argsort(y)
    return y[o], z_s[o]


def mid_section(y_v, u_v, sec):
    """中間断面法の積分: 鉛直 y_v (m) の値 u_v を受け持ちの帯で一定として、断面の流量・高水敷の流量・面積を返す"""
    ys, zs = section_yz(sec)
    yy = np.linspace(ys[0], ys[-1], 200001)
    hh = np.clip(hyd(sec, "wl_m") - np.interp(yy, ys, zs), 0.0, None)
    wet = yy[hh > 0]
    bounds = np.concatenate([[wet.min()], 0.5 * (y_v[1:] + y_v[:-1]), [wet.max()]])
    u = np.zeros_like(yy)
    for k in range(len(y_v)):
        u[(yy >= bounds[k]) & (yy <= bounds[k + 1])] = u_v[k]
    dy = yy[1] - yy[0]
    fp = yy < 0
    q = u * hh
    return {"Q": q.sum() * dy, "Qfp": q[fp].sum() * dy, "Afp": hh[fp].sum() * dy, "Amc": hh[~fp].sum() * dy,
            "yl": wet.min(), "yr": wet.max()}


def measured():
    """断面 A・B の計測: 鉛直ごとの y (m)・水深平均の流速・点の流速の最小と最大・水深と、流量の積分"""
    out = {}
    for sec in ("A", "B"):
        wl, zmc = hyd(sec, "wl_m"), hyd(sec, "zmc_m")
        ys, zs = section_yz(sec)
        idx = [k for k, s in enumerate(VEL["section"]) if s == sec]
        yv = sorted(set(VEL["y_cm"][idx]))
        rows = []
        for ycm in yv:
            ii = [k for k in idx if VEL["y_cm"][k] == ycm]
            zz = np.array([VEL["z_cm"][k] for k in ii]) / 100.0 + zmc          # 点の標高
            uu = np.array([VEL["U_ms"][k] for k in ii])
            o = np.argsort(zz)
            zz, uu = zz[o], uu[o]
            y = ycm / 100.0
            zb = np.interp(y, ys, zs)
            h = wl - zb
            zr = zz - zb
            bot = uu[0] * max(zr[0], 0.0) * 6.0 / 7.0
            mid = float(np.sum(0.5 * (uu[1:] + uu[:-1]) * np.diff(zr)))
            top = uu[-1] * max(h - zr[-1], 0.0)
            rows.append((y, (bot + mid + top) / h, uu.min(), uu.max(), h))
        a = np.array(rows)
        d = {"y": a[:, 0], "u": a[:, 1], "umin": a[:, 2], "umax": a[:, 3], "h": a[:, 4],
             "pts_y": np.array([VEL["y_cm"][k] for k in idx]) / 100.0,
             "pts_z": np.array([VEL["z_cm"][k] for k in idx]) / 100.0 + zmc}
        d.update(mid_section(d["y"], d["u"], sec))
        out[sec] = d
    return out


MEAS = measured()


# ---------------------------------------------------------------- 計算
def result_dir(case):
    return os.path.join(HERE, f"result_{case}")


def finished(case):
    return os.path.isfile(os.path.join(result_dir(case), "H9999.bil"))


def grid(case):
    """(nx, ny, dx, 入力のフォルダ)"""
    _, dx, _ = mi.parse_case(case)
    nx, ny, _, _ = mi.geometry(dx)
    return nx, ny, dx, os.path.join(HERE, "input_" + mi.grid_tag(dx))


def read_bil(case, name):
    nx, ny, _, _ = grid(case)
    a = np.fromfile(os.path.join(result_dir(case), name + ".bil"), dtype="<f4").reshape(ny, nx)
    return a[::-1].astype(float)        # 行 0 が南(測量の Y の小さい側)


_CACHE = {}


def load(case):
    """プローブの時間平均(最後の AVG 分)と、定常の確かめ(その前の AVG 分との差、最後の AVG 分の標準偏差)"""
    if case in _CACHE:
        return _CACHE[case]
    _, _, dx, ddir = grid(case)
    pr = mi.read_csv(os.path.join(ddir, "probes.csv"))
    n = len(pr["name"])
    cols = {k: np.empty(n) for k in ("e", "h", "u", "q", "e1", "u1", "ustd", "estd")}
    for k in range(n):
        d = np.loadtxt(os.path.join(result_dir(case), "probes", f"probe{k + 1:04d}.csv"), delimiter=",",
                       comments="#", ndmin=2)
        t = d[:, 1]
        w2 = t > mi.TT - mi.AVG + 1e-6
        w1 = (t > mi.TT - 2.0 * mi.AVG + 1e-6) & ~w2
        e = d[:, 2] + d[:, 3]
        cols["e"][k], cols["e1"][k], cols["estd"][k] = e[w2].mean(), e[w1].mean(), e[w2].std()
        cols["h"][k] = d[w2, 3].mean()
        cols["u"][k], cols["u1"][k], cols["ustd"][k] = d[w2, 4].mean(), d[w1, 4].mean(), d[w2, 4].std()
        cols["q"][k] = d[w2, 7].mean()          # 単位幅流量の大きさ(横断の流れは小さいので x の向きの成分とみなす)
    flux = []
    for m in (1, 2):
        f = np.loadtxt(os.path.join(result_dir(case), "fluxes", f"flux{m:04d}.csv"), delimiter=",", comments="#",
                       ndmin=2)
        flux.append(f[f[:, 1] > mi.TT - mi.AVG + 1e-6, 2].mean())
    out = {"name": pr["name"], "x": pr["x"], "zb": pr["zb"], "y": pr["y_cm"] / 100.0, "dx": dx,
           "flux": dict(zip("AB", flux))}
    out.update(cols)
    _CACHE[case] = out
    return out


def model_section(case, sec):
    """断面の列のセルの y・u・h と、流量の積分(高水敷は縁で分ける)"""
    m = load(case)
    k = np.array([i for i, nm in enumerate(m["name"]) if nm == sec])
    o = np.argsort(m["y"][k])
    k = k[o]
    y, dx = m["y"][k], m["dx"]
    ffp = np.clip((0.0 - (y - dx / 2)) / dx, 0.0, 1.0)            # セルの幅のうち高水敷(y < 0)の割合
    q, h = m["q"][k], m["h"][k]
    return {"y": y, "u": m["u"][k], "h": h, "ustd": m["ustd"][k], "Q": q.sum() * dx, "Qfp": (q * ffp).sum() * dx,
            "Afp": (h * ffp).sum() * dx, "Amc": (h * (1.0 - ffp)).sum() * dx, "flux": m["flux"][sec]}


def at_measured(case, sec):
    """計測の鉛直の位置に内挿した計算の水深平均の流速"""
    s = model_section(case, sec)
    wet = s["h"] > H_DRY
    return np.interp(MEAS[sec]["y"], s["y"][wet], s["u"][wet])


def errors(case, sec):
    """(高水敷の RMSE, 偏り, 主流路の RMSE, 偏り)"""
    d = at_measured(case, sec) - MEAS[sec]["u"]
    fp = MEAS[sec]["y"] < 0
    return (np.sqrt(np.mean(d[fp] ** 2)), d[fp].mean(), np.sqrt(np.mean(d[~fp] ** 2)), d[~fp].mean())


def level(case, name):
    m = load(case)
    return m["e"][m["name"].index(name)]


def axis_levels(case):
    m = load(case)
    k = [i for i, nm in enumerate(m["name"]) if nm == "axis"]
    x = m["x"][k]
    o = np.argsort(x)
    # セルの中心の x はプローブの位置の x からずれる(格子の半分まで)ので、プローブを置いた位置(2 m おき)で描く
    return np.round(x[o] / 2.0) * 2.0, m["e"][k][o]


def axis_level_at(case, x):
    xa, ea = axis_levels(case)
    return ea[np.argmin(abs(xa - x))]


# ---------------------------------------------------------------- 図
def plan_lines(xs):
    """x の並びの位置の横断形の 8 点の Y((len(xs), 8))"""
    return np.array([mi.profile_points(x, PTS)[0] for x in xs])


def draw_plan(ax, fill=True, labels=True, sections=True):
    # 横断形の点の Y は A・B の間で x の 1 次式、外で一定なので、折れ目の x だけで描ける
    xs = np.array([mi.X_WEST, mi.X_A, mi.X_B, mi.X_END])
    p = plan_lines(xs)
    if fill:
        ax.fill_between(xs, p[:, 3], p[:, 1], color=C_FP_BG, lw=0)
        ax.fill_between(xs, p[:, 6], p[:, 4], color=C_MC_BG, lw=0)
    for k in (0, 1, 3, 4, 6, 7):
        ax.plot(xs, p[:, k], color="#7a7a7a", lw=0.5)
    xv = np.array([mi.X_VEG[0], mi.X_B, mi.X_VEG[1]])
    pv = plan_lines(xv)
    ax.fill_between(xv, pv[:, 3], pv[:, 1], facecolor="none", edgecolor=C_FOREST, hatch="xx", lw=0.8)
    if sections:
        for sec in SECTIONS:
            x = hyd(sec, "x_m")
            ax.axvline(x, color=C_MEAS, lw=0.7 if sec in ("A", "B") else 0.5,
                       ls="-" if sec in ("A", "B") else (0, (3, 2)))
            if labels:
                ax.text(x, mi.Y_NORTH - 0.2, sec, ha="center", va="top", fontsize=7.5,
                        bbox=dict(facecolor="white", edgecolor="none", pad=0.6))


def fig_setup():
    fig = plt.figure(figsize=(7.4, 5.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.15], hspace=0.42, wspace=0.22)
    ax = fig.add_subplot(gs[0, :])
    ax.axvspan(mi.X_WEST, 0.0, color="#f2f2f2", lw=0)
    draw_plan(ax)
    ax.text(-20.0, 93.6, L("助走区間\n(計算だけ)", "approach\n(model only)"), ha="center", va="center", fontsize=7)
    ax.text(90.0, 96.6, L("円柱の樹林", "cylinder forest"), ha="center", va="center", fontsize=7.5, color=C_FOREST,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
    ax.text(25.0, 96.3, L("高水敷", "floodplain"), ha="center", va="center", fontsize=7.5)
    ax.text(25.0, 91.2, L("主流路", "main channel"), ha="center", va="center", fontsize=7.5)
    ax.annotate("", xy=(-31.0, 91.2), xytext=(-39.5, 91.2), arrowprops=dict(arrowstyle="->", lw=0.9))
    ax.text(-39.5, 89.3, f"Q = {mi.Q} m³/s", fontsize=7, va="center")
    ax.text(149.0, 89.3, L(f"水位 {mi.E_DOWN:.3f} m", f"level {mi.E_DOWN:.3f} m"), fontsize=7, va="center",
            ha="right")
    ax.set_xlim(mi.X_WEST, mi.X_END)
    ax.set_ylim(mi.Y_SOUTH, mi.Y_NORTH)
    ax.set_aspect(4.0)
    ax.set_xlabel(L("実験の x (m。上流の境界の断面から)", "experiment x (m, from the upstream boundary section)"))
    ax.set_ylabel(L("測量の Y (m)", "survey Y (m)"))
    ax.set_title(L("平面(横の縮尺は 4 倍。上が左岸。A・B = 流速と測量、C1〜C4 = 水位計)",
                   "plan (transverse scale x4; left bank at the top; A, B = velocity and survey, "
                   "C1-C4 = level sensors)"), fontsize=8.5)
    for c, sec in enumerate(("A", "B")):
        ax = fig.add_subplot(gs[1, c])
        ys, zs = section_yz(sec)
        wl = hyd(sec, "wl_m")
        ax.fill_between(ys, zs, wl, where=zs < wl, interpolate=True, color=C_WATER, lw=0)
        ax.fill_between(ys, zs, 97.9, color=C_GROUND, lw=0)
        ax.plot(ys, zs, color="#5a5a5a", lw=0.8)
        ax.plot(ys, zs, "s", color="#5a5a5a", ms=2.5)
        ax.plot([MEAS[sec]["yl"], MEAS[sec]["yr"]], [wl, wl], color=C_VEG, lw=0.9)
        if sec == "B":                                  # 林: 左岸の法尻(点 2)から高水敷の縁(点 4)まで
            yv = np.array([PTS[sec][0][3] - PTS[sec][0][1], 0.0])
            ax.fill_between(yv, np.interp(yv, ys, zs), wl, facecolor="none", edgecolor=C_FOREST, hatch="||",
                            lw=0.0)
        m = MEAS[sec]
        ax.plot(m["pts_y"], m["pts_z"], ".", color=C_MEAS, ms=2.6)
        ax.set_xlim(ys[0] - 0.1, ys[-1] + 0.1)
        ax.set_ylim(97.95, 99.95)
        ax.set_xlabel(L("計測の y (m。高水敷の縁から主流路の向き)", "measurement y (m, from the floodplain edge)"))
        if c == 0:
            ax.set_ylabel(L("標高 (m)", "elevation (m)"))
        title = (L(f"断面 {sec}(x = {hyd(sec, 'x_m'):g} m)", f"section {sec} (x = {hyd(sec, 'x_m'):g} m)")
                 + L("。林の上流の端から 40 m" if sec == "B" else "。林の 20 m 上流",
                     ", 40 m into the forest" if sec == "B" else ", 20 m upstream of the forest"))
        ax.set_title(title, fontsize=8.5)
        ax.text(-2.2, wl + 0.08, L("高水敷", "floodplain"), ha="center", fontsize=7.5)
        ax.text(2.5, wl + 0.08, L("主流路", "main channel"), ha="center", fontsize=7.5)
        if sec == "B":
            ax.text(-2.1, 99.55, L("円柱 d = 5 cm、5.56 本/m²", "cylinders d = 5 cm, 5.56 /m²"), ha="center",
                    fontsize=7, color=C_FOREST)
    fig.text(0.5, 0.005, L("● 流速の計測点(ADV)  ■ 測量の点  — 水位", "● velocity points (ADV)  ■ survey points  "
                           "— water level"), ha="center", fontsize=7.5)
    savefig(fig, "setup.svg")


def fig_levels():
    fig, ax = plt.subplots(figsize=(7.0, 3.0))
    ax.axvspan(*mi.X_VEG, color=C_FP_BG, lw=0)
    ax.text(0.5 * (mi.X_VEG[0] + mi.X_VEG[1]), 99.236, L("林(高水敷)", "forest (floodplain)"), ha="center",
            fontsize=7.5, color=C_FOREST)
    for case, col, ls in (("veg", C_VEG, "-"), ("noveg", C_NOVEG, "--")):
        if finished(case):
            ax.plot(*axis_levels(case), color=col, ls=ls, lw=1.1, label=CASE_NAME[case])
    xs = [hyd(s, "x_m") for s in SENSORS]
    ax.plot(xs, [hyd(s, "wl_m") for s in SENSORS], "o", color=C_MEAS, ms=5,
            label=L("計測(水位計 C1〜C4)", "measured (sensors C1-C4)"))
    ax.plot([hyd(s, "x_m") for s in ("A", "B")], [hyd(s, "wl_m") for s in ("A", "B")], "o", mfc="white",
            color=C_MEAS, ms=5, label=L("A・B(著者の内挿)", "A, B (interpolated by the authors)"))
    for s in SECTIONS:
        ax.text(hyd(s, "x_m"), 99.176, s, ha="center", fontsize=7)
    ax.set_xlim(0, mi.X_END)
    ax.set_ylim(99.17, 99.245)
    ax.set_xlabel(L("実験の x (m)", "experiment x (m)"))
    ax.set_ylabel(L("水位 (標高 m)", "water level (elevation m)"))
    ax.set_title(L(f"主流路の中央の水位(最後の {mi.AVG:g} 分の時間平均)",
                   f"water level along the main channel axis (mean of the last {mi.AVG:g} min)"), fontsize=8.5)
    ax.grid(lw=0.3, color="#e0e0e0")
    ax.legend(loc="upper right", fontsize=7, frameon=False)
    fig.tight_layout()
    savefig(fig, "levels.svg")


def draw_profile(ax, sec, cases):
    m = MEAS[sec]
    ax.axvspan(m["yl"], 0.0, color=C_FP_BG, lw=0)
    if sec == "B":                                      # 林: 左岸の法尻(点 2)から高水敷の縁まで
        ax.axvspan(PTS[sec][0][3] - PTS[sec][0][1], 0.0, facecolor="none", edgecolor=C_FOREST, hatch="||", lw=0,
                   alpha=0.35)
    ax.vlines(m["y"], m["umin"], m["umax"], color="#9a9a9a", lw=1.0)
    ax.plot(m["y"], m["u"], "o", color=C_MEAS, ms=4, label=L("計測(水深平均。縦線は点の値の範囲)",
                                                            "measured (depth mean; bars = range of points)"))
    for case, col, ls in cases:
        if not finished(case):
            continue
        s = model_section(case, sec)
        wet = s["h"] > H_DRY
        ax.plot(s["y"][wet], s["u"][wet], color=col, ls=ls, lw=1.1, label=CASE_NAME[case])
    ax.set_xlim(m["yl"] - 0.1, m["yr"] + 0.1)
    ax.grid(lw=0.3, color="#e0e0e0")


def fig_profiles():
    fig, axs = plt.subplots(2, 1, figsize=(7.0, 5.4), sharex=True)
    for ax, sec in zip(axs, ("A", "B")):
        draw_profile(ax, sec, (("veg", C_VEG, "-"), ("noveg", C_NOVEG, "--")))
        ax.set_ylim(0, 0.45)
        ax.set_ylabel(L("水深平均の流速 u (m/s)", "depth-mean velocity u (m/s)"))
        ax.text(0.01, 0.95, L(f"断面 {sec}", f"section {sec}") + L("(林の 20 m 上流)" if sec == "A" else
                                                                   "(林の上流の端から 40 m)",
                                                                   " (20 m upstream of the forest)" if sec == "A"
                                                                   else " (40 m into the forest)"),
                transform=ax.transAxes, va="top", fontsize=8.5)
        # 区分の名前は縁(y = 0)の両脇の下端に置く(断面 B の林の中の計測点は下端に近いので、領域の中央は避ける)
        ax.text(-0.12, 0.012, L("← 高水敷", "← floodplain"), fontsize=7.5, ha="right")
        ax.text(0.12, 0.012, L("主流路 →", "main channel →"), fontsize=7.5, ha="left")
    axs[0].legend(loc="upper right", fontsize=7, frameon=False)
    axs[1].set_xlabel(L("計測の y (m。高水敷の縁から主流路の向き。左が左岸)",
                        "measurement y (m, from the floodplain edge towards the main channel; left bank on the left)"))
    fig.tight_layout()
    savefig(fig, "profiles.svg")


def speed(case):
    h = read_bil(case, "H9998")
    v = np.hypot(read_bil(case, "u9998"), read_bil(case, "v9998"))
    return np.where(h > H_DRY, v, np.nan)


def fig_map():
    cases = ["veg", "noveg"]
    if not all(finished(c) for c in cases):
        return
    nx, ny, dx, _ = grid("veg")
    ext = (mi.X_WEST, mi.X_WEST + nx * dx, mi.Y_SOUTH, mi.Y_SOUTH + ny * dx)
    sp = {c: speed(c) for c in cases}
    fig, axs = plt.subplots(3, 1, figsize=(7.4, 6.6), sharex=True, layout="constrained")
    for ax, case in zip(axs[:2], cases):
        ax.set_facecolor("#cfcfcf")
        im = ax.imshow(sp[case], origin="lower", extent=ext, cmap="Blues", vmin=0.0, vmax=0.45,
                       interpolation="nearest")
        draw_plan(ax, fill=False, labels=False)
        ax.set_title(L(f"流速の大きさ: {CASE_NAME[case]}", f"speed: {CASE_NAME[case]}"), fontsize=8.5)
    fig.colorbar(im, ax=axs[:2].tolist(), shrink=0.8, label=L("流速の大きさ (m/s)", "speed (m/s)"))
    ax = axs[2]
    ax.set_facecolor("#cfcfcf")
    im = ax.imshow(sp["veg"] - sp["noveg"], origin="lower", extent=ext, cmap="RdBu_r",
                   norm=TwoSlopeNorm(0.0, -0.2, 0.2), interpolation="nearest")
    draw_plan(ax, fill=False, labels=False)
    ax.set_title(L("樹林あり − 樹林なし", "forest - no forest"), fontsize=8.5)
    fig.colorbar(im, ax=ax, shrink=0.8, label=L("差 (m/s)", "difference (m/s)"))
    for ax in axs:
        ax.set_xlim(20.0, mi.X_END)
        ax.set_ylim(mi.Y_SOUTH, mi.Y_NORTH)
        ax.set_aspect(3.0)
        ax.set_ylabel("Y (m)")
    axs[2].set_xlabel(L("実験の x (m。横の縮尺は 3 倍。上が左岸)", "experiment x (m; transverse scale x3; left bank at "
                                                              "the top)"))
    fig.suptitle(L(f"計算の終わり({mi.TT:g} 分)の流速の大きさ(灰色は乾いたセル)",
                   f"speed at the end of the run ({mi.TT:g} min; grey = dry cells)"), fontsize=9)
    savefig(fig, "map.webp")


def fig_sens():
    """感度の 3 組(列)。上から断面 A の流速、断面 B の流速、主流路の中央の水位"""
    fig, axs = plt.subplots(3, len(SENS_SETS), figsize=(10.5, 8.0))
    for c, (title, cases) in enumerate(SENS_SETS):
        lines = [("veg", C_VEG, "-")]
        k = 0
        for case in cases:
            if case == "noveg":
                lines.append((case, C_NOVEG, "--"))
            else:
                lines.append((case, C_SENS[k], "-"))
                k += 1
        for r, sec in enumerate(("A", "B")):
            ax = axs[r, c]
            draw_profile(ax, sec, lines)
            ax.set_ylim(0, 0.5)                         # 凡例を左上の流速の線の上に置くため 0.5 まで
            ax.set_title(L(f"{title}: 断面 {sec} の流速", f"{title}: velocity at section {sec}"), fontsize=8.5)
            ax.set_xlabel(L("計測の y (m)", "measurement y (m)"))
        axs[0, c].legend(loc="upper left", fontsize=6.5, frameon=False)
        ax = axs[2, c]
        ax.axvspan(*mi.X_VEG, color=C_FP_BG, lw=0)
        for case, col, ls in lines:
            if finished(case):
                ax.plot(*axis_levels(case), color=col, ls=ls, lw=1.0)
        ax.plot([hyd(s, "x_m") for s in SENSORS], [hyd(s, "wl_m") for s in SENSORS], "o", color=C_MEAS, ms=4)
        ax.set_xlim(0, mi.X_END)
        ax.set_ylim(99.17, 99.245)
        ax.grid(lw=0.3, color="#e0e0e0")
        ax.set_xlabel(L("実験の x (m)", "experiment x (m)"))
        ax.set_title(L(f"{title}: 主流路の中央の水位", f"{title}: level along the axis"), fontsize=8.5)
    for r in range(2):
        axs[r, 0].set_ylabel(L("水深平均の流速 u (m/s)", "depth-mean velocity u (m/s)"))
    axs[2, 0].set_ylabel(L("水位 (標高 m)", "water level (elevation m)"))
    fig.tight_layout()
    savefig(fig, "sens.svg")


# ---------------------------------------------------------------- 数表
def share(d):
    return d["Qfp"] / d["Q"]


def tables():
    print(f"Water levels (El. m; model = mean of the last {mi.AVG:g} min at the main channel axis). "
          "A and B measured values are interpolated by the authors")
    cases = [c for c in ("veg", "noveg") if finished(c)]
    print("| section | x (m) | measured | " + " | ".join(cases) + " | " + " | ".join(f"{c} - meas (mm)"
                                                                               for c in cases) + " |")
    print("|---|---|---|" + "---|" * (2 * len(cases)))
    for s in SECTIONS:
        x, wl = hyd(s, "x_m"), hyd(s, "wl_m")
        e = [level(c, s + "_mc") if s in SENSORS else axis_level_at(c, x) for c in cases]
        print(f"| {s} | {x:g} | {wl:.3f} | " + " | ".join(f"{v:.4f}" for v in e) + " | "
              + " | ".join(f"{1000 * (v - wl):+.1f}" for v in e) + " |")
    print()
    print("Falls of the water level between the sensors (mm)")
    print("| reach | measured | " + " | ".join(cases) + " |")
    print("|---|---|" + "---|" * len(cases))
    for a, b in (("C1", "C2"), ("C2", "C3"), ("C3", "C4"), ("C1", "C4")):
        meas = 1000 * (hyd(a, "wl_m") - hyd(b, "wl_m"))
        print(f"| {a}-{b} | {meas:.1f} | " + " | ".join(f"{1000 * (level(c, a + '_mc') - level(c, b + '_mc')):.1f}"
                                                         for c in cases) + " |")
    print()
    print("Discharge split (FP = floodplain, y < 0; MC = main channel). Measured: mid-section integration of the "
          "depth-mean velocities; model: cells of the section column, flux line for Q")
    print("| section | source | Q (m3/s) | FP share | U_FP (m/s) | U_MC (m/s) |")
    print("|---|---|---|---|---|---|")
    for sec in ("A", "B"):
        m = MEAS[sec]
        print(f"| {sec} | measured | {m['Q']:.3f} (ADCP {mi.Q}) | {share(m):.3f} | {m['Qfp'] / m['Afp']:.3f} | "
              f"{(m['Q'] - m['Qfp']) / m['Amc']:.3f} |")
        print(f"| {sec} | authors' table | - | - | {hyd(sec, 'Ufp_ms'):.2f} | {hyd(sec, 'Umc_ms'):.2f} |")
        for c in cases:
            s = model_section(c, sec)
            print(f"| {sec} | {c} | {s['flux']:.3f} | {share(s):.3f} | {s['Qfp'] / s['Afp']:.3f} | "
                  f"{(s['Q'] - s['Qfp']) / s['Amc']:.3f} |")
    print()
    print("Depth-mean velocity at the measured verticals: RMSE and bias (model - measured, m/s)")
    print("| section | case | FP RMSE | FP bias | MC RMSE | MC bias |")
    print("|---|---|---|---|---|---|")
    for sec in ("A", "B"):
        for c in cases:
            print(f"| {sec} | {c} | " + " | ".join(f"{v:+.3f}" if k % 2 else f"{v:.3f}"
                                                   for k, v in enumerate(errors(c, sec))) + " |")
    print()
    print("Sensitivity: fall C1-C4 (measured %.1f mm), FP share at A (measured %.3f) and B (measured %.3f), "
          "U_FP at B (measured %.3f m/s), RMSE at A (main channel) and B, and steadiness (largest change of the level and u between the "
          "last two %g-min windows, largest std of u in the last window)"
          % (1000 * (hyd("C1", "wl_m") - hyd("C4", "wl_m")), share(MEAS["A"]), share(MEAS["B"]),
             MEAS["B"]["Qfp"] / MEAS["B"]["Afp"], mi.AVG))
    print("| case | fall (mm) | C4 - meas (mm) | share A | share B | U_FP B | RMSE A MC | RMSE B FP | RMSE B MC | "
          "d level (mm) | d u (m/s) | std u (m/s) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for c in ["veg", "noveg"] + mi.SENS:
        if not finished(c):
            continue
        m = load(c)
        sa, sb = model_section(c, "A"), model_section(c, "B")
        err, err_a = errors(c, "B"), errors(c, "A")
        fall = 1000 * (level(c, "C1_mc") - level(c, "C4_mc"))
        print(f"| {c} | {fall:.1f} | {1000 * (level(c, 'C4_mc') - hyd('C4', 'wl_m')):+.1f} | {share(sa):.3f} | "
              f"{share(sb):.3f} | {sb['Qfp'] / sb['Afp']:.3f} | {err_a[2]:.3f} | {err[0]:.3f} | {err[2]:.3f} | "
              f"{1000 * np.abs(m['e'] - m['e1']).max():.2f} | {np.abs(m['u'] - m['u1']).max():.4f} | "
              f"{m['ustd'].max():.4f} |")


def main():
    fig_setup()
    fig_levels()
    fig_profiles()
    fig_map()
    fig_sens()
    tables()


if __name__ == "__main__":
    main()
