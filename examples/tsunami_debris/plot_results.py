#!/usr/bin/env python3
"""tsunami_debris: 計算と実験の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。README の表はこれを写したもの)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg    水槽の平面と断面、箱の配置
  wave.svg     沖の水位計の換算と、斜面・平らな面の水位・水深・流速
  track.svg    段波の先端と、箱・瓦礫の岸沖方向の位置の時間の変化
  maps.webp    瓦礫の分布と、箱の位置
  inertia.svg  箱が水より遅れる理由: 箱の群れを 1 つの剛体とみなした運動方程式
  sens.svg     感度
  bmi_track.svg・bmi_maps.svg   箱を BMI で 1 個ずつ動かした計算(make bmi)と計測の、箱の平均の位置・広がり・配置

量の定義(数表と README):
  瓦礫の位置   流動・堆積・まだ動き出していない量を合わせた分布の重心。砕石の中の量は空隙率を掛けて数える
  箱の位置     箱の中心の平均(箱 4 個・9 個は全部の平均。構成 4 は 6 回の試行の平均とばらつき)
  先端         水深が 5 mm になる位置(計算)、映像から読んだ位置(計測)
終わった計算の結果だけを扱う(result_<ケース>/H9999.bil がないものは表と図から外す。BMI の計算は result_<ケース>/drift.csv)。
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)
"""
import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon, Rectangle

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
G, RHO = 9.8, 1000.0                       # 重力加速度(計算本体と同じ)・水の密度
CONFIG = {"box1": 1, "box4": 3, "box9": 7, "box4f": 4}         # ケース → 論文の構成の番号
NAME = {"box1": L("箱 1 個", "1 box"), "box4": L("箱 4 個", "4 boxes"), "box9": L("箱 9 個", "9 boxes"),
        "box4f": L("箱 4 個と固定の箱", "4 boxes and a fixed box")}
H_FRONT = 0.005                            # 段波の先端とみなす水深 (m)
CD, CM, MU = 1.5, 1.75, 0.3                # 箱の運動方程式の抗力係数・慣性係数(1 + 付加質量係数)・床の摩擦係数。
                                           # 津波の漂流物のモデルで使われている値(Takabatake ほか 2021 の表 1 のモデル 2)
C_CALC, C_ALT, C_THIRD = "#257de0", "#f47230", "#00a47c"
C_MEAS, C_NOTE, C_GRID, C_EDGE, C_REF = "#191919", "#555555", "#dddddd", "#4d4d4d", "#8c8c8c"
C_WATER, C_GROUND, C_ROCK = "#b6d5f8", "#c9c1b3", "#a89d8a"


# ---------------------------------------------------------------- 計測
FLOW, FRONT, SURF, BOXES = (mi.read_csv(f + ".csv") for f in ("flow", "front", "surface", "boxes"))


def tracks(case):
    """箱の記録を、試行ごとの [(t, x, y), ...] の並びで返す"""
    q = BOXES["config"] == CONFIG[case]
    trial = np.nan_to_num(BOXES["trial"])
    return [[tuple(BOXES[c][q & (trial == k) & (BOXES["box"] == b)] for c in "txy") for b in np.unique(BOXES["box"][q])]
            for k in np.unique(trial[q])]


def mean_track(case, t):
    """時刻 t の箱の中心の平均: 試行ごとの x・y(試行 × 時刻)。記録の前後は端の値"""
    r = [[(np.interp(t, b[0], b[1]), np.interp(t, b[0], b[2])) for b in tr] for tr in tracks(case)]
    a = np.array(r)                                            # 試行 × 箱 × (x, y) × 時刻
    return a[:, :, 0].mean(axis=1), a[:, :, 1].mean(axis=1), a[:, :, 0], a[:, :, 1]


# ---------------------------------------------------------------- 計算
def result_dir(case):
    return os.path.join(HERE, "result_" + case)


def done(case):
    return os.path.isfile(os.path.join(result_dir(case), "H9999.bil"))


class Run:
    def __init__(self, case):
        self.case = case
        self.cfg, tag, _ = mi.parse_case(case)
        self.dir = result_dir(case)
        self.inp = os.path.join(HERE, f"input_dx{mi.parse_case(case)[2] * 100:g}" + ("_wall" if tag == "wall" else ""))
        with open(os.path.join(self.inp, "probes.csv"), encoding="utf-8") as f:
            head = dict(v.split("=") for v in f.readline()[1:].split())
            rows = [ln.strip().split(",") for ln in f if ln[0] not in "#n"]
        self.dx, self.nx, self.ny = float(head["dx"]), int(head["nx"]), int(head["ny"])
        self.x = float(head["x_west"]) + (np.arange(self.nx) + 0.5) * self.dx
        self.y = (mi.Y_S + (np.arange(self.ny) + 0.5) * self.dx)[::-1]     # ファイルの 1 行目が北
        p = [np.loadtxt(os.path.join(self.dir, "probes", f"probe{int(r[0]):04d}.csv"), delimiter=",") for r in rows]
        self.tp = p[0][:, 1] * 60.0                             # プローブの時刻 (s)
        self.gauge = {}
        for r, a in zip(rows, p):
            if r[1] != "line":
                self.gauge[r[1]] = self.gauge.get(r[1], 0.0) + float(r[2]) * a[:, 3:5]    # 水深と u
        k = [n for n, r in enumerate(rows) if r[1] == "line"]
        self.xl = np.array([float(rows[n][3]) for n in k])
        self.hl, self.ul = (np.array([p[n][:, c] for n in k]) for c in (3, 4))            # 1 列のプローブ(x × 時刻)
        self.gauge["us4"] = np.array([[np.interp(mi.GAUGES[3][1], self.xl, a) for a in f.T] for f in (self.hl, self.ul)]).T
        num = [ln.split(",") for ln in open(os.path.join(self.dir, "FILENUMBER.csv")) if ln[0] != "#"]
        self.t = np.array([float(r[2]) for r in num if int(r[0]) < 9999])
        self.no = [int(r[0]) for r in num if int(r[0]) < 9999]
        gv = np.loadtxt(os.path.join(self.inp, "gv.txt"))
        self.hbd, self.wbd = (np.array([self.field(p_, n) for n in self.no]) * gv for p_ in ("Bf", "Bd"))
        q = self.hbd + self.wbd
        self.vol = q.sum(axis=(1, 2)) * self.dx ** 2            # 瓦礫の量 (m3。家屋ストックに残る分は入らない)
        w = np.where(self.vol > 0, self.vol, np.nan) / self.dx ** 2
        px, py = q.sum(axis=1), q.sum(axis=2)
        self.cx, self.cy = (px * self.x).sum(axis=1) / w, (py * self.y).sum(axis=1) / w
        self.sx = np.sqrt((px * (self.x - self.cx[:, None]) ** 2).sum(axis=1) / w)
        self.sy = np.sqrt((py * (self.y - self.cy[:, None]) ** 2).sum(axis=1) / w)
        c = np.cumsum(px, axis=1) / w[:, None]
        self.lo, self.hi = (np.array([np.interp(f, r, self.x) if np.isfinite(r).all() else np.nan for r in c]) for f in (0.1, 0.9))
        # まだ動き出していない分(分布の出力に入らない)は、岸側の端から残りの量だけの箱が並んでいるとみなして、重心に加える
        ln = mi.N_SIDE[self.cfg] * mi.BOX
        v0 = ln * ln * mi.H_BOX
        rest = np.where(self.vol < 0.99 * v0, v0 - self.vol, 0.0)
        self.cx = (np.nan_to_num(self.cx) * self.vol + (mi.X_BOX + ln - 0.5 * rest / (ln * mi.H_BOX)) * rest) / (self.vol + rest)

    def field(self, name, n):
        a = np.fromfile(os.path.join(self.dir, f"{name}{n:04d}.bil"), "<f4").reshape(self.ny, self.nx)
        return np.where(a < -900, 0.0, a)

    def front(self):
        """段波の先端(1 列のプローブで、いちばん岸側の、水深が H_FRONT 以上の位置)"""
        out = []
        for h in self.hl.T:
            k = np.nonzero(h >= H_FRONT)[0]
            k = k[-1] if len(k) else None
            out.append(np.nan if k is None or k + 1 >= len(self.xl) else
                       self.xl[k] + self.dx * (h[k] - H_FRONT) / (h[k] - h[k + 1]))
        return np.array(out)

    def water(self, t, x):
        """時刻 t・位置 x の水深と流速(1 列のプローブから)"""
        i = np.clip(np.searchsorted(self.tp, t) - 1, 0, len(self.tp) - 2)
        w = (t - self.tp[i]) / (self.tp[i + 1] - self.tp[i])
        return [(1 - w) * np.interp(x, self.xl, f[:, i]) + w * np.interp(x, self.xl, f[:, i + 1]) for f in (self.hl, self.ul)]


