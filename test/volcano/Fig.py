#!/usr/bin/env python3
"""test/volcano の図: 等価流体モードの Voellmy 等流と、一定停止応力 τ_y のランアウト。

  python3 Fig.py        → figs/setup.webp(配置)・figs/voellmy.webp(構成 1)・figs/tauy.webp(構成 2)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(Check_volcano.py・make_init.py と対の値)から描く。結果図は ./Run.sh の
最終状態(save/state.dat・save_ty/state.dat)と dbinit.txt を読み、Check_volcano.py と同じ定数・
区間・式で判定の値を計算し直す。
"""
import ast
import os
import sys
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

TOL_C = 0.02          # 濃度の許容(Check_volcano.py の abs(cmix - cana) < 0.02)


def load_check():
    """Check_volcano.py の定数(大文字の名前)と関数だけを取り込む(検定の本体は実行しない)。"""
    path = os.path.join(HERE, 'Check_volcano.py')
    tree = ast.parse(open(path, encoding='utf-8').read(), path)
    keep = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
            keep.append(node)
        elif isinstance(node, ast.Assign) and all(
                isinstance(t, ast.Name) and t.id.isupper() or
                isinstance(t, ast.Tuple) and all(isinstance(e, ast.Name) and e.id.isupper() for e in t.elts)
                for t in node.targets):
            keep.append(node)
    ns = {'__name__': 'Check_volcano', '__file__': path}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, 'exec'), ns)
    return SimpleNamespace(**ns)


C = load_check()
QM = C.QIN * (1.0 + C.CSIN) / (C.NY1 * C.DX1)                     # 単位幅の混合体流量
C4 = 1.0 / (1.0 + C.ST1 ** 2) ** 2 if C.GC1 >= 2 else 1.0           # cos⁴θ(補正 2)
HANA = (QM ** 2 / (C.XI * C4 * (C.ST1 - C.MU))) ** (1.0 / 3.0)       # 解析解(Check と同じ式)
H01 = (QM ** 2 / (C.XI * (C.ST1 - C.MU))) ** (1.0 / 3.0)             # 水平の式(補正 0・1)
CANA = C.CSIN / (1.0 + C.CSIN)


def load_state(sdir, nx, ny):
    names = ('h', 'z', 'hrs', 'hg', 'sd', 'hs')
    with open(os.path.join(HERE, sdir, 'state.dat'), 'rb') as f:
        return {k: np.array(C.read_rle_array(f, nx * ny)).reshape(ny, nx) for k in names}


def z0_conf2(x):
    return np.where(x < C.XB2, C.ST2 * (C.XB2 - x), 0.0)


