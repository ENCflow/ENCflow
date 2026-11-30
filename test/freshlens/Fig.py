#!/usr/bin/env python3
"""test/freshlens の図: 計算の淡水レンズと Dupuit–Ghyben–Herzberg の解。

  python3 Fig.py        → figs/freshlens.png(日本語)
  python3 Fig.py en     → en/figs/freshlens.png(英語)

Run.sh の結果(result_circle・result_ellipse)を読む。検定と同じ定数・読み方(Check_freshlens.py)。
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
import Check_freshlens as C  # noqa: E402

C_FRESH, C_SALT, C_LINE, C_MODEL = '#9ecae1', '#1f4e9c', '0.15', '#c0392b'


def load(case):
    A, B, nx, ny, rmmh, frame, dx = C.CASES[case]
    res = f'result_{case}'
    hg = np.fromfile(os.path.join(res, f'Hg{frame:04d}.bil'), dtype='<f4').astype(float).reshape(ny, nx)
    hgs = np.fromfile(os.path.join(res, f'Hgs{frame:04d}.bil'), dtype='<f4').astype(float).reshape(ny, nx)
    sw = np.loadtxt(os.path.join('data_freshlens', f'sw_{case}.txt'))
    eta = C.BASE + hg / C.SY
    zeta = C.BASE + hgs / C.SY
    land = sw == 0
    ic, jc = nx // 2, ny // 2
    x = (np.arange(nx) - ic) * dx
    y = (np.arange(ny) - jc) * dx
    R = rmmh / 3.6e6
    Cc = R / (2.0 * C.K * (1.0 / A ** 2 + 1.0 / B ** 2))
    return dict(A=A, B=B, eta=eta, zeta=zeta, land=land, x=x, y=y, ic=ic, jc=jc, C=Cc)


def exact(phi):
    d = C.H - C.BASE
    phit = (1.0 + C.GAM) * C.GAM * d * d / 2.0
    phi = np.maximum(phi, 0.0)
    eta = np.where(phi <= phit, C.H + np.sqrt(2.0 * C.GAM * phi / (1.0 + C.GAM)),
                   C.BASE + np.sqrt(2.0 * phi + (1.0 + C.GAM) * d * d))
    zeta = np.where(phi <= phit, C.H - (eta - C.H) / C.GAM, C.BASE)
    return eta, zeta


def section(ax, d, axis, title):
    if axis == 'x':
        s = d['x']; eta = d['eta'][d['jc'], :]; zeta = d['zeta'][d['jc'], :]; land = d['land'][d['jc'], :]; a = d['A']
    else:
        s = d['y']; eta = d['eta'][:, d['ic']]; zeta = d['zeta'][:, d['ic']]; land = d['land'][:, d['ic']]; a = d['B']
    ss = np.linspace(-a, a, 401)
    ee, zz = exact(d['C'] * (1.0 - (ss / a) ** 2))
    ax.fill_between(ss, zz, ee, color=C_FRESH, alpha=0.7, lw=0, label=T('淡水(厳密解)', 'fresh water (exact)'))
    ax.fill_between(ss, C.BASE, zz, color=C_SALT, alpha=0.35, lw=0, label=T('塩水(厳密解)', 'salt water (exact)'))
    ax.plot(s[land], eta[land], 'o', color=C_MODEL, ms=3.5, label=T('計算の水位 η', 'computed water table η'))
    ax.plot(s[land], zeta[land], 's', color=C_MODEL, mfc='none', ms=3.5, label=T('計算の界面 ζ', 'computed interface ζ'))
    ax.axhline(C.H, color='0.5', lw=0.8, ls='--')
    ax.set_xlim(-a - 0.15, a + 0.15)
    ax.set_ylim(C.BASE - 0.02, 1.0)
    ax.set_title(title, fontsize=9)
    ax.set_xlabel(T('中心からの距離 (m)', 'distance from the centre (m)'))
    ax.grid(alpha=0.3)


def main():
    out = os.path.join('en', 'figs') if EN else 'figs'
    os.makedirs(out, exist_ok=True)
    ci = load('circle')
    el = load('ellipse')
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.2))
    # (a) 円の島: Φ と r²
    eta, zeta, land = ci['eta'], ci['zeta'], ci['land']
    X, Y = np.meshgrid(ci['x'], ci['y'])
    r2 = (X / ci['A']) ** 2 + (Y / ci['B']) ** 2
    phi = np.array([[C.potential(e, z)[0] for e, z in zip(er, zr)] for er, zr in zip(eta, zeta)])
    axs[0].plot(r2[land], phi[land] / ci['C'], 'o', color=C_MODEL, ms=3, alpha=0.7, label=T('計算(陸の全セル)', 'computed (all land cells)'))
    rr = np.linspace(0, 1, 50)
    axs[0].plot(rr, 1 - rr, color=C_LINE, lw=1.5, label=T('厳密解 Φ = C(1 − r²/a²)', 'exact Φ = C(1 − r²/a²)'))
    axs[0].set_xlabel(T('(r / a)²', '(r / a)²'))
    axs[0].set_ylabel(T('放流ポテンシャル Φ / C', 'discharge potential Φ / C'))
    axs[0].set_title(T('構成 1: 円の島(界面が底に届かない)', 'Case 1: circular island (interface above the base)'), fontsize=9)
    axs[0].grid(alpha=0.3); axs[0].legend(fontsize=8)
    section(axs[1], ci, 'x', T('構成 1: 東西の断面', 'Case 1: east-west section'))
    axs[1].set_ylabel(T('標高 (m)', 'elevation (m)'))
    section(axs[2], el, 'y', T('構成 2: 楕円の島の南北の断面(界面が底に接する)', 'Case 2: north-south section of the ellipse (interface on the base)'))
    h, l = axs[1].get_legend_handles_labels()
    axs[1].legend(h, l, fontsize=7, loc='lower center')
    fig.tight_layout()
    fn = os.path.join(out, 'freshlens.png')
    fig.savefig(fn, dpi=110)
    print('saved', fn)


if __name__ == '__main__':
    main()
