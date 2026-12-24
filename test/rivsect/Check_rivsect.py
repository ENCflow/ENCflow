#!/usr/bin/env python3
# rivsect: 岸が斜めの川を数セルで表したときの等流の流量を、列ごとのマニングの式と比べる
#   使い方: Check_rivsect.py         5 m 格子の 24 本の判定(result_<断面>_<向き>_<構成>/ を読む)
#           Check_rivsect.py fine    2.5 m 格子の 3 本の値を表示する(判定なし。Run.sh fine の後)
#   Python の標準ライブラリだけで書く(CI のランナーに numpy はない。developer.md §10)
#
# 流量は、測る断面(s = 0)より下流のセルの水の量が、2 つの出力の間に増えた分から求める(セルの流速の出力を使わないので、
# 連続式と同じ流量になる)。理論は、各列が自分の水深だけで決まる流速 u = u_n tanh(g S t / u_n)、u_n = h^(2/3) S^(1/2) / n で
# 流れるときの流量の和を、同じ時間だけ積分したもの。
#
# 判定(README の表):
#   (1) 測り方: 断面の上流・下流 100 m の平均の水深が、初めの水深から 5 mm 以内(両端の影響が届いていない)
#   (2) 床が平らな断面: 流量の比が 0° と 45° で 1 ± 0.03
#   (3) 岸が斜めの断面と、斜め 26.6° の平らな断面: 流量の比が表の下限以上・1.05 以下(いまの版の値を見張る)
#   (4) 行きと帰りのエッジ水深をそろえる設定(edge)は、床が平らな断面の流量を変えない: 既定との差が 0.005 以内
import math
import os
import struct
import sys

import make_init as M

NEAR, TOL_H = 100.0, 0.005
TOL_FLAT, UPPER, TOL_SAME = 0.03, 1.05, 0.005
LOWER = {("flat", "def"): (None, 0.92, None),                 # 0°・26.6°・45°
         ("trap", "def"): (0.88, 0.72, 0.88), ("trap", "noadv"): (0.94, 0.94, 0.97), ("trap", "edge"): (0.96, 0.79, 0.93),
         ("vee", "def"): (0.80, 0.64, 0.79), ("vee", "noadv"): (0.84, 0.82, 0.88), ("vee", "edge"): (0.90, 0.76, 0.86)}
LABEL = {"def": "default", "noadv": "no advection", "edge": "matched edge depth"}
ANGLE = {o: math.degrees(math.atan2(b, a)) for o, (a, b) in M.ORIENT}


def read_h(run, k, nx, ny):
    with open("result_%s/H%04d.bil" % (M.name(run), k), "rb") as f:
        return struct.unpack("<%df" % (nx * ny), f.read(4 * nx * ny))


def profile(sec, ori, dx):
    """川に沿う長さ 1 m あたりの、セルの水深ごとの幅 [(水深 m, 幅 m)](格子の模様がちょうど繰り返す長さで数える)"""
    a, b = dict(M.ORIENT)[ori]
    c = math.hypot(a, b)
    ni, nj = 20 * a, 20 * b                               # 模様は (a, b) セルごとに繰り返す
    w = int(math.ceil((M.B / 2 + 12.0) * c / dx)) + ni + nj
    count = {}
    for j in range(-w, w + 1):
        for i in range(-w, w + 1):
            p = i * a + j * b                             # s·c/dx。1 周期 a² + b² の 20 倍の中だけ
            if not 0 <= p < 20 * (a * a + b * b):
                continue
            z = M.zc(sec, (a * j - b * i) * dx / c)
            if z is not None and M.DEPTH[sec] - z > 0:
                h = round(M.DEPTH[sec] - z, 9)
                count[h] = count.get(h, 0) + 1
    return [(h, m * dx * dx / (20 * c * dx)) for h, m in sorted(count.items())]


def volume_exact(prof, t1, t2):
    """t1〜t2 に理論の流量で流れる水の量 (m³)。u_n tanh(a t) の積分は (u_n / a) ln cosh(a t)"""
    v = 0.0
    for h, w in prof:
        un = h ** (2.0 / 3.0) * math.sqrt(M.S) / M.RN
        a = M.GG * M.S / un
        v += w * h * un / a * (math.log(math.cosh(a * t2)) - math.log(math.cosh(a * t1)))
    return v


