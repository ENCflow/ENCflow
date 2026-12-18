#!/usr/bin/env python3
"""test/driftwood の図(事前に ./Run.sh を実行しておく)。

  python3 Fig.py        → figs/ に日本語版
  python3 Fig.py en     → en/figs/ に英語版

- figs/setup.webp          : 構成 1〜4 の配置(遷緩点のある斜面の縦断、判定 (3) で数える平坦部)と、台帳と経路
- figs/setup_jam.webp      : 構成 5・6h の直線水路(平面・捕捉セルのまわり・横断)と、構成 6 の排水試験(平面・縦断)
- figs/driftwood.webp      : 構成 1・2・4 の終了時の流木の分布(流動 hd・堆積 wd・流木化した量 stock₀ − wst)と、
                            判定 (3) の量(辺を越えて下流へ移った正味の流木。遷緩点の辺の値が判定の値)
- figs/result.webp         : 構成 5・5a の水深の縦断と漸変流の式の解、構成 5d・5f・5g の集積した割合と解
- figs/result_culvert.webp : 構成 6・6a のカルバートの流量と流量則、集積の出来上がり、構成 6h の引いた水の割合

配置図の数値は入力(param*.txt、make_jam.py の定数、result/Z0000.txt の地形)から取る。結果の図は Run.sh が残す
ファイル(save*/driftwood.dat、result_*/ の H・Wj・driftwood.csv・Log.txt・fluxes)を読み、判定と同じ量を
Check_woodjam.py の関数と同じ式で計算する。
"""
import math
import os
import re
import sys

import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from mpl_toolkits.axes_grid1 import make_axes_locatable

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_woodjam as CW  # noqa: E402
from make_jam import (NX, NY, DX, S, N, G, Z0, BANK, H0, W, I_ST1, I_ST2, I_TRAP, STOCK, Q_UNIT,  # noqa: E402
                      rows, total_stock, C_NX, C_NY, C_DX, C_H0, C_BW, C_D, C_IN, C_IN3, C_ATOT, C_AUP)


def path(*a):
    return os.path.join(HERE, *a)


def nml(fname, key, default=None):
    """param ファイルの `key = 値` の値(文字列。コメントは除く)"""
    for line in open(path(fname), encoding='utf-8'):
        m = re.match(r'\s*%s\s*=\s*([^!]+)' % re.escape(key), line)
        if m:
            return m.group(1).strip().strip("'\"")
    return default


def cells(fname, key):
    """`key(:,k,1) = i, j` の並び → [(i, j), ...]"""
    out = []
    for line in open(path(fname), encoding='utf-8'):
        m = re.match(r'\s*%s\(:,\d+,1\)\s*=\s*(\d+)\s*,\s*(\d+)' % re.escape(key), line)
        if m:
            out.append((int(m.group(1)), int(m.group(2))))
    return out


# 構成 1〜4(遷緩点のある斜面): param と Check_driftwood.py の定数
SNX, SNY = int(nml('param.txt', 'nx')), int(nml('param.txt', 'ny'))
SDX = float(nml('param.txt', 'lx')) / SNX
_CHECK = open(path('Check_driftwood.py'), encoding='utf-8').read()
IBREAK = int(re.search(r'IBREAK\s*=\s*(\d+)', _CHECK).group(1))                       # 斜面の最後の列
MIN_TRANSFER = float(re.search(r'MIN_TRANSFER\s*=\s*([0-9.eE+-]+)', _CHECK).group(1))  # 判定 (3) の閾値 (m³)
# Run.sh で判定 (3) を当てない(--no-transfer)構成の保存先
NOTRANSFER = set(re.findall(r'Check_driftwood\.py"\s+(\S+)[^\n]*--no-transfer', open(path('Run.sh'), encoding='utf-8').read()))
SLOPE = (('save', 'param.txt', T('構成 1 土石流 + 侵食連行', 'Config. 1 debris flow + erosion entrainment')),
         ('save_flood', 'param_flood.txt', T('構成 2 洪水の水理的流失', 'Config. 2 hydraulic recruitment (flood)')),
         ('save_min', 'param_minx.txt', T('構成 4 最小入力(既定値)', 'Config. 4 minimal input (defaults)')))
KAP0 = 2.0 / (math.pi * CW.D_LOG * (1.0 - 0.3) ** 3)        # 既定の C_D = 1.0・φ = 0.3


def read_dw(sdir, ntot, jam=False):
    with open(path(sdir, 'driftwood.dat'), 'rb') as f:
        out = {k: np.array(CW.read_rle_array(f, ntot)) for k in ('hd', 'wd', 'wst', 'zref')}
        if jam:
            CW.read_rec(f)
            out['wj'] = np.array(CW.read_rle_array(f, ntot))
    return out


