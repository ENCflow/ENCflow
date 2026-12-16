#!/usr/bin/env python3
"""test/glacier の図(./Run.sh の後に回す)。

    python3 Fig.py        # figs/ に日本語版
    python3 Fig.py en     # en/figs/ に英語版

- figs/setup.webp     : 配置図。(a)(b) Halfar ドームの断面と平面(扇形の分け方)、(c) 円錐山体(構成 2・3・4。
                       判定の円周)、(d)(e) V 字谷の横断面と平面(構成 5。平均する列の範囲)、(f) 0° と 45° の谷(構成 7)
- figs/halfar.webp    : Halfar ドーム(構成 1 と 4 近傍の構成 6)。半径方向の氷厚と相似解、誤差の分布、誤差と半径、
                       扇形の氷の体積比の解析解との差(許容 ±2 %)
- figs/cirque.webp    : カール形成スモークテスト(構成 2)。最終の氷厚と地形変化の分布と、山頂からの距離との関係
- figs/avalanche.webp : 雪崩再配分の等方性(構成 4)。1 日後の SWE、円周上の SWE、円周ごとの変動係数(許容 0.08)
- figs/lc.webp        : 侵食の結合長 gl_lc(構成 5)。谷の横断面、谷を横切る侵食の形、格子の差(相対 L1)
- figs/chan.webp      : 谷の氷の流れの向きによる差(構成 7)。45° の 3 本の谷の最終の氷厚、谷に沿う氷厚の分布、
                       重心の移動の比 R(許容の幅つき)

数値は入力のデータ(data/)・結果(result*/)・param*.txt と、Check_*.py・Make_input.py の定数(ast で読む。
これらのスクリプトは import すると動くので import しない)から取る。
"""
import ast
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Rectangle, Wedge  # noqa: E402

ICE = '#d7e9f7'        # 氷(配置図)
ICE_LINE = '#5b8fc7'   # 氷の面(配置図)


def path(*p):
    return os.path.join(HERE, *p)


def mat(p):
    return np.loadtxt(path(p))


def consts(name):
    """スクリプトの最上位の代入のうち、値が定数のもの(後の代入が勝つ)。"""
    out = {}
    for node in ast.parse(open(path(name), encoding='utf-8').read()).body:
        if not isinstance(node, ast.Assign):
            continue
        try:
            val = ast.literal_eval(node.value)
        except (ValueError, SyntaxError):
            continue
        for tg in node.targets:
            if isinstance(tg, ast.Name):
                out[tg.id] = val
            elif isinstance(tg, ast.Tuple) and isinstance(val, tuple):
                for e, v in zip(tg.elts, val):
                    out[e.id] = v
    return out


def nml(pfile, key):
    m = re.search(r'^\s*%s\s*=\s*([^!\n]+)' % key, open(path(pfile), encoding='utf-8').read(), re.M)
    return float(m.group(1).strip().strip("'\""))


CH = consts('Check_halfar.py')
CA = consts('Check_ava.py')
CL = consts('Check_lc.py')
CC = consts('Check_chan.py')
MI = consts('Make_input.py')

# ---------------- Halfar の相似解(Check_halfar.py と同じ式・定数)----------------
N1, D1, IC1 = CH['NX'], CH['DX'], CH['IC']
H0, R0 = CH['H0'], CH['R0']
YR_S = 365.25 * 86400.0
GAM = 2.0 * (CH['A_YR'] / YR_S) * (CH['RHOI'] * CH['GG']) ** 3 / 5.0
T0 = (7.0 / 4.0) ** 3 * R0 ** 4 / H0 ** 7 / (18.0 * GAM)
TF = T0 + CH['TT'] * CH['MORFAC']
RF = R0 * (TF / T0) ** (1.0 / 18.0)      # t_fin の相似解の縁の半径
X1 = (np.arange(N1) + 0.5) * D1 - (IC1 - 0.5) * D1


def halfar(r, t):
    s = (T0 / t) ** (1.0 / 18.0) * np.asarray(r, float) / R0
    return np.where(s < 1.0, H0 * (T0 / t) ** (1.0 / 9.0) * np.clip(1.0 - s ** (4.0 / 3.0), 0.0, None) ** (3.0 / 7.0),
                    0.0)


def sectors(n, d, c):
    """Check_halfar.py (4) と同じ扇形の分け方(axis / diag / None)。c は中心セルの 0 始まりの番号。"""
    xx = (np.arange(n) - c) * d
    X, Y = np.meshgrid(xx, xx)
    th = np.degrees(np.arctan2(Y, X)) % 90.0
    sec = np.where((th < 22.5) | (th > 67.5), 1, 2)
    sec[(X == 0) & (Y == 0)] = 0
    return X, Y, sec


# ---------------- 円錐(構成 2・3・4)----------------
N2 = CA['NX']
D2 = CA['DX']
C2 = CA['IC'] - 1
ZTOP, SLOPE = MI['ZTOP'], MI['SLOPE']


def at(a, x, y):
    """Check_ava.py と同じ双一次補間(セル番号の座標、0 始まり)"""
    i0, j0 = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - i0, y - j0
    return (a[j0, i0] * (1 - fx) * (1 - fy) + a[j0, i0 + 1] * fx * (1 - fy)
            + a[j0 + 1, i0] * (1 - fx) * fy + a[j0 + 1, i0 + 1] * fx * fy)


def ring(a, r, step=0.5):
    az = np.arange(0.0, 360.0, step)
    v = np.array([at(a, C2 + r / D2 * math.cos(math.radians(t)), C2 + r / D2 * math.sin(math.radians(t))) for t in az])
    return az, v


# ---------------- V 字谷(構成 5)----------------
LX5, LY5 = MI['LX'], MI['LY']
VSLOPE, WALL, HICE = MI['VSLOPE'], MI['WALL'], MI['HICE']
XSEL = CL['XSEL']


def lc_profile(case):
    dx = CL['CASES'][case]
    z0 = mat('result_%s/Z0000.txt' % case)
    z1 = mat('result_%s/Z9998.txt' % case)
    hi = mat('result_%s/Hi9998.txt' % case)
    xs = (np.arange(z0.shape[1]) + 0.5) * dx
    sel = (xs >= XSEL[0]) & (xs <= XSEL[1])
    y = (np.arange(z0.shape[0]) + 0.5) * dx - LY5 / 2.0
    return y, (z1 - z0)[:, sel].mean(axis=1), hi[:, sel].mean(axis=1), dx


def rel_l1(a, b):
    return np.abs(a - b).sum() / np.abs(a).sum()


def coarsen(p):
    return 0.5 * (p[0::2] + p[1::2])


