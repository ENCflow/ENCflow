#!/usr/bin/env python3
"""dambreak_bend: 計算と計測の比べ(図と数表)

  python3 plot_results.py        日本語の図(figs/)と数表(標準出力。英語。英語版の README の表はこれを写したもの、
                                 日本語の README の表はその訳)
  python3 plot_results.py en     英語の図(en/figs/)と同じ数表

  setup.svg      水路の配置(平面と、外側の壁に沿う縦断)と計測の位置
  profiles.svg   外側の壁に沿う水面の縦断形(t = 3・5・7・14 s。計測は論文の図 9)
  fronts.svg     前縁と、上流へ遡る段波の位置と時刻(計測は論文の図 11・18 と図 9)
  map.webp       水深の分布(t = 3・5・7・14 s)
  bend.webp      曲がりの流速の分布(t = 7 s。基本と、側壁の摩擦を入れたもの)
  velocity.svg   曲がりの下流の横断と、上流の軸に沿う流速の大きさ(t = 7 s。計測は論文の図 10)
  sens.svg       感度: 格子・向き・設定を変えた、t = 7 s の水面の縦断形

指標の定義(数表と README):
  外側の壁の縦断   水路の外側(南と東)の壁に接するセルの水面。x は貯水槽の上流端から壁に沿う距離(論文の図 9 の横軸)
  窓の水位の差     カメラの窓 1〜6 ごとに、計測の線と同じ x の計算の水面を引いた差の、線に沿う平均(線の x の幅で重みを
                   つける)。段波が窓の中にある所は、位置のずれが大きく効く
  段波の位置       縦断形を曲がりから上流へたどり、水面が Z_BORE を初めて下回る x
  前縁の到達       軸の上の点で水深が初めて H_FRONT 以上になる時刻(記録の時刻の間を直線で内挿)
  段波の到達       軸の上の点で、後の T_MEAN の平均の水深と前の T_MEAN の平均の水深の差が最も大きい時刻(前縁が過ぎてから
                   1.5 s より後)。差が DH_BORE に満たない点は、段波が急な立ち上がりとして残っていないので数えない
  貯水槽の流出     貯水槽の水量の減る速さを、水路の幅 × 限界流の単位幅流量 (2/3)^1.5 √g E^1.5 で割った比。E = 貯水槽の
                   平均の水面の高さ(水路の床から)
  遅い区域の幅     横断で、内側の壁から、流速の大きさが V_SLOW を初めて超えるまでの距離
  隅の逆流         外側の隅(一辺 CORNER の正方形)の中の、壁に沿って逆向き(南向き)の流速の最大
終わった計算の結果だけを扱う(H9999 がないものは表と図から外す)。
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


# 色: 計測 = 黒、基本 = 青、側壁の摩擦 = 橙、ほかの感度 = 緑・黄・桃(この順)
C_MEAS, C_BASE, C_WALLF = "#191919", "#257de0", "#f47230"
C_SENS = ("#00b894", "#f2a600", "#ee7fac")
C_EDGE, C_WATER, C_GRID, C_NOTE = "#4d4d4d", "#dcebfa", "#dddddd", "#555555"
C_BAND, C_GATE = "#c9c9c9", "#c0392b"

TIMES = (3.0, 5.0, 7.0, 14.0)              # 論文の図 9 の時刻 (s)
T_VEL = 7.0                                # 論文の図 10 の時刻 (s)
WINDOWS = (1, 2, 3, 4, 5, 6)               # カメラの窓
Z_BORE = 0.11                              # 段波の位置を決める水面の高さ (m)
T_MEAN, DH_BORE = 0.5, 0.02                # 段波の到達を決める、前後の平均の時間 (s) と水深の差の下限 (m)
H_FRONT = 0.005                            # 前縁の到達を決める水深 (m)
V_SLOW = 0.70                              # 遅い区域の流速の上限 (m/s。論文の図 10 の濃淡の帯の境)
CORNER = 0.25                              # 外側の隅の範囲 (m)
Q_WINDOW = (2.0, 8.0)                      # 貯水槽の流出の比を平均する時間 (s)
G = 9.8
CASES = ("bend", "bend_wall", "bend_nu", "bend_fv0", "bend_ov0", "bend_n3", "bend_n6", "bend_n12", "bend_n48",
         "bend_r30", "bend_h20", "straight")
NAME = {"bend": L("基本", "base"), "bend_wall": L("側壁の摩擦を入れる", "side-wall friction"),
        "bend_nu": L("拡散項を入れる", "diffusion term"), "bend_fv0": "f_front_velocity = 0",
        "bend_ov0": "f_overfall = 0", "bend_n3": L("幅 3 セル(16.5 cm)", "3 cells (16.5 cm)"),
        "bend_n6": L("幅 6 セル(8.25 cm)", "6 cells (8.25 cm)"), "bend_n12": L("幅 12 セル(4.12 cm)", "12 cells (4.12 cm)"),
        "bend_n48": L("幅 48 セル(1.03 cm)", "48 cells (1.03 cm)"), "bend_r30": L("30° 回す", "rotated by 30°"),
        "bend_h20": L("初めの水面 0.20 m", "initial level 0.20 m"), "straight": L("直線の水路", "straight channel")}


def savefig(fig, name):
    os.makedirs(FIGS, exist_ok=True)
    path = os.path.join(FIGS, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=130, bbox_inches="tight")
    else:                        # リポジトリの外: .webp の名前でも PNG で描く(非可逆の WebP にしない)
        fig.savefig(os.path.splitext(path)[0] + ".png", dpi=130, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 計測
def read_csv(path):
    """CSV(# の行を飛ばし、1 行目が列名)を列名 → 値の並びの辞書で返す(数値でない列は文字列)"""
    with open(path, encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
    cols = lines[0].split(",")
    rows = [ln.split(",") for ln in lines[1:] if ln]
    out = {}
    for k, c in enumerate(cols):
        vals = [r[k] for r in rows]
        try:
            out[c] = np.array([float(v) for v in vals])
        except ValueError:
            out[c] = np.array(vals)
    return out


PROF = read_csv(os.path.join(mi.DATA, "profiles.csv"))
FRONT = read_csv(os.path.join(mi.DATA, "fronts.csv"))
VEL = read_csv(os.path.join(mi.DATA, "velocity.csv"))


def measured_lines(t, window=None):
    """時刻 t の計測の縦断形の線 [(窓の番号, x, z)](窓 3a・3b のように切れた線は別の線)"""
    out = []
    for w in dict.fromkeys(PROF["window"]):
        s = (PROF["t_s"] == t) & (PROF["window"] == w)
        if s.any() and (window is None or int(w[0]) == window):
            out.append((int(w[0]), PROF["x_m"][s], PROF["z_m"][s]))
    return out


def measured_events(kind):
    """前縁(front)か段波(bore)の (ゲートからの距離, 時刻)"""
    s = FRONT["kind"] == kind
    return FRONT["x_m"][s], FRONT["t_s"][s]


def bore_position(x, z, start):
    """縦断形 (x, z) を x = start から上流へたどり、水面が Z_BORE を初めて下回る x(なければ nan)"""
    k = np.nonzero(x <= start)[0]
    if len(k) == 0 or z[k[-1]] < Z_BORE:
        return np.nan
    for i in range(k[-1], 0, -1):
        if z[i - 1] < Z_BORE:
            return x[i - 1] + (Z_BORE - z[i - 1]) * (x[i] - x[i - 1]) / (z[i] - z[i - 1])
    return np.nan


def measured_bore(t):
    """計測の縦断形の段波の位置(t = 3・5・7 s は窓 3、14 s は窓 1 の線を、下流の端からたどる)"""
    lines = measured_lines(t, 1 if t > 10 else 3)
    x, z = np.concatenate([q[1] for q in lines]), np.concatenate([q[2] for q in lines])
    return bore_position(x, z, x.max())


# 計算の段波をたどり始める x (m)。t = 3・5・7 s は曲がりの中、14 s は上流の区間の、段波が過ぎた所
BORE_START = {3.0: 6.60, 5.0: 6.40, 7.0: 6.40, 14.0: 5.00}


def model_bore(case, t):
    """計算の縦断形の段波の位置。水路の全体が Z_BORE より高ければ(段波がゲートに着いた後)ゲートの位置 L_RES"""
    x, z = wall_profile(case, t)
    if (z[x <= BORE_START[t]] >= Z_BORE).all():
        return mi.L_RES
    return bore_position(x, z, BORE_START[t])


# ---------------------------------------------------------------- 計算
def result_dir(case):
    return os.path.join(HERE, f"result_{case}")


def finished(case):
    return os.path.isfile(os.path.join(result_dir(case), "H9999.bil"))


def file_index(case, t):
    """時刻 t (s) の分布の出力の番号"""
    for ln in open(os.path.join(result_dir(case), "FILENUMBER.csv")).read().splitlines()[1:]:
        f = ln.split(",")
        if int(f[0]) < 9998 and abs(float(f[2]) - t) < 1e-6:
            return int(f[0])
    sys.exit(f"plot_results.py: case {case} has no output at t = {t} s")


def read_map(case, name, t):
    """分布(行 0 が南)。name = H・u・v(u・v は格子の向き。v は北が正)"""
    g = mi.layout(case)
    a = np.fromfile(os.path.join(result_dir(case), f"{name}{file_index(case, t):04d}.bil"),
                    dtype="<f4").reshape(g.ny, g.nx)[::-1].astype(float)
    return -a if name == "v" else a


def velocity(case, t):
    """実験の座標の向きの流速 (U, V)"""
    g = mi.layout(case)
    u, v = read_map(case, "u", t), read_map(case, "v", t)
    return g.c * u + g.s * v, -g.s * u + g.c * v


def sample(case, field, points):
    """実験の座標の点の並びで、分布を双 1 次で読む(領域の外のセルは使わない)"""
    g = mi.layout(case)
    out = []
    for X, Y in points:
        cells = g.cells_around(X, Y)
        out.append(sum(w * field[j, i] for i, j, w in cells) if cells else np.nan)
    return np.array(out)


_WALL = {}


def wall_points(case):
    """外側の壁に接するセルの中心を通る線の (貯水槽の上流端から壁に沿う距離, 点の並び)"""
    g = mi.layout(case)
    key = id(g)
    if key not in _WALL:
        d = g.dx / 2
        x = np.arange(mi.L_RES + d, mi.X_IN + mi.W if g.bend else mi.L_RES + mi.S_END, g.dx)
        pts, s = [(v, mi.Y_CH + d) for v in x], list(x)
        if g.bend:
            y = np.arange(mi.Y_CH + 3 * d, mi.Y_IN + mi.L_DN, g.dx)
            pts += [(mi.X_IN + mi.W - d, v) for v in y]
            s += list(mi.X_IN + mi.W + (y - mi.Y_CH))
        _WALL[key] = (np.array(s), pts)
    return _WALL[key]


def wall_profile(case, t):
    """外側の壁に沿う水面の縦断形 (x, z)。水路の床は水平で高さ 0 なので、水面の高さは水深に等しい"""
    s, pts = wall_points(case)
    return s, sample(case, read_map(case, "H", t), pts)


_PROBE = {}


def probe_series(case):
    """軸の上の点の (距離の並び, 時刻の並び, 水深の配列[点, 時刻])"""
    if case not in _PROBE:
        pr = read_csv(os.path.join(HERE, mi.input_name(case), "probes.csv"))
        s = np.unique(pr["s"])
        t, h = None, None
        for no, sk, w in zip(pr["no"], pr["s"], pr["w"]):
            d = np.loadtxt(os.path.join(result_dir(case), "probes", f"probe{int(no):04d}.csv"), delimiter=",",
                           comments="#", ndmin=2)
            if h is None:
                t, h = d[:, 1] * 60.0, np.zeros((len(s), len(d)))
            h[np.searchsorted(s, sk)] += w * d[:, 3]
        _PROBE[case] = (s, t, h)
    return _PROBE[case]


def front_curve(case):
    """前縁の到達時刻 (距離, 時刻)"""
    s, t, h = probe_series(case)
    out = np.full(len(s), np.nan)
    for k in range(len(s)):
        i = np.nonzero(h[k] >= H_FRONT)[0]
        if len(i) and i[0] > 0:
            a, b = h[k, i[0] - 1], h[k, i[0]]
            out[k] = t[i[0] - 1] + (H_FRONT - a) / (b - a) * (t[i[0]] - t[i[0] - 1])
    return s, out


def bore_curve(case):
    """曲がりの中心より上流の軸の点で、段波が着いた時刻 (距離, 時刻)。急な立ち上がりがない点は nan"""
    s, t, h = probe_series(case)
    tf = front_curve(case)[1]
    dt = t[1] - t[0]
    m = int(round(T_MEAN / dt))
    j = np.arange(m, len(t) - m + 1)                     # 区切り: j - m 〜 j - 1 が前、j 〜 j + m - 1 が後
    c = np.concatenate([np.zeros((len(s), 1)), np.cumsum(h, axis=1)], axis=1)
    keep = s <= mi.L_UP
    out = np.full(len(s), np.nan)
    for k in np.nonzero(keep & ~np.isnan(tf))[0]:
        d = (c[k, j + m] - 2 * c[k, j] + c[k, j - m]) / m
        d[t[j - 1] < tf[k] + 1.5] = -1.0
        i = int(np.argmax(d))
        if d[i] >= DH_BORE:
            out[k] = t[j[i]] - dt / 2
    return s[keep], out[keep]


def at(curve, x):
    """点の並びの値を x で内挿する(両隣のどちらかに値がなければ nan)"""
    s, v = curve
    k = int(np.clip(np.searchsorted(s, x), 1, len(s) - 1))
    return v[k - 1] + (x - s[k - 1]) / (s[k] - s[k - 1]) * (v[k] - v[k - 1])


def window_diff(case, t, window):
    """窓の計測の線に沿う (計測の平均の水位, 計算 − 計測の平均)。x の幅で重みをつける"""
    xs, zs = wall_profile(case, t)
    w, zm, d = [], [], []
    for _, x, z in measured_lines(t, window):
        for k in range(len(x) - 1):                      # 折れ線の区間を 2 mm おきに刻む
            n = max(1, int(abs(x[k + 1] - x[k]) / 0.002))
            f = (np.arange(n) + 0.5) / n
            xx, zz = x[k] + f * (x[k + 1] - x[k]), z[k] + f * (z[k + 1] - z[k])
            w += [abs(x[k + 1] - x[k]) / n] * n
            zm += list(zz)
            d += list(np.interp(xx, xs, zs) - zz)
    if not w:
        return np.nan, np.nan
    return np.average(zm, weights=w), np.average(d, weights=w)


def outflow_ratio(case):
    """貯水槽の流出の、限界流に対する比(Q_WINDOW の平均)"""
    g = mi.layout(case)
    ts = np.arange(Q_WINDOW[0], Q_WINDOW[1] + 0.5)
    vol = np.array([read_map(case, "H", t)[g.is_res].sum() * g.dx ** 2 for t in ts])
    e = vol / (g.is_res.sum() * g.dx ** 2) + mi.Z_RES
    q = (vol[0] - vol[-1]) / (ts[-1] - ts[0])
    qc = np.mean((2.0 / 3.0) ** 1.5 * np.sqrt(G) * ((e[1:] + e[:-1]) / 2) ** 1.5) * mi.W
    return q / qc


def section(case, line, fixed):
    """流速の大きさの断面 (X, |V|)。line = across(曲がりの下流の横断)・axis(上流の軸)。どちらも X の向き"""
    g = mi.layout(case)
    a, b = (mi.X_IN, mi.X_IN + mi.W) if line == "across" else (5.0, mi.X_IN + mi.W)
    n = int(round((b - a) / g.dx))
    x = b - (np.arange(n)[::-1] + 0.5) * g.dx
    U, V = velocity(case, T_VEL)
    return x, sample(case, np.hypot(U, V), [(v, fixed) for v in x])


def slow_width(x, v):
    """内側の壁から、流速が V_SLOW を初めて超えるまでの距離"""
    k = int(np.argmax(v > V_SLOW))
    if k == 0:
        return max(x[0] - mi.X_IN, 0.0) if v[0] > V_SLOW else np.nan
    return x[k - 1] + (V_SLOW - v[k - 1]) * (x[k] - x[k - 1]) / (v[k] - v[k - 1]) - mi.X_IN


def measured_section(line, fixed):
    s = (VEL["line"] == line) & (np.abs(VEL["fixed_m"] - fixed) < 1e-6)
    return VEL["from_m"][s], VEL["to_m"][s], VEL["v_min"][s], VEL["v_max"][s]


def corner_reverse(case):
    """外側の隅の、南向き(上流の側へ戻る向き)の流速の最大 (m/s)"""
    g = mi.layout(case)
    V = velocity(case, T_VEL)[1]
    m = g.is_channel & (g.X > mi.X_IN + mi.W - CORNER) & (g.Y < mi.Y_CH + CORNER)
    return max(0.0, -V[m].min())


# ---------------------------------------------------------------- 数表
def num(v):
    """小数 2 桁(値がない所は -)"""
    return f"{'-':>6s}" if np.isnan(v) else f"{v:6.2f}"


def tables():
    cases = [c for c in CASES if finished(c)]
    print(f"== Arrival of the front at the points on the channel axis (first time h >= {1000 * H_FRONT:g} mm, s)")
    xf, tf = measured_events("front")
    print("distance from the gate (m) " + " ".join(f"{x:6.2f}" for x in xf))
    print(f"{'measured':26s} " + " ".join(f"{t:6.2f}" for t in tf))
    for c in cases:
        cv = front_curve(c)
        print(f"{c:26s} " + " ".join(f"{at(cv, x):6.2f}" for x in xf))
    print()
    print(f"== Position of the receding bore on the outer wall (level {Z_BORE:g} m, distance from the upstream end of the "
          "reservoir, m; gate: the bore has reached the gate, -: no bore above this level)")
    print("time (s)                   " + " ".join(f"{t:6.0f}" for t in TIMES))
    print(f"{'measured (Fig. 9)':26s} " + " ".join(f"{measured_bore(t):6.2f}" for t in TIMES))
    for c in cases:
        if c != "straight":
            print(f"{c:26s} " + " ".join(("  gate" if model_bore(c, t) == mi.L_RES else num(model_bore(c, t)))
                                         for t in TIMES))
    print()
    print(f"== Arrival of the receding bore at the points on the axis (largest rise of the "
          f"{T_MEAN:g}-s mean depth; -: less than {1000 * DH_BORE:g} mm, s)")
    xb, tb = measured_events("bore")
    print("distance from the gate (m) " + " ".join(f"{x:6.2f}" for x in xb))
    print(f"{'measured (Fig. 18)':26s} " + " ".join(f"{t:6.2f}" for t in tb))
    for c in cases:
        if c != "straight":
            cv = bore_curve(c)
            print(f"{c:26s} " + " ".join(num(at(cv, x)) for x in xb))
    print()
    print("== Water level on the outer wall: model - measured, mean over each camera window (mm)")
    cols = [(t, w) for t in TIMES for w in WINDOWS if measured_lines(t, w)]
    print("time-window                " + " ".join(f"{f'{t:.0f}s-{w}':>5s}" for t, w in cols) + "  mean|d|")
    print(f"{'measured level (mm)':26s} " + " ".join(f"{1000 * window_diff('bend', t, w)[0]:5.0f}" for t, w in cols))
    for c in cases:
        if c != "straight":
            d = np.array([1000 * window_diff(c, t, w)[1] for t, w in cols])
            print(f"{c:26s} " + " ".join(f"{v:+5.0f}" for v in d) + f"  {np.abs(d).mean():7.1f}")
    print()
    print(f"== Outflow from the reservoir / critical flow for its level ({Q_WINDOW[0]:g}-{Q_WINDOW[1]:g} s); speed at "
          f"t = {T_VEL:g} s: width of the slow zone (< {V_SLOW:g} m/s) from the inner wall at Y = 1.2 and 1.4 m (m), mean "
          "speed upstream of the bore (axis, X = 5.13-5.45 m, m/s), largest reverse flow in the outer corner (m/s)")
    print(f"{'':26s} outflow  slow1.2  slow1.4  upstream  corner")
    ms = []
    for y in (1.2, 1.4):
        a, b, lo, hi = measured_section("across", y)
        ms.append(a[np.nonzero(lo >= V_SLOW)[0][0]] - mi.X_IN)
    a, b, lo, hi = measured_section("axis", 0.69)
    k = b <= 5.451
    print(f"{'measured':26s}       -  {ms[0]:7.2f}  {ms[1]:7.2f}  {lo[k].min():.2f}-{hi[k].max():.2f}  "
          "slow recirculation (values not given)")
    for c in cases:
        if c == "straight":
            print(f"{c:26s} {outflow_ratio(c):7.2f}")
            continue
        w12, w14 = slow_width(*section(c, "across", 1.2)), slow_width(*section(c, "across", 1.4))
        x, v = section(c, "axis", 0.69)
        s = (x > 5.13) & (x < 5.45)
        print(f"{c:26s} {outflow_ratio(c):7.2f}  {w12:7.2f}  {w14:7.2f}  {v[s].mean():8.2f}  {corner_reverse(c):6.2f}")


# ---------------------------------------------------------------- 図
def style(ax):
    ax.grid(lw=0.5, color=C_GRID)
    ax.set_axisbelow(True)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)


def draw_walls(ax, lw=1.2):
    """水路と貯水槽の輪郭(平面)"""
    xo, yo, ye = mi.X_IN + mi.W, mi.Y_CH, mi.Y_IN + mi.L_DN
    ax.plot([mi.L_RES, mi.L_RES, 0, 0, mi.L_RES, mi.L_RES, xo, xo], [yo + mi.W, mi.W_RES, mi.W_RES, 0, 0, yo, yo, ye],
            color=C_EDGE, lw=lw, solid_joinstyle="miter", zorder=5)
    ax.plot([mi.L_RES, mi.X_IN, mi.X_IN], [mi.Y_IN, mi.Y_IN, ye], color=C_EDGE, lw=lw, solid_joinstyle="miter",
            zorder=5)


def dim(ax, p, q, text, off=(0, 0), **kw):
    """寸法線"""
    ax.annotate("", p, q, arrowprops=dict(arrowstyle="<->", lw=0.6, color=C_NOTE, shrinkA=0, shrinkB=0))
    ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], text, fontsize=7.5, color=C_NOTE, ha="center",
            va="center", **kw)


