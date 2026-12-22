#!/usr/bin/env python3
"""test/culvert の図を描く。

  python3 Fig.py       # figs/ に日本語版を描く
  python3 Fig.py en    # en/figs/ に英語版を描く

- figs/setup.webp : 配置図。(a) 平面(上流の槽・盛土・下流の列・カルバート)、(b) カルバートの付近の縦断
                   (j = 6。流量則の水位の記号)。param.txt と data_culvert/ から描く
- figs/law.webp   : 結果。(a) 流量 Q と上流水深 h₁ を、Log.txt の S の差分から復元した値と、構造物の台帳の目標流量・
                   代表セルの水位で描き、流量則(堰・管路・min)と重ねる。(b) 流量則からの相対差。(c) h₁ の時系列と、
                   槽を水平とみなして流量則で解いた排水の曲線。(d) 代表セルと槽の平均の水深の差(槽の揺れ)と、
                   槽の平均と排水の曲線の差

結果の図は ./Run.sh の後に描く(result/ を読む)。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Check_culvert import TOL_REL  # noqa: E402  判定 5 の許容(同じ値を使う)


def namelist(path):
    """param.txt の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


P = namelist('param.txt')
DATA = os.path.join(HERE, P['dir_data'])
NX, NY = int(P['nx']), int(P['ny'])
DX, DY = float(P['lx']) / NX, float(P['ly']) / NY
Z = np.loadtxt(os.path.join(DATA, P['fn_z']))
HI = np.loadtxt(os.path.join(DATA, P['fn_hinit']))
STAGE = np.loadtxt(os.path.join(DATA, P['fn_stage_cell(1)']), dtype=int, ndmin=2)
CIN = [int(v) for v in P['culv_in_cell(:,1,1)'].split(',')]
COUT = [int(v) for v in P['culv_out_cell(:,1,1)'].split(',')]
B, D = float(P['culv_width(1)']), float(P['culv_height(1)'])
ZIN, ZOUT = float(P['culv_zin(1)']), float(P['culv_zout(1)'])
CE = float(P['culv_ce(1)'])
G = 9.8
CP = B * D * np.sqrt(2 * G / (1 + CE))          # 管路長 0 = 摩擦なし(f_L = 0)
A_TOT = NX * NY * DX * DY                        # 全セル(Log の S の分母)
A_UP = float((HI > 0).sum()) * DX * DY           # 上流の槽
H0 = float(HI[HI > 0].mean())
ZE = float(Z.max())                              # 盛土の高さ
IE = int(np.nonzero(Z.max(axis=0) > 0)[0][0])    # 盛土の列(0 始まり)


def law(h1):
    """カルバートの流量則(下流は乾いている: h₂ = 0、η_d ≤ z_out)。hydraulics.md §2"""
    h1 = np.asarray(h1, float)
    qw = 0.35 * B * np.sqrt(2 * G) * np.maximum(h1, 0.0) ** 1.5
    dc = np.minimum(D, (qw ** 2 / (G * B ** 2)) ** (1.0 / 3.0))
    det = h1 + ZIN - (ZOUT + 0.5 * (dc + D))
    qp = np.where(h1 >= D, CP * np.sqrt(np.maximum(det, 0.0)), np.nan)
    q = np.where((h1 >= D) & (det > 0), np.minimum(qw, np.nan_to_num(qp, nan=np.inf)), qw)
    return qw, qp, q


def crossover():
    h = np.linspace(D, 3.0, 200001)
    qw, qp, _ = law(h)
    return float(h[np.argmax(qp < qw)])


H_X = crossover()


def xy(i, j):
    """セル (i, j)(1 始まり。j = 1 が北の行)の左下の角"""
    return (i - 1) * DX, (NY - j) * DY


