#!/usr/bin/env python3
"""test/fluvial の図: 閉じた箱で水の山を崩し、掃流砂と Exner 式で河床を動かす検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/fluvial.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param*.txt の値と、初期の水の山(src/user_initial.f90 の initial_wave_hump の定数)と、
初期水深の出力 result/H0000.txt から描く。結果図は ./Run.sh の結果を読む: 終了時の z・sd・h
(save*/state.dat。倍精度)と、判定のしきい値(Check_fluvial.py の定数)。判定の値は
Check_fluvial.py と同じ順で足し合わせるので、画面の表示と同じ値になる。
"""
import ast
import os
import re
import struct
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402


def pyconst(fn):
    """Check_*.py の先頭の定数(リテラルの代入)を読む(スクリプトは実行しない)。"""
    out = {}
    for node in ast.parse(open(os.path.join(HERE, fn), encoding='utf-8').read()).body:
        if not isinstance(node, ast.Assign):
            continue
        try:
            val = ast.literal_eval(node.value)
        except (ValueError, SyntaxError):
            continue
        for t in node.targets:
            if isinstance(t, ast.Name):
                out[t.id] = val
            elif isinstance(t, ast.Tuple) and isinstance(val, tuple):
                for e, v in zip(t.elts, val):
                    out[e.id] = v
    return out


def nml(fn, key, default=None):
    """param*.txt の `key = 値` を読む(! 以降は注釈)。"""
    for line in open(os.path.join(HERE, fn), encoding='utf-8'):
        m = re.match(r'\s*%s\s*=\s*(.+)' % re.escape(key), line.split('!')[0])
        if m:
            return m.group(1).strip().strip('\'"')
    return default


def hump_const():
    """初期の水の山の定数 ll(直径)・hh(半振幅)を src/user_initial.f90 から読む。"""
    src = open(os.path.join(HERE, '..', '..', 'src', 'user_initial.f90'), encoding='utf-8').read()
    body = src[src.index('subroutine initial_wave_hump'):]
    m = re.search(r'real,\s*parameter\s*::\s*ll\s*=\s*([0-9.]+)\s*,\s*hh\s*=\s*([0-9.]+)', body)
    return float(m.group(1)), float(m.group(2))


CK = pyconst('Check_fluvial.py')
Z0, SD0 = CK['Z0'], CK['SD0']
TOL_SUM, TOL_SD, MIN_ACT = CK['TOL_SUM'], CK['TOL_SD'], CK['MIN_ACT']
NX, NY = int(nml('param.txt', 'nx')), int(nml('param.txt', 'ny'))
LX = float(nml('param.txt', 'lx'))
DX = LX / NX
H0 = float(nml('param.txt', 'h0'))
DT, TT = float(nml('param.txt', 'dt')), float(nml('param.txt', 'tt'))
RN = float(nml('param.txt', 'rn0'))
D50 = float(nml('param.txt', 'fluv_d50'))
TAUC = float(nml('param.txt', 'fluv_tausc'))
POR = float(nml('param.txt', 'fluv_porosity'))
SG = float(nml('param.txt', 'fluv_sgrav'))
DZMAX = float(nml('param.txt', 'fluv_dzmax'))
CD = float(nml('param_creep.txt', 'creep_d'))
HC = float(nml('param_creep_hs.txt', 'creep_hstar'))
AVAIL = 1.0 - np.exp(-SD0 / HC)                 # 深さ依存クリープの初期の利用可能率
LL, HH = hump_const()
RH = LL / 2.0                                    # 水の山の半径
XC = LX / 2.0                                    # 水の山の中心(箱の中心)
XS = (np.arange(NX) + 0.5) * DX                  # セル中心
JC = NY // 2                                     # 中央の行(0 始まり)
CONF = (('save', 'param.txt'), ('save_creep', 'param_creep.txt'), ('save_creep_hs', 'param_creep_hs.txt'))
NAME = {'save': T('掃流砂だけ', 'bed load only'),
        'save_creep': T('+ クリープ', '+ creep'),
        'save_creep_hs': T('+ 深さ依存クリープ', '+ depth-dependent creep')}


def _rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    f.read(4)
    return p


def _rle(f):
    n, nrun = struct.unpack('<2q', _rec(f))
    runs = struct.unpack('<%dq' % (2 * nrun), _rec(f))
    raw = _rec(f)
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


def state(dsave):
    """save*/state.dat の h・z・sd(書き並びは h, z, hrs, hg, sd。Check_fluvial.py と同じ)。"""
    with open(os.path.join(HERE, dsave, 'state.dat'), 'rb') as f:
        a = [_rle(f) for _ in range(5)]
    return a[0].reshape(NY, NX), a[1].reshape(NY, NX), a[4].reshape(NY, NX)


