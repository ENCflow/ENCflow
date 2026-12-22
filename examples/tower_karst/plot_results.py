#!/usr/bin/env python3
"""examples/tower_karst の図化と数表(事前に param.txt を実行しておく)。

  python3 plot_results.py | tee analysis.txt
  python3 plot_results.py en                 # 英語ラベル版を en/figs/ に描く

図(figs/):
  maps.png        初期・最終地形の陰影図、削剥深(対数)、最終の土層厚(岩屑・残渣)
  sections.png    塔 1(左下)の中心を通る x 断面と y 断面の時間発展
  towers.png      各丘の頂高・平野からの比高・裾の半径(z > 平野 + 5 m の等価半径)の時間発展
  hydrograph.png  Log の S_surf・S_grnd(最初の 3 日と最後の 3 日)。主ケース(param.txt)だけ描く
数表(標準出力): 水収支、溶けた岩の体積の検算、平野・裾・塔の削剥、崩落の台帳と崖錐(Ht)

依存: numpy, matplotlib
"""
import csv
import os
import re
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, LogNorm, Normalize
EN = "en" in sys.argv[1:]
STEADY = "steady" in sys.argv[1:]          # 準定常強制(param_steady.txt): 地形時間 = 水理時間 × morfac
ARGS = [a for a in sys.argv[1:] if a not in ("en", "steady")]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
os.makedirs(FIGDIR, exist_ok=True)

PARAM = ARGS[0] if ARGS else "param.txt"
SUFFIX = "" if PARAM == "param.txt" else "_" + PARAM[6:-4]
SCREEN = "Screen%s.log" % SUFFIX
HILLS = [(300.0, 300.0, 40.0, 90.0), (700.0, 320.0, 40.0, 90.0),
         (320.0, 720.0, 40.0, 90.0), (690.0, 700.0, 40.0, 90.0),
         (500.0, 520.0, 20.0, 60.0), (150.0, 850.0, 20.0, 60.0)]   # make_terrain.py と同じ
STORMS_PER_YR = 50.0
YR = 86400.0 * STORMS_PER_YR               # 豪雨 1 回 = 1 日の周期 → 年 50 回
if STEADY:
    YR = 86400.0 * 365.25                   # 定常強制: 1 年 = 365.25 日


def read_param(fn):
    p = {}
    for line in open(fn, encoding="utf-8"):
        line = line.split("!")[0]
        m = re.match(r"\s*(\w+)\s*=\s*([^,\s]+)", line)
        if m:
            p[m.group(1)] = m.group(2).strip("'\"")
    return p


def file_times(resdir):
    t = {}
    for row in csv.reader(open(os.path.join(resdir, "FILENUMBER.csv"))):
        if row[0].startswith("#"):
            continue
        t[int(row[0])] = float(row[2])
    return t


def hillshade(z, dx):
    return LightSource(azdeg=315, altdeg=40).hillshade(z, vert_exag=2.0, dx=dx, dy=dx)


p = read_param(PARAM)
res = p["dir_result"]
dx = float(p["lx"]) / int(p["nx"])
morfac = float(p["morfac"])
fres = float(p.get("dissol_fres", 0.0))
times = file_times(res)
snaps = []
for n in sorted(times):
    if n >= 9998:
        continue
    f = os.path.join(res, "Z%04d.txt" % n)
    if os.path.exists(f):
        snaps.append((times[n] * morfac / YR, np.loadtxt(f), np.loadtxt(os.path.join(res, "Sd%04d.txt" % n))))
z0, sd0 = snaps[0][1], snaps[0][2]
zf = np.loadtxt(os.path.join(res, "Z9998.txt"))
sdf = np.loadtxt(os.path.join(res, "Sd9998.txt"))
tend = times[9998] * morfac / YR
if snaps[-1][0] < tend:
    snaps.append((tend, zf, sdf))
