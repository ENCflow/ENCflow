"""8 近傍と 4 近傍の入門(docs/users_guide/connectivity.md)の図(日英)。データ不要の模式図。

  connectivity_terms : 4 近傍・8 近傍と、4 連結・8 連結の並び
  connectivity_pit   : 4 近傍の計算でできる疑似窪地(標高は 多田 2025 の図 2 と同じ)
  connectivity_valley: 疑似窪地のある谷と、窪地を埋めても削っても谷筋が変わること(立体図。
                       多田のスライドの図を、同じ標高で描き直したもの)
  connectivity_meshes: 格子の形と、水をやり取りする隣(四角形・三角形・六角形・ENC 格子)

  python3 make_guide_figs.py connectivity   (docs/figs/ で実行)
"""
from _style import *
import numpy as np
from matplotlib.patches import Polygon, Rectangle

HILL, VALLEY, CENTRE, NEIGH, CORNER = "#e6e6e6", "#dbe8f5", C_C, "#cfe0f6", "#fbe0a8"
INK = "#222222"

T = {"ja": {
    "terms": [("(a) 4 近傍", "辺で接する上下左右の 4 セル"),
              ("(b) 8 近傍", "角(頂点)で接する斜めの 4 セルを\n加えた 8 セル"),
              ("(c) 4 連結の並び", "辺でつながる(斜めの線は階段になる)"),
              ("(d) 8 連結の並び", "角でもつながる(斜めの 1 列)")],
    "pit": [("(a) 8 近傍の計算", "谷底の水は A → B → E → I と流れ下る。\nE から I へは斜めに流れる"),
            ("(b) 4 近傍の計算", "E から I へ直接は流れない。水位が H の 15 m に\n達するまで E・B・A に溜まってから、H を通る")],
    "pit_legend": ["4 近傍ピット(4 つの隣より低いセル)", "4 近傍窪地(4 近傍では水が抜けないセルの群れ)"],
    "valley_floor": "谷底", "spill": "15 m を超えると\nH を通って I へ",
    "store": "溜まる水深",
    "valley": [("(a) 疑似窪地のある谷", "4 近傍の計算では E から I へ流れず、E がピットになる。\nこのピットが原因で、E・B・A が窪地になる"),
               ("(b) 窪地を埋めると谷筋が変わる", "A・B・E を 15 m まで埋める。\n谷筋は A・B・E・H・I に移る"),
               ("(c) 窪地を削っても谷筋が変わる", "H を 11.5 m まで削る。\n谷筋は A・B・E・H・I に移る")],
    "meshes": [("(a) 四角形の格子", "辺で接する 4、頂点だけで接する 4"),
               ("(b) 三角形の格子", "辺で接する 3、頂点だけで接する 9"),
               ("(c) 六角形の格子", "辺で接する 6、頂点だけで接する 0"),
               ("(d) ENC 格子", "角を切り落とした八角形とみなし、\n接する 8 セルすべてとやり取りする")],
    "mesh_legend": ["辺を通して水をやり取りする隣", "頂点だけで接する隣(水をやり取りしない)"],
}, "en": {
    "terms": [("(a) 4-neighbourhood", "the 4 cells that share a side"),
              ("(b) 8-neighbourhood", "plus the 4 diagonal cells that\ntouch at a corner: 8 cells"),
              ("(c) 4-connected cells", "linked through sides\n(a diagonal line becomes a staircase)"),
              ("(d) 8-connected cells", "linked through corners as well\n(one diagonal line of cells)")],
    "pit": [("(a) 8-neighbour computation", "water on the valley floor flows A → B → E → I,\ndiagonally from E to I"),
            ("(b) 4-neighbour computation", "water cannot flow from E to I directly. It ponds in E, B and A\nuntil the level reaches 15 m at H, then passes through H")],
    "pit_legend": ["4-neighbour pit (lower than its 4 neighbours)", "4-neighbour depression (cells that cannot drain through 4 neighbours)"],
    "valley_floor": "valley floor", "spill": "above 15 m it spills\nthrough H to I",
    "store": "ponded depth",
    "valley": [("(a) A valley with a spurious depression", "a 4-neighbour computation cannot drain E to I, so E is a pit;\nthe pit makes E, B and A a depression"),
               ("(b) Filling the depression moves the valley", "fill A, B and E to 15 m;\nthe valley line moves to A, B, E, H, I"),
               ("(c) Carving it moves the valley as well", "carve H down to 11.5 m;\nthe valley line moves to A, B, E, H, I")],
    "meshes": [("(a) Rectangular cells", "4 share a side, 4 touch only at a corner"),
               ("(b) Triangular cells", "3 share a side, 9 touch only at a corner"),
               ("(c) Hexagonal cells", "6 share a side, none touch only at a corner"),
               ("(d) ENC grid", "each cell is treated as an octagon with\ncut corners: all 8 touching cells exchange")],
    "mesh_legend": ["neighbour that exchanges water through a side", "neighbour that touches only at a corner (no exchange)"],
}}

