#!/usr/bin/env python3
"""test/swi の図: 土壌雨量指数(気象庁の直列 3 段タンク)と、RK4 の参照解の比較。

  python3 Fig.py        → figs/setup.webp(配置)・figs/swi.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

参照解(RK4、dt = 0.5 s)は Check_swi.py の定数と関数(deriv・rain)をそのまま使う。結果の図は ./Run.sh の結果
(result/ の Swi9998・Swi9999・Swit9999 と save/swi.dat のタンクの貯留)を読む。差の内訳を見るために、
(i) 雨のランプを持たない 90 mm の矩形の雨の RK4 と、(ii) ENCflow の離散化(docs/users_guide/swi.md の手順:
雨を先に第 1 タンクへ足し、足した後の貯留で陽解法。強度は 1 分ごとの更新のステップの終わりの時刻で評価)の
Python での再現も描く(どちらも判定しない)。
"""
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

# Check_swi.py の定数と関数(結果を読む前の部分)を共有する
CK = {}
with open(os.path.join(HERE, 'Check_swi.py'), encoding='utf-8') as _f:
    exec(_f.read().split('\nresultdir = ')[0], CK)
deriv, rain_ref = CK['deriv'], CK['rain']
TT, TRAIN, TRAMP, RAIN = CK['TT'], CK['TRAIN'], CK['TRAMP'], CK['RAIN']
TOL, TOL_T = CK['TOL'], CK['TOL_T']
L1, L2, L3, L4 = CK['L1'], CK['L2'], CK['L3'], CK['L4']
A1, A2, A3, A4 = CK['A1'], CK['A2'], CK['A3'], CK['A4']
B1, B2, B3 = CK['B1'], CK['B2'], CK['B3']


def nml(key):
    with open(os.path.join(HERE, 'param.txt'), encoding='utf-8') as f:
        for line in f:
            m = re.match(r'\s*%s\s*=\s*([^!]+)' % key, line)
            if m:
                return m.group(1).strip()
    return None


DT = float(nml('dt'))
LX, LY = float(nml('lx')), float(nml('ly'))
NX, NY = int(nml('nx')), int(nml('ny'))
PRVAL = []
with open(os.path.join(HERE, 'param.txt'), encoding='utf-8') as _f:
    for _line in _f:
        _m = re.match(r'\s*prval\(1:2,\d+\)\s*=\s*([\d.]+)\s*,\s*([\d.]+)', _line)
        if _m:
            PRVAL.append((float(_m.group(1)) * 60.0, float(_m.group(2))))   # (s, mm/h)


def table(t):
    """降雨の表(線形補間。m_precip と同じ)。t は s。"""
    if t <= PRVAL[0][0]:
        return PRVAL[0][1]
    for (t0, p0), (t1, p1) in zip(PRVAL[:-1], PRVAL[1:]):
        if t < t1:
            return p0 + (t - t0) / (t1 - t0) * (p1 - p0)
    return PRVAL[-1][1]


def rk4(rain, dt=0.5):
    """Check_swi.py の reference() と同じ RK4 で、時系列(分、S1、S2、S3)を返す。"""
    dth = dt / 3600.0
    s = (0.0, 0.0, 0.0)
    t = 0.0
    out = [(0.0, 0.0, 0.0, 0.0)]
    for _ in range(int(round(TT / dt))):
        r, r2, r3 = rain(t), rain(t + dt / 2), rain(t + dt)
        k1 = deriv(*s, r)
        k2 = deriv(*(x + dth / 2 * k for x, k in zip(s, k1)), r2)
        k3 = deriv(*(x + dth / 2 * k for x, k in zip(s, k2)), r2)
        k4 = deriv(*(x + dth * k for x, k in zip(s, k3)), r3)
        s = tuple(x + dth / 6 * (a + 2 * b + 2 * c + d) for x, a, b, c, d in zip(s, k1, k2, k3, k4))
        t += dt
        out.append((t / 60.0,) + s)
    return np.array(out)


