#!/usr/bin/env python3
"""examples/mesa の図化と数表(事前に param_cap.txt / param_nocap.txt を実行しておく)。
  python3 plot_results.py          # キャップあり / 層理なし
  python3 plot_results.py bench    # 中間硬層の対照(cap / bench / bench2 / bench3): figs/*_bench.png
  python3 plot_results.py sat      # 増幅の飽和 spl_ksat の対照(bench2 / sat / sat2 / bench3): figs/*_sat.png
  python3 plot_results.py rock     # 崩落と崖錐 f_rockfall の対照(bench2 / rock2 / rock3 / rock4): figs/*_rock.png
  python3 plot_results.py rock4    # 同(H_c = 4 m の階段状崩落: rock / rock2): figs/*_rock4.png
  python3 plot_results.py face     # 支え方式 rf_fface(垂直な崖 + 崖錐律速: bench2 / rc2 / face / face2 / face3): figs/*_face.png
  python3 plot_results.py face8    # 同、H_c = 8 m(上の崖も柱の崩落の対象: bench2 / face / face4 / face5): figs/*_face8.png
  python3 plot_results.py uc       # 張り出しによる崩落 rf_uc(崖錐律速: bench2 / face / uc / uc2 / uc3): figs/*_uc.png
  python3 plot_results.py ucx      # 両立の案 1・2(厚いキャップ uc_cap、遅い崖錐 uc_slow: uc2 / uc_cap / uc / uc_slow): figs/*_ucx.png
  python3 plot_results.py rf       # 補足 3 の比較の図(方式ごとの代表 8 ケースの横断を縦横同じ縮尺で): figs/sections_rf.svg
  python3 plot_results.py [tag] en # 英語ラベル版を en/figs/ に描く(tag は上と同じ)
  python3 plot_results.py [tag] all # README に載せていない図も描く
図は README に載せるもの(README_FIGS)だけを書き出し、ほかの図(系列ごとの maps・series・talus、
rock4・dx4rc の図など)は引数 all を付けたときだけ書き出す。数表は引数によらず出す。
  figs/maps.png      ケース × 4 時刻の陰影図
  figs/sections.png  2 つの台地の中心を通る横断(y = 50 m)の時間発展
  figs/series.png    台地面(z >= 17 m)の等価半径 sqrt(A/π) と頂高の時系列(崖の後退速度)
"""
import csv, os, re, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
EN = "en" in sys.argv[1:]
ALL = "all" in sys.argv[1:]
ARGS = [a for a in sys.argv[1:] if a not in ("en", "all")]


def T(ja, en):
    return en if EN else ja


FIGDIR = "en/figs" if EN else "figs"
matplotlib.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False
os.makedirs(FIGDIR, exist_ok=True)
# README に載せる図。既定ではこれだけを書き出す(引数 all でほかの図も)
README_FIGS = {"maps", "sections", "series", "maps_bench", "sections_bench", "maps_sat", "sections_sat",
               "sections_rf", "talus_rc"}
WRITTEN = []


def save(fig, name):
    """図 name を、README に載せる図か引数 all のときだけ書き出して閉じる。"""
    if ALL or name in README_FIGS:
        fig.savefig("%s/%s.png" % (FIGDIR, name), dpi=110)
        WRITTEN.append(name + ".png")
    plt.close(fig)


MODE = ARGS[0] if ARGS else "cap"
if MODE == "bench":
    CASES = [("param_cap.txt", T("中間硬層 z = 8〜10 m・倍率 0.3(param_cap)", "hard intermediate layer z = 8–10 m, factor 0.3 (param_cap)")),
             ("param_bench.txt", T("中間硬層 z = 6〜10 m・倍率 0.05", "hard intermediate layer z = 6–10 m, factor 0.05")),
             ("param_bench2.txt", T("中間硬層 z = 5〜10 m・倍率 0.02", "hard intermediate layer z = 5–10 m, factor 0.02")),
             ("param_bench3.txt", T("中間硬層 z = 5〜10 m・倍率 0.02、凹地形増幅なし (spl_cb = 0)", "hard intermediate layer z = 5–10 m, factor 0.02, no hollow amplification (spl_cb = 0)"))]
    SUF = "_bench"