def conveyance(prof, dh=0.0):
    """水面を dh だけ上げたときの、列ごとのマニングの式の和 (m³/s)(濡れている列だけ)"""
    return sum(w * (h + dh) ** (5.0 / 3.0) for h, w in prof) * math.sqrt(M.S) / M.RN


def measure(run):
    """(流量の比, 流量 m³/s, 理論の等流の流量 m³/s, s = 0 の近くの水深の変化 m, 同じ流量を流すのに要る水深の増え m)"""
    sec, ori, _mode, dx = run
    nx, ny, cells = M.grid(sec, ori, dx)
    n = int(round(M.TEND / M.TOUT))
    vol = []
    for k in (n - 1, n):
        h = read_h(run, k, nx, ny)
        vol.append(math.fsum(h[j * nx + i] for i, j, s, _ in cells if s > 0) * dx * dx)
    dev = 0.0
    for a in (-NEAR, 0.0):                                # 上流側・下流側の、平均の水深の変化
        d = [h[j * nx + i] - max(M.DEPTH[sec] - M.zc(sec, y), 0.0) for i, j, s, y in cells if a <= s < a + NEAR]
        dev = max(dev, abs(math.fsum(d) / len(d)))
    prof = profile(sec, ori, dx)
    r = (vol[1] - vol[0]) / volume_exact(prof, (n - 1) * M.TOUT, n * M.TOUT)
    qm, lo, hi = conveyance(prof), -0.5, 3.0
    for _ in range(60):                                   # 通水能が r 倍の断面に、理論の等流の流量を流す水深
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if r * conveyance([(h, w) for h, w in prof if h + mid > 0], mid) < qm else (lo, mid)
    return r, r * qm, qm, dev, lo


def table(runs, res):
    print("discharge ratio = computed / column-by-column Manning; depth = extra depth needed to carry the Manning discharge")
    print("%-16s %6s %5s  %8s %8s  %6s  %14s" % ("run", "angle", "dx m", "Q m3/s", "Manning", "ratio", "depth m (%)"))
    for run in runs:
        r = res[run]
        print("%-16s %5.1f° %5.1f  %8.2f %8.2f  %6.3f  %+6.3f (%+5.1f)"
              % (M.name(run), ANGLE[run[1]], run[3], r[1], r[2], r[0], r[4], 100 * r[4] / M.DEPTH[run[0]]))


def main():
    fine = sys.argv[1:] == ["fine"]
    runs = M.FINE if fine else M.RUNS
    res = {run: measure(run) for run in runs}
    table(runs, res)
    if fine:
        return 0
    ok_all = True

    def judge(ok, text):
        nonlocal ok_all
        ok_all = ok_all and ok
        print("%s : %s" % (text, "PASS" if ok else "FAIL"))

    print("")
    d = max(r[3] for r in res.values())
    judge(d <= TOL_H, "(1) largest change of the mean depth within %.0f m of the section = %.4f m (up to %.3f)" % (NEAR, d, TOL_H))
    for ori in ("r0", "r45"):
        r = res[("flat", ori, "def", M.DX)][0]
        judge(abs(r - 1) <= TOL_FLAT, "(2) flat bed, %4.1f°: ratio = %.4f (1 ± %.2f)" % (ANGLE[ori], r, TOL_FLAT))
    for (sec, mode), low in LOWER.items():
        for (ori, _), lo in zip(M.ORIENT, low):
            if lo is None:
                continue
            r = res[(sec, ori, mode, M.DX)][0]
            judge(lo <= r <= UPPER, "(3) %s, %4.1f°, %s: ratio = %.4f (%.2f to %.2f)"
                  % (sec, ANGLE[ori], LABEL[mode], r, lo, UPPER))
    for ori, _ in M.ORIENT:
        d = res[("flat", ori, "edge", M.DX)][0] - res[("flat", ori, "def", M.DX)][0]
        judge(abs(d) <= TOL_SAME, "(4) flat bed, %4.1f°: ratio with %s minus ratio with the default = %+.4f (within %.3f)"
              % (ANGLE[ori], LABEL["edge"], d, TOL_SAME))
    print("== rivsect (uniform flow in a river with sloping banks, a few cells wide) check: %s ==" % ("PASS" if ok_all else "FAIL"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
