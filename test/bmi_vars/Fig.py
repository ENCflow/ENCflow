#!/usr/bin/env python3
"""test/bmi_vars の図: 3 つの構成の貯留と BMI の変数表、判定に使う量と解析値。

  python3 Fig.py        → figs/setup.webp(構成と変数表)・figs/result.webp(解析値との比較)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param_none.txt・param_full.txt・param_ga.txt から描く(降雨強度・初期水深・浸透能・初期積雪・気温・土層厚・
毛管圧力水頭と、どの機能が有効か。Green-Ampt の浸透能 gw_ksv_mmh の既定 10 mm/h は src/m_gwflow_greenampt.f90 から)。
変数表の数(基本の出力 12・入力 4 と、機能ごとの追加)は bmi/python/test_vars.py の検査と同じ規則。
結果図は ./Run.sh の結果を読む: result_full/(最後は静的ドライバのラン)と result_ga/(test_vars.py の F の最後のラン。
同じ値の set で、Log は set しないランと同じ)の Log.txt と、30 s の分布出力 Hg0001・Sw0001・H0001、期間最大 H9999。
ga の解析値は Green-Ampt の離散式(test_vars.py の ga_step と同じ式)を回した値。result_none/ は最後の再 initialize(D)が
上書きするので t = 0 の行しかなく、図に使わない。Log.txt の S は 14 桁なので、Log から見た解析値との差の分解能は 1e-14 m
程度(test_vars.py はメモリ上の値を get して比べる)。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

N_BASE_OUT, N_BASE_IN = 12, 4       # test_vars.py の N_BASE_OUT・N_BASE_IN
TOL_REL = 1e-9                      # test_vars.py: hg は相対 1e-9、swe は 1e-9 × SWE0
TOL_FILE = 6e-5                     # test_vars.py: get と分布出力(4 桁)の差
T_HALF = 30.0                       # test_vars.py の T_HALF(半分の時刻。値と分布出力を調べる)
CONFS = ('none', 'full', 'ga')


def nml(name):
    """param*.txt の「名前 = 値」(コメント行と行末の ! 以降を除く。prval(1:2,1) のような添字つきも残す)。"""
    d = {}
    for ln in open(os.path.join(HERE, name), encoding='utf-8'):
        s = ln.split('!', 1)[0].strip()
        m = re.match(r'([A-Za-z_][\w%]*(?:\([^)]*\))?)\s*=\s*(.+)$', s)
        if m:
            d[m.group(1)] = m.group(2).strip().strip('"\'')
    return d


def conf(c):
    p = nml('param_%s.txt' % c)
    pre = float(p['prval(1:2,1)'].split(',')[1])            # mm/h(一定)
    gw = int(p.get('f_gwvertical', 0)) if 'fn_gwflow' in p else 0
    infil = float(p.get('gw_infil_mmh', 10.0)) if gw == 1 else (float(p.get('gw_ksv_mmh', 10.0)) if gw == 2 else 0.0)
    return dict(name=c, pre=pre, h0=float(p['h0']), dt=float(p['dt']), tt=float(p['tt']), nx=int(p['nx']), dx=float(p['dx']),
                gw=gw, infil=infil, cap=float(p.get('gw_capacity', 0.0)), sd0=float(p.get('sd0', 0.0)),
                snow='fn_snow' in p, swe0=float(p.get('snow_swe0', 0.0)), temp=float(p.get('temp0', 99.0)),
                psif=float(p.get('gw_psif', 0.0)), sy0=float(p.get('sy0', 0.0)))


def ga_series(c, n):
    """Green-Ampt の離散式(test_vars.py の ga_step・src/m_gwflow_greenampt.f90 の calc と同じ式。F = hg)を
    t = 0 から n ステップ回した hg の列(長さ n + 1)。浸透量 = min(K_sv (1 + ψf Δθ / max(hg, K_sv Δt)) Δt, h, sd Δθ − hg)"""
    ksv = c['infil'] / 1000.0 / 3600.0
    hg, h, out = 0.0, c['h0'], [0.0]
    for _ in range(n):
        fv = ksv * (1.0 + c['psif'] * c['sy0'] / max(hg, ksv * c['dt']))
        fx = max(min(fv * c['dt'], h, c['sd0'] * c['sy0'] - hg), 0.0)
        hg, h = hg + fx, h - fx
        out.append(hg)
    return np.array(out)


def box(ax, x, y, w, h, text, fc='white', ec=F.TEXT2, fs=7.5, **kw):
    F.rect(ax, x, y, w, h, fc, ec=ec, lw=0.8, zorder=2)
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=F.TEXT, zorder=4, **kw)


def setup():
    cs = [conf(c) for c in CONFS]
    fig = F.plt.figure(figsize=(11.0, 4.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.05], wspace=0.06)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])

    # (a) 1 つのセルの柱: 構成ごとの貯留と流れ(どのセルも同じ)
    ax.set_xlim(0, 9.3)
    ax.set_ylim(-0.3, 10.2)
    ax.axis('off')
    c0 = cs[0]
    ax.set_title(T('(a) 構成ごとの貯留と流れ(全セル同じ)', '(a) Stores and fluxes per configuration (all cells alike)'))
    F.note(ax, 0.1, 9.85, T('平坦・4 辺とも壁の %d × %d セル(Δx = %g m)、Δt = %g s、%g s まで' % (c0['nx'], c0['nx'], c0['dx'], c0['dt'], c0['tt']),
                            '%d × %d flat cells (Δx = %g m), walls on all sides; Δt = %g s, until %g s' % (c0['nx'], c0['nx'], c0['dx'], c0['dt'], c0['tt'])),
           ha='left', va='center', color=F.TEXT2, fontsize=7.5)
    for k, c in enumerate(cs):
        x = 0.15 + 3.1 * k
        w = 2.8
        F.note(ax, x + w / 2, 9.15, c['name'], ha='center', va='center', color=F.TEXT, fontsize=10)
        if c['snow']:
            F.arrow(ax, (x + w / 2, 8.75), (x + w / 2, 7.65), color=F.FLOW, lw=1.2)
            F.note(ax, x + w / 2 + 0.12, 8.2, T('雪 %g mm/h\n(%g ℃)' % (c['pre'], c['temp']), 'snow %g mm/h\n(%g °C)' % (c['pre'], c['temp'])),
                   ha='left', va='center', color=F.TEXT, fontsize=7)
            box(ax, x, 6.55, w, 1.05, T('積雪 swe\n%g mm から' % c['swe0'], 'snowpack swe\nfrom %g mm' % c['swe0']), fc='#eef4fc')
        else:
            F.arrow(ax, (x + w / 2, 8.75), (x + w / 2, 5.95), color=F.FLOW, lw=1.2)
            F.note(ax, x + w / 2 + 0.12, 7.4, T('雨 %g mm/h' % c['pre'], 'rain %g mm/h' % c['pre']), ha='left', va='center',
                   color=F.TEXT, fontsize=7)
        box(ax, x, 4.85, w, 1.05, T('地表の水 h\n%g mm から' % (c['h0'] * 1000), 'surface water h\nfrom %g mm' % (c['h0'] * 1000)),
            fc=F.WATER)
        F.rect(ax, x, 4.55, w, 0.3, F.GROUND, ec=F.GROUND_LINE, lw=0.8, zorder=2)
        if c['gw'] == 0:
            F.note(ax, x + w / 2, 3.6, T('地下水なし', 'no groundwater'), ha='center', va='center', color=F.TEXT2, fontsize=7.5)
            continue
        F.arrow(ax, (x + w / 2, 4.55), (x + w / 2, 3.55), color=F.FLOW, lw=1.2)
        if c['gw'] == 1:
            F.note(ax, x + w / 2 + 0.12, 4.05, T('浸透 %g mm/h' % c['infil'], 'infiltration\n%g mm/h' % c['infil']), ha='left',
                   va='center', color=F.TEXT, fontsize=7)
            box(ax, x, 1.9, w, 1.6, T('バケツ hg\n(容量 %g m)\n0 から' % c['cap'], 'bucket hg\n(capacity %g m)\nfrom 0' % c['cap']),
                fc=F.HIGH)
        else:
            F.note(ax, x + w / 2 + 0.12, 4.05, T('浸透\n$K_{sv}$ = %g mm/h\n+ 吸引の項' % c['infil'],
                                                 'infiltration\n$K_{sv}$ = %g mm/h\n+ suction' % c['infil']),
                   ha='left', va='center', color=F.TEXT, fontsize=7)
            box(ax, x, 1.9, w, 1.6, T('Green-Ampt hg\n土層 sd = %g m\n$\\psi_f$ = %g m\n(累積浸透深 F = hg)' % (c['sd0'], c['psif']),
                                      'Green-Ampt hg\nsoil sd = %g m\n$\\psi_f$ = %g m\n(cumulative F = hg)' % (c['sd0'], c['psif'])), fc=F.HIGH)
    F.note(ax, 0.1, 0.75, T('none は降水が雨のまま地表の水に入る。full と ga は気温が 0 ℃ 未満で、\n降水はすべて積雪になる。'
                            'ga の浸透能は毛管吸引の項 $\\psi_f\\Delta\\theta/F$ の分だけ $K_{sv}$ より大きく、\n'
                            '貯留 hg(= F)が増えるにつれて $K_{sv}$ に近づく。',
                            'none: the rain stays as surface water. full and ga: below 0 °C all\nprecipitation becomes snow. '
                            'ga: the suction term $\\psi_f\\Delta\\theta/F$ raises the\n'
                            'capacity above $K_{sv}$, which it approaches as the storage hg (= F) grows.'),
           ha='left', va='center', color=F.TEXT2, fontsize=7.2, linespacing=1.4)

    # (b) BMI の変数表(構成ごと)
    bx.set_xlim(0, 10)
    bx.set_ylim(0, 10.2)
    bx.axis('off')
    bx.set_title(T('(b) BMI の変数表と set の受理', '(b) BMI variable lists and acceptance of set'))
    rows = (
        (T('基本の出力 12\n(h, z, pre, e, vv, qq, ux, uy,\n hmax, vvmax, qqmax, rn)', 'base outputs 12\n(h, z, pre, e, vv, qq, ux, uy,\n hmax, vvmax, qqmax, rn)'), 'base'),
        (T('基本の入力 4\n(h, z, pre, rn)', 'base inputs 4\n(h, z, pre, rn)'), 'rn'),
        ('soil_water__leq-depth\n(hg)', 'hg'),
        ('snowpack__liquid-\nequivalent_depth (swe)', 'swe'),
        ('soil__thickness\n(sd)', 'sd'),
        (T('出力・入力の数', 'number of outputs, inputs'), 'count'),
    )
    x0, wl, wc = 0.0, 3.55, 2.15
    yt, rh = 9.2, 1.45
    for k, c in enumerate(cs):
        box(bx, x0 + wl + wc * k, yt, wc, 0.75, c['name'], fc='white', fs=9)
    for r, (lab, key) in enumerate(rows):
        y = yt - (r + 1) * rh
        box(bx, x0, y, wl, rh, lab, fc='white', fs=7)
        for k, c in enumerate(cs):
            extra_out = (['hg'] if c['gw'] else []) + (['swe'] if c['snow'] else []) + (['sd'] if c['gw'] == 2 else [])
            extra_in = (['hg'] if c['gw'] else []) + (['swe'] if c['snow'] else [])
            if key == 'rn' and c['name'] == 'none':
                txt, fc = T('あり\nrn: get = rn0、\n負の set は拒否', 'yes\nrn: get = rn0,\nnegative set\nrejected'), F.WINDOW
            elif key in ('base', 'rn'):
                txt, fc = T('あり', 'yes'), F.WINDOW
            elif key == 'count':
                txt, fc = T('%d・%d', '%d, %d') % (N_BASE_OUT + len(extra_out), N_BASE_IN + len(extra_in)), 'white'
            elif key not in extra_out and key == 'sd':
                txt, fc = T('なし', 'absent'), 'white'
            elif key not in extra_out:
                txt, fc = T('なし\nget・set は\nBmiError', 'absent\nget, set:\nBmiError'), 'white'
            elif key == 'sd':
                txt, fc = T('出力だけ\n= sd0', 'output only\n= sd0'), F.WINDOW
            else:
                txt, fc = T('出力・入力\nset は受理\n(置換)', 'output, input\nset accepted\n(replacement)'), F.WINDOW
            box(bx, x0 + wl + wc * k, y, wc, rh, txt, fc=fc, fs=7)
    F.note(bx, 0.0, 0.25, T('再 initialize(none → full → none)で出力の数が 12 → 14 → 12 に作り直される',
                            're-initialize (none → full → none) rebuilds the output count 12 → 14 → 12'),
           ha='left', va='center', color=F.TEXT2, fontsize=7.2)
    F.save(fig, 'setup.webp')


def read_log(path):
    """Log.txt の行(3 列の保存量): 時刻 (s)、S_surf、S_grnd、S_total (m)。"""
    rows = []
    for ln in open(path):
        p = ln.split()
        if len(p) < 6 or ':' not in p[0]:
            continue
        hh, mm, ss = p[0].split(':')
        rows.append([int(hh) * 3600 + int(mm) * 60 + float(ss), float(p[2]), float(p[3]), float(p[4])])
    return np.array(rows)


def result():
    cf = conf('full')
    cg = conf('ga')
    rate = cf['infil'] / 3600.0 / 1000.0
    pre = cf['pre'] / 3600.0 / 1000.0
    swe0 = cf['swe0'] / 1000.0
    h0 = cf['h0']
    nmax = int(round(cg['tt'] / cg['dt']))
    ts = np.arange(nmax + 1) * cg['dt']
    hg_ga = ga_series(cg, nmax)

    def hg_of(c, t):
        """hg の解析値: full は K t、ga は離散式の値(ステップの時刻では離散式そのもの)"""
        return rate * np.asarray(t, dtype=float) if c == 'full' else np.interp(t, ts, hg_ga)
    fig = F.plt.figure(figsize=(11.0, 4.0))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.0], wspace=0.38)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])
    cx = fig.add_subplot(gs[0, 2])

    logs = {c: read_log(os.path.join(HERE, 'result_%s' % c, 'Log.txt')) for c in ('full', 'ga')}
    tt = np.linspace(0, cf['tt'], 61)
    # (a) 貯留の変化 (mm): 解析値の線と Log の行
    curves = ((T('積雪 swe', 'snowpack swe'), lambda c, t: pre * t, lambda L: L[:, 3] - L[:, 1] - L[:, 2] - swe0),
              (T('地下 hg', 'ground hg'), lambda c, t: hg_of(c, t), lambda L: L[:, 2]),
              (T('地表の水 h', 'surface water h'), lambda c, t: -hg_of(c, t), lambda L: L[:, 1] - h0))
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('解析値(full)', 'analytical (full)')),
               Line2D([], [], color=F.THEORY, lw=1.0, ls=(0, (1, 1.5)), label=T('離散式(ga)', 'recursion (ga)'))]
    for k, (lab, ana, val) in enumerate(curves):
        ax.plot(tt, ana('full', tt) * 1000, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
        if k > 0:      # 積雪は full と ga で同じ
            ax.plot(ts, ana('ga', ts) * 1000, color=F.THEORY, lw=1.0, ls=(0, (1, 1.5)))
        L = logs['full']
        ax.plot(L[:, 0], val(L) * 1000, ls='none', marker='o', ms=5, mfc='none', mec=F.SERIES[k], mew=1.1)
        L = logs['ga']
        ax.plot(L[:, 0], val(L) * 1000, ls='none', marker='x', ms=5, color=F.SERIES[k], mew=1.1)
        handles.append(Line2D([], [], ls='none', marker='s', ms=6, color=F.SERIES[k], label=lab))
    handles += [Line2D([], [], ls='none', marker='o', ms=5, mfc='none', mec=F.TEXT2, mew=1.1, label=T('full の Log', 'Log of full')),
                Line2D([], [], ls='none', marker='x', ms=5, color=F.TEXT2, mew=1.1, label=T('ga の Log', 'Log of ga'))]
    ax.axvline(T_HALF, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(ax, T_HALF + 1, -0.37, T('30 s: 値と分布出力\nを調べる時刻', '30 s: values and\nfiles are checked'), ha='left',
           va='bottom', fontsize=7)
    F.grid(ax)
    ax.set_xlabel(T('時刻 (s)', 'time (s)'))
    ax.set_ylabel(T('t = 0 からの変化 (mm)', 'change from t = 0 (mm)'))
    ax.set_ylim(-0.4, 0.7)
    ax.legend(handles=handles, loc='upper left', fontsize=7, frameon=False, ncol=2, columnspacing=0.8, handletextpad=0.3)
    ax.set_title(T('(a) Log.txt の貯留と解析値', '(a) Storage in Log.txt and analytical'))

    # (b) Log の行の、解析値からの相対のずれ(判定の許容 1e-9 と同じ正規化)
    floor = 1e-17
    for k, c in enumerate(('full', 'ga')):
        L = logs[c]
        t = L[:, 0]
        m = t > 0
        dhg = np.abs(L[m, 2] - hg_of(c, t[m])) / hg_of(c, t[m])
        dswe = np.abs(L[:, 3] - L[:, 1] - L[:, 2] - (swe0 + pre * t)) / swe0
        mk = 'o' if c == 'full' else 'x'
        kw = dict(mfc='none', mew=1.1) if c == 'full' else dict(mew=1.1)
        bx.plot(t[m], np.maximum(dhg, floor), ls='none', marker=mk, ms=5, color=F.SERIES[1], mec=F.SERIES[1],
                label=T('hg(%s)' % c, 'hg (%s)' % c), **kw)
        bx.plot(t, np.maximum(dswe, floor), ls='none', marker=mk, ms=5, color=F.SERIES[0], mec=F.SERIES[0],
                label=T('swe(%s)' % c, 'swe (%s)' % c), **kw)
    bx.set_yscale('log')
    F.band(bx, floor / 3, TOL_REL, label=T('許容(30 s で判定)', 'tolerance (judged at 30 s)'))
    bx.axhline(TOL_REL, color=F.TEXT2, lw=0.8)
    bx.set_ylim(floor / 3, 1e-6)
    bx.axvline(T_HALF, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.grid(bx)
    bx.set_xlabel(T('時刻 (s)', 'time (s)'))
    bx.set_ylabel(T('解析値からの相対のずれ', 'relative deviation from analytical'))
    bx.legend(loc='upper right', fontsize=6.8, frameon=False, ncol=2, columnspacing=0.8, handletextpad=0.3)
    F.note(bx, 1, 2.5e-17, T('0 は下端に描く', '0 is drawn at the bottom'), ha='left', va='bottom', fontsize=7)
    bx.set_title(T('(b) Log.txt から見たずれ', '(b) Deviation seen in Log.txt'))

    # (c) 分布出力(4 桁)と解析値の差。判定は get と分布出力の差 ≤ 6e-5
    items = (('Hg0001', 'm', lambda c: hg_of(c, T_HALF), 1.0), ('Sw0001', 'mm', lambda c: swe0 + pre * T_HALF, 1000.0),
             ('H0001', 'm', lambda c: h0 - hg_of(c, T_HALF), 1.0), ('H9999', 'm', lambda c: h0, 1.0))
    xs = np.arange(len(items))
    for k, c in enumerate(('full', 'ga')):
        vals = []
        for name, unit, ana, scale in items:
            f = np.loadtxt(os.path.join(HERE, 'result_%s' % c, '%s.txt' % name))
            vals.append(np.abs(f - ana(c) * scale).max())
        cx.bar(xs + (k - 0.5) * 0.36, vals, width=0.34, color=F.SERIES[k], label=c)
        for x, v in zip(xs + (k - 0.5) * 0.36, vals):
            F.note(cx, x, v + 1.5e-6, '%.1e' % v if v > 0 else '0', ha='center', va='bottom', fontsize=6.5, rotation=90)
    F.band(cx, 0, TOL_FILE, label=T('許容 6e-5(get と比べる)', 'tolerance 6e-5 (against get)'))
    cx.axhline(TOL_FILE, color=F.TEXT2, lw=0.8)
    cx.set_xticks(xs)
    cx.set_xticklabels(['%s\n(%s)' % (n, u) for n, u, _, _ in items], fontsize=7.5)
    cx.set_ylim(0, 9e-5)
    cx.set_yticks([0, 2e-5, 4e-5, 6e-5, 8e-5])
    cx.set_yticklabels(['0', '2e-5', '4e-5', '6e-5', '8e-5'])
    F.grid(cx, axis='y')
    cx.set_ylabel(T('ファイル − 解析値 の最大 (ファイルの単位)', 'max of file − analytical (file units)'))
    cx.legend(loc='upper right', fontsize=7, frameon=False)
    cx.set_title(T('(c) 分布出力(小数 4 桁)', '(c) Output files (4 decimals)'))
    F.save(fig, 'result.webp')


def main():
    setup()
    if all(os.path.exists(os.path.join(HERE, 'result_%s' % c, 'Log.txt')) for c in ('full', 'ga')):
        result()
    else:
        print('result_full/ or result_ga/ not found, so the result figure is not drawn (run ./Run.sh first)')


if __name__ == '__main__':
    main()