# ---------------------------------------------------------------- 沖の波: 造波板の動きから計算した波
def simple_wave(x, t):
    """造波板が作る波の、位置 x の水位 (m)。静かな水に入る長波(単純波): 造波板の前の流速 U から、波速 c = c0 + U/2 と
    水位 c²/g − h が決まり、その状態が速さ c0 + 3U/2 で進む"""
    xp = FLOW["wm"]
    u = np.gradient(xp, FLOW["t"])
    c0 = np.sqrt(G * mi.SWL)
    eta = (c0 + u / 2) ** 2 / G - mi.SWL
    ta = FLOW["t"] + (x - xp) / (c0 + 1.5 * u)
    k = np.argsort(ta)
    return np.interp(t, ta[k], eta[k], left=0.0, right=0.0)


def fit_scale(col, x, t0, t1):
    """計算した波に最もよく合う換算の係数 (m/V) と、そのときの RMSE (m)"""
    q = (FLOW["t"] >= t0) & (FLOW["t"] <= t1)
    v, e = FLOW[col][q], simple_wave(x, FLOW["t"][q])
    s = (v * e).sum() / (v * v).sum()
    return s, np.sqrt(np.mean((s * v - e) ** 2)), e.max()


# ---------------------------------------------------------------- 箱の運動方程式
def raft(r, case, cd=CD, cm=CM, mu=MU, t1=58.0, dt=0.005):
    """箱の群れを 1 つの剛体とみなした、岸沖方向の運動方程式を、計算 r の流れの中で解く(時刻・位置・速さ・水の速さを返す)

      (m + (Cm − 1) m_w) dV/dt = ½ ρ Cd B d |u − V| (u − V) − Cm m_w g ∂h/∂x − μ (m − m_w) g sign(V)

    動く物体のモリソン式。m = 箱の質量、m_w = 押しのけた水の質量、B = 前面の幅、d = 水につかる深さ(喫水まで)、u = 箱の下の
    水の速さの平均。右辺は抗力、水面の傾きが押す力(付加質量を含む)、床との摩擦。箱の回転と、箱が流れに与える力は考えない。
    前の面が砕石に着いたら止める"""
    n = mi.N_SIDE[case]
    ln, m = n * mi.BOX, n * n * mi.M_BOX
    x, v, t, out = mi.X_BOX + ln / 2, 0.0, 33.0, []
    off = np.linspace(-ln / 2, ln / 2, 6 * n + 1)
    while t < t1:
        h, u = r.water(t, x + off)
        d = np.minimum(h, mi.DRAFT)
        ub = (u * d).sum() / d.sum() if d.sum() > 1e-4 else 0.0
        mw = RHO * ln * ln * d.mean()
        f = 0.5 * RHO * cd * ln * d.max() * abs(ub - v) * (ub - v) - cm * mw * G * (h[-1] - h[0]) / ln
        fr = mu * max(0.0, m - mw) * G
        a = 0.0 if v == 0.0 and abs(f) <= fr else (f - fr * np.sign(v if v != 0.0 else f)) / (m + (cm - 1.0) * mw)
        vn = v + a * dt
        if v * vn < 0.0 and abs(f) <= fr:
            vn = 0.0
        x, v = x + vn * dt, vn
        if x + ln / 2 > mi.X_ROCK:
            x, v = mi.X_ROCK - ln / 2, min(v, 0.0)
        t += dt
        out.append((t, x, v, ub))
    return np.array(out).T


def lag(run, ell, cd=CD, cm=CM):
    """一定の速さの流れに止まった状態から浮いて流される物体(流れの方向の長さ ell)が、水から遅れる距離 (m)。run = 水の進んだ距離"""
    lr = 2.0 * cm * ell / cd
    return lr * np.log(1.0 + run / lr)


# ---------------------------------------------------------------- 数表(標準出力。英語)
def rmse(a, b):
    q = np.isfinite(a) & np.isfinite(b)
    return np.sqrt(np.mean((a[q] - b[q]) ** 2))


def cross(t, y, level, t0):
    """t0 より後で、y が初めて level を超える時刻(前後の値で内挿)"""
    k = np.nonzero((t > t0) & (y > level))[0]
    if len(k) == 0 or k[0] == 0:
        return np.nan
    k = k[0]
    return t[k - 1] + (t[k] - t[k - 1]) * (level - y[k - 1]) / (y[k] - y[k - 1])


def gauge_meas(name):
    """計測の水位・水深 (m)"""
    return FLOW[name] * (mi.WG_SCALE if name.startswith("wg") else 1.0)


def gauge_calc(r, name):
    """計測の時刻での計算の水位(静水面から)・水深 (m)"""
    h = r.gauge[name][:, 0]
    return np.interp(FLOW["t"], r.tp, h - (h[0] if name.startswith("wg") else 0.0))


def table_wave(r):
    print("Table 1  water level (WG) and depth (USWG), measured / computed (case %s)" % r.case)
    for name, x, t0, t1 in (("wg2", mi.X_WG2, 21.0, 27.5), ("wg4", 9.55, 21.0, 28.5)):
        s, e, top = fit_scale(name, x, t0, t1)
        print(f"  scale of {name.upper()} fitted to the wave computed from the wavemaker motion: {s:.3f} m/V "
              f"(rmse {e:.4f} m, computed maximum {top:.3f} m)")
    print("  gauge  max (m)          time of rise (s)   rmse 24-45 s (m)  rmse 45-60 s (m)")
    t = FLOW["t"]
    for name in ("wg4", "wg6", "us3", "us4"):
        a, b, q = gauge_meas(name), gauge_calc(r, name), (t >= 24) & (t <= 45)
        lev = 0.02 if name.startswith("wg") else H_FRONT
        print(f"  {name}    {a[q].max():.3f} / {b[q].max():.3f}    {cross(t, a, lev, 22):.2f} / {cross(t, b, lev, 22):.2f}      "
              f"{rmse(a[q], b[q]):.4f}            {rmse(a[(t > 45) & (t <= 60)], b[(t > 45) & (t <= 60)]):.4f}")
    u = np.interp(t, r.tp, r.gauge["us4"][:, 1])
    deep = FLOW["us4"] > 0.02
    for lab, q in (("33.5-42 s", (t > 33.5) & (t < 42)), ("49-56 s", (t > 49) & (t < 56))):
        q = q & deep & np.isfinite(FLOW["adv2"])
        print(f"  velocity at ADV2, {lab} (measured depth > 2 cm): mean {FLOW['adv2'][q].mean():.2f} / {u[q].mean():.2f} m/s, "
              f"rmse {rmse(FLOW['adv2'][q], u[q]):.2f} m/s, n = {q.sum()}")
    us = np.interp(SURF["t"], r.tp, r.gauge["us4"][:, 1])
    print(f"  surface velocity from images, {SURF['t'][0]:.1f}-{SURF['t'][-1]:.1f} s: mean {SURF['u'].mean():.2f} / {us.mean():.2f} m/s, "
          f"rmse {rmse(SURF['u'], us):.2f} m/s")


