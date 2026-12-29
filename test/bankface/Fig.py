#!/usr/bin/env python3
"""test/bankface の図: 乾いた河岸をもつ水路のダム破壊流で、河岸面の掃流遮断と供給量制限を確かめる検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は make_init.py の定数(地形・初期水深)と param*.txt の値から描く。結果図は ./Run.sh の結果を読む:
終了時の h・z・sd(save*/state.dat。倍精度)、開始時の地盤高と期間最大水深(result*/Z0000.txt・H9999.txt)と、
判定のしきい値(Check_bankface.py の定数)。判定の値は Check_bankface.py と同じ順で足し合わせるので、
画面の表示と同じ値になる。
"""
import ast
import os
import re
import struct
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, J1, J2, S, Z0, BANK, H_UP, H_DN, I_DAM, z_of, h_of  # noqa: E402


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


def dd_default():
    """乾湿の判定水深 dd(param.txt になければ src/list_sysparam.f90 の既定値)。"""
    v = nml('param.txt', 'dd')
    if v is not None:
        return float(v)
    src = open(os.path.join(HERE, '..', '..', 'src', 'list_sysparam.f90'), encoding='utf-8').read()
    return float(re.search(r'real\s*::\s*dd\s*=\s*([0-9.eE+-]+)', src).group(1))


