#!/usr/bin/env python3
"""test/slide の図: 瞬時流動化と斜面安定判定の保存則、安全率の式との一致。

  python3 Fig.py        → figs/setup.webp(配置)・figs/release.webp(構成 1・4)・figs/fslide.webp(構成 2・3)・
                          figs/selectors.webp(構成 5〜8)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(Check_slide.py・make_fs.py・dbinit.txt・param*.txt)から描く。結果図は ./Run.sh の
最終状態(save*/state.dat)と出力(result/・result_fs2/ の期間最大・最小の分布、result_fs_*/Fs0001.bil)、
画面出力 Screen_wet.log・Screen_wetdry.log(保持水の不足)を読み、
Check_slide.py・Check_slide_fs.py と同じ定数・セルの範囲・式で判定の値を計算し直す。result/ には構成 1 と 2 が
書くので、後に回す構成 2 の出力が残る(図はそれを読む)。
"""
import ast
import math
import os
import re
import sys
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)                      # 結果のファイルはケースのディレクトリからの相対パスで読む
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_fs as mf  # noqa: E402
import Check_slide_fs as CF  # noqa: E402
from matplotlib.colors import ListedColormap, TwoSlopeNorm  # noqa: E402


def load_check():
    """Check_slide.py の定数(大文字の名前)と関数だけを取り込む(検定の本体は実行しない)。"""
    path = os.path.join(HERE, 'Check_slide.py')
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
    ns = {'__name__': 'Check_slide', '__file__': path}
    for node in keep:
        try:
            exec(compile(ast.Module(body=[node], type_ignores=[]), path, 'exec'), ns)
        except NameError:
            pass                    # モードに依る値(SD0 など)は取り込まない
    return SimpleNamespace(**ns)


def nml(fn, key):
    """param ファイルから数値の設定を 1 つ読む(最初に現れた行)。"""
    for line in open(fn, encoding='utf-8'):
        m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % re.escape(key), line)
        if m:
            return float(m.group(1))
    raise KeyError(key)


C = load_check()
NX, NY, DX = C.NX, C.NY, C.DX
X = (np.arange(NX) + 0.5) * DX
Z0 = np.tile(np.where(X < C.XB, C.ST * (C.XB - X), 0.0), (NY, 1))
DB = np.loadtxt('dbinit.txt')                      # 崩壊深(Run.sh が make_dbinit.py で作る)
REL = DB > 0
JJ, II = np.where(REL)
I0, I1, J0, J1 = II.min() + 1, II.max() + 1, JJ.min() + 1, JJ.max() + 1
DREL = DB[REL].max()
SD_REL = nml('param.txt', 'sd0')                   # 構成 1・4 の可動層
SD_FS = nml('param_fs.txt', 'sd0')                 # 構成 2・3 の薄い土層
SY_FS = nml('param_fs.txt', 'sy0')
PHI_FS = nml('param_fs.txt', 'slide_phi')
GAM_FS = nml('param_fs.txt', 'slide_gamma')
TT_FS = nml('param_fs.txt', 'tt')
RAIN = float(re.search(r'prval\(1:2,1\)\s*=\s*[-+0-9.eE]+\s*,\s*([-+0-9.eE]+)',
                       open('param_fs.txt', encoding='utf-8').read()).group(1))     # mm/h
GW = CF.GRAV * CF.RHOW                             # γw (N/m3)
NAMES = ('h', 'z', 'hrs', 'hg', 'sd', 'hs')


def load_state(sdir):
    with open(os.path.join(sdir, 'state.dat'), 'rb') as f:
        return {k: np.array(C.read_rle_array(f, NX * NY)).reshape(NY, NX) for k in NAMES}


def fs_rain(t, tan_th=C.ST):
    """構成 2・3 の斜面の安全率の時間変化(降雨がすべて浸透し、h_w = r t / s_y。飽和までの式)。"""
    hw = np.minimum(RAIN / 3.6e6 * np.asarray(t, float) / SY_FS, SD_FS)
    return (1.0 - GW * hw / (GAM_FS * SD_FS)) * math.tan(math.radians(PHI_FS)) / tan_th


def walls(ax, x0, x1, y0, y1, lw=2.4):
    for xx, yy in (((x0, x1), (y0, y0)), ((x1, x1), (y0, y1)), ((x1, x0), (y1, y1)), ((x0, x0), (y1, y0))):
        ax.plot(xx, yy, color=F.WALL, lw=lw, zorder=6, solid_capstyle='butt')


