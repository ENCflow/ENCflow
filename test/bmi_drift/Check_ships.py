#!/usr/bin/env python3
"""bmi_drift: 船の漂流と係留の見本(bmi/python/drift_ships.py)を、設計基準の計算例・理論値と比べる(developer.md §260)。

  C. 流れを式で与える(ENCflow は使わない)
     C1 流れの力(設計基準の計算例)            C2 放した船の動き出しと、流れからの遅れ
     C3 座礁した船が動き始める流速             C4 横から流れを受けて、2 本の綱で止まる船
     C5 綱につながれた船の揺れの周期           C6 水位の変化による綱の張力と、切れる時刻
     C7 杭の桟橋に押し付けられた船             C8 2 隻の衝突
     C9 箱だけの計算は、drift_bodies.py と同じ
  D. BMI で ENCflow とつなぐ(param.txt の池)
     D1 係留した船と漂う箱。コマンドの出力と、関数の結果     D2 誤った入力で止まる
  E. 風と、多数回の計算
     E1 風の力                                 E2 風だけで流される船
     E3 出発点・向き・係数の乱数と、回の独立   E4 割合の地図(BMI で ENCflow とつなぐ)
  使い方: python3 Check_ships.py(Run.sh が回す)。図のための値を wrk_ships.npz に書く
"""
import csv
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.dont_write_bytecode = True                            # bmi/python/ に __pycache__ を作らない
sys.path.insert(0, os.path.join(HERE, "..", "..", "bmi", "python"))
import drift_bodies as D  # noqa: E402
import drift_ships as S  # noqa: E402

G, RHO = D.G, D.RHO
SAMPLE = os.path.join("..", "..", "bmi", "python", "drift_ships.py")
L, B, T, CB, DEPTH = 100.0, 16.0, 6.0, 0.7, 9.0           # 試験の船(貨物船ほどの大きさ)の長さ・幅・喫水 (m)・方形係数と、水深 (m)
MASS = RHO * CB * L * B * T
CM = 1.3 + 1.5 * T / B                                    # 横の慣性係数(UFC 4-152-01 の式)
CM += (0.9 * (12.4 * (T / B) ** 0.3 - 50.0 * T / L) - CM) * (T / DEPTH) ** 3.5
INERTIA = MASS * CM * (L * L + B * B) / 12.0
bad = []
data = {}


def judge(name, ok, text):
    print("%s  %-3s %s" % ("PASS" if ok else "FAIL", name, text))
    if not ok:
        bad.append(name)


def ship(x=0.0, y=0.0, angle=0.0, **k):
    return dict(dict(name="ship", x=x, y=y, angle=angle, length=L, width=B, mass=MASS, draft=T), **k)


def field(u=0.0, v=0.0, h=DEPTH, z=None):
    """一様な流れ(水面の標高 h + z。z を省くと、水面が 0)"""
    one = np.ones((4, 4))
    return D.Flow(-300.0, -300.0, 200.0, 200.0, h * one, u * one, v * one, (-h if z is None else z) * one)


def drag(ul, ut, size=(L, B, T, MASS / RHO), d=DEPTH, mid=0.98, propeller=0.0):
    """設計基準の式(見本とは別に書いたもの): 船の軸で見た相対流速 → 縦・横の力 (N) と、横の力の着力点 (m)"""
    ln, b, t, volume = size
    c0 = 0.22 * math.sqrt(ln * ln * mid * b * t / (b * volume))
    cy = c0 + (3.2 - c0) * min(1.0, t / d) ** 2
    cf = 0.075 / (math.log10(max(abs(ul) * ln / 1.2e-6, 1000.0)) - 2.0) ** 2
    q = 0.5 * RHO * math.hypot(ul, ut)
    return (q * ul * (0.1 * b * t + (1.7 * t * ln + volume / t) * cf + propeller), q * ut * ln * t * cy,
            ln * (-0.291 + 0.00353 * math.degrees(math.atan2(abs(ut), ul))))


def gust(wl, wt, side, front, hull, top, house="mid"):
    """設計基準の式(見本とは別に書いたもの): 船の軸で見た、船に対する風速 → 縦・横の力 (N) とモーメント (N m)"""
    zero, turn, low, high = dict(stern=(80, 130, 0.13, 0.025), mid=(90, 90, 0.1, 0.1), bow=(100, 105, 0.18, 0.12))[house]
    sin, cos = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))
    way, q, sign = math.degrees(math.atan2(abs(wt), wl)), 0.5 * 1.221 * (wl * wl + wt * wt), math.copysign(1.0, wt)
    cy = 0.92 * ((0.05 * (top + hull)) ** (2.0 / 7.0) * (side - hull * L) + (0.05 * hull) ** (2.0 / 7.0) * hull * L) / side
    return (q * front * (0.6 * cos(90.0 * way / zero) if way < zero else 0.7 * cos(90.0 + 90.0 * (way - zero) / (180.0 - zero))),
            sign * q * side * cy * (sin(way) - 0.05 * sin(5.0 * way)) / 0.95,
            sign * q * side * L * (-low * sin(180.0 * way / turn) if way < turn else high * sin(180.0 * (way - turn) / (180.0 - turn))))


def axes(b, w):
    """基準の軸のベクトル w を、物体 b の軸(縦・横)で見る"""
    c, s = math.cos(b.angle[0]), math.sin(b.angle[0])
    return np.array([c * w[0] + s * w[1], -s * w[0] + c * w[1]])


