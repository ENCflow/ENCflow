#!/usr/bin/env python3
"""canal_tracer: 計算と計測の比べ(図と数表)

  python3 plot_results.py          日本語の図(figs/)
  python3 plot_results.py en       英語の図(en/figs/)
  python3 plot_results.py tables   数表(標準出力。約 2 分。英語版の README の表はこれを写したもの、日本語の README の
                                   表はその訳)

  setup.svg    縦断(水面と川底)と、6 断面の深さ・水深平均の流速の分布(計測と計算)
  curves.svg   試験 8・9 の 5 つの断面の、水路の中央の濃度の時間変化
  decay.svg    ピークの濃度と通過時間の、距離による変化
  grid.svg     感度: 格子の幅・混合係数・輸送のスキーム・運動量の移流項・岸のセルの粗度によるピークの濃度の違い
  disp.svg     水深方向の流速差による分散の有無: いちばん細かい格子の濃度の時間変化と、3 通りの格子のピークの濃度
               (破線は、物質を水の計算の流量のまま運んだとき)
  bank.svg     左岸から入ったときの、ピークの濃度の横断の分布
  cloud.webp   上から見た濃度の分布(線で入れたときと、左岸から入ったとき)

量の定義(数表と README):
  濃度       流した量 1 kg あたりの濃度 (µg/L)。計測は放射能の濃度で、断面を通った量も試験の中で 0.8〜1.5 倍にばらつくので、
             どの曲線も「濃度の時間積分 × 流量」が 1 kg になるように直す(計算の曲線にも同じことをする)
  時刻       投入の始まりから測る
  到達       ピークの 1/10 の濃度に初めて達する時刻
  通過時間   ピークの 1/10 を超えている時間
  補助の解   streamtube.py。計測の流速の分布を使い、横断の混合 0.24 h u* のまま、水深方向の流速差による分散を
             入れたもの(5.93 h u*)と入れないもの
  格子の計算の実際の混合
             補助の解を ENCflow の流速の分布と流量で解いたときに、2.7 km 先までの断面のピークの濃度と通過時間が ENCflow の
             値に最も近くなる、横断の混合係数と流れの方向の分散係数。入力の混合係数に、格子の数値拡散の分が加わる。合わせた
             後も、ピークか通過時間のどれかが 2 割を超えてずれるケースは、値を載せない(表では -)
  経験式     Jobson (1996) の自然の川の式。単位ピーク濃度 857 T^-0.760 (1/s。T はピークの到達時刻 (h)。流量が年平均のとき)
終わった計算の結果だけを扱う(H9999 がないものは表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_init as mi  # noqa: E402
import streamtube as st  # noqa: E402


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


# 色: 計測 = 黒、計算 = 青(格子の幅は青の濃淡。細かいほうが濃い)、水深方向の流速差による分散を入れたもの = 橙、補助の解の
# 分散なし = 緑、混合係数・輸送のスキーム・岸のセルの粗度 = 紫・灰
C_MEAS, C_NOTE, C_GRID = "#191919", "#666666", "#e4e4e4"
C_CALC, C_SHEAR, C_NOSHEAR, C_OTHER = "#257de0", "#f47230", "#00b894", "#6a4ce2"
C_FINE = {"coarse": "#84b9f3", "base": "#257de0", "fine": "#0f4a96"}
BLUES = LinearSegmentedColormap.from_list("blues", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])

KM = 1000.0 / mi.FT                          # 1 km (ft)
CLOUD_MIN = (10, 30, 60, 120)                # 濃度の分布の図の時刻 (投入の始まりから。分)
HOLDS = (60.0, 300.0, 600.0, 1800.0)         # 流入の長さの表 (s)
NEAR = [x for x in mi.SECTIONS[8] if x <= 9000]                    # 短い区間の断面 (ft)
CHANGE = {"t8": "base, to 5.5 km", "flat": "uniform roughness, to 5.5 km", "short": "base, to 2.7 km",
          "mix0": "no mixing across", "mix06": "mixing across 0.6 h u*", "upwind": "first-order upwind transport",
          "noadv": "no momentum advection", "dx2": "cells of 2 m along the flow", "dx8": "cells of 8 m along the flow",
          "dy1": "cells of 1 m across", "dy4": "cells of 4 m across", "fine": "cells of 2 m along and 1 m across"}
# 分散の有無の組: (分散なし, 分散あり, 格子の幅 流れの方向 × 横断)
PAIRS = (("t8_nodisp", "t8", "4 × 2 m"), ("dy1_nodisp", "dy1", "4 × 1 m"), ("fine_nodisp", "fine", "2 × 1 m"))
FLUX = ("t8_nodisp_flux0", "t8_flux0", "4 × 2 m, f_scalar_flux = 0")       # 物質を、水の計算の流量のまま運ぶ組


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def grid(ax):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)


# ---------------------------------------------------------------- 曲線と指標
def unit(t, c, test):
    """濃度の時間積分 × 流量が 1 kg になるように直した濃度 (µg/L)"""
    return c / np.trapezoid(c, t) / mi.DISCHARGE[test] * 1.0e6


def metrics(t, c):
    """ピークの濃度・その時刻・半値幅・到達(ピークの 1/10)・通過時間(ピークの 1/10 を超える時間)"""
    k = int(np.argmax(c))

    def cross(level, up):
        for i in (range(k, 0, -1) if up else range(k, len(c) - 1)):
            a, b = (i - 1, i) if up else (i, i + 1)
            if (c[a] - level) * (c[b] - level) <= 0 and c[a] != c[b]:
                return t[a] + (level - c[a]) / (c[b] - c[a]) * (t[b] - t[a])
        return np.nan

    first, last = cross(c[k] / 10, True), cross(c[k] / 10, False)
    return {"peak": float(c[k]), "t_peak": float(t[k]), "half": float(cross(c[k] / 2, False) - cross(c[k] / 2, True)),
            "arrival": float(first), "passage": float(last - first)}


def measured(test):
    """{断面 ft: (投入の始まりからの時刻 s, 1 kg あたりの濃度 µg/L)}"""
    start = {8: 11 * 60 + 1.0, 9: 9 * 60 + 6.0}[test]
    rows, out = [q for q in mi.read_table("concentration.csv") if q["test"] == str(test)], {}
    for x in mi.SECTIONS[test]:
        s = [q for q in rows if float(q["x_ft"]) == x]
        t = np.array([int(q["clock"].split(":")[0]) * 60 + float(q["clock"].split(":")[1]) - start for q in s]) * 60.0
        out[x] = (t, unit(t, np.array([float(q["c_uCi_ft3"]) for q in s]), test))
    return out


CACHE = {}


def rdir(case):
    return os.path.join(HERE, "result_" + case)


def finished(case):
    return os.path.isfile(os.path.join(rdir(case), "H9999.bil"))


def table_file(case, kind, n):
    name = os.path.join(rdir(case), "probes" if kind == "probe" else "fluxes", f"{kind}{n:04d}.csv")
    return np.loadtxt(name, comments="#", delimiter=",")


def discharge(case):
    """投入から計算の終わりまでの流量の平均 (m3/s。断面 1)"""
    a = table_file(case, "flux", 1)
    return a[a[:, 1] * 60.0 >= mi.SPINUP[mi.ALL[case]["reach"]], 2].mean()


def computed(case):
    """{断面 ft: (投入の始まりからの時刻 s, 水路の中央の 1 kg あたりの濃度 µg/L)}"""
    if case not in CACHE:
        opt = mi.ALL[case]
        out = {}
        for n, x in enumerate(mi.probe_cells(opt)[1]):
            a, b = (table_file(case, "probe", 2 * n + k) for k in (1, 2))
            t = a[:, 1] * 60.0 - mi.SPINUP[opt["reach"]]
            s = t >= 0
            if x in mi.SECTIONS[opt["test"]]:
                out[x] = (t[s], unit(t[s], (a[s, -2] + b[s, -2]) / 2, opt["test"]))
        CACHE[case] = out
    return CACHE[case]


def auxiliary(test, shear):
    """補助の解(streamtube.py)。形は computed と同じ"""
    key = (test, shear)
    if key not in CACHE:
        t, cs = st.curves(test, mi.MIX, shear, mi.SECTIONS[test])
        CACHE[key] = {x: (t, unit(t, c, test)) for x, c in zip(mi.SECTIONS[test], cs)}
    return CACHE[key]


def grid_flow(case):
    """ENCflow の 6 断面の (水深, 流速, 幅)。補助の解に渡す形(どの断面も、その計算の流量にそろえる。区間の先の断面は、
    最後の断面で代える)"""
    opt, flow = mi.ALL[case], []
    for n in range(6):
        if mi.survey()[n][0] <= opt["reach"] * mi.FT + 1.0:
            _, h, u = profile(case, n)
            k, w = np.arange(st.NX) * len(h) // st.NX, len(h) * opt["dy"]
            v = (h[k], u[k] * discharge(case) / (u[k] * h[k]).sum() / (w / st.NX), w)
        flow.append(v)
    return flow


LEAST = 0.02                           # 横断の混合係数 / (h u*) を探す範囲の下限


def grid_mixing(case):
    """格子の計算の実際の混合(冒頭の「量の定義」)。(横断の混合係数 / (h u*), 流れの方向の分散係数 m2/s, 合わせた後の
    ピークの濃度と通過時間の、補助の解と ENCflow の比の並び)"""
    opt, flow = mi.ALL[case], grid_flow(case)
    xs, hu = [x for x in mi.SECTIONS[opt["test"]] if x <= 9000], st.mean_flow(opt["test"])[1]

    def logs(cs):
        return np.log([metrics(*c)[key] for c in cs for key in ("peak", "passage")])

    def trial(p):
        t, cs = st.curves(opt["test"], np.exp(p[0]), np.exp(p[1]) / hu, xs, flow=flow)
        return logs([(t, unit(t, c, opt["test"])) for c in cs])

    goal, best = logs([computed(case)[x] for x in xs]), None
    given = opt["mix"], (st.ELDER if opt["disp"] else opt["mix"]) * hu
    for p in np.log([[max(given[0], 0.05), given[1]], [1.0, max(given[1], 0.15)]]):    # 入力の値と、横断の混合が強い値から始める
        for _ in range(8):                                          # ガウス・ニュートン法(係数の対数について)
            r = trial(p)
            jac = np.array([(trial(p + d) - r) / 0.15 for d in np.eye(2) * 0.15]).T
            dp = np.clip(np.linalg.lstsq(jac, goal - r, rcond=None)[0], -0.8, 0.8)
            p = np.maximum(p + dp, np.log([LEAST, 0.004]))
            if np.abs(dp).max() < 0.03:
                break
        miss = trial(p) - goal
        if best is None or np.abs(miss).max() < np.abs(best[1]).max():
            best = p, miss
        if np.abs(miss).max() < 0.06:                               # どの値も 6 % 以内に合えば、入力に近いほうの組を採る
            break
    return float(np.exp(best[0][0])), float(np.exp(best[0][1])), np.exp(best[1])


def shown(mix):
    """表に書く (横断の混合, 流れの方向の混合)。補助の解が ENCflow の値と 2 割を超えてずれるときは、値を載せない"""
    across, along, ratio = mix
    if max(ratio.max(), 1.0 / ratio.min()) > 1.2:
        return ["-", "-"]
    return [f"{across:.2f}" if across > 1.01 * LEAST else f"< {LEAST:.2f}", f"{along:.2f}"]


def bank_peaks():
    """左岸から入れた 1 kg の、断面ごとのピークの濃度の横断の分布 (µg/L)。
    {断面 ft: (セル中心の左岸からの距離/幅, ENCflow, 補助の解の位置, 補助の解)}。補助の解は水深方向の流速差の分散を含む"""
    opt, out = mi.ALL["bank"], {}
    pts, secs = mi.probe_cells(opt)
    y = np.linspace(0.0, 1.0, 41)
    t, cs = st.curves(8, mi.MIX, st.ELDER, mi.SECTIONS[8], across=y, bank=opt["dy"])
    for x, c in zip(mi.SECTIONS[8], cs):
        n = [k + 1 for k, q in enumerate(pts) if k >= 2 * len(secs) and q[0] == x]
        pk = np.array([table_file("bank", "probe", k)[:, -2].max() for k in n])
        out[x] = ((np.arange(len(n)) + 0.5) / len(n), pk * 1e3 / (mi.MASS / 1e3), y, c.max(axis=0) * 1e6)
    return out


def jobson(test, t_peak):
    """Jobson (1996) の自然の川の式のピーク (µg/L。1 kg あたり)。流量は年平均とみなす。単位ピーク濃度 (1/s) は
    濃度 × 流量 ÷ 流した量の 1e6 倍なので、流量 (m3/s) で割ると 1 kg あたりの µg/L になる"""
    return 857.0 * (t_peak / 3600.0) ** -0.760 / mi.DISCHARGE[test]


def field(case, var, k=None):
    """分布(行 0 が左岸)。k = None なら終わりの分布"""
    nx, ny, _ = mi.geometry(mi.ALL[case])
    if k is None:
        k = max(int(f[1:5]) for f in os.listdir(rdir(case)) if f.startswith(var) and f[1:5].isdigit() and int(f[1:5]) < 9000)
    return np.fromfile(os.path.join(rdir(case), f"{var}{k:04d}.bil"), dtype=np.float32).reshape(ny, nx).astype(float)


def profile(case, n):
    """計測した断面 n(0〜5)の、計算の (セル中心の左岸からの距離/幅, 水深, 流速)"""
    opt = mi.ALL[case]
    _, _, xc = mi.geometry(opt)
    i = int(np.argmin(np.abs(xc - mi.survey()[n][0])))
    wet = mi.channel(opt)[1]
    s = wet[:, i]
    return (np.arange(s.sum()) + 0.5) / s.sum(), field(case, "H")[s, i], field(case, "u")[s, i]


def bank_ratio(h, u):
    """岸のそば(両岸の、幅の 1 割ずつ)の流速と、断面の平均の流速の比。h・u は水路を横断に等分した水深と流速の並び"""
    k, n = np.arange(st.NX) * len(h) // st.NX, st.NX // 10           # 計算のセルも NX 等分にそろえる
    a, q = h[k], (h * u)[k]
    s = np.r_[0:n, st.NX - n:st.NX]
    return float(q[s].sum() / a[s].sum() / (q.sum() / a.sum()))


# ---------------------------------------------------------------- 数表
def show(title, head, rows):
    """数表を Markdown の表の形で出す(英語版の README の表と同じ)"""
    print(f"\n{title}\n\n| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(r) + " |")


def flow_rows():
    """断面ごとの、水面の落差・断面の平均の流速・中央の流速・岸のそばの流速と平均の比(計測 / 計算)"""
    z = np.loadtxt(os.path.join(HERE, mi.input_dir(mi.BASE), "z.txt"))
    h, xc = field("t8", "H"), mi.geometry(mi.BASE)[2]
    level = np.nanmean(np.where(h > 0.05, z + h, np.nan), axis=0)
    zero = level[int(np.argmin(np.abs(xc)))]
    mid = lambda v: float(np.mean(v[int(len(v) * 0.4):int(np.ceil(len(v) * 0.6))]))  # noqa: E731
    for n, (x, _, fall, _, _) in enumerate(mi.survey()):
        (hm, um, _), (_, hc, uc) = st.sections(8)[n], profile("t8", n)
        yield [f"{n + 1}", f"{x / 1000:.2f}", f"{fall:.3f} / {zero - level[int(np.argmin(np.abs(xc - x)))]:.3f}",
               f"{(hm * um).sum() / hm.sum():.2f} / {(hc * uc).sum() / hc.sum():.2f}", f"{mid(um):.2f} / {mid(uc):.2f}",
               f"{bank_ratio(hm, um):.2f} / {bank_ratio(hc, uc):.2f}"]


def tables():
    tests = [test for test in (8, 9) if finished(f"t{test}")]
    q = {test: discharge(f"t{test}") for test in tests}
    if 8 in q:
        show("Table 1  Flow of test 8 (measured / computed)",
             ["Section", "Distance (km)", "Fall of the water surface (m)", "Mean velocity (m/s)", "Velocity at the centre (m/s)",
              "Velocity near the banks / mean velocity"], flow_rows())
        print("\nDischarge (m3/s), measured / computed: " + ", ".join(f"test {t} {mi.DISCHARGE[t]:.2f} / {v:.2f}" for t, v in q.items()))
        for num, cases in ((6, ("t8", "flat")), (4, ("short", "noadv"))):
            near = [("measured", [v[:2] for v in st.sections(8)[:num]])]
            near += [(c, [profile(c, n)[1:] for n in range(num)]) for c in cases if finished(c)]
            print(f"Velocity near the banks / mean velocity, mean of sections 1-{num}: "
                  + ", ".join(f"{name} {np.mean([bank_ratio(*v) for v in s]):.2f}" for name, s in near))
    sets = {test: [measured(test), computed(f"t{test}"), auxiliary(test, 0.0), auxiliary(test, st.ELDER)] for test in tests}
    val = {(test, x): [metrics(*c[x]) for c in v] for test, v in sets.items() for x in mi.SECTIONS[test]}

    def cells(m, key, form, scale=1.0):
        """計測の値と、ほかの値(計測との比)"""
        return [format(m[0][key] * scale, form)] + [f"{r[key] * scale:{form}} ({r[key] / m[0][key]:.2f})" for r in m[1:]]

    first = lambda k: [f"{k[0]}", f"{k[1] / KM:.2f}"]  # noqa: E731
    names = ["Measured", "ENCflow", "Auxiliary solution, without dispersion", "Auxiliary solution, with dispersion"]
    show("Table 2  Arrival and time of the peak (min from the start of the release; ratio to the measurement in parentheses)",
         ["Test", "Distance (km)", "Arrival, measured", "Arrival, ENCflow", "Peak, measured", "Peak, ENCflow"],
         [first(k) + cells(m[:2], "arrival", ".1f", 1 / 60) + cells(m[:2], "t_peak", ".1f", 1 / 60) for k, m in val.items()])
    show("Table 3  Peak concentration per kilogram released (ug/L; ratio to the measurement in parentheses)",
         ["Test", "Distance (km)"] + names, [first(k) + cells(m, "peak", ".0f") for k, m in val.items()])
    show("Table 4  Passage time (min; ratio to the measurement in parentheses)",
         ["Test", "Distance (km)"] + names, [first(k) + cells(m, "passage", ".1f", 1 / 60) for k, m in val.items()])
    print("\nPeak by the empirical relation of Jobson (1996), ratio to the measurement: " + ", ".join(
        f"test {t} {x / KM:.2f} km {jobson(t, m[0]['t_peak']) / m[0]['peak']:.2f}" for (t, x), m in val.items()))
    done, mixing = (["t8"] if 8 in q else []) + [k for k in mi.SENS if finished(k) and mi.SENS[k]["disp"] and mi.SENS[k]["flux"]], {}
    pairs = [p for p in PAIRS + (FLUX,) if finished(p[0]) and finished(p[1])]
    for k in done + [k for p in pairs for k in p[:2] if k not in done]:
        mixing[k] = grid_mixing(k)
        print(f"{k}: the auxiliary solution with the fitted mixing gives {mixing[k][2].min():.2f}-{mixing[k][2].max():.2f} times the "
              "peaks and passage times of ENCflow", file=sys.stderr)
    ref, hu = {x: metrics(*c) for x, c in measured(8).items()}, st.mean_flow(8)[1]
    if 8 in q:
        (across, along, _), rows = mixing["t8"], []
        for name, mix, d, flow in (("measured", mi.MIX, st.ELDER * hu, None), ("ENCflow", mi.MIX, st.ELDER * hu, grid_flow("t8")),
                                   ("ENCflow", mi.MIX, along, grid_flow("t8")), ("ENCflow", across, along, grid_flow("t8"))):
            t, cs = st.curves(8, mix, d / hu, mi.SECTIONS[8], flow=flow)
            rows.append([name, f"{mix:.2f}", f"{d:.2f}"] + [f"{metrics(t, unit(t, c, 8))['peak'] / ref[x]['peak']:.2f}"
                                                          for x, c in zip(ref, cs)])
        rows.append(["ENCflow itself", "-", "-"] + [f"{val[8, x][1]['peak'] / ref[x]['peak']:.2f}" for x in ref])
        show("Table 5  From the measured flow and mixing to those of ENCflow: peak of the auxiliary solution / measured peak (test 8)",
             ["Velocity distribution", "Mixing across / (h u*)", "Dispersion along (m2/s)"] + [f"{x / KM:.2f} km" for x in ref], rows)
    if finished("bank") and 8 in q:
        rows = []
        for x, (_, pk, _, pa) in bank_peaks().items():
            c = len(pk) // 2
            rows.append([f"{x / KM:.2f}", f"{pk[0]:.0f} / {pa[0]:.0f}", f"{(pk[c - 1] + pk[c]) / 2:.0f} / {pa[20]:.0f}",
                         f"{pk[-1]:.0f} / {pa[-1]:.0f}", f"{val[8, x][1]['peak']:.0f} / {val[8, x][3]['peak']:.0f}"])
        show("Table 6  Release at the left bank: peak concentration per kilogram released (ug/L; ENCflow / auxiliary solution with "
             "dispersion)", ["Distance (km)", "Left bank", "Centre", "Right bank", "Centre, release on the line"], rows)
    if done:
        rows = []
        for k in done:
            m = {x: metrics(*v) for x, v in computed(k).items()}
            rows.append([k, CHANGE[k], f"{discharge(k):.1f}"]
                        + [f"{m[x]['peak'] / ref[x]['peak']:.2f}" if x in m else "-" for x in ref]
                        + [f"{m[9000]['passage'] / ref[9000]['passage']:.2f}"] + shown(mixing[k]))
        show("Table 7  Sensitivity, test 8: discharge, peak / measured peak, passage time / measured passage time, and the mixing that "
             "the computation actually has", ["Case", "Change", "Discharge (m3/s)"] + [f"{x / KM:.2f} km" for x in ref]
             + ["Passage, 2.74 km", "Mixing across / (h u*)", "Mixing along (m2/s)"], rows)
        print(f"\nDispersion by the vertical velocity profile, 5.93 h u* = {st.ELDER * hu:.2f} m2/s; "
              f"mixing across, {mi.MIX} h u* = {mi.MIX * mi.HU:.4f} m2/s")
    if pairs:
        rows, late = [], []
        for off, on, size in pairs:
            for k in (off, on):
                m = {x: metrics(*v) for x, v in computed(k).items()}
                rows.append([k, size, "yes" if k == on else "no"]
                            + [f"{m[x][key] / ref[x][key]:.2f}" if x in m else "-" for key, xs in (("peak", ref), ("passage", NEAR[1:]))
                               for x in xs] + shown(mixing[k]))
            if (off, on, size) in PAIRS:
                late += [m[x]["arrival"] / ref[x]["arrival"] for x in NEAR[1:]]
        show("Table 8  With and without the dispersion by the vertical velocity profile, test 8: peak / measured peak, passage time / "
             "measured passage time, and the mixing that the computation actually has",
             ["Case", "Cells (along × across)", "Dispersion"] + [f"Peak, {x / KM:.2f} km" for x in ref]
             + [f"Passage, {x / KM:.2f} km" for x in NEAR[1:]] + ["Mixing across / (h u*)", "Mixing along (m2/s)"], rows)
        print(f"\nArrival with the dispersion at {NEAR[1] / KM:.2f}-{NEAR[-1] / KM:.2f} km: {min(late):.2f}-{max(late):.2f} times the "
              f"measurement; given: {mi.MIX} h u* across and {st.ELDER * hu:.2f} m2/s along")
    if finished("fine"):
        t, cs = st.curves(8, mi.MIX, st.ELDER, NEAR, flow=grid_flow("fine"))
        print(f"\nAuxiliary solution with the dispersion, in the velocity distribution of fine, ratio to the measurement at "
              f"{', '.join(f'{x / KM:.2f}' for x in NEAR)} km: "
              + "; ".join(f"{key} " + " ".join(f"{metrics(t, unit(t, c, 8))[key] / ref[x][key]:.2f}" for x, c in zip(NEAR, cs))
                          for key in ("peak", "passage", "arrival")))
    # 次の 2 つは、水質モデルの解説(docs/users_guide/wq_models.md)の 7.1 の表と 7.4 の値
    rows = []
    for hold in HOLDS:
        a, b = ([metrics(t, c)["peak"] for c in cs] for t, cs in
                (st.curves(8, mi.MIX, k, mi.SECTIONS[8], hold=hold) for k in (0.0, st.ELDER)))
        rows.append([f"{hold / 60:.0f} min"] + [f"{u / v:.2f}" for u, v in zip(a, b)])
    show("Peak of the auxiliary solution without / with the dispersion, by the length of the release (test 8)",
         ["Release"] + [f"{x / KM:.1f} km" for x in mi.SECTIONS[8]], rows)
    t, cs = st.curves(8, st.ELDER, st.ELDER, mi.SECTIONS[8])
    print("\nPeak of the auxiliary solution with the mixing 5.93 h u* in every direction, ratio to the measurement (test 8): "
          + ", ".join(f"{x / KM:.2f} km {metrics(t, unit(t, c, 8))['peak'] / metrics(*measured(8)[x])['peak']:.2f}"
                      for x, c in zip(mi.SECTIONS[8], cs)))


# ---------------------------------------------------------------- 図
def fig_setup():
    fig = plt.figure(figsize=(11.0, 6.6), constrained_layout=True)
    gs = fig.add_gridspec(3, 6, height_ratios=[1.15, 1, 0.8])
    ax = fig.add_subplot(gs[0, :])
    s = mi.survey()
    xs = np.array([0.0] + [q[0] for q in s])
    xc = np.linspace(-mi.UP, xs[-1] + mi.DOWN, 201)                # 線の点(SVG を軽くするために間引く)
    e = mi.surface(xc)
    bed = e - np.interp(xc, xs[1:], [q[4].max() for q in s])
    ax.fill_between(xc / 1000, bed, e, color="#cce3fd", lw=0)
    ax.plot(xc / 1000, bed, color="#7a6a55", lw=1.6)
    if finished("t8"):
        h, x = field("t8", "H"), mi.geometry(mi.BASE)[2]
        z = np.loadtxt(os.path.join(HERE, mi.input_dir(mi.BASE), "z.txt"))
        lev = np.nanmean(np.where(h > 0.05, z + h, np.nan), axis=0)
        ax.plot(x[::8] / 1000, lev[::8], color=C_CALC, lw=2)
    ax.plot(xs / 1000, -np.array([0.0] + [q[2] for q in s]), ls="none", marker="o", ms=5, mfc="white", mec=C_MEAS, mew=1.1)
    ax.axvline(0, color=C_SHEAR, lw=1.4)
    ax.text(0.03, -2.78, L("投入の線", "release line"), color=C_NOTE, fontsize=8, bbox={"fc": "white", "ec": "none", "pad": 1})
    for n, q in enumerate(s, 1):
        ax.axvline(q[0] / 1000, color=C_NOTE, lw=0.7, ls=(0, (4, 3)))
        ax.text(q[0] / 1000 + 0.03, 0.32, f"{n}", color=C_NOTE, fontsize=8)
    ax.set_xlim(xc[0] / 1000, xc[-1] / 1000)
    ax.set_ylim(-2.9, 0.5)
    ax.set_xlabel(L("投入の線からの距離 (km)", "distance from the release line (km)"))
    ax.set_ylabel(L("高さ (m)", "elevation (m)"))
    ax.set_title(L("縦断: 水面(点は計測、線は計算)と、断面のいちばん深い所の川底", "long profile: water surface (dots: measured, line: "
                   "computed) and the deepest point of the bed"), fontsize=9)
    grid(ax)
    first = [None, None]
    for n in range(6):
        w = s[n][1]
        au = fig.add_subplot(gs[1, n], sharey=first[0])
        ad = fig.add_subplot(gs[2, n], sharey=first[1], sharex=au)
        first = [first[0] or au, first[1] or ad]
        v = st.velocity()[n]
        au.plot(v[0][1:-1] * w, v[1][1:-1], ls="none", marker="o", ms=3.5, mfc="white", mec=C_MEAS, mew=0.9)
        ad.fill_between(s[n][3] * w, -s[n][4], 0, color="#cce3fd", lw=0)
        ad.plot(s[n][3] * w, -s[n][4], ls="none", marker="o", ms=3, mfc="white", mec=C_MEAS, mew=0.8)
        if finished("t8"):
            t, hc, uc = profile("t8", n)
            edge = np.linspace(0, w, len(t) + 1)
            au.stairs(uc, edge, color=C_CALC, lw=1.8, baseline=None)
            ad.stairs(-hc, edge, color=C_CALC, lw=1.4, baseline=None)
        au.set_title(L(f"断面 {n + 1}({s[n][0] / 1000:.2f} km)", f"section {n + 1} ({s[n][0] / 1000:.2f} km)"), fontsize=8.5)
        au.set_ylim(0, 1.0)
        ad.set_ylim(-2.1, 0.1)
        au.tick_params(labelbottom=False)
        ad.set_xlabel(L("左岸からの距離 (m)", "from the left bank (m)"), fontsize=8)
        for a in (au, ad):
            grid(a)
            if n:
                a.tick_params(labelleft=False)
        if n == 0:
            au.set_ylabel(L("水深平均の流速 (m/s)", "depth-averaged\nvelocity (m/s)"))
            ad.set_ylabel(L("深さ (m)", "depth (m)"))
    savefig(fig, "setup.svg")


def fig_curves():
    fig, axs = plt.subplots(2, 5, figsize=(11.4, 5.6), constrained_layout=True)
    for row, test in zip(axs, (8, 9)):
        m, case = measured(test), f"t{test}"
        c = computed(case) if finished(case) else {}
        for ax, x in zip(row, mi.SECTIONS[test]):
            r = metrics(*m[x])
            t0, t1 = r["arrival"] - 0.45 * r["passage"], r["arrival"] + 1.55 * r["passage"]
            top = 1.08 * max([float(q[x][1].max()) for q in (m, c) if x in q])
            if x in c:
                s = (c[x][0] > (t0 - r["passage"]) * 1.0) & (c[x][0] < t1 + r["passage"])      # 線の点を図の範囲だけに
                ax.plot(c[x][0][s] / 60, c[x][1][s], color=C_CALC, lw=2)
            ax.plot(m[x][0] / 60, m[x][1], ls="none", marker="o", ms=3.6, mfc="white", mec=C_MEAS, mew=0.9)
            ax.set_xlim(t0 / 60, t1 / 60)
            ax.set_ylim(0, top)
            ax.set_title(f"{x / KM:.2f} km", fontsize=9)
            grid(ax)
        row[0].set_ylabel(L(f"試験 {test}({mi.DISCHARGE[test]:.1f} m³/s)\n1 kg あたりの濃度 (µg/L)",
                            f"test {test} ({mi.DISCHARGE[test]:.1f} m³/s)\nconcentration per kg (µg/L)"))
    for ax in axs[1]:
        ax.set_xlabel(L("投入の始まりからの時刻 (分)", "time from the release (min)"))
    hs = [plt.Line2D([], [], ls="none", marker="o", ms=4, mfc="white", mec=C_MEAS), plt.Line2D([], [], color=C_CALC, lw=2)]
    fig.legend(hs, [L("計測", "measured"), L("ENCflow(格子 4 × 2 m)", "ENCflow (4 × 2 m cells)")], loc="outside lower center",
               ncol=2, frameon=False)
    savefig(fig, "curves.svg")


def fig_decay():
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.0), constrained_layout=True)
    for ax, key in zip(axs, ("peak", "passage")):
        for test, mk in ((8, "o"), (9, "s")):
            xs = np.array(mi.SECTIONS[test]) / KM
            scale = 1.0 if key == "peak" else 1 / 60.0
            val = lambda q: [metrics(*q[x])[key] * scale for x in mi.SECTIONS[test]]  # noqa: E731, B023
            ax.plot(xs, val(measured(test)), ls="none", marker=mk, ms=6, mfc="white", mec=C_MEAS, mew=1.2, zorder=6)
            if test == 8:
                ax.plot(xs, val(auxiliary(8, 0.0)), color=C_NOSHEAR, lw=1.6, ls=(0, (1.5, 1.8)))
                ax.plot(xs, val(auxiliary(8, st.ELDER)), color=C_SHEAR, lw=1.6, ls=(0, (5, 2.5)))
                if key == "peak":
                    t = [metrics(*measured(8)[x])["t_peak"] for x in mi.SECTIONS[8]]
                    ax.plot(xs, [jobson(8, v) for v in t], color=C_NOTE, lw=1.2, ls=(0, (8, 3)))
            if test == 8 and finished("t8_nodisp"):
                ax.plot(xs, val(computed("t8_nodisp")), color=C_FINE["coarse"], lw=1.6, marker=mk, ms=3.5)
            if finished(f"t{test}"):
                ax.plot(xs, val(computed(f"t{test}")), color=C_CALC, lw=2, marker=mk, ms=4.5)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks([0.3, 0.5, 1, 2, 3, 5], ["0.3", "0.5", "1", "2", "3", "5"])
        ax.minorticks_off()
        ax.set_xlabel(L("投入の線からの距離 (km)", "distance from the release line (km)"))
        grid(ax)
    axs[0].set_yticks([20, 50, 100, 200, 500, 1000], ["20", "50", "100", "200", "500", "1000"])
    axs[0].set_ylabel(L("1 kg あたりのピークの濃度 (µg/L)", "peak concentration per kg (µg/L)"))
    axs[1].set_yticks([1, 2, 5, 10, 20, 30], ["1", "2", "5", "10", "20", "30"])
    axs[1].set_ylabel(L("ピークの 1/10 を超える時間 (分)", "time above 1/10 of the peak (min)"))
    hs = [plt.Line2D([], [], ls="none", marker="o", ms=6, mfc="white", mec=C_MEAS, mew=1.2),
          plt.Line2D([], [], color=C_CALC, lw=2, marker="o", ms=4.5),
          plt.Line2D([], [], color=C_FINE["coarse"], lw=1.6, marker="o", ms=3.5),
          plt.Line2D([], [], color=C_SHEAR, lw=1.6, ls=(0, (5, 2.5))), plt.Line2D([], [], color=C_NOSHEAR, lw=1.6, ls=(0, (1.5, 1.8))),
          plt.Line2D([], [], color=C_NOTE, lw=1.2, ls=(0, (8, 3)))]
    fig.legend(hs, [L("計測(○ 試験 8、□ 試験 9。計算の印も同じ)", "measured (circles: test 8, squares: test 9; also for the "
                      "computation)"),
                    L("ENCflow(格子 4 × 2 m)", "ENCflow (4 × 2 m cells)"),
                    L("ENCflow、水深方向の流速差による分散を入れない(試験 8)", "ENCflow without the vertical-shear dispersion (test 8)"),
                    L("補助の解: 水深方向の流速差による分散あり(試験 8)", "auxiliary solution with the vertical-shear dispersion "
                      "(test 8)"),
                    L("補助の解: 水深方向の流速差による分散なし(試験 8)", "auxiliary solution without the vertical-shear dispersion "
                      "(test 8)"),
                    L("自然の川の経験式(Jobson 1996。試験 8)", "empirical relation for natural rivers (Jobson 1996; test 8)")],
               loc="outside lower center", ncol=2, frameon=False)
    savefig(fig, "decay.svg")


def fig_grid():
    near, dash, dots = NEAR, (0, (5, 2.5)), (0, (1.5, 1.8))
    groups = [(L("流れの方向の格子幅(横断は 2 m)", "cell length along the flow (2 m across)"), near,
               [("dx8", "8 m", C_FINE["coarse"], "-"), ("short", "4 m", C_FINE["base"], "-"), ("dx2", "2 m", C_FINE["fine"], "-")]),
              (L("横断の格子幅(流れの方向は 4 m)", "cell width across the canal (4 m along)"), near,
               [("dy4", "4 m", C_FINE["coarse"], "-"), ("short", "2 m", C_FINE["base"], "-"), ("dy1", "1 m", C_FINE["fine"], "-")]),
              (L("両方の向きを細かくする", "finer in both directions"), near,
               [("short", "4 × 2 m", C_FINE["base"], "-"), ("fine", "2 × 1 m", C_FINE["fine"], "-")]),
              (L("横断の混合係数と輸送のスキーム(格子 4 × 2 m)", "mixing across and transport scheme (4 × 2 m)"), near,
               [("mix0", L("混合なし", "no mixing"), C_OTHER, dots), ("short", "0.24 h u*", C_FINE["base"], "-"),
                ("mix06", "0.6 h u*", C_OTHER, "-"), ("upwind", L("1 次風上", "first-order upwind"), C_NOTE, dash)]),
              (L("運動量の移流項(格子 4 × 2 m)", "momentum advection (4 × 2 m)"), near,
               [("short", L("入れる(既定)", "included (default)"), C_FINE["base"], "-"),
                ("noadv", L("省く(noadv)", "left out (noadv)"), C_OTHER, dash)]),
              (L("岸のセルの粗度(格子 4 × 2 m)", "roughness of the bank cells (4 × 2 m)"), mi.SECTIONS[8],
               [("t8", L("斜面の長さで補正", "adjusted by the slope length"), C_FINE["base"], "-"),
                ("flat", L("一様な粗度", "uniform roughness"), C_OTHER, dash)])]
    fig, axs = plt.subplots(2, 3, figsize=(11.4, 6.6), sharey=True, constrained_layout=True)
    m, a = measured(8), auxiliary(8, st.ELDER)
    for ax, (title, xs, items) in zip(axs.flat, groups):
        km = np.array(xs) / KM
        ratio = lambda q: [metrics(*q[x])["peak"] / metrics(*m[x])["peak"] for x in xs]  # noqa: E731, B023
        ax.axhline(1.0, color=C_MEAS, lw=1.0)
        ax.plot(km, ratio(a), color=C_SHEAR, lw=1.6, ls=dash)
        for case, name, col, ls in items:
            if finished(case):
                ax.plot(km, ratio(computed(case)), color=col, lw=2, ls=ls, marker="o", ms=4.5, label=name)
        ax.set_title(title, fontsize=9)
        ax.set_ylim(0, 1.9)
        ax.legend(loc="lower right" if items[-1][0] == "upwind" else "best", frameon=False, fontsize=8)
        grid(ax)
    for ax in axs[1]:
        ax.set_xlabel(L("投入の線からの距離 (km)", "distance from the release line (km)"))
    for ax in axs[:, 0]:
        ax.set_ylabel(L("ピークの濃度の、計算と計測の比", "peak concentration, computed / measured"))
    hs = [plt.Line2D([], [], color=C_SHEAR, lw=1.6, ls=dash), plt.Line2D([], [], color=C_MEAS, lw=1.0)]
    fig.legend(hs, [L("補助の解: 計測の流速の分布、水深方向の流速差による分散あり", "auxiliary solution: measured velocity distribution, "
                      "with the vertical-shear dispersion"), L("計測と同じ", "equal to the measurement")],
               loc="outside lower center", ncol=2, frameon=False)
    savefig(fig, "grid.svg")


def fig_disp():
    """分散の有無。上: いちばん細かい格子の濃度の時間変化。下: 3 通りの格子のピークの濃度の、計測に対する比"""
    pairs = [p for p in PAIRS if finished(p[0]) and finished(p[1])]
    if not pairs:
        return
    old = finished(FLUX[0]) and finished(FLUX[1])
    fig = plt.figure(figsize=(11.4, 6.2), constrained_layout=True)
    gs = fig.add_gridspec(2, 4, height_ratios=[1, 1.15])
    m, (off, on, size) = measured(8), pairs[-1]
    for n, x in enumerate(NEAR):
        ax = fig.add_subplot(gs[0, n])
        r, lines = metrics(*m[x]), ((off, C_CALC, "-"), (on, C_SHEAR, "-"))
        t0, t1 = r["arrival"] - 0.5 * r["passage"], r["arrival"] + 1.6 * r["passage"]
        for case, col, ls in lines:
            t, c = computed(case)[x]
            s = (t > t0 - r["passage"]) & (t < t1 + r["passage"])
            ax.plot(t[s] / 60, c[s], color=col, lw=2, ls=ls)
        ax.plot(m[x][0] / 60, m[x][1], ls="none", marker="o", ms=3.6, mfc="white", mec=C_MEAS, mew=0.9)
        ax.set_xlim(t0 / 60, t1 / 60)
        ax.set_ylim(0, 1.08 * max(float(q.max()) for q in (m[x][1], computed(off)[x][1], computed(on)[x][1])))
        ax.set_title(L(f"{x / KM:.2f} km(格子 {size})", f"{x / KM:.2f} km ({size} cells)"), fontsize=9)
        ax.set_xlabel(L("投入の始まりからの時刻 (分)", "time from the release (min)"))
        grid(ax)
        if n == 0:
            ax.set_ylabel(L("1 kg あたりの濃度 (µg/L)", "concentration per kg (µg/L)"))
    first = None
    for n, title in enumerate((L("分散を入れない: どの格子でもピークが高い", "without the dispersion: the peak is too high on every grid"),
                               L("分散を入れる: 格子による違いが小さい", "with the dispersion: little difference between the grids"))):
        ax = first = fig.add_subplot(gs[1, 2 * n:2 * n + 2], sharey=first)
        ax.axhline(1.0, color=C_MEAS, lw=1.0)
        for p, col, mk in zip(pairs, C_FINE.values(), "os^"):
            c = computed(p[n])
            xs = [x for x in mi.SECTIONS[8] if x in c]
            ax.plot(np.array(xs) / KM, [metrics(*c[x])["peak"] / metrics(*m[x])["peak"] for x in xs], color=col, lw=2, marker=mk,
                    ms=5, label=p[2])
        if old:
            c = computed(FLUX[n])
            ax.plot(np.array(list(c)) / KM, [metrics(*c[x])["peak"] / metrics(*m[x])["peak"] for x in c], color=C_NOTE, lw=1.4,
                    ls=(0, (5, 2.5)), marker="o", ms=4, label=L("4 × 2 m、水の流量のまま", "4 × 2 m, flow's own link discharges"))
        ax.set_ylim(0, 2.4)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel(L("投入の線からの距離 (km)", "distance from the release line (km)"))
        ax.legend(loc="lower right", frameon=False, fontsize=8, title=L("格子(流れの方向 × 横断)", "cells (along × across)"), title_fontsize=8)
        grid(ax)
        if n == 0:
            ax.set_ylabel(L("ピークの濃度の、計算と計測の比", "peak concentration, computed / measured"))
    hs = [plt.Line2D([], [], ls="none", marker="o", ms=4, mfc="white", mec=C_MEAS), plt.Line2D([], [], color=C_CALC, lw=2),
          plt.Line2D([], [], color=C_SHEAR, lw=2)]
    fig.legend(hs, [L("計測", "measured"), L("ENCflow、分散を入れない", "ENCflow, without the dispersion"),
                    L("ENCflow、分散を入れる(5.93 h u* と 0.24 h u*)", "ENCflow, with the dispersion (5.93 h u* and 0.24 h u*)")],
               loc="outside upper center", ncol=3, frameon=False)
    savefig(fig, "disp.svg")


def fig_bank():
    if not finished("bank"):
        return
    fig, axs = plt.subplots(1, 5, figsize=(11.4, 3.1), constrained_layout=True)
    for ax, (x, (yc, pk, y, pa)) in zip(axs, bank_peaks().items()):
        w = float(np.interp(x * mi.FT, [q[0] for q in mi.survey()], [q[1] for q in mi.survey()]))
        ax.stairs(pk, np.linspace(0, w, len(pk) + 1), color=C_CALC, lw=2, baseline=None)
        ax.plot(y * w, pa, color=C_SHEAR, lw=1.6, ls=(0, (5, 2.5)))
        ax.set_ylim(0, 1.08 * max(pk.max(), pa.max()))
        ax.set_xlim(0, w)
        ax.set_title(f"{x / KM:.2f} km", fontsize=9)
        ax.set_xlabel(L("左岸からの距離 (m)", "distance from the left bank (m)"), fontsize=8)
        grid(ax)
    axs[0].set_ylabel(L("1 kg あたりのピークの濃度 (µg/L)", "peak concentration per kg (µg/L)"))
    hs = [plt.Line2D([], [], color=C_CALC, lw=2), plt.Line2D([], [], color=C_SHEAR, lw=1.6, ls=(0, (5, 2.5)))]
    fig.legend(hs, [L("ENCflow(格子 4 × 2 m)", "ENCflow (4 × 2 m cells)"),
                    L("補助の解: 水深方向の流速差による分散を加えたもの", "auxiliary solution with the dispersion by the vertical "
                      "velocity profile")], loc="outside lower center", ncol=2, frameon=False)
    savefig(fig, "bank.svg")


def fig_cloud():
    cases = [c for c in ("t8", "bank") if finished(c)]
    if not cases:
        return
    fig, axs = plt.subplots(len(CLOUD_MIN), len(cases), figsize=(5.7 * len(cases), 6.4), constrained_layout=True, squeeze=False)
    nx, ny, xc = mi.geometry(mi.BASE)
    y = (np.arange(ny) + 0.5) * mi.BASE["dy"]
    title = {"t8": L("水路を横切る線", "line across the canal"), "bank": L("左岸だけ", "left bank only")}
    for row, minute in zip(axs, CLOUD_MIN):
        k = int(round((mi.SPINUP[18000] + minute * 60) / 600.0))
        for ax, case in zip(row, cases):
            c, h = field(case, "C", k), field(case, "H", k)
            mean = (c * h).sum(axis=0) / np.maximum(h.sum(axis=0), 1e-9)
            mid = float((mean * xc).sum() / mean.sum())
            half = 3.2 * float(np.sqrt((mean * (xc - mid) ** 2).sum() / mean.sum()))
            im = ax.pcolormesh(xc, y, np.where(h > 0.05, c * 1000.0, np.nan), cmap=BLUES, vmin=0, shading="nearest")
            ax.set_xlim(mid - half, mid + half)
            ax.set_ylim(27, 1)
            ax.set_facecolor("#e9e4da")
            ax.set_title(L(f"{title[case]}から入れて {minute} 分後", f"{title[case]}, {minute} min after the release"), fontsize=9)
            fig.colorbar(im, ax=ax, pad=0.01, label="µg/L")
        row[0].set_ylabel(L("横断 (m)", "across (m)"))
    for ax in axs[-1]:
        ax.set_xlabel(L("投入の線からの距離 (m)", "distance from the release line (m)"))
    savefig(fig, "cloud.webp")


if __name__ == "__main__":
    if MODE == "tables":
        tables()
    else:
        for draw in (fig_setup, fig_curves, fig_decay, fig_grid, fig_disp, fig_bank, fig_cloud):
            draw()
