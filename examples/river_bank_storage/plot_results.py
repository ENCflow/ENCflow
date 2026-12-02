#!/usr/bin/env python3
"""examples/river_bank_storage の結果の図と数表。

  python3 plot_results.py        → figs/storage.png・profiles.png・pumping.png(日本語)と数表(画面)
  python3 plot_results.py en     → en/figs/(英語)

make -j4 run の結果(result_<計算>/)を読む。量はすべて洪水の始まり(10 日目)からの時刻と変化で、河道 1 m あたり。
  河岸貯留 V(t)   河岸のセルの (Hg − 10 日目の Hg) の和 × Δy(m³/m。河道のセルは含まない)
  河岸の川の水 R(t)  河岸のセルの Cg / 1000 の和 × Δy(m³/m。川の水を 1000 mg/L で標識した体積)
  地下水位の上昇   (Hg − 10 日目の Hg) / 有効間隙率、川の水の割合 = Cg / Hg / 1000
広い谷の 6 計算には、線形の理論(Hall & Moench 1972。test/gwbank と同じ形)の河岸貯留を細い点線で重ねる。
"""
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

SY, CR, DAY = 0.2, 1000.0, 86400.0
B, H0 = 20.0, 3.0                # 河岸の初めの飽和帯厚 (m)、洪水の水位の上昇量 (m)
T0 = 10 * DAY                    # 洪水の始まり
TP = 30 * DAY                    # 揚水の始まり(洪水の始まりから)
QW = 2.0                         # 揚水 (m³/日、河道 1 m あたり)
DY = {'gravel_30d_narrow_fine': 2.5}
NY = {'gravel_30d_narrow': 41, 'gravel_30d_narrow_fine': 81}
C_G, C_S = '#257de0', '#f47230'  # 砂礫・砂
C_REF = '0.55'


_ERFC = np.vectorize(math.erfc, otypes=[float])


def erfcx(z):
    """exp(z²)·erfc(z)(z >= 0)。大きな z は漸近展開(test/gwbank/Check_gwbank.py と同じ)"""
    z = np.asarray(z, dtype=float)
    out = np.empty_like(z)
    m = z < 25.0
    out[m] = np.exp(z[m] ** 2) * _ERFC(z[m])
    zl = z[~m]
    if zl.size:
        z2 = 2.0 * zl * zl
        tot, term = np.ones_like(zl), np.ones_like(zl)
        for k in range(1, 10):
            term = term * (-(2 * k - 1) / z2)
            tot = tot + term
        out[~m] = tot / (zl * math.sqrt(math.pi))
    return out


def theory(name, t, n=200):
    """線形の理論の河岸貯留 (m³/m): 半無限の帯水層(D = K b / Sy、b = 20 m)と半透水性の河岸(a = K/λ。
    Hall & Moench 1972)の単位の段の応答を、余弦形の水位の上昇で Duhamel 積分する(test/gwbank と同じ形)。
    実効の河岸は河道のセルの中心で、計算の貯留に合わせて河道のセルの縁(x = Δy/2)より外を積分する"""
    k = 1e-3 if name.startswith('gravel') else 1e-4
    lam = 2e-5 if 'clog' in name else 100.0 / DAY
    tau = (30.0 if '_30d' in name else 1.0) * DAY
    a, dd, dy = k / lam, k * B / SY, DY.get(name, 5.0)
    t = np.asarray(t, dtype=float)[:, None]
    wlo, whi = np.sqrt(np.maximum(t - tau, 0.0)), np.sqrt(np.maximum(t, 0.0))
    i = np.arange(n + 1)[None, :]
    w = wlo + (whi - wlo) * i / n                    # u = t − w²(端の √ の特異性を消す)
    u, el = t - w * w, np.maximum(w * w, 1e-6)
    rate = np.where((u >= 0.0) & (u <= tau), H0 * math.pi / tau * np.sin(2.0 * math.pi * u / tau), 0.0)
    beta = np.sqrt(dd * el) / a
    s1 = SY * a * (erfcx(beta) - 1.0 + 2.0 * beta / math.sqrt(math.pi))
    hx = []
    for x in (0.0, dy / 4.0, dy / 2.0):
        xi = x / (2.0 * np.sqrt(dd * el))
        hx.append(_ERFC(xi) - np.exp(-xi * xi) * erfcx(xi + beta))
    f = s1 - SY * (dy / 2.0) / 6.0 * (hx[0] + 4.0 * hx[1] + hx[2])
    c = np.where((i == 0) | (i == n), 1.0, np.where(i % 2 == 1, 4.0, 2.0))
    return (c * rate * f * 2.0 * w).sum(axis=1) * (whi - wlo)[:, 0] / n / 3.0