def window_span(w):
    """窓の x の範囲(4 つの時刻の計測の線の全体)"""
    x = np.concatenate([q[1] for t in TIMES for q in measured_lines(t, w)])
    return x.min(), x.max()


def on_wall(x):
    """外側の壁に沿う距離 → 平面の点"""
    xo = mi.X_IN + mi.W
    return (x, mi.Y_CH) if x <= xo else (xo, mi.Y_CH + x - xo)


def fig_setup():
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(7.8, 7.4), height_ratios=(3.6, 1), layout="constrained")
    ax.add_patch(Rectangle((0, 0), mi.L_RES, mi.W_RES, fc=C_WATER, ec="none"))
    draw_walls(ax, 1.6)
    ax.plot([mi.L_RES] * 2, [mi.Y_CH, mi.Y_IN], color=C_GATE, lw=2.4, zorder=6, solid_capstyle="butt",
            label=L("ゲート(瞬時に開く)", "gate (opened suddenly)"))
    ax.text(mi.L_RES / 2, 1.45, L("貯水槽\n床は水路より 0.33 m 低い\n水面は水路の床から 0.25 m",
                                  "reservoir\nbed 0.33 m below the channel\nlevel 0.25 m above the channel bed"),
            ha="center", va="center", fontsize=8)
    for w in WINDOWS:
        p, q = (on_wall(v) for v in window_span(w))
        o = 0.07
        dx, dy = (0, -o) if p[1] == q[1] else (o, 0)
        ax.plot([p[0] + dx, q[0] + dx], [p[1] + dy, q[1] + dy], color=C_BASE, lw=3.2, solid_capstyle="butt", zorder=6,
                label=L("水面の計測(カメラの窓 1〜6)", "water level (camera windows 1-6)") if w == 1 else None)
        ax.text((p[0] + q[0]) / 2 + 2.5 * dx, (p[1] + q[1]) / 2 + 2.5 * dy, str(w), color=C_MEAS, fontsize=8.5,
                ha="center", va="center")
    g = mi.layout("bend")
    ax.plot(*zip(*[g.axis_point(s) for s in np.linspace(0, mi.S_END, 400)]), color=C_NOTE, lw=0.6, ls=(0, (6, 3, 1, 3)))
    ax.plot(*zip(*[g.axis_point(s) for s in measured_events("front")[0]]), "D", ms=5.5, mfc="white", mec=C_MEAS, mew=1.1,
            zorder=7, ls="none", label=L("前縁の到達時刻(7 点)", "arrival of the front (7 points)"))
    ax.plot([5.10, 5.10, 6.80, 6.80], [mi.Y_CH, 1.60, 1.60, mi.Y_CH], color=C_WALLF, lw=1.1, ls=(0, (4, 2)), zorder=4,
            label=L("表面の流速の分布(t = 7 s)", "surface velocity (t = 7 s)"))
    ax.annotate("", (mi.X_IN + mi.W / 2, 4.22), xytext=(mi.X_IN + mi.W / 2, mi.Y_IN + mi.L_DN),
                arrowprops=dict(arrowstyle="->", lw=1.0, color=C_MEAS))
    ax.text(mi.X_IN + mi.W + 0.08, 4.05, L("自由落下", "free fall"), fontsize=8, va="center")
    dim(ax, (0, 2.60), (mi.L_RES, 2.60), "2.39 m", (0, 0.12))
    dim(ax, (-0.16, 0), (-0.16, mi.W_RES), "2.44 m", (-0.13, 0), rotation=90)
    dim(ax, (mi.L_RES, 1.12), (mi.X_IN, 1.12), "3.92 m", (0, 0.12))
    dim(ax, (6.05, mi.Y_IN), (6.05, mi.Y_IN + mi.L_DN), "2.92 m", (-0.13, 0.1), rotation=90)
    dim(ax, (mi.X_IN, 3.45), (mi.X_IN + mi.W, 3.45), "0.495 m", (0.62, 0))
    dim(ax, (2.20, 0), (2.20, mi.Y_CH), "0.445 m", (-0.40, 0.0))
    ax.set_xlim(-0.45, 7.75)
    ax.set_ylim(-0.15, 4.3)
    ax.set_aspect("equal")
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    ax.set_title(L("(a) 平面", "(a) plan view"), loc="left", fontsize=9)
    ax.legend(loc="upper left", bbox_to_anchor=(0.335, 0.93), fontsize=8, framealpha=1.0, edgecolor=C_GRID)
    end = mi.X_IN + mi.W + mi.W + mi.L_DN                  # 外側の壁に沿う水路の終わり
    bx.fill_between([0, mi.L_RES], [mi.Z_RES] * 2, [mi.H0] * 2, color=C_WATER, lw=0)
    bx.plot([0, 0, mi.L_RES, mi.L_RES, end, end], [0.35, mi.Z_RES, mi.Z_RES, 0, 0, mi.Z_RES], color=C_EDGE, lw=1.6)
    bx.plot([0, mi.L_RES], [mi.H0] * 2, color=C_BASE, lw=1.6)
    bx.plot([mi.L_RES] * 2, [0, 0.32], color=C_GATE, lw=2.4, solid_capstyle="butt")
    xa, xb = mi.X_IN, mi.X_IN + 2 * mi.W
    bx.fill_between([xa, xb], [0.02] * 2, [0.25] * 2, color="#eeeeee", lw=0)
    bx.text((xa + xb) / 2, 0.135, L("曲がり", "bend"), ha="center", va="center", fontsize=8)
    bx.text(4.3, 0.07, L("乾いた水平な床", "dry horizontal bed"), ha="center", fontsize=8)
    bx.set_xlim(-0.45, 10.6)
    bx.set_ylim(-0.42, 0.42)
    bx.set_xlabel(L("貯水槽の上流端から外側の壁に沿う距離 x (m)",
                    "distance x from the upstream end of the reservoir along the outer wall (m)"))
    bx.set_ylabel(L("高さ z (m)", "z (m)"))
    bx.set_title(L("(b) 外側の壁に沿う縦断(縦横の縮尺は違う)", "(b) section along the outer wall (scales differ)"),
                 loc="left", fontsize=9)
    for a in (ax, bx):
        style(a)
    savefig(fig, "setup.svg")


