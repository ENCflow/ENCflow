#!/usr/bin/env python3
"""wfreflect: 沿岸の波浪場(fn_wavefield)の反射の辺(wf_bc_side = 3。developer.md §90.27)の検定

Python 標準ライブラリのみ。使い方:
  python3 Check_wfreflect.py basin result                    # 水槽(東・北・南が反射)
  python3 Check_wfreflect.py chan  result_chan               # 水路(北・南が反射、東は吸収)
  python3 Check_wfreflect.py cur   result_chan result_chancur # 同じ水路を流れありの段 W3 の経路で
  python3 Check_wfreflect.py chanr result_chanr result_chan # 水路を 90° 回したもの(西・東が反射、南が入射)
  python3 Check_wfreflect.py wall  result_wall               # 東が反射の直立壁(北・南は側方 Neumann)
  python3 Check_wfreflect.py wallw result_wallw              # 西が反射の直立壁(東から入射)
  python3 Check_wfreflect.py sym   result_full result_half result_halfn   # 対称な地形の全体と半分
  python3 Check_wfreflect.py rt    result_unst result_rt2    # 再開の継続の台帳(反射の累積を含む)
  python3 Check_wfreflect.py coupled result_fullf result_halff result_halffn  # 双方向の連成
  python3 Check_wfreflect.py frozen result_fullz result_halfz # 波の外力を固定して流れだけ(表示)

一様水深の 5 つ(basin・chan・chanr・wall・wallw)の参照解(本スクリプトで独立に実装):
  離散の定常方程式 c_g (q_a + q_b) E_ij = Σ_{l = a, b} q_l c_g E_送り手(l) を、送り手が先に
  決まる順の掃引で直接解く(擬似時間の反復なし)。一様水深なので c_g は打ち消し、屈折もない
  (砕波は H/h <= 0.15 で起きない)。軸の格子方向が東のビンは西から東へ、西は東から西へ、北は
  南から北へ、南は北から南へ解き、反射で移るビンのために 4 つの掃引を値が変わらなくなるまで繰り返す。
  規則は m_wavefield と同じ:
    - ビン m の向き θ_m = (m − 1)Δθ を、軸と対角の 2 本の格子方向へ非負に分解する
    - 格子の外の仮想の送り手: 反射の辺をまたぐなら、その辺で折り返した位置(鏡像)の値を
      鏡映したビンで使う(N・S の辺は θ → −θ、E・W の辺は θ → π − θ)。折り返してもまだ
      外なら、残りの辺の型を鏡映したビンで使う(入射は沖の波のビン別エネルギー、側方 Neumann は
      内側に寄せたセルの値、吸収は 0。角は 入射 > Neumann > 吸収 の優先)
  鏡像の位置は辺での折り返し(i → 1 − i など)で求め、モデルの「内側のセル = 像」とは別の
  書き方にしている。
"""
import math
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_wfreflect.py: checks of the reflecting sides of the coastal wave field (wf_bc_side = 3; developer.md §90.27)

Python standard library only. Usage:
  python3 Check_wfreflect.py basin result                     # basin (east, north and south sides reflect)
  python3 Check_wfreflect.py chan  result_chan                # channel (north and south reflect, east absorbs)
  python3 Check_wfreflect.py cur   result_chan result_chancur # the channel through the stage W3 path
  python3 Check_wfreflect.py chanr result_chanr result_chan  # the channel rotated by 90 deg (west and east reflect)
  python3 Check_wfreflect.py wall  result_wall                # vertical wall on the east side (north and south lateral Neumann)
  python3 Check_wfreflect.py wallw result_wallw               # vertical wall on the west side (incident from the east)
  python3 Check_wfreflect.py sym   result_full result_half result_halfn   # symmetric bathymetry: whole and half
  python3 Check_wfreflect.py rt    result_unst result_rt2     # ledger of the restart continuation
  python3 Check_wfreflect.py coupled result_fullf result_halff result_halffn  # two-way coupling
  python3 Check_wfreflect.py frozen result_fullz result_halfz # frozen wave forcing, flow only (report)
