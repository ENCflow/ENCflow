"""Windows での使い方(docs/windows.md)の図。

Regenerate only this page with make_guide_figs.py windows.

windows_same_place: エクスプローラーとターミナルが、同じディレクトリ(~/ENCflow/tutorials)を見ている模式図。
番号は、アドレス欄 = pwd(1)・窓の中の一覧 = ls(2)の対応。下の段は、2 つの画面が見ている場所を木の中で示す。
窓の飾りは簡略化した模式で、実際の画面の写しではない。並ぶ名前は tutorials/ の実物と同じにする。
"""
from matplotlib.patches import Circle, FancyBboxPatch, Polygon

from _schematic import drawing_style, line, arrow, text, INK, MUTED, RULE
from _terms import canvas, export, rect, BLUE, ORANGE

W, H = 1500, 1026
WIN = 448                                     # 2 つの窓の高さ(一覧の行数で決まる)
FOLDER, FOLDER_EDGE = '#f2c14e', '#b98a1c'
BAR, PANE, DARK = '#eef1f5', '#ffffff', '#23272e'
PROMPT, HERE, PLAIN, TYPED = '#8fd18a', '#8ab8f5', '#dfe3e8', '#ffffff'
MONO = 'DejaVu Sans Mono'
DIRS = ('bmi', 'chichibu', 'en', 'new_case', 'wave')

T = {'ja': {
    'title': 'エクスプローラーとターミナルは、同じ場所を見る 2 つの画面',
    'sub': '2 つとも、いま ENCflow の中の tutorials を見ている。並ぶ順番は違ってもよい。同じ名前が並んでいれば、同じ場所。',
    'explorer': 'エクスプローラー', 'terminal': 'ターミナル(Ubuntu)',
    'folder': 'ファイル フォルダー', 'file': 'MD ファイル', 'name': '名前', 'kind': '種類',
    'k1': 'いまいる場所', 'k2': 'そこにあるもの', 'e1': '上のアドレス欄', 'e2': '画面の中の一覧',
    'pairs': '番号の対応', 'tshort': 'ターミナル',
    'tree': '2 つの画面が見ている場所', 'here': 'いまここ',
}, 'en': {
    'title': 'Explorer and the terminal: two windows onto the same place',
    'sub': 'Both are looking at tutorials inside ENCflow. The order may differ; the same names mean the same place.',
    'explorer': 'Explorer', 'terminal': 'Terminal (Ubuntu)',
    'folder': 'File folder', 'file': 'MD File', 'name': 'Name', 'kind': 'Type',
    'k1': 'Where you are', 'k2': 'What is there', 'e1': 'the address bar', 'e2': 'the list in the window',
    'pairs': 'What the numbers match', 'tshort': 'Terminal',
    'tree': 'The place both windows look at', 'here': 'you are here',
}}


def mono(ax, x, y, s, size=9.4, color=PLAIN, **kw):
    return text(ax, x, y, s, size, color=color, family=MONO, **kw)


def round_box(ax, x, y, w, h, face, edge, r=10, lw=1.2, z=2):
    p = FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f'round,pad={r},rounding_size={r}',
                       facecolor=face, edgecolor=edge, linewidth=lw, zorder=z)
    ax.add_patch(p)
    return p


def folder(ax, x, y, s=1.0, z=6):
    pts = [(0, 3), (11, 3), (15, 8), (34, 8), (34, 30), (0, 30)]
    ax.add_patch(Polygon([(x + a * s, y + b * s) for a, b in pts], closed=True, facecolor=FOLDER,
                         edgecolor=FOLDER_EDGE, linewidth=1.0, joinstyle='round', zorder=z))


