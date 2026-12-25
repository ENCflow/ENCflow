#!/usr/bin/env python3
"""sediment_bypass の図と数表(事前に make run で 4 ケースを計算しておく。計算結果のないケースは飛ばす)。

  figs/setup.webp      地形(SBT あり)と初めの池、分派堰・トンネル・ダムの位置(入力だけ。計算結果を使わない)
  figs/plan.webp       5 年後の河床の変化(4 ケース)
  figs/profile.svg     谷の中心の 5 年後の縦断(4 ケース)とトンネルの敷
  figs/capacity.svg    常時満水位より下の容量の推移と、トンネル・池の流量(SBT ありの 2 ケース)
数表(標準出力): 各ケースの容量・場所ごとの堆積・トンネルの流量の割合と、トンネルの等流の照合。README の表はここから写す。
make corner(壁の角の規則を足した bypass_flood)を計算してあれば、数表にその行も出す。
引数 en で英語ラベル版を en/figs/ に描く(データと描画処理は共通)。
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, ListedColormap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_init as M  # noqa: E402

EN = "en" in sys.argv[1:]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
os.makedirs(FIGDIR, exist_ok=True)


def _find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって import する(見つからなければ None)。"""
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        p = os.path.join(d, "test", "Scripts")
        if os.path.isfile(os.path.join(p, "figsave.py")):
            sys.path.insert(0, p)
            import figsave
            return figsave
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


FIGSAVE = _find_figsave()


def save(fig, name):
    path = os.path.join(FIGDIR, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=110, bbox_inches="tight")
    else:
        path = os.path.splitext(path)[0] + ".png"
        fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)
    print("wrote", path)


MORFAC = 100.0                # 地形の時間の倍率(param.txt)
POROSITY = 0.4                # 堆積の空隙率(param.txt の fluv_porosity)
CS = 0.0005                   # 流入の浮遊土砂の体積濃度(param.txt の inflow_cs)
RN = 0.035                    # マニングの粗度(param.txt の rn0)
YEAR_H = M.YEAR_MIN / 60.0    # 1 年の水理の時間 (h)
TERRAIN = ListedColormap(plt.get_cmap("gist_earth")(np.linspace(0.35, 0.95, 256)))
NX, NY, XC, YC = M.grid()
X, Y = np.meshgrid(XC, YC)
DA = M.DX * M.DX
EXTENT = [0, M.LX, M.YMIN, M.YMAX]
CASES = ["nobypass", "bypass", "nobypass_flood", "bypass_flood"]
EXTRA = ["bypass_flood_corner"]  # 数表だけに出すケース(make corner を計算してあれば)
COL = {"nobypass": "#7f7f7f", "bypass": "#1f5f8b", "nobypass_flood": "#c0392b", "bypass_flood": "#e08e0b"}
LAB = {"nobypass": ("SBT なし", "no SBT"), "bypass": ("SBT あり", "with SBT"),
       "nobypass_flood": ("SBT なし・大出水あり", "no SBT, big floods"),
       "bypass_flood": ("SBT あり・大出水あり", "with SBT, big floods")}


def lab(c):
    return T(*LAB[c])


# ---------------------------------------------------------------- 結果の読み込み
def rd(case, key, n):
    return np.fromfile(f"result_{case}/{key}{n:04d}.bil", dtype="<f4").reshape(NY, NX).astype(float)


def nyears(case):
    n = 0
    while os.path.exists(f"result_{case}/Z{n + 1:04d}.bil"):
        n += 1
    return n


def flux(case, k):
    return np.loadtxt(f"result_{case}/fluxes/flux{k:04d}.csv", delimiter=",", comments="#")


def supply_bulk(case, years):
    """供給した土砂のかさ (m³)(砂礫 + シルト。地形の時間 = 水理の時間 × morfac)。"""
    if M.CASES[case]["flood"]:
        fs = M.flood_series()
        t = np.linspace(0.0, M.YEAR_MIN * years, int(M.YEAR_MIN * years * 10) + 1)
        q = np.interp(t, fs[:, 0], fs[:, 1])
        qb = np.interp(t, fs[:, 0], fs[:, 2])
        solid = np.trapezoid(qb + CS * q, t * 60.0) * MORFAC
    else:
        solid = (M.QB_BASE + CS * M.Q_BASE) * M.YEAR_MIN * 60.0 * years * MORFAC
    return solid / (1.0 - POROSITY)


