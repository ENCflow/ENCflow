#!/usr/bin/env python3
"""test/rockinc の図: 流水による岩盤下刻(f_rockinc)の検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(下刻の判定)・figs/result_steep.webp(T9・T10)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作る make_init.py の定数と関数から描く(幅 1 セルの水路、1 セルの層と過程、幅 5 セルの急勾配の
水路、面状流の平面、閉じた箱の侵食性倍率)。結果図は ./Run.sh が残す result_*/ の bil(水理・Z・Ri。単精度)と
save_*/ の state.dat・geomorph_rockinc.dat(倍精度)を Check_rockinc.py の関数で読み、Check_rockinc.py と同じ式で
判定の量を求め直して描く。
"""
import math
import os
import sys

import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.axes_grid1 import make_axes_locatable

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
os.chdir(HERE)                                   # Check_rockinc の関数は相対パスで result_*・save_* を読む
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_rockinc as C  # noqa: E402
from make_init import (NX, NY, DX, I1, S, H0, V0, Q, NX_ST, I1_ST, I2_ST, SLOPES_ST,  # noqa: E402
                       SH_S, SH_RAIN, SH_GRID, BX_NX, BX_NY, BX_J1, BX_J2, BX_I, fr_box, z_of)

IC = I1 - 1                                       # 水路の列(0 始まり)
T11_LAB = {'t11_r02': 'T11 r = 0.2', 't11_r05': 'T11 r = 0.5', 't11_r08': 'T11 r = 0.8',
           't11_r05a': T('T11 r = 0.5 + 研磨', 'T11 r = 0.5 + abrasion')}


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 10.4))
    gs = fig.add_gridspec(3, 6, height_ratios=[0.62, 1.0, 1.0], hspace=0.55, wspace=1.0)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :3])
    c = fig.add_subplot(gs[1, 3:])
    d = fig.add_subplot(gs[2, :2])
    e = fig.add_subplot(gs[2, 2:4])
    f = fig.add_subplot(gs[2, 4:])

    # (a) 幅 1 セルの水路の平面(北を左に回して描く。縦は引き伸ばす)
    ys = 2.0
    L = NY * DX
    for col in range(NX):
        F.rect(a, 0, col * DX * ys, L, DX * ys, F.WATER if col == IC else F.HIGH)
    F.rect(a, (NY - 1) * DX, IC * DX * ys, DX, DX * ys, F.WALL, zorder=2)
    F.cellgrid(a, 0, L, 0, NX * DX * ys, dx=DX, dy=DX * ys, color='white', lw=0.4)
    yc = (IC + 0.5) * DX * ys
    F.arrow(a, (-6, yc), (-0.4, yc))
    F.label(a, -0.6, NX * DX * ys + 0.3, T('区間流入 (2, 1): Q = %.3f m³/s\n(研磨の山形・T11 は給砂 q_in = r q_c も)' % Q,
                                          'inflow (2, 1): Q = %.3f m³/s\n(hump and T11 also feed q_in = r q_c)' % Q),
            ha='left', va='bottom')
    F.arrow(a, (L + 0.4, yc), (L + 6, yc))
    F.label(a, L + 0.6, NX * DX * ys + 0.3, T('南辺は自由流出\n(T8・T11 は出口のセルを固定)',
                                             'free outflow at the south edge\n(T8, T11: outlet cell fixed)'),
            ha='right', va='bottom')
    for (j1, j2, lab, yy) in ((C.UP_J1, C.UP_J2, T('T8・T11 の判定 j = 15〜58', 'T8, T11 judged j = 15–58'), -0.75),
                              (C.HU_J1, C.HU_J2, T('研磨の山形の判定 j = 21〜50', 'hump judged j = 21–50'), -2.15)):
        F.dim(a, ((j1 - 1) * DX, yy), (j2 * DX, yy), lab, fontsize=7)
    F.label(a, 30, 0.5 * DX * ys, T('乾いた地盤(河床 + 2 m)', 'dry ground (bed + 2 m)'), ha='center', va='center')
    F.label(a, 30, 2.5 * DX * ys, T('乾いた地盤(河床 + 2 m)', 'dry ground (bed + 2 m)'), ha='center', va='center')
    F.label(a, 5.0, yc, T('水路(列 2)', 'channel (column 2)'), ha='center', va='center')
    a.set_xlim(-7, L + 7)
    a.set_ylim(-2.9, NX * DX * ys + 2.6)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('北端からの距離 (m)  ― 3 × 60 セル、Δx = 1 m、南へ勾配 %.2f、n = 0.04、等流 h = %.1f m・V = %.2f m/s'
                   % (S, H0, V0),
                   'distance from the north edge (m)  ― 3 × 60 cells, Δx = 1 m, slope %.2f to the south, n = 0.04, '
                   'uniform flow h = %.1f m, V = %.2f m/s' % (S, H0, V0)))
    a.set_title(T('(a) 幅 1 セルの水路(T2・T3・T5・T7・T8・T11。北が左、縦は引き伸ばしてある)',
                  '(a) Channel one cell wide (T2, T3, T5, T7, T8, T11; north at left, stretched vertically)'))

    # (b) 1 セルの層と過程(模式)
    b.set_xlim(0, 10)
    b.set_ylim(0, 10)
    b.axis('off')
    F.rect(b, 1.0, 0.6, 4.0, 3.6, F.GROUND, ec=F.GROUND_LINE, lw=0.6)
    F.rect(b, 1.0, 4.2, 4.0, 1.4, F.HIGH, ec=F.GROUND_LINE, lw=0.6, hatch='...')
    F.rect(b, 1.0, 5.6, 4.0, 2.2, F.WATER, ec=F.WATER_LINE, lw=0.6)
    b.text(3.9, 1.05, T('岩盤(R = z − sd)', 'rock (R = z − sd)'), ha='center', va='center', fontsize=7.5, color=F.TEXT)
    b.text(2.2, 4.9, T('可動層 H = sd', 'mobile layer H = sd'), ha='left', va='center', fontsize=7, color=F.TEXT)
    b.text(3.0, 7.2, T('流れ(h、V → τ_b)', 'flow (h, V → τ_b)'), ha='center', va='center', fontsize=7.5, color=F.TEXT)
    kw = dict(arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, mutation_scale=9))
    b.annotate('', xy=(1.9, 4.45), xytext=(1.9, 3.0), **kw)
    b.text(1.9, 2.9, T('剥離\nE_p0 e^(−H/H*)\n→ 可動層へ 1:1', 'plucking\nE_p0 e^(−H/H*)\n→ into sd 1:1'),
           ha='center', va='top', fontsize=7, color=F.TEXT)
    b.annotate('', xy=(5.9, 2.7), xytext=(4.2, 2.7), **kw)
    b.text(6.0, 2.7, T('研磨 β q_c F_s e^(−H/H*)\n細粒分は系外へ', 'abrasion β q_c F_s e^(−H/H*)\nfines leave the domain'),
           ha='left', va='center', fontsize=7, color=F.TEXT)
    b.annotate('', xy=(7.6, 4.9), xytext=(5.0, 4.9), **kw)
    b.text(5.2, 5.05, T('掃流砂の流出 × F_s', 'bed load out × F_s'), ha='left', va='bottom', fontsize=7, color=F.TEXT)
    b.text(5.2, 4.75, 'F_s = 1 − e^(−H/H*)', ha='left', va='top', fontsize=7, color=F.TEXT)
    b.annotate('', xy=(0.55, 4.0), xytext=(0.55, 0.6), **kw)
    b.text(0.4, 2.3, T('隆起 U\n(T8・T11)', 'uplift U\n(T8, T11)'), ha='right', va='center', fontsize=7, color=F.TEXT)
    b.text(4.6, 9.5, T('剥離の速さ E_p0 = k_p (τ_b/τ_c − 1)^m、被覆の長さ H*', 'plucking rate E_p0 = k_p (τ_b/τ_c − 1)^m, cover length H*'),
           ha='center', va='top', fontsize=7.5, color=F.TEXT)
    b.set_title(T('(b) 1 セルの層と過程(模式)', '(b) Layers and processes of a cell (sketch)'))

    # (c) 幅 5 セルの急勾配の水路の横断(T9)
    xs = np.arange(NX_ST + 1) * DX
    zb = np.array([2.0 if not (I1_ST <= k + 1 <= I2_ST) else 0.0 for k in range(NX_ST)])
    xx, zz = F.steps((np.arange(NX_ST) + 0.5) * DX, zb)
    c.fill_between(xx, -0.3, zz, color=F.GROUND, lw=0)
    c.plot(xx, zz, color=F.GROUND_LINE, lw=0.9)
    F.rect(c, (I1_ST - 1) * DX, 0.0, (I2_ST - I1_ST + 1) * DX, H0, F.WATER, zorder=0.5)
    c.plot([(I1_ST - 1) * DX, I2_ST * DX], [H0, H0], color=F.WATER_LINE, lw=1.0)
    for k in range(I1_ST - 1, I2_ST + 1):
        c.plot([k * DX, k * DX], [0.0, H0], color='white', lw=0.5)
    icen = I1_ST - 1 + (I2_ST - I1_ST) // 2
    for col, lab, yy in ((icen, T('水路中央(列 4)', 'centre (column 4)'), 1.0),
                         (I1_ST - 1, T('壁際(列 2)', 'wall side (column 2)'), 0.62)):
        F.arrow(c, ((col + 0.5) * DX, yy - 0.08), ((col + 0.5) * DX, H0 + 0.03), color=F.TEXT2, lw=1.0)
        F.label(c, (col + 0.5) * DX, yy, lab, ha='center', va='bottom', fontsize=7)
    F.dim(c, (6.25, 0.0), (6.25, H0), '', color=F.TEXT2)
    F.note(c, 6.4, H0 / 2, 'h = 0.3 m', ha='left', va='center', fontsize=7)
    c.set_xlim(0, NX_ST * DX)
    c.set_xticks(xs)
    c.set_ylim(-0.3, 2.45)
    c.set_xlabel(T('横断 x (m)  ― 7 × 60 セル、勾配 %s(紙面の奥へ下る)' % '・'.join('%g' % s for s in SLOPES_ST),
                   'cross-section x (m)  ― 7 × 60 cells, slope %s (down into the page)' % ', '.join('%g' % s for s in SLOPES_ST)))
    c.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    c.set_title(T('(c) T9: 幅 5 セルの急勾配の等流(地形変化なし)', '(c) T9: steep uniform flow 5 cells wide (no landform change)'))

    # (d)(e) 面状流の平面(T10。北が上)
    r = SH_RAIN
    for ax, case, ttl in ((d, 'd00', T('(d) T10: 0°(東へ下る)', '(d) T10: 0° (down to the east)')),
                          (e, 'd45', T('(e) T10: 45°(南東へ下る)', '(e) T10: 45° (down to the south-east)'))):
        nx, ny = SH_GRID[case]
        zz2 = np.array([[_zsheet(case, i + 1, j + 1) for i in range(nx)] for j in range(ny)])
        ax.imshow(zz2, origin='upper', extent=(0, nx, ny, 0), cmap='Greys', alpha=0.35,
                  aspect='auto' if case == 'd00' else 'equal', interpolation='nearest')
        cs = ax.contour(np.arange(nx) + 0.5, np.arange(ny) + 0.5, zz2, levels=8, colors=F.GROUND_LINE, linewidths=0.5)
        cs.set_alpha(0.8)
        for L in (10, 20, 30, 40, 50):
            if case == 'd00':
                pts = [(L + 0.5, j + 0.5) for j in range(3, ny - 3)]
            else:
                k = int(round(L * math.sqrt(2.0) / 2.0))
                pts = [(k + 0.5, k + 0.5)]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], ls='none', marker='o', ms=3.0, color=F.SERIES[0],
                    mec='white', mew=0.4)
        if case == 'd00':
            ax.plot([0, nx], [0, 0], color=F.WALL, lw=2.4)
            ax.plot([0, nx], [ny, ny], color=F.WALL, lw=2.4)
            ax.plot([0, 0], [0, ny], color=F.WALL, lw=2.4)
            F.arrow(ax, (nx + 0.5, ny / 2), (nx + 6, ny / 2))
            F.note(ax, 30, -0.4, T('南北・西は壁、東辺は自由流出。縦は引き伸ばしてある\n点: 流下距離 L = 10〜50 m の計測セル',
                                   'walls N, S, W; outflow E\nvertical scale stretched\ndots: cells at L = 10–50 m'),
                   ha='center', va='bottom', fontsize=7)
            ax.set_xlim(-1, nx + 7)
            ax.set_ylim(ny + 0.5, -4.6 if F.EN else -3.2)
            ax.set_yticks([0, 4, 8, 12])
        else:
            ax.plot([0, nx], [0, 0], color=F.WALL, lw=2.4)
            ax.plot([0, 0], [0, ny], color=F.WALL, lw=2.4)
            F.arrow(ax, (22, 10), (52, 40), color=F.FLOW)
            F.note(ax, 52, 42, T('流れ', 'flow'), ha='center', va='top', fontsize=7)
            F.note(ax, 59, 2, T('東辺・南辺は自由流出\n点: 対角の計測セル', 'free outflow E and S\ndots: diagonal cells'),
                   ha='right', va='top', fontsize=7)
            ax.set_xlim(-1, nx + 1)
            ax.set_ylim(ny + 1, -1)
        ax.set_xlabel(T('x (m)  ― 勾配 %.2f、降雨 %.0f mm/h' % (SH_S, r), 'x (m)  ― slope %.2f, rain %.0f mm/h' % (SH_S, r)))
        ax.set_ylabel(T('北端からの距離 y (m)', 'distance from the north y (m)'))
        ax.set_title(ttl)

    # (f) 閉じた箱の侵食性倍率(T4)
    frm = np.array([[fr_box(i + 1, j + 1) for i in range(BX_NX)] for j in range(BX_NY)])
    cmap = LinearSegmentedColormap.from_list('fr', ['#ffffff', '#9fc4ef', F.SERIES[0]])
    f.imshow(frm, origin='upper', extent=(0, BX_NX, BX_NY, 0), cmap=cmap, vmin=0, vmax=1, interpolation='nearest')
    th = np.linspace(0, 2 * np.pi, 120)
    f.plot(BX_NX / 2 + 15 * np.cos(th), BX_NY / 2 + 15 * np.sin(th), color=F.WATER_LINE, lw=1.0, ls=(0, (3, 2)))
    for spine in f.spines.values():
        spine.set_visible(True)
        spine.set_color(F.WALL)
        spine.set_linewidth(2.0)
    F.label(f, 25, 20, 'f_r = 0.5', ha='center', va='center', fontsize=7)
    F.label(f, 76, 20, 'f_r = 1', ha='center', va='center', fontsize=7)
    F.label(f, 88, (BX_J1 + BX_J2) / 2 - 0.5, 'f_r = 0', ha='center', va='center', fontsize=7)
    F.label(f, 50, 82, T('破線: 水塊(+1 m、半径 15 m)\n平坦、h0 = 0.5 m、sd0 = 5 mm', 'dashed: water hump (+1 m, radius 15 m)\nflat, h0 = 0.5 m, sd0 = 5 mm'),
            ha='center', va='center', fontsize=7)
    f.set_xlim(0, BX_NX)
    f.set_ylim(BX_NY, 0)
    f.set_xlabel(T('x (m)  ― 101 × 101、四周は壁', 'x (m)  ― 101 × 101, walls all round'))
    f.set_ylabel(T('北端からの距離 y (m)', 'distance from the north y (m)'))
    f.set_title(T('(f) T4: 閉じた箱の侵食性倍率', '(f) T4: erodibility in the closed box'))
    F.save(fig, 'setup.webp')