# 多田 (2025) の図 2 の標高 (m)。行 0 が北(上)、列 0 が西(左)。谷底は A → B → E → I。
LETTERS = [["A", "B", "C"], ["D", "E", "F"], ["G", "H", "I"]]
Z0 = np.array([[14., 13., 17.], [16., 12., 16.], [17., 15., 11.]])


def panel_title(ax, x, y, title, sub, fs=10.5):
    ax.text(x, y, title, ha="center", va="top", fontsize=fs, color=INK)
    ax.text(x, y - 0.42, sub, ha="center", va="top", fontsize=8.6, color=INK, linespacing=1.35)


def square(ax, x, y, d, fc, ec=INK, lw=0.8, z=2, **kw):
    ax.add_patch(Rectangle((x, y), d, d, fc=fc, ec=ec, lw=lw, zorder=z, **kw))


def arrow_between(ax, p, q, color=C_P, lw=1.4, shrink=0.18, z=6, ls="-", rad=0.0):
    """rad: 曲げ(arc3)。負で進行方向の左へふくらむ"""
    p, q = np.asarray(p, float), np.asarray(q, float)
    v = q - p
    ax.add_patch(FancyArrowPatch(tuple(p + shrink * v), tuple(q - shrink * v), arrowstyle="-|>",
                                 mutation_scale=11, color=color, lw=lw, ls=ls, zorder=z,
                                 connectionstyle=f"arc3,rad={rad}"))


def catmull_rom(pts, n=20):
    """点列を通る滑らかな曲線(端は点を複製)"""
    p = np.vstack([pts[0], pts, pts[-1]])
    out = []
    for k in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p[k]) + (-p[k - 1] + p[k + 1]) * t + (2 * p[k - 1] - 5 * p[k] + 4 * p[k + 1] - p[k + 2]) * t2
                              + (-p[k - 1] + 3 * p[k] - 3 * p[k + 1] + p[k + 2]) * t3))
    out.append(p[-2])
    return np.array(out)