def judge_panel(ax, items, title, xmin=1e-6):
    """判定の値 / 許容(1 未満で合格)を対数の横軸に並べる。items = (名前, 比, 注記)。"""
    yy = np.arange(len(items))[::-1].astype(float)
    for y0, (name, ratio, txt) in zip(yy, items):
        F.rect(ax, xmin, y0 - 0.3, 1.0 - xmin, 0.6, F.BAND, zorder=0.5)
        shown = max(ratio, xmin * 1.6)                  # 軸の左端より小さい値は左端に < で示す
        ax.plot([shown], [y0], marker='o' if ratio >= xmin * 1.6 else '<', ms=6.5, color=F.SERIES[0], mec='white',
                mew=0.7, ls='none', zorder=4)
        F.note(ax, shown * 1.6, y0 + 0.02, txt, ha='left', va='center', fontsize=7.5)
    ax.axvline(1.0, color=F.TEXT2, lw=0.8)
    ax.set_xscale('log')
    ax.set_xlim(xmin, 30)
    ax.set_yticks(yy)
    ax.set_yticklabels([it[0] for it in items], fontsize=8)
    ax.set_ylim(-0.7, len(items) - 0.3)
    ax.set_xlabel(T('判定の値 / しきい値(灰色の帯 = 1 未満 = 合格)', 'judged value / limit (grey band = below 1 = pass)'))
    ax.set_title(title)
    F.grid(ax, axis='x')


