#!/usr/bin/env python3
"""drifting_ships: 湾の模型に浮かべた船の群れを、津波で流す実験(許ほか 2015)の入力と設定を作る

  python3 make_init.py                 RUNS・SENS のすべてのケースの入力(input/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: 1_fleet 2_start)

ケース名は <実験のケース>_<中身>[_<印>]。
  実験のケース  1 = 岸側の水深 5.5 cm(CASE-1。座礁しない)、2 = 0 cm(CASE-2。座礁する)
  中身          fleet   実験と同じ 9 隻の組を、湾に不規則に置いた 120 回(実験の 30 回の 4 組分)
                start   論文の図-4 から読んだ、実験の出発点(CASE-1 は 62、CASE-2 は 43)。船の種類と向きは分からないので、
                        9 種類 × 2 通りの向きの 18 通りずつ
                place   防波堤の背後・湾の中央・その反対側に 1 隻ずつ置き、位置を半径 0.30 m の円の中で、向きを全方向に振った
                        200 回(drift_ships.py の --trials)
                force   fleet の初めの 30 回を、力の式と係数を変えた 6 通りで
                ships   fleet の初めの 30 回と、start のすべてを、1 回の流れに載せる(下の印と組み合わせて、感度を見る)
                debrisA, debrisB, debrisC   fleet と同じ位置に、船の代わりに瓦礫を置き、ENCflow の瓦礫モデルで流す
                        (出発した領域 A・B・C ごとに 1 回ずつ)
                drifters   place と同じ 3 つの円から、ENCflow の漂流物の機能(fn_drifters)で、1 隻の行き先の確率の地図を出す
                        (広がり 3 通り × 3 つの円の 9 群を、1 回の計算で)
  印            _dx8・_dx2 = 格子 8 cm・2 cm、_t20 = 造波板の周期 20 秒、_start = 瓦礫を、図-4 の 3 つの円の出発点に置く
param.txt は注釈付きの雛形で、param_<ケース>.txt は、行を差し替えて書く。

座標: x は造波板からの距離(東 = 岸の向き)、y は水槽の、防波堤のある側の端からの距離(北 = 防波堤と反対の向き)。論文の座標(奥の
水路の入口の中央が原点)に (7.36, 3.685) を足した値。

入力の作り方(README の「入力の作り方」):
  地形     論文の図-1 の寸法。防波堤の厚さは、図に寸法がないので、図の描き方から 0.10 m とした。
  造波     造波板の動きは、論文に書かれていない。変位 ξ = ξ0 sin(2πt/T) の 1 周期(始めと終わりの 2 秒はなめらかに立ち上げる)で動く
           とし、流量(板の速さ × 静水深)を、板に接する 1 列のセルへ湧き出し・吸い込みで与える。T・ξ0 と立ち上げの時間は、CASE-1 の
           沖の水位(P2)の初めの 30 秒に合うように選んだ値。1 周期の後は壁。
  船       寸法・質量・喫水は論文の表-1。床の摩擦係数は、著者の計算と同じ 0.2。
  壁       湾の側壁と防波堤は、船を止める四角(walls.csv)と、水を止めるマスクの両方で与える。
"""
import csv
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_heo")
sys.path.insert(0, os.path.join(HERE, "..", "..", "bmi", "python"))
import drift_bodies as D                                   # noqa: E402  出発点の重なりを調べる(contact・rectangle)

