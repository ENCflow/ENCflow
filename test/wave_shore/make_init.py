#!/usr/bin/env python3
# wave_shore 検定の入力: 一様勾配 S の海浜(北が陸)に正弦波状の汀線の擾乱
#   z = -S (y - YL - a sin(2 pi x / L))。水位 0 なので y < YL + η は乾いた浜(z > 0)、
#   南へ深くなる。汀線は領域の内側にある(領域の縁の扱いに依らない)ので、検定は
#   等深線(h = 0.5 m と 0.8 m)の位置で測る。
#   bar 構成(段 3 (b) の検定): 擾乱のない直線汀線の沖に水没砂州(x = XB1〜XB2、y = YB1〜YB2、
#   天端の水深 HBAR、非侵食 = 水没離岸堤)を置く。遮蔽ありでは陰の浜の中央が休み、砂は陰の
#   風上側(東)の縁に溜まり、風下側が侵食される(回折がないので陰の中央に舌状砂州はできない)。
#   right・left 構成(漂砂の向きの対称の検定): 擾乱 1 波長の小さい浜(200 m × 100 m)と、その東西を
#   入れ替えた地形。波も東西に入れ替えると(110° と 70°)、漂砂は西(海に向かって右)と東(左)へ動く。
#   turn 構成(再開の検定。restart_check.sh): right の浜の砕波帯に、水没砂州(x = XT1〜XT2、y = YT1〜YT2、天端の
#   水深 HBAR)と乾いた島(x = XI1〜XI2、y = YI1〜YI2、地盤高 ZI)を置く。どちらも非侵食。波の向きを途中で変えるので、
#   砂州の陰(露出度が 0 と 1 の間)と島の陰(0)が動く。
#   python3 make_init.py z > zinit.txt / sd > sdinit.txt /  z bar > zinit_bar.txt / sd bar > sdinit_bar.txt
#   python3 make_init.py z right > zinit_right.txt / z left > zinit_left.txt(土層は一様。sd0 で与える)
#   python3 make_init.py z turn > zinit_turn.txt / sd turn > sdinit_turn.txt
import sys
import numpy as np
NX, NY, DX = 320, 96, 2.5        # 800 m x 240 m
YL, S, A, L = 20.0, 0.02, 6.0, 200.0  # 汀線の位置 y (m)、海底勾配、擾乱振幅 (m)、波長 (m)
SD = 10.0
XB1, XB2, YB1, YB2, HBAR = 350.0, 450.0, 45.0, 55.0, 0.2   # 水没砂州の範囲 (m) と天端の水深 (m)
NXP, NYP = 80, 40                # right・left・turn の小さい浜(200 m x 100 m)
XT1, XT2, YT1, YT2 = 60.0, 100.0, 40.0, 47.5               # turn の水没砂州の範囲 (m)
XI1, XI2, YI1, YI2, ZI = 130.0, 155.0, 42.5, 50.0, 0.5     # turn の乾いた島の範囲 (m) と地盤高 (m)

def fields(bar=False):
    x = (np.arange(NX) + 0.5) * DX
    y = (np.arange(NY) + 0.5) * DX
    X, Y = np.meshgrid(x, y)
    eta = 0.0 if bar else A * np.sin(2 * np.pi * X / L)
    z = -S * (Y - YL - eta)
    if bar:
        inb = (X >= XB1) & (X < XB2) & (Y >= YB1) & (Y < YB2)
        z = np.where(inb, -HBAR, z)
    sd = np.full_like(z, SD)
    if bar:
        sd = np.where(inb, 0.0, sd)          # 砂州は非侵食(水没離岸堤)。遮蔽の効果を持続させる
    return z, sd

def beach_pair(tag):
    """right・left の地盤: 擾乱 1 波長の浜(right)と、東西を入れ替えた浜(left)"""
    x = (np.arange(NXP) + 0.5) * DX
    y = (np.arange(NYP) + 0.5) * DX
    X, Y = np.meshgrid(x, y)
    z = -S * (Y - YL - A * np.sin(2 * np.pi * X / L))
    return z[:, ::-1] if tag == "left" else z

def beach_turn():
    """turn の地盤と土層厚: right の浜に、水没砂州と乾いた島を置く"""
    x = (np.arange(NXP) + 0.5) * DX
    y = (np.arange(NYP) + 0.5) * DX
    X, Y = np.meshgrid(x, y)
    z = beach_pair("right")
    sd = np.full_like(z, SD)
    for x1, x2, y1, y2, top in ((XT1, XT2, YT1, YT2, -HBAR), (XI1, XI2, YI1, YI2, ZI)):
        part = (X >= x1) & (X < x2) & (Y >= y1) & (Y < y2)
        z[part], sd[part] = top, 0.0
    return z, sd

if __name__ == "__main__":
    kind, case = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
    if case in ("right", "left"):
        out = beach_pair(case)
    else:
        z, sd = beach_turn() if case == "turn" else fields(bar=(case == "bar"))
        out = {"z": z, "sd": sd}[kind]
    np.savetxt(sys.stdout, out, fmt="%.4f")
