#!/usr/bin/env python3
"""test/meteo の図: 気温の入力と補正・可能蒸発散・雨と雪の分離・融雪の検定。

  python3 Fig.py        → figs/setup_pet.svg・figs/setup_snow.svg(配置)、figs/result_pet.svg・
                          figs/result_snow.svg(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param_*.txt と data_meteo/ から描く。結果図は ./Run.sh の結果(result_e2/ など)を読み、
式の値と判定の量は Check_meteo.py の関数で計算する。
"""
import datetime as dtm
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True             # Check_meteo.py の import でケースに __pycache__ を作らない
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_meteo as CK  # noqa: E402

COL = {'e2': F.SERIES[0], 'e3': F.SERIES[1], 'e4': F.SERIES[2], 'sm': F.SERIES[3]}


def arrays(d):
    """Check_meteo の並び(リスト。分布は [j][i])の辞書 → numpy の配列の辞書"""
    return {k: np.asarray(v, dtype=float) for k, v in d.items()}


def read_log(c):
    """Check_meteo.read_log の結果を numpy の配列で"""
    tl, lv = CK.read_log(c)
    return np.asarray(tl), np.asarray(lv)
BANDS_SM = ((0, T('西(1〜2 列)', 'west (columns 1–2)')), (2, T('中(3〜4 列)', 'middle (columns 3–4)')),
            (4, T('東(5〜6 列)', 'east (columns 5–6)')))


def bands_sl(c):
    """構成 sl の 4 段(西から 2 列ずつ): (列の番号 0 始まり, 標高, 名前)"""
    return [(i, c.z[0][i], T('標高 %.0f m' % c.z[0][i], 'z = %.0f m' % c.z[0][i])) for i in range(0, c.nx, 2)]


def thresholds(ax, sn):
    """雪・雨と雪・雨の境の気温(snow_t_snow・snow_t_rain)の点線。凡例に 1 行で書く"""
    for n, v in enumerate((sn['tsnow'], sn['train'])):
        ax.axhline(v, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)), zorder=1,
                   label=T('点線: %g ℃ 以下は雪、%g ℃ 以上は雨' % (sn['tsnow'], sn['train']),
                           'dotted: snow at or below %g °C, rain at or above %g °C' % (sn['tsnow'], sn['train']))
                   if n == 0 else None)


def rain_span(ax, c, y, label=True):
    """雨の期間(強度が正の区間)を淡く塗る"""
    ts, vs = c.precip['ser']
    t1 = max(t for t, v in zip(ts, vs) if v > 0) / 3600.0
    ax.axvspan(0, t1, color=F.WINDOW, lw=0, zorder=0)
    if label:
        F.note(ax, t1 / 2, y, T('雨 %g mm/h' % max(vs), 'rain %g mm/h' % max(vs)), ha='center', va='top')


