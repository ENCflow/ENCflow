#!/usr/bin/env python3
"""test/hillsoil の図: 風化による土層生成(W1)と、隆起・風化・深さ依存クリープの定常斜面(C2)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_w1.webp(W1 の土層生成)・
                          figs/result_c2.webp(C2 の定常斜面)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作る make_init.py と検定 Check_hillsoil.py の定数から描く。結果図は ./Run.sh の結果を
読み、Check_hillsoil.py の関数(state.dat・bil の読み込み)と同じ量を計算する: W1 は save_wthr_*/state.dat と
sdinit.txt、C2 は save_c2_*/state.dat(倍精度)と result_c2_*/Z*.bil(単精度。定常性の推移)。
"""
import math
import os
import re
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
os.chdir(HERE)                     # Check_hillsoil.py の関数はケース直下からの相対パスで読む
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_hillsoil as C  # noqa: E402
from make_init import (NX, NY, wmult, sd0 as sd0_of, BAD_I, BAD_J, BAD_V, C2_NX, C2_NY, C2_IC, C2_L,  # noqa: E402
                       C2_S, C2_H0, C2_BANK, C2_SD0)

U = C.C2_UP0 * 1.0e-3 / C.YR_S                  # 隆起速度 (m/s)
TG = C.C2_TT * C.C2_MORF                        # C2 の地形の時間 (s)
NAME = {'c2_w3': 'W0 = 3U', 'c2_w6': 'W0 = 6U'}


def nml(fn, key):
    for line in open(fn, encoding='utf-8'):
        m = re.match(r'\s*%s\s*=\s*([^!]+)' % re.escape(key), line)
        if m:
            return m.group(1).strip()
    return None


Q_IN = float(nml('param_c2_w3.txt', 'inflow_val(1:2,1,1)').split(',')[1])


