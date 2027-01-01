#!/usr/bin/env python3
"""test/timecenter の図: 時間中心 f_time_center = 1 の回帰(構成 dam)と検定(構成 wave)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数と関数(make_init.py)から描く。結果図は ./Run.sh の結果(result/ の H の bil と、
result_<case>/ の終了時の H の bil)を読み、検定(Check_timecenter.py)と同じ関数(山の高さと位置・
線形の解析の倍率)で同じ量を求めて、同じ許容と比べる。
"""
import os
import sys

import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Circle

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_init as mi  # noqa: E402
import Check_timecenter as C  # noqa: E402

LX, LY = mi.DAM_NX * mi.DAM_DX, mi.DAM_NY * mi.DAM_DX
DEPTH = LinearSegmentedColormap.from_list('depth', ['#eef5fd', F.SERIES[0], '#0b2f66'])
# 系列の色は計算の種類に付ける(図の間で同じ)
COL = {'tc': F.SERIES[0], 'df': F.SERIES[1], 'tc_up': F.SERIES[2]}
NAME = {'tc': T('時間中心', 'time-centered'),
        'df': T('既定の形', 'default form'),
        'tc_up': T('時間中心(風上のエッジ水深)', 'time-centered (upwind edge depth)')}


def dam_field(f):
    """dam の関数 f(x, y) をセル中心で評価した配列(先頭行が北端)。"""
    xc = (np.arange(mi.DAM_NX) + 0.5) * mi.DAM_DX
    yc = (np.arange(mi.DAM_NY) + 0.5) * mi.DAM_DX
    return np.array([[f(x, y) for x in xc] for y in yc[::-1]])


def dam_frame(ax):
    """dam の平面の共通部分: 堤体・壁・軸。"""
    for y0, y1 in ((0.0, mi.DAM_Y1), (mi.DAM_Y2, LY)):
        F.rect(ax, mi.DAM_X1, y0, mi.DAM_X2 - mi.DAM_X1, y1 - y0, F.HIGH, zorder=3)
    ax.plot([0, LX, LX, 0, 0], [0, 0, LY, LY, 0], color=F.WALL, lw=2.2, zorder=6)
    ax.set_xlim(-3, LX + 3)
    ax.set_ylim(-3, LY + 3)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('y (m、北が正)', 'y (m, north positive)'))


