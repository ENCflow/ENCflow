"""overview_position: kinds of models x kinds of phenomena.

Each mark is set by the most detailed of the example models of the row, modules of the same product family included.  The
same level of equations gets the same mark for ENCflow and for the others.  The rule, and the basis and the source of every
mark, are in docs/developer/282.md (282.11, in Japanese): change a mark here and there together.
"""
from _overview import *

T = {'ja': {
    'title': '専用のモデルは詳しく、ENCflow は 1 本で広く簡潔に',
    'sub': 'モデルの種類(行)が、どの現象(列)を、どのくらい詳しく計算するか。印は、代表のモデルのうち、いちばん詳しいもので付けた。',
    'cols': ['雨・雪', '地中の水', '川・氾濫', '波・津波', '土砂・\n地形', '溶けた\n物質', '流れる\n物', '人の\n施設'],
    'rows': [
        ('流域の水文モデル', 'GSSHA、SHETRAN', '22101201'),
        ('3 次元の統合水文モデル', 'ParFlow', '22100101'),
        ('川・氾濫の水理モデル', 'HEC-RAS、Iber', '11202222'),
        ('津波・波浪のモデル', 'GeoClaw、SWASH、XBeach、T-STOC', '01222121'),
        ('地下水のモデル', 'MODFLOW(SEAWAT)、FEFLOW', '02100200'),
        ('土石流・雪崩のモデル', 'r.avaflow、RAMMS、Kanako-2D', '00112001'),
        ('地形発達のモデル', 'CAESAR-Lisflood、Landlab', '11202000'),
        ('降雨から土石流までのモデル', 'OpenLISEM(Hazard)、RSR', '11212011'),
        ('複合洪水のモデル', 'SFINCS', '11210001'),
        ('モジュールを組み合わせる製品群', 'TELEMAC、Delft3D FM、MIKE(公開・商用)', '22222212'),
        ('結合の枠組み', 'CSDMS(BMI、pymt)', 'bar'),
        ('ENCflow', '1 つの格子と 1 つの時間の繰り返しで', '11211111')],
    'bar': 'つなぐモデルによる(格子・時間・量の読み替えは利用者が決める)',
    'keys': [(2, '詳しい式や多くの選択肢を持つ'), (1, '簡単な式か、一部の過程だけを含む'), (0, 'ふつうは含まない')]},
  'en': {
    'title': 'Specialised models go deep; one ENCflow program covers many fields in a simple form',
    'sub': 'How closely each type of model (rows) treats each phenomenon (columns). The most detailed of the example models sets the mark.',
    'cols': ['rain,\nsnow', 'sub-\nsurface', 'rivers,\nfloods', 'waves,\ntsunami', 'sediment,\nlandform', 'solutes', 'floating\nobjects', 'facilities'],
    'rows': [
        ('catchment hydrology', 'GSSHA, SHETRAN', '22101201'),
        ('3-D integrated hydrology', 'ParFlow', '22100101'),
        ('river and flood hydraulics', 'HEC-RAS, Iber', '11202222'),
        ('tsunami and waves', 'GeoClaw, SWASH, XBeach, T-STOC', '01222121'),
        ('groundwater', 'MODFLOW (SEAWAT), FEFLOW', '02100200'),
        ('debris flow, avalanche', 'r.avaflow, RAMMS, Kanako-2D', '00112001'),
        ('landscape evolution', 'CAESAR-Lisflood, Landlab', '11202000'),
        ('rainfall to debris flow', 'OpenLISEM (Hazard), RSR', '11212011'),
        ('compound flooding', 'SFINCS', '11210001'),
        ('suites that combine modules', 'TELEMAC, Delft3D FM, MIKE (open and commercial)', '22222212'),
        ('coupling frameworks', 'CSDMS (BMI, pymt)', 'bar'),
        ('ENCflow', 'on one grid, in one time loop', '11211111')],
    'bar': 'depends on the models coupled (the user maps grids, times and quantities)',
    'keys': [(2, 'detailed equations or many options'), (1, 'simple equations, or only some of the processes'), (0, 'usually not included')]}}


def mark(ax, x, y, lv, r=11):
    if lv == 2:
        ax.add_patch(Circle((x, y), r, facecolor=BLUE, edgecolor=WHITE, lw=1.0, zorder=6))
    elif lv == 1:
        ax.add_patch(Circle((x, y), r - 1, facecolor=WHITE, edgecolor=BLUE, lw=2.0, zorder=6))
    else:
        line(ax, [(x - 5, y), (x + 5, y)], '#c6cdd5', 1.6, z=5)


def build(lang):
    t = T[lang]
    dy = -84 if PAPER else 0
    rh, y0 = 56, 214 + dy
    n = len(t['rows'])
    H = y0 + n * rh + 84
    fig, ax = canvas(H, W)
    title(ax, t['title'], t['sub'])
    x0, x1 = 500, 1452
    cw = (x1 - x0) / 8
    for k, s in enumerate(t['cols']):
        text(ax, x0 + (k + .5) * cw, y0 - 40, s, 9.6, weight='bold', ha='center', va='center')
    for r, (name, rep, lv) in enumerate(t['rows']):
        y = y0 + r * rh
        last = r == n - 1
        if last:
            box(ax, 40, y + 2, W - 88, rh + 2, TINT[BLUE], BLUE, 1.8, r=8, z=2)
        else:
            line(ax, [(48, y), (x1, y)], '#e4e8ed', 1.0, z=1)
        yc = y + rh / 2 + (3 if last else 0)
        text(ax, 60, yc - 12, name, 10.4, weight='bold', va='center')
        text(ax, 60, yc + 13, rep, 8.6, color=MUTED, va='center')
        if lv == 'bar':
            box(ax, x0 + 14, yc - 17, x1 - x0 - 28, 34, '#f4f5f7', '#b9c1ca', 1.2, r=8, z=3).set_linestyle((0, (4, 3)))
            text(ax, (x0 + x1) / 2, yc, t['bar'], 9.0, color=MUTED, ha='center', va='center')
            continue
        for k, c in enumerate(lv):
            mark(ax, x0 + (k + .5) * cw, yc, int(c))
    y = y0 + n * rh + 48
    x = 60
    for lv, s in t['keys']:
        mark(ax, x + 11, y, lv)
        text(ax, x + 32, y, s, 9.2, va='center')
        x += 32 + width(ax, s, 9.2) + 44
    return fig


def draw(lang):
    return render(build, 'overview_position', lang)
