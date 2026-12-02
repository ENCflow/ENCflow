#!/usr/bin/env python3
"""test/floors の図を figs/floors.png に描く(事前に ./Run.sh を実行しておく)。

  python3 Fig.py        # 日本語版 → figs/
  python3 Fig.py en     # 英語版   → en/figs/

- (a) 1 枚の格子に並べた 3 つの階と、階段 2 本(t = 60 分の水深)
- (b) 階ごとの水量: 流量の台帳の累積体積から(点)と、解析解・常微分方程式(線)
- (c) 階段の流量: 台帳の目標流量と、同じ越流水深の本間公式(C = 0.35)の流量の比。
      階段 1(既定)は 1、階段 2(culv_cw = 0.385)は 1.1 に乗る
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN = "en" in sys.argv[1:]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
os.makedirs(FIGDIR, exist_ok=True)

G, A, B, H0 = 9.8, 900.0, 0.5, 0.5
ZIN = [0.1, -4.8]
CW = [0.35, 0.385]
C1, C2, C3, INK, INK2, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#d9d9d9"


def ledger(k):
    rows = [list(map(float, l.split(","))) for l in open("result/structures/culvert%04d.csv" % k)
            if not l.startswith("#") and l.strip()]
    return np.array(rows)


L1, L2 = ledger(1), ledger(2)
t = L1[:, 1]                                   # 分
k1 = CW[0] * B * math.sqrt(2 * G) / A
h10 = H0 - ZIN[0]
tt = np.linspace(0, t[-1] * 60, 2001)
h1a = h10 / (1 + k1 * tt * math.sqrt(h10) / 2) ** 2
v1a = A * (h10 - h1a)


def ode():
    """B1 の水量の常微分方程式(Check_floors.py と同じ)。B2 の水量を返す"""
    def h1(s):
        return h10 / (1 + k1 * s * math.sqrt(h10) / 2) ** 2

    def q2(v):
        hh = -5.0 + v / A - ZIN[1]
        return CW[1] * B * math.sqrt(2 * G) * hh ** 1.5 if hh > 0 else 0.0
    vb1, vb2, s, dt = 0.0, 0.0, 0.0, 1.0
    out = [0.0]
    for _ in range(int(round(tt[-1]))):
        f = lambda a, v: CW[0] * B * math.sqrt(2 * G) * h1(a) ** 1.5 - q2(v)
        a1 = f(s, vb1); a2 = f(s + dt / 2, vb1 + dt / 2 * a1)
        a3 = f(s + dt / 2, vb1 + dt / 2 * a2); a4 = f(s + dt, vb1 + dt * a3)
        vn = vb1 + dt / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
        vb2 += A * (h1(s) - h1(s + dt)) - (vn - vb1)
        vb1 = vn; s += dt
        out.append(vb2)
    return np.array(out)


v2o = ode()
sec = np.arange(len(v2o))

fig = plt.figure(figsize=(11, 8), dpi=150)
# (a) 配置と水深(t = 60 分)
ax = fig.add_axes([0.06, 0.60, 0.84, 0.32])
mask = np.loadtxt("data_floors/mask.txt")
h = np.loadtxt("result/H0006.txt")
img = np.ma.masked_where(mask == 0, h)
cm = plt.get_cmap("Blues").copy(); cm.set_bad("#efefef")
im = ax.imshow(img, cmap=cm, vmin=0, vmax=0.5, extent=(0, 98, 30, 0))
for x0, lab in [(15, T("地上 G(床 0 m)", "Ground G (floor 0 m)")),
                (49, T("地下 1 階 B1(床 −5 m)", "B1 (floor −5 m)")),
                (83, T("地下 2 階 B2(床 −10 m)", "B2 (floor −10 m)"))]:
    ax.text(x0, -1.0, lab, ha="center", va="bottom", fontsize=10, color=INK)
for (xa, xb, lab) in [(29, 35, T("階段 1(段差 0.1 m・C = 0.35)", "stair 1 (step 0.1 m, C = 0.35)")),
                      (63, 69, T("階段 2(止水板 0.2 m・C = 0.385)", "stair 2 (barrier 0.2 m, C = 0.385)"))]:
    ax.annotate("", xy=(xb, 15), xytext=(xa, 15), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6))
    ax.text((xa + xb) / 2, 18.5, lab, ha="center", va="top", fontsize=8.5, color=INK,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5))
ax.set_ylim(30, -4.5)
ax.set_xlabel(T("x (m)(Δx = 2 m の 1 枚の格子)", "x (m) (one grid, Δx = 2 m)"), color=INK2)
ax.set_ylabel("y (m)", color=INK2)
ax.set_title(T("(a) 3 つの階を 1 枚の格子に並べる(t = 60 分の水深)。灰色 = 領域マスクの外",
               "(a) Three floors placed side by side on one grid (depth at t = 60 min). Grey = outside the mask"),
             loc="left", fontsize=10.5, color=INK)
cax = fig.add_axes([0.925, 0.63, 0.010, 0.25])
fig.colorbar(im, cax=cax)
cax.set_title(T("水深 (m)", "depth (m)"), fontsize=8.5, color=INK2, loc="left", pad=6)

# (b) 階ごとの水量
ax = fig.add_axes([0.07, 0.08, 0.40, 0.42])
ax.plot(tt / 60, A * H0 - v1a, color=C1, lw=1.6)
ax.plot(sec / 60, np.interp(sec, tt, v1a) - v2o, color=C2, lw=1.6)
ax.plot(sec / 60, v2o, color=C3, lw=1.6)
ax.plot(t, A * H0 - L1[:, 3], "o", ms=4, color=C1, mec="white", mew=0.6)
ax.plot(t, L1[:, 3] - L2[:, 3], "o", ms=4, color=C2, mec="white", mew=0.6)
ax.plot(t, L2[:, 3], "o", ms=4, color=C3, mec="white", mew=0.6)
for y, lab, c in [((A * H0 - v1a)[-1], "G", C1), (v1a[-1] - v2o[-1], "B1", C2), (v2o[-1], "B2", C3)]:
    ax.text(t[-1] + 2, y, lab, va="center", fontsize=9.5, color=INK)
ax.text(48, 445, T("線: 解析解・常微分方程式\n点: 流量の台帳(1 分ごと)", "lines: analytic solution / ODE\ndots: flow ledger (every 1 min)"),
        fontsize=8.5, color=INK2, va="top")
ax.set_xlim(0, t[-1] + 12); ax.set_ylim(0, 460)
ax.set_xlabel(T("時刻 (分)", "time (min)"), color=INK2)
ax.set_ylabel(T("水量 (m$^3$)", "volume (m$^3$)"), color=INK2)
ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
for s_ in ("top", "right"):
    ax.spines[s_].set_visible(False)
ax.set_title(T("(b) 階ごとの水量", "(b) Volume on each floor"), loc="left", fontsize=10.5, color=INK)

# (c) 階段の目標流量と本間公式(C = 0.35)の比。階段 1 は 1、階段 2 は 0.385/0.35 = 1.1 に乗る
ax = fig.add_axes([0.57, 0.08, 0.38, 0.42])
for r, col, ls, lab in [(1.0, INK2, "-", T("本間公式 C = 0.35(比 1)", "Honma C = 0.35 (ratio 1)")),
                        (0.385 / 0.35, "#999999", "--", T("C = 0.385(段落ち式 μ = 0.544。比 1.1)",
                                                        "C = 0.385 (step-drop μ = 0.544; ratio 1.1)"))]:
    ax.axhline(r, color=col, lw=1.4, ls=ls)
    ax.text(0.0012, r + 0.006, lab, fontsize=8.5, color=INK2, va="bottom")
for L, k, col, lab in [(L1, 0, C1, T("階段 1(既定)", "stair 1 (default)")),
                       (L2, 1, C2, T("階段 2(culv_cw = 0.385)", "stair 2 (culv_cw = 0.385)"))]:
    hx = L[1:, 5] - ZIN[k]
    sel = hx > 1e-3
    honma = 0.35 * B * np.sqrt(2 * G) * hx[sel] ** 1.5
    ax.plot(hx[sel], L[1:, 4][sel] / honma, "o", ms=4, color=col, mec="white", mew=0.6, label=lab)
ax.set_xscale("log")
ax.legend(loc="lower right", frameon=False, fontsize=9)
ax.set_xlim(1e-3, 0.5); ax.set_ylim(0.9, 1.2)
ax.set_xlabel(T("越流水深 h1 = 入口のセルの水位 − 天端 (m)", "overflow depth h1 = level at the entrance cell − crest (m)"),
              color=INK2)
ax.set_ylabel(T("目標流量 ÷ 本間公式の流量", "target discharge ÷ discharge of the Honma formula"), color=INK2)
ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
for s_ in ("top", "right"):
    ax.spines[s_].set_visible(False)
ax.set_title(T("(c) 階段の流量 ÷ 本間公式の流量", "(c) Stair discharge ÷ Honma formula"),
             loc="left", fontsize=10.5, color=INK)
fig.savefig(os.path.join(FIGDIR, "floors.png"), facecolor="white")
print("wrote", os.path.join(FIGDIR, "floors.png"))
