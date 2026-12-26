#!/usr/bin/env python3
"""test/obliquebore の入力(data_<構成>/h0.txt)と設定(p_<構成>.txt)を作る(Python の標準ライブラリだけ。developer.md §10)。

  python3 make_obliquebore.py

構成の名前は <流れ>_<向き>[_<東西の幅>x<南北の幅>][_off]
  流れ   still  止まった水へ進む段波
         along  前線に沿って流れる水へ進む段波
         jump   止まった跳水。上流から段波の速さで流れ込み、前線に沿っても流れる
  向き   前線の法線が、東から北へ回った角度(°)。前線は、この向きへ進む(jump では、水がこの逆の向きから流れ込む)
  幅     セルの寸法 (m)。書かなければ 2 m の正方形
  _off   f_advection_diagonal = 0(既定の移流項)。書かなければ 1
どれも、初めの水深が、領域の中心を通る直線の片側で 10 m、反対側で 1 m のダム破壊に、一様な流速を足したもの(param.txt)。
値と式は Check_obliquebore.py・Fig.py が import して使う(対で保守する)。
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
G = 9.8                                     # m_sysparam の既定の gg と同じ
HL, HR = 10.0, 1.0                          # 初めの水深 (m): 高い側・低い側
SIZE, T, DTF = 340.0, 10.0, 1.0             # 領域の 1 辺 (m)、計算時間 (s)、出力の間隔 (s)
DTR = 0.025                                 # 時間刻み (s) ÷ セルの短い辺 (m)
ANGLES = (0, 15, 30, 45)
SQUARE = tuple("%s_%02d" % (k, a) for k in ("still", "along", "jump") for a in ANGLES)
RECT = ("still_30_4x2", "still_60_4x2", "still_60_2x4")
ON = SQUARE + RECT
OFF = tuple(c + "_off" for c in SQUARE + RECT[:2])
CASES = ON + OFF


def stoker(hl=HL, hr=HR):
    """平らな床・摩擦なしのダム破壊(Stoker 1957)の、段波の後ろの水深 hm、流速 um、段波の速さ s"""
    a, b = hr * (1 + 1e-9), hl
    for _ in range(200):
        h = 0.5 * (a + b)
        u = 2.0 * (math.sqrt(G * hl) - math.sqrt(G * h))                    # 膨張波の後ろの流速
        if u * h / (h - hr) > math.sqrt(G * h * (h + hr) / (2.0 * hr)):     # 質量の式の速さ > 運動量の式の速さ
            a = h
        else:
            b = h
    return h, u, u * h / (h - hr)


HM, UM, S = stoker()
FLOW = {"still": (0.0, 0.0), "along": (0.0, -5.0), "jump": (-S, -0.5 * S)}  # 一様な流速 (m/s): 法線の向き・前線に沿う向き


def parse(name):
    """構成の名前 → 流れ・向き (°)・dx・dy・f_advection_diagonal"""
    w = name.split("_")
    on = 1
    if w[-1] == "off":
        on = 0
        w = w[:-1]
    dx, dy = (float(v) for v in w[2].split("x")) if len(w) > 2 else (2.0, 2.0)
    return w[0], float(w[1]), dx, dy, on


def size(name):
    """格子の数 (nx, ny)"""
    _, _, dx, dy, _ = parse(name)
    return round(SIZE / dx), round(SIZE / dy)


def below(t, a, b):
    """幅 2a・2b の 2 つの一様分布の和が t を下回る確率(セルのうち、直線の片側にある面積の割合)"""
    a, b = max(a, b), min(a, b)
    if t >= a + b:
        return 1.0
    if t <= -a - b:
        return 0.0
    if abs(t) <= a - b:
        return 0.5 + 0.5 * t / a
    p = (a + b - abs(t)) ** 2 / (8.0 * a * b)
    return 1.0 - p if t > 0 else p


def depth(name):
    """初めの水深(行のリスト。北端の行が先頭)。直線が通るセルは、両側の面積の割合で決める"""
    _, th, dx, dy, _ = parse(name)
    nx, ny = size(name)
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    rows = []
    for j in range(ny):
        y = SIZE / 2 - (j + 0.5) * dy
        rows.append([HR + (HL - HR) * below(-(((i + 0.5) * dx - SIZE / 2) * c + y * s), 0.5 * dx * abs(c), 0.5 * dy * abs(s))
                     for i in range(nx)])
    return rows


def velocity(name):
    """初めの一様な流速 (m/s): 東向きと南向き(ENCflow の u0・v0)"""
    kind, th, _, _, _ = parse(name)
    un, vt = FLOW[kind]
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return un * c - vt * s, -(un * s + vt * c)


def setkey(text, group, key, val):
    """namelist のグループの中の key を置き換える"""
    m = re.search(rf"^&{group}\b[^\n]*\n(.*?)^/", text, flags=re.S | re.M)
    if not m:
        raise SystemExit(f"make_obliquebore: &{group} is not in param.txt")
    body, n = re.subn(rf"^(\s*){re.escape(key)}\s*=\s*[^!\n]*", lambda q: f"{q.group(1)}{key} = {val} ", m.group(1), flags=re.M)
    if n != 1:
        raise SystemExit(f"make_obliquebore: {key} is not in &{group} of param.txt")
    return text[:m.start(1)] + body + text[m.end(1):]


def main():
    with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
        base = f.read()
    for name in CASES:
        _, _, dx, dy, on = parse(name)
        nx, ny = size(name)
        u0, v0 = velocity(name)
        data = "data_" + (name[:-4] if on == 0 else name)
        t = base
        for g, k, v in (("list_sysparam", "dt", "%g" % (DTR * min(dx, dy))), ("list_sysparam", "dir_data", f"'{data}'"),
                        ("list_sysparam", "dir_result", f"'result_{name}'"), ("list_enc", "f_advection_diagonal", on),
                        ("list_geoinfo", "nx", nx), ("list_geoinfo", "ny", ny), ("list_geoinfo", "dx", dx), ("list_geoinfo", "dy", dy),
                        ("list_initial", "u0", "%.6f" % (u0 + 0.0)), ("list_initial", "v0", "%.6f" % (v0 + 0.0))):
            t = setkey(t, g, k, v)
        with open(os.path.join(HERE, f"p_{name}.txt"), "w", encoding="utf-8") as f:
            f.write(t)
        if on:
            os.makedirs(os.path.join(HERE, data), exist_ok=True)
            with open(os.path.join(HERE, data, "h0.txt"), "w") as f:
                for r in depth(name):
                    f.write(" ".join("%.6f" % v for v in r) + "\n")


if __name__ == "__main__":
    main()
