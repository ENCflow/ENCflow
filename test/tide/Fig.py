#!/usr/bin/env python3
"""test/tide の図を描く。

  python3 Fig.py       # figs/ に日本語版を描く
  python3 Fig.py en    # en/figs/ に英語版を描く

- figs/setup.webp   : 配置図。(a) 平面(海域マスクの列・陸・四周の壁)、(b) 縦断(海セルの z = η − hsea0、
                     h = hsea0 と陸の初期水面)、(c) 与える潮位(構成 1 の折れ線と 6 s ごとの階段、構成 3 の
                     分布のフレーム、構成 4 の 2 m の分布 × 倍率、構成 5 の分布 × 倍率の幅、構成 2 の固定 0 m)。
                     param.txt・param_map.txt・param_fac.txt・param_facv.txt・sw.txt と分布のファイルから描く
- figs/storage.webp : 陸の平均水面 z + S と潮位の時系列(構成 1〜5)と、構成 3・4 と構成 1 の S の相対差
                     (判定 4 の許容の幅)
- figs/map.webp     : 水位 e = z + h の分布(t = 60・120・180・240 s)と、y 方向に平均した縦断(y 方向の
                     最小〜最大の幅つき)
- figs/timap.webp   : 構成 5。(a) 海セルの水位 E と分布 × 倍率(南北の分布)、(b) 240 s の水位 e の分布、
                     (c) 240 s の構成 5 と構成 1 の水位の差

結果の図は ./Run.sh の後に描く(result/・result_min/・result_map/・result_fac/・result_facv/ を読む)。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

C1, C2, C3, C4, C5 = F.SERIES[:5]                    # 構成 1〜5 の色(図 1〜4 で共通)


def namelist(path):
    """param*.txt の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


P = namelist('param.txt')
NX, NY = int(P['nx']), int(P['ny'])
DX = float(P['dx'])
Z0, H0 = float(P['z0']), float(P['h0'])
HSEA0 = float(P['hsea0'])
DT, TT = float(P['dt']), float(P['tt'])
DT_UPD = float(P['dt_tiupdate'])                     # 潮位の更新間隔 (min)
TIVAL = sorted((float(v.split(',')[0]) * 60.0, float(v.split(',')[1]))
               for k, v in P.items() if k.startswith('tival('))
NUPD = max(int(round(DT_UPD * 60.0 / DT)), 1)        # 更新のステップ数(m_tide と同じ)
TUPD = NUPD * DT                                     # 更新の間隔 (s)
PM = namelist('param_map.txt')
DT_MAP = float(PM['dt_timaplist']) * 60.0            # フレームの間隔 (s)
FRAMES = [ln.strip() for ln in open(os.path.join(HERE, PM['fn_timaplist']), encoding='utf-8') if ln.strip()]
FRAME_ETA = [float(np.loadtxt(os.path.join(HERE, f)).mean()) for f in FRAMES]   # 一様な分布の値
SW = np.loadtxt(os.path.join(HERE, P['fn_sw']))      # 海域マスク(行 = y、上の行が北)
SEA_COLS = sorted(set(np.nonzero(SW > 0)[1]))
LX, LY = NX * DX, NY * DX
PF = namelist('param_fac.txt')                       # 構成 4(一様 2 m の分布 × 倍率)
PV = namelist('param_facv.txt')                      # 構成 5(場所で値の違う分布 × 倍率)
FACV = sorted((float(v.split(',')[0]) * 60.0, float(v.split(',')[1]))
              for k, v in PV.items() if k.startswith('tival('))   # 倍率の点(構成 4・5 で同じ)
MAP4 = np.loadtxt(os.path.join(HERE, PF['fn_timap']))
MAP5 = np.loadtxt(os.path.join(HERE, PV['fn_timap']))
SEA5 = MAP5[SW > 0]                                  # 構成 5 の海セルの分布の値(北から南)


def tide_series(t):
    """tival の折れ線(線形補間。範囲外は端の値)"""
    ts, vs = zip(*TIVAL)
    return np.interp(t, ts, vs)


def tide_applied(t):
    """海セルに置かれる潮位: TUPD ごとの更新時刻の値を次の更新まで保つ階段"""
    return tide_series(np.floor(np.asarray(t) / TUPD + 1e-9) * TUPD)


def factor_applied(t):
    """構成 4・5 の倍率: tival(時刻 min, 倍率)の折れ線を TUPD ごとの更新時刻の値で保つ階段"""
    ts, fs = zip(*FACV)
    return np.interp(np.floor(np.asarray(t) / TUPD + 1e-9) * TUPD, ts, fs)


