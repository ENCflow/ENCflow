#!/usr/bin/env python3
"""test/dissol の図: 石灰岩の溶食(f_dissol)の 10 構成と解析値の比較。

  python3 Fig.py        → figs/setup.webp(配置と構成の表)・figs/result.webp(判定の値と溶けた厚さの分布)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図の数値は param*.txt と data_dissol/(sol.txt・zpit.txt)から取る。結果図は ./Run.sh の結果
result*/Z9998.bil(float32)・Sd9998.bil・Hgc0003.bil を読み、Check_analytic.py と同じ解析値と比べる
(Check_analytic.py は読み込むと判定を実行するスクリプトなので、同じ式をここに写してある。k_d は
param.txt の dissol_ceq / dissol_rho から作る)。
"""
import os
import re
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402


def path(*p):
    return os.path.join(HERE, *p)


def nml(fn, key):
    """param ファイルの値(コメントを除いた右辺の文字列)。なければ None。"""
    for line in open(path(fn), encoding='utf-8'):
        m = re.match(r'\s*%s\s*=\s*([^!]+)' % re.escape(key), line)
        if m:
            return m.group(1).strip()
    return None


def num(fn, key, default=None):
    v = nml(fn, key)
    return default if v is None else float(v.split(',')[-1])


NX = int(num('param.txt', 'nx'))
DX = num('param.txt', 'lx') / NX
KD = num('param.txt', 'dissol_ceq') * 1.0e-3 / num('param.txt', 'dissol_rho')    # c_eq/ρ_r (m/m)
SOL = np.loadtxt(path('data_dissol', 'sol.txt'))
ZPIT = np.loadtxt(path('data_dissol', 'zpit.txt'))
E0 = num('param_lat.txt', 'e0')                       # 窪みの水位
C = NX // 2                                           # 中央のセル(0 始まり)
WD = 2.0 / (2.0 + np.sqrt(2.0))                       # 斜めの接触幅の比


def water(fn):
    """構成の水量 F (m)(更新間隔に積算され、地形更新で消費される量の総和)。"""
    tt = num(fn, 'tt')
    src = int(num(fn, 'dissol_src', 1))
    if src == 1:
        return num(fn, 'gw_infil_mmh') / 3.6e6 * tt
    if src == 2:
        return num(fn, 'prval(1:2,1)') / 3.6e6 * tt
    if src == 3:
        i = num(fn, 'gw_infil_mmh') / 3.6e6 * tt
        p = num(fn, 'prval(1:2,1)') / 3.6e6 * tt
        fb = 1.0 - num(fn, 'sd0') / num(fn, 'dissol_sdsurf')
        return i + num(fn, 'dissol_fsurf') * fb * (p - i)
    if src == 4:
        return num(fn, 'gwc_leak_mmh') / 3.6e6 * tt
    if src == 5:
        p = num(fn, 'prval(1:2,1)') / 3.6e6 * tt
        i = min(num(fn, 'gw_ksv_mmh'), num(fn, 'prval(1:2,1)')) / 3.6e6 * tt   # Green-Ampt(gw_psif = 0)の浸透
        r = num(fn, 'gwc_leak_mmh') / 3.6e6 * tt
        fb = 1.0 - num(fn, 'sd0') / num(fn, 'dissol_sdsurf')
        return r + num(fn, 'dissol_fsurf') * fb * (p - i)
    raise ValueError(fn)


def rb(rdir, name):
    a = np.fromfile(path(rdir, name), dtype='<f4')
    return a.reshape(NX, NX).astype(np.float64)


