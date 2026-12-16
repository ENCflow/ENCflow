#!/usr/bin/env python3
"""test/bmi_nest の図: BMI から見たネスト系の 2 つの格子と試験の手順、比べた量。

  python3 Fig.py        → figs/setup.webp(格子と手順)・figs/result.webp(比べた量)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param_root.txt・param_child.txt・nest.txt)から描く。ルートの初期水位は src/user_initial.f90 の
wave_hump(半径 15 m の円形コサイン、高さ 1 m)を同じ式で描く。帯の幅は自動の規則(移流スキーム 1 は 2、2・3 は 3。
nest_models.md §7)で決める。手順の図の数(変数 24・8、誤用 5 件)は bmi/python/test_nest.py の検査と同じ。
結果図は ./Run.sh の最後の静的ドライバ(test_encflow_bmi)のランの結果を読む: 単独ラン result_single/ と、ネストの
ルート result_root/・子 result_child/ の Log.txt と H(test_nest.py の A・B・C のランも同じ場所に書くが、静的ドライバが
後から上書きする)。H は小数 4 桁なので、ファイルで見た差の分解能は 1e-4 m(test_nest.py はメモリ上の値を
ビットで比べる)。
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


def nml(name):
    """param*.txt の「名前 = 値」(コメント行と行末の ! 以降を除く。後の代入が勝つ)。"""
    d = {}
    for ln in open(os.path.join(HERE, name), encoding='utf-8'):
        s = ln.split('!', 1)[0].strip()
        m = re.match(r'([A-Za-z_]\w*)\s*=\s*(.+)$', s)
        if m:
            d[m.group(1)] = m.group(2).strip().strip('"\'')
    return d


def conf():
    """ルートと子の格子(nest.txt の子の行: id parent param r r_t i0 j0)。"""
    p, c = nml('param_root.txt'), nml('param_child.txt')
    for ln in open(os.path.join(HERE, 'nest.txt'), encoding='utf-8'):
        q = ln.split('#', 1)[0].split()
        if len(q) >= 7 and q[1] != '0':
            i0, j0 = int(q[5]), int(q[6])
    scheme = int(c.get('f_advection_scheme', 3))
    nb = int(c.get('nest_nb', 0)) or (2 if scheme == 1 else 3)
    nx, lx = int(p['nx']), float(p['lx'])
    dt, tt = float(p['dt']), float(p['tt'])
    return dict(nx=nx, lx=lx, dx=lx / nx, h0=float(p['h0']), nxc=int(c['nx']), i0=i0, j0=j0, nb=nb,
                dt=dt, nstep=int(round(tt / dt)))


def hump(n, dx, h0):
    """wave_hump の初期水深(セル中心。領域の中心に円形コサイン)。"""
    x = (np.arange(n) + 0.5) * dx
    xx, yy = np.meshgrid(x - n * dx / 2, x - n * dx / 2)
    rr = np.hypot(xx, yy)
    return h0 + np.where(rr < HUMP_L / 2, HUMP_H * np.cos(rr / HUMP_L * 2 * np.pi) + HUMP_H, 0.0)


def box(ax, x, y, w, h, text, fc='white', ec=F.TEXT2, fs=8):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc=fc, ec=ec, lw=0.9,
                                zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=F.TEXT, zorder=4)


def setup():
    w = conf()
    fig = F.plt.figure(figsize=(11.0, 5.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.82, 1.3], wspace=0.08)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])

    # (a) BMI の座標(原点 = 南西の隅、行 0 = 南)で見た 2 つの格子
    lx, dx, nxc = w['lx'], w['dx'], w['nxc']
    ax.imshow(hump(w['nx'], dx, w['h0']), origin='lower', extent=(0, lx, 0, lx), cmap='Blues', vmin=0.6, vmax=2.1,
              interpolation='nearest')
    xc0 = (w['i0'] - 1) * dx                                   # 子の西端
    yc0 = (w['nx'] - (w['j0'] - 1) - nxc) * dx                 # 子の南端(j は北から数える)
    F.rect(ax, xc0, yc0, nxc * dx, nxc * dx, 'none', ec=F.SERIES[1], lw=1.6, zorder=4)
    nb = w['nb']
    F.rect(ax, xc0 + nb * dx, yc0 + nb * dx, (nxc - 2 * nb) * dx, (nxc - 2 * nb) * dx, 'none', ec=F.SERIES[1], lw=0.7,
           zorder=4, ls=(0, (2, 1.5)))
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color(F.WALL)
        s.set_linewidth(2.0)
    F.label(ax, lx / 2, 90, T('grid 0(ルート)%d × %d、4 辺とも壁\nsurface_water__depth' % (w['nx'], w['nx']),
                              'grid 0 (root) %d × %d, walls\nsurface_water__depth' % (w['nx'], w['nx'])),
            ha='center', va='center', linespacing=1.5)
    F.label(ax, xc0 + nxc * dx / 2, yc0 + nxc * dx + 1.5,
            T('grid 1(子)%d × %d = 親セル %d..%d\nsurface_water~grid1__depth' % (nxc, nxc, w['i0'], w['i0'] + nxc - 1),
              'grid 1 (child) %d × %d = parent cells %d..%d\nsurface_water~grid1__depth' % (nxc, nxc, w['i0'], w['i0'] + nxc - 1)),
            ha='center', va='bottom', linespacing=1.5)
    F.note(ax, xc0 + nxc * dx + 1.0, yc0 + nxc * dx - 4.5,
           T('破線の外 = 帯\n%d セル\n(%.2f m)' % (nb, nb * dx), 'outside the\ndashes = band,\n%d cells\n(%.2f m)' % (nb, nb * dx)),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    ax.plot([0], [0], marker='o', ms=6, color=F.TEXT, clip_on=False, zorder=6)
    ax.plot([xc0], [yc0], marker='o', ms=6, color=F.SERIES[1], mec='white', zorder=6)
    F.label(ax, 1.5, 3.0, T('grid 0 の原点 (0, 0)', 'origin of grid 0 (0, 0)'), ha='left', va='bottom')
    F.label(ax, xc0 + 1.0, yc0 - 1.2, T('grid 1 の原点\n(%.4f, %.4f) m' % (yc0, xc0), 'origin of grid 1\n(%.4f, %.4f) m' % (yc0, xc0)),
            ha='left', va='top')
    F.dim(ax, (0, 14), (xc0, 14), '%d Δx = %.2f m' % (w['i0'] - 1, xc0), offset=(0, 3.2), fontsize=7.5)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('y (m)(get2d の行 0 = 南端)', 'y (m) (row 0 of get2d = south edge)'))
    ax.set_title(T('(a) BMI から見た 2 つの格子(t = 0 の水深)', '(a) Two grids seen through BMI (t = 0)'))

    # (b) Run.sh の手順と、比べるもの
    bx.set_xlim(0, 10)
    bx.set_ylim(-0.15, 10.4)
    bx.axis('off')
    bx.set_title(T('(b) Run.sh の手順と、比べるもの(すべてビット一致)', '(b) Steps of Run.sh and what is compared (all bit for bit)'))
    half = w['nstep'] // 2
    rows = (
        (9.1, T('A  単独ラン\nparam_single.txt', 'A  stand-alone run\nparam_single.txt'), '#eef4fc',
         T('• t = 0 の h の足元 → hinit_child.txt(子の初期水深)\n• 最終の h = hA、Log.txt = Log A を控える',
           '• footprint of h at t = 0 → hinit_child.txt\n  (initial depth of the child)\n• keep the final h = hA and Log.txt = Log A')),
        (6.85, T('B  ネスト\nparam_root.txt\n+ nest.txt', 'B  nested run\nparam_root.txt\n+ nest.txt'), '#eef4fc',
         T('• 格子: grids = [0, 1]、形・刻み・原点\n• 変数表: 出力 24・入力 8(~grid1 の名前)、var_grid\n'
           '• 誤用 5 件(ない格子・ない名前の get、大きさ違い・負の水深の set)→ 例外\n'
           '• 毎ステップ(%d 回): 子の内部の h・速さ = ルートの足元\n• 最後: ルートの h = hA、Log.txt = Log A' % w['nstep'],
           '• grids = [0, 1]; shape, spacing, origin\n• 24 outputs, 8 inputs (names with ~grid1), var_grid\n'
           '• 5 misuses (get of a missing grid or name; set of a wrong\n  size or a negative depth) → exception\n'
           '• every step (%d): child interior h, speed = root footprint\n• end: root h = hA, Log.txt = Log A' % w['nstep'])),
        (4.6, T('C  ネストを\n再 initialize し\n%d ステップ目に同値 set' % half,
                 'C  nested run\nre-initialized, same-\nvalue set at step %d' % half), '#eef4fc',
         T('• t = %.1f s で子の h とルートの z を get し、そのまま set\n• 最後: ルートの h = hA、Log.txt = Log A' % (half * w['dt']),
           '• at t = %.1f s get the child h and the root z,\n  set them back unchanged\n• end: root h = hA, Log.txt = Log A' % (half * w['dt']))),
        (2.55, T('静的ドライバ\ntest_encflow_bmi', 'static driver\ntest_encflow_bmi'), 'white',
         T('• param_single.txt と param_root.txt を BMI で完走\n• ルートの Log.txt = 単独の Log.txt(cmp)',
           '• run param_single.txt and param_root.txt through BMI\n• root Log.txt = stand-alone Log.txt (cmp)')),
        (0.75, T('bmi-tester\ncheck_bmi.sh', 'bmi-tester\ncheck_bmi.sh'), 'white',
         T('• CSDMS の適合性テストをネスト系に(入っていなければ飛ばす)',
           '• CSDMS conformance test on the nested system\n  (skipped if not installed)')),
    )
    bh = 1.2
    for k, (y, name, fc, what) in enumerate(rows):
        box(bx, 0.1, y - bh / 2, 2.9, bh, name, fc=fc, fs=7.5)
        F.note(bx, 3.3, y, what, ha='left', va='center', color=F.TEXT, fontsize=7.5)
        if k + 1 < len(rows):
            F.arrow(bx, (1.55, y - bh / 2), (1.55, rows[k + 1][0] + bh / 2), color=F.TEXT2, lw=1.0)
    F.note(bx, 0.1, 10.25, T('python3 test_nest.py(1 プロセスで A → B → C)', 'python3 test_nest.py (A → B → C in one process)'),
           ha='left', va='center', color=F.TEXT2, fontsize=7.5)
    F.save(fig, 'setup.webp')


def read_log(path):
    """Log.txt の行: 時刻 (s)、S (m)、Cn_max、h_max (m)。"""
    rows = []
    for ln in open(path):
        p = ln.split()
        if len(p) < 9 or ':' not in p[0]:
            continue
        hh, mm, ss = p[0].split(':')
        rows.append([int(hh) * 3600 + int(mm) * 60 + float(ss), float(p[2]), float(p[5]), float(p[6])])
    return np.array(rows)


def grid_file(path, n):
    return np.array(open(path).read().split(), float).reshape(n, n)


def nfiles(d):
    return len([f for f in os.listdir(os.path.join(HERE, d)) if re.match(r'H\d{4}\.txt$', f) and int(f[1:5]) < 9998])


def same_files():
    """result_root/ と result_single/ で名前の同じファイルのバイト比較: (同じ数, 比べた数)。"""
    a, b = os.path.join(HERE, 'result_root'), os.path.join(HERE, 'result_single')
    names = sorted(set(os.listdir(a)) & set(os.listdir(b)))
    same = sum(open(os.path.join(a, f), 'rb').read() == open(os.path.join(b, f), 'rb').read() for f in names)
    return same, len(names)


def result():
    w = conf()
    n, nc, i0, j0, nb = w['nx'], w['nxc'], w['i0'], w['j0'], w['nb']
    inner = np.zeros((nc, nc), bool)
    inner[nb:-nb, nb:-nb] = True
    ts, d_in, d_band, d_rs = [], [], [], []
    for k in range(nfiles('result_child')):
        r = grid_file(os.path.join(HERE, 'result_root', 'H%04d.txt' % k), n)
        s = grid_file(os.path.join(HERE, 'result_single', 'H%04d.txt' % k), n)
        c = grid_file(os.path.join(HERE, 'result_child', 'H%04d.txt' % k), nc)
        d = np.abs(c - r[j0 - 1:j0 - 1 + nc, i0 - 1:i0 - 1 + nc])
        ts.append(k)
        d_in.append(d[inner].max())
        d_band.append(d[~inner].max())
        d_rs.append(np.abs(r - s).max())
        if k == 0 or d[~inner].max() > dmax[0]:
            dmax = (d[~inner].max(), k, d)

    fig = F.plt.figure(figsize=(11.0, 4.1))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 0.9, 1.0], wspace=0.5)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])
    cx = fig.add_subplot(gs[0, 2])

    # (a) Log.txt の h_max(表示の間隔 0.5 s の中の最大)
    ls_ = read_log(os.path.join(HERE, 'result_single', 'Log.txt'))
    lr = read_log(os.path.join(HERE, 'result_root', 'Log.txt'))
    lc = read_log(os.path.join(HERE, 'result_child', 'Log.txt'))
    ax.plot(ls_[:, 0], ls_[:, 3], color=F.SERIES[0], lw=1.2, label=T('単独ラン', 'stand-alone run'))
    ax.plot(lr[:, 0], lr[:, 3], ls='none', marker='o', ms=5.5, mfc='none', mec=F.SERIES[1], mew=1.0,
            label=T('ネストのルート(grid 0)', 'nested root (grid 0)'))
    ax.plot(lc[:, 0], lc[:, 3], ls='none', marker='s', ms=4, color=F.SERIES[2],
            label=T('ネストの子(grid 1、帯を含む)', 'nested child (grid 1, band included)'))
    F.grid(ax)
    ax.set_xlabel(T('時刻 (s)', 'time (s)'))
    ax.set_ylabel(T('h_max (m)(0.5 s ごとの区間の最大)', 'h_max (m) (maximum over each 0.5 s)'))
    ax.set_ylim(0.9, 2.15)
    ax.legend(loc='lower left', fontsize=7.5, frameon=False)
    ax.set_title(T('(a) Log.txt の h_max', '(a) h_max in Log.txt'))

    # (b) 帯の差が最大の出力の |子 − ルートの足元|。その最大のセルを含む隅を拡大
    dm, km, d = dmax
    jm, im_ = np.unravel_index(np.where(inner, -1.0, d).argmax(), d.shape)
    nz = 16
    i_lo = 0 if im_ < nc / 2 else nc - nz
    j_lo = 0 if jm < nc / 2 else nc - nz
    sub = d[j_lo:j_lo + nz, i_lo:i_lo + nz]
    cmap = F.plt.get_cmap('Oranges').copy()
    cmap.set_under('white')
    ext = (i_lo + 0.5, i_lo + nz + 0.5, j_lo + nz + 0.5, j_lo + 0.5)
    im = bx.imshow(sub, cmap=cmap, vmin=1e-5, vmax=max(dm, 1e-4), extent=ext, interpolation='nearest')
    for k in range(nz + 1):
        bx.axvline(i_lo + 0.5 + k, color=F.GRID, lw=0.4)
        bx.axhline(j_lo + 0.5 + k, color=F.GRID, lw=0.4)
    xb = nb + 0.5 if i_lo == 0 else nc - nb + 0.5
    yb = nb + 0.5 if j_lo == 0 else nc - nb + 0.5
    bx.axvline(xb, color=F.TEXT, lw=0.9, ls=(0, (3, 2)))
    bx.axhline(yb, color=F.TEXT, lw=0.9, ls=(0, (3, 2)))
    cb = fig.colorbar(im, ax=bx, shrink=0.8, pad=0.04)
    cb.set_label(T('差 (m)', 'difference (m)'))
    cb.ax.tick_params(labelsize=7.5)
    F.label(bx, i_lo + nz / 2 + (1.5 if i_lo == 0 else -1.5), j_lo + nz / 2 + (1.5 if j_lo == 0 else -1.5),
            T('内部\n差 0(白)', 'interior\ndifference 0\n(white)'), ha='center', va='center')
    F.note(bx, xb + (0.3 if i_lo == 0 else -0.3), j_lo + nz - 0.2, T('破線の外 = 帯', 'band outside\nthe dashes'),
           ha='left' if i_lo == 0 else 'right', va='bottom', color=F.TEXT, fontsize=7)
    bx.set_xlim(ext[0], ext[1])
    bx.set_ylim(ext[2], ext[3])
    bx.set_xlabel(T('子のセル i', 'child cell i'))
    bx.set_ylabel(T('子のセル j(南へ)', 'child cell j (south)'))
    corner = T(('北' if j_lo == 0 else '南') + ('西' if i_lo == 0 else '東'),
               ('N' if j_lo == 0 else 'S') + ('W' if i_lo == 0 else 'E'))
    bx.set_title(T('(b) |子 − ルートの足元|\n%sの隅(t = %d s)' % (corner, km),
                   '(b) |child − root|,\n%s corner, t = %d s' % (corner, km)))

    # (c) 出力ごとの差の最大
    cx.plot(ts, d_band, color=F.SERIES[0], lw=1.2, marker='o', ms=4, label=T('子の帯 vs ルートの足元', 'child band vs root footprint'))
    cx.plot(ts, d_in, ls='none', marker='s', ms=5.5, mfc='none', mec=F.SERIES[1], mew=1.0,
            label=T('子の内部 vs ルートの足元', 'child interior vs root footprint'))
    cx.plot(ts, d_rs, ls='none', marker='x', ms=6, color=F.SERIES[2], mew=1.2,
            label=T('ルート vs 単独(全セル)', 'root vs stand-alone (all cells)'))
    F.grid(cx)
    cx.set_xlabel(T('時刻 (s)', 'time (s)'))
    cx.set_ylabel(T('水深の差の最大 (m)', 'largest depth difference (m)'))
    cx.set_ylim(-0.01, 0.3)
    cx.legend(loc='upper right', fontsize=7.5, frameon=False)
    F.note(cx, 2.2, 0.03, T('H は小数 4 桁(分解能 1e-4 m)', 'H has 4 decimals (resolution 1e-4 m)'),
           ha='left', va='bottom', fontsize=7)
    cx.set_title(T('(c) 出力ごとの差の最大(H)', '(c) Largest difference per output (H)'))
    F.save(fig, 'result.webp')
    same, ncmp = same_files()
    print(T('ルートと単独の同名ファイル: %d 個中 %d 個がバイト一致' % (ncmp, same),
            'root vs stand-alone, files of the same name: %d of %d byte-identical' % (same, ncmp)))
    print(T('子の内部 vs ルートの足元(H): 差の最大 %.4f m、帯: 最大 %.4f m(t = %d s)' % (max(d_in), dm, km),
            'child interior vs root footprint (H): largest difference %.4f m; band: %.4f m (t = %d s)' % (max(d_in), dm, km)))


def main():
    setup()
    need = [os.path.join(HERE, d, 'Log.txt') for d in ('result_single', 'result_root', 'result_child')]
    if all(os.path.exists(p) for p in need):
        result()
    else:
        print('result_single/・result_root/・result_child/ がないので結果図を描かない(先に ./Run.sh)')


if __name__ == '__main__':
    main()
