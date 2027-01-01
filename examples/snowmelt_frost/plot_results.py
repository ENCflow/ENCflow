#!/usr/bin/env python3
"""examples/snowmelt_frost の結果の図と数表。

  python3 plot_results.py        → figs/spring.svg・winter.svg(日本語)と数表(画面)
  python3 plot_results.py en     → en/figs/(英語)

make -j4 run の結果(result_<計算>/)を読む。量は流域(出口のセルを含む 631 セル、1.58 km²)の平均か合計。
  全流出   1 時間ごとの Log.txt の S_total(積雪・地表・地下の流域平均)の減りに降雪を足し戻したもの(出口のセルへ
           地表と土層の中を通って出る水のすべて)。地表の流出は測線の流量、その差が土層の中を通って出る水
  積雪水量  S_total − S_surf − S_grnd(流域平均)、融雪 = 積雪水量の減り + 降雪
  低減係数  Ff の分布(1 日ごと)の流域平均(1 = 凍っていない、0 = 水を通さない)
検算: 谷底のプローブのセル(11, 2。標高 100 m = 気温の基準で減率がかからない)の積雪水量と低減係数を、与えた
気温から度日法と凍結指数の式(ユーザーガイド)で 10 秒刻みに計算した値と比べる。
"""
import math
import os
import re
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


def _find_figsave():
    """test/Scripts/figsave.py を親のディレクトリからたどって import する(見つからなければ None)。"""
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        p = os.path.join(d, 'test', 'Scripts')
        if os.path.isfile(os.path.join(p, 'figsave.py')):
            sys.path.insert(0, p)
            import figsave
            return figsave
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


FIGSAVE = _find_figsave()


def save(fig, name, dpi=110):
    """図を保存して閉じる(.svg か可逆の .webp。figsave.py が見つからなければ .png)。"""
    path = os.path.join(OUT, name)
    if FIGSAVE is not None:
        FIGSAVE.save(fig, path, dpi=dpi)
    else:
        path = os.path.splitext(path)[0] + '.png'
        fig.savefig(path, dpi=dpi)
    plt.close(fig)


NX, NY, DX = 21, 31, 50.0
NV = 21 * 30 + 1
AREA = NV * DX * DX                      # 流域の面積 (m²)
DT = 10.0                                # 計算の時間刻み (s)。検算もこの刻みで
REF = (1, 10)                            # 谷底のプローブのセル (11, 2) の配列の添字(行, 列)
SPRING = ('spring_unfrozen', 'spring_frozen', 'spring_frozen_snow', 'spring_frozen_dry')
WINTER = ('winter_early_snow', 'winter_late_snow', 'winter_nofrost')
COL = {'spring_unfrozen': '#2a9d55', 'spring_frozen': '#d4580f', 'spring_frozen_snow': '#7a3db8',
       'spring_frozen_dry': '#e0a800', 'winter_early_snow': '#257de0', 'winter_late_snow': '#7a3db8',
       'winter_nofrost': '#2a9d55'}


def label(name):
    return {
        'spring_unfrozen': T('凍っていない', 'unfrozen'),
        'spring_frozen': T('凍っている(断熱なし)', 'frozen (no insulation)'),
        'spring_frozen_snow': T('凍っている + 積雪の断熱', 'frozen + snow insulation'),
        'spring_frozen_dry': T('乾いた土の凍結の代用', 'proxy for frozen dry soil'),
        'winter_early_snow': T('寒くなる前に雪', 'snow before the cold'),
        'winter_late_snow': T('冷えてから雪', 'snow after the cold'),
        'winter_nofrost': T('凍土なし(対照)', 'no frost (control)'),
    }[name]