def chan(rdir, name, k):
    """水路の 4 セル(行 j1〜j2)の横断平均"""
    a = np.array(CW.load(path(rdir), name, k))
    j1, j2 = rows()
    return a[j1 - 1:j2, :].mean(axis=0)


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.25, 1.0], hspace=0.32)
    a = fig.add_subplot(gs[0])
    b = fig.add_subplot(gs[1])

    # (a) 縦断(地形は result/Z0000.txt。y 方向に一様)
    z = np.loadtxt(path('result', 'Z0000.txt'))[0]
    xc = (np.arange(SNX) + 0.5) * SDX
    xb = next(x for x, zz in zip(xc, z) if zz <= 0.0) - 0.5 * SDX      # 平坦になる位置
    tan = (z[0] - z[1]) / SDX
    zmin = F.section(a, xc, z, zmin=-2.3)
    a.axvspan(IBREAK * SDX, SNX * SDX, ymin=0, ymax=1, color=F.WINDOW, lw=0, zorder=0)
    F.label(a, 45.0, 10.8, T('判定 (3) で数える平坦部: 列 i ≥ %d(x ≥ %g m)\n遷緩点の境を越えて移った正味の流木を見る(構成 2・4)'
                             % (IBREAK + 1, IBREAK * SDX),
                             'flat counted by check (3): columns i ≥ %d (x ≥ %g m)\nnet wood carried across the break (configs. 2 and 4)'
                             % (IBREAK + 1, IBREAK * SDX)), ha='center', va='center')
    h0 = float(nml('param_min.txt', 'h0'))
    xs, zs = F.steps(xc, z)
    a.plot(xs, zs + h0, color=F.WATER_LINE, lw=1.1, ls=(0, (4, 2)), zorder=5)
    F.label(a, 30.8, h0 + 0.55, T('構成 4 の初期水面(水深 %.1f m の一様な水体。降雨なし)' % h0,
                                  'config. 4 initial surface (uniform depth %.1f m; no rain)' % h0), ha='left', va='bottom')
    for xr in np.arange(3.0, 58.0, 5.0):
        zt = np.interp(xr, xc, z) + 3.2
        F.arrow(a, (xr, zt + 1.5), (xr, zt), color=F.FLOW, lw=1.0)
    pr = float(nml('param.txt', 'prval(1:2,1)').split(',')[1])
    F.label(a, 45.0, 6.6, T('構成 1〜3: 一様な降雨 %g mm/h(乾いた地面から)' % pr,
                            'configs. 1–3: uniform rainfall %g mm/h (from dry ground)' % pr), ha='center')
    a.plot([0, 0], [zmin, z[0] + 3.0], color=F.WALL, lw=3)
    a.plot([SNX * SDX, SNX * SDX], [zmin, 3.0], color=F.WALL, lw=3)
    F.note(a, 0.6, z[0] + 2.4, T('壁', 'wall'))
    F.note(a, SNX * SDX - 0.6, 3.4, T('壁', 'wall'), ha='right')
    F.label(a, 13.0, np.interp(13.0, xc, z) - 1.6, 'tanθ = %.1f' % tan, rotation=-21, ha='center', va='center')
    a.annotate(T('遷緩点 x = %g m' % xb, 'slope break x = %g m' % xb), xy=(xb, 0.0), xytext=(xb + 1.5, -0.95),
               fontsize=8, color=F.TEXT, va='center', arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7),
               bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85), zorder=10)
    F.dim(a, (0, -1.85), (SNX * SDX, -1.85), T('%g m(%d セル、Δx = %g m)。y 方向は %g m(%d セル)で一様'
                                             % (SNX * SDX, SNX, SDX, SNY * SDX, SNY),
                                             '%g m (%d cells, Δx = %g m); uniform over %g m (%d cells) in y'
                                             % (SNX * SDX, SNX, SDX, SNY * SDX, SNY)))
    s1, s4 = float(nml('param.txt', 'dw_stock0')), float(nml('param_minx.txt', 'dw_stock0'))
    F.note(a, 1.0, 17.0, T('立木ストック: 全セルに %g m³/m²(構成 4 は既定の %g)' % (s1, s4),
                           'standing stock: %g m³/m² in every cell (config. 4: default %g)' % (s1, s4)), va='center')
    a.set_xlim(-1.5, SNX * SDX + 1.5)
    a.set_ylim(zmin, 17.8)
    a.set_xlabel('x (m)')
    a.set_ylabel('z (m)')
    a.set_title(T('(a) 構成 1〜4: 遷緩点のある斜面の縦断(閉領域)', '(a) Configs. 1–4: profile of the slope with a break (closed domain)'))

    # (b) 台帳と経路(どの構成がどの経路を通るか)
    b.set_xlim(0, 11)
    b.set_ylim(0, 3.2)
    b.axis('off')
    b.set_title(T('(b) 流木の台帳と、構成ごとに通る経路(流れに作用するのは集積流木だけ)',
                  '(b) Driftwood ledgers and the paths each configuration exercises (only the jam acts on the flow)'))
    boxes = {'st': (0.3, 1.9, T('立木ストック $w_{st}$\n(動かない)', 'standing stock $w_{st}$\n(immobile)')),
             'hd': (4.3, 1.9, T('流動流木 $h_d$\n(水とともに移流)', 'moving wood $h_d$\n(advected with water)')),
             'wd': (8.3, 1.9, T('堆積流木 $w_d$\n(接地して止まる)', 'deposited wood $w_d$\n(grounded)')),
             'wj': (4.3, 0.15, T('集積流木 $w_j$\n(捕捉セル・流入口)', 'jammed wood $w_j$\n(trap cells, inlets)'))}
    for k, (x0, y0, txt) in boxes.items():
        b.add_patch(FancyBboxPatch((x0, y0), 2.4, 0.95, boxstyle='round,pad=0.02,rounding_size=0.08',
                                   fc='white', ec=F.TEXT2, lw=0.9))
        b.text(x0 + 1.2, y0 + 0.475, txt, ha='center', va='center', fontsize=8.5, color=F.TEXT)

    def path_arrow(p0, p1, txt, txy, rad=0.0):
        b.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=11, color=F.FLOW, lw=1.3,
                                    connectionstyle='arc3,rad=%g' % rad))
        b.text(*txy, txt, ha='center', va='center', fontsize=7.8, color=F.TEXT)
    path_arrow((2.75, 2.55), (4.25, 2.55), T('① 水理的流失\n構成 2・4・5・6', '① hydraulic\nrecruitment\nconfigs. 2, 4, 5, 6'),
               (3.5, 3.03))
    path_arrow((2.75, 2.15), (4.25, 2.15), T('② 侵食連行\n構成 1', '② erosion\nentrainment\nconfig. 1'), (3.5, 1.55))
    path_arrow((6.75, 2.35), (8.25, 2.35), T('③ 停止・堆積\n(浅い・遅い)', '③ deposition\n(shallow, slow)'), (7.5, 2.9))
    path_arrow((5.5, 1.85), (5.5, 1.15), '', (5.5, 1.5))
    b.text(5.62, 1.5, T('⑤ 捕捉: 捕捉セル(構成 5)、カルバートの流入口(構成 6)',
                        '⑤ capture: trap cells (config. 5), culvert inlet (config. 6)'),
           ha='left', va='center', fontsize=7.8, color=F.TEXT)
    b.text(6.85, 0.62, T('集積の抵抗(f_dwjam = 1): 捕捉セルの辺の抗力、\nカルバートの損失係数 $C_A$。'
                         'f_dwjam = 0 なら台帳だけで、\n流れは流木なしの計算と同じ',
                         'drag of the jam (f_dwjam = 1): drag on the edges of\ntrap cells, loss coefficient $C_A$ of a culvert;\n'
                         'with f_dwjam = 0 a ledger only (flow as without driftwood)'),
           ha='left', va='center', fontsize=7.8, color=F.TEXT2)
    b.text(0.3, 0.62, T('閉領域では\n$\\Sigma(w_{st} + h_d + w_d + w_j)$\nが保存される',
                        'in a closed domain\n$\\Sigma(w_{st} + h_d + w_d + w_j)$\nis conserved'),
           ha='left', va='center', fontsize=8, color=F.TEXT2)
    F.save(fig, 'setup.webp')


