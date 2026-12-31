#!/usr/bin/env python3
"""periodic の格子データとセルの一覧を書く(Python 標準ライブラリのみ)

周期境界(北と南の辺の組。f_bc_n = f_bc_s = 4)では、格子データの北の端と南の端に、反対側の 3 行の写しを
付けて渡す。独立な行(計算する行)を NU とすると、格子の行数は NU + 6 で、計算する行は 4〜NU+3 行目。
  pad(rows)   … 独立な行の表に、写しの行を付ける
  roll(rows)  … 独立な行の表を、南へ SHIFT 行だけ回す(周期なので、下の端から出た行は上の端に入る)

データは data_<構成>_s0/(もとの配置)と data_<構成>_s7/(SHIFT = 7 行だけ南へ回した配置)に書く。どちらも
同じ数を並べ替えただけなので、周期の折り返しが正しければ、2 つの計算の結果は、回し戻すとビット単位で一致する。
  chan   平らな水路(一様な流れが摩擦で減速する)。s0 だけ
  wave   平らな水路(継ぎ目に節がある定常波)。s0 だけ
  strip  沿岸に一様な海岸(勾配 1/25)。s0 だけ
  hump   でこぼこの床の浅い池。水の山が継ぎ目をまたぐ。東の一部は乾いている
  nh     hump の水を深くしたもの(非静水圧)。流入と水位の規定のセルから 5 セルの縁が、継ぎ目の向こう側に掛かる
  rain   でこぼこの斜面。雨・粗度・樹木・建物の分布と、継ぎ目をまたぐ流入・水位の規定・湧き出しのセル
  sand   hump と同じ床の閉じた池。砂の床を、水の山の崩れが動かす
  mix    でこぼこの斜面(混合粒径)。西の辺から砂を与える
  debris 急な斜面(勾配 0.45)。継ぎ目をまたぐ土砂の塊が流れ出し、床を削る
  coast  沿岸に一様でない海岸(斜めの入射波・沿岸流・砂の移動)
  sea    海のセルに潮位を与え、海岸堤防を越えた水が樹木のある陸へ入る
使い方: python3 make_periodic.py
"""
import math
import os
import random

NW = 3                   # 両端に付ける写しの行の数(実行時の表示「rows 1-3 ... are copies」と同じ)
SHIFT = 7                # 行ずらしの試験でずらす行の数
NX, NU = 32, 16          # 行ずらしの試験の列の数と、独立な行の数


def pad(rows):
    """北の端に南の 3 行の写しを、南の端に北の 3 行の写しを付ける"""
    return rows[-NW:] + rows + rows[:NW]


def roll(rows, s):
    """南へ s 行だけ回す"""
    n = len(rows)
    return [rows[(j - s) % n] for j in range(n)]


def smooth(a):
    """3 点移動平均(列は端を延ばし、行は周期)"""
    b = []
    for r in a:
        e = [r[0]] + r + [r[-1]]
        b.append([0.25 * e[i] + 0.5 * e[i + 1] + 0.25 * e[i + 2] for i in range(len(r))])
    n = len(b)
    return [[0.25 * b[j - 1][i] + 0.5 * b[j][i] + 0.25 * b[(j + 1) % n][i] for i in range(len(b[0]))] for j in range(n)]


def noise(seed, amp, times=2):
    """なめらかな乱数の分布(最大の絶対値が amp)。種を決めるので、いつも同じ"""
    g = random.Random(seed)
    a = [[g.uniform(-1.0, 1.0) for _ in range(NX)] for _ in range(NU)]
    for _ in range(times):
        a = smooth(a)
    m = max(abs(v) for r in a for v in r)
    return [[amp * v / m for v in r] for r in a]


def table(f):
    return [[f(i, j) for i in range(NX)] for j in range(NU)]


def hump(xc, yc, r, top):
    """中心 (xc, yc)・半径 r(セル)・高さ top の放物面の山。行は周期"""
    def f(i, j):
        dy = abs(j + 0.5 - yc)
        dy = min(dy, NU - dy)
        return max(top * (1.0 - ((i + 0.5 - xc) ** 2 + dy ** 2) / r ** 2), 0.0)
    return table(f)


def put(d, name, rows, fmt):
    os.makedirs(d, exist_ok=True)
    with open("%s/%s.txt" % (d, name), "w") as f:
        for r in pad(rows):
            f.write(" ".join(fmt % v for v in r) + "\n")


def both(case, name, rows, fmt="%.4f"):
    """もとの配置と、SHIFT 行だけ回した配置の両方を書く"""
    for s in (0, SHIFT):
        put("data_%s_s%d" % (case, s), name, roll(rows, s), fmt)


def cells(case, name, lst):
    """セルの一覧(列は 1 始まり、行は独立な行の 0 始まりの番号)を、格子の番号で書く"""
    for s in (0, SHIFT):
        d = "data_%s_s%d" % (case, s)
        os.makedirs(d, exist_ok=True)
        with open("%s/%s.txt" % (d, name), "w") as f:
            for i, j in lst:
                f.write("%d %d\n" % (i, (j + s) % NU + 1 + NW))


# ---- 理論と比べる計算・側方 Neumann と比べる計算(もとの配置だけ)----
CHAN_NX, CHAN_NU = 6, 12
WAVE_NX, WAVE_NU, WAVE_H, WAVE_A = 4, 40, 10.0, 0.01
STRIP_NX, STRIP_NU = 40, 8


