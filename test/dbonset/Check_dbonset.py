#!/usr/bin/env python3
"""dbonset(降伏による静止と動き出し)の検定。

  使い方: Check_dbonset.py [table]   (table を付けると判定の前にケースごとの値を表で出す)

一様な斜面の全面の層(make_init.py)の、壁から MARGIN 以上離れた内部の流速を、計算終了時刻 T の
出力(u・v)から読み、剛体の滑りの解析解と比べる。
  解析解: G < μ なら静止、G > μ なら V(T) = g_e (G − μ) T、向きは斜面の下り向き
          (μ = tanφ sC/(1 + sC)。make_init.py と同じ定数。g_e は重力補正なしの構成で g、
          ありの構成(_gc)で g cos²θ = g/(1 + G²))
  (1) 静止: G = 0.9 μ の全ケースで内部の速さの最大が 0
  (2) 速さ: G = 1.1 μ・1.3 μ の全ケースで内部の速さの平均が解析解に相対 TOL_V 以内
  (3) 一様: 内部の速さの (最大 − 最小)/ 平均 が TOL_U 以内(層全体が一体で滑る)
  (4) 向き: 内部の平均流速の向きが斜面の下り向きから TOL_DEG 以内
(2)〜(4) は谷の向き 0°・22.5°・45° と 8 近傍・4 近傍のすべてで、重力補正なし・ありの両方を
判定する(格子の向きによらないことの検定)。出力は f12.4 の印字なので、速さの比較は印字の桁で足りる大きさの許容にしている。
流速の v は格子の行が増える向き(南)が正なので、向きは atan2(−v, u) で求める。
  (5) 安全率: 斜面安定判定(_fs の構成。c' = 0・地下水なし)の、壁から FS_MARGIN 以上離れた内部の
      Fs が tanφs/G に相対 TOL_FS 以内(最急勾配 tanθ = G が向きによらないこと。D∞。§92。
      8 近傍の最大の勾配では 22.5° で G cos22.5° になり Fs が 8 % 大きく出る)
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_init as mi

G = 9.8                      # param の gg(既定)と対
MARGIN = 18.0                # 壁からの距離 (m)。壁で生じる乱れ(内部の平均から相対 0.1 % 以上)は T までに
                             #   最大 15.5 m 入り込む(1.1 μ・0°)
TOL_V, TOL_U, TOL_DEG = 0.015, 0.01, 0.5
FS_MARGIN = 1.0              # 安全率の内部(閉じた壁の外は勾配の候補にならないので、壁際の 1 列を除く)
TOL_FS = 1.0e-3


def read_txt(path):
    return [[float(v) for v in line.split()] for line in open(path) if line.strip()]


def last_frame(rdir):
    """出力の最後の通常フレームの番号。"""
    return max(int(l.split(",")[0]) for l in open(f"{rdir}/FILENUMBER.csv")
               if not l.startswith("#") and int(l.split(",")[0]) < 9000)


def inner(a, margin):
    """壁から margin 以上離れたセルの値の一覧(a は出力の行列。先頭行が北端)。"""
    a = a[::-1]                                     # 行 0 が南端
    n = len(a)
    out = []
    for j in range(n):
        y = (j + 0.5) * mi.DX
        for i in range(n):
            x = (i + 0.5) * mi.DX
            if min(x, y, mi.L - x, mi.L - y) >= margin:
                out.append(a[j][i])
    return out


def interior(case):
    """内部セルの (u, v) の一覧(出力の最後の通常フレーム)。"""
    rdir = f"result_{case}"
    k = last_frame(rdir)
    u = inner(read_txt(f"{rdir}/u{k:04d}.txt"), MARGIN)
    v = inner(read_txt(f"{rdir}/v{k:04d}.txt"), MARGIN)
    return list(zip(u, v))


def check_fs(show):
    """(5) 斜面安定判定の安全率。"""
    ok = True
    rows = []
    fsref_tan = math.tan(math.radians(mi.FS_PHI))
    for ratio, theta in mi.CASES_FS:
        case = mi.fs_name(ratio, theta)
        rdir = f"result_{case}"
        fs = inner(read_txt(f"{rdir}/Fs{last_frame(rdir):04d}.txt"), FS_MARGIN)
        ref = fsref_tan / (ratio * mi.MU)
        lo, hi = min(fs), max(fs)
        rows.append((case, ratio, theta, ref, lo, hi))
        err = max(abs(lo / ref - 1.0), abs(hi / ref - 1.0))
        if err > TOL_FS:
            print(f"FAIL (5) {case}: interior safety factor {lo:.4f} to {hi:.4f} deviates from tanφs/G = {ref:.4f} by "
                  f"{100 * (max(abs(lo - ref), abs(hi - ref)) / ref):.2f} %")
            ok = False
    if show or not ok:
        print("case              G/mu  theta  Fs_ref   Fs_min   Fs_max")
        for case, ratio, theta, ref, lo, hi in rows:
            print(f"{case:16s} {ratio:5.2f} {theta:6.1f} {ref:7.4f} {lo:8.4f} {hi:8.4f}")
    return ok


def main():
    show = "table" in sys.argv[1:]
    ok = True
    rows = []
    for ratio, theta, nb, gc in mi.CASES:
        case = mi.case_name(ratio, theta, nb, gc)
        uv = interior(case)
        sp = [math.hypot(a, b) for a, b in uv]
        g = ratio * mi.MU
        vref = max(mi.gacc(ratio, gc, G) * (g - mi.MU) * mi.TT, 0.0)
        um = sum(a for a, _ in uv) / len(uv)
        vm = sum(b for _, b in uv) / len(uv)
        smean = sum(sp) / len(sp)
        ang = math.degrees(math.atan2(-vm, um)) if smean > 0 else float("nan")
        rows.append((case, ratio, theta, nb, gc, vref, smean, max(sp), min(sp), ang))
        if ratio < 1.0:
            if max(sp) != 0.0:
                print(f"FAIL (1) {case}: does not stay at rest (max interior speed {max(sp):.4f} m/s)")
                ok = False
        else:
            if abs(smean / vref - 1.0) > TOL_V:
                print(f"FAIL (2) {case}: interior speed {smean:.4f} m/s deviates from the analytical solution {vref:.4f} m/s by "
                      f"{100 * (smean / vref - 1):+.1f} %")
                ok = False
            if smean <= 0.0:
                print(f"FAIL (3)(4) {case}: the interior does not move")
                ok = False
                continue
            if (max(sp) - min(sp)) / smean > TOL_U:
                print(f"FAIL (3) {case}: the interior speed is not uniform ({min(sp):.4f} to {max(sp):.4f} m/s)")
                ok = False
            dang = (ang - theta + 180.0) % 360.0 - 180.0
            if abs(dang) > TOL_DEG:
                print(f"FAIL (4) {case}: flow direction {ang:.2f}° deviates from the downslope direction {theta:g}° by {dang:+.2f}°")
                ok = False
    if show or not ok:
        print("case                 G/mu  theta nb gc   V_ref   V_mean   V_max    V_min   angle")
        for case, ratio, theta, nb, gc, vref, sm, smax, smin, ang in rows:
            print(f"{case:19s} {ratio:5.2f} {theta:6.1f} {nb:2d} {gc:2d} {vref:7.4f} {sm:8.4f} {smax:8.4f} {smin:8.4f} {ang:7.2f}")
    ok = check_fs(show) and ok
    print("=== dbonset " + ("PASS" if ok else "FAIL") + " ===")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