# ---- 水槽(論文の図-1。縮尺 1/100。単位 m)
SLOPE, TOE, MOUTH, END = 3.82, 5.54, 7.36, 9.18           # 1/3 の斜面の始まり、1/100 の斜面の先(湾の入口)、奥の水路の入口、奥の壁
WIDTH, SIDE = 7.0, (0.58, 6.42)                           # 造波板の前の幅と、狭くなった所の側壁
NARROW = (2.57, 3.02)                                      # 幅が狭くなり始める所と、終わる所
INNER = (2.81, 4.56)                                       # 奥の水路の両側の壁。防波堤の先端は INNER[0]
WATER, THICK = TOE - 0.56, 0.10                           # 防波堤の岸側の面の x と、厚さ(仮定)
BED_TOE, BED_END = 0.625 - 0.0364, 0.625                  # 1/100 の斜面の先と奥の床の高さ
LEVEL = {1: 0.625 + 0.055, 2: 0.625}                      # 静水面(CASE-1・CASE-2)
POINTS = (("P2", 4.23, 3.685), ("P7", 8.41, 3.685), ("P6", 5.98, 2.185))   # 計測点
# ---- 造波板: 周期 T (s)、変位の振幅 (m)、立ち上げと終わりをなめらかにする時間 (s)
PADDLE = dict(period=22.0, stroke=0.142, ramp=2.0)
T20 = dict(period=20.0, stroke=0.119, ramp=2.0)           # 論文の波の周期のまま。振幅は同じように P2 に合わせた
G, NX_M = 9.8, 9.2                                        # 重力加速度、計算領域の長さ (m)
MU = 0.2                                                   # 床の摩擦係数(論文)
TRIALS, SETS = 30, 4                                      # 実験の回数と、fleet で計算する組の数
PLACES = (("A", 6.39, 2.15), ("B", 7.12, 3.71), ("C", 6.35, 5.09))         # 図-4 の出発点の、領域ごとの平均の位置
RADIUS = 0.30                                              # 出発点の散らばりと同じほどの円の半径
COVER = 1.0e-4                                             # 船を止める四角の面を、壁の線から水の側へ出す長さ (m)
VARIANTS = {"base": {}, "box": dict(kind="box"), "drag": dict(f_drag=0.5), "mass": dict(f_mass=2.0), "mu": dict(mu=0.3), "alone": {}}

RUNS = [f"{c}_{w}" for w in ("fleet", "start", "place") for c in (1, 2)]
DEBRIS = [f"{c}_debris{k}{t}" for t in ("", "_start") for c in (1, 2) for k in "ABC"]
DRIFTERS = [f"{c}_drifters" for c in (1, 2)]
SPREAD = (20, 2, 50)                                       # 漂流物の広がりの係数(摩擦速度 × 水深の倍数)。初めの 20 が既定
SENS = [f"{c}_{w}" for w in ("force", "ships_dx8", "ships_t20", "ships_dx2") for c in (1, 2)]


def read_csv(name):
    """data_heo/ の CSV(# の行を飛ばす)を、行の辞書の並びで返す(数に読める値は数にする)"""
    def value(s):
        try:
            return float(s)
        except ValueError:
            return s
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return [{k: value(v) for k, v in r.items()} for r in csv.DictReader(ln for ln in f if not ln.startswith("#"))]


SHIPS = [dict(no=int(r["no"]), kind=r["kind"], length=r["length"] / 1000, width=r["width"] / 1000, mass=r["mass"] / 1000, draft=r["draft"] / 1000)
         for r in read_csv("ships.csv")]


