#!/usr/bin/env python3
"""test/gwbed の図: 河床交換能(f_gwbed)の 5 構成を、離散の式から決まる解析値と比べる。

  python3 Fig.py        → figs/setup.webp(配置)・figs/gwbed.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param*.txt と data_gwbed/ の z・mask・rw)から描く。結果図は ./Run.sh の結果(result/・
result_lined/・result_vert/・result_leak/・result_leakvert/ の Log.txt とプローブ)を読み、検定(Check_gwbed.py)と
同じ式・許容で解析値と「判定の値 / 許容」を計算する。gw_diagratio と f_gw_opening は param に書かないので、
検定と同じく既定(1/3 と 1)を使う(param に f_gw_opening があればその値)。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

DIAGRATIO = 1.0 / 3.0          # gw_diagratio の既定(param*.txt は指定しない。Check_gwbed.py と同じ)
N_BANK, N_CHAN, N_ACT = 12, 6, 18


def path(*a):
    return os.path.join(HERE, *a)


def nml(name):
    """param ファイルの名前 → 値の文字列(グループは区別しない。コメントを除く)。"""
    out = {}
    for line in open(path(name), encoding='utf-8'):
        s = line.split('!')[0].strip()
        if '=' in s and not s.startswith('&'):
            k, v = s.split('=', 1)
            out[k.strip()] = v.strip().strip("'")
    return out


def num(p, key, default=None):
    return float(p[key]) if key in p else default


def read_log(rdir):
    """Log.txt → 配列(列: t, S_surf, S_grnd, S_total)。"""
    rows = []
    for line in open(path(rdir, 'Log.txt')):
        f = line.split()
        if len(f) < 5 or ':' not in f[0] or line.startswith('time,'):
            continue
        hh, mm, ss = f[0].split(':')
        rows.append((int(hh) * 3600 + int(mm) * 60 + float(ss), float(f[2]), float(f[3]), float(f[4])))
    return np.array(rows)


def read_probe(rdir, n):
    """プローブ n → 配列(列: t (s), h, hg)。時刻は分の列から(検定と同じ)。"""
    a = np.loadtxt(path(rdir, 'probes', 'probe%04d.csv' % n), delimiter=',', comments='#')
    return np.column_stack([a[:, 1] * 60.0, a[:, 3], a[:, 8]])


class Geom:
    """格子・土層・通過幅(Check_gwbed.py と同じ式)。"""
    def __init__(self, p):
        self.dx, self.dy = float(p['dx']), float(p['dy'])
        self.A = self.dx * self.dy
        self.sd, self.sy = float(p['sd0']), float(p['sy0'])
        self.cap = self.sd * self.sy
        opening = int(p.get('f_gw_opening', 1))
        lp, ld = 1.0 - DIAGRATIO, DIAGRATIO / 2.0
        self.nb = 1.0 if opening == 1 else 0.0
        self.l_ax = (lp + self.nb * ld) * self.dy
        self.l_diag = math.sqrt((ld * self.dy) ** 2 + (ld * self.dx) ** 2)


def expected():
    """各構成の解析値と、判定の値 / 許容(Check_gwbed.py と同じ不等式)を返す。"""
    out = {}
    # 構成 1(gain)・2(lined): 上限形
    for tag, rdir, pf in (('gain', 'result', 'param.txt'), ('lined', 'result_lined', 'param_lined.txt')):
        p = nml(pf)
        g = Geom(p)
        k = num(p, 'gwbed_k_mmh') / 1000.0 / 3600.0
        dt = float(p['dt'])
        lam1 = k * g.sd * (g.l_ax + g.l_diag) / g.A
        hg_bank = g.cap - lam1 * dt
        hg_chan = g.cap if k > 0 else 0.0
        s_an = (N_BANK * hg_bank + N_CHAN * hg_chan) / N_ACT
        lg = read_log(rdir)
        late = lg[lg[:, 0] >= 300.0]
        pc, pb = read_probe(rdir, 1), read_probe(rdir, 2)
        pc, pb = pc[pc[:, 0] >= 300.0], pb[pb[:, 0] >= 300.0]
        h0 = float(p['h0'])
        r = dict(lam1=lam1, hg_bank=hg_bank, s_an=s_an, log=lg, pc=read_probe(rdir, 1), pb=read_probe(rdir, 2),
                 rate_chan=2 * lam1, rate_bank=-lam1)
        r['m_S_total'] = np.max(np.abs(lg[:, 3] - h0)) / (1e-12 * h0)
        r['m_S_grnd'] = np.max(np.abs(late[:, 2] - s_an)) / (1e-12 * s_an)
        r['m_dh_chan'] = np.max(np.abs(np.diff(pc[:, 1]) - 2 * lam1 * np.diff(pc[:, 0]))) / 2e-5
        r['m_dh_bank'] = np.max(np.abs(np.diff(pb[:, 1]) + lam1 * np.diff(pb[:, 0]))) / 2e-5
        r['m_hg_chan'] = np.max(np.abs(pc[:, 2] - hg_chan)) / 1e-5
        r['m_hg_bank'] = np.max(np.abs(pb[:, 2] - hg_bank)) / 1e-5
        if tag == 'lined':
            r['m_h_chan'] = np.max(np.abs(pc[:, 1] - h0)) / 1e-5
        out[tag] = r
    # 構成 3(vert): 鉛直浸透能の置き換え
    p = nml('param_vert.txt')
    ksv = num(p, 'gw_ksv_mmh') / 1000.0 / 3600.0
    k = num(p, 'gwbed_k_mmh') / 1000.0 / 3600.0
    lg = read_log('result_vert')
    rate = (N_BANK * ksv + N_CHAN * k) / N_ACT
    out['vert'] = dict(log=lg, rate=rate,
                       m_S_grnd=np.max(np.abs(lg[:, 2] - rate * lg[:, 0])) / (1e-10 * rate * float(p['tt'])),
                       m_S_total=np.max(np.abs(lg[:, 3] - float(p['h0']))) / (1e-12 * float(p['h0'])))
    # 構成 4(leak): 漏水係数形の側方
    p = nml('param_leak.txt')
    g = Geom(p)
    ksh = num(p, 'gw_ksh_mmh') / 1000.0 / 3600.0
    lam = num(p, 'gwbed_leak_1d') / 86400.0
    dt = float(p['dt'])
    dperp = g.dy
    f = lam * dperp / (lam * dperp + ksh)
    c = f * ksh * g.sd * (g.l_ax / g.dy + g.l_diag / math.hypot(g.dx, g.dy)) / g.A
    q = 1.0 - 3.0 * c * dt
    lg = read_log('result_leak')
    late = lg[lg[:, 0] >= 300.0]
    d = g.cap - late[:, 2]
    nstep = np.round(np.diff(late[:, 0]) / dt)
    ratio_dev = np.abs(d[1:] / d[:-1] - q ** nstep) / (1e-8 * q ** nstep)
    pc = {round(v[0]): v for v in read_probe('result_leak', 1)}
    pb = {round(v[0]): v for v in read_probe('result_leak', 2)}
    tp, dp, dl = [], [], []
    for t, dd in zip(late[:, 0], d):
        kk = round(t)
        if kk in pc and kk in pb:
            delta = dd / (2.0 / 3.0 * c * dt)
            tp.append(t)
            dp.append(3.0 + pb[kk][1] - pc[kk][1])
            dl.append(delta)
    tp, dp, dl = np.array(tp), np.array(dp), np.array(dl)
    out['leak'] = dict(f=f, c=c, q=q, dt=dt, log=lg, late=late, delta_log=d / (2.0 / 3.0 * c * dt),
                       tp=tp, dp=dp, dl=dl,
                       m_ratio=np.max(ratio_dev),
                       m_probe=np.max(np.abs(dp - dl * (1.0 - 2.0 * c * dt))) / 1e-4,
                       m_S_total=np.max(np.abs(lg[:, 3] - float(p['h0']))) / (1e-12 * float(p['h0'])))
    # 構成 5(leakvert): 漏水係数形の鉛直(検定と同じ漸化式)
    p = nml('param_leakvert.txt')
    g = Geom(p)
    kb = num(p, 'gwbed_k_mmh') / 1000.0 / 3600.0
    lam = num(p, 'gwbed_leak_1d') / 86400.0
    dts = float(p['dt'])
    h, hg, n = float(p['h0']), 0.0, 0
    lg = read_log('result_leakvert')
    tend = lg[-1, 0]
    ts, hs = [0.0], [0.0]
    t_conn = None
    while n * dts < tend - 1e-9:
        if (g.cap - hg) * lam <= kb * g.sy:
            fx = min(h, g.cap - hg)
            if t_conn is None:
                t_conn = (n + 1) * dts
        else:
            fx = min((kb + lam * h) * dts, h, g.cap - hg)
        fx = max(fx, 0.0)
        h -= fx
        hg += fx
        n += 1
        ts.append(n * dts)
        hs.append(hg)
    ts, hs = np.array(ts), np.array(hs)
    ex = np.interp(lg[:, 0], ts, hs)
    out['leakvert'] = dict(log=lg, ts=ts, hs=hs, M=kb / lam, thr=g.cap - kb / lam * g.sy, t_conn=t_conn,
                           m_S_grnd=np.max(np.abs(lg[:, 2] - ex) / (1e-10 * np.maximum(ex, 1e-3))),
                           m_S_total=np.max(np.abs(lg[:, 3] - float(p['h0']))) / (1e-12 * float(p['h0'])))
    return out


def setup():
    p1 = nml('param.txt')
    p3, p5, p4 = nml('param_vert.txt'), nml('param_leakvert.txt'), nml('param_leak.txt')
    g = Geom(p1)
    z = np.loadtxt(path('data_gwbed', 'z.txt'))
    mask = np.loadtxt(path('data_gwbed', 'mask.txt'))
    rw = np.loadtxt(path('data_gwbed', 'rw.txt'))
    ny, nx = z.shape
    dx, dy = g.dx, g.dy
    h0 = float(p1['h0'])
    bank0 = float(p1['bank0'])
    kbed = float(p1['gwbed_k_mmh'])
    ksv = float(p1['gw_ksv_mmh'])
    ksh = float(p1['gw_ksh_mmh'])

    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, width_ratios=[0.62, 1.25, 1.25], height_ratios=[1.0, 1.0], hspace=0.38, wspace=0.3)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1:])
    c = fig.add_subplot(gs[1, 1])
    e = fig.add_subplot(gs[1, 2])

    # (a) 平面(行 1 が北。y は北端からの距離で下向き)
    Ly = ny * dy
    for j in range(ny):
        for i in range(nx):
            y0 = Ly - (j + 1) * dy
            if mask[j, i] <= 0:
                col = F.HIGH
            elif rw[j, i] > 0:
                col = F.WATER
            else:
                col = F.GROUND
            F.rect(a, i * dx, y0, dx, dy, col, ec='white', lw=0.8)
        if mask[j, 0] > 0 and rw[j, 0] > 0:
            for yb in (Ly - j * dy, Ly - (j + 1) * dy):
                a.plot([0, nx * dx], [yb, yb], color=F.WALL, lw=2.2, zorder=5, solid_capstyle='butt')
    F.rect(a, 0, 0, nx * dx, Ly, 'none', ec=F.WALL, lw=1.6, zorder=6)
    for j in range(ny):
        yc = Ly - (j + 0.5) * dy
        if mask[j, 0] <= 0:
            name = T('領域外', 'outside')
        elif rw[j, 0] > 0:
            name = T('河道 z = %g' % z[j, 0], 'channel z = %g' % z[j, 0])
        else:
            name = T('堤内地 z = %g' % z[j, 0], 'floodplain z = %g' % z[j, 0])
        F.note(a, nx * dx + 0.3, yc, '%d  %s' % (j + 1, name), ha='left', va='center', color=F.TEXT, fontsize=7.5)
    pts = [(int(v.split(',')[0]), int(v.split(',')[1])) for k, v in p1.items() if k.startswith('pbxy(')]
    for m, (ip, jp) in enumerate(pts):
        F.probe(a, (ip - 0.5) * dx, Ly - (jp - 0.5) * dy)
        F.label(a, (ip - 0.5) * dx + 0.25, Ly - (jp - 0.5) * dy, 'P%d' % (m + 1), ha='left', va='center', bbox=None)
    F.dim(a, (0, -0.8), (nx * dx, -0.8), '%g m' % (nx * dx))
    F.dim(a, (-0.8, 0), (-0.8, dy), 'Δy = %g m' % dy, rotation=90, offset=(-0.15, 0))
    F.note(a, 0, -1.9, T('太線: 堤防(河道と堤内地の境)\n行番号  種類 z (m)\nP1 河道・P2 堤内地のプローブ',
                         'thick lines: levees\nrow  type z (m)\nprobes: P1 channel,\nP2 floodplain'),
           ha='left', va='top')
    a.set_xlim(-1.6, nx * dx + 5.6)
    a.set_ylim(-5.2, Ly + 0.4)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面', '(a) Plan'))

    # (b) 1 組の縦列 [堤内地・河道・堤内地] の断面(構成 1・2・4)
    xc = np.array([0.5, 1.5, 2.5]) * dy
    zb = z[0:3, 0]
    zmin = zb.min() - g.sd - 0.8
    F.section(b, xc, zb, zb + h0, zmin=zmin)
    for k in range(3):
        x0 = k * dy
        F.rect(b, x0, zmin, dy, zb[k] - g.sd - zmin, F.HIGH, zorder=1.2)
        b.plot([x0, x0 + dy], [zb[k] - g.sd] * 2, color=F.GROUND_LINE, lw=0.6, ls=(0, (2, 2)), zorder=3)
    for xw in (dy, 2 * dy):
        b.plot([xw, xw], [zb[1], zb[0] + bank0], color=F.WALL, lw=2.6, zorder=6, solid_capstyle='butt')
    F.label(b, dy, zb[0] + bank0 + 0.08, T('堤防の天端 +%g m' % bank0, 'levee crest +%g m' % bank0), ha='center', va='bottom')
    F.label(b, xc[0], zb[0] + h0 / 2, T('湛水 %g m' % h0, 'ponding %g m' % h0), ha='center', va='center')
    F.label(b, xc[1], zb[1] + h0 + 0.12, T('河道の水 %g m' % h0, 'channel water %g m' % h0), ha='center', va='bottom')
    F.label(b, xc[0] - 0.15, zb[0] - g.sd / 2,
            T('土層 sd = %g m、sy = %g\n(地下貯留の容量 %g m)' % (g.sd, g.sy, g.cap),
              'soil sd = %g m, sy = %g\n(storage capacity %g m)' % (g.sd, g.sy, g.cap)), ha='center', va='center')
    F.label(b, xc[2], zb[2] - g.sd - 0.4, T('不透水の基盤', 'impermeable base'), ha='center', va='center')
    F.arrow(b, (xc[2] + 0.45, zb[2] + h0 - 0.25), (xc[2] + 0.45, zb[2] - 0.35), lw=1.2)
    F.label(b, xc[2] + 0.35, zb[2] + 0.25, 'K_sv = %g mm/h' % ksv, ha='right', va='center')
    F.arrow(b, (xc[1], zb[1] + h0 - 0.15), (xc[1], zb[1] - 0.35), lw=1.2)
    F.label(b, xc[1] + 0.1, zb[1] + 0.75, T('河床 k_bed', 'bed k_bed'), ha='left', va='center')
    for s in (-1, 1):
        F.arrow(b, (xc[1] + s * 1.25, zb[0] - 0.5), (xc[1] + s * 0.65, zb[1] - 0.55), lw=1.4)
    F.label(b, xc[1], zb[1] - g.sd - 0.4,
            T('側方の流れ: 河道と堤内地のエッジの流量に上限 k_bed l_k h_e(構成 1)\nまたは直列抵抗 λd⊥/(λd⊥ + K_sh)(構成 4)',
              'lateral flow: the channel–floodplain edge flux is capped at k_bed l_k h_e (config 1)\n'
              'or multiplied by the series resistance λd⊥/(λd⊥ + K_sh) (config 4)'), ha='center', va='center')
    b.set_xlim(-0.1, 3 * dy + 0.1)
    b.set_ylim(zmin, zb[0] + bank0 + 0.6)
    b.set_xticks(np.arange(0, 3 * dy + 0.1, dy))
    b.set_xlabel(T('北端からの距離 (m)(行 1〜3)', 'distance from the north end (m) (rows 1–3)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 構成 1・2・4 の断面(初期: 一様な水深 %g m、地下貯留 0。K_sh = %g mm/h)' % (h0, ksh),
                  '(b) Section of configs 1, 2, 4 (initial: uniform depth %g m, no groundwater; K_sh = %g mm/h)'
                  % (h0, ksh)))
    F.grid(b, axis='y')

    # (c) 構成 3・5 の柱(平坦・堤防なし・側方なし)
    h3, h5 = float(p3['h0']), float(p5['h0'])
    ksv3, kb3 = float(p3['gw_ksv_mmh']), float(p3['gwbed_k_mmh'])
    kb5, lam5 = float(p5['gwbed_k_mmh']) / 1000.0 / 3600.0, float(p5['gwbed_leak_1d']) / 86400.0
    M5 = kb5 / lam5
    W = 1.7
    cols = ((0.6, h3, T('構成 3\n堤内地', 'config 3\nfloodplain'), T('K_sv\n%g mm/h', 'K_sv\n%g mm/h') % ksv3),
            (3.0, h3, T('構成 3\n河道', 'config 3\nchannel'), T('k_bed\n%g mm/h', 'k_bed\n%g mm/h') % kb3),
            (5.9, h5, T('構成 5\n全セルが河道', 'config 5\nall channel'), T('K_b + λh\n(M より深い間)', 'K_b + λh\n(while deeper than M)')))
    for x0, hw, name, rate in cols:
        F.rect(c, x0, -g.sd, W, g.sd, F.GROUND)
        F.rect(c, x0, -g.sd - 0.2, W, 0.2, F.HIGH)
        F.rect(c, x0, 0, W, hw, F.WATER)
        c.plot([x0, x0 + W], [hw, hw], color=F.WATER_LINE, lw=1.2)
        c.plot([x0, x0 + W], [0, 0], color=F.GROUND_LINE, lw=0.9)
        F.arrow(c, (x0 + 0.3, hw * 0.7), (x0 + 0.3, -0.4), lw=1.2)
        F.label(c, x0 + 0.5, -0.58, rate, ha='left', va='top', fontsize=7.5)
        F.label(c, x0 + W / 2, 0.78, name, ha='center', va='bottom', bbox=None)
        F.note(c, x0 + W / 2, hw + 0.04, 'h0 = %g m' % hw, ha='center', va='bottom', fontsize=7)
    x5 = cols[2][0]
    c.plot([x5 - 0.1, x5 + W + 0.1], [-M5, -M5], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=4)
    F.note(c, x5 + W + 0.12, -M5, 'M', ha='left', va='center', fontsize=7.5, color=F.TEXT)
    F.note(c, x5 + W / 2, -g.sd - 0.28, T('M = K_b/λ = %g m: 地下水面が\nこの線より上で「つながった河川」' % M5,
                                         'M = K_b/λ = %g m: water table above\nthis line = "connected stream"' % M5),
           ha='center', va='top', fontsize=7)
    F.dim(c, (0.3, -g.sd), (0.3, 0), 'sd = %g m' % g.sd, rotation=90, offset=(-0.2, 0))
    c.set_xlim(-0.2, 9.4)
    c.set_ylim(-1.75, 1.25)
    c.axis('off')
    c.set_title(T('(c) 構成 3・5 の柱(平坦・側方なし)', '(c) Columns of configs 3, 5 (flat, no lateral flow)'))

    # (e) 河道に接する堤内地のセル(1, 1)の 8 方向のエッジ
    for r in range(3):
        for q in range(3):
            # 行 r = 0 が北の外、r = 1 が行 1(堤内地)、r = 2 が行 2(河道)。列 q = 0 が西の外
            if r == 0 or q == 0:
                col = F.HIGH
            elif r == 2:
                col = F.WATER
            else:
                col = F.GROUND
            F.rect(e, q, 2 - r, 1, 1, col, ec='white', lw=1.0)
    e.plot([0, 3], [1, 1], color=F.WALL, lw=2.2, zorder=5)
    F.links(e, 1.5, 1.5, d=1.0, blocked={'N', 'NE', 'NW', 'W', 'SW'},
            widths={'S': 2.0, 'SE': 2.0})
    F.note(e, 3.15, 0.5, T('河道(行 2)', 'channel (row 2)'), ha='left', va='center', color=F.TEXT)
    F.note(e, 3.15, 1.5, T('堤内地(行 1)\n中央が P2', 'floodplain (row 1)\nP2 in the middle'), ha='left', va='center', color=F.TEXT)
    F.note(e, 3.15, 2.5, T('領域外', 'outside'), ha='left', va='center', color=F.TEXT)
    F.note(e, 1.5, -0.2,
           T('太線 = 河道と堤内地のエッジ(軸 1 本 + 斜め 1 本)\n'
             'l_ax = (1 − d/2)Δy = %.4f m\n(塞がれた斜めの振り替え込み)\n'
             'l_diag = (d/2)√2 Δ = %.4f m\nd = gw_diagratio = 1/3' % (g.l_ax, g.l_diag),
             'thick = channel–floodplain edges\n(1 axis + 1 diagonal)\n'
             'l_ax = (1 − d/2)Δy = %.4f m\n(with the blocked diagonal transferred)\n'
             'l_diag = (d/2)√2 Δ = %.4f m\nd = gw_diagratio = 1/3' % (g.l_ax, g.l_diag)),
           ha='center', va='top')
    e.set_xlim(-0.6, 5.0)
    e.set_ylim(-1.5, 3.2)
    e.set_aspect('equal')
    e.axis('off')
    e.set_title(T('(d) P2 のセルのエッジ(点線と ×: 領域外)', '(d) Edges of the P2 cell (dotted with ×: outside)'))
    F.save(fig, 'setup.webp')


def result():
    ex = expected()
    fig, axs = F.figure(2, 3, width=11.0, height=7.4)
    (a, b, c), (d, e, f) = axs

    # (a) 構成 1・2 のプローブの水深
    g1, g2 = ex['gain'], ex['lined']
    pc, pb, pl = g1['pc'], g1['pb'], g2['pc']
    a.plot(pc[:, 0], pc[:, 1], ls='none', marker='o', ms=4, color=F.SERIES[0], label=T('構成 1 河道(P1)', 'config 1 channel (P1)'))
    a.plot(pb[:, 0], pb[:, 1], ls='none', marker='s', ms=4, color=F.SERIES[1],
           label=T('構成 1 堤内地(P2)', 'config 1 floodplain (P2)'))
    a.plot(pl[:, 0], pl[:, 1], ls='none', marker='^', ms=4, color=F.SERIES[2],
           label=T('構成 2 河道(k_bed = 0)', 'config 2 channel (k_bed = 0)'))
    i0 = np.searchsorted(pc[:, 0], 300.0)
    tl = np.linspace(300.0, pc[-1, 0], 20)
    a.plot(tl, pc[i0, 1] + g1['rate_chan'] * (tl - pc[i0, 0]), color=F.THEORY, lw=0.9,
           label=T('解析の勾配 +2λ′・−λ′', 'analytical slopes +2λ′, −λ′'))
    a.plot(tl, pb[i0, 1] + g1['rate_bank'] * (tl - pb[i0, 0]), color=F.THEORY, lw=0.9)
    F.note(a, 1780, 1.1, 'λ′ = k_bed sd (l_ax + l_diag)/A\n= %.4e m/s' % g1['lam1'], ha='right', va='top')
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel(T('水深 h (m)', 'depth h (m)'))
    a.set_title(T('(a) 構成 1・2: プローブの水深', '(a) Configs 1, 2: probe depths'))
    a.legend(loc='upper left', fontsize=7)
    F.grid(a)

    # (b) 構成 1・2 の S_grnd
    for tag, col, mk, name in (('gain', F.SERIES[0], 'o', T('構成 1', 'config 1')),
                               ('lined', F.SERIES[1], 's', T('構成 2', 'config 2'))):
        lg = ex[tag]['log']
        b.plot(lg[:, 0], lg[:, 2], ls='none', marker=mk, ms=4, color=col, label=name)
        b.axhline(ex[tag]['s_an'], color=F.THEORY, lw=0.9, ls='-' if tag == 'gain' else (0, (4, 2)))
    F.note(b, 1780, g1['s_an'] - 0.002, T('解析 %.11f' % g1['s_an'], 'analytical %.11f' % g1['s_an']), ha='right', va='top')
    F.note(b, 1780, g2['s_an'] + 0.002, T('解析 12 × 0.2 / 18', 'analytical 12 × 0.2 / 18'), ha='right', va='bottom')
    b.set_ylim(0.125, 0.207)
    b.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    b.set_ylabel(T('地下貯留の領域平均 S_grnd (m)', 'mean groundwater storage S_grnd (m)'))
    b.set_title(T('(b) 構成 1・2: 飽和後の S_grnd', '(b) Configs 1, 2: S_grnd after saturation'))
    b.legend(loc='center right', fontsize=7)
    F.grid(b)

    # (c) 構成 3 の S_grnd
    v = ex['vert']
    lg = v['log']
    tl = np.linspace(0, lg[-1, 0], 20)
    c.plot(tl, v['rate'] * tl * 1000.0, color=F.THEORY, lw=0.9,
           label=T('解析 (12 K_sv + 6 k_bed) t / 18', 'analytical (12 K_sv + 6 k_bed) t / 18'))
    c.plot(lg[:, 0], lg[:, 2] * 1000.0, ls='none', marker='o', ms=4, color=F.SERIES[0], label=T('計算', 'computed'))
    c.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    c.set_ylabel('S_grnd (mm)')
    c.set_title(T('(c) 構成 3: 河道の浸透能の置き換え', '(c) Config 3: channel infiltration replaced'))
    c.legend(loc='upper left', fontsize=7)
    F.grid(c)

    # (d) 構成 4 の水頭差
    L4 = ex['leak']
    late = L4['late']
    n = np.round((late[:, 0] - late[0, 0]) / L4['dt'])
    d.semilogy(late[:, 0], L4['delta_log'][0] * L4['q'] ** n, color=F.THEORY, lw=0.9,
               label=T('解析 Δ ← Δ(1 − 3c Δt)', 'analytical Δ ← Δ(1 − 3c Δt)'))
    d.semilogy(late[:, 0], L4['delta_log'], ls='none', marker='o', ms=4, color=F.SERIES[0],
               label=T('Log の cap − S_grnd から', 'from cap − S_grnd in the Log'))
    d.semilogy(L4['tp'], L4['dp'] / (1.0 - 2.0 * L4['c'] * L4['dt']), ls='none', marker='x', ms=5, color=F.SERIES[1],
               label=T('プローブの 3 + h_堤内地 − h_河道 から', 'from 3 + h_floodplain − h_channel'))
    F.note(d, 1780, 1.6, 'f = λd⊥/(λd⊥ + K_sh) = 1/%.0f\nc = %.4e 1/s' % (1 / L4['f'], L4['c']), ha='right', va='top')
    d.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    d.set_ylabel(T('堤内地と河道の水頭差 Δ (m)', 'head difference Δ (m)'))
    d.set_yticks([0.2, 0.3, 0.5, 1.0, 2.0])
    d.set_yticklabels(['0.2', '0.3', '0.5', '1', '2'])
    d.yaxis.set_minor_formatter(F.plt.NullFormatter())
    d.set_title(T('(d) 構成 4: 漏水係数形の側方', '(d) Config 4: leakance form, lateral'))
    d.legend(loc='lower left', fontsize=7)
    F.grid(d)

    # (e) 構成 5 の S_grnd
    L5 = ex['leakvert']
    lg = L5['log']
    e.plot(L5['ts'], L5['hs'], color=F.THEORY, lw=0.9, label=T('漸化式(Δt = 0.5 s)', 'recursion (Δt = 0.5 s)'))
    e.plot(lg[:, 0], lg[:, 2], ls='none', marker='o', ms=4, color=F.SERIES[0], label=T('計算', 'computed'))
    e.axhline(L5['thr'], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.note(e, 150, L5['thr'] + 0.004, T('つながる地下貯留 cap − M sy = %.2f m' % L5['thr'],
                                       'connected above cap − M sy = %.2f m' % L5['thr']), ha='left', va='bottom')
    e.axvline(L5['t_conn'], color=F.TEXT2, lw=0.8, ls=(0, (1, 2)))
    F.note(e, L5['t_conn'] - 100, 0.16, T('t = %.1f s に\n地表の水で満たす' % L5['t_conn'],
                                         'filled from the\nsurface at t = %.1f s' % L5['t_conn']), ha='right', va='center')
    e.set_ylim(0, 0.215)
    e.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    e.set_ylabel('S_grnd (m)')
    e.set_title(T('(e) 構成 5: 漏水係数形の鉛直', '(e) Config 5: leakance form, vertical'))
    e.legend(loc='upper left', fontsize=7)
    F.grid(e)

    # (f) 判定の値 / 許容
    rows = [(T('S_total(構成 1〜5)', 'S_total (configs 1–5)'),
             max(ex['gain']['m_S_total'], ex['lined']['m_S_total'], ex['vert']['m_S_total'], ex['leak']['m_S_total'],
                 ex['leakvert']['m_S_total'])),
            (T('1: S_grnd', '1: S_grnd'), ex['gain']['m_S_grnd']),
            (T('1: dh 河道', '1: dh channel'), ex['gain']['m_dh_chan']),
            (T('1: dh 堤内地', '1: dh floodplain'), ex['gain']['m_dh_bank']),
            (T('1: Hg 河道・堤内地', '1: Hg channel, floodplain'), max(ex['gain']['m_hg_chan'], ex['gain']['m_hg_bank'])),
            (T('2: S_grnd', '2: S_grnd'), ex['lined']['m_S_grnd']),
            (T('2: h・Hg・dh', '2: h, Hg, dh'), max(ex['lined']['m_h_chan'], ex['lined']['m_hg_chan'], ex['lined']['m_hg_bank'],
                                                    ex['lined']['m_dh_chan'], ex['lined']['m_dh_bank'])),
            (T('3: S_grnd', '3: S_grnd'), ex['vert']['m_S_grnd']),
            (T('4: cap − S_grnd の比', '4: ratio of cap − S_grnd'), ex['leak']['m_ratio']),
            (T('4: プローブの水頭差', '4: probe head difference'), ex['leak']['m_probe']),
            (T('5: S_grnd', '5: S_grnd'), ex['leakvert']['m_S_grnd'])]
    lo = 1e-3
    F.band(f, lo / 2, 1.0, label=T('許容(≤ 1)', 'tolerance (≤ 1)'), axis='x')
    ys = np.arange(len(rows))[::-1]
    for y, (name, v) in zip(ys, rows):
        if v < lo:
            f.plot([lo], [y], ls='none', marker='<', ms=6, mfc='none', mec=F.SERIES[0], mew=1.2, zorder=4)
            F.note(f, lo * 1.25, y, T('%.0e 未満' % lo if v > 0 else '0(全桁一致)', '< %.0e' % lo if v > 0 else '0 (all digits)'),
                   va='center', fontsize=7)
        else:
            f.plot([v], [y], ls='none', marker='o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, zorder=4)
            F.note(f, v * 1.25, y, '%.2g' % v, va='center', fontsize=7)
    f.set_xscale('log')
    f.set_xlim(lo / 2, 3.0)
    f.set_yticks(ys)
    f.set_yticklabels([r[0] for r in rows], fontsize=7)
    f.set_ylim(-0.7, len(rows) - 0.3)
    f.set_xlabel(T('判定の値 / 許容(1 以下で合格)', 'value judged / tolerance (pass at ≤ 1)'))
    f.set_title(T('(f) 判定の余裕(Check_gwbed.py の全項目)', '(f) Margins of every item in Check_gwbed.py'))
    f.legend(loc='lower right', fontsize=7)
    F.grid(f, axis='x')
    fig.tight_layout()
    F.save(fig, 'gwbed.webp')


if __name__ == '__main__':
    setup()
    result()
