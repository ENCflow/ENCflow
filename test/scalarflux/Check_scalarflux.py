#!/usr/bin/env python3
"""test/scalarflux の判定(スカラーを運ぶ流量の組み替え f_scalar_flux と、浮遊砂の横の混合 susp_disp_t。developer.md §255)。

  python3 Check_scalarflux.py        result_<構成>/・save_<構成>/ を判定する(構成は make_scalarflux.py の CASES)

判定:
  (1) 雲の広がり  1 次風上の雲が、流れの向きに U t だけ進み(TOL_X セル以内)、流れを横切る方向・流れの方向の分散の増分が
                  理論(spread)と TOL_V セル² 以内で一致。組み替えなしは ENC のエッジの配分、ありは組み替えた配分の理論
  (2) 雲の濃度    どの構成でも(MUSCL を含む)、0 以上 100 mg/L 以下で、物質の量が変わらない(TOL_M 倍以内)
  (3) MUSCL       組み替えありの横の広がりが、どの向きでも、組み替えなしの MUSCL と、組み替えありの 1 次風上の、
                  どちらよりも大きくない(TOL_V セル² の余裕)
  (4) 溝          組み替えありで、180〜360 s の河床の変化が、判定の区間のどのセルでも TOL_Z m 以下。組み替えなしでは、溝が
                  MIN_Z m 以上深くなる(この配置が、横の数値拡散に感じることの確認)
  (5) 横の混合    mix の余分な砂の横断分散の増え方から求めた混合の係数が、D_T = α_T h u* と TOL_D 倍以内で一致
  (6) 一様な濃度  pond・pond4 の濃度が、どの出力でも、水のあるすべてのセルで 100 mg/L から TOL_C mg/L 以内。水が動いて
                  いること(終わりの水位の変化が MIN_H m 以上)も確かめる
  (7) 川より高い岸  stream の、川の水面より高い岸のどのセルでも、濃度が TOL_B mg/L 以下。川の水面が岸より MIN_B m 以上低く、
                  岸の水が川を越えて対岸へ渡っていることと、水の計算が組み替えの有無によらない(streamoff と保存した水の
                  状態がバイト一致)ことも確かめる
  (8) 入れ子の格子  nest の子の、帯の内側(外周の NB セルを除く)の水深と濃度が、親の同じ場所とビット一致
終了コード: 0 = すべて合格、1 = 不合格がある
"""
import array
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_scalarflux as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PD = 2.0 / (2.0 + math.sqrt(2.0))                # ENC の、辺のうち斜めのエッジへ配る割合(p_diagratio の既定)
TOL_X, TOL_V, TOL_M = 1.0e-6, 1.0e-5, 1.0e-6
TOL_Z, MIN_Z = 1.0e-4, 0.05
TOL_D = 1.0e-3
TOL_C, MIN_H = 1.0e-4, 0.1
TOL_B, MIN_B, NFAR = 1.0e-6, 0.2, 20              # 岸の濃度の許容 (mg/L)、川の水面と岸の高低差の下限 (m)、対岸の水のあるセルの数の下限
NB = 4                                           # 子の、親の値を入れる帯の幅(f_scalar_flux = 1 と既定の移流のとき。セル)
WIN0 = (120, 124)                                # trench0 の判定の区間(列)
WIN45 = (170, 176)                               # trench45 の判定の区間(i + j)
WINM = (30, 50)                                  # mix の判定の区間(列)

NFAIL = 0


def judge(ok, text):
    global NFAIL
    NFAIL += not ok
    print(("  ok   " if ok else "  FAIL ") + text)


def bil(case, name, k, nx):
    """result_<case>/<name><k>.bil の行の並び(行 1 = 北端)"""
    a = array.array("f")
    with open(os.path.join(HERE, "result_%s" % case, "%s%04d.bil" % (name, k)), "rb") as f:
        a.frombytes(f.read())
    return [a[i:i + nx].tolist() for i in range(0, len(a), nx)]