# ---------------- 配置図 ----------------
def dam_plan(ax):
    xc = (np.arange(mi.DAM_NX) + 0.5) * mi.DAM_DX
    yc = (np.arange(mi.DAM_NY) + 0.5) * mi.DAM_DX
    Z = dam_field(mi.dam_bed)[::-1]                    # 行 0 が南
    F.rect(ax, 0, 0, LX, LY, F.GROUND, zorder=0)
    F.rect(ax, 0, 0, mi.DAM_X1, LY, F.WATER, zorder=1)
    ax.add_patch(Circle((mi.DAM_MX, mi.DAM_MY), mi.DAM_MR, fc=F.WATER, ec=F.WATER_LINE, lw=1.0, zorder=1))
    X, Y = np.meshgrid(xc, yc)
    hill = (X - mi.DAM_MX) ** 2 + (Y - mi.DAM_MY) ** 2 < (mi.DAM_MR + mi.DAM_DX) ** 2
    ax.contour(X, Y, np.where(hill, Z, np.nan), levels=[1, 2, 3, 4, 5], colors=F.GROUND_LINE, linewidths=0.6, zorder=2)
    cs = ax.contour(X, Y, np.where(X > mi.DAM_XB - mi.DAM_DX, Z, np.nan), levels=[1, 2, 3, 4], colors=F.GROUND_LINE,
                    linewidths=0.6, zorder=2)
    ax.clabel(cs, fmt='%g m', fontsize=6.5, manual=[(x, 185.0) for x in (220.0, 240.0, 260.0, 280.0)])
    dam_frame(ax)
    for y in (LY / 4, LY / 2, 3 * LY / 4):             # 4 ランクの帯の境
        ax.plot([0, LX], [y, y], color=F.TEXT2, lw=0.7, ls=(0, (2, 3)), zorder=4)
    F.arrow(ax, (60.0, 80.0), (128.0, 80.0), lw=1.6)
    for k, (x, y) in enumerate(mi.DAM_PROBES):
        F.probe(ax, x, y, f'P{k + 1}')
    F.label(ax, 45, 176, T('貯水池\n水位 5 m、床 0 m', 'reservoir\nlevel 5 m, floor 0 m'), ha='center', va='center', fontsize=7.5)
    F.label(ax, 95, 30, T('堤体\n天端 8 m', 'dam\ncrest 8 m'), ha='center', va='center', fontsize=7)
    F.label(ax, 103, 56, T('開口 40 m', 'breach 40 m'), ha='left', va='top', fontsize=7.5)
    F.label(ax, mi.DAM_MX, mi.DAM_MY + mi.DAM_MR + 3,
            T('丘(円錐、高さ 6 m)\n初めに厚さ 0.05 m の水の層', 'hill (cone, 6 m high)\ninitial water film 0.05 m'),
            ha='center', va='bottom', fontsize=7.5)
    F.label(ax, 250, 14, T('斜面(勾配 0.05)', 'slope (0.05)'), ha='center', fontsize=7.5)
    F.label(ax, 150, 14, T('乾いた床(0 m)', 'dry floor (0 m)'), ha='center', fontsize=7.5)
    ax.set_title(T('(a) 構成 dam: 閉じた水槽の部分ダム破壊(平面)', '(a) Configuration dam: partial dam break in a closed basin (plan)'))
    F.note(ax, 0.0, -0.17,
           T('等高線は地盤高 z (m)。周囲は壁。点線は MPI 4 ランクの帯の境。\n60 × 40 セル、Δx = 5 m、マニング 0.02、'
             'Δt = 0.15 s、60 s。時間中心のほかは既定の値',
             'Contours: bed z (m); walls around; dotted: band boundaries of 4 MPI ranks.\n60 × 40 cells, Δx = 5 m, '
             'Manning 0.02, Δt = 0.15 s, 60 s; defaults except the time centering'),
           va='top', fontsize=7.5, transform=ax.transAxes)


def wave_section(ax):
    L = mi.WAVE_NX * mi.WAVE_DX
    c, xd, xu = C.wave_theory()
    ex = 20.0                                          # 山の高さの誇張
    x = np.linspace(0.0, L, 1601)
    hump = lambda x0, a, s: a * np.exp(-(x - x0) ** 2 / (2.0 * s ** 2))   # noqa: E731
    F.section(ax, x, np.zeros_like(x), eta=mi.WAVE_H + ex * hump(mi.WAVE_X0, mi.WAVE_A, mi.WAVE_SIG),
              zmin=-0.25, cells=False)
    for x0 in (xd, xu):
        ax.plot(x, mi.WAVE_H + ex * hump(x0, mi.WAVE_A / 2, mi.WAVE_SIG), color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=5)
    F.arrow(ax, (mi.WAVE_X0 + 5, 1.27), (xd - 4, 1.27), lw=1.2)
    F.label(ax, (mi.WAVE_X0 + xd) / 2 + 1, 1.29, f'$U_0 + c$ = {mi.WAVE_U0 + c:.2f} m/s', ha='center', va='bottom', fontsize=7.5)
    F.arrow(ax, (mi.WAVE_X0 - 5, 1.27), (xu + 3, 1.27), lw=1.2)
    F.label(ax, xu + 2, 1.29, f'$c - U_0$ = {c - mi.WAVE_U0:.2f} m/s', ha='right', va='bottom', fontsize=7.5)
    F.arrow(ax, (12.0, 0.5), (34.0, 0.5), lw=1.6)
    F.label(ax, 23.0, 0.55, T(f'一様流 $U_0$ = {mi.WAVE_U0:g} m/s', f'uniform current $U_0$ = {mi.WAVE_U0:g} m/s'),
            ha='center', va='bottom', fontsize=7.5)
    F.label(ax, mi.WAVE_X0, 1.42, T('初めの山\n$a$ = 0.01 m、$\\sigma$ = 2 m', 'initial hump\n$a$ = 0.01 m, $\\sigma$ = 2 m'),
            ha='center', va='bottom', fontsize=7.5)
    F.label(ax, xd + 5, 1.12, T('8 s 後(理論)\n高さ $a/2$', 'after 8 s (theory)\nheight $a/2$'), ha='left', va='bottom', fontsize=7.5)
    F.label(ax, 135.0, 0.5, T(f'水深 $H$ = {mi.WAVE_H:g} m', f'depth $H$ = {mi.WAVE_H:g} m'), ha='center', fontsize=7.5)
    for xs in (0.0, L):
        ax.plot([xs, xs], [0.0, mi.WAVE_H], color=F.FLOW, lw=2.0, zorder=6)
    F.label(ax, 3.0, 0.9, T('規定水位 $H$', 'stage $H$'), ha='left', va='center', fontsize=7.5)
    F.label(ax, L - 3.0, 0.9, T('規定水位 $H$', 'stage $H$'), ha='right', va='center', fontsize=7.5)
    ax.set_xlim(-2, L + 2)
    ax.set_ylim(-0.25, 1.72)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('z (m)', 'z (m)'))
    ax.set_title(T('(b) 構成 wave: 一様流の上の小さな山(縦断)', '(b) Configuration wave: a small hump on a uniform current (section)'))
    F.note(ax, 0.0, -0.17,
           T('山の高さは 20 倍に誇張。破線は線形の理論の 8 s 後の山。摩擦なし、水平な床。\n640 × 8 セル、Δx = 0.25 m、4 近傍。'
             'Δt = 1/64 s(クーラン数 0.29)と、その 1/2・2 倍',
             'Hump heights exaggerated 20 times; dashed: the crests of the linear theory after 8 s. Frictionless flat bed.\n'
             '640 × 8 cells, Δx = 0.25 m, 4 neighbours; Δt = 1/64 s (Courant number 0.29), half and twice of it'),
           va='top', fontsize=7.5, transform=ax.transAxes)