def panel_profile(ax, t, cases, colors, styles=None):
    """縦断形の 1 枚: 計測(黒)と計算"""
    for k, c in enumerate(cases):
        if finished(c):
            ax.plot(*wall_profile(c, t), color=colors[k], lw=1.5, ls=styles[k] if styles else "-", zorder=3 + k,
                    label=NAME[c])
    for k, (_, x, z) in enumerate(measured_lines(t)):
        ax.plot(x, z, color=C_MEAS, lw=2.6, solid_capstyle="round", zorder=10, label=L("計測", "measured") if k == 0 else None)
    ax.axvspan(mi.X_IN, mi.X_IN + 2 * mi.W, color="#efefef", lw=0, zorder=0)
    ax.set_xlim(2.39, 9.0)
    ax.set_ylim(0, 0.26)
    style(ax)


def fig_profiles():
    fig, axs = plt.subplots(4, 1, figsize=(7.6, 8.4), sharex=True, layout="constrained")
    for ax, t in zip(axs, TIMES):
        panel_profile(ax, t, ("bend", "bend_wall"), (C_BASE, C_WALLF))
        ax.text(0.012, 0.88, f"t = {t:g} s", transform=ax.transAxes, fontsize=9.5)
        ax.set_ylabel(L("水面の高さ z (m)", "water level z (m)"))
    axs[0].text(mi.X_IN + mi.W, 0.012, L("曲がり", "bend"), ha="center", fontsize=8, color=C_NOTE)
    axs[-1].set_xlabel(L("貯水槽の上流端から外側の壁に沿う距離 x (m)", "distance x from the upstream end of the reservoir along the outer wall (m)"))
    h, lab = axs[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="outside upper center", ncol=3, frameon=False)
    savefig(fig, "profiles.svg")


