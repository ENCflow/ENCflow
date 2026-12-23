#!/usr/bin/env python3
"""ea_2d_benchmark: 計算を、ベンチマークに参加したモデルの結果の幅と比べる(図と数表)

  python3 plot_results.py          日本語の図(figs/)
  python3 plot_results.py en       英語の図(en/figs/)
  python3 plot_results.py tables   数表(標準出力。README の表はこれを写したもの)

  tests.webp     8 つのテストの地形と、計算した最大水深(Test 1・3 は縦断と水面)
  summary.svg    系列ごとの、計算が幅の中にある時間の割合
  test123.svg    Test 1〜3 の水位・流速
  test45.svg     Test 4・5
  test6.svg      Test 6A・6B
  test7.svg      Test 7
  test8.svg      Test 8A・8B
  sens.svg       感度(支配方程式・近傍の数・格子間隔・移流項の補間)

量の定義(数表と README):
  幅         報告書の図から読んだ、参加したモデルの値の下限〜上限(data_ea2013/bands.csv.gz)。濃い灰 = 浅水流方程式を省略せずに
             解くモデル(判定に使う)、薄い灰 = 報告書が例外とした計算も含む(Test 3・5 だけ。README)。簡略化したモデルは含まない
  幅の中     幅を図の読み取りの分解能(縦・横とも 1 画素)だけ広げた範囲に入る時刻の割合。図の凡例に隠れた時刻と、計算もモデルも
             水が届いていない時刻は数えない
  はずれ     幅の外にあるときの、幅の縁からの差の最大
  計算の値   出力点を囲むセルの値の、双 1 次補間の重みの平均(probes.csv。Test 7 の氾濫原は、点を含むセルの値)。Test 7 の川の
             断面は、水位 = 断面の線の通る河道のセルのうち最も低いセルの水位、流速 = 川を横切る測線の流量 ÷ 公式の横断面の面積
終わった計算の結果だけを扱う。依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import gzip
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, LinearSegmentedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402
import refs  # noqa: E402


def find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって読み込む。見つからなければ(スクリプトをリポジトリの外に写したとき)None"""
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
MODE = sys.argv[1] if len(sys.argv) > 1 else "ja"             # ja・en(図)か tables(数表)
EN = MODE == "en"
FIGS = os.path.join(HERE, "en", "figs") if EN else os.path.join(HERE, "figs")
plt.rcParams["font.family"] = ["DejaVu Sans"] if EN else ["IPAGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 8.5
plt.rcParams["axes.edgecolor"] = "#9c9c9c"
plt.rcParams["axes.linewidth"] = 0.7
plt.rcParams["xtick.color"] = plt.rcParams["ytick.color"] = "#666666"


def L(ja, en):
    return en if EN else ja


# 色: 幅 = 灰(濃い = 浅水流方程式のモデル)、ENCflow = 青、独立の解・計測 = 黒、感度の対照 = 橙・緑・紫
C_ALL, C_FULL, C_CALC, C_REF, C_NOTE, C_GRID = "#e2e2e2", "#b9b9b9", "#257de0", "#191919", "#666666", "#ececec"
C_VAR = ("#f47230", "#00b894", "#6a4ce2")
BLUES = LinearSegmentedColormap.from_list("blues", ["#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])
UNIT = {"1": ("h", 60), "2": ("h", 60), "3": ("s", 1 / 60), "4": ("min", 1), "5": ("h", 60), "6A": ("s", 1 / 60), "6B": ("s", 1 / 60), "7": ("h", 60),
        "8A": ("min", 1), "8B": ("min", 1)}
CASE = {k: "t" + k.lower() for k in UNIT}
WHAT = {"level": L("水位 (m)", "level (m)"), "speed": L("流速 (m/s)", "speed (m/s)"), "discharge": L("流量 (m³/s)", "discharge (m³/s)")}


# ---- データ ------------------------------------------------------------------------------------------------------------
def load_bands():
    """{(テスト, 点, 量): (時刻 分, 幅 [下限, 上限]、浅水流方程式のモデルの幅)} と、読み取りの分解能 {(テスト, 点, 量): (時間, 値)}"""
    out, res = {}, {}
    with gzip.open(os.path.join(HERE, mi.DATA, "bands.csv.gz"), "rt") as f:
        for r in csv.DictReader(v for v in f if not v.startswith("#")):
            k = r["test"], r["point"], r["what"]
            out.setdefault(k, []).append([float(r[c] or "nan") for c in ("t_min", "lo", "hi", "lo_f", "hi_f")])
            res[k] = float(r["px"])
    for k, v in out.items():
        a = np.array(v)
        d = np.diff(a[:, 0])
        res[k] = np.median(d) / 2, res[k]
        g = np.flatnonzero(d > 1.8 * np.median(d))            # 図の凡例に隠れた時刻は行がない。欠測の行を入れて切り離す
        a = np.insert(a, g + 1, np.c_[(a[g, 0] + a[g + 1, 0]) / 2, np.full((len(g), 4), np.nan)], axis=0)
        out[k] = a[:, 0], a[:, 1:3], a[:, 3:5]
    return out, res


def measured():
    out = {}
    for r in mi.table("test6a_measured.csv"):
        out.setdefault((r["point"], r["what"]), []).append((float(r["t_s"]), float(r["value"])))
    return {k: np.array(v).T for k, v in out.items()}


def reference(name):
    """refs.py の解(なければ None)"""
    p = os.path.join(HERE, "result_refs", name + ".csv")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        r = list(csv.reader(f))
    return {k: np.array([float(v[i]) for v in r[1:]]) for i, k in enumerate(r[0])} if r[1][0][0] != "M" else r[1:]


def done(case):
    return os.path.exists(os.path.join(HERE, "result_" + case, "H9999.bil"))


CACHE = {}


def load(case, partial=False):
    """{点: {t 分, level, speed, h, z}}。Test 7 の断面は M015 など、Test 8B のマンホールの流出は MH(discharge)"""
    if case in CACHE:
        return CACHE[case]
    d, P = os.path.join(HERE, mi.input_dir(case)), {}
    res = os.path.join(HERE, "result_" + case)
    if not (done(case) or partial and os.path.exists(os.path.join(res, "probes", "probe0001.csv"))):
        return None
    with open(os.path.join(d, "probes.csv")) as f:
        for r in csv.DictReader(v for v in f if not v.startswith("#")):
            a = np.genfromtxt(os.path.join(res, "probes", "probe%04d.csv" % int(r["no"])), delimiter=",", comments="#", invalid_raise=False)
            if a.ndim < 2:                                    # 始まったばかりの計算(記録がまだ 2 行ない)
                return None
            a = a[np.isfinite(a[:, 1])]
            P.setdefault(r["point"], []).append((float(r["w"]), a))
    out = {}
    n = min(len(a) for v in P.values() for _, a in v)
    for k, v in P.items():
        q = lambda c: sum(w * a[:n, c] for w, a in v)
        out[k] = {"t": v[0][1][:n, 1], "z": q(2)[0], "h": q(3), "level": q(2) + q(3), "speed": q(6)}
    for n, k in enumerate(mi.SECTIONS7 if "M015" in out else (), 1):
        out[k]["speed"] = section(case, n, k, out[k])
    if "MH" in out:
        out["MH"]["discharge"] = manhole(case, out["MH"])
    CACHE[case] = out
    return out


def section(case, n, name, s):
    """川の断面の平均流速 = 測線 n を通る流量 ÷ 公式の横断面の、計算した水位より下の面積(1 次元の川のモデルの流速と同じ定義)"""
    q = np.genfromtxt(os.path.join(HERE, "result_" + case, "fluxes", "flux%04d.csv" % n), delimiter=",", comments="#", invalid_raise=False)
    q = q[np.isfinite(q[:, 2])]                               # 1 列目(0 始まり)= 時刻 (分)、2 列目 = 流量
    a = refs.sections7()[0][name]
    e = np.arange(a[:, 1].min() + 0.05, s["level"].max() + 0.1, 0.05)
    A = np.array([refs.conveyance(a, v, False)[0] for v in e])
    return np.interp(s["t"], q[:, 1], q[:, 2]) / np.interp(s["level"], e, A)


def manhole(case, m):
    """マンホールから地表へ出る流量 = (管への流入 − 下流の管へ抜けた量 − マンホールの中の貯留の変化)の積算の時間微分"""
    a = np.genfromtxt(os.path.join(HERE, "result_" + case, "structures", "diversion0001.csv"), delimiter=",", comments="#", invalid_raise=False)
    a = a[np.isfinite(a).all(1)]                              # 1 列目(0 始まり)= 時刻 (分)、2 列目 = 前の行からの平均の流量
    with open(os.path.join(HERE, mi.DATA8, "pipe_inflow.csv")) as f:
        q = np.array([[float(v) for v in r[:2]] for r in list(csv.reader(f))[1:] if r and r[0]])
    t = m["t"]
    T = np.union1d(q[:, 0], t)
    Q = np.interp(T, q[:, 0], q[:, 1])
    into = np.interp(t, T, np.r_[0, np.cumsum(np.diff(T) * 60 * (Q[1:] + Q[:-1]) / 2)])
    down = np.interp(t, a[:, 1], np.r_[0, np.cumsum(np.diff(a[:, 1]) * 60 * a[1:, 2])])
    return np.gradient(into - down - m["h"] * mi.DX["t8b"]**2, t * 60)


BANDS, RES = load_bands()


def verdict(key, s, tmax=1e9):
    """幅の中にある割合 (%)、はずれの最大(符号付き)。tmax 分まで"""
    t, A, F = BANDS[key]
    B, (dt, px) = np.where(np.isfinite(F), F, A), RES[key]
    y = np.array([np.interp(t + a, s["t"], s[key[2]]) for a in (0, -dt, dt)])
    ok = np.isfinite(B[:, 0]) & (t <= min(tmax, s["t"][-1]) + 1e-6)
    if key[2] == "level":                                     # 計算もモデルも水が届いていない(水位 = 地盤高)時刻
        ok &= ~((y[0] <= s["z"] + 3e-3) & (B[:, 0] <= s["z"] + 0.021))
    d = np.where(y > B[:, 1], y - B[:, 1], np.where(y < B[:, 0], y - B[:, 0], 0))
    d = np.take_along_axis(d, abs(d).argmin(0)[None], 0)[0][ok]
    return (100 * np.mean(abs(d) <= px), d[np.argmax(abs(d))]) if len(d) else (np.nan, np.nan)


# ---- 図の部品 ----------------------------------------------------------------------------------------------------------
def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("%s/%s" % (os.path.relpath(FIGS, HERE), name))


def name_of(key):
    test, p, q = key
    where = L("マンホール", "manhole") if p == "MH" else L("断面 ", "section ") + p if p[0] == "M" else p if p[0] == "G" else L("点 ", "point ") + p
    return "%s  %s  %s" % (test, where, L("水深 (m)", "depth (m)") if q == "level" and test in ("4", "6A", "6B") else WHAT[q])


def pool(t, B, m=2):
    """幅を m 時刻ずつまとめる(下限は最小、上限は最大。図のファイルを小さくする)。欠測で区切った区間ごとに返す"""
    ok = np.isfinite(B[:, 0])
    for r in np.split(np.arange(len(t)), np.flatnonzero(~ok)):
        r = r[ok[r]]
        if len(r) >= 2:
            c = np.unique(np.r_[r[::m], r[-1]])
            yield t[c], np.array([B[a:a + m + 1, 0][ok[a:a + m + 1]].min() for a in c]), np.array([B[a:a + m + 1, 1][ok[a:a + m + 1]].max() for a in c])


def panel(ax, key, cases=None, ref=None, meas=None, xlim=None, ylim=None):
    """1 つの系列: 幅(灰)と計算(線)。cases = [(ケース, 色, 線種)]"""
    (u, f), (t, A, F) = UNIT[key[0]], BANDS[key]
    for B, c in ((A, C_ALL), (F, C_FULL)):
        if c == C_FULL or not np.allclose(A, F, equal_nan=True):
            for a, lo, hi in pool(t / f, B):
                ax.fill_between(a, lo, hi, color=c, lw=0)
    if meas is not None:
        ax.plot(*meas, ".", color=C_REF, ms=3, zorder=4)
    if ref is not None:
        ax.plot(ref[0] / f, ref[1], color=C_REF, lw=0.9, ls=(0, (4, 2)), zorder=4)
    for c, col, ls in cases or [(CASE[key[0]], C_CALC, "-")]:
        s = load(c, True)
        if s:
            ax.plot(s[key[1]]["t"] / f, s[key[1]][key[2]], color=col, ls=ls, lw=1.3, zorder=3)
    lo, hi = np.nanmin(A), np.nanmax(A)
    ax.set_xlim(xlim or (max(t[0] / f, 0) if t[0] / f > 0.1 * t[-1] / f else 0, t[-1] / f))
    ax.set_ylim(ylim or (lo - 0.06 * (hi - lo), hi + 0.12 * (hi - lo)))
    ax.set_title(name_of(key), fontsize=8.5, loc="left", pad=3)
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)


def handles(ref=None, meas=None, both=True):
    P = matplotlib.patches.Patch
    Ln = matplotlib.lines.Line2D
    h = [Ln([], [], color=C_CALC, lw=1.6, label="ENCflow"), P(color=C_FULL, label=L("浅水流方程式を解くモデルの幅", "range of the full shallow-water models"))]
    if both:
        h.append(P(color=C_ALL, label=L("報告書が例外とした計算も含む幅", "with the runs the report singles out")))
    if ref:
        h.append(Ln([], [], color=C_REF, lw=1, ls=(0, (4, 2)), label=ref))
    if meas:
        h.append(Ln([], [], color=C_REF, marker=".", ls="", ms=5, label=meas))
    return h


def sheet(name, keys, nc, legend, w=2.75, hgt=1.9, **kw):
    """系列の一覧の図"""
    nr = (len(keys) + nc - 1) // nc
    fig, axs = plt.subplots(nr, nc, figsize=(w * nc, hgt * nr + 0.35), squeeze=False)
    for a in axs.flat[len(keys):]:
        a.axis("off")
    for a, k in zip(axs.flat, keys):
        panel(a, k, **{q: v.get(k) for q, v in kw.items()})
        a.set_xlabel(L("時間", "time") + " (%s)" % UNIT[k[0]][0], color=C_NOTE, labelpad=1)
    fig.tight_layout(h_pad=0.9, w_pad=0.8, rect=(0, 0, 1, 1 - 0.3 / fig.get_figheight()))
    fig.legend(handles=legend, loc="upper center", ncol=5, frameon=False, fontsize=9)
    savefig(fig, name)


def keys_of(*tests):
    return [k for k in sorted(BANDS, key=lambda k: (list(UNIT).index(k[0]), ("level", "speed", "discharge").index(k[2]) if k[0] != "8B" else k[1] != "MH", k[1][0] != "M", (len(k[1]), k[1])))
            if k[0] in tests]


# ---- 図 ----------------------------------------------------------------------------------------------------------------
def fig_series():
    r1, r3, r4 = reference("t1"), reference("t3"), reference("t4")
    ref = {}
    if r1:
        ref.update({("1", p, "level"): (r1["t_min"], r1["eta" + p]) for p in "12"})
    for test, r, P in (("3", r3, "12"), ("4", r4, "1356")):
        if r:
            ref.update({(test, p, q): (r["t_min"], abs(r[("eta" if q == "level" else "u") + p])) for p in P for q in ("level", "speed")})
    lab = L("独立の 1 次元の解(refs.py)", "independent 1-D solution (refs.py)")
    sheet("test123.svg", keys_of("1", "3", "2"), 5, handles(lab), ref=ref)
    sheet("test45.svg", keys_of("4", "5"), 4, handles(lab), ref=ref)
    M = measured()
    sheet("test6.svg", keys_of("6A", "6B"), 4, handles(meas=L("計測(6A の模型実験)", "measured (laboratory model, 6A)"), both=False),
          meas={("6A",) + k: v for k, v in M.items()})
    sheet("test7.svg", keys_of("7"), 5, handles(both=False))
    sheet("test8.svg", keys_of("8A", "8B"), 4, handles(both=False))


def grid(case):
    """格子、地盤高(領域の外は nan)"""
    d = os.path.join(HERE, mi.input_dir(case))
    with open(os.path.join(d, "probes.csv")) as f:
        h = dict(v.split("=") for v in f.readline()[1:].split())
    g = mi.Grid(float(h["x0"]), float(h["y0"]), int(h["nx"]), int(h["ny"]), float(h["dx"]))
    z = np.loadtxt(os.path.join(d, "z.txt"))
    return g, np.where(np.loadtxt(os.path.join(d, "mask.txt")) > 0, z, np.nan)


def field(case, name, shape):
    return np.fromfile(os.path.join(HERE, "result_" + case, name + ".bil"), "<f4").reshape(shape)


def terrain(z, dx, exag):
    """陰影をつけた淡い灰色の地形"""
    f = np.where(np.isfinite(z), z, np.nanmean(z))
    a = 0.80 + 0.36 * (LightSource(315, 45).hillshade(f, vert_exag=exag, dx=dx, dy=dx) - 0.5)
    return np.dstack([np.clip(a, 0.45, 1)] * 3 + [np.isfinite(z).astype(float)])


def plan(ax, case, title, vmax, pts, hmin=0.01, exag=5.0, bar=None, name="H9999", what=None, win=None, inflow=(), unit=("m", 1)):
    """平面図: 地形の上に最大水深、出力点(番号)、流入の位置(橙)、縮尺"""
    g, z = grid(case)
    ext = (g.x0, g.x0 + g.nx * g.dx, g.y0, g.y0 + g.ny * g.dx)
    ax.imshow(terrain(z, g.dx, exag), extent=ext, interpolation="nearest")
    im = None
    if done(case):
        h = field(case, name, z.shape)
        im = ax.imshow(np.ma.masked_where(~(h > hmin) | ~np.isfinite(z), h), extent=ext, cmap=BLUES, vmin=0, vmax=vmax, interpolation="nearest")
    for n, x, y in pts:
        ax.plot(x, y, "o", ms=3.4, color=C_REF, mec="white", mew=0.6, zorder=5)
        ax.annotate(n, (x, y), xytext=(3, 2), textcoords="offset points", fontsize=7, color=C_REF, zorder=6,
                    path_effects=[matplotlib.patheffects.withStroke(linewidth=1.6, foreground="white")])
    for a, b in inflow:
        ax.plot(a, b, color=C_VAR[0], lw=3, marker="^" if len(a) == 1 else None, ms=5.5, mec="white", mew=0.6, solid_capstyle="butt", zorder=5)
    x0, x1, y0, y1 = win or ext
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title, fontsize=9, loc="left", pad=4)
    if bar:
        a, b = x0 + 0.04 * (x1 - x0), y0 + 0.03 * (y1 - y0)
        ax.plot([a, a + bar], [b, b], color=C_REF, lw=2, solid_capstyle="butt", zorder=6)
        ax.annotate("%g %s" % (bar / unit[1], unit[0]), (a + bar, b), xytext=(3, 0), textcoords="offset points", va="center", fontsize=7, color=C_REF, zorder=6,
                    path_effects=[matplotlib.patheffects.withStroke(linewidth=1.6, foreground="white")])
    if im is not None:
        c = ax.figure.colorbar(im, ax=ax, orientation="horizontal", fraction=0.035, pad=0.02, aspect=28, extend="max")
        c.ax.tick_params(labelsize=7, length=2)
        c.outline.set_visible(False)
        c.set_label(what or L("最大水深 (m)", "maximum depth (m)"), fontsize=7.5, color=C_NOTE, labelpad=1)


def longitudinal(ax, case, title, xlim, ylim, pts):
    """縦断: 地盤高、最高水位、計算の終わりの水面"""
    g, z = grid(case)
    k = g.ny // 2
    b = z[k]
    ax.fill_between(g.xc, ylim[0], b, color="#d9d9d9", lw=0)
    ax.plot(g.xc, b, color=C_NOTE, lw=1)
    if done(case):
        top, end = field(case, "H9999", z.shape)[k], field(case, "H0001", z.shape)[k]
        ax.fill_between(g.xc, b, np.where(end > 1e-3, b + end, b), color="#cce3fd", lw=0, label=L("終わりの水", "water at the end"))
        ax.plot(g.xc, np.where(top > 1e-3, b + top, np.nan), color=C_CALC, lw=1.3, label=L("最高水位", "highest level"))
    for n, x, _ in pts:
        ax.plot(x, np.interp(x, g.xc, b), "o", ms=4, color=C_REF, mec="white", mew=0.6, zorder=5)
        ax.annotate(n, (x, np.interp(x, g.xc, b)), xytext=(3, 3), textcoords="offset points", fontsize=7, color=C_REF)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_title(title, fontsize=9, loc="left", pad=4)
    ax.set_xlabel("x (m)", fontsize=7.5, color=C_NOTE, labelpad=1)
    ax.set_ylabel(L("標高 (m)", "elevation (m)"), fontsize=7.5, color=C_NOTE)
    ax.tick_params(labelsize=7)
    ax.legend(fontsize=7, frameon=False, loc="upper right")


def fig_tests():
    fig = plt.figure(figsize=(12.4, 8.3))
    at = lambda x, y, w, h: fig.add_axes((x / 12.4, y / 8.3, w / 12.4, h / 8.3))
    T = L(("Test 1  窪地への浸水と排水", "Test 3  障害を越える流れ", "Test 6A  ダム破壊(模型の寸法)", "Test 2  窪地の氾濫", "Test 5  谷の氾濫", "Test 4  平らな氾濫原",
           "Test 7  川と氾濫原", "Test 8A  市街地(降雨と流入)", "Test 8B  市街地(管の溢水)"),
          ("Test 1  flooding a disconnected body", "Test 3  momentum over an obstruction", "Test 6A  dam break (model scale)", "Test 2  filling of depressions",
           "Test 5  valley flooding", "Test 4  flat floodplain", "Test 7  river and floodplain", "Test 8A  urban (rainfall and source)", "Test 8B  urban (surcharging pipe)"))
    longitudinal(at(0.55, 6.75, 3.25, 1.2), "t1", T[0], (0, 700), (9.6, 10.85), mi.points("1"))
    longitudinal(at(4.45, 6.75, 3.25, 1.2), "t3", T[1], (0, 300), (9.6, 10.85), mi.points("3"))
    plan(at(8.2, 6.6, 4.0, 1.45), "t6a", T[2], 0.4, mi.points("6A"), win=(-2.4, 9.4, -1.8, 1.8), exag=0.0, bar=1)
    plan(at(0.25, 2.55, 3.4, 3.7), "t2", T[3], 0.8, mi.points("2"), win=(0, 2000, 0, 2000), exag=40, bar=200, inflow=[((8, 8), (1900, 2000))])
    a, b = mi.LINE5
    plan(at(3.95, 2.55, 4.0, 3.7), "t5", T[4], 6, mi.points("5"), hmin=0.1, exag=1.5, bar=2000, unit=("km", 1000), inflow=[((a[0], b[0]), (a[1], b[1]))])
    plan(at(8.2, 0.3, 2.35, 5.95), "t4", T[5], 0.4, mi.points("4"), bar=200, name="H0003", what=L("3 時間後の水深 (m)", "depth after 3 h (m)"), inflow=[((6, 6), (985, 1015))])
    up = np.array([[float(r["x_m"]), float(r["y_m"])] for r in mi.table("test7_sections.csv.gz") if r["section"] == "M013"]).T
    plan(at(10.5, 0.3, 1.9, 5.95), "t7", T[6], 4, mi.points("7"), hmin=0.05, exag=6, bar=1000, unit=("km", 1000), inflow=[tuple(up)])
    for c, x in (("t8a", 0.25), ("t8b", 4.1)):
        if os.path.exists(os.path.join(HERE, mi.input_dir(c))):
            plan(at(x, 0.15, 3.75, 2.15), c, T[7 + (c == "t8b")], 1.0, mi.POINTS8, hmin=0.05, exag=1.5, bar=100, inflow=[tuple((v,) for v in mi.MANHOLE)])
    savefig(fig, "tests.webp")


def front(case, name, h1=0.15):
    """Test 4: 流入の中心から見た向き(度。0 = 東)ごとの、水深 h1 の線までの距離 (m)"""
    g, z = grid(case)
    h, r, A = field(case, name, z.shape), np.arange(60, 990, g.dx / 5), np.arange(-88, 88.1, 2.0)
    out = []
    for a in np.radians(A):
        u, v = r * np.cos(a) / g.dx - 0.5, (g.ny * g.dx / 2 - r * np.sin(a)) / g.dx - 0.5
        i, j = np.clip(np.floor(u).astype(int), 0, g.nx - 2), np.clip(np.floor(v).astype(int), 0, g.ny - 2)
        p, q = u - i, v - j
        d = (1 - q) * ((1 - p) * h[j, i] + p * h[j, i + 1]) + q * ((1 - p) * h[j + 1, i] + p * h[j + 1, i + 1])
        k = np.argmax(d < h1)
        out.append(r[k - 1] + (d[k - 1] - h1) / (d[k - 1] - d[k]) * (r[k] - r[k - 1]))
    out = np.array(out)
    return A[A >= 0], ((out + out[::-1]) / 2)[A >= 0]


def fig_sens():
    """感度。色は、橙 = 格子間隔、緑 = 数値解法の選択、紫 = 支配方程式"""
    dx, sch, eq = C_VAR
    li, nb4 = L("局所慣性方程式", "local inertia"), L("4 近傍", "4 neighbours")
    S = [(("3", "1", "level"), [("t3_dx2p5", dx, L("格子 2.5 m", "grid 2.5 m")), ("t3_adv1", sch, L("移流 1 次精度", "1st-order advection")), ("t3_li", eq, li)], (0, 400), (9.72, 10.12)),
         (("3", "2", "level"), [("t3_dx2p5", dx, L("格子 2.5 m", "grid 2.5 m")), ("t3_adv1", sch, L("移流 1 次精度", "1st-order advection")), ("t3_li", eq, li)], (0, 600), None),
         None,
         (("5", "4", "speed"), [("t5_4nb", sch, nb4), ("t5_li", eq, li)], (1.2, 3.0), None),
         (("2", "6", "level"), [("t2_dx10", dx, L("格子 10 m", "grid 10 m"))], (0, 12), None),
         (("6A", "G6", "level"), [("t6a_dx0p05", dx, L("格子 0.05 m", "grid 0.05 m"))], (0, 30), None),
         (("6B", "G6", "level"), [("t6b_li", eq, li)], (0, 600), None),
         (("7", "M025", "level"), [("t7_rivadv", sch, L("河道の移流項あり", "advection term in the river"))], (0, 24), None)]
    fig, axs = plt.subplots(2, 4, figsize=(12.4, 5.3))
    R3, M = reference("t3"), measured()
    for a, v in zip(axs.flat, S):
        if v is None:                                         # Test 4: 広がりの等方性
            for c, col, lab in (("t4", C_CALC, None), ("t4_dx10", dx, L("格子 10 m", "grid 10 m")), ("t4_dx10_4nb", sch, L("格子 10 m・4 近傍", "grid 10 m, 4 neighbours")), ("t4_dx10_li", eq, L("格子 10 m・局所慣性", "grid 10 m, local inertia"))):
                if done(c):
                    a.plot(*front(c, "H0003"), color=col, lw=1.4, label=lab)
            r = reference("t4_3h")
            if r:
                h = list(r.values())
                a.axhline(np.interp(-0.15, -h[1], h[0]), color=C_REF, lw=0.9, ls=(0, (4, 2)))
            a.set_xlim(0, 90)
            a.set_ylim(500, 525)
            a.set_xticks(range(0, 91, 15))
            a.set_title(L("4  3 時間後の水深 0.15 m の線までの距離 (m)", "4  distance to the 0.15 m depth contour at 3 h (m)"), fontsize=8.5, loc="left", pad=3)
            a.set_xlabel(L("流入の中心から見た向き(度。0 = 格子の向き)", "direction from the inflow (deg, 0 = along the grid)"), color=C_NOTE, labelpad=1)
            a.grid(color=C_GRID, lw=0.6)
        else:
            k, cs, xl, yl = v
            r = (R3["t_min"], R3["eta" + k[1]]) if k[0] == "3" and R3 else None
            m = M.get(k[1:]) if k[0] == "6A" else None
            panel(a, k, [(CASE[k[0]], C_CALC, "-")] + [(c, col, "-") for c, col, _ in cs], ref=r, meas=m, xlim=xl, ylim=yl)
            for _, col, lab in cs:
                a.plot([], [], color=col, lw=1.4, label=lab)
            a.set_xlabel(L("時間", "time") + " (%s)" % UNIT[k[0]][0], color=C_NOTE, labelpad=1)
        a.legend(fontsize=7, frameon=False, loc="best")
    fig.tight_layout(h_pad=1.0, w_pad=0.9, rect=(0, 0, 1, 1 - 0.3 / 5.3))
    fig.legend(handles=handles(L("独立の 1 次元の解(refs.py)", "independent 1-D solution (refs.py)"), L("計測(6A)", "measured (6A)"), both=False), loc="upper center", ncol=5, frameon=False, fontsize=9)
    savefig(fig, "sens.svg")


def fig_summary():
    rows = [(k, verdict(k, load(CASE[k[0]])[k[1]])) for k in keys_of(*UNIT) if load(CASE[k[0]])]
    tests = [t for t in UNIT if any(k[0] == t for k, _ in rows)]
    fig, ax = plt.subplots(figsize=(7.6, 0.42 * len(tests) + 0.9))
    mark = {"level": ("o", C_CALC), "speed": ("D", C_VAR[0]), "discharge": ("s", C_VAR[1])}
    for y, t in enumerate(tests):
        for q, dy in (("level", -0.17), ("speed", 0.17), ("discharge", 0.17)):
            v = [p for k, (p, _) in rows if k[0] == t and k[2] == q]
            ax.plot(v, np.full(len(v), y + dy), mark[q][0], color=mark[q][1], ms=5.5, mec="white", mew=0.7, alpha=0.9, zorder=3)
            n = sum(p >= 99.95 for p in v)
            if n > 1:                                         # 100 % に重なる点の数
                ax.text(101.6, y + dy, "×%d" % n, va="center", fontsize=7, color=C_NOTE)
    ax.set_yticks(range(len(tests)), ["Test " + t for t in tests], color=C_REF)
    ax.invert_yaxis()
    ax.set_xlim(-2, 105.5)
    ax.set_xlabel(L("計算が、浅水流方程式を解くモデルの幅の中にある時間の割合 (%)", "share of the time with ENCflow inside the range of the full shallow-water models (%)"), color=C_NOTE)
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for q in mark:
        ax.plot([], [], mark[q][0], color=mark[q][1], ms=5.5, label=WHAT[q].split(" (")[0])
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.99), ncol=3, frameon=False, fontsize=8, borderaxespad=0.2)
    savefig(fig, "summary.svg")


