#!/usr/bin/env python3
"""test/openside の入力(data_<構成>/)と設定(p_<構成>.txt)を作る(Python の標準ライブラリだけ。developer.md §255)。

  python3 make_openside.py

構成の名前:
  still_<辺><型>  開いた辺から有効なセルが離れている静止した水(param_still.txt)。辺は w・e・n・s、型は f_bc_* の 1〜3
  drain_<辺>      2 セル幅の口だけで開いた辺に届く池(param_drain.txt)
  sea             海のセルと、岸に斜めの初めの流れ(param_sea.txt)
  line_x・line_y  1 行・1 列だけの格子への区間流入(param_line.txt)
値と式は Check_openside.py・Fig.py が import して使う(対で保守する)。
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SIDES = "wens"
NL, NW, NV = 25, 8, 15                 # still・drain の格子: 辺に直交する向きのセル数、平行な向きのセル数、有効な列(行)の数
MOUTH = (3, 4)                         # drain の口の行(列)。0 始まり
DX = 10.0                              # セルの寸法 (m)
SEA_N, SEA_Z = 3, (-1.0, -3.0)         # 海のセルの列の数、入力の地盤の高さ (m): 陸(浅い水域)・海のセル
LINE_H, LINE_Q, LINE_T = 0.5, 5.0, 20.0    # 1 行の格子: 初めの水深 (m)、流量 (m³/s)、計算時間 (s)

STILL = tuple("still_%s%d" % (s, t) for s in SIDES for t in (1, 2, 3))
DRAIN = tuple("drain_" + s for s in SIDES)
SEA = ("sea",)
LINE = ("line_x", "line_y")
CASES = STILL + DRAIN + SEA + LINE


def size(name):
    """格子の数 (nx, ny)"""
    k = name.split("_")
    if k[0] in ("still", "drain"):
        return (NL, NW) if k[1][0] in "we" else (NW, NL)
    if k[0] == "sea":
        return 20, 8
    return {"x": (20, 1), "y": (1, 20)}[k[1]]


def mask(name):
    """still・drain の有効なセル(1)。東の辺が開く配置を作り、辺の向きに合わせて回す"""
    kind, s = name.split("_")
    m = [[1 if i < NV or (kind == "drain" and j in MOUTH) else 0 for i in range(NL)] for j in range(NW)]
    if s[0] in "wn":
        m = [r[::-1] for r in m]
    if s[0] in "ns":
        m = [list(c) for c in zip(*m)]
    return m


def write(name, fn, rows, fmt):
    d = os.path.join(HERE, "data_" + name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, fn), "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def setkey(text, group, key, val):
    """namelist のグループの中の key を置き換える。なければグループの先頭に足す"""
    m = re.search(rf"^&{group}\b[^\n]*\n(.*?)^/", text, flags=re.S | re.M)
    if not m:
        raise SystemExit(f"make_openside: &{group} is not in the settings")
    body, n = re.subn(rf"^(\s*){re.escape(key)}\s*=\s*[^!\n]*", lambda q: f"{q.group(1)}{key} = {val} ", m.group(1), flags=re.M)
    if n == 0:
        body = f"  {key} = {val}\n" + body
    return text[:m.start(1)] + body + text[m.end(1):]


def settings(name):
    """設定ファイルの中で、流れごとの元の設定から変える項目"""
    kind, _, tag = name.partition("_")
    nx, ny = size(name)
    s = {("list_sysparam", "dir_result"): f"'result_{name}'", ("list_geoinfo", "nx"): nx, ("list_geoinfo", "ny"): ny}
    if kind != "line":
        s["list_sysparam", "dir_data"] = f"'data_{name}'"
    if kind in ("still", "drain"):
        for d in SIDES:
            s["list_bound_edge", "f_bc_" + d] = (tag[1:] or 1) if d == tag[0] else 0
    return s


def main():
    for name in CASES:
        kind = name.split("_")[0]
        with open(os.path.join(HERE, f"param_{kind}.txt"), encoding="utf-8") as f:
            t = f.read()
        for (g, k), v in settings(name).items():
            t = setkey(t, g, k, v)
        with open(os.path.join(HERE, f"p_{name}.txt"), "w", encoding="utf-8") as f:
            f.write(t)
        if kind in ("still", "drain"):
            write(name, "mask.txt", mask(name), "%d")
        elif kind == "sea":
            nx, ny = size(name)
            write(name, "sw.txt", [[1 if i >= nx - SEA_N else 0 for i in range(nx)]] * ny, "%d")
            write(name, "z.txt", [[SEA_Z[i >= nx - SEA_N] for i in range(nx)]] * ny, "%.2f")


if __name__ == "__main__":
    main()