def encflow_discrete():
    """ENCflow の離散化の再現(1 ステップ = dt。強度はステップの終わりの時刻の表の値)。"""
    s1 = s2 = s3 = 0.0
    dth = DT / 3600.0
    out = [(0.0, 0.0, 0.0, 0.0)]
    for it in range(1, int(round(TT / DT)) + 1):
        s1 += table(DT * it) * DT / 3600.0
        q1 = A1 * max(s1 - L1, 0.0) + A2 * max(s1 - L2, 0.0)
        b1 = B1 * s1
        q2 = A3 * max(s2 - L3, 0.0)
        b2 = B2 * s2
        q3 = A4 * max(s3 - L4, 0.0)
        b3 = B3 * s3
        s1 = s1 - (q1 + b1) * dth
        s2 = s2 + (b1 - q2 - b2) * dth
        s3 = s3 + (b2 - q3 - b3) * dth
        out.append((DT * it / 60.0, s1, s2, s3))
    return np.array(out)


def read_rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    f.read(4)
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


def tank(ax, x0, y0, w, h, holes, name):
    """タンク 1 個(貯留は空)。holes = [(孔の高さ mm, ラベル)]。"""
    ax.plot([x0, x0, x0 + w, x0 + w], [y0 + h, y0, y0, y0 + h], color=F.WALL, lw=1.6, zorder=3)
    for hh, lab in holes:
        F.arrow(ax, (x0 + w, y0 + hh), (x0 + w + 0.55, y0 + hh), lw=1.3)
        F.label(ax, x0 + w + 0.6, y0 + hh, lab, ha='left', va='center')
        ax.plot([x0 + w - 0.06, x0 + w], [y0 + hh, y0 + hh], color=F.WALL, lw=1.0)
    F.label(ax, x0 + w / 2, y0 + h - 4, name, ha='center', va='top')


