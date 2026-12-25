#!/usr/bin/env python3
"""longshore_lab の図と数表(事前に make run でケースを計算しておく)。計測値は data_hamilton2001/。

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg        水槽の平面と岸沖の断面、水路とポンプの設定、測線と計測の位置(入力だけ。計算結果を使わない)
  profiles.svg     沿岸流・波高・平均水位の岸沖分布(試験 8E・6N。計測、帯の計算、水槽の計算)
  flow.webp        水槽の計算の流れ(ポンプなしの試験 2、試験 6N・8E。Lagrangian 平均流速 = 水の質量輸送の速さ)
  pumps.svg        ポンプの流量を変えた試験: 測線 Y27 の流量 Qs・Qr と、沿岸流の岸沖分布(6D・6N・6J)
  sensitivity.svg  試験 8E の計算の感度(粗度、砕波による水平混合、ローラー、数値の設定。水槽全体の計算の粗度と仕切り)

量の定義(数表と README):
  V        沿岸流の流速 (m/s)。下流(沿岸流の向かう側)が正。計算では、Lagrangian 平均流速 v から Stokes 輸送の速さ Wsy を
           引いた Euler 平均流速(計測の流速計も、決まった点の時間平均を測る)
  帯の計算は最後の時刻の値(定常)。水槽の計算は t = 600〜1200 s の時間平均を、測線 Y19・Y23・Y27・Y31 で読んで平均したもの
  eta      平均水位 (m)。帯の計算は沖の辺が開いているので、x = 18 m の計測値に合わせて一様にずらす(水槽の計算はずらさない)
  Qs       測線 Y27 の、岸から V の向きが変わる所までの流量 (L/s) = ∫ V h dx。Qr = Qs − Qp(Qp はポンプの流量)
  運動量の収支  波の外力 = 底面摩擦 + 水面の勾配 + 流れの加速 + 残り。岸から x = 18 m まで積分した、岸沿い 1 m 当たりの値 (N/m)
終わった計算の結果だけを扱う(result_<ケース>/E9998.bil がないケースは、表と図から外す)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import math
import os
import re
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
C_BEACH, C_BASIN, C_THIRD = "#257de0", "#f47230", "#00b894"                    # 帯・水槽・3 つ目
C_MEAS, C_NOTE, C_GRID, C_EDGE = "#191919", "#555555", "#dddddd", "#4d4d4d"
C_WATER, C_GROUND = "#cce3fd", "#c9c1b3"
RHO, GG = 1025.0, 9.8             # 波浪場の水の密度 (kg/m3) と重力加速度 (m/s2)。ENCflow と同じ値
T0_BASIN = 600.0                  # 水槽の計算の時間平均の始まり (s)
TRANSECTS = (19.0, 23.0, 27.0, 31.0)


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


# ---------------------------------------------------------------- 計測
def rows(name):
    with open(os.path.join(HERE, "data_hamilton2001", name), encoding="utf-8") as f:
        return list(csv.DictReader(ln for ln in f if not ln.startswith("#")))


def num(s):
    return float(s) if s else np.nan


def read_measured():
    """{試験: 辞書(x, d, V(測線ごと), Vavg, eta, H, fig(図から読んだ点か))}"""
    out = {}
    for t in ("8E", "6N"):
        r = [q for q in rows("measured.csv") if q["test"] == t]
        out[t] = {"x": np.array([num(q["x_m"]) for q in r]), "d": np.array([num(q["d_m"]) for q in r]),
                  "V": np.array([[num(q["V_" + k]) for k in ("Y19", "Y23", "Y27", "Y31")] for q in r]),
                  "Vavg": np.array([num(q["V_avg"]) for q in r]), "eta": np.array([num(q["eta_avg_m"]) for q in r]),
                  "H": np.array([num(q["H_avg_m"]) for q in r]), "fig": np.array([q["source"] == "fig" for q in r])}
    return out


MEAS = read_measured()
FLOW = rows("flow_rates.csv")
Y27 = {t: np.array([(num(q["x_m"]), num(q["V_Y27"])) for q in rows("y27_pumps.csv") if q["test"] == t]).T for t in ("6D", "6J")}
Y27["6N"] = np.array([(x, v) for x, v in zip(MEAS["6N"]["x"], MEAS["6N"]["V"][:, 2]) if not np.isnan(v)]).T


# ---------------------------------------------------------------- 計算の結果
class Result:
    """1 つのケースの出力。x は沖へ、y は上流へ。配列は [y, x]"""

    def __init__(self, case):
        self.case = case
        self.test, self.form, _, dx = mi.CASES[case]
        self.dx = dx
        self.nx, self.ny, xs, ys = mi.dims(self.form, dx)
        self.x, self.y = np.array(xs), np.array(ys)
        self.o = np.argsort(self.x)
        self.dir = os.path.join(HERE, "result_" + case)
        self.done = os.path.isfile(os.path.join(self.dir, "E9998.bil"))
        if not self.done:
            return
        dt = 60.0 if self.form == "basin" else None
        ks = sorted(int(f[1:5]) for f in os.listdir(self.dir) if re.match(r"v\d{4}\.bil$", f))
        self.ks = [k for k in ks if k < 9990 and dt and k * dt >= T0_BASIN - 1.0] or [ks[-1]]
        self.dt = dt
        mean = {n: np.mean([self.field(n, k) for k in self.ks], axis=0) for n in ("v", "Wsy", "u", "Wsx", "E", "H", "Wh", "Wu", "Wfy")}
        self.V = -(mean["v"] - mean["Wsy"])               # 下流(北)が正
        self.U = -(mean["u"] - mean["Wsx"])               # 沖(西)が正
        self.E, self.h, self.Wh = mean["E"], mean["H"], mean["Wh"]
        self.VL, self.UL = -mean["v"], -mean["u"]         # Lagrangian 平均(水の質量輸送)
        self.urms, self.Fy = mean["Wu"], -mean["Wfy"]     # 底面軌道流速、波の外力の下流向きの成分 (N/m2)

    def field(self, name, k):
        """k 番目の出力。波浪場の出力(名前が W で始まる)がないケース(wf_flow = 1 の Wsx・Wsy と、波なしの対照)では 0"""
        path = os.path.join(self.dir, "%s%04d.bil" % (name, k))
        if name[0] == "W" and not os.path.isfile(path):
            return np.zeros((self.ny, self.nx))
        return np.fromfile(path, "<f4").reshape(self.ny, self.nx).astype(float)

    def at(self, a, y):
        """測線 y の分布(隣り合う 2 行の内挿)"""
        f = (y - self.y[0]) / self.dx
        j = min(max(int(math.floor(f)), 0), self.ny - 2)
        return (1.0 - (f - j)) * a[j] + (f - j) * a[j + 1]

    def line(self, a):
        """計測と比べる岸沖分布: 帯は全行の平均、水槽は 4 測線の平均"""
        return a.mean(axis=0) if self.form == "beach" else np.mean([self.at(a, y) for y in TRANSECTS], axis=0)

    def eta(self):
        e = self.line(self.E)
        if self.form == "beach":
            m = MEAS[self.test]
            e = e + m["eta"][m["x"] == 18.0][0] - self.interp(e, 18.0)
        return e

    def interp(self, line, x):
        return np.interp(x, self.x[self.o], line[self.o])

    def upstream_flow(self, y, x0=0.0):
        """測線 y で上流へ向かう流量の合計 (L/s)。x0 を与えると、x > x0 の分"""
        return -1000.0 * (np.minimum(self.at(self.V, y), 0.0) * self.at(self.h, y))[self.x > x0].sum() * self.dx

    def stokes_flow(self, y):
        """測線 y で、波が下流へ運ぶ流量 (L/s) = ∫(Lagrangian 平均 − Euler 平均)h dx"""
        return 1000.0 * ((self.at(self.VL, y) - self.at(self.V, y)) * self.at(self.h, y)).sum() * self.dx

    def flow_rate(self, y=None):
        """岸から V の向きが変わる所までの流量 (L/s) と、その所の x"""
        v, h = (self.line(self.V), self.line(self.h)) if y is None else (self.at(self.V, y), self.at(self.h, y))
        q, xz = 0.0, None
        for i in self.o:                                   # 岸から沖へ
            if v[i] < -1e-4 and self.x[i] > 5.0:
                xz = self.x[i]
                break
            q += max(v[i], 0.0) * h[i] * self.dx
        return 1000.0 * q, xz

    def friction(self):
        """底面摩擦の下流向きの成分 (N/m2) と、摩擦の速さ U (m/s)、係数 c_f(wf_flow = 2 の式)"""
        n = float(mi.CASES[self.case][2].get("rn0", "0.012"))
        cf = GG * n * n / np.maximum(self.h, 1e-3) ** (1.0 / 3.0)
        sp = np.sqrt(self.U ** 2 + self.V ** 2 + (1.16 * self.urms) ** 2)
        return np.where(self.h > 0.005, RHO * cf * sp * self.V, 0.0), sp, cf

    def budget(self, xc=18.0, y1=19.0, y2=31.0):
        """下流向きの運動量の収支。岸から x = xc まで、y1〜y2 の平均(岸沿い 1 m 当たり。N/m)"""
        wet, i = self.h > 0.005, np.where(self.x < xc)[0]
        j = np.arange(self.ny) if self.form == "beach" else np.where((self.y > y1) & (self.y < y2))[0]
        ly, box = len(j) * self.dx, np.ix_(j, i)
        mean = lambda a: np.where(wet, a, 0.0)[box].sum() * self.dx ** 2 / ly
        slope = np.gradient(self.E, self.dx, axis=0)                               # dη/dy(y は上流へ)
        along = lambda k: (RHO * self.h[k, i] * self.VL[k, i] ** 2).sum() * self.dx
        out = {"wave": mean(self.Fy), "friction": mean(self.friction()[0]), "slope": -mean(RHO * GG * self.h * slope),
               "accel": (along(j[0]) - along(j[-1])) / ly * (0 if self.form == "beach" else 1)
               + (RHO * self.h[j, i[0]] * self.UL[j, i[0]] * self.VL[j, i[0]]).sum() * self.dx / ly}
        if self.form == "beach":
            out["slope"] = 0.0
        out["rest"] = out["wave"] - out["friction"] - out["slope"] - out["accel"]
        out["mm12"] = 1000.0 * out["slope"] / (RHO * GG * mean(self.h)) * 12.0      # 勾配の力に当たる、岸沿い 12 m の水位差 (mm)
        return out


RES = {}


def res(case):
    if case not in RES:
        RES[case] = Result(case)
    return RES[case] if RES[case].done else None


def pump_rate(case):
    """ポンプの流量 Qp (L/s)"""
    return 1000.0 * sum(v * mi.W_CH * max(mi.depth(x), 0.0) for x, v in mi.pumps(mi.TESTS[mi.CASES[case][0]][3]))


# ---------------------------------------------------------------- 数表
def table_profiles():
    for t in ("8E", "6N"):
        m = MEAS[t]
        cs = [c for c in (t, t + "_basin") if res(c)]
        for name, key, fmt in (("V (m/s)", "Vavg", "%8.3f"), ("H (m)", "H", "%8.3f"), ("eta (mm)", "eta", "%8.1f")):
            print("\n== test %s: %s" % (t, name))
            print("   x (m)  measured  " + "  ".join("%9s" % ("basin" if c.endswith("basin") else "beach") for c in cs))
            for i in np.where(~np.isnan(m[key]))[0]:
                s = 1000.0 if key == "eta" else 1.0
                line = {"Vavg": lambda r: r.line(r.V), "H": lambda r: r.line(r.Wh), "eta": lambda r: r.eta()}[key]
                print("  %6.2f  " % m["x"][i] + (fmt % (s * m[key][i])) + "  " + "  ".join(" " + fmt % (s * res(c).interp(line(res(c)), m["x"][i])) for c in cs)
                      + ("   (read from the figure)" if key == "Vavg" and m["fig"][i] else ""))


def stats(r):
    """計測との差のまとめ"""
    m = MEAS[r.test]
    v, out = r.line(r.V), {}
    k = ~np.isnan(m["Vavg"])
    x, d = m["x"][k], r.interp(v, m["x"][k]) - m["Vavg"][k]
    inner = x < 11.0
    ratio = r.interp(v, x[inner]) / m["Vavg"][k][inner]
    i = int(np.argmax(v))
    out.update(vmax=v[i], xmax=r.x[i], rlo=ratio.min(), rhi=ratio.max(), rmean=r.interp(v, x[inner]).mean() / m["Vavg"][k][inner].mean(),
               rms=math.sqrt(np.mean(d ** 2)))
    kh = ~np.isnan(m["H"])
    dh = r.interp(r.line(r.Wh), m["x"][kh]) - m["H"][kh]
    out.update(hrms=math.sqrt(np.mean(dh ** 2)), hmax=dh[np.argmax(np.abs(dh))])
    ke = ~np.isnan(m["eta"])
    de = r.interp(r.eta(), m["x"][ke]) - m["eta"][ke]
    out.update(erms=1000 * math.sqrt(np.mean(de ** 2)), emax=1000 * de[np.argmax(np.abs(de))])
    return out


def table_cases():
    print("\n== all cases compared with the experiment")
    print("   case            Vmax at x (m)   V/V_meas for x < 11 m: range, mean   rms(V) m/s   V at 13.88|13.12, 16.12|14.62    rms(H) worst(H) cm   rms(eta) worst(eta) mm")
    for t in ("8E", "6N"):
        m = MEAS[t]
        k = np.nanargmax(m["Vavg"])
        off = (13.88, 16.12) if t == "8E" else (13.12, 14.62)
        print("   %-16s %.3f %5.2f %40s %.3f %.3f" % (t + " measured", m["Vavg"][k], m["x"][k], "", *[m["Vavg"][m["x"] == a][0] for a in off]))
        for c in mi.CASES:
            r = res(c)
            if r is None or r.test != t:
                continue
            s = stats(r)
            v = r.line(r.V)
            print("   %-16s %.3f %5.2f    %.2f-%.2f  %.2f    %.3f      %.3f %.3f     " % (
                c, s["vmax"], s["xmax"], s["rlo"], s["rhi"], s["rmean"], s["rms"], *[r.interp(v, a) for a in off])
                + ("(no waves)" if c.endswith("nowave") else "%.1f %+.1f     %.1f %+.1f" % (100 * s["hrms"], 100 * s["hmax"], s["erms"], s["emax"])))


def table_bins():
    """規則波は砕波点より沖で砕けないので、そこの沿岸方向の力は 0 のはず。残る力は、方向ビンの幅による屈折の遅れのため"""
    print("\n== test 6N: alongshore force where the regular waves do not break (x = 12.5 to 20.5 m; should be zero)")
    for c in ("6N", "6N_nt40", "6N_dx125"):
        r = res(c)
        if r:
            f, off = r.line(r.Fy), (r.x > 12.5) & (r.x < 20.5)
            print("   %-10s %+.3f N/m, %.1f %% of the force shoreward of 12.5 m (%.2f N/m); mean V there %+.3f m/s" % (
                c, f[off].sum() * r.dx, 100 * abs(f[off].sum()) / f[r.x <= 12.5].sum(), f[r.x <= 12.5].sum() * r.dx, r.line(r.V)[off].mean()))


def setdown(height, depth, period):
    """砕けない波の下の平均水位の低下 (m)。線形の波の理論(Longuet-Higgins・Stewart)の −H²k/(8 sinh 2kh)"""
    w = 2.0 * math.pi / period
    k = w / math.sqrt(GG * depth)
    for _ in range(50):                                                               # 分散関係 w² = g k tanh(kh)
        k -= (GG * k * math.tanh(k * depth) - w * w) / (GG * math.tanh(k * depth) + GG * k * depth / math.cosh(k * depth) ** 2)
    return -height ** 2 * k / (8.0 * math.sinh(2.0 * k * depth))


def table_setdown():
    print("\n== test 6N: change of the mean water level between x = 18 m, 11.52 m (just before breaking) and 5.72 m (mm)")
    m, a, b, c = MEAS["6N"], 18.0, 11.52, 5.72
    eta, hw = ({x: q for x, q in zip(m["x"], m[key]) if not np.isnan(q)} for key in ("eta", "H"))
    theory = 1000 * (setdown(hw[b], mi.depth(b), mi.TESTS["6N"][2]) - setdown(hw[a], mi.depth(a), mi.TESTS["6N"][2]))
    print("   18 -> 11.52 m: measured %+.1f, linear wave theory with the measured heights %+.1f" % (1000 * (eta[b] - eta[a]), theory)
          + "".join(", %s %+.1f" % (n, 1000 * (res(n).interp(res(n).eta(), b) - res(n).interp(res(n).eta(), a))) for n in ("6N", "6N_basin") if res(n)))
    print("   11.52 -> 5.72 m: measured %+.1f" % (1000 * (eta[c] - eta[b]))
          + "".join(", %s %+.1f" % (n, 1000 * (res(n).interp(res(n).eta(), c) - res(n).interp(res(n).eta(), b))) for n in ("6N", "6N_basin") if res(n)))


X_COMMON = {"8E": 16.12, "6N": 14.62}                      # 4 測線のすべてで流速を測った、最も沖の測点 (m)


def measured_flow(t, power=1):
    """計測した流速と平均水位を、岸から X_COMMON まで積分した流量 ∫V h dx (L/s)。測線 Y31・Y27・Y23・Y19 の順(上流から)。
    power = 2 なら ∫V² h dx (L m/s2)。測点の間は直線で結び、最も岸の測点から汀線までは同じ流速とする"""
    m = MEAS[t]
    e, xx = ~np.isnan(m["eta"]), np.arange(0.005, X_COMMON[t], 0.01)
    h = np.maximum(np.array([mi.depth(x) for x in xx]) + np.interp(xx, m["x"][e], m["eta"][e]), 0.0)
    ok = ~np.isnan(m["V"]).any(axis=1)
    return [1000.0 * (np.interp(xx, m["x"][ok], m["V"][ok, k]) ** power * h).sum() * 0.01 for k in (3, 2, 1, 0)]


def table_pumps():
    print("\n== flow rates at Y27 (L/s)   Qp (pumps), Qs (from the shore to where the current reverses), Qr = Qs - Qp; up = total upstream-directed flow"
          "\n   (velocimeters: up = 48 in test 6N and 135 in test 8E) and its part at x > 21 m; wave = carried by the waves (Stokes transport, not included in Qs)")
    lab = {q["test"]: q for q in FLOW if q["test"]}
    for c in [q for t in ("2", "6D", "6N", "6J", "8E") for q in (t + "_basin", t + "_basin_nobaffle")]:
        r, t = res(c), mi.CASES[c][0]
        if not c.endswith("nobaffle"):
            print("   test %-3s measured   Qp %3s  Qs %3s  Qr %4s" % (t, lab[t]["Qp_Ls"], lab[t]["Qs_Ls"], lab[t]["Qr_Ls"]))
        if r:
            qp = pump_rate(c)
            qs, xz = r.flow_rate(27.0)
            ends = ", ".join("Y%.0f %.0f" % (y, r.flow_rate(y)[0]) for y in (15, 19, 23, 27, 31, 35, 39))
            print("   %-17s Qp %3.0f  Qs %3.0f  Qr %4.0f  up %3.0f (%3.0f at x > 21 m)  wave %3.0f  (current reverses at x = %s m)   Qs by transect: %s" % (
                c, qp, qs, qs - qp, r.upstream_flow(27.0), r.upstream_flow(27.0, mi.X_TIP), r.stokes_flow(27.0), "-" if xz is None else "%.1f" % xz, ends))
    print("\n== flow rate of the uniform beach (beach strip) from the shore to x = 18 m or to where the current reverses (L/s)")
    for t in ("8E", "6N"):
        r = res(t)
        if r:
            v, h = r.line(r.V), r.line(r.h)
            xe = min(r.flow_rate()[1] or 18.0, 18.0)
            q, qm = 1000.0 * (v * h)[r.x < xe].sum() * r.dx, float(lab[t]["Qs_Ls"])
            print("   test %s: %.0f to x = %.1f m, %.2f times the measured Qs (%.0f)" % (t, q, xe, q / qm, qm))
    print("\n== flow rate from the shore to x = 16.12 m (irregular waves) or 14.62 m (regular waves) at Y31, Y27, Y23, Y19 (from upstream; L/s)."
          "\n   Measured: integrated from the table")
    for t in ("8E", "6N"):
        q = measured_flow(t)
        print("   test %s measured   " % t + " ".join("%4.0f" % v for v in q) + "   Y31 to Y19 %+.0f %%" % (100.0 * (q[3] / q[0] - 1.0)))
        for c in [c for c in mi.CASES if mi.CASES[c][1] == "basin" and mi.TESTS[mi.CASES[c][0]][0] == mi.TESTS[t][0]]:
            if res(c):
                r = res(c)
                q = [1000.0 * (r.at(r.V, y) * r.at(r.h, y))[r.x < X_COMMON[t]].sum() * r.dx for y in (31, 27, 23, 19)]
                print("   %-16s  " % c + " ".join("%4.0f" % v for v in q) + "   Y31 to Y19 %+.0f %%" % (100.0 * (q[3] / q[0] - 1.0)))


def table_budget():
    print("\n== alongshore momentum budget from the shore to x = 18 m (N/m): wave force = friction + water-surface slope + acceleration + rest")
    print("   case             wave   friction        slope   accel    rest    (basin: Y19 to Y31)   level rise over 12 m downstream (mm)")
    for c in mi.CASES:
        r = res(c)
        if r is None or not (r.form == "basin" or c in mi.TESTS):
            continue
        b = r.budget()
        share = "(%3.0f%%)" % (100 * b["friction"] / b["wave"]) if b["wave"] > 0.0 else "      "
        print("   %-16s %6.2f   %5.2f %s  %+6.2f  %+6.2f  %+6.2f   %+5.2f" % (c, b["wave"], b["friction"], share, b["slope"], b["accel"], b["rest"], b["mm12"]))
    print("\n== friction of the measured current (measured V, computed depth and orbital velocity, n = 0.012), from the shore to x = 18 m")
    for t in ("8E", "6N"):
        r = res(t)
        if r is None:
            continue
        m, k = MEAS[t], ~np.isnan(MEAS[t]["Vavg"])
        v = np.interp(r.x, np.r_[3.0, m["x"][k]], np.r_[0.0, m["Vavg"][k]])              # 静水の汀線 x = 3 m で 0
        h, ur, cf = r.line(r.h), r.line(r.urms), r.line(r.friction()[2])
        i = (r.x < 18.0) & (h > 0.005)
        fr = (RHO * cf * np.sqrt(v ** 2 + (1.16 * ur) ** 2) * v)[i].sum() * r.dx
        fw, area = r.budget()["wave"], h[i].sum() * r.dx
        print("   test %s: %.2f N/m = %.0f %% of the wave force (%.2f N/m). The rest needs a level rise of %.2f mm over 12 m, or c_f x %.2f (1 mm over 12 m = %.2f N/m)" % (
            t, fr, 100 * fr / fw, fw, 1000 * (fw - fr) / (RHO * GG * area) * 12.0, fw / fr, RHO * GG * area * 0.001 / 12.0))
        q, s = np.array(measured_flow(t, 2)) * RHO * 0.001, np.array([0.0, 4.0, 8.0, 12.0])            # 下流への距離 s (m)
        g = np.polyfit(s, q, 1)                                                                          # 4 測線に当てた直線の傾きと、その標準誤差
        se = math.sqrt(((q - np.polyval(g, s)) ** 2).sum() / 2.0 / ((s - s.mean()) ** 2).sum())
        print("           acceleration of the measured current (line through the four transects): %+.1f +/- %.1f N/m" % (g[0], se))
    print("\n== adjustment of the current to the local wave force: time h/(c_f U) and distance V h/(c_f U)")
    for c in ("8E", "6N"):
        r = res(c)
        if r is None:
            continue
        _, sp, cf = r.friction()
        for x in (5.72, 8.62, 11.52, 16.12):
            v, h, u, f = (r.interp(r.line(a), x) for a in (r.V, r.h, sp, cf))
            print("   %-4s x %5.2f m: h %.3f m, V %.3f m/s, U %.3f m/s, c_f %.5f  -> %4.0f s, %4.0f m" % (c, x, h, v, u, f, h / (f * u), v * h / (f * u)))


# ---------------------------------------------------------------- 図
def style(ax):
    ax.grid(True, color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        ax.spines[k].set_color(C_EDGE)
    ax.tick_params(colors=C_EDGE, labelcolor=C_MEAS, length=3)


def fig_setup():
    """(a) 水槽の平面、(b) 岸沖の断面、(c) ポンプの設定"""
    fig = plt.figure(figsize=(9.6, 6.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.08], height_ratios=[1.0, 1.0], wspace=0.24, hspace=0.34)
    ax = fig.add_subplot(gs[:, 0])
    ang = math.tan(math.radians(10.0))
    x_ch = mi.X_CH0 + 20 * mi.W_CH
    # 海浜(陸と浅い所)と、10° 傾いた導波板の内側
    ax.add_patch(Rectangle((0, mi.Y_DOWN), 3.0, mi.Y_UP - mi.Y_DOWN, fc=C_GROUND, ec="none"))
    ax.add_patch(Rectangle((3.0, mi.Y_DOWN), mi.X_MAKER - 3.0, mi.Y_UP - mi.Y_DOWN, fc=C_WATER, ec="none"))
    for x in (18.0, 21.0):
        ax.plot([x, x], [mi.Y_DOWN, mi.Y_UP], color="#84b9f3", lw=0.8)
    for y0 in (10.0, 41.0):
        ax.plot([0, 23.4], [y0, y0 + 23.4 * ang], color=C_NOTE, lw=1.0, ls=(0, (4, 2)))
    # 水路(上流・下流の端)
    for k in range(20):
        a = mi.X_CH0 + k * mi.W_CH
        for y, h in ((mi.Y_UP, 3.2), (mi.Y_DOWN - 3.2, 3.2)):
            ax.add_patch(Rectangle((a, y), mi.W_CH, h, fc="none", ec=C_EDGE, lw=0.5))
    for x in (5.0, 8.0, 11.0, 14.0):
        for y in (mi.Y_UP + 2.6, mi.Y_DOWN - 0.6):
            ax.annotate("", (x, y - 2.0), (x, y), arrowprops=dict(arrowstyle="-|>", color=C_BASIN, lw=1.3))
    # 計算の範囲、測線、造波板、波の向き
    ax.add_patch(Rectangle((0, mi.Y_DOWN), mi.X_MAKER, mi.Y_UP - mi.Y_DOWN, fc="none", ec=C_BASIN, lw=1.8))
    ax.add_patch(Rectangle((0, 26.5), mi.X_MAKER, mi.NY_BEACH * mi.DX, fc="none", ec=C_BEACH, lw=1.6))
    for y in (15, 19, 23, 27, 31, 35, 39):
        used = y in TRANSECTS
        ax.plot([3.4, 20.5], [y, y], color=C_MEAS, lw=1.1 if used else 0.6, ls="-" if used else (0, (2, 2)))
        ax.text(20.7, y, "Y%d" % y, va="center", fontsize=7.5, color=C_MEAS if used else C_NOTE)
    for k in range(4):                                                              # 造波板(報告書の図 56 から読んだ位置)と、計算で入れる仕切り
        y0 = 14.25 + 7.72 * k
        ax.plot([23.85, 23.85 - 7.62 * math.sin(math.radians(10.0))], [y0, y0 + 7.62 * math.cos(math.radians(10.0))], color=C_EDGE, lw=3.0, solid_capstyle="butt")
    for y in mi.Y_BAFFLE:
        ax.plot([mi.X_TIP, mi.X_MAKER], [y, y], color=C_BASIN, lw=1.8, solid_capstyle="butt")
    for y in (21.6, 34.0):
        ax.annotate("", (14.8, y - 5.0 * ang), (19.8, y), arrowprops=dict(arrowstyle="-|>", color=C_BEACH, lw=1.8))
    ax.text(14.4, 20.9, L("波(岸の法線から 10°)", "waves (10° from\nshore normal)"), fontsize=8, color=C_MEAS, ha="right", va="center")
    ax.annotate("", (7.2, 28.9), (7.2, 34.0), arrowprops=dict(arrowstyle="-|>", color=C_MEAS, lw=2.0))
    ax.text(7.7, 32.9, L("沿岸流", "longshore\ncurrent"), fontsize=8, va="center")
    ax.text(1.5, 21.0, L("陸", "land"), ha="center", va="center", fontsize=8)
    ax.set_xlim(-0.6, 25.2)
    ax.set_ylim(6.6, 47.4)
    ax.set_aspect("equal")
    ax.set_xlabel(L("x (m)(海浜の上端から沖へ)", "x (m), offshore from the top of the beach"))
    ax.set_ylabel(L("y (m)(上流へ)", "y (m), upstream"))
    ax.set_title(L("(a) 水槽の平面", "(a) plan of the basin"), loc="left", fontsize=9)
    ax.text(x_ch - 7.5, mi.Y_UP + 4.0, L("上流の水路(20 本)", "20 upstream channels"), fontsize=8, va="center", ha="center")
    ax.text(x_ch - 7.5, mi.Y_DOWN - 4.1, L("下流の水路とポンプ(20 台)", "20 downstream channels with pumps"), fontsize=8, va="center", ha="center")
    ax.text(0.4, 39.5, L("導波板", "wave\nguide"), fontsize=8, va="top")
    ax.annotate("", (1.6, 41.1), (1.6, 39.6), arrowprops=dict(arrowstyle="-", color=C_NOTE, lw=0.7))
    style(ax)
    ax.grid(False)
    # (b) 断面
    ax = fig.add_subplot(gs[0, 1])
    x = np.linspace(0, 23.25, 400)
    z = np.array([-mi.depth(a) for a in x])
    ax.fill_between(x, z, 0, where=z < 0, color=C_WATER, lw=0)
    ax.fill_between(x, z, -0.75, color=C_GROUND, lw=0)
    ax.plot(x, z, color=C_EDGE, lw=1.2)
    ax.plot([3.0, 23.25], [0, 0], color=C_BEACH, lw=1.0)
    for a, v, hw in zip(MEAS["8E"]["x"], MEAS["8E"]["Vavg"], MEAS["8E"]["H"]):
        if not np.isnan(hw):                                                        # 波高の測点
            ax.plot([a, a], [0, -mi.depth(a)], color=C_NOTE, lw=0.8)
        if not np.isnan(v):                                                         # 流速の測点(底から水深の 1/3)
            ax.plot(a, -mi.depth(a) * 2.0 / 3.0, "o", ms=4, color=C_MEAS)
    ax.plot([23.25, 23.25], [-0.667, 0.1], color=C_EDGE, lw=3.0)
    ax.text(22.9, 0.06, L("造波板", "wave board"), ha="right", va="center", fontsize=8)
    ax.text(10.6, -0.42, "1:30", fontsize=8, ha="center")
    ax.text(19.1, -0.665, "1:18", fontsize=8, ha="center")
    ax.set_ylim(-0.75, 0.17)
    ax.set_xlim(0, 23.8)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(L("静水面からの高さ (m)", "height above still water (m)"))
    ax.set_title(L("(b) 岸沖の断面と、試験 8E の測点", "(b) cross-shore section and the gauges of test 8E"), loc="left", fontsize=9)
    style(ax)
    # (c) ポンプの設定
    ax = fig.add_subplot(gs[1, 1])
    lab = {"8E": L("8E(不規則波)", "8E (irregular waves)"), "6N": L("6N(規則波)", "6N (regular waves)"),
           "6D": L("6D(6N より 40 % 少ない)", "6D (40 % less than 6N)"), "6J": L("6J(6N より 47 % 多い)", "6J (47 % more than 6N)")}
    for t, col, ls in (("8E", C_BASIN, "-"), ("6N", C_MEAS, "-"), ("6D", C_NOTE, (0, (2, 1.5))), ("6J", C_NOTE, (0, (6, 2)))):
        p = np.array(mi.pumps(t))
        ax.plot(p[:, 0], p[:, 1], color=col, ls=ls, lw=1.6, marker="o" if ls == "-" else None, ms=3.5, label=lab[t])
    ax.set_xlim(0, 23.8)
    ax.set_ylim(0, 0.52)
    ax.set_xlabel("x (m)")
    ax.set_ylabel(L("ポンプの設定の流速 (m/s)", "pump setting (m/s)"))
    ax.set_title(L("(c) 20 本の水路の流速の設定", "(c) velocity setting of the 20 channels"), loc="left", fontsize=9)
    ax.legend(frameon=False, fontsize=7.5, loc="upper right")
    style(ax)
    savefig(fig, "setup.svg")


def measured_v(ax, t):
    """計測の V: 4 測線の平均(丸。図から読んだ点は白抜き)と、測線の間の幅(縦の線)"""
    m = MEAS[t]
    for x, v, a, f in zip(m["x"], m["V"], m["Vavg"], m["fig"]):
        if np.isnan(a):
            continue
        if np.sum(~np.isnan(v)) > 1:
            ax.plot([x, x], [np.nanmin(v), np.nanmax(v)], color=C_MEAS, lw=1.0, zorder=4)
        ax.plot(x, a, "o", ms=5, color=C_MEAS, mfc="white" if f or np.sum(~np.isnan(v)) == 1 else C_MEAS, zorder=5)


def fig_profiles():
    """沿岸流・波高・平均水位の岸沖分布"""
    fig, axs = plt.subplots(3, 2, figsize=(9.4, 8.0), sharex=True, gridspec_kw=dict(height_ratios=[1.35, 1, 1], hspace=0.12, wspace=0.17))
    names = {"8E": L("試験 8E(不規則波)", "test 8E (irregular waves)"), "6N": L("試験 6N(規則波)", "test 6N (regular waves)")}
    for j, t in enumerate(("8E", "6N")):
        m = MEAS[t]
        for i, key in enumerate(("V", "H", "eta")):
            ax = axs[i, j]
            for c, col in ((t, C_BEACH), (t + "_basin", C_BASIN)):
                r = res(c)
                if r:
                    y = {"V": r.line(r.V), "H": 100 * r.line(r.Wh), "eta": 1000 * r.eta()}[key]
                    ok = r.line(r.h) > 0.005
                    ax.plot(r.x[ok], y[ok], color=col, lw=2.0, zorder=3)
            r = res(t + "_basin_nowave")
            if r and key == "V":                                                    # 対照: 波なし(ポンプの流れだけ)
                ok = r.line(r.h) > 0.005
                ax.plot(r.x[ok], r.line(r.V)[ok], color=C_BASIN, lw=1.5, ls=(0, (4, 2)), zorder=2)
            if key == "V":
                measured_v(ax, t)
                ax.axhline(0, color=C_EDGE, lw=0.8)
            else:
                k = ~np.isnan(m[{"H": "H", "eta": "eta"}[key]])
                ax.plot(m["x"][k], {"H": 100 * m["H"], "eta": 1000 * m["eta"]}[key][k], "o", ms=5, color=C_MEAS, zorder=5)
            style(ax)
        axs[0, j].set_title(names[t], loc="left", fontsize=9.5)
        axs[2, j].set_xlabel(L("x (m)(3.0 m が静水の汀線、23.25 m が造波板)", "x (m); still-water shoreline at 3.0 m, wave board at 23.25 m"))
    axs[0, 0].set_ylabel(L("沿岸流の流速 V (m/s)", "longshore current V (m/s)"))
    axs[1, 0].set_ylabel(L("波高 H (cm)", "wave height H (cm)"))
    axs[2, 0].set_ylabel(L("平均水位 η (mm)", "mean water level (mm)"))
    for i in range(3):
        lo = min(a.get_ylim()[0] for a in axs[i])
        hi = max(a.get_ylim()[1] for a in axs[i])
        for a in axs[i]:
            a.set_ylim(lo, hi)
    axs[0, 0].set_xlim(1.5, 23.25)
    h = [plt.Line2D([], [], color=C_MEAS, marker="o", ls="none", ms=5), plt.Line2D([], [], color=C_BEACH, lw=2), plt.Line2D([], [], color=C_BASIN, lw=2),
         plt.Line2D([], [], color=C_BASIN, lw=1.5, ls=(0, (4, 2)))]
    fig.legend(h, [L("計測", "measured"), L("計算: 帯", "computed: beach strip"), L("計算: 水槽の全体", "computed: whole basin"),
                   L("計算: 水槽の全体、波なし(ポンプだけ)", "computed: whole basin, pumps without waves")],
               loc="upper center", bbox_to_anchor=(0.5, 0.965), ncol=4, frameon=False, fontsize=8.5)
    savefig(fig, "profiles.svg")


def fig_flow():
    """水槽の計算の流れ"""
    cs = [c for c in ("2_basin", "6N_basin", "8E_basin") if res(c)]
    if not cs:
        return
    names = {"2_basin": L("(a) 試験 2: ポンプなし(規則波)", "(a) test 2: no pumping (regular)"),
             "6N_basin": L("(b) 試験 6N(規則波)", "(b) test 6N (regular)"),
             "8E_basin": L("(c) 試験 8E(不規則波)", "(c) test 8E (irregular)")}
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blue", ["#ffffff", "#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
    fig, axs = plt.subplots(1, len(cs), figsize=(3.4 * len(cs), 5.4), sharey=True, squeeze=False, gridspec_kw=dict(wspace=0.08))
    for ax, c in zip(axs[0], cs):
        r = res(c)
        sp = np.hypot(r.UL, r.VL)
        sp[r.h < 0.005] = np.nan
        e = r.dx / 2
        im = ax.imshow(sp[:, ::-1], origin="lower", extent=(r.x.min() - e, r.x.max() + e, r.y.min() - e, r.y.max() + e), cmap=cmap, vmin=0, vmax=0.5, aspect="equal")
        n = 5
        X, Y = np.meshgrid(r.x[2::n], r.y[2::n])
        U, V = r.UL[2::n, 2::n].copy(), -r.VL[2::n, 2::n]    # x は沖へ、y は上流へ
        dry = r.h[2::n, 2::n] < 0.02
        U[dry] = np.nan
        q = ax.quiver(X, Y, U, V, scale=5.0, width=0.0045, color=C_MEAS, pivot="mid")
        for y in TRANSECTS:
            ax.plot([3.4, 20.8], [y, y], color=C_NOTE, lw=0.6, ls=(0, (3, 3)))
        for y in mi.Y_BAFFLE:                                                       # 造波板の間の仕切り
            ax.plot([mi.X_TIP, mi.X_MAKER], [y, y], color=C_BASIN, lw=1.8, solid_capstyle="butt")
        ax.axvline(3.0, color=C_EDGE, lw=0.8)
        ax.set_title(names[c], loc="left", fontsize=9)
        ax.set_xlabel("x (m)")
        ax.set_facecolor(C_GROUND)
        ax.tick_params(length=3)
    axs[0, 0].set_ylabel(L("y (m)(上流へ)", "y (m), upstream"))
    axs[0, -1].quiverkey(q, 0.86, -0.13, 0.3, "0.3 m/s", labelpos="E", coordinates="axes", fontproperties={"size": 8})
    cb = fig.colorbar(im, ax=axs[0].tolist(), shrink=0.75, pad=0.02)
    cb.set_label(L("流速 (m/s)", "speed (m/s)"))
    savefig(fig, "flow.webp")


def fig_pumps():
    """ポンプの流量を変えた試験"""
    fig, axs = plt.subplots(1, 4, figsize=(11.2, 3.5), gridspec_kw=dict(width_ratios=[1.5, 1, 1, 1], wspace=0.3))
    ax = axs[0]
    reg = np.array([[num(q[k]) for k in ("Qp_Ls", "Qs_Ls", "Qr_Ls")] for q in FLOW if q["wave"] == "regular"])
    ax.plot(reg[:, 0], reg[:, 1], "o", ms=5, color=C_MEAS)
    ax.plot(reg[:, 0], reg[:, 2], "o", ms=5, color=C_MEAS, mfc="white")
    pts = [(pump_rate(c), res(c).flow_rate(27.0)[0]) for c in ("2_basin", "6D_basin", "6N_basin", "6J_basin") if res(c)]
    if pts:
        p = np.array(pts)
        ax.plot(p[:, 0], p[:, 1], color=C_BASIN, lw=2.0, marker="s", ms=5)
        ax.plot(p[:, 0], p[:, 1] - p[:, 0], color=C_BASIN, lw=2.0, marker="s", ms=5, mfc="white")
    pts = [(pump_rate(c), res(c).flow_rate(27.0)[0]) for c in ("2_basin_nobaffle", "6D_basin_nobaffle", "6N_basin_nobaffle", "6J_basin_nobaffle") if res(c)]
    if pts:                                                                         # 造波板の間の仕切りを入れない計算
        p = np.array(pts)
        ax.plot(p[:, 0], p[:, 1], color=C_THIRD, lw=1.5, marker="D", ms=5)
    ax.axhline(0, color=C_EDGE, lw=0.8)
    ax.set_xlim(-20, 740)
    ax.set_ylim(-80, 860)
    ax.set_xlabel(L("ポンプの流量 Qp (L/s)", "pumped flow rate Qp (L/s)"))
    ax.set_ylabel(L("測線 Y27 の流量 (L/s)", "flow rate at Y27 (L/s)"))
    ax.set_title(L("(a) 砕波帯の流量 Qs と、沖で戻る流量 Qr", "(a) surf-zone flow Qs and return flow Qr"), loc="left", fontsize=9)
    h = [plt.Line2D([], [], color=C_MEAS, marker="o", ls="none", ms=5), plt.Line2D([], [], color=C_MEAS, marker="o", ls="none", ms=5, mfc="white"),
         plt.Line2D([], [], color=C_BASIN, lw=2, marker="s", ms=5), plt.Line2D([], [], color=C_BASIN, lw=2, marker="s", ms=5, mfc="white"),
         plt.Line2D([], [], color=C_THIRD, lw=1.5, marker="D", ms=5)]
    ax.legend(h, [L("Qs 計測", "Qs measured"), L("Qr 計測", "Qr measured"), L("Qs 計算", "Qs computed"), L("Qr 計算", "Qr computed"),
                  L("Qs 計算、仕切りなし", "Qs computed, no baffles")], frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.08), borderaxespad=0, ncol=3,
              columnspacing=1.0, handlelength=1.6)                                  # 凡例は図の上に置く
    style(ax)
    for k, t in enumerate(("6D", "6N", "6J")):
        ax = axs[k + 1]
        pp = np.array(mi.pumps(t))
        ax.plot(pp[:, 0], pp[:, 1], color=C_NOTE, lw=1.2, ls=(0, (2, 1.5)))
        r, r0 = res(t + "_basin"), res(t + "_basin_nobaffle")
        if r0:
            ax.plot(r0.x, r0.at(r0.V, 27.0), color=C_THIRD, lw=1.5)
        if r:
            ax.plot(r.x, r.at(r.V, 27.0), color=C_BASIN, lw=2.0)
        ax.plot(Y27[t][0], Y27[t][1], "o", ms=5, color=C_MEAS)
        ax.axhline(0, color=C_EDGE, lw=0.8)
        ax.set_xlim(1.5, 23.25)
        ax.set_ylim(-0.16, 0.56)
        ax.set_xlabel("x (m)")
        ax.set_title("(%s) %s" % ("bcd"[k], {"6D": L("6D: ポンプが少ない", "6D: under-pumped"), "6N": L("6N: 決めた設定", "6N: chosen setting"), "6J": L("6J: ポンプが多い", "6J: over-pumped")}[t]), loc="left", fontsize=9)
        if k == 0:
            ax.set_ylabel(L("測線 Y27 の沿岸流 V (m/s)", "longshore current V at Y27 (m/s)"))
        style(ax)
    h = [plt.Line2D([], [], color=C_MEAS, marker="o", ls="none", ms=5), plt.Line2D([], [], color=C_NOTE, lw=1.2, ls=(0, (2, 1.5))),
         plt.Line2D([], [], color=C_BASIN, lw=2), plt.Line2D([], [], color=C_THIRD, lw=1.5)]
    axs[3].legend(h, [L("V 計測", "V measured"), L("ポンプの設定", "pump setting"), L("V 計算", "V computed"), L("V 計算、仕切りなし", "V computed, no baffles")],
                  frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1, 1.08), borderaxespad=0, ncol=2, columnspacing=1.0, handlelength=1.6)
    savefig(fig, "pumps.svg")


def fig_sensitivity():
    """試験 8E の計算の感度(帯の 3 組と、水槽全体の粗度・仕切り)"""
    groups = [(L("(a) 粗度 n(帯)", "(a) Manning n (beach)"), [("8E_n010", "0.010", "#84b9f3"), ("8E", L("0.012(基本)", "0.012 (base)"), "#257de0"), ("8E_n014", "0.014", "#0e3d7e")]),
              (L("(b) 混合とローラー(帯)", "(b) mixing and roller (beach)"), [("8E", L("基本", "base"), C_BEACH), ("8E_mix0", L("砕波の混合なし", "no breaking-induced mixing"), C_BASIN), ("8E_noroller", L("ローラーなし", "no roller"), C_THIRD)]),
              (L("(c) 数値の設定(帯)", "(c) numerical settings (beach)"), [("8E", L("基本", "base"), C_BEACH), ("8E_dyn3", "f_opening_dynamic = 3", C_BASIN), ("8E_nt40", "wf_ntheta = 40", C_THIRD)]),
              (L("(d) 粗度 n と仕切り(水槽全体)", "(d) Manning n, baffles (basin)"), [("8E_basin_n010", "0.010", "#84b9f3"), ("8E_basin", L("0.012(基本)", "0.012 (base)"), "#257de0"), ("8E_basin_n014", "0.014", "#0e3d7e"),
                                                                                             ("8E_basin_nobaffle", L("0.012、仕切りなし", "0.012, no baffles"), C_THIRD)])]
    fig, axs = plt.subplots(1, 4, figsize=(11.6, 4.0), sharey=True, gridspec_kw=dict(wspace=0.08))
    for ax, (ttl, cs) in zip(axs, groups):
        for c, lab, col in cs:
            r = res(c)
            if r:
                ax.plot(r.x, r.line(r.V), color=col, lw=2.0, label=lab)
        measured_v(ax, "8E")
        ax.axhline(0, color=C_EDGE, lw=0.8)
        ax.set_xlim(1.5, 23.25)
        ax.set_ylim(-0.17, 0.68)                                                    # 0.5 m/s より上は凡例の場所
        ax.set_yticks([0.1 * k for k in range(-1, 6)])
        ax.set_xlabel("x (m)")
        ax.set_title(ttl, loc="left", fontsize=9)
        ax.legend(frameon=False, fontsize=8, loc="upper right")
        style(ax)
    axs[0].set_ylabel(L("沿岸流の流速 V (m/s)", "longshore current V (m/s)"))
    savefig(fig, "sensitivity.svg")


def main():
    fig_setup()
    table_profiles()
    table_cases()
    table_bins()
    table_setdown()
    table_pumps()
    table_budget()
    fig_profiles()
    fig_flow()
    fig_pumps()
    fig_sensitivity()


if __name__ == "__main__":
    main()