def setup_jam():
    fig = F.plt.figure(figsize=(11.0, 9.4))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.05, 1.15], width_ratios=[1.0, 1.0], hspace=0.5, wspace=0.22)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[2, 0])
    e = fig.add_subplot(gs[2, 1])
    j1, j2 = rows()
    L, B = NX * DX, NY * DX
    yc0, yc1 = (j1 - 1) * DX, j2 * DX

    # (a) 直線水路の平面(y は引き伸ばして描く)
    F.rect(a, 0, 0, L, B, F.HIGH)
    F.rect(a, 0, yc0, L, yc1 - yc0, F.WATER)
    F.rect(a, (I_ST1 - 1) * DX, yc0, (I_ST2 - I_ST1 + 1) * DX, yc1 - yc0, F.SERIES[2], alpha=0.55, zorder=2)
    F.rect(a, (I_TRAP - 1) * DX, yc0, DX, yc1 - yc0, F.WALL, zorder=4)
    qin = [c for c in cells('param_jamculvshare.txt', 'culv_in_cell')]
    qout = [c for c in cells('param_jamculvshare.txt', 'culv_out_cell')]
    io, oo = qin[0][0], qout[0][0]
    F.rect(a, (oo - 1) * DX, yc0, DX, yc1 - yc0, F.SERIES[1], zorder=4)
    a.add_patch(FancyArrowPatch(((io - 0.5) * DX, yc1 + 1.0), ((oo - 0.5) * DX, yc1 + 1.0), arrowstyle='-|>',
                                mutation_scale=10, color=F.SERIES[1], lw=1.3, connectionstyle='arc3,rad=-0.25', zorder=5))
    F.label(a, (io + oo) / 2 * DX, B + 6.0, T('構成 6h のカルバート(列 %d → %d、幅 %g m × 高さ %g m)'
                                              % (io, oo, float(nml('param_jamculvshare.txt', 'culv_width(1)')),
                                                 float(nml('param_jamculvshare.txt', 'culv_height(1)'))),
                                              'config. 6h culvert (column %d → %d, %g m wide × %g m high)'
                                              % (io, oo, float(nml('param_jamculvshare.txt', 'culv_width(1)')),
                                                 float(nml('param_jamculvshare.txt', 'culv_height(1)')))),
            ha='center', va='bottom')
    for k, name in ((1, 'Q_in'), (2, T('Q_in − Q_c', 'Q_in − Q_c')), (3, 'Q_dn')):
        m = re.search(r'flxy\(:,%d\)\s*=\s*(\d+)' % k, open(path('param_jamculvshare.txt'), encoding='utf-8').read())
        xi = (int(m.group(1)) - 0.5) * DX
        a.plot([xi, xi], [yc0 - 2, yc1 + 2], color=F.TEXT, lw=0.9, ls=(0, (2, 1.5)), zorder=6)
        F.label(a, xi, yc0 / 2, name, ha='center', va='center')
    F.label(a, (I_ST1 + I_ST2) / 2 * DX - 2.5, yc0 / 2, T('立木(列 %d〜%d)' % (I_ST1, I_ST2),
                                                       'standing stock (columns %d–%d)' % (I_ST1, I_ST2)),
            ha='center', va='center')
    F.label(a, (I_TRAP - 1.5) * DX, yc1 + 5.0, T('捕捉セル・取水セル群(列 %d)' % I_TRAP,
                                                 'trap cells / culvert intake (column %d)' % I_TRAP),
            ha='right', va='center')
    F.arrow(a, (-80, (yc0 + yc1) / 2), (-4, (yc0 + yc1) / 2))
    F.label(a, -82, yc1 + 3, T('区間流入\n%.2f m³/s' % (Q_UNIT * W * DX), 'inflow\n%.2f m³/s' % (Q_UNIT * W * DX)),
            ha='left', va='bottom')
    F.arrow(a, (L + 4, (yc0 + yc1) / 2), (L + 80, (yc0 + yc1) / 2))
    F.label(a, L + 82, yc1 + 3, T('自由流出', 'free\noutflow'), ha='right', va='bottom')
    F.note(a, 8, B - 5, T('乾いた高い地盤(+%g m)' % BANK, 'dry high ground (+%g m)' % BANK), va='center')
    F.dim(a, (0, -9), (L, -9), T('%g m(%d 列、Δx = %g m)、勾配 %g、n = %g' % (L, NX, DX, S, N),
                                   '%g m (%d columns, Δx = %g m), slope %g, n = %g' % (L, NX, DX, S, N)))
    a.set_xlim(-90, L + 90)
    a.set_ylim(-15, B + 16)
    a.set_yticks([0, yc0, yc1, B])
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 構成 5・6h: 直線水路の平面(y を引き伸ばして描く)', '(a) Configs. 5 and 6h: plan of the straight channel (y stretched)'))

    # (b) 捕捉セルのまわり(判定 (4) の h_up と h_dn の区間)
    i0, i1 = I_TRAP - 4, I_TRAP + 8
    for i in range(i0, i1 + 1):
        F.rect(b, (i - 1) * DX, yc0, DX, yc1 - yc0, F.WATER, zorder=1)
    F.rect(b, (I_TRAP + 1) * DX, yc0, 4 * DX, yc1 - yc0, F.WINDOW, zorder=2)
    F.rect(b, (I_TRAP - 1) * DX, yc0, DX, yc1 - yc0, F.WALL, zorder=2, alpha=0.85)
    F.rect(b, (I_TRAP - 2) * DX, yc0, DX, yc1 - yc0, F.SERIES[0], zorder=2, alpha=0.35)
    F.rect(b, (i0 - 1) * DX, 0, (i1 - i0 + 1) * DX, yc0, F.HIGH)
    F.rect(b, (i0 - 1) * DX, yc1, (i1 - i0 + 1) * DX, B - yc1, F.HIGH)
    F.cellgrid(b, (i0 - 1) * DX, i1 * DX, 0, B, DX, DX, color='white', lw=0.7)
    F.label(b, (I_TRAP - 1.5) * DX, yc0 - 4.0, T('h_up(列 %d)' % (I_TRAP - 1), 'h_up (col. %d)' % (I_TRAP - 1)),
            ha='center', va='center')
    F.label(b, (I_TRAP - 0.5) * DX, yc1 + 4.0, T('捕捉(列 %d)' % I_TRAP, 'trap (col. %d)' % I_TRAP),
            ha='center', va='center')
    F.label(b, (I_TRAP + 1.2) * DX, yc0 - 4.0, T('h_dn: 列 %d〜%d の平均' % (I_TRAP + 2, I_TRAP + 5),
                                                 'h_dn: mean of cols. %d–%d' % (I_TRAP + 2, I_TRAP + 5)),
            ha='left', va='center')
    F.dim(b, ((I_TRAP - 1.5) * DX, yc1 - 2.5), ((I_TRAP + 0.5) * DX, yc1 - 2.5), '2Δx')
    F.arrow(b, ((i0 - 1) * DX + 1, (yc0 + yc1) / 2), ((i0 - 1) * DX + 9, (yc0 + yc1) / 2), lw=1.2)
    b.set_xlim((i0 - 1) * DX, i1 * DX)
    b.set_ylim(0, B)
    b.set_aspect('equal')
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 捕捉セルのまわり(構成 5 の判定 (4))', '(b) Around the trap cells (check (4) of config. 5)'))

    # (c) 横断(初期は等流水深)
    yb = np.array([0, yc0, yc0, yc1, yc1, B])
    zb = np.array([BANK, BANK, 0, 0, BANK, BANK])
    c.fill_between(yb, -1.0, zb, color=F.HIGH, lw=0)
    c.plot(yb, zb, color=F.GROUND_LINE, lw=0.9)
    F.rect(c, yc0, 0, yc1 - yc0, H0, F.WATER, zorder=2)
    c.plot([yc0, yc1], [H0, H0], color=F.WATER_LINE, lw=1.2, zorder=3)
    F.dim(c, (yc0, -0.5), (yc1, -0.5), T('%g m(%d セル)' % (yc1 - yc0, W), '%g m (%d cells)' % (yc1 - yc0, W)))
    F.dim(c, (yc1 + 1.6, 0), (yc1 + 1.6, H0), T('等流水深 %g m' % H0, 'normal depth %g m' % H0), offset=(4.3, 0))
    F.dim(c, (2.5, 0), (2.5, BANK), '+%g m' % BANK, offset=(2.6, 0))
    c.set_xlim(0, B)
    c.set_ylim(-1.0, BANK + 1.0)
    c.set_xlabel('y (m)')
    c.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    c.set_title(T('(c) 横断', '(c) Cross-section'))

    # (d) 構成 6 の排水試験の平面
    ins = cells('param_jamculv.txt', 'culv_in_cell')
    outs = cells('param_jamculv.txt', 'culv_out_cell')
    for i in range(1, C_NX + 1):
        col = F.WATER if i <= 10 else (F.HIGH if i == 11 else F.GROUND)
        F.rect(d, (i - 1) * C_DX, 0, C_DX, C_NY * C_DX, col)
    for (i, j) in C_IN3:
        F.rect(d, (i - 1) * C_DX, (j - 1) * C_DX, C_DX, C_DX, F.SERIES[2], alpha=0.35 if (i, j) != C_IN else 0.75, zorder=2)
    F.cellgrid(d, 0, C_NX * C_DX, 0, C_NY * C_DX, C_DX, C_DX, color='white', lw=0.7)
    (ii, ji), (io_, jo) = ins[0], outs[0]
    F.arrow(d, ((ii - 0.5) * C_DX, (ji - 0.5) * C_DX), ((io_ - 0.5) * C_DX, (jo - 0.5) * C_DX), color=F.SERIES[1], lw=1.8)
    d.plot([0, 0, (C_NX - 1) * C_DX], [C_NY * C_DX, 0, 0], color=F.WALL, lw=2.5)
    d.plot([0, (C_NX - 1) * C_DX], [C_NY * C_DX, C_NY * C_DX], color=F.WALL, lw=2.5)
    F.label(d, 48, 97, T('上流槽(水深 %g m)' % C_H0, 'upstream pool\n(depth %g m)' % C_H0), ha='center', va='center')
    F.label(d, 105, 100, T('盛土', 'embank-\nment'), ha='center', va='center')
    F.label(d, 115, 18, T('完全\n排水口', 'free\ndrain'), ha='center', va='center')
    d.annotate(T('流入口の立木(緑)\n構成 6: (10,6) に 0.5 m³\n構成 6a: (10,5)〜(10,7) に\n0.02 m³ ずつ',
                 'stock at the inlet (green)\nconfig. 6: 0.5 m³ at (10,6)\nconfig. 6a: 0.02 m³ each\nat (10,5)–(10,7)'),
               xy=(100, 45), xytext=(132, 45), fontsize=8, color=F.TEXT, ha='left', va='center', annotation_clip=False,
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    d.set_anchor('W')
    F.dim(d, (0, -5), (C_NX * C_DX, -5), T('%g m(%d 列、Δx = %g m)' % (C_NX * C_DX, C_NX, C_DX),
                                           '%g m (%d cols., Δx = %g m)' % (C_NX * C_DX, C_NX, C_DX)))
    d.set_xlim(-3, C_NX * C_DX + 3)
    d.set_ylim(-11, C_NY * C_DX + 3)
    d.set_aspect('equal')
    d.set_xlabel('x (m)')
    d.set_ylabel('y (m)')
    d.set_title(T('(d) 構成 6: 排水試験の平面(test/culvert と同じ)', '(d) Config. 6: plan of the drain test (as test/culvert)'))

    # (e) 行 6 の縦断
    xc = (np.arange(C_NX) + 0.5) * C_DX
    zc = np.array([10.0 if i == 11 else 0.0 for i in range(1, C_NX + 1)])
    eta = np.array([C_H0 if i <= 10 else 0.0 for i in range(1, C_NX + 1)])
    zmin = F.section(e, xc, zc, eta=eta, zmin=-1.5)
    F.rect(e, 100, 0, C_DX, C_D, 'white', ec=F.WALL, lw=1.0, zorder=6)
    F.arrow(e, (92, 0.5), (117, 0.5), color=F.SERIES[1], lw=1.4)
    e.annotate(T('カルバート %g m × %g m\n(c_e = %g、長さ 0)' % (C_BW, C_D, float(nml('param_jamculv.txt', 'culv_ce(1)'))),
                 'culvert %g m × %g m\n(c_e = %g, length 0)' % (C_BW, C_D, float(nml('param_jamculv.txt', 'culv_ce(1)')))),
               xy=(103, 1.0), xytext=(72, 6.5), fontsize=8, color=F.TEXT, ha='center', va='center',
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7), bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85))
    F.dim(e, (20, 0), (20, C_H0), 'h₁ = %g m' % C_H0, offset=(7, 0))
    e.plot([0, 0], [zmin, 11], color=F.WALL, lw=2.5)
    e.set_xlim(-3, C_NX * C_DX + 3)
    e.set_ylim(zmin, 11.5)
    e.set_xlabel('x (m)')
    e.set_ylabel('z (m)')
    e.set_title(T('(e) 構成 6: 行 6 の縦断(下流の列は常に乾く)', '(e) Config. 6: profile along row 6 (the drain column stays dry)'))
    F.save(fig, 'setup_jam.webp')