# --- C1 設計基準の計算例(海水の密度 1026 kg/m3)-------------------------------------------------------
rows = []
for feet, kn in ((150, 547.0), (50, 658.0), (25, 1028.0), (20, 1303.0), (15, 1899.0)):         # UFC 4-159-03 の表 4-6
    f = S.Ships([ship(angle=90, length=124.36, width=11.58, draft=4.389, mass=3555.7 * RHO, midship=0.78)]).forces(field(1.5, h=feet * 0.3048))[3]
    rows.append((4.389 / (feet * 0.3048), f[0, 0] * 1.026e-3, kn))
data["C1"] = np.array(rows).T
f = S.Ships([ship(length=161.2, width=16.76, draft=6.4, mass=7.93e6 / 1.026, propeller=32.256)]).forces(field(-1.544, h=100.0))[3]      # 表 4-9
along = f[0, 0] * 1.026e-3
e = max([abs(a / b - 1.0) for _, a, b in rows] + [abs(along / -59.4 - 1.0)])
judge("C1", e <= 5e-3, "published examples: broadside %s kN in water of 45.7-4.6 m (547 658 1028 1303 1899), bow-on %.1f kN (-59.4)"
      % (" ".join("%.0f" % q[1] for q in rows), along))

# --- C2 放した船の動き出しと、流れからの遅れ -------------------------------------------------------------
def first(deg):
    """船首の向きから deg 度の向きの 1.2 m/s の流れの中に置いた船の、初めの加速度(縦・横・回転)"""
    fl, ft, arm = drag(1.2 * math.cos(math.radians(deg)), 1.2 * math.sin(math.radians(deg)))
    return fl / (1.05 * MASS), ft / (CM * MASS), ft * arm / INERTIA


rows, e = [], 0.0
for deg in range(0, 181, 15):
    b = S.Ships([ship(angle=20.0)])
    a = math.radians(20.0 + deg)
    b.step(field(1.2 * math.cos(a), 1.2 * math.sin(a)), 1.0e-3)
    got = np.append(axes(b, b.v[0]), b.spin[0]) / 1.0e-3
    th = np.array(first(deg))
    e = max(e, np.abs((got - th) / (0.5 * RHO * 1.44 * L * T / MASS * np.array([1.0, 1.0, 1.0 / L]))).max())
    rows.append([deg, *got])
data["C2"], data["C2_line"] = np.array(rows).T, np.array([[q, *first(q)] for q in range(0, 181, 2)]).T
b = S.Ships([ship(cd_l=0.2)])
for _ in range(1000):
    b.step(field(1.0), 0.5)
r = 2.0 * 1.05 * CB * L / 0.2                             # 流れに沿う船の遅れの長さ
lag, th = 500.0 - b.p[0, 0], r * math.log(1.0 + 500.0 / r)
judge("C2", e <= 1e-9 and abs(lag / th - 1.0) <= 1e-3 and abs(b.p[0, 1]) <= 1e-9,
      "released ship: first acceleration in 13 directions within %.0e of the formulas, lag %.2f m after 500 m along the flow (theory %.2f)" % (e, lag, th))

# --- C3 座礁した船が動き始める流速 -----------------------------------------------------------------------
rows = []
for r in (0.5, 0.7, 0.9, 0.97):                           # 水深 ÷ 喫水。横からの流れ(抗力係数 3.2)
    uc = math.sqrt(2.0 * D.MU * G * MASS * (1.0 - r) / (RHO * 3.2 * L * r * T))
    lo, hi = 0.0, 3.0 * uc
    for _ in range(16):
        mid, b = 0.5 * (lo + hi), S.Ships([ship()])
        for _ in range(5):
            b.step(field(0.0, mid, r * T), 0.01)
        lo, hi = (lo, mid) if b.p[0, 1] > 0.0 else (mid, hi)
    rows.append((r, hi, uc))
e = max(abs(a / b - 1.0) for _, a, b in rows)
judge("C3", e <= 1e-3, "grounded ship starts to move broadside at %s m/s in water of 0.5-0.97 of its draft (theory %s)"
      % (" ".join("%.3f" % q[1] for q in rows), " ".join("%.3f" % q[2] for q in rows)))

# --- C4 横から流れを受けて、2 本の綱で止まる船 -------------------------------------------------------------
lines = [dict(ship="ship", name=k, x=-38.0, y=q, bx=q, by=8.0, curve="nylon_8strand", strength=1.0e6) for k, q in (("bow", 40.0), ("stern", -40.0))]
b = S.Ships([ship(angle=90.0)], lines=lines)
for _ in range(4000):                                     # 速度を少しずつ減らして、止まる所を探す
    b.step(field(1.0), 0.1)
    b.v *= 0.99
    b.spin *= 0.99
total, t = np.zeros(3), []
for ln in b.lines:                                        # 綱の力とモーメントを、終わりの位置から数え直す
    ox, oy = ln.bx * math.cos(b.angle[0]) - ln.by * math.sin(b.angle[0]), ln.bx * math.sin(b.angle[0]) + ln.by * math.cos(b.angle[0])
    way = np.array([ln.x, ln.y]) - b.p[0] - (ox, oy)
    n = np.hypot(*way)
    pull = np.interp(100.0 * (n / 30.0 - 1.0), S.STRETCH["nylon_8strand"][1], S.STRETCH["nylon_8strand"][0]) * 1.0e4
    t.append(pull)
    total += pull * np.append(way, ox * way[1] - oy * way[0]) / n