"""

G = 9.8
RHO = 1025.0
LDI = [1, 1, 0, -1, -1, -1, 0, 1]      # 格子方向 E, NE, N, NW, W, SW, S, SE の (di, dj)。j は南向き
LDJ = [0, -1, -1, -1, 0, 1, 1, 1]

# 一様水深の構成(param.txt・param_chan.txt・param_wall.txt・param_chanr.txt・param_wallw.txt と同じ)。
# 辺は W, E, N, S、向きは進む向き(東 = 0°、反時計回り)
UDX = UDY = 10.0
UH = 10.0
UNTH = 48
UH0, UT = 1.0, 8.0
CONF = {
    "basin": dict(nx=120, ny=20, sides=(1, 3, 3, 3), dir=30.0),
    "chan": dict(nx=120, ny=20, sides=(1, 0, 3, 3), dir=30.0),
    "wall": dict(nx=120, ny=20, sides=(1, 3, 2, 2), dir=30.0),
    "chanr": dict(nx=20, ny=120, sides=(3, 3, 0, 1), dir=120.0),   # chan を反時計回りに 90° 回したもの
    "wallw": dict(nx=120, ny=20, sides=(3, 1, 2, 2), dir=150.0),   # wall を東西に鏡映したもの
}

# 対称な地形の構成(make_z.py・param_full.txt と同じ)
SNX, SNY = 48, 48
SNH = SNY // 2

failed = []


def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        failed.append(msg)


def read_bil(path, nx, ny):
    """bil(単精度・行は北から)→ a[j][i](0 始まり)"""
    with open(path, "rb") as f:
        data = f.read()
    v = struct.unpack("<%df" % (nx * ny), data)
    return [list(v[j * nx:(j + 1) * nx]) for j in range(ny)]


def read_csv(path):
    with open(path) as f:
        rows = [ln.strip().split(",") for ln in f if ln.strip()]
    head = rows[0]
    return [dict(zip(head, (float(x) for x in r))) for r in rows[1:]]


def group_speed(h, period):
    om = 2.0 * math.pi / period
    y = om * om * h / G
    kh = y if y > 1.0 else math.sqrt(y)
    for _ in range(100):
        t = math.tanh(kh)
        kh -= (kh * t - y) / (t + kh * (1.0 - t * t))
    k = kh / h
    n = 0.5 * (1.0 + 2.0 * kh / math.sinh(2.0 * kh))
    return n * om / k


def decompose(th, dx, dy):
    """m_wavefield の setup_bins と同じ分解(格子方向 la・lb と率 qa・qb)"""
    c, s = math.cos(th), math.sin(th)
    if abs(c) < 1e-6:
        c = 0.0
    if abs(s) < 1e-6:
        s = 0.0
    qx, qy = c / dx, s / dy
    ax, ay = abs(qx), abs(qy)
    if abs(ax - ay) <= 1e-6 * max(ax, ay):
        ay = ax
    if ax >= ay:
        la, qa, qb = (0 if qx >= 0 else 4), ax - ay, ay
    else:
        la, qa, qb = (2 if qy >= 0 else 6), ay - ax, ax
    if qx >= 0:
        lb = 1 if qy >= 0 else 7
    else:
        lb = 3 if qy >= 0 else 5
    return la, lb, qa, qb


def incident_regular(nth, direction):
    """単一方向の規則波のビン別エネルギー(θ0 を挟む 2 ビンへ線形に配分。m_wavefield と同じ)"""
    dth = 2.0 * math.pi / nth
    e0 = RHO * G * UH0 * UH0 / 8.0
    eb = [0.0] * nth
    x = (direction % 360.0) * math.pi / 180.0 / dth
    m1 = int(x)
    fr = x - m1
    eb[m1 % nth] += (1.0 - fr) * e0 / dth
    eb[(m1 + 1) % nth] += fr * e0 / dth
    return eb, dth, e0


def sweep_uniform(conf):
    """一様水深・全セル波浪セルの離散定常解 E[m][j][i](0 始まり)と台帳(率 / (c_g dx dy dθ))。
    ビンの送り手は軸の格子方向の上流の列(軸 E・W)か行(軸 N・S)にあるので、軸の向きごとに上流から
    掃引する。反射で別の向きのビンへ移るので、4 つの向きの掃引を値が変わらなくなるまで繰り返す"""
    nx, ny, sides, nth = conf["nx"], conf["ny"], conf["sides"], UNTH
    eb, dth, e0 = incident_regular(nth, conf["dir"])
    dec = [decompose(m * dth, UDX, UDY) for m in range(nth)]
    e = [[[0.0] * nx for _ in range(ny)] for _ in range(nth)]

    def mirror_ns(m):
        return (nth - m) % nth

    def mirror_ew(m):
        return (nth // 2 - m) % nth

    def sender(m, idd, jdd, i, j):
        """受け手 (i, j) のビン m の送り手 (idd, jdd)(0 始まり)の値と種類
        (0 内部・1 入射・2 Neumann・3 反射・-1 なし)。自分自身へ寄せた Neumann は 'self'"""
        if 0 <= idd < nx and 0 <= jdd < ny:
            return e[m][jdd][idd], 0
        mb, x, y = m, idd, jdd
        if x < 0 and sides[0] == 3:
            x, mb = -1 - x, mirror_ew(mb)
        elif x >= nx and sides[1] == 3:
            x, mb = 2 * nx - 1 - x, mirror_ew(mb)
        if y < 0 and sides[2] == 3:
            y, mb = -1 - y, mirror_ns(mb)
        elif y >= ny and sides[3] == 3:
            y, mb = 2 * ny - 1 - y, mirror_ns(mb)
        if 0 <= x < nx and 0 <= y < ny:
            return e[mb][y][x], 3
        tx = sides[0] if x < 0 else (sides[1] if x >= nx else -1)
        ty = sides[2] if y < 0 else (sides[3] if y >= ny else -1)
        if tx >= 0 and ty >= 0:
            t = 1 if 1 in (tx, ty) else (2 if 2 in (tx, ty) else 0)
        else:
            t = max(tx, ty)
        if t == 1:
            return eb[mb], 1
        if t == 2:
            ic, jc = min(max(x, 0), nx - 1), min(max(y, 0), ny - 1)
            if (ic, jc, mb) == (i, j, m):
                return "self", 2
            return e[mb][jc][ic], 2
        return 0.0, -1

    def solve_cell(m, i, j):
        la, lb, qa, qb = dec[m]
        num = 0.0
        den = qa + qb
        for l, q in ((la, qa), (lb, qb)):
            if q <= 0.0:
                continue
            v, _ = sender(m, i - LDI[l], j - LDJ[l], i, j)
            if v == "self":
                den -= q
            else:
                num += q * v
        return num / den if den > 0.0 else 0.0

    # 軸の格子方向 la ごとの掃引の順(E: 西から、W: 東から、N: 南から、S: 北から)
    order = {0: [(i, j) for i in range(nx) for j in range(ny)],
             4: [(i, j) for i in range(nx - 1, -1, -1) for j in range(ny)],
             2: [(i, j) for j in range(ny - 1, -1, -1) for i in range(nx)],
             6: [(i, j) for j in range(ny) for i in range(nx)]}
    for _ in range(20):
        change = 0.0
        for axis in (0, 4, 2, 6):
            for m in range(nth):
                if dec[m][0] != axis:
                    continue
                for (i, j) in order[axis]:
                    v = solve_cell(m, i, j)
                    change = max(change, abs(v - e[m][j][i]))
                    e[m][j][i] = v
        if change == 0.0:
            break
    else:
        raise RuntimeError("sweep_uniform: the passes did not settle")

    # 台帳: 境界流入(入射・Neumann の送り手から)、境界流出、反射(またぐ辺がすべて反射)
    rin = rout = rrfl = 0.0
    for m in range(nth):
        la, lb, qa, qb = dec[m]
        for j in range(ny):
            for i in range(nx):
                for l, q in ((la, qa), (lb, qb)):
                    if q <= 0.0:
                        continue
                    v, kind = sender(m, i - LDI[l], j - LDJ[l], i, j)
                    if kind in (1, 2):
                        rin += q * (e[m][j][i] if v == "self" else v)
                    it, jt = i + LDI[l], j + LDJ[l]
                    if 0 <= it < nx and 0 <= jt < ny:
                        continue
                    allrefl = ((it >= 0 or sides[0] == 3) and (it < nx or sides[1] == 3)
                               and (jt >= 0 or sides[2] == 3) and (jt < ny or sides[3] == 3))
                    if allrefl:
                        rrfl += q * e[m][j][i]
                    else:
                        rout += q * e[m][j][i]
    return e, eb, dth, e0, (rin, rout, rrfl)


def height_regular(e_cells, dth):
    """規則波: エネルギー密度のビン和 → H = sqrt(8 E / (ρ g))"""
    return math.sqrt(8.0 * sum(e_cells) * dth / (RHO * G))


def compare_sweep(res, name):
    """モデルの波高と掃引の離散定常解の比較。戻り値は波高と掃引の結果"""
    conf = CONF[name]
    nx, ny = conf["nx"], conf["ny"]
    wh = read_bil(res + "/Wh0001.bil", nx, ny)
    e, eb, dth, e0, led = sweep_uniform(conf)
    worst = 0.0
    arg = (0, 0, 0.0, 0.0)
    for j in range(ny):
        for i in range(nx):
            ref = height_regular([e[m][j][i] for m in range(UNTH)], dth)
            d = abs(wh[j][i] - ref)
            if d > worst:
                worst, arg = d, (i + 1, j + 1, wh[j][i], ref)
    check(worst < 1e-5, "%s: H equals the discrete steady solution solved by an independent upstream sweep with the"
          " mirror images: max |diff| = %.1e m (at i=%d, j=%d: %.6f vs %.6f; H0 = 1 m, wf_tol = 1e-8)"
          % ((name, worst) + arg))
    return wh, e0, led


def line_sums(wh, name, expect, along_x):
    """伝播の向きに直交する線ごとのエネルギーの和(H^2 の和)が一定(エネルギー流束の保存。一様水深)。
    along_x = True なら列ごと(横断の和)、False なら行ごと"""
    conf = CONF[name]
    nx, ny = conf["nx"], conf["ny"]
    worst = 0.0
    if along_x:
        for i in range(nx):
            worst = max(worst, abs(sum(wh[j][i] ** 2 for j in range(ny)) / ny / expect - 1.0))
    else:
        for j in range(ny):
            worst = max(worst, abs(sum(wh[j][i] ** 2 for i in range(nx)) / nx / expect - 1.0))
    check(worst < 1e-5, "%s: the sum of the energy across the channel is the same at every %s (%.3g times the"
          " incident; max relative deviation %.1e: no energy is lost at the reflecting sides)"
          % (name, "column" if along_x else "row", expect, worst))


def ledger(res, led, name):
    """台帳の最後の行と掃引の台帳(率 × c_g dx dy dθ)を比べる"""
    row = read_csv(res + "/wavefield.csv")[-1]
    dth = 2.0 * math.pi / UNTH
    fac = group_speed(UH, UT) * UDX * UDY * dth
    rin, rout, rrfl = (v * fac for v in led)
    win, wout, wrf = row["in_W"], row["out_W"], row["reflected_W"]
    check(abs(win / rin - 1.0) < 1e-7, "%s: in_W = %.7e W equals the sweep (%.7e W; the CSV has 8 significant"
          " digits)" % (name, win, rin))
    check(abs(wout / win - 1.0) < 1e-6, "%s: out_W = in_W at the steady state (out/in - 1 = %.1e)"
          % (name, wout / win - 1.0))
    check(abs(wrf / rrfl - 1.0) < 1e-6, "%s: reflected_W = %.7e W equals the sweep (%.7e W; rel diff %.1e)"
          % (name, wrf, rrfl, wrf / rrfl - 1.0))
    check(row["absorbed_W"] == 0.0 and row["breaking_W"] == 0.0 and row["friction_W"] == 0.0
          and row["limit_W"] == 0.0, "%s: nothing is absorbed or dissipated (absorbed, breaking, friction and"
          " limit are 0)" % name)
    check(abs(row["imbalance_W"]) < 1e-6 * win, "%s: ledger closes: |imbalance|/in = %.1e < 1e-6"
          % (name, abs(row["imbalance_W"]) / win))
    return row


def case_basin(res):
    print("== basin (%s): oblique regular waves (30 deg) in a basin; the east, north and south sides reflect" % res)
    conf = CONF["basin"]
    wh, e0, led = compare_sweep(res, "basin")
    line_sums(wh, "basin", 2.0, True)
    row = ledger(res, led, "basin")
    # 幾何光学: 入射の流束 c_g cos θ0 E0 W が東の壁で、横断の流束 c_g sin θ0 E0 が北・南の壁で
    # 東向き・西向きとも長さ L にわたり返る(どの x でも片方の壁が照らされる)
    th0 = math.radians(conf["dir"])
    width, length = conf["ny"] * UDY, conf["nx"] * UDX
    go = group_speed(UH, UT) * e0 * (width * math.cos(th0) + 2.0 * length * math.sin(th0))
    print("     (info) reflected_W = %.4e W; geometric optics (east wall + both lateral walls) %.4e W (%.1f%%)"
          % (row["reflected_W"], go, 100.0 * (row["reflected_W"] / go - 1.0)))


def case_chan(res):
    print("== chan (%s): oblique regular waves (30 deg) in a channel; the north and south sides reflect" % res)
    conf = CONF["chan"]
    nx, ny = conf["nx"], conf["ny"]
    wh, e0, led = compare_sweep(res, "chan")
    line_sums(wh, "chan", 1.0, True)
    ledger(res, led, "chan")
    # 幾何光学: 側壁で折り返す場は周期 2W の帯へ展開でき、北東向きのビンの横断の平均は
    # s = x tan θ0 の三角波 |1 − (s mod 2W)/W|(西の辺で 1、s = W で 0)。2 つのビン(±θ0)の
    # エネルギーは波高と平均波向から分けられる: E_+ = E (1 + tan θ̄ / tan θ0) / 2
    wa = read_bil(res + "/Wa0001.bil", nx, ny)
    th0 = math.radians(conf["dir"])
    width = ny * UDY
    worst = 0.0
    sq = 0.0
    prof = []
    for i in range(nx):
        x = (i + 0.5) * UDX
        s = (x * math.tan(th0)) % (2.0 * width)
        tri = abs(1.0 - s / width)
        ep = 0.0
        for j in range(ny):
            a = math.radians(wa[j][i])
            a = math.atan2(math.sin(a), math.cos(a))
            ep += (wh[j][i] ** 2) * 0.5 * (1.0 + math.tan(a) / math.tan(th0))
        ep /= ny
        prof.append((x, ep, tri))
        d = abs(ep - tri)
        worst = max(worst, d)
        sq += d * d
    rms = math.sqrt(sq / nx)
    check(rms < 0.1, "chan: the north-east bin averaged across the channel (from H and the mean direction) follows"
          " the geometric-optics triangle wave of period 2W/tan(theta0): rms difference %.3f < 0.1 (max %.3f at the"
          " rounded corners; first-order numerical diffusion across the rays)" % (rms, worst))
    first_dark = min((p for p in prof if p[0] < 2.0 * width / math.tan(th0)), key=lambda p: p[1])
    print("     (info) the north-east bin is darkest at x = %.0f m (mean %.3f); geometric optics: x = W/tan(theta0) ="
          " %.0f m (mean 0)" % (first_dark[0], first_dark[1], width / math.tan(th0)))


def case_chanr(res, reschan):
    print("== chanr (%s): the channel rotated by 90 deg counterclockwise (incident from the south;"
          " the west and east sides reflect)" % res)
    conf = CONF["chanr"]
    wh, e0, led = compare_sweep(res, "chanr")
    line_sums(wh, "chanr", 1.0, False)
    ledger(res, led, "chanr")
    # 元の水路のセル (i, j) は回した格子のセル (j, nx + 1 − i)(1 始まり)
    a = read_bil(reschan + "/Wh0001.bil", CONF["chan"]["nx"], CONF["chan"]["ny"])
    d = max(abs(wh[CONF["chan"]["nx"] - 1 - i][j] - a[j][i])
            for j in range(CONF["chan"]["ny"]) for i in range(CONF["chan"]["nx"]))
    check(d < 1e-5, "chanr: H of the rotated channel equals the channel rotated back (max |diff| = %.1e m; the"
          " decomposition of the rotated bins differs by rounding)" % d)


def case_cur(res, rescur):
    print("== cur (%s vs %s): the channel through the stage W3 path (f_wf_current = 1, still water)" % (rescur, res))
    nx, ny = CONF["chan"]["nx"], CONF["chan"]["ny"]
    a = read_bil(res + "/Wh0001.bil", nx, ny)
    b = read_bil(rescur + "/Wh0001.bil", nx, ny)
    d = max(abs(a[j][i] - b[j][i]) for j in range(ny) for i in range(nx))
    check(d < 1e-5, "cur: H of the W3 path equals the W1 path (max |diff| = %.1e m)" % d)
    ra = read_csv(res + "/wavefield.csv")[-1]
    rb = read_csv(rescur + "/wavefield.csv")[-1]
    # 流れありの台帳は作用量 × ω で数える(静水では同じ量)
    rel = abs(rb["reflected_W"] / ra["reflected_W"] - 1.0)
    check(rel < 1e-5, "cur: reflected_W of the W3 path equals the W1 path (rel diff %.1e)" % rel)
    check(rb["blocked_W"] == 0.0, "cur: nothing is blocked in still water (blocked_W = 0)")
    check(abs(rb["imbalance_W"]) < 1e-6 * rb["in_W"], "cur: ledger closes: |imbalance|/in = %.1e"
          % (abs(rb["imbalance_W"]) / rb["in_W"]))


def case_wall(res, name):
    conf = CONF[name]
    nx, ny = conf["nx"], conf["ny"]
    side = "east" if conf["sides"][1] == 3 else "west"
    print("== %s (%s): oblique regular waves (%.0f deg) on a vertical wall (the %s side reflects;"
          " north and south lateral Neumann)" % (name, res, conf["dir"], side))
    wh, e0, led = compare_sweep(res, name)
    wa = read_bil(res + "/Wa0001.bil", nx, ny)
    dh = max(abs(wh[j][i] - math.sqrt(2.0)) for j in range(ny) for i in range(nx))
    check(dh < 1e-5, "%s: H = sqrt(2) H0 everywhere (incident + fully reflected energy): max |H - sqrt(2)| = %.1e m"
          % (name, dh))
    da = max(abs(wa[j][i] - 90.0) for j in range(ny) for i in range(nx))
    check(da < 1e-3, "%s: the mean direction is alongshore (90 deg) everywhere: max |dir - 90| = %.1e deg" % (name, da))
    cg = group_speed(UH, UT)
    row = read_csv(res + "/wavefield.csv")[-1]
    th0 = math.radians(conf["dir"])
    flux = cg * abs(math.cos(th0)) * e0 * ny * UDY       # 壁に当たる流束(理論値)
    # 北の角のセルの対角の流出 c_g sin θ0 E0 Δx は壁(反射)と北(側方 Neumann)の両方をまたぐので、
    # 台帳は境界流出に数える(像は北の外 = 同じ海が続く側へ出る。対になる流入は南の辺から入る)
    corner = cg * math.sin(th0) * e0 * UDX
    rel = (row["reflected_W"] + corner) / flux - 1.0
    check(abs(rel) < 1e-6, "%s: the energy flux reflected at the wall equals the incident flux c_g |cos(theta0)| E0 W"
          " = %.6e W (reflection coefficient 1; rel diff %.1e; reflected_W = %.6e W excludes the corner cell's"
          " diagonal flux %.4e W that crosses into the lateral Neumann side and is booked as outflow)"
          % (name, flux, rel, row["reflected_W"], corner))
    check(abs(row["imbalance_W"]) < 1e-6 * row["in_W"], "%s: ledger closes: |imbalance|/in = %.1e"
          % (name, abs(row["imbalance_W"]) / row["in_W"]))


def half_diff(rfull, rhalf, name, rec):
    """半分の領域と全体の北半分の最大の差と、全体の北半分の最大の絶対値(平均波向は 360° で折り返す差)"""
    f = read_bil("%s/%s%s.bil" % (rfull, name, rec), SNX, SNY)
    h = read_bil("%s/%s%s.bil" % (rhalf, name, rec), SNX, SNH)
    cells = [(j, i) for j in range(SNH) for i in range(SNX) if f[j][i] != -9999.0]
    amax = max(abs(f[j][i]) for (j, i) in cells) or 1.0
    d = 0.0
    for (j, i) in cells:
        x = abs(h[j][i] - f[j][i])
        if name == "Wa":
            x = min(x, 360.0 - x)
        d = max(d, x)
    return d, amax


# 比べる量(名前, 許容, 許容の基準 abs = 絶対値・max = 全体の最大の絶対値に対する比)
SYM_NAMES = [("Wh", 1e-5, "abs"), ("Wa", 1e-3, "abs"), ("Wu", 1e-5, "max"), ("Wb", 1e-5, "max"),
             ("Wr", 1e-5, "max"), ("Wfx", 1e-5, "max"), ("Wfy", 1e-5, "max"), ("Wsx", 1e-5, "max"),
             ("Wsy", 1e-5, "max")]


def compare_halves(rfull, rhalf, rhalfn, rec, label):
    for n, tol, kind in SYM_NAMES:
        d, amax = half_diff(rfull, rhalf, n, rec)
        dn, _ = half_diff(rfull, rhalfn, n, rec)
        lim = tol if kind == "abs" else tol * amax
        if n == "Wa":
            tail = "<= %.0e deg; lateral Neumann instead of reflection: %.1f deg" % (tol, dn)
        elif n == "Wh":
            tail = "<= %.0e m; lateral Neumann instead of reflection: %.3f m, %.1f%% of max H" % (tol, dn,
                                                                                               100.0 * dn / amax)
        else:
            tail = "<= %.0e of max; lateral Neumann instead of reflection: %.1f%% of max |%s|" % (tol,
                                                                                               100.0 * dn / amax, n)
        check(d <= lim, "%s: %s of the half domain equals the north half of the whole domain: max |diff| = %.1e (%s)"
              % (label, n, d, tail))


def case_sym(rfull, rhalf, rhalfn):
    print("== sym (%s, %s vs %s): mound on a plane beach, symmetric about the middle line; the half domain"
          " (north half) reflects on the line (quasi-steady solution at the start, still water)"
          % (rhalf, rhalfn, rfull))
    compare_halves(rfull, rhalf, rhalfn, "0000", "sym")


def case_rt(runst, rrt):
    print("== rt (%s vs %s): ledger rows after the restart continue the straight run" % (rrt, runst))
    a = read_csv(runst + "/wavefield.csv")
    b = read_csv(rrt + "/wavefield.csv")
    ta = {r["t_s"]: r for r in a}
    rows = [r for r in b if r["t_s"] in ta]
    check(len(rows) >= 3, "rt: the continuation writes ledger rows (%d)" % len(rows))
    worst = 0.0
    for r in rows:
        ra = ta[r["t_s"]]
        for k in ("in_J", "out_J", "storage_J", "reflected_J"):
            ref = max(abs(ra[k]), 1e-30)
            worst = max(worst, abs(r[k] - ra[k]) / ref)
    check(worst < 1e-12, "rt: the cumulative ledger including reflected_J continues the straight run (max rel diff"
          " %.1e; the restart re-associates the row sums)" % worst)
    last = a[-1]
    check(last["reflected_J"] > 0.0, "rt: the reflected energy accumulates (reflected_J = %.4e J at t = %.0f s)"
          % (last["reflected_J"], last["t_s"]))


def case_coupled(rfull, rhalf, rhalfn):
    """双方向の連成(f_wf_current = 1)。開始時(静水 = 流れの作用 0 の段 W3 の経路)は一致を確かめ、
    終わり(流れが波を変えたあと)は流れの解の対称性も含むので差を表示するだけ"""
    print("== coupled (%s, %s vs %s): two-way coupling (f_wf_current = 1) on the symmetric bathymetry"
          % (rhalf, rhalfn, rfull))
    compare_halves(rfull, rhalf, rhalfn, "0000", "coupled t=0")
    tend = read_csv(rfull + "/wavefield.csv")[-1]["t_s"]
    for n in ("Wh", "Wa", "u", "v", "H"):
        d, amax = half_diff(rfull, rhalf, n, "9998")
        dn, _ = half_diff(rfull, rhalfn, n, "9998")
        if n == "Wa":
            print("     (info) t = %.0f s, %s: half domain with the reflecting line max |diff| = %.2e deg;"
                  " with lateral Neumann %.2f deg" % (tend, n, d, dn))
        else:
            print("     (info) t = %.0f s, %s: half domain with the reflecting line max |diff| = %.2e (%.3f%% of max"
                  " |%s| = %.3g); with lateral Neumann %.2e (%.1f%%)"
                  % (tend, n, d, 100.0 * d / amax, n, amax, dn, 100.0 * dn / amax))


def case_frozen(rfull, rhalf):
    """開始時の波の外力を固定して流れだけを解いた全体と半分の比較(流れの壁と対称の線の違い。表示)"""
    print("== frozen (%s vs %s): the same frozen wave forcing; only the flow evolves (report)" % (rhalf, rfull))
    for n in ("Wh", "Wfx", "Wfy"):
        d, _ = half_diff(rfull, rhalf, n, "9998")
        check(d == 0.0, "frozen: %s at the end is identical in the half and the whole domain (max |diff| = %.1e):"
              " the forcing does not depend on the flow" % (n, d))
    for n in ("u", "v", "H"):
        d, amax = half_diff(rfull, rhalf, n, "9998")
        print("     (info) t = 600 s, %s: half domain (flow wall on the line) max |diff| = %.2e (%.1f%% of max |%s| ="
              " %.3g): the flow wall closes the diagonal edges that cross the symmetry line in the whole domain"
              % (n, d, 100.0 * d / amax, n, amax))


def main():
    if len(sys.argv) < 3:
        print(USAGE)
        sys.exit(2)
    kind, args = sys.argv[1], sys.argv[2:]
    if kind == "basin":
        case_basin(args[0])
    elif kind == "chan":
        case_chan(args[0])
    elif kind == "cur":
        case_cur(args[0], args[1])
    elif kind == "chanr":
        case_chanr(args[0], args[1])
    elif kind == "wall":
        case_wall(args[0], "wall")
    elif kind == "wallw":
        case_wall(args[0], "wallw")
    elif kind == "sym":
        case_sym(args[0], args[1], args[2])
    elif kind == "rt":
        case_rt(args[0], args[1])
    elif kind == "coupled":
        case_coupled(args[0], args[1], args[2])
    elif kind == "frozen":
        case_frozen(args[0], args[1])
    else:
        print(USAGE)
        sys.exit(2)
    if failed:
        print("FAIL: %d check(s) failed" % len(failed))
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