# ---------------------------------------------------------------- 構成 1・2・4 の分布
def driftwood_maps():
    fig = F.plt.figure(figsize=(11.0, 7.3))
    gs = fig.add_gridspec(4, 3, height_ratios=[1, 1, 1, 1.75], hspace=0.55, wspace=0.42, top=0.93)
    ext = [0, SNX * SDX, 0, SNY * SDX]
    prof = []
    for r, (sdir, prm, lab) in enumerate(SLOPE):
        dw = read_dw(sdir, SNX * SNY)
        s0 = float(nml(prm, 'dw_stock0'))
        fld = [(dw['hd'], T('流動 hd', 'moving hd'), 'Blues'),
               (dw['wd'], T('堆積 wd', 'deposited wd'), 'Oranges'),
               (s0 - dw['wst'], T('流木化 stock₀ − wst', 'recruited stock₀ − wst'), 'Greens')]
        for c, (a, name, cmap) in enumerate(fld):
            ax = fig.add_subplot(gs[r, c])
            v = a.reshape(SNY, SNX) * 1e3
            m = np.where(v > 1e-3, v, np.nan)
            ax.set_title('%s: %s' % (lab.split(' ')[0] + ' ' + lab.split(' ')[1], name), fontsize=9)
            if np.isfinite(m).any():
                im = ax.imshow(m, origin='lower', extent=ext, cmap=cmap, aspect='equal', interpolation='nearest')
                cax = make_axes_locatable(ax).append_axes('right', size='3%', pad=0.05)
                cb = fig.colorbar(im, cax=cax)
                cb.set_label('mm', fontsize=7)
                cb.ax.tick_params(labelsize=7)
            else:
                ax.set_xlim(ext[0], ext[1])
                ax.set_ylim(ext[2], ext[3])
                ax.set_aspect('equal')
                F.note(ax, 30, 10, T('終了時は 0(全量が堆積)', 'zero at the end (all deposited)'), ha='center', va='center')
            ax.axvline(IBREAK * SDX, color=F.TEXT2, lw=0.6, ls=':')
            ax.tick_params(labelsize=7)
            if c == 0:
                ax.set_ylabel('y (m)', fontsize=8)
            if r == 2:
                ax.set_xlabel('x (m)', fontsize=8)
        # 辺 i|i+1(i = 1〜nx−1)より下流の流木 − 下流で流木化した量 = その辺を越えて下流へ移った正味の材積
        # (閉領域で材積が保存されるため。Check_driftwood.py の判定 (3) は i = IBREAK の値)
        wood = (dw['hd'] + dw['wd']).reshape(SNY, SNX).sum(axis=0)
        recc = (s0 - dw['wst']).reshape(SNY, SNX).sum(axis=0)
        net = np.array([wood[i:].sum() - recc[i:].sum() for i in range(1, SNX)])
        prof.append((sdir, lab, net))
        tot0 = s0 * SNX * SNY
        print('%-10s volume residual %.3e m*cell  recruited %.4f  floating %.4f  deposited %.4f  check (3) net amount past the slope break %.4e m*cell'
              '  (max %.4e: edge %d|%d, min %.4e: edge %d|%d)'
              % (sdir, dw['hd'].sum() + dw['wd'].sum() + dw['wst'].sum() - tot0, tot0 - dw['wst'].sum(),
                 dw['hd'].sum(), dw['wd'].sum(), net[IBREAK - 1], net.max(), net.argmax() + 1, net.argmax() + 2,
                 net.min(), net.argmin() + 1, net.argmin() + 2))
    ax = fig.add_subplot(gs[3, :])
    xe = np.arange(1, SNX) * SDX                     # 辺の位置
    ax.axvspan(IBREAK * SDX, SNX * SDX, color=F.WINDOW, lw=0, zorder=0)
    ax.axhline(0.0, color=F.TEXT2, lw=0.6)
    ax.axhline(MIN_TRANSFER * 1e3, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    F.note(ax, 59.5, MIN_TRANSFER * 1e3 + 1.2, T('閾値 %g × 10⁻³ m³' % (MIN_TRANSFER * 1e3),
                                              'threshold %g × 10⁻³ m³' % (MIN_TRANSFER * 1e3)), ha='right', va='bottom')
    for k, (sdir, lab, net) in enumerate(prof):
        ax.plot(xe, net * 1e3, color=F.SERIES[k], lw=1.4, marker='o', ms=2.5, label=lab)
        v = net[IBREAK - 1] * 1e3
        ax.plot([IBREAK * SDX], [v], marker='o', ms=9, mfc='none', mec=F.SERIES[k], mew=1.4)
        lx, ly, ha = ((28.4, 3.5, 'right'), (31.0, 19.5, 'left'), (35.5, 12.5, 'left'))[k]
        short = lab.split(' ')[0] + ' ' + lab.split(' ')[1]
        if sdir in NOTRANSFER:
            txt = T('%s: %.2g(判定しない)' % (short, v), '%s: %.2g (not judged)' % (short, v))
        else:
            txt = T('%s: 判定 (3) の値 %.1f × 10⁻³ m³' % (short, v), '%s: check (3) value %.1f × 10⁻³ m³' % (short, v))
        F.label(ax, lx, ly, txt, ha=ha, va='center')
    F.note(ax, IBREAK * SDX + 0.4, 37.0, T('遷緩点(列 %d と %d の境)' % (IBREAK, IBREAK + 1),
                                          'slope break (between columns %d and %d)' % (IBREAK, IBREAK + 1)), va='center')
    ax.set_ylim(-20, 40)
    ax.set_xlim(0, SNX * SDX)
    F.grid(ax)
    ax.set_xlabel(T('辺の位置 x (m)', 'edge position x (m)'))
    ax.set_ylabel(T('正味の量 (10⁻³ m³)', 'net volume (10⁻³ m³)'))
    ax.set_title(T('判定 (3) の量: 辺より下流にある流木 − 下流で流木化した量(辺を越えて下流へ移った正味の材積。負は上流へ)',
                   'Quantity of check (3): wood downstream of an edge minus wood recruited there '
                   '(net volume carried downstream across the edge; negative: upstream)'))
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.3), ncol=3, fontsize=8, frameon=False)
    fig.suptitle(T('終了時の流木(構成 1: 30 s、構成 2・4: 60 s)。点線は遷緩点(列 %d と %d の境、x = %g m)'
                   % (IBREAK, IBREAK + 1, IBREAK * SDX),
                   'Driftwood at the end (config. 1: 30 s; configs. 2 and 4: 60 s); dotted line: slope break '
                   '(between columns %d and %d, x = %g m)' % (IBREAK, IBREAK + 1, IBREAK * SDX)),
                 fontsize=10, x=0.06, ha='left', y=0.985)
    F.save(fig, 'driftwood.webp')


