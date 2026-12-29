#!/usr/bin/env python3
"""moored_ship: 桟橋に係留した船の模型に、津波に見立てた往復流を当てる実験(米山ほか 2010)の入力と設定を作る

  python3 make_init.py                 RUNS・SENS のすべてのケースの入力(input/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: 16_design 21_test)

ケース名は <実験の番号>_<綱の曲線>[_<印>]。
  実験の番号  報告書の 1〜26(data_yoneyama/motion.csv)
  綱の曲線    design = 設計の曲線(報告書の図-5 の実線)、test = 作った綱を引いて測った点の中央(同じ図の丸)
  印          _cd16 = 横の抗力係数を 1.6 倍にする(結果に合わせた値)
              _react = 船が受けた抗力を流れに返す(drift_ships.py の --reaction)。格子 0.25 m
              _dt = 時間刻みを半分にする
              _break = 綱が、報告書の評価の基準(1 本 5.5 N)で切れる
param.txt は注釈付きの雛形で、param_<ケース>.txt は、行を差し替えて書く。

座標: 計算領域は、水路の、船を置いた平らな区間(流れの向きに 10.5 m、幅 7.5 m)。x は流れの向き(東 = 引き波の向き)、y は水路の幅の
向き。船の中央は領域の中央。船首の向きは、東から反時計回りに、実験の流れの入射角だけ回した向きで、桟橋は左舷の側にある。引き波(東へ
向かう流れ)が、船を桟橋から離す。

入力の作り方(README の「入力の作り方」):
  流れ     両端の列で水を出し入れして、中央の流速を u = A sin(2πt/T) にする。細長い水路の中の往復流は、中央から離れるほど
           流速が小さくなる定常波(u = A cos(k(x − x_c)) sin ωt)になるので、両端の流量は A cos(kL/2) sin ωt から決める。
  水面     計算の始まり(流速 0、加速度が最大)の水面は、この定常波の t = 0 の形に傾けておく。
  船       長さは垂線間長、質量は排水重量 ÷ 9.8 m/s²。中央横断面係数は、見本の既定(0.98)。
  桟橋     防舷材 4 基の先端を結ぶ線(船の左舷の面から 0 m)を面とする、動かない四角。杭の桟橋なので、水は通す(open = 1)。
  係留索   係船柱と綱の付け根の位置は、報告書の図-8 から読んだ値。初めの張力 0.63 N。綱の上下の傾きは数えない(高さの記載がない)。
"""
import csv
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_yoneyama")

# ---- 水路(報告書の 3.1 節・図-9)と、計算の設定
LENGTH, WIDTH, DEPTH = 10.5, 7.5, 0.30     # 計算する区間の長さ・幅・水深 (m)
CYCLES = 5                                 # 1 回の実験の周期の数
DX, DT = 0.5, 0.05                         # 格子 (m)・時間刻み (s)
G = 9.8

# ---- 船・桟橋・係留索(報告書の表-1・図-8。船の軸で見た位置 (m)。船首の向き・左舷の向きを正とし、原点は船の中央)
SHIP = {"full": dict(length=3.87, width=0.63, draft=0.22, weight=3760.0), "half": dict(length=3.75, width=0.63, draft=0.15, weight=2200.0)}
FENDER = 0.6                               # 防舷材(0.4 m 間隔で 4 基)の、中央から端の 1 基までの距離
T0 = 0.63                                  # 初めの張力 (N)
LINES = (("B-1", 3.679, 0.415, 2.170, 0.0), ("B-2a", 2.018, 0.975, 1.831, 0.153), ("B-2b", 2.018, 0.975, 1.797, 0.153),
         ("B-3", 0.246, 0.415, 1.382, 0.297), ("B-4", -0.246, 0.415, -1.356, 0.297), ("B-5a", -1.984, 0.975, -1.873, 0.170),
         ("B-5b", -1.984, 0.975, -1.916, 0.153), ("B-6", -3.687, 0.415, -2.153, 0.0))   # 名前、係船柱、綱の付け根
LIMIT = 5.5                                # 綱 1 本の破断荷重 (N。報告書の表-6)

CURVES = {"design": "設計の綱の曲線", "test": "測った綱の曲線"}
TAGS = {"cd16": "横の抗力係数 1.6 倍", "react": "抗力を流れに返す。格子 0.25 m", "dt": "時間刻みを半分", "break": "綱が 5.5 N で切れる"}
RUNS = [f"{n}_{c}" for c in CURVES for n in range(1, 27)]
SENS = [f"{n}_design_cd16" for n in range(1, 27)] + ["16_design_react", "21_design_react", "24_design_react", "16_design_dt", "16_design_break"]


def read_csv(name):
    """data_yoneyama/ の CSV(# の行を飛ばす)を、行の辞書の並びで返す(数に読める値は数にする)"""
    def value(s):
        try:
            return float(s)
        except ValueError:
            return s
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return [{k: value(v) for k, v in r.items()} for r in csv.DictReader(ln for ln in f if not ln.startswith("#"))]


CASES = {int(r["no"]): r for r in read_csv("motion.csv")}


def parse_case(name):
    """ケース名から (実験の番号, 綱の曲線, 印) を返す"""
    m = re.fullmatch(r"(\d+)_(%s)(?:_(%s))?" % ("|".join(CURVES), "|".join(TAGS)), name)
    if not m or int(m.group(1)) not in CASES:
        sys.exit(f"make_init.py: unknown case {name}")
    return int(m.group(1)), m.group(2), m.group(3) or ""


