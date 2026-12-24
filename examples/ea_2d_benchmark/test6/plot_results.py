#!/usr/bin/env python3
"""ea_2d_benchmark/test6(建物に当たるダム破壊の流れ)の図と数表

  python3 plot_results.py [en|tables]     図(引数なしは figs/ へ日本語、en は en/figs/ へ英語)か、数表(標準出力)

  overview.webp   6A の 10 秒後の水深と流速、G2・G4・G6 の水深(入口のページにも載せる)
  depth.webp      6A の水深の、1〜20 秒後の分布
  froude.webp     6A のフルード数の、3・10 秒後の分布
  series6a.svg    6A の水深と流速(計測と)
  series6b.svg    6B の水深と流速
  scale.svg       6A と 6B を、相似の時間と大きさにそろえて重ねたもの
  gate.svg        貯水池の水深の下がり方と、門の流量係数(壁の角の規則 f_opening_dynamic = 4 の結果も)
  sens.svg        感度(格子間隔・近傍の数・移流項・支配方程式)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import eafig as ef  # noqa: E402
from eafig import L, plt  # noqa: E402

A6, B6 = ea2d.Case(HERE), ea2d.Case(HERE, "6b")
PTS = ea2d.points("6A")
CASES = (("6a_dx0p05", L("格子 0.05 m", "grid 0.05 m"), ef.C_DX), ("6a_4nb", L("4 近傍", "4 neighbours"), "#7fd9c4"),
         ("6a_adv2", L("移流項: 1 次精度の風上", "advection: 1st-order upwind"), ef.C_SCH), ("6a_li", L("局所慣性方程式", "local inertia"), ef.C_EQ))
CORNER = ("6a_corner", L("角の規則(f_opening_dynamic = 4)", "corner rule (f_opening_dynamic = 4)"), "#008a17")     # gate.svg と数表だけに載せる
MEAS = L("計測(模型実験)", "measured (laboratory model)")
SOL = L("独立の 2 次元の解", "independent 2-D solution")
WIN = (-2.4, 9.4, -1.8, 1.8)
T1, T2 = 5, 26                                                # 門の流量係数を求める時間 (s。6B は √20 倍)


def measured():
    out = {}
    for r in ea2d.table("test6a_measured.csv"):
        out.setdefault(("6A", r["point"], r["what"]), []).append((float(r["t_s"]) / 60, float(r["value"])))
    return {k: np.array(v).T for k, v in out.items()}


def coefficient(t, h, sc=1, t1=T1, t2=T2):
    """貯水池(面積 A)の水深 h(t) の、t1〜t2 s の下がり方から求めた門の流量係数 C。-A dh/dt = 1.705 C b h^1.5(sc = 寸法の倍率)"""
    a, b = np.interp((t1 * sc**0.5, t2 * sc**0.5), t, h)
    return 2 * 6.8 * 3.6 * sc**2 / (1.705 * sc) * (b**-0.5 - a**-0.5) / ((t2 - t1) * sc**0.5)


def pool_depth(c, sc=1):
    """分布の出力から求めた、貯水池の水面の高さの平均 (時刻 s, 底からの高さ m)。側壁ぎわの、水面より高いセルは除く"""
    g, z = c.grid
    k, n, h = (g.X < -0.8 * sc) & (z < 0.2 * sc), 1, [0.4 * sc]
    while c.at(n * c.dt_file) is not None:
        h.append(float((c.at(n * c.dt_file) + z)[k].mean()))
        n += 1
    return np.arange(n) * c.dt_file, np.array(h)


def solution(dx):
    return ea2d.read_reference(HERE, "gate_dx%g" % dx)


def figures():
    g, z = A6.grid
    M, run = measured(), [(A6.points, ef.C_CALC)]
    kw = dict(win=WIN, exag=0, hmin=1e-3, at=(0.055, 0.035))
    speed = lambda t: np.where(A6.at(t) > 2e-3, A6.at(t, "V"), 0)
    fig = plt.figure(figsize=(9.6, 4.9))
    for n, (f, cm, v, t, u) in enumerate(((A6.at(10), ef.BLUES, 0.15, L("10 秒後の水深(6A)", "depth after 10 s (6A)"), "(m)"), (speed(10), ef.ORANGES, 2.4, L("10 秒後の流速(6A)", "speed after 10 s (6A)"), "(m/s)"))):
        a = fig.add_axes((0.0 + 0.505 * n, 0.55, 0.485, 0.4))
        im = ef.plan(a, g, z, f, vmax=v, cmap=cm, pts=PTS, bar=1 if n == 0 else None, title=t, offset={"G6": (3, 3)}, label=n == 0, **kw)
        ef.colorbar(fig, im, a, u, aspect=40, fraction=0.05, pad=0.03)
    for n, k in enumerate((("6A", "G2", "level"), ("6A", "G4", "speed"), ("6A", "G6", "level"))):
        b = fig.add_axes((0.035 + 0.335 * n, 0.08, 0.285, 0.29))
        ef.panel(b, k, run, meas=M.get(k), xlim=(0, 30 if n < 2 else 60))
        b.set_xlabel(L("時間 (s)", "time (s)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    fig.legend(handles=ef.handles(meas=MEAS), loc="upper center", bbox_to_anchor=(0.5, 0.475), ncol=3, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "overview.webp")

    ef.maps("depth.webp", g, z, [(L("%d 秒後", "%d s") % t, A6.at(t)) for t in (1, 2, 3, 5, 10, 20)], L("水深 (m)", "depth (m)"), 2, 4.7, 0.2, pts=PTS, bar=1, **kw)

    fig, axs = plt.subplots(2, 2, figsize=(9.6, 3.9), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, h_pad=0.03)
    for n, t in enumerate((3, 10)):
        h, v = A6.at(t), speed(t)
        iv = ef.plan(axs[0, n], g, z, v, vmax=2.4, cmap=ef.ORANGES, title=L("%d 秒後の流速 (m/s)", "speed, %d s (m/s)") % t, bar=1 if n == 0 else None, **kw)
        ir = ef.plan(axs[1, n], g, z, v / np.sqrt(ea2d.G * np.maximum(h, 1e-3)), vmin=0, vmax=2, cmap=plt.get_cmap("RdBu_r"), title=L("%d 秒後のフルード数(赤 = 射流、青 = 常流)", "Froude number, %d s (red: supercritical, blue: subcritical)") % t, **kw)
    ef.colorbar(fig, iv, axs[0], "(m/s)", orientation="vertical", aspect=14, fraction=0.03)
    ef.colorbar(fig, ir, axs[1], "Fr", orientation="vertical", aspect=14, fraction=0.03)
    ef.savefig(fig, "froude.webp")

    ef.sheet("series6a.svg", ea2d.keys_of("6A"), run, nc=3, w=3.2, legend=ef.handles(meas=MEAS), meas=M)
    ef.sheet("series6b.svg", ea2d.keys_of("6B"), [(B6.points, ef.C_CALC)], nc=3, w=3.2, legend=ef.handles())

    fig, axs = plt.subplots(1, 3, figsize=(9.6, 2.5))
    for a, (n, q) in zip(axs, (("G2", "h"), ("G4", "h"), ("G6", "h"))):
        for c, sc, col, lab in ((A6, 1, "#84b9f3", L("6A(n = 0.01)", "6A (n = 0.01)")), (B6, 20, "#0e3d7e", L("6B(n = 0.05)を 1/20 に縮めたもの", "6B (n = 0.05) scaled by 1/20"))):
            s = c.points[n]
            k = s["t"] * 60 / sc**0.5 <= 60
            a.plot(*ef.thin(s["t"][k] * 60 / sc**0.5, s[q][k] / sc, 500), color=col, lw=1.4, label=lab)
        a.set_xlim(0, 60)
        a.set_ylim(0, None)
        ef.tidy(a, L("%s  水深 (m)", "%s  depth (m)") % n, L("時間 (s。6B は 1/√20 倍)", "time (s; 6B: × 1/√20)"))
    fig.tight_layout(w_pad=0.9, rect=(0, 0, 1, 0.91))
    fig.legend(*axs[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, fontsize=8.5, borderaxespad=0.1)
    ef.savefig(fig, "scale.svg")

    if not ea2d.complete(HERE, [c for c, *_ in CASES + (CORNER,)], "gate.svg, sens.svg"):
        return
    fig, axs = plt.subplots(2, 2, figsize=(9.6, 3.6), width_ratios=(1, 1.15), height_ratios=(1, 1.15))
    [v.remove() for v in axs[:, 0]]
    a = fig.add_subplot(axs[0, 0].get_gridspec()[:, 0])
    k, r = ("6A", "G6", "level"), solution(0.025)
    ef.panel(a, k, run + [(ea2d.Case(HERE, CORNER[0]).points, CORNER[2])], ref=(r["t_s"] / 60, r["h_G6"]), meas=M[k], xlim=(0, 30), ylim=(0.12, 0.5))
    a.set_xlabel(L("時間 (s)", "time (s)"), color=ef.C_NOTE, labelpad=1, fontsize=8)
    a.legend(handles=ef.handles(ref=SOL, meas=MEAS, runs=[(L("ENCflow、", "ENCflow, ") + CORNER[1], CORNER[2])]), fontsize=7.5, frameon=False, loc="upper right")
    for b, rows, t in zip(axs[:, 1], gate_rows(), (L("門の流量係数 C: G6 の水深の下がり方(5〜26 秒)から", "discharge coefficient C of the gate, from the depth at G6 (5–26 s)"),
                                                   L("同: 貯水池の平均の水位の下がり方(5〜30 秒)から", "the same, from the mean level of the reservoir (5–30 s)"))):
        for n, (lab, c, col, lo, hi) in enumerate(rows):
            if lo:
                b.plot([lo, hi], [n, n], color=ef.C_FULL, lw=8, solid_capstyle="butt")
                b.annotate("%.2f–%.2f" % (lo, hi), (hi, n), xytext=(6, 0), textcoords="offset points", fontsize=7.5, va="center", color=ef.C_NOTE)
            else:
                b.plot(c, n, "o", ms=6, color=col, mec="white", mew=0.7, zorder=3)
                b.annotate("%.2f" % c, (c, n), xytext=(6, 0), textcoords="offset points", fontsize=7.5, va="center", color=ef.C_NOTE)
        b.set_yticks(range(len(rows)), [v[0] for v in rows], fontsize=7.5, color=ef.C_REF)
        b.set_ylim(len(rows) - 0.4, -0.6)
        b.set_xlim(0.75, 1.05)
        ef.tidy(b, t)
    fig.tight_layout(w_pad=1.2)
    ef.savefig(fig, "gate.svg")

    v = [(ea2d.Case(HERE, c).points, n, col) for c, n, col in CASES]
    K = [("6A", "G2", "level"), ("6A", "G4", "level"), ("6A", "G6", "level"), ("6A", "G4", "speed")]
    ef.sheet("sens.svg", K, [(p, col) for p, _, col in v] + run, nc=4, hgt=2.0, ncol=4, legend=ef.handles(meas=MEAS, runs=[(n, col) for _, n, col in v]), meas=M, lims={k: ((0, 30), None) for k in K})


def gate_rows():
    """門の流量係数の表の行 [(名前, C, 色, 幅の下限, 上限)]。G6 の水深から求めたものと、貯水池の平均の水位から求めたもの(6A)"""
    g6, mean, corner = [], [], ea2d.Case(HERE, CORNER[0])
    for t, c, sc in (("6A", A6, 1), ("6B", B6, 20)):
        s, (T, _, F) = c.points["G6"], ea2d.BANDS[t, "G6", "level"]
        if t == "6A":
            m = measured()["6A", "G6", "level"]
            g6.append((L("6A  計測", "6A  measured"), coefficient(m[0] * 60, m[1]), ef.C_REF, 0, 0))
        g6.append((t + L("  参加モデルの幅", "  range of the models"), 0, 0, coefficient(T * 60, F[:, 1], sc), coefficient(T * 60, F[:, 0], sc)))
        if t == "6A":
            r = solution(0.025)
            g6.append((L("6A  独立の 2 次元の解", "6A  independent 2-D solution"), coefficient(r["t_s"], r["h_G6"]), ef.C_REF, 0, 0))
        g6.append((t + "  ENCflow", coefficient(s["t"] * 60, s["h"], sc), ef.C_CALC, 0, 0))
        if t == "6A" and corner.done:
            s = corner.points["G6"]
            g6.append((L("6A  ENCflow、角の規則", "6A  ENCflow, corner rule"), coefficient(s["t"] * 60, s["h"], sc), CORNER[2], 0, 0))
    for dx in (0.1, 0.05, 0.025):
        r = solution(dx)
        mean.append((L("独立の 2 次元の解(格子 %g m)", "independent 2-D solution (%g m)") % dx, coefficient(r["t_s"], r["h_mean"], 1, 5, 30), ef.C_REF, 0, 0))
    mean.append(("ENCflow", coefficient(*pool_depth(A6), 1, 5, 30), ef.C_CALC, 0, 0))
    for n, lab, col in ((CORNER[0], L("角の規則", "corner rule"), CORNER[2]),) + CASES[:3]:
        r = ea2d.Case(HERE, n)
        if r.done:
            mean.append(("ENCflow, " + lab, coefficient(*pool_depth(r), 1, 5, 30), col, 0, 0))
    return g6, mean


def tables():
    P = {"6A": A6.points, "6B": B6.points}
    ea2d.series_table(["6A", "6B"], P)
    for t, c, sc in (("6A", A6, 1), ("6B", B6, 20)):
        a, b = c.volume("H0000"), c.volume("H9998")
        print("water balance %s: at the start %.3f m3, at the end %.3f, relative error %+.1e" % (t, a, b, b / a - 1))
    corner = ea2d.Case(HERE, CORNER[0])
    print("difference from the measurements between 2 and 30 s (m, m/s): RMS and mean of ENCflow (%s); RMS of the middle of the range of the models; mean of the measurements"
          % ("the default, and with f_opening_dynamic = 4" if corner.done else "the default"))
    for k, (t, y) in sorted(measured().items(), key=lambda v: v[0][::-1]):
        w, (T, _, F) = t * 60 > 2, ea2d.BANDS.get(k, (None,) * 3)
        D = [(np.interp(t, p[k[1]]["t"], p[k[1]][k[2]]) - y)[w] for p in [P["6A"]] + [corner.points] * corner.done]
        r = [np.sqrt(np.mean((np.interp(t, T, F.mean(1)) - y)[w]**2))] if T is not None else [np.nan]
        print("  %s %-6s" % k[1:], "".join("rms %.4f  mean %+.4f   " % (np.sqrt((d**2).mean()), d.mean()) for d in D) + "middle of the models %.4f   mean measured %.3f" % (r[0], y[w].mean()))
    for t, rows in zip(("the depth at G6 between %d and %d s (6B: × sqrt 20)" % (T1, T2), "the mean level of the reservoir between 5 and 30 s"), gate_rows()):
        print("discharge coefficient C of the gate, Q = 1.705 C b H^1.5, from " + t)
        for lab, c, _, lo, hi in rows:
            print("  %-46s %s" % (lab, "%.3f to %.3f" % (lo, hi) if lo else "%.3f" % c))
    for lab, sc in (("6a_li", 1), ("6b_li", 20)):
        r = ea2d.Case(HERE, lab)
        if r.done:
            print("  %s, from the depth at G6: %.3f" % (lab, coefficient(r.points["G6"]["t"] * 60, r.points["G6"]["h"], sc)))
    print("time (s) at which the jump passes G2 (depth above 0.07 m, after 5 s), and C from the mean level between 5 and 30 s")
    for lab, r in [("default", A6)] + [(c, ea2d.Case(HERE, c)) for c, *_ in CASES + (CORNER,)]:
        if r.done:
            t, h = r.points["G2"]["t"] * 60, r.points["G2"]["h"]
            print("  %-10s %5.1f  %.3f" % (lab, t[(t > 5) & (h > 0.07)][0], coefficient(*pool_depth(r), 1, 5, 30)))
    W = [(a, a + 5) for a in range(5, 30, 5)]
    print("the same from the mean level, in windows of 5 s from 5 s:")
    for lab, v in [("ENCflow", pool_depth(A6))] + [("independent %g m" % dx, (solution(dx)["t_s"], solution(dx)["h_mean"])) for dx in (0.1, 0.05, 0.025)]:
        print("  %-20s" % lab, " ".join("%.3f" % coefficient(*v, 1, *w) for w in W))
    v = [(c, ea2d.Case(HERE, c)) for c, *_ in CASES + (CORNER,)]
    ea2d.sensitivity(["6A"], P["6A"], [(n, c.points) for n, c in v if c.done])
    c = ea2d.Case(HERE, "6b_li")
    if c.done:
        ea2d.sensitivity(["6B"], P["6B"], [("6b_li", c.points)])


if __name__ == "__main__":
    ef.run(HERE, figures, tables)
