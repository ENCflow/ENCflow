#!/usr/bin/env python3
"""test/stageside の検定: 境界として与えたセルの列(水位規定セル・湧き出し・海のセル)を通る水と、側方 Neumann の辺
(Python 標準ライブラリのみ)。

  長さ 600 m・幅 40 m(120 × 8 セル)の水路を、南北は側方 Neumann にして、静水から 60 分計算する。
    s3・s4: 東端の 1 列が水位規定セル(+0.2 m)。西は長波放射
    q3・q4: 東端の 1 列が湧き出し(48 m3/s)。西は長波放射
    t3・t4: 東端の 1 列が海のセル(海域マスク fn_sw。潮位を 10 分で +0.2 m まで上げて一定)。西は長波放射
    r3・r4: 東端の 1 列が海のセル(潮位 0 m のまま)。西端の 1 列が湧き出し(48 m3/s)で、西は壁
  ほかに、4 辺とも側方 Neumann の領域で、起伏のある底の上の水の山が崩れるのを 180 秒計算する。
    mx4・my4: 40 × 30 セルの格子と、その行と列を入れ替えた 30 × 40 セルの格子
  s・q・t は東から西へ、r は西から東の海へ流れる。移流項の規則は、古い値の組み合わせ(3 の付く構成 = f_advection_donor 3・
  f_advection_bend 1・f_advection_lateral 1・f_dry_head_cap 3)と、4 つの値の組み合わせ(4 の付く構成 = 4・2・2・4)の
  2 通りで、合わせて 8 構成。mx4・my4 は 4 つの値だけ。

  判定(水路の 8 構成):
    (1) 最後まで計算する(発散して止まらない)
    (2) 定常: 40 分と 60 分の流速 u の差の最大が TOL_STEADY 未満。r3・r4 は、西の壁と東の一定の潮位がどちらも波を返し、
        湧き出しを立ち上げたときの揺れが残る(20 分で約 1/13 に減る)ので、TOL_STEADY_R 未満
    (3) 岸沿いに一様: 列 I_UNI 以降で、行の間の u・水深 h の差の最大と、|v| の最大が TOL_UNI 未満
        (西の辺のすぐ内側は、長波放射の辺と側方 Neumann の辺の角の影響で 1e-5 m/s の差があるので、外す)
  判定(規則の違う 2 構成の比較。s4 と s3、q4 と q3、t4 と t3、r4 と r3):
    (4) 4 つの値の構成の水深・流速が、古い値の構成と一致する(差の最大が TOL_SAME 未満)。4 つの値の規則は、
        境界として与えたセル(水位規定セル・湧き出しのセル・海のセル)から出る水に、静止からの加速を数えない(古い値と同じ。
        developer.md §113.9)。この水路のように、流れがゆるやかに変わるだけの所では、ほかの規則も古い値と
        同じ値になる
  判定(行と列を入れ替えた 2 構成の比較。mx4 と my4):
    (5) 30 秒ごとの 6 つの時刻の水深・流速が、行と列を入れ替えて一致する(差の最大が TOL_TURN 未満)
  記録(判定しない):
    s3・s4: 東端のすぐ内側の列のエネルギー水頭(水位 + 速度水頭)と、規定水位の差
    q3・q4: 湧き出しの列の水位と、隣の列の水位の差
    t3・t4: 海のすぐ内側の列のエネルギー水頭と、潮位の差
    r3・r4: 海のすぐ内側の列の水位(潮位は 0)と速度水頭
    mx4: 辺に接するセルの、辺を横切る流速の、辺に沿う方向の差(最大 − 最小。4 つの辺でいちばん小さいもの)

  与えたセルの印を、側方 Neumann の辺の外(鏡像)の位置で読まないと、与えたセルの列と側方 Neumann の辺の角で、
  枠の中の面と境界面の扱いが食い違い、s4 が 13 分で発散する(developer.md §113.9 (7))。湧き出しのセルに静止からの
  加速を数えると、q4 の湧き出しの列が、流出の速度水頭の分(0.015 m)だけ q3 より深くなる(同 (9))。側方 Neumann の辺の
  斜めの面が、相手の海のセルの水位を見ないと、海のとなりの流れが辺の所で乱れ(r3・r4 で岸沿いに 0.16 m/s)、t4 は 20 分の前に
  発散する(developer.md §231)。移流項が、側方 Neumann の辺の外の斜めの面を、向きによって違う面の値で読むと、mx4 と my4 が
  180 秒までに 1.2 mm・1.6 mm/s 食い違う(developer.md §232)。
  出力はバイナリ(単精度の .bil。水路は行 8 × 列 120)を読む。基準は、今の値に余裕を見た回帰の上限。
"""
import array
import os
import sys

