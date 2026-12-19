#!/usr/bin/env python3
"""rip_current_lab の入力と設定の生成(Haller・Dalrymple・Svendsen (2002) の、溝のある沿岸砂州の水槽実験)

    python3 make_init.py          地形(data/z_lab.txt)と、全ケースの設定(param_<ケース>.txt)を書く
    python3 make_init.py list     計算するケース名を表示する(Makefile が使う)

水槽(Center for Applied Coastal Research, University of Delaware。長さ 17.2 m・幅 18.2 m)の半分を計算する。
座標は論文と同じで、x は造波板から岸への距離、y は側壁からの距離。格子の東を +x、北を +y にとる。
  計算領域   x = 3.0〜16.5 m(西の辺は 1:5 の法先の上。東は陸)、y = 9.1〜18.2 m(南の辺が中央のバーの中心線、
             北の辺が側壁)。中央のバーの中心線は 2 つの離岸流の間の対称の線なので、流れは壁、波は反射の辺で
             表す(README)。感度のケース C_1w_full は水槽の全幅 y = 0〜18.2 m(2 本の溝)を計算し、対称の線を
             流れの壁で表すことの影響を見る
  海浜       勾配 1/26.8 の平面(論文の付録 B の汀線付近の局所勾配)。z = 0 を x = 14.3 m に置く
  バー       沖側の端 x = 11.1 m、頂部 x = 12.0 m、岸側の端 x = 12.3 m、平面からの高さ 6 cm(論文の 2.1 節・図 1)。
             断面は sin² で上がり cos² で下がる形(論文の図 1 に近い、この例題の形)
  溝         幅 1.82 m、中心 y = 13.65 m(全幅では、中央のバーの中心線について折り返した y = 4.55 m にも)。
             バーの端は平面図で半径 0.6 m の半円に丸め(論文はセメントで丸めた)、さらに幅 0.2 m でならす
             (丸めの形はこの例題で決めた)
試験(論文の表 1。斜め入射の試験 F は計算しない):
  静水位 e0 は、バーの頂部の水深 h_c(表 1)から決める。沖の辺の波高は、x = 10.92 m で測った H_bar を線形の
  浅水係数で x = 3.05 m(西の辺のセル)へ戻した値。表 1 の H0(線形理論で求めた沖波の相当波高)は、線形の
  浅水変形で x = 10.92 m へ進めると H_bar より試験 B で 9 %、D で 4 % 大きく、計測した H_bar を優先する(README)。
設定は param.txt(試験 B・双方向の結合の注釈つきの雛形)の行を差し替えて書く。
"""
import math
import os
import re
import sys

DX = 0.1
X0, X1 = 3.0, 16.5            # 格子の西の端と東の端 (m)
Y0, Y1 = 9.1, 18.2            # 格子の南の端(中央のバーの中心線)と北の端(側壁) (m)
Y0_FULL = 0.0                 # 全幅のケースの格子の南の端(もう一方の側壁) (m)
SLOPE, XSWL0 = 1.0 / 26.8, 14.3
XB0, XBC, XB1, HB = 11.1, 12.0, 12.3, 0.06
YC, HALFGAP, RR, WT = 13.65, 0.91, 0.6, 0.2
X_HBAR = 10.92                # H_bar を測った位置 (m)

# 論文の表 1: H_bar (cm)、周期 T (s)、バーの頂部の水深 h_c (cm)、静水の汀線 x_swl (cm)、離岸流の速さ U_r (cm/s)
TESTS = {"B": (4.41, 1.0, 4.73, 1490.0, 14.2),
         "C": (4.94, 1.0, 2.67, 1430.0, 18.82),
         "D": (7.56, 1.0, 2.67, 1430.0, 30.33),
         "E": (4.17, 0.8, 2.67, 1430.0, 14.33),
         "G": (6.79, 1.0, 6.72, 1540.0, 15.91)}
TT_1W, TT_2W = 400, 1800      # 計算時間 (s): 片方向の結合は 200 s で定常、双方向は 300〜1800 s を平均する


def bar(x, y):
    if x <= XB0 or x >= XB1:
        return 0.0
    if x <= XBC:
        p = math.sin(0.5 * math.pi * (x - XB0) / (XBC - XB0)) ** 2
    else:
        p = math.cos(0.5 * math.pi * (x - XBC) / (XB1 - XBC)) ** 2
    xm = 0.5 * (XB0 + XB1)
    s = min(1.0, abs(x - xm) / RR)
    rec = RR * (1.0 - math.sqrt(1.0 - s * s))          # 平面図の半円の丸め
    d = min(abs(y - YC), abs(y - (2.0 * Y0 - YC))) - HALFGAP - rec   # 近い方の溝の縁からバーの中への距離
    if d <= -0.5 * WT:
        q = 0.0
    elif d >= 0.5 * WT:
        q = 1.0
    else:
        q = math.sin(0.5 * math.pi * (d + 0.5 * WT) / WT) ** 2
    return HB * p * q


def z(x, y):
    return (x - XSWL0) * SLOPE + bar(x, y)


def dims(dx=DX, y0=Y0):
    """格子の列数・行数と、列の中心の x・行の中心の y(北の行から)。y0 は格子の南の端。"""
    nx = int(round((X1 - X0) / dx)); ny = int(round((Y1 - y0) / dx))
    return nx, ny, [X0 + (i + 0.5) * dx for i in range(nx)], [Y1 - (j + 0.5) * dx for j in range(ny)]