def half_width(p, dx):
    return np.count_nonzero(p < 0.5 * p.min()) * dx


def flatness(p, h):
    return p[h > 1.0].mean() / p.min()


# ---------------- 谷(構成 7)----------------
D7 = CC['DX']


def chan(tag):
    h0 = mat('result_%s/Hi0000.txt' % tag)
    h1 = mat('result_%s/Hi9998.txt' % tag)
    ny, nx = h0.shape
    jj, ii = np.mgrid[1:ny + 1, 1:nx + 1]
    if CC['CASES'][tag] == '0':
        s = (ii - 0.5) * D7
    else:
        s = (ii + jj - 1) * D7 / math.sqrt(2.0)
    return h0, h1, s


def centroid(h, s):
    return (h * s).sum() / h.sum()


def along(h, s, inval):
    """谷のセル(inval)の氷厚を、谷に沿う座標 s の同じ値ごとに平均する。"""
    keys = np.unique(np.round(s[inval], 6))
    return keys, np.array([h[inval & (np.abs(s - k) < 1e-6)].mean() for k in keys])


def stotal(log):
    v = []
    for line in open(path(log), encoding='utf-8', errors='replace'):
        w = line.split()
        if len(w) >= 5 and ':' in w[0] and w[1].endswith('%'):
            try:
                v.append(float(w[4]))
            except ValueError:
                pass
    return v


def plan_axes(ax, lx, ly, unit=1000.0):
    ax.set_xlim(0, lx / unit)
    ax.set_ylim(0, ly / unit)
    ax.set_aspect('equal')
    ax.set_xlabel('x (km)')
    ax.set_ylabel('y (km)')