def c2_theory(p0):
    """C2 の定常の H_ss・D_eff・渓流から k セル目の高さ(Check_hillsoil.py と同じ式)。"""
    w0 = p0 * 1.0e-3 / C.KYR_S
    hss = C.C2_SDS * math.log(w0 / U)
    deff = C.C2_D * (1.0 - math.exp(-hss / C.C2_HC))
    ks = np.arange(0, C2_L + 1)
    return hss, deff, U / deff * (ks * C2_L - ks * (ks - 1) / 2.0)


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.8))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.5, 1.0], hspace=0.25)
    gt = gs[0].subgridspec(1, 3, width_ratios=[1.0, 1.0, 1.9], wspace=0.25)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    c = fig.add_subplot(gt[2])
    d = fig.add_subplot(gs[1])
    cmap = F.matplotlib.colors.LinearSegmentedColormap.from_list('w', ['#f6f3ec', '#9cc3ee'])

    # (a)(b) W1 の台地: 倍率の分布と初期の土層厚(j = 1 が北 = 上)
    for ax, fn, vmax, fmt, title in (
            (a, wmult, 2.0, '%.2f', T('(a) W1: 生成速度の倍率 m', '(a) W1: multiplier m of the rate')),
            (b, sd0_of, 0.3, '%.1f', T('(b) W1: 初期の土層厚 sd0 (m)', '(b) W1: initial soil sd0 (m)'))):
        arr = np.array([[fn(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)])
        ax.imshow(arr, cmap=cmap, vmin=0, vmax=vmax, extent=(0.5, NX + 0.5, NY + 0.5, 0.5), interpolation='nearest')
        for j in range(1, NY + 1):
            for i in range(1, NX + 1):
                v = arr[j - 1, i - 1]
                ax.text(i, j, ('%.2f' % v).rstrip('0').rstrip('.') if v else '0', ha='center', va='center',
                        fontsize=6.5, color=F.TEXT if v else F.TEXT2)
        F.cellgrid(ax, 0.5, NX + 0.5, 0.5, NY + 0.5, color='white', lw=0.8)
        ax.set_xlim(0.5, NX + 0.5)
        ax.set_ylim(NY + 0.5, 0.5)
        ax.set_xticks([1, NX])
        ax.set_yticks([1, NY])
        ax.set_ylabel(T('j(1 が北)', 'j (1 = north)'))
        ax.set_title(title)
    a.add_patch(F.matplotlib.patches.Rectangle((BAD_I - 0.5, BAD_J - 0.5), 1, 1, fill=False, ec=F.WALL, lw=1.8, zorder=5))
    a.set_xlabel(T('i(□ は wthr_bad で %g にするセル)' % BAD_V, 'i (□: set to %g in wthr_bad)' % BAD_V))
    b.set_xlabel(T('i(台地 z = %g m、水なし)' % C.Z0, 'i (plateau z = %g m, no water)' % C.Z0))

    # (c) C2 の平面(j = 1 が北 = 上。渓流は北から南へ)
    for j in range(1, C2_NY + 1):
        for i in range(1, C2_NX + 1):
            if i == C2_IC:
                col = F.WATER
            elif C.C2_J1 <= j <= C.C2_J2:
                col = F.WINDOW
            else:
                col = F.GROUND
            F.rect(c, i - 0.5, j - 0.5, 1, 1, col, ec='white', lw=0.6)
    c.plot([0.5, 0.5], [0.5, C2_NY + 0.5], color=F.WALL, lw=2.4)
    c.plot([C2_NX + 0.5, C2_NX + 0.5], [0.5, C2_NY + 0.5], color=F.WALL, lw=2.4)
    c.plot([0.5, C2_NX + 0.5], [0.5, 0.5], color=F.WALL, lw=2.4)
    c.plot([0.5, C2_NX + 0.5], [C2_NY + 0.5, C2_NY + 0.5], color=F.FLOW, lw=1.2, ls=(0, (3, 2)))
    F.arrow(c, (C2_IC, -2.6), (C2_IC, 0.4))
    F.arrow(c, (C2_IC, C2_NY + 0.6), (C2_IC, C2_NY + 3.4))
    F.label(c, C2_IC + 0.9, -1.6, T('区間流入 Q = %.3f m³/s' % Q_IN, 'inflow Q = %.3f m³/s' % Q_IN), ha='left', va='center')
    F.label(c, C2_IC + 0.9, C2_NY + 2.2, T('南辺は自由流出', 'free outflow (south edge)'), ha='left', va='center')
    F.label(c, C2_NX + 1.0, 3.0, T('東西の端は\n分水界(壁)', 'east and west\nedges: divides\n(walls)'), ha='left', va='center')
    F.label(c, C2_NX + 1.0, (C.C2_J1 + C.C2_J2) / 2, T('判定する行\nj = %d〜%d' % (C.C2_J1, C.C2_J2),
                                                        'judged rows\nj = %d–%d' % (C.C2_J1, C.C2_J2)), ha='left', va='center')
    c.plot([C2_NX + 0.6, C2_NX + 0.9], [C.C2_J1 - 0.5, C.C2_J1 - 0.5], color=F.TEXT2, lw=0.6)
    c.plot([C2_NX + 0.6, C2_NX + 0.9], [C.C2_J2 + 0.5, C.C2_J2 + 0.5], color=F.TEXT2, lw=0.6)
    c.plot([C2_NX + 0.75, C2_NX + 0.75], [C.C2_J1 - 0.5, C.C2_J2 + 0.5], color=F.TEXT2, lw=0.6)
    F.label(c, C2_NX + 1.0, C2_NY - 3.0, T('渓流(固定床)は\n勾配 %g で南へ下る' % C2_S,
                                         'stream (fixed bed)\nslopes %g to the south' % C2_S), ha='left', va='center')
    F.label(c, -0.2, 21.5, T('斜面: 隆起 U\n+ 風化 + クリープ', 'hillslope: uplift U\n+ weathering\n+ creep'), ha='right',
            va='center')
    F.dim(c, (C2_IC + 0.5, C2_NY + 4.6), (C2_NX + 0.5, C2_NY + 4.6), 'L = %d m' % C2_L)
    c.set_xlim(-6.5, C2_NX + 7.5)
    c.set_ylim(C2_NY + 5.6, -3.4)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) C2: 平面(%d × %d セル、Δx = 1 m)' % (C2_NX, C2_NY), '(c) C2: plan (%d × %d cells, Δx = 1 m)' % (C2_NX, C2_NY)))

    # (d) C2 の横断(行 12): 初期の台地と、定常の解析解
    xs = np.arange(1, C2_NX + 1, dtype=float)
    rock0 = np.where(xs == C2_IC, 0.0, C2_BANK - C2_SD0)
    surf0 = np.where(xs == C2_IC, 0.0, C2_BANK)
    xe, rs = F.steps(xs, rock0)
    _, ss = F.steps(xs, surf0)
    zmin = -0.35
    d.fill_between(xe, zmin, rs, color=F.HIGH, lw=0, zorder=1, label=T('岩盤', 'bedrock'))
    d.fill_between(xe, rs, ss, where=ss > rs, color=F.GROUND, lw=0, zorder=1,
                   label=T('土層(初期 %g m)' % C2_SD0, 'soil (initially %g m)' % C2_SD0))
    d.plot(xe, ss, color=F.GROUND_LINE, lw=0.9, zorder=3)
    d.fill_between([C2_IC - 0.5, C2_IC + 0.5], 0.0, C2_H0, color=F.WATER, lw=0, zorder=2)
    d.plot([C2_IC - 0.5, C2_IC + 0.5], [C2_H0, C2_H0], color=F.WATER_LINE, lw=1.2, zorder=4)
    for k, (cfg, p0) in enumerate(C.C2_CFGS):
        hss, deff, prof = c2_theory(p0)
        zz = np.concatenate([prof[::-1], prof[1:]])
        d.plot(np.arange(1, C2_NX + 1), zz, color=F.THEORY, lw=1.1, ls=((0, (4, 2)) if k == 0 else (0, (1.5, 1.5))),
               marker='o', ms=3, zorder=5,
               label=T('定常の解析解 %s(H_ss = %.3f m)' % (NAME[cfg], hss), 'steady solution %s (H_ss = %.3f m)' % (NAME[cfg], hss)))
    for x in (0.5, C2_NX + 0.5):
        d.plot([x, x], [zmin, 2.05], color=F.WALL, lw=2.4, zorder=6)
    for i in (2, 4, 8, 10):
        F.arrow(d, (i, -0.3), (i, -0.08), color=F.FLOW, lw=1.2)
    F.note(d, C2_IC, -0.31, T('↑ 隆起 U = %.0e m/s(斜面のみ)' % U, '↑ uplift U = %.0e m/s (hillslopes only)' % U), ha='center',
           va='bottom')
    F.note(d, C2_IC, 0.56, T('渓流 h = %g m\n(固定床)' % C2_H0, 'stream h = %g m\n(fixed bed)' % C2_H0), ha='center', va='bottom')
    F.dim(d, (C2_IC + 0.5, 1.75), (C2_NX + 0.5, 1.75), 'L = %d m' % C2_L)
    F.note(d, 0.7, 1.95, T('分水界(壁)', 'divide (wall)'), ha='left', va='center')
    F.note(d, C2_NX + 0.3, 1.95, T('分水界(壁)', 'divide (wall)'), ha='right', va='center')
    d.set_xlim(0.2, C2_NX + 0.8)
    d.set_ylim(zmin, 2.45)
    d.set_xticks(range(1, C2_NX + 1))
    d.set_xlabel(T('i(列。i = %d が渓流)' % C2_IC, 'i (column; i = %d is the stream)' % C2_IC))
    d.set_ylabel(T('渓流の底からの高さ (m)', 'height above the stream bed (m)'))
    d.set_title(T('(d) C2: 横断。初期は渓流の底より %g m 高い台地。D = %.4e m²/s、H_c = %g m、sd* = %g m、morfac %g で τ = %.0e s'
                  % (C2_BANK, C.C2_D, C.C2_HC, C.C2_SDS, C.C2_MORF, TG),
                  '(d) C2: cross-section. Initially a plateau %g m above the stream bed. D = %.4e m²/s, H_c = %g m, sd* = %g m, '
                  'morfac %g, τ = %.0e s' % (C2_BANK, C.C2_D, C.C2_HC, C.C2_SDS, C.C2_MORF, TG)))
    d.legend(loc='upper center', bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=7.5)
    F.grid(d, axis='y')
    F.save(fig, 'setup.webp')