SHORT_EN = {'gravel_1d': 'gravel, 1 d', 'sand_1d': 'sand, 1 d', 'gravel_1d_clog': 'gravel, 1 d, clogged',
            'gravel_30d': 'gravel, 30 d', 'sand_30d': 'sand, 30 d', 'gravel_30d_narrow': 'gravel, 30 d, narrow',
            'gravel_30d_pump': '30 d flood + pumping', 'gravel_pump_noflood': 'no flood + pumping'}


def label(name, short=False):
    if short and EN:
        return SHORT_EN[name]
    return {
        'gravel_1d': T('砂礫・1 日', 'sandy gravel, 1 day'),
        'gravel_30d': T('砂礫・30 日', 'sandy gravel, 30 days'),
        'sand_1d': T('砂・1 日', 'sand, 1 day'),
        'sand_30d': T('砂・30 日', 'sand, 30 days'),
        'gravel_1d_clog': T('砂礫・1 日・目詰まり', 'sandy gravel, 1 day, clogged'),
        'sand_1d_clog': T('砂・1 日・目詰まり', 'sand, 1 day, clogged'),
        'gravel_30d_narrow': T('砂礫・30 日・狭い谷', 'sandy gravel, 30 days, narrow valley'),
        'gravel_30d_narrow_fine': T('狭い谷・格子半分', 'narrow valley, half grid'),
        'gravel_30d_pump': T('砂礫・30 日・揚水', 'sandy gravel, 30 days, pumping'),
        'gravel_pump_noflood': T('砂礫・洪水なし・揚水', 'sandy gravel, no flood, pumping'),
    }[name]


def times(res):
    out = []
    with open(os.path.join(res, 'FILENUMBER.csv')) as f:
        for line in f:
            if line.startswith('#'):
                continue
            c = [s.strip() for s in line.split(',')]
            if int(c[0]) < 9000:
                out.append((int(c[0]), float(c[2])))
    return out


def load(name):
    res = f'result_{name}'
    ny, dy = NY.get(name, 601), DY.get(name, 5.0)
    t, hg, cg = [], [], []
    for k, tt in times(res):
        p = os.path.join(res, 'Hg%04d.bil' % k)
        if tt < T0 - 1.0 or not os.path.exists(p):
            continue
        t.append(tt - T0)
        hg.append(np.fromfile(p, dtype='<f4')[:ny].astype(float))
        cg.append(np.fromfile(os.path.join(res, 'Cg%04d.bil' % k), dtype='<f4')[:ny].astype(float))
    t, hg, cg = np.array(t), np.array(hg), np.array(cg)
    base = hg[0]
    d = dict(name=name, dy=dy, t=t, x=np.arange(1, ny) * dy, hg=hg, cg=cg, base=base,
             V=(hg[:, 1:] - base[1:]).sum(axis=1) * dy, R=(cg[:, 1:] / CR).sum(axis=1) * dy)
    w = np.genfromtxt(os.path.join(res, 'wq.csv'), delimiter=',', names=True)
    d['wt'] = w['time_s'] - T0
    d['intake'] = w['out_intake_g'] / CR / dy        # 汲んだ川の水 (m³/m。セルの幅 Δx = Δy)
    return d


def at(d, day, key='V'):
    return d[key][np.argmin(abs(d['t'] - day * DAY))]


