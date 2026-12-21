#!/usr/bin/env python3
"""test/dryfront の判定(乾いた水平な床のダム崩壊。developer.md §193。Python の標準ライブラリだけ)。

  python3 Check_dryfront.py        result_<幾何>_fv1(f_front_velocity = 1)を判定し、
                                   result_<幾何>_fv0(= 0。既定)の同じ量を参考に表示する(判定しない)

読むもの: result_<幾何>_fv<値>/H000k.bil(水深。float32、北端の行が先頭)。幾何と Ritter の解は make_init.py。
  axis・diag は t = 0.5 s(H0002)と 1 s(H0004)、circle は t = 0.5 s(H0002)。

判定(f_front_velocity = 1 の 3 つの幾何):
  (1) 水量の保存      |V(t) − V(0)| / V(0) ≤ TOL_VOL
  (2) 横断に一様      行(axis)・斜めの列(diag)ごとの前縁 s_f の最大 − 最小 ≤ TOL_ROW
                      (前縁 s_f は、水深 ≥ dd のセルのうち水路に沿う座標 s の最大)
  (3) 水深の分布      L1 = Σ|h − h_R| / Σ h_R ≤ TOL_L1(−c0 t ≤ s ≤ 2 c0 t のセル。h は axis の全行、diag の中央の
                      5 本の斜めの列(|i − j| ≤ 2)の、同じ s のセルの平均。h_R は Ritter の解のセルの中心の値)
  (4) 水の広がり      ダムの下流(s > 0)の水の重心 s̄ = Σ s h / Σ h が Ritter の値 c0 t/2 に
                      |s̄ / (c0 t/2) − 1| ≤ TOL_CEN
  (5) 向き(1 次元)  |s_f(diag) − s_f(axis)| ≤ TOL_DIR × 2 c0 t(中央の前縁。同じ時刻)
  (6) 等方性(円)    circle の前縁の半径 r_f(16 の向きの ±1.5° の扇形で、水深 ≥ dd のセルの中心の半径の最大)の
                      (最大 − 最小) / (平均 − R0) ≤ TOL_ISO
限界として表示するだけ(判定しない): 中央の前縁 s_f(水深 dd)と、水深 1 cm の線の位置の、Ritter の解との差
(2 c0 t に対する割合)。
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import (G, H0, C0, DX, DD, R0, NX_AX, W_AX, N_DG, N_CI, T_LINE, T_CIRCLE, OUT_STEP,  # noqa: E402
                       axis_s, diag_s, diag_in, circle_xy, ritter, ritter_front)

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_VOL = 1.0e-6
TOL_ROW = 2 * DX
TOL_L1 = 0.03
TOL_CEN = 0.03
TOL_DIR = 0.10
TOL_ISO = 0.10
H_LINE = 0.01            # 限界として表示する水深の線 (m)
N_DIR, HALF_DEG = 16, 1.5


def read_bil(geom, fv, t, nx, ny):
    """水深の行のリスト(北端の行が先頭)。なければ None。"""
    k = int(round(t / OUT_STEP))
    path = os.path.join(HERE, "result_%s_fv%d" % (geom, fv), "H%04d.bil" % k)
    if not os.path.exists(path):
        return None
    a = array.array("f")
    with open(path, "rb") as f:
        a.fromfile(f, nx * ny)
    if sys.byteorder != "little":
        a.byteswap()
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


def volume(rows):
    return math.fsum(math.fsum(r) for r in rows) * DX * DX


def line_profile(geom, rows):
    """(s のリスト, 平均の水深のリスト, 行・列ごとの前縁の辞書)。"""
    if geom == "axis":
        s = [axis_s(i) for i in range(1, NX_AX + 1)]
        h = [math.fsum(rows[j][i] for j in range(W_AX)) / W_AX for i in range(NX_AX)]
        fronts = {}
        for j in range(W_AX):
            wet = [i for i in range(NX_AX) if rows[j][i] >= DD]
            fronts[j + 1] = s[max(wet)] if wet else -math.inf
        return s, h, fronts
    acc, fronts = {}, {}
    for j in range(1, N_DG + 1):
        for i in range(max(1, j - 14), min(N_DG, j + 14) + 1):
            if not diag_in(i, j):
                continue
            v = rows[j - 1][i - 1]
            m, a = i - j, i + j
            if abs(m) <= 2:
                acc.setdefault(a, []).append(v)
            if v >= DD:
                fronts[m] = max(fronts.get(m, -math.inf), diag_s(a))
    keys = sorted(acc)
    return [diag_s(a) for a in keys], [math.fsum(acc[a]) / len(acc[a]) for a in keys], fronts


def front_of(s, h, hq):
    wet = [k for k in range(len(s)) if h[k] >= hq]
    return s[max(wet)] if wet else -math.inf


def line_metrics(s, h, t):
    num = den = 0.0
    for sk, hk in zip(s, h):
        if -C0 * t <= sk <= 2.0 * C0 * t:
            hr = ritter(sk, t)[0]
            num += abs(hk - hr)
            den += hr
    w = [(sk, hk) for sk, hk in zip(s, h) if sk > 0.0]
    cen = math.fsum(sk * hk for sk, hk in w) / math.fsum(hk for _, hk in w)
    return num / den, cen / (0.5 * C0 * t) - 1.0, front_of(s, h, DD), front_of(s, h, H_LINE)


def circle_radii(rows):
    best = [-math.inf] * N_DIR
    step = 360.0 / N_DIR
    for j in range(1, N_CI + 1):
        row = rows[j - 1]
        for i in range(1, N_CI + 1):
            if row[i - 1] < DD:
                continue
            x, y = circle_xy(i, j)
            r = math.hypot(x, y)
            if r <= R0:
                continue
            th = math.degrees(math.atan2(y, x)) % 360.0
            k = int(round(th / step)) % N_DIR
            if abs((th - k * step + 180.0) % 360.0 - 180.0) <= HALF_DEG:
                best[k] = max(best[k], r)
    return best


class Judge:
    def __init__(self):
        self.n = 0
        self.fail = 0

    def item(self, judged, ok, text):
        if judged:
            self.n += 1
            self.fail += 0 if ok else 1
            print("  %s  %s" % ("PASS" if ok else "FAIL", text))
        else:
            print("  (%s)  %s" % ("ok" if ok else "over", text))


def check_lines(fv, jd):
    judged = fv == 1
    tag = "f_front_velocity = %d%s" % (fv, "" if judged else " (reference, not judged)")
    sf = {}
    for geom in ("axis", "diag"):
        nx, ny = (NX_AX, W_AX) if geom == "axis" else (N_DG, N_DG)
        r0 = read_bil(geom, fv, 0.0, nx, ny)
        if r0 is None:
            print("%s %s: result_%s_fv%d not found" % (geom, tag, geom, fv))
            if judged:
                return False
            continue
        v0 = volume(r0)
        for t in T_LINE:
            rows = read_bil(geom, fv, t, nx, ny)
            if rows is None:
                print("%s %s: output at t = %g s not found" % (geom, tag, t))
                if judged:
                    return False
                continue
            print("%s, t = %g s, %s" % (geom, t, tag))
            dv = abs(volume(rows) - v0) / v0
            jd.item(judged, dv <= TOL_VOL, "(1) volume change %.2e (<= %.0e)" % (dv, TOL_VOL))
            s, h, fronts = line_profile(geom, rows)
            spread = max(fronts.values()) - min(fronts.values())
            jd.item(judged, spread <= TOL_ROW + 1.0e-9, "(2) front over %s: %.3f .. %.3f m, spread %.3f m (<= %.2f)"
                    % ("rows" if geom == "axis" else "diagonal lines", min(fronts.values()), max(fronts.values()),
                       spread, TOL_ROW))
            l1, cen, f1, f10 = line_metrics(s, h, t)
            jd.item(judged, l1 <= TOL_L1, "(3) L1 of depth %.4f (<= %.2f)" % (l1, TOL_L1))
            jd.item(judged, abs(cen) <= TOL_CEN, "(4) centroid of the water beyond the dam %.4f m, %+.2f %% of "
                    "c0 t/2 = %.4f m (within +-%.0f %%)" % ((1 + cen) * 0.5 * C0 * t, 100 * cen, 0.5 * C0 * t,
                                                            100 * TOL_CEN))
            d = 2.0 * C0 * t
            print("  limit  front (depth >= dd = %g m) %.3f m, Ritter %.3f m: %+.1f %% of 2 c0 t; depth %g m line "
                  "%.3f m, Ritter %.3f m: %+.1f %%" % (DD, f1, ritter_front(DD, t), 100 * (f1 - ritter_front(DD, t)) / d,
                                                     H_LINE, f10, ritter_front(H_LINE, t),
                                                     100 * (f10 - ritter_front(H_LINE, t)) / d))
            sf[(geom, t)] = f1
    for t in T_LINE:
        if ("axis", t) in sf and ("diag", t) in sf:
            dd_ = abs(sf[("diag", t)] - sf[("axis", t)]) / (2.0 * C0 * t)
            print("axis vs diag, t = %g s, %s" % (t, tag))
            jd.item(judged, dd_ <= TOL_DIR, "(5) front: diag %.3f m, axis %.3f m, difference %.1f %% of 2 c0 t "
                    "(<= %.0f %%)" % (sf[("diag", t)], sf[("axis", t)], 100 * dd_, 100 * TOL_DIR))
    return True


def check_circle(fv, jd):
    judged = fv == 1
    tag = "f_front_velocity = %d%s" % (fv, "" if judged else " (reference, not judged)")
    r0 = read_bil("circle", fv, 0.0, N_CI, N_CI)
    rows = read_bil("circle", fv, T_CIRCLE, N_CI, N_CI)
    if r0 is None or rows is None:
        print("circle %s: result_circle_fv%d not found" % (tag, fv))
        return not judged
    print("circle, t = %g s, %s" % (T_CIRCLE, tag))
    dv = abs(volume(rows) - volume(r0)) / volume(r0)
    jd.item(judged, dv <= TOL_VOL, "(1) volume change %.2e (<= %.0e)" % (dv, TOL_VOL))
    rf = circle_radii(rows)
    mean = math.fsum(rf) / len(rf)
    iso = (max(rf) - min(rf)) / (mean - R0)
    print("  front radius by direction (0, 22.5, ... deg): " + " ".join("%.3f" % r for r in rf))
    jd.item(judged, iso <= TOL_ISO, "(6) spread of the front radius %.3f .. %.3f m: %.1f %% of the mean travel "
            "%.3f m (<= %.0f %%)" % (min(rf), max(rf), 100 * iso, mean - R0, 100 * TOL_ISO))
    return True


def main():
    if len(sys.argv) > 1:
        print("usage: python3 Check_dryfront.py")
        return 2
    print("dryfront: dam break on a dry flat bed (h0 = %g m, c0 = %.4f m/s, g = %g, dx = %g m, dd = %g m)"
          % (H0, C0, G, DX, DD))
    jd = Judge()
    ok = True
    for fv in (1, 0):
        ok = check_lines(fv, jd) and ok
        ok = check_circle(fv, jd) and ok
    if not ok:
        print("dryfront: results of f_front_velocity = 1 are missing")
        return 2
    print("dryfront: %d of %d items passed" % (jd.n - jd.fail, jd.n))
    return 0 if jd.fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