def kh_of(h, T):
    w = 2.0 * math.pi / T
    k = w * w / 9.81
    for _ in range(200):
        k = w * w / (9.81 * math.tanh(k * h))
    return k * h


def shoaling(h, T):
    kh = kh_of(h, T)
    n = 0.5 * (1.0 + 2.0 * kh / math.sinh(2.0 * kh))
    return 1.0 / math.sqrt(2.0 * n * math.tanh(kh))


def test_values(test, dx=DX):
    """静水位 e0 (m) と、西の辺の波高 (m)・周期 (s)。"""
    hbar, T, hc, _, _ = TESTS[test]
    e0 = hc / 100.0 + z(XBC, Y0)                          # バーの頂部(y = 9.1 m の上)の水深が h_c
    h_bc = e0 - z(X0 + 0.5 * dx, Y0)
    h_bar = e0 - z(X_HBAR, Y0)
    return e0, hbar / 100.0 * shoaling(h_bc, T) / shoaling(h_bar, T), T


# ケース: (試験, 結合 1 = 双方向・0 = 片方向, param.txt から差し替える行, 格子間隔)。B は param.txt そのもの。
# 格子の南の端が Y0 と違うケースは YLO に書く
CASES = {}
for _t in "BCDEG":
    CASES[_t] = (_t, 1, {}, DX)
    CASES[_t + "_1w"] = (_t, 0, {}, DX)
# 感度(試験 C・片方向の結合): 砕波指標 γ、砕波による水平混合なし、粗度(摩擦係数の推定の下限の側)、格子 5 cm
CASES["C_1w_gamma06"] = ("C", 0, {"wf_gamma": "0.6"}, DX)
CASES["C_1w_mix0"] = ("C", 0, {"wf_break_visc": "0.0"}, DX)
CASES["C_1w_n014"] = ("C", 0, {"rn0": "0.014"}, DX)
CASES["C_1w_dx05"] = ("C", 0, {}, 0.05)
# 水槽の全幅(2 本の溝。南の辺も側壁)。中央のバーの中心線を流れの壁で表すことの影響
CASES["C_1w_full"] = ("C", 0, {}, DX)
YLO = {"C_1w_full": Y0_FULL}


def ylo(case):
    return YLO.get(case, Y0)


def zname(dx, y0=Y0):
    name = "z_lab" if dx == DX else "z_lab_dx%dcm" % round(dx * 100)
    return name + ("_full" if y0 != Y0 else "") + ".txt"


def write_z(path, dx=DX, y0=Y0):
    nx, ny, xs, ys = dims(dx, y0)
    with open(path, "w") as fp:
        for y in ys:                                      # 北の行(j = 1)から
            fp.write(" ".join("%.5f" % z(x, y) for x in xs) + "\n")
    return nx, ny


def write_param(case):
    test, coupling, subst, dx = CASES[case]
    e0, hbc, T = test_values(test, dx)
    sub = {"e0": "%.4f" % e0, "wf_hm0": "%.5f" % hbc, "wf_trep": "%.1f" % T, "f_wf_current": str(coupling),
           "tt": str(TT_2W if coupling else TT_1W), "dir_result": "'result_%s'" % case}
    if dx != DX:
        sub.update({"dx": "%g" % dx, "dy": "%g" % dx, "dt": "%g" % (0.025 * dx / DX)})
    if dx != DX or ylo(case) != Y0:
        nx, ny, _, _ = dims(dx, ylo(case))
        sub.update({"nx": str(nx), "ny": str(ny), "fn_z": "'%s'" % zname(dx, ylo(case))})
    sub.update(subst)
    note = {}                                             # 注釈を差し替える行
    if ylo(case) != Y0:
        note["ny"] = "! y = %g〜%g m(水槽の全幅)" % (ylo(case), Y1)
    out = []
    for line in open("param.txt"):
        m = re.match(r"^(\s*)(\w+)(\s*=\s*)([^!\n]*?)(\s*)(!.*)?$", line.rstrip("\n"))
        if m and m.group(2) in sub:
            body = m.group(1) + m.group(2) + m.group(3) + sub[m.group(2)]
            width = len(m.group(1) + m.group(2) + m.group(3) + m.group(4) + m.group(5))
            line = (body.ljust(max(len(body) + 1, width)) + note.get(m.group(2), m.group(6) or "")).rstrip() + "\n"
        out.append(line)
    out[1] = "! examples/rip_current_lab — ケース %s(param.txt から make_init.py が書いた。値の意味は param.txt の注釈)\n" % case
    open("param_%s.txt" % case, "w").writelines(out)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "list":
        print(" ".join(CASES))
        return
    os.makedirs("data", exist_ok=True)
    for dx, y0 in sorted(set((c[3], ylo(k)) for k, c in CASES.items()), reverse=True):
        nx, ny = write_z(os.path.join("data", zname(dx, y0)), dx, y0)
        print("wrote data/%s %d x %d" % (zname(dx, y0), nx, ny))
    for case in CASES:
        if case == "B":
            continue
        write_param(case)
        e0, hbc, T = test_values(CASES[case][0], CASES[case][3])
        print("wrote param_%s.txt (e0 = %.4f m, H = %.4f m, T = %.1f s)" % (case, e0, hbc, T))


if __name__ == "__main__":
    main()
