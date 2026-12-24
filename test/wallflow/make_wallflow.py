#!/usr/bin/env python3
"""test/wallflow の入力を作る(Run.sh が呼ぶ。Python の標準ライブラリだけ)。

  python3 make_wallflow.py    data_over/・data_hold/・data_drain/・data_restart/・data_edge_*/・data_flow_*/ に地形・初期水位・
                              マスク・破堤のサイトを書き、param_*.txt の格子がこの幾何と合っているか確かめる(違えば終了コード 1)

仮想壁面(セルの境に立つ堤防・海岸堤防・水田の畦畔)を越える流れの検定(&list_enc の f_wall_length)。1 つの格子に、
領域外の列で仕切った区画を横に並べる。区画の中の壁は、格子の列(行が進む向き)から角 θ だけ傾いて走る。
tan θ = 0・1/3・1/2・1 なので、階段の模様は 1・3・2・1 行ごとに繰り返し、6 の倍数の行を数えれば端数が出ない。
  over  短い計算(10 ステップ)。壁を越えて出た水量から、壁の長さあたりの流量を求める。区画の種類は
          wide   幅の広い川と堤防            one8  幅 1 セルの川(角でつながる)の両岸の堤防
          one4   同(辺でつながる)          sea   海岸堤防
          ridge  水田の区画の間の畦畔        gap   幅の広い川の堤防に、1・2・4 サイトの破堤口
          ends   1・2・3 行だけの川と堤防(壁が計算領域の端で終わる)
        turn = True の区画は行と列を入れ替えたもの(壁が行に沿って走る)
  hold  長い計算。leak は高い堤防の川の片側だけに水をためる(対岸へ漏れないか)。sub は深く沈んだ海岸堤防を
        はさむ水位差(1 ステップごとに反転しないか)
  drain 陸の水位が川・海より高い。wide・sea は天端より低い水位の堤防・海岸堤防、none は同じ地形で壁のないもの。
        逆止弁(mode = 1)と強制排水(mode = 2)で、陸から出る水量を見る
  restart  幅 1 セルの川(one8 と同じ形。tan θ = 1/2)1 本だけの格子。河床の動く計算を途中で保存して再開した結果を、
        続けて回した結果と比べる(restart_check.sh)。破堤のサイトと水位規定セルは param_restart_breach.txt に、
        河床を上げて戻す変位は data_restart/ に書く
  edge  短い計算(10 ステップ)。壁が、側方 Neumann の辺(&list_bound_edge の型 3)を横切る。水位が天端の 0.5 m 上の
        区画で辺に接する行の越流量を、0.5 m 下の区画(low = True)で壁の向こうへ水が出ないかを見る
  flow  両岸を堤防か海岸堤防で囲んだ、幅 1・3 セルの水路と、壁のない広い水面(open)。どちらも、水路に沿う一様な流れから
        始め、型 3 の辺を通る流れの水深と流速を比べる
        edge と flow は、壁が列に沿って走る格子(_ns。南北の辺が型 3)と、行と列を入れ替えた格子(_we。東西の辺が型 3)を作る
行の番号 j は入力のファイルの先頭行が 1。
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

G = 9.8                       # 重力加速度(既定の gg)
MU = 0.35                     # 本間の式の、完全越流の流量係数
DX = 10.0                     # 格子 (m)
NY = 30                       # 行の数(over・drain)
W0, W1 = 6, 24                # 流量を数える行(0 始まり。W0 以上 W1 未満 = 18 行)
MARGIN = 4                    # 壁の両側に置くセルの数(壁が最も寄る行で)
SLOPES = ((0, 1), (1, 3), (1, 2), (1, 1))     # tan θ = 分子/分母

Z_WATER, Z_LAND = -2.0, 0.0   # 川・海の床と、陸の地盤の標高 (m)
CREST = 2.0                   # 堤防・海岸堤防の天端の標高 (m)。param_over_*.txt の seawall0 と対
H1 = 0.5                      # 天端から測った川・海の水位 (m)。破堤の区画では陸の地盤から測る
HLEV = 0.30                   # 畦畔の高さ (m)。param_over_*.txt の pd_hlev と対
H1_PD = 0.05                  # 畦畔の天端から測った、水のある区画の水位 (m)
GAPS = ((1, 7), (2, 14), (4, 22))             # 破堤口: (サイトの数, 真ん中の行)
STRIPS = (1, 2, 3)            # ends: 帯の行の数

N_HOLD = 41                   # hold: 行の数
H_LEAK = 1.0                  # leak: ためる水の深さ (m)
CR_SUB, H_SUB, D_SUB = 1.0, 5.0, 0.5          # sub: 天端の標高、海の水位、陸の水位の上乗せ (m)
NX_SUB = 21                   # sub: 列の数。壁は列 NX_SUB//2 の右
E_DRAIN = (0.5, 1.0)          # drain: 川・海と陸の水位 (m)。陸の水深は 1 m
E_RST = 1.2                   # restart: 川の初めの水位 (m)。param_restart_breach.txt
UP_RST, T_RST = 3.0, (5.0, 20.0, 40.0, 55.0)  # restart: 河床を上げる高さ (m) と、上げ始め・上げ終わり・戻し始め・戻し終わり (s)
N_EDGE = 12                   # edge・flow: 壁に沿う向きのセルの数
E_FLOW = 1.0                  # flow: 初めの水位 (m)。天端の 1 m 下
NC_OPEN = 15                  # flow: 壁のない区画の、またぐ向きのセルの数


def honma(h):
    """本間の式(完全越流)の単位幅流量 (m²/s)。"""
    return MU * h * math.sqrt(2.0 * G * h)


def fall(h):
    """水深 h から自由に落ちる限界流の単位幅流量 (m²/s)。強制排水(mode = 2)の式。"""
    return math.sqrt(8.0 / 27.0 * G) * h**1.5


def shift(t, a):
    """a 行目の壁の位置(列)。tan θ = t[0]/t[1] の階段。"""
    return a * t[0] // t[1]


class Panel:
    """壁に沿う向き a(0〜na-1)と、またぐ向き c の区画。turn = True は行と列を入れ替えて置く。"""

    def __init__(self, kind, t, na, turn=False, low=False):
        self.kind, self.t, self.na, self.turn, self.low = kind, t, na, turn, low
        self.nc = shift(t, na - 1) + 2 * MARGIN + (1 if kind in ("one8", "one4", "leak") else 0)
        if kind == "sub":
            self.nc = NX_SUB
        if kind in ("riv3", "sea3"):
            self.nc += 3
        if kind == "open":
            self.nc = NC_OPEN
        self.nx, self.ny = (na, self.nc) if turn else (self.nc, na)
        self.i0 = 0                             # 区画の左端の列(grid_of が決める)

    def on(self, a):
        """計算する行か(ends は 1・2・3 行の帯だけ)。"""
        if self.kind != "ends":
            return True
        s = 0
        for n in STRIPS:
            if s <= a < s + n:
                return True
            s += n + 1
        return False

    def water(self, a, c):
        """川・海(ridge では水のある区画)のセルか。"""
        w = MARGIN + shift(self.t, a)
        if self.kind == "sub":
            return c <= NX_SUB // 2
        if self.kind in ("one8", "leak"):
            return c == w
        if self.kind in ("riv3", "sea3"):       # 幅 3 セルの水路
            return w <= c < w + 3
        if self.kind == "open":
            return True
        if self.kind == "one4":                 # 角の先のセルを足して、辺でつなぐ
            return c == w or (a + 1 < self.na and w < c <= MARGIN + shift(self.t, a + 1))
        return c < w

    def cell(self, a, c):
        """全体の格子の (列, 行)。0 始まり。"""
        return (self.i0 + a, c) if self.turn else (self.i0 + c, a)

    def length(self, n):
        """n 行分の壁の長さ (m)。"""
        return n * DX * math.hypot(1.0, self.t[0] / self.t[1])


def grid_of(panels):
    """区画を 1 列おきに横へ並べる。全体の列の数を返す。"""
    i = 0
    for p in panels:
        p.i0 = i
        i += p.nx + 1
    return i - 1


OVER = [Panel(k, t, NY) for k in ("wide", "one8", "one4", "sea", "ridge") for t in SLOPES
        if not (k == "one4" and t[0] == 0)]
OVER += [Panel("gap", t, NY) for t in (SLOPES[0], SLOPES[2], SLOPES[3])]
OVER += [Panel("ends", SLOPES[0], sum(STRIPS) + len(STRIPS) - 1)]
OVER += [Panel(k, t, NY, True) for k, t in (("wide", SLOPES[0]), ("wide", SLOPES[2]), ("sea", SLOPES[2]),
                                            ("ridge", SLOPES[2]))]
OVER += [Panel("ends", SLOPES[0], sum(STRIPS) + len(STRIPS) - 1, True)]
HOLD = [Panel("leak", t, N_HOLD) for t in SLOPES] + [Panel("sub", SLOPES[0], N_HOLD)]
DRAIN = [Panel(k, t, NY) for t in SLOPES for k in ("wide", "sea", "none")]
RESTART = [Panel("one8", SLOPES[2], NY)]
EDGE = [Panel(k, SLOPES[0], N_EDGE) for k in ("wide", "one8", "sea")]
EDGE += [Panel(k, t, N_EDGE, low=True) for k in ("wide", "one8", "sea") for t in SLOPES]
FLOW = [Panel(k, SLOPES[0], N_EDGE) for k in ("one8", "riv3", "sea3", "open")]
NX_OVER, NX_HOLD, NX_DRAIN, NX_RST = grid_of(OVER), grid_of(HOLD), grid_of(DRAIN), grid_of(RESTART)
NX_EDGE, NX_FLOW = grid_of(EDGE), grid_of(FLOW)


def gap_sites(p):
    """破堤の区画のサイト。[(サイトの数, [((川のセル), (陸のセル)), …]), …](セルは (a, c))。

    階段の壁の軸の辺を、壁に沿う順に並べて、真ん中の行に近い方から続く n 本を取る。
    """
    faces = []
    for a in range(p.na):
        for c in range(p.nc):
            if not p.water(a, c):
                continue
            for da, dc in ((0, 1), (1, 0), (-1, 0)):
                if 0 <= a + da < p.na and c + dc < p.nc and not p.water(a + da, c + dc):
                    s = (a + da / 2) * p.t[1] + (c + dc / 2) * p.t[0]      # 壁に沿う位置(順番だけに使う)
                    faces.append((s, a + da / 2, (a, c), (a + da, c + dc)))
    faces.sort()
    out = []
    for n, mid in GAPS:
        k = min(range(len(faces)), key=lambda q: abs(faces[q][1] - mid))
        k0 = k - (n - 1) // 2
        out.append((n, [f[2:] for f in faces[k0:k0 + n]]))
    return out


# ---- 書き出し ----
def write(path, rows, f="%.4f"):
    with open(path, "w") as fp:
        for r in rows:
            fp.write(" ".join(f % v for v in r) + "\n")


def fill(panels, nx, ny, put):
    """put(p, a, c) → {名前: 値} を全体の格子に並べる。書かれないセルは領域外(mask = 0)。"""
    names = ("z", "eta", "mask", "rw", "ssw", "plot")
    v = {n: [[0.0 if n in ("z", "eta") else 0] * nx for _ in range(ny)] for n in names}
    for p in panels:
        for a in range(p.na):
            if not p.on(a):
                continue
            for c in range(p.nc):
                i, j = p.cell(a, c)
                v["mask"][j][i] = 1
                for n, x in put(p, a, c).items():
                    v[n][j][i] = x
    return v


def dump(d, v, names):
    for n in names:
        write(os.path.join(d, n + ".txt"), v[n], "%.4f" if n in ("z", "eta") else "%d")


def put_over(p, a, c):
    w = p.water(a, c)
    if p.kind == "ridge":
        edge = a in (0, p.na - 1) or c in (0, p.nc - 1)           # 区画の外周は水田でないセル
        return dict(z=0.0, eta=HLEV + H1_PD if w and not edge else 0.0, plot=0 if edge else (1 if w else 2))
    eta = (Z_LAND if p.kind == "gap" else CREST) + H1
    r = dict(z=Z_WATER if w else Z_LAND, eta=eta if w else Z_LAND)
    r["ssw" if p.kind == "sea" else "rw"] = 1 if w else 0
    return r


def put_hold(p, a, c):
    w = p.water(a, c)
    if p.kind == "sub":
        return dict(z=Z_WATER if w else Z_LAND, eta=H_SUB + (0.0 if w else D_SUB), ssw=1 if w else 0)
    left = c < MARGIN + shift(p.t, a)                             # 水をためる側
    return dict(z=Z_WATER if w else Z_LAND, eta=H_LEAK if left else (Z_WATER + 1.0 if w else Z_LAND), rw=1 if w else 0)


def put_drain(p, a, c):
    w = p.water(a, c)
    return dict(z=Z_WATER if w else Z_LAND, eta=E_DRAIN[0 if w else 1], rw=1 if w and p.kind == "wide" else 0,
                ssw=1 if w and p.kind == "sea" else 0)


def put_restart(p, a, c):
    w = p.water(a, c)
    return dict(z=Z_WATER if w else Z_LAND, eta=E_RST if w else Z_LAND, rw=1 if w else 0)


def put_edge(p, a, c):
    w = p.water(a, c)
    r = dict(z=Z_WATER if w else Z_LAND, eta=CREST + (-H1 if p.low else H1) if w else Z_LAND)
    r["ssw" if p.kind == "sea" else "rw"] = 1 if w else 0
    return r


def put_flow(p, a, c):
    w = p.water(a, c)
    return dict(z=Z_WATER if w else Z_LAND, eta=E_FLOW if w else Z_LAND, rw=1 if w and p.kind in ("one8", "riv3") else 0,
                ssw=1 if w and p.kind == "sea3" else 0)


def write_motion(d, rw):
    """restart の規定底面運動: 川のセルの河床を UP_RST だけ上げて、元に戻す。"""
    write(os.path.join(d, "up0.txt"), [[0.0] * len(r) for r in rw])
    write(os.path.join(d, "up1.txt"), [[UP_RST * v for v in r] for r in rw])
    with open(os.path.join(d, "motion.txt"), "w") as fp:
        for t, k in zip(T_RST, (0, 1, 1, 0)):
            fp.write("%.1f up%d.txt\n" % (t, k))


def write_channel(path, mode=0):
    """over の河道の設定: 堤防の天端と水理(mode。1 = 逆止弁)と、破堤のサイト(計算の始めから、陸の地盤まで開いている)。
    破堤口は f_br_flow = 0(陸の地盤を底にした堰の式)にする。静止した水から 10 ステップだけ計算して式の流量を測るので、
    運動方程式で加速していく既定の 1 では測れない(1 の検定は test/breachflow)。"""
    k = 0
    with open(path, "w") as fp:
        fp.write("&list_channel\n  bank0 = %.1f\n  f_bank_datum = 2\n%s/\n\n&list_channel_breach\n  f_br_flow = 0\n"
                 % (CREST, "  f_bank_mode = %d\n" % mode if mode else ""))
        for p in OVER:
            if p.kind != "gap":
                continue
            for _, s in gap_sites(p):
                for w, l in s:
                    k += 1
                    (ic, jc), (il, jl) = p.cell(*w), p.cell(*l)
                    fp.write("  br_cell(:,%d) = %d, %d, %d, %d\n  br_series(:,1,%d) = 0.0, 0.0\n"
                             % (k, ic + 1, jc + 1, il + 1, jl + 1, k))
        fp.write("/\n")


def check_params():
    """param_*.txt の格子がこの幾何と合っているか。"""
    want = {"over": (NX_OVER, NY), "hold": (NX_HOLD, N_HOLD), "drain": (NX_DRAIN, NY), "restart": (NX_RST, NY),
            "edge": (NX_EDGE, N_EDGE), "flow": (NX_FLOW, N_EDGE)}
    ok = True
    for f in sorted(os.listdir(HERE)):
        if not (f.startswith("param_") and f.endswith(".txt")):
            continue
        v = {}
        for line in open(os.path.join(HERE, f), encoding="utf-8"):
            s = line.split("!")[0].split("=")
            if len(s) == 2 and s[0].strip() in ("nx", "ny", "dx"):
                v[s[0].strip()] = float(s[1])
        w = want[f[len("param_"):-4].split("_")[0]]
        if f[:-4].endswith("_we"):                          # 行と列を入れ替えた格子
            w = w[::-1]
        if (v["nx"], v["ny"]) != w or v["dx"] != DX:
            print("make_wallflow: %s: the grid %s does not match the geometry %s" % (f, v, w), file=sys.stderr)
            ok = False
    return ok


def main():
    for name, panels, nx, ny, put, files in (
            ("over", OVER, NX_OVER, NY, put_over, ("z", "eta", "mask", "rw", "ssw", "plot")),
            ("hold", HOLD, NX_HOLD, N_HOLD, put_hold, ("z", "eta", "mask", "rw", "ssw")),
            ("drain", DRAIN, NX_DRAIN, NY, put_drain, ("z", "eta", "mask", "rw", "ssw")),
            ("restart", RESTART, NX_RST, NY, put_restart, ("z", "eta", "rw")),
            ("edge_ns", EDGE, NX_EDGE, N_EDGE, put_edge, ("z", "eta", "mask", "rw", "ssw")),
            ("edge_we", EDGE, NX_EDGE, N_EDGE, put_edge, ("z", "eta", "mask", "rw", "ssw")),
            ("flow_ns", FLOW, NX_FLOW, N_EDGE, put_flow, ("z", "eta", "mask", "rw", "ssw")),
            ("flow_we", FLOW, NX_FLOW, N_EDGE, put_flow, ("z", "eta", "mask", "rw", "ssw"))):
        d = os.path.join(HERE, "data_" + name)
        os.makedirs(d, exist_ok=True)
        v = fill(panels, nx, ny, put)
        if name.endswith("_we"):                            # 行と列を入れ替える
            v = {k: [list(r) for r in zip(*x)] for k, x in v.items()}
        dump(d, v, files)
        if name == "restart":
            write_motion(d, v["rw"])
    write_channel(os.path.join(HERE, "data_over", "channel.txt"))
    write_channel(os.path.join(HERE, "data_over", "channel_flap.txt"), 1)
    return 0 if check_params() else 1


if __name__ == "__main__":
    sys.exit(main())