# ---------------------------------------------------------------- (1) 言葉
def fig_terms(lang):
    t = T[lang]["terms"]
    fig, ax = plt.subplots(figsize=(12.4, 3.9))
    ax.set_aspect("equal"); ax.axis("off")
    d = 1.0
    # (a)(b): 3×3、中心から隣へ矢印
    for k, diag in enumerate((False, True)):
        x0 = 0.6 + k * 4.4
        for i in range(3):
            for j in range(3):
                edge = abs(i - 1) + abs(j - 1) == 1
                corner = abs(i - 1) == 1 and abs(j - 1) == 1
                fc = CENTRE if (i, j) == (1, 1) else NEIGH if (edge or (diag and corner)) else "white"
                square(ax, x0 + j * d, 2 - i * d, d, fc)
        c = np.array([x0 + 1.5 * d, 1.5 * d])
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if (di, dj) == (0, 0) or (not diag and di and dj):
                    continue
                arrow_between(ax, c, c + np.array([dj, -di]) * d, color=INK, lw=1.3, shrink=0.12)
        panel_title(ax, x0 + 1.5, -0.25, *t[k])
    # (c)(d): 5×5 の並び
    stair = [(0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3), (3, 4), (4, 4)]
    diag = [(k, k) for k in range(5)]
    for k, cells in enumerate((stair, diag)):
        x0, s = 9.4 + k * 4.6, 0.6
        for i in range(5):
            for j in range(5):
                square(ax, x0 + j * s, 2.9 - i * s, s, NEIGH if (i, j) in cells else "white", lw=0.6)
        pts = [np.array([x0 + (j + .5) * s, 2.9 - (i - .5) * s]) for i, j in cells]
        for p, q in zip(pts[:-1], pts[1:]):
            ax.plot([p[0], q[0]], [p[1], q[1]], color=C_C, lw=1.6, zorder=5)
        for p in pts:
            ax.plot(*p, "o", ms=3.5, color=C_C, zorder=6)
        panel_title(ax, x0 + 1.5, -0.25, *t[2 + k])
    ax.set_xlim(0.2, 18.6); ax.set_ylim(-1.75, 3.6)
    fig.tight_layout(pad=0.3)
    return save(fig, "connectivity_terms", lang)


