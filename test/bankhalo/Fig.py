#!/usr/bin/env python3
"""test/bankhalo の図: 堤防付きの河道が南北に通る閉じた箱と、深く潜った堤防を越えてそろう両岸の水位。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_bankhalo.py・param.txt)から描く。結果図は ./Run.sh の結果(result・result_sect)を
読み、検定(Check_bankhalo.py)と同じ量(両岸の水位の平均と、Log.txt の水の量 S)と、閉じた箱の水の体積から
決まる共通の水位(平面積率 A0000 の重みの、初期の水位の平均)を描く。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_bankhalo import NX, NY, IC, value  # noqa: E402
from Check_bankhalo import read_s, read_matrix, side_means  # noqa: E402

DX = 10.0
W_CH = float(value('w', IC))             # サブグリッド河道幅 4 m
Z_CH = float(value('z', IC))             # 河床 −1 m
CREST = 0.5                              # 堤防の天端(堤内地の地盤 0 m + bank0)
E_W, E_C, E_E = (float(value('e', i)) for i in (0, IC, NX - 1))
SHORT = (T('河道幅', 'width'), T('河道幅 + σ', 'width + σ'))
CONF = (('result', T('河道幅だけ(param.txt)', 'channel width only (param.txt)')),
        ('result_sect', T('河道幅 + 断面形 σ(param_sect.txt)', 'width + section shape σ (param_sect.txt)')))


def level_inf():
    """閉じた箱で水位がそろった後の水位: 平面積率 w_f の重みの、初期の水位の平均(河道の水深は D を超えたまま)"""
    wf = np.array(read_matrix(os.path.join(HERE, 'result', 'A0000.txt')))
    e0 = np.array(read_matrix(os.path.join(HERE, 'result', 'E0000.txt')))
    return float((wf * e0).sum() / wf.sum())


def setup():
    fig = F.plt.figure(figsize=(11.0, 5.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.85, 1.3], wspace=0.18)
    a = fig.add_subplot(gs[0])
    b = fig.add_subplot(gs[1])

    # (a) 平面(北が上)。帯の境(np = 2 と 4)が河道を横切る
    L, Wd = NX * DX, NY * DX
    F.rect(a, 0, 0, L, Wd, F.GROUND)
    F.rect(a, IC * DX, 0, DX, Wd, F.WATER)
    F.cellgrid(a, 0, L, 0, Wd, DX, DX, color='white', lw=0.5)
    for x in (IC * DX, (IC + 1) * DX):
        a.plot([x, x], [0, Wd], color=F.WALL, lw=2.4, zorder=4, solid_capstyle='butt')
    a.add_patch(F.plt.Rectangle((0, 0), L, Wd, fill=False, ec=F.WALL, lw=2.4, zorder=5))
    for n, (rows, ls, col) in enumerate((((8,), '-', F.SERIES[0]), ((4, 12), (0, (3, 2)), F.SERIES[1]))):
        for r in rows:
            y = Wd - r * DX
            a.plot([-8, L + 8], [y, y], color=col, lw=1.4, ls=ls, zorder=6, clip_on=False)
    a.plot([-8, L + 8], [Wd - 8 * DX] * 2, color=F.SERIES[0], lw=1.4, zorder=6, clip_on=False,
           label=T('帯の境(np = 2・4)', 'band boundary (np = 2, 4)'))
    a.plot([], [], color=F.SERIES[1], lw=1.4, ls=(0, (3, 2)), label=T('帯の境(np = 4 だけ)', 'band boundary (np = 4 only)'))
    a.plot([], [], color=F.WALL, lw=2.4, label=T('堤防(天端 0.5 m)と箱の壁', 'levees (crest 0.5 m) and box walls'))
    F.label(a, 45, 100, T('西岸\n水位 %.2f m' % E_W, 'west bank\nlevel %.2f m' % E_W), ha='center', va='center')
    F.label(a, 155, 100, T('東岸\n水位 %.2f m' % E_E, 'east bank\nlevel %.2f m' % E_E), ha='center', va='center')
    F.label(a, (IC + 0.5) * DX, Wd + 4, T('河道(列 10)', 'channel (column 10)'), ha='center', va='bottom')
    a.set_xlim(-10, L + 10)
    a.set_ylim(-34, Wd + 16)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.legend(loc='lower center', ncol=1, bbox_to_anchor=(0.5, -0.02), fontsize=7.5)
    a.set_title(T('(a) 平面(20 × 16 セル、Δx = Δy = 10 m。北が上)', '(a) Plan (20 × 16 cells, Δx = Δy = 10 m; north up)'))

    # (b) 横断(セルの値のまま。堤防は河道のセルの両側の辺に立つ仮想の壁)
    cols = np.arange(NX)
    xc = (cols + 0.5) * DX
    zb = np.array([float(value('z', i)) for i in cols])
    eta = np.array([float(value('e', i)) for i in cols])
    zmin = -1.4
    F.section(b, xc, zb, eta, zmin=zmin)
    for x in (IC * DX, (IC + 1) * DX):
        b.plot([x, x], [0.0, CREST], color=F.WALL, lw=3.0, zorder=6, solid_capstyle='butt')
    F.dim(b, (55, 0.0), (55, E_W), '%.2f m' % E_W, offset=(4, 0), ha='left')
    F.dim(b, (145, 0.0), (145, E_E), '%.2f m' % E_E, offset=(4, 0), ha='left')
    F.dim(b, (84, 0.0), (84, CREST), T('天端 0.5 m', 'crest 0.5 m'), offset=(-2, 0), ha='right')
    F.dim(b, (IC * DX, -1.22), ((IC + 1) * DX, -1.22), '10 m', offset=(0, -0.0))
    F.label(b, (IC + 0.5) * DX, 1.62, T('河道 %.3f m' % E_C, 'channel %.3f m' % E_C), ha='center', va='bottom')
    F.note(b, (IC + 0.5) * DX, 1.9, T('河道のセル: 幅 4 m(平面積率 0.4)の河道として水を数える',
                                      'channel cell: water counted as a 4 m wide channel (planar fraction 0.4)'),
           ha='center', va='bottom', color=F.TEXT)
    F.label(b, 45, -0.7, T('堤内地の地盤 0 m', 'landside ground 0 m'), ha='center', va='center')
    F.label(b, 104, -0.7, T('河床 −1 m', 'bed −1 m'), ha='left', va='center')
    b.set_xlim(0, NX * DX)
    b.set_ylim(zmin, 2.2)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'elevation (m)'))
    b.set_title(T('(b) 横断(初期。堤防は深く潜っている。閉じた箱で 10 分)',
                  '(b) Cross-section at the start (levees deeply submerged; closed box, 10 min)'))
    F.save(fig, 'setup.webp')


def result():
    fig, (a, b, c) = F.figure(1, 3, width=12.2, height=4.0, gridspec_kw=dict(width_ratios=[1.3, 1.0, 1.0]))
    xc = (np.arange(NX) + 0.5) * DX

    # (a) 列ごとの水位(行の平均)。初期と 10 分後
    e0 = np.array(read_matrix(os.path.join(HERE, 'result', 'E0000.txt'))).mean(axis=0)
    einf = level_inf()
    a.plot(xc, e0, color=F.TEXT2, lw=1.0, ls=(0, (1, 1.5)), marker='o', ms=3, label=T('初期', 'initial'))
    a.axhline(einf, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=1,
              label=T('体積から決まる共通の水位 %.4f m' % einf, 'common level from the volume, %.4f m' % einf))
    for n, (res, lab) in enumerate(CONF):
        e1 = np.array(read_matrix(os.path.join(HERE, res, 'E0001.txt'))).mean(axis=0)
        a.plot(xc, e1, color=F.SERIES[n], lw=1.4, marker='o', ms=5 - 2 * n, label=T('10 分後: ', '10 min: ') + SHORT[n])
    a.axvspan(IC * DX, (IC + 1) * DX, color=F.WINDOW, lw=0, zorder=0)
    F.note(a, (IC + 0.5) * DX, 1.443, T('河道', 'channel'), ha='center')
    a.set_xlim(0, NX * DX)
    a.set_ylim(1.44, 1.53)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('水位(行の平均) (m)', 'water level, row mean (m)'))
    a.set_title(T('(a) 両岸の水位', '(a) Water levels on both banks'))
    a.legend(loc='upper right', fontsize=7.2)
    F.grid(a)

    # (b) 判定 2・3: 両岸の水位差と、東岸の水位の上がり(許容の範囲を項目ごとに塗る)
    vals = []
    for res, lab in CONF:
        w0, ea = side_means(read_matrix(os.path.join(HERE, res, 'E0000.txt')))
        w1, eb = side_means(read_matrix(os.path.join(HERE, res, 'E0001.txt')))
        vals.append((w0 - ea, w1 - eb, eb - ea))
    d0 = vals[0][0]
    einf = level_inf()
    YD, YR = (3.0, 2.4), (1.0, 0.4)             # 判定 2 の行・判定 3 の行
    XMAX = 60.0
    F.rect(b, 0.0, 2.05, 0.5 * d0 * 1000, 1.3, F.BAND, zorder=0)
    F.rect(b, 5.0, 0.05, XMAX - 5.0, 1.3, F.BAND, zorder=0)
    for n, (dd0, dd1, rise) in enumerate(vals):
        col = F.SERIES[n]
        b.annotate('', xy=(dd1 * 1000, YD[n]), xytext=(dd0 * 1000, YD[n]),
                   arrowprops=dict(arrowstyle='->', color=col, lw=1.2), zorder=4)
        b.plot(dd0 * 1000, YD[n], 'o', mfc='white', mec=col, ms=6, zorder=5)
        b.plot(dd1 * 1000, YD[n], 'o', color=col, ms=6, zorder=5)
        F.note(b, dd1 * 1000 + 1.2, YD[n] + 0.1, '%.3f mm' % (dd1 * 1000), va='bottom', color=F.TEXT)
        b.annotate('', xy=(rise * 1000, YR[n]), xytext=(0.0, YR[n]),
                   arrowprops=dict(arrowstyle='->', color=col, lw=1.2), zorder=4)
        b.plot(rise * 1000, YR[n], 'o', color=col, ms=6, zorder=5)
        b.plot([(einf - E_E) * 1000] * 2, [YR[n] - 0.22, YR[n] + 0.22], color=F.THEORY, lw=1.4, zorder=6)
        F.note(b, rise * 1000 + 2.2, YR[n] + 0.05, '%.2f mm' % (rise * 1000), va='bottom', color=F.TEXT)
    F.note(b, 0.5, 3.4, T('判定 2: 水位差 d₁ < d₀/2(塗りが許容)\n○ 初期 d₀ = %.0f mm、● 10 分後' % (d0 * 1000),
                          'Item 2: difference d₁ < d₀/2 (shaded: allowed)\n○ initial d₀ = %.0f mm, ● after 10 min' % (d0 * 1000)),
           va='bottom', color=F.TEXT)
    F.note(b, 0.5, 1.4, T('判定 3: 東岸の上がり > 5 mm(塗りが許容)\n縦の黒線: 体積から決まる上がり %.2f mm' % ((einf - E_E) * 1000),
                          'Item 3: east-side rise > 5 mm (shaded: allowed)\nblack tick: rise from the volume, %.2f mm'
                          % ((einf - E_E) * 1000)), va='bottom', color=F.TEXT)
    b.set_yticks(list(YD) + list(YR))
    b.set_yticklabels([T('河道幅', 'width'), T('河道幅 + σ', 'width + σ')] * 2)
    b.set_xlim(0, XMAX)
    b.set_ylim(0.0, 4.0)
    b.set_xlabel(T('両岸の水位の平均の差・上がり (mm)', 'difference or rise of the bank means (mm)'))
    b.set_title(T('(b) 判定 2・3(10 分後)', '(b) Items 2 and 3 (after 10 min)'))
    F.grid(b, axis='x')

    # (c) 判定 1: 水の量 S の相対変化
    for n, (res, lab) in enumerate(CONF):
        s = np.array(read_s(os.path.join(HERE, res, 'Log.txt')))
        t = np.arange(s.size) * 60.0
        dev = np.abs(s / s[0] - 1.0)
        c.plot(t[1:], np.maximum(dev[1:], 1e-17), color=F.SERIES[n], marker='o', ms=6 - 3 * n, lw=1.2, label=SHORT[n])
    c.axhline(1e-12, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(c, 20, 1.6e-12, T('許容 1e-12', 'tolerance 1e-12'), va='bottom')
    F.note(c, 20, 1.4e-17, T('S は印字の 15 桁で変わらない(0 を 1e-17 に描く)',
                             'S unchanged in all 15 printed digits (zero drawn at 1e-17)'), va='bottom')
    c.set_yscale('log')
    c.set_ylim(5e-18, 1e-10)
    c.set_xlim(0, 620)
    c.set_xlabel(T('時刻 (s)', 'time (s)'))
    c.set_ylabel(T('|S/S₀ − 1|', '|S/S₀ − 1|'))
    c.set_title(T('(c) 判定 1: 閉じた箱の水の量', '(c) Item 1: water in the closed box'))
    c.legend(loc='center right', fontsize=7.5)
    F.grid(c)
    fig.tight_layout()
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
