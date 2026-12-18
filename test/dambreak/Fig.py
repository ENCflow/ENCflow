#!/usr/bin/env python3
"""test/dambreak の図: 湿潤床のダム破壊と Stoker の解析解。

  python3 Fig.py        → figs/setup.webp(配置)・figs/profile.webp・figs/incised.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt の値(領域・格子)と、Check_stoker.py の定数(hl・hr。user_initial.f90 の dambreak_step と
同じ)と解析解から描く。結果の図は計算結果(result*/ の最後の出力の H・u と Log.txt)を読み、Check_stoker.py と
同じ量(中央の行の段波の位置、中間状態の水深と流速、段波の背後の越え高さ)を計算して描く。

  profile.webp: ./Run.sh の結果(result/。スキーム 3)と Stoker の解析解。README の「実行」の比較の構成
               (result_scheme1/・result_dyn_s1/・result_dyn_s3/)があれば重ねる。(d) は reference/Log.txt との差
               (Compare_ref.sh と同じ規則。全列を比べ、差 0 だけが合格)
  incised.webp: Make_incised.py の 1 セル幅・2 セル幅の水路の結果(result_{m,ch}*_s?_d?)があるときだけ描く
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
from Check_stoker import G, HL, HR, stoker_state, stoker_profile, read_namelist_value  # noqa: E402

PARAM = os.path.join(HERE, 'param.txt')
LX, LY = read_namelist_value(PARAM, 'lx', 0.0), read_namelist_value(PARAM, 'ly', 0.0)
NX, NY = int(read_namelist_value(PARAM, 'nx', 0)), int(read_namelist_value(PARAM, 'ny', 0))
TT = read_namelist_value(PARAM, 'tt', 0.0)
DX = LX / NX
X0 = LX / 2
HM, UM, S = stoker_state(HL, HR)
CL, CM = np.sqrt(G * HL), np.sqrt(G * HM)
ULP, SKIPCOLS = 0, ()          # Compare_ref.sh の既定(Run.sh は変えない): 差 0 だけが合格、除く列なし
COLS = {2: 'progress', 3: 'S', 4: 'Runge', 5: 'ex_flux', 6: 'Cn_max', 7: 'h_max', 8: 'V_max', 9: 'Q_max'}


def last_output(res):
    """FILENUMBER.csv の 9000 未満の最後の番号と時刻。"""
    last = None
    for ln in open(os.path.join(res, 'FILENUMBER.csv')):
        p = [v.strip() for v in ln.split(',')]
        if not p[0] or p[0].startswith('#') or int(p[0]) >= 9000:
            continue
        last = (int(p[0]), float(p[2]))
    return last


def diagnose(res, param):
    """Check_stoker.py と同じ量。res・param は HERE からの名前。"""
    res, param = os.path.join(HERE, res), os.path.join(HERE, param)
    nx, ny = int(read_namelist_value(param, 'nx', 0)), int(read_namelist_value(param, 'ny', 0))
    lx = read_namelist_value(param, 'lx', 0.0)
    dx, x0 = lx / nx, lx / 2
    k, t = last_output(res)
    H = np.loadtxt(os.path.join(res, 'H%04d.txt' % k), ndmin=2)
    U = np.loadtxt(os.path.join(res, 'u%04d.txt' % k), ndmin=2)
    h, u = H[ny // 2], U[ny // 2]
    xs = (np.arange(nx) + 0.5) * dx
    ana = np.array([stoker_profile(x, t, x0, HL, HR, HM, UM, S) for x in xs])
    hc = 0.5 * (HM + HR)
    xb = np.nan
    for i in range(nx - 1, 0, -1):
        if h[i] < hc <= h[i - 1]:
            xb = xs[i - 1] + (h[i - 1] - hc) / (h[i - 1] - h[i]) * dx
            break
    xa, xb_ana = x0 + (UM - CM) * t, x0 + S * t
    sel = (xs >= xa + 0.25 * (xb_ana - xa)) & (xs <= xa + 0.75 * (xb_ana - xa))
    over = np.max(h[(xs > xa + 5 * dx) & (xs < xb_ana)] - HM)
    return dict(x=xs, h=h, u=u, h_ana=ana[:, 0], u_ana=ana[:, 1], t=t,
                bore=100.0 * (xb - xb_ana) / (S * t), hm=100.0 * (h[sel].mean() / HM - 1),
                um=100.0 * (u[sel].mean() / UM - 1), over=over,
                l1h=np.abs(h - ana[:, 0]).sum() / np.abs(ana[:, 0]).sum(),
                l1u=np.abs(u - ana[:, 1]).sum() / np.abs(ana[:, 1]).sum(),
                spread=np.max(H.max(axis=0) - H.min(axis=0)))


NUMRE = re.compile(r'^[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eEdD][+-]?[0-9]+)?$')


def quantum(s):
    """印字の最終桁 1 つ分の大きさ(Compare_ref.sh の tokquantum と同じ)。"""
    t = re.sub('[dD]', 'e', s)
    ex, mant = 0, t
    if 'e' in t:
        mant, ex = t.split('e')[0], int(t.split('e')[1])
    d = len(mant) - mant.index('.') - 1 if '.' in mant else 0
    return 10.0 ** (ex - d)


def compare(cur, ref):
    """列ごとの、reference との差の最大(最終桁の個数)。文字列の不一致・行数の違いは inf。"""
    a = [ln.split() for ln in open(ref)]
    b = [ln.split() for ln in open(cur)]
    if len(a) != len(b):
        return {c: np.inf for c in COLS}, False
    worst = {}
    for ra, rb in zip(a, b):
        if len(ra) != len(rb):
            return {c: np.inf for c in COLS}, False
        for i, (x, y) in enumerate(zip(ra, rb), 1):
            if i in SKIPCOLS:
                continue
            gx, gy = x.rstrip('%').rstrip(','), y.rstrip('%').rstrip(',')
            if NUMRE.match(gx) and NUMRE.match(gy):
                q = min(quantum(gx), quantum(gy))
                nq = int(abs(float(gx.replace('d', 'e')) - float(gy.replace('d', 'e'))) / q + 0.5)
            else:
                nq = 0 if x == y else np.inf
            worst[i] = max(worst.get(i, 0), nq)
    return worst, open(cur, 'rb').read() == open(ref, 'rb').read()


def setup():
    fig = F.plt.figure(figsize=(11.0, 7.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.05], width_ratios=[1.0, 1.0, 0.95], hspace=0.38, wspace=0.3)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, :2])
    gc = gs[1, 2].subgridspec(1, 2, wspace=0.15)
    c1, c2 = fig.add_subplot(gc[0, 0]), fig.add_subplot(gc[0, 1])
    t = TT
    xr_head = X0 - CL * t                   # 希薄波の先端
    xr_tail = X0 + (UM - CM) * t            # 希薄波の後端
    xbore = X0 + S * t

    # (a) 平面
    F.rect(a, 0, 0, X0, LY, '#7fb2ea', zorder=0)
    F.rect(a, X0, 0, LX - X0, LY, F.WATER, zorder=0)
    for x0, y0, x1, y1 in ((0, 0, LX, 0), (LX, 0, LX, LY), (LX, LY, 0, LY), (0, LY, 0, 0)):
        a.plot([x0, x1], [y0, y1], color=F.WALL, lw=3.0, solid_capstyle='projecting', zorder=4)
    a.plot([0, LX], [LY / 2, LY / 2], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=3)
    a.plot([X0, X0], [0, LY], color=F.WALL, lw=1.2, ls=(0, (6, 3)), zorder=3)
    for xv, lab in ((xr_head, T('希薄波の先端\n%.0f m' % xr_head, 'rarefaction head\n%.0f m' % xr_head)),
                    (xbore, T('段波\n%.1f m' % xbore, 'bore\n%.1f m' % xbore))):
        a.plot([xv, xv], [0, LY], color=F.THEORY, lw=0.9, ls=(0, (1.5, 2)), zorder=3)
        F.label(a, xv, LY * 0.80, lab, ha='center', va='center')
    F.label(a, X0 / 2, LY * 0.25, T('初期水深 hl = %.0f m' % HL, 'initial depth hl = %.0f m' % HL), ha='center')
    F.label(a, X0 + (LX - X0) / 2, LY * 0.25, T('初期水深 hr = %.0f m' % HR, 'initial depth hr = %.0f m' % HR),
            ha='center')
    F.label(a, X0 + 8, LY * 0.08, T('ダムの位置 x = %.0f m(t = 0 に消える)' % X0,
                                    'dam at x = %.0f m (removed at t = 0)' % X0), ha='left', va='center')
    F.label(a, 20, LY / 2 + 8, T('中央の行(図 2 の断面・Stoker と比べる行)', 'middle row (Figure 2; compared with Stoker)'),
            ha='left', va='bottom')
    F.label(a, LX - 20, LY - 18, T('%d × %d セル、Δx = Δy = %.0f m' % (NX, NY, DX), '%d × %d cells, Δx = Δy = %.0f m'
                                   % (NX, NY, DX)), ha='right', va='top')
    F.label(a, LX - 20, LY * 0.62, T('点線: t = %.0f s の解析解の位置' % t, 'dotted: analytical solution at t = %.0f s' % t),
            ha='right', va='center')
    a.set_xlim(-10, LX + 10)
    a.set_ylim(-10, LY + 10)
    a.set_aspect('equal')
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面 %.0f m × %.0f m(4 辺とも壁、平らで摩擦なし)' % (LX, LY),
                  '(a) Plan, %.0f m × %.0f m (walls on all 4 sides, flat, no friction)' % (LX, LY)))

    # (b) 縦断: 初期と解析解(t = TT)
    xs = (np.arange(NX) + 0.5) * DX
    h0 = np.where(xs < X0, HL, HR)
    F.section(b, xs, np.zeros(NX), h0, zmin=-0.8, cells=False)
    ha = np.array([stoker_profile(x, t, X0, HL, HR, HM, UM, S)[0] for x in xs])
    b.plot(xs, ha, color=F.THEORY, lw=1.4, ls=(0, (4, 2)), zorder=6)
    for xw in (0.0, LX):
        b.plot([xw, xw], [-0.8, 11.5], color=F.WALL, lw=3.0, solid_capstyle='butt', zorder=7)
    F.dim(b, (60, 0), (60, HL), 'hl = %.0f m' % HL)
    F.dim(b, (930, 0), (930, HR), '')
    F.label(b, 915, HR / 2, 'hr = %.0f m' % HR, ha='right', va='center')
    F.label(b, 360, 6.3, T('希薄波', 'rarefaction'), ha='center', va='center')
    F.label(b, 660, HM - 0.35, T('中間状態\nhm = %.3f m、um = %.3f m/s' % (HM, UM), 'middle state\nhm = %.3f m, um = %.3f m/s'
                                 % (HM, UM)), ha='center', va='top')
    F.label(b, xbore + 6, 6.5, T('段波 s = %.3f m/s' % S, 'bore s = %.3f m/s' % S), ha='left', va='center')
    b.annotate('', xy=(xbore + 1, 4.3), xytext=(xbore + 25, 6.2),
               arrowprops=dict(arrowstyle='-|>', color=F.TEXT2, lw=0.8, mutation_scale=8))
    b.plot([], [], color=F.THEORY, lw=1.4, ls=(0, (4, 2)), label=T('Stoker の解析解(t = %.0f s)' % t,
                                                                   'Stoker analytical solution (t = %.0f s)' % t))
    b.plot([], [], color=F.WATER_LINE, lw=1.2, label=T('初期の水面(t = 0)', 'initial water surface (t = 0)'))
    b.legend(loc='upper right')
    b.set_xlim(-15, LX + 15)
    b.set_ylim(-0.8, 11.5)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('水位 (m)', 'water level (m)'))
    b.set_title(T('(b) 中央の行の縦断', '(b) Long section along the middle row'))

    # (c) Make_incised.py の水路の横断(上流側、水深 10 m)
    for ax, ny, ch, title in ((c1, 5, [2], T('1 セル幅(ny = 5)', '1 cell (ny = 5)')),
                              (c2, 6, [2, 3], T('2 セル幅(ny = 6)', '2 cells (ny = 6)'))):
        yc = (np.arange(ny) + 0.5) * DX
        zb = np.array([0.0 if j in ch else 20.0 for j in range(ny)])
        eta = np.where(zb == 0.0, HL, zb)
        F.section(ax, yc, zb, eta, zmin=-1.0, cells=True, ground=F.HIGH)
        ax.axhline(12.0, color=F.TEXT2, lw=0.7, ls=(0, (3, 2)))
        ax.set_xlim(0, ny * DX)
        ax.set_ylim(-1.0, 22.5)
        ax.set_xticks(np.arange(0, ny * DX + 0.1, 2))
        ax.set_xlabel('y (m)')
        ax.set_title(title, fontsize=9)
    c1.set_ylabel(T('標高・水位 (m)', 'elevation, water level (m)'))
    c2.set_yticklabels([])
    F.note(c1, 0.3, 12.6, T('z = 12 m', 'z = 12 m'), ha='left', va='bottom', color=F.TEXT)
    F.note(c1, 0.3, 21.8, T('堤内地 z = 20 m', 'land z = 20 m'), ha='left', va='top', color=F.TEXT)
    c1.text(0.0, 1.13, T('(c) 水路の横断', '(c) Channel cross-sections'), transform=c1.transAxes, fontsize=10,
            ha='left', va='bottom', color=F.TEXT)
    F.save(fig, 'setup.webp')


def profile():
    runs = [('result', 'param.txt', T('スキーム 3(既定。param.txt)', 'scheme 3 (default; param.txt)'), '-'),
            ('result_scheme1', 'param_scheme1.txt', T('スキーム 1(旧既定。非保存形)', 'scheme 1 (former default; '
                                                       'non-conservative)'), '-'),
            ('result_dyn_s3', 'param_dyn_s3.txt', T('スキーム 3 + 振り替え 2', 'scheme 3 + reassignment 2'), (0, (4, 2))),
            ('result_dyn_s1', 'param_dyn_s1.txt', T('スキーム 1 + 振り替え 2', 'scheme 1 + reassignment 2'), (0, (4, 2)))]
    found = []
    for k, (res, par, lab, ls) in enumerate(runs):
        if os.path.isfile(os.path.join(HERE, res, 'FILENUMBER.csv')):
            found.append((diagnose(res, par), lab, F.SERIES[k], ls, res))
    base = found[0][0]
    fig = F.plt.figure(figsize=(11.0, 8.8))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.0, 1.05], hspace=0.42, wspace=0.22)
    a, b = fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, :])
    c, d = fig.add_subplot(gs[2, 0]), fig.add_subplot(gs[2, 1])
    for ax, key, ylab in ((a, 'h', T('水深 h (m)', 'depth h (m)')), (b, 'u', T('流速 u (m/s)', 'velocity u (m/s)')),
                          (c, 'h', T('水深 h (m)', 'depth h (m)'))):
        ax.plot(base['x'], base[key + '_ana'], color=F.THEORY, lw=1.8, label=T('Stoker の解析解', 'Stoker analytical '
                                                                               'solution'), zorder=5)
        for dd, lab, col, ls, _ in found:
            ax.plot(dd['x'], dd[key], color=col, lw=1.2, ls=ls, label=lab, zorder=6 if ls == '-' else 7)
        ax.set_ylabel(ylab)
        F.grid(ax)
    a.set_xlim(150, 850)
    b.set_xlim(150, 850)
    a.set_title(T('(a) t = %.0f s の中央の行の水深' % base['t'], '(a) Depth along the middle row at t = %.0f s' % base['t']))
    b.set_title(T('(b) 流速', '(b) Velocity'))
    b.set_xlabel('x (m)')
    a.legend(loc='upper left', bbox_to_anchor=(0.47, 1.0), ncol=1)
    c.set_xlim(640, 840)
    c.set_ylim(0.5, 7.5)
    c.set_xlabel('x (m)')
    c.set_title(T('(c) 段波の付近の拡大', '(c) Close-up of the bore'))

    # (d) 判定: reference/Log.txt との差
    worst, same = compare(os.path.join(HERE, 'result', 'Log.txt'), os.path.join(HERE, 'reference', 'Log.txt'))
    xs = np.arange(len(COLS))
    F.band(d, -0.5, ULP + 0.5, label=T('許容(差 0 だけ。ULP = %d)' % ULP, 'tolerance (no difference; ULP = %d)' % ULP))
    d.plot(xs, [worst.get(k, 0) for k in COLS], ls='none', marker='o', ms=6, color=F.SERIES[0], mec='white',
           label=T('計算(param.txt)', 'run (param.txt)'), zorder=5)
    d.set_xticks(xs)
    d.set_xticklabels(list(COLS.values()), rotation=35, ha='right')
    d.set_ylim(-0.5, 3.0)
    d.set_yticks([0, 1, 2, 3])
    d.set_ylabel(T('差の最大(最終桁の個数)', 'largest difference (last digits)'))
    d.set_title(T('(d) Log.txt の reference との差(判定)', '(d) Log.txt against the reference (check)'))
    d.legend(loc='upper right')
    F.grid(d, axis='y')
    F.save(fig, 'profile.webp')
    print('analytic: hm %.4f m, um %.4f m/s, s %.4f m/s, bore %.2f m, rarefaction head %.1f m' %
          (HM, UM, S, X0 + S * base['t'], X0 - CL * base['t']))
    for dd, lab, col, ls, res in found:
        print('%-15s bore %+6.2f%%  hm %+6.2f%%  um %+6.2f%%  over %+.4f m  L1 h %.4f u %.4f  row spread %.3f m'
              % (res, dd['bore'], dd['hm'], dd['um'], dd['over'], dd['l1h'], dd['l1u'], dd['spread']))
    print('result/Log.txt vs reference: identical %s, largest nq per column %s' % (same, worst))


def incised():
    geoms = [('m1', T('1 セル\nマスク壁', '1 cell\nmask wall')), ('ch1', T('1 セル\n掘込\nz = 20', '1 cell\nincised\nz = 20')),
             ('ch1z12', T('1 セル\n掘込\nz = 12', '1 cell\nincised\nz = 12')),
             ('m2', T('2 セル\nマスク壁', '2 cells\nmask wall')), ('ch2', T('2 セル\n掘込\nz = 20', '2 cells\nincised\nz = 20')),
             ('ch2z12', T('2 セル\n掘込\nz = 12', '2 cells\nincised\nz = 12'))]
    combos = [(1, 0, T('スキーム 1', 'scheme 1')), (1, 2, T('スキーム 1 + 振り替え 2', 'scheme 1 + reassignment 2')),
              (3, 0, T('スキーム 3', 'scheme 3')), (3, 2, T('スキーム 3 + 振り替え 2', 'scheme 3 + reassignment 2'))]
    vals, same_cap = {}, True
    for g, _ in geoms:
        for s, dyn, _ in combos:
            tag = '%s_s%d_d%d' % (g, s, dyn)
            if not os.path.isfile(os.path.join(HERE, 'result_' + tag, 'FILENUMBER.csv')):
                continue
            dd = diagnose('result_' + tag, 'param_%s.txt' % tag)
            vals[(g, s, dyn)] = (dd['bore'], dd['over'])
            if os.path.isfile(os.path.join(HERE, 'result_%s_c1' % tag, 'FILENUMBER.csv')):
                dc = diagnose('result_%s_c1' % tag, 'param_%s_c1.txt' % tag)
                same_cap &= (round(dc['bore'], 2), round(dc['over'], 4)) == (round(dd['bore'], 2), round(dd['over'], 4))
    if not vals:
        print('result_m1_s1_d0/ and the like are missing (incised.webp is not drawn; see Make_incised.py in "How to run" of the README)')
        return
    wide = {}
    for res, par, s in (('result', 'param.txt', 3), ('result_scheme1', 'param_scheme1.txt', 1)):
        if os.path.isfile(os.path.join(HERE, res, 'FILENUMBER.csv')):
            dd = diagnose(res, par)
            wide[s] = (dd['bore'], dd['over'])
    fig, axes = F.figure(1, 2, width=11.0, height=4.2)
    w = 0.2
    xs = np.arange(len(geoms))
    for k, (s, dyn, lab) in enumerate(combos):
        for ax, col in zip(axes, (0, 1)):
            v = [vals.get((g, s, dyn), (np.nan, np.nan))[col] for g, _ in geoms]
            ax.bar(xs + (k - 1.5) * w, v, w * 0.92, color=F.SERIES[k], label=lab, zorder=3)
    for ax, col in zip(axes, (0, 1)):
        for s, ls, lab in ((3, (0, (4, 2)), T('広い水路のスキーム 3(図 2)', 'wide channel, scheme 3 (Figure 2)')),
                           (1, (0, (1, 1.5)), T('広い水路のスキーム 1(図 2)', 'wide channel, scheme 1 (Figure 2)'))):
            if s in wide:
                ax.axhline(wide[s][col], color=F.TEXT, lw=1.0, ls=ls, zorder=4, label=lab)
        ax.set_xticks(xs)
        ax.set_xticklabels([lab for _, lab in geoms], fontsize=8)
        ax.set_xlim(-0.6, len(geoms) - 0.4)
        F.grid(ax, axis='y')
    axes[0].axhline(0.0, color=F.TEXT2, lw=0.6)
    axes[0].set_ylabel(T('段波の位置の誤差(進んだ距離に対する %)', 'bore position error (% of the distance travelled)'))
    axes[1].set_ylabel(T('段波の背後の越え高さ h − hm (m)', 'overshoot behind the bore h − hm (m)'))
    axes[0].set_title(T('(a) 段波の位置', '(a) Position of the bore'))
    axes[1].set_title(T('(b) 段波の背後の越え高さ', '(b) Overshoot behind the bore'))
    axes[0].legend(loc='lower right', fontsize=7.5)
    fig.tight_layout()
    F.save(fig, 'incised.webp')
    print('incised (bore %%, overshoot m); f_dry_head_cap = 1 identical to the default: %s' % same_cap)
    for g, _ in geoms:
        print('  %-7s' % g, '  '.join('s%d d%d %+7.2f%% %6.3f' % (s, dyn, *vals.get((g, s, dyn), (np.nan, np.nan)))
                                       for s, dyn, _ in combos))


if __name__ == '__main__':
    setup()
    if os.path.isfile(os.path.join(HERE, 'result', 'FILENUMBER.csv')):
        profile()
        incised()
    else:
        print('result/ is missing; run ./Run.sh first (only the setup figure was drawn)')