def read_log(res):
    t, S = [], []
    for line in open(os.path.join(HERE, res, 'Log.txt')):
        f = line.split()
        if f and ':' in f[0] and f[0][0].isdigit():
            h, m, s = f[0].split(':')
            t.append(int(h) * 3600 + int(m) * 60 + float(s))
            S.append(float(f[2]))
    return np.array(t), np.array(S)


# ---------------------------------------------------------------- 図 1 配置図
def fig_setup():
    fig = F.plt.figure(figsize=(11.0, 5.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.55], height_ratios=[1, 1], wspace=0.22, hspace=0.55)
    ax = fig.add_subplot(gs[:, 0])
    ax.set_title(T('(a) 平面', '(a) Plan'))
    F.rect(ax, 0, 0, LX, LY, F.GROUND)
    for i in SEA_COLS:
        F.rect(ax, i * DX, 0, DX, LY, F.WATER, zorder=2)
    F.cellgrid(ax, 0, LX, 0, LY, DX, DX, color='white', lw=0.5)
    ax.plot([0, LX, LX, 0, 0], [0, 0, LY, LY, 0], color=F.WALL, lw=2.4, zorder=6, solid_capstyle='butt')
    F.label(ax, 10 + 0.5 * (LX - 10), 0.62 * LY,
            T(f'陸  z = {Z0:g} m\n初期水深 {H0:g} m', f'land  z = {Z0:g} m\ninitial depth {H0:g} m'),
            ha='center', va='center', fontsize=8.5)
    F.label(ax, DX * 1.4, 0.30 * LY, T('海域マスクの列\n(sw.txt、21 セル)', 'sea-mask column\n(sw.txt, 21 cells)'),
            ha='left', va='center')
    F.arrow(ax, (2.0, 0.30 * LY), (DX * 1.3, 0.30 * LY), lw=1.0, color=F.TEXT2)
    F.arrow(ax, (0.5 * DX, 0.86 * LY), (3.2 * DX, 0.86 * LY), lw=1.4)
    F.arrow(ax, (3.2 * DX, 0.80 * LY), (0.5 * DX, 0.80 * LY), lw=1.4)
    F.label(ax, 3.5 * DX, 0.83 * LY, T('浸水・排水', 'inflow / drainage'), ha='left', va='center')
    F.label(ax, LX * 0.75, LY * 0.08, T('四周は壁', 'walls on all four sides'), ha='center', va='center')
    F.dim(ax, (0, -16), (LX, -16), f'{LX:g} m')
    F.dim(ax, (LX + 14, 0), (LX + 14, LY), f'{LY:g} m')
    F.dim(ax, (0, LY + 10), (DX, LY + 10), f'Δx = {DX:g} m', offset=(28, 0))
    ax.set_xlim(-8, LX + 26)
    ax.set_ylim(-28, LY + 18)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')

    # (b) 縦断: t = 0(潮位 0)と潮位 2 m(120 s 以後)の海セル
    ax = fig.add_subplot(gs[0, 1])
    ax.set_title(T('(b) 縦断(x 方向。全行で同じ)', '(b) Longitudinal section (x direction; the same in every row)'))
    xc = (np.arange(NX) + 0.5) * DX
    eta0 = tide_series(0.0)
    zb = np.where(np.isin(np.arange(NX), SEA_COLS), eta0 - HSEA0, Z0)
    eta = np.where(np.isin(np.arange(NX), SEA_COLS), eta0, Z0 + H0)
    F.section(ax, xc, zb, eta, zmin=-1.6)
    eta_hi = max(v for _, v in TIVAL)
    for i in SEA_COLS:
        x0, x1 = i * DX, (i + 1) * DX
        ax.plot([x0, x1], [eta_hi - HSEA0] * 2, color=F.GROUND_LINE, lw=1.0, ls='--', zorder=5)
        ax.plot([x0, x1], [eta_hi] * 2, color=F.WATER_LINE, lw=1.2, ls='--', zorder=5)
    F.dim(ax, (-4, eta0 - HSEA0), (-4, eta0), f'hsea0 = {HSEA0:g} m', offset=(0, 0), ha='right')
    F.label(ax, DX * 1.3, eta0 - HSEA0 - 0.25,
            T(f't = 0: 潮位 η = {eta0:g} m、海セルの z = η − hsea0 = {eta0 - HSEA0:g} m',
              f't = 0: tide η = {eta0:g} m, sea-cell z = η − hsea0 = {eta0 - HSEA0:g} m'), ha='left', va='center')
    F.label(ax, DX * 1.3, eta_hi + 0.32,
            T(f'破線: η = {eta_hi:g} m(120 s 以後)の海セル', f'dashed: sea cell at η = {eta_hi:g} m (after 120 s)'),
            ha='left', va='center')
    F.label(ax, 0.6 * LX, Z0 + H0 + 0.3, T(f'陸の初期水面 {Z0 + H0:g} m', f'initial land surface {Z0 + H0:g} m'),
            ha='center', va='center')
    F.label(ax, 0.6 * LX, Z0 - 0.45, T(f'陸の地盤 z = {Z0:g} m', f'land ground z = {Z0:g} m'), ha='center', va='center')
    ax.plot([LX, LX], [-1.6, 3.0], color=F.WALL, lw=2.4, zorder=6)
    F.label(ax, LX - 2, 2.55, T('壁', 'wall'), ha='right', va='center')
    ax.set_xlim(-48, LX + 4)
    ax.set_ylim(-1.6, 3.0)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))

    # (c) 与える潮位
    ax = fig.add_subplot(gs[1, 1])
    ax.set_title(T('(c) 海セルに与える潮位', '(c) Tide level imposed on the sea cells'))
    t = np.arange(0.0, TT + DT / 2, DT)
    ts, vs = zip(*TIVAL)
    ax.plot(t, tide_applied(t), color=C1, lw=1.2, drawstyle='steps-post',
            label=T(f'構成 1: tival を {TUPD:g} s ごとに更新した階段', f'conf. 1: tival, updated every {TUPD:g} s'))
    ax.plot([x for x in ts if x <= TT], [v for x, v in zip(ts, vs) if x <= TT], 'o', ms=5, color=C1, mec='white',
            clip_on=False, zorder=5, label=T('tival の点(時刻 min, 潮位 m)', 'tival points (time min, level m)'))
    ax.plot([k * DT_MAP for k in range(len(FRAME_ETA))], FRAME_ETA, 's', ms=7, mfc='none', mec=C3, mew=1.4,
            label=T(f'構成 3: 分布のフレーム({DT_MAP / 60:g} 分間隔。以後は端の値)',
                    f'conf. 3: map frames ({DT_MAP / 60:g} min apart; end value held)'))
    m4 = float(MAP4[SW > 0].mean())
    ax.plot([x for x, _ in FACV if x <= TT], [m4 * f for x, f in FACV if x <= TT], 'x', ms=8, mew=1.6, color=C4,
            zorder=6, label=T(f'構成 4: 一様 {m4:g} m の分布 × 倍率(tival の点 {"・".join(f"{f:g}" for _, f in FACV)})',
                              f'conf. 4: uniform {m4:g} m map × factor (tival {", ".join(f"{f:g}" for _, f in FACV)})'))
    fa = factor_applied(t)
    ax.fill_between(t, SEA5.min() * fa, SEA5.max() * fa, step='post', color=C5, alpha=0.22, lw=0,
                    label=T(f'構成 5: 分布(海域の列が北 {SEA5[0]:.1f} m〜南 {SEA5[-1]:.1f} m)× 倍率',
                            f'conf. 5: map ({SEA5[0]:.1f} m north to {SEA5[-1]:.1f} m south) × factor'))
    ax.plot([0, TT], [0, 0], color=C2, lw=1.4, label=T('構成 2: 既定の固定潮位 0 m', 'conf. 2: default fixed level 0 m'))
    ax.axhline(Z0 + H0, color=F.TEXT2, lw=0.8, ls=':')
    F.note(ax, TT - 2, Z0 + H0 + 0.06, T(f'陸の初期水面 {Z0 + H0:g} m', f'initial land surface {Z0 + H0:g} m'), ha='right')
    ax.set_xlim(0, TT)
    ax.set_ylim(-0.15, 2.3)
    ax.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    ax.set_ylabel(T('潮位 η (m)', 'tide level η (m)'))
    F.grid(ax)
    ax.legend(loc='lower right', bbox_to_anchor=(1.0, 0.02), fontsize=7)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 図 2 平均水面の時系列
