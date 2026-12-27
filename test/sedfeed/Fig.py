#!/usr/bin/env python3
"""test/sedfeed の図: 直線水路の区間流入への給砂(容量給砂・掃流砂の源泉・浮遊砂の平衡濃度)と土砂の台帳。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_bed.webp・figs/result_ledger.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)から描く。結果図は ./Run.sh の結果を読み、検定(Check_sedfeed.py)と同じ量を
描く: 河床の変化は result_<構成>/Z*.txt(水路の 5 行の平均)と save_<構成>/state.dat の z、開境界の正味の流出と
給砂の量は Screen_<構成>.log(Run.sh が残す画面出力。検定 7 も読む)、浮遊砂の濃度は save_cseq/state.dat の
水深・浮遊土砂と result_cseq/V9998.txt(どちらも終了時)。
しきい値と係数は Check_sedfeed.py の定数の行から読む(Check は import すると判定を回すので import しない)。
"""
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import (NX, NY, DX, W, J1, J2, S, N, Z0, BANK, H0, Q_UNIT, X1, X2,  # noqa: E402
                       SD0, N_FIX, TURN_I, TURN_J1)


def check_constants():
    """Check_sedfeed.py の定数の行(しきい値・空隙率・給砂量・浮遊砂の係数)だけを読む。"""
    ns = {}
    for line in open(os.path.join(HERE, 'Check_sedfeed.py'), encoding='utf-8'):
        if re.match(r'^(DZ_NOFEED|LAMBDA|ESA)\b', line):
            exec(line, ns)
    return ns


C = check_constants()
LAM = C['LAMBDA']
FED = C['QB'] * C['TT_QB'] * C['MORFAC_QB']          # inflow_qb の給砂の総量 (m3)
Q_IN = Q_UNIT * W * DX                                # 区間流入の流量 (m3/s)
FEEDS = ('nofeed', 'feed1', 'feed05')
COL = {'nofeed': F.SERIES[0], 'feed1': F.SERIES[1], 'feed05': F.SERIES[2], 'nofeed_creep': F.SERIES[3]}
NAME = {'nofeed': T('nofeed(無給砂)', 'nofeed (no feed)'),
        'feed1': T('feed1(容量給砂 倍率 1)', 'feed1 (capacity feed, factor 1)'),
        'feed05': T('feed05(倍率 0.5)', 'feed05 (factor 0.5)'),
        'nofeed_creep': T('nofeed_creep(nofeed と重なる)', 'nofeed_creep (on top of nofeed)')}


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    payload = f.read(n)
    assert struct.unpack('<i', f.read(4))[0] == n, 'record marker mismatch'
    return payload