# ---------------------------------------------------------------- 構成 5
def gvf(hdn, w, kap, phi, n_up):
    """集積の下流の一様な区間の水深 hdn から上流へ RK4: 最初の 2Δx は集積の項(w/2)を入れ、その先は集積なし。
    返り値は列 I_TRAP+1, I_TRAP-1, I_TRAP-2, ... のセル中心の水深(Check_woodjam.py の (4) と同じ式)"""
    q = Q_UNIT

    def rhs(hh, wj):
        sj = kap * min(0.5 * wj / hh, phi) * q * q / (G * hh * hh) if wj > 0 else 0.0
        return (S - N * N * q * q / hh ** (10.0 / 3.0) - sj) / (1.0 - q * q / (G * hh ** 3))

    def rk4(hh, length, wj, n):
        dx = -length / n
        for _ in range(n):
            k1 = rhs(hh, wj); k2 = rhs(hh + 0.5 * dx * k1, wj); k3 = rhs(hh + 0.5 * dx * k2, wj); k4 = rhs(hh + dx * k3, wj)
            hh += dx * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
        return hh
    xs, hs = [(I_TRAP + 0.5) * DX], [hdn]
    hh = rk4(hdn, 2.0 * DX, w, 20000)
    xs.append((I_TRAP - 1.5) * DX)
    hs.append(hh)
    for i in range(I_TRAP - 2, I_TRAP - 1 - n_up, -1):
        hh = rk4(hh, DX, 0.0, 2000)
        xs.append((i - 0.5) * DX)
        hs.append(hh)
    return np.array(xs), np.array(hs)