def fig_storage():
    t1, S1 = read_log('result')
    t2, S2 = read_log('result_min')
    t3, S3 = read_log('result_map')
    t4, S4 = read_log('result_fac')
    t5, S5 = read_log('result_facv')
    fig, ax = F.figure(1, 2, width=11.0, height=4.0, gridspec_kw={'width_ratios': [2.1, 1.0], 'wspace': 0.28})
    a = ax[0]
    a.set_title(T('(a) 陸の平均水面 z + S と潮位', '(a) Mean land surface z + S and the tide level'))
    tt = np.arange(0.0, TT + DT / 2, DT)
    a.plot(tt, tide_applied(tt), color=F.THEORY, lw=0.9, drawstyle='steps-post',
           label=T('潮位(構成 1・3・4 が与える値)', 'tide level (conf. 1, 3 and 4)'))
    a.plot(t1, Z0 + S1, '-o', ms=3.5, lw=1.4, color=C1, label=T('構成 1(tival)', 'conf. 1 (tival)'))
    a.plot(t3, Z0 + S3, 's', ms=7, mfc='none', mec=C3, mew=1.2,
           label=T('構成 3(分布のリスト)', 'conf. 3 (map list)'))
    a.plot(t4, Z0 + S4, 'x', ms=6, mew=1.3, color=C4, label=T('構成 4(2 m の分布 × 倍率)', 'conf. 4 (2 m map × factor)'))
    a.plot(t5, Z0 + S5, '-^', ms=3.5, lw=1.1, color=C5,
           label=T('構成 5(場所で値の違う分布 × 倍率)', 'conf. 5 (varying map × factor)'))
    a.plot(t2, Z0 + S2, '-o', ms=3.5, lw=1.4, color=C2, label=T('構成 2(固定 0 m)', 'conf. 2 (fixed 0 m)'))
    a.plot([0, TT], [0, 0], color=C2, lw=0.9, ls='--', label=T('潮位(構成 2)', 'tide level (conf. 2)'))
    a.axhline(Z0 + H0, color=F.TEXT2, lw=0.8, ls=':')
    k = int(np.argmin(S1))
    F.arrow(a, (t1[k] + 14, Z0 + S1[k] - 0.42), (t1[k] + 1, Z0 + S1[k] - 0.05), color=F.TEXT2, lw=0.9)
    F.label(a, t1[k] + 8, Z0 + S1[k] - 0.45,
            T(f'最小 S = {S1[k]:.3f} m({t1[k]:.0f} s)', f'minimum S = {S1[k]:.3f} m ({t1[k]:.0f} s)'), ha='left', va='top')
    F.label(a, t1[-1] - 3, Z0 + S1[-1] + 0.12, f'S = {S1[-1]:.3f} m', ha='right', va='bottom')
    F.label(a, t2[-1] - 3, Z0 + S2[-1] + 0.1, f'S = {S2[-1]:.3f} m', ha='right', va='bottom')
    F.note(a, 3, Z0 + H0 + 0.05, T(f'陸の初期水面 {Z0 + H0:g} m', f'initial land surface {Z0 + H0:g} m'))
    a.set_xlim(0, TT)
    a.set_ylim(-0.1, 3.0)
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel(T('標高 (m)', 'elevation (m)'))
    F.grid(a)
    a.legend(loc='upper left', ncol=2, fontsize=7.5)

    b = ax[1]
    b.set_title(T('(b) 構成 3・4 と構成 1 の S の相対差', '(b) Relative difference of S from conf. 1'))
    rel3 = (S3 - S1) / np.abs(S3) * 1e9
    rel4 = (S4 - S1) / np.abs(S4) * 1e9
    F.band(b, -1.0, 1.0, label=T('判定 4 の許容 ±10⁻⁹', 'tolerance of criterion 4, ±10⁻⁹'))
    b.plot(t3, rel3, 'o', ms=4, color=C3, label=T('構成 3(Log.txt の 10 s ごとの行)', 'conf. 3 (rows of Log.txt, every 10 s)'))
    b.plot(t4, rel4, 'x', ms=6, mew=1.3, color=C4, label=T('構成 4(判定 5 はバイト一致)', 'conf. 4 (criterion 5: byte-identical)'))
    txt = []
    for k, rel in ((3, rel3), (4, rel4)):
        dmax = np.max(np.abs(rel)) * 1e-9
        txt.append('0' if dmax == 0 else f'{dmax:.1e}')
    F.note(b, TT / 2, -1.45, T(f'全 {len(rel3)} 行で最大の差\n構成 3 は {txt[0]}、構成 4 は {txt[1]}',
                               f'largest difference in {len(rel3)} rows\n{txt[0]} (conf. 3), {txt[1]} (conf. 4)'),
           ha='center', va='center')
    b.set_xlim(0, TT)
    b.set_ylim(-2.0, 2.0)
    b.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    b.set_ylabel('(S − S₁) / S  (×10⁻⁹)')
    F.grid(b)
    b.legend(loc='upper right', fontsize=7.5)
    F.save(fig, 'storage.webp')