fl, ft, arm = drag(*axes(b, (1.0, 0.0)))
c, s = math.cos(b.angle[0]), math.sin(b.angle[0])
total += (c * fl - s * ft, s * fl + c * ft, arm * ft)
judge("C4", np.abs(total[:2]).max() <= 1e-4 * abs(ft) and abs(total[2]) <= 1e-4 * abs(ft) * L,
      "ship held broadside by two lines: tensions %.1f and %.1f kN (bow / stern %.3f; %.3f with the lines at right angles), out of balance by %.0e of the drag %.1f kN"
      % (t[0] / 1e3, t[1] / 1e3, t[0] / t[1], (40.0 + 0.0267 * L) / (40.0 - 0.0267 * L), np.abs(total[:2]).max() / abs(ft), abs(ft) / 1e3))

# --- C5 綱につながれた船の揺れの周期 ------------------------------------------------------------------------
with open("wrk_linear.csv", "w", encoding="utf-8") as f:  # 張力 = 2e7 N × 伸び
    f.write("stretch,tension\n0,0\n10,2e6\n")
EA, t0, far = 2.0e7, 1.0e5, 30.0                          # 船首・船尾と、両舷の中央から、まっすぐ外へ張った 4 本の綱
ends = ((L / 2, 0.0), (-L / 2, 0.0), (0.0, B / 2), (0.0, -B / 2))
lines = [dict(ship="ship", x=x + far * np.sign(x), y=y + far * np.sign(y), bx=x, by=y, curve="wrk_linear.csv", t0=t0) for x, y in ends]
k = 2.0 * EA * (1.0 + t0 / EA) / far + 2.0 * t0 / far     # 綱に沿う向きの伸びと、張ってある綱の横ずれ
turn = 2.0 * t0 * sum(r * (1.0 + r / far) for r in (L / 2, B / 2))
rows = []
for mode, stiff, mass in ((0, k, 1.05 * MASS), (1, k, CM * MASS), (2, turn, INERTIA)):
    th = 2.0 * math.pi * math.sqrt(mass / stiff)
    b = S.Ships([ship()], lines=lines)
    b.step(field(), 1.0e-6)                               # 綱の長さを決めてから、少しずらして放す
    if mode < 2:
        b.p[0, mode] = 1.0e-3
    else:
        b.angle[0] = 1.0e-4
    x = []
    for _ in range(420):
        b.step(field(), th / 200.0)
        x.append(b.p[0, mode] if mode < 2 else b.angle[0])
    x = np.array(x)
    q = np.nonzero(np.diff(np.sign(x)))[0]                # 0 を横切る時刻(半周期ごと)
    q = q + x[q] / (x[q] - x[q + 1])
    rows.append(((q[2] - q[0]) * th / 200.0, th))
    data["C5_%d" % mode] = np.stack([np.arange(1, 421) / 200.0 * th, x / np.abs(x).max()])
e = max(abs(a / b - 1.0) for a, b in rows)
data["C5"] = np.array(rows).T
judge("C5", e <= 1e-3, "moored ship in still water: periods %s s in surge, sway and yaw (theory %s)"
      % (" ".join("%.2f" % q[0] for q in rows), " ".join("%.2f" % q[1] for q in rows)))

# --- C6 水位の変化による綱の張力と、切れる時刻 -----------------------------------------------------------------
wide, z, bz, rate = 20.0, 5.0, 3.0, 0.05                  # 両舷の係船柱(標高 5 m)への綱。付け根は水面から 3 m
lines = [dict(ship="ship", x=0.0, y=q * (B / 2 + wide), bx=0.0, by=q * B / 2, curve="wire", strength=2.0e5, t0=2.0e4, z=z, bz=bz) for q in (1, -1)]
length = lambda level: math.hypot(wide, z - bz - level)  # noqa: E731
free = length(rate * 0.1) / 1.00151                       # 表: 強さの 10 % で 0.151 % 伸びる


def pull(n):
    """長さ n (m) のワイヤの張力 (N)。表の終わり(強さの 70 %)から先は、最後の区間の傾きで延ばす"""
    e = 100.0 * (n / free - 1.0)
    return 2.0e3 * (70.0 + (e - 1.058) * 10.0 / (1.058 - 0.907) if e > 1.058 else float(np.interp(e, *S.STRETCH["wire"][::-1])))


b = S.Ships([ship()], lines=lines)
track, e = [], 0.0
for i in range(1, 2001):
    t = 0.1 * i
    b.step(field(h=DEPTH + rate * t, z=-DEPTH), 0.1)
    b.note(t)
    track.append((t, b.pulls[-1][3], pull(length(rate * t)) if b.lines[0].parted is None else 0.0))
    e = max(e, abs(track[-1][1] - track[-1][2]))
data["C6"] = np.array(track).T
last = free * (1.0 + (1.058 + 30.0 * (1.058 - 0.907) / 10.0) / 100.0)                       # 強さに達する長さ
th = (z - bz + math.sqrt(last ** 2 - wide ** 2)) / rate
b2 = S.Ships([ship()], lines=[dict(q, curve="nylon_8strand") for q in lines])                 # 水が引いて、船が底に着く
for level in (0.0, -2.0, -4.0, -8.0):
    b2.step(field(h=DEPTH + level, z=-DEPTH), 0.1)
    b2.note(level)