# =====================================================================
def setup():
    fig = plt.figure(figsize=(11.0, 7.9))
    gs = fig.add_gridspec(2, 3, hspace=0.42, wspace=0.34)

    # (a) Halfar の断面
    ax = fig.add_subplot(gs[0, 0])
    hi0 = mat('result/Hi0000.txt')
    xs, hs = F.steps(X1, hi0[IC1 - 1])
    ax.fill_between(xs, 0.0, hs, color=ICE, lw=0, label=T('初期の氷(t = t$_0$ の相似解)', 'initial ice (similarity solution at t = t$_0$)'))
    ax.plot(xs, hs, color=ICE_LINE, lw=1.0)
    xf = np.linspace(-800, 800, 801)
    ax.plot(xf, halfar(np.abs(xf), TF), color=F.THEORY, lw=1.1, ls='--',
            label=T('相似解 t = t$_0$ + %.0f 日' % (CH['TT'] * CH['MORFAC'] / 86400.0),
                    'similarity solution at t = t$_0$ + %.0f days' % (CH['TT'] * CH['MORFAC'] / 86400.0)))
    F.rect(ax, -800, -120, 1600, 120, F.GROUND, zorder=0)
    ax.axhline(0.0, color=F.GROUND_LINE, lw=0.8)
    F.dim(ax, (0.0, 0.0), (0.0, H0), 'H$_0$ = %.0f m' % H0, offset=(150, 25))
    F.dim(ax, (0.0, -40.0), (R0, -40.0), 'R$_0$ = %.0f m' % R0)
    F.dim(ax, (0.0, -88.0), (RF, -88.0), T('縁 %.0f m(t$_{fin}$)' % RF, 'margin %.0f m (t$_{fin}$)' % RF))
    ax.set_xlim(-800, 800)
    ax.set_ylim(-120, 300)
    ax.set_xlabel(T('中心からの距離 x − x$_c$ (m)', 'distance from the centre x − x$_c$ (m)'))
    ax.set_ylabel(T('高さ (m)', 'height (m)'))
    ax.set_title(T('(a) 構成 1・6: Halfar ドームの断面', '(a) Configs 1, 6: Halfar dome section'))
    ax.legend(loc='upper left', fontsize=7.5)
    F.label(ax, -785, -112, T('平坦床、−30 ℃\nΔx = %.0f m(%d × %d)' % (D1, N1, N1),
                              'flat bed, −30 °C\nΔx = %.0f m (%d × %d)' % (D1, N1, N1)), ha='left', va='bottom',
            fontsize=7)

    # (b) Halfar の平面と扇形
    ax = fig.add_subplot(gs[0, 1])
    half = N1 * D1 / 2.0
    for k in range(4):
        ax.add_patch(Wedge((0, 0), half * 1.5, 22.5 + 90 * k, 67.5 + 90 * k, color=F.WINDOW, lw=0, zorder=0))
    lev = [1, 50, 100, 150, 200]
    cs = ax.contour(X1, X1, hi0, levels=lev[:-1], colors=ICE_LINE, linewidths=0.8)
    ax.clabel(cs, fmt='%d m', fontsize=6.5)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        ax.plot([0, half * 1.5 * math.cos(a)], [0, half * 1.5 * math.sin(a)], color=F.TEXT2, lw=0.6, ls=':')
    ax.add_patch(Circle((0, 0), RF, fill=False, ec=F.THEORY, lw=1.0, ls='--'))
    F.probe(ax, 0, 0)
    F.label(ax, 520, 520, T('斜めの扇形', 'diagonal\nsector'), ha='center', va='center')
    F.label(ax, 600, 90, T('軸の扇形', 'axis sector'), ha='center', va='center')
    F.label(ax, -470, -700, T('相似解の縁 (t$_{fin}$)', 'similarity margin (t$_{fin}$)'), ha='center', va='center')
    F.label(ax, 30, -60, T('中心セル', 'centre cell'), ha='left', va='top')
    ax.set_xlim(-half, half)
    ax.set_ylim(-half, half)
    ax.set_aspect('equal')
    ax.set_xlabel('x − x$_c$ (m)')
    ax.set_ylabel('y − y$_c$ (m)')
    ax.set_title(T('(b) 初期の氷厚と判定 (4) の扇形', '(b) Initial ice and the sectors of check (4)'))

    # (c) 円錐
    ax = fig.add_subplot(gs[0, 2])
    zc = mat('data/zcone.txt')
    xc = (np.arange(N2) + 0.5) * D2 / 1000.0
    L2 = N2 * D2 / 1000.0
    flat = np.ma.masked_where(zc > 0.0, np.ones_like(zc))
    ax.imshow(flat, origin='upper', extent=[0, L2, 0, L2], cmap=matplotlib_cmap(F.GROUND), vmin=0, vmax=1)
    cs = ax.contour(xc, xc[::-1], zc, levels=np.arange(100, 900, 100), colors=F.GROUND_LINE, linewidths=0.5)
    ax.clabel(cs, levels=[200, 400, 600, 800], fmt='%d', fontsize=6.5)
    cx = (C2 + 0.5) * D2 / 1000.0
    for r in CA['RINGS']:
        ax.add_patch(Circle((cx, cx), r / 1000.0, fill=False, ec=F.SERIES[0], lw=0.9))
    ax.add_patch(Circle((cx, cx), 0.4, fill=False, ec=F.SERIES[0], lw=0.9, ls='--'))
    t0c = nml('param_cirque.txt', 'temp0')
    lapse = nml('param_cirque.txt', 'temp_lapse') / 100.0
    z0c = t0c / lapse
    ax.add_patch(Circle((cx, cx), (ZTOP - z0c) / SLOPE / 1000.0, fill=False, ec=F.TEXT2, lw=0.8, ls=':'))
    F.probe(ax, cx, cx)
    F.label(ax, cx + 0.95, cx - 1.45, T('判定の円周\n800〜1600 m', 'check rings\n800–1600 m'), ha='center', va='center',
            fontsize=7.5)
    F.label(ax, cx, cx + 0.12, '400 m', ha='center', va='bottom', fontsize=7)
    F.label(ax, 0.35, 0.22, T('平地 z = 0', 'flat z = 0'), ha='left', va='bottom', fontsize=7)
    F.label(ax, 3.55, 3.75, T('0 ℃(z = %.0f m、構成 2・3)' % z0c, '0 °C (z = %.0f m, configs 2, 3)' % z0c),
            ha='right', va='center', fontsize=7)
    F.dim(ax, (0.0, -0.32), (L2, -0.32), '%.2f km (%d × %.0f m)' % (L2, N2, D2), offset=(0, 0))
    ax.set_xlim(0, L2)
    ax.set_ylim(-0.5, L2)
    ax.set_aspect('equal')
    ax.set_xlabel('x (km)')
    ax.set_ylabel('y (km)')
    ax.set_title(T('(c) 構成 2・3・4: 円錐山体 z (m)', '(c) Configs 2, 3, 4: conical mountain z (m)'))

    # (d) V 字谷の横断面
    ax = fig.add_subplot(gs[1, 0])
    for case, ls, col in (('lc2', '-', F.GROUND_LINE), ('lc', '--', F.TEXT2)):
        dx = CL['CASES'][case]
        z0 = mat('result_%s/Z0000.txt' % case)
        h0 = mat('result_%s/Hi0000.txt' % case)
        xs_ = (np.arange(z0.shape[1]) + 0.5) * dx
        sel = (xs_ >= XSEL[0]) & (xs_ <= XSEL[1])
        y = (np.arange(z0.shape[0]) + 0.5) * dx - LY5 / 2.0
        zb = z0[:, sel].mean(axis=1)
        zb = zb - zb.min() + WALL * dx / 2.0
        yy, zz = F.steps(y, zb)
        yy, hh = F.steps(y, h0[:, sel].mean(axis=1))
        if case == 'lc2':
            ax.fill_between(yy, -60, zz, color=F.GROUND, lw=0)
            ax.fill_between(yy, zz, zz + hh, where=hh > 0, color=ICE, lw=0,
                            label=T('初期の氷(Δx = 100 m)', 'initial ice (Δx = 100 m)'))
        ax.plot(yy, zz, color=col, lw=0.9, ls=ls, label=T('岩盤 Δx = %.0f m' % dx, 'bed Δx = %.0f m' % dx))
    yv = np.linspace(-2000, 2000, 401)
    ax.plot(yv, WALL * np.abs(yv), color=F.THEORY, lw=0.6, ls=':')
    F.dim(ax, (0.0, 0.0), (0.0, HICE), '%.0f m' % HICE, offset=(170, 40))
    wi = HICE / WALL
    F.dim(ax, (-wi, HICE + 45), (wi, HICE + 45), T('氷の幅 %.0f m' % (2 * wi), 'ice width %.0f m' % (2 * wi)))
    F.label(ax, -1450, 250, T('谷壁の勾配 %.1f' % WALL, 'wall slope %.1f' % WALL), ha='center', va='center', fontsize=7.5)
    ax.set_xlim(-2000, 2000)
    ax.set_ylim(-60, 820)
    ax.set_xlabel(T('谷の軸からの距離 y (m)', 'distance from the valley axis y (m)'))
    ax.set_ylabel(T('谷底からの高さ (m)', 'height above the valley floor (m)'))
    ax.set_title(T('(d) 構成 5: V 字谷の横断面', '(d) Config 5: V-shaped valley section'))
    ax.legend(loc='upper center', fontsize=7)

    # (e) V 字谷の平面
    ax = fig.add_subplot(gs[1, 1])
    plan_axes(ax, LX5, LY5)
    F.rect(ax, 0, 0, LX5 / 1000, LY5 / 1000, F.HIGH, zorder=0)
    F.rect(ax, XSEL[0] / 1000, 0, (XSEL[1] - XSEL[0]) / 1000, LY5 / 1000, F.WINDOW, zorder=1)
    F.rect(ax, 0, (LY5 / 2 - wi) / 1000, LX5 / 1000, 2 * wi / 1000, ICE, zorder=2, alpha=0.9)
    ax.axhline(LY5 / 2000, color=F.TEXT2, lw=0.6, ls='-.')
    F.arrow(ax, (0.6, 2.0), (1.6, 2.0))
    F.label(ax, 0.15, 2.2, T('谷底の勾配 %.2f' % VSLOPE, 'floor slope %.2f' % VSLOPE), ha='left', va='bottom',
            fontsize=7.5)
    F.label(ax, 3.0, 3.5, T('Check_lc の平均\nx = %.0f〜%.0f km' % (XSEL[0] / 1000, XSEL[1] / 1000),
                            'Check_lc mean\nx = %.0f–%.0f km' % (XSEL[0] / 1000, XSEL[1] / 1000)),
            ha='center', va='center', fontsize=7.5)
    F.label(ax, 5.0, 2.0, T('氷', 'ice'), ha='center', va='center', fontsize=7.5)
    F.label(ax, 5.0, 0.7, T('谷壁', 'valley wall'), ha='center', va='center', fontsize=7.5)
    F.dim(ax, (0, -0.42), (LX5 / 1000, -0.42), '%.0f km' % (LX5 / 1000))
    ax.set_ylim(-0.65, LY5 / 1000)
    F.label(ax, 0.12, 0.18, T('Δx = 200 m(30 × 20)\nと 100 m(60 × 40)', 'Δx = 200 m (30 × 20)\nand 100 m (60 × 40)'),
            ha='left', va='bottom', fontsize=7)
    ax.set_title(T('(e) 構成 5: 平面(4 計算)', '(e) Config 5: plan (4 runs)'))

    # (f) 0° と 45° の谷
    sub = gs[1, 2].subgridspec(2, 1, height_ratios=[0.27, 1.0], hspace=0.55)
    for k, tag in enumerate(('ch0w3', 'ch45w3')):
        ax = fig.add_subplot(sub[k])
        z = mat('data/z%s.txt' % tag)
        h0 = mat('result_%s/Hi0000.txt' % tag)
        ny, nx = z.shape
        lx, ly = nx * D7 / 1000.0, ny * D7 / 1000.0
        jj, ii = np.mgrid[1:ny + 1, 1:nx + 1]
        if tag.startswith('ch0'):
            inval = np.abs(jj - 6) <= 1
        else:
            inval = np.abs(ii - jj) <= 1
        ax.imshow(np.where(inval, 0.0, 1.0), origin='upper', extent=[0, lx, 0, ly], cmap=matplotlib_cmap2(),
                  vmin=0, vmax=1)
        im = ax.imshow(np.ma.masked_where(h0 <= 0.0, h0), origin='upper', extent=[0, lx, 0, ly], cmap='Blues',
                       vmin=0, vmax=MI['HB'] * 1.05)
        if tag.startswith('ch0'):
            ax.set_title(T('(f) 構成 7: 0° と 45° の谷(3 本)', '(f) Config 7: 0° and 45° valleys (3 cells)'),
                         pad=12)
            F.arrow(ax, (2.0, 0.275), (2.8, 0.275), color=F.FLOW, lw=1.2)
            F.label(ax, 0.03, 0.03, '0°: 60 × 11', ha='left', va='bottom', fontsize=6.5)
        else:
            F.arrow(ax, (1.25, 0.95), (1.85, 0.35), color=F.FLOW, lw=1.2)
            F.label(ax, 1.45, 0.64, T('s(谷に沿う)', 's (along\nthe valley)'), ha='right', va='center', fontsize=7)
            F.label(ax, 0.05, 0.05, T('両側は +%.0f m の壁\n勾配 %.1f' % (MI['HW'], MI['ST']),
                                      'walls +%.0f m on both sides\nslope %.1f' % (MI['HW'], MI['ST'])),
                    ha='left', va='bottom', fontsize=7)
            F.note(ax, 0.02, ly + 0.03, T('45°: 44 × 44', '45°: 44 × 44'), va='bottom', fontsize=7)
            cb = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.03)
            cb.set_label(T('初期の氷厚 (m)', 'initial ice (m)'), fontsize=7.5)
            cb.ax.tick_params(labelsize=7)
        ax.set_xlim(0, lx)
        ax.set_ylim(0, ly)
        ax.set_aspect('equal')
        ax.tick_params(labelsize=7)
        if k == 1:
            ax.set_xlabel('x (km)')
            ax.set_ylabel('y (km)')
    F.save(fig, 'setup.webp')


