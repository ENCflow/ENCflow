#!/usr/bin/env python3
"""test/creep の図: ガウス丘の斜面クリープ(線形拡散)と深さ依存クリープ(creep_hstar)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/profile.webp(線形拡散の結果)・
                          figs/result_hstar.webp(深さ依存クリープの結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param*.txt の値と、検定(Check_analytic.py・Check_hstar.py)の定数から描く。結果図は
./Run.sh の結果を読む: プローブの CSV(result*/probes。z は 1e-5 m 刻みで書かれる)と、終了時の
z・sd(save*/state.dat。倍精度)。誤差の見積もり(修正方程式と壁の鏡像)は README の「理論」の式。
"""
import ast
import glob
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402


def pyconst(fn):
    """Check_*.py の先頭の定数(リテラルの代入)を読む(スクリプトは実行しない)。"""
    out = {}
    src = open(os.path.join(HERE, fn), encoding='utf-8').read()
    for node in ast.parse(src).body:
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
    m = re.search(r'else\s+([0-9.eE+-]+)', src)     # Check_analytic.py の既定の許容
    if m:
        out['TOL_DEFAULT'] = float(m.group(1))
    return out


def nml(fn, key, default=None):
    """param*.txt の `key = 値` を読む(! 以降は注釈)。"""
    for line in open(os.path.join(HERE, fn), encoding='utf-8'):
        s = line.split('!')[0]
        m = re.match(r'\s*%s\s*=\s*(.+)' % re.escape(key), s)
        if m:
            return m.group(1).strip().strip('\'"')
    return default


CA = pyconst('Check_analytic.py')
CH = pyconst('Check_hstar.py')
A, S2, IC, JC, DX = CA['A'], CA['SIGMA2'], CA['IC'], CA['JC'], CA['DX']
TOL = CA['TOL_DEFAULT']
NX, NY = int(nml('param.txt', 'nx')), int(nml('param.txt', 'ny'))
D = float(nml('param.txt', 'creep_d'))
DT = float(nml('param.txt', 'dt'))
LX = float(nml('param.txt', 'lx'))
CONF = {}
for name in ('param.txt', 'param_morfac2.txt'):
    CONF[name] = dict(morfac=float(nml(name, 'morfac')), tt=float(nml(name, 'tt')))
HSTAR = ('thick', 'thin', 'lim', 'bare')
SOIL = {}
for c in HSTAR:
    fn = 'param_hstar_%s.txt' % c
    SOIL[c] = dict(sd0=CH['SD0'][c], hc=float(nml(fn, 'creep_hstar')))
PROBES = []
for line in open(os.path.join(HERE, 'param.txt'), encoding='utf-8'):
    m = re.match(r'\s*pbxy\(1:2,(\d+)\)\s*=\s*(\d+)\s*,\s*(\d+)', line.split('!')[0])
    if m:
        PROBES.append((int(m.group(2)), int(m.group(3))))
TAU = CONF['param.txt']['tt'] * CONF['param.txt']['morfac']        # 地形時間の終わり(50 s)
XC = (IC - 0.5) * DX                                               # 丘の中心の座標
XS = (np.arange(1, NX + 1) - 0.5) * DX                             # セル中心
NAME = {'thick': T('厚い土層', 'thick soil'), 'thin': T('薄い土層', 'thin soil'),
        'lim': T('供給量制限', 'supply limiter'), 'bare': T('裸岩', 'bare rock')}


def zana(r2, tau):
    """無限平面のガウス丘の解析解 z_a(README の「理論」)。"""
    s2 = S2 + 2.0 * D * tau
    return A * S2 / s2 * np.exp(-r2 / (2.0 * s2))


def delta(r2, tau, dts):
    """修正方程式の主要項による誤差の見積もり C τ ∇⁴z_a(README の「理論」)。"""
    c = D * (DX ** 2 / 12.0 - D * dts / 2.0)
    s2 = S2 + 2.0 * D * tau
    q = r2 / s2
    return c * tau * A * S2 / s2 * (q * q - 8.0 * q + 8.0) / s2 ** 2 * np.exp(-r2 / (2.0 * s2))