def judge_panel(ax, items, title):
    """判定の値 / 許容(1 未満で合格)を対数の横軸に並べる。items = (名前, 比, 注記)。"""
    yy = np.arange(len(items))[::-1].astype(float)
    xmin = 1e-6
    for y0, (name, ratio, txt) in zip(yy, items):
        F.rect(ax, xmin, y0 - 0.3, 1.0 - xmin, 0.6, F.BAND, zorder=0.5)
        shown = max(ratio, xmin * 1.6)                  # 軸の左端より小さい値は左端に < で示す
        ax.plot([shown], [y0], marker='o' if ratio >= xmin * 1.6 else '<', ms=6.5, color=F.SERIES[0], mec='white',
                mew=0.7, ls='none', zorder=4)
        F.note(ax, shown * 1.5, y0 + 0.02, txt, ha='left', va='center', fontsize=7.5)
    ax.axvline(1.0, color=F.TEXT2, lw=0.8)
    ax.set_xscale('log')
    ax.set_xlim(xmin, 30)
    ax.set_yticks(yy)
    ax.set_yticklabels([it[0] for it in items], fontsize=8)
    ax.set_ylim(-0.7, len(items) - 0.3)
    ax.set_xlabel(T('判定の値 / しきい値(灰色の帯 = 1 未満 = 合格)', 'judged value / limit (grey band = below 1 = pass)'))
    ax.set_title(title)
    F.grid(ax, axis='x')


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 1.0], width_ratios=[1.25, 1.0], hspace=0.5, wspace=0.16)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[0, 1])
    d = fig.add_subplot(gs[1, 1])

    # (a) 構成 1 の縦断
    L1 = C.NX1 * C.DX1
    xs = np.linspace(0.0, L1, 301)
    zs = C.ST1 * (C.LX1 - xs)
    F.rect(a, C.IW1, -2, C.IW2 - C.IW1, 33, F.WINDOW, zorder=0)
    a.fill_between(xs, -2, zs, color=F.GROUND, lw=0, zorder=1)
    a.plot(xs, zs, color=F.GROUND_LINE, lw=1.0, zorder=3)
    a.plot([L1, L1], [-2, 9], color=F.WALL, lw=2.6, zorder=4)
    F.label(a, (C.IW1 + C.IW2) / 2, 28, T('計測区間\nx = %d〜%d m' % (C.IW1, C.IW2), 'window\nx = %d–%d m' % (C.IW1, C.IW2)),
            ha='center', va='center')
    F.arrow(a, (-16, C.ST1 * C.LX1 + 4), (-1, C.ST1 * C.LX1 + 0.5), color=F.FLOW)
    F.label(a, 2, C.ST1 * C.LX1 + 3.5,
            T('区間流入 Q = %.0f m³/s(水)、cs = %.1f\n→ q_m = %.2f m²/s' % (C.QIN, C.CSIN, QM),
              'inflow Q = %.0f m³/s (water), cs = %.1f\n→ q_m = %.2f m²/s' % (C.QIN, C.CSIN, QM)),
            ha='left', va='bottom')
    F.label(a, L1 - 2, 10.5, T('東辺は壁\n(流れが溜まる)', 'east edge: wall\n(the flow ponds)'), ha='right', va='bottom')
    F.label(a, 32, 12, T('一様な斜面 tanθ = %.1f' % C.ST1, 'uniform slope tanθ = %.1f' % C.ST1), ha='center', va='center')
    a.set_xlim(-18, L1 + 6)
    a.set_ylim(-2, 38)
    a.set_xlabel('x (m)')
    a.set_ylabel('z (m)')
    a.set_title(T('(a) 構成 1: 縦断。Voellmy μ = %.1f、ξ = %.0f m/s²、120 s' % (C.MU, C.XI),
                  '(a) Configuration 1: long section. Voellmy μ = %.1f, ξ = %.0f m/s², 120 s' % (C.MU, C.XI)))

    # (b) 構成 1 の平面(縦は引き伸ばしてある)
    F.rect(b, 0, 0, L1, C.NY1 * C.DX1, F.GROUND, zorder=0)
    F.rect(b, C.IW1, 0, C.IW2 - C.IW1, C.NY1 * C.DX1, F.WINDOW, zorder=0.5)
    for j in range(1, C.NY1):
        b.plot([0, L1], [j, j], color='white', lw=0.6, zorder=1)
    for yv in (0.0, C.NY1 * C.DX1):
        b.plot([0, L1], [yv, yv], color=F.WALL, lw=2.4, zorder=3, solid_capstyle='butt')
    b.plot([L1, L1], [0, C.NY1 * C.DX1], color=F.WALL, lw=2.4, zorder=3)
    b.plot([0, 0], [0, C.NY1 * C.DX1], color=F.FLOW, lw=2.4, zorder=3)
    F.arrow(b, (-16, C.NY1 / 2), (-1, C.NY1 / 2), color=F.FLOW)
    F.label(b, 30, C.NY1 / 2, T('%d × %d セル、Δx = %.0f m' % (C.NX1, C.NY1, C.DX1),
                                '%d × %d cells, Δx = %.0f m' % (C.NX1, C.NY1, C.DX1)), ha='center', va='center')
    F.label(b, 125, C.NY1 / 2, T('8 方向\n(既定の p_diagratio)', '8 directions\n(default p_diagratio)'), ha='center', va='center')
    F.note(b, 2, C.NY1 + 1.0, T('西端の 8 セルに区間流入。北・南・東の辺は壁', 'segment inflow on the 8 west cells; walls N, S and E'),
           ha='left', va='bottom')
    b.set_xlim(-18, L1 + 6)
    b.set_ylim(-1.0, C.NY1 + 4.5)
    b.set_yticks([0, C.NY1])
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 構成 1: 平面(縦は引き伸ばしてある)', '(b) Configuration 1: plan (vertical scale stretched)'))

    # (c) 構成 2 の平面
    L2, W2 = C.NX2 * C.DX2, C.NY2 * C.DX2
    F.rect(c, 0, 0, C.XB2, W2, F.GROUND, zorder=0)
    F.rect(c, C.XB2, 0, L2 - C.XB2, W2, F.HIGH, zorder=0, alpha=0.45)
    i0, i1 = C.REL_I
    j0, j1 = C.REL_J
    F.rect(c, (i0 - 1) * C.DX2, (C.NY2 - j1) * C.DX2, (i1 - i0 + 1) * C.DX2, (j1 - j0 + 1) * C.DX2,
           F.SERIES[1], ec=F.TEXT, lw=0.8, zorder=2, alpha=0.75)
    c.plot([C.XB2, C.XB2], [0, W2], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=3)
    for k in range(4):
        xx = (0, L2, L2, 0, 0)
        yy = (0, 0, W2, W2, 0)
        c.plot(xx[k:k + 2], yy[k:k + 2], color=F.WALL, lw=2.4, zorder=4, solid_capstyle='butt')
    F.label(c, (i0 - 1 + i1) / 2 * C.DX2 + 2.5, (C.NY2 - j1 - 1.6) * C.DX2,
            T('崩壊深 D = %.0f m(%d セル)\nt = 1 s に流動化' % (C.REL_D, (i1 - i0 + 1) * (j1 - j0 + 1)),
              'D = %.0f m (%d cells),\nfluidised at t = 1 s' % (C.REL_D, (i1 - i0 + 1) * (j1 - j0 + 1))),
            ha='center', va='top')
    F.label(c, C.XB2 + 1, 17.5, T('遷緩点 x = %.0f m' % C.XB2, 'slope break x = %.0f m' % C.XB2), ha='left', va='center')
    F.label(c, 45, 9.5, T('平坦(z = 0)', 'flat (z = 0)'), ha='center', va='center')
    F.label(c, 15, 17.2, T('斜面 tanθ = %.1f(東へ下る)' % C.ST2, 'slope tanθ = %.1f\n(down to the east)' % C.ST2),
            ha='center', va='center')
    c.set_xlim(-1, L2 + 1)
    c.set_ylim(-1, W2 + 1)
    c.set_aspect('equal')
    c.set_xlabel('x (m)')
    c.set_ylabel('y (m)')
    c.set_title(T('(c) 構成 2: 平面(%d × %d セル、4 辺とも壁)' % (C.NX2, C.NY2),
                  '(c) Configuration 2: plan (%d × %d cells, walls on all edges)' % (C.NX2, C.NY2)))

    # (d) 構成 2 の縦断(放出域の中央の行)
    xd = np.linspace(0, L2, 601)
    zd = z0_conf2(xd)
    d.fill_between(xd, -2.5, zd, color=F.GROUND, lw=0, zorder=1)
    d.plot(xd, zd, color=F.GROUND_LINE, lw=1.0, zorder=3)
    xr = np.linspace((i0 - 1) * C.DX2, i1 * C.DX2, 50)
    d.fill_between(xr, z0_conf2(xr) - C.REL_D, z0_conf2(xr), color=F.SERIES[1], alpha=0.75, lw=0, zorder=2)
    F.label(d, 9.5, 4.2, T('流動化する土塊\n水 λD・固体 (1 − λ)D', 'fluidised mass\nwater λD, solids (1 − λ)D'),
            ha='center', va='top')
    F.dim(d, (16.6, z0_conf2(np.array(15.0)) - C.REL_D), (16.6, z0_conf2(np.array(15.0))), 'D = %.0f m' % C.REL_D,
          offset=(4.2, 0.0))
    d.plot([C.XB2, C.XB2], [-2.5, 8], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=3)
    F.note(d, 59, 1.0, T('τ_y = 4000 Pa\n+ Manning n = 0.03\n低速の土砂を河床に固定\n(f_dbstop = 1)',
                         'τ_y = 4000 Pa\n+ Manning n = 0.03\nslow sediment is fixed\nto the bed (f_dbstop = 1)'),
           ha='right', va='bottom')
    d.set_xlim(0, L2)
    d.set_ylim(-2.5, 13)
    d.set_xlabel('x (m)')
    d.set_ylabel('z (m)')
    d.set_title(T('(d) 構成 2: 縦断(放出域の中央の行)。90 s', '(d) Configuration 2: long section (middle row of the release). 90 s'))
    F.save(fig, 'setup.webp')