def result_jam():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.1], width_ratios=[1.2, 1.0], hspace=0.42, wspace=0.24)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    xc = (np.arange(NX) + 0.5) * DX
    a.axvspan((I_TRAP + 1) * DX, (I_TRAP + 5) * DX, color=F.WINDOW, lw=0, zorder=0)
    b.axvspan((I_TRAP + 1) * DX, (I_TRAP + 5) * DX, color=F.WINDOW, lw=0, zorder=0)
    confs = (('result_jam', 1.0, 0.3, T('構成 5(C_D = 1.0、φ = 0.3)', 'config. 5 (C_D = 1.0, φ = 0.3)')),
             ('result_jamcap', 2.0, 0.02, T('構成 5a(C_D = 2.0、φ = 0.02。充填率の上限が効く)',
                                           'config. 5a (C_D = 2.0, φ = 0.02; packing limit active)')))
    h0 = chan('result_jamoff', 'H', CW.nframes(path('result_jamoff')))
    for k, (rdir, cd, phi, lab) in enumerate(confs):
        kf = CW.nframes(path(rdir))
        h = chan(rdir, 'H', kf)
        wj = chan(rdir, 'Wj', kf)
        kap = 2.0 * cd / (math.pi * CW.D_LOG * (1.0 - phi) ** 3)
        hdn = h[I_TRAP + 1:I_TRAP + 5].mean()
        hup = h[I_TRAP - 2]
        xs, hs = gvf(hdn, wj[I_TRAP - 1], kap, phi, I_TRAP - 1)
        hana = hs[1]
        ratio = (hup - hdn) / (hana - hdn)
        print('%-14s κ0 = %.4f 1/m  w_j = %.4f m  h_dn = %.4f  h_up = %.4f  h_ana = %.4f  ratio %.4f'
              '  max difference between the upstream depth and the gradually varied flow solution %.4f m' % (rdir, kap, wj[I_TRAP - 1], hdn, hup, hana, ratio,
                                                np.abs(h[I_TRAP - 2::-1][:len(hs) - 1] - hs[1:]).max()))
        for ax in (a, b):
            ax.plot(*F.steps(xc, h), color=F.SERIES[k], lw=1.4, label=lab, zorder=4)
            ax.plot(xs, hs, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=5,
                    label=T('漸変流の式の解(h_dn から上流へ)', 'gradually-varied-flow solution (upstream from h_dn)') if k == 0 else None)
        lo, hi = hdn + 0.97 * (hana - hdn), hdn + 1.03 * (hana - hdn)
        F.band(b, lo, hi, label=T('許容(上昇量の ±3 %)', 'tolerance (±3 % of the rise)') if k == 0 else None)
        b.plot([(I_TRAP - 1.5) * DX], [hana], marker='D', ms=6, color=F.THEORY, ls='none', zorder=6,
               label=T('解析 h_ana(列 %d)' % (I_TRAP - 1), 'analytic h_ana (column %d)' % (I_TRAP - 1)) if k == 0 else None)
        b.plot([(I_TRAP - 1.5) * DX], [hup], marker='o', ms=6, color=F.SERIES[k], mec='white', ls='none', zorder=7)
        F.label(b, (I_TRAP - 2.4) * DX, hup + (0.11 if k == 0 else 0.13),
                T('h_up %.4f m、h_ana %.4f m\n上昇量の比 %.4f' % (hup, hana, ratio),
                  'h_up %.4f m, h_ana %.4f m\nratio of rises %.4f' % (hup, hana, ratio)), ha='right', va='center')
    for ax in (a, b):
        ax.plot(*F.steps(xc, h0), color=F.SERIES[2], lw=1.2,
                label=T('構成 5d(流れへの作用なし = 流木なしと同じ流れ)', 'config. 5d (no effect on the flow = flow without driftwood)'),
                zorder=4)
        ax.axvline((I_TRAP - 0.5) * DX, color=F.WALL, lw=0.8, ls=(0, (1, 1.5)))
        F.grid(ax)
    F.note(a, (I_TRAP - 0.5) * DX + 4, 3.05, T('捕捉セル(列 %d)' % I_TRAP, 'trap cells (column %d)' % I_TRAP), va='center')
    F.note(a, (I_TRAP + 5) * DX + 4, 2.25, T('h_dn の区間', 'h_dn window'), va='center')
    a.set_xlim(0, NX * DX)
    a.set_ylim(1.9, 3.15)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('水深(水路の 4 セルの平均) (m)', 'depth (mean of the 4 channel cells) (m)'))
    a.set_title(T('(a) 構成 5・5a: 40 分の水深の縦断。集積 20 m³(w_j = 0.2 m)の堰上げ',
                  '(a) Configs. 5 and 5a: depth profile at 40 min; backwater from a 20 m³ jam (w_j = 0.2 m)'))
    a.legend(loc='upper left', ncol=1)
    b.set_xlim((I_TRAP - 10) * DX, (I_TRAP + 8) * DX)
    b.set_ylim(1.9, 3.2)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('水深 (m)', 'depth (m)'))
    b.set_title(T('(b) 判定 (4): 集積のまわりの拡大', '(b) Check (4): close-up around the jam'))
    handles, labels = b.get_legend_handles_labels()
    keep = [i for i, l in enumerate(labels) if l.startswith(('許容', '解析', 'tolerance', 'analytic'))]
    b.legend([handles[i] for i in keep], [labels[i] for i in keep], loc='lower left')

    # (c) 集積した割合と dw/dA = E_eff(w) の解
    e = 0.3
    A = np.linspace(1e-4, 0.25, 400)
    c.plot(A, np.full_like(A, e), color=F.THEORY, lw=1.0, label=T('解: 捕捉率 E = 0.3 のまま', 'solution: E = 0.3 throughout'))
    c.plot(A, [CW.grow_share(e, 0.2, x)[0] for x in A], color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('解: dw_jamgrow = 0.2', 'solution: dw_jamgrow = 0.2'))
    c.plot(A, [CW.grow_share(e, 0.02, x)[0] for x in A], color=F.THEORY, lw=1.0, ls=(0, (1, 1.2)),
           label=T('解: dw_jamgrow = 0.02', 'solution: dw_jamgrow = 0.02'))
    for k, (rdir, wf, lab) in enumerate((('result_jamoff', None, T('構成 5d', 'config. 5d')),
                                         ('result_jamgrow', 0.2, T('構成 5f', 'config. 5f')),
                                         ('result_jamgrow2', 0.02, T('構成 5g', 'config. 5g')))):
        led = CW.ledger_last(path(rdir))
        frac = led['trap_m3'] / led['rec_hyd_m3']
        atot = led['rec_hyd_m3'] / (W * DX * DX)
        ana = e if wf is None else CW.grow_share(e, wf, atot)[0]
        F.rect(c, atot - 0.006, ana * 0.97, 0.012, ana * 0.06, F.BAND, zorder=2,
               label=T('許容(解の ±3 %)', 'tolerance (±3 % of the solution)') if k == 0 else None)
        c.plot([atot], [frac], marker='o', ms=7, color=F.SERIES[2 + k], mec='white', ls='none', zorder=5,
               label=T('%s %.4f(解 %.4f)' % (lab, frac, ana), '%s %.4f (solution %.4f)' % (lab, frac, ana)))
        print('%-16s jammed share %.4f  solution %.4f  ratio %.4f  arrived A = %.3f m3/m2' % (rdir, frac, ana, frac / ana, atot))
    c.set_xlim(0, 0.25)
    c.set_ylim(0, 1.08)
    F.grid(c)
    c.set_xlabel(T('捕捉セルの面積あたりに届いた流木の累積 A (m³/m²)', 'cumulative wood delivered per trap-cell area A (m³/m²)'))
    c.set_ylabel(T('集積した割合 w_j / A', 'jammed share w_j / A'))
    c.set_title(T('(c) 構成 5d・5f・5g: 集積した割合', '(c) Configs. 5d, 5f and 5g: jammed share'))
    c.legend(loc='upper left', bbox_to_anchor=(-0.02, -0.15), ncol=2, fontsize=7.2)
    F.save(fig, 'result.webp')


