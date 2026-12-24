#!/usr/bin/env python3
"""tsunami_treeloss: 津波で海岸林の木が失われる過程の図と数表

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg      断面と林、林が残るときと林がないときの水面
  maps.webp      立っている木と流速の移り変わり(裸の砂の林床と、守られた林床)
  standing.svg   立っている木の割合の時間変化(波の高さと林床の違い)
  behind.svg     林の背後の流れ(単位幅流量・流速・水深)の時間変化
  strips.webp    守られた林床に残る帯の、起伏・木の強さ・残る抵抗・格子による違い

指標の定義(数表と README):
  立っている木の割合  vegloss.csv の standing_m2 / 初めの林の面積
  半分になる時刻      立っている木の割合が 50 % を初めて下回る時刻(計算の始めから)
  帯の本数と幅        計算の終わりに、x = 350〜400 m の列の半分より多くで木が立っている行の、続いた並び
  林の背後            x = 480〜560 m、海岸に沿う幅の全体の平均(最大はその中のセルの最大)
  林から出た砂        林(x = 150〜450 m)の地盤の低下の合計を、海岸に沿う幅 300 m で割った量(かさの体積 m³/m)
終わった計算(result_<ケース>/H9998.bil がある)だけを扱う。
依存: numpy, matplotlib(図の保存は test/Scripts/figsave.py)
"""
import os
import re
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.ticker import MaxNLocator, MultipleLocator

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
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False


def L(ja, en):
    return en if EN else ja


C_WATER, C_SAND, C_BED, C_TREE = "#9cc4f0", "#e6cf9c", "#7a6a4f", "#00704f"
SCEN = {"none": ("#6b6b6b", (0, (4, 1.6)), L("林がない", "no forest")),
        "stand": ("#00906f", "-", L("木は失われない", "trees never lost")),
        "loss_floor": ("#257de0", "-", L("木が失われる、守られた林床", "trees lost, protected floor")),
        "loss": ("#e0591a", "-", L("木が失われる、裸の砂の林床", "trees lost, floor of bare sand"))}
LEVEL_COL = {8.0: "#84b9f3", 9.0: "#5fa5ef", 10.0: "#3d8bdd", 10.5: "#2370c6", 11.0: "#1757a0", 11.5: "#0e3f78",
             12.0: "#08264b"}                                                       # 低い → 高い(1 色の濃淡)
F0, F1 = mi.FOREST_X, mi.FOREST_X + mi.FOREST_W
BEHIND = (480.0, 560.0)


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:
        fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 読み込み
def finished(case):
    return os.path.isfile(os.path.join(HERE, f"result_{case}", "H9998.bil"))


class Case:
    """1 ケースの結果。分布は (ny, nx) の配列(行 0 が北 = y の大きい側)"""
    def __init__(self, name):
        self.name, self.dir = name, os.path.join(HERE, f"result_{name}")
        p = open(os.path.join(HERE, "param.txt" if name == mi.BASE else f"param_{name}.txt"), encoding="utf-8").read()
        g = lambda k: float(re.search(rf"\n  {k} = (\S+)", p).group(1))
        self.nx, self.ny, self.dx, self.dt_file, self.t_end = int(g("nx")), int(g("ny")), g("dx"), g("dt_file"), g("tt")
        self.x = mi.X_W + (np.arange(self.nx) + 0.5) * self.dx
        self.y = mi.WIDTH - (np.arange(self.ny) + 0.5) * self.dx
        self.forest = np.tile((self.x > F0) & (self.x < F1), (self.ny, 1))
        self.last = int(round(self.t_end / self.dt_file))

    def field(self, var, t):
        a = np.fromfile(os.path.join(self.dir, f"{var}{int(round(t / self.dt_file)):04d}.bil"), dtype="<f4")
        return a.reshape(self.ny, self.nx).astype(float)

    def speed(self, t):
        return np.hypot(self.field("u", t), self.field("v", t))

    def standing(self, t):
        """立っている木のセル"""
        return self.field("Vs", t) > 0 if self.name.startswith("loss") else self.forest & (self.name != "none")

    def series(self):
        """(時刻, 立っている木の割合)"""
        a = np.loadtxt(os.path.join(self.dir, "vegloss.csv"), delimiter=",", skiprows=1)
        return a[:, 0], a[:, 1] / a[0, 1]

    def half(self):
        t, s = self.series()
        k = np.flatnonzero(s < 0.5)
        return t[k[0]] if len(k) else np.nan

    def at(self, t):
        a, s = self.series()
        return s[np.searchsorted(a, t - 3.0)] if t < a[-1] else s[-1]

    def behind(self, t):
        """林の背後の (単位幅流量の平均・最大, 流速の平均・最大, 水深の平均)"""
        k = (self.x >= BEHIND[0]) & (self.x < BEHIND[1])
        h, u, v = (self.field(a, t)[:, k] for a in ("H", "u", "v"))
        s = np.hypot(u, v)
        return (h * u).mean(), (h * s).max(), s.mean(), s.max(), h.mean()

    def scour(self, t):
        """林の中の (平均の侵食 m, 林から出た砂 m³/m)"""
        d = (self.field("Z", 0) - self.field("Z", t))[self.forest]
        return d.mean(), d.sum() * self.dx ** 2 / mi.WIDTH

    def wood(self):
        """失われて流木になった立木の材積 (m³)。流木の台帳の、このモジュールから受け取った量の累積"""
        f = os.path.join(self.dir, "driftwood.csv")
        k = open(f, encoding="utf-8").readline().strip().split(",").index("rec_veg_m3")
        return np.loadtxt(f, delimiter=",", skiprows=1)[-1, k]

    def strips(self):
        """計算の終わりに残る帯の幅 (m) の並び"""
        s = self.standing(self.t_end)[:, (self.x >= 350) & (self.x < 400)].mean(axis=1) > 0.5
        out, a = [], None
        for i, v in enumerate(np.r_[s, False]):
            if v and a is None:
                a = i
            if not v and a is not None:
                out.append((i - a) * self.dx)
                a = None
        return out