elif MODE == "sat":
    CASES = [("param_bench2.txt", T("硬層 5〜10 m・倍率 0.02、spl_cb = 32、飽和なし", "hard layer 5–10 m, factor 0.02, spl_cb = 32, no saturation")),
             ("param_sat.txt", T("同、spl_ksat = 0.05(増幅の上限 2.6 倍)", "same, spl_ksat = 0.05 (amplification cap 2.6×)")),
             ("param_sat2.txt", T("同、spl_ksat = 0.2(増幅の上限 7.4 倍)", "same, spl_ksat = 0.2 (amplification cap 7.4×)")),
             ("param_bench3.txt", T("同、spl_cb = 0(増幅なし)", "same, spl_cb = 0 (no amplification)"))]
    SUF = "_sat"
elif MODE == "rock":
    CASES = [("param_bench2.txt", T("硬層 5〜10 m・倍率 0.02、崩落なし", "hard layer 5–10 m, factor 0.02, no rockfall")),
             ("param_rock2.txt", T("同 + 崩落と崖錐(H_c = 4 m、崖錐の侵食性 0.1 倍)", "same + rockfall and talus (H_c = 4 m, talus erodibility 0.1×)")),
             ("param_rock4.txt", T("同 + 崩落と崖錐(H_c = 4 m、崖錐 0.02 倍)", "same + rockfall and talus (H_c = 4 m, talus 0.02×)")),
             ("param_rock3.txt", T("同 + 崩落と崖錐(H_c = 4 m、崖錐 0.02 倍、増幅の飽和 κ_s = 0.2)", "same + rockfall and talus (H_c = 4 m, talus 0.02×, amplification saturation κ_s = 0.2)")),
             ("param_rock5.txt", T("同 + 崩落と崖錐(H_c = 4 m、崖錐 0.005 倍、増幅の飽和 κ_s = 0.2)", "same + rockfall and talus (H_c = 4 m, talus 0.005×, amplification saturation κ_s = 0.2)"))]
    SUF = "_rock"
elif MODE == "rc":
    CASES = [("param_bench2.txt", T("Δx = 1 m、崩落なし", "Δx = 1 m, no rockfall")),
             ("param_rock2.txt", T("Δx = 1 m + 崩落(H_c = 4 m、セル間の段差、崖錐 0.1 倍)", "Δx = 1 m + rockfall (H_c = 4 m, step between cells, talus 0.1×)")),
             ("param_rc.txt", T("Δx = 1 m + 崩落(H_c = 15 m、円板 r_c = 8 m、崖錐 0.1 倍)", "Δx = 1 m + rockfall (H_c = 15 m, disc r_c = 8 m, talus 0.1×)")),
             ("param_rc2.txt", T("Δx = 1 m + 崩落(H_c = 15 m、円板 r_c = 8 m、崖錐 0.01 倍、κ_s = 0.2)", "Δx = 1 m + rockfall (H_c = 15 m, disc r_c = 8 m, talus 0.01×, κ_s = 0.2)"))]
    SUF = "_rc"
elif MODE == "face":
    CASES = [("param_bench2.txt", T("Δx = 1 m、崩落なし", "Δx = 1 m, no rockfall")),
             ("param_rc2.txt", T("窓版崩落(H_c = 15 m、r_c = 8 m、崖錐 0.01 倍、κ_s = 0.2)", "windowed rockfall (H_c = 15 m, r_c = 8 m, talus 0.01×, κ_s = 0.2)")),
             ("param_face.txt", T("支え方式(rf_fface = 0、崖錐 0.01 倍)", "supported-face mode (rf_fface = 0, talus 0.01×)")),
             ("param_face2.txt", T("支え方式(rf_fface = 0、崖錐 0.1 倍)", "supported-face mode (rf_fface = 0, talus 0.1×)")),
             ("param_face3.txt", T("支え方式(rf_fface = 0、崖錐 0.3 倍)", "supported-face mode (rf_fface = 0, talus 0.3×)"))]
    SUF = "_face"
elif MODE == "face8":
    CASES = [("param_bench2.txt", T("Δx = 1 m、崩落なし", "Δx = 1 m, no rockfall")),
             ("param_face.txt", T("支え方式(H_c = 15 m、崖錐 0.01 倍)", "supported-face mode (H_c = 15 m, talus 0.01×)")),
             ("param_face4.txt", T("支え方式(H_c = 8 m、崖錐 0.01 倍)", "supported-face mode (H_c = 8 m, talus 0.01×)")),
             ("param_face5.txt", T("支え方式(H_c = 8 m、崖錐 0.1 倍)", "supported-face mode (H_c = 8 m, talus 0.1×)"))]
    SUF = "_face8"
