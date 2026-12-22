#!/usr/bin/env python3
"""test/culvert の判定 2〜5: カルバートの流量則・体積の収支・単調性・流量則からの差。

使い方: python3 Check_culvert.py [param.txt]

  2. 台帳の目標流量 Qtarget が、同じ行の代表セルの水位 ref_in・ref_out で計算した流量則に、印字の桁で一致する
     (水位と流量の印字の丸め 有効 8 桁 を流量則に通した幅の内)。
  3. 台帳の累積体積 V が、2 分ごとの Log.txt の時刻で、S の減少 × 全セルの面積に印字の桁で一致する
     (下流の列は入った水をすべて抜くので、領域の水が減るのはカルバートの流量だけ)。
  4. S から復元した 2 分ごとの流量が、どの区間でも前の区間より小さく、3 つの区間(管路・流入口は水没した堰・堰)を
     どれも通る(h₁ = D と 2 つの式の交点で流量が落ち込まない)。
  5. S から復元した流量と、槽の平均水深で計算した流量則の相対差が TOL_REL 以内。

流量則は docs/users_guide/hydraulics.md §2(src/m_boundary_structure.f90 の culv_q1)。このケースの範囲
(開度ルールなし・流木なし・管路長 0)だけを写す。標準ライブラリだけを使う。
"""
import math
import os
import re
import sys

G = 9.8                # ENCflow の重力加速度
CW_DEFAULT = 0.35      # 本間の堰公式の自由越流の係数(culv_cw の既定)
CE_DEFAULT = 0.5       # 流入損失係数(culv_ce の既定)
TOL_REL = 2.0e-3       # (5) 流量則からの相対差の許容(今の最大 0.098 % の約 2 倍)
EPS_REL = 1.0e-12      # (2) 流量則の計算の丸め(倍精度の評価順の差)
EPS_V = 1.0e-6         # (3) 体積の積算の丸め (m³)