NX, NY = 120, 8
G = 9.8
ETA = 0.2                # s3・s4 の規定水位、t3・t4 の潮位 (m)
Q = 48.0                 # q3・q4・r3・r4 の湧き出しの流量 (m3/s)
I_UNI = 6                # (3) を見る最初の列(1 始まり)
TOL_STEADY = 1.0e-5      # (2) m/s
TOL_STEADY_R = 1.0e-3    # (2) r3・r4 m/s
TOL_UNI = 1.0e-6         # (3) m/s・m
TOL_SAME = 1.0e-5        # (4) m・m/s
TOL_TURN = 1.0e-6        # (5) m・m/s
MX, MY = 40, 30          # mx4 の列数・行数(my4 は逆)
MTAGS = ("0001", "0002", "0003", "0004", "0005", "9998")      # mx4・my4 の出力(30 秒ごと。9998 = 180 秒)
CONFIGS = (("s3", "column of stage-prescribed cells; old values 3, 1, 1, 3"), ("s4", "column of stage-prescribed cells; four values 4, 2, 2, 4"),
           ("q3", "column of source cells; old values 3, 1, 1, 3"), ("q4", "column of source cells; four values 4, 2, 2, 4"),
           ("t3", "inflow from a column of sea cells; old values 3, 1, 1, 3"), ("t4", "inflow from a column of sea cells; four values 4, 2, 2, 4"),
           ("r3", "outflow into a column of sea cells; old values 3, 1, 1, 3"), ("r4", "outflow into a column of sea cells; four values 4, 2, 2, 4"))
PAIRS = (("s4", "s3"), ("q4", "q3"), ("t4", "t3"), ("r4", "r3"))


def read(d, name, tag, nx=NX, ny=NY):
    """result_<d>/<name><tag>.bil を [行][列] で返す。なければ None"""
    path = "result_%s/%s%s.bil" % (d, name, tag)
    if not os.path.exists(path) or os.path.getsize(path) != 4 * nx * ny:
        return None
    a = array.array("f")
    with open(path, "rb") as f:
        a.fromfile(f, nx * ny)
    return [list(a[j * nx:(j + 1) * nx]) for j in range(ny)]


def maxdiff(a, b, i0=0):
    return max(abs(p - q) for ra, rb in zip(a, b) for p, q in zip(ra[i0:], rb[i0:]))


def spread(a, i0):
    return max(max(a[j][i] for j in range(NY)) - min(a[j][i] for j in range(NY)) for i in range(i0, NX))


def bed(i):
    return -3.0 + 1.5 * (i + 0.5) / NX


def read_turned(tag):
    """水の山の 2 構成の (H, u, v)。my4 は、行と列を入れ替えて(u と v も)mx4 と同じ並びにする。ないなら None"""
    x = [read("mx4", q, tag, MX, MY) for q in "Huv"]
    y = [read("my4", q, tag, MY, MX) for q in "Hvu"]
    if None in x or None in y:
        return None
    return x, [[list(r) for r in zip(*a)] for a in y]


def edge_spread(u, v):
    """辺を横切る流速の、辺に沿う方向の差(最大 − 最小)。4 つの辺でいちばん小さいもの"""
    west, east = [r[0] for r in u], [r[-1] for r in u]
    return min(max(e) - min(e) for e in (west, east, v[0], v[-1]))