def matplotlib_cmap(color):
    from matplotlib.colors import ListedColormap
    return ListedColormap(['white', color])


def matplotlib_cmap2():
    from matplotlib.colors import ListedColormap
    return ListedColormap([F.GROUND, F.HIGH])


# =====================================================================
def halfar_fig():
    X, Y, sec = sectors(N1, D1, IC1 - 1)
    R = np.hypot(X, Y)
    ana = halfar(R, TF)
    res = {}
    for d, log in (('result', 'Screen.log'), ('result_d4', 'Screen_d4.log')):
        hi = mat(d + '/Hi9998.txt')
        err = hi - ana
        rc = (hi[sec == 2].sum() / hi[sec == 1].sum()) / (ana[sec == 2].sum() / ana[sec == 1].sum()) - 1.0
        st = stotal(log)
        res[d] = dict(hi=hi, err=err, mean=np.abs(err).mean(), max=np.abs(err).max(),
                      ctr=abs(err[IC1 - 1, IC1 - 1]), iso=rc, vol=abs(st[-1] - st[0]) / abs(st[0]))
    lab = {'result': T('8 近傍の 9 点(構成 1。既定)', '8-neighbour 9-point (config 1, default)'),
           'result_d4': T('4 近傍(構成 6。対照)', '4 neighbours (config 6, control)')}

    fig, axs = F.figure(2, 2, width=11.0, height=8.2, gridspec_kw=dict(hspace=0.36, wspace=0.28))
    # (a) 半径と氷厚(格子軸の行・斜めの対角線)
    ax = axs[0, 0]
    rr = np.linspace(0, 700, 701)
    ax.plot(rr, halfar(rr, T0), color=F.TEXT2, lw=0.9, ls=':', label=T('初期 t$_0$', 'initial t$_0$'))
    ax.plot(rr, halfar(rr, TF), color=F.THEORY, lw=1.2, label=T('相似解 t$_{fin}$', 'similarity solution t$_{fin}$'))
    hi = res['result']['hi']
    axis = (np.abs(Y) < 1e-9) & (X > 0)
    diag = (np.abs(X - Y) < 1e-9) & (X > 0)
    ax.plot(R[axis], hi[axis], 'o', ms=3.4, color=F.SERIES[0], mfc='none', mew=0.9,
            label=T('構成 1: 格子軸の向き(中央の行)', 'config 1: grid-axis direction (centre row)'))
    ax.plot(R[diag], hi[diag], 's', ms=3.0, color=F.SERIES[1], mfc='none', mew=0.9,
            label=T('構成 1: 斜めの向き(対角線)', 'config 1: diagonal direction'))
    ax.set_xlim(0, 700)
    ax.set_ylim(0, 215)
    ax.set_xlabel(T('中心からの距離 r (m)', 'distance from the centre r (m)'))
    ax.set_ylabel(T('氷厚 H (m)', 'ice thickness H (m)'))
    ax.set_title(T('(a) 氷厚と相似解(t$_0$ = %.1f 日、t$_{fin}$ = %.2f t$_0$)' % (T0 / 86400, TF / T0),
                   '(a) Ice thickness vs similarity solution (t$_0$ = %.1f d, t$_{fin}$ = %.2f t$_0$)' % (T0 / 86400, TF / T0)))
    ax.legend(loc='lower left', fontsize=7.5)
    F.grid(ax)
    F.note(ax, 690, 205, T('中心: 解析 %.3f m、計算 %.3f m' % (float(halfar(0, TF)), hi[IC1 - 1, IC1 - 1]),
                           'centre: analytic %.3f m, computed %.3f m' % (float(halfar(0, TF)), hi[IC1 - 1, IC1 - 1])),
           ha='right', va='top')

    # (b) 誤差の分布(構成 1)
    ax = axs[0, 1]
    half = N1 * D1 / 2.0
    im = ax.imshow(res['result']['err'], origin='upper', extent=[-half, half, -half, half], cmap='RdBu_r',
                   vmin=-2.0, vmax=2.0)
    ax.add_patch(Circle((0, 0), RF, fill=False, ec=F.THEORY, lw=0.8, ls='--'))
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        ax.plot([0, half * 1.5 * math.cos(a)], [0, half * 1.5 * math.sin(a)], color=F.TEXT2, lw=0.5, ls=':')
    ax.set_xlim(-half, half)
    ax.set_ylim(-half, half)
    ax.set_aspect('equal')
    ax.set_xlabel('x − x$_c$ (m)')
    ax.set_ylabel('y − y$_c$ (m)')
    cb = fig.colorbar(im, ax=ax, shrink=0.85, extend='both')
    cb.set_label(T('計算 − 相似解 (m)', 'computed − similarity solution (m)'))
    ax.set_title(T('(b) 構成 1 の誤差(±2 m で切った色。縁は外れる)', '(b) Config 1 error (colours clipped at ±2 m)'))
    inner = R < RF - 2 * D1
    e = res['result']['err']
    F.note(ax, -half + 30, -half + 30, T('縁から 2 セルより内側: %.2f〜%+.2f m\n最大 |誤差| %.1f m(縁)'
                                         % (e[inner].min(), e[inner].max(), res['result']['max']),
                                         'inside 2 cells from the margin: %.2f to %+.2f m\nmax |error| %.1f m (margin)'
                                         % (e[inner].min(), e[inner].max(), res['result']['max'])),
           va='bottom', fontsize=7.5, bbox=dict(fc='white', ec='none', alpha=0.85, pad=1.5))

    # (c) 誤差と半径
    ax = axs[1, 0]
    short = {'result': T('構成 1(9 点)', 'config 1 (9-point)'), 'result_d4': T('構成 6(4 近傍)', 'config 6 (4 neighbours)')}
    for k, d in enumerate(('result', 'result_d4')):
        ax.plot(R.ravel(), res[d]['err'].ravel(), '.', ms=2.4 if k == 0 else 2.0, color=F.SERIES[k],
                alpha=0.7 if k == 0 else 0.55, label=short[d])
    ax.axvline(RF, color=F.THEORY, lw=0.8, ls='--')
    F.label(ax, RF - 8, 12.8, T('相似解の縁 %.0f m' % RF, 'similarity margin %.0f m' % RF), ha='right', va='top')
    ax.axhline(0.0, color=F.TEXT2, lw=0.6)
    ax.set_xlim(0, 1200)
    ax.set_ylim(-14, 14)
    ax.set_xlabel(T('中心からの距離 r (m)', 'distance from the centre r (m)'))
    ax.set_ylabel(T('計算 − 相似解 (m)', 'computed − similarity solution (m)'))
    ax.set_title(T('(c) 全セルの誤差(判定 (1)(2))', '(c) Error of all cells (checks (1), (2))'))
    ax.legend(loc='lower right', fontsize=7.5, markerscale=3)
    F.grid(ax)
    txt = [T('|誤差| の平均 / 最大 / 中心 (m)', 'mean / max / centre |error| (m)')]
    for d, nm in (('result', T('構成 1', 'config 1')), ('result_d4', T('構成 6', 'config 6'))):
        txt.append('%s: %.3f / %.2f / %.3f' % (nm, res[d]['mean'], res[d]['max'], res[d]['ctr']))
    txt.append(T('許容: < %.0f / < %.0f / < %.0f' % (CH['TOL_MEAN'], CH['TOL_MAX'], CH['TOL_CTR']),
                 'tolerance: < %.0f / < %.0f / < %.0f' % (CH['TOL_MEAN'], CH['TOL_MAX'], CH['TOL_CTR'])))
    F.note(ax, 1190, 13.3, '\n'.join(txt), ha='right', va='top', fontsize=7.5)

    # (d) 扇形の体積比
    ax = axs[1, 1]
    tol = 100 * CH['TOL_ISO']
    F.band(ax, -tol, tol, label=T('許容 ±%.0f %%' % tol, 'tolerance ±%.0f %%' % tol))
    for k, d in enumerate(('result', 'result_d4')):
        v = 100 * res[d]['iso']
        ax.plot([k], [v], 'o', ms=7, color=F.SERIES[k], label=lab[d])
        F.label(ax, k + 0.09, v, '%+.2f %%' % v, ha='left', va='center')
    ax.axhline(0.0, color=F.THEORY, lw=1.0)
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(-3.8, 3.0)
    ax.set_xticks([0, 1])
    ax.set_xticklabels([T('構成 1(9 点)', 'config 1 (9-point)'), T('構成 6(4 近傍)', 'config 6 (4 neighbours)')])
    ax.set_ylabel(T('(斜め/軸の体積比)/(解析解の比) − 1 (%)', '(diagonal/axis volume ratio) / analytic − 1 (%)'))
    ax.set_title(T('(d) 扇形の氷の体積比(判定 (4))', '(d) Ice volume ratio of the sectors (check (4))'))
    ax.legend(loc='lower center', fontsize=7.5)
    F.grid(ax, axis='y')
    F.note(ax, -0.55, 2.75, T('S$_{total}$ の相対変化: 構成 1 %.1e、構成 6 %.1e(許容 < %.0e)'
                              % (res['result']['vol'], res['result_d4']['vol'], CH['TOL_VOL']),
                              'relative change of S$_{total}$: config 1 %.1e, config 6 %.1e (tol. < %.0e)'
                              % (res['result']['vol'], res['result_d4']['vol'], CH['TOL_VOL'])),
           va='top', fontsize=7.5)
    F.save(fig, 'halfar.webp')


