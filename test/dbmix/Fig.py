#!/usr/bin/env python3
"""test/dbmix の図: 土石流(f_debris)と混合粒径(f_bedmix)の併用の検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_select.webp・figs/result_maps.webp・
                          figs/result_checks.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版
  python3 Fig.py -v     → 図に描く判定の値を表示する(Check_dbmix.py の表示と照らす)

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果(save_<構成>/state.dat・geomorph_bedmix.dat と
screen_<構成>.log の台帳)を読み、Check_dbmix.py と同じ量を描く。読み込みの関数と定数は Check_dbmix.py の
「# ---- (1)」より前の部分(定義だけ)を実行して使う(Check は import すると判定を回すので import しない)。
結果図に描くのは、式と比べる構成(f_dbsel の sel3・sel3b・selp0〜selp2)、単一粒径との差を地図で見る構成(e1・m3・
r1・r3)と、一致・組成・収支の判定の値だけで、ほかの判定の値は README の表に書く。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import (NX, NY, DX, ST, YB, SB, RI1, RI2, RJ1, RJ2, SD_REL, SD_SLOPE, CASES,  # noqa: E402
                       z_of, zout_of)

# 雛形の値(param_*.txt から写す。図の注記だけに使う)
SD_E, SD_S = 0.3, 0.5                       # 雛形 e・s の土層厚 (m)
INFLOW_I = (8, 13)                          # 雛形 b の流入セルの列(北辺 j = 1)
Q_IN, CS_IN = 3.0, 0.3                      # 雛形 b の流量 (m3/s) と体積濃度


def check_defs():
    """Check_dbmix.py の定義の部分(判定の前まで)を実行した名前空間。"""
    src = open(os.path.join(HERE, 'Check_dbmix.py'), encoding='utf-8').read()
    ns = {'__file__': os.path.join(HERE, 'Check_dbmix.py'), '__name__': 'check_dbmix_defs'}
    exec(src[:src.index('\n# ---- (1)')], ns)
    return ns


CK = check_defs()


def values():
    """判定の値(Check_dbmix.py と同じ計算)。保存の相対パスを読むのでケースの場所で計算する。"""
    cwd = os.getcwd()
    os.chdir(HERE)
    try:
        return _values()
    finally:
        os.chdir(cwd)


def _values():
    c = CK
    st, bm, led = c['state'], c['bedmix'], c['ledgers']
    N, NXc = c['N'], c['NX']
    z0 = np.array([c['z0_of'](i) for i in range(N)])
    V = {'z0': z0}
    S = {tag: st(tag) for tag in ('e1', 'e3', 'u1', 'u3', 'm3', 'r1', 'r3', 'r1e', 'r3e')}
    V['S'] = S
    V['dz_max'] = max(abs(z - z0[i]) for i, z in enumerate(S['e1']['z']))
    eq = []           # (判定, 名前, 差, 許容)
    eq.append(('(1)', 'e3 / e1', c['maxdiff'](S['e1'], S['e3']), c['TOL_EQ']))
    eq.append(('(2)', 'u3 / u1', c['maxdiff'](S['u1'], S['u3']), c['TOL_EQ']))
    eq.append(('(3)', 'm3 / e1', c['maxdiff'](S['e1'], S['m3'], keys=('z',)), c['TOL_MUSCL'] * V['dz_max']))
    eq.append(('(5)', 'r3e / r1e', c['maxdiff'](S['r1e'], S['r3e']), c['TOL_R']))
    fr = []           # (判定, 名前, 組成の差, 許容)
    dd, la, fa, fs, hk = bm('e3')
    fr.append(('(1)', 'e3', max(c['frac_dev'](fa, fs, hk, S['e3'], (0.3, 0.4, 0.3), la)), c['TOL_FRAC']))
    # (5) 全層の流動化
    A, B, LA_R = (0.6, 0.3, 0.1), (0.1, 0.3, 0.6), 0.05
    phi = [(LA_R * a + (SD_REL - LA_R) * b) / SD_REL for a, b in zip(A, B)]
    V['phi'] = phi
    dd, la, fa, fs, hk = bm('r3')
    fr.append(('(5)', 'r3', max(c['frac_dev'](fa, fs, hk, S['r3'], phi, la)), c['TOL_FRAC']))
    npatch = (RI2 - RI1 + 1) * (RJ2 - RJ1 + 1)
    tot = c['class_totals'](S['r3'], la, fa, fs, hk)
    tot0 = [c['CSTAR'] * SD_REL * p * npatch for p in phi]
    led_tot = [('(5)', 'r3', max(abs(a - b) for a, b in zip(tot, tot0)))]
    # (6) 上半分の流動化
    rp = st('rp3')
    dd, la, fa, fs, hk = bm('rp3')
    exp_h = [c['CSTAR'] * (LA_R * a + (c['D_HALF'] - LA_R) * b) for a, b in zip(A, B)]
    V['exp_h'] = exp_h
    dh = dfa = 0.0
    for i in range(N):
        if c['in_patch'](i):
            dh = max(dh, max(abs(hk[k][i] - exp_h[k]) for k in range(3)))
            dfa = max(dfa, max(abs(fa[k][i] - B[k]) for k in range(3)), max(abs(fs[k][i] - B[k]) for k in range(3)))
    eq.append(('(6)', 'rp3', dh, c['TOL_EQ']))
    fr.append(('(6)', 'rp3', dfa, c['TOL_FRAC']))
    # (7) 境界から入る土石流
    CSF = (0.2, 0.3, 0.5)
    b3 = st('b3')
    dd, la, fa, fs, hk = bm('b3')
    bed, flow, txt = led('b3')
    tin = [flow[k][0] + flow[k][3] for k in (1, 2, 3)]
    fr.append(('(7)', T('b3 流入の比', 'b3 inflow'), max(abs(tin[k] / sum(tin) - CSF[k]) for k in range(3)), c['TOL_FRAC']))
    fr.append(('(7)', T('b3 堆積・流れ', 'b3 bed, flow'), max(c['frac_dev'](fa, fs, hk, b3, CSF, la)), c['TOL_FRAC']))
    V['b3_in'], V['b3_out'] = sum(tin), sum(flow[k][4] for k in (1, 2, 3))
    res = {}          # 名前 → 台帳の残差の最大
    res['b3'] = max(max(abs(bed[k][5]), abs(flow[k][5])) for k in (1, 2, 3))
    bed, flow, txt = led('bt3')
    res['bt3'] = max(max(abs(bed[k][5]), abs(flow[k][5])) for k in (1, 2, 3))
    V['bt3_in'] = [flow[k][0] + flow[k][3] for k in (1, 2, 3)]
    bed, flow, txt = led('m3')
    res['m3'] = max(max(abs(bed[k][5]), abs(flow[k][5])) for k in (1, 2, 3))
    # (4)・(11)・(12) 粒径階ごとの保存
    F0, FS0, LA_W = (0.2, 0.5, 0.3), (0.5, 0.3, 0.2), 0.004
    for tag, sd0 in (('w3', 0.3), ('tk3', 0.3), ('s3', 0.5), ('sel3', SD_E), ('sel3b', SD_E)):
        bed, flow, txt = led(tag)
        res[tag] = max(max(abs(bed[k][5]), abs(flow[k][5])) for k in (1, 2, 3))
        s = st(tag)
        dd, la, fa, fs, hk = bm(tag)
        tot = c['class_totals'](s, la, fa, fs, hk)
        tot0 = [c['CSTAR'] * (min(la, sd0) * F0[k] + (sd0 - min(la, sd0)) * FS0[k]) * N * DX * DX for k in range(3)]
        led_tot.append(('', tag, max(abs(a - b) for a, b in zip(tot, tot0))))
    bed, flow, txt = led('tkb3')
    res['tkb3'] = max(max(abs(bed[k][5]), abs(flow[k][5])) for k in (1, 2, 3))
    s = st('tkb3')
    dd, la, fa, fs, hk = bm('tkb3')
    tot = c['class_totals'](s, la, fa, fs, hk)
    JSOIL = int(YB / DX)
    tot0 = [c['CSTAR'] * (LA_W * F0[k] + (SD_SLOPE - LA_W) * FS0[k]) * NX * JSOIL * DX * DX for k in range(3)]
    led_tot.append(('(11)', 'tkb3', max(abs(a - b) for a, b in zip(tot, tot0))))
    # (9) 交互計算
    TOT0 = [c['CSTAR'] * (min(LA_W, 0.3) * F0[k] + (0.3 - min(LA_W, 0.3)) * FS0[k]) * N * DX * DX for k in range(3)]
    for tag, hc in (('alt2', None), ('alt3', 1)):
        s = st(tag)
        dd, la, fa, fs, hk = bm(tag)
        led_tot.append(('(9)', tag, max(abs(a - b) for a, b in zip(c['class_totals'](s, la, fa, fs, hk, hs_class=hc), TOT0))))
    V['res'], V['tot'] = res, led_tot
    # (10) 極薄の土層
    dd, la, fa, fs, hk = bm('film3')
    dsum = max(max(abs(sum(fa[k][i] for k in range(3)) - 1.0), abs(sum(fs[k][i] for k in range(3)) - 1.0))
               for i in range(N))
    fr.append(('(10)', 'film3', dsum, c['TOL_FRAC']))
    # (12) 動けない粒径階: 侵食だけを受けたセルの (侵食深, 表層の F3)
    DMAX = (1.0 - F0[2]) * LA_W / FS0[2]
    V['DMAX'], V['F0'], V['FS0'], V['LA_W'] = DMAX, F0, FS0, LA_W
    sel = {}
    for tag in ('sel3', 'sel3b'):
        s = st(tag)
        dd, la, fa, fs, hk = bm(tag)
        C30 = LA_W * F0[2] + (SD_E - LA_W) * FS0[2]
        dc3 = 0.0
        for i in range(N):
            sd = max(s['sd'][i], 0.0)
            le = min(la, sd)
            dc3 = max(dc3, abs(le * fa[2][i] + (sd - le) * fs[2][i] - C30))
        pts, dev = [], 0.0
        for i in range(N):
            ero = SD_E - s['sd'][i]
            if ero > 1.0e-9 and all(abs(fs[k][i] - FS0[k]) < 1.0e-15 for k in range(3)):
                pts.append((ero, fa[2][i]))
                dev = max(dev, abs(fa[2][i] - (F0[2] + FS0[2] * ero / LA_W)))
        sel[tag] = np.array(pts)
        eq.append(('(12)', tag, dc3, c['TOL_EQ']))
        fr.append(('(12)', tag, dev, c['TOL_FRAC']))
    V['sel'] = sel
    # (13) はじめの侵食速度(1 ステップ)
    KMOV = F0[0] + F0[1]
    JSTEEP = int(YB / DX)
    steep = [i for i in range(N) if i // NXc + 1 <= JSTEEP]
    p0 = st('selp0')
    d0, la0, fa0, fs0, hk0 = bm('selp0')
    e0 = np.array([SD_E - v for v in p0['sd']])
    V['KMOV'], V['steep'], V['e0'] = KMOV, steep, e0
    V['ep'] = {}
    for tag, kbulk, kcls in (('selp1', KMOV * KMOV, KMOV), ('selp2', KMOV, 1.0)):
        p1 = st(tag)
        d1, la1, fa1, fs1, hk1 = bm(tag)
        e1 = np.array([SD_E - v for v in p1['sd']])
        V['ep'][tag] = e1
        eq.append(('(13)', tag, max(abs(e1[i] - kbulk * e0[i]) for i in steep), c['TOL_EQ']))
        df3 = max(abs(fa1[2][i] - (LA_W * F0[2] + e1[i] * FS0[2]) / LA_W) for i in range(N))
        df1 = max(abs(fa1[0][i] - (LA_W * F0[0] - e1[i] * F0[0] / KMOV + e1[i] * FS0[0]) / LA_W) for i in range(N))
        fr.append(('(13)', tag, max(df3, df1), c['TOL_FRAC']))
    # (14)・(15) 判定の両極限
    same = st('sela0') == st('sela1') and bm('sela0') == bm('sela1')
    eq.append(('(14)', 'sela1 / sela0', 0.0 if same else float('nan'), c['TOL_EQ']))
    sa, sb = st('selb0'), st('selb1')
    da, la_a, faa, fsa, hka = bm('selb0')
    db, la_b, fab, fsb, hkb = bm('selb1')
    dst = max(c['maxdiff'](sa, sb), max(max(abs(x - y) for x, y in zip(p, q)) for p, q in zip(hka, hkb)))
    eq.append(('(15)', 'selb1 / selb0', dst, c['TOL_EQ']))
    V['eq'], V['fr'] = eq, fr
    return V


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 6.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[0.95, 2.0, 1.9], height_ratios=[1.0, 1.0], wspace=0.30, hspace=0.42)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[:, 2])
    LX, LY = NX * DX, NY * DX

    # (a) 平面
    a.set_title(T('(a) 平面(20 × 60 セル)', '(a) Plan (20 × 60 cells)'))
    F.rect(a, 0, 0, LX, YB, F.GROUND)
    F.rect(a, 0, YB, LX, LY - YB, '#f3f1ec')
    F.rect(a, RI1 - 1, RJ1 - 1, RI2 - RI1 + 1, RJ2 - RJ1 + 1, 'none', ec=F.TEXT, lw=1.0, zorder=3, hatch='///')
    a.plot([0, LX], [YB, YB], color=F.GROUND_LINE, lw=1.0, ls=(0, (4, 2)), zorder=3)
    for x in (0, LX):
        a.plot([x, x], [0, LY], color=F.WALL, lw=1.6, zorder=4)
    a.plot([0, LX], [0, 0], color=F.WALL, lw=1.6, zorder=4)
    a.plot([0, LX], [LY, LY], color=F.WALL, lw=1.6, zorder=4)
    i1, i2 = INFLOW_I
    a.plot([i1 - 1, i2], [0, 0], color=F.FLOW, lw=3.0, zorder=5)
    for x in np.arange(i1 - 0.5, i2, 1.0):
        F.arrow(a, (x, -4.0), (x, -0.3), lw=1.0)
    F.label(a, LX / 2, -4.4, T('b: 流入 6 セル\n%.0f m³/s、cs %.1f' % (Q_IN, CS_IN), 'b: inflow, 6 cells\n%.0f m³/s, cs %.1f' % (Q_IN, CS_IN)),
            ha='center', va='bottom', fontsize=7)
    for x in (4.0, 10.0, 16.0):
        F.arrow(a, (x, LY + 0.3), (x, LY + 3.6), lw=1.0)
    F.label(a, LX / 2, LY + 4.0, T('b だけ自由流出\n(ほかは閉領域)', 'free outflow in b only\n(others closed)'),
            ha='center', va='top', fontsize=7)
    F.label(a, LX / 2, (RJ1 + RJ2) / 2 - 0.5, T('崩壊域\n(r)', 'release\narea (r)'), ha='center', va='center', fontsize=7)
    F.label(a, LX / 2, 28.0, T('斜面\ntanθ = %.1f' % ST, 'slope\ntanθ = %.1f' % ST), ha='center', va='center', fontsize=7)
    F.label(a, LX / 2, YB - 0.4, T('遷緩点', 'slope break'), ha='center', va='bottom', fontsize=7)
    F.label(a, LX / 2, 49.0, T('平坦\n(b は勾配 %.1f)' % SB, 'flat\n(slope %.1f in b)' % SB), ha='center', va='center', fontsize=7)
    F.dim(a, (0, 56.5), (LX, 56.5), '20 m', fontsize=7)
    F.arrow(a, (LX + 1.6, 22.0), (LX + 1.6, 34.0), lw=1.2)
    F.note(a, LX + 2.4, 28.0, T('流れ', 'flow'), rotation=90, ha='left', va='center', color=F.TEXT, fontsize=7.5)
    F.dim(a, (-2.4, 0), (-2.4, YB), '40 m', fontsize=7, rotation=90)
    F.dim(a, (-2.4, YB), (-2.4, LY), '20 m', fontsize=7, rotation=90)
    a.set_xlim(-4.5, LX + 4.5)
    a.set_ylim(LY + 9.5, -9.0)
    a.set_aspect('equal')
    a.set_anchor('N')
    a.set_xticks([0, 10, 20])
    a.set_yticks([0, 20, 40, 60])
    a.set_xlabel('x (m)')
    a.set_ylabel(T('y (m)(北の辺 = 上流端から)', 'y (m) (from the north edge = upstream)'))
    for s in ('left', 'bottom'):
        a.spines[s].set_visible(False)

    # (b) 縦断
    b.set_title(T('(b) 縦断(地盤高)', '(b) Longitudinal profile (ground)'))
    yc = (np.arange(1, NY + 1) - 0.5) * DX
    b.plot(*F.steps(yc, [z_of(j) for j in range(1, NY + 1)]), color=F.SERIES[0], lw=1.4,
           label=T('雛形 e・r・s(z_slope.txt)', 'templates e, r, s (z_slope.txt)'))
    b.plot(*F.steps(yc, [zout_of(j) for j in range(1, NY + 1)]), color=F.SERIES[1], lw=1.4,
           label=T('雛形 b(z_out.txt)', 'template b (z_out.txt)'))
    b.axvline(YB, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    F.note(b, YB + 0.8, 8.0, T('遷緩点 y = %.0f m' % YB, 'slope break y = %.0f m' % YB), ha='left', va='top')
    F.note(b, 3.0, 4.5, T('tanθ = %.1f' % ST, 'tanθ = %.1f' % ST), ha='left', va='bottom', color=F.TEXT)
    F.note(b, 51.0, 2.4, T('勾配 %.1f(b)' % SB, 'slope %.1f (b)' % SB), ha='center', va='bottom', color=F.TEXT)
    F.note(b, 51.0, -1.2, T('平坦(e・r・s)', 'flat (e, r, s)'), ha='center', va='top', color=F.TEXT)
    b.set_xlim(0, NY * DX)
    b.set_ylim(-3.2, 19.0)
    b.set_xlabel('y (m)')
    b.set_ylabel('z (m)')
    b.legend(loc='upper right')
    F.grid(b)

    # (c) 土層厚
    c.set_title(T('(c) 土層厚(x = 10 m の列)', '(c) Soil depth (column at x = 10 m)'))
    sd_e = np.full(NY, SD_E)
    sd_s = np.full(NY, SD_S)
    sd_r = np.array([SD_REL if RJ1 <= j <= RJ2 else 0.0 for j in range(1, NY + 1)])
    sd_t = np.array([SD_SLOPE if (j - 0.5) * DX < YB else 0.0 for j in range(1, NY + 1)])
    c.plot(*F.steps(yc, sd_e), color=F.SERIES[0], lw=2.4, label=T('e: 一様 %.1f m・雨 200 mm/h' % SD_E,
                                                                  'e: uniform %.1f m, rain 200 mm/h' % SD_E))
    c.plot(*F.steps(yc, sd_s), color=F.SERIES[1], lw=1.4, label=T('s: 一様 %.1f m・雨 500 mm/h・浸透' % SD_S,
                                                                  's: uniform %.1f m, rain 500 mm/h, infiltration' % SD_S))
    c.plot(*F.steps(yc, sd_r), color=F.SERIES[2], lw=1.4, label=T('r: 崩壊域だけ %.0f m・t = 0 に流動化' % SD_REL,
                                                                  'r: %.0f m in the release area, released at t = 0' % SD_REL))
    c.plot(*F.steps(yc, sd_t), color=F.SERIES[3], lw=1.2, ls=(0, (4, 2)),
           label=T('tkb3: 斜面だけ %.1f m・雨 200 mm/h' % SD_SLOPE, 'tkb3: %.1f m on the slope only, rain 200 mm/h' % SD_SLOPE))
    F.note(c, 41.0, 0.06, T('b: 土層なし(全域 0)', 'b: no soil (0 everywhere)'), ha='left', va='bottom', color=F.TEXT)
    c.axvline(YB, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    c.set_xlim(0, NY * DX)
    c.set_ylim(-0.05, 1.55)
    c.set_xlabel('y (m)')
    c.set_ylabel(T('土層厚 $s_d$ (m)', 'soil depth $s_d$ (m)'))
    c.legend(loc='upper right', fontsize=7.2)
    F.grid(c)

    # (d) セルの柱の模式図
    d.set_title(T('(d) 1 つのセルの土砂(模式図)', '(d) Sediment in one cell (schematic)'))
    x0, w = 0.3, 3.4
    fsub, fex, hsk = (0.5, 0.3, 0.2), (0.2, 0.5, 0.3), (0.5, 0.7, 0.4)
    ys0, ys1, ye1, yw1 = 3.4, 6.2, 7.2, 9.6

    def stripes(y0, y1, fr):
        xx = x0
        for k, f in enumerate(fr):
            F.rect(d, xx, y0, w * f, y1 - y0, F.SERIES[k], alpha=0.55, zorder=2)
            xx += w * f
        F.rect(d, x0, y0, w, y1 - y0, 'none', ec=F.GROUND_LINE, lw=0.8, zorder=3)

    stripes(ys0, ys1, fsub)
    stripes(ys1, ye1, fex)
    F.rect(d, x0, ye1, w, yw1 - ye1, F.WATER, zorder=1)
    xs = x0 + w - 0.95
    yy = ye1
    for k, hk in enumerate(hsk):
        F.rect(d, xs, yy, 0.7, hk, F.SERIES[k], alpha=0.9, zorder=2, ec='white', lw=0.6)
        yy += hk
    F.label(d, x0 + 1.25, (ys0 + ys1) / 2, T('下層\n組成 $f_k$', 'substrate\n$f_k$'), ha='center', va='center', fontsize=7.5)
    F.label(d, x0 + 1.25, (ys1 + ye1) / 2, T('交換層 $L_a$、$F_k$', 'exchange $L_a$, $F_k$'), ha='center', va='center',
            fontsize=7.2)
    F.label(d, x0 + 1.0, ye1 + 1.2, T('水 $h$', 'water $h$'), ha='center', va='center', fontsize=7.5)
    F.note(d, xs + 0.35, yy + 0.1, '$h_{s,k}$', ha='center', va='bottom', color=F.TEXT, fontsize=8)
    F.note(d, x0, 2.5, T('色は粒径階', 'size class'), ha='left', va='center')
    for k in range(3):
        F.rect(d, x0 + 2.35 + 0.65 * k, 2.35, 0.3, 0.3, F.SERIES[k], alpha=0.75)
        F.note(d, x0 + 2.7 + 0.65 * k, 2.5, str(k + 1), ha='left', va='center', color=F.TEXT, fontsize=7.5)
    tx = 4.25
    items = [
        (9.75, T('流れの土砂は粒径階ごとの柱\n$h_{s,k}$(和 $h_s$)で運ぶ', 'the solids of the flow are carried\nas class columns $h_{s,k}$ (sum $h_s$)')),
        (8.15, T('侵食 $\\Delta h_s > 0$: 上から厚さ $e$ を\n交換層 → 下層の順に取り、その\n組成で流れへ', 'erosion $\\Delta h_s > 0$: depth $e$ from\nthe top, exchange layer first, with\nits composition')),
        (6.55, T('堆積 $\\Delta h_s < 0$: 流れの組成\n$h_{s,k}/h_s$ で交換層へ', 'deposition $\\Delta h_s < 0$: with the\nflow composition $h_{s,k}/h_s$')),
        (4.95, T('流動化(深さ $D$): 柱の組成\n$\\{L_a A_k + (D - L_a) B_k\\}/D$', 'fluidisation (depth $D$): the\ncolumn $\\{L_a A_k + (D - L_a) B_k\\}/D$')),
        (3.35, T('$f_{\\rm dbsel}$ = 1・2: 侵食を動ける\n粒径階だけに($K_3 F_k$・$F_k$ 倍)', '$f_{\\rm dbsel}$ = 1, 2: erosion of the\nmovable classes only ($K_3 F_k$, $F_k$)')),
    ]
    for yv, txt in items:
        d.plot([tx - 0.25], [yv - 0.22], marker='o', ms=3, color=F.TEXT2)
        F.note(d, tx, yv, txt, ha='left', va='top', color=F.TEXT, fontsize=7.3, linespacing=1.35)
    d.set_xlim(0, 10.2)
    d.set_ylim(1.2, 10.2)
    d.set_xticks([])
    d.set_yticks([])
    for s in ('left', 'bottom'):
        d.spines[s].set_visible(False)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果: f_dbsel
def result_select(V):
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.6)
    fig.subplots_adjust(wspace=0.26)
    F0, FS0, LA_W, DMAX = V['F0'], V['FS0'], V['LA_W'], V['DMAX']
    a.set_title(T('(a) 動けない粒径階 3(1 m)の表層の割合', '(a) Surface fraction of the immobile class 3 (1 m)'))
    xx = np.linspace(0.0, DMAX * 1e3, 50)
    a.plot(xx, F0[2] + FS0[2] * xx * 1e-3 / LA_W, color=F.THEORY, lw=1.0, zorder=2,
           label=T('式 $F_3 = F_3(0) + f_3\\Delta/L_a$', 'formula $F_3 = F_3(0) + f_3\\Delta/L_a$'))
    a.axvline(DMAX * 1e3, color=F.THEORY, lw=0.8, ls=(0, (4, 2)), zorder=2)
    F.note(a, DMAX * 1e3 - 0.2, 0.62, T('上限 $(1 - F_3(0))L_a/f_3$\n= %.0f mm' % (DMAX * 1e3),
                                        'limit $(1 - F_3(0))L_a/f_3$\n= %.0f mm' % (DMAX * 1e3)), ha='right', va='center')
    for k, (tag, lab) in enumerate((('sel3', T('sel3($f_{\\rm dbsel}$ = 1)', 'sel3 ($f_{\\rm dbsel}$ = 1)')),
                                    ('sel3b', T('sel3b($f_{\\rm dbsel}$ = 2)', 'sel3b ($f_{\\rm dbsel}$ = 2)')))):
        p = V['sel'][tag]
        a.plot(p[:, 0] * 1e3, p[:, 1], ls='none', marker='o', ms=3.4, mfc='none', mec=F.SERIES[k], mew=0.8, zorder=3 + k,
               label=T('%s:%d セル' % (lab, len(p)), '%s: %d cells' % (lab, len(p))))
    x1 = max(V['sel']['sel3'][:, 0].max(), V['sel']['sel3b'][:, 0].max()) * 1e3
    ins = a.inset_axes([0.08, 0.50, 0.40, 0.40])
    for k, tag in enumerate(('sel3', 'sel3b')):
        p = V['sel'][tag]
        ins.plot(p[:, 0] * 1e3, p[:, 1], ls='none', marker='o', ms=3.0, mfc='none', mec=F.SERIES[k], mew=0.7)
    ins.plot(xx, F0[2] + FS0[2] * xx * 1e-3 / LA_W, color=F.THEORY, lw=0.9)
    ins.axvline(DMAX * 1e3, color=F.THEORY, lw=0.8, ls=(0, (4, 2)))
    ins.set_xlim(12.9, 14.1)
    ins.set_ylim(0.88, 1.005)
    ins.tick_params(labelsize=7)
    ins.set_title(T('侵食深 12.9〜14.1 mm を拡大', 'zoom: erosion 12.9 to 14.1 mm'), fontsize=7.5)
    F.grid(ins)
    a.set_xlim(0, DMAX * 1e3 + 0.6)
    a.set_ylim(0.25, 1.05)
    a.set_xlabel(T('侵食深 Δ (mm)(30 s、侵食だけを受けたセル)', 'erosion depth Δ (mm) (30 s, cells with erosion only)'))
    a.set_ylabel(T('交換層の割合 $F_3$', 'exchange-layer fraction $F_3$'))
    a.legend(loc='lower right')
    F.grid(a)
    del x1

    b.set_title(T('(b) 1 ステップの侵食深(斜面のセル)', '(b) Erosion in one step (slope cells)'))
    e0 = V['e0'][V['steep']]
    K = V['KMOV']
    xs = np.array([e0.min() * 0.8, e0.max() * 1.25])
    for k, (tag, kb, lab) in enumerate((('selp1', K * K, T('selp1($f_{\\rm dbsel}$ = 1)', 'selp1 ($f_{\\rm dbsel}$ = 1)')),
                                        ('selp2', K, T('selp2($f_{\\rm dbsel}$ = 2)', 'selp2 ($f_{\\rm dbsel}$ = 2)')))):
        e1 = V['ep'][tag][V['steep']]
        b.plot(e0 * 1e3, e1 * 1e3, ls='none', marker='o', ms=3.2, mfc='none', mec=F.SERIES[k], mew=0.7, zorder=3 + k, label=lab)
    b.plot(xs * 1e3, K * K * xs * 1e3, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), zorder=2,
           label=T('$K_3^2$ 倍($K_3$ = %.1f)' % K, '$K_3^2$ times ($K_3$ = %.1f)' % K))
    b.plot(xs * 1e3, K * xs * 1e3, color=F.THEORY, lw=0.9, zorder=2, label=T('$K_3$ 倍', '$K_3$ times'))
    b.plot(xs * 1e3, xs * 1e3, color=F.TEXT2, lw=0.6, ls=':', zorder=1, label=T('1 倍(選ばない)', 'equal (size-blind)'))
    b.set_xscale('log')
    b.set_yscale('log')
    b.set_xlim(xs[0] * 1e3, xs[1] * 1e3)
    b.set_ylim(xs[0] * 1e3 * 0.4, xs[1] * 1e3)
    b.set_xlabel(T('粒径を選ばない selp0 の侵食深 (mm)', 'erosion of the size-blind selp0 (mm)'))
    b.set_ylabel(T('選ぶ構成の侵食深 (mm)', 'erosion with the selection (mm)'))
    b.legend(loc='upper left')
    F.grid(b)
    F.save(fig, 'result_select.webp')


# ---------------------------------------------------------------- 結果: 地図
def result_maps(V):
    fig, ax = F.figure(1, 4, width=11.0, height=6.2)
    fig.subplots_adjust(wspace=0.5)
    S, z0 = V['S'], V['z0']
    LX, LY = NX * DX, NY * DX

    def grid2(v):
        return np.asarray(v, float).reshape(NY, NX)

    maps = [
        (T('(a) e1 の地形の変化\n(30 s)', '(a) Bed change of e1\n(30 s)'), grid2(S['e1']['z']) - grid2(z0), 1e3, 3.0, 'mm'),
        (T('(b) m3 − e1\n(MUSCL・札つき)', '(b) m3 − e1\n(MUSCL, labelled)'), grid2(S['m3']['z']) - grid2(S['e1']['z']), 1e6, 10.0,
         'µm'),
        (T('(c) r1 の地形の変化\n(20 s)', '(c) Bed change of r1\n(20 s)'), grid2(S['r1']['z']) - grid2(z0), 1.0, 1.0, 'm'),
        (T('(d) r3 − r1\n(20 s。判定しない)', '(d) r3 − r1\n(20 s, not judged)'), grid2(S['r3']['z']) - grid2(S['r1']['z']), 1e14, 2.0,
         '1e-14 m'),
    ]
    for k, (a, (title, arr, scale, lim, unit)) in enumerate(zip(ax, maps)):
        im = a.imshow(arr * scale, cmap='RdBu_r', vmin=-lim, vmax=lim, extent=[0, LX, LY, 0], origin='upper',
                      interpolation='nearest')
        a.plot([0, LX], [YB, YB], color=F.TEXT2, lw=0.7, ls=(0, (4, 2)))
        if k >= 2:
            F.rect(a, RI1 - 1, RJ1 - 1, RI2 - RI1 + 1, RJ2 - RJ1 + 1, 'none', ec=F.TEXT, lw=0.8, zorder=3)
        j, i = np.unravel_index(np.abs(arr).argmax(), arr.shape)
        if k in (1, 3):
            a.plot([i + 0.5], [j + 0.5], marker='o', ms=7, mfc='none', mec=F.TEXT, mew=1.0)
            F.label(a, LX / 2, 54.0, T('最大 %.2e m\n(行 %d・列 %d)' % (np.abs(arr).max(), j + 1, i + 1),
                                       'max %.2e m\n(row %d, column %d)' % (np.abs(arr).max(), j + 1, i + 1)),
                    ha='center', va='center', fontsize=7.5)
        else:
            fmt = '%.2e' if np.abs(arr).max() < 0.01 else '%.2f'
            F.label(a, LX / 2, 54.0, T(('最小 %s m\n最大 %s m' % (fmt, fmt)) % (arr.min(), arr.max()),
                                       ('min %s m\nmax %s m' % (fmt, fmt)) % (arr.min(), arr.max())),
                    ha='center', va='center', fontsize=7.5)
        a.set_title(title, fontsize=9)
        a.set_xlim(0, LX)
        a.set_ylim(LY, 0)
        a.set_xticks([0, 10, 20])
        a.set_yticks([0, 20, 40, 60])
        a.set_xlabel('x (m)')
        if k == 0:
            a.set_ylabel('y (m)')
        cb = fig.colorbar(im, ax=a, orientation='horizontal', fraction=0.035, pad=0.09, aspect=14)
        cb.set_label(unit, fontsize=8)
        cb.ax.tick_params(labelsize=7)
    F.save(fig, 'result_maps.webp')


# ---------------------------------------------------------------- 結果: 判定の値
FLOOR = 1e-22


def bars(a, rows, title, ylabel, unit_tol=True):
    x = np.arange(len(rows))
    vals = [r[2] for r in rows]
    shown = [max(v, FLOOR) for v in vals]
    a.bar(x, shown, color=F.SERIES[0], width=0.6, zorder=3)
    for k, r in enumerate(rows):
        a.plot([x[k] - 0.38, x[k] + 0.38], [r[3], r[3]], color=F.THEORY, lw=1.6, zorder=4,
               label=T('許容', 'tolerance') if k == 0 else None)
        if vals[k] == 0.0:
            F.note(a, x[k], FLOOR * 2.2, '0', ha='center', va='bottom', color=F.TEXT, fontsize=7.5)
        elif vals[k] < FLOOR:
            F.note(a, x[k], FLOOR * 2.2, '%.1e' % vals[k], ha='center', va='bottom', color=F.TEXT, fontsize=7, rotation=90)
    a.set_xticks(x)
    a.set_xticklabels(['%s %s' % (r[0], r[1]) for r in rows], rotation=90, ha='right', va='center',
                      rotation_mode='anchor', fontsize=7.5)
    a.set_yscale('log')
    a.set_title(title)
    a.set_ylabel(ylabel)
    F.grid(a, axis='y')


def result_checks(V):
    fig, (a, b, c) = F.figure(1, 3, width=11.0, height=4.8)
    fig.subplots_adjust(wspace=0.42)
    bars(a, V['eq'], T('(a) 一致の判定', '(a) Agreement checks'), T('差の最大 (m)', 'largest difference (m)'))
    a.set_ylim(FLOOR * 0.5, 1.0)
    a.legend(loc='upper right')
    bars(b, V['fr'], T('(b) 組成の判定', '(b) Composition checks'), T('差の最大', 'largest difference'))
    b.set_ylim(FLOOR * 0.5, 1e-6)
    b.legend(loc='upper right')
    # (c) 粒径階ごとの台帳の残差と、保存から数えた総量の差
    res, tot = V['res'], {r[1]: r[2] for r in V['tot']}
    names = ['m3', 'w3', 'tk3', 's3', 'tkb3', 'sel3', 'sel3b', 'b3', 'bt3', 'r3', 'alt2', 'alt3']
    x = np.arange(len(names))
    rv = [res.get(n, np.nan) for n in names]
    tv = [tot.get(n, np.nan) for n in names]
    h1 = c.bar(x, [v if v == v else 0.0 for v in rv], color=F.SERIES[0], width=0.6, zorder=3,
               label=T('台帳の残差(河床・流れ)', 'ledger residual (bed, flow)'))
    h2, = c.plot(x, tv, ls='none', marker='D', ms=5, color=F.SERIES[1], mec='white', mew=0.6, zorder=4,
                 label=T('総量の差(保存から)', 'total from the save − initial'))
    h3 = c.axhline(CK['TOL_LED'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2, label=T('許容 1e-9 m³', 'tolerance 1e-9 m³'))
    c.set_xticks(x)
    c.set_xticklabels(names, rotation=90, ha='right', va='center', rotation_mode='anchor', fontsize=7.5)
    c.set_yscale('log')
    c.set_ylim(1e-16, 1e-6)
    c.set_title(T('(c) 粒径階ごとの収支', '(c) Balance of each class'))
    c.set_ylabel('m³')
    c.legend(handles=[h1, h2, h3], loc='upper left', fontsize=7.2)
    F.grid(c, axis='y')
    F.save(fig, 'result_checks.webp')


if __name__ == '__main__':
    V = values()
    if '-v' in sys.argv[1:]:
        print('dz_max', V['dz_max'])
        for r in V['eq']:
            print('eq  %-5s %-14s %.2e  (tol %.1e)' % r)
        for r in V['fr']:
            print('fr  %-5s %-14s %.2e  (tol %.1e)' % r)
        for k, v in V['res'].items():
            print('res %-6s %.2e' % (k, v))
        for r in V['tot']:
            print('tot %-5s %-6s %.2e' % r)
        print('b3 in %.6f out %.4f; bt3 in %s' % (V['b3_in'], V['b3_out'], ['%.4f' % v for v in V['bt3_in']]))
        for tag, p in V['sel'].items():
            print(tag, 'n', len(p), 'max ero %.6f' % p[:, 0].max(), 'max F3 %.4f' % p[:, 1].max())
        print('phi', V['phi'], 'exp_h', V['exp_h'])
        sys.exit(0)
    setup()
    result_select(V)
    result_maps(V)
    result_checks(V)