def read_rle(f, ntot):
    """state.dat の RLE 配列(Check_sedfeed.py の read_rle_array と同じ形式)。"""
    n, nrun = struct.unpack('<2q', read_rec(f))
    assert n == ntot
    runs = struct.unpack('<%dq' % (2 * nrun), read_rec(f))
    raw = read_rec(f)
    packed = struct.unpack('<%dd' % (len(raw) // 8), raw)
    out = np.zeros(n)
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def state(tag, n):
    """save_<tag>/state.dat の n 番目の配列(並びは h, z, hrs, hg, sd, hs。行 = j、北から)。"""
    with open(os.path.join(HERE, 'save_%s' % tag, 'state.dat'), 'rb') as f:
        for _ in range(n):
            a = read_rle(f, NX * NY)
    return a.reshape(NY, NX)


def state_z(tag):
    """save_<tag>/state.dat の河床 z。"""
    return state(tag, 2)


def txt(tag, name, k):
    return np.loadtxt(os.path.join(HERE, 'result_%s' % tag, '%s%04d.txt' % (name, k)))


def z_init(name='zinit.txt'):
    return np.loadtxt(os.path.join(HERE, name))


def profile(dz):
    """水路の 5 行(J1〜J2)の平均(Check_sedfeed.py の channel_profile)。"""
    return dz[J1 - 1:J2].mean(axis=0)


def screen(tag, key):
    """Screen_<tag>.log の終了時の行の値 (m3)。key: net(開境界の正味の流出)・cap(容量給砂の供給)。"""
    pat = {'net': r'open boundaries \(out - in\)\s+(\S+) m3',
           'cap': r'capacity feed \(fluv_bcfeed\) supplied\s+(\S+) m3'}[key]
    log = open(os.path.join(HERE, 'Screen_%s.log' % tag), encoding='utf-8', errors='replace').read()
    return sum(float(v) for v in re.findall(pat, log))


def ycell(j):
    """行 j(北から)の南の縁の y(南端から)。"""
    return (NY - j) * DX


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.9, 1.3], width_ratios=[0.9, 1.4, 1.0], hspace=0.42, wspace=0.36)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])
    L, Wd = NX * DX, NY * DX
    y0, y1 = ycell(J2), ycell(J1) + DX              # 水路 y = 6〜11 m(行 6〜10)
    ym = (y0 + y1) / 2

    # (a) 平面(北が上。縦を誇張)
    F.rect(a, 0, 0, L, y0, F.HIGH)
    F.rect(a, 0, y1, L, Wd - y1, F.HIGH)
    F.rect(a, 0, y0, L, y1 - y0, F.WATER)
    F.rect(a, L - N_FIX * DX, 0, N_FIX * DX, Wd, F.WALL, zorder=2)
    F.rect(a, X1 * DX, y0, (X2 - X1) * DX, y1 - y0, 'none', ec=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=3)
    F.rect(a, 0, y0, DX, y1 - y0, F.THEORY, zorder=3)
    F.label(a, (X1 + X2) / 2 * DX, y1 + 0.6, T('判定 2 の区間 x = %d〜%d m' % (X1, X2), 'window of check 2, x = %d–%d m' % (X1, X2)),
            ha='center', va='bottom')
    F.label(a, 4, y0 - 0.5, T('入口セル(列 1。判定 1〜3・5)', 'inlet cells (column 1; checks 1–3, 5)'), ha='left', va='top')
    F.label(a, 150, ym, T('水路: 幅 %d m(%d セル)、勾配 %.3f、n = %.2f、土層厚 %.0f m の可動床' % (W, W, S, N, SD0),
                          'channel: %d m wide (%d cells), slope %.3f, n = %.2f, mobile bed with %.0f m of soil' % (W, W, S, N, SD0)),
            ha='center', va='center')
    F.label(a, 150, 2.6, T('河岸: 河床 + %.0f m の乾いた地盤(北 %d 行・南 %d 行)' % (BANK, J1 - 1, NY - J2),
                           'banks: dry ground at bed + %.0f m (%d rows north, %d rows south)' % (BANK, J1 - 1, NY - J2)),
            ha='center', va='center')
    F.label(a, L - N_FIX * DX - 2, 13.6, T('侵食しない床(東の %d 列。土層厚 0)→' % N_FIX,
                                           'non-erodible bed (last %d columns, no soil) →' % N_FIX), ha='right', va='center')
    F.arrow(a, (-44, ym), (-1.5, ym))
    F.label(a, -48, y1 + 0.5, T('区間流入\nQ = %.2f m³/s' % Q_IN, 'segment inflow\nQ = %.2f m³/s' % Q_IN), ha='left', va='bottom')
    F.arrow(a, (L + 1.5, ym), (L + 54, ym))
    F.label(a, L + 58, y1 + 0.5, T('自由流出\n(qb・qbturn は壁)', 'free outflow\n(wall in qb, qbturn)'), ha='right', va='bottom')
    a.set_xlim(-50, L + 60)
    a.set_xticks(np.arange(0, L + 1, 50))
    a.set_ylim(-0.5, Wd + 0.5)
    a.set_yticks([0, y0, y1, Wd])
    a.set_ylabel('y (m)')
    a.set_xlabel(T('x (m)  ― Δx = Δy = %.0f m。西(左)が高い' % DX, 'x (m)  ― Δx = Δy = %.0f m; higher in the west (left)' % DX))
    a.set_title(T('(a) 平面(北が上。縦を誇張)', '(a) Plan (north up; vertical scale exaggerated)'))

    # (b) 入口の拡大(qbturn の高い地盤)
    xs, xe, js, je = 0, 7, 2, 14
    for j in range(js, je + 1):
        yb = ycell(j)
        for i in range(xs + 1, xe + 1):
            wet = J1 <= j <= J2
            col = F.WATER if wet else F.HIGH
            if i == TURN_I and TURN_J1 <= j <= J2:
                col = F.HIGH
            F.rect(b, i - 1, yb, DX, DX, col, zorder=1)
    F.cellgrid(b, xs, xe, ycell(je), ycell(js) + DX, color='white', lw=0.8)
    F.rect(b, (TURN_I - 1) * DX, ycell(J2), DX, (J2 - TURN_J1 + 1) * DX, 'none', ec=F.WALL, lw=1.4, zorder=4)
    F.rect(b, 0, y0, DX, y1 - y0, 'none', ec=F.THEORY, lw=1.4, zorder=4)
    for j in range(J1, J2 + 1):
        yc = ycell(j) + DX / 2
        F.arrow(b, (-1.4, yc), (-0.08, yc), lw=1.2)
    F.arrow(b, (0.5, ycell(J2) + 0.5), (0.5, ycell(TURN_J1 - 1) + 0.15), lw=1.2)
    F.arrow(b, (0.6, ycell(TURN_J1 - 1) + 0.5), (TURN_I + 0.6, ycell(TURN_J1 - 1) + 0.5), lw=1.2)
    F.label(b, TURN_I + 0.2, ycell(J2) + 0.4, T('← qbturn だけ\n+%.0f m の地盤' % BANK, '← qbturn only:\nground + %.0f m' % BANK),
            ha='left', va='bottom')
    F.label(b, 2.2, ycell(J1) + 1.25, T('qbturn の流れは\n北の 2 行へ曲がる', 'qbturn: the flow turns\nto the 2 rows north'),
            ha='left', va='bottom')
    F.label(b, -1.5, ycell(J2) - 0.5, T('流入セル(列 1)\nQb を 5 つに等分', 'inflow cells (column 1),\nQb split into 5'),
            ha='left', va='top')
    b.set_xlim(-1.6, xe)
    b.set_ylim(ycell(je), ycell(js) + DX)
    b.set_aspect('equal')
    b.set_xticks(range(0, xe + 1))
    b.set_yticks([ycell(J2), ycell(J1) + DX])
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 入口の拡大(qb・qbturn)', '(b) Inlet close-up (qb, qbturn)'))

    # (c) 縦断(水路の中心)
    xc = (np.arange(NX) + 0.5) * DX
    zb = Z0 - S * xc
    sd = np.where(np.arange(1, NX + 1) > NX - N_FIX, 0.0, SD0)
    xs_, zs = F.steps(xc, zb)
    _, sds = F.steps(xc, sd)
    c.fill_between(xs_, zs - sds, zs, color=F.GROUND, lw=0, zorder=1)
    c.plot(xs_, zs - sds, color=F.GROUND_LINE, lw=0.8, ls=(0, (3, 2)), zorder=2)
    c.fill_between(xs_, zs, zs + H0, color=F.WATER, lw=0, zorder=1)
    c.plot(xs_, zs + H0, color=F.WATER_LINE, lw=1.2, zorder=3)
    c.plot(xs_, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.axvspan(X1 * DX, X2 * DX, color=F.WINDOW, lw=0, zorder=0)
    xd = 200.0
    F.dim(c, (xd, Z0 - S * xd), (xd, Z0 - S * xd + H0), T('等流水深 %.1f m' % H0, 'uniform depth %.1f m' % H0),
          offset=(3, 0.0), ha='left')
    F.dim(c, (60, Z0 - S * 60 - SD0), (60, Z0 - S * 60), T('土層厚 %.0f m' % SD0, 'soil %.0f m' % SD0), offset=(3, 0.0), ha='left')
    F.note(c, (X1 + X2) / 2 * DX, Z0 + 0.62, T('判定 2 の区間', 'window of check 2'), ha='center', va='bottom')
    F.label(c, 150, Z0 - 2.55, T('土層の底(これより下は侵食しない)', 'bottom of the soil (no erosion below)'), ha='center', va='center')
    F.label(c, L - 6, Z0 - S * L - 0.55, T('東の %d 列は土層厚 0 →' % N_FIX, 'last %d columns: no soil →' % N_FIX),
            ha='right', va='top')
    c.set_xlim(0, L)
    c.set_ylim(Z0 - S * L - SD0 - 0.4, Z0 + 1.0)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('高さ (m)', 'elevation (m)'))
    c.set_title(T('(c) 縦断(水路の中心。初期)', '(c) Long profile (channel centre; initial)'))
    F.grid(c)

    # (d) 横断(北が左)。高さは水路の河床から
    jj = np.arange(1, NY + 1)
    yc = (jj - 0.5) * DX
    zr = np.where((jj >= J1) & (jj <= J2), 0.0, BANK)
    eta = np.where((jj >= J1) & (jj <= J2), H0, zr)
    F.section(d, yc, zr, eta, zmin=-SD0 - 0.4)
    xs2, zs2 = F.steps(yc, zr - SD0)
    d.plot(xs2, zs2, color=F.GROUND_LINE, lw=0.8, ls=(0, (3, 2)), zorder=4)
    F.dim(d, ((J1 - 1) * DX, H0 + 0.35), (J2 * DX, H0 + 0.35), '%d m' % (W * DX), offset=(0, 0.0))
    F.dim(d, ((J2 + 2.5) * DX, 0), ((J2 + 2.5) * DX, BANK), '%.0f m' % BANK, offset=(0.9, 0.0), ha='left')
    F.dim(d, ((J1 + 1.5) * DX, -SD0), ((J1 + 1.5) * DX, 0), T('土層 %.0f m' % SD0, 'soil %.0f m' % SD0), offset=(0.5, 0.0), ha='left')
    F.note(d, (J1 + J2) / 2 * DX - 0.5, H0 / 2, '%.1f m' % H0, ha='center', va='center', color=F.TEXT)
    F.note(d, 0.3, 0.07, T('土層の底', 'soil bottom'), ha='left', va='bottom')
    d.set_xlim(0, NY * DX)
    d.set_ylim(-SD0 - 0.4, BANK + 0.6)
    d.set_xticks([0, (J1 - 1) * DX, J2 * DX, NY * DX])
    d.set_xticklabels([T('北 0', 'N 0'), '%d' % ((J1 - 1) * DX), '%d' % (J2 * DX), T('%d 南' % (NY * DX), '%d S' % (NY * DX))])
    d.set_xlabel(T('北端からの距離 (m)', 'distance from the north edge (m)'))
    d.set_ylabel(T('水路の河床からの高さ (m)', 'height above the channel bed (m)'))
    d.set_title(T('(d) 横断(北が左)', '(d) Cross-section (north on the left)'))
    F.save(fig, 'setup.webp')


