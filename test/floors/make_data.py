#!/usr/bin/env python3
"""test/floors の入力データを data_floors/ に書く(コミット済み。再生成用)。

  python3 make_data.py

1 枚の格子(Δx = 2 m、49 × 15 セル)に、地上 G・地下 1 階 B1・地下 2 階 B2 の
3 つのブロック(各 15 × 15 セル = 30 m × 30 m)を並べ、間の 2 列を領域マスクの外にする。

- mask.txt  : 領域マスク。G は i = 1..15、B1 は i = 18..32、B2 は i = 35..49(全行)
- z.txt     : 床の標高。G 0 m、B1 −5 m、B2 −10 m(マスクの外は 0)
- hinit.txt : 初期水深。G に 0.5 m、地下は乾燥
- z_ramp.txt: 構成 2(param_gate.txt)の床の標高。z.txt の B1 の北の行(j = 3)の西端 4 セル
              (i = 18〜21)を斜路(−1 → −4 m)にしたもの
"""
import os

NX, NY = 49, 15
BLOCKS = [(1, 15, 0.0, 0.5), (18, 32, -5.0, 0.0), (35, 49, -10.0, 0.0)]   # (i1, i2, 床, 初期水深)


def value(i, k):
    for b in BLOCKS:
        if b[0] <= i <= b[1]:
            return b[k]
    return None


os.makedirs("data_floors", exist_ok=True)
with open("data_floors/mask.txt", "w") as f:
    for j in range(1, NY + 1):
        f.write(" ".join("1" if value(i, 2) is not None else "0" for i in range(1, NX + 1)) + "\n")
with open("data_floors/z.txt", "w") as f:
    for j in range(1, NY + 1):
        f.write(" ".join("%.1f" % (value(i, 2) if value(i, 2) is not None else 0.0)
                         for i in range(1, NX + 1)) + "\n")
with open("data_floors/hinit.txt", "w") as f:
    for j in range(1, NY + 1):
        f.write(" ".join("%.1f" % (value(i, 3) if value(i, 3) is not None else 0.0)
                         for i in range(1, NX + 1)) + "\n")
RAMP = {(18, 3): -1.0, (19, 3): -2.0, (20, 3): -3.0, (21, 3): -4.0}   # 構成 2 の斜路 (i, j): 標高
with open("data_floors/z_ramp.txt", "w") as f:
    for j in range(1, NY + 1):
        f.write(" ".join("%.1f" % RAMP.get((i, j), value(i, 2) if value(i, 2) is not None else 0.0)
                         for i in range(1, NX + 1)) + "\n")