CK = pyconst('Check_bankface.py')
TOL_SUM, TOL_SD, MIN_ACT = CK['TOL_SUM'], CK['TOL_SD'], CK['MIN_ACT']
LX, LY = NX * DX, NY * DX
DT, TT = float(nml('param.txt', 'dt')), float(nml('param.txt', 'tt'))
RN = float(nml('param.txt', 'rn0'))
D50 = float(nml('param.txt', 'fluv_d50'))
TAUC = float(nml('param.txt', 'fluv_tausc'))
POR = float(nml('param.txt', 'fluv_porosity'))
SG = float(nml('param.txt', 'fluv_sgrav'))
DZMAX = float(nml('param.txt', 'fluv_dzmax'))
DD = dd_default()
SD_THICK = float(nml('param.txt', 'sd0'))
SD_THIN = float(nml('param_thin.txt', 'sd0'))
ROUTE_THICK = int(nml('param.txt', 'fluv_route'))        # 幾何の通過幅の配り方(厚い土層)
SLOPE_THIN = int(nml('param_thin.txt', 'fluv_slope'))    # 河床勾配の補正(薄い土層。配り方は既定)
XS = (np.arange(NX) + 0.5) * DX                      # セル中心の x
YN = LY - (np.arange(NY) + 0.5) * DX                 # 行 j = 1..NY のセル中心の y(行 1 が北端)
Y_S, Y_N = LY - J2 * DX, LY - (J1 - 1) * DX          # 水路の南端・北端の y
X_DAM = I_DAM * DX                                   # 初期水深の境
Z0A = np.array([[z_of(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)])
H0A = np.array([[h_of(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)])
CHAN = H0A > 0.0                                     # Check と同じ: 初期水深 0 のセルが乾いた河岸
JB = J1 - 1                                          # 河岸に接する行 j = J1(0 始まりの添字)
JC = (J1 + J2) // 2 - 1                              # 水路の中央の行(0 始まりの添字)
CONF = (('save', 'result', 'param.txt', SD_THICK), ('save_thin', 'result_thin', 'param_thin.txt', SD_THIN))


def sdname(sd0):
    return ('%g m' % sd0) if sd0 >= 1.0 else ('%g mm' % (sd0 * 1e3))


NAME = {'save': T('厚い土層 sd₀ = %s' % sdname(SD_THICK), 'thick soil sd₀ = %s' % sdname(SD_THICK)),
        'save_thin': T('薄い土層 sd₀ = %s' % sdname(SD_THIN), 'thin soil sd₀ = %s' % sdname(SD_THIN))}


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
    """save*/state.dat の h・z・sd(書き並びは h, z, hrs, hg, sd。Check_bankface.py と同じ)。"""
    with open(os.path.join(HERE, dsave, 'state.dat'), 'rb') as f:
        a = [_rle(f) for _ in range(5)]
    return a[0].reshape(NY, NX), a[1].reshape(NY, NX), a[4].reshape(NY, NX)


def judged(dsave, sd0):
    """Check_bankface.py の (1)〜(5) の値(同じ順で足し合わせる)。"""
    h, z, sd = state(dsave)
    zl, sdl = z.ravel().tolist(), sd.ravel().tolist()
    dz = [zl[(j - 1) * NX + (i - 1)] - z_of(i, j) for j in range(1, NY + 1) for i in range(1, NX + 1)]
    dry = [h_of(i, j) <= 0.0 for j in range(1, NY + 1) for i in range(1, NX + 1)]
    s = sum(dz)
    mdry = max(abs(d) for d, q in zip(dz, dry) if q)
    ident = max(abs((a - sd0) - d) for a, d in zip(sdl, dz))
    mwet = max(abs(d) for d, q in zip(dz, dry) if not q)
    return s, mdry, ident, mwet, min(sdl)


def txt(dres, name):
    return np.loadtxt(os.path.join(HERE, dres, name)).reshape(NY, NX)


def blocked(ax, p0, p1, text, ha, va, txy):
    """塞がれた流砂の向き(点線の矢印と ×)と、その規則の名前。"""
    ax.annotate('', xy=p1, xytext=p0,
                arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, ls=(0, (2, 2)),
                                shrinkA=0, shrinkB=0, mutation_scale=10), zorder=7)
    ax.plot([(p0[0] + p1[0]) / 2], [(p0[1] + p1[1]) / 2], marker='x', ms=8, mew=1.8, color=F.WALL, zorder=8)
    F.label(ax, txy[0], txy[1], text, ha=ha, va=va, fontsize=7.5)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.95], hspace=0.32)
    gt = gs[0].subgridspec(1, 2, width_ratios=[1.75, 1.0], wspace=0.14)
    gb = gs[1].subgridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.16)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    c = fig.add_subplot(gb[0])
    d = fig.add_subplot(gb[1])

    # (a) 平面: 乾いた河岸、水路の初期水深(上流 1.0 m・下流 0.2 m)、四周の壁
    deep = F.matplotlib.colors.LinearSegmentedColormap.from_list('w', [F.WATER, F.WATER_LINE])
    hmap = np.ma.masked_where(~CHAN, H0A)
    a.imshow(hmap, origin='upper', extent=[0, LX, 0, LY], cmap=deep, vmin=0.0, vmax=1.6,
             interpolation='nearest', zorder=1)
    F.rect(a, 0, 0, LX, Y_S, F.HIGH, zorder=1)
    F.rect(a, 0, Y_N, LX, LY - Y_N, F.HIGH, zorder=1)
    F.cellgrid(a, 0, LX, 0, LY, DX, DX, color='white', lw=0.25)
    a.add_patch(F.matplotlib.patches.Rectangle((0, 0), LX, LY, fill=False, ec=F.WALL, lw=2.4, zorder=5))
    a.plot([X_DAM, X_DAM], [Y_S, Y_N], color=F.TEXT, lw=1.0, ls=(0, (4, 2)), zorder=4)
    F.label(a, X_DAM / 2, Y_N - 2.4, 'h = %.1f m' % H_UP, ha='center', va='center')
    F.label(a, (X_DAM + LX) / 2, Y_N - 2.4, 'h = %.1f m' % H_DN, ha='center', va='center')
    F.label(a, X_DAM + 1.0, Y_N + 0.6, T('初期水深の境 x = %g m' % X_DAM, 'initial depth step x = %g m' % X_DAM),
            ha='right', va='bottom', fontsize=7.5)
    for yb in (Y_S / 2, (Y_N + LY) / 2):
        F.label(a, 47, yb, T('乾いた河岸(河床 + %g m)' % BANK, 'dry bank (bed + %g m)' % BANK),
                ha='center', va='center', fontsize=7.5)
    F.dim(a, (0, -2.2), (LX, -2.2), T('%g m(%d セル、Δx = %g m)' % (LX, NX, DX), '%g m (%d cells, Δx = %g m)' % (LX, NX, DX)))
    F.dim(a, (LX + 2.2, Y_S), (LX + 2.2, Y_N),
          T('水路 %g m\n(行 %d〜%d)' % (Y_N - Y_S, J1, J2), 'channel\n%g m\n(rows\n%d–%d)' % (Y_N - Y_S, J1, J2)),
          offset=(4.6, 0), fontsize=7.5)
    F.dim(a, (LX + 2.2, 0), (LX + 2.2, Y_S), '%g m' % Y_S, offset=(2.4, 0), fontsize=7.5)
    F.dim(a, (LX + 2.2, Y_N), (LX + 2.2, LY), '%g m' % (LY - Y_N), offset=(2.4, 0), fontsize=7.5)
    F.arrow(a, (X_DAM + 3, Y_S + 1.6), (X_DAM + 11, Y_S + 1.6))
    F.note(a, X_DAM + 11.6, Y_S + 1.6, T('ダム破壊流', 'dam-break flow'), ha='left', va='center')
    F.note(a, LX / 2, LY + 1.8, T('四周は壁(閉じた領域)。河床勾配 %g(西が高い)' % S,
                                  'walls on all four sides (closed); bed slope %g (higher in the west)' % S),
           ha='center', va='bottom')
    a.plot([0, LX], [YN[JC], YN[JC]], color=F.TEXT2, lw=0.7, ls=(0, (1, 2)), zorder=4)
    F.label(a, LX - 1.0, YN[JC] - 0.4, T('中央の行(c)', 'central row (c)'), ha='right', va='top', fontsize=7)
    xb = (16 - 0.5) * DX
    a.plot([xb, xb], [0, LY], color=F.TEXT2, lw=0.7, ls=(0, (1, 2)), zorder=4)
    F.note(a, xb + 0.5, 0.6, '(b)', ha='left', va='bottom', fontsize=7)
    a.set_xlim(-1, LX + 11)
    a.set_ylim(-4.5, LY + 4.5)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(t = 0。色は初期水深)', '(a) Plan (t = 0; colour: initial depth)'))

    # (b) 横断(x = 15.5 m): 河岸は水面より高く、河岸面の流砂は 2 つの規則で塞がれる
    i16 = int(round(xb / DX + 0.5))
    yc = YN[::-1]                                    # 南 → 北
    zb = np.array([z_of(i16, j) for j in range(NY, 0, -1)])
    eta = zb + np.array([h_of(i16, j) for j in range(NY, 0, -1)])
    zbed = z_of(i16, J1)
    zmin = zbed - 0.6
    F.section(b, yc, zb, eta, zmin=zmin)
    for yw in (0.0, LY):
        b.plot([yw, yw], [zmin, zbed + BANK + 0.2], color=F.WALL, lw=2.4, zorder=5)
    F.dim(b, (10.0, zbed), (10.0, zbed + H_UP), 'h = %.1f m' % H_UP, offset=(0, 0))
    F.dim(b, (2.5, zbed), (2.5, zbed + BANK), '%g m' % BANK, offset=(0, 0))
    blocked(b, (Y_S + 1.5, zbed + H_UP * 0.55), (Y_S - 1.3, zbed + BANK + 0.12),
            T('R2: 受け手の地盤 ≥\n供給側の水面', 'R2: receiver ground ≥\nsupplier water level'),
            'center', 'bottom', (Y_S - 1.0, zbed + BANK + 0.38))
    blocked(b, (Y_N + 1.3, zbed + BANK + 0.12), (Y_N - 1.5, zbed + H_UP * 0.55),
            T('R1: 乾いたセルは\n供給しない', 'R1: a dry cell\nsupplies nothing'),
            'center', 'bottom', (Y_N + 1.0, zbed + BANK + 0.38))
    F.note(b, (Y_S + Y_N) / 2, zmin + 0.12, T('土層 sd₀(構成で違う)', 'soil layer sd₀ (per configuration)'),
           ha='center', va='bottom', fontsize=7.5)
    b.set_xlim(-1, LY + 1)
    b.set_ylim(zmin, zbed + BANK + 1.05)
    b.set_xlabel(T('y (m)(南 → 北)', 'y (m) (south → north)'))
    b.set_ylabel(T('高さ (m)', 'elevation (m)'))
    b.set_title(T('(b) 横断(x = %g m、t = 0)' % xb, '(b) Cross-section (x = %g m, t = 0)' % xb))
    F.grid(b, axis='y')

    # (c) 水路の中央の行の縦断(t = 0)と河岸の高さ
    zc = Z0A[JC]
    zmin = zc.min() - 0.5
    F.section(c, XS, zc, zc + H0A[JC], zmin=zmin, cells=False)
    c.plot(XS, Z0A[J1 - 2], color=F.GROUND_LINE, lw=1.0, ls=(0, (5, 2)), zorder=4)
    F.label(c, 4, Z0A[J1 - 2][3] + 0.08, T('河岸の地盤(河床 + %g m)' % BANK, 'bank ground (bed + %g m)' % BANK),
            ha='left', va='bottom')
    for xw in (0.0, LX):
        c.plot([xw, xw], [zmin, Z0 + BANK + 0.3], color=F.WALL, lw=2.4, zorder=5)
    c.plot([X_DAM, X_DAM], [zmin, Z0 + BANK + 0.3], color=F.TEXT2, lw=0.7, ls=(0, (1, 2)), zorder=3)
    F.dim(c, (15.0, z_of(16, JC + 1)), (15.0, z_of(16, JC + 1) + H_UP), 'h = %.1f m' % H_UP)
    F.dim(c, (45.0, z_of(46, JC + 1)), (45.0, z_of(46, JC + 1) + H_DN), 'h = %.1f m' % H_DN, offset=(5.0, 0.25))
    F.label(c, 52, zc[51] - 0.32, T('河床 z = %g − %g x' % (Z0, S), 'bed z = %g − %g x' % (Z0, S)),
            ha='center', va='center')
    c.set_xlim(-2, LX + 2)
    c.set_ylim(zmin, Z0 + BANK + 0.45)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('高さ (m)', 'elevation (m)'))
    c.set_title(T('(c) 水路の中央の行の縦断(t = 0)', '(c) Section along the central channel row (t = 0)'))
    F.grid(c, axis='y')

    # (d) 構成の一覧
    d.axis('off')
    d.set_xlim(0, 1)
    d.set_ylim(0, 1)
    d.set_title(T('(d) 構成', '(d) Configurations'))
    cols = [0.0, 0.28, 0.57]
    head = [T('ファイル', 'file'), T('土層の厚さ sd₀', 'soil depth sd₀'), T('掃流砂の配り方', 'distribution of the bed load')]
    rows = [('param.txt', T('%s\n(制限が働かない)' % sdname(SD_THICK), '%s\n(limiter inactive)' % sdname(SD_THICK)),
             T('幾何の通過幅\n(fluv_route = %d)' % ROUTE_THICK, 'geometric pass widths\n(fluv_route = %d)' % ROUTE_THICK)),
            ('param_thin.txt', T('%s\n(制限が働く)' % sdname(SD_THIN), '%s\n(limiter active)' % sdname(SD_THIN)),
             T('水の流量に沿う(既定)\n+ 勾配の補正(fluv_slope = %d)' % SLOPE_THIN,
               'water discharge (default)\n+ slope term (fluv_slope = %d)' % SLOPE_THIN))]
    y = 0.90
    for x, s in zip(cols, head):
        d.text(x, y, s, fontsize=8.5, color=F.TEXT2, va='center')
    d.plot([0, 1], [y - 0.07, y - 0.07], color=F.TEXT2, lw=0.6)
    for r in rows:
        y -= 0.185
        for x, s in zip(cols, r):
            d.text(x, y, s, fontsize=8.5, color=F.TEXT, va='center')
    F.note(d, 0, y - 0.13,
           T('共通: 芦田・道上の式(d50 = %g mm、τ*c = %g、\nλ = %g、s = %g)、n = %g、fluv_dzmax = %g m。\n'
             'Δt = %g s で %g s(毎ステップの地形更新、morfac 1)。\n'
             '乾いたセルの判定水深 dd = %g m(既定)。'
             % (D50 * 1e3, TAUC, POR, SG, RN, DZMAX, DT, TT, DD),
             'Common: Ashida–Michiue formula (d50 = %g mm, τ*c = %g,\nλ = %g, s = %g), n = %g, fluv_dzmax = %g m.\n'
             'Δt = %g s for %g s (landform update every step, morfac 1).\n'
             'Dry-cell depth threshold dd = %g m (default).'
             % (D50 * 1e3, TAUC, POR, SG, RN, DZMAX, DT, TT, DD)),
           ha='left', va='top', fontsize=8, linespacing=1.5)
    F.save(fig, 'setup.webp')


