#!/usr/bin/env python3
"""test/gateflow の入力を作る(Run.sh が呼ぶ。Python の標準ライブラリだけ)。

  python3 make_gateflow.py    data_gate/・data_oblique/・data_height/・data_vwall/・data_plain/ に地形・マスク・初期水深・境界の
                              セルの一覧を書き、param_*.txt の格子がこの幾何と合っているか確かめる(違えば終了コード 1)

壁の口(門・破堤口・建物の間)を通る流れの検定(&list_enc の f_opening_dynamic = 4)。水路(ブロック)を、領域外の行を
挟んで縦に並べた 5 つの格子:
  gate     格子の軸に沿う水路。口の幅 1〜8 セル、壁の厚さ 1〜8 セル
  oblique  口の軸を格子に対して回した水路。口の幅 2.8〜5.7 セル、壁の厚さ = 口の幅。同じ形を、格子の上で少しずつずらして置く
  height   gate の 2 セルの口の、壁の高さを変えたもの(水が壁を越える高さから、越えない高さまで)
  vwall    gate の 2 セルの口の、壁を仮想壁面で囲んだもの(川の堤防・水田の畦畔・海岸堤防。囲んだ中は乾いたセル)
  plain    角の規則が働かないはずの形(まっすぐな水路・谷・一様な斜面・1 セルだけ突き出た壁)
水路の形は、口の幅 b を単位にすると同じ: 幅 5b、口の手前 5b、口の先 3b 以上。

軸の向きは整数の組 v = (p, q)(x は東、y は南が正)で表し、寸法は |v| セルの整数倍にする。すると、回した水路でも、
セルの並びが軸の向き・横の向きに周期的になり、口の幅・壁の厚さ・水路の幅が、セルの数で数えて指定した寸法に等しい。
行の番号 j は北端が 1(入力のファイルの先頭行)。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

G = 9.8                       # 重力加速度(既定の gg)
QC = math.sqrt(8.0 / 27.0 * G)    # 全水頭 E の限界流の単位幅流量 q_c = QC E^(3/2)
DX = 0.1                      # 格子 (m)
E0 = 0.4                      # 流量を決める全水頭 (m)。初期の水深
C0 = 0.9                      # 流量を決める流量係数: Q = C0 QC b E0^(3/2)
EMPTY = -9.0                  # 常に空にするセルの水位 (m)
MASK = None                   # 壁を領域外のセルで表す
VKINDS = ("levee", "ridge", "seawall")    # 壁を、天端の高い仮想壁面で囲んだ乾いたセルで表す(河道マスク・区画の番号・海側マスク)
STEP = 1.0 / 1024             # plain の河床の、軸の向き 1 セルあたりの下がり (m)。2 進数で割り切れる値
SIDE = 1.0 / 32               # plain の谷の側壁の、1 セルあたりの上がり (m)
H_PL = 0.1                    # plain の初期水深 (m)


def gate(v, c, a, wall=MASK, shift=(0, 0)):
    """口のある水路。口の幅 c|v|・壁の厚さ a|v| セル。wall は壁の高さ ÷ E0(MASK なら領域外、VKINDS のどれかなら
    仮想壁面)。shift は、形を格子に対して軸の向き・横の向きにずらす量(1/|v| セルの整数倍)。寸法は変わらず、角に当たる
    セルの並びだけが変わる。"""
    return dict(kind="gate", v=v, c=c, a=a, wall=wall, shift=shift)


# ---- 5 つの格子のブロック(上から順に並べる)----
SIZES = ((1, 1), (1, 2), (1, 3), (1, 5), (2, 1), (2, 2), (3, 1), (3, 3), (5, 1), (5, 5), (8, 1), (8, 8))   # (口, 壁の厚さ)
TURNS = (((-1, 0), 2, 1), ((0, 1), 3, 3), ((0, -1), 3, 3))     # 向きを変えた水路(西・南・北へ流れる。結果が変わらないことを確かめる)
SLANTS = (((3, 1), 1, (0, 2, 4, 6, 8)), ((2, 1), 2, (0, 1, 2, 3, 4)), ((4, 3), 1, (0, 5, 10, 15, 20)))    # (軸, c, ずらす量)
HEIGHTS = (0.2, 0.4, 0.6, 0.8, 0.95, 1.1, 1.5)     # height の壁の高さ ÷ E0
GEOM = {
    "gate": [gate((1, 0), c, a) for c, a in SIZES] + [gate(*t) for t in TURNS],
    "oblique": [gate(v, c, c, shift=(k, 0)) for v, c, ks in SLANTS for k in ks] + [gate((1, 1), c, c) for c in (2, 4)],
    "height": [gate((1, 0), 2, 2, p) for p in HEIGHTS] + [gate((1, 0), 2, 2)],
    "vwall": [gate((1, 0), 2, 2, k) for k in VKINDS],
    "plain": [dict(kind="channel", v=v, c=c, bank=bank) for v, c, bank in
              (((1, 0), 4, "mask"), ((3, 1), 1, "mask"), ((2, 1), 2, "high"), ((4, 3), 1, "mask"), ((1, 1), 3, "high"))]
    + [dict(kind="valley", v=(2, 1), c=7), dict(kind="plane", v=(3, 1), c=20), dict(kind="stub", v=(1, 0), c=2)],
}


def norm(v):
    return math.hypot(*v)


def angle(v):
    """軸と格子の行のなす角 (度)。"""
    return math.degrees(math.atan2(abs(v[1]), abs(v[0])))


def width(b):
    """口の幅 (セル)。"""
    return b["c"] * norm(b["v"])


def flow(b):
    """gate の流量 (m3/s)。"""
    return C0 * QC * width(b) * DX * E0 ** 1.5


def cells(b):
    """ブロックのセルの一覧 {(i, j): 辞書}(i, j は 0 始まり。ブロックの外接矩形の左上が原点)。

    辞書の値: z = 地盤の高さ (m)、h = 初期水深 (m)、src・out・meas = 流量を与える・常に空にする・水頭を測るセルか。
    s・r は、軸に沿う座標(口の手前の面が 0)と横の座標を |v|² 倍して 2 倍したもの(整数)。"""
    p, q = b["v"]
    ds, dr = b.get("shift", (0, 0))
    n2 = p * p + q * q
    c = b["c"]
    if b["kind"] == "gate":
        a, up, dn, half = b["a"], 5 * c, max(3 * c, math.ceil(8 / math.sqrt(n2))), 5 * c
    elif b["kind"] == "stub":              # 口の両側の壁が 1 セルずつ
        a, up, dn, half = 1, 10, 10, 4
    else:
        a, up, dn, half = 0, math.ceil(20 / math.sqrt(n2)), math.ceil(20 / math.sqrt(n2)), c
    s0, s1 = -2 * up * n2, 2 * (a + dn) * n2       # 上流端・下流端
    edge = 2 * math.sqrt(n2)                       # 軸に沿う 1 セル
    rw = half * n2                                 # 水路の半幅(2 倍した座標)
    bank = 2 * math.ceil(2 * math.sqrt(n2)) if b.get("bank") == "high" else 0    # 高い岸の幅(2 セル以上)
    m = up + a + dn + half + 4
    out = {}
    for j in range(-m * abs(q) - m * abs(p), m * (abs(p) + abs(q)) + 1):
        for i in range(-m * (abs(p) + abs(q)), m * (abs(p) + abs(q)) + 1):
            s, r = (2 * i + 1) * p + (2 * j + 1) * q + 2 * ds, -(2 * i + 1) * q + (2 * j + 1) * p + 2 * dr
            if not (s0 <= s < s1):
                continue
            if b["kind"] == "plane":
                if not (0 <= i + 20 < 40 and 0 <= j + 10 < 20):
                    continue
            elif not (-rw - bank <= r < rw + bank):
                continue
            d = dict(s=s, r=r, z=0.0, h=0.0, src=s < s0 + edge, out=s >= s1 - 1.5 * edge, meas=False, wall=False)
            if b["kind"] in ("gate", "stub"):
                d["wall"] = 0 <= s < 2 * a * n2 and not (-c * n2 <= r < c * n2)
                wall = b.get("wall")
                if d["wall"] and wall is MASK:
                    continue
                if d["wall"] and wall not in VKINDS:
                    d["z"] = wall * E0
                d["h"] = E0 if s < 0 else 0.0
                d["meas"] = -8 * c * n2 <= s < -6 * c * n2
            else:
                d["z"] = -STEP * (p * i + q * j)
                d["h"] = H_PL
                if b["kind"] == "valley":
                    d["z"] += SIDE * abs(r) / 2
                    d["h"] = max(H_PL * 2 - SIDE * abs(r) / 2, 0.0)
                elif b["kind"] == "plane":
                    d["src"], d["out"] = False, i + 20 == 39 or j + 10 == 19
                elif not (-rw <= r < rw):
                    d["z"], d["h"], d["src"], d["out"] = d["z"] + 1.0, 0.0, False, False
            out[i, j] = d
    i0, j0 = min(i for i, _ in out), min(j for _, j in out)
    return {(i - i0, j - j0): d for (i, j), d in out.items()}


def layout(name):
    """格子の中の配置: (nx, ny, [(ブロック, 左上の行, セルの一覧)])。"""
    res, j0, nx = [], 0, 0
    for b in GEOM[name]:
        cs = cells(b)
        res.append((b, j0, cs))
        nx = max(nx, max(i for i, _ in cs) + 1)
        j0 += max(j for _, j in cs) + 2
    return nx, j0 - 1, res


# ---- 書き出し ----
def write(path, rows, f):
    with open(path, "w") as fp:
        for r in rows:
            fp.write(" ".join(f % v for v in r) + "\n")


def write_cells(path, cs):
    with open(path, "w") as fp:
        for i, j in sorted(cs, key=lambda c: (c[1], c[0])):
            fp.write("%d %d\n" % (i + 1, j + 1))


def make(name):
    d = os.path.join(HERE, "data_" + name)
    os.makedirs(d, exist_ok=True)
    nx, ny, blocks = layout(name)
    z = [[0.0] * nx for _ in range(ny)]
    h = [[0.0] * nx for _ in range(ny)]
    mk = [[0] * nx for _ in range(ny)]
    empty = []
    with open(d + "/boundary.txt", "w") as fp:
        fp.write("&list_bound_source\n")
        ns = 0
        for b, j0, cs in blocks:
            for (i, j), c in cs.items():
                z[j0 + j][i], h[j0 + j][i], mk[j0 + j][i] = c["z"], c["h"], 1
            src = [(i, j0 + j) for (i, j), c in cs.items() if c["src"]]
            empty += [(i, j0 + j) for (i, j), c in cs.items() if c["out"]]
            if not src:
                continue
            ns += 1
            write_cells(d + "/src_%02d.txt" % ns, src)
            q = flow(b) if b["kind"] in ("gate", "stub") else plain_q(b, len(src))
            fp.write("  fn_src_cell(%d) = 'src_%02d.txt'\n  src_val(:,1,%d) = 0, %.9f\n  src_val(:,2,%d) = 1000, %.9f\n"
                     % (ns, ns, ns, q, ns, q))
        fp.write("/\n\n&list_bound_stage\n  fn_stage_cell(1) = 'out.txt'\n  stage_eta(1) = %g\n/\n" % EMPTY)
    write_cells(d + "/out.txt", empty)
    write(d + "/z.txt", z, "%.10f")
    write(d + "/hinit.txt", h, "%.10f")
    write(d + "/mask.txt", mk, "%d")
    if name == "vwall":                    # 仮想壁面で囲むセル: levee.txt(1 = 川)・ridge.txt(区画の番号)・seawall.txt(1 = 海側)
        for k in VKINDS:
            m = [[0] * nx for _ in range(ny)]
            for b, j0, cs in blocks:
                for (i, j), c in cs.items():
                    if b["wall"] == k and c["wall"]:
                        m[j0 + j][i] = 1 if k != "ridge" or c["r"] < 0 else 2
            write(d + "/%s.txt" % k, m, "%d")


def plain_q(b, nsrc):
    """plain の、口のない形の流量 (m3/s)。水深 H_PL の等流の単位幅流量 × 上流端のセルの数。"""
    slope = STEP * norm(b["v"]) / DX
    return nsrc * DX * H_PL ** (5.0 / 3.0) * math.sqrt(slope) / 0.01


def check_params():
    """param_*.txt の格子がこの幾何と合っているか。"""
    ok = True
    for f in sorted(os.listdir(HERE)):
        if not (f.startswith("param_") and f.endswith(".txt")):
            continue
        v = {}
        for line in open(os.path.join(HERE, f), encoding="utf-8"):
            s = line.split("!")[0].split("=")
            if len(s) == 2 and s[0].strip() in ("nx", "ny", "dx"):
                v[s[0].strip()] = float(s[1])
        nx, ny, _ = layout(f[len("param_"):-4].split("_")[0])
        if (v["nx"], v["ny"], v["dx"]) != (nx, ny, DX):
            print("make_gateflow: %s: the grid %s does not match the geometry %s" % (f, v, (nx, ny, DX)), file=sys.stderr)
            ok = False
    return ok


def main():
    for g in GEOM:
        make(g)
    return 0 if check_params() else 1


if __name__ == "__main__":
    sys.exit(main())