def lateral(auto, w):
    """側方溶食の配分(Check_analytic.py の d・e と同じ独立実装)。溶けた厚さ dz (m) を返す。"""
    p_lat = num('param_lat.txt', 'dissol_lat')
    wet = np.zeros_like(ZPIT, dtype=bool)
    wet[C - 1:C + 2, C - 1:C + 2] = True
    dz = np.zeros_like(ZPIT)
    for jw, iw in zip(*np.nonzero(wet)):
        walls = []
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                if (di or dj) and ZPIT[jw + dj, iw + di] > E0:
                    walls.append((jw + dj, iw + di, 1.0 if di == 0 or dj == 0 else WD))
        if walls:
            tot = sum(x[2] for x in walls)
            if auto:
                h = E0 - ZPIT[jw, iw]
                p_lat = h * tot * DX / (h * tot * DX + DX * DX)
            dz[jw, iw] += (1.0 - p_lat) * w
            for jn, i_n, ww in walls:
                dz[jn, i_n] += p_lat * w * ww / tot
        else:
            dz[jw, iw] += w
    if auto:
        dz[~wet] += w
    return dz


def wcap(fn):
    """1 セルの総溶解能 w = k_d F morfac(可溶率 1)。"""
    return KD * water(fn) * num(fn, 'morfac')


W_A = wcap('param.txt')
W_D = wcap('param_lat.txt')
W_E = wcap('param_lata.txt')


