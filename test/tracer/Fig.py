#!/usr/bin/env python3
"""test/tracer の図: スカラー輸送(1 次風上と MUSCL)の数値拡散。

  python3 Fig.py        → figs/setup.webp(配置)・figs/tracer.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param*.txt と make_init.py の勾配)から描く。結果図は ./Run.sh の結果(result*)を読み、
検定(Check_tracer.py)と同じ式で前線の広がり(D = σ²/(2t))と、プルームの横断分散の勾配
(Dy = (dσy²/dx)·u/2)を求めて理論値と比べる。Check_tracer.py は読み込むと判定を始めるので、
同じ式をここに写している(front_stats・plume_stats)。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

S = 9.0e-4                               # 勾配(make_init.py の S)
PDIAG = 2.0 / (2.0 + math.sqrt(2.0))     # ENC の斜めエッジへの配分(既定)
C0 = 100.0                               # 構成 A の初期濃度(param.txt の wq_c0)
A_CONF = (('result', 'param.txt'), ('result_a10dt2', 'param_a10dt2.txt'), ('result_a20', 'param_a20.txt'))
M_CONF = {'result': 'result_m', 'result_a10dt2': 'result_m_a10dt2', 'result_a20': 'result_m_a20'}


def read_param(name):
    txt = '\n'.join(line.split('!')[0] for line in open(os.path.join(HERE, name), encoding='utf-8'))
    num = lambda key: float(re.search(r'\b%s\s*=\s*([-0-9.eE+]+)' % re.escape(key), txt).group(1))
    p = dict(nx=int(num('nx')), ny=int(num('ny')), dx=num('dx'), dy=num('dy'), dt=num('dt'), tt=num('tt'))
    m = re.search(r'inflow_val\(:,1,1\)\s*=\s*[-0-9.]+\s*,\s*([-0-9.eE+]+)', txt)
    p['Q'] = float(m.group(1))
    m = re.search(r'wq_pt_cell\(:,1,1\)\s*=\s*(\d+)\s*,\s*(\d+)', txt)
    if m:
        p['src'] = (int(m.group(1)), int(m.group(2)))
        p['load'] = num('wq_pt_load(1)')
    return p


PA = {r: read_param(f) for r, f in A_CONF}
PB = read_param('param_b.txt')
I0 = PB['src'][0]                        # Check_tracer.py の i0(点源の列)
WIN = (I0 + 20, I0 + 319)                # 横断分散を測る列(源の 200〜3190 m 下流)


def times(rdir):
    return {int(l.split(',')[0]): float(l.split(',')[2])
            for l in open(os.path.join(HERE, rdir, 'FILENUMBER.csv')) if not l.startswith('#')}


def C(rdir, k):
    return np.loadtxt(os.path.join(HERE, rdir, 'C%04d.txt' % k))


def front_stats(c, dx, c0):
    """Check_tracer.py と同じ: 横断平均した f = C/c0 の増分 w の平均位置と分散。"""
    f = c.mean(axis=1) / c0
    w = np.clip(np.diff(f), 0.0, None)
    x = (np.arange(len(w)) + 1.0) * dx
    xm = (w * x).sum() / w.sum()
    var = (w * (x - xm) ** 2).sum() / w.sum()
    return xm, var, w.sum(), f


def front_series(rdir, p):
    """t ≥ 1790 s の出力ごとの (t, u, D, D_th, wsum, f の最後の値)。Check_tracer.py と同じ条件。"""
    out = []
    for k, t in sorted(times(rdir).items()):
        if k == 0 or k >= 9000 or t < 1790:
            continue
        xm, var, ws, f = front_stats(C(rdir, k), p['dx'], C0)
        if ws < 0.9:
            continue
        u = xm / t
        cr = u * p['dt'] / p['dx']
        out.append((t, u, var / (2 * t), u * p['dx'] * (1 - cr) / 2, ws, f[-1], var))
    return np.array(out)


def plume_stats(rdir):
    """Check_tracer.py と同じ: 最後の出力の列ごとの σy² と、その 1 次式の勾配、流速。"""
    tk = times(rdir)
    k = max(kk for kk in tk if kk < 9000)
    c = C(rdir, k)
    h = np.loadtxt(os.path.join(HERE, rdir, 'H%04d.txt' % k))
    ny = c.shape[0]
    dx, dy = PB['dx'], PB['dy']
    y = (np.arange(ny) + 0.5) * dy
    xs, s2 = [], []
    for i in range(WIN[0], WIN[1] + 1):
        col = c[:, i - 1]
        if col.sum() <= 0:
            continue
        ym = (col * y).sum() / col.sum()
        xs.append((i - I0) * dx)
        s2.append((col * (y - ym) ** 2).sum() / col.sum())
    xs, s2 = np.array(xs), np.array(s2)
    slope, icpt = np.polyfit(xs, s2, 1)
    u = PB['Q'] / (ny * dy * h[:, I0 + 100].mean())
    return tk[k], u, slope, icpt, xs, s2, c


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(3, 2, height_ratios=[0.5, 1.0, 1.25], width_ratios=[1.3, 1.0], hspace=0.45, wspace=0.18)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :])
    c = fig.add_subplot(gs[2, 0])
    d = fig.add_subplot(gs[2, 1])

    # (a) 構成 A(南北の水路を横に寝かせて描く。左が北の上流端)
    p = PA['result']
    L, W = p['ny'] * p['dy'], p['nx'] * p['dx']
    ys = 4.0
    F.rect(a, 0, 0, L, W * ys, F.WATER, alpha=0.75)
    a.plot([0, L], [0, 0], color=F.WALL, lw=2.0)
    a.plot([0, L], [W * ys, W * ys], color=F.WALL, lw=2.0)
    F.arrow(a, (-520, W * ys / 2), (-40, W * ys / 2), color=F.FLOW)
    F.label(a, -560, W * ys / 2, T('清水 %.0f m³/s\n(C = 0)' % p['Q'], 'clean water\n%.0f m³/s (C = 0)' % p['Q']),
            ha='right', va='center')
    F.arrow(a, (L + 40, W * ys / 2), (L + 520, W * ys / 2), color=F.FLOW)
    F.label(a, L + 560, W * ys / 2, T('自由流出', 'free outflow'), ha='left', va='center')
    F.label(a, L / 2, W * ys / 2, T('初期: 水深 1 m、C = %.0f mg/L。勾配 %.0e、n = 0.03 の等流(u = 1 m/s)'
                                    % (C0, S), 'initial: depth 1 m, C = %.0f mg/L; normal flow on slope %.0e, n = 0.03 (u = 1 m/s)'
                                    % (C0, S)), ha='center', va='center')
    F.dim(a, (0, -45), (L, -45), T('%.0f m(Δ = 10 m で %d セル、20 m で %d セル)'
                                   % (L, p['ny'], PA['result_a20']['ny']),
                                   '%.0f m (%d cells at Δ = 10 m, %d at 20 m)' % (L, p['ny'], PA['result_a20']['ny'])))
    F.note(a, L + 60, W * ys + 14, T('幅 3 セル(30 m・60 m)', '3 cells wide (30 m, 60 m)'), ha='right', va='bottom')
    a.set_xlim(-1900, L + 1500)
    a.set_ylim(-85, W * ys + 45)
    a.axis('off')
    a.set_title(T('(a) 構成 A: 縦断の数値拡散(南北の水路を横に寝かせて描く。左が北の上流端。幅は引き伸ばしてある)',
                  '(a) Configuration A: longitudinal diffusion (north–south channel drawn lying down, north = upstream at the left; width stretched)'))

    # (b) 構成 B(平面。縦は引き伸ばしてある)
    Lb, Wb = PB['nx'] * PB['dx'], PB['ny'] * PB['dy']
    F.rect(b, 0, 0, Lb, Wb, F.WATER, alpha=0.75)
    b.plot([0, Lb], [0, 0], color=F.WALL, lw=2.0)
    b.plot([0, Lb], [Wb, Wb], color=F.WALL, lw=2.0)
    F.rect(b, (WIN[0] - 1) * PB['dx'], 0, (WIN[1] - WIN[0] + 1) * PB['dx'], Wb, 'none', ec=F.TEXT2, lw=1.0,
           ls=(0, (3, 2)), zorder=3)
    xs0 = (I0 - 0.5) * PB['dx']
    ys0 = Wb - (PB['src'][1] - 0.5) * PB['dy']
    xx = np.linspace(xs0 + 1, Lb, 300)
    sig = np.sqrt(2 * (PDIAG / 2) * PB['dy'] * (xx - xs0))       # u = 1 m/s
    lo, hi = np.clip(ys0 - 2 * sig, 0, Wb), np.clip(ys0 + 2 * sig, 0, Wb)
    b.fill_between(xx, lo, hi, color=F.SERIES[0], alpha=0.18, lw=0, zorder=2)
    b.plot(xx, hi, color=F.SERIES[0], lw=0.8, zorder=2)
    b.plot(xx, lo, color=F.SERIES[0], lw=0.8, zorder=2)
    F.probe(b, xs0, ys0)
    F.label(b, xs0 - 60, ys0 + 70, T('点源 %.0f g/s\nセル (%d, %d)' % (PB['load'], *PB['src']),
                                     'point source %.0f g/s\ncell (%d, %d)' % (PB['load'], *PB['src'])), ha='left', va='bottom')
    for yy in np.linspace(60, Wb - 60, 5):
        F.arrow(b, (-420, yy), (-30, yy), color=F.FLOW, lw=1.2)
    F.label(b, -440, Wb / 2, T('清水\n%.0f m³/s' % PB['Q'], 'clean water\n%.0f m³/s' % PB['Q']), ha='right', va='center')
    F.arrow(b, (Lb + 30, Wb * 0.7), (Lb + 420, Wb * 0.7), color=F.FLOW)
    F.label(b, Lb + 440, Wb * 0.7, T('自由流出', 'free outflow'), ha='left', va='center')
    F.label(b, (WIN[0] + WIN[1]) / 2 * PB['dx'], 40, T('横断分散を測る列: 源の 200〜3190 m 下流',
                                                       'columns for the spread: 200–3190 m below the source'),
            ha='center', va='bottom')
    F.label(b, 4800, Wb - 60, T('薄い青: 理論の ±2σy(Dy = 0.293·u·Δy)', 'light blue: theoretical ±2σy (Dy = 0.293·u·Δy)'),
            ha='center', va='top')
    F.dim(b, (0, -70), (Lb, -70), T('%.0f m(%d セル、Δ = %.0f m)' % (Lb, PB['nx'], PB['dx']),
                                    '%.0f m (%d cells, Δ = %.0f m)' % (Lb, PB['nx'], PB['dx'])))
    F.dim(b, (Lb + 150, 0), (Lb + 150, Wb * 0.55), '', offset=(0, 0))
    F.label(b, Lb + 230, Wb * 0.27, T('幅 %.0f m\n(%d セル)' % (Wb, PB['ny']), 'width %.0f m\n(%d cells)' % (Wb, PB['ny'])),
            ha='left', va='center')
    b.set_xlim(-1900, Lb + 1500)
    b.set_ylim(-130, Wb + 20)
    b.axis('off')
    b.set_title(T('(b) 構成 B: 横断の数値拡散(平面。西から東へ一様に流れ、北と南は壁。縦は引き伸ばしてある)',
                  '(b) Configuration B: transverse diffusion (plan; uniform flow from west to east, walls north and south; vertical stretched)'))

    # (c) 前線の広がりの測り方(理論の形で描く)
    s = np.linspace(-700, 700, 400)
    D, t = 4.5, 3600.0
    f = 0.5 * np.array([math.erfc(-v / math.sqrt(4 * D * t)) for v in s])
    w = np.exp(-s ** 2 / (4 * D * t)) / math.sqrt(4 * math.pi * D * t)
    c.plot(s, f, color=F.SERIES[0], lw=1.6, label=T('f = C/C0(横断平均)', 'f = C/C0 (cross-section mean)'))
    c.plot(s, w / w.max() * 0.6, color=F.SERIES[1], lw=1.4, label=T('w = df/ds(形だけ。縦は任意)', 'w = df/ds (shape only)'))
    sg = math.sqrt(2 * D * t)
    c.axvline(0, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.dim(c, (-sg, 0.33), (sg, 0.33), '±σ')
    F.note(c, 10, 0.98, T('前線の位置 x_f = w の平均', 'front position x_f = mean of w'), ha='left', va='top')
    F.note(c, -680, 0.86, T('上流: 清水', 'upstream:\nclean water'), ha='left', va='top')
    F.note(c, 680, 0.62, T('下流: 初めの水', 'downstream:\ninitial water'), ha='right', va='top')
    c.set_xlim(-700, 700)
    c.set_ylim(-0.05, 1.1)
    c.set_xlabel(T('前線からの距離 s − x_f (m)', 'distance from the front s − x_f (m)'))
    c.set_ylabel('f')
    c.set_title(T('(c) 前線の広がり: σ² = w の分散、D = σ²/(2t)', '(c) Front spreading: σ² = variance of w, D = σ²/(2t)'))
    c.legend(loc='center left', bbox_to_anchor=(0.0, 0.5))
    F.grid(c)

    # (d) ENC の 1 次風上: 受け手は上流の 3 セルから受け取る
    for r in range(3):
        for q in range(3):
            F.rect(d, q, r, 1, 1, F.WATER if q < 2 else '#e6f0fc', ec='white', lw=1.2)
    kw = dict(arrowstyle='-|>', color=F.FLOW, mutation_scale=11, shrinkA=0, shrinkB=4)
    d.annotate('', xy=(1.5, 1.5), xytext=(0.5, 1.5), arrowprops=dict(lw=2.2, **kw))
    d.annotate('', xy=(1.5, 1.5), xytext=(0.5, 2.5), arrowprops=dict(lw=1.6, **kw))
    d.annotate('', xy=(1.5, 1.5), xytext=(0.5, 0.5), arrowprops=dict(lw=1.6, **kw))
    for yy in (0.5, 1.5, 2.5):
        d.plot([0.5], [yy], marker='o', ms=4, color=F.TEXT2, mec='white')
    d.plot([1.5], [1.5], marker='o', ms=7, color=F.FLOW, mec='white')
    F.note(d, -0.08, 2.5, 'p_d/2 = 0.293', ha='right', va='center', color=F.TEXT)
    F.note(d, -0.08, 1.5, '1 − p_d = 0.414', ha='right', va='center', color=F.TEXT)
    F.note(d, -0.08, 0.5, 'p_d/2 = 0.293', ha='right', va='center', color=F.TEXT)
    F.note(d, 3.25, 1.5, T('x 方向の一様流でも、受け手は\n上流の 3 行の濃度を混ぜて受け取る\n'
                           '→ 横断の拡散 Dy = (p_d/2)·u·Δy\n(流量の割合。p_d = 2/(2+√2))',
                           'even for uniform flow in x, the receiver\nmixes the concentrations of 3 upstream rows\n'
                           '→ transverse diffusion Dy = (p_d/2)·u·Δy\n(shares of the discharge; p_d = 2/(2+√2))'),
           ha='left', va='center', fontsize=8)
    F.arrow(d, (0.1, 3.25), (1.0, 3.25), color=F.TEXT2, lw=1.0)
    F.note(d, 1.1, 3.25, T('流れ u', 'flow u'), ha='left', va='center')
    d.set_xlim(-1.9, 7.4)
    d.set_ylim(-0.2, 3.6)
    d.set_aspect('equal')
    d.axis('off')
    d.set_title(T('(d) 1 次風上で受け手(●)へ入る割合', '(d) Shares entering the receiver (●), 1st-order upwind'))
    F.save(fig, 'setup.webp')


def result():
    fig, ax = F.figure(2, 2, width=11.0, height=7.8, gridspec_kw=dict(hspace=0.45, wspace=0.24))
    a, b, c, d = ax[0, 0], ax[0, 1], ax[1, 0], ax[1, 1]

    # (a) 構成 A(Δ = 10 m、dt = 1 s)の前線と理論の erfc 形
    p = PA['result']
    ser = front_series('result', p)
    tk = times('result')
    kk = [k for k in sorted(tk) if 0 < k < 9000 and k % 3 == 0]
    s = (np.arange(p['ny']) + 0.5) * p['dx']
    for n, k in enumerate(kk):
        t = tk[k]
        f1 = C('result', k).mean(axis=1) / C0
        fm = C('result_m', k).mean(axis=1) / C0
        row = ser[np.argmin(abs(ser[:, 0] - t))]
        u, dth = row[1], row[3]
        fth = 0.5 * np.array([math.erfc(-(v - u * t) / math.sqrt(4 * dth * t)) for v in s])
        a.plot(s / 1000, fth, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label=T('理論 D_th の erfc', 'erfc with D_th') if n == 0 else None)
        a.plot(s / 1000, f1, color=F.SERIES[0], lw=1.5, label=T('1 次風上', '1st-order upwind') if n == 0 else None)
        a.plot(s / 1000, fm, color=F.SERIES[1], lw=1.3, label='MUSCL' if n == 0 else None)
        F.note(a, u * t / 1000, 1.06, T('%.0f 分' % (t / 60), '%.0f min' % (t / 60)), ha='center', va='bottom')
    a.set_xlim(0, p['ny'] * p['dx'] / 1000)
    a.set_ylim(-0.05, 1.18)
    a.set_xlabel(T('北端からの流下距離 (km)', 'distance from the north end (km)'))
    a.set_ylabel(T('C / C0(横断平均)', 'C / C0 (cross-section mean)'))
    a.set_title(T('(a) 構成 A(Δ = 10 m、dt = 1 s)の清水前線', '(a) Clean-water front, configuration A (Δ = 10 m, dt = 1 s)'))
    a.legend(loc='center left')
    F.grid(a)

    # (b) 1 次風上の D / D_th(構成 A)と Dy / Dy_th(構成 B)
    F.band(b, 0.8, 1.2, label=T('許容 ±20 %(判定 2・3)', 'tolerance ±20 % (items 2, 3)'))
    b.axhline(1.0, color=F.THEORY, lw=0.8, ls=(0, (4, 2)))
    names = {'result': T('A: Δ 10 m、dt 1 s', 'A: Δ 10 m, dt 1 s'), 'result_a10dt2': T('A: Δ 10 m、dt 2 s', 'A: Δ 10 m, dt 2 s'),
             'result_a20': T('A: Δ 20 m、dt 2 s', 'A: Δ 20 m, dt 2 s')}
    for n, (r, _) in enumerate(A_CONF):
        sr = front_series(r, PA[r])
        b.plot(sr[:, 0] / 60, sr[:, 2] / sr[:, 3], color=F.SERIES[n], lw=1.2, marker='o', ms=4, label=names[r])
        if r == 'result_a20':
            last = sr[-1]
            F.note(b, last[0] / 60 - 1, last[2] / last[3] - 0.012,
                   T('出口の列で f = %.3f:\n前線の %.1f %% が流出' % (last[5], (1 - last[5]) * 100),
                     'f = %.3f at the outlet row:\n%.1f %% of the front has left' % (last[5], (1 - last[5]) * 100)),
                   ha='right', va='top')
    tb, ub, slope, icpt, xs, s2, _ = plume_stats('result_b')
    dyth = PDIAG / 2 * ub * PB['dy']
    b.plot([tb / 60], [slope * ub / 2 / dyth], lw=0, marker='D', ms=6, color=F.SERIES[3],
           label=T('B: 横断 Dy(Δ 10 m、120 分)', 'B: transverse Dy (Δ 10 m, 120 min)'))
    b.set_xlim(25, 125)
    b.set_ylim(0.7, 1.42)
    b.set_xticks([30, 45, 60, 75, 90, 105, 120])
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('実測 / 理論', 'measured / theory'))
    b.set_title(T('(b) 1 次風上の数値拡散と理論値の比', '(b) Numerical diffusion of 1st-order upwind / theory'))
    b.legend(loc='upper left', ncol=2, fontsize=7.5)
    F.grid(b)

    # (c) 構成 B: σy² の勾配
    tm, um, slm, icm, xsm, s2m, _ = plume_stats('result_m_b')
    xm_ = 0.5 * (xs[0] + xs[-1])
    y_mid = slope * xm_ + icpt
    xl = np.array([xs[0], xs[-1]])
    th = 2 * dyth / ub
    c.fill_between(xl / 1000, y_mid + 0.8 * th * (xl - xm_), y_mid + 1.2 * th * (xl - xm_), color=F.BAND, lw=0,
                   label=T('理論の勾配 2·Dy_th/u の ±20 %', '±20 % of the theoretical slope 2·Dy_th/u'))
    c.plot(xs / 1000, s2, color=F.SERIES[0], lw=1.5, label=T('1 次風上', '1st-order upwind'))
    c.plot(xl / 1000, slope * xl + icpt, color=F.THEORY, lw=0.9, ls=(0, (4, 2)),
           label=T('1 次式のあてはめ(勾配 %.2f m)' % slope, 'linear fit (slope %.2f m)' % slope))
    c.plot(xsm / 1000, s2m, color=F.SERIES[1], lw=1.5, label=T('MUSCL(勾配 %.2f m)' % slm, 'MUSCL (slope %.2f m)' % slm))
    _, _, slf, _, xsf, s2f, _ = plume_stats('result_mf_b')
    c.plot(xsf / 1000, s2f, color=F.SERIES[2], lw=2.0, clip_on=False,
           label=T('MUSCL + 流量の組み替え(勾配 %.2f m)' % slf, 'MUSCL + rearranged discharges (slope %.2f m)' % slf))
    c.set_xlim(0, 3.3)
    c.set_ylim(0, 1.15 * max(s2.max(), (y_mid + 1.2 * th * (xl - xm_)).max()))
    c.set_xlabel(T('点源からの流下距離 (km)', 'distance below the source (km)'))
    c.set_ylabel('σy² (m²)')
    c.set_title(T('(c) 構成 B: 横断分散 σy² の増え方', '(c) Configuration B: growth of the transverse variance σy²'))
    c.legend(loc='upper left')
    F.grid(c)

    # (d) MUSCL / 1 次風上(分散の比 = 拡散係数の比)
    groups = []
    for n, (r, _) in enumerate(A_CONF):
        rr = []
        tk1 = times(M_CONF[r])
        for k in sorted(tk1):
            t = tk1[k]
            if k == 0 or k >= 9000 or t < 1790 or k % 3 != 0:
                continue
            v1 = front_stats(C(r, k), PA[r]['dx'], C0)[1]
            vm = front_stats(C(M_CONF[r], k), PA[r]['dx'], C0)[1]
            rr.append((t, vm / v1))
        groups.append((names[r], rr))
    x0 = 0
    ticks, tl = [], []
    for g, (nm, rr) in enumerate(groups):
        F.rect(d, x0 - 0.45, 0, 2.9, 0.5, F.BAND, zorder=0)
        for m, (t, r) in enumerate(rr):
            d.plot([x0 + m], [r], lw=0, marker='o', ms=6, color=F.SERIES[m],
                   label=T('%.0f 分' % (t / 60), '%.0f min' % (t / 60)) if g == 0 else None)
        ticks.append(x0 + 1)
        tl.append(nm.replace('A: ', 'A\n').replace('、', '\n').replace(', ', '\n'))
        x0 += 4
    F.rect(d, x0 - 0.45, 0, 0.9, 0.2, F.BAND, zorder=0)
    d.plot([x0], [(slm * um) / (slope * ub)], lw=0, marker='D', ms=6, color=F.SERIES[3],
           label=T('120 分(横断 Dy)', '120 min (transverse Dy)'))
    ticks.append(x0)
    tl.append(T('B\n横断', 'B\ntransverse'))
    F.note(d, 0.5, 0.51, T('許容 0.5 以下(判定 4)', 'tolerance ≤ 0.5 (item 4)'), ha='left', va='bottom')
    F.note(d, x0 + 0.5, 0.21, T('0.2 以下\n(判定 5)', '≤ 0.2\n(item 5)'), ha='right', va='bottom')
    d.set_xticks(ticks)
    d.set_xticklabels(tl, fontsize=7.5)
    d.set_xlim(-0.8, x0 + 0.8)
    d.set_ylim(0, 0.62)
    d.set_ylabel(T('MUSCL / 1 次風上', 'MUSCL / 1st-order upwind'))
    d.set_title(T('(d) MUSCL の数値拡散(1 次風上との比)', '(d) Numerical diffusion of MUSCL (ratio to 1st order)'))
    d.legend(loc='upper right', fontsize=7.5)
    F.grid(d, axis='y')
    F.save(fig, 'tracer.webp')


if __name__ == '__main__':
    setup()
    result()