def image(x, tau):
    """中央の行の、壁(x = 0・x = L)の鏡像の丘の寄与(無流束の壁の反射)。"""
    s2 = S2 + 2.0 * D * tau
    return sum(A * S2 / s2 * np.exp(-(x - xi) ** 2 / (2.0 * s2)) for xi in (-XC, 2.0 * LX - XC))


def probes(rdir):
    """プローブの CSV: [(ix, iy, t (s), z (m))]。"""
    out = []
    for fn in sorted(glob.glob(os.path.join(HERE, rdir, 'probes', 'probe*.csv'))):
        ix = iy = None
        for line in open(fn):
            if line.startswith('# ix'):
                ix = int(line.split(',')[1])
            elif line.startswith('# iy'):
                iy = int(line.split(',')[1])
        a = np.loadtxt(fn, delimiter=',', comments='#')
        out.append((ix, iy, a[:, 1] * 60.0, a[:, 2]))
    return out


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
    """save*/state.dat の z と sd(書き並びは h, z, hrs, hg, sd, hs。Check_hstar.py と同じ)。"""
    with open(os.path.join(HERE, dsave, 'state.dat'), 'rb') as f:
        arr = [_rle(f) for _ in range(5)]
    return arr[1].reshape(NY, NX), arr[4].reshape(NY, NX)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.78], hspace=0.3)
    gt = gs[0].subgridspec(1, 2, width_ratios=[1.0, 1.45], wspace=0.12)
    gb = gs[1].subgridspec(1, 2, width_ratios=[0.8, 1.3], wspace=0.06)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    c = fig.add_subplot(gb[0])
    d = fig.add_subplot(gb[1])

    # (a) 平面: 初期のガウス丘の等高線、四周の壁、プローブ
    xx, yy = np.meshgrid(XS, XS)
    z0 = A * np.exp(-((xx - XC) ** 2 + (yy - XC) ** 2) / (2.0 * S2))
    cmap = F.matplotlib.colors.LinearSegmentedColormap.from_list('hill', ['#f6f3ec', F.HIGH])
    a.contourf(xx, yy, z0, levels=np.linspace(0, A, 11), cmap=cmap, zorder=0)
    cs = a.contour(xx, yy, z0, levels=[0.1, 0.5, 0.9], colors=F.GROUND_LINE, linewidths=0.7, zorder=1)
    r01 = np.sqrt(-2.0 * S2 * np.log(0.1))
    a.clabel(cs, levels=[0.1], fmt=lambda v: '%.1f m' % v, fontsize=7, inline_spacing=2,
             manual=[(XC - r01 * 0.94, XC - r01 * 0.34)])
    a.add_patch(F.matplotlib.patches.Rectangle((0, 0), LX, LX, fill=False, ec=F.WALL, lw=2.4, zorder=4))
    sig = np.sqrt(S2)
    th = np.linspace(0, 2 * np.pi, 200)
    a.plot(XC + sig * np.cos(th), XC + sig * np.sin(th), color=F.TEXT2, lw=0.8, ls=(0, (3, 2)), zorder=2)
    names = ['P1', 'P2', 'P3', 'P4']
    spots = [(8, 72), (60, 30), (76, 60), (56, 84)]
    for k, (i, j) in enumerate(PROBES):
        r = np.hypot(i - IC, j - JC) * DX
        text = '%s  r = %g m' % (names[k], r) if k else '%s  r = 0' % names[k]
        if k == 3:
            text += T('(y 方向)', ' (y)')
        x, y = (i - 0.5) * DX, (j - 0.5) * DX
        F.probe(a, x, y)
        a.annotate(text, xy=(x, y), xytext=spots[k], textcoords='data', fontsize=8, color=F.TEXT,
                   ha='left', va='center', zorder=10, bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85),
                   arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.6, shrinkA=0, shrinkB=3))
    a.annotate(T('σ = %g m(破線)' % sig, 'σ = %g m (dashed)' % sig), xy=(XC - sig * 0.71, XC - sig * 0.71),
               xytext=(8, 22), textcoords='data', fontsize=8, color=F.TEXT, ha='left', va='center', zorder=10,
               bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85),
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.6, shrinkA=0, shrinkB=2))
    F.dim(a, (0, -8), (LX, -8), T('%g m(%d セル、Δx = %g m)' % (LX, NX, DX), '%g m (%d cells, Δx = %g m)' % (LX, NX, DX)))
    F.note(a, LX / 2, LX + 3, T('四周は壁(流束 0)', 'walls on all four sides (zero flux)'), ha='center', va='bottom')
    a.set_xlim(-4, LX + 4)
    a.set_ylim(-15, LX + 10)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(等高線 0.1・0.5・0.9 m)', '(a) Plan (contours 0.1, 0.5, 0.9 m)'))

    # (b) 中央の行の断面: 初期の丘と、解析解の τ = 25・50 s
    r2 = (XS - XC) ** 2
    F.section(b, XS, zana(r2, 0.0), zmin=-0.12, cells=False)
    b.fill_between([], [], color=F.GROUND, label=T('初期 τ = 0', 'initial τ = 0'))
    for tau, ls in ((TAU / 2, (0, (4, 2))), (TAU, (0, (1.5, 1.5)))):
        b.plot(XS, zana(r2, tau), color=F.THEORY, lw=1.1, ls=ls, zorder=5,
               label=T('解析解 τ = %g s' % tau, 'analytic τ = %g s' % tau))
    b.legend(loc='upper right', bbox_to_anchor=(0.985, 0.97))
    F.note(b, LX - 3.0, 0.7, T(r'τ = %g s で高さ 1/2、' '\n' r'幅 $\sqrt{2}$ 倍' % TAU,
                                r'at τ = %g s: half the' '\n' r'height, $\sqrt{2}$ times the width' % TAU), ha='right', va='top')
    for k, (i, j) in enumerate(PROBES[:3]):
        x = (i - 0.5) * DX
        b.plot([x, x], [-0.12, 1.08], color=F.TEXT2, lw=0.7, ls=(0, (2, 2)), zorder=2)
        F.label(b, x, -0.075, names[k], ha='center', va='center')
    for x in (0.0, LX):
        b.plot([x, x], [-0.12, 1.12], color=F.WALL, lw=2.4, zorder=6)
    F.dim(b, (XC - 22, 0.0), (XC - 22, A), 'A = %g m' % A, offset=(-1.0, 0.0), ha='right')
    b.plot([XC - 22, XC], [A, A], color=F.TEXT2, lw=0.6, ls=(0, (1, 2)), zorder=2)
    F.dim(b, (XC, np.exp(-0.5)), (XC + sig, np.exp(-0.5)), 'σ', offset=(0, 0.05), va='bottom')
    F.note(b, 2.0, 0.06, T('壁', 'wall'), ha='left', va='center')
    F.note(b, LX - 2.0, 0.06, T('壁', 'wall'), ha='right', va='center')
    b.set_xlim(-2, LX + 2)
    b.set_ylim(-0.12, 1.15)
    b.set_xlabel(T('x (m)(y = %.1f m の行。P4 は同じ距離の y 方向)' % XC,
                   'x (m) (row y = %.1f m; P4 is at the same distance in y)' % XC))
    b.set_ylabel(T('地盤高 z (m)', 'ground elevation z (m)'))
    b.set_title(T('(b) 中央の行の断面(水なし。拡散係数 D = %g m²/s)' % D,
                  '(b) Section through the centre row (no water; diffusivity D = %g m²/s)' % D))
    F.grid(b, axis='y')

    # (c) 深さ依存クリープの模式(縦は誇張)
    x = np.linspace(0, 10, 300)
    zs = 1.0 + 3.0 / (1.0 + np.exp((x - 5.0) / 1.1))
    zb = zs - 0.55
    c.fill_between(x, -0.4, zb, color=F.HIGH, lw=0, zorder=1)
    c.fill_between(x, zb, zs, color=F.GROUND, lw=0, zorder=1)
    c.plot(x, zs, color=F.GROUND_LINE, lw=1.0, zorder=3)
    c.plot(x, zb, color=F.WALL, lw=1.0, ls=(0, (4, 2)), zorder=3)
    F.label(c, 0.4, 3.62 + 0.42, T('地表 z', 'surface z'), ha='left', va='bottom')
    F.label(c, 1.1, 3.12, T('土層 sd(移動する)', 'soil sd (moves)'), ha='left', va='center')
    F.label(c, 0.3, 1.6, T('岩盤(z − sd は動かない)', 'bedrock (z − sd stays fixed)'), ha='left', va='center')
    F.arrow(c, (4.2, 2.75), (6.2, 1.48), color=F.FLOW)
    F.label(c, 4.3, 4.0, r'$q = -D\,(1 - e^{-H/H_c})\,\nabla z$', ha='left', va='bottom', fontsize=9)
    F.note(c, 4.3, 3.88, T('H: 供給側(高い側)のセルの sd\nH_c: 減衰厚(creep_hstar)',
                            'H: sd of the supplying (higher) cell\nH_c: decay depth (creep_hstar)'), ha='left', va='top')
    c.set_xlim(0, 10)
    c.set_ylim(-0.4, 4.6)
    c.axis('off')
    c.set_title(T('(c) 深さ依存クリープの模式(縦は誇張)', '(c) Depth-dependent creep (schematic)'))

    # (d) 構成の表
    fac_lab = r'$1 - e^{-s_{d0}/H_c}$'
    rows = [(T('ファイル', 'file'), T('構成', 'configuration'), 'morfac × tt', 'sd0', 'H_c', fac_lab)]
    for name in ('param.txt', 'param_morfac2.txt'):
        cf = CONF[name]
        rows.append((name, T('線形クリープ', 'linear creep'), '%g × %g s' % (cf['morfac'], cf['tt']), '—', '—', '—'))
    for cc in HSTAR:
        s = SOIL[cc]
        fac = 1.0 - np.exp(-s['sd0'] / s['hc'])
        rows.append(('param_hstar_%s.txt' % cc, NAME[cc], '1 × %g s' % CONF['param.txt']['tt'],
                     '%g m' % s['sd0'] if s['sd0'] > 0 else '0 *', '%g m' % s['hc'], '%.2f' % fac))
    cols = [0.0, 0.30, 0.47, 0.64, 0.79, 1.0]
    for k, row in enumerate(rows):
        y = 0.92 - k * 0.112
        for m, (cx, txt) in enumerate(zip(cols, row)):
            d.text(cx, y, txt, transform=d.transAxes, fontsize=8.5, color=F.TEXT if k else F.TEXT2,
                   ha='right' if m == 5 else 'left', va='center')
        if k in (0, 2):
            d.plot([0, 1.0], [y - 0.056, y - 0.056], color=F.GRID if k else F.TEXT2, lw=0.8,
                   transform=d.transAxes, clip_on=False)
    F.note(d, 0.0, 0.0, T('深さ依存クリープ(creep_hstar = H_c > 0)は param_hstar_*.txt。* 裸岩の sd = 0 は分布 sdzero.txt で与える。\n'
                          '地形時間はどれも τ = morfac × t = %g s。Δt = %g s ごとに更新(dt_geomorph = 0)。\n'
                          '%s は初期の土層の利用可能率(厚い土層で 1、裸岩で 0)。' % (TAU, DT, fac_lab),
                          'Depth-dependent creep (creep_hstar = H_c > 0): param_hstar_*.txt. * bare rock: sd = 0 from the map sdzero.txt.\n'
                          'The geomorphic time is τ = morfac × t = %g s in all; updated every Δt = %g s (dt_geomorph = 0).\n'
                          '%s is the initial availability of the soil (1 for thick soil, 0 on bare rock).' % (TAU, DT, fac_lab)),
           transform=d.transAxes, ha='left', va='bottom')
    d.axis('off')
    d.set_title(T('(d) 6 つの構成(初期地形は同じ)', '(d) The six configurations (same initial hill)'))
    F.save(fig, 'setup.webp')


