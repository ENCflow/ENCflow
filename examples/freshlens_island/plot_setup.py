#!/usr/bin/env python3
"""examples/freshlens_island の説明図(計算結果を使わない)。

  python3 plot_setup.py        → figs/island.png・figs/setup.png(日本語)
  python3 plot_setup.py en     → en/figs/(英語)

  island.png   実際の島で加わることと、海面上昇への応答の型の模式図(データを使わない。縮尺は誇張)。
               淡水レンズができるしくみ(Ghyben–Herzberg の関係・Dupuit 近似・淡塩2層のセル)は
               examples/freshlens_lab の mechanism.png にまとめ、ここでは繰り返さない
  setup.png    楕円の島の格子と観測点、海面上昇の模擬実験の 3 通りの島の断面
               (gen_case.py の data/ と obs/ の観測の位置だけから描く)
"""
import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

EN = len(sys.argv) > 1 and sys.argv[1] == 'en'
matplotlib.rcParams['font.family'] = ['DejaVu Sans'] if EN else ['IPAGothic', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
T = (lambda ja, en: en) if EN else (lambda ja, en: ja)
OUT = os.path.join('en', 'figs') if EN else 'figs'

C_FRESH, C_SALT = '#9ecae1', '#1f4e9c'          # plot_results.py と同じ
C_DRY, C_BASE = '#e8d9b5', '#b9a78c'
C_WT, C_TXT, C_RAIN = '#2c7fb8', '0.15', '#5b9bd5'
C_VAR = {'cliff': '#257de0', 'shallow': '#00b894', 'low': '#f47230'}   # plot_results.py と同じ
A, B, DX, NX, NY = 2843.5, 2055.4, 200.0, 33, 25


def arrow(ax, x0, y0, x1, y1, color, lw=1.4, style='-|>', ms=9):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle=style, color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=ms))


def clean(ax):
    ax.set_xticks([])
    ax.set_yticks([])


def lens(x, L, h0, d0, x0=0.0):
    """模式の楕円形のレンズ(地下水面 η と界面 ζ)"""
    r = np.clip(1.0 - ((x - x0) / L) ** 2, 0.0, None)
    return h0 * np.sqrt(r), -d0 * np.sqrt(r)


