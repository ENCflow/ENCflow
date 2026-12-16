#!/usr/bin/env python3
"""test/wfswash の図: 遡上域の輸送(f_wfswash)の検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result_rate.webp・figs/result_profile.webp・
                          figs/result_longshore.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は make_z.py が書く地形(z_*.txt。./Run.sh が最初に作る)と param_*.txt の値から描く。結果図は
./Run.sh の結果(save_*/state.dat の終了時の地形・水深・浮遊砂、result_*/ の初期の波高 Wh・水深 H・
平均波向 Wa)を読み、Check_wfswash.py の関数(遡上高・露出度・岸沖の面の規則・沿岸の総量)で判定と
同じ量を組み立てて描く。行・列の番号は Check_wfswash.py と同じ 0 始まり(行 0 が北の端)。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_wfswash as C  # noqa: E402

S = F.SERIES
NX, DX, DY = C.NX, C.DX, C.DY
XC = (np.arange(NX) + 0.5) * DX      # 列の中心の x (m)。西 = 沖
W, D = 44, 45                        # 汀線の湿ったセル・乾いたセルの列(Check_wfswash.py の w, d)
FLOOR = 1e-17                        # 対数軸の下端(0 をここに描く)
TOL_REL = 1e-6                       # rate・diag のセルごとの相対誤差の上限
TOL_OTHER_DIAG = 1e-9                # diag の他のセルの上限 (m)
TOL_MID = 1e-5                       # obl の中央の行の上限 (m)


def path(*a):
    return os.path.join(HERE, *a)


def pval(fn, key):
    """param ファイルの key の値(カンマ区切りなら全部)。"""
    with open(path(fn)) as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^!]+)' % re.escape(key), line)
            if m:
                return [float(v) for v in m.group(1).split(',')]
    return None


def zfile(name):
    return np.array(C.read_z(path(name)))


def state(tag, ny):
    return {k: np.array(v) for k, v in C.read_state(path('save_' + tag), ny).items()}


def bil(tag, name, ny, k='0000'):
    return C.read_bil(path('result_' + tag), name, ny, k)


def ndim(z):
    return z.shape[0]


def face_tb(z, j=0):
    return C.face_slope(z.tolist(), j, W)


def cell_tb(z, i, j=0):
    return math.hypot(*C.grad(z.tolist(), i, j))


def sci(v, nd=2):
    """仮数 × 10^指数 の文字列(図の注記用)。"""
    if v == 0:
        return '0'
    e = int(math.floor(math.log10(abs(v))))
    return '%.*f×10$^{%d}$' % (nd, v / 10 ** e, e)


DT_GEO = pval('param_rate.txt', 'dt_geomorph')[0]
TBE = pval('param_rate.txt', 'wfswash_tanbe')[0]
HM0 = pval('param_rate.txt', 'wf_hm0')[0]
TREP = pval('param_rate.txt', 'wf_trep')[0]


# ---------------------------------------------------------------- 配置図
PROF = [('z_mild.txt', T('mild(rate・flow も)', 'mild (also rate, flow)')),
        ('z_eq.txt', T('eq(obl も)', 'eq (also obl)')),
        ('z_steep.txt', 'steep'),
        ('z_cliff16.txt', T('cliff(沖は eq と同じ)', 'cliff (offshore = eq)'))]


def setup():
    fig = F.plt.figure(figsize=(11, 7.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.2], width_ratios=[1.3, 1],
                          left=0.06, right=0.985, top=0.955, bottom=0.06, hspace=0.3, wspace=0.17)

    # (a) 全体の断面(行 0。南北に一様)
    ax = fig.add_subplot(gs[0, 0])
    ylo, yhi = -8.6, 3.6
    ax.axhspan(ylo, 0.0, color=F.WATER, alpha=0.45, lw=0, zorder=0)
    ax.axhline(0.0, color=F.WATER_LINE, lw=1.0, zorder=1)
    for k, (fn, lab) in enumerate(PROF):
        z = zfile(fn)[0]
        ax.plot(*F.steps(XC, z), color=S[k], lw=1.2, label=lab, zorder=3,
                ls=(0, (4, 2)) if fn.startswith('z_cliff') else '-')
    ax.axvline(W * DX + DX, color=F.TEXT2, lw=0.8, ls=':', zorder=2)
    F.label(ax, W * DX + DX - 3, -7.2, T('汀線の面(列 44|45)', 'shoreline face (columns 44|45)'), ha='right')
    F.label(ax, 60, 0.35, T('静水面 η = 0', 'still water level η = 0'), ha='left', va='bottom')
    F.arrow(ax, (4, 2.25), (34, 2.25), T('入射波(西の辺): H$_{m0}$ = %g m, T = %g s' % (HM0, TREP),
                                          'incident waves (west side): H$_{m0}$ = %g m, T = %g s' % (HM0, TREP)),
            text_xy=(4, 2.6), ha='left')
    zs = zfile('z_steep.txt')[0][0]
    F.dim(ax, (14, zs), (14, 0.0), '%.1f m' % -zs, offset=(9, 0))
    F.dim(ax, (0, -8.1), (NX * DX, -8.1), T('%d m(%d 列、Δx = %g m)' % (NX * DX, NX, DX),
                                            '%d m (%d columns, Δx = %g m)' % (NX * DX, NX, DX)))
    ax.set_xlim(0, NX * DX)
    ax.set_ylim(ylo, yhi)
    ax.set_xlabel(T('x (m)(西 = 沖、東 = 陸)', 'x (m) (west = offshore, east = land)'))
    ax.set_ylabel('z (m)')
    ax.legend(loc='center right', bbox_to_anchor=(1.0, 0.36))
    F.grid(ax)
    ax.set_title(T('(a) 断面(南北に一様。陸側は切って表示)', '(a) Cross-shore section (uniform alongshore; land clipped)'))

    # (b) 汀線の近くの 4 つの前浜
    gsb = gs[0, 1].subgridspec(2, 2, hspace=0.62, wspace=0.1)
    i0, i1 = 39, 49
    for k, (fn, lab) in enumerate(PROF):
        axb = fig.add_subplot(gsb[k // 2, k % 2])
        zz = zfile(fn)
        z = zz[0]
        F.section(axb, XC[i0:i1], z[i0:i1], eta=np.zeros(i1 - i0), zmin=-3.3)
        tbw = cell_tb(zz, W)
        tbf = face_tb(zz)
        r = C.runup(1.0, tbw)
        zr = z[D]
        x0 = (W + 1) * DX
        axb.plot([x0, XC[i1 - 1] + DX / 2], [r, r], color=F.THEORY, lw=1.0, ls='--', zorder=6)
        F.label(axb, XC[i1 - 1] + DX / 2 - 1, r + 0.12, 'η + R = %.2f m' % r, ha='right', va='bottom',
                fontsize=7.5)
        if zr >= r:
            txt = T('z = %.1f m ≥ R: 流束なし' % zr, 'z = %.1f m ≥ R: no flux' % zr)
        else:
            q = C.qcross(r, zr, tbf)
            if abs(q) < 1e-12:
                txt = T('q$_c$ = 0(平衡)', 'q$_c$ = 0 (equilibrium)')
            else:
                txt = 'q$_c$ = %s m$^2$/s %s' % (sci(q), T('(岸向き)' if q < 0 else '(沖向き)',
                                                          '(onshore)' if q < 0 else '(offshore)'))
        F.label(axb, XC[i0] - DX / 2 + 1, -3.05, txt, ha='left', va='bottom', fontsize=7.5)
        axb.set_xlim(XC[i0] - DX / 2, XC[i1 - 1] + DX / 2)
        axb.set_ylim(-3.3, 3.3)
        axb.set_title('%s: tanβ = %.3g' % (lab.split('(')[0].split(' ')[0], tbf), fontsize=9)
        if k % 2:
            axb.set_yticklabels([])
        else:
            axb.set_ylabel('z (m)')
        if k // 2:
            axb.set_xlabel('x (m)')
        F.grid(axb)
        if k == 0:
            F.note(axb, XC[i0] - DX / 2, 5.3,
                   T('(b) 汀線の近く(tanβ = 面の両側の勾配の平均、tanβ$_e$ = %g、E = 1)' % TBE,
                     '(b) Near the shoreline (tanβ across the face, tanβ$_e$ = %g, E = 1)' % TBE),
                   fontsize=10, color=F.TEXT, ha='left', va='bottom')

    # (c) obl・cliff の平面(16 行)
    gsc = gs[1, 0].subgridspec(2, 1, height_ratios=[1.75, 1], hspace=0.62)
    axc = fig.add_subplot(gsc[0])
    ny = ndim(zfile('z_eq16.txt'))
    L, H = NX * DX, ny * DY
    xs = (W + 1) * DX
    F.rect(axc, 0, 0, xs, H, F.WATER)
    F.rect(axc, xs, 0, L - xs, H, F.GROUND)
    F.cellgrid(axc, 0, L, 0, H, dx=DX, dy=DY, color='white', lw=0.3)
    F.rect(axc, 200, H - 10 * DY, 50, 4 * DY, F.WINDOW, ec=F.TEXT2, lw=0.6, zorder=4)
    axc.plot([xs, xs], [0, H], color=F.WALL, lw=1.8, zorder=5)
    axc.plot([0, L], [H / 2, H / 2], color=F.TEXT2, lw=0.9, ls='--', zorder=5)
    F.label(axc, 197, H - 8 * DY, T('中央の行 6〜9', 'middle rows 6-9'), ha='right', va='center')
    F.label(axc, 278, H * 0.78, T('北半分\n行 0〜7', 'north half\nrows 0-7'), ha='center', va='center')
    F.label(axc, 278, H * 0.22, T('南半分\n行 8〜15', 'south half\nrows 8-15'), ha='center', va='center')
    F.label(axc, xs - 2, 4, T('汀線の面', 'shoreline face'), ha='right', va='bottom')
    th = math.radians(pval('param_obl.txt', 'wf_dir')[0])
    for y in (14, 44):
        F.arrow(axc, (4, y), (4 + 34 * math.cos(th), y + 34 * math.sin(th)))
    F.label(axc, 46, 26, T('入射 %d°(obl・cliff)' % round(math.degrees(th)),
                           'incident %d° (obl, cliff)' % round(math.degrees(th))), ha='left', va='center')
    F.note(axc, L / 2, H + 2, T('北: 側方 Neumann(波・流れ)', 'north: lateral Neumann (waves, flow)'),
           ha='center', va='bottom')
    F.note(axc, L / 2, -2, T('南: 側方 Neumann', 'south: lateral Neumann'), ha='center', va='top')
    F.dim(axc, (-9, 0), (-9, H), '%d m' % H, rotation=90)
    axc.set_xlim(-16, L + 2)
    axc.set_ylim(-12, H + 12)
    axc.set_aspect('equal')
    axc.axis('off')
    axc.set_title(T('(c) obl・cliff の平面(%d 列 × %d 行)。rate・eq・mild・steep・flow は 8 行で直角入射(0°)'
                    % (NX, ny),
                    '(c) Plan of obl, cliff (%d × %d cells); rate, eq, mild, steep, flow: 8 rows, 0°'
                    % (NX, ny)), fontsize=9.5)

    # (e) flow の沖の波高の時系列
    axe = fig.add_subplot(gsc[1])
    v1 = pval('param_flow.txt', 'wf_val(1:5,1)')
    v2 = pval('param_flow.txt', 'wf_val(1:5,2)')
    axe.plot([v1[0], v2[0]], [v1[1], v2[1]], color=S[0], lw=1.4)
    tsp = pval('param_rt1.txt', 'tt')[0] / 60.0
    axe.axvline(tsp, color=F.TEXT2, lw=0.9, ls='--')
    F.label(axe, tsp - 0.4, 1.17, T('rt1 → rt2 の分割(%g s)' % (tsp * 60), 'rt1 → rt2 split (%g s)' % (tsp * 60)),
            ha='right', va='center')
    F.note(axe, v2[0] - 0.4, 0.81, T('向き %g°・方向分散 %g°・周期 %g s\n流れの四辺は壁、morfac %g'
                             % (v1[3], v1[4], v1[2], pval('param_flow.txt', 'morfac')[0]),
                             'direction %g°, spread %g°, period %g s\nwalls on all four sides, morfac %g'
                             % (v1[3], v1[4], v1[2], pval('param_flow.txt', 'morfac')[0])),
           ha='right', va='bottom', color=F.TEXT)
    axe.set_xlim(0, v2[0])
    axe.set_ylim(0.75, 1.25)
    axe.set_xlabel(T('t(分)', 't (min)'))
    axe.set_ylabel('H$_{m0}$ (m)')
    F.grid(axe)
    axe.set_title(T('(e) flow の沖の波高(行の間は線形補間)', '(e) Offshore wave height of flow (linear between rows)'),
                  fontsize=9.5)

    # (d) diag の平面(60 × 60、45° の汀線)
    axd = fig.add_subplot(gs[1, 1])
    zd = zfile('z_diag.txt')
    n = zd.shape[0]
    wet = zd < 0.0
    img = np.where(wet[..., None], np.array(F.plt.matplotlib.colors.to_rgb(F.WATER)),
                   np.array(F.plt.matplotlib.colors.to_rgb(F.GROUND)))
    axd.imshow(img, extent=(0, n * DX, 0, n * DY), origin='upper', interpolation='nearest', zorder=0)
    segs = []
    for j in range(n):
        for i in range(n):
            if not wet[j, i]:
                continue
            if i + 1 < n and not wet[j, i + 1]:
                segs.append(([(i + 1) * DX] * 2, [(n - j - 1) * DY, (n - j) * DY]))
            if j + 1 < n and not wet[j + 1, i]:
                segs.append(([i * DX, (i + 1) * DX], [(n - j - 1) * DY] * 2))
    for xs_, ys_ in segs:
        axd.plot(xs_, ys_, color=F.WALL, lw=1.0, zorder=3)
    for i in range(10, 50):
        j = 65 - i
        F.rect(axd, i * DX, (n - j - 1) * DY, DX, DY, F.WINDOW, ec=F.TEXT2, lw=0.4, zorder=4)
    thd = math.radians(pval('param_diag.txt', 'wf_dir')[0])
    for x, y in ((10, 285), (10, 175), (120, 285)):
        F.arrow(axd, (x, y), (x + 36 * math.cos(thd), y + 36 * math.sin(thd)))
    F.label(axd, 52, 228, T('入射 %d°\n(西・北の辺)' % round(math.degrees(thd) % 360),
                            'incident %d°\n(west, north sides)' % round(math.degrees(thd) % 360)),
            ha='left', va='center')
    F.label(axd, 292, 20, T('東・南の辺: 吸収', 'east, south sides: absorbing'), ha='right', va='bottom')
    F.label(axd, 200, 125, T('窓: 乾いたセル i + j = 65、\ni = 10〜49(40 セル)',
                             'window: dry cells i + j = 65,\ni = 10-49 (40 cells)'), ha='left', va='center')
    F.label(axd, 95, 150, T('海', 'sea'), ha='center', va='center', fontsize=9)
    F.label(axd, 235, 70, T('陸', 'land'), ha='center', va='center', fontsize=9)
    F.dim(axd, (0, -8), (n * DX, -8), T('%d m(%d × %d セル)' % (n * DX, n, n), '%d m (%d × %d cells)' % (n * DX, n, n)))
    axd.set_xlim(-2, n * DX + 2)
    axd.set_ylim(-16, n * DY + 2)
    axd.set_aspect('equal')
    axd.axis('off')
    axd.set_title(T('(d) diag: 45° の汀線(勾配 1/40 を回した海浜)', '(d) diag: 45° shoreline (the 1/40 beach rotated)'),
                  fontsize=9.5)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 結果: 1 回の更新(rate・diag)
def one_update(tag, zname, ny):
    z0 = zfile(zname)
    h0 = np.maximum(-z0, 0.0)
    st = state(tag, ny)
    wh = bil(tag, 'Wh', ny)
    hh = bil(tag, 'H', ny)
    dzp = np.array(C.predict_cross(z0.tolist(), h0.tolist(), wh, hh, DT_GEO))
    return z0, st, wh, hh, dzp, st['z'] - z0


def result_rate():
    z0, st, wh, hh, dzp, dzm = one_update('rate', 'z_mild.txt', 8)
    zd0, std, whd, hhd, dzpd, dzmd = one_update('diag', 'z_diag.txt', 60)
    fig, axs = F.figure(1, 3, width=11, height=3.9, gridspec_kw=dict(width_ratios=[1, 1.3, 1.1], wspace=0.3))

    # (a) rate の行 3
    ax = axs[0]
    i0, i1 = 40, 50
    ax.bar(XC[i0:i1], dzm[3, i0:i1] * 1e4, width=3.4, color=S[0], label=T('計算(state.dat)', 'model (state.dat)'))
    ax.plot(XC[i0:i1], dzp[3, i0:i1] * 1e4, 'o', mfc='none', mec=F.THEORY, mew=1.2, ms=8,
            label=T('式(Larson ら 2004 と面の規則)', 'formula (Larson et al. 2004, face rule)'))
    ax.axhline(0, color=F.TEXT2, lw=0.6)
    r = C.runup(C.exposure(wh, hh, W, 3), cell_tb(z0, W, 3))
    q = C.qcross(r, z0[3, D], face_tb(z0, 3))
    F.note(ax, XC[i1 - 1] + 3, -3.45, 'R = %.4f m, z = %.4f m\nq$_c$ = %s m$^2$/s\nΔz = −q$_c$Δt/Δx (Δt = %g s)'
           % (r, z0[3, D], sci(q, 3), DT_GEO), ha='right', va='top', color=F.TEXT)
    F.note(ax, XC[W] - 2.5, -1.4, T('列 44(湿)', 'col. 44 (wet)'), ha='right', va='center')
    F.note(ax, XC[D] + 2.5, dzm[3, D] * 1e4 + 0.35, T('列 45(乾)', 'col. 45 (dry)'), ha='left', va='bottom')
    ax.set_xlim(XC[i0] - 4, XC[i1 - 1] + 4)
    ax.set_ylim(-5.2, 4.6)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('Δz(10$^{-4}$ m)', 'Δz (10$^{-4}$ m)'))
    ax.legend(loc='upper left')
    F.grid(ax, 'y')
    ax.set_title(T('(a) rate: 1 回の更新(行 3、5 s)', '(a) rate: one update (row 3, 5 s)'))

    # (b) diag の汀線に沿って
    ax = axs[1]
    ax.axvspan(9.5, 49.5, color=F.WINDOW, lw=0, zorder=0, label=T('窓 i = 10〜49', 'window i = 10-49'))
    n = zd0.shape[0]
    for s, col, lab in ((65, S[0], T('乾 i + j = 65(計算)', 'dry i+j = 65 (model)')),
                        (64, S[1], T('湿 i + j = 64(計算)', 'wet i+j = 64 (model)'))):
        ii = np.array([i for i in range(n) if 0 <= s - i < n and dzpd[s - i, i] != 0.0])
        ax.plot(ii, dzmd[s - ii, ii] * 1e4, 'o', color=col, ms=3.2, ls='none', label=lab, zorder=4)
        ax.plot(ii, dzpd[s - ii, ii] * 1e4, color=F.THEORY, lw=0.9, zorder=3,
                label=T('面の規則(式)', 'face rule') if s == 64 else None)
    ax.axhline(0, color=F.TEXT2, lw=0.6)
    tb = 1.0 / 40.0
    zr = zd0[65 - 30, 30]
    qd = C.qcross(C.runup(1.0, tb), zr, tb)
    vol = sum((std['z'][65 - i, i] - zd0[65 - i, i]) * DX * DY for i in range(10, 50))
    per = vol / (40 * math.sqrt(2.0) * DX)
    F.note(ax, 30, 2.1, T('窓の単位長さあたり %s m$^2$\n−q$_c$Δt = %s m$^2$(z = %.4f m)\n相対の差 %.2e'
                          % (sci(per, 6), sci(-qd * DT_GEO, 6), zr, per / (-qd * DT_GEO) - 1.0),
                          'per unit length in the window %s m$^2$\n−q$_c$Δt = %s m$^2$ (z = %.4f m)\n'
                          'relative difference %.2e' % (sci(per, 6), sci(-qd * DT_GEO, 6), zr,
                                                         per / (-qd * DT_GEO) - 1.0)),
           ha='center', va='center', color=F.TEXT)
    F.note(ax, 58.5, -1.75, T('両端の湿ったセルは面が 1 つ', 'wet end cells: one face'), ha='right', va='bottom')
    ax.set_xlim(0, n)
    ax.set_ylim(-7.4, 5.6)
    ax.set_yticks([-4, -2, 0, 2, 4])
    ax.set_xlabel(T('列 i(0 始まり)', 'column i (0-based)'))
    ax.set_ylabel(T('Δz(10$^{-4}$ m)', 'Δz (10$^{-4}$ m)'))
    ax.legend(loc='lower center', ncol=2, fontsize=7.5)
    F.grid(ax, 'y')
    ax.set_title(T('(b) diag: 45° の汀線のセル(1 回の更新)', '(b) diag: 45° shoreline cells (one update)'))

    # (c) セルごとの相対誤差
    ax = axs[2]
    F.band(ax, FLOOR, TOL_REL, label=T('許容 < 1e-6', 'tolerance < 1e-6'))
    groups = [(T('rate', 'rate'), dzm, dzp, None),
              (T('diag\n湿', 'diag\nwet'), dzmd, dzpd, 64),
              (T('diag\n乾', 'diag\ndry'), dzmd, dzpd, 65)]
    stats = []
    for k, (lab, m, p, s) in enumerate(groups):
        mask = p != 0.0
        if s is not None:
            jj, ii = np.nonzero(mask)
            mask = np.zeros_like(mask)
            sel = (jj + ii) == s
            mask[jj[sel], ii[sel]] = True
        e = np.abs(m[mask] - p[mask]) / np.abs(p[mask])
        e = np.maximum(e, FLOOR)
        x = k + np.linspace(-0.25, 0.25, len(e))
        ax.plot(x, e, 'o', ms=3.2, color=S[0], ls='none', zorder=4)
        stats.append((e.max(), np.median(e)))
    oth = np.abs(dzmd[dzpd == 0.0]).max()
    F.note(ax, -0.42, 3e-9, T('最大: rate %.1e、diag %.1e\n(diag の最大は領域の角の\n(i, j) = (59, 5)・(5, 59))\n'
                              '他のセルの |Δz|: rate 0、\ndiag 最大 %.1e m(許容 < 1e-9 m)'
                              % (stats[0][0], max(stats[1][0], stats[2][0]), oth),
                              'max: rate %.1e, diag %.1e\n(diag maximum at the domain\ncorners (59, 5), (5, 59))\n'
                              'other cells |Δz|: rate 0,\ndiag max %.1e m (tolerance < 1e-9 m)'
                              % (stats[0][0], max(stats[1][0], stats[2][0]), oth)),
           ha='left', va='top', color=F.TEXT, fontsize=7.5)
    ax.set_yscale('log')
    ax.set_ylim(FLOOR * 0.5, 1e-3)
    ax.set_xlim(-0.5, 2.5)
    ax.set_xticks(range(3))
    ax.set_xticklabels([g[0] for g in groups])
    ax.set_ylabel(T('セルごとの相対誤差', 'relative error per cell'))
    ax.legend(loc='upper left')
    F.grid(ax, 'y')
    ax.set_title(T('(c) 計算と式の差', '(c) Model minus formula'))
    F.save(fig, 'result_rate.webp')


# ---------------------------------------------------------------- 結果: 前浜の断面(mild・steep・flow)
def wet_fill(ax, i0, i1, z, h):
    xs, zs = F.steps(XC[i0:i1], z[i0:i1])
    _, es = F.steps(XC[i0:i1], (z + h)[i0:i1])
    wet = np.repeat(h[i0:i1] > C.DD, 2)
    ax.fill_between(xs, zs, es, where=wet, color=F.WATER, lw=0, zorder=1)
    ax.plot(xs, np.where(wet, es, np.nan), color=F.WATER_LINE, lw=1.0, zorder=2)


def profile_panel(ax, tag, zname, title, row=3, i0=38, i1=51):
    z0 = zfile(zname)
    st = state(tag, ndim(z0))
    z1, h1 = st['z'][row], st['h'][row]
    wet_fill(ax, i0, i1, z1, h1)
    ax.plot(*F.steps(XC[i0:i1], z0[row, i0:i1]), color=S[0], lw=1.2, ls='--', label=T('初期', 'initial'), zorder=3)
    ax.plot(*F.steps(XC[i0:i1], z1[i0:i1]), color=S[1], lw=1.5, label=T('終了時', 'final'), zorder=4)
    F.grid(ax)
    ax.set_xlim(XC[i0] - DX / 2, XC[i1 - 1] + DX / 2)
    ax.set_xlabel('x (m)')
    ax.set_ylabel('z (m)')
    ax.set_title(title)
    return z0, st, z1, h1


def limit_line(ax, st, sh, row, x1):
    """汀線セル (sh, row) の水位 + 遡上高(E = 1。Check_wfswash.py mild と同じ)の線を乾いた側に引く。"""
    z1, h1 = st['z'][row], st['h'][row]
    eta = z1[sh] + h1[sh]
    r = C.runup(1.0, math.hypot(*C.grad(st['z'].tolist(), sh, row)))
    lim = max(eta, 0.0) + r
    ax.plot([(sh + 1) * DX, x1], [lim, lim], color=F.THEORY, lw=1.1, ls=(0, (5, 3)), zorder=5,
            label=T('遡上の上限 η + R', 'runup limit η + R'))
    return eta, r, lim


def result_profile():
    fig, axs = F.figure(2, 2, width=11, height=7.4, gridspec_kw=dict(hspace=0.42, wspace=0.2))

    # (a) mild
    ax = axs[0, 0]
    z0, st, z1, h1 = profile_panel(ax, 'mild', 'z_mild.txt',
                                   T('(a) mild: 平衡より緩い前浜(30 分 × morfac 10、行 3)',
                                     '(a) mild: milder than equilibrium (30 min × morfac 10, row 3)'))
    eta, r, lim = limit_line(ax, st, W, 3, XC[50] + DX / 2)
    s0, s1 = face_tb(z0, 3), face_tb(st['z'], 3)
    F.note(ax, XC[38], 0.72, T('面の勾配 %.4f → %.4f(平衡 %g)\n上端 %.4f m ≤ η + R = %.4f m\n隣の乾いたセル %.4f m'
                               % (s0, s1, TBE, z1[D], lim, z0[3, D + 1]),
                               'face slope %.4f → %.4f (equilibrium %g)\ntop %.4f m ≤ η + R = %.4f m\n'
                               'next dry cell %.4f m' % (s0, s1, TBE, z1[D], lim, z0[3, D + 1])),
           ha='left', va='top', color=F.TEXT)
    ax.set_ylim(-0.75, 0.75)
    ax.legend(loc='lower right')

    # (b) steep
    ax = axs[0, 1]
    z0, st, z1, h1 = profile_panel(ax, 'steep', 'z_steep.txt',
                                   T('(b) steep: 平衡より急な前浜(30 分 × morfac 10、行 3)',
                                     '(b) steep: steeper than equilibrium (30 min × morfac 10, row 3)'))
    sh = D if h1[D] > C.DD else W
    eta, r, lim = limit_line(ax, st, sh, 3, XC[50] + DX / 2)
    s0, s1 = face_tb(z0, 3), face_tb(st['z'], 3)
    F.note(ax, XC[38], 2.1, T('面の勾配 %.4f → %.4f(平衡 %g)\n列 45 は静水面の下(z = %.4f m)に\n'
                              '次の乾いたセル z = %.2f m > η + R = %.2f m'
                              % (s0, s1, TBE, z1[D], z1[D + 1], lim),
                              'face slope %.4f → %.4f (equilibrium %g)\ncolumn 45 below still water (z = %.4f m)\n'
                              'next dry cell z = %.2f m > η + R = %.2f m' % (s0, s1, TBE, z1[D], z1[D + 1], lim)),
           ha='left', va='top', color=F.TEXT)
    ax.set_ylim(-3.2, 2.3)
    ax.legend(loc='lower right')

    # (c) flow
    ax = axs[1, 0]
    z0, st, z1, h1 = profile_panel(ax, 'flow', 'z_mild.txt',
                                   T('(c) flow: 連成の閉じた海盆(30 分 × morfac 5、行 3)',
                                     '(c) flow: coupled closed basin (30 min × morfac 5, row 3)'))
    dz = st['z'] - z0
    gain = [(j, i) for j in range(dz.shape[0]) for i in range(NX) if st['h'][j, i] <= C.DD and dz[j, i] > 1e-9]
    worst = -1e9
    lim3 = None
    for j, i in gain:
        lim = -1e9
        for di, dj in C.CARD:
            ii, jj = i + di, j + dj
            if 0 <= ii < NX and 0 <= jj < dz.shape[0] and st['h'][jj, ii] > C.DD and st['z'][jj, ii] < st['z'][j, i]:
                e = st['z'][jj, ii] + st['h'][jj, ii]
                lim = max(lim, e + C.runup(1.0, math.hypot(*C.grad(st['z'].tolist(), ii, jj)), 1.2))
        worst = max(worst, st['z'][j, i] - lim)
        if j == 3:
            lim3, i3 = lim, i
    ax.plot([i3 * DX, XC[50] + DX / 2], [lim3, lim3], color=F.THEORY, lw=1.1, ls=(0, (5, 3)), zorder=5,
            label=T('遡上の上限 η + R(H$_{inc}$ = 1.2 m)', 'runup limit η + R (H$_{inc}$ = 1.2 m)'))
    cols = sorted({i for _, i in gain})
    dzg = [dz[j, i] for j, i in gain]
    F.note(ax, XC[38], 0.93, T('乾いたセルの堆積: %d セル(列 %s)、%.2f〜%.2f m\nz − (η + R) の最大 %.4f m(≤ 0 で合格)\n'
                               '汀線の水位 %.2f m(setup)'
                               % (len(gain), ','.join(map(str, cols)), min(dzg), max(dzg), worst, z1[D] + h1[D]),
                               'deposits on dry cells: %d cells (column %s), %.2f-%.2f m\nmax z − (η + R) = %.4f m '
                               '(pass if ≤ 0)\nshoreline water level %.2f m (setup)'
                               % (len(gain), ','.join(map(str, cols)), min(dzg), max(dzg), worst, z1[D] + h1[D])),
           ha='left', va='top', color=F.TEXT)
    ax.set_ylim(-0.95, 0.95)
    ax.legend(loc='lower right')

    # (d) 汀線のセル以外の変化と行の差(mild・steep)
    ax = axs[1, 1]
    lo = 1e-14
    F.band(ax, lo, C.TOL_UNI, label=T('許容 < 1e-8', 'tolerance < 1e-8'))
    ax.axvspan(W - 0.5, D + 0.5, color=F.WINDOW, lw=0, zorder=0)
    ii = np.arange(NX)
    for k, (tag, zname) in enumerate((('mild', 'z_mild.txt'), ('steep', 'z_steep.txt'))):
        z0 = zfile(zname)
        st = state(tag, 8)
        dz = st['z'] - z0
        m = np.abs(dz).max(axis=0)
        oth = max(m[i] for i in range(NX) if i not in (W, D))
        nz = m > 0.0
        ax.plot(ii[nz] + (k - 0.5) * 0.12, m[nz], 'o', ms=4, color=S[k], ls='none', zorder=4,
                label=T('%s: 列の max |Δz|' % tag, '%s: column max |Δz|' % tag))
        io = max((i for i in range(NX) if i not in (W, D)), key=lambda i: m[i])
        F.note(ax, io - 0.3, oth, '%s %.1e' % (tag, oth), ha='right', va='center', color=F.TEXT)
        sp = [max(np.abs(dz[:, i] - dz[3, i])) for i in (W, D)]
        ax.plot(np.array([W, D]) + (k - 0.5) * 0.12, sp, '^', ms=7, color=S[k], mec='white', mew=0.6, ls='none',
                label=T('%s: 行の差' % tag, '%s: row difference' % tag), zorder=5)
        F.note(ax, D + 0.7, max(sp), T('%s の行の差 %.1e' % (tag, max(sp)), '%s row difference %.1e' % (tag, max(sp))),
               ha='left', va='center', color=F.TEXT)
    F.note(ax, 44.5, 3e-6, T('汀線の\n列 44・45', 'shoreline\ncolumns\n44, 45'), ha='center', va='center',
           color=F.TEXT)
    ax.set_yscale('log')
    ax.set_ylim(lo, 3)
    ax.set_xlim(35.5, 53.5)
    ax.set_xlabel(T('列 i(0 始まり。変化 0 の列は描かない)', 'column i (0-based; columns with no change not drawn)'))
    ax.set_ylabel('|Δz| (m)')
    ax.legend(loc='upper right', fontsize=7.2)
    F.grid(ax, 'y')
    ax.set_title(T('(d) mild・steep: 汀線のセル以外は動かない', '(d) mild, steep: only the shoreline cells move'))
    F.save(fig, 'result_profile.webp')


# ---------------------------------------------------------------- 結果: 沿岸(obl・cliff)
def longshore_case(tag, zname):
    z0 = zfile(zname)
    ny = ndim(z0)
    st = state(tag, ny)
    wh, hh, wa = (bil(tag, k, ny) for k in ('Wh', 'H', 'Wa'))
    e, r, theta, ql = C.longshore(z0.tolist(), wh, hh, wa, W, 7)
    return z0, st, st['z'] - z0, e, r, theta, ql


def result_longshore():
    tt = pval('param_obl.txt', 'tt')[0]
    z0, st, dz, e, r, theta, ql = longshore_case('obl', 'z_eq16.txt')
    zc0, stc, dzc, ec, rc, thc, qlc = longshore_case('cliff', 'z_cliff16.txt')
    ny = dz.shape[0]
    fig, axs = F.figure(1, 3, width=11, height=4.0, gridspec_kw=dict(width_ratios=[1, 1, 0.95], wspace=0.34))
    rows = np.arange(ny)

    # (a) 行ごとの体積の増減
    ax = axs[0]
    rv = dz.sum(axis=1) * DX * DY
    ax.axhspan(5.5, 9.5, color=F.WINDOW, lw=0, zorder=0)
    ax.barh(rows, rv, height=0.7, color=S[0], zorder=3)
    F.note(ax, -1.95, 7.5, T('中央の行 6〜9', 'middle rows 6-9'), ha='left', va='center')
    ax.axvline(0, color=F.TEXT2, lw=0.6)
    vn, vs = rv[:ny // 2].sum(), rv[ny // 2:].sum()
    F.note(ax, 0.15, 4.0, T('北半分 +%.6f m$^3$\n−Q$_l$T = %.6f m$^3$\n(相対の差 %.1e)'
                            % (vn, -ql * tt, abs(vn / (-ql * tt) - 1.0)),
                            'north half +%.6f m$^3$\n−Q$_l$T = %.6f m$^3$\n(relative difference %.1e)'
                            % (vn, -ql * tt, abs(vn / (-ql * tt) - 1.0))),
           ha='left', va='center', color=F.TEXT)
    F.note(ax, -0.35, 11.5, T('南半分\n%.6f m$^3$' % vs, 'south half\n%.6f m$^3$' % vs), ha='right', va='center',
           color=F.TEXT)
    ax.set_ylim(ny - 0.5, -0.5)
    ax.set_yticks(rows)
    ax.set_xlim(-2.0, 2.0)
    ax.set_xlabel(T('行の体積の変化 (m$^3$。かさ)', 'volume change of the row (m$^3$, bulk)'))
    ax.set_ylabel(T('行 j(0 = 北の端)', 'row j (0 = north end)'))
    F.grid(ax, 'x')
    ax.set_title(T('(a) obl: 行ごとの増減(%d 分)' % (tt / 60), '(a) obl: change per row (%d min)' % (tt / 60)))

    # (b) 行ごとの最大の |Δz|
    ax = axs[1]
    m = np.maximum(np.abs(dz).max(axis=1), FLOOR)
    F.rect(ax, 1e-10, 5.5, TOL_MID - 1e-10, 4.0, F.BAND, zorder=0)
    ax.plot(m, rows, 'o-', color=S[0], ms=4, lw=0.8, zorder=4)
    F.note(ax, 1.5e-10, 12.5, T('灰色: 許容 < 1e-5 m\n(中央の行 6〜9)', 'gray: tolerance < 1e-5 m\n(middle rows 6-9)'),
           ha='left', va='center', color=F.TEXT)
    mid = np.abs(dz[6:10]).max()
    F.note(ax, 1.6e-5, 7.5, T('中央の行の\n最大 %.1e m' % mid, 'middle rows:\nmax %.1e m' % mid), ha='left',
           va='center', color=F.TEXT)
    ax.set_xscale('log')
    ax.set_xlim(1e-10, 0.3)
    ax.set_ylim(ny - 0.5, -0.5)
    ax.set_yticks(rows)
    ax.set_xlabel('max |Δz| (m)')
    ax.set_ylabel(T('行 j', 'row j'))
    F.grid(ax, 'x')
    ax.set_title(T('(b) obl: 端の変化が内側へ広がる', '(b) obl: end changes spread inward'))

    # (c) 計算と式の総量(obl・cliff)
    ax = axs[2]
    xk = np.arange(2)
    model = [vn, dzc[:ny // 2].sum() * DX * DY]
    formula = [-ql * tt, -qlc * tt]
    ax.bar(xk - 0.18, model, width=0.34, color=S[0], label=T('計算(北半分の増加)', 'model (gain of the north half)'))
    ax.bar(xk + 0.18, formula, width=0.34, color=F.THEORY,
           label=T('式 −Q$_l$T(cliff は遡上域の条件を外した値)',
                   'formula −Q$_l$T (cliff: without the swash-zone condition)'))
    for x, v in zip(xk - 0.18, model):
        F.note(ax, x, v + 0.12, '%.4f' % v, ha='center', va='bottom', color=F.TEXT)
    for x, v in zip(xk + 0.18, formula):
        F.note(ax, x, v + 0.12, '%.4f' % v, ha='center', va='bottom', color=F.TEXT)
    ax.set_xticks(xk)
    ax.set_xticklabels([T('obl\nR = %.3f m' % r, 'obl\nR = %.3f m' % r),
                        T('cliff\n崖の上端 %.1f m\n> R = %.3f m' % (zc0[7, D], rc),
                          'cliff\ncliff top %.1f m\n> R = %.3f m' % (zc0[7, D], rc))])
    ax.set_ylim(0, 9)
    ax.set_ylabel(T('体積 (m$^3$。かさ)', 'volume (m$^3$, bulk)'))
    ax.legend(loc='upper left')
    F.grid(ax, 'y')
    ax.set_title(T('(c) 沿岸の総量(%d 分、θ = %.2f°)' % (tt / 60, abs(theta)),
                   '(c) Longshore total (%d min, θ = %.2f°)' % (tt / 60, abs(theta))))
    F.save(fig, 'result_longshore.webp')


if __name__ == '__main__':
    setup()
    result_rate()
    result_profile()
    result_longshore()