def strip_z(i):
    """沿岸に一様な海岸の地盤高: 西の端 -4 m から勾配 1/25 で東へ上がる(セルは 5 m)"""
    return -4.0 + 0.2 * (i + 0.5)


def main():
    put("data_chan_s0", "z", [[0.0] * CHAN_NX for _ in range(CHAN_NU)], "%.1f")
    put("data_wave_s0", "z", [[0.0] * WAVE_NX for _ in range(WAVE_NU)], "%.1f")
    put("data_wave_s0", "h", [[WAVE_H + WAVE_A * math.sin(2 * math.pi * (j + 0.5) / WAVE_NU)] * WAVE_NX for j in range(WAVE_NU)], "%.10f")
    put("data_strip_s0", "z", [[strip_z(i) for i in range(STRIP_NX)] for _ in range(STRIP_NU)], "%.4f")

    # ---- 行ずらしの試験(もとの配置と、SHIFT 行だけ回した配置)----
    # 池: でこぼこの床と、東へ上がる岸。水の山の中心は継ぎ目の 1 行南
    pond = noise(1, 0.10)
    pond = table(lambda i, j: pond[j][i] + max(0.0, 0.05 * (i - 22)))
    top = hump(12.0, 1.0, 6.0, 0.8)
    both("hump", "z", pond)
    both("hump", "h", table(lambda i, j: max(0.2 - max(0.0, 0.05 * (i - 22)), 0.0) + top[j][i]))
    both("nh", "z", pond)
    both("nh", "h", table(lambda i, j: max(0.5 - max(0.0, 0.05 * (i - 22)), 0.0) + top[j][i]))
    cells("nh", "inflow", [(1, 3), (1, 4)])                            # 継ぎ目から 4・5 行南の、流入の区間(西の辺)
    cells("nh", "stage", [(20, 3), (20, 4)])                           # 同じ行の、水位を規定するセル
    both("sand", "z", pond)
    both("sand", "h", table(lambda i, j: 0.3 + top[j][i]))

    # 斜面: 西が高く、東へ流れ出す(勾配 0.04、セルは 2 m)
    bump = noise(2, 0.25)
    hill = table(lambda i, j: 0.08 * (NX - i - 0.5) + bump[j][i])
    patch = noise(3, 1.0)
    both("rain", "z", hill)
    both("rain", "pr", table(lambda i, j: 60.0 * (1.0 + 0.5 * patch[j][i])))
    both("rain", "rn", table(lambda i, j: 0.05 if patch[j][i] > 0.3 else 0.03))
    both("rain", "gv", table(lambda i, j: 0.6 if patch[j][i] < -0.5 else 1.0))
    both("rain", "bb", table(lambda i, j: 10.0 if patch[j][i] < -0.5 else 0.0))
    both("rain", "cd", table(lambda i, j: 0.3 if 0.0 < patch[j][i] <= 0.3 else 0.0))
    both("rain", "vt", table(lambda i, j: 0.15 + 0.05 * patch[j][i]))
    cells("rain", "inflow", [(1, NU - 2), (1, NU - 1), (1, 0)])        # 継ぎ目をまたぐ流入の区間(西の辺)
    cells("rain", "stage", [(26, NU - 1), (26, 0)])                    # 水位を規定するセル(継ぎ目の両側)
    cells("rain", "source", [(10, 0), (10, NU - 1)])                   # 湧き出しのセル(継ぎ目の両側)
    both("mix", "z", hill)
    both("mix", "h", top)
    cells("mix", "inflow", [(1, NU - 1), (1, 0), (1, 1)])

    # 急な斜面(勾配 0.45)。土砂の塊の中心は継ぎ目の 1 行南
    rough = noise(4, 0.6)
    both("debris", "z", table(lambda i, j: 0.9 * (NX - i - 0.5) + rough[j][i]))
    both("debris", "sd", table(lambda i, j: 0.5 + 0.3 * rough[j][i]))
    both("debris", "db", hump(8.0, 1.0, 5.0, 0.4))

    # 海岸: 勾配 1/25。汀線より上に、高さ 1.2 m ほどの崖があり、位置と高さが行によって違う
    wavy = noise(5, 1.0)
    both("coast", "z", table(lambda i, j: round(-4.0 + 0.2 * (i + 0.5) + 0.10 * wavy[j][i]
                                                + (1.2 + 0.2 * wavy[j][i] if i + 2.0 * wavy[j][i] > 23 else 0.0), 4)))

    # 海と堤防と樹木: 西の 4〜6 列が海のセル、堤防は 13・14 列の境
    both("sea", "z", table(lambda i, j: -1.5 + 0.10 * (i + 0.5) + 0.10 * wavy[j][i]))
    both("sea", "sw", table(lambda i, j: 1 if i + 1.0 * wavy[j][i] < 4.5 else 0), "%d")
    both("sea", "side", table(lambda i, j: 1 if i < 13 else 0), "%d")
    both("sea", "wall", table(lambda i, j: 0.8 + 0.2 * wavy[j][i] if i == 13 else -9999.0))
    both("sea", "cd", table(lambda i, j: 0.4 if i > 14 and patch[j][i] > 0.0 else 0.0))


if __name__ == "__main__":
    main()
