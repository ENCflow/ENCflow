#!/usr/bin/env python3
"""embankment_flume: 計算と実験の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg     実験の水路と盛土の縦断、計算の格子、量の定義
  free.svg      自由越流の流量と、頂の水深(模型 A)
  submerged.svg 潜り越流の流量と、上流の水位の差(模型 A)
  models.svg    高さと粗さの違う盛土
  grid.svg      道路の幅を 18〜1 セルにした計算と、f_overfall = 1、仮想壁面
  slopes.svg    急斜面の重力の補正を変えた計算: 上流の水位(上流側の法面)と、下流側の法面の水深

量の定義(数表と README):
  h・t       上流・下流の水位(盛土の頂から測る)。上流は法尻の 0.53 m(1.75 ft)上流、下流は頂の 2.74 m(9 ft)下流で読む
  H          上流の全水頭 h + q²/(2g(P + h)²)。q = 幅あたりの流量、P = 盛土の高さ、g = 9.8 m/s2
  流量の比   q ÷ 限界流の流量 (2/3)^1.5 √g H^1.5。報告書の流量係数 C を 3.09 で割った値に当たる
  損失       潜り越流で失う水頭(上流と下流の全水頭の差)÷ 頂の速度水頭。頂の水深は、H から求めた常流の水深とする
計算の値は、終わりの 60 秒の平均。終わった計算の結果だけを扱う(result_<計算>/done がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def L(ja, en):
    return en if EN else ja


# ---------------------------------------------------------------- 定数
FT, G = mi.FT, 9.8                                        # g は計算本体と同じ (m/s2)
MM = 1000.0 * FT                                          # 1 ft (mm)
KC = (2.0 / 3.0) ** 1.5 * np.sqrt(G)                      # 限界流の流量の係数 (m^0.5/s)
LAST = 60.0                                               # 平均する終わりの時間 (s)
C_CALC, C_ALT, C_THIRD = "#257de0", "#f47230", "#00a47c"
C_MEAS, C_NOTE, C_GRID, C_EDGE, C_REF = "#191919", "#555555", "#dddddd", "#4d4d4d", "#8c8c8c"
C_WATER, C_GROUND = "#b6d5f8", "#c9c1b3"


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 流量の比と理論(長さは m、流量は m2/s)
def head(h, q, p):
    """上流の全水頭 H"""
    return h + q * q / (2.0 * G * (p + h) ** 2)


def ratio(h, q, p):
    """限界流に対する流量の比"""
    return q / (KC * head(h, q, p) ** 1.5)


def loss(h, t, q, p):
    """潜り越流の損失: 上流と下流の全水頭の差 ÷ 頂の速度水頭"""
    e = head(h, q, p)
    lo, hi = (q * q / G) ** (1.0 / 3.0), e
    for _ in range(50):                                   # 頂の水深 y + q²/(2g y²) = H の常流の解(二分法)
        y = 0.5 * (lo + hi)
        lo, hi = (lo, y) if y + q * q / (2.0 * G * y * y) > e else (y, hi)
    return (e - head(t, q, p)) / (q * q / (2.0 * G * y * y))


def theory(q, n, p):
    """1 次元の浅水方程式の理論の、上流の水位 h (m)。頂で限界流になり、そこから上流へ、マニングの摩擦の分だけ水頭が高くなる"""
    toe = (mi.L / 2 + (p / FT - mi.DP - mi.DS) / mi.SE) * FT
    x = np.linspace(0.0, toe + mi.X_UP * FT, 2001)
    z = np.array([mi.profile(v / FT, p / FT) * FT for v in x])
    yc = (q * q / G) ** (1.0 / 3.0)
    e, y = 1.5 * yc, yc * 1.0001
    for k in range(1, len(x)):
        e += n * n * q * q / y ** (10.0 / 3.0) * (x[k] - x[k - 1])
        lo, hi = yc, e - z[k]
        for _ in range(45):                               # 常流の水深(二分法)
            y = 0.5 * (lo + hi)
            lo, hi = (lo, y) if y + q * q / (2.0 * G * y * y) > e - z[k] else (y, hi)
    return y + z[-1]


def theory_down(q, n, p):
    """頂から下流側の法面を流れ下る定常流の理論: 頂からの距離 x と鉛直の水深 h (m)。頂で限界流になり、斜面に沿う流れの水頭
    z + d cosθ + V²/2g(d = 地盤に直角な水深、V = 斜面に沿う流速)が、マニングの摩擦の分だけ減る(Chow 1959)"""
    x = np.linspace(0.0, (mi.L / 2 + (p / FT - mi.DP - mi.DS) / mi.SE) * FT, 3001)
    z = np.array([mi.profile(v / FT, p / FT) * FT for v in x])
    yc = (q * q / G) ** (1.0 / 3.0)
    e, h = 1.5 * yc, [yc]
    for k in range(1, len(x)):
        dx = x[k] - x[k - 1]
        cs = dx / np.hypot(dx, z[k] - z[k - 1])
        e -= n * n * q * q / (h[-1] * cs) ** (10.0 / 3.0) * dx / cs
        lo, hi = 1e-4, yc
        for _ in range(45):                               # 射流の水深 d(二分法)
            d = 0.5 * (lo + hi)
            lo, hi = (d, hi) if d * cs + q * q / (2.0 * G * d * d) > e - z[k] else (lo, d)
        h.append(d / cs)
    return x, np.array(h)


def honma(s, cw=0.35):
    """本間の式の流量の比(s = t/H。水位を全水頭で読む)。2/3 を超えると潜りの式"""
    s = np.asarray(s, float)
    return np.where(s <= 2.0 / 3.0, cw, cw * 0.91 / 0.35 * s * np.sqrt(np.maximum(1.0 - s, 0.0))) * np.sqrt(2.0 * G) / KC


# ---------------------------------------------------------------- 計算の結果
def rows_of(path):
    with open(path) as f:
        return np.array([[float(v) for v in ln.split(",")] for ln in f if ln.strip()[:1] in tuple("0123456789-")])


class Lane:
    """水路 1 本(実験の 1 回)。長さは m。添字 m = 計測、c = 計算"""

    def __init__(self, c, lev):
        self.test, self.q, self.p = c, c.q * FT ** 2, c.p * FT
        self.hm, self.tm = c.h * FT, c.tail() * FT
        self.hc, self.swing = lev["up"][0], lev["up"][1]
        self.tc, self.y0 = lev["down"][0], lev["crown"][2]
        self.yc = (self.q ** 2 / G) ** (1.0 / 3.0)
        self.rm, self.sm = ratio(self.hm, self.q, self.p), self.tm / head(self.hm, self.q, self.p)
        self.rc, self.sc = ratio(self.hc, self.q, self.p), self.tc / head(self.hc, self.q, self.p)
        self.km, self.kc = (loss(h, t, self.q, self.p) if c.state == "S" else None for h, t in ((self.hm, self.tm), (self.hc, self.tc)))
        self.rs = None                                    # 計測と同じ t/H での、計算の流量の比(same_levels が入れる)
        self.y0m = CROWN.get((c.model, c.test)) if c.state == "F" else None     # 頂の水深の計測(自由越流)


def done(name):
    return os.path.isfile(os.path.join(HERE, "result_" + name, "done"))


def read_run(name):
    group, cs = PARTS[name]
    g, out, n = mi.Grid(mi.GROUPS[group][1]), [], 0
    for c in cs:
        lev = {}
        for where, x in mi.gauges(c).items():
            _, f = g.bracket(x)
            a, b = (rows_of(os.path.join(HERE, "result_" + name, "probes", f"probe{n + k:04d}.csv")) for k in (1, 2))
            n += 2
            s = a[:, 1] * 60.0 > mi.TT - LAST - 1e-6
            e = (a[s, 2] + a[s, 3]) * (1.0 - f) + (b[s, 2] + b[s, 3]) * f
            lev[where] = (e.mean(), np.ptp(e), (a[s, 3] * (1.0 - f) + b[s, 3] * f).mean())
        out.append(Lane(c, lev))
    return out


def same_levels(lanes):
    """同じ試験(同じ流量)の計算の間を t/H で内挿して、計測と同じ t/H での流量の比を求める"""
    for key in {(r.test.model, r.test.test) for r in lanes}:
        v = [r for r in lanes if (r.test.model, r.test.test) == key]
        x = sorted((r.sc, r.rc) for r in v)
        for r in v:
            r.rs = float(np.interp(r.sm, [a for a, _ in x], [b for _, b in x]))
    return lanes


PARTS = mi.parts()
CROWN = {(r["model"], int(r["test"])): float(r["y0_ft"]) * FT for r in mi.read_csv("crown.csv")}
_GROUP = {}


def group(name):
    """組の水路の並び。終わっていない計算があれば None"""
    if name not in _GROUP:
        runs = [k for k, (g, _) in PARTS.items() if g == name]
        _GROUP[name] = same_levels([r for k in runs for r in read_run(k)]) if all(done(k) for k in runs) else None
    return _GROUP[name]


def pick(lanes, state, kinds=None):
    return [r for r in lanes if r.test.state in state and (kinds is None or r.test.kind in kinds)]


def mean(f, lanes):
    return float(np.mean([f(r) for r in lanes]))


# ---------------------------------------------------------------- 数表(標準出力。英語)
H_BINS = ((0, 30), (30, 60), (60, 100), (100, 160), (160, 220))                      # 越流水深の範囲 (mm)
S_BINS = ((0.80, 0.91), (0.91, 0.93), (0.93, 0.95), (0.95, 0.97), (0.97, 0.98), (0.98, 1.00))   # t/H の範囲


def bins(lanes, edges, value):
    """範囲ごとの (下端, 上端, 水路の並び)。1 本もない範囲は除く"""
    out = [(a, b, [r for r in lanes if a <= value(r) < b]) for a, b in edges]
    return [v for v in out if v[2]]


def drop_at(lanes, k, calc):
    """流量の比が自由越流の k 倍に下がる t/H(潜り越流のある試験の平均)"""
    out = []
    for key in sorted({(r.test.model, r.test.test) for r in lanes if r.test.state == "S"}):
        v = [r for r in lanes if (r.test.model, r.test.test) == key]
        p = sorted((r.sc, r.rc) if calc else (r.sm, r.rm) for r in v)
        free = next(r.rc if calc else r.rm for r in v if r.test.state == "F")
        for (s0, r0), (s1, r1) in zip(p, p[1:]):
            if r0 >= k * free > r1:
                out.append(s0 + (r0 - k * free) / (r0 - r1) * (s1 - s0))
                break
    return np.array(out)


def drops(lanes):
    """上流と下流の水位の差 h − t の、計測の平均 (mm) と、計算 ÷ 計測(平均どうしの比)"""
    m, c = (np.mean([getattr(r, "h" + k) - getattr(r, "t" + k) for r in lanes]) for k in "mc")
    return 1000 * m, c / m


def table_checks():
    print("1. Steadiness: largest swing of the upstream level in the last 60 s (mm), largest difference of the tailwater from the measured one (mm)")
    for g in mi.GROUPS:
        v = group(g)
        if v:
            print(f"  {g:8s} {len(v):3d} lanes  swing {1000 * max(r.swing for r in v):5.2f}  tailwater {1000 * max(abs(r.tc - r.tm) for r in v if r.test.t is not None):5.2f}")


def table_free(name, kinds=None, edges=H_BINS):
    v = pick(group(name), "F", kinds)
    print(f"  {name} {'/'.join(kinds or ['A'])}: h (mm), n, discharge/critical: measured, 1-D theory, calculated; calculated/measured (range); "
          "upstream level, calculated - measured (mm; prototype cm); crown depth/critical depth: measured, calculated")
    for a, b, w in bins(v, edges, lambda r: r.hm * 1000):
        n = mi.RN[w[0].test.kind]
        c = [r.rc / r.rm for r in w]
        y = [r for r in w if r.y0m]
        print(f"    {a:3d}-{b:3d}  {len(w):2d}  {mean(lambda r: r.rm, w):.3f}  {mean(lambda r: ratio(theory(r.q, n, r.p), r.q, r.p), w):.3f}  {mean(lambda r: r.rc, w):.3f}  "
              f"{np.mean(c):.3f} ({min(c):.3f}-{max(c):.3f})  {1000 * mean(lambda r: r.hc - r.hm, w):+6.2f} ({100 * mi.SCALE * mean(lambda r: r.hc - r.hm, w):+5.1f})  "
              + (f"{mean(lambda r: r.y0m / r.yc, y):.3f}  {mean(lambda r: r.y0 / r.yc, y):.3f}  (n {len(y)})" if y else ""))


def table_sub(name, kinds=None, edges=S_BINS):
    v = pick(group(name), "S", kinds)
    print(f"  {name} {'/'.join(kinds or ['A'])}: t/H, n, discharge/critical: measured, calculated at the same t/H; calculated/measured; "
          "upstream level, calculated - measured (mm; % of h; prototype cm); drop h - t: measured (mm), calculated/measured; "
          "head loss/velocity head on the crown: measured, calculated")
    for a, b, w in bins(v, edges, lambda r: r.sm):
        d, e = drops(w)
        print(f"    {a:.2f}-{b:.2f}  {len(w):2d}  {mean(lambda r: r.rm, w):.3f}  {mean(lambda r: r.rs, w):.3f}  {mean(lambda r: r.rs / r.rm, w):.3f}  "
              f"{1000 * mean(lambda r: r.hc - r.hm, w):+6.2f} ({100 * mean(lambda r: r.hc / r.hm - 1, w):+5.1f} %; {100 * mi.SCALE * mean(lambda r: r.hc - r.hm, w):+5.1f})  {d:6.2f}  {e:.2f}  "
              f"{mean(lambda r: r.km, w):.2f}  {mean(lambda r: r.kc, w):.2f}")


def table_onset(name, kinds=None):
    v = pick(group(name), ("F", "IS", "S"), kinds)
    m, c = drop_at(v, 0.95, False), drop_at(v, 0.95, True)
    print(f"  {name} {'/'.join(kinds or ['A'])}: t/H where the discharge falls to 0.95 of the free flow (mean over the tests, range): "
          f"measured {m.mean():.3f} ({m.min():.3f}-{m.max():.3f}), calculated {c.mean():.3f} ({c.min():.3f}-{c.max():.3f})")


FREE3, SUB3 = ((0, 60), (60, 130), (130, 250)), ((0.70, 0.93), (0.93, 0.96), (0.96, 1.00))


def table_cases():
    print("\n5. Grids and settings, the same 45 tests of model A: discharge at the same levels, calculated/measured (number of tests)")
    print("  " + " " * 8 + "  free flow: " + "  ".join(f"h {a}-{b} mm" for a, b in FREE3) + "   submerged: " + "  ".join(f"t/H {a:.2f}-{b:.2f}" for a, b in SUB3)
          + "   upstream level, calculated - measured (mm, range): free, submerged   submerged: drop h - t, calculated/measured; head loss/velocity head on the crown")
    keys = {c.key for c in PARTS["g1"][1]}
    for g in ("fine", "base", "g3", "g3_ov", "g3_gc3", "g2", "g2_ov", "g2_gc3", "g1", "g1_ov", "g1_wall", "g1_wall385", "gc0", "gc3"):
        if group(g) is None:
            continue
        v = [r for r in group(g) if r.test.key in keys]
        f, s = pick(v, "F"), pick(v, "S")
        e = ["{:+.1f}..{:+.1f}".format(*(1000 * k(r.hc - r.hm for r in w) for k in (min, max))) for w in (f, s)]
        print(f"  {g:8s} " + "  ".join(f"{mean(lambda r: r.rc / r.rm, w):10.3f} ({len(w)})" for _, _, w in bins(f, FREE3, lambda r: r.hm * 1000)) + "      "
              + "  ".join(f"{mean(lambda r: r.rs / r.rm, w):8.3f} ({len(w):2d})" for _, _, w in bins(s, SUB3, lambda r: r.sm)) + f"   {e[0]:>14s} {e[1]:>14s}   {drops(s)[1]:.2f}  {mean(lambda r: r.kc, s):.2f}")


def table_loss():
    v = [r for g in ("base", "height", "rough") if group(g) for r in pick(group(g), "S")]
    print("\n7. Head loss of the submerged flow / velocity head on the crown, h - t of 3 mm or more: number, mean, standard deviation, measured (calculated)")
    for k in ("A", "B", "C", "D", "AA", "AC"):
        w = [r for r in v if r.test.kind == k and r.hm - r.tm >= 0.003]
        if w:
            m, c = np.array([r.km for r in w]), np.array([r.kc for r in w])
            print(f"  {k:2s} {len(w):3d}  {m.mean():.2f} +- {m.std(ddof=1):.2f}  ({c.mean():.2f} +- {c.std(ddof=1):.2f})")


TAILS = (("base", "tail", "9 cells"), ("g3", "g3_tail", "3 cells"), ("g2", "g2_tail", "2 cells"), ("g1", "g1_tail", "1 cell"), ("g1_ov", "g1_ov_tail", "1 cell, f_overfall = 1"))


def table_tail():
    print("\n8. Free flow of the 9 tests of table 5 with other tailwater levels: discharge at the same upstream level, calculated/measured (range); "
          "upstream level, calculated - measured (mm, range)")
    print("  tailwater:                h/2                              at the crown                     P/2 below the crown")
    keys = {c.key for c in PARTS["g1"][1] if c.state == "F"}
    for a, b, title in TAILS:
        if group(a) is None or group(b) is None:
            continue
        cols = [[r for r in group(a) if r.test.key in keys]] + [[r for r in group(b) if r.test.key.endswith(k)] for k in ("/crest", "/low")]
        print(f"  {title:24s}" + "   ".join("{:.2f}-{:.2f} ({:+6.1f}..{:+5.1f} mm)".format(
            min(r.rc / r.rm for r in w), max(r.rc / r.rm for r in w), *(1000 * f(r.hc - r.hm for r in w) for f in (min, max))) for w in cols))


GCS = (("_gc0", 0), ("", 2), ("_gc3", 3))                  # 急斜面の重力の補正: 組の名前の後ろに付く字と、設定の値


def profile_points():
    """報告書の図 1 の計測(流量の小さい順): 頂からの距離 x、水面の高さ、水深 (m。この例題の縮尺)"""
    out = {}
    for r in mi.read_csv("figure1.csv"):
        x, lev, gr = (float(r[k]) * FT / mi.SCALE for k in ("x_ft", "level_ft", "ground_ft"))
        out.setdefault(float(r["q_cfs_ft"]), []).append((x, lev, lev - gr))
    return [np.array(out[q]).T for q in sorted(out)]


def landside(name):
    """下流側の法面の水深。流量ごとに (流量, 理論の x と h, 法面のセルの x, {補正: そのセルの水深}, {補正: 縦断の x と h})。
    セルは、路肩より下流で、水面が最も低くなるセル(跳水の始まり)の手前まで。3 つの補正に共通の範囲"""
    out = []
    for c in PARTS[name][1]:
        q, p = c.q * FT ** 2, c.p * FT
        sec = {v: section(name + k, c.key) for k, v in GCS}
        x = sec[2][0]
        end = min(int(np.argmin(np.where(x > mi.L / 2 * FT, z + h, 9.0))) for _, z, h in sec.values())
        w = np.arange(len(x))[(x > mi.L / 2 * FT) & (np.arange(len(x)) < end)]
        out.append((q, theory_down(q, mi.RN[c.kind], p), x[w], {v: h[w] for v, (_, _, h) in sec.items()}, {v: (x, h) for v, (_, _, h) in sec.items()}))
    return out


def table_landside():
    print("\n9. Flow down the downstream slope (the three discharges of figure 1 of the report): depth, calculated/theory in the cells above the hydraulic jump "
          "(mean, range, number of cells), and depth at the measured points of the two larger discharges (mm; the theory and the calculations also as ratios to the measured depth)")
    pts, road = ([(k, x, d) for k, (xs, _, ds) in enumerate(profile_points()) for x, d in zip(xs, ds) if k and a < x * mi.SCALE / FT < b]
                 for a, b in ((15.5, 99.0), (0.0, 15.5)))
    for name in ("prof_fine", "prof"):
        if any(group(name + k) is None for k, _ in GCS):
            continue
        v = landside(name)
        print(f"  {mi.GROUPS[name][1]} cells")
        for _, g in GCS:
            r = np.concatenate([h[g] / np.interp(x, *th) for _, th, x, h, _ in v])
            m = [np.interp(x, *v[k][4][g]) for k, x, _ in pts]
            print(f"    f_gravity_correction = {g}: {r.mean():.2f} ({r.min():.2f}-{r.max():.2f}, n {len(r)})   at the points: "
                  + "  ".join(f"{1000 * a:5.1f} ({a / d:.2f})" for a, (_, _, d) in zip(m, pts)) + f"   mean ratio {np.mean([a / d for a, (_, _, d) in zip(m, pts)]):.2f}")
        print("    on the road, f_gravity_correction = 2: " + "  ".join(f"q {v[k][0]:.3f} x {x:.2f}: {1000 * d:.1f} -> {np.interp(x, *v[k][4][2]) / d:.2f}" for k, x, d in road))
    t = [np.interp(x, *v[k][1]) for k, x, _ in pts]
    print("    measured (q in m2/s, x in m): " + "  ".join(f"q {v[k][0]:.3f} x {x:.2f}: {1000 * d:.1f}" for k, x, d in pts))
    print("    theory: " + "  ".join(f"{1000 * a:5.1f} ({a / d:.2f})" for a, (_, _, d) in zip(t, pts)))


def table_theory():
    print("\n6. 1-D theory (critical flow at the crown and Manning friction upstream), model A: discharge/critical for other roughness coefficients")
    p = mi.P_FT["A"] * FT
    for q in (0.0117, 0.035, 0.1, 0.17):
        t = [(n, theory(q, n, p)) for n in (0.008, 0.010, 0.012, 0.017)]
        print(f"  q {q:.4f} m2/s  " + "  ".join(f"n {n:.3f}: h {1000 * h:5.1f} mm {ratio(h, q, p):.3f}" for n, h in t))


# ---------------------------------------------------------------- 図
def style(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def dots(ax, x, y, kind, label=None, **kw):
    """計測は黒い丸、計算は色の付いた丸"""
    face = dict(m=C_MEAS, c=C_CALC, a=C_ALT, g="#bdbdbd")[kind]
    ax.plot(x, y, ls="", marker="o", ms=kw.pop("ms", 4.2), mfc=face, mec="white", mew=kw.pop("mew", 0.4), label=label, **kw)


def section(name, key):
    """水路の終わりの時刻の縦断(幅方向の平均): セルの中心 x (m)、地盤高、水深"""
    g, cs = PARTS[name]
    grid = mi.Grid(mi.GROUPS[g][1])
    k = next(i for i, c in enumerate(cs) if c.key == key)
    rows = slice(k * (mi.NY + 1), k * (mi.NY + 1) + mi.NY)
    h = np.fromfile(os.path.join(HERE, "result_" + name, "H0001.bil"), "<f4").reshape(-1, grid.nx)[rows].mean(axis=0)
    return np.array(grid.xc) * FT, np.array(grid.z(cs[k].p)) * FT, h


def ground(p, x0, x1):
    """盛土の本当の縦断の折れ線 (m)"""
    toe = mi.L / 2 + (p - mi.DP - mi.DS) / mi.SE
    x = sorted({x0 / FT, x1 / FT, 0.0} | {s * v for s in (-1, 1) for v in (mi.LP / 2, mi.L / 2, toe)})
    return np.array(x) * FT, np.array([mi.profile(v, p) for v in x]) * FT


def fig_setup():
    p = mi.P_FT["A"]
    g = mi.Grid(mi.N_BASE)
    x0, x1 = g.xe[0] * FT, g.xe[-1] * FT
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(9.6, 6.8), height_ratios=(1.0, 1.0))
    # (a) 水路の縦断
    x, z = ground(p, x0, x1)
    ax.fill_between(x, -0.42, z, color=C_GROUND, lw=0)
    ax.plot(x, z, color=C_EDGE, lw=1.0)
    shown = (("A-2/3/1", C_CALC, L("計算の水面: 自由越流(幅 1 m あたり 0.060 m³/s)", "calculated water surface: free flow (0.060 m³/s per metre of width)")),
             ("A-2/3/6", C_ALT, L("同: 潜り越流(同じ流量)", "same: submerged flow (same discharge)")))
    eta = {}
    for key, c, text in shown:
        name = next(k for k, (gr, cs) in PARTS.items() if gr == "base" and any(v.key == key for v in cs))
        xc, zc, h = section(name, key)
        eta[key] = (xc, zc + h)
        if c == C_CALC:
            xf = np.union1d(xc, x[(x > xc[0]) & (x < xc[-1])])                  # 盛土の折れ点も通る水の塗り
            ax.fill_between(xf, np.interp(xf, x, z), np.maximum(np.interp(xf, xc, zc + h), np.interp(xf, x, z)), color=C_WATER, lw=0, alpha=0.7)
        ax.plot(xc, zc + h, color=c, lw=1.8, label=text)
    ax.legend(loc="upper right", fontsize=8, frameon=False)
    ax.plot([x0, x1], [0, 0], color=C_NOTE, lw=0.8, ls=(0, (1, 2)))
    xu, xd = (mi.gauges(mi.tests(("A-2",))[0])[k] * FT for k in ("up", "down"))
    arrow = dict(arrowstyle="<->", color=C_MEAS, lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=8)
    top = np.interp([xu, xd], *eta["A-2/3/6"])
    for v, e, t in ((xu, top[0], "h"), (xd, top[1], "t")):
        ax.annotate("", (v, 0), (v, e), arrowprops=arrow)
        ax.text(v + 0.05, 0.5 * e, t, va="center", fontsize=10, color=C_MEAS)
        ax.plot([v] * 2, [-p * FT, 0], color=C_MEAS, lw=0.9, ls=(0, (4, 2)))
    ax.annotate("", (-3.2, -p * FT), (-3.2, 0), arrowprops=arrow)
    ax.text(-3.15, -0.5 * p * FT, "P", va="center", fontsize=10, color=C_MEAS)
    ax.text(xu, -0.20, L("  上流の水位を\n  測る所", "  upstream\n  gauge"), va="center", fontsize=7.6, color=C_NOTE)
    ax.text(xd, -0.20, L("  下流の水位を\n  測る所", "  downstream\n  gauge"), va="center", fontsize=7.6, color=C_NOTE)
    ax.text(0, -0.20, L("盛土", "embankment"), ha="center", va="center", fontsize=9, color=C_EDGE)
    ax.set_xlim(xc[0], xc[-1])                           # 両端のセルの中心まで(水面を描ける範囲)
    ax.set_ylim(-0.42, 0.30)
    ax.set_ylabel(L("頂からの高さ (m)", "height above the crown (m)"))
    ax.set_title(L("(a) 計算の水路の縦断(模型 A。流れは左から右。鉛直を約 3.5 倍に引き伸ばしてある)",
                   "(a) Section of the calculated flume (model A; flow from left to right; vertical scale exaggerated about 3.5 times)"), loc="left", fontsize=9)
    # (b) 盛土と格子
    x, z = ground(p, -1.7, 1.7)
    bx.fill_between(x, -0.42, z, color="#ece7dd", lw=0)
    bx.plot(x, z, color=C_EDGE, lw=1.0)
    for n, c in ((9, C_CALC), (3, C_ALT), (1, C_THIRD)):
        q = mi.Grid(n)
        d = q.d * FT
        bx.stairs(np.array(q.z(p)) * FT, np.array(q.xe) * FT, baseline=None, color=c, lw=1.6,
                  label=L(f"道路の幅 = {n} セル(格子幅 {d:.2f} m、実物で {d * mi.SCALE:.1f} m)",
                          f"road = {n} cell{'s' * (n > 1)} (grid spacing {d:.2f} m; {d * mi.SCALE:.1f} m in the prototype)"))
    bx.legend(loc="lower center", fontsize=8, frameon=False)
    bx.set_xlim(-1.7, 1.7)
    bx.set_ylim(-0.42, 0.08)
    bx.set_ylabel(L("頂からの高さ (m)", "height above the crown (m)"))
    bx.set_xlabel(L("頂からの距離 (m)", "distance from the crown (m)"))
    bx.set_title(L("(b) 盛土と格子(道路のセルは、セルの中で最も高い所の高さ。法面のセルは平均)",
                   "(b) Embankment and grids (road cells: highest point in the cell; slope cells: mean)"), loc="left", fontsize=9)
    fig.tight_layout()
    savefig(fig, "setup.svg")


def fig_free():
    v = sorted(pick(group("base"), "F"), key=lambda r: r.hm)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.2), width_ratios=(1.25, 1.0))
    style(ax)
    q = np.geomspace(0.003, 0.185, 60)
    th = np.array([theory(k, mi.RN["A"], mi.P_FT["A"] * FT) for k in q])
    ax.plot(1000 * th, ratio(th, q, mi.P_FT["A"] * FT), color=C_REF, lw=1.6, label=L("1 次元の理論(頂で限界流、粗度係数 0.010)", "1-D theory (critical at the crown, n = 0.010)"))
    ax.plot([1000 * r.hc for r in v], [r.rc for r in v], color=C_CALC, lw=2, label=L("計算(道路の幅 = 9 セル)", "calculated (road = 9 cells)"))
    dots(ax, [1000 * r.hm for r in v], [r.rm for r in v], "m", L("実験", "measured"))
    ax.set_ylim(0.85, 1.05)
    ax.set_xlim(0, 230)
    ax.set_xlabel(L("越流水深 h (mm)", "head h (mm)"))
    ax.set_ylabel(L("限界流に対する流量の比", "discharge / critical discharge"))
    ax.legend(loc="lower right", fontsize=7.8, frameon=False)
    ax.set_title(L("(a) 自由越流の流量", "(a) Discharge in free flow"), loc="left", fontsize=9)
    style(bx)
    cr = [r for r in mi.read_csv("crown.csv") if r["model"] in mi.A_MODELS]
    y = np.array([[float(r["q_cfs_ft"]) * FT ** 2, float(r["y0_ft"]) * FT] for r in cr])
    yc = (y[:, 0] ** 2 / G) ** (1 / 3)
    bx.axhline(1.0, color=C_REF, lw=1.2)
    bx.plot([1000 * r.yc for r in v], [r.y0 / r.yc for r in v], color=C_CALC, lw=2, label=L("計算", "calculated"))
    dots(bx, 1000 * yc, y[:, 1] / yc, "m", L("実験", "measured"))
    bx.set_ylim(0.9, 1.2)
    bx.set_xlabel(L("限界水深 (mm)", "critical depth (mm)"))
    bx.set_ylabel(L("頂の水深 ÷ 限界水深", "depth at the crown / critical depth"))
    bx.legend(loc="upper right", fontsize=7.8, frameon=False)
    bx.set_title(L("(b) 頂の水深(自由越流)", "(b) Depth at the crown (free flow)"), loc="left", fontsize=9)
    fig.tight_layout(w_pad=2.0)
    savefig(fig, "free.svg")


def fig_submerged():
    v = group("base")
    fig, (ax, bx, cx) = plt.subplots(1, 3, figsize=(10.6, 4.2), width_ratios=(1.25, 1.0, 1.0))
    style(ax)
    s = np.linspace(0.45, 1.0, 551)
    ax.plot(s, honma(s), color=C_REF, lw=1.6, ls=(0, (5, 2)), label=L("本間の式(仮想壁面の既定)", "Honma's formula (default virtual wall)"))
    for key in sorted({(r.test.model, r.test.test) for r in v if r.test.state == "S"}):
        w = sorted((r.sc, r.rc) for r in v if (r.test.model, r.test.test) == key)
        ax.plot(*zip(*w), color=C_CALC, lw=1.0, alpha=0.55)
    ax.plot([], [], color=C_CALC, lw=1.6, label=L("計算(線 1 本 = 同じ流量)", "calculated (one line per discharge)"))
    w = [r for r in v if r.test.t is not None]
    dots(ax, [r.sm for r in w], [r.rm for r in w], "m", L("実験", "measured"))
    ax.set_xlim(0.45, 1.005)
    ax.set_ylim(0.3, 1.08)
    ax.set_xlabel(L("下流の水位 ÷ 上流の全水頭 t/H", "tailwater / upstream total head, t/H"))
    ax.set_ylabel(L("限界流に対する流量の比", "discharge / critical discharge"))
    ax.legend(loc="lower left", fontsize=7.8, frameon=False)
    ax.set_title(L("(a) 流量", "(a) Discharge"), loc="left", fontsize=9)
    style(bx)
    bx.axhline(0.0, color=C_EDGE, lw=0.8)
    w = pick(v, ("IS", "S"))
    dots(bx, [r.sm for r in w], [1000 * (r.hc - r.hm) for r in w], "c")
    bx.set_xlim(0.8, 1.0)
    bx.set_xlabel(L("t/H(実験)", "t/H (measured)"))
    bx.set_ylabel(L("上流の水位の差 計算 − 実験 (mm)", "upstream level, calculated − measured (mm)"))
    bx.set_title(L("(b) 上流の水位の差", "(b) Error of the upstream level"), loc="left", fontsize=9)
    style(cx)
    w = pick(v, "S")
    dots(cx, [r.sm for r in w], [r.kc for r in w], "c", L("計算", "calculated"))
    dots(cx, [r.sm for r in w], [r.km for r in w], "m", L("実験", "measured"))
    cx.set_xlim(0.8, 1.0)
    cx.set_ylim(0.0, 0.8)
    cx.set_xlabel(L("t/H(実験)", "t/H (measured)"))
    cx.set_ylabel(L("失う水頭 ÷ 頂の速度水頭", "head loss / velocity head on the crown"))
    cx.legend(loc="upper right", fontsize=7.8, frameon=False)
    cx.set_title(L("(c) 水頭の損失", "(c) Head loss"), loc="left", fontsize=9)
    fig.tight_layout(w_pad=1.6)
    savefig(fig, "submerged.svg")


def fig_models():
    cols = (("height", "B", L("B(高さ 0.27 m)", "B (height 0.27 m)")), ("height", "C", L("C(0.18 m)", "C (0.18 m)")), ("height", "D", L("D(0.09 m)", "D (0.09 m)")),
            ("rough", "AA", L("AA(高さ 0.36 m、金網)", "AA (0.36 m, wire mesh)")), ("rough", "AC", L("AC(0.36 m、散弾)", "AC (0.36 m, lead shot)")))
    fig, axes = plt.subplots(2, 5, figsize=(9.8, 5.0), sharey="row")
    for (ax, bx), (g, k, title) in zip(axes.T, cols):
        v = pick(group(g), ("F", "IS", "S"), (k,))
        style(ax)
        f = sorted(pick(v, "F"), key=lambda r: r.hc)
        q = np.geomspace(min(r.q for r in f), max(r.q for r in f), 25)
        h = np.array([theory(x, mi.RN[k], f[0].p) for x in q])
        ax.plot(1000 * h, ratio(h, q, f[0].p), color=C_REF, lw=1.4)
        ax.plot([1000 * r.hc for r in f], [r.rc for r in f], color=C_CALC, lw=2)
        dots(ax, [1000 * r.hm for r in f], [r.rm for r in f], "m", ms=3.8)
        ax.set_xlim(0, 230)
        ax.set_ylim(0.80, 1.05)
        ax.set_title(title, loc="left", fontsize=8.6)
        ax.set_xlabel(L("越流水深 h (mm)", "head h (mm)"))
        style(bx)
        for t in sorted({r.test.test for r in v if r.test.state == "S"}):
            bx.plot(*zip(*sorted((r.sc, r.rc) for r in v if r.test.test == t and r.test.model == next(x.test.model for x in v))), color=C_CALC, lw=1.0, alpha=0.6)
        w = [r for r in v if r.test.t is not None]
        dots(bx, [r.sm for r in w], [r.rm for r in w], "m", ms=3.4)
        bx.set_xlim(0.45, 1.005)
        bx.set_ylim(0.2, 1.08)
        bx.set_xlabel("t/H")
    axes[0, 0].set_ylabel(L("自由越流\n限界流に対する流量の比", "free flow\ndischarge / critical"))
    axes[1, 0].set_ylabel(L("潜り越流\n限界流に対する流量の比", "submerged flow\ndischarge / critical"))
    h = [plt.Line2D([], [], ls="", marker="o", ms=5, mfc=C_MEAS, mec="white"), plt.Line2D([], [], color=C_CALC, lw=2), plt.Line2D([], [], color=C_REF, lw=1.4)]
    fig.legend(h, [L("実験", "measured"), L("計算(下の段は、線 1 本 = 同じ流量)", "calculated (lower row: one line per discharge)"), L("1 次元の理論(自由越流)", "1-D theory (free flow)")],
               loc="upper center", ncols=3, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    savefig(fig, "models.svg")


def fig_grid():
    base = {r.test.key: r for r in group("base")}
    keys = [r.test.key for r in group("g1")]
    panels = (("fine", None, L("道路の幅 = 18 セル", "road = 18 cells")), ("base", None, L("9 セル(基本)", "9 cells (base)")), ("g3", "g3_ov", L("3 セル", "3 cells")),
              ("g2", "g2_ov", L("2 セル", "2 cells")), ("g1", "g1_ov", L("1 セル", "1 cell")), (None, "g1_wall", L("1 セルの格子で仮想壁面", "1-cell grid, virtual wall")))
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 6.2), sharex=True, sharey=True)
    for ax, (a, b, title) in zip(axes.flat, panels):
        style(ax)
        for name, kind in ((a, "c"), (b, "a")):
            v = group(name) if name else None
            if v:
                v = [r for r in v if r.test.key in keys]
                dots(ax, [r.sc for r in v], [r.rc for r in v], kind, ms=4.6)
        dots(ax, [base[k].sm for k in keys], [base[k].rm for k in keys], "m", ms=3.0)
        ax.set_title(title, loc="left", fontsize=9)
    axes[0, 0].set_xlim(0.45, 1.01)
    axes[0, 0].set_ylim(0.3, 1.8)
    for ax in axes[1]:
        ax.set_xlabel("t/H")
    for ax in axes[:, 0]:
        ax.set_ylabel(L("限界流に対する流量の比", "discharge / critical discharge"))
    h = [plt.Line2D([], [], ls="", marker="o", ms=5, mfc=c, mec="white") for c in (C_MEAS, C_CALC, C_ALT)]
    fig.legend(h, [L("実験", "measured"), L("計算(既定)", "calculated (default)"), L("計算(f_overfall = 1。右下は仮想壁面)", "calculated (f_overfall = 1; lower right: virtual wall)")],
               loc="upper center", ncols=3, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    savefig(fig, "grid.svg")


def fig_slopes():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.3), width_ratios=(1.0, 1.25))
    style(ax)
    ax.axhline(0.0, color=C_EDGE, lw=0.8)
    show = (("gc0", C_ALT, L("補正なし(0)", "no correction (0)")), ("base", C_CALC, L("補正 2(既定)", "correction 2 (default)")),
            ("gc3", C_THIRD, L("補正 3(水面の傾きで変わる)", "correction 3 (varies with the surface slope)")))
    for name, c, text in show:
        v = sorted(pick(group(name), "F"), key=lambda r: r.hm)
        x, y = [1000 * r.hm for r in v], [1000 * (r.hc - r.hm) for r in v]
        if name == "gc0":                                 # 3 とほぼ同じ値なので、輪で描いて 3 の点を中に見せる
            ax.plot(x, y, ls="", marker="o", ms=8.5, mfc="none", mec=c, mew=1.6, label=text, zorder=2)
        else:
            ax.plot(x, y, ls="", marker="o", ms=4.6, mfc=c, mec="white", mew=0.4, label=text, zorder=3)
    ax.set_xlim(0, 230)
    ax.set_xlabel(L("越流水深 h (mm)", "head h (mm)"))
    ax.set_ylabel(L("上流の水位の差 計算 − 実験 (mm)", "upstream level, calculated − measured (mm)"))
    ax.set_title(L("(a) 上流の水位(自由越流、道路の幅 = 9 セル)", "(a) Upstream level (free flow, road = 9 cells)"), loc="left", fontsize=9)
    ax.legend(loc="upper left", fontsize=7.8, frameon=False, title=L("急斜面の重力の補正", "steep-slope gravity correction"), title_fontsize=7.8, alignment="left")
    style(bx)
    e = mi.L / 2 * FT
    for k, (q, th, xw, h, full) in enumerate(landside("prof_fine")):
        if not k:                                         # 最も小さい流量は薄くて見分けにくいので、数表だけに出す
            continue
        for w in (th[0] < e - 1e-3, th[0] > e + 1e-3):                  # 路肩の折れでは、地盤に直角な水深を鉛直に直す係数が飛ぶので、線を分ける
            bx.plot(th[0][w], 1000 * th[1][w], color=C_REF, lw=1.6)
        for g, c in ((0, C_ALT), (2, C_CALC), (3, C_THIRD)):
            x, d = full[g]
            w = (x > 0.0) & (x <= xw[-1] + 1e-9)
            bx.plot(x[w], 1000 * d[w], color=c, lw=1.6, ls="-" if g != 3 else (0, (3, 2)))
        x, _, d = profile_points()[k]
        w = x > 0.0
        dots(bx, x[w], 1000 * d[w], "m", ms=5.0)
        bx.annotate(L(f"流量 {q:.3f} m²/s", f"{q:.3f} m²/s"), (0.03, 1000 * np.interp(0.03, *th)), xytext=(4, 9), textcoords="offset points", fontsize=8, color=C_NOTE)
    bx.axvline(e, color=C_NOTE, lw=0.8, ls=(0, (4, 2)))
    bx.set_xlim(0.0, 0.95)
    bx.set_ylim(0.0, 102.0)
    for x, t in ((0.5 * e, L("道路", "road")), (0.5 * (e + 0.95), L("下流側の法面(1:2)", "downstream slope (1:2)"))):
        bx.text(x, 3.0, t, ha="center", fontsize=8, color=C_NOTE)
    bx.set_xlabel(L("頂からの距離 (m)", "distance from the crown (m)"))
    bx.set_ylabel(L("水深 (mm)", "depth (mm)"))
    bx.set_title(L("(b) 下流側の法面を流れ下る水の深さ(道路の幅 = 18 セル)", "(b) Depth of the flow down the downstream slope (road = 18 cells)"), loc="left", fontsize=9)
    line = [plt.Line2D([], [], ls="", marker="o", ms=5, mfc=C_MEAS, mec="white"), plt.Line2D([], [], color=C_REF, lw=1.6)] + [
        plt.Line2D([], [], color=c, lw=1.6, ls=ls) for c, ls in ((C_ALT, "-"), (C_CALC, "-"), (C_THIRD, (0, (3, 2))))]
    bx.legend(line, [L("実験", "measured"), L("斜面に沿う流れの理論", "theory of flow along the slope"), L("計算: 補正なし", "calculated: no correction"),
                     L("計算: 補正 2", "calculated: correction 2"), L("計算: 補正 3", "calculated: correction 3")], loc="upper right", fontsize=7.8, frameon=False)
    fig.tight_layout(w_pad=2.0)
    savefig(fig, "slopes.svg")


FIGURES = ((fig_setup, ("base",)), (fig_free, ("base",)), (fig_submerged, ("base",)), (fig_models, ("height", "rough")),
           (fig_grid, ("base", "fine", "g3", "g2", "g1", "g3_ov", "g2_ov", "g1_ov", "g1_wall")),
           (fig_slopes, ("base", "gc0", "gc3", "prof_fine", "prof_fine_gc0", "prof_fine_gc3")))


def main():
    table_checks()
    if group("base"):
        print("\n2. Model A, free flow")
        table_free("base")
        print("\n3. Model A, submerged flow")
        table_sub("base")
        table_onset("base")
    print("\n4. Other heights (B, C, D) and rough surfaces (AA, AC)")
    for g, kinds in (("height", "BCD"), ("rough", ("AA", "AC"))):
        for k in kinds if group(g) else ():
            table_free(g, (k,), FREE3)
            table_sub(g, (k,), SUB3)
            table_onset(g, (k,))
    if group("base"):
        table_cases()
    table_theory()
    table_loss()
    table_tail()
    table_landside()
    for draw, need in FIGURES:
        lack = [n for n in need if group(n) is None]
        if lack:
            print(f"plot_results.py: {draw.__name__[4:]}.svg is not drawn (no finished result for {', '.join(lack)})")
        else:
            draw()


if __name__ == "__main__":
    main()
