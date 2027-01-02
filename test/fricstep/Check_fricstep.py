#!/usr/bin/env python3
"""test/fricstep の検定(摩擦の項を 1 ステップ進める式。f_adaptive_runge = 0。developer.md §283)。

  python3 Check_fricstep.py

  1. 流れ始め(構成 st)   : 中央のセルの流速が、どの時刻でも厳密解と合う(3 つの向き × 4 つの初速)
  2. 長い時間刻み(構成 th): 薄い流れが、静止から 1 ステップで等流の 1.12 倍を超えず、3 ステップ目から等流と合う
  3. 雨の斜面(構成 rn)   : 定常の流出が雨の量と、水深が等流の式と合い、時間刻みによらない
  4. 段の斜面(構成 tr)   : 最下段にたまった水の量と、段の端の流速の最大が、時間刻みによらない

f_adaptive_runge = 1(名前の末尾 _ad)の値は、判定せずに並べて表示する(限界の記録)。定数は make_init.py と共通。
"""
import math
import os
import sys

sys.dont_write_bytecode = True
import make_init as mi  # noqa: E402

TOL_ST = {'r': 0.015, 'u': 0.11, 'h': 0.006, 'f': 0.015}     # |u/U − 厳密解| の最大
TOL_CROSS = 0.005            # 斜面に直角な向きの流速 / U(st)
TH_FIRST = (1.0, 1.12)       # 構成 th の 1 ステップ目の u/U
TOL_TH = 0.003               # 構成 th の 3 ステップ目からの |u/U − 1|
TOL_RN_Q = 0.005             # 流出 / 雨の量 の、1 との差
TOL_RN_H = 0.005             # 水深 / 等流の式の水深 の、1 との差
TOL_RN_U = 0.01              # 定常の流速の振れ(最大 − 最小)/ 平均
TOL_TR_W = 0.01              # 最下段の水の量の、時間刻みによる差(長い刻み / 短い刻み の、1 との差)
TOL_TR_V = 0.01              # 段の端の流速の最大の、時間刻みによる差(同)

ng = 0


def check(name, ok, msg):
    global ng
    if not ok:
        ng += 1
    print('  %s %-34s %s' % ('ok  ' if ok else 'FAIL', name, msg))


def read_csv(c, kind, n):
    """記録の CSV の行(数値の列だけ)。"""
    rows = []
    with open(os.path.join('result_' + c, kind, '%s%04d.csv' % ({'probes': 'probe', 'fluxes': 'flux'}[kind], n)),
              encoding='utf-8') as f:
        for s in f:
            if not s.startswith('#'):
                rows.append([float(a) for a in s.split(',') if a.strip()])
    return rows


def along(c):
    """構成 st・th の、中央のセルの (t/T, 斜面に沿う流速/U, 直角な向きの流速/U) の並び。"""
    w = c.split('_')
    if w[0] == 'st':
        h, s, n, dt = mi.ST_H, mi.ST_S, mi.ST_N, mi.ST_DT
    else:
        h, s, n, dt = mi.TH_H, mi.TH_S, mi.TH_N, float(w[2])
    uu, tt = mi.uniform(h, s, n)
    a = math.radians(mi.PHIS[w[1]])
    out = []
    for k, r in enumerate(read_csv(c, 'probes', 1)):
        u, v = r[4], -r[5]                                   # v は南が正なので、北を正に直す
        out.append((k * dt / tt, (u * math.cos(a) + v * math.sin(a)) / uu, (v * math.cos(a) - u * math.sin(a)) / uu))
    return out


def start_error(c):
    f0 = mi.ST_F0[c.split('_')[2]]
    p = along(c)
    return max(abs(u - mi.exact(f0, x)) for x, u, _ in p), max(abs(w) for _, _, w in p)


def rain(c):
    """構成 rn の、終わりの 1 時間の (流出/雨の量, 水深/等流の式, 流速の平均, 流速の振れ)。"""
    s, r = mi.RN_SETS[c.split('_')[1]]
    r /= 3.6e6
    q = [abs(a[2]) for a in read_csv(c, 'fluxes', 1) if a[1] > mi.RN_HOURS * 60 - 60]
    p = [a for a in read_csv(c, 'probes', 2) if a[1] > mi.RN_HOURS * 60 - 60]
    u = [a[4] for a in p]
    # 急勾配の補正は既定(2): 摩擦は斜面に沿う速さと、地盤に直角な水深で評価する(test/slopefric)
    # 面の流量は上流側のセルの水深で運ぶので、セル 38 の水深は、その下流側の面(x = 38 Δx)の流量と比べる
    th = math.atan(s)
    qx = r * 38 * mi.RN_DX
    hu = (mi.RN_N ** 2 * qx ** 2 / math.sin(th)) ** 0.3 / math.cos(th)
    um = sum(u) / len(u)
    return (sum(q) / len(q) / (r * 39 * mi.RN_DX * mi.RN_NY * mi.RN_DX), sum(a[3] for a in p) / len(p) / hu, um,
            (max(u) - min(u)) / um if um > 0 else float('inf'), hu)


