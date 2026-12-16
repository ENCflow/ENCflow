#!/usr/bin/env python3
"""test/sedinflow の図: 区間流入の土砂(inflow_cs / inflow_qs)と固体の台帳。

  python3 Fig.py        → figs/setup.webp(配置)・figs/sedinflow.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

事前に ./Run.sh を実行しておく。Run.sh は構成 1(param.txt、濃度指定)の状態を save_serial/ に複製し、
構成 2(param_qs.txt、流砂量指定)の状態を save/ に書く。結果図は両方の state.dat を読み、
Check_sedinflow.py と同じ固体総量 Σhs + (1 − λ)Σ(z − z0) を流入土砂の総量 C·Q·tt と比べる。
配置図の流入区間・流量・濃度は param.txt から読む。
"""
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

with open(os.path.join(HERE, 'param.txt'), encoding='utf-8') as fp:
    PARAM = [ln.split('!')[0] for ln in fp]


def par(name):
    """param.txt の 'name = 値' を数値で返す(最初の 1 つ)。"""
    for ln in PARAM:
        m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % re.escape(name), ln)
        if m:
            return float(m.group(1))
    raise KeyError(name)


def series(name):
    """param.txt の 'name(1:2,k,1) = t, v' の値 v の並び。"""
    out = []
    for ln in PARAM:
        m = re.match(r'\s*%s\(1:2,\d+,1\)\s*=\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)' % re.escape(name), ln)
        if m:
            out.append(float(m.group(2)))
    return out


NX, NY, DX = int(par('nx')), int(par('ny')), par('lx') / par('nx')
CELLS = [tuple(int(v) for v in m.groups()) for m in
         (re.match(r'\s*inflow_cell\(1:2,\d+,1\)\s*=\s*(\d+)\s*,\s*(\d+)', ln) for ln in PARAM) if m]
Q0, C0, TT = series('inflow_val')[0], series('inflow_cs')[0], par('tt')
PORO = 0.4                                # fluv_porosity の既定(Check_sedinflow.py の PORO と同じ)
J1, J2 = min(c[1] for c in CELLS), max(c[1] for c in CELLS)
NSEG = len(CELLS)


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    f.read(4)
    return p