hmax = np.loadtxt(os.path.join(res, "H9999.txt"))
ny, nx = z0.shape
ext = [0, nx * dx, 0, ny * dx]
x = (np.arange(nx) + 0.5) * dx
y = (np.arange(ny) + 0.5) * dx
X, Y = np.meshgrid(x, y)
d = z0 - zf
rock0 = z0 > 5.0
plain0 = ~rock0

# ---------------------------------------------------------------- 数表
log = open(SCREEN, errors="ignore").read() if os.path.exists(SCREEN) else ""
rows = [l.split() for l in log.splitlines() if re.match(r"\s*[\d*]+:\d\d:\d\d", l)]
m = re.search(r"dissolution removed\s*([0-9.Ee+-]+)\s*m3", log)
vled = float(m.group(1)) if m else np.nan
vrock = sum(float(v) for v in re.findall(r"rockfall moved\s*([0-9.Ee+-]+)\s*m3", log)) if log else np.nan
htf = np.loadtxt(os.path.join(res, "Ht9998.txt")) if os.path.exists(os.path.join(res, "Ht9998.txt")) else np.zeros_like(zf)
if STEADY:
    print("== Water balance: final S_total = %s m (cumulative rainfall 0.228 mm/h × %d h = %.3f m)"
          % (rows[-1][4] if rows else "?", int(round(times[9998] / 3600)), 0.228e-3 * times[9998] / 3600))
else:
    print("== Water balance: final S_total = %s m (cumulative rainfall 40 mm × %d days = %.3f m)"
          % (rows[-1][4] if rows else "?", int(round(times[9998] / 86400)), 0.04 * times[9998] / 86400))
vz = -(zf - z0).sum() * dx * dx                  # 地表の体積減少(崩落は z を保存するので寄与しない)
if STEADY:
    print("== Volume check (landform time %.0f years = hydraulic time × morfac; steady annual-mean forcing)" % tend)
else:
    print("== Volume check (landform time %.0f years = %d storms at %d storms per year)" % (tend, round(tend * STORMS_PER_YR), STORMS_PER_YR))
print("  dissolved rock (ledger) = %.0f m3, rock moved by collapse (ledger; bulk) = %.0f m3, final talus Σht Δx² = %.0f m3 (max %.2f m)"
      % (vled, vrock, htf.sum() * dx * dx, htf.max()))
print("  loss of surface volume Σ(z0 − z)Δx² = %.0f m3 ≈ dissolution × (1 − f_res) = %.0f m3 (collapse conserves volume and does not contribute)"
      % (vz, vled * (1.0 - fres)))
dp = np.median(d[plain0 & (hmax < 0.05)])
print("== Plain, feet and towers")
print("  median denudation depth of the plain (initial z < 5 m, no ponding) = %.2f m (= %.0f mm/kyr)" % (dp, dp / tend * 1.0e6))
foot = plain0 & (hmax >= 0.05)
print("  median denudation depth of the feet (%d ponded plain cells) = %.2f m, max = %.2f m" % (int(foot.sum()), np.median(d[foot]) if foot.any() else np.nan, d[foot].max() if foot.any() else np.nan))
print("  soil layer sd of debris and residue: median on the plain %.2f m (initial 1 m), median on bare rock %.3f m (initial 0.001 m), max %.2f m (talus ht is part of sd)"
      % (np.median(sdf[plain0]), np.median(sdf[rock0]), sdf.max()))


def tower_stats(z, sd):
    out = []
    plain_level = np.median(z[plain0])
    for xc, yc, H, R in HILLS:
        win = np.hypot(X - xc, Y - yc) <= R + 30.0
        top = z[win].max()
        area = ((z > plain_level + 5.0) & win).sum() * dx * dx
        req = np.sqrt(area / np.pi)
        # 側面の最大勾配(窓内の基岩面)
        zb = z - sd
        gy, gx = np.gradient(zb, dx)
        smax = np.hypot(gx, gy)[win].max()
        out.append((top, top - plain_level, req, np.degrees(np.arctan(smax))))
    return plain_level, out


