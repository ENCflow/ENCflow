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
ok = []
for ships, lines, message in ((good[0].replace(",56,0.1,", ",56,,"), good[1], "ship ship needs a draft"),
                              (good[0].replace(",56,0.1,", ",56,0.05,"), good[1], "the draft must be positive"),
                              (good[0].replace(",,box", ",,raft"), good[1], "kind must be ship or box"),
                              (good[0], good[1].replace("ship,bow", "boat,bow"), "there must be one ship named boat"),
                              (good[0], good[1].replace("nylon_8strand,20", "hemp,20"), "hemp"),
                              (good[0], good[1].replace("nylon_8strand,20", "nylon_8strand,"), "needs a strength")):
    for name, text in (("wrk_ships_bad.csv", ships), ("wrk_lines_bad.csv", lines)):
        with open(name, "w", encoding="utf-8") as f:
            f.write(text)
    r = subprocess.run([sys.executable, SAMPLE, "wrk_param_ships.txt", "wrk_ships_bad.csv", "--lines", "wrk_lines_bad.csv", "--csv", "wrk_ships_none.csv"],
                       capture_output=True, text=True)
    ok.append(r.returncode == 1 and message in r.stderr and not os.path.exists("wrk_ships_none.csv"))
judge("D2", all(ok), "wrong input stops with a message: %d of %d" % (sum(ok), len(ok)))

np.savez("wrk_ships.npz", **data)
print("=== Check_ships: %s ===" % ("PASS" if not bad else "FAIL (%s)" % " ".join(bad)))
sys.exit(1 if bad else 0)
