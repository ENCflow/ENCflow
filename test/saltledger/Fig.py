#!/usr/bin/env python3
"""test/saltledger の図: 淡塩2層の塩水の台帳 salt.csv と、構造物による塩水層の転送(13 ケース)。

  python3 Fig.py        → figs/setup.webp(13 ケースの配置)・figs/result.webp(台帳の閉合と、海・蒸発・構造物の経路)・
                          figs/result_exch.webp(地表と地下の受け渡し・井戸・家屋の空隙率と河道幅のセルの底の塩水の流れ)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param_<ケース>.txt の値と data_saltledger/ の入力から描く。結果図は ./Run.sh の結果 result_<ケース>/ の
台帳 salt.csv と分布(H・Hss・Hg・Hgs・A の .bil。float32)を読み、判定の値は Check_saltledger.py と同じ式で計算する。
"""
import os
import re
import sys

import numpy as np

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, ListedColormap  # noqa: E402

os.chdir(HERE)

SALT = F.FLOW              # 塩水(地表・地下・海)
FRESH = F.WATER            # 淡水
SOIL = F.GROUND            # 水のない土層
BELOW = F.HIGH             # 帯水層の底より下(不透水)・乾いた高い地盤
HOUSE = '#8a8780'          # 家屋
CASES = ('sea', 'sea2d', 'evap', 'pump0', 'pump1', 'pump2', 'xfer', 'exin', 'exingv', 'lockgv', 'lockwf', 'exout',
         'gwsea')
TOL = 2.0e-6               # 台帳の閉合と、経路ごとの値の相対の許容(Check_saltledger.py の TOL)