def table_front(runs):
    xs = (31.0, 33.0, 35.0, 37.0, 39.0, 41.0)
    print("Table 2  time when the front passes x (s)")
    print("  x (m)          " + "  ".join(f"{x:5.1f}" for x in xs) + f"   mean speed from {xs[1]:g} to {xs[-1]:g} m (m/s)   computed - measured, {xs[1]:g} to {xs[-1]:g} m (s)")
    row = lambda lab, v, d: print(f"  {lab:15s}" + "  ".join(f"{q:5.2f}" for q in v)                                             # noqa: E731
                                  + f"   {(xs[-1] - xs[1]) / (v[-1] - v[1]):.2f}" + " " * 34 + d)
    a = np.array([np.interp(x, FRONT["x"], FRONT["t"]) for x in xs])
    row("measured", a, "")
    for c in ("box4", "box4_front"):
        if c in runs:
            r = runs[c]
            f = r.front()
            k = np.nonzero(np.isfinite(f) & (r.tp > 32))[0]
            b = np.array([r.tp[k][np.argmax(f[k] >= x)] for x in xs])
            row(c, b, f"{(b - a)[1:].min():+.2f} to {(b - a)[1:].max():+.2f}")


T_SHOW = (35.0, 36.0, 38.0, 40.0, 48.0, 57.0)


def summary(t, x):
    """位置の時系列から、数表に書く値(決めた時刻の位置・最も奥の位置とその時刻)"""
    return [np.interp(v, t, x) for v in T_SHOW] + [np.nanmax(x), t[np.nanargmax(x)]]


def table_track(runs):
    print("Table 3  cross-shore position of the boxes (mean) and of the debris (centroid) (m)")
    print("  case   start            " + "  ".join(f"{v:4.0f} s" for v in T_SHOW) + "   farthest (time)")
    t = np.arange(33.0, 57.01, 0.25)
    for c in CONFIG:
        x0 = mi.X_BOX + mi.N_SIDE[c] * mi.BOX / 2
        xm, ym, xb, yb = mean_track(c, t)
        s = summary(t, xm.mean(axis=0))
        print(f"  {c:6s} {x0:5.2f}  measured  " + "  ".join(f"{v:6.2f}" for v in s[:-2]) + f"   {s[-2]:.2f} ({s[-1]:.1f} s)")
        if len(xm) > 1:
            z = np.array([summary(t, v) for v in xm])
            print("                 min-max   " + "  ".join(f"{lo:.1f}-{hi:.1f}" for lo, hi in zip(z.min(axis=0)[:-1], z.max(axis=0)[:-1])))
        if c in runs:
            r = runs[c]
            z = summary(r.t, r.cx)
            print("                 computed  " + "  ".join(f"{v:6.2f}" for v in z[:-2]) + f"   {z[-2]:.2f} ({z[-1]:.1f} s)")
            print("                 distance moved by 36 s, by 38 s and to the farthest point, computed / measured: "
                  f"{(z[1] - x0) / (s[1] - x0):.2f}, {(z[2] - x0) / (s[2] - x0):.2f}, {(z[-2] - x0) / (s[-2] - x0):.2f}")
            print("                 time when the mean passes x = 37 and 39 m (s), measured / computed: "
                  + ", ".join(f"{cross(t, xm.mean(axis=0), v, 33):.2f} / {cross(r.t, r.cx, v, 33):.2f}" for v in (37.0, 39.0)))
        f = lambda v, a: np.interp(v, t, a)                    # noqa: E731
        print("                 standard deviation of the boxes at 40 and 57 s, along x / y: "
              + ", ".join(f"{np.mean([f(v, a.std(axis=0)) for a in xb]):.2f} / {np.mean([f(v, a.std(axis=0)) for a in yb]):.2f}" for v in (40, 57))
              + (" m; debris: " + ", ".join(f"{np.interp(v, r.t, r.sx):.2f} / {np.interp(v, r.t, r.sy):.2f}" for v in (40, 57)) + " m" if c in runs else ""))
        far = [(b[0][0], b[1], b[2], int(np.argmax(b[1]))) for tr in tracks(c) for b in tr]
        ang = np.array([np.degrees(np.arctan2(y[k] - y[0], x[k] - x[0])) for _, x, y, k in far])
        print(f"                 direction from the start to the farthest point: {ang.min():.1f} to {ang.max():.1f} deg, "
              f"{(np.abs(ang) <= 22.5).sum()} of {len(ang)} boxes within 22.5 deg of the x axis")
        if c in runs:
            print(f"                 debris volume at the end {r.vol[-1]:.4f} m3 (boxes {mi.N_SIDE[c] ** 2 * mi.BOX ** 2 * mi.H_BOX:.4f} m3)")
            if c == "box4f":                                   # 固定の箱の手前・わきと、背後 3 m までに残る割合
                q, x1 = (r.hbd + r.wbd).sum(axis=1), mi.FIXED[0] + mi.BOX
                print("                 share of the debris up to the shoreward face of the fixed box / within 3 m behind it: "
                      + ", ".join(f"{100 * a[r.x < x1].sum() / a.sum():.0f} / {100 * a[(r.x >= x1) & (r.x < x1 + 3.0)].sum() / a.sum():.0f} % at {v:g} s"
                                  for v in (36, 38, 40) for a in (q[np.argmin(np.abs(r.t - v))],)))


def table_speed(r):
    """箱の速さと、同じ時刻・同じ位置の計算の水の速さ"""
    print("Table 4  speed of the boxes and of the computed water at the same place and time (m/s; each box, 0.5 s steps)")
    print("  time (s)     " + "  ".join(f"{NAME_EN[c]:>14s}" for c in ("box1", "box4", "box9")))
    for a, b in ((33.5, 35), (35, 37), (37, 39), (41, 48), (48, 54)):
        s = []
        for c in ("box1", "box4", "box9"):
            v, w = [], []
            for tx in tracks(c)[0]:
                tm, xm, vm = 0.5 * (tx[0][1:] + tx[0][:-1]), 0.5 * (tx[1][1:] + tx[1][:-1]), np.diff(tx[1]) / np.diff(tx[0])
                for t, x, u in zip(tm, xm, vm):
                    if a <= t < b and x < mi.X_ROCK - 0.3:
                        h, uw = r.water(t, np.array([x]))
                        if h[0] > mi.DRAFT:
                            v.append(u)
                            w.append(uw[0])
            s.append(f"{np.mean(v):5.2f} / {np.mean(w):5.2f}")
        print(f"  {a:4.1f}-{b:4.1f}    " + "  ".join(f"{q:>14s}" for q in s))