def lateral_drag(load):
    """横の抗力係数(drift_ships.py の式。UFC 4-159-03)"""
    s = SHIP[load]
    L, B, T, volume = s["length"], s["width"], s["draft"], s["weight"] / G / 1000.0
    deep = 0.22 * math.sqrt(L * L * 0.98 * B * T / (B * volume))
    return deep + (3.2 - deep) * (T / DEPTH) ** 2


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def write_flow(period, speed, dx):
    """往復流の境界と初期水位を input/T<周期>_U<流速>[_dx25]/ に書き、フォルダの名前を返す"""
    name = "T%g_U%g" % (period, speed) + ("" if dx == DX else "_dx%g" % (100 * dx))
    ddir = os.path.join(HERE, "input", name)
    nx, ny = round(LENGTH / dx), round(WIDTH / dx)
    w, a = 2.0 * math.pi / period, speed / 1000.0
    k = w / math.sqrt(G * DEPTH)
    x = (np.arange(nx) + 0.5) * dx - LENGTH / 2.0
    level = DEPTH - DEPTH * a * k / w * np.sin(k * x)
    write(os.path.join(ddir, "level.txt"), (" ".join("%.7f" % q for q in level) + "\n") * ny)
    for side, i, sign in (("west", 1, 1.0), ("east", nx, -1.0)):
        write(os.path.join(ddir, side + ".txt"), "".join(f"{i} {j}\n" for j in range(1, ny + 1)))
        t = np.arange(400 * CYCLES + 1) * period / 400.0
        q = sign * DEPTH * WIDTH * a * math.cos(k * LENGTH / 2.0) * np.sin(w * t)
        write(os.path.join(ddir, f"q_{side}.txt"), "".join("%.7f %.8f\n" % p for p in zip(t / 60.0, q)))
    return name, nx, ny


def write_case(name):
    """船・桟橋・係留索(input/<ケース>/)と、設定(param_<ケース>.txt)を書く"""
    no, curve, tag = parse_case(name)
    r = CASES[no]
    s, angle = SHIP[r["load"]], math.radians(r["angle"])
    c, q = math.cos(angle), math.sin(angle)
    place = lambda a, b: (LENGTH / 2.0 + c * a - q * b, WIDTH / 2.0 + q * a + c * b)   # noqa: E731  船の軸 → 計算領域
    ddir = os.path.join(HERE, "input", name)
    cd = 1.6 * lateral_drag(r["load"]) if tag == "cd16" else None
    write(os.path.join(ddir, "ship.csv"),
          "name,x,y,angle,length,width,mass,draft" + (",cd" if cd else "") + "\n"
          + "ship,%g,%g,%g,%g,%g,%.2f,%g" % (*place(0.0, 0.0), r["angle"], s["length"], s["width"], s["weight"] / G, s["draft"])
          + (",%.3f" % cd if cd else "") + "\n")
    write(os.path.join(ddir, "pier.csv"), "x,y,angle,length,width,open\n"
          + "%.4f,%.4f,%g,%g,1,1\n" % (*place(0.0, s["width"] / 2.0 + 0.5), r["angle"], 2.0 * FENDER))
    text = "ship,name,x,y,bx,by,curve,strength,t0\n"
    for line, x, y, bx, by in LINES:
        text += "ship,%s,%.4f,%.4f,%g,%g,data_yoneyama/line_%s.csv,%s,%g\n" % (
            line, *place(x, y), bx, by, curve, "%g" % LIMIT if tag == "break" else "", T0)
    write(os.path.join(ddir, "lines.csv"), text)

    dx = 0.25 if tag == "react" else DX
    dt = DT / 2.0 if tag in ("react", "dt") else DT
    flow, nx, ny = write_flow(r["period"], r["speed"], dx)
    rep = {"dt": "%g" % dt, "tt": "%g" % (CYCLES * r["period"]), "dt_disp": "%g" % (r["period"] / 2.0), "dt_file": "%g" % (r["period"] / 4.0),
           "nx": str(nx), "ny": str(ny), "dx": "%g" % dx, "dy": "%g" % dx, "dir_data": f"'input/{flow}'", "dir_result": f"'result_{name}'"}
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done = set()
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        if line.startswith("! examples/moored_ship:"):          # 見出しをこのケースのものに
            line = "! examples/moored_ship: 実験 %d(角度 %g 度、%s、周期 %g 秒、最大流速 %g mm/s)、%s" % (
                no, r["angle"], {"full": "満載", "half": "半載"}[r["load"]], r["period"], r["speed"], CURVES[curve]) + (f"、{TAGS[tag]}" if tag else "")
        if "このファイルは注釈付きの雛形" in line:
            continue
        key = line.split("=")[0].strip() if "=" in line and not line.startswith("!") else None
        if key in rep:
            done.add(key)
            head, _, tail = line.partition("=")
            note = tail.split("!", 1)[1].strip() if "!" in tail else ""
            line = f"{head}= {rep[key]}"
            if note and key not in ("dt", "dt_file"):
                line = line.ljust(max(28, len(line) + 1)) + "! " + note
        out.append(line)
    if set(rep) - done:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(set(rep) - done)}")
    write(os.path.join(HERE, f"param_{name}.txt"), "\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or RUNS + SENS
    for load, s in SHIP.items():
        blocked = s["length"] * s["draft"] / (WIDTH * DEPTH)
        print(f"{load}: lateral drag coefficient {lateral_drag(load):.3f} (draft / depth {s['draft'] / DEPTH:.3f}), "
              f"broadside the ship covers {100 * blocked:.0f} % of the channel section")
    for name in names:
        write_case(name)
    print(f"{len(names)} cases written")


if __name__ == "__main__":
    main()
