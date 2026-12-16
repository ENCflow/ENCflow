#!/usr/bin/env python3
"""test/gwdefault の図: 地下水モジュールの既定値の同値検定(最小入力と既定値の明示)。

  python3 Fig.py        → figs/setup.webp(配置)・figs/result.webp(結果)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param_<tag>.txt・param_<tag>x.txt・data_gwdefault/z.txt)から描く。既定値の一覧は、
param_<tag>x.txt にだけ書いてある値(0 でないもの = 既定値の明示、0 = 既定を置かない値の明示)を数える。
結果図は ./Run.sh の画面の記録(Screen.log)と結果(result_<tag>/・result_<tag>x/)を読む。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

TAGS = 'abcd'
NAME = {'a': T('a バケツ', 'a bucket'),
        'b': T('b Green-Ampt + 側方流動 + 風化基岩層', 'b Green-Ampt + lateral flow + weathered bedrock'),
        'c': T('c Green-Ampt + 凍土', 'c Green-Ampt + frozen soil'),
        'd': T('d Green-Ampt + 管路連続体層', 'd Green-Ampt + conduit layer')}
SHORT = {'a': T('a バケツ\n   (既定値 %d 個)', 'a bucket\n   (%d defaults)'),
         'b': T('b Green-Ampt + 側方流動\n   + 風化基岩層(既定値 %d 個)', 'b Green-Ampt + lateral flow\n   + weathered bedrock (%d defaults)'),
         'c': T('c Green-Ampt + 凍土\n   (気温 −8.64 ℃。既定値 %d 個)', 'c Green-Ampt + frozen soil\n   (air −8.64 °C; %d defaults)'),
         'd': T('d Green-Ampt + 管路連続体層\n   (相手は土層。既定値 %d 個)', 'd Green-Ampt + conduit layer\n   (exchange with soil; %d defaults)')}
COL = dict(zip(TAGS, F.SERIES))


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


def explicit(tag):
    """param_<tag>x.txt にだけある値: (既定値の明示の一覧, 0 の明示の一覧)。並びはファイルの順。"""
    mini = nml(os.path.join(HERE, 'param_%s.txt' % tag))
    full = nml(os.path.join(HERE, 'param_%sx.txt' % tag))
    only = [(k, v) for k, v in full.items() if k not in mini]
    return [(k[1], v) for k, v in only if float(v) != 0.0], [(k[1], v) for k, v in only if float(v) == 0.0]


def given(tag):
    """両方の入力に書いてある地下水・気象の値(既定ではない与件)。"""
    mini = nml(os.path.join(HERE, 'param_%s.txt' % tag))
    keep = ('list_gwflow_conduit', 'list_meteo')
    out = [(k[1], v) for k, v in mini.items() if k[0] in keep]
    if ('list_geoinfo', 'sy0') in mini:
        out.insert(0, ('sy0', mini[('list_geoinfo', 'sy0')]))
    return out


def default_lines():
    """Screen.log の run ごとの "(default)" の行(名前・表示値)。"""
    runs, cur = {}, None
    for line in open(os.path.join(HERE, 'Screen.log'), encoding='utf-8', errors='replace'):
        m = re.match(r'reading list_sysparam in param_(\w+)\.txt', line)
        if m:
            cur = m.group(1)
            runs.setdefault(cur, [])
        elif cur and line.rstrip().endswith('(default)'):
            m = re.match(r'\s*\w+: (\w+) = (\S+)', line)
            runs[cur].append((m.group(1), float(m.group(2))))
    return runs


def num(v):
    x = float(v)
    return ('%g' % x).replace('e-0', 'e-')


def setup():
    p = nml(os.path.join(HERE, 'param_bx.txt'))
    nx, ny = int(p[('list_geoinfo', 'nx')]), int(p[('list_geoinfo', 'ny')])
    dx = float(p[('list_geoinfo', 'dx')])
    h0 = float(p[('list_initial', 'h0')])
    sd0 = float(p[('list_geoinfo', 'sd0')])
    z = np.loadtxt(os.path.join(HERE, 'data_gwdefault', 'z.txt'))
    slope = (z[0, 0] - z[0, -1]) / ((nx - 1) * dx)

    fig = F.plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.35], width_ratios=[1.0, 1.15], hspace=0.30, wspace=0.16)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, :])

    # (a) 平面: 閉じた一様斜面
    F.rect(a, 0, 0, nx * dx, ny * dx, F.WATER, zorder=0)
    xc = (np.arange(nx) + 0.5) * dx
    yc = (np.arange(ny) + 0.5) * dx
    a.contour(xc, yc[::-1], z, levels=np.arange(0.5, 4.0, 0.5), colors=F.TEXT2, linewidths=0.6)
    for lev in np.arange(0.5, 4.0, 0.5):
        xl = np.interp(-lev, -z[0], xc)
        F.note(a, xl, ny * dx + 0.6, '%.1f' % lev, ha='center', va='bottom', fontsize=7)
    F.note(a, nx * dx + 0.6, ny * dx + 0.6, 'm', ha='left', va='bottom', fontsize=7)
    F.rect(a, 0, 0, nx * dx, ny * dx, 'none', ec=F.WALL, lw=2.4, zorder=5)
    F.arrow(a, (14, 10), (26, 10), color=F.FLOW)
    F.label(a, 20, 12.2, T('下り勾配', 'downslope'), ha='center', va='bottom')
    F.label(a, 20, 4.0, T('全セルに初期水深 %g cm' % (h0 * 100), 'initial depth %g cm in every cell' % (h0 * 100)),
            ha='center', va='center')
    F.dim(a, (0, -2.2), (nx * dx, -2.2), '%g m (%d %s)' % (nx * dx, nx, T('セル', 'cells')))
    F.dim(a, (-2.2, 0), (-2.2, ny * dx), '%g m' % (ny * dx), rotation=90)
    F.note(a, nx * dx / 2, -3.6, T('太線: 閉じた壁(4 辺とも)', 'thick line: closed walls on all 4 sides'),
           ha='center', va='top')
    a.set_xlim(-4.5, nx * dx + 2)
    a.set_ylim(-5.6, ny * dx + 2.4)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 平面(Δx = Δy = %g m。細線: 地盤高の等高線)' % dx,
                  '(a) Plan (Δx = Δy = %g m; thin lines: ground contours)' % dx))

    # (b) 縦断: 地盤・土層の底・初期の水
    zr = z[0]
    xs, zs = F.steps(xc, zr)
    zmin = zr.min() - sd0 - 0.7
    b.fill_between(xs, zs - sd0, zs, color=F.GROUND, lw=0, zorder=1)
    b.fill_between(xs, zmin, zs - sd0, color=F.HIGH, lw=0, zorder=1, alpha=0.45)
    b.plot(xs, zs, color=F.GROUND_LINE, lw=0.9, zorder=3)
    b.plot(xs, zs - sd0, color=F.GROUND_LINE, lw=0.7, ls=(0, (3, 2)), zorder=3)
    b.plot(xs, zs + h0, color=F.WATER_LINE, lw=1.4, zorder=4)
    for xw in (0.0, nx * dx):
        b.plot([xw, xw], [zmin, zr.max() + 0.8], color=F.WALL, lw=2.4, zorder=5)
    F.label(b, 9.0, zr[8] + 0.55, T('水面(初期水深 %g cm)' % (h0 * 100), 'water surface (initial depth %g cm)' % (h0 * 100)),
            ha='left', va='bottom')
    F.label(b, 25.0, zr[25] - 0.5, T('土層(構成 b・c・d)', 'soil layer (configurations b, c, d)'), ha='left', va='center')
    F.dim(b, (31.5, zr[31] - sd0), (31.5, zr[31]), 'sd0 = %g m' % sd0, offset=(2.6, 0.0))
    F.label(b, 4.0, zr.min() - sd0 - 0.35, T('構成 b の風化基岩層、構成 d の管路は (c)', 'weathered bedrock of b and conduits of d: see (c)'),
            ha='left', va='center')
    F.note(b, nx * dx - 0.5, zr.max() + 0.45, T('勾配 %.1f' % slope, 'slope %.1f' % slope), ha='right')
    b.set_xlim(-1.5, nx * dx + 1.5)
    b.set_ylim(zmin, zr.max() + 0.9)
    b.set_xlabel('x (m)')
    b.set_ylabel(T('標高 (m)', 'elevation (m)'))
    b.set_title(T('(b) 縦断(どの行も同じ。両端は壁)', '(b) Long section (every row is the same; walls at both ends)'))
    F.grid(b)

    # (c) 構成ごとの層と、値の出どころ
    c.set_xlim(0, 4)
    c.set_ylim(0, 1)
    c.axis('off')
    c.set_title(T('(c) 4 つの構成の層と値(層の厚さは縮尺なし)', '(c) Layers and values of the 4 configurations (layers not to scale)'))
    for k, tag in enumerate(TAGS):
        x0 = k + 0.03
        top = 0.84
        dflt, zero = explicit(tag)
        F.label(c, x0, 0.985, SHORT[tag] % len(dflt), ha='left', va='top', fontsize=8.5, bbox=None)
        # 層の柱(縮尺なし)
        w = 0.20
        F.rect(c, x0, top - 0.05, w, 0.05, F.WATER, ec=F.WATER_LINE, lw=0.6)
        if tag == 'a':
            F.rect(c, x0, top - 0.32, w, 0.27, F.GROUND, ec=F.GROUND_LINE, lw=0.6)
            F.note(c, x0 + w / 2, top - 0.185, T('容量\nc', 'capacity\nc'), ha='center', va='center', fontsize=7)
        else:
            F.rect(c, x0, top - 0.32, w, 0.27, F.GROUND, ec=F.GROUND_LINE, lw=0.6)
            F.note(c, x0 + w / 2, top - 0.185, T('土層\nsd0', 'soil\nsd0'), ha='center', va='center', fontsize=7)
        F.arrow(c, (x0 + w * 0.5, top - 0.02), (x0 + w * 0.5, top - 0.10), color=F.FLOW, lw=1.2)
        if tag == 'b':
            F.rect(c, x0, top - 0.62, w, 0.30, F.HIGH, ec=F.GROUND_LINE, lw=0.6)
            F.note(c, x0 + w / 2, top - 0.47, T('層 2\nd2', 'layer 2\nd2'), ha='center', va='center', fontsize=7)
            F.arrow(c, (x0 + w * 0.5, top - 0.28), (x0 + w * 0.5, top - 0.37), color=F.FLOW, lw=1.2)
            c.annotate('', xy=(x0 + w + 0.03, top - 0.25), xytext=(x0 - 0.03, top - 0.25),
                       arrowprops=dict(arrowstyle='<|-|>', color=F.FLOW, lw=1.0, mutation_scale=8))
        if tag == 'd':
            F.rect(c, x0, top - 0.62, w, 0.30, 'white', ec=F.GROUND_LINE, lw=0.6)
            F.rect(c, x0 + 0.03, top - 0.56, w - 0.06, 0.07, 'white', ec=F.WALL, lw=1.0, zorder=2)
            F.note(c, x0 + w / 2, top - 0.60, T('管路', 'conduit'), ha='center', va='top', fontsize=7)
            c.annotate('', xy=(x0 + w * 0.8, top - 0.49), xytext=(x0 + w * 0.8, top - 0.30),
                       arrowprops=dict(arrowstyle='<|-|>', color=F.FLOW, lw=1.0, mutation_scale=8))
            c.annotate('', xy=(x0 + w * 0.22, top - 0.49), xytext=(x0 + w * 0.22, top - 0.02),
                       arrowprops=dict(arrowstyle='-|>', color=F.FLOW, lw=1.0, mutation_scale=8, ls=(0, (2, 1.5))))
        # 値の一覧
        rows = [(n, v, 'd') for n, v in dflt] + [(n, v, 'z') for n, v in zero] + [(n, v, 'g') for n, v in given(tag)]
        y = top - 0.005
        for n, v, kind in rows:
            txt = '%s = %s' % (n, num(v))
            kw = dict(ha='left', va='top', fontsize=7.6)
            if kind == 'd':
                F.label(c, x0 + w + 0.04, y, txt, bbox=dict(fc=F.WINDOW, ec='none', pad=0.8), **kw)
            elif kind == 'z':
                F.note(c, x0 + w + 0.04, y, txt, style='italic', **kw)
            else:
                F.label(c, x0 + w + 0.04, y, txt, bbox=None, **kw)
            y -= 0.058
    F.label(c, 0.03, -0.03, T('黄色の地: 最小入力で省く既定値(Run.sh が "(default)" の表示を数える)',
                             'yellow box: default omitted from the minimal input (Run.sh counts the "(default)" lines)'),
            ha='left', va='top', bbox=dict(fc=F.WINDOW, ec='none', pad=0.8))
    F.note(c, 0.03, -0.085, T('斜体: 0 の明示(0 に意味があり既定を置かない。省いても同じ値)',
                             'italic: explicit 0 (0 has a meaning, no default; omitting it gives the same value)'),
           ha='left', va='top', style='italic')
    F.label(c, 0.03, -0.14, T('地なし: 両方の入力に書く与件', 'plain: given in both inputs'), ha='left', va='top', bbox=None)
    F.note(c, 0.03, -0.195,
           T('矢印: 鉛直の浸透(a〜d)、層 1 の側方流動(b)、層 1 → 層 2 の浸透(b)、枡から管路への流入(d、破線)、管路と土層の交換(d)',
             'arrows: vertical infiltration (a–d), lateral flow in layer 1 (b), layer 1 → layer 2 (b), inlets into the '
             'conduits (d, dashed), exchange between conduits and soil (d)'),
           ha='left', va='top')
    F.save(fig, 'setup.webp')


def result():
    runs = default_lines()
    fig, (a, b) = F.figure(1, 2, width=11.0, height=4.4, gridspec_kw=dict(width_ratios=[1.0, 1.25]))

    # (a) "(default)" の行数: 最小入力の run と明示の run、期待値(param_<tag>x.txt の 0 でない値の数)
    yy = np.arange(len(TAGS))[::-1].astype(float)
    total, expect, allok = 0, 0, True
    for y0, tag in zip(yy, TAGS):
        lines = runs.get(tag, [])
        dflt, _ = explicit(tag)
        exp = dict((n, float(v)) for n, v in dflt)
        ok = all(abs(val - exp.get(n, np.nan)) <= 5e-5 * max(1.0, abs(val)) for n, val in lines)
        a.barh(y0 + 0.17, len(lines), height=0.3, color=F.SERIES[0], label=T('最小入力の run', 'minimal input') if tag == 'a' else None)
        nxl = len(runs.get(tag + 'x', []))
        a.barh(y0 - 0.17, max(nxl, 0.04), height=0.3, color=F.SERIES[1],
               label=T('既定値を明示した run', 'explicit defaults') if tag == 'a' else None)
        a.plot([len(dflt)] * 2, [y0 - 0.38, y0 + 0.38], color=F.THEORY, lw=1.6,
               label=T('期待(明示した既定値の数)', 'expected (number of explicit defaults)') if tag == 'a' else None)
        F.note(a, len(lines) + 0.25, y0 + 0.17, '%d%s' % (len(lines), '' if ok else T('(表示値 ≠ 明示値)', ' (printed ≠ explicit)')),
               va='center', fontsize=7.5)
        allok = allok and ok
        F.note(a, max(nxl, 0.04) + 0.25, y0 - 0.17, '%d' % nxl, va='center', fontsize=7.5)
        total += len(lines)
        expect += len(dflt)
    a.set_yticks(yy)
    a.set_yticklabels([NAME[t].split(' ')[0] for t in TAGS])
    a.set_xlim(0, 13.5)
    a.set_ylim(-0.8, len(TAGS) - 0.2)
    a.set_xlabel(T('"(default)" の行数', 'number of "(default)" lines'))
    a.set_ylabel(T('構成', 'configuration'))
    a.set_title(T('(a) 既定値の表示(合計 %d、期待 %d)' % (total, expect),
                  '(a) Defaults displayed (total %d, expected %d)' % (total, expect)))
    if allok:
        F.note(a, 13.3, -0.62, T('表示された値はすべて param_<構成>x.txt の明示値と同じ',
                                 'every printed value equals the explicit value in param_<tag>x.txt'),
               ha='right', va='center', fontsize=7.5)
    a.legend(loc='upper right')
    F.grid(a, axis='x')

    # (b) 900 s の地下の貯留 Hg の縦断。線: 最小入力、白抜きの印: 明示。理論: 湛水し続けたセルの K·T など
    p = nml(os.path.join(HERE, 'param_bx.txt'))
    nx, dx = int(p[('list_geoinfo', 'nx')]), float(p[('list_geoinfo', 'dx')])
    tt = float(p[('list_sysparam', 'tt')])
    xc = (np.arange(nx) + 0.5) * dx
    h = np.loadtxt(os.path.join(HERE, 'result_a', 'H0001.txt')).mean(axis=0)
    wet = np.where(h > 0)[0]
    x1, x2 = xc[wet[0]] - dx / 2, xc[wet[-1]] + dx / 2
    F.rect(b, x1, -0.75, x2 - x1, 6.55, F.WINDOW, zorder=0)
    F.note(b, (x1 + x2) / 2, 5.55, T('900 s に\n湛水している列', 'ponded\nat 900 s'), ha='center', va='top')
    # 湛水し続けたセルの理論値(mm)。値は明示の入力から読む
    pa, pb, pc, pd = (nml(os.path.join(HERE, 'param_%sx.txt' % t)) for t in TAGS)
    mmh = tt / 3600.0                            # mm/h × tt → mm
    kt = float(pa[('list_gwflow_bucket', 'gw_infil_mmh')]) * mmh
    kb = (float(pb[('list_gwflow_greenampt', 'gw_ksv_mmh')]) - float(pb[('list_gwflow_layer2', 'gw2_infil_mmh')])) * mmh
    fi = -float(pc[('list_meteo', 'temp0')]) * tt / 86400.0          # 900 s 後の凍結指数(℃·day)
    fa = 1.0 - 0.5 * fi / float(pc[('list_gwflow_frost', 'fro_fifull')])   # 低減係数の時間平均
    kd = (float(pd[('list_gwflow_greenampt', 'gw_ksv_mmh')]) + float(pd[('list_gwflow_conduit', 'gwc_leak_mmh')])) * mmh
    theo = [(kt, T('a: K·T = %.2f mm\n(c: ×%.4f で %.2f mm)' % (kt, fa, kt * fa),
                   'a: K·T = %.2f mm\n(c: ×%.4f, %.2f mm)' % (kt, fa, kt * fa))),
            (kb, T('b: (K − K₂)·T = %.2f mm' % kb, 'b: (K − K₂)·T = %.2f mm' % kb)),
            (kd, T('d: 浸透 + 漏水\n= %.1f mm' % kd, 'd: infiltration\n+ leakage = %.1f mm' % kd))]
    for k, (v, lab) in enumerate(theo):
        F.rect(b, x1, v - 0.05, x2 - x1, 0.1, F.BAND, zorder=0.5, label=T('出力の丸め(±0.05 mm)', 'output rounding (±0.05 mm)') if k == 0 else None)
        b.plot([x1, x2], [v, v], color=F.THEORY, lw=1.2, ls=(0, (4, 2)), zorder=2,
               label=T('理論(湛水し続けたセル)', 'theory (cells ponded throughout)') if k == 0 else None)
        F.note(b, x2 + 0.5, v + (0.12 if k == 0 else (-0.1 if k == 1 else 0.0)), lab, ha='left', va='center', fontsize=7.5,
               clip_on=False)
    for tag in TAGS:
        g = np.loadtxt(os.path.join(HERE, 'result_%s' % tag, 'Hg0001.txt')).mean(axis=0) * 1000.0
        gx = np.loadtxt(os.path.join(HERE, 'result_%sx' % tag, 'Hg0001.txt')).mean(axis=0) * 1000.0
        b.plot(xc, g, color=COL[tag], lw=2.8 if tag == 'a' else 1.2, label=NAME[tag], zorder=3)
        b.plot(xc, gx, ls='none', marker='o', ms=4.2, mfc='none', mec=COL[tag], mew=0.9, zorder=4)
    b.plot([], [], ls='none', marker='o', ms=4.2, mfc='none', mec=F.TEXT2, label=T('白抜きの印: 明示の run', 'open markers: explicit run'))
    F.note(b, 12.0, -0.32, T('d: 土層の水が管路へ移る(Hg = 0)', 'd: soil water drains into the conduits (Hg = 0)'),
           ha='center', va='top', fontsize=7.5)
    F.note(b, 33.0, 1.25, T('a と c は\n出力の桁で重なる', 'a and c coincide\nat the output digits'), ha='right', va='bottom', fontsize=7.5)
    b.set_xlim(0, nx * dx)
    b.set_ylim(-0.75, 5.8)
    b.set_xlabel(T('x (m)(右が下流の壁)', 'x (m) (the downstream wall is on the right)'))
    b.set_ylabel(T('地下の貯留 Hg(層 1)(mm)', 'groundwater storage Hg, layer 1 (mm)'))
    b.set_title(T('(b) 900 s の地下の貯留(行の平均)', '(b) Groundwater storage at 900 s (row mean)'))
    b.legend(loc='upper left', bbox_to_anchor=(0.0, 0.93), fontsize=7.5)
    F.grid(b)
    fig.tight_layout()
    F.save(fig, 'result.webp')


if __name__ == '__main__':
    setup()
    result()
