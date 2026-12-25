#!/usr/bin/env python3
"""stageside の地形・海域マスク・初期の水深を書く(Python 標準ライブラリのみ)

ss_z.txt: 長さ 600 m・幅 40 m(120 × 8 セル、Δx = Δy = 5 m)の水路。河床は西端の −3 m から東端の
  −1.5 m へ一様に上がる(セル中心 x_i = (i − 0.5)Δx、z = −3 + 1.5 x/600。値は 0.00625 の倍数 =
  10 進 5 桁で厳密。test/wfdoppler の水路と同じ形)。南北(8 行)に一様。
ss_sw.txt: 海域マスク(1 = 海のセル)。東端の 1 列だけが 1(t3・t4・r3・r4 の構成)。
ss_mx_z.txt・ss_mx_h.txt: 起伏のある底と、その上の水の山(初期の水深)。200 m × 150 m(40 × 30 セル。mx4 の構成)。
ss_my_z.txt・ss_my_h.txt: 同じ値を、行と列を入れ替えて書いたもの(30 × 40 セル。my4 の構成)。
使い方: python3 make_stageside.py > ss_z.txt
        python3 make_stageside.py sw > ss_sw.txt
        python3 make_stageside.py mound       (ss_mx_*.txt・ss_my_*.txt の 4 個を書く)
"""
import math
import sys

NX, NY, DX = 120, 8, 5.0
L = NX * DX
MX, MY = 40, 30                          # 水の山の格子(mx4 の列数・行数)


def z(i):
    return -3.0 + 1.5 * (i + 0.5) * DX / L


def mound_bed(x, y):
    """水の山の計算の底 (m): −1.5 m のまわりの起伏と、ゆるい傾き。x・y は北西の角から東・南へ測る (m)"""
    return (-1.5 + 0.4 * math.sin(2 * math.pi * x / 110.0 + 0.7) * math.cos(2 * math.pi * y / 85.0 + 0.3)
            + 0.002 * x - 0.001 * y)


def mound_level(x, y):
    """初期の水位 (m): 静水 0 m の上の、中心から外れた高さ 0.6 m の山"""
    return 0.6 * math.exp(-((x - 80.0) / 45.0) ** 2 - ((y - 82.5) / 35.0) ** 2)


def mound():
    """(底, 初期の水深) を [行][列] で。どちらも書き出す桁(0.00001 m)に丸めた値"""
    xy = [[((i + 0.5) * DX, (j + 0.5) * DX) for i in range(MX)] for j in range(MY)]
    zb = [[round(mound_bed(*p), 5) for p in row] for row in xy]
    h = [[round(mound_level(*p) - b, 5) for p, b in zip(row, rz)] for row, rz in zip(xy, zb)]
    return zb, h


def write(name, a):
    with open(name, "w") as f:
        for row in a:
            f.write(" ".join("%9.5f" % v for v in row) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["mound"]:
        for q, a in zip("zh", mound()):
            write("ss_mx_%s.txt" % q, a)
            write("ss_my_%s.txt" % q, zip(*a))          # 行と列を入れ替える
    else:
        for j in range(NY):
            if sys.argv[1:] == ["sw"]:
                print(" ".join("1" if i == NX - 1 else "0" for i in range(NX)))
            else:
                print(" ".join("%10.5f" % z(i) for i in range(NX)))