def fig_fronts():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.6, 4.6), layout="constrained")
    sel = (("bend", C_BASE, "-"), ("bend_fv0", C_SENS[0], "-"), ("bend_ov0", C_SENS[1], "-"), ("straight", C_SENS[2], "-"))
    for c, col, ls in sel:
        if finished(c):
            ax.plot(*front_curve(c), color=col, lw=1.6, ls=ls, label=NAME[c])
    ax.plot(*measured_events("front"), "D", ms=6.5, mfc=C_MEAS, mec="white", mew=0.8, zorder=9, ls="none",
            label=L("計測(論文の図 11・18)", "measured (Figs. 11, 18)"))
    ax.set_ylim(0, 6)
    ax.set_title(L("(a) 前縁", "(a) front"), loc="left", fontsize=9.5)
    for c, col in (("bend", C_BASE), ("bend_wall", C_WALLF), ("bend_n48", C_SENS[0])):
        if finished(c):
            bx.plot(*bore_curve(c), color=col, lw=1.6, label=NAME[c])
    bx.plot(*measured_events("bore"), "D", ms=6.5, mfc="white", mec=C_MEAS, mew=1.4, zorder=9, ls="none",
            label=L("計測(図 18 の到達時刻)", "measured (arrival, Fig. 18)"))
    bx.plot([measured_bore(t) - mi.L_RES for t in TIMES], TIMES, "s", ms=6.0, mfc=C_MEAS, mec="white", mew=0.8, zorder=9,
            ls="none", label=L("計測(図 9 の縦断形の位置)", "measured (profiles, Fig. 9)"))
    bx.set_ylim(0, 16)
    bx.set_title(L("(b) 上流へ遡る段波", "(b) receding bore"), loc="left", fontsize=9.5)
    for a in (ax, bx):
        a.axvspan(mi.L_UP, mi.L_UP + mi.W, color="#efefef", lw=0, zorder=0)
        a.set_xlabel(L("ゲートから水路の軸に沿う距離 (m)", "distance from the gate along the channel axis (m)"))
        a.set_ylabel(L("時刻 t (s)", "time t (s)"))
        style(a)
        a.legend(frameon=False, fontsize=8)
    ax.set_xlim(0, mi.S_END)
    bx.set_xlim(0, 4.6)
    savefig(fig, "fronts.svg")