# ---------------------------------------------------------------- 図 3 水位の分布と縦断
def fig_map():
    times = []
    for line in open(os.path.join(HERE, 'result', 'FILENUMBER.csv')):
        f = [s.strip() for s in line.split(',')]
        if f[0].isdigit() and int(f[0]) < 9000:
            times.append((int(f[0]), float(f[2])))
    fig = F.plt.figure(figsize=(11.0, 6.4))
    gs = fig.add_gridspec(2, 5, width_ratios=[1, 1, 1, 1, 0.06], height_ratios=[1.0, 1.05], hspace=0.42, wspace=0.18)
    vmin, vmax = 1.0, 2.6
    snaps = [(n, t) for n, t in times if n > 0]
    for k, (n, t) in enumerate(snaps):
        a = fig.add_subplot(gs[0, k])
        e = np.loadtxt(os.path.join(HERE, 'result', f'E{n:04d}.txt'))
        im = a.imshow(e, origin='upper', extent=[0, LX, 0, LY], vmin=vmin, vmax=vmax, cmap='Blues',
                      interpolation='nearest')
        a.axvline(DX, color=F.WALL, lw=0.8, ls=':')
        a.set_title(T(f'({"abcd"[k]}) t = {t:.0f} s、潮位 {e[:, SEA_COLS[0]].mean():.1f} m',
                      f'({"abcd"[k]}) t = {t:.0f} s, tide {e[:, SEA_COLS[0]].mean():.1f} m'), fontsize=9)
        a.set_xlabel('x (m)')
        if k == 0:
            a.set_ylabel('y (m)')
        else:
            a.set_yticklabels([])
    cax = fig.add_subplot(gs[0, 4])
    cb = fig.colorbar(im, cax=cax)
    cb.set_label(T('水位 e (m)', 'water level e (m)'))

    a = fig.add_subplot(gs[1, :4])
    a.set_title(T('(e) y 方向に平均した水位の縦断(淡い帯は y 方向の最小〜最大、◆ は海セル)',
                  '(e) Water level averaged over y (light band: minimum to maximum over y; ◆: sea cell)'))
    xc = (np.arange(NX) + 0.5) * DX
    land = np.array([i not in SEA_COLS for i in range(NX)])
    for k, (n, t) in enumerate(times):
        e = np.loadtxt(os.path.join(HERE, 'result', f'E{n:04d}.txt'))
        col = F.SERIES[k]
        a.fill_between(xc[land], e[:, land].min(axis=0), e[:, land].max(axis=0), color=col, alpha=0.18, lw=0)
        a.plot(xc[land], e[:, land].mean(axis=0), '-o', ms=3, lw=1.3, color=col, label=f't = {t:.0f} s')
        a.plot(xc[~land], e[:, ~land].mean(axis=0), 'D', ms=5, color=col, mec='white')
    eta_hi = max(v for _, v in TIVAL)
    a.axhline(eta_hi, color=F.THEORY, lw=0.8, ls='--')
    F.note(a, LX - 2, eta_hi - 0.08, T(f'潮位 {eta_hi:g} m(120 s 以後)', f'tide {eta_hi:g} m (after 120 s)'), ha='right', va='top')
    F.label(a, 40, 2.66, T('240 s: 東の壁で反射した段波が西へ戻る途中。\n背後の水面は潮位より高く、2 セル周期のジグザグが残る',
                           '240 s: the bore reflected at the east wall on its way back west;\n'
                           'the surface behind it is above the tide level, with a two-cell zigzag'),
            ha='left', va='bottom', fontsize=7.5)
    a.axvline(DX, color=F.WALL, lw=0.8, ls=':')
    a.set_xlim(0, LX)
    a.set_ylim(0.85, 3.05)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('水位 e (m)', 'water level e (m)'))
    F.grid(a)
    a.legend(loc='lower right', ncol=5, fontsize=7.5)
    F.save(fig, 'map.webp')


