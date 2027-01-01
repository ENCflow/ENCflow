#!/usr/bin/env python3
"""test/tidebasin の判定(小さな海盆の潮汐。developer.md §283。Python の標準ライブラリだけ)。

  python3 Check_tidebasin.py [構成…]     result_<構成>/ を判定する(省くと 4 構成の全部)

読むもの: 90 秒ごとの水深 H・流速 u・v(result_<構成>/{H,u,v}0001〜0040.bil。float32、北端の行が先頭)と、画面と同じ時系列の Log.txt。
判定に使うのは、海盆の 30 列 × 8 行(水位を与える列と、周期境界の写しの行を除く)。

判定(どの構成も):
  (1) 岸に沿う流れが育たない: 流速の南北の成分の最大 ≤ TOL_V
  (2) どの行も同じように出入りする: 水位を与える列のすぐ内側の列の、単位幅の流量 q = u h の行の間の差(最大 − 最小)が、
      理論の流量の最大の TOL_ROW 倍以下
  (3) 出入りする流量が理論に合う: 海から 2 列めの q の行の平均と、水面が水平のまま上下するときの理論 q = −x dη/dt の差が、
      理論の最大の TOL_Q 倍以下
  (4) 確かめたい計算を通っている: 適応的ルンゲクッタで解き直したエッジの割合が、いちばん多いときに RUNGE_MIN 以上
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_tidebasin as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DT_FILE = 90.0
FRAMES = range(1, int(round(M.TT / DT_FILE)) + 1)
TOL_V = 3.0e-3          # m/s
TOL_ROW = 0.12
TOL_Q = 0.10
RUNGE_MIN = 0.20


def field(name, q, k):
    """構成 name の出力 k 番の分布 q(H・u・v)。海盆の 8 行 × 30 列のリスト"""
    nx, nc = M.NXB + M.given(name), M.copies(name)
    path = os.path.join(HERE, 'result_' + name, '%s%04d.bil' % (q, k))
    a = array.array('f')
    try:
        with open(path, 'rb') as f:
            a.frombytes(f.read())
    except OSError as e:
        print('ERROR: cannot read the result: %s' % e, file=sys.stderr)
        sys.exit(2)
    if sys.byteorder == 'big':
        a.byteswap()
    if len(a) != nx * (M.NY + 2 * nc):
        print('ERROR: %s has %d values, expected %d' % (path, len(a), nx * (M.NY + 2 * nc)), file=sys.stderr)
        sys.exit(2)
    return [list(a[(j + nc) * nx:(j + nc) * nx + M.NXB]) for j in range(M.NY)]


def runge_share(name):
    """適応的ルンゲクッタで解き直したエッジの割合の、時系列での最大(Log.txt の 4 列め)"""
    top = 0.0
    try:
        with open(os.path.join(HERE, 'result_' + name, 'Log.txt')) as f:
            for line in f:
                w = line.split()
                if len(w) > 4 and w[1].endswith('%') and w[3].endswith('%'):
                    top = max(top, float(w[3][:-1]) / 100.0)
    except OSError as e:
        print('ERROR: cannot read the result: %s' % e, file=sys.stderr)
        sys.exit(2)
    return top


def q_theory(i, t):
    """列 i(0 = 西の端)の中心を東へ通る、単位幅の流量の理論 (m²/s)"""
    return -(i + 0.5) * M.DX * M.dlevel(t)


def series(name):
    """出力ごとの (時刻, 南北の流速の最大, 内側の列の q の 8 行, 海から 2 列めの q の行の平均)"""
    out = []
    for k in FRAMES:
        h, u, v = (field(name, q, k) for q in 'Huv')
        out.append((k * DT_FILE, max(abs(x) for r in v for x in r),
                    [u[j][M.NXB - 1] * h[j][M.NXB - 1] for j in range(M.NY)],
                    sum(u[j][M.NXB - 2] * h[j][M.NXB - 2] for j in range(M.NY)) / M.NY))
    return out


def measures(name):
    """(南北の流速の最大 m/s, 行の間の差の比, 理論との差の比, 解き直したエッジの割合)"""
    s = series(name)
    top = abs(q_theory(M.NXB - 1, M.T / 4.0))
    top2 = abs(q_theory(M.NXB - 2, M.T / 4.0))
    return (max(r[1] for r in s), max(max(r[2]) - min(r[2]) for r in s) / top,
            max(abs(r[3] - q_theory(M.NXB - 2, r[0])) for r in s) / top2, runge_share(name))


def main():
    ok = True
    for name in sys.argv[1:] or M.CONFIGS:
        v, row, q, rk = measures(name)
        for good, text in (
                (v <= TOL_V, 'velocity along the coast: max %.2f mm/s (limit %.1f)' % (v * 1e3, TOL_V * 1e3)),
                (row <= TOL_ROW, 'discharge, difference between the rows: %.1f %% of the peak (limit %.0f)'
                 % (row * 100, TOL_ROW * 100)),
                (q <= TOL_Q, 'discharge, difference from the theory: %.1f %% of the peak (limit %.0f)'
                 % (q * 100, TOL_Q * 100)),
                (rk >= RUNGE_MIN, 'edges solved again in four stages: up to %.0f %% (at least %.0f)'
                 % (rk * 100, RUNGE_MIN * 100))):
            ok = ok and good
            print('  %s %-8s %s' % ('ok  ' if good else 'FAIL', name, text))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
