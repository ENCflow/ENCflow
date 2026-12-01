#!/usr/bin/env python3
"""examples/tidal_aquifer の図と数表。

  python3 plot_results.py        → figs/*.png(日本語)と数表(画面)
  python3 plot_results.py en     → en/figs/*.png(英語)

make -j4 run の結果(result_*)を読む。図:
  natural.png     止水壁のない帯水層の塩水くさび(6 年後)と、潮汐の振幅・位相の遅れ(Jacob・Ferris の解との比較)
  dam.png         止水壁のある帯水層の断面と、壁を挟む潮汐応答(越流している期間・していない期間)
  plan.png        平面の止水壁を挟む潮汐の振幅(健全な壁・一部が欠けた壁)と、欠けた所からの距離に対する振幅比
  salinized.png   塩水化した帯水層に止水壁を造った場合の 10 年後の断面と、内陸の塩水の体積の変化
"""
import cmath
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

EN = len(sys.argv) > 1 and sys.argv[1] == 'en'
matplotlib.rcParams['font.family'] = ['DejaVu Sans'] if EN else ['IPAGothic', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
T = (lambda ja, en: en) if EN else (lambda ja, en: ja)
OUT = os.path.join('en', 'figs') if EN else 'figs'

# gen_case.py・param_*.txt と同じ値
DX = 20.0
NSEA = 2
GROUND, BASE, CREST = 5.0, -15.0, 1.0
SY = 0.2
K = 1.0e-2
EPS = 0.025
R = 800.0e-3 / (365.25 * 86400.0)      # 涵養 (m/s)
IWALL = NSEA + 15                      # 止水壁の列(0 始まり)
NX_SEC, NY_SEC = 102, 3
NX_PLAN, NY_PLAN = 32, 61
TM2 = 12.42 * 3600.0
OMEGA = 2.0 * math.pi / TM2
AMP = 0.5
YEAR = 365.25 * 86400.0

C_FRESH, C_SALT, C_WALL = '#9ecae1', '#1f4e9c', '0.35'
C1, C2, C3 = '#257de0', '#f47230', '#00b894'      # 系列(固定の順)
C_TH, C_REF = '0.15', '0.55'


def frames(res):
    out = []
    with open(os.path.join(res, 'FILENUMBER.csv')) as f:
        next(f)
        for line in f:
            r = [c.strip() for c in line.split(',')]
            if len(r) >= 3 and int(r[0]) < 9000:
                out.append((int(r[0]), float(r[2])))
    return out


def grid(res, name, k, nx, ny):
    return np.fromfile(os.path.join(res, '%s%04d.bil' % (name, k)), dtype='<f4').astype(float).reshape(ny, nx)


def section(res, k, sd):
    """断面の真ん中の行の地下水位 η と塩水の上面 ζ(海のセルを除く)。sd は土層厚の行"""
    hg = grid(res, 'Hg', k, NX_SEC, NY_SEC)[1]
    hs = grid(res, 'Hgs', k, NX_SEC, NY_SEC)[1]
    base = GROUND - sd
    return base[NSEA:] + hg[NSEA:] / SY, base[NSEA:] + hs[NSEA:] / SY, base[NSEA:]


def sd_row(name):
    return np.loadtxt(os.path.join('data', name))[1]


def xcell(n):
    """陸のセルの中心の、陸の西端からの距離 (m)"""
    return (np.arange(n) + 0.5) * DX


def harmonic(ts, ys):
    """平均・一次の傾き・基本の周期・2 倍の周期の最小二乗。振幅と位相の遅れ(潮位 A sin ωt に対して)と平均"""
    ts = np.asarray(ts)
    tm = ts.mean()
    m = np.column_stack([np.ones_like(ts), (ts - tm) / TM2, np.cos(OMEGA * ts), np.sin(OMEGA * ts),
                         np.cos(2 * OMEGA * ts), np.sin(2 * OMEGA * ts)])
    c, *_ = np.linalg.lstsq(m, np.asarray(ys), rcond=None)
    return np.hypot(c[2], c[3]), -np.arctan2(c[2], c[3]), c[0]


def tidal_profile(res, sd, last=None):
    """各陸のセルの潮汐の振幅・位相の遅れ・平均水位(last 秒より後の出力で)"""
    fr = frames(res)
    t_end = fr[-1][1]
    if last is not None:
        fr = [(k, t) for k, t in fr if t > t_end - last + 1.0]
    else:
        fr = [(k, t) for k, t in fr if t > 0.0]
    ts = [t for _, t in fr]
    eta = np.array([section(res, k, sd)[0] for k, _ in fr])
    out = [harmonic(ts, eta[:, i]) for i in range(eta.shape[1])]
    amp = np.array([o[0] for o in out])
    lag = np.unwrap(np.array([o[1] for o in out]))
    mean = np.array([o[2] for o in out])
    return amp, lag, mean


def strack(x, length):
    """涵養のある帯の島(海岸 x = 0、分水界 x = length)の Dupuit–Ghyben–Herzberg の解(Strack 1976)"""
    phi = R * (2.0 * length * x - x * x) / (2.0 * K)
    b = -BASE
    phit = (1.0 + EPS) * EPS * b * b / 2.0
    eta = np.where(phi <= phit, np.sqrt(2.0 * EPS * phi / (1.0 + EPS)),
                   BASE + np.sqrt(2.0 * phi + (1.0 + EPS) * b * b))
    zeta = np.where(phi <= phit, -eta / EPS, BASE)
    return eta, zeta


def fill_section(ax, x, base, eta, zeta, wall=None):
    edges = np.concatenate([[x[0] - DX / 2], x + DX / 2])
    xs = np.repeat(edges, 2)[1:-1]
    rep = lambda v: np.repeat(v, 2)
    ax.fill_between(xs, rep(base), rep(np.maximum(zeta, base)), color=C_SALT, lw=0)
    ax.fill_between(xs, rep(np.maximum(zeta, base)), rep(eta), color=C_FRESH, lw=0)
    if wall is not None:
        i = wall - NSEA
        ax.fill_between([edges[i], edges[i + 1]], [BASE] * 2, [CREST] * 2, color=C_WALL, lw=0)


def legend_patches(ax, wall=False, loc='lower right'):
    h = [plt.Rectangle((0, 0), 1, 1, color=C_FRESH), plt.Rectangle((0, 0), 1, 1, color=C_SALT)]
    lab = [T('淡水', 'fresh water'), T('塩水', 'salt water')]
    if wall:
        h.append(plt.Rectangle((0, 0), 1, 1, color=C_WALL))
        lab.append(T('止水壁', 'cutoff wall'))
    return h, lab


# ---------------------------------------------------------------------------------------------
def fig_natural():
    sd = sd_row('sec_sd_natural.txt')
    k = frames('result_natural')[-1][0]
    eta, zeta, base = section('result_natural', k, sd)
    x = xcell(len(eta))
    length = (NX_SEC - NSEA) * DX + DX / 2          # 海のセルの中心から東端の面まで
    xe = x + DX / 2                                 # 海のセルの中心からの距離
    eta_a, zeta_a = strack(xe, length)
    amp, lag, mean = tidal_profile('result_natural_tide', sd, last=4 * TM2)

    fig, axs = plt.subplots(1, 3, figsize=(13.0, 3.9), gridspec_kw=dict(width_ratios=[1.35, 1, 1]))
    ax = axs[0]
    fill_section(ax, x, base, eta, zeta)
    ax.plot(xe - DX / 2, zeta_a, '--', color=C_TH, lw=1.0, label=T('Dupuit–Ghyben–Herzberg の解', 'Dupuit–Ghyben–Herzberg solution'))
    ax.set_xlim(0, 1200)
    ax.set_ylim(BASE - 0.5, 2.0)
    ax.set_xlabel(T('海岸からの距離 (m)', 'distance from the coast (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(T('(a) 6 年後の塩水くさび(潮位は固定)', '(a) Saltwater wedge after 6 years (fixed sea level)'), loc='left', fontsize=10)
    h, lab = legend_patches(ax)
    hl, ll = ax.get_legend_handles_labels()
    ax.legend(h + hl, lab + ll, fontsize=8, loc='center right', facecolor='white', edgecolor='none', framealpha=0.9)

    d_fresh = K * (-BASE) / SY                     # 潮汐法の式の b に海面より下の 15 m を使った値
    d_ref = K * (1.0 + EPS) * (-BASE) / SY         # 淡塩2層の拡散率(くさびでは b + εb_s = (1+ε)×15 m。README)
    kk = math.sqrt(OMEGA / (2.0 * d_ref))
    xx = np.linspace(0, 800, 200)
    ax = axs[1]
    ax.semilogy(xx, AMP * np.exp(-kk * xx), color=C_TH, lw=1.1, label=T('Jacob・Ferris の解(D = K(1+ε)b/Sy)', 'Jacob–Ferris (D = K(1+ε)b/Sy)'))
    sel = xe <= 800
    ax.semilogy(xe[sel], amp[sel], 'o', ms=3.2, color=C1, label=T('計算', 'model'))
    ax.set_xlabel(T('海のセルの中心からの距離 (m)', 'distance from the centre of the sea cell (m)'))
    ax.set_ylabel(T('振幅 (m)', 'amplitude (m)'))
    ax.set_title(T('(b) 潮汐の振幅', '(b) Tidal amplitude'), loc='left', fontsize=10)
    ax.legend(fontsize=8, frameon=False)
    ax.grid(alpha=0.25, which='both')
    ax = axs[2]
    ax.plot(xx, kk * xx, color=C_TH, lw=1.1, label=T('Jacob・Ferris の解', 'Jacob–Ferris'))
    ax.plot(xe[sel], lag[sel], 'o', ms=3.2, color=C1, label=T('計算', 'model'))
    ax.set_xlabel(T('海のセルの中心からの距離 (m)', 'distance from the centre of the sea cell (m)'))
    ax.set_ylabel(T('位相の遅れ (rad)', 'phase lag (rad)'))
    ax.set_title(T('(c) 位相の遅れ', '(c) Phase lag'), loc='left', fontsize=10)
    ax.legend(fontsize=8, frameon=False)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'natural.png'), dpi=130)
    plt.close(fig)

    # 数表
    print('== natural: wedge after 6 years vs Dupuit-Ghyben-Herzberg (strip, divide at %.0f m)' % length)
    toe_m = x[np.argmax(zeta <= BASE + 0.01)] if (zeta <= BASE + 0.01).any() else float('nan')
    phit = (1.0 + EPS) * EPS * BASE * BASE / 2.0
    toe_a = length - math.sqrt(length * length - phit * 2.0 * K / R) - DX / 2
    print('  toe of the wedge: model %.0f m (cell centre), solution %.0f m from the land edge' % (toe_m, toe_a))
    for xi in [100, 300, 500]:
        i = int(xi / DX)
        print('  x=%4.0f m: water table %.3f (sol %.3f), interface %.2f (sol %.2f)' % (x[i], eta[i], eta_a[i], zeta[i], zeta_a[i]))
    print('  inland end: water table %.3f m (sol %.3f)' % (eta[-1], eta_a[-1]))
    print('== natural_tide: tidal method (two wells), D = K(1+eps)b/Sy = %.4f m2/s (Kb/Sy = %.3f), 1/k = %.1f m'
          % (d_ref, d_fresh, 1.0 / kk))
    rows = []
    for x1, x2 in [(50, 150), (100, 300), (200, 400)]:
        i1, i2 = int(x1 / DX), int(x2 / DX)
        dx_ = xe[i2] - xe[i1]
        da = OMEGA * dx_ ** 2 / (2.0 * math.log(amp[i1] / amp[i2]) ** 2)
        dp = OMEGA * dx_ ** 2 / (2.0 * (lag[i2] - lag[i1]) ** 2)
        rows.append((xe[i1], xe[i2], amp[i1], amp[i2], lag[i2] - lag[i1], da, dp))
        print('  wells %4.0f-%4.0f m: A %.4f/%.4f, dphi %.3f rad -> D from amplitude %.3f (K %.2e), from phase %.3f (K %.2e)'
              % (xe[i1], xe[i2], amp[i1], amp[i2], lag[i2] - lag[i1], da, da * SY / (-BASE), dp, dp * SY / (-BASE)))
    print('  amplitude next to the sea %.4f m (solution %.4f), mean water table there %.4f m; amplitude at 300 m %.4f m (solution %.4f)'
          % (amp[0], AMP * math.exp(-kk * xe[0]), mean[0], amp[int(290 / DX)], AMP * math.exp(-kk * xe[int(290 / DX)])))
    print('  amplitude / solution: ' + ' '.join('%.0fm %.3f' % (xe[i], amp[i] / (AMP * math.exp(-kk * xe[i]))) for i in (0, 4, 9, 19, 29)))
    return rows


# ---------------------------------------------------------------------------------------------
def window_amp(res, sd, cols, span=2.0 * TM2):
    """span ごとの窓で、指定した陸の列の振幅と平均水位(窓の中央の時刻、振幅、平均)"""
    fr = frames(res)
    ts = np.array([t for _, t in fr])
    hg = np.array([grid(res, 'Hg', k, NX_SEC, NY_SEC)[1] for k, _ in fr])
    base = GROUND - sd
    eta = base[None, :] + hg / SY
    out = []
    t0 = ts[0]
    while t0 + span <= ts[-1] + 1.0:
        m = (ts >= t0) & (ts < t0 + span)
        row = [t0 + span / 2]
        for c in cols:
            a, l, mn = harmonic(ts[m], eta[m, c])
            row += [a, mn]
        out.append(row)
        t0 += span
    return np.array(out)


def fig_dam():
    sd = sd_row('sec_sd_dam.txt')
    k = frames('result_dam')[-1][0]
    eta, zeta, base = section('result_dam', k, sd)
    x = xcell(len(eta))
    iw = IWALL - NSEA
    # 壁の列の η・ζ は、底が天端なので天端からの厚さで読む(section がそうしている)
    amp, lag, mean = tidal_profile('result_dam_wet', sd, last=4 * TM2)
    sea_c, land_c = IWALL - 1, IWALL + 1                      # 壁の海側と内陸側の列(0 始まり、全列で)
    win = window_amp('result_dam_dry', sd, [sea_c, land_c])
    d_ref = K * (1.0 + EPS) * (-BASE) / SY         # fig_natural と同じ
    kk = math.sqrt(OMEGA / (2.0 * d_ref))
    kap = complex(kk, kk)
    xe = x + DX / 2
    lwall = (iw) * DX + DX / 2                                 # 海のセルの中心から壁の海側の面まで

    fig, axs = plt.subplots(2, 2, figsize=(11.5, 7.4))
    ax = axs[0, 0]
    fill_section(ax, x, base, eta, zeta, wall=IWALL)
    ax.axhline(CREST, color=C_TH, lw=0.7, ls='--')
    ax.text(15, CREST + 0.15, T('天端 +1.0 m', 'crest +1.0 m'), fontsize=8, color=C_TH)
    ax.set_xlim(0, 1200)
    ax.set_ylim(BASE - 0.5, 2.5)
    ax.set_xlabel(T('海岸からの距離 (m)', 'distance from the coast (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(T('(a) 止水壁のある帯水層(6 年後)', '(a) Aquifer with a cutoff wall (after 6 years)'), loc='left', fontsize=10)
    h, lab = legend_patches(ax, wall=True)
    ax.legend(h, lab, fontsize=8, loc='lower right', facecolor='white', edgecolor='none', framealpha=0.9)

    ax = axs[0, 1]
    xx = np.linspace(0, lwall, 200)
    ax.plot(xx, AMP * np.exp(-kk * xx), '--', color=C_REF, lw=1.0, label=T('壁のない帯水層の解', 'no wall'))
    ax.plot(xx, [AMP * abs(cmath.cosh(kap * (lwall - v)) / cmath.cosh(kap * lwall)) for v in xx], color=C_TH, lw=1.1,
            label=T('壁で反射する解', 'reflection at the wall'))
    sel = (xe <= 600) & (np.arange(len(xe)) != iw)        # 壁の列は除く
    ax.plot(xe[sel], amp[sel], 'o', ms=3.2, color=C1, label=T('計算(越流している期間)', 'model (overflowing)'))
    ax.axvspan(lwall, lwall + DX, color=C_WALL, lw=0)
    ax.set_xlim(0, 600)
    ax.set_xlabel(T('海のセルの中心からの距離 (m)', 'distance from the centre of the sea cell (m)'))
    ax.set_ylabel(T('振幅 (m)', 'amplitude (m)'))
    ax.set_title(T('(b) 止水壁を挟む潮汐の振幅', '(b) Tidal amplitude across the wall'), loc='left', fontsize=10)
    ax.legend(fontsize=7.8, frameon=False, loc='upper right')
    ax.grid(alpha=0.25)

    days = win[:, 0] / 86400.0
    ax = axs[1, 0]
    ax.plot(days, win[:, 4], '-', color=C1, label=T('内陸側の井戸(壁から 10 m)', 'inland well (10 m from the wall)'))
    ax.plot(days, win[:, 2], '-', color=C2, label=T('海側の井戸(壁から 10 m)', 'seaward well (10 m from the wall)'))
    ax.axhline(CREST, color=C_TH, lw=0.8, ls='--')
    ax.text(days[-1], CREST + 0.03, T('天端', 'crest'), fontsize=8, color=C_TH, ha='right', va='bottom')
    ax.axhline(0.0, color=C_REF, lw=0.6, ls=':')
    ax.text(days[-1], 0.03, T('海面', 'sea level'), fontsize=8, color=C_TH, ha='right', va='bottom')
    ax.set_xlabel(T('乾季の日数(揚水 5 mm/日、涵養なし)', 'days of the dry season (pumping 5 mm/day, no recharge)'))
    ax.set_ylabel(T('地下水位の 2 周期(約 1 日)の平均 (m)', 'water table, mean over 2 tidal cycles (m)'))
    ax.set_title(T('(c) 乾季の揚水で下がる貯留域の水位', '(c) Reservoir level falling with dry-season pumping'), loc='left', fontsize=10)
    ax.legend(fontsize=8, frameon=False, loc='lower left')
    ax.grid(alpha=0.25)

    ax = axs[1, 1]
    ratio = win[:, 3] / win[:, 1]
    ax.plot(days, ratio, '-o', ms=2.5, color=C1)
    ax.set_xlabel(T('乾季の日数', 'days of the dry season'))
    ax.set_ylabel(T('振幅比(内陸側 ÷ 海側)', 'amplitude ratio (inland / seaward)'))
    ax.set_ylim(0, 1.3 * ratio.max())
    ax.set_title(T('(d) 止水壁を挟む井戸の振幅比', '(d) Amplitude ratio of the well pair across the wall'), loc='left', fontsize=10)
    ax.grid(alpha=0.25)
    below = np.where(win[:, 4] < CREST)[0]
    if len(below):
        d0 = days[below[0]]
        for a in (axs[1, 0], axs[1, 1]):
            a.axvline(d0, color=C_REF, lw=0.8, ls=':')
        ax.text(d0 + 1, ax.get_ylim()[1] * 0.92, T('内陸側の水位が\n天端より下に', 'inland level\nbelow the crest'),
                fontsize=8, color=C_TH, va='top')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'dam.png'), dpi=130)
    plt.close(fig)

    print('== dam: after 6 years')
    print('  reservoir water table next to the wall %.3f m, at 1000 m %.3f m, inland end %.3f m; crest %.1f m'
          % (eta[iw + 1], eta[int(1000 / DX)], eta[-1], CREST))
    print('  seaward of the wall: water table %.3f m, interface %.2f m' % (eta[iw - 1], zeta[iw - 1]))
    print('  salt inland of the wall: %.1f m3 per m width' % (((zeta[iw + 1:] - base[iw + 1:]).clip(0) * SY).sum() * DX))
    print('== dam_wet: amplitude seaward of the wall %.4f m (no-wall solution %.4f, reflection solution %.4f), inland %.5f m, ratio %.3f'
          % (amp[iw - 1], AMP * math.exp(-kk * xe[iw - 1]),
             AMP * abs(cmath.cosh(kap * (lwall - xe[iw - 1])) / cmath.cosh(kap * lwall)), amp[iw + 1], amp[iw + 1] / amp[iw - 1]))
    print('  tidal method on a well pair seaward of the wall, ignoring the reflection:')
    i1, i2 = int(90 / DX), int(240 / DX)
    dx_ = xe[i2] - xe[i1]
    da = OMEGA * dx_ ** 2 / (2.0 * math.log(amp[i1] / amp[i2]) ** 2)
    dp = OMEGA * dx_ ** 2 / (2.0 * (lag[i2] - lag[i1]) ** 2)
    print('    wells %.0f-%.0f m: D from amplitude %.3f, from phase %.3f (D = K(1+eps)b/Sy %.3f)' % (xe[i1], xe[i2], da, dp, d_ref))
    print('== dam_dry: windows of 2 tidal cycles (day, seaward amp, inland amp, ratio, inland mean level)')
    for r in win[::5]:
        print('  day %5.1f: %.4f %.5f %.4f  level %.3f' % (r[0] / 86400.0, r[1], r[3], r[3] / r[1], r[4]))
    return win


# ---------------------------------------------------------------------------------------------
def plan_amp(res):
    fr = frames(res)
    t_end = fr[-1][1]
    fr = [(k, t) for k, t in fr if t > t_end - 2 * TM2 + 1.0]
    ts = np.array([t for _, t in fr])
    eta = np.array([BASE + grid(res, 'Hg', k, NX_PLAN, NY_PLAN) / SY for k, _ in fr])
    tm = ts.mean()
    m = np.column_stack([np.ones_like(ts), (ts - tm) / TM2, np.cos(OMEGA * ts), np.sin(OMEGA * ts)])
    c, *_ = np.linalg.lstsq(m, eta.reshape(len(ts), -1), rcond=None)
    return np.hypot(c[2], c[3]).reshape(NY_PLAN, NX_PLAN)


def amp_label(v):
    """等値線のラベル(1 cm 以上は cm、未満は mm)"""
    return ('%g cm' % round(v * 100, 3)) if v >= 0.01 else ('%g mm' % round(v * 1000, 3))


def fig_plan():
    a_int = plan_amp('result_plan_intact')
    a_gap = plan_amp('result_plan_gap')
    jc = NY_PLAN // 2
    fig = plt.figure(figsize=(12.5, 5.6))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 1.45], height_ratios=[1, 0.045], hspace=0.32, wspace=0.32)
    axs = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[:, 2])]
    cax = fig.add_subplot(gs[1, 0:2])
    ext = [0, (NX_PLAN - NSEA) * DX, -(NY_PLAN / 2) * DX, (NY_PLAN / 2) * DX]
    # 壁の海側は 10 cm・20 cm、内陸側は欠けた所から漏れる振幅(壁の面に重なる 2〜5 cm は描かない)
    lv_sea = [0.1, 0.2]
    lv_land = [0.001, 0.002, 0.005, 0.01]
    for ax, a, title in ((axs[0], a_int, T('(a) 健全な壁', '(a) Intact wall')),
                         (axs[1], a_gap, T('(b) 中央の 60 m が欠けた壁', '(b) Wall with a 60 m gap'))):
        land = np.log10(np.maximum(a[:, NSEA:], 1e-5))
        im = ax.imshow(land, extent=ext, origin='upper', cmap='Blues', vmin=-4, vmax=math.log10(0.5), aspect='equal')
        xs = (np.arange(NX_PLAN - NSEA) + 0.5) * DX
        ys = (jc - np.arange(NY_PLAN)) * DX
        cs = ax.contour(xs, ys, a[:, NSEA:], levels=lv_sea, colors='0.15', linewidths=0.6)
        ax.clabel(cs, fmt=amp_label, fontsize=6.5)
        if a is a_gap:
            # 内陸側のラベルは欠けた所の中央の行(y = 0)の上に置く(自動では壁の面に沿った所に付く)
            cs = ax.contour(xs, ys, a[:, NSEA:], levels=lv_land, colors='0.15', linewidths=0.6)
            row = a[jc, NSEA:]
            pos = []
            for lv in lv_land:
                i = np.where((row[:-1] >= lv) & (row[1:] < lv) & (xs[:-1] > (IWALL - NSEA) * DX))[0]
                if len(i):
                    pos.append((xs[i[0]] + DX * (row[i[0]] - lv) / (row[i[0]] - row[i[0] + 1]), 0.0))
            ax.clabel(cs, fmt=amp_label, fontsize=6.5, manual=pos)
        wx = (IWALL - NSEA) * DX
        wall = np.ones(NY_PLAN, bool)
        if a is a_gap:
            wall[jc - 1:jc + 2] = False
        for j in range(NY_PLAN):
            if wall[j]:
                ax.add_patch(plt.Rectangle((wx, ys[j] - DX / 2), DX, DX, color=C_WALL, lw=0))
        ax.set_xlabel(T('海岸からの距離 (m)', 'distance from the coast (m)'))
        ax.set_title(title, loc='left', fontsize=10)
    axs[0].set_ylabel(T('海岸に沿った距離 (m)', 'distance along the coast (m)'))
    cb = fig.colorbar(im, cax=cax, orientation='horizontal')
    cb.set_label(T('潮汐の振幅 (m、対数目盛)。灰色の帯は止水壁', 'tidal amplitude (m, log scale); grey strip: cutoff wall'))
    cb.set_ticks([-4, -3, -2, -1])
    cb.set_ticklabels(['0.0001', '0.001', '0.01', '0.1'])
    ax = axs[2]
    off = np.arange(0, NY_PLAN - jc) * DX
    ratio = a_gap[jc:, IWALL + 1] / a_gap[jc:, IWALL - 1]
    ax.semilogy(off, ratio, '-o', ms=3, color=C1)
    ax.axhline(0.001 / 0.05, color=C_REF, ls=':', lw=0.8)
    ax.text(off[-1], 0.001 / 0.05 * 1.2, T('内陸側の振幅 1 mm\n(水位計の分解能の目安)', 'inland amplitude 1 mm\n(a logger resolution)'),
            fontsize=7.5, color=C_TH, ha='right', va='bottom')
    ax.set_xlabel(T('欠けた所の中央から壁に沿った距離 (m)', 'distance along the wall from the centre of the gap (m)'))
    ax.set_ylabel(T('壁の両側の井戸の振幅比(内陸側 ÷ 海側)', 'amplitude ratio of the well pair (inland / seaward)'))
    ax.set_title(T('(c) 欠けた所を見つけられる範囲(井戸は壁から 10 m)', '(c) How far a well pair detects the gap (wells 10 m from the wall)'),
                 loc='left', fontsize=10)
    ax.grid(alpha=0.25, which='both')
    fig.savefig(os.path.join(OUT, 'plan.png'), dpi=130, bbox_inches='tight')
    plt.close(fig)
    print('== plan: amplitude ratio inland/seaward of the wall along the wall from the gap centre')
    for d in [0, 20, 40, 60, 100, 200, 400, 600]:
        j = jc + int(d / DX)
        if j < NY_PLAN:
            print('  %4d m: seaward %.4f inland %.5f ratio %.4f' % (d, a_gap[j, IWALL - 1], a_gap[j, IWALL + 1],
                                                                  a_gap[j, IWALL + 1] / a_gap[j, IWALL - 1]))
    print('  intact wall: max inland amplitude %.2e m' % a_int[:, IWALL + 1:].max())