def judged(dsave):
    """Check_fluvial.py の (1)〜(3) の値(同じ順で足し合わせる)。"""
    h, z, sd = state(dsave)
    zl = z.ravel().tolist()
    s = sum(zi - Z0 for zi in zl)
    ident = max(abs((a - SD0) - (b - Z0)) for a, b in zip(sd.ravel().tolist(), zl))
    act = max(abs(zi - Z0) for zi in zl)
    return s, ident, act


def eta0():
    """初期の水位(result/H0000.txt。z0 = 0 なので水深 = 水位)。"""
    return np.loadtxt(os.path.join(HERE, 'result', 'H0000.txt')).reshape(NY, NX)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.55], hspace=0.28)
    gt = gs[0].subgridspec(1, 2, width_ratios=[0.8, 1.45], wspace=0.14)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    c = fig.add_subplot(gs[1])

    # (a) 平面: 初期の水位、水の山の範囲、中央の行、四周の壁
    e0 = eta0()
    cmap = F.matplotlib.colors.LinearSegmentedColormap.from_list('w', [F.WATER, F.WATER_LINE])
    a.imshow(e0, origin='upper', extent=[0, LX, 0, LX], cmap=cmap, vmin=H0, vmax=H0 + 2 * HH,
             interpolation='nearest', zorder=0)
    a.add_patch(F.matplotlib.patches.Rectangle((0, 0), LX, LX, fill=False, ec=F.WALL, lw=2.4, zorder=4))
    th = np.linspace(0, 2 * np.pi, 200)
    a.plot(XC + RH * np.cos(th), XC + RH * np.sin(th), color=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=2)
    yrow = LX - (JC + 0.5) * DX
    a.plot([0, LX], [yrow, yrow], color=F.TEXT, lw=0.8, ls=(0, (5, 2)), zorder=3)
    F.label(a, 4, yrow + 2.5, T('中央の行(b)', 'central row (b)'), ha='left', va='bottom')
    F.label(a, XC, XC - RH - 2, T('水の山 r < %g m' % RH, 'water mound r < %g m' % RH),
            ha='center', va='top')
    F.dim(a, (0, -7), (LX, -7), T('%g m(%d セル、Δx = %g m)' % (LX, NX, DX), '%g m (%d cells, Δx = %g m)' % (LX, NX, DX)))
    F.note(a, LX / 2, LX + 3, T('四周は壁。平坦な河床 z = %g m' % Z0, 'walls on all four sides; flat bed z = %g m' % Z0),
           ha='center', va='bottom')
    a.set_xlim(-4, LX + 4)
    a.set_ylim(-13, LX + 10)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(色は初期の水位)', '(a) Plan (colour: initial water level)'))

    # (b) 中央の行の断面: 初期の水位と河床・土層
    zmin = -0.7
    F.section(b, XS, np.full(NX, Z0), e0[JC], zmin=zmin, cells=False)
    for xw in (0.0, LX):
        b.plot([xw, xw], [zmin, H0 + 2 * HH + 0.15], color=F.WALL, lw=2.4, zorder=5)
    F.dim(b, (88, Z0), (88, H0), 'h₀ = %g m' % H0, offset=(0, 0))
    F.dim(b, (XC, H0), (XC, H0 + 2 * HH), T('+%g m' % (2 * HH), '+%g m' % (2 * HH)), offset=(-6, 0.05))
    F.dim(b, (XC, H0 - 0.14), (XC + RH, H0 - 0.14), 'r = %g m' % RH)
    F.label(b, 8, -0.38, T('土層 sd₀ = %g m(図の下へ続く)' % SD0, 'soil layer sd₀ = %g m (continues below)' % SD0),
            ha='left', va='center')
    F.label(b, 8, H0 + 0.25, T('静水', 'still water'), ha='left', va='center')
    F.note(b, XC, H0 + 2 * HH + 0.1,
           T('η = h₀ + %g (1 + cos 2πr/%g)(r < %g m)' % (HH, LL, RH),
             'η = h₀ + %g (1 + cos 2πr/%g) (r < %g m)' % (HH, LL, RH)),
           ha='center', va='bottom')
    b.set_xlim(-3, LX + 3)
    b.set_ylim(zmin, H0 + 2 * HH + 0.35)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'elevation (m)'))
    b.set_title(T('(b) 中央の行の断面(t = 0)', '(b) Section along the central row (t = 0)'))
    F.grid(b, axis='y')

    # (c) 構成の一覧
    c.axis('off')
    c.set_xlim(0, 1)
    c.set_ylim(0, 1)
    c.set_title(T('(c) 構成', '(c) Configurations'))
    cols = [0.0, 0.2, 0.39, 0.88]
    head = [T('構成', 'case'), T('ファイル', 'file'), T('地形の過程', 'landform processes'), T('判定の項目', 'criteria')]
    rows = [
        (NAME['save'], 'param.txt', T('掃流砂(Exner 式)', 'bed load (Exner equation)'), '1, 2, 3'),
        (NAME['save_creep'], 'param_creep.txt',
         T('掃流砂 + クリープ D = %g m²/s(z だけ動かす)' % CD, 'bed load + creep D = %g m²/s (moves z only)' % CD), '1, 3'),
        (NAME['save_creep_hs'], 'param_creep_hs.txt',
         T('掃流砂 + 深さ依存クリープ H_c = %g m(利用可能率 %.2f)' % (HC, AVAIL),
           'bed load + depth-dependent creep H_c = %g m (availability %.2f)' % (HC, AVAIL)), '1, 2, 3'),
    ]
    y = 0.86
    for x, s in zip(cols, head):
        c.text(x, y, s, fontsize=8.5, color=F.TEXT2, va='center')
    c.plot([0, 1], [y - 0.07, y - 0.07], color=F.TEXT2, lw=0.6)
    for r in rows:
        y -= 0.17
        for x, s in zip(cols, r):
            c.text(x, y, s, fontsize=8.5, color=F.TEXT, va='center')
    F.note(c, 0, y - 0.2,
           T('共通: 芦田・道上の式(d50 = %g mm、τ*c = %g、λ = %g、s = %g)、n = %g、fluv_dzmax = %g m。\n'
             'Δt = %g s で %g s(毎ステップの地形更新、morfac 1)。' % (D50 * 1e3, TAUC, POR, SG, RN, DZMAX, DT, TT),
             'Common: Ashida–Michiue formula (d50 = %g mm, τ*c = %g, λ = %g, s = %g), n = %g, fluv_dzmax = %g m.\n'
             'Δt = %g s for %g s (landform update every step, morfac 1).' % (D50 * 1e3, TAUC, POR, SG, RN, DZMAX, DT, TT)),
           ha='left', va='top', fontsize=8)
    F.save(fig, 'setup.webp')