# ---------------------------------------------------------------- 構成 6
def culv_series(rdir, vj):
    """Check_woodjam.py culv の (2)(3) と同じ量を区間ごとに返す"""
    ca_full = 2.0 * KAP0 * vj / (C_BW * C_D)
    t, s = CW.read_log(path(rdir))
    tl, vl = CW.ledger_series(path(rdir), 'vol_jam_m3')
    cam = dict((round(a, 6), 2.0 * KAP0 * v / (C_BW * C_D)) for a, v in zip(tl, vl))
    out = []
    for k in range(1, len(t) - 1):
        qn = -C_ATOT * (s[k + 1] - s[k]) / (t[k + 1] - t[k])
        ha, hb = s[k] * C_ATOT / C_AUP, s[k + 1] * C_ATOT / C_AUP
        hm = 0.5 * (ha + hb)
        ca_a, ca_m, ca_b = cam[round(t[k], 6)], cam[round(0.5 * (t[k] + t[k + 1]), 6)], cam[round(t[k + 1], 6)]
        qm, reg = CW.culv_law(hm, ca_m)
        ql = (CW.culv_law(ha, ca_a)[0] + 4.0 * qm + CW.culv_law(hb, ca_b)[0]) / 6.0
        q0 = (CW.culv_law(ha, 0.0)[0] + 4.0 * CW.culv_law(hm, 0.0)[0] + CW.culv_law(hb, 0.0)[0]) / 6.0
        out.append((hm, qn, ql, q0, reg))
    return ca_full, out, (tl, vl)