def voellmy():
    st = load_state('save', C.NX1, C.NY1)
    x = (np.arange(C.NX1) + 0.5) * C.DX1
    ht = st['h'] + st['hs']
    hm = ht.mean(axis=0)
    cc = np.where(ht > 1e-9, st['hs'] / np.maximum(ht, 1e-12), np.nan).mean(axis=0)
    w = (x >= C.IW1) & (x <= C.IW2)
    cells = ht[:, w].ravel()
    mean = cells.mean()
    cv = cells.std() / mean
    cmix = st['hs'][:, w].sum() / ht[:, w].sum()
    z0 = np.tile(C.ST1 * (C.LX1 - x), (C.NY1, 1))
    dz = st['z'] - z0
    # 台帳は Check_volcano.py と同じ順の逐次和(numpy の和とは丸めが違う)
    wres = sum(st['h'].ravel().tolist()) - C.QIN * C.TT1
    sres = sum(st['hs'].ravel().tolist()) + (1.0 - C.PORO) * sum(dz.ravel().tolist()) - C.CSIN * C.QIN * C.TT1

    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], hspace=0.48, wspace=0.34)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 全長
    F.rect(a, C.IW1, 0, C.IW2 - C.IW1, 4.2, F.WINDOW, zorder=0)
    a.plot(x, hm, color=F.SERIES[0], lw=1.4, label=T('ENCflow(全行平均)', 'ENCflow (mean of all rows)'))
    a.axhline(HANA, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label=T('解析解 %.4f m' % HANA, 'analytic %.4f m' % HANA))
    F.note(a, (C.IW1 + C.IW2) / 2, 3.9, T('計測区間', 'window'), ha='center', va='top')
    F.note(a, 117, 1.3, T('東の壁で溜まる\n(東端 %.2f m)' % hm[-1], 'ponding at the east wall\n(%.2f m at the end)' % hm[-1]),
           ha='right', va='bottom')
    a.set_xlim(0, C.NX1 * C.DX1)
    a.set_ylim(0, 4.2)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('混合流動深 h_t (m)', 'mixture depth h_t (m)'))
    a.set_title(T('(a) 120 s の流動深(全長)', '(a) Depth at 120 s (whole slope)'))
    a.legend(loc='center left')
    F.grid(a)

    # (b) 拡大: 解析解と許容
    F.rect(b, C.IW1, HANA * (1 - C.TOL_ANA), C.IW2 - C.IW1, 2 * C.TOL_ANA * HANA, F.BAND, zorder=0.5)
    b.plot([], [], color=F.BAND, lw=6, label=T('項目 3 の許容(解析解 ±1 %)', 'item 3 tolerance (analytic ±1 %)'))
    b.plot(x, hm, color=F.SERIES[0], lw=0, marker='o', ms=3.0, label=T('ENCflow(全行平均)', 'ENCflow (mean of all rows)'))
    b.axhline(HANA, color=F.THEORY, lw=1.0, label=T('解析解(補正 2、斜面に沿う式)', 'analytic (correction 2, along the slope)'))
    b.axhline(H01, color=F.THEORY, lw=1.0, ls=(0, (4, 2)),
              label=T('水平の式(補正 0・1)%.4f m' % H01, 'horizontal form (corrections 0, 1) %.4f m' % H01))
    b.set_xlim(0, 125)
    b.set_ylim(0.336, 0.366)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('混合流動深 h_t (m)', 'mixture depth h_t (m)'))
    b.set_title(T('(b) 拡大(x = 0〜125 m)', '(b) Close-up (x = 0–125 m)'))
    b.legend(loc='lower right')
    F.grid(b)

    # (c) 濃度
    F.rect(c, C.IW1, CANA - TOL_C, C.IW2 - C.IW1, 2 * TOL_C, F.BAND, zorder=0.5)
    c.plot([], [], color=F.BAND, lw=6, label=T('項目 3 の許容(±0.02)', 'item 3 tolerance (±0.02)'))
    c.plot(x, cc, color=F.SERIES[0], lw=1.2, label=T('ENCflow C = hs/(h + hs)(全行平均)', 'ENCflow C = hs/(h + hs) (mean of all rows)'))
    c.axhline(CANA, color=F.THEORY, lw=0.9, ls=(0, (4, 2)), label='cs/(1 + cs) = %.3f' % CANA)
    c.set_xlim(0, C.NX1 * C.DX1)
    c.set_ylim(0.38, 0.5)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('混合体積濃度 C', 'volume concentration C'))
    c.set_title(T('(c) 濃度', '(c) Concentration'))
    c.legend(loc='lower left')
    F.grid(c)

    # (d) 判定の値
    items = [(T('1 水の台帳', '1 water ledger'), abs(wres) / C.TOL_SUM, '%.1e m·cell' % wres),
             (T('2 固体の台帳', '2 solid ledger'), abs(sres) / C.TOL_SUM, '%.1e m·cell' % sres),
             (T('3 区間の平均', '3 window mean'), abs(mean - HANA) / HANA / C.TOL_ANA,
              T('相対 %.1e', 'relative %.1e') % (abs(mean - HANA) / HANA)),
             (T('3 変動係数', '3 variation (CV)'), cv / C.TOL_CV, '%.1e' % cv),
             (T('3 濃度', '3 concentration'), abs(cmix - CANA) / TOL_C, '|C − %.3f| = %.0e' % (CANA, abs(cmix - CANA)))]
    judge_panel(d, items, T('(d) 判定の値と許容', '(d) Judged values and limits'))
    F.save(fig, 'voellmy.webp')