def fig_setup():
    fig, ax = F.figure(1, 2, width=12.0, height=4.4, gridspec_kw=dict(width_ratios=[1.0, 1.15], wspace=0.2))
    dam_plan(ax[0])
    wave_section(ax[1])
    ax[1].set_anchor('N')
    F.save(fig, 'setup.webp')


# ---------------- 結果図 ----------------
def dam_map(ax, name, title, mark_dry):
    nx, ny = mi.DAM_NX, mi.DAM_NY
    h = np.array(C.read_bil(os.path.join(HERE, 'result'), name, nx, ny))
    hmax = np.array(C.read_bil(os.path.join(HERE, 'result'), 'H9999', nx, ny))
    F.rect(ax, 0, 0, LX, LY, F.GROUND, zorder=0)
    im = ax.imshow(np.ma.masked_where(h < C.DD, h), extent=(0, LX, 0, LY), origin='upper', cmap=DEPTH, vmin=0.0, vmax=5.0,
                   interpolation='nearest', zorder=1)
    xc = (np.arange(nx) + 0.5) * mi.DAM_DX
    yc = (np.arange(ny) + 0.5) * mi.DAM_DX
    Z = dam_field(mi.dam_bed)[::-1]
    X, Y = np.meshgrid(xc, yc)
    zz = np.where((X >= mi.DAM_X1) & (X < mi.DAM_X2), np.nan, Z)
    ax.contour(X, Y, zz, levels=[1, 2, 3, 4, 5], colors=F.GROUND_LINE, linewidths=0.5, zorder=2)
    if mark_dry:
        jj, ii = np.where((hmax >= C.DD) & (h < C.DD))
        ax.plot((ii + 0.5) * mi.DAM_DX, LY - (jj + 0.5) * mi.DAM_DX, ls='none', marker='s', ms=2.6, color=F.SERIES[1],
                mec='none', zorder=4)
    dam_frame(ax)
    ax.set_title(title)
    return im


