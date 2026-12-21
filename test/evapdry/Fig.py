#!/usr/bin/env python3
"""test/evapdry の図: 土の乾き具合で抑える地下水の段の蒸発散(evap_hglim)と解析解。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は param.txt・param_b.txt・param_c.txt から描く。結果図は ./Run.sh の結果(result/・result_b/・
result_c/ の Log.txt・evap.csv・wq.csv)を読み、解析解と判定の量は Check_evapdry.py の関数(log_rows・
expected)で計算する。
"""
import csv
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True             # Check_evapdry.py の import でケースに __pycache__ を作らない
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import Check_evapdry as CK  # noqa: E402

CASES = (('a', 'param.txt', 'result'), ('b', 'param_b.txt', 'result_b'), ('c', 'param_c.txt', 'result_c'))
COL = {'a': F.SERIES[0], 'b': F.SERIES[1], 'c': F.SERIES[2]}
T1 = 1.5                      # 判定の起点(時間。Check_evapdry.py の既定)
TOL_DECAY, TOL_BAL = 1e-9, 1e-6


def nml(path):
    """param ファイルの (グループ, 名前) → 値の文字列(コメントを除く)。"""
    out, grp = {}, None
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        s = line.split('!')[0].strip()
        if not s:
            continue
        if s.startswith('&'):
            grp = s[1:].strip()
        elif s == '/':
            grp = None
        elif grp and '=' in s:
            k, v = s.split('=', 1)
            out[(grp, k.strip())] = v.strip().strip('\'"')
    return out


def hours(s):
    m = re.match(r'([\d.]+)\s*h', s)
    return float(m.group(1))


def hglim(p):
    v = p.get(('list_evap', 'evap_hglim'))
    return float(v) if v is not None else 0.0


def name(tag, hl):
    if hl > 0:
        return T('%s: h_lim = %g m' % (tag, hl), '%s: h_lim = %g m' % (tag, hl))
    return T('%s: h_lim なし(抑制なし)' % tag, '%s: no h_lim (no reduction)' % tag)


def common():
    p = nml('param.txt')
    rain = [tuple(float(x) for x in v.split(',')) for k, v in p.items() if k[1].startswith('prval')]
    return dict(p=p, nx=int(p[('list_geoinfo', 'nx')]), ny=int(p[('list_geoinfo', 'ny')]),
                dx=float(p[('list_geoinfo', 'dx')]), pet=float(p[('list_evap', 'evap0')]),
                infil=float(p[('list_gwflow_bucket', 'gw_infil_mmh')]),
                cap=float(p[('list_gwflow_bucket', 'gw_capacity')]), rain=sorted(rain),
                tt=hours(p[('list_sysparam', 'tt_c')]), z0=float(p[('list_geoinfo', 'z0')]))