low = [q[3] for q in b2.pulls[::2]]
b3 = S.Ships([ship()], lines=[dict(q, release=1.0) for q in lines])                           # 1 秒に綱を外す(同じ流れ)
for i in range(1, 21):
    b3.step(field(h=DEPTH + rate * 0.1 * i, z=-DEPTH), 0.1)
    b3.note(0.1 * i)
off, on = [q[3] for q in b3.pulls[::2]], [q[1] for q in track[:20]]
n0 = length(0.0) / 1.03335
th2 = [2.0e3 * np.interp(100.0 * (length(max(q, T - DEPTH)) / n0 - 1.0), *S.STRETCH["nylon_8strand"][::-1]) for q in (0.0, -2.0, -4.0, -8.0)]
judge("C6", e <= 1.0 and all(q.parted is not None and abs(q.parted - th) <= 0.2 for q in b.lines) and np.abs(b.p).max() <= 1e-9
      and np.abs(np.array(low) - th2).max() <= 1.0 and low[2] == low[3]
      and all(q.end == "released" and abs(q.parted - 1.0) <= 1e-6 for q in b3.lines) and off == on[:10] + [0.0] * 10 and min(on) > 0,
      "rising water: tension within %.0e N, both lines part at %.1f s (theory %.1f); falling water: %s kN, constant once aground (theory %s); "
      "lines to be cast off at 1 s: slack from %.1f s"
      % (e, b.lines[0].parted or 0.0, th, " ".join("%.1f" % (q / 1e3) for q in low), " ".join("%.1f" % (q / 1e3) for q in th2), b3.lines[0].parted or 0.0))

# --- C7 杭の桟橋に押し付けられた船 ------------------------------------------------------------------------------
pier = dict(x=0.0, y=B / 2 + 5.0, angle=0.0, length=300.0, width=10.0, open=1)
rows = []
for deg in (10.0, 20.0):                                  # 桟橋に向かう流れの角度。止まるか滑るかの境は 14.9 度
    b = S.Ships([ship(cd=1.0, cd_l=0.5)], [pier])
    u = 1.2 * math.cos(math.radians(deg)), 1.2 * math.sin(math.radians(deg))
    for _ in range(50):
        b.step(field(*u), 0.01)
    q = 0.5 * RHO * 1.2 * T
    rows.append((b.v[0, 0] / 0.5, max(0.0, q * (0.5 * B * u[0] - D.MU_BODY * L * u[1])) / (1.05 * MASS), abs(b.p[0, 1]), abs(b.angle[0])))
f = [S.Ships([ship()], [dict(pier, **k)] if k else []).forces(field(0.0, -1.0))[3][0, 1] for k in ({}, dict(open=1), dict(open=0))]
judge("C7", abs(rows[0][0] / rows[0][1] - 1.0) <= 0.01 and abs(rows[1][0]) <= 1e-9 and max(q[2] for q in rows) <= 0.02 * T and f[0] == f[1] and f[2] == 0.0,
      "pressed on a pier: slides at %.3e m/s2 in a flow at 10 deg (theory %.3e), held at 20 deg (%.0e m/s2); water passes an open pier (drag ratio %.0f) and not a closed one (%.0f)"
      % (rows[0][0], rows[0][1], abs(rows[1][0]), f[1] / f[0], abs(f[2] / f[0])))


# --- C8 2 隻の衝突 ------------------------------------------------------------------------------------------------
def crash(angle, y):
    """船首から 1 m/s で進む船が、止まっている船に当たる。(終わりの速度、運動量のずれの最大)"""
    b = S.Ships([ship(cd=0.0, cd_l=0.0), ship(L / 2 + B / 2 + 25.0 * abs(math.cos(math.radians(angle))) + 1.5, y, angle, cd=0.0, cd_l=0.0)])
    b.v[0] = (1.0, 0.0)

    def momentum(p, angles):
        out = np.zeros(3)
        for i in (0, 1):
            c, s = math.cos(angles[i]), math.sin(angles[i])
            m = MASS * (1.05 * np.outer((c, s), (c, s)) + CM * np.outer((-s, c), (-s, c))) @ b.v[i]
            out += (m[0], m[1], (p[i, 0] * m[1] - p[i, 1] * m[0] + INERTIA * b.spin[i]) / L)
        return out / (1.05 * MASS)

    off = hit = 0.0
    for _ in range(800):
        p, a = b.p.copy(), b.angle.copy()
        old, before = momentum(p, a), b.v.copy()
        b.step(field(), 0.005)
        off = max(off, np.abs(momentum(p, a) - old).max())
        hit = max(hit, np.abs(b.v - before).max())
        if hit > 1e-3 and np.abs(b.v - before).max() < 1e-12:
            break
    return b, off


b, off = crash(90.0, 0.0)
th = 1.05 / (1.05 + CM)
b2, off2 = crash(60.0, 10.0)
judge("C8", np.abs(b.v[:, 0] - th).max() <= 1e-4 and max(off, off2) <= 1e-10 and b2.spin[1] != 0.0,
      "a ship runs into the side of another: both move at %.4f and %.4f m/s (theory %.4f), momentum kept within %.0e (%.0e in an oblique collision)"
      % (b.v[0, 0], b.v[1, 0], th, off, off2))

