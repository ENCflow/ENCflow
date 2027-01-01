#!/usr/bin/env python3
"""test/borefront の README の図(Run.sh の後に実行する)。

  python3 Fig.py        日本語の図(figs/)
  python3 Fig.py en     英語の図(en/figs/)

  setup.webp   構成 tank の平面と、構成 line・steady の縦断(make_init.py の入力と、Stoker の解)
  result.svg   段波のまわりの水深(u0 = −1.6・+2 m/s)と、一様な流速ごとの尖りの高さ・先頭の位置(result_<case>/)
依存: numpy, matplotlib, Pillow(図の保存。test/Scripts/figsave.py)。計算本体の外で、CI では回さない
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
import make_init as mi  # noqa: E402
import Check_borefront as C  # noqa: E402

T, S, plt = F.T, F.SERIES, F.plt


def fig_setup():
    fig, axs = plt.subplots(1, 3, figsize=(13.6, 4.0), gridspec_kw=dict(width_ratios=(1.25, 1.1, 1.0)))
    # (a) tank の平面
    ax = axs[0]
    nx, ny, dx = mi.TANK_NX, mi.TANK_NY, mi.TANK_DX
    x, y = (np.arange(nx) + 0.5) * dx, (np.arange(ny) + 0.5) * dx
    z = np.array([[mi.tank_bed(a, b) for a in x] for b in y])
    h = np.array([[mi.tank_depth(a, b) for a in x] for b in y])
    img = np.ones(z.shape + (3,))
    rgb = F.matplotlib.colors.to_rgb
    img[:] = rgb('#dcebfb')
    img[h > 3.0] = rgb(F.WATER_LINE)
    img[h <= 0.0] = rgb(F.GROUND)
    img[z >= mi.TANK_ZC] = rgb(F.WALL)
    ax.imshow(img, extent=(0, nx * dx, 0, ny * dx), origin='lower', interpolation='nearest', aspect='equal')
    for k in range(1, 4):
        ax.axhline(k * ny * dx / 4, color=F.TEXT2, lw=0.7, ls=(0, (2, 3)))
    F.label(ax, 45, 30, T('貯水池\n水位 5 m', 'reservoir\nlevel 5 m'), ha='center', va='center')
    F.label(ax, 175, 25, T('水深 1 m の水', 'water 1 m deep'), ha='center', va='center')
    F.label(ax, 150, 133, T('丘', 'hill'), ha='center', va='center')
    F.label(ax, 276, 30, T('斜面', 'slope'), ha='center', va='center')
    F.label(ax, 95, 184, T('堤体', 'dam'), ha='center', va='center')
    F.arrow(ax, (101, 80), (128, 80))
    for k, (a, b) in enumerate(mi.TANK_PROBES, 1):
        F.probe(ax, a, b, 'P%d' % k)
    ax.set_xlabel(T('東西の距離 (m)', 'distance from west to east (m)'))
    ax.set_ylabel(T('南北の距離 (m)', 'distance from south to north (m)'))
    ax.set_title(T('(a) 構成 tank の平面', '(a) Plan of the tank configuration'))
    # (b) line の縦断
    ax = axs[1]
    case, t = 'on_p00', mi.LINE_TT
    xx = np.linspace(0.0, mi.LINE_NX * mi.LINE_DX, 2641)
    e = np.array([mi.line_exact(case, a, t) for a in xx])
    ax.fill_between(xx / 1000, 0, e, color=F.WATER, lw=0)
    ax.plot(xx / 1000, e, color=F.WATER_LINE, lw=1.6, label=T('160 秒後の解', 'solution after 160 s'))
    ax.plot(xx / 1000, np.where(xx < mi.LINE_XD, *mi.WEAK), color=F.TEXT, lw=1.2, ls=(0, (4, 3)), label=T('始めの水深', 'initial depth'))
    hm, um, s = mi.stoker(*mi.WEAK)
    xb = (mi.LINE_XD + s * t) / 1000
    F.arrow(ax, (xb + 0.05, 3.5), (xb + 0.75, 3.5))
    F.label(ax, xb + 0.1, 3.95, T('段波 7.06 m/s\n(+ u₀)', 'bore 7.06 m/s\n(+ u₀)'), ha='left', va='bottom')
    for q in (0.9, 2.6, 4.5):
        F.arrow(ax, (q - 0.25, 1.0), (q + 0.25, 1.0), color=F.TEXT2)
    F.label(ax, 2.6, 1.45, T('一様な流れ u₀(−2〜+4 m/s)を、全体に足す', 'a uniform flow u₀ (−2 to +4 m/s) is added everywhere'),
            ha='center', va='center')
    ax.set_xlim(0, 5.28)
    ax.set_ylim(0, 6.9)
    ax.set_xlabel(T('流れの向きの距離 (km)', 'distance along the flow (km)'))
    ax.set_ylabel(T('水深 (m)', 'depth (m)'))
    ax.set_title(T('(b) 構成 line(u₀ = 0 の例)', '(b) The line configuration (example: u₀ = 0)'))
    ax.legend(loc='upper right')
    # (c) steady の縦断
    ax = axs[2]
    x = (np.arange(mi.STD_NX) + 0.5) * mi.STD_DX
    z = np.array([mi.steady_bed(a) for a in x])
    eta = None
    if os.path.exists(os.path.join(HERE, 'result_steady_on', 'H9998.bil')):
        eta = z + np.array(C.read_bil(os.path.join(HERE, 'result_steady_on'), 'H9998', mi.STD_NX, mi.STD_NY)[mi.STD_NY // 2])
    else:
        print('result_steady_on/ not found; the water surface is not drawn (run ./Run.sh first)')
    F.section(ax, x, z, eta, zmin=-1.5, cells=False)
    F.arrow(ax, (20, 6.0), (90, 6.0))
    F.label(ax, 98, 4.0, T('流量 22.5 m²/s', 'discharge\n22.5 m²/s'), ha='center', va='center')
    F.label(ax, 330, 10.0, T('跳水', 'hydraulic jump'), ha='left', va='center')
    F.arrow(ax, (326, 9.7), (297, 7.4), color=F.TEXT2)
    F.label(ax, 250, 1.0, T('起伏 5 m', '5 m hump'), ha='center', va='center')
    F.label(ax, 540, 5.0, T('下流端の水位\n8.25 m', 'level at the\nend 8.25 m'), ha='center', va='center')
    ax.set_xlim(0, mi.STD_NX * mi.STD_DX)
    ax.set_ylim(-1.5, 12.5)
    ax.set_xlabel(T('流れの向きの距離 (m)', 'distance along the flow (m)'))
    ax.set_ylabel(T('高さ (m)', 'elevation (m)'))
    ax.set_title(T('(c) 構成 steady(落ち着いた後)', '(c) The steady configuration (settled)'))
    fig.tight_layout(w_pad=1.6)
    F.save(fig, 'setup.webp')


def fig_result():
    fig, axs = plt.subplots(2, 2, figsize=(11.6, 7.4))
    hm, _, s = mi.stoker(*mi.WEAK)
    k = round(mi.LINE_TT / mi.LINE_DTF)
    series = (('on', T('粘性あり(f_bore_visc = 1)', 'with the viscosity (f_bore_visc = 1)'), S[0], 'o'),
              ('no', T('粘性なし', 'without the viscosity'), S[1], 's'),
              ('df', T('既定(粘性なし・再計算あり)', 'default (no viscosity, with the recomputation)'), S[2], '^'))
    for ax, u, name in ((axs[0, 0], -1.6, T('(a) 流れをさかのぼる段波(u₀ = −1.6 m/s)', '(a) A bore against the flow (u₀ = −1.6 m/s)')),
                        (axs[0, 1], 2.0, T('(b) 流れと同じ向きの段波(u₀ = +2 m/s)', '(b) A bore with the flow (u₀ = +2 m/s)'))):
        xb = mi.LINE_XD + (s + u) * mi.LINE_TT
        x = (np.arange(mi.LINE_NX) + 0.5) * mi.LINE_DX - xb
        ax.plot([-400, 0, 0, 150], [hm, hm, mi.WEAK[1], mi.WEAK[1]], color=F.THEORY, lw=1.4, ls=(0, (5, 2)), label=T('解', 'solution'), zorder=2)
        for c, lab, col, mk in series:
            h = C.line_profile('%s_%s' % (c, mi.tag(u)), 'H%04d' % k)[0]
            ax.plot(x, h, color=col, lw=1.8, marker=mk, ms=3.6, label=lab, zorder=5 if c == 'on' else 4)
        ax.set_xlim(-260, 90)
        ax.set_ylim(2.6, 5.25)
        ax.set_xlabel(T('解の段波の位置からの距離 (m)', 'distance from the bore of the solution (m)'))
        ax.set_ylabel(T('水深 (m)', 'depth (m)'))
        ax.set_title(name)
        F.grid(ax)
    axs[0, 0].legend(loc='lower left')
    res = {c: C.measure(c) for c in mi.LINE_CASES if c[:2] in ('on', 'no', 'df', 'tc')}
    for c, lab, col, mk in series + (('tc', T('粘性 + 時間中心', 'viscosity + time centering'), S[3], 'D'),):
        u = [mi.LINE_CASES[q][0] for q in res if q.startswith(c)]
        axs[1, 0].plot(u, [100 * res[q][0] for q in res if q.startswith(c)], color=col, lw=1.8, marker=mk, ms=5, label=lab)
        if c != 'tc':
            axs[1, 1].plot(u, [res[q][1] for q in res if q.startswith(c)], color=col, lw=1.8, marker=mk, ms=5, label=lab)
    ax = axs[1, 0]
    for u, lim in C.TOL_ON.items():
        ax.plot([u - 0.25, u + 0.25], [100 * lim] * 2, color=F.TEXT2, lw=1.2, label=T('許容の上限', 'upper limit') if u == -2.0 else None)
    ax.set_ylim(0, 90)
    ax.set_ylabel(T('尖りの高さ(段差の %)', 'height of the spike (% of the jump)'))
    ax.set_title(T('(c) 先頭の尖り', '(c) Spike at the front'))
    ax.legend(loc='upper left')
    ax = axs[1, 1]
    F.band(ax, -C.TOL_X, C.TOL_X, T('許容の幅', 'tolerance'))
    ax.set_ylim(-18, 72)                # 上を空けて、凡例を線に重ねない
    ax.set_ylabel(T('解との差 (m)', 'difference from the solution (m)'))
    ax.set_title(T('(d) 160 秒後の先頭の位置', '(d) Position of the front after 160 s'))
    ax.legend(loc='upper right')
    for ax in axs[1]:
        ax.set_xlabel(T('一様な流速 u₀ (m/s)', 'uniform flow u₀ (m/s)'))
        F.grid(ax)
    fig.tight_layout(h_pad=1.6, w_pad=1.8)
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    os.chdir(HERE)
    fig_setup()
    if os.path.exists('result_on_p00/H9999.bil'):
        fig_result()
    else:
        print('result_<case>/ not found; run ./Run.sh first')