# ---------------------------------------------------------------------
# 配置図
# ---------------------------------------------------------------------
def setup_pet():
    e2, e3, e4 = CK.Case('e2'), CK.Case('e3'), CK.Case('e4')
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.25, 1.0]))

    # (a) 構成 e3・e4 の気温
    d = np.linspace(0.0, 366.0, 1465)
    tb3 = np.array([CK.temp_set(e3, x * CK.SECDAY)[0] for x in d])
    lap = e3.meteo['gam'] * (e3.z[0][0] - e3.meteo['zref'])
    a.plot(d, tb3, color=COL['e3'], lw=1.6, label=T('e3: 基準標高 %.0f m の気温(系列 + オフセット)' % e3.meteo['zref'],
                                                    'e3: temperature at the reference %.0f m (series + offset)'
                                                    % e3.meteo['zref']))
    a.plot(d, tb3 - lap, color=COL['e3'], lw=1.2, ls=(0, (4, 2)),
           label=T('e3: セルの気温(標高 %.0f m。%.1f ℃ 低い)' % (e3.z[0][0], lap),
                   'e3: cell temperature (z = %.0f m, %.1f °C lower)' % (e3.z[0][0], lap)))
    tb4 = np.array([CK.temp_set(e4, x * CK.SECDAY)[0] for x in d[d <= 365.0]])
    a.plot(d[d <= 365.0], tb4, color=COL['e4'], lw=1.6, label=T('e4: 気温(系列)', 'e4: temperature (series)'))
    ts, vs = e4.meteo['tser']
    a.plot(np.array(ts) / CK.SECDAY, vs, ls='none', marker='o', ms=3.5, color=COL['e4'], mec='white', mew=0.6)
    # e4 の平年の月平均(熱指数 I に使う): 各月の 15 日に置く
    p4 = CK.nml(e4.param)['list_evap']
    tn = [float(x) for x in p4['temp_normal']]
    md, mv = [], []
    for k in range(13):
        y, m = e4.date0.year + (e4.date0.month - 1 + k) // 12, (e4.date0.month - 1 + k) % 12 + 1
        dd = (dtm.date(y, m, 15) - e4.date0).days
        if 0 <= dd <= 365:
            md.append(dd)
            mv.append(tn[m - 1])
    a.plot(md, mv, ls='none', marker='s', ms=4.5, mfc='white', mec=COL['e4'], mew=1.2,
           label=T('e4: 平年の月平均気温(熱指数 I に使う)', 'e4: monthly normals (for the heat index I)'))
    a.axhline(0.0, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(a, 5, -1.2, T('0 ℃ 以下では Thornthwaite の値は 0', 'Thornthwaite gives 0 at or below 0 °C'),
           ha='left', va='top', fontsize=7.5)
    a.set_xlim(0, 366)
    a.set_ylim(-9, 31)
    a.set_xlabel(T('経過日(t = 0 から)', 'days from t = 0'))
    a.set_ylabel(T('気温 (℃)', 'temperature (°C)'))
    a.set_title(T('(a) 構成 e3(%s〜)・e4(%s〜)の気温' % (e3.date0.isoformat(), e4.date0.isoformat()),
                  '(a) Temperature of configurations e3 (from %s) and e4 (from %s)'
                  % (e3.date0.isoformat(), e4.date0.isoformat())))
    a.legend(loc='upper left', fontsize=7)
    F.grid(a)

    # (b) 構成 e2 の月別の値(暦の月ごとに一定)
    days = np.arange(0, 367)
    vals = []
    for dd in days:
        mo, _ = CK.calendar(e2, int(dd))
        vals.append(e2.evap['pmon'][mo - 1])
    x = days - e2.sec0 / CK.SECDAY                      # 暦日 dd の先頭の時刻(日)
    b.step(x, vals, where='post', color=COL['e2'], lw=1.6,
           label=T('e2: evap_monthly(暦の月の値)', 'e2: evap_monthly (value of the calendar month)'))
    for dd in days:
        dte = e2.date0 + dtm.timedelta(days=int(dd))
        if dte.day == 1:
            b.axvline(dd - e2.sec0 / CK.SECDAY, color=F.GRID, lw=0.6, zorder=0)
            F.note(b, dd - e2.sec0 / CK.SECDAY + 15, 4.55, T('%d月' % dte.month, dte.strftime('%b')), ha='center',
                   va='bottom', fontsize=7)
    b.set_xlim(-e2.sec0 / CK.SECDAY, 366)
    b.set_ylim(0, 4.9)
    b.set_xlabel(T('経過日(t = 0 から)', 'days from t = 0'))
    b.set_ylabel(T('可能蒸発散 (mm/day)', 'potential evapotranspiration (mm/day)'))
    b.set_title(T('(b) 構成 e2(%s 12:00〜)の月別の値' % e2.date0.isoformat(),
                  '(b) Monthly values of configuration e2 (from %s 12:00)' % e2.date0.isoformat()))
    b.legend(loc='lower center', fontsize=7)
    F.grid(b, axis='y')
    fig.tight_layout()
    F.save(fig, 'setup_pet.svg')


def setup_snow():
    sm, sl = CK.Case('sm'), CK.Case('sl')
    fig, (a, b, k) = F.figure(1, 3, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.0, 0.9, 1.0]))
    th = np.arange(0, sm.nt + 1, 10) * sm.dt

    # (a) 構成 sm: 気温の地図(12 時間ごとの 4 枚)+ オフセット
    rain_span(a, sm, 9.6)
    for n, (i, lab) in enumerate(BANDS_SM):
        v = np.array([CK.temp_cells(sm, t)[0][i] for t in th])
        a.plot(th / 3600.0, v, color=F.SERIES[n], lw=1.6, label=lab)
    thresholds(a, sm.snow)
    a.set_xlim(0, 96)
    a.set_xticks(range(0, 97, 12))
    a.set_ylim(-9, 10)
    a.set_yticks(range(-8, 11, 2))
    a.set_xlabel(T('時刻 (時間)', 'time (h)'))
    a.set_ylabel(T('セルの気温 (℃)', 'cell temperature (°C)'))
    a.set_title(T('(a) 構成 sm: 気温の地図 + オフセット', '(a) sm: temperature maps + offset'))
    a.legend(loc='lower left', fontsize=7)
    F.grid(a)

    # (b) 構成 sl の断面: 標高 4 段、気温と降水の基準標高
    xc = (np.arange(sl.nx) + 0.5) * sl.dx
    F.section(b, xc, np.asarray(sl.z[0]), zmin=0.0)
    m = sl.meteo
    for zr, txt in ((m['zref'], T('気温の基準 %.0f m' % m['zref'], 'temperature reference %.0f m' % m['zref'])),
                    (m['pzref'], T('降水の基準 %.0f m' % m['pzref'], 'precipitation reference %.0f m' % m['pzref']))):
        b.axhline(zr, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=4)
        F.note(b, 5, zr + 25, txt, ha='left', va='bottom', fontsize=7)
    for n, (i, z, _) in enumerate(bands_sl(sl)):
        dtc = -m['gam'] * (z - m['zref']) + 0.0
        fac = max(0.0, 1.0 + m['plgrad'] * (z - m['pzref']))
        F.note(b, xc[i] + sl.dx / 2, z - 30, T('気温 %+.1f ℃\n降水 ×%.1f' % (dtc, fac),
                                               'temp. %+.1f °C\nprecip. ×%.1f' % (dtc, fac)),
               ha='center', va='top', fontsize=7, color=F.TEXT, bbox=dict(fc=F.GROUND, ec='none', pad=0.5), zorder=5)
    b.set_xlim(0, sl.nx * sl.dx)
    b.set_ylim(0, 1900)
    b.set_xlabel(T('x (m)', 'x (m)'))
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 構成 sl の断面(2 列ずつ 4 段)', '(b) sl: section (4 steps of 2 columns)'))

    # (c) 構成 sl: 段ごとの気温(系列 + オフセット − 減率 × 標高差)
    rain_span(k, sl, 9.6)
    for n, (i, z, lab) in enumerate(bands_sl(sl)):
        v = np.array([CK.temp_cells(sl, t)[0][i] for t in th])
        k.plot(th / 3600.0, v, color=F.SERIES[n], lw=1.6, label=lab)
    thresholds(k, sl.snow)
    k.set_xlim(0, 96)
    k.set_xticks(range(0, 97, 12))
    k.set_ylim(-9, 10)
    k.set_yticks(range(-8, 11, 2))
    k.set_xlabel(T('時刻 (時間)', 'time (h)'))
    k.set_ylabel(T('セルの気温 (℃)', 'cell temperature (°C)'))
    k.set_title(T('(c) 構成 sl: 段ごとの気温', '(c) sl: temperature of each step'))
    k.legend(loc='lower left', fontsize=7, ncol=2)
    F.grid(k)
    fig.tight_layout()
    F.save(fig, 'setup_snow.svg')


