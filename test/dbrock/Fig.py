#!/usr/bin/env python3
"""test/dbrock の図: 土石流による岩盤侵食(f_rockinc の rock_kdb)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力を作る make_init.py の関数と定数から描く(水路・行ごとの初期の被覆と侵食性倍率・
db8 の凹凸・db2 の箱・db5 の連鎖)。結果図は ./Run.sh が残す save_*/ の state.dat・geomorph_rockinc.dat
(倍精度)を Check_dbrock.py の読み込み関数で読み、自己被覆の解析解との比較(db1・db8)、交互計算の
段ごとの累積下刻(db5)、箱の累積下刻の分布(db2)、判定の値と許容の比を描く。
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
os.chdir(HERE)                                   # Check_dbrock の関数は相対パスで save_* を読む
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_dbrock as C  # noqa: E402
from make_init import (NX, NY, DX, IC, J1, J2, sd1, fr1, EPS8,  # noqa: E402
                       NX2, NY2, DX2, YB2, SDR, J1R, J2R, z2, sd2)

ROWS = np.arange(1, NY + 1)
YC = (ROWS - 0.5) * DX                           # 行の中心の北端からの距離 (m)


def setup():
    fig = F.plt.figure(figsize=(11.0, 9.6))
    gs = fig.add_gridspec(3, 6, height_ratios=[0.55, 0.75, 1.15], hspace=0.62, wspace=1.1)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :3])
    c = fig.add_subplot(gs[1, 3:])
    d = fig.add_subplot(gs[2, :2])
    e = fig.add_subplot(gs[2, 2:4])
    f = fig.add_subplot(gs[2, 4:])

    # (a) 水路の平面(北を左に回して描く。横 = 北端からの距離、縦 = 列。縦は引き伸ばす)
    ys = 2.0
    L = NY * DX
    for col in range(NX):
        F.rect(a, 0, col * DX * ys, L, DX * ys, F.WATER if col == IC - 1 else F.HIGH)
    F.rect(a, (J1 - 1) * DX, (IC - 1) * DX * ys, (J2 - J1 + 1) * DX, DX * ys, F.WINDOW, zorder=2)
    F.cellgrid(a, 0, L, 0, NX * DX * ys, dx=DX, dy=DX * ys, color='white', lw=0.4)
    F.arrow(a, (-7, (IC - 0.5) * DX * ys), (-0.4, (IC - 0.5) * DX * ys))
    F.label(a, -0.6, NX * DX * ys + 0.3, T('区間流入 (2, 1): 清水 0.5 m³/s\n+ 土砂 h_s/h = 0.5(C = 1/3)',
                                          'inflow (2, 1): water 0.5 m³/s\n+ solids h_s/h = 0.5 (C = 1/3)'),
            ha='left', va='bottom')
    F.arrow(a, (L + 0.4, (IC - 0.5) * DX * ys), (L + 7, (IC - 0.5) * DX * ys))
    F.label(a, L + 0.6, NX * DX * ys + 0.3, T('南辺は自由流出', 'free outflow\nat the south edge'), ha='right', va='bottom')
    F.label(a, (J1 + J2) / 2 - 0.5, (IC - 0.5) * DX * ys,
            T('判定する行 11〜50(db1・db8)', 'rows judged 11–50 (db1, db8)'), ha='center', va='center')
    F.label(a, 5.0, (IC - 0.5) * DX * ys, T('水路(列 2)', 'channel (column 2)'), ha='center', va='center')
    F.label(a, 30, 0.5 * DX * ys, T('乾いた地盤(河床 + 2 m)', 'dry ground (bed + 2 m)'), ha='center', va='center')
    F.label(a, 30, 2.5 * DX * ys, T('乾いた地盤(河床 + 2 m)', 'dry ground (bed + 2 m)'), ha='center', va='center')
    a.set_xlim(-8, L + 8)
    a.set_ylim(-0.3, NX * DX * ys + 2.4)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.set_xlabel(T('北端からの距離 (m)  ― 3 × 60 セル、Δx = 1 m、南へ勾配 0.2、n = 0.05(db1・db3・db5・db8 の水路)',
                   'distance from the north edge (m)  ― 3 × 60 cells, Δx = 1 m, slope 0.2 to the south, n = 0.05 '
                   '(channel of db1, db3, db5, db8)'))
    a.set_title(T('(a) 水路の平面(北が左。縦は引き伸ばしてある)', '(a) Channel plan (north at the left; vertical scale stretched)'))

    # (b) 行ごとの初期の被覆 H0、(c) 侵食性倍率 f_r
    h0 = np.array([sd1(IC, j) for j in ROWS])
    fr = np.array([fr1(IC, j) for j in ROWS])
    for ax, v, col, ylab, ttl in (
            (b, h0 * 100, F.SERIES[0], T('初期の被覆 H0 (cm)', 'initial cover H0 (cm)'),
             T('(b) 初期の被覆(4 行周期: 0・2・4・6 cm)', '(b) Initial cover (4-row period: 0, 2, 4, 6 cm)')),
            (c, fr, F.SERIES[1], T('侵食性倍率 f_r', 'erodibility multiplier f_r'),
             T('(c) 侵食性倍率(0〜2。9 行周期でずれる)', '(c) Erodibility multiplier (0–2; shifts with a 9-row period)'))):
        ax.axvspan(J1 - 0.5, J2 + 0.5, color=F.WINDOW, lw=0, zorder=0)
        ax.bar(ROWS, v, width=0.8, color=col, lw=0, zorder=2)
        ax.set_xlim(0.3, NY + 0.7)
        ax.set_xlabel(T('行 j(北から。db8 と db5 も同じ水路)', 'row j (from the north; db8 and db5 use the same channel)'))
        ax.set_ylabel(ylab)
        ax.set_title(ttl)
        F.grid(ax, axis='y')
    for j in ROWS[fr == 0.0]:
        F.note(c, j, 0.05, '0', ha='center', va='bottom', color=F.TEXT)
    F.note(c, NY + 0.5, 2.12, T('「0」は倍率 0 の行(削れない。判定 DB1-3)', '"0": rows with multiplier 0 (no erosion; item DB1-3)'),
           ha='right', va='bottom')
    c.set_ylim(0, 2.35)
    b.set_ylim(0, 7.4)

    # (d) db8 の 2 セル周期の凹凸(行 18〜27 の拡大。平面からのずれ)
    jj = np.arange(18, 28)
    dev = np.array([EPS8 * (-1) ** j for j in jj]) * 1000
    xs, zs = F.steps((jj - 0.5) * DX, dev)
    d.fill_between(xs, -8, zs, color=F.GROUND, lw=0)
    d.plot(xs, zs, color=F.GROUND_LINE, lw=1.0)
    d.axhline(0, color=F.TEXT2, lw=0.6, ls=(0, (3, 2)))
    for j, lab in ((22, T('凸: 下流へ\ntanθ = 0.21', 'crest:\ndownstream tanθ = 0.21')),
                   (23, T('凹: 下流へ\ntanθ = 0.19', 'trough:\ndownstream tanθ = 0.19'))):
        F.label(d, (j - 0.5) * DX, EPS8 * 1000 * (-1) ** j + (1.4 if j % 2 == 0 else -1.4), lab,
                ha='center', va='bottom' if j % 2 == 0 else 'top', fontsize=7)
    F.arrow(d, (17.4, 10.2), (19.6, 10.2))
    F.note(d, 19.8, 10.2, T('流れ(南へ)', 'flow (to the south)'), ha='left', va='center')
    d.set_xlim(17, 27)
    d.set_ylim(-11, 12)
    d.set_xlabel(T('北端からの距離 (m)', 'distance from the north edge (m)'))
    d.set_ylabel(T('勾配 0.2 の平面からのずれ (mm)', 'deviation from the 0.2 plane (mm)'))
    d.set_title(T('(d) db8: ±5 mm の 2 セル周期の凹凸', '(d) db8: ±5 mm two-cell bumps'))
    F.note(d, 17.2, -10.6, T('行 11〜50。裸岩、f_r = 1', 'rows 11–50; bare rock, f_r = 1'), ha='left', va='bottom')

    # (e) db2 の箱の縦断(四周壁。斜面 → 遷緩点 → 平坦)
    y2 = (np.arange(1, NY2 + 1) - 0.5) * DX2
    zb2 = np.array([z2(1, j) for j in range(1, NY2 + 1)])
    xs2, zs2 = F.steps(y2, zb2)
    e.fill_between(xs2, -1.0, zs2, color=F.GROUND, lw=0)
    e.plot(xs2, zs2, color=F.GROUND_LINE, lw=0.9)
    yr0, yr1 = (J1R - 1) * DX2, J2R * DX2
    zr = np.array([z2(1, j) for j in range(J1R, J2R + 1)])
    for k, j in enumerate(range(J1R, J2R + 1)):
        e.fill_between([(j - 1) * DX2, j * DX2], [zr[k]] * 2, [zr[k] + SDR * 2.0] * 2, facecolor=F.HIGH,
                       edgecolor=F.GROUND_LINE, lw=0, hatch='///')
    for yy in (0.0, NY2 * DX2):
        e.plot([yy, yy], [-1.0, 12.0], color=F.WALL, lw=2.4)
    e.axvline(YB2, color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
    F.label(e, yr1 + 0.8, z2(1, J2R) + 1.4, T('崩壊域 行 3〜8: 土層 0.6 m、\nt = 1 s に 0.5 m を流動化\n(厚さは 2 倍で表示)',
                                          'release rows 3–8: soil 0.6 m,\n0.5 m mobilised at t = 1 s\n(thickness ×2)'),
            ha='left', va='bottom', fontsize=7)
    F.label(e, 27.0, 1.2, T('ほかは被覆 0.02 m', 'cover 0.02 m elsewhere'), ha='left', va='bottom', fontsize=7)
    F.label(e, YB2 + 0.4, 5.5, T('遷緩点\ny = 25 m', 'slope break\ny = 25 m'), ha='left', va='center', fontsize=7)
    e.set_xlim(-1.5, NY2 * DX2 + 1.5)
    e.set_ylim(-1.0, 12.0)
    e.set_xlabel(T('北端からの距離 y (m)', 'distance from the north edge y (m)'))
    e.set_ylabel(T('標高 (m)', 'elevation (m)'))
    e.set_title(T('(e) db2: 四周壁の箱(10 × 40 セル)', '(e) db2: closed box (10 × 40 cells)'))
    F.note(e, 1.0, 11.4, T('勾配 0.4', 'slope 0.4'), ha='left', va='top')
    F.grid(e)

    # (f) db5 の連鎖と途中の save からの継続(四角と矢印の図)
    f.set_xlim(0, 10)
    f.set_ylim(0, 10)
    f.axis('off')
    boxes = [(0.0, 7.2, T('db5_f1\n出水 100 s\n(流水の剥離)', 'db5_f1\nflood 100 s\n(plucking)'), F.WATER),
             (3.5, 7.2, T('db5_d\n土石流 100 s\n(交換なし)', 'db5_d\ndebris flow\n100 s\n(no exchange)'), F.WINDOW),
             (7.0, 7.2, T('db5_f2\n出水 50 s\n(h_s を堆積)', 'db5_f2\nflood 50 s\n(h_s is\ndeposited)'), F.WATER)]
    for x0, y0, txt, col in boxes:
        F.rect(f, x0, y0, 3.0, 2.3, col, ec=F.TEXT2, lw=0.6)
        f.text(x0 + 1.5, y0 + 1.15, txt, ha='center', va='center', fontsize=7, color=F.TEXT)
    for x0 in (3.0, 6.5):
        f.annotate('', xy=(x0 + 0.5, 8.35), xytext=(x0, 8.35),
                   arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=1.0, mutation_scale=9))
    F.note(f, 5.0, 6.7, T('save_db5 を次の段が復元(f_state_restore = 2)', 'next stage restores save_db5 (f_state_restore = 2)'),
           ha='center', va='top', fontsize=7)
    F.rect(f, 0.0, 3.6, 10.0, 1.4, F.WINDOW, ec=F.TEXT2, lw=0.6)
    f.text(5.0, 4.3, T('db2: 土石流 0〜20 s(通し)', 'db2: debris flow 0–20 s (straight run)'),
           ha='center', va='center', fontsize=7, color=F.TEXT)
    F.rect(f, 0.0, 1.6, 4.9, 1.4, F.WINDOW, ec=F.TEXT2, lw=0.6)
    F.rect(f, 5.1, 1.6, 4.9, 1.4, F.WINDOW, ec=F.TEXT2, lw=0.6)
    f.text(2.45, 2.3, T('db5_rt1: 0〜10 s', 'db5_rt1: 0–10 s'), ha='center', va='center', fontsize=7, color=F.TEXT)
    f.text(7.55, 2.3, T('db5_rt2: 10〜20 s\n(再開)', 'db5_rt2: 10–20 s\n(restart)'), ha='center', va='center',
           fontsize=7, color=F.TEXT)
    F.note(f, 5.0, 1.3, T('20 s の save が db2 とバイト一致(DB5-0)', '20-s save byte-identical to db2 (DB5-0)'),
           ha='center', va='top', fontsize=7)
    f.set_title(T('(f) db5: 交互計算の連鎖と再開', '(f) db5: alternating chain and restart'))
    F.save(fig, 'setup.webp')


def db1_rows(save, sd0, frf):
    """行 J1〜J2 の (行, 計算の H, 解析解の H, 相対誤差, τ_d, Ri)。解析解は Check_dbrock.check_db1 と同じ式。"""
    h, z, sd, hs = C.load_state(save, NX, NY)
    ri = C.load_ri(save, NX, NY)
    i = IC - 1
    out = []
    for j in range(J1 - 1, J2):
        frj = frf(j + 1)
        e, taud, _ = C.ed0(h[j][i], hs[j][i], z[j - 1][i], z[j][i], z[j + 1][i], frj)
        hh0 = sd0(j + 1)
        ha = C.HS * math.log(math.exp(hh0 / C.HS) + e * C.T1 / C.HS)
        lhs = math.exp(sd[j][i] / C.HS) - math.exp(hh0 / C.HS)
        rhs = e * C.T1 / C.HS
        err = abs(lhs / rhs - 1.0) if rhs > 0 else float('nan')
        out.append((j + 1, sd[j][i], ha, err, taud, ri[j][i], hh0))
    return out


def judged():
    """判定の値と許容(Check_dbrock.py と同じ量。表示用に 値 / 許容 を返す)"""
    area, area2 = DX * DX, DX2 * DX2
    r1 = db1_rows('save_db1', lambda j: sd1(IC, j), lambda j: fr1(IC, j))
    e11 = max(v[3] for v in r1 if not math.isnan(v[3]))
    _, z, sd, _ = C.load_state('save_db1', NX, NY)
    _, _, sdb, _ = C.load_state('save_db1_dtg', NX, NY)
    i = IC - 1
    e12 = max(abs(sdb[j][i] - sd[j][i]) / max(sd[j][i], 1e-30)
              for j in range(J1 - 1, J2) if fr1(IC, j + 1) != 0.0)
    e14 = max(abs(z[j][i] - (10.0 + 0.2 * (NY - j - 0.5) * DX)) for j in range(NY))
    h2, zz, ss, hs2 = C.load_state('save_db2', NX2, NY2)
    r2 = C.load_ri('save_db2', NX2, NY2)
    vd = C.ledger('Screen_db2.log')
    cells2 = [(j, ii) for j in range(NY2) for ii in range(NX2)]
    shs = sum(max(hs2[j][ii], 0.0) for j, ii in cells2) * area2
    tot = shs + (1 - C.LAM) * sum(zz[j][ii] - z2(ii + 1, j + 1) for j, ii in cells2) * area2
    mob = shs + (1 - C.LAM) * sum(ss[j][ii] - sd2(ii + 1, j + 1) for j, ii in cells2) * area2
    e23 = max(abs((ss[j][ii] - sd2(ii + 1, j + 1)) - (zz[j][ii] - z2(ii + 1, j + 1)) - r2[j][ii]) for j, ii in cells2)
    e23b = abs(sum(r2[j][ii] for j, ii in cells2) * area2 / vd - 1.0)
    rr = [C.load_ri('save_db5_' + s, NX, NY) for s in ('f1', 'd', 'f2')]
    st = [C.load_state('save_db5_' + s, NX, NY) for s in ('f1', 'd', 'f2')]
    v = [C.ledger_line('Screen_db5_f1.log', C.PLUCK, ''), C.ledger_line('Screen_db5_d.log', C.ERODE, ''),
         C.ledger_line('Screen_db5_f2.log', C.PLUCK, '')]
    cells = [(j, ii) for j in range(NY) for ii in range(NX)]
    e51 = 0.0
    for k in range(3):
        s = sum(rr[k][j][ii] - (rr[k - 1][j][ii] if k else 0.0) for j, ii in cells) * area
        e51 = max(e51, abs(s / v[k] - 1.0))
    dep = C.ledger_line('Screen_db5_f2.log', C.DEPOSIT, '')
    shsd = sum(max(st[1][3][j][ii], 0.0) for j, ii in cells) * area
    e54 = 0.0
    for k in (1, 2):
        for j, ii in cells:
            dr = (st[k][1][j][ii] - st[k][2][j][ii]) - (st[k - 1][1][j][ii] - st[k - 1][2][j][ii])
            e54 = max(e54, abs(dr + rr[k][j][ii] - rr[k - 1][j][ii]))
    r8 = db1_rows('save_db8', lambda j: 0.0, lambda j: 1.0)
    e81 = max(v8[3] for v8 in r8)
    return [('DB1-1', e11, C.TOL_DB1), ('DB1-2', e12, C.TOL_SAME), ('DB1-4', e14, 1e-12),
            ('DB2-1', abs(tot), C.TOL_SUM * max(1.0, shs)), ('DB2-2', abs(mob / ((1 - C.LAM) * vd) - 1.0), C.TOL_LEDGER),
            ('DB2-3 (Ri)', e23, C.TOL_RI), ('DB2-3 (ΣRi)', e23b, C.TOL_LEDGER),
            ('DB5-1', e51, C.TOL_LEDGER), ('DB5-2', abs(dep / shsd - 1.0), C.TOL_LEDGER), ('DB5-4', e54, C.TOL_RI),
            ('DB8-1', e81, C.TOL_DB1)]


def result():
    fig = F.plt.figure(figsize=(11.4, 8.0))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.48, wspace=0.34)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])
    gsb = gs[1, :].subgridspec(1, 2, width_ratios=[2.15, 1.0], wspace=0.5)
    d = fig.add_subplot(gsb[0, 0])
    e = fig.add_subplot(gsb[0, 1])

    # (a) db1: 600 s 後の被覆 H と解析解
    r1 = db1_rows('save_db1', lambda j: sd1(IC, j), lambda j: fr1(IC, j))
    jj = np.array([v[0] for v in r1])
    a.bar(jj, [v[6] * 100 for v in r1], width=0.8, color=F.BAND, lw=0, label=T('初期の被覆 H0', 'initial cover H0'))
    a.plot(jj, [v[2] * 100 for v in r1], ls='none', marker='_', ms=11, mew=1.8, color=F.THEORY,
           label=T('解析解', 'analytical'))
    a.plot(jj, [v[1] * 100 for v in r1], ls='none', marker='o', ms=4.5, color=F.SERIES[0], mec='white', mew=0.5,
           label=T('計算(save_db1、600 s)', 'run (save_db1, 600 s)'))
    for v in r1:
        if fr1(IC, v[0]) == 0.0:
            F.note(a, v[0], v[1] * 100 + 0.6, '0', ha='center', va='bottom', color=F.TEXT, fontsize=7)
    a.set_xlim(J1 - 1, J2 + 1)
    a.set_ylim(0, 27)
    a.set_xlabel(T('行 j', 'row j'))
    a.set_ylabel(T('被覆 H = sd (cm)', 'cover H = sd (cm)'))
    a.set_title(T('(a) db1: 自己被覆(τ_d = 677.2 Pa)', '(a) db1: self-cover (τ_d = 677.2 Pa)'))
    a.legend(loc='upper left', fontsize=7, ncol=1)
    F.note(a, J2 + 0.5, 26.4, T('「0」: 倍率 0 の行(H = H0)', '"0": multiplier 0 (H = H0)'), ha='right', va='top', fontsize=7)
    F.grid(a, axis='y')

    # (b) db8: 凹凸の行ごとの累積下刻 Ri と解析解
    r8 = db1_rows('save_db8', lambda j: 0.0, lambda j: 1.0)
    for par, col, lab in ((0, F.SERIES[0], T('凸の行(j が偶数)', 'crest rows (even j)')),
                          (1, F.SERIES[1], T('凹の行(j が奇数)', 'trough rows (odd j)'))):
        sel = [v for v in r8 if v[0] % 2 == par]
        b.plot([v[0] for v in sel], [v[5] * 100 for v in sel], ls='none', marker='o', ms=4.5, color=col,
               mec='white', mew=0.5, label=lab)
    b.plot([v[0] for v in r8], [v[2] * 100 for v in r8], ls='none', marker='_', ms=9, mew=1.6, color=F.THEORY,
           label=T('解析解', 'analytical'))
    num = sum(((-1) ** v[0]) * v[5] for v in r8)
    den = sum(v[5] for v in r8)
    taus_c = [v[4] for v in r8 if v[0] % 2 == 0]
    taus_t = [v[4] for v in r8 if v[0] % 2 == 1]
    F.note(b, J1, 13.62, T('τ_d: 凸 %.0f〜%.0f Pa、凹 %.0f〜%.0f Pa\nΣ(−1)^j Ri / ΣRi = %+.4f(判定 DB8-2 > 0)'
                           % (min(taus_c), max(taus_c), min(taus_t), max(taus_t), num / den),
                           'τ_d: crest %.0f–%.0f Pa, trough %.0f–%.0f Pa\nΣ(−1)^j Ri / ΣRi = %+.4f (item DB8-2 > 0)'
                           % (min(taus_c), max(taus_c), min(taus_t), max(taus_t), num / den)),
           ha='left', va='bottom', fontsize=7)
    b.set_xlim(J1 - 1, J2 + 1)
    b.set_ylim(13.6, 15.6)
    b.set_xlabel(T('行 j', 'row j'))
    b.set_ylabel(T('累積下刻 Ri (cm)', 'cumulative incision Ri (cm)'))
    b.set_title(T('(b) db8: 2 セル周期の凹凸の上(600 s)', '(b) db8: over the two-cell bumps (600 s)'))
    b.legend(loc='upper left', fontsize=7)
    F.grid(b, axis='y')

    # (c) db5: 段ごとの累積下刻 Ri の縦断
    labs = (T('出水 db5_f1(100 s)', 'flood db5_f1 (100 s)'), T('+ 土石流 db5_d(100 s)', '+ debris flow db5_d (100 s)'),
            T('+ 出水 db5_f2(50 s)', '+ flood db5_f2 (50 s)'))
    for k, s in enumerate(('f1', 'd', 'f2')):
        ri = C.load_ri('save_db5_' + s, NX, NY)
        c.step(ROWS, [ri[j][IC - 1] * 100 for j in range(NY)], where='mid', color=F.SERIES[k], lw=1.0, label=labs[k])
    c.set_xlim(0.5, NY + 0.5)
    c.set_ylim(0, 22)
    c.set_xlabel(T('行 j', 'row j'))
    c.set_ylabel(T('累積下刻 Ri (cm)', 'cumulative incision Ri (cm)'))
    c.set_title(T('(c) db5: 出水 → 土石流 → 出水', '(c) db5: flood → debris flow → flood'))
    c.legend(loc='upper left', fontsize=7)
    F.grid(c, axis='y')

    # (d) db2: 箱の累積下刻 Ri の分布(北を左に回して描く)
    r2 = np.array(C.load_ri('save_db2', NX2, NY2)) * 1000      # [行 j, 列 i] (mm)
    cmap = LinearSegmentedColormap.from_list('ri', ['#ffffff', F.SERIES[0], '#0b2f66'])
    im = d.imshow(r2.T, origin='lower', extent=(0, NY2 * DX2, 0, NX2 * DX2), cmap=cmap, vmin=0,
                  vmax=float(r2.max()), interpolation='nearest', aspect='equal')
    d.add_patch(F.plt.Rectangle(((J1R - 1) * DX2, 0), (J2R - J1R + 1) * DX2, NX2 * DX2, fill=False,
                                ec=F.TEXT, lw=1.0, ls=(0, (3, 2))))
    d.axvline(YB2, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    for spine in d.spines.values():
        spine.set_visible(True)
        spine.set_color(F.WALL)
        spine.set_linewidth(2.0)
    F.label(d, (J1R - 1) * DX2 + 0.3, NX2 * DX2 - 0.4, T('崩壊域', 'release'), ha='left', va='top', fontsize=7)
    F.label(d, YB2 + 0.4, NX2 * DX2 - 0.4, T('遷緩点', 'slope break'), ha='left', va='top', fontsize=7)
    cax = make_axes_locatable(d).append_axes('right', size='1.6%', pad=0.08)
    cb = fig.colorbar(im, cax=cax)
    cb.set_label(T('累積下刻 Ri (mm)', 'cumulative incision Ri (mm)'))
    vd = C.ledger('Screen_db2.log')
    d.set_xlabel(T('北端からの距離 y (m)  ― 20 s。台帳(削った岩盤のかさ体積)%.3f m³、最大 Ri %.1f mm'
                   % (vd, r2.max()),
                   'distance from the north edge y (m)  ― 20 s; ledger (bulk rock eroded) %.3f m³, max Ri %.1f mm'
                   % (vd, r2.max())))
    d.set_ylabel('x (m)')
    d.set_title(T('(d) db2: 箱の累積下刻の分布(四周は壁)', '(d) db2: cumulative incision in the box (walls all round)'))

    # (e) 判定の値 / 許容(対数。1 を超えると不合格)
    items = judged()
    yy = np.arange(len(items))[::-1]
    F.band(e, 1e-7, 1.0, axis='x')
    e.axvline(1.0, color=F.THEORY, lw=0.9)
    for y0, (name, val, tol) in zip(yy, items):
        e.plot([max(val / tol, 1.2e-7)], [y0], marker='o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.6, ls='none')
        F.note(e, 2.0, y0, '%.1e / %.0e' % (val, tol), va='center', fontsize=6.5, color=F.TEXT)
    e.set_yticks(yy)
    e.set_yticklabels([n for n, _, _ in items], fontsize=7.5)
    e.set_xscale('log')
    e.set_xlim(1e-7, 3e3)
    e.set_ylim(-0.8, len(items) - 0.2)
    e.set_xticks([1e-6, 1e-4, 1e-2, 1])
    e.set_xlabel(T('判定の値 / 許容(灰色が合格の範囲)', 'judged value / tolerance (grey: pass)'))
    e.set_title(T('(e) 判定の値と許容', '(e) Judged values and tolerances'))
    F.grid(e, axis='x')
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    if os.path.exists(os.path.join(HERE, 'save_db5_f2', 'geomorph_rockinc.dat')):
        result()
    else:
        print('save_db5_f2/ not found: run ./Run.sh first (only the setup figure was drawn)')