def sheet(ax, x, y, s=1.0, z=6):
    pts = [(4, 0), (21, 0), (30, 9), (30, 32), (4, 32)]
    ax.add_patch(Polygon([(x + a * s, y + b * s) for a, b in pts], closed=True, facecolor='#ffffff',
                         edgecolor=MUTED, linewidth=1.0, joinstyle='round', zorder=z))
    line(ax, [(x + 21 * s, y), (x + 21 * s, y + 9 * s), (x + 30 * s, y + 9 * s)], MUTED, 1.0, z=z + 1)


def badge(ax, x, y, s):
    ax.add_patch(Circle((x, y), 15, facecolor=ORANGE, edgecolor='#ffffff', linewidth=1.4, zorder=24))
    ax.text(x, y, s, fontsize=9.5, color='#ffffff', ha='center', va='center', fontweight='bold', zorder=25)


def explorer(ax, s, x, y, w, h):
    round_box(ax, x, y, w, h, PANE, '#b8c0ca')
    round_box(ax, x, y, w, 96, BAR, '#b8c0ca', z=3)
    rect(ax, x + 1, y + 80, w - 2, 17, BAR, zorder=4)
    line(ax, [(x, y + 97), (x + w, y + 97)], '#cfd5dc', 1.0)
    folder(ax, x + 20, y + 10, 0.8)
    text(ax, x + 56, y + 12, 'tutorials', 9.6)
    bx, by = x + w - 112, y + 25                                    # 窓の右上の 3 つのボタン
    line(ax, [(bx, by), (bx + 13, by)], MUTED, 1.3)
    line(ax, [(bx + 38, by - 6), (bx + 51, by - 6), (bx + 51, by + 7), (bx + 38, by + 7), (bx + 38, by - 6)], MUTED, 1.3)
    for a, b in ((-6, 7), (7, -6)):
        line(ax, [(bx + 77, by + a), (bx + 90, by + b)], MUTED, 1.3)
    arrow(ax, [(x + 34, y + 82), (x + 34, y + 56)], INK, lw=1.4, size=9)      # 1 つ外へ出る ↑
    round_box(ax, x + 62, y + 52, w - 84, 36, '#ffffff', ORANGE, 6, 1.8, z=5)
    text(ax, x + 78, y + 59, '...  ›  Ubuntu  ›  home  ›  taro  ›  ENCflow  ›  tutorials', 9.2)
    badge(ax, x + w - 22, y + 52, '1')
    top = y + 116
    text(ax, x + 82, top, s['name'], 8.6, color=MUTED)
    text(ax, x + 400, top, s['kind'], 8.6, color=MUTED)
    line(ax, [(x + 24, top + 28), (x + w - 24, top + 28)], RULE, 1.0)
    for i, name in enumerate(DIRS + ('README.md',)):
        yy = top + 42 + 44 * i
        is_dir = name in DIRS
        (folder if is_dir else sheet)(ax, x + 32, yy + (2 if is_dir else 1), 0.9)
        text(ax, x + 82, yy + 2, name, 10)
        text(ax, x + 400, yy + 3, s['folder' if is_dir else 'file'], 8.8, color=MUTED)
    round_box(ax, x + 20, top + 34, 340, 6 + 44 * (len(DIRS) + 1), 'none', ORANGE, 8, 1.8, z=5)
    badge(ax, x + 360, top + 36, '2')


LISTING = '  '.join(('README.md',) + tuple(d + '/' for d in DIRS))        # ls -F の表示