# ---------------------------------------------------------------------------------------------
def salt_series(res, sd, lo):
    fr = frames(res)
    base = GROUND - sd
    out = []
    for k, t in fr:
        hs = grid(res, 'Hgs', k, NX_SEC, NY_SEC)[1]
        out.append((t / YEAR, hs[lo:].sum() * DX))
    return np.array(out)


def fig_salinized():
    cases = [('salinized_nodam', 'sec_sd_natural.txt', T('壁なし', 'no wall'), C2),
             ('salinized_dam', 'sec_sd_dam.txt', T('壁あり(f_salt_sill = 1)', 'wall (f_salt_sill = 1)'), C1),
             ('salinized_dam_nosill', 'sec_sd_dam.txt', T('壁あり(f_salt_sill = 0)', 'wall (f_salt_sill = 0)'), C3)]
    fig, axs = plt.subplots(1, 3, figsize=(13.0, 3.8), gridspec_kw=dict(width_ratios=[1.2, 1.2, 1]))
    series = {}
    for ax, (case, sdf, label, col) in zip(axs[:2], cases[:2]):
        sd = sd_row(sdf)
        k = frames('result_' + case)[-1][0]
        eta, zeta, base = section('result_' + case, k, sd)
        x = xcell(len(eta))
        fill_section(ax, x, base, eta, zeta, wall=None if case.endswith('nodam') else IWALL)
        ax.set_xlim(0, 1200)
        ax.set_ylim(BASE - 0.5, 2.5)
        ax.set_xlabel(T('海岸からの距離 (m)', 'distance from the coast (m)'))
        ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
        ax.set_title((T('(a) ', '(a) ') if case.endswith('nodam') else T('(b) ', '(b) ')) + label + T('(10 年後)', ' (after 10 years)'),
                     loc='left', fontsize=10)
    h, lab = legend_patches(axs[1], wall=True)
    axs[1].legend(h, lab, fontsize=8, loc='lower right', facecolor='white', edgecolor='none', framealpha=0.9)
    ax = axs[2]
    lo = IWALL + 1
    for case, sdf, label, col in cases:
        s = salt_series('result_' + case, sd_row(sdf), lo)
        series[case] = s
        ax.plot(s[:, 0], s[:, 1] / s[0, 1] * 100.0, '-o', ms=2.5, color=col, label=label)
    ax.set_xlabel(T('年', 'years'))
    ax.set_ylabel(T('内陸の塩水の体積(初めの %)', 'inland salt water (% of initial)'))
    ax.set_ylim(0, 105)
    ax.set_title(T('(c) 壁の位置より内陸の塩水', '(c) Salt inland of the wall position'), loc='left', fontsize=10)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8, frameon=False, loc='lower left')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'salinized.png'), dpi=130)
    plt.close(fig)
    print('== salinized: salt water inland of the wall (x > 320 m), % of initial')
    for case in series:
        s = series[case]
        yrs = [1, 2, 5, 10]
        vals = [s[np.argmin(abs(s[:, 0] - y)), 1] / s[0, 1] * 100.0 for y in yrs]
        print('  %-22s ' % case + ' '.join('%dy %.1f%%' % (y, v) for y, v in zip(yrs, vals)))
    for case, sdf, label, col in cases[1:]:
        sd = sd_row(sdf)
        k = frames('result_' + case)[-1][0]
        eta, zeta, base = section('result_' + case, k, sd)
        iw = IWALL - NSEA
        print('  %s: next to the wall: water table %.3f, salt surface %+.3f (crest %+.1f)' % (case, eta[iw + 1], zeta[iw + 1], CREST))


