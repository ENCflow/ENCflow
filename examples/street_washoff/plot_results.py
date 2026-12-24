#!/usr/bin/env python3
"""street_washoff: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.webp      街路の配置: 標高・雨水桝・計測点と残った土砂の 7 区画、雨の分布、敷いた土砂
  discharge.svg   桝 1・桝 2・排水溝の流量の時間変化(3 つの雨)
  velocity.webp   50 mm/h の定常の流速の分布: LSPIV(粒子・気泡。水深平均に直した値)と計算
  residual.svg    雨の後に路面に残った土砂: 土砂 5 種 × 3 つの雨(合計)と、D1 の 7 区画ごと
  coefficient.svg 試験ごとの残留量から逆算した雨滴型の係数と、土砂の粒径・SWMM の慣用値
  tss_d1.svg      桝の入口の浮遊物質濃度(土砂 D1): 係数 1 つ・2 成分・せん断型
  tss_d5.svg      同じく、粒径の混ざった土砂 D5: 係数 1 つ・2 成分・D1〜D4 の重ね合わせ
  firstflush.svg  流出の高さに対する、桝へ入った土砂の割合(初めの流出が運ぶ分)

量の定義(数表と README):
  桝の流量        標識の計算(tr)の台帳 wq.csv の out_stage_g(2 つの桝が取り除いた標識。1000 mg/L)の時間の変化を、
                  桝を囲む測線の負荷 L の比で 2 つの桝に分ける。測線の流量 Q の列は m3/s の小数 4 桁(0.1 L/s)で、この
                  実験には粗いので使わない。排水溝の流量は out_edge_g の時間の変化
  桝の濃度        土砂の計算の測線の負荷 / 標識の計算の測線の負荷 × 1000 mg/L(流量が Q_MIN 未満の時刻は除く)
  桝の負荷        土砂の計算の out_stage_g の時間の変化を、測線の負荷の比で 2 つの桝に分けて積算する。計測の負荷は、
                  水理試験の流量 × 試料の濃度(間は直線、初めの試料より前は初めの値)を雨の終わりまで積算する
  定常の値        STEADY の範囲(雨の 200〜290 s)の平均。立ち上がりの時刻は、定常の半分を初めて超えた時刻
  残留量          台帳の mass_pool_g の終わりの値(路面のプール)。計測は 7 区画の合計
  2 成分          速い成分(fast)× a + 遅い成分(d4)×(1 − a)。a は 50 mm/h の残留量から決め、ほかの雨にも使う。
                  D5 を 1 回で計算した結果(d5two。wq_pool_frac)は、同じ割合で足した値と比べる(one_run_table)
  D1〜D4 の重ね   D5 の粒度分布に最も近い D1〜D4 の割合(1 % 刻み)で、d1〜d4 の計算を足す
  係数の逆算      雨ごとに、雨滴型の計算(d1〜d5・fast)の係数と −ln(残留の割合)の関係を直線でつないで読む
終わった計算の結果だけを扱う(H9999 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.patches import Rectangle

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
plt.rcParams["axes.edgecolor"] = "#9c9c9c"
plt.rcParams["axes.linewidth"] = 0.7
plt.rcParams["xtick.color"] = plt.rcParams["ytick.color"] = "#666666"


def L(ja, en):
    return en if EN else ja


# 色: 計測 = 黒。計算の種類 = 青(係数 1 つ)・橙(2 成分)・緑(せん断型)・紫(D1〜D4 の重ね合わせ)。
# 雨の強さ = 青の濃淡(薄いほうが弱い雨)。流量の 3 つの出口 = 青・橙・緑
C_MEAS, C_NOTE, C_GRID = "#191919", "#666666", "#e4e4e4"
C_ONE, C_TWO, C_SHEAR, C_MIX = "#257de0", "#f47230", "#00b894", "#6a4ce2"
C_RAIN = {30: "#84b9f3", 50: "#338ced", 80: "#0f4a96"}
M_RAIN = {30: "o", 50: "s", 80: "D"}
C_OUT = {"GP1": C_ONE, "GP2": C_TWO, "channel": C_SHEAR}
BLUES = LinearSegmentedColormap.from_list("blues", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])
BROWNS = LinearSegmentedColormap.from_list("browns", ["#7a6a55", "#a8977f", "#d5c9b6", "#f3eee6"])
OCHRES = LinearSegmentedColormap.from_list("ochres", ["#fff3ea", "#fbc4a4", "#f47230", "#a83f0c", "#5e2003"])

CLASSES = ("D1", "D2", "D3", "D4", "D5")
RAINS = mi.RAINS
STEADY = (200.0, 290.0)                     # 定常の値をとる範囲 (s)
Q_MIN = 0.002                               # 濃度を読む流量の下限 (L/s)
T_LAST = 299.0                              # 濃度の比べに使う試料の時刻の上限 (s。雨の終わりまで)
T_EARLY, T_LATE = 100.0, 200.0              # 「初め」(ここまで)と「後半」(ここから)の境 (s)
MAP_FILE = 4                                # 分布の図の出力番号(4 = 240 s)
K_SURF = 0.85                               # 表面流速 → 水深平均の換算(Naves ら 2020)
K_SWMM = 181.0                              # SWMM の慣用値 4.6 1/in (1/m)
SONNEN = (2.0, 260.0)                       # Sonnen (1980) の理論値の範囲 0.052〜6.6 1/in (1/m)
FLUSH_MM = (0.5, 1.0)                       # 初めの流出の高さ (mm。数表)


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 計測
FLOW, DEPTH, VEL = (mi.read_table(n + ".csv") for n in ("flow", "depth", "velocity"))
TSS, BAL, PSD = (mi.read_table(n + ".csv") for n in ("tss", "mass_balance", "psd"))
AREA_COLS = [f"S{k}" for k in range(1, 8)]
BAL_LEFT = sum(BAL[c] for c in AREA_COLS)                              # 路面に残った土砂 (g)


def measured_flow(rain):
    """(時刻, {出口: 流量 L/s})"""
    s = FLOW["rain_mmh"] == rain
    return FLOW["t_s"][s], {k: FLOW[f"Q{k}_Ls"][s] for k in ("GP1", "GP2", "channel")}


def measured_left(cls, rain):
    """路面に残った土砂 (g。試験ごと)"""
    return BAL_LEFT[(BAL["class"] == cls) & (BAL["rain_mmh"] == rain)]


def measured_areas(cls, rain):
    """7 区画に残った土砂 (g。試験 × 区画)"""
    s = (BAL["class"] == cls) & (BAL["rain_mmh"] == rain)
    return np.column_stack([BAL[c][s] for c in AREA_COLS])


def samples(cls, rain, point):
    """桝の入口の試料の (時刻, 濃度 mg/L)"""
    s = (TSS["class"] == cls) & (TSS["rain_mmh"] == rain) & (TSS["point"] == point)
    return TSS["t_s"][s], TSS["tss_mgL"][s]


def measured_load(cls, rain):
    """桝へ入った土砂の積算 (時刻, [桝 1, 桝 2] g, 流出の積算 L)。雨の終わりまで"""
    t = np.arange(0.0, mi.T_RAIN + 0.5, 1.0)
    tq, q = measured_flow(rain)
    load, vol = [], np.zeros_like(t)
    for p in ("GP1", "GP2"):
        ts, c = samples(cls, rain, p)
        flow = np.maximum(np.interp(t, tq, np.nan_to_num(q[p])), 0.0)
        load.append(np.cumsum(flow * np.interp(t, ts, c)) / 1000.0)
        vol += np.cumsum(flow)
    return t, load, vol


def percentile(cls, p):
    """粒度分布の通過百分率 p % の粒径 (µm)。粒径は対数で内挿する"""
    c = PSD[cls]
    s = np.concatenate([[True], np.diff(c) > 0])
    return float(np.exp(np.interp(p, c[s], np.log(PSD["d_um"][s]))))


def mixture():
    """D5 の粒度分布(累積)に最も近い D1〜D4 の割合 (%。1 % 刻み) と、累積の差の二乗平均平方根 (%)"""
    g = np.array([(a, b, c, 100 - a - b - c) for a in range(101) for b in range(101 - a) for c in range(101 - a - b)])
    m = np.column_stack([PSD[c] for c in CLASSES[:4]])
    best, err = None, 1e9
    for k in range(0, len(g), 20000):
        e = np.sqrt((((g[k:k + 20000] / 100.0) @ m.T - PSD["D5"]) ** 2).mean(axis=1))
        if e.min() < err:
            best, err = g[k + int(e.argmin())], float(e.min())
    return best, err


# ---------------------------------------------------------------- 計算
def rdir(case):
    return os.path.join(HERE, "result_" + case)


def finished(case):
    return os.path.isfile(os.path.join(rdir(case), "H9999.bil"))


CACHE = {}


def run(case):
    """1 つの計算の台帳と測線: t (s)、pot = 桝の測線の負荷 (g/s。2 列)、dep = 桝が取り除いた物質の積算 (g。2 列。
    台帳の合計を測線の比で分ける)、edge・pool・rain (g)、parts = プールの成分ごとの量 (g。成分に分けた計算だけ)"""
    if case in CACHE:
        return CACHE[case]
    d = rdir(case)
    lines = [np.loadtxt(os.path.join(d, "fluxes", f"flux{k:04d}.csv"), comments="#", delimiter=",")[:, 6]
             for k in range(1, 9)]
    pot = np.column_stack([sum(lines[:4]), sum(lines[4:])])
    with open(os.path.join(d, "wq.csv"), encoding="utf-8") as f:
        rows = [ln.strip().rstrip(",").split(",") for ln in f if ln.strip() and not ln.startswith("#")]
    head = [c.strip() for c in rows[0]]
    a = np.array([[float(v) for v in r[:len(head)]] for r in rows[1:]])
    led = {k: a[:, head.index(k)] for k in ("time_s", "out_stage_g", "out_edge_g", "mass_pool_g", "in_rain_g",
                                            "mass_surface_g", "wash_g", "settle_g")}
    n = min(len(a), len(pot))
    t, pot = led["time_s"][:n], np.maximum(pot[:n], 0.0)
    out = np.diff(led["out_stage_g"][:n], prepend=0.0)
    s = pot.sum(axis=1)
    share = np.where(s[:, None] > 0, pot / np.maximum(s, 1e-30)[:, None], 0.5)
    CACHE[case] = {"t": t, "pot": pot, "dep": np.cumsum(out[:, None] * share, axis=0),
                   "parts": [a[:n, k] for k, c in enumerate(head) if c.startswith("mass_pool") and c[9:10].isdigit()],
                   **{k: led[k + "_g"][:n] for k in ("out_stage", "out_edge", "mass_pool", "in_rain", "mass_surface",
                                                     "wash", "settle")}}
    return CACHE[case]


def flow(tr):
    """標識の計算から、(時刻, {出口: 流量 L/s})。台帳の差を 10 s の移動平均でならす"""
    r = run(tr)
    dt = r["t"][1] - r["t"][0]
    k = int(round(10.0 / dt)) | 1

    def rate(x):
        d = np.gradient(x, dt) / (mi.TRACER / 1000.0)
        return np.convolve(np.pad(d, k // 2, mode="edge"), np.ones(k) / k, mode="valid")

    return r["t"], {"GP1": rate(r["dep"][:, 0]), "GP2": rate(r["dep"][:, 1]), "channel": rate(r["out_edge"])}


def suffix(case):
    """ケース名の雨と感度の部分(流れが同じ標識の計算を引く。洗い出しの係数だけを変えた感度の流れは基準と同じ)"""
    return case.split("_", 1)[1].split("_k")[0]


def series(parts):
    """計算の重ね合わせ parts = [(割合, ケース), ...] の、t・桝の濃度 (mg/L。2 列)・桝へ入った積算 (g。2 列)・残留量 (g)"""
    tr = run("tr_" + suffix(parts[0][1]))
    n = min([len(tr["t"])] + [len(run(c)["t"]) for _, c in parts])
    load = sum(w * run(c)["pot"][:n] for w, c in parts)
    q = tr["pot"][:n] / (mi.TRACER / 1000.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        conc = np.where(q > Q_MIN, load / q * 1000.0, np.nan)
    return {"t": tr["t"][:n], "c": conc, "dep": sum(w * run(c)["dep"][:n] for w, c in parts),
            "left": sum(w * run(c)["mass_pool"][-1] for w, c in parts)}


def have(parts):
    return all(finished(c) for _, c in parts) and finished("tr_" + suffix(parts[0][1]))


def one(cls, rain, sens=""):
    """係数 1 つの雨滴型"""
    return [(1.0, f"{cls.lower()}_{rain}{sens}")]


def fast_fraction(cls, fast="fast_50"):
    """2 成分の速い成分の割合 a: 50 mm/h の残留量(試験の平均)に合わせる"""
    slow, quick = (run(k)["mass_pool"][-1] for k in ("d4_50", fast))
    return float(np.clip((slow - measured_left(cls, 50).mean()) / (slow - quick), 0.0, 1.0))


def two(cls, rain, sens=""):
    """2 成分。sens = 感度の部分(速い成分の係数を変えた _k250・_k1000 は、割合も合わせ直す)"""
    if sens.startswith("_k"):
        a = fast_fraction(cls, f"fast_50{sens}")
        return [(a, f"fast_{rain}{sens}"), (1.0 - a, f"d4_{rain}")]
    a = fast_fraction(cls)
    return [(a, f"fast_{rain}{sens}"), (1.0 - a, f"d4_{rain}{sens}")]


def mix(rain):
    w, _ = mixture()
    return [(v / 100.0, f"{c.lower()}_{rain}") for v, c in zip(w, CLASSES)]


def areas(parts):
    """7 区画に残った土砂 (g)。プールの分布 B(kg/ha)から"""
    dx = mi.parse_case(parts[0][1])[2]["dx"]
    nx, ny, xc, yc = mi.geometry(dx)
    b = sum(w * read_map(c, "B", None) for w, c in parts) / 10.0
    return np.array([float((b * mi.overlap(xc, yc, dx, a)).sum() * dx * dx) for a in mi.AREAS])


def combined(rain, alpha=0.5):
    """D1 の残留の分布 (g/m2): 雨滴型の係数を alpha 倍、せん断型の係数を beta 倍にして同時に使ったとき。流れは洗い出しに
    よらず、プールは指数で減るので、2 つの計算の残留の割合のべきの積になる。beta は 50 mm/h の残留量に合わせる"""
    b0, _ = mi.sediment(mi.DX_BASE)
    s = b0 > 0

    def left(r, beta):
        f = np.zeros_like(b0)
        kr, kf = (np.maximum(read_map(f"{k}_{r}", "B", None)[s] / 10.0 / b0[s], 1e-12) for k in ("d1", "shear"))
        f[s] = b0[s] * kr ** alpha * kf ** beta
        return f

    lo, hi, goal = 0.0, 5.0, measured_left("D1", 50).mean()
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if left(50, mid).sum() * mi.DX_BASE ** 2 > goal else (lo, mid)
    return left(rain, mid), mid


def read_map(case, var, k):
    """分布(行 0 が南)。k = None なら終わりの分布"""
    dx = mi.parse_case(case)[2]["dx"]
    nx, ny, _, _ = mi.geometry(dx)
    name = os.path.join(rdir(case), f"{var}{9999 if k is None else k:04d}.bil")
    if k is None and not os.path.isfile(name):                         # 終わりの分布は番号の付いた最後の出力
        name = sorted(f for f in os.listdir(rdir(case)) if f.startswith(var) and f.endswith(".bil")
                      and f[1:5].isdigit() and int(f[1:5]) < 9000)[-1]
        name = os.path.join(rdir(case), name)
    return np.fromfile(name, dtype=np.float32).reshape(ny, nx)[::-1].astype(float)


def coef_table(rain):
    """雨滴型の計算の (係数 1/m, −ln(残留の割合)) の並び"""
    ks = sorted((k, f"{c}_{rain}") for c, k in list(mi.KR.items()) + [("fast", mi.KR_FAST)])
    ks = [(k, c) for k, c in ks if finished(c)]
    return (np.array([0.0] + [float(k) for k, _ in ks]),
            np.array([0.0] + [-np.log(run(c)["mass_pool"][-1] / mi.MASS0) for _, c in ks]))


def coefficient(rain, left):
    """残留量 (g) から、雨滴型の係数 (1/m) を逆算する"""
    x, y = coef_table(rain)
    return float(np.interp(-np.log(left / mi.MASS0), y, x))


def washed_with(rain, k):
    """雨滴型の係数 k (1/m) の計算で洗い出される土砂 (g)"""
    x, y = coef_table(rain)
    return mi.MASS0 * (1.0 - float(np.exp(-np.interp(k, x, y))))


# ---------------------------------------------------------------- 指標
def steady(t, x):
    return float(np.nanmean(x[(t >= STEADY[0]) & (t <= STEADY[1])]))


def half_time(t, x):
    """定常の半分を初めて超える時刻(出力の間は直線で内挿する)"""
    h = 0.5 * steady(t, x)
    k = int(np.nonzero((t > 10.0) & (x > h))[0][0])
    return float(np.interp(h, x[k - 1:k + 1], t[k - 1:k + 1]))


def conc_stats(parts, cls, rain):
    """試料の時刻の濃度の比べ: 桝ごとの (初めの平均の比, 後半の平均の比, 対数の誤差の二乗平均平方根)"""
    r = series(parts)
    out = []
    for k, p in enumerate(("GP1", "GP2")):
        ts, c = samples(cls, rain, p)
        s = ts <= T_LAST
        ts, c = ts[s], c[s]
        m = np.interp(ts, r["t"], r["c"][:, k])
        e, z = ts <= T_EARLY, ts >= T_LATE
        ok = ~np.isnan(m)
        err = np.sqrt(np.mean(np.log(np.maximum(m[ok], 1.0) / np.maximum(c[ok], 1.0)) ** 2))
        out.append(tuple(float(m[u].mean() / c[u].mean()) if ok[u].all() else np.nan for u in (e, z)) + (float(err),))
    return out


def fmt_stats(stats):
    """conc_stats の表示(桝 1 | 桝 2)。試料の時刻に計算の流れがまだない所は - """
    return " | ".join(" ".join("-" if np.isnan(v) else f"{v:.2f}" for v in s) for s in stats)


def flush(t, load, depth, total=None):
    """流出の高さ FLUSH_MM までに運ばれた割合 (%)"""
    return [100.0 * float(np.interp(h, depth, load)) / (load[-1] if total is None else total) for h in FLUSH_MM]


def drained():
    """雨の当たる面積 (m2。流出の高さの分母)"""
    return float((mi.rainfall(mi.DX_BASE, 50) > 0).sum() * mi.DX_BASE ** 2)


def computed_curve(parts):
    """計算の (流出の高さ mm, 桝へ入った土砂の積算 g)。雨の終わりまで"""
    r, tr = series(parts), run("tr_" + suffix(parts[0][1]))
    s = r["t"] <= mi.T_RAIN + 0.1
    return tr["dep"][:len(r["t"])][s].sum(axis=1) / (mi.TRACER / 1000.0) / drained(), r["dep"][s].sum(axis=1)


# ---------------------------------------------------------------- 数表
def tables():
    print(f"== Sediments: grain size (micrometres) and coefficients (1/m). SWMM customary value {K_SWMM:g} 1/m")
    w, err = mixture()
    for c in CLASSES:
        d = [percentile(c, p) for p in (16, 50, 84)]
        back = {r: [coefficient(r, m) for m in measured_left(c, r)] for r in RAINS if finished(f"d1_{r}")}
        print(f"  {c}: D16 {d[0]:.0f}, D50 {d[1]:.0f}, D84 {d[2]:.0f} | kr {mi.KR[c.lower()]} | from each test "
              + "; ".join(f"{r} mm/h " + " ".join(f"{v:.0f}" for v in q) for r, q in back.items()) + f" | fast fraction "
              + (f"{fast_fraction(c):.2f}" if finished("d4_50") and finished("fast_50") else "-"))
    if all(finished(f"d1_{r}") for r in RAINS):
        print(f"  washed (g) with {K_SWMM:g} 1/m: " + ", ".join(f"{r} mm/h {washed_with(r, K_SWMM):.1f}" for r in RAINS)
              + " | measured D1: " + ", ".join(f"{mi.MASS0 - measured_left('D1', r).mean():.1f}" for r in RAINS)
              + " | measured D5: " + ", ".join(f"{mi.MASS0 - measured_left('D5', r).mean():.1f}" for r in RAINS))
    print("  D5 as a mixture of D1-D4 (%): " + " ".join(f"{v}" for v in w) + f" (rms of the cumulative curve {err:.2f} %)")

    print("== Runoff: steady discharge (L/s), time to half of it (s), volume until 420 s (L); measured -> computed")
    for case in [f"tr_{r}" for r in RAINS] + [c for c in mi.SENS if c.startswith("tr_")]:
        if not finished(case):
            continue
        rain = int(suffix(case).split("_")[0])
        tm, qm = measured_flow(rain)
        t, q = flow(case)
        s = tm <= t[-1]
        txt = []
        for k in ("GP1", "GP2", "channel"):
            rise = "" if k == "channel" else f"{half_time(tm, qm[k]):.0f} -> {half_time(t, q[k]):.0f} s, "
            txt.append(f"{k} {steady(tm, qm[k]):.3f} -> {steady(t, q[k]):.3f}, {rise}"
                       f"{np.trapezoid(np.nan_to_num(qm[k][s]), tm[s]):.1f} -> {np.trapezoid(q[k], t):.1f} L")
        r = run(case)
        total = r["in_rain"][-1] - r["out_stage"][-1] - r["out_edge"][-1] - r["mass_surface"][-1]
        print(f"  {case}: " + " | ".join(txt) + f" | water balance residual {total / r['in_rain'][-1] * 100:.3f} %")
    print("== Depth of the surface runoff (mm, steady); measured / computed")
    for rain in RAINS:
        if not finished(f"tr_{rain}"):
            continue
        s = DEPTH["rain_mmh"] == rain
        m = [steady(DEPTH["t_s"][s], DEPTH[f"{k}_mm"][s]) for k in mi.SENSORS]
        c = []
        for n in range(1, len(mi.SENSORS) + 1):
            a = np.loadtxt(os.path.join(rdir(f"tr_{rain}"), "probes", f"probe{n:04d}.csv"), comments="#", delimiter=",")
            c.append(1000.0 * steady(a[:, 1] * 60.0, a[:, probe_col(f"tr_{rain}")]))
        print(f"  {rain} mm/h: " + ", ".join(f"{k} {x:.1f}/{y:.1f}" for k, x, y in zip(mi.SENSORS, m, c)))
    velocity_table()

    print("== Sediment left on the street (g of 99.44): measured (each test) | one coefficient | two components | others")
    for c in CLASSES:
        for rain in RAINS:
            txt = " ".join(f"{v:.1f}" for v in measured_left(c, rain)) + " |"
            opts = [("one", one(c, rain)), ("two", two(c, rain) if finished("fast_50") and finished("d4_50") else [])]
            opts += [("shear", [(1.0, f"shear_{rain}")])] if c == "D1" else [("mix", mix(rain))] if c == "D5" else []
            txt += " |".join(f" {k} {series(p)['left']:.1f}" for k, p in opts if p and have(p))
            print(f"  {c} {rain} mm/h: " + txt)
    print("== Sediment left in the 7 areas (% of the initial mass of each area), D1")
    ini = initial_areas()
    print("  initial (g): " + " ".join(f"{v:.1f}" for v in ini))
    for rain in RAINS:
        m = measured_areas("D1", rain)
        print(f"  {rain} mm/h measured: " + " / ".join(" ".join(f"{100 * v:.0f}" for v in q / ini) for q in m))
        for k, p in (("one", one("D1", rain)), ("shear", [(1.0, f"shear_{rain}")])):
            if have(p):
                print(f"           {k}: " + " ".join(f"{100 * v:.0f}" for v in areas(p) / ini))
        if finished(f"shear_{rain}"):
            f, beta = combined(rain)
            _, _, xc, yc = mi.geometry(mi.DX_BASE)
            a = [(f * mi.overlap(xc, yc, mi.DX_BASE, q)).sum() * mi.DX_BASE ** 2 for q in mi.AREAS]
            print(f"           raindrop x 0.5 + shear x {beta:.2f}: " + " ".join(f"{100 * v:.0f}" for v in np.array(a) / ini)
                  + f" (total {f.sum() * mi.DX_BASE ** 2:.1f} g)")
    print(f"== Bed shear stress at 240 s: share of the placed sediment lying where it exceeds {mi.TAUC:g} N/m2 (%)")
    b0, _ = mi.sediment(mi.DX_BASE)
    for rain in RAINS:
        if finished(f"shear_{rain}"):
            h, v = (read_map(f"shear_{rain}", k, MAP_FILE) for k in ("H", "V"))
            tau = 1000.0 * 9.81 * mi.RN ** 2 * v ** 2 / np.maximum(h, 1e-4) ** (1.0 / 3.0)
            print(f"  {rain} mm/h: {100.0 * b0[tau > mi.TAUC].sum() / b0.sum():.0f}")
    print("== Load into the gully pots until the end of the rain (g): GP1, GP2; washed = 99.44 g - the mean measured left")
    for c in CLASSES:
        for rain in RAINS:
            _, m, _ = measured_load(c, rain)
            w = mi.MASS0 - measured_left(c, rain).mean()
            txt = (f"washed {w:.1f}, measured by samples {m[0][-1]:.1f} {m[1][-1]:.1f} (sum/washed "
                   f"{(m[0][-1] + m[1][-1]) / w:.2f})")
            for k, p in (("one", one(c, rain)), ("two", two(c, rain) if finished("fast_50") else [])):
                if p and have(p):
                    r = series(p)
                    s = r["t"] <= mi.T_RAIN + 0.1
                    d = r["dep"][s][-1]
                    txt += f" | {k} {d[0]:.1f} {d[1]:.1f} ({d.sum() / (mi.MASS0 - r['left']):.2f})"
            print(f"  {c} {rain} mm/h: " + txt)
    print(f"== Concentration at the samples: computed/measured of the mean until {T_EARLY:g} s and from {T_LATE:g} s, and rms of "
          "the log error; GP1 | GP2")
    for c in CLASSES:
        for rain in RAINS:
            opts = [("one", one(c, rain)), ("two", two(c, rain) if finished("fast_50") else [])]
            opts += [("shear", [(1.0, f"shear_{rain}")])] if c == "D1" else [("mix", mix(rain))] if c == "D5" else []
            for k, p in opts:
                if p and have(p):
                    print(f"  {c} {rain} mm/h {k:5s}: " + fmt_stats(conc_stats(p, c, rain)))
    print("== Drop after the end of the rain: first sample after it / last sample before it; measured, one, two, shear (D1)")
    for c in ("D1", "D5"):
        for rain in RAINS:
            txt = []
            for k, pt in enumerate(("GP1", "GP2")):
                ts, x = samples(c, rain, pt)
                a = ts > mi.T_RAIN
                if not a.any():
                    continue
                t2 = (ts[~a][-1], ts[a][0])
                sets = [one(c, rain), two(c, rain)] + ([[(1.0, f"shear_{rain}")]] if c == "D1" else [])
                calc = [np.interp(t2, series(p)["t"], series(p)["c"][:, k]) for p in sets if finished("fast_50") and have(p)]
                txt.append(f"{pt} {t2[0]:.0f}-{t2[1]:.0f} s: {x[a][0] / x[~a][-1]:.2f} "
                           + " ".join(f"{y[1] / y[0]:.2f}" for y in calc))
            if txt:
                print(f"  {c} {rain} mm/h: " + " | ".join(txt))
    print("== Share of the load of the event carried by the first " + " and ".join(f"{h:g}" for h in FLUSH_MM)
          + f" mm of runoff (%; runoff depth on {drained():.1f} m2)")
    for c in ("D1", "D5"):
        for rain in RAINS:
            t, m, v = measured_load(c, rain)
            h, tot = v / drained(), m[0] + m[1]
            txt = f"runoff {h[-1]:.2f} mm, measured " + " ".join(f"{x:.0f}" for x in flush(t, tot, h))
            for k, p in (("one", one(c, rain)), ("two", two(c, rain) if finished("fast_50") else [])):
                if p and have(p):
                    hh, g = computed_curve(p)
                    txt += f" | {k} (runoff {hh[-1]:.2f} mm) " + " ".join(f"{x:.0f}" for x in flush(None, g, hh))
            print(f"  {c} {rain} mm/h: " + txt)
    one_run_table()
    sens_table()


def one_run_table():
    """D5 の 2 成分を 1 回で計算した結果(d5two)と、同じ割合で 2 回の計算(fast・d4)を足した値の比べ"""
    a1, a2 = mi.FRAC_D5
    print(f"== D5 with two components in one run (wq_pool_frac = {a1:g}, {a2:g}) / sum of the runs fast and d4 with the same "
          "fractions")
    for rain in RAINS:
        p, q = [(1.0, f"d5two_{rain}")], [(a1, f"fast_{rain}"), (a2, f"d4_{rain}")]
        if not (have(p) and have(q)):
            continue
        x, y = series(p), series(q)
        s = x["t"] <= mi.T_RAIN + 0.1
        b = read_map(p[0][1], "B", None)
        db = np.abs(b - sum(w * read_map(c, "B", None) for w, c in q)).max() / b.max()
        early = x["t"] < T_EARLY
        dc = [100 * np.nanmax(np.abs(x["c"] - y["c"])[w]) / np.nanmax(y["c"][s]) for w in (early, s & ~early, ~s)]
        d = [r["dep"][s][-1] for r in (x, y)]
        print(f"  {rain} mm/h: left {x['left']:.2f} / {y['left']:.2f} g (components in the one run: "
              + " ".join(f"{v[-1]:.2f}" for v in run(p[0][1])["parts"]) + f" g), load into GP1 {d[0][0]:.2f} / {d[1][0]:.2f} and "
              f"GP2 {d[0][1]:.2f} / {d[1][1]:.2f} g | largest difference: field of the sediment left {db:.0e}, concentration at "
              f"the pots {dc[0]:.1f} / {dc[1]:.1f} / {dc[2]:.1f} % of the maximum (before {T_EARLY:g} s / until the rain "
              "stops / after it)")


def probe_col(case):
    """プローブの CSV の水深の列"""
    with open(os.path.join(rdir(case), "probes", "probe0001.csv"), encoding="utf-8") as f:
        head = [ln for ln in f if ln.startswith("#")][-1].strip("# \n").split(",")
    return [k for k, c in enumerate(head) if c.strip().startswith("h(")][0]


def initial_areas():
    b, _ = mi.sediment(mi.DX_BASE)
    _, _, xc, yc = mi.geometry(mi.DX_BASE)
    return np.array([float((b * mi.overlap(xc, yc, mi.DX_BASE, a)).sum() * mi.DX_BASE ** 2) for a in mi.AREAS])


VEL_BANDS = ((0.0, 0.1), (0.1, 0.3), (0.3, 1.0), (1.0, 2.0))
VEL_Y = (2.0, 4.5)                          # 桝の間(流速の帯の中央値をとる y の範囲)


def velocity_map(rain, tag):
    """LSPIV の流速の大きさ(10 cm の格子。行 0 が南。水深平均に直した m/s)"""
    s = VEL["rain_mmh"] == rain
    out = np.full((58, 20), np.nan)
    j, i = np.round(VEL["y_m"][s] / 0.1 - 0.5).astype(int), np.round(VEL["x_m"][s] / 0.1 - 0.5).astype(int)
    out[j, i] = K_SURF * np.hypot(VEL[f"u{tag}_ms"][s], VEL[f"v{tag}_ms"][s])
    return out


def velocity_table():
    print(f"== Depth-averaged velocity (cm/s, median for y = {VEL_Y[0]:g}-{VEL_Y[1]:g} m) by the distance from the curb: "
          "LSPIV particles / LSPIV bubbles / computed")
    y = (np.arange(58) + 0.5) * 0.1
    x = (np.arange(20) + 0.5) * 0.1
    sy = (y > VEL_Y[0]) & (y < VEL_Y[1])
    for rain in RAINS:
        if not finished(f"tr_{rain}"):
            continue
        nx, ny, xc, yc = mi.geometry(mi.DX_BASE)
        v = read_map(f"tr_{rain}", "V", MAP_FILE)
        txt = []
        for a, b in VEL_BANDS:
            m = [np.nanmedian(velocity_map(rain, t)[sy][:, (x > a) & (x < b)]) for t in ("p", "b")]
            c = np.median(v[(yc > VEL_Y[0]) & (yc < VEL_Y[1])][:, (xc > a) & (xc < b)])
            txt.append(f"{a:g}-{b:g} m: " + " / ".join(f"{100 * k:.1f}" for k in m + [c]))
        print(f"  {rain} mm/h: " + ", ".join(txt))


def sens_table():
    cases = [c for c in mi.SENS if finished(c)]
    if not cases:
        return
    print("== Sensitivity (50 mm/h, D1): left on the street (g), load into GP1 and GP2 (g), concentration ratios")
    done = []
    for name in ["d1_50", "two_50"] + cases:
        kind, tag = name.split("_")[0], "_" + name.split("_", 2)[2] if name.count("_") > 1 else ""
        if kind == "two" or (kind == "fast" and tag):
            p = two("D1", 50, tag)
        elif kind in ("d1", "settle"):
            p = [(1.0, name)]
        else:
            continue
        if not have(p) or (kind, tag) in done:
            continue
        done.append((kind, tag))
        report(("two" if len(p) > 1 else kind) + tag + (f" (a {p[0][0]:.2f})" if len(p) > 1 else ""), p)
        if kind == "settle":                               # 洗い流せる割合を残留量に合わせる
            f = (mi.MASS0 - measured_left("D1", 50).mean()) / (mi.MASS0 - series(p)["left"])
            report(f"settle x {f:.2f}", [(f, name)])


def report(label, p):
    r = series(p)
    s = r["t"] <= mi.T_RAIN + 0.1
    left = r["left"] + (1.0 - sum(w for w, _ in p)) * mi.MASS0
    t315 = int(np.argmin(np.abs(r["t"] - 315.0)))
    print(f"  {label:18s}: left {left:.1f}, load {r['dep'][s][-1, 0]:.1f} {r['dep'][s][-1, 1]:.1f}, ratios "
          + fmt_stats(conc_stats(p, "D1", 50)) + f", at 315 s {r['c'][t315, 0]:.0f} {r['c'][t315, 1]:.0f} mg/L")


# ---------------------------------------------------------------- 図
def grid(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def draw_street(ax, names=True):
    """縁石・桝・排水溝の線"""
    ax.plot([0, 0], [0, mi.Y_NORTH], color="#4d4d4d", lw=1.4)
    for k, (x0, x1, y0, y1) in enumerate(mi.POTS, 1):
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#4d4d4d", ec="white", lw=0.8, zorder=5))
        if names:
            ax.annotate(L(f"桝 {k}", f"pot {k}"), (x0, (y0 + y1) / 2), xytext=(-5, 0), textcoords="offset points",
                        ha="right", va="center", fontsize=8, zorder=7)
    ax.set_aspect("equal")
    ax.set_xlim(mi.X_WEST, mi.X_EAST)
    ax.set_ylim(mi.Y_SOUTH, mi.Y_NORTH)
    ax.set_xlabel(L("縁石からの距離 x (m)", "distance from the curb x (m)"))


def fig_setup():
    fig, axs = plt.subplots(1, 3, figsize=(11.6, 4.5), constrained_layout=True, sharey=True)
    nx, ny, xc, yc = mi.geometry(0.05)
    z = np.loadtxt(os.path.join(mi.DATA, "elevation_dx5.csv"), delimiter=",", comments="#")[::-1]
    z0 = z[:, xc > 0].min()
    ax = axs[0]
    im = ax.pcolormesh(xc, yc, (z - z0) * 100, cmap=BROWNS, shading="nearest", vmin=0, vmax=18, rasterized=True)
    road = np.where(xc[None, :] > 0.03, (z - z0) * 100, np.nan)
    cs = ax.contour(xc, yc, road, levels=np.arange(1, 12), colors="#4d4d4d", linewidths=0.6)
    ax.clabel(cs, levels=np.arange(2, 12, 2), fontsize=6.5, fmt="%d")
    fig.colorbar(im, ax=ax, shrink=0.8, label=L("最も低い所からの高さ (cm)", "height above the lowest point (cm)"))
    for k, a in enumerate(mi.AREAS, 1):
        ax.add_patch(Rectangle((a[0], a[2]), a[1] - a[0], a[3] - a[2], fc="none", ec=C_ONE, lw=1.0, zorder=4))
        ax.text(-0.22 if k <= 5 else 1.7, (a[2] + a[3]) / 2, str(k), color=C_MEAS, fontsize=8, ha="center",
                va="center", zorder=6, bbox=dict(boxstyle="circle,pad=0.12", fc="white", ec=C_ONE, lw=0.7))
    p = np.array(list(mi.SENSORS.values()))
    ax.plot(p[:, 0], p[:, 1], ls="none", marker="^", ms=6, mfc=C_TWO, mec="white", mew=0.8, zorder=6)
    draw_street(ax)
    ax.set_ylabel(L("上流の端からの距離 y (m)", "distance from the upstream edge y (m)"))
    ax.set_title(L("標高、残った土砂を集めた 7 区画、水深の計測点(▲)", "elevation, the 7 areas of the remaining\n"
                   "sediment, depth sensors (triangles)"), fontsize=8.5)
    ax.text(-0.65, 0.08, L("歩道", "sidewalk"), ha="center", fontsize=8)
    ax.text(3.2, 0.08, L("車道", "roadway"), ha="center", fontsize=8)
    ax = axs[1]
    q = mi.rainfall(0.05, 50)
    im = ax.pcolormesh(xc, yc, np.where(q > 0, q, np.nan), cmap=BLUES, shading="nearest", vmin=0, vmax=80, rasterized=True)
    fig.colorbar(im, ax=ax, shrink=0.8, label=L("雨の強さ (mm/h)", "rain intensity (mm/h)"))
    r = mi.read_table("rain.csv")
    ax.plot(r["x_m"], r["y_m"], ls="none", marker=".", ms=3, color="#4d4d4d")
    draw_street(ax, names=False)
    ax.set_title(L("公称 50 mm/h の雨の実測の分布(点は雨量計)", "measured rain of the nominal 50 mm/h\n(dots: gauges)"),
                 fontsize=8.5)
    ax = axs[2]
    b, _ = mi.sediment(0.05)
    im = ax.pcolormesh(xc, yc, np.where(b > 0, b, np.nan), cmap=OCHRES, shading="nearest", norm=LogNorm(0.5, 120),
                       rasterized=True)
    fig.colorbar(im, ax=ax, shrink=0.8, label=L("敷いた土砂 (g/m²)", "sediment placed (g/m²)"))
    draw_street(ax, names=False)
    ax.set_title(L("雨の前に敷いた土砂(合計 99.44 g)", "sediment placed before the rain\n(99.44 g in total)"), fontsize=8.5)
    savefig(fig, "setup.webp")


OUT_NAME = {"GP1": L("桝 1", "gully pot 1"), "GP2": L("桝 2", "gully pot 2"), "channel": L("排水溝", "outflow channel")}


def fig_discharge():
    fig, axs = plt.subplots(1, 3, figsize=(11.0, 3.6), sharex=True, sharey=True, constrained_layout=True)
    for ax, rain in zip(axs, RAINS):
        tm, qm = measured_flow(rain)
        t, q = flow(f"tr_{rain}")
        for k in ("GP1", "GP2", "channel"):
            ax.plot(t, q[k], color=C_OUT[k], lw=2)
            ax.plot(tm[::2], qm[k][::2], ls="none", marker="o", ms=3, mfc="white", mec=C_MEAS, mew=0.8)
            if k == "channel" and rain == 30:                         # 計測の点と重なるので、名前は隣の図で示す
                continue
            ax.annotate(OUT_NAME[k], (232, max(steady(t, q[k]), steady(tm, qm[k]))), xytext=(0, 6),
                        textcoords="offset points", ha="center", fontsize=8)
        ax.axvline(mi.T_RAIN, color=C_NOTE, lw=0.8)
        ax.text(mi.T_RAIN + 5, 0.405, L("雨の終わり", "rain stops"), fontsize=7.5, color=C_NOTE, va="top")
        ax.set_xlim(0, 420)
        ax.set_ylim(-0.01, 0.41)
        ax.set_title(L(f"雨 {rain} mm/h", f"rain {rain} mm/h"), fontsize=9)
        ax.set_xlabel(L("雨の始まりからの時刻 (s)", "time from the start of the rain (s)"))
        grid(ax)
    axs[0].set_ylabel(L("流量 (L/s)", "discharge (L/s)"))
    hs = [plt.Line2D([], [], color=C_NOTE, lw=2), plt.Line2D([], [], ls="none", marker="o", ms=4, mfc="white", mec=C_MEAS)]
    fig.legend(hs, [L("計算(色は出口)", "computed (color: outlet)"), L("計測", "measured")], loc="outside lower center",
               ncol=2, frameon=False)
    savefig(fig, "discharge.svg")


def fig_velocity():
    fig, axs = plt.subplots(1, 3, figsize=(8.6, 5.6), sharey=True, constrained_layout=True)
    x, y = (np.arange(20) + 0.5) * 0.1, (np.arange(58) + 0.5) * 0.1
    nx, ny, xc, yc = mi.geometry(mi.DX_BASE)
    v = read_map("tr_50", "V", MAP_FILE)
    fields = [(x, y, velocity_map(50, "p"), L("計測(LSPIV、粒子)", "measured (LSPIV, particles)")),
              (x, y, velocity_map(50, "b"), L("計測(LSPIV、気泡)", "measured (LSPIV, bubbles)")),
              (xc, yc, v, L("計算", "computed"))]
    for ax, (a, b, f, name) in zip(axs, fields):
        im = ax.pcolormesh(a, b, 100 * f, cmap=BLUES, vmin=0, vmax=18, shading="nearest", rasterized=True)
        draw_street(ax, names=False)
        ax.set_xlim(-0.05, 2.0)
        ax.set_facecolor("#f0f0f0")
        ax.set_title(name, fontsize=9)
    axs[0].set_ylabel(L("上流の端からの距離 y (m)", "distance from the upstream edge y (m)"))
    fig.colorbar(im, ax=axs, shrink=0.6, extend="max", label=L("水深平均の流速 (cm/s)", "depth-averaged velocity (cm/s)"))
    savefig(fig, "velocity.webp")


def fig_residual():
    fig = plt.figure(figsize=(11.0, 6.4), constrained_layout=True)
    gs = fig.add_gridspec(2, 3)
    ax = fig.add_subplot(gs[0, :])
    for i, c in enumerate(CLASSES):
        for k, rain in enumerate(RAINS):
            x0 = i + (k - 1) * 0.26
            m = measured_left(c, rain)
            ax.plot(np.full(len(m), x0), m, ls="none", marker="o", ms=6, mfc="white", mec=C_MEAS, mew=1.1, zorder=5)
            for d, p, col, mk in ((-0.055, one(c, rain), C_ONE, "D"), (0.055, two(c, rain), C_TWO, "s")):
                if have(p):
                    fit = rain == 50
                    ax.plot([x0 + d], [series(p)["left"]], ls="none", marker=mk, ms=6, mfc="white" if fit else col,
                            mec=col, mew=1.4, zorder=4)
            ax.text(x0, 3, f"{rain}", ha="center", fontsize=7.5, color=C_NOTE)
    ax.axhline(mi.MASS0, color=C_NOTE, lw=1.0, ls=(0, (6, 4)))
    ax.text(4.55, mi.MASS0 - 1.5, L("敷いた量 99.44 g", "placed 99.44 g"), ha="right", va="top", fontsize=8, color=C_NOTE)
    ax.set_xticks(range(5), [f"{c}\n" + L("(中央粒径 ", "(median ") + f"{percentile(c, 50):.0f} µm)" for c in CLASSES])
    ax.set_xlim(-0.5, 4.6)
    ax.set_ylim(0, 105)
    ax.set_ylabel(L("雨の後に路面に残った土砂 (g)", "sediment left on the street (g)"))
    ax.set_title(L("土砂 5 種の残留量(下の数字は雨の強さ mm/h)", "sediment left, five sediments (numbers at the bottom: "
                   "rain in mm/h)"), fontsize=9)
    grid(ax)
    hs = [plt.Line2D([], [], ls="none", marker="o", ms=6, mfc="white", mec=C_MEAS, mew=1.1),
          plt.Line2D([], [], ls="none", marker="D", ms=6, color=C_ONE), plt.Line2D([], [], ls="none", marker="s", ms=6, color=C_TWO),
          plt.Line2D([], [], ls="none", marker="D", ms=6, mfc="white", mec=C_ONE, mew=1.4)]
    ax.legend(hs, [L("計測(試験ごと)", "measured (each test)"), L("係数 1 つ", "one coefficient"),
                   L("2 成分", "two components"), L("白抜き: 係数・割合を決めた 50 mm/h", "open: 50 mm/h, used to set the values")],
              ncol=4, loc="lower left", bbox_to_anchor=(0.0, 0.06), facecolor="white", edgecolor="none", framealpha=1.0,
              fontsize=8)
    ini = initial_areas()
    first = None
    for k, rain in enumerate(RAINS):
        ax = fig.add_subplot(gs[1, k], sharey=first)
        first = first or ax
        m = measured_areas("D1", rain) / ini * 100
        for q in m:
            ax.plot(np.arange(1, 8), q, ls="none", marker="o", ms=6, mfc="white", mec=C_MEAS, mew=1.1, zorder=5)
        for p, col, mk, d in ((one("D1", rain), C_ONE, "D", -0.12), ([(1.0, f"shear_{rain}")], C_SHEAR, "v", 0.12)):
            if have(p):
                ax.plot(np.arange(1, 8) + d, areas(p) / ini * 100, ls="none", marker=mk, ms=6, color=col, zorder=4)
        ax.axvline(5.5, color=C_NOTE, lw=0.8)
        ax.set_title(L(f"D1、雨 {rain} mm/h", f"D1, rain {rain} mm/h"), fontsize=9)
        ax.set_xticks(range(1, 8))
        ax.set_ylim(0, 205)
        ax.set_xlabel(L("区画(1〜5 縁石沿い、6・7 その外側)", "area (1-5 along the curb, 6-7 outside)"))
        if k == 0:
            ax.set_ylabel(L("初めの量に対する残留の割合 (%)", "sediment left (% of the initial)"))
            hs = [plt.Line2D([], [], ls="none", marker="o", ms=6, mfc="white", mec=C_MEAS, mew=1.1),
                  plt.Line2D([], [], ls="none", marker="D", ms=6, color=C_ONE),
                  plt.Line2D([], [], ls="none", marker="v", ms=6, color=C_SHEAR)]
            ax.legend(hs, [L("計測", "measured"), L("雨滴型(係数 1 つ)", "raindrop (one coefficient)"),
                           L("せん断型", "shear")], loc="upper left", frameon=False, fontsize=8)
        else:
            plt.setp(ax.get_yticklabels(), visible=False)
        grid(ax)
    savefig(fig, "residual.svg")


def fig_coefficient():
    fig, ax = plt.subplots(figsize=(7.2, 4.0), constrained_layout=True)
    ax.axhline(K_SWMM, color=C_NOTE, lw=1.5, ls=(0, (6, 4)))
    ax.text(390, K_SWMM + 5, L("SWMM の慣用値 181 /m(4.6 /in)", "customary SWMM value 181 /m (4.6 /in)"), ha="right", fontsize=8,
            color=C_NOTE)
    for c in CLASSES:
        d = percentile(c, 50)
        for k, rain in enumerate(RAINS):
            v = [coefficient(rain, m) for m in measured_left(c, rain)]
            ax.plot(np.full(len(v), d * 1.03 ** (k - 1)), v, ls="none", marker=M_RAIN[rain], ms=6.5, color=C_RAIN[rain],
                    mec="white", mew=0.8, zorder=4)
        ax.plot([d / 1.09, d * 1.09], [mi.KR[c.lower()]] * 2, color=C_TWO, lw=2.4, zorder=3)
        ax.annotate(c, (d * 1.10, mi.KR[c.lower()]), xytext=(4, 0), textcoords="offset points", va="center", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(22, 400)
    ax.set_xticks([30, 50, 100, 200, 300], ["30", "50", "100", "200", "300"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_ylim(0, 300)
    ax.set_xlabel(L("土砂の中央粒径 (µm)", "median grain size of the sediment (µm)"))
    ax.set_ylabel(L("雨滴型の洗い出し係数 (1/m)", "raindrop washoff coefficient (1/m)"))
    grid(ax)
    hs = [plt.Line2D([], [], ls="none", marker=M_RAIN[r], ms=6.5, color=C_RAIN[r]) for r in RAINS]
    hs.append(plt.Line2D([], [], color=C_TWO, lw=2.4))
    ax.legend(hs, [L(f"試験の残留量から({r} mm/h)", f"from the sediment left ({r} mm/h)") for r in RAINS]
              + [L("計算に使った値", "value used")], loc="lower left", frameon=False, fontsize=8)
    savefig(fig, "coefficient.svg")


def fig_tss(cls, name, opts):
    fig, axs = plt.subplots(2, 3, figsize=(11.0, 5.8), sharex=True, sharey=True, constrained_layout=True)
    for k, rain in enumerate(RAINS):
        for j, p in enumerate(("GP1", "GP2")):
            ax = axs[j, k]
            ts, c = samples(cls, rain, p)
            for make, col, ls, _ in opts:
                parts = make(rain)
                if have(parts):
                    r = series(parts)
                    ax.plot(r["t"], r["c"][:, j], color=col, lw=2, ls=ls)
            ax.plot(ts, c, ls="none", marker="o", ms=5, mfc="white", mec=C_MEAS, mew=1.1, zorder=5)
            ax.axvline(mi.T_RAIN, color=C_NOTE, lw=0.8)
            ax.set_yscale("log")
            ax.set_ylim(3, 20000)                                          # 雨の後の試料の最小(4.8 mg/L)まで入れる
            ax.set_xlim(30, 420)
            ax.set_yticks([10, 100, 1000, 10000], ["10", "100", "1,000", "10,000"])
            ax.set_title(L(f"雨 {rain} mm/h、桝 {j + 1}", f"rain {rain} mm/h, gully pot {j + 1}"), fontsize=9)
            grid(ax)
            if j == 1:
                ax.set_xlabel(L("雨の始まりからの時刻 (s)", "time from the start of the rain (s)"))
            if k == 0:
                ax.set_ylabel(L("浮遊物質濃度 (mg/L)", "suspended solids (mg/L)"))
    hs = [plt.Line2D([], [], ls="none", marker="o", ms=5, mfc="white", mec=C_MEAS, mew=1.1)]
    hs += [plt.Line2D([], [], color=col, lw=2, ls=ls) for _, col, ls, _ in opts]
    fig.legend(hs, [L("計測(桝の入口の試料)", "measured (samples at the pot entrance)")] + [n for _, _, _, n in opts],
               loc="outside lower center", ncol=len(hs), frameon=False)
    savefig(fig, name)


def fig_firstflush():
    fig, axs = plt.subplots(2, 3, figsize=(11.0, 5.8), sharey=True, constrained_layout=True)
    for j, cls in enumerate(("D1", "D5")):
        for k, rain in enumerate(RAINS):
            ax = axs[j, k]
            for p, col in ((one(cls, rain), C_ONE), (two(cls, rain), C_TWO)):
                if have(p):
                    h, g = computed_curve(p)
                    ax.plot(h, 100 * g / g[-1], color=col, lw=2)
            _, m, v = measured_load(cls, rain)
            tot = m[0] + m[1]
            h = v / drained()
            ax.plot(h, 100 * tot / tot[-1], color=C_MEAS, lw=1.6, ls=(0, (1, 1)))
            ax.plot([0, h[-1]], [0, 100], color=C_NOTE, lw=0.8)
            ax.set_xlim(0, None)
            ax.set_ylim(0, 102)
            ax.set_title(L(f"{cls}、雨 {rain} mm/h", f"{cls}, rain {rain} mm/h"), fontsize=9)
            grid(ax)
            if j == 1:
                ax.set_xlabel(L("流出の高さ (mm)", "runoff depth (mm)"))
            if k == 0:
                ax.set_ylabel(L("桝へ入った土砂の割合 (%)", "sediment into the pots (% of the event)"))
    hs = [plt.Line2D([], [], color=C_MEAS, lw=1.6, ls=(0, (1, 1))), plt.Line2D([], [], color=C_ONE, lw=2),
          plt.Line2D([], [], color=C_TWO, lw=2), plt.Line2D([], [], color=C_NOTE, lw=0.8)]
    fig.legend(hs, [L("計測", "measured"), L("係数 1 つ", "one coefficient"), L("2 成分", "two components"),
                    L("濃度が一定のとき", "constant concentration")], loc="outside lower center", ncol=4, frameon=False)
    savefig(fig, "firstflush.svg")


def main():
    if finished("d1_30") and finished("fast_80"):
        tables()
    fig_setup()
    if all(finished(c) for c in mi.CASES):
        fig_discharge()
        fig_velocity()
        fig_residual()
        fig_coefficient()
        one_l, two_l = L("係数 1 つ", "one coefficient"), L("2 成分", "two components")
        fig_tss("D1", "tss_d1.svg", [(lambda r: one("D1", r), C_ONE, "-", one_l), (lambda r: two("D1", r), C_TWO, "-", two_l),
                                     (lambda r: [(1.0, f"shear_{r}")], C_SHEAR, "-", L("せん断型", "shear"))])
        fig_tss("D5", "tss_d5.svg", [(lambda r: one("D5", r), C_ONE, "-", one_l), (lambda r: two("D5", r), C_TWO, "-", two_l),
                                     (mix, C_MIX, "-", L("D1〜D4 の重ね合わせ", "superposition of D1 to D4"))])
        fig_firstflush()


if __name__ == "__main__":
    main()