def terminal(ax, x, y, w, h):
    round_box(ax, x, y, w, h, DARK, '#0f1216')
    rect(ax, x + 1, y + 40, w - 2, 1.2, '#3a4049', zorder=4)
    mono(ax, x + 20, y + 11, 'taro@PC: ~/ENCflow/tutorials', 8.6, '#aab2bd')
    px = 11.9                                                        # 等幅の 1 文字の幅(9.4 pt・150 dpi)
    rows = ((66, 'pwd', None), (96, None, '/home/taro/ENCflow/tutorials'),
            (160, 'ls -F', None), (190, None, LISTING),
            (254, 'explorer.exe .', None), (318, '', None))
    for dy, typed, out in rows:
        if out is not None:
            mono(ax, x + 22, y + dy, out)
            continue
        user, place = 'taro@PC', '~/ENCflow/tutorials'
        mono(ax, x + 22, y + dy, user, color=PROMPT)
        mono(ax, x + 22 + px * len(user), y + dy, ':')
        mono(ax, x + 22 + px * (len(user) + 1), y + dy, place, color=HERE)
        mono(ax, x + 22 + px * (len(user) + 1 + len(place)), y + dy, '$')
        at = x + 22 + px * (len(user) + len(place) + 3)
        if typed:
            mono(ax, at, y + dy, typed, color=TYPED, weight='bold')
        else:
            rect(ax, at, y + dy - 1, 11, 22, PLAIN, zorder=6)
    for dy, n, num in ((90, 28, '1'), (184, len(LISTING), '2')):
        round_box(ax, x + 12, y + dy, px * n + 20, 35, 'none', ORANGE, 6, 1.8, z=8)
        badge(ax, x + 58 + px * n, y + dy + 17, num)


def tree(ax, s, x, y):
    text(ax, x, y, s['tree'], 11, weight='bold')
    y += 46
    rows = ((0, 'ENCflow', ''), (1, 'src', ''), (1, 'test', ''), (2, 'wave', ''), (1, 'tutorials', 'here'),
            *((2, d, '') for d in DIRS))
    step, dx, pos = 32, 52, []
    for i, (depth, name, mark) in enumerate(rows):
        xx, yy = x + 10 + dx * depth, y + step * i
        if mark:
            round_box(ax, xx - 10, yy - 5, 352, 33, '#fdeee6', ORANGE, 6, 1.8, z=3)
            text(ax, xx + 150, yy + 1, '← ' + s['here'], 10.4, color=ORANGE, weight='bold')
        folder(ax, xx, yy, 0.74)
        text(ax, xx + 36, yy + 1, name, 10, weight='bold' if mark else 'normal')
        pos.append((depth, xx, yy + 11))
    for i, (depth, xx, yy) in enumerate(pos):                       # 親から子への枝
        if depth == 0:
            continue
        parent = next(p for p in reversed(pos[:i]) if p[0] == depth - 1)
        line(ax, [(parent[1] + 13, parent[2] + 13), (parent[1] + 13, yy), (xx - (12 if rows[i][2] else 4), yy)],
             '#9aa4b0', 1.2, z=2)


def same_place(lang):
    s = T[lang]
    fig, ax = canvas(H, W)
    text(ax, 40, 26, s['title'], 14, weight='bold')
    text(ax, 40, 70, s['sub'], 9.6, color=MUTED)
    text(ax, 40, 116, s['explorer'], 11, weight='bold')
    text(ax, 770, 116, s['terminal'], 11, weight='bold')
    explorer(ax, s, 40, 150, 690, WIN)
    terminal(ax, 770, 150, 690, WIN)
    low = 150 + WIN + 48                                             # 下の段の上端
    tree(ax, s, 40, low)
    text(ax, 770, low, s['pairs'], 11, weight='bold')
    text(ax, 1020, low + 50, s['explorer'], 9.4, color=MUTED)
    text(ax, 1330, low + 50, s['tshort'], 9.4, color=MUTED)
    for i, (what, left, right) in enumerate(((s['k1'], s['e1'], 'pwd'), (s['k2'], s['e2'], 'ls'))):
        yy = low + 96 + 56 * i
        line(ax, [(770, yy - 14), (1460, yy - 14)], RULE, 1.0)
        badge(ax, 788, yy + 12, str(i + 1))
        text(ax, 818, yy, what, 10.6)
        text(ax, 1020, yy, left, 10.6)
        mono(ax, 1330, yy + 1, right, 10.6, INK, weight='bold')
    return export(fig, 'windows_same_place', lang)


def draw(lang):
    with drawing_style():
        return same_place(lang)