# ---------------------------------------------------------------------
# 結果図
# ---------------------------------------------------------------------
def ratio_panel(ax, items, title, xlabel):
    """判定の量を許容に対する比で並べる(1 以下が合格)。items = [(名前, 値, 許容, 色)]"""
    lo = 1e-6
    yy = np.arange(len(items))[::-1]
    ax.axvspan(lo, 1.0, color=F.BAND, lw=0, zorder=0)
    for y0, (lab, val, tol, col) in zip(yy, items):
        r = val / tol
        if r > 0:
            ax.barh(y0, max(r, lo) - lo, left=lo, height=0.55, color=col)
            F.note(ax, max(r, lo) * 1.4, y0, '%.2e' % val, va='center', fontsize=7)
        else:
            F.note(ax, lo * 1.4, y0, T('0(一致)', '0 (exact)'), va='center', fontsize=7)
    ax.set_xscale('log')
    ax.set_xlim(lo, 30)
    ax.set_yticks(yy)
    ax.set_yticklabels([it[0] for it in items], fontsize=7.5)
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    F.grid(ax, axis='x')


def evap_stats(c):
    """判定 1〜3 の最大のずれ(Check_meteo.check_evap と同じ量)"""
    ex = CK.evap_expect(c)
    ev = arrays(CK.read_evap(c))
    dp = float(np.max(np.abs(ev['pet_ref_mmday'] - np.array([r[1] for r in ex['rec']]))))
    vex = np.array([r[2] for r in ex['rec']])
    pos = vex > 0
    dv = float(np.max(np.abs(ev['ev_surface_m3'][pos] - vex[pos]) / vex[pos]))
    tl, lv = read_log(c)
    dex = dict(ex['disp'])
    ds = max(abs(lv[n, 0] - dex[tl[n]]) for n in range(len(tl)))
    return ex, ev, dp, dv, ds