elif MODE == "uc":
    CASES = [("param_bench2.txt", T("Δx = 1 m、崩落なし", "Δx = 1 m, no rockfall")),
             ("param_face.txt", T("支え方式(H_c = 15 m、崖錐 0.01 倍、張り出しなし)", "supported-face mode (H_c = 15 m, talus 0.01×, no undercut)")),
             ("param_uc.txt", T("支え方式 + 張り出し u_c = 0.5 m(崖錐 0.1 倍)", "supported-face mode + undercut u_c = 0.5 m (talus 0.1×)")),
             ("param_uc2.txt", T("支え方式 + 張り出し u_c = 0.5 m(崖錐 0.3 倍)", "supported-face mode + undercut u_c = 0.5 m (talus 0.3×)")),
             ("param_uc3.txt", T("支え方式 + 張り出し u_c = 0.5 m(崖錐 1 倍)", "supported-face mode + undercut u_c = 0.5 m (talus 1×)"))]
    SUF = "_uc"
elif MODE == "ucx":
    CASES = [("param_uc2.txt", T("張り出し u_c = 0.5 m、キャップ 3 m、崖錐 0.3 倍", "undercut u_c = 0.5 m, cap 3 m, talus 0.3×")),
             ("param_uc_cap.txt", T("同、キャップ 7 m(z >= 13)+ 軟層 3 m、崖錐 0.3 倍(案 1)", "same, cap 7 m (z >= 13) + soft layer 3 m, talus 0.3× (option 1)")),
             ("param_uc.txt", T("張り出し u_c = 0.5 m、キャップ 3 m、崖錐 0.1 倍", "undercut u_c = 0.5 m, cap 3 m, talus 0.1×")),
             ("param_uc_slow.txt", T("同、崖錐 0.03 倍、run 2 倍(案 2)", "same, talus 0.03×, run 2× (option 2)"))]
    SUF = "_ucx"
elif MODE == "rf":
    CASES = [("param_bench2.txt", T("崩落なし(補足 1・2 の基準)", "no rockfall (reference of Supplements 1 and 2)")),
             ("param_rock2.txt", T("段差の規則(H_c = 4 m、Δx = 1 m、崖錐 0.1 倍)", "step rule (H_c = 4 m, Δx = 1 m, talus 0.1×)")),
             ("param_dx4_rock.txt", T("段差の規則(H_c = 6 m、Δx = 4 m、崖錐 0.1 倍)", "step rule (H_c = 6 m, Δx = 4 m, talus 0.1×)")),
             ("param_rc2.txt", T("窓版(H_c = 15 m、r_c = 8 m、崖錐 0.01 倍、κ_s = 0.2)", "window version (H_c = 15 m, r_c = 8 m, talus 0.01×, κ_s = 0.2)")),
             ("param_face.txt", T("支え方式(rc2 + rf_fface = 0、H_c = 15 m)", "support scheme (rc2 + rf_fface = 0, H_c = 15 m)")),
             ("param_face4.txt", T("支え方式(H_c = 8 m)", "support scheme (H_c = 8 m)")),
             ("param_uc2.txt", T("張り出し(face + u_c = 0.5 m、崖錐 0.3 倍)", "undercutting (face + u_c = 0.5 m, talus 0.3×)")),
             ("param_uc_cap.txt", T("両立の案 1(uc2 の帽岩を 7 m に)", "option 1 for both (uc2 with a 7 m cap rock)"))]
    SUF = "_rf"
elif MODE == "dx4rc":
    CASES = [("param_dx4.txt", T("Δx = 4 m、崩落なし", "Δx = 4 m, no rockfall")),
             ("param_dx4_rc.txt", T("Δx = 4 m + 崩落(H_c = 15 m、円板 r_c = 8 m、崖錐 0.1 倍)", "Δx = 4 m + rockfall (H_c = 15 m, disc r_c = 8 m, talus 0.1×)")),
             ("param_dx4_rc2.txt", T("Δx = 4 m + 崩落(H_c = 15 m、円板 r_c = 8 m、崖錐 0.01 倍、κ_s = 0.2)", "Δx = 4 m + rockfall (H_c = 15 m, disc r_c = 8 m, talus 0.01×, κ_s = 0.2)"))]
    SUF = "_dx4rc"