# ---------------------------------------------------------------- (2) 疑似窪地(平面)
def fig_pit(lang):
    tt = T[lang]
    fig, ax = plt.subplots(figsize=(11.6, 5.2))
    ax.set_aspect("equal"); ax.axis("off")
    d = 1.4
    for k in range(2):
        x0, y0 = 0.5 + k * 6.9, 0.6
        cc = lambda i, j: np.array([x0 + (j + .5) * d, y0 + (2.5 - i) * d])
        if k == 1:   # 溜まる水(A・B・E)
            for i, j in ((0, 0), (0, 1), (1, 1)):
                ax.add_patch(Rectangle((x0 + j * d, y0 + (2 - i) * d), d, d, fc=C_WATER_L, ec="none", zorder=0.5))
        # 谷底の帯(灰色の曲線矢印。セルの塗りより上、文字より下)
        corner_ae = np.array([x0 + d, y0 + 2 * d])   # A・B・D・E が接する頂点。谷底は B の側を少し通る
        path = np.array([cc(0, 0) + [-0.95, 0.6], cc(0, 0) + [0.1, -0.05], corner_ae + [0.2, 0.2],
                         cc(1, 1) + [0.0, 0.0], cc(2, 2) + [-0.05, 0.05], cc(2, 2) + [0.8, -0.6]])
        spl = catmull_rom(path)
        ax.plot(spl[:, 0], spl[:, 1], color="#9e9e9e", lw=11, alpha=0.28, solid_capstyle="butt", zorder=1)
        ax.add_patch(FancyArrowPatch(tuple(spl[-6]), tuple(spl[-1] + (spl[-1] - spl[-6]) * 0.35), arrowstyle="-|>",
                                     mutation_scale=26, color="#9e9e9e", lw=0, alpha=0.45, zorder=1))
        ax.text(*(cc(0, 0) + [-1.15, 0.95]), tt["valley_floor"], ha="center", va="bottom", fontsize=8.5,
                color=C_P, rotation=-38)
        for i in range(3):
            for j in range(3):
                square(ax, x0 + j * d, y0 + (2 - i) * d, d, "none", lw=1.0, z=2)
                ax.text(x0 + (j + 1) * d - 0.1, y0 + (3 - i) * d - 0.08, LETTERS[i][j], ha="right", va="top",
                        fontsize=8.5, color=C_P, zorder=8)
                ax.text(*(cc(i, j) + [0, 0.12]), f"{Z0[i, j]:.0f}", ha="center", va="center", fontsize=15,
                        color=INK, zorder=8)
        if k == 0:
            arrow_between(ax, cc(0, 0), cc(1, 1), color=C_C, lw=2.2, shrink=0.26, rad=-0.35)
            arrow_between(ax, cc(1, 1), cc(2, 2), color=C_C, lw=2.2, shrink=0.26)
        else:
            # 4 近傍ピット E(斜線)と、4 近傍窪地 A・B・E(破線)
            ax.add_patch(Rectangle((x0 + d, y0 + d), d, d, fc="none", ec="#7f8c99", lw=0, hatch="///", zorder=1.5))
            outline = [(x0, y0 + 3 * d), (x0 + 2 * d, y0 + 3 * d), (x0 + 2 * d, y0 + d), (x0 + d, y0 + d),
                       (x0 + d, y0 + 2 * d), (x0, y0 + 2 * d)]
            ax.add_patch(Polygon(outline, closed=True, fc="none", ec=C_X, lw=2.0, ls=(0, (4, 2.5)), zorder=7))
            for (i, j), h in (((1, 1), 3), ((0, 1), 2), ((0, 0), 1)):
                ax.text(*(cc(i, j) + [0, -0.36]), f"+{h} m", ha="center", va="center", fontsize=9.5, color=C_C,
                        zorder=9, bbox=dict(fc="white", ec="none", alpha=0.9, pad=1.2))
            # 斜めは通れない(×)。水位が 15 m を超えると H を通る
            mid = (cc(1, 1) + cc(2, 2)) / 2
            ax.plot(*(mid + [0.1, -0.1]), marker="x", ms=13, mew=2.6, color=C_X, zorder=9)
            arrow_between(ax, cc(1, 1) + [-0.47, -0.2], cc(2, 1) + [-0.47, 0.05], color=C_X, lw=1.9, shrink=0.05)
            arrow_between(ax, cc(2, 1) + [-0.4, -0.42], cc(2, 2) + [-0.15, -0.42], color=C_X, lw=1.9, shrink=0.05)
            ax.text(x0 + 3 * d + 0.15, y0 + 0.3 * d, tt["spill"], ha="left", va="center", fontsize=8.5, color=C_X)
            ax.text(x0 + 3 * d + 0.15, y0 + 2.5 * d, tt["store"], ha="left", va="center", fontsize=8.5, color=C_C)
        panel_title(ax, x0 + 1.5 * d, y0 - 0.25, *tt["pit"][k], fs=10.5)
    # 凡例
    lx, ly = 0.6, -1.5
    ax.add_patch(Rectangle((lx, ly), 0.45, 0.32, fc="white", ec="#7f8c99", lw=0.8, hatch="///"))
    ax.text(lx + 0.6, ly + 0.16, tt["pit_legend"][0], va="center", fontsize=8.6)
    ax.add_patch(Rectangle((lx + 6.9, ly), 0.45, 0.32, fc="none", ec=C_X, lw=2.0, ls=(0, (4, 2.5))))
    ax.text(lx + 7.5, ly + 0.16, tt["pit_legend"][1], va="center", fontsize=8.6)
    ax.set_xlim(-0.9, 16.0); ax.set_ylim(-1.75, 5.4)
    fig.tight_layout(pad=0.3)
    return save(fig, "connectivity_pit", lang)


# ---------------------------------------------------------------- (3) 立体図(埋める・削る)
COS30, SIN30 = np.cos(np.pi / 6), 0.5
ZBASE, HSCALE = 8.0, 0.075


def iso(x, y, z):
    """平面 (x 東、y 南) と標高 z → 画面。北西の角が奥(上)、南東の角が手前(下)。"""
    return np.array([(x - y) * COS30, -(x + y) * SIN30 + (z - ZBASE) * HSCALE])


