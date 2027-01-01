"""overview_position: kinds of models x kinds of phenomena.  Marks follow docs/comparison.md (sections 2 and 3)."""
from _overview import *

T = {'ja': {
    'title': '専用のモデルは狭く詳しく、ENCflow は広く簡潔に',
    'sub': 'モデルの種類(行)が、どの現象(列)を、どのくらい詳しく計算するか。代表のモデル名は「他モデルとの比較」による。',
    'cols': ['雨・雪', '地中の水', '川・氾濫', '波・津波', '土砂・\n地形', '溶けた\n物質', '流れる\n物', '人の\n施設'],
    'rows': [
        ('流域の水文モデル', 'GSSHA、SHETRAN', '22101101'),
        ('3 次元の統合水文モデル', 'ParFlow', '22100000'),
        ('川・氾濫の水理モデル', 'TELEMAC、Delft3D FM、HEC-RAS', '10212202'),
        ('津波・波浪のモデル', 'GeoClaw、SWASH、XBeach', '00121000'),
        ('地下水のモデル', 'MODFLOW(SEAWAT)、FEFLOW', '02000200'),
        ('土石流・雪崩のモデル', 'r.avaflow、RAMMS、Kanako-2D', '00002000'),
        ('地形発達のモデル', 'CAESAR-Lisflood、Landlab', '11102000'),
        ('降雨から土石流までのモデル', 'OpenLISEM(Hazard)', '11102001'),
        ('複合洪水のモデル', 'SFINCS', '10110001'),
        ('商用の製品群', 'MIKE SHE、MIKE 21 ほか(製品を組み合わせる)', '22222202'),
        ('結合の枠組み', 'CSDMS(BMI、pymt)', 'bar'),
        ('ENCflow', '1 つの格子と 1 つの時間の繰り返しで', '11211111')],
    'bar': 'つなぐモデルによる(格子・時間・量の読み替えは利用者が決める)',
    'keys': [(2, '詳しい式や多くの選択肢を持つ'), (1, '簡単な式で含む'), (0, 'ふつうは含まない')]},
  'en': {
    'title': 'Specialised models go deep in a few fields; ENCflow covers many in a simple form',
    'sub': 'How closely each type of model (rows) treats each phenomenon (columns). Example models follow the model comparison page.',
    'cols': ['rain,\nsnow', 'sub-\nsurface', 'rivers,\nfloods', 'waves,\ntsunami', 'sediment,\nlandform', 'solutes', 'floating\nobjects', 'facilities'],
    'rows': [
        ('catchment hydrology', 'GSSHA, SHETRAN', '22101101'),
        ('3-D integrated hydrology', 'ParFlow', '22100000'),
        ('river and flood hydraulics', 'TELEMAC, Delft3D FM, HEC-RAS', '10212202'),
        ('tsunami and waves', 'GeoClaw, SWASH, XBeach', '00121000'),
        ('groundwater', 'MODFLOW (SEAWAT), FEFLOW', '02000200'),
        ('debris flow, avalanche', 'r.avaflow, RAMMS, Kanako-2D', '00002000'),
        ('landscape evolution', 'CAESAR-Lisflood, Landlab', '11102000'),
        ('rainfall to debris flow', 'OpenLISEM (Hazard)', '11102001'),
        ('compound flooding', 'SFINCS', '10110001'),
        ('commercial product families', 'MIKE SHE, MIKE 21 and others (combined)', '22222202'),
        ('coupling frameworks', 'CSDMS (BMI, pymt)', 'bar'),
        ('ENCflow', 'on one grid, in one time loop', '11211111')],
    'bar': 'depends on the models coupled (the user maps grids, times and quantities)',
    'keys': [(2, 'detailed equations or many options'), (1, 'included in a simple form'), (0, 'usually not included')]}}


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