def plan_frame(ax, title):
    ax.axvline(C.XB, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=5)
    F.rect(ax, I0 - 1, NY - J1, I1 - I0 + 1, J1 - J0 + 1, 'none', ec=F.TEXT, lw=0.9, zorder=5, ls=(0, (1.5, 1.5)))
    ax.set_xlim(0, NX * DX)
    ax.set_ylim(0, NY * DX)
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(title)


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.25], width_ratios=[1.0, 1.0], hspace=0.38, wspace=0.2)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    L, W = NX * DX, NY * DX

    # (a) 構成 1〜4 の縦断(放出域の中央の行)
    zr = Z0[0]
    zmin = -SD_REL - 1.6
    xa, za = F.steps(X, zr)                    # 60 セルの階段(セルの境の線は細かすぎるので描かない)
    a.fill_between(xa, zmin, za, color=F.GROUND, lw=0, zorder=1)
    a.plot(xa, za, color=F.GROUND_LINE, lw=0.9, zorder=3)
    xs, zs = F.steps(X[I0 - 1:I1], zr[I0 - 1:I1])
    a.fill_between(xs, zs - DREL, zs, color=F.SERIES[1], alpha=0.85, lw=0, zorder=3.6)
    a.plot(xa, za - SD_REL, color=F.GROUND_LINE, lw=0.9, ls=(0, (4, 2)), zorder=3.7,
           label=T('可動層の底(構成 1・4、s_d = %.0f m)' % SD_REL, 'base of the mobile layer (configs 1, 4; s_d = %.0f m)' % SD_REL))
    a.plot(xa, za - SD_FS, color=F.GROUND_LINE, lw=0.8, ls=(0, (1, 1.5)), zorder=3.7,
           label=T('土層の底(構成 2・3、s_d = %.1f m)' % SD_FS, 'base of the soil layer (configs 2, 3; s_d = %.1f m)' % SD_FS))
    a.plot([0, 0], [zmin, C.ST * C.XB + 2.0], color=F.WALL, lw=2.4, zorder=6)
    a.plot([L, L], [zmin, 2.0], color=F.WALL, lw=2.4, zorder=6)
    a.plot([C.XB, C.XB], [zmin, 9.0], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=5)
    F.label(a, C.XB + 0.6, 10.3, T('遷緩点 x = %.0f m' % C.XB, 'slope break x = %.0f m' % C.XB), ha='left', va='center')
    for xr in (37.0, 43.0, 49.0, 55.0):          # 降雨は全域(矢印は平坦部の上に描く)
        F.arrow(a, (xr, 4.4), (xr, 1.0), color=F.WATER_LINE, lw=1.0)
    F.label(a, 46.0, 6.6, T('降雨 %.0f mm/h(構成 2・3)' % RAIN, 'rain %.0f mm/h (configs 2, 3)' % RAIN),
            ha='center', va='center')
    F.label(a, 3.0, 14.6, T('崩壊深 D = %.0f m(構成 1・4)' % DREL, 'failure depth D = %.0f m (configs 1, 4)' % DREL),
            ha='left', va='center')
    a.legend(loc='upper right', fontsize=7.2, frameon=True, facecolor='white', edgecolor='none', framealpha=0.9)
    a.set_xlim(-2, L + 2)
    a.set_ylim(zmin, 21.5)
    a.set_xlabel('x (m)')
    a.set_ylabel('z (m)')
    a.set_title(T('(a) 構成 1〜4: 縦断(y = 10 m)', '(a) Configurations 1–4: long section (y = 10 m)'))

    # (b) 構成 1〜4 の平面
    F.rect(b, 0, 0, C.XB, W, F.GROUND, zorder=0)
    F.rect(b, C.XB, 0, L - C.XB, W, F.HIGH, zorder=0, alpha=0.45)
    F.rect(b, I0 - 1, NY - J1, I1 - I0 + 1, J1 - J0 + 1, F.SERIES[1], ec=F.TEXT, lw=0.8, zorder=2, alpha=0.85)
    b.plot([C.XB, C.XB], [0, W], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=3)
    walls(b, 0, L, 0, W)
    F.label(b, (I0 - 1 + I1) / 2 + 2.0, NY - J1 - 1.2,
            T('崩壊深 D = %.0f m(%d セル)' % (DREL, REL.sum()), 'D = %.0f m (%d cells)' % (DREL, REL.sum())),
            ha='center', va='top')
    F.label(b, 15.0, W - 2.4, T('斜面 tanθ = %.1f(東へ下る)' % C.ST, 'slope tanθ = %.1f\n(down to the east)' % C.ST),
            ha='center', va='center')
    F.label(b, 45.0, W / 2, T('平坦(z = 0)', 'flat (z = 0)'), ha='center', va='center')
    b.set_xlim(-1, L + 1)
    b.set_ylim(-1, W + 1)
    b.set_aspect('equal')
    b.set_xlabel('x (m)')
    b.set_ylabel('y (m)')
    b.set_title(T('(b) 構成 1〜4: 平面(%d × %d セル、4 辺とも壁)' % (NX, NY),
                  '(b) Configurations 1–4: plan (%d × %d cells, walls on all edges)' % (NX, NY)))

    # (c) 構成 5〜8 の平面
    n5x, n5y = mf.NX, mf.NY
    zz = np.array([[mf.z_of(i, j) for i in range(1, n5x + 1)] for j in range(1, n5y + 1)])
    lake = np.array([[mf.h_of({'lake': True}, i, j) > 0 for i in range(1, n5x + 1)] for j in range(1, n5y + 1)])
    c.imshow(lake.astype(float), origin='upper', extent=[0, n5x * mf.DX, n5y * mf.DX, 0],
             cmap=ListedColormap([F.GROUND, F.WATER]), vmin=0, vmax=1, interpolation='nearest', zorder=0)
    xc5 = (np.arange(n5x) + 0.5) * mf.DX
    yc5 = (np.arange(n5y) + 0.5) * mf.DX
    cs = c.contour(xc5, yc5, zz, levels=np.arange(12, 31, 2), colors=F.TEXT2, linewidths=0.5, zorder=2)
    c.clabel(cs, levels=cs.levels[::2], fmt='%.0f', fontsize=6.5)
    (pi0, pi1), (pj0, pj1) = mf.REL_I, mf.REL_J
    F.rect(c, (pi0 - 1) * mf.DX, (pj0 - 1) * mf.DX, (pi1 - pi0 + 1) * mf.DX, (pj1 - pj0 + 1) * mf.DX,
           F.SERIES[1], ec=F.TEXT, lw=0.8, zorder=3, alpha=0.85)
    F.rect(c, mf.DX, mf.DX, (n5x - 2) * mf.DX, (n5y - 2) * mf.DX, 'none', ec=F.TEXT, lw=0.8, zorder=3,
           ls=(0, (3, 2)))
    walls(c, 0, n5x * mf.DX, 0, n5y * mf.DX)
    tan5 = math.hypot(mf.A, mf.B)
    ux, uy = mf.A / tan5, mf.B / tan5
    F.arrow(c, (4.0, 4.0), (4.0 + 9.0 * ux, 4.0 + 9.0 * uy), color=F.FLOW, lw=1.4)
    F.label(c, 5.0, 12.0, T('最急勾配 tanθ = %.4f' % tan5, 'steepest slope tanθ = %.4f' % tan5), ha='left', va='center')
    F.label(c, 20.0, 2.6, 'z = %.0f − %.2f x − %.2f y' % (mf.Z0, mf.A, mf.B), ha='center', va='center')
    F.label(c, 33.0, 27.0, T('湖(水位 %.0f m)' % mf.LAKE_E, 'lake (level %.0f m)' % mf.LAKE_E), ha='center', va='center')
    F.label(c, (pi0 - 1 + pi1) / 2 * mf.DX, (pj0 - 1) * mf.DX - 0.6, 'fs_m1, fs_m0', ha='center', va='bottom')
    F.label(c, 2.0, n5y * mf.DX - 3.4, T('破線の内側: 判定に使う内部のセル', 'inside the dashed line: interior cells judged'),
            ha='left', va='center', fontsize=7.5)
    c.set_xlim(-0.8, n5x * mf.DX + 0.8)
    c.set_ylim(n5y * mf.DX + 0.8, -0.8)
    c.set_aspect('equal')
    c.set_xlabel('x (m)')
    c.set_ylabel(T('y(北の辺から南へ)(m)', 'y from the north edge (m)'))
    c.set_title(T('(c) 構成 5〜8: 平面(%d × %d セル、一様な勾配の平面)' % (n5x, n5y),
                  '(c) Configurations 5–8: plan (%d × %d cells, a uniform plane)' % (n5x, n5y)))

    # (d) 構成 5 の湖のケースの縦断(fs_m1 のパッチを通る行)
    jr = (pj0 + pj1) // 2 + 1
    i_lo = 19
    xs5 = xc5[i_lo - 1:]
    zg = zz[jr - 1, i_lo - 1:].copy()
    patch = (np.arange(i_lo, n5x + 1) >= pi0) & (np.arange(i_lo, n5x + 1) <= pi1)
    zlow = np.where(patch, zg - mf.REL_D, zg)
    eta = np.where(zg < mf.LAKE_E, mf.LAKE_E, zlow)
    zmin5 = zg.min() - 2.0
    F.section(d, xs5, zlow, eta=eta, zmin=zmin5)
    px, pz = F.steps(xs5[patch], zlow[patch])
    d.fill_between(px, pz, pz + mf.REL_D, color=F.SERIES[1], alpha=0.85, lw=0, zorder=4.5)
    xg, zgs = F.steps(xs5, zg)
    d.plot(xg, zgs - 1.0, color=F.GROUND_LINE, lw=0.9, ls=(0, (4, 2)), zorder=3.7)
    F.label(d, xs5[0] - 0.2, zg[0] - 4.0, T('破線: 土層の底\n(s_d = 1 m、飽和)', 'dashed: base of the soil\n(s_d = 1 m, saturated)'),
            ha='left', va='top')
    F.label(d, 26.0, mf.LAKE_E + 0.55, T('湖の水位 %.0f m' % mf.LAKE_E, 'lake level %.0f m' % mf.LAKE_E),
            ha='left', va='bottom')
    F.note(d, n5x * mf.DX - 0.2, mf.LAKE_E + 3.9,
           T('fs_m1: 橙の 0.5 m を流動化\n(土砂 0.3 m + 水 0.2 m。流動面は湖の水位のまま)\n'
             'fs_m0: 同じ形にはじめから掘って清水を張る',
             'fs_m1: the orange 0.5 m is fluidised (solids 0.3 m + water 0.2 m;\n'
             'the flow surface stays at the lake level)\nfs_m0: the same shape dug from the start, clear water'),
           ha='right', va='top', fontsize=7.5)
    d.set_xlim(xs5[0] - 0.5, n5x * mf.DX)
    d.set_ylim(zmin5, mf.LAKE_E + 4.0)
    d.set_xlabel('x (m)')
    d.set_ylabel('z (m)')
    d.set_title(T('(d) 構成 5 の湖のケース: 縦断(行 j = %d)' % jr, '(d) Lake cases of configuration 5: section (row j = %d)' % jr))
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 構成 1・4
def ledgers(st, wet_sat0=None, shortfall=0.0):
    """Check_slide.py と同じ和(Python の逐次の和)で、固体・共動更新・水の値を返す。"""
    h, z, hg, sd, hs = (st[k].ravel().tolist() for k in ('h', 'z', 'hg', 'sd', 'hs'))
    dz = [zi - C.z0_of(idx) for idx, zi in enumerate(z)]
    solids = sum(hs) + (1.0 - C.PORO) * sum(dz)
    ident = max(abs((sdi - SD_REL) - d) for sdi, d in zip(sd, dz))
    if wet_sat0 is None:
        water = sum(h) + sum(hg) - C.PORO * 1.0 * DREL * REL.sum()
    else:
        wret = (C.PORO - C.SY0) * sum(dz)
        water = sum(h) + sum(hg) + wret - wet_sat0 * C.SY0 * SD_REL * NX * NY - shortfall
    return abs(solids), ident, abs(water)