# ---------------------------------------------------------------- 図 4 構成 5(場所で値の違う分布 × 倍率)
def fig_timap():
    res = PV['dir_result']
    outs = []
    for line in open(os.path.join(HERE, res, 'FILENUMBER.csv')):
        f = [s.strip() for s in line.split(',')]
        if f[0].isdigit() and 0 < int(f[0]) < 9000:
            outs.append((int(f[0]), float(f[2])))
    fig = F.plt.figure(figsize=(11.0, 4.4))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.0], wspace=0.42)
    rows = np.nonzero(SW[:, SEA_COLS[0]] > 0)[0]
    yc = LY - (rows + 0.5) * DX                      # 行の中心の y(上の行が北)

    a = fig.add_subplot(gs[0, 0])
    a.set_title(T('(a) 海セルの水位 E と分布 × 倍率', '(a) Sea-cell level E and map × factor'))
    facs = sorted(set(float(factor_applied(t)) for _, t in outs))
    for j, fac in enumerate(facs):
        a.plot(SEA5 * fac, yc, '-', color=F.THEORY, lw=0.9, label=None if j else T('分布 × 倍率', 'map × factor'))
    worst = 0.0
    for j, fac in enumerate(facs):
        grp = [(n, t) for n, t in outs if float(factor_applied(t)) == fac]
        for k, (n, t) in enumerate(grp):
            e = np.loadtxt(os.path.join(HERE, res, f'E{n:04d}.txt'))[rows, SEA_COLS[0]]
            worst = max(worst, float(np.max(np.abs(e - SEA5 * fac))))
            tl = '・'.join(f'{tt:.0f}' for _, tt in grp)
            tle = ', '.join(f'{tt:.0f}' for _, tt in grp)
            a.plot(e, yc, 'o', ms=5.5 - 1.5 * k, mfc=F.SERIES[j] if j == 0 else 'none', mec=F.SERIES[j], mew=1.1,
                   label=None if k else T(f't = {tl} s の E(倍率 {fac:g})', f'E at t = {tle} s (factor {fac:g})'))
    F.note(a, 1.42, 118, T(f'最大の差 {worst:.0e} m\n(表示の 4 桁で一致)' if worst else '差 0\n(表示の 4 桁で一致)',
                           f'largest difference\n{worst:.0e} m (all 4 printed\ndecimals agree)' if worst
                           else 'difference 0\n(all 4 printed\ndecimals agree)'), ha='center', va='center')
    a.set_xlim(0.6, 2.4)
    a.set_ylim(0, LY)
    a.set_xlabel(T('水位 (m)', 'level (m)'))
    a.set_ylabel(T('y (m)(上が北)', 'y (m) (north up)'))
    F.grid(a)
    a.legend(loc='upper center', bbox_to_anchor=(0.5, -0.15), fontsize=7.5)

    n, t = outs[-1]
    e5 = np.loadtxt(os.path.join(HERE, res, f'E{n:04d}.txt'))
    e1 = np.loadtxt(os.path.join(HERE, 'result', f'E{n:04d}.txt'))
    b = fig.add_subplot(gs[0, 1])
    b.set_title(T(f'(b) 構成 5 の水位 e(t = {t:.0f} s)', f'(b) Water level e of conf. 5 (t = {t:.0f} s)'))
    im = b.imshow(e5, origin='upper', extent=[0, LX, 0, LY], vmin=1.0, vmax=2.6, cmap='Blues', interpolation='nearest')
    b.axvline(DX, color=F.WALL, lw=0.8, ls=':')
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    cb = fig.colorbar(im, ax=b, fraction=0.046, pad=0.04)
    cb.set_label(T('水位 e (m)', 'water level e (m)'))
    c = fig.add_subplot(gs[0, 2])
    c.set_title(T(f'(c) 構成 5 − 構成 1(t = {t:.0f} s)', f'(c) Conf. 5 − conf. 1 (t = {t:.0f} s)'))
    lim = 0.5
    im = c.imshow(e5 - e1, origin='upper', extent=[0, LX, 0, LY], vmin=-lim, vmax=lim, cmap='RdBu_r',
                  interpolation='nearest')
    c.axvline(DX, color=F.WALL, lw=0.8, ls=':')
    c.set_xlabel('x (m)')
    c.set_yticklabels([])
    cb = fig.colorbar(im, ax=c, fraction=0.046, pad=0.04)
    cb.set_label(T('水位の差 (m)', 'difference of level (m)'))
    F.save(fig, 'timap.webp')


def main():
    fig_setup()
    if os.path.isfile(os.path.join(HERE, 'result', 'Log.txt')):
        fig_storage()
        fig_map()
        fig_timap()
    else:
        print('result/Log.txt not found, so the result figures are not drawn (run ./Run.sh first)')


if __name__ == '__main__':
    main()
