#!/usr/bin/env python3
"""saltwedge の検定: 川の流れと釣り合って止まった塩水くさびと、止まった水の中を進む塩水を、理論と比べる(developer.md §266)。

  python3 Check_saltwedge.py [構成…]     既定はすべて(result_<構成>/ を読む)

理論(幅と水深が一様で底の平らな川、潮汐なし。q = 川の幅あたりの流量、H = 水深、g' = εg)

  河口に残る淡水の厚さ  h1c = (q²/g')^(1/3)                         淡水の層の内部フルード数が 1 になる厚さ
  くさびの形            ε dh2/dx = (q/H)² [ni² h2^(−4/3) + n² H^(−4/3)]
                        h2 = 塩水の厚さ、x = 河口から上流への距離(負の向き)。止まった塩水には、流れる淡水との摩擦
                        (界面の粗度 ni)と、水面の勾配(河床の粗度 n)が下流へ働き、界面の傾きと釣り合う
  くさびの長さ          河口の h2 = H − h1c から h2 = 0 までの積分
  止水中の先端の速さ    0.5 √(g'H)(摩擦なし。Benjamin 1968)

判定

  q150・q200・q250  (1) 河口の淡水の厚さが h1c の ±1 %
                    (2) くさびの長さが理論の ±2Δs(Δs = 流れに沿った隣のセルまでの距離。45 度の川では √2 Δx)
                    (3) 塩水の厚さの分布が、理論を半セル上流へずらした形から 0.02 m 以内(厚さ 1 m 以上の範囲。河口の
                        厚さ h1c は、河口の境ではなく、河口のセルの中心に現れるため)
                    (4) 最後の 1 時間の塩水の厚さの変化が 1 mm 以下(止まっている)
  full              (5) 塩水で満ちた川から始めても、q200 と同じ形に止まる(差 1 mm 以下)
  wide・diag        (1)(2)(4) を、120 m のセル(川幅 1 セル)と 45 度の川で。淡水の厚さは ±2 %
  offshore          (4) を、海域マスクを河口の 480 m 沖に置いて。河口の淡水の厚さは h1c の −8〜0 %(限界の断面が河口の
                    少し沖へ移る)、くさびの長さは、河口のその厚さから積分した理論の ±2Δs
  sway              (6) 川の水面が横に揺れ続けていても(左右のセルの水深の差が 3 mm 以上)、くさびの長さが q250 の ±5 %
  expel             (7) F0 = q/(H√(g'H)) > 1 の流れが、川を満たした塩水をすべて押し出す(4 時間後に 1 m³ 以下)
  old               (8) 以前の形(f_salt_current = 0)では、同じ q200 の川に塩水が入らない(河口の淡水の厚さ = 水深)
  rt2               (9) 5 時間で保存して再開した計算の最後の分布が、続けて回した q200 とバイト単位で一致
  lock              (10) 底を進む塩水と、水面を進む淡水の先端の速さが 0.36〜0.44 √(g'H)
                    (11) 塩水の体積が、台帳の記録の桁(8 桁)まで変わらない
  全構成            (12) 台帳 salt.csv が閉じる: 体積の変化 = 入った量 − 出た量 − 消えた量(最大の項の 1e-6 倍以内)

分布は bil(float32)で読む。CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import csv
import math
import os
import struct
import sys

import make_saltwedge as M

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_saltwedge.py: checks of saltwedge: a salt wedge arrested by a river, and salt water advancing in
still water, against theory (developer.md §266)

  python3 Check_saltwedge.py [case ...]     default: all cases (reads result_<case>/)
"""

G, EPS = 9.8, 0.025            # 重力加速度、(ρs − ρf)/ρf
GP = G * EPS                   # g' (m/s²)
NB, NI = 0.025, 0.010          # 河床と界面の粗度(界面は既定)
TIP = 0.02                     # くさびの先端とみなす塩水の厚さ (m)
bad = 0


