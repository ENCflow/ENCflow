#!/usr/bin/env python3
"""test/berode の図: 側岸侵食(f_berode)と、定着・崩落土塊との結合。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)・figs/repose.svg(安息角崩落と組むとき)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(make_init.py)と param の値から描く。結果図は ./Run.sh の結果
(save_*/state.dat、result_slump*/Ht9998.txt、Screen.log の台帳の行)を読み、検定(Check_berode.py)と
同じ量(水路に接する河岸 2 行の Δz、損失体積の比、台帳の比、崖錐の総量)を描く。安息角崩落と組む図は
rep35・rep60 の横断と、10 s から 60 s に崩落・安息角崩落が動かした体積(項目 9 の台帳の差)を描く。
"""
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_init import NX, NY, DX, J1, J2, S, BANK, H_UP, H_DN, I_DAM  # noqa: E402

SD0 = 10.0
H_C, H_COVER = 1.5, 0.1              # param_slump.txt の rf_hc・berode_hcover
TOL_RATIO, RATIO_FIX, RATIO_COVER = 0.02, 0.05, 0.1     # Check_berode.py の許容


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    assert struct.unpack('<i', f.read(4))[0] == n
    return p


def read_rle(f):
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


def dz_of(tag):
    """save_<tag>/state.dat の z − zinit(行 = j、北 → 南)。"""
    z0 = np.loadtxt(os.path.join(HERE, 'zinit.txt'))
    with open(os.path.join(HERE, 'save_%s' % tag, 'state.dat'), 'rb') as f:
        read_rle(f)
        z = read_rle(f).reshape(NY, NX)
    return z - z0


def ledgers():
    """Screen.log の台帳(bank erosion moved・rockfall moved)を構成ごとに読む(Check_berode.py と同じ)。
    台帳の行はランク局所の値なので、同じ実行の行をすべて合算する(逐次は 1 行)。"""
    lb, lr, cur = {}, {}, None
    for line in open(os.path.join(HERE, 'Screen.log'), encoding='utf-8', errors='replace'):
        m = re.search(r'reading list_sysparam in param_(\w+)\.txt', line)
        if m:
            cur = m.group(1)
            continue
        m = re.search(r'bank erosion moved\s+([0-9.Ee+-]+)\s*m3', line)
        if m and cur:
            lb.setdefault(cur, []).append(float(m.group(1)))
        m = re.search(r'rockfall moved\s+([0-9.Ee+-]+)\s*m3', line)
        if m and cur:
            lr.setdefault(cur, []).append(float(m.group(1)))
    return {k: sum(v) for k, v in lb.items()}, {k: sum(v) for k, v in lr.items()}


