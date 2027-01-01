#!/usr/bin/env python3
"""woodjam_flume: 計算と実験の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg     計算の水路(縦断と、1 行 = 1 回の実験の並べ方)
  scatter.svg   堰上げの計算と実測(全部の実験。係数の決め方ごと)
  logs.svg      丸太だけの集積: フルード数と堰上げ(詰まり方と直径の違う 4 つ)
  profile.svg   集積の前後の水面の縦断(実測の 3 つの水深との比べ)
  fine.svg      枝葉の入った集積: 枝葉の割合と堰上げ、実測に合う抗力係数
  natural.svg   流れてきて溜まった集積: 溜まった流木の量と堰上げ

量の定義(数表と README):
  Δh       上流の水深の上昇 h − h0。計算の h は、集積の上流 5 セル(1/30 の水路で 0.05 m、1/6 で 0.25 m)の水深の、最後の 4 回の
           出力の平均。h0 は集積を入れる前の水深(実験の値。計算の水路は、集積がないときの水深が h0 になる勾配)
  比       計算の Δh ÷ 実測の Δh
  C_D(実測に合う値)  漸変流の式(make_init.py の law_depth)が実測の h を返す C_D(φ = 1/a)。流れてきて溜まった集積では、
           流木の量で決まる式(volume_depth)が実測の h を返す C_D(φ = 0.3)
終わった計算の結果だけを扱う(runs/<組>/<計算>/done がない組は、表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import math
import os
import sys
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import NullFormatter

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
LAST = 4                          # 平均する出力の回数(計算の終わりから)
C_LOG, C_FINE = "#257de0", ("#f28e5c", "#dd5f22", "#ab400d", "#702a07")        # 丸太だけ、枝葉入り(割合の順に濃く)
C_MEAS, C_NOTE, C_GRID, C_EDGE = "#191919", "#555555", "#dddddd", "#4d4d4d"
C_WATER, C_GROUND, C_WOOD = "#cce3fd", "#c9c1b3", "#a9794a"


def L(ja, en):
    return en if EN else ja


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: PNG で描く
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 実験と計算の結果
TESTS, NATURAL = mi.read_tests(), mi.read_natural()
BY = {t["test"]: t for t in TESTS + NATURAL}
LOGS = [t for t in TESTS if not t["FM"]]
FINE = [t for t in TESTS if t["FM"]]


class Lane:
    """1 回の実験の計算。h = 上流の水深、spread = 最後の 4 回の出力の幅、x = 集積の上流端からの距離、prof = 水面の縦断(底から)、
    end = 集積の下流端から 1 セル下流の水深"""

    def __init__(self, t, row, field):
        dx, nup, n = float(row["dx"]), int(row["nup"]), field.shape[2]
        face = nup * dx
        near = 0.045 if t["size"] == "small" else 0.225
        h = field[:, int(row["j"]) - 1, int((face - near) / dx + 1e-9)]
        self.h, self.spread = float(h.mean()), float(np.ptp(h))
        self.x = (np.arange(n) + 0.5) * dx - face
        self.prof = field[:, int(row["j"]) - 1, :].mean(0)
        self.end = float(self.prof[nup + max(1, round(t["LA"] / dx))])


def read_run(name, first):
    """計算 1 つの {実験の番号: Lane}。終わっていなければ空"""
    d = os.path.join(HERE, "runs", name, first)
    if not os.path.isfile(os.path.join(d, "done")):
        return {}
    with open(os.path.join(d, "rows.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    n = 0
    while os.path.isfile(os.path.join(d, "result", f"H{n:04d}.bil")):
        n += 1
    field = np.array([np.fromfile(os.path.join(d, "result", f"H{k:04d}.bil"), "<f4").reshape(2 * len(rows) + 1, -1)
                      for k in range(n - LAST, n)]).astype(float)
    return {r["test"]: Lane(BY[r["test"]], r, field) for r in rows}


_SET = {}


def lanes(name):
    """組の結果 {実験の番号: Lane}。終わっていない計算があれば空"""
    if name not in _SET:
        runs = [read_run(*k) for k in mi.plan(TESTS, [name])]
        _SET[name] = {k: v for r in runs for k, v in r.items()} if all(runs) else {}
    return _SET[name]


def rise(name, tests):
    """計算の Δh の並び"""
    r = lanes(name)
    return np.array([r[t["test"]].h - t["h0"] for t in tests])


def measured(tests):
    return np.array([t["dh"] for t in tests])


def fitted_cd(t, h2=None):
    """実測の水深に合う C_D。h2 = 集積の下流端の水深(省略 = 計算と同じ max(h0, 限界水深))"""
    q2, h1 = t["q"] ** 2, t["h0"] + t["dh"]
    h2 = h2 or mi.exit_depth(t)
    return (mi.G * (h1 ** 3 - h2 ** 3) / 3.0 - q2 * math.log(h1 / h2)) / (mi.kappa_phi(t["d"], 1.0 / t["a"]) * q2 * t["LA"])


def design(t):
    """Schalko (2018) の設計式の Δh"""
    return t["h0"] * 5.4 * t["F0"] * (t["LA"] / t["d"]) ** (1.0 / 3.0) * (9.0 * t["FM"] + 1.0) / t["a"] ** (4.0 / 3.0)


def spread_text(r):
    """比の中央値、10〜90 % の範囲、±20 %・±30 % に入る割合"""
    p = np.percentile(r, [10, 90])
    return f"{np.median(r):5.2f} [{p[0]:.2f}-{p[1]:.2f}]  {100 * np.mean(np.abs(r - 1) <= 0.2):3.0f} %  {100 * np.mean(np.abs(r - 1) <= 0.3):3.0f} %"


# ---------------------------------------------------------------- 数表(標準出力。英語)
NAMES = {"def": "C_D = 1.0, phi = 0.3 (defaults)", "phi": "C_D = 1.0, phi = 1/a", "cd": "C_D = 1.7, phi = 0.3",
         "fit": "C_D = 1.7, phi = 1/a", "fine": "C_D = 1.7(1 + 35 FM), phi = 1/a"}


def table_checks():
    print("1. Checks: depth upstream against the formula (h_calc/h_formula - 1), and range of the last 4 outputs / rise")
    for name in NAMES:
        r = lanes(name)
        if not r:
            continue
        run = {t["test"]: v for v in mi.plan(TESTS, [name]).values() for t in v["tests"]}
        e = np.array([r[k].h / mi.law_depth(BY[k], run[k]["cd"], run[k]["phi"]) - 1.0 for k in r if run[k]["phi"] != mi.PHI0])
        s = np.array([r[k].spread / (r[k].h - BY[k]["h0"]) for k in r])
        text = f"formula {100 * e.min():+.1f} to {100 * e.max():+.1f} % (median {100 * np.median(np.abs(e)):.2f} %)" if len(e) else ""
        print(f"  {name:5s} {len(r):3d} tests  steady within {100 * s.max():.1f} % (median {100 * np.median(s):.2f} %)  {text}")


def table_sets():
    print("\n2. Calculated / measured rise: median [10-90 %], share within 20 %, within 30 %")
    print(f"  {'':34s}{f'logs only ({len(LOGS)} tests)':42s}with branches and leaves ({len(FINE)} tests)")
    for name, label in NAMES.items():
        if lanes(name):
            a = spread_text(rise(name, LOGS) / measured(LOGS)) if name != "fine" else "-"
            print(f"  {label:34s}{a:42s}{spread_text(rise(name, FINE) / measured(FINE))}")
    print(f"  {'design equation of Schalko (2018)':34s}" + "".join(
        f"{spread_text(np.array([design(t) for t in g]) / measured(g)):42s}" for g in (LOGS, FINE)))
    for size, text in (("small", "scale 1/30"), ("large", "scale 1/6")):
        for name, g in (("fit", LOGS), ("fit", FINE), ("fine", FINE)):
            g = [t for t in g if t["size"] == size]
            if lanes(name):
                print(f"    {text:10s} {name:5s} {'logs only' if g[0]['FM'] == 0 else 'with branches':14s} {len(g):3d} tests  "
                      f"{spread_text(rise(name, g) / measured(g))}")


def table_cd():
    print("\n3. Logs only: tests, C_D that reproduces the measured depth (formula, phi = 1/a): median [10-90 %], "
          "median ratio of the rise with the defaults, with C_D = 1.7 and phi = 1/a")

    def line(label, g):
        c = np.array([fitted_cd(t) for t in g])
        p = np.percentile(c, [10, 90])
        r = "".join(f"  {np.median(rise(n, g) / measured(g)):.2f}" if lanes(n) else "     -" for n in ("def", "fit"))
        print(f"  {label:26s} {len(g):3d}  {np.median(c):.2f} [{p[0]:.2f}-{p[1]:.2f}]{r}")
    line("all", LOGS)
    for f in ("small-I", "small-II", "large"):
        line(f, [t for t in LOGS if t["flume"] == f])
    for a, b in ((0.0, 0.3), (0.3, 0.7), (0.7, 1.0), (1.0, 1.5)):
        line(f"F0 {a:.1f}-{b:.1f}", [t for t in LOGS if a <= t["F0"] < b])
    for a, b in ((2.0, 2.8), (2.8, 3.6), (3.6, 4.2), (4.2, 6.0)):
        line(f"a {a:.1f}-{b:.1f}", [t for t in LOGS if a <= t["a"] < b])
    for size, a, b in (("small", 0.0, 0.003), ("small", 0.003, 0.0065), ("small", 0.0065, 0.0115), ("small", 0.0115, 0.016),
                       ("large", 0.03, 0.04), ("large", 0.06, 0.07)):
        line(f"d {1000 * a:.1f}-{1000 * b:.1f} mm ({size})", [t for t in LOGS if t["size"] == size and a <= t["d"] < b])
    x = np.array([[1.0, math.log(t["d"] / (0.007 if t["size"] == "small" else 0.035)), math.log(1.0 / t["a"]), math.log(t["F0"])] for t in LOGS])
    y = np.log([fitted_cd(t) for t in LOGS])
    c = np.linalg.lstsq(x, y, rcond=None)[0]
    print(f"  regression: C_D ~ d^{c[1]:.2f} phi^{c[2]:.2f} F0^{c[3]:.2f}; standard deviation of ln C_D {np.std(y):.2f} -> {np.std(y - x @ c):.2f}")


FM_CLASSES = ((0.02, 0.03), (0.04, 0.06), (0.06, 0.08), (0.10, 0.12), (0.15, 0.17))


def table_fine():
    print("\n4. With branches and leaves: tests, C_D that reproduces the measured depth: median [10-90 %], median ratio of the rise "
          "with C_D = 1.7, with C_D = 1.7(1 + 35 FM)")
    for a, b in FM_CLASSES:
        for size in ("small", "large"):
            g = [t for t in FINE if a <= t["FM"] < b and t["size"] == size]
            if g:
                c = np.array([fitted_cd(t) for t in g])
                p = np.percentile(c, [10, 90])
                r = "".join(f"  {np.median(rise(n, g) / measured(g)):.2f}" if lanes(n) else "     -" for n in ("fit", "fine"))
                fm = [100 * t["FM"] for t in g]
                print(f"  FM {min(fm):4.1f}-{max(fm):4.1f} % {size:5s} {len(g):3d}  {np.median(c):5.2f} [{p[0]:.2f}-{p[1]:.2f}] "
                      f"(1.7(1 + 35 FM) = {1.7 * (1 + 0.35 * np.mean(fm)):.1f}){r}")
    left = [t for t in FINE if not any(a <= t["FM"] < b for a, b in FM_CLASSES)]
    if left:
        sys.exit(f"plot_results.py: {len(left)} tests are outside the classes of FM")


def table_exit():
    print("\n5. Depth at the downstream end of the jam: (hj - h0)/(h - h0) measured, calculated with C_D = 1.7; "
          "C_D that reproduces h with the exit depth h0 (or critical), and with the measured hj")
    r = lanes("fit")
    for label, g in (("logs only", LOGS), ("with branches", FINE)):
        g = [t for t in g if t["hj"]]
        m = np.array([(t["hj"] - t["h0"]) / t["dh"] for t in g])
        p = np.percentile(m, [10, 90])
        s = f"  calculated {abs(np.median([(r[t['test']].end - t['h0']) / (r[t['test']].h - t['h0']) for t in g])):.2f}" if r else ""
        print(f"  {label:14s} {len(g):3d} tests  measured {np.median(m):.2f} [{p[0]:.2f}-{p[1]:.2f}]{s}  C_D "
              f"{np.median([fitted_cd(t) for t in g]):.2f} -> {np.median([fitted_cd(t, t['hj']) for t in g]):.2f}")


def table_repeat():
    """同じ仕様で組み直した集積どうしのばらつき。d・LA・FM・水路が同じで a が 3 % 以内の系列を 1 つの組にし、h0 と F0 の同じ実験の
    実測 ÷ 計算の比を比べる(a・F0 の小さな違いは計算で消える)"""
    r = lanes("fit")
    if not r:
        return
    groups = []
    for t in TESTS:
        for g in groups:
            u = g[0]
            if (u["size"], u["d"], u["LA"]) == (t["size"], t["d"], t["LA"]) and abs(u["FM"] - t["FM"]) < 2e-3 and abs(u["a"] / t["a"] - 1) < 0.03:
                g.append(t)
                break
        else:
            groups.append([t])
    print("\n6. Jams packed again (same d, LA, FM, a within 3 %): largest / smallest measured rise at the same flow")
    ss, n, top = 0.0, 0, []
    for g in groups:
        flows = defaultdict(list)
        for t in g:
            flows[(round(t["h0"], 2), round(t["F0"], 1))].append((math.log(t["dh"] / (r[t["test"]].h - t["h0"])), t["series"]))
        ratio = []
        for v in flows.values():
            if len({s for _, s in v}) > 1:
                x = np.array([e for e, _ in v])
                ss, n = ss + float(np.sum((x - x.mean()) ** 2)), n + len(x) - 1
                ratio.append(math.exp(x.max() - x.min()))
        if ratio:
            top.append((max(ratio), f"  {','.join(sorted({t['series'] for t in g})):28s} a = {g[0]['a']:.2f}, d = {1000 * g[0]['d']:.1f} mm, "
                                    f"FM = {100 * g[0]['FM']:.1f} %: {np.mean(ratio):.2f} on average, {max(ratio):.2f} at most ({len(ratio)} flows)"))
    for _, line in sorted(top, reverse=True):
        print(line)
    e = np.log(rise("fit", LOGS) / measured(LOGS))
    print(f"  standard deviation of ln(rise) between repeats {math.sqrt(ss / n):.2f} ({n} degrees of freedom); "
          f"of ln(calculated/measured), logs only {np.std(e):.2f}")


def table_grid():
    print("\n7. Grid spacing and the cells that hold the wood (C_D = 1.7, phi = 1/a): change of the rise from the base "
          "(dx = 0.01 m, wood in one cell fewer than the length): mean (range), %")
    base = lanes("fit")
    if not base:
        return
    for g, (dx, cells, wood) in mi.GRID.items():
        text = []
        for s in mi.GRID_SERIES:
            r = read_run("grid", f"{s}_{g}")
            if r:
                d = [100.0 * ((r[k].h - BY[k]["h0"]) / (base[k].h - BY[k]["h0"]) - 1.0) for k in r]
                text.append(f"{s} {np.mean(d):+6.1f} ({min(d):+.1f} to {max(d):+.1f})")
        n = max(1, round(0.1 / dx))
        print(f"  {g:7s} dx = {dx:5.3f} m, {n if cells == 'full' or n == 1 else n - 1:2d} cells, "
              f"{'all the wood' if wood == 'box' else 'wood below the water':20s}  " + "   ".join(text))


def volume_loss(t, phi):
    """量だけで決まる集積(水深いっぱいにならない)の κ0 q² Vs/B を C_D で割った値"""
    return mi.kappa_phi(t["d"], phi) / phi * t["q"] ** 2 * t["vol"]


def volume_depth(t, cd, phi):
    """流木の量 Vs/B(単位幅あたり)だけを与えたときの上流の水深。水深いっぱいにならない(w/h < φ)ので抵抗は κ0 w/h で決まり、
    g (h1⁴ − h2⁴)/4 − q² (h1 − h2) = κ0 q² Vs/B になる。h1 について解く"""
    q2, h2 = t["q"] ** 2, mi.exit_depth(t)
    lo, hi = h2, 20.0
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if mi.G * (m ** 4 - h2 ** 4) / 4.0 - q2 * (m - h2) > cd * volume_loss(t, phi):
            hi = m
        else:
            lo = m
    return 0.5 * (lo + hi)


def volume_cd(t, phi):
    """同じ式が実測の水深を返す C_D"""
    h1, h2 = t["h0"] + t["dh"], mi.exit_depth(t)
    return (mi.G * (h1 ** 4 - h2 ** 4) / 4.0 - t["q"] ** 2 * (h1 - h2)) / volume_loss(t, phi)


RIVER = {"q": 6.0, "h0": 3.0, "LA": 3.0, "d": 0.3, "a": 1.0 / 0.3}          # 川の大きさの例(単位幅流量、集積の前の水深、集積の長さ・直径・a)
CD_NAT = 0.3                      # 流れてきて溜まった、丸太だけの集積の C_D の目安(φ = 0.3。table_natural の中央値を丸めた値)


def table_river():
    """川の大きさの集積での上流の水深(漸変流の式による試算。格子の計算ではない)。箱形の集積と、同じ量の流木(箱形の、元の水深より下の分)が
    流れてきて溜まった集積"""
    t = dict(RIVER, F0=RIVER["q"] / RIVER["h0"] / math.sqrt(mi.G * RIVER["h0"]), vol=RIVER["LA"] * RIVER["h0"] / RIVER["a"])
    print(f"\n8. A river (formula, not a grid run): q = {t['q']:g} m2/s, h0 = {t['h0']:g} m (F0 = {t['F0']:.2f}), d = {t['d']:g} m, "
          f"phi = {1 / t['a']:.1f}, {t['vol']:.1f} m3 of wood per m of width (box: LA = {t['LA']:g} m): C_D, depth upstream, rise, "
          "rise by the design equation of Schalko (2018)")
    for label, cd in (("arriving wood, logs only", CD_NAT), ("arriving wood, with branches (default)", mi.CD0)):
        h = volume_depth(t, cd, mi.PHI0)
        print(f"  {label:40s}{cd:5.2f}  {h:.1f} m  {h - t['h0']:.1f} m")
    h = mi.law_depth(t, mi.CD0, 1.0 / t["a"])
    print(f"  {'box, default':40s}{mi.CD0:5.2f}  {h:.1f} m  {h - t['h0']:.1f} m")
    for fm in (0.0, 0.05, 0.10, 0.15):
        cd = mi.CD1 * (1.0 + mi.K_FM * fm)
        h = mi.law_depth(t, cd, 1.0 / t["a"])
        print(f"  {f'box, FM = {100 * fm:.0f} %':40s}{cd:5.2f}  {h:.1f} m  {h - t['h0']:.1f} m  {design(dict(t, FM=fm)):.1f} m")


NAT_LOGS, NAT_FINE = [t for t in NATURAL if not t["FM"]], [t for t in NATURAL if t["FM"]]


def table_natural():
    """流れてきて溜まった集積(固定床)。既定の係数の計算と実測の比、実測に合う C_D(φ = 0.3)、箱形の集積に合わせた係数での比(式)"""
    r = lanes("nat")
    if not r:
        return
    e = np.array([r[t["test"]].h / volume_depth(t, mi.CD0, mi.PHI0) - 1.0 for t in NATURAL])
    s = np.array([r[t["test"]].spread / (r[t["test"]].h - t["h0"]) for t in NATURAL])
    print("\n9. Jams formed by arriving wood on a fixed bed (wood given as a volume), median [min-max]: calculated / measured rise with the defaults; "
          "C_D that reproduces the measured depth (formula, phi = 0.3); calculated / measured rise with C_D = 1.7(1 + 35 FM), phi = 1/a (formula, "
          "a = 5 - 1.35 F0)")

    def line(label, g):
        v = [[(r[t["test"]].h - t["h0"]) / t["dh"], volume_cd(t, mi.PHI0),
              (volume_depth(t, mi.CD1 * (1.0 + mi.K_FM * t["FM"]), 1.0 / t["a"]) - t["h0"]) / t["dh"]] for t in g]
        p = np.percentile(v, [50, 0, 100], axis=0)
        print(f"  {label:42s} {len(g):3d}  " + "   ".join("%.2f [%.2f-%.2f]" % tuple(p[:, k]) for k in range(3)))
    for k in dict.fromkeys(t["series"] for t in NATURAL):
        g = [t for t in NATURAL if t["series"] == k]
        line(f"{k:5s} {'1/30' if g[0]['size'] == 'small' else '1/6 '}  F0 = {g[0]['F0']:.2f}, FM = {100 * g[0]['FM']:.0f} %", g)
    line("logs only", NAT_LOGS)
    line("with branches", NAT_FINE)
    v = np.array([(volume_depth(t, CD_NAT, mi.PHI0) - t["h0"]) / t["dh"] for t in NAT_LOGS])
    print(f"  logs only, C_D = {CD_NAT} (formula): calculated / measured rise {np.median(v):.2f} [{v.min():.2f}-{v.max():.2f}], "
          f"{100 * np.mean(np.abs(v - 1) <= 0.3):.0f} % within +-30 %")
    print(f"  checks: formula {100 * e.min():+.1f} to {100 * e.max():+.1f} % of the depth (median {100 * np.median(np.abs(e)):.2f} %), "
          f"steady within {100 * s.max():.1f} % of the rise")


# ---------------------------------------------------------------- 図
def style(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def draw_logs(ax, x0, x1, y1, nx=8, ny=15, seed=3):
    """集積の略図。長さ x0〜x1、高さ 0〜y1 の箱に、丸太の断面を詰める(配置と太さは模式)"""
    rng, out = np.random.default_rng(seed), []
    for k in range(ny):
        n = nx - k % 2
        for i in range(n):
            u, v = rng.uniform(-0.14, 0.14, 2)
            out.append((x0 + (i + 0.5 + 0.5 * (k % 2) + u) * (x1 - x0) / nx, (k + 0.5 + v) * y1 / ny))
    ax.plot(*zip(*out), ls="", marker="o", ms=5.6, mfc=C_WOOD, mec="white", mew=0.4, zorder=4)


def dim(ax, a, b, text, xytext, **kw):
    """両矢印の寸法線と文字"""
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<|-|>", color=C_EDGE, lw=0.9, mutation_scale=7, shrinkA=0, shrinkB=0), zorder=6)
    ax.text(*xytext, text, fontsize=8.2, color=C_MEAS, zorder=7, **kw)


def fig_setup():
    t, r = BY["A08.3"], lanes("fit")["A08.3"]
    f = mi.FLUME["small"]
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(9.6, 6.4), height_ratios=(1.25, 1.0))
    # (a) 縦断
    x0, x2 = r.x[0] - 0.005, r.x[-1] + 0.005
    ax.fill_between([x0, x2], -0.022, 0.0, color=C_GROUND, lw=0)
    ax.fill_between(np.r_[x0, r.x, x2], 0.0, np.r_[r.prof[0], r.prof, r.prof[-1]], color=C_WATER, lw=0, zorder=2)
    ax.plot(np.r_[x0, r.x, x2], np.r_[r.prof[0], r.prof, r.prof[-1]], color=C_LOG, lw=2, zorder=5)
    draw_logs(ax, 0.0, t["LA"], f["ha"])
    for x in (-0.006, t["LA"] + 0.006):
        ax.plot([x, x], [0.0, 0.455], color=C_EDGE, lw=1.6, zorder=5)
    ax.plot([x0, x2], [t["h0"]] * 2, color=C_MEAS, lw=1.0, ls=(0, (4, 3)), zorder=5)
    dim(ax, (-0.235, 0.0), (-0.235, t["h0"]), "h₀", (-0.228, 0.045), ha="left", va="center")
    dim(ax, (-0.235, t["h0"]), (-0.235, r.h), "Δh", (-0.228, 0.5 * (t["h0"] + r.h)), ha="left", va="center")
    dim(ax, (-0.13, 0.0), (-0.13, r.h), "h", (-0.123, 0.17), ha="left", va="center")
    dim(ax, (0.0, 0.472), (t["LA"], 0.472), L("集積の長さ LA", "length of the jam LA"), (0.5 * t["LA"], 0.482), ha="center", va="bottom")
    ax.annotate("", (-0.262, 0.03), (-0.298, 0.03), arrowprops=dict(arrowstyle="-|>", color=C_LOG, lw=1.6, mutation_scale=11), zorder=6)
    ax.text(-0.297, 0.445, L("上流端: 流量 Q を一定で入れる", "upstream end: constant discharge Q"), fontsize=8, color=C_NOTE, va="center")
    ax.text(x2 - 0.005, 0.445, L("下流端: 水位を h₀ に保つ", "downstream end: level kept at h₀"), fontsize=8, color=C_NOTE, va="center", ha="right")
    ax.annotate(L("2 列のラック(縦の棒)の間に\n詰めた丸太。計算では、この\n範囲のセルの捕捉された流木",
                  "logs packed between two racks\n(vertical bars); in the model,\ncaptured wood in these cells"),
                (t["LA"] + 0.002, 0.33), (0.155, 0.335), fontsize=8, color=C_NOTE, va="center",
                arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.6, shrinkA=1, shrinkB=0), zorder=7)
    ax.text(0.385, t["h0"] + 0.008, L("集積を入れる前の水面", "water surface before the wood was added"), fontsize=8, color=C_NOTE, ha="right",
            va="bottom", zorder=6)
    ax.set_xlim(x0, x2)
    ax.set_ylim(-0.022, 0.53)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_ylabel(L("底からの高さ (m)", "height above the bed (m)"))
    ax.set_title(L("(a) 縦断(実験 A08.3: 縮尺 1/30 の水路、F₀ = 0.60。青い線 = C_D = 1.7 の計算の水面)",
                   "(a) Section (test A08.3: 1/30 flume, F₀ = 0.60; blue line: water surface calculated with C_D = 1.7)"), loc="left", fontsize=8.8)
    # (b) 行の並べ方
    ts = [u for u in TESTS if u["series"] == "A08"]
    nup, n, ny = round(f["up"] / f["dx"]), len(r.x), 2 * len(ts) + 1
    bx.add_patch(Rectangle((x0, 0), x2 - x0, ny, fc=C_GROUND, ec="none"))
    for k, u in enumerate(ts):
        y = 2 * k + 1
        bx.add_patch(Rectangle((x0, y), x2 - x0, 1, fc=C_WATER, ec=C_EDGE, lw=0.5))
        bx.add_patch(Rectangle((0.0, y), (round(u["LA"] / f["dx"]) - 1) * f["dx"], 1, fc=C_WOOD, ec="none"))
        bx.text(x2 + 0.006, y + 0.5, f"{u['test']}   F₀ = {u['F0']:.2f}, h₀ = {u['h0']:.2f} m", fontsize=7.8, va="center", color=C_NOTE)
    bx.text(-0.15, 0.5, L("計算しない行(マスク)", "rows left out of the calculation (mask)"), fontsize=7.8, color=C_MEAS, ha="center", va="center")
    bx.text(-0.15, 1.5, L("1 行 = 1 回の実験の水路(幅 1 セル)", "one row = the flume of one test (one cell wide)"), fontsize=7.8, color=C_MEAS,
            ha="center", va="center")
    bx.set_xlim(x0, x2)
    bx.set_ylim(ny, 0)
    bx.set_yticks([])
    for s in ("top", "right", "left"):
        bx.spines[s].set_visible(False)
    bx.set_xlabel(L("集積の上流端からの距離 (m)", "distance from the upstream face of the jam (m)"))
    bx.set_title(L("(b) 平面: 1 つの計算に並べた 7 回の実験(縦は行の番号。茶色 = 流木を置くセル)",
                   "(b) Plan: seven tests side by side in one calculation (vertical axis: rows of cells; brown: cells that hold the wood)"),
                 loc="left", fontsize=8.8)
    if n != nup + round(t["LA"] / f["dx"]) + round(f["down"] / f["dx"]):
        sys.exit("plot_results.py: unexpected size of the grid of A08")
    fig.tight_layout(h_pad=1.2)
    savefig(fig, "setup.svg")


def scatter(ax, tests, y, color, large_too=True):
    for size, m, ms in (("small", "o", 3.2), ("large", "s", 3.4)):
        k = np.array([t["size"] == size for t in tests])
        if k.any() and (large_too or size == "small"):
            x = np.array([t["dh"] / t["h0"] for t in tests])[k]
            ax.plot(x, y[k], ls="", marker=m, ms=ms, mfc=color, mec="white", mew=0.25, alpha=0.85)


def fig_scatter():
    panels = [("def", L("(a) 既定の係数(C_D = 1.0、φ = 0.3)", "(a) Defaults (C_D = 1.0, φ = 0.3)")),
              ("fit", L("(b) C_D = 1.7、φ = 1/a", "(b) C_D = 1.7, φ = 1/a")),
              ("fine", L("(c) C_D = 1.7(1 + 35 FM)、φ = 1/a", "(c) C_D = 1.7(1 + 35 FM), φ = 1/a"))]
    fig, axes = plt.subplots(1, 3, figsize=(10.0, 3.95), sharex=True, sharey=True)
    lim = np.array([0.07, 6.0])
    for ax, (name, title) in zip(axes, panels):
        style(ax)
        ax.fill_between(lim, 0.7 * lim, 1.3 * lim, color="#ececec", lw=0, zorder=0.5)
        ax.plot(lim, lim, color=C_EDGE, lw=0.9)
        for g, c in ((LOGS, C_LOG), (FINE, C_FINE[1])):
            use = "fit" if name == "fine" and g is LOGS else name         # 丸太だけは FM = 0 なので (b) と同じ
            scatter(ax, g, rise(use, g) / np.array([t["h0"] for t in g]), c)
            r = rise(use, g) / measured(g)
            ax.text(0.97, 0.115 if g is LOGS else 0.045, L("丸太だけ: 中央値 ", "logs only: median ") + f"{np.median(r):.2f}" if g is LOGS
                    else L("枝葉入り: 中央値 ", "with branches: median ") + f"{np.median(r):.2f}", transform=ax.transAxes, ha="right", fontsize=7.8, color=C_MEAS)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(*lim)
        ax.set_ylim(*lim)
        ticks = [0.1, 0.2, 0.5, 1, 2, 5]
        for a in (ax.xaxis, ax.yaxis):
            a.set_major_locator(matplotlib.ticker.FixedLocator(ticks))
            a.set_major_formatter(matplotlib.ticker.FixedFormatter([f"{v:g}" for v in ticks]))
            a.set_minor_formatter(NullFormatter())
            a.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.set_aspect("equal")
        ax.set_xlabel(L("実測の堰上げ Δh/h₀", "measured rise Δh/h₀"))
        ax.set_title(title, loc="left", fontsize=8.8)
    axes[0].set_ylabel(L("計算の堰上げ Δh/h₀", "calculated rise Δh/h₀"))
    h = [plt.Line2D([], [], ls="", marker="o", ms=5, mfc=C_LOG, mec="white", label=L("丸太だけ(1/30)", "logs only (1/30)")),
         plt.Line2D([], [], ls="", marker="s", ms=5, mfc=C_LOG, mec="white", label=L("丸太だけ(1/6)", "logs only (1/6)")),
         plt.Line2D([], [], ls="", marker="o", ms=5, mfc=C_FINE[1], mec="white", label=L("枝葉入り(1/30)", "with branches and leaves (1/30)")),
         plt.Line2D([], [], ls="", marker="s", ms=5, mfc=C_FINE[1], mec="white", label=L("枝葉入り(1/6)", "with branches and leaves (1/6)")),
         plt.Line2D([], [], color=C_EDGE, lw=0.9, label=L("計算 = 実測", "calculated = measured")),
         Rectangle((0, 0), 1, 1, fc="#ececec", ec="none", label="±30 %")]
    fig.tight_layout(w_pad=1.0, rect=(0, 0.075, 1, 1))
    fig.legend(handles=h, loc="lower center", ncol=6, fontsize=7.8, frameon=False)
    savefig(fig, "scatter.svg")


def series_curve(name, series, key="F0", h0=0.1):
    """系列の計算の (横軸、Δh/h0)。1/30 の水路は h0 の同じ実験だけ"""
    ts = [t for t in TESTS if t["series"] == series and (h0 is None or abs(t["h0"] - h0) < 1e-3)]
    ts.sort(key=lambda t: t[key])
    return np.array([t[key] for t in ts]), rise(name, ts) / np.array([t["h0"] for t in ts])


def fig_logs():
    panels = [(("A07", "A08", "A44"), "A08", L("(a) 詰まった集積(d = 7 mm、a = 2.50)", "(a) Dense (d = 7 mm, a = 2.50)")),
              (("A11", "A51"), "A11", L("(b) 緩い集積(d = 7 mm、a = 4.27)", "(b) Loose (d = 7 mm, a = 4.27)")),
              (("A39",), "A39", L("(c) 細い丸太(d = 2.3 mm、a = 3.80)", "(c) Thin logs (d = 2.3 mm, a = 3.80)")),
              (("A26",), "A26", L("(d) 太い丸太(d = 15 mm、a = 3.26)", "(d) Thick logs (d = 15 mm, a = 3.26)"))]
    fig, axes = plt.subplots(1, 4, figsize=(10.4, 3.3), sharey=True)
    for ax, (series, ref, title) in zip(axes, panels):
        style(ax)
        for name, ls in (("def", (0, (4, 2))), ("fit", "-")):
            ax.plot(*series_curve(name, ref), color=C_LOG, lw=2, ls=ls)
        for s, m, fc in zip(series, "osD", (C_MEAS, "white", "#9a9a9a")):
            ts = [t for t in TESTS if t["series"] == s and abs(t["h0"] - 0.1) < 1e-3]
            ax.plot([t["F0"] for t in ts], [t["dh"] / t["h0"] for t in ts], ls="", marker=m, ms=5, mfc=fc, mec=C_MEAS, mew=0.9, label=s, zorder=5)
        ax.legend(loc="upper left", fontsize=7.6, frameon=False, title=L("計測", "measured"), title_fontsize=7.6, handletextpad=0.2)
        ax.set_xlim(0, 1.5)
        ax.set_xticks([0, 0.5, 1.0, 1.5], ["0", "0.5", "1.0", "1.5"])
        ax.set_ylim(0, 4.5)
        ax.set_xlabel(L("フルード数 F₀", "Froude number F₀"))
        ax.set_title(title, loc="left", fontsize=8.4)
    axes[0].set_ylabel(L("堰上げ Δh/h₀", "rise Δh/h₀"))
    h = [plt.Line2D([], [], color=C_LOG, lw=2, ls=(0, (4, 2)), label=L("計算: 既定の係数(C_D = 1.0、φ = 0.3)", "calculated: defaults (C_D = 1.0, φ = 0.3)")),
         plt.Line2D([], [], color=C_LOG, lw=2, label=L("計算: C_D = 1.7、φ = 1/a", "calculated: C_D = 1.7, φ = 1/a"))]
    fig.tight_layout(w_pad=1.6, rect=(0, 0.08, 1, 1))
    fig.legend(handles=h, loc="lower center", ncol=2, fontsize=8, frameon=False)
    savefig(fig, "logs.svg")


def fig_profile():
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.5), sharey=True)
    for ax, k, title in zip(axes, ("A08.3", "A51.5"), ("(a) ", "(b) ")):
        t = BY[k]
        style(ax)
        ax.axvspan(0.0, t["LA"], color="#eadfd3", lw=0, zorder=0.5)
        ax.text(0.5 * t["LA"], 0.418, L("集積", "jam"), ha="center", va="top", fontsize=8, color=C_NOTE)
        for name, ls, lab in (("phi", (0, (4, 2)), L("計算(C_D = 1.0)", "calculated (C_D = 1.0)")), ("fit", "-", L("計算(C_D = 1.7)", "calculated (C_D = 1.7)"))):
            r = lanes(name)[k]
            ax.plot(r.x, r.prof, color=C_LOG, lw=2, ls=ls, label=lab)
        for x, v, name in ((-0.05, t["h0"] + t["dh"], "h"), (t["LA"], t["hj"], "hj"), (0.33, t["h0"], "h₀")):
            ax.plot(x, v, marker="o", ms=6, color=C_MEAS, ls="", zorder=6, clip_on=False, label=L("計測", "measured") if name == "h" else None)
            ax.annotate(name, (x, v), (5, 6), textcoords="offset points", fontsize=8.6, color=C_MEAS)
        ax.set_xlim(-0.2, 0.36)
        ax.set_ylim(0, 0.43)
        ax.set_xlabel(L("集積の上流端からの距離 (m)", "distance from the upstream face of the jam (m)"))
        ax.set_title(title + L(f"実験 {k}(a = {t['a']:.2f}、F₀ = {t['F0']:.2f})", f"Test {k} (a = {t['a']:.2f}, F₀ = {t['F0']:.2f})"), loc="left", fontsize=8.8)
    axes[0].set_ylabel(L("水深 (m)", "depth (m)"))
    axes[1].legend(loc="upper right", fontsize=8, frameon=False)
    fig.tight_layout(w_pad=1.5)
    savefig(fig, "profile.svg")


def fig_fine():
    fig, (ax, bx, cx) = plt.subplots(1, 3, figsize=(10.4, 3.7), width_ratios=(1.0, 1.0, 1.15))
    small = [("A47", C_LOG), ("A49", C_FINE[0]), ("A48", C_FINE[1]), ("A50", C_FINE[2])]
    large = [("B04", C_LOG), ("B09", C_FINE[0]), ("B10", C_FINE[1]), ("B07", C_FINE[2]), ("B12", C_FINE[3])]
    for a, group, key, h0, unit, title in (
            (ax, small, "F0", 0.1, L("フルード数 F₀", "Froude number F₀"), L("(a) 1/30: d = 7 mm、a = 3.30", "(a) 1/30: d = 7 mm, a = 3.30")),
            (bx, large, "h0", None, L("集積を入れる前の水深 h₀ (m)", "depth before the wood was added h₀ (m)"),
             L("(b) 1/6: d = 35 mm、a = 3.08", "(b) 1/6: d = 35 mm, a = 3.08"))):
        style(a)
        for s, c in group:
            ts = [t for t in TESTS if t["series"] == s and (h0 is None or abs(t["h0"] - h0) < 1e-3)]
            fm = ts[0]["FM"]
            a.plot([t[key] for t in ts], [t["dh"] / t["h0"] for t in ts], ls="", marker="o" if a is ax else "s", ms=5, mfc=c, mec=C_MEAS, mew=0.5, zorder=5)
            x, y = series_curve("fine" if fm else "fit", s, key, h0)
            a.plot(x, y, color=c, lw=2, label=L("丸太だけ", "logs only") if not fm else f"FM = {100 * fm:.1f} %")
        a.set_xlabel(unit)
        a.set_ylabel(L("堰上げ Δh/h₀", "rise Δh/h₀"))
        a.set_title(title, loc="left", fontsize=8.8)
        a.legend(loc="upper left", fontsize=7.4, frameon=False, handlelength=1.6)
    ax.set_xlim(0, 1.2)
    ax.set_ylim(0, 4.6)
    bx.set_xlim(0.15, 0.47)
    bx.set_ylim(0, 3.1)
    # (c) 実測に合う C_D
    style(cx)
    for size, m, ms in (("small", "o", 3.4), ("large", "s", 3.6)):
        ts = [t for t in FINE if t["size"] == size]
        cx.plot([100 * t["FM"] for t in ts], [fitted_cd(t) for t in ts], ls="", marker=m, ms=ms, mfc=C_FINE[1], mec="white", mew=0.3, alpha=0.8,
                label=L("枝葉入り(1/30)", "with branches (1/30)") if size == "small" else L("枝葉入り(1/6)", "with branches (1/6)"))
    c = np.percentile([fitted_cd(t) for t in LOGS], [10, 50, 90])
    cx.plot([0, 0], [c[0], c[2]], color=C_LOG, lw=2.4, solid_capstyle="round", clip_on=False)
    cx.plot(0, c[1], marker="D", ms=5.5, color=C_LOG, mec="white", mew=0.6, ls="", clip_on=False, zorder=6,
            label=L("丸太だけ(中央値と 10〜90 %)", "logs only (median, 10-90 %)"))
    x = np.linspace(0, 18, 50)
    cx.plot(x, 1.7 * (1 + 0.35 * x), color=C_MEAS, lw=1.6, label="C_D = 1.7(1 + 35 FM)")
    cx.axhline(1.0, color=C_NOTE, lw=1.2, ls=(0, (4, 2)), label=L("既定の C_D = 1.0", "default C_D = 1.0"))
    cx.set_xlim(-0.6, 18)
    cx.set_ylim(0, 19)
    cx.set_xlabel(L("枝葉の割合 FM (%)", "share of branches and leaves FM (%)"))
    cx.set_ylabel(L("実測に合う C_D", "C_D that reproduces the measurement"))
    cx.set_title(L("(c) 実測に合う抗力係数(φ = 1/a)", "(c) Drag coefficient that fits each test (φ = 1/a)"), loc="left", fontsize=8.8)
    cx.legend(loc="upper left", fontsize=7.4, frameon=False)
    fig.tight_layout(w_pad=1.2)
    savefig(fig, "fine.svg")


def fig_natural():
    panels = [(("NB7", "NB1"), L("(a) 丸太だけ、F₀ = 0.3", "(a) Logs only, F₀ = 0.3")), (("NB8",), L("(b) 丸太だけ、F₀ = 0.6", "(b) Logs only, F₀ = 0.6")),
              (("NB9",), L("(c) 丸太だけ、F₀ = 1.4", "(c) Logs only, F₀ = 1.4")),
              (("NB10", "NB5"), L("(d) 枝葉入り、F₀ = 0.6 と 0.3", "(d) With branches, F₀ = 0.6 and 0.3"))]
    r = lanes("nat")
    fig, axes = plt.subplots(1, 4, figsize=(10.4, 3.3), sharey=True)
    for ax, (series, title) in zip(axes, panels):
        style(ax)
        for s in series:
            ts = [t for t in NATURAL if t["series"] == s]
            c, lw = C_FINE[1] if ts[0]["FM"] else C_LOG, 2.0 if s == series[0] else 1.1
            line = [t for t in NATURAL if t["series"] == "NB1"] if s == "NB5" else ts       # 既定の計算は枝葉の割合によらない(NB1 と同じ流れ)
            x = [0.0] + [t["vol"] / t["h0"] ** 2 for t in line]
            ax.plot(x, [0.0] + [r[t["test"]].h / t["h0"] - 1.0 for t in line], color=c, lw=lw, ls=(0, (4, 2)))
            box = [volume_depth(dict(t, FM=ts[0]["FM"]), mi.CD1 * (1.0 + mi.K_FM * ts[0]["FM"]), 1.0 / t["a"]) / t["h0"] - 1.0 for t in line]
            ax.plot(x, [0.0] + box, color=c, lw=lw)
            label = ("1/30" if ts[0]["size"] == "small" else "1/6") + (f", FM = {100 * ts[0]['FM']:.0f} %" if ts[0]["FM"] else "")
            ax.plot([t["vol"] / t["h0"] ** 2 for t in ts], [t["dh"] / t["h0"] for t in ts], ls="", marker="o" if ts[0]["size"] == "small" else "s", ms=5,
                    mfc=C_MEAS if s == series[0] else "white", mec=C_MEAS, mew=0.9, label=label, zorder=5)
        ax.legend(loc="upper left", fontsize=7.6, frameon=False, title=L("計測", "measured"), title_fontsize=7.6, handletextpad=0.2)
        if len(series) > 1:
            ax.text(0.97, 0.945, L("細い線: 1/6", "thin lines: 1/6"), transform=ax.transAxes, ha="right", va="center", fontsize=7.6, color=C_NOTE)
        ax.set_xlim(0, 1.6)
        ax.set_ylim(0, 4.5)
        ax.set_xlabel(L("流木の量 Vs/(B h₀²)", "volume of wood Vs/(B h₀²)"))
        ax.set_title(title, loc="left", fontsize=8.4)
    axes[0].set_ylabel(L("堰上げ Δh/h₀", "rise Δh/h₀"))
    h = [plt.Line2D([], [], color=C_EDGE, lw=2, ls=(0, (4, 2)), label=L("計算: 既定の係数(C_D = 1.0、φ = 0.3)", "calculated: defaults (C_D = 1.0, φ = 0.3)")),
         plt.Line2D([], [], color=C_EDGE, lw=2, label=L("式: 箱形の集積に合わせた係数(C_D = 1.7(1 + 35 FM)、φ = 1/a)",
                                                       "formula: coefficients fitted to box-shaped jams (C_D = 1.7(1 + 35 FM), φ = 1/a)"))]
    fig.tight_layout(w_pad=1.6, rect=(0, 0.08, 1, 1))
    fig.legend(handles=h, loc="lower center", ncol=2, fontsize=8, frameon=False)
    savefig(fig, "natural.svg")


def main():
    table_checks()
    table_sets()
    table_cd()
    table_fine()
    table_exit()
    table_repeat()
    table_grid()
    table_river()
    table_natural()
    if not all(lanes(n) for n in (*NAMES, "nat")):
        print("\nfigures are drawn after all the sets of runs are finished (make run)")
        return
    fig_setup()
    fig_scatter()
    fig_logs()
    fig_profile()
    fig_fine()
    fig_natural()


if __name__ == "__main__":
    main()
