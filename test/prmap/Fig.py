#!/usr/bin/env python3
"""test/prmap の図: 降雨分布の時間の単位・流出率・出力 Pr・降雨の更新間隔・保存と再開・時刻の欄の検定。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(水深・出力 Pr・再開)・
                          figs/result_time.webp(時刻の欄)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param_<構成>.txt・data_prmap/)から描く。結果図は ./Run.sh の結果(result_<構成>/ の
Log.txt・Pr*.txt・FILENUMBER.csv と、long_rec の probes/・fluxes/・summary.csv)を読む。理論(各ステップの降水強度の積算)・期待する Pr・時刻の文字列は
Check_prmap.py の関数(expected・rate・ctime)で計算する。
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_prmap as CK  # noqa: E402

MONO = ['DejaVu Sans Mono'] + ([] if F.EN else ['IPAGothic'])   # 日本語は IPAGothic で補う
NSTEP = int(round(CK.TT / CK.DT))
# 結果図 (a) に描く構成(解釈の違う 7 つ)。別表現の構成は対応する構成と同じ色にする
MAIN = ['p2_def', 'p2_min', 'p3_def', 'p3_unit', 'p1_rr', 'p2_rr', 'p3_rr']
COL = dict(zip(MAIN, F.SERIES))
BASE = {tag: (case[4] if case[4] else tag) for tag, case in CK.CASES.items()}
BASE['p3_prupdate'] = 'p3_def'
# 入力の検査の構成(§197.2)は、時間の単位が同じ構成の色で描く
BASE.update({'p2_nan': 'p2_def', 'p3_nan': 'p3_def', 'p3_many': 'p3_def'})
# 降雨の更新間隔の構成(prtype = 1)は p1_rr の色で描く
BASE['p1_upd'] = 'p1_rr'
# 配置図 (a) の行: 構成、Log.txt を比べる相手(Check_prmap.py の CASES と restart)
# (GROUPS は区切り線で分けるまとまりの行の数)
ROWS = ['p2_def', 'p2_min', 'p2_c1h', 'p2_c60', 'p2_prio', 'p3_def', 'p3_c30', 'p3_unit',
        'p3_prupdate', 'p3_save', 'p1_rr', 'p2_rr', 'p3_rr', 'p3_mask', 'p1_upd', 'p1_save']
GROUPS = [5, 5, 3, 1, 2]
# 保存の構成: (再開の構成, 連続計算の構成)
SAVES = {'p3_save': ('p3_restart', 'p3_prupdate'), 'p1_save': ('p1_restart', 'p1_upd')}
# 海と領域外を含む構成(p3_mask)の色と、平面の塗り(陸の雨・海・領域外)
COL['p3_mask'] = F.SERIES[7]
SEA, OUTSIDE = '#5b9be6', F.BAND


def nml(path):
    """param ファイルの (グループ, 名前) → 値の文字列(コメントを除く)。"""
    out, grp = {}, None
    for line in open(path, encoding='utf-8'):
        s = line.split('!')[0].strip()
        if not s:
            continue
        if s.startswith('&'):
            grp = s[1:].strip()
        elif s == '/':
            grp = None
        elif grp and '=' in s:
            k, v = s.split('=', 1)
            out[(grp, k.strip())] = v.strip().strip("'")
    return out


def par(tag):
    return nml(os.path.join(HERE, 'param_%s.txt' % tag))


def spec(tag):
    """&list_precip の時間の単位・流出率の指定(prtype・ファイル名・系列を除く)。"""
    p = par(tag)
    out = ['%s = %s' % (k[1], v) for k, v in p.items()
           if k[0] == 'list_precip' and k[1] not in ('prtype', 'fn_prmap', 'fn_maplist')
           and not k[1].startswith('prval')]
    if p[('list_precip', 'prtype')] == '1':
        pts = [[float(x) for x in v.split(',')] for k, v in sorted(p.items())
               if k[0] == 'list_precip' and k[1].startswith('prval')]
        if len({v for _, v in pts}) == 1:
            out.insert(0, '%g mm/h' % pts[0][1])
        else:
            out.insert(0, '%g → %g mm/h (%g–%g min)' % (pts[0][1], pts[-1][1], pts[0][0], pts[-1][0]))
    if ('list_geoinfo', 'fn_sw') in p:
        out.append(T('海と領域外を含む(図 (b))', 'with sea and outside cells (b)'))
    return ', '.join(out) if out else T('指定なし', 'not given')


def rtag(tag):
    """降水強度の計算に使う構成(保存・再開は連続計算の構成と同じ)。"""
    for sv, (rst, cont) in SAVES.items():
        if tag in (sv, rst):
            return cont
    return tag


def intensity(tag):
    """ステップ 1..NSTEP の降水強度 (mm/h。流出率を含む)。"""
    return np.array([CK.rate(rtag(tag), it) * 3.6e6 for it in range(1, NSTEP + 1)])


def segments(v):
    """一定の値の区間 [(t0 s, t1 s, 値)]。ステップ it は (it-1)·dt → it·dt。"""
    out, i0 = [], 0
    for i in range(1, len(v) + 1):
        if i == len(v) or v[i] != v[i0]:
            out.append((i0 * CK.DT, i * CK.DT, v[i0]))
            i0 = i
    return out


def theory(tag):
    """理論の S (m) の時系列(ステップごと。t = 0 を含む)。"""
    r = np.array([CK.rate(rtag(tag), it) for it in range(1, NSTEP + 1)])
    return np.arange(NSTEP + 1) * CK.DT, np.concatenate([[0.0], np.cumsum(r * CK.DT)])


def log(tag):
    return np.array(CK.read_log(os.path.join(HERE, 'result_%s' % tag, 'Log.txt')))


def plan_mask():
    """p3_mask の平面: ファイルの並び(先頭行が北)の領域マスクと海域マスク。"""
    p = par('p3_mask')
    d = os.path.join(HERE, p[('list_sysparam', 'dir_data')])
    return (np.loadtxt(os.path.join(d, p[('list_geoinfo', 'fn_mask')])),
            np.loadtxt(os.path.join(d, p[('list_geoinfo', 'fn_sw')])))


def frames():
    """maplist.txt のファイル名と全セルの値 (mm)。"""
    d = os.path.join(HERE, par('p3_def')[('list_sysparam', 'dir_data')])
    names = [s.strip() for s in open(os.path.join(d, 'maplist.txt')) if s.strip()]
    return [(n, float(np.loadtxt(os.path.join(d, n)).mean())) for n in names]


def setup():
    p = par('p2_def')
    nx, ny = int(p[('list_geoinfo', 'nx')]), int(p[('list_geoinfo', 'ny')])
    dx, dy = float(p[('list_geoinfo', 'dx')]), float(p[('list_geoinfo', 'dy')])
    nmap = float(np.loadtxt(os.path.join(HERE, p[('list_sysparam', 'dir_data')], 'prmap.txt')).mean())
    fr = frames()
    nfr = int(round(CK.CASES['p3_def'][2] * 60 / CK.DT))

    fig = F.plt.figure(figsize=(12.2, 9.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.5, 1.0], width_ratios=[0.9, 1.55, 0.95],
                          hspace=0.22, wspace=0.28)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    c = fig.add_subplot(gs[1, 1])
    d = fig.add_subplot(gs[1, 2])

    # (a) 構成ごとの降水強度(帯の高さが強度に比例)
    a.set_title(T('(a) 構成ごとの、地表に届く降水強度(流出率を掛けた後。mm/h)',
                  '(a) Rainfall intensity reaching the ground in each configuration (after the runoff rate; mm/h)'))
    vmax = max(intensity(t).max() for t in ROWS)
    n = len(ROWS)
    XL, XR1, XR2, XMAX = -55.0, 92.5, 110.0, 140.0
    hdr = n + 0.15
    a.text(XL, hdr, T('構成と指定(&list_precip)', 'Configuration and setting (&list_precip)'), fontsize=8,
           color=F.TEXT2, va='bottom')
    a.text(45.0, hdr, T('降水強度 (mm/h)。帯の高さは強度に比例', 'Intensity (mm/h); band height proportional to it'),
           fontsize=8, color=F.TEXT2, va='bottom', ha='center')
    a.text(XR1, hdr, T('1.5 h の雨', 'Rain in 1.5 h'), fontsize=8, color=F.TEXT2, va='bottom')
    a.text(XR2, hdr, T('Log.txt の一致', 'Log.txt identical to'), fontsize=8, color=F.TEXT2, va='bottom')
    for i, tag in enumerate(ROWS):
        y = n - 1 - i
        v = intensity(tag)
        a.plot([0, CK.TT / 60], [y + 0.06, y + 0.06], color=F.GRID, lw=0.8, zorder=1)
        for t0, t1, val in segments(v):
            if val > 0:
                F.rect(a, t0 / 60, y + 0.06, (t1 - t0) / 60, 0.56 * val / vmax, F.WATER, ec=F.WATER_LINE, lw=0.6,
                       zorder=2)
            a.text((t0 + t1) / 120, y + 0.66, '%g' % val, fontsize=7.5, color=F.TEXT, ha='center', va='bottom')
        name = '%s → %s' % (tag, SAVES[tag][0]) if tag in SAVES else tag
        a.text(XL, y + 0.56, name, fontsize=8, color=F.TEXT, va='center', family=MONO)
        a.text(XL + 1.0, y + 0.2, spec(tag), fontsize=7, color=F.TEXT2, va='center', family=MONO)
        total = CK.expected(rtag(tag), CK.TT) * 1000
        a.text(XR1, y + 0.3, '%.3f mm' % total, fontsize=7.5, color=F.TEXT, va='center')
        if tag in SAVES:
            ts = CK.T_SAVE / 60
            a.plot([ts, ts], [y + 0.02, y + 0.66], color=F.WALL, lw=1.4, zorder=4)
            if tag == 'p3_save':                  # 3 枚目のフレーム(雨 0)の上に書く
                a.text(60.8, y + 0.3, T('← %g 分で保存・再開' % ts, '← save, restart at %g min' % ts), fontsize=7,
                       color=F.TEXT, ha='left', va='center')
            else:                                 # 低い帯の上、保存の線の左に書く
                a.text(ts - 0.8, y + 0.36, T('%g 分で保存・再開 →' % ts, 'save, restart at %g min →' % ts),
                       fontsize=7, color=F.TEXT, ha='right', va='center')
            same = T('再開後の行 = %s', 'rows after restart = %s') % SAVES[tag][1]
        else:
            same = ('= ' + CK.CASES[tag][4]) if CK.CASES[tag][4] else ''
        a.text(XR2, y + 0.3, same, fontsize=7.5, color=F.TEXT, va='center')
    for y in n - np.cumsum(GROUPS)[:-1]:
        a.plot([XL, XMAX], [y - 0.02, y - 0.02], color=F.TEXT2, lw=0.5, zorder=1)
    a.set_xlim(XL, XMAX)
    a.set_ylim(-0.25, n + 0.75)
    a.set_yticks([])
    a.spines['left'].set_visible(False)
    a.spines['bottom'].set_bounds(0, CK.TT / 60)
    a.set_xticks(np.arange(0, CK.TT / 60 + 1, 15))
    a.text(CK.TT / 120, -1.25, T('時刻 (分)', 'time (min)'), fontsize=9, color=F.TEXT, ha='center', va='top')

    # (b) 平面。左はほかの構成、右は p3_mask(ファイルの先頭行が北)
    b.set_title(T('(b) 平面', '(b) Plan'))
    W, H = nx * dx, ny * dy
    X2 = W + 20                               # p3_mask の平面の西端
    F.rect(b, 0, 0, W, H, F.WATER, zorder=1)
    F.cellgrid(b, 0, W, 0, H, dx=dx, dy=dy, color='white', lw=0.8)
    b.plot([0, W, W, 0, 0], [0, 0, H, H, 0], color=F.WALL, lw=2.4, zorder=5)
    for k in range(1, 4):
        yk = H * k / 4
        b.plot([-2, W + 2], [yk, yk], color=F.TEXT2, lw=0.9, ls=(0, (3, 2)), zorder=6)
    mk, sea = plan_mask()
    for r in range(ny):
        for q in range(nx):
            x0, y0 = X2 + q * dx, H - (r + 1) * dy
            col = SEA if sea[r, q] > 0 else (F.WATER if mk[r, q] > 0 else OUTSIDE)
            F.rect(b, x0, y0, dx, dy, col, zorder=1)
            if sea[r, q] <= 0 and mk[r, q] <= 0:      # 領域外のセルの縁は壁
                b.plot([x0, x0 + dx, x0 + dx, x0, x0], [y0, y0, y0 + dy, y0 + dy, y0], color=F.WALL, lw=1.6,
                       zorder=5)
    F.cellgrid(b, X2, X2 + W, 0, H, dx=dx, dy=dy, color='white', lw=0.8)
    b.plot([X2, X2 + W, X2 + W, X2, X2], [0, 0, H, H, 0], color=F.WALL, lw=2.4, zorder=5)
    b.text(W / 2, H + 14, T('ほかの構成', 'other configs'), fontsize=8, color=F.TEXT, ha='center', va='bottom')
    b.text(X2 + W / 2, H + 14, 'p3_mask', fontsize=8, color=F.TEXT, ha='center', va='bottom', family=MONO)
    F.dim(b, (0, -7), (W, -7), '%g m (%d)' % (W, nx))
    F.dim(b, (-7, 0), (-7, H), '%g m (%d)' % (H, ny), rotation=90)
    F.dim(b, (0, H + 5), (dx, H + 5), 'Δx = %g m' % dx, offset=(17, 0))
    for k, (col, s) in enumerate([(F.WATER, T('陸(雨を置く)', 'land (rain)')),
                                  (SEA, T('海(sw = 1)', 'sea (sw = 1)')),
                                  (OUTSIDE, T('領域外(mask = 0)', 'outside (mask = 0)'))]):
        yl = -12 - 9 * k
        F.rect(b, X2, yl - 3, 6, 6, col, ec=F.WALL if col == OUTSIDE else 'none', lw=0.8, zorder=2)
        b.text(X2 + 9, yl, s, fontsize=7, color=F.TEXT, va='center', ha='left')
    F.note(b, -12, -40, T('破線: np = 4 の帯の境(各 %d 行)\nほかの構成: 平坦 z = 0・閉じた壁・\n'
                          '一様な雨(prmap.txt は全セル %g mm)。\n水面は平らで流れない → S = 雨の積算\n'
                          'p3_mask: 陸の雨は海へ流れ出る\n→ S は比べない',
                          'dashed: band boundaries at np = 4\n(%d rows each)\nother configs: flat z = 0, closed walls,\n'
                          'uniform rain (prmap.txt: %g mm in all\ncells); the surface stays flat\n→ S = accumulated rain\n'
                          'p3_mask: the rain on land flows into\nthe sea → S not compared') % (ny // 4, nmap),
           va='top', ha='left')
    b.set_xlim(-14, X2 + W + 4)
    b.set_ylim(-94, H + 22)
    b.set_aspect('equal')
    b.set_anchor('W')                         # 注記の文字が右へはみ出せるよう、枠を左に寄せる
    b.axis('off')

    # (c) 時間軸
    c.set_title(T('(c) 時間軸(prtype = 3 のフレーム・出力・保存と再開)',
                  '(c) Time axis (prtype = 3 frames, outputs, save and restart)'))
    tf = [0.0]
    for k in range(len(fr)):
        tf.append((nfr * (k + 1) - 1) * CK.DT)
    for k, (nm, val) in enumerate(fr):
        F.rect(c, tf[k] / 60, 3.0, (tf[k + 1] - tf[k]) / 60, 0.42, F.SERIES[k], alpha=0.30, ec=F.SERIES[k], lw=0.8,
               zorder=2)
        c.text((tf[k] + tf[k + 1]) / 120, 3.21, '%s  %g mm' % (nm, val), fontsize=7.5, color=F.TEXT, ha='center',
               va='center')
    disp = float(par('p3_def')[('list_sysparam', 'dt_disp')])
    tl = np.arange(0, CK.TT + 1, disp) / 60
    c.plot(tl, np.full(tl.size, 2.2), 'o', ms=4.5, color=F.TEXT, ls='none')
    tp = np.arange(0, CK.TT + 1, CK.DT_FILE) / 60
    c.plot(tp, np.full(tp.size, 1.4), 's', ms=4.5, color=F.TEXT, mfc='white', ls='none')
    for k, t in enumerate(tp):
        c.text(t, 1.52, 'Pr%04d' % k if k in (0, len(tp) - 1) else '%d' % k, fontsize=6.5, color=F.TEXT2,
               ha='center', va='bottom')
    ts = CK.T_SAVE / 60
    F.rect(c, 0, 0.42, ts, 0.3, F.GROUND, ec=F.GROUND_LINE, lw=0.6, zorder=2)
    F.rect(c, ts, 0.42, CK.TT / 60 - ts, 0.3, F.HIGH, ec=F.GROUND_LINE, lw=0.6, zorder=2)
    c.text(ts / 2, 0.57, '%s (tt = %g s)' % ('・'.join(SAVES) if not F.EN else ', '.join(SAVES), CK.T_SAVE),
           fontsize=7.5, color=F.TEXT, ha='center', va='center')
    c.text((ts + CK.TT / 60) / 2, 0.57, ('・' if not F.EN else ', ').join(r for r, _ in SAVES.values()), fontsize=7.5,
           color=F.TEXT, ha='center', va='center')
    tc = tl[tl > ts]
    c.plot(tc, np.full(tc.size, 0.12), 'D', ms=4.5, color=F.TEXT, ls='none')
    c.plot([ts, ts], [0.0, 3.6], color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    lab = [(3.55, T('フレーム(prtype = 3)。切替は %d ステップごと' % nfr, 'frames (prtype = 3), switched every %d steps' % nfr)),
           (2.42, T('Log.txt の行(dt_disp = %g s)' % disp, 'Log.txt rows (dt_disp = %g s)' % disp)),
           (1.62 + 0.25, T('出力 Pr(*_rr・p3_mask。dt_file = %g s)' % CK.DT_FILE,
                           'output Pr (*_rr, p3_mask; dt_file = %g s)' % CK.DT_FILE)),
           (0.86, T('保存 → 再開(◆ 比べる行: t > %g s)' % CK.T_SAVE, 'save → restart (◆ rows compared: t > %g s)' % CK.T_SAVE))]
    for y, s in lab:
        c.text(0.5, y, s, fontsize=7.5, color=F.TEXT2, ha='left', va='bottom')
    c.set_xlim(-1, CK.TT / 60 + 1)
    c.set_ylim(-0.15, 4.0)
    c.set_yticks([])
    c.spines['left'].set_visible(False)
    c.set_xticks(np.arange(0, CK.TT / 60 + 1, 15))
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    F.grid(c, 'x')

    # (d) フレームの境のステップ
    d.set_title(T('(d) フレームの境(30 分)のステップ', '(d) Steps at the frame boundary (30 min)'))
    tb = nfr * CK.DT
    for it in range(nfr - 3, nfr + 4):
        k = it // nfr
        F.rect(d, (it - 1) * CK.DT, 0.0, CK.DT, 0.5, F.SERIES[k], alpha=0.30, ec=F.SERIES[k], lw=0.8, zorder=2)
        d.text((it - 0.5) * CK.DT, 0.25, '%d' % it, fontsize=7.5, color=F.TEXT, ha='center', va='center')
    d.plot([tb, tb], [-0.15, 0.78], color=F.TEXT2, lw=0.9, ls=(0, (2, 2)))
    d.text((nfr - 3.5) * CK.DT, 0.62, fr[0][0], fontsize=8, color=F.TEXT, ha='center')
    d.text((nfr + 1.5) * CK.DT, 0.62, fr[1][0], fontsize=8, color=F.TEXT, ha='center')
    F.arrow(d, ((nfr - 0.5) * CK.DT, 0.92), ((nfr - 0.5) * CK.DT, 0.53), color=F.TEXT2, lw=1.0)
    F.note(d, (nfr - 0.5) * CK.DT, 0.95,
           T('ステップ %d(%g〜%g s)は\n終わりの時刻 %g s で判定 → %s'
             % (nfr, (nfr - 1) * CK.DT, tb, tb, fr[1][0]),
             'step %d (%g–%g s) is judged by\nits end time %g s → %s' % (nfr, (nfr - 1) * CK.DT, tb, tb, fr[1][0])),
           ha='center', va='bottom', color=F.TEXT)
    F.note(d, (nfr - 4) * CK.DT, -0.2,
           T('ステップの番号 it。最初のフレームは\n%d ステップ(%g s)で 1 ステップ短い' % (nfr - 1, (nfr - 1) * CK.DT),
             'step number it; the first frame has\n%d steps (%g s), one step short' % (nfr - 1, (nfr - 1) * CK.DT)),
           ha='left', va='top')
    d.set_xlim((nfr - 4) * CK.DT, (nfr + 4) * CK.DT)
    d.set_ylim(-0.75, 1.45)
    d.set_yticks([])
    d.spines['left'].set_visible(False)
    d.set_xlabel(T('時刻 (s)', 'time (s)'))
    F.save(fig, 'setup.webp')


def result():
    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 2, hspace=0.38, wspace=0.42, width_ratios=[1.05, 1.0])
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) S(t): Log と理論
    a.set_title(T('(a) 領域平均の水深 S(Log.txt)と理論', '(a) Domain-mean depth S (Log.txt) and theory'))
    for tag in MAIN:
        tt, ss = theory(tag)
        a.plot(tt[1:] / 60, ss[1:] * 1000, color=F.THEORY, lw=0.8, zorder=2)
        lg = log(tag)
        m = lg[:, 0] > 0
        a.plot(lg[m, 0] / 60, lg[m, 1] * 1000, 'o', ms=4.5, color=COL[tag], mec='white', mew=0.5, ls='none',
               label=tag, zorder=3)
        a.text(CK.TT / 60 + 2, lg[-1, 1] * 1000, '%.3f' % (lg[-1, 1] * 1000), fontsize=7, color=F.TEXT, va='center')
    a.plot([], [], color=F.THEORY, lw=0.8, label=T('理論(強度の積算)', 'theory (summed intensity)'))
    ta = 82.0
    s_def = CK.expected('p2_def', ta * 60) * 1000
    s_min = CK.expected('p2_min', ta * 60) * 1000
    a.annotate('', xy=(ta, s_min * 0.93), xytext=(ta, s_def * 1.08),
               arrowprops=dict(arrowstyle='<|-|>', color=F.TEXT2, lw=0.8, mutation_scale=7))
    F.label(a, ta - 1.2, 1.9, T('p2_min / p2_def = %g', 'p2_min / p2_def = %g') % round(s_min / s_def),
            ha='right', va='center', fontsize=7)
    a.set_yscale('log')
    a.set_ylim(0.03, 80)
    a.set_xlim(0, CK.TT / 60 + 9)
    a.set_xticks(np.arange(0, CK.TT / 60 + 1, 15))
    a.set_xlabel(T('時刻 (分)', 'time (min)'))
    a.set_ylabel('S (mm)')
    F.grid(a)
    a.legend(loc='lower right', ncol=2, fontsize=7, handlelength=1.4, columnspacing=0.8)

    # (b) 最大の相対差と許容
    b.set_title(T('(b) S の最大の相対差(Log の行。t > 0)', '(b) Largest relative difference of S (Log rows, t > 0)'))
    tags = [t for t in CK.CASES if t not in CK.MASKED]    # p3_mask は S を比べない
    yk = np.arange(len(tags))[::-1]
    tol = '%.0e' % CK.RTOL
    tol = tol.replace('e-0', 'e-')
    F.band(b, 1e-18, CK.RTOL, axis='x', label=T('許容(相対 %s 未満)' % tol, 'tolerance (relative < %s)' % tol))
    for y, tag in zip(yk, tags):
        lg = log(tag)
        e = max(abs(s - CK.expected(tag, t)) / CK.expected(tag, t) for t, s in lg if t > 0)
        smin = min(s for t, s in lg if t > 0)
        b.plot([e], [y], 'o', ms=5, color=COL[BASE[tag]], mec='white', mew=0.5, zorder=4)
        bound = 0.5e-14 / smin
        b.plot([bound], [y], '|', ms=9, mew=1.4, color=F.TEXT2, zorder=3)
        if bound > 1e3 * e:
            b.text(e * 2.5, y, '%.1e' % e, fontsize=7, color=F.TEXT, va='center')
        else:
            b.text(e / 2.5, y, '%.1e' % e, fontsize=7, color=F.TEXT, va='center', ha='right')
    mis = 1 - 1 / 24
    b.axvline(mis, color=F.TEXT2, lw=0.9, ls=(0, (3, 2)))
    F.note(b, mis * 1.6, yk[-1] - 0.2, T('単位の取り違え\n(24 倍・60 倍と\nその逆)なら\n%.2f 以上' % mis,
                                         'a mix-up of\nunits (×24, ×60\nor the inverse)\ngives ≥ %.2f' % mis),
           va='bottom', ha='left')
    b.plot([], [], '|', ms=9, mew=1.4, color=F.TEXT2, label=T('Log の 14 桁の丸めの上限', 'rounding bound of the 14 digits in the Log'))
    b.set_xscale('log')
    b.set_xlim(1e-18, 1e3)
    b.set_yticks(yk)
    b.set_yticklabels(tags, family=MONO, fontsize=7.5)
    b.set_ylim(-0.8, len(tags) - 0.2)
    b.set_xlabel(T('相対差', 'relative difference'))
    F.grid(b, 'x')
    b.legend(loc='center', fontsize=7, bbox_to_anchor=(0.66, 0.66))

    # (c) 出力 Pr
    c.set_title(T('(c) 出力 Pr(*_rr は 32 セルとも同じ値)', '(c) Output Pr (*_rr: same in all 32 cells)'))
    nk = int(round(CK.TT / CK.DT_FILE))
    hands = []
    for tag in CK.RR:
        v = intensity(tag)
        te = np.arange(NSTEP + 1) * CK.DT / 60
        c.step(te, np.concatenate([[v[0]], v]), where='pre', color=COL[tag], lw=1.0, zorder=2)
        tk, pk = [], []
        for k in range(nk + 1):
            vals = np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Pr%04d.txt' % k)).ravel()
            tk.append(k * CK.DT_FILE / 60)
            pk.append(vals.mean())
            assert vals.min() == vals.max()
        c.plot(tk, pk, 'o', ms=5.5, color=COL[tag], mec='white', mew=0.6, ls='none', zorder=3)
        hands.append(F.plt.Line2D([], [], color=COL[tag], lw=1.0, marker='o', ms=5.5, mec='white', mew=0.6,
                                  label=tag))
    for tag in CK.MASKED:
        v = intensity(tag)
        te = np.arange(NSTEP + 1) * CK.DT / 60
        c.step(te, np.concatenate([[v[0]], v]), where='pre', color=COL[tag], lw=1.0, zorder=2)
        x = np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'X0000.txt')).ravel()
        tk, pland, poff = [], [], []
        for k in range(nk + 1):
            vals = np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Pr%04d.txt' % k)).ravel()
            tk.append(k * CK.DT_FILE / 60)
            pland.append(vals[x == 1].mean())
            poff.append(np.abs(vals[x != 1]).max())
            assert vals[x == 1].min() == vals[x == 1].max()
        c.plot(tk, pland, 'o', ms=5.5, color=COL[tag], mec='white', mew=0.6, ls='none', zorder=3)
        c.plot(tk, poff, 'x', ms=6, color=COL[tag], mew=1.2, ls='none', zorder=4)
        nland = int((x == 1).sum())
        hmask = [F.plt.Line2D([], [], color=COL[tag], lw=1.0, marker='o', ms=5.5, mec='white', mew=0.6,
                              label=T('%s: 陸(%d セル)' % (tag, nland), '%s: land (%d cells)' % (tag, nland))),
                 F.plt.Line2D([], [], color=COL[tag], lw=0, marker='x', ms=6, mew=1.2,
                              label=T('%s: 海・領域外の最大 |Pr|' % tag, '%s: max |Pr|, sea and outside' % tag))]
    # 凡例は 2 列(左に *_rr と印、右に線と p3_mask)
    hands.append(F.plt.Line2D([], [], color=F.TEXT2, lw=0, marker='o', ms=5.5, label=T('印: Pr0000〜Pr%04d' % nk, 'dots: Pr0000–Pr%04d' % nk)))
    hands.append(F.plt.Line2D([], [], color=F.TEXT2, lw=1.0, label=T('線: ステップの強度 × 3.6e6', 'line: step intensity × 3.6e6')))
    hands += hmask
    fr = frames()
    F.note(c, 31.0, 19.2, T('p3_rr: %s・%s の %g・%g mm/30 分\n→ %g・%g mm/h × 0.75 = %g・%g mm/h'
                            % (fr[0][0], fr[1][0], fr[0][1], fr[1][1], 2 * fr[0][1], 2 * fr[1][1],
                               1.5 * fr[0][1], 1.5 * fr[1][1]),
                            'p3_rr: %g and %g mm per 30 min in %s and %s\n→ %g and %g mm/h × 0.75 = %g and %g mm/h'
                            % (fr[0][1], fr[1][1], fr[0][0], fr[1][0], 2 * fr[0][1], 2 * fr[1][1],
                               1.5 * fr[0][1], 1.5 * fr[1][1])),
           va='bottom', ha='left')
    c.set_xlim(-2, CK.TT / 60 + 2)
    c.set_ylim(-1, 36)
    c.set_xticks(np.arange(0, CK.TT / 60 + 1, 15))
    c.set_xlabel(T('時刻 (分)', 'time (min)'))
    c.set_ylabel('Pr (mm/h)')
    F.grid(c)
    c.legend(handles=hands, loc='upper center', fontsize=7, ncol=2, columnspacing=1.0)

    # (d) 保存と再開(prtype = 3 はフレームの途中、prtype = 1 は降雨の更新の間)
    d.set_title(T('(d) 保存 → 再開(prtype = 3 はフレームの途中、1 は更新の間)',
                  '(d) Save → restart (prtype = 3 in a frame, 1 between updates)'))
    ts = CK.T_SAVE / 60
    nsame = []
    for k, (sv, (rst, cont)) in enumerate(SAVES.items()):
        tt, ss = theory(cont)
        d.plot(tt / 60, ss * 1000, color=F.THEORY, lw=0.8, zorder=2, label=T('理論', 'theory') if k == 0 else None)
        lc, lsv, lr = log(cont), log(sv), log(rst)
        d.plot(lc[:, 0] / 60, lc[:, 1] * 1000, 'o', ms=7, color=COL[BASE.get(cont, cont)], mec='white', mew=0.5,
               ls='none', label=T('%s(連続)', '%s (continuous)') % cont, zorder=3)
        d.plot(lsv[:, 0] / 60, lsv[:, 1] * 1000, 's', ms=4, color=F.TEXT, mfc='none', mew=1.0, ls='none',
               label=T('保存(*_save)', 'save (*_save)') if k == 0 else None, zorder=4)
        d.plot(lr[:, 0] / 60, lr[:, 1] * 1000, 'D', ms=4, color=F.TEXT, mfc='none', mew=1.0, ls='none',
               label=T('再開(*_restart)', 'restart (*_restart)') if k == 0 else None, zorder=4)
        a_rows = CK.log_lines(os.path.join(HERE, 'result_%s' % rst, 'Log.txt'))
        b_rows = CK.log_lines(os.path.join(HERE, 'result_%s' % cont, 'Log.txt'))
        rows = [t for t in sorted(a_rows) if t > CK.T_SAVE]
        nsame.append((rst, len(rows), sum(1 for t in rows if a_rows[t] == b_rows.get(t))))
    d.axvline(ts, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    # 2 本の曲線の間(p1 の S < 6.3 mm、p3 の S > 12 mm)に置く
    F.note(d, ts + 1.5, 6.9, T('%g s(%g 分)で保存 → 再開\n再開後の行と連続計算のビット一致\n' % (CK.T_SAVE, ts),
                               'saved at %g s (%g min) → restart\nrows after the restart identical to\nthe continuous run\n'
                               % (CK.T_SAVE, ts))
           + '\n'.join(T('%s: %d 行のうち %d 行' % x, '%s: %d of %d rows' % (x[0], x[2], x[1])) for x in nsame),
           va='bottom', ha='left', color=F.TEXT)
    pairs = [(tag, CK.CASES[tag][4]) for tag in CK.CASES if CK.CASES[tag][4]]
    same = [tag for tag, other in pairs
            if open(os.path.join(HERE, 'result_%s' % tag, 'Log.txt'), 'rb').read()
            == open(os.path.join(HERE, 'result_%s' % other, 'Log.txt'), 'rb').read()]
    # 凡例の下、曲線が低い左の空き(S < 6 mm)に置く
    F.note(d, 1.0, 14.6, T('Log.txt のビット一致(%d/%d 組)\n' % (len(same), len(pairs)),
                           'Log.txt bit-identical (%d/%d)\n' % (len(same), len(pairs)))
           + '\n'.join('%s = %s' % pr for pr in pairs), va='top', ha='left', family=MONO, fontsize=7)
    d.set_xlim(-2, CK.TT / 60 + 2)
    d.set_ylim(-0.5, 21)
    d.set_xticks(np.arange(0, CK.TT / 60 + 1, 15))
    d.set_xlabel(T('時刻 (分)', 'time (min)'))
    d.set_ylabel('S (mm)')
    F.grid(d)
    d.legend(loc='upper left', fontsize=7)
    F.save(fig, 'result.webp')


def result_time():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.75, 1.0], height_ratios=[1.0, 0.62], wspace=0.08, hspace=0.32)
    ax = fig.add_subplot(gs[0, 0])
    tb = fig.add_subplot(gs[0, 1])
    tc = fig.add_subplot(gs[1, :])
    ax.set_title(T('(a) 行の時刻と書式の範囲(long_h・long_y・long_rec)',
                   '(a) Row times and format ranges (long_h, long_y, long_rec)'))
    zones = [(0, 1e3, 'hhh:mm:ss.ss'), (1e3, 1e6, 'hhhhhh:mm:ss'), (1e6, 1e9, 'hhhhhhhhh:mm'),
             (1e9, 1e12, 'hhhhhhhhhhhh')]
    XMAX = 1e11
    for k, (z0, z1, fmt) in enumerate(zones):
        if k % 2:
            ax.axvspan(z0, z1, color=F.BAND, lw=0, zorder=0)
        xm = (max(z0, 3.0) * min(z1, XMAX)) ** 0.5
        ax.text(xm, 6.45, fmt, fontsize=7.5, color=F.TEXT, ha='center', va='bottom', family=MONO)
    T0 = 1.0          # t = 0 を描く位置(対数軸の左端)
    ylab, samples = {}, []
    for base, tag, col in ((5.0, 'long_h', F.SERIES[0]), (3.0, 'long_y', F.SERIES[1]),
                           (1.0, 'long_rec', F.SERIES[2])):
        (t0, dt, dtd, tt), _ = CK.LONG[tag]
        lines = [ln.rstrip('\n') for ln in open(os.path.join(HERE, 'result_%s' % tag, 'Log.txt'))
                 if len(ln.split()) > 1 and ln.split()[1].endswith('%')]
        tl = (t0 + np.arange(len(lines)) * dtd) / 3600
        fno = [(t0 + int(c[3]) * dt) / 3600 for c in CK.csv_rows(os.path.join(HERE, 'result_%s' % tag,
                                                                               'FILENUMBER.csv'))]
        wide = [c for c in CK.csv_rows(os.path.join(HERE, 'result_%s' % tag, 'FILENUMBER.csv')) if len(c[2]) > 15]
        ax.plot(np.maximum(tl, T0), np.full(tl.size, base + 0.35), '|', ms=8, mew=0.8, color=col)
        xf = np.maximum(np.array(fno), T0)
        ax.plot(xf, np.full(xf.size, base - 0.35), 's', ms=4, color=col, mfc='white', mew=1.0, ls='none')
        ylab[base + 0.35] = '%s Log.txt (%d)' % (tag, len(lines))
        ylab[base - 0.35] = '%s FILENUMBER.csv (%d)' % (tag, len(fno))
        if wide:
            # t(s) の列(f15.3)が幅 15 に収まらず、最小幅で書く行(1e11 s から。§160.5)
            x0 = 1e11 / 3600
            F.rect(ax, x0, base - 0.62, 3e9 - x0, 0.54, 'none', ec=F.TEXT2, lw=0.6, zorder=1, ls='--')
            F.note(ax, x0 / 1.3, base - 0.35, T('t(s) の列は 1e11 s から\n最小幅(c)', 't(s) column in the\nminimal width from 1e11 s (c)'),
                   ha='right', va='center', fontsize=7)
        if tag in CK.REC:
            F.note(ax, tl[0] / 1.6, base, T('記録の t(min) と\nsummary.csv の時刻は\n最小幅(c)',
                                             'record t(min) and\nsummary.csv times in\nthe minimal width (c)'),
                   ha='right', va='center', fontsize=7)
        # 書式が変わる前後の行(結果のファイルの先頭 12 文字)
        kinds = [len(s[:12].strip().split(':')) + (1 if '.' in s[:12] else 0) for s in lines]
        pick = {0, len(lines) - 1}
        for i in range(1, len(lines)):
            if kinds[i] != kinds[i - 1]:
                pick.update((i - 1, i))
        samples += [(tag, tl[i], lines[i][:12]) for i in sorted(pick)]
    ax.set_xscale('log')
    ax.set_xlim(0.5, XMAX)
    ax.set_ylim(0.2, 6.9)
    ax.set_yticks(list(ylab))
    ax.set_yticklabels(list(ylab.values()), family=MONO, fontsize=7.5)
    ax.set_xticks([T0] + [10.0 ** k for k in range(1, 12)])
    ax.set_xticklabels(['0'] + ['$10^{%d}$' % k for k in range(1, 12)])
    ax.minorticks_off()
    ax.set_xlabel(T('時刻(時間。左端は t = 0)', 'time (hours; the left end is t = 0)'))
    F.grid(ax, 'x')
    ax.plot([], [], '|', ms=8, mew=0.8, color=F.TEXT2, label=T('Log.txt の行', 'Log.txt rows'))
    ax.plot([], [], 's', ms=4, color=F.TEXT2, mfc='white', mew=1.0, ls='none',
            label=T('FILENUMBER.csv の行', 'FILENUMBER.csv rows'))
    ax.legend(loc='center', fontsize=7, bbox_to_anchor=(0.2, 0.17))

    # (b) 書式が変わる前後の Log.txt の行の先頭 12 文字(枠が 12 文字の幅)
    tb.set_title(T('(b) 書式が変わる前後の行(Log.txt の先頭 12 文字)', '(b) Rows around each change (first 12 characters)'))
    tb.axis('off')
    n = len(samples)
    tb.set_xlim(0, 1)
    tb.set_ylim(-0.5, n + 0.6)
    tb.text(0.02, n, T('構成', 'config'), fontsize=7.5, color=F.TEXT2, va='center')
    tb.text(0.42, n, T('時刻 (h)', 'time (h)'), fontsize=7.5, color=F.TEXT2, va='center', ha='right')
    tb.text(0.50, n, T('先頭 12 文字', 'first 12 characters'), fontsize=7.5, color=F.TEXT2, va='center')
    for j, (tag, th, s) in enumerate(samples):
        y = n - 1 - j
        tb.text(0.02, y, tag, fontsize=7.5, color=F.TEXT, va='center', family=MONO)
        tb.text(0.42, y, ('%d' % round(th)) if abs(th - round(th)) < 1e-9 else '%.2f' % th, fontsize=7.5,
                color=F.TEXT, va='center', ha='right', family=MONO)
        tb.text(0.50, y, s.replace(' ', '\u2423'), fontsize=8, color=F.TEXT, va='center', family=MONO,
                bbox=dict(fc='white', ec=F.TEXT2, lw=0.6, pad=1.5))
    F.note(tb, 0.02, -0.55, T('\u2423 は空白。どの行も 12 文字(Check_prmap.py の ctime と一致)',
                               '\u2423 is a blank; every row is 12 characters (matches ctime in Check_prmap.py)'),
           va='top', fontsize=7)

    # (c) 数値の時刻の列の文字列(結果のファイルから)。枠は書式の幅で、はみ出した文字は最小幅で広がった分
    tc.set_title(T('(c) 数値の時刻の列(結果のファイルの文字列。枠は書式の幅、色の文字は幅に収まらず広げた分)',
                   '(c) Numeric time columns (text from the result files; the box is the format width, '
                   'colored characters are the widening)'))
    tc.axis('off')
    rd = lambda tag, f: CK.csv_rows(os.path.join(HERE, 'result_%s' % tag, f))   # noqa: E731
    fy = rd('long_y', 'FILENUMBER.csv')
    pr = rd('long_rec', CK.REC_FILES[0][0])[0]
    fl = rd('long_rec', CK.REC_FILES[1][0])[0]
    sm = [c for c in rd('long_rec', 'summary.csv') if c[0] == 'probe'][0]
    cols = [('long_y', 'FILENUMBER.csv No. %s' % fy[0][0].strip(), 't(s)', 15, 3, fy[0][2]),
            ('long_y', 'FILENUMBER.csv No. %s' % fy[1][0].strip(), 't(s)', 15, 3, fy[1][2]),
            ('long_y', 'FILENUMBER.csv No. %s' % fy[12][0].strip(), 't(s)', 15, 3, fy[12][2]),
            ('long_rec', T('probe0001.csv 1 行目', 'probe0001.csv row 1'), 't(hour)', 14, 5, pr[0]),
            ('long_rec', T('probe0001.csv 1 行目', 'probe0001.csv row 1'), 't(min)', 14, 5, pr[1]),
            ('long_rec', T('flux0001.csv 1 行目', 'flux0001.csv row 1'), 't(hour)', 13, 4, fl[0]),
            ('long_rec', T('flux0001.csv 1 行目', 'flux0001.csv row 1'), 't(min)', 13, 4, fl[1]),
            ('long_rec', T('summary.csv の probe', 'summary.csv probe'), 't(hour)', 11, 5, sm[2]),
            ('long_rec', T('summary.csv の probe', 'summary.csv probe'), 't(min)', 14, 5, sm[3])]
    n = len(cols)
    XC = 52.0                     # 文字の枠の左端(1 文字 = 1)
    tc.set_xlim(0, 100)
    tc.set_ylim(-0.6, n + 0.5)
    for x, ha, txt in ((0.5, 'left', T('構成', 'config')), (10.0, 'left', T('ファイル', 'file')),
                       (35.0, 'left', T('列', 'column')), (43.0, 'left', T('書式', 'format')),
                       (XC, 'left', T('文字列(1 文字 1 マス)', 'text (one cell per character)')),
                       (75.0, 'left', T('幅(文字)', 'width (characters)'))):
        tc.text(x, n, txt, fontsize=7.5, color=F.TEXT2, va='center', ha=ha)
    for j, (tag, fn, cn, w, d, txt) in enumerate(cols):
        y = n - 1 - j
        tc.text(0.5, y, tag, fontsize=7.5, color=F.TEXT, va='center', family=MONO)
        tc.text(10.0, y, fn, fontsize=7.5, color=F.TEXT, va='center', family=MONO)
        tc.text(35.0, y, cn, fontsize=7.5, color=F.TEXT, va='center', family=MONO)
        tc.text(43.0, y, 'f%d.%d' % (w, d), fontsize=7.5, color=F.TEXT, va='center', family=MONO)
        F.rect(tc, XC, y - 0.36, w, 0.72, 'white', ec=F.TEXT2, lw=0.6, zorder=1)
        for i, ch in enumerate(txt):
            tc.text(XC + i + 0.5, y, '\u2423' if ch == ' ' else ch, fontsize=8, ha='center', va='center',
                    family=MONO, color=F.TEXT if i < w else F.SERIES[1], zorder=2)
        tc.text(75.0, y, ('%d' % len(txt)) + ('' if len(txt) <= w else
                                               T('(最小幅。小数 %d 桁)' % d, ' (minimal width; %d decimals)' % d)),
                fontsize=7.5, color=F.TEXT, va='center')
    F.note(tc, 0.5, -0.65, T('\u2423 は空白。幅に収まる値は書式の幅のまま(右寄せ)、収まらない値は同じ小数の桁数の'
                              '最小幅(Check_prmap.py の項目 7・8 と一致。§160.5)。ダム・カルバートの CSV は測線と同じ f13.4',
                              '\u2423 is a blank. A value that fits keeps the format width (right-justified); one that '
                              'does not is written in the minimal width with the same decimals (items 7 and 8 of '
                              'Check_prmap.py; §160.5). The dam and culvert CSV files use f13.4 like the transect'),
           va='top', fontsize=7)
    F.save(fig, 'result_time.webp')


if __name__ == '__main__':
    setup()
    result()
    result_time()