def params(name):
    """param の値(凍土・積雪・降雪)"""
    txt = open(f'param_{name}.txt').read()

    def val(key, default):
        m = re.search(r'^\s*' + key + r'\s*=\s*([-\d.eE+]+)', txt, re.M)
        return float(m.group(1)) if m else default
    pr = [(float(a) * 60.0, float(b)) for a, b in re.findall(r'prval\(1:2,\d+\)\s*=\s*([-\d.]+),\s*([-\d.]+)', txt)]
    return dict(frost=val('f_gwfrost', 0) > 0, fifull=val('fro_fifull', 20.0), fmin=val('fro_fmin', 0.0),
                fi0=val('fro_fi0', 0.0), w0=val('fro_swe0', 0.0), fimax=val('fro_fimax', 0.0), ct=val('fro_ct', 1.0),
                ddf=val('snow_ddf', 4.0), swe0=val('snow_swe0', 0.0), prval=pr,
                meteo='data/meteo_spring.txt' if 'spring' in name else 'data/meteo_winter.txt')


def meteo(path):
    d, t = [], []
    for ln in open(path):
        m = re.match(r'\s*tempval\(1:2,\d+\)\s*=\s*([-\d.]+),\s*([-\d.]+)', ln)
        if m:
            d.append(float(m.group(1)))
            t.append(float(m.group(2)))
    return np.array(d), np.array(t)


def precip_mm(pr, t0, t1):
    """t0〜t1 (s) の降水量 (mm)。prval は (s, mm/h) の折れ線"""
    if not pr:
        return 0.0
    ts = np.array([p[0] for p in pr])
    vs = np.array([p[1] for p in pr])
    x = np.linspace(t0, t1, 7)
    return float(np.trapezoid(np.interp(x, ts, vs), x)) / 3600.0


def load(name):
    res = f'result_{name}'
    p = params(name)
    ss, sg, st = [], [], []
    for ln in open(os.path.join(res, 'Log.txt')):
        c = ln.split()
        if len(c) < 5 or not c[1].endswith('%'):
            continue
        ss.append(float(c[2]))                  # 時刻は行の順(dt_disp = 1 時間ごとに 1 行)で数える
        sg.append(float(c[3]))
        st.append(float(c[4]))
    ss, sg, st = map(np.array, (ss, sg, st))
    t = np.arange(len(st)) * 3600.0
    pin = np.array([precip_mm(p['prval'], a, b) for a, b in zip(t[:-1], t[1:])]) / 1000.0   # m
    q = (st[:-1] - st[1:] + pin) * AREA / np.diff(t)                                      # 全流出 (m³/s)
    swe = st - ss - sg
    melt = (swe[:-1] - swe[1:] + pin)                                                     # m(1 時間ごと)
    fl = np.genfromtxt(os.path.join(res, 'fluxes', 'flux0001.csv'), delimiter=',', comments='#')
    d = dict(name=name, p=p, t=t, ss=ss, sg=sg, st=st, q=q, tq=0.5 * (t[:-1] + t[1:]), swe=swe, melt=melt, pin=pin,
             tf=fl[:, 0] * 3600.0, qs=np.abs(fl[:, 2]))
    ff, sw, td = [], [], []
    k = 0
    while os.path.exists(os.path.join(res, 'Sw%04d.bil' % k)):
        sw.append(np.fromfile(os.path.join(res, 'Sw%04d.bil' % k), dtype='<f4').reshape(NY, NX))
        fp = os.path.join(res, 'Ff%04d.bil' % k)
        ff.append(np.fromfile(fp, dtype='<f4').reshape(NY, NX) if os.path.exists(fp) else np.ones((NY, NX)))
        td.append(k * 86400.0)
        k += 1
    mask = np.loadtxt('data/mask.txt') > 0
    d['td'] = np.array(td)
    d['ffmap'] = np.array(ff)
    d['swmap'] = np.array(sw)
    d['ffmean'] = np.array([f[mask].mean() for f in ff])
    d['ffimp'] = np.array([(f[mask] <= 0.1).mean() for f in ff])      # 浸透能が 1 割以下の面積の割合
    return d