def result():
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.95], hspace=0.36)
    gt = gs[0].subgridspec(1, 3, width_ratios=[0.86, 1.0, 1.0], wspace=0.5)
    gb = gs[1].subgridspec(1, 2, width_ratios=[1.0, 1.3], wspace=0.26)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    c = fig.add_subplot(gt[2])
    d = fig.add_subplot(gb[0])
    e = fig.add_subplot(gb[1])

    h, z, sd = state('save')
    dz = (z - Z0) * 1e3
    # (a) 河床の変化の平面
    lim = 2.0
    im = a.imshow(dz, origin='upper', extent=[0, LX, 0, LX], cmap='BrBG', vmin=-lim, vmax=lim,
                  interpolation='nearest')
    th = np.linspace(0, 2 * np.pi, 200)
    a.plot(XC + RH * np.cos(th), XC + RH * np.sin(th), color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    cb = fig.colorbar(im, ax=a, shrink=0.78, pad=0.08)
    cb.set_label('z − z₀ (mm)')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 河床の変化(t = %g s)' % TT, '(a) Bed change at %g s' % TT))

    # (b) 中央の行の z と sd の変化(共動更新)
    b.axhline(0, color=F.TEXT2, lw=0.6, zorder=1)
    b.plot(XS, dz[JC], color=F.SERIES[0], lw=1.6, label='z − z₀', zorder=3)
    b.plot(XS, (sd[JC] - SD0) * 1e3, color=F.SERIES[1], lw=1.0, ls=(0, (4, 2)), label='sd − sd₀', zorder=4)
    i0 = int(np.argmin(dz[JC]))
    F.note(b, XC, dz[JC, i0] - 0.08, T('洗掘 %.3f mm' % -dz[JC, i0], 'scour %.3f mm' % -dz[JC, i0]),
           ha='center', va='top')
    k1 = int(np.argmax(dz[JC]))
    F.note(b, XS[k1] + 3, dz[JC, k1] + 0.05, T('堆積 %.3f mm' % dz[JC, k1], 'deposition %.3f mm' % dz[JC, k1]),
           ha='left', va='bottom')
    b.set_xlim(0, LX)
    b.set_ylim(-2.3, 0.9)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('変化 (mm)', 'change (mm)'))
    b.set_title(T('(b) 中央の行の河床と土層の変化', '(b) Bed and soil change, central row'))
    b.legend(loc='upper left', fontsize=7.5)
    F.grid(b, axis='y')

    # (c) 中央の行の水位
    e0 = eta0()
    c.plot(XS, e0[JC], color=F.SERIES[0], lw=1.2, label='t = 0')
    c.plot(XS, h[JC] + z[JC], color=F.SERIES[1], lw=1.4, label='t = %g s' % TT)
    c.set_xlim(0, LX)
    c.set_ylim(0.2, H0 + 2 * HH + 0.1)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('水位 (m)', 'water level (m)'))
    c.set_title(T('(c) 中央の行の水位', '(c) Water level, central row'))
    c.legend(loc='upper right', fontsize=7.5)
    F.grid(c, axis='y')

    # (d) 判定の値
    vals = {k: judged(k) for k, _ in CONF}
    floor = 1e-20
    groups = [(T('(1) 体積\n|Σ(z − z₀)|', '(1) volume\n|Σ(z − z₀)|'), 0, floor, TOL_SUM, 'm·cell'),
              (T('(2) 共動更新\nmax|Δsd − Δz|', '(2) co-update\nmax|Δsd − Δz|'), 1, floor, TOL_SD, 'm'),
              (T('(3) 活性\nmax|z − z₀|', '(3) activity\nmax|z − z₀|'), 2, MIN_ACT, 1.0, 'm')]
    for g, (gname, idx, lo, hi, unit) in enumerate(groups):
        F.rect(d, g - 0.4, lo, 0.8, hi - lo, F.BAND, zorder=0)
        lim_y = hi if idx < 2 else lo
        d.plot([g - 0.4, g + 0.4], [lim_y, lim_y], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2)
        for k, (key, _) in enumerate(CONF):
            x = g + (k - 1) * 0.24
            v = abs(vals[key][idx])
            if idx == 1 and key == 'save_creep':
                F.note(d, x, 3e-17, T('対象外', 'n/a'), ha='center', va='bottom', fontsize=7, rotation=90)
                continue
            d.plot(x, v, 'o', ms=6, color=F.SERIES[k], mec='white', mew=0.6, zorder=4,
                   label=NAME[key] if g == 0 else None)
            if idx == 1:
                F.note(d, x, v * 0.4, '%.3e' % v, ha='center', va='top', fontsize=6.5, rotation=90)
            else:
                F.note(d, x, v * 2.5, '%.3e' % v, ha='center', va='bottom', fontsize=6.5, rotation=90)
    d.set_yscale('log')
    d.set_ylim(1e-19, 1e4)
    d.set_xlim(-0.6, 2.6)
    d.set_xticks(range(3))
    d.set_xticklabels([g[0] for g in groups], fontsize=8)
    d.set_ylabel(T('判定の値 (m・m·cell)', 'judged value (m, m·cell)'))
    d.set_title(T('(d) 判定の値(灰色が合格の範囲、破線がしきい値)', '(d) Judged values (grey: pass range, dashed: threshold)'))
    d.legend(loc='upper left', fontsize=7, ncol=1)
    F.grid(d, axis='y')

    # (e) クリープの効果(判定しない): 掃流砂だけとの差
    _, z1, _ = state('save_creep')
    _, z2, _ = state('save_creep_hs')
    d1 = (z1 - z)[JC] * 1e6
    d2 = (z2 - z)[JC] * 1e6
    e.axhline(0, color=F.SERIES[0], lw=1.0, label=T('掃流砂だけ(差の基準)', 'bed load only (reference)'))
    e.plot(XS, d1, color=F.SERIES[1], lw=1.4, label=NAME['save_creep'])
    e.plot(XS, d2, color=F.SERIES[2], lw=1.4, label=NAME['save_creep_hs'])
    e.plot(XS, AVAIL * d1, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('%.2f × クリープ(1 − e^(−sd/H_c) 倍)' % AVAIL, '%.2f × creep (factor 1 − e^(−sd/H_c))' % AVAIL))
    e.set_xlim(0, LX)
    e.set_xlabel('x (m)')
    e.set_ylabel(T('掃流砂だけとの差 (10⁻⁶ m)', 'difference from bed load only (10⁻⁶ m)'))
    e.set_title(T('(e) クリープを重ねた分(中央の行。判定しない)', '(e) Effect of adding creep (central row; not judged)'))
    e.set_ylim(-20, 34)
    e.legend(loc='upper left', fontsize=7.5, ncol=2)
    F.grid(e, axis='y')
    F.save(fig, 'fluvial.webp')


if __name__ == '__main__':
    setup()
    result()