elif MODE == "dx4":
    CASES = [("param_dx4.txt", T("Δx = 4 m、崩落なし", "Δx = 4 m, no rockfall")),
             ("param_dx4_rock.txt", T("Δx = 4 m + 崩落と崖錐(H_c = 6 m、崖錐の侵食性 0.1 倍)", "Δx = 4 m + rockfall and talus (H_c = 6 m, talus erodibility 0.1×)")),
             ("param_dx4_rock2.txt", T("Δx = 4 m + 崩落と崖錐(H_c = 6 m、崖錐の侵食性 0.01 倍)", "Δx = 4 m + rockfall and talus (H_c = 6 m, talus erodibility 0.01×)"))]
    SUF = "_dx4"
elif MODE == "rock4":
    CASES = [("param_bench2.txt", T("硬層 5〜10 m・倍率 0.02、崩落なし", "hard layer 5–10 m, factor 0.02, no rockfall")),
             ("param_rock.txt", T("同 + 崩落と崖錐(H_c = 4 m、崖錐の侵食性 0.3 倍)", "same + rockfall and talus (H_c = 4 m, talus erodibility 0.3×)")),
             ("param_rock2.txt", T("同 + 崩落と崖錐(H_c = 4 m、崖錐の侵食性 0.1 倍)", "same + rockfall and talus (H_c = 4 m, talus erodibility 0.1×)"))]
    SUF = "_rock4"
else:
    CASES = [("param_cap.txt", T("キャップロックあり(上 3 m 倍率 0.05、z = 8〜10 m 倍率 0.3)", "with cap rock (top 3 m factor 0.05, z = 8–10 m factor 0.3)")),
             ("param_nocap.txt", T("層理なし(対照)", "no strata (control)"))]
    SUF = ""
HARD = {"cap": [(17, 20), (8, 10)], "bench": [(17, 20), (6, 10)], "bench2": [(17, 20), (5, 10)], "bench3": [(17, 20), (5, 10)],
        "sat": [(17, 20), (5, 10)], "sat2": [(17, 20), (5, 10)], "rock": [(17, 20), (5, 10)], "rock2": [(17, 20), (5, 10)],
        "rock3": [(17, 20), (5, 10)], "rock4": [(17, 20), (5, 10)], "rock5": [(17, 20), (5, 10)],
        "dx4": [(17, 20), (5, 10)], "dx4_rock": [(17, 20), (5, 10)], "dx4_rock2": [(17, 20), (5, 10)],
        "rc": [(17, 20), (5, 10)], "rc2": [(17, 20), (5, 10)], "dx4_rc": [(17, 20), (5, 10)], "dx4_rc2": [(17, 20), (5, 10)],
        "face": [(17, 20), (5, 10)], "face2": [(17, 20), (5, 10)], "face3": [(17, 20), (5, 10)],
        "face4": [(17, 20), (5, 10)], "face5": [(17, 20), (5, 10)],
        "uc": [(17, 20), (5, 10)], "uc2": [(17, 20), (5, 10)], "uc3": [(17, 20), (5, 10)],
        "uc_cap": [(13, 20), (5, 10)], "uc_slow": [(17, 20), (5, 10)]}
PLATEAUS = [(60.0, 50.0, 30.0), (150.0, 50.0, 12.0)]
ZCAP, YC = 17.0, 50.0
DX = 1.0                      # 格子幅 (m)。cases の読み込み後に param の lx/nx から置き換える


def read_param(fn):
    p = {}
    for line in open(fn, encoding="utf-8"):
        m = re.match(r"\s*(\w+)\s*=\s*([^,\s]+)", line.split("!")[0])
        if m:
            p[m.group(1)] = m.group(2).strip("'")
    return p