def table_raft(runs):
    """箱の運動方程式と、計算の瓦礫の比べ。運動方程式は、標準の流れと、流れを変えた感度のケースの流れで解く"""
    cases = ("box1", "box4", "box9")
    tt, tw = np.arange(33.5, 41.01, 0.5), np.arange(33.5, 57.01, 0.5)
    m = {c: mean_track(c, tw)[0][0] for c in cases}
    err = lambda c, t, x: rmse(np.interp(tt, t, x), m[c][:len(tt)])      # noqa: E731
    print(f"Table 5  boxes as one rigid raft moved by the computed water (Cd = {CD:g}, Cm = {CM:g}, friction {MU:g}), and the computed debris")
    print("  time when the mean position passes x = 39 m (s), and rmse of the position, 33.5-41 s (m)")
    print("                                       1 box          4 boxes        9 boxes")
    row = lambda lab, v: print(f"  {lab:33s}" + "  ".join(f"{q:>13s}" for q in v))         # noqa: E731
    row("measured", [f"{cross(tw, m[c], 39.0, 33):.2f}" for c in cases])
    for lab, base in (("reference flow", ""), ("5 cm grid", "_dx5"), ("20 cm grid", "_dx20"), ("faster front", "_front"), ("n = 0.012", "_n012"),
                      ("WG2 x 0.95", "_wave95"), ("WG2 x 1.05", "_wave105"), ("wall instead of the rubble", "_wall")):
        if "box4" + base not in runs:
            continue
        d = {c: runs[c + base] for c in cases if c + base in runs}
        row(lab + ": debris", [f"{cross(d[c].t, d[c].cx, 39.0, 33):.2f} ({err(c, d[c].t, d[c].cx):.2f})" if c in d else "-" for c in cases])
        o = {c: raft(runs["box4" + base], c) for c in cases}
        row("  equation of motion", [f"{cross(o[c][0], o[c][1], 39.0, 33):.2f} ({err(c, o[c][0], o[c][1]):.2f})" for c in cases])
    print("  coefficients (reference flow) rmse of the position, 33.5-41 s (m)   farthest position (m)    position at 57 s (m)")
    print("  measured                                                  " + " / ".join(f"{m[c].max():.2f}" for c in m)
          + "    " + " / ".join(f"{m[c][-1]:.2f}" for c in m))
    for cd, cm, mu in ((CD, CM, MU), (CD, 1.5, MU), (CD, 2.0, MU), (CD, 2.75, MU), (1.2, CM, MU), (2.0, CM, MU), (CD, CM, 0.2), (CD, CM, 0.4)):
        o = {c: raft(runs["box4"], c, cd, cm, mu) for c in cases}
        print(f"  Cd {cd:<4g} Cm {cm:<5g} mu {mu:<4g}         " + " / ".join(f"{err(c, o[c][0], o[c][1]):.2f}" for c in cases)
              + "            " + " / ".join(f"{o[c][1].max():.2f}" for c in cases)
              + "    " + " / ".join(f"{np.interp(57.0, o[c][0], o[c][1]):.2f}" for c in cases))
    print("Table 5b  distance (m) a floating body lags behind steady water after the water has moved X (percent of X)")
    xs = (20.0, 100.0, 500.0, 2000.0)
    print("  length (m)   " + "  ".join(f"X = {x:5.0f} m  " for x in xs))
    for ell in (0.6, 2.0, 5.0, 10.0):
        print(f"  {ell:5.1f}        " + "  ".join(f"{lag(x, ell):5.1f} ({100 * lag(x, ell) / x:2.0f} %)" for x in xs))


def table_sens(runs):
    print("Table 6  sensitivity (4 boxes): front, depth at USWG4 and position of the debris")
    print("  case            front at 39 m (s)  max depth (m)  return flow (s)   36 s    38 s   farthest   57 s")
    q = (FLOW["t"] > 24) & (FLOW["t"] < 45)
    x4 = summary(np.arange(33, 57.01, 0.25), mean_track("box4", np.arange(33, 57.01, 0.25))[0][0])
    print(f"  measured        {np.interp(39.0, FRONT['x'], FRONT['t']):.2f}              {FLOW['us4'][q].max():.3f}          "
          f"{cross(FLOW['t'], FLOW['us4'], 0.012, 45.5):.2f}            {x4[1]:.2f}   {x4[2]:.2f}   {x4[-2]:.2f}     {x4[5]:.2f}")
    for c, r in runs.items():
        if r.cfg != "box4":
            continue
        f, z, h = r.front(), summary(r.t, r.cx), gauge_calc(r, "us4")
        k = np.nonzero(f >= 39.0)[0]
        print(f"  {c:15s} {r.tp[k[0]] if len(k) else np.nan:.2f}              {h[q].max():.3f}          {cross(FLOW['t'], h, 0.012, 45.5):.2f}"
              f"            {z[1]:.2f}   {z[2]:.2f}   {z[-2]:.2f}     {z[5]:.2f}")
    r = runs["box4"]
    k = [int(np.argmin(np.abs(r.xl - x))) for x in (mi.X_BOX + 0.1, mi.X_BOX + 0.4, mi.X_BOX + 0.7, mi.X_BOX + 1.1)]
    lev = (mi.DRAFT, 0.07, 0.08, 0.10)
    print("  reference run, water at the boxes: x (m) = " + ", ".join(f"{r.xl[i]:.2f}" for i in k) + "; largest depth (m) = "
          + ", ".join(f"{r.hl[i][r.tp > 33].max():.3f}" for i in k))
    for v in lev:
        print(f"    time when it first becomes deeper than {v:.3f} m (s): " + ", ".join(f"{cross(r.tp, r.hl[i], v, 33):.2f}" for i in k))


NAME_EN = {"box1": "1 box", "box4": "4 boxes", "box9": "9 boxes", "box4f": "4 boxes, fixed"}


