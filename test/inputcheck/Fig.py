#!/usr/bin/env python3
"""test/inputcheck の図: 設定ファイルの最後の改行と、テキストの表の検査(developer.md §271)。

  python3 Fig.py        → figs/setup.svg(配置と表の書きかた)・figs/silent.svg(確かめずに読んだ標高)・
                          figs/storage.svg(水量の増え方)
  python3 Fig.py en     → en/figs/ に英語ラベル版

setup.svg と silent.svg は入力の定数(make_input.py)だけから描く。silent.svg の値は、Fortran の並びの読みの規則
(list_read)で作る。前の版(大きさを確かめない版)で同じ 4 つの表を読ませた計算の Z0000 と一致することを、手で確かめた。
storage.svg は ./Run.sh の結果(result_set_nonl・result_set_ignored の Log.txt)を読む。結果がなければ描かない。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
sys.path.insert(0, HERE)
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
from make_input import NX, NY, mask0, z0  # noqa: E402
from Check_inputcheck import E0, QP, QS, RAIN, AREA, log_storage  # noqa: E402

SOURCE, PUMP = (3, 3), (8, 6)          # 湧き出しとポンプのセル(boundary.txt・structure.txt)
PLAIN = '#f3f0ea'                      # 読まれた正しい値のセル
WRONG = '#fbd3c2'                      # 違う値が入ったセル
MONO = 'DejaVu Sans Mono' if F.EN else 'IPAGothic'      # 表の行の見本(等幅)


def cell(ax, i, j, text, color, fs=7.0, tc=None, weight='normal', **kw):
    """i 列 j 行(1 から。j は北から)のセルを塗って、値を書く"""
    F.rect(ax, i - 1, NY - j, 1, 1, color, ec='white', lw=1.0, **kw)
    if text:
        ax.text(i - 0.5, NY - j + 0.5, text, ha='center', va='center', fontsize=fs, color=tc or F.TEXT, weight=weight,
                zorder=5)


def frame(ax, nx=NX, ny=NY):
    """列と行の番号を付けて、軸を消す"""
    for i in range(1, nx + 1):
        F.note(ax, i - 0.5, NY + 0.12, '%d' % i, ha='center', va='bottom', fontsize=7)
    for j in range(1, ny + 1):
        F.note(ax, -0.12, NY - j + 0.5, '%d' % j, ha='right', va='center', fontsize=7)
    ax.set_xlim(-0.6, NX + 0.1)
    ax.set_ylim(-0.1, NY + 0.7)
    ax.axis('off')


def setup():
    fig = F.plt.figure(figsize=(12.0, 4.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.05], wspace=0.08)
    a, b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])

    # (a) 格子と標高。どのセルも違う値
    for j in range(1, NY + 1):
        for i in range(1, NX + 1):
            off = mask0(i, j) == 0
            cell(a, i, j, '%.2f' % z0(i, j), F.BAND if off else F.GROUND, tc=F.TEXT2 if off else F.TEXT)
    marks = [(SOURCE, F.FLOW, T('湧き出し 8 m³/s(設定ファイルの計算)', 'source, 8 m³/s (runs of the settings files)')),
             (PUMP, F.SERIES[1], T('ポンプ 2 m³/s、域外へ(同)', 'pump, 2 m³/s out of the domain (same)'))]
    for (i, j), color, _ in marks:
        F.rect(a, i - 1, NY - j, 1, 1, 'none', ec=color, lw=2.0, zorder=6)
    frame(a)
    a.legend([F.plt.Rectangle((0, 0), 1, 1, fc='none', ec=c, lw=2.0) for _, c, _ in marks]
             + [F.plt.Rectangle((0, 0), 1, 1, fc=F.BAND, ec='none')],
             [t for *_, t in marks] + [T('計算しないセル、マスク 0(表の計算)', 'not computed, mask 0 (runs of the tables)')],
             loc='upper left', bbox_to_anchor=(0.04, 0.0), ncol=1, borderaxespad=0.0, labelspacing=0.35)
    a.set_title(T('(a) 格子 10 列 × 8 行と、標高の表の値 (m)', '(a) Grid of 10 columns × 8 rows and the elevation table (m)'))

    # (b) 表の 3 行目の書きかた
    b.set_xlim(0, 10)
    b.set_ylim(-0.4, 12.6)
    b.axis('off')
    good = [(T('空白・タブ', 'blanks, tabs'), '10.31 10.32 10.33 10.34 10.35 …'),
            ('CSV', '10.31,10.32,10.33,10.34,10.35, …'),
            (T('指数', 'exponents'), '1.031E+01 1.032E+01 1.033E+01 …'),
            (T('1 行を折り返す', 'wrapped rows'), '10.31 10.32 10.33 10.34 ⏎ 10.35 …'),
            (T('同じ値の続き', 'repeat counts'), T('5*10.0 5*20.0(降水の表の 1 行)', '5*10.0 5*20.0 (a row of the rainfall map)'))]
    bad = [(T('数の途中の空白', 'blank in a number'), '10.31 10.32 10.33 10. 34 10.35 …'),
           (T('空のセル', 'empty cell'), '10.31,10.32,10.33,,10.35, …'),
           (T('値の代わりの /', 'slash for a value'), '10.31 10.32 10.33 / 10.35 …'),
           (T('数でない文字', 'not a number'), '10.31 10.32 10.33 nodata 10.35 …'),
           (T('大きさの違い', 'wrong size'), T('nx = 8(表は 10 列)、ny = 6(表は 8 行) など',
                                          'nx = 8 (10 columns), ny = 6 (8 rows) and others'))]
    y = 11.9
    for head, rows, color, mark in ((T('正しい書きかた(11 通り)の例: どれも同じ結果になる', 'Correct ways (11), for example: all give the same results'),
                                     good, F.SERIES[2], 'o'),
                                    (T('間違い(16 通り)の例: 間違えた所を示して止まる', 'Mistakes (16), for example: the run stops and shows the place'),
                                     bad, F.SERIES[7], 'x')):
        b.text(0.0, y, head, fontsize=8.5, color=F.TEXT, va='center', weight='normal')
        y -= 1.0
        for name, sample in rows:
            b.plot([0.2], [y], marker=mark, ms=5.5, color=color, mew=1.8)
            b.text(0.5, y, name, fontsize=8, color=F.TEXT, va='center')
            b.text(3.0, y, sample, fontsize=8, color=F.TEXT, va='center', family=MONO)
            y -= 0.92
        y -= 0.45
    b.set_title(T('(b) 標高の表の 3 行目を、いろいろな書きかたで書く', '(b) Line 3 of the elevation table written in different ways'))
    F.save(fig, 'setup.svg')


def list_read(rows, nx, ny):
    """Fortran の read(un,*) row で nx 個 × ny 行を読んだときの値(行ごとのセルの文字列から)。

    '' は空のセル(値を入れずに飛ばす)、'/' は読みの打ち切り。どちらも、配列に残っている 1 行北の値になる。余りは捨てる
    """
    buf, out = [None] * nx, []
    for r in rows[:ny]:
        for k, c in enumerate(r[:nx]):
            if c == '/':
                break
            if c:
                buf[k] = float(c)
        out.append(list(buf))
    return out


def silent():
    fig, axes = F.figure(2, 2, width=11.5, height=6.0)
    fig.subplots_adjust(wspace=0.08, hspace=0.26)
    base = [['%.2f' % z0(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)]

    def table(j, i, *values):
        """j 行 i 列目を values に替えた表"""
        t = [list(r) for r in base]
        t[j - 1][i - 1:i] = values
        return t

    cases = ((base, 8, 6, T('(a) nx = 8・ny = 6 と書いた: 北西の一部だけを読む',
                            '(a) nx = 8 and ny = 6: only the north-western part is read')),
             (table(3, 4, ''), NX, NY, T('(b) 空のセル(3 行目の 4 列目): 1 行北の値が入る',
                                         '(b) Empty cell (line 3, column 4): the value one row north')),
             (table(3, 4, '/'), NX, NY, T('(c) 値の代わりの /(同じ所): 残りが 1 行北の値になる',
                                          '(c) Slash (same place): the rest is the row to the north')),
             (table(3, 4, '10.', '34'), NX, NY, T('(d) 数の途中の空白(10. 34): 残りが右へ 1 つずれる',
                                                  '(d) Blank in a number (10. 34): the rest moves one cell right')))
    for ax, (rows, nx, ny, title) in zip(axes.flat, cases):
        got = list_read(rows, nx, ny)
        for j in range(1, NY + 1):
            for i in range(1, NX + 1):
                if i > nx or j > ny:
                    F.rect(ax, i - 1, NY - j, 1, 1, 'white', ec=F.GRID, lw=0.8)
                    ax.text(i - 0.5, NY - j + 0.5, '%.2f' % z0(i, j), ha='center', va='center', fontsize=7, color='#b5b5b5')
                    continue
                v, ok = got[j - 1][i - 1], abs(got[j - 1][i - 1] - z0(i, j)) < 1.0e-9
                cell(ax, i, j, '%.2f' % v, PLAIN if ok else WRONG)
        frame(ax)
        ax.set_title(title)
    handles = [F.plt.Rectangle((0, 0), 1, 1, fc=c, ec=e) for c, e in ((PLAIN, 'white'), (WRONG, 'white'), ('white', F.GRID))]
    fig.legend(handles, [T('表のとおりに読まれた値', 'read as written'), T('違う値が入ったセル', 'cells with a wrong value'),
                         T('読まれなかった値', 'values that were not read')], loc='lower center', ncol=3, bbox_to_anchor=(0.5, 0.03))
    F.save(fig, 'silent.svg')


def storage():
    runs = (('result_set_nonl', (QS - QP) / (NX * NY * AREA) + RAIN, F.SERIES[0], 'o',
             T('最後の改行がない設定(判定 1b)', 'settings without the last line break (1b)')),
            ('result_set_ignored', RAIN, F.SERIES[1], 's',
             T('湧き出しとポンプのグループを書かない(判定 1c)', 'without the source and pump groups (1c)')))
    if not all(os.path.exists(os.path.join(HERE, d, 'Log.txt')) for d, *_ in runs):
        print('storage.svg: no results; run ./Run.sh first')
        return
    s0 = E0 - sum(z0(i, j) for i in range(1, NX + 1) for j in range(1, NY + 1)) / (NX * NY)
    fig, ax = F.figure(width=7.2, height=3.9)
    F.grid(ax)
    for k, (d, rate, color, mk, name) in enumerate(runs):
        sim = log_storage(os.path.join(HERE, d))
        ax.plot([0, 120], [s0, s0 + rate * 120.0], color=F.THEORY, lw=1.2, zorder=2,
                label=T('理論の直線', 'theory') if k == 0 else None)
        ax.plot([t for t, _ in sim], [s for _, s in sim], ls='none', marker=mk, ms=6.5, color=color, mec='white', mew=0.8,
                zorder=3, label=name)
        F.note(ax, 121.5, s0 + rate * 120.0, '%.4f m' % sim[-1][1], ha='left', va='center', color=F.TEXT)
    ax.set_xlim(-3, 136)
    ax.set_ylim(1.488, 1.618)
    ax.set_xticks(range(0, 121, 20))
    ax.set_xlabel(T('時刻 (s)', 'time (s)'))
    ax.set_ylabel(T('平均の水深 S (m)', 'mean water depth S (m)'))
    ax.legend(loc='upper left')
    F.save(fig, 'storage.svg')


if __name__ == '__main__':
    setup()
    silent()
    storage()
