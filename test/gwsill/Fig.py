#!/usr/bin/env python3
"""test/gwsill の図: 止水壁の内陸側に残った塩水(敷居の規則の有無)。

  python3 Fig.py        → figs/gwsill.png(日本語)
  python3 Fig.py en     → en/figs/gwsill.png(英語)

Run.sh の結果(result_sill・result_nosill)の最後の出力を読む。検定と同じ定数(Check_gwsill.py)。
"""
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
import Check_gwsill as C  # noqa: E402

C_FRESH, C_SALT, C_WALL, C_LINE = '#9ecae1', '#1f4e9c', '0.35', '0.15'


def section(res):
    k = C.frames(res)[-1][0]
    eta, zeta, hgs, salt = C.state(res, k)
    rows = list(range(C.NSEA, C.NY))
    x = np.array([(j - C.NSEA + 1) * C.DX for j in rows])     # 海のセルの中心からの距離
    base = np.array([C.CREST if j == C.JWALL else C.BASE for j in rows])
    eta = np.array([eta[j] if j != C.JWALL else C.CREST + (eta[j] - C.BASE) for j in rows])
    zeta = np.array([zeta[j] if j != C.JWALL else C.CREST + (zeta[j] - C.BASE) for j in rows])
    return x, base, eta, zeta


def panel(ax, res, title):
    x, base, eta, zeta = section(res)
    edges = np.concatenate([[x[0] - C.DX / 2], x + C.DX / 2])
    for i in range(len(x)):
        x0, x1 = edges[i], edges[i + 1]
        ax.fill_between([x0, x1], [base[i]] * 2, [zeta[i]] * 2, color=C_SALT, lw=0, step=None)
        ax.fill_between([x0, x1], [zeta[i]] * 2, [eta[i]] * 2, color=C_FRESH, lw=0)
        if base[i] > C.BASE:
            ax.fill_between([x0, x1], [C.BASE] * 2, [base[i]] * 2, color=C_WALL, lw=0)
    ax.axhline(C.CREST, color=C_LINE, lw=0.8, ls='--')
    ax.text(edges[0] + 4, C.CREST + 0.15, T('天端 −1.0 m', 'crest −1.0 m'), fontsize=8.5, color=C_LINE)
    ax.axhline(0.0, color='0.6', lw=0.6, ls=':')
    ax.set_xlim(edges[0], edges[-1])
    ax.set_ylim(-6.0, 1.0)
    ax.set_xlabel(T('海からの距離 (m)', 'distance from the sea (m)'))
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(title, loc='left', fontsize=10)
    ax.grid(alpha=0.25)


def main():
    out = os.path.join('en', 'figs') if EN else 'figs'
    os.makedirs(out, exist_ok=True)
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.8), sharey=True)
    panel(axs[0], 'result_sill', T('(a) f_salt_sill = 1(1.5 年後)', '(a) f_salt_sill = 1 (after 1.5 years)'))
    panel(axs[1], 'result_nosill', T('(b) f_salt_sill = 0(既定。1.5 年後)', '(b) f_salt_sill = 0 (default; after 1.5 years)'))
    axs[1].set_ylabel('')
    handles = [plt.Rectangle((0, 0), 1, 1, color=C_FRESH), plt.Rectangle((0, 0), 1, 1, color=C_SALT),
               plt.Rectangle((0, 0), 1, 1, color=C_WALL)]
    fig.legend(handles, [T('淡水', 'fresh water'), T('塩水', 'salt water'), T('止水壁(帯水層の底を天端まで上げたセル)',
                                                                           'cutoff wall (aquifer base raised to the crest)')],
               loc='lower center', ncol=3, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    path = os.path.join(out, 'gwsill.png')
    fig.savefig(path, dpi=130)
    print(f'Fig.py: wrote {path}')


if __name__ == '__main__':
    main()