def read_rle(f, ntot):
    n, nrun = struct.unpack('<2q', read_rec(f))
    runs = struct.unpack('<%dq' % (2 * nrun), read_rec(f))
    raw = read_rec(f)
    packed = struct.unpack('<%dd' % (len(raw) // 8), raw)
    out = np.zeros(n)
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def load_state(savedir):
    with open(os.path.join(HERE, savedir, 'state.dat'), 'rb') as f:
        return {k: read_rle(f, NX * NY).reshape(NY, NX) for k in ['h', 'z', 'hrs', 'hg', 'sd', 'hs']}


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 0.85, 1.05], wspace=0.22)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])

    # (a) 平面: 乾いた平坦な閉領域と流入区間
    F.rect(a, 0, 0, NX * DX, NY * DX, F.GROUND)
    a.plot([0, NX * DX, NX * DX, 0, 0], [0, 0, NY * DX, NY * DX, 0], color=F.WALL, lw=2.4, zorder=4)
    a.plot([0, 0], [(J1 - 1) * DX, J2 * DX], color=F.WATER_LINE, lw=3.0, zorder=5)
    for jj in (J1 - 0.5, (J1 + J2) / 2 - 0.5, J2 - 0.5):
        F.arrow(a, (-16, jj * DX), (-1, jj * DX), color=F.FLOW, lw=1.3)
    F.label(a, -21, 73, T('区間流入\nQ = 5 m³/s', 'segment\ninflow\nQ = 5 m³/s'), ha='left', va='bottom')
    F.rect(a, 0, 30, 25, 40, F.WINDOW, alpha=0.9, zorder=2)
    a.plot([0, 25, 25, 0], [30, 30, 70, 70], color=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=3)
    F.label(a, 28, 50, T('図 2 の地図の範囲\n(x ≤ 25 m、\ny = 30〜70 m)', 'map area of Fig. 2\n(x ≤ 25 m,\ny = 30–70 m)'),
            ha='left', va='center')
    F.label(a, 66, 18, T('平坦・乾いた床\nz = 0、h₀ = 0\nn = 0.03、土層 10 m',
                         'flat, dry bed\nz = 0, h₀ = 0\nn = 0.03, soil 10 m'), ha='center', va='center')
    F.note(a, NX * DX / 2, NY * DX + 2, T('四周は壁(流出なし)', 'walls on all sides (no outflow)'), ha='center',
           va='bottom')
    F.dim(a, (0, -7), (NX * DX, -7), T('101 m(101 セル)', '101 m (101 cells)'))
    a.set_xlim(-22, NX * DX + 4)
    a.set_ylim(-13, NY * DX + 9)
    a.set_aspect('equal')
    a.set_anchor('N')
    a.axis('off')
    a.set_title(T('(a) 平面(101 m × 101 m、Δx = 1 m)', '(a) Plan (101 m × 101 m, Δx = 1 m)'))

    # (b) 流入区間の拡大
    i1, j0, j1 = 5, J1 - 3, J2 + 3
    F.rect(b, 0, j0 - 1, i1, j1 - j0 + 1, F.GROUND)
    for (ci, cj) in CELLS:
        F.rect(b, ci - 1, cj - 1, 1, 1, F.WATER, zorder=1.5)
    F.cellgrid(b, 0, i1, j0 - 1, j1, color='white', lw=0.7)
    b.plot([0, 0], [j0 - 1, J1 - 1], color=F.WALL, lw=2.4, zorder=4)
    b.plot([0, 0], [J2, j1], color=F.WALL, lw=2.4, zorder=4)
    for (ci, cj) in CELLS:
        F.arrow(b, (-1.6, cj - 0.5), (-0.05, cj - 0.5), color=F.FLOW, lw=1.1)
    F.label(b, 1.15, J2 - 0.5, '(1, %d)' % J2, ha='left', va='center')
    F.label(b, 1.15, J1 - 0.5, '(1, %d)' % J1, ha='left', va='center')
    F.label(b, i1 + 0.4, (J1 + J2) / 2 - 0.5,
            T('流入セル %d 個\n単位幅流量\nQ/%d m = %.3f m²/s\n(inflow_dist = 0:\n均等)' % (NSEG, NSEG, Q0 / NSEG),
              '%d inflow cells\nunit discharge\nQ/%d m = %.3f m²/s\n(inflow_dist = 0:\nuniform)' % (NSEG, NSEG, Q0 / NSEG)),
            ha='left', va='center')
    F.note(b, 0.0, j0 - 1.6, T('土砂: 構成 1 は濃度 C = 0.001、\n構成 2 は流砂量 Qs = 0.005 m³/s',
                               'sediment: configuration 1 concentration\nC = 0.001, configuration 2 Qs = 0.005 m³/s'),
           ha='left', va='top')
    b.set_xlim(-2.0, i1 + 6.6)
    b.set_ylim(j0 - 4.6, j1 + 0.8)
    b.set_aspect('equal')
    b.set_anchor('N')
    b.axis('off')
    b.set_title(T('(b) 流入区間(西辺のセル i = 1)', '(b) Inflow segment (cells i = 1)'))

    # (c) 固体の台帳
    c.set_xlim(0, 10)
    c.set_ylim(0, 7.6)
    c.axis('off')
    F.rect(c, 0.0, 4.5, 3.7, 1.8, F.WINDOW, ec=F.TEXT2, lw=0.8)
    F.label(c, 1.85, 5.4, T('流入土砂\nC·Q·tt\n= 0.04 m³', 'inflowing\nsediment C·Q·tt\n= 0.04 m³'), ha='center',
            va='center', bbox=None)
    F.rect(c, 4.5, 4.5, 5.4, 1.8, F.WATER, ec=F.TEXT2, lw=0.8)
    F.label(c, 7.2, 5.4, T('水柱の浮遊砂 Σhs\n(移流で運ぶ)', 'suspended sediment Σhs\n(carried by advection)'),
            ha='center', va='center', bbox=None)
    F.rect(c, 4.5, 1.3, 5.4, 1.8, F.GROUND, ec=F.TEXT2, lw=0.8)
    F.label(c, 7.2, 2.2, T('河床 (1 − λ)Σ(z − z₀)\nλ = 0.4', 'bed (1 − λ)Σ(z − z₀)\nλ = 0.4'), ha='center',
            va='center', bbox=None)
    F.arrow(c, (3.75, 5.4), (4.45, 5.4), color=F.FLOW, lw=1.4)
    F.arrow(c, (6.4, 3.15), (6.4, 4.45), color=F.TEXT2, lw=1.2)
    F.arrow(c, (8.0, 4.45), (8.0, 3.15), color=F.TEXT2, lw=1.2)
    F.note(c, 6.25, 3.8, T('巻き上げ E', 'pickup E'), ha='right', va='center')
    F.note(c, 8.15, 3.8, T('沈降 D', 'settling D'), ha='left', va='center')
    F.note(c, 5.0, 0.2, T('壁で囲まれ流出なし:\nΣhs + (1 − λ)Σ(z − z₀) = C·Q·tt',
                          'closed by walls:\nΣhs + (1 − λ)Σ(z − z₀) = C·Q·tt'), ha='center', va='bottom', fontsize=8.5,
           color=F.TEXT)
    c.set_anchor('N')
    c.set_title(T('(c) 固体の台帳(セル面積 1 m²)', '(c) Solid ledger (cell area 1 m²)'))
    F.save(fig, 'setup.webp')