def terrace(c):
    """構成 tr の (最下段の水の量 / 雨の総量, 段の端の流速の最大, 最下段の水深)。"""
    low = read_csv(c, 'probes', 2)[-1][3]
    tot = mi.TR_RAIN * (mi.TR_RAINH + 0.5 / 60) / 1000 * 4    # 4 段に降った雨が最下段の 2 列に集まる
    return low / tot, max(a[6] for a in read_csv(c, 'probes', 1)), low


def main():
    have = lambda c: os.path.isdir('result_' + c)  # noqa: E731
    print('1. Start of the flow on a uniform slope: |u/U - exact| at most (dt = %.2f T)' % (mi.ST_DT / mi.uniform(mi.ST_H, mi.ST_S, mi.ST_N)[1]))
    for c in [c for c in mi.cases() if c[:2] == 'st' and c[-3:] != '_ad']:
        e, w = start_error(c)
        check(c, e <= TOL_ST[c[-1]] and w <= TOL_CROSS, '%.4f (<= %.3f), across the slope %.4f (<= %.3f)' % (e, TOL_ST[c[-1]], w, TOL_CROSS))
    print('2. Thin flow from rest with a long time step: u/U after each step')
    for c in [c for c in mi.cases() if c[:2] == 'th' and c[-3:] != '_ad']:
        u = [a[1] for a in along(c)][1:]
        if len(u) != mi.TH_NT:                       # 途中で止まった計算
            check(c, False, '%d of %d steps in the record' % (len(u), mi.TH_NT))
            continue
        d = max(abs(a - 1) for a in u[2:])
        check(c, TH_FIRST[0] <= u[0] <= TH_FIRST[1] and d <= TOL_TH,
              '%.3f %.3f %.3f ... (first %g to %g, |u/U - 1| from the third %.4f <= %g)' % (u[0], u[1], u[2], TH_FIRST[0], TH_FIRST[1], d, TOL_TH))
    print('3. Steady rain on a steep slope: outflow/rain, depth/uniform-flow formula, scatter of the velocity')
    for c in [c for c in mi.cases() if c[:2] == 'rn' and c[-3:] != '_ad']:
        q, h, u, s, _ = rain(c)
        check(c, abs(q - 1) <= TOL_RN_Q and abs(h - 1) <= TOL_RN_H and s <= TOL_RN_U,
              '%.4f (1 +- %g), %.4f (1 +- %g), %.4f (<= %g), u = %.3f m/s' % (q, TOL_RN_Q, h, TOL_RN_H, s, TOL_RN_U, u))
    print('4. Rain on a closed slope of four steps: water on the lowest step/total rain, largest velocity at the edge of a step')
    v = {}
    for d in mi.TR_DT:
        v[d] = terrace('tr_%d' % d)
        print('       %-34s %.4f, %.3f m/s, depth %.2f mm' % ('tr_%d' % d, v[d][0], v[d][1], 1000 * v[d][2]))
    a, b = (v[d] for d in mi.TR_DT)
    check('tr: dt = %d s / %d s' % mi.TR_DT, abs(a[0] / b[0] - 1) <= TOL_TR_W and abs(a[1] / b[1] - 1) <= TOL_TR_V,
          'water %.4f (1 +- %g), velocity %.4f (1 +- %g)' % (a[0] / b[0], TOL_TR_W, a[1] / b[1], TOL_TR_V))
    ad = [c for c in mi.cases() if c[-3:] == '_ad' and have(c)]
    if ad:
        print('Not judged: the same runs with f_adaptive_runge = 1 (four-stage recomputation)')
    for c in ad:
        if c[:2] == 'st':
            print('       %-12s |u/U - exact| %.4f' % (c, start_error(c)[0]))
        elif c[:2] == 'th':
            print('       %-12s u/U %s' % (c, ' '.join('%.3f' % a[1] for a in along(c)[1:])))
        elif c[:2] == 'rn':
            q, h, u, s, _ = rain(c)
            print('       %-12s outflow/rain %.4f, depth/formula %.4f, u = %.3f m/s, scatter %.3f' % (c, q, h, u, s))
        else:
            w, vm, low = terrace(c)
            print('       %-12s water on the lowest step/rain %.4f, largest velocity %.3f m/s, depth %.1f mm' % (c, w, vm, 1000 * low))
    if ng:
        print('FAIL: %d check(s) out of tolerance' % ng, file=sys.stderr)
        sys.exit(1)
    print('=== fricstep: PASS ===')


if __name__ == '__main__':
    main()