def state(case, nx, fname="state.dat", narr=6):
    """save_<case>/<fname> の初めの narr 個の配列の、行の並び(倍精度。ゼロ抑制 RLE。developer.md §7)。state.dat は
    h, z, hrs, hg, sd, hs の順、wq.dat の 1 つ目は柱状量(濃度 × 水深)"""
    def rec(f):
        n = struct.unpack("<i", f.read(4))[0]
        p = f.read(n)
        assert struct.unpack("<i", f.read(4))[0] == n, "record marker mismatch"
        return p
    out = []
    with open(os.path.join(HERE, "save_%s" % case, fname), "rb") as f:
        for _ in range(narr):
            n, nrun = struct.unpack("<2q", rec(f))
            runs = struct.unpack("<%dq" % (2 * nrun), rec(f))
            p = rec(f)
            packed = struct.unpack("<%dd" % (len(p) // 8), p)
            a, i, k = [0.0] * n, 0, 0
            for r in range(nrun):
                i += runs[2 * r]
                lit = runs[2 * r + 1]
                a[i:i + lit] = packed[k:k + lit]
                i, k = i + lit, k + lit
            out.append([a[m:m + nx] for m in range(0, n, nx)])
    return out


# ---------------------------------------------------------------- 雲
def links(flux, deg, dx, dy):
    """一様な流れの向き deg の、リンクの向き (Δx, Δy) と、1 秒あたりに運ぶ水の割合(セルの水量に対する)の組。
    組み替えなし(0)は ENC の辺の配分(正方形のセル)、あり(1)は、向きの近い軸と斜めの 2 本だけの配分"""
    u, v = M.CU * math.cos(math.radians(deg)), M.CU * math.sin(math.radians(deg))
    sx, sy = math.copysign(1.0, u), math.copysign(1.0, v)
    a, b = abs(u) / dx, abs(v) / dy
    if flux == 0:
        assert dx == dy
        r = [(sx, 0, (1 - PD) * a), (0, sy, (1 - PD) * b), (sx, sy, PD * (a + b) / 2)]
        r.append((sx, -sy, PD * (a - b) / 2) if a >= b else (-sx, sy, PD * (b - a) / 2))
    else:
        r = [(sx, sy, min(a, b)), (sx, 0, a - b) if a >= b else (0, sy, b - a)]
    return [(p * dx, q * dy, w) for p, q, w in r]


def spread(flux, deg, dx, dy):
    """1 次風上の数値拡散の係数の理論 (横断, 流れの方向) (m2/s): D = ½ Σ (割合)(リンクの向きの成分)²。流れの方向は、
    陽的な時間積分の分 ½ U² Δt を引く"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    lk = links(flux, deg, dx, dy)
    return (sum(w * (-p * s + q * c) ** 2 for p, q, w in lk) / 2,
            sum(w * (p * c + q * s) ** 2 for p, q, w in lk) / 2 - M.CU ** 2 * M.CDT / 2)


def moments(case, k):
    """雲の、量・重心(流れの方向と横断)・2 次の中心モーメント(横断, 流れの方向)(m, m2)、濃度の最小と最大"""
    _f, _s, deg, dx, dy = M.CLOUD[case]
    c = bil(case, "C", k, M.CN)
    co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    p = [((i + 0.5 - M.CN / 2) * dx, (j + 0.5 - M.CN / 2) * dy, v) for j, r in enumerate(c) for i, v in enumerate(r) if v]
    m0 = math.fsum(v for _x, _y, v in p)
    ml = math.fsum(v * (x * co + y * si) for x, y, v in p) / m0
    mt = math.fsum(v * (y * co - x * si) for x, y, v in p) / m0
    return (m0, ml, mt, math.fsum(v * (y * co - x * si - mt) ** 2 for x, y, v in p) / m0,
            math.fsum(v * (x * co + y * si - ml) ** 2 for x, y, v in p) / m0, min(map(min, c)), max(map(max, c)))


def growth(case):
    """雲の (横断, 流れの方向) の分散の増分を、数値拡散の係数にしたもの (m2/s)"""
    a, b = moments(case, 0), moments(case, LAST)
    return (b[3] - a[3]) / (2 * M.CTT), (b[4] - a[4]) / (2 * M.CTT)


LAST = 1                                         # 終わりの出力の番号(cloud)


def check_cloud():
    print("== clouds in uniform flow")
    area = lambda case: M.CLOUD[case][3] * M.CLOUD[case][4]      # noqa: E731
    for flux, name in ((0, "option off"), (1, "option on")):
        wx = wv = 0.0
        for case, (f, s, deg, dx, dy) in M.CLOUD.items():
            if f != flux or s != 1:
                continue
            a, b = moments(case, 0), moments(case, LAST)
            ex = max(abs(b[1] - a[1] - M.CU * M.CTT), abs(b[2] - a[2])) / min(dx, dy)
            th, got = spread(f, deg, dx, dy), growth(case)
            ev = max(abs(g - t) for g, t in zip(got, th)) * 2 * M.CTT / area(case)
            wx, wv = max(wx, ex), max(wv, ev)
            print("  %-9s %5.1f deg, dy = %2g m: D across %.4f (theory %.4f), along %.4f (theory %.4f) m2/s"
                  % (case, deg, dy, got[0], th[0], got[1], th[1]))
        judge(wx <= TOL_X and wv <= TOL_V,
              "(1) first-order upwind, %s: displacement within %.1e cells of U t (limit %.0e), variance within %.1e cells^2 "
              "of theory (limit %.0e)" % (name, wx, TOL_X, wv, TOL_V))
    lo = min(moments(c, LAST)[5] for c in M.CLOUD)
    hi = max(moments(c, LAST)[6] for c in M.CLOUD)
    dm = max(abs(moments(c, LAST)[0] / moments(c, 0)[0] - 1) for c in M.CLOUD)
    judge(lo >= 0.0 and hi <= 100.0 and dm <= TOL_M,
          "(2) %d clouds: concentration between %.1e and %.2f mg/L (must stay within 0-100), mass changed by %.1e (limit %.0e)"
          % (len(M.CLOUD), lo, hi, dm, TOL_M))
    worst = -1.0e9
    for deg in M.CDEG:
        off3, on1, on3 = (growth("c%s_%03d" % (t, int(deg))) for t in ("03", "11", "13"))
        worst = max(worst, (on3[0] - min(off3[0], on1[0])) * 2 * M.CTT / 100.0)
        print("  MUSCL     %5.1f deg: D across %.4f m2/s with the option, %.4f without; along %.3f with, %.3f without; "
              "peak %.1f with, %.1f without" % (deg, on3[0], off3[0], on3[1], off3[1], moments("c13_%03d" % int(deg), LAST)[6],
                                                moments("c03_%03d" % int(deg), LAST)[6]))
    judge(worst <= TOL_V, "(3) MUSCL with the option spreads across the flow no more than MUSCL without it and first-order "
                          "upwind with it (largest excess %.1e cells^2, limit %.0e)" % (worst, TOL_V))


# ---------------------------------------------------------------- 溝
def trench(case):
    """溝の構成の、判定の区間のセルの、溝から数えた列の番号 → 180〜360 s の河床の変化 (m) の並び"""
    nx = M.TN45 if case.startswith("trench45") else M.TNX
    z1, z2 = bil(case, "Z", 1, nx), bil(case, "Z", 2, nx)
    dz = {}
    for j in range(1, len(z1) + 1):
        for i in range(1, nx + 1):
            if case.startswith("trench45"):
                line, use = i - j, abs(i - j) <= M.TW45 and WIN45[0] <= i + j <= WIN45[1]
            else:
                line, use = j - M.TROW, WIN0[0] <= i <= WIN0[1]
            if use:
                dz.setdefault(line, []).append(z2[j - 1][i - 1] - z1[j - 1][i - 1])
    return dz


def profile(case):
    """流れを横切る方向の列ごとの、河床の変化の平均 {溝から数えた列の番号: m}"""
    return {k: math.fsum(v) / len(v) for k, v in sorted(trench(case).items())}


def check_trench():
    print("== trench along the flow")
    for base, name in (("trench0", "grid axis"), ("trench45", "45 degrees")):
        w = max(abs(v) for r in trench(base).values() for v in r)
        judge(w <= TOL_Z, "(4) %s, option on: the bed changes by at most %.1e m from 180 to 360 s (limit %.0e)" % (name, w, TOL_Z))
        p = profile(base + "off")
        judge(-p[0] >= MIN_Z, "(4) %s, option off: the trench deepens by %.3f m, the neighbouring rows rise by %.3f m "
              "(the test needs at least %.2f m of deepening)" % (name, -p[0], p[1], MIN_Z))


# ---------------------------------------------------------------- 横の混合
def plume(case):
    """余分な砂(中央の行の流入の濃度だけが違う 2 つの計算の差)の、列ごとの横断分散 (m2)・量と、水深"""
    h, hs, hs1 = state(case, M.MNX)[0], state(case, M.MNX)[5], state(case + "1", M.MNX)[5]
    var, mass = [], []
    for i in range(M.MNX):
        p = [((j + 0.5) * M.TDX, (hs[j][i] - hs1[j][i]) / h[j][i]) for j in range(M.MNY)]
        m0 = math.fsum(e for _y, e in p)
        ym = math.fsum(y * e for y, e in p) / m0
        var.append(math.fsum((y - ym) ** 2 * e for y, e in p) / m0)
        mass.append(m0)
    return var, mass, h


def mixing(case):
    """横断分散の増え方から求めた混合の係数 (m2/s) と、理論の D_T。沈む割合 k の砂を 1 次風上で運ぶ定常の濃度では、
    分散が 1 セルあたり 2 D_T Δx/(U + k Δx) ずつ増える"""
    var, _m0, h = plume(case)
    v = bil(case, "V", 9998, M.MNX)
    i1, i2 = WINM
    mean = lambda a: math.fsum(x for r in a for x in r[i1 - 1:i2]) / (len(a) * (i2 - i1 + 1))      # noqa: E731
    u, hh = mean(v), mean(h)
    us = math.sqrt(M.G) * M.TN * u / hh ** (1.0 / 6.0)
    k = M.MWF / hh
    slope = (var[i2 - 1] - var[i1 - 1]) / (i2 - i1)
    return slope * (u + k * M.TDX) / (2 * M.TDX), M.MAT * hh * us, u, us


def check_mix():
    print("== lateral mixing of suspended sand")
    d, th, u, us = mixing("mix")
    judge(abs(d / th - 1) <= TOL_D, "(5) option on: D across the flow %.5f m2/s, theory alpha_T h u* = %.5f (ratio %.5f, limit 1 +- "
          "%.0e; U = %.3f m/s, u* = %.4f m/s)" % (d, th, d / th, TOL_D, u, us))
    d0 = mixing("mixoff")[0]
    print("       option off: %.3f m2/s, %.0f times the natural mixing (numerical: p_d/2 U dy = %.3f)" % (d0, d0 / th, PD / 2 * u * M.TDX))


# ---------------------------------------------------------------- 一様な濃度の池
def check_pond():
    print("== uniform concentration in a complex flow")
    for case in ("pond", "pond4"):
        w = wet = 0
        for k in (1, 2, 9998):
            c = [v for rc, rh in zip(bil(case, "C", k, M.PNX), bil(case, "H", k, M.PNX)) for v, h in zip(rc, rh) if v > -1.0e30 and v != 0.0 and h > 0.0]
            w, wet = max(w, max(abs(v - M.PC) for v in c)), len(c)
        dh = max(abs(a - b) for ra, rb in zip(bil(case, "H", 9998, M.PNX), bil(case, "H", 0, M.PNX)) for a, b in zip(ra, rb))
        judge(w <= TOL_C and dh >= MIN_H, "(6) %-5s: the concentration stays within %.1e mg/L of %g (limit %.0e) in %d wet cells; the "
              "water moved (depth changed by up to %.2f m)" % (case, w, M.PC, TOL_C, wet, dh))


# ---------------------------------------------------------------- 川より高い岸
def stream(case):
    """川の、水面と両隣の岸の高低差の最小 (m)、川の濃度の最小と最大、岸の濃度の最大 (mg/L)、対岸(北東)の水のあるセルの数"""
    n = M.SN
    h, z = state(case, n)[:2]
    q = state(case, n, "wq.dat", 1)[0]
    conc = lambda j, i: q[j][i] / h[j][i]                     # noqa: E731
    gap = min(z[j][i] - z[k][k] - h[k][k] for k in range(n) for j, i in ((k, k + 1), (k + 1, k)) if k + 1 < n)
    river = [conc(k, k) for k in range(n)]
    bank = [(j, i) for j in range(n) for i in range(n) if i != j and h[j][i] > 0.0]
    return gap, min(river), max(river), max(conc(j, i) for j, i in bank), sum(i > j and h[j][i] > 1.0e-3 for j, i in bank)


def check_stream():
    print("== a stream below its banks")
    for case, name in (("stream", "option on"), ("streamoff", "option off")):
        gap, lo, hi, bank, far = stream(case)
        judge(bank <= TOL_B and gap >= MIN_B and far >= NFAR,
              "(7) %-10s: at most %.1e mg/L on the banks (limit %.0e), %.1f-%.1f mg/L in the stream; its surface is %.2f m below the "
              "banks, and the water of the bank has crossed it (%d wet cells on the far bank)" % (name, bank, TOL_B, lo, hi, gap, far))
    same = []
    for name in ("state.dat", "swflow_enc.dat"):
        a, b = (open(os.path.join(HERE, "save_%s" % c, name), "rb").read() for c in ("stream", "streamoff"))
        same.append(a == b)
    judge(all(same), "(7) the saved state of the water (state.dat, swflow_enc.dat) is identical with and without the option")


# ---------------------------------------------------------------- 入れ子の格子
def check_nest():
    print("== nested grid of the same grid spacing")
    pick = lambda a: [r[M.NI - 1:M.NI - 1 + M.NNX] for r in a[M.NJ - 1:M.NJ - 1 + M.NNY]]      # noqa: E731
    worst, wet = [], 0
    for fname in ("state.dat", "wq.dat"):
        p, c = pick(state("nest", M.PNX, fname, 1)[0]), state(os.path.join("nest", "child"), M.NNX, fname, 1)[0]
        cells = [(j, i) for j in range(NB, M.NNY - NB) for i in range(NB, M.NNX - NB)]
        worst.append(max(abs(c[j][i] - p[j][i]) for j, i in cells))
        wet = sum(c[j][i] > 0.0 for j, i in cells)
    judge(max(worst) == 0.0 and wet >= 100, "(8) inside the band the child equals the parent (largest difference: depth %.1e m, "
          "concentration times depth %.1e; %d wet cells)" % (worst[0], worst[1], wet))


if __name__ == "__main__":
    check_cloud()
    check_trench()
    check_mix()
    check_pond()
    check_stream()
    check_nest()
    print("=== Check_scalarflux.py: %s ===" % ("PASS" if NFAIL == 0 else "FAIL (%d)" % NFAIL))
    sys.exit(1 if NFAIL else 0)
