#!/usr/bin/env python3
"""test/gwbank の図: 洪水による河岸貯留の計算を、Cooper & Rorabaugh と Hall & Moench の解析解と比べる。

  python3 Fig.py        → figs/setup.webp(配置)・figs/gwbank.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(make_input.py の定数、param_open.txt・param_leak.txt、data_gwbank/stage.txt)から描く。
結果図は ./Run.sh の結果(result_open・result_leak の Hg*.bil と FILENUMBER.csv)を読み、検定(Check_gwbank.py)と
同じ定数・読み方・解で、河岸貯留・地下水位の上昇と、判定の値を計算する。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_gwbank as C  # noqa: E402
import make_input as M  # noqa: E402

CASES = (('open', None), ('leak', C.A_LEAK))


def path(*a):
    return os.path.join(HERE, *a)


def nml(name):
    """param ファイルの名前 → 値の文字列(グループは区別しない。コメントを除く)。"""
    out = {}
    for line in open(path(name), encoding='utf-8'):
        s = line.split('!')[0].strip()
        if '=' in s and not s.startswith('&'):
            k, v = s.split('=', 1)
            out[k.strip()] = v.strip().strip("'")
    return out


def sci(v):
    """1e-04 → 1e-4 の形の短い指数表記。"""
    return re.sub(r'e([+-])0*(\d)', r'e\1\2', '%.0e' % v)


def name(case):
    return {'open': T('open(河床の抵抗なし。Cooper & Rorabaugh)', 'open (no bed resistance; Cooper & Rorabaugh)'),
            'leak': T('leak(半透水性の河岸 a = 20 m。Hall & Moench)',
                      'leak (semipervious bank a = 20 m; Hall & Moench)')}[case]


def series(case, a):
    """検定と同じ読み方で、時刻・計算の貯留・解の貯留(縁から外・中心から)・Hg の増分の列を返す。"""
    res = path('result_%s' % case)
    p0 = os.path.join(res, 'Hg0000.bil')
    base = C.read_column(p0) if os.path.exists(p0) else [C.HG0] * C.NY
    t, vn, va, vt, cols = [], [], [], [], {}
    for k, tt in C.read_times(res):
        p = os.path.join(res, 'Hg%04d.bil' % k)
        if not os.path.exists(p):
            continue
        col = C.read_column(p)
        e, tot = C.storage_edge(a, tt)
        t.append(tt)
        vn.append(sum(c - b for c, b in zip(col[1:], base[1:])) * C.DY)
        va.append(e)
        vt.append(tot)
        cols[round(tt)] = [c - b for c, b in zip(col, base)]
    return dict(t=np.array(t), vn=np.array(vn), va=np.array(va), vt=np.array(vt), cols=cols)


def head_errors(case, a, d):
    """判定 2 の 25 点の (時刻, x, 計算, 解)。"""
    out = []
    for tt in C.PROFILE_T:
        col = d['cols'][round(tt)]
        for x in C.PROFILE_X:
            j = int(round(x / C.DY))
            out.append((tt, x, col[j] / C.SY, C.duhamel(C.step_head(x, a), tt)))
    return out


def setup():
    p_open, p_leak = nml('param_open.txt'), nml('param_leak.txt')
    dy = float(p_open['dy'])
    sy = float(p_open['sy0'])
    k = float(p_open['gw_ksh_mmh']) / 1000.0 / 3600.0
    kb = float(p_leak['gwbed_k_mmh']) / 1000.0 / 3600.0
    lam = float(p_leak['gwbed_leak_1d']) / 86400.0
    a_leak = k / lam
    ksv = float(p_open['gw_ksv_mmh']) / 1000.0 / 3600.0
    sat0 = float(p_open['gw_sat0'])
    zbot_b, zbot_r = M.ZB - M.SDB, M.ZR - M.SDR          # 帯水層の底(河岸・河道)
    wt0 = zbot_b + sat0 * M.SDB                          # 初めの地下水位
    b = wt0 - zbot_b
    D = k * b / sy
    L = (M.NBANK + 0.5) * dy                             # 河道のセルの中心から南端の縁まで
    st = np.loadtxt(path(M.OUT, 'stage.txt'))

    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(3, 2, height_ratios=[0.34, 1.0, 1.25], width_ratios=[1.25, 1.0], hspace=0.5, wspace=0.22)
    a = fig.add_subplot(gs[0, :])
    bx = fig.add_subplot(gs[1, :])
    c = fig.add_subplot(gs[2, 0])
    d = fig.add_subplot(gs[2, 1])

    # (a) 平面(1 列の帯。幅を誇張)
    F.rect(a, -dy / 2, 0, dy, dy, F.WATER, ec='white', lw=0.6)
    F.rect(a, dy / 2, 0, L - dy / 2, dy, F.GROUND)
    for xe in np.arange(dy / 2, L + 0.1, dy):
        a.plot([xe, xe], [0, dy], color='white', lw=0.35, zorder=2)
    a.plot([L, L], [0, dy], color=F.WALL, lw=2.4, zorder=5, solid_capstyle='butt')
    a.plot([-dy / 2, L], [0, 0], color=F.WALL, lw=1.0, zorder=5)
    a.plot([-dy / 2, L], [dy, dy], color=F.WALL, lw=1.0, zorder=5)
    for x in C.PROFILE_X:
        F.probe(a, x, dy / 2)
    F.note(a, 260, dy / 2, T('← 黒丸: 地下水位の判定の 5 点(x = %s m)' % '・'.join('%g' % x for x in C.PROFILE_X),
                             '← dots: the 5 points of the water-table check (x = %s m)'
                             % ', '.join('%g' % x for x in C.PROFILE_X)),
           ha='left', va='center', color=F.TEXT)
    F.label(a, 0, dy + 1.2, T('河道(水位規定セル)', 'river (prescribed-stage cell)'), ha='left', va='bottom', bbox=None)
    F.label(a, L, dy + 1.2, T('南端: 無流束', 'south end: no flux'), ha='right', va='bottom', bbox=None)
    F.label(a, L / 2, dy + 1.2, T('河岸の帯水層 %d 行(Δx = Δy = %g m。幅は誇張)' % (M.NBANK, dy),
                                  'bank aquifer, %d rows (Δx = Δy = %g m; width exaggerated)' % (M.NBANK, dy)),
            ha='center', va='bottom', bbox=None)
    a.set_xlim(-30, L + 30)
    a.set_ylim(-1.5, dy + 6.5)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('河道のセルの中心からの距離 x (m)', 'distance from the channel-cell centre x (m)'))
    a.set_title(T('(a) 平面(河道に直交する 1 列の帯。河道に沿って一様)',
                  '(a) Plan (one column of cells normal to the river; uniform along the river)'))

    # (b) 縦断(帯に沿う断面)
    F.rect(bx, -dy / 2, zbot_r, dy, M.ZR - zbot_r, F.GROUND)
    F.rect(bx, -dy / 2, M.ZR, dy, M.ETA0 - M.ZR, F.WATER)
    F.rect(bx, dy / 2, zbot_b, L - dy / 2, M.ZB - zbot_b, F.GROUND)
    bx.plot([-dy / 2, L], [wt0, wt0], color=F.WATER_LINE, lw=1.2, zorder=4)
    F.rect(bx, -40, zbot_r - 2.0, L + 80, (zbot_b - zbot_r) + 2.0, F.HIGH, zorder=0.5)
    bx.plot([L, L], [zbot_b, M.ZB], color=F.WALL, lw=2.4, zorder=5)
    F.label(bx, 520, wt0 - 6.0,
            T('帯水層: 底 %g m・地表 %g m、K = %s m/s、Sy = %g\n初めの地下水位 %g m(飽和帯厚 b = %g m。gw_sat0 = %g)\n'
              '拡散係数 D = K b / Sy = %.3f m²/s' % (zbot_b, M.ZB, sci(k), sy, wt0, b, sat0, D),
              'aquifer: base %g m, surface %g m, K = %s m/s, Sy = %g\ninitial water table %g m (saturated thickness '
              'b = %g m; gw_sat0 = %g)\ndiffusivity D = K b / Sy = %.3f m²/s' % (zbot_b, M.ZB, sci(k), sy, wt0, b, sat0, D)),
            ha='center', va='top')
    F.label(bx, 520, zbot_b - 1.0, T('不透水の基盤', 'impermeable base'), ha='center', va='center', bbox=None)
    F.label(bx, L - 8, 20, T('無流束', 'no flux'), ha='right', va='center')
    F.label(bx, 12, 20, T('河道のセル: 帯水層の底 %g m\n(飽和すると厚さ %g m = b。\n河道が帯水層を貫く)' % (zbot_r, M.SDR),
                          'channel cell: aquifer base %g m\n(saturated thickness %g m = b;\nthe river penetrates the aquifer)'
                          % (zbot_r, M.SDR)), ha='left', va='center')
    bx.set_xlim(-30, L + 30)
    bx.set_ylim(zbot_r - 2.0, M.ZB + 2.5)
    bx.set_xlabel(T('河道のセルの中心からの距離 x (m)', 'distance from the channel-cell centre x (m)'))
    bx.set_ylabel(T('標高 (m)', 'elevation (m)'))
    bx.set_title(T('(b) 縦断(縦を誇張。河道の水位の変化 %g m は見えない大きさ。拡大は (c))' % M.H0,
                   '(b) Long section (vertical exaggeration; the stage change of %g m is too small to see; zoom in (c))'
                   % M.H0))
    F.grid(bx, axis='y')

    # (c) 河道の近くの拡大
    xr = 52.5
    F.rect(c, -dy / 2, 37.0, dy, M.ZR - 37.0, F.GROUND)
    F.rect(c, -dy / 2, M.ZR, dy, M.ETA0 - M.ZR, F.WATER)
    F.rect(c, -dy / 2, M.ETA0, dy, M.H0, F.WATER, alpha=0.45)
    F.rect(c, dy / 2, 37.0, xr - dy / 2, M.ZB - 37.0, F.GROUND)
    for xe in np.arange(dy / 2, xr, dy):
        c.plot([xe, xe], [37.0, M.ZB], color='white', lw=0.6, zorder=2)
    c.plot([-dy / 2, dy / 2], [M.ETA0 + M.H0] * 2, color=F.WATER_LINE, lw=1.0, ls=(0, (3, 2)), zorder=4)
    c.plot([-dy / 2, xr], [wt0, wt0], color=F.WATER_LINE, lw=1.2, zorder=4)
    c.plot([0, 0], [37.0, M.ZB + 0.6], color=F.TEXT2, lw=0.9, ls=(0, (1, 2)), zorder=4)
    for x in C.PROFILE_X:
        if x < xr:
            F.probe(c, x, wt0)
    F.label(c, 0.3, M.ETA0 + M.H0 + 0.05, T('最高水位 %g m' % (M.ETA0 + M.H0), 'peak stage %g m' % (M.ETA0 + M.H0)),
            ha='left', va='bottom', fontsize=7.5)
    F.label(c, 0.4, M.ZR - 0.25, T('河床 %g m' % M.ZR, 'bed %g m' % M.ZR), ha='left', va='center', fontsize=7.5)
    F.label(c, 10.5, M.ZB + 0.08, T('河岸の地表 %g m(最高水位より %g m 高い)' % (M.ZB, M.ZB - M.ETA0 - M.H0),
                                     'bank surface %g m (%g m above the peak stage)' % (M.ZB, M.ZB - M.ETA0 - M.H0)),
            ha='left', va='bottom', fontsize=7.5)
    F.label(c, 30, wt0 + 0.12, T('初めの地下水位 = 平水の水位 %g m' % wt0, 'initial water table = normal stage %g m' % wt0),
            ha='center', va='bottom', fontsize=7.5)
    F.note(c, 0.5, M.ZB + 0.62, T('実効の河岸 = 河道のセルの中心 x = 0', 'effective bank = channel-cell centre x = 0'),
           ha='left', va='bottom', color=F.TEXT, fontsize=7.5)
    F.dim(c, (dy / 2, 37.95), (xr, 37.95), T('計算の貯留を数える範囲(x ≥ Δy/2)', 'storage counted (x ≥ Δy/2)'),
          fontsize=7.5)
    c.annotate('', xy=(dy + a_leak, 37.45), xytext=(0, 37.45),
               arrowprops=dict(arrowstyle='<|-|>', color=F.TEXT2, lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=7))
    F.label(c, dy + a_leak + 0.8, 37.45, T('leak: Δy + a = %g m\n(通水能 K b /(Δy + a))' % (dy + a_leak),
                                           'leak: Δy + a = %g m\n(conductance K b / (Δy + a))' % (dy + a_leak)),
            ha='left', va='center', fontsize=7.5)
    c.set_xlim(-dy / 2 - 1.0, xr)
    c.set_ylim(37.2, M.ZB + 1.0)
    c.set_xlabel(T('x (m)', 'x (m)'))
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 河道の近くの拡大(白線 = セルの境)', '(c) Close-up near the river (white lines = cell edges)'))
    F.grid(c, axis='y')

    # (d) 洪水波
    th = st[:, 0] / 60.0
    d.plot(th, st[:, 1] - M.ETA0, color=F.SERIES[0], lw=1.2, label=T('河道の水位の上昇 s(t)', 'river stage rise s(t)'))
    for tt in C.PROFILE_T:
        d.axvline(tt / 3600.0, color=F.TEXT2, lw=0.7, ls=(0, (2, 2)))
    F.note(d, C.PROFILE_T[-1] / 3600.0 - 1.5, 0.52, T('地下水位の判定の時刻\n6・12・24・48・120 h', 'times of the water-table\n'
                                                     'check: 6, 12, 24, 48, 120 h'), ha='right', va='top')
    F.note(d, 30, 0.30,
           T('s(t) = (h0/2)(1 − cos 2πt/τ)(t ≤ τ)\nh0 = %g m、τ = %g 日、10 分ごとの折れ線\n\n'
             'open: f_gwbed = 0(河道のセルの K_sv = %g m/s)\n'
             'leak: f_gwbed = 2、K_b = %s m/s、λ = %s 1/s\n(M = K_b/λ = %g m、a = K/λ = %g m)'
             % (M.H0, M.TAU / 86400.0, ksv, sci(kb), sci(lam), kb / lam, a_leak),
             's(t) = (h0/2)(1 − cos 2πt/τ) (t ≤ τ)\nh0 = %g m, τ = %g day, 10-min polyline\n\n'
             'open: f_gwbed = 0 (channel-cell K_sv = %g m/s)\n'
             'leak: f_gwbed = 2, K_b = %s m/s, λ = %s 1/s\n(M = K_b/λ = %g m, a = K/λ = %g m)'
             % (M.H0, M.TAU / 86400.0, ksv, sci(kb), sci(lam), kb / lam, a_leak)),
           ha='left', va='center', color=F.TEXT, fontsize=7.5)
    d.set_xlim(0, M.TEND / 3600.0)
    d.set_ylim(0, 0.56)
    d.set_xlabel(T('時刻 t (h)', 'time t (h)'))
    d.set_ylabel(T('水位の上昇 (m)', 'stage rise (m)'))
    d.set_title(T('(d) 洪水波(5 日間を計算)', '(d) Flood wave (5 days computed)'))
    d.legend(loc='upper left')
    F.grid(d)
    F.save(fig, 'setup.webp')


def result():
    data = {case: series(case, a) for case, a in CASES}
    errs = {case: head_errors(case, a, data[case]) for case, a in CASES}

    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 6, hspace=0.42, wspace=1.1)
    a = fig.add_subplot(gs[0, 0:2])
    b = fig.add_subplot(gs[0, 2:4])
    c = fig.add_subplot(gs[0, 4:6])
    d = fig.add_subplot(gs[1, 0:3])
    e = fig.add_subplot(gs[1, 3:6])

    # (a) 河岸貯留の時間変化
    for m, (case, _) in enumerate(CASES):
        r = data[case]
        a.plot(r['t'] / 3600.0, r['va'], color=F.THEORY, lw=1.0, ls='-' if case == 'open' else (0, (4, 2)),
               label=T('解\n(Cooper & Rorabaugh)', 'solution\n(Cooper & Rorabaugh)') if case == 'open'
               else T('解\n(Hall & Moench)', 'solution\n(Hall & Moench)'))
        a.plot(r['t'][::2] / 3600.0, r['vn'][::2], ls='none', marker='o' if case == 'open' else 's', ms=2.8,
               color=F.SERIES[m], label=T('計算 %s' % case, 'computed %s' % case))
    for tt, s, ha, dx in ((12.0, T('水位の最高', 'peak stage'), 'right', -1.0),
                          (24.0, T('洪水の終わり', 'flood ends'), 'left', 1.0)):
        a.axvline(tt, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
        F.note(a, tt + dx, 9.7, s, ha=ha, va='top', fontsize=7)
    a.set_xlim(0, 120)
    a.set_ylim(0, 10)
    a.set_xlabel(T('時刻 t (h)', 'time t (h)'))
    a.set_ylabel(T('河岸貯留 V (m³/河道 1 m)', 'bank storage V (m³ per m of river)'))
    a.set_title(T('(a) 河岸貯留', '(a) Bank storage'))
    a.legend(loc='upper right', bbox_to_anchor=(1.0, 0.92), fontsize=7)
    F.grid(a)

    # (b) 貯留のずれ(判定 1)
    F.band(b, -100.0 * C.TOL_V, 100.0 * C.TOL_V, label=T('許容 ±1 %', 'tolerance ±1 %'))
    for m, (case, _) in enumerate(CASES):
        r = data[case]
        vmax = r['va'].max()
        b.plot(r['t'] / 3600.0, 100.0 * (r['vn'] - r['va']) / vmax, color=F.SERIES[m], lw=1.3,
               label=T('%s(判定)' % case, '%s (judged)' % case))
        b.plot(r['t'] / 3600.0, 100.0 * (r['vn'] - r['vt']) / vmax, color=F.SERIES[m], lw=1.0, ls=(0, (1, 1.5)))
    b.plot([], [], color=F.TEXT2, lw=1.0, ls=(0, (1, 1.5)),
           label=T('解を河道のセルの中心から\n積分した場合(参考)', 'solution integrated from the\nchannel-cell centre (info)'))
    b.axhline(0, color=F.TEXT2, lw=0.6)
    b.set_xlim(0, 120)
    b.set_ylim(-3.5, 1.6)
    b.set_xlabel(T('時刻 t (h)', 'time t (h)'))
    b.set_ylabel(T('(計算 − 解) / 解の最大値 (%)', '(model − solution) / solution max (%)'))
    b.set_title(T('(b) 河岸貯留のずれ', '(b) Storage error'))
    b.legend(loc='lower right', fontsize=7)
    F.grid(b)

    # (c) 地下水位の上昇のずれ(判定 2。各時刻の 5 点の最大)
    F.band(c, 0, C.TOL_H, label=T('許容 0.005 m', 'tolerance 0.005 m'))
    xs = np.arange(len(C.PROFILE_T))
    for m, (case, _) in enumerate(CASES):
        worst = [max(abs(hn - he) for tt, x, hn, he in errs[case] if tt == t0) for t0 in C.PROFILE_T]
        c.plot(xs, worst, marker='o' if case == 'open' else 's', ms=4.5, lw=1.0, color=F.SERIES[m], label=case)
    c.set_xticks(xs)
    c.set_xticklabels(['%g' % (t0 / 3600.0) for t0 in C.PROFILE_T])
    c.set_ylim(0, 0.0058)
    c.set_xlabel(T('時刻 t (h)', 'time t (h)'))
    c.set_ylabel(T('5 点の最大の |計算 − 解| (m)', 'max |model − solution| of 5 points (m)'))
    c.set_title(T('(c) 地下水位の上昇のずれ', '(c) Water-table rise error'))
    c.legend(loc='upper right', fontsize=7)
    F.grid(c)

    # (d)(e) 地下水位の上昇の分布
    xx = np.linspace(0.0, 400.0, 161)
    for ax, (case, aa), tag in ((d, CASES[0], '(d)'), (e, CASES[1], '(e)')):
        r = data[case]
        for m, tt in enumerate(C.PROFILE_T):
            he = [C.duhamel(C.step_head(x, aa), tt) for x in xx]
            ax.plot(xx, he, color=F.THEORY, lw=0.9)
            col = r['cols'][round(tt)]
            xm = np.array([j * C.DY for j in range(1, 81, 2)])
            hm = np.array([col[j] / C.SY for j in range(1, 81, 2)])
            ax.plot(xm, hm, ls='none', marker='o', ms=3.2, color=F.SERIES[m], label='%g h' % (tt / 3600.0))
            sv = C.H0 / 2.0 * (1.0 - math.cos(2.0 * math.pi * tt / C.TAU)) if tt <= C.TAU else 0.0
            ax.plot([0.0], [sv], ls='none', marker='D', ms=4.5, mfc='white', mec=F.SERIES[m], mew=1.2, zorder=5)
        ax.plot([], [], color=F.THEORY, lw=0.9, label=T('解', 'solution'))
        ax.plot([], [], ls='none', marker='D', ms=4.5, mfc='white', mec=F.TEXT2, mew=1.2,
                label=T('x = 0: 河道の水位の上昇', 'x = 0: river stage rise'))
        ax.set_xlim(-5, 400)
        ax.set_ylim(0, 0.52)
        ax.set_xlabel(T('河道のセルの中心からの距離 x (m)', 'distance from the channel-cell centre x (m)'))
        ax.set_ylabel(T('地下水位の上昇 (m)', 'water-table rise (m)'))
        ax.set_title('%s %s' % (tag, name(case)))
        ax.legend(loc='upper right', fontsize=7, ncol=2)
        F.grid(ax)
    F.save(fig, 'gwbank.webp')


if __name__ == '__main__':
    setup()
    result()
