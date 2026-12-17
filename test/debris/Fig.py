#!/usr/bin/env python3
"""test/debris の図: 土石流の侵食・堆積の保存則と活性、斜面等流の平衡濃度、不飽和床の侵食速度。

  python3 Fig.py        → figs/setup.webp(配置)・figs/profile.webp(構成 1〜4・8 の縦断)・
                          figs/map.webp(構成 1 の分布)・figs/ledger.webp(構成 1〜6・8 の判定の値)・
                          figs/eq.webp(構成 7・10・11 の平衡濃度)・figs/rate.webp(構成 9 の侵食速度)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力の定数(Check_debris.py・make_fluv.py・make_eq.py・make_tk.py・sd_gw.txt・param*.txt)から描く。
結果図は ./Run.sh の最終状態(save*/state.dat)と、構成 8 の画面出力 Screen_gw3.log(保持水の不足)を読み、
Check_debris.py・Check_debris_eq.py・Check_debris_tk.py と同じ定数・セルの範囲・式で判定の値を計算し直す
(和も同じ順に取る)。result/ は構成 1〜6・8 が同じ名前で書き重ねるので読まない。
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
import make_eq as me  # noqa: E402
import make_tk as mt  # noqa: E402
import Check_debris_eq as CE  # noqa: E402
import Check_debris_tk as CT  # noqa: E402
from matplotlib.colors import TwoSlopeNorm  # noqa: E402


def load_consts(fn):
    """スクリプトの上位の定数(大文字の名前への代入)と関数だけを取り込む(本体は実行しない)。"""
    path = os.path.join(HERE, fn)
    tree = ast.parse(open(path, encoding='utf-8').read(), path)
    ns = {'__name__': os.path.splitext(fn)[0], '__file__': path}
    for node in tree.body:
        keep = isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef))
        if isinstance(node, ast.Assign):
            keep = all(isinstance(t, ast.Name) and t.id.isupper() or
                       isinstance(t, ast.Tuple) and all(isinstance(e, ast.Name) and e.id.isupper() for e in t.elts)
                       for t in node.targets)
        if keep:
            exec(compile(ast.Module(body=[node], type_ignores=[]), path, 'exec'), ns)
    return SimpleNamespace(**ns)


def nml(fn, key):
    """param ファイルから数値の設定を 1 つ読む(最初に現れた行)。"""
    for line in open(fn, encoding='utf-8'):
        m = re.match(r'\s*%s\s*=\s*([-+0-9.eE]+)' % re.escape(key), line)
        if m:
            return float(m.group(1))
    raise KeyError(key)


C = load_consts('Check_debris.py')     # 構成 1〜6・8 の検定の定数(NX, NY, ST, XB, 許容など)
FL = load_consts('make_fluv.py')       # 構成 5 の転置した斜面
NX, NY, DX = C.NX, C.NY, C.DX
X = (np.arange(NX) + 0.5) * DX
Z0 = np.where(X < C.XB, C.ST * (C.XB - X), 0.0)
I_UP = int(C.XB)                       # Check_debris.py の upslope: 列 i < 30 が斜面、30 以降が下流
SDGW = np.loadtxt('sd_gw.txt')         # 構成 6・8 の可動層
RAIN_MMH = float(re.search(r'prval\(1:2,1\)\s*=\s*[-+0-9.eE]+\s*,\s*([-+0-9.eE]+)',
                           open('param.txt', encoding='utf-8').read()).group(1))
SY0 = C.SY0
NAMES = ('h', 'z', 'hrs', 'hg', 'sd', 'hs')

# 構成 1〜6・8: (保存の場所, 番号, 検定のモード, 計算時間)
CFG = [('save', 1, 'tk'), ('save_eg', 2, 'eg'), ('save_tk', 3, 'eg'), ('save_tkwet', 4, 'wet'),
       ('save_fluv', 5, 'fluv'), ('save_gw', 6, 'gw'), ('save_gw3', 8, 'gw3')]
PARAM = {1: 'param.txt', 2: 'param_eg.txt', 3: 'param_tk.txt', 4: 'param_tkwet.txt', 5: 'param_fluv.txt',
         6: 'param_gw.txt', 8: 'param_gw3.txt'}


def load_state(sdir, nx=NX, ny=NY):
    with open(os.path.join(sdir, 'state.dat'), 'rb') as f:
        return {k: np.array(C.read_rle_array(f, nx * ny)).reshape(ny, nx) for k in NAMES}


def walls(ax, x0, x1, y0, y1, lw=2.4):
    for xx, yy in (((x0, x1), (y0, y0)), ((x1, x1), (y0, y1)), ((x1, x0), (y1, y1)), ((x0, x0), (y1, y0))):
        ax.plot(xx, yy, color=F.WALL, lw=lw, zorder=6, solid_capstyle='butt')


def cinf1(t, tanphi=CE.TANPHI):
    """f_dbed = 1 の平衡濃度(Check_debris_eq.py の cinf)。"""
    return CE.cinf(t, tanphi)[0]


TANPHI30 = math.tan(math.radians(30.0))     # 構成 11 の φ


def cinf_fixed(t, tanphi):
    """比べるための式: 石礫型と未成熟の境を勾配 0.138 に固定した f_dbed = 1 の平衡濃度(図 5 (a) の灰色の一点鎖線)。"""
    if t <= 0.03:
        return 0.0
    if t >= tanphi:
        return 0.9 * CE.CSTAR
    cd = t / (CE.SGRAV * (tanphi - t))
    return min(cd if t > 0.138 else 6.7 * cd * cd, 0.9 * CE.CSTAR)


# ---------------------------------------------------------------- 判定の値(Check_debris.py と同じ順の和)
def judge(sdir, cfg, mode):
    """Check_debris.py の (1)〜(6) の値を、同じ定数・領域・和の順で返す。"""
    if mode == 'fluv':
        nx, ny = FL.NX, FL.NY
        st = load_state(sdir, nx, ny)
        idx = np.arange(nx * ny)
        y = (idx // nx + 1 - 0.5) * DX
        z0 = np.where(y < FL.YB, FL.ST * (FL.YB - y), 0.0)
        up = y < FL.YB
        flat_only = up.copy()                       # fluv の下流はもともと平坦部(行 41 以降)だけ
        sd0 = np.full(nx * ny, 0.002)
    else:
        nx, ny = NX, NY
        st = load_state(sdir)
        idx = np.arange(nx * ny)
        i = idx % nx + 1
        z0 = np.where((i - 0.5) * DX < C.XB, C.ST * (C.XB - (i - 0.5) * DX), 0.0)
        up = i < I_UP
        flat_only = i <= I_UP                       # 平坦部(列 31 以降)だけの値を見るときの除外
        sd0 = np.where(i <= C.I_SLOPE, C.SD0, 0.0) if mode in ('gw', 'gw3') else np.full(nx * ny, C.SD0)
    h, z, hg, sd, hs = (st[k].ravel() for k in ('h', 'z', 'hg', 'sd', 'hs'))
    dz = z - z0
    dzl = dz.tolist()
    r = {'cfg': cfg, 'mode': mode, 'st': st}
    r['solids'] = sum(hs.tolist()) + (1.0 - C.PORO) * sum(dzl)
    r['ident'] = float(np.max(np.abs((sd - sd0) - dz)))
    r['ero'] = float(dz[up].min())
    r['dep'] = float(dz[~up].max())
    r['arr'] = float(hs[~up].max())
    r['dep_flat'] = float(dz[~flat_only].max())
    r['arr_flat'] = float(hs[~flat_only].max())
    r['sum_h'] = sum(h.tolist())
    if mode in ('eg', 'wet'):
        r['act'], r['act_flat'], r['act_lim'] = r['arr'], r['arr_flat'], 1.0e-4
    else:
        r['act'], r['act_flat'] = r['dep'], r['dep_flat']
        r['act_lim'] = C.MIN_DEP_FLUV if mode == 'fluv' else C.MIN_DEP
    if mode == 'wet':
        r['water'] = sum(h.tolist()) - C.RAIN + C.PORO * C.SATBED * sum(dzl)
    if mode in ('gw', 'gw3'):
        flat = np.arange(nx * ny) % nx + 1 > C.I_SLOPE
        if mode == 'gw':
            r['water'] = sum(h.tolist()) + sum(hg.tolist()) - C.RAIN_GW
        else:
            short = None
            for ln in open('Screen_gw3.log', encoding='utf-8', errors='replace'):
                if C.SHORTFALL_KEY in ln:
                    short = float(ln.split(C.SHORTFALL_KEY)[1].split()[0])
            wret = (C.PORO - C.SY0) * sum(dzl)
            hg0 = C.GW_SAT0 * C.SY0 * sum(sd0.tolist())
            r['water'] = sum(h.tolist()) + sum(hg.tolist()) + wret - C.RAIN_GW - hg0 - short
            r['wret'], r['hg0'], r['short'] = wret, hg0, short
        r['pres'] = float(np.max(np.abs(hg[flat] - C.SY0 * sd[flat])))
        r['hgf'] = sum(hg[flat].tolist())
    return r


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.08], width_ratios=[1.25, 1.0], hspace=0.42, wspace=0.22)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])
    L = NX * DX

    # (a) 構成 1〜4・6・8 の縦断
    zmin = -C.SD0 - 1.5
    xa, za = F.steps(X, Z0)
    a.fill_between(xa, zmin, za, color=F.GROUND, lw=0, zorder=1)
    a.plot(xa, za, color=F.GROUND_LINE, lw=0.9, zorder=3)
    a.plot(xa, za - C.SD0, color=F.GROUND_LINE, lw=0.9, ls=(0, (4, 2)), zorder=3.7,
           label=T('可動層の底(構成 1〜4、s_d = %.0f m)' % C.SD0, 'base of the mobile layer (configs 1–4, s_d = %.0f m)' % C.SD0))
    xg, sg = F.steps(X, SDGW[0])
    a.plot(xg, za - sg, color=F.SERIES[1], lw=1.1, ls=(0, (1.2, 1.4)), zorder=3.8,
           label=T('同(構成 6・8。平坦部は 0 = sd_gw.txt)', 'same (configs 6, 8; 0 on the flat = sd_gw.txt)'))
    a.plot([0, 0], [zmin, C.ST * C.XB + 2.0], color=F.WALL, lw=2.4, zorder=6)
    a.plot([L, L], [zmin, 2.0], color=F.WALL, lw=2.4, zorder=6)
    a.plot([C.XB, C.XB], [zmin, 8.5], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=5)
    F.label(a, C.XB + 0.6, 9.3, T('遷緩点 x = %.0f m' % C.XB, 'slope break x = %.0f m' % C.XB), ha='left', va='center')
    for xr in (6.0, 14.0, 37.0, 45.0, 53.0):
        ztop = np.interp(xr, X, Z0)
        F.arrow(a, (xr, ztop + 3.4), (xr, ztop + 0.4), color=F.WATER_LINE, lw=1.0)
    F.label(a, 45.0, 4.6, T('降雨 %.0f mm/h(全域)' % RAIN_MMH, 'rain %.0f mm/h (whole domain)' % RAIN_MMH),
            ha='center', va='center')
    F.label(a, 13.0, 1.2, T('斜面 tanθ = %.1f' % C.ST, 'slope tanθ = %.1f' % C.ST), ha='center', va='center')
    F.label(a, 45.0, -1.2, T('平坦(z = 0)', 'flat (z = 0)'), ha='center', va='center')
    a.legend(loc='upper right', fontsize=7.2, frameon=True, facecolor='white', edgecolor='none', framealpha=0.9)
    a.set_xlim(-2, L + 2)
    a.set_ylim(zmin, 17.5)
    a.set_xlabel('x (m)')
    a.set_ylabel('z (m)')
    a.set_title(T('(a) 構成 1〜4・6・8: 縦断(%d × %d セル、Δx = %.0f m、4 辺とも壁)' % (NX, NY, DX),
                  '(a) Configs 1–4, 6, 8: long section (%d × %d cells of %.0f m, walls)' % (NX, NY, DX)))

    # (b) 遷緩点の付近のセル(判定の領域の境)
    i0, i1 = 23, 35
    xs = X[i0:i1]
    zs = Z0[i0:i1]
    F.section(b, xs, zs, zmin=-1.75)
    for i in (28, 29, 30, 31):
        xc = X[i - 1]
        zc = Z0[i - 1]
        tl = (Z0[i - 1] - Z0[i]) / DX
        F.note(b, xc, zc + 0.12, T('列 %d' % i, 'col %d' % i), ha='center', va='bottom', fontsize=7.5, zorder=6)
        F.note(b, xc, -0.12, '%.1f' % tl, ha='center', va='top', fontsize=7.5, color=F.TEXT, zorder=6)
        F.note(b, xc, -0.5, '%.2f' % cinf1(tl), ha='center', va='top', fontsize=7.5, color=F.TEXT, zorder=6)
    F.note(b, X[i0] - 0.4, -0.12, T('最急勾配 tanθ', 'steepest tanθ'), ha='left', va='top', fontsize=7, zorder=6)
    F.note(b, X[i0] - 0.4, -0.5, T('C∞(f_dbed = 1)', 'C∞ (f_dbed = 1)'), ha='left', va='top', fontsize=7, zorder=6)
    b.plot([C.XB, C.XB], [-0.1, 2.4], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=5)
    F.label(b, C.XB + 0.15, 2.2, T('遷緩点', 'slope break'), ha='left', va='center')
    ybar = (-1.05, -1.33, -1.61)
    bars = [(X[0] - 0.5, I_UP - 1, T('斜面: 列 1〜29 → (3) 侵食', 'slope: cols 1–29 → (3) erosion')),
            (I_UP - 1, L, T('列 30〜60 → (3) 堆積・到達', 'cols 30–60 → (3) deposit / arrival')),
            (C.XB, L, T('平坦部: 列 31〜60 → (5)', 'flat: cols 31–60 → (5)'))]
    for yb, (x0, x1, txt) in zip(ybar, bars):
        lo, hi = max(x0, X[i0] - 0.5), min(x1, X[i1 - 1] + 0.5)
        F.rect(b, lo, yb - 0.1, hi - lo, 0.2, F.WINDOW, ec=F.TEXT2, lw=0.6, zorder=4)
        F.note(b, lo + 0.1 if x0 > X[i0] else hi - 0.1, yb, txt, ha='left' if x0 > X[i0] else 'right',
               va='center', fontsize=7, color=F.TEXT, zorder=6)
    b.set_xlim(X[i0] - 0.5, X[i1 - 1] + 0.5)
    b.set_ylim(-1.75, 2.5)
    b.set_xlabel('x (m)')
    b.set_ylabel('z (m)')
    b.set_title(T('(b) 遷緩点の付近: 判定 (3)・(5) の領域', '(b) Near the slope break: regions of checks (3), (5)'))

    # (c) 構成 5: 転置した斜面(平面。北が上)
    n5x, n5y = FL.NX, FL.NY
    F.rect(c, 0, 0, n5x * DX, FL.YB, F.GROUND, zorder=0)
    F.rect(c, 0, FL.YB, n5x * DX, n5y * DX - FL.YB, F.HIGH, zorder=0, alpha=0.45)
    walls(c, 0, n5x * DX, 0, n5y * DX)
    c.plot([0, n5x * DX], [FL.YB, FL.YB], color=F.TEXT2, lw=0.8, ls=(0, (4, 2)), zorder=3)
    for xa5 in (4.0, 10.0, 16.0):
        F.arrow(c, (xa5, 12.0), (xa5, 30.0), color=F.FLOW, lw=1.3)
    F.label(c, n5x * DX / 2, 6.0, T('tanθ = %.1f\n(南へ下る)\n可動層 2 mm' % FL.ST,
                                    'tanθ = %.1f\n(down to the\nsouth); mobile\nlayer 2 mm' % FL.ST),
            ha='center', va='center', fontsize=7.2)
    F.label(c, n5x * DX / 2, 50.0, T('平坦(z = 0)', 'flat (z = 0)'), ha='center', va='center')
    F.note(c, n5x * DX + 1.5, 10.0,
           T('流れは j 方向(南)に進み、\nMPI の帯(j 方向の\n分割)の界面を横切る',
             'the flow runs in the j\ndirection (south), across\nthe MPI band interfaces\n(split in j)'),
           ha='left', va='top', fontsize=7.2, color=F.TEXT)
    F.note(c, n5x * DX + 1.5, FL.YB / 2 + 10, T('行 1〜40\n→ (3) 侵食', 'rows 1–40\n→ (3) erosion'), ha='left', va='center',
           fontsize=7.2)
    F.note(c, n5x * DX + 1.5, (FL.YB + n5y * DX) / 2, T('行 41〜60\n→ (3) 堆積', 'rows 41–60\n→ (3) deposit'),
           ha='left', va='center', fontsize=7.2)
    c.set_xlim(-1, n5x * DX + 19)
    c.set_ylim(n5y * DX + 1, -1)
    c.set_aspect('equal')
    c.set_xlabel('x (m)')
    c.set_ylabel(T('y(北の辺から)(m)', 'y from the north edge (m)'))
    c.set_title(T('(c) 構成 5: 転置した斜面(%d × %d セル、壁)' % (n5x, n5y),
                  '(c) Config 5: transposed slope (%d × %d cells, walls)' % (n5x, n5y)))

    # (d) 構成 7・9〜11: 6 本の水路(平面の模式。縦横の縮尺は異なる)
    ny7 = me.NY
    F.rect(d, CE.J1 - 1, 0.5, CE.J2 - CE.J1 + 1, me.NX, F.WINDOW, zorder=0)
    F.rect(d, CE.J2, 0.5, ny7 - CE.J2, me.NX, F.WINDOW, zorder=0, alpha=0.45)
    for k, t in enumerate(me.TAN, 1):
        i = 2 * k
        F.rect(d, 0, i - 0.5, ny7, 1.0, F.WATER, ec=F.WATER_LINE, lw=0.6, zorder=2)
        F.arrow(d, (-26, i), (-2, i), color=F.FLOW, lw=1.1)
        F.arrow(d, (ny7 + 2, i), (ny7 + 24, i), color=F.FLOW, lw=1.1)
        rn = {'cap': T('上限', 'cap'), 'stony': T('石礫型', 'stony'), 'immature': T('未成熟', 'immature'),
              'bedload': T('C∞ = 0', 'C∞ = 0')}
        F.label(d, 6, i, T('構成 7・9・10: %.2f(%s)  構成 11: %.2f(%s)',
                            'configs 7, 9, 10: %.2f (%s)  config 11: %.2f (%s)')
                % (t, rn[CE.REGIME[k - 1]], me.TAN30[k - 1], rn[CE.REGIME30[k - 1]]), ha='left', va='center',
                fontsize=T(7, 6.4))
    for i in range(1, me.NX + 1, 2):
        F.rect(d, 0, i - 0.5, ny7, 1.0, F.HIGH, zorder=1, alpha=0.6)
    F.label(d, (CE.J1 + CE.J2) / 2, me.NX, T('判定 %d〜%d m' % (CE.J1, CE.J2), 'checked %d–%d m' % (CE.J1, CE.J2)),
            ha='center', va='center', fontsize=7.2)
    F.label(d, (CE.J2 + ny7) / 2, me.NX, T('出口側', 'outlet side'), ha='center', va='center', fontsize=7.2)
    F.label(d, -14, 1, T('流入', 'inflow'), ha='center', va='center', fontsize=7.2)
    F.label(d, ny7 + 14, 1, T('自由流出', 'free\noutflow'), ha='center', va='center', fontsize=7.2)
    d.set_xlim(-30, ny7 + 30)
    d.set_ylim(me.NX + 0.5, 0.5)
    d.set_yticks(range(1, me.NX + 1))
    d.tick_params(axis='y', labelsize=6.5)
    d.set_xlabel(T('北の辺からの距離 y (m)', 'distance from the north edge y (m)'))
    d.set_ylabel(T('列 i', 'column i'))
    d.set_title(T('(d) 構成 7・9〜11: 幅 1 セルの水路 6 本(長さ %d m。構成 11 は φ = 30°)' % ny7,
                  '(d) Configs 7, 9–11: six channels 1 cell wide (%d m long; config 11 with φ = 30°)' % ny7))
    F.note(d, 0.0, -0.2,
           T('灰色の列は両隣の水路より %.0f m 高い乾いた地盤(縦横の縮尺は異なる)' % me.BANK,
             'grey columns: dry ground %.0f m above the neighbouring channels (axes not to scale)' % me.BANK),
           transform=d.transAxes, ha='left', va='top', fontsize=7.2)
    F.save(fig, 'setup.webp')


# ---------------------------------------------------------------- 構成 1〜4・8 の縦断
LAB = {1: T('1: 高橋型の緩和 + クーロン・マニング(30 s)', '1: Takahashi-type relaxation + Coulomb–Manning (30 s)'),
       2: T('2: 江頭・芦田 + 江頭構成則(30 s)', '2: Egashira–Ashida + Egashira law (30 s)'),
       3: T('3: 高橋・中川(120 s)', '3: Takahashi–Nakagawa (120 s)'),
       4: T('4: 3 + 間隙水の連行(60 s)', '4: 3 + pore-water entrainment (60 s)'),
       5: T('5: 1 + 掃流砂(30 s)', '5: 1 + bed load (30 s)'),
       6: T('6: 1 + 地下水と併用する間隙水(30 s)', '6: 1 + pore water with groundwater (30 s)'),
       8: T('8: 6 + 保持水・初期地下水(30 s)', '8: 6 + retained water, initial groundwater (30 s)')}


def profile(res):
    fig, ax = F.figure(2, 1, width=11.0, height=6.6, sharex=True, gridspec_kw={'hspace': 0.12})
    show = [1, 2, 3, 4, 8]
    xmax = 40.0
    for n, cfg in enumerate(show):
        st = res[cfg]['st']
        dzm = (st['z'] - Z0).mean(axis=0)
        hsm = st['hs'].mean(axis=0)
        xs, ys = F.steps(X, dzm * 100)
        ax[0].plot(xs, ys, color=F.SERIES[n], lw=1.3, label=LAB[cfg])
        xs, ys = F.steps(X, np.maximum(hsm * 100, 1e-7))
        ax[1].plot(xs, ys, color=F.SERIES[n], lw=1.3, label=LAB[cfg])
    F.band(ax[0], -C.MIN_ERO * 100, C.MIN_DEP * 100)
    F.note(ax[0], 31.3, -0.35, T('灰色: ±1 mm(活性の閾値。\n判定の値はこの外に出ること)',
                                 'grey: ±1 mm (activity thresholds;\nthe judged values must lie outside)'),
           ha='left', va='top', fontsize=7.5)
    F.band(ax[1], 1e-7, 1.0e-4 * 100)
    F.note(ax[1], 14.5, 1e-4, T('灰色: 0.1 mm 以下(構成 2〜4 は、列 30 以降の\nhs の最大がこの上に出ること)',
                                'grey: up to 0.1 mm (configs 2–4: the largest hs\nin cols 30 and beyond must lie above)'),
           ha='center', va='top', fontsize=7.5)
    for a in ax:
        a.axvline(C.XB, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
        a.axvline(I_UP - 1, color=F.TEXT2, lw=0.8, ls=(0, (1, 1.5)))
        F.grid(a)
    F.label(ax[0], C.XB + 0.25, 1.85, T('遷緩点', 'slope break'), ha='left', va='center')
    F.label(ax[0], I_UP - 1.25, 1.85, T('判定の境(列 29 | 30)', 'check boundary (col 29 | 30)'), ha='right', va='center')
    ax[0].set_ylabel(T('地形変化 dz (cm)', 'bed change dz (cm)'))
    ax[0].set_ylim(-1.75, 2.35)
    ax[0].set_title(T('(a) 地形変化(20 行の平均。判定はセルの最小・最大)',
                      '(a) Bed change (mean of the 20 rows; the checks use the cell minimum and maximum)'))
    ax[1].set_yscale('log')
    ax[1].set_ylim(1e-7, 5.0)
    ax[1].legend(loc='upper center', bbox_to_anchor=(0.5, -0.16), fontsize=7.5, ncol=3)
    ax[1].set_ylabel(T('流動中の土砂 hs (cm)', 'sediment in the flow hs (cm)'))
    ax[1].set_xlabel('x (m)')
    ax[1].set_xlim(0, xmax)
    ax[1].set_title(T('(b) 流動中の土砂(20 行の平均。1e-7 cm 未満は下端に描く)',
                      '(b) Sediment in the flow (mean of the 20 rows; below 1e-7 cm drawn at the bottom)'))
    F.save(fig, 'profile.webp')


def mapfig(res):
    st = res[1]['st']
    fig, ax = F.figure(1, 2, width=11.0, height=2.6, gridspec_kw={'wspace': 0.3})
    dz = (st['z'] - Z0) * 100
    im = ax[0].imshow(dz, origin='upper', extent=[0, NX * DX, NY * DX, 0], cmap='RdBu_r',
                      norm=TwoSlopeNorm(vmin=-0.3, vcenter=0.0, vmax=0.3), interpolation='nearest')
    fig.colorbar(im, ax=ax[0], fraction=0.03, pad=0.02, extend='both').set_label(T('dz (cm)', 'dz (cm)'))
    im = ax[1].imshow((st['h'] + st['hs']) * 100, origin='upper', extent=[0, NX * DX, NY * DX, 0], cmap='Blues',
                      vmin=0.0, interpolation='nearest')
    fig.colorbar(im, ax=ax[1], fraction=0.03, pad=0.02).set_label(T('h + hs (cm)', 'h + hs (cm)'))
    for a, ttl in ((ax[0], T('(a) 構成 1: 地形変化(30 s)', '(a) Config 1: bed change (30 s)')),
                   (ax[1], T('(b) 構成 1: 流動深(30 s)', '(b) Config 1: flow depth (30 s)'))):
        a.axvline(C.XB, color=F.TEXT2, lw=0.8, ls=(0, (4, 2)))
        a.set_xlabel('x (m)')
        a.set_ylabel(T('y(北の辺から)(m)', 'y from the north edge (m)'))
        a.set_title(ttl)
    F.save(fig, 'map.webp')


# ---------------------------------------------------------------- 構成 1〜6・8 の判定の値
def ledger(res):
    fig, ax = F.figure(1, 2, width=11.0, height=4.3, gridspec_kw={'wspace': 0.22})
    cfgs = [r[1] for r in CFG]
    xs = np.arange(len(cfgs))
    a, b = ax
    # (a) 台帳: 値 / 許容
    ser = [('solids', C.TOL_SUM, T('(1) 固体の総量', '(1) total solids'), 'o'),
           ('ident', C.TOL_SD, T('(2) 共動更新', '(2) co-moving update'), 's'),
           ('water', C.TOL_SUM, T('(4) 水の台帳', '(4) water ledger'), '^'),
           ('pres', C.TOL_SD, T('(5) 平坦部の hg − s_y s_d', '(5) hg − s_y s_d on the flat'), 'D')]
    F.band(a, 1e-14, 1.0)
    for n, (key, tol, lab, mk) in enumerate(ser):
        xx = [k for k, cfg in enumerate(cfgs) if key in res[cfg]]
        yy = [max(abs(res[cfgs[k]][key]) / tol, 1e-13) for k in xx]
        a.plot(np.array(xx) + (n - 1.5) * 0.12, yy, ls='none', marker=mk, ms=6, color=F.SERIES[n], mec='white',
               mew=0.6, label=lab)
    a.set_yscale('log')
    a.set_ylim(1e-14, 30)
    a.set_xticks(xs)
    a.set_xticklabels([str(c) for c in cfgs])
    a.set_xlabel(T('構成', 'configuration'))
    a.set_ylabel(T('|値| / 許容(灰色 = 1 未満 = 合格)', '|value| / tolerance (grey = below 1 = pass)'))
    a.legend(loc='upper left', fontsize=7.5, ncol=2)
    pr = [res[c]['pres'] for c in cfgs if 'pres' in res[c]]
    F.note(a, 5.7, 1e-11, T('(5) は %.0e〜%.0e m\n(許容 %.0e m)' % (min(pr), max(pr), C.TOL_SD),
                              '(5) is %.0e to %.0e m\n(tolerance %.0e m)' % (min(pr), max(pr), C.TOL_SD)),
           ha='center', va='top', fontsize=7)
    a.set_title(T('(a) 保存の台帳(判定 (1)(2)(4)(5))', '(a) Conservation ledgers (checks (1), (2), (4), (5))'))
    F.grid(a, axis='y')
    # (b) 活性: 値 / 閾値
    F.band(b, 1.0, 3e6)
    ero = [abs(res[c]['ero']) / C.MIN_ERO for c in cfgs]
    act = [res[c]['act'] / res[c]['act_lim'] for c in cfgs]
    kf = [k for k, c in enumerate(cfgs) if res[c]['mode'] != 'fluv']      # 構成 5 の下流はもともと平坦部だけ
    actf = [max(res[cfgs[k]]['act_flat'] / res[cfgs[k]]['act_lim'], 2e-7) for k in kf]
    b.plot(xs - 0.15, ero, ls='none', marker='o', ms=6, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('(3) 斜面の侵食 |min dz| / 1 mm', '(3) erosion on the slope |min dz| / 1 mm'))
    b.plot(xs + 0.0, act, ls='none', marker='s', ms=6, color=F.SERIES[1], mec='white', mew=0.6,
           label=T('(3) 下流の堆積 max dz・到達 max hs / 閾値', '(3) downstream deposit max dz or arrival max hs / threshold'))
    b.plot(xs[kf] + 0.0, actf, ls='none', marker='s', ms=6, mfc='white', mec=F.SERIES[1], mew=1.1,
           label=T('同じ量を平坦部(列 31 以降)だけで(判定しない)', 'same, on the flat only (cols 31 and beyond; not judged)'))
    kk = [k for k, c in enumerate(cfgs) if 'hgf' in res[c]]
    b.plot(xs[kk] + 0.15, [res[cfgs[k]]['hgf'] / C.MIN_HG for k in kk], ls='none', marker='D', ms=5.5,
           color=F.SERIES[2], mec='white', mew=0.6, label=T('(5) 平坦部の Σhg / 1e-4', '(5) Σhg on the flat / 1e-4'))
    kk = [k for k, c in enumerate(cfgs) if 'wret' in res[c]]
    b.plot(xs[kk] + 0.3, [abs(res[cfgs[k]]['wret']) / C.MIN_WRET for k in kk], ls='none', marker='^', ms=6,
           color=F.SERIES[3], mec='white', mew=0.6, label=T('(6) |w_r Σdz| / 1e-6', '(6) |w_r Σdz| / 1e-6'))
    b.set_yscale('log')
    b.set_ylim(1e-7, 3e6)
    b.set_xticks(xs)
    b.set_xticklabels([str(c) for c in cfgs])
    b.set_xlabel(T('構成', 'configuration'))
    b.set_ylabel(T('値 / 閾値(灰色 = 1 より上 = 合格)', 'value / threshold (grey = above 1 = pass)'))
    b.legend(loc='upper left', fontsize=7.0, frameon=True, facecolor='white', edgecolor='none', framealpha=0.85)
    b.set_title(T('(b) 活性(判定 (3)(5)(6))', '(b) Activity (checks (3), (5), (6))'))
    F.grid(b, axis='y')
    F.save(fig, 'ledger.webp')


# ---------------------------------------------------------------- 構成 7・10
def slope8(z, i, j):
    """Check_debris_eq.py の最急降下勾配(8 近傍への下り勾配の最大。開いた南辺の外は線形外挿)。"""
    nx, ny = CE.NX, CE.NY

    def zat(ii, jj):
        if jj == ny + 1:
            return 2.0 * z[(ny - 1) * nx + ii - 1] - z[(ny - 2) * nx + ii - 1]
        return z[(jj - 1) * nx + ii - 1]
    best = 0.0
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if (di or dj) and 1 <= i + di <= nx and 1 <= j + dj <= ny + 1:
                best = max(best, (zat(i, j) - zat(i + di, j + dj)) / math.hypot(di, dj))
    return best


def eq_devs(sdir, tans, tanphi):
    """構成 7・11: 水路ごとの流下方向の |C/C∞ − 1|(C∞ = 0 は |C|)と、判定区間の平均の濃度。"""
    with open(sdir + '/state.dat', 'rb') as f:
        h, z, hrs, hg, sd, hs = [CE.read_rle(f, CE.NX * CE.NY) for _ in range(6)]
    at = lambda a, i, j: a[(j - 1) * CE.NX + i - 1]  # noqa: E731
    jj = np.arange(1, CE.NY + 1)
    dev, cm = [], []
    for k, t in enumerate(tans, 1):
        i = 2 * k
        c = np.array([at(hs, i, j) / (at(h, i, j) + at(hs, i, j)) for j in jj])
        ce = np.array([CE.cinf(slope8(z, i, j), tanphi)[0] for j in jj])
        dev.append(np.where(ce > 0, np.abs(c / np.where(ce > 0, ce, 1.0) - 1.0), np.abs(c)))
        cm.append(c[CE.J1 - 1:CE.J2].mean())
    return dev, cm


def eqfig():
    jj = np.arange(1, CE.NY + 1)
    dev7, cm7 = eq_devs('save_eq', CE.TAN, CE.TANPHI)
    dev11, cm11 = eq_devs('save_eq30', CE.TAN30, TANPHI30)
    dev10, cm10 = {}, {}
    for imm in (0, 1):
        hh, zz, hgg, sdd, hss = CT.read_state('save_tk_eq%d' % imm)
        dv, cm = [], []
        for k, t in enumerate(me.TAN, 1):
            i = 2 * k
            eta = [0.0] + [CT.at(zz, i, j) + CT.at(hh, i, j) + CT.at(hss, i, j) for j in range(1, CT.NY + 1)]
            w, cs = 0.0, []
            for j in range(CT.J1, CT.J2 + 1):
                cc = CT.at(hss, i, j) / (CT.at(hh, i, j) + CT.at(hss, i, j))
                w = max(w, abs(cc / CT.ceq(eta[j] - eta[j + 1], bool(imm))[0] - 1.0))
                cs.append(cc)
            dv.append(w)
            cm.append(np.mean(cs))
        dev10[imm], cm10[imm] = dv, cm

    fig = F.plt.figure(figsize=(11.0, 8.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0], hspace=0.38, wspace=0.24)
    a = fig.add_subplot(gs[0, 0])
    c = fig.add_subplot(gs[0, 1])
    b = fig.add_subplot(gs[1, :])
    # (a) 平衡濃度の式と、判定区間の平均濃度
    tt = np.logspace(np.log10(0.01), np.log10(0.75), 600)
    a.plot(tt, [max(cinf1(t), 1e-9) for t in tt], color=F.THEORY, lw=1.6,
           label=T('f_dbed = 1、φ = 35°(構成 7)', 'f_dbed = 1, φ = 35° (config 7)'))
    a.plot(tt, [max(cinf1(t, TANPHI30), 1e-9) for t in tt], color=F.THEORY, lw=0.8,
           label=T('f_dbed = 1、φ = 30°(構成 11)', 'f_dbed = 1, φ = 30° (config 11)'))
    a.plot(tt, [max(cinf_fixed(t, TANPHI30), 1e-9) for t in tt], color=F.TEXT2, lw=1.0, ls=(0, (5, 1.5, 1, 1.5)),
           label=T('φ = 30° で境を 0.138 に固定した式(比較)', 'φ = 30° with the boundary fixed at 0.138 (comparison)'))
    a.plot(tt, [CT.ceq(t, False)[0] for t in tt], color=F.THEORY, lw=1.0, ls=(0, (5, 2)),
           label=T('f_dbed = 3、f_dbimm = 0(構成 10)', 'f_dbed = 3, f_dbimm = 0 (config 10)'))
    a.plot(tt, [CT.ceq(t, True)[0] for t in tt], color=F.THEORY, lw=1.0, ls=(0, (1, 1.3)),
           label=T('f_dbed = 3、f_dbimm = 1(構成 10)', 'f_dbed = 3, f_dbimm = 1 (config 10)'))
    tan = np.array(me.TAN)
    pos7 = np.array(cm7) > 1e-6
    a.plot(tan[pos7], np.array(cm7)[pos7], ls='none', marker='o', ms=9, mfc='none', mec=F.SERIES[0], mew=1.4,
           label=T('構成 7(100〜220 m の平均)', 'config 7 (mean over 100–220 m)'))
    a.plot(tan, cm10[0], ls='none', marker='s', ms=5.5, color=F.SERIES[1], mec='white', mew=0.5,
           label=T('構成 10、f_dbimm = 0', 'config 10, f_dbimm = 0'))
    a.plot(tan, cm10[1], ls='none', marker='^', ms=5.5, color=F.SERIES[2], mec='white', mew=0.5,
           label=T('構成 10、f_dbimm = 1', 'config 10, f_dbimm = 1'))
    tan30 = np.array(me.TAN30)
    pos11 = np.array(cm11) > 1e-6
    a.plot(tan30[pos11], np.array(cm11)[pos11], ls='none', marker='D', ms=5.5, color=F.SERIES[3], mec='white', mew=0.5,
           label=T('構成 11(100〜220 m の平均)', 'config 11 (mean over 100–220 m)'))
    c6 = max(dev7[-1][CE.J1 - 1:CE.J2].max(), dev11[-1][CE.J1 - 1:CE.J2].max())   # 水路 6(C∞ = 0)の max |C|
    a.plot([tan[~pos7][0]], [1.25e-3], ls='none', marker='v', ms=8, mfc='none', mec=F.SERIES[0], mew=1.4)
    F.label(a, tan[~pos7][0] * 1.15, 1.25e-3, T('構成 7・11 の 0.02: C∞ = 0、|C| ≤ %.0e' % c6,
                                                'configs 7, 11 at 0.02: C∞ = 0, |C| ≤ %.0e' % c6),
            ha='left', va='center', fontsize=7)
    tb30 = CE.SGRAV * TANPHI30 / (6.7 + CE.SGRAV)          # φ = 30° の石礫型と未成熟の境の勾配
    tb35 = CE.SGRAV * CE.TANPHI / (6.7 + CE.SGRAV)
    for tv, lab, yy in ((0.03, '0.03', 2.0e-3), (tb30, '%.3f\n(φ = 30°)' % tb30, 2.0e-3),
                        (tb35, '%.3f\n(φ = 35°)' % tb35, 6.0e-3)):
        a.axvline(tv, color=F.TEXT2, lw=0.6, ls=(0, (1, 2)))
        F.note(a, tv * 1.03, yy, lab, ha='left', va='bottom', fontsize=6.5)
    a.set_xscale('log')
    a.set_yscale('log')
    a.set_xlim(0.01, 0.8)
    a.set_ylim(1e-3, 1.0)
    from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
    tks = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5]
    a.xaxis.set_major_locator(FixedLocator(tks))
    a.xaxis.set_major_formatter(FixedFormatter(['%g' % v for v in tks]))
    a.xaxis.set_minor_formatter(NullFormatter())
    a.set_xlabel('tanθ')
    a.set_ylabel(T('濃度 C', 'concentration C'))
    a.legend(loc='upper left', fontsize=6.8)
    a.set_title(T('(a) 平衡濃度 C∞ と等流の濃度', '(a) Equilibrium concentration C∞ and uniform-flow C'))
    F.grid(a)
    # (c) 判定の値: 100〜220 m の max |C/C∞ − 1|
    kx = np.arange(1, len(me.TAN) + 1)
    F.band(c, 1e-17, CE.TOL_C)
    d7 = [dev7[k - 1][CE.J1 - 1:CE.J2].max() for k in kx]
    d11 = [dev11[k - 1][CE.J1 - 1:CE.J2].max() for k in kx]
    c.plot(kx[:-1] - 0.24, d7[:-1], ls='none', marker='o', ms=6.5, color=F.SERIES[0], mec='white', mew=0.6,
           label=T('構成 7', 'config 7'))
    c.plot(kx - 0.08, dev10[0], ls='none', marker='s', ms=6, color=F.SERIES[1], mec='white', mew=0.6,
           label=T('構成 10、f_dbimm = 0', 'config 10, f_dbimm = 0'))
    c.plot(kx + 0.08, dev10[1], ls='none', marker='^', ms=6.5, color=F.SERIES[2], mec='white', mew=0.6,
           label=T('構成 10、f_dbimm = 1', 'config 10, f_dbimm = 1'))
    c.plot(kx[:-1] + 0.24, d11[:-1], ls='none', marker='D', ms=5.5, color=F.SERIES[3], mec='white', mew=0.6,
           label=T('構成 11(φ = 30°)', 'config 11 (φ = 30°)'))
    F.note(c, 6 - 0.3, 3e-16, T('構成 7・11 の水路 6 は\n|C| ≤ 1e-12 を判定\n(|C| ≤ %.0e)' % max(d7[-1], d11[-1]),
                                'configs 7, 11, channel 6:\n|C| ≤ 1e-12 judged\n(|C| ≤ %.0e)' % max(d7[-1], d11[-1])),
           ha='right', va='bottom', fontsize=7)
    c.set_yscale('log')
    c.set_ylim(1e-17, 1e-6)
    c.set_xticks(kx)
    c.set_xticklabels(['%d\n%.2f\n%.2f' % (k, t, t30) for k, t, t30 in zip(kx, me.TAN, me.TAN30)])
    c.set_xlabel(T('水路(上)と tanθ(中: 構成 7・10、下: 構成 11)', 'channel (top) and tanθ (middle: configs 7, 10; bottom: config 11)'))
    c.set_ylabel(T('max |C/C∞ − 1|(%d〜%d m)' % (CE.J1, CE.J2), 'max |C/C∞ − 1| (%d–%d m)' % (CE.J1, CE.J2)))
    c.legend(loc='upper left', fontsize=7)
    F.note(c, 2.5, 1.5e-16, T('灰色: 許容 1e-9 以下', 'grey: within 1e-9'), ha='center', va='bottom', fontsize=7)
    c.set_title(T('(c) 判定の値(構成 7・10・11)', '(c) Judged values (configs 7, 10, 11)'))
    F.grid(c, axis='y')
    # (b) 構成 7: 流下方向の |C/C∞ − 1|
    F.rect(b, CE.J1 - 0.5, 1e-18, CE.J2 - CE.J1 + 1, CE.TOL_C, F.BAND, zorder=0)
    F.rect(b, CE.J2 + 0.5, 1e-18, CE.NY - CE.J2, CE.TOL_OUT, F.BAND, zorder=0)
    for k in range(1, len(CE.TAN)):
        b.plot(jj - 0.5, np.maximum(dev7[k - 1], 1e-17), color=F.SERIES[k - 1], lw=1.1,
               label=T('水路 %d(tanθ = %.2f)' % (k, CE.TAN[k - 1]), 'channel %d (tanθ = %.2f)' % (k, CE.TAN[k - 1])))
    F.note(b, (CE.J1 + CE.J2) / 2, 3e-9, T('許容 1e-9(判定区間)', 'limit 1e-9 (checked reach)'), ha='center',
           va='bottom', fontsize=7.5)
    F.note(b, (CE.J2 + CE.NY) / 2, 3e-3, T('許容 1e-3(出口側)', 'limit 1e-3 (outlet side)'), ha='center',
           va='bottom', fontsize=7.5)
    b.set_yscale('log')
    b.set_ylim(1e-17, 1.0)
    b.set_xlim(0, CE.NY)
    b.set_xlabel(T('北の辺(流入)からの距離 y (m)', 'distance from the north edge (inflow) y (m)'))
    b.set_ylabel('|C/C∞ − 1|')
    b.legend(loc='upper center', fontsize=7.2, ncol=5)
    b.set_title(T('(b) 構成 7: 流下方向の濃度のずれ(灰色 = 許容の範囲)',
                  '(b) Config 7: deviation along the channel (grey = accepted range)'))
    F.grid(b, axis='y')
    F.save(fig, 'eq.webp')


# ---------------------------------------------------------------- 構成 9
def rate_cells(dir_a, dir_b):
    """Check_debris_tk.py の rate と同じ再構成で、水路ごとの (j, 侵食量, 式の値) を返す。"""
    ha, za, hga, sda, hsa = CT.read_state(dir_a)
    hb, zb, hgb, sdb, hsb = CT.read_state(dir_b)
    kuns = mt.KUNS / CT.SGRAV
    out = []
    for k, t in enumerate(me.TAN, 1):
        i = 2 * k
        fx = [0.0] * (CT.NY + 2)
        hsp = [0.0] * (CT.NY + 2)
        eta = [0.0] * (CT.NY + 2)
        for j in range(1, CT.NY + 1):
            fx[j] = CT.CSTAR * (CT.at(za, i, j) - CT.at(zb, i, j))
            hsp[j] = CT.at(hsb, i, j) - fx[j]
            eta[j] = CT.at(za, i, j) + CT.at(hb, i, j) + max(hsp[j], 0.0)
        rows = []
        for j in range(2, CT.NY - 1):
            ht = CT.at(hb, i, j) + max(hsp[j], 0.0)
            cc = max(hsp[j], 0.0) / ht
            tl = eta[j] - eta[j + 1]
            ce, cs, reg = CT.ceq(tl, True)
            if not cc < ce:
                continue
            sinth = tl / math.sqrt(1.0 + tl * tl)
            fxe = (CT.CSTAR * kuns * math.sqrt(CT.GRAV * ht) * sinth ** 1.5
                   * math.sqrt(1.0 - cc / cs) * (ce - cc) / cs * ht / mt.D50 * mt.DT_GEO)
            rows.append((j, fx[j], fxe))
        out.append(np.array(rows))
    return out


def ratefig():
    cells = rate_cells('save_tk_un_a', 'save_tk_un_b')
    fig, ax = F.figure(1, 2, width=11.0, height=4.4, gridspec_kw={'wspace': 0.3})
    a, b = ax
    for k, r in enumerate(cells):
        j, fx, fe = r[:, 0], r[:, 1], r[:, 2]
        a.plot(j - 0.5, fe, color=F.THEORY, lw=0.8, zorder=3)
        a.plot(j[::8] - 0.5, fx[::8], ls='none', marker='o', ms=3.6, color=F.SERIES[k], mec='white', mew=0.4,
               zorder=4, label=T('水路 %d(tanθ = %.2f)' % (k + 1, me.TAN[k]), 'channel %d (tanθ = %.2f)' % (k + 1, me.TAN[k])))
    a.plot([], [], color=F.THEORY, lw=0.8, label=T('式の値(不飽和床の侵食式)', 'formula (unsaturated-bed erosion)'))
    a.set_yscale('log')
    a.set_xlim(0, me.NY)
    a.set_ylim(3e-7, 4e-3)
    a.set_xlabel(T('北の辺(清水の流入)からの距離 y (m)', 'distance from the north edge (clear-water inflow) y (m)'))
    a.set_ylabel(T('1 回の更新の侵食量 fx(固体の厚さ、m)', 'erosion in one update fx (solids thickness, m)'))
    a.legend(loc='center right', bbox_to_anchor=(1.0, 0.205), fontsize=6.8, ncol=2)
    a.set_title(T('(a) 構成 9(地下水計算なし): 侵食量(点は 8 セルおき)と式',
                  '(a) Config 9 (no groundwater): erosion vs formula'))
    F.grid(a)
    fe_all = np.concatenate([r[:, 2] for r in cells])
    ff = np.logspace(np.log10(fe_all.min() * 0.7), np.log10(fe_all.max() * 1.4), 200)
    b.fill_between(ff, 1e-19, CT.TOL_RATE * ff + CT.TOL_ABS, color=F.BAND, lw=0, zorder=0)
    b.plot(ff, CT.TOL_RATE * ff + CT.TOL_ABS, color=F.TEXT2, lw=0.8, zorder=1)
    for k, r in enumerate(cells):
        b.plot(r[:, 2], np.maximum(np.abs(r[:, 1] - r[:, 2]), 1e-18), ls='none', marker='o', ms=2.6,
               color=F.SERIES[k], mec='none', alpha=0.85, zorder=3, label=T('水路 %d' % (k + 1), 'channel %d' % (k + 1)))
    F.note(b, ff[-1], (CT.TOL_RATE * ff[-1] + CT.TOL_ABS) * 1.5, T('許容 1e-9 × 式の値 + 2e-13 m', 'limit 1e-9 × formula + 2e-13 m'),
           ha='right', va='bottom', fontsize=7.5)
    b.set_xscale('log')
    b.set_yscale('log')
    b.set_ylim(1e-18, 1e-10)
    b.set_xlabel(T('式の値 (m)', 'formula (m)'))
    b.set_ylabel(T('|侵食量 − 式の値| (m)(1e-18 未満は下端)', '|erosion − formula| (m) (below 1e-18 at the bottom)'))
    b.legend(loc='upper left', fontsize=6.8, ncol=2)
    b.set_title(T('(b) 判定: 差と許容(灰色)', '(b) Check: difference and limit (grey)'))
    F.grid(b)
    F.save(fig, 'rate.webp')


def main():
    setup()
    res = {cfg: judge(sdir, cfg, mode) for sdir, cfg, mode in CFG}
    for cfg in res:
        r = res[cfg]
        print('config %d: solids %.3e ident %.3e ero %.3e act %.3e (flat %.3e)%s' % (
            cfg, r['solids'], r['ident'], r['ero'], r['act'], r['act_flat'],
            '  water %.3e' % r['water'] if 'water' in r else ''))
    profile(res)
    mapfig(res)
    ledger(res)
    eqfig()
    ratefig()


if __name__ == '__main__':
    main()
