#!/usr/bin/env python3
"""test/bmi_dam の図: 4 基のダムの配置・HV・流入と、Run.sh の順(配置図)、工程 1〜3 のランの流量と水位(結果図)。

  python3 Fig.py        → figs/setup.webp(配置と Run.sh の順)・figs/result.webp(工程 1〜3 のラン)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt(ダムの捕捉セル・放流セル・運転モード・HV・初期水位・内部ソース・ダム 1 の放流量の時系列)と
data_bmi_dam/mask.txt から描く。制御器の定数は bmi/python/test_dam.py(判定 C の RATE・QMAX・TAU)と
bmi/python/dam_control.py(コマンドの既定)から読む。

結果図は ./Run.sh の後に残るファイルから描く。Run.sh は工程ごとに dir_result を分けるので、
  - result/dams/dam000k.csv: 工程 1 の test_dam.py のラン(判定 A〜E。1 分ごと)
  - wrk_dam_control.csv: 工程 2 の dam_control.py のコマンドのラン(1 s ごと。Run.sh はダム 2・3 の最終水位を判定する)
  - result_driver/dams/dam000k.csv: 工程 3 の静的ドライバのラン(1 分ごと。毎歩 目標 = max(0, Qin + (V − V0)/1800))
の 3 つを描く。静的ドライバのダム 2・3 の水位の 104 m からのずれは、CSV の H(小数 4 桁)では粗いので、
貯水量 V(有効 8 桁)と HV の 100〜105 m の区間(V = 4000 (H − 100))から求める。
"""
import inspect
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True     # bmi/python/ に __pycache__ を作らない
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'bmi', 'python'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import test_dam as TD  # noqa: E402  (定数だけを使う。モデルは動かさない)
import dam_control as DC  # noqa: E402

CLI_RATE = inspect.signature(DC.run).parameters['rate'].default     # コマンドの既定の変化の上限 (m3/s/s)
CLI_TAU = inspect.signature(DC.run).parameters['tau'].default
CLI_QMAX = inspect.signature(DC.run).parameters['qmax'].default
H_TOL = 0.10                     # Run.sh: ダム 2・3 の最終水位が 104 m ± 0.10 m
H_TOL_C = 0.10                   # test_dam.py の判定 C: ダム 3 の水位が 104 m ± 0.10 m(60 s ごとの行)
H_TARGET = 104.0
MODE_NAME = {1: T('一定量', 'constant release'), 4: T('放流量の時系列', 'release series'),
             6: T('外部運転', 'external operation')}


def sci(x, d=0):
    """4.17e-4 のような短い指数表記。"""
    m, e = ('%.*e' % (d, x)).split('e')
    return '%se%d' % (m, int(e))


def nml():
    """param.txt の「名前(添字) = 値」。値はカンマ区切りの数の並び。"""
    d = {}
    for ln in open(os.path.join(HERE, 'param.txt'), encoding='utf-8'):
        s = ln.split('!', 1)[0].strip()
        m = re.match(r'([A-Za-z_]\w*)(\([^)]*\))?\s*=\s*(.+)$', s)
        if m:
            d[(m.group(1), (m.group(2) or '').replace(' ', ''))] = m.group(3).strip().strip('"\'')
    return d


def nums(s):
    return [float(v) for v in s.split(',')]


def conf():
    p = nml()
    g = lambda k, i='': p[(k, i)]
    c = dict(nx=int(g('nx')), ny=int(g('ny')), dx=float(g('dx')), dy=float(g('dy')), tt=float(g('tt')), dt=float(g('dt')))
    dams = []
    k = 1
    while ('f_dam_mode', '(%d)' % k) in p:
        hv = []
        n = 1
        while ('dam_hv', '(:,%d,%d)' % (n, k)) in p:
            hv.append(nums(g('dam_hv', '(:,%d,%d)' % (n, k))))
            n += 1
        dams.append(dict(k=k, mode=int(g('f_dam_mode', '(%d)' % k)),
                         cin=[int(v) for v in nums(g('dam_in_cell', '(:,1,%d)' % k))],
                         cout=[int(v) for v in nums(g('dam_out_cell', '(:,1,%d)' % k))],
                         hv=np.array(hv), h0=float(g('dam_h_init', '(%d)' % k)),
                         q0=float(p.get(('dam_q0', '(%d)' % k), 'nan')), hlim=float(p.get(('dam_hlim', '(%d)' % k), 'nan'))))
        k += 1
    c['dams'] = dams
    # ダム 1 の放流量の時系列と、内部ソース(4 つとも同じ。1 つ目を使う)
    c['qout1'] = []
    n = 1
    while ('dam_qout_val', '(:,%d,1)' % n) in p:
        c['qout1'].append(nums(g('dam_qout_val', '(:,%d,1)' % n)))
        n += 1
    c['src'] = []
    n = 1
    while ('src_val', '(:,%d,1)' % n) in p:
        c['src'].append(nums(g('src_val', '(:,%d,1)' % n)))
        n += 1
    c['mask'] = np.loadtxt(os.path.join(HERE, 'data_bmi_dam', 'mask.txt'))
    return c