# ---------------------------------------------------------------- 箱を BMI で 1 個ずつ動かした計算
class Drift:
    """bmi/python/drift_bodies.py の出力 result_<ケース>/drift.csv。x・y(水槽の座標)・angle (rad) は 箱 × 時刻"""

    def __init__(self, case):
        self.case, (self.cfg, _, dx) = case, mi.parse_case(case)
        with open(os.path.join(result_dir(case), "drift.csv"), encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        n = mi.N_SIDE[self.cfg] ** 2
        if len(rows) % n or [q["name"] for q in rows[-n:]] != [str(k + 1) for k in range(n)]:
            sys.exit(f"plot_results.py: a box left the grid in {case}")
        a = {k: np.array([float(q[k]) for q in rows]).reshape(-1, n).T for k in ("t", "x", "y", "angle")}
        self.t, self.x, self.y = a["t"][0], a["x"] + mi.geometry(dx)[0], a["y"] + mi.Y_S
        self.angle = np.radians(a["angle"])

    def at(self, t):
        """時刻 t の位置(箱 × 時刻)"""
        return [np.array([np.interp(t, self.t, q) for q in v]) for v in (self.x, self.y)]


def spread(y):
    """箱の位置の標準偏差(軸 -2 が箱)。試行が複数あれば、その平均"""
    s = np.std(y, axis=-2)
    return s if s.ndim == 1 else s.mean(axis=0)


def table_bmi(drifts):
    tw = np.arange(33.5, 57.01, 0.5)
    ts, near = (36.5, 38.0, 41.0, 57.0), {v: tw <= v for v in (38.0, 41.0)}
    print("Table 7  boxes moved one by one through BMI; bmi = drag not returned to the flow, react = drag returned")
    print("  case              39 m (s)  rmse of the mean x   rmse box by box (m)       mean x (m)          std along y (m)")
    print("                              33.5-41 s (m)        33.5-38 s   33.5-41 s     41 s    57 s        " + "    ".join(f"{v:g} s" for v in ts))
    row = lambda lab, v: print(f"  {lab:18s}" + "  ".join(v))                    # noqa: E731
    k = [int(np.argmin(np.abs(tw - v))) for v in ts]
    for cfg in ("box1", "box4", "box9", "box4f"):
        xm, _, bx, by = mean_track(cfg, tw)
        m = xm.mean(axis=0)
        far = lambda X, Y: np.sqrt((X - bx.mean(axis=0)) ** 2 + (Y - by.mean(axis=0)) ** 2)      # noqa: E731
        line = lambda x, y, e, f: [f"{cross(tw, x, 39.0, 33):5.2f}   ", f"{e:>8s}            "] \
            + [f"{np.sqrt((f[..., q] ** 2).mean()):8.2f}  " if f is not None else "       -  " for q in near.values()] \
            + [f"   {x[k[2]]:6.2f}  {x[k[3]]:6.2f}    "] + ["  ".join(f"{v:5.2f}" for v in spread(y)[k])]          # noqa: E731
        row(cfg + " measured", line(m, by, "-", far(bx, by) if len(bx) > 1 else None))
        for c, d in drifts.items():
            if d.cfg == cfg:
                x, y = d.at(tw)
                row(c, line(x.mean(axis=0), y, f"{rmse(x.mean(axis=0)[near[41.0]], m[near[41.0]]):.2f}", far(x, y)))
    print("  box4f: time (s) when a box has moved 0.3 m, and its farthest x (m); mean of the two boxes clear of / held by the fixed box")

    def pairs(tr):                                                              # 箱ごとの (t, x, y) の並び → 掛からない 2 個・掛かる 2 個
        q = np.array([(t[np.argmax(np.hypot(x - x[0], y - y[0]) > 0.3)], x.max(), y[0] + mi.BOX / 2 > mi.FIXED[1]) for t, x, y in tr])
        return [q[q[:, 2] == k, :2].mean(axis=0) for k in (0, 1)]

    fine = np.arange(33.5, 57.0, 0.01)
    q = [("measured", np.mean([pairs([(fine, np.interp(fine, t, x), np.interp(fine, t, y)) for t, x, y in tr]) for tr in tracks("box4f")], axis=0))]
    q += [(c, pairs([(fine, x, y) for x, y in zip(*d.at(fine))])) for c, d in drifts.items() if d.cfg == "box4f"]
    for lab, v in q:
        print(f"  {lab:18s}" + "   ".join(f"{a:5.2f}  {b:5.2f}" for a, b in v))


# ---------------------------------------------------------------- 図
def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


def style(ax, xlabel="", ylabel="", title=""):
    ax.grid(color=C_GRID, lw=0.6)
    ax.set_axisbelow(True)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        ax.spines[k].set_color(C_REF)
    ax.tick_params(colors=C_EDGE, length=3)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, loc="left", fontsize=9, color=C_MEAS)


def draw_boxes(ax, case, lw=0.8, number=False):
    """箱の初めの配置(固定の箱は灰色)"""
    for i in range(mi.N_SIDE[case]):
        for j in range(mi.N_SIDE[case]):
            ax.add_patch(Rectangle((mi.X_BOX + i * mi.BOX, mi.Y_BOX + j * mi.BOX), mi.BOX, mi.BOX, fc="white", ec=C_MEAS, lw=lw, zorder=4))
    if case == "box4f":
        ax.add_patch(Rectangle(mi.FIXED, mi.BOX, mi.BOX, fc=C_REF, ec=C_MEAS, lw=lw, zorder=4))


def fig_setup():
    fig = plt.figure(figsize=(9.4, 7.0))
    gs = fig.add_gridspec(3, 4, height_ratios=[2.6, 1.0, 1.75], hspace=0.42, wspace=0.28)
    ax = fig.add_subplot(gs[0, :])
    ax.add_patch(Rectangle((mi.X_WG2, mi.Y_S), mi.X_END - mi.X_WG2, mi.Y_N - mi.Y_S, fc="#e8f1fc", ec="none", zorder=0))
    ax.add_patch(Rectangle((mi.X_ROCK, mi.Y_S), mi.X_END - mi.X_ROCK, mi.Y_N - mi.Y_S, fc=C_ROCK, ec="none", zorder=1))
    for y in (mi.Y_S, mi.Y_N):
        ax.plot([17.5, mi.X_END], [y, y], color=C_EDGE, lw=2.2, solid_capstyle="butt", zorder=2)
    ax.plot([mi.X_END] * 2, [mi.Y_S, mi.Y_N], color=C_EDGE, lw=2.2, zorder=2)
    ax.plot([0, 0], [-5.2, 6.2], color=C_EDGE, lw=4, solid_capstyle="butt")
    ax.annotate("", (1.7, 5.4), (0.0, 5.4), arrowprops=dict(arrowstyle="->", color=C_EDGE))
    ax.text(1.9, 5.4, L("造波板", "wavemaker"), color=C_NOTE, ha="left", va="center", fontsize=7.5)
    for x, t in ((10.0, ""), (17.5, ""), (32.5, "")):
        ax.plot([x, x], [-5.2, 6.2], color=C_REF, lw=0.7, ls=(0, (2, 3)), zorder=1)
    x_sl = mi.SLOPES[1][0] + (mi.SWL - 0.5) * 30.0
    ax.plot([x_sl] * 2, [mi.Y_S, mi.Y_N], color=C_CALC, lw=1.0, zorder=2)
    ax.text(x_sl - 0.15, 4.2, L("汀線", "still-water line"), color=C_NOTE, ha="right", va="top", fontsize=7.5)
    for name, x, y, mk in (("WG2", mi.X_WG2, 0.98, "o"), ("WG4", 9.55, 0.55, "o"), ("WG6", 19.22, 0.56, "o"), ("USWG3", 30.68, -3.20, "D"),
                           ("USWG4, ADV2", 31.89, 0.54, "^")):
        ax.plot(x, y, mk, mfc="white", mec=C_ALT, mew=1.6, ms=6.5, zorder=5)
        if name == "USWG3":
            ax.text(x + 0.55, y, name, color=C_MEAS, ha="left", va="center", fontsize=7.5)
        elif name.startswith("USWG4"):                         # 汀線と箱に重ねない
            ax.text(x_sl + 0.35, y + 1.05, name, color=C_MEAS, ha="left", va="bottom", fontsize=7.5,
                    bbox=dict(fc="#e8f1fc", ec="none", pad=0.6), zorder=3)
        else:
            ax.text(x, y - 0.42, name, color=C_MEAS, ha="center", va="top", fontsize=7.5)
    draw_boxes(ax, "box4")
    ax.text(mi.X_BOX + 1.5, 0.75, L("箱(4 個のとき)", "boxes (4-box case)"), color=C_MEAS, va="center", fontsize=7.5)
    ax.text(42.98, 0.4, L("砕石", "rubble"), color=C_MEAS, ha="center", va="center", rotation=90, fontsize=7.5,
            bbox=dict(fc="white", ec="none", pad=1.2, alpha=0.85), zorder=6)
    ax.text(2.3, -4.55, L("青く塗った範囲が計算領域(幅 8.4 m)。水槽の幅は 26.5 m で、x = 17.5 m から岸側は仕切り壁で区切られている",
                          "shaded: computed area (8.4 m wide). The basin is 26.5 m wide and is divided by walls shoreward of x = 17.5 m"),
            color=C_NOTE, fontsize=7.5, va="center", bbox=dict(fc="white", ec="none", pad=1.0), zorder=3)
    ax.set_xlim(-1.2, 44.6)
    ax.set_ylim(-5.2, 6.2)
    ax.set_aspect("equal")
    style(ax, "", "y (m)", L("平面", "Plan"))
    ax.grid(False)
    az = fig.add_subplot(gs[1, :], sharex=ax)
    x = np.linspace(0, mi.X_END, 400)
    az.fill_between(x, mi.bed(x), mi.SWL, where=mi.bed(x) < mi.SWL, color=C_WATER, lw=0)
    az.fill_between(x, 0 * x - 0.2, mi.bed(x), color=C_GROUND, lw=0)
    az.add_patch(Rectangle((mi.X_ROCK, 1.0), mi.X_END - mi.X_ROCK, 0.42, fc=C_ROCK, ec=C_EDGE, lw=0.5))
    az.add_patch(Rectangle((mi.X_BOX, 1.0), 2 * mi.BOX, mi.H_BOX, fc="white", ec=C_MEAS, lw=0.9))
    az.text(14.6, 0.02, "1:15", ha="center", color=C_MEAS)
    az.text(25.6, 0.36, "1:30", ha="center", color=C_MEAS)
    az.text(5.0, 0.45, L(f"水深 {mi.SWL:.3f} m", f"depth {mi.SWL:.3f} m"), ha="center", va="center", color=C_MEAS)
    az.text(37.4, 0.72, L("高さ 1 m の平らな面", "flat section, 1 m high"), ha="center", color=C_MEAS)
    az.set_ylim(-0.2, 1.65)
    style(az, "x (m)", "z (m)", L("断面(縦を拡大)", "Section (vertically exaggerated)"))
    az.grid(False)
    for k, c in enumerate(("box1", "box4", "box9", "box4f")):
        a = fig.add_subplot(gs[2, k])
        draw_boxes(a, c, 1.0)
        a.set_xlim(33.9, 36.6)
        a.set_ylim(-0.1, 2.35)
        a.set_aspect("equal")
        style(a, "x (m)", "y (m)" if k == 0 else "", NAME[c])
    savefig(fig, "setup.svg")