def metrics(d):
    i = int(np.argmax(d['V']))
    vmax, tpk = d['V'][i], d['t'][i] / DAY
    after = np.where((d['t'] > d['t'][i]) & (d['V'] <= 0.5 * vmax))[0]
    half = d['t'][after[0]] / DAY - tpk if len(after) else float('nan')
    rise = (d['hg'][i, 1:] - d['base'][1:]) / SY
    frac = np.where(d['hg'][i, 1:] > 0, d['cg'][i, 1:] / (d['hg'][i, 1:] * CR), 0.0)
    x_rise = d['x'][rise >= 0.1 * rise.max()].max()
    x_rw = d['x'][frac >= 0.1].max() if (frac >= 0.1).any() else 0.0
    j = int(np.argmin(abs(d['t'] - (d['t'][i] + 60 * DAY))))
    ret = d['V'][i] - d['V'][j]
    share = (d['R'][i] - d['R'][j]) / ret if ret > 0 else float('nan')
    return dict(vmax=vmax, tpk=tpk, half=half, v120=at(d, 120) / vmax, x_rise=x_rise, x_rw=x_rw,
                rmax=d['R'][i], share=share)


def stage_band(ax, tau_d, xmax):
    """河道の水位の上昇を薄い面で描く(右の目盛り。下 1/4 に収める)"""
    tt = np.linspace(0.0, tau_d, 200)
    x = np.concatenate([[-tau_d, 0.0], tt, [tau_d, xmax]])
    y = np.concatenate([[0.0, 0.0], 0.5 * H0 * (1.0 - np.cos(2.0 * math.pi * tt / tau_d)), [0.0, 0.0]])
    ax2 = ax.twinx()
    ax2.fill_between(x, 0.0, y, color='0.85', lw=0, zorder=0)
    ax2.set_ylim(0, 12)
    ax2.set_yticks([0, 1, 2, 3])
    ax2.tick_params(axis='y', colors='0.45', labelsize=8)
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    return ax2


def proxies():
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    return [Line2D([], [], color='k', ls=':', lw=1.0, label=T('線形の理論(Hall & Moench)', 'linear theory (Hall & Moench)')),
            Patch(color='0.85', label=T('河道の水位の上昇(右の目盛り, m)', 'river stage rise (right scale, m)'))]


