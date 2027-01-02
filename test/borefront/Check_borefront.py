#!/usr/bin/env python3
"""test/borefront の検定(段波の先頭だけに働く人工粘性 f_bore_visc = 1。developer.md §283)。

  (1) tank   : 浅い水のある閉じた水槽の部分ダム破壊(param.txt)。水量の保存(Log の S の変化が TOL_VOL 以下)、
               クーラン数の最大が CN_MAX 未満、乾いた床へ上がったセルが N_WET 以上、粘性なしの計算と最大水深が
               D_VISC m より違うセルが N_VISC 以上(構成が、段波と、乾いた床への前縁の両方を通っていることの確認)。
  (2) restart: 途中で保存して再開した計算が、通しの計算と一致する(終了時の H・u・v の bil、再開した時刻より
               後の Log.txt の行、再開後のプローブの行がバイト一致)。
  (3) nohist : 粘性なしで保存した状態から粘性ありで再開した計算(1 つ前のステップの水深がない)が、最後まで進み、
               水量を保存する。
  (4) line   : 一様な流れ u0 に乗ったダム破壊。
        (a) 粘性あり(on)の、先頭の尖りの高さが、段差の TOL_ON[u0] 倍以下。
        (b) 粘性なし(no)の尖りが、on の RATIO 倍以上(検定が、粘性の働きを見分けられること)。
        (c) on の先頭の位置が解と TOL_X m 以内、うしろの水深が解と TOL_H(段差に対する比)以内。
        (d) 時間中心の併用(tc)の尖りが、段差の TOL_TC 倍以下。時間刻みを半分にすると(dt)、u0 = +4 m/s の
            尖りが on より低い。
        (e) 粘性のある構成は、段波のまわりで、流れに直角な向きに一様(行の差が TOL_ROW m 以下。側方 Neumann の辺の
            面に粘性の項がないと、0.03 m 以上になる)。北へ進む段波(ty)の水深が、東へ進む段波(on)と TOL_T m 以内で
            同じ。
        4 段の再計算(rk)・粘性なし(no・sn)・強い段波(st)の値は、表に出すだけで、判定しない((b)・(e) を除く)。
  (5) steady : 起伏を越える定常の流れ。落ち着いた後の水深が、粘性の有無で TOL_STD m 以内で同じ。
  (6) wave   : 小さな定在波(振幅が水深の 1 %)。粘性のある計算の、ない計算に対する振幅の比が、線形の波の見積りと
               TOL_WAVE 以内。振幅が 5 % の波の比は、表に出すだけ。

  python3 Check_borefront.py tank <粘性あり> <粘性なし>   (1)
  python3 Check_borefront.py restart <通し> <再開>        (2)
  python3 Check_borefront.py nohist <再開>                (3)
  python3 Check_borefront.py line [table]                 (4)。table で表も出す
  python3 Check_borefront.py steady                       (5)
  python3 Check_borefront.py wave                         (6)
失敗があれば終了コード 1。
"""
import array
import math
import os
import re
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_borefront.py: checks of test/borefront (artificial viscosity at the front of bores, f_bore_visc = 1)

  python3 Check_borefront.py tank <with> <without>        (1) partial dam break in a closed tank
  python3 Check_borefront.py restart <full> <restarted>   (2) a restarted run matches the full run
  python3 Check_borefront.py nohist <restarted>           (3) restart without the depth of the previous step
  python3 Check_borefront.py line [table]                 (4) dam break carried by a uniform flow; table prints the table
  python3 Check_borefront.py steady                       (5) steady flow over a hump
  python3 Check_borefront.py wave                         (6) small standing wave