# =====================================================================
def cirque_fig():
    z0 = mat('result_cirque/Z0000.txt')
    z1 = mat('result_cirque/Z9998.txt')
    hi = mat('result_cirque/Hi9998.txt')
    dz = z1 - z0
    L2 = N2 * D2 / 1000.0
    X, Y, sec = sectors(N2, D2, C2)
    R = np.hypot(X, Y)
    fig, axs = F.figure(2, 2, width=11.0, height=8.0, gridspec_kw=dict(hspace=0.38, wspace=0.25))
    ax = axs[0, 0]
    im = ax.imshow(hi, origin='upper', extent=[0, L2, 0, L2], cmap='Blues', vmin=0, vmax=60)
    xc = (np.arange(N2) + 0.5) * D2 / 1000.0
    cs = ax.contour(xc, xc[::-1], z0, levels=[200, 400, 600, 800], colors=F.TEXT2, linewidths=0.5)
    ax.clabel(cs, fmt='%d', fontsize=6.5)
    cb = fig.colorbar(im, ax=ax, shrink=0.85, extend='max')
    cb.set_label(T('氷厚 Hi (m)', 'ice thickness Hi (m)'))
    ax.set_aspect('equal')
    ax.set_xlabel('x (km)')
    ax.set_ylabel('y (km)')
    ax.set_title(T('(a) 1 日後(地形時間 ×%.0f)の氷厚。線は初期の z (m)' % nml('param_cirque.txt', 'gl_morfac'),
                   '(a) Ice after 1 day (landform time ×%.0f); lines: initial z (m)' % nml('param_cirque.txt', 'gl_morfac')))
    ax = axs[0, 1]
    im = ax.imshow(dz * 1000.0, origin='upper', extent=[0, L2, 0, L2], cmap='OrRd_r', vmin=-13, vmax=0)
    cb = fig.colorbar(im, ax=ax, shrink=0.85)
    cb.set_label(T('地形変化 Z9998 − Z0000 (mm)', 'terrain change Z9998 − Z0000 (mm)'))
    ax.set_aspect('equal')
    ax.set_xlabel('x (km)')
    ax.set_ylabel('y (km)')
    ax.set_title(T('(b) 地形変化(侵食のみ。局所の τb、gl_lc = 0)', '(b) Terrain change (erosion only; local τb, gl_lc = 0)'))
    labs = (T('格子軸の扇形のセル', 'cells in the grid-axis sectors'), T('斜めの扇形のセル', 'cells in the diagonal sectors'))
    ax = axs[1, 0]
    for k in (1, 2):
        m = sec == k
        ax.plot(R[m] / 1000.0, hi[m], '.', ms=2.0, color=F.SERIES[k - 1], alpha=0.6, label=labs[k - 1])
    ax.axhline(1.0, color=F.TEXT2, lw=0.8, ls='--')
    F.label(ax, 0.05, 1.5, T('判定 (1): max Hi > 1 m', 'check (1): max Hi > 1 m'), ha='left', va='bottom')
    jm, im_ = np.unravel_index(np.argmax(hi), hi.shape)
    F.probe(ax, R[jm, im_] / 1000.0, hi[jm, im_])
    F.label(ax, R[jm, im_] / 1000.0 - 0.05, hi[jm, im_],
            T('最大 %.1f m(領域の縁のセル)' % hi.max(), 'max %.1f m (edge cells of the domain)' % hi.max()),
            ha='right', va='center')
    ax.set_xlim(0, 2.9)
    ax.set_ylim(0, 100)
    ax.set_xlabel(T('山頂からの距離 r (km)', 'distance from the summit r (km)'))
    ax.set_ylabel(T('氷厚 Hi (m)', 'ice thickness Hi (m)'))
    ax.set_title(T('(c) 氷厚と山頂からの距離', '(c) Ice thickness vs distance from the summit'))
    ax.legend(loc='upper left', fontsize=7.5, markerscale=3, bbox_to_anchor=(0.0, 0.9))
    F.grid(ax)
    ax = axs[1, 1]
    for k in (1, 2):
        m = sec == k
        ax.plot(R[m] / 1000.0, dz[m] * 1000.0, '.', ms=2.0, color=F.SERIES[k - 1], alpha=0.6, label=labs[k - 1])
    ax.axhline(-10.0, color=F.TEXT2, lw=0.8, ls='--')
    F.label(ax, 0.95, -9.75, T('判定 (2):\nmin dz < −10 mm', 'check (2):\nmin dz < −10 mm'), ha='left', va='bottom')
    jm, im_ = np.unravel_index(np.argmin(dz), dz.shape)
    F.probe(ax, R[jm, im_] / 1000.0, dz[jm, im_] * 1000.0)
    F.label(ax, R[jm, im_] / 1000.0 - 0.03, dz[jm, im_] * 1000.0 - 0.25, T('最小 %.1f mm' % (dz.min() * 1000),
                                                                       'min %.1f mm' % (dz.min() * 1000)),
            ha='right', va='top')
    ax.axhline(0.0, color=F.TEXT2, lw=0.6)
    F.note(ax, 2.85, -0.6, T('判定 (3): max dz = %.0f mm ≤ 0' % (dz.max() * 1000 + 0.0), 'check (3): max dz = %.0f mm ≤ 0'
                             % (dz.max() * 1000 + 0.0)), ha='right', va='top')
    ax.set_xlim(0, 2.9)
    ax.set_ylim(-14.6, 0.8)
    ax.set_xlabel(T('山頂からの距離 r (km)', 'distance from the summit r (km)'))
    ax.set_ylabel(T('地形変化 dz (mm)', 'terrain change dz (mm)'))
    ax.set_title(T('(d) 地形変化と山頂からの距離', '(d) Terrain change vs distance from the summit'))
    ax.legend(loc='lower right', fontsize=7.5, markerscale=3)
    F.grid(ax)
    F.save(fig, 'cirque.webp')