def setup():
    fig = F.plt.figure(figsize=(11.0, 8.9))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.02], hspace=0.22)
    gt = gs[0].subgridspec(1, 3, width_ratios=[1.0, 1.0, 1.25], wspace=0.32)
    a = fig.add_subplot(gt[0])
    b = fig.add_subplot(gt[1])
    c = fig.add_subplot(gt[2])
    d = fig.add_subplot(gs[1])

    # (a) B の平面: 中心 5×5 だけ可溶、枡は全セルに一様
    L = NX * DX
    F.rect(a, 0, 0, L, L, F.WATER, zorder=0)
    jj, ii = np.nonzero(SOL > 0)
    for j, i in zip(jj, ii):
        F.rect(a, i * DX, L - (j + 1) * DX, DX, DX, F.WINDOW, ec=F.GROUND_LINE, lw=0.4, zorder=1)
    F.cellgrid(a, 0, L, 0, L, DX, DX, color='white', lw=0.5)
    xs = (np.arange(NX) + 0.5) * DX
    gx, gy = np.meshgrid(xs, xs)
    a.plot(gx.ravel(), gy.ravel(), 'o', ms=1.6, color=F.WALL, zorder=3)
    a.add_patch(F.plt.Rectangle((0, 0), L, L, fill=False, ec=F.WALL, lw=2.4, zorder=4))
    F.label(a, L / 2, L / 2 + 0.4 * DX, T('可溶率 1\n(sol.txt)', 'soluble 1\n(sol.txt)'), ha='center', va='center', fontsize=8)
    F.label(a, L / 2, 1.5 * DX, T('外側は可溶率 0', 'soluble 0 outside'), ha='center', va='center', fontsize=8)
    F.dim(a, (0, -1.6 * DX), (L, -1.6 * DX), '%g m(%d × %d、Δx = %g m)' % (L, NX, NX, DX) if not F.EN
          else '%g m (%d × %d, Δx = %g m)' % (L, NX, NX, DX))
    a.set_xlim(-0.5, L + 0.5)
    a.set_ylim(-3.0 * DX, L + 0.5)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) B: 平面(点は枡。四周は壁)', '(a) B: plan (dots: inlets; closed edges)'))

    # (b) D・E: 窪みの周り(中央 7 × 7 セル)
    lo, hi = C - 3, C + 4
    for j in range(lo, hi):
        for i in range(lo, hi):
            x, y = i - lo, hi - 1 - j
            if ZPIT[j, i] <= E0:
                col = F.WATER
            elif max(abs(j - C), abs(i - C)) == 2:
                col = F.HIGH
            else:
                col = F.GROUND
            F.rect(b, x, y, 1, 1, col, ec='white', lw=0.8)
    pc = (C - 1 - lo + 0.5, hi - 1 - (C - 1) + 0.5)          # 角の窪みセル(左上)の中心
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            j, i = C - 1 + dj, C - 1 + di
            if (di or dj) and ZPIT[j, i] > E0:
                q = (i - lo + 0.5, hi - 1 - j + 0.5)
                F.arrow(b, pc, (pc[0] + 0.78 * (q[0] - pc[0]), pc[1] + 0.78 * (q[1] - pc[1])), color=F.FLOW, lw=1.1)
                F.label(b, q[0] + 0.18 * (q[0] - pc[0]), q[1] + 0.18 * (q[1] - pc[1]),
                        '1' if di == 0 or dj == 0 else '%.3f' % WD, ha='center', va='center', fontsize=7.5)
    F.note(b, 3.5, 3.5, T('窪み\nz = %g m\n水位 %g m' % (ZPIT[C, C], E0), 'pit\nz = %g m\nlevel %g m' % (ZPIT[C, C], E0)),
           ha='center', va='center', fontsize=7.5)
    F.note(b, 3.5, 0.5, T('壁: z = 0 m(乾いた岩)', 'walls: z = 0 m (dry rock)'), ha='center', va='center', fontsize=7.5)
    b.set_xlim(0, hi - lo)
    b.set_ylim(-1.15, hi - lo)
    b.set_aspect('equal')
    b.axis('off')
    F.note(b, 3.5, -0.6, T('数字は角の窪みセルから見た壁の接触幅 L_k / Δx', 'numbers: contact width L_k / Δx of the walls\nof a corner pit cell'),
           ha='center', va='center', fontsize=7.5)
    b.set_title(T('(b) D・E: 窪みの周り(7 × 7 セル)', '(b) D, E: around the pit (7 × 7 cells)'))

    # (c) D・E: 中央の行の断面
    ic = np.arange(C - 3, C + 4)
    xc = (ic + 0.5) * DX
    zb = ZPIT[C, ic]
    eta = np.where(zb <= E0, E0, zb)
    F.section(c, xc, zb, eta, zmin=-1.45)
    hx = xc[3]
    F.arrow(c, (hx - 0.6, -0.62), (hx - 0.6, -0.98), color=F.FLOW, lw=1.2)
    F.label(c, hx - 0.3, -0.8, T('(1 − p) W\n床へ', '(1 − p) W\nto the floor'), ha='left', va='center', fontsize=7.5)
    F.arrow(c, (xc[2] - 0.2, -0.7), (xc[1] + 0.85, -0.3), color=F.FLOW, lw=1.2)
    F.label(c, xc[1] - 1.0, -0.62, T('p W L_k/ΣL\n壁へ', 'p W L_k/ΣL\nto the walls'), ha='center', va='center', fontsize=7.5)
    F.dim(c, (xc[4] + 1.35, E0), (xc[4] + 1.35, -1.0), 'h = %g m' % (E0 - ZPIT[C, C]), offset=(0.95, 0))
    F.dim(c, (xc[5] - 1.0, -1.25), (xc[5] + 1.0, -1.25), '')
    F.note(c, xc[5], -1.31, 'Δx = %g m' % DX, ha='center', va='top', fontsize=7.5)
    c.set_xlim(xc[0] - 1.0, xc[-1] + 1.0)
    c.set_ylim(-1.45, 0.3)
    c.set_xlabel(T('x (m)', 'x (m)'))
    c.set_ylabel(T('高さ (m)', 'elevation (m)'))
    c.set_title(T('(c) D・E: 中央の行の断面', '(c) D, E: section along the central row'))
    F.grid(c, axis='y')

    # (d) 構成の表
    def fmt_e(v):
        m, e = ('%.3e' % v).split('e')
        return '%se%d' % (m.rstrip('0').rstrip('.'), int(e))
    rows = [(T('構成', 'case'), T('ファイル', 'file'), T('岩に入る水の量 F(dissol_src)', 'water entering the rock F (dissol_src)'),
             'morfac', T('更新の間隔', 'update'), T('解析値', 'analytical value'))]

    def upd(fn):
        g = num(fn, 'dt_geomorph')
        return '%g s' % g if g < num(fn, 'tt') else T('最後に 1 回', 'at the end')
    fa = water('param.txt')
    rows.append(('A', 'param.txt', T('浸透(バケツ %g mm/h)%s m(1)' % (num('param.txt', 'gw_infil_mmh'), fmt_e(fa)),
                                     'infiltration (bucket %g mm/h) %s m (1)' % (num('param.txt', 'gw_infil_mmh'), fmt_e(fa))),
                 fmt_e(num('param.txt', 'morfac')), upd('param.txt'),
                 'Δz = −%s m, Δsd = +%s m' % (fmt_e((1 - num('param.txt', 'dissol_fres')) * W_A), fmt_e(num('param.txt', 'dissol_fres') * W_A))))
    rows.append(('B', 'param_sink.txt', T('吸込穴への流入 hgc × f_sink %g(管路層)' % num('param_sink.txt', 'dissol_fsink'),
                                          'inflow into the inlets hgc × f_sink %g (conduit layer)' % num('param_sink.txt', 'dissol_fsink')),
                 fmt_e(num('param_sink.txt', 'morfac')), upd('param_sink.txt'),
                 T('中心 5 × 5: −%g hgc、外側 0' % (KD * num('param_sink.txt', 'dissol_fsink') * num('param_sink.txt', 'morfac')),
                   'central 5 × 5: −%g hgc, 0 outside' % (KD * num('param_sink.txt', 'dissol_fsink') * num('param_sink.txt', 'morfac')))))
    for case, fn, ja, en in (('C', 'param_rain.txt', '地上降雨 %g mm/h' % num('param_rain.txt', 'prval(1:2,1)'),
                              'rainfall %g mm/h' % num('param_rain.txt', 'prval(1:2,1)')),):
        rows.append((case, fn, T('%s %s m(2)' % (ja, fmt_e(water(fn))), '%s %s m (2)' % (en, fmt_e(water(fn)))),
                     fmt_e(num(fn, 'morfac')), upd(fn), 'Δz = −%s m' % fmt_e(wcap(fn))))
    rows.append(('D', 'param_lat.txt', T('浸透 %s m(1)、窪みの 9 セルだけ、p = %g' % (fmt_e(water('param_lat.txt')), num('param_lat.txt', 'dissol_lat')),
                                         'infiltration %s m (1), only the 9 pit cells, p = %g' % (fmt_e(water('param_lat.txt')), num('param_lat.txt', 'dissol_lat'))),
                 fmt_e(num('param_lat.txt', 'morfac')), upd('param_lat.txt'),
                 T('W = %s m を床と壁に配分' % fmt_e(W_D), 'W = %s m to floor and walls' % fmt_e(W_D))))
    rows.append(('E', 'param_lata.txt', T('降雨 %g mm/h %s m(2)、全セル、p = p_w(自動)' % (num('param_lata.txt', 'prval(1:2,1)'), fmt_e(water('param_lata.txt'))),
                                          'rainfall %g mm/h %s m (2), all cells, p = p_w (automatic)' % (num('param_lata.txt', 'prval(1:2,1)'), fmt_e(water('param_lata.txt')))),
                 fmt_e(num('param_lata.txt', 'morfac')), upd('param_lata.txt'),
                 T('W = %s m(窪みは床と壁に配分)' % fmt_e(W_E), 'W = %s m (shared in the pit)' % fmt_e(W_E))))
    fs = 'param_surf.txt'
    rows.append(('F', fs, T('浸透 + 裸岩の流出 f_surf f_b (P − I) = %s m(3)' % fmt_e(water(fs)),
                            'infiltration + bare-rock runoff = %s m (3)' % fmt_e(water(fs))),
                 fmt_e(num(fs, 'morfac')), upd(fs), 'Δz = −%s m' % fmt_e(wcap(fs))))
    dzm = num('param_clip.txt', 'dissol_dzmax')
    nup = round(num('param_clip.txt', 'tt') / num('param_clip.txt', 'dt_geomorph'))
    rows.append(('G', 'param_clip.txt', T('A と同じ浸透、dissol_dzmax = %s m' % fmt_e(dzm), 'as A, dissol_dzmax = %s m' % fmt_e(dzm)),
                 fmt_e(num('param_clip.txt', 'morfac')), upd('param_clip.txt'), 'Δz = −%d × %s = −%s m' % (nup, fmt_e(dzm), fmt_e(nup * dzm))))
    fsol2 = float(np.loadtxt(path('data_dissol', 'sol2.txt')).mean())
    rows.append(('H', 'param_map2.txt', T('A と同じ浸透、可溶率 %g(sol2.txt)' % fsol2, 'as A, soluble fraction %g (sol2.txt)' % fsol2),
                 fmt_e(num('param_map2.txt', 'morfac')), upd('param_map2.txt'), 'Δz = −%s m' % fmt_e(fsol2 * wcap('param_map2.txt'))))
    rows.append(('I', 'param_rech.txt', T('岩への涵養(土層 → 管路 %g mm/h)%s m(4)' % (num('param_rech.txt', 'gwc_leak_mmh'), fmt_e(water('param_rech.txt'))),
                                          'recharge to the rock (soil → conduit %g mm/h) %s m (4)' % (num('param_rech.txt', 'gwc_leak_mmh'), fmt_e(water('param_rech.txt')))),
                 fmt_e(num('param_rech.txt', 'morfac')), upd('param_rech.txt'), 'Δz = −%s m' % fmt_e(wcap('param_rech.txt'))))
    fj = 'param_rechsurf.txt'
    rows.append(('J', fj, T('岩への涵養 + 裸岩の流出 f_surf f_b (P − I) = %s m(5)' % fmt_e(water(fj)),
                            'recharge + bare-rock runoff = %s m (5)' % fmt_e(water(fj))),
                 fmt_e(num(fj, 'morfac')), upd(fj), 'Δz = −%s m' % fmt_e(wcap(fj))))
    rows.append((T('A 往復', 'A rt'), 'param_rt*.txt', T('A を %g s(更新の間隔の途中)で保存して継続' % num('param_rt1.txt', 'tt'),
                                                           'A saved at %g s (inside an update interval) and continued' % num('param_rt1.txt', 'tt')),
                 '', '', T('通し計算とバイト一致', 'byte-identical to straight run')))
    rows.append((T('F 往復', 'F rt'), 'param_surf_rt*.txt', T('F を %g s で保存して継続' % num('param_surf_rt1.txt', 'tt'),
                                                                'F saved at %g s and continued' % num('param_surf_rt1.txt', 'tt')),
                 '', '', T('通し計算とバイト一致', 'byte-identical to straight run')))
    cols = [0.0, 0.06, 0.215, 0.655, 0.725, 0.815]
    for k, row in enumerate(rows):
        y = 0.95 - k * 0.066
        for m, (cx, txt) in enumerate(zip(cols, row)):
            d.text(cx, y, txt, transform=d.transAxes, fontsize=8, color=F.TEXT if k else F.TEXT2, ha='left', va='center')
        if k in (0, 10):
            d.plot([0, 1.0], [y - 0.033, y - 0.033], color=F.GRID if k else F.TEXT2, lw=0.8, transform=d.transAxes, clip_on=False)
    F.note(d, 0.0, 0.0, T('平坦な %d × %d セル(Δx = %g m)の閉領域。溶ける厚さは w = k_d f_sol F morfac(k_d = c_eq/ρ_r = %g)。'
                          '残渣率は A だけ %g(他は 0)。\n水量 F の括弧の数字は dissol_src。D・E は窪み(b・c)、B は可溶率の分布(a)を使い、'
                          'ほかは全セルが同じ値になる。'
                          % (NX, NX, DX, KD, num('param.txt', 'dissol_fres')),
                          'Flat closed domain of %d × %d cells (Δx = %g m). Dissolved thickness w = k_d f_sol F morfac (k_d = c_eq/ρ_r = %g). '
                          'Residue fraction %g in A only (0 elsewhere).\nThe number in brackets after F is dissol_src. D and E use the pit '
                          '(b, c), B the soluble map (a); in the others all cells take the same value.'
                          % (NX, NX, DX, KD, num('param.txt', 'dissol_fres'))),
           transform=d.transAxes, ha='left', va='bottom')
    d.axis('off')
    d.set_title(T('(d) 構成(水量の源と解析値)', '(d) Configurations (water source and analytical value)'))
    F.save(fig, 'setup.webp')