def setup():
    c = common()
    nx, ny, dx = c['nx'], c['ny'], c['dx']
    rmax = max(r[1] for r in c['rain'])
    tend = [r[0] for r in c['rain'] if r[1] > 0][-1]
    fig, (a, b, k) = F.figure(1, 3, width=11.0, height=4.3, gridspec_kw=dict(width_ratios=[1.0, 0.95, 1.05]))

    # (a) 平面: 平らな閉領域
    L = nx * dx
    F.rect(a, 0, 0, L, ny * dx, F.GROUND, zorder=0)
    F.cellgrid(a, 0, L, 0, ny * dx, dx, dx, color='white', lw=0.6)
    F.rect(a, 0, 0, L, ny * dx, 'none', ec=F.WALL, lw=2.4, zorder=5)
    F.label(a, L / 2, ny * dx * 0.62, T('平ら(地盤高 %g m)\n全セルが同じ状態' % c['z0'],
                                       'flat (ground %g m)\nevery cell in the same state' % c['z0']),
            ha='center', va='center')
    F.label(a, L / 2, ny * dx * 0.30, T('一様な雨 %g mm/h(0〜%g 分)' % (rmax, tend),
                                       'uniform rain %g mm/h (0–%g min)' % (rmax, tend)), ha='center', va='center')
    F.dim(a, (0, -9), (L, -9), '%g m (%d %s)' % (L, nx, T('セル', 'cells')))
    F.dim(a, (-9, 0), (-9, ny * dx), '%g m' % (ny * dx), rotation=90)
    F.note(a, L / 2, -17, T('太線: 閉じた壁。Δx = Δy = %g m' % dx, 'thick line: closed walls; Δx = Δy = %g m' % dx),
           ha='center', va='top')
    a.set_xlim(-18, L + 5)
    a.set_ylim(-26, ny * dx + 6)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面', '(a) Plan'))

    # (b) 1 セルの柱(縮尺なし): 雨 → 地表 → バケツ型の浸透 → 地下の貯留 hg → 蒸発散
    b.set_xlim(0, 1)
    b.set_ylim(0, 1)
    b.axis('off')
    b.set_title(T('(b) 1 セルの水の行き先(縮尺なし)', '(b) Where the water goes in one cell (not to scale)'))
    x0, w = 0.10, 0.36
    top = 0.62                                   # 地表
    F.rect(b, x0, 0.08, w, top - 0.08, F.GROUND, ec=F.GROUND_LINE, lw=0.6)
    hfill = 0.08 + (top - 0.08) * 0.481          # 雨の後の貯留(容量に対する割合 0.048/0.1)
    F.rect(b, x0, 0.08, w, hfill - 0.08, F.WATER, ec='none')
    F.note(b, x0 + w / 2, 0.08 + (hfill - 0.08) / 2, T('地下の貯留 hg', 'storage hg'), ha='center', va='center',
           color=F.TEXT)
    b.plot([x0, x0 + w], [top, top], color=F.GROUND_LINE, lw=1.2)
    for xa in (x0 + 0.05, x0 + 0.14, x0 + 0.23):
        F.arrow(b, (xa, 0.94), (xa, top + 0.08), color=F.FLOW, lw=1.2)
    F.note(b, x0 + 0.14, 0.955, T('雨 %g mm/h' % rmax, 'rain %g mm/h' % rmax), ha='center', va='bottom', color=F.TEXT)
    F.arrow(b, (x0 + 0.05, top + 0.02), (x0 + 0.05, top - 0.12), color=F.FLOW, lw=1.2)
    F.note(b, x0 + 0.07, top - 0.07, T('浸透\n≤ %g mm/h' % c['infil'], 'infiltration\n≤ %g mm/h' % c['infil']),
           ha='left', va='center', fontsize=7.5)
    F.arrow(b, (x0 + w - 0.04, hfill - 0.02), (x0 + w - 0.04, 0.93), color=F.TEXT2, lw=1.2)
    F.note(b, x0 + w - 0.01, 0.93, T('蒸発散 E·Ks(hg)', 'evapotranspiration E·Ks(hg)'), ha='left', va='center',
           color=F.TEXT)
    # 抑制を始める貯留量(構成 a・b)と容量
    for tag, pf, _ in CASES:
        hl = hglim(nml(pf))
        if hl <= 0:
            continue
        y = 0.08 + (top - 0.08) * hl / c['cap']
        b.plot([x0 - 0.02, x0 + w + 0.02], [y, y], color=COL[tag], lw=1.2, ls=(0, (4, 2)))
        F.note(b, x0 + w + 0.04, y, T('%s: h_lim = %g m' % (tag, hl), '%s: h_lim = %g m' % (tag, hl)),
               ha='left', va='center', fontsize=7.5)
    F.note(b, x0 - 0.02, 0.08 + (top - 0.08) * 1.0 + 0.012, T('容量 %g m' % c['cap'], 'capacity %g m' % c['cap']),
           ha='right', va='bottom', fontsize=7.5)
    F.note(b, x0 + w + 0.04, hfill, T('雨の後 約 0.048 m', 'after the rain ≈ 0.048 m'), ha='left',
           va='center', fontsize=7.5)
    F.note(b, 0.0, 0.0, T('c は h_lim なし(Ks = 1)。地表の流れ・地下の流れなし', 'c has no h_lim (Ks = 1); no surface or subsurface flow'),
           ha='left', va='bottom', fontsize=7.5)

    # (c) 水分ストレス係数 Ks(hg)
    hg = np.linspace(0.0, 0.11, 400)
    for tag, pf, rd in CASES:
        hl = hglim(nml(pf))
        ks = np.minimum(1.0, hg / hl) if hl > 0 else np.ones_like(hg)
        k.plot(hg * 1e3, ks + (0.012 if tag == 'c' else 0.0), color=COL[tag], lw=1.6, label=name(tag, hl))
        r1 = [r for r in CK.log_rows(os.path.join(HERE, rd)) if r[0] >= T1 - 1e-9][0]
        k1 = min(1.0, r1[2] / hl) if hl > 0 else 1.0
        k.plot([r1[2] * 1e3], [k1 + (0.012 if tag == 'c' else 0.0)], marker='o', ms=6, color=COL[tag], mec='white',
               mew=0.8, ls='none', zorder=4)
    k.plot([], [], marker='o', ms=6, color=F.TEXT2, ls='none', label=T('1.5 時間(判定の起点)の貯留 H1', 'storage H1 at 1.5 h (start of the check)'))
    k.set_xlim(0, 110)
    k.set_ylim(0, 1.15)
    k.set_xlabel(T('地下の貯留 hg (mm)', 'groundwater storage hg (mm)'))
    k.set_ylabel(T('水分ストレス係数 Ks', 'water stress coefficient Ks'))
    k.set_title(T('(c) Ks = min(1, hg/h_lim)', '(c) Ks = min(1, hg/h_lim)'))
    k.legend(loc='lower right', fontsize=7.5)
    F.grid(k)
    fig.tight_layout()
    F.save(fig, 'setup.webp')