def fig_wave(r):
    fig, axs = plt.subplots(2, 3, figsize=(9.6, 5.2))
    t = FLOW["t"]
    q = (t >= 20) & (t <= 60)
    ax = axs[0, 0]
    ax.plot(t[q], mi.WG_SCALE * FLOW["wg2"][q], color=C_MEAS, lw=1.6, label=L("記録 × 0.232 m/V", "record × 0.232 m/V"))
    k = (t >= 20) & (t <= 28.0)
    ax.plot(t[k], simple_wave(mi.X_WG2, t[k]), color=C_ALT, lw=1.6, ls="--", label=L("造波板の動きから", "from the wavemaker motion"))
    style(ax, "", L("水位 (m)", "level (m)"), "WG2 (x = 2.26 m)")
    ax.legend(frameon=False, fontsize=7.2, loc="upper right")
    for ax, name, x in ((axs[0, 1], "wg4", 9.55), (axs[0, 2], "wg6", 19.22), (axs[1, 0], "us3", 30.68), (axs[1, 1], "us4", 31.89)):
        wg = name.startswith("wg")
        ax.plot(t[q], gauge_meas(name)[q], color=C_MEAS, lw=1.6, label=L("計測", "measured"))
        ax.plot(t[q], gauge_calc(r, name)[q], color=C_CALC, lw=1.6, label=L("計算", "computed"))
        style(ax, "" if wg else L("時刻 (s)", "time (s)"), (L("水位 (m)", "level (m)") if wg else L("水深 (m)", "depth (m)")) if name in ("us3",) else "",
              f"{'WG' + name[2] if wg else 'USWG' + name[2]} (x = {x:.2f} m)")
    axs[0, 1].legend(frameon=False, fontsize=7.2, loc="upper right")
    ax = axs[1, 2]
    deep = q & (FLOW["us4"] > 0.02)
    ax.axhline(0, color=C_REF, lw=0.8)
    ax.plot(t[deep], FLOW["adv2"][deep], ".", color=C_MEAS, ms=3.5, label=L("計測(流速計 ADV2)", "measured (ADV2)"))
    ax.errorbar(SURF["t"], SURF["u"], yerr=SURF["err"], fmt="D", ms=3.6, mfc="white", mec=C_ALT, ecolor=C_ALT, lw=0.9,
                label=L("計測(水面の映像)", "measured (surface images)"))
    ax.plot(r.tp, np.where(r.gauge["us4"][:, 0] > 0.003, r.gauge["us4"][:, 1], np.nan), color=C_CALC, lw=1.6, label=L("計算", "computed"))
    ax.set_ylim(-1.9, 3.8)
    style(ax, L("時刻 (s)", "time (s)"), L("流速 (m/s)", "velocity (m/s)"), L("流速 (x = 31.89 m)", "Velocity (x = 31.89 m)"))
    ax.legend(frameon=False, fontsize=7.2, loc="lower left")
    for ax in axs.flat:
        ax.set_xlim(20, 60)
    fig.tight_layout()
    savefig(fig, "wave.svg")


def fig_track(runs):
    cases = [c for c in CONFIG if c in runs]
    fig, axs = plt.subplots(2, 2, figsize=(9.4, 6.6), sharex=True, sharey=True)
    tf, t = FRONT["t"], np.arange(33.0, 57.01, 0.25)
    for ax, c in zip(axs.flat, cases):
        r = runs[c]
        ax.axhspan(mi.X_ROCK, mi.X_END, color=C_GROUND, lw=0, zorder=0)
        f = r.front()
        ax.plot(r.tp, f, color=C_CALC, lw=1.0, ls=(0, (4, 2)), label=L("段波の先端(計算)", "front (computed)"))
        ax.plot(tf[::2], FRONT["x"][::2], "o", ms=3.4, mfc="white", mec=C_MEAS, mew=0.9, label=L("段波の先端(計測)", "front (measured)"))
        k = (r.t >= 33.5) & np.isfinite(r.lo)
        ax.fill_between(r.t[k], r.lo[k], r.hi[k], color=C_CALC, alpha=0.18, lw=0, label=L("瓦礫の 10〜90 %(計算)", "10-90 % of the debris (computed)"))
        ax.plot(r.t[k], r.cx[k], color=C_CALC, lw=2.0, label=L("瓦礫の重心(計算)", "centroid of the debris (computed)"))
        n = 0
        for tr in tracks(c):
            for b in tr:
                ax.plot(b[0], b[1], color=C_REF, lw=0.6, alpha=0.8, label=L("箱(計測。1 個ずつ)", "each box (measured)") if n == 0 else None)
                n += 1
        xm = mean_track(c, t)[0]
        ax.plot(t, xm.mean(axis=0), color=C_MEAS, lw=2.0, label=L("箱の平均(計測)", "mean of the boxes (measured)"))
        style(ax, L("時刻 (s)", "time (s)") if ax in axs[1] else "", "x (m)" if ax in axs[:, 0] else "",
              NAME[c] + (L("(計測は 6 回)", " (measured six times)") if c == "box4f" else ""))
    axs[0, 0].set_xlim(32, 58)
    axs[0, 0].set_ylim(30, mi.X_END)
    axs[0, 0].text(57.7, 42.95, L("砕石", "rubble"), ha="right", va="center", color=C_NOTE, fontsize=7.5)
    h, lab = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.07), fontsize=8)
    fig.tight_layout()
    savefig(fig, "track.svg")


