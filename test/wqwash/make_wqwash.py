#!/usr/bin/env python3
"""test/wqwash の入力の生成と、幾何・条件の定数(Check_wqwash.py・Fig.py と共有する。標準ライブラリだけ)。

  python3 make_wqwash.py      data_wqwash/ に、地形・初期プール・蓄積レートの分布と、水位を規定するセルを書く

ラスタは北端の行が先頭の空白区切り。どのケースも、地形は平らか、一方向に一定の勾配で傾く。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data_wqwash")

FRAC = (0.12, 0.88)              # 成分の割合 wq_pool_frac(2 成分のケースに共通)
ZONES = (0.0, 100.0, 300.0)      # 初期プール (kg/ha)。rain・shear の 3 つの区域

# --- rain・rain1: 南へ傾いた舗装の面に降る、強さの変わる雨(流出は南の辺から) ---
#   p は (その値を使い始めるステップの終わりの時刻 (s), 雨の強さ (mm/h))。param_rain.txt の prval と対
RAIN = dict(nx=18, ny=24, dx=5.0, slope=0.005, p=((0.0, 60.0), (660.0, 20.0), (1260.0, 100.0)), dt=1.0,
            kr=(500.0, 60.0), kr1=60.0, tt=1800.0, dt_file=300.0)

# --- shear: 東へ流れる 2 本の水路の等流(北の水路は限界を超え、南の水路は超えない) ---
SHEAR = dict(nx=40, ny=9, dx=10.0, slope=0.001, rn=0.03, h=(1.0, 0.3), rows=((0, 4), (5, 9)), cols=(10, 30),
             kf=(2.0e-3, 2.0e-4), tauc=4.0, gg=9.8, t0=1200.0, tt=3600.0)

# --- build・buildlin: 雨のない日が続く間の蓄積(上限つき、上限なし) ---
BUILD = dict(nx=12, ny=8, dx=10.0, b0=(0.0, 20.0, 80.0), rate=(5.0, 10.0), bmax=50.0, rate1=5.0, day_file=2.0, nfile=10)

# --- settle: 静かな水の中の沈降がプールに戻り、雨で洗い出される(減衰つき) ---
SETTLE = dict(nx=10, ny=8, dx=10.0, h=0.5, c0=100.0, vs=2.0, thalf=2.0, dt=10.0, tt=86400.0,
              p=((0.0, 0.0), (43260.0, 10.0)), kr=(500.0, 60.0))


def rate_at(p, t):
    """終わりの時刻 t (s) のステップが使う雨の強さ (m/s)。"""
    return [v for t0, v in p if t0 <= t][-1] / 3.6e6


def rain_depth(p, t, dt):
    """時刻 t (s) までの積算の雨量 (m)。雨の強さは、1 分ごとに、そのステップの終わりの時刻の値に変わる。"""
    ends = [t0 for t0, _ in p[1:]] + [float("inf")]
    r, t1 = 0.0, 0.0
    for (_, v), te in zip(p, ends):
        t2 = min(t, te - dt)               # te で終わるステップからは次の値
        if t2 > t1:
            r += v / 3.6e6 * (t2 - t1)
            t1 = t2
    return r


def zones(nx, vals):
    """列を 3 等分した区域の値(西から順)。"""
    return [vals[3 * i // nx] for i in range(nx)]


def shear_cols(c):
    """shear の列ごとの初期プール。両端の水位を規定するセルの近くを避け、cols の範囲だけに置く。"""
    i0, i1 = c["cols"]
    return [ZONES[2] if i0 <= i < i1 else 0.0 for i in range(c["nx"])]


def write(name, rows, fmt="%g"):
    with open(os.path.join(D, name), "w") as f:
        for r in rows:
            f.write(" ".join(fmt % v for v in r) + "\n")


def main():
    os.makedirs(D, exist_ok=True)
    c = RAIN
    write("z_rain.txt", [[c["slope"] * c["dx"] * (c["ny"] - 1 - j)] * c["nx"] for j in range(c["ny"])], "%.4f")
    write("b0_rain.txt", [zones(c["nx"], ZONES)] * c["ny"])
    for tag, f in zip("ab", FRAC):                             # raina・rainb: 成分ごとに別の計算にするとき
        write("b0_rain%s.txt" % tag, [zones(c["nx"], [f * v for v in ZONES])] * c["ny"])
    c = SHEAR
    wall = [2.0] * c["nx"]                                     # 2 本の水路を分ける乾いた高まり
    plane = [c["slope"] * c["dx"] * (c["nx"] - 1 - i) for i in range(c["nx"])]
    dry = c["rows"][0][1]
    write("z_shear.txt", [wall if j == dry else plane for j in range(c["ny"])], "%.4f")
    write("b0_shear.txt", [[0.0] * c["nx"] if j == dry else shear_cols(c) for j in range(c["ny"])])
    hrow = [c["h"][0] if j < dry else c["h"][1] if j > dry else 0.0 for j in range(c["ny"])]
    write("h_shear.txt", [[h] * c["nx"] for h in hrow])
    for k, (r0, r1) in enumerate(c["rows"]):                   # 水路 k の上流端(列 1)と下流端(列 nx)のセル
        write("up%d.txt" % (k + 1), [(1, j + 1) for j in range(r0, r1)], "%d")
        write("down%d.txt" % (k + 1), [(c["nx"], j + 1) for j in range(r0, r1)], "%d")
    c = BUILD
    write("b0_build.txt", [zones(c["nx"], c["b0"])] * c["ny"])
    write("rate_build.txt", [[c["rate"][2 * j // c["ny"]]] * c["nx"] for j in range(c["ny"])])
    print("wrote", len(os.listdir(D)), "files in data_wqwash/")


if __name__ == "__main__":
    main()
