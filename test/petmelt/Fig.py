#!/usr/bin/env python3
"""test/petmelt の図: 可能蒸発散の式(Hamon・Thornthwaite・月別の値)と度日法の融雪。

  python3 Fig.py        → figs/setup.svg(配置と与える気温・暦)・figs/result.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

結果図は ./Run.sh の結果(result_hamon/・result_thorn/・result_monthly/・result_melt/ の Log.txt・evap.csv)を
読み、式の値・規則どおりの積算・連続の解は Check_petmelt.py の関数と値(EVAP・MELT・day_info・log_rows・
melt_cont)で計算する。
"""
import csv
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True             # Check_petmelt.py の import でケースに __pycache__ を作らない
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_petmelt as CK  # noqa: E402

os.chdir(HERE)                             # CK.log_rows は result_<tag>/ を相対で読む
COL = {'hamon': F.SERIES[0], 'thorn': F.SERIES[1], 'monthly': F.SERIES[2], 'swe': F.SERIES[3],
       'surf': F.SERIES[4]}
NAME = {'hamon': T('hamon(Hamon、kc = 1.2)', 'hamon (Hamon, kc = 1.2)'),
        'thorn': T('thorn(Thornthwaite)', 'thorn (Thornthwaite)'),
        'monthly': T('monthly(月別、kc = 0.8)', 'monthly (monthly, kc = 0.8)')}
H = 3600.0


def sec0(c):
    return c['date0'].hour * H + c['date0'].minute * 60.0


def days_of(tag):
    """構成 tag の、ランが触れる暦日の (番号, 日付, 通日, 先頭の時刻 s, 気温, PET mm/day)"""
    c = CK.EVAP[tag]
    out = []
    d = math.floor(sec0(c) / CK.SECDAY)
    while d * CK.SECDAY - sec0(c) < c['tt']:
        out.append((d,) + CK.day_info(c, d))
        d += 1
    return out


def mmdd(date):
    return '%d/%d' % (date.month, date.day)


def evap_rows(tag):
    with open('result_%s/evap.csv' % tag) as f:
        r = list(csv.reader(f))
    ix = {n: k for k, n in enumerate(r[0])}
    return [(float(x[ix['time_s']]), float(x[ix['pet_ref_mmday']])) for x in r[1:]]


def cont_loss(tag, t):
    """連続の解の積算の蒸発量 (m): 暦日 d の間ずっと kc·PET_d"""
    c = CK.EVAP[tag]
    loss = 0.0
    for d, _, _, a, _, petd in days_of(tag):
        b = a + CK.SECDAY
        lo, hi = max(a, 0.0), min(b, t)
        if hi > lo:
            loss += petd * c['kc'] * CK.MMDAY2MS * (hi - lo)
    return loss


