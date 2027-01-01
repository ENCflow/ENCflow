#!/usr/bin/env python3
"""test/stopfile の図: 合図のファイルで計算を切り上げる検定(developer.md §279)。

  python3 Fig.py        → figs/setup.svg(池と、比べる計算)・figs/parts.svg(切り上げた計算と続きの計算)
  python3 Fig.py en     → en/figs/ に英語ラベル版

setup.svg は設定だけから描く。parts.svg は ./Run.sh の結果(result_cut・result_cont・result_full)を読む。
切り上げたステップは計算のたびに変わるので、結果から読んで図に書く。結果がなければ parts.svg は描かない。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from Check_stopfile import DT, MORE, csv, ended  # noqa: E402

NX, NY, DX = 40, 16, 10.0              # param.txt の格子
CHILD = (11, 5, 20, 8)                 # nest.txt の i0・j0 と、子の範囲(親のセルの数)
PROBE, LINE = (40, 8), 20              # プローブのセルと、測線の列
ROW = 8                                # parts.svg (b) で見る行(北から)
FIRST, SECOND, WHOLE = F.SERIES[0], F.SERIES[1], '#b9b9b9'


def setup():
    fig = F.plt.figure(figsize=(12.0, 3.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.15], wspace=0.1)
    a, b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])

    # (a) 池。北が上
    lx, ly = NX * DX, NY * DX
    F.rect(a, 0, 0, lx, ly, F.WATER)
    F.cellgrid(a, 0, lx, 0, ly, DX, DX, color='#d8e8fb', lw=0.4)
    F.rect(a, 0, 0, lx, ly, 'none', ec=F.WALL, lw=2.5, zorder=6)
    i0, j0, ni, nj = CHILD
    F.rect(a, (i0 - 1) * DX, ly - (j0 - 1 + nj) * DX, ni * DX, nj * DX, 'none', ec=F.SERIES[6], lw=1.6, zorder=6)
    F.label(a, (i0 - 1) * DX + 4, ly - (j0 - 1 + nj) * DX + 5, T('子格子(ネストの計算だけ)', 'child grid (nested runs only)'), va='bottom')
    x = (LINE - 0.5) * DX
    a.plot([x, x], [0.5 * DX, ly - 0.5 * DX], color=F.SERIES[1], lw=1.6, zorder=7)
    F.label(a, x + 4, ly - 6, T('測線', 'transect'), va='top')
    F.probe(a, (PROBE[0] - 0.5) * DX, ly - (PROBE[1] - 0.5) * DX)
    F.label(a, (PROBE[0] - 1.2) * DX, ly - (PROBE[1] - 0.5) * DX, T('プローブ', 'probe'), ha='right', va='center')
    F.arrow(a, (40.0, 104.0), (76.0, 92.0))
    F.label(a, 8.0, 118.0, T('初めの流れ', 'initial flow'), va='bottom')
    F.note(a, 0, -7, T('縁は壁(水は出ていかない)。水深 1 m、雨 120 mm/h', 'walls all round (no outflow); depth 1 m, rain 120 mm/h'), va='top')
    a.set_xlim(-6, lx + 6)
    a.set_ylim(-26, ly + 6)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title(T('(a) 池: 40 × 16 セル、Δx = Δy = 10 m(北が上)', '(a) Pond: 40 × 16 cells, Δx = Δy = 10 m (north is up)'))

    # (b) 比べる計算。横は時刻
    rows = ((3.0, 0.0, 5.0, FIRST, 'cut', T('合図で切り上げる', 'ended by the signal')),
            (2.0, 0.0, 5.0, WHOLE, 'tt', T('終わりの時刻 tt を N Δt にする', 'the end tt set to N Δt')),
            (1.0, 5.0, 8.0, SECOND, 'cont', T('cut の状態から続ける', 'continued from cut')),
            (0.0, 0.0, 8.0, WHOLE, 'full', T('通しの計算', 'uninterrupted run')))
    for y, x0, x1, color, name, text in rows:
        F.rect(b, x0, y - 0.17, x1 - x0, 0.34, color, zorder=3)
        b.text(-0.15, y, name, ha='right', va='center', fontsize=9, color=F.TEXT)
        b.text(x0 + 0.12, y + 0.23, text, ha='left', va='bottom', fontsize=8, color=F.TEXT)
    b.plot([5.0, 5.0], [-0.45, 3.55], color=F.TEXT2, lw=0.8, ls=(0, (3, 3)), zorder=2)
    b.plot([5.0], [3.0], marker='v', ms=8, color=F.SERIES[7], mec='white', mew=0.8, zorder=6)
    F.label(b, 5.15, 3.0, T('stop.txt を見つける', 'stop.txt is found'), va='center')
    F.arrow(b, (5.0, 2.72), (5.0, 1.22), color=F.TEXT2, lw=1.0)
    F.label(b, 5.12, 2.0, T('保存した状態', 'saved state'), va='center')
    F.arrow(b, (0.0, -0.45), (8.6, -0.45), color=F.TEXT2, lw=0.9)
    for x, text in ((0.0, '0'), (5.0, 'N Δt'), (8.0, '(N + %d) Δt' % MORE)):
        b.text(x, -0.58, text, ha='center', va='top', fontsize=8, color=F.TEXT2)
    b.text(8.7, -0.45, T('時刻', 'time'), ha='left', va='center', fontsize=8, color=F.TEXT2)
    b.set_xlim(-0.9, 9.4)
    b.set_ylim(-0.95, 3.8)
    b.axis('off')
    b.set_title(T('(b) 比べる計算。N は、切り上げたステップ', '(b) Runs that are compared; N is the step where the run ended'))
    F.save(fig, 'setup.svg')


def numbers(path):
    with open(path) as f:
        return [[float(x) for x in ln.split()] for ln in f]


def probe(run):
    """(時刻 s, 水位の、初めからの上がり m)"""
    w = [[float(x) for x in ln.split(',')] for ln in csv(os.path.join(HERE, 'result_' + run, 'probes', 'probe0001.csv'))]
    return [60.0 * r[1] for r in w], [r[2] + r[3] - 1.0 for r in w]


def parts():
    if not all(os.path.exists(os.path.join(HERE, 'result_' + d, 'V9999.txt')) for d in ('cut', 'cont', 'full')):
        print('parts.svg: no results; run ./Run.sh first')
        return
    fig, (a, b) = F.figure(1, 2, width=12.0, height=3.9)
    fig.subplots_adjust(wspace=0.2)
    names = {'full': T('通しの計算', 'uninterrupted run'), 'cut': T('切り上げた計算', 'the run that was ended'),
             'cont': T('続きの計算', 'the continued run')}

    with open(os.path.join(HERE, 'logs', 'cut.log'), encoding='utf-8') as f:
        n = ended(f.read().splitlines(), 'result_cut')
    for run, color, lw in (('full', WHOLE, 5.0), ('cut', FIRST, 1.5), ('cont', SECOND, 1.5)):
        t, h = probe(run)
        a.plot(t, h, color=color, lw=lw, label=names[run], solid_capstyle='butt', zorder=2 if run == 'full' else 3)
        v = numbers(os.path.join(HERE, 'result_' + run, 'V9999.txt'))[ROW - 1]
        b.plot([(i + 0.5) * DX for i in range(NX)], v, color=color, lw=lw, label=names[run], solid_capstyle='butt',
               zorder=2 if run == 'full' else 3)
    F.grid(a)
    a.axvline(n * DT, color=F.TEXT2, lw=0.8, ls=(0, (3, 3)))
    a.set_ylim(a.get_ylim()[0], a.get_ylim()[1] + 0.07)
    F.note(a, n * DT + 10, a.get_ylim()[1], T('ここで切り上げた(%.0f s)' % (n * DT), 'ended here (%.0f s)' % (n * DT)), va='top')
    a.set_xlabel(T('時刻 (s)', 'time (s)'))
    a.set_ylabel(T('水位の、初めからの上がり (m)', 'rise of the water level (m)'))
    a.set_title(T('(a) 東の壁ぎわ(プローブ)の水位', '(a) Water level at the eastern wall (probe)'))
    F.grid(b)
    b.set_xlim(0, NX * DX)
    b.set_xlabel(T('西の壁からの距離 (m)', 'distance from the western wall (m)'))
    b.set_ylabel(T('最大流速 (m/s)', 'maximum speed (m/s)'))
    b.set_title(T('(b) 池の中ほどの行の最大流速(V9999)', '(b) Maximum speed (V9999) along the middle row'))
    fig.subplots_adjust(bottom=0.22)
    fig.legend(*b.get_legend_handles_labels(), loc='lower center', ncol=3, bbox_to_anchor=(0.5, 0.0))
    F.save(fig, 'parts.svg')
    print('the run ended at step %d' % n)


if __name__ == '__main__':
    setup()
    parts()