def _zsheet(case, i, j):
    from make_init import z_sheet
    return z_sheet(case, i, j)


# ---------------------------------------------------------------- 判定の量(Check_rockinc.py と同じ式)
def t2_values():
    hh = C.load_bil('result_cover', 'H', 1, NX, NY)
    vv = C.load_bil('result_cover', 'V', 1, NX, NY)
    _, _, sd = C.load_state('save_cover', NX, NY)
    worst = 0.0
    for j in range(NY):
        for i in range(NX):
            if hh[j][i] <= C.DD:
                continue
            e = C.ep0(vv[j][i], hh[j][i], C.CV_KP, C.CV_TAUC, C.CV_M)
            worst = max(worst, abs(sd[j][i] / (C.CV_HS * math.log1p(e * C.CV_T / C.CV_HS)) - 1.0))
    out = [('T2', worst, C.TOL_COVER)]
    for tag, lab in (('cover_dtg', 'T2/T7 dtg'), ('cover_mf', 'T2/T7 mf')):
        _, _, sd2 = C.load_state('save_' + tag, NX, NY)
        out.append((lab, max(abs(sd2[j][i] / sd[j][i] - 1.0) for j in range(NY) for i in range(NX) if sd[j][i] > 0.0),
                    C.TOL_SAME))
    return out


