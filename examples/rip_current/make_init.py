#!/usr/bin/env python3
"""rip_current の入力と設定の生成(沿岸砂州の溝と、汀線が波状に出入りする海岸の湾入部に立つ離岸流)

    python3 make_init.py          全ケースの地形(data/)と設定(param_<ケース>.txt)を書く
    python3 make_init.py list     計算するケース名を表示する(Makefile が使う)

地形(西が沖、東が陸。南北の長さ 300 m = 離岸流の間隔。南北の辺は離岸流の間の鏡像対称の線):
  bar  一様勾配 1/50 の海浜に、汀線から 120 m 沖を頂とするガウス形の沿岸砂州(高さ 1.4 m、幅の
       パラメータ 20 m。頂の水深 1.0 m)。砂州の高さを南北の中央 y = 150 m の付近でガウス形に 0 へ
       下げて溝を切る(溝の幅のパラメータ 20 m。溝の中心の水深は 120 m 沖で 2.4 m)。
  cusp 砂州のない一様勾配 1/50 の海浜で、汀線と浅い等深線を s(y) = 25 cos(2πy/300) m だけ岸沖に
       ずらす(ずれは沖へ exp(−(x_s/200)²) で消える)。南北の辺が突出部(ホーン)、中央が湾入部。
  南北の辺は、流れは壁、波は反射の辺で表す。ケース bar_1w_wide は南北に 3 倍(900 m、溝 3 本)の領域で、
  中央の離岸流の両側の対称の線を流れの壁にしない計算(対称の線を流れの壁で表すことの影響を見る)。
値はこの例題で決めた理想化の値(特定の海岸の地形ではない。README)。設定は param.txt(ケース bar の
注釈つきの雛形)の行を差し替えて書く。
"""
import math
import os
import re
import sys

DX = 5.0                      # 格子間隔 (m)
LX_SEA = 800.0                # 汀線から沖の辺までの距離 (m)(噴流が 400〜500 m 沖まで届く)
LY = 300.0                    # 南北の長さ = 離岸流の間隔 (m)
SLOPE = 1.0 / 50.0            # 海浜の勾配
XB, SB, AB = 120.0, 20.0, 1.4   # 砂州: 頂の汀線からの距離・幅のパラメータ・高さ (m)
YC, SC = 150.0, 20.0          # 溝: 中心の y・幅のパラメータ (m)
AC, LD = 25.0, 200.0          # 波状の汀線: 出入りの振幅・沖への減衰の長さ (m)

# ケース: (地形, 格子間隔, param.txt から差し替える行)。bar は param.txt そのもの(ALL にだけ入れる)。
# 南北の長さが離岸流の間隔の何倍かは WIDTH に書く(書かなければ 1)
CASES = {
    "bar_1w": ("bar", DX, {"f_wf_current": "0"}),
    "bar_dx25": ("bar", 2.5, {}),
    "cusp": ("cusp", DX, {}),
    "cusp_1w": ("cusp", DX, {"f_wf_current": "0"}),
    "bar_1w_wide": ("bar", DX, {"f_wf_current": "0"}),
}
ALL = dict([("bar", ("bar", DX, {}))] + list(CASES.items()))
WIDTH = {"bar_1w_wide": 3}
NRIP_MAX = 3


def width(case):
    return WIDTH.get(case, 1)


def z_bar(xs, y):
    dy = min(abs(y - (YC + k * LY)) for k in range(NRIP_MAX))   # 近い溝の中心からの距離
    a = AB * (1.0 - math.exp(-(dy / SC) ** 2))
    return -xs * SLOPE + a * math.exp(-((xs - XB) / SB) ** 2)


def z_cusp(xs, y):
    g = math.exp(-(xs / LD) ** 2) if xs > 0 else 1.0
    return -SLOPE * (xs - AC * math.cos(2.0 * math.pi * y / LY) * g)


def dims(kind, dx, nrip=1):
    """格子の列数・行数と、列の中心の汀線からの沖向きの距離 x_s・行の中心の y(北の行から)。
    nrip は南北の長さが離岸流の間隔の何倍か。"""
    lx_land = 40.0 if kind == "bar" else 80.0       # 陸側の幅(波状の汀線は ±25 m 動く)
    nx = int(round((LX_SEA + lx_land) / dx)); ny = int(round(nrip * LY / dx))
    xs = [LX_SEA - (i + 0.5) * dx for i in range(nx)]
    ys = [nrip * LY - (j + 0.5) * dx for j in range(ny)]
    return nx, ny, xs, ys


def zname(kind, dx, nrip=1):
    return "z_%s_dx%s%s.txt" % (kind, ("%g" % dx).replace(".", ""), "_w%d" % nrip if nrip > 1 else "")


def write_z(kind, dx, path, nrip=1):
    nx, ny, xs, ys = dims(kind, dx, nrip)
    f = z_bar if kind == "bar" else z_cusp
    with open(path, "w") as fp:
        for y in ys:                                  # 北の行(j = 1)から
            fp.write(" ".join("%.4f" % f(x, y) for x in xs) + "\n")
    return nx, ny


def write_param(case, kind, dx, nx, ny, subst):
    sub = dict(subst)
    sub.update({"nx": str(nx), "ny": str(ny), "dx": "%.1f" % dx, "dy": "%.1f" % dx,
                "fn_z": "'%s'" % zname(kind, dx, width(case)),
                "dir_result": "'result_%s'" % case})
    if dx < DX:
        sub["dt"] = "%.3f" % (0.25 * dx / DX)          # 同じ CFL 数
    note = {}                                         # 注釈を差し替える行
    if width(case) > 1:
        note["ny"] = "! 南北 %g m(離岸流の間隔の %d 倍)" % (width(case) * LY, width(case))
    out = []
    for k, line in enumerate(open("param.txt")):
        m = re.match(r"^(\s*)(\w+)(\s*=\s*)([^!\n]*?)(\s*)(!.*)?$", line.rstrip("\n"))
        if m and m.group(2) in sub:
            val = sub[m.group(2)]
            com = note.get(m.group(2), m.group(6) or "")
            body = m.group(1) + m.group(2) + m.group(3) + val
            line = (body.ljust(max(len(body) + 1, len(m.group(1) + m.group(2) + m.group(3) + m.group(4) + m.group(5)))) + com).rstrip() + "\n"
        out.append(line)
    out[1] = "! examples/rip_current — ケース %s(param.txt から make_init.py が書いた。値の意味は param.txt の注釈)\n" % case
    open("param_%s.txt" % case, "w").writelines(out)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        print(" ".join(ALL))
        return
    os.makedirs("data", exist_ok=True)
    done = {}
    for kind, dx, nrip in (("bar", DX, 1), ("bar", 2.5, 1), ("cusp", DX, 1), ("bar", DX, 3)):
        path = os.path.join("data", zname(kind, dx, nrip))
        done[(kind, dx, nrip)] = write_z(kind, dx, path, nrip)
        print("wrote", path, "%d x %d" % done[(kind, dx, nrip)])
    for case, (kind, dx, subst) in CASES.items():
        nx, ny = done[(kind, dx, width(case))]
        write_param(case, kind, dx, nx, ny, subst)
        print("wrote param_%s.txt" % case)


if __name__ == "__main__":
    main()
