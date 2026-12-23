#!/usr/bin/env python3
"""津波の土砂移動の大型水路実験 TSTLE(Yoshii ら 2017・2018)の公開データと論文の補足資料から、例題が使う数値だけを
data_yoshii/ に抜き出す。

  python3 extract_yoshii.py <C1.mat などのあるディレクトリ> <2017 年の補足資料.pdf> <2018 年の補足資料.pdf>

元のデータ:
  水位・流速・濃度・地形  Yoshii, T., Tanaka, S., Matsuyama, M. (2018): Tsunami Sediment Transport Laboratory Experiment
      (TSTLE). Mendeley Data, V1, doi:10.17632/7348bmbbsx.1(CC BY 4.0)。米国の津波の土砂のワークショップのベンチマーク 3
      (https://www1.udel.edu/kirby/tsunami_sediment/problems/benchmark_3.html)も同じデータを配っている。
      ケースごとの C<番号>.mat:
        xf (1, n)                 固定床の水路の計測点の位置 x (m)
        fixed_data (13001, 4, n)  列は時刻 (s)・静水面からの水位(陸では水深)(m)・水平流速 (m/s)。4 列目は使わない。
                                  0.01 秒ごと、0〜130 秒
        movable_data (13001, 2, 2)  移動床の水路の濁度計 2 点(x = 36 m・44 m)の時刻 (s) と濃度 (mg/L)
        topo_data (m, 4)          移動床の水路の x (m)・実験の前の河床高・後の河床高・地形の変化 (m)。1 mm ごと
  陸の堆積量  論文(CC BY 4.0)の補足資料の図 B.21(c)(2017 年。C1〜C3)と図 A.2(c)(2018 年。C6〜C13)。砂のない陸
      (x ≥ 50 m)に積もった砂を 0.25 m ごとに採取して量った、面積あたりの質量の棒グラフ。図はベクトルデータなので、
      pdftocairo で SVG にして、棒の高さと対数の目盛りから値を読む(読み取りの細かさは値の 2〜4 %)
出力(長さ m、時間 s、流速 m/s):
  stage_<ケース>.csv.gz   固定床の水路の x = 2.0 m の水位 eta。0.05 秒ごとの平均(計算の沖の境界に与える)
  gauges_<ケース>.csv.gz  固定床の水路の GAUGES の点の水位(陸では水深)eta と流速 u。0.1 秒ごとの中央値(流速計の上限に
                          振り切れたとがりを除く)。流速計のない点の u は書かない
  bed_<ケース>.csv.gz     移動床の水路の地形の変化 dz (mm。+ 堆積、− 侵食)。0.05 m ごとの平均
  deposits.csv            砂のない陸に積もった砂の面積あたりの質量 (g/cm²)。0.25 m ごと。採取していない所は nan
  conc_x44.csv            移動床の水路の x = 44 m の濃度(重量 %)。0.5 秒ごとの平均。C6・C7・C12 は 100 % を超える
                          値が続き、C11 はほとんど動かないので書かない
依存: numpy・scipy・pdftocairo(poppler)。この抜き出しのときだけ使う。例題の計算・図化は data_yoshii/ だけを読む
"""
import gzip
import io
import os
import re
import subprocess
import sys

import numpy as np
from scipy.io import loadmat

CASES = ["C1", "C2", "C3", "C6", "C7", "C8", "C11", "C12", "C13"]
GAUGES = [20.0, 30.0, 40.0, 44.0, 50.0, 56.0, 64.0, 72.0, 80.0]
X_STAGE = 2.0
CONC = ["C1", "C2", "C3", "C8", "C13"]
# 堆積量の図: ケース → (補足資料 0 = 2017 年・1 = 2018 年、ページ、ページの上から何番目の図か、下端の目盛りの 10 の指数)
FIGURE = {"C1": (0, 22, 0, -5), "C2": (0, 22, 1, -4), "C3": (0, 23, 0, -2), "C6": (1, 4, 0, -5), "C7": (1, 4, 1, -5),
          "C8": (1, 5, 0, -2), "C11": (1, 6, 0, -5), "C12": (1, 6, 1, -2), "C13": (1, 7, 0, -2)}