def result_culvert():
    fig, ax = F.figure(2, 2, width=11.0, height=7.6, gridspec_kw=dict(hspace=0.42, wspace=0.26))
    a, b, c, d = ax[0, 0], ax[0, 1], ax[1, 0], ax[1, 1]
    hh = np.linspace(0.3, 3.0, 300)
    F.band(b, -0.5, 0.5, label=T('許容 ±0.5 %', 'tolerance ±0.5 %'))
    confs = (('result_jamculv', 0.5, T('構成 6(0.5 m³)', 'config. 6 (0.5 m³)')),
             ('result_jamculv3', 0.06, T('構成 6a(0.06 m³)', 'config. 6a (0.06 m³)')))
    for k, (rdir, vj, lab) in enumerate(confs):
        ca, ser, (tl, vl) = culv_series(rdir, vj)
        hm = np.array([r[0] for r in ser]); qn = np.array([r[1] for r in ser])
        ql = np.array([r[2] for r in ser]); q0 = np.array([r[3] for r in ser])
        pipe = np.array([r[4] == 'pipe' for r in ser])
        a.plot(hh, [CW.culv_law(x, ca)[0] for x in hh], color=F.THEORY, lw=1.0, ls='-' if k == 0 else (0, (4, 2)),
               label=T('流量則 C_A = %.2f' % ca, 'discharge law C_A = %.2f' % ca), zorder=3)
        a.plot(hm, qn, marker='o', ms=3.5, ls='none', color=F.SERIES[k], label=lab + T(': −A ΔS/Δt', ': −A ΔS/Δt'), zorder=4)
        err = 100.0 * (qn / ql - 1.0)
        b.plot(hm[~pipe], err[~pipe], marker='o', ms=4, ls='none', color=F.SERIES[k],
               label=lab + T('(堰が支配)', ' (weir controls)'), zorder=4)
        if pipe.any():
            b.plot(hm[pipe], err[pipe], marker='o', ms=5, ls='none', mfc='white', mec=F.SERIES[k], mew=1.3,
                   label=lab + T('(満管が支配)', ' (full pipe controls)'), zorder=4)
        imax = int(np.argmax(np.abs(err)))
        F.label(b, hm[imax] + (0.0 if k == 0 else 0.05), err[imax] - (0.24 if k == 0 else 0.07),
                T('最大 %.4f %%' % abs(err[imax]), 'max %.4f %%' % abs(err[imax])), ha='right' if k == 0 else 'left',
                va='center')
        tt = np.array(tl) / 60.0
        c.plot(tt, np.array(vl) / vj * 100.0, color=F.SERIES[k], lw=1.4, marker='o', ms=3, label=lab)
        print('%-16s C_A = %.4f  intervals %d  h1 %.3f → %.3f m  max |Q/Q_law − 1| %.4f %%  Q/Q_0 %.3f to %.3f'
              '  full pipe %d, weir %d intervals  at 600 s %.2f %%' % (rdir, ca, len(ser), hm.max(), hm.min(), np.abs(err).max(),
                                                       (qn / q0).min(), (qn / q0).max(), pipe.sum(), (~pipe).sum(),
                                                       100.0 * vl[tl.index(600.0)] / vj))
    a.plot(hh, [CW.culv_law(x, 0.0)[0] for x in hh], color=F.THEORY, lw=1.0, ls=(0, (1, 1.2)),
           label=T('流量則 集積なし(C_A = 0)', 'discharge law without jam (C_A = 0)'), zorder=3)
    a.set_xlim(0.3, 3.0)
    a.set_ylim(0, 8.2)
    F.grid(a)
    a.set_xlabel(T('上流槽の平均水深 h₁ (m)', 'mean depth of the upstream pool h₁ (m)'))
    a.set_ylabel(T('カルバートの流量 Q (m³/s)', 'culvert discharge Q (m³/s)'))
    a.set_title(T('(a) 構成 6・6a: 流量と流量則', '(a) Configs. 6 and 6a: discharge and the law'))
    hd_, lb_ = a.get_legend_handles_labels()
    order = [1, 3, 0, 2, 4]
    a.legend([hd_[i] for i in order], [lb_[i] for i in order], loc='upper left', fontsize=7.2)
    b.set_xlim(0.3, 3.0)
    b.set_ylim(-0.7, 0.7)
    F.grid(b)
    b.set_xlabel(T('上流槽の平均水深 h₁ (m)', 'mean depth of the upstream pool h₁ (m)'))
    b.set_ylabel(T('Q / Q_law(V_j(t)) − 1 (%)', 'Q / Q_law(V_j(t)) − 1 (%)'))
    b.set_title(T('(b) 判定 (2): 流量則との差(出力間隔 600 s ごと)', '(b) Check (2): difference from the law (per 600 s interval)'))
    b.legend(loc='lower left', fontsize=7.2, ncol=2)

    c.axvspan(0, 10, color=F.WINDOW, lw=0, zorder=0)
    F.note(c, 10.5, 30, T('最初の区間(0〜10 分)は判定から外す', 'the first interval (0–10 min) is not judged'), va='center')
    c.set_xlim(0, 40)
    c.set_ylim(0, 103)
    F.grid(c)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('流入口の集積 V_j(t) / V_j (%)', 'jam at the inlet V_j(t) / V_j (%)'))
    c.set_title(T('(c) 構成 6・6a: 流入口の集積の出来上がり', '(c) Configs. 6 and 6a: build-up of the jam at the inlet'))
    c.legend(loc='lower right')

    # (d) 構成 6h: 引いた水の割合と集積した割合
    rdir = 'result_jamculvshare'

    def flux(k):
        return np.array([[float(v) for v in ln.split(',')[1:3]] for ln in open(path(rdir, 'fluxes', 'flux%04d.csv' % k))
                         if ln.strip() and not ln.startswith('#')])
    fin, fmid = flux(1), flux(2)
    tm = fin[1:, 0]
    sh = (fin[1:, 1] - fmid[1:, 1]) / fin[1:, 1]
    share = sh[-1]
    led = CW.ledger_last(path(rdir))
    frac = led['trap_m3'] / led['rec_hyd_m3']
    trec = float(nml('param_jamculvshare.txt', 'dw_wrec'))
    tgen = STOCK / trec / 60.0
    d.axvspan(0, tgen, color=F.WINDOW, lw=0, zorder=0)
    F.note(d, tgen / 2, 0.1550, T('流木の発生(0〜%g 分)' % round(tgen, 1), 'wood generated (0–%g min)' % round(tgen, 1)),
           ha='center', va='center')
    F.band(d, share * 0.99, share * 1.01, label=T('許容(Q_c/Q_in の ±1 %)', 'tolerance (±1 % of Q_c/Q_in)'))
    d.plot(tm, sh, color=F.SERIES[2], lw=1.4, marker='o', ms=2.5,
           label=T('引いた水の割合 Q_c/Q_in(断面流量)', 'share of the water drawn Q_c/Q_in (transects)'))
    d.plot([tm[-1]], [frac], marker='D', ms=7, color=F.SERIES[3], ls='none', zorder=6,
           label=T('集積した割合 %.5f(終了時)' % frac, 'jammed share %.5f (at the end)' % frac))
    F.label(d, tm[-1] - 1, share * 1.0115, 'Q_c/Q_in = %.5f' % share, ha='right', va='bottom')
    print('%-16s Q_c/Q_in = %.5f (1 min %.4f, 2 min %.4f, 10 min %.4f)  jammed share %.5f  ratio %.4f'
          % (rdir, share, sh[0], sh[1], sh[9], frac, frac / share))
    d.set_xlim(0, 62)
    d.set_ylim(0.142, 0.156)
    F.grid(d)
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('割合', 'share'))
    d.set_title(T('(d) 構成 6h: 本流の一部を引くカルバートの流入口', '(d) Config. 6h: inlet of a culvert drawing part of the flow'))
    d.legend(loc='lower right', fontsize=7.2)
    F.save(fig, 'result_culvert.webp')


if __name__ == '__main__':
    setup()
    setup_jam()
    driftwood_maps()
    result_jam()
    result_culvert()