def namelist(path):
    """param.txt の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(path, encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


def half_unit(x):
    """有効 8 桁(E15.7)で印字した値 x の丸めの幅(最終桁の半分)。0 は丸めなし。"""
    if x == 0.0:
        return 0.0
    return 0.5 * 10.0 ** (math.floor(math.log10(abs(x))) - 7)


class Law:
    """出口が水没していない(下流水深 h₂ = 0)ときのカルバートの流量則。"""

    def __init__(self, b, d, zin, zout, cw, ce):
        self.b, self.d, self.zin, self.zout = b, d, zin, zout
        self.cwf = cw * b * math.sqrt(2.0 * G)
        self.cp = b * d * math.sqrt(2.0 * G / (1.0 + ce))    # 管路長 0: 摩擦 f_L = 0
        self.gbb = G * b * b

    def parts(self, eu, ed=0.0):
        """(Q_w, Q_p, Q)。Q_p は流入口が水没していないか、下流側の水頭より水位が低いとき None。"""
        h1 = eu - self.zin
        if h1 <= 0.0 or eu <= self.zout:
            return 0.0, None, 0.0
        if max(ed - self.zin, 0.0) >= h1 * (2.0 / 3.0):
            raise SystemExit('ERROR: submerged weir flow (h2 >= 2 h1 / 3) is outside the range of this check')
        qw = self.cwf * h1 * math.sqrt(h1)
        if h1 < self.d:
            return qw, None, qw
        dc = min(self.d, (qw * qw / self.gbb) ** (1.0 / 3.0))
        det = eu - max(ed, self.zout + 0.5 * (dc + self.d))
        if det <= 0.0:
            return qw, None, qw
        qp = self.cp * math.sqrt(det)
        return qw, qp, min(qw, qp)

    def q(self, eu, ed=0.0):
        return self.parts(eu, ed)[2]

    def crossover(self):
        """管路の式と堰の式が交わる上流水深(二分法)。"""
        lo, hi = self.d, self.d + 10.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            qw, qp, _ = self.parts(self.zin + mid)
            if qp is not None and qp < qw:
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)


def read_log(path):
    """Log.txt の時刻 (s) と S (m)。"""
    t, s = [], []
    for line in open(path):
        f = line.split()
        if f and ':' in f[0] and f[0][0].isdigit():
            hh, mm, ss = f[0].split(':')
            t.append(int(hh) * 3600 + int(mm) * 60 + float(ss))
            s.append(float(f[2]))
    return t, s


def read_ledger(path):
    rows = []
    for line in open(path):
        if line.startswith('#') or not line.strip():
            continue
        rows.append([float(v) for v in line.split(',')])
    return rows


def main():
    pfile = sys.argv[1] if len(sys.argv) > 1 else 'param.txt'
    p = namelist(pfile)
    if float(p.get('culv_length(1)', '0')) != 0.0:
        raise SystemExit('ERROR: this check assumes a culvert of length 0 (no friction)')
    law = Law(float(p['culv_width(1)']), float(p['culv_height(1)']), float(p.get('culv_zin(1)', '0')),
              float(p.get('culv_zout(1)', '0')), float(p.get('culv_cw(1)', CW_DEFAULT)),
              float(p.get('culv_ce(1)', CE_DEFAULT)))
    nx, ny = int(p['nx']), int(p['ny'])
    a_cell = float(p['lx']) / nx * float(p['ly']) / ny
    a_tot = nx * ny * a_cell                     # Log の S の分母(全セル)
    hinit = [float(v) for line in open(os.path.join(p['dir_data'], p['fn_hinit'])) for v in line.split()]
    a_up = sum(1 for v in hinit if v > 0.0) * a_cell
    res = p['dir_result']
    t, s = read_log(os.path.join(res, 'Log.txt'))
    rows = read_ledger(os.path.join(res, 'structures', 'culvert0001.csv'))
    ok = True
    print('=== culvert flow-law check (%s) ===' % os.path.join(res, ''))
    print('  B = %g m, D = %g m, C_p = %.4f m^2.5/s, A_total = %g m2, A_up = %g m2'
          % (law.b, law.d, law.cp, a_tot, a_up))

    # (2) 台帳の目標流量 = 代表セルの水位での流量則(印字の桁)
    worst, worst_rel, n2 = 0.0, 0.0, 0
    for r in rows:
        if r[1] <= 0.0:
            continue
        qt, eu, ed = r[4], r[5], r[6]
        du, dd = half_unit(eu), half_unit(ed)
        q0 = law.q(eu, ed)
        spread = max(abs(law.q(eu + su * du, ed + sd * dd) - q0) for su in (-1, 1) for sd in (-1, 1))
        bound = spread + half_unit(qt) + EPS_REL * abs(q0)
        d = abs(qt - q0)
        worst = max(worst, d / bound if bound > 0.0 else (0.0 if d == 0.0 else math.inf))
        if q0 > 0.0:
            worst_rel = max(worst_rel, d / q0)
        n2 += 1
    ok2 = n2 > 0 and worst <= 1.0
    print('  (2) target discharge in the ledger vs the flow law (levels of the representative cells): %d rows, max difference / rounding width %.3f <= 1 (relative %.1e)  %s'
          % (n2, worst, worst_rel, 'PASS' if ok2 else 'FAIL'))
    ok = ok and ok2

    # (3) 台帳の累積体積 = S の減少 × 全セルの面積(2 分ごとの Log の時刻)
    vol = {round(r[1] * 60.0): r[3] for r in rows}
    worst3, dmax3, n3 = 0.0, 0.0, 0
    for k in range(1, len(t)):
        key = round(t[k])
        if key not in vol:
            continue
        d = abs(vol[key] - a_tot * (s[0] - s[k]))
        bound = half_unit(vol[key]) + a_tot * 1.0e-14 + EPS_V      # V と 2 つの S(印字 1e-14 m)の丸め
        worst3, dmax3 = max(worst3, d / bound), max(dmax3, d)
        n3 += 1
    ok3 = n3 > 0 and worst3 <= 1.0
    print('  (3) cumulative volume in the ledger vs the decrease of S × A_total: %d times, max difference %.2e m3 (%.3f times the rounding width) <= 1  %s'
          % (n3, dmax3, worst3, 'PASS' if ok3 else 'FAIL'))
    ok = ok and ok3

    # (4)(5) S から復元した区間の流量
    q = [-a_tot * (s[k + 1] - s[k]) / (t[k + 1] - t[k]) for k in range(len(s) - 1)]
    hm = [0.5 * (s[k] + s[k + 1]) * a_tot / a_up for k in range(len(s) - 1)]
    hx = law.crossover()
    npipe = sum(1 for h in hm if h > hx)
    nsub = sum(1 for h in hm if law.d <= h <= hx)
    nweir = sum(1 for h in hm if h < law.d)
    drops = [q[k] - q[k + 1] for k in range(len(q) - 1)]
    kmin = min(range(len(drops)), key=lambda k: drops[k])
    ok4 = drops[kmin] > 0.0 and npipe > 0 and nsub > 0 and nweir > 0
    print('  (4) monotone decrease of the recovered discharge: %d intervals, min difference to the previous interval %.4f m3/s (%.2f %%, h1 = %.3f m) > 0,'
          % (len(q), drops[kmin], 100.0 * drops[kmin] / q[kmin], hm[kmin + 1]))
    print('      intervals: pipe %d, submerged weir %d, weir %d (crossover h1 = %.4f m, D = %g m; each at least 1)  %s'
          % (npipe, nsub, nweir, hx, law.d, 'PASS' if ok4 else 'FAIL'))
    ok = ok and ok4

    rel = [q[k] / law.q(law.zin + hm[k]) - 1.0 for k in range(len(q))]
    kw = max(range(len(rel)), key=lambda k: abs(rel[k]))
    ok5 = abs(rel[kw]) <= TOL_REL
    print('  (5) relative difference from the flow law (mean depth of the basin): %+.3f to %+.3f %%, max |%.3f| %% at h1 = %.3f m <= %.1f %%  %s'
          % (100.0 * min(rel), 100.0 * max(rel), 100.0 * abs(rel[kw]), hm[kw], 100.0 * TOL_REL,
             'PASS' if ok5 else 'FAIL'))
    ok = ok and ok5

    print('=== culvert flow-law check %s ===' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