def load(fn):
    p = read_param(fn)
    res = p["dir_result"]
    t = {}
    for row in csv.reader(open(os.path.join(res, "FILENUMBER.csv"))):
        if not row[0].startswith("#"):
            t[int(row[0])] = float(row[2]) * float(p["morfac"])
    snaps = [(t[n], np.loadtxt(os.path.join(res, "Z%04d.txt" % n))) for n in sorted(t) if n < 9998]
    zf = np.loadtxt(os.path.join(res, "Z9998.txt"))
    tend = float(p["tt"]) * float(p["morfac"])
    if snaps[-1][0] < tend:
        snaps.append((tend, zf))
    logfn = "Screen_" + fn[6:-4] + ".log"
    log = open(logfn, errors="ignore").read() if os.path.exists(logfn) else ""
    m = re.search(r"exported sediment volume =\s*([0-9.Ee+-]+)", log)
    rows = [l.split() for l in log.splitlines() if re.match(r"\s*\d+:\d\d:\d\d", l)]
    return dict(name=fn[6:-4], snaps=snaps, export=float(m.group(1)) if m else np.nan,
                ssurf=max((float(r[2]) for r in rows), default=np.nan), sgrnd=float(rows[-1][3]) if rows else np.nan, tt=float(p["tt"]))


if MODE == "rf":
    # 補足 3 の比較の図: 方式ごとの代表のケースの横断(y = 50 m、大きい台地の左半分)。縦横を同じ縮尺にして
    # 崖の角度をそのまま見せる。線は初期(破線)と 3 時刻(青の濃さが時刻の順)、塗りは最終の崖錐
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "test", "Scripts"))
    import figsave
    from matplotlib.patches import Patch
    TIMES = [(2, "#84b9f3"), (6, "#257de0"), (12, "#0f4a96")]     # 1.4×10⁷ / 4.3×10⁷ / 8.6×10⁷ s
    fig, axes = plt.subplots(4, 2, figsize=(13, 10.2), sharex=True, sharey=True)
    for ax, (fn, lab) in zip(axes.flat, CASES):
        c, p = load(fn), read_param(fn)
        dxc = float(p["lx"]) / int(p["nx"])
        xs = (np.arange(c["snaps"][0][1].shape[1]) + 0.5) * dxc
        jr, sel = int(YC / dxc), xs <= 62.0
        for z1, z2 in HARD[c["name"]]:
            ax.axhspan(z1, z2, color="#e6e6e6", lw=0, zorder=0)
        ax.plot(xs[sel], c["snaps"][0][1][jr, sel], "--", color="#333333", lw=1.0)
        for i, col in TIMES:
            ax.plot(xs[sel], c["snaps"][i][1][jr, sel], color=col, lw=1.6)
        t, z = c["snaps"][12]
        fh = os.path.join(p["dir_result"], "Ht0012.txt")
        if os.path.exists(fh):
            ht = np.loadtxt(fh)[jr, sel]
            ax.fill_between(xs[sel], z[jr, sel] - ht, z[jr, sel], where=ht > 0, color="#f47230", lw=0, zorder=3)
        ax.set_title("%s: %s" % (c["name"], lab), fontsize=9.5, loc="left")
        ax.set_aspect("equal"); ax.set_xlim(8, 62); ax.set_ylim(0, 21); ax.grid(alpha=0.3)
        ax.set_yticks([0, 5, 10, 15, 20])
    for ax in axes[:, 0]:
        ax.set_ylabel("z (m)")
    for ax in axes[-1, :]:
        ax.set_xlabel(T("x (m)(y = 50 m。大きい台地の中心は x = 60 m)", "x (m) (y = 50 m; the centre of the large plateau is at x = 60 m)"))
    handles = [plt.Line2D([], [], ls="--", color="#333333", lw=1.0, label=T("初期", "initial"))]
    handles += [plt.Line2D([], [], color=col, lw=1.6, label="T_geo = %.1e s" % (i * 7.2e6)) for i, col in TIMES]
    handles += [Patch(color="#f47230", label=T("崖錐(最終)", "talus (final)")),
                Patch(color="#e6e6e6", label=T("帽岩と中間の硬い層", "cap rock and hard intermediate layer"))]
    fig.legend(handles=handles, loc="lower center", ncol=6, fontsize=9, frameon=False)
    fig.tight_layout(rect=(0, 0.035, 1, 1), h_pad=0.6, w_pad=1.0)
    figsave.save(fig, "%s/sections_rf.svg" % FIGDIR, dpi=110)
    plt.close(fig)
    print("figures written to %s/: sections_rf.svg" % FIGDIR)
    sys.exit(0)

