#!/usr/bin/env python3
"""test/gwbank の図: 洪水による河岸貯留の計算と解析解。

  python3 Fig.py        → figs/gwbank.png(日本語)
  python3 Fig.py en     → en/figs/gwbank.png(英語)

Run.sh の結果(result_open・result_leak)を読む。検定と同じ定数・読み方・解(Check_gwbank.py)。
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Check_gwbank as C  # noqa: E402

C_OPEN = '#257de0'      # 河床の抵抗なし
C_LEAK = '#f47230'      # 半透水性の河岸
C_THEORY = '0.15'       # 解析解
C_REF = '0.55'          # 参考の線
CASES = (('open', None, C_OPEN), ('leak', C.A_LEAK, C_LEAK))


def series(case, a):
    res = f'result_{case}'
    t, vn, va, vt, cols = [], [], [], [], {}
    p0 = os.path.join(res, 'Hg0000.bil')
    base = C.read_column(p0) if os.path.exists(p0) else [C.HG0] * C.NY
    for k, tt in C.read_times(res):
        p = os.path.join(res, 'Hg%04d.bil' % k)
        if not os.path.exists(p):
            continue
        col = C.read_column(p)
        e, tot = C.storage_edge(a, tt)
        t.append(tt)
        vn.append(sum(c - b for c, b in zip(col[1:], base[1:])) * C.DY)
        va.append(e)
        vt.append(tot)
        cols[round(tt)] = [c - b for c, b in zip(col, base)]
    return np.array(t), np.array(vn), np.array(va), np.array(vt), cols


def main():
    out = os.path.join('en', 'figs') if EN else 'figs'
    os.makedirs(out, exist_ok=True)
    fig, axs = plt.subplots(2, 2, figsize=(10.5, 7.6))
    lab = {'open': T('河床の抵抗なし(Cooper & Rorabaugh)', 'no bed resistance (Cooper & Rorabaugh)'),
           'leak': T('半透水性の河岸 a = 20 m(Hall & Moench)', 'semipervious bank a = 20 m (Hall & Moench)')}
    data = {case: series(case, a) for case, a, _ in CASES}

    # (a) 河岸貯留の時間変化と洪水波
    ax = axs[0, 0]
    tt = np.linspace(0.0, 5.0 * C.TAU, 1201)
    stage = np.where(tt <= C.TAU, 0.5 * C.H0 * (1.0 - np.cos(2.0 * math.pi * tt / C.TAU)), 0.0)
    ax2 = ax.twinx()
    ax2.plot(tt / 3600.0, stage, '--', color=C_REF, lw=1.0)
    ax2.set_ylabel(T('河道の水位の上昇 (m)(破線)', 'river stage rise (m) (dashed)'), color=C_REF)
    ax2.set_ylim(0.0, 1.6)
    ax2.tick_params(axis='y', colors=C_REF)
    for case, a, col in CASES:
        t, vn, va, vt, _ = data[case]
        ax.plot(t / 3600.0, va, '-', color=C_THEORY, lw=1.1)
        ax.plot(t[::2] / 3600.0, vn[::2], 'o', ms=3.0, color=col, label=lab[case])
    ax.plot([], [], '-', color=C_THEORY, lw=1.1, label=T('解析解', 'solution'))
    ax.set_xlabel(T('時刻 (h)', 'time (h)'))
    ax.set_ylabel(T('河岸貯留 (m³/河道 1 m)', 'bank storage (m³ per m of river)'))
    ax.set_xlim(0.0, 120.0)
    ax.set_ylim(0.0, 10.0)
    ax.legend(fontsize=8, loc='upper right')
    ax.set_title(T('(a) 1 日の洪水波による河岸貯留', '(a) bank storage from a one-day flood wave'), fontsize=10)

    # (b) 解とのずれ(河道のセルの縁から外で比べる)と、河道のセルの中心から積分した解とのずれ
    ax = axs[0, 1]
    for case, a, col in CASES:
        t, vn, va, vt, _ = data[case]
        vmax = va.max()
        ax.plot(t / 3600.0, 100.0 * (vn - va) / vmax, '-', color=col, lw=1.4, label=lab[case])
        ax.plot(t / 3600.0, 100.0 * (vn - vt) / vmax, ':', color=col, lw=1.2)
    ax.plot([], [], ':', color=C_REF, lw=1.2,
            label=T('解を河道のセルの中心から積分した場合', 'solution integrated from the river-cell centre'))
    for s in (-1.0, 1.0):
        ax.axhline(s * 100.0 * C.TOL_V, color=C_REF, lw=0.8, ls='--')
    ax.axhline(0.0, color=C_REF, lw=0.6)
    ax.set_xlabel(T('時刻 (h)', 'time (h)'))
    ax.set_ylabel(T('(計算 − 解) / 解の最大値 (%)', '(model − solution) / solution maximum (%)'))
    ax.set_xlim(0.0, 120.0)
    ax.set_ylim(-3.5, 1.5)
    ax.legend(fontsize=8, loc='lower right')
    ax.set_title(T('(b) 河岸貯留のずれ(破線 = 許容 1 %)', '(b) storage error (dashed = 1 % tolerance)'), fontsize=10)

    # (c)(d) 地下水位の上昇の分布
    times = (21600.0, 43200.0, 86400.0, 172800.0, 432000.0)
    shade_sets = {'open': ('#0b3d91', '#2f6fd0', '#6aa5e8', '#a7c9f0', '#d3e3f7'),
                  'leak': ('#8a3300', '#d4580f', '#f48a4a', '#f8b98f', '#fbdcc6')}
    xs = np.linspace(0.0, 400.0, 161)
    for ax, (case, a, col), tag in ((axs[1, 0], CASES[0], '(c)'), (axs[1, 1], CASES[1], '(d)')):
        _, _, _, _, cols = data[case]
        shades = shade_sets[case]
        for tm, sh in zip(times, shades):
            he = [C.duhamel(C.step_head(x, a), tm) for x in xs]
            ax.plot(xs, he, '-', color=C_THEORY, lw=1.0)
            colv = cols[round(tm)]
            xm = np.array([j * C.DY for j in range(1, 81)])
            hm = np.array([colv[j] / C.SY for j in range(1, 81)])
            ax.plot(xm[::2], hm[::2], 'o', ms=3.0, color=sh, mec=col, mew=0.6,
                    label=T(f'{tm / 3600:.0f} 時間', f'{tm / 3600:.0f} h'))
        ax.plot([], [], '-', color=C_THEORY, lw=1.0, label=T('解析解', 'solution'))
        ax.set_xlabel(T('河道のセルの中心からの距離 x (m)', 'distance from the river-cell centre x (m)'))
        ax.set_ylabel(T('地下水位の上昇 (m)', 'water-table rise (m)'))
        ax.set_xlim(0.0, 400.0)
        ax.set_ylim(0.0, 0.5)
        ax.legend(fontsize=8, loc='upper right')
        ax.set_title(f'{tag} ' + lab[case], fontsize=10)

    fig.tight_layout()
    path = os.path.join(out, 'gwbank.png')
    fig.savefig(path, dpi=110)
    print(f'Fig: wrote {path}')


if __name__ == '__main__':
    main()