def fig_maps(runs):
    cases = [c for c in ("box4", "box9", "box4f") if c in runs]
    times = (34.5, 36.0, 38.0, 42.0, 57.0)
    fig, axs = plt.subplots(len(times), len(cases), figsize=(9.2, 10.4), sharex=True, sharey=True, squeeze=False)
    im = None
    for j, c in enumerate(cases):
        r = runs[c]
        for i, tm in enumerate(times):
            ax = axs[i, j]
            k = int(np.argmin(np.abs(r.t - tm)))
            q = 100.0 * (r.hbd[k] + r.wbd[k])
            im = ax.pcolormesh(np.append(r.x - r.dx / 2, r.x[-1] + r.dx / 2), np.append(r.y + r.dx / 2, r.y[-1] - r.dx / 2),
                               np.ma.masked_less(q, 0.2), cmap="Blues", vmin=0, vmax=40, rasterized=True)
            ax.add_patch(Rectangle((mi.X_ROCK, mi.Y_S), mi.X_END - mi.X_ROCK, mi.Y_N - mi.Y_S, fc="none", ec=C_REF, lw=0.6, hatch="....", alpha=0.6))
            if c == "box4f":
                ax.add_patch(Rectangle(mi.FIXED, mi.BOX, mi.BOX, fc=C_REF, ec=C_MEAS, lw=0.8, zorder=4))
            for tr in tracks(c):
                ax.plot([np.interp(tm, b[0], b[1]) for b in tr], [np.interp(tm, b[0], b[2]) for b in tr], "s", ms=5.2 if c != "box4f" else 3.6,
                        mfc="none", mec=C_ALT, mew=1.2, zorder=5)
            ax.set_xlim(33.5, mi.X_END)
            ax.set_ylim(mi.Y_S, mi.Y_N)
            ax.set_aspect("equal")
            style(ax, "x (m)" if i == len(times) - 1 else "", "y (m)" if j == 0 else "", (NAME[c] + L("、", ", ") if i == 0 else "") + L(f"{tm:g} 秒", f"{tm:g} s"))
            ax.grid(False)
    fig.tight_layout()
    cb = fig.colorbar(im, ax=axs, orientation="horizontal", fraction=0.02, pad=0.05, aspect=45)
    cb.set_label(L("瓦礫の量(面積あたりの体積 cm。箱が並んだ所は 40 cm)。橙の四角 = 計測した箱の中心",
                   "debris volume per area (cm; 40 cm where the boxes stand). Orange squares: centres of the measured boxes"))
    savefig(fig, "maps.webp")


def fig_inertia(runs):
    r, cases = runs["box4"], ("box1", "box4", "box9")
    fig, axs = plt.subplots(2, 3, figsize=(9.6, 5.4), sharex=True, sharey="row")
    t = np.arange(33.5, 44.01, 0.5)
    for j, c in enumerate(cases):
        ax, m = axs[0, j], mean_track(c, t)[0][0]
        o = raft(r, c)
        lo, hi = (np.array([np.interp(t, *raft(r, c, cd, cm)[:2]) for cd, cm in ((2.0, CM), (CD, 2.75))]) for _ in (0, 1))
        ax.fill_between(t, lo.min(axis=0), hi.max(axis=0), color=C_ALT, alpha=0.18, lw=0, label=L("係数の幅", "range of coefficients"))
        ax.plot(o[0], o[1], color=C_ALT, lw=2.0, label=L("箱の運動方程式", "equation of motion of the boxes"))
        if "box4_front" in runs:
            of = raft(runs["box4_front"], c)
            ax.plot(of[0], of[1], color=C_ALT, lw=1.2, ls=(0, (2, 1.5)), label=L("同じ式。先端の速い流れで", "same equation, flow with the faster front"))
        ax.plot(t, m, "o", ms=4.4, mfc="white", mec=C_MEAS, mew=1.2, label=L("箱の平均(計測)", "mean of the boxes (measured)"))
        if c in runs:
            ax.plot(runs[c].t, runs[c].cx, color=C_CALC, lw=1.8, ls="--", label=L("瓦礫の重心(ENCflow)", "centroid of the debris (ENCflow)"))
        style(ax, "", "x (m)" if j == 0 else "", NAME[c])
        ax = axs[1, j]
        tm, v = 0.5 * (t[1:] + t[:-1]), np.diff(m) / np.diff(t)
        uw = []
        for a, x in zip(tm, 0.5 * (m[1:] + m[:-1])):
            h, u = r.water(a, np.array([x]))
            uw.append(u[0] if h[0] > 0.01 else np.nan)
        ax.axhline(0, color=C_REF, lw=0.8)
        ax.plot(tm, uw, color=C_CALC, lw=1.6, label=L("箱の位置の水(計算)", "water at the boxes (computed)"))
        ax.plot(o[0], o[2], color=C_ALT, lw=2.0, label=L("箱の運動方程式", "equation of motion of the boxes"))
        ax.plot(tm, v, "o", ms=4.4, mfc="white", mec=C_MEAS, mew=1.2, label=L("箱の平均(計測)", "mean of the boxes (measured)"))
        style(ax, L("時刻 (s)", "time (s)"), L("速さ (m/s)", "speed (m/s)") if j == 0 else "")
    axs[0, 0].set_xlim(33, 44)
    axs[0, 0].set_ylim(34, 43.75)
    h = {lab: q for a in (axs[1, 0], axs[0, 0]) for q, lab in zip(*a.get_legend_handles_labels())}      # 上下の段の凡例を 1 つにまとめる
    fig.legend(list(h.values()), list(h), frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.075), fontsize=8)
    fig.tight_layout()
    savefig(fig, "inertia.svg")


def fig_sens(runs):
    groups = ((L("流れの設定", "Settings of the flow"),
               (("box4_front", L("先端の遅れを減らす設定", "faster front"), C_CALC, "--"),
                ("box4_dx20", L("格子 20 cm", "20 cm grid"), C_ALT, "-"), ("box4_dx5", L("格子 5 cm", "5 cm grid"), C_THIRD, "-"),
                ("box4_n012", L("粗度 0.012", "n = 0.012"), C_ALT, "--"), ("box4_wall", L("砕石の代わりに壁", "wall instead of the rubble"), C_THIRD, "--"))),
              (L("瓦礫の設定", "Settings of the debris"),
               (("box4_crit10", L("動き始める水深 0.10 m", "starts moving at 0.10 m depth"), C_ALT, "-"),
                ("box4_nofloat", L("止まったら動かない", "never moves again"), C_THIRD, "-"),
                ("box4_slowstop", L("止まる速さなどを既定に", "default stopping rates"), C_ALT, "--"))))
    fig, axs = plt.subplots(1, 2, figsize=(9.4, 4.0), sharey=True)
    t = np.arange(33.0, 57.01, 0.25)
    for ax, (title, g) in zip(axs, groups):
        ax.axhspan(mi.X_ROCK, mi.X_END, color=C_GROUND, lw=0, zorder=0)
        ax.plot(t, mean_track("box4", t)[0][0], color=C_MEAS, lw=2.0, label=L("箱の平均(計測)", "mean of the boxes (measured)"))
        ax.plot(runs["box4"].t[1:], runs["box4"].cx[1:], color=C_CALC, lw=2.2, label=L("標準の計算", "reference run"))
        for c, lab, col, ls in g:
            if c in runs:
                ax.plot(runs[c].t[1:], runs[c].cx[1:], color=col, ls=ls, lw=1.4, label=lab)
        style(ax, L("時刻 (s)", "time (s)"), L("瓦礫の重心・箱の平均の x (m)", "x of the centroid / mean (m)") if ax is axs[0] else "", title)
        ax.set_xlim(33, 57)
        ax.set_ylim(34, mi.X_END)
        if ax is axs[0]:
            ax.legend(frameon=False, fontsize=7.4, loc="lower right")
        else:                                                  # 動かない瓦礫の線(x = 34.9・35.8 m)に重ねない
            ax.legend(frameon=False, fontsize=7.4, loc="lower left", bbox_to_anchor=(39.0, 35.85), bbox_transform=ax.transData, borderaxespad=0.0)
    fig.tight_layout()
    savefig(fig, "sens.svg")