def result():
    fig = F.plt.figure(figsize=(11.0, 9.6))
    gs = fig.add_gridspec(3, 1, height_ratios=[0.78, 1.0, 1.0], hspace=0.5)
    gt = gs[0].subgridspec(1, 3, width_ratios=[1.0, 1.0, 0.03], wspace=0.1)
    gm = gs[1].subgridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.24)
    gb = gs[2].subgridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.24)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    cax = fig.add_subplot(gt[2])
    c = fig.add_subplot(gm[0])
    d = fig.add_subplot(gm[1])
    e = fig.add_subplot(gb[0])
    f = fig.add_subplot(gb[1])

    st = {k: state(k) for k, _, _, _ in CONF}
    dz = {k: (st[k][1] - Z0A) * 1e3 for k in st}
    vals = {k: judged(k, sd0) for k, _, _, sd0 in CONF}
    lim = np.ceil(max(np.abs(v).max() for v in dz.values()))

    # (a)(b) 河床の変化の平面(色は共通)。乾いた河岸は斜線、薄い土層で岩盤が露出したセルは点
    for ax, (key, _, _, sd0), tag in ((a, CONF[0], '(a)'), (b, CONF[1], '(b)')):
        im = ax.imshow(dz[key], origin='upper', extent=[0, LX, 0, LY], cmap='BrBG', vmin=-lim, vmax=lim,
                       interpolation='nearest')
        for y0, hgt in ((0, Y_S), (Y_N, LY - Y_N)):
            F.rect(ax, 0, y0, LX, hgt, 'none', ec=F.TEXT2, lw=0.0, zorder=2, hatch='////')
        ax.plot([X_DAM, X_DAM], [Y_S, Y_N], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
        F.label(ax, LX / 2, (Y_N + LY) / 2, T('乾いた河岸: z − z₀ = %g(%d 行)' % (vals[key][1], J1 - 1),
                                              'dry bank: z − z₀ = %g (%d rows)' % (vals[key][1], J1 - 1)),
                ha='center', va='center', fontsize=7.5)
        if key == 'save_thin':
            bare = (st[key][2] <= 1e-12) & CHAN
            jj, ii = np.nonzero(bare)
            ax.plot(XS[ii], YN[jj], ls='none', marker='.', ms=1.6, color=F.TEXT)
            F.label(ax, LX / 2, Y_S / 2, T('点: 岩盤が露出したセル(sd ≤ 10⁻¹² m、%d セル)' % bare.sum(),
                                           'dots: bare bedrock (sd ≤ 10⁻¹² m, %d cells)' % bare.sum()),
                    ha='center', va='center', fontsize=7.5)
        ax.set_xlim(0, LX)
        ax.set_ylim(0, LY)
        ax.set_xlabel('x (m)')
        if key == 'save':
            ax.set_ylabel('y (m)')
        else:
            ax.set_yticklabels([])
        ax.set_title(T('%s 河床の変化 z − z₀(%s、t = %g s)' % (tag, NAME[key], TT),
                       '%s Bed change z − z₀ (%s, t = %g s)' % (tag, NAME[key], TT)))
    cb = fig.colorbar(im, cax=cax)
    cb.set_label('z − z₀ (mm)')

    # (c) 河岸に接する行の縦断: 河床の変化と、薄い土層の岩盤面
    c.axhline(0, color=F.TEXT2, lw=0.6, zorder=1)
    for k, (key, _, _, sd0) in enumerate(CONF):
        xs, vs = F.steps(XS, dz[key][JB])
        c.plot(xs, vs, color=F.SERIES[k], lw=1.4 if k == 0 else 1.2, label=NAME[key], zorder=3 + k)
    c.plot([0, LX], [-SD_THIN * 1e3] * 2, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2,
           label=T('薄い土層の岩盤面 z − z₀ = −sd₀(判定 5)', 'bedrock of the thin soil z − z₀ = −sd₀ (criterion 5)'))
    c.axvline(X_DAM, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)), zorder=1)
    F.note(c, X_DAM + 0.6, 8.6, T('初期水深の境', 'initial depth step'), ha='left', va='top', fontsize=7)
    for k, (key, _, _, _) in enumerate(CONF):
        row = dz[key][JB]
        i0 = int(np.argmax(np.abs(row)))
        v = row[i0]
        txt_ = T('|z − z₀| 最大 %.2f mm(判定 4)' % (vals[key][3] * 1e3), 'max |z − z₀| %.2f mm (criterion 4)' % (vals[key][3] * 1e3))
        if v < 0:
            F.note(c, XS[i0] - 1.2, v - 0.1, txt_, ha='right', va='top', fontsize=7)
        else:
            F.note(c, LX - 0.5, 9.7, txt_, ha='right', va='top', fontsize=7)
    c.set_xlim(0, LX)
    c.set_ylim(-13.5, 10)
    c.set_xlabel('x (m)')
    c.set_ylabel('z − z₀ (mm)')
    c.set_title(T('(c) 河岸に接する行(行 %d)の河床の変化' % J1, '(c) Bed change along the row next to the bank (row %d)' % J1))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c, axis='y')

    # (d) 行ごとの max|z − z₀|: 乾いた河岸の行は厳密に 0(判定 2)
    F.rect(d, 0, -0.5, Y_S, lim + 1.0, F.BAND, zorder=0)
    F.rect(d, Y_N, -0.5, LY - Y_N, lim + 1.0, F.BAND, zorder=0)
    for k, (key, _, _, _) in enumerate(CONF):
        m = np.abs(dz[key]).max(axis=1)
        d.plot(YN, m, ls='-', lw=0.9, marker='o', ms=3.8, color=F.SERIES[k], mec='white', mew=0.5,
               label=NAME[key], zorder=3 + k)
    F.note(d, Y_S / 2, lim * 0.5, T('乾いた河岸\n(判定 2: 0)', 'dry bank\n(criterion 2: 0)'), ha='center', va='center',
           fontsize=7.5)
    F.note(d, (Y_N + LY) / 2, lim * 0.5, T('乾いた河岸\n(判定 2: 0)', 'dry bank\n(criterion 2: 0)'), ha='center',
           va='center', fontsize=7.5)
    d.set_xlim(0, LY)
    d.set_ylim(-0.5, lim + 0.5)
    d.set_xlabel(T('y (m)(南 → 北)', 'y (m) (south → north)'))
    d.set_ylabel(T('行の max|z − z₀| (mm)', 'row max |z − z₀| (mm)'))
    d.set_title(T('(d) 行ごとの max|z − z₀|', '(d) Row maximum of |z − z₀|'))
    d.legend(loc='upper center', fontsize=7, bbox_to_anchor=(0.5, 0.86))
    F.grid(d, axis='y')

    # (e) 水路の中央の行の水位と河岸の地盤(厚い土層の構成)
    key, dres = CONF[0][0], CONF[0][1]
    h, z, _ = st[key]
    zin = txt(dres, 'Z0000.txt')
    hmax = txt(dres, 'H9999.txt')
    e.plot(XS, Z0A[JC] + H0A[JC], color=F.SERIES[0], lw=1.2, label='t = 0')
    e.plot(XS, z[JC] + h[JC], color=F.SERIES[1], lw=1.4, label='t = %g s' % TT)
    e.plot(XS, zin[JC] + hmax[JC], color=F.SERIES[2], lw=1.2, ls=(0, (4, 2)),
           label=T('z₀ + 期間最大の水深(H9999)', 'z₀ + maximum depth of the run (H9999)'))
    e.plot(XS, Z0A[J1 - 2], color=F.GROUND_LINE, lw=1.8, label=T('河岸の地盤', 'bank ground'))
    e.plot(XS, Z0A[JC], color=F.GROUND_LINE, lw=0.9, ls=(0, (1, 1.5)), label=T('河床', 'channel bed'))
    gap = min((zin[J1 - 2] - (zin[J1 - 1:J2] + hmax[J1 - 1:J2]).max(axis=0)).min(),
              (zin[J2] - (zin[J1 - 1:J2] + hmax[J1 - 1:J2]).max(axis=0)).min())
    ig = int(np.argmax((zin[J1 - 1:J2] + hmax[J1 - 1:J2]).max(axis=0) - zin[J1 - 2]))
    etam = (zin[J1 - 1:J2] + hmax[J1 - 1:J2]).max(axis=0)[ig]
    F.dim(e, (XS[ig] - 1.5, etam), (XS[ig] - 1.5, zin[J1 - 2][ig]), T('最小 %.3f m' % gap, 'min %.3f m' % gap),
          offset=(-6.5, 0.0), fontsize=7.5)
    e.set_xlim(0, LX)
    e.set_ylim(Z0A[JC].min() - 0.1, Z0 + BANK + 0.75)
    e.set_xlabel('x (m)')
    e.set_ylabel(T('高さ (m)', 'elevation (m)'))
    e.set_title(T('(e) 水路の中央の行の水位と河岸の高さ(sd₀ = %s)' % sdname(SD_THICK),
                  '(e) Water level on the central row and bank height (sd₀ = %s)' % sdname(SD_THICK)))
    e.legend(loc='upper center', fontsize=7, ncol=3)
    F.grid(e, axis='y')

    # (f) 判定の値(1・3・4。2 は (d)、5 は (c))
    floor = 1e-20
    groups = [(T('(1) 体積\n|Σ(z − z₀)|', '(1) volume\n|Σ(z − z₀)|'), 0, floor, TOL_SUM),
              (T('(3) 共動更新\nmax|Δsd − Δz|', '(3) co-update\nmax|Δsd − Δz|'), 2, floor, TOL_SD),
              (T('(4) 活性\n水路の\nmax|z − z₀|', '(4) activity\nchannel\nmax|z − z₀|'), 3, MIN_ACT, 1e2)]
    for g, (gname, idx, lo, hi) in enumerate(groups):
        F.rect(f, g - 0.4, lo, 0.8, hi - lo, F.BAND, zorder=0)
        ly = hi if idx < 3 else lo
        f.plot([g - 0.4, g + 0.4], [ly, ly], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2)
        for k, (key, _, _, _) in enumerate(CONF):
            x = g + (k - 0.5) * 0.3
            v = abs(vals[key][idx])
            if v == 0.0:
                f.plot(x, 2e-19, marker='v', ms=6, color=F.SERIES[k], mec='white', mew=0.6, zorder=4)
                F.note(f, x, 8e-19, T('0(厳密に 0)', '0 (exactly)'), ha='center', va='bottom', fontsize=6.5,
                       rotation=90)
                continue
            f.plot(x, v, 'o', ms=6, color=F.SERIES[k], mec='white', mew=0.6, zorder=4,
                   label=NAME[key] if g == 0 else None)
            if idx < 3:
                F.note(f, x, v * 0.4, '%.3e' % v, ha='center', va='top', fontsize=6.5, rotation=90)
            else:
                F.note(f, x, v * 2.5, '%.3e' % v, ha='center', va='bottom', fontsize=6.5, rotation=90)
    f.set_yscale('log')
    f.set_ylim(1e-19, 1e4)
    f.set_xlim(-0.6, 2.6)
    f.set_xticks(range(3))
    f.set_xticklabels([g[0] for g in groups], fontsize=7.5)
    f.set_ylabel(T('判定の値 (m・m·cell)', 'judged value (m, m·cell)'))
    f.set_title(T('(f) 判定の値(灰色が合格の範囲)', '(f) Judged values (grey: pass range)'))
    f.legend(loc='upper left', fontsize=7)
    F.grid(f, axis='y')
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
