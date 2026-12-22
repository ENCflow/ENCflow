#!/usr/bin/env python3
"""test/conduit の図: 管路連続体層(f_gwconduit)の解析平衡と全結合の対称性。

  python3 Fig.py        → figs/setup.webp(配置)・figs/equilibrium.webp(模式実験 A)・
                          figs/lateral.webp(模式実験 B・C)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param.txt・param_lat.txt・param_latgw.txt・data_conduit/inlet.txt)から描く。
equilibrium.webp は ./Run.sh の結果(result/Log.txt)を読み、検定(Check_conduit.py)と同じ平衡値・
許容と比べる。lateral.webp は ./Run_lat.sh の結果(result_lat/・result_latgw/)を読む。Run.sh は
B・C を回さないので、result_lat/ がなければ lateral.webp は描かずに知らせる。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Check_conduit import H0, CAP, HGC_EQ, H_EQ, ATOL_LOG, read_log  # noqa: E402


def nml(fname, key):
    """param ファイルの `key = 値` の値(注釈を除いた最初の出現)。"""
    with open(os.path.join(HERE, fname), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^\s,!]+)' % re.escape(key), line.split('!')[0])
            if m:
                return m.group(1).strip('\'"')
    raise KeyError(key)


def num(fname, key):
    return float(nml(fname, key))


PA, PB, PC = 'param.txt', 'param_lat.txt', 'param_latgw.txt'
LX, NX = num(PA, 'lx'), int(num(PA, 'nx'))
DX = LX / NX
DEPTH, SY = num(PA, 'gwc_depth'), num(PA, 'gwc_sy')
SLOT_A, SLOT_B = num(PA, 'gwc_slot_sy'), num(PB, 'gwc_slot_sy')
N_A = num(PA, 'gwc_inlet')                     # 一様な枡密度 (個/m2)
CW, CO = num(PA, 'gwc_cw'), num(PA, 'gwc_co')
SD0 = num(PB, 'sd0')
KSV, LEAK = num(PB, 'gw_ksv_mmh'), num(PB, 'gwc_leak_mmh')
CND, EPS_H = num(PB, 'gwc_cnd_m2s'), num(PB, 'gwc_eps_h')
GW_DIAG = num(PC, 'gw_diagratio')
INLET = np.loadtxt(os.path.join(HERE, 'data_conduit', nml(PB, 'fn_gwc_inlet')))
ZB = num(PA, 'z0') - DEPTH                       # 管底(水頭の底)
ZCROWN = ZB + CAP / SY                           # 管頂(満管の水頭)
T_FULL = ((H0 - CAP) ** -0.5 - H0 ** -0.5) * 2.0 / (N_A * CW)   # 堰の式の解析解で満管(h = h0 − c)になる時刻


def h_weir(t):
    """不圧の間(堰の式)の地表水深の解析解: dh/dt = −N c_w h^{3/2}。"""
    return (H0 ** -0.5 + N_A * CW * np.asarray(t, float) / 2.0) ** -2


def plan(ax, inlet, title, text, probe=False, fill=True):
    """平面: 21 × 21 セルの閉領域、一様湛水、枡の密度(fill なら枡のセルを塗る)。"""
    F.rect(ax, 0, 0, LX, LX, F.WATER)
    ny, nx = inlet.shape
    for j in range(ny):
        for i in range(nx):
            if inlet[j, i] > 0:
                if fill:
                    F.rect(ax, i * DX, (ny - 1 - j) * DX, DX, DX, F.WINDOW, ec=F.GROUND_LINE, lw=0.4, zorder=2)
                ax.plot([(i + 0.5) * DX], [(ny - 1 - j + 0.5) * DX], marker='s', ms=1.8, color=F.WALL,
                        ls='none', zorder=4)
    F.cellgrid(ax, 0, LX, 0, LX, DX, DX, color='white', lw=0.4)
    F.rect(ax, 0, 0, LX, LX, 'none', ec=F.WALL, lw=2.2, zorder=5)
    if probe:
        F.probe(ax, LX / 2, LX / 2)
        ax.annotate(T('中心のセル(被圧の判定)', 'centre cell (pressurized?)'), xy=(LX / 2, LX / 2),
                    xytext=(3.0, LX / 2 + 9), fontsize=8, color=F.TEXT, ha='left', va='bottom',
                    bbox=dict(fc='white', ec='none', pad=0.6, alpha=0.85),
                    arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    F.dim(ax, (0, -3.0), (LX, -3.0), '%g m(%d セル、Δx = %g m)' % (LX, NX, DX) if not F.EN
          else '%g m (%d cells, Δx = %g m)' % (LX, NX, DX))
    F.note(ax, LX / 2, LX + 1.2, text, ha='center', va='bottom')
    ax.set_xlim(-2, LX + 2)
    ax.set_ylim(-6, LX + 7)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title)


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], width_ratios=[1.0, 1.0, 1.25], hspace=0.32, wspace=0.22)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    d = fig.add_subplot(gs[0, 2])
    c = fig.add_subplot(gs[1, :])

    plan(a, np.full_like(INLET, N_A), T('(a) 模式実験 A の平面', '(a) Plan of experiment A'),
         T('枡は全セルに一様 N = %g 個/m²\n四周は壁、初期は一様な湛水 h₀ = %g m' % (N_A, H0),
           'inlets uniform in all cells, N = %g per m²\nwalls on all sides, uniform ponding h₀ = %g m' % (N_A, H0)),
         fill=False)
    nb = INLET[INLET > 0].max()
    plan(b, INLET, T('(b) 模式実験 B・C の平面', '(b) Plan of experiments B and C'),
         T('枡は中心の 3 × 3 セルだけ\nN = %g 個/m²(data_conduit/inlet.txt)' % nb,
           'inlets only in the central 3 × 3 cells\nN = %g per m² (data_conduit/inlet.txt)' % nb), probe=True)

    # (c) 鉛直の模式断面(横は模式。縦は m)
    x0, x1 = 0.0, 10.0
    c.fill_between([x0, x1], -2.45, 0.0, color=F.GROUND, lw=0, zorder=1)
    c.plot([x0, x1], [0, 0], color=F.GROUND_LINE, lw=0.9, zorder=3)
    F.rect(c, x0, 0.0, x1 - x0, H0, F.WATER, zorder=2)
    c.plot([x0, x1], [H0, H0], color=F.WATER_LINE, lw=1.2, zorder=4)
    # 土層(B・C)
    c.plot([5.0, x1], [-SD0, -SD0], color=F.GROUND_LINE, lw=0.8, ls=(0, (4, 2)), zorder=3)
    F.label(c, 7.5, -SD0 / 2, T('土層 %g m(B・C。Green-Ampt の浸透 %g mm/h)' % (SD0, KSV),
                                 'soil layer %g m (B, C; Green-Ampt infiltration %g mm/h)' % (SD0, KSV)),
            ha='center', va='center')
    F.label(c, 1.65, -0.13, T('A: 不浸透の地表(土層なし)', 'A: impervious surface (no soil layer)'),
            ha='left', va='center')
    # 管路層(管底 ZB 〜 管頂 ZCROWN)と疑似スロット
    F.rect(c, 1.0, ZB, 8.0, ZCROWN - ZB, '#f4f1ea', ec=F.GROUND_LINE, lw=0.8, zorder=2)
    F.rect(c, 1.0, ZB, 8.0, (ZCROWN - ZB) * 0.55, F.WATER, zorder=2.5)
    c.plot([1.0, 9.0], [ZB + (ZCROWN - ZB) * 0.55] * 2, color=F.WATER_LINE, lw=1.0, zorder=3)
    c.plot([4.2, 4.2], [ZCROWN, 0.0], color=F.WATER_LINE, lw=1.0, ls=(0, (2, 2)), zorder=3)
    F.note(c, 4.32, -0.78,
           T('満管の後は疑似スロットで\n被圧の水頭を表す', 'after filling, a pseudo slot\ncarries the confined head'),
           ha='left', va='center')
    F.label(c, 2.9, ZB + 0.18, T('管路層(連続体)。貯留 h_gc、容量 c = %g m' % CAP,
                                  'conduit layer (continuum): storage h_gc, capacity c = %g m' % CAP),
            ha='center', va='bottom')
    # 交換の矢印
    F.arrow(c, (1.5, H0 - 0.02), (1.5, ZCROWN + 0.02), color=F.FLOW)
    F.label(c, 1.65, -0.5, T('枡: 不圧は堰の式、\n満管はオリフィスの式',
                             'inlets: weir law while unconfined,\norifice law when full'),
            ha='left', va='center')
    F.arrow(c, (7.0, -SD0 - 0.02), (7.0, ZCROWN + 0.02), color=F.FLOW)
    F.arrow(c, (7.3, ZCROWN + 0.02), (7.3, -SD0 - 0.02), color=F.FLOW)
    F.label(c, 7.45, (ZCROWN - SD0) / 2, T('漏水・浸入水 %g mm/h\n(B・C)' % LEAK, 'leakage / inflow %g mm/h\n(B, C)' % LEAK),
            ha='left', va='center')
    F.arrow(c, (6.2, ZB + 0.38), (8.6, ZB + 0.38), color=F.FLOW)
    F.label(c, 7.4, ZB + 0.52, T('側方: √ 則(B・C)', 'lateral: √ law (B, C)'), ha='center', va='bottom')
    F.dim(c, (9.5, 0.0), (9.5, ZB), T('埋設深 %g m' % DEPTH, 'depth %g m' % DEPTH), offset=(0.0, 0.0))
    F.dim(c, (0.6, ZB), (0.6, ZCROWN), T('管高 c/s_y = %g m' % (CAP / SY), 'height c/s_y = %g m' % (CAP / SY)),
          rotation=90)
    F.note(c, x1 - 0.1, H0 + 0.04, T('地表水 h₀ = %g m(z = 0 の平坦な地盤)' % H0,
                                      'surface water h₀ = %g m (flat ground z = 0)' % H0), ha='right', va='bottom')
    c.set_xlim(0, 10.6)
    c.set_ylim(-2.45, 0.45)
    c.set_xticks([])
    c.spines['bottom'].set_visible(False)
    c.set_ylabel(T('標高 (m)', 'elevation (m)'))
    c.set_title(T('(c) 鉛直の模式断面(横は模式)。管底 z_b = −%g m、管頂 z_b + c/s_y = %g m'
                  % (DEPTH, ZCROWN),
                  '(c) Schematic vertical section (horizontal not to scale). Bottom z_b = −%g m, crown z_b + c/s_y = %g m'
                  % (DEPTH, ZCROWN)))

    # (d) 水頭の折れ線と、A の平衡(地表水位の線との交点)
    g = np.linspace(0.0, 0.07, 701)

    def head(hgc, slot):
        return np.where(hgc <= CAP, ZB + hgc / SY, ZCROWN + (hgc - CAP) / slot)

    d.plot(g, head(g, SLOT_A), color=F.SERIES[0], lw=1.4, label=T('管路の水頭 H(A: s_slot = %g)' % SLOT_A,
                                                                   'conduit head H (A: s_slot = %g)' % SLOT_A))
    d.plot(g, head(g, SLOT_B), color=F.SERIES[1], lw=1.4, ls=(0, (5, 2)),
           label=T('管路の水頭 H(B・C: s_slot = %g)' % SLOT_B, 'conduit head H (B, C: s_slot = %g)' % SLOT_B))
    d.plot(g, H0 - g, color=F.THEORY, lw=1.0, ls=(0, (2, 2)),
           label=T('A の地表水位 h₀ − h_gc(閉領域で一様)', 'surface level in A, h₀ − h_gc (closed, uniform)'))
    d.plot([HGC_EQ], [H_EQ], marker='o', ms=6, color=F.THEORY, mec='white', ls='none', zorder=6)
    d.annotate(T('A の平衡 h_gc = 51.1/1001 m', 'equilibrium of A, h_gc = 51.1/1001 m'), xy=(HGC_EQ, H_EQ),
               xytext=(0.046, -0.32), fontsize=8, color=F.TEXT, ha='right', va='center',
               arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.7))
    d.axvline(CAP, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
    F.note(d, CAP - 0.0008, -1.3, T('容量 c', 'capacity c'), ha='right', va='center')
    F.note(d, 0.012, -1.93, T('不圧: H = z_b + h_gc/s_y', 'unconfined: H = z_b + h_gc/s_y'), ha='left', va='center')
    F.note(d, 0.0485, -0.8, T('被圧:\nH = z_b + c/s_y + (h_gc − c)/s_slot', 'confined:\nH = z_b + c/s_y + (h_gc − c)/s_slot'),
           ha='right', va='center')
    d.set_xlim(0, 0.07)
    d.set_ylim(-2.1, 1.05)
    d.set_xlabel(T('管路層の貯留 h_gc (m)', 'conduit storage h_gc (m)'))
    d.set_ylabel(T('水頭・水位 (m)', 'head / level (m)'))
    d.legend(loc='upper left', fontsize=7.2)
    F.grid(d)
    d.set_title(T('(d) 水頭の折れ線と平衡', '(d) Piecewise head and equilibrium'))
    F.save(fig, 'setup.webp')


def equilibrium():
    rows = np.array(read_log(os.path.join(HERE, 'result')))
    t, ss, sg, st = rows.T
    fig, ax = F.figure(1, 3, width=11.0, height=3.9, gridspec_kw=dict(wspace=0.34))
    a, b, c = ax

    tt = np.linspace(0.0, T_FULL, 300)
    a.plot(tt, h_weir(tt), color=F.THEORY, lw=1.0, label=T('堰の式の解析解(不圧の間)', 'weir-law solution (unconfined)'))
    a.plot(tt, H0 - h_weir(tt), color=F.THEORY, lw=1.0)
    a.axhline(H_EQ, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('解析平衡 h_eq・h_gc,eq', 'analytical equilibrium'))
    a.axhline(HGC_EQ, color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    a.plot(t, ss, 'o', ms=4, color=F.SERIES[0], label=T('地表 S_surf', 'surface S_surf'))
    a.plot(t, sg, 's', ms=3.6, color=F.SERIES[1], label=T('管路層 S_grnd', 'conduit S_grnd'))
    a.plot(t, st, '^', ms=3.6, color=F.SERIES[2], label=T('合計 S_total', 'total S_total'))
    a.axvline(T_FULL, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
    F.note(a, T_FULL - 2, 0.075, T('満管\n%.1f s' % T_FULL, 'full\n%.1f s' % T_FULL), ha='right', va='center')
    a.set_xlim(0, t[-1])
    a.set_ylim(-0.003, 0.108)
    a.set_xlabel('t (s)')
    a.set_ylabel(T('領域平均の水深 (m)', 'domain-mean depth (m)'))
    a.legend(loc='lower right', fontsize=7)
    F.grid(a)
    a.set_title(T('(a) Log の貯留の時系列', '(a) Storage in Log'))

    floor = 1e-17
    F.band(b, floor, ATOL_LOG, label=T('許容 1e-13(項目 A2〜A4)', 'tolerance 1e-13 (items A2–A4)'))
    b.semilogy(t, np.maximum(np.abs(ss - H_EQ), floor), 'o-', ms=4, lw=0.9, color=F.SERIES[0],
               label='|S_surf − h_eq|')
    b.semilogy(t, np.maximum(np.abs(sg - HGC_EQ), floor), 's-', ms=3.6, lw=0.9, color=F.SERIES[1],
               label='|S_grnd − h_gc,eq|')
    b.semilogy(t, np.maximum(np.abs(st - H0), floor), '^-', ms=3.6, lw=0.9, color=F.SERIES[2],
               label='|S_total − h₀|')
    F.note(b, 3, 2.2e-17, T('0 は下端に描く', 'zero drawn at the bottom'), va='bottom')
    b.set_xlim(0, t[-1])
    b.set_ylim(floor * 0.6, 0.2)
    b.set_xlabel('t (s)')
    b.set_ylabel(T('平衡値からの差 (m)', 'difference from equilibrium (m)'))
    b.legend(loc='center left', fontsize=7, bbox_to_anchor=(0.0, 0.5))
    F.grid(b)
    b.set_title(T('(b) 平衡値・初期値からの差', '(b) Distance to the equilibrium'))

    ph = t < T_FULL
    rel = (ss[ph] - h_weir(t[ph])) / h_weir(t[ph])
    c.plot(t[ph], rel * 1e4, 'o-', ms=4, lw=0.9, color=F.SERIES[0])
    c.axhline(0.0, color=F.THEORY, lw=0.9)
    c.set_xlim(0, t[-1])
    c.set_xlabel('t (s)')
    c.set_ylabel(T('(S_surf − 解析解) / 解析解 (×10⁻⁴)', '(S_surf − solution) / solution (×10⁻⁴)'))
    F.note(c, t[-1] * 0.97, rel.min() * 1e4 * 0.12, T('判定しない。陽解法の\n時間の 1 次の誤差(dt = 0.05 s)',
                                                  'not judged: first-order time\nerror of the explicit step (dt = 0.05 s)'),
           ha='right', va='top')
    F.grid(c)
    c.set_title(T('(c) 不圧の間の堰の式の解析解との差', '(c) Against the weir-law solution'))
    F.save(fig, 'equilibrium.webp')
    print('A: end S_surf %.14f (h_eq %.14f), S_grnd %.14f (hgc_eq %.14f), max|S_total-h0| %.1e, '
          'weir-phase rel diff min %.2e, t_full %.2f s' % (ss[-1], H_EQ, sg[-1], HGC_EQ, np.abs(st - H0).max(),
                                                       rel.min(), T_FULL))


def lateral():
    rb, rc = os.path.join(HERE, 'result_lat'), os.path.join(HERE, 'result_latgw')
    if not (os.path.isdir(rb) and os.path.isdir(rc)):
        print('lateral.webp: result_lat/ or result_latgw/ not found (run ./Run_lat.sh first)')
        return
    k = 2                                        # Check_conduit.py B と同じ最終の出力(120 s)
    gb = np.loadtxt(os.path.join(rb, 'Hgc%04d.txt' % k))
    hb = np.loadtxt(os.path.join(rb, 'H%04d.txt' % k))
    gc = np.loadtxt(os.path.join(rc, 'Hgc%04d.txt' % k))
    hc = np.loadtxt(os.path.join(rc, 'H%04d.txt' % k))
    fig = F.plt.figure(figsize=(11.0, 4.4))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.25], wspace=0.28)
    ext = [0, LX, 0, LX]
    n = gb.shape[0]
    jc = n // 2
    for col, (arr, title, lab) in enumerate((
            (gb, T('(a) B の管路層の貯留 Hgc(120 s)', '(a) B: conduit storage Hgc (120 s)'), 'Hgc (m)'),
            (hb, T('(b) B の地表水深 H(120 s)', '(b) B: surface depth H (120 s)'), 'H (m)'))):
        ax = fig.add_subplot(gs[0, col])
        im = ax.imshow(arr, extent=ext, cmap='Blues', interpolation='nearest', aspect='equal')
        if col == 0:
            xc = (np.arange(n) + 0.5) * DX
            ax.contour(xc, xc[::-1], arr, levels=[CAP], colors=[F.WALL], linewidths=0.9)
            ax.set_ylabel('y (m)')
        ax.plot([LX / 2], [LX / 2], marker='+', ms=7, color=F.WALL, mew=1.0)
        cb = fig.colorbar(im, ax=ax, orientation='horizontal', fraction=0.05, pad=0.17)
        cb.set_label(lab)
        cb.ax.tick_params(labelsize=7.5)
        ax.set_xlabel('x (m)')
        ax.set_title(title)

    ax = fig.add_subplot(gs[0, 2])
    r_ax = np.arange(n - jc) * DX
    r_dg = np.arange(n - jc) * DX * np.sqrt(2.0)
    ax.axhline(CAP, color=F.TEXT2, lw=0.7, ls=(0, (1, 2)))
    F.note(ax, 9.0, CAP + 0.0006, T('容量 c', 'capacity c'), ha='left', va='bottom')
    ax.plot(r_ax, gb[jc, jc:], 'o-', ms=4, lw=1.0, color=F.SERIES[0], label=T('B: 軸の向き', 'B: along the axis'))
    ax.plot(r_dg, [gb[jc - m, jc + m] for m in range(n - jc)], 's-', ms=3.6, lw=1.0, color=F.SERIES[1],
            label=T('B: 斜めの向き', 'B: along the diagonal'))
    ax.plot(r_ax, gc[jc, jc:], 'o', ms=7, mfc='none', mew=0.9, color=F.SERIES[0], label=T('C: 軸の向き', 'C: along the axis'))
    ax.plot(r_dg, [gc[jc - m, jc + m] for m in range(n - jc)], 's', ms=6.5, mfc='none', mew=0.9, color=F.SERIES[1],
            label=T('C: 斜めの向き', 'C: along the diagonal'))
    sym = []
    for arr in (gb, hb, gc, hc):
        sym.append(max(np.abs(arr - arr[::-1, ::-1]).max(), np.abs(arr - arr.T).max()))
    F.note(ax, r_dg[-1] * 0.98, 0.030,
           T('点対称・転置対称の差の最大\nB: Hgc %.1g、H %.1g\nC: Hgc %.1g、H %.1g' % tuple(sym),
             'max deviation from point and\ntranspose symmetry\nB: Hgc %.1g, H %.1g\nC: Hgc %.1g, H %.1g' % tuple(sym)),
           ha='right', va='center')
    ax.set_xlim(0, r_dg[-1] * 1.02)
    ax.set_ylim(0, 0.068)
    ax.set_xlabel(T('中心のセルからの距離 (m)', 'distance from the centre cell (m)'))
    ax.set_ylabel('Hgc (m)')
    ax.legend(loc='upper right', fontsize=7, bbox_to_anchor=(1.0, 1.0))
    F.grid(ax)
    ax.set_title(T('(c) 中心からの Hgc の断面(B と C)', '(c) Hgc from the centre (B and C)'))
    F.save(fig, 'lateral.webp')
    print('B: centre Hgc %.4f, C: centre Hgc %.4f, symmetry deviations %s, max|Hgc_C - Hgc_B| %.1e, '
          'max|H_C - H_B| %.1e' % (gb[jc, jc], gc[jc, jc], sym, np.abs(gc - gb).max(), np.abs(hc - hb).max()))


if __name__ == '__main__':
    setup()
    equilibrium()
    lateral()