def pluck_profile():
    """T3: 計算の F_s(H*_j) と漸化式の q_j/q_c(Check_rockinc.check_pluck と同じ)"""
    hh = C.load_bil('result_pluck', 'H', 5, NX, NY)
    vv = C.load_bil('result_pluck', 'V', 5, NX, NY)
    vy = C.load_bil('result_pluck', 'v', 5, NX, NY)
    _, _, sd = C.load_state('save_pluck', NX, NY)
    i = IC
    q, fsl, ql = 0.0, [], []
    for j in range(NY):
        if j < NY - 1:
            vve = (vv[j][i] + vv[j + 1][i]) / 2.0
            hhe = (hh[j][i] + hh[j + 1][i]) / 2.0
            dirp = (vy[j][i] + vy[j + 1][i]) / 2.0 / vve
        else:
            vve, hhe, dirp = vv[j][i], hh[j][i], vy[j][i] / vv[j][i]
        qc = C.qcap(vve, hhe, C.PL_D50) * dirp
        e = C.ep0(vv[j][i], hh[j][i], C.PL_KP, C.PL_TAUC, C.PL_M)
        a = (1.0 - C.LAM) * DX * e
        q = (q + a) / (1.0 + a / qc)
        bp = C.PL_HS * math.log1p(e * C.PL_DTS / C.PL_HS * math.exp(-sd[j][i] / C.PL_HS))
        fsl.append(1.0 - math.exp(-(sd[j][i] + bp) / C.PL_HS))
        ql.append(q / qc)
    return np.array(fsl), np.array(ql)


