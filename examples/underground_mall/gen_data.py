#!/usr/bin/env python3
"""examples/underground_mall の入力(地形・領域マスク・階段のセル群)と、各ケースの設定を作る。

  python3 gen_data.py          # data_2m/・data_1m/ と param_<ケース>.txt を書く(param.txt は基本ケース)
  python3 gen_data.py list     # 2 m 格子のケースの名前を表示する(Makefile が使う)

地上と地下の 6 つの階を 1 枚の格子に並べる(展開配置。developer.md §156)。各階は同じ平面
(東西 200 m × 南北 140 m)の上の位置で作り、使う範囲(BOX)だけを切り出して格子の中の置き場所
(PLACE)に置く。置き方は 3 列: 左に地上 G、中に地下街 B1 とその下にホーム B3、右に改札階 B2・
駐車場 P1・P2。ブロックの間は 4 m の領域マスクの外。平面の座標 (x, y) は、各階の平面の北西の角から
x は東向き、y は南向き(m)。地下の階は格子の南北の外縁に触れない(辺の境界は地上だけにかける)。

  G   地上の街路。東西の大通り(幅 30 m)と南北の通り 2 本(幅 20 m)。建物はマスクの外。
      地盤は北から南へ 1/500 で下がる(大通りの中央 y = 75 m で 0)。北の端の 2 本の通りから
      川の水が流れ込み(区間流入)、南の端から出ていく(自由流出)
  B1  地下街(床 −6.0 m、天井 −3.0 m)。大通りの下の通路(幅 14 m)と両側の店舗(奥行き 8 m、
      16 m ごとの仕切り壁)、南北の通りの下の通路(幅 12 m)、中央の広場
  B2  地下鉄の改札階(床 −11.0 m、天井 −7.5 m)。60 m × 30 m
  B3  地下鉄のホーム(床 −16.0 m、天井 −12.0 m)と両側の線路(床 −17.0 m。駅の外の
      トンネルは東西の端へ 1/100 で下がる)
  P1  地下駐車場の上の層(床 −3.6 m、天井 −1.0 m)と、地上の南北の通りから下りる斜路(幅 6 m、
      長さ 24 m)
  P2  地下駐車場の下の層(床 −7.2 m、天井 −4.6 m)と、P1 から下りる斜路(幅 6 m、長さ 24 m)

階をまたぐ所(地下街・地下鉄の出入口の階段、駅の中の階段、駐車場の斜路の入口)は
カルバートでつなぐ(param.txt の &list_struct_culvert)。セル群は dir_data の
<名前>_in.txt・<名前>_out.txt に書くので、namelist は格子の大きさによらない。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

FX, FY = 200.0, 140.0          # 1 つの階の平面の大きさ (m)
FLOORS = ["G", "B1", "B2", "B3", "P1", "P2"]
# 各階の使う範囲(平面の矩形 x0, x1, y0, y1。m)と、格子の中の置き場所(左上の角。m)
BOX = {"G": (0, 200, 0, 140), "B1": (10, 190, 20, 126), "B3": (2, 198, 64, 86),
       "B2": (70, 130, 60, 90), "P1": (140, 196, 94, 136), "P2": (144, 196, 94, 136)}
PLACE = {"G": (0, 0), "B1": (204, 2), "B3": (204, 112),
         "B2": (404, 2), "P1": (404, 36), "P2": (404, 82)}
GX, GY = 464.0, 140.0           # 格子の大きさ (m)
ZB1, ZB2, ZB3, ZTR = -6.0, -11.0, -16.0, -17.0      # 床 (m)。ZTR は駅の中の線路
ZP1, ZP2 = -3.6, -7.2
CEIL = {"B1": -3.0, "B2": -7.5, "B3": -12.0, "P1": -1.0, "P2": -4.6}   # 天井 (m)。図と README 用
RAMP1 = (140.0, 164.0, 100.0, 106.0)    # 地上からの斜路(P1 のブロック): x 140 → 164 で下る
RAMP2 = (172.0, 196.0, 120.0, 126.0)    # P1 → P2 の斜路(P2 のブロック): x 196 → 172 で下る
BARRIER = 0.6                           # 止水板の高さ (m)(ケース barrier・gap)
GATE_BAND = 0.10                        # 天井で閉じる開度ルールの幅 (m)。天井の 0.1 m 下から天井までで開度 1 → 0(独自の値)
# 斜路の開度ルールの基準セル(culv_gate_ref = 2。出口の代表セルは斜路の上端で天井より高いので、下の階の平らな床の点)
GATE_PT = {"R1": ("P1", 175.0, 115.0), "R2": ("P2", 160.0, 110.0)}
CW = {"cwhigh": 0.385, "cwlow": 0.29}   # 堰の係数の感度(段落ち式 μ = 0.544 / 国総研の式に h ≈ 0.2〜0.3 m で)
QP, QP_BIG = 12.0, 36.0                 # 川からの流入の頂部 (m3/s。通り 1 本あたり。big は天井に届く例)


def zg(y):
    """地上の地盤高 (m)"""
    return 0.002 * (75.0 - y)


ZRAMP1_TOP = zg(103.0)                  # 地上からの斜路の上端(斜路の入口の地盤高)


def inside(x, y, x1, x2, y1, y2):
    return x1 <= x < x2 and y1 <= y < y2


def cell(floor, x, y):
    """平面の点 (x, y)(セルの中心)の (有効か, 標高)"""
    if floor == "G":
        street = inside(x, y, 0, FX, 60, 90) or inside(x, y, 40, 60, 0, FY) or inside(x, y, 120, 140, 0, FY)
        return street, zg(y)
    if floor == "B1":
        plaza = inside(x, y, 80, 110, 56, 94)
        corridor = inside(x, y, 10, 190, 68, 82)
        branch = (inside(x, y, 44, 56, 20, 60) or inside(x, y, 44, 56, 90, 126)
                  or inside(x, y, 124, 136, 20, 60) or inside(x, y, 124, 136, 90, 126))
        shops = inside(x, y, 10, 190, 60, 68) or inside(x, y, 10, 190, 82, 90)
        wall = ((x - 10.0) % 16.0) < 2.0             # 店舗の仕切り壁(16 m ごと、厚さ 2 m)
        under_branch = inside(x, y, 44, 56, 0, FY) or inside(x, y, 124, 136, 0, FY)
        return plaza or corridor or branch or (shops and (not wall or under_branch)), ZB1
    if floor == "B2":
        return inside(x, y, 70, 130, 60, 90), ZB2
    if floor == "B3":
        if inside(x, y, 50, 150, 70, 80):
            return True, ZB3
        if inside(x, y, 2, 198, 64, 70) or inside(x, y, 2, 198, 80, 86):
            return True, ZTR - 0.01 * max(0.0, 50.0 - x) - 0.01 * max(0.0, x - 150.0)
        return False, 0.0
    if floor == "P1":
        if inside(x, y, *RAMP1):
            f = (x - RAMP1[0]) / (RAMP1[1] - RAMP1[0])
            return True, ZRAMP1_TOP + (ZP1 - ZRAMP1_TOP) * f
        return inside(x, y, 144, 196, 94, 136) and not inside(x, y, 140, 164, 98, 108), ZP1
    if floor == "P2":
        if inside(x, y, *RAMP2):
            f = (RAMP2[1] - x) / (RAMP2[1] - RAMP2[0])
            return True, ZP1 + (ZP2 - ZP1) * f
        return inside(x, y, 144, 196, 94, 136) and not inside(x, y, 172, 200, 118, 128), ZP2
    raise ValueError(floor)


def zmid(rect):
    f, x1, x2, y1, y2 = rect
    return cell(f, (x1 + x2) / 2, (y1 + y2) / 2)[1]


# 階をまたぐ所(カルバート。param.txt の番号の順)。src・dst は (階, x1, x2, y1, y2) の矩形のセル群
# (先頭のセル = 代表セル)。B は幅 (m)、step は入口の天端の地盤(床)からの高さ (m)、zout は下流側の敷高
LINKS = [
    # 地上 → 地下街 B1(地下街の出入口の階段)
    dict(name="E1", src=("G", 24, 28, 60, 62), dst=("B1", 24, 28, 70, 72), B=3.0, step=0.15, zout=ZB1),
    dict(name="E2", src=("G", 172, 176, 60, 62), dst=("B1", 172, 176, 70, 72), B=3.0, step=0.15, zout=ZB1),
    dict(name="E3", src=("G", 66, 70, 88, 90), dst=("B1", 66, 70, 78, 80), B=2.0, step=0.15, zout=ZB1),
    dict(name="E4", src=("G", 150, 154, 88, 90), dst=("B1", 150, 154, 78, 80), B=2.0, step=0.15, zout=ZB1),
    dict(name="E5", src=("G", 58, 60, 30, 34), dst=("B1", 48, 52, 30, 34), B=2.0, step=0.15, zout=ZB1),
    dict(name="E6", src=("G", 120, 122, 110, 114), dst=("B1", 128, 132, 110, 114), B=2.0, step=0.15, zout=ZB1),
    # 地上 → 改札階 B2(地下鉄の出入口。段差を高くしてある)
    dict(name="E7", src=("G", 98, 102, 88, 90), dst=("B2", 98, 102, 84, 88), B=3.0, step=0.30, zout=ZB2),
    # 地下街 B1 → 改札階 B2、改札階 B2 → ホーム B3(駅の中の階段。段差なし)
    dict(name="S1", src=("B1", 84, 88, 58, 62), dst=("B2", 84, 88, 62, 66), B=4.0, step=0.0, zout=ZB2),
    dict(name="S2", src=("B1", 102, 106, 88, 92), dst=("B2", 102, 106, 80, 84), B=4.0, step=0.0, zout=ZB2),
    dict(name="S3", src=("B2", 74, 78, 74, 76), dst=("B3", 74, 78, 74, 76), B=3.0, step=0.0, zout=ZB3),
    dict(name="S4", src=("B2", 122, 126, 74, 76), dst=("B3", 122, 126, 74, 76), B=3.0, step=0.0, zout=ZB3),
    # 地上 → 駐車場 P1(斜路の入口のハンプ。下流側は斜路の上端)、P1 → P2(層の間の斜路の上端。段差なし)
    dict(name="R1", src=("G", 138, 140, 100, 106), dst=("P1", 140, 142, 100, 106), B=6.0, step=0.15, zout=ZRAMP1_TOP),
    dict(name="R2", src=("P1", 190, 196, 120, 126), dst=("P2", 194, 196, 120, 126), B=6.0, step=0.0, zout=ZP1),
]
GROUND = [ln["name"] for ln in LINKS if ln["src"][0] == "G"]        # 地上の入口(止水板を置ける所)


def zin_of(ln, barrier=False):
    return zmid(ln["src"]) + (BARRIER if barrier else ln["step"])


def gate_cell(ln, dx):
    """斜路の開度ルールの基準セル (i, j)(下の階の平らな床。GATE_PT)"""
    f, x, y = GATE_PT[ln["name"]]
    return plan_to_cell(f, x, y, dx)


# ケース: param.txt(基本ケース base)からの違い
CASES = {
    "barrier": dict(barrier=GROUND),                                  # 地上の入口すべてに止水板
    "gap": dict(barrier=[n for n in GROUND if n != "E3"]),           # E3 だけ止水板がない
    "cwhigh": dict(cw=CW["cwhigh"]),
    "cwlow": dict(cw=CW["cwlow"]),
    "big": dict(qp=QP_BIG),                                           # 川からの流入が 3 倍(天井に届く例)
    "bigopen": dict(qp=QP_BIG, gates=False),                          # big で、天井で閉じる開度ルールを外す(比べ)
    "1m": dict(dx=1.0),                                               # 格子 1 m(格子による違いの確認)
}
GROUPS = {"list": ["base", "barrier", "gap", "cwhigh", "cwlow", "big", "bigopen"], "fine": ["1m"]}


def build(dx):
    """格子(領域マスクと地盤高)。各階の使う範囲を置き場所に置く"""
    nx, ny = int(round(GX / dx)), int(round(GY / dx))
    mask = [[0] * nx for _ in range(ny)]
    z = [[0.0] * nx for _ in range(ny)]
    for f in FLOORS:
        x0, x1, y0, y1 = BOX[f]
        px, py = PLACE[f]
        for jb in range(int(round((y1 - y0) / dx))):
            for ib in range(int(round((x1 - x0) / dx))):
                act, zz = cell(f, x0 + (ib + 0.5) * dx, y0 + (jb + 0.5) * dx)
                i, j = int(round(px / dx)) + ib, int(round(py / dx)) + jb
                if act:
                    if f != "G" and (j == 0 or j == ny - 1):
                        sys.exit("underground floor %s touches the north or south edge of the grid" % f)
                    mask[j][i] = 1
                    z[j][i] = zz
    return dict(dx=dx, nx=nx, ny=ny, nxf=int(round(FX / dx)), nyf=int(round(FY / dx)), mask=mask, z=z)


def plan_to_cell(f, x, y, dx):
    """階 f の平面の点 (x, y) を含むセルの (i, j)(1 スタート)"""
    x0, x1, y0, y1 = BOX[f]
    px, py = PLACE[f]
    if not (x0 <= x < x1 and y0 <= y < y1):
        sys.exit("point (%g, %g) is outside the area used by floor %s" % (x, y, f))
    return int(round(px / dx)) + int((x - x0) // dx) + 1, int(round(py / dx)) + int((y - y0) // dx) + 1


def to_plan(a, f, dx, fill=0.0):
    """格子の配列 a から階 f の部分を、平面の全体(nyf × nxf)の配列に写す。使う範囲の外は fill"""
    nxf, nyf = int(round(FX / dx)), int(round(FY / dx))
    out = [[fill] * nxf for _ in range(nyf)] if not hasattr(a, "shape") else None
    x0, x1, y0, y1 = BOX[f]
    px, py = PLACE[f]
    i0, j0 = int(round(px / dx)), int(round(py / dx))
    b0, c0 = int(round(x0 / dx)), int(round(y0 / dx))
    nbx, nby = int(round((x1 - x0) / dx)), int(round((y1 - y0) / dx))
    if out is None:
        import numpy as np
        res = np.full((nyf, nxf), fill, dtype=float)
        res[c0:c0 + nby, b0:b0 + nbx] = a[j0:j0 + nby, i0:i0 + nbx]
        return res
    for jb in range(nby):
        for ib in range(nbx):
            out[c0 + jb][b0 + ib] = a[j0 + jb][i0 + ib]
    return out


def rect_cells(rect, g):
    """階の平面の矩形 (階, x1, x2, y1, y2) に中心が入るセルの (i, j)(1 スタート)。北から南、西から東の順"""
    f, x1, x2, y1, y2 = rect
    dx = g["dx"]
    out = []
    for jj in range(int(round(y1 / dx)), int(round(y2 / dx))):
        for ii in range(int(round(x1 / dx)), int(round(x2 / dx))):
            i, j = plan_to_cell(f, (ii + 0.5) * dx, (jj + 0.5) * dx, dx)
            if g["mask"][j - 1][i - 1] != 1:
                sys.exit("cell (%d, %d) is outside the domain mask: %s" % (i, j, rect))
            out.append((i, j))
    return out


def write_grid(dx, root):
    g = build(dx)
    root = os.path.join(HERE, root)
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, "mask.txt"), "w") as fo:
        for row in g["mask"]:
            fo.write(" ".join(str(v) for v in row) + "\n")
    with open(os.path.join(root, "z.txt"), "w") as fo:
        for row in g["z"]:
            fo.write(" ".join("%.4f" % v for v in row) + "\n")
    for k, (x1, x2) in enumerate([(40, 60), (120, 140)], start=1):      # 川からの流入(北の端の通り)
        with open(os.path.join(root, "inflow%d.txt" % k), "w") as fo:
            for i in range(int(round(x1 / dx)), int(round(x2 / dx))):
                fo.write("%d %d\n" % plan_to_cell("G", (i + 0.5) * dx, 0.5 * dx, dx))
    for ln in LINKS:
        for side, tag in (("src", "in"), ("dst", "out")):
            with open(os.path.join(root, "%s_%s.txt" % (ln["name"], tag)), "w") as fo:
                for (ii, jj) in rect_cells(ln[side], g):
                    fo.write("%d %d\n" % (ii, jj))
    return g


def read_param():
    with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
        return f.read().split("\n")


def check_base(lines):
    """param.txt のカルバートの値が LINKS(地形)と一致することを確かめる"""
    want = {}
    for n, ln in enumerate(LINKS, start=1):
        want["fn_culv_in_cell(%d)" % n] = "'%s_in.txt'" % ln["name"]
        want["fn_culv_out_cell(%d)" % n] = "'%s_out.txt'" % ln["name"]
        want["culv_width(%d)" % n] = "%.1f" % ln["B"]
        want["culv_zin(%d)" % n] = "%.3f" % zin_of(ln)
        want["culv_zout(%d)" % n] = "%.3f" % ln["zout"]
        c = CEIL[ln["dst"][0]]                            # 下の階の天井で閉じる開度ルール
        if ln["name"][0] in "ES":                         # 階段: 出口の代表セル(下の階)の水位
            want["culv_gate_ref(%d)" % n] = "1"
        else:                                             # 斜路: 下の階の平らな床の基準セル
            want["culv_gate_ref(%d)" % n] = "2"
            want["culv_gate_cell(:,%d)" % n] = "%d, %d" % gate_cell(ln, 2.0)
        want["culv_gate_rule(:,1,%d)" % n] = "%.2f, 1.0" % (c - GATE_BAND)
        want["culv_gate_rule(:,2,%d)" % n] = "%.2f, 0.0" % c
    seen = {}
    for line in lines:
        body = line.split("!")[0]
        if "=" in body:
            k, v = [t.strip() for t in body.split("=", 1)]
            seen[k] = v
    bad = [k for k, v in want.items() if k not in seen or (seen[k] != v and not _same_num(seen[k], v))]
    if bad:
        sys.exit("param.txt values do not match the topography: %s (expected %s)" % (bad, [want[k] for k in bad]))


def _same_num(a, b):
    try:
        return abs(float(a) - float(b)) < 5e-4
    except ValueError:
        return False


def write_case(case, lines):
    c = CASES[case]
    rep = {"dir_result": "'result_%s'" % case}
    note = {}
    if "barrier" in c:
        for n, ln in enumerate(LINKS, start=1):
            if ln["name"] in c["barrier"]:
                rep["culv_zin(%d)" % n] = "%.3f" % zin_of(ln, barrier=True)
                note["culv_zin(%d)" % n] = "止水板 %.1f m" % BARRIER
    if "dx" in c:
        g = build(c["dx"])
        rep.update({"dir_data": "'data_1m'", "lx": "%.1f" % (g["nx"] * c["dx"]), "ly": "%.1f" % FY,
                    "nx": str(g["nx"]), "ny": str(g["ny"]), "dt": "0.05", "dt_file": "120"})
        for n, ln in enumerate(LINKS, start=1):
            if ln["name"] in GATE_PT:
                rep["culv_gate_cell(:,%d)" % n] = "%d, %d" % gate_cell(ln, c["dx"])
    out = ["! このファイルは gen_data.py が param.txt から作る(ケース %s)。編集は param.txt と gen_data.py で" % case]
    if c.get("gates") is False:
        out.append("! 階段と斜路の、天井で閉じる開度ルール(culv_gate_ref・culv_gate_cell・culv_gate_rule)を外してある(天井を表さない計算との比べ)")
    done = set()
    for line in lines:
        body = line.split("!")[0]
        key = body.split("=", 1)[0].strip() if "=" in body and not line.strip().startswith("!") else None
        if key in rep:
            lhs = body.split("=", 1)[0]
            old = body.split("=", 1)[1].strip()
            if old != rep[key]:
                line = "%s= %s" % (lhs, rep[key])
                line = "%-34s ! 基本ケースは %s%s" % (line, old, ("。" + note[key]) if key in note else "")
            done.add(key)
        if "qp" in c and key and key.startswith("inflow_val") and line.split("!")[0].rstrip().endswith(", %.1f" % QP):
            line = line.replace(", %.1f" % QP, ", %.1f" % c["qp"]) + "   ! 基本ケースは %.1f" % QP
            done.add("qp")
        if c.get("gates") is False and key and key.startswith("culv_gate_"):
            done.add("gates")
            continue
        out.append(line)
        if "cw" in c and key and key.startswith("culv_zout("):
            n = int(key[len("culv_zout("):-1])
            if LINKS[n - 1]["name"][0] in "ES":                # 階段だけ(斜路の入口のハンプは本間のまま)
                out.append("  culv_cw(%d) = %.3f" % (n, c["cw"]))
                done.add("cw")
    missing = (set(rep) | ({"qp"} if "qp" in c else set()) | ({"cw"} if "cw" in c else set())
               | ({"gates"} if c.get("gates") is False else set())) - done
    if missing:
        sys.exit("param.txt has no line for %s (case %s)" % (sorted(missing), case))
    with open(os.path.join(HERE, "param_%s.txt" % case), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip("\n") + "\n")


def main():
    if len(sys.argv) > 1 and sys.argv[1] in GROUPS:
        print(" ".join(GROUPS[sys.argv[1]]))
        return
    lines = read_param()
    check_base(lines)
    for dx, root in [(2.0, "data_2m"), (1.0, "data_1m")]:
        g = write_grid(dx, root)
        print("%s: %d × %d cells, %d active cells" % (root, g["nx"], g["ny"], sum(map(sum, g["mask"]))))
    for case in CASES:
        write_case(case, lines)
    print("param_<case>.txt: " + " ".join(CASES))


if __name__ == "__main__":
    main()