def cell_xy(c, i, j):
    """セル (i, j)(1 始まり。j は北から = ファイルの行)の左下の座標。"""
    return (i - 1) * c['dx'], (c['ny'] - j) * c['dy']


def vol(hv, h):
    return np.interp(h, hv[:, 0], hv[:, 1])


def box(ax, x, y, w, h, title, body, fc='white'):
    F.rect(ax, x, y, w, h, fc, ec=F.TEXT2, lw=0.8, zorder=2)
    ax.text(x + 0.012, y + h - 0.02, title, ha='left', va='top', fontsize=8, color=F.TEXT, zorder=4,
            transform=ax.transAxes)
    ax.text(x + 0.012, y + h - 0.085, body, ha='left', va='top', fontsize=7, color=F.TEXT2, zorder=4,
            transform=ax.transAxes, linespacing=1.35)


def setup():
    c = conf()
    nx, ny, dx, dy = c['nx'], c['ny'], c['dx'], c['dy']
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.55, 1.0], height_ratios=[1.0, 1.08], wspace=0.2, hspace=0.34)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])
    dxa = fig.add_subplot(gs[1, 0])
    cx = fig.add_subplot(gs[1, 1])

    # (a) 平面
    m = c['mask']
    for j in range(1, ny + 1):
        for i in range(1, nx + 1):
            x0, y0 = cell_xy(c, i, j)
            col = F.WATER if m[j - 1, i - 1] > 0 else '#f1f1f1'
            F.rect(ax, x0, y0, dx, dy, col, zorder=1)
    for d in c['dams']:
        x0, y0 = cell_xy(c, *d['cin'])
        F.rect(ax, x0, y0, dx, dy, F.WATER_LINE, ec=F.WALL, lw=1.4, zorder=4)
        xo, yo = cell_xy(c, *d['cout'])
        F.rect(ax, xo, yo, dx, dy, 'none', ec=F.FLOW, lw=1.2, zorder=4)
        yc = y0 + dy / 2
        ax.annotate('', xy=(xo + dx / 2, yc), xytext=(x0 + dx, yc),
                    arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.1, ls=(0, (3, 2)), mutation_scale=10), zorder=5)
        mode = MODE_NAME[d['mode']]
        if d['mode'] == 1:
            txt = T('ダム %d: %s %g m³/s、制限水位 %g m(モード 1)' % (d['k'], mode, d['q0'], d['hlim']),
                    'dam %d: %s %g m³/s (mode 1),\nrestricted level %g m' % (d['k'], mode, d['q0'], d['hlim']))
        elif d['mode'] == 6:
            txt = T('ダム %d: %s(モード 6)、dam_q0 = %g m³/s' % (d['k'], mode, d['q0']),
                    'dam %d: external (mode 6), dam_q0 = %g m³/s' % (d['k'], d['q0']))
        else:
            txt = T('ダム %d: %s(モード %d)' % (d['k'], mode, d['mode']), 'dam %d: %s (mode %d)' % (d['k'], mode, d['mode']))
        F.label(ax, xo + dx + 3, yc, txt, ha='left', va='center', fontsize=7.2)
    # 池を囲む壁
    xs = [i for i in range(1, nx + 1) if m[:, i - 1].sum() == ny]
    px0 = (min(xs) - 1) * dx
    ax.plot([px0, nx * dx, nx * dx, px0, px0], [0, 0, ny * dy, ny * dy, 0], color=F.WALL, lw=1.6, zorder=6)
    F.cellgrid(ax, 0, nx * dx, 0, ny * dy, dx=dx, dy=dy, color='white', lw=0.5)
    d1 = c['dams'][0]
    x1, y1 = cell_xy(c, *d1['cin'])
    F.label(ax, x1 + dx / 2, ny * dy + 2.5, T('捕捉セル(内部ソース)', 'capture cells (internal sources)'),
            ha='left', va='bottom', fontsize=7.2)
    ax.annotate('', xy=(x1 + dx / 2, y1 + dy), xytext=(x1 + dx / 2 + 8, ny * dy + 2.5),
                arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    F.dim(ax, (0, -7), (nx * dx, -7), T('%d セル × %g m = %g m' % (nx, dx, nx * dx), '%d cells × %g m = %g m' % (nx, dx, nx * dx)),
          fontsize=7.2)
    F.dim(ax, (px0, -15), (nx * dx, -15), T('池 %d × %d セル(四周は壁)' % (nx - min(xs) + 1, ny),
                                             'pond %d × %d cells (walls on all sides)' % (nx - min(xs) + 1, ny)), fontsize=7.2)
    F.dim(ax, (nx * dx + 5, 0), (nx * dx + 5, ny * dy), '%g m' % (ny * dy), fontsize=7.2, rotation=90)
    F.note(ax, px0 + 2, 2, T('破線の矢印: 放流(放流セル)', 'dashed arrows: release (to the outlet cell)'), ha='left', va='bottom',
           fontsize=7)
    ax.set_xlim(-2, nx * dx + 12)
    ax.set_ylim(-21, ny * dy + 10)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(T('(a) 平面: 孤立した捕捉セル 4 つと、放流を受ける閉じた池', '(a) Plan: four isolated capture cells and a closed pond'))

    # (b) HV
    hv = c['dams'][0]['hv']
    bx.plot(hv[:, 1] / 1e4, hv[:, 0], color=F.THEORY, lw=1.0, marker='o', ms=4)
    for n, (hh, vv) in enumerate(hv[:, :2]):
        ha, ox, oy, va = (('left', 0.15, -0.2, 'top'), ('left', 0.15, -0.15, 'top'), ('right', -0.15, 0.0, 'center'))[min(n, 2)]
        F.note(bx, vv / 1e4 + ox, hh + oy, '(%g m, %g m³)' % (hh, vv), ha=ha, va=va, fontsize=7)
    seen = {}
    for d in c['dams']:
        seen.setdefault(d['h0'], []).append(d['k'])
    for n, (h0, ks) in enumerate(sorted(seen.items(), reverse=True)):
        v0 = vol(d1['hv'], h0)
        bx.plot([v0 / 1e4], [h0], marker='s', ms=6, color=F.SERIES[n], ls='none', zorder=5)
        F.label(bx, v0 / 1e4 + 0.2, h0, T('ダム %s の初期水位 %g m(V = %g m³)' % ('・'.join(map(str, ks)), h0, v0),
                                          'initial level of dam %s: %g m (V = %g m³)' % (', '.join(map(str, ks)), h0, v0)),
                ha='left', va='center', fontsize=7)
    F.grid(bx)
    bx.set_xlabel(T('貯水量 V (10⁴ m³)', 'storage V (10⁴ m³)'))
    bx.set_ylabel(T('貯水位 H (m)', 'level H (m)'))
    bx.set_xlim(-0.2, 7.0)
    bx.set_ylim(98.8, 113.0)
    bx.set_title(T('(b) 4 基に共通の HV', '(b) HV table shared by the four dams'))

    # (c) 流入と運転則の放流
    src = np.array(c['src'])
    tm = np.linspace(0, c['tt'] / 60, 721)
    qin = np.interp(tm, src[:, 0], src[:, 1])
    cx.plot(tm, qin, color=F.THEORY, lw=1.2, label=T('流入(4 基とも同じ内部ソース)', 'inflow (same source for all dams)'))
    q1 = np.array(c['qout1'])
    cx.plot(q1[:, 0], q1[:, 1], color=F.SERIES[0], lw=1.2, label=T('ダム 1 の放流量(時系列)', 'release of dam 1 (series)'))
    d4 = c['dams'][3]
    cx.plot([0, c['tt'] / 60], [d4['q0'], d4['q0']], color=F.SERIES[3], lw=1.2, ls=(0, (4, 2)),
            label=T('ダム 4 の一定量(制限水位より上)', 'dam 4, constant (above restricted level)'))
    rise = (src[1, 1] - src[0, 1]) / ((src[1, 0] - src[0, 0]) * 60)
    F.note(cx, 2, 2.08, T('流入の増減 %s m³/s/s\n制御器の変化の上限:\n判定 C %s、コマンド %s' % (sci(rise, 2), sci(TD.RATE), sci(CLI_RATE)),
                           'inflow changes by %s m³/s/s\ncontroller rate limit:\ncheck C %s, command %s' % (sci(rise, 2), sci(TD.RATE), sci(CLI_RATE))),
           ha='left', va='top', fontsize=7, color=F.TEXT2, linespacing=1.35)
    F.grid(cx)
    cx.set_xlim(0, c['tt'] / 60)
    cx.set_ylim(0, 2.75)
    cx.set_xlabel(T('時刻 (分)', 'time (min)'))
    cx.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    cx.legend(loc='upper left', fontsize=6.6, frameon=False)
    cx.set_title(T('(d) 流入と、運転則の放流(入力)', '(d) Inflow and rule releases (inputs)'))

    # (d) Run.sh の順
    dxa.axis('off')
    dxa.set_xlim(0, 1)
    dxa.set_ylim(0, 1)
    dxa.set_title(T('(c) Run.sh の順と、ランごとのダムへの set', '(c) Order of Run.sh and the sets given to the dams in each run'))
    items = (
        (T('1. test_dam.py(判定 A〜F)→ result/', '1. test_dam.py (checks A–F) → result/'),
         T('毎歩 set: ダム 2 ← ダム 1 と同じ段状の放流量、ダム 3 ← 見本の制御器\n'
           '(τ = %g s、上限 %g m³/s、変化の上限 %s m³/s/s)、ダム 1・4 ← 999(無視される)' % (TD.TAU, TD.QMAX, sci(TD.RATE)),
           'every step: dam 2 ← the stepped release of dam 1, dam 3 ← the sample controller\n'
           '(τ = %g s, max %g m³/s, rate limit %s m³/s/s), dams 1, 4 ← 999 (ignored)' % (TD.TAU, TD.QMAX, sci(TD.RATE)))),
        (T('2. dam_control.py(コマンド)→ result_control/・wrk_dam_control.csv',
           '2. dam_control.py (command) → result_control/, wrk_dam_control.csv'),
         T('全ダムに見本の制御器の目標(τ = %g s、上限 %g m³/s、変化の上限 %s m³/s/s)。\n'
           '効くのは外部運転のダム 2・3 だけ。最終水位が 104 m ± %g m' % (CLI_TAU, CLI_QMAX, sci(CLI_RATE), H_TOL),
           'the sample controller for all dams (τ = %g s, max %g m³/s, rate limit %s m³/s/s);\n'
           'only the externally operated dams 2, 3 follow. Final level 104 m ± %g m' % (CLI_TAU, CLI_QMAX, sci(CLI_RATE), H_TOL))),
        (T('3. 静的ドライバ test_encflow_bmi → result_driver/', '3. Static driver test_encflow_bmi → result_driver/'),
         T('毎歩 目標 = max(0, Qin + (V − V0)/1800 s)。終了コード 0', 'every step target = max(0, Qin + (V − V0)/1800 s); exit code 0')),
        (T('4. encflow(BMI なし)', '4. encflow (without BMI)'),
         T('モード 6 と合わない設定 2 通りが、起動時に決まった文言で止まる', 'two settings that do not fit mode 6 stop at start-up with the expected message')),
        (T('5. bmi-tester(入っていれば)', '5. bmi-tester (if installed)'), ''),
    )
    y = 0.975
    hs = (0.215, 0.2, 0.15, 0.15, 0.085)
    for (title, body), h in zip(items, hs):
        box(dxa, 0.003, y - h, 0.99, h, title, body, fc='white')
        y -= h + 0.035
    F.save(fig, 'setup.webp')


def read_cli():
    w = np.genfromtxt(os.path.join(HERE, 'wrk_dam_control.csv'), delimiter=',', names=True)
    return w


def read_dam(rdir, k):
    """ダムの CSV(列: t (h)、t (min)、H、V、Qin、Qout、Qspill、Qgw)。"""
    rows = [ln for ln in open(os.path.join(HERE, rdir, 'dams', 'dam%04d.csv' % k)) if not ln.startswith('#')]
    return np.array([[float(x) for x in ln.split(',')] for ln in rows])


def result():
    c = conf()
    w = read_cli()
    t = w['t_s'] / 60.0
    d1 = [read_dam('result', k) for k in (1, 2, 3, 4)]      # 工程 1: test_dam.py のラン
    fig, axs = F.figure(2, 2, width=11.0, height=8.0)
    fig.subplots_adjust(wspace=0.24, hspace=0.42)
    (px, qx), (ax, cx) = axs

    # (a) 流量(工程 1: test_dam.py のラン。判定 B・C・D)
    tm = d1[0][:, 1]
    px.plot(tm, d1[0][:, 4], color=F.THEORY, lw=1.6, label=T('流入(4 基とも)', 'inflow (all dams)'))
    names = {1: T('ダム 1(時系列)', 'dam 1 (series)'), 2: T('ダム 2(外部 = ダム 1 の値。B)', 'dam 2 (external = values of dam 1; B)'),
             3: T('ダム 3(見本の制御器。C)', 'dam 3 (sample controller; C)'), 4: T('ダム 4(一定量)', 'dam 4 (constant)')}
    for k in (1, 2, 3, 4):
        px.plot(tm, d1[k - 1][:, 5], color=F.SERIES[k - 1], lw=1.6 if k == 2 else 1.0, ls=(0, (3, 2.5)) if k == 2 else '-',
                label=names[k], zorder=3 if k == 2 else 2)
    F.note(px, 3, 2.06, T('ダム 1・4 には 999 を set(無視される。D)', '999 is set for dams 1, 4 (ignored; D)'), ha='left',
           va='bottom', fontsize=7)
    F.grid(px)
    px.set_xlim(0, c['tt'] / 60)
    px.set_ylim(0, 2.95)
    px.set_xlabel(T('時刻 (分)', 'time (min)'))
    px.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    px.legend(loc='upper left', fontsize=6.6, frameon=False, ncol=2, columnspacing=0.8, handlelength=1.8)
    px.set_title(T('(a) 工程 1(test_dam.py)の流入と放流(放流は 60 s ごと)', '(a) Inflow and releases, step 1 (test_dam.py; every 60 s)'))

    # (b) 貯水位(工程 1)
    F.band(qx, H_TARGET - H_TOL_C, H_TARGET + H_TOL_C, label=T('判定 C の許容(ダム 3)', 'tolerance of check C (dam 3)'))
    for k in (1, 2, 3, 4):
        qx.plot(tm, d1[k - 1][:, 2], color=F.SERIES[k - 1], lw=1.6 if k == 2 else 1.0, ls=(0, (3, 2.5)) if k == 2 else '-',
                label=T('ダム %d' % k, 'dam %d' % k), zorder=3 if k == 2 else 2)
    dev3 = np.abs(d1[2][1:, 2] - H_TARGET)
    k3 = int(np.argmax(dev3)) + 1
    F.probe(qx, tm[k3], d1[2][k3, 2])
    F.label(qx, tm[k3] - 2, H_TARGET + H_TOL_C + 0.02, T('ダム 3 の最大のずれ %.4f m(%g 分。点)' % (dev3.max(), tm[k3]),
                                                         'largest deviation of dam 3: %.4f m (%g min; dot)' % (dev3.max(), tm[k3])),
            ha='right', va='bottom', fontsize=7)
    d4 = c['dams'][3]
    qx.axhline(d4['hlim'], color=F.TEXT2, lw=0.7, ls=(0, (2, 2)))
    F.note(qx, 2, d4['hlim'] - 0.03, T('ダム 4 の制限水位 %g m' % d4['hlim'], 'restricted level of dam 4, %g m' % d4['hlim']),
           ha='left', va='top', fontsize=7)
    F.grid(qx)
    qx.set_xlim(0, c['tt'] / 60)
    qx.set_ylim(102.85, 105.15)
    qx.set_xlabel(T('時刻 (分)', 'time (min)'))
    qx.set_ylabel(T('貯水位 (m)', 'reservoir level (m)'))
    qx.legend(loc='upper left', fontsize=6.8, frameon=False, ncol=2, columnspacing=0.8, handlelength=1.8)
    qx.set_title(T('(b) 工程 1 の貯水位(ダム 2 はダム 1 に重なる)', '(b) Reservoir levels, step 1 (dam 2 on top of dam 1)'))

    # (c) 流量(工程 2: コマンドのラン)
    ax.plot(t, w['inflow_m3s_1'], color=F.THEORY, lw=1.6, label=T('流入(4 基とも)', 'inflow (all dams)'))
    for k in (1, 2, 3, 4):
        ax.plot(t, w['release_m3s_%d' % k], color=F.SERIES[k - 1], lw=1.0, label=T('ダム %d の放流' % k, 'release of dam %d' % k))
    for k in (1, 4):
        ax.plot(t, w['target_m3s_%d' % k], color=F.SERIES[k - 1], lw=0.8, ls=(0, (1, 1.5)))
    F.note(ax, 3, 2.06, T('点線: ダム 1・4 への目標(無視される)', 'dotted: targets sent to dams 1, 4 (ignored)'), ha='left',
           va='bottom', fontsize=7)
    F.grid(ax)
    ax.set_xlim(0, c['tt'] / 60)
    ax.set_ylim(0, 2.95)
    ax.set_xlabel(T('時刻 (分)', 'time (min)'))
    ax.set_ylabel(T('流量 (m³/s)', 'discharge (m³/s)'))
    ax.legend(loc='upper left', fontsize=6.6, frameon=False, ncol=2, columnspacing=0.8, handlelength=1.6)
    ax.set_title(T('(c) 工程 2(コマンド)の流入と放流(1 s ごと)', '(c) Inflow and releases, step 2 (command; every 1 s)'))

    # (d) ダム 2・3 の 104 m からのずれ (mm): 工程 2 のコマンドのラン(1 s)と工程 3 の静的ドライバのラン(1 分。V から)
    for k in (2, 3):
        dev = (w['level_m_%d' % k] - H_TARGET) * 1000
        cx.plot(t, dev, color=F.SERIES[k - 1], lw=1.0,
                label=T('ダム %d(工程 2、変化の上限 %s)' % (k, sci(CLI_RATE)), 'dam %d (step 2, rate limit %s)' % (k, sci(CLI_RATE))))
        cx.plot([t[-1]], [dev[-1]], marker='o', ms=4, color=F.SERIES[k - 1], ls='none')
    hv = c['dams'][1]['hv']
    a2, a3 = read_dam('result_driver', 2), read_dam('result_driver', 3)
    slope = (hv[1, 1] - hv[0, 1]) / (hv[1, 0] - hv[0, 0])        # 100〜105 m の区間の dV/dH (m2)
    v0 = vol(hv, H_TARGET)
    dev_d = (a2[:, 3] - v0) / slope * 1000
    same = np.array_equal(a2, a3)
    cx.plot(a2[:, 1], dev_d, ls='none', marker='x', ms=3.5, mew=0.9, color=F.TEXT2,
            label=T('ダム 2 = 3(工程 3 の静的ドライバ、上限なし)' if same else 'ダム 2(工程 3 の静的ドライバ)',
                    'dams 2 = 3 (step 3, static driver, no limit)' if same else 'dam 2 (step 3, static driver)'))
    F.grid(cx)
    cx.axhline(0, color=F.TEXT2, lw=0.6)
    cx.set_xlim(0, c['tt'] / 60)
    cx.set_ylim(-1.05, 0.55)
    cx.set_xlabel(T('時刻 (分)', 'time (min)'))
    cx.set_ylabel(T('104 m からのずれ (mm)', 'deviation from 104 m (mm)'))
    cx.legend(loc='lower right', fontsize=6.6, frameon=False)
    fin = ', '.join('%+.2f' % ((w['level_m_%d' % k][-1] - H_TARGET) * 1000) for k in (2, 3))
    F.note(cx, 3, 0.5, T('許容は ±%g mm(最終水位。枠の外)\n最終: %s mm(ダム 2, 3)' % (H_TOL * 1000, fin),
                         'tolerance ±%g mm (final level; off the plot)\nfinal: %s mm (dams 2, 3)' % (H_TOL * 1000, fin)),
           ha='left', va='top', fontsize=7, linespacing=1.35)
    cx.set_title(T('(d) ダム 2・3 の水位の 104 m からのずれ(工程 2・3)', '(d) Levels of dams 2, 3 relative to 104 m (steps 2, 3)'))
    F.save(fig, 'result.webp')


def main():
    setup()
    need = [os.path.join(HERE, 'wrk_dam_control.csv')] + [os.path.join(HERE, r, 'dams', 'dam%04d.csv' % k)
                                                          for r in ('result', 'result_driver') for k in (1, 2, 3, 4)]
    if all(os.path.exists(p) for p in need):
        result()
    else:
        print('result/dams/, wrk_dam_control.csv or result_driver/dams/ is missing; the result figure is not drawn (run ./Run.sh first)')


if __name__ == '__main__':
    main()
