#!/usr/bin/env python3
"""test/bldgdebris の図(事前に ./Run.sh を実行しておく)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(縦断と判定の値)・figs/bldgdebris.webp(平面分布)
  python3 Fig.py en     → en/figs/ に英語ラベル版

- setup.webp      : (a) 縦断(slope_break 地形・壁・降雨・構成 5 の初期水面)、
                   (b) 平面(四周壁・空隙率 gv = 0.6 の範囲)、(c) 破壊の倍率 a(X) のランプ
- result.webp     : 構成 1・2・4 の判定量 X の期間最大(H9999・Fd9999 の行の平均)と閾値、破壊・流動・堆積の
                   縦断分布(行の平均。流動・堆積は gv を掛けて幾何面積当たりに直す)、判定 (1)〜(3) の値と、
                   列の境を越えた瓦礫の正味の材積 N_e(判定 (3) の量)の縦断(構成 1・2・4・5)
- bldgdebris.webp : 構成 1・2・4・5 の最終状態の平面分布(破壊された家屋 wbs₀ − wbs、流動瓦礫 hbd、堆積瓦礫 wbd。
                   出力のままの面積基底)

値は save*/bldgdebris.dat(最終状態)、result*/H9999.txt・Fd9999.txt・Z0000.txt、gv.txt、bdstock_min.txt、
param*.txt から読む。判定の値は Check_bldgdebris.py と同じ式・同じ順の和で計算する(ログの値と一致する)。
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
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from mpl_toolkits.axes_grid1 import make_axes_locatable  # noqa: E402

NAMES = ('hbd', 'wbd', 'wbs', 'wbs0', 'gv0', 'gv')   # bldgdebris.dat の 6 成分の並び(developer.md §63.5)
# 構成の番号、save、result、param(構成 2′・4′・5′ と構成 3 は対照なので図にしない)
CFG = (('1', 'save', 'result', 'param.txt'),
       ('2', 'save_dw', 'result_dw', 'param_dw.txt'),
       ('4', 'save_gv', 'result_gv', 'param_gv.txt'),
       ('5', 'save_min', 'result_min', 'param_minx.txt'))
LEDGER = (T('破壊された家屋 wbs₀ − wbs', 'destroyed stock wbs₀ − wbs'),
          T('流動瓦礫 hbd', 'floating debris hbd'),
          T('堆積瓦礫 wbd', 'deposited debris wbd'))


def nml(name):
    """param ファイルの「名前 = 値」(! 以降のコメントを除く)を辞書にする。"""
    d = {}
    for line in open(os.path.join(HERE, name), encoding='utf-8'):
        line = line.split('!', 1)[0].strip()
        m = re.match(r'([A-Za-z_][\w(),:]*)\s*=\s*(.+)$', line)
        if m:
            d[m.group(1).lower()] = m.group(2).strip().strip('\'"')
    return d


def check_consts():
    """Check_bldgdebris.py の定数(NX, NY, TOL, MIN_DES, MIN_DEP, MIN_TRANSPORT)。"""
    src = open(os.path.join(HERE, 'Check_bldgdebris.py'), encoding='utf-8').read()
    c = {}
    m = re.search(r'^NX, NY = (\d+), (\d+)', src, re.M)
    c['NX'], c['NY'] = int(m.group(1)), int(m.group(2))
    c['TOL'] = float(re.search(r'^TOL = ([\d.eE+-]+)', src, re.M).group(1))
    m = re.search(r'^MIN_DES, MIN_DEP = ([\d.eE+-]+), ([\d.eE+-]+)', src, re.M)
    c['MIN_DES'], c['MIN_DEP'] = float(m.group(1)), float(m.group(2))
    c['MIN_TRANSPORT'] = float(re.search(r'^MIN_TRANSPORT = ([\d.eE+-]+)', src, re.M).group(1))
    return c


C = check_consts()
P1 = nml('param.txt')
LX, LY, NX, NY = float(P1['lx']), float(P1['ly']), int(P1['nx']), int(P1['ny'])
DX = LX / NX
XC = (np.arange(NX) + 0.5) * DX
RAIN = float(P1['prval(1:2,1)'].split(',')[1])        # mm/h
TT = float(P1['tt'])
PT = RAIN * 1e-3 / 3600.0 * TT                          # 終了時刻までの雨量 (m)


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    f.read(4)
    return p


def read_rle(f):
    """ゼロ抑制 RLE の 1 成分(developer.md §7)を 1 次元(i が速い並び)で返す。"""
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


def load_bd(save):
    with open(os.path.join(HERE, save, 'bldgdebris.dat'), 'rb') as f:
        return {k: read_rle(f) for k in NAMES}


def judge(bd):
    """Check_bldgdebris.py と同じ式・同じ順の和で、判定 (1)(2)(3) の値を返す。

    net[e - 1] = N_e は列 e と e+1 の境(x = e Δx)より東の瓦礫の量から、そこで壊れた量を引いたもの
    (閉領域で材積が保存されるので、境を越えて東へ移った正味の材積)。判定 (3) はその絶対値の最大。
    """
    hbd, wbd, wbs, wbs0, gv = (bd[k].tolist() for k in ('hbd', 'wbd', 'wbs', 'wbs0', 'gv'))
    n, nx = len(hbd), C['NX']
    total0 = sum(wbs0)
    total = sum((hbd[i] + wbd[i]) * gv[i] for i in range(n)) + sum(wbs)
    col = [sum((hbd[k] + wbd[k]) * gv[k] - (wbs0[k] - wbs[k]) for k in range(i - 1, n, nx))
           for i in range(1, nx + 1)]
    net = [sum(col[e:]) for e in range(1, nx)]
    emax = max(range(1, nx), key=lambda e: abs(net[e - 1]))
    return dict(resid=total - total0, des=total0 - sum(wbs), dep=sum(wbd[i] * gv[i] for i in range(n)),
                net=np.array(net), emax=emax, move=net[emax - 1], stock=total0)


def e1(v):
    """1e-09 を 1e-9 と書く。"""
    m, e = ('%.0e' % v).split('e')
    return '%se%d' % (m, int(e))


def grid2(a):
    return np.asarray(a).reshape(NY, NX)


def setup():
    p2 = nml('param_dw.txt')
    p5 = nml('param_minx.txt')
    z = np.loadtxt(os.path.join(HERE, 'result', 'Z0000.txt'))
    zr = z[0]                                           # 行ごとに同じ(slope_break)
    gv = np.loadtxt(os.path.join(HERE, 'gv.txt'))
    x_gv = int(np.argmax(gv[0] < 1.0)) * DX             # gv < 1 の範囲の西の端
    xb = XC[int(np.argmax(zr <= 0.0))] - 0.5 * DX       # 平坦部の西の端(遷緩点)
    st = (zr[0] - zr[1]) / DX                           # 斜面の勾配
    h0 = float(p5['h0'])
    stock = float(P1['bd_stock0'])
    stock5 = np.loadtxt(os.path.join(HERE, 'bdstock_min.txt')).max()

    fig = F.plt.figure(figsize=(11.0, 6.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], width_ratios=[1.75, 1.0], hspace=0.3, wspace=0.2)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 縦断(y 方向に一様)
    zmin = -2.0
    F.section(a, XC, zr, zmin=zmin)
    top = 14.5
    for xw in (-0.8, LX):
        F.rect(a, xw, zmin, 0.8, top - zmin, F.WALL, zorder=5)
    F.label(a, 0.6, 13.6, T('壁', 'wall'), ha='left', va='center')
    F.label(a, LX - 0.6, 13.6, T('壁', 'wall'), ha='right', va='center')
    xs, es = F.steps(XC, zr + h0)
    a.plot(xs, es, color=F.WATER_LINE, lw=1.1, ls=(0, (4, 2)), zorder=4)
    F.label(a, 31.0, h0 - 0.25, T('構成 5・5′ の初期水面(一様水深 %.1f m、降雨なし)' % h0,
                                  'initial surface of configs 5, 5′ (uniform depth %.1f m, no rain)' % h0),
            ha='left', va='top')
    for xr in (4.0, 12.0, 20.0, 36.0, 46.0, 56.0):
        zg = float(np.interp(xr, XC, zr))
        F.arrow(a, (xr, zg + 3.9), (xr, zg + 2.3), color=F.FLOW, lw=1.2)
    F.label(a, 21.0, float(np.interp(20.0, XC, zr)) + 3.9,
            T('降雨 %g mm/h(構成 1〜4。%g s で %.1f mm)' % (RAIN, TT, PT * 1e3),
              'rain %g mm/h (configs 1–4; %.1f mm in %g s)' % (RAIN, PT * 1e3, TT)), ha='left', va='bottom')
    a.plot([xb, xb], [zmin, 6.2], color=F.TEXT2, lw=0.8, ls=':', zorder=4)
    F.label(a, xb + 0.4, 6.3, T('遷緩点 x = %g m' % xb, 'slope break x = %g m' % xb), ha='left', va='bottom')
    F.label(a, 6.0, float(np.interp(6.0, XC, zr)) - 2.4, T('斜面 tanθ = %.1f' % st, 'slope tanθ = %.1f' % st),
            rotation=-np.degrees(np.arctan(st)), rotation_mode='anchor', ha='left', va='center')
    F.note(a, 28.5, 12.8, T('家屋ストック wbs₀: 構成 1〜4 は全セルに %g m³/m²、\n'
                            '構成 5・5′ は gv < 1 のセル(i ≥ %d)に %g m³/m²(既定)' % (stock, x_gv + 1, stock5),
                            'building stock wbs₀: %g m³/m² in all cells (configs 1–4);\n'
                            '%g m³/m² in the cells with gv < 1, i ≥ %d (configs 5, 5′; default)'
                            % (stock, stock5, x_gv + 1)),
           ha='left', va='top', color=F.TEXT)
    F.dim(a, (0, zmin - 1.3), (LX, zmin - 1.3), T('%g m(Δx = %g m、%d セル)' % (LX, DX, NX),
                                                 '%g m (Δx = %g m, %d cells)' % (LX, DX, NX)))
    a.set_aspect('equal')
    a.set_xlim(-2.0, LX + 2.0)
    a.set_ylim(zmin - 2.4, top + 0.3)
    a.set_xlabel('x (m)')
    a.set_ylabel('z (m)')
    a.set_title(T('(a) 縦断(y 方向に一様)', '(a) Longitudinal section (uniform in y)'))

    # (b) 平面
    cmap = LinearSegmentedColormap.from_list('terrain', ['#f6f4ef', F.GROUND, '#b3aa9a'])
    b.imshow(z, origin='lower', extent=[0, LX, 0, LY], cmap=cmap, vmin=0.0, vmax=zr.max(), interpolation='nearest')
    b.add_patch(Rectangle((x_gv, 0), LX - x_gv, LY, fill=False, hatch='////', ec=F.TEXT2, lw=0.0, zorder=2))
    F.cellgrid(b, 0, LX, 0, LY, DX, DX, lw=0.25)
    b.add_patch(Rectangle((0, 0), LX, LY, fill=False, ec=F.WALL, lw=2.4, zorder=6))
    F.label(b, xb / 2, LY / 2, T('斜面(x 方向に下る)', 'slope (falls in +x)'), ha='center', va='center')
    F.label(b, (x_gv + LX) / 2, LY / 2, T('gv = %.1f(構成 4・4′・5・5′、gv.txt)' % gv[0, -1],
                                          'gv = %.1f (configs 4, 4′, 5, 5′; gv.txt)' % gv[0, -1]),
            ha='center', va='center')
    F.label(b, LX / 2, LY + 1.0, T('四周は壁(閉領域)', 'walls on all four sides (closed domain)'),
            ha='center', va='bottom')
    F.dim(b, (0, -2.4), (LX, -2.4), '%g m' % LX)
    F.dim(b, (-2.4, 0), (-2.4, LY), '%g m' % LY, rotation=90)
    b.set_aspect('equal')
    b.set_xlim(-5.0, LX + 1.0)
    b.set_ylim(-4.6, LY + 4.6)
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 平面', '(b) Plan'))

    # (c) 破壊の倍率 a(X)(param の閾値。X は c1 で割る)
    h1, h2 = float(P1['bd_hcrit']), float(P1['bd_hcrit2'])
    f1, f2 = float(p2['bd_fcrit']), float(p2['bd_fcrit2'])
    d1, d2 = float(p5['bd_hcrit']), float(p5['bd_hcrit2'])
    assert abs(f2 / f1 - d2 / d1) < 1e-12
    r = np.linspace(0.0, 4.0, 801)
    c.plot(r, np.clip((r - 1.0) / (h2 / h1 - 1.0), 0.0, 1.0), color=F.THEORY, lw=1.4)
    c.plot(r, np.clip((r - 1.0) / (f2 / f1 - 1.0), 0.0, 1.0), color=F.THEORY, lw=1.4, ls=(0, (4, 2)))
    F.label(c, 1.6, 0.8, T('構成 1・4\n浸水深 %g〜%g mm' % (h1 * 1e3, h2 * 1e3),
                           'configs 1, 4\ndepth %g–%g mm' % (h1 * 1e3, h2 * 1e3)), ha='right', va='center')
    F.label(c, 2.45, 0.4, T('構成 2: 荷重\n%g〜%g ×10⁻⁴ m³/s²\n構成 5: 浸水深\n%g〜%g m(既定)'
                            % (f1 * 1e4, f2 * 1e4, d1, d2),
                            'config 2: load\n%g–%g ×10⁻⁴ m³/s²\nconfig 5: depth\n%g–%g m (default)'
                            % (f1 * 1e4, f2 * 1e4, d1, d2)), ha='left', va='center')
    F.grid(c)
    c.set_xlim(0.0, 4.0)
    c.set_ylim(-0.04, 1.1)
    c.set_xlabel(T('X / c₁(判定量 ÷ 第 1 閾値)', 'X / c₁ (criterion ÷ first threshold)'))
    c.set_ylabel(T('倍率 a', 'factor a'))
    c.set_title(T('(c) 破壊の倍率 a(X)', '(c) Destruction factor a(X)'))
    F.save(fig, 'setup.webp')


def result():
    stats = {num: judge(load_bd(save)) for num, save, res, prm in CFG}
    fig = F.plt.figure(figsize=(11.0, 9.6))
    gs = fig.add_gridspec(3, 4, width_ratios=[1.0, 1.0, 1.0, 1.05], height_ratios=[1.0, 1.0, 0.95],
                          hspace=0.62, wspace=0.48)
    xb = 30.0
    for col, (num, save, res, prm) in enumerate(CFG[:3]):
        p = nml(prm)
        bd = {k: grid2(v) for k, v in load_bd(save).items()}
        gvr = bd['gv'].mean(axis=0)
        top = fig.add_subplot(gs[0, col])
        if num == '2':
            x = np.loadtxt(os.path.join(HERE, res, 'Fd9999.txt')).mean(axis=0) * 1e4
            c1, c2 = float(p['bd_fcrit']) * 1e4, float(p['bd_fcrit2']) * 1e4
            ylab = T('最大荷重 X (10⁻⁴ m³/s²)', 'max. load X (10⁻⁴ m³/s²)')
            ttl = T('(b) 構成 2: 荷重判定', '(b) Config 2: load criterion')
        else:
            x = np.loadtxt(os.path.join(HERE, res, 'H9999.txt')).mean(axis=0) * 1e3
            c1, c2 = float(p['bd_hcrit']) * 1e3, float(p['bd_hcrit2']) * 1e3
            ylab = T('最大浸水深 X = h (mm)', 'max. depth X = h (mm)')
            ttl = (T('(a) 構成 1: 浸水深判定', '(a) Config 1: depth criterion') if num == '1' else
                   T('(c) 構成 4: 浸水深、gv = 0.6', '(c) Config 4: depth, gv = 0.6'))
        top.axhspan(c1, c2, color=F.WINDOW, lw=0, zorder=0, label=T('ランプ c₁〜c₂', 'ramp c₁–c₂'))
        for cc, nm in ((c1, 'c₁'), (c2, 'c₂')):
            top.axhline(cc, color=F.TEXT2, lw=0.7, ls=(0, (3, 2)), zorder=1)
            F.note(top, 1.0, cc, nm, va='bottom')
        xs, vs = F.steps(XC, x)
        top.plot(xs, vs, color=F.TEXT, lw=1.2, label=T('計算(行の平均)', 'computed, row mean'))
        if num != '2':
            fl = XC > xb
            xs2, vs2 = F.steps(XC[fl], PT / gvr[fl] * 1e3)
            top.plot(xs2, vs2, color=F.THEORY, lw=1.1, ls=(0, (1, 1.5)),
                     label=T('雨だけの水深 P t / gv', 'rain only: P t / gv'))
        top.axvline(xb, color=F.TEXT2, lw=0.6, ls=':')
        F.grid(top)
        top.set_xlim(0, LX)
        top.set_ylim(0, max(x.max(), c2) * (1.6 if num == '1' else 1.18))
        top.set_xlabel('x (m)')
        top.set_ylabel(ylab)
        top.set_title(ttl)
        if num == '1':
            top.legend(loc='upper left', frameon=True, facecolor='white', edgecolor='none', framealpha=0.9)
        elif num == '4':
            top.legend(loc='upper left', handles=top.get_legend_handles_labels()[0][2:],
                       labels=top.get_legend_handles_labels()[1][2:])

        bot = fig.add_subplot(gs[1, col])
        prof = ((bd['wbs0'] - bd['wbs']).mean(axis=0), (bd['hbd'] * bd['gv']).mean(axis=0),
                (bd['wbd'] * bd['gv']).mean(axis=0))
        for k, v in enumerate(prof):
            xs, vs = F.steps(XC, v * 1e3)
            bot.plot(xs, vs, color=F.SERIES[k], lw=1.3, label=LEDGER[k] + (T('·gv', '·gv') if k else ''))
        bot.axvline(xb, color=F.TEXT2, lw=0.6, ls=':')
        F.grid(bot)
        bot.set_xlim(0, LX)
        bot.set_ylim(0, max(v.max() for v in prof) * 1e3 * (1.75 if num == '1' else 1.25))
        bot.set_xlabel('x (m)')
        bot.set_ylabel(T('柱状材積 (mm)', 'column volume (mm)'))
        bot.set_title(T('(%s) 構成 %s: 瓦礫' % ('def'[col], num), '(%s) Config %s: debris' % ('def'[col], num)))
        if num == '1':
            bot.legend(loc='upper left', frameon=True, facecolor='white', edgecolor='none', framealpha=0.9)

    # (g) 判定 (1)〜(3) の値
    g = fig.add_subplot(gs[:2, 3])
    xs = np.arange(len(CFG))
    F.band(g, 1e-17, C['TOL'], label=T('(1) の許容 |Δ| < %s' % e1(C['TOL']), '(1) tolerance |Δ| < %s' % e1(C['TOL'])))
    lims = {}                                           # 下限の値 → 判定の番号(同じ値なら 1 本の線にまとめる)
    for key, num in (('MIN_DES', '(2)'), ('MIN_DEP', '(2)'), ('MIN_TRANSPORT', '(3)')):
        if num not in lims.setdefault(C[key], []):
            lims[C[key]].append(num)
    for v, nums in lims.items():
        g.axhline(v, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
        F.note(g, len(CFG) - 0.3, v / 1.6, T('%s の下限 %s' % (''.join(nums), e1(v)),
                                            '%s lower limit %s' % (', '.join(nums), e1(v))), ha='right', va='top')
    g.plot(xs, [stats[n]['des'] for n, *_ in CFG], ls='none', marker='o', ms=6, color=F.SERIES[0],
           label=T('(2) 破壊 Σ(wbs₀ − wbs)', '(2) destroyed Σ(wbs₀ − wbs)'))
    g.plot(xs, [stats[n]['dep'] for n, *_ in CFG], ls='none', marker='s', ms=6, color=F.SERIES[2],
           label=T('(2) 堆積 Σwbd·gv', '(2) deposited Σwbd·gv'))
    g.plot(xs, [abs(stats[n]['move']) for n, *_ in CFG], ls='none', marker='D', ms=5.5, color=F.SERIES[1],
           label=T('(3) 境を越えた量の最大 max|Nₑ|', '(3) largest net volume max|Nₑ|'))
    g.plot(xs, [abs(stats[n]['resid']) for n, *_ in CFG], ls='none', marker='^', ms=7, color=F.SERIES[3],
           label=T('(1) 材積の残差 |Δ|', '(1) volume residual |Δ|'))
    for i, (n, *_) in enumerate(CFG):
        F.note(g, i + 0.15, abs(stats[n]['resid']), '%.1e' % stats[n]['resid'], va='center')
    g.set_yscale('log')
    g.set_ylim(1e-17, 1e3)
    g.set_xlim(-0.5, len(CFG) - 0.2)
    g.set_xticks(xs)
    g.set_xticklabels([n for n, *_ in CFG])
    g.set_xlabel(T('構成', 'configuration'))
    g.set_ylabel(T('m·cell(= m³)', 'm·cell (= m³)'))
    F.grid(g, axis='y')
    g.legend(loc='center left', bbox_to_anchor=(0.0, 0.53))
    g.set_title(T('(g) 判定 (1)〜(3) の値', '(g) Checks (1)–(3)'))

    # (h)〜(k) 判定 (3) の量: 列 e と e+1 の境を越えて東へ移った正味の材積 N_e
    xe = np.arange(1, NX) * DX                         # 境の位置
    for col, (num, save, res, prm) in enumerate(CFG):
        st = stats[num]
        ax = fig.add_subplot(gs[2, col])
        sc, unit, fmt = (1.0, 'm³', '%.2f m³') if num == '5' else (1e3, '10⁻³ m³', '%.1f × 10⁻³ m³')
        lim = C['MIN_TRANSPORT'] * sc
        ax.axhspan(-lim, lim, color=F.WINDOW, lw=0, zorder=0,
                   label=T('(3) で不合格の範囲\n|Nₑ| ≤ %s m³' % e1(C['MIN_TRANSPORT']),
                           '(3) fails inside\n|Nₑ| ≤ %s m³' % e1(C['MIN_TRANSPORT'])))
        ax.axhline(0.0, color=F.TEXT2, lw=0.6)
        ax.plot(xe, st['net'] * sc, color=F.SERIES[1], lw=1.3, marker='o', ms=2.2,
                label=T('Nₑ(東向きが正)', 'Nₑ (positive: eastward)'))
        xm, vm = st['emax'] * DX, st['move'] * sc
        ax.plot([xm], [vm], ls='none', marker='D', ms=8, mfc='none', mec=F.TEXT, mew=1.2,
                label=T('|Nₑ| の最大', 'largest |Nₑ|'))
        lo, hi = min(st['net'].min() * sc, -lim), max(st['net'].max() * sc, lim)
        rng = hi - lo
        top = hi + (1.5 if num == '1' else 0.4 if vm > 0 else 0.15) * rng   # 構成 1 は凡例の場所を空ける
        ax.set_ylim(lo - (0.15 if vm > 0 else 0.4) * rng, top)
        txt = T(fmt % vm + '\n(x = %g m の境)' % xm, fmt % vm + '\n(edge at x = %g m)' % xm)
        if num in ('1', '4'):                          # 尖った山: 右に
            F.note(ax, xm + 2.8, vm, txt, ha='left', va='center')
        elif vm > 0:                                   # 右上に
            F.note(ax, xm + 3.5, vm + 0.06 * rng, txt, ha='left', va='bottom')
        else:                                          # 右下に
            F.note(ax, xm + 2.0, vm - 0.06 * rng, txt, ha='left', va='top')
        ax.axvline(xb, color=F.TEXT2, lw=0.6, ls=':')
        F.grid(ax)
        ax.set_xlim(0, LX)
        ax.set_xlabel(T('境の位置 x (m)', 'edge position x (m)'))
        ax.set_ylabel('Nₑ (%s)' % unit)
        ax.set_title(T('(%s) 構成 %s: 境を越えた量 Nₑ' % ('hijk'[col], num),
                       '(%s) Config %s: net volume Nₑ' % ('hijk'[col], num)))
        if num == '1':
            ax.legend(loc='upper left', frameon=True, facecolor='white', edgecolor='none', framealpha=0.9)
    F.save(fig, 'result.webp')
    return stats


def maps():
    cmaps = ('Blues', 'Oranges', 'Greens')
    fig, axes = F.figure(len(CFG), 3, width=11.0, height=5.4)
    for r, (num, save, res, prm) in enumerate(CFG):
        bd = {k: grid2(v) for k, v in load_bd(save).items()}
        for k, a in enumerate((bd['wbs0'] - bd['wbs'], bd['hbd'], bd['wbd'])):
            ax = axes[r, k]
            am = a * 1e3
            im = ax.imshow(np.where(am > 1e-6, am, np.nan), origin='lower', extent=[0, LX, 0, LY],
                           cmap=cmaps[k], vmin=0.0, interpolation='nearest')
            ax.add_patch(Rectangle((0, 0), LX, LY, fill=False, ec=F.WALL, lw=1.0))
            ax.axvline(30.0, color=F.TEXT2, lw=0.6, ls=':')
            cb = fig.colorbar(im, cax=make_axes_locatable(ax).append_axes('right', size='3%', pad=0.06))
            cb.ax.tick_params(labelsize=7)
            cb.set_label('mm', fontsize=8)
            ax.set_yticks([0, 10, 20])
            if r == 0:
                ax.set_title(LEDGER[k])
            if k == 0:
                ax.set_ylabel(T('構成 %s\ny (m)' % num, 'config %s\ny (m)' % num))
            if r == len(CFG) - 1:
                ax.set_xlabel('x (m)')
            else:
                ax.set_xticklabels([])
    fig.subplots_adjust(hspace=0.18, wspace=0.42)
    F.save(fig, 'bldgdebris.webp')


def main():
    setup()
    stats = result()
    maps()
    for n, s in stats.items():
        print('config %s: resid %+.3e  destroyed %.3e  deposited %.3e  max|N_e| %.3e m*cell at columns %d|%d (%s)'
              '  (stock %.4g)' % (n, s['resid'], s['des'], s['dep'], abs(s['move']), s['emax'], s['emax'] + 1,
                                  'east' if s['move'] > 0 else 'west', s['stock']))


if __name__ == '__main__':
    main()