# =====================================================================
def avalanche_fig():
    sw = mat('result_ava/Sw9998.txt')
    L2 = N2 * D2 / 1000.0
    cx = (C2 + 0.5) * D2 / 1000.0
    fig, axs = F.figure(1, 3, width=11.0, height=4.1, gridspec_kw=dict(width_ratios=[1.15, 1.35, 0.75], wspace=0.42))
    ax = axs[0]
    im = ax.imshow(sw, origin='upper', extent=[0, L2, 0, L2], cmap='PuBu', vmin=0, vmax=2000)
    for r in CA['RINGS']:
        ax.add_patch(Circle((cx, cx), r / 1000.0, fill=False, ec=F.TEXT2, lw=0.5))
    ax.add_patch(Circle((cx, cx), 0.4, fill=False, ec=F.TEXT2, lw=0.5, ls='--'))
    fig.colorbar(im, ax=ax, shrink=0.75, extend='max', pad=0.04)
    ax.set_aspect('equal')
    ax.set_xlabel('x (km)')
    ax.set_ylabel('y (km)')
    ax.set_title(T('(a) 1 日後の SWE (mm)', '(a) SWE after 1 day (mm)'))
    ax = axs[1]
    cvs = []
    for k, r in enumerate(CA['RINGS']):
        az, v = ring(sw, r)
        cvs.append(v.std() / v.mean())
        ax.plot(az, v, lw=0.9, color=F.SERIES[k], label='r = %.0f m' % r)
    ax.set_xticks(range(0, 361, 45))
    ax.set_xlim(0, 360)
    ax.set_ylim(550, 1030)
    ax.set_xlabel(T('山頂から見た方位 (°)。0°・90°… が格子軸', 'azimuth from the summit (°); grid axes at 0°, 90°, …'))
    ax.set_ylabel('SWE (mm)')
    ax.set_title(T('(b) 山頂から同じ距離の円周上の SWE', '(b) SWE on circles around the summit'))
    ax.legend(loc='upper center', fontsize=7, ncol=3, columnspacing=1.0, handlelength=1.4)
    F.grid(ax)
    ax = axs[2]
    F.band(ax, 0.0, CA['TOL_CV'], label=T('許容 < %.2f' % CA['TOL_CV'], 'tolerance < %.2f' % CA['TOL_CV']))
    ax.plot(np.array(CA['RINGS']) / 1000.0, cvs, 'o-', color=F.SERIES[0], ms=4, lw=1.0,
            label=T('計算', 'computed'))
    ax.set_xlim(0.6, 1.8)
    ax.set_ylim(0, 0.1)
    ax.set_xlabel(T('円周の半径 r (km)', 'ring radius r (km)'))
    ax.set_ylabel(T('SWE の変動係数', 'coefficient of variation of SWE'))
    ax.set_title(T('(c) 判定 (1) の変動係数', '(c) CV of check (1)'))
    ax.legend(loc='upper right', fontsize=7.5)
    F.grid(ax)
    m400 = ring(sw, 400.0)[1].mean()
    F.note(ax, 0.63, 0.004, T('判定 (2): r = 400 m の平均\n%.1f mm < %.0f mm' % (m400, CA['TOL_MOVED'] * CA['SWE0']),
                              'check (2): mean at r = 400 m\n%.1f mm < %.0f mm' % (m400, CA['TOL_MOVED'] * CA['SWE0'])),
           va='bottom', fontsize=7.5)
    F.save(fig, 'avalanche.webp')