def fig_map():
    fig, axs = plt.subplots(2, 2, figsize=(9.4, 6.1), sharex=True, sharey=True, layout="constrained")
    g = mi.layout("bend")
    im = None
    for ax, t in zip(axs.flat, TIMES):
        h = read_map("bend", "H", t)
        lev = np.where(g.is_channel & (h >= 1e-3), h, np.nan)
        lev = np.where(g.is_res, h + mi.Z_RES, lev)
        im = ax.pcolormesh(g.xc, g.yc, lev, cmap="Blues", vmin=0, vmax=0.25, shading="nearest")
        draw_walls(ax)
        ax.set_aspect("equal")
        ax.set_xlim(1.6, 7.0)
        ax.set_ylim(0.2, 4.0)
        ax.set_title(f"t = {t:g} s", loc="left", fontsize=9.5)
    for ax in axs[-1]:
        ax.set_xlabel("X (m)")
    for ax in axs[:, 0]:
        ax.set_ylabel("Y (m)")
    cb = fig.colorbar(im, ax=axs, shrink=0.75)
    cb.set_label(L("水面の高さ(水路の床から、m)", "water level above the channel bed (m)"))
    savefig(fig, "map.webp")


def fig_bend():
    cases = [c for c in ("bend", "bend_wall") if finished(c)]
    fig, axs = plt.subplots(1, len(cases), figsize=(5.4 * len(cases), 4.4), sharey=True, layout="constrained", squeeze=False)
    im = None
    for ax, c in zip(axs[0], cases):
        g = mi.layout(c)
        U, V = velocity(c, T_VEL)
        s = np.where(g.is_channel, np.hypot(U, V), np.nan)
        im = ax.pcolormesh(g.xc, g.yc, s, cmap="Blues", vmin=0, vmax=1.6, shading="nearest")
        ks = np.arange(1, g.nx, 2)
        kj = np.arange(1, g.ny, 2)
        m = g.is_channel[np.ix_(kj, ks)]
        X, Y = np.meshgrid(g.xc[ks], g.yc[kj])
        # 矢印は向きだけ(長さは一定)。遅い所の向きも見えるようにする
        q = np.maximum(np.hypot(U, V), 1e-6)
        ax.quiver(X[m], Y[m], (U / q)[np.ix_(kj, ks)][m], (V / q)[np.ix_(kj, ks)][m], angles="xy", scale_units="xy",
                  scale=1 / 0.030, width=0.0022, color="#222222", headwidth=4, headlength=4)
        draw_walls(ax)
        ax.set_aspect("equal")
        ax.set_xlim(5.1, 6.86)
        ax.set_ylim(0.38, 1.62)
        ax.set_xlabel("X (m)")
        ax.set_title(NAME[c], loc="left", fontsize=9.5)
    axs[0, 0].set_ylabel("Y (m)")
    cb = fig.colorbar(im, ax=axs, shrink=0.85)
    cb.set_label(L("流速の大きさ (m/s)。矢印は向き", "speed (m/s); arrows show the direction"))
    savefig(fig, "bend.webp")