# ---------------------------------------------------------------------------------------------
def tide_at(name, ts):
    """&list_tide の折れ線(tival。分, m)を時刻 ts (s) で読む"""
    tm, tv = [], []
    with open(os.path.join('data', name)) as f:
        for line in f:
            if 'tival' in line:
                a, b = line.split('=')[1].split(',')
                tm.append(float(a) * 60.0)
                tv.append(float(b))
    return np.interp(ts, tm, tv)


def levels(res, sd, cols, t0, t1):
    """t0〜t1 の出力の、指定した列(全列で 0 始まり)の地下水位"""
    fr = [(k, t) for k, t in frames(res) if t0 - 1.0 <= t <= t1 + 1.0]
    ts = np.array([t for _, t in fr])
    base = GROUND - sd
    eta = np.array([(base + grid(res, 'Hg', k, NX_SEC, NY_SEC)[1] / SY)[cols] for k, _ in fr])
    return ts, eta


def detrend(ts, y):
    """平均と一次の傾きを除いた値(乾季の水位の低下を除いて、振動だけを見る)。2 周期の窓では正弦も一次の
    傾きと相関するので、平均・傾き・M2・M4 を同時に当てはめ、平均と傾きの分だけを引く"""
    tc = ts - ts.mean()
    m = np.column_stack([np.ones_like(ts), tc, np.cos(OMEGA * ts), np.sin(OMEGA * ts),
                         np.cos(2 * OMEGA * ts), np.sin(2 * OMEGA * ts)])
    c, *_ = np.linalg.lstsq(m, y, rcond=None)
    return y - (c[0] + c[1] * tc)