def block(ax, x, y, z, top, labels, z_order, off):
    def poly(pts, fc):
        ax.add_patch(Polygon([iso(*p) + off for p in pts], closed=True, fc=fc, ec=INK, lw=1.0, zorder=z_order))
    poly([(x + 1, y, z), (x + 1, y + 1, z), (x + 1, y + 1, ZBASE), (x + 1, y, ZBASE)], "white")   # 東の面
    poly([(x, y + 1, z), (x + 1, y + 1, z), (x + 1, y + 1, ZBASE), (x, y + 1, ZBASE)], "white")   # 南の面
    poly([(x, y, z), (x + 1, y, z), (x + 1, y + 1, z), (x, y + 1, z)], top)                       # 上面
    letter, value, color = labels
    c = iso(x + .5, y + .5, z) + off
    ax.text(*(c + [0, 0.27]), letter, ha="center", va="center", fontsize=7.5, color=C_P, zorder=z_order + .5)
    ax.text(*(c + [0, 0.06]), value, ha="center", va="center", fontsize=9.5, color=color, zorder=z_order + .5)


def fig_valley(lang):
    tt = T[lang]["valley"]
    cases = [(Z0.copy(), {(0, 0), (0, 1), (1, 1), (2, 2)}, set()),
             (np.where(np.isin(np.arange(9).reshape(3, 3), [0, 1, 4]), 15.0, Z0), {(0, 0), (0, 1), (1, 1), (2, 1), (2, 2)},
              {(0, 0), (0, 1), (1, 1)}),
             (np.where(np.arange(9).reshape(3, 3) == 7, 11.5, Z0), {(0, 0), (0, 1), (1, 1), (2, 1), (2, 2)}, {(2, 1)})]
    fig, ax = plt.subplots(figsize=(13.6, 4.7))
    ax.set_aspect("equal"); ax.axis("off")
    for k, (z, valley, changed) in enumerate(cases):
        off = np.array([k * 6.0, 0.0])
        # 奥(x + y が小さい)から手前へ描く
        order = sorted(((i + j, i, j) for i in range(3) for j in range(3)))
        for n, (_, i, j) in enumerate(order):
            color = C_X if (i, j) in changed else INK
            block(ax, j, i, z[i, j], VALLEY if (i, j) in valley else HILL,
                  (LETTERS[i][j], f"{z[i, j]:g}", color), 2 + n, off)
        cx = off[0]
        ax.text(cx, -3.25, tt[k][0], ha="center", va="top", fontsize=10.3, color=INK)
        ax.text(cx, -3.67, tt[k][1], ha="center", va="top", fontsize=8.6, color=INK, linespacing=1.35)
    ax.set_xlim(-2.8, 14.8); ax.set_ylim(-4.6, 1.1)
    fig.tight_layout(pad=0.3)
    return save(fig, "connectivity_valley", lang)


# ---------------------------------------------------------------- (4) 格子の形と隣
def tri_lattice(s, nrow=4, ncol=7):
    h = s * np.sqrt(3) / 2
    tris = []
    for r in range(-nrow, nrow + 1):
        for c in range(-ncol, ncol + 1):
            x = c * s + (r % 2) * s / 2
            y = r * h
            tris.append(((x, y), (x + s, y), (x + s / 2, y + h)))            # 上向き
            tris.append(((x + s / 2, y + h), (x + s, y), (x + 3 * s / 2, y + h)))  # 下向き
    return tris


def hexagon(cx, cy, r):
    return [(cx + r * np.cos(np.pi / 6 + k * np.pi / 3), cy + r * np.sin(np.pi / 6 + k * np.pi / 3)) for k in range(6)]