def check(ok, text):
    global bad
    bad += not ok
    print('  %s %s' % ('ok  ' if ok else 'FAIL', text))


def frames(res):
    """分布出力の番号と時刻(9000 番台の統計を除く)"""
    with open(os.path.join(res, 'FILENUMBER.csv')) as f:
        next(f)
        rows = [[c.strip() for c in line.split(',')] for line in f]
    return [(int(r[0]), float(r[2])) for r in rows if len(r) >= 3 and int(r[0]) < 9000]


def field(res, name, n, nx, ny):
    with open(os.path.join(res, '%s%04d.bil' % (name, n)), 'rb') as f:
        v = struct.unpack('<%df' % (nx * ny), f.read()[:4 * nx * ny])
    return [v[j * nx:(j + 1) * nx] for j in range(ny)]


def grid(name):
    """格子の大きさと、川の横断面ごとのセルの並び [(河口からの距離 m, [(j, i)…])…](河口から上流へ)、河道セル、海のセル"""
    kind, dx, length = M.GRIDS[name]
    rd = lambda v: [[int(c) for c in r.split()] for r in open(os.path.join(M.OUT, '%s_%s.txt' % (v, name)))]   # noqa: E731
    x, sw = rd('x'), rd('sw')
    ny, nx = len(x), len(x[0])
    cell = [(j, i) for j in range(ny) for i in range(nx) if x[j][i]]
    if kind == 'diag':
        ns = int(round(length / (dx / math.sqrt(2.0))))
        rows = {}
        for j, i in cell:
            if i + j < ns:
                rows.setdefault(i + j, []).append((j, i))
        # 斜めの並びは 1 セルと 2 セルが交互なので、隣り合う 2 つの並びの平均を 1 つの横断面とする
        sec = [((ns - 1 - s) * dx / math.sqrt(2.0), [rows[s], rows[s - 1]]) for s in range(ns - 1, 0, -1)]
        river = [c for r in rows.values() for c in r]
    else:
        nr = int(round(length / dx))
        rows = {}
        for j, i in cell:
            if j < nr:
                rows.setdefault(j, []).append((j, i))
        sec = [((nr - 0.5 - j) * dx, [rows[j]]) for j in range(nr - 1, -1, -1)]
        river = [c for r in rows.values() for c in r]
    return nx, ny, dx, sec, river


def profile(sec, f):
    mean = lambda c: sum(f[j][i] for j, i in c) / len(c)       # noqa: E731
    return [sum(mean(c) for c in rows) / len(rows) for _, rows in sec]


def tip(xs, hs):
    """先端の距離: 塩水の厚さが TIP を下回る最初の横断面まで(線形補間)"""
    for k, v in enumerate(hs):
        if v <= TIP:
            return 0.0 if k == 0 else xs[k - 1] + (hs[k - 1] - TIP) / (hs[k - 1] - v) * (xs[k] - xs[k - 1])
    return xs[-1]


def theory(q, H, h1=None, m=20000):
    """河口に残る淡水の厚さと、くさびの形 [(河口からの距離, 塩水の厚さ)…](河口から先端へ)。h1 を渡せば、河口の厚さをその値にする"""
    h1 = (q * q / GP) ** (1.0 / 3.0) if h1 is None else h1
    top = max(H - h1, 0.0)
    ds, x, out = top / m, 0.0, [(0.0, top)]
    for k in range(m, 0, -1):
        s = (k - 0.5) * ds
        x += EPS * ds / ((q / H) ** 2 * (NI ** 2 * s ** (-4.0 / 3.0) + NB ** 2 * H ** (-4.0 / 3.0)))
        out.append((x, (k - 1) * ds))
    return h1, out


def at(curve, x):
    """理論の形の、距離 x での塩水の厚さ(線形補間)"""
    if x <= 0.0:
        return curve[0][1]
    lo, hi = 0, len(curve) - 1
    if x >= curve[hi][0]:
        return 0.0
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if curve[mid][0] <= x else (lo, mid)
    (a, p), (b, r) = curve[lo], curve[hi]
    return p + (r - p) * (x - a) / (b - a)


