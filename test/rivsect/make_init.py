#!/usr/bin/env python3
# rivsect: 入力(data_<断面>_<向き>/)と、構成ごとの設定 p_<断面>_<向き>_<構成>.txt の生成
#   make_init.py          5 m 格子の 24 本を書く(Run.sh が呼ぶ)
#   make_init.py fine     V 字の断面を 2.5 m 格子で表した 3 本だけを書く(Run.sh fine が呼ぶ。任意)
#
# 一様な勾配 S の直線の川に、等流の水深の水を静止させて置き、t = 0 に一斉に動かす。両端の影響が届く前の中央は、
# 流れの向きに一様なままなので、各列の流速は自分の水深だけで決まる(README の「理論」)。
#   川に沿う距離 s(下流が正)、横断の距離 n:  s = (a x + b y) / c、 n = (−b x + a y) / c、 c = sqrt(a² + b²)
#   (x は東、y は北。原点は s = n = 0 のセルの中心。(a, b) は川の向きを、東へ a セル・北へ b セルで表したもの)
#   川底の高さ  z = Z0 − S s + zc(n)
# 値と式は Check_rivsect.py・Fig.py が import して使う(対で保守する)。Python の標準ライブラリだけで書く
# (CI のランナーに numpy はない。developer.md §10)
import math
import os
import re
import sys

S, RN, GG = 0.003, 0.035, 9.8          # 勾配、マニングの粗度、重力加速度
B, BANK = 23.0, 0.5                    # 水面の幅 (m)、台形の岸の勾配(鉛直 / 水平)
DX = 5.0                               # 格子間隔 (m)
LU, LD, FREE = 1600.0, 900.0, 2.0      # 測る断面(s = 0)より上流・下流の長さ (m)、水面より上の岸の高さ (m)
TEND, TOUT, DT, Z0 = 240.0, 60.0, 0.25, 20.0   # 計算時間・出力の間隔・時間刻み (s)、原点の川底の高さ (m)

DEPTH = {"flat": 1.75, "trap": 1.75, "vee": 2.3}            # 断面ごとの、中央の水深 (m)
ORIENT = (("r0", (1, 0)), ("r26", (2, 1)), ("r45", (1, 1)))
MODES = {"def": {},                                         # 既定
         "noadv": {("list_sysparam", "f_govequation"): "1"},                       # 移流項なし(局所慣性の式)
         "edge": {("list_sysparam", "fn_enc"): "'-'",                              # 行きと帰りのエッジ水深をそろえる
                  ("list_enc", "f_hcap_upwind"): "3", ("list_enc", "f_dry_head_cap"): "5"}}
RUNS = [(sec, ori, mode, DX) for sec in DEPTH for ori, _ in ORIENT for mode in MODES if (sec, mode) != ("flat", "noadv")]
FINE = [("vee", ori, "def", DX / 2) for ori, _ in ORIENT]


def zc(sec, n):
    """断面の形: 中央の川底からの高さ (m)。川の外は None"""
    a = abs(n)
    if sec == "flat":                                      # 床が平らで、岸は鉛直の壁(幅 25 m = 5 セル)
        return 0.0 if a < 12.5 else None
    z = a * DEPTH[sec] / (B / 2) if sec == "vee" else max(0.0, DEPTH[sec] - (B / 2 - a) * BANK)
    return z if z <= DEPTH[sec] + FREE else None


def name(run):
    sec, ori, mode, dx = run
    return "%s_%s_%s" % (sec, ori, mode if dx == DX else "fine")


def grid(sec, ori, dx):
    """格子と有効なセル: (nx, ny, [(i, j, s, n)])。i は東向き、j はファイルの行(北が先頭)で、どちらも 0 始まり"""
    a, b = dict(ORIENT)[ori]
    c = math.hypot(a, b)
    w = B / 2 + 12.0
    i0 = int(math.ceil((LU * a + w * b) / c / dx))         # 原点のセルより西・南の列と行の数
    k0 = int(math.ceil((LU * b + w * a) / c / dx))
    nx = i0 + int(math.ceil((LD * a + w * b) / c / dx)) + 1
    ny = k0 + int(math.ceil((LD * b + w * a) / c / dx)) + 1
    cells = []
    for j in range(ny):
        y = (ny - 1 - j - k0) * dx
        for i in range(nx):
            x = (i - i0) * dx
            s, n = (a * x + b * y) / c, (a * y - b * x) / c
            if -LU <= s <= LD and zc(sec, n) is not None:
                cells.append((i, j, s, n))
    return nx, ny, cells


def write_data(sec, ori, dx, d):
    os.makedirs(d, exist_ok=True)
    nx, ny, cells = grid(sec, ori, dx)
    z, m, h = ([[c] * nx for _ in range(ny)] for c in "000")
    for i, j, s, n in cells:
        m[j][i] = "1"
        z[j][i] = "%.4f" % (Z0 - S * s + zc(sec, n))
        h[j][i] = "%.4f" % max(DEPTH[sec] - zc(sec, n), 0.0)
    for fn, v in (("z.txt", z), ("mask.txt", m), ("hinit.txt", h)):
        with open(os.path.join(d, fn), "w") as f:
            f.write("\n".join(" ".join(r) for r in v) + "\n")
    return nx, ny


def setkey(text, group, key, val):
    """namelist のグループの中の key を置き換える。なければグループの先頭に足す(グループがなければ末尾に作る)"""
    if not re.search(rf"^&{group}\b", text, flags=re.M):
        text += f"\n&{group}\n\n/\n"
    m = re.search(rf"(&{group}\b.*?\n)(.*?)(\n/)", text, flags=re.S)
    body = m.group(2)
    pat = re.compile(rf"^(\s*){key}\s*=\s*[^!\n]*", flags=re.M)
    if pat.search(body):
        body = pat.sub(lambda mm: f"{mm.group(1)}{key} = {val} ", body, count=1)
    else:
        body = f"  {key} = {val}\n" + body
    return text[:m.start(2)] + body + text[m.end(2):]


def main(runs):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "param.txt"), encoding="utf-8") as f:
        base = f.read()
    size = {}
    for run in runs:
        sec, ori, mode, dx = run
        d = "data_%s_%s%s" % (sec, ori, "" if dx == DX else "_fine")
        if d not in size:
            size[d] = write_data(sec, ori, dx, d)
        nx, ny = size[d]
        t = base
        for (g, k), v in {**{("list_sysparam", "dir_data"): "'%s'" % d,
                             ("list_sysparam", "dir_result"): "'result_%s'" % name(run),
                             ("list_sysparam", "dt"): "%g" % (DT * dx / DX),
                             ("list_geoinfo", "nx"): nx, ("list_geoinfo", "ny"): ny,
                             ("list_geoinfo", "dx"): dx, ("list_geoinfo", "dy"): dx}, **MODES[mode]}.items():
            t = setkey(t, g, k, v)
        with open("p_%s.txt" % name(run), "w", encoding="utf-8") as f:
            f.write(t)


if __name__ == "__main__":
    main(FINE if sys.argv[1:] == ["fine"] else RUNS)
