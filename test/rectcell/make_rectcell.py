#!/usr/bin/env python3
"""test/rectcell の入力(data_<構成>/)と設定(p_<構成>.txt)を作る(Python の標準ライブラリだけ。developer.md §10)。

  python3 make_rectcell.py

構成の名前は <流れ>_<東西の幅>x<南北の幅>(m)。流れは次の 5 つ:
  bore   平面のダム破壊。流れは東向き(param_bore.txt)
  ring   円形のダム破壊。流れは全部の向き(param_ring.txt)
  wedge  川底が横断方向に傾く川の等流。流れは東向き(param_wedge.txt)
  uni    格子に斜めの一様な流れ(param_uni.txt)。名前の末尾は、流れの向き(東から南へ測った角度 °)
  bend   1 セル幅の曲がった水路の定常な流れ(param_bend.txt)
bore の名前の末尾の _donor3・_donor0 と、uni の _diag は、移流項の設定を変えた構成。bend の _river は、川幅をセルより狭くした
構成(MODES)。
値と式は Check_rectcell.py・Fig.py が import して使う(対で保守する)。
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
G = 9.8                                          # m_sysparam の既定の gg と同じ
DTR, DTW = 0.025, 0.075                          # 時間刻み (s) ÷ セルの短い辺 (m): ダム破壊・川
HI, HO = 10.0, 1.0                               # ダム破壊の初めの水深 (m)。src/user_initial.f90 の dambreak_step と同じ
BORE_L, BORE_W, BORE_T = 600.0, 24.0, 20.0      # 平面のダム破壊: 東西・南北の長さ (m)、時刻 (s)
RING_L, RING_R, RING_T = 280.0, 60.0, 8.0        # 円形のダム破壊: 領域の 1 辺・初めの半径 (m)、時刻 (s)
WL, WB, WS, WN = 768.0, 100.0, 0.0005, 0.030     # 川: 長さ・幅 (m)、勾配、粗度
WH = (1.0, 3.0)                                  # 川の水深 (m): 北岸・南岸
WM, WZ = 2, 20.0                                 # 両岸の陸のセルの行の数、陸の地盤高 (m)
UNI_L, UNI_T, UNI_H, UNI_U = 48.0, 20.0, 1.0, 1.0   # 一様な流れ: 領域の 1 辺 (m)、時刻 (s)、水深 (m)、速さ (m/s)
BEND_PATH = "E" * 4 + ("S" * 4 + "D" * 4) * 2 + "E" * 10   # 曲がった水路: 上流端からの進み方(東・南・南東)
BEND_START = (3, 3)                              # 上流端のセル(1 始まり)
BEND_S, BEND_N, BEND_Q, BEND_T = 0.002, 0.030, 1.0, 400.0   # 水路に沿う勾配、粗度、東へ進む区間の単位幅流量 (m²/s)、時刻 (s)
BEND_R, BEND_Z = 0.6, 30.0                       # _river の川幅 (m)、水路の外の地盤の高さ (m)
DTB = 0.05                                       # 曲がった水路の時間刻み (s) ÷ セルの短い辺 (m)

MODES = {"donor3": {("list_enc", "f_advection_donor"): "3", ("list_enc", "f_advection_bend"): "1",
                    ("list_enc", "f_advection_lateral"): "0"},                               # 前の既定の移流項
         "donor0": {("list_enc", "f_advection_donor"): "0", ("list_enc", "f_advection_bend"): "0",
                    ("list_enc", "f_advection_lateral"): "0"},
         "diag": {("list_enc", "f_advection_diagonal"): "1"},
         "river": {("list_sysparam", "fn_channel"): "'-'", ("list_geoinfo", "fn_rw"): "'rw.txt'",
                   ("list_geoinfo", "rn0_rw"): "%g" % BEND_N}}
BORE = ("bore_2x2", "bore_4x2", "bore_4x1", "bore_2x4", "bore_1x4", "bore_4x1_donor3", "bore_4x1_donor0")
RING = ("ring_2x2", "ring_4x1", "ring_1x4")
WEDGE = ("wedge_4x4", "wedge_16x4", "wedge_32x4")
UNI = ("uni_4x2_50", "uni_4x1_10", "uni_4x1_50", "uni_1x4_60", "uni_4x1_30_diag")
BEND = ("bend_4x2", "bend_4x1", "bend_4x1_river")
CASES = BORE + RING + WEDGE + UNI + BEND


def parse(name):
    """構成の名前 → (流れ, dx, dy, 設定の名前か None)"""
    w = name.split("_")
    dx, dy = (float(v) for v in w[1].split("x"))
    return w[0], dx, dy, (w[-1] if w[-1] in MODES else None)


def uni_flow(name):
    """一様な流れの向き (°) と、東向き・南向きの流速 (m/s)"""
    a = float(name.split("_")[2])
    return a, UNI_U * math.cos(math.radians(a)), UNI_U * math.sin(math.radians(a))


def bend_line(name):
    """曲がった水路の、セル(1 始まりの列・行)、上流端からの距離 (m)、次のセルへの連結の長さ (m) と幅 (m)、流量 (m³/s)"""
    _, dx, dy, mode = parse(name)
    dr = math.hypot(dx, dy)
    step = {"E": (1, 0, dx, dy), "S": (0, 1, dy, dx), "D": (1, 1, dr, dx * dy / dr)}     # 列・行の進み、長さ、水路の幅
    cells, s, length, width = [BEND_START], [0.0], [], []
    for c in BEND_PATH:
        di, dj, a, b = step[c]
        cells.append((cells[-1][0] + di, cells[-1][1] + dj))
        s.append(s[-1] + a)
        length.append(a)
        width.append(min(b, BEND_R) if mode == "river" else b)
    return cells, s, length, width, BEND_Q * width[0]


def size(name):
    """格子の数 (nx, ny)"""
    kind, dx, dy, _ = parse(name)
    if kind == "bore":
        return round(BORE_L / dx), round(BORE_W / dy)
    if kind == "ring":
        return round(RING_L / dx), round(RING_L / dy)
    if kind == "uni":
        return round(UNI_L / dx), round(UNI_L / dy)
    if kind == "bend":
        c = bend_line(name)[0]
        return c[-1][0], c[-1][1] + 2
    return round(WL / dx), math.ceil(WB / dy) + 2 * WM


def wedge_depth(name):
    """川の行ごとの等流の水深 (m)。陸の行は 0。行は北が先頭"""
    _, _, dy, _ = parse(name)
    ny = size(name)[1]
    n = [(j - WM + 0.5) * dy / WB for j in range(ny)]
    return [WH[0] + (WH[1] - WH[0]) * a if 0.0 < a < 1.0 else 0.0 for a in n]


def wedge_level(name, i):
    """川の列 i(0 始まり)の等流の水位 (m)"""
    return -WS * (i + 0.5) * parse(name)[1]


def write(path, rows, fmt):
    with open(path, "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def ring_input(name, d):
    """円の内 HI・外 HO。円の縁のセルは、セルを 8 × 8 に分けた点のうち、円の内にある割合で決める"""
    _, dx, dy, _ = parse(name)
    nx, ny = size(name)
    m = 8
    o = [(k + 0.5) / m - 0.5 for k in range(m)]
    rows = []
    for j in range(ny):
        y = (j + 0.5) * dy - RING_L / 2
        row = []
        for i in range(nx):
            x = (i + 0.5) * dx - RING_L / 2
            a = sum((x + p * dx) ** 2 + (y + q * dy) ** 2 < RING_R ** 2 for p in o for q in o) / m ** 2 \
                if abs(math.hypot(x, y) - RING_R) < dx + dy else float(math.hypot(x, y) < RING_R)
            row.append(HO + (HI - HO) * a)
        rows.append(row)
    write(os.path.join(d, "h0.txt"), rows, "%.6f")


def wedge_input(name, d):
    nx, ny = size(name)
    h = wedge_depth(name)
    write(os.path.join(d, "h0.txt"), [[v] * nx for v in h], "%.6f")
    write(os.path.join(d, "mask.txt"), [[1 if v > 0 else 0] * nx for v in h], "%d")
    write(os.path.join(d, "z.txt"), [[wedge_level(name, i) - v if v > 0 else WZ for i in range(nx)] for v in h], "%.6f")
    for fn, i in (("up.txt", 1), ("down.txt", nx)):
        write(os.path.join(d, fn), [(i, j + 1) for j in range(ny) if h[j] > 0], "%d")


def bend_input(name, d):
    """水路に沿って下がる川底と、等流の水深。_river は、河道の印と川幅も"""
    nx, ny = size(name)
    cells, s, _, width, q = bend_line(name)
    z, h = [[BEND_Z] * nx for _ in range(ny)], [[0.0] * nx for _ in range(ny)]
    rw, wd = [[0] * nx for _ in range(ny)], [[0.0] * nx for _ in range(ny)]
    for k, (i, j) in enumerate(cells):
        z[j - 1][i - 1] = -BEND_S * s[k]
        h[j - 1][i - 1] = (q / width[min(k, len(width) - 1)] * BEND_N / math.sqrt(BEND_S)) ** 0.6
        rw[j - 1][i - 1], wd[j - 1][i - 1] = 1, BEND_R
    write(os.path.join(d, "z.txt"), z, "%.6f")
    write(os.path.join(d, "h0.txt"), h, "%.6f")
    if parse(name)[3] == "river":
        write(os.path.join(d, "rw.txt"), rw, "%d")
        write(os.path.join(d, "width.txt"), wd, "%.3f")


def setkey(text, group, key, val):
    """namelist のグループの中の key を置き換える。なければグループの先頭に足す"""
    m = re.search(rf"^&{group}\b[^\n]*\n(.*?)^/", text, flags=re.S | re.M)
    if not m:
        raise SystemExit(f"make_rectcell: &{group} is not in the settings")
    body, n = re.subn(rf"^(\s*){re.escape(key)}\s*=\s*[^!\n]*", lambda q: f"{q.group(1)}{key} = {val} ", m.group(1), flags=re.M)
    if n == 0:
        body = f"  {key} = {val}\n" + body
    return text[:m.start(1)] + body + text[m.end(1):]


def settings(name):
    """設定ファイルの中で、流れごとの元の設定から変える項目"""
    kind, dx, dy, mode = parse(name)
    nx, ny = size(name)
    s = {("list_sysparam", "dir_result"): f"'result_{name}'", ("list_geoinfo", "nx"): nx, ("list_geoinfo", "ny"): ny,
         ("list_geoinfo", "dx"): dx, ("list_geoinfo", "dy"): dy}
    if kind in INPUT:
        s["list_sysparam", "dir_data"] = f"'data_{name}'"
    if kind == "wedge":
        s["list_sysparam", "dt"] = "%g" % (DTW * min(dx, dy))
        s["list_bound_stage", "stage_eta(1)"] = "%.6f" % wedge_level(name, 0)
        s["list_bound_stage", "stage_eta(2)"] = "%.6f" % wedge_level(name, nx - 1)
    elif kind == "bend":
        s["list_sysparam", "dt"] = "%g" % (DTB * min(dx, dy))
        s["list_bound_source", "src_cell(:,1,1)"] = "%d, %d" % BEND_START
        for k, v in ((1, "0"), (2, "100000")):
            s["list_bound_source", f"src_val(:,{k},1)"] = "%s, %g" % (v, bend_line(name)[4])
    else:
        s["list_sysparam", "dt"] = "%g" % (DTR * min(dx, dy))
    if kind == "uni":
        s["list_initial", "u0"], s["list_initial", "v0"] = ("%.9f" % v for v in uni_flow(name)[1:])
    s.update(MODES.get(mode, {}))
    return s


INPUT = {"ring": ring_input, "wedge": wedge_input, "bend": bend_input}      # 入力のファイルを作る流れ


def main():
    for name in CASES:
        kind = parse(name)[0]
        with open(os.path.join(HERE, f"param_{kind}.txt"), encoding="utf-8") as f:
            t = f.read()
        for (g, k), v in settings(name).items():
            t = setkey(t, g, k, v)
        with open(os.path.join(HERE, f"p_{name}.txt"), "w", encoding="utf-8") as f:
            f.write(t)
        if kind in INPUT:
            d = os.path.join(HERE, f"data_{name}")
            os.makedirs(d, exist_ok=True)
            INPUT[kind](name, d)


if __name__ == "__main__":
    main()