def wave_profiles(ax):
    a2 = mi.WAVE_A / 2.0
    c, xd, xu = C.wave_theory()
    x = (np.arange(mi.WAVE_NX) + 0.5) * mi.WAVE_DX
    ax.axhline(1.0, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2)
    for name, ls in (('tc', '-'), ('tc_dt', (0, (1, 1.2))), ('df', '-'), ('df_dt', (0, (1, 1.2)))):
        hm = np.array(C.wave_profile(name)[0])
        ax.plot(x, (hm - mi.WAVE_H) / a2, color=COL[name.split('_')[0]], lw=1.6, ls=ls, zorder=3)
    for dt, mk in ((mi.WAVE_DT, 'o'), (mi.WAVE_DT / 2, 's')):
        rp, rm = C.wave_ratio(dt)
        base = 'tc' if dt == mi.WAVE_DT else 'tc_dt'
        res = C.wave_crest(C.wave_profile(base)[0], xd), C.wave_crest(C.wave_profile(base)[0], xu)
        ax.plot([res[0][1] + 1.6], [res[0][0] / a2 * rp], ls='none', marker=mk, ms=5, mfc='white', mec=F.THEORY, mew=1.1, zorder=5)
        ax.plot([res[1][1] - 1.6], [res[1][0] / a2 * rm], ls='none', marker=mk, ms=5, mfc='white', mec=F.THEORY, mew=1.1, zorder=5)
    F.label(ax, xu, 1.2, T('上流へ進む山', 'crest going upstream'), ha='center', va='bottom', fontsize=7.5)
    F.label(ax, xd, 1.2, T('下流へ進む山', 'crest going downstream'), ha='center', va='bottom', fontsize=7.5)
    ax.set_xlim(55.0, 128.0)
    ax.set_ylim(-0.05, 1.32)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('水位の上がり ÷ (a/2)', 'rise of the level ÷ (a/2)'))
    F.grid(ax)
    hs = [Line2D([], [], color=COL['tc'], lw=1.6, label=NAME['tc'] + T('、Δt = 1/64 s', ', Δt = 1/64 s')),
          Line2D([], [], color=COL['tc'], lw=1.6, ls=(0, (1, 1.2)), label=NAME['tc'] + T('、Δt = 1/128 s', ', Δt = 1/128 s')),
          Line2D([], [], color=COL['df'], lw=1.6, label=NAME['df'] + T('、Δt = 1/64 s', ', Δt = 1/64 s')),
          Line2D([], [], color=COL['df'], lw=1.6, ls=(0, (1, 1.2)), label=NAME['df'] + T('、Δt = 1/128 s', ', Δt = 1/128 s')),
          Line2D([], [], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('線形の理論 a/2', 'linear theory a/2')),
          Line2D([], [], color=F.THEORY, ls='none', marker='o', mfc='white', ms=5,
                 label=T('時間中心の山 × 線形の解析の倍率\n(○ 1/64 s、□ 1/128 s)',
                         'time-centered crest × factor of the\nlinear analysis (○ 1/64 s, □ 1/128 s)'))]
    ax.legend(handles=hs, loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=7.5)
    ax.set_title(T('(c) wave: 8 s 後の水位(f_hcap_upwind = 0)', '(c) wave: level after 8 s (f_hcap_upwind = 0)'))