# ---------------------------------------------------------------- 数表
def tables():
    print("# standing trees (% of the forest) at 3, 5, 10, 20 min, time when half of the trees are lost (s), mean scour in the "
          "forest at the end (m), sand that left the forest (m3/m), driftwood released (m3)")
    for c in mi.CASES[:2] + mi.LEVELS + mi.ROOTS + mi.STRIPS:
        if finished(c):
            r = Case(c)
            v = [100 * r.at(t) if t <= r.t_end else np.nan for t in (180, 300, 600, 1200)]
            d, q = r.scour(r.t_end)
            print(f"{c:24s} " + " ".join(f"{a:5.0f}" for a in v) + f" | {r.half():6.0f} | {d:6.2f} {q:7.0f} | "
                  f"{r.wood():6.0f}" + ("  strips " + " ".join(f"{a:g}" for a in r.strips()) if "floor" in c else ""))
    print("\n# behind the forest (x = 480-560 m): unit discharge mean / max of the cells (m2/s), speed mean / max (m/s), depth (m)")
    for c in SCEN:
        if finished(c):
            r = Case(c)
            for t in (180, 300, 600, 900, 1200):
                q, qm, s, sm, h = r.behind(t)
                print(f"{c:12s} {t:5d} s  {q:5.1f} / {qm:5.1f}   {s:5.2f} / {sm:5.2f}   {h:5.2f}")