def fig_storage(D):
    fig, axs = plt.subplots(1, 3, figsize=(13.0, 4.2), gridspec_kw={'width_ratios': [1.0, 1.15, 1.0]})
    ax = axs[0]
    stage_band(ax, 1.0, 10.0)
    for name, col, ls in (('gravel_1d', C_G, '-'), ('gravel_1d_clog', C_G, '--'),
                          ('sand_1d', C_S, '-'), ('sand_1d_clog', C_S, '--')):
        d = D[name]
        ax.plot(d['t'] / DAY, d['V'], ls, color=col, lw=1.6, label=label(name))
        ax.plot(d['t'] / DAY, theory(name, d['t']), ':', color='k', lw=1.0)
    ax.set_xlim(-0.5, 10)
    ax.set_ylim(0, 40)
    ax.set_xlabel(T('洪水の始まりからの時刻 (日)', 'time from the start of the flood (days)'))
    ax.set_ylabel(T('河岸貯留 (m³/河道 1 m)', 'bank storage (m³ per m of river)'))
    h, _ = ax.get_legend_handles_labels()
    ax.legend(handles=h + proxies(), fontsize=7.2, loc='upper right')
    ax.set_title(T('(a) 1 日の洪水', '(a) one-day flood'), fontsize=10, loc='left')

    ax = axs[1]
    stage_band(ax, 30.0, 120.0)
    for name, col, ls in (('gravel_30d', C_G, '-'), ('sand_30d', C_S, '-'),
                          ('gravel_30d_narrow', '#2a9d55', '-'), ('gravel_30d_narrow_fine', '#2a9d55', ':')):
        d = D[name]
        ax.plot(d['t'] / DAY, d['V'], ls, color=col, lw=1.6 if ls == '-' else 2.4, label=label(name))
        if 'narrow' not in name:
            ax.plot(d['t'] / DAY, theory(name, d['t']), ':', color='k', lw=1.0)
    ax.set_xlim(-5, 120)
    ax.set_ylim(0, 240)
    ax.set_xlabel(T('洪水の始まりからの時刻 (日)', 'time from the start of the flood (days)'))
    h, _ = ax.get_legend_handles_labels()
    ax.legend(handles=h + proxies(), fontsize=7.2, loc='upper right')
    ax.set_title(T('(b) 30 日の高い水位', '(b) 30-day high stage'), fontsize=10, loc='left')

    ax = axs[2]
    for name, col, ls in (('gravel_1d', C_G, '-'), ('sand_1d', C_S, '-'), ('gravel_1d_clog', C_G, '--'),
                          ('gravel_30d', C_G, '-.'), ('sand_30d', C_S, '-.'), ('gravel_30d_narrow', '#2a9d55', '-.')):
        d = D[name]
        i = int(np.argmax(d['V']))
        el = (d['t'][i:] - d['t'][i]) / DAY
        ax.semilogx(el[1:], d['V'][i + 1:] / d['V'][i], ls, color=col, lw=1.4, label=label(name, short=True))
    ax.set_xlim(0.1, 120)
    ax.set_ylim(0, 1.0)
    ax.set_xlabel(T('最大の時刻からの経過 (日)', 'days after the maximum'))
    ax.set_ylabel(T('最大値に対する残りの割合', 'fraction of the maximum left'))
    ax.legend(fontsize=7, loc='lower left')
    ax.set_title(T('(c) 戻りの遅さ', '(c) how slowly it returns'), fontsize=10, loc='left')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'storage.png'), dpi=110)
    plt.close(fig)


def fig_profiles(D):
    fig, axs = plt.subplots(2, 2, figsize=(10.5, 7.2))
    shades = ('#0b3d91', '#2f6fd0', '#6aa5e8', '#a7c9f0')
    for row, (name, days, xmax_r, xmax_f) in enumerate((('gravel_1d', (0.5, 2, 10, 60), 600, 60),
                                                        ('gravel_30d', (15, 30, 60, 120), 1500, 150))):
        d = D[name]
        edges = np.concatenate([d['x'] - d['dy'] / 2, [d['x'][-1] + d['dy'] / 2]])   # 河岸のセルの境界(河岸の面 = 2.5 m)
        for day, sh in zip(days, shades):
            k = int(np.argmin(abs(d['t'] - day * DAY)))
            rise = (d['hg'][k, 1:] - d['base'][1:]) / SY
            frac = np.where(d['hg'][k, 1:] > 0, d['cg'][k, 1:] / (d['hg'][k, 1:] * CR), 0.0)
            lab = T(f'{day:g} 日', f'{day:g} d')
            axs[row, 0].plot(d['x'], rise, color=sh, lw=1.6, label=lab)
            axs[row, 1].stairs(frac, edges, color=sh, lw=1.6, label=lab)
        axs[row, 0].set_xlim(0, xmax_r)
        axs[row, 0].set_ylim(0, 3.1)
        axs[row, 0].set_ylabel(T('地下水位の上昇 (m)', 'water-table rise (m)'))
        axs[row, 1].set_xlim(0, xmax_f)
        axs[row, 1].set_ylim(0, 1.05)
        axs[row, 1].set_ylabel(T('地下水のうち川の水の割合', 'fraction of river water in groundwater'))
        for c in (0, 1):
            axs[row, c].set_xlabel(T('河道のセルの中心からの距離 (m)', 'distance from the centre of the channel cell (m)'))
            axs[row, c].legend(fontsize=8, loc='upper right', title=T('洪水の始まりから', 'from the flood start'),
                               title_fontsize=7.5)
    axs[0, 0].set_title(T('(a) 1 日の洪水(砂礫): 地下水位の上昇', '(a) one-day flood (sandy gravel): water-table rise'),
                        fontsize=10, loc='left')
    axs[0, 1].set_title(T('(b) 同: 川の水の届く範囲(横軸は 1/10)', '(b) same: reach of river water (1/10 of the x range)'),
                        fontsize=10, loc='left')
    axs[1, 0].set_title(T('(c) 30 日の高い水位(砂礫): 地下水位の上昇', '(c) 30-day high stage (sandy gravel): water-table rise'),
                        fontsize=10, loc='left')
    axs[1, 1].set_title(T('(d) 同: 川の水の届く範囲(横軸は 1/10)', '(d) same: reach of river water (1/10 of the x range)'),
                        fontsize=10, loc='left')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'profiles.png'), dpi=110)
    plt.close(fig)