# ---------------------------------------------------------------------------------------------
def panel_real(ax):
    """(a) 実際の島: 混合域、観測孔の電気伝導度、涵養と透水性のむら"""
    x = np.linspace(-6, 6, 600)
    L, xc = 4.6, -0.8                       # 陸の半幅と、北へ寄ったレンズの中心
    land = np.abs(x) <= L
    # 北(左)と南(右)で別の半幅にして、レンズが両方の海岸に届くように
    r = np.where(x < xc, (x - xc) / (L + xc), (x - xc) / (L - xc))
    sq = np.sqrt(np.clip(1.0 - r ** 2, 0.0, None))
    eta = np.where(land, 0.6 * sq, 0.0)
    zeta = np.where(land, -5.0 * sq, 0.0)
    ground = np.where(land, 1.8 + 0.6 * np.exp(-((x + 2.6) / 0.9) ** 2), np.nan)
    base = -7.0
    ax.fill_between(x, base - 0.6, base, color=C_BASE, lw=0)
    ax.fill_between(x, base, 0.0, where=~land, color=C_SALT, alpha=0.9, lw=0)
    ax.fill_between(x, base, ground, where=land, color=C_DRY, lw=0)
    ax.fill_between(x, base, eta, where=land, color=C_FRESH, lw=0)
    # 混合域: 界面の上下 mix の帯で、淡水から塩水へ濃くなる
    mix = 0.8
    inner = land & (zeta < -0.3)
    ax.fill_between(x, base, zeta - mix, where=inner, color=C_SALT, alpha=0.9, lw=0)
    nb = 14
    for k in range(nb):
        lo = zeta - mix + 2 * mix * k / nb
        ax.fill_between(x, lo, lo + 2 * mix / nb, where=inner, color=C_SALT, alpha=0.9 * (1 - (k + 0.5) / nb), lw=0)
    near = land & ~inner
    ax.fill_between(x, base, np.minimum(zeta, 0.0), where=near, color=C_SALT, alpha=0.9, lw=0)
    ax.plot(x[land], eta[land], color=C_WT, lw=1.0)
    ax.plot(x[inner], zeta[inner], color='w', lw=0.9, ls='--')
    ax.plot(x[land], ground[land], color='k', lw=0.8)
    for xr in (-3.6, -3.0, -2.4, -1.8):
        arrow(ax, xr, 3.6, xr, ground[np.argmin(abs(x - xr))] + 0.05, C_RAIN, lw=1.3, ms=8)
    for xr in (0.6, 1.8, 3.0):
        arrow(ax, xr, 3.1, xr, ground[np.argmin(abs(x - xr))] + 0.05, C_RAIN, lw=0.8, ms=7)
    ax.text(-4.6, 3.75, T('北: 古砂丘で涵養が多い', 'north: old dunes, more recharge'), fontsize=8, color=C_RAIN)
    ax.text(2.5, 3.25, T('南', 'south'), fontsize=8, color=C_RAIN)
    # 観測孔と電気伝導度の深さ分布
    xw = 1.4
    ax.plot([xw, xw], [ground[np.argmin(abs(x - xw))], -6.4], color='0.25', lw=2.0)
    ins = ax.inset_axes([0.8, 0.14, 0.17, 0.66])
    dep = np.linspace(0, 1, 200)
    ec = 30 + 4600 / (1 + np.exp(-(dep - 0.62) / 0.06))
    ins.semilogx(ec, -dep, color=C_SALT, lw=1.4)
    ins.axvline(200, color='0.5', lw=0.6, ls=':')
    ins.axvline(2000, color='#c0392b', lw=0.8, ls='--')
    ins.set_xlim(20, 8000)
    ins.set_xticks([100, 1000])
    ins.set_xticklabels(['100', '1000'], fontsize=6.5)
    ins.set_yticks([])
    ins.set_xlabel(T('電気伝導度 (mS/m)', 'EC (mS/m)'), fontsize=7)
    ins.set_ylabel(T('深さ', 'depth'), fontsize=7)
    ins.set_title(T('観測孔の深さ分布(模式)', 'borehole profile (schematic)'), fontsize=7.5)
    ins.text(170, -0.06, '200', fontsize=6.5, ha='right', va='top', color='0.4')
    ins.text(2300, -0.95, '2000', fontsize=6.5, color='#c0392b')
    ax.annotate('', xy=(6.75, -1.2), xytext=(xw + 0.1, -1.2),
                arrowprops=dict(arrowstyle='->', color='0.4', lw=0.7, ls='--'))
    ax.text(-3.2, -0.9, T('200 mS/m 以下: かんがいに使える淡水', '≤ 200 mS/m: fresh enough for irrigation'), fontsize=7.5,
            color=C_TXT)
    ax.text(-0.9, -6.6, T('混合域(厚さ 5〜10 m)。2,000 mS/m の面(白い破線)はその中ほどで、この例題で比べる面',
                          'mixing zone (5–10 m thick); the 2,000 mS/m surface (white dashed) lies in its middle and is compared here'),
            fontsize=7.5, color='w', ha='center')
    ax.text(-0.8, 1.15, T('地下水面(中央で海面 +数十 cm)', 'water table (tens of cm above sea level at the centre)'),
            fontsize=7.5, color=C_WT, ha='center')
    ax.text(-5.9, 0.2, T('海', 'sea'), fontsize=8, color='w')
    ax.set_xlim(-6, 9.6)
    ax.set_ylim(base - 0.6, 4.3)
    clean(ax)
    ax.set_title(T('(a) 実際の島のレンズ: 混合域があり、涵養と透水性のむらで北へ偏る(石田ら 2010・白旗ら 2019)',
                   '(a) A real island lens: a mixing zone, and a lean to the north from uneven recharge and permeability (Ishida et al. 2010; Shirahata et al. 2019)'),
                 loc='left', fontsize=10)