def t7_values():
    _, z, _ = C.load_state('save_pluck', NX, NY)
    dz = [z[j][IC] - z_of(IC + 1, j + 1) for j in range(NY)]
    out = []
    for tag, tol in (('pluck_mf5', C.TOL_MF_HALF), ('pluck_mf20', C.TOL_MF_DOUBLE)):
        _, z2, _ = C.load_state('save_' + tag, NX, NY)
        out.append(('T7 ' + tag[6:], max(abs((z2[j][IC] - z_of(IC + 1, j + 1)) / dz[j] - 1.0) for j in range(NY)), tol))
    return out


def hump_points():
    """研磨の山形: 給砂比 f = q_in/q_c(エッジ容量)と E/(β q_c,セル)の内部セルの平均、判定の値"""
    pts = []
    for r in C.HU_R:
        tag = 'hump_r%02d' % round(r * 10)
        hh = C.load_bil('result_' + tag, 'H', 6, NX, NY)
        vv = C.load_bil('result_' + tag, 'V', 6, NX, NY)
        vy = C.load_bil('result_' + tag, 'v', 6, NX, NY)
        r5 = C.load_bil('result_' + tag, 'Ri', 5, NX, NY)
        r6 = C.load_bil('result_' + tag, 'Ri', 6, NX, NY)
        _, _, sd = C.load_state('save_' + tag, NX, NY)
        i, qin = IC, r * C.HU_QC
        fl, yl, em, werr, ferr = [], [], [], 0.0, 0.0
        for j in range(C.HU_J1 - 1, C.HU_J2):
            vve = (vv[j][i] + vv[j + 1][i]) / 2.0
            hhe = (hh[j][i] + hh[j + 1][i]) / 2.0
            dirp = (vy[j][i] + vy[j + 1][i]) / 2.0 / vve
            f = qin / (C.qcap(vve, hhe, C.HU_D50) * dirp)
            qcc = C.qcap(vv[j][i], hh[j][i], C.HU_D50)
            e_model = (r6[j][i] - r5[j][i]) / (100.0 * C.HU_MORF)
            fl.append(f)
            yl.append(e_model / (C.HU_BETA * qcc))
            em.append(e_model)
            if f < 1.0:
                e_th = C.HU_BETA * qcc * f * (1.0 - f)
                werr = max(werr, abs(e_model / e_th - 1.0))
                ferr = max(ferr, abs((1.0 - math.exp(-sd[j][i] / C.HU_HS)) / f - 1.0))
        pts.append((r, float(np.mean(fl)), float(np.mean(yl)), float(np.mean(em)), max(werr, ferr), min(fl) < 1.0))
    return pts