def wave_heights(ax):
    a2 = mi.WAVE_A / 2.0
    res = C.wave_results()
    dts = np.linspace(0.0, 0.034, 200)
    c = C.wave_theory()[0]
    s2 = mi.WAVE_SIG ** 2
    F.band(ax, 1.0 - C.TOL_TC_A, 1.0 + C.TOL_TC_A)
    ax.axhline(1.0, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2)
    # 既定の形: 時間中心(Δt = 1/128 s)の高さ × 線形の解析の倍率
    for k, sgn in ((0, -1.0), (2, 1.0)):
        d = sgn * (dts / 2.0) * (c - sgn * mi.WAVE_U0) * mi.WAVE_U0
        ax.plot(dts, res['tc_dt'][k] / a2 * mi.WAVE_SIG / np.sqrt(s2 + 2.0 * d * mi.WAVE_TT), color=F.THEORY, lw=1.0, zorder=2)
    groups = (('tc', ('tc_dt', 'tc', 'tc_cn')), ('df', ('df_dt', 'df')), ('tc_up', ('tc_up_dt', 'tc_up')))
    for key, names in groups:
        dt = [mi.WAVE_CASES[n][1] for n in names]
        ax.plot(dt, [res[n][0] / a2 for n in names], color=COL[key], lw=1.2, marker='o', ms=5.5, mec='white', mew=0.8, zorder=4)
        ax.plot(dt, [res[n][2] / a2 for n in names], color=COL[key], lw=1.2, marker='^', ms=6, mfc='white', mec=COL[key],
                mew=1.3, zorder=4)
    ax.axvline(C.CN_WARN * mi.WAVE_DX / (mi.WAVE_U0 + c), color=F.TEXT2, lw=0.8, ls=(0, (2, 2)), zorder=1)
    F.label(ax, C.CN_WARN * mi.WAVE_DX / (mi.WAVE_U0 + c) + 0.0004, 1.19, T('クーラン数 0.5\n(警告の閾値)', 'Courant number 0.5\n(warning threshold)'),
            ha='left', va='top', fontsize=7.5)
    F.label(ax, 0.0165, 1.135, T('下流の山・既定の形', 'downstream crest, default form'), ha='left', va='center', fontsize=7.5)
    F.label(ax, 0.0165, 0.943, T('上流の山・既定の形', 'upstream crest, default form'), ha='left', va='top', fontsize=7.5)
    ax.set_xlim(0.0, 0.034)
    ax.set_ylim(0.88, 1.2)
    ax.set_xlabel(T('時間刻み Δt (s)', 'time step Δt (s)'))
    ax.set_ylabel(T('山の高さ ÷ (a/2)', 'crest height ÷ (a/2)'))
    F.grid(ax)
    hs = [Line2D([], [], color=COL[k], lw=1.2, marker='o', ms=5.5, mec='white', label=NAME[k]) for k, _ in groups]
    hs += [Line2D([], [], color=F.TEXT2, ls='none', marker='o', ms=5.5, mec='white', label=T('下流の山', 'downstream crest')),
           Line2D([], [], color=F.TEXT2, ls='none', marker='^', ms=6, mfc='white', mec=F.TEXT2, mew=1.3,
                  label=T('上流の山', 'upstream crest')),
           Line2D([], [], color=F.THEORY, lw=1.0, label=T('線形の解析(既定の形)', 'linear analysis (default form)')),
           Line2D([], [], color=F.BAND, lw=6, label=T(f'判定 (b) の幅 ±{C.TOL_TC_A * 100:g} %', f'band of criterion (b), ±{C.TOL_TC_A * 100:g} %'))]
    ax.legend(handles=hs, loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=7.5)
    ax.set_title(T('(d) wave: 山の高さと時間刻み', '(d) wave: crest height against the time step'))


def fig_result():
    fig, ax = F.figure(2, 2, width=12.0, height=9.6, gridspec_kw=dict(hspace=0.3, wspace=0.2, height_ratios=[1.0, 0.95]))
    dam_map(ax[0, 0], 'H0001', T('(a) dam: 水深、15 s', '(a) dam: depth at 15 s'), False)
    im = dam_map(ax[0, 1], 'H9998', T('(b) dam: 水深、60 s', '(b) dam: depth at 60 s'), True)
    cb = fig.colorbar(im, ax=[ax[0, 0], ax[0, 1]], shrink=0.8, pad=0.02)
    cb.set_label(T('水深 (m)', 'depth (m)'))
    cb.outline.set_visible(False)
    ax[0, 1].legend(handles=[Line2D([], [], ls='none', marker='s', ms=4, color=F.SERIES[1],
                                    label=T('濡れた後、移動限界水深 1 mm 未満に乾いたセル', 'cells wetted, then dried below the 1 mm threshold'))],
                    loc='upper left', bbox_to_anchor=(-0.02, -0.17), fontsize=7.5)
    F.note(ax[0, 0], 0.0, -0.2, T('地盤の色の所は水深が移動限界水深 1 mm 未満。等高線は地盤高(1 m ごと)',
                                    'Ground colour: depth below the 1 mm threshold; contours: bed (every 1 m)'),
           va='top', fontsize=7.5, transform=ax[0, 0].transAxes)
    wave_profiles(ax[1, 0])
    wave_heights(ax[1, 1])
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    fig_setup()
    fig_result()