def setup():
    fig = F.plt.figure(figsize=(11.0, 4.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.55, 1.0, 0.75], wspace=0.3)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[0, 2])

    # (a) 直列 3 段タンク
    tank(a, 0.0, 60.0, 1.1, 80.0, [(L1, 'α = %.2f /h' % A1), (L2, 'α = %.2f /h' % A2)],
         T('第 1 タンク $S_1$', 'tank 1 $S_1$'))
    tank(a, 1.9, 0.0, 1.1, 45.0, [(L3, 'α = %.2f /h' % A3)], T('第 2 タンク $S_2$', 'tank 2 $S_2$'))
    tank(a, 3.8, -60.0, 1.1, 45.0, [(L4, 'α = %.2f /h' % A4)], T('第 3 タンク $S_3$', 'tank 3 $S_3$'))
    for (x0, y0, hh) in ((0.0, 60.0, L1), (0.0, 60.0, L2), (1.9, 0.0, L3), (3.8, -60.0, L4)):
        F.dim(a, (x0 - 0.12, y0), (x0 - 0.12, y0 + hh), '', color=F.TEXT2)
        F.note(a, x0 - 0.17, y0 + hh / 2, '%g mm' % hh, ha='right', va='center', fontsize=7)
    F.arrow(a, (0.55, 168), (0.55, 142), lw=1.6)
    F.label(a, 0.62, 160, T('雨 R(30 mm/h、3 時間)', 'rain R (30 mm/h, 3 h)'), ha='left', va='center')
    for (x0, y0, x1, y1, lab) in ((0.55, 60.0, 2.45, 47.0, 'β = %.2f /h' % B1), (2.45, 0.0, 4.35, -13.0, 'β = %.2f /h' % B2),
                                  (4.35, -60.0, 4.35, -84.0, 'β = %.2f /h' % B3)):
        F.arrow(a, (x0, y0), (x1, y1), lw=1.3)
        if x1 == x0:
            F.label(a, x0 - 0.06, (y0 + y1) / 2, lab, ha='right', va='center')
        else:
            F.label(a, (x0 + x1) / 2 - 0.1, (y0 + y1) / 2 - 2, lab, ha='right', va='top')
    F.note(a, 4.9, 108, T('側方流出 α max(S − L, 0)\nはタンクの外へ', 'lateral outflow\nα max(S − L, 0)\nleaves the tanks'),
           ha='left', va='center')
    F.note(a, 4.5, -80, T('底面浸透 βS は次のタンクへ\n(第 3 タンクは外へ)', 'bottom seepage βS goes\nto the next tank\n(tank 3: out)'),
           ha='left', va='center')
    F.note(a, -0.45, -78, T('初期の貯留は 0\nSWI = S₁ + S₂ + S₃', 'initial storage 0\nSWI = S₁ + S₂ + S₃'),
           ha='left', va='bottom')
    a.set_xlim(-0.5, 7.0)
    a.set_ylim(-92, 175)
    a.axis('off')
    a.set_title(T('(a) 直列 3 段タンク(全国一律の定数)', '(a) Serial three tanks (nationally uniform constants)'))

    # (b) 降雨: 表(線形補間)と、ENCflow が 1 分ごとに保つ強度
    tm = np.linspace(0, TT, 4321)
    b.plot(tm / 60, [table(t) for t in tm], color=F.THEORY, lw=1.0, label=T('表 prval(線形補間)', 'table prval (linear)'))
    ts = np.arange(0.0, TT, DT)
    held = [table(t + DT) for t in ts]
    b.step(np.concatenate([ts, [TT]]) / 60, held + [held[-1]], where='post', color=F.SERIES[0], lw=1.2,
           ls=(0, (4, 2)), label=T('ENCflow(ステップの終わりの値を保つ)', 'ENCflow (value at the step end, held)'))
    b.set_xlim(0, TT / 60)
    b.set_ylim(0, 40)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel(T('雨量強度 (mm/h)', 'rainfall (mm/h)'))
    b.legend(loc='upper right', fontsize=7)
    F.grid(b)
    ins = b.inset_axes([0.47, 0.18, 0.48, 0.42])
    tz = np.linspace(177 * 60, 183 * 60, 721)
    ins.plot(tz / 60, [table(t) for t in tz], color=F.THEORY, lw=1.0)
    tz2 = np.arange(177 * 60, 183 * 60, DT)
    hz = [table(t + DT) for t in tz2]
    ins.step(np.concatenate([tz2, [183 * 60]]) / 60, hz + [hz[-1]], where='post', color=F.SERIES[0], lw=1.2,
             ls=(0, (4, 2)))
    ins.set_xlim(177, 183)
    ins.set_ylim(-2, 34)
    ins.tick_params(labelsize=7)
    F.grid(ins)
    F.note(ins, 177.3, 13, T('表のランプ\n0.25 mm', 'ramp of the\ntable 0.25 mm'), ha='left', va='center', fontsize=7)
    rk_total = RAIN * TRAIN / 3600 + RAIN * TRAMP / 3600 / 2
    enc_total = sum(held) * DT / 3600
    b.set_title(T('(b) 降雨(参照解 %.2f mm、ENCflow %.2f mm)' % (rk_total, enc_total),
                  '(b) Rain (reference %.2f mm, ENCflow %.2f mm)' % (rk_total, enc_total)))

    # (c) 平面
    F.rect(c, 0, 0, LX / 1000, LY / 1000, F.GROUND, zorder=0)
    F.cellgrid(c, 0, LX / 1000, 0, LY / 1000, LX / NX / 1000, LY / NY / 1000, color='white', lw=0.8)
    F.rect(c, 0, 0, LX / 1000, LY / 1000, 'none', ec=F.WALL, lw=2.0, zorder=5)
    F.dim(c, (0, -0.8), (LX / 1000, -0.8), T('%g km(%d セル)' % (LX / 1000, NX), '%g km (%d cells)' % (LX / 1000, NX)))
    F.dim(c, (LX / 1000 + 0.8, 0), (LX / 1000 + 0.8, LY / 1000), T('%g km(%d セル)' % (LY / 1000, NY),
                                                                   '%g km (%d cells)' % (LY / 1000, NY)), rotation=90)
    F.label(c, LX / 2000, LY / 2000, T('平坦(z = 0)\n全セルに同じ雨', 'flat (z = 0)\nsame rain\nin every cell'),
            ha='center', va='center')
    c.set_xlim(-0.3, LX / 1000 + 1.8)
    c.set_ylim(-1.6, LY / 1000 + 0.4)
    c.set_aspect('equal')
    c.axis('off')
    c.set_title(T('(c) 平面(四周は壁)', '(c) Plan (walls on all sides)'))
    F.save(fig, 'setup.webp')


