"""overview_coupling: four ways to compute several processes together, and where ENCflow stands."""
import math
from _overview import *

T = {'ja': {
    'title': 'いくつもの過程を一緒に計算する 4 つのつなぎ方',
    'sub': '箱は 1 つの計算、丸は共有する量。右へ行くほど、過程どうしの影響が早く、細かく行き来する。',
    'cols': [
        ('結果を渡す', '1 つめの計算を終え、その結果の\nファイルを、次の計算の入力にする', '雨の流出の計算 → 氾濫の計算',
         '専門のモデルをそのまま使える', '後の計算の影響が、前の計算に\n戻らない'),
        ('実行しながらつなぐ', '別々のプログラムを、共通の窓口で\n少しずつ進め、値を渡し合う', 'BMI・CSDMS などの結合の枠組み',
         '専門のモデルの詳しさを保てる', '格子・時間・量の読み替えを、\n使う人が決めて確かめる'),
        ('状態を共有する', '1 つのプログラムの中で、過程が順に\n同じ量を書きかえる', 'ENCflow',
         '読み替えが要らない。収支を\n1 か所で確かめられる', '順番による誤差がある。\n過程ごとの式は簡単にする'),
        ('同時に解く', 'すべての過程の式を、1 つの大きな\n連立方程式として解く', 'ParFlow など(地表の水と地下水)',
         '順番による誤差がない', '計算が重く、入れられる過程が\n限られる')],
    'ex': '例', 'plus': '長所', 'minus': '短所', 'axis': ('影響の行き来が少ない', '影響の行き来が細かい'),
    'proc': ['雨', '流れ', '土砂', '地下水'], 'file': 'ファイル', 'order': '破線: 計算する順', 'hub': '窓口', 'state': '水深\n地盤高\n土砂…', 'sys': '1 つの\n連立方程式'},
  'en': {
    'title': 'Four ways to compute several processes together',
    'sub': 'Boxes: separate computations. Circles: shared quantities. Towards the right, influences pass between the processes with less delay.',
    'cols': [
        ('pass the results', 'Finish one computation, then give\nits output file to the next one', 'runoff, then inundation',
         'specialised models stay unchanged', 'no feedback to the earlier\ncomputation'),
        ('couple while running', 'Separate programs advance step by\nstep and exchange values through\na common interface', 'BMI, CSDMS frameworks',
         'keeps the detail of each\nspecialised model', 'the user maps grids, times and\nquantities, and checks them'),
        ('share the state', 'In one program, the processes take\nturns updating the same quantities', 'ENCflow',
         'no mapping; one budget covers\nall processes', 'error from the order within a step;\neach process is kept simple'),
        ('solve simultaneously', 'The equations of all processes form\none large system', 'ParFlow (surface and subsurface)',
         'no error from the order', 'costly; limits the processes that\ncan be included')],
    'ex': 'example', 'plus': 'strength', 'minus': 'cost', 'axis': ('processes interact loosely', 'processes interact tightly'),
    'proc': ['rain', 'flow', 'sediment', 'groundw.'], 'file': 'file', 'order': 'dashed: order of computation', 'hub': 'interface', 'state': 'depth\nground\nsediment', 'sys': 'one system\nof equations'}}


def node(ax, x, y, w, h, s, col=MUTED, face=WHITE, size=8.6, bold=False):
    box(ax, x - w / 2, y - h / 2, w, h, face, col, lw=1.4, r=6, z=6)
    text(ax, x, y, s, size, ha='center', va='center', weight='bold' if bold else 'normal')


def both(ax, a, b, color=MUTED, lw=1.4, ls='-', size=10):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='<|-|>', mutation_scale=size, color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0, zorder=5))