def fig_pumping(D):
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.2))
    ax = axs[0]
    for name, col, ls in (('gravel_30d', C_G, '-'), ('gravel_30d_pump', C_G, '--'), ('gravel_pump_noflood', '0.35', '--')):
        d = D[name]
        ax.plot(d['t'] / DAY, d['V'], ls, color=col, lw=1.6, label=label(name))
    ax.axvspan(30, 120, color='0.92', lw=0)
    ax.axhline(0, color=C_REF, lw=0.6)
    ax.set_xlim(0, 120)
    ax.set_xlabel(T('洪水の始まりからの時刻 (日)', 'time from the start of the flood (days)'))
    ax.set_ylabel(T('河岸貯留 (m³/河道 1 m)', 'bank storage (m³ per m of river)'))
    ax.legend(fontsize=8, loc='upper right')
    ax.set_title(T('(a) 河岸貯留(灰色 = 揚水の期間)', '(a) bank storage (grey = pumping period)'), fontsize=10, loc='left')

    ax = axs[1]
    days = np.linspace(0, 90, 91)
    ax.plot(days, QW * days, '-', color='0.15', lw=1.8, label=T('汲んだ水', 'water pumped'))
    for name, col in (('gravel_30d_pump', C_G), ('gravel_pump_noflood', '0.35')):
        d = D[name]
        sel = d['wt'] >= TP
        k0 = int(np.argmin(abs(d['wt'] - TP)))
        ax.plot((d['wt'][sel] - TP) / DAY, d['intake'][sel] - d['intake'][k0], '-', color=col, lw=1.4,
                label=T('汲んだ水のうち川の水: ', 'river water pumped: ') + label(name, short=True))
        k1 = int(np.argmin(abs(d['t'] - TP)))
        sel2 = d['t'] >= TP
        net = d['V'][sel2] - d['V'][k1] + QW * (d['t'][sel2] - TP) / DAY
        ax.plot((d['t'][sel2] - TP) / DAY, net, ':', color=col, lw=1.8,
                label=T('川から河岸への正味の流入: ', 'net inflow from the river: ') + label(name, short=True))
    d = D['gravel_30d']
    k1 = int(np.argmin(abs(d['t'] - TP)))
    sel2 = d['t'] >= TP
    ax.plot((d['t'][sel2] - TP) / DAY, d['V'][sel2] - d['V'][k1], ':', color=C_G, lw=1.0, alpha=0.6,
            label=T('川から河岸への正味の流入: ', 'net inflow from the river: ')
            + T(label('gravel_30d'), '30 d flood, no pumping'))
    ax.axhline(0, color=C_REF, lw=0.6)
    ax.set_xlim(0, 90)
    ax.set_ylim(-100, 290)
    ax.set_xlabel(T('揚水の始まり(洪水の始まりから 30 日)からの日数', 'days from the start of pumping (30 d after the flood start)'))
    ax.set_ylabel(T('累積の体積 (m³/河道 1 m)', 'cumulative volume (m³ per m of river)'))
    ax.legend(fontsize=6.8, loc='upper left')
    ax.set_title(T('(b) 汲んだ水と、川との出入り', '(b) water pumped and exchange with the river'), fontsize=10, loc='left')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'pumping.png'), dpi=110)
    plt.close(fig)


WIDE = ('gravel_1d', 'gravel_30d', 'sand_1d', 'sand_30d', 'gravel_1d_clog', 'sand_1d_clog')