def zones():
    tun = np.zeros((NY, NX), bool)
    for j, i in M.tunnel_cells(XC, YC):
        tun[j, i] = True
    val = (np.abs(Y) <= M.WF + 40) & ~tun
    return [(("堰より上流の河道", "upstream reach"), val & (X < M.X_IN - 0.5 * M.DX)),
            (("堰の前", "weir forebay"), val & (X >= M.X_IN - 0.5 * M.DX) & (X < M.X_W1)),
            (("池(堰〜ダム)", "reservoir"), val & (X >= M.X_W1) & (X < M.X_DAM0)),
            (("トンネルのセル", "tunnel cells"), tun),
            (("ダムの下流", "downstream"), val & (X > M.X_DAM1))]


def load():
    res = {}
    for c in CASES + EXTRA:
        n = nyears(c)
        if n == 0:
            if c in CASES:
                print(f"skip {c}: no result")
            continue
        z0 = rd(c, "Z", 0)
        pool = (X > M.X_W1) & (X < M.X_DAM0) & (np.abs(Y) <= M.WF + 40) & (z0 < M.NWL)
        cap = np.array([(np.maximum(M.NWL - rd(c, "Z", k), 0.0) * pool).sum() * DA for k in range(n + 1)])
        res[c] = dict(n=n, z0=z0, zn=rd(c, "Z", n), cap=cap, fl=[flux(c, k) for k in (1, 2, 3)],
                      sup=supply_bulk(c, n))
    return res


# ---------------------------------------------------------------- 数表
def table(res):
    zs = zones()
    print("case, years, capacity0 (1e4 m3), capacity_end (1e4 m3), capacity_end (%), supply (1e4 m3 bulk)")
    for c, r in res.items():
        print(f"{c}, {r['n']}, {r['cap'][0] / 1e4:.1f}, {r['cap'][-1] / 1e4:.1f}, {r['cap'][-1] / r['cap'][0] * 100:.1f}, "
              f"{r['sup'] / 1e4:.1f}")
    print("deposit by zone (1e4 m3 bulk, % of supply)")
    for c, r in res.items():
        dz = r["zn"] - r["z0"]
        dep = [(dz * m).sum() * DA for _, m in zs]
        cells = ", ".join(f"{k[1]} {v / 1e4:.2f} ({v / r['sup'] * 100:.1f} %)" for (k, _), v in zip(zs, dep))
        out = r["sup"] - sum(dep)
        print(f"  {c}: {cells}; out of the domain {out / 1e4:.1f} ({out / r['sup'] * 100:.0f} %)")
    print("discharge (years 2-5): tunnel share of the water volume, peak tunnel Q, peak reservoir Q (m3/s)")
    for c, r in res.items():
        f1, _, f3 = r["fl"]
        f2 = r["fl"][1]
        late = f1[:, 0] > YEAR_H
        share = np.trapezoid(f1[late, 2], f1[late, 0]) / np.trapezoid(f3[late, 2], f3[late, 0])
        print(f"  {c}: {share * 100:.1f} %, {f1[late, 2].max():.0f}, {f2[late, 2].max():.0f}")
    if "bypass" in res:
        p = np.loadtxt("result_bypass/probes/probe0003.csv", delimiter=",", comments="#")[-1]
        path = M.tunnel_cells(XC, YC)
        z_in, z_out = M.zbed(XC[path[0][1]]), M.zbed(XC[path[-1][1]])
        s = (z_in - z_out) / ((len(path) - 1) * M.DX)
        q = M.Q_BASE / M.DX
        h = (q * RN / np.sqrt(s)) ** 0.6
        print(f"tunnel uniform flow (bypass, probe 3): computed h {p[3]:.3f} m, |V| {p[6]:.3f} m/s; "
              f"Manning (wide, S = {s:.5f}) h {h:.3f} m, V {q / h:.3f} m/s, Fr {q / h / np.sqrt(9.81 * h):.2f}")
        for line in open("Screen_bypass.log"):
            if "net bed load out" in line:
                v = float(line.split("(out - in)")[1].split()[0])
                silt = CS * M.Q_BASE * M.YEAR_MIN * 60.0 * res["bypass"]["n"] * MORFAC
                print(f"sediment out of the east edge (bypass): bed load {v / (1 - POROSITY) / 1e4:.1f} + silt supply "
                      f"{silt / (1 - POROSITY) / 1e4:.1f} = {(v + silt) / (1 - POROSITY) / 1e4:.1f} x1e4 m3 bulk")