print("== Indices per tower (top height / height above the plain / equivalent radius of the part above plain + 5 m / max slope angle of the bedrock surface)")
series = []
for t, z, sd in snaps:
    pl, st = tower_stats(z, sd)
    series.append((t, pl, st))
    print("  %6.0f yr: plain %.2f m | " % (t, pl) + " | ".join("%.1f/%.1f/%.0f/%.0f°" % s for s in st))

# ---------------------------------------------------------------- 図: maps
fig, axes = plt.subplots(2, 2, figsize=(11, 10))
ax = axes[0, 0]
ax.imshow(hillshade(z0, dx), cmap="gray", extent=ext, origin="lower", vmin=0, vmax=1)
ax.contour(x, y, z0, levels=np.arange(5, 45, 5), colors="tab:blue", linewidths=0.5)
ax.set_title(T("初期地形(等高線 5 m)", "Initial terrain (contours 5 m)"))
ax = axes[0, 1]
ax.imshow(hillshade(zf, dx), cmap="gray", extent=ext, origin="lower", vmin=0, vmax=1)
cstep = 5 if zf.max() - zf.min() < 60 else 10      # 準定常強制などで起伏の範囲が広いときは間隔を広げる
ax.contour(x, y, zf, levels=np.arange(np.floor(zf.min() / cstep) * cstep, zf.max() + cstep, cstep), colors="tab:blue",
           linewidths=0.5, linestyles="solid")
ax.set_title(T("最終地形(地形時間 %.0f 年、等高線 %d m)", "Final terrain\n(morphological time %.0f yr, contours %d m)") % (tend, cstep))
ax = axes[1, 0]
if d.min() > 0 and d.max() / d.min() < 10:
    # 全面が深く削られた(準定常強制などで平野が 100 m 以上下がる): 対数では色が飽和するので線形で範囲いっぱいに
    im = ax.imshow(d, extent=ext, origin="lower", cmap="magma_r",
                   norm=Normalize(vmin=np.floor(d.min()), vmax=np.ceil(d.max())))
    plt.colorbar(im, ax=ax, label=T("削剥深 z0 − z (m)", "Denudation depth z0 − z (m)"))
else:
    im = ax.imshow(np.maximum(d, 1e-3), extent=ext, origin="lower", cmap="magma_r",
                   norm=LogNorm(vmin=0.1, vmax=max(d.max(), 1.0)))
    plt.colorbar(im, ax=ax, label=T("削剥深 z0 − z (m。対数。負 = 岩屑の堆積は 0 で表示)", "Denudation depth z0 − z (m, log;\nnegative = debris deposition, shown as 0)"))
ax.set_title(T("削剥深(平野 %.1f m、裾はより深い)", "Denudation depth\n(plain %.1f m, deeper at the foot)") % dp)
ax = axes[1, 1]
im = ax.imshow(sdf, extent=ext, origin="lower", cmap="YlOrBr", vmin=0, vmax=max(sdf.max(), 1.0))
plt.colorbar(im, ax=ax, label=T("土層厚 sd (m)", "Soil thickness sd (m)"))
ax.set_title(T("最終の土層厚(岩屑の裾野 + 残渣)", "Final soil thickness (debris apron + residue)"))
for ax in axes.flat:
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
plt.tight_layout()
plt.savefig("%s/maps%s.png" % (FIGDIR, SUFFIX), dpi=130)
plt.close()

# ---------------------------------------------------------------- 図: sections(塔 1)
xc, yc = HILLS[0][0], HILLS[0][1]
ic, jc = int(xc / dx), int(yc / dx)
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
for ax, (lab, getz, getb, coord) in zip(axes, [(T("x 断面 (y = %.0f m)", "x section (y = %.0f m)") % y[jc], lambda z: z[jc, :], lambda z, sd: (z - sd)[jc, :], x),
                                               (T("y 断面 (x = %.0f m)", "y section (x = %.0f m)") % x[ic], lambda z: z[:, ic], lambda z, sd: (z - sd)[:, ic], y)]):
    for k, (t, z, sd) in enumerate(snaps):
        ax.plot(coord, getz(z), lw=0.9, label=T("%.0f 年", "%.0f yr") % t)
    ax.plot(coord, getb(zf, sdf), "k--", lw=0.8, label=T("最終の基岩面 z − sd", "final bedrock surface z − sd"))
    ax.set_title(lab + T(" — 塔 1 の中心を通る", " — through the centre of tower 1"))
    ax.set_xlabel(T("距離 (m)", "Distance (m)"))
    ax.set_ylabel("z (m)")
    ax.set_xlim(xc - 200 if lab.startswith("x") else yc - 200, (xc if lab.startswith("x") else yc) + 200)
    ax.grid(alpha=0.3)
