#!/usr/bin/env python3
"""test/salt の図: 淡塩2層の模式実験(ロック交換 A、地表と地下の交換 C1〜C4、重力流と壁 D1・D2、海水浸入 B)。

  python3 Fig.py        → figs/setup.webp(9 つの構成の配置)・figs/salt.webp(A・C1 の結果と全判定の値)・
                          figs/salt_exch.webp(C2〜C4 の終状態と窪地の塩水)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param*.txt の値と data_salt/ の入力(初期の塩水・地形・土層厚・マスク)から描く。結果図は ./Run.sh の結果を
読む: A は result/ の Hss・H(0・300・600 s)と salt.csv、C1〜C4・D1・D2 は倍精度の終状態 save_exch_*/・save_wall_*/
(Check_exch.py の load で読み、判定の値は Check_exch.py・Check_wall.py と同じ式で計算する)と result_exch_*/salt.csv。
模式実験 B(param_sea.txt)は Run.sh が回さない(./Run_sea.sh を手で回す)ので、配置図にだけ描き、結果は描かない。
"""
import os
import re
import sys

import numpy as np

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import Check_exch as C  # noqa: E402

os.chdir(HERE)

SALT = F.FLOW              # 塩水(地表・地下・海)
FRESH = F.WATER            # 淡水
SOIL = F.GROUND            # 水のない土層
BELOW = F.HIGH             # 帯水層の底より下(不透水)
EXCH = (('C2', 'exch_out', 'hgs0_slope.txt'), ('C3', 'exch_dtg', 'hgs0_slope.txt'),
        ('C4a', 'exch_mix1', 'hgs0_slope_half.txt'), ('C4b', 'exch_mix2', 'hgs0_slope_half.txt'))


