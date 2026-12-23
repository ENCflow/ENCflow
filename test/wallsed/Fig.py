#!/usr/bin/env python3
"""test/wallsed の図: 堤防の仮想壁面(河道の堤防・海岸堤防)を掃流砂の仲間が通らないこと。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_wallsed.py)から描く。結果の図は ./Run.sh の結果(save_<構成>/state.dat)を読み、値は
Check_wallsed.py と同じ関数で計算する。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_wallsed as C  # noqa: E402
import make_wallsed as M  # noqa: E402

LX, LY = M.NX * M.DX, M.NY * M.DX
XC = (np.arange(M.NX) + 0.5) * M.DX
YC = np.array([M.y_of(j) for j in range(1, M.NY + 1)])
YSHORE = M.Y0                                  # 標高 0 m の線(静水の汀線)
YSTEP = LY - M.JW * M.DX                       # 壁の段の位置
WNAME = {'none': T('壁なし', 'no wall'), 'bank': T('河道の堤防', 'river levee'), 'swall': T('海岸堤防', 'seawall')}
PNAME = {'fluv': T('掃流砂', 'bedload'), 'route': T('掃流砂(流量の向き)', 'bedload along the discharge'),
         'mix': T('混合粒径の掃流砂', 'bedload of a mixture'), 'berode': T('側岸侵食', 'bank erosion'),
         'wave': T('沿岸漂砂', 'longshore drift'), 'swash': T('遡上域の輸送', 'swash transport')}


def wall_line(ax, **kw):
    """平面図の壁(北から南へ)。"""
    kw.setdefault('color', F.WALL)
    kw.setdefault('lw', 2.6)
    x1, x2 = M.IW1 * M.DX, M.IW2 * M.DX
    return ax.plot([x1, x1, x2, x2], [LY, YSTEP, YSTEP, 0], solid_capstyle='butt', zorder=6, **kw)[0]


def arr(fn):
    return np.array([[fn(i, j) for i in range(1, M.NX + 1)] for j in range(1, M.NY + 1)])


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 5.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.35, 1.0], hspace=0.62, wspace=0.2)
    a, b, c = fig.add_subplot(gs[:, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 1])

    # (a) 平面: 地盤高と壁
    cm = F.matplotlib.colors.LinearSegmentedColormap.from_list('z', [F.WATER, '#e6eef5', F.GROUND, F.HIGH])
    z = arr(M.z_of)
    im = a.imshow(z, origin='upper', extent=[0, LX, 0, LY], cmap=cm, vmin=-6.0, vmax=6.0, interpolation='nearest')
    wall_line(a)
    a.plot([0, LX], [YSHORE, YSHORE], color=F.WATER_LINE, lw=1.1, zorder=5)
    F.label(a, 8, YSHORE + 4, T('汀線(標高 0 m)', 'shoreline (0 m)'), ha='left', va='bottom')
    F.label(a, 100, 205, T('西側\n(堤防では河道、\n海岸堤防では海側)', 'west side\n(the river with a levee,\nthe sea side with a seawall)'),
            ha='center', va='center')
    F.label(a, 312, 205, T('東側\n(堤内地・陸側)', 'east side\n(land)'), ha='center', va='center')
    F.arrow(a, (M.IW2 * M.DX - 60, 60), (M.IW2 * M.DX + 60, 60), T('越流', 'overflow'), text_xy=(M.IW2 * M.DX + 62, 60),
            ha='left', va='center')
    ang = np.deg2rad(60.0)
    F.arrow(a, (40, 18), (40 + 60 * np.cos(ang), 18 + 60 * np.sin(ang)), T('沖の波(wave・swash)', 'offshore waves (wave, swash)'),
            text_xy=(62, 30), ha='left', va='center')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面: 地盤高と壁(太線)', '(a) Plan: ground level and the wall (thick line)'))
    fig.colorbar(im, ax=a, orientation='horizontal', fraction=0.05, pad=0.15, label=T('地盤高 (m)', 'ground level (m)'))

    # (b) 東西の断面(段より南)
    j = 18
    zb = M.z_of(1, j)
    xw = M.IW2 * M.DX
    F.rect(b, 0, -3.6, LX, zb + 3.6, F.GROUND)
    b.plot([0, LX], [zb, zb], color=F.GROUND_LINE, lw=0.9, zorder=3)
    for x0, x1, e in ((0, xw, M.E_WEST), (xw, LX, M.E_EAST)):
        F.rect(b, x0, zb, x1 - x0, e - zb, F.WATER, zorder=2)
        b.plot([x0, x1], [e, e], color=F.WATER_LINE, lw=1.2, zorder=4)
    b.plot([xw, xw], [zb, M.crest_of(M.IW2 + 1, j)], color=F.WALL, lw=4, solid_capstyle='butt', zorder=6)
    F.label(b, xw + 5, M.CREST + 0.1, T('天端 +%g m' % M.CREST, 'crest +%g m' % M.CREST), ha='left', va='bottom')
    F.label(b, 90, M.E_WEST + 0.12, T('水位 +%g m' % M.E_WEST, 'level +%g m' % M.E_WEST), ha='center', va='bottom')
    F.label(b, 320, M.E_EAST + 0.12, T('水位 −%g m' % -M.E_EAST, 'level −%g m' % -M.E_EAST), ha='center', va='bottom')
    b.set_xlim(0, LX)
    b.set_ylim(-3.6, 2.4)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 東西の断面(y = %g m)と初めの水位' % M.y_of(j), '(b) West–east section (y = %g m), initial levels' % M.y_of(j)))

    # (c) 壁に沿う断面
    order = np.argsort(YC)
    y = YC[order]
    zc = np.array([M.z_of(1, j) for j in range(1, M.NY + 1)])[order]
    cr = np.array([M.crest_of(1, j) for j in range(1, M.NY + 1)])[order]
    c.fill_between(y, -6.0, zc, color=F.GROUND, lw=0, zorder=1)
    c.plot(y, zc, color=F.GROUND_LINE, lw=1.0, zorder=3)
    c.fill_between(y, zc, cr, color='#d8d6d1', lw=0, zorder=2)
    c.plot(y, cr, color=F.WALL, lw=2.2, zorder=5)
    for e, side in ((M.E_WEST, T('西側の水位', 'level, west')), (M.E_EAST, T('東側の水位', 'level, east'))):
        w = zc < e
        c.plot(y[w], np.full(w.sum(), e), color=F.WATER_LINE, lw=1.2, ls='-' if e > 0 else (0, (4, 2)), zorder=6)
        F.label(c, 12, e + (0.2 if e > 0 else -0.25), side, ha='left', va='bottom' if e > 0 else 'top')
    F.label(c, 172, 3.0, T('天端: +%g m と\n地盤 + %g m の高い方' % (M.CREST, M.FREE),
                           'crest: the higher of\n+%g m and ground + %g m' % (M.CREST, M.FREE)), ha='right', va='bottom')
    c.set_xlim(0, LY)
    c.set_ylim(-6.0, 5.2)
    c.set_xlabel('y (m)')
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 壁に沿う断面(灰: 地盤の上の壁)', '(c) Section along the wall (grey: wall above the ground)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果
def result():
    z0 = arr(M.z_of)
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(3, 4, height_ratios=[1.0, 1.0, 1.25], width_ratios=[1, 1, 1, 0.04], hspace=0.42, wspace=0.12)
    panels = (('fluv', 40.0), ('wave', 120.0))
    for r, (proc, lim) in enumerate(panels):
        for k, wall in enumerate(M.WALLS):
            ax = fig.add_subplot(gs[r, k])
            dz = 1000.0 * (np.array(C.load(proc, wall)[1]) - z0)
            im = ax.imshow(np.where(np.abs(dz) < 1e-6, 0.0, dz), origin='upper', extent=[0, LX, 0, LY], cmap='BrBG',
                           vmin=-lim, vmax=lim, interpolation='nearest')
            wall_line(ax, lw=1.8, **({'ls': (0, (3, 2)), 'color': F.TEXT2} if wall == 'none' else {}))
            m = C.measures(proc, wall)
            v = m['east'] * M.DX * M.DX
            F.label(ax, 10, 10, T('東側 %+.1f m³' % v, 'east side %+.1f m³' % v) if abs(v) > 1e-6
                    else T('東側 0 m³', 'east side 0 m³'), ha='left', va='bottom', fontsize=7.5)
            ax.set_title('(%s) %s: %s' % ('abcdef'[3 * r + k], PNAME[proc], WNAME[wall]), fontsize=9.5)
            ax.set_xticks([0, 100, 200, 300, 400])
            ax.set_yticks([0, 100, 200])
            if k == 0:
                ax.set_ylabel('y (m)')
            else:
                ax.set_yticklabels([])
            if r == 1:
                ax.set_xlabel('x (m)')
        fig.colorbar(im, cax=fig.add_subplot(gs[r, 3]), extend='both', label=T('地盤の変化 (mm)', 'bed change (mm)'))

    d = fig.add_subplot(gs[2, :3])
    mk = {'none': 'o', 'bank': 's', 'swall': '^'}
    d.axvspan(1e-17, C.TOL, color=F.BAND, lw=0, zorder=0)
    for k, wall in enumerate(M.WALLS):
        xs = [max(abs(C.measures(p, wall)['west']), 1e-16) for p in M.PROCS]
        d.plot(xs, np.arange(len(M.PROCS)) + 0.22 * (k - 1), mk[wall], color=F.SERIES[k], ms=8, mec='white', mew=0.8,
               ls='none', label=WNAME[wall], zorder=4)
    d.set_xscale('log')
    d.set_xlim(1e-16, 1e1)
    d.set_yticks(np.arange(len(M.PROCS)))
    d.set_yticklabels(['%s (%s)' % (PNAME[p], p) for p in M.PROCS])
    d.set_ylim(len(M.PROCS) - 0.5, -0.5)
    d.axvline(C.CTRL, color=F.TEXT2, lw=0.9, ls=(0, (4, 3)), zorder=2)
    F.note(d, C.TOL / 1.5, 2.0, T('灰: 判定 1 の\n合格の範囲\n(壁あり)', 'grey: pass range\nof criterion 1\n(with a wall)'), va='center', ha='right')
    F.note(d, C.CTRL / 1.3, 2.0, T('判定 4 の下限\n(壁なし)', 'lower limit of\ncriterion 4\n(no wall)'), va='center', ha='right')
    d.set_xlabel(T('西側の地盤の変化の和の絶対値 |Σ(z − z0)| (m·セル)', 'absolute sum of the bed change on the west side |Σ(z − z0)| (m cell)'))
    d.set_title(T('(g) 壁を越えて動いた土砂', '(g) Sand that crossed the line of the wall'))
    F.grid(d, 'x')
    d.legend(loc='upper left', bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8.5)
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
