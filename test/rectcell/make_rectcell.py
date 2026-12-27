#!/usr/bin/env python3
"""test/rectcell の入力(data_<構成>/)と設定(p_<構成>.txt)を作る(Python の標準ライブラリだけ。developer.md §10)。

  python3 make_rectcell.py

構成の名前は <流れ>_<東西の幅>x<南北の幅>(m)。流れは次の 3 つ:
  bore   平面のダム破壊。流れは東向き(param_bore.txt)
  ring   円形のダム破壊。流れは全部の向き(param_ring.txt)
  wedge  川底が横断方向に傾く川の等流。流れは東向き(param_wedge.txt)
bore の名前の末尾の _donor3・_donor0 は、移流項の設定を変えた構成(MODES)。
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

MODES = {"donor3": {("list_enc", "f_advection_donor"): "3", ("list_enc", "f_advection_bend"): "1",
                    ("list_enc", "f_advection_lateral"): "0"},                               # 前の既定の移流項
         "donor0": {("list_enc", "f_advection_donor"): "0", ("list_enc", "f_advection_bend"): "0",
                    ("list_enc", "f_advection_lateral"): "0"}}
BORE = ("bore_2x2", "bore_4x2", "bore_4x1", "bore_2x4", "bore_1x4", "bore_4x1_donor3", "bore_4x1_donor0")
RING = ("ring_2x2", "ring_4x1", "ring_1x4")
WEDGE = ("wedge_4x4", "wedge_16x4", "wedge_32x4")
CASES = BORE + RING + WEDGE


def parse(name):
    """構成の名前 → (流れ, dx, dy, 設定の名前か None)"""
    w = name.split("_")
    dx, dy = (float(v) for v in w[1].split("x"))
    return w[0], dx, dy, (w[2] if len(w) > 2 else None)


def size(name):
    """格子の数 (nx, ny)"""
    kind, dx, dy, _ = parse(name)
    if kind == "bore":
        return round(BORE_L / dx), round(BORE_W / dy)
    if kind == "ring":
        return round(RING_L / dx), round(RING_L / dy)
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
    if kind != "bore":
        s["list_sysparam", "dir_data"] = f"'data_{name}'"
    if kind == "wedge":
        s["list_sysparam", "dt"] = "%g" % (DTW * min(dx, dy))
        s["list_bound_stage", "stage_eta(1)"] = "%.6f" % wedge_level(name, 0)
        s["list_bound_stage", "stage_eta(2)"] = "%.6f" % wedge_level(name, nx - 1)
    else:
        s["list_sysparam", "dt"] = "%g" % (DTR * min(dx, dy))
    s.update(MODES.get(mode, {}))
    return s


def main():
    for name in CASES:
        kind = parse(name)[0]
        with open(os.path.join(HERE, f"param_{kind}.txt"), encoding="utf-8") as f:
            t = f.read()
        for (g, k), v in settings(name).items():
            t = setkey(t, g, k, v)
        with open(os.path.join(HERE, f"p_{name}.txt"), "w", encoding="utf-8") as f:
            f.write(t)
        if kind != "bore":
            d = os.path.join(HERE, f"data_{name}")
            os.makedirs(d, exist_ok=True)
            (ring_input if kind == "ring" else wedge_input)(name, d)


if __name__ == "__main__":
    main()