def param(name, path='param.txt'):
    """param ファイルの name = 値 の値(注釈を除いた文字列)。"""
    with open(os.path.join(HERE, path), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*' + re.escape(name) + r'\s*=\s*([^!]*)', line)
            if m:
                return m.group(1).strip()
    raise KeyError(name)


def num(name, path='param.txt'):
    return float(param(name, path))


def data(name):
    return np.loadtxt(os.path.join(HERE, 'data_salt', name))


def grid(path):
    """param の格子: 列数・行数・セル幅。"""
    nx, ny = int(num('nx', path)), int(num('ny', path))
    return nx, ny, num('lx', path) / nx


def state(savedir, path):
    """倍精度の終状態(Check_exch.load)を (行, 列) の配列に。行 0 が南端、列 0 が西端。"""
    nx, ny, _ = grid(path)
    return {k: np.array(v).reshape(ny, nx) for k, v in C.load(savedir).items()}


def ledger(resdir):
    return np.genfromtxt(os.path.join(HERE, resdir, 'salt.csv'), delimiter=',', names=True)


def frames(resdir):
    """FILENUMBER.csv の (番号, 時刻 s)。9998・9999(最終)を除く。"""
    out = []
    with open(os.path.join(HERE, resdir, 'FILENUMBER.csv')) as f:
        for line in f:
            if line.startswith('#'):
                continue
            p = [s.strip() for s in line.split(',')]
            if int(p[0]) < 9998:
                out.append((int(p[0]), float(p[2])))
    return out


def sci(v, nd):
    """1.5e-05 → 1.5e-5 の形の指数表記。"""
    m, e = ('%.*e' % (nd, v)).split('e')
    return '%se%d' % (m, int(e))


# --- 判定の値(Check_exch.py・Check_wall.py と同じ式) ---
def relerr(a, v):
    return np.max(np.abs(np.asarray(a) - v)) / v


def pond_frac(s):
    pond = s['z'] < -0.25
    return s['hss'][pond].sum() / s['h'][pond].sum()


def checks():
    """判定ごとの (名前, 値, 許容)。値は 0 以上で、許容より小さければ合格。"""
    rows = []
    s = state('save_exch_in', 'param_exch_in.txt')
    for k, v in (('h', 0.7), ('hss', 0.1), ('hg', 0.3), ('hgs', 0.3)):
        name = {'h': 'H', 'hss': 'Hss', 'hg': 'Hg', 'hgs': 'Hgs'}[k]
        rows.append((T('C1 %s(相対誤差)' % name, 'C1 %s (rel. error)' % name), relerr(s[k], v), 1e-12))
    rows.append((T('C1 Hss + Hgs(相対誤差)', 'C1 Hss + Hgs (rel. error)'), relerr(s['hss'] + s['hgs'], 0.4), 1e-12))
    for tag, d, h0 in EXCH:
        s = state('save_' + d, 'param_' + d + '.txt')
        v0 = data(h0).sum()
        dv = abs((s['hss'].sum() + s['hgs'].sum()) / v0 - 1.0)
        if tag in ('C2', 'C3'):
            rows.append((T('%s 1 − 窪地の Hss/H' % tag, '%s 1 − pond Hss/H' % tag), 1.0 - pond_frac(s), 0.01))
            rows.append((T('%s 塩水体積の比 − 1' % tag, '%s salt volume ratio − 1' % tag), dv, 1e-3))
        else:
            rows.append((T('%s 塩水体積の比 − 1' % tag, '%s salt volume ratio − 1' % tag), dv, 1e-9))
    for tag, d in (('D1', 'wall_bank'), ('D2', 'wall_sea')):
        s = state('save_' + d, 'param_' + d + '.txt')
        land, chan = s['z'] > -1.0, s['z'] < -1.0
        e = max(relerr(s['hss'][land], 1.2), np.max(np.abs(s['hss'][chan])),
                max(np.max(np.abs(s['h'][land] - 1.2)), np.max(np.abs(s['h'][chan] - 4.2))) / 1.2)
        rows.append((T('%s Hss・H(3 量の最大)' % tag, '%s Hss, H (max of 3)' % tag), e, 1e-12))
    return rows


# --- 配置図の部品 ---
def walls(ax, x0, x1, y0, y1):
    ax.plot([x0, x0], [y0, y1], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=6)
    ax.plot([x1, x1], [y0, y1], color=F.WALL, lw=2.4, solid_capstyle='butt', zorder=6)


def slope_section(ax, hgs0_name, surface=0.0):
    """C2〜C4 の縦断(真ん中の行。入力の地形・土層厚・初期の地下の塩水から)。"""
    path = 'param_exch_out.txt'
    nx, ny, dx = grid(path)
    sy = num('sy0', path)
    z = data('z_slope.txt')[ny // 2]
    base = z - data('sd_slope.txt')[ny // 2]
    zeta = base + data(hgs0_name)[ny // 2] / sy
    xc = (np.arange(nx) + 0.5) * dx
    xs, zs = F.steps(xc, z)
    bs = F.steps(xc, base)[1]
    ts = F.steps(xc, zeta)[1]
    zmin = base.min() - 0.3
    ax.fill_between(xs, zmin, bs, color=BELOW, lw=0, zorder=1)
    ax.fill_between(xs, bs, zs, color=SOIL, lw=0, zorder=1)
    ax.fill_between(xs, bs, ts, color=SALT, lw=0, zorder=2)
    ax.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    ax.plot(xs, bs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    if surface > 0:
        ax.fill_between(xs, zs, zs + surface, color=FRESH, lw=0, zorder=2)
        ax.plot(xs, zs + surface, color=F.WATER_LINE, lw=1.0, zorder=4)
    walls(ax, 0, nx * dx, zmin, 1.25)
    ax.set_xlim(-1.5, nx * dx + 1.5)
    ax.set_ylim(zmin, 1.45)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    return xc, z, base, dx, nx


def setup():
    fig = F.plt.figure(figsize=(11.0, 10.6))
    rows = fig.add_gridspec(4, 1, height_ratios=[1.0, 1.0, 1.0, 1.0], hspace=0.42)
    r1 = rows[0].subgridspec(1, 2, width_ratios=[1.0, 2.1], wspace=0.12)
    r2 = rows[1].subgridspec(1, 2, width_ratios=[1.25, 2.1], wspace=0.18)
    r3 = rows[2].subgridspec(1, 2, width_ratios=[2.1, 1.0], wspace=0.18)
    r4 = rows[3].subgridspec(1, 2, width_ratios=[2.1, 1.0], wspace=0.18)
    a = fig.add_subplot(r1[0])
    b = fig.add_subplot(r1[1])
    c = fig.add_subplot(r2[0])
    d = fig.add_subplot(r2[1])
    e = fig.add_subplot(r3[0])
    f = fig.add_subplot(r3[1])
    g = fig.add_subplot(r4[0])
    leg = fig.add_subplot(r4[1])

    # (a) A の平面
    nx, ny, dx = grid('param.txt')
    lx, ly = nx * dx, ny * dx
    nsalt = int((data('hss0.txt')[0] > 0).sum())
    hs0 = data('hss0.txt').max()
    h0 = num('h0')
    F.rect(a, 0, 0, lx, ly, FRESH)
    F.rect(a, 0, 0, nsalt * dx, ly, SALT)
    F.cellgrid(a, 0, lx, 0, ly, dx=dx, dy=dx, color='white', lw=0.4)
    a.plot([0, lx, lx, 0, 0], [0, 0, ly, ly, 0], color=F.WALL, lw=2.4, zorder=6)
    F.label(a, nsalt * dx / 2, ly / 2, T('塩水\n%.0f m' % hs0, 'salt\n%.0f m' % hs0), ha='center', va='center')
    F.label(a, (nsalt * dx + lx) / 2, ly / 2, T('淡水\n%.0f m' % h0, 'fresh\n%.0f m' % h0), ha='center', va='center')
    F.dim(a, (0, -3.5), (lx, -3.5), '%.0f m(%d × %d)' % (lx, nx, ny) if not F.EN else '%.0f m (%d × %d)' % (lx, nx, ny))
    F.dim(a, (0, ly + 3.5), (nsalt * dx, ly + 3.5), T('%d 列' % nsalt, '%d columns' % nsalt))
    a.set_xlim(-2, lx + 2)
    a.set_ylim(-7.5, ly + 7.5)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) A: 平面(Δx = %.0f m)' % dx, '(a) A: plan (Δx = %.0f m)' % dx))

    # (b) A の東西断面
    F.rect(b, 0, -0.3, lx, 0.3, SOIL)
    F.rect(b, 0, 0, nsalt * dx, hs0, SALT, zorder=2)
    F.rect(b, nsalt * dx, 0, lx - nsalt * dx, h0, FRESH, zorder=2)
    b.plot([0, lx], [h0, h0], color=F.WATER_LINE, lw=1.2, zorder=4)
    b.plot([0, lx], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=4)
    hinf = nsalt * hs0 / nx
    b.plot([0, lx], [hinf, hinf], color=F.THEORY, ls='--', lw=1.2, zorder=5)
    F.label(b, lx - 1, hinf + 0.04, T('終状態の界面(解析)%d/%d = %.3f m' % (nsalt, nx, hinf),
                                      'final interface (analytical) %d/%d = %.3f m' % (nsalt, nx, hinf)),
            ha='right', va='bottom')
    F.arrow(b, (3, 0.12), (27, 0.12), color='white', lw=1.4)
    F.label(b, 3, 0.2, T('塩水が底を這う', 'salt creeps along the bed'), ha='left', va='bottom',
            bbox=dict(fc=SALT, ec='none', pad=0.6), color='white')
    F.arrow(b, (40, 0.8), (15, 0.8), color=F.WATER_LINE, lw=1.4)
    F.label(b, 31, 0.84, T('淡水が上を戻る(H は変わらない)', 'fresh water returns above (H unchanged)'),
            ha='center', va='bottom', bbox=dict(fc=FRESH, ec='none', pad=0.6))
    walls(b, 0, lx, -0.3, 1.2)
    F.note(b, nsalt * dx + 0.5, 1.03, T('仕切りを外した直後', 'just after the partition is removed'), va='bottom')
    b.set_xlim(-1.5, lx + 1.5)
    b.set_ylim(-0.3, 1.32)
    b.set_xlabel('x (m)')
    b.set_ylabel('z (m)')
    b.set_title(T('(b) A: 東西断面(ρs = %.0f、ρf = %.0f kg/m³、%.0f s)' % (num('salt_rhos'), num('salt_rhof'), num('tt')),
                  '(b) A: west–east section (ρs = %.0f, ρf = %.0f kg/m³, %.0f s)' % (num('salt_rhos'), num('salt_rhof'), num('tt'))))

    # (c) C1 の柱(一様な 8 × 8 セルの 1 本)
    p = 'param_exch_in.txt'
    h1, hs1, sd1, sy1 = num('h0', p), num('salt_hss0', p), num('sd0', p), num('sy0', p)
    cap = sd1 * sy1
    for x0, hs, gs_, ttl in ((0.0, hs1, 0.0, T('初期', 'initial')),
                             (2.5, hs1 - cap, sd1, T('終状態(解析)', 'final (analytical)'))):
        hw = h1 - (cap if gs_ > 0 else 0.0)
        F.rect(c, x0, -sd1, 1.0, sd1, SOIL)
        F.rect(c, x0, -sd1, 1.0, gs_, SALT, zorder=2)
        F.rect(c, x0, 0, 1.0, hs, SALT, zorder=2)
        F.rect(c, x0, hs, 1.0, hw - hs, FRESH, zorder=2)
        c.plot([x0, x0 + 1], [hw, hw], color=F.WATER_LINE, lw=1.2, zorder=4)
        c.plot([x0, x0 + 1], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=4)
        c.text(x0 + 0.5, h1 + 0.12, ttl, ha='center', va='bottom', fontsize=8.5, color=F.TEXT)
        F.label(c, x0 + 0.5, hs + (hw - hs) / 2, T('淡水 %.1f' % (hw - hs), 'fresh %.1f' % (hw - hs)), ha='center', va='center',
                bbox=dict(fc=FRESH, ec='none', pad=0.4))
        if hs > 0.2:
            F.label(c, x0 + 0.5, hs / 2, T('塩水 %.1f' % hs, 'salt %.1f' % hs), ha='center', va='center', color='white',
                    bbox=dict(fc=SALT, ec='none', pad=0.3))
        else:
            F.label(c, x0 + 1.08, hs / 2, T('塩水 %.1f' % hs, 'salt %.1f' % hs), ha='left', va='center')
    F.label(c, 0.5, -sd1 / 2, T('空の土層\n%.1f m\n(容量 %.1f)' % (sd1, cap), 'empty\nsoil\n%.1f m\n(cap. %.1f)' % (sd1, cap)),
            ha='center', va='center', bbox=dict(fc=SOIL, ec='none', pad=0.4))
    F.label(c, 3.0, -sd1 / 2, T('塩水で満杯\nHgs = %.1f' % cap, 'full of\nsalt\nHgs = %.1f' % cap), ha='center', va='center',
            color='white', bbox=dict(fc=SALT, ec='none', pad=0.4))
    F.arrow(c, (1.12, 0.1), (2.38, -0.55), color=F.FLOW, lw=1.4)
    F.note(c, 1.75, 0.08, T('浸透 %.1f m\n底の塩水から先' % cap, 'infiltration\n%.1f m, salt at\nthe bed first' % cap),
           ha='center', va='bottom', fontsize=7.5)
    c.set_xlim(-0.2, 4.4)
    c.set_ylim(-sd1 - 0.15, h1 + 0.45)
    c.set_xticks([])
    c.spines['bottom'].set_visible(False)
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    nx1, ny1, dx1 = grid(p)
    c.set_title(T('(c) C1: 浸透(%d × %d、Δx = %.0f m の一様な柱)' % (nx1, ny1, dx1),
                  '(c) C1: infiltration (uniform %d × %d, Δx = %.0f m)' % (nx1, ny1, dx1)))

    # (d) C2・C3 の縦断
    xc, z, base, dxs, nxs = slope_section(d, 'hgs0_slope.txt')
    ipond = int(np.argmax(z < -0.25))
    xp = ipond * dxs
    F.dim(d, (0, 1.32), (xp, 1.32), T('斜面 z = %.0f → %.0f m(%.0f m)' % (z[0], z[ipond - 1], xp),
                                     'slope z = %.0f → %.0f m (%.0f m)' % (z[0], z[ipond - 1], xp)))
    F.dim(d, (xp, 1.32), (nxs * dxs, 1.32), T('窪地 z = %.1f m' % z[-1], 'hollow z = %.1f m' % z[-1]))
    F.label(d, 2, base[0] + 0.1, T('帯水層の底 = z − 土層厚 = −1 m', 'aquifer base = z − soil depth = −1 m'),
            ha='left', va='bottom', color='white', bbox=dict(fc=SALT, ec='none', pad=0.5))
    F.label(d, 16, 0.55, T('地表は乾燥。帯水層は容量の 8 割まで塩水(淡水なし)', 'dry surface; aquifer salt up to 80 % of capacity (no fresh water)'),
            ha='center', va='bottom')
    F.arrow(d, (18, -0.55), (31, -0.75), color='white', lw=1.4)
    F.arrow(d, (37, -0.75), (37, -0.2), color=F.FLOW, lw=1.4)
    F.label(d, 36.4, -0.3, T('湧出', 'seepage'), ha='right', va='center')
    d.set_title(T('(d) C2・C3: 全層が塩水の帯水層からの湧出(C3 は dt_gwflow = %.0f s)' % num('dt_gwflow', 'param_exch_dtg.txt'),
                  '(d) C2, C3: seepage from an all-salt aquifer (C3: dt_gwflow = %.0f s)' % num('dt_gwflow', 'param_exch_dtg.txt')))

    # (e) C4a・C4b の縦断
    h4 = num('h0', 'param_exch_mix1.txt')
    slope_section(e, 'hgs0_slope_half.txt', surface=h4)
    F.label(e, 16, 0.62, T('地表に一様な淡水 %.1f m(帯水層の空きへ浸透する)' % h4,
                           'uniform fresh water %.1f m on the surface (infiltrates into the empty part)' % h4),
            ha='center', va='bottom')
    F.label(e, 2, base[0] + 0.1, T('塩水は帯水層の下 4 割', 'salt in the lower 40 % of the aquifer'),
            ha='left', va='bottom', color='white', bbox=dict(fc=SALT, ec='none', pad=0.5))
    e.set_title(T('(e) C4a・C4b: 一部が塩水の帯水層からの湧出(f_salt_exch = 1・2)',
                  '(e) C4a, C4b: seepage from a partly salt aquifer (f_salt_exch = 1, 2)'))

    # (f) D1・D2 の断面
    p = 'param_wall_bank.txt'
    nxw, nyw, dxw = grid(p)
    zw = data('z_wall.txt')[0]
    e0 = num('e0', p)
    crest = zw[0] + num('bank0', p)
    iw = int(np.argmax(zw < -1.0))
    xw = iw * dxw
    F.rect(f, 0, zw.min() - 0.5, nxw * dxw, 0.5, SOIL)
    F.rect(f, 0, zw.min(), xw, zw[0] - zw.min(), SOIL)
    F.rect(f, 0, zw[0], xw, e0 - zw[0], SALT, zorder=2)
    F.rect(f, xw, zw.min(), nxw * dxw - xw, e0 - zw.min(), FRESH, zorder=2)
    f.plot([0, nxw * dxw], [e0, e0], color=F.WATER_LINE, lw=1.2, zorder=4)
    f.plot([0, xw, xw, nxw * dxw], [zw[0], zw[0], zw.min(), zw.min()], color=F.GROUND_LINE, lw=0.9, zorder=4)
    f.plot([xw, xw], [zw[0], crest], color=F.WALL, lw=3.0, zorder=6, solid_capstyle='butt')
    F.label(f, xw + 0.3, crest + 0.05, T('壁の天端 +%.0f m' % crest, 'wall crest +%.0f m' % crest), ha='left', va='center')
    F.label(f, xw / 2, (zw[0] + e0) / 2, T('塩水\n界面 +%.1f m' % e0, 'salt\ninterface +%.1f m' % e0), ha='center', va='center',
            color='white', bbox=dict(fc=SALT, ec='none', pad=0.4))
    F.label(f, xw + (nxw * dxw - xw) / 2, (zw.min() + e0) / 2,
            T('淡水\n(D1 河道、\nD2 海側)', 'fresh\n(D1 channel,\nD2 sea side)'), ha='center', va='center',
            bbox=dict(fc=FRESH, ec='none', pad=0.4))
    walls(f, 0, nxw * dxw, zw.min() - 0.5, crest + 0.4)
    f.set_xlim(-0.6, nxw * dxw + 0.6)
    f.set_ylim(zw.min() - 0.5, crest + 2.3)
    f.set_xlabel('x (m)')
    f.set_ylabel('z (m)')
    f.set_title(T('(f) D1・D2: 重力流と壁(%d × %d)' % (nxw, nyw), '(f) D1, D2: gravity current and wall (%d × %d)' % (nxw, nyw)))
    F.note(f, 0.2, crest + 2.25, T('D1 堤防 bank0 = %.0f m(堤内地の地盤から)\nD2 海岸堤防 seawall0 = %.0f m(絶対標高)'
                                   % (num('bank0', p), num('seawall0', 'param_wall_sea.txt')),
                                   'D1 levee bank0 = %.0f m (above the landside ground)\nD2 seawall seawall0 = %.0f m (absolute)'
                                   % (num('bank0', p), num('seawall0', 'param_wall_sea.txt'))),
           ha='left', va='top', fontsize=7.5)

    # (g) B の断面(Run.sh では回さない)
    p = 'param_sea.txt'
    nxb, nyb, dxb = grid(p)
    zb, sdb, syb, tide = num('z0', p), num('sd0', p), num('sy0', p), num('ti0', p)
    baseb = zb - sdb
    nsea = int(data('sw.txt')[0].sum())
    xs0 = nsea * dxb
    F.rect(g, 0, baseb - 0.4, nxb * dxb, 0.4, BELOW)
    F.rect(g, xs0, baseb, nxb * dxb - xs0, sdb, SOIL)
    F.rect(g, 0, baseb, xs0, tide - baseb, SALT, zorder=2, hatch='////', ec='white', lw=0)
    g.plot([xs0, nxb * dxb], [zb, zb], color=F.GROUND_LINE, lw=0.9, zorder=4)
    g.plot([0, nxb * dxb], [baseb, baseb], color=F.GROUND_LINE, lw=0.9, zorder=4)
    g.plot([xs0, nxb * dxb], [tide, tide], color=F.THEORY, ls='--', lw=1.2, zorder=5)
    F.label(g, nxb * dxb - 0.5, tide + 0.08, T('平衡(解析): η = ζ = 潮位 %.1f m、Hg = Hgs = %.1f × %.1f = %.1f m'
                                              % (tide, syb, tide - baseb, syb * (tide - baseb)),
                                              'equilibrium (analytical): η = ζ = tide %.1f m, Hg = Hgs = %.1f × %.1f = %.1f m'
                                              % (tide, syb, tide - baseb, syb * (tide - baseb))),
            ha='right', va='bottom')
    F.label(g, xs0 / 2, baseb + 0.3, T('海\n潮位\n%.1f m' % tide, 'sea\ntide\n%.1f m' % tide), ha='center', va='bottom',
            color='white', bbox=dict(fc=SALT, ec='none', pad=0.4))
    F.label(g, (xs0 + nxb * dxb) / 2, baseb + 0.6, T('陸の帯水層: 初めは空、乾いた地表 z = %.0f m、土層厚 %.0f m、sy = %.1f'
                                                   % (zb, sdb, syb),
                                                   'land aquifer: initially empty, dry surface z = %.0f m, soil depth %.0f m, sy = %.1f'
                                                   % (zb, sdb, syb)),
            ha='center', va='bottom', bbox=dict(fc=SOIL, ec='none', pad=0.5))
    F.arrow(g, (xs0 + 0.3, -1.0), (xs0 + 6.0, -1.0), color=F.FLOW, lw=1.4)
    F.note(g, xs0 + 6.3, -1.0, T('塩水が浸入', 'salt intrudes'), ha='left', va='center')
    walls(g, nxb * dxb, nxb * dxb, baseb - 0.4, zb + 0.3)
    g.set_xlim(-0.6, nxb * dxb + 0.6)
    g.set_ylim(baseb - 0.4, zb + 0.45)
    g.set_xlabel('x (m)')
    g.set_ylabel('z (m)')
    g.set_title(T('(g) B: 海水浸入の平衡(%d × %d、Run.sh では回さない。./Run_sea.sh)' % (nxb, nyb),
                  '(g) B: equilibrium of seawater intrusion (%d × %d; not run by Run.sh: ./Run_sea.sh)' % (nxb, nyb)))

    # 凡例
    leg.axis('off')
    handles = [Patch(color=SALT, label=T('塩水(地表・地下・海)', 'salt water (surface, subsurface, sea)')),
               Patch(color=FRESH, label=T('淡水', 'fresh water')),
               Patch(color=SOIL, label=T('水のない土層', 'soil without water')),
               Patch(color=BELOW, label=T('帯水層の底より下(不透水)', 'below the aquifer base (impermeable)')),
               Line2D([], [], color=F.WALL, lw=2.4, label=T('壁(閉じた境界・堤防)', 'wall (closed boundary, levee)')),
               Line2D([], [], color=F.THEORY, ls='--', lw=1.2, label=T('解析的な終状態', 'analytical final state'))]
    leg.legend(handles=handles, loc='center left', fontsize=8.5, handlelength=2.2, borderaxespad=0)
    return F.save(fig, 'setup.webp')


def result_a():
    fig = F.plt.figure(figsize=(11.0, 8.2))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.45, 1.0], hspace=0.38, wspace=0.38 if F.EN else 0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[0, 1])
    d = fig.add_subplot(gs[1, 1])

    # (a)(b) A の塩水層厚
    nx, ny, dx = grid('param.txt')
    xc = (np.arange(nx) + 0.5) * dx
    nsalt = int((data('hss0.txt')[0] > 0).sum())
    hinf = nsalt * data('hss0.txt').max() / nx
    fr = frames('result')
    hmax = 0.0
    for n, (k, t) in enumerate(fr):
        hss = np.loadtxt(os.path.join('result', 'Hss%04d.txt' % k))
        h = np.loadtxt(os.path.join('result', 'H%04d.txt' % k))
        hmax = max(hmax, np.max(np.abs(h - np.loadtxt(os.path.join('result', 'H0000.txt')))))
        prof = hss.mean(axis=0)
        xs, vs = F.steps(xc, prof)
        a.plot(xs, vs, color=F.SERIES[n], lw=1.5, label='t = %.0f s' % t, zorder=3 + n)
        if t > 0:
            b.plot(xc, (prof - hinf) * 1000.0, color=F.SERIES[n], marker='o', ms=3.5, lw=1.0, label='t = %.0f s' % t)
    a.axhline(hinf, color=F.THEORY, ls='--', lw=1.1, label=T('終状態の解析値 %d/%d m' % (nsalt, nx), 'analytical final %d/%d m' % (nsalt, nx)),
              zorder=2)
    a.set_xlim(0, nx * dx)
    a.set_ylim(-0.05, 1.12)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('塩水層厚 Hss (m)(行の平均)', 'salt-layer thickness Hss (m) (row mean)'))
    a.legend(loc='upper right', ncol=2)
    F.grid(a)
    a.set_title(T('(a) A: 塩水層厚の東西分布', '(a) A: west–east profile of the salt-layer thickness'))
    F.note(a, 1.0, 0.03, T('300 s と 600 s はこの縮尺で重なる(差は (b))\nH は全セル・全出力で %.4f m のまま(最大の変化 %.1f m)'
                           % (num('h0'), hmax),
                           '300 s and 600 s overlap at this scale (difference in (b))\n'
                           'H stays %.4f m in every cell at every output (largest change %.1f m)' % (num('h0'), hmax)),
           ha='left', va='bottom')
    b.axhline(0.0, color=F.THEORY, ls='--', lw=1.1, label=T('解析値 %d/%d m' % (nsalt, nx), 'analytical %d/%d m' % (nsalt, nx)))
    b.set_xlim(0, nx * dx)
    b.set_ylim(-1.0, 1.0)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('Hss − %d/%d (mm)' % (nsalt, nx), 'Hss − %d/%d (mm)' % (nsalt, nx)))
    b.legend(loc='upper right', ncol=3)
    F.grid(b)
    F.note(b, 1.0, -0.93, T('出力(Hss*.txt)は 0.1 mm 刻み\n判定はしない(回帰は Log.txt だけを比べる)',
                            'the output (Hss*.txt) is in 0.1 mm steps\nnot judged (the regression compares Log.txt only)'),
           ha='left', va='bottom')
    b.set_title(T('(b) A: 解析値からのずれ(拡大)', '(b) A: departure from the analytical value (enlarged)'))

    # (c) C1 の柱
    s = state('save_exch_in', 'param_exch_in.txt')
    p = 'param_exch_in.txt'
    h0, hs0, sd, sy = num('h0', p), num('salt_hss0', p), num('sd0', p), num('sy0', p)
    vals = {T('初期', 'initial'): (h0 - hs0, hs0, 0.0, 0.0),
            T('計算 %.0f s' % num('tt', p), 'computed %.0f s' % num('tt', p)):
                (s['h'].mean() - s['hss'].mean(), s['hss'].mean(), s['hgs'].mean(), s['hg'].mean() - s['hgs'].mean())}
    for n, (lab, (fw, ss, gs_, gf)) in enumerate(vals.items()):
        c.bar(n, ss, 0.6, color=SALT, zorder=2)
        c.bar(n, fw, 0.6, bottom=ss, color=FRESH, zorder=2)
        c.bar(n, -gs_, 0.6, color=SALT, zorder=2)
        c.bar(n, -gf, 0.6, bottom=-gs_, color=FRESH, zorder=2)
        c.bar(n, -(sd * sy - gs_ - gf), 0.6, bottom=-(gs_ + gf), color=SOIL, zorder=1)
    ex = (h0 - sd * sy, hs0 - sd * sy, sd * sy)
    for y in (ex[0], ex[1], -ex[2]):
        c.plot([0.62, 1.38], [y, y], color=F.THEORY, ls='--', lw=1.1, zorder=4)
    F.label(c, 1.38, ex[0], 'H = %.1f' % ex[0], ha='left', va='center')
    F.label(c, 1.38, ex[1], 'Hss = %.1f' % ex[1], ha='left', va='center')
    F.label(c, 1.38, -ex[2], 'Hg = Hgs = %.1f' % ex[2], ha='left', va='center')
    c.axhline(0.0, color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.set_xticks(range(len(vals)))
    c.set_xticklabels(list(vals.keys()))
    c.set_xlim(-0.5, 2.25)
    c.set_ylim(-sd * sy - 0.08, h0 + 0.22)
    c.set_ylabel(T('水量 (m)(地表は上、地下は柱状換算で下)', 'water (m): surface up, subsurface down'))
    F.grid(c, axis='y')
    c.legend(handles=[Patch(color=SALT, label=T('塩水', 'salt water')), Patch(color=FRESH, label=T('淡水', 'fresh water')),
                      Patch(color=SOIL, label=T('土層の空き', 'empty soil')),
                      Line2D([], [], color=F.THEORY, ls='--', lw=1.1, label=T('解析的な終状態', 'analytical final state'))],
             loc='upper right', fontsize=7.5)
    c.set_title(T('(c) C1: 浸透の淡塩配分(全セルの平均)', '(c) C1: fresh/salt split of infiltration (mean of all cells)'))

    # (d) 全判定の値と許容
    rows = checks()
    floor = 1e-18
    for n, (name, v, tol) in enumerate(rows):
        y = len(rows) - 1 - n
        F.rect(d, floor, y - 0.32, tol - floor, 0.64, F.BAND, zorder=0)
        d.plot([tol, tol], [y - 0.38, y + 0.38], color=F.TEXT2, lw=0.9, zorder=2)
        if v > 0:
            d.plot([v], [y], 'o', color=F.SERIES[0], ms=5, zorder=4)
        else:
            d.plot([floor * 3], [y], 'o', mfc='white', mec=F.SERIES[0], mew=1.2, ms=5, zorder=4)
        d.text(1.03, y, sci(v, 1) if v > 0 else T('0(一致)', '0 (exact)'), transform=d.get_yaxis_transform(),
               ha='left', va='center', fontsize=7.5, color=F.TEXT)
        d.text(1.22, y, '< ' + sci(tol, 0), transform=d.get_yaxis_transform(), ha='left', va='center', fontsize=7.5,
               color=F.TEXT2)
    d.text(1.03, len(rows) - 0.35, T('計算', 'computed'), transform=d.get_yaxis_transform(), ha='left', va='bottom',
           fontsize=7.5, color=F.TEXT)
    d.text(1.22, len(rows) - 0.35, T('許容', 'tolerance'), transform=d.get_yaxis_transform(), ha='left', va='bottom',
           fontsize=7.5, color=F.TEXT2)
    d.set_xscale('log')
    d.set_xlim(floor, 3.0)
    d.set_ylim(-0.7, len(rows) - 0.3)
    d.set_yticks(range(len(rows)))
    d.set_yticklabels([r[0] for r in rows][::-1], fontsize=7.5)
    d.set_xlabel(T('判定の量(許容より小さければ合格)', 'checked quantity (passes if below the tolerance)'))
    F.grid(d, axis='x')
    d.legend(handles=[Patch(color=F.BAND, label=T('許容(縦の線が上限)', 'tolerance (vertical line = limit)')),
                      Line2D([], [], color=F.SERIES[0], marker='o', ls='none', ms=5, label=T('計算', 'computed'))],
             loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=7.5)
    d.set_title(T('(d) C1〜C4・D1・D2 の判定の値', '(d) checked values of C1–C4, D1, D2'), pad=22)
    return F.save(fig, 'salt.webp')


def result_exch():
    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.6, 1.0], hspace=0.36, wspace=0.24)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[0, 1])
    d = fig.add_subplot(gs[1, 1])
    path = 'param_exch_out.txt'
    nx, ny, dx = grid(path)
    sy = num('sy0', path)
    jm = ny // 2
    xc = (np.arange(nx) + 0.5) * dx
    tt = num('tt', path)
    S = {tag: state('save_' + dd, 'param_' + dd + '.txt') for tag, dd, _ in EXCH}

    def section(ax, s, fill=True):
        z, base = s['z'][jm], s['z'][jm] - s['sd'][jm]
        xs, zs = F.steps(xc, z)
        bs = F.steps(xc, base)[1]
        zmin = base.min() - 0.25
        ax.fill_between(xs, zmin, bs, color=BELOW, lw=0, zorder=1)
        ax.fill_between(xs, bs, zs, color=SOIL, lw=0, zorder=1)
        ax.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
        ax.plot(xs, bs, color=F.GROUND_LINE, lw=0.9, zorder=3)
        if fill:
            eta = F.steps(xc, base + s['hg'][jm] / sy)[1]
            zeta = F.steps(xc, base + s['hgs'][jm] / sy)[1]
            ax.fill_between(xs, bs, zeta, color=SALT, lw=0, zorder=2)
            ax.fill_between(xs, zeta, eta, color=FRESH, lw=0, zorder=2)
            surf = F.steps(xc, z + s['h'][jm])[1]
            salt = F.steps(xc, z + s['hss'][jm])[1]
            wet = surf > zs + 1e-3
            ax.fill_between(xs, zs, salt, where=wet, color=SALT, lw=0, zorder=2)
            ax.fill_between(xs, salt, surf, where=wet, color=FRESH, lw=0, zorder=2)
            ax.plot(xs, np.where(wet, surf, np.nan), color=F.WATER_LINE, lw=1.1, zorder=4)
        walls(ax, 0, nx * dx, zmin, 1.15)
        ax.set_xlim(-1.0, nx * dx + 1.0)
        ax.set_ylim(zmin, 1.2)
        ax.set_xlabel('x (m)')
        ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
        return z, base

    # (a) C2 の終状態
    z, base = section(a, S['C2'])
    pond = S['C2']['z'] < -0.25
    hp = S['C2']['h'][pond].mean()
    a.annotate(T('窪地の水 %.4f m(Hss/H = %.5f)' % (hp, pond_frac(S['C2'])),
                 'pond water %.4f m (Hss/H = %.5f)' % (hp, pond_frac(S['C2']))),
               xy=(37, -0.5 + hp / 2), xytext=(39.5, 0.62), ha='right', va='bottom', fontsize=8, color=F.TEXT,
               bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85),
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8), zorder=10)
    F.label(a, 12, 0.3, T('帯水層は全層が塩水のまま(η = ζ)', 'the aquifer stays all salt (η = ζ)'), ha='center', va='bottom')
    F.arrow(a, (24, -0.55), (33, -0.62), color='white', lw=1.4)
    a.set_title(T('(a) C2: %.0f s の縦断(真ん中の行。C3 は 0.1 mm 以内で同じ)' % tt,
                  '(a) C2: section at %.0f s (middle row; C3 is the same within 0.1 mm)' % tt))

    # (b) C4a・C4b の終状態
    section(b, S['C4b'], fill=False)
    for n, tag in enumerate(('C4a', 'C4b')):
        s = S[tag]
        bse = s['z'][jm] - s['sd'][jm]
        xs, zeta = F.steps(xc, bse + s['hgs'][jm] / sy)
        eta = F.steps(xc, bse + s['hg'][jm] / sy)[1]
        b.plot(xs, zeta, color=F.SERIES[n], lw=1.6, zorder=5)
        b.plot(xs, eta, color=F.SERIES[n], lw=1.0, ls=':', zorder=5)
        zs = F.steps(xc, s['z'][jm])[1]
        surf = F.steps(xc, s['z'][jm] + s['h'][jm])[1]
        salt = F.steps(xc, s['z'][jm] + s['hss'][jm])[1]
        inpond = (surf > zs + 1e-3) & (zs < -0.25)
        b.plot(xs, np.where(inpond, salt, np.nan), color=F.SERIES[n], lw=1.6, ls='--', zorder=5)
        if n == 1:
            wet_all = surf > zs + 1e-3
            b.fill_between(xs, zs, surf, where=wet_all, color=FRESH, lw=0, zorder=2)
            b.plot(xs, np.where(wet_all, surf, np.nan), color=F.WATER_LINE, lw=1.1, zorder=4)
            lvl = s['z'][jm][-1] + s['h'][jm][-1]
            F.label(b, 30, lvl + 0.04, T('水面 %.3f m(斜面の下部も湛水)' % lvl, 'water surface %.3f m (lower slope flooded)' % lvl),
                    ha='center', va='bottom')
    xp = float(np.min(xc[S['C4b']['z'][jm] < -0.25])) - dx / 2
    F.dim(b, (xp, -1.13), (nx * dx, -1.13), T('判定の窪地', 'pond of the criteria'))
    b.legend(handles=[Line2D([], [], color=F.SERIES[0], lw=1.6, label='C4a(f_salt_exch = 1)' if not F.EN else 'C4a (f_salt_exch = 1)'),
                      Line2D([], [], color=F.SERIES[1], lw=1.6, label='C4b(f_salt_exch = 2)' if not F.EN else 'C4b (f_salt_exch = 2)'),
                      Line2D([], [], color=F.TEXT2, lw=1.6, label=T('地下の界面 ζ', 'subsurface interface ζ')),
                      Line2D([], [], color=F.TEXT2, lw=1.0, ls=':', label=T('地下水位 η', 'water table η')),
                      Line2D([], [], color=F.TEXT2, lw=1.6, ls='--', label=T('窪地の塩水の上面', 'top of the salt in the pond'))],
             loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=5, fontsize=7.5, handlelength=2.2, columnspacing=1.2)
    b.set_title(T('(b) C4a・C4b: %.0f s の縦断(真ん中の行)' % tt, '(b) C4a, C4b: section at %.0f s (middle row)' % tt))

    # (c) 窪地の塩水割合(上: C2・C3 と許容、下: C4a・C4b の比較)
    c.remove()
    sub = gs[0, 1].subgridspec(2, 1, height_ratios=[1.0, 1.25], hspace=0.12)
    c1 = fig.add_subplot(sub[0])
    c2 = fig.add_subplot(sub[1])
    tags = [t for t, _, _ in EXCH]
    fr = {t: pond_frac(S[t]) for t in tags}
    F.band(c1, 0.99, 1.0, label=T('許容 Hss/H ≥ 0.99', 'tolerance Hss/H ≥ 0.99'))
    for n, t in enumerate(tags):
        ax = c1 if t in ('C2', 'C3') else c2
        ax.plot([n], [fr[t]], 'o', color=F.SERIES[0], ms=6, zorder=4)
        ax.text(n + 0.12, fr[t], '%.5f' % fr[t] if t in ('C2', 'C3') else '%.4f' % fr[t], ha='left', va='center',
                fontsize=7.5, color=F.TEXT)
    c1.set_ylim(0.986, 1.0015)
    top = 1.6 * fr['C4b']
    c2.set_ylim(-0.1 * top, top)
    for ax in (c1, c2):
        ax.set_xlim(-0.5, len(tags) - 0.4)
        ax.set_xticks(range(len(tags)))
        F.grid(ax, axis='y')
    c1.set_xticklabels([])
    c1.spines['bottom'].set_visible(False)
    c1.tick_params(axis='x', length=0)
    c2.set_xticklabels(tags)
    c2.annotate('', xy=(3, fr['C4b'] + 0.15 * top), xytext=(2, fr['C4a'] + 0.15 * top),
                arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.9, mutation_scale=9))
    F.note(c2, 2.4, (fr['C4a'] + fr['C4b']) / 2 + 0.17 * top, T('C4b > C4a(判定 5)', 'C4b > C4a (criterion 5)'),
           ha='right', va='bottom')
    c1.legend(loc='lower right', fontsize=7.5)
    c2.set_ylabel(T('窪地の水の Hss/H', 'Hss/H of the pond water'))
    c2.yaxis.set_label_coords(-0.21, 1.1)
    c1.set_title(T('(c) 窪地(z = −0.5 m)の塩水割合(%.0f s)' % tt, '(c) salt fraction in the pond (z = −0.5 m) at %.0f s' % tt))

    # (d) 地表の塩水の体積の時系列(C4a・C4b は桁が違うので、中の小さい図に描く)
    ins = d.inset_axes([0.56, 0.13, 0.40, 0.33])
    for n, (tag, dd, _) in enumerate(EXCH):
        lg = ledger('result_' + dd)
        (d if tag in ('C2', 'C3') else ins).plot(lg['time_s'] / 3600.0, lg['vol_surf_m3'], color=F.SERIES[n], lw=1.4,
                                                 ls='--' if tag == 'C3' else '-', label=tag)
    for ax in (d, ins):
        ax.set_xlim(0, tt / 3600.0)
        ax.set_ylim(0, None)
    ins.tick_params(labelsize=7)
    ins.legend(loc='upper left', fontsize=7)
    F.grid(ins)
    d.set_xlabel(T('時刻 (h)', 'time (h)'))
    d.set_ylabel(T('地表の塩水の体積 (m³)(salt.csv)', 'surface salt volume (m³) (salt.csv)'))
    d.legend(loc='upper left')
    F.grid(d)
    d.set_title(T('(d) 窪地へ湧いた塩水(地表の塩水層の体積)', '(d) salt seeped into the pond (surface salt-layer volume)'))
    return F.save(fig, 'salt_exch.webp')


if __name__ == '__main__':
    setup()
    result_a()
    result_exch()