def result_pet():
    fig, (a, b, k) = F.figure(1, 3, width=11.0, height=4.2, gridspec_kw=dict(width_ratios=[1.0, 1.15, 0.95]))
    st = {}
    for tag in ('e2', 'e3', 'e4'):
        c = CK.Case(tag)
        st[tag] = (c,) + evap_stats(c)

    # (a) 構成 e2: pet_ref(evap.csv)と月別の値
    c, ex, ev, *_ = st['e2']
    t = ev['time_s'][1:] / CK.SECDAY
    a.step(t, [r[1] for r in ex['rec']][1:], where='pre', color=F.THEORY, lw=1.0,
           label=T('月別の値(暦の月)', 'monthly value (calendar month)'))
    a.plot(t[::8], ev['pet_ref_mmday'][1:][::8], ls='none', marker='o', ms=3.5, color=COL['e2'],
           label=T('pet_ref(evap.csv、4 日ごとに表示)', 'pet_ref (evap.csv, every 4 days shown)'))
    a.set_xlim(0, 366)
    a.set_ylim(0, 4.9)
    a.set_xlabel(T('経過日', 'days'))
    a.set_ylabel(T('可能蒸発散 (mm/day)', 'potential evapotranspiration (mm/day)'))
    a.set_title(T('(a) 構成 e2: 月別の値', '(a) Configuration e2: monthly values'))
    a.legend(loc='lower center', fontsize=7)
    F.grid(a)

    # (b) 構成 e3・e4: pet_ref と、セルから引いた速さ(ev_surface の 12 時間ごとの増分)
    for tag in ('e3', 'e4'):
        c, ex, ev, *_ = st[tag]
        t = ev['time_s'][1:] / CK.SECDAY
        b.plot(t, [r[1] for r in ex['rec']][1:], color=F.THEORY, lw=0.9, zorder=2,
               label=T('式の値(Check_meteo.py)', 'formula (Check_meteo.py)') if tag == 'e3' else None)
        b.plot(t[::8], ev['pet_ref_mmday'][1:][::8], ls='none', marker='o', ms=3.5, color=COL[tag], zorder=3,
               label=T('%s: pet_ref(evap.csv、4 日ごと)' % tag, '%s: pet_ref (evap.csv, every 4 days)' % tag))
        area = c.nx * c.ny * c.dx * c.dy
        rate = np.diff(ev['ev_surface_m3']) / area * 1e3 / (np.diff(ev['time_s']) / CK.SECDAY)
        if c.meteo['lapse']:
            b.plot(t, rate, color=COL[tag], lw=1.1, ls=(0, (4, 2)), zorder=2,
                   label=T('%s: セルから引いた速さ(標高補正後の気温)' % tag,
                           '%s: rate drawn from the cells (lapse-corrected)' % tag))
    F.note(b, 218, 0.12, T('e4: 0 ℃ 以下の\n111 日は 0', 'e4: 0 on the 111 days\nat or below 0 °C'),
           ha='center', va='bottom', fontsize=7.5)
    b.set_xlim(0, 366)
    b.set_ylim(0, 6.5)
    b.set_xlabel(T('経過日', 'days'))
    b.set_ylabel(T('可能蒸発散 (mm/day)', 'potential evapotranspiration (mm/day)'))
    b.set_title(T('(b) 構成 e3(Hamon)・e4(Thornthwaite)', '(b) Configurations e3 (Hamon) and e4 (Thornthwaite)'))
    b.legend(loc='upper center', fontsize=6.8)
    F.grid(b)

    # (c) 判定 1〜3(と構成 sm の判定 1)の最大のずれ / 許容
    items = []
    for tag in ('e2', 'e3', 'e4'):
        _, _, _, dp, dv, ds = st[tag]
        items += [('%s: (1) pet_ref' % tag, dp, CK.TOL_PET, COL[tag]),
                  ('%s: (2) ev_surface' % tag, dv, CK.TOL_VOL, COL[tag]),
                  ('%s: (3) S' % tag, ds, CK.TOL_S, COL[tag])]
    smc = CK.Case('sm')
    exs = CK.evap_expect(smc)
    evs = arrays(CK.read_evap(smc))
    dps = float(np.max(np.abs(evs['pet_ref_mmday'] - np.array([r[1] for r in exs['rec']]))))
    items.append(('sm: (1) pet_ref', dps, CK.TOL_PET, COL['sm']))
    ratio_panel(k, items, T('(c) 判定 1〜3: 最大のずれ / 許容', '(c) Criteria 1–3: largest difference / tolerance'),
                T('許容に対する比(灰色 ≤ 1 が合格。数字は最大のずれ)', 'ratio to the tolerance (grey ≤ 1: pass; number: largest difference)'))
    fig.tight_layout()
    F.save(fig, 'result_pet.svg')


