#!/usr/bin/env python3
"""test/sublattice の図: 無摩擦の閉じた水槽の 1 セル渦と、斜め副格子(市松)モードの減衰。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt の値(領域・格子・水深)と Check_sublattice.py の V0(user_initial.f90 の gyre_* と同じ)から
描く。結果図は ./Run.sh の結果(result・result_smooth・result_mixed の u・v)を読み、Check_sublattice.py と同じ
射影振幅 a_alt・a_sm と運動エネルギー比、同じ規則の e-folding 時間を計算して描く。./Run.sh -s の結果
(result_*_s1・result_*_s2)があれば、スキーム 1・2 を重ねる。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402


def nml(path, key, default=None):
    """param ファイルの「key = 値」(数値)を読む。"""
    for ln in open(path, encoding='utf-8'):
        m = re.match(r'\s*%s\s*=\s*([-+0-9.eEdD]+)' % key, ln)
        if m:
            return float(m.group(1).replace('d', 'e').replace('D', 'e'))
    return default


PARAM = os.path.join(HERE, 'param.txt')
LX, LY = nml(PARAM, 'lx'), nml(PARAM, 'ly')
NX, NY = int(nml(PARAM, 'nx')), int(nml(PARAM, 'ny'))
DX, DY = LX / NX, LY / NY
H0, DT, TT = nml(PARAM, 'h0'), nml(PARAM, 'dt'), nml(PARAM, 'tt')
V0 = float(re.search(r'^V0\s*=\s*([0-9.]+)', open(os.path.join(HERE, 'Check_sublattice.py'),
                                                   encoding='utf-8').read(), re.M).group(1))
P_D = nml(PARAM, 'p_diagratio', 2.0 / (2.0 + math.sqrt(2.0)))   # 斜めの配分率(既定 2/(2+√2))
FLOOR = 2.0e-5          # 初期比でこれより小さい a_alt は出力の丸め(u・v は小数 4 桁)に埋もれる
SCHEMES = (('', 3), ('_s2', 2), ('_s1', 1))                     # 色は F.SERIES の順(3 → 2 → 1)


def pattern():
    """Check_sublattice.py と同じ渦の形(セル中心。行 = j = 北から)と偶奇の符号 s。"""
    aa = V0 * LX / math.pi
    X, Y = np.meshgrid((np.arange(NX) + 0.5) * DX, (np.arange(NY) + 0.5) * DY)
    up = aa * (math.pi / LY) * np.sin(math.pi * X / LX) * np.cos(math.pi * Y / LY)
    vp = -aa * (math.pi / LX) * np.cos(math.pi * X / LX) * np.sin(math.pi * Y / LY)
    I, J = np.meshgrid(np.arange(1, NX + 1), np.arange(1, NY + 1))
    return up, vp, np.where((I + J) % 2 == 0, 1.0, -1.0)


UP, VP, SGN = pattern()
NORM = (UP ** 2 + VP ** 2).sum()


def series(res):
    """Check_sublattice.py と同じ表: 時刻、a_alt、a_sm、KE/KE0。結果がなければ None。"""
    d = os.path.join(HERE, res)
    if not os.path.exists(os.path.join(d, 'FILENUMBER.csv')):
        return None
    times = {}
    for ln in open(os.path.join(d, 'FILENUMBER.csv')):
        p = ln.split(',')
        if len(p) < 3 or not p[0].strip().isdigit() or int(p[0]) >= 9998:
            continue
        times[int(p[0])] = float(p[2])
    rows = []
    for k in sorted(times):
        fu, fv = os.path.join(d, 'u%04d.txt' % k), os.path.join(d, 'v%04d.txt' % k)
        if not (os.path.exists(fu) and os.path.exists(fv)):
            continue
        u, v = np.loadtxt(fu), np.loadtxt(fv)
        rows.append((times[k], (SGN * (u * UP + v * VP)).sum() / NORM, (u * UP + v * VP).sum() / NORM,
                     (u ** 2 + v ** 2).sum()))
    a = np.array(rows)
    a[:, 3] /= a[0, 3]
    return a


def tau(t, amp):
    """Check_sublattice.py と同じ e-folding 時間(5 % を超えるフレームの対数の回帰、なければ最初の区間)。"""
    ok = amp > 0.05 * amp[0]
    if ok.sum() >= 3:
        slope = np.polyfit(t[ok], np.log(amp[ok]), 1)[0]
        return -1.0 / slope if slope < 0 else None
    if len(amp) >= 2 and amp[0] > 0 and 0 < amp[1] < amp[0]:
        return -(t[1] - t[0]) / math.log(amp[1] / amp[0])
    return None


def load_all():
    out = {}
    for suf, s in SCHEMES:
        for kind, base in (('alt', 'result'), ('smooth', 'result_smooth'), ('mixed', 'result_mixed')):
            r = series(base + suf)
            if r is not None:
                out[(kind, s)] = r
    return out


# ---------------------------------------------------------------- 配置図

def setup():
    fig = F.plt.figure(figsize=(11.0, 4.1))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 0.9, 1.15], wspace=0.32)
    a, b, c = (fig.add_subplot(gs[0, i]) for i in range(3))

    # (a) 平面: 流れ関数の等値線(北が上。y は北の壁からの距離なので地図の縦は LY − y)
    x = np.linspace(0, LX, 201)
    X, Yn = np.meshgrid(x, np.linspace(0, LY, 201))
    psi = np.sin(math.pi * X / LX) * np.sin(math.pi * Yn / LY)
    F.rect(a, 0, 0, LX, LY, F.WATER, zorder=0)
    a.contour(X, LY - Yn, psi, levels=[0.1, 0.3, 0.5, 0.7, 0.9], colors=F.FLOW, linewidths=0.8, zorder=2)
    for xs, ys, xe, ye in ((150, LY - 60, 330, LY - 60), (LX - 60, 850, LX - 60, 670),
                           (850, 60, 670, 60), (60, 150, 60, 330)):
        F.arrow(a, (xs, ys), (xe, ye), lw=1.4)
    a.plot([0, LX, LX, 0, 0], [0, 0, LY, LY, 0], color=F.WALL, lw=2.4, zorder=4)
    ic = NX // 2                                        # 中央の列(i = 50。(c) の断面)
    xc = (ic - 0.5) * DX
    a.plot([xc, xc], [LY, LY - 200], color=F.TEXT, lw=1.0, ls=(0, (3, 2)), zorder=5)
    F.rect(a, xc - 25, LY - 45, 40, 40, 'none', ec=F.TEXT, lw=0.9, zorder=6)
    F.label(a, xc + 30, LY - 235, T('(b) の範囲と\n(c) の列', 'area of (b) and\ncolumn of (c)'),
            ha='left', va='center')
    F.label(a, LX / 2, LY / 2, T('h0 = %g m\n平坦・無摩擦' % H0, 'h0 = %g m\nflat, frictionless' % H0),
            ha='center', va='center')
    F.label(a, LX - 110, 330, T('壁ぎわで\n最大\n%.1f m/s' % V0, 'max\n%.1f m/s\nat the\nwalls' % V0),
            ha='right', va='center')
    F.dim(a, (0, -70), (LX, -70), '%g km' % (LX / 1000))
    F.dim(a, (-70, 0), (-70, LY), '%g km' % (LY / 1000), rotation=90)
    F.note(a, LX / 2, -130, T('線: 流れ関数 ψ の等値線、矢印: 流れの向き(時計回り)',
                              'lines: contours of ψ, arrows: direction (clockwise)'), ha='center', va='top')
    a.set_xlim(-140, LX + 20)
    a.set_ylim(-230, LY + 20)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(四周は壁、%d × %d セル)' % (NX, NY), '(a) Plan (walls, %d × %d cells)' % (NX, NY)))

    # (b) 北の壁ぎわの中央の 4 × 4 セル: 偶奇、リンク、副格子モードの流速
    n = 4
    cols = {1.0: F.SERIES[0], -1.0: F.SERIES[1]}
    for jj in range(n):
        for ii in range(n):
            par = 1.0 if (ii + jj) % 2 == 0 else -1.0
            F.rect(b, ii, n - 1 - jj, 1, 1, cols[par], alpha=0.16, zorder=0)
    F.cellgrid(b, 0, n, 0, n, color='#ffffff', lw=1.2)
    for jj in range(n):                                  # 軸のリンク(偶奇の違うセルを結ぶ)
        for ii in range(n):
            xc0, yc0 = ii + 0.5, n - 1 - jj + 0.5
            if ii + 1 < n:
                b.plot([xc0, xc0 + 1], [yc0, yc0], color='#9a978f', lw=2.6, zorder=2, solid_capstyle='round')
            if jj + 1 < n:
                b.plot([xc0, xc0], [yc0, yc0 - 1], color='#9a978f', lw=2.6, zorder=2, solid_capstyle='round')
    for jj in range(n - 1):                              # 斜めのリンク(同じ偶奇を結ぶ)
        for ii in range(n):
            par = 1.0 if (ii + jj) % 2 == 0 else -1.0
            xc0, yc0 = ii + 0.5, n - 1 - jj + 0.5
            for di in (-1, 1):
                if 0 <= ii + di < n:
                    b.plot([xc0, xc0 + di], [yc0, yc0 - 1], color=cols[par], lw=0.9, zorder=3)
    for jj in range(n):                                  # 副格子モード: 北の壁ぎわでは渦は東向き
        for ii in range(n):
            par = 1.0 if (ii + jj) % 2 == 0 else -1.0
            xc0, yc0 = ii + 0.5, n - 1 - jj + 0.5
            b.annotate('', xy=(xc0 + 0.3 * par, yc0 + 0.26), xytext=(xc0 - 0.3 * par, yc0 + 0.26),
                       arrowprops=dict(arrowstyle='-|>', color=cols[par], lw=1.7, mutation_scale=10), zorder=5)
            b.plot([xc0], [yc0], marker='o', ms=3.5, color=cols[par], mec='white', mew=0.6, zorder=4)
    b.plot([0, n], [n, n], color=F.WALL, lw=2.4, zorder=6)
    F.note(b, n / 2, n + 0.12, T('北の壁', 'north wall'), ha='center', va='bottom')
    b.set_xlim(-0.05, n + 0.05)
    b.set_ylim(-1.9, n + 0.5)
    b.set_aspect('equal')
    b.axis('off')
    b.set_title(T('(b) 副格子モード(alternating)', '(b) Sub-lattice mode (alternating)'))
    F.note(b, 0, -0.2, T('青: i + j が偶数のセル、橙: 奇数のセル\n細線: 斜めのリンク(同じ偶奇を結ぶ)\n'
                         '太い灰線: 軸のリンク(両側の平均が 0)\n矢印: 流速(北の壁ぎわでは東西)',
                         'blue: cells with even i + j, orange: odd\nthin: diagonal links (same parity)\n'
                         'thick grey: axis links (mean of both sides = 0)\narrows: velocity (east-west near the wall)'),
           ha='left', va='top')

    # (c) 中央の列の u(北の壁から 20 セル)
    m = 20
    yy = (np.arange(m) + 0.5) * DY
    j = np.arange(1, m + 1)
    s = np.where((ic + j) % 2 == 0, 1.0, -1.0)
    base = V0 * math.sin(math.pi * xc / LX) * np.cos(math.pi * yy / LY)
    for k, (lab, a_s, a_a, ls, mk) in enumerate((
            (T('smooth(1, 0)', 'smooth (1, 0)'), 1.0, 0.0, '-', 'o'),
            (T('alternating(0, 1)', 'alternating (0, 1)'), 0.0, 1.0, '-', 's'),
            (T('mixed(1, 0.5)', 'mixed (1, 0.5)'), 1.0, 0.5, '-', '^'))):
        c.plot(yy, (a_s + a_a * s) * base, color=F.SERIES[k], lw=1.0, ls=ls, marker=mk, ms=3.5, label=lab)
    c.axhline(0, color=F.TEXT2, lw=0.6)
    c.set_xlim(0, m * DY)
    c.set_ylim(-0.27, 0.45)
    c.set_yticks(np.arange(-0.2, 0.31, 0.1))
    c.set_xlabel(T('北の壁からの距離 (m)', 'distance from the north wall (m)'))
    c.set_ylabel(T('初期の u (m/s)', 'initial u (m/s)'))
    F.grid(c)
    c.legend(loc='upper center', bbox_to_anchor=(0.54, 1.0), ncol=3, columnspacing=0.6, handlelength=1.3,
             fontsize=7.5)
    c.set_title(T('(c) 中央の列の初期流速(係数 a_sm, a_alt)', '(c) Initial u on the middle column (a_sm, a_alt)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図

def result(data):
    fig, ax = F.figure(2, 2, width=11.0, height=7.4)
    fig.subplots_adjust(hspace=0.42, wspace=0.24)
    a, b, c, d = ax[0, 0], ax[0, 1], ax[1, 0], ax[1, 1]
    present = [s for _, s in SCHEMES if ('alt', s) in data]
    col = {s: F.SERIES[i] for i, s in enumerate(present)}
    name = {3: T('スキーム 3(既定)', 'scheme 3 (default)'), 2: T('スキーム 2', 'scheme 2'),
            1: T('スキーム 1', 'scheme 1')}
    tmin = lambda r: r[:, 0] / 60.0  # noqa: E731

    # (a) alternating の副格子モード
    for s in present:
        r = data[('alt', s)]
        amp = r[:, 1] / r[0, 1]
        ta = tau(r[:, 0], r[:, 1])
        a.semilogy(tmin(r), amp, color=col[s], lw=1.2, marker='o', ms=3.5,
                   label='%s  τ = %s' % (name[s], ('%.0f s' % ta) if ta else '-'))
    a.axhline(P_D, color=F.TEXT2, lw=0.8, ls=(0, (1, 1.5)))
    F.note(a, 60, P_D * 1.08, T('p_d = %.3f(書き出す振幅のうち斜めエッジの分)' % P_D,
                               'p_d = %.3f (share of the diagonal edges in the written value)' % P_D),
           ha='right', va='bottom')
    a.set_ylim(0.01, 1.6)
    a.set_title(T('(a) alternating: 副格子モードの振幅', '(a) alternating: amplitude of the sub-lattice mode'))
    a.set_ylabel(T('a_alt / a_alt(0)', 'a_alt / a_alt(0)'))

    # (b) mixed の副格子モード
    for s in present:
        r = data[('mixed', s)]
        amp = r[:, 1] / r[0, 1]
        ta = tau(r[:, 0], r[:, 1])
        keep = amp > FLOOR
        b.semilogy(tmin(r)[keep], amp[keep], color=col[s], lw=1.2, marker='o', ms=3.5,
                   label=T('スキーム %d  τ = %s', 'scheme %d  τ = %s') % (s, ('%.0f s' % ta) if ta else '-'))
    b.axhline(P_D, color=F.TEXT2, lw=0.8, ls=(0, (1, 1.5)))
    b.axhline(FLOOR, color=F.TEXT2, lw=0.8, ls=(0, (1, 1.5)))
    F.note(b, 59, FLOOR * 0.8, T('これより下は出力の丸め(u・v は小数 4 桁)に埋もれる',
                                 'below this, the output rounding (u, v with 4 decimals) dominates'),
           ha='right', va='top')
    F.note(b, 59, P_D * 1.15, 'p_d', ha='right', va='bottom')
    b.set_ylim(4.0e-6, 1.6)
    b.set_title(T('(b) mixed: 背景の渦に重ねた副格子モード', '(b) mixed: sub-lattice mode on the background gyre'))
    b.set_ylabel(T('a_alt / a_alt(0)', 'a_alt / a_alt(0)'))

    # (c) 滑らかな渦の残り(判定: 60 分後に 0.5 を超える)
    F.band(c, 0.5, 1.1, label=T('判定の範囲(> 0.5)', 'pass range (> 0.5)'))
    for s in present:
        for kind, ls, mk in (('smooth', '-', 'o'), ('mixed', (0, (4, 2)), 's')):
            r = data[(kind, s)]
            c.plot(tmin(r), r[:, 2] / r[0, 2], color=col[s], lw=1.2, ls=ls, marker=mk, ms=3.2)
    c.axhline(0.5, color=F.TEXT2, lw=0.8)
    c.set_ylim(0.4, 1.04)
    c.set_title(T('(c) 滑らかな渦の振幅(判定)', '(c) Amplitude of the smooth gyre (pass criterion)'))
    c.set_ylabel('a_sm / a_sm(0)')
    h = [F.matplotlib.lines.Line2D([], [], color=F.TEXT2, lw=1.2, ls='-', marker='o', ms=3.2),
         F.matplotlib.lines.Line2D([], [], color=F.TEXT2, lw=1.2, ls=(0, (4, 2)), marker='s', ms=3.2)]
    hb = c.get_legend_handles_labels()
    c.legend(hb[0] + h, hb[1] + [T('smooth', 'smooth'), T('mixed の背景の渦', 'background gyre of mixed')],
             loc='center left', bbox_to_anchor=(0.02, 0.42))

    # (d) smooth の運動エネルギー
    c1 = None
    for s in present:
        r = data[('smooth', s)]
        c1, = d.plot(tmin(r), r[:, 3], color=col[s], lw=1.2, marker='o', ms=3.2, label=name[s])
    d.axhline(1.0, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
              label=T('無摩擦・非粘性の定常な渦(保存)', 'steady inviscid gyre (conserved)'))
    d.set_ylim(0.93, 1.03)
    d.set_title(T('(d) smooth: 運動エネルギー', '(d) smooth: kinetic energy'))
    d.set_ylabel('KE / KE(0)')
    d.legend(loc='lower left')

    for x in (a, b, c, d):
        F.grid(x)
        x.set_xlim(0, TT / 60.0)
        x.set_xlabel(T('時間 (分)', 'time (min)'))
    a.legend(loc='lower left')
    b.legend(loc='upper right', bbox_to_anchor=(1.0, 0.90), fontsize=7.5)
    if len(present) < 3:
        F.note(a, 59, 0.45, T('スキーム 1・2 は ./Run.sh -s の結果があるとき', 'schemes 1 and 2: with ./Run.sh -s'),
               ha='right', va='top')
    F.save(fig, 'result.webp')


def report(data):
    for s in [s for _, s in SCHEMES if ('alt', s) in data]:
        ra, rs, rm = data[('alt', s)], data[('smooth', s)], data[('mixed', s)]
        print('scheme %d: alternating a(5 min) %.4f a(60 min) %.4f tau %s | mixed a(5 min) %.4f tau %s '
              'background %.4f (5 min %.4f) | smooth %.4f KE %.4f'
              % (s, ra[1, 1] / ra[0, 1], ra[-1, 1] / ra[0, 1], tau(ra[:, 0], ra[:, 1]),
                 rm[1, 1] / rm[0, 1], tau(rm[:, 0], rm[:, 1]), rm[-1, 2] / rm[0, 2], rm[1, 2] / rm[0, 2],
                 rs[-1, 2] / rs[0, 2], rs[-1, 3]))


if __name__ == '__main__':
    setup()
    data = load_all()
    if ('alt', 3) in data and ('smooth', 3) in data and ('mixed', 3) in data:
        result(data)
        report(data)
    else:
        print('result, result_smooth and result_mixed are missing (run this after ./Run.sh)')