def setup():
    fig = F.plt.figure(figsize=(11.0, 6.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.78, 1.05], width_ratios=[1.0, 1.0], hspace=0.32, wspace=0.2)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面(北が上。j = 1 が北端の行)
    L, W = NX * DX, NY * DX
    ych = (NY - J2) * DX                  # 水路の南端の y
    F.rect(a, 0, 0, L, W, F.HIGH)
    F.rect(a, 0, ych - DX, L, DX, F.WINDOW)
    F.rect(a, 0, ych + (J2 - J1 + 1) * DX, L, DX, F.WINDOW)
    F.rect(a, 0, ych, I_DAM * DX, (J2 - J1 + 1) * DX, F.WATER)
    F.rect(a, I_DAM * DX, ych, L - I_DAM * DX, (J2 - J1 + 1) * DX, F.WATER, alpha=0.45)
    F.rect(a, 0, 0, L, W, 'none', ec=F.WALL, lw=2.4, zorder=4)
    a.plot([I_DAM * DX] * 2, [ych, ych + (J2 - J1 + 1) * DX], color=F.TEXT, lw=1.2, ls=(0, (4, 2)))
    F.label(a, 15, ych + 5, T('初期の水深 %.1f m' % H_UP, 'initial depth %.1f m' % H_UP), ha='center', va='center')
    F.label(a, 45, ych + 5, T('初期の水深 %.1f m' % H_DN, 'initial depth %.1f m' % H_DN), ha='center', va='center')
    F.label(a, I_DAM * DX, ych + (J2 - J1 + 1) * DX - 1.2, T('水面の段(t = 0 に解放)', 'step in the water surface '
                                                          '(released at t = 0)'), ha='center', va='center')
    for y0 in (ych - DX, ych + (J2 - J1 + 1) * DX):
        F.label(a, 42, y0 + 0.5, T('水路に接する河岸(判定 2: 全 60 セルが Δz < 0)',
                                   'bank next to the channel (criterion 2: all 60 cells Δz < 0)'),
                ha='center', va='center', fontsize=7)
    F.label(a, 16, 18, T('接しない河岸(判定 2: Δz = 0)', 'bank away from the channel (criterion 2: Δz = 0)'),
            ha='center', va='center', fontsize=7)
    F.label(a, 16, 2, T('接しない河岸(判定 2: Δz = 0)', 'bank away from the channel (criterion 2: Δz = 0)'),
            ha='center', va='center', fontsize=7)
    F.dim(a, (-1.6, ych), (-1.6, ych + (J2 - J1 + 1) * DX), T('10 m', '10 m'), rotation=90)
    F.dim(a, (0, -1.4), (L, -1.4), T('60 m(Δx = 1 m)', '60 m (Δx = 1 m)'))
    F.note(a, L + 0.6, W / 2, T('四周は壁\n(閉じた領域)', 'walls on\nall sides\n(closed)'), ha='left', va='center')
    a.set_xlim(-3.2, L + 6.5)
    a.set_ylim(-2.6, W + 0.6)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(水路の河床より 2 m 高い乾いた河岸。河床勾配 %.3f で西が高い)' % S,
                  '(a) Plan (dry banks 2 m above the channel bed; bed slope %.3f, higher in the west)' % S))

    # (b) 縦断(水路の中央の行)
    xc = (np.arange(NX) + 0.5) * DX
    zb = -S * xc
    eta = zb + np.where(np.arange(1, NX + 1) <= I_DAM, H_UP, H_DN)
    F.section(b, xc, zb, eta, zmin=-0.5, cells=False)
    b.plot(xc, zb + BANK, color=F.GROUND_LINE, lw=0.9, ls=(0, (4, 3)))
    F.note(b, 2, BANK - S * 2 + 0.06, T('河岸の上面(河床 +2 m)', 'top of the banks (bed +2 m)'), ha='left', va='bottom')
    F.dim(b, (10, -S * 10), (10, -S * 10 + H_UP), '%.1f m' % H_UP, offset=(2.2, 0.0))
    F.dim(b, (50, -S * 50), (50, -S * 50 + H_DN), '%.1f m' % H_DN, offset=(2.2, 0.0))
    b.axvline(I_DAM * DX, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    b.set_xlim(0, L)
    b.set_ylim(-0.5, 2.4)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('西端の河床からの高さ (m)', 'height above the bed at x = 0 (m)'))
    b.set_title(T('(b) 縦断(閉じた領域のダム破壊流、60 s)', '(b) Long section (dam break in a closed domain, 60 s)'))

    # (c) 横断(x = 15.5 m。北の河岸寄り)と、河岸面の侵食・崩落の規則
    js = np.arange(1, 10)
    y = (js - 0.5) * DX
    zbx = np.where((js >= J1) & (js <= J2), 0.0, BANK)
    etax = np.where(zbx < 1.0, H_UP, zbx)
    F.section(c, y, zbx, etax, zmin=-0.4)
    c.set_xlim(1.0, 9.0)
    c.set_ylim(-0.4, 2.6)
    F.label(c, (J1 - 1.5) * DX, BANK + 0.18, T('河岸 b(行 %d)' % (J1 - 1), 'bank b (row %d)' % (J1 - 1)),
            ha='center', va='bottom')
    F.label(c, (J1 - 0.5) * DX + 0.1, H_UP + 0.18, T('脚部 w', 'toe w'), ha='center', va='bottom')
    c.annotate('', xy=((J1 - 0.5) * DX, 0.35), xytext=((J1 - 1.5) * DX, 0.75),
               arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=1.6, connectionstyle='arc3,rad=0.25'))
    F.label(c, 6.7, 0.42, T('側岸侵食\n(1−λ) E_b h_w L_k', 'bank erosion\n(1−λ) E_b h_w L_k'), ha='left', va='center')
    F.dim(c, (5.85, 0.0), (5.85, H_UP), 'h_w', offset=(0.0, 0.0))
    F.dim(c, (2.0, 0.0), (2.0, BANK), '2 m')
    c.plot([1.0, 5.0], [H_C, H_C], color=F.THEORY, lw=0.9, ls=(0, (4, 2)))
    F.note(c, 1.15, H_C + 0.06, T('slump: H_c = 1.5 m', 'slump: H_c = 1.5 m'), ha='left', va='bottom')
    F.note(c, 4.9, -0.32, T('水路の行 →', 'channel rows →'), ha='left', va='bottom')
    c.set_xticks([])
    c.spines['bottom'].set_visible(False)
    c.set_ylabel(T('水路の河床からの高さ (m)', 'height above the channel bed (m)'))
    c.set_title(T('(c) 横断(x = 15.5 m の北の河岸寄り)と河岸面', '(c) Cross-section near the north bank (x = 15.5 m)'))
    F.save(fig, 'setup.webp')


