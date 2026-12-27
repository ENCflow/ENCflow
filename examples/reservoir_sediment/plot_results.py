#!/usr/bin/env python3
"""reservoir_sediment の図と数表(事前に make run で全ケースを計算しておく。計算結果のないケースは飛ばす)。

入口(README.md。ほかに profile.png と flush_series.png も載せる):
  figs/setup.png       谷とダムの地形、初めの池(入力だけ。計算結果を使わない)
堆砂(sedimentation.md):
  figs/profile.png     基本ケースの縦断(1・5・10・15・20 年)と、デルタの上面・前面の勾配の観測の範囲・理論値
  figs/plan.png        20 年後の堆積の厚さ(基本・運用水位を下げた池・細粒分の多い流入)
  figs/storage.png     貯水容量と堆砂量の推移、デルタの肩の位置(基本・運用水位・細粒分・格子 10 m)
  figs/trap.png        濁りの捕捉率(沈降速度 3 通り)と沈降の理論
  figs/grid.png        格子 20 m と 10 m の 5 年後の縦断
排砂(flushing.md):
  figs/flush_series.png  排砂の時系列(池の水位・ダムの下流の流量・池の堆砂量)
  figs/flush_profile.png 排砂の前後の縦断(全開・半開・閉じたまま・小さな出水)
  figs/flush_plan.png    排砂でできた水路(地盤の変化の平面と横断。基本の池と広い池)
  figs/annual.png        毎年の排砂を続けたときの貯水容量と、年の終わりの堆積(常時満水位の上と下。排砂なしと比べる)
数表(標準出力): 各ケースの指標。sedimentation.md・flushing.md の表と、README.md の要約の値はここから写す。
引数 en で英語ラベル版を en/figs/ に描く(データと描画処理は共通)。
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, ListedColormap

import make_init as M

EN = "en" in sys.argv[1:]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
os.makedirs(FIGDIR, exist_ok=True)

LAMBDA = 0.4                  # 堆積の空隙率(param.txt の fluv_porosity)
CSTAR = 1.0 - LAMBDA
SGRAV = 1.65                  # 水中比重
GRAV = 9.8
RN = 0.035                    # マニングの粗度
D50 = 0.01                    # 掃流砂の粒径
TAUSC = 0.047
TERRAIN = ListedColormap(plt.get_cmap("gist_earth")(np.linspace(0.35, 0.95, 256)))
COL = {"base": "#1f5f8b", "lowwl": "#c0392b", "fines": "#7d5fa6", "g10": "#2e8b57",
       "flush": "#1f5f8b", "partial": "#e08e0b", "noflush": "#7f7f7f", "q50": "#2e8b57", "wideflush": "#c0392b",
       "orig": "#5b3a1a", "water": "#4a7fb5", "obs": "#d9b38c"}
LAB = {
    "base": ("基本(常時満水位 130 m)", "base (normal water level 130 m)"),
    "lowwl": ("運用水位 122 m", "operating level 122 m"),
    "fines": ("細粒分の多い流入", "fines-rich inflow"),
    "g10": ("格子 10 m", "10 m grid"),
    "flush": ("全開(敷高 100 m)", "full drawdown (sill 100 m)"),
    "partial": ("半開(敷高 115 m)", "partial drawdown (sill 115 m)"),
    "noflush": ("閉じたまま", "gate closed"),
    "q50": ("全開・出水 50 m³/s", "full drawdown, 50 m³/s"),
    "wideflush": ("広い池・全開", "wide reservoir, full drawdown"),
}


def lab(n):
    return T(*LAB[n]) if n in LAB else n


# ---------------------------------------------------------------- 結果の読み込み
class Case:
    """1 ケースの結果(分布は bil、時系列は計測点・流量測線の CSV)。"""

    def __init__(self, name):
        self.name = name
        self.c = M.CASES[name]
        self.geom = self.c["geom"]
        self.g = M.GEOMS[self.geom]
        self.nx, self.ny, self.xc, self.yc = M.grid(self.g)
        self.dx = self.g["dx"]
        self.area = self.dx * self.dx
        self.nwl = self.g["nwl"]
        self.rdir = f"result_{name}"
        self.ok = os.path.exists(f"{self.rdir}/Z9998.bil")
        self.up = self.xc < M.X_DAM0                     # ダムより上流の列
        self.down = self.xc > M.X_DAM1                   # ダムより下流の列
        self.floor = np.abs(self.yc) <= self.g["wf"]     # 谷底の行
        z0 = np.loadtxt(f"data_{self.geom}/z.txt")
        self.z0 = z0
        self.pool = (z0 < self.nwl) & self.up[None, :]   # 初めの池(常時満水位より低いダムの上流のセル)

    def bil(self, key):
        return np.fromfile(f"{self.rdir}/{key}.bil", dtype="<f4").reshape(self.ny, self.nx).astype(float)

    def has(self, key, k):
        return os.path.exists(f"{self.rdir}/{key}{k:04d}.bil")

    def frame(self, key, k):
        return self.bil(f"{key}{k:04d}")

    def frames(self, key="Z"):
        k = 0
        out = []
        while self.has(key, k):
            out.append(k)
            k += 1
        return out

    def csv(self, kind, n):
        """計測点(probe)・流量測線(flux)の CSV。列は (時間 h, …)。"""
        sub = {"probe": "probes", "flux": "fluxes"}[kind]
        return np.loadtxt(f"{self.rdir}/{sub}/{kind}{n:04d}.csv", delimiter=",", comments="#")

    # ------------------------------------------------ 体積
    def capacity(self, z):
        """貯水容量(常時満水位より下の、ダムより上流の空間)(m³)。"""
        return float(np.clip(self.nwl - z, 0.0, None)[:, self.up].sum() * self.area)

    def deposit(self, z, where="res"):
        """堆積の体積(かさ。m³)。res: 初めの池、upriver: 池より上流の河道、down: ダムより下流。"""
        d = z - self.z0
        if where == "res":
            m = self.pool
        elif where == "upriver":
            m = (~self.pool) & self.up[None, :]
        else:
            m = np.broadcast_to(self.down[None, :], d.shape)
        return float(d[m].sum() * self.area)

    def profile(self, z, kind="mean"):
        """谷底の縦断(列ごとの谷底の行の平均または最低の地盤高)。"""
        zf = z[self.floor, :]
        return zf.mean(axis=0) if kind == "mean" else zf.min(axis=0)


def morph_years(c, k):
    """出力番号 k の地形の時間(年)。"""
    dtf = float(dict(_param_lines(c)).get("dt_file", 8640))
    morfac = float(dict(_param_lines(c)).get("morfac", 100.0))
    return k * dtf * morfac / (M.YEAR_H * 3600 * 100.0)


def _param_lines(c):
    p = "param.txt" if c.name == "base" else f"param_{c.name}.txt"
    out = []
    for line in open(p, encoding="utf-8"):
        s = line.split("!", 1)[0]
        if "=" in s:
            k, v = s.split("=", 1)
            out.append((k.strip(), v.strip()))
    return out


# ---------------------------------------------------------------- デルタの指標
def delta_metrics(c, z, nwl=None):
    """谷底の平均の縦断から、デルタの前縁(最も大きく落ちる所)・肩(前面の上端)の位置と高さ、上面と前面の勾配を求める。
    前面の勾配は、前面の落差 H の 10 %〜90 % の区間の平均(格子 20 m では前面が 1〜3 セルにしかならない)。"""
    p = c.profile(z)
    p0 = c.profile(c.z0)
    x = c.xc
    d = p - p0
    iu = np.where(c.up)[0][:-1]                     # ダムの直上流の列は除く
    dep = iu[d[iu] > 0.2]
    if len(dep) == 0:
        return None
    i_up = dep[0]
    drop = p[iu[:-1]] - p[iu[1:]]
    ifr = iu[int(np.argmax(drop))]                   # 前縁(隣の列との落差が最大の所)
    z_top = p[max(i_up, ifr - 3):ifr + 1].max()
    z_bot = p[ifr + 1:ifr + 8].min()
    H = z_top - z_bot
    if H < 1.0:
        return dict(i_up=i_up, x_up=x[i_up], x_brink=np.nan, z_brink=np.nan, s_top=np.nan, s_fore=np.nan, H=H)
    def cross(level):                                # 前縁のまわりで縦断が level を下に切る x
        for i in range(max(i_up, ifr - 4), min(ifr + 8, len(p) - 1)):
            if p[i] >= level > p[i + 1]:
                return x[i] + (p[i] - level) / (p[i] - p[i + 1]) * (x[i + 1] - x[i])
        return np.nan
    xa, xb = cross(z_top - 0.1 * H), cross(z_bot + 0.1 * H)
    s_fore = 0.8 * H / (xb - xa) if np.isfinite(xa) and np.isfinite(xb) and xb > xa else np.nan
    ib = int(np.argmin(np.abs(x - xa))) if np.isfinite(xa) else ifr
    seg = slice(i_up + 2, max(i_up + 4, ib - 5))
    s_top = -np.polyfit(x[seg], p[seg], 1)[0] if ib - 5 > i_up + 4 else np.nan
    return dict(i_up=i_up, x_up=x[i_up], i_brink=ib, x_brink=xa, z_brink=z_top, x_toe=xb, z_toe=z_bot, H=H,
                s_top=s_top, s_fore=s_fore)


def eq_slope(q_total, qb_total, width):
    """等流と MPM で、幅 width の河道が掃流砂 qb_total を運ぶ平衡勾配(上面の勾配の理論値)。"""
    qb1 = qb_total / width / np.sqrt(SGRAV * GRAV * D50 ** 3)
    taus = TAUSC + (qb1 / 8.0) ** (2.0 / 3.0)
    q = q_total / width
    # h S = taus s d、h = (n q / sqrt(S))^(3/5) → (n q)^(3/5) S^(7/10) = taus s d
    return (taus * SGRAV * D50 / (RN * q) ** 0.6) ** (1.0 / 0.7)


# ---------------------------------------------------------------- 数表
def report_sed(cases):
    print("== Sedimentation (20 years; volumes are bulk, m³)")
    for n in ("base", "lowwl", "fines", "g10", "wide"):
        c = cases.get(n)
        if not c or len(c.frames("Z")) < 2:
            continue
        z0 = c.z0
        cap0 = c.capacity(z0)
        ks = c.frames("Z")
        print(f"-- {n}: initial capacity {cap0:,.0f} m³ (normal water level {c.nwl:g} m)")
        for k in ks[1:]:
            z = c.frame("Z", k)
            yr = morph_years(c, k)
            m = delta_metrics(c, z)
            cap = c.capacity(z)
            line = (f"   {yr:5.1f} yr: capacity {cap:,.0f} ({cap / cap0 * 100:5.1f} %), deposit in the reservoir {c.deposit(z):,.0f}, "
                    f"river upstream {c.deposit(z, 'upriver'):,.0f}, downstream {c.deposit(z, 'down'):,.0f}")
            if m and np.isfinite(m.get("x_brink", np.nan)):
                line += (f", shoulder x = {m['x_brink']:.0f} m ({M.X_DAM0 - m['x_brink']:.0f} m to the dam) height {m['z_brink']:.2f} m, "
                         f"topset slope {m['s_top']:.5f} ({m['s_top'] / M.S0:.2f} S0), foreset {m['s_fore']:.4f} (1/{1 / m['s_fore']:.0f})")
            print(line)


def report_te(cases):
    print("== Trap efficiency of the turbidity (24-36 h; solid volume)")
    for n in ("te1", "te3", "te8"):
        c = cases.get(n)
        if not c or not c.ok:
            continue
        wf = float(dict(_param_lines(c))["susp_wf"])
        za, zb = c.frame("Z", 12), c.frame("Z", 18)
        ha, hb = c.frame("Hs", 12), c.frame("Hs", 18)
        up = np.broadcast_to(c.up[None, :], za.shape)
        dep = CSTAR * (zb - za)[up].sum() * c.area
        dst = (hb - ha)[up].sum() * c.area
        inflow = M.Q_BASE * M.CS_BASE * 43200.0
        te = dep / inflow                                       # te_values と同じ数え方(河床に積もった量)
        apool, epool = pool_area(c, c.frame("E", 18), zb)
        anwl = float(c.pool.sum() * c.area)
        th = 1 - np.exp(-wf * apool / M.Q_BASE)
        th0 = 1 - np.exp(-wf * anwl / M.Q_BASE)
        print(f"   {n}: w_f = {wf:g} m/s, trap efficiency {te:.3f} (with the change of the turbidity left in the water {(dep + dst) / inflow:.3f}), theory (area at the flood pool level {epool:.2f} m, {apool:,.0f} m²) {th:.3f}, "
              f"(area at the normal water level {anwl:,.0f} m²) {th0:.3f}")



# ---------------------------------------------------------------- 図
def hillshade(z, dx):
    return LightSource(azdeg=315, altdeg=45).hillshade(z, vert_exag=1.0, dx=dx, dy=dx)


def ext_of(c):
    return [0, M.LX, -c.g["ymax"], c.g["ymax"]]


def fig_setup():
    c = Case("base")
    z = c.z0
    fig = plt.figure(figsize=(12.0, 7.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.15], hspace=0.32)
    ax = fig.add_subplot(gs[0])
    ax.imshow(hillshade(z, c.dx), cmap="gray", extent=ext_of(c), vmin=0, vmax=1, aspect="auto")
    ax.imshow(np.ma.masked_where(~c.pool, c.nwl - z), cmap="Blues", extent=ext_of(c), alpha=0.75, aspect="auto",
              vmin=0, vmax=32)
    x, y = np.meshgrid(c.xc, c.yc)
    cs = ax.contour(x, y, z, levels=np.arange(100, 200, 10), colors="k", linewidths=0.35, alpha=0.6)
    ax.clabel(cs, levels=np.arange(100, 200, 20), fontsize=7, fmt="%d m")
    ax.axvspan(M.X_DAM0, M.X_DAM1, color=COL["orig"], alpha=0.8)
    ax.plot([M.X_DAM1 + 25] * 2, M.GATE, color="#e08e0b", lw=4, solid_capstyle="butt")
    ax.plot([M.X_DAM1 + 25] * 2, M.SPILL, color="#c0392b", lw=4, solid_capstyle="butt")
    ax.annotate(T("排砂ゲート(幅 40 m)", "flushing gate (40 m wide)"), xy=(M.X_DAM1 + 30, sum(M.GATE) / 2),
                xytext=(M.X_DAM1 + 250, -60), color="#e08e0b", fontsize=8, arrowprops=dict(arrowstyle="-", color="#e08e0b"))
    ax.annotate(T("越流部(幅 60 m)", "spillway (60 m wide)"), xy=(M.X_DAM1 + 30, sum(M.SPILL) / 2),
                xytext=(M.X_DAM1 + 250, 110), color="#c0392b", fontsize=8, arrowprops=dict(arrowstyle="-", color="#c0392b"))
    ax.annotate(T("流入 200 m³/s\n砂礫 0.2 m³/s・シルト 0.1 m³/s", "inflow 200 m³/s\ngravel 0.2 m³/s, silt 0.1 m³/s"),
                xy=(30, 0), xytext=(150, 120), fontsize=8, arrowprops=dict(arrowstyle="->"))
    ax.set_xlim(0, M.LX)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(T("(a) 谷とダム(青: 常時満水位 130 m の池。水深 0〜30 m)",
                   "(a) valley and dam (blue: reservoir at the normal water level 130 m, depth 0-30 m)"), loc="left")
    ax = fig.add_subplot(gs[1])
    p0 = c.profile(z)
    x = c.xc
    ax.fill_between(x, 90, p0, color="#d9c2a3")
    ax.plot(x, p0, color=COL["orig"], lw=1.4, label=T("元の河床(谷の中心)", "original bed (valley axis)"))
    ax.fill([M.X_DAM0, M.X_DAM0, M.X_DAM1, M.X_DAM1], [90, M.CREST, M.CREST, 90], color=COL["orig"])
    up = x < M.X_DAM0
    ax.fill_between(x[up], p0[up], np.maximum(p0[up], M.NWL), color=COL["water"], alpha=0.35)
    ax.axhline(M.NWL, color=COL["water"], lw=1.0, ls="--")
    ax.text(200, M.NWL + 0.8, T("常時満水位 130 m(越流部の天端)", "normal water level 130 m (spillway crest)"),
            color=COL["water"], fontsize=8)
    ax.axhline(122.0, color=COL["lowwl"], lw=0.8, ls=":")
    ax.text(200, 122.8, T("運用水位を下げた池 122 m", "lowered operating level 122 m"), color=COL["lowwl"], fontsize=8)
    ax.text(M.X_DAM1 + 20, M.CREST - 2, T("天端 136 m\nゲートの敷高 100 m", "crest 136 m\ngate sill 100 m"),
            fontsize=8)
    ax.set_xlim(0, M.LX)
    ax.set_ylim(90, 155)
    ax.set_xlabel(T("x (m)(ダムは x = 4960〜5000 m)", "x (m) (dam at x = 4960-5000 m)"))
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.set_title(T("(b) 縦断(元の河床勾配 1/100。池の長さ 3 km、貯水容量 750 万 m³)",
                   "(b) longitudinal profile (original slope 1/100; reservoir 3 km long, capacity 7.5 million m³)"),
                 loc="left")
    ax.legend(loc="lower left", fontsize=8)
    fig.savefig(f"{FIGDIR}/setup.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def fig_profile(cases):
    c = cases["base"]
    if not c.ok:
        return
    fig, axs = plt.subplots(2, 1, figsize=(12.0, 8.4), gridspec_kw=dict(height_ratios=[1.3, 1.0], hspace=0.3))
    ax = axs[0]
    x = c.xc
    p0 = c.profile(c.z0)
    ax.fill_between(x, 90, p0, color="#e8dccb")
    ax.plot(x, p0, color=COL["orig"], lw=1.0, label=T("元の河床", "original bed"))
    ax.fill([M.X_DAM0, M.X_DAM0, M.X_DAM1, M.X_DAM1], [90, M.CREST, M.CREST, 90], color=COL["orig"])
    cmap = plt.get_cmap("viridis")
    years = [1, 5, 10, 15, 20]
    for n, yr in enumerate(years):
        k = int(round(yr))
        if not c.has("Z", k):
            continue
        z = c.frame("Z", k)
        ax.plot(x, c.profile(z), color=cmap(n / (len(years) - 1) * 0.85), lw=1.5,
                label=T(f"{yr} 年後", f"after {yr} yr"))
    ax.axhline(M.NWL, color=COL["water"], lw=0.8, ls="--")
    ax.set_xlim(500, 5600)
    ax.set_ylim(95, 150)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("谷底の平均の地盤高 (m)", "mean elevation of the valley floor (m)"))
    ax.set_title(T("(a) 基本ケースの縦断(谷底 140 m の平均)", "(a) longitudinal profiles of the base case (mean over the 140 m floor)"),
                 loc="left")
    ax.legend(loc="upper right", fontsize=8, ncol=2)
    # (b) 20 年後の上面・前面の勾配と観測の範囲
    ax = axs[1]
    z = c.frame("Z", 20) if c.has("Z", 20) else c.bil("Z9998")
    p = c.profile(z)
    m = delta_metrics(c, z)
    ax.plot(x, p0, color=COL["orig"], lw=1.0)
    ax.plot(x, p, color=COL["base"], lw=1.8, label=T("20 年後", "after 20 yr"))
    if m and np.isfinite(m.get("x_brink", np.nan)):
        xb, zb = m["x_brink"], m["z_brink"]
        xx = np.array([m["x_up"], xb])
        for frac, ls in ((0.25, ":"), (2.0 / 3.0, ":")):
            ax.plot(xx, zb + frac * M.S0 * (xb - xx), color="#b07a3c", lw=1.0, ls=ls)
        ax.fill_between(xx, zb + 0.25 * M.S0 * (xb - xx), zb + (2 / 3) * M.S0 * (xb - xx), color=COL["obs"], alpha=0.4,
                        label=T("観測の範囲(上面: 元の勾配の 1/4〜2/3)", "observed range (topset: 1/4-2/3 of the original slope)"))
        st = eq_slope(M.Q_BASE, M.QB_BASE, 140.0)
        ax.plot(xx, zb + st * (xb - xx), color="k", lw=1.0, ls="--",
                label=T(f"平衡勾配の理論値(等流・MPM、幅 140 m){st:.4f}", f"equilibrium slope (normal flow, MPM, width 140 m) {st:.4f}"))
        xf = np.array([xb, xb + 400])
        ax.fill_between(xf, zb - xf * 0 - (xf - xb) / 40, zb - (xf - xb) / 10, color="#9ec3e6", alpha=0.5,
                        label=T("観測の範囲(前面: 1/10〜1/40)", "observed range (foreset: 1/10-1/40)"))
        ax.plot([xb], [zb], "o", color="k", ms=4)
        ax.annotate(T(f"肩 {zb:.1f} m\n上面 {m['s_top']:.4f}({m['s_top'] / M.S0:.2f} S0)\n前面 1/{1 / m['s_fore']:.0f}",
                      f"shoulder {zb:.1f} m\ntopset {m['s_top']:.4f} ({m['s_top'] / M.S0:.2f} S0)\nforeset 1/{1 / m['s_fore']:.0f}"),
                    xy=(xb, zb), xytext=(xb - 1700, zb - 22), fontsize=8, arrowprops=dict(arrowstyle="->"))
    ax.axhline(M.NWL, color=COL["water"], lw=0.8, ls="--")
    ax.set_xlim(500, 5600)
    ax.set_ylim(95, 150)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.set_title(T("(b) 20 年後のデルタの形と観測の範囲(末次 2022)・理論値", "(b) delta after 20 yr, observed ranges (Suetsugi 2022) and theory"),
                 loc="left")
    ax.legend(loc="upper right", fontsize=7.5)
    fig.savefig(f"{FIGDIR}/profile.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def fig_plan(cases):
    names = [n for n in ("base", "lowwl", "fines") if cases[n].ok]
    if not names:
        return
    fig, axs = plt.subplots(len(names), 1, figsize=(12.0, 2.5 * len(names) + 1.0), squeeze=False,
                            gridspec_kw=dict(hspace=0.5))
    for ax, n in zip(axs[:, 0], names):
        c = cases[n]
        z = c.frame("Z", 20) if c.has("Z", 20) else c.bil("Z9998")
        d = np.ma.masked_where(np.abs(z - c.z0) < 0.05, z - c.z0)
        ax.imshow(hillshade(z, c.dx), cmap="gray", extent=ext_of(c), vmin=0, vmax=1, aspect="auto")
        im = ax.imshow(d, cmap="YlOrBr", extent=ext_of(c), vmin=0, vmax=25, aspect="auto", alpha=0.9)
        ax.axvspan(M.X_DAM0, M.X_DAM1, color=COL["orig"], alpha=0.8)
        ax.set_xlim(1000, 5600)
        ax.set_title(T(f"{lab(n)}: 20 年後の堆積の厚さ", f"{lab(n)}: deposit thickness after 20 yr"), loc="left", fontsize=10)
        ax.set_ylabel("y (m)")
    axs[-1, 0].set_xlabel("x (m)")
    fig.colorbar(im, ax=axs[:, 0], shrink=0.8, label=T("堆積の厚さ (m)", "deposit thickness (m)"))
    fig.savefig(f"{FIGDIR}/plan.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def yearly(c, nmax=20):
    """1 年ごとの (年, 容量, 池の堆積, 肩の x)。"""
    out = []
    for k in c.frames("Z"):
        yr = morph_years(c, k)
        if yr > nmax + 1e-6:
            break
        z = c.frame("Z", k)
        m = delta_metrics(c, z) if k > 0 else None
        xb = m["x_brink"] if (m and np.isfinite(m.get("x_brink", np.nan))) else np.nan
        out.append((yr, c.capacity(z), c.deposit(z) + c.deposit(z, "upriver"), xb))
    return np.array(out)


def fig_storage(cases):
    names = [n for n in ("base", "lowwl", "fines", "g10") if cases[n].ok]
    if not names:
        return
    fig, axs = plt.subplots(1, 3, figsize=(13.0, 4.2), gridspec_kw=dict(wspace=0.3))
    for n in names:
        c = cases[n]
        a = yearly(c)
        cap0 = a[0, 1]
        axs[0].plot(a[:, 0], a[:, 1] / 1e6, "-o", ms=3, color=COL[n], label=lab(n))
        axs[1].plot(a[:, 0], (M.X_DAM0 - a[:, 3]) / 1000, "-o", ms=3, color=COL[n], label=lab(n))
        sup = (M.QB_BASE + M.Q_BASE * M.CS_BASE) * a[:, 0] * M.YEAR_H * 3600 * 100 / CSTAR
        if n == "fines":
            sup = (0.05 + M.Q_BASE * 0.00125) * a[:, 0] * M.YEAR_H * 3600 * 100 / CSTAR
        with np.errstate(invalid="ignore", divide="ignore"):
            axs[2].plot(a[1:, 0], a[1:, 2] / sup[1:], "-o", ms=3, color=COL[n], label=lab(n))
    axs[0].set_xlabel(T("年", "years"))
    axs[0].set_ylabel(T("貯水容量(常時満水位より下)(百万 m³)", "capacity below the normal water level (million m³)"))
    axs[0].set_title(T("(a) 貯水容量", "(a) storage capacity"), loc="left")
    axs[1].set_xlabel(T("年", "years"))
    axs[1].set_ylabel(T("デルタの肩からダムまで (km)", "distance from the delta shoulder to the dam (km)"))
    axs[1].set_title(T("(b) デルタの肩の位置", "(b) position of the delta shoulder"), loc="left")
    axs[2].set_xlabel(T("年", "years"))
    axs[2].set_ylabel(T("ダムの上流にたまった割合(かさ / 供給)", "fraction retained upstream of the dam (bulk / supply)"))
    axs[2].set_title(T("(c) 捕捉率(累積)", "(c) trap efficiency (cumulative)"), loc="left")
    axs[0].set_ylim(-0.3, 9.6)   # 上に凡例の場所を空ける(線に重ねない)
    axs[1].set_ylim(0, 3.7)
    axs[2].set_ylim(0, 1.05)
    for ax, loc in zip(axs, ("upper right", "upper right", "lower left")):
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc=loc)
    fig.savefig(f"{FIGDIR}/storage.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def pool_area(c, e, z):
    """出水のときの池の水面の面積: ダムの直上流の水位より低い地盤の、ダムより上流のセル(水深 0.3 m 以上)。"""
    i = int(np.argmin(np.abs(c.xc - (M.X_DAM0 - 0.5 * c.dx))))
    epool = float(np.median(e[c.floor, i]))
    m = (z < epool) & ((e - z) > 0.3) & c.up[None, :]
    return float(m.sum() * c.area), epool


def te_values(cases):
    """濁りの捕捉率: 後半の 12 時間に、ダムより上流の河床に積もった量 / 流入。
    水中に残る濁りの増減は数えない(ダムの手前の流れの遅い所で、36 時間たってもゆっくり減り続けるため)。"""
    out = []
    for n in ("te1", "te3", "te8"):
        c = cases[n]
        if not c.ok:
            continue
        wf = float(dict(_param_lines(c))["susp_wf"])
        za, zb = c.frame("Z", 12), c.frame("Z", 18)
        up = np.broadcast_to(c.up[None, :], za.shape)
        te = CSTAR * (zb - za)[up].sum() * c.area / (M.Q_BASE * M.CS_BASE * 43200.0)
        apool, _ = pool_area(c, c.frame("E", 18), zb)
        out.append((n, wf, te, apool))
    return out


def fig_trap(cases):
    vals = te_values(cases)
    if not vals:
        return
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    apool = np.mean([v[3] for v in vals])
    wf = np.logspace(-5, -2.5, 200)
    ax.semilogx(wf, 1 - np.exp(-wf * apool / M.Q_BASE), "k-", lw=1.2,
                label=T(f"沈降の理論 1 − exp(−w_f A/Q)(A = {apool / 1e4:.0f} ha)", f"settling theory 1 − exp(−w_f A/Q) (A = {apool / 1e4:.0f} ha)"))
    for n, w, te, a in vals:
        ax.semilogx([w], [te], "o", color=COL["base"], ms=7)
        ax.annotate(f"{te:.2f}", (w, te), textcoords="offset points", xytext=(6, -12), fontsize=8)
    ax.semilogx([], [], "o", color=COL["base"], label=T("計算(36 時間の後半 12 時間)", "model (last 12 h of 36 h)"))
    ax.set_xlabel(T("沈降速度 w_f (m/s)", "settling velocity w_f (m/s)"))
    ax.set_ylabel(T("濁りの捕捉率", "trap efficiency of the suspended load"))
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8, loc="upper left")
    fig.savefig(f"{FIGDIR}/trap.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def fig_grid(cases):
    a, b = cases["base"], cases["g10"]
    if not (a.ok and b.ok):
        return
    fig, ax = plt.subplots(figsize=(12.0, 4.4))
    for c, ls in ((a, "-"), (b, "--")):
        k = [k for k in c.frames("Z") if abs(morph_years(c, k) - 5) < 1e-6][0]
        z = c.frame("Z", k)
        ax.plot(c.xc, c.profile(z), ls, color=COL[c.name if c.name != "base" else "base"], lw=1.5,
                label=T(f"{'格子 20 m' if c is a else '格子 10 m'}(5 年後)", f"{'20 m grid' if c is a else '10 m grid'} (after 5 yr)"))
    ax.plot(a.xc, a.profile(a.z0), color=COL["orig"], lw=1.0, label=T("元の河床", "original bed"))
    ax.axhline(M.NWL, color=COL["water"], lw=0.8, ls="--")
    ax.set_xlim(500, 5600)
    ax.set_ylim(95, 150)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("谷底の平均の地盤高 (m)", "mean elevation of the valley floor (m)"))
    ax.legend(fontsize=8)
    fig.savefig(f"{FIGDIR}/grid.png", dpi=110, bbox_inches="tight")
    plt.close(fig)





def mpm_capacity(q_total, width, slope):
    """等流と MPM で、幅 width・勾配 slope の河道が運べる掃流砂 (m³/s 固体)(排砂の上限の目安)。"""
    q = q_total / width
    h = (RN * q / np.sqrt(slope)) ** 0.6
    taus = h * slope / (SGRAV * D50)
    qbs = 8.0 * max(taus - TAUSC, 0.0) ** 1.5
    return qbs * np.sqrt(SGRAV * GRAV * D50 ** 3) * width


def report_capacity_theory():
    print("== Theoretical guides (normal flow and MPM, gravel 10 mm, n = 0.035)")
    for w in (140.0, 200.0):
        print(f"   width {w:.0f} m: equilibrium slope {eq_slope(M.Q_BASE, M.QB_BASE, w):.5f}"
              f" ({eq_slope(M.Q_BASE, M.QB_BASE, w) / M.S0:.2f} S0)")
    for q in (200.0, 50.0):
        for w in (140.0, atkinson_width(q)):
            cap = mpm_capacity(q, w, M.S0)
            print(f"   Q = {q:g} m³/s, width {w:.0f} m, slope {M.S0}: bed-load capacity {cap:.3f} m³/s (solid) = "
                  f"bulk {cap / CSTAR * 86400:,.0f} m³/day")
    yr = (M.QB_BASE + M.Q_BASE * M.CS_BASE) * M.YEAR_H * 3600 * 100 / CSTAR
    print(f"   annual supply (bulk) {yr:,.0f} m³ (gravel {M.QB_BASE * M.YEAR_H * 3600 * 100 / CSTAR:,.0f})")


# ---------------------------------------------------------------- 排砂の図
FLUSH = ("flush", "partial", "noflush", "q50")


def atkinson_width(q):
    """Atkinson (1996) の排砂水路の幅 W = 12.8 Q^0.5 (m)。"""
    return 12.8 * np.sqrt(q)


def case_q(c):
    for k, v in _param_lines(c):
        if k.startswith("inflow_val(1:2,1,1)"):
            return float(v.split(",")[1])
    return M.Q_BASE


def flush_series(c):
    """排砂のケースの時系列: 時刻 (h)、池の水位(ダムの直上流)、ダムの直下流の流量、池の堆積(かさ)。"""
    pr = c.csv("probe", 1)
    fl = c.csv("flux", 1)
    t = []
    v = []
    for k in c.frames("Z"):
        z = c.frame("Z", k)
        t.append(k * 1.0)
        v.append(c.deposit(z) + c.deposit(z, "upriver"))
    return dict(tp=pr[:, 0], wl=pr[:, 2] + pr[:, 3], tq=fl[:, 0], q=fl[:, 2], tv=np.array(t), vdep=np.array(v))


def case_qb(c):
    """砂礫の給砂 (m³/s 固体)。"""
    for k, v in _param_lines(c):
        if k.startswith("inflow_qb(1:2,1,1)"):
            return float(v.split(",")[1])
    return M.QB_BASE


def gravel_silt(c, k):
    """ダムより上流の堆積(かさ。m³)を、河床の細粒分の帳簿 Sf(f_bedfines。シルト)と残り(砂礫)に分ける。"""
    z, sf = c.frame("Z", k), c.frame("Sf", k)
    up = np.broadcast_to(c.up[None, :], z.shape)
    silt = float(sf[up].sum() * c.area)
    return float((z - c.z0)[up].sum() * c.area) - silt, silt


def gravel_out_series(c, kmax):
    """時刻 (h) ごとの、ダムを抜けた砂礫の累計(かさ。流入 − 上流の砂礫の増え)とシルトの変化(かさ)。"""
    gin = case_qb(c) / CSTAR * 3600.0
    g0, s0 = gravel_silt(c, 0)
    out = []
    for k in c.frames("Z"):
        if k > kmax:
            break
        g, sl = gravel_silt(c, k)
        out.append((k, gin * k - (g - g0), sl - s0))
    return np.array(out)


def channel_width(c, z_before, z_after, thr=0.5, deep=1.0):
    """排砂でできた水路の幅: ダムより上流で、谷底の最低の地盤が deep (m) 以上下がった列ごとに、thr (m) 以上下がった
    セルの横断の幅 (m) を数え、その中央値・範囲と、列の数(水路の長さ)を返す。"""
    d = z_after - z_before
    cols = [i for i in np.where(c.up)[0][:-1] if d[:, i].min() < -deep]
    if not cols:
        return np.nan, np.nan, np.nan, 0
    w = np.array([(d[:, i] < -thr).sum() * c.dx for i in cols])
    return float(np.median(w)), float(w.min()), float(w.max()), len(cols)


def report_flush(cases):
    print("== Flushing (48 h; volumes are bulk, m³)")
    for n in FLUSH + ("wideflush",):
        c = cases.get(n)
        if not c or not c.ok:
            continue
        s = flush_series(c)
        z0 = c.frame("Z", 0)
        k40 = 40 if c.has("Z", 40) else c.frames("Z")[-1]
        z40 = c.frame("Z", k40)
        z1 = c.bil("Z9998")
        q = case_q(c)
        v0 = c.deposit(z0) + c.deposit(z0, "upriver")
        v40 = c.deposit(z40) + c.deposit(z40, "upriver")
        v1 = c.deposit(z1) + c.deposit(z1, "upriver")
        cap0, cap40, cap1 = c.capacity(z0), c.capacity(z40), c.capacity(z1)
        d1 = c.deposit(z1, "down")
        print(f"-- {n}: Q = {q:g} m³/s, water level just upstream of the dam {s['wl'][0]:.2f} → min {s['wl'].min():.2f} m, "
              f"peak release {s['q'].max():.0f} m³/s ({s['tq'][np.argmax(s['q'])]:.1f} h)")
        print(f"   deposit upstream of the dam {v0:,.0f} → 40 h {v40:,.0f} ({v40 - v0:+,.0f}) → 48 h {v1:,.0f} ({v1 - v0:+,.0f})")
        print(f"   capacity {cap0:,.0f} → 40 h {cap40:,.0f} ({cap40 - cap0:+,.0f}) → 48 h {cap1:,.0f} ({cap1 - cap0:+,.0f}), "
              f"deposit downstream of the dam {d1:,.0f}")
        w = channel_width(c, z0, z40)
        print(f"   channel width (40 h; over the {w[3]} columns = {w[3] * c.dx:.0f} m where the valley-floor minimum fell 1 m or more, "
              f"width lowered 0.5 m or more) median {w[0]:.0f} m (range {w[1]:.0f}-{w[2]:.0f}), Atkinson 12.8 Q^0.5 = {atkinson_width(q):.0f} m")
        s = flush_series(c)
        sel = (s["tq"] > 0.5) & (s["tq"] < 46.0)
        print(f"   peak release (0.5-46 h) {s['q'][sel].max():.0f} m³/s ({s['tq'][sel][np.argmax(s['q'][sel])]:.1f} h)"
              f", volume released in 40 h {np.trapezoid(s['q'][s['tq'] <= k40], s['tq'][s['tq'] <= k40] * 3600):,.0f} m³")
        a = gravel_out_series(c, k40)
        gin = case_qb(c) / CSTAR * 3600.0 * k40
        print(f"   breakdown at 40 h (ledger Sf): silt {a[-1, 2]:+,.0f}, gravel {gin - a[-1, 1]:+,.0f}. Gravel that passed the dam {a[-1, 1]:,.0f}"
              f" (including the inflow {gin:,.0f})")
        if a[-1, 1] > 1000.0:
            k1 = int(a[np.argmax(a[:, 1] > 0.01 * a[-1, 1]), 0])
            print(f"   gravel starts to pass the dam at {k1} h (the cumulative amount exceeds 1 % of that at 40 h). By then, "
                  f"{a[a[:, 0] == k1, 2][0] / a[-1, 2]:.0%} of the decrease of silt. Release of gravel in {k1}-{k40} h: "
                  f"{(a[-1, 1] - a[a[:, 0] == k1, 1][0]) / (k40 - k1) * 24:,.0f} m³/day")


def fig_flush_series(cases):
    names = [n for n in FLUSH if cases[n].ok]
    if not names:
        return
    fig, axs = plt.subplots(3, 1, figsize=(10.0, 9.0), sharex=True, gridspec_kw=dict(hspace=0.12))
    for n in names:
        c = cases[n]
        s = flush_series(c)
        axs[0].plot(s["tp"], s["wl"], color=COL[n], lw=1.4, label=lab(n))
        axs[1].plot(s["tq"], s["q"], color=COL[n], lw=1.4, label=lab(n))
        axs[2].plot(s["tv"], (s["vdep"] - s["vdep"][0]) / 1e6, color=COL[n], lw=1.4, label=lab(n))
    for ax in axs:
        ax.grid(alpha=0.3)
        for t in (12, 40, 46):
            ax.axvline(t, color="k", lw=0.6, ls=":")
    axs[0].set_ylabel(T("ダムの直上流の水位 (m)", "water level just upstream\nof the dam (m)"))
    axs[0].legend(fontsize=8, loc="lower left")
    axs[0].set_title(T("ゲートの操作: 0〜12 時間で開け、40〜46 時間で閉める", "gate operation: opened in 0-12 h, closed in 40-46 h"),
                     loc="left", fontsize=10)
    axs[1].set_ylabel(T("ダムの直下流の流量 (m³/s)", "discharge just below\nthe dam (m³/s)"))
    axs[2].set_ylabel(T("ダムの上流の堆積の変化(百万 m³)", "change of the deposit\nupstream of the dam (million m³)"))
    axs[2].set_xlabel(T("時間 (h)", "time (h)"))
    fig.savefig(f"{FIGDIR}/flush_series.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def fig_flush_profile(cases):
    names = [n for n in FLUSH if cases[n].ok]
    if not names:
        return
    c0 = cases[names[0]]
    fig, ax = plt.subplots(figsize=(12.0, 5.0))
    x = c0.xc
    ax.plot(x, c0.profile(c0.z0), color=COL["orig"], lw=1.0, label=T("元の河床", "original bed"))
    ax.plot(x, c0.profile(c0.frame("Z", 0), "min"), color="k", lw=1.4, label=T("排砂の前(20 年後)", "before flushing (after 20 yr)"))
    for n in names:
        c = cases[n]
        k = 40 if c.has("Z", 40) else c.frames("Z")[-1]
        ax.plot(x, c.profile(c.frame("Z", k), "min"), color=COL[n], lw=1.3, label=T(f"{lab(n)}(40 時間)", f"{lab(n)} (40 h)"))
    ax.fill([M.X_DAM0, M.X_DAM0, M.X_DAM1, M.X_DAM1], [90, M.CREST, M.CREST, 90], color=COL["orig"])
    ax.axhline(M.NWL, color=COL["water"], lw=0.8, ls="--")
    ax.set_xlim(1000, 5600)
    ax.set_ylim(95, 150)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("谷底の最低の地盤高 (m)", "lowest elevation across the valley floor (m)"))
    ax.legend(fontsize=8, loc="upper right")
    fig.savefig(f"{FIGDIR}/flush_profile.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def fig_flush_plan(cases):
    names = [n for n in ("flush", "q50", "wideflush") if cases[n].ok]
    if not names:
        return
    fig, axs = plt.subplots(len(names), 2, figsize=(13.0, 3.3 * len(names) + 0.6), squeeze=False,
                            gridspec_kw=dict(width_ratios=[2.6, 1.0], wspace=0.15, hspace=0.45))
    for row, n in enumerate(names):
        c = cases[n]
        z0 = c.frame("Z", 0)
        k = 40 if c.has("Z", 40) else c.frames("Z")[-1]
        z1 = c.frame("Z", k)
        d = z1 - z0
        ax = axs[row, 0]
        ax.imshow(hillshade(z1, c.dx), cmap="gray", extent=ext_of(c), vmin=0, vmax=1, aspect="auto")
        im = ax.imshow(np.ma.masked_where(np.abs(d) < 0.1, d), cmap="RdBu", vmin=-15, vmax=15, extent=ext_of(c),
                       aspect="auto", alpha=0.9)
        ax.axvspan(M.X_DAM0, M.X_DAM1, color=COL["orig"], alpha=0.8)
        ax.set_xlim(1000, 5600)
        ax.set_title(T(f"{lab(n)}: 40 時間の地盤の変化", f"{lab(n)}: bed change in 40 h"), loc="left", fontsize=10)
        ax.set_ylabel("y (m)")
        # 横断は、削られた断面積が最も大きい列(水路ができた所)
        ero = np.where(c.up, np.clip(-d, 0.0, None).sum(axis=0), 0.0)
        i = int(np.argmax(ero))
        ax.axvline(c.xc[i], color="k", lw=0.8, ls="--")
        ax = axs[row, 1]
        ax.plot(c.yc, c.z0[:, i], color=COL["orig"], lw=1.0, label=T("元の河床", "original bed"))
        ax.plot(c.yc, z0[:, i], color="k", lw=1.2, label=T("排砂の前", "before"))
        ax.plot(c.yc, z1[:, i], color=COL[n], lw=1.4, label=T("40 時間", "40 h"))
        wa = atkinson_width(case_q(c))
        zc = z1[:, i].min()
        ax.plot([-wa / 2, wa / 2], [zc - 1.0] * 2, color="#e08e0b", lw=3, label=T(f"Atkinson の幅 {wa:.0f} m", f"Atkinson width {wa:.0f} m"))
        ax.set_xlim(-c.g["wf"] - 80, c.g["wf"] + 80)
        ax.set_ylim(zc - 4, zc + 25)
        ax.set_title(T(f"横断 x = {c.xc[i]:.0f} m", f"cross-section x = {c.xc[i]:.0f} m"), loc="left", fontsize=10)
        ax.set_xlabel("y (m)")
        ax.legend(fontsize=7)
    axs[-1, 0].set_xlabel("x (m)")
    fig.colorbar(im, ax=axs[:, 0], shrink=0.8, label=T("地盤の変化 (m)(赤: 侵食)", "bed change (m) (red: erosion)"))
    fig.savefig(f"{FIGDIR}/flush_plan.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def annual_series(cases):
    """毎年の排砂の連鎖の点: (時刻 年, 容量, 堆積(池と上流の河道。かさ), 種類)。種類 0: 初め、1: 年の終わり
    (a<n>s の終わり)、2: 年のはじめの排砂の後(a<n>f の終わり。n − 1 + FLUSH_H / FLOOD_H 年)。"""
    c0 = cases.get("a1s")
    if not c0 or not c0.ok:
        return None
    pts = [(0.0, c0.capacity(c0.z0), 0.0, 0)]
    for n in range(1, M.NYEAR + 1):
        for name, t, kind in ((f"a{n}f", n - 1 + M.FLUSH_H / M.FLOOD_H, 2), (f"a{n}s", float(n), 1)):
            c = cases.get(name)
            if c is None:                                # 1 年目は排砂しない(a1f はない)
                continue
            if not c.ok:
                return np.array(pts)
            z = c.bil("Z9998")
            pts.append((t, c.capacity(z), c.deposit(z) + c.deposit(z, "upriver"), kind))
    return np.array(pts)


def split_nwl(cap0, cap, dep):
    """堆積(池と上流の河道)を常時満水位より下(容量を減らした分)と上に分ける。元の河床は削れないので、下の分は
    容量の減りに等しい。"""
    below = cap0 - cap
    return below, dep - below


def report_annual(cases):
    a = annual_series(cases)
    if a is None:
        return
    print(f"== Yearly flushing (m³; deposits are bulk, reservoir and river upstream; from year 2, flushing for {M.FLUSH_H:g} h "
          "at the start of each year's floods)")
    b = cases["base"]
    yb = yearly(b, nmax=M.NYEAR) if len(b.frames("Z")) > 1 else None
    cap0 = a[0, 1]
    for i in range(1, len(a)):
        t, cap, dep, kind = a[i]
        lo, hi = split_nwl(cap0, cap, dep)
        what = "end of the year" if kind == 1 else "after flushing"
        line = (f"   {t:4.2f} yr ({what}): capacity {cap:,.0f} deposit {dep:,.0f} (below the normal water level {lo:,.0f}, above {hi:,.0f})"
                f". From the previous: deposit {dep - a[i - 1, 2]:+,.0f} capacity {cap - a[i - 1, 1]:+,.0f}")
        n = int(round(t))
        if kind == 1 and yb is not None and n < len(yb):
            lo_b, hi_b = split_nwl(cap0, yb[n, 1], yb[n, 2])
            line += (f"  /  no flushing: capacity {yb[n, 1]:,.0f} deposit {yb[n, 2]:,.0f} (below {lo_b:,.0f}, above {hi_b:,.0f})"
                     f", difference: capacity {cap - yb[n, 1]:+,.0f} deposit {dep - yb[n, 2]:+,.0f}")
        print(line)
    # 排砂の出来事ごとの内訳(帳簿 Sf)
    for n in range(2, M.NYEAR + 1):
        c = cases.get(f"a{n}f")
        if not (c and c.ok):
            break
        k1 = c.frames("Z")[-1]
        a = gravel_out_series(c, k1)
        gin = case_qb(c) / CSTAR * 3600.0 * k1
        print(f"   flushing at the start of year {n} ({k1} h): silt {a[-1, 2]:+,.0f}, gravel {gin - a[-1, 1]:+,.0f}, "
              f"gravel that passed the dam {a[-1, 1]:,.0f} (including the inflow {gin:,.0f})")
    # 池の末端(元の河床が常時満水位と交わる所)の 500 m 上流の、谷底の平均の地盤の上がり
    c = cases[f"a{M.NYEAR}s"]
    if c.ok and len(b.frames("Z")) > M.NYEAR:
        x_end = 0.5 * (M.X_DAM0 + M.X_DAM1) - (c.nwl - M.Z_DAM) / M.S0      # 谷の中心の元の河床が常時満水位の所
        i = int(np.argmin(np.abs(c.xc - (x_end - 500.0))))
        rise = c.profile(c.bil("Z9998"))[i] - c.profile(c.z0)[i]
        rise_b = b.profile(b.frame("Z", M.NYEAR))[i] - b.profile(b.z0)[i]
        print(f"   after {M.NYEAR} years, mean rise of the valley floor 500 m upstream of the reservoir end (x = {c.xc[i]:.0f} m): "
              f"yearly flushing {rise:.2f} m, no flushing {rise_b:.2f} m. Deposit in the river upstream of the reservoir: "
              f"yearly flushing {c.deposit(c.bil('Z9998'), 'upriver'):,.0f}, no flushing {b.deposit(b.frame('Z', M.NYEAR), 'upriver'):,.0f}")


def fig_annual(cases):
    a = annual_series(cases)
    if a is None:
        return
    fig, axs = plt.subplots(1, 2, figsize=(13.0, 4.6), gridspec_kw=dict(wspace=0.28))
    ax = axs[0]
    ax.plot(a[:, 0], a[:, 1] / 1e6, "-", color=COL["flush"], lw=1.4,
            label=T("2 年目から毎年、出水のはじめに 1 日の全開の排砂", "1-day full drawdown at the start of each year's floods from year 2"))
    sel = a[:, 3] == 2
    ax.plot(a[sel, 0], a[sel, 1] / 1e6, "o", color=COL["flush"], ms=4, mfc="white",
            label=T("排砂の後(出水のはじめの 38 時間)", "after flushing (first 38 hours of the floods)"))
    sel = a[:, 3] <= 1
    ax.plot(a[sel, 0], a[sel, 1] / 1e6, "o", color=COL["flush"], ms=4)
    b = cases["base"]
    yb = None
    if len(b.frames("Z")) > 1:
        yb = yearly(b, nmax=M.NYEAR)
        ax.plot(yb[:, 0], yb[:, 1] / 1e6, "-s", color=COL["noflush"], ms=3.5, label=T("排砂なし(基本ケース)", "no flushing (base case)"))
    ax.set_xlabel(T("年(1 年 = 出水 240 時間)", "years (1 year = 240 hours of floods)"))
    ax.set_ylabel(T("貯水容量(常時満水位より下)(百万 m³)", "capacity below the normal water level (million m³)"))
    ax.set_title(T("(a) 貯水容量", "(a) storage capacity"), loc="left")
    ax.grid(alpha=0.3)
    ax.set_ylim(top=7.85)        # 上に凡例の場所を空ける(線に重ねない)
    ax.legend(fontsize=8, loc="upper right")
    ax = axs[1]
    cap0 = a[0, 1]
    ends = a[a[:, 3] == 1]
    n = ends[:, 0]
    lo, hi = split_nwl(cap0, ends[:, 1], ends[:, 2])
    w = 0.36
    kw = dict(width=w, edgecolor="white", lw=0.5)
    ax.bar(n + w / 2, lo / 1e3, color=COL["flush"], label=T("排砂: 常時満水位より下(容量を減らす)", "flushing: below the normal water level (takes storage)"), **kw)
    ax.bar(n + w / 2, hi / 1e3, bottom=lo / 1e3, color=COL["flush"], alpha=0.35, label=T("排砂: 常時満水位より上", "flushing: above the normal water level"), **kw)
    if yb is not None:
        m = min(len(yb) - 1, len(n))
        lo_b, hi_b = split_nwl(cap0, yb[1:m + 1, 1], yb[1:m + 1, 2])
        ax.bar(yb[1:m + 1, 0] - w / 2, lo_b / 1e3, color=COL["noflush"], label=T("排砂なし: 常時満水位より下", "no flushing: below the normal water level"), **kw)
        ax.bar(yb[1:m + 1, 0] - w / 2, hi_b / 1e3, bottom=lo_b / 1e3, color=COL["noflush"], alpha=0.35,
               label=T("排砂なし: 常時満水位より上", "no flushing: above the normal water level"), **kw)
    ax.set_xticks(range(1, M.NYEAR + 1))
    ax.set_xlabel(T("年", "years"))
    ax.set_ylabel(T("ダムの上流の堆積(かさ、千 m³)", "deposit upstream of the dam (bulk, thousand m³)"))
    ax.set_title(T("(b) 年の終わりの堆積(池と上流の河道)", "(b) deposit at the end of each year (reservoir and river upstream)"), loc="left")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=8)
    fig.savefig(f"{FIGDIR}/annual.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def main():
    names = M.order()
    cases = {n: Case(n) for n in names}
    report_sed(cases)
    report_te(cases)
    fig_setup()
    fig_profile(cases)
    fig_plan(cases)
    fig_storage(cases)
    fig_trap(cases)
    fig_grid(cases)
    report_capacity_theory()
    report_flush(cases)
    report_annual(cases)
    fig_flush_series(cases)
    fig_flush_profile(cases)
    fig_flush_plan(cases)
    fig_annual(cases)


if __name__ == "__main__":
    main()