def profile():
    fig, ax = F.figure(2, 2, width=11.0, height=7.4)
    a, b, c, d = ax.ravel()
    cf1, cf2 = CONF['param.txt'], CONF['param_morfac2.txt']
    p1 = probes('result')
    p2 = probes('result_morfac2')
    p3 = probes('result_hstar_thick')
    names = ['P1', 'P2', 'P3', 'P4']

    # (a) プローブの z(τ) と解析解
    tt = np.linspace(0, TAU, 201)
    for k in range(3):
        ix, iy, t, z = p1[k]
        r2 = ((ix - IC) * DX) ** 2 + ((iy - JC) * DX) ** 2
        a.plot(tt, zana(r2, tt), color=F.THEORY, lw=1.0, zorder=2, label=T('解析解', 'analytic') if k == 0 else None)
        sel = (np.round(t * cf1['morfac']) % 2 == 1)
        a.plot(t[sel] * cf1['morfac'], z[sel], 'o', ms=4, color=F.SERIES[0], mec='white', mew=0.5, zorder=4,
               label=T('morfac = 1(奇数秒を表示)', 'morfac = 1 (odd seconds shown)') if k == 0 else None)
        _, _, t2, z2 = p2[k]
        a.plot(t2 * cf2['morfac'], z2, 'x', ms=4.5, mew=1.1, color=F.SERIES[1], zorder=4,
               label=T('morfac = 2(τ = 2t)', 'morfac = 2 (τ = 2t)') if k == 0 else None)
        r = np.sqrt(r2)
        text = '%s  r = %g m' % (names[k], r) if k else '%s  r = 0' % names[k]
        if k == 2:
            text += T('(P4 も同じ)', ' (P4 identical)')
        F.label(a, TAU * 0.62, zana(r2, TAU * 0.62) + 0.035, text, ha='left', va='bottom')
    a.set_xlim(0, TAU)
    a.set_ylim(0, 1.05)
    a.set_xlabel(T('地形時間 τ (s)', 'geomorphic time τ (s)'))
    a.set_ylabel(T('地盤高 z (m)', 'ground elevation z (m)'))
    a.set_title(T('(a) プローブの地盤高と解析解', '(a) Probe elevations and the analytic solution'))
    a.legend(loc='upper right')
    F.grid(a)

    # (b) 丘の中心の誤差の推移と見積もり
    for cf, pp, col, lab in ((cf1, p1, F.SERIES[0], 'morfac = 1'), (cf2, p2, F.SERIES[1], 'morfac = 2')):
        ix, iy, t, z = pp[0]
        tau = t * cf['morfac']
        b.plot(tau, z - zana(0.0, tau), color=col, lw=1.2, label=lab + T('(計算)', ' (computed)'), zorder=4)
        b.plot(tt, delta(0.0, tt, DT * cf['morfac']), color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=3,
               label=T('見積もり C τ ∇⁴z_a', 'estimate C τ ∇⁴z_a') if cf is cf1 else None)
    b.axhline(0, color=F.TEXT2, lw=0.6)
    F.note(b, 1.0, 2.45e-4, T('C = D(Δx²/12 − D Δt_s/2) > 0: 拡散が弱い', 'C = D(Δx²/12 − D Δt_s/2) > 0: diffusion too weak'),
           ha='left', va='top')
    F.note(b, 1.0, -1.5e-4, T('C < 0: 拡散が強い(Δt_s = 0.2 s)', 'C < 0: diffusion too strong (Δt_s = 0.2 s)'),
           ha='left', va='top')
    b.set_xlim(0, TAU)
    b.set_ylim(-1.75e-4, 2.6e-4)
    b.ticklabel_format(axis='y', style='sci', scilimits=(0, 0))
    b.set_xlabel(T('地形時間 τ (s)', 'geomorphic time τ (s)'))
    b.set_ylabel(T('計算 − 解析解 (m)', 'computed − analytic (m)'))
    b.set_title(T('(b) 丘の中心(P1)の誤差。z は 1e-5 m 刻みで書かれる', '(b) Error at the hill centre (P1); z written in 1e-5 m steps'))
    b.legend(loc='center right', bbox_to_anchor=(1.0, 0.47))
    F.grid(b)

    # (c) 終了時(τ = 50 s)の中央の行の誤差: 修正方程式 + 壁の鏡像
    zf, _ = state('save')
    r2 = (XS - XC) ** 2
    err = zf[JC - 1] - zana(r2, TAU)
    est = delta(r2, TAU, DT * cf1['morfac'])
    c.plot(XS[::2], err[::2], 'o', ms=3.2, color=F.SERIES[0], mec='none', zorder=3,
           label=T('計算 − 解析解(morfac = 1、1 セルおき)', 'computed − analytic (morfac = 1, every 2nd cell)'))
    c.plot(XS, est, color=F.THEORY, lw=1.0, ls=(0, (1.5, 1.5)), label=T('見積もり: 修正方程式のみ', 'estimate: modified equation only'),
           zorder=4)
    c.plot(XS, est + image(XS, TAU), color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
           label=T('見積もり: 修正方程式 + 壁の鏡像', 'estimate: modified equation + wall images'), zorder=4)
    c.axhline(0, color=F.TEXT2, lw=0.6)
    for k, (i, j) in enumerate(PROBES[:3]):
        x = (i - 0.5) * DX
        c.plot([x, x], [-1.0e-4, 8.4e-4], color=F.TEXT2, lw=0.6, ls=(0, (2, 2)), zorder=1)
        F.note(c, x + 0.6, 8.4e-4, names[k], ha='left', va='top')
    F.note(c, 5.5, 5.2e-4, T('壁で反射した分\n(解析解は無限平面)', 'reflection at the wall\n(the analytic solution\nis for an infinite plane)'),
           ha='left', va='center')
    c.set_xlim(0, LX)
    c.set_ylim(-1.0e-4, 8.6e-4)
    c.ticklabel_format(axis='y', style='sci', scilimits=(0, 0))
    c.set_xlabel(T('x (m)(y = %.1f m の行)' % XC, 'x (m) (row y = %.1f m)' % XC))
    c.set_ylabel(T('計算 − 解析解 (m)', 'computed − analytic (m)'))
    c.set_title(T('(c) τ = %g s の中央の行の誤差(判定しない。全セルの参考)' % TAU,
                  '(c) Error along the centre row at τ = %g s (not judged)' % TAU))
    c.legend(loc='upper center', bbox_to_anchor=(0.6, 0.93))
    F.grid(c)

    # (d) 判定の値: プローブごとの最大絶対誤差(対数)と許容
    tols = ('%.0e' % TOL).replace('e-0', 'e-')
    F.band(d, 1e-6, TOL)
    d.axhline(TOL, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    sets = ((p1, cf1, F.SERIES[0], 'o', 'morfac = 1'), (p2, cf2, F.SERIES[1], 'X', 'morfac = 2'),
            (p3, cf1, F.SERIES[2], 's', T('深さ依存・厚い土層(morfac = 1 と同じ値)', 'depth-dep., thick soil (same as morfac = 1)')))
    for m, (pp, cf, col, mk, lab) in enumerate(sets):
        vals = []
        for ix, iy, t, z in pp:
            r2 = ((ix - IC) * DX) ** 2 + ((iy - JC) * DX) ** 2
            vals.append(np.max(np.abs(z - zana(r2, t * cf['morfac']))))
        xs = np.arange(len(vals)) + (m - 1) * 0.18
        d.plot(xs, vals, mk, ms=6.5, color=col, mec='white', mew=0.6, ls='none', label=lab, zorder=4)
        if m == 0:
            for x0, v in zip(xs, vals):
                F.note(d, x0, v * 1.3, '%.2e' % v, ha='center', va='bottom', fontsize=7)
        if m == 1:
            for x0, v in zip(xs, vals):
                F.note(d, x0, v * 0.75, '%.2e' % v, ha='center', va='top', fontsize=7)
    allmax = np.max(np.abs(zf - zana((XS[None, :] - XC) ** 2 + (XS[:, None] - XC) ** 2, TAU)))
    d.plot([4.0], [allmax], 'o', ms=6.5, mfc='none', mec=F.SERIES[0], mew=1.2, ls='none', zorder=4)
    F.note(d, 3.9, allmax, '%.2e' % allmax, ha='right', va='center', fontsize=7)
    F.note(d, 2.0, TOL * 1.25, T('許容 %s m(灰色の範囲で合格)' % tols, 'tolerance %s m (pass inside the grey band)' % tols),
           ha='center', va='bottom')
    d.set_yscale('log')
    d.set_ylim(1e-5, 2e-2)
    d.set_xlim(-0.6, 4.6)
    d.set_xticks(range(5))
    d.set_xticklabels(['P1\nr = 0', 'P2\nr = 10 m', 'P3\nr = 20 m', 'P4\nr = 20 m (y)',
                       T('全セル\n(判定しない)', 'all cells\n(not judged)')])
    d.set_ylabel(T('最大絶対誤差 (m)', 'maximum absolute error (m)'))
    d.set_title(T('(d) 判定の値(0 ≤ τ ≤ %g s の最大)' % TAU, '(d) Judged values (maximum over 0 ≤ τ ≤ %g s)' % TAU))
    d.legend(loc='center left', bbox_to_anchor=(0.0, 0.64))
    F.grid(d, axis='y')
    fig.tight_layout()
    F.save(fig, 'profile.webp')


def result_hstar():
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.2, gridspec_kw=dict(width_ratios=[1.55, 1.0]))
    zl, _ = state('save')
    xx, yy = np.meshgrid(XS, XS)
    z0 = A * np.exp(-((xx - XC) ** 2 + (yy - XC) ** 2) / (2.0 * S2))
    thin_top = CH['THIN_TOP']

    # (a) 中央の行の土層厚 sd / sd0
    F.band(a, 0.0, thin_top, label=T('頂部の判定 sd < %g sd0' % thin_top, 'top criterion sd < %g sd0' % thin_top))
    a.axhline(1.0, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    F.note(a, XC, 1.05, T('初期 sd0(脚部の判定 max sd > sd0)', 'initial sd0 (foot criterion max sd > sd0)'),
           ha='center', va='bottom')
    vals = {}
    for k, cc in enumerate(HSTAR):
        z, sd = state('save_hstar_' + cc)
        sd0 = SOIL[cc]['sd0']
        vals[cc] = (z, sd)
        if sd0 <= 0:
            continue
        a.plot(XS, sd[JC - 1] / sd0, color=F.SERIES[k], lw=1.5,
               label='%s(sd0 = %g m、H_c = %g m)' % (NAME[cc], sd0, SOIL[cc]['hc']) if not F.EN else
               '%s (sd0 = %g m, H_c = %g m)' % (NAME[cc], sd0, SOIL[cc]['hc']), zorder=4)
    F.label(a, XC, 0.2, T('頂部(中心のセル)。裸岩は sd0 = 0 なので描かない', 'top (centre cell). Bare rock (sd0 = 0) not drawn'),
            ha='center', va='bottom', color=F.TEXT2)
    a.plot([XC], [0.0], 'v', ms=6, color=F.TEXT2, zorder=5)
    a.set_xlim(0, LX)
    a.set_ylim(-0.05, 2.45)
    a.set_xlabel(T('x (m)(y = %.1f m の行)' % XC, 'x (m) (row y = %.1f m)' % XC))
    a.set_ylabel(T('土層厚 sd / 初期の sd0', 'soil thickness sd / initial sd0'))
    a.set_title(T('(a) τ = %g s の土層厚(岩盤面が動かないので、地表の低下 z0 − z = sd0 − sd)' % TAU,
                  '(a) Soil thickness at τ = %g s (bedrock fixed, so surface lowering z0 − z = sd0 − sd)' % TAU))
    a.legend(loc='upper center', bbox_to_anchor=(0.5, 0.97))
    F.grid(a)

    # (b) 判定の値(対数): 全構成の (a) 岩盤面・(b) 土層の総量と、構成ごとの z の比較
    floor = 1e-18
    F.band(b, floor / 10, CH['TOL_ROCK'])
    F.note(b, 1.5, CH['TOL_ROCK'] * 1.6, T('許容 %g(灰色の範囲で合格)' % CH['TOL_ROCK'],
                                          'tolerance %g (pass inside the grey band)' % CH['TOL_ROCK']), ha='center', va='bottom')
    marks = (('o', T('(a) 岩盤面 max|Δ(z − sd)| (m)', '(a) bedrock max|Δ(z − sd)| (m)')),
             ('D', T('(b) 土層の総量の相対変化', '(b) relative change of total soil')),
             ('s', T('厚い土層: 線形拡散との max|Δz| (m)\n裸岩: max|z − z0| (m)',
                     'thick: max|Δz| from linear diffusion (m)\nbare: max|z − z0| (m)')))
    for k, cc in enumerate(HSTAR):
        z, sd = vals[cc]
        sd0 = SOIL[cc]['sd0']
        drock = np.max(np.abs((z - sd) - (z0 - sd0)))
        vol = sum(sd.ravel().tolist()) * DX * DX                      # Check_hstar.py と同じ順の和
        vol0 = sd0 * NX * NY * DX * DX
        dvol = abs(vol - vol0) / vol0 if vol0 > 0 else abs(vol)
        items = [drock, dvol]
        if cc == 'thick':
            items.append(np.max(np.abs(z - zl)))
        elif cc == 'bare':
            items.append(np.max(np.abs(z - z0)))
        for m, v in enumerate(items):
            x0 = k + (m - 1) * 0.22
            b.plot([x0], [max(v, floor)], marks[m][0], ms=6, color=F.SERIES[k], mec='white', mew=0.6, zorder=4)
            below = (m == 2)
            F.note(b, x0, max(v, floor) * ((0.45 if below else 2.2) if v > 0 else 1.9), '0' if v == 0 else '%.2e' % v,
                   ha='center', va='top' if below else 'bottom', fontsize=6.5)
    for m, (mk, lab) in enumerate(marks):
        b.plot([], [], mk, ms=6, color=F.TEXT2, mec='white', label=lab)
    b.axhline(CH['TOL_ROCK'], color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    b.set_yscale('log')
    b.set_ylim(floor / 10, 1e-6)
    b.set_xlim(-0.6, 3.6)
    b.set_xticks(range(4))
    b.set_xticklabels([NAME[cc] for cc in HSTAR])
    for k, tl in enumerate(b.get_xticklabels()):
        tl.set_color(F.TEXT)
    F.note(b, -0.5, floor * 0.5, T('0 はこの線に置く', 'zeros are drawn on this line'), ha='left', va='top', fontsize=7)
    b.set_ylabel(T('判定の値', 'judged value'))
    b.set_title(T('(b) 判定の値(色は (a) と同じ構成)', '(b) Judged values (colours as in (a))'))
    b.legend(loc='upper center', bbox_to_anchor=(0.5, 0.98), fontsize=7)
    F.grid(b, axis='y')
    fig.tight_layout()
    F.save(fig, 'result_hstar.webp')


if __name__ == '__main__':
    setup()
    profile()
    result_hstar()
