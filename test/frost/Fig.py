#!/usr/bin/env python3
"""test/frost の図: 凍土による浸透抑制(f_gwfrost)の線形低減と解析解。

  python3 Fig.py        → figs/setup.webp(配置)・figs/frost.webp(貯留・低減係数・判定の値)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt の値から描く。結果図は ./Run.sh の結果(result/ の Log.txt・Ff0000〜0002.txt・
Hg0002.txt)を読み、解析解と判定の値は Check_frost.py と同じ定数・式(離散解 sgrnd)で計算する。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_frost as C  # noqa: E402

RES = os.path.join(HERE, 'result')


def param_value(key):
    with open(os.path.join(HERE, 'param.txt')) as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % re.escape(key), line)
            if m:
                return float(m.group(1))
    raise KeyError(key)


NX = int(param_value('nx'))
L = param_value('lx')
DX = L / NX
TA = param_value('temp0')                # 気温 (℃)
FIFULL = param_value('fro_fifull')       # 完全凍結の凍結指数 (℃·day)
SD = param_value('sd0')                  # 土層厚 (m)
SY = param_value('sy0')                  # 有効間隙率
DFI = -TA * C.DT / 86400.0               # 1 ステップの凍結指数の増分 (℃·day)。fro_tf = 0


def log_rows():
    """Log.txt の (時刻 s, S_surf, S_grnd, S_total)(Check_frost.py と同じ読み方)。"""
    out = []
    with open(os.path.join(RES, 'Log.txt')) as f:
        head = f.readline().replace(',', ' ').split()
        i_s, i_g, i_t = head.index('S_surf(m)'), head.index('S_grnd(m)'), head.index('S_total(m)')
        for line in f:
            c = line.split()
            if not c:
                continue
            out.append((C.hms(c[0]), float(c[i_s]), float(c[i_g]), float(c[i_t])))
    return np.array(out)


def txt_map(name):
    return np.loadtxt(os.path.join(RES, name))


def sci(v):
    m, e = ('%.0e' % v).split('e')
    return '%se%d' % (m, int(e))


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11, 5.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.6], height_ratios=[1.1, 1.0], wspace=0.14, hspace=0.45)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面
    F.rect(a, 0, 0, L, L, F.WATER, zorder=1)
    F.cellgrid(a, 0, L, 0, L, dx=DX, dy=DX, color='white', lw=0.5)
    F.rect(a, 0, 0, L, L, 'none', ec=F.WALL, lw=2.6, zorder=6)
    F.label(a, L / 2, L / 2, T('全 %d セルで同じ条件\n(初期の水 %g m・土層・気温)' % (NX * NX, C.H0),
                               'the same conditions in all %d cells\n(initial water %g m, soil, air temperature)'
                               % (NX * NX, C.H0)), ha='center', va='center', fontsize=8.5)
    F.label(a, L / 2, L + 1.6, T('四周は壁(流出なし)・地盤は平坦', 'walls on all sides (no outflow); flat ground'),
            ha='center', va='bottom', fontsize=8)
    F.dim(a, (0, -2.2), (L, -2.2), T('%g m(%d セル × Δx = %g m)' % (L, NX, DX), '%g m (%d cells × Δx = %g m)' % (L, NX, DX)))
    a.set_xlim(-1.5, L + 1.5)
    a.set_ylim(-4.6, L + 4.2)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面(%d × %d セル)' % (NX, NX), '(a) Plan (%d × %d cells)' % (NX, NX)))

    # (b) 横断
    zbot = -SD
    F.rect(b, 0, zbot, L, SD, F.GROUND, zorder=1)
    b.plot([0, L], [zbot, zbot], color=F.GROUND_LINE, lw=1.0, zorder=3)
    b.plot([0, L], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=3)
    F.rect(b, 0, 0, L, C.H0, F.WATER, zorder=2)
    b.plot([0, L], [C.H0, C.H0], color=F.WATER_LINE, lw=1.2, zorder=4)
    for x in (0.0, L):
        b.plot([x, x], [zbot, 0.3], color=F.WALL, lw=3.0, zorder=6, solid_capstyle='butt')
    for x in np.arange(4.0, L, 6.0):
        F.arrow(b, (x, 0.03), (x, -0.25), color=F.FLOW, lw=1.2)
    F.label(b, 1.0, -0.38, T('浸透 $K_s\\,F_f$($K_s$ = %s m/s、ψ = 0 で一定)' % sci(C.K),
                             'infiltration $K_s\\,F_f$ ($K_s$ = %s m/s, constant with ψ = 0)' % sci(C.K)),
            ha='left', va='center')
    F.label(b, 1.0, 0.12, T('地表の水 $h_0$ = %g m(初期)' % C.H0, 'surface water $h_0$ = %g m (initial)' % C.H0),
            ha='left', va='center')
    F.label(b, L - 1.0, 0.26, T('気温 $T_a$ = %g ℃(一定・一様)' % TA, 'air temperature $T_a$ = %g ℃ (constant, uniform)' % TA),
            ha='right', va='center')
    F.label(b, 1.0, -0.66, T('土層 厚さ %g m・有効間隙率 %g(容量 %g m)。初めは空。\n地温・凍結深は解かない(凍結指数 FI だけ)'
                             % (SD, SY, SD * SY),
                             'soil %g m thick, specific yield %g (capacity %g m); empty at first.\n'
                             'No soil temperature or frost depth (freezing index FI only)' % (SD, SY, SD * SY)),
            ha='left', va='center')
    F.dim(b, (L + 1.4, zbot), (L + 1.4, 0.0), '%g m' % SD, offset=(1.4, 0), fontsize=7.5)
    b.set_xlim(-1.0, L + 4.5)
    b.set_ylim(-1.12, 0.36)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'height (m)'))
    b.set_title(T('(b) 横断(地表の水の厚さは誇張)', '(b) Cross-section (water layer exaggerated)'))

    # (c) 計算の鎖
    c.set_xlim(0, 1)
    c.set_ylim(0, 1)
    c.axis('off')
    boxes = (
        (0.00, T('気温 $T_a$', 'air temp. $T_a$'), '%g ℃' % TA),
        (0.26, T('凍結指数 FI', 'freezing index FI'), '+%s ℃·day' % sci(DFI)),
        (0.52, T('低減係数 $F_f$', 'factor $F_f$'), '$1 - FI/%g$' % FIFULL),
        (0.78, T('浸透能', 'infiltration'), '$K_s\\,F_f$'),
    )
    for x0, t1, t2 in boxes:
        F.rect(c, x0, 0.44, 0.21, 0.36, 'white', ec=F.GROUND_LINE, lw=0.9)
        c.text(x0 + 0.105, 0.68, t1, ha='center', va='center', fontsize=8, color=F.TEXT)
        c.text(x0 + 0.105, 0.54, t2, ha='center', va='center', fontsize=8, color=F.TEXT2)
    for x0 in (0.21, 0.47, 0.73):
        F.arrow(c, (x0 + 0.005, 0.62), (x0 + 0.045, 0.62), color=F.FLOW)
    F.note(c, 0.0, 0.34, T('$\\Delta FI = (T_f - T_a)\\,\\Delta t$ / 86400($T_f$ = 0 ℃、Δt = %g s)。\n'
                           'FI = %g ℃·day(t = %g s、%d ステップ)で $F_f$ = 0(不浸透)。\n浸透できる量の合計 %.7f m は'
                           '初期の水 %g m より少ないので、地表の水は最後まで残る'
                           % (C.DT, FIFULL, C.T_END, C.N, C.sgrnd(C.T_END), C.H0),
                           '$\\Delta FI = (T_f - T_a)\\,\\Delta t$ / 86400 ($T_f$ = 0 ℃, Δt = %g s).\n'
                           'At FI = %g ℃·day (t = %g s, %d steps) $F_f$ = 0 (impervious).\nThe total that can '
                           'infiltrate, %.7f m, is less than the initial water %g m,\nso surface water remains to the end'
                           % (C.DT, FIFULL, C.T_END, C.N, C.sgrnd(C.T_END), C.H0)), fontsize=8, va='top')
    c.set_title(T('(c) 計算の鎖(ステップごと)', '(c) Chain of the computation (every step)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図
def judged(lg):
    """Check_frost.py の判定の値: (名前, 値, 許容)。"""
    t, ss, sg, st = lg[:, 0], lg[:, 1], lg[:, 2], lg[:, 3]
    ex = np.array([C.sgrnd(x) for x in t])
    pos = t > 0
    items = [
        (T('1 S_grnd(全行、相対)', '1 S_grnd (all rows, relative)'), float(np.max(np.abs(sg[pos] - ex[pos]) / ex[pos])), C.RTOL),
        (T('2 S_surf = h₀ − S_grnd(m)', '2 S_surf = h₀ − S_grnd (m)'), float(np.max(np.abs(ss - (C.H0 - ex)))), C.ATOL_LOG),
        (T('2 S_total = h₀(m)', '2 S_total = h₀ (m)'), float(np.max(np.abs(st - C.H0))), C.ATOL_LOG),
    ]
    for k, tk in ((0, 0.0), (1, 1800.0), (2, C.T_END)):
        ff = txt_map('Ff%04d.txt' % k)
        items.append((T('3 Ff(%g s)' % tk, '3 Ff (%g s)' % tk),
                      float(np.max(np.abs(ff - (1.0 - (tk / C.DT) / C.N)))), C.ATOL_MAP))
    hg = txt_map('Hg0002.txt')
    items.append((T('4 Hg(%g s、m)' % C.T_END, '4 Hg (%g s, m)' % C.T_END), float(np.max(np.abs(hg - C.sgrnd(C.T_END)))), C.ATOL_MAP))
    return items


def result():
    lg = log_rows()
    t = lg[:, 0]
    fig, (a, b, c) = F.figure(1, 3, width=11.0, height=4.0,
                              gridspec_kw=dict(width_ratios=[1.25, 0.95, 1.0], wspace=0.62))
    tt = np.arange(0.0, C.T_END + 1.0, 30.0)
    ex = np.array([C.sgrnd(x) for x in tt])
    a.plot(tt, ex, color=F.THEORY, lw=1.0, label=T('解析解(離散)', 'analytical (discrete)'))
    a.plot(tt, C.H0 - ex, color=F.THEORY, lw=1.0)
    a.plot(tt, np.full_like(tt, C.H0), color=F.THEORY, lw=1.0)
    for k, key, col in ((1, T('地表 S_surf', 'surface S_surf'), F.SERIES[0]),
                        (2, T('地下 S_grnd', 'subsurface S_grnd'), F.SERIES[1]),
                        (3, T('合計 S_total', 'total S_total'), F.SERIES[2])):
        a.plot(t, lg[:, k], 'o', ms=5, color=col, mec='white', mew=0.6, ls='none', label=key, zorder=5)
    F.note(a, 1500, 0.0035, T('$S_{grnd}(3600\\,\\mathrm{s})$ = %.7f m\n(連続解 $K_s T/2$ = %.3f m)' % (C.sgrnd(C.T_END), C.K * C.T_END / 2),
                              '$S_{grnd}(3600\\,\\mathrm{s})$ = %.7f m\n(continuous $K_s T/2$ = %.3f m)' % (C.sgrnd(C.T_END), C.K * C.T_END / 2)),
           va='bottom')
    a.set_xlim(0, C.T_END)
    a.set_ylim(0, 0.058)
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel(T('領域平均の水量 (m)', 'domain-mean water (m)'))
    F.grid(a)
    a.legend(loc='center left', bbox_to_anchor=(0.03, 0.45))
    a.set_title(T('(a) 貯留(Log.txt)と解析解', '(a) Storage (Log.txt) and analytical'))

    b.plot(tt, 1.0 - tt / C.T_END, color=F.THEORY, lw=1.0, label=T('$1 - FI/FI_{full}$', '$1 - FI/FI_{full}$'))
    for k, tk in ((0, 0.0), (1, 1800.0), (2, C.T_END)):
        ff = txt_map('Ff%04d.txt' % k)
        b.plot([tk, tk], [ff.min(), ff.max()], '-', color=F.SERIES[0], lw=3)
        b.plot([tk], [ff.mean()], 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, ls='none',
               label=T('分布 Ff(441 セル)', 'map Ff (441 cells)') if k == 0 else None, zorder=5)
        F.note(b, tk + (90 if k < 2 else -90), ff.mean() + 0.05, '%.4f' % ff.mean(), ha='left' if k < 2 else 'right')
    F.note(b, 0, 0.02, T('FI = %g (1 − Ff) ℃·day' % FIFULL, 'FI = %g (1 − Ff) ℃·day' % FIFULL))
    b.set_xlim(-150, C.T_END + 150)
    b.set_ylim(-0.05, 1.12)
    b.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    b.set_ylabel(T('低減係数 Ff', 'reduction factor Ff'))
    F.grid(b)
    b.legend(loc='lower left', bbox_to_anchor=(0.0, 0.08))
    b.set_title(T('(b) 低減係数', '(b) Reduction factor'))

    items = judged(lg)
    y = np.arange(len(items))[::-1]
    floor = 1e-17
    for yi, (name, v, tol) in zip(y, items):
        c.plot([tol, tol], [yi - 0.3, yi + 0.3], color=F.THEORY, lw=2.0)
        c.plot([max(v, floor)], [yi], 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, zorder=5)
        if v == 0:
            F.note(c, floor * 2.2, yi, T('0(一致)', '0 (exact)'), va='center', fontsize=7.5)
    c.plot([], [], color=F.THEORY, lw=2.0, label=T('許容', 'tolerance'))
    c.plot([], [], 'o', ms=6, color=F.SERIES[0], ls='none', label=T('判定の値', 'value'))
    c.set_xscale('log')
    c.set_xlim(floor / 2, 1e-1)
    c.set_ylim(-0.7, len(items) - 0.3)
    c.set_yticks(y)
    c.set_yticklabels([it[0] for it in items], fontsize=8)
    c.set_xlabel(T('ずれ(相対または m)', 'deviation (relative or m)'))
    F.grid(c, 'x')
    c.legend(loc='center', bbox_to_anchor=(0.5, 0.42))
    c.set_title(T('(c) 判定の値と許容', '(c) Criterion values'))
    F.save(fig, 'frost.webp')
    print('S_grnd(end) = %.14f, analytical %.14f' % (lg[-1, 2], C.sgrnd(C.T_END)))
    for name, v, tol in items:
        print('  %-36s %.3e (tol %.0e)' % (name, v, tol))


if __name__ == '__main__':
    setup()
    result()