def fig_velocity():
    fig, axs = plt.subplots(1, 3, figsize=(10.6, 3.9), width_ratios=(1, 1, 1.7), sharey=True, layout="constrained")
    sel = (("bend", C_BASE), ("bend_wall", C_WALLF), ("bend_n48", C_SENS[0]))
    for ax, (line, fixed, title) in zip(axs, (("across", 1.2, L("(a) 横断 Y = 1.2 m", "(a) section Y = 1.2 m")),
                                              ("across", 1.4, L("(b) 横断 Y = 1.4 m", "(b) section Y = 1.4 m")),
                                              ("axis", 0.69, L("(c) 軸 Y = 0.69 m", "(c) axis Y = 0.69 m")))):
        for k, (a, b, lo, hi) in enumerate(zip(*measured_section(line, fixed))):
            ax.add_patch(Rectangle((a, lo), b - a, hi - lo, fc=C_BAND, ec="none", zorder=1,
                                   label=L("計測の範囲(水面の流速)", "measured range (surface)") if k == 0 else None))
        for c, col in sel:
            if finished(c):
                ax.plot(*section(c, line, fixed), color=col, lw=1.6, label=NAME[c], zorder=3)
        ax.set_title(title, loc="left", fontsize=9.5)
        ax.set_xlabel("X (m)")
        style(ax)
        ax.set_ylim(0, 1.6)
    for ax in axs[:2]:
        ax.set_xlim(mi.X_IN, mi.X_IN + mi.W)
    axs[2].set_xlim(5.05, mi.X_IN + mi.W)
    axs[0].set_ylabel(L("流速の大きさ (m/s)", "speed (m/s)"))
    h, lab = axs[2].get_legend_handles_labels()
    fig.legend(h, lab, loc="outside upper center", ncol=4, frameon=False)
    savefig(fig, "velocity.svg")