def main():
    ok = True

    def judge(text, good, cond):
        nonlocal ok
        print("  %s (%s) : %s" % (text, cond, "PASS" if good else "FAIL"))
        ok = ok and good

    print("=== stageside: water crossing a column of given cells (stage +%.1f m, source %.0f m3/s, sea +%.1f m and 0 m) and lateral Neumann sides ===" % (ETA, Q, ETA))
    res = {}
    for c, label in CONFIGS:
        print("--- %s (%s) ---" % (c, label))
        h = read(c, "H", "9998")
        u = read(c, "u", "9998")
        v = read(c, "v", "9998")
        u2 = read(c, "u", "0002")
        done = None not in (h, u, v, u2)
        judge("(1) computed to the end", done, "the 60-min output exists")
        if not done:
            continue
        res[c] = (h, u)
        st, tol = maxdiff(u, u2), TOL_STEADY_R if c.startswith("r") else TOL_STEADY
        judge("(2) steady: max velocity difference between 40 and 60 min %.1e m/s" % st, st < tol, "< %.0e" % tol)
        i0 = I_UNI - 1
        su, sh = spread(u, i0), spread(h, i0)
        vm = max(abs(v[j][i]) for j in range(NY) for i in range(i0, NX))
        judge("(3) uniform along the banks (columns %d-%d): max difference between rows u %.1e m/s, h %.1e m, max |v| %.1e m/s"
              % (I_UNI, NX, su, sh, vm), max(su, sh, vm) < TOL_UNI, "< %.0e" % TOL_UNI)
        j = NY // 2 - 1
        i = NX - 2                          # 東端のすぐ内側の列(1 始まりで 119)
        cols = (0, 59, NX - 2) if c[0] in "tr" else (0, 59, NX - 2, NX - 1)      # t・r の東端の列は海のセル(解かない)
        print("  velocity (m/s; columns %s): %s, depth (m; same columns): %s" % (", ".join("%d" % (k + 1) for k in cols),
              ", ".join("%.4f" % u[j][k] for k in cols), ", ".join("%.4f" % h[j][k] for k in cols)))
        if c[0] in "st":
            head = bed(i) + h[j][i] + u[j][i] ** 2 / (2 * G)
            print("  record: energy head of column 119 %.4f m (difference from the %s level %+.4f m: %+.4f m; velocity head %.4f m)"
                  % (head, "prescribed" if c.startswith("s") else "sea", ETA, head - ETA, u[j][i] ** 2 / (2 * G)))
        elif c.startswith("r"):
            print("  record: water level of column 119 %+.4f m (sea level 0 m; velocity head %.4f m)" % (bed(i) + h[j][i], u[j][i] ** 2 / (2 * G)))
        else:
            e119, e120 = bed(i) + h[j][i], bed(i + 1) + h[j][i + 1]
            print("  record: water level of the source column (column 120) %+.4f m, of the next column (column 119) %+.4f m (difference %+.4f m; "
                  "velocity head of column 119 %.4f m)" % (e120, e119, e120 - e119, u[j][i] ** 2 / (2 * G)))
    print("--- comparison of the two configurations with different rules ---")
    for a, b in PAIRS:
        if a in res and b in res:
            dh = maxdiff(res[a][0], res[b][0])
            du = maxdiff(res[a][1], res[b][1])
            judge("(4) max difference between %s and %s: depth %.1e m, velocity %.1e m/s" % (a, b, dh, du), max(dh, du) < TOL_SAME,
                  "< %.0e" % TOL_SAME)
        else:
            judge("(4) difference between %s and %s" % (a, b), False, "both configurations have the 60-min output")
    print("--- mx4, my4 (collapsing mound of water, all four sides lateral Neumann; my4 = rows and columns exchanged) ---")
    pairs = [read_turned(t) for t in MTAGS]
    if None in pairs:
        judge("(5) difference between mx4 and my4", False, "both configurations have the %d outputs" % len(MTAGS))
    else:
        dh = max(maxdiff(x[0], y[0]) for x, y in pairs)
        du = max(maxdiff(x[k], y[k]) for x, y in pairs for k in (1, 2))
        judge("(5) max difference between mx4 and my4 with rows and columns exchanged (%d times): depth %.1e m, velocity %.1e m/s"
              % (len(MTAGS), dh, du), max(dh, du) < TOL_TURN, "< %.0e" % TOL_TURN)
        s = [edge_spread(x[1], x[2]) for x, _ in pairs]
        print("  record: variation along each side of the velocity across it (mx4, smallest of the four sides): %.2f to %.2f m/s" % (min(s), max(s)))
    print("=== stageside checks %s ===" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