def check_ref(d):
    """谷底のプローブのセルの積雪水量・低減係数を、度日法と凍結指数の式で計算した値と比べる"""
    p = d['p']
    dd, tt = meteo(p['meteo'])
    n = int(round(d['td'][-1] / DT))
    swe = p['swe0'] / 1000.0
    fi = p['fi0']
    ts = np.array([q[0] for q in p['prval']]) if p['prval'] else None
    vs = np.array([q[1] for q in p['prval']]) if p['prval'] else None
    out_swe, out_ff = [swe * 1000.0], [max(p['fmin'], 1.0 - fi / p['fifull'])]
    for k in range(n):
        t1 = (k + 1) * DT
        ta = float(np.interp(t1 / 86400.0, dd, tt))
        if ts is not None:
            pr = float(np.interp(t1, ts, vs)) * DT / 3600.0 / 1000.0
            frac = 1.0 if ta <= 0.0 else (0.0 if ta >= 2.0 else 1.0 - ta / 2.0)
            swe += pr * frac
        if ta > 0.0:
            swe -= min(swe, p['ddf'] / 1000.0 * ta * DT / 86400.0)
        if p['frost']:
            ins = math.exp(-swe / p['w0']) if p['w0'] > 0 else 1.0
            fi += ((0.0 - ta) if ta < 0.0 else -p['ct'] * ta) * ins * DT / 86400.0
            fi = max(0.0, fi)
            if p['fimax'] > 0:
                fi = min(fi, p['fimax'])
        if (k + 1) % int(86400 / DT) == 0:
            out_swe.append(swe * 1000.0)
            out_ff.append(max(p['fmin'], 1.0 - fi / p['fifull']))
    m = min(len(out_swe), len(d['td']))
    e_sw = np.max(np.abs(np.array(out_swe[:m]) - d['swmap'][:m, REF[0], REF[1]]))
    e_ff = np.max(np.abs(np.array(out_ff[:m]) - d['ffmap'][:m, REF[0], REF[1]])) if p['frost'] else 0.0
    return e_sw, e_ff


def metrics(d, t0, t1):
    sel = (d['tq'] >= t0) & (d['tq'] < t1)
    q, tq, melt = d['q'][sel], d['tq'][sel], d['melt'][sel]
    i = int(np.argmax(q))
    out = q.sum() * 3600.0 / AREA * 1000.0
    m = melt.sum() * 1000.0
    msel = melt > 1e-7
    t_m0, t_m1 = tq[msel][0], tq[msel][-1]                     # 融雪の始まりと終わり
    during = q[(tq >= t_m0) & (tq <= t_m1)].sum() * 3600.0 / AREA * 1000.0
    cq = (q * tq).sum() / q.sum()
    cm = (melt * tq).sum() / melt.sum()
    fs = (d['tf'] >= t0) & (d['tf'] < t1)
    surf = np.trapezoid(d['qs'][fs], d['tf'][fs]) / AREA * 1000.0
    k0 = np.searchsorted(d['t'], t0)
    rech = (d['sg'][(d['t'] >= t0) & (d['t'] < t1)].max() - d['sg'][k0]) * 1000.0
    kd = int(round(t_m0 / 86400.0))
    return dict(peak=q[i], tpeak=tq[i] / 86400.0, melt=m, out=out, during=during, frac=during / m, lag=(cq - cm) / 86400.0,
                surf=surf / out, rech=rech, ff0=d['ffmean'][min(kd, len(d['ffmean']) - 1)],
                imp0=d['ffimp'][min(kd, len(d['ffimp']) - 1)], tm0=t_m0 / 86400.0, tm1=t_m1 / 86400.0)