# ---------------------------------------------------------------- 図 1 配置図
def fig_setup():
    fig, ax = F.figure(1, 2, width=11.0, height=4.6, gridspec_kw={'width_ratios': [1.0, 1.45], 'wspace': 0.22})
    a = ax[0]
    a.set_title(T('(a) 平面', '(a) Plan'))
    LX, LY = NX * DX, NY * DY
    F.rect(a, 0, 0, LX, LY, F.GROUND)
    F.rect(a, 0, 0, IE * DX, LY, F.WATER, zorder=2)
    F.rect(a, IE * DX, 0, DX, LY, F.HIGH, zorder=2)
    F.cellgrid(a, 0, LX, 0, LY, DX, DY, color='white', lw=0.5)
    a.plot([0, LX, LX, 0, 0], [0, 0, LY, LY, 0], color=F.WALL, lw=2.2, zorder=6)
    x0, y0 = xy(*CIN)
    x1, y1 = xy(*COUT)
    a.plot([x0 + DX / 2, x1 + DX / 2], [y0 + DY / 2] * 2, color=F.WALL, lw=4.0, solid_capstyle='butt', zorder=7)
    F.arrow(a, (x0 + DX / 2, y0 + DY / 2 + 9), (x1 + DX / 2, y1 + DY / 2 + 9), lw=1.3)
    F.label(a, x0 + DX / 2 - 2, y0 + DY / 2, T('カルバート', 'culvert'), ha='right', va='center')
    F.label(a, 0.4 * IE * DX, 0.72 * LY, T(f'上流の槽\n初期水深 {H0:g} m\nz = 0', f'upstream tank\ninitial depth {H0:g} m\nz = 0'),
            ha='center', va='center')
    F.label(a, (IE + 0.5) * DX, 0.23 * LY, T(f'盛土 z = {ZE:g} m', f'embankment z = {ZE:g} m'), ha='center', va='center',
            fontsize=7, rotation=90)
    for ii, jj in STAGE:
        xs, ys = xy(ii, jj)
        a.plot([xs + DX / 2], [ys + DY / 2], marker='v', ms=4, color=F.FLOW, ls='none', zorder=8)
    F.label(a, LX + 3, 0.82 * LY, T('下流の列\n水位規定\nη = −999\n(常に乾く)', 'downstream\ncolumn\nstage\nη = −999\n(always dry)'),
            ha='left', va='center', fontsize=7.5)
    F.dim(a, (0, -9), (LX, -9), f'{LX:g} m')
    F.dim(a, (-9, 0), (-9, LY), f'{LY:g} m', ha='center', rotation=90)
    a.set_xlim(-16, LX + 32)
    a.set_xticks(np.arange(0, LX + 1, 30))
    a.set_ylim(-16, LY + 6)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')

    b = ax[1]
    j = CIN[1] - 1
    b.set_title(T(f'(b) カルバートの付近の縦断(j = {CIN[1]})と流量則の記号', f'(b) Section near the culvert (j = {CIN[1]}) and the symbols of the law'))
    xc = (np.arange(NX) + 0.5) * DX
    eta = np.where(HI[j] > 0, Z[j] + HI[j], Z[j])
    F.section(b, xc, Z[j], eta, zmin=-0.6)
    xe0, xe1 = IE * DX, (IE + 1) * DX
    F.rect(b, xe0, ZIN, DX, D, 'white', ec=F.WALL, lw=1.0, zorder=5)
    F.label(b, 0.5 * (xe0 + xe1), ZIN + 0.5 * D, f'D = {D:g} m\nB = {B:g} m', ha='center', va='center', fontsize=7, bbox=None)
    xr = (CIN[0] - 0.5) * DX
    F.dim(b, (xr, ZIN), (xr, ZIN + H0), T(f'h₁ = η_u − z_in\n(初め {H0:g} m)', f'h₁ = η_u − z_in\n(initially {H0:g} m)'),
          offset=(-9, 0))
    dc0 = float(np.minimum(D, (law(D)[0] ** 2 / (G * B ** 2)) ** (1 / 3)))
    zref = ZOUT + 0.5 * (dc0 + D)
    b.plot([xe1, xe1 + 0.7 * DX], [zref, zref], color=F.THEORY, lw=1.0, ls='--', zorder=6)
    F.label(b, xe1 + 0.75 * DX, zref + 0.55,
            T('出口の基準の水頭\nz_out + (d_c + D)/2\n(h₁ = D のとき)', 'outlet reference head\nz_out + (d_c + D)/2\n(at h₁ = D)'),
            ha='left', va='bottom', fontsize=7.5)
    F.arrow(b, (xe1 + 0.65 * DX, zref + 0.5), (xe1 + 0.35 * DX, zref + 0.05), color=F.TEXT2, lw=0.8)
    F.arrow(b, (xe1 + 0.05 * DX, 0.3 * D), (xe1 + 0.7 * DX, 0.3 * D), lw=1.4)
    F.label(b, xe0 - 0.5, ZIN + H0 + 0.12,
            T(f'代表セル ({CIN[0]}, {CIN[1]}) の水位 η_u', f'water level η_u of the representative cell ({CIN[0]}, {CIN[1]})'),
            ha='right', va='bottom', fontsize=7.5)
    F.label(b, xe0 + 0.5 * DX, 2.75, T(f'盛土 z = {ZE:g} m(上へ続く)', f'embankment z = {ZE:g} m (continues up)'), ha='center',
            va='center', fontsize=7, rotation=90)
    F.label(b, xe1 + 0.5 * DX, 2.4, T('下流の列\n(常に乾く)', 'downstream\ncolumn\n(always dry)'), ha='center', va='center',
            fontsize=7.5)
    b.annotate('', xy=(xe0 + 0.5 * DX, 4.75), xytext=(xe0 + 0.5 * DX, 4.45),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    F.note(b, 56, 4.7, T(f'z_in = z_out = {ZIN:g}、L = 0(摩擦なし)、c_e = {CE:g}',
                         f'z_in = z_out = {ZIN:g}, L = 0 (no friction), c_e = {CE:g}'), ha='left', va='top')
    b.set_xlim(55, NX * DX)
    b.set_ylim(-0.6, 4.8)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 図 2 結果
def drain_ode(tend, h0):
    """槽を水平な水面とみなした排水 A_up dh/dt = −Q(h) を、刻み 1 s の RK4 で解く(1 s ごとの h を返す)。"""
    f = lambda h: -float(law(h)[2]) / A_UP  # noqa: E731
    h, out = h0, [h0]
    for _ in range(int(tend)):
        k1 = f(h)
        k2 = f(h + 0.5 * k1)
        k3 = f(h + 0.5 * k2)
        k4 = f(h + k3)
        h += (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
        out.append(h)
    return np.array(out)


def fig_law():
    t, s = [], []
    for line in open(os.path.join(HERE, 'result', 'Log.txt')):
        f = line.split()
        if f and ':' in f[0] and f[0][0].isdigit():
            hh, mm, ss = f[0].split(':')
            t.append(int(hh) * 3600 + int(mm) * 60 + float(ss))
            s.append(float(f[2]))
    t, s = np.array(t), np.array(s)
    qn = -A_TOT * np.diff(s) / np.diff(t)            # 区間の平均流量
    h1m = 0.5 * (s[1:] + s[:-1]) * A_TOT / A_UP      # 区間の中央の槽の平均水深
    htank = s * A_TOT / A_UP
    a = np.loadtxt(os.path.join(HERE, 'result', 'structures', 'culvert0001.csv'), delimiter=',', comments='#')
    m = a[:, 1] > 0
    tm, qt, ri = a[m, 1], a[m, 4], a[m, 5]
    ode = drain_ode(t[-1], H0)

    fig, ax = F.figure(2, 2, width=11.0, height=7.6, gridspec_kw={'hspace': 0.42, 'wspace': 0.24})
    p = ax[0, 0]
    p.set_title(T('(a) 流量と上流水深', '(a) Discharge and upstream depth'))
    h = np.linspace(0.02, 3.05, 800)
    qw, qp, q = law(h)
    p.plot(h, qw, color=F.TEXT2, lw=0.8, ls=':', label=T('堰 Q_w', 'weir Q_w'))
    p.plot(h, qp, color=F.TEXT2, lw=0.8, ls='--', label=T('管路 Q_p(h₁ ≥ D)', 'pipe Q_p (h₁ ≥ D)'))
    p.plot(h, q, color=F.THEORY, lw=1.3, label=T('流量則 Q', 'discharge law Q'))
    p.plot(h1m, qn, 'o', ms=4.5, mfc='none', mec=F.SERIES[0], mew=1.0,
           label=T('S から復元(槽の平均水深)', 'recovered from S (tank mean)'))
    p.plot(ri[::3], qt[::3], '.', ms=3.5, color=F.SERIES[1],
           label=T('台帳の目標流量(代表セル)', 'ledger target (representative cell)'))
    for x in (D, H_X):
        p.axvline(x, color=F.TEXT2, lw=0.7, ls=':')
    F.note(p, D - 0.04, 0.12, 'h₁ = D', ha='right', va='bottom')
    F.note(p, H_X + 0.04, 0.12, f'Q_p = Q_w\n(h₁ = {H_X:.2f} m)', ha='left', va='bottom')
    p.set_xlim(0, 3.05)
    p.set_ylim(0, 5.8)
    p.set_xlabel(T('上流水深 h₁ (m)', 'upstream depth h₁ (m)'))
    p.set_ylabel('Q (m³/s)')
    F.grid(p)
    p.legend(loc='upper left', fontsize=7)

    r = ax[0, 1]
    r.set_title(T('(b) 流量則からの相対差(判定 5)', '(b) Difference from the law (judgement 5)'))
    r.axhline(0, color=F.THEORY, lw=0.8)
    rs = 100 * (qn / law(h1m)[2] - 1)
    rl = np.abs(qt / law(ri)[2] - 1).max()
    r.plot(h1m, rs, 'o', ms=4, mfc='none', mec=F.SERIES[0], mew=1.0,
           label=T('S から復元(槽の平均水深)', 'recovered from S (tank mean)'))
    r.plot(ri, 100 * (qt / law(ri)[2] - 1), '.', ms=3, color=F.SERIES[1],
           label=T('台帳の目標流量(代表セル)', 'ledger target (representative cell)'))
    for x in (D, H_X):
        r.axvline(x, color=F.TEXT2, lw=0.7, ls=':')
    tol = 100 * TOL_REL
    F.note(r, 0.05, 0.075, T(f'S から復元: {rs.min():+.3f} 〜 {rs.max():+.3f} %(許容 ±{tol:.1f} %)\n'
                             f'台帳: 最大 {rl:.1e}(相対)',
                             f'recovered from S: {rs.min():+.3f} to {rs.max():+.3f} % (tolerance ±{tol:.1f} %)\n'
                             f'ledger: at most {rl:.1e} (relative)'),
           ha='left', va='top')
    r.set_xlim(0, 3.05)
    r.set_ylim(-0.135, 0.08)
    r.set_xlabel(T('上流水深 h₁ (m)', 'upstream depth h₁ (m)'))
    r.set_ylabel(T('相対差 (%)', 'relative difference (%)'))
    F.grid(r)
    r.legend(loc='lower right', fontsize=7)

    c = ax[1, 0]
    c.set_title(T('(c) 上流水深の時系列', '(c) Upstream depth over time'))
    c.plot(np.arange(ode.size) / 60, ode, color=F.THEORY, lw=2.4, alpha=0.35,
           label=T('槽を水平とみなし流量則で解いた排水', 'drain of a level tank by the law'))
    c.plot(t / 60, htank, color=F.SERIES[0], lw=1.1, label=T('槽の平均(Log.txt)', 'tank mean (Log.txt)'))
    c.plot(tm, ri, color=F.SERIES[1], lw=0.9, ls='--', label=T('代表セル(台帳)', 'representative cell (ledger)'))
    for y in (H_X, D):
        c.axhline(y, color=F.TEXT2, lw=0.7, ls=':')
    F.note(c, 238, H_X + 0.03, f'{H_X:.2f} m', ha='right', va='bottom')
    F.note(c, 238, D + 0.03, f'D = {D:g} m', ha='right', va='bottom')
    F.note(c, 238, 2.45, T(f'h₁ > {H_X:.2f} m: Q = Q_p(管路)\nh₁ < {H_X:.2f} m: Q = Q_w(堰)\nh₁ = D: 流入口の上端',
                           f'h₁ > {H_X:.2f} m: Q = Q_p (pipe)\nh₁ < {H_X:.2f} m: Q = Q_w (weir)\nh₁ = D: top of the inlet'),
           ha='right', va='top', linespacing=1.5)
    c.set_xlim(0, t[-1] / 60)
    c.set_ylim(0, 3.2)
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel(T('上流水深 h₁ (m)', 'upstream depth h₁ (m)'))
    F.grid(c)
    c.legend(loc='upper right', fontsize=7)

    d = ax[1, 1]
    d.set_title(T('(d) 水深の差(槽の揺れと流入口へ向かう水面の低下)', '(d) Depth differences (tank sloshing and drawdown)'))
    d.axhline(0, color=F.THEORY, lw=0.8)
    hm = np.interp(tm * 60, t, htank)
    dd = 1000 * (ri - hm)
    d.plot(tm, dd, color=F.SERIES[1], lw=0.9, marker='.', ms=2.5,
           label=T('代表セル − 槽の平均', 'representative cell − tank mean'))
    d.plot(t / 60, 1000 * (htank - ode[t.astype(int)]), color=F.SERIES[0], lw=1.1,
           label=T('槽の平均 − 排水の解', 'tank mean − drain of a level tank'))
    late = tm >= 180
    F.note(d, 238, -9.5, T(f'180 分以降の代表セル − 槽の平均: {dd[late].min():.1f} 〜 {dd[late].max():.1f} mm',
                           f'representative cell − tank mean after 180 min: {dd[late].min():.1f} to {dd[late].max():.1f} mm'),
           ha='right', va='bottom')
    d.set_xlim(0, t[-1] / 60)
    d.set_ylim(-12, 12)
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel(T('差 (mm)', 'difference (mm)'))
    F.grid(d)
    d.legend(loc='upper right', fontsize=7)
    F.save(fig, 'law.webp')


def main():
    fig_setup()
    if os.path.isfile(os.path.join(HERE, 'result', 'Log.txt')):
        fig_law()
    else:
        print('result/Log.txt not found: the result figures are not drawn (run ./Run.sh first)')


if __name__ == '__main__':
    main()