def items():
    """判定の項目ごとの (名前, 最大相対誤差, 許容)。Check_analytic.py と同じ解析値・許容。"""
    out = []
    z = rb('result', 'Z9998.bil')
    sd = rb('result', 'Sd9998.bil')
    fres = num('param.txt', 'dissol_fres')
    out.append(('A z', np.abs(z + (1 - fres) * W_A).max() / ((1 - fres) * W_A), 1e-6))
    out.append(('A sd', np.abs(sd - (num('param.txt', 'sd0') + fres * W_A)).max() / (num('param.txt', 'sd0') + fres * W_A), 1e-6))
    hgc = rb('result_sink', 'Hgc0003.bil')
    z = rb('result_sink', 'Z9998.bil')
    fac = KD * num('param_sink.txt', 'dissol_fsink') * num('param_sink.txt', 'morfac')
    inner = SOL > 0
    ana = -fac * hgc
    out.append((T('B 中心', 'B centre'), (np.abs(z - ana)[inner] / np.abs(ana[inner])).max(), 1e-6))
    for case, rdir, fn in (('C', 'result_rain', 'param_rain.txt'),):
        z = rb(rdir, 'Z9998.bil')
        out.append((case, np.abs(z + wcap(fn)).max() / wcap(fn), 1e-6))
    for case, rdir, auto, w, rtol in (('D', 'result_lat', False, W_D, 1e-6), ('E', 'result_lata', True, W_E, 1e-4)):
        dz = lateral(auto, w)
        z = rb(rdir, 'Z9998.bil')
        ana = ZPIT - dz
        sel = dz > 0
        out.append((T('%s 床と壁' % case, '%s floor, walls' % case), (np.abs(z - ana)[sel] / np.abs(ana[sel])).max(), rtol))
        out.append((T('%s 総和' % case, '%s total' % case), abs((ZPIT - z).sum() - dz.sum()) / dz.sum(), 1e-3))
    for case, rdir, fn, val, rtol in (('F', 'result_surf', 'param_surf.txt', None, 1e-6),
                                      ('G', 'result_clip', 'param_clip.txt', None, 1e-6),
                                      ('H', 'result_map2', 'param_map2.txt', None, 1e-6),
                                      ('I', 'result_rech', 'param_rech.txt', None, 1e-3),
                                      ('J', 'result_rechsurf', 'param_rechsurf.txt', None, 1e-3)):
        if case == 'G':
            val = round(num(fn, 'tt') / num(fn, 'dt_geomorph')) * num(fn, 'dissol_dzmax')
        elif case == 'H':
            val = float(np.loadtxt(path('data_dissol', 'sol2.txt')).mean()) * wcap(fn)
        else:
            val = wcap(fn)
        z = rb(rdir, 'Z9998.bil')
        out.append((case, np.abs(z + val).max() / val, rtol))
    return out


