#!/usr/bin/env python3
"""test/wetbank の図: 雨で濡れた河岸と、格子に斜めのラスタ河道の水深。

  python3 Fig.py        → figs/setup.webp・figs/setup_shapes.webp(配置)・figs/result.webp・figs/result_profile.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は ./Run.sh(make_init.py)が作る地形 d_<形>/(z・mask・rw・s・info)と make_init.py の定数から描く。結果図は
./Run.sh の結果(result_<ケース>/ の最後の 2 つの出力の水深)を読み、検定(Check_wetbank.py)と同じ関数で、濡れた河岸
による余分な水深 E・乾いた河岸の水深と等流水深の比・河道に沿う水深を描く。
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
os.chdir(HERE)                     # d_<形>/・result_<ケース>/ はケースのディレクトリから読む
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import make_init as M  # noqa: E402
import Check_wetbank as ck  # noqa: E402

FILM = '#dbe9f9'                   # 雨で濡れた河岸(配置図)
GEO0 = (22.5, 50.0, 1)             # 配置図・縦断の図に使う形


def geo_label(th, dx, nc, short=False):
    if short:
        return '%g°・%g m・%d' % (th, dx, nc) if not F.EN else '%g°, %g m, %d' % (th, dx, nc)
    return T('%g°・Δx %g m・%d セル' % (th, dx, nc), '%g°, Δx %g m, %d cell%s' % (th, dx, nc, '' if nc == 1 else 's'))


def load_geom(th, dx, nc):
    geo = M.tag(th, dx, nc)
    info, s, rw, mask, reach, smid = ck.geom(geo)
    z = np.loadtxt(os.path.join('d_%s' % geo, 'z.txt'))
    return geo, info, s, rw, mask, reach, smid, z


def plan_img(rw, mask, reach=None):
    from matplotlib.colors import to_rgb
    img = np.ones(rw.shape + (3,))
    img[mask] = to_rgb(F.GROUND)
    if reach is not None:
        img[mask & reach & ~rw] = to_rgb(F.WINDOW)
    img[rw] = to_rgb(F.WATER)
    return img


# ---------------------------------------------------------------- 配置図
def setup():
    fig = F.plt.figure(figsize=(11.0, 8.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], width_ratios=[1.35, 1.0], hspace=0.30, wspace=0.14)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])

    # (a) 平面(22.5°・Δx 50 m・1 セル)
    geo, info, s, rw, mask, reach, smid, z = load_geom(*GEO0)
    ny, nx = rw.shape
    dx = info['dx']
    a.imshow(plan_img(rw, mask, reach), extent=(0, nx * dx, 0, ny * dx), origin='upper', interpolation='nearest')
    for k in M_inflow(geo):
        i, j = k
        F.rect(a, (i - 1) * dx, (ny - j) * dx, dx, dx, 'none', ec=F.FLOW, lw=1.6, zorder=5)
    jin = M_inflow(geo)[0][1]
    F.arrow(a, (-420, (ny - jin + 0.5) * dx), (-20, (ny - jin + 0.5) * dx))
    F.label(a, -440, (ny - jin + 0.5) * dx + 120, T('区間流入 Q₀\n= 6 m²/s × Δx', 'segment inflow Q₀\n= 6 m²/s × Δx'),
            ha='left', va='bottom')
    jout = [j for j in range(ny) if rw[j, nx - 1]][0]
    F.arrow(a, (nx * dx + 20, (ny - jout - 0.5) * dx), (nx * dx + 420, (ny - jout - 0.5) * dx))
    F.label(a, nx * dx + 440, (ny - jout - 0.5) * dx + 120, T('自由流出', 'free outflow'), ha='right', va='bottom')
    s1, s2 = info['lin'] + 0.25 * info['L'], info['lin'] + 0.75 * info['L']
    F.label(a, 2050, 650, T('黄: 測る区間の河岸(斜めの区間の中央の半分。\ns = %.0f〜%.0f m の河道セルの平均水深 h を比べる)'
                            % (s1, s2),
                            'yellow: banks of the measured reach (central half of the oblique\nreach; '
                            'compare the mean depth h of its channel cells, s = %.0f–%.0f m)' % (s1, s2)),
            ha='left', va='center')
    F.label(a, 150, 2100, T('河岸: 両側 250 m、河床 + 6 m から河道へ 2 % の横断勾配\n'
                            '白: 領域の外。雨のケースは全域に 20 mm/h',
                            'banks: 250 m on each side, bed + 6 m with a 2 % cross slope toward the channel\n'
                            'white: outside the domain. Rain cases: 20 mm/h everywhere'),
            ha='left', va='center')
    a.set_xlim(-470, nx * dx + 470)
    a.set_ylim(0, ny * dx)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 22.5°・Δx = 50 m・1 セル幅の形の平面(入口区間 300 m → 斜めの区間 4 km → 出口区間。勾配 0.0044、n = 0.035)',
                  '(a) Plan of the 22.5°, Δx = 50 m, one-cell geometry (300 m entry → 4 km oblique reach → exit; slope 0.0044, n = 0.035)'))

    # (b) 段の拡大の模式: 流向面と側方面
    draw_step(b)

    # (c) 横断の模式
    draw_xsec(c, info)
    F.save(fig, 'setup.webp')


def M_inflow(geo):
    for line in open(os.path.join('d_%s' % geo, 'info.txt')):
        w = line.split()
        if w and w[0] == 'inflow':
            return [tuple(int(v) for v in p.split(',')) for p in w[1:]]
    return []


def draw_step(ax):
    """4 連結の階段の 1 つの段(北へずれて東へ進む)。エッジ e = Q → R の検査体積と、河岸の水膜のリンク"""
    from matplotlib.colors import to_rgb
    # セル(列 0〜3、行 0〜2。行 0 が南)
    cells = {(0, 0): 'c', (1, 0): 'c', (1, 1): 'c', (2, 1): 'c', (3, 1): 'c', (2, 0): 'b', (3, 0): 'b',
             (0, 1): 'b', (0, 2): 'b', (1, 2): 'b', (2, 2): 'b', (3, 2): 'b'}
    for (i, j), k in cells.items():
        F.rect(ax, i, j, 1, 1, F.WATER if k == 'c' else F.GROUND, ec='white', lw=1.2)
    names = {(1, 0): 'P', (1, 1): 'Q (c)', (2, 1): 'R (n)', (0, 1): 'B', (2, 0): 'S'}
    for (i, j), nm in names.items():
        F.note(ax, i + 0.08, j + 0.92, nm, ha='left', va='top', color=F.TEXT, fontsize=8)
    # 検査体積(Q の中心から R の中心まで、幅 Δy)
    F.rect(ax, 1.5, 1.0, 1.0, 1.0, 'none', ec=F.SERIES[1], lw=1.6, ls=(0, (4, 2)), zorder=6)
    # エッジ e
    ax.annotate('', xy=(2.42, 1.5), xytext=(1.58, 1.5),
                arrowprops=dict(arrowstyle='-|>', color=F.SERIES[1], lw=2.4, mutation_scale=13, shrinkA=0, shrinkB=0),
                zorder=8)
    F.label(ax, 2.0, 1.72, 'e', ha='center', va='center', fontsize=9)
    # 本流の流入: P → Q、P → R(斜め)
    F.arrow(ax, (1.5, 0.5), (1.5, 1.32), lw=1.6)
    F.arrow(ax, (1.55, 0.55), (2.35, 1.35), lw=1.6)
    # 線 k の上流のリンク B → Q(水膜)と、側方面の平行なリンク P → S(水膜)
    for (p0, p1) in (((0.5, 1.5), (1.45, 1.5)), ((1.55, 0.5), (2.5, 0.5))):
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=F.TEXT2, lw=1.2, ls=(0, (2, 2)), zorder=7)
        ax.plot([(p0[0] + p1[0]) / 2], [(p0[1] + p1[1]) / 2], marker='o', ms=9, mfc='white', mec=F.TEXT2, mew=1.4,
                zorder=8)
    F.label(ax, 0.05, 2.55, T('① 流向面 c: Q に入る水の全量に、線 k の上流の\n   リンク B → Q(河岸の水膜)の流速を掛ける',
                              '① flow-direction face c: the velocity of the upstream link\n   B → Q on line k (bank film) is applied to all water entering Q'),
            ha='left', va='center')
    F.label(ax, 1.55, -0.32, T('② 側方面: P から横切って入る水に、平行なリンク\n   P → S(河岸の水膜)の流速を使う',
                               '② lateral face: water entering from P takes the velocity\n   of the parallel link P → S (bank film)'),
            ha='left', va='center')
    F.note(ax, 3.95, 1.5, T('水色: 河道\n灰: 雨で濡れた\n河岸(水膜)\n破線の枠: e の\n検査体積\n○: 水膜の\nリンク',
                            'blue: channel\ngrey: banks\nwetted by rain\n(film)\ndashed box:\ncontrol volume\nof e\n○: film links'),
           ha='left', va='center', color=F.TEXT)
    ax.set_xlim(-0.05, 4.9)
    ax.set_ylim(-0.75, 3.0)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(T('(b) 階段の 1 つの段(模式):\n河岸の水膜の遅い流速が本流に掛かる 2 か所',
                   '(b) One step of the staircase (sketch):\nthe slow film velocity enters in two places'))


def draw_xsec(ax, info):
    """河道に直交する横断の模式(高さは河床から)。河岸の地盤は 河床 + H + SC·(距離 − ω/2)"""
    om = info['omega']
    bw = M.B
    xs = np.linspace(-(om / 2 + bw), om / 2 + bw, 401)
    zg = np.where(np.abs(xs) <= om / 2, 0.0, M.H + M.SC * (np.abs(xs) - om / 2))
    ax.fill_between(xs, -1.0, zg, color=F.GROUND, lw=0)
    ax.plot(xs, zg, color=F.GROUND_LINE, lw=0.9)
    hd = 2.0
    ax.fill_between([-om / 2, om / 2], 0, hd, color=F.WATER, lw=0)
    ax.plot([-om / 2, om / 2], [hd, hd], color=F.WATER_LINE, lw=1.2)
    film = np.where(np.abs(xs) > om / 2, zg + 0.25, np.nan)
    ax.plot(xs, film, color=F.WATER_LINE, lw=0.8, ls=(0, (3, 2)))
    F.dim(ax, (-om / 2 - 18, 0.0), (-om / 2 - 18, M.H), T('+6 m', '+6 m'), offset=(-32, 0))
    F.label(ax, -om / 2 - 140, M.H + 3.4, T('2 %', '2 %'), ha='center', va='center')
    F.label(ax, 0, hd + 1.2, T('河道\n水深 約 2 m', 'channel\n≈ 2 m deep'), ha='center', va='bottom')
    F.label(ax, om / 2 + 95, M.H + 4.6, T('雨の水膜(測る区間で平均 6 mm・\n最大 11 mm。誇張して描く)',
                                          'rain film (mean 6 mm, max 11 mm\nin the measured reach; exaggerated)'),
            ha='center', va='bottom')
    F.dim(ax, (om / 2, -0.6), (om / 2 + bw, -0.6), T('河岸 250 m', 'bank 250 m'))
    ax.set_xlim(xs[0], xs[-1])
    ax.set_ylim(-1.0, 13.0)
    ax.set_xlabel(T('河道の中心からの距離 (m)', 'distance from the channel centre (m)'))
    ax.set_ylabel(T('河床からの高さ (m)', 'height above the bed (m)'))
    ax.set_title(T('(c) 横断の模式(越流しない。\n雨水はすぐ河道へ入る)', '(c) Cross-section (no overtopping;\nrain drains to the channel at once)'))


def setup_shapes():
    """配置 2: 9 つの形の、斜めの区間の中ほどの拡大(同じ縮尺)"""
    fig, axs = F.figure(3, 3, width=11.0, height=7.6, gridspec_kw=dict(hspace=0.32, wspace=0.08))
    W, H = 900.0, 520.0
    for ax, g in zip(axs.flat, M.GEOMS):
        geo, info, s, rw, mask, reach, smid, z = load_geom(*g)
        ny, nx = rw.shape
        dx = info['dx']
        th = math.radians(info['theta'])
        # 斜めの区間の中ほど(中心線の上で s = smid)を図の中央に
        margin = M.B + info['omega'] + 2 * dx
        xc = info['lin'] + (smid - info['lin']) * math.cos(th)
        yc = margin + (smid - info['lin']) * math.sin(th)
        ax.imshow(plan_img(rw, mask), extent=(0, nx * dx, 0, ny * dx), origin='upper', interpolation='nearest')
        F.cellgrid(ax, 0, nx * dx, 0, ny * dx, dx=dx, dy=dx, color='white', lw=0.4)
        xx = np.array([xc - W, xc + W])
        ax.plot(xx, yc + (xx - xc) * math.tan(th), color=F.TEXT2, lw=0.8, ls=(0, (4, 3)))
        ax.set_xlim(xc - W / 2, xc + W / 2)
        ax.set_ylim(yc - H / 2, yc + H / 2)
        ax.set_aspect('equal')
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ('left', 'bottom'):
            ax.spines[sp].set_visible(False)
        ax.set_title('%s(ω = %.0f m)' % (geo_label(*g), info['omega']) if not F.EN else
                     '%s (ω = %.0f m)' % (geo_label(*g), info['omega']), fontsize=9)
    F.note(axs[2, 0], 0.0, -0.08, T('水色: 河道のセル、灰: 河岸、破線: 中心線。どの図も 900 m × 520 m(同じ縮尺)',
                                    'blue: channel cells, grey: banks, dashed: centreline; every panel is 900 m × 520 m (same scale)'),
           transform=axs[2, 0].transAxes, ha='left', va='top', color=F.TEXT)
    F.save(fig, 'setup_shapes.webp')


# ---------------------------------------------------------------- 結果
def results():
    """形ごとの E(%)・乾いた河岸の水深と等流水深の比(Check_wetbank.main と同じ計算)"""
    out = []
    for th, dx, nc in M.GEOMS:
        geo, info, s, rw, mask, reach, smid, z = load_geom(th, dx, nc)
        chan = rw & reach
        area_up = (mask & (s >= 0) & (s <= smid)).sum() * dx * dx
        q0 = info['q0']
        qr = 1.0 + M.RAIN / 3.6e6 * area_up / q0
        hm = {}
        for rain in (0.0, M.RAIN):
            for o in ck.OPTS:
                h, _ = ck.last_two('%s_r%g_%s' % (geo, rain, o))
                hm[(rain, o)] = h[chan].mean()
        e = {o: 100.0 * (hm[(M.RAIN, o)] / hm[(0.0, o)] - 1.0 - ck.SENS * (qr - 1.0)) for o in ck.OPTS}
        hn = ck.manning_h(q0, info['omega'], info['S'], info['rn'])
        out.append(dict(g=(th, dx, nc), e=e, hn=hn, hd={o: hm[(0.0, o)] for o in ck.OPTS}, rain=100 * ck.SENS * (qr - 1)))
    return out


def result(res):
    fig, axs = F.figure(1, 3, width=11.0, height=4.6, sharey=True,
                        gridspec_kw=dict(width_ratios=[1.0, 1.0, 0.75], wspace=0.08))
    y = np.arange(len(res))[::-1]
    for ax, (gname, o0, ol0, oc, _, _) in zip(axs[:2], ck.GROUPS):
        F.band(ax, -ck.E_MAX, ck.E_MAX, label=T('判定 (7) の幅(|E| ≤ 5 %%。%s)' % oc, 'band of check (7) (|E| ≤ 5 %%; %s)' % oc),
               axis='x')
        ax.fill_betweenx([y[0] - 0.4, y[0] + 0.4], -1.0, 1.0, color='#d4d4d4', lw=0, zorder=0.5,
                         label=T('判定 (4) の幅(0°。|E| ≤ 1 %)', 'band of check (4) (0°; |E| ≤ 1 %)'))
        for n, (o, lab) in enumerate(((o0, T('0 の構成', 'donor 0')), (ol0, T('側方面 0 の構成', 'lateral 0')),
                                      (oc, T('組み合わせそのもの', 'the combination')))):
            ax.plot([r['e'][o] for r in res], y + (0.22 - 0.22 * n), marker='os^'[n], ms=5.5, ls='none',
                    color=F.SERIES[n], label='%s(%s)' % (lab, o) if not F.EN else '%s (%s)' % (lab, o), zorder=5)
        ax.axvline(0.0, color=F.THEORY, lw=0.9)
        F.grid(ax, axis='x')
        ax.set_xlim(-3, 53)
        ax.set_xlabel(T('濡れた河岸による余分な水深 E (%)', 'extra depth due to the wet banks E (%)'))
        ax.set_title(T('(a) 古い組(古い値の組み合わせ 3・1・1・3 の性質)', '(a) Old group (properties of 3, 1, 1, 3)') if gname == 'old'
                     else T('(b) 新しい組(4 つの値の組み合わせ 4・2・2・4)', '(b) New group (four-value combination 4, 2, 2, 4)'),
                     fontsize=9)
        ax.legend(loc='upper right', fontsize=7)
    ax = axs[2]
    for n, (o, lab) in enumerate((('o0', T('古い組(o0)', 'old group (o0)')), ('o0n', T('新しい組(o0n)', 'new group (o0n)')))):
        ax.plot([r['hd'][o] / r['hn'] for r in res], y + (0.12 - 0.24 * n), marker='os'[n], ms=5.5, ls='none',
                color=F.SERIES[n], label=lab)
    ax.axvline(1.0, color=F.THEORY, lw=0.9, label=T('等流水深', 'uniform depth'))
    F.grid(ax, axis='x')
    ax.set_xlim(0.85, 1.45)
    ax.set_xlabel(T('乾いた河岸の水深 / 等流水深 h_n', 'dry-bank depth / uniform depth h_n'))
    ax.set_title(T('(c) 乾いた河岸の通水(判定しない)', '(c) Dry-bank conveyance (not judged)'), fontsize=9)
    ax.legend(loc='lower right', fontsize=7)
    axs[0].set_yticks(y)
    axs[0].set_yticklabels([geo_label(*r['g']) for r in res], fontsize=8)
    F.save(fig, 'result.webp')


def result_profile():
    """22.5°・Δx 50 m・1 セル幅の、河道に沿う水深(乾いた河岸・雨)"""
    geo, info, s, rw, mask, reach, smid, z = load_geom(*GEO0)
    dx = info['dx']
    q0 = info['q0']
    sc = s[rw]
    order = np.argsort(sc)
    sc = sc[order]
    th = math.radians(info['theta'])
    win = 4 * dx / math.sin(th)                # 段の周期(Δx / sin θ)の 4 倍の窓
    xm = np.arange(0.0, sc.max() + 1.0, dx)
    area = np.array([(mask & (s >= 0) & (s <= x)).sum() * dx * dx for x in xm])
    qr = 1.0 + M.RAIN / 3.6e6 * area / q0

    def binned(h):
        v = h[rw][order]
        out = np.full(xm.shape, np.nan)
        for k, x in enumerate(xm):
            sel = (sc >= x - win / 2) & (sc <= x + win / 2)
            if sel.any():
                out[k] = v[sel].mean()
        return out

    fig, axs = F.figure(1, 2, width=11.0, height=4.0, sharey=True, gridspec_kw=dict(wspace=0.08))
    s1, s2 = info['lin'] + 0.25 * info['L'], info['lin'] + 0.75 * info['L']
    for ax, (gname, o0, ol0, oc, _, _) in zip(axs, ck.GROUPS):
        ax.axvspan(s1 / 1000, s2 / 1000, color=F.WINDOW, lw=0, zorder=0, label=T('測る区間', 'measured reach'))
        for n, o in enumerate((o0, oc)):
            hd = binned(ck.last_two('%s_r0_%s' % (geo, o))[0])
            hw = binned(ck.last_two('%s_r%g_%s' % (geo, M.RAIN, o))[0])
            ax.plot(xm / 1000, hd, color=F.SERIES[n], lw=1.0, ls=(0, (4, 2)),
                    label=T('%s・乾いた河岸' % o, '%s, dry banks' % o))
            ax.plot(xm / 1000, hw, color=F.SERIES[n], lw=1.6, label=T('%s・雨 20 mm/h' % o, '%s, rain 20 mm/h' % o))
            if n == 1:
                ax.plot(xm / 1000, hd * qr ** ck.SENS, color=F.THEORY, lw=0.9,
                        label=T('乾いた河岸 × (Q/Q₀)^0.6(雨の流入の分だけ)', 'dry × (Q/Q₀)^0.6 (rain inflow only)'))
        F.grid(ax)
        ax.set_xlim(0, sc.max() / 1000)
        ax.set_xlabel(T('中心線に沿う距離 s (km)', 'distance along the centreline s (km)'))
        ax.set_title(T('(a) 古い組: o0 と o3', '(a) Old group: o0 and o3') if gname == 'old'
                     else T('(b) 新しい組: o0n と o4', '(b) New group: o0n and o4'))
        ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=7)
    axs[0].set_ylabel(T('河道セルの水深(移動平均。m)', 'channel depth (running mean, m)'))
    F.note(axs[0], 0.55, 0.45, T('移動平均の窓: 段の周期 Δx/sin θ の 4 倍(%.0f m)' % win,
                                 'running-mean window: 4 × the step\nperiod Δx/sin θ (%.0f m)' % win),
           transform=axs[0].transAxes, ha='center', va='center', color=F.TEXT)
    F.save(fig, 'result_profile.webp')


if __name__ == '__main__':
    setup()
    setup_shapes()
    if os.path.isdir('result_%s_r0_o0' % M.tag(*GEO0)):
        res = results()
        result(res)
        result_profile()
    else:
        print('result_* not found: run this after ./Run.sh to draw the result figures too')