def param(name, case):
    """param_<case>.txt の name = 値 の値(注釈を除いた文字列)。<ケース>_f0(以前の形)は元のケースの値。"""
    with open(os.path.join(HERE, 'param_%s.txt' % case.split('_f0')[0]), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*' + re.escape(name) + r'\s*=\s*([^!]*)', line)
            if m:
                return m.group(1).strip().strip("'\"")
    raise KeyError(name)


def num(name, case):
    return float(param(name, case))


def data(name):
    return np.loadtxt(os.path.join(HERE, 'data_saltledger', name))


def dims(case):
    return int(num('nx', case)), int(num('ny', case)), num('dx', case)


def bil(case, name):
    """result_<case>/name(float32 のラスタ)を (行, 列) の配列に。行 0 が北端、列 0 が西端。"""
    nx, ny, _ = dims(case)
    return np.fromfile(os.path.join(HERE, 'result_' + case, name), dtype='<f4').reshape(ny, nx).astype(float)


def ledger(case):
    return np.genfromtxt(os.path.join(HERE, 'result_' + case, 'salt.csv'), delimiter=',', names=True)


def sci(v, nd):
    """1.5e-05 → 1.5e-5 の形の指数表記。"""
    m, e = ('%.*e' % (nd, v)).split('e')
    return '%se%d' % (m, int(e))


def tide(case):
    """tival の (分, m) の列。"""
    pts = []
    k = 1
    while True:
        try:
            t, v = param('tival(1:2,%d)' % k, case).split(',')
        except KeyError:
            return np.array(pts)
        pts.append((float(t), float(v)))
        k += 1


# --- 判定の値(Check_saltledger.py と同じ式) ---
def closure(case):
    """台帳の閉合の残差の最大(地表・地下)を、最大の項 S で割った値。"""
    L = ledger(case)
    v0 = L[0]
    s = max(1e-30, *[L[k].max() for k in ('vol_surf_m3', 'vol_gw_m3', 'in_sea_m3', 'in_sea_gw_m3', 'infil_m3',
                                           'seep_m3')])
    rs = L['vol_surf_m3'] - (v0['vol_surf_m3'] + L['in_sea_m3'] - L['out_sea_m3'] + L['in_edge_m3'] - L['out_edge_m3']
                             - L['out_stage_m3'] - L['infil_m3'] + L['seep_m3'] - L['out_struct_m3'] - L['lost_surf_m3'])
    rg = L['vol_gw_m3'] - (v0['vol_gw_m3'] + L['infil_m3'] - L['seep_m3'] + L['gvadj_m3'] + L['in_sea_gw_m3']
                           - L['out_sea_gw_m3'] - L['out_pump_m3'] - L['lost_gw_m3'])
    return np.abs(rs).max() / s, np.abs(rg).max() / s


def spread(case, axis, k):
    """底の塩水の流れのケースの、広がった側の塩水の割合(600 s の分布)と、静止したときの割合(重みの比)。"""
    w = bil(case, 'A0000.bil')
    s = bil(case, 'Hss0001.bil')
    side = (np.s_[:, k - 1:] if axis == 'x' else np.s_[:k, :])
    wet = w * (bil(case, 'H0001.bil') > 0)       # 静止したときに塩水が広がるのは、水のあるセルだけ(lockwf の堤内地は乾いている)
    return (s[side] * w[side]).sum() / (s * w).sum(), wet[side].sum() / wet.sum(), w


def water_line(ax, x0, x1, z):
    ax.plot([x0, x1], [z, z], color=F.WATER_LINE, lw=1.2, zorder=5)


def walls(ax, x0, x1, y0, y1):
    for x in (x0, x1):
        ax.plot([x, x], [y0, y1], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=6)


def tank(ax, x0, x1, h, hs, zb=0.0, base=0.25):
    """閉じた箱の断面: 地盤、底の塩水 hs、上の淡水、水面。"""
    F.rect(ax, x0, zb - base, x1 - x0, base, SOIL)
    F.rect(ax, x0, zb, x1 - x0, hs, SALT, zorder=2)
    F.rect(ax, x0, zb + hs, x1 - x0, h - hs, FRESH, zorder=2)
    water_line(ax, x0, x1, zb + h)
    ax.plot([x0, x1], [zb, zb], color=F.GROUND_LINE, lw=0.9, zorder=4)


def plain(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def setup():
    fig = F.plt.figure(figsize=(11.0, 13.0))
    rows = fig.add_gridspec(4, 1, height_ratios=[1.0, 1.0, 1.15, 1.0], hspace=0.42)
    r1 = rows[0].subgridspec(1, 3, width_ratios=[1.9, 1.0, 1.25], wspace=0.28)
    r2 = rows[1].subgridspec(1, 3, width_ratios=[0.85, 1.05, 1.7], wspace=0.25)
    r3 = rows[2].subgridspec(1, 3, width_ratios=[1.2, 1.55, 0.75], wspace=0.22)
    r4 = rows[3].subgridspec(1, 2, width_ratios=[1.45, 1.0], wspace=0.18)
    a, b, c = (fig.add_subplot(r1[k]) for k in range(3))
    d, e, f = (fig.add_subplot(r2[k]) for k in range(3))
    g, h, i = (fig.add_subplot(r3[k]) for k in range(3))
    j, k_ = (fig.add_subplot(r4[k]) for k in range(2))

    # (a) sea・sea2d の東西断面
    nx, ny, dx = dims('sea')
    lx = nx * dx
    z0 = num('z0', 'sea')
    tv = tide('sea')
    hi, lo = tv[:, 1].max(), tv[-1, 1]
    zp = data('z_sea2d.txt')
    F.rect(a, dx, -0.3, lx - dx, z0 + 0.3, SOIL)
    a.plot([dx, lx], [z0, z0], color=F.GROUND_LINE, lw=0.9, zorder=4)
    xs, zs = F.steps(np.arange(nx) * dx + dx / 2, zp[ny // 2])
    keep = xs >= dx
    a.plot(xs[keep], zs[keep], color=F.GROUND_LINE, lw=0.9, ls=(0, (2, 1.5)), zorder=4)
    F.rect(a, 0, -0.3, dx, hi + 0.3, SALT, zorder=2, hatch='////', ec='white', lw=0)
    for zt, ls, txt in ((hi, '-', T('潮位 %.1f m(%d〜%d 分)' % (hi, tv[1, 0], tv[2, 0]),
                                    'tide %.1f m (%d–%d min)' % (hi, tv[1, 0], tv[2, 0]))),
                        (lo, '--', T('潮位 %.1f m(%d 分〜)' % (lo, tv[3, 0]), 'tide %.1f m (from %d min)' % (lo, tv[3, 0])))):
        a.plot([0, lx], [zt, zt], color=F.WATER_LINE, lw=1.1, ls=ls, zorder=5)
        F.label(a, lx - 2, zt + 0.05, txt, ha='right', va='bottom')
    F.arrow(a, (dx + 4, 1.72), (dx + 40, 1.72), color=F.FLOW, lw=1.4)
    F.arrow(a, (dx + 40, 1.18), (dx + 4, 1.18), color=F.FLOW, lw=1.4)
    F.label(a, dx + 44, 1.72, T('海から入る(in_sea)', 'in from the sea (in_sea)'), ha='left', va='center')
    F.label(a, dx + 44, 1.18, T('海へ戻る(out_sea)', 'back to the sea (out_sea)'), ha='left', va='center')
    F.label(a, dx / 2, 0.45, T('海', 'sea'), ha='center', va='center', color='white', bbox=dict(fc=SALT, ec='none', pad=0.5))
    F.note(a, lx / 2 + 10, z0 - 0.12, T('陸 z = %.0f m(sea)\n点線: sea2d の中ほどの行(0.8〜1.2 m の凹凸)' % z0,
                                      'land z = %.0f m (sea)\ndotted: a middle row of sea2d (0.8–1.2 m bumps)' % z0),
           ha='center', va='top', fontsize=7.5)
    F.dim(a, (dx, -0.62), (lx, -0.62), T('陸 %d 列 × %.0f m(sea %d 行、sea2d %d 行)' % (nx - 1, dx, ny, dims('sea2d')[1]),
                                         'land %d columns × %.0f m (sea %d rows, sea2d %d rows)' % (nx - 1, dx, ny,
                                                                                                 dims('sea2d')[1])))
    a.set_xlim(-4, lx + 4)
    a.set_ylim(-0.85, hi + 0.42)
    a.set_xlabel('x (m)')
    a.set_ylabel('z (m)')
    a.set_title(T('(a) sea・sea2d: 東西断面(陸は乾いた状態から)', '(a) sea, sea2d: west–east section (land starts dry)'))

    # (b) 潮位の時系列と、判定する分布の時刻
    b.plot(tv[:, 0], tv[:, 1], color=F.WATER_LINE, lw=1.4)
    dtf = num('dt_file', 'sea') / 60.0
    for n, txt in ((1, T('分布 1\n(sea・sea2d)', 'frame 1\n(sea, sea2d)')), (3, T('分布 3\n(sea2d)', 'frame 3\n(sea2d)'))):
        b.axvline(n * dtf, color=F.TEXT2, lw=0.9, ls=(0, (3, 2)))
        F.label(b, n * dtf - 0.6, 0.15, txt, ha='right' if n == 3 else 'left', va='bottom', fontsize=7.5)
    b.set_xlim(0, tv[-1, 0])
    b.set_ylim(0, hi + 0.35)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('潮位 (m)', 'tide level (m)'))
    F.grid(b)
    b.set_title(T('(b) 潮位(%.0f 分)' % tv[-1, 0], '(b) tide (%.0f min)' % tv[-1, 0]))
    b.axvline(1 * dtf + 0.6, color='none')

    # (c) sea2d の地盤高の平面
    nx2, ny2, dx2 = dims('sea2d')
    cm = LinearSegmentedColormap.from_list('z', ['#f6f3ec', '#7c7465'])
    zz = np.ma.masked_where(data('sw_sea2d.txt') > 0, zp)
    im = c.imshow(zz, cmap=cm, vmin=0.8, vmax=1.2, extent=(0, nx2 * dx2, 0, ny2 * dx2), origin='upper',
                  interpolation='nearest')
    F.rect(c, 0, 0, dx2, ny2 * dx2, SALT, zorder=3)
    c.set_aspect('equal')
    c.set_xlabel('x (m)')
    c.set_ylabel('y (m)')
    cb = fig.colorbar(im, ax=c, shrink=0.78, pad=0.03)
    cb.set_label(T('地盤高 (m)', 'ground (m)'))
    cb.outline.set_visible(False)
    F.label(c, dx2 / 2, ny2 * dx2 / 2, T('海', 'sea'), ha='center', va='center', color='white', fontsize=7,
            bbox=dict(fc=SALT, ec='none', pad=0.3))
    c.set_title(T('(c) sea2d: 地盤高', '(c) sea2d: ground'))

    # (d) evap: 全層が塩水の静水の蒸発
    nx, ny, dx = dims('evap')
    lx = nx * dx
    h0 = num('h0', 'evap')
    ev = num('evap0', 'evap') / 1000.0 / 24.0              # m/h
    tt = 2.0                                                # h(tt_c = "2h")
    tank(d, 0, lx, h0, num('salt_hss0', 'evap'))
    d.plot([0, lx], [h0 - ev * tt] * 2, color=F.THEORY, ls='--', lw=1.1, zorder=6)
    F.label(d, lx / 2, h0 - ev * tt - 0.03, T('2 時間後の水面 %.1f m' % (h0 - ev * tt), 'surface after 2 h: %.1f m' % (h0 - ev * tt)),
            ha='center', va='top')
    F.arrow(d, (lx / 2, h0 + 0.02), (lx / 2, h0 + 0.2), color=F.FLOW, lw=1.4)
    F.label(d, lx / 2, h0 + 0.22, T('蒸発 %.1f m/h' % ev, 'evaporation %.1f m/h' % ev), ha='center', va='bottom')
    F.label(d, lx / 2, 0.12, T('全層が塩水 %.1f m' % h0, 'all salt, %.1f m' % h0), ha='center', va='center', color='white',
            bbox=dict(fc=SALT, ec='none', pad=0.4))
    walls(d, 0, lx, -0.25, 0.8)
    d.set_xlim(-6, lx + 6)
    d.set_ylim(-0.3, 0.98)
    d.set_xlabel('x (m)')
    d.set_ylabel('z (m)')
    d.set_title(T('(d) evap(%d × %d セル)' % (nx, ny), '(d) evap (%d × %d cells)' % (nx, ny)))

    # (e) pump0〜2: 全セルから域外へ汲む
    nx, ny, dx = dims('pump0')
    lx = nx * dx
    h0, hs0 = num('h0', 'pump0'), num('salt_hss0', 'pump0')
    q, tt = num('pump_q0(1)', 'pump0'), num('tt', 'pump0')
    hend = h0 - q * tt / (nx * ny * dx * dx)
    tank(e, 0, lx, h0, hs0)
    e.plot([0, lx], [hend] * 2, color=F.THEORY, ls='--', lw=1.1, zorder=6)
    F.label(e, lx + 1, hend, T('%.0f s 後\n%.1f m' % (tt, hend), '%.1f m\nafter %.0f s' % (hend, tt)), ha='left', va='center',
            fontsize=7.5)
    F.label(e, lx / 2, hs0 / 2 - 0.04, T('塩水 %.1f m' % hs0, 'salt %.1f m' % hs0), ha='center', va='center', color='white',
            bbox=dict(fc=SALT, ec='none', pad=0.4))
    e.annotate('', xy=(lx + 9, 1.2), xytext=(lx * 0.65, 0.62),
               arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.4, connectionstyle='arc3,rad=-0.3', mutation_scale=11))
    F.label(e, lx + 9, 1.24, T('域外へ\n%.1f m³/s' % q, 'out of domain\n%.1f m³/s' % q), ha='center', va='bottom',
            fontsize=7.5)
    walls(e, 0, lx, -0.25, 1.15)
    F.note(e, -3, -0.33, T('取水 = 全 %d セル(%d × %d)\nf_salt_struct = 0 運ばない・\n1 底から先・2 混合比' % (nx * ny, nx, ny),
                            'intake = all %d cells (%d × %d)\nf_salt_struct = 0 none,\n1 bottom first, 2 mixing ratio'
                            % (nx * ny, nx, ny)), ha='left', va='top', fontsize=7.5)
    e.set_xlim(-4, lx + 18)
    e.set_ylim(-1.05, 1.75)
    e.set_xlabel('x (m)')
    e.set_title(T('(e) pump0・pump1・pump2', '(e) pump0, pump1, pump2'))

    # (f) xfer: 尾根で仕切った 2 つの池
    nx, ny, dx = dims('xfer')
    zr = data('z_two.txt')[0]
    hr = data('h_two.txt')[0]
    sr = data('hss_two.txt')[0]
    cap = 1.55
    for n in range(nx):
        x0 = n * dx
        zt = min(zr[n], cap)
        F.rect(f, x0, -0.25, dx, zt + 0.25, BELOW if zr[n] > 1 else SOIL)
        if hr[n] > 0:
            F.rect(f, x0, zr[n], dx, sr[n], SALT, zorder=2)
            F.rect(f, x0, zr[n] + sr[n], dx, hr[n] - sr[n], FRESH, zorder=2)
            water_line(f, x0, x0 + dx, zr[n] + hr[n])
    ir = int(np.argmax(zr))
    f.plot([ir * dx, ir * dx + dx], [cap, cap], color=F.GROUND_LINE, lw=0.9, ls=(0, (2, 1.5)), zorder=4)
    F.label(f, ir * dx + dx / 2, cap - 0.05, T('尾根\nz = %.0f m' % zr[ir], 'ridge\nz = %.0f m' % zr[ir]), ha='center',
            va='top', fontsize=7.5)
    q, tt = num('pump_q0(1)', 'xfer'), num('tt', 'xfer')
    dh = q * tt / (4 * ny * dx * dx)
    f.annotate('', xy=(7.5 * dx, 0.62), xytext=(2 * dx, 0.62),
               arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.5, connectionstyle='arc3,rad=-0.55', mutation_scale=11))
    F.label(f, 4.5 * dx, 1.72, T('ポンプ %.1f m³/s × %.0f s = 水深 %.1f m 分(f_salt_struct = 1)' % (q, tt, dh),
                                 'pump %.1f m³/s × %.0f s = %.1f m of depth (f_salt_struct = 1)' % (q, tt, dh)),
            ha='center', va='bottom', fontsize=7.5)
    F.label(f, 2 * dx, 0.15, T('塩水 %.1f m' % sr[0], 'salt %.1f m' % sr[0]), ha='center', va='center', color='white',
            bbox=dict(fc=SALT, ec='none', pad=0.4))
    F.label(f, 7.5 * dx, hr[-1] / 2 + 0.08, T('淡水 %.1f m' % hr[-1], 'fresh %.1f m' % hr[-1]), ha='center', va='bottom',
            bbox=dict(fc=FRESH, ec='none', pad=0.4))
    F.dim(f, (0, -0.42), (4 * dx, -0.42), T('西の池 列 1〜4', 'west pond, columns 1–4'))
    F.dim(f, (5 * dx, -0.42), (nx * dx, -0.42), T('東の池 列 6〜9', 'east pond, columns 6–9'))
    walls(f, 0, nx * dx, -0.25, 1.2)
    f.set_xlim(-3, nx * dx + 3)
    f.set_ylim(-0.6, 2.05)
    f.set_xlabel('x (m)')
    f.set_title(T('(f) xfer: 域内の転送(%d × %d セル)' % (nx, ny), '(f) xfer: transfer inside the domain (%d × %d cells)'
                  % (nx, ny)))

    # (g) exin・exingv: 空の帯水層への浸透
    h0, hs0 = num('h0', 'exin'), num('salt_hss0', 'exin')
    sd, sy = num('sd0', 'exin'), num('sy0', 'exin')
    gv = data('gv_exingv.txt').mean()
    for x0, ttl, house in ((0.0, 'exin', False), (2.1, T('exingv(空隙率 %.1f)' % gv, 'exingv (porosity %.1f)' % gv), True)):
        F.rect(g, x0, -sd, 1.0, sd, SOIL)
        F.rect(g, x0, 0, 1.0, hs0, SALT, zorder=2)
        F.rect(g, x0, hs0, 1.0, h0 - hs0, FRESH, zorder=2)
        water_line(g, x0, x0 + 1, h0)
        g.plot([x0, x0 + 1], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=4)
        if house:
            F.rect(g, x0 + 1.0 - (1 - gv), 0, 1 - gv, h0 + 0.18, HOUSE, zorder=3)
        g.text(x0 + 0.5, h0 + 0.24, ttl, ha='center', va='bottom', fontsize=8.5, color=F.TEXT)
        F.label(g, x0 + 0.42 if house else x0 + 0.5, hs0 / 2, T('塩水 %.1f' % hs0, 'salt %.1f' % hs0), ha='center', va='center',
                color='white', bbox=dict(fc=SALT, ec='none', pad=0.3))
        F.label(g, x0 + 0.5, -sd / 2, T('空の土層\n%.1f m\n(容量 %.1f)' % (sd, sd * sy), 'empty soil\n%.1f m\n(cap. %.1f)'
                                         % (sd, sd * sy)), ha='center', va='center', bbox=dict(fc=SOIL, ec='none', pad=0.3),
                fontsize=7.5)
    g.text(3.1 - (1 - gv) / 2, (h0 + hs0) / 2 + 0.05, T('家屋', 'houses'), ha='center', va='center', rotation=90, fontsize=7,
           color='white', zorder=11)
    F.note(g, 1.55, -0.55, T('浸透は\n底の塩水\nから先', 'salt at\nthe bed\ninfiltrates\nfirst'), ha='center', va='center',
           fontsize=7.5)
    g.set_xlim(-0.15, 3.25)
    g.set_ylim(-sd - 0.1, h0 + 0.5)
    g.set_xticks([])
    g.spines['bottom'].set_visible(False)
    g.set_ylabel(T('標高 (m)', 'elevation (m)'))
    nx, ny, dx = dims('exin')
    g.set_title(T('(g) exin・exingv(%d × %d セル)' % (nx, ny), '(g) exin, exingv (%d × %d cells)' % (nx, ny)))

    # (h) lockgv: 家屋の空隙率が混ざる平らな箱
    nx, ny, dx = dims('lockgv')
    gvl = data('gv_lock.txt')
    hss0 = data('hss_lock.txt')
    levels = sorted(set(np.round(gvl.ravel(), 2)))
    cmg = ListedColormap(['#9a958c', '#cfcac0', '#f7f5f0'][:len(levels)])
    h.imshow(gvl, cmap=cmg, vmin=min(levels) - 0.15, vmax=max(levels) + 0.15, extent=(0, nx * dx, 0, ny * dx), origin='upper',
             interpolation='nearest')
    nw = int((hss0[0] > 0).sum())
    F.rect(h, 0, 0, nw * dx, ny * dx, SALT, zorder=2, alpha=0.35)
    F.cellgrid(h, 0, nx * dx, 0, ny * dx, dx=dx, dy=dx, color='white', lw=0.4)
    h.plot([0, nx * dx, nx * dx, 0, 0], [0, 0, ny * dx, ny * dx, 0], color=F.WALL, lw=2.0, zorder=6)
    h.plot([nw * dx] * 2, [-6, ny * dx + 6], color=F.TEXT, lw=1.0, ls=(0, (3, 2)), zorder=7)
    F.label(h, nw * dx / 2, ny * dx / 2, T('底に塩水層 %.1f m' % hss0.max(), 'salt layer %.1f m\nat the bed' % hss0.max()),
            ha='center', va='center')
    F.label(h, (nw + nx) * dx / 2, ny * dx / 2, T('塩水なし', 'no salt'), ha='center', va='center')
    F.note(h, nw * dx + 1, ny * dx + 3, T('判定: 東(列 %d〜%d)へ全体の %.1f 以上' % (nw + 1, nx, 0.2),
                                        'check: east ≥ %.1f of total' % 0.2),
           ha='left', va='bottom', fontsize=7.5)
    h.legend(handles=[Patch(fc=cmg(n), ec=F.TEXT2, lw=0.4, label=T('空隙率 %.1f' % v, 'porosity %.1f' % v))
                      for n, v in enumerate(levels)], loc='upper center', bbox_to_anchor=(0.5, -0.02), ncol=3, fontsize=7.5)
    h.set_xlim(-2, nx * dx + 2)
    h.set_ylim(-4, ny * dx + 14)
    h.set_aspect('equal')
    h.axis('off')
    h.set_title(T('(h) lockgv: 平面(水深 %.0f m の静水、Δx = %.0f m)' % (num('h0', 'lockgv'), dx),
                  '(h) lockgv: plan (still water %.0f m deep, Δx = %.0f m)' % (num('h0', 'lockgv'), dx)))

    # (i) lockwf: 幅の違う 1 本の河道
    nx, ny, dx = dims('lockwf')
    wd = data('width_lockwf.txt')
    hs = data('hss_lockwf.txt')
    F.rect(i, 0, 0, nx * dx, ny * dx, BELOW)
    ic = int(np.argmax(wd.max(axis=0)))
    for jj in range(ny):
        yb = (ny - 1 - jj) * dx
        w = wd[jj, ic]
        F.rect(i, ic * dx, yb, dx, dx, '#e9e5dc', zorder=1.5)
        F.rect(i, ic * dx + (dx - w) / 2, yb, w, dx, SALT if hs[jj, ic] > 0 else FRESH, zorder=2)
    F.cellgrid(i, 0, nx * dx, 0, ny * dx, dx=dx, dy=dx, color='white', lw=0.4)
    i.plot([0, nx * dx, nx * dx, 0, 0], [0, 0, ny * dx, ny * dx, 0], color=F.WALL, lw=2.0, zorder=6)
    ys = ny * dx / 2
    i.plot([-6, nx * dx + 6], [ys, ys], color=F.TEXT, lw=1.0, ls=(0, (3, 2)), zorder=7)
    for jj in (ny - 3, ny - 2, ny - 1):
        yb = (ny - 1 - jj) * dx
        F.label(i, (ic + 1) * dx + 1.5, yb + dx / 2, 'W = %.0f m' % wd[jj, ic], ha='left', va='center', fontsize=7)
    F.label(i, ic * dx / 2, ys + 40, T('北\n淡水', 'north\nfresh'), ha='center', va='center', fontsize=7.5)
    F.label(i, ic * dx / 2, ys - 40, T('南\n底に\n塩水\n%.1f m' % hs.max(), 'south\nsalt\n%.1f m\nat bed' % hs.max()),
            ha='center', va='center', fontsize=7.5)
    F.note(i, nx * dx / 2, ny * dx + 3, T('判定: 北へ %.1f 以上' % 0.1, 'check: ≥ %.1f north' % 0.1), ha='center',
           va='bottom', fontsize=7.5)
    i.set_xlim(-8, nx * dx + 8)
    i.set_ylim(-4, ny * dx + 16)
    i.set_aspect('equal')
    i.axis('off')
    i.set_title(T('(i) lockwf: 平面', '(i) lockwf: plan'))

    # (j) exout: 斜面と窪地(全層が塩水の帯水層)
    nx, ny, dx = dims('exout')
    zr = data('z_slope.txt')[0]
    sdr = data('sd_slope.txt')[0]
    gsr = data('hgs0_slope.txt')[0]
    sy = num('sy0', 'exout')
    xc = np.arange(nx) * dx + dx / 2
    xs, ztop = F.steps(xc, zr)
    _, zbot = F.steps(xc, zr - sdr)
    _, zsalt = F.steps(xc, zr - sdr + gsr / sy)
    j.fill_between(xs, -1.3, zbot, color=BELOW, lw=0, zorder=1)
    j.fill_between(xs, zbot, ztop, color=SOIL, lw=0, zorder=1)
    j.fill_between(xs, zbot, zsalt, color=SALT, lw=0, zorder=2)
    j.plot(xs, ztop, color=F.GROUND_LINE, lw=0.9, zorder=4)
    ip = int(np.argmin(zr))
    F.label(j, xc[3], zr[3] - 0.62, T('全層が塩水の帯水層(容量の %.0f 割)' % (10 * gsr[0] / (sdr[0] * sy)),
                                      'aquifer of salt water only (%.0f %% of capacity)' % (100 * gsr[0] / (sdr[0] * sy))),
            ha='left', va='center', color='white', bbox=dict(fc=SALT, ec='none', pad=0.4))
    F.arrow(j, (xc[ip] + dx, -0.92), (xc[ip] + dx, -0.56), color='white', lw=1.4)
    F.label(j, ip * dx - 0.6, -0.5, T('湧出(seep)', 'seepage (seep)'), ha='right', va='center', fontsize=7.5)
    F.dim(j, (ip * dx, -0.3), (nx * dx, -0.3), T('窪地 z = %.1f m' % zr[ip], 'pond z = %.1f m' % zr[ip]), offset=(-0.6, 0.14),
          fontsize=7.5)
    F.note(j, 1, -1.22, T('帯水層の底 −1 m(土層厚 = z + 1)、地表は乾いている', 'aquifer base −1 m (soil = z + 1), surface dry'),
           ha='left', va='bottom', fontsize=7.5)
    walls(j, 0, nx * dx, -1.3, 1.3)
    j.set_xlim(-1, nx * dx + 1)
    j.set_ylim(-1.3, 1.45)
    j.set_xlabel('x (m)')
    j.set_ylabel('z (m)')
    j.set_title(T('(j) exout: 縦断(%d × %d セル、Δx = %.0f m、%.0f s)' % (nx, ny, dx, num('tt', 'exout')),
                  '(j) exout: section (%d × %d cells, Δx = %.0f m, %.0f s)' % (nx, ny, dx, num('tt', 'exout'))))

    # (k) gwsea: 海に接する乾いた帯水層と井戸
    nx, ny, dx = dims('gwsea')
    z0, sd, sy = num('z0', 'gwsea'), num('sd0', 'gwsea'), num('sy0', 'gwsea')
    eta = num('ti0', 'gwsea')
    base = z0 - sd
    iw = int(param('gwp_cell(1:2,1,1)', 'gwsea').split(',')[0])
    qw = num('gwp_q0(1)', 'gwsea')
    F.rect(k_, 0, base - 0.4, nx * dx, 0.4, BELOW)
    F.rect(k_, dx, base, (nx - 1) * dx, sd, SOIL)
    F.rect(k_, 0, base, dx, eta - base, SALT, zorder=2, hatch='////', ec='white', lw=0)
    k_.plot([dx, nx * dx], [z0, z0], color=F.GROUND_LINE, lw=0.9, zorder=4)
    k_.plot([dx, nx * dx], [eta, eta], color=F.THEORY, ls='--', lw=1.1, zorder=5)
    F.label(k_, dx + 0.4, eta + 0.08, T('平衡の塩水面 = 潮位 %.1f m' % eta, 'salt level at rest = tide %.1f m' % eta),
            ha='left', va='bottom', fontsize=7.5)
    F.label(k_, dx / 2, base + 0.5, T('海', 'sea'), ha='center', va='center', color='white', bbox=dict(fc=SALT, ec='none', pad=0.5))
    F.arrow(k_, (dx + 0.5, -1.0), (dx + 7, -1.0), color=F.FLOW, lw=1.4)
    F.label(k_, dx + 7.4, -1.0, T('海水が浸入(in_sea_gw)', 'seawater intrudes (in_sea_gw)'), ha='left', va='center',
            fontsize=7.5)
    xw = (iw - 0.5) * dx
    k_.plot([xw, xw], [base + 0.15, z0 + 0.35], color=F.WALL, lw=1.6, zorder=6)
    F.arrow(k_, (xw, z0 + 0.35), (xw + 1.6, z0 + 0.35), color=F.FLOW, lw=1.4)
    F.label(k_, xw + 1.8, z0 + 0.35, T('井戸 %s m³/s' % sci(qw, 0), 'well %s m³/s' % sci(qw, 0)), ha='left', va='center',
            fontsize=7.5)
    F.dim(k_, (nx * dx + 0.8, base), (nx * dx + 0.8, z0), T('土層 %.0f m' % sd, 'soil %.0f m' % sd), offset=(0.25, 0),
          ha='left', fontsize=7.5)
    F.note(k_, dx + 0.5, base + 0.1, T('乾いた帯水層\n(淡水なし)', 'dry aquifer\n(no fresh water)'), ha='left', va='bottom',
           fontsize=7.5)
    k_.set_xlim(-0.5, nx * dx + 4.2)
    k_.set_ylim(base - 0.4, z0 + 0.75)
    k_.set_xlabel('x (m)')
    k_.set_ylabel('z (m)')
    k_.set_title(T('(k) gwsea: 縦断(%d × %d セル、Δx = %.0f m、%.0f s)' % (nx, ny, dx, num('tt', 'gwsea')),
                   '(k) gwsea: section (%d × %d cells, Δx = %.0f m, %.0f s)' % (nx, ny, dx, num('tt', 'gwsea'))))

    fig.legend(handles=[Patch(color=SALT, label=T('塩水', 'salt water')), Patch(color=FRESH, label=T('淡水', 'fresh water')),
                        Patch(color=SOIL, label=T('地盤・土層', 'ground, soil')),
                        Patch(color=BELOW, label=T('乾いた高い地盤・帯水層の底より下', 'high dry ground, below the aquifer base')),
                        Patch(color=HOUSE, label=T('家屋', 'houses')),
                        Line2D([], [], color=F.WATER_LINE, lw=1.2, label=T('水面・潮位', 'water surface, tide')),
                        Line2D([], [], color=F.THEORY, ls='--', lw=1.1, label=T('終状態の水面・平衡', 'final surface, rest')),
                        Line2D([], [], color=F.TEXT, ls=(0, (3, 2)), lw=1.0, label=T('判定の境', 'boundary of a check'))],
               loc='lower center', bbox_to_anchor=(0.5, 0.045), ncol=8, fontsize=7.5)
    return F.save(fig, 'setup.webp')


def result():
    fig = F.plt.figure(figsize=(11.0, 8.8))
    rows = fig.add_gridspec(2, 1, height_ratios=[1.15, 1.0], hspace=0.36)
    r1 = rows[0].subgridspec(1, 2, width_ratios=[1.0, 1.05], wspace=0.62)
    r2 = rows[1].subgridspec(1, 3, width_ratios=[1.0, 1.15, 0.8], wspace=0.34)
    a, b = fig.add_subplot(r1[0]), fig.add_subplot(r1[1])
    c, d, e = (fig.add_subplot(r2[k]) for k in range(3))

    # (a) 台帳の閉合(全 13 ケース)
    floor = 1e-19
    for n, cs in enumerate(CASES):
        y = len(CASES) - 1 - n
        rs, rg = closure(cs)
        for v, mk, col, dy in ((rs, 'o', F.SERIES[0], 0.14), (rg, 's', F.SERIES[1], -0.14)):
            if v > 0:
                a.plot([v], [y + dy], mk, color=col, ms=4.5, zorder=4)
            else:
                a.plot([floor * 4], [y + dy], mk, mfc='white', mec=col, mew=1.1, ms=4.5, zorder=4)
        a.text(1.03, y, '%s / %s' % (sci(rs, 1) if rs > 0 else '0', sci(rg, 1) if rg > 0 else '0'),
               transform=a.get_yaxis_transform(), ha='left', va='center', fontsize=7.5, color=F.TEXT)
    a.text(1.03, len(CASES) - 0.4, T('地表 / 地下', 'surface / subsurface'), transform=a.get_yaxis_transform(), ha='left',
           va='bottom', fontsize=7.5, color=F.TEXT2)
    F.rect(a, floor, -0.6, TOL - floor, len(CASES) + 0.2, F.BAND, zorder=0)
    a.axvline(TOL, color=F.TEXT2, lw=0.9)
    a.axvline(5e-8, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    a.text(7e-8, 6.0, T('CSV の 8 桁', '8 digits of CSV'), ha='left', va='center', rotation=90, fontsize=7, color=F.TEXT2)
    a.set_xscale('log')
    a.set_xlim(floor, 1e-3)
    a.set_ylim(-0.6, len(CASES) - 0.4)
    a.set_yticks(range(len(CASES)))
    a.set_yticklabels(list(CASES)[::-1], fontsize=8)
    a.set_xlabel(T('収支の残差の最大 ÷ 最大の項 S(許容 2e-6)', 'max residual of the balance ÷ largest term S (limit 2e-6)'))
    F.grid(a, axis='x')
    a.legend(handles=[Line2D([], [], color=F.SERIES[0], marker='o', ls='none', ms=4.5, label=T('地表', 'surface')),
                      Line2D([], [], color=F.SERIES[1], marker='s', ls='none', ms=4.5, label=T('地下', 'subsurface')),
                      Line2D([], [], color=F.TEXT2, marker='o', mfc='white', ls='none', ms=4.5, label=T('0(白抜き)', '0 (open)')),
                      Patch(color=F.BAND, label=T('許容', 'tolerance'))],
             loc='lower left', bbox_to_anchor=(0.0, 1.0), ncol=2, fontsize=7.5)
    a.set_title(T('(a) 台帳の閉合(記録の全行)', '(a) closure of the ledger (all rows)'), pad=32)

    # (b) sea・sea2d の台帳と、陸の水の体積
    tv = tide('sea')
    b.axvspan(tv[1, 0], tv[2, 0], color=F.WINDOW, lw=0, zorder=0)
    b.axvspan(tv[3, 0], tv[4, 0], color='#fdf6e6', lw=0, zorder=0)
    names = (('in_sea_m3', 'in_sea'), ('out_sea_m3', 'out_sea'), ('vol_surf_m3', 'vol_surf'))
    for cs, ls in (('sea2d', '-'), ('sea', (0, (1.2, 1.2)))):
        L = ledger(cs)
        for n, (col, _) in enumerate(names):
            b.plot(L['time_s'] / 60.0, L[col] / 1e3, color=F.SERIES[n], lw=1.3, ls=ls)
        nx, ny, dx = dims(cs)
        for fr in ((1, 3) if cs == 'sea2d' else (1,)):
            hh = bil(cs, 'H%04d.bil' % fr)
            b.plot([fr * 10.0], [hh[:, 1:].sum() * dx * dx / 1e3], 'o', mfc='none', mec=F.THEORY, mew=1.1, ms=7, zorder=5)
    F.note(b, (tv[1, 0] + tv[2, 0]) / 2, 57.0, T('潮位 2 m', 'tide 2 m'), ha='center', va='bottom', fontsize=7.5)
    F.note(b, (tv[3, 0] + tv[4, 0]) / 2, 57.0, T('潮位 1.3 m', 'tide 1.3 m'), ha='center', va='bottom', fontsize=7.5)
    ls_sea, ls_2d = [ledger(cs)['lost_surf_m3'].max() for cs in ('sea', 'sea2d')]
    in_sea, in_2d = [ledger(cs)['in_sea_m3'][-1] for cs in ('sea', 'sea2d')]
    F.note(b, 0.6, 72.5, T('lost_surf の最大: sea %s m³、sea2d %s m³\n(流入の %s・%s。許容 1e-6)\n陸の |Hss − H| の最大: 0(分布 1・3)'
                           % (sci(ls_sea, 1), sci(ls_2d, 1), sci(ls_sea / in_sea, 1), sci(ls_2d / in_2d, 1)),
                           'max lost_surf: sea %s m³, sea2d %s m³\n(%s and %s of the inflow; limit 1e-6)\n'
                           'max |Hss − H| on land: 0 (frames 1, 3)'
                           % (sci(ls_sea, 1), sci(ls_2d, 1), sci(ls_sea / in_sea, 1), sci(ls_2d / in_2d, 1))),
           ha='left', va='top', fontsize=7.5)
    b.set_xlim(0, tv[-1, 0] + 0.8)
    b.set_ylim(0, 84)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('塩水の体積 (10³ m³)', 'salt-water volume (10³ m³)'))
    F.grid(b)
    b.legend(handles=[Line2D([], [], color=F.SERIES[n], lw=1.3, label=lab) for n, (_, lab) in enumerate(names)]
             + [Line2D([], [], color=F.TEXT2, lw=1.3, label='sea2d'),
                Line2D([], [], color=F.TEXT2, lw=1.3, ls=(0, (1.2, 1.2)), label='sea'),
                Line2D([], [], color=F.THEORY, marker='o', mfc='none', ls='none', ms=7,
                       label=T('陸の水の体積(H の分布)', 'land water volume (H frames)'))],
             loc='upper left', ncol=3, fontsize=7.5, columnspacing=1.0, handlelength=1.8)
    b.set_title(T('(b) sea・sea2d: 海からの流入と流出', '(b) sea, sea2d: inflow from and outflow to the sea'))

    # (c) evap: 蒸発で縮んだ塩水層
    L = ledger('evap')
    nx, ny, dx = dims('evap')
    area = nx * ny * dx * dx
    ev = num('evap0', 'evap') / 1000.0 / 86400.0
    dt = num('dt', 'evap')
    hs0 = num('salt_hss0', 'evap')
    tt = np.linspace(dt, L['time_s'][-1], 200)
    c.plot(np.r_[0, tt] / 3600.0, np.r_[hs0, hs0 - ev * (tt - dt)] * area, color=F.THEORY, ls='--', lw=1.1, zorder=3)
    c.plot(np.r_[0, tt] / 3600.0, np.r_[0, ev * (tt - dt)] * area, color=F.THEORY, ls='--', lw=1.1, zorder=3)
    c.plot(L['time_s'] / 3600.0, L['vol_surf_m3'], 'o', color=F.SERIES[0], ms=4, label='vol_surf', zorder=4)
    c.plot(L['time_s'] / 3600.0, L['lost_surf_m3'], 's', color=F.SERIES[1], ms=4, label='lost_surf', zorder=4)
    c.plot([], [], color=F.THEORY, ls='--', lw=1.1, label=T('解析(1 ステップ遅れ)', 'analytical (one step late)'))
    v = L[-1]
    want = ev * (L['time_s'][-1] - dt) * area
    rel = abs(v['lost_surf_m3'] - want) / want
    F.note(c, 0.05, 2550, T('2 時間後: lost_surf %.1f m³\n= E (T − Δt) A(相対誤差 %s、許容 2e-6)' % (v['lost_surf_m3'], sci(rel, 1)),
                            'after 2 h: lost_surf %.1f m³\n= E (T − Δt) A (rel. error %s, limit 2e-6)'
                            % (v['lost_surf_m3'], sci(rel, 1))), ha='left', va='center', fontsize=7.5)
    c.set_xlim(0, L['time_s'][-1] / 3600.0)
    c.set_ylim(0, 5300)
    c.set_xlabel(T('時刻 (h)', 'time (h)'))
    c.set_ylabel(T('塩水の体積 (m³)', 'salt-water volume (m³)'))
    F.grid(c)
    c.legend(loc='upper right', fontsize=7.5)
    c.set_title(T('(c) evap: 蒸発で縮む塩水層', '(c) evap: shrinking salt layer'))

    # (d) pump0〜2: 取水側に残る塩水
    nx, ny, dx = dims('pump0')
    area = nx * ny * dx * dx
    h0, hs0 = num('h0', 'pump0'), num('salt_hss0', 'pump0')
    q = num('pump_q0(1)', 'pump0')
    tt = np.linspace(0, num('tt', 'pump0'), 400)
    dep = q * tt / area
    ana = {'pump0': np.minimum(hs0, h0 - dep), 'pump1': hs0 - np.minimum(dep, hs0), 'pump2': hs0 * (h0 - dep) / h0}
    lab = {'pump0': T('pump0(運ばない)', 'pump0 (none)'), 'pump1': T('pump1(底から先)', 'pump1 (bottom)'),
           'pump2': T('pump2(混合比)', 'pump2 (mixing)')}
    txt = []
    for n, cs in enumerate(('pump0', 'pump1', 'pump2')):
        L = ledger(cs)
        d.plot(tt, ana[cs] * area, color=F.THEORY, ls='--', lw=1.0, zorder=3)
        d.plot(L['time_s'], L['vol_surf_m3'], 'o-', color=F.SERIES[n], lw=1.0, ms=4, label=lab[cs], zorder=4)
        v = L[-1]
        txt.append((cs, v['vol_surf_m3'], v['out_struct_m3'], v['lost_surf_m3']))
    d.plot([], [], color=F.THEORY, ls='--', lw=1.0, label=T('解析', 'analytical'))
    lines = [T('%.0f s の行き先(m³)' % num('tt', 'pump0'), 'fate at %.0f s (m³)' % num('tt', 'pump0'))]
    for cs, left, car, lost in txt:
        parts = [T('残り %.0f', 'left %.0f') % left if left > 0 else None,
                 T('運んだ %.0f', 'carried %.0f') % car if car > 0 else None,
                 T('消えた %.0f', 'lost %.0f') % lost if lost > 0 else None]
        lines.append('%s: %s' % (cs, T('、', ', ').join(p_ for p_ in parts if p_)))
    for r, ln in enumerate(lines):
        d.text(285, 925 - r * 55, ln, ha='left', va='top', fontsize=7.5, color=F.TEXT2 if r == 0 else F.TEXT)
    d.set_xlim(0, num('tt', 'pump0'))
    d.set_ylim(-30, 1250)
    d.set_xlabel(T('時刻 (s)', 'time (s)'))
    d.set_ylabel(T('地表の塩水の体積 vol_surf (m³)', 'surface salt volume vol_surf (m³)'))
    F.grid(d)
    d.legend(loc='upper right', fontsize=7.5, ncol=2)
    d.set_title(T('(d) pump0〜2: 汲んだ水と塩水層', '(d) pump0–2: pumped water and the salt layer'))

    # (e) xfer: 西の池から東の池へ
    nx, ny, dx = dims('xfer')
    s0, s1 = bil('xfer', 'Hss0000.bil'), bil('xfer', 'Hss0001.bil')
    a1 = dx * dx
    vols = [[s[:, :4].sum() * a1, s[:, 5:].sum() * a1] for s in (s0, s1)]
    tot = ledger('xfer')['vol_surf_m3']
    xw = np.arange(2)
    for n, (vv, tl) in enumerate(zip(vols, (T('0 s', '0 s'), '%.0f s' % num('tt', 'xfer')))):
        e.bar(xw + (n - 0.5) * 0.36, vv, width=0.34, color=F.SERIES[n], label=tl, zorder=3)
    e.plot([1 - 0.36 + 0.18 - 0.17 + 0.36 - 0.17, 1 + 0.36], [tot[0]] * 2, color='none')
    for x, v in ((0, 0.0), (1, tot[0])):
        e.plot([x + 0.01, x + 0.35], [v, v], color=F.THEORY, ls='--', lw=1.1, zorder=4)
    e.plot([], [], color=F.THEORY, ls='--', lw=1.1, label=T('解析(500 s)', 'analytical (500 s)'))
    F.note(e, 0.5, 1240, T('台帳の合計 %.0f m³ のまま\n(差の最大 %s)、out_struct 0\n東の Hss − 0.3 m: %s 以下'
                           % (tot[0], '0' if np.abs(tot - tot[0]).max() == 0 else sci(np.abs(tot - tot[0]).max(), 0),
                              sci(np.abs(s1[:, 5:] - 0.3).max(), 1)),
                           'ledger total stays %.0f m³\n(max diff. %s), out_struct 0\neast Hss − 0.3 m ≤ %s'
                           % (tot[0], '0' if np.abs(tot - tot[0]).max() == 0 else sci(np.abs(tot - tot[0]).max(), 0),
                              sci(np.abs(s1[:, 5:] - 0.3).max(), 1))),
           ha='center', va='top', fontsize=7.5)
    e.set_xticks(xw)
    e.set_xticklabels([T('西の池', 'west pond'), T('東の池', 'east pond')])
    e.set_ylim(0, 1300)
    e.set_xlim(-0.6, 1.6)
    e.set_ylabel(T('塩水の体積 (m³)(Hss の分布から)', 'salt volume (m³) from Hss'))
    F.grid(e, axis='y')
    e.legend(loc='center', fontsize=7.5, bbox_to_anchor=(0.5, 0.52))
    e.set_title(T('(e) xfer: 域内の転送', '(e) xfer: transfer'))
    return F.save(fig, 'result.webp')


def result_exch():
    fig = F.plt.figure(figsize=(11.0, 8.4))
    rows = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.05], hspace=0.38)
    r1 = rows[0].subgridspec(1, 3, width_ratios=[0.95, 1.1, 1.1], wspace=0.34)
    r2 = rows[1].subgridspec(1, 3, width_ratios=[1.35, 0.9, 1.0], wspace=0.3)
    a, b, c = (fig.add_subplot(r1[k]) for k in range(3))
    d, e, f = (fig.add_subplot(r2[k]) for k in range(3))

    # (a) exin・exingv: 地表と地下の塩水の体積
    x = 0.0
    ticks, tl = [], []
    for cs in ('exin', 'exingv'):
        L = ledger(cs)
        nx, ny, dx = dims(cs)
        area = nx * ny * dx * dx
        sd, sy = num('sd0', cs), num('sy0', cs)
        gv = data('gv_exingv.txt').mean() if cs == 'exingv' else 1.0
        hs0 = num('salt_hss0', cs)
        want = ((hs0 - sd * sy / gv) * gv * area, sd * sy * area)
        for n, row in enumerate((L[0], L[-1])):
            xx = x + n * 0.42
            a.bar(xx, row['vol_surf_m3'], width=0.38, color=F.SERIES[0], zorder=3)
            a.bar(xx, row['vol_gw_m3'], width=0.38, bottom=row['vol_surf_m3'], color=F.SERIES[1], zorder=3)
            ticks.append(xx)
            tl.append('%s\n%.0f s' % (cs, row['time_s']))
        xx = x + 0.42
        for v in (want[0], want[0] + want[1]):
            a.plot([xx - 0.21, xx + 0.21], [v, v], color=F.THEORY, ls='--', lw=1.1, zorder=4)
        F.note(a, xx, want[0] + want[1] + 60, T('地表 %.0f\n地下 %.0f' % L[-1][['vol_surf_m3', 'vol_gw_m3']].tolist()
                                                 if False else '地表 %.0f\n地下 %.0f' % (L[-1]['vol_surf_m3'], L[-1]['vol_gw_m3']),
                                                 'surface %.0f\nsubsurface %.0f' % (L[-1]['vol_surf_m3'], L[-1]['vol_gw_m3'])),
               ha='center', va='bottom', fontsize=7)
        x += 1.15
    a.set_xticks(ticks)
    a.set_xticklabels(tl, fontsize=7.5)
    a.set_ylim(0, 3700)
    a.set_ylabel(T('塩水の体積 (m³)', 'salt-water volume (m³)'))
    F.grid(a, axis='y')
    a.legend(handles=[Patch(color=F.SERIES[0], label=T('地表 vol_surf', 'surface vol_surf')),
                      Patch(color=F.SERIES[1], label=T('地下 vol_gw', 'subsurface vol_gw')),
                      Line2D([], [], color=F.THEORY, ls='--', lw=1.1, label=T('解析', 'analytical'))],
             loc='upper left', fontsize=7)
    a.set_title(T('(a) exin・exingv: 浸透の配分', '(a) exin, exingv: split of infiltration'))

    # (b) exout: 湧出と再浸透
    L = ledger('exout')
    for n, (col, lab) in enumerate((('seep_m3', 'seep'), ('infil_m3', 'infil'), ('vol_surf_m3', 'vol_surf'))):
        b.plot(L['time_s'] / 60.0, L[col], 'o-', color=F.SERIES[n], lw=1.1, ms=3.5, label=lab)
    v = L[-1]
    F.note(b, 59, 1.4, T('%.0f 分: seep %.2f m³\ninfil %.3f m³(判定は > 0)\n地下 %.2f → %.2f m³\nlost_surf %s m³(判定しない)'
                         % (L['time_s'][-1] / 60, v['seep_m3'], v['infil_m3'], L[0]['vol_gw_m3'], v['vol_gw_m3'],
                            sci(v['lost_surf_m3'], 1)),
                         '%.0f min: seep %.2f m³\ninfil %.3f m³ (check: > 0)\nsubsurface %.2f → %.2f m³\n'
                         'lost_surf %s m³ (not checked)'
                         % (L['time_s'][-1] / 60, v['seep_m3'], v['infil_m3'], L[0]['vol_gw_m3'], v['vol_gw_m3'],
                            sci(v['lost_surf_m3'], 1))),
           ha='right', va='bottom', fontsize=7.5)
    b.set_xlim(0, L['time_s'][-1] / 60.0)
    b.set_ylim(0, 19.5)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('塩水の体積 (m³)', 'salt-water volume (m³)'))
    F.grid(b)
    b.legend(loc='upper left', fontsize=7.5)
    b.set_title(T('(b) exout: 湧出(地下 → 地表)', '(b) exout: seepage (ground → surface)'))

    # (c) gwsea: 井戸が汲んだ塩水
    L = ledger('gwsea')
    qw = num('gwp_q0(1)', 'gwsea')
    tend = L['time_s'][-1]
    qt = qw * tend
    F.rect(c, tend - 350, 0.9 * qt, 700, 0.1 * qt, F.BAND, zorder=1)
    c.plot([tend, tend], [0.9 * qt, qt], color=F.TEXT2, lw=0.9, zorder=2)
    c.plot([0, tend], [0, qt], color=F.THEORY, ls='--', lw=1.1, label=T('需要 q t', 'demand q t'), zorder=3)
    c.plot(L['time_s'], L['out_pump_m3'], 'o-', color=F.SERIES[0], lw=1.1, ms=3.5, label='out_pump', zorder=4)
    v = L[-1]
    nx, ny, dx = dims('gwsea')
    veq = num('sy0', 'gwsea') * (num('ti0', 'gwsea') - (num('z0', 'gwsea') - num('sd0', 'gwsea'))) * (nx - 1) * ny * dx * dx
    F.note(c, tend, 0.006, T('%.0f s: out_pump %.4f m³\n= 需要の %.3f(許容 0.9〜1)\nlost_gw %s m³\n'
                            '地下の塩水 %.1f m³\n(井戸なしの平衡 %.0f m³)'
                            % (tend, v['out_pump_m3'], v['out_pump_m3'] / qt, sci(v['lost_gw_m3'], 1), v['vol_gw_m3'], veq),
                            '%.0f s: out_pump %.4f m³\n= %.3f × demand (0.9–1)\nlost_gw %s m³\n'
                            'subsurface %.1f m³\n(at rest, no well: %.0f m³)'
                            % (tend, v['out_pump_m3'], v['out_pump_m3'] / qt, sci(v['lost_gw_m3'], 1), v['vol_gw_m3'], veq)),
           ha='right', va='bottom', fontsize=7.5)
    c.set_xlim(0, tend + 400)
    c.set_ylim(0, 0.215)
    c.set_xlabel(T('時刻 (s)', 'time (s)'))
    c.set_ylabel(T('汲んだ塩水 (m³)', 'pumped salt water (m³)'))
    F.grid(c)
    c.legend(loc='upper left', fontsize=7.5)
    c.set_title(T('(c) gwsea: 井戸の揚水', '(c) gwsea: well pumping'))

    # (d) lockgv: 600 s の塩水層(行ごとの東西分布)
    nx, ny, dx = dims('lockgv')
    s0, s1 = bil('lockgv', 'Hss0000.bil'), bil('lockgv', 'Hss0001.bil')
    w = bil('lockgv', 'A0000.bil')
    nw = int((s0[0] > 0).sum())
    xc = (np.arange(nx) + 0.5) * dx
    xs, v0 = F.steps(xc, s0[0])
    d.plot(xs, v0, color=F.TEXT2, lw=1.0, ls=(0, (3, 2)), label='0 s', zorder=3)
    for jj in range(ny):
        d.plot(*F.steps(xc, s1[jj]), color=F.SERIES[0], lw=0.9, alpha=0.75, zorder=4,
               label=T('%.0f s(8 行それぞれ)' % num('tt', 'lockgv'), '%.0f s (each of 8 rows)' % num('tt', 'lockgv'))
               if jj == 0 else None)
    xs, vm = F.steps(xc, (s1 * w).sum(axis=0) / w.sum(axis=0))
    d.plot(xs, vm, color=F.SERIES[1], lw=1.6, zorder=5,
           label=T('体積の重みの平均 Σ Hss·gv / Σ gv', 'volume-weighted mean Σ Hss·gv / Σ gv'))
    d.axvline(nw * dx, color=F.TEXT, lw=1.0, ls=(0, (3, 2)))
    F.note(d, nw * dx + 2, 0.56, T('東(列 %d〜%d)が判定の範囲' % (nw + 1, nx), 'columns %d–%d (east): checked' % (nw + 1, nx)),
           ha='left', va='bottom', fontsize=7.5)
    d.set_xlim(0, nx * dx)
    d.set_ylim(0, 0.86)
    d.set_xlabel('x (m)')
    d.set_ylabel('Hss (m)')
    F.grid(d)
    d.legend(loc='upper left', fontsize=7.5)
    d.set_title(T('(d) lockgv: 塩水層の東西分布(空隙率 0.4・0.7・1.0)', '(d) lockgv: Hss along x'))

    # (e) lockwf: 河道に沿った塩水層
    nx, ny, dx = dims('lockwf')
    s0, s1 = bil('lockwf', 'Hss0000.bil'), bil('lockwf', 'Hss0001.bil')
    w = bil('lockwf', 'A0000.bil')
    ic = int(np.argmin(w.min(axis=0)))
    yc = (ny - 0.5 - np.arange(ny)) * dx
    ys, v0 = F.steps(yc[::-1], s0[::-1, ic])
    _, v1 = F.steps(yc[::-1], s1[::-1, ic])
    e.plot(v0, ys, color=F.TEXT2, lw=1.0, ls=(0, (3, 2)), label='0 s')
    e.plot(v1, ys, color=F.SERIES[0], lw=1.4, label='%.0f s' % num('tt', 'lockwf'))
    e.axhline(ny * dx / 2, color=F.TEXT, lw=1.0, ls=(0, (3, 2)))
    for jj in range(ny):
        e.text(0.63, yc[jj], '%.1f' % w[jj, ic], ha='center', va='center', fontsize=6.5, color=F.TEXT2)
    e.text(0.63, ny * dx + 2, T('平面積率', 'plan ratio'), ha='center', va='bottom', fontsize=7, color=F.TEXT2)
    e.set_xlim(0, 0.7)
    e.set_ylim(0, ny * dx + 12)
    e.set_xlabel('Hss (m)')
    e.set_ylabel(T('y (m)(上が北)', 'y (m), north up'))
    F.grid(e, axis='x')
    e.legend(loc='upper center', fontsize=7.5)
    e.set_title(T('(e) lockwf: 河道の Hss', '(e) lockwf: channel Hss'))

    # (f) 広がった側の割合と、体積の保存
    rowsf = (('lockgv', 'x', 9, 0.2, T('lockgv 東', 'lockgv\neast')), ('lockwf', 'y', 8, 0.1, T('lockwf 北', 'lockwf\nnorth')))
    for n, (cs, ax_, kk, frac, lab) in enumerate(rowsf):
        y = len(rowsf) - 1 - n
        part, rest, _ = spread(cs, ax_, kk)
        old = spread(cs + '_f0', ax_, kk)[0]
        F.rect(f, frac, y - 0.3, 1.0 - frac, 0.6, F.BAND, zorder=0)
        f.plot([frac, frac], [y - 0.36, y + 0.36], color=F.TEXT2, lw=0.9, zorder=2)
        f.plot([part], [y], 'o', color=F.SERIES[0], ms=6, zorder=4)
        f.plot([old], [y], 'o', mfc='white', mec=F.SERIES[0], mew=1.2, ms=6, zorder=4)
        f.plot([rest], [y], 'D', mfc='white', mec=F.THEORY, mew=1.1, ms=6, zorder=4)
        L = ledger(cs)
        dv = np.abs(L['vol_surf_m3'] - L['vol_surf_m3'][0]).max()
        F.note(f, 0.02, y + 0.39, T('%.3f(下限 %.1f)\n体積 %.1f m³ の差の最大 %s、lost_surf %s'
                                    % (part, frac, L['vol_surf_m3'][0], '0' if dv == 0 else sci(dv, 1),
                                       '0' if L['lost_surf_m3'][-1] == 0 else sci(L['lost_surf_m3'][-1], 1)),
                                    '%.3f (lower limit %.1f)\nvolume %.1f m³: max diff. %s, lost_surf %s'
                                    % (part, frac, L['vol_surf_m3'][0], '0' if dv == 0 else sci(dv, 1),
                                       '0' if L['lost_surf_m3'][-1] == 0 else sci(L['lost_surf_m3'][-1], 1))),
               ha='left', va='bottom', fontsize=7)
    f.set_xlim(0, 1.0)
    f.set_ylim(-0.6, len(rowsf) + 0.05)
    f.set_yticks(range(len(rowsf)))
    f.set_yticklabels([r[4] for r in rowsf][::-1])
    f.set_xlabel(T('広がった側の塩水の割合(%.0f s)' % num('tt', 'lockgv'), 'share of salt on the spread side (%.0f s)'
                   % num('tt', 'lockgv')))
    F.grid(f, axis='x')
    f.legend(handles=[Line2D([], [], color=F.SERIES[0], marker='o', ls='none', ms=6, label=T('計算', 'computed')),
                      Line2D([], [], color=F.SERIES[0], marker='o', mfc='white', mew=1.2, ls='none', ms=6,
                             label=T('計算(以前の形)', 'computed (earlier form)')),
                      Line2D([], [], color=F.THEORY, marker='D', mfc='white', ls='none', ms=6,
                             label=T('静止したとき(重みの比)', 'at rest (ratio of weights)')),
                      Patch(color=F.BAND, label=T('合格の範囲', 'pass range'))],
             loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=7)
    f.set_title(T('(f) 底の塩水の広がり', '(f) spread of salt along the bed'))
    return F.save(fig, 'result_exch.webp')


if __name__ == '__main__':
    setup()
    result()
    result_exch()