def melt_phases():
    """融雪の構成の気温の区間: (始まり s, 終わり s, 名前)"""
    m = CK.MELT
    (t0, v0), (t1, v1) = CK.secs(m['temp'])
    def when(v):
        return t0 + (v - v0) / (v1 - v0) * (t1 - t0)
    a, b, c = when(m['tsnow']), when(m['tmelt']), when(m['train'])
    return [(0.0, a, T('雪のみ', 'snow\nonly')),
            (a, b, T('雨と雪', 'rain and\nsnow')),
            (b, c, T('雨と雪・\n融雪', 'rain, snow,\nmelt')),
            (c, t1, T('雨・融雪', 'rain, melt')),
            (t1, m['tt'], T('雨・融雪(%g ℃ 一定)' % v1, 'rain, melt\n(constant %g °C)' % v1))]


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[0.8, 1.2], hspace=0.42, wspace=0.28)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 平面: 平らな閉領域
    n, dx = 12, 100.0
    L = n * dx
    F.rect(a, 0, 0, L, L, F.WATER, zorder=0)
    F.cellgrid(a, 0, L, 0, L, dx, dx, color='white', lw=0.6)
    F.rect(a, 0, 0, L, L, 'none', ec=F.WALL, lw=2.4, zorder=5)
    F.label(a, L / 2, L * 0.70, T('hamon・thorn・monthly:\n水深 0.1 m の水 → 蒸発散だけで減る',
                                  'hamon, thorn, monthly:\n0.1 m of water,\nlost only to evaporation'),
            ha='center', va='center')
    F.label(a, L / 2, L * 0.30, T('melt: 積雪水量 20 mm\n+ 一様な雨 1 mm/h → 融雪',
                                  'melt: snow water equivalent\n20 mm + uniform rain 1 mm/h\n→ snowmelt'),
            ha='center', va='center')
    F.dim(a, (0, -90), (L, -90), '%g m (%d %s)' % (L, n, T('セル', 'cells')))
    F.dim(a, (-110, 0), (-110, L), '%g m' % L, rotation=90)
    F.note(a, L / 2, -170, T('平ら・閉じた壁。全セルが同じ状態で流れはない',
                             'flat, closed walls; all cells alike, no flow'), ha='center', va='top')
    a.set_xlim(-210, L + 40)
    a.set_ylim(-260, L + 40)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(4 構成で共通)', '(a) Plan (all four configurations)'))

    # (b) hamon・thorn の気温と暦日。その暦日の可能蒸発散は暦日の先頭の気温で決まる
    c0 = CK.EVAP['hamon']
    ser = CK.secs(c0['temp'])
    tt = np.linspace(-12 * H, c0['tt'], 400)
    b.axhline(0.0, color=F.TEXT2, lw=0.8)
    b.plot(tt / H, [CK.interp(ser, x) for x in tt], color=F.THEORY, lw=1.4,
           label=T('気温の系列(t < 0 は最初の値)', 'air temperature series (first value for t < 0)'))
    first = True
    for dd, date, doy, tday, tc, _ in days_of('hamon'):
        b.axvline(tday / H, color=F.GRID, lw=1.0, zorder=0)
        lo, hi = max(tday, -12 * H), min(tday + CK.SECDAY, c0['tt'])
        b.plot([lo / H, hi / H], [tc, tc], color=F.TEXT2, lw=1.2, ls=(0, (4, 2)),
               label=T('その暦日の PET に使う気温(暦日の先頭の値)', "temperature for the day's PET (value at its start)")
               if first else None)
        b.plot([max(tday, -12 * H) / H], [tc], marker='o', ms=5, color=F.TEXT, mec='white', mew=0.8, ls='none')
        F.note(b, (lo + hi) / 2 / H, 25.5, '%s\n(%s %d)' % (mmdd(date), T('通日', 'doy'), doy), ha='center',
               va='bottom', fontsize=7.5)
        first = False
    b.set_xlim(-12, c0['tt'] / H)
    b.set_ylim(-9, 31)
    b.set_xticks(np.arange(0, c0['tt'] / H + 1, 24))
    b.set_xlabel(T('時刻 t (時間)。縦線: 暦日の境目(12 時)', 'time t (h); vertical lines: day boundaries (12:00)'))
    b.set_ylabel(T('気温 (℃)', 'air temperature (°C)'))
    b.set_title(T('(b) hamon・thorn: 気温と暦日(2026 年 3 月、北緯 35°)',
                  '(b) hamon, thorn: temperature and calendar days (March 2026, 35° N)'))
    b.legend(loc='lower right')
    F.grid(b, axis='y')

    # (c) monthly の暦と月の値
    cm = CK.EVAP['monthly']
    for dd, date, doy, tday, _, petd in days_of('monthly'):
        lo, hi = max(tday, 0.0), min(tday + CK.SECDAY, cm['tt'])
        c.plot([lo / H, hi / H], [petd * cm['kc']] * 2, color=COL['monthly'], lw=2.0)
        c.axvline(tday / H, color=F.GRID, lw=1.0, zorder=0)
        F.note(c, (lo + hi) / 2 / H, 1.32, mmdd(date) + (T('\n(閏日)', '\n(leap day)') if date.day == 29 else ''),
               ha='center', va='bottom', fontsize=7.5)
    F.note(c, 30, 0.80, T('2 月 %.1f × 0.8 = %.2f' % (CK.PMON[1], CK.PMON[1] * cm['kc']),
                          'Feb %.1f × 0.8 = %.2f' % (CK.PMON[1], CK.PMON[1] * cm['kc'])), ha='center', va='bottom')
    F.note(c, 69, 1.08, T('3 月 %.1f × 0.8 = %.2f' % (CK.PMON[2], CK.PMON[2] * cm['kc']),
                          'Mar %.1f × 0.8 = %.2f' % (CK.PMON[2], CK.PMON[2] * cm['kc'])), ha='center', va='top')
    c.set_xlim(0, cm['tt'] / H)
    c.set_ylim(0, 1.55)
    c.set_xticks(np.arange(0, cm['tt'] / H + 1, 12))
    c.set_xlabel(T('時刻 t (時間)。縦線: 暦日の境目(6 時)', 'time t (h); vertical lines: day boundaries (06:00)'))
    c.set_ylabel(T('kc × 月の値 (mm/day)', 'kc × monthly value (mm/day)'))
    c.set_title(T('(c) monthly: 2028 年 2 月 28 日 6 時から 4 日', '(c) monthly: 4 days from 2028-02-28 06:00'))
    F.grid(c, axis='y')

    # (d) melt の気温と閾値
    m = CK.MELT
    ms = CK.secs(m['temp'])
    tm = np.linspace(0, m['tt'], 300)
    for k, (lo, hi, name) in enumerate(melt_phases()):
        if k % 2 == 0:
            d.axvspan(lo / H, hi / H, color=F.WINDOW, lw=0, zorder=0)
        F.note(d, (lo + hi) / 2 / H, 8.3, name, ha='center', va='bottom', fontsize=7.5)
    d.plot(tm / H, [CK.interp(ms, x) for x in tm], color=F.THEORY, lw=1.4, label=T('気温', 'air temperature'))
    for v, txt in ((m['train'], T('snow_t_rain = %g ℃(以上はすべて雨)', 'snow_t_rain = %g °C (all rain at or above)')),
                   (m['tmelt'], T('snow_t_melt = %g ℃(超えると融雪)', 'snow_t_melt = %g °C (melt above)')),
                   (m['tsnow'], T('snow_t_snow = %g ℃(以下はすべて雪)', 'snow_t_snow = %g °C (all snow at or below)'))):
        d.axhline(v, color=F.TEXT2, lw=0.9, ls=(0, (4, 2)))
        F.note(d, 71.5, v + 0.15, txt % v, ha='right', va='bottom', fontsize=7.5)
    F.note(d, 1.0, -3.9, T('雨 1 mm/h(一様・一定)。度日係数 4 mm/℃/day',
                           'rain 1 mm/h (uniform, constant); degree-day factor 4 mm/°C/day'), ha='left', va='bottom')
    d.set_xlim(0, m['tt'] / H)
    d.set_ylim(-4.2, 10.0)
    d.set_xticks(np.arange(0, m['tt'] / H + 1, 12))
    d.set_xlabel(T('時刻 t (時間)', 'time t (h)'))
    d.set_ylabel(T('気温 (℃)', 'air temperature (°C)'))
    d.set_title(T('(d) melt: 気温と、雨と雪・融雪の閾値', '(d) melt: temperature and the rain/snow and melt thresholds'))
    F.grid(d, axis='y')
    F.save(fig, 'setup.svg')