def build(lang):
    t = T[lang]
    dy = -96 if PAPER else 0
    fig, ax = canvas(960 + dy, W)
    title(ax, t['title'], t['sub'])
    m, g = 44, 20
    cw = (W - 2 * m - 3 * g) / 4
    top, hb = 138 + dy, 700
    p = t['proc']
    for k, (name, how, ex, plus, minus) in enumerate(t['cols']):
        x = m + k * (cw + g)
        on = k == 2
        box(ax, x, top, cw, hb, TINT[BLUE] if on else WHITE, BLUE if on else GRID, lw=2.0 if on else 1.2, r=10, z=1)
        text(ax, x + 20, top + 20, name, 11.5, weight='bold')
        text(ax, x + 20, top + 58, how, 8.8, color=INK)
        cx, cy = x + cw / 2, top + 262
        if k == 0:
            ys = [cy - 84, cy, cy + 84]
            for y, s in zip(ys, (p[0] + ' → ' + p[1] if False else p[0], p[1], p[2])):
                node(ax, cx - 60, y, 118, 44, s)
            for y in (cy - 42, cy + 42):
                arrow(ax, [(cx - 60, y - 19), (cx - 60, y + 19)], MUTED, 1.6, size=11)
                poly(ax, [(cx + 30, y - 16), (cx + 54, y - 16), (cx + 62, y - 8), (cx + 62, y + 16), (cx + 30, y + 16)], WHITE, MUTED, 1.2, z=6)
                line(ax, [(cx + 2, y), (cx + 26, y)], GRID, 1.2)
                text(ax, cx + 72, y, t['file'], 8.2, color=MUTED, va='center')
        elif k == 1:
            box(ax, cx - 128, cy - 22, 256, 44, PANEL, MUTED, r=6, z=5)
            text(ax, cx, cy, t['hub'], 8.8, ha='center', va='center', color=MUTED)
            for dx, dyy, s in ((-72, -84, p[0]), (72, -84, p[1]), (-72, 84, p[2]), (72, 84, p[3])):
                node(ax, cx + dx, cy + dyy, 118, 44, s)
                sg = 1 if dyy > 0 else -1
                both(ax, (cx + dx, cy + sg * 24), (cx + dx, cy + sg * 60), MUTED)
        elif k == 2:
            ax.add_patch(Circle((cx, cy), 56, facecolor=BLUE, edgecolor=WHITE, lw=2, zorder=6))
            text(ax, cx, cy + 124, t['order'], 8.2, color=MUTED, ha='center', va='center')
            text(ax, cx, cy, t['state'], 8.8 if lang == 'ja' else 8.2, color=WHITE, ha='center', va='center', weight='bold')
            pos = [(-98, -84), (98, -84), (98, 84), (-98, 84)]
            for i, ((dx, dyy), s) in enumerate(zip(pos, (p[0], p[1], p[3], p[2]))):
                node(ax, cx + dx, cy + dyy, 118, 44, s, BLUE)
                v = np.array([dx, dyy], float) / math.hypot(dx, dyy)
                both(ax, (cx + v[0] * 59, cy + v[1] * 59), (cx + dx - np.sign(dx) * 34, cy + dyy - np.sign(dyy) * 24), BLUE, 1.6)
            for a, b in (((-36, -84), (36, -84)), ((98, -58), (98, 58)), ((36, 84), (-36, 84)), ((-98, 58), (-98, -58))):
                arrow(ax, [(cx + a[0], cy + a[1]), (cx + b[0], cy + b[1])], ORANGE, 1.5, ls=(0, (4, 2)), size=10)
        else:
            box(ax, cx - 146, cy - 108, 292, 216, PANEL, INK, lw=1.6, r=10, z=3)
            text(ax, cx, cy, t['sys'], 9.5, ha='center', va='center', weight='bold')
            for dx, dyy, s in ((-76, -74, p[0]), (76, -74, p[1]), (-76, 74, p[2]), (76, 74, p[3])):
                text(ax, cx + dx, cy + dyy, s, 8.8, ha='center', va='center', color=MUTED)
            for a in (-1, 1):
                text(ax, cx + a * 128, cy, '[' if a < 0 else ']', 46, ha='center', va='center', color=MUTED)
        y = top + 408
        line(ax, [(x + 20, y), (x + cw - 20, y)], BLUE if on else GRID, 1.0)
        for lab_, s, gap in ((t['ex'], ex, 74), (t['plus'], plus, 90), (t['minus'], minus, 90)):
            text(ax, x + 20, y + 16, lab_, 8.2, color=MUTED)
            kblock(ax, x + 20, y + 42, s, cw - 34, 9.2, weight='bold' if (on and lab_ == t['ex']) else 'normal')
            y += gap + 4
    ya = top + hb + 48
    arrow(ax, [(m + width(ax, t['axis'][0], 9) + 20, ya), (W - m - width(ax, t['axis'][1], 9) - 20, ya)], MUTED, 1.6, size=13)
    text(ax, m, ya, t['axis'][0], 9, color=MUTED, va='center')
    text(ax, W - m, ya, t['axis'][1], 9, color=MUTED, ha='right', va='center')
    return fig


def draw(lang):
    return render(build, 'overview_coupling', lang)