def fig_meshes(lang):
    tt = T[lang]
    fig, ax = plt.subplots(figsize=(13.4, 4.5))
    ax.set_aspect("equal"); ax.axis("off")
    W = 4.2
    clip = lambda x0: Rectangle((x0 - 1.75, -1.75), 3.5, 3.5, transform=ax.transData)

    def neighbourhood_colour(shared, enc=False):
        return NEIGH if (shared >= 2 or (enc and shared == 1)) else CORNER if shared == 1 else "white"

    # (a) 四角形、(d) ENC
    for k, enc in ((0, False), (3, True)):
        x0 = k * W
        d = 1.0
        for i in range(-2, 3):
            for j in range(-2, 3):
                shared = 4 if (i, j) == (0, 0) else 2 if abs(i) + abs(j) == 1 else 1 if abs(i) == abs(j) == 1 else 0
                fc = CENTRE if (i, j) == (0, 0) else neighbourhood_colour(shared, enc)
                p = Rectangle((x0 + (j - .5) * d, (-i - .5) * d), d, d, fc=fc, ec=INK, lw=0.7, zorder=2)
                ax.add_patch(p); p.set_clip_path(clip(x0))
        if enc:
            a = d / (1 + np.sqrt(2)); cut = (d - a) / 2
            oct_ = [(x0 - d / 2 + cut, -d / 2), (x0 + d / 2 - cut, -d / 2), (x0 + d / 2, -d / 2 + cut), (x0 + d / 2, d / 2 - cut),
                    (x0 + d / 2 - cut, d / 2), (x0 - d / 2 + cut, d / 2), (x0 - d / 2, d / 2 - cut), (x0 - d / 2, -d / 2 + cut)]
            ax.add_patch(Polygon(oct_, closed=True, fc="none", ec="white", lw=2.2, zorder=4))
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    if (di, dj) != (0, 0):
                        arrow_between(ax, (x0, 0), (x0 + dj * d, -di * d), color=INK, lw=1.2, shrink=0.14)
    # (b) 三角形
    x0, s = W, 1.15
    tris = tri_lattice(s)
    centre = tris[[n for n, t in enumerate(tris)
                   if abs(t[0][0]) < 1e-9 and abs(t[0][1]) < 1e-9 and t[2][1] > 0][0]]
    shift = np.array([x0 - s / 2, -s * np.sqrt(3) / 6])
    key = lambda p: (round(p[0], 6), round(p[1], 6))
    cset = {key(p) for p in centre}
    for t in tris:
        shared = len({key(p) for p in t} & cset)
        fc = CENTRE if shared == 3 else neighbourhood_colour(shared)
        p = Polygon([np.array(q) + shift for q in t], closed=True, fc=fc, ec=INK, lw=0.7, zorder=2)
        ax.add_patch(p); p.set_clip_path(clip(x0))
    # (c) 六角形
    x0, r = 2 * W, 0.62
    for q in range(-3, 4):
        for rr in range(-3, 4):
            cx = np.sqrt(3) * r * (q + rr / 2)
            cy = 1.5 * r * rr
            dist = (abs(q) + abs(rr) + abs(q + rr)) / 2
            fc = CENTRE if dist == 0 else NEIGH if dist == 1 else "white"
            p = Polygon(hexagon(x0 + cx, cy, r), closed=True, fc=fc, ec=INK, lw=0.7, zorder=2)
            ax.add_patch(p); p.set_clip_path(clip(x0))
    for k in range(4):
        x0 = k * W
        ax.add_patch(Rectangle((x0 - 1.75, -1.75), 3.5, 3.5, fc="none", ec=C_P, lw=0.6, zorder=5))
        panel_title(ax, x0, -2.0, *tt["meshes"][k], fs=10.3)
    # 凡例
    for n, fc in enumerate((NEIGH, CORNER)):
        lx = -1.7 + n * 7.0
        ax.add_patch(Rectangle((lx, 2.05), 0.42, 0.3, fc=fc, ec=INK, lw=0.7))
        ax.text(lx + 0.55, 2.2, tt["mesh_legend"][n], va="center", fontsize=8.8)
    ax.set_xlim(-1.95, 3 * W + 1.95); ax.set_ylim(-3.55, 2.6)
    fig.tight_layout(pad=0.3)
    return save(fig, "connectivity_meshes", lang)


def draw(lang):
    for f in (fig_terms, fig_pit, fig_valley, fig_meshes):
        last = f(lang)
    return last