def result():
    fig = F.plt.figure(figsize=(11.0, 8.2))
    gs = fig.add_gridspec(2, 12, hspace=0.42, wspace=2.2)
    a = fig.add_subplot(gs[0, 0:6])
    b = fig.add_subplot(gs[0, 6:12])
    c = fig.add_subplot(gs[1, 0:6])
    d = fig.add_subplot(gs[1, 6:9])
    e = fig.add_subplot(gs[1, 9:12])

    # (a) 暦日ごとの可能蒸発散: 式(線)と evap.csv の pet_ref_mmday(点)
    for tag in ('hamon', 'thorn'):
        cc = CK.EVAP[tag]
        first = True
        for dd, date, doy, tday, tc, petd in days_of(tag):
            lo, hi = max(tday, 0.0), min(tday + CK.SECDAY, cc['tt'])
            a.plot([lo / H, hi / H], [petd * cc['kc']] * 2, color=F.THEORY, lw=1.0, ls=(0, (5, 2)),
                   label=T('式(kc × PET_d)', 'formula (kc × PET_d)') if tag == 'hamon' and first else None)
            first = False
        r = [(t, p) for t, p in evap_rows(tag) if t > 0 and int(round(t / H)) % 3 == 0]
        a.plot([t / H for t, _ in r], [p for _, p in r], ls='none', marker='o', ms=3.5, color=COL[tag],
               label=NAME[tag] + T(': evap.csv', ': evap.csv'))
    cold = [tday for dd, date, doy, tday, tc, petd in days_of('hamon') if tc < 0.0]
    hi = cold[-1] + CK.SECDAY
    a.axvspan(0.0, hi / H, color=F.WINDOW, lw=0, zorder=0)
    F.note(a, 2, 1.85, T('気温 0 ℃ 未満の 2 日:\nHamon は正の値(Lu ら 2005 の\n付録の形では 0)、Thornthwaite は 0',
                         'two days below 0 °C:\nHamon is positive (0 in the form\nof Lu et al. 2005, Appendix A);\nThornthwaite is 0'),
           ha='left', va='bottom', fontsize=7.5)
    a.set_xlim(0, 144)
    a.set_ylim(-0.15, 4.2)
    a.set_xticks(np.arange(0, 145, 24))
    a.set_xlabel(T('時刻 t (時間)', 'time t (h)'))
    a.set_ylabel(T('可能蒸発散 kc × PET (mm/day)', 'potential evapotranspiration kc × PET (mm/day)'))
    a.set_title(T('(a) 暦日ごとの可能蒸発散', '(a) PET of each calendar day'))
    a.legend(loc='upper left', fontsize=7.5)
    F.grid(a, axis='y')

    # (b) 積算の蒸発量: Log の S から h0 − S(点)と連続の解(線)
    for tag in ('hamon', 'thorn', 'monthly'):
        cc = CK.EVAP[tag]
        rows = CK.log_rows(tag)
        col = 'S' if 'S' in rows[0][1] else 'S_surf'
        r = [(t, (cc['h0'] - v[col]) * 1e3) for t, v in rows if int(round(t / H)) % 4 == 0]
        tl = np.linspace(0, cc['tt'], 400)
        b.plot(tl / H, [cont_loss(tag, x) * 1e3 for x in tl], color=F.THEORY, lw=1.0, ls=(0, (5, 2)),
               label=T('連続の解(暦日の間ずっと kc × PET_d)', 'continuous (kc × PET_d all through the day)')
               if tag == 'hamon' else None, zorder=2)
        b.plot([t / H for t, _ in r], [x for _, x in r], ls='none', marker='o', ms=3.5, color=COL[tag],
               label=NAME[tag] + T(': 0.1 m − S', ': 0.1 m − S'), zorder=3)
    b.set_xlim(0, 144)
    b.set_ylim(0, 11)
    b.set_xticks(np.arange(0, 145, 24))
    b.set_xlabel(T('時刻 t (時間)', 'time t (h)'))
    b.set_ylabel(T('積算の蒸発量 (mm)', 'cumulative evaporation (mm)'))
    b.set_title(T('(b) 水深の減り', '(b) Loss of water depth'))
    b.legend(loc='upper left', fontsize=7.5)
    F.grid(b, axis='y')

    # (c) 融雪: SWE と地表の水(点)と連続の解(線)
    m = CK.MELT
    mrows = CK.log_rows('melt')
    times = [t for t, _ in mrows]
    cont, t_out_c, _, _ = CK.melt_cont(m, times)
    for k, (lo, hi, name) in enumerate(melt_phases()):
        if k % 2 == 0:
            c.axvspan(lo / H, hi / H, color=F.WINDOW, lw=0, zorder=0)
        F.note(c, (lo + hi) / 2 / H, 101, name, ha='center', va='bottom', fontsize=7)
    tl = np.linspace(0, m['tt'], 600)
    cl, _, _, _ = CK.melt_cont(m, list(tl))
    c.plot(tl / H, [cl[x] * 1e3 for x in tl], color=F.THEORY, lw=1.0, ls=(0, (5, 2)), zorder=2,
           label=T('SWE の連続の解', 'SWE, continuous solution'))
    p = m['p_mmh'] * 1e-3 / H
    c.plot(tl / H, [(m['swe0'] + p * x - cl[x]) * 1e3 for x in tl], color=F.THEORY, lw=1.0, ls=(0, (1, 1.5)),
           zorder=2, label=T('地表の水の連続の解', 'surface water, continuous solution'))
    sel = [(t, v) for t, v in mrows if int(round(t / H)) % 2 == 0]
    c.plot([t / H for t, _ in sel], [(v['S_total'] - v['S_surf'] - v['S_grnd']) * 1e3 for _, v in sel], ls='none',
           marker='o', ms=3.5, color=COL['swe'], label=T('SWE = S_total − S_surf − S_grnd', 'SWE = S_total − S_surf − S_grnd'),
           zorder=3)
    c.plot([t / H for t, _ in sel], [v['S_surf'] * 1e3 for _, v in sel], ls='none', marker='s', ms=3.2,
           color=COL['surf'], label=T('地表の水 S_surf', 'surface water S_surf'), zorder=3)
    c.axvline(t_out_c / H, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(c, t_out_c / H - 0.8, 45, T('積雪がなくなる\n%.2f 時間' % (t_out_c / H), 'snow gone\nat %.2f h' % (t_out_c / H)),
           ha='right', va='center')
    c.set_xlim(0, m['tt'] / H)
    c.set_ylim(0, 112)
    c.set_xticks(np.arange(0, m['tt'] / H + 1, 12))
    c.set_xlabel(T('時刻 t (時間)', 'time t (h)'))
    c.set_ylabel(T('水当量 (mm)', 'water equivalent (mm)'))
    c.set_title(T('(c) melt: 積雪水量と地表の水', '(c) melt: snow water equivalent and surface water'))
    c.legend(loc='center left', bbox_to_anchor=(0.0, 0.62), fontsize=7.5)
    F.grid(c, axis='y')

    # (d) 蒸発散: モデル − 連続の解 (µm) と上限 −Δt·Σ|kc·ΔPET_d|
    for tag in ('hamon', 'thorn', 'monthly'):
        cc = CK.EVAP[tag]
        rows = CK.log_rows(tag)
        col = 'S' if 'S' in rows[0][1] else 'S_surf'
        tv = [t for t, _ in rows]
        diff = [((cc['h0'] - v[col]) - cont_loss(tag, t)) * -1e6 for t, v in rows]
        d.plot([t / H for t in tv], diff, color=COL[tag], lw=1.3, label=tag)
        pets = [p for _, _, _, _, _, p in days_of(tag)]
        bound = CK.DT * sum(abs(y - x) for x, y in zip(pets, pets[1:])) * cc['kc'] * CK.MMDAY2MS
        d.axhline(-bound * 1e6, color=COL[tag], lw=0.9, ls=(0, (2, 2)))
    F.note(d, 2, -2.45, T('破線: 上限 −Δt·Σ|kc·ΔPET_d|', 'dashed: bound −Δt·Σ|kc·ΔPET_d|'), ha='left', va='top',
           fontsize=7.5)
    d.set_xlim(0, 144)
    d.set_ylim(-2.7, 0.3)
    d.set_xticks(np.arange(0, 145, 48))
    d.set_xlabel(T('時刻 t (時間)', 'time t (h)'))
    d.set_ylabel(T('水深: モデル − 連続の解 (µm)', 'depth: model − continuous (µm)'))
    d.set_title(T('(d) 蒸発散の差', '(d) Evaporation: difference'))
    d.legend(loc='upper right', fontsize=7.5)
    F.grid(d, axis='y')

    # (e) 融雪: モデル − 連続の解 (µm) と上限 −Δt × 速さの全変動
    swe = [(v['S_total'] - v['S_surf'] - v['S_grnd']) for _, v in mrows]
    e.plot([t / H for t in times], [(s - cont[t]) * 1e6 for t, s in zip(times, swe)], color=COL['swe'], lw=1.3,
           label='SWE')
    _, _, rate, cuts = CK.melt_cont(m, [0.0])
    tvar = sum(abs(rate(y - 1e-12 * (y - x)) - rate(x + 1e-12 * (y - x))) for x, y in zip(cuts, cuts[1:]))
    e.axhline(-CK.DT * tvar * 1e6, color=COL['swe'], lw=0.9, ls=(0, (2, 2)))
    F.note(e, 1, -CK.DT * tvar * 1e6 - 0.8, T('破線: 上限 −Δt × 速さの全変動', 'dashed: bound −Δt × total variation'),
           ha='left', va='top', fontsize=7.5)
    e.set_xlim(0, m['tt'] / H)
    e.set_ylim(-42, 4)
    e.set_xticks(np.arange(0, m['tt'] / H + 1, 24))
    e.set_xlabel(T('時刻 t (時間)', 'time t (h)'))
    e.set_ylabel(T('SWE: モデル − 連続の解 (µm)', 'SWE: model − continuous (µm)'))
    e.set_title(T('(e) 融雪の差', '(e) Snowmelt: difference'))
    F.grid(e, axis='y')
    F.save(fig, 'result.svg')


if __name__ == '__main__':
    setup()
    result()
