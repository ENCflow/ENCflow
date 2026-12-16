#!/usr/bin/env python3
"""test/nhwave_nh の図: 閉じた正方水槽の定在波に 1 層の非静水圧補正を掛ける。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

水槽・初期水位・プローブ・周期の測り方・理論の周期は test/nhwave と共通なので、../nhwave/Fig.py(と
Dispersion.py)の関数を使う。配置図は param.txt から描く。結果図は ./Run.sh の結果(result/probes・
result/H9998.txt・result/Log.txt と reference/Log.txt)を読み、test/nhwave の結果(../nhwave/result)があれば
静水圧の水位と分布を重ねる。
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WAVE = os.path.join(HERE, '..', 'nhwave')
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

_spec = importlib.util.spec_from_file_location('nhwave_fig', os.path.join(WAVE, 'Fig.py'))
W = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(W)

P = W.read_param(os.path.join(HERE, 'param.txt'))
H = float(P['h0'])
A = W.AREL * H
assert H == W.H and P['pbxy'] == W.P['pbxy'] and P['lx'] == W.P['lx'] and P['nx'] == W.P['nx']   # 同じ水槽
TH = W.TH


def probe(case_dir, k):
    return W.probe(os.path.join(case_dir, 'result', 'probes', 'probe%04d.csv' % k))


def period(case_dir, k):
    return W.measure_period(os.path.join(case_dir, 'result', 'probes', 'probe%04d.csv' % k))[0]


def cell(ax, title, widen):
    """壁に接するセルの 8 方向のエッジ。widen なら塞がれた斜め分を E・W に足す。"""
    for x0 in (-1.5, -0.5, 0.5):
        for y0 in (-1.5, -0.5):
            F.rect(ax, x0, y0, 1.0, 1.0, F.WATER, ec='white', lw=0.8)
    F.rect(ax, -1.7, 0.5, 3.4, 0.24, F.WALL)
    w = (1.0 + 0.5 * W.PD / (1.0 - W.PD)) * 1.25 if widen else 1.0
    F.links(ax, 0.0, 0.0, d=1.0, blocked={'N', 'NE', 'NW'}, widths={'E': w, 'W': w})
    F.label(ax, 0.0, 0.62, T('壁', 'wall'), ha='center', va='bottom', color='white', fontsize=7.5,
            bbox=dict(fc=F.WALL, ec='none', pad=0.4))
    ax.set_xlim(-1.7, 1.7)
    ax.set_ylim(-1.75, 1.05)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title, fontsize=9)


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.2, 1.0], width_ratios=[1.15, 1.25, 0.8, 0.8], hspace=0.32, wspace=0.3)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    d1 = fig.add_subplot(gs[0, 2])
    d2 = fig.add_subplot(gs[0, 3])
    c = fig.add_subplot(gs[1, :])
    xc = (np.arange(W.NX) + 0.5) * W.DX
    fx = np.cos(W.M * np.pi * xc / W.LX)[None, :] * np.ones((W.NY, 1))
    W.mode_plan(a, fx, T('(a) 平面: 初期水位 η/a', '(a) Plan: initial η/a'))

    # (b) 1 層モデルの鉛直の構造(静水圧からのずれ q は水面で 0、底面で q_b の直線)
    b.set_title(T('(b) 1 層の非静水圧モデル', '(b) One-layer non-hydrostatic model'))
    xs = np.linspace(0, 1.0, 200)
    eta = 1.0 + 0.12 * np.cos(2 * np.pi * xs)
    b.fill_between(xs, 0, eta, color=F.WATER, lw=0)
    b.plot(xs, eta, color=F.WATER_LINE, lw=1.2)
    b.fill_between([0, 1.0], -0.12, 0, color=F.GROUND, lw=0)
    b.plot([0, 1.0], [0, 0], color=F.GROUND_LINE, lw=0.9)
    x0 = 0.25
    e0 = 1.0 + 0.12 * np.cos(2 * np.pi * x0)
    b.plot([x0, x0], [0, e0], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    F.arrow(b, (x0, e0 - 0.02), (x0, e0 + 0.2), color=F.FLOW, lw=1.2)
    F.arrow(b, (x0, 0.02), (x0, 0.2), color=F.FLOW, lw=1.2)
    F.label(b, x0 + 0.03, e0 + 0.13, '$w_s$', ha='left', va='center')
    F.label(b, x0 + 0.03, 0.14, '$w_b$', ha='left', va='center')
    qb = 0.3
    xq = 0.62
    b.plot([xq, xq], [0, e0], color=F.TEXT2, lw=0.7)
    b.fill_between([xq, xq + qb], [0, 0], [0, 0], color=F.SERIES[0])
    b.fill([xq, xq + qb, xq], [0, 0, e0], color=F.SERIES[0], alpha=0.18, lw=0)
    b.plot([xq, xq + qb, xq], [e0, 0, 0], color=F.SERIES[0], lw=1.2)
    F.label(b, xq + qb + 0.01, 0.05, '$q_b$', ha='left', va='bottom')
    F.label(b, xq + 0.02, e0 + 0.05, 'q = 0', ha='left', va='bottom')
    F.note(b, 0.5, -0.17, T('q: 静水圧からのずれ(鉛直に直線)、β = h²/4', 'q: deviation from hydrostatic (linear in z), β = h²/4'),
           ha='center', va='top')
    b.set_xlim(-0.02, 1.08)
    b.set_ylim(-0.32, 1.4)
    b.axis('off')

    cell(d1, T('(d) 静水圧の予測子\n(振り替える)', '(d) Hydrostatic predictor\n(reassigned)'), True)
    cell(d2, T('(e) 非静水圧の射影\n(静的な通過幅)', '(e) Non-hydrostatic\nprojection (static widths)'), False)

    # (c) 縦断(test/nhwave と同じ)
    ex = 100.0
    x = np.linspace(0, W.LX, 801)
    eta = H + ex * A * np.cos(W.KX * x)
    zmin = -1.6
    c.fill_between([0, W.LX], zmin, 0, color=F.GROUND, lw=0, zorder=1)
    c.plot([0, W.LX], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=3)
    c.fill_between(x, 0, eta, color=F.WATER, lw=0, zorder=2)
    c.plot(x, eta, color=F.WATER_LINE, lw=1.2, zorder=4)
    c.plot([0, W.LX], [H, H], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)), zorder=4)
    for xw in (0.0, W.LX):
        c.plot([xw, xw], [zmin, H + 2.6], color=F.WALL, lw=3.0, zorder=6)
    for k, (xp, yp) in enumerate(W.PROBES, 1):
        F.probe(c, xp, H + ex * A * np.cos(W.KX * xp) + 0.25, 'P%d' % k, va='bottom')
    F.dim(c, (0.0, H + 2.1), (2 * np.pi / W.KX, H + 2.1), T('波長 50 m(50 セル)', 'wavelength 50 m (50 cells)'))
    F.dim(c, (88.0, 0.0), (88.0, H), 'H = %g m' % H)
    F.dim(c, (0.0, -0.95), (W.LX, -0.95), T('L = %g m(Δx = %g m)', 'L = %g m (Δx = %g m)') % (W.LX, W.DX))
    F.label(c, 75.0, H + 1.15, T('水面(振幅 a = %g mm = 10⁻³H を 100 倍に描く)' % (A * 1000),
                                 'surface (amplitude a = %g mm = 10⁻³H, drawn ×100)' % (A * 1000)), ha='center', va='bottom')
    F.label(c, 38.0, H / 2, T('静水 u = 0 から始める。全セルで非静水圧の補正を解く(CG)',
                              'starts from rest, u = 0; the correction is solved in every cell (CG)'), ha='center', va='center')
    F.label(c, 1.2, H - 1.4, T('壁', 'wall'), ha='left', va='center')
    F.label(c, W.LX - 1.2, H - 1.4, T('壁', 'wall'), ha='right', va='center')
    F.label(c, 6.0, -0.45, T('平坦な床 z = 0、無摩擦', 'flat bed z = 0, frictionless'), ha='left', va='center')
    c.set_xlim(-3, W.LX + 3)
    c.set_ylim(zmin, H + 3.0)
    c.set_xlabel('x (m)')
    c.set_ylabel('z (m)')
    c.set_title(T('(c) 縦断(test/nhwave と同じ水槽・初期水位)', '(c) Longitudinal section (the same tank and initial level as test/nhwave)'))
    # 上の段の見出しの高さを (a) にそろえる(縦横比を固定した軸は箱が縮むため)
    fig.canvas.draw()
    ya = a.title.get_window_extent().y0 / fig.bbox.height
    for ax in (b, d1, d2):
        box = ax.get_position()
        ax.set_title(ax.get_title(loc='left'), y=(ya - box.y0) / box.height, fontsize=ax.title.get_fontsize())
    F.save(fig, 'setup.webp')


def result():
    t1, e1 = probe(HERE, 1)
    t2, e2 = probe(HERE, 2)
    T1, T2 = period(HERE, 1), period(HERE, 2)
    has_h = os.path.exists(os.path.join(WAVE, 'result', 'probes', 'probe0001.csv'))
    fig = F.plt.figure(figsize=(11.0, 6.8))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], width_ratios=[1.15, 1.0, 1.0], hspace=0.55, wspace=0.42)
    a = fig.add_subplot(gs[0, :2])
    b = fig.add_subplot(gs[0, 2])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    e = fig.add_subplot(gs[1, 2])

    # (a) 水位
    a.axhline(0, color=F.TEXT2, lw=0.6)
    if has_h:
        th, eh = probe(WAVE, 1)
        a.plot(th, eh / A, color=F.SERIES[1], lw=0.9, label=T('静水圧 P1(test/nhwave)', 'hydrostatic P1 (test/nhwave)'))
    a.plot(t1, e1 / A, color=F.SERIES[2], lw=1.1, label=T('非静水圧 P1(壁の行)', 'non-hydrostatic P1 (wall row)'))
    a.plot(t2, e2 / A, color=F.SERIES[0], lw=1.1, label=T('非静水圧 P2(中央の行)', 'non-hydrostatic P2 (middle row)'))
    a.set_xlim(0, float(P['tt']))
    a.set_ylim(-1.35, 1.75)
    a.set_yticks([-1, -0.5, 0, 0.5, 1])
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel('η / a')
    a.set_title(T('(a) プローブの水位(kH = %.2f)' % (W.KX * H), '(a) Water level at the probes (kH = %.2f)' % (W.KX * H)))
    a.legend(loc='upper left', ncol=2)
    F.grid(a)

    # (b) 40 s の水位の y 分布(腹の列 x = 0.5 m。中央の行 j = 50 の値で割る)
    yc = W.LY - (np.arange(W.NY) + 0.5) * W.DX
    jm = W.NY // 2 - 1
    hn = np.loadtxt(os.path.join(HERE, 'result', 'H9998.txt')) - H
    if has_h:
        hh = np.loadtxt(os.path.join(WAVE, 'result', 'H9998.txt')) - H
        b.plot(hh[:, 0] / hh[jm, 0], yc, color=F.SERIES[1], lw=1.0, drawstyle='steps-mid', label=T('静水圧', 'hydrostatic'))
    b.plot(hn[:, 0] / hn[jm, 0], yc, color=F.SERIES[0], lw=1.0, drawstyle='steps-mid', label=T('非静水圧', 'non-hydrostatic'))
    b.axhspan(0, 1, color=F.WALL, alpha=0.15, lw=0)
    b.axhspan(W.LY - 1, W.LY, color=F.WALL, alpha=0.15, lw=0)
    b.set_ylim(0, W.LY)
    b.set_xlim(0.78, 1.06)
    b.set_xlabel(T('η / η(中央の行)(t = %g s、x = 0.5 m)' % float(P['tt']),
                   'η / η(middle row) (t = %g s, x = 0.5 m)' % float(P['tt'])))
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 最後の水位の y 分布', '(b) Final level across y'))
    b.legend(loc='center left', fontsize=7)
    F.grid(b)
    F.note(b, 0.79, 2.0, T('壁の行', 'wall row'), ha='left', va='bottom', fontsize=7)

    # (c) P1 と P2 の差
    c.axhline(0, color=F.TEXT2, lw=0.6)
    if has_h:
        th2, eh2 = probe(WAVE, 2)
        c.plot(th, (eh - eh2) / A, color=F.SERIES[1], lw=0.9, label=T('静水圧', 'hydrostatic'))
    c.plot(t1, (e1 - e2) / A, color=F.SERIES[0], lw=0.9, label=T('非静水圧', 'non-hydrostatic'))
    c.set_xlim(0, float(P['tt']))
    c.set_ylim(-0.2, 0.2)
    c.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    c.set_ylabel('(η_P1 − η_P2) / a')
    c.set_title(T('(c) 壁の行と中央の行の差', '(c) Wall row minus middle row'))
    c.legend(loc='lower left', fontsize=7)
    F.grid(c)

    # (d) 周期の拡大
    vals = [(T('連続 1 層 NH', 'continuous 1-layer NH'), TH['nh_cont'], 4),
            (T('ENC 平面の Λ', 'ENC Λ, plane'), TH['nh_plane'], 3),
            (T('ENC 壁つき(振り替えなし)', 'ENC walled, no reassignment'), TH['nh_wall'], 2)]
    for name, v, y in vals:
        d.plot([v], [y], 'D', ms=5, color=F.THEORY, zorder=4)
        F.note(d, v, y + 0.25, '%s\n%.4f s' % (name, v), ha='center', va='bottom', fontsize=7)
    d.plot([T1], [1.0], 'o', ms=6, color=F.SERIES[2], mec='white', mew=0.6, zorder=5, label='P1')
    d.plot([T2], [0.4], 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, zorder=5, label='P2')
    F.note(d, T1, 1.2, '%.4f s' % T1, ha='center', va='bottom', fontsize=7)
    F.note(d, T2, 0.6, '%.4f s' % T2, ha='center', va='bottom', fontsize=7)
    d.set_xlim(6.308, 6.352)
    d.set_ylim(0.0, 5.3)
    d.set_yticks([])
    d.spines['left'].set_visible(False)
    d.set_xlabel(T('周期 T (s)', 'period T (s)'))
    d.set_title(T('(d) 周期と 1 層 NH の理論', '(d) Period and 1-layer NH theory'))
    d.legend(loc='lower right', fontsize=7)
    F.grid(d, axis='x')

    worst, nrun, nref = W.log_worst(HERE)
    if worst is None:
        e.text(0.5, 0.5, T('行の数が違う(%d / %d)' % (nrun, nref), 'row counts differ (%d / %d)' % (nrun, nref)),
               ha='center', va='center', transform=e.transAxes)
    else:
        W.log_panel(e, worst, T('(e) Log.txt と reference の差(%d 行)' % nrun, '(e) Log.txt vs reference (%d rows)' % nrun))
    F.save(fig, 'result.webp')
    last = t1 > float(P['tt']) - T1
    print('P1 T = %.4f s, P2 T = %.4f s; theory nh_plane %.4f nh_wall %.4f nh_cont %.4f exact %.4f'
          % (T1, T2, TH['nh_plane'], TH['nh_wall'], TH['nh_cont'], TH['exact']))
    print('last-period max |eta|/a: P1 %.4f, P2 %.4f; max |P1-P2|/a = %.4f'
          % (np.abs(e1[last]).max() / A, np.abs(e2[last]).max() / A, np.abs(e1 - e2).max() / A))
    print('Log worst quanta per column:', dict(zip(W.LOG_COLS, worst)) if worst else (nrun, nref))


if __name__ == '__main__':
    setup()
    result()