def hydro(ax, D, names, t0, t1, ylim):
    ref = D[names[0]]
    sel = (ref['tq'] >= t0) & (ref['tq'] < t1)
    ax.fill_between(ref['tq'][sel] / 86400.0, 0, ref['melt'][sel] * AREA / 3600.0, color='0.85', lw=0,
                    label=T('流域の融雪(流量に換算)', 'basin snowmelt (as discharge)'))
    for n in sorted(names, key=lambda x: x != 'winter_nofrost'):     # 凍土なしを先に描き、重なる曲線を破線で上に
        d = D[n]
        s = (d['tq'] >= t0) & (d['tq'] < t1)
        ax.plot(d['tq'][s] / 86400.0, d['q'][s], '--' if n == 'winter_early_snow' else '-', color=COL[n], lw=1.5,
                label=label(n))
    ax.set_xlim(t0 / 86400.0, t1 / 86400.0)
    ax.set_ylim(0, ylim)
    ax.set_ylabel(T('出口の流出 (m³/s)', 'outflow at the outlet (m³/s)'))


def fig_spring(D):
    fig, axs = plt.subplots(1, 3, figsize=(13.2, 4.2), gridspec_kw={'width_ratios': [1.25, 1.0, 1.0]})
    ax = axs[0]
    hydro(ax, D, SPRING, 8 * 86400, 45 * 86400, 0.7)
    ax.set_xlabel(T('日', 'day'))
    ax.legend(fontsize=7.5, loc='upper left')
    ax.set_title(T('(a) 出口の流出(1 時間ごと)', '(a) outflow at the outlet (hourly)'), fontsize=10, loc='left')
    ax = axs[1]
    for n in SPRING[1:]:
        d = D[n]
        ax.plot(d['td'] / 86400.0, d['ffmean'], color=COL[n], lw=1.5, label=label(n))
    ax2 = ax.twinx()
    d = D['spring_unfrozen']
    ax2.plot(d['t'] / 86400.0, d['swe'] * 1000.0, ':', color='0.4', lw=1.4)
    ax2.set_ylim(0, 420)
    ax2.set_ylabel(T('積雪水量 (mm。点線、4 ケースで同じ)', 'snow water equivalent (mm; dotted, all four)'), color='0.4')
    ax.set_xlim(0, 45)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel(T('日', 'day'))
    ax.set_ylabel(T('浸透能の低減係数(流域平均)', 'infiltration reduction factor (basin mean)'))
    ax.legend(fontsize=7.5, loc='center left')
    ax.set_title(T('(b) 地面の凍り方と積雪', '(b) frozen ground and snow'), fontsize=10, loc='left')
    ax = axs[2]
    for n in SPRING:
        d = D[n]
        ax.plot(d['t'] / 86400.0, d['sg'] * 1000.0, color=COL[n], lw=1.5, label=label(n))
    ax.set_xlim(0, 60)
    ax.set_ylim(0, 110)
    ax.set_xlabel(T('日', 'day'))
    ax.set_ylabel(T('土層の水(流域平均, mm)', 'soil water (basin mean, mm)'))
    ax.legend(fontsize=7.5, loc='center right')
    ax.set_title(T('(c) しみ込んだ水(土層の貯留)', '(c) water that soaked in (soil storage)'), fontsize=10, loc='left')
    fig.tight_layout()
    save(fig, 'spring.svg')