Exit code 1 on any failure.
"""

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_init as mi   # noqa: E402

TOL_VOL, CN_MAX = 1e-12, 0.5
N_WET, D_VISC, N_VISC = 50, 0.05, 100
DD = 1e-3                          # 移動限界水深 dd (m。既定)
TOL_ON = {-2.0: 0.08, -1.6: 0.08, -0.8: 0.08, 0.0: 0.08, 2.0: 0.12, 4.0: 0.18}
RATIO = 4.0
TOL_X, TOL_H = 5.0, 0.005
TOL_TC = 0.05
TOL_ROW, TOL_T = 2e-3, 1e-4
NEAR = 60                          # 段波のまわりとみなすセルの数(前後)
TOL_STD = 1e-3
TOL_WAVE = 0.002


def read_bil(resdir, name, nx, ny):
    """bil(float32・リトルエンディアン。先頭行が北端)を、行ごとのリストの並び(ny 行 × nx 列)で返す。
    標準ライブラリだけで読む(CI のランナーには numpy がない。developer.md §10)。"""
    a = array.array("f")
    with open(f"{resdir}/{name}.bil", "rb") as f:
        a.frombytes(f.read())
    if sys.byteorder != "little":
        a.byteswap()
    if len(a) != nx * ny:
        raise SystemExit(f"FAIL: {resdir}/{name}.bil is not {nx} x {ny} ({len(a)})")
    return [a[j * nx:(j + 1) * nx].tolist() for j in range(ny)]


def read_log(resdir):
    """Log.txt の行を (時刻 s, S, Cn_max, 行の文字列) の並びで返す。"""
    rows = []
    for line in open(f"{resdir}/Log.txt"):
        c = line.split()
        if not c or not c[0][0].isdigit():
            continue
        hh, mm, ss = c[0].split(":")
        rows.append((int(hh) * 3600 + int(mm) * 60 + float(ss), float(c[2]), float(c[5]), line))
    return rows


def param_value(path, key):
    m = re.search(rf"^\s*{key}\s*=\s*([^!\s]+)", open(path, encoding="utf-8").read(), re.M)
    if not m:
        raise SystemExit(f"FAIL: {path} has no {key}")
    return float(m.group(1))


# ---------------- (1) tank ----------------
def check_tank(resdir, nodir):
    ok = True
    # param.txt が make_init.py の定数と同じ格子・時間であること
    here = os.path.dirname(os.path.abspath(__file__))
    for key, val in (("dt", mi.TANK_DT), ("tt", mi.TANK_TT), ("nx", mi.TANK_NX), ("ny", mi.TANK_NY),
                     ("dx", mi.TANK_DX), ("dy", mi.TANK_DX), ("rn0", mi.TANK_RN)):
        if param_value(f"{here}/param.txt", key) != val:
            print(f"FAIL (1) tank: {key} in param.txt differs from the value {val} in make_init.py")
            ok = False
    rows = read_log(resdir)
    cn = max(r[2] for r in rows)
    dvol = max(abs(r[1] - rows[0][1]) for r in rows) / rows[0][1]
    nx, ny = mi.TANK_NX, mi.TANK_NY
    h0, hmax, hno = ([v for row in read_bil(d, n, nx, ny) for v in row]
                     for d, n in ((resdir, "H0000"), (resdir, "H9999"), (nodir, "H9999")))
    n_wet = sum(1 for a, b in zip(h0, hmax) if a < DD <= b)
    dif = [b - a for a, b in zip(hmax, hno)]
    n_visc = sum(1 for d in dif if abs(d) > D_VISC)
    print(f"  tank: Cn_max {cn:.4f}, change of the water volume (relative) {dvol:.1e}, dry cells wetted {n_wet}, "
          f"cells whose highest depth changes by more than {D_VISC:g} m with the viscosity {n_visc} "
          f"(up to {max(dif):.2f} m lower, {-min(dif):.2f} m higher)")
    if not cn < CN_MAX:
        print(f"FAIL (1) tank: max Courant number {cn:.4f} is {CN_MAX} or more")
        ok = False
    if dvol > TOL_VOL:
        print(f"FAIL (1) tank: the water volume is not conserved (relative {dvol:.2e} > {TOL_VOL:.0e})")
        ok = False
    for n, lim, what in ((n_wet, N_WET, "dry cells wetted"), (n_visc, N_VISC, "cells changed by the viscosity")):
        if n < lim:
            print(f"FAIL (1) tank: {what} {n} (< {lim}); the configuration does not exercise the viscosity and dry beds")
            ok = False
    return ok


# ---------------- (2) restart ----------------
def check_restart(full, rst):
    ok = True
    for name in ("H9998", "u9998", "v9998"):
        a, b = (open(f"{d}/{name}.bil", "rb").read() for d in (full, rst))
        if a != b:
            print(f"FAIL (2) restart: {name}.bil differs between the uninterrupted and the restarted runs")
            ok = False
    # Log.txt の最大の列(Cn_max・h_max・V_max)は、前の行からの間の最大なので、再開した計算の最初の行
    # (再開した時刻の瞬間の値)は通しの計算の同じ時刻の行と違う。その後の行を比べる
    rr = read_log(rst)
    t1 = rr[0][0]
    rr = rr[1:]
    rf = [r for r in read_log(full) if r[0] > t1 + 1e-9]
    if not rr or [r[3] for r in rf] != [r[3] for r in rr]:
        print(f"FAIL (2) restart: the lines of Log.txt for t > {t1:g} s differ")
        ok = False
    nrow = 0
    for k in range(1, len(mi.TANK_PROBES) + 1):
        pf, pr = ([ln for ln in open(f"{d}/probes/probe{k:04d}.csv") if not ln.startswith("#")] for d in (full, rst))
        tail = pf[len(pf) - len(pr):]
        nrow += len(pr)
        if not pr or tail != pr:
            print(f"FAIL (2) restart: the lines of probe {k} after the restart differ")
            ok = False
    print(f"  restart: restarted at t = {t1:g} s; compared H, u, v at the end (bil), {len(rr)} lines of Log.txt, {nrow} probe lines")
    return ok


# ---------------- (3) nohist ----------------
def check_nohist(rst):
    ok = True
    rows = read_log(rst)
    dvol = max(abs(r[1] - rows[0][1]) for r in rows) / rows[0][1]
    cn = max(r[2] for r in rows)
    print(f"  nohist: t = {rows[0][0]:g}-{rows[-1][0]:g} s, Cn_max {cn:.4f}, change of the water volume (relative) {dvol:.1e}")
    if rows[-1][0] < mi.TANK_TT - 20.0 * mi.TANK_DT:
        print("FAIL (3) nohist: the run did not reach the end time")
        ok = False
    if dvol > TOL_VOL or not cn < CN_MAX:
        print(f"FAIL (3) nohist: the change of the water volume {dvol:.2e} or the Courant number {cn:.4f} is outside the criteria")
        ok = False
    return ok


# ---------------- (4) line ----------------
def line_rows(case, name):
    """段波の進む向きに並べた分布(流れに直角な向きの 8 本)。"""
    axis = mi.LINE_CASES[case][3]
    if axis == "x":
        return read_bil(f"result_{case}", name, mi.LINE_NX, mi.LINE_NY)
    a = read_bil(f"result_{case}", name, mi.LINE_NY, mi.LINE_NX)[::-1]      # 先頭の行を南端にする
    return [[row[i] for row in a] for i in range(mi.LINE_NY)]


def line_profile(case, name, i1=0, i2=None):
    """中央の行の分布と、列 i1〜i2 での行の差の最大。"""
    a = line_rows(case, name)
    return a[mi.LINE_NY // 2], max(abs(v - w) for r in a for v, w in zip(r[i1:i2], a[0][i1:i2]))


def measure(case):
    """尖りの高さ ÷ 段差、先頭の位置の差 (m)、うしろの水深の差 ÷ 段差、先頭の幅(セル)、行の差の最大 (m)。

    尖り    解の段波が T/3 から終わりまでに通った所の、全ステップの最大の水深(H9999)の平均 − 解のうしろの水深
    位置    水深が、段波の前後の水深の平均になる所(セルの間は線形)。最後の 5 枚の出力の平均
    うしろ  先頭の 5〜25 セルうしろの平均。T/3 から終わりまでの出力の平均
    幅      終わりの時刻の、段差の 10 % と 90 % の水深の間の距離
    """
    u0, (hl, hr), _, _, _ = mi.LINE_CASES[case]
    hm, _, s = mi.stoker(hl, hr)
    dx, jump, v = mi.LINE_DX, hm - hr, s + u0
    n = round(mi.LINE_TT / mi.LINE_DTF)
    i1, i2 = int((mi.LINE_XD + v * mi.LINE_TT / 3) / dx), int((mi.LINE_XD + v * mi.LINE_TT) / dx) - 5
    hmax, rowd = line_profile(case, "H9999", i1, i2)
    spike = sum(hmax[i1:i2]) / (i2 - i1) - hm
    err, lev = [], []
    for k in range(n // 3, n + 1):
        xb = mi.LINE_XD + v * k * mi.LINE_DTF
        j = int(xb / dx)
        h, d = line_profile(case, "H%04d" % k, j - NEAR, j + NEAR)
        rowd = max(rowd, d)
        mid = 0.5 * (hm + hr)
        c = [q for q in range(j - 45, j + 45) if h[q] >= mid > h[q + 1]]
        if not c:
            return math.nan, math.nan, math.nan, math.nan, rowd
        i = c[-1]
        err.append((i + 0.5 + (h[i] - mid) / (h[i] - h[i + 1])) * dx - xb)
        b = h[i - 25:i - 5]
        lev.append(sum(b) / len(b) - hm)

    def cross(f):
        q = [q for q in range(i - 20, i + 20) if h[q] >= hr + f * jump > h[q + 1]][-1]
        return q + (h[q] - hr - f * jump) / (h[q] - h[q + 1])
    return (spike / jump, sum(err[-5:]) / 5, sum(lev) / len(lev) / jump, cross(0.1) - cross(0.9), rowd)


def check_line(table):
    ok = True
    res = {c: measure(c) for c in mi.LINE_CASES}
    if table:
        hm, um, s = mi.stoker(*mi.WEAK)
        print(f"  theory (weak bore): depth behind {hm:.4f} m, jump {hm - mi.WEAK[1]:.4f} m, speed {s:.4f} m/s, "
              f"flow behind {um:.4f} m/s")
        hm, um, s = mi.stoker(*mi.STRONG)
        print(f"  theory (strong bore): depth behind {hm:.4f} m, jump {hm - mi.STRONG[1]:.4f} m, speed {s:.4f} m/s, "
              f"flow behind {um:.4f} m/s")
        print("  case       u0    spike (% of the jump)  (m)   front (m)  level behind (% of the jump)  width (cells)")
        for c, (sp, ex, lv, wd, rd) in res.items():
            jump = mi.stoker(*mi.LINE_CASES[c][1])[0] - mi.LINE_CASES[c][1][1]
            print(f"  {c:8s} {mi.LINE_CASES[c][0]:+5.1f}  {100 * sp:8.1f}            {sp * jump:6.3f}  {ex:+8.1f}"
                  f"  {100 * lv:+10.2f}                  {wd:8.1f}")
    for u in mi.U0:
        on, no = res["on_" + mi.tag(u)], res["no_" + mi.tag(u)]
        if not on[0] <= TOL_ON[u]:
            print(f"FAIL (4a) u0 = {u:+g} m/s: the spike is {100 * on[0]:.1f} % of the jump (> {100 * TOL_ON[u]:g} %)")
            ok = False
        if not no[0] >= RATIO * on[0]:
            print(f"FAIL (4b) u0 = {u:+g} m/s: the spike without the viscosity ({100 * no[0]:.1f} %) is not {RATIO:g} times that with it")
            ok = False
        if not (abs(on[1]) <= TOL_X and abs(on[2]) <= TOL_H):
            print(f"FAIL (4c) u0 = {u:+g} m/s: front {on[1]:+.1f} m (limit {TOL_X:g}) or level behind {100 * on[2]:+.2f} % (limit {100 * TOL_H:g} %)")
            ok = False
    for c in res:
        if c.startswith("tc_") and not res[c][0] <= TOL_TC:
            print(f"FAIL (4d) {c}: the spike is {100 * res[c][0]:.1f} % of the jump (> {100 * TOL_TC:g} %)")
            ok = False
        if "f_bore_visc" in mi.LINE_CASES[c][4] and not res[c][4] <= TOL_ROW:
            print(f"FAIL (4e) {c}: difference between rows {res[c][4]:.1e} m (> {TOL_ROW:.0e})")
            ok = False
    if not res["dt_p40"][0] < res["on_p40"][0]:
        print("FAIL (4d) dt_p40: halving the time step does not lower the spike at u0 = +4 m/s")
        ok = False
    d, v = 0.0, mi.stoker(*mi.WEAK)[2] + mi.LINE_CASES["ty_m16"][0]
    for k in range(1, round(mi.LINE_TT / mi.LINE_DTF) + 1):
        j = int((mi.LINE_XD + v * k * mi.LINE_DTF) / mi.LINE_DX)
        a, b = (line_profile(c, "H%04d" % k)[0][j - NEAR:j + NEAR] for c in ("ty_m16", "on_m16"))
        d = max(d, max(abs(p - q) for p, q in zip(a, b)))
    print(f"  line: largest spike with the viscosity {100 * max(res['on_' + mi.tag(u)][0] for u in mi.U0):.1f} %, without "
          f"{100 * max(res['no_' + mi.tag(u)][0] for u in mi.U0):.1f} % of the jump; north-south and east-west bores differ by {d:.1e} m; "
          f"difference between rows with the viscosity {max(res[c][4] for c in res if 'f_bore_visc' in mi.LINE_CASES[c][4]):.1e} m")
    if d > TOL_T:
        print(f"FAIL (4e) the bore travelling north differs from that travelling east by {d:.1e} m (> {TOL_T:.0e})")
        ok = False
    return ok


# ---------------- (5) steady ----------------
def check_steady():
    ok = True
    a, b = ([v for r in read_bil(f"result_steady_{k}", "H9998", mi.STD_NX, mi.STD_NY) for v in r] for k in ("on", "no"))
    c = [v for r in read_bil("result_steady_on", "H0009", mi.STD_NX, mi.STD_NY) for v in r]
    u = [v for r in read_bil("result_steady_on", "u9998", mi.STD_NX, mi.STD_NY) for v in r]
    d = max(abs(v - w) for v, w in zip(a, b))
    still = max(abs(v - w) for v, w in zip(a, c))
    fr = max(w / math.sqrt(mi.G * v) for v, w in zip(a, u))
    print(f"  steady: largest Froude number {fr:.2f}, smallest depth {min(a):.2f} m, change in the last {mi.STD_TT / 10:g} s {still:.1e} m, "
          f"difference with and without the viscosity {d:.1e} m")
    if fr < 1.2:
        print(f"FAIL (5) steady: the flow over the hump is not supercritical (Froude number {fr:.2f})")
        ok = False
    if d > TOL_STD:
        print(f"FAIL (5) steady: the viscosity changes the steady depth by {d:.1e} m (> {TOL_STD:.0e})")
        ok = False
    return ok


# ---------------- (6) wave ----------------
def wave_amplitude(case):
    """1 周期ごとの、水面の形の 1 波長の成分の振幅の最大。最後の周期 ÷ 始めの周期を返す。"""
    n = round(mi.WAVE_NP * mi.wave_period() / mi.WAVE_DT)
    w = [math.cos(2.0 * math.pi * (i + 0.5) / mi.WAVE_NX) for i in range(mi.WAVE_NX)]
    a = []
    for k in range(1, n + 1):
        h = read_bil(f"result_{case}", "H%04d" % k, mi.WAVE_NX, mi.WAVE_NY)[mi.WAVE_NY // 2]
        a.append(abs(sum(v * c for v, c in zip(h, w)) * 2.0 / mi.WAVE_NX))
    m = n // mi.WAVE_NP
    return max(a[-m:]) / max(a[:m])


def wave_theory(amp):
    """4 周期で、粘性が小さな定在波を弱める比の見積り(独自。README.md)。

    線形の定在波に Q = c A (∂h/∂t)^2/H を置き、1 周期に失うエネルギーから da/dt = −(16/(9π²)) c A k² ω a²/H。
    始めの振幅 amp から解くと a/amp = 1/(1 + 16/(9π²) c A k² ω t amp/H)(c = 2、ωt = 2π × 4 周期)。
    """
    k = 2.0 * math.pi / (mi.WAVE_NX * mi.WAVE_DX)
    x = 16.0 / (9.0 * math.pi ** 2) * 2.0 * (k * mi.WAVE_DX) ** 2 * 2.0 * math.pi * (mi.WAVE_NP - 1) * amp / mi.WAVE_H
    return 1.0 / (1.0 + x)


def check_wave():
    ok = True
    for s, lab in (("s", "1 %"), ("l", "5 %")):
        on, no = wave_amplitude(f"wave_{s}_on"), wave_amplitude(f"wave_{s}_no")
        th = wave_theory(mi.WAVE_A[s])
        print(f"  wave: amplitude {lab} of the depth, last period / first period: {on:.4f} with and {no:.4f} without the viscosity; "
              f"ratio {on / no:.4f}, estimate for small waves {th:.4f}")
        if s == "s" and abs(on / no - th) > TOL_WAVE:
            print(f"FAIL (6) wave: the damping of the small wave differs from the estimate by {abs(on / no - th):.4f} (> {TOL_WAVE})")
            ok = False
    return ok


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "tank" and len(sys.argv) == 4:
        ok = check_tank(sys.argv[2], sys.argv[3])
    elif mode == "restart" and len(sys.argv) == 4:
        ok = check_restart(sys.argv[2], sys.argv[3])
    elif mode == "nohist" and len(sys.argv) == 3:
        ok = check_nohist(sys.argv[2])
    elif mode == "line":
        ok = check_line(len(sys.argv) > 2 and sys.argv[2] == "table")
    elif mode == "steady":
        ok = check_steady()
    elif mode == "wave":
        ok = check_wave()
    else:
        print(USAGE)
        sys.exit(2)
    if not ok:
        sys.exit(1)
    print(f"  ok   Check_borefront.py {mode}")


if __name__ == "__main__":
    main()