SRC = ["Source: Yoshii, T., Tanaka, S. and Matsuyama, M. (2018): Tsunami Sediment Transport Laboratory Experiment (TSTLE), "
       "Mendeley Data, V1, doi:10.17632/7348bmbbsx.1, licensed under CC BY 4.0 "
       "(https://creativecommons.org/licenses/by/4.0/)",
       "Papers: Yoshii, T., Tanaka, S. and Matsuyama, M. (2017): Tsunami deposits in a super-large wave flume, Marine Geology, "
       "391, 98-107, doi:10.1016/j.margeo.2017.07.020; Yoshii et al. (2018): Marine Geology, 400, 107-118, "
       "doi:10.1016/j.margeo.2018.03.007"]


def open_out(path, notes, columns):
    if path.endswith(".gz"):   # 圧縮の時刻を 0 に固定して、抜き出し直しても同じバイト列にする
        f = io.TextIOWrapper(gzip.GzipFile(path, "wb", mtime=0), encoding="utf-8", newline="")
    else:
        f = open(path, "w", encoding="utf-8", newline="")
    for h in SRC + notes:
        f.write("# " + h + "\n")
    f.write(",".join(columns) + "\n")
    return f


def blocks(v, n):
    """先頭から n 個ずつの組(行 = 組)"""
    m = len(v) // n
    return v[:m * n].reshape(m, n)


def num(v, d):
    s = f"{v:.{d}f}"
    return "0" if float(s) == 0 else s


def svg_boxes(pdf, page):
    """PDF の 1 ページの図形を (塗り, 線, x の最小・最大, y の最小・最大, 点の数) の並びで返す(単位は点。y は下向き)"""
    svg = subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page), pdf, "-"], check=True,
                         capture_output=True).stdout.decode()
    out = []
    for p in re.findall(r"<path ([^>]*?)/>", svg, re.S):
        fill, stroke, d = (re.search(r'(?:^|\s)%s="([^"]*)"' % k, p) for k in ("fill", "stroke", "d"))
        v = np.array([float(a) for a in re.findall(r"-?\d+\.?\d*", d.group(1))])
        x, y = v[0::2], v[1::2]
        m = re.search(r'transform="matrix\(([^)]*)\)"', p)
        if m:
            a, b, c, e, f, g = [float(q) for q in re.split(r"[ ,]+", m.group(1).strip())]
            x, y = a * x + c * y + f, b * x + e * y + g
        out.append((fill.group(1) if fill else "", stroke.group(1) if stroke else "", x.min(), x.max(), y.min(), y.max(),
                    len(x)))
    return out


def read_deposit(boxes, nth, e0):
    """図 (c) の棒 → {x (m): 堆積量 (g/cm²)}。橙の棒の下端で図を見つけ、灰色の格子線(縦は 5 m、横は 10 倍ごと)で目盛りを決める"""
    orange, grey = "rgb(100%, 64.", "rgb(39.9"
    foot = []
    for y in sorted(b[5] for b in boxes if b[0].startswith(orange) and b[1] and b[3] - b[2] < 5):
        if not foot or y - foot[-1] > 50:
            foot.append(y)
    yb = foot[nth]
    row = sorted((b[4] for b in boxes if b[1].startswith(grey) and b[3] - b[2] > 150 and b[5] - b[4] < 0.5
                  and yb - 34 < b[4] < yb + 0.3), reverse=True)
    col = sorted({round(b[2], 1) for b in boxes if b[1].startswith(grey) and b[3] - b[2] < 0.5 and b[5] - b[4] > 25
                  and yb - 40 < b[4] < yb + 5})
    n = 2                                                       # 上の図の格子線を混ぜない(間隔がそろう所まで)
    while n < len(row) and abs((row[n - 1] - row[n]) / (row[0] - row[1]) - 1) < 0.05:
        n += 1
    decade = -np.polyfit(np.arange(n), row[:n], 1)[0]
    per_m = np.polyfit(np.arange(len(col)), col, 1)[0] / 5
    bars = {}
    for b in boxes:                                             # 四角(4 点以上)だけ。青の棒は水路の端からあふれた量
        if b[1] and b[3] - b[2] < 5 and abs(b[5] - yb) < 0.3 and 4 <= b[6] <= 8 and not b[0].startswith("rgb(0%, 0%, 100%"):
            x = round((b[2] + b[3]) / 2, 2)
            bars[x] = max(bars.get(x, 0.0), 10 ** ((b[5] - b[4]) / decade + e0))
    x0 = min(bars)                                              # 最初の棒は x = 20 m
    return {round((20 + (x - x0) / per_m) * 4) / 4: a for x, a in bars.items()}