# =====================================================================
def lc_fig():
    pr = {c: lc_profile(c) for c in ('lc', 'lc2', 'lc0', 'lc02')}
    fig, axs = F.figure(1, 3, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.0, 1.35, 0.75], wspace=0.34))
    ax = axs[0]
    for case, ls, col in (('lc2', '-', F.GROUND_LINE), ('lc', '--', F.TEXT2)):
        dx = CL['CASES'][case]
        z0 = mat('result_%s/Z0000.txt' % case)
        h0 = mat('result_%s/Hi0000.txt' % case)
        xs_ = (np.arange(z0.shape[1]) + 0.5) * dx
        sel = (xs_ >= XSEL[0]) & (xs_ <= XSEL[1])
        y = (np.arange(z0.shape[0]) + 0.5) * dx - LY5 / 2.0
        zb = z0[:, sel].mean(axis=1)
        zb = zb - zb.min() + WALL * dx / 2.0
        yy, zz = F.steps(y, zb)
        yy, hh = F.steps(y, h0[:, sel].mean(axis=1))
        if case == 'lc2':
            ax.fill_between(yy, -40, zz, color=F.GROUND, lw=0)
            ax.fill_between(yy, zz, zz + hh, where=hh > 0, color=ICE, lw=0, label=T('初期の氷', 'initial ice'))
        ax.plot(yy, zz, color=col, lw=0.9, ls=ls, label=T('岩盤 Δx = %.0f m' % dx, 'bed Δx = %.0f m' % dx))
    ax.set_xlim(-1500, 1500)
    ax.set_ylim(-40, 700)
    ax.set_xlabel(T('谷の軸からの距離 y (m)', 'distance from the axis y (m)'))
    ax.set_ylabel(T('谷底からの高さ (m)', 'height above the floor (m)'))
    ax.set_title(T('(a) 谷の横断面', '(a) Valley section'))
    ax.legend(loc='upper center', fontsize=7)
    F.grid(ax)
    ax = axs[1]
    sty = (('lc2', 0, '-', 'gl_lc = 400 m, Δx = 100 m'), ('lc', 0, '--', 'gl_lc = 400 m, Δx = 200 m'),
           ('lc02', 1, '-', T('gl_lc = 0(局所)、Δx = 100 m', 'gl_lc = 0 (local), Δx = 100 m')),
           ('lc0', 1, '--', T('gl_lc = 0(局所)、Δx = 200 m', 'gl_lc = 0 (local), Δx = 200 m')))
    for case, k, ls, lab in sty:
        y, p, h, dx = pr[case]
        yy, pp = F.steps(y, p)
        ax.plot(yy, pp, color=F.SERIES[k], ls=ls, lw=1.3, label=lab)
    ax.axhline(0.0, color=F.TEXT2, lw=0.6)
    ax.set_xlim(-1500, 1500)
    ax.set_ylim(-2.15, 0.25)
    ax.set_xlabel(T('谷の軸からの距離 y (m)', 'distance from the axis y (m)'))
    ax.set_ylabel(T('10 年の侵食 dz (m)', 'erosion in 10 years dz (m)'))
    ax.set_title(T('(b) 谷を横切る侵食(x = %.0f〜%.0f km の平均)' % (XSEL[0] / 1000, XSEL[1] / 1000),
                   '(b) Erosion across the valley (mean over x = %.0f–%.0f km)' % (XSEL[0] / 1000, XSEL[1] / 1000)))
    ax.legend(loc='lower left', fontsize=7)
    F.grid(ax)
    w4, w0 = half_width(pr['lc'][1], 200.0), half_width(pr['lc0'][1], 200.0)
    f4, f0 = flatness(pr['lc'][1], pr['lc'][2]), flatness(pr['lc0'][1], pr['lc0'][2])
    F.note(ax, -1480, -0.72, T('判定 (2)(Δx = 200 m)\n半値幅 %.0f m 対 %.0f m\n平均/最大 %.3f 対 %.3f'
                               % (w4, w0, f4, f0),
                               'check (2) (Δx = 200 m)\nhalf-max width\n%.0f m vs %.0f m\nmean/max %.3f vs %.3f'
                               % (w4, w0, f4, f0)), ha='left', va='top', fontsize=7.5)
    ax = axs[2]
    d4 = rel_l1(pr['lc'][1], coarsen(pr['lc2'][1]))
    d0 = rel_l1(pr['lc0'][1], coarsen(pr['lc02'][1]))
    F.band(ax, 0.0, 0.05, label=T('判定 (1) の許容 < 0.05', 'check (1) tolerance < 0.05'))
    ax.axhline(0.05, color=F.TEXT2, lw=0.8, ls='--')
    ax.plot([0], [d4], 'o', ms=7, color=F.SERIES[0], label='gl_lc = 400 m')
    ax.plot([1], [d0], 'o', ms=7, color=F.SERIES[1], label=T('gl_lc = 0(判定 (4): > 0.05)', 'gl_lc = 0 (check (4): > 0.05)'))
    F.label(ax, 0.1, d4 + 0.006, '%.4f' % d4, ha='left', va='bottom')
    F.label(ax, 0.9, d0, '%.3f' % d0, ha='right', va='center')
    ax.set_xlim(-0.5, 1.5)
    ax.set_ylim(0, 0.25)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['400 m', '0'])
    ax.set_xlabel('gl_lc')
    ax.set_ylabel(T('Δx = 200 m と 100 m の相対 L1', 'relative L1, Δx = 200 m vs 100 m'))
    ax.set_title(T('(c) 格子による差', '(c) Grid dependence'))
    ax.legend(loc='upper left', fontsize=7)
    F.grid(ax, axis='y')
    F.save(fig, 'lc.webp')