def result_bed():
    fig, (a, b, c) = F.figure(1, 3, width=11.8, height=4.0, gridspec_kw=dict(width_ratios=[1.55, 1.0, 1.05]))
    z0 = z_init()
    xc = (np.arange(NX) + 0.5) * DX
    tol = C['DZ_FEED1']

    # (a) 終了時(1800 s)の河床の変化の縦断(水路の 5 行の平均)
    a.axvspan(X1 * DX, X2 * DX, color=F.WINDOW, lw=0, zorder=0)
    a.fill_between([X1 * DX, X2 * DX], -tol, tol, color=F.BAND, lw=0, zorder=0.5,
                   label=T('判定 2 の許容(区間平均 |Δz| < %.2f m)' % tol, 'check 2 tolerance (window mean |Δz| < %.2f m)' % tol))
    style = {'nofeed': dict(lw=1.4), 'feed1': dict(lw=1.4), 'feed05': dict(lw=1.2, ls=(0, (4, 2)))}
    for tag in FEEDS:
        p = profile(txt(tag, 'Z', 3) - z0)
        m = np.abs(p[X1:X2]).mean()
        a.plot(*F.steps(xc, p), color=COL[tag], zorder=3, **style[tag],
               label=NAME[tag] + T('  区間平均 |Δz| %.4f m' % m, '  window mean |Δz| %.4f m' % m))
    a.axhline(0, color=F.TEXT2, lw=0.6, zorder=1)
    F.note(a, 292, -0.2, T('下流端の 2 セル周期の\nでこぼこ(判定の外)', '2-cell bumps near\nthe outlet (not judged)'),
           ha='right', va='center')
    a.set_xlim(0, NX * DX)
    a.set_ylim(-0.5, 0.06)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('河床の変化 Δz (m)(水路の 5 行の平均)', 'bed change Δz (m) (mean of the 5 channel rows)'))
    a.set_title(T('(a) 終了時(30 分)の河床の変化', '(a) Bed change at the end (30 min)'))
    a.legend(loc='lower right', bbox_to_anchor=(0.97, 0.02))
    F.grid(a)

    # (b) 入口セルの河床の変化の時間変化
    tmin = np.arange(4) * 10.0
    for tag in FEEDS + ('nofeed_creep',):
        v = [profile(txt(tag, 'Z', k) - z0)[0] for k in range(4)]
        if tag == 'nofeed_creep':
            b.plot(tmin, v, color=COL[tag], lw=0, marker='x', ms=7, mew=1.4, label=NAME[tag], zorder=4)
        else:
            b.plot(tmin, v, color=COL[tag], lw=1.4, marker='o', ms=4, label=NAME[tag], zorder=3,
                   ls=style[tag].get('ls', '-'))
    b.axhline(-C['DZ_NOFEED'], color=F.THEORY, lw=0.9, ls=(0, (4, 2)), zorder=2)
    F.note(b, 37.5, -C['DZ_NOFEED'] - 0.01, T('判定 1: 無給砂は −%.1f m より下' % C['DZ_NOFEED'],
                                              'check 1: no feed below −%.1f m' % C['DZ_NOFEED']), ha='right', va='top')
    zn = profile(state_z('nofeed') - z0)[0]
    z5 = profile(state_z('feed05') - z0)[0]
    z1 = np.abs(state_z('feed1') - z0)[J1 - 1:J2, 0].max()
    F.note(b, 30.6, zn, '%.3f m' % zn, ha='left', va='center', color=F.TEXT)
    F.note(b, 30.6, z5, '%.3f m' % z5, ha='left', va='center', color=F.TEXT)
    F.note(b, 30.6, 0.0, T('最大 |Δz| = %.0f' % z1, 'max |Δz| = %.0f' % z1), ha='left', va='center', color=F.TEXT)
    b.set_xlim(-1, 38)
    b.set_xticks(tmin)
    b.set_ylim(-0.5, 0.06)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('入口セルの Δz (m)', 'Δz of the inlet cells (m)'))
    b.set_title(T('(b) 入口セル(判定 1〜3・6)', '(b) Inlet cells (checks 1–3, 6)'))
    b.legend(loc='upper right', bbox_to_anchor=(1.0, 0.88))
    F.grid(b)

    # (c) 開境界の台帳(判定 7)と容量給砂の量
    xg = np.arange(len(FEEDS))
    wbar = 0.26
    vols, nets, caps = [], [], []
    for tag in FEEDS:
        vols.append(-(1.0 - LAM) * (state_z(tag) - z0).sum() * DX * DX)
        nets.append(screen(tag, 'net'))
        caps.append(screen(tag, 'cap'))
    c.bar(xg - wbar, vols, width=wbar, color=F.SERIES[0], zorder=3,
          label=T('河床から減った固体 −(1−λ)Σ(z−z₀)A', 'solids lost from the bed −(1−λ)Σ(z−z₀)A'))
    c.bar(xg, nets, width=wbar, color=F.SERIES[1], zorder=3,
          label=T('開境界の正味の流出(画面出力)', 'net outflow at open boundaries (screen)'))
    c.bar(xg + wbar, caps, width=wbar, color=F.SERIES[2], zorder=3,
          label=T('容量給砂の供給(画面出力)', 'capacity feed supplied (screen)'))
    for x0, v, n, cp in zip(xg, vols, nets, caps):
        F.note(c, x0 - wbar / 2, max(v, n) + 1.0, T('相対差\n%.1e' % (abs(n - v) / n), 'rel. diff.\n%.1e' % (abs(n - v) / n)),
               ha='center', va='bottom', color=F.TEXT)
        if cp > 0:
            F.note(c, x0 + wbar, cp + 0.5, '%.2f' % cp, ha='center', va='bottom', fontsize=7)
    c.set_xticks(xg)
    c.set_xticklabels(['nofeed', 'feed1', 'feed05'])
    c.set_ylim(0, 72)
    c.set_ylabel(T('固体の体積 (m³)', 'solid volume (m³)'))
    c.set_title(T('(c) 開境界の台帳(判定 7)', '(c) Open-boundary ledger (check 7)'))
    c.legend(loc='upper left', fontsize=7)
    F.grid(c, axis='y')
    fig.tight_layout()
    F.save(fig, 'result_bed.webp')


