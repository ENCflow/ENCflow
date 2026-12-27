#!/usr/bin/env python3
"""bmi_drift: 四角い物体の漂流の見本(bmi/python/drift_bodies.py)を、理論値と比べる(developer.md §258)。

  A. 流れを式で与える(ENCflow は使わない)
     A1 一定の流れからの遅れ(5 つの向き)      A2 乾いた床で止まる距離      A3 乾いた斜面
     A4 浅い流れで動き始める流速              A5 段の水圧                  A6 静水の岸と障害物
     A7 せん断流の中の回転                    A8 2 つの箱の衝突            A9 くっついた箱の群れ
  B. BMI で ENCflow とつなぐ(param.txt の池)
     B1 斜めの一様な流れからの遅れと向き      B2 片方向の計算は ENCflow の結果を変えない
     B3 反作用で水が失う運動量                B4 コマンドの出力と、関数の結果
     B5 誤った入力で止まる                    B6 格子の外へ出た物体
  使い方: ./encflow param.txt の後に python3 Check_bmi_drift.py(Run.sh が回す)。図のための値を wrk_check.npz に書く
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

A, M = 0.6, 14.5                                          # 津波の漂流の実験の箱(examples/tsunami_debris)の一辺 (m) と質量 (kg)
G, RHO = D.G, D.RHO
LR = 2.0 * D.CM * A / D.CD                                # 遅れの長さ L_r = 2 Cm a / Cd
SAMPLE = os.path.join("..", "..", "bmi", "python", "drift_bodies.py")
bad = []
data = {}


def judge(name, ok, text):
    print("%s  %-3s %s" % ("PASS" if ok else "FAIL", name, text))
    if not ok:
        bad.append(name)


def box(x, y, angle=0.0, length=A, width=A, mass=None, **k):
    return dict(x=x, y=y, angle=angle, length=length, width=width, mass=M * length * width / A ** 2 if mass is None else mass, **k)


def field(h, u=0.0, v=0.0, z=0.0, n=60, dx=0.5, solid=None):
    """式で与えた流れ(セルの中心の値)"""
    X, Y = np.meshgrid(np.arange(n) * dx, np.arange(n) * dx)
    f = [np.broadcast_to(q(X, Y) if callable(q) else float(q), X.shape).copy() for q in (h, u, v, z)]
    return D.Flow(0.0, 0.0, dx, dx, *f, None if solid is None else solid(X, Y))


def lag(X, r=LR):
    return r * np.log(1.0 + X / r)


# --- A1 一定の流れからの遅れ ------------------------------------------------------------------------
err = side = turn = 0.0
for deg in (0, 90, 180, 270, 30):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    B, f = D.Bodies([box(15.0, 15.0)]), field(0.5, c, s)
    track = []
    for _ in range(1000):
        B.step(f, 0.01)
        track.append((B.p[0] - 15.0) @ (c, s))
    X = 0.01 * np.arange(1, 1001)
    err = max(err, abs((10.0 - track[-1]) / lag(10.0) - 1.0))
    side, turn = max(side, abs((B.p[0] - 15.0) @ (-s, c))), max(turn, abs(math.degrees(B.angle[0])))
data["A1"] = np.stack([X, X - np.array(track)])
judge("A1", err <= 0.01 and side <= 1e-9 and turn <= 1e-9,
      "steady flow, 5 directions: lag %.4f m after 10 m (theory %.4f, error %.2f %%), sideways %.0e m, turned %.0e deg"
      % (10.0 - track[-1], lag(10.0), 100 * err, side, turn))

# --- A2 乾いた床で止まる距離 --------------------------------------------------------------------------
B, f = D.Bodies([box(15.0, 15.0)]), field(0.0)
B.v[0] = (1.0, 0.0)
for _ in range(1000):
    B.step(f, 0.001)
stop, th = B.p[0, 0] - 15.0, 1.0 / (2.0 * D.MU * G)
judge("A2", abs(stop / th - 1.0) <= 0.01 and B.v[0, 0] == 0.0, "dry bed: slides %.4f m from 1 m/s (theory %.4f)" % (stop, th))

# --- A3 乾いた斜面 ------------------------------------------------------------------------------------
move = []
for slope in (0.2, 0.5):
    B, f = D.Bodies([box(15.0, 15.0)]), field(0.0, z=lambda X, Y: -slope * X)
    for _ in range(1000):
        B.step(f, 0.001)
    move.append(B.p[0, 0] - 15.0)
th = 0.5 * G * (0.5 - D.MU)
judge("A3", abs(move[0]) <= 1e-12 and abs(move[1] / th - 1.0) <= 0.01,
      "dry slope: moves %.0e m on a slope of 0.2 (friction %.1f holds), %.4f m in 1 s on 0.5 (theory %.4f)" % (move[0], D.MU, move[1], th))

# --- A4 浅い流れで動き始める流速 ----------------------------------------------------------------------
draft = M / (RHO * A * A)
rows = []
for r in (0.2, 0.4, 0.6, 0.8, 0.95):
    h = r * draft
    uc = math.sqrt(2.0 * D.MU * G * (M - RHO * A * A * h) / (RHO * D.CD * h * A))
    lo, hi = 0.0, 3.0 * uc                                # 静かに置いて 0.05 秒で動く・動かないの境を、二分法で探す
    for _ in range(16):
        mid = 0.5 * (lo + hi)
        B = D.Bodies([box(15.0, 15.0)])
        f = field(h, mid)
        for _ in range(5):
            B.step(f, 0.01)
        lo, hi = (lo, mid) if B.p[0, 0] > 15.0 else (mid, hi)
    rows.append((r, hi, uc))
data["A4"] = np.array(rows).T
e = max(abs(a / b - 1.0) for _, a, b in rows)
judge("A4", e <= 1e-3, "grounded box starts to move at %s m/s in water of 0.2-0.95 of its draft (theory %s)"
      % (" ".join("%.3f" % q[1] for q in rows), " ".join("%.3f" % q[2] for q in rows)))

# --- A5 段の水圧(Cd = 0、Cm = 1)--------------------------------------------------------------------
e, txt = 0.0, []
for h, x in ((0.03, 15.0), (0.03, 15.13), (0.2, 15.0)):   # 喫水より浅い段(前面の位置を変えて 2 通り)と深い段
    F = D.Bodies([box(x, 15.0, cd=0.0, cm=1.0)]).forces(field(lambda X, Y: np.where(X < 15.0, h, 0.0), n=300, dx=0.1))[0][0]
    d = min(h, draft)
    th = RHO * G * A * d * (h - 0.5 * d)
    e = max(e, abs(F[0] / th - 1.0), abs(F[1] / th))
    txt.append("%.3f" % F[0])
judge("A5", e <= 1e-9, "front of a step under the box: push %s N (theory within %.0e)" % (" ".join(txt), e))

# --- A6 静水の岸と障害物 ------------------------------------------------------------------------------
e = 0.0
for x in (9.0, 10.2, 14.0):                               # 浮いて岸のそば・岸に半分・陸の上(勾配 1/20 の浜)
    B = D.Bodies([box(x, 15.0, 20.0)])
    F, T, _, _ = B.forces(field(lambda X, Y: np.maximum(0.0, 0.5 - 0.05 * X), z=lambda X, Y: 0.05 * X))
    up = B.aground[0] * M * G * 0.05                      # 地面の傾きの力だけが残る(床が支える重さ × 勾配)
    e = max(e, abs(F[0, 0] + up), abs(F[0, 1]), abs(T[0]))
wall = dict(x=16.0, y=15.0, angle=0.0, length=1.0, width=4.0)
q = lambda X, Y: (np.abs(X - 16.0) <= 0.5) & (np.abs(Y - 15.0) <= 2.0)  # noqa: E731
F, T, _, _ = D.Bodies([box(15.2, 15.0)], [wall]).forces(field(lambda X, Y: np.where(q(X, Y), 0.0, 0.5), n=300, dx=0.1, solid=q))
e = max(e, np.abs(F).max(), abs(T[0]))
judge("A6", e <= 1e-9, "still water at a beach and beside a fixed block: residual force %.0e N" % e)

# --- A7 せん断流の中の回転 ------------------------------------------------------------------------------
rows = []
for r in (1.0, 1.5, 2.0, 3.0, 4.0, 6.0):                  # 長さ方向が流れに沿う向きで、モーメントが 0 になる回転の速さ
    B, f = D.Bodies([box(15.0, 15.0, length=A * r)]), field(5.0, lambda X, Y: 0.5 * (Y - 15.0))
    lo, hi = -0.5, 0.0
    for _ in range(50):
        B.spin[0] = 0.5 * (lo + hi)
        lo, hi = (B.spin[0], hi) if B.forces(f)[1][0] > 0 else (lo, B.spin[0])
    rows.append((r, -B.spin[0] / 0.5, 1.0 / (1.0 + r * r)))
data["A7"] = np.array(rows).T
e = max(abs(a / b - 1.0) for _, a, b in rows)
judge("A7", e <= 1e-3, "shear flow: spin / shear %s for length / width 1-6 (theory 1/(1 + (L/B)^2), error %.0e)" % (" ".join("%.3f" % q[1] for q in rows), e))

# --- A8 2 つの箱の衝突 ----------------------------------------------------------------------------------
inertia = M * A * A / 6.0
f = field(0.5)
rows, keep = [], []
for off in (0.0, 0.35):
    B = D.Bodies([box(15.0, 15.0, cd=0.0, cm=1.0), box(15.7, 15.0 + off, cd=0.0, cm=1.0)])
    B.v[0] = (1.0, 0.0)
    ang = lambda: sum(M * (p[0] * v[1] - p[1] * v[0]) + inertia * w for p, v, w in zip(B.p, B.v, B.spin))  # noqa: E731
    L0 = ang()
    for _ in range(120):
        B.step(f, 0.001)
    over = -min(q[2] for q in (D.contact(*B._shapes(), 1.0) or (0, 0, [(0, 0, 0.0)]))[2])
    keep.append((abs(B.v[:, 0].sum() - 1.0), abs(B.v[:, 1].sum()), abs(ang() - L0) / M, over / A))
    rows.append((B.v[0, 0], B.v[1, 0], B.spin[0], B.spin[1]))
# ずれた衝突: 面どうしの撃力 p、摩擦の撃力 0.3 p(滑る)。力の作用線は、2 つの中心の中間の高さ off/2
I1, mu, off = A * A / 6.0, D.MU_BODY, 0.35
w1 = (0.5 * off - mu * 0.5 * A) / I1
p1 = 1.0 / (2.0 + off * w1)
th = [(0.5, 0.5, 0.0, 0.0), (1.0 - p1, p1, w1 * p1, w1 * p1)]
e = np.abs(np.array(rows) - th).max()
judge("A8", e <= 2e-3 and max(max(q[:3]) for q in keep) <= 1e-12 and max(q[3] for q in keep) <= 0.005,
      "collision of two boxes: speeds %.4f %.4f head-on, %.4f %.4f when offset (theory %.4f %.4f), momentum kept within %.0e, overlap %.2f %%"
      % (rows[0][:2] + rows[1][:2] + th[1][:2] + (max(max(q[:3]) for q in keep), 100 * max(max(q[3] for q in keep), 0.0))))

# --- A9 くっついた箱の群れ ------------------------------------------------------------------------------
e, txt = 0.0, []
for n in (2, 3):
    B, f = D.Bodies([box(5.0 + i * A, 14.0 + j * A) for i in range(n) for j in range(n)]), field(0.5, 1.0)
    x0 = B.p[:, 0].mean()
    track = []
    for _ in range(600):
        B.step(f, 0.01)
        track.append(B.p[:, 0].mean() - x0)
    X = 0.01 * np.arange(1, 601)
    data["A9_%d" % n] = np.stack([X, X - np.array(track)])
    e = max(e, abs((6.0 - track[-1]) / lag(6.0, n * LR) - 1.0))
    txt.append("%dx%d %.4f m (theory %.4f)" % (n, n, 6.0 - track[-1], lag(6.0, n * LR)))
judge("A9", e <= 0.01, "boxes in contact lag like one long body: " + ", ".join(txt))

# --- B1 斜めの一様な流れ(BMI)---------------------------------------------------------------------------
U = np.array([math.sqrt(0.75), 0.5])
watched = []
one = [dict(name="box", **box(10.0, 8.5))]
rows, B = D.run("wrk_param_oneway.txt", one, every=0.1, watch=lambda m, b: watched.append(m.get2d(D.VAR_MANNING_N).max()))
t = np.array([q[0] for q in rows])
p = np.array([q[2:4] for q in rows]) - (10.0, 8.5)
along, across = p @ U, p @ (-U[1], U[0])
data["B1"] = np.stack([t, t - along])
e = abs((t[-1] - along[-1]) / lag(t[-1]) - 1.0)
judge("B1", e <= 0.02 and np.abs(across).max() <= 0.01 and abs(rows[-1][4]) <= 0.5,
      "coupled run, flow 1 m/s towards 30 deg: lag %.4f m after %.0f m (theory %.4f), sideways %.4f m, turned %.2f deg"
      % (t[-1] - along[-1], t[-1], lag(t[-1]), np.abs(across).max(), abs(rows[-1][4])))

# --- B2 片方向の計算は ENCflow の結果を変えない -------------------------------------------------------------
names = sorted(q for q in os.listdir("result") if q.endswith(".bil"))
same = [open(os.path.join("result", q), "rb").read() == open(os.path.join("result_oneway", q), "rb").read() for q in names]
judge("B2", len(names) >= 15 and all(same) and max(watched) == 0.0,
      "one-way run: %d of %d output files identical to a run without BMI, roughness unchanged" % (sum(same), len(names)))


# --- B3 反作用で水が失う運動量 ------------------------------------------------------------------------------
def momentum(bodies, reaction, t=3.0, dt=0.025):
    """物体の影響が壁に届く前の時刻 t の、流れの向きの水の運動量と、物体が受けた抗力の力積"""
    out = []

    def watch(m, b):
        h, u, v = (m.get2d(k) for k in (D.VAR_DEPTH, D.VAR_VELOCITY_X, D.VAR_VELOCITY_Y))
        out.append((RHO * np.prod(m.grid_spacing) * np.array([(h * u).sum(), (h * v).sum()]) @ U, b.drag.sum(0) @ U))

    D.run("wrk_param_work.txt", bodies, reaction=reaction, every=1.0, watch=watch)
    out = np.array(out)[:int(round(t / dt))]
    return out[-1, 0], out[:, 1].sum() * dt


def heavy(a, angle=0.0):
    """動かない重い箱(水深の全部をふさぐ)"""
    return [box(10.0, 8.5, angle, a, a, 2000.0 * a * a, mu=10.0)]


rows = []
free = momentum(heavy(0.5), False)[0]                     # 片方向では、水の運動量は物体によらない
for name, bodies in (("0.5 m", heavy(0.5)), ("1 m at 30 deg", heavy(1.0, 30.0)), ("2 m", heavy(2.0)), ("4 m", heavy(4.0)),
                     ("4 floating boxes", [box(9.7 + i * A, 8.2 + j * A) for i in range(2) for j in range(2)])):
    left, given = momentum(bodies, True)
    rows.append((bodies[0]["length"] / 0.25, (free - left) / given, name))
data["B3"] = np.array([q[:2] for q in rows]).T
judge("B3", all(0.90 <= q[1] <= 1.05 for q in rows),
      "reaction: momentum lost by the water / drag impulse on the bodies in 3 s: " + ", ".join("%s %.3f" % (q[2], q[1]) for q in rows))

# --- B4 コマンドの出力と、関数の結果 -------------------------------------------------------------------------
with open("wrk_bodies.csv", "w", encoding="utf-8") as f:
    f.write("# two boxes\nname,x,y,angle,length,width,mass,cd\nfirst,8,7,0,0.6,0.6,14.5,\nsecond,8.6,7.1,10,0.6,0.6,14.5,1.2\n")
with open("wrk_fixed.csv", "w", encoding="utf-8") as f:
    f.write("x,y,angle,length,width\n10.5,8.5,30,0.5,2\n")
r = subprocess.run([sys.executable, SAMPLE, "wrk_param_work.txt", "wrk_bodies.csv", "--fixed", "wrk_fixed.csv", "--reaction", "--csv", "wrk_drift.csv", "--every", "0.5"],
                   capture_output=True, text=True)
rows, B = D.run("wrk_param_work.txt", D.read_table("wrk_bodies.csv"), D.read_table("wrk_fixed.csv"), True, 0.5)
got = list(csv.reader(open("wrk_drift.csv", encoding="utf-8"))) if r.returncode == 0 else []
e = max((abs(float(a) - b) for x, y in zip(got[1:], rows) for a, b in zip(x[2:], y[2:])), default=9.9)
judge("B4", r.returncode == 0 and tuple(got[0]) == D.CSV_COLUMNS and len(got) == len(rows) + 1 == 19 and e <= 1e-6
      and [q[1] for q in got[1:3]] == ["first", "second"] and "body second: x" in r.stdout,
      "command line: %d rows, largest difference from the function %.0e" % (len(got) - 1, e))

# --- B5 誤った入力で止まる ------------------------------------------------------------------------------------
ok = []
for text, message in (("name,x,y,angle,length,width\na,8,7,0,0.6,0.6\n", "the bodies need the column mass"),
                      ("name,x,y,angle,length,width,mass\na,8,7,0,0.6,0.6,-1\n", "must be positive"),
                      ("name,x,y,angle,length,width,mass\na,-1,7,0,0.6,0.6,14.5\n", "body a starts outside the grid")):
    with open("wrk_bad.csv", "w", encoding="utf-8") as f:
        f.write(text)
    r = subprocess.run([sys.executable, SAMPLE, "wrk_param_work.txt", "wrk_bad.csv", "--csv", "wrk_bad_out.csv"], capture_output=True, text=True)
    ok.append(r.returncode == 1 and message in r.stderr and not os.path.exists("wrk_bad_out.csv"))
judge("B5", all(ok), "wrong input stops with a message: %d of %d" % (sum(ok), len(ok)))

# --- B6 格子の外へ出た物体 -------------------------------------------------------------------------------------
def shove(m, b):
    if b.n == 2:
        b.v[1] = (1.0, 0.0)                               # 池の縁は物体を止めないので、押し続ければ外へ出る


def last_one(m, b):
    if b.n:
        b.v[0] = (0.5, 0.0)                               # 水より遅いので、縁に着くまで粗度を増やす
    rough.append((b.n, m.get2d(D.VAR_MANNING_N).max()))


rows, B = D.run("wrk_param_work.txt", [dict(name="in", **box(8.0, 7.0)), dict(name="out", **box(19.0, 8.0))], every=0.1, watch=shove)
last = {q[1]: q[0] for q in rows}
rough = []                                                # 反作用ありで、最後の物体が出た後は、粗度が元の値(0)に戻る
D.run("wrk_param_work.txt", [dict(name="last", **box(19.8, 8.0))], reaction=True, watch=last_one)
judge("B6", B.names == ["in"] and abs(last["in"] - 4.0) < 1e-9 and 0.0 < last["out"] < 4.0
      and max(q[1] for q in rough) > 0.0 and rough[-1] == (0, 0.0),
      "a body that leaves the grid is dropped (at %.1f s), and the roughness returns to %g after the last one (up to %.3f before)"
      % (last["out"], rough[-1][1], max(q[1] for q in rough)))

np.savez("wrk_check.npz", **data)
print("=== Check_bmi_drift: %s ===" % ("PASS" if not bad else "FAIL (%s)" % " ".join(bad)))
sys.exit(1 if bad else 0)