def panel_slr(ax, kind):
    """(b)〜(d) 海面上昇の 3 つの型(実線 = 今の海面、破線 = 上がった海面)"""
    x = np.linspace(-6, 6, 400)
    rise = 0.8
    if kind == 'cliff':
        L0 = L1 = 4.6
        base = -6.5
        ground = np.where(np.abs(x) <= 4.6, 2.2, np.nan)
    elif kind == 'shallow':
        L0 = L1 = 4.6
        base = -3.0
        ground = np.where(np.abs(x) <= 4.6, 2.2, np.nan)
    else:
        L0, L1 = 4.6, 2.6
        base = -6.5
        ground = np.where(np.abs(x) <= 4.6, 0.25 + 1.0 * (1 - np.abs(x) / 4.6), np.nan)
    land0 = np.abs(x) <= L0
    eta0, zeta0 = lens(x, L0, 0.45, 4.6)
    eta1, zeta1 = lens(x, L1, 0.45 * L1 / L0, 4.6 * L1 / L0)
    eta1 = eta1 + rise
    zeta1 = zeta1 + rise
    zeta0c = np.maximum(zeta0, base)
    ax.fill_between(x, base - 0.6, base, color=C_BASE, lw=0)
    ax.fill_between(x, base, 0.0, where=~land0, color=C_SALT, alpha=0.9, lw=0)
    ax.fill_between(x, base, ground, where=land0, color=C_DRY, lw=0)
    ax.fill_between(x, base, zeta0c, where=land0, color=C_SALT, alpha=0.9, lw=0)
    ax.fill_between(x, zeta0c, eta0, where=land0, color=C_FRESH, lw=0)
    ax.plot(x[land0], ground[land0], color='k', lw=0.8)
    ax.axhline(rise, color=C_SALT, lw=1.0, ls='--')
    ax.text(5.9, rise + 0.12, T('上がった海面', 'raised sea'), fontsize=7, ha='right', color=C_SALT)
    land1 = np.abs(x) <= L1
    ax.plot(x[land1], np.maximum(zeta1, base)[land1], color='#e8f1fb', lw=1.2, ls='--')
    ax.plot(x[land1], eta1[land1], color=C_WT, lw=1.0, ls='--')
    if kind == 'cliff':
        title = T('(b) 崖の海岸: レンズは海面と一緒に上がる', '(b) Cliff coast: the lens rises with the sea')
        note = T('体積はほとんど変わらない\n(涵養で決まる型)', 'volume hardly changes\n(recharge-limited)')
        for xr in (-2.0, 2.0):
            arrow(ax, xr, -4.2, xr, -4.2 + rise * 1.6, '#e8f1fb', lw=1.1, ms=7)
    elif kind == 'shallow':
        title = T('(c) 基盤が浅い: 底で切られたレンズに厚さが増す', '(c) Shallow base: the lens cut by the base thickens')
        note = T('体積がわずかに増える', 'volume increases slightly')
    else:
        title = T('(d) 低い島: 海岸線が後退し、湧水が出る', '(d) Low island: the coast retreats, springs appear')
        note = T('面積より大きく減る\n(地形で決まる型)', 'shrinks more than the area\n(topography-limited)')
        ax.fill_between(x, 0.0, rise, where=(np.abs(x) > L1) & land0, color=C_SALT, alpha=0.35, lw=0)
        for sgn in (-1, 1):
            arrow(ax, sgn * (L1 - 0.1), rise + 0.05, sgn * (L1 + 0.7), rise + 0.05, C_WT, lw=1.0, ms=6)
        ax.text(0, 1.75, T('湧水', 'springs'), fontsize=7, ha='center', color=C_WT)
    ax.text(0, base + 0.45, note, fontsize=7.5, ha='center', va='bottom', color='w' if kind != 'shallow' else C_TXT)
    ax.set_xlim(-6, 6)
    ax.set_ylim(base - 0.6, 3.0)
    clean(ax)
    ax.set_title(title, loc='left', fontsize=9)