def uplift_profile():
    """T8: 計算の勾配と準解析解、判定の値(Check_rockinc.check_uplift と同じ)"""
    z4 = C.load_bil('result_uplift', 'Z', 4, NX, NY)
    z5 = C.load_bil('result_uplift', 'Z', 5, NX, NY)
    hh = C.load_bil('result_uplift', 'H', 5, NX, NY)
    vv = C.load_bil('result_uplift', 'V', 5, NX, NY)
    _, _, sd = C.load_state('save_uplift', NX, NY)
    i, dts = IC, 0.1 * C.UP_MORF

    def slope_analytic(q):
        lo, hi = 1.0e-4, 0.05
        for _ in range(100):
            mid = math.sqrt(lo * hi)
            h, v = C.uniform_flow(mid)
            if C.ep0(v, h, C.UP_KP, C.UP_TAUC, C.UP_M, mid) * (1.0 - q / C.qcap(v, h, C.UP_D50, mid)) > C.UP_U:
                hi = mid
            else:
                lo = mid
        return math.sqrt(lo * hi)

    js, sm, sa = [], [], []
    steady = bal = 0.0
    for j in range(C.UP_J1 - 1, C.UP_J2):
        steady = max(steady, abs((z5[j][i] - z4[j][i]) / (300.0 * C.UP_MORF)) / C.UP_U)
        e = C.ep0(vv[j][i], hh[j][i], C.UP_KP, C.UP_TAUC, C.UP_M)
        bp = C.UP_HS * math.log1p(e * dts / C.UP_HS * math.exp(-sd[j][i] / C.UP_HS))
        bal = max(bal, abs(bp / (C.UP_U * dts) - 1.0))
        js.append(j + 1)
        sm.append((z5[j - 1][i] - z5[j + 1][i]) / (2.0 * DX))
        sa.append(slope_analytic((1.0 - C.LAM) * C.UP_U * DX * (j + 1)))
    sm, sa = np.array(sm), np.array(sa)
    trend = (sm[-1] / sm[0]) / (sa[-1] / sa[0]) - 1.0
    vals = [('T8 steady', steady, C.TOL_UP_STEADY), ('T8 balance', bal, C.TOL_UP_BAL),
            ('T8 slope', float(np.max(np.abs(sm / sa - 1.0))), C.TOL_UP_SLOPE), ('T8 trend', abs(trend), C.TOL_UP_TREND)]
    return np.array(js), sm, sa, vals


def t11_profiles():
    """T11: 構成ごとの計算の勾配と準解析解、定常性・勾配・土砂収支の判定の値(Check_rockinc.check_t11 と同じ)"""
    i = IC
    tg = C.T11_TT * C.UP_MORF
    prof, st, sl, bu = {}, 0.0, 0.0, 0.0
    for cfg, r, beta in C.T11_CFGS:
        z4 = C.load_bil('result_' + cfg, 'Z', 4, NX, NY)
        z5 = C.load_bil('result_' + cfg, 'Z', 5, NX, NY)
        _, z, _ = C.load_state('save_' + cfg, NX, NY)
        qin = r * C.T11_QC0
        sa_all = C.t11_profile(qin, beta)
        js, sm, sa = [], [], []
        for j in range(C.UP_J1 - 1, C.UP_J2):
            st = max(st, abs((z5[j][i] - z4[j][i]) / (C.T11_DTF * C.UP_MORF)) / C.UP_U)
            js.append(j + 1)
            sm.append((z5[j - 1][i] - z5[j + 1][i]) / (2.0 * DX))
            sa.append(sa_all[j])
        sm, sa = np.array(sm), np.array(sa)
        sl = max(sl, float(np.max(np.abs(sm / sa - 1.0))))
        log = 'Screen_%s.log' % cfg
        _, va = C.ledger(log)
        vout = C.net_out(log)
        sum_dz = sum(z[j][ii] - z_of(ii + 1, j + 1) for j in range(NY) for ii in range(NX)) * DX * DX
        pred = C.UP_U * tg * (NX * NY - 1) * DX * DX - va + (qin * tg - vout) / (1.0 - C.LAM)
        bu = max(bu, abs(sum_dz - pred) / abs(pred))
        prof[cfg] = (np.array(js), sm, sa)
    vals = [('T11 steady', st, C.TOL_T11_STEADY), ('T11 slope', sl, C.TOL_T11_SLOPE), ('T11 budget', bu, C.TOL_T11_BUDGET)]
    return prof, vals


def box_values():
    _, z, sd = C.load_state('save_box', BX_NX, BX_NY)
    ri = C.load_ri('save_box', BX_NX, BX_NY)
    vp, va = C.ledger('Screen_box.log')
    cells = [(j, i) for j in range(BX_NY) for i in range(BX_NX)]
    sdz = sum(z[j][i] - C.BX_Z0 for j, i in cells)
    sdsd = sum(sd[j][i] - C.BX_SD0 for j, i in cells)
    sri = sum(ri[j][i] for j, i in cells)
    vals = [('T4-1', abs(sdz / va + 1.0), C.TOL_LEDGER), ('T4-2', abs(sdsd / vp - 1.0), C.TOL_LEDGER),
            ('T4-3', abs(sri / (vp + va) - 1.0), C.TOL_LEDGER)]
    return np.array(ri), vp, va, vals