def result_snow():
    fig, (a, b, k) = F.figure(1, 3, width=11.0, height=4.2, gridspec_kw=dict(width_ratios=[1.0, 1.0, 0.9]))
    stats = []
    for ax, tag, bands, title in ((a, 'sm', [(i, lab) for i, lab in BANDS_SM],
                                   T('(a) 構成 sm: 帯ごとの積雪水量', '(a) Configuration sm: SWE of each band')),
                                  (b, 'sl', None, T('(b) 構成 sl: 段ごとの積雪水量', '(b) Configuration sl: SWE of each step'))):
        c = CK.Case(tag)
        if bands is None:
            bands = [(i, lab) for i, _, lab in bands_sl(c)]
        fine = arrays(CK.snow_expect(c, every=10))
        ex = arrays(CK.snow_expect(c))
        rain_span(ax, c, 0, label=False)
        for n, (i, lab) in enumerate(bands):
            ax.plot(fine['t'] / 3600.0, fine['swe'][:, 0, i] * 1e3, color=F.SERIES[n], lw=1.4, label=lab)
            sw = np.array([CK.read_sw(c, f)[0][i] for f in range(len(ex['t']))])
            ax.plot(ex['t'] / 3600.0, sw, ls='none', marker='o', ms=4, color=F.SERIES[n], mec='white', mew=0.7)
        ax.plot([], [], ls='none', marker='o', ms=4, color=F.TEXT2,
                label=T('ENCflow の分布 Sw(6 時間ごと)', 'ENCflow field Sw (every 6 h)'))
        ax.plot([], [], color=F.TEXT2, lw=1.4, label=T('線: Check_meteo.py の計算', 'line: Check_meteo.py'))
        ax.set_xlim(0, 96)
        ax.set_xticks(range(0, 97, 12))
        ax.set_ylim(0, 128)
        ax.set_xlabel(T('時刻 (時間)', 'time (h)'))
        ax.set_ylabel(T('積雪水量 (mm)', 'snow water equivalent (mm)'))
        ax.set_title(title)
        ax.legend(loc='upper center', fontsize=6.8, ncol=2)
        F.grid(ax)
        # 判定の量(Check_meteo.check_snow と同じ)
        worst = 0.0
        for f in range(len(ex['t'])):
            worst = max(worst, float(np.max(np.abs(np.asarray(CK.read_sw(c, f)) - 1000.0 * ex['swe'][f]))))
        tl, lv = read_log(c)
        d5 = float(np.max(np.abs(lv[:, 2] - lv[:, 0] - lv[:, 1] - ex['swe_mean'])))
        vev = np.asarray(CK.balance_et(c, list(tl)))
        area = c.nx * c.ny * c.dx * c.dy
        d6 = np.abs(lv[:, 2] - (c.snow['swe0'] + ex['rain'] - vev / area))
        tol6 = CK.TOL_BAL + CK.TOL_VOL * vev / area
        # 判定 6 の許容は行ごとに違う(蒸発散の総量で増える): 棒は行ごとの比の最大、数字はずれの最大にする
        r6 = float(np.max(d6 / tol6))
        col = F.TEXT2
        tol4 = CK.TOL_SW_REL * float(np.max(1000.0 * ex['swe'])) + CK.TOL_SW_ABS
        stats += [('%s: (4) Sw' % tag, worst, tol4, col), ('%s: (5) %s' % (tag, T('平均の積雪', 'mean SWE')), d5, CK.TOL_SWE, col),
                  ('%s: (6) %s' % (tag, T('水の総量', 'total water')), float(np.max(d6)), float(np.max(d6)) / r6, col)]
    ratio_panel(k, stats, T('(c) 判定 4〜6: 最大のずれ / 許容', '(c) Criteria 4–6: largest difference / tolerance'),
                T('許容に対する比(灰色 ≤ 1 が合格。数字は最大のずれ)', 'ratio to the tolerance (grey ≤ 1: pass; number: largest difference)'))
    fig.tight_layout()
    F.save(fig, 'result_snow.svg')


if __name__ == '__main__':
    setup_pet()
    setup_snow()
    result_pet()
    result_snow()
