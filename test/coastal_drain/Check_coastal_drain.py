#!/usr/bin/env python3
# coastal_drain: 管路の平衡の判定(README の判定 2)
#   使い方: python3 Check_coastal_drain.py [param.txt]   (硬い変種は param_stiff.txt)
#   param の dir_data・dir_result・gwc_sy・gwc_slot_sy・fn_gwc_cap・fn_gwc_bot と &list_tide の tival から、
#   満管の疑似スロットの平衡(管路の水頭 H = 潮位 η)の貯留を管路のセルごとに求める:
#     h* = c + (η − z_b − c/s_y)·s_slot   (η − z_b > c/s_y のとき。そうでなければ (η − z_b)·s_y)
#   (a) 30 分以後の通常出力(FILENUMBER.csv の t >= 1800 s。番号 9998・9999 を除く)の Hgc で、管路の全セル(cap > 0)が
#       |hgc − h*| <= s_slot·DH + Q_HGC/2 を満たし、管路のないセルが 0 であること
#   (b) 機場の台帳(structures/pump0001.csv)の 30 分以後の全行で、取水セルの hgc(基準の値 ref_in)が
#       |ref_in − h*| <= s_slot·DH を満たすこと
#   DH = 0.01 m は水頭の許容で、30 分以後の陸の水位の静振の振れ(西の低地 P3 で −5.5〜+6.4 mm)と、機場の
#   汲み上げによる取水セルの水頭の変化(今の結果で −2.1〜+2.6 mm)を含む幅。Q_HGC = 1e-4 m は Hgc の
#   印字(小数 4 桁)の最終桁。夜間の CI(REF_CASES)で回るので標準ライブラリだけを使う(numpy を使わない)
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
T_EQ = 1800.0     # 判定を始める時刻 (s): 30 分以後の出力
DH = 0.01         # 水頭の許容 (m)
Q_HGC = 1.0e-4    # Hgc の印字の最終桁 (m)
EPS = 1.0e-12     # 浮動小数の比べの余裕


def namelist(path):
    """param の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める。Fig.py と同じ読み方)。"""
    vals = {}
    for line in open(path, encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


def grid(path):
    return [[float(v) for v in line.split()] for line in open(path) if line.strip()]


def table(path):
    """'#' の行を除く CSV を数値の行の並びにする"""
    rows = []
    for line in open(path):
        if line.startswith('#') or not line.strip():
            continue
        rows.append([float(v) for v in line.split(',')])
    return rows


def report(name, ok, msg):
    print("  %s %s: %s" % ("ok  " if ok else "FAIL", name, msg))
    return ok


def main():
    pfile = sys.argv[1] if len(sys.argv) > 1 else 'param.txt'
    P = namelist(os.path.join(HERE, pfile))
    data = os.path.join(HERE, P['dir_data'])
    res = os.path.join(HERE, P['dir_result'])
    sy, sslot = float(P['gwc_sy']), float(P['gwc_slot_sy'])
    etas = {float(v.split(',')[1]) for k, v in P.items() if k.startswith('tival(')}
    if len(etas) != 1:
        sys.exit("Check_coastal_drain: the tide is not constant (tival values %s)" % sorted(etas))
    eta = etas.pop()
    cap = grid(os.path.join(data, P['fn_gwc_cap']))
    bot = grid(os.path.join(data, P['fn_gwc_bot']))
    cells = [(j, i) for j, row in enumerate(cap) for i, c in enumerate(row) if c > 0]

    def hstar(j, i):
        c, zb = cap[j][i], bot[j][i]
        if eta - zb > c / sy:
            return c + (eta - zb - c / sy) * sslot
        return (eta - zb) * sy

    hs = {(j, i): hstar(j, i) for j, i in cells}
    print("=== coastal_drain conduit equilibrium check (%s, %s) ===" % (pfile, P['dir_result']))
    print("  h* = %s m (eta = %g m, s_y = %g, s_slot = %g, %d conduit cells)"
          % ("/".join("%.6f" % v for v in sorted(set(hs.values()))), eta, sy, sslot, len(cells)))

    # (a) 30 分以後の出力の Hgc
    tol_a = sslot * DH + 0.5 * Q_HGC
    outs = []        # (番号, 時刻 s) の通常出力(9998 は最終ステップ、9999 は最大値などの統計)。2 列目は時:分:秒の文字
    for line in open(os.path.join(res, 'FILENUMBER.csv')):
        f = line.split(',')
        if not line.startswith('#') and len(f) >= 3 and int(f[0]) < 9998 and float(f[2]) >= T_EQ - EPS:
            outs.append((int(f[0]), float(f[2])))
    dmax, where, nonzero = 0.0, None, 0
    for n, t in outs:
        h = grid(os.path.join(res, 'Hgc%04d.txt' % n))
        for (j, i), v in hs.items():
            d = abs(h[j][i] - v)
            if d > dmax:
                dmax, where = d, (t, j + 1, i + 1)
        nonzero += sum(1 for j, row in enumerate(h) for i, v in enumerate(row) if (j, i) not in hs and v != 0.0)
    ok_a = report("(2a) Hgc", bool(outs) and dmax <= tol_a + EPS and nonzero == 0,
                  "%d conduit cells at %d outputs (%g-%g s): max|hgc - h*| = %.1e m%s (tol %.1e = s_slot*%g + %g/2);"
                  " nonzero values in other cells: %d"
                  % (len(cells), len(outs), outs[0][1] if outs else 0, outs[-1][1] if outs else 0, dmax,
                     "" if where is None else " at t = %g s, (i, j) = (%d, %d)" % (where[0], where[2], where[1]),
                     tol_a, DH, Q_HGC, nonzero))

    # (b) 機場の台帳の取水セルの hgc(1 分ごと、有効 8 桁)
    pin = [int(v) for v in P['pump_in_cell(1:2,1,1)'].split(',')]
    hin = hs.get((pin[1] - 1, pin[0] - 1))
    rows = [r for r in table(os.path.join(res, 'structures', 'pump0001.csv')) if r[1] * 60.0 >= T_EQ - EPS]
    if hin is None or not rows:
        ok_b = report("(2b) pump ledger", False, "no conduit at the intake cell %s or no rows after %g s" % (pin, T_EQ))
    else:
        dev = [(r[5] - hin) / sslot for r in rows]            # 水頭のずれ (m)
        tol_b = sslot * DH
        ok_b = report("(2b) pump ledger", max(abs(r[5] - hin) for r in rows) <= tol_b + EPS,
                      "intake hgc (ref_in) at %d rows (%g-%g min): head H - eta = %+.2f .. %+.2f mm (tol %g mm,"
                      " i.e. |hgc - h*| <= %.1e m)" % (len(rows), rows[0][1], rows[-1][1], 1e3 * min(dev),
                                                     1e3 * max(dev), 1e3 * DH, tol_b))

    ok = ok_a and ok_b
    print("=== coastal_drain conduit equilibrium check %s ===" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