def main():
    src, pdfs = sys.argv[1], sys.argv[2:4]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_yoshii")
    os.makedirs(out, exist_ok=True)
    conc = {}
    for c in CASES:
        m = loadmat(os.path.join(src, c + ".mat"))
        xf, f, tp = m["xf"].ravel(), m["fixed_data"], m["topo_data"]
        # ---- 沖の境界に与える水位
        k = int(np.argmin(np.abs(xf - X_STAGE)))
        t, e = blocks(f[:, 0, k], 5).mean(1), blocks(f[:, 1, k], 5).mean(1)
        with open_out(f"{out}/stage_{c}.csv.gz", [f"Adapted: case {c}, water level at x = 2.0 m of the fixed-bed channel, "
                                                  "means over 0.05 s"], ["t_s", "eta_m"]) as g:
            g.writelines(f"{a:.2f},{num(b, 4)}\n" for a, b in zip(t, e))
        # ---- 固定床の水路の水位(陸では水深)と流速
        cols, data = ["t_s"], [np.median(blocks(f[:, 0, 0], 10), 1)]
        for x in GAUGES:
            k = int(np.argmin(np.abs(xf - x)))
            if abs(xf[k] - x) > 0.01:
                continue
            cols.append(f"eta_{x:g}")
            data.append(np.median(blocks(f[:, 1, k], 10), 1))
            if np.abs(f[:, 2, k]).max() > 0:
                cols.append(f"u_{x:g}")
                data.append(np.median(blocks(f[:, 2, k], 10), 1))
        with open_out(f"{out}/gauges_{c}.csv.gz",
                      [f"Adapted: case {c}, fixed-bed channel, medians over 0.1 s. eta_<x> (m): water level above still water "
                       "(depth on land), u_<x> (m/s): horizontal velocity at x (m) from the channel entrance"], cols) as g:
            for r in np.array(data).T:
                g.write(f"{r[0]:.2f}," + ",".join(num(v, 3) for v in r[1:]) + "\n")
        # ---- 移動床の水路の地形の変化
        x, dz = tp[:, 0], tp[:, 3]
        ib = np.floor(x / 0.05 + 1e-6).astype(int)
        with open_out(f"{out}/bed_{c}.csv.gz", [f"Adapted: case {c}, bed change of the movable-bed channel (+ deposition, "
                                                "- erosion), means over 0.05 m; x is the centre of the interval"],
                      ["x_m", "dz_mm"]) as g:
            for q in np.unique(ib):
                g.write(f"{(q + 0.5) * 0.05:.3f},{num(np.mean(dz[ib == q]) * 1000, 2)}\n")
        if c in CONC:
            a = m["movable_data"]
            conc[c] = (blocks(a[:, 0, 1], 50).mean(1), blocks(a[:, 1, 1], 50).mean(1) / 1e4)
    with open_out(f"{out}/conc_x44.csv", ["Adapted: sediment concentration (weight %) 5 cm above the bed at x = 44 m of the "
                                          "movable-bed channel, means over 0.5 s, 25-100 s (mg/L / 1e4)"],
                  ["t_s"] + CONC) as g:
        t = conc[CONC[0]][0]
        for i in np.nonzero((t >= 25) & (t < 100))[0]:
            g.write(f"{t[i]:.2f}," + ",".join(num(conc[c][1][i], 3) for c in CONC) + "\n")
    # ---- 陸に積もった砂の質量(採取試料。補足資料の図から)
    pages = {}
    dep = {}
    for c in CASES:
        i, page, nth, e0 = FIGURE[c]
        if (i, page) not in pages:
            pages[i, page] = svg_boxes(pdfs[i], page)
        dep[c] = read_deposit(pages[i, page], nth, e0)
    with open_out(f"{out}/deposits.csv",
                  ["Adapted: mass of sand per unit area (g/cm2) deposited on the fixed bed on land (x >= 50 m), sampled every "
                   "0.25 m; read from the vector graphics of Fig. B.21(c) (C1-C3) and Fig. A.2(c) (C6-C13) of the supplementary "
                   "information of the two papers (open access, CC BY 4.0)"], ["x_m"] + CASES) as g:
        for x in np.arange(50.25, 90.0, 0.25):
            g.write(f"{x:.2f}," + ",".join(f"{dep[c][x]:.3g}" if x in dep[c] else "nan" for c in CASES) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
