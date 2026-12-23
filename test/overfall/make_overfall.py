#!/usr/bin/env python3
"""test/overfall の入力を作る(Run.sh が呼ぶ。Python の標準ライブラリだけ)。

  python3 make_overfall.py    data_steps/・data_oblique/・data_rough/・data_fine/・data_valley/ に地形・初期水深・
                              マスク・境界のセルの一覧を書き、param_*.txt の格子がこの幾何と合っているか確かめる
                              (違えば終了コード 1)

格子の段(隣り合うセルの落差)を越える・落ちる流れの検定(&list_enc の f_overfall)。5 つの幾何:
  steps    南北に延びる 1 セル幅の水路を、マスク(領域外 = 壁)の列を挟んで並べたもの。格子 10 m。1 列ごとに条件が
           違う(CHANNELS)。流量を与え、上流の池 → 水平な天端(1 か 3 セル)→ 落差 → 勾配 0.1 の水路 → 常に空の
           セル、と流す水路(free)のほか、下流の池の水位を与える水路(sub)、静水の水路(rest)、一様な急斜面
           (slope)がある
  oblique  厚さ 1 セルの堤防(辺でつながる)が格子の軸と 0°・26.6°・45° をなす 3 つの領域。格子 10 m。池の水位を
           保ち、乾いた深い盆地へ溢れる量を測る
  rough    凹凸(セルごとの一様乱数)のある緩い斜面。格子 10 m
  fine     rough と同じ地形(段々のまま)を、1 セル 3 × 3 に割った格子
  valley   谷底が 1 セルの、まっすぐで急な V 字の谷。格子 10 m。谷底から側壁へ斜めに登る水があるが、天端も段の縁も
           ない。谷の軸が格子の軸に沿う 3 つと、対角に沿う 1 つ
行の番号 j は北端が 1(入力のファイルの先頭行)。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

G = 9.8                       # 重力加速度(既定の gg)
QC = math.sqrt(8.0 / 27.0 * G)    # 全水頭 E の限界流の単位幅流量 q_c = QC E^(3/2)
DX = 10.0                     # 格子 (m。steps・oblique・rough)
ZC = 1000.0                   # 天端の標高 (m)
EMPTY = -9000.0               # 常に空にするセルの水位 (m)

# ---- steps: 1 列 = 1 本の水路 ----
NPOOL = 8                     # 上流の池のセル数
NROW = 20                     # 行の数(= 水路の長さ)
S_CHUTE = 0.1                 # 落差の先の水路の勾配
N_CREST, N_SLOPE = 0.005, 0.05        # 粗度(天端・池の水路、急斜面)
HCS = (0.2, 1.0, 4.0)         # 限界水深 h_c (m)。流量は q = √(g h_c³)
DROPS = (0.3, 1.0, 3.0, 10.0, 30.0)   # 落差 D/Δx(壁の高さ P/Δx = 0.5)
WALLS = (2.0, 4.0, 10.0, 30.0)        # 天端の手前の壁の高さ P/Δx(落差 D/Δx = 1)
SUBS = (0.5, 0.8, 1.0, 1.2, 1.6)      # 下流の池の水位(天端から) ÷ 1.5 h_c
SLOPES = (0.3, 1.0, 3.0)              # 一様な急斜面の勾配
DEPTHS = (0.2, 3.0)                   # その等流水深(鉛直。m)


def channels():
    """水路の条件の一覧。順番が列の順番になる。"""
    c = []
    for n in (1, 3):
        for hc in HCS:
            c += [dict(kind="free", n=n, p=0.5, d=d, hc=hc, dir=1) for d in DROPS]
            c += [dict(kind="free", n=n, p=p, d=1.0, hc=hc, dir=1) for p in WALLS]
    # 向きを逆にした水路(結果が鏡像になることを確かめる)
    for n in (1, 3):
        c += [dict(kind="free", n=n, p=p, d=d, hc=1.0, dir=-1) for p, d in ((0.5, 1.0), (0.5, 30.0), (10.0, 1.0))]
    for n in (1, 3):
        c += [dict(kind="sub", n=n, p=0.5, d=0.5, hc=1.0, r=r, dir=1) for r in SUBS]
    # 静水: 天端が水に浸かる、天端が水面より 1 m 高く両側の水位が同じ・違う
    c += [dict(kind="rest", n=1, p=0.5, d=3.0, up=1.5, dn=1.5, dir=1),
          dict(kind="rest", n=1, p=0.5, d=3.0, up=-1.0, dn=-1.0, dir=1),
          dict(kind="rest", n=3, p=4.0, d=3.0, up=-0.5, dn=-20.0, dir=1)]
    for s in SLOPES:
        c += [dict(kind="slope", s=s, h=h, n=0, dir=1) for h in DEPTHS]
    return c


CHANNELS = channels()
NX_ST = 2 * len(CHANNELS) - 1


def column(c):
    """水路に沿う地盤・初期水深の一覧、粗度、単位幅流量、下流端の水位(None は与えない)。"""
    if c["kind"] == "slope":
        z = [ZC - c["s"] * DX * a for a in range(NROW)]
        return z, [c["h"]] * NROW, N_SLOPE, normal_q(c["h"], c["s"], N_SLOPE), EMPTY
    zp, n = ZC - c["p"] * DX, c["n"]
    nd = NROW - NPOOL - n
    if c["kind"] == "rest":
        zd = ZC - c["d"] * DX
        z = [zp] * NPOOL + [ZC] * n + [zd] * nd
        eta = [ZC + c["up"]] * (NPOOL + n) + [ZC + c["dn"]] * nd
        return z, [max(e - zz, 0.0) for e, zz in zip(eta, z)], N_CREST, 0.0, None
    q, h1 = math.sqrt(G * c["hc"] ** 3), 1.5 * c["hc"]
    if c["kind"] == "free":
        z = [zp] * NPOOL + [ZC] * n + [ZC - c["d"] * DX - S_CHUTE * DX * a for a in range(nd)]
        return z, [ZC + h1 - zp] * NPOOL + [c["hc"]] * n + [0.0] * nd, N_CREST, q, EMPTY
    zd, h2 = ZC - c["d"] * DX, c["r"] * h1
    z = [zp] * NPOOL + [ZC] * n + [zd] * nd
    return z, [ZC + max(h1, h2) - zp] * NPOOL + [h2] * n + [ZC + h2 - zd] * nd, N_CREST, q, ZC + h2


def normal_q(h, s, n):
    """斜面に沿うマニングの式(既定の f_gravity_correction = 2)の等流の、水平の単位幅流量。h は鉛直の水深。"""
    c = 1.0 / math.sqrt(1.0 + s * s)
    return (h * c) ** (5.0 / 3.0) * math.sqrt(s * c) / n


# ---- oblique: 堤防の向き ----
ANGLES = (0.0, math.degrees(math.atan(0.5)), 45.0)   # 堤防の法線が東となす角 (度)
N_OB = 32                     # 1 つの領域の一辺のセル数
P_OB, D_OB, H1_OB = 5.0, 10.0, 1.0    # 壁の高さ・落差・池の水位(天端から)(m)
NX_OB = len(ANGLES) * N_OB + len(ANGLES) - 1


def oblique_cell(m, i, j):
    """領域 m のセル (i, j)(0 始まり)の、堤防の中心線からの距離 s と、線に沿う座標 r (m)。"""
    t = math.radians(ANGLES[m])
    x, y = (i + 0.5 - N_OB / 2) * DX, (j + 0.5 - N_OB / 2) * DX
    return x * math.cos(t) + y * math.sin(t) + 1.0e-6, -x * math.sin(t) + y * math.cos(t)


def oblique_kind(m):
    """領域 m の各セルの種類(P: 池、C: 天端、B: 盆地)。天端 = 池に辺か角で接する陸のセル(辺でつながる線になる)。"""
    pool = [[oblique_cell(m, i, j)[0] < 0.0 for i in range(N_OB)] for j in range(N_OB)]
    k = [["B"] * N_OB for _ in range(N_OB)]
    for j in range(N_OB):
        for i in range(N_OB):
            if pool[j][i]:
                k[j][i] = "P"
            elif any(pool[jj][ii] for jj in range(max(j - 1, 0), min(j + 2, N_OB))
                     for ii in range(max(i - 1, 0), min(i + 2, N_OB))):
                k[j][i] = "C"
    return k


def oblique_length(m):
    """領域を横切る堤防の長さ (m)。"""
    t = math.radians(ANGLES[m])
    return N_OB * DX / max(abs(math.cos(t)), abs(math.sin(t)))


# ---- rough: 凹凸のある緩い斜面 ----
NX_RG, NY_RG = 30, 12
S_RG, N_RG, H_RG, A_RG = 0.01, 0.03, 1.0, 0.3    # 勾配、粗度、凹凸がないときの等流水深 (m)、凹凸の振幅 (m)
R_FN = 3                      # fine の割り方


def rough_bed():
    r = random.Random(1)
    z = [[ZC - S_RG * DX * i + (r.uniform(-A_RG, A_RG) if i >= 2 else 0.0) for i in range(NX_RG)]
         for _ in range(NY_RG)]
    return z


def rough_q():
    """凹凸がないときに等流水深 H_RG になる単位幅流量 (m2/s)。"""
    return normal_q(H_RG, S_RG, N_RG)


# ---- valley: まっすぐで急な V 字の谷 ----
# (軸 1 セルあたりの下がり a (m)、軸から 1 セル離れるごとの側壁の上がり b (m)、向き、流量 (m3/s)、谷底の初期水深 (m))
#   向き 1: 下流が南、-1: 下流が北、0: 対角(南東へ。a・b は、東西・南北の 1 セルごとの値)
#   a・b は 2 進数で割り切れる値で、同じ向きの隣どうしの落差の差がちょうど 0 になる
VALLEYS = [(5.0, 7.5, 1, 1000.0, 5.0), (2.5, 5.0, 1, 600.0, 4.0), (5.0, 7.5, -1, 1000.0, 5.0), (2.5, 5.0, 0, 1000.0, 5.0)]
NW_VL, NY_VL = 11, 32         # 軸に沿う谷の幅・長さ(セル)。対角の谷は NY_VL 四方
N_VL = 0.1                    # 粗度
WD_VL = [NY_VL if v[2] == 0 else NW_VL for v in VALLEYS]        # 領域の幅(セル)
OFF_VL = [sum(WD_VL[:m]) + m for m in range(len(VALLEYS))]      # 領域の左端の列(0 始まり。間に領域外の列を 1 つ挟む)
NX_VL = sum(WD_VL) + len(VALLEYS) - 1


def valley_cell(m, i, j):
    """谷 m のセル (i, j)(0 始まり)の、上流端からの距離 s と谷底からの距離 r(セル)。"""
    d = VALLEYS[m][2]
    if d == 0:
        return i + j, abs(i - j)
    return (j if d > 0 else NY_VL - 1 - j), abs(i - NW_VL // 2)


def valley_floor(m):
    """谷 m の谷底のセル(上流から下流の順)。"""
    if VALLEYS[m][2] == 0:
        return [(a, a) for a in range(NY_VL)]
    return [(NW_VL // 2, a) for a in (range(NY_VL) if VALLEYS[m][2] > 0 else range(NY_VL - 1, -1, -1))]


# ---- 書き出し ----
def write(path, rows, f="%.6f"):
    with open(path, "w") as fp:
        for r in rows:
            fp.write(" ".join(f % v for v in r) + "\n")


def write_cells(path, cells):
    with open(path, "w") as fp:
        for i, j in cells:
            fp.write("%d %d\n" % (i, j))


def make_steps(d):
    z = [[ZC] * NX_ST for _ in range(NROW)]
    h = [[0.0] * NX_ST for _ in range(NROW)]
    rn = [[0.0] * NX_ST for _ in range(NROW)]
    mk = [[0] * NX_ST for _ in range(NROW)]
    stage, source = {}, {}
    for m, c in enumerate(CHANNELS):
        i = 2 * m
        zz, hh, n, q, dn = column(c)
        rows = list(range(NROW)) if c["dir"] > 0 else list(range(NROW - 1, -1, -1))
        for a, j in enumerate(rows):
            z[j][i], h[j][i], rn[j][i], mk[j][i] = zz[a], hh[a], n, 1
        if dn is not None:
            stage.setdefault(round(dn, 6), []).append((i + 1, rows[-1] + 1))
        if q > 0:
            source.setdefault(round(q * DX, 9), []).append((i + 1, rows[0] + 1))
    write(d + "/z.txt", z)
    write(d + "/hinit.txt", h)
    write(d + "/rn.txt", rn)
    write(d + "/mask.txt", mk, "%d")
    with open(d + "/boundary.txt", "w") as fp:
        fp.write("&list_bound_stage\n")
        for g, eta in enumerate(sorted(stage), 1):
            fp.write("  fn_stage_cell(%d) = 'stage_%02d.txt'\n  stage_eta(%d) = %r\n" % (g, g, g, eta))
            write_cells(d + "/stage_%02d.txt" % g, stage[eta])
        fp.write("/\n\n&list_bound_source\n")
        for g, q in enumerate(sorted(source), 1):    # 群の流量は合計(セルで等分される)
            fp.write("  fn_src_cell(%d) = 'source_%02d.txt'\n  src_val(:,1,%d) = 0, %.9f\n  src_val(:,2,%d) = 1000, %.9f\n"
                     % (g, g, g, q * len(source[q]), g, q * len(source[q])))
            write_cells(d + "/source_%02d.txt" % g, source[q])
        fp.write("/\n")


def make_oblique(d):
    z = [[ZC] * NX_OB for _ in range(N_OB)]
    h = [[0.0] * NX_OB for _ in range(N_OB)]
    mk = [[0] * NX_OB for _ in range(N_OB)]
    far = []
    for m in range(len(ANGLES)):
        kind = oblique_kind(m)
        for j in range(N_OB):
            for i in range(N_OB):
                ii = m * (N_OB + 1) + i
                mk[j][ii] = 1
                z[j][ii] = {"P": ZC - P_OB, "C": ZC, "B": ZC - D_OB}[kind[j][i]]
                if kind[j][i] == "P":
                    h[j][ii] = P_OB + H1_OB
                    if oblique_cell(m, i, j)[0] < -6 * DX:
                        far.append((ii + 1, j + 1))
    write(d + "/z.txt", z)
    write(d + "/hinit.txt", h)
    write(d + "/mask.txt", mk, "%d")
    write_cells(d + "/pool.txt", far)


def make_rough(d, r):
    zc = rough_bed()
    z = [[zc[j // r][i // r] for i in range(NX_RG * r)] for j in range(NY_RG * r)]
    write(d + "/z.txt", z)
    write_cells(d + "/source.txt", [(i + 1, j + 1) for j in range(NY_RG * r) for i in range(r)])
    write_cells(d + "/drain.txt", [(NX_RG * r, j + 1) for j in range(NY_RG * r)])


def make_valley(d):
    z = [[ZC] * NX_VL for _ in range(NY_VL)]
    h = [[0.0] * NX_VL for _ in range(NY_VL)]
    mk = [[0] * NX_VL for _ in range(NY_VL)]
    drain = []
    for m, (a, b, dr, q, h0) in enumerate(VALLEYS):
        fl, last = valley_floor(m), NY_VL - 1
        for j in range(NY_VL):
            for i in range(WD_VL[m]):
                s, r = valley_cell(m, i, j)
                z[j][OFF_VL[m] + i], mk[j][OFF_VL[m] + i] = ZC - a * s + b * r, 1
                if (s == last) if dr else (max(i, j) == last):
                    drain.append((OFF_VL[m] + i + 1, j + 1))
        for i, j in fl[:-1]:
            h[j][OFF_VL[m] + i] = h0
        write_cells(d + "/source_%d.txt" % (m + 1), [(OFF_VL[m] + fl[0][0] + 1, fl[0][1] + 1)])
    write(d + "/z.txt", z)
    write(d + "/hinit.txt", h)
    write(d + "/mask.txt", mk, "%d")
    write_cells(d + "/drain.txt", drain)


def check_params():
    """param_*.txt の格子がこの幾何と合っているか。"""
    want = {"steps": (NX_ST, NROW, DX), "oblique": (NX_OB, N_OB, DX), "rough": (NX_RG, NY_RG, DX),
            "fine": (NX_RG * R_FN, NY_RG * R_FN, DX / R_FN), "valley": (NX_VL, NY_VL, DX)}
    ok = True
    for f in sorted(os.listdir(HERE)):
        if not (f.startswith("param_") and f.endswith(".txt")):
            continue
        geom = f[len("param_"):-4].split("_")[0]
        v = {}
        for line in open(os.path.join(HERE, f), encoding="utf-8"):
            s = line.split("!")[0].split("=")
            if len(s) == 2 and s[0].strip() in ("nx", "ny", "dx"):
                v[s[0].strip()] = float(s[1])
        w = want[geom]
        if (v["nx"], v["ny"]) != w[:2] or abs(v["dx"] - w[2]) > 1.0e-6:
            print("make_overfall: %s: the grid %s does not match the geometry %s" % (f, v, w), file=sys.stderr)
            ok = False
    return ok


def main():
    for g in ("steps", "oblique", "rough", "fine", "valley"):
        os.makedirs(os.path.join(HERE, "data_" + g), exist_ok=True)
    make_steps(os.path.join(HERE, "data_steps"))
    make_oblique(os.path.join(HERE, "data_oblique"))
    make_rough(os.path.join(HERE, "data_rough"), 1)
    make_rough(os.path.join(HERE, "data_fine"), R_FN)
    make_valley(os.path.join(HERE, "data_valley"))
    return 0 if check_params() else 1


if __name__ == "__main__":
    sys.exit(main())
