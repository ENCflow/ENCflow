#!/usr/bin/env python3
"""rip_current の図と数表(事前に make run で全ケースを計算しておく)。

  figs/setup.webp           2 つの地形(砂州の溝・波状の汀線)の平面と、岸沖の断面(入力だけ。計算結果を使わない)
  figs/flow_bar.webp        砂州の溝: 平均流の速さと向き、波高(双方向の結合と片方向の結合)
  figs/flow_cusp.webp       波状の汀線: 同じ
  figs/profiles_bar.svg     砂州の溝: 離岸流の軸と砂州の上の岸沖の流速・波高・平均水位、谷の沿岸方向の流れ
  figs/profiles_cusp.svg    波状の汀線: 湾入部の軸とホーンの上の同じ量
  figs/history.svg          離岸流の最大流速と、離岸流の頭(0.1 m/s 以上の最も沖)の位置の時間変化(全ケース)
数表(標準出力): 離岸流・feeder 流・岸向きの流れ・波高・平均水位の指標。3 倍の幅のケース(bar_1w_wide)は中央の
離岸流で測り(座標 y は中央の 300 m を 0〜300 m に移す)、その両側の対称の線に接する行を「辺の行」とする。
引数 en で英語ラベル版を en/figs/ に描く(データと描画処理は共通)。計算結果がなければ setup.webp だけを描く。

流速は計算の出力の u・v(wf_flow = 2 では Lagrangian 平均流速 = 水の質量輸送の速さ)。流速計が測る Euler 平均流速は
u − Wsx(Wsx は Stokes 輸送の速さ。f_wf_outdiag = 1 で出力)。v は南が正なので、北向きを正にして描く。
図は test/Scripts/figsave.py で保存する(リポジトリの外にコピーして見つからないときは PNG で保存する)。
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_init as M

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


C1, C2, C3, C4 = "#257de0", "#f47230", "#00b894", "#6a4ce2"    # 双方向・片方向・格子 2.5 m・3 倍の幅
WET = 0.01                                     # 濡れているとみなす水深 (m)
XLIM = (520.0, -40.0)                          # 図の岸沖の範囲(左が沖)
DEPTHS = [1.5, 2.5, 4, 6, 8]                   # 平面図に描く静水深の等値線 (m)(砂州の頂は 1.0 m)
XLAB = T("平均の汀線からの沖向きの距離 x_s (m)", "distance offshore of the mean shoreline x_s (m)")
STEPS = ["0000", "0001", "0002", "0003", "0004", "0005", "0006"]   # dt_file = 600 s ごと


def label(case):
    return {"bar": T("双方向の結合", "two-way coupling"),
            "bar_1w": T("片方向の結合", "one-way coupling"),
            "bar_dx25": T("双方向の結合、格子 2.5 m", "two-way coupling, 2.5 m grid"),
            "cusp": T("双方向の結合", "two-way coupling"),
            "cusp_1w": T("片方向の結合", "one-way coupling"),
            "bar_1w_wide": T("片方向の結合、3 倍の幅", "one-way coupling, 3 times wider")}[case]


def color(case):
    if case.endswith("_wide"):
        return C4
    return C3 if case.endswith("dx25") else (C2 if case.endswith("_1w") else C1)


class Run:
    def __init__(self, case):
        self.case = case
        self.kind, self.dx, _ = M.ALL[case]
        n = M.width(case)
        self.nx, self.ny, xs, ys = M.dims(self.kind, self.dx, n)
        y0 = M.LY * (n // 2)                     # 中央の離岸流の区間の南の端(幅 1 倍では 0)
        self.xs, self.y = np.array(xs), np.array(ys) - y0
        self.dir = "result_" + case
        self.ok = os.path.exists(os.path.join(self.dir, "E9998.bil"))
        jy = lambda y: int(round((n * M.LY - (y + y0)) / self.dx - 0.5))   # 行の中心が y(移した座標)の行
        h = 0.5 * self.dx
        self.axis = [jy(M.YC + h), jy(M.YC - h)]          # y = 150 m を挟む 2 行(離岸流の軸・湾入部の中央)
        self.edge = [jy(M.LY - h), jy(h)]                 # 対称の線 y = 0・300 m に接する行(砂州の上・ホーン)

    def read(self, name, step="9998"):
        p = os.path.join(self.dir, "%s%s.bil" % (name, step))
        return np.fromfile(p, dtype="<f4").reshape(self.ny, self.nx).astype(float)

    def fields(self, step="9998"):
        f = {k: self.read(k, step) for k in ("E", "H", "u", "v", "Wh", "Wsx", "Wsy")}
        f["wet"] = f["H"] > WET
        f["uE"] = f["u"] - f["Wsx"]
        return f

    def line(self, a, rows):
        return a[rows].mean(axis=0)


def z_of(kind, dx):
    nx, ny, xs, ys = M.dims(kind, dx)
    f = M.z_bar if kind == "bar" else M.z_cusp
    return np.array([[f(x, y) for x in xs] for y in ys]), np.array(xs), np.array(ys)


def extent(xs, ys, dx):
    return (xs[0] + dx / 2, xs[-1] - dx / 2, ys[-1] - dx / 2, ys[0] + dx / 2)


# ---- 地形(入力だけ)
def fig_setup():
    fig = plt.figure(figsize=(12.5, 6.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1.0], hspace=0.32, wspace=0.30)
    titles = {"bar": T("(a) 砂州の溝(ケース bar)", "(a) Channel in a bar (case bar)"),
              "cusp": T("(b) 波状の汀線(ケース cusp)", "(b) Wavy shoreline (case cusp)")}
    for col, kind in enumerate(("bar", "cusp")):
        z, xs, ys = z_of(kind, M.DX)
        ax = fig.add_subplot(gs[0, col])
        depth = np.where(z < 0, -z, np.nan)
        im = ax.imshow(depth, extent=extent(xs, ys, M.DX), cmap="Blues", vmin=0, vmax=12, aspect="equal",
                       interpolation="nearest")
        ax.set_facecolor("#e6dccb")
        cs = ax.contour(xs, ys, -z, levels=DEPTHS, colors="0.25", linewidths=0.6)
        ax.clabel(cs, fmt="%g m", fontsize=7)
        ax.contour(xs, ys, z, levels=[0], colors="k", linewidths=1.2)
        ax.axhline(150, color=C1, lw=1.0, ls="--")
        ax.set_xlim(*XLIM); ax.set_ylim(0, 300)
        ax.set_title(titles[kind], fontsize=10)
        ax.text(0.02, 0.96, T("波 →", "waves →"), transform=ax.transAxes, fontsize=9, va="top", ha="left",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8))
        ax.set_xlabel(XLAB)
        ax.set_ylabel(T("沿岸方向 y (m)", "alongshore y (m)"))
        cb = fig.colorbar(im, cax=ax.inset_axes([1.02, 0.0, 0.025, 1.0]))
        cb.set_label(T("静水深 (m)", "still-water depth (m)"))
        # 断面
        axp = fig.add_subplot(gs[1, col])
        if kind == "bar":
            rows = [(150.0, T("溝の中心 y = 150 m", "channel centre y = 150 m"), C1),
                    (0.0, T("砂州 y = 0・300 m", "bar y = 0, 300 m"), C2)]
        else:
            rows = [(150.0, T("湾入部 y = 150 m", "embayment y = 150 m"), C1),
                    (0.0, T("ホーン y = 0・300 m", "horn y = 0, 300 m"), C2)]
        f = M.z_bar if kind == "bar" else M.z_cusp
        xx = np.linspace(-80, 520, 601)
        for yv, lab, c in rows:
            axp.plot(xx, [f(x, yv) for x in xx], color=c, lw=2, label=lab)
        axp.axhline(0, color="0.5", lw=0.8)
        axp.text(500, 0.15, T("静水面", "still water level"), fontsize=8, color="0.35", ha="left")
        axp.set_xlim(*XLIM); axp.set_ylim(-11, 2.5)
        axp.set_xlabel(XLAB)
        axp.set_ylabel(T("地盤高 z (m)", "bed elevation z (m)"))
        axp.grid(alpha=0.3); axp.legend(fontsize=8, loc="lower left")
        axp.set_title(T("(c) 岸沖の断面(砂州の溝)", "(c) Cross-shore sections (channel in a bar)") if kind == "bar"
                      else T("(d) 岸沖の断面(波状の汀線)", "(d) Cross-shore sections (wavy shoreline)"), fontsize=10)
    save(fig, "setup.webp")


# ---- 流れと波高の平面
def fig_flow(kind, runs):
    pair = [runs[kind], runs[kind + "_1w"]]
    fig, axs = plt.subplots(2, 2, figsize=(13.0, 7.4), constrained_layout=True)
    letters = "abcd"
    for col, r in enumerate(pair):
        f = r.fields()
        z = r.read("Z", "0000")
        ext = extent(r.xs, r.y, r.dx)
        spd = np.where(f["wet"], np.hypot(f["u"], f["v"]), np.nan)
        wh = np.where(f["wet"], f["Wh"], np.nan)
        for row, (fld, cmap, vmax, unit) in enumerate(((spd, "Blues", 1.0, T("平均流の速さ (m/s)", "mean-flow speed (m/s)")),
                                                         (wh, "Purples", 1.4, T("有義波高 H_m0 (m)", "significant wave height H_m0 (m)")))):
            ax = axs[row, col]
            im = ax.imshow(fld, extent=ext, cmap=cmap, vmin=0, vmax=vmax, aspect="equal", interpolation="nearest")
            ax.set_facecolor("#e6dccb")
            cs = ax.contour(r.xs, r.y, -z, levels=DEPTHS, colors="0.35", linewidths=0.5)
            ax.clabel(cs, fmt="%g m", fontsize=6)
            ax.contour(r.xs, r.y, z, levels=[0], colors="k", linewidths=1.0)
            if row == 0:
                s = 3
                sel = f["wet"][::s, ::s]
                X, Y = np.meshgrid(r.xs[::s], r.y[::s])
                sel &= np.hypot(f["u"], f["v"])[::s, ::s] > 0.03       # 遅い所の矢印は描かない
                U = np.where(sel, -f["u"][::s, ::s], np.nan)          # x_s は東へ減る
                V = np.where(sel, -f["v"][::s, ::s], np.nan)          # v は南が正
                q = ax.quiver(X, Y, U, V, angles="xy", scale_units="xy", scale=0.03, width=0.0025, color="k")
                ax.quiverkey(q, 0.86, 1.03, 0.5, "0.5 m/s", labelpos="E", fontproperties={"size": 8})
            ax.set_xlim(*XLIM); ax.set_ylim(0, 300)
            name = {"bar": T("砂州の溝", "channel in a bar"), "cusp": T("波状の汀線", "wavy shoreline")}[kind]
            ax.set_title("(%s) %s、%s" % (letters[row * 2 + col], name, label(r.case)) if not EN else
                         "(%s) %s, %s" % (letters[row * 2 + col], name, label(r.case)), fontsize=10, loc="left")
            ax.set_xlabel(XLAB + T("  [波は左から]", "  [waves come from the left]"))
            ax.set_ylabel(T("沿岸方向 y (m)", "alongshore y (m)"))
            cb = fig.colorbar(im, cax=ax.inset_axes([1.02, 0.0, 0.025, 1.0]))
            cb.set_label(unit)
    save(fig, "flow_%s.webp" % kind)


# ---- 岸沖の断面と谷の沿岸方向の流れ
def fig_profiles(kind, runs):
    cases = [c for c in (kind, kind + "_1w", kind + "_dx25", kind + "_1w_wide") if c in runs]
    fig, axs = plt.subplots(2, 2, figsize=(12.0, 8.2), constrained_layout=True)
    ax_u, ax_h, ax_e, ax_v = axs[0, 0], axs[0, 1], axs[1, 0], axs[1, 1]
    lab_ax = {"bar": T("離岸流の軸 y = 150 m", "rip axis y = 150 m"), "cusp": T("湾入部の軸 y = 150 m", "embayment axis y = 150 m")}[kind]
    lab_ed = {"bar": T("砂州の上 y = 0・300 m", "over the bar y = 0, 300 m"), "cusp": T("ホーン y = 0・300 m", "horn y = 0, 300 m")}[kind]
    for c in cases:
        r = runs[c]
        f = r.fields()
        wet_ax = f["wet"][r.axis].all(axis=0)
        wet_ed = f["wet"][r.edge].all(axis=0)
        ua = np.where(wet_ax, -r.line(f["u"], r.axis), np.nan)
        wide = c.endswith("_wide")                   # 片方向の結合の線と重なるので、上に破線で描く
        ax_u.plot(r.xs, ua, color=color(c), lw=1.4 if wide else 2, ls=(0, (5, 3)) if wide else "-", zorder=3 if wide else 2,
                  label=T("沖向きの流速 −u(Lagrangian)、", "offshore velocity −u (Lagrangian), ") + label(c))
        if c == kind:
            ue = np.where(wet_ax, -r.line(f["uE"], r.axis), np.nan)
            ax_u.plot(r.xs, ue, color=color(c), lw=1.2, ls=":", label=T("沖向きの流速 −u^E(Euler)、", "offshore velocity −u^E (Eulerian), ") + label(c))
            ued = np.where(wet_ed, -r.line(f["u"], r.edge), np.nan)
            ax_u.plot(r.xs, ued, color=color(c), lw=1.2, ls="--", label=lab_ed + T("の −u、", ", −u, ") + label(c))
        if c.endswith("dx25") or c.endswith("_wide"):
            continue
        for rows, ls, lab, wet in ((r.axis, "-", lab_ax, wet_ax), (r.edge, "--", lab_ed, wet_ed)):
            ax_h.plot(r.xs, np.where(wet, r.line(f["Wh"], rows), np.nan), color=color(c), lw=1.8 if ls == "-" else 1.2,
                      ls=ls, label="%s、%s" % (lab, label(c)) if not EN else "%s, %s" % (lab, label(c)))
            ax_e.plot(r.xs, np.where(wet, r.line(f["E"], rows), np.nan) * 100, color=color(c), lw=1.8 if ls == "-" else 1.2,
                      ls=ls, label="%s、%s" % (lab, label(c)) if not EN else "%s, %s" % (lab, label(c)))
        # 谷(砂州の岸側)・汀線の沖の沿岸方向の流れ: 最大の |v| の列で、北向きを正に
        vmask = np.where(f["wet"], np.abs(f["v"]), 0.0)
        jm, im_ = np.unravel_index(np.argmax(vmask), vmask.shape)
        ax_v.plot(r.y, np.where(f["wet"][:, im_], -f["v"][:, im_], np.nan), color=color(c), lw=1.8,
                  label=T("x_s = %.1f m(最大の |v| の列)、%s" % (r.xs[im_], label(c)),
                          "x_s = %.1f m (column of the largest |v|), %s" % (r.xs[im_], label(c))))
    ax_u.axhline(0, color="0.5", lw=0.8)
    ax_u.set_ylabel(T("沖向きの流速 (m/s)", "offshore velocity (m/s)"))
    ax_u.set_title(T("(a) 岸沖の流速(負は岸向き)", "(a) Cross-shore velocity (negative = onshore)"), fontsize=10, loc="left")
    ax_h.set_ylabel(T("有義波高 H_m0 (m)", "significant wave height H_m0 (m)"))
    ax_h.set_title(T("(b) 波高", "(b) Wave height"), fontsize=10, loc="left")
    ax_e.set_ylabel(T("平均水位 (cm)", "mean water level (cm)"))
    ax_e.set_title(T("(c) 平均水位(静水面 0 から)", "(c) Mean water level (above still water)"), fontsize=10, loc="left")
    for ax in (ax_u, ax_h, ax_e):
        ax.set_xlim(*XLIM)
        ax.set_xlabel(XLAB)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7.5, loc="best")
    ax_v.axhline(0, color="0.5", lw=0.8)
    ax_v.axvline(150, color="0.5", lw=0.8, ls=":")
    ax_v.set_xlim(0, 300)
    ax_v.set_xlabel(T("沿岸方向 y (m)", "alongshore y (m)"))
    ax_v.set_ylabel(T("北向きの流速 −v (m/s)", "northward velocity −v (m/s)"))
    ax_v.set_title(T("(d) 沿岸方向の流れ(中央 y = 150 m へ集まる)", "(d) Alongshore flow (converging on y = 150 m)"), fontsize=10, loc="left")
    ax_v.grid(alpha=0.3); ax_v.legend(fontsize=7.5, loc="best")
    save(fig, "profiles_%s.svg" % kind)


def rip_max(r, f):
    """軸の 2 行の平均の、沖向きの流速の最大(m/s)とその位置 x_s。"""
    ua = np.where(f["wet"][r.axis].all(axis=0), -r.line(f["u"], r.axis), -np.inf)
    i = int(np.argmax(ua))
    return ua[i], r.xs[i]


def reach_of(r, f):
    """軸の 2 行の平均の沖向きの流速が 0.1 m/s 以上の、最も沖の x_s (m)。"""
    ua = np.where(f["wet"][r.axis].all(axis=0), -r.line(f["u"], r.axis), 0.0)
    return r.xs[ua > 0.1].max() if (ua > 0.1).any() else float("nan")


def fig_history(runs):
    fig, (ax, axr) = plt.subplots(1, 2, figsize=(12.0, 4.2), constrained_layout=True)
    for c, r in runs.items():
        t, um, rr = [], [], []
        for k, st in enumerate(STEPS):
            if not os.path.exists(os.path.join(r.dir, "u%s.bil" % st)):
                continue
            f = {"u": r.read("u", st), "H": r.read("H", st)}
            f["wet"] = f["H"] > WET
            t.append(k * 600 / 60.0); um.append(rip_max(r, f)[0]); rr.append(reach_of(r, f) if k > 0 else np.nan)
        ls = "--" if r.kind == "cusp" else ("-." if c.endswith("_wide") else "-")
        name = {"bar": T("砂州の溝", "channel in a bar"), "cusp": T("波状の汀線", "wavy shoreline")}[r.kind]
        lab = "%s、%s" % (name, label(c)) if not EN else "%s, %s" % (name, label(c))
        ax.plot(t, um, color=color(c), ls=ls, marker="o", ms=4, lw=1.6, label=lab)
        axr.plot(t, rr, color=color(c), ls=ls, marker="o", ms=4, lw=1.6, label=lab)
    ax.set_ylabel(T("離岸流の軸の最大の沖向きの流速 (m/s)", "largest offshore velocity on the axis (m/s)"))
    ax.set_ylim(0, None)
    ax.set_title(T("(a) 離岸流の最大", "(a) Peak rip velocity"), fontsize=10, loc="left")
    axr.set_ylabel(T("沖向きの流速が 0.1 m/s 以上の最も沖の x_s (m)", "farthest x_s with offshore velocity ≥ 0.1 m/s (m)"))
    axr.set_ylim(0, 800)
    axr.set_title(T("(b) 離岸流の頭の位置(沖の辺は x_s = 800 m)", "(b) Position of the rip head (offshore edge at x_s = 800 m)"),
                  fontsize=10, loc="left")
    for a in (ax, axr):
        a.set_xlabel(T("時刻 (分)", "time (min)"))
        a.set_xlim(0, 60)
        a.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
    save(fig, "history.svg")


def table(runs):
    print("case          rip u^L(m/s) at x_s  u^E(m/s)  reach(m)  feeder|v|(m/s) at (x_s,y)  onshore u(m/s) edge  "
          "Hm0 x_s=120 axis/edge  setup max axis/edge (cm)")
    for c, r in runs.items():
        f = r.fields()
        um, xm = rip_max(r, f)
        ue = np.where(f["wet"][r.axis].all(axis=0), -r.line(f["uE"], r.axis), -np.inf).max()
        reach = reach_of(r, f)
        vabs = np.where(f["wet"], np.abs(f["v"]), 0.0)
        vabs[:min(r.edge)] = 0.0                     # 中央の区間(対称の線の間)だけ
        vabs[max(r.edge) + 1:] = 0.0
        jm, im_ = np.unravel_index(np.argmax(vabs), vabs.shape)
        ued = np.where(f["wet"][r.edge].all(axis=0), r.line(f["u"], r.edge), -np.inf).max()
        i120 = int(np.argmin(np.abs(r.xs - 120.0)))
        ha, he = r.line(f["Wh"], r.axis)[i120], r.line(f["Wh"], r.edge)[i120]
        ea = np.where(f["wet"][r.axis].all(axis=0), r.line(f["E"], r.axis), -np.inf).max()
        ee = np.where(f["wet"][r.edge].all(axis=0), r.line(f["E"], r.edge), -np.inf).max()
        print("%-12s  %6.3f at %5.1f     %6.3f   %6.1f    %6.3f at (%5.1f, %5.1f)     %6.3f            "
              "%5.2f / %5.2f          %5.1f / %5.1f" % (c, um, xm, ue, reach, vabs[jm, im_], r.xs[im_], r.y[jm], ued, ha, he,
                                                       ea * 100, ee * 100))


def main():
    fig_setup()
    runs = {c: Run(c) for c in M.ALL}
    runs = {c: r for c, r in runs.items() if r.ok}
    if not runs:
        print("result_<case>/ not found; run make run first (only the setup figure was drawn)")
        return
    for kind in ("bar", "cusp"):
        if kind in runs and kind + "_1w" in runs:
            fig_flow(kind, runs)
            fig_profiles(kind, runs)
    fig_history(runs)
    if not EN:
        table(runs)


if __name__ == "__main__":
    main()