# ---------------------------------------------------------------- 図
def draw_trees(ax, r, t, step=15.0, ms=1.7):
    """立っている木のセルを、輪郭と step m おきの点で示す"""
    s = r.standing(t)
    if s.any() and not s.all():
        ax.contour(r.x, r.y, s.astype(float), levels=[0.5], colors=C_TREE, linewidths=0.9)
    m = max(1, int(round(step / r.dx)))
    j, i = np.nonzero(s[m // 2::m, m // 2::m])
    ax.plot(r.x[m // 2::m][i], r.y[m // 2::m][j], ".", color=C_TREE, ms=ms, mew=0)


def fig_setup():
    x, _, z, sd, _ = mi.terrain(mi.DX_BASE, {"flat"})
    z, sd = z[0], sd[0]
    fig, ax = plt.subplots(figsize=(9.2, 3.6), constrained_layout=True)
    zb = np.maximum(z - sd, -9)
    ax.fill_between(x, -9, zb, facecolor="#d9d4cb", edgecolor="#a89f8f", lw=0.6, label=L("削れない地盤", "non-erodible ground"))
    ax.fill_between(x, zb, z, color=C_SAND, lw=0, label=L("削れる砂", "erodible sand"))
    ax.plot(x, z, color=C_BED, lw=1.2)
    k = x < 0
    ax.fill_between(x[k], z[k], 0, color=C_WATER, lw=0, label=L("初めの海面", "initial sea"))
    for tx in np.arange(F0 + 10, F1, 20):
        ax.plot([tx, tx], [np.interp(tx, x, z), np.interp(tx, x, z) + 11.0], color=C_TREE, lw=1.0, alpha=0.55)
    ax.text(0.5 * (F0 + F1), 14.0, L("海岸林(幅 300 m)", "coastal forest (300 m)"), ha="center", color=C_TREE)
    for c in ("none", "stand"):
        if finished(c):
            r = Case(c)
            e = (r.field("H", 600) + r.field("Z", 600)).mean(axis=0)
            ax.plot(r.x, e, color=SCEN[c][0], ls=SCEN[c][1], lw=2,
                    label=L("10 分の水面: ", "water surface at 10 min: ") + SCEN[c][2])
    ax.annotate("", xy=(-430, 4.0), xytext=(-590, 4.0), arrowprops=dict(arrowstyle="-|>", color="#1f66b8", lw=2.5))
    ax.text(-590, 4.7, L("長い波が\n入り続ける", "a long wave\nkeeps entering"), color="#1f66b8")
    ax.set_xlim(-600, 900)
    ax.set_ylim(-9, 15.5)
    ax.set_xlabel(L("汀線からの距離 x (m)", "distance from the shoreline x (m)"))
    ax.set_ylabel(L("標高 (m)", "elevation (m)"))
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", fontsize=8, ncol=5, frameon=False)
    savefig(fig, "setup.svg")


MAPS = [("loss", (120, 480, 540, 600, 660)), ("loss_floor_h110", (90, 120, 180, 240, 1200))]


def fig_maps():
    rows = [(c, ts) for c, ts in MAPS if finished(c)]
    if not rows:
        return
    fig, axs = plt.subplots(len(rows), 5, figsize=(12.6, 1.95 * len(rows)), sharex=True, sharey=True, squeeze=False,
                            constrained_layout=True)
    for i, (c, ts) in enumerate(rows):
        r = Case(c)
        for ax, t in zip(axs[i], ts):
            s = np.where(r.field("H", t) > 0.05, r.speed(t), np.nan)
            im = ax.pcolormesh(r.x, r.y, s, cmap="Blues", vmin=0, vmax=7, shading="nearest")
            draw_trees(ax, r, t)
            ax.set_xlim(60, 640)
            ax.set_ylim(0, mi.WIDTH)
            ax.set_aspect("equal")
            ax.set_title(L(f"{t / 60:g} 分、残り {100 * r.at(t):.0f} %", f"{t / 60:g} min, {100 * r.at(t):.0f} % standing"),
                         fontsize=8.5, loc="left")
            if i == len(rows) - 1:
                ax.set_xlabel("x (m)")
        e = mi.eta_ref(mi.parse_case(c)[2])
        floor = L("守られた林床", "protected floor") if "floor" in c else L("裸の砂の林床", "floor of bare sand")
        axs[i, 0].set_ylabel(f"{floor}\n" + L(f"基準水位 {e:g} m", f"reference level {e:g} m") + "\n\ny (m)")
    cb = fig.colorbar(im, ax=axs, shrink=0.75, pad=0.01, extend="max")
    cb.set_label(L("流速 (m/s)", "speed (m/s)"))
    axs[0, 0].plot([], [], ".", color=C_TREE, ms=5, label=L("立っている木", "standing\ntrees"))
    axs[0, 0].legend(loc="center right", fontsize=7, frameon=False, handletextpad=0.1, borderaxespad=0.1)
    savefig(fig, "maps.webp")


def fig_standing():
    fig, axs = plt.subplots(1, 2, figsize=(9.2, 3.6), sharey=True, constrained_layout=True)
    seen = {}
    for ax, fl, ttl in ((axs[0], "", L("(a) 裸の砂の林床", "(a) floor of bare sand")),
                        (axs[1], "_floor", L("(b) 守られた(掘れない)林床", "(b) protected floor (not eroded)"))):
        for e, col in LEVEL_COL.items():
            c = f"loss{fl}" + ("" if e == mi.ETA_REF else f"_h{round(10 * e)}")
            if finished(c):
                t, s = Case(c).series()
                seen[e] = ax.plot(t / 60, 100 * s, color=col, lw=2, label=f"{e:g} m")[0]
        ax.set_title(ttl, loc="left", fontsize=9)
        ax.set_xlabel(L("時間 (分)", "time (min)"))
        ax.set_xlim(0, mi.T_END / 60)
        ax.xaxis.set_major_locator(MultipleLocator(5))
        ax.set_ylim(0, 103)
        ax.grid(color="#e3e3e3", lw=0.6)
    axs[0].set_ylabel(L("立っている木 (%)", "standing trees (%)"))
    fig.legend([seen[e] for e in sorted(seen)], [f"{e:g} m" for e in sorted(seen)], loc="outside right center", frameon=False,
               title=L("沖の\n基準水位", "offshore\nreference\nlevel"))
    savefig(fig, "standing.svg")


def fig_behind():
    fig, axs = plt.subplots(1, 3, figsize=(10.6, 3.2), constrained_layout=True)
    note = L("。細線はセルの最大", "; thin: largest cell")
    lab = [L("(a) 単位幅流量 (m²/s)", "(a) unit discharge (m²/s)") + note, L("(b) 流速 (m/s)", "(b) speed (m/s)") + note,
           L("(c) 水深 (m)", "(c) depth (m)")]
    for c, (col, ls, name) in SCEN.items():
        if finished(c):
            r = Case(c)
            t = np.arange(0, r.last + 1) * r.dt_file
            b = np.array([r.behind(a) for a in t])
            for ax, k in zip(axs, (0, 2, 4)):
                ax.plot(t / 60, b[:, k], color=col, ls=ls, lw=2, label=name)
            for ax, k in zip(axs, (1, 3)):                          # 流れの集まりは、セルの最大に出る
                ax.plot(t / 60, b[:, k], color=col, ls=ls, lw=0.8)
    for ax, a in zip(axs, lab):
        ax.set_title(a, loc="left", fontsize=9)
        ax.set_xlabel(L("時間 (分)", "time (min)"))
        ax.set_xlim(0, mi.T_END / 60)
        ax.xaxis.set_major_locator(MultipleLocator(5))
        ax.yaxis.set_major_locator(MaxNLocator(5, integer=True))
        ax.set_ylim(0, None)
        ax.grid(color="#e3e3e3", lw=0.6)
    fig.legend(*axs[0].get_legend_handles_labels(), loc="outside lower center", ncol=4, frameon=False)
    savefig(fig, "behind.svg")


STRIP_LABEL = {"": L("基準", "base"), "s2": L("起伏の乱数 2", "undulation, seed 2"), "s3": L("起伏の乱数 3", "undulation, seed 3"),
               "s4": L("起伏の乱数 4", "undulation, seed 4"), "s5": L("起伏の乱数 5", "undulation, seed 5"),
               "flat": L("起伏なし", "no undulation"), "scat": L("起伏なし、強さがばらつく", "no undulation, strength varies"),
               "b0": L("残る抵抗 0", "residual drag 0"), "b10": L("残る抵抗 1(流れが変わらない)", "residual drag 1 (flow unchanged)"),
               "dx10": L("格子 10 m", "10 m grid"), "dx25": L("格子 2.5 m", "2.5 m grid")}


def fig_strips():
    cs = [("", "loss_floor_h110")] + [(k, f"loss_floor_h110_{k}_t10") for k in STRIP_LABEL if k]
    cs = [(k, c) for k, c in cs if finished(c)]
    if len(cs) < 2:
        return
    nc = 4
    nr = -(-len(cs) // nc)
    fig, axs = plt.subplots(nr, nc, figsize=(10.4, 2.75 * nr), sharex=True, sharey=True, squeeze=False, constrained_layout=True)
    cmap = ListedColormap(["#efe3c6", C_TREE])
    for ax, (k, c) in zip(axs.flat, cs):
        r = Case(c)
        s = np.where(r.forest, r.standing(600).astype(float), np.nan)
        ax.pcolormesh(r.x, r.y, s, cmap=cmap, vmin=0, vmax=1, shading="nearest")
        ax.set_xlim(F0, F1)
        ax.set_ylim(0, mi.WIDTH)
        ax.set_aspect("equal")
        ax.set_title(f"{STRIP_LABEL[k]}\n" + L(f"残り {100 * r.at(600):.0f} %", f"{100 * r.at(600):.0f} % standing"), loc="left",
                     fontsize=8.5)
    h = [plt.Rectangle((0, 0), 1, 1, color=C_TREE), plt.Rectangle((0, 0), 1, 1, color="#efe3c6")]
    names = [L("立っている", "standing"), L("失われた", "lost")]
    for ax in axs.flat[len(cs):]:
        ax.axis("off")
    if len(cs) < nr * nc:                                               # 凡例は空いた欄に置く
        axs.flat[len(cs)].legend(h, names, loc="center", frameon=False)
    else:
        fig.legend(h, names, loc="outside lower right", ncol=2, frameon=False)
    for ax in axs.flat[max(0, len(cs) - nc):len(cs)]:                   # 各列のいちばん下の欄
        ax.set_xlabel("x (m)")
        ax.tick_params(labelbottom=True)
    for ax in axs[:, 0]:
        ax.set_ylabel("y (m)")
    savefig(fig, "strips.webp")


def main():
    tables()
    fig_setup()
    fig_maps()
    fig_standing()
    fig_behind()
    fig_strips()


if __name__ == "__main__":
    main()