def fig_wells():
    sd_n = sd_row('sec_sd_natural.txt')
    sd_d = sd_row('sec_sd_dam.txt')
    # (a) 止水壁のない帯水層: 最後の 2 周期の、海と 4 本の井戸の水位
    t_end = frames('result_natural_tide')[-1][1]
    wells = [(NSEA + 0, 20), (NSEA + 4, 100), (NSEA + 9, 200), (NSEA + 14, 300)]   # (列, 海のセルの中心からの距離)
    ts, eta = levels('result_natural_tide', sd_n, [c for c, _ in wells], t_end - 2 * TM2, t_end)
    th = (ts - ts[0]) / 3600.0
    # (b)〜(e) 乾季: 越流している 3 日目と、越流が止まった 30 日目の 2 周期。壁を挟む井戸の組
    # (潮汐は乾季の計算の始めから与えるので、初めの 1〜2 日は潮汐の立ち上がりを含む。3 日目から使う)
    sea_c, land_c = IWALL - 1, IWALL + 1
    t_a = round(3.0 * 86400.0 / TM2) * TM2
    t_b = round(30.0 * 86400.0 / TM2) * TM2
    wins = []
    for t0 in (t_a, t_b):
        tw, ew = levels('result_dam_dry', sd_d, [sea_c, land_c], t0, t0 + 2 * TM2)
        wins.append((tw, ew))

    fig = plt.figure(figsize=(13.0, 6.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.35, 1, 1], hspace=0.42, wspace=0.28)
    ax = fig.add_subplot(gs[:, 0])
    ax.plot(th, tide_at('tide_30d.txt', ts), color=C_TH, lw=1.3, label=T('海(潮位)', 'sea (tide)'))
    for (c, d), col in zip(wells, (C1, C2, C3, '#8e44ad')):
        ax.plot(th, eta[:, wells.index((c, d))], color=col, lw=1.3, label=T('%d m の井戸' % d, 'well at %d m' % d))
    ax.set_xlabel(T('時間 (h。潮汐を与えて 29 日目から)', 'time (h; from day 29 of the tide)'))
    ax.set_ylabel(T('水位 (m)', 'water level (m)'))
    ax.set_title(T('(a) 止水壁のない帯水層の井戸の水位', '(a) Well levels in the aquifer without a wall'), loc='left', fontsize=10)
    ax.legend(fontsize=8, frameon=False, loc='lower left', ncol=2,
              title=T('距離は海のセルの中心から', 'distance from the centre of the sea cell'), title_fontsize=8)
    ax.set_ylim(-0.62, 0.75)
    ax.grid(alpha=0.25)
    titles = [T('越流している 3 日目', 'day 3, overflowing'), T('越流が止まった 30 日目', 'day 30, no overflow')]
    rows = [(0, T('海側の井戸', 'seaward well'), C2, 100.0, 'cm', T('(b)', '(b)'), T('(c)', '(c)')),
            (1, T('内陸側の井戸', 'inland well'), C1, 1000.0, 'mm', T('(d)', '(d)'), T('(e)', '(e)'))]
    for r, name, col, fac, unit, la, lb in rows:
        ylim = 0.0
        axs = []
        for w, ((tw, ew), title, lab) in enumerate(zip(wins, titles, (la, lb))):
            ax = fig.add_subplot(gs[r, 1 + w])
            y = detrend(tw, ew[:, r]) * fac
            ax.plot((tw - tw[0]) / 3600.0, y, color=col, lw=1.3)
            ax.axhline(0.0, color='0.7', lw=0.6)
            ylim = max(ylim, np.abs(y).max())
            ax.set_title('%s %s: %s' % (lab, name, title), loc='left', fontsize=9.5)
            ax.set_xlabel(T('時間 (h)', 'time (h)'))
            if w == 0:
                ax.set_ylabel(T('平均と傾きを除いた水位 (%s)' % unit, 'level minus mean and trend (%s)' % unit))
            ax.grid(alpha=0.25)
            axs.append(ax)
        for ax in axs:
            ax.set_ylim(-1.25 * ylim, 1.25 * ylim)
    fig.savefig(os.path.join(OUT, 'wells.png'), dpi=130, bbox_inches='tight')
    plt.close(fig)
    print('== wells: natural_tide last 2 cycles, amplitude (max-min)/2 at 20/100/200/300 m: '
          + ' '.join('%.3f' % ((eta[:, i].max() - eta[:, i].min()) / 2) for i in range(len(wells))))
    for (tw, ew), name in zip(wins, ('overflowing (day %.1f)' % (wins[0][0][0] / 86400), 'no overflow (day %.1f)' % (wins[1][0][0] / 86400))):
        print('  dam_dry %s: seaward half range %.4f m, inland half range (detrended) %.5f m, inland mean level %.3f m'
              % (name, np.ptp(detrend(tw, ew[:, 0])) / 2, np.ptp(detrend(tw, ew[:, 1])) / 2, ew[:, 1].mean()))


def main():
    os.makedirs(OUT, exist_ok=True)
    fig_natural()
    fig_dam()
    fig_plan()
    fig_salinized()
    fig_wells()


if __name__ == '__main__':
    main()