cases = [load(f) for f, _ in CASES]
_p0 = read_param(CASES[0][0])
DX = float(_p0["lx"]) / int(_p0["nx"])
labels = {f[6:-4]: l for f, l in CASES}
ny, nx = cases[0]["snaps"][0][1].shape
x = (np.arange(nx) + 0.5) * DX
y = (np.arange(ny) + 0.5) * DX
X, Y = np.meshgrid(x, y)
ext = [0, nx * DX, 0, ny * DX]

print("=== Check ===")
print("case | S_surf max | S_grnd final | cumulative rainfall | Σ(z0−zf)Δx² (m³) | export (solid) | ratio")
for c in cases:
    z0, zf = c["snaps"][0][1], c["snaps"][-1][1]
    vol = (z0 - zf).sum() * DX * DX
    print("%s | %.4f | %.4f | %.4f | %.0f | %.0f | %.4f" % (c["name"], c["ssurf"], c["sgrnd"], 10 / 3.6e6 * c["tt"], vol, c["export"], vol / c["export"]))


def plateau_stats(z, xc, yc, R):
    win = np.hypot(X - xc, Y - yc) <= R + 15
    top = win & (z >= ZCAP)
    A = top.sum() * DX * DX
    return np.sqrt(A / np.pi), z[win].max(), A


# --- 時系列
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
print("\n=== Equivalent radius of the plateau surface (z >= 17 m) (m) / top height (m) (all times) ===")
for c in cases:
    print("%s: times T_geo (s): %s" % (c["name"], " ".join("%.1e" % t for t, _ in c["snaps"])))
    for k, (xc, yc, R) in enumerate(PLATEAUS):
        ts, rs, zs = [], [], []
        for t, z in c["snaps"]:
            r_eq, zmax, A = plateau_stats(z, xc, yc, R)
            ts.append(t); rs.append(r_eq); zs.append(zmax)
        ls = "-" if k == 0 else "--"
        col = {"cap": "C0", "nocap": "C3", "bench": "C2", "bench2": "C1", "bench3": "C4", "sat": "C5", "sat2": "C6",
               "rock": "C7", "rock2": "C8", "rock3": "C9", "rock4": "C2", "rock5": "C5",
               "dx4": "C1", "dx4_rock": "C7", "dx4_rock2": "C8", "rc": "C7", "rc2": "C8", "dx4_rc": "C7", "dx4_rc2": "C8",
               "face": "C2", "face2": "C9", "face3": "C5", "face4": "C7", "face5": "C8",
               "uc": "C7", "uc2": "C8", "uc3": "C9", "uc_cap": "C2", "uc_slow": "C5"}[c["name"]]
        axes[0].plot(ts, rs, ls, color=col, label="%s, R₀ = %g m" % (c["name"], R))
        axes[1].plot(ts, zs, ls, color=col, label="%s, R₀ = %g m" % (c["name"], R))
        sel = [i for i in range(len(ts)) if rs[i] > 2]
        rate = np.nan
        if len(sel) >= 3:
            rate = -np.polyfit(np.array(ts)[sel], np.array(rs)[sel], 1)[0]
        print("%s R0=%g: r_eq %s / zmax %s / retreat rate %.2e m/s (morphological time)" % (
            c["name"], R, " ".join("%.1f" % v for v in rs), " ".join("%.1f" % v for v in zs), rate))
axes[0].set_xlabel(T("地形時間 T_geo (s)", "Morphological time T_geo (s)")); axes[0].set_ylabel(T("台地面(z ≥ 17 m)の等価半径 (m)", "Equivalent radius of plateau surface (z ≥ 17 m) (m)"))
axes[0].set_title(T("キャップの縁の後退(直線 = 平行後退)", "Retreat of the cap rim (straight line = parallel retreat)")); axes[0].grid(alpha=0.3); axes[0].legend(fontsize=8)
axes[1].set_xlabel(T("地形時間 T_geo (s)", "Morphological time T_geo (s)")); axes[1].set_ylabel(T("頂高 (m)", "Top height (m)"))
axes[1].set_title(T("頂の高さ", "Top height")); axes[1].grid(alpha=0.3); axes[1].legend(fontsize=8)
fig.tight_layout(); save(fig, "series" + SUF)

