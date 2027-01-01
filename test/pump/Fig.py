#!/usr/bin/env python3
"""test/pump の図: 井戸揚水シンク(f_gwpump)の貯留の減少と地下の貯留の分布。

  python3 Fig.py        → figs/setup.webp(配置)・figs/storage.webp(貯留の時系列と判定の値)・
                           figs/map.webp(地下の貯留の分布と行 11 の断面)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt と data_pump/wells.txt の値から描く。結果図は ./Run.sh の結果(result/ の Log.txt・
Hg0001.txt・Hg0002.txt)を読み、解析値と判定の値は Check_pump.py と同じ定数・式で計算する。井戸ごとの
需要・実取水は、Check_pump.py と同じく Run.sh が残す画面出力 Screen.log の総括の行から読む(なければ描かない)。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_pump as C  # noqa: E402

RES = os.path.join(HERE, 'result')
NX, NY, DX = C.NX, C.NY, C.DX
L = NX * DX                              # 領域の一辺 (m)
CI, CJ = C.CENTER                        # 井戸 2 のセル (i, j)。j は北から数える
QT = C.Q1 + C.Q2                         # 総揚水量 (m3/s)


def param_value(key):
    with open(os.path.join(HERE, 'param.txt')) as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % re.escape(key), line)
            if m:
                return float(m.group(1))
    raise KeyError(key)


SD = param_value('sd0')                  # 土層厚 (m)
SY = param_value('sy0')                  # 有効間隙率
NWELL1 = sum(1 for line in open(os.path.join(HERE, 'data_pump', 'wells.txt')) if line.strip())


def log_rows():
    """Log.txt の (時刻 s, S_surf, S_grnd, S_total)(Check_pump.py と同じ読み方)。"""
    out = []
    with open(os.path.join(RES, 'Log.txt')) as f:
        head = f.readline().replace(',', ' ').split()
        i_s, i_g, i_t = head.index('S_surf(m)'), head.index('S_grnd(m)'), head.index('S_total(m)')
        for line in f:
            c = line.split()
            if not c:
                continue
            out.append((C.hms(c[0]), float(c[i_s]), float(c[i_g]), float(c[i_t])))
    return np.array(out)


def hg_map(k):
    return np.loadtxt(os.path.join(RES, 'Hg%04d.txt' % k))


def pumped_lines():
    """Screen.log の「well n: demand ... pumped ...」(Check_pump.py と同じ正規表現)。"""
    out = {}
    path = os.path.join(HERE, 'Screen.log')
    if not os.path.exists(path):
        return out
    for line in open(path):
        m = re.search(r"well (\d+): demand\s+(\S+) m3, pumped\s+(\S+) m3", line)
        if m:
            out[int(m.group(1))] = (float(m.group(2)), float(m.group(3)))
    return out


def sci(v):
    """2e-05 → 2e-5 の短い指数表記。"""
    m, e = ('%.0e' % v).split('e')
    return '%se%d' % (m, int(e))


def s_total(t):
    return C.H0 - QT * np.asarray(t, float) / C.AREA


def s_surf(t):
    return np.maximum(C.H0 - C.KS * np.asarray(t, float), 0.0)


def hg_exact(t, centre=False):
    """t ≥ h0/Ks(地表が乾いた後)の地下の貯留。中央は井戸 2 の分だけ低い。"""
    v = C.H0 - C.Q1 * t / C.AREA
    return v - C.Q2 * t / (DX * DX) if centre else v


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11, 5.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.5], height_ratios=[1.15, 1.0], wspace=0.12, hspace=0.42)
    a = fig.add_subplot(gs[:, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面
    F.rect(a, 0, 0, L, L, F.GROUND, zorder=1)
    F.cellgrid(a, 0, L, 0, L, dx=DX, dy=DX, color='white', lw=0.5)
    xc = (np.arange(NX) + 0.5) * DX
    X, Y = np.meshgrid(xc, xc)
    a.plot(X.ravel(), Y.ravel(), 'o', ms=2.4, color=F.SERIES[0], ls='none', zorder=4,
           label=T('井戸 1: 全 %d セルに等分配(計 %g m³/s)' % (NWELL1, C.Q1),
                   'well 1: shared equally by all %d cells (%g m³/s in total)' % (NWELL1, C.Q1)))
    x2, y2 = (CI - 1) * DX, L - CJ * DX
    F.rect(a, x2, y2, DX, DX, F.SERIES[1], zorder=5)
    a.plot([], [], 's', ms=7, color=F.SERIES[1], ls='none',
           label=T('井戸 2: 中央セル (%d, %d)(%s m³/s)' % (CI, CJ, sci(C.Q2)),
                   'well 2: centre cell (%d, %d) (%s m³/s)' % (CI, CJ, sci(C.Q2))))
    F.rect(a, 0, 0, L, L, 'none', ec=F.WALL, lw=2.6, zorder=6)
    F.label(a, L / 2, L + 1.6, T('四周は壁(流出なし)・地盤は平坦 z = 0', 'walls on all sides (no outflow); flat ground z = 0'),
            ha='center', va='bottom', fontsize=8)
    F.dim(a, (0, -2.2), (L, -2.2), '%g m(%d セル × Δx = %g m)' % (L, NX, DX) if not F.EN else
          '%g m (%d cells × Δx = %g m)' % (L, NX, DX))
    a.plot([0, L], [y2 + DX / 2] * 2, color=F.TEXT2, lw=0.8, ls=(0, (4, 3)), zorder=7)
    F.note(a, L + 0.6, y2 + DX / 2, T('行 %d\n(b) の断面' % CJ, 'row %d\nsection (b)' % CJ), va='center', fontsize=7.5)
    a.set_xlim(-1.5, L + 6.5)
    a.set_ylim(-4.6, L + 4.2)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.legend(loc='upper center', bbox_to_anchor=(0.45, -0.1), ncol=1, handletextpad=0.4)
    a.set_title(T('(a) 平面(21 × 21 セル)', '(a) Plan (21 × 21 cells)'))

    # (b) 横断(行 CJ)
    ztop, zbot = 0.0, -SD
    F.rect(b, 0, zbot, L, SD, F.GROUND, zorder=1)
    b.plot([0, L], [zbot, zbot], color=F.GROUND_LINE, lw=1.0, zorder=3)
    b.plot([0, L], [ztop, ztop], color=F.GROUND_LINE, lw=0.9, zorder=3)
    hw = C.H0
    F.rect(b, 0, ztop, L, hw, F.WATER, zorder=2)
    b.plot([0, L], [hw, hw], color=F.WATER_LINE, lw=1.2, zorder=4)
    for x in (0.0, L):
        b.plot([x, x], [zbot, 0.32], color=F.WALL, lw=3.0, zorder=6, solid_capstyle='butt')
    for x in xc:                                    # 井戸 1(全セル)
        b.plot([x, x], [-0.78, 0.0], color=F.SERIES[0], lw=0.9, zorder=5)
    b.plot([xc[CI - 1]] * 2, [-0.78, 0.0], color=F.SERIES[1], lw=3.2, zorder=5.5)
    F.arrow(b, (xc[CI - 1], 0.06), (xc[CI - 1], 0.27), color=F.SERIES[1], lw=1.6)
    for x in (xc[12], xc[14], xc[16], xc[18]):
        F.arrow(b, (x, 0.06), (x, 0.2), color=F.SERIES[0], lw=1.0)
    for x in (xc[1], xc[3], xc[5], xc[7]):
        F.arrow(b, (x, 0.04), (x, -0.22), color=F.FLOW, lw=1.2)
    F.label(b, xc[1] - 0.6, -0.33, T('浸透 $K_s$ = %s m/s(ψ = 0 で一定)' % sci(C.KS),
                                    'infiltration $K_s$ = %s m/s (constant, ψ = 0)' % sci(C.KS)), ha='left', va='center')
    F.label(b, xc[CI - 1] - 0.8, 0.27, T('井戸 2(中央セル)', 'well 2 (centre cell)'), ha='right', va='center')
    F.label(b, xc[15], 0.27, T('井戸 1(全セルに等分配)', 'well 1 (shared by all cells)'), ha='center', va='center')
    F.label(b, 1.0, 0.12, T('地表の水 $h_0$ = %g m(初期)' % C.H0, 'surface water $h_0$ = %g m (initial)' % C.H0),
            ha='left', va='center')
    F.label(b, 1.0, -0.62, T('土層 厚さ %g m・有効間隙率 %g(容量 %g m)。初めは空。\n井戸は土層の貯留から汲む'
                             % (SD, SY, SD * SY),
                             'soil %g m thick, specific yield %g (capacity %g m); empty at first.\n'
                             'The wells pump from the soil storage' % (SD, SY, SD * SY)),
            ha='left', va='center')
    F.dim(b, (L + 1.4, zbot), (L + 1.4, ztop), '%g m' % SD, offset=(1.4, 0), fontsize=7.5)
    b.set_xlim(-1.0, L + 4.5)
    b.set_ylim(-1.12, 0.38)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('高さ (m)', 'height (m)'))
    b.set_title(T('(b) 横断(行 %d。地表の水の厚さは誇張)' % CJ, '(b) Cross-section (row %d; water layer exaggerated)' % CJ))

    # (c) 水の経路
    c.set_xlim(0, 1)
    c.set_ylim(0, 1)
    c.axis('off')
    boxes = (
        (0.00, T('地表の水 $S_{surf}$', 'surface water $S_{surf}$'), T('初期 $h_0$ = %g m' % C.H0, 'initially $h_0$ = %g m' % C.H0), F.WATER),
        (0.37, T('地下の貯留 $S_{grnd}$', 'subsurface $S_{grnd}$'),
         T('容量 sd × sy = %g m' % (SD * SY), 'capacity sd·sy = %g m' % (SD * SY)), F.GROUND),
        (0.74, T('系外', 'outside'), T('井戸の取水だけが出る', 'pumped water only'), 'white'),
    )
    for x0, t1, t2, col in boxes:
        F.rect(c, x0, 0.42, 0.26, 0.4, col, ec=F.GROUND_LINE, lw=0.9)
        c.text(x0 + 0.13, 0.67, t1, ha='center', va='center', fontsize=9, color=F.TEXT)
        c.text(x0 + 0.13, 0.53, t2, ha='center', va='center', fontsize=7.5, color=F.TEXT2)
    F.arrow(c, (0.265, 0.62), (0.365, 0.62), color=F.FLOW)
    F.arrow(c, (0.635, 0.62), (0.735, 0.62), color=F.FLOW)
    c.text(0.315, 0.86, T('浸透 $K_s$\n(%g s で乾く)' % (C.H0 / C.KS), 'infiltration $K_s$\n(dry after %g s)' % (C.H0 / C.KS)),
           ha='center', va='bottom', fontsize=8, color=F.TEXT)
    c.text(0.685, 0.86, T('井戸 1 + 井戸 2\n$Q$ = %g m³/s' % QT, 'well 1 + well 2\n$Q$ = %g m³/s' % QT),
           ha='center', va='bottom', fontsize=8, color=F.TEXT)
    F.note(c, 0.0, 0.34, T('閉じた領域: $S_{total} = S_{surf} + S_{grnd} = h_0 - Q\\,t/A$($A$ = %g m²)。\n'
                           '井戸は初めから地下から汲む(浸透した水がすぐに貯留になる)' % C.AREA,
                           'closed domain: $S_{total} = S_{surf} + S_{grnd} = h_0 - Q\\,t/A$ ($A$ = %g m²).\n'
                           'The wells pump from the subsurface from the start\n(infiltrated water is stored at once)'
                           % C.AREA), fontsize=8.5, va='top')
    c.set_title(T('(c) 水の経路', '(c) Water path'))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果図 1: 貯留の時系列と判定の値
def judged(lg):
    """Check_pump.py の判定の値: (名前, 値, 許容)。"""
    t, ss, st = lg[:, 0], lg[:, 1], lg[:, 3]
    items = [
        (T('1 S_total(全行、相対)', '1 S_total (all rows, relative)'),
         float(np.max(np.abs(st - s_total(t)) / s_total(t))), C.RTOL),
        (T('2 S_surf(全行、m)', '2 S_surf (all rows, m)'),
         float(np.max(np.abs(ss - s_surf(t)))), 1e-12),
    ]
    hg = hg_map(2)
    want = hg_exact(C.T_END)
    mask = np.ones_like(hg, bool)
    mask[CJ - 1, CI - 1] = False
    items.append((T('3 Hg 中央以外(3600 s、m)', '3 Hg off the centre (3600 s, m)'),
                  float(np.max(np.abs(hg[mask] - want))), C.HG_ATOL))
    items.append((T('4 Hg 中央(3600 s、m)', '4 Hg centre (3600 s, m)'),
                  float(abs(hg[CJ - 1, CI - 1] - hg_exact(C.T_END, True))), C.HG_ATOL))
    pumped = pumped_lines()
    for k, q in ((1, C.Q1), (2, C.Q2)):
        if k in pumped:
            d, p = pumped[k]
            v = max(abs(d - q * C.T_END) / (q * C.T_END), abs(p - d) / d)
            items.append((T('%d 井戸 %d の実取水・需要(相対)' % (4 + k, k), '%d well %d pumped, demand (rel.)' % (4 + k, k)),
                          float(v), 1e-4))
    return items


def storage():
    lg = log_rows()
    t = lg[:, 0]
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.3, gridspec_kw=dict(width_ratios=[1.3, 1.0], wspace=0.7))
    tt = np.linspace(0, C.T_END, 361)
    a.plot(tt, s_total(tt), color=F.THEORY, lw=1.0, label=T('解析値', 'analytical'))
    a.plot(tt, s_surf(tt), color=F.THEORY, lw=1.0)
    a.plot(tt, s_total(tt) - s_surf(tt), color=F.THEORY, lw=1.0)
    for k, key, col, ms in ((1, T('地表 S_surf', 'surface S_surf'), F.SERIES[0], 5),
                            (2, T('地下 S_grnd', 'subsurface S_grnd'), F.SERIES[1], 4),
                            (3, T('合計 S_total', 'total S_total'), F.SERIES[2], 8)):
        a.plot(t, lg[:, k], 'o', ms=ms, color=col, mec='white', mew=0.6, ls='none', label=key, zorder=8 - k)
    a.axvline(C.H0 / C.KS, color=F.TEXT2, lw=0.7, ls=(0, (3, 3)))
    F.note(a, C.H0 / C.KS + 60, 0.0035, T('地表が乾く\n$h_0/K_s$ = %g s' % (C.H0 / C.KS),
                                         'surface dry\n$h_0/K_s$ = %g s' % (C.H0 / C.KS)), va='bottom')
    F.note(a, 1250, 0.022, T('500 s からは S_grnd = S_total\n(大きい丸の中の小さい点)',
                             'from 500 s on, S_grnd = S_total\n(small dots inside the large circles)'), va='center')
    F.note(a, 1500, 0.044, T('傾き $-Q/A$ = %.3g m/s' % (-QT / C.AREA), 'slope $-Q/A$ = %.3g m/s' % (-QT / C.AREA)),
           va='bottom')
    a.set_xlim(0, C.T_END)
    a.set_ylim(0, 0.058)
    a.set_xlabel(T('時刻 t (s)', 'time t (s)'))
    a.set_ylabel(T('領域平均の水量 (m)', 'domain-mean water (m)'))
    F.grid(a)
    a.legend(loc='lower right', bbox_to_anchor=(1.0, 0.07))
    a.set_title(T('(a) 貯留(Log.txt)と解析値', '(a) Storage (Log.txt) and analytical values'))

    items = judged(lg)
    y = np.arange(len(items))[::-1]
    floor = 1e-17
    for yi, (name, v, tol) in zip(y, items):
        b.plot([tol, tol], [yi - 0.3, yi + 0.3], color=F.THEORY, lw=2.0)
        b.plot([max(v, floor)], [yi], 'o', ms=6, color=F.SERIES[0], mec='white', mew=0.6, zorder=5)
        if v == 0:
            F.note(b, floor * 2.2, yi, T('0(一致)', '0 (exact)'), va='center', fontsize=7.5)
    b.plot([], [], color=F.THEORY, lw=2.0, label=T('許容', 'tolerance'))
    b.plot([], [], 'o', ms=6, color=F.SERIES[0], ls='none', label=T('判定の値', 'value'))
    b.set_xscale('log')
    b.set_xlim(floor / 2, 1e-1)
    b.set_ylim(-0.7, len(items) - 0.3)
    b.set_yticks(y)
    b.set_yticklabels([it[0] for it in items], fontsize=8)
    b.set_xlabel(T('ずれ(相対または m)', 'deviation (relative or m)'))
    F.grid(b, 'x')
    b.legend(loc='upper right')
    b.set_title(T('(b) 判定の値と許容', '(b) Criterion values and tolerances'))
    F.save(fig, 'storage.webp')
    print('S_total(end) = %.15f, analytical %.15f' % (lg[-1, 3], s_total(C.T_END)))
    for name, v, tol in items:
        print('  %-50s %.3e (tol %.0e)' % (name, v, tol))


# ---------------------------------------------------------------- 結果図 2: 地下の貯留
def hgmap():
    h1, h2 = hg_map(1), hg_map(2)
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.4, gridspec_kw=dict(width_ratios=[1.0, 1.35], wspace=0.3))
    im = a.imshow(h2, origin='upper', extent=[0, L, 0, L], cmap='Blues', vmin=0.0, vmax=0.032)
    x2, y2 = (CI - 1) * DX, L - CJ * DX
    F.rect(a, x2, y2, DX, DX, 'none', ec=F.SERIES[1], lw=1.6, zorder=5)
    F.label(a, x2 + DX + 0.8, y2 + DX + 1.2, T('井戸 2 のセル %.4f m' % h2[CJ - 1, CI - 1],
                                               'well 2 cell %.4f m' % h2[CJ - 1, CI - 1]), ha='left', va='bottom')
    F.label(a, 1.2, 1.2, T('ほかのセル %.4f m' % h2[0, 0], 'other cells %.4f m' % h2[0, 0]), ha='left', va='bottom')
    cb = fig.colorbar(im, ax=a, shrink=0.85)
    cb.set_label(T('Hg (m)(柱状換算水深)', 'Hg (m) (column-equivalent depth)'))
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 地下の貯留 Hg(3600 s)', '(a) Subsurface storage Hg (3600 s)'))

    xc = (np.arange(NX) + 0.5) * DX
    for k, h, tk, col in ((1, h1, 1800.0, F.SERIES[0]), (2, h2, C.T_END, F.SERIES[1])):
        xs, vs = F.steps(xc, h[CJ - 1, :])
        b.plot(xs, vs, color=col, lw=1.6, label=T('計算 %g s(Hg%04d.txt)' % (tk, k), 'computed %g s (Hg%04d.txt)' % (tk, k)))
        ex = np.full(NX, hg_exact(tk))
        ex[CI - 1] = hg_exact(tk, True)
        xs, vs = F.steps(xc, ex)
        b.plot(xs, vs, color=F.THEORY, lw=0.9, ls=(0, (4, 3)), label=T('解析値', 'analytical') if k == 1 else None)
    xm = xc[CI - 1]
    drop = C.Q2 * C.T_END / (DX * DX)
    F.dim(b, (xm + 3.2, hg_exact(C.T_END, True)), (xm + 3.2, hg_exact(C.T_END)), '', color=F.TEXT2)
    F.label(b, xm + 4.0, (hg_exact(C.T_END, True) + hg_exact(C.T_END)) / 2,
            T('$Q_2 t/\\Delta x^2$ = %.3f m' % drop, '$Q_2 t/\\Delta x^2$ = %.3f m' % drop), ha='left', va='center')
    F.note(b, 1.0, 0.0418, T('ほかのセル: $h_0 - Q_1 t/A$(井戸 1 の等分配)。\n側方流がないので、中央の低下は隣へ広がらない',
                             'other cells: $h_0 - Q_1 t/A$ (well 1 shared equally).\n'
                             'Without lateral flow, the drop at the centre does not spread'), fontsize=7.5, va='bottom')
    b.set_xlim(0, L)
    b.set_ylim(0, 0.048)
    b.set_xlabel(T('x (m)(行 %d)' % CJ, 'x (m) (row %d)' % CJ))
    b.set_ylabel('Hg (m)')
    F.grid(b)
    hs, ls = b.get_legend_handles_labels()
    order = [0, 2, 1]
    b.legend([hs[i] for i in order], [ls[i] for i in order], loc='lower left', ncol=1)
    b.set_title(T('(b) 行 %d の Hg と解析値(表示は 4 桁)' % CJ, '(b) Hg along row %d and analytical values (4 decimals shown)' % CJ))
    F.save(fig, 'map.webp')


if __name__ == '__main__':
    setup()
    storage()
    hgmap()
