#!/usr/bin/env python3
"""test/breachflow の入力を作る(Run.sh が呼ぶ。Python の標準ライブラリだけ)。

  python3 make_breachflow.py   data_free/・data_sub/・data_kin/・data_pass/・data_edge_ns/・data_edge_we/・data_plan/ に
                               地形・マスク・初期水深・境界の設定・堤防と破堤の設定(channel_*.txt)を書き、param_*.txt の
                               格子がこの幾何と合っているか確かめる(違えば終了コード 1)

全壊した破堤口(仮想壁面の天端の割合 0。&list_channel_breach の f_br_flow)の流れと土砂の検定。6 つの幾何。格子 10 m:
  free  東西に延びる 1 セル幅の水路を、領域外の行を挟んで並べたもの。1 行ごとに条件が違う。西半分が川、東半分が堤内地で、
        間の堤防は初めから全壊している。流量を与え、堤内地の水は東の端で常に空のセルへ落ちる(落ちる流れ)
  sub   同じ並びで、堤内地の東の端の水位を与える(沈んだ流れ)
  kin   同じ並びの、勾配のある水路。運動波(f_govequation = 2)で解き、破堤口の両側の地盤は同じ高さ(落ちる流れ)
  pass  河床が動く幅のある水路を、全壊した堤防が横切る。同じ水路で堤防を置かない計算と比べる。壁の向きと流れの向きを
        変えた 4 本
  edge  川に沿う堤防が端から端まで壊れ、破堤口の両端が型 3 の辺に接する。堤防に沿うどの行も同じになる。堤防の向きが
        南北の計算(edge_ns)と東西の計算(edge_we)
  plan  川に沿う堤防の 5 セルが壊れ、川底も破堤口も掃流砂で動く平面の計算。堤防を地形で表した計算と比べる
行の番号 j は北端が 1(入力のファイルの先頭行)。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

G = 9.8                       # 重力加速度(既定の gg)
MU = 0.35                     # 越流の式の係数(仮想壁面の越流と同じ)
DX = 10.0                     # 格子 (m)
EMPTY = -9000.0               # 常に空にするセルの水位 (m)
CREST = 20.0                  # free・sub・kin・pass の堤防の天端(標高 m。どの水位よりも高い)


def q_cap(e):
    """自由越流の単位幅流量の上限 μ√(2g) E^(3/2)(E は底からの全水頭 m)。"""
    return MU * math.sqrt(2.0 * G) * max(e, 0.0) ** 1.5


# ---- free: 落ちる流れ ----
NR, NL = 12, 12               # 川・堤内地のセル数
FREE = [(p, e) for e in (0.5, 2.0, 4.0) for p in (-3.0, -1.0, 0.0, 1.0, 3.0, 6.0)]
#   (堤内地の地盤 − 川底 p (m)。負は川底の方が高い、流量を決める全水頭 e (m)。流量は q_cap(e))
S_LAND = 0.005                # 堤内地の勾配

# ---- sub: 沈んだ流れ ----
SUB = [(p, t, q) for p in (-3.0, 0.0, 3.0, 6.0) for t, q in ((1.5, 2.0), (1.5, 4.0), (3.0, 4.0), (3.0, 8.0), (3.0, 12.0))]
#   (堤内地の地盤 − 川底 p、堤内地の水位(破堤口の底から) t (m)、単位幅流量 q (m2/s))


def sub_theory(p, t, q):
    """sub の、川の全水頭 − 堤内地の水位 (m)。壁のない段を越える流れ(広がりの損失つき)と、自由越流の上限の大きい方。"""
    t2 = t - min(p, 0.0)                               # 堤内地の水深(川底の方が高ければ、その分深い)
    u1, u2 = q / t, q / t2
    e = (u2 ** 2 + (u1 - u2) ** 2) / (2.0 * G)
    return max(e, (q / (MU * math.sqrt(2.0 * G))) ** (2.0 / 3.0) - t)


# ---- kin: 運動波で落ちる流れ ----
KIN = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]     # 流量を決める全水頭 e (m)。流量は q_cap(e)
S_KIN, N_KIN = 0.005, 0.015   # 川・堤内地の勾配(運動波は勾配のある所しか流れない)と粗度(param_kin.txt の rn0 と同じ)


# ---- pass: 全壊した堤防が横切る、河床の動く水路 ----
PASS = [("axis", 1), ("axis", -1), ("oblique", 1), ("oblique", -1)]     # (壁の向き、流れの向き。1 は川 → 堤内地)
NW_PS, NX_PS = 6, 40          # 水路の幅・長さ(セル)
S_PS, N_PS, H_PS = 0.001, 0.03, 2.0    # 勾配・粗度・等流水深 (m)
BUMP, A_BUMP = 0.2, 14        # 上流側に置く砂の山の高さ (m)と、中心の位置(上流端からのセル数)
N_POOL, D_POOL = 5, 5.0       # 下流端の池の長さ(セル)と深さ (m)。流れてきた砂が池の手前にたまり、出口の水位に影響しない
NY_PS = len(PASS) * NW_PS + len(PASS) - 1


def pass_q():
    return H_PS ** (5.0 / 3.0) * math.sqrt(S_PS) / N_PS


def pass_line(m, j):
    """水路 m の行 j(水路の中の 0 始まり)の、川のセル数(西側が川)。oblique は 2 行ごとに 1 列ずれる階段(26.6°)。"""
    return NX_PS // 2 + (0 if PASS[m][0] == "axis" else j // 2 - 1)


def pass_sites(m):
    """水路 m の堤防をまたぐ、川のセルと堤内地のセルの組(格子の軸に沿う辺だけ。0 始まり)。"""
    s = []
    for j in range(NW_PS):
        i = pass_line(m, j)
        s.append((i - 1, j, i, j))
        if j + 1 < NW_PS and pass_line(m, j + 1) > i:           # 次の行で川が 1 列延びる所の、行に沿う壁
            s.append((i, j + 1, i, j))
    return s


# ---- edge: 型 3 の辺まで続く破堤口 ----
EDGE = [2.0, 0.0, -3.0]       # 堤内地の地盤 − 川底 p (m)。1 本ずつ、堤防に直角な向きに、領域外の 1 セルを挟んで並べる
NR_ED, NL_ED, NA_ED = 3, 7, 8 # 川・堤内地のセル数(堤防に直角な向き)と、堤防に沿うセル数
E_ED = 1.0                    # 川の初めの水位(破堤口の底から測る)(m)。川の水は、壊れた堤防の全長から堤内地へ出ていく
NC_ED = len(EDGE) * (NR_ED + NL_ED + 1) - 1

# ---- plan: 川沿いの堤防の破堤 ----
NX_PL, NY_PL = 40, 40
NR_PL, NT_PL = 5, 2           # 川の幅(西端から)と、地形で表した堤防の厚さ(セル)
BR_ROWS = range(17, 22)       # 破堤する行(0 始まり)
S_PL, N_RV, N_LD = 0.001, 0.03, 0.05   # 川に沿う勾配、川・堤内地の粗度
DEEP, BANK = 3.0, 3.0         # 堤内地から測った川底の深さ・堤防の高さ (m)
Q_PL, T_RAMP = 700.0, 300.0   # 川の流量 (m3/s)と、0 から増やす時間 (s)。初めから全量を流すと、上流端で堤防を越える
T_BR = (600.0, 900.0)         # 破堤の始まり・終わり (s)
SD_PL = 20.0                  # 動ける土の厚さ (m)


def plan_land(i, j):
    """堤内地の地盤 (m)。南へ 1/1000、東へ 1/2000 で下る。"""
    return -S_PL * DX * j - 0.0005 * DX * (i - NR_PL)


def plan_depth():
    """川の等流水深(側壁の摩擦なし)(m)。"""
    return (Q_PL / (NR_PL * DX) * N_RV / math.sqrt(S_PL)) ** 0.6


# ---- 書き出し ----
def write(path, rows, f="%.6f"):
    with open(path, "w") as fp:
        for r in rows:
            fp.write(" ".join(f % v for v in r) + "\n")


def write_cells(path, cells):
    with open(path, "w") as fp:
        for i, j in cells:
            fp.write("%d %d\n" % (i, j))


def write_channel(path, bank, datum, sites, flow, series=None):
    """堤防と破堤の設定。sites は (川 i, j, 堤内地 i, j)(1 始まり)、series は (分, 天端の割合) の並び。"""
    with open(path, "w") as fp:
        fp.write("&list_channel\n  bank0 = %g\n  f_bank_datum = %d\n/\n\n&list_channel_breach\n  f_br_flow = %d\n" % (bank, datum, flow))
        for n, s in enumerate(sites, 1):
            fp.write("  br_cell(:,%d) = %d, %d, %d, %d\n" % ((n,) + tuple(s)))
            for k, (t, f) in enumerate(series or [(0.0, 0.0)], 1):
                fp.write("  br_series(:,%d,%d) = %.6f, %g\n" % (k, n, t, f))
        fp.write("/\n")


def write_sources(fp, src):
    """1 セルずつの流入。src は (i, j, m3/s)。"""
    fp.write("&list_bound_source\n")
    for n, (i, j, q) in enumerate(src, 1):
        fp.write("  src_cell(:,1,%d) = %d, %d\n  src_val(:,1,%d) = 0, %.9f\n  src_val(:,2,%d) = 1000, %.9f\n" % (n, i, j, n, q, n, q))
    fp.write("/\n")


def make_strips(d, cases, sub):
    nx, ny = NR + NL, 2 * len(cases) - 1
    z = [[0.0] * nx for _ in range(ny)]
    h = [[0.0] * nx for _ in range(ny)]
    mk = [[0] * nx for _ in range(ny)]
    src, sites, stage = [], [], []
    for c, v in enumerate(cases):
        j, p = 2 * c, v[0]
        crest = max(-p, 0.0)                               # 破堤口の底(両側の地盤の高い方)
        if sub:
            t, q = v[1:]
            lv, e = crest + t, t + sub_theory(*v)
        else:
            q, e, lv = q_cap(v[1]), v[1], None
        for i in range(nx):
            mk[j][i] = 1
            z[j][i] = -p if i < NR else (0.0 if sub else -S_LAND * DX * (i - NR))
            h[j][i] = crest + e + p if i < NR else (lv if sub else 0.0)
        src.append((1, j + 1, q * DX))
        sites.append((NR, j + 1, NR + 1, j + 1))
        stage.append((nx, j + 1, lv if sub else EMPTY))
    write(d + "/z.txt", z)
    write(d + "/hinit.txt", h)
    write(d + "/mask.txt", mk, "%d")
    write(d + "/rw.txt", [[1 if i < NR else 0 for i in range(nx)] for _ in range(ny)], "%d")
    for f in (1, 0):
        write_channel(d + "/channel_%d.txt" % f, CREST, 2, sites, f)
    with open(d + "/boundary.txt", "w") as fp:
        write_sources(fp, src)
        fp.write("\n&list_bound_stage\n")
        for n, (i, j, lv) in enumerate(stage, 1):
            fp.write("  stage_cell(:,1,%d) = %d, %d\n  stage_eta(%d) = %r\n" % (n, i, j, n, lv))
        fp.write("/\n")


def make_kin(d):
    """勾配のある 1 セル幅の水路。川は東の堤防へ、堤内地は堤防から東へ下り、堤防をまたぐ 2 セルの地盤は同じ高さ(0 m)。"""
    nx, ny = NR + NL, 2 * len(KIN) - 1
    zr = [S_KIN * DX * (NR - 1 - i) if i < NR else -S_KIN * DX * (i - NR) for i in range(nx)]
    hn = [(q_cap(e) * N_KIN / math.sqrt(S_KIN)) ** 0.6 for e in KIN]      # 川の等流水深
    write(d + "/z.txt", [zr] * ny)
    write(d + "/hinit.txt", [[hn[j // 2] if j % 2 == 0 and i < NR else 0.0 for i in range(nx)] for j in range(ny)])
    write(d + "/mask.txt", [[1 - j % 2] * nx for j in range(ny)], "%d")
    write(d + "/rw.txt", [[1 if i < NR else 0 for i in range(nx)] for _ in range(ny)], "%d")
    write_channel(d + "/channel_1.txt", CREST, 2, [(NR, 2 * c + 1, NR + 1, 2 * c + 1) for c in range(len(KIN))], 1)
    with open(d + "/boundary.txt", "w") as fp:
        write_sources(fp, [(1, 2 * c + 1, q_cap(e) * DX) for c, e in enumerate(KIN)])
        fp.write("\n&list_bound_stage\n")
        for c in range(len(KIN)):
            fp.write("  stage_cell(:,1,%d) = %d, %d\n  stage_eta(%d) = %r\n" % (c + 1, nx, 2 * c + 1, c + 1, EMPTY))
        fp.write("/\n")


def make_pass(d):
    z = [[0.0] * NX_PS for _ in range(NY_PS)]
    mk = [[0] * NX_PS for _ in range(NY_PS)]
    rw = [[0] * NX_PS for _ in range(NY_PS)]
    h = [[0.0] * NX_PS for _ in range(NY_PS)]
    src, stage, sites = [], [], []
    for m, (_, dr) in enumerate(PASS):
        j0 = m * (NW_PS + 1)
        for j in range(NW_PS):
            for i in range(NX_PS):
                a = i if dr > 0 else NX_PS - 1 - i         # 上流端からのセル数
                z[j0 + j][i] = -S_PS * DX * a
                if abs(a - A_BUMP) <= 4:
                    z[j0 + j][i] += BUMP * 0.5 * (1.0 + math.cos(math.pi * (a - A_BUMP) / 4.0))
                if a >= NX_PS - N_POOL:
                    z[j0 + j][i] -= D_POOL
                h[j0 + j][i] = H_PS - S_PS * DX * a - z[j0 + j][i]
                mk[j0 + j][i], rw[j0 + j][i] = 1, 1 if i < pass_line(m, j) else 0
            src.append((1 if dr > 0 else NX_PS, j0 + j + 1, pass_q() * DX))
            stage.append((NX_PS if dr > 0 else 1, j0 + j + 1))
        sites += [(a + 1, j0 + b + 1, c + 1, j0 + e + 1) for a, b, c, e in pass_sites(m)]
    write(d + "/z.txt", z)
    write(d + "/hinit.txt", h)
    write(d + "/mask.txt", mk, "%d")
    write(d + "/rw.txt", rw, "%d")
    write_channel(d + "/channel_1.txt", CREST, 2, sites, 1)
    with open(d + "/boundary.txt", "w") as fp:
        write_sources(fp, src)
        fp.write("\n&list_bound_stage\n  stage_eta(1) = %r\n" % (-S_PS * DX * (NX_PS - 1) + H_PS))
        for n, c in enumerate(stage, 1):
            fp.write("  stage_cell(:,%d,1) = %d, %d\n" % ((n,) + c))
        fp.write("/\n")


def make_edge(d, we):
    """堤防が端から端まで壊れた川と堤内地。we は堤防の向き(偽 = 南北、真 = 東西)。堤防の両端の辺が型 3。"""
    z, h, mk, rw = [[0.0] * NC_ED for _ in range(4)]
    cut = []                                               # 堤防をまたぐ 2 セルの、川の側の番号(堤防に直角な向き)
    for c, p in enumerate(EDGE):
        c0 = c * (NR_ED + NL_ED + 1)
        for k in range(NR_ED + NL_ED):
            mk[c0 + k] = 1
            if k < NR_ED:
                z[c0 + k], h[c0 + k], rw[c0 + k] = -p, max(-p, 0.0) + E_ED + p, 1
        cut.append(c0 + NR_ED - 1)
    for f, line, fmt in (("z", z, "%.6f"), ("hinit", h, "%.6f"), ("mask", mk, "%d"), ("rw", rw, "%d")):
        write(d + "/%s.txt" % f, [[v] * NA_ED for v in line] if we else [line] * NA_ED, fmt)
    sites = [((a + 1, k + 1, a + 1, k + 2) if we else (k + 1, a + 1, k + 2, a + 1)) for k in cut for a in range(NA_ED)]
    write_channel(d + "/channel_1.txt", CREST, 2, sites, 1)
    with open(d + "/boundary.txt", "w") as fp:
        fp.write("&list_bound_edge\n  %s = 3\n  %s = 3\n/\n" % (("f_bc_w", "f_bc_e") if we else ("f_bc_n", "f_bc_s")))


def make_plan(d):
    hn = plan_depth()
    zv = [[plan_land(i, j) - (DEEP if i < NR_PL else 0.0) for i in range(NX_PL)] for j in range(NY_PL)]
    for j in range(NY_PL):
        for i in range(NR_PL):
            zv[j][i] = -S_PL * DX * j - DEEP
    zr = [row[:] for row in zv]
    sd = [[SD_PL] * NX_PL for _ in range(NY_PL)]
    for j in range(NY_PL):
        for i in range(NR_PL, NR_PL + NT_PL):
            zr[j][i] += BANK
            if j not in BR_ROWS:
                sd[j][i] = 0.0                             # 残る堤防は削れない
    write(d + "/z_wall.txt", zv)
    write(d + "/z_levee.txt", zr)
    write(d + "/sd_levee.txt", sd, "%.1f")
    write(d + "/rw.txt", [[1 if i < NR_PL else 0 for i in range(NX_PL)] for _ in range(NY_PL)], "%d")
    write(d + "/rn.txt", [[N_RV if i < NR_PL else N_LD for i in range(NX_PL)] for _ in range(NY_PL)], "%.3f")
    write(d + "/hinit.txt", [[hn if i < NR_PL else 0.0 for i in range(NX_PL)] for _ in range(NY_PL)])
    sites = [(NR_PL, j + 1, NR_PL + 1, j + 1) for j in BR_ROWS]
    t0, t1 = T_BR[0] / 60.0, T_BR[1] / 60.0
    for f in (1, 0):
        write_channel(d + "/channel_%d.txt" % f, BANK, 1, sites, f, [(0.0, 1.0), (t0, 1.0), (t1, 0.0)])
    # 堤防を地形で表した計算の破堤: 5 行 × 2 列の地盤を、同じ時刻に堤内地の高さまで下げる(規定底面運動)
    write(d + "/bm_0.txt", [[0.0] * NT_PL for _ in BR_ROWS])
    write(d + "/bm_1.txt", [[-BANK] * NT_PL for _ in BR_ROWS])
    win = "%d %d %d %d" % (NR_PL + 1, BR_ROWS[0] + 1, NT_PL, len(BR_ROWS))
    with open(d + "/bmlist.txt", "w") as fp:
        for t, k in ((0.0, 0), (T_BR[0], 0), (T_BR[1], 1)):
            fp.write("%.1f bm_%d.txt %s\n" % (t, k, win))
    with open(d + "/boundary.txt", "w") as fp:
        fp.write("&list_bound_edge\n  f_bc_s = 1\n  f_bc_e = 1\n/\n\n&list_bound_stage\n  stage_eta(1) = %.6f\n"
                 % (-S_PL * DX * (NY_PL - 1) - DEEP + hn))
        for i in range(NR_PL):
            fp.write("  stage_cell(:,%d,1) = %d, %d\n" % (i + 1, i + 1, NY_PL))
        fp.write("/\n\n&list_bound_inflow\n  inflow_dist(1) = 2\n  inflow_val(:,1,1) = 0, 0\n"
                 "  inflow_val(:,2,1) = %g, %g\n  inflow_val(:,3,1) = 1000, %g\n" % (T_RAMP / 60.0, Q_PL, Q_PL))
        for i in range(NR_PL):
            fp.write("  inflow_cell(:,%d,1) = %d, 1\n" % (i + 1, i + 1))
        fp.write("/\n")


def check_params():
    """param_*.txt の格子がこの幾何と合っているか。"""
    want = {"free": (NR + NL, 2 * len(FREE) - 1), "sub": (NR + NL, 2 * len(SUB) - 1), "kin": (NR + NL, 2 * len(KIN) - 1),
            "pass": (NX_PS, NY_PS), "edge_ns": (NC_ED, NA_ED), "edge_we": (NA_ED, NC_ED), "plan": (NX_PL, NY_PL)}
    ok = True
    for f in sorted(os.listdir(HERE)):
        if not (f.startswith("param_") and f.endswith(".txt")):
            continue
        v = {}
        for line in open(os.path.join(HERE, f), encoding="utf-8"):
            s = line.split("!")[0].split("=")
            if len(s) == 2 and s[0].strip() in ("nx", "ny", "dx"):
                v[s[0].strip()] = float(s[1])
        name = f[len("param_"):-4]
        w = want.get(name) or want[name.split("_")[0]]
        if (v["nx"], v["ny"]) != w or v["dx"] != DX:
            print("make_breachflow: %s: the grid %s does not match the geometry %s" % (f, v, w), file=sys.stderr)
            ok = False
    return ok


def main():
    for g in ("free", "sub", "kin", "pass", "edge_ns", "edge_we", "plan"):
        os.makedirs(os.path.join(HERE, "data_" + g), exist_ok=True)
    make_strips(os.path.join(HERE, "data_free"), FREE, False)
    make_strips(os.path.join(HERE, "data_sub"), SUB, True)
    make_kin(os.path.join(HERE, "data_kin"))
    make_pass(os.path.join(HERE, "data_pass"))
    make_edge(os.path.join(HERE, "data_edge_ns"), False)
    make_edge(os.path.join(HERE, "data_edge_we"), True)
    make_plan(os.path.join(HERE, "data_plan"))
    return 0 if check_params() else 1


if __name__ == "__main__":
    sys.exit(main())