def result():
    fig, ax = F.figure(2, 2, width=11.0, height=7.2, gridspec_kw=dict(hspace=0.48, wspace=0.42))
    a, b, c, d = ax[0, 0], ax[0, 1], ax[1, 0], ax[1, 1]
    xc = (np.arange(NX) + 0.5) * DX
    jn = J1 - 1                                    # 北の、水路に接する河岸の行
    dz = {t: dz_of(t) for t in ('kb1', 'kb2', 'fix0', 'fix1', 'slump', 'slump0')}
    loss = {t: -(dz[t][jn - 1, :].sum() + dz[t][J2, :].sum()) * DX * DX for t in dz}
    vbank, vrock = ledgers()

    # (a) 水路に接する河岸の Δz の縦断(北の行。南の行も同じ)
    a.axhline(0.0, color=F.TEXT2, lw=0.6)
    a.plot(xc, dz['kb1'][jn - 1] * 1e3, color=F.SERIES[0], lw=1.8, label='kb1: K_b = 1e-5 m/s')
    a.plot(xc, dz['kb2'][jn - 1] * 1e3, color=F.SERIES[1], lw=1.8, label='kb2: K_b = 2e-5 m/s')
    a.plot(xc, dz['kb2'][jn - 1] * 0.5e3, color=F.SERIES[2], lw=1.2, ls=(0, (3, 2)),
           label=T('kb2 の 1/2(線形なら kb1 に重なる)', 'kb2 halved (on kb1 if linear)'))
    a.plot(xc, dz['fix1'][jn - 1] * 1e3, color=F.SERIES[3], lw=1.6,
           label=T('fix1: kb1 + 定着(河岸にも効かせる)', 'fix1: kb1 + fixation (also on banks)'))
    a.axvline(I_DAM * DX, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    F.note(a, I_DAM * DX + 0.6, -11.5, T('初期の水面の段', 'initial step'), ha='left', va='bottom')
    a.set_xlim(0, NX * DX)
    a.set_ylim(-12.8, 6.0)
    a.set_yticks(np.arange(-12, 1, 2))
    a.set_xlabel('x (m)')
    a.set_ylabel(T('河岸の Δz (mm)', 'bank Δz (mm)'))
    a.set_title(T('(a) 水路に接する河岸の後退(60 s。北の行)', '(a) Lowering of the bank next to the channel (60 s)'))
    a.legend(loc='upper center', fontsize=7.5, ncol=2)
    F.grid(a)

    # (b) 判定の値と合格の範囲(項目 3 は |比/2 − 1| < 0.02 と同じ形に直して描く)
    rows = [
        (T('(3) |kb2/kb1 ÷ 2 − 1|', '(3) |kb2/kb1 ÷ 2 − 1|'), abs(loss['kb2'] / loss['kb1'] / 2.0 - 1.0), TOL_RATIO),
        (T('(5) fix1/kb1 の河岸損失', '(5) bank loss fix1/kb1'), loss['fix1'] / loss['kb1'], RATIO_FIX),
        (T('(7) 側岸侵食 slump/slump0', '(7) bank erosion slump/slump0'), vbank['slump'] / vbank['slump0'],
         RATIO_COVER),
        (T('(8) 崖錐/崩落の台帳', '(8) talus/rockfall ledger'),
         np.loadtxt(os.path.join(HERE, 'result_slump', 'Ht9998.txt')).sum() * DX * DX / vrock['slump'], 1.0),
    ]
    xmin = 3e-5
    for k, (name, val, hi) in enumerate(rows):
        yk = len(rows) - 1 - k
        F.rect(b, xmin, yk - 0.2, hi - xmin, 0.4, F.BAND, zorder=0, label=T('合格の範囲', 'pass range') if k == 0 else None)
        b.plot([hi, hi], [yk - 0.3, yk + 0.3], color=F.THEORY, lw=1.0)
        F.note(b, hi, yk + 0.33, ('< %g' % hi) if k != 3 else T('0 < 比 < 1', '0 < ratio < 1'), ha='center', va='bottom')
        b.plot([val], [yk], marker='o', ms=7, color=F.SERIES[0], mec='white', zorder=4)
        F.note(b, val, yk - 0.26, '%.3g' % val, ha='center', va='top', color=F.TEXT)
    b.set_xscale('log')
    b.set_xlim(xmin, 10)
    b.set_ylim(-0.75, len(rows) - 0.05)
    b.set_yticks(range(len(rows)))
    b.set_yticklabels([r[0] for r in rows][::-1], fontsize=8)
    b.set_xlabel(T('判定の値(対数)', 'value of the criterion (log)'))
    b.set_title(T('(b) 判定の値(点)と合格の境界(縦線)', '(b) Values of the criteria (dots) and limits (bars)'))
    b.legend(loc='upper left', fontsize=7.5)
    F.grid(b, axis='x')

    # (c) slump の横断(x = 15.5 m):初期と 60 s 後の地盤、崖錐
    i = 15
    js = np.arange(1, NY + 1)
    yv = (js - 0.5) * DX
    z0 = np.loadtxt(os.path.join(HERE, 'zinit.txt'))[:, i] - (10.0 - S * (i + 0.5) * DX)
    z1 = z0 + dz['slump'][:, i]
    ht = np.loadtxt(os.path.join(HERE, 'result_slump', 'Ht9998.txt'))[:, i]
    xs, zs0 = F.steps(yv, z0)
    _, zs1 = F.steps(yv, z1)
    _, hts = F.steps(yv, ht)
    c.fill_between(xs, -0.4, zs1, color=F.GROUND, lw=0)
    c.fill_between(xs, zs1 - hts, zs1, where=hts > 0, color=F.SERIES[3], alpha=0.55, lw=0,
                   label=T('崖錐 ht(slump)', 'talus ht (slump)'))
    c.plot(xs, zs0, color=F.TEXT2, lw=1.0, ls=(0, (3, 2)), label=T('初期の地盤', 'initial ground'))
    c.plot(xs, zs1, color=F.GROUND_LINE, lw=1.4, label=T('60 s 後の地盤(slump)', 'ground after 60 s (slump)'))
    for jb, jt in ((J1 - 1, J1), (J2 + 1, J2)):
        step = z1[jb - 1] - z1[jt - 1]
        F.dim(c, (yv[jb - 1] + (0.75 if jb < jt else -0.75), z1[jt - 1]),
              (yv[jb - 1] + (0.75 if jb < jt else -0.75), z1[jb - 1]), '%.3f m' % step, offset=(0.0, 0.0))
    c.set_xlim(0, NY * DX)
    c.set_ylim(-0.4, 2.4)
    c.set_xlabel(T('y 方向の位置(北端から, m)', 'distance from the north edge (m)'))
    c.set_ylabel(T('水路の河床からの高さ (m)', 'height above the channel bed (m)'))
    c.set_title(T('(c) slump の横断(x = 15.5 m):段は H_c = 1.5 m まで崩れる',
                  '(c) Cross-section of slump (x = 15.5 m): the step falls to H_c = 1.5 m'))
    c.legend(loc='upper center', fontsize=7.5)
    F.grid(c)

    # (d) 脚部の崖錐の縦断(slump・slump0)と遮蔽の厚さ h_cover
    for k, tag in enumerate(('slump', 'slump0')):
        htx = np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Ht9998.txt'))[J1 - 1]
        d.plot(xc, htx, color=F.SERIES[k], lw=1.6 if k == 0 else 1.2, ls='-' if k == 0 else (0, (3, 2)),
               label=T('slump(遮蔽 h_cover = 0.1 m)', 'slump (shielding h_cover = 0.1 m)') if k == 0 else
               T('slump0(遮蔽なし)', 'slump0 (no shielding)'))
    d.axhline(H_COVER, color=F.THEORY, lw=1.0, ls=(0, (4, 2)))
    F.note(d, 1.0, H_COVER - 0.004, T('h_cover(この厚さ以上で河岸面を完全に遮蔽)', 'h_cover (full shielding at or above)'),
           ha='left', va='top')
    d.axvline(I_DAM * DX, color=F.TEXT2, lw=0.8, ls=(0, (3, 2)))
    d.set_xlim(0, NX * DX)
    d.set_ylim(0.05, 0.28)
    d.set_xlabel('x (m)')
    d.set_ylabel(T('脚部の崖錐の厚さ ht (m)', 'talus thickness at the toe ht (m)'))
    d.set_title(T('(d) 脚部の崖錐(60 s 後。水路の北端の行)', '(d) Talus at the toe (after 60 s, north channel row)'))
    d.legend(loc='upper center', fontsize=7.5)
    F.grid(d)
    F.save(fig, 'result.webp')


def rep_ledgers():
    """Screen.log の崩落・安息角崩落の台帳(かさの体積)を実行ごとに合算する(Check_berode.py の項目 9 と同じ)。"""
    rock, aval, cur = {}, {}, None
    for line in open(os.path.join(HERE, 'Screen.log'), encoding='utf-8', errors='replace'):
        m = re.search(r'reading list_sysparam in param_(\w+)\.txt', line)
        if m:
            cur = m.group(1)
            continue
        m = re.search(r'rockfall moved\s+(\S+)\s*m3 \(bulk\) over (\d+) free-face', line)
        if m and cur:
            rock[cur] = rock.get(cur, 0.0) + float(m.group(1))
        m = re.search(r'avalanching moved\s+(\S+)\s*m3 \(bulk\) over (\d+) edge-updates', line)
        if m and cur:
            aval[cur] = aval.get(cur, 0.0) + float(m.group(1))
    return rock, aval


def repose():
    fig, ax = F.figure(1, 2, width=11.0, height=3.9, gridspec_kw=dict(wspace=0.32, width_ratios=(1.25, 1.0)))
    a, b = ax[0], ax[1]
    tags = (('rep35', T('rep35(φ_r = 35°。注意が出る)', 'rep35 (φ_r = 35°, warned)')),
            ('rep60', T('rep60(φ_r = 60°。注意なし)', 'rep60 (φ_r = 60°, no warning)')))

    # (a) 60 s 後の横断(x = 15.5 m の北の河岸寄り)
    i = 15
    js = np.arange(1, NY + 1)
    yv = (js - 0.5) * DX
    zb = 10.0 - S * (i + 0.5) * DX
    z0 = np.loadtxt(os.path.join(HERE, 'zinit.txt'))[:, i] - zb
    xs, zs0 = F.steps(yv, z0)
    a.plot(xs, zs0, color=F.TEXT2, lw=1.0, ls=(0, (3, 2)), label=T('初期の地盤', 'initial ground'))
    for k, (tag, lab) in enumerate(tags):
        z1 = z0 + dz_of(tag)[:, i]
        _, zs1 = F.steps(yv, z1)
        a.plot(xs, zs1, color=F.SERIES[k], lw=1.8 if k == 0 else 1.4, label=lab)
        jb = J1 - 1                                    # 水路に接する河岸の行
        step = z1[jb - 1] - z1[jb]
        if k == 0:
            F.dim(a, (5.35, z1[jb]), (5.35, z1[jb - 1]), T('%.2f m(≤ tan 35°·Δx)' % step,
                  '%.2f m (≤ tan 35°·Δx)' % step), offset=(0.15, 0.0), ha='left')
        else:
            F.dim(a, (4.65, z1[jb]), (4.65, z1[jb - 1]), T('%.2f m(= H_c)' % step, '%.2f m (= H_c)' % step),
                  offset=(-0.15, 0.0), ha='right')
    a.set_xlim(0, 10.0)
    a.set_ylim(-0.3, 2.4)
    a.set_xlabel(T('y 方向の位置(北端から, m)', 'distance from the north edge (m)'))
    a.set_ylabel(T('水路の河床からの高さ (m)', 'height above the channel bed (m)'))
    a.set_title(T('(a) 60 s 後の横断(x = 15.5 m):河岸の段の高さ', '(a) Cross-section after 60 s (x = 15.5 m): bank steps'))
    a.legend(loc='upper right', fontsize=7.5)
    F.grid(a)

    # (b) 10 s から 60 s に動いた体積(台帳の差。始めの段の崩れが終わった後、流れが作った段差の崩れ)
    rock, aval = rep_ledgers()
    xk = np.arange(2)
    w = 0.36
    for m, (led, col, lab) in enumerate(((rock, F.SERIES[3], T('崩落(f_rockfall)', 'rockfall (f_rockfall)')),
                                         (aval, F.SERIES[2], T('安息角崩落(f_repose)', 'avalanching (f_repose)')))):
        v = [led[t] - led[t + '_t10'] for t, _ in tags]
        xb = xk + (m - 0.5) * w
        b.bar(xb, v, width=w, color=col, label=lab)
        for x, y in zip(xb, v):
            F.note(b, x, y + 0.006, '%.3f' % y, ha='center', va='bottom')
    b.set_xticks(xk)
    b.set_xticklabels([T('rep35(φ_r = 35°)\n注意が出る', 'rep35 (φ_r = 35°)\nwarned'),
                       T('rep60(φ_r = 60°)\n注意なし', 'rep60 (φ_r = 60°)\nno warning')])
    b.set_xlim(-0.6, 1.6)
    b.set_ylim(0, 0.36)
    b.set_ylabel(T('10〜60 s に動いた体積 (m³、かさ)', 'volume moved in 10–60 s (m³, bulk)'))
    b.set_title(T('(b) 流れが作った段差を崩したのはどちらか', '(b) Which process removed the steps cut by the flow'))
    b.legend(loc='upper center', fontsize=7.5)
    F.grid(b, axis='y')
    F.save(fig, 'repose.svg')


if __name__ == '__main__':
    setup()
    result()
    repose()