def result():
    c = common()
    e = c['pet'] * 1e-3 / 86400.0
    area = c['nx'] * c['ny'] * c['dx'] ** 2
    fig = F.plt.figure(figsize=(11.0, 7.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], hspace=0.38, wspace=0.5)
    a = fig.add_subplot(gs[0, :])
    b = fig.add_subplot(gs[1, 0])
    d = fig.add_subplot(gs[1, 1])

    # (a) 地下の貯留の時間変化と解析解
    tend = [r[0] for r in c['rain'] if r[1] > 0][-1] / 60.0
    a.axvspan(0, tend, color=F.WINDOW, lw=0, zorder=0)
    F.note(a, tend / 2, 2.0, T('雨', 'rain'), ha='center', va='bottom')
    a.axvline(T1, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(a, T1 + 0.2, 2.0, T('判定の起点 %.1f 時間' % T1, 'check starts at %.1f h' % T1), ha='left', va='bottom')
    dev = {}
    for tag, pf, rd in CASES:
        hl = hglim(nml(pf))
        rows = CK.log_rows(os.path.join(HERE, rd))
        t = np.array([r[0] for r in rows])
        hg = np.array([r[2] for r in rows])
        r1 = [r for r in rows if r[0] >= T1 - 1e-9]
        ta, h1 = r1[0][0], r1[0][2]
        tc = np.linspace(ta, c['tt'], 600)
        ex = np.array([CK.expected(h1, (x - ta) * 3600.0, e, hl) for x in tc])
        a.plot(tc, ex * 1e3, color=F.THEORY, lw=1.0, ls=(0, (5, 2)), zorder=2,
               label=T('解析解(1.5 時間の値 H1 から)', 'analytical solution (from H1 at 1.5 h)') if tag == 'a' else None)
        a.plot(t, hg * 1e3, ls='none', marker='o', ms=4, color=COL[tag], label=name(tag, hl), zorder=3)
        if 0 < hl * 1e3 < 60:
            a.axhline(hl * 1e3, color=COL[tag], lw=0.8, ls=(0, (1, 2)))
            tl = ta + (h1 - hl) / e / 3600.0
            F.note(a, tl + 0.5, hl * 1e3 + 2.0, T('%s: %.2f 時間で hg = h_lim。以後は指数減衰(時定数 h_lim/E = %.0f 時間)'
                                                  % (tag, tl, hl / e / 3600.0),
                                                  '%s: hg = h_lim at %.2f h, then exponential decay (h_lim/E = %.0f h)'
                                                  % (tag, tl, hl / e / 3600.0)), ha='left', va='bottom')
        elif hl > 0:
            F.note(a, 8.0, 47.5, T('%s: H1 < h_lim。はじめから指数減衰(時定数 %.0f 時間)' % (tag, hl / e / 3600.0),
                                   '%s: H1 < h_lim; exponential from the start (time constant %.0f h)'
                                   % (tag, hl / e / 3600.0)), ha='left', va='bottom')
        else:
            tz = ta + h1 / e / 3600.0
            F.note(a, 21.0, 1.5, T('%s: 速さ E で線形に減り、%.2f 時間で 0' % (tag, tz),
                                   '%s: linear at the rate E, 0 at %.2f h' % (tag, tz)), ha='right', va='bottom')
        devs = [(x, abs(h - CK.expected(h1, (x - ta) * 3600.0, e, hl)) / h1) for x, _, h, _ in r1[1:]]
        dev[tag] = (np.array([v[0] for v in devs]), np.array([v[1] for v in devs]), h1)
    a.set_xlim(0, c['tt'])
    a.set_ylim(0, 56)
    a.set_xlabel(T('時刻 (時間)', 'time (h)'))
    a.set_ylabel(T('地下の貯留 S_grnd (mm)', 'groundwater storage S_grnd (mm)'))
    a.set_title(T('(a) 地下の貯留(Log.txt の S_grnd、30 分ごと)と解析解', '(a) Groundwater storage (S_grnd in Log.txt, every 30 min) and the analytical solution'))
    a.legend(loc='upper right', fontsize=7.5)
    F.grid(a)

    # (b) 項目 2: 解析解とのずれ(H1 に対する比)
    floor = 1e-16
    b.axhspan(floor, TOL_DECAY, color=F.BAND, lw=0, zorder=0, label=T('許容(1e-9 以下)', 'tolerance (≤ 1e-9)'))
    for tag, pf, rd in CASES:
        t, v, h1 = dev[tag]
        pos = v > 0
        b.plot(t[pos], v[pos], ls='none', marker='o', ms=3.5, color=COL[tag], label=name(tag, hglim(nml(pf))))
        if (~pos).any():
            b.plot(t[~pos], np.full((~pos).sum(), floor * 1.6), ls='none', marker='v', ms=4, color=COL[tag])
    b.axhline(1e-14 / 0.048, color=F.TEXT2, lw=0.8, ls=(0, (2, 2)))
    F.note(b, c['tt'] - 0.3, 1e-14 / 0.048 * 1.6, T('Log の印字の最終桁 1e-14 m / H1', 'last printed digit of Log, 1e-14 m / H1'),
           ha='right', va='bottom', fontsize=7.5)
    F.note(b, 2.0, floor * 2.6, T('▼: ずれ 0', '▼: zero deviation'), ha='left', va='bottom', fontsize=7.5)
    b.set_yscale('log')
    b.set_xlim(0, c['tt'])
    b.set_ylim(floor, 1e-7)
    b.set_xlabel(T('時刻 (時間)', 'time (h)'))
    b.set_ylabel(T('|S_grnd − 解析解| / H1', '|S_grnd − analytical| / H1'))
    b.set_title(T('(b) 項目 2: 解析解とのずれ', '(b) Item 2: deviation from the analytical solution'))
    b.legend(loc='upper left', fontsize=7, ncol=2)
    F.grid(b)

    # (c) 項目 3〜5: 水の収支と水質の台帳の相対残差、地表に残る雨の物質
    items = []
    for tag, pf, rd in CASES:
        w = list(csv.reader(open(os.path.join(HERE, rd, 'wq.csv'))))
        v = dict(zip(w[0], (float(x) for x in w[-1])))
        ev = list(csv.DictReader(open(os.path.join(HERE, rd, 'evap.csv'))))
        rain = v['in_rain_g'] / area
        et = float(ev[-1]['ev_total_m3']) / area
        s = CK.log_rows(os.path.join(HERE, rd))[-1][3]
        items.append((T('%s: 水の収支' % tag, '%s: water balance' % tag), abs(s + et - rain) / rain, COL[tag]))
        if tag == 'a':
            worst = 0.0
            for r in w[1:]:
                q = dict(zip(w[0], (float(x) for x in r)))
                if q['in_rain_g'] > 0:
                    m = sum(q[k] for k in ('mass_surface_g', 'mass_gw_g', 'mass_pool_g', 'mass_dam_g', 'mass_rs_g'))
                    worst = max(worst, abs(q['in_rain_g'] - m) / q['in_rain_g'])
            items.append((T('a: 水質の台帳', 'a: water-quality ledger'), worst, COL[tag]))
            left = max(q['mass_surface_g'] / q['in_rain_g']
                       for q in (dict(zip(w[0], (float(x) for x in r))) for r in w[1:]) if q['in_rain_g'] > 0)
            items.append((T('a: 地表に残る雨の物質', 'a: rain mass left on the surface'), left, COL[tag]))
    yy = np.arange(len(items))[::-1]
    lo = 1e-11
    d.axvspan(lo, TOL_BAL, color=F.BAND, lw=0, zorder=0, label=T('許容(1e-6 以下)', 'tolerance (≤ 1e-6)'))
    for y0, (lab, val, col) in zip(yy, items):
        d.barh(y0, max(val, lo) - lo, left=lo, height=0.5, color=col)
        F.note(d, max(val, lo) * 1.5, y0, '%.2e' % val if val > 0 else T('0(一致)', '0 (exact)'), va='center', fontsize=7.5)
    d.set_xscale('log')
    d.set_xlim(lo, 1e-4)
    d.set_yticks(yy)
    d.set_yticklabels([it[0] for it in items])
    d.set_xlabel(T('相対の値(水の収支は 30 時間、台帳と地表の物質は全行の最大)',
                   'relative value (water balance at 30 h; ledger and surface mass: max over rows)'))
    d.set_title(T('(c) 項目 3〜5: 水の収支・台帳・地表の物質', '(c) Items 3–5: water balance, ledger, surface mass'))
    d.legend(loc='lower right', fontsize=7.5)
    F.grid(d, axis='x')
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