def fmt(v):
    return '0' if v == 0.0 else '%.1e' % v


def shortfall(logname):
    try:
        for ln in open(logname, encoding='utf-8', errors='replace'):
            if C.SHORTFALL_KEY in ln:
                return float(ln.split(C.SHORTFALL_KEY)[1].split()[0])
    except OSError:
        pass
    return 0.0


def release():
    runs = [('save', None, T('構成 1(地下水計算なし)', 'config. 1 (no groundwater)'), T('1', '1')),
            ('save_wet', 1.0, T('構成 4(飽和した土層)', 'config. 4 (saturated soil)'), T('4 飽和', '4 sat.')),
            ('save_wetdry', 0.0, T('構成 4(乾いた土層)', 'config. 4 (dry soil)'), T('4 乾燥', '4 dry'))]
    states = [load_state(r[0]) for r in runs]
    s1 = states[0]
    dz1 = s1['z'] - Z0
    fig = F.plt.figure(figsize=(11.0, 6.3))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.72, 1.25], hspace=0.38, wspace=0.45)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    ext = [0, NX * DX, 0, NY * DX]

    im = a.imshow(dz1, origin='upper', extent=ext, cmap='RdBu_r', norm=TwoSlopeNorm(vmin=-1.0, vcenter=0.0, vmax=0.4),
                  interpolation='nearest')
    fig.colorbar(im, ax=a, shrink=0.85, pad=0.02, ticks=[-1.0, -0.5, 0.0, 0.2, 0.4]).set_label('z − z₀ (m)')
    plan_frame(a, T('(a) 構成 1: 10 s の地形変化', '(a) Config. 1: terrain change at 10 s'))
    ht = s1['h'] + s1['hs']
    im = b.imshow(np.where(ht > 1e-3, ht, np.nan), origin='upper', extent=ext, cmap='Blues', vmin=0.0, vmax=0.9,
                  interpolation='nearest')
    fig.colorbar(im, ax=b, shrink=0.85, pad=0.02).set_label(T('h + h_s (m)', 'h + h_s (m)'))
    plan_frame(b, T('(b) 構成 1: 10 s の流動深 h + h_s', '(b) Config. 1: flow depth h + h_s at 10 s'))

    # (c) 放出域の行の平均の地形変化
    rows = slice(J0 - 1, J1)
    for k, (st, r) in enumerate(zip(states, runs)):
        xs, vs = F.steps(X, (st['z'] - Z0)[rows].mean(axis=0))
        c.plot(xs, vs, color=F.SERIES[k], lw=1.4, label=r[2])
    xs, vs = F.steps(X, -DB[rows].mean(axis=0))
    c.plot(xs, vs, color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), label=T('流動化した深さ −D(入力)', 'fluidised depth −D (input)'))
    c.axvline(C.XB, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    F.note(c, C.XB + 0.8, 0.6, T('遷緩点', 'slope break'), ha='left', va='bottom')
    c.axhline(0.0, color=F.TEXT2, lw=0.6)
    c.set_xlim(0, 45)
    c.set_ylim(-1.1, 0.75)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('z − z₀ の平均 (m)', 'mean z − z₀ (m)'))
    c.set_title(T('(c) 10 s の地形変化(放出域の %d 行の平均)' % (J1 - J0 + 1),
                  '(c) Terrain change at 10 s (mean of the %d release rows)' % (J1 - J0 + 1)))
    c.legend(loc='lower right', fontsize=7.5, frameon=True, facecolor='white', edgecolor='none', framealpha=0.95)
    F.grid(c)

    items = []
    logs = {'save_wet': 'Screen_wet.log', 'save_wetdry': 'Screen_wetdry.log'}
    for st, r in zip(states, runs):
        sf = shortfall(logs[r[0]]) if r[0] in logs else 0.0
        sol, ident, wat = ledgers(st, r[1], sf)
        items += [(T('%s: 固体の台帳' % r[3], '%s: solid ledger' % r[3]), sol / C.TOL_SUM, fmt(sol)),
                  (T('%s: 共動更新' % r[3], '%s: co-moving update' % r[3]), ident / C.TOL_SD, fmt(ident)),
                  (T('%s: 水の台帳' % r[3], '%s: water ledger' % r[3]), wat / C.TOL_W, fmt(wat))]
        print(r[0], 'solids %.3e ident %.3e water %.3e shortfall %.4e' % (sol, ident, wat, sf))
    judge_panel(d, items, T('(d) 判定の値(構成 1・4)', '(d) Judged values (configurations 1 and 4)'), xmin=1e-7)
    F.save(fig, 'release.webp')


