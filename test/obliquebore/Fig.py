#!/usr/bin/env python3
"""test/obliquebore の図: 格子に斜めに進む段波と、斜めの跳水。

  python3 Fig.py        → figs/setup.svg(配置)・figs/result_map.webp(前線に沿う流速の平面図)・
                          figs/result_profile.svg(測る線の上の水深と、前線に沿う流速)・figs/result_angle.svg(向きごとの、解との差)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の条件(make_obliquebore.py)と Stoker の解から描く。結果の図は ./Run.sh の結果(result_<構成>/)を、
検定(Check_obliquebore.py)と同じ関数で読む。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_obliquebore as M  # noqa: E402
import Check_obliquebore as C  # noqa: E402

KEND = round(M.T / M.DTF)
HW = M.SIZE / 2
DEEP, SHALLOW = '#7fb2ee', '#eaf3fd'
ON, OFF = F.SERIES[0], F.SERIES[1]
NAME = {'still': ('止まった水へ進む段波', 'bore into still water'), 'along': ('前線に沿う流れのある段波', 'bore with a flow along the front'),
        'jump': ('止まった跳水', 'standing jump')}


def stoker(x, t):
    """Stoker の解の水深と、法線の向きの流速(x = 0 が初めの段の位置)"""
    c0, tail, xi = math.sqrt(M.G * M.HL), M.UM - math.sqrt(M.G * M.HM), np.asarray(x) / t
    h = np.where(xi < -c0, M.HL, np.where(xi < tail, ((2 * c0 - xi) / 3) ** 2 / M.G, np.where(xi < M.S, M.HM, M.HR)))
    u = np.where(xi < -c0, 0.0, np.where(xi < tail, 2 * (c0 + xi) / 3, np.where(xi < M.S, M.UM, 0.0)))
    return h, u


def points(shift, lo=-HW, hi=HW):
    """解を折れ線で描く位置(膨張波の中は細かく、ほかは折れ目だけ)。shift は一様な流速で動いた距離"""
    c0, tail = math.sqrt(M.G * M.HL) * M.T, (M.UM - math.sqrt(M.G * M.HM)) * M.T
    x = np.concatenate([[lo - shift], np.linspace(-c0, tail, 40), [M.S * M.T - 1e-6, M.S * M.T + 1e-6, hi - shift]])
    return x[(x >= lo - shift) & (x <= hi - shift)]


def half(th, x0, side):
    """領域のうち、法線の向きの距離が x0 より小さい(side < 0)か大きい側の多角形"""
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    p = [(-HW, -HW), (HW, -HW), (HW, HW), (-HW, HW)]
    out = []
    for a, b in zip(p, p[1:] + p[:1]):
        da, db = (side * (q[0] * c + q[1] * s - x0) for q in (a, b))
        if da >= 0:
            out.append(a)
        if da * db < 0:
            r = da / (da - db)
            out.append((a[0] + r * (b[0] - a[0]), a[1] + r * (b[1] - a[1])))
    return np.array(out)


def front_line(ax, th, x0, **kw):
    """法線の向きの距離が x0 の直線(領域の中だけ)"""
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    o = np.linspace(-1.5 * HW, 1.5 * HW, 2001)
    x, y = x0 * c - o * s, x0 * s + o * c
    k = (np.abs(x) <= HW) & (np.abs(y) <= HW)
    ax.plot(x[k][[0, -1]], y[k][[0, -1]], **kw)


# ---------------------------------------------------------------------
# 配置図
# ---------------------------------------------------------------------
def setup():
    fig, (a, b, d) = F.figure(1, 3, width=11.6, height=4.1, gridspec_kw=dict(width_ratios=[1.12, 1.15, 0.78], wspace=0.2))
    th = 30
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    # (a) 平面
    for side, col in ((-1, DEEP), (1, SHALLOW)):
        a.fill(*half(th, 0.0, side).T, color=col, lw=0, zorder=1)
    front_line(a, th, 0.0, color=F.WATER_LINE, lw=1.6, zorder=4)
    front_line(a, th, M.S * M.T, color=F.THEORY, lw=1.6, zorder=4)
    w = C.BAND
    r = 165.0
    quad = np.array([(-r * c - w * s, -r * s + w * c), (r * c - w * s, r * s + w * c), (r * c + w * s, r * s - w * c), (-r * c + w * s, -r * s - w * c)])
    a.fill(*quad.T, color=F.WINDOW, lw=0, zorder=2)
    a.plot([-r * c, r * c], [-r * s, r * s], color=F.TEXT2, lw=0.9, ls=(0, (4, 3)), zorder=5)
    F.arrow(a, (M.S * M.T * c, M.S * M.T * s), ((M.S * M.T + 45) * c, (M.S * M.T + 45) * s), color=F.THEORY)
    q = np.radians(np.linspace(0, th, 30))
    a.plot([0, 88], [0, 0], color=F.TEXT, lw=0.8, zorder=6)
    a.plot(70 * np.cos(q), 70 * np.sin(q), color=F.TEXT, lw=0.8, zorder=6)
    F.label(a, 80, 17, 'θ', fontsize=10, fontstyle='italic', ha='left')
    F.label(a, -105, -110, T('水深 %.0f m', 'depth %.0f m') % M.HL, ha='center')
    F.label(a, 115, -120, T('水深 %.0f m', 'depth %.0f m') % M.HR, ha='center')
    F.label(a, 58, 122, T('%.0f 秒後の段波', 'bore after %.0f s') % M.T, ha='left')
    F.label(a, -82, 122, T('初めの段', 'initial step'), ha='right')
    a.set_xlim(-HW, HW)
    a.set_ylim(-HW, HW)
    a.set_aspect('equal')
    a.set_anchor('N')
    a.set_xticks([-150, -75, 0, 75, 150])
    a.set_yticks([-150, -75, 0, 75, 150])
    a.set_title(T('(a) 平面(θ = %d° の例)', '(a) Plan (θ = %d° as an example)') % th)
    a.set_xlabel(T('東西の距離 (m)', 'distance eastward (m)'))
    a.set_ylabel(T('南北の距離 (m)', 'distance northward (m)'))
    # (b) 測る線の上の水深
    x = np.array([-HW, 0, 0, HW])
    b.fill_between(x, 0, [M.HL, M.HL, M.HR, M.HR], color=F.WATER, lw=0, label=T('初めの水深', 'initial depth'))
    for un, ls, lab in ((0.0, '-', T('%.0f 秒後の解: 段波(still・along)', 'after %.0f s: bore (still, along)')),
                        (-M.S, (0, (5, 2)), T('%.0f 秒後の解: 止まった跳水(jump)', 'after %.0f s: standing jump (jump)'))):
        p = points(un * M.T)
        b.plot(p + un * M.T, stoker(p, M.T)[0], color=F.THEORY, lw=1.4, ls=ls, label=lab % M.T)
    b.set_xlim(-HW, HW)
    b.set_ylim(0, 14.5)
    b.legend(loc='upper right')
    F.grid(b)
    b.set_title(T('(b) 測る線の上の水深', '(b) Depth along the measuring line'))
    b.set_xlabel(T('領域の中心からの距離 (m)', 'distance from the centre of the domain (m)'))
    b.set_ylabel(T('水深 (m)', 'depth (m)'))
    # (c) 3 つの流れ(前線を縦に、進む向きを右に描く)
    k = 0.16
    for n, kind in enumerate(M.FLOW):
        y = -4.4 * n
        un, vt = M.FLOW[kind]
        F.rect(d, -3.1, y - 1.75, 3.1, 3.5, DEEP)
        F.rect(d, 0.0, y - 1.75, 3.1, 3.5, SHALLOW)
        d.plot([0, 0], [y - 1.75, y + 1.75], color=F.THEORY, lw=1.8, zorder=5)
        for x0, u in ((-1.85, M.UM + un), (1.95, un)):
            if abs(u) + abs(vt) < 1e-9:
                F.label(d, x0, y, T('静止', 'at rest'), ha='center', va='center')
                continue
            v = np.array([u, vt]) * k
            F.arrow(d, np.array([x0, y]) - v / 2, np.array([x0, y]) + v / 2, color=F.FLOW, lw=1.8)
        if abs(M.S + un) > 1e-9:
            F.arrow(d, (0.0, y + 1.35), ((M.S + un) * k, y + 1.35), color=F.THEORY)
        d.text(-3.1, y + 1.95, T('%s(%s)', '%s (%s)') % (T(*NAME[kind]), kind), fontsize=8, color=F.TEXT, va='bottom')
    d.set_xlim(-3.2, 3.2)
    d.set_ylim(-10.7, 2.6)
    d.set_aspect('equal')
    d.set_anchor('NW')
    d.axis('off')
    d.set_title(T('(c) 水の流速(青)と前線の速さ(黒)', '(c) Velocity of water (blue), front (black)'))
    F.save(fig, 'setup.svg')


# ---------------------------------------------------------------------
# 結果
# ---------------------------------------------------------------------
def along(name, k=KEND):
    """前線に沿う流速(初めの一様な流速との差、m/s)の分布"""
    kind, th, _, _, _ = M.parse(name)
    u, v = (np.asarray(C.field(name, q, k), dtype=float) for q in 'uv')
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return -u * s - v * c - M.FLOW[kind][1]


def result_map():
    fig, axes = F.figure(1, 2, width=10.6, height=4.5, sharey=True, gridspec_kw=dict(wspace=0.06))
    for ax, name, t in zip(axes, ('still_30_off', 'still_30'), (T('(a) f_advection_diagonal = 0(既定)', '(a) f_advection_diagonal = 0 (default)'),
                                                                 '(b) f_advection_diagonal = 1')):
        im = ax.imshow(along(name), extent=(-HW, HW, -HW, HW), cmap='RdBu_r', vmin=-1.5, vmax=1.5, interpolation='nearest')
        front_line(ax, 30, M.S * M.T, color=F.THEORY, lw=1.0)
        front_line(ax, 30, 0.0, color=F.TEXT2, lw=0.9, ls=(0, (4, 3)))
        ax.set_title(t)
        ax.set_xlabel(T('東西の距離 (m)', 'distance eastward (m)'))
    axes[0].set_ylabel(T('南北の距離 (m)', 'distance northward (m)'))
    F.label(axes[0], 84, 60, T('段波(解)', 'bore (solution)'), ha='left')
    F.label(axes[0], -40, 60, T('初めの段', 'initial step'), ha='right')
    for ax in axes:
        F.label(ax, 0, 158, T('壁の影響', 'effect of the walls'), ha='center', va='center')
        F.label(ax, 105, -158, T('壁の影響', 'effect of the walls'), ha='center', va='center')
    cb = fig.colorbar(im, ax=axes, shrink=0.88, pad=0.02)
    cb.set_label(T('前線に沿う流速 (m/s)。解では 0', 'velocity along the front (m/s); zero in the solution'))
    F.save(fig, 'result_map.webp')


def result_profile():
    fig, axes = F.figure(2, 2, width=11.0, height=6.4, gridspec_kw=dict(hspace=0.42, wspace=0.18))
    for row, (kind, lo, hi) in enumerate((('still', 20.0, 125.0), ('jump', -75.0, 30.0))):
        un, vt = M.FLOW[kind]
        p = points(un * M.T, lo, hi)
        x = p + un * M.T
        h, u = stoker(p, M.T)
        axes[row, 0].plot(x, h, color=F.THEORY, lw=1.5, label=T('解', 'solution'), zorder=3)
        axes[row, 1].plot([lo, hi], [vt, vt], color=F.THEORY, lw=1.5, zorder=3)
        s = np.arange(lo, hi + 0.01, 1.0)
        for name, col, mk, lab in ((kind + '_30_off', OFF, 's', T('0(既定)', '0 (default)')), (kind + '_30', ON, 'o', '1')):
            f = {q: np.array(C.profile(name, C.field(name, q, KEND), s)) for q in 'Huv'}
            cs, sn = math.cos(math.radians(30)), math.sin(math.radians(30))
            for ax, y in ((axes[row, 0], f['H']), (axes[row, 1], -f['u'] * sn - f['v'] * cs)):
                ax.plot(s, y, color=col, lw=1.4, marker=mk, ms=3.4, mec='white', mew=0.4, markevery=4, label='f_advection_diagonal = ' + lab, zorder=5)
        ct = (M.UM + un) * M.T
        for ax in axes[row]:
            ax.axvline(ct, color=F.TEXT2, lw=0.8, ls=(0, (3, 3)))
            ax.set_xlim(lo, hi)
            F.grid(ax)
            ax.set_xlabel(T('領域の中心からの距離 (m)', 'distance from the centre of the domain (m)'))
        tag = 'ab' if row == 0 else 'cd'
        axes[row, 0].set_title(T('(%s) %s: 水深', '(%s) %s: depth') % (tag[0], T(*NAME[kind])))
        axes[row, 1].set_title(T('(%s) %s: 前線に沿う流速', '(%s) %s: velocity along the front') % (tag[1], T(*NAME[kind])))
        axes[row, 0].set_ylabel(T('水深 (m)', 'depth (m)'))
        axes[row, 1].set_ylabel(T('流速 (m/s)', 'velocity (m/s)'))
        axes[row, 1].set_ylim(vt - 1.6, vt + 0.3)                       # 2 つの流れで、流速の目盛りの幅をそろえる
        F.note(axes[row, 1], ct - 1.5, vt - 1.53, T('初めの段にあった水 →', 'water first at the step →'), ha='right', va='bottom')
    axes[0, 0].legend(loc='lower left', frameon=True, framealpha=1.0, facecolor='white', edgecolor='none')
    F.save(fig, 'result_profile.svg')


def result_angle():
    e = {c: 100 * np.array(C.measure(c)) for c in M.CASES}
    fig, axes = F.figure(2, 3, width=11.0, height=6.0, sharex=True, sharey='row', gridspec_kw=dict(hspace=0.2, wspace=0.08))
    for i, kind in enumerate(M.FLOW):
        for row, (q, tol) in enumerate(((0, 100 * C.TOL), (3, 100 * C.TOL_V[kind]))):
            ax = axes[row, i]
            F.band(ax, -tol, tol, label=T('許容の幅(1 だけを判定)', 'tolerance (applied to 1 only)') if row == 0 and i == 0 else None)
            ax.axhline(0.0, color=F.THEORY, lw=1.1)
            for tail, col, mk, lab in (('_off', OFF, 's', T('0(既定)', '0 (default)')), ('', ON, 'o', '1')):
                y = [e['%s_%02d%s' % (kind, a, tail)][q] for a in M.ANGLES]
                ax.plot(M.ANGLES, y, color=col, lw=1.5, marker=mk, ms=6, mec='white', mew=0.7, zorder=5,
                        label='f_advection_diagonal = ' + lab if row == 0 and i == 0 else None)
            F.grid(ax)
            ax.set_xticks(M.ANGLES)
        axes[0, i].set_title('(%s) %s' % ('abc'[i], T(*NAME[kind])))
        axes[1, i].set_title('(%s) %s' % ('def'[i], T(*NAME[kind])))
        axes[1, i].set_xlabel(T('前線の法線の、東からの角度 θ (°)', 'angle of the front normal from east, θ (deg)'))
    axes[0, 0].set_ylabel(T('前線の速さの差 (%)', 'front speed, off the solution (%)'))
    axes[1, 0].set_ylabel(T('前線に沿う流速の差\n(段波の後ろの流速の %)', 'velocity along the front, off the solution\n(% of the velocity behind the bore)'))
    fig.legend(loc='lower center', ncol=3, bbox_to_anchor=(0.5, -0.03))
    F.save(fig, 'result_angle.svg')


if __name__ == '__main__':
    setup()
    result_map()
    result_profile()
    result_angle()