def tauy():
    st = load_state('save_ty', C.NX2, C.NY2)
    x = (np.arange(C.NX2) + 0.5) * C.DX2
    z0 = np.tile(z0_conf2(x), (C.NY2, 1))
    dz = st['z'] - z0
    db = np.loadtxt(os.path.join(HERE, 'dbinit.txt'))
    rel = db > 0
    flat = np.tile(x >= C.XB2, (C.NY2, 1))
    sres = sum(st['hs'].ravel().tolist()) + (1.0 - C.PORO) * sum(dz.ravel().tolist())   # Check と同じ順の逐次和
    ero = dz[rel].min()
    dep = dz[flat].max()
    frac = st['hs'].sum() / ((1.0 - C.PORO) * C.REL_D * rel.sum())
    L2, W2 = C.NX2 * C.DX2, C.NY2 * C.DX2
    i0, i1 = C.REL_I
    j0, j1 = C.REL_J

    fig = F.plt.figure(figsize=(11.0, 6.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.72, 1.0], hspace=0.38, wspace=0.42)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    def frame(ax):
        ax.plot([C.XB2, C.XB2], [0, W2], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
        ax.add_patch(F.plt.Rectangle(((i0 - 1) * C.DX2, (C.NY2 - j1) * C.DX2), (i1 - i0 + 1) * C.DX2,
                                     (j1 - j0 + 1) * C.DX2, fill=False, ec=F.TEXT, lw=0.9, ls=(0, (3, 2))))
        ax.set_xlim(0, L2)
        ax.set_ylim(0, W2)
        ax.set_aspect('equal')
        ax.set_xlabel('x (m)')
        ax.set_ylabel('y (m)')

    # (a) 地形変化
    vmax = 1.6
    im = a.imshow(dz, origin='upper', extent=[0, L2, 0, W2], cmap='RdBu_r', vmin=-vmax, vmax=vmax, interpolation='nearest')
    frame(a)
    cb = fig.colorbar(im, ax=a, shrink=0.75, pad=0.02)
    cb.set_label(T('z − z₀ (m)', 'z − z₀ (m)'))
    F.note(a, 1, 1, T('点線の枠: 放出域。破線: 遷緩点', 'dotted box: release; dashed: slope break'), ha='left', va='bottom',
           fontsize=7.5)
    a.set_title(T('(a) 90 s の地形変化', '(a) Terrain change at 90 s'))

    # (b) 残っている流動中の土砂
    hsmm = np.where(st['hs'] > 1e-7, st['hs'] * 1000.0, np.nan)
    im = b.imshow(hsmm, origin='upper', extent=[0, L2, 0, W2], cmap='Reds', vmin=0, vmax=6, interpolation='nearest')
    frame(b)
    cb = fig.colorbar(im, ax=b, shrink=0.75, pad=0.02)
    cb.set_label(T('hs (mm)', 'hs (mm)'))
    b.set_title(T('(b) 90 s に残っている流動中の土砂 hs', '(b) Sediment still in motion at 90 s, hs'))

    # (c) 放出域の中央の行の縦断
    jm = j0 + (j1 - j0) // 2                       # 中央の 2 行 j = jm, jm + 1(配列の行は j − 1)
    mid = [jm - 1, jm]
    xs, zs0 = F.steps(x, z0[0])
    _, zs1 = F.steps(x, st['z'][mid].mean(axis=0))
    c.fill_between(xs, -2.5, np.minimum(zs0, zs1), color=F.GROUND, lw=0, zorder=1)
    c.fill_between(xs, zs0, zs1, where=zs1 > zs0, color=F.SERIES[1], alpha=0.8, lw=0, zorder=2,
                   label=T('堆積', 'deposit'))
    c.fill_between(xs, zs1, zs0, where=zs1 < zs0, color='white', lw=0, zorder=2)
    c.plot(xs, zs0, color=F.GROUND_LINE, lw=0.9, ls=(0, (3, 2)), zorder=3, label=T('初めの地盤 z₀', 'initial ground z₀'))
    c.plot(xs, zs1, color=F.THEORY, lw=1.1, zorder=4, label=T('90 s の地盤 z', 'ground z at 90 s'))
    c.plot([C.XB2, C.XB2], [-2.5, 13], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    c.set_xlim(0, 45)
    c.set_ylim(-2.5, 13)
    c.set_xlabel('x (m)')
    c.set_ylabel('z (m)')
    c.set_title(T('(c) 放出域の中央の 2 行の縦断(平均)', '(c) Long section, mean of the 2 middle rows of the release'))
    c.legend(loc='upper right')
    F.grid(c)

    # (d) 判定の値
    items = [(T('1 固体の台帳', '1 solid ledger'), abs(sres) / C.TOL_SUM, '%.1e m·cell' % sres),
             (T('2 放出域の低下', '2 lowering, release'), 1.0 / -ero, 'min dz = %.3f m (< −1)' % ero),
             (T('2 平坦部の堆積', '2 deposit, flat'), C.MIN_DEP / dep, 'max dz = %.3f m (> 0.01)' % dep),
             (T('3 残っている固体', '3 solids left'), frac / C.FRAC_STOP, '%.4f (< 0.3)' % frac)]
    judge_panel(d, items, T('(d) 判定の値と許容', '(d) Judged values and limits'))
    F.note(d, 1.2e-6, -0.62, T('項目 2 は 1/|min dz|・0.01/max dz', 'item 2 plotted as 1/|min dz| and 0.01/max dz'),
           ha='left', va='bottom', fontsize=7)
    F.save(fig, 'tauy.webp')


if __name__ == '__main__':
    setup()
    voellmy()
    tauy()