# ---------------------------------------------------------------- 構成 2・3
def fslide():
    fs = np.loadtxt('result/Fs9999.txt')
    d9 = np.loadtxt('result/D9999.txt')
    dt9 = np.loadtxt('result/Dt9999.txt') * 60.0            # 分 → 秒
    s2 = load_state('save_fs')
    fs3 = np.loadtxt('result_fs2/Fs9999.txt')
    fig = F.plt.figure(figsize=(11.0, 6.3))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.72, 1.25], hspace=0.38, wspace=0.45)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    ext = [0, NX * DX, 0, NY * DX]

    cmap = F.plt.get_cmap('RdYlBu').copy()
    cmap.set_bad(F.GRID)
    im = a.imshow(np.ma.masked_less(fs, 0.0), origin='upper', extent=ext, cmap=cmap,
                  norm=TwoSlopeNorm(vmin=0.4, vcenter=1.0, vmax=2.0), interpolation='nearest')
    cb = fig.colorbar(im, ax=a, shrink=0.85, pad=0.02, extend='max')
    cb.set_label('Fs9999')
    plan_frame(a, T('(a) 構成 2: 期間最小の安全率 Fs9999', '(a) Config. 2: minimum Fs (Fs9999)'))
    a.patches[-1].remove()                                   # 構成 2 には放出域がない

    cmap = F.plt.get_cmap('YlOrBr').copy()
    cmap.set_under(F.WALL)
    im = b.imshow(s2['sd'], origin='upper', extent=ext, cmap=cmap, vmin=1e-6, vmax=0.8, interpolation='nearest')
    cb = fig.colorbar(im, ax=b, shrink=0.85, pad=0.02, extend='min')
    cb.set_label('s_d (m)')
    plan_frame(b, T('(b) 構成 2: 400 s の土層厚 s_d', '(b) Config. 2: soil depth s_d at 400 s'))
    b.patches[-1].remove()

    xs, vs = F.steps(X, s2['sd'].mean(axis=0))
    c.plot(xs, vs, color=F.SERIES[0], lw=1.4, label=T('400 s の土層厚 s_d', 's_d at 400 s'))
    xs, vs = F.steps(X, d9.mean(axis=0))
    c.plot(xs, vs, color=F.SERIES[1], lw=1.4, label=T('最大流動深 D9999', 'maximum flow depth D9999'))
    c.axhline(SD_FS, color=F.TEXT2, lw=0.8, ls=(0, (1, 1.5)))
    F.note(c, T(46.0, 59.4), SD_FS + 0.02, T('はじめの土層厚 %.1f m' % SD_FS, 'initial soil depth %.1f m' % SD_FS),
           ha=T('left', 'right'), va='bottom')
    c.axvline(C.XB, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
    F.note(c, C.XB + 0.8, 0.24, T('遷緩点', 'slope break'), ha='left', va='bottom')
    c.set_xlim(0, NX * DX)
    c.set_ylim(0, 0.95)
    c.set_xlabel('x (m)')
    c.set_ylabel(T('全行の平均 (m)', 'mean over all rows (m)'))
    c.set_title(T('(c) 構成 2: 土層厚と最大流動深(全 %d 行の平均)' % NY, '(c) Config. 2: s_d and D9999 (mean of %d rows)' % NY))
    c.legend(loc='upper left', fontsize=7.5)
    F.grid(c)

    # (d) 構成 2・3 の斜面の安全率の時間変化(式)
    tt = np.linspace(0.0, TT_FS, 401)
    d.plot(tt, fs_rain(tt), color=F.THEORY, lw=1.2, label=T('式(斜面 tanθ = %.1f、降雨がすべて浸透)' % C.ST,
                                                           'formula (slope tanθ = %.1f, all rain infiltrates)' % C.ST))
    t1 = (1.0 - C.ST / math.tan(math.radians(PHI_FS))) * GAM_FS * SD_FS / GW * SY_FS / (RAIN / 3.6e6)
    slope3 = fs3[:, :int(C.XB / DX) - 1]
    f3 = np.median(slope3[slope3 >= 0])
    d.plot([TT_FS], [f3], marker='o', ms=7, color=F.SERIES[0], mec='white', mew=0.8, ls='none',
           label=T('構成 3 の Fs9999(斜面、%.4f)' % f3, 'Fs9999 of config. 3 (slope, %.4f)' % f3), zorder=5)
    t2 = np.median(dt9[:, :int(C.XB / DX) - 1])
    d.axvline(t2, color=F.SERIES[1], lw=1.4, label=T('構成 2 の最大流動深の時刻 Dt9999(斜面、%.0f s)' % t2,
                                                   'time of maximum flow depth Dt9999 of config. 2 (slope, %.0f s)' % t2))
    d.axhline(1.0, color=F.TEXT2, lw=0.8)
    d.plot([t1], [1.0], marker='|', ms=12, mew=1.2, color=F.THEORY, ls='none')
    F.note(d, t1 + 5, 1.006, T('Fs = 1(式で %.1f s)' % t1, 'Fs = 1 (formula: %.1f s)' % t1), ha='left', va='bottom',
           fontsize=7.5)
    d.set_xlim(0, TT_FS + 15)
    d.set_ylim(0.88, 1.22)
    d.set_xlabel('t (s)')
    d.set_ylabel(T('安全率 Fs', 'safety factor Fs'))
    d.set_title(T('(d) 構成 2・3: 斜面の安全率の時間変化', '(d) Configs 2, 3: safety factor of the slope over time'))
    d.legend(loc='lower left', fontsize=7.5)
    F.grid(d)
    print('fslide: Fs9999 min %.4f, n<1 %d, bare %d, D9999 max %.4f, cfg3 median %.5f, formula(400) %.5f, t1 %.1f, Dt %.1f'
          % (fs[fs >= 0].min(), ((fs >= 0) & (fs < 1)).sum(), (s2['sd'][:, :int(C.XB)] <= 1e-12).sum(), d9.max(), f3,
             float(fs_rain(TT_FS)), t1, t2))
    F.save(fig, 'fslide.webp')


# ---------------------------------------------------------------- 構成 5〜8
def fs_case(case):
    """内部のセルの安全率(出力)と式の値、湖・陸・汀線の区別を返す(Check_slide_fs.check_fs と同じ規則)。"""
    c = mf.CASES[case]
    fs = CF.read_fs(case)
    out = {}
    for i, j in CF.interior():
        wet = [mf.h_of(c, a, b) > 0.0 for a, b in CF.nbrs(i, j)]
        kind = 'lake' if all(wet) else ('land' if not any(wet) else 'shore')
        fe = None
        if kind != 'shore':
            jh = CF.head_grad(c, kind) if c['seep'] == 1 else None
            fe = CF.fs_formula(c, i, j, jh)
        out[(i, j)] = (CF.at(fs, i, j), fe, kind)
    return out


def selectors():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05], hspace=0.42, wspace=0.42)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    jrow = 15
    ii = np.arange(2, mf.NX)
    xx = (ii - 0.5) * mf.DX
    res = {k: fs_case(k) for k in ('fs_u0', 'fs_u1', 'fs_g0', 'fs_g1', 'fs_l0', 'fs_l1', 'fs_lq1', 'fs_le1', 'fs_d2')}

    def row(case, which):
        return np.array([res[case][(i, jrow)][which] if res[case][(i, jrow)][which] is not None else np.nan
                         for i in ii], float)

    # (a) 陸のケース
    mk = {'fs_u0': ('o', 'none'), 'fs_u1': ('+', None), 'fs_g0': ('o', 'none'), 'fs_g1': ('+', None)}
    lab = {'fs_u0': T('u0(一様な土層、従来の式)', 'u0 (uniform soil, classic)'),
           'fs_u1': T('u1(同、f_slide_seep = 1)', 'u1 (same, f_slide_seep = 1)'),
           'fs_g0': T('g0(下流へ厚くなる土層、従来の式)', 'g0 (soil thickening downslope, classic)'),
           'fs_g1': T('g1(同、f_slide_seep = 1)', 'g1 (same, f_slide_seep = 1)')}
    for k, case in enumerate(('fs_u0', 'fs_u1', 'fs_g0', 'fs_g1')):
        a.plot(xx, row(case, 1), color=F.THEORY, lw=0.9, ls='-' if k % 2 == 0 else (0, (3, 2)), zorder=2)
        m, fc = mk[case]
        a.plot(xx, row(case, 0), ls='none', marker=m, ms=4.5, mew=1.0, color=F.SERIES[k],
               mfc=fc if fc else F.SERIES[k], label=lab[case], zorder=3)
    a.plot([], [], color=F.THEORY, lw=0.9, label=T('式の値(実線 0、破線 1)', 'formula (solid: 0, dashed: 1)'))
    a.set_xlim(0, mf.NX * mf.DX)
    a.set_ylim(0.6, 1.4)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('安全率 Fs0001', 'safety factor Fs0001'))
    a.set_title(T('(a) 構成 5 の陸のケース(行 j = %d)' % jrow, '(a) Land cases of configuration 5 (row j = %d)' % jrow))
    a.legend(loc='upper left', fontsize=7.2, ncol=1)
    F.grid(a)

    # (b) 湖のケース
    kinds = np.array([res['fs_l1'][(i, jrow)][2] for i in ii])
    for i0 in ii[kinds == 'shore']:
        F.rect(b, (i0 - 1) * mf.DX, 0.4, mf.DX, 1.0, F.WINDOW, zorder=0)
    labl = {'fs_l0': T('l0(従来の式)', 'l0 (classic)'), 'fs_l1': T('l1(f_slide_seep = 1)', 'l1 (f_slide_seep = 1)'),
            'fs_lq1': T('lq1(つながり κ = 0.75)', 'lq1 (connection κ = 0.75)'),
            'fs_le1': T('le1(κ = 0.999。l1 に重なる)', 'le1 (κ = 0.999; overlaps l1)')}
    for k, case in enumerate(('fs_l0', 'fs_l1', 'fs_lq1', 'fs_le1')):
        b.plot(xx, row(case, 1), color=F.THEORY, lw=0.9, ls=(0, (3, 2)), zorder=2)
        b.plot(xx, row(case, 0), ls='none', marker='o', ms=4.0, color=F.SERIES[k], mec='white', mew=0.4,
               label=labl[case], zorder=3 + k * 0.1)
    b.plot([], [], color=F.THEORY, lw=0.9, ls=(0, (3, 2)), label=T('式の値', 'formula'))
    b.plot([], [], color=F.WINDOW, lw=6, label=T('汀線のセル(判定しない)', 'shoreline cells (not judged)'))
    xs_shore = (ii[kinds == 'shore'].min() - 1) * mf.DX
    F.note(b, xs_shore - 0.8, 0.43, T('陸', 'land'), ha='right', va='bottom')
    F.note(b, xs_shore + 2.8, 0.43, T('湖の下', 'under the lake'), ha='left', va='bottom')
    b.set_xlim(0, mf.NX * mf.DX)
    b.set_ylim(0.4, 1.4)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('安全率 Fs0001', 'safety factor Fs0001'))
    b.set_title(T('(b) 構成 5 の湖のケース(行 j = %d)' % jrow, '(b) Lake cases of configuration 5 (row j = %d)' % jrow))
    b.legend(loc='upper left', fontsize=7.2)
    F.grid(b)

    # (c) 式との相対差
    items = []
    for case in ('fs_u0', 'fs_u1', 'fs_g0', 'fs_g1', 'fs_l0', 'fs_l1', 'fs_lq1', 'fs_le1', 'fs_d2'):
        for kind in ('land', 'lake'):
            v = [abs(f / e - 1.0) for f, e, k in res[case].values() if k == kind]
            if not v:
                continue
            nm = case[3:] + ('' if not mf.CASES[case]['lake'] else T(' 陸' if kind == 'land' else ' 湖',
                                                                     ' land' if kind == 'land' else ' lake'))
            items.append((nm, max(v)))
    for c1, c0 in (('fs_u1', 'fs_u0'), ('fs_m1', 'fs_m0')):
        f1, f0 = CF.read_fs(c1), CF.read_fs(c0)
        v = [abs(CF.at(f1, i, j) / CF.at(f0, i, j) - 1.0) for i, j in CF.interior()
             if CF.at(f1, i, j) >= 0 and CF.at(f0, i, j) >= 0]
        items.append(('%s / %s' % (c1[3:], c0[3:]), max(v)))
    yy = np.arange(len(items))[::-1].astype(float)
    xmin = 1e-11
    tol_txt = ('%.0e' % CF.TOL_FS).replace('e-0', 'e-')
    F.band(c, xmin, CF.TOL_FS, axis='x')
    F.note(c, CF.TOL_FS * 0.7, yy[-1], T('灰色: 許容の範囲\n(相対 %s 以下)' % tol_txt, 'grey: accepted\n(relative ≤ %s)' % tol_txt),
           ha='right', va='center', fontsize=7.2)
    for y0, (nm, v) in zip(yy, items):
        shown = max(v, xmin * 1.6)
        c.plot([shown], [y0], marker='o' if v >= xmin * 1.6 else '<', ms=6, color=F.SERIES[0], mec='white', mew=0.7,
               ls='none', zorder=4)
        F.note(c, shown * 1.8, y0, '%.1e' % v if v > 0 else '0', ha='left', va='center', fontsize=7)
    c.axvline(CF.TOL_FS, color=F.TEXT2, lw=0.8)
    c.set_xscale('log')
    c.set_xlim(xmin, 1e-4)
    c.set_yticks(yy)
    c.set_yticklabels([it[0] for it in items], fontsize=7.5)
    c.set_ylim(-0.7, len(items) - 0.3)
    c.set_xlabel(T('max |Fs / 式 − 1|(下の 2 つは 2 つのケースの比)', 'max |Fs / formula − 1| (bottom two: ratio of two cases)'))
    c.set_title(T('(c) 構成 5・6: 安全率の出力と式の値の相対差', '(c) Configs 5, 6: relative difference from the formula'))
    F.grid(c, axis='x')

    # (d) 構成 6〜8: 内部の土層厚と判定の範囲
    def interior_sd(case, m):
        st = CF.read_state(case)
        v = [CF.at(st['sd'], i, j) for i, j in CF.interior(m)]
        return min(v), max(v)

    def film_band(case, times):
        cc = mf.CASES[case]
        return (cc['sd'] - (times + 0.5) * cc['dmax'] - 0.5 * cc['film'],
                cc['sd'] - (times - 0.5) * cc['dmax'] - 0.5 * cc['film'])

    n1, n0 = mf.CASES['fs_n1'], mf.CASES['fs_n0']
    rows_d = [('6: d1', 'fs_d1', 1, (mf.CASES['fs_d1']['sd'] - mf.CASES['fs_d1']['dmax'],) * 2),
              ('7: w1', 'fs_w1', 1, (mf.CASES['fs_w1']['sd'],) * 2),
              ('7: w0', 'fs_w0', 1, (0.0, 0.0)),
              ('7: w2', 'fs_w2', 1, (0.0, 0.0)),
              ('8: n1', 'fs_n1', 2, (n1['sd'] - 1.2 * n1['dmax'], 2.3)),
              ('8: n0', 'fs_n0', 2, (-0.1, n0['sd'] - 1.6 * n0['dmax'])),
              ('8: f1', 'fs_f1', 2, film_band('fs_f1', 1)),
              ('8: f0', 'fs_f0', 2, film_band('fs_f0', 2)),
              ('8: k1', 'fs_k1', 2, film_band('fs_k1', 0)),
              ('8: k0', 'fs_k0', 2, film_band('fs_k0', 2))]
    yy = np.arange(len(rows_d))[::-1].astype(float)
    for y0, (nm, case, m, (lo, hi)) in zip(yy, rows_d):
        if hi > lo:
            F.rect(d, lo, y0 - 0.3, hi - lo, 0.6, F.BAND, zorder=0.5)
        else:
            d.plot([lo, lo], [y0 - 0.32, y0 + 0.32], color=F.THEORY, lw=1.2, zorder=2)
        mn, mx = interior_sd(case, m)
        d.plot([mn, mx], [y0, y0], color=F.SERIES[0], lw=2.0, zorder=3)
        d.plot([mn, mx], [y0, y0], marker='o', ms=5.5, color=F.SERIES[0], mec='white', mew=0.7, ls='none', zorder=4)
        d.plot([mf.CASES[case]['sd']], [y0], marker='|', ms=9, mew=1.2, color=F.TEXT2, ls='none', zorder=3)
    d.plot([], [], marker='o', ms=5.5, color=F.SERIES[0], ls='none', label=T('計算(内部のセルの最小〜最大)', 'computed (interior min–max)'))
    d.plot([], [], color=F.BAND, lw=6, label=T('判定の範囲', 'accepted range'))
    d.plot([], [], color=F.THEORY, lw=1.2, label=T('厳密な値', 'exact value'))
    d.plot([], [], marker='|', ms=9, mew=1.2, color=F.TEXT2, ls='none', label=T('はじめの土層厚', 'initial soil depth'))
    for y0 in (yy[0] - 0.5, yy[3] - 0.5):
        d.axhline(y0, color=F.TEXT2, lw=0.6)
    d.set_xlim(-0.1, 2.3)
    d.set_yticks(yy)
    d.set_yticklabels([r[0] for r in rows_d], fontsize=8)
    d.set_ylim(-0.7, len(rows_d) - 0.3)
    d.set_xlabel(T('内部のセルの土層厚 s_d (m)', 'soil depth s_d of interior cells (m)'))
    d.set_title(T('(d) 構成 6〜8: 判定・流動化のあとの土層厚', '(d) Configs 6–8: soil depth after the updates'))
    d.legend(loc='upper center', fontsize=7.2, bbox_to_anchor=(0.5, -0.16), ncol=2)
    F.grid(d, axis='x')
    for nm, v in items:
        print('selectors: %-12s %.2e' % (nm, v))
    F.save(fig, 'selectors.webp')


if __name__ == '__main__':
    setup()
    release()
    fslide()
    selectors()
