#!/usr/bin/env python3
"""test/nhbottom 構成 2(海底地滑り)の図と数表: 静水圧 / NH(加速度項なし)/ NH + 加速度項。

  python3 Landslide.py      → figs/landslide.webp と数表(python3 Fig.py からも呼ばれる)
  python3 Landslide.py en   → en/figs/landslide.webp(英語ラベル)

result_ls_h・result_ls_n・result_ls_b(./encflow param_ls_h.txt など)のプローブ波形と中央の行の水面を比べる。
result_ls_b025・result_ls_n025(dt = 0.025 s)があれば dt 半減との差(一段遅れの影響)を、result_ls_bd(運動量の
拡散 ν = 0.3 m²/s)があれば斜面下端の振動の振幅を、数表に足す。計算本体の外。numpy・matplotlib。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

DX, J = 5.0, 19                          # Δx (m)、中央の行(ファイルの行番号。pbxy の行 20)
G, HFOOT = 9.8, 39.0                     # 斜面下端(P3)の水深 (m)
CASES = [('result_ls_b', 0, '-', T('NH + 加速度項(param_ls_b.txt)', 'NH + acceleration term (param_ls_b.txt)')),
         ('result_ls_h', 1, '-', T('静水圧(param_ls_h.txt)', 'hydrostatic (param_ls_h.txt)')),
         ('result_ls_n', 2, '-', T('NH、加速度項なし(param_ls_n.txt)', 'NH, no acceleration term (param_ls_n.txt)'))]
PROBES = [(2, T('P2: x = 212.5 m(汀線のすぐ沖、水深 5 m)', 'P2: x = 212.5 m (just off the shoreline, depth 5 m)')),
          (3, T('P3: x = 297.5 m(斜面下端、水深 39 m)', 'P3: x = 297.5 m (foot of the slope, depth 39 m)')),
          (4, T('P4: x = 397.5 m(湖の中央、水深 40 m)', 'P4: x = 397.5 m (lake centre, depth 40 m)')),
          (5, T('P5: x = 547.5 m(対岸側、水深 40 m)', 'P5: x = 547.5 m (far-shore side, depth 40 m)'))]


def path(*a):
    return os.path.join(HERE, *a)


def probe(rdir, n):
    d = np.loadtxt(path(rdir, 'probes', 'probe%04d.csv' % n), delimiter=',', comments='#')
    return d[:, 0] * 3600.0, d[:, 2] + d[:, 3]


def times(rdir):
    return {int(ln.split(',')[0]): float(ln.split(',')[2]) for ln in open(path(rdir, 'FILENUMBER.csv')) if not ln.startswith('#')}


def section(rdir, t):
    tm = times(rdir)
    k = min(tm, key=lambda q: abs(tm[q] - t))
    e = np.loadtxt(path(rdir, 'E%04d.txt' % k))[J]
    z = np.loadtxt(path(rdir, 'Z%04d.txt' % k))[J]
    return np.where(e > z + 0.01, e, np.nan), z


def amp(t, e, t0, t1):
    """区間 [t0, t1) の振動の片振幅(最大と最小の差の半分)。"""
    s = (t >= t0) & (t < t1)
    return 0.5 * (e[s].max() - e[s].min()) if s.any() else np.nan


def main():
    x = (np.arange(120) + 0.5) * DX
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.0, 1.05], hspace=0.55, wspace=0.25)
    axs = [fig.add_subplot(gs[r, c]) for r in range(2) for c in range(2)]
    e5 = fig.add_subplot(gs[2, 0])
    f6 = fig.add_subplot(gs[2, 1])
    for ax, (n, lab) in zip(axs, PROBES):
        for rdir, k, ls, cl in CASES:
            t, e = probe(rdir, n)
            ax.plot(t, e, color=F.SERIES[k], lw=0.9, ls=ls, label=cl)
        ax.set_xlim(0, 120)
        ax.set_xlabel(T('時刻 t (s)', 'time t (s)'))
        ax.set_ylabel(T('水面 (m)', 'surface (m)'))
        ax.set_title('(%s) %s' % ('abcd'[axs.index(ax)], lab))
        F.grid(ax)
    axs[0].legend(loc='lower right', fontsize=7)

    # (e) 中央の行の水面(t = 20 s)と底面
    for rdir, k, ls, cl in CASES:
        s, z = section(rdir, 20.0)
        e5.plot(x, s, color=F.SERIES[k], lw=1.0, ls=ls)
    s, z = section('result_ls_b', 20.0)
    e5.plot(x, z / 10.0, color=F.GROUND_LINE, lw=0.9, ls=(0, (4, 2)), label=T('底面 z/10(NH + 加速度項)', 'bottom z/10 (NH + term)'))
    e5.set_xlim(180, 600)
    e5.set_ylim(-4.2, 4.2)
    e5.set_xlabel('x (m)')
    e5.set_ylabel(T('水面 (m)', 'surface (m)'))
    e5.set_title(T('(e) 中央の行(y = 102.5 m)の水面(t = 20 s)', '(e) Surface along the centre row (y = 102.5 m, t = 20 s)'))
    e5.legend(loc='upper right', fontsize=7)
    F.grid(e5)

    # (f) 斜面下端 P3 の後半: 1 層 NH の遮断周波数の振動と、運動量の拡散の有無
    tcut = 2 * np.pi / np.sqrt(4 * G / HFOOT)
    for rdir, k, ls, cl in CASES[:1] + CASES[2:]:
        t, e = probe(rdir, 3)
        f6.plot(t, e, color=F.SERIES[k], lw=1.0, ls=ls, label=cl.replace('(', '(').split('(')[0].strip())
    if os.path.isdir(path('result_ls_bd')):
        t, e = probe('result_ls_bd', 3)
        f6.plot(t, e, color=F.SERIES[3], lw=1.0, ls=(0, (4, 2)),
                label=T('NH + 加速度項 + 拡散 ν = 0.3 m²/s', 'NH + term + diffusion ν = 0.3 m²/s'))
    f6.legend(loc='upper left', fontsize=7, ncol=2, columnspacing=1.0)
    F.note(f6, 61, -0.95, T('1 層 NH の遮断周期 2π/√(4g/H) = %.1f s(H = 39 m)' % tcut,
                            'cut-off period of 1-layer NH 2π/√(4g/H) = %.1f s (H = 39 m)' % tcut), ha='left', va='bottom', color=F.TEXT)
    f6.set_xlim(60, 120)
    f6.set_ylim(-1.0, 1.5)
    f6.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    f6.set_ylabel(T('水面 (m)', 'surface (m)'))
    f6.set_title(T('(f) P3 の後半(斜面下端に残る振動)', '(f) P3, second half (oscillation left at the foot)'))
    F.grid(f6)
    F.save(fig, 'landslide.webp')

    print(T('| プローブ | 量 | ', '| Probe | Quantity | ') + ' | '.join(c[3] for c in CASES) + ' |')
    for n, lab in PROBES:
        vals = [probe(rdir, n)[1] for rdir, *_ in CASES]
        print('| %s | min (m) | ' % lab + ' | '.join('%.3f' % v.min() for v in vals) + ' |')
        print('| %s | max (m) | ' % lab + ' | '.join('%.3f' % v.max() for v in vals) + ' |')
    if os.path.isdir(path('result_ls_b025')) and os.path.isdir(path('result_ls_n025')):
        print(T('| プローブ | max|Δη| 加速度項あり dt 0.05 vs 0.025 (m) | 同 加速度項なし (m) | 加速度項の効果 max|η_b − η_n| (m) |',
                '| Probe | max|Δη| with the term, dt 0.05 vs 0.025 (m) | same, without the term (m) | effect max|η_b − η_n| (m) |'))
        for n, lab in PROBES:
            tb, eb = probe('result_ls_b', n)
            tb2, eb2 = probe('result_ls_b025', n)
            tn, en = probe('result_ls_n', n)
            tn2, en2 = probe('result_ls_n025', n)
            m = min(len(eb), len(eb2), len(en), len(en2))
            print('| %s | %.4f | %.4f | %.4f |' % (lab, np.abs(eb[:m] - eb2[:m]).max(), np.abs(en[:m] - en2[:m]).max(),
                                                   np.abs(eb[:m] - en[:m]).max()))
    print('P3 half amplitude (m) in windows 20-80 / 60-120 / 100-120 s:')
    for rdir in ('result_ls_b', 'result_ls_n', 'result_ls_h', 'result_ls_bd', 'result_ls_b025'):
        if os.path.isdir(path(rdir)):
            t, e = probe(rdir, 3)
            print('  %-15s %.3f / %.3f / %.3f' % (rdir, amp(t, e, 20, 80), amp(t, e, 60, 120), amp(t, e, 100, 120.01)))
    if os.path.isdir(path('result_ls_bd')):
        t, e = probe('result_ls_b', 3)
        tb, eb = probe('result_ls_bd', 3)
        d = [abs(amp(t, e, a, a + 20) - amp(tb, eb, a, a + 20)) for a in range(0, 120, 20)]
        print('  ls_bd vs ls_b: |difference of the 20-s half amplitudes| max %.3f m (%s)' % (max(d), ', '.join('%.3f' % v for v in d)))
        # 周期: P3 の 60〜120 s の零交差の間隔
        s = (t >= 60) & (t <= 120)
        ee = e[s] - e[s].mean()
        zc = t[s][1:][(ee[:-1] < 0) & (ee[1:] >= 0)]
        if len(zc) > 2:
            print('  P3 period (ls_b, 60-120 s, upward zero crossings): %.2f s; cut-off 2*pi/sqrt(4g/H) = %.2f s' % (np.diff(zc).mean(), tcut))


if __name__ == '__main__':
    main()
