#!/usr/bin/env python3
"""test/wave の図: 静水に立てた水の山の拡がり(回帰テストの基準ケース)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/profile.webp・figs/map.webp・figs/log.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt の値(領域・格子・初期水深・時間刻み)と、user_initial.f90 の initial_wave_hump の
式(高さ HUMP_A、半径 HUMP_R のコサイン形)から描く。結果の図は ./Run.sh の結果(result/ の水位 E・
水深 H のテキストと Log.txt)と reference/Log.txt を読む。log.webp の (f) は Compare_ref.sh と同じ
規則(印字の最終桁を単位にした差。全列を比べ、差 0 だけが合格)で reference との差を数える。
result_cap/(手で回す ./encflow param_cap.txt の結果)があれば、profile.webp と log.webp に重ねる。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

G = 9.8                  # 重力加速度(ENCflow の値)
HUMP_A, HUMP_R = 1.0, 15.0   # initial_wave_hump: η = hh (1 + cos(2π r / ll))、hh = 0.5、ll = 30
FRONT = 0.01             # 波面の判定: 水位が静水 + 1 cm を超える最外点
ULP, SKIPCOLS = 0, ()    # Compare_ref.sh の既定(Run.sh は変えない): 差 0 だけが合格、除く列なし
COLS = {2: 'progress', 3: 'S', 4: 'Runge', 5: 'ex_flux', 6: 'Cn_max', 7: 'h_max', 8: 'V_max', 9: 'Q_max'}


def param(name, path=os.path.join(HERE, 'param.txt')):
    """param.txt の `name = 値`(コメントの行を除く)を数で返す。"""
    for line in open(path):
        s = line.split('!')[0].strip()
        m = re.match(r'%s\s*=\s*([-+0-9.eEdD]+)' % name, s)
        if m:
            return float(m.group(1).replace('d', 'e').replace('D', 'e'))
    raise KeyError(name)


LX, NX = param('lx'), int(param('nx'))
H0, DT, TT, PD = param('h0'), param('dt'), param('tt'), param('p_diagratio')
DX = LX / NX
XC = (np.arange(NX) + 0.5) * DX
C0 = np.sqrt(G * H0)     # 静水の長波の速さ


def hump(r):
    return np.where(r < HUMP_R, 0.5 * HUMP_A * (1.0 + np.cos(np.pi * r / HUMP_R)), 0.0)


def load(name, d='result'):
    return np.loadtxt(os.path.join(HERE, d, name))


def read_log(path):
    """Log.txt → 列: 秒, S, Runge (%), Cn_max, h_max, V_max, Q_max"""
    rows = []
    for line in open(path):
        f = line.split()
        if len(f) < 9 or ':' not in f[0]:
            continue
        hh, mm, ss = f[0].split(':')
        rows.append([int(hh) * 3600 + int(mm) * 60 + float(ss), float(f[2]), float(f[3].rstrip('%')),
                     float(f[5]), float(f[6]), float(f[7]), float(f[8])])
    return np.array(rows)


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
    """列ごとの、reference との差の最大(最終桁の個数 nq)。文字列の不一致・行数の違いは inf。"""
    a = [ln.split() for ln in open(ref)]
    b = [ln.split() for ln in open(cur)]
    worst = {}
    if len(a) != len(b):
        return {c: np.inf for c in COLS}, False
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


def front_radius(d='result'):
    """中央の行で、水位が静水 + FRONT を超える最外点の半径(両側の平均)。t = 0, 1, ...。"""
    jc = NX // 2
    tf, rf = [], []
    for n in range(int(TT) + 1):
        e = load('E%04d.txt' % n, d)[jc]
        idx = np.where(e > H0 + FRONT)[0]
        if len(idx):
            tf.append(float(n))
            rf.append(0.5 * (XC[idx[-1]] - XC[idx[0]]))
    return np.array(tf), np.array(rf)


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.45, 0.68], wspace=0.26)
    a, b, c = (fig.add_subplot(gs[0, k]) for k in range(3))

    # (a) 平面: 水槽・水の山・中央の行
    F.rect(a, 0, 0, LX, LX, F.WATER, zorder=0)
    xx, yy = np.meshgrid(np.linspace(0, LX, 401), np.linspace(0, LX, 401))
    eta = hump(np.hypot(xx - LX / 2, yy - LX / 2))
    a.contourf(xx, yy, eta, levels=[0.01, 0.25, 0.5, 0.75, 1.0], colors=['#8fbfef', '#6aa7e8', '#468fe2', '#257de0'],
               zorder=1)
    a.contour(xx, yy, eta, levels=[0.25, 0.5, 0.75], colors='white', linewidths=0.5, zorder=2)
    for x0, y0, x1, y1 in ((0, 0, LX, 0), (LX, 0, LX, LX), (LX, LX, 0, LX), (0, LX, 0, 0)):
        a.plot([x0, x1], [y0, y1], color=F.WALL, lw=3.0, solid_capstyle='projecting', zorder=4)
    a.plot([0, LX], [LX / 2, LX / 2], color=F.TEXT2, lw=0.9, ls=(0, (4, 2)), zorder=3)
    F.label(a, 3, LX / 2 + 2, T('中央の行\n(図 2 の断面)', 'middle row\n(Figure 2)'), ha='left', va='bottom')
    F.dim(a, (LX / 2, LX / 2), (LX / 2 + HUMP_R * np.cos(np.pi / 4), LX / 2 - HUMP_R * np.sin(np.pi / 4)), '')
    F.label(a, LX / 2 + 11, LX / 2 - 15, 'R = %.0f m' % HUMP_R, ha='left', va='top')
    F.label(a, 3, LX - 3, T('4 辺とも不透過の壁', 'closed walls on all 4 sides'), ha='left', va='top')
    F.label(a, 3, 3, T('%d × %d セル、Δx = Δy = %.2f m' % (NX, NX, DX), '%d × %d cells, Δx = Δy = %.2f m' % (NX, NX, DX)),
            ha='left', va='bottom')
    a.set_xlim(-2, LX + 2)
    a.set_ylim(-2, LX + 2)
    a.set_aspect('equal')
    a.set_xticks([0, 50, 100])
    a.set_yticks([0, 50, 100])
    a.set_xlabel('x (m)')
    a.set_ylabel('y (m)')
    a.set_title(T('(a) 平面 %.0f m × %.0f m' % (LX, LX), '(a) Plan, %.0f m × %.0f m' % (LX, LX)))

    # (b) 中央の行の断面(初期)
    e0 = H0 + hump(np.abs(XC - LX / 2))
    F.section(b, XC, np.zeros_like(XC), e0, zmin=-0.35, cells=False)
    for xw in (0.0, LX):
        b.plot([xw, xw], [-0.35, 2.45], color=F.WALL, lw=3.0, solid_capstyle='butt', zorder=5)
    F.dim(b, (12, 0), (12, H0), T('h₀ = %.0f m' % H0, 'h₀ = %.0f m' % H0))
    F.dim(b, (LX / 2, H0), (LX / 2, H0 + HUMP_A), T('a = %.0f m' % HUMP_A, 'a = %.0f m' % HUMP_A), offset=(0, 0))
    F.dim(b, (LX / 2 - HUMP_R, 0.55), (LX / 2 + HUMP_R, 0.55), '2R = %.0f m' % (2 * HUMP_R))
    for xr in (LX / 2 - HUMP_R, LX / 2 + HUMP_R):
        b.plot([xr, xr], [0.45, H0], color=F.TEXT2, lw=0.6, ls=(0, (2, 2)), zorder=4)
    F.label(b, 80, 1.25, T('静水(流速 0)', 'still water (velocity 0)'), ha='center', va='bottom')
    F.label(b, LX - 4, -0.18, T('平らな底 z = 0、粗度 n = 0', 'flat bed z = 0, roughness n = 0'), ha='right', va='center')
    F.note(b, 3, 2.3, T('水の山(r < R)\nη = (a/2)(1 + cos(πr/R))', 'water hump (r < R)\nη = (a/2)(1 + cos(πr/R))'),
           ha='left', va='top', color=F.TEXT)
    b.set_xlim(-3, LX + 3)
    b.set_ylim(-0.35, 2.45)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高・水位 (m)', 'elevation, water level (m)'))
    b.set_title(T('(b) 中央の行の断面(t = 0)', '(b) Section along the middle row (t = 0)'))

    # (c) ENC 格子の 8 方向の交換
    for q in range(3):
        for r in range(3):
            F.rect(c, q, r, 1, 1, F.WATER if (q, r) == (1, 1) else '#eef5fd', ec=F.TEXT2, lw=0.6)
    F.links(c, 1.5, 1.5, d=1.0)
    F.note(c, 1.5, -0.12,
           T('ENC 格子は、辺で接する 4 つと\n角で接する 4 つの隣と\n水をやり取りする\n(p_diagratio = %.3f)' % PD,
             'The ENC grid exchanges water\nwith the 4 neighbours across sides\nand the 4 across corners\n'
             '(p_diagratio = %.3f)' % PD), ha='center', va='top', color=F.TEXT)
    c.set_xlim(-0.15, 3.15)
    c.set_ylim(-1.75, 3.1)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 1 つのセルの 8 方向', '(c) The 8 directions of a cell'))
    F.save(fig, 'setup.webp')


def profile(cap):
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.0, gridspec_kw=dict(width_ratios=[1.45, 1.0]))
    jc = NX // 2
    for k, n in enumerate((0, 1, 2, 4, 8)):
        a.plot(XC, load('E%04d.txt' % n)[jc], color=F.SERIES[k], lw=1.2, label='t = %d s' % n)
    if cap:
        a.plot(XC, load('E%04d.txt' % int(TT), 'result_cap')[jc], color=F.SERIES[5], lw=1.0, ls=(0, (1.5, 1.5)),
               label=T('t = %d s、f_dry_head_cap = 1' % TT, 't = %d s, f_dry_head_cap = 1' % TT))
    a.axhline(H0, color=F.TEXT2, lw=0.6, zorder=0)
    a.set_xlim(0, LX)
    a.set_ylim(0.6, 2.1)
    a.set_xlabel('x (m)')
    a.set_ylabel(T('水位 e = z + h (m)', 'water level e = z + h (m)'))
    a.set_title(T('(a) 中央の行(y = %.0f m)の水位' % (LX / 2), '(a) Water level along the middle row (y = %.0f m)'
                  % (LX / 2)))
    a.legend(ncol=1, loc='upper left')
    F.grid(a)

    # (b) t = TT の 0° と 45° の断面(等方性)と、静水の長波の速さで進んだ波面
    e8 = load('E%04d.txt' % int(TT))
    ic = NX // 2
    r0 = np.arange(NX - ic) * DX
    e0deg = e8[jc, ic:]
    m = np.arange(min(NX - ic, jc + 1))
    rd = m * DX * np.sqrt(2.0)
    e45 = e8[jc - m, ic + m]
    tf, rf = front_radius()
    b.plot(r0, e0deg, color=F.SERIES[0], lw=1.3, label=T('0°(東向き)', '0° (east)'))
    b.plot(rd, e45, color=F.SERIES[1], lw=1.1, ls=(0, (4, 1.5)), label=T('45°(北東向き)', '45° (north-east)'))
    rth = rf[0] + C0 * TT
    b.axvline(rth, color=F.THEORY, lw=1.0, ls=(0, (2, 2)))
    F.note(b, rth + 0.4, 1.235, T('r_f(0) + √(g h₀) t\n= %.1f m' % rth, 'r_f(0) + √(g h₀) t\n= %.1f m' % rth),
           ha='left', va='top', color=F.TEXT)
    b.axhline(H0, color=F.TEXT2, lw=0.6, zorder=0)
    b.set_xlim(20, 50)
    b.set_ylim(0.82, 1.25)
    b.set_xlabel(T('中心からの距離 r (m)', 'distance from the centre r (m)'))
    b.set_ylabel(T('水位 e (m)', 'water level e (m)'))
    b.set_title(T('(b) t = %d s の向きによる違い' % TT, '(b) t = %d s, two directions' % TT))
    b.legend(loc='lower left')
    F.grid(b)
    fig.tight_layout()
    F.save(fig, 'profile.webp')
    k = np.argmax(e0deg)
    kd = np.argmax(e45)
    dd = np.interp(r0, rd, e45) - e0deg
    sel = r0 < 45
    print('crest t=%g: 0deg %.4f m at r = %.2f m, 45deg %.4f m at r = %.2f m; max |e45 - e0| (r < 45) = %.4f m at r = %.2f'
          % (TT, e0deg[k], r0[k], e45[kd], rd[kd], np.abs(dd[sel]).max(), r0[sel][np.argmax(np.abs(dd[sel]))]))


def maps():
    fig, ax = F.figure(1, 3, width=11.0, height=3.6)
    norm = F.matplotlib.colors.TwoSlopeNorm(vmin=0.6, vcenter=H0, vmax=1.4)
    for a, (name, title) in zip(ax[:2], (('E0002.txt', T('(a) 水位 e、t = 2 s', '(a) Water level e, t = 2 s')),
                                         ('E%04d.txt' % int(TT), T('(b) 水位 e、t = %d s' % TT,
                                                                   '(b) Water level e, t = %d s' % TT)))):
        im = a.imshow(load(name), origin='upper', extent=(0, LX, 0, LX), cmap='RdBu_r', norm=norm,
                      interpolation='nearest')
        a.set_title(title)
        cb = fig.colorbar(im, ax=a, shrink=0.85, pad=0.08)
        cb.set_label('m')
        cb.outline.set_visible(False)
    h9 = load('H9999.txt')
    im = ax[2].imshow(h9, origin='upper', extent=(0, LX, 0, LX), cmap='Blues', vmin=H0, vmax=H0 + HUMP_A,
                      interpolation='nearest')
    ax[2].set_title(T('(c) 期間の最大水深 H9999', '(c) Largest depth, H9999'))
    cb = fig.colorbar(im, ax=ax[2], shrink=0.85, pad=0.08)
    cb.set_label('m')
    cb.outline.set_visible(False)
    for a in ax:
        a.set_xlabel('x (m)')
        a.set_ylabel('y (m)')
        a.set_xticks([0, 50, 100])
        a.set_yticks([0, 50, 100])
    fig.tight_layout()
    F.save(fig, 'map.webp')
    jc = NX // 2
    print('H9999 max %.4f, corner %.4f, middle row at x = 25 m %.4f' % (h9.max(), h9[0, 0], h9[jc, int(25 / DX)]))


def logs(cap):
    lg = read_log(os.path.join(HERE, 'result', 'Log.txt'))
    rg = read_log(os.path.join(HERE, 'reference', 'Log.txt'))
    tf, rf = front_radius()
    fig, ax = F.figure(2, 3, width=11.0, height=6.2)
    ax = ax.ravel()

    a = ax[0]
    a.plot(tf, rf, color=F.SERIES[0], lw=1.2, marker='o', ms=4, label=T('計算(静水 + 1 cm の最外点)',
                                                                     'run (outermost 1 cm above still water)'))
    a.plot(tf, rf[0] + C0 * tf, color=F.THEORY, lw=1.0, ls=(0, (4, 2)), label='r_f(0) + √(g h₀) t')
    a.set_xlabel('t (s)')
    a.set_ylabel('r_f (m)')
    a.set_title(T('(a) 波面の半径', '(a) Radius of the wave front'))
    a.legend(loc='upper left')
    F.grid(a)

    for a, col, name, unit in ((ax[1], 4, 'h_max', ' (m)'), (ax[2], 5, 'V_max', ' (m/s)'), (ax[3], 3, 'Cn_max', ''),
                               (ax[4], 2, 'Runge', ' (%)')):
        a.plot(lg[:, 0], lg[:, col], color=F.SERIES[0], lw=1.3, label=T('計算', 'run'))
        a.plot(rg[:, 0], rg[:, col], ls='none', marker='o', ms=4.5, mfc='none', mec=F.SERIES[1], mew=1.0,
               label='reference')
        a.set_xlabel('t (s)')
        a.set_ylabel(name + unit)
        a.legend(loc='best')
        F.grid(a)
    ax[1].set_title(T('(b) 最大水深 h_max', '(b) Largest depth h_max'))
    ax[2].set_title(T('(c) 最大流速 V_max', '(c) Largest velocity V_max'))
    ax[3].set_title(T('(d) 最大クーラン数 Cn_max', '(d) Largest Courant number Cn_max'))
    ax[3].set_ylim(0.7, 1.0)
    ax[4].set_title(T('(e) 適応 RK の適用率', '(e) Adaptive RK rate'))

    # (f) 判定: reference との差(列ごとの最大。印字の最終桁の個数)
    a = ax[5]
    names = list(COLS.values())
    xs = np.arange(len(COLS))
    runs = [('result', T('計算(param.txt)', 'run (param.txt)'), F.SERIES[0], 'o')]
    if cap:
        runs.append(('result_cap', 'param_cap.txt', F.SERIES[1], 'D'))
    F.band(a, -0.5, ULP + 0.5, label=T('許容(差 0 だけ。ULP = %d)' % ULP, 'tolerance (no difference; ULP = %d)' % ULP))
    out = {}
    for k, (d, lab, col, mk) in enumerate(runs):
        worst, same = compare(os.path.join(HERE, d, 'Log.txt'), os.path.join(HERE, 'reference', 'Log.txt'))
        v = np.array([worst.get(c, 0) for c in COLS], float)
        a.plot(xs + (k - 0.5 * (len(runs) - 1)) * 0.18, v, ls='none', marker=mk, ms=6, color=col, mec='white',
               label=lab, zorder=5)
        out[d] = (worst, same)
    a.set_xticks(xs)
    a.set_xticklabels(names, rotation=35, ha='right')
    a.set_ylim(-0.5, 3.0)
    a.set_yticks([0, 1, 2, 3])
    a.set_ylabel(T('差の最大(最終桁の個数)', 'largest difference (last digits)'))
    a.set_title(T('(f) reference との差(判定)', '(f) Difference from the reference (check)'))
    a.legend(loc='upper right')
    F.grid(a, axis='y')
    fig.tight_layout()
    F.save(fig, 'log.webp')

    print('front radius r_f (m) at t = 0..%d s:' % TT, ' '.join('%.2f' % r for r in rf))
    print('mean front speed (1-%d s) %.3f m/s; sqrt(g h0) = %.3f m/s' % (TT, (rf[-1] - rf[1]) / (tf[-1] - tf[1]), C0))
    print('S: %.14f .. %.14f (%d rows)' % (lg[:, 1].min(), lg[:, 1].max(), len(lg)))
    print('h_max(0) %.4f, min %.4f at %.1f s, end %.4f; V_max peak %.4f at %.1f s; Cn_max peak %.4f at %.1f s; '
          'Runge end %.1f %%' % (lg[0, 4], lg[:, 4].min(), lg[lg[:, 4].argmin(), 0], lg[-1, 4], lg[:, 5].max(),
                                 lg[lg[:, 5].argmax(), 0], lg[:, 3].max(), lg[lg[:, 3].argmax(), 0], lg[-1, 2]))
    for d, (worst, same) in out.items():
        print('%s/Log.txt vs reference: identical %s, largest nq per column %s' % (d, same, worst))


if __name__ == '__main__':
    setup()
    if os.path.isfile(os.path.join(HERE, 'result', 'Log.txt')):
        cap = os.path.isfile(os.path.join(HERE, 'result_cap', 'Log.txt'))
        profile(cap)
        maps()
        logs(cap)
        jc = NX // 2
        print('middle-row centre e at t = 0..%d s:' % TT,
              ' '.join('%.4f' % load('E%04d.txt' % n)[jc, NX // 2] for n in range(int(TT) + 1)))
    else:
        print('result/ is missing; run ./Run.sh first (only the setup figure was drawn)')