# --- C9 箱だけの計算は、drift_bodies.py と同じ --------------------------------------------------------------------------
boxes = [dict(name="b%d" % i, x=0.62 * (i % 4), y=0.61 * (i // 4), angle=7.0 * i, length=0.6, width=0.5, mass=12.0 + i) for i in range(8)]
wall = [dict(x=4.0, y=0.5, angle=15.0, length=0.5, width=3.0)]
X, Y = np.meshgrid(np.arange(-12, 28) * 0.25, np.arange(-12, 28) * 0.25)
one, two = D.Bodies(boxes, wall), S.Ships([dict(q, kind="box") for q in boxes], wall)
for i in range(300):
    f = D.Flow(-3.0, -3.0, 0.25, 0.25, np.maximum(0.0, 0.1 - 0.01 * X), 1.0 + 0.2 * np.sin(Y + 0.1 * i), 0.3 * np.cos(X), 0.01 * X)
    one.step(f, 0.02)
    two.step(f, 0.02)
judge("C9", all(np.array_equal(getattr(one, q), getattr(two, q)) for q in ("p", "angle", "v", "spin", "drag")) and np.ptp(one.angle) > 0,
      "8 boxes: identical to drift_bodies.py after 300 steps")

# --- D1 係留した船と漂う箱 -------------------------------------------------------------------------------------------------
with open("wrk_ships.csv", "w", encoding="utf-8") as f:
    f.write("# a moored model ship and a floating box\nname,x,y,angle,length,width,mass,draft,kind\nship,10,8.5,120,2,0.4,56,0.1,\nbox,12,11,0,0.6,0.6,14.5,,box\n")
with open("wrk_lines.csv", "w", encoding="utf-8") as f:
    f.write("ship,name,x,y,bx,by,curve,strength,number,t0\nship,bow,8.4,8.7,0.9,0.2,nylon_8strand,400,2,2\nship,stern,9.4,7.0,-0.9,0.2,nylon_8strand,20,1,2\n")
with open("wrk_pier.csv", "w", encoding="utf-8") as f:
    f.write("x,y,angle,length,width,open\n14,13,30,0.5,3,1\n")
r = subprocess.run([sys.executable, SAMPLE, "wrk_param_ships.txt", "wrk_ships.csv", "--lines", "wrk_lines.csv", "--fixed", "wrk_pier.csv",
                    "--csv", "wrk_ships_drift.csv", "--tension", "wrk_tension.csv", "--every", "0.5"], capture_output=True, text=True)
b = S.Ships(D.read_table("wrk_ships.csv"), D.read_table("wrk_pier.csv"), D.read_table("wrk_lines.csv"))
rows, _ = D.run("wrk_param_ships.txt", b, every=0.5)
e, got, pulls = 9.9, [], [[]]
if r.returncode == 0:
    got, pulls = (list(csv.reader(open(q, encoding="utf-8"))) for q in ("wrk_ships_drift.csv", "wrk_tension.csv"))
    e = max([abs(float(p) - q) for x, y in zip(got[1:], rows) for p, q in zip(x[2:], y[2:])]
            + [abs(float(x[3]) - y[3]) / 100.0 for x, y in zip(pulls[1:], b.pulls)])
bow, stern = b.lines
judge("D1", len(got) == len(rows) + 1 == 19 and len(pulls) == len(b.pulls) + 1 == 19 and tuple(pulls[0]) == S.TENSION_COLUMNS and e <= 1e-5
      and bow.parted is None and stern.parted is not None and "line stern of ship: parted at" in r.stdout and "body box: x" in r.stdout,
      "command line: %d + %d rows, largest difference from the function %.0e; the weak stern line parts at %.2f s, the bow line holds (up to %.0f N)"
      % (len(got) - 1, len(pulls) - 1, e, stern.parted or 0.0, bow.peak))

# --- D2 誤った入力で止まる ---------------------------------------------------------------------------------------------------
good = open("wrk_ships.csv", encoding="utf-8").read(), open("wrk_lines.csv", encoding="utf-8").read()
more = lambda key, value: good[0].replace("draft,kind", "draft,kind," + key).replace("0.1,\n", "0.1,,%s\n" % value)  # noqa: E731
ok = []
for ships, lines, options, message in (
        (good[0].replace(",56,0.1,", ",56,,"), good[1], "", "ship ship needs a draft"),
        (good[0].replace(",56,0.1,", ",56,0.05,"), good[1], "", "the draft must be positive"),
        (good[0].replace(",,box", ",,raft"), good[1], "", "kind must be ship or box"),
        (good[0], good[1].replace("ship,bow", "boat,bow"), "", "there must be one ship named boat"),
        (good[0], good[1].replace("nylon_8strand,20", "hemp,20"), "", "hemp"),
        (good[0], good[1].replace("nylon_8strand,20", "nylon_8strand,"), "", "needs a strength"),
        (more("side,hull", "0.5,0.1"), good[1], "--wind 8,0", "give both hull and top, or neither"),
        (more("side,house", "0.5,roof"), good[1], "--wind 8,0", "house must be mid, stern or bow"),
        (good[0], good[1], "--wind 8", "No such file"),
        (more("group", "2"), good[1], "--trials 3", "the column group cannot be used with it"),
        (more("spread", "-1"), good[1], "--trials 3", "spread and turn must not be negative"),
        (more("spread", "0.1").replace("ship,10,8.5", "ship,14,13"), good[1], "--trials 3", "ship ship: no free place to start"),
        (good[0], good[1], "--trials 3 --reaction", "the drag cannot be returned to the flow when several trials share it")):
    for name, text in (("wrk_ships_bad.csv", ships), ("wrk_lines_bad.csv", lines)):
        with open(name, "w", encoding="utf-8") as f:
            f.write(text)
    r = subprocess.run([sys.executable, SAMPLE, "wrk_param_ships.txt", "wrk_ships_bad.csv", "--lines", "wrk_lines_bad.csv", "--fixed", "wrk_pier.csv",
                        "--csv", "wrk_ships_none.csv"] + options.split(), capture_output=True, text=True)
    ok.append(r.returncode == 1 and message in r.stderr and not os.path.exists("wrk_ships_none.csv"))
judge("D2", all(ok), "wrong input stops with a message: %d of %d" % (sum(ok), len(ok)))

# --- E1 風の力 -------------------------------------------------------------------------------------------------------------
above = dict(side=900.0, front=180.0, hull=5.0, top=15.0)  # 水面より上の、横・前から見た面積 (m2) と、船体・上部構造の頂部の高さ (m)


def blown(angle, wind, v=(0.0, 0.0), **k):
    """船の軸で見た、風の力(縦・横)とモーメント ÷ 船の長さ(½ ρ_a (風速)² × 横の面積に対する比)と、その船"""
    b = S.Ships([ship(angle=angle, **dict(above, **k))], wind=S.read_wind(wind))
    b.v[0] = v
    F, M = np.zeros((1, 2)), np.zeros(1)
    b.blow(F, M)
    return np.append(axes(b, F[0]), M[0] / L) / (0.5 * 1.221 * float(wind.split(",")[0]) ** 2 * b.sail[0, 2] / L), b


e, rows = 0.0, []
for house in ("stern", "mid", "bow"):
    for way in range(0, 360, 15):                         # 動いている船(斜めの船首)に、24 の方位から
        got, b = blown(20.0, "20,%d" % way, (0.5, -0.3), house=house)
        a = math.radians(way)
        th = np.array(gust(*axes(b, (-20.0 * math.sin(a) - 0.5, -20.0 * math.cos(a) + 0.3)), house=house, **above)) / (1.0, 1.0, L)
        e = max(e, np.abs(got - th / (0.5 * 1.221 * 400.0 * 900.0)).max())
for deg in range(0, 181, 5):                              # 止まっている船(船首が東)に、船尾(西)から船首(東)まで
    rows.append([deg, *blown(0.0, "10,%d" % (270 - deg), house="stern")[0]])
rows = np.array(rows)
shape = rows[:19, 2] / rows[18, 2]                        # 横の力の、90 度の値に対する比(0〜90 度)
table = (0, 0.069, 0.142, 0.222, 0.308, 0.402, 0.500, 0.599, 0.695, 0.782, 0.856, 0.915, 0.957, 0.984, 0.998, 1.003, 1.003, 1.001, 1.000)      # 図 4-4
b = S.Ships([ship(length=161.2, width=16.76, draft=6.4, mass=7.73e6, side=2239.1, hull=1036.1 / 161.2, top=23.9)])       # 図 4-5 の駆逐艦
cy = b.sail[0, 1] / (0.92 * 2239.1)
data["E1"] = rows.T
data["E1_line"] = np.array([[q, *(np.array(gust(10.0 * math.cos(math.radians(q)), 10.0 * math.sin(math.radians(q)), house="stern", **above))
                                   / (0.5 * 122.1 * 900.0) / (1.0, 1.0, L))] for q in range(0, 181)]).T
data["E1_table"] = np.array([np.arange(0, 91, 5), np.array(table) * rows[18, 2]])
judge("E1", e <= 1e-12 and np.abs(shape - table).max() <= 6e-4 and abs(cy - 0.940) <= 5e-4,
      "wind on a moving ship: 72 cases within %.0e of the formulas; published shape within %.4f, published coefficient %.4f C (0.940 C)"
      % (e, np.abs(shape - table).max(), cy))

# --- E2 風だけで流される船 ---------------------------------------------------------------------------------------------------
rows = []
for d in (6.3, 7.5, 9.0, 12.0, 30.0):                     # 静かな水。向きを保った船に、横から 20 m/s の風。水深 5 通り
    b = S.Ships([ship(angle=90.0, **above)], wind=S.read_wind("20,270"))
    for _ in range(120):
        b.step(field(h=d), 4.0)
        b.angle[:], b.spin[:] = math.pi / 2, 0.0
    r = math.sqrt(gust(0.0, 1.0, **above)[1] / drag(0.0, 1.0, d=d)[1])                       # 水に対する速さ ÷ 風に対する速さ
    rows.append((T / d, b.v[0, 0], 20.0 * r / (1.0 + r)))
data["E2"] = np.array(rows).T
data["E2_line"] = np.array([[q, *(20.0 * r / (1.0 + r) for r in [math.sqrt(gust(0.0, 1.0, **above)[1] / drag(0.0, 1.0, d=T / q)[1])])]
                            for q in np.linspace(0.02, 1.0, 99)]).T
e = max(abs(a / b - 1.0) for _, a, b in rows)
b = S.Ships([ship(angle=30.0, house="stern", **above)], wind=S.read_wind("20,270"))            # 自由に回る船の、落ち着いた先
for _ in range(800):
    b.step(field(), 3.0)
fl, ft, m = gust(*axes(b, (20.0 - b.v[0, 0], -b.v[0, 1])), house="stern", **above)
dl, dt, arm = drag(*axes(b, -b.v[0]))
off = max(abs(fl + dl), abs(ft + dt), abs(m + dt * arm) / L) / abs(ft)
with open("wrk_wind.csv", "w", encoding="utf-8") as f:    # 北をまたいで回る風
    f.write("t,speed,from\n0,10,350\n100,10,10\n")
wind = S.read_wind("wrk_wind.csv")
mid = np.array([np.interp(50.0, wind[0], q) for q in wind[1:]])
judge("E2", e <= 1e-4 and off <= 1e-5 and np.abs(mid - (0.0, -10.0 * math.cos(math.radians(10.0)))).max() <= 1e-12,
      "ship adrift in still water, 20 m/s wind from the side: %s m/s for draft/depth 0.95-0.2 (theory %s); free to turn: settles at a heading of %.1f deg, "
      "forces out of balance by %.0e" % (" ".join("%.3f" % q[1] for q in rows), " ".join("%.3f" % q[2] for q in rows), math.degrees(b.angle[0]), off))

# --- E3 出発点・向き・係数の乱数と、回の独立 -------------------------------------------------------------------------------------
N, keys = 4000, ("f_drag", "f_mass", "f_wind", "mu")
rows, _ = S.repeat([ship(x=1000.0, y=500.0, angle=30.0, spread=80.0, turn=20.0, vary=0.3, mu=0.4), ship(name="calm")], (), (), N, 2)
q = np.array([[(r["x"] - 1000.0) / 40.0, (r["y"] - 500.0) / 40.0, (r["angle"] - 30.0) / 20.0 * math.sqrt(3.0)]
              + [(r[k] / (0.4 if k == "mu" else 1.0) - 1.0) / 0.3 * math.sqrt(3.0) for k in keys] for r in rows[::2]])      # どれも平均 0・分散 1
r2 = (q[:, 0] ** 2 + q[:, 1] ** 2) / 4.0                  # (半径 ÷ spread)²。円の中に一様なら、0〜1 の一様な数
z = np.abs(np.append(q.mean(0), (r2.mean() - 0.5) * math.sqrt(12.0))).max() * math.sqrt(N)
co = np.abs(np.corrcoef(q.T) - np.eye(7)).max() * math.sqrt(N)
fair = z <= 4.0 and co <= 4.0 and np.abs(q.var(0) - 1.0).max() <= 0.1 and 0.99 < r2.max() <= 1.0 and np.abs(q[:, 2:]).max() <= math.sqrt(3.0)
same = S.repeat([ship(spread=80.0)], (), (), 5, 7) == S.repeat([ship(spread=80.0)], (), (), 5, 7) != S.repeat([ship(spread=80.0)], (), (), 5, 8)
same = same and all(r["x"] == 0.0 and r["angle"] == 0.0 and "mu" not in r for r in rows[1::2])
wall = [dict(x=8.0, y=0.0, angle=10.0, length=0.6, width=8.0, open=1)]
model = dict(length=2.0, width=0.4, mass=56.0, draft=0.1, spread=0.8, turn=90.0, vary=0.3)
crew, _ = S.repeat([dict(model, name="a", x=2.0, y=-0.5), dict(model, name="b", x=3.5, y=1.0),
                    dict(name="box", kind="box", x=0.0, y=0.4, length=0.6, width=0.6, mass=14.5, spread=0.5, turn=45.0, vary=0.3)], wall, (), 8, 3)
X, Y = np.meshgrid(np.arange(-20, 60) * 0.25, np.arange(-32, 32) * 0.25)
flow = D.Flow(-5.0, -8.0, 0.25, 0.25, np.full(X.shape, 0.3), 0.8 - 0.05 * X, 0.1 * np.sin(Y), np.zeros(X.shape))


def sail(rows):
    b = S.Ships(rows, wall, wind=S.read_wind("3,200"))
    b.substeps = lambda dt: 3                             # 時間の分け方は、いちばん速い船で決まるので、そろえて比べる
    out = []
    for _ in range(300):
        b.step(flow, 0.02)
        out.append(np.column_stack([b.p, b.angle]))
    return np.array(out)


p = sail(crew)
alone = [sail([r for r in crew if r["group"] == k]) for k in (1, 3)]                          # 1 回分だけの計算
e = max(np.abs(q - p[:, 3 * k - 3:3 * k]).max() for k, q in zip((1, 3), alone))
apart = np.abs(np.concatenate([sail([r]) for r in crew[6:9]], 1) - p[:, 6:9]).max()            # 1 隻だけの計算(同じ回の船とは当たる)
box = [D.rectangle(dict(r, x=q[0], y=q[1], angle=math.degrees(q[2]))) for r, q in zip(crew, p[-1])]
over = [0, 0]                                             # 終わりに重なっている組(違う回、同じ回)
for i in range(len(box)):
    for j in range(i):
        hit = D.contact(box[i], box[j], 0.0)
        over[crew[i]["group"] == crew[j]["group"]] += hit is not None and min(w[2] for w in hit[2]) < -0.02
data["E3"], data["E3_alone"] = p, np.concatenate(alone, 1)
judge("E3", fair and same and e <= 1e-9 and apart > 0.1 and over[1] == 0 and over[0] > 0,
      "4000 random starts are uniform in the circle (largest deviation %.1f standard errors); 8 trials in one run: each as if alone (within %.0e m), "
      "%d overlaps between trials, %d within a trial" % (max(z, co), e, over[0], over[1]))

# --- E4 割合の地図 -----------------------------------------------------------------------------------------------------------------
with open("wrk_fleet.csv", "w", encoding="utf-8") as f:   # 流れる船、底に着いた重いはしけ、風で東の縁から出ていく箱
    f.write("name,x,y,angle,length,width,mass,draft,kind,spread,turn,vary,side,front,hull,top,house\n"
            "ferry,8,7,20,2,0.4,56,0.1,,1.5,90,0.2,0.5,0.1,0.15,0.4,stern\nbarge,12,12,0,2,0.6,500,0.45,,1,180,0.6,,,,,\n"
            "crate,19.5,3,0,0.6,0.6,14.5,,box,0.3,45,0.2,0.5,0.5,,,\n")
with open("wrk_wind.csv", "w", encoding="utf-8") as f:
    f.write("t,speed,from\n0,8,250\n4,8,290\n")
with open("wrk_line.csv", "w", encoding="utf-8") as f:
    f.write("ship,name,x,y,bx,by,curve,strength\nferry,bow,8,3,0.9,0,nylon_8strand,20\n")
r = subprocess.run([sys.executable, SAMPLE, "wrk_param_ships.txt", "wrk_fleet.csv", "--fixed", "wrk_pier.csv", "--lines", "wrk_line.csv", "--wind", "wrk_wind.csv",
                    "--trials", "12", "--seed", "5", "--map", "wrk_map", "--csv", "wrk_fleet_drift.csv", "--tension", "wrk_fleet_tension.csv", "--every", "0"],
                   capture_output=True, text=True)
nx, ny, dx, n = 80, 68, 0.25, 12
X, Y = np.meshgrid((np.arange(nx) + 0.5) * dx, (np.arange(ny) + 0.5) * dx)
low, high = (np.zeros((2, n, ny, nx), bool) for _ in (0, 1))                                  # 確かに下にあるセル(中心)と、少しでも触れるセル
count, share, head = dict(ferry=0, barge=0, crate=0), None, {}
if r.returncode == 0:
    rows = D.read_table("wrk_fleet_drift.csv")
    for q in rows:
        name, k = q["name"].split("/")
        a, b = dict(ferry=(1.0, 0.2), barge=(1.0, 0.3), crate=(0.3, 0.3))[name]
        x, y, w = float(q["x"]), float(q["y"]), math.radians(float(q["angle"]))
        c, s, g = math.cos(w), math.sin(w), 0.5 * dx
        u, v = np.abs(c * (X - x) + s * (Y - y)), np.abs(-s * (X - x) + c * (Y - y))
        core = (u <= a - 1e-5) & (v <= b - 1e-5)
        edge = ((u <= a + g * (abs(c) + abs(s)) + 1e-5) & (v <= b + g * (abs(c) + abs(s)) + 1e-5)
                & (np.abs(X - x) <= g + abs(c) * a + abs(s) * b + 1e-5) & (np.abs(Y - y) <= g + abs(s) * a + abs(c) * b + 1e-5))
        still = float(q["t"]) == 4.0 and float(q["aground"]) > 1e-3 and math.hypot(float(q["vx"]), float(q["vy"])) < 1e-3
        count[name] += still
        for m in range(1 + still):
            if float(q["t"]) > 0.0:                       # 地図は、毎ステップの後の位置で数える
                low[m, int(k) - 1] |= core
                high[m, int(k) - 1] |= edge
    share = np.stack([np.fromfile("wrk_map_%s.bil" % k, "<f4").reshape(ny, nx)[::-1] for k in ("pass", "stop")])      # 北の行から
    head = dict(ln.split() for ln in open("wrk_map_stop.hdr", encoding="ascii"))
    gone = n - len({q["name"] for q in rows if float(q["t"]) == 4.0 and q["name"].startswith("crate")})
    data["E4"] = share
shelf = np.repeat([[0.0] * 4 + [0.095] * 4], 4, 0)          # 静水に止まっている 2 隻。深い所の船は浮き、浅い所(水深 5 mm)の船は座礁
calm = S.Ships([dict(name=k, x=x, y=1, angle=20, length=0.246, width=0.053, mass=0.0716, draft=0.01) for k, x in (("deep", 0.8), ("shoal", 3.2))])
calm.step(D.Flow(0.25, 0.25, 0.5, 0.5, 0.1 - shelf, 0 * shelf, 0 * shelf, shelf), 0.01)
want = dict(NROWS=ny, NCOLS=nx, NBITS=32, TOTALROWBYTES=4 * nx, ULXMAP=0.5 * dx, ULYMAP=(ny - 0.5) * dx, XDIM=dx, YDIM=dx)
judge("E4", share is not None and (share >= low.mean(1) - 1e-6).all() and (share <= high.mean(1) + 1e-6).all() and all(float(head[k]) == v for k, v in want.items())
      and head["PIXELTYPE"] == "FLOAT" and 0 < count["barge"] < n and count["ferry"] == count["crate"] == 0 and gone > 0
      and "ship barge: 12 trials, 0 left the grid, %d aground and at rest" % count["barge"] in r.stdout and "ship crate: 12 trials, %d left the grid" % gone in r.stdout
      and "line bow of ferry: parted in" in r.stdout and list(S.resting(calm)) == [False, True],
      "share maps of 12 trials agree with a recount of the drift output (%d cells passed, %d with a ship at rest); %d of 12 barges at rest, %d of 12 crates left the grid"
      % ((share[0] > 0).sum() if share is not None else 0, (share[1] > 0).sum() if share is not None else 0, count["barge"], gone if share is not None else 0))

np.savez("wrk_ships.npz", **data)
print("=== Check_ships: %s ===" % ("PASS" if not bad else "FAIL (%s)" % " ".join(bad)))
sys.exit(1 if bad else 0)