axes[0].legend(fontsize=7, ncol=2)
plt.tight_layout()
plt.savefig("%s/sections%s.png" % (FIGDIR, SUFFIX), dpi=130)
plt.close()

# ---------------------------------------------------------------- 図: towers
fig, axes = plt.subplots(1, 3, figsize=(14, 3.8))
ts = np.array([s[0] for s in series])
for k, (xc, yc, H, R) in enumerate(HILLS):
    rel = np.array([s[2][k][1] for s in series])
    req = np.array([s[2][k][2] for s in series])
    ang = np.array([s[2][k][3] for s in series])
    lab = T("丘 %d (H0 = %.0f m)", "Hill %d (H0 = %.0f m)") % (k + 1, H)
    axes[0].plot(ts, rel, "-o", ms=3, label=lab)
    axes[1].plot(ts, req, "-o", ms=3, label=lab)
    axes[2].plot(ts, ang, "-o", ms=3, label=lab)
axes[0].set_ylabel(T("平野からの比高 (m)", "Relative height above plain (m)"))
axes[1].set_ylabel(T("平野 + 5 m より高い部分の等価半径 (m)", "Equivalent radius above plain + 5 m (m)"))
axes[2].set_ylabel(T("基岩面の最大勾配角 (°)", "Max. slope angle of bedrock surface (°)"))
for ax in axes:
    ax.set_xlabel(T("地形時間 (年。定常強制)", "Morphological time (yr; steady forcing)") if STEADY else
                  T("地形時間 (年。豪雨 %d 回/年換算)", "Morphological time (yr; %d storms/yr)") % STORMS_PER_YR)
    ax.grid(alpha=0.3)
axes[0].legend(fontsize=7)
plt.tight_layout()
plt.savefig("%s/towers%s.png" % (FIGDIR, SUFFIX), dpi=130)
plt.close()

# ---------------------------------------------------------------- 図: hydrograph(README が載せる主ケースだけ)
if rows and SUFFIX == "":
    th = np.arange(len(rows), dtype=float)
    ss = np.array([float(r[2]) for r in rows])
    sg = np.array([float(r[3]) for r in rows])
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    for ax, (t1, t2, lab) in zip(axes, [(0, 72, T("最初の 3 日", "First 3 days")), (th[-1] - 72, th[-1], T("最後の 3 日", "Last 3 days"))]):
        mm = (th >= t1) & (th <= t2)
        ax.plot(th[mm] / 24, ss[mm] * 1000, "b-", label=T("S_surf(湛水)", "S_surf (ponding)"))
        ax2 = ax.twinx()
        ax2.plot(th[mm] / 24, sg[mm] * 1000, "g-")
        ax.set_xlabel(T("水理時間 (日)", "Hydraulic time (days)"))
        ax.set_ylabel(T("湛水 (mm、領域平均)", "Ponding (mm, domain mean)"), color="b")
        ax2.set_ylabel(T("地下貯留 (mm、領域平均)", "Subsurface storage (mm, domain mean)"), color="g")
        ax.set_title(lab)
        ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig("%s/hydrograph%s.png" % (FIGDIR, SUFFIX), dpi=130)
    plt.close()
print("%s/maps%s.png, sections, towers%s written" % (FIGDIR, SUFFIX, ", hydrograph" if rows and SUFFIX == "" else ""))