def ledger(case):
    """(12) 台帳の閉合"""
    with open(os.path.join('result_' + case, 'salt.csv')) as f:
        rows = [{k.strip(): float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    worst = 0.0
    for r in rows:
        inn, outq = r['in_sea_m3'], r['out_sea_m3']
        lost = r['lost_surf_m3']
        res = r['vol_surf_m3'] - rows[0]['vol_surf_m3'] - (inn - outq - lost)
        big = max(abs(r['vol_surf_m3']), abs(rows[0]['vol_surf_m3']), abs(inn), abs(outq), abs(lost), 1.0)
        worst = max(worst, abs(res) / big)
    check(worst <= 1e-6, '(12) the ledger closes: residual / largest term = %.1e (<= 1e-6)' % worst)
    return rows


def river(case):
    name, q120, _, reps = M.CASES[case]
    nx, ny, dx, sec, cells = grid(name)
    res = 'result_' + case
    fr = frames(res)
    n1, n0 = fr[-1][0], fr[-2][0]
    H, S, S0 = field(res, 'H', n1, nx, ny), field(res, 'Hss', n1, nx, ny), field(res, 'Hss', n0, nx, ny)
    q = q120 / M.B                                   # 幅あたりの流量(45 度の川も同じ)
    xs = [d for d, _ in sec]
    ph, ps = profile(sec, H), profile(sec, S)
    print('--- %s: q = %.3f m2/s, cells of %g m, %g h' % (case, q, dx, fr[-1][1] / 3600.0))
    if case == 'expel':
        vol = sum(S[j][i] for j, i in cells) * dx * dx
        v0 = sum(v for r in field(res, 'Hss', fr[0][0], nx, ny) for v in r) * dx * dx
        F0 = q / (M.H * math.sqrt(GP * M.H))
        check(vol <= 1.0, '(7) F0 = %.2f: the salt left in the river after %g h is %.3g m3 (<= 1; %.3g m3 at the start)'
              % (F0, fr[-1][1] / 3600.0, vol, v0))
        return ledger(case)
    h1, L = ph[0] - ps[0], tip(xs, ps)
    if case == 'old':
        check(L == 0.0 and abs(h1 - ph[0]) <= 1e-6, '(8) the former scheme lets no salt into the river: fresh water at the mouth %.3f m of %.3f m' % (h1, ph[0]))
        return ledger(case)
    if case == 'sway':
        n = frames('result_q250')[-1][0]
        L0 = tip(xs, profile(sec, field('result_q250', 'Hss', n, nx, ny)))
        sway = max(abs(H[rows[0][0][0]][rows[0][0][1]] - H[rows[0][-1][0]][rows[0][-1][1]]) for _, rows in sec)
        check(abs(L / L0 - 1.0) <= 0.05 and sway >= 3e-3, '(6) length of the wedge %.0f m, q250 %.0f m: %+.1f %% (within 5 %%; the depth of '
              'the two rows of cells differs by up to %.1f mm, >= 3 mm)' % (L, L0, 100 * (L / L0 - 1.0), 1000 * sway))
        return ledger(case)
    h1c, curve = theory(q, ph[0])
    if case == 'offshore':
        _, curve = theory(q, ph[0], h1)
    Lc, ds = curve[-1][0], (dx * math.sqrt(2.0) if name == 'diag' else dx)
    lo, hi = {'wide': (-0.02, 0.02), 'diag': (-0.02, 0.02), 'offshore': (-0.08, 0.0)}.get(case, (-0.01, 0.01))
    e = h1 / h1c - 1.0
    check(lo <= e <= hi, '(1) fresh water at the mouth %.3f m, theory %.3f m: %+.1f %% (%+g to %+g)' % (h1, h1c, 100 * e, 100 * lo, 100 * hi))
    check(abs(L - Lc) <= 2 * ds, '(2) length of the wedge %.0f m, theory %.0f m: %+.0f m = %+.1f ds (within 2 ds; ds = %.0f m)' % (L, Lc, L - Lc, (L - Lc) / ds, ds))
    if case in ('q150', 'q200', 'q250'):
        d = max((abs(s - at(curve, x - 0.5 * dx)), x) for x, s in zip(xs, ps) if at(curve, x - 0.5 * dx) >= 1.0)
        check(d[0] <= 0.02, '(3) thickness of the salt where it is 1 m or more: largest difference from the theory moved half a cell upstream '
              '%.3f m at %.0f m (<= 0.02)' % d)
    w = max(abs(S[j][i] - S0[j][i]) for j, i in cells)
    check(w <= 1e-3, '(4) change of the salt thickness in the last hour: at most %.2g m (<= 1e-3)' % w)
    if case == 'full':
        R = field('result_q200', 'Hss', frames('result_q200')[-1][0], nx, ny)
        w = max(abs(S[j][i] - R[j][i]) for j, i in cells)
        check(w <= 1e-3, '(5) the same wedge as q200, which started without salt: difference at most %.2g m (<= 1e-3)' % w)
    return ledger(case)


def restart():
    print('--- rt1 + rt2: saved after 5 h, restarted and run to 12 h')
    a, b = frames('result_q200')[-1][0], frames('result_rt2')[-1][0]
    for v in ('H', 'Hss'):
        x, y = (open(os.path.join(d, '%s%04d.bil' % (v, n)), 'rb').read() for d, n in (('result_q200', a), ('result_rt2', b)))
        check(x == y, '(9) %s at 12 h is identical to the uninterrupted run q200' % v)


def lock():
    nx, ny, dx, H = 2, 100, 20.0, 4.0
    res = 'result_lock'
    fr = [r for r in frames(res) if r[1] >= 600.0]
    print('--- lock: lock exchange, H = %g m, cells of %g m, %g min' % (H, dx, fr[-1][1] / 60.0))
    c = math.sqrt(GP * H)

    def front(n):
        """底の塩水の先端(初めの仕切りから北へ)と、水面の淡水の先端(南へ)の距離。厚さ 0.2 m の位置を線形補間"""
        s, h = field(res, 'Hss', n, nx, ny), field(res, 'H', n, nx, ny)
        s0 = [sum(r) / nx for r in s]
        f0 = [sum(a) / nx - b for a, b in zip(h, s0)]
        out = []
        for v in (s0[49::-1], f0[50:]):
            k = next(k for k, a in enumerate(v) if a <= 0.2)
            out.append((k - 0.5 + (v[k - 1] - 0.2) / (v[k - 1] - v[k]) + 1.0) * dx if k else 0.0)
        return out
    a, b = front(fr[0][0]), front(fr[-1][0])
    for k, what in enumerate(('salt water along the bed', 'fresh water at the surface')):
        v = (b[k] - a[k]) / (fr[-1][1] - fr[0][1])
        check(0.36 <= v / c <= 0.44, "(10) front of the %s: %.3f m/s = %.3f sqrt(g'H) (0.36 to 0.44; 0.5 without friction)" % (what, v, v / c))
    rows = ledger('lock')
    v = [r['vol_surf_m3'] for r in rows]
    check(max(v) - min(v) <= 2e-7 * v[0], '(11) volume of the salt water: %.8g to %.8g m3' % (min(v), max(v)))


def main():
    if any(a in ('-h', '--help') for a in sys.argv[1:]):
        print(USAGE)
        return
    want = sys.argv[1:] or [c for c in M.CASES if c != 'rt1'] + ['lock']
    for case in want:
        if case == 'lock':
            lock()
        elif case == 'rt2':
            restart()
            ledger('rt2')
        else:
            river(case)
    if bad:
        sys.exit('Check_saltwedge: %d check(s) FAILED' % bad)
    print('Check_saltwedge: all checks passed')


if __name__ == '__main__':
    main()