def result():
    ref = rk4(rain_ref)
    rect = rk4(lambda t: RAIN if t < TRAIN else 0.0)
    enc = encflow_discrete()
    fin = np.loadtxt(os.path.join(HERE, 'result', 'Swi9998.txt'))
    mx = np.loadtxt(os.path.join(HERE, 'result', 'Swi9999.txt'))
    tmx = np.loadtxt(os.path.join(HERE, 'result', 'Swit9999.txt'))
    with open(os.path.join(HERE, 'save', 'swi.dat'), 'rb') as f:
        tanks = [read_rle(f) for _ in range(3)]
    sref, srect, senc = ref[:, 1:].sum(axis=1), rect[:, 1:].sum(axis=1), enc[:, 1:].sum(axis=1)
    ipk, jpk = int(sref.argmax()), int(srect.argmax())

    fig, ax = F.figure(1, 3, width=11.0, height=4.3, gridspec_kw=dict(width_ratios=[1.35, 1.0, 0.8], wspace=0.34))
    a, b, c = ax

    # (a) 参照解の SWI とタンクの貯留、ENCflow の出力
    a.axvspan(0, TRAIN / 60, color=F.WINDOW, lw=0, zorder=0)
    F.note(a, TRAIN / 120, 93, T('降雨 30 mm/h', 'rain 30 mm/h'), ha='center', va='center')
    a.plot(ref[:, 0], sref, color=F.THEORY, lw=1.6, label=T('参照解 SWI(RK4)', 'reference SWI (RK4)'))
    for k, nm in enumerate((T('第 1 タンク', 'tank 1'), T('第 2 タンク', 'tank 2'), T('第 3 タンク', 'tank 3'))):
        a.plot(ref[:, 0], ref[:, k + 1], color=F.SERIES[k], lw=1.0, label=T('参照解 ', 'reference ') + nm)
        a.plot([TT / 60], [tanks[k][0]], 'D', ms=5, color=F.SERIES[k], mec='white', mew=0.6, zorder=6)
    a.plot([tmx.flat[0]], [mx.flat[0]], 'o', ms=8, mfc='none', mec=F.THEORY, mew=1.4, zorder=6,
           label=T('ENCflow 期間最大(Swi9999・Swit9999)', 'ENCflow max (Swi9999, Swit9999)'))
    a.plot([TT / 60], [fin.flat[0]], 's', ms=8, mfc='none', mec=F.THEORY, mew=1.4, zorder=6,
           label=T('ENCflow 最終値(Swi9998)', 'ENCflow final (Swi9998)'))
    a.plot([], [], 'D', ms=5, color=F.TEXT2, mec='white', label=T('ENCflow 最終のタンク(swi.dat)', 'ENCflow final tanks (swi.dat)'))
    a.set_xlim(0, TT / 60 + 8)
    a.set_ylim(0, 128)
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel(T('貯留 (mm)', 'storage (mm)'))
    a.legend(loc='upper left', fontsize=6.5, ncol=2)
    F.grid(a)
    a.set_title(T('(a) 参照解と ENCflow の出力', '(a) Reference and ENCflow output'))

    # (b) 最大の付近
    F.rect(b, ref[ipk, 0] - TOL_T, sref[ipk] * (1 - TOL), 2 * TOL_T, 2 * TOL * sref[ipk], F.BAND, zorder=0,
           label=T('許容(2)・(3)', 'tolerance (2), (3)'))
    b.plot(ref[:, 0], sref, color=F.THEORY, lw=1.6, label=T('参照解(ランプ込み 90.25 mm)', 'reference (with ramp, 90.25 mm)'))
    b.plot(rect[:, 0], srect, color=F.SERIES[1], lw=1.2, ls=(0, (4, 2)), label=T('RK4、矩形の雨 90 mm', 'RK4, rectangular rain 90 mm'))
    b.plot(enc[:, 0], senc, 'o', ms=3, color=F.SERIES[0], label=T('ENCflow の離散化の再現(dt = 60 s)', 'ENCflow scheme reproduced (dt = 60 s)'))
    b.plot([tmx.flat[0]], [mx.flat[0]], 'o', ms=9, mfc='none', mec=F.THEORY, mew=1.4, zorder=6,
           label=T('ENCflow 期間最大', 'ENCflow maximum'))
    b.set_xlim(172, 192)
    b.set_ylim(80.4, 84.5)
    b.set_xlabel(T('時刻 (分)', 'time (min)'))
    b.set_ylabel('SWI (mm)')
    b.legend(loc='upper right', fontsize=6.5)
    F.grid(b)
    b.set_title(T('(b) 最大の付近', '(b) Around the maximum'))

    # (c) 相対差と内訳
    def rel(x, y):
        return 100.0 * (x - y) / y

    tot = [rel(fin.flat[0], sref[-1]), rel(mx.flat[0], sref[ipk])]
    ramp = [rel(srect[-1], sref[-1]), rel(srect[jpk], sref[ipk])]
    disc = [tot[0] - ramp[0], tot[1] - ramp[1]]
    F.band(c, -100 * TOL, 100 * TOL, label=T('許容 ±1 %', 'tolerance ±1 %'))
    xs = np.arange(2)
    for k, (v, lab) in enumerate(((tot, T('ENCflow − 参照解', 'ENCflow − reference')),
                                  (ramp, T('うち雨のランプ', 'of which: ramp of the rain')),
                                  (disc, T('うち時間の離散化', 'of which: time discretization')))):
        c.bar(xs + (k - 1) * 0.26, v, 0.24, color=F.SERIES[k], label=lab)
        for x, y in zip(xs + (k - 1) * 0.26, v):
            F.note(c, x, y - 0.04, '%.2f' % y, ha='center', va='top', fontsize=7, color=F.TEXT)
    c.axhline(0, color=F.THEORY, lw=0.8)
    c.set_xticks(xs)
    c.set_xticklabels([T('最終値 (1)', 'final (1)'), T('期間最大 (2)', 'maximum (2)')])
    c.set_ylim(-1.15, 1.15)
    c.set_ylabel(T('相対差 (%)', 'relative difference (%)'))
    c.legend(loc='upper center', fontsize=6.5)
    F.grid(c, axis='y')
    c.set_title(T('(c) 参照解との差の内訳', '(c) Breakdown of the difference'))
    F.save(fig, 'swi.webp')
    print('ref final %.4f peak %.4f @ %.2f min; rect final %.4f peak %.4f @ %.2f min; scheme final %.6f max %.6f @ %.1f; '
          'ENCflow final %.4f max %.4f @ %.1f; tanks %s (scheme %s); rel %%: tot %s ramp %s disc %s' % (
              sref[-1], sref[ipk], ref[ipk, 0], srect[-1], srect[jpk], rect[jpk, 0], senc[-1], senc.max(),
              enc[senc.argmax(), 0], fin.flat[0], mx.flat[0], tmx.flat[0], [float(t[0]) for t in tanks],
              list(enc[-1, 1:]), np.round(tot, 3), np.round(ramp, 3), np.round(disc, 3)))


if __name__ == '__main__':
    setup()
    result()
