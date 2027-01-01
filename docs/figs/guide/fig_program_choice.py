"""program_choice: three ways to build what can be chosen.  From src/m_swflow.f90, m_gwflow.f90 and the submodules of m_swflow_enc."""
from _overview import *

T = {'ja': {
    'title': '選べる所の作り方は、3 つ',
    'sub': '青い線と塗りは、この計算で使っているもの。灰色は、使っていないもの。',
    'h': ['(a) どれか 1 つを選ぶ', '(b) 重ねて使う', '(c) 大きいものを分ける'],
    's': ['手続きポインタ', '部分ごとのフラグ', 'サブモジュール'],
    'call': '毎刻みの呼び出し', 'set': '準備のときに 1 回だけ\n設定を見て、相手を決める',
    'opt': [('m_swflow_enc_calc', 'ENC 格子'), ('m_swflow_stg_calc', 'STG 格子')], 'rule': '引数の並びと型は、\nどちらも同じ(ひな型で決める)',
    'flags': [('lat_enabled', '側方流', 1), ('l2_enabled', '風化基岩層', 0), ('c_enabled', '管路連続体層(下水道など)', 1), ('pump_enabled', '揚水', 0), ('frost_enabled', '凍土', 0)],
    'on': '使う', 'off': '使わない', 'frule': '使わない部分は、配列を取らず、計算もしない。\nほかの部分の計算は変わらない',
    'par': ('m_swflow_enc', '外から呼べる手続きと、\nエッジの流量などの変数'), 'sub3': [('_adv', '移流'), ('_diff', '拡散'), ('_bc', '境界'), ('_channel', '河道'), ('_nh', '非静水圧'), ('_scalar', '物質の移動'), ('_restart', '保存と再開')],
    'see': '親の変数を、そのまま使える', 'out': 'ほかのモジュール', 'crule': '外からは親だけが見える。\n中身を直しても、外は作り直さずに済む'},
  'en': {
    'title': 'Three ways to build what can be chosen',
    'sub': 'Blue: in use in this computation.  Grey: not in use.',
    'h': ['(a) Choose one of several', '(b) Use several together', '(c) Divide what is large'],
    's': ['procedure pointer', 'one flag for each part', 'submodules'],
    'call': 'call in every time step', 'set': 'chosen once at the start,\nfrom the settings',
    'opt': [('m_swflow_enc_calc', 'ENC grid'), ('m_swflow_stg_calc', 'STG grid')], 'rule': 'the order and types of the arguments\nare the same (abstract interface)',
    'flags': [('lat_enabled', 'lateral flow', 1), ('l2_enabled', 'weathered bedrock layer', 0), ('c_enabled', 'conduit layer (sewers)', 1), ('pump_enabled', 'wells', 0), ('frost_enabled', 'frozen ground', 0)],
    'on': 'on', 'off': 'off', 'frule': 'A part that is off has no arrays and no cost;\nthe other parts are not affected',
    'par': ('m_swflow_enc', 'open procedures, variables\n(edge discharges etc.)'), 'sub3': [('_adv', 'advection'), ('_diff', 'diffusion'), ('_bc', 'boundaries'), ('_channel', 'channels'), ('_nh', 'non-hydrostatic'), ('_scalar', 'transport'), ('_restart', 'save, restart')],
    'see': 'use the variables of the parent', 'out': 'other modules', 'crule': 'Others see only the parent, and need no\nrecompilation when the inside changes'}}


def build(lang):
    t = T[lang]
    dy = -96 if PAPER else 0
    fig, ax = canvas(742 + dy, W)
    title(ax, t['title'], t['sub'])
    y0 = 136 + dy
    xs, wp = [48, 528, 1008], 444
    for k, x in enumerate(xs):
        text(ax, x, y0, t['h'][k], 11, weight='bold')
        text(ax, x, y0 + 34, t['s'][k], 9.4, color=BLUE)
        if k:
            line(ax, [(x - 24, y0), (x - 24, y0 + 560)], GRID, 1.2)
    ya = y0 + 84
    # (a) procedure pointer
    x = xs[0]
    box(ax, x, ya, 300, 86, WHITE, INK, lw=1.3, z=4)
    text(ax, x + 16, ya + 14, 'call sw%calc(…)', 10.5, weight='bold')
    text(ax, x + 16, ya + 50, t['call'], 8.8, color=MUTED)
    for k, (m, s) in enumerate(t['opt']):
        y = ya + 196 + k * 104
        on = k == 0
        box(ax, x + 120, y, 290, 84, TINT[BLUE] if on else PANEL, BLUE if on else GRID, lw=1.6 if on else 1.2, z=4)
        text(ax, x + 136, y + 14, m, 9.8, color=INK if on else MUTED, weight='bold')
        text(ax, x + 136, y + 50, s, 8.8, color=MUTED)
    xa = x + 60
    arrow(ax, [(xa, ya + 90), (xa, ya + 238), (x + 116, ya + 238)], BLUE, 2.4, size=14)
    line(ax, [(xa, ya + 244), (xa, ya + 342), (x + 104, ya + 342)], GRID, 1.6, ls=(0, (4, 3)))
    text(ax, xa + 18, ya + 112, t['set'], 9.0)
    text(ax, x, ya + 428, t['rule'], 9.2)
    # (b) flags
    x = xs[1]
    for k, (f, s, on) in enumerate(t['flags']):
        y = ya + k * 80
        box(ax, x, y, 408, 66, TINT[BLUE] if on else PANEL, BLUE if on else GRID, lw=1.6 if on else 1.2, z=4)
        text(ax, x + 88, y + 10, s, 10, color=INK if on else MUTED, weight='bold')
        text(ax, x + 88, y + 38, f, 8.6, color=MUTED)
        box(ax, x + 18, y + 22, 48, 24, BLUE if on else '#b9c2ca', 'none', r=12, z=6)
        ax.add_patch(Circle((x + (54 if on else 30), y + 34), 9, facecolor=WHITE, edgecolor='none', zorder=7))
        text(ax, x + 394, y + 33, t['on'] if on else t['off'], 9, color=BLUE if on else MUTED, ha='right', va='center')
    text(ax, x, ya + 428, t['frule'], 9.2)
    # (c) submodules
    x = xs[2]
    box(ax, x, ya, 250, 104, TINT[BLUE], BLUE, lw=1.6, z=4)
    text(ax, x + 16, ya + 12, t['par'][0], 10.5, weight='bold')
    text(ax, x + 16, ya + 44, t['par'][1], 8.6, color=MUTED)
    box(ax, x + 320, ya + 22, 124, 60, WHITE, GRID, z=4)
    fit(ax, x + 382, ya + 52, t['out'], 112, 8.8)
    arrow(ax, [(x + 317, ya + 52), (x + 254, ya + 52)], INK, 1.7, size=12)
    cw, ch = 138, 62
    for k, (m, s) in enumerate(t['sub3']):
        r, c = divmod(k, 3)
        xx, yy = x + c * (cw + 12), ya + 178 + r * (ch + 12)
        box(ax, xx, yy, cw, ch, WHITE, BLUE, lw=1.2, z=4)
        text(ax, xx + 12, yy + 8, m, 9.2, weight='bold')
        fit(ax, xx + 12, yy + 44, s, cw - 20, 8.6, ha='left', color=MUTED)
    arrow(ax, [(x + 40, ya + 174), (x + 40, ya + 108)], BLUE, 1.8, size=12)
    text(ax, x + 58, ya + 142, t['see'], 9.0, va='center')
    text(ax, x, ya + 428, t['crule'], 9.2)
    return fig


def draw(lang):
    return render(build, 'program_choice', lang)