# ---------------------------------------------------------------- 図
def mark(ax, bypass=True):
    """ダム・越流部・分派堰・トンネルの印(平面図)。"""
    ax.plot([M.X_DAM0, M.X_DAM0], [-M.WF - 20, M.WF + 20], color="k", lw=1.2)
    if bypass:
        ax.plot([M.X_W0, M.X_W0], [-M.WF - 20, M.WF + 20], color="#8b4513", lw=1.2)
        path = M.tunnel_cells(XC, YC)
        ax.plot([XC[i] for _, i in path], [YC[j] for j, _ in path], color="#e08e0b", lw=1.0, ls="--")


def fig_setup():
    z, e, tun = M.terrain(True)
    fig, axs = plt.subplots(2, 1, figsize=(10, 6.2), gridspec_kw=dict(height_ratios=[1.25, 1]))
    ax = axs[0]
    ls = LightSource(azdeg=315, altdeg=45)
    rgb = ls.shade(z, cmap=TERRAIN, vert_exag=2.0, blend_mode="soft", vmin=90, vmax=165)
    ax.imshow(rgb, extent=EXTENT, aspect="auto")
    depth = np.ma.masked_less_equal(e - z, 0.01)
    im = ax.imshow(depth, extent=EXTENT, aspect="auto", cmap="Blues", vmin=0, vmax=22, alpha=0.85)
    mark(ax)
    ax.annotate(T("分派堰", "diversion weir"), (M.X_W0, -M.WF - 20), (M.X_W0 - 380, -100), fontsize=9,
                arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.annotate(T("呑口", "intake"), (M.X_IN, 60), (M.X_IN - 330, 95), fontsize=9, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.annotate(T("トンネル(幅 10 m・長さ 2.4 km)", "tunnel (10 m wide, 2.4 km long)"), (2000, 135), (1500, 95),
                fontsize=9, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.annotate(T("吐口", "outlet"), (M.X_OUT, 60), (M.X_OUT + 80, 95), fontsize=9,
                arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.annotate(T("ダム(越流部 幅 40 m)", "dam (spillway 40 m wide)"), (M.X_DAM0, -M.WF - 20), (2350, -100),
                fontsize=9, arrowprops=dict(arrowstyle="-", lw=0.6))
    ax.text(150, -10, T("流入 →", "inflow →"), fontsize=9)
    ax.set_ylabel("y (m)")
    ax.set_title(T("(a) 地形と初めの池(青は水深)", "(a) terrain and the initial pool (blue: depth)"), fontsize=10)
    fig.colorbar(im, ax=ax, label=T("水深 (m)", "depth (m)"), pad=0.01)
    ax = axs[1]
    jc = int(np.argmin(np.abs(YC - 5)))
    path = M.tunnel_cells(XC, YC)
    body = [(j, i) for j, i in path if j == path[len(path) // 2][0]]
    ax.fill_between(XC, 80, z[jc], color="#c8b48c")
    ax.fill_between(XC, z[jc], np.maximum(e[jc], z[jc]), where=e[jc] > z[jc] + 0.01, color="#4a7fb5", alpha=0.7,
                    label=T("初めの池(常時満水位 120 m)", "initial pool (normal water level 120 m)"))
    ax.plot(XC, z[jc], color="#5b3a1a", lw=1, label=T("谷の中心の河床", "valley bed (centre line)"))
    ax.plot([XC[i] for _, i in body], [z[j, i] for j, i in body], color="#e08e0b", lw=1.2, ls="--",
            label=T("トンネルの敷(勾配 1/107)", "tunnel invert (slope 1/107)"))
    ax.set_xlim(0, M.LX)
    ax.set_ylim(90, 135)
    ax.set_xlabel(T("x (m)(谷を下る向き)", "x (m) (down-valley)"))
    ax.set_ylabel(T("標高 (m)", "elevation (m)"))
    ax.set_title(T("(b) 縦断(ダムの天端 126 m、分派堰の天端は河床から 6 m)",
                   "(b) long profile (dam crest 126 m, weir crest 6 m above the bed)"), fontsize=10)
    ax.legend(fontsize=8, loc="upper right")
    fig.subplots_adjust(hspace=0.35)
    save(fig, "setup.webp")


def fig_plan(res):
    cs = [c for c in CASES if c in res]
    fig, axs = plt.subplots(len(cs), 1, figsize=(10, 2.2 * len(cs)), sharex=True, squeeze=False)
    for ax, c in zip(axs[:, 0], cs):
        r = res[c]
        im = ax.imshow(r["zn"] - r["z0"], extent=EXTENT, cmap="RdBu_r", vmin=-10, vmax=10, aspect="auto")
        mark(ax, "nobypass" not in c)
        ax.set_title(T(f"{lab(c)}: {r['n']} 年後の河床の変化", f"{lab(c)}: bed change after {r['n']} years"), fontsize=9)
        ax.set_ylabel("y (m)")
        fig.colorbar(im, ax=ax, label=T("堆積 (m)", "deposit (m)"), pad=0.01)
    axs[-1, 0].set_xlabel(T("x (m)(茶: 分派堰、黒: ダム、橙の破線: トンネル)",
                            "x (m) (brown: weir, black: dam, orange dashed: tunnel)"))
    fig.tight_layout()
    save(fig, "plan.webp")


def fig_profile(res):
    fig, ax = plt.subplots(figsize=(10, 4.3))
    jc = int(np.argmin(np.abs(YC - 5)))
    z0 = M.terrain(False)[0]
    ax.plot(XC, z0[jc], color="k", lw=0.8, label=T("初めの河床", "initial bed"))
    for c in CASES:
        if c in res:
            r = res[c]
            ax.plot(XC, r["zn"][jc], color=COL[c], lw=1.3, label=T(f"{lab(c)}({r['n']} 年後)", f"{lab(c)} ({r['n']} years)"))
    path = M.tunnel_cells(XC, YC)
    z1 = M.terrain(True)[0]
    body = [(j, i) for j, i in path if j == path[len(path) // 2][0]]
    ax.plot([XC[i] for _, i in body], [z1[j, i] for j, i in body], color="#e08e0b", lw=1, ls=":",
            label=T("トンネルの敷", "tunnel invert"))
    ax.axhline(M.NWL, color="#4a7fb5", lw=0.6, ls="--", label=T("常時満水位 120 m", "normal water level 120 m"))
    ax.set_xlim(0, M.LX)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(T("谷の中心の河床 (m)", "valley bed at the centre line (m)"))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    save(fig, "profile.svg")


def fig_capacity(res):
    fig, axs = plt.subplots(1, 2, figsize=(11, 4))
    ax = axs[0]
    for c in CASES:
        if c in res:
            cap = res[c]["cap"]
            ax.plot(np.arange(len(cap)), cap / cap[0] * 100, "o-", color=COL[c], label=lab(c))
    ax.set_xlabel(T("年", "years"))
    ax.set_ylabel(T("常時満水位より下の容量 (%)", "capacity below the normal water level (%)"))
    ax.set_title(T("(a) 池の容量", "(a) reservoir capacity"), fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax = axs[1]
    for c, ls in (("bypass", "-"), ("bypass_flood", "--")):
        if c in res:
            f1, f2 = res[c]["fl"][:2]
            ax.plot(f1[:, 0] / YEAR_H, f1[:, 2], color="#e08e0b", ls=ls, lw=1,
                    label=T(f"{lab(c)}: トンネル", f"{lab(c)}: tunnel"))
            ax.plot(f2[:, 0] / YEAR_H, f2[:, 2], color="#1f5f8b", ls=ls, lw=1,
                    label=T(f"{lab(c)}: 池", f"{lab(c)}: reservoir"))
    ax.set_xlabel(T("年(水理の 2.4 時間 = 1 年)", "years (2.4 h of flow = 1 year)"))
    ax.set_ylabel(T("x = 1,495 m の流量 (m³/s)", "discharge at x = 1,495 m (m³/s)"))
    ax.set_title(T("(b) トンネルと池に分かれる流量", "(b) discharge through the tunnel and the reservoir"), fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    save(fig, "capacity.svg")


def main():
    fig_setup()
    res = load()
    if not res:
        return
    table(res)
    fig_plan(res)
    fig_profile(res)
    fig_capacity(res)


if __name__ == "__main__":
    main()
