#!/usr/bin/env python3
"""test/nest_identity の図: 比 1:1 の自己ネストの構成と、子と親の比較。

  python3 Fig.py        → figs/setup.webp(配置と比べ方)・figs/result.webp(比べた量)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param_*.txt・nest_*.txt と ../chichibu/data_chichibu_500m の流域マスク・地盤高)から描く。wave の
初期水位は src/user_initial.f90 の wave_hump(半径 15 m の円形コサイン、高さ 1 m)を同じ式で描く。帯の幅は自動の
規則(移流スキーム 1 は 2、2・3 は 3。nest_models.md §7)で決める。
結果図は ./Run.sh の結果を読む: 親と子の H(result_<構成>_root/・_child/)、nestcheck の毎ステップの値
(Screen_wave_nh*.log。nestcheck は 0 でないステップと 20 ステップごとに 1 行を出す)、再開と Flather の Log.txt。
出力ファイルの H は小数 4 桁なので、ファイルで見た差の分解能は 1e-4 m(判定は nestcheck がメモリ上の値で行う)。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

HUMP_L, HUMP_H = 30.0, 0.5          # src/user_initial.f90 の initial_wave_hump の ll・hh
TOL_NH = 1e-10                      # Run_nest.sh が nh・nh0・nha・nhtc の nestcheck に渡す許容差


def nml(name):
    """param*.txt の「名前 = 値」(コメント行と行末の ! 以降を除く。後の代入が勝つ)。"""
    d = {}
    for ln in open(os.path.join(HERE, name), encoding='utf-8'):
        s = ln.split('!', 1)[0].strip()
        m = re.match(r'([A-Za-z_]\w*)\s*=\s*(.+)$', s)
        if m:
            d[m.group(1)] = m.group(2).strip().strip('"\'')
    return d


def nest_line(name):
    """nest_*.txt の子の行: (r, r_t, i0, j0)。"""
    for ln in open(os.path.join(HERE, name), encoding='utf-8'):
        p = ln.split('#', 1)[0].split()
        if len(p) >= 7 and p[1] != '0':
            return tuple(int(v) for v in p[3:7])
    raise ValueError(name)


def nb_auto(scheme):
    """nest_nb = 0(自動)の帯の幅: 移流スキーム 1 は 2、2・3 は 3(nest_models.md §7)。"""
    return 2 if scheme == 1 else 3


def conf_wave():
    p, c = nml('param_wave_root.txt'), nml('param_wave_child.txt')
    _, _, i0, j0 = nest_line('nest_wave.txt')
    nx, lx = int(p['nx']), float(p['lx'])
    s1 = int(nml('param_wave_s1_child.txt').get('f_advection_scheme', 3))
    return dict(nx=nx, lx=lx, dx=lx / nx, h0=float(p['h0']), nxc=int(c['nx']), i0=i0, j0=j0,
                nb=nb_auto(int(c.get('f_advection_scheme', 3))), nb_s1=nb_auto(s1), dt=float(p['dt']), tt=float(p['tt']))


def conf_chichibu():
    p, c = nml('param_chichibu_root.txt'), nml('param_chichibu_child.txt')
    _, _, i0, j0 = nest_line('nest_chichibu.txt')
    return dict(nx=int(p['nx']), ny=int(p['ny']), dx=float(p['dx']), nxc=int(c['nx']), nyc=int(c['ny']), i0=i0, j0=j0,
                nb=nb_auto(int(c.get('f_advection_scheme', 3))), data=os.path.normpath(os.path.join(HERE, p['dir_data'])),
                fn_z=p['fn_z'], fn_mask=p['fn_mask'], fn_rw=p['fn_rw'])


def conf_flather():
    c = nml('param_wave_fl_child.txt')
    _, _, i0, j0 = nest_line('nest_wave_fl.txt')
    return dict(nxc=int(c['nx']), i0=i0, j0=j0)


def grid_file(path, nx, ny):
    return np.array(open(path).read().split(), float).reshape(ny, nx)


def hump(n, dx, h0):
    """wave_hump の初期水深(セル中心。領域の中心に円形コサイン)。"""
    x = (np.arange(n) + 0.5) * dx
    xx, yy = np.meshgrid(x - n * dx / 2, x - n * dx / 2)
    rr = np.hypot(xx, yy)
    return x, h0 + np.where(rr < HUMP_L / 2, HUMP_H * np.cos(rr / HUMP_L * 2 * np.pi) + HUMP_H, 0.0)


def box(ax, x, y, w, h, text, fc='white', ec=F.TEXT2, fs=8, **kw):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc=fc, ec=ec, lw=0.9,
                                zorder=3, **kw))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=F.TEXT, zorder=4)


def setup():
    w, ch, fl = conf_wave(), conf_chichibu(), conf_flather()
    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], width_ratios=[1.0, 0.9, 1.25], hspace=0.30, wspace=0.30)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])
    cx = fig.add_subplot(gs[0, 2])
    dx_ = fig.add_subplot(gs[1, 0])
    ex = fig.add_subplot(gs[1, 1:])

    # (a) wave: 親の全体と子の足元
    x, h = hump(w['nx'], w['dx'], w['h0'])
    ax.imshow(h, origin='lower', extent=(0, w['lx'], 0, w['lx']), cmap='Blues', vmin=0.6, vmax=2.1,
              interpolation='nearest')
    x0, x1 = (w['i0'] - 1) * w['dx'], (w['i0'] - 1 + w['nxc']) * w['dx']
    F.rect(ax, x0, x0, x1 - x0, x1 - x0, 'none', ec=F.SERIES[1], lw=1.6, zorder=4)
    F.rect(ax, x0 - 1.2, x0 - 1.2, 7, 7, 'none', ec=F.TEXT, lw=0.8, zorder=4, ls=(0, (3, 2)))
    F.note(ax, x0 + 6.5, x0 - 2.2, T('(b) の範囲', 'area of (b)'), va='top', color=F.TEXT)
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color(F.WALL)
        s.set_linewidth(2.0)
    F.label(ax, 50, 90, T('親 %d × %d、4 辺とも壁' % (w['nx'], w['nx']), 'parent %d × %d, walls' % (w['nx'], w['nx'])),
            ha='center', va='center')
    F.label(ax, 50, x1 + 3.5, T('子 %d × %d(親セル %d..%d)' % (w['nxc'], w['nxc'], w['i0'], w['i0'] + w['nxc'] - 1),
                                'child %d × %d (parent cells %d..%d)' % (w['nxc'], w['nxc'], w['i0'], w['i0'] + w['nxc'] - 1)),
            ha='center', va='bottom')
    F.dim(ax, (w['lx'] / 2, w['lx'] / 2), (w['lx'] / 2 + HUMP_L / 2, w['lx'] / 2), '15 m', offset=(0, 3))
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(a) wave: 水の山と子の足元', '(a) wave: mound and child'))

    # (b) 子の北西の隅(セルの単位。j は南へ)。比 1:1 で子のセル = 親のセル、外周 nb セルが帯
    lo, n = w['i0'] - 3, 11
    for i in range(lo, lo + n):
        for j in range(lo, lo + n):
            inside = i >= w['i0'] and j >= w['j0']
            band = inside and (i < w['i0'] + w['nb'] or j < w['j0'] + w['nb'])
            col = F.WINDOW if band else ('#dceaf9' if inside else 'white')
            F.rect(bx, i - 0.5, j - 0.5, 1, 1, col, ec=F.GRID, lw=0.6)
    F.rect(bx, w['i0'] - 0.5, w['j0'] - 0.5, n, n, 'none', ec=F.SERIES[1], lw=1.6, zorder=4)
    s1 = w['i0'] + w['nb_s1'] - 0.5
    bx.plot([s1, lo + n - 0.5], [s1, s1], color=F.TEXT2, lw=0.9, ls=(0, (2, 2)), zorder=5)
    bx.plot([s1, s1], [s1, lo + n - 0.5], color=F.TEXT2, lw=0.9, ls=(0, (2, 2)), zorder=5)
    F.dim(bx, (w['i0'] - 0.5, lo + 1.9), (w['i0'] + w['nb'] - 0.5, lo + 1.9), 'nb = %d' % w['nb'], offset=(0, -0.05),
          fontsize=7.5)
    F.note(bx, lo + 0.1, lo + 0.3, T('親だけのセル(子の外)', 'parent-only cells (outside the child)'), ha='left', va='center',
           color=F.TEXT, fontsize=7.5)
    bx.plot([w['i0']], [w['j0']], marker='o', ms=4.5, color=F.TEXT, zorder=6)
    F.note(bx, w['i0'] + 0.35, w['j0'] - 0.05, T('子 (1, 1) = 親 (%d, %d)' % (w['i0'], w['j0']),
                                                 'child (1, 1) = parent (%d, %d)' % (w['i0'], w['j0'])),
           ha='left', va='center', color=F.TEXT, fontsize=7.5)
    F.note(bx, w['i0'] + w['nb'] + 0.2, w['j0'] + 2.0, T('帯 ← 親の値', 'band ← parent'), ha='left',
           va='center', color=F.TEXT, fontsize=7.5)
    F.note(bx, w['i0'] + w['nb'] + 0.6, w['j0'] + 4.5, T('子の内部\n(比べるセル)\n= 親の同じセル',
                                                       'child interior\n(compared)\n= same parent cells'),
           ha='left', va='center', color=F.TEXT, fontsize=7.5)
    F.note(bx, w['i0'] + w['nb'] + 0.2, lo + n - 1.3, T('破線: スキーム 1 の\n帯 nb = %d' % w['nb_s1'],
                                                    'dashed: band nb = %d\n(scheme 1)' % w['nb_s1']),
           ha='left', va='center', fontsize=7)
    bx.set_xlim(lo - 0.5, lo + n - 0.5)
    bx.set_ylim(lo + n - 0.5, lo - 0.5)
    bx.set_xticks(range(lo, lo + n, 2))
    bx.set_yticks(range(lo, lo + n, 2))
    bx.set_aspect('equal')
    bx.set_xlabel(T('親のセル i', 'parent cell i'))
    bx.set_ylabel(T('親のセル j', 'parent cell j'))
    bx.set_title(T('(b) 子の隅: 1 セルずつ重なる', '(b) Corner of the child: cell on cell'))

    # (c) chichibu: 流域と子の足元・帯
    z = grid_file(os.path.join(ch['data'], ch['fn_z']), ch['nx'], ch['ny'])
    mask = grid_file(os.path.join(ch['data'], ch['fn_mask']), ch['nx'], ch['ny']) > 0
    rw = grid_file(os.path.join(ch['data'], ch['fn_rw']), ch['nx'], ch['ny']) > 0
    cx.imshow(np.where(mask, z, np.nan), extent=(0.5, ch['nx'] + 0.5, ch['ny'] + 0.5, 0.5), cmap='Greys', vmin=0,
              vmax=2600, interpolation='nearest', aspect='equal')
    jj, ii = np.where(rw & mask)
    cx.plot(ii + 1, jj + 1, ls='none', marker='s', ms=1.6, color=F.WATER_LINE, mew=0)
    cx.contour(np.arange(1, ch['nx'] + 1), np.arange(1, ch['ny'] + 1), mask.astype(float), levels=[0.5],
               colors=[F.WALL], linewidths=0.8)
    i0, j0, nxc, nyc, nb = ch['i0'], ch['j0'], ch['nxc'], ch['nyc'], ch['nb']
    from matplotlib.patches import Rectangle
    ring = np.zeros((ch['ny'], ch['nx']))
    ring[j0 - 1:j0 - 1 + nyc, i0 - 1:i0 - 1 + nxc] = 1
    ring[j0 - 1 + nb:j0 - 1 + nyc - nb, i0 - 1 + nb:i0 - 1 + nxc - nb] = 0
    cx.imshow(np.where(ring > 0, 1.0, np.nan), extent=(0.5, ch['nx'] + 0.5, ch['ny'] + 0.5, 0.5),
              cmap=F.plt.matplotlib.colors.ListedColormap([F.SERIES[3]]), alpha=0.55, interpolation='nearest',
              aspect='equal')
    cx.add_patch(Rectangle((i0 - 0.5, j0 - 0.5), nxc, nyc, fill=False, ec=F.SERIES[1], lw=1.6, zorder=4))
    F.label(cx, i0 + nxc / 2, j0 + nyc + 1.2, T('子 %d × %d(親セル %d..%d × %d..%d)' % (nxc, nyc, i0, i0 + nxc - 1, j0, j0 + nyc - 1),
                                                 'child %d × %d (cells %d..%d × %d..%d)' % (nxc, nyc, i0, i0 + nxc - 1, j0, j0 + nyc - 1)),
            ha='center', va='top', fontsize=7.5)
    cx.set_xlim(0.5, ch['nx'] + 0.5)
    cx.set_ylim(ch['ny'] + 0.5, 0.5)
    cx.set_xlabel(T('列 i(東へ)', 'column i (east)'))
    cx.set_ylabel(T('行 j(南へ)', 'row j (south)'))
    cx.set_title(T('(c) chichibu 500 m: 子の足元と帯(黄、nb = %d)' % nb, '(c) chichibu 500 m: child and band (yellow, nb = %d)' % nb))

    # (d) Flather: 親は静水、子は自前の水の山、4 辺が放射
    nfl = fl['nxc']
    xc, hc = hump(nfl, w['dx'], w['h0'])
    f0 = (fl['i0'] - 1) * w['dx']
    F.rect(dx_, 0, 0, w['lx'], w['lx'], '#dceaf9', zorder=0)
    dx_.imshow(hc, origin='lower', extent=(f0, f0 + nfl * w['dx'], f0, f0 + nfl * w['dx']), cmap='Blues', vmin=0.6,
               vmax=2.1, interpolation='nearest', zorder=1)
    F.rect(dx_, f0, f0, nfl * w['dx'], nfl * w['dx'], 'none', ec=F.SERIES[1], lw=1.6, zorder=4, ls=(0, (5, 2)))
    for s in dx_.spines.values():
        s.set_visible(True)
        s.set_color(F.WALL)
        s.set_linewidth(2.0)
    c = w['lx'] / 2
    for p0, p1 in (((c, f0 + nfl * w['dx'] - 3), (c, f0 + nfl * w['dx'] + 7)), ((c, f0 + 3), (c, f0 - 7)),
                   ((f0 + 3, c), (f0 - 7, c)), ((f0 + nfl * w['dx'] - 3, c), (f0 + nfl * w['dx'] + 7, c))):
        F.arrow(dx_, p0, p1, lw=1.2)
    F.label(dx_, 50, 93, T('親 %d × %d: 静水 h = %.0f m' % (w['nx'], w['nx'], w['h0']),
                           'parent %d × %d: still, h = %.0f m' % (w['nx'], w['nx'], w['h0'])), ha='center', va='center')
    F.label(dx_, 50, 7, T('子 %d × %d(親セル %d..%d)\n4 辺が放射、nb = 0' % (nfl, nfl, fl['i0'], fl['i0'] + nfl - 1),
                          'child %d × %d (parent cells %d..%d)\nradiation on 4 sides, nb = 0' % (nfl, nfl, fl['i0'], fl['i0'] + nfl - 1)),
            ha='center', va='center')
    dx_.set_xlim(0, w['lx'])
    dx_.set_ylim(0, w['lx'])
    dx_.set_aspect('equal')
    dx_.set_xlabel('x (m)')
    dx_.set_ylabel('y (m)')
    dx_.set_title(T(r'(d) flather: 親の値は $\eta_e$ = 1 m・$u_{n,e}$ = 0', r'(d) flather: parent gives $\eta_e$ = 1 m, $u_{n,e}$ = 0'))

    # (e) 親の 1 ステップの中の順序と、比べるもの
    ex.set_xlim(-0.75, 10)
    ex.set_ylim(0, 6.2)
    ex.axis('off')
    ex.set_title(T('(e) 親の 1 ステップの順序(r = r_t = 1)と、比べるもの', '(e) Order within one parent step (r = r_t = 1) and what is compared'))
    F.note(ex, 0.45, 5.15, T('親', 'parent'), color=F.TEXT, fontsize=9, ha='right', va='center')
    F.note(ex, 0.45, 2.35, T('子', 'child'), color=F.TEXT, fontsize=9, ha='right', va='center')
    box(ex, 0.55, 4.75, 1.85, 0.8, T('① $t^n$ の値を\n控える', '① keep the\nvalues at $t^n$'))
    box(ex, 2.75, 4.75, 2.2, 0.8, T('② 親の 1 ステップ\n$P^n \\rightarrow P^{n+1}$', '② parent step\n$P^n \\rightarrow P^{n+1}$'), fc='#eef4fc')
    box(ex, 2.75, 1.95, 2.2, 0.8, T('④ 子の 1 ステップ\n$C^n \\rightarrow C^{n+1}$', '④ child step\n$C^n \\rightarrow C^{n+1}$'), fc='#eef4fc')
    box(ex, 0.55, 1.95, 1.85, 0.8, T('③ 帯 ← 親の $t^n$\n(同じセルの値)', '③ band ← parent\nat $t^n$ (same cell)'), fc=F.WINDOW)
    F.arrow(ex, (2.4, 5.15), (2.75, 5.15), color=F.TEXT2, lw=1.0)
    F.arrow(ex, (1.47, 4.75), (1.47, 2.75), color=F.TEXT2, lw=1.0)
    F.arrow(ex, (2.4, 2.35), (2.75, 2.35), color=F.TEXT2, lw=1.0)
    ex.annotate('', xy=(4.6, 4.75), xytext=(4.6, 2.75),
                arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, ls=(0, (3, 2)), mutation_scale=10))
    F.note(ex, 4.5, 3.75, T('⑤ 双方向だけ: 親の足元の\n内部 ← 子(恒等の置換)', '⑤ two-way only: parent\nfootprint ← child (identity)'),
           ha='right', va='center')
    box(ex, 6.75, 3.35, 3.15, 0.95, T('⑥ nestcheck(毎ステップ)\n子の内部の h・vv  vs  親の足元\n差 0(nh 系は 1e-10 以下)',
                                       '⑥ nestcheck (every step)\nh, vv of the child interior vs\nthe parent footprint: 0 (nh: ≤ 1e-10)'),
        fc='white', ec=F.SERIES[1], fs=7.5)
    ex.plot([5.0, 6.75], [5.15, 3.85], color=F.SERIES[1], lw=0.9)
    ex.plot([5.0, 6.75], [2.35, 3.8], color=F.SERIES[1], lw=0.9)
    F.note(ex, 0.55, 1.2, T('終わった後の比較(構成による):', 'after the run (depending on the configuration):'),
           color=F.TEXT, fontsize=8)
    items = (T('双方向・fb3・gw: ルートの save(state.dat・swflow_enc.dat)= 単独ラン(cmp)',
               'two-way, fb3, gw: root save files (state.dat, swflow_enc.dat) = stand-alone run (cmp)'),
             T('flather: 子の Log.txt = 放射境界だけの単独ラン(cmp)',
               'flather: child Log.txt = stand-alone run with the radiation boundary only (cmp)'),
             T('restart: t = 4 s で保存・再開したランの Log の行 = 中断なしのラン',
               'restart: Log rows of the run saved and restarted at t = 4 s = uninterrupted run'))
    for k, s in enumerate(items):
        F.note(ex, 0.75, 0.82 - 0.36 * k, '• ' + s, color=F.TEXT, fontsize=7.5)
    F.save(fig, 'setup.webp')


def read_log(path):
    """Log.txt の行: 時刻 (s)、S (m)、h_max (m)。"""
    rows = []
    for ln in open(path):
        p = ln.split()
        if len(p) < 9 or ':' not in p[0]:
            continue
        hh, mm, ss = p[0].split(':')
        rows.append([int(hh) * 3600 + int(mm) * 60 + float(ss), float(p[2]), float(p[6])])
    return np.array(rows)


def nestcheck_steps(name):
    """Screen_<name>.log の nestcheck の行: (ステップ, max|dh|, max|dvv|)。"""
    out = []
    for ln in open(os.path.join(HERE, 'Screen_%s.log' % name)):
        p = ln.split()
        if ln.startswith('nestcheck: step '):
            out.append((int(p[2]), float(p[5]), float(p[8])))
    return np.array(out)


def child_vs_parent(conf, root, child, k, nxp, nyp):
    """出力 k の H: 子と親の足元、|子 − 親| の内部・帯の最大。"""
    p = grid_file(os.path.join(HERE, root, 'H%04d.txt' % k), nxp, nyp)
    c = grid_file(os.path.join(HERE, child, 'H%04d.txt' % k), conf['nxc'], conf.get('nyc', conf['nxc']))
    fp = p[conf['j0'] - 1:conf['j0'] - 1 + c.shape[0], conf['i0'] - 1:conf['i0'] - 1 + c.shape[1]]
    inner = np.zeros(c.shape, bool)
    nb = conf['nb']
    inner[nb:-nb, nb:-nb] = True
    d = np.abs(c - fp)
    return c, fp, d[inner].max(), d[~inner].max(), inner


def result():
    w, ch = conf_wave(), conf_chichibu()
    fig, axs = F.figure(2, 3, width=11.0, height=7.6, gridspec_kw=dict(wspace=0.42, hspace=0.50))
    (ax, bx, cx), (dx_, ex, fx) = axs

    # (a) wave t = 5 s: 子の中央の行の水深(親 = 線、子 = 印)
    kt = 5
    c, fp, _, _, _ = child_vs_parent(w, 'result_wave_root', 'result_wave_child', kt, w['nx'], w['nx'])
    jm = w['nxc'] // 2
    xcell = (w['i0'] - 1 + np.arange(w['nxc']) + 0.5) * w['dx']
    for s0, s1 in ((xcell[0] - w['dx'] / 2, xcell[w['nb'] - 1] + w['dx'] / 2),
                   (xcell[-w['nb']] - w['dx'] / 2, xcell[-1] + w['dx'] / 2)):
        ax.axvspan(s0, s1, color=F.WINDOW, lw=0, zorder=0)
    ax.plot(xcell, fp[jm], color=F.SERIES[0], lw=1.2, label=T('親(足元のセル)', 'parent (footprint cells)'))
    ax.plot(xcell, c[jm], ls='none', marker='o', ms=3.2, mfc='none', mec=F.SERIES[1], mew=0.9, label=T('子', 'child'))
    F.note(ax, xcell[w['nb']] + 0.6, 0.06, T('帯', 'band'), transform=ax.get_xaxis_transform(), color=F.TEXT)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('水深 h (m)', 'depth h (m)'))
    ax.set_title(T('(a) wave、t = %d s の中央の行' % kt, '(a) wave, centre row at t = %d s' % kt))
    ax.legend(loc='upper center')
    F.grid(ax)

    # (b) wave: 出力ごとの max|子 − 親|(内部・帯)と、帯での親の max|h − h0|
    rows = []
    for k in range(int(round(w['tt'])) + 1):
        _, fpk, di, db, inner = child_vs_parent(w, 'result_wave_root', 'result_wave_child', k, w['nx'], w['nx'])
        rows.append((k, di, db, np.abs(fpk[~inner] - w['h0']).max()))
    rows = np.array(rows)
    bx.plot(rows[:, 0], rows[:, 3], color=F.SERIES[2], lw=1.2, marker='s', ms=3.5,
            label=T('帯での親の max|h − h₀|', 'parent max|h − h₀| in the band'))
    bx.plot(rows[:, 0], rows[:, 2], color=F.SERIES[1], lw=1.2, marker='o', ms=3.5,
            label=T('帯の max|子 − 親|(判定しない)', 'band max|child − parent| (not judged)'))
    bx.plot(rows[:, 0], rows[:, 1], color=F.SERIES[0], lw=1.6, marker='o', ms=3.5,
            label=T('内部の max|子 − 親|', 'interior max|child − parent|'))
    bx.set_xlabel(T('時刻 (s)', 'time (s)'))
    bx.set_ylabel(T('水深の差 (m)', 'depth difference (m)'))
    bx.set_title(T('(b) wave: 出力ごとの差(1 s ごと)', '(b) wave: differences at each output (1 s)'))
    bx.set_ylim(-0.01, 0.34)
    bx.legend(loc='upper right', fontsize=7)
    F.grid(bx)

    # (c) chichibu: 同じ量(10 分ごと)
    rows = []
    for k in range(7):
        _, fpk, di, db, inner = child_vs_parent(ch, 'result_chichibu_root', 'result_chichibu_child', k, ch['nx'], ch['ny'])
        rows.append((10 * k, di, db, fpk[~inner].max()))
    rows = np.array(rows)
    cx.plot(rows[:, 0], rows[:, 3], color=F.SERIES[2], lw=1.2, marker='s', ms=3.5,
            label=T('帯での親の最大水深', 'parent largest depth in the band'))
    cx.plot(rows[:, 0], rows[:, 2], color=F.SERIES[1], lw=1.2, marker='o', ms=3.5,
            label=T('帯の max|子 − 親|(判定しない)', 'band max|child − parent| (not judged)'))
    cx.plot(rows[:, 0], rows[:, 1], color=F.SERIES[0], lw=1.6, marker='o', ms=3.5,
            label=T('内部の max|子 − 親|', 'interior max|child − parent|'))
    cx.set_xlabel(T('時刻 (分)', 'time (min)'))
    cx.set_ylabel(T('水深 (m)', 'depth (m)'))
    cx.set_title(T('(c) chichibu: 出力ごとの差(10 分ごと)', '(c) chichibu: differences at each output (10 min)'))
    cx.legend(loc='upper left', fontsize=7)
    F.grid(cx)

    # (d) 非静水圧: nestcheck の毎ステップの max|dh|(対数)と許容差
    F.band(dx_, 1e-17, TOL_NH, label=T('許容 1e-10 以下', 'tolerance ≤ 1e-10'))
    for k, (name, lab) in enumerate((('wave_nh', T('nh(帯の φ = 親)', 'nh (band φ = parent)')),
                                     ('wave_nha', T('nha(子の活性集合)', 'nha (child active set)')),
                                     ('wave_nh0', T('nh0(静水圧の帯)', 'nh0 (hydrostatic band)')),
                                     ('wave_nhtc', T('nhtc(nh + 時間中心)', 'nhtc (nh + time centering)')))):
        st = nestcheck_steps(name)
        v = st[1:]
        dx_.semilogy(v[:, 0] * w['dt'], np.maximum(v[:, 1], 1e-17), color=F.SERIES[k], lw=1.1,
                     label='%s: %.2e m' % (lab, v[:, 1].max()))
    dx_.axhline(TOL_NH, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    dx_.set_ylim(1e-16, 1e5)
    dx_.set_yticks([1e-16, 1e-13, 1e-10, 1e-7, 1e-4, 1e-1])
    dx_.set_xlim(0, w['tt'])
    dx_.set_xlabel(T('時刻 (s)', 'time (s)'))
    dx_.set_ylabel(T('内部の max|dh| (m)', 'interior max|dh| (m)'))
    dx_.set_title(T('(d) 非静水圧: 毎ステップの差', '(d) Non-hydrostatic, every step'))
    dx_.legend(loc='upper left', fontsize=6.5)
    F.grid(dx_)

    # (e) 再開: Log の h_max(中断なし = 線、t = 4 s で再開 = 印)
    for k, who in enumerate(('root', 'child')):
        full = read_log(os.path.join(HERE, 'result_wave_s1_%s' % who, 'Log.txt'))
        rs = read_log(os.path.join(HERE, 'result_wave_rs_%s' % who, 'Log.txt'))
        ex.plot(full[:, 0], full[:, 2], color=F.SERIES[k], lw=1.2,
                label=T('%s: 中断なし' % ('親' if who == 'root' else '子'), '%s: uninterrupted' % who.replace('root', 'parent')))
        ex.plot(rs[1:, 0], rs[1:, 2], ls='none', marker='o' if k == 0 else 's', ms=5, mfc='none', mec=F.SERIES[k], mew=1.0,
                label=T('%s: 4 s で再開' % ('親' if who == 'root' else '子'), '%s: restarted at 4 s' % who.replace('root', 'parent')))
    ex.axvline(4.0, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.note(ex, 3.9, 1.07, T('t = 4 s で\n保存・再開', 'save / restart\nat t = 4 s'), ha='right', va='bottom')
    ex.set_xlim(0, w['tt'])
    ex.set_xlabel(T('時刻 (s)', 'time (s)'))
    ex.set_ylabel(T('最大水深 h_max (m)', 'largest depth h_max (m)'))
    ex.set_title(T('(e) 再開: Log の行(wave_s1)', '(e) Restart: rows of Log (wave_s1)'))
    ex.legend(loc='upper right', fontsize=7)
    F.grid(ex)

    # (f) Flather: 子の S(単独 = 線、ネスト = 印)
    single = read_log(os.path.join(HERE, 'result_wave_fl_single', 'Log.txt'))
    nest = read_log(os.path.join(HERE, 'result_wave_fl_child', 'Log.txt'))
    root = read_log(os.path.join(HERE, 'result_wave_fl_root', 'Log.txt'))
    fx.plot(single[:, 0], single[:, 1], color=F.SERIES[0], lw=1.2, label=T('単独(放射境界だけ)', 'stand-alone (radiation only)'))
    fx.plot(nest[:, 0], nest[:, 1], ls='none', marker='o', ms=5, mfc='none', mec=F.SERIES[1], mew=1.0,
            label=T('ネストの子(nest_bc = 3)', 'nested child (nest_bc = 3)'))
    fx.plot(root[:, 0], root[:, 1], color=F.SERIES[2], lw=1.0, ls=(0, (4, 2)), label=T('親(静水)', 'parent (still)'))
    d = np.max(np.abs(nest[:, 1:] - single[:, 1:])) if nest.shape == single.shape else np.nan
    F.note(fx, 0.03, 0.06, T('max |子 − 単独| = %g' % d, 'max |child − stand-alone| = %g' % d), transform=fx.transAxes,
           ha='left', va='bottom', color=F.TEXT)
    fx.set_xlim(0, w['tt'])
    fx.set_xlabel(T('時刻 (s)', 'time (s)'))
    fx.set_ylabel(T('領域平均の水深 S (m)', 'domain-mean depth S (m)'))
    fx.set_title(T('(f) flather: 子の S', '(f) flather: S of the child'))
    fx.legend(loc='center left', fontsize=7)
    F.grid(fx)
    F.save(fig, 'result.webp')


def main():
    setup()
    need = ['result_wave_root', 'result_wave_child', 'result_chichibu_root', 'result_chichibu_child',
            'result_wave_s1_root', 'result_wave_rs_root', 'result_wave_fl_child', 'result_wave_fl_single']
    if all(os.path.isdir(os.path.join(HERE, d)) for d in need) and os.path.exists(os.path.join(HERE, 'Screen_wave_nh.log')):
        result()
    else:
        print('no results; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