# =====================================================================
def chan_fig():
    tags = ('ch0w1', 'ch45w1', 'ch0w3', 'ch45w3', 'ch45w3q')
    ds = {}
    for tg in tags:
        h0, h1, s = chan(tg)
        ds[tg] = centroid(h1, s) - centroid(h0, s)
    fig, axs = F.figure(1, 3, width=11.0, height=4.1, gridspec_kw=dict(width_ratios=[1.1, 1.4, 0.8], wspace=0.45))
    ax = axs[0]
    h0, h1, s = chan('ch45w3')
    ny, nx = h1.shape
    lx = nx * D7 / 1000.0
    jj, ii = np.mgrid[1:ny + 1, 1:nx + 1]
    inval = np.abs(ii - jj) <= 1
    ax.imshow(np.where(inval, 0.0, 1.0), origin='upper', extent=[0, lx, 0, lx], cmap=matplotlib_cmap2(), vmin=0, vmax=1)
    im = ax.imshow(np.ma.masked_where(h1 <= 0.01, h1), origin='upper', extent=[0, lx, 0, lx], cmap='Blues', vmin=0,
                   vmax=100)
    cb = fig.colorbar(im, ax=ax, shrink=0.75, pad=0.04)
    cb.set_label(T('最終の氷厚 (m)', 'final ice (m)'))
    ax.set_aspect('equal')
    ax.set_xlabel('x (km)')
    ax.set_ylabel('y (km)')
    ax.set_title(T('(a) 45° の 3 本(2 年後)', '(a) 45°, 3 cells, 2 years'))
    ax = axs[1]
    for k, (tg, lab) in enumerate((('ch0w3', T('0°(1 本も同じ)', '0° (1 cell: the same)')),
                                   ('ch45w3', T('45°(9 点)', '45° (9-point)')),
                                   ('ch45w3q', T('45°(4 近傍の対照)', '45° (4-neighbour control)')))):
        h0, h1, s = chan(tg)
        ny, nx = h0.shape
        jj, ii = np.mgrid[1:ny + 1, 1:nx + 1]
        inval = (np.abs(jj - 6) <= 1) if tg.startswith('ch0') else (np.abs(ii - jj) <= 1)
        if k == 0:
            s0, a0 = along(h0, s, inval)
            ax.plot(s0, a0, color=F.TEXT2, lw=0.9, ls=':', label=T('初期(共通)', 'initial (common)'))
        sk, ak = along(h1, s, inval)
        ax.plot(sk, ak, color=F.SERIES[k], lw=1.2, label=lab)
        ax.axvline(centroid(h1, s), color=F.SERIES[k], lw=0.7, ls='--')
    h0, _, s = chan('ch0w3')
    ax.axvline(centroid(h0, s), color=F.TEXT2, lw=0.7, ls=':')
    ax.set_xlim(0, 2200)
    ax.set_ylim(0, 215)
    ax.set_xlabel(T('谷に沿う座標 s (m)', 'coordinate along the valley s (m)'))
    ax.set_ylabel(T('谷のセルの平均の氷厚 (m)', 'mean ice thickness in the valley (m)'))
    ax.set_title(T('(b) 谷に沿う氷厚(縦の破線は体積の重心)', '(b) Ice along the valley (dashed: volume centroid)'))
    ax.legend(loc='upper right', fontsize=7.5)
    F.grid(ax)
    F.note(ax, 2180, 138, T('重心の移動 Δs̄\n0°: %.1f m\n45°: %.1f m\n45°(4 近傍): %.1f m' % (ds['ch0w3'], ds['ch45w3'], ds['ch45w3q']),
                            'centroid shift Δs̄\n0°: %.1f m\n45°: %.1f m\n45° (4 neighbours): %.1f m'
                            % (ds['ch0w3'], ds['ch45w3'], ds['ch45w3q'])), ha='right', va='top', fontsize=7.5)
    ax = axs[2]
    r1 = ds['ch45w1'] / ds['ch0w1']
    r3 = ds['ch45w3'] / ds['ch0w3']
    rq = ds['ch45w3q'] / ds['ch0w3']
    for k, (lo, hi_) in enumerate(((1 - CC['TOL_R1'], 1 + CC['TOL_R1']), (1 - CC['TOL_R3'], 1 + CC['TOL_R3']),
                                   (0.0, CC['RQ3']))):
        ax.add_patch(Rectangle((k - 0.32, lo), 0.64, hi_ - lo, color=F.BAND, lw=0, zorder=0,
                               label=T('許容', 'tolerance') if k == 0 else None))
    ax.axhline(1.0, color=F.THEORY, lw=1.0, label=T('理論 R = 1', 'theory R = 1'))
    for k, v in enumerate((r1, r3, rq)):
        ax.plot([k], [v], 'o', ms=6, color=F.SERIES[0], zorder=5)
        F.label(ax, k + 0.12, v, '%.3f' % v, ha='left', va='center')
    ax.set_xlim(-0.6, 2.7)
    ax.set_ylim(0.8, 1.12)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels([T('1 本', '1 cell'), T('3 本', '3 cells'), T('3 本\n4 近傍', '3 cells\n4-nb')])
    ax.set_ylabel(T('R = Δs̄(45°) / Δs̄(0°)', 'R = Δs̄(45°) / Δs̄(0°)'))
    ax.set_title(T('(c) 重心の移動の比(判定 (2)(3))', '(c) Ratio of centroid shifts (checks (2), (3))'))
    ax.legend(loc='upper right', fontsize=7.5)
    F.grid(ax, axis='y')
    F.save(fig, 'chan.webp')


if __name__ == '__main__':
    setup()
    halfar_fig()
    cirque_fig()
    avalanche_fig()
    lc_fig()
    chan_fig()