# ---------------------------------------------------------------- 結果図
def result():
    fig = F.plt.figure(figsize=(11.4, 9.0))
    gs = fig.add_gridspec(2, 3, hspace=0.45, wspace=0.36)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    gsb = gs[1, :].subgridspec(1, 3, wspace=0.62)
    d = fig.add_subplot(gsb[0, 0])
    e = fig.add_subplot(gsb[0, 1])
    g = fig.add_subplot(gsb[0, 2])

    # (a) T3: 剥離物による被覆の準定常
    fs, qq = pluck_profile()
    jj = np.arange(1, NY + 1)
    a.plot(jj, qq, color=F.THEORY, lw=1.0, label=T('漸化式 q_j/q_c', 'recurrence q_j/q_c'))
    a.plot(jj, fs, ls='none', marker='o', ms=3.2, color=F.SERIES[0], mec='white', mew=0.4,
           label=T('計算 F_s(H + B_p)', 'run F_s(H + B_p)'))
    err = float(np.max(np.abs(fs / qq - 1.0)))
    F.note(a, 59, 0.005, T('max 相対差 %.1e(許容 %.0e)\n出口の被覆率 %.3f' % (err, C.TOL_PLUCK, qq[-1]),
                           'max rel. difference %.1e (tol %.0e)\noutlet cover fraction %.3f'
                           % (err, C.TOL_PLUCK, qq[-1])), ha='right', va='bottom', fontsize=7)
    a.set_xlim(0, NY + 1)
    a.set_ylim(0, 0.16)
    a.set_xlabel(T('行 j(北から)', 'row j (from the north)'))
    a.set_ylabel(T('被覆率 F_s = 1 − e^(−H/H*)', 'cover fraction F_s = 1 − e^(−H/H*)'))
    a.set_title(T('(a) T3: 剥離物による被覆(pluck)', '(a) T3: cover by plucked rock (pluck)'))
    a.legend(loc='upper left', fontsize=7)
    F.grid(a)

    # (b) T3: 研磨の山形
    xf = np.linspace(0, 1.3, 200)
    b.plot(xf, np.where(xf < 1.0, xf * (1.0 - xf), 0.0), color=F.THEORY, lw=1.0,
           label=T('理論 f (1 − f)(f ≥ 1 は 0)', 'theory f (1 − f) (0 for f ≥ 1)'))
    hp = hump_points()
    b.plot([p[1] for p in hp], [p[2] for p in hp], ls='none', marker='o', ms=5, color=F.SERIES[0], mec='white', mew=0.5,
           label=T('計算(j = 21〜50 の平均)', 'run (mean over j = 21–50)'))
    for r, fm, ym, _, _, _ in hp:
        F.note(b, fm + 0.03, ym + 0.008, 'r = %.1f' % r, ha='left', va='bottom', fontsize=7)
    b.set_xlim(0, 1.32)
    b.set_ylim(0, 0.32)
    b.set_xlabel(T('給砂比 f = q_in/q_c', 'supply ratio f = q_in/q_c'))
    b.set_ylabel(T('下刻速度 E / (β q_c)', 'incision rate E / (β q_c)'))
    b.set_title(T('(b) T3: 研磨の山形(hump)', '(b) T3: hump of abrasion (hump)'))
    b.legend(loc='upper right', fontsize=7)
    F.grid(b)

    # (c) T8・T11: 定常の勾配と準解析解
    ju, smu, sau, v8 = uplift_profile()
    prof, v11 = t11_profiles()
    series = [('uplift', T('T8 給砂なし', 'T8 no feed'), (ju, smu, sau))] + \
             [(cfg, T11_LAB[cfg], prof[cfg]) for cfg, _, _ in C.T11_CFGS]
    for k, (cfg, lab, (js, sm, sa)) in enumerate(series):
        c.plot(js, sm * 1000, color=F.SERIES[k], lw=1.1, label=lab)
        c.plot(js, sa * 1000, color=F.THEORY, lw=0.8, ls=(0, (3, 2)),
               label=T('準解析解(破線)', 'quasi-analytical (dashed)') if k == 0 else None)
    c.set_xlim(C.UP_J1 - 1, C.UP_J2 + 1)
    c.set_ylim(7.0, 15.8)
    c.set_xlabel(T('行 j', 'row j'))
    c.set_ylabel(T('勾配 S (× 10⁻³)', 'slope S (× 10⁻³)'))
    c.set_title(T('(c) T8・T11: 隆起の下の定常の勾配', '(c) T8, T11: steady slope under uplift'))
    c.legend(loc='upper left', fontsize=6.5, ncol=2)
    F.grid(c)

    # (d) T8・T11: 勾配の準解析解との相対差
    F.band(d, -C.TOL_UP_SLOPE * 100, C.TOL_UP_SLOPE * 100)
    for k, (cfg, lab, (js, sm, sa)) in enumerate(series):
        d.plot(js, (sm / sa - 1.0) * 100, color=F.SERIES[k], lw=1.1, label=lab)
    d.axhline(0, color=F.THEORY, lw=0.6)
    d.set_xlim(C.UP_J1 - 1, C.UP_J2 + 1)
    d.set_ylim(-6.0, 6.0)
    d.set_xlabel(T('行 j', 'row j'))
    d.set_ylabel(T('S / S_準解析 − 1 (%)', 'S / S_quasi-analytical − 1 (%)'))
    d.set_title(T('(d) 勾配の相対差(灰色が許容 ±5 %)', '(d) Relative difference of slope (grey: ±5 %)'))
    d.legend(loc='upper right', fontsize=6.5, ncol=1)
    F.grid(d)

    # (e) T4: 閉じた箱の累積下刻
    ri, vp, va, v4 = box_values()
    cmap = LinearSegmentedColormap.from_list('ri', ['#ffffff', F.SERIES[0], '#0b2f66'])
    im = e.imshow(ri * 1000, origin='upper', extent=(0, BX_NX, BX_NY, 0), cmap=cmap, vmin=0, interpolation='nearest')
    e.add_patch(F.plt.Rectangle((0, BX_J1 - 1), BX_NX, BX_J2 - BX_J1 + 1, fill=False, ec=F.TEXT, lw=0.8, ls=(0, (3, 2))))
    e.plot([BX_I, BX_I], [0, BX_J1 - 1], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    e.plot([BX_I, BX_I], [BX_J2, BX_NY], color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    F.label(e, 25, 6, 'f_r = 0.5', ha='center', va='center', fontsize=7)
    F.label(e, 76, 6, 'f_r = 1', ha='center', va='center', fontsize=7)
    F.label(e, 50, (BX_J1 + BX_J2) / 2 - 0.5, T('f_r = 0: Ri = 0', 'f_r = 0: Ri = 0'), ha='center', va='center', fontsize=7)
    for spine in e.spines.values():
        spine.set_visible(True)
        spine.set_color(F.WALL)
        spine.set_linewidth(2.0)
    cax = make_axes_locatable(e).append_axes('right', size='4%', pad=0.06)
    cb = fig.colorbar(im, cax=cax)
    cb.set_label(T('累積下刻 Ri (mm)', 'cumulative incision Ri (mm)'))
    e.set_xlabel(T('x (m)  ― 8 s。剥離 %.3f m³、研磨 %.3f m³' % (vp, va), 'x (m)  ― 8 s; plucked %.3f m³, abraded %.3f m³'
                   % (vp, va)))
    e.set_ylabel(T('北端からの距離 y (m)', 'distance from the north y (m)'))
    e.set_title(T('(e) T4: 閉じた箱の累積下刻', '(e) T4: incision in the closed box'))

    # (f) 判定の値 / 許容
    hv = []
    for r, _, _, em, werr, under in hp:
        if under:
            hv.append(('T3 hump r = %.1f' % r, werr, C.TOL_HUMP))
    emax = max(p[3] for p in hp)
    full = [p for p in hp if not p[5]][0]
    hv.append(('T3 hump r = %.1f' % full[0], full[3] / emax, C.MAX_FULL))
    fsv, qqv = fs, qq
    items = (t2_values() + [('T3 pluck', float(np.max(np.abs(fsv / qqv - 1.0))), C.TOL_PLUCK)] + t7_values() + hv
             + v8 + v11 + v4)
    yy = np.arange(len(items))[::-1]
    F.band(g, 1e-6, 1.0, axis='x')
    g.axvline(1.0, color=F.THEORY, lw=0.9)
    for y0, (name, val, tol) in zip(yy, items):
        g.plot([max(val / tol, 1.2e-6)], [y0], marker='o', ms=4.5, color=F.SERIES[0], mec='white', mew=0.5, ls='none')
        F.note(g, 2.0, y0, '%.1e / %.0e' % (val, tol), va='center', fontsize=6, color=F.TEXT)
    g.set_yticks(yy)
    g.set_yticklabels([n for n, _, _ in items], fontsize=6.5)
    g.set_xscale('log')
    g.set_xlim(1e-6, 3e3)
    g.set_ylim(-0.8, len(items) - 0.2)
    g.set_xticks([1e-5, 1e-3, 1e-1])
    g.set_xlabel(T('判定の値 / 許容(灰色が合格の範囲)', 'judged value / tolerance (grey: pass)'))
    g.set_title(T('(f) 判定の値と許容', '(f) Judged values and tolerances'))
    F.grid(g, axis='x')
    F.save(fig, 'result.webp')


def steep_values():
    """T9: 構成ごとの水路中央・壁際の τ_b / ρ g h cosθ sinθ(j = 20〜40 の平均。Check_rockinc.check_steep と同じ)"""
    out = {}
    tags = ([('steep_s%03d' % round(s * 100), s) for s in SLOPES_ST] + [('steep_s020_od0', 0.2)]
            + [('steep_s%03d_od3' % round(s * 100), s) for s in SLOPES_ST])
    for tag, s in tags:
        hh = C.load_bil('result_' + tag, 'H', 1, NX_ST, NY)
        vv = C.load_bil('result_' + tag, 'V', 1, NX_ST, NY)
        th = math.atan(s)
        rc, rw = [], []
        for j in range(19, 40):
            for i, acc in ((I1_ST - 1 + (I2_ST - I1_ST) // 2, rc), (I1_ST - 1, rw)):
                h, v = hh[j][i], vv[j][i]
                acc.append(C.taub(v, h, s) / (C.RHO * C.G * h * math.cos(th) * math.sin(th)))
        out[tag] = (s, float(np.mean(rc)), float(np.mean(rw)))
    return out


def sheet_values():
    """T10: L ごとの τ_b / ρ g h S と単位幅流量 hV / (r L)(Check_rockinc.check_sheet と同じ計測セル)"""
    r = SH_RAIN * 1.0e-3 / 3600.0
    out = {}
    for case in ('d00', 'd45'):
        nx, ny = SH_GRID[case]
        for tag in ('sheet_' + case, 'sheet_' + case + '_od3'):
            hh = C.load_bil('result_' + tag, 'H', 1, nx, ny)
            vv = C.load_bil('result_' + tag, 'V', 1, nx, ny)
            rb, rq = [], []
            for L in (10, 20, 30, 40, 50):
                if case == 'd00':
                    cells = [(j, L, L + 0.5) for j in range(3, ny - 3)]
                else:
                    k = int(round(L * math.sqrt(2.0) / 2.0))
                    cells = [(k, k, (2 * k + 1) / math.sqrt(2.0))]
                rb.append(np.mean([C.taub(vv[j][i], hh[j][i], SH_S) / (C.RHO * C.G * hh[j][i] * SH_S) for j, i, _ in cells]))
                rq.append(np.mean([hh[j][i] * vv[j][i] / (r * lk) for j, i, lk in cells]))
            out[tag] = (np.array(rb), np.array(rq))
    return out


def result_steep():
    fig, (a, b, c) = F.figure(1, 3, width=11.4, height=4.0)
    fig.subplots_adjust(wspace=0.36, bottom=0.17, top=0.88)

    # (a) T9
    sv = steep_values()
    F.band(a, 1.0 - C.TOL_ST, 1.0 + C.TOL_ST)
    ss = np.array(SLOPES_ST)
    for k, (suffix, col, lab) in enumerate((('', 1, T('2 の水路中央', '2, centre')), ('', 2, T('2 の壁際', '2, wall side')),
                                            ('_od3', 1, T('3 の水路中央(判定)', '3, centre (judged)')),
                                            ('_od3', 2, T('3 の壁際(判定)', '3, wall side (judged)')))):
        v = [sv['steep_s%03d%s' % (round(s * 100), suffix)][col] for s in ss]
        a.plot(ss, v, color=F.SERIES[k], lw=1.0, marker='o', ms=4, mec='white', mew=0.4, label=lab)
    od0 = sv['steep_s020_od0']
    a.plot([0.2], [od0[1]], ls='none', marker='s', ms=5, color=F.SERIES[4], mec='white', mew=0.4, label=T('0 の水路中央', '0, centre'))
    a.plot([0.2], [od0[2]], ls='none', marker='D', ms=5, color=F.SERIES[5], mec='white', mew=0.4, label=T('0 の壁際', '0, wall side'))
    F.note(a, 0.005, 0.975, T('灰色: 3 の許容 1 ± 0.005', 'grey: tolerance 1 ± 0.005 for 3'), ha='left', va='top', fontsize=7)
    a.set_xlim(0, 0.21)
    a.set_ylim(0.6, 1.36)
    a.set_xlabel(T('勾配 S', 'slope S'))
    a.set_ylabel(T('τ_b / (ρ g h cosθ sinθ)', 'τ_b / (ρ g h cosθ sinθ)'))
    a.set_title(T('(a) T9: 急勾配の等流', '(a) T9: steep uniform flow'))
    a.legend(loc='lower left', fontsize=6.5, ncol=2, title=T('f_opening_dynamic と位置', 'f_opening_dynamic, location'),
             title_fontsize=6.5)
    F.grid(a)

    # (b)(c) T10
    shv = sheet_values()
    Ls = np.array([10, 20, 30, 40, 50])
    labs = {'sheet_d00': T('0°、2', '0°, 2'), 'sheet_d00_od3': T('0°、3', '0°, 3'),
            'sheet_d45': T('45°、2', '45°, 2'), 'sheet_d45_od3': T('45°、3', '45°, 3')}
    for k, tag in enumerate(('sheet_d00', 'sheet_d00_od3', 'sheet_d45', 'sheet_d45_od3')):
        b.plot(Ls, shv[tag][0], color=F.SERIES[k], lw=1.0, marker='o', ms=4, mec='white', mew=0.4, label=labs[tag])
        c.plot(Ls, shv[tag][1], color=F.SERIES[k], lw=1.0, marker='o', ms=4, mec='white', mew=0.4, label=labs[tag])
    for ax in (b, c):
        ax.axhline(1.0, color=F.THEORY, lw=0.8)
        ax.set_xlim(5, 55)
        ax.set_xlabel(T('流下距離 L (m)', 'flow length L (m)'))
        ax.legend(loc='upper right', fontsize=7, ncol=2, title=T('向き、f_opening_dynamic', 'direction, f_opening_dynamic'),
                  title_fontsize=7)
        F.grid(ax)
    b.set_ylim(0.85, 1.5)
    c.set_ylim(0.85, 1.12)
    b.set_ylabel('τ_b / (ρ g h S)')
    c.set_ylabel(T('単位幅流量 hV / (r L)', 'unit discharge hV / (r L)'))
    b.set_title(T('(b) T10: 局所の釣り合いとの比(記録)', '(b) T10: ratio to the local balance (record)'))
    c.set_title(T('(c) T10: 降雨から求めた流量との比(記録)', '(c) T10: ratio to the discharge from rain (record)'))
    F.save(fig, 'result_steep.webp')


if __name__ == '__main__':
    setup()
    if os.path.exists(os.path.join(HERE, 'save_t11_r05a', 'state.dat')):
        result()
        result_steep()
    else:
        print('save_t11_r05a/ not found; run ./Run.sh first (only the setup figure was drawn)')