def result_ledger():
    fig = F.plt.figure(figsize=(11.0, 5.0))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.5, 0.035, 1.0], hspace=0.42, wspace=0.12)
    axm = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0])]
    cax = fig.add_subplot(gs[:, 1])
    c = fig.add_subplot(gs[:, 2])
    pos = c.get_position()
    c.set_position([pos.x0 + 0.105, pos.y0, pos.width - 0.105, pos.height])
    xmax = 40
    im = None
    for ax, tag, zname, key in ((axm[0], 'qb', 'zinit.txt', 4), (axm[1], 'qbturn', 'zturn.txt', 8)):
        dz = state_z(tag) - z_init(zname)
        vol = (1.0 - LAM) * dz.sum() * DX * DX
        im = ax.imshow(dz[:, :xmax], extent=(0, xmax * DX, 0, NY * DX), origin='upper', cmap='RdBu_r',
                       vmin=-1.3, vmax=1.3, interpolation='nearest', aspect='auto')
        F.rect(ax, 0, ycell(J2), DX, (J2 - J1 + 1) * DX, 'none', ec=F.TEXT, lw=1.0, zorder=4)
        if tag == 'qbturn':
            F.rect(ax, (TURN_I - 1) * DX, ycell(J2), DX, (J2 - TURN_J1 + 1) * DX, 'none', ec=F.WALL, lw=1.0,
                   ls=(0, (2, 1)), zorder=4)
        ax.set_xlim(0, xmax * DX)
        ax.set_ylim(0, NY * DX)
        ax.set_yticks([0, ycell(J2), ycell(J1) + DX, NY * DX])
        ax.set_ylabel('y (m)')
        ax.set_title(T('(%s) %s: 終了時(20 分)の河床の変化(判定 %d)', '(%s) %s: bed change at the end (20 min; check %d)')
                     % ('a' if tag == 'qb' else 'b', tag, key))
        F.note(ax, 0.6, 15.4, T('(1−λ)Σ(z−z₀)A = %.9f m³、∫Qb dt × morfac = %.0f m³、相対差 %.1e',
                                '(1−λ)Σ(z−z₀)A = %.9f m³, ∫Qb dt × morfac = %.0f m³, rel. diff. %.1e')
               % (vol, FED, abs(vol / FED - 1.0)), ha='left', va='top', color=F.TEXT)
        F.note(ax, 0.6, 1.0, T('Δz の範囲 %.2f〜%.2f m' % (dz.min(), dz.max()), 'Δz from %.2f to %.2f m' % (dz.min(), dz.max())),
               ha='left', va='bottom', color=F.TEXT)
    axm[1].set_xlabel(T('x (m)  ― 黒枠は流入セル、点線枠は qbturn の高い地盤',
                        'x (m)  ― black frame: inflow cells; dotted frame: the raised ground of qbturn'))
    cb = fig.colorbar(im, cax=cax)
    cb.set_label(T('河床の変化 Δz (m)', 'bed change Δz (m)'))

    # (c) 浮遊砂の平衡濃度給砂(判定 5)。流入列の行ごとの値と 5 行の平均
    h, hs = state('cseq', 1), state('cseq', 6)
    v = txt('cseq', 'V', 9998)
    rows = np.arange(J1, J2 + 1)
    cc, ce = [], []
    for j in rows:
        hh = max(h[j - 1, 0], 1.0e-3)
        taus = N ** 2 * v[j - 1, 0] ** 2 / (C['SGRAV'] * C['DSUSP'] * hh ** (1.0 / 3.0))
        ce.append(C['ESA'] * (taus / C['STAUSC'] - 1.0) if taus > C['STAUSC'] else 0.0)
        cc.append(hs[j - 1, 0] / h[j - 1, 0])
    cc, ce = np.array(cc) * 1e3, np.array(ce) * 1e3
    mce, mcc = ce.mean(), cc.mean()
    F.band(c, mce * (1 - C['TOL_CEQ']), mce * (1 + C['TOL_CEQ']),
           label=T('許容(平均の比 1 ± %.2f)' % C['TOL_CEQ'], 'tolerance (ratio of means 1 ± %.2f)' % C['TOL_CEQ']))
    c.axhline(mce, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), zorder=2)
    c.axhline(mcc, color=F.SERIES[0], lw=0.9, ls=(0, (1, 1.5)), zorder=2)
    c.plot(rows, ce, color=F.THEORY, lw=0, marker='s', ms=6, mfc='none', mew=1.3,
           label=T('C_eq(流入セルの τ*)', 'C_eq (τ* of the inflow cell)'), zorder=4)
    c.plot(rows, cc, color=F.SERIES[0], lw=0, marker='o', ms=5, label=T('計算の hs/h', 'computed hs/h'), zorder=5)
    for j, x1, x2 in zip(rows, cc, ce):
        F.note(c, j, x1 + 0.0035, '%.4f' % (x1 / x2), ha='center', va='bottom', fontsize=7)
    F.note(c, J1 - 0.4, 2.754, T('破線・点線: 5 行の平均\n点の上の数字: 行ごとの比\n平均の比 %.4f(判定の値)' % (mcc / mce),
                                 'dashed, dotted: 5-row means\nnumbers: ratio in each row\nratio of the means %.4f (judged)' % (mcc / mce)),
           ha='left', va='bottom', color=F.TEXT)
    c.set_xlim(J1 - 0.5, J2 + 0.6)
    c.set_xticks(rows)
    c.set_ylim(2.75, 2.90)
    c.set_xlabel(T('流入列(列 1)の行 j', 'row j of the inflow column (column 1)'))
    c.set_ylabel(T('濃度 (×10⁻³)', 'concentration (×10⁻³)'))
    c.set_title(T('(c) cseq: 流入列の濃度(900 s。判定 5)', '(c) cseq: inflow column, 900 s (check 5)'))
    c.legend(loc='upper left', fontsize=7)
    F.grid(c)
    F.save(fig, 'result_ledger.webp')


if __name__ == '__main__':
    setup()
    result_bed()
    result_ledger()