# --- 地図
isel = [0, 1, 2, 3]
fig, axes = plt.subplots(len(cases), len(isel), figsize=(4.2 * len(isel), 2.4 * len(cases)))
ls = LightSource(azdeg=315, altdeg=40)
for r, c in enumerate(cases):
    for k, i in enumerate(isel):
        t, z = c["snaps"][min(i, len(c["snaps"]) - 1)]
        ax = axes[r, k]
        ax.imshow(ls.hillshade(z, vert_exag=1, dx=DX, dy=DX), cmap="gray", extent=ext, origin="lower", vmin=0, vmax=1)
        ax.contour(x, y, z, levels=np.arange(2, 21, 2), colors="orange", linewidths=0.4)
        ax.contour(x, y, z, levels=[ZCAP], colors="red", linewidths=0.8)
        ax.set_title("%s  T_geo = %.1e s" % (c["name"], t), fontsize=9)
fig.suptitle(T("赤線 = 帽岩の下面の高さ(z = 17 m)の等高線 = 帽岩が残る範囲の輪郭", "Red line = contour at the base of the cap rock (z = 17 m) = outline of the remaining cap rock"), fontsize=10)
fig.tight_layout(); save(fig, "maps" + SUF)

# --- 横断
fig, axes = plt.subplots(len(cases), 1, figsize=(13, 3 * len(cases)), sharex=True)
jc = int(YC / DX)
for ax, c in zip(axes, cases):
    for z1, z2 in HARD.get(c["name"], []):
        ax.axhspan(z1, z2, color="0.85", lw=0, zorder=0)
    ax.plot(x, c["snaps"][0][1][jc], "k--", lw=0.8, label=T("初期", "initial"))
    n = len(c["snaps"]); cmap = plt.get_cmap("viridis")
    for i in range(1, n):
        t, z = c["snaps"][i]
        ax.plot(x, z[jc], color=cmap(i / (n - 1)), lw=0.9, label=("T_geo = %.1e s" % t) if i in (1, n // 2, n - 1) else None)
    ax.set_ylabel("z (m)"); ax.set_ylim(-0.5, 22); ax.grid(alpha=0.3); ax.legend(fontsize=8, loc="upper right")
    ax.set_title(labels[c["name"]], fontsize=10, loc="left")
axes[-1].set_xlabel(T("x (m)(y = 50 m。灰色 = キャップ(上)と中間硬層(下))", "x (m) (y = 50 m; grey = cap (upper) and hard intermediate layer (lower))"))
fig.tight_layout(); save(fig, "sections" + SUF)

# ベンチの指標: 大きい台地の方位平均断面で、z = 10〜17 m の軟層区間と中間硬層の上面(z ≈ 10 m)の
# 幅 — 硬層上面 ±0.5 m にあるセルの数(台地中心から半径 45 m 以内)を時刻ごとに数える
if MODE in ("bench", "sat", "rock", "rock4", "dx4", "rc", "dx4rc", "face", "face8", "uc", "ucx"):
    print("\n=== Bench metric: area (m²) of the cells within ±0.5 m of the top of the intermediate hard layer on the large "
          "plateau (centre x = 60 m) = number of cells × Δx² ===")
    for c in cases:
        ztop = 10.0
        win = np.hypot(X - 60.0, Y - 50.0) <= 45.0
        ns = [int(round((win & (np.abs(z - ztop) <= 0.5)).sum() * DX * DX)) for t, z in c["snaps"]]
        print("%s: %s" % (c["name"], " ".join(str(n) for n in ns)))
    print("\n=== Radial width (m) of each elevation band in the azimuthally averaged profile (large plateau): "
          "17-20 / 10.5-17 / 9.5-10.5 (bench) / 5-9.5 / 1-5 ===")
    rr = np.hypot(X - 60.0, Y - 50.0)
    for c in cases:
        for i in (2, 6, 9):
            t, z = c["snaps"][i]
            prof = np.array([z[(rr >= a) & (rr < a + 1)].mean() for a in np.arange(0, 46, 1.0)])
            w = lambda z1, z2: int(((prof >= z1) & (prof < z2)).sum())
            wu = max(w(10.5, 17), 1); wl = max(w(1, 9.5), 1)
            print("%s T_geo=%.1e: %d / %d / %d / %d / %d | mean slope of the upper cliff %.1f (angle %.0f°), lower cliff %.1f (%.0f°)" % (
                c["name"], t, w(17, 20.5), w(10.5, 17), w(9.5, 10.5), w(5, 9.5), w(1, 5),
                6.5 / wu, np.degrees(np.arctan(6.5 / wu)), 8.5 / wl, np.degrees(np.arctan(8.5 / wl))))
    # 横断(y = 50 m)の大きい台地の左側で、標高 lev を下から初めて切る x(線形補間)。方位平均は段・縁・裾を
    # 混ぜるので、形はこの横断でも測る
    print("\n=== Transect y = 50 m (left side of the large plateau): angle of the caprock rim 19→12 m / width of the bench 12→10.5 m"
          " / angle of the lower cliff 9.5→2.5 m / width of the foot 2.5→1 m ===")
    for c in cases:
        out = []
        for i in (2, 6, 9, 12):
            t, z = c["snaps"][min(i, len(c["snaps"]) - 1)]
            row = z[jc, x <= 60.0]
            xs = {}
            for lev in (19.0, 12.0, 10.5, 9.5, 2.5, 1.0):
                k = int(np.argmax(row >= lev))
                xs[lev] = x[k - 1] + (lev - row[k - 1]) / (row[k] - row[k - 1]) * DX if k > 0 else x[0]
            ang = lambda hi, lo: np.degrees(np.arctan2(hi - lo, xs[hi] - xs[lo]))
            out.append("%.1e s: %.0f° / %.1f m / %.0f° / %.1f m" % (t, ang(19.0, 12.0), xs[12.0] - xs[10.5],
                                                                   ang(9.5, 2.5), xs[2.5] - xs[1.0]))
        print("%s: %s" % (c["name"], " | ".join(out)))
    # 帽岩(z >= 17 m)の輪郭の向きの偏り: 方位を 0〜45°(軸〜対角)に折り返し、軸の区間(0〜11.25°)と対角の区間
    # (33.75〜45°)で、大きい台地の中心から z >= 17 m のセルまでの距離の最大を比べる
    print("\n=== Maximum radius of the caprock (z >= 17 m) (m): axis directions (0-11.25°) / diagonals (33.75-45°) ===")
    fold = np.abs(((np.degrees(np.arctan2(Y - 50.0, X - 60.0)) % 360 + 45) % 90) - 45)
    rr = np.hypot(X - 60.0, Y - 50.0)
    for c in cases:
        out = []
        for i in (4, 8, 12):
            t, z = c["snaps"][min(i, len(c["snaps"]) - 1)]
            cap = (z >= ZCAP) & (rr <= 45.0)
            r_ax = rr[cap & (fold < 11.25)].max(initial=0.0)
            r_dg = rr[cap & (fold >= 33.75)].max(initial=0.0)
            out.append("%.1e s: %.1f / %.1f" % (t, r_ax, r_dg))
        print("%s: %s" % (c["name"], " | ".join(out)))
if MODE in ("rock", "rock4", "dx4", "rc", "dx4rc", "face", "face8", "uc", "ucx"):
    fig, axes = plt.subplots(1, len(cases) - 1, figsize=(5 * (len(cases) - 1), 3.0))
    for ax, c in zip(np.atleast_1d(axes), cases[1:]):
        fn = os.path.join(read_param("param_%s.txt" % c["name"])["dir_result"], "Ht9998.txt")
        if not os.path.exists(fn):
            continue
        htf = np.loadtxt(fn)
        im = ax.imshow(htf, extent=ext, origin="lower", cmap="YlOrBr", vmin=0, vmax=max(htf.max(), 0.1))
        ax.contour(x, y, c["snaps"][-1][1], levels=[ZCAP], colors="red", linewidths=0.8)
        ax.set_title(T("%s: 崖錐の厚さ Ht (m) 最終", "%s: final talus thickness Ht (m)") % c["name"], fontsize=9)
        plt.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout(); save(fig, "talus" + SUF)
    # 崖錐の総量と崩落の台帳の時系列
    print("\n=== Time series of the total talus Σht Δx² (m³) (every 2 snapshots) ===")
    for c in cases[1:]:
        res = read_param("param_%s.txt" % c["name"])["dir_result"]
        vals = []
        for n in range(0, 13, 2):
            fn = os.path.join(res, "Ht%04d.txt" % n)
            if os.path.exists(fn):
                vals.append("%.0f" % (np.loadtxt(fn).sum() * DX * DX))
        print("%s: %s" % (c["name"], " ".join(vals)))
print("\nfigures written to %s/: %s" % (FIGDIR, ", ".join(WRITTEN) if WRITTEN else "none (the README shows no figure of this series; give the argument all to draw them)"))