def fig_bmi_track(runs, drifts):
    t, cases = np.arange(33.5, 57.01, 0.5), ("box1", "box4", "box9", "box4f")
    fig, axs = plt.subplots(2, 4, figsize=(9.8, 5.2), sharex=True, sharey="row", gridspec_kw=dict(height_ratios=[1.45, 1.0]))
    for j, c in enumerate(cases):
        xm, _, _, by = mean_track(c, t)
        ax = axs[0, j]
        ax.axhspan(mi.X_ROCK, mi.X_END, color=C_GROUND, lw=0, zorder=0)
        if c in runs:
            ax.plot(runs[c].t[1:], runs[c].cx[1:], color=C_CALC, lw=1.4, ls="--", label=L("瓦礫の重心(ENCflow)", "centroid of the debris (ENCflow)"))
        for k, ls, lw, lab in (("bmi", (0, (2, 1.5)), 1.3, L("箱を 1 個ずつ(反作用なし)", "box by box (no reaction)")),
                               ("react", "-", 2.0, L("箱を 1 個ずつ(反作用あり)", "box by box (with reaction)"))):
            d = drifts[c + "_" + k]
            ax.plot(d.t, d.x.mean(axis=0), color=C_ALT, lw=lw, ls=ls, label=lab)
            if c != "box1":
                axs[1, j].plot(d.t, spread(d.y), color=C_ALT, lw=lw, ls=ls)
        ax.plot(t, xm.mean(axis=0), "o", ms=3.6, mfc="white", mec=C_MEAS, mew=1.0, label=L("箱(計測)", "boxes (measured)"))
        style(ax, "", L("箱の平均の x (m)", "mean x of the boxes (m)") if j == 0 else "", NAME[c])
        if c != "box1":
            axs[1, j].plot(t, spread(by), "o", ms=3.6, mfc="white", mec=C_MEAS, mew=1.0)
        style(axs[1, j], L("時刻 (s)", "time (s)"), L("y の標準偏差 (m)", "std along y (m)") if j == 0 else "")
    axs[1, 0].text(45, 1.0, L("(1 個なので\n広がりはない)", "(one box:\nno spread)"), ha="center", va="center", color=C_NOTE, fontsize=7.5)
    axs[0, 0].text(59.6, 43.3, L("砕石", "rubble"), ha="right", va="center", color=C_NOTE, fontsize=7.5)
    axs[0, 0].set_xlim(33, 60)
    axs[0, 0].set_ylim(33.5, mi.X_END)
    axs[1, 0].set_ylim(0, 2.6)
    h, lab = axs[0, 0].get_legend_handles_labels()
    fig.legend(h[::-1], lab[::-1], frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.05), fontsize=8)
    fig.tight_layout()
    savefig(fig, "bmi_track.svg")


def fig_bmi_maps(drifts):
    rows = (("box4", (35.0, 36.5, 38.0, 41.0)), ("box9", (35.0, 36.5, 38.0, 41.0)), ("box4f", (34.5, 35.5, 36.5, 38.0)))
    fig, axs = plt.subplots(len(rows), 4, figsize=(9.8, 7.4), sharex=True, sharey=True)
    for i, (c, times) in enumerate(rows):
        d, n = drifts[c + "_react"], mi.N_SIDE[c]
        col = {2: (C_CALC, C_ALT), 3: (C_CALC, C_THIRD, C_ALT)}[n]            # 初めに並んだ列(沖側から)の色
        for j, tm in enumerate(times):
            ax = axs[i, j]
            ax.add_patch(Rectangle((mi.X_ROCK, mi.Y_S), mi.X_END - mi.X_ROCK, mi.Y_N - mi.Y_S, fc=C_GROUND, ec="none", zorder=0))
            if c == "box4f":
                ax.add_patch(Rectangle(mi.FIXED, mi.BOX, mi.BOX, fc=C_REF, ec=C_MEAS, lw=0.8, zorder=4))
            ang = [np.interp(tm, d.t, q) for q in d.angle]
            for b, (x, y) in enumerate(zip(*d.at(tm))):
                co, si, h = np.cos(ang[b]), np.sin(ang[b]), mi.BOX / 2
                ax.add_patch(Polygon([(x + h * (co * p - si * q), y + h * (si * p + co * q)) for p, q in ((1, 1), (-1, 1), (-1, -1), (1, -1))],
                                     closed=True, fc="white", ec=col[b // n], lw=1.6, zorder=3))
            for tr in tracks(c):
                for b, (tb, x, y) in enumerate(tr):
                    ax.plot(np.interp(tm, tb, x), np.interp(tm, tb, y), "o", ms=4.0 if c != "box4f" else 3.2, color=col[b // n], mec="white", mew=0.5, zorder=5)
            ax.set_xlim(33.6, 43.2)
            ax.set_ylim(mi.Y_S, mi.Y_N)
            ax.set_aspect("equal")
            style(ax, "x (m)" if i == len(rows) - 1 else "", "y (m)" if j == 0 else "",
                  (NAME[c] + L("、", ", ") if j == 0 else "") + L(f"{tm:g} 秒", f"{tm:g} s"))
            ax.grid(False)
    h = [Patch(fc="white", ec=C_EDGE, lw=1.6, label=L("箱(計算。反作用あり)", "box (computed, with reaction)")),
         Line2D([], [], ls="", marker="o", ms=5, color=C_EDGE, label=L("箱の中心(計測。固定の箱がある配置は 6 回)", "box centre (measured; six trials with the fixed box)")),
         Patch(fc=C_REF, ec=C_MEAS, lw=0.8, label=L("固定の箱", "fixed box")), Patch(fc=C_GROUND, ec="none", label=L("砕石", "rubble"))]
    fig.legend(handles=h, frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.035), fontsize=8)
    fig.tight_layout()
    savefig(fig, "bmi_maps.svg")


def main():
    runs = {c: Run(c) for c in mi.CASES + mi.SENS if done(c)}
    drifts = {c: Drift(c) for c in mi.BMI if os.path.isfile(os.path.join(result_dir(c), "drift.csv"))}
    if "box4" not in runs:
        sys.exit("plot_results.py: result_box4 is missing (make run)")
    r = runs["box4"]
    table_wave(r)
    table_front(runs)
    table_track(runs)
    table_speed(r)
    table_raft(runs)
    table_sens(runs)
    table_bmi(drifts)
    fig_setup()
    fig_wave(r)
    fig_track(runs)
    fig_maps(runs)
    fig_inertia(runs)
    fig_sens(runs)
    if all(f"{c}_{k}" in drifts for c in CONFIG for k in ("bmi", "react")):
        fig_bmi_track(runs, drifts)
        fig_bmi_maps(drifts)


if __name__ == "__main__":
    main()