def result_c2():
    fig, ax = F.figure(2, 2, width=11.0, height=7.4)
    a, b, c, d = ax.ravel()
    ic = C2_IC - 1
    jm = (C.C2_J1 + C.C2_J2) // 2 - 1
    rows = np.arange(1, C2_NY + 1)
    for k, (cfg, p0) in enumerate(C.C2_CFGS):
        col = F.SERIES[k]
        hss, deff, prof = c2_theory(p0)
        curv = -U / deff
        _, z, sd = C.load_state('save_' + cfg, C2_NX, C2_NY)
        z = np.array(z)
        sd = np.array(sd)
        # (a) 行 jm の横断(渓流からの高さ)
        rel = z[jm] - z[jm, ic]
        th = np.concatenate([prof[::-1], prof[1:]])
        a.plot(np.arange(1, C2_NX + 1), th, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=3,
               label=T('解析解', 'analytical') if k == 0 else None)
        a.plot(np.arange(1, C2_NX + 1), rel, 'o', ms=6, color=col, mec='white', mew=0.6, zorder=4,
               label='%s(%s)' % (NAME[cfg], cfg) if not F.EN else '%s (%s)' % (NAME[cfg], cfg))
        # (b) 定常性の推移(出力の間ごとの max|dz/dt| / U)
        st = []
        for n in range(1, C.C2_NOUT + 1):
            za = np.array(C.load_bil('result_' + cfg, 'Z', n - 1, C2_NX, C2_NY))
            zb = np.array(C.load_bil('result_' + cfg, 'Z', n, C2_NX, C2_NY))
            st.append(np.abs(zb - za).max() / (C.C2_DTF * C.C2_MORF) / U)
        tt = np.arange(1, C.C2_NOUT + 1) * C.C2_DTF * C.C2_MORF
        b.plot(tt, st, 'o-', ms=4.5, lw=1.2, color=col, mec='white', mew=0.5, zorder=4, label=NAME[cfg])
        F.note(b, tt[-1] * 1.0, st[-1] * (0.55 if k == 1 else 1.6), '%.2e' % st[-1], ha='center', va='top' if k == 1 else 'bottom',
               fontsize=7)
        # (c)(d) 行ごとの土層厚と曲率のずれ(両側の 5 セルの最大)
        eh, ec = [], []
        for j in range(C2_NY):
            e1 = e2 = 0.0
            for side in (1, -1):
                pr = [z[j, ic + side * kk] for kk in range(0, C2_L + 1)]
                pr.append(pr[C2_L])
                for kk in range(1, C2_L + 1):
                    e1 = max(e1, abs(sd[j, ic + side * kk] / hss - 1.0))
                    e2 = max(e2, abs((pr[kk + 1] - 2.0 * pr[kk] + pr[kk - 1]) / curv - 1.0))
            eh.append(e1)
            ec.append(e2)
        c.plot(rows, eh, 'o-', ms=3.5, lw=1.1, color=col, mec='white', mew=0.4, label=NAME[cfg], zorder=4)
        d.plot(rows, ec, 'o-', ms=3.5, lw=1.1, color=col, mec='white', mew=0.4, label=NAME[cfg], zorder=4)
        sel = slice(C.C2_J1 - 1, C.C2_J2)
        jmax = C.C2_J1 - 1 + int(np.argmax(np.array(ec)[sel]))
        F.note(d, jmax + 1 + 0.3, ec[jmax] * (1.25 if k == 1 else 0.8), '%.2e' % ec[jmax], ha='left',
               va='bottom' if k == 1 else 'top', fontsize=7)
        jh = C.C2_J1 - 1 + int(np.argmax(np.array(eh)[sel]))
        F.note(c, (C.C2_J1 + C.C2_J2) / 2, eh[jh] * (1.4 if k == 0 else 0.7), T('判定する行の最大 %.2e', 'max over judged rows %.2e')
               % eh[jh], ha='center', va='bottom' if k == 0 else 'top', fontsize=7)
    a.axvline(C2_IC, color=F.TEXT2, lw=0.6, ls=(0, (2, 2)))
    F.note(a, C2_IC + 0.15, 0.03, T('渓流', 'stream'), ha='left', va='bottom')
    a.set_xticks(range(1, C2_NX + 1))
    a.set_xlim(0.5, C2_NX + 0.5)
    a.set_ylim(-0.05, 1.65)
    a.set_xlabel(T('i(列)', 'i (column)'))
    a.set_ylabel(T('渓流からの高さ z − z_渓流 (m)', 'height above the stream z − z_stream (m)'))
    a.set_title(T('(a) 行 %d の横断(τ = %.0e s)' % (jm + 1, TG), '(a) Cross-section of row %d (τ = %.0e s)' % (jm + 1, TG)))
    a.legend(loc='upper center', bbox_to_anchor=(0.5, 1.0))
    F.grid(a)

    F.band(b, 1e-5, C.TOL_C2_STEADY)
    b.axhline(C.TOL_C2_STEADY, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(b, 2.6e6, C.TOL_C2_STEADY * 1.25, T('許容 %g(最後の間だけを判定)' % C.TOL_C2_STEADY,
                                              'tolerance %g (only the last interval is judged)' % C.TOL_C2_STEADY),
           ha='center', va='bottom')
    b.set_yscale('log')
    b.set_ylim(3e-5, 2.0)
    b.set_xlim(0, TG * 1.05)
    b.ticklabel_format(axis='x', style='sci', scilimits=(0, 0))
    b.set_xlabel(T('地形の時間 τ (s)', 'geomorphic time τ (s)'))
    b.set_ylabel(T('出力の間の max|Δz| / (U Δτ)', 'max|Δz| / (U Δτ) between outputs'))
    b.set_title(T('(b) 定常への近づき(Z の bil、Δτ = %.0e s)' % (C.C2_DTF * C.C2_MORF),
                  '(b) Approach to steady state (Z bil, Δτ = %.0e s)' % (C.C2_DTF * C.C2_MORF)))
    b.legend(loc='upper right')
    F.grid(b)

    for ax2, tol, ttl in ((c, C.TOL_C2_HSS, T('(c) 斜面の土層厚 max|H/H_ss − 1|(行ごと)', '(c) Hillslope soil max|H/H_ss − 1| per row')),
                          (d, C.TOL_C2_CURV, T('(d) 横断の 2 階差分 max|∇²z/(−U/D_eff) − 1|(行ごと)',
                                               '(d) Second difference max|∇²z/(−U/D_eff) − 1| per row'))):
        F.rect(ax2, C.C2_J1 - 0.5, 1e-6, C.C2_J2 - C.C2_J1 + 1, 1.0, F.WINDOW, zorder=0)
        ax2.axhline(tol, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
        F.note(ax2, 12.5, tol * 1.2, T('許容 %g(行 %d〜%d)' % (tol, C.C2_J1, C.C2_J2), 'tolerance %g (rows %d–%d)' % (tol, C.C2_J1, C.C2_J2)),
               ha='center', va='bottom')
        ax2.set_yscale('log')
        ax2.set_xlim(0.5, C2_NY + 0.5)
        ax2.set_xticks([1, 6, 7, 12, 18, 19, 24])
        ax2.set_xlabel(T('行 j(1 = 北の端。色の帯が判定する行)', 'row j (1 = north edge; the shaded band is judged)'))
        ax2.set_title(ttl)
        ax2.legend(loc='upper left' if ax2 is c else 'upper right')
        F.grid(ax2, axis='y')
    c.set_ylim(5e-5, 3e-2)
    c.set_ylabel(T('最大の相対差', 'largest relative difference'))
    d.set_ylim(2e-3, 1.5e-1)
    d.set_ylabel(T('最大の相対差', 'largest relative difference'))
    F.note(d, 1.4, 0.075, T('北の端の行は許容を超える\n(判定の外)', 'the north edge row exceeds\nthe tolerance (not judged)'),
           ha='left', va='bottom', fontsize=7)
    fig.tight_layout()
    F.save(fig, 'result_c2.webp')


def result_w1():
    fig, (a, b) = F.figure(1, 2, width=11.0, height=3.9, gridspec_kw=dict(width_ratios=[1.35, 1.0]))
    w0 = C.WT_P0 * 1.0e-3 / C.KYR_S
    tgeo = round(C.WT_TT / C.WT_DT) * C.WT_DT * C.WT_MORF
    sdi = np.array(C.load_text('sdinit.txt'))
    mm = np.linspace(0, 2, 101)
    for k, s0 in enumerate((0.0, 0.1, 0.2, 0.3)):
        a.plot(mm, C.WT_SDS * np.log(np.exp(s0 / C.WT_SDS) + mm * w0 * tgeo / C.WT_SDS), color=F.THEORY, lw=0.9,
               zorder=2, label=T('解析解', 'analytical') if k == 0 else None)
        F.note(a, -0.05, s0, 'sd0 = %.1f m' % s0, ha='right', va='center', fontsize=7)
    errs = {}
    for k, (cfg, mult) in enumerate((('wthr_map', wmult), ('wthr_none', lambda i, j: 1.0))):
        _, z, sd = C.load_state('save_' + cfg, NX, NY)
        xs, ys, es = [], [], []
        for j in range(NY):
            for i in range(NX):
                m = mult(i + 1, j + 1)
                xs.append(m)
                ys.append(sd[j][i])
                if m > 0:
                    sa = C.WT_SDS * math.log(math.exp(sdi[j, i] / C.WT_SDS) + m * w0 * tgeo / C.WT_SDS)
                    es.append(abs(sd[j][i] - sa) / sa)
        errs[cfg] = es
        a.plot(xs, ys, 'o' if k == 0 else 's', ms=6 if k == 0 else 7, color=F.SERIES[k], mfc=F.SERIES[k] if k == 0 else 'none',
               mec='white' if k == 0 else F.SERIES[k], mew=0.6 if k == 0 else 1.1, ls='none', zorder=4,
               label=T('wthr_map(倍率の分布)', 'wthr_map (multiplier map)') if k == 0 else T('wthr_none(fn_wthr なし = 倍率 1)',
                                                                                       'wthr_none (no fn_wthr = multiplier 1)'))
    a.set_xlim(-0.34, 2.1)
    a.set_ylim(-0.03, 1.1)
    a.set_xlabel(T('生成速度の倍率 m', 'multiplier m of the production rate'))
    a.set_ylabel(T('τ = %.0e s の土層厚 sd (m)' % tgeo, 'soil thickness sd at τ = %.0e s (m)' % tgeo))
    a.set_title(T('(a) 終了時の土層厚(W0 = %g mm/kyr、sd* = %g m、約 %.1f 万年)' % (C.WT_P0, C.WT_SDS, tgeo / C.YR_S / 1e4),
                  '(a) Final soil thickness (W0 = %g mm/kyr, sd* = %g m, about %.0f kyr)' % (C.WT_P0, C.WT_SDS, tgeo / C.YR_S / 1e3)))
    a.legend(loc='upper left')
    F.grid(a)

    floor = 1e-18
    F.band(b, floor / 10, C.TOL_WTHR)
    b.axhline(C.TOL_WTHR, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(b, 0.5, C.TOL_WTHR * 1.6, T('許容 %g(灰色の範囲で合格)' % C.TOL_WTHR, 'tolerance %g (pass inside the grey band)' % C.TOL_WTHR),
           ha='center', va='bottom')
    rng = np.random.default_rng(1)
    for k, cfg in enumerate(('wthr_map', 'wthr_none')):
        e = np.array(errs[cfg])
        x = k + rng.uniform(-0.18, 0.18, e.size)
        b.plot(x, np.maximum(e, floor), 'o' if k == 0 else 's', ms=4, color=F.SERIES[k], mfc=F.SERIES[k] if k == 0 else 'none',
               mec='white' if k == 0 else F.SERIES[k], mew=0.4 if k == 0 else 0.9, ls='none', zorder=4)
        F.note(b, k, e.max() * 3.0, T('最大 %.2e(0 は %d セル)', 'max %.2e (%d cells exactly 0)') % (e.max(), int((e == 0).sum())),
               ha='center', va='bottom', fontsize=7)
    b.axhline(floor, color=F.TEXT2, lw=0.6, ls=(0, (2, 2)), zorder=1)
    F.note(b, -0.45, floor * 1.6, T('0 はこの線に置く', 'zeros are drawn on this line'), ha='left', va='bottom', fontsize=7)
    b.set_yscale('log')
    b.set_ylim(floor / 10, 1e-9)
    b.set_xlim(-0.5, 1.5)
    b.set_xticks([0, 1])
    b.set_xticklabels([T('wthr_map\n(倍率 0 の 11 セルを除く)', 'wthr_map\n(without the 11 cells with m = 0)'), 'wthr_none'])
    b.set_ylabel(T('解析解との相対誤差', 'relative error from the analytical solution'))
    b.set_title(T('(b) 判定の値(セルごと)', '(b) Judged values (per cell)'))
    F.grid(b, axis='y')
    fig.tight_layout()
    F.save(fig, 'result_w1.webp')


if __name__ == '__main__':
    setup()
    result_w1()
    result_c2()