def island():
    fig = plt.figure(figsize=(13.0, 8.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1], hspace=0.22, wspace=0.06, top=0.97, bottom=0.06)
    panel_real(fig.add_subplot(gs[0, :]))
    for i, kind in enumerate(('cliff', 'shallow', 'low')):
        panel_slr(fig.add_subplot(gs[1, i]), kind)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c, alpha=a) for c, a in
               ((C_FRESH, 1.0), (C_SALT, 0.9), (C_DRY, 1.0), (C_BASE, 1.0))]
    labels = [T('淡水', 'fresh water'), T('塩水', 'salt water'), T('地下水面より上の石灰岩', 'limestone above the water table'),
              T('不透水の基盤', 'impermeable base')]
    fig.legend(handles, labels, loc='lower center', ncol=4, fontsize=9, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(os.path.join(OUT, 'island.png'), dpi=110, bbox_inches='tight')
    plt.close(fig)


# ---------------------------------------------------------------------------------------------
def load(name):
    return np.loadtxt(os.path.join('data', name))


def read_obs():
    rows = [r for r in csv.reader(open('obs/tarama_ec2000.csv', encoding='utf-8')) if r and not r[0].startswith('#')]
    head = rows[0]
    return [dict(zip(head, r)) for r in rows[1:]]


def setup():
    sw = load('sw_cliff_000.txt')
    ext = [-(NX / 2) * DX, (NX / 2) * DX, -(NY / 2) * DX, (NY / 2) * DX]
    fig = plt.figure(figsize=(13.0, 7.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.05], height_ratios=[1, 1], wspace=0.2, hspace=0.3)
    ax = fig.add_subplot(gs[:, 0])
    img = np.where(sw > 0, 0, 1).astype(float)
    ax.imshow(img, extent=ext, origin='upper', cmap=ListedColormap([C_SALT, C_DRY]), vmin=0, vmax=1)
    th = np.linspace(0, 2 * np.pi, 300)
    ax.plot(A * np.cos(th), B * np.sin(th), color='k', lw=0.8, ls='--')
    for k in range(-NX // 2, NX // 2 + 1):
        ax.axvline((k + 0.5) * DX, color='0.55', lw=0.2)
    for k in range(-NY // 2, NY // 2 + 1):
        ax.axhline((k + 0.5) * DX, color='0.55', lw=0.2)
    for o in read_obs():
        e, n = float(o['east_m']), float(o['north_m'])
        if o['kind'] == 'borehole':
            ax.plot(e, n, 'o', ms=6, mfc='#c0392b', mec='k', mew=0.5)
        else:
            ax.plot(e, n, 'o', ms=5, mfc='w', mec='k', mew=0.7)
        ax.text(e + 60, n + 60, o['name'], fontsize=6.5)
    ax.plot([], [], 'o', ms=6, mfc='#c0392b', mec='k', mew=0.5, label=T('観測孔(7 本)', 'boreholes (7)'))
    ax.plot([], [], 'o', ms=5, mfc='w', mec='k', mew=0.7, label=T('既存井戸(電磁探査。12 本)', 'existing wells (EM survey; 12)'))
    ax.plot([], [], color='k', lw=0.8, ls='--', label=T('当てはめた楕円(2843 × 2055 m)', 'fitted ellipse (2843 × 2055 m)'))
    ax.legend(fontsize=7.5, loc='lower left', facecolor='white', framealpha=0.9, edgecolor='none')
    ax.set_xlabel(T('東 (m)', 'east (m)'))
    ax.set_ylabel(T('北 (m)', 'north (m)'))
    ax.set_title(T('(a) 多良間島に似せた楕円の島(Δx = 200 m、陸 461 セル)', '(a) Elliptical island modelled on Tarama (Δx = 200 m, 461 land cells)'),
                 loc='left', fontsize=10)

    jc = NY // 2
    xc = (np.arange(NX) - NX // 2) * DX

    def section(geo, cm=0):
        z = load('z_%s_%03d.txt' % (geo, cm))[jc]
        sd = load('sd_%s_%03d.txt' % (geo, cm))[jc]
        land = load('sw_%s_%03d.txt' % (geo, cm))[jc] == 0
        return np.where(land, z, np.nan), np.where(land, z - sd, np.nan), land

    ax = fig.add_subplot(gs[0, 1])
    z, bc, land = section('cliff')
    _, bs, _ = section('shallow')
    ax.step(xc, z, where='mid', color='k', lw=1.2, label=T('地盤 +12 m(両方の島)', 'ground +12 m (both islands)'))
    ax.step(xc, bc, where='mid', color=C_VAR['cliff'], lw=1.4,
            label=T('崖の海岸(基本の島)の帯水層の底 −45 m', 'cliff coast (base island): aquifer base −45 m'))
    ax.step(xc, bs, where='mid', color=C_VAR['shallow'], lw=1.4, ls='--',
            label=T('基盤が浅い島の帯水層の底 −8 m', 'shallow base: aquifer base −8 m'))
    ax.axhspan(-50, 0, xmin=0, xmax=1, color=C_SALT, alpha=0.08, lw=0)
    ax.axhline(0.0, color=C_SALT, lw=0.8)
    ax.text(0.01, 0.8, T('海面 0 m(+0.5・+1.0 m に上げる)', 'sea level 0 m (raised to +0.5 / +1.0 m)'), fontsize=7.5, color=C_SALT,
            transform=ax.get_yaxis_transform())
    ax.set_ylim(-50, 16)
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.legend(fontsize=7.5, loc='center right', facecolor='white', framealpha=0.9, edgecolor='none')
    ax.set_title(T('(b) 崖の海岸の島と、基盤が浅い島(東西の断面)', '(b) Cliff-coast and shallow-base islands (east–west section)'),
                 loc='left', fontsize=10)
    ax.tick_params(labelbottom=False)

    ax = fig.add_subplot(gs[1, 1])
    zl, _, land0 = section('low', 0)
    ax.step(xc, zl, where='mid', color=C_VAR['low'], lw=1.4, label=T('低い島の地盤(帯水層の底は −45 m)', 'low island ground (aquifer base −45 m)'))
    for cm, a in ((0, 0.0), (50, 0.5), (100, 1.0)):
        landc = load('sw_low_%03d.txt' % cm)[jc] == 0
        ax.axhline(a, color=C_SALT, lw=0.8, ls='-' if cm == 0 else ':')
        e = xc[landc]
        ax.plot([e.min() - DX / 2, e.max() + DX / 2], [a + 0.06, a + 0.06], color=C_SALT, lw=3, alpha=0.45,
                solid_capstyle='butt')
        ntot = int((load('sw_low_%03d.txt' % cm) == 0).sum())
        ax.text(e.max() + DX / 2 + 60, a + 0.06, T('海面 %+.1f m: 陸 %d セル' % (a, ntot) if cm else '海面 0 m: 陸 %d セル' % ntot,
                                                    'sea %+.1f m: %d land cells' % (a, ntot) if cm else 'sea 0 m: %d land cells' % ntot),
                fontsize=7.5, va='center', color=C_SALT)
    ax.set_ylim(-0.25, 2.7)
    ax.set_xlim(xc[0] - DX, xc[-1] + DX * 6)
    ax.set_xlabel(T('東 (m。島の中央の東西の断面)', 'east (m; east–west section through the centre)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.legend(fontsize=7.5, loc='upper left', facecolor='white', framealpha=0.9, edgecolor='none')
    ax.set_title(T('(c) 低い島: 海面以下になる陸は海にする(太線はこの断面で残る陸。セル数は島全体)',
                   '(c) Low island: land under the sea becomes sea\n(bars: land on this section; cells: whole island)'),
                 loc='left', fontsize=10)
    fig.savefig(os.path.join(OUT, 'setup.png'), dpi=110, bbox_inches='tight')
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    island()
    setup()


if __name__ == '__main__':
    main()
