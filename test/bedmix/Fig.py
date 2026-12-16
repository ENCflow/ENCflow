#!/usr/bin/env python3
"""test/bedmix の図: 混合粒径(f_bedmix)の検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_theory.webp・figs/result_checks.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果(save_*/state.dat・geomorph_*.dat、result_*/ の
出力、screen_*.log の台帳)を読み、Check_bedmix.py と同じ量を描く。読み込みの関数と定数は Check_bedmix.py の
「ok = True」より前の部分(定義だけ)を実行して使う(Check は import すると判定を回すので import しない)。
結果図に描くのは、理論・式と比べる構成(armor・hide2)、単一粒径との一致の代表(single・equal と、有効掃流力・抵抗分割の
対)と、極限の一致・収支の判定の値だけで、ほかの判定の値は README の表に書く。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import (NX, NY, J1, J2, GEOM, J_SUB, W_SUB, MNX, MZTOP, MHALF, MCAP, MXSEA,  # noqa: E402
                       SNX, SNY, SDX, SYL, SS, SA, SL, z_of)


def check_defs():
    """Check_bedmix.py の定義の部分(判定の前まで)を実行した名前空間。"""
    src = open(os.path.join(HERE, 'Check_bedmix.py'), encoding='utf-8').read()
    ns = {'__file__': os.path.join(HERE, 'Check_bedmix.py'), '__name__': 'check_bedmix_defs'}
    cwd = os.getcwd()
    os.chdir(HERE)
    try:
        exec(src[:src.index('\nok = True')], ns)
    finally:
        os.chdir(cwd)
    return ns


CK = check_defs()


def values():
    """判定の値(Check_bedmix.py と同じ計算)。"""
    cwd = os.getcwd()
    os.chdir(HERE)
    try:
        return _values()
    finally:
        os.chdir(cwd)


def _values():
    c = CK
    V = {}
    z0 = [z_of('std', i, j) for j in range(1, NY + 1) for i in range(1, NX + 1)]
    z0f = [z_of('free', i, j) for j in range(1, NY + 1) for i in range(1, NX + 1)]
    zs = {}
    for tag in ('single', 'equal', 'single_te', 'equal_te', 'single_tp', 'equal_tp', 'tpmix1', 'tpfix1',
                'single_su', 'equal_su'):
        zs[tag] = c['load_state'](tag)[1]
    V['zs'] = zs
    V['z0'] = z0
    lim = []          # (名前, 差, 変化の大きさ)
    for a, b, base, lab in (('single', 'equal', z0, '1a'), ('single_te', 'equal_te', z0, '1d'),
                            ('single_tp', 'equal_tp', z0, '1f'), ('tpfix1', 'tpmix1', z0f, '1h'),
                            ('single_su', 'equal_su', z0, '7a')):
        lim.append((lab, '%s / %s' % (b, a), c['maxdiff'](zs[a], zs[b]), c['maxdiff'](zs[a], base)))
    hs_s, hs_e = c['read_hs']('single_su'), c['read_hs']('equal_su')
    lim.append(('7b', 'equal_su / single_su (hs)', c['maxdiff'](hs_s, hs_e), max(hs_s)))
    NM = 41 * 41
    zm0 = c['read_txt']('zinit_mesa.txt')
    for lab, a, b in (('9a', 'rfs1', 'rfs3'), ('9c', 'rfb1', 'rfb3'), ('9e', 'rfsea1', 'rfsea3')):
        za, sa = c['load_grid'](a, NM)
        zb, sb = c['load_grid'](b, NM)
        d = max(c['maxdiff'](za, zb), c['maxdiff'](sa, sb), c['maxdiff'](c['load_ht'](a, NM), c['load_ht'](b, NM)))
        mv = c['maxdiff'](za, c['read_txt']('zinit_mesa_sea.txt') if a == 'rfsea1' else zm0)
        lim.append((lab, '%s / %s' % (b, a), d, mv))
    for lab, a, b, nt, zf in (('10', 'cr1', 'cr3', NM, 'zinit_mesa.txt'), ('11', 'ls1', 'ls3', 80 * 40, 'zinit_shore.txt')):
        za, sa = c['load_grid'](a, nt)
        zb, sb = c['load_grid'](b, nt)
        lim.append((lab, '%s / %s' % (b, a), max(c['maxdiff'](za, zb), c['maxdiff'](sa, sb)), c['maxdiff'](za, c['read_txt'](zf))))
    V['lim'] = lim

    res = []          # (名前, 残差)
    for lab, tag in (('4b', 'bclim'), ('5a', 'bank'), ('6', 'qbmix'), ('8a', 'susp'), ('8f', 'suw'), ('8g', 'sueq'),
                     ('9b', 'rfs3'), ('9d', 'rfb3'), ('9f', 'rfsea3'), ('10', 'cr3'), ('11', 'ls3')):
        led = c['ledger'](tag)
        res.append((lab, tag, max(abs(led[k][4]) for k in led)))
    for lab, tag in (('8b', 'susp'), ('8f', 'suw'), ('8g', 'sueq')):
        res.append((lab, tag + T('(浮遊砂)', ' (susp. load)'), abs(c['susp_ledger'](tag)[-1])))
    V['res'] = res

    # armor(Check の (2) と同じ)
    h, z, sd = c['load_state']('armor')
    nc, d, la, fa, fs = c['load_bedmix']('armor')
    fsub = 0.5
    V['armor_la'] = la
    V['armor_expect'] = la * 0.5 / (1.0 - fsub)
    V['armor_low_end'] = [z_of('deep', 1, j) - z[c['idx'](1, j)] for j in range(J1, J2 + 1)]
    outs = c['outputs']('armor')
    ts, seq, low, hh, vv, tt = [], [], [], [], [], []
    for no, t in outs:
        fm = c['read_matrix']('result_armor/Fa1_%04d.txt' % no)
        zm = c['read_matrix']('result_armor/Z%04d.txt' % no)
        ts.append(t)
        seq.append(fm[4][0])
        low.append(z_of('deep', 1, 5) - zm[4][0])
        if 60.0 <= t <= 120.0:
            hm = c['read_matrix']('result_armor/H%04d.txt' % no)
            vm = c['read_matrix']('result_armor/V%04d.txt' % no)
            tt.append(t)
            hh.append(0.5 * (hm[4][0] + hm[4][1]))
            vv.append(0.5 * (vm[4][0] + vm[4][1]))
    sel = [(t, f) for t, f in zip(ts, seq) if 60.0 <= t <= 120.0 and f > 1.0e-3]
    n = len(sel)
    mt = sum(t for t, _ in sel) / n
    ml = sum(math.log(f) for _, f in sel) / n
    fit = -sum((t - mt) * (math.log(f) - ml) for t, f in sel) / sum((t - mt) ** 2 for t, _ in sel)
    q = sum(c['qb_class'](a, b, d[0], 1.0, d[0], False) for a, b in zip(hh, vv)) / len(hh)
    pred = q * 1.0 / (1.0 - c['PORO']) * (1.0 - fsub) / la
    V['armor'] = dict(t=np.array(ts), f=np.array(seq), low=np.array(low), fit=fit, pred=pred, mt=mt, ml=ml, fsub=fsub)

    # hide2(Check の (3) と同じ)
    led = c['ledger']('hide2')
    nc, d, la, fa, fs = c['load_bedmix']('hide')
    rates = []
    for no, t in c['outputs']('hide2'):
        hm = c['read_matrix']('result_hide2/H%04d.txt' % no)
        vm = c['read_matrix']('result_hide2/V%04d.txt' % no)
        um = c['read_matrix']('result_hide2/u%04d.txt' % no)
        wm = c['read_matrix']('result_hide2/v%04d.txt' % no)
        fm = [c['read_matrix']('result_hide2/Fa%d_%04d.txt' % (k + 1, no)) for k in range(nc)]
        r = [0.0] * nc
        for j in range(J1, J2 + 1):
            f = [fm[k][j - 1][NX - 1] for k in range(nc)]
            dm = sum(f[k] * d[k] for k in range(nc))
            uu, ww, vv_ = um[j - 1][NX - 1], wm[j - 1][NX - 1], vm[j - 1][NX - 1]
            wsum = sum(c['WL'] * max(0.0, (ex * uu + ey * ww) / vv_) for ex, ey in ((1.0, 0.0), (c['R2'], -c['R2']), (c['R2'], c['R2'])))
            for k in range(nc):
                r[k] += c['qb_class'](hm[j - 1][NX - 1], vv_, d[k], f[k], dm, True) * wsum
        rates.append((t, r))
    rates.sort()
    form = [0.0] * nc
    for (t0, r0), (t1, r1) in zip(rates, rates[1:]):
        for k in range(nc):
            form[k] += 0.5 * (r0[k] + r1[k]) * (t1 - t0)
    V['hide'] = dict(d=d, led=[led[k + 1][3] for k in range(nc)], form=form)
    return V


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.40, 1.0], width_ratios=[1.0, 1.0, 1.0], hspace=0.36, wspace=0.34,
                          left=0.07, right=0.98, top=0.95, bottom=0.08)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) 直線水路の平面(縦軸は北端からの距離。下向き)
    yc = (J1 - 1 + J2) / 2.0
    F.rect(a, 0, 0, NX, J1 - 1, F.HIGH)
    F.rect(a, 0, J2, NX, NY - J2, F.HIGH)
    F.rect(a, 0, J1 - 1, NX, J2 - J1 + 1, F.WATER)
    nfix = GEOM['std'][5]
    F.rect(a, NX - nfix, J1 - 1, nfix, J2 - J1 + 1, F.GROUND, ec=F.GROUND_LINE, lw=0.6, zorder=2, hatch='///')
    F.rect(a, 0, J_SUB - 1, NX, 1, 'none', ec=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=3)
    for ip in (30, 50):
        F.probe(a, ip - 0.5, J_SUB - 0.5)
    F.label(a, 40, J_SUB + 0.55, T('プローブ 2 点(susp。セル (30, 5)・(50, 5))', 'two probes (susp; cells (30, 5), (50, 5))'),
            ha='center', va='center', fontsize=7)
    F.arrow(a, (-5.0, yc), (-0.3, yc))
    F.note(a, -6.2, yc - 0.5, T('区間流入\n(等流の流量)', 'inflow\n(uniform flow)'), ha='left', va='bottom', color=F.TEXT, fontsize=7)
    F.arrow(a, (NX + 0.3, yc), (NX + 5.0, yc))
    F.note(a, NX + 0.6, yc - 0.5, T('自由流出', 'free\noutflow'), ha='left', va='bottom', color=F.TEXT, fontsize=7)
    F.label(a, 2, 1.0, T('乾いた高い河岸', 'high dry bank'), ha='left', va='center', fontsize=7)
    F.label(a, 2, NY - 1.0, T('乾いた高い河岸', 'high dry bank'), ha='left', va='center', fontsize=7)
    F.label(a, 2, J1 - 0.5, T('水路(幅 5 セル)', 'channel (5 cells wide)'), ha='left', va='center', fontsize=7)
    F.label(a, 2, J_SUB - 0.5, T('suw はこの行の河道幅を %.1f m に' % W_SUB, 'suw: channel width %.1f m in this row' % W_SUB),
            ha='left', va='center', fontsize=7)
    F.label(a, NX - nfix / 2, NY - 1.0, T('下流端の 4 列は土層 0(free は動く床)', 'last 4 columns: no soil (movable in free)'),
            ha='right', va='center', fontsize=7)
    a.set_xlim(-6.5, NX + 6.5)
    a.set_ylim(NY, 0)
    a.set_aspect('equal')
    a.set_xticks(range(0, NX + 1, 10))
    a.set_yticks([0, J1 - 1, J2, NY])
    a.set_xlabel(T('x (m)  ― 60 × 9 セル、Δx = 1 m。東へ下る勾配(std・free・bank 0.002、deep 0.001)',
                   'x (m)  ― 60 × 9 cells, Δx = 1 m; bed falling to the east (std, free, bank 0.002; deep 0.001)'))
    a.set_ylabel(T('北端から (m)', 'from north (m)'))
    a.set_title(T('(a) 直線水路(型 std・deep・free・bank。台地と海浜のほかの構成すべて)',
                  '(a) Straight channel (types std, deep, free, bank; every configuration not on the mesa or the beach)'))

    # (b) 水路の横断: std(free・deep も同じ形)と bank
    def cross(ax, x0, bank, sdk):
        ys = np.arange(NY + 1) + x0
        zc = [bank if not (J1 <= j <= J2) else 0.0 for j in range(1, NY + 1)]
        xs, zz = F.steps(ys[:-1] + 0.5, zc)
        ax.fill_between(xs, -1.6, zz, color=F.HIGH, lw=0, zorder=1)
        for j in range(1, NY + 1):
            sdj = 1.0 if J1 <= j <= J2 else sdk
            if sdj > 0:
                F.rect(ax, x0 + j - 1, zc[j - 1] - sdj, 1.0, sdj, F.GROUND_LINE, zorder=2)
        F.rect(ax, x0 + J1 - 1, 0.0, J2 - J1 + 1, 0.5, F.WATER, zorder=2)
        ax.plot(xs, zz, color=F.GROUND_LINE, lw=0.9, zorder=3)
        ax.plot([x0 + J1 - 1, x0 + J2], [0.5, 0.5], color=F.WATER_LINE, lw=1.1, zorder=4)
    cross(b, 0.0, 2.0, 0.0)
    cross(b, 10.5, 1.0, 1.0)
    F.note(b, 4.5, 2.15, T('std・free・deep\n河岸 +2 m、土層なし', 'std, free, deep\nbank +2 m, no soil'), ha='center', va='bottom',
           color=F.TEXT, fontsize=7.5)
    F.note(b, 15.0, 1.15, T('bank\n河岸 +1 m、土層 1 m', 'bank\nbank +1 m, soil 1 m'), ha='center', va='bottom', color=F.TEXT, fontsize=7.5)
    F.label(b, 4.5, -0.5, T('土層 1 m\n(deep 0.5 m)', 'soil 1 m\n(deep 0.5 m)'), ha='center', va='center', fontsize=7)
    F.label(b, 15.0, -0.5, T('土層 1 m', 'soil 1 m'), ha='center', va='center', fontsize=7)
    F.note(b, 4.5, 0.62, T('水深 0.5 m(deep 1 m)', 'depth 0.5 m (deep 1 m)'), ha='center', va='bottom', fontsize=7)
    b.set_xlim(-0.5, 20.0)
    b.set_ylim(-1.6, 3.4)
    b.set_xticks([0, 4.5, 9, 10.5, 15, 19.5])
    b.set_xticklabels(['0', '4.5', '9', '0', '4.5', '9'])
    b.set_xlabel(T('北端から (m)', 'from north (m)'))
    b.set_ylabel(T('水路の河床からの高さ (m)', 'height above the channel bed (m)'))
    b.set_title(T('(b) 水路の横断(濃い色 = 土層)', '(b) Channel cross-sections (dark = soil)'))

    # (c) 台地の東西断面(崩落・クリープ)
    xm = np.arange(MNX) + 0.5
    top = np.abs(xm - MNX / 2.0) <= MHALF
    zt = np.where(top, MZTOP, 0.0)
    xs, zz = F.steps(xm, zt)
    c.fill_between(xs, -1.5, zz, color=F.HIGH, lw=0, zorder=1)
    xs2, zz2 = F.steps(xm, zt - np.where(top, MCAP, 0.0))
    c.fill_between(xs, zz2, zz, color=F.GROUND_LINE, lw=0, zorder=2)
    c.plot(xs, zz, color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.plot([0, MXSEA], [0, 0], color=F.WATER_LINE, lw=3.0, zorder=4, solid_capstyle='butt')
    F.label(c, MXSEA / 2, 1.0, T('rfsea の\n海セル', 'sea cells\nin rfsea'), ha='center', va='bottom', fontsize=7)
    F.label(c, MNX / 2, MZTOP + 1.0, T('台地 21 × 21 セル(x, y = 10〜31 m)、高さ 10 m', 'mesa 21 × 21 cells (x, y = 10 to 31 m), 10 m high'), ha='center', va='bottom',
            fontsize=7.5)
    F.label(c, MNX / 2, 6.6, T('rfb・rfsea: 上 1 m だけ土層、\n下は基岩(崩れる)', 'rfb, rfsea: soil only in the\ntop 1 m, rock below (fails)'),
            ha='center', va='center', fontsize=7)
    F.label(c, MNX / 2, 3.0, T('rfs・cr: 土層厚 20 m\n(柱全体が土層)', 'rfs, cr: soil 20 m thick\n(the whole column)'),
            ha='center', va='center', fontsize=7)
    c.set_xlim(0, MNX)
    c.set_ylim(-1.5, MZTOP + 3.0)
    c.set_xlabel(T('x (m)  ― 41 × 41 セル(中央の断面)', 'x (m)  ― 41 × 41 cells (centre section)'))
    c.set_ylabel(T('高さ (m)', 'elevation (m)'))
    c.set_title(T('(c) 台地(崩落・崖錐・クリープ。水なし)', '(c) Mesa (rockfall, talus, creep; dry)'))

    # (d) 海浜の平面(沿岸漂砂)
    xg = (np.arange(SNX) + 0.5) * SDX
    yg = (np.arange(SNY) + 0.5) * SDX
    X, Y = np.meshgrid(xg, yg)
    Zs = -SS * (Y - SYL - SA * np.sin(2.0 * np.pi * X / SL))
    d.contourf(X, Y, Zs, levels=[-10, 0, 10], colors=[F.WATER, F.GROUND], zorder=1)
    cs = d.contour(X, Y, Zs, levels=[-1.5, -1.0, -0.5], colors=[F.TEXT2], linewidths=0.6, zorder=2)
    d.clabel(cs, fmt='%.1f m', fontsize=6.5)
    xx = np.linspace(0, SNX * SDX, 200)
    d.plot(xx, SYL + SA * np.sin(2.0 * np.pi * xx / SL), color=F.WATER_LINE, lw=1.2, zorder=3)
    F.label(d, 100, 8, T('陸', 'land'), ha='center', va='center', fontsize=7.5)
    F.label(d, 100, 62, T('海(勾配 0.02、水位 0 m)\n波 H = 0.5 m、T = 5 s', 'sea (slope 0.02, level 0 m)\nwaves H = 0.5 m, T = 5 s'),
            ha='center', va='center', fontsize=7.5)
    d.set_xlim(0, SNX * SDX)
    d.set_ylim(SNY * SDX, 0)
    d.set_aspect('equal')
    d.set_xlabel(T('x (m)  ― 80 × 40 セル、Δx = 2.5 m', 'x (m)  ― 80 × 40 cells, Δx = 2.5 m'))
    d.set_ylabel(T('北端から (m)', 'from north (m)'))
    d.set_title(T('(d) 海浜(沿岸漂砂。土層厚 10 m)', '(d) Beach (longshore transport; soil 10 m)'))
    F.save(fig, 'setup.webp')


def result_theory(V):
    fig, ax = F.figure(2, 2, width=11.0, height=7.4)
    a, b, c, d = ax.flat
    A = V['armor']

    # (a) armor: 上流端の細粒の割合
    a.axvspan(60, 120, color=F.WINDOW, lw=0, zorder=0)
    pos = A['f'] > 0.0
    a.plot(A['t'][pos], A['f'][pos], color=F.SERIES[0], lw=1.3, marker='o', ms=3, zorder=3,
           label=T('出力の細粒の割合(列 1・行 5。小数 4 桁)', 'output fine fraction (column 1, row 5; 4 decimals)'))
    tl = np.linspace(40, 170, 50)
    a.plot(tl, np.exp(A['ml'] - A['pred'] * (tl - A['mt'])), color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=4,
           label=T('式の率 %.5f 1/s(60〜120 s の水理量)' % A['pred'], 'formula rate %.5f 1/s (hydraulics of 60–120 s)' % A['pred']))
    F.note(a, 90, 0.6, T('当てはめの区間', 'fit window'), ha='center', va='bottom')
    t0 = A['t'][~pos][0]
    F.note(a, t0 + 4, 1.4e-4, T('%.0f s 以降は\n出力が 0.0000' % t0, 'output 0.0000\nfrom %.0f s' % t0), ha='left', va='center')
    F.note(a, 175, 1.2e-3, T('当てはめの率 %.5f 1/s\n式との差 %.2f %%(許容 3 %%)' % (A['fit'], 100 * (A['fit'] / A['pred'] - 1)),
                           'fitted rate %.5f 1/s\ndifference %.2f %% (tolerance 3 %%)' % (A['fit'], 100 * (A['fit'] / A['pred'] - 1))),
           ha='left', va='center', color=F.TEXT)
    a.set_yscale('log')
    a.set_xlim(0, 300)
    a.set_ylim(5e-5, 1.0)
    a.set_xlabel(T('時刻 (s)', 'time (s)'))
    a.set_ylabel(T('交換層の細粒(1 mm)の割合', 'fine (1 mm) fraction of the exchange layer'))
    a.set_title(T('(a) armor: 上流端の細粒の割合の減衰(判定 2c・2d)', '(a) armor: decay of the fine fraction upstream (checks 2c, 2d)'))
    a.legend(loc='lower left', fontsize=7.5)
    F.grid(a)

    # (b) armor: 上流端の低下量
    ex = V['armor_expect']
    b.axhline(ex, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2,
              label=T('静的アーマーの理論値 L_a F₀ / (1 − f_sub) = %.6f m' % ex, 'static armour theory L_a F₀ / (1 − f_sub) = %.6f m' % ex))
    b.plot(A['t'], A['low'], color=F.SERIES[0], lw=1.3, marker='o', ms=3, zorder=3, label=T('出力の低下量(列 1・行 5。小数 4 桁)', 'output lowering (column 1, row 5; 4 decimals)'))
    b.plot(A['t'], V['armor_la'] * (0.5 - A['f']) / (1.0 - A['fsub']), color=F.SERIES[1], lw=1.0, ls=(0, (1, 1.2)), zorder=4,
           label=T('L_a (F₀ − F) / (1 − f_sub)(出力の F から。参考)', 'L_a (F₀ − F) / (1 − f_sub) (from the output F; reference)'))
    low_end = V['armor_low_end']
    F.note(b, 590, ex * 0.93, T('600 s の save: 5 行とも %.6f m' % low_end[0], 'save at 600 s: %.6f m in all 5 rows' % low_end[0]),
           ha='right', va='top', color=F.TEXT)
    b.set_xlim(0, 600)
    b.set_ylim(0, 0.026)
    b.set_xlabel(T('時刻 (s)', 'time (s)'))
    b.set_ylabel(T('上流端の河床の低下量 (m)', 'bed lowering upstream (m)'))
    b.set_title(T('(b) armor: 上流端の低下量(判定 2a)', '(b) armor: lowering upstream (check 2a)'))
    b.legend(loc='lower right', fontsize=7.5)
    F.grid(b)

    # (c) hide2: 粒径階ごとの流出
    H = V['hide']
    x = np.arange(3)
    w = 0.36
    c.bar(x - w / 2, H['led'], w, color=F.SERIES[0], zorder=3, label=T('台帳(下流端の開境界を出た量)', 'ledger (out through the downstream boundary)'))
    c.bar(x + w / 2, H['form'], w, color=F.SERIES[1], zorder=3, label=T('式 (31)・(32)(下流端のセルの出力から)', 'eqs. (31), (32) (from the outputs of the last cells)'))
    for k in range(3):
        F.note(c, x[k], max(H['led'][k], H['form'][k]) * 1.03, T('比 %.4f', 'ratio %.4f') % (H['led'][k] / H['form'][k]),
               ha='center', va='bottom', color=F.TEXT)
    c.set_xticks(x)
    c.set_xticklabels(['%g mm' % (1000 * dk) for dk in H['d']])
    c.set_ylim(0, 0.15)
    c.set_ylabel(T('100〜160 s の流出 (m³。固体)', 'outflow in 100–160 s (m³, solid)'))
    c.set_title(T('(c) hide2: 粒径階ごとの流出と芦田・道上の式(判定 3)', '(c) hide2: outflow per class and the Ashida–Michiue formula (check 3)'))
    c.legend(loc='upper left', fontsize=7.5)
    F.note(c, 2.45, 0.143, T('許容 ±0.5 %', 'tolerance ±0.5 %'), ha='right', va='top')
    F.grid(c, axis='y')

    # (d) 単一粒径との一致: 河床の変化の縦断(水路の 5 行の平均)
    xc = np.arange(NX) + 0.5
    z0 = np.array(V['z0']).reshape(NY, NX)
    pairs = (('single', 'equal', T('3 mm', '3 mm'), 2.8),
             ('single_te', 'equal_te', T('3 mm・有効掃流力', '3 mm, effective shear'), 1.6),
             ('single_tp', 'equal_tp', T('3 mm・抵抗分割', '3 mm, resistance partition'), 0.9))
    for k, (s_, e_, lab, lw) in enumerate(pairs):
        zs = np.array(V['zs'][s_]).reshape(NY, NX)
        ze = np.array(V['zs'][e_]).reshape(NY, NX)
        diff = np.abs(zs - ze).max()
        d.plot(*F.steps(xc, (zs - z0)[J1 - 1:J2].mean(axis=0)), color=F.SERIES[k], lw=lw, zorder=3 + k,
               label=T('%s(%s)' % (s_, lab), '%s (%s)' % (s_, lab)))
        d.plot(xc[1::3], (ze - z0)[J1 - 1:J2].mean(axis=0)[1::3], ls='none', marker='o', ms=4.5, mfc='none', mec=F.SERIES[k],
               mew=0.9, zorder=6, label=T('%s(差の最大 %.1e m)' % (e_, diff), '%s (largest difference %.1e m)' % (e_, diff)))
    d.axhline(0, color=F.TEXT2, lw=0.6)
    F.note(d, 30, -0.0125, T('single(太線)と single_tp(細線)はほぼ重なる', 'single (thick) and single_tp (thin) nearly coincide'),
           ha='center', va='top')
    d.set_xlim(0, NX)
    d.set_ylim(-0.03, 0.002)
    d.set_xlabel(T('x (m)  ― 下流端の 4 列は土層 0', 'x (m)  ― last 4 columns have no soil'))
    d.set_ylabel(T('600 s の河床の変化 (m)(水路の 5 行の平均)', 'bed change at 600 s (m), mean of the 5 rows'))
    d.set_title(T('(d) 3 粒径階がすべて 3 mm の混合と単一粒径(判定 1a・1d・1f)', '(d) Three equal 3 mm classes vs single size (checks 1a, 1d, 1f)'))
    d.legend(loc='lower left', fontsize=7, ncol=1)
    F.grid(d)
    fig.tight_layout()
    F.save(fig, 'result_theory.webp')


def result_checks(V):
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.9)
    floor = 1e-17
    w = 0.38
    lim = V['lim']
    x = np.arange(len(lim))
    a.bar(x - w / 2, [max(v[2], floor) for v in lim], w, color=F.SERIES[0], zorder=3,
          label=T('混合粒径の構成と相手の差の最大(差 0 は下端に)', 'largest difference from the partner (0 drawn at the bottom)'))
    a.bar(x + w / 2, [v[3] for v in lim], w, color=F.SERIES[1], zorder=3,
          label=T('参考: 地形の変化の最大(7b は hs の最大)', 'reference: largest change of the terrain (7b: largest hs)'))
    a.axhline(1e-10, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('許容 1e-10 m', 'tolerance 1e-10 m'))
    a.set_yscale('log')
    a.set_ylim(floor * 0.5, 1e7)
    a.set_xticks(x)
    a.set_xticklabels(['%s  (%s)' % (v[1].replace(' (hs)', ' hs').replace(' / ', ' − '), v[0]) for v in lim], fontsize=7,
                      rotation=90, ha='right', va='center', rotation_mode='anchor')
    a.set_ylabel(T('差・変化 (m)', 'difference, change (m)'))
    a.set_title(T('(a) 粒径によらない極限での一致(判定 1・7・9・10・11)', '(a) Agreement in grain-independent limits (checks 1, 7, 9, 10, 11)'))
    a.legend(loc='upper left', fontsize=7)
    F.grid(a, axis='y')

    res = V['res']
    x = np.arange(len(res))
    b.bar(x, [v[2] for v in res], 0.6, color=F.SERIES[0], zorder=3, label=T('収支の残差の最大(粒径階ごと)', 'largest residual (per class)'))
    b.axhline(1e-10, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('許容 1e-10 m³', 'tolerance 1e-10 m³'))
    b.set_yscale('log')
    b.set_ylim(1e-16, 1e-8)
    b.set_xticks(x)
    b.set_xticklabels(['%s  (%s)' % (v[1], v[0]) for v in res], fontsize=7, rotation=90, ha='right', va='center',
                      rotation_mode='anchor')
    b.set_ylabel(T('残差 (m³)', 'residual (m³)'))
    b.set_title(T('(b) 粒径階ごとの河床の収支と浮遊砂の収支', '(b) Bed ledgers per class and the suspended-load ledger'))
    b.legend(loc='upper left', fontsize=7)
    F.grid(b, axis='y')
    fig.tight_layout()
    F.save(fig, 'result_checks.webp')


if __name__ == '__main__':
    setup()
    V = values()
    if '-v' in sys.argv[1:]:
        for v in V['lim']:
            print('lim', v)
        for v in V['res']:
            print('res', v)
        print('armor fit %.5f pred %.5f expect %.6f low_end %s' % (V['armor']['fit'], V['armor']['pred'], V['armor_expect'], V['armor_low_end']))
        print('hide led', V['hide']['led'], 'form', V['hide']['form'])
    result_theory(V)
    result_checks(V)