def parse_case(name):
    """ケース名から (実験のケース, 中身, 印) を返す"""
    m = re.fullmatch(r"([12])_(fleet|start|place|force|ships|drifters|debris[ABC])(?:_(dx8|dx2|t20|start))?", name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    return int(m.group(1)), m.group(2), m.group(3) or ""


def zone(y):
    """出発した領域。A = 防波堤の背後、B = 湾の中央、C = その反対側"""
    return "A" if y < INNER[0] else "B" if y < INNER[1] else "C"


# ---------------------------------------------------------------- 水槽と造波
def shore(x):
    """x での、両側の壁の y"""
    corner = (0.0, *NARROW, TOE, MOUTH, END)
    return (np.interp(x, corner, (0.0, 0.0, SIDE[0], SIDE[0], INNER[0], INNER[0])),
            np.interp(x, corner, (WIDTH, WIDTH, SIDE[1], SIDE[1], INNER[1], INNER[1])))


def basin(dx):
    """床の高さと、水のある所(行 0 = 南)"""
    X, Y = np.meshgrid((np.arange(round(NX_M / dx)) + 0.5) * dx, (np.arange(round(WIDTH / dx)) + 0.5) * dx)
    lo, hi = shore(X)
    wall = (X > WATER - THICK) & (X < WATER) & (Y < INNER[0])
    return np.interp(X, (0.0, SLOPE, TOE, END), (0.0, 0.0, BED_TOE, BED_END)), (Y > lo) & (Y < hi) & (X < END) & ~wall


def paddle(case, period, stroke, ramp):
    """造波板が押し出す、幅 1 m あたりの流量の時系列 (t, q)。1 周期の合計は 0"""
    t = np.arange(0.0, period + 1e-9, 0.05)
    w = 2.0 * math.pi / period
    soft = np.clip(np.minimum(t, period - t) / ramp, 0.0, 1.0)
    q = LEVEL[case] * stroke * w * np.cos(w * t) * soft
    return t, q - soft * q.sum() / soft.sum()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def write_basin(case, tag):
    """地形・マスク・造波・計測点を input/tank<ケース>[_<印>]/ に書き、フォルダの名前と格子を返す"""
    dx = {"dx8": 0.08, "dx2": 0.02}.get(tag, 0.04)
    name = f"tank{case}" + (f"_{tag}" if tag in ("dx8", "dx2", "t20") else "")
    ddir = os.path.join(HERE, "input", name)
    z, m = basin(dx)
    ny, nx = z.shape
    write(os.path.join(ddir, "z.txt"), "".join(" ".join("%.5f" % q for q in row) + "\n" for row in z[::-1]))
    write(os.path.join(ddir, "mask.txt"), "".join(" ".join("%d" % q for q in row) + "\n" for row in m[::-1]))
    cells = [j + 1 for j in range(ny) if m[::-1][j, 0]]
    write(os.path.join(ddir, "paddle.txt"), "".join("1 %d\n" % j for j in cells))
    t, q = paddle(case, **(T20 if tag == "t20" else PADDLE))
    rows = ["%.8f %.8f\n" % p for p in zip(t / 60.0, q * len(cells) * dx)] + ["%.8f 0\n10 0\n" % ((t[-1] + 0.001) / 60.0)]
    write(os.path.join(ddir, "q_paddle.txt"), "".join(rows))
    write(os.path.join(ddir, "record.txt"), "&list_record\n  pbxytype = 1\n"
          + "".join("  pbxy(:,%d) = %g, %g    ! %s\n" % (k, x, y, p) for k, (p, x, y) in enumerate(POINTS, 1)) + "/\n")
    return name, nx, ny, dx


# ---------------------------------------------------------------- 船と壁
def walls(cover=0.0):
    """船を止める四角。湾の側壁・奥の壁・造波板は、水の外の側に厚さ 0.5 m を持たせる。

    cover > 0 では、面を水の側へ cover (m) だけ出し、内側へ折れる角の外のすき間も、両端を延ばしてふさぐ。壁に沿う乾いたセルの中心が、
    どれも四角の中に入る(入らないと、壁に接した船が、その乾いたセルの床に乗っていると数えられ、摩擦で止まる)
    """
    thick, lo, hi = 0.5, *SIDE
    ring = [(0.0, WIDTH), (NARROW[0], WIDTH), (NARROW[1], hi), (TOE, hi), (MOUTH, INNER[1]), (END, INNER[1]), (END, INNER[0]), (MOUTH, INNER[0]), (TOE, lo),
            (NARROW[1], lo), (NARROW[0], 0.0), (0.0, 0.0)]
    way = [math.atan2(q[1] - p[1], q[0] - p[0]) for p, q in zip(ring, ring[1:] + ring[:1])]     # 水を右に見て回る、壁の向き
    # 角ごとの、延ばす長さ。右(水の側)へ折れる角だけ
    more = [thick * math.tan(max(0.0, (a - b + math.pi) % (2.0 * math.pi) - math.pi) / 2.0) if cover else 0.0 for a, b in zip([way[-1]] + way, way)]
    out = []
    for (x0, y0), (x1, y1), a, m0, m1 in zip(ring, ring[1:] + ring[:1], way, more, more[1:] + more[:1]):
        c, s = math.cos(a), math.sin(a)
        u, v = (m1 - m0) / 2.0, (thick - cover) / 2.0     # 線の中央から、壁の向きと、その左(水の外)へのずれ
        out.append(dict(x=(x0 + x1) / 2 + c * u - s * v, y=(y0 + y1) / 2 + s * u + c * v, angle=math.degrees(a), length=math.hypot(x1 - x0, y1 - y0) + m0 + m1, width=thick + cover))
    return out + [dict(x=WATER - THICK / 2, y=(lo + INNER[0]) / 2, angle=0.0, length=THICK + 2 * cover, width=INNER[0] - lo + 2 * cover)]


def free(b, taken):
    """物体 b が、すでに置いた四角の並び taken に重ならないか"""
    return all(D.contact(D.rectangle(b), q, 0.0) is None for q in taken)


def fleet(trials, seed=1):
    """実験と同じ 9 隻の組を、船を置いた範囲(防波堤の岸側の面から奥の水路の入口まで)に、一様な乱数で trials 回置く"""
    rng = np.random.RandomState(seed)                     # numpy の版が変わっても、同じ種なら同じ数が並ぶ
    still = [D.rectangle(w) for w in walls()] + [(MOUTH + 0.5, 3.5, 1.0, 0.0, 0.5, 3.5), (WATER - 0.5, 3.5, 1.0, 0.0, 0.5, 3.5)]
    out = []
    for k in range(1, trials + 1):
        taken = list(still)
        for s in SHIPS:
            while True:
                b = dict(s, x=rng.uniform(WATER, MOUTH), y=rng.uniform(*SIDE), angle=rng.uniform(0.0, 360.0), group=k, name=f"{s['no']}/{k}")
                lo, hi = shore(b["x"])
                if lo < b["y"] < hi and free(b, taken):
                    break
            taken.append(D.rectangle(b))
            out.append(b)
    return out


def starts(case, seed=2):
    """図-4 の出発点ごとに、9 種類の船を、乱数で選んだ向きで 2 回ずつ。どの 1 隻も、ほかの船とはぶつからない(回の番号が違う)。
    壁に近くて、どの向きでも置けない種類は除く"""
    rng = np.random.RandomState(seed)
    still = [D.rectangle(w) for w in walls()]
    out = []
    for n, r in enumerate(q for q in read_csv("tracks.csv") if q["case"] == case):
        for k in range(18):
            s = SHIPS[k % 9]
            for _ in range(1000):
                b = dict(s, x=r["x0"], y=r["y0"], angle=rng.uniform(0.0, 360.0), group=len(out) + 1, name=f"{r['area']}{n + 1}/{k + 1}")
                if free(b, still):
                    out.append(b)
                    break
    return out


def variants(ships):
    """fleet の初めの 30 回を、力の式と係数を変えて並べる。alone は、船どうしがぶつからない(1 隻ずつ別の回)"""
    out = []
    for i, (name, change) in enumerate(VARIANTS.items()):
        for n, b in enumerate(ships):
            out.append({**b, **change, "name": f"{name}-{b['name']}", "group": 1000 * (i + 1) + (n if name == "alone" else b["group"])})
    return out


def table(rows, keys):
    show = lambda v: v if isinstance(v, str) else "%.10g" % round(v, 6)   # noqa: E731
    return ",".join(keys) + "\n" + "".join(",".join("" if r.get(k) is None else show(r[k]) for k in keys) + "\n" for r in rows)


BASE = ("name", "x", "y", "angle", "length", "width", "mass", "draft", "mu")


def write_ships(name, case, what, tag):
    """船(ships.csv)と壁(walls.csv)を input/<ケース>/ に書く"""
    ddir = os.path.join(HERE, "input", name)
    write(os.path.join(ddir, "walls.csv"), table(walls(COVER), ("x", "y", "angle", "length", "width")))
    if what == "place":
        s = SHIPS[1]                                      # 漁船。向きは分からないとし、係数も ±20 % 振る
        rows = [dict(s, name=k, x=x, y=y, angle=0.0, mu=MU, spread=RADIUS, turn=180.0, vary=0.2) for k, x, y in PLACES]
        keys = BASE + ("spread", "turn", "vary")
    elif what == "force":
        rows, keys = variants(fleet(TRIALS)), BASE + ("group", "kind", "f_drag", "f_mass")
        rows = [{**r, "kind": r["kind"] if r["kind"] == "box" else "ship"} for r in rows]
    else:
        rows, keys = [], BASE + ("group",)
        if what in ("fleet", "ships"):
            rows += fleet(TRIALS * SETS if what == "fleet" else TRIALS)
        if what in ("start", "ships"):                    # 回の番号は、fleet と重ならないようにずらす
            rows += [{**r, "group": r["group"] + (1000 if what == "ships" else 0)} for r in starts(case)]
    write(os.path.join(ddir, "ships.csv"), table([{"mu": MU, **r} for r in rows], keys))
    return len(rows)


# ---------------------------------------------------------------- 瓦礫モデル
def write_stock(name, dx, ships):
    """瓦礫を、船が水面を占める面に広げて置いた量 (m3/m2) を input/<ケース>/stock.txt に書く。1 隻につき 1e-4 m3(share があれば、その割合)"""
    _, m = basin(dx)
    ny, nx = m.shape
    sub, total = 8, np.zeros(m.shape)                     # セルを 8 × 8 に分けて、船の面積を数える
    for b in ships:
        u, v = np.meshgrid(*((np.arange(q) + 0.5) / q - 0.5 for q in (math.ceil(b["length"] / dx * sub), math.ceil(b["width"] / dx * sub))))
        c, s = math.cos(math.radians(b["angle"])), math.sin(math.radians(b["angle"]))
        i = ((b["x"] + c * u * b["length"] - s * v * b["width"]) / dx).astype(int)
        j = ((b["y"] + s * u * b["length"] + c * v * b["width"]) / dx).astype(int)
        one = np.zeros(m.shape)
        np.add.at(one, (j, i), 1.0)
        one[~m] = 0.0                                     # 階段状の壁に掛かる分は、残りに配る
        total += 1.0e-4 * b.get("share", 1.0) * one / one.sum() / dx ** 2
    write(os.path.join(HERE, "input", name, "stock.txt"), "".join(" ".join("%.6e" % q for q in row) + "\n" for row in total[::-1]))


DEBRIS_LIST = """
&list_bldgdebris            ! 瓦礫モデル。置いた量(1 隻 = 1e-4 m3)を初めにすべて浮かべ、水と同じ速さで流す
  fn_bdstock = 'stock.txt'
  bd_dlog = 0.02            ! 円柱の直径 (m)。比重 0.5 で喫水 1 cm(船の喫水 1.0〜1.5 cm と同じほど)
  bd_sg = 0.5
  f_bdcrit = 1
  bd_hcrit = 0.01           ! 初めの 1 ステップで、すべて浮かべる(水深がこれより深い所)
  bd_wdes = 1000
  bd_wstop = 10             ! 水深が喫水より浅くなったら、すぐに止まる
  bd_vstop = 0
  bd_wfloat = 10            ! 水深が喫水の 1.05 倍を超えたら、すぐにまた浮く
  bd_rfloat = 1.05
  bd_vfloat = 0
  f_bdgv = 0
/
"""


# ---------------------------------------------------------------- 漂流物の行き先の確率
def write_zones(name, dx):
    """区域の番号(1 = 防波堤の線より沖、2 = 湾、3 = 奥の水路)を input/<ケース>/zone.txt に書く"""
    _, m = basin(dx)
    x = (np.arange(m.shape[1]) + 0.5) * dx
    zone_no = np.where(x < WATER, 1, np.where(x > MOUTH, 3, 2)) * m
    write(os.path.join(HERE, "input", name, "zone.txt"), "".join(" ".join("%d" % q for q in row) + "\n" for row in zone_no[::-1]))


def drifters_list(name):
    """&list_drifters。群は、広がりの係数ごとに、3 つの円(PLACES の順)"""
    n, k = len(PLACES), len(SPREAD)
    row = lambda v: ", ".join(["%g" % q for q in v] * k)   # noqa: E731
    lines = [("&list_drifters", "漂流物の行き先の確率。群 1〜%d = 広がり %d 通り(%s 倍)× 出発点の円 %d つ(%s)" % (
                n * k, k, "・".join("%d" % a for a in SPREAD), n, "・".join(p[0] for p in PLACES))),
             ("  df_x = " + row([p[1] for p in PLACES]), "円の中心 (m)"),
             ("  df_y = " + row([p[2] for p in PLACES]), ""),
             ("  df_radius = %d*%g" % (n * k, RADIUS), "円の半径 (m)。実験の出発点の散らばりと同じほど"),
             ("  df_draft = %d*%g" % (n * k, SHIPS[1]["draft"]), "喫水 (m)。漁船の模型"),
             ("  df_disp = " + ", ".join("%d*%g" % (n, a) for a in SPREAD), "広がりの係数(摩擦速度 × 水深の倍数)。%d が既定" % SPREAD[0]),
             ("  df_absorb = %d*1" % (n * k), "防波堤の線を越えた船は、そこで終わり(区域 1 に着いた数になる)"),
             ("  fn_dfzone = '../%s/zone.txt'" % name, "区域の番号。1 = 防波堤の線より沖、2 = 湾、3 = 奥の水路")]
    return "\n" + "\n".join(s.ljust(max(28, len(s) + 1)) + "! " + c if c else s for s, c in lines) + "\n/\n"


# ---------------------------------------------------------------- ケースを書く
def write_case(name):
    """入力(input/<ケース>/)と、設定(param_<ケース>.txt)を書く"""
    case, what, tag = parse_case(name)
    tank, nx, ny, dx = write_basin(case, tag)
    rep = {"dt": "%g" % (0.2 * dx), "nx": str(nx), "ny": str(ny), "dx": "%g" % dx, "dy": "%g" % dx, "e0": "%g" % LEVEL[case],
           "dir_data": f"'input/{tank}'", "dir_result": f"'result_{name}'", "fn_record": f"'input/{tank}/record.txt'"}
    text = open(os.path.join(HERE, "param.txt"), encoding="utf-8").read()
    title = {"fleet": "9 隻 × %d 回" % (TRIALS * SETS), "start": "図-4 の出発点", "place": "3 か所に 1 隻ずつ", "force": "力の式と係数", "drifters": "行き先の確率の地図",
             "ships": "9 隻 × %d 回と、図-4 の出発点" % TRIALS}.get(what, "瓦礫モデル")
    if what.startswith("debris"):
        if tag == "start":                                # 1 つの出発点に 1 隻分を置き、そこから流す最大 18 隻で等分する
            ships = [b for b in starts(case) if b["name"].startswith(what[-1])]
            point = [b["name"].split("/")[0] for b in ships]
            ships = [dict(b, share=1.0 / point.count(q)) for b, q in zip(ships, point)]
        else:
            ships = [b for b in fleet(TRIALS * SETS) if zone(b["y"]) == what[-1]]
        write_stock(name, dx, ships)
        rep["dt_file"] = "0.5"
        text = text.replace("  fn_enc = '-'", "  fn_bldgdebris = '-'       ! 瓦礫モデル(下の &list_bldgdebris)\n  fn_enc = '-'")
        text = text.replace("  f_out_v = 1\n", "  f_out_v = 1\n  f_out_hbd = 1             ! 浮いている瓦礫・止まった瓦礫\n  f_out_wbd = 1\n")
        text = text.replace("&list_enc\n/", "&list_enc\n  f_scalar_flux = 0         ! 瓦礫を、水の計算の流量のまま運ぶ(1 にすると、流れに沿うリンクへ組み替えて運ぶ)\n/")
        text = text.rstrip() + "\n" + DEBRIS_LIST.replace("'stock.txt'", f"'../{name}/stock.txt'")
        n = 0
    elif what == "drifters":
        write_zones(name, dx)
        rep["dt_file"], rep["dt_recrd"] = "10", "0.5"
        text = text.replace("  fn_enc = '-'", "  fn_drifters = '-'         ! 漂流物の行き先の確率(下の &list_drifters)\n  fn_enc = '-'")
        text = text.replace("船は、BMI で bmi/python/drift_ships.py が動かす(make run。README)", "1 隻の行き先の確率を、流れと一緒に ENCflow が計算する(README)")
        text = text.rstrip() + "\n" + drifters_list(name)
        n = 0
    else:
        n = write_ships(name, case, what, tag)
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done = set()
    for line in text.splitlines():
        if line.startswith("! examples/drifting_ships:"):          # 見出しをこのケースのものに
            line = "! examples/drifting_ships: CASE-%d、%s" % (case, title) + {"": "", "t20": "、造波板の周期 20 秒", "start": "、図-4 の出発点"}.get(tag, "、格子 %g cm" % (100 * dx))
        if "このファイルは注釈付きの雛形" in line:
            continue
        key = line.split("=")[0].strip() if "=" in line and not line.startswith("!") else None
        if key in rep:
            done.add(key)
            head, _, tail = line.partition("=")
            note = tail.split("!", 1)[1].strip() if "!" in tail else ""
            line = f"{head}= {rep[key]}"
            if note and key not in ("dt", "dt_file", "dt_recrd", "e0"):
                line = line.ljust(max(28, len(line) + 1)) + "! " + note
        out.append(line)
    if set(rep) - done:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(set(rep) - done)}")
    write(os.path.join(HERE, f"param_{name}.txt"), "\n".join(out).rstrip() + "\n")
    return n


def main():
    names = sys.argv[1:] or RUNS + DEBRIS + DRIFTERS + SENS
    for name in names:
        n = write_case(name)
        print(f"{name}: {n} ships" if n else name)
    print(f"{len(names)} cases written")


if __name__ == "__main__":
    main()