# ---- 数表 --------------------------------------------------------------------------------------------------------------
def tables():
    keys = [k for k in keys_of(*UNIT) if load(CASE[k[0]], True)]
    V = {k: verdict(k, load(CASE[k[0]], True)[k[1]]) for k in keys}
    print("Table 1  share of the time inside the range of the full shallow-water models (%), largest deviation from the range (m, m/s, m3/s)")
    print("  test quantity   n  share: min median max   deviation: lowest highest")
    for t in UNIT:
        for q in WHAT:
            v = np.array([V[k] for k in keys if k[0] == t and k[2] == q and np.isfinite(V[k][0])])
            if len(v):
                print("  %-4s %-9s %3d    %5.0f %5.0f %5.0f      %+.4f %+.4f" % (t, q, len(v), v[:, 0].min(), np.median(v[:, 0]), v[:, 0].max(), v[:, 1].min(), v[:, 1].max()))
    print("Table 2  every series: share (%), largest deviation, value at the end of the run, largest value")
    for k in keys:
        s = load(CASE[k[0]], True)[k[1]]
        print("  %-3s %-5s %-9s %5.1f  %+.4f   end %.3f  max %.3f" % (k + V[k] + (s[k[2]][-1], s[k[2]].max())))
    print("Table 3  independent 1-D solutions (refs.py) judged in the same way")
    for t, P in (("1", "12"), ("3", "12"), ("4", "1356")):
        r = reference("t" + t)
        for k in [k for k in keys if r and k[0] == t]:
            print("  %-3s %-5s %-9s %5.1f  %+.4f" % (k + verdict(k, {"t": r["t_min"], "z": -99, k[2]: abs(r[("eta" if k[2] == "level" else "u") + k[1]])})))
    print("Table 4  water volume at the end of the run (m3): inflow, stored, relative error")
    for c in ("t2", "t2_dx10", "t3", "t4", "t4_dx10", "t5"):
        if done(c):
            g, z = grid(c)
            t, dx, _ = mi.parse(c)
            q = np.array(mi.series(t[1:], "inflow_m3s")).T
            T = np.append(q[0][q[0] < load(c)["1"]["t"][-1]], load(c)["1"]["t"][-1])
            v = np.trapezoid(np.interp(T, *q), T * 60)
            w = np.nansum(np.where(np.isfinite(z), field(c, "H%04d" % (5 if t == "t4" else 1), z.shape).astype(float), 0)) * dx**2
            print("  %-10s %12.1f %12.1f  %+.1e" % (c, v, w, w / v - 1))
    print("Table 5  sensitivity: mean share (%) of the levels / speeds in the range, the default over the same time, RMS and largest difference of the levels (m)")
    for c in mi.SENS + mi.SENS7:
        a, b = load(c), load(mi.parse(c)[0], True)
        if a and b:
            t = c.split("_")[0][1:].upper()
            K, end = keys_of(t), min(next(iter(a.values()))["t"][-1], next(iter(b.values()))["t"][-1])
            m = lambda s, q: np.nanmean([verdict(k, s[k[1]], end)[0] for k in K if k[2] == q]) if any(k[2] == q for k in K) else np.nan
            T = b[K[0][1]]["t"]
            T = T[T <= end + 1e-6]
            d = np.array([np.interp(T, a[k[1]]["t"], a[k[1]]["level"]) - np.interp(T, b[k[1]]["t"], b[k[1]]["level"]) for k in K if k[2] == "level"])
            print("  %-13s %5.1f / %5.1f   default %5.1f / %5.1f   rms %.4f  max %+.3f" % (c, m(a, "level"), m(a, "speed"), m(b, "level"), m(b, "speed"), np.sqrt((d**2).mean()), d.flat[abs(d).argmax()]))
    print("Table 6  Test 4: distance (m) of the 0.15 m depth contour from the inflow at 3 h by direction (0, 22.5, 45, 67.5, 88 deg), and at 1 h")
    for c in ("t4", "t4_dx10", "t4_dx10_4nb", "t4_dx10_li"):
        if done(c):
            print("  %-13s" % c, "  ".join(" ".join("%6.1f" % np.interp(a, *front(c, n)) for a in (0, 22.5, 45, 67.5, 88)) for n in ("H0003", "H0001")))
    s = load("t6a")
    if s:
        print("Table 7  Test 6A: RMS and mean difference from the measurements between 2 and 30 s (m, m/s), coefficient C of the gate, Q = 1.705 C b H^1.5")
        M = measured()
        for (p, q), (t, y) in sorted(M.items(), key=lambda v: v[0][::-1]):
            d = (np.interp(t / 60, s[p]["t"], s[p][q]) - y)[t > 2]
            print("  %s %-6s rms %.4f  mean %+.4f" % (p, q, np.sqrt((d**2).mean()), d.mean()))
    for test, b, t1, t2 in (("6A", 1, 5, 26), ("6B", 20, 22, 116)):    # 6B の時間は、6A の √20 倍
        s = load("t" + test.lower())
        if not s:
            continue
        g, z = grid("t" + test.lower())
        T, _, F = BANDS[test, "G6", "level"]
        A, C = np.sum((g.X < -0.8 * b) & np.isfinite(z)) * g.dx**2, []
        for t, y in ((s["G6"]["t"] * 60, s["G6"]["level"]), (T * 60, F[:, 0]), (T * 60, F[:, 1])) + ((M["G6", "level"],) if b == 1 else ()):
            h1, h2 = np.interp((t1, t2), t, y)                # 貯水池(面積 A)の水位の低下から: -A dH/dt = 1.705 C b H^1.5
            C.append(2 * A / (1.705 * b) * (h2**-0.5 - h1**-0.5) / (t2 - t1))
        print("  C from the fall of the reservoir level (%s, G6, %g-%g s): ENCflow %.2f, range of the models %.2f to %.2f" % (test, t1, t2, C[0], C[2], C[1]) +
              (", measured %.2f" % C[3] if b == 1 else ""))
    s = load("t8b", True)
    if s:
        q, t = s["MH"]["discharge"], s["MH"]["t"] * 60
        print("Table 8  Test 8B: peak discharge from the manhole %.2f m3/s at %.0f min, volume %.0f m3" % (q.max(), t[q.argmax()] / 60, np.trapezoid(np.maximum(q, 0), t)))


def main():
    if MODE == "tables":
        tables()
        return
    if MODE not in ("ja", "en"):
        sys.exit("usage: python3 plot_results.py [en|tables]")
    fig_tests()
    fig_series()
    fig_sens()
    fig_summary() if done("t2") else None


if __name__ == "__main__":
    main()