def tables(D):
    print('| ' + ' | '.join([T('計算', 'run'), T('最大の河岸貯留 (m³/m)', 'max storage (m³/m)'),
                              T('最大の時刻 (日)', 'time of max (d)'), T('半分に減るまで (日)', 'to half (d)'),
                              T('120 日に残る割合', 'left at 120 d'), T('地下水位の上昇が届く距離 (m)', 'reach of the rise (m)'),
                              T('川の水が届く距離 (m)', 'reach of river water (m)'),
                              T('戻った水のうち川の水', 'river water in the return')]) + ' |')
    print('|' + '---|' * 8)
    for name in WIDE + ('gravel_30d_narrow', 'gravel_30d_narrow_fine'):
        m = metrics(D[name])
        print(f'| `{name}` | {m["vmax"]:.1f} | {m["tpk"]:.1f} | {m["half"]:.1f} | {100 * m["v120"]:.0f} % | '
              f'{m["x_rise"]:.0f} | {m["x_rw"]:.0f} | {100 * m["share"]:.0f} % |')
    print()
    print(T('線形の理論との比較(広い谷):', 'comparison with the linear theory (wide valley):'))
    for name in WIDE:
        d = D[name]
        th = theory(name, d['t'])
        i, j = int(np.argmax(d['V'])), int(np.argmax(th))
        k = int(np.argmin(abs(d['t'] - 120 * DAY)))
        print(f'  {name}: max model {d["V"][i]:.2f} / theory {th[j]:.2f} m3/m ({100 * (d["V"][i] / th[j] - 1):+.1f} %), '
              f'time {d["t"][i] / DAY:.2f} / {d["t"][j] / DAY:.2f} d; max |diff| {100 * np.max(abs(d["V"] - th)) / th[j]:.1f} % '
              f'of the theory max; at 120 d {d["V"][k]:.2f} / {th[k]:.2f}')
    print()
    print(T('川の水(河岸の最大の時刻): 河岸の川の水 R と、混ざらずに押し込んだ場合の届く距離 R / (Sy b)',
            'river water at the time of max storage: R in the bank and the plug-flow reach R / (Sy b)'))
    for name in WIDE + ('gravel_30d_narrow', 'gravel_30d_narrow_fine'):
        d = D[name]
        i = int(np.argmax(d['V']))
        print(f'  {name}: R {d["R"][i]:.2f} m3/m (V {d["V"][i]:.2f}), plug reach {d["R"][i] / (SY * B) + d["dy"] / 2:.1f} m '
              f'from the channel-cell centre; R at 120 d {at(d, 120, "R"):.2f}')
    print()
    print(T('揚水(洪水の始まりから 30〜120 日、河道 1 m あたり 2 m³/日 = 180 m³/m):',
            'pumping (30-120 d after the flood start, 2 m³/d per m of river = 180 m³/m):'))
    for name in ('gravel_30d_pump', 'gravel_pump_noflood', 'gravel_30d'):
        d = D[name]
        k0 = int(np.argmin(abs(d['wt'] - TP)))
        rw = d['intake'][-1] - d['intake'][k0]
        dv = at(d, 120) - at(d, 30)
        pw = QW * 90.0 if 'pump' in name else 0.0
        print(f'  {name}: storage change {dv:.1f}, pumped {pw:.0f}, river water in pumped {rw:.1f} '
              f'({100 * rw / pw if pw else 0:.0f} %), net from river {dv + pw:.1f} m3/m')


def main():
    names = WIDE + ('gravel_30d_narrow', 'gravel_30d_narrow_fine', 'gravel_30d_pump', 'gravel_pump_noflood')
    D = {n: load(n) for n in names}
    os.makedirs(OUT, exist_ok=True)
    fig_storage(D)
    fig_profiles(D)
    fig_pumping(D)
    tables(D)
    print(f'plot_results: wrote {OUT}/storage.png, profiles.png, pumping.png')


if __name__ == '__main__':
    main()