def fig_winter(D):
    fig, axs = plt.subplots(1, 3, figsize=(13.2, 4.2), gridspec_kw={'width_ratios': [1.25, 1.25, 1.0]})
    ax = axs[0]
    for n in WINTER[:2]:
        d = D[n]
        ax.plot(d['td'] / 86400.0, d['ffmean'], color=COL[n], lw=1.6, label=T('低減係数: ', 'reduction factor: ') + label(n))
    ax2 = ax.twinx()
    for n in WINTER[:2]:
        d = D[n]
        ax2.plot(d['t'] / 86400.0, d['swe'] * 1000.0, ':', color=COL[n], lw=1.4)
    ax2.set_ylim(0, 420)
    ax2.set_ylabel(T('積雪水量 (mm。点線)', 'snow water equivalent (mm; dotted)'))
    ax.set_xlim(0, 200)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel(T('11 月 1 日からの日数', 'days from 1 November'))
    ax.set_ylabel(T('浸透能の低減係数(流域平均)', 'infiltration reduction factor (basin mean)'))
    ax.legend(fontsize=7.5, loc='lower left')
    ax.set_title(T('(a) 冬の地面の凍り方と積雪', '(a) frozen ground and snow through the winter'), fontsize=10, loc='left')
    ax = axs[1]
    hydro(ax, D, WINTER, 135 * 86400, 175 * 86400, 0.7)
    ax.set_xlabel(T('11 月 1 日からの日数', 'days from 1 November'))
    ax.legend(fontsize=7.5, loc='upper right')
    ax.set_title(T('(b) 春の出口の流出(1 時間ごと)', '(b) spring outflow at the outlet (hourly)'), fontsize=10, loc='left')
    ax = axs[2]
    for n in ('winter_nofrost', 'winter_early_snow', 'winter_late_snow'):
        d = D[n]
        ax.plot(d['t'] / 86400.0, d['sg'] * 1000.0, '--' if n == 'winter_early_snow' else '-', color=COL[n], lw=1.5,
                label=label(n))
    ax.set_xlim(130, 200)
    ax.set_ylim(0, 110)
    ax.set_xlabel(T('11 月 1 日からの日数', 'days from 1 November'))
    ax.set_ylabel(T('土層の水(流域平均, mm)', 'soil water (basin mean, mm)'))
    ax.legend(fontsize=7.5, loc='upper right')
    ax.set_title(T('(c) しみ込んだ水(土層の貯留)', '(c) water that soaked in (soil storage)'), fontsize=10, loc='left')
    fig.tight_layout()
    save(fig, 'winter.svg')


def tables(D):
    head = ['run', 'reduction factor at melt onset (basin mean)',
            'peak outflow (m³/s)', 'day of peak',
            'outflow during melt / melt', 'max soil-water gain (mm)',
            'lag of outflow (d)']
    print('| ' + ' | '.join(head) + ' |')
    print('|' + '---|' * len(head))
    for names, t0, t1 in ((SPRING, 0, 60 * 86400), (WINTER, 120 * 86400, 200 * 86400)):
        for n in names:
            m = metrics(D[n], t0, t1)
            print(f'| `{n}` | {m["ff0"]:.2f} | {m["peak"]:.3f} | {m["tpeak"]:.1f} | '
                  f'{100 * m["frac"]:.0f} % | {m["rech"]:.0f} | {m["lag"]:.1f} |')
    print()
    print('melt and outflow totals (mm) and checks:')
    for names, t0, t1 in ((SPRING, 0, 60 * 86400), (WINTER, 120 * 86400, 200 * 86400)):
        for n in names:
            d = D[n]
            m = metrics(d, t0, t1)
            e_sw, e_ff = check_ref(d)
            k0, k1 = np.searchsorted(d['t'], t0), len(d['t']) - 1
            kd = int(round(m['tm0']))
            print(f'  {n}: melt {m["melt"]:.1f}, outflow {m["out"]:.1f}, share via the surface {100 * m["surf"]:.0f} %, '
                  f'min Ff at melt onset {d["ffmap"][kd][np.loadtxt("data/mask.txt") > 0].min():.2f}, '
                  f'soil water {1000 * d["sg"][k0]:.1f} -> '
                  f'{1000 * d["sg"][k1]:.1f}, melt days {m["tm0"]:.1f}-{m["tm1"]:.1f}; check at the valley cell: '
                  f'max|SWE - degree-day| = {e_sw:.3f} mm, max|Ff - formula| = {e_ff:.4f}')


def main():
    names = SPRING + WINTER
    D = {n: load(n) for n in names}
    os.makedirs(OUT, exist_ok=True)
    fig_spring(D)
    fig_winter(D)
    tables(D)
    print(f'plot_results: wrote {OUT}/spring.svg, winter.svg')


if __name__ == '__main__':
    main()