def result():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], hspace=0.42, wspace=0.3)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) 判定の値
    it = items()
    floor = 1e-9
    for k, (name, e, tol) in enumerate(it):
        F.rect(a, k - 0.38, floor / 10, 0.76, tol - floor / 10, F.BAND, zorder=0)
        a.plot([k - 0.38, k + 0.38], [tol, tol], color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2)
        a.plot(k, max(e, floor), 'o', ms=6.5, color=F.SERIES[0], mec='white', mew=0.6, zorder=4)
        F.note(a, k, max(e, floor) * 0.45, '%.2e' % e, ha='center', va='top', fontsize=7)
    a.set_yscale('log')
    a.set_ylim(floor, 3e-3)
    a.set_xlim(-0.6, len(it) - 0.4)
    a.set_xticks(range(len(it)))
    a.set_xticklabels([x[0] for x in it], fontsize=8)
    a.set_ylabel(T('解析値との最大相対誤差', 'largest relative error'))
    a.set_title(T('(a) 判定の値(灰色の範囲が許容、破線がその上限。B の外側と D の触れないセルは誤差 0)',
                  '(a) Judged values (grey: tolerance, dashed: its limit; B outside and untouched cells of D: error 0)'))
    F.grid(a, axis='y')

    # (b)(c) D・E: 窪みを通る 2 行の溶けた厚さ
    ii = np.arange(C - 3, C + 4)
    for ax, case, rdir, auto, w in ((b, 'D', 'result_lat', False, W_D), (c, 'E', 'result_lata', True, W_E)):
        dz = lateral(auto, w)
        z = rb(rdir, 'Z9998.bil')
        meas = ZPIT - z
        for k, j in enumerate((C, C - 1)):
            ax.plot(*F.steps(ii + 1, dz[j, ii] * 1e4), color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2,
                    label=T('解析値', 'analytical') if k == 0 else None)
            ax.plot(ii + 1, meas[j, ii] * 1e4, 'o' if k == 0 else 's', ms=6 if k == 0 else 5, color=F.SERIES[k],
                    mec='white', mew=0.6, zorder=4,
                    label=T('行 %d(%s)' % (j + 1, '窪みの中央' if k == 0 else '窪みの北端'),
                            'row %d (%s)' % (j + 1, 'pit centre' if k == 0 else 'north edge of the pit')))
        F.rect(ax, C - 1 + 0.5, -1, 3, 20, F.WATER, zorder=0)
        ax.set_xlim(ii[0] + 0.5, ii[-1] + 1.5)
        ax.set_ylim(0, 8.0)
        ax.set_xticks(ii + 1)
        ax.set_xlabel(T('i(列。色の帯が窪み)', 'i (column; shaded: pit)'))
        ax.set_ylabel(T('溶けた厚さ z₀ − z (10⁻⁴ m)', 'dissolved z₀ − z (10⁻⁴ m)'))
        ax.legend(loc='upper center', fontsize=7.5, ncol=1)
        F.grid(ax, axis='y')
    b.set_title(T('(b) D: p = %g(W = %s m)' % (num('param_lat.txt', 'dissol_lat'), '%.0e' % W_D),
                  '(b) D: p = %g (W = %s m)' % (num('param_lat.txt', 'dissol_lat'), '%.0e' % W_D)))
    c.set_title(T('(c) E: p = p_w(乾いたセルも W)', '(c) E: p = p_w (dry cells also W)'))

    # (d) B: 中央の行
    hgc = rb('result_sink', 'Hgc0003.bil')
    z = rb('result_sink', 'Z9998.bil')
    fac = KD * num('param_sink.txt', 'dissol_fsink') * num('param_sink.txt', 'morfac')
    ana = np.where(SOL > 0, -fac * hgc, 0.0)
    xi = np.arange(1, NX + 1)
    d.plot(*F.steps(xi, ana[C] * 1e3), color=F.THEORY, lw=1.0, ls=(0, (4, 2)), zorder=2, label=T('解析値 −%g hgc' % fac, 'analytical −%g hgc' % fac))
    d.plot(xi, z[C] * 1e3, 'o', ms=4.5, color=F.SERIES[0], mec='white', mew=0.5, zorder=4, label=T('計算(行 %d)' % (C + 1), 'computed (row %d)' % (C + 1)))
    F.rect(d, C - 2 + 0.5, -20, 5, 40, F.WINDOW, zorder=0)
    d.set_xlim(0.5, NX + 0.5)
    d.set_ylim(-13.5, 4.0)
    d.set_xticks([1, 6, 11, 16, 21])
    F.note(d, C + 1, -11.8, 'hgc = %.5f m' % float(hgc[C, C]), ha='center', va='center', fontsize=7.5)
    d.set_xlabel(T('i(列。色の帯が可溶の 5 セル)', 'i (column; shaded: soluble cells)'))
    d.set_ylabel(T('Δz = z − z₀ (10⁻³ m)', 'Δz = z − z₀ (10⁻³ m)'))
    d.set_title(T('(d) B: 中央の行の Δz', '(d) B: Δz along the central row'))
    d.legend(loc='upper center', fontsize=7.5)
    F.grid(d, axis='y')
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