def fig_sens():
    fig, axs = plt.subplots(2, 2, figsize=(10.2, 6.0), sharex=True, sharey=True, layout="constrained")
    groups = ((L("(a) 格子", "(a) grid"), ("bend", "bend_n3", "bend_n12", "bend_n48")),
              (L("(b) 段と前縁の設定(既定の 0)", "(b) step and front options (default 0)"), ("bend", "bend_ov0", "bend_fv0")),
              (L("(c) 水路の向きと側壁の摩擦", "(c) orientation and side-wall friction"), ("bend", "bend_r30", "bend_wall")),
              (L("(d) 拡散項と初めの水面", "(d) diffusion term and initial level"), ("bend", "bend_nu", "bend_h20")))
    pal = {"bend": C_BASE, "bend_wall": C_WALLF}
    for ax, (title, cases) in zip(axs.flat, groups):
        cols, k = [], 0
        for c in cases:
            cols.append(pal.get(c) or C_SENS[k])
            k += c not in pal
        panel_profile(ax, T_VEL, cases, cols)
        ax.set_title(title, loc="left", fontsize=9.5)
        ax.legend(frameon=False, fontsize=7.8, ncol=2, loc="upper left")
        ax.set_ylim(0, 0.28)
    for ax in axs[-1]:
        ax.set_xlabel(L("外側の壁に沿う距離 x (m)", "distance x along the outer wall (m)"))
    for ax in axs[:, 0]:
        ax.set_ylabel(L("水面の高さ z (m)", "water level z (m)"))
    savefig(fig, "sens.svg")


def main():
    if not finished("bend"):
        sys.exit("plot_results.py: no finished result (run 'make run' first)")
    tables()
    fig_setup()
    fig_profiles()
    fig_fronts()
    fig_map()
    fig_bend()
    fig_velocity()
    fig_sens()


if __name__ == "__main__":
    main()