def result():
    s1 = load_state('save_serial')
    s2 = load_state('save')
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 0.82], hspace=0.42, wspace=0.32)
    ext = [0, NX * DX, 0, NY * DX]
    maps = [(np.where(s1['h'] > 1e-6, s1['h'], np.nan), T('(a) 水深 h (m)', '(a) Depth h (m)'), 'Blues', None),
            (np.where(s1['hs'] > 1e-9, s1['hs'] * 1e3, np.nan), T('(b) 浮遊砂 hs (mm)', '(b) Suspended sediment hs (mm)'),
             'YlOrBr', None),
            (np.where(np.abs(s1['z']) > 0, s1['z'] * 1e3, np.nan), T('(c) 河床変動 z − z₀ (mm)', '(c) Bed change z − z₀ (mm)'),
             'RdBu_r', 14.0)]
    max_ax = []
    for k, (arr, title, cmap, lim) in enumerate(maps):
        ax = fig.add_subplot(gs[0, k])
        max_ax.append(ax)
        kw = dict(vmin=-lim, vmax=lim) if lim else {}
        im = ax.imshow(arr, origin='lower', extent=ext, cmap=cmap, interpolation='nearest', **kw)
        ax.plot([0, 0], [J1 - 1, J2], color=F.FLOW, lw=3.0)
        ax.set_xlim(0, 25)
        ax.set_ylim(30, 70)
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')
        ax.set_title(title)
        fig.colorbar(im, ax=ax, shrink=0.85)
    jz, iz = np.unravel_index(np.argmin(s1['z']), s1['z'].shape)
    ax = max_ax[2]
    ax.plot([iz + 0.5], [jz + 0.5], marker='o', ms=6, mfc='none', mec=F.TEXT, mew=1.0)
    F.note(ax, iz + 2.0, jz + 3.5, T('最大洗掘 %.1f mm\n(%d, %d)' % (-s1['z'].min() * 1e3, iz + 1, jz + 1),
                                     'max scour %.1f mm\n(%d, %d)' % (-s1['z'].min() * 1e3, iz + 1, jz + 1)),
           ha='left', va='bottom', color=F.TEXT)

    # (d) 固体の台帳の内訳(構成 1・2)
    d = fig.add_subplot(gs[1, 0:2])
    exp = C0 * Q0 * TT
    rows = []
    for lab, s in ((T('構成 1(濃度)', 'config. 1 (concentration)'), s1), (T('構成 2(流砂量)', 'config. 2 (Qs)'), s2)):
        shs = sum(s['hs'].ravel().tolist())          # Check_sedinflow.py と同じ逐次の和
        sbed = (1 - PORO) * sum(s['z'].ravel().tolist())
        rows.append((lab, shs, sbed, shs + sbed))
    names = [T('浮遊砂 Σhs', 'suspended Σhs'), T('河床 (1 − λ)Σ(z − z₀)', 'bed (1 − λ)Σ(z − z₀)'),
             T('固体総量', 'total solids'), T('流入 C·Q·tt', 'inflow C·Q·tt')]
    xs = np.arange(len(names))
    for k, (lab, shs, sbed, tot) in enumerate(rows):
        d.bar(xs[:3] + (k - 0.5) * 0.36, [shs, sbed, tot], width=0.34, color=F.SERIES[k], label=lab)
    d.bar([xs[3]], [exp], width=0.5, color='white', ec=F.THEORY, lw=1.0, label=T('期待値', 'expected'))
    for xv, v in zip(xs, [rows[0][1], rows[0][2], rows[0][3], exp]):
        F.note(d, xv, v + (0.02 if v >= 0 else -0.02), '%.4f' % v, ha='center', va='bottom' if v >= 0 else 'top',
               color=F.TEXT)
    d.axhline(0, color=F.TEXT2, lw=0.7)
    d.set_xticks(xs)
    d.set_xticklabels(names)
    d.set_ylim(-0.55, 0.6)
    d.set_ylabel(T('固体の体積 (m³)', 'solid volume (m³)'))
    d.legend(loc='upper right', ncol=3)
    F.grid(d, axis='y')
    d.set_title(T('(d) 固体の台帳(t = 8 s)', '(d) Solid ledger (t = 8 s)'))

    # (e) 閉合の誤差と判定の許容
    e = fig.add_subplot(gs[1, 2])
    F.band(e, 1e-20, 1e-9, label=T('判定の許容 < 1e-9 m³', 'tolerance < 1e-9 m³'))
    errs = [abs(r[3] - exp) for r in rows]
    eh = abs(sum(s1['h'].ravel().tolist()) - Q0 * TT)
    for k, er in enumerate(errs):
        e.plot([k], [er], 'o', ms=7, color=F.SERIES[k], mec='white', mew=0.6)
        F.note(e, k, er * 4, '%.1e' % er, ha='center', va='bottom', color=F.TEXT)
    e.plot([2], [eh], 's', ms=6, mfc='white', mec=F.TEXT2, mew=1.0)
    F.note(e, 2, eh * 4, '%.1e' % eh, ha='center', va='bottom', color=F.TEXT)
    e.set_yscale('log')
    e.set_ylim(1e-19, 1e-6)
    e.set_xlim(-0.5, 2.5)
    e.set_xticks([0, 1, 2])
    e.set_xticklabels([T('構成 1\n固体', 'config. 1\nsolids'), T('構成 2\n固体', 'config. 2\nsolids'),
                       T('参考: 水\nΣh − Q·tt', 'reference:\nΣh − Q·tt')])
    e.set_ylabel(T('台帳の差の絶対値 (m³)', 'absolute ledger difference (m³)'))
    e.legend(loc='upper left')
    F.grid(e, axis='y')
    e.set_title(T('(e) 台帳の閉合(水は判定しない)', '(e) Ledger closure (water not judged)'))
    F.save(fig, 'sedinflow.webp')
    print('sum h %.6f (Q tt = %g)  solids %.15f / %.15f (C Q tt = %g)  max |state 1 - state 2| = %g'
          % (s1['h'].sum(), Q0 * TT, rows[0][3], rows[1][3], exp,
             max(np.abs(s1[k] - s2[k]).max() for k in s1)))


if __name__ == '__main__':
    setup()
    result()
