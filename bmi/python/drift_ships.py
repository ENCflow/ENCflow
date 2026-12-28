#!/usr/bin/env python3
"""船の漂流と係留を、BMI で ENCflow につなぐ見本(developer.md §261)。

長方形の剛体の漂流を解く drift_bodies.py を広げ、船の力の式(向きと水深で変わる抗力と付加質量、流れの力の着力点)、係留索
(伸び・張力・切断)、風の力を足す。船と箱を、1 つの計算に混ぜられる。箱の式・接触・床の摩擦・座礁は drift_bodies.py のまま。
出発点・向き・係数を振った多数回の計算を 1 回の流れの計算に載せて、船が通る割合・座礁する割合の地図を書ける。

使い方(ケースのディレクトリで):
    python3 ../../bmi/python/drift_ships.py param.txt ships.csv [--fixed pier.csv] [--lines lines.csv] [--wind 20,315] [--reaction]
                                            [--trials 100] [--seed 1] [--map drift]
                                            [--csv drift.csv] [--tension tension.csv] [--every 0.5]

    ships.csv   1 行目が列名 name,x,y,angle,length,width,mass,draft。x・y は船の中央 (m)、angle は船首の向き(度。東から反時計
                回り)、length・width は水線での長さと幅 (m)、mass は排水量 (kg)、draft は喫水 (m)。続けて次の列を置ける
                  kind       ship(既定)か box(箱。drift_bodies.py の係数。draft は省略できる)
                  midship    中央横断面係数(既定 0.98)
                  propeller  止まっているプロペラの面積 (m2。既定 0)
                  cd, cd_l   横・縦の抗力係数。cm, cm_l = 横・縦の慣性係数(1 + 付加質量係数)。書くと、式の代わりにその値を使う
                  mu         床の摩擦係数(既定 0.3)
                  side, front          水面より上の、横から・前から見た面積 (m2)。書いた船だけが、風の力を受ける
                  hull, top, house     船体と上部構造の頂部の、水面からの高さ (m) と、上部構造の位置(mid(既定), stern, bow)。高さを
                                       省くと、横の面積が船の長さに一様に広がるとみなす
                  f_drag, f_mass, f_wind   抗力・付加質量・風の力に掛ける数(既定 1)
                  spread, turn, vary   --trials で振る幅。出発点は半径 spread (m) の円の中、向きは ±turn (度)、抗力・付加質量・風の力・
                                       床の摩擦係数はそれぞれ ±vary(0.2 なら ±20 %)。どれも一様な乱数(既定 0 = 振らない)
                  group      計算の回の番号。--trials を使わず、回ごとの船を自分で並べるときに書く
    pier.csv    動かない四角。列は x,y,angle,length,width[,open]。open が 1 の四角は、杭の桟橋のように、船は止めるが水は通す
    lines.csv   係留索。列は ship,x,y,bx,by,curve,strength。ship は船の名前、x・y は岸の係船柱の位置 (m)、bx・by は船の中央から見た
                綱の付け根(船首の向き・左舷の向きを正とする。m)、curve は綱の種類(wire, hmwpe, kevlar, polyester, nylon_8strand,
                nylon_braid)か、伸びと張力の CSV(列は stretch (%), tension (N))、strength は 1 本の強さ (N。空なら切れない)。
                続けて次の列を置ける
                  name       綱の名前(既定は行の番号)
                  number     同じ綱の本数(既定 1)
                  t0         初めの張力 (N。1 本あたり。既定 0)
                  length     張力のないときの長さ (m。書くと t0 の代わりに使う。たるんだ綱)
                  release    綱を外す時刻 (s)
                  z, bz      係船柱の標高 (m) と、水面から綱の付け根までの高さ (m)。両方を書くと、水位や座礁による船の上下で綱が伸びる
    --wind      風速 (高さ 10 m。m/s) と、風の吹いてくる方位(度。北 = 0、東 = 90)。一定なら「風速,方位」、時間で変わるなら CSV
                (列は t (s), speed, from。間は直線で補う)
    --trials    回数。すべての回を、1 回の流れの計算に載せる。回の違う船は、互いにぶつからない。ships.csv・lines.csv の船と綱を回ごとに
                写し、船の名前は「名前/回の番号」になる。出発点が、ほかの船か固定の四角に重なったら、選び直す(水深は見ない)。
                --seed は乱数の種。--reaction とは一緒に使えない
    --map       割合の地図 <名前>_pass.bil(その回に船が上を通った回の割合)と <名前>_stop.bil(終わりに、船が座礁して止まっていた回の
                割合)を書く。座礁 = 床が、船の重さの 0.1 % より多くを支えている。ENCflow の出力と同じ形式(float32、北の行から)で、.hdr を
                付ける
    drift.csv   出力。船と箱の動き(列は drift_bodies.py と同じ)
    tension.csv 出力。時刻 t (s) ごとの、綱 1 本の張力 tension (N) と、切れた(外した)か parted(0・1)

式(船の軸で見て、縦 = 船首の向き、横 = 左舷の向き。V = 流れの、船に対する速さ、V_l・V_t = その縦・横の成分、L・B・T = 長さ・幅・喫水、
d = 水深、∇ = 排水量の体積、C_b = ∇/(L B T)):
    横の抗力    ½ ρ V V_t L T C_y。C_y = C_0 + (3.2 − C_0)(T/d)²、C_0 = 0.22 √χ、χ = L² A_m/(B ∇)、A_m = midship·B T
    縦の抗力    ½ ρ V V_l (0.1 B T + S C_f + A_p)。S = 1.7 T L + ∇/T、C_f = 0.075/(log10 Re − 2)²、Re = |V_l| L/ν、
                A_p = propeller
    着力点      横の抗力は、船の中央から船首の向きに (−0.291 + 0.00353 θ) L の所にかかる(θ = 船首の向きと、流れの向かう向きの
                間の角。0〜180 度)。流れの当たる側の端に寄るので、斜めの船は流れに横向きになるように回る
    付加質量    横の慣性係数 = C_M0 + (C_M1 − C_M0)(T/d)^3.5、C_M0 = 1.3 + 1.5 T/B、C_M1 = F (12.4 (T/B)^0.3 − 50 T/L)、
                F = 1.5 C_b(C_b < 0.6)・0.9(それ以上)。縦は 1.05
    係留索      張力 = 綱の伸びの曲線。伸び = 綱の長さ ÷ 張力のないときの長さ − 1。強さを超えた綱は切れ、以後は力を出さない
    風          W = 風の、船に対する速さ、φ = 船首の向きと、風の向かう向きの間の角(0 = 船尾から、180 度 = 船首から)として、
                横 ½ ρ_a W² C_w A' (sin φ − 0.05 sin 5φ)/0.95。A' = 高さの分の補正をした面積 = (h_s/10)^(2/7) A_s +
                (h_h/10)^(2/7) A_h。A_h・A_s = 船体・上部構造の面積(合計が side)、h_h・h_s = それぞれの、水面からの高さの代表値
                (hull/2 と (hull + top)/2)、C_w = 0.92。前後 ½ ρ_a W² front C cos(90 度を力が 0 になる角に合わせた角)。
                C = 0.60(船尾から)・0.70(船首から)。回す力は、横の面積と船の長さに比例し、φ の正弦の形で変わる

出典: 抗力と着力点の式、綱の伸びの表、風の力の式は UFC 4-159-03 "Design: Moorings"(米国国防総省、2020 年版の 4-5.1〜4-5.4 節・
表 4-10(SERIES 60)・表 6-7・4-4 節(船の種類は、表 4-2・4-3 の一般の船))。付加質量の式は UFC 4-152-01 "Design: Piers and
Wharves"(2017 年版、Change 1 の 5-2 節)。どちらも、後の版で置き換えられている。抗力の式は、流速 1.5 m/s 以下と、広い水域を条件に
している。風の横の力の形は、式 4-3 では 5φ の 5 が抜けて印刷されている(sin φ − 0.05 sin φ)。同じ節の図 4-4 の数値に合うのは、5 を
入れた形なので、それを使う。

ENCflow 独自の簡略化:
    - 縦の慣性係数 1.05(仮定)。C_M1 は C_M0 より小さくしない(短く幅の広い船で、式が小さな値や負の値になる)。Re の下限 1000
    - 着力点の式は、付加質量の違いによる回す力も含むとみなし、別には足さない。回転で付加質量の向きが変わる力は省く
    - 船の形は、接触・座礁・水面の傾きの力では長方形とみなす(浮力は C_b を掛ける)。船底は平らで、傾かない(横倒し・浸水・沈没は
      扱わない)。綱が船を引き下げる・持ち上げる力、綱の重さと水の抵抗も省く
    - 防舷材は硬い壁とみなす(反力は求めない)
    - 風で船が傾くこと、風が水面に起こす流れと波、建物の陰は入れない
    - 時間の刻みを分ける数は、いちばん速い船で決まり、すべての船に共通。--trials の 1 回分だけを別に計算すると、分ける数が変わり、
      位置がわずかに変わる
    - 船が流れを変える効果は入れない(標準)。船が水路をふさぐ狭い水域では、力と張力が小さく出る。--reaction を付けると抗力を流れに
      返すが、係留された船では、力の一部を二重に数える(drift_bodies.py の簡略化の項)
依存: numpy
"""
import argparse
import csv
import math
import sys

import numpy as np

import drift_bodies as D
from encflow import BmiError

NU = 1.2e-6                      # 水の動粘性係数 (m2/s)
CM_L = 1.05                      # 縦の慣性係数(仮定)
ARM = (-0.291, 0.00353)          # 横の抗力の着力点(船の長さに対する比 = ARM[0] + ARM[1] × 角度 (度))
# 綱の種類ごとの、張力(強さに対する %)と伸び (%)。表より先は、最後の区間の傾きで延ばす
STRETCH = {
    "wire": ((0, 5, 10, 20, 30, 40, 50, 60, 70), (0, 0.076, 0.151, 0.302, 0.453, 0.605, 0.756, 0.907, 1.058)),
    "hmwpe": ((0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100), (0, 0.250, 0.434, 0.691, 0.915, 1.126, 1.395, 1.593, 1.850, 2.126, 2.356)),
    "kevlar": ((0, 5, 10, 20, 30, 50), (0, 0.697, 1.084, 1.656, 2.025, 2.495)),
    "polyester": ((0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100),
                  (0, 1.275, 2.863, 5.776, 7.890, 9.528, 11.012, 12.338, 13.793, 15.054, 16.197)),
    "nylon_8strand": ((0, 5, 10, 20, 30, 40, 50, 60, 70), (0, 1.922, 3.335, 5.798, 7.886, 10.210, 11.987, 13.745, 15.472)),
    "nylon_braid": ((0, 10, 20, 30, 40, 50, 60), (0, 4.250, 7.353, 9.821, 11.950, 13.610, 14.999))}
RHO_AIR = 1.221                  # 空気の密度 (kg/m3)
WIND_SIDE, WIND_BOW, WIND_STERN = 0.92, 0.70, 0.60       # 風の力の係数(横、船首から・船尾から受けるときの前後)
# 上部構造の位置ごとの、前後の力が 0 になる角 (度) と、回す力の式の値(0 になる角 (度)、その前と後の山の高さ)
HOUSE = {"mid": (90.0, 90.0, 0.1, 0.1), "stern": (80.0, 130.0, 0.13, 0.025), "bow": (100.0, 105.0, 0.18, 0.12)}
REST = 1.0e-3                    # 止まっているとみなす速さ (m/s)
AGROUND = 1.0e-3                 # 座礁とみなす、床が支える重さの割合の下限(浮いている船の丸め誤差を除く)
TENSION_COLUMNS = ("t", "ship", "line", "tension", "parted")


class Line:
    """係留索。row = lines.csv の 1 行(辞書)"""

    def __init__(self, row, number):
        def value(key, default):
            return default if row.get(key) in (None, "") else float(row[key])

        self.ship, self.name = str(row["ship"]), str(row.get("name") or number)
        self.x, self.y, self.bx, self.by = (float(row[k]) for k in ("x", "y", "bx", "by"))
        self.number, self.strength = value("number", 1.0), value("strength", math.inf)
        self.t0, self.length = value("t0", 0.0), value("length", None)
        self.z, self.bz, self.release = value("z", None), value("bz", None), value("release", math.inf)
        if (self.z is None) != (self.bz is None):
            raise ValueError("line %s: give both z and bz, or neither" % self.name)
        if row["curve"] in STRETCH:
            if math.isinf(self.strength):
                raise ValueError("line %s: the curve %s needs a strength" % (self.name, row["curve"]))
            t, e = STRETCH[row["curve"]]
            t = np.array(t) / 100.0 * self.strength
        else:
            e, t = np.array([(float(r["stretch"]), float(r["tension"])) for r in D.read_table(row["curve"])]).T
        e = np.array(e) / 100.0
        if e.size < 2 or e[0] != 0 or t[0] != 0 or (np.diff(e) <= 0).any() or (np.diff(t) <= 0).any():
            raise ValueError("line %s: the stretch curve must start at 0, 0 and increase" % self.name)
        if not (self.t0 >= 0 and self.number > 0 and self.strength > self.t0 and (self.length is None or self.length > 0)):
            raise ValueError("line %s: number, strength, t0 or length is out of range" % self.name)
        slope = np.diff(t) / np.diff(e)
        self.stiff = slope.max()                          # いちばん硬い所の、張力 ÷ 伸び (N)
        self.e, self.t = np.append(e, e[-1] + 100.0), np.append(t, t[-1] + 100.0 * slope[-1])
        self.end, self.parted = "held", None              # 終わりの状態(held, parted, released)と、切れた(外した)時刻
        self.peak, self.when = 0.0, 0.0                   # 最大の張力とその時刻


class Ships(D.Bodies):
    """船と箱の群れ。bodies = ships.csv の行、lines = lines.csv の行(どちらも辞書の並び)、wind = read_wind の値"""

    KEEP = D.Bodies.KEEP + ("ship", "auto", "deep", "skin", "cm0", "cm1", "level", "gain", "sail", "house")

    def __init__(self, bodies, fixed=(), lines=(), wind=None, **options):
        kinds = [str(b.get("kind") or "ship") for b in bodies]
        for b, k in zip(bodies, kinds):
            if k not in ("ship", "box"):
                raise ValueError("body %s: kind must be ship or box" % b.get("name"))
            if k == "ship" and b.get("draft") in (None, ""):
                raise ValueError("ship %s needs a draft" % b.get("name"))
        super().__init__(bodies, fixed, **options)

        def column(key, default):
            return np.array([default if b.get(key) in (None, "") else float(b[key]) for b in bodies])

        self.ship = np.array([k == "ship" for k in kinds])
        auto = {k: self.ship & np.array([b.get(k) in (None, "") for b in bodies], bool) for k in ("cd_l", "cd", "cm", "cm_l")}
        self.auto = np.stack([auto[k] for k in ("cd_l", "cd", "cm")], 1)               # 式で決める係数か
        self.cm[auto["cm_l"], 0] = CM_L
        (L, B), T, volume = 2.0 * self.half.T, self.draft, self.mass / D.RHO
        self.deep = 0.22 * np.sqrt(L * column("midship", 0.98) * T * L / volume)       # 深い水での、横の抗力係数
        self.skin = np.stack([1.7 * T * L + volume / T, column("propeller", 0.0)], 1) / (B * T)[:, None]      # S と A_p ÷ (B T)
        self.cm0 = 1.3 + 1.5 * T / B
        self.cm1 = np.maximum(self.cm0, np.where(self.cb < 0.6, 1.5 * self.cb, 0.9) * (12.4 * (T / B) ** 0.3 - 50.0 * T / L))
        self.gain, added = column("f_drag", 1.0), column("f_mass", 1.0)
        if (added != 1.0).any():                          # 付加質量(慣性係数 − 1)だけに掛ける
            self.cm0, self.cm1 = (1.0 + added * (q - 1.0) for q in (self.cm0, self.cm1))
            self.cm = 1.0 + added[:, None] * (self.cm - 1.0)
        self._rig(bodies, column)
        self.wind = wind
        self.level = np.zeros(self.n)                     # 船の水線の標高 (m)
        self.lines = [Line(row, i + 1) for i, row in enumerate(lines)]
        for ln in self.lines:
            if self.names.count(ln.ship) != 1:
                raise ValueError("line %s: there must be one ship named %s" % (ln.name, ln.ship))
        self.index = {q: i for i, q in enumerate(self.names)}
        self.omega = None                                 # 係留された船の、いちばん速い揺れの角速度 (1/s)
        self.pulls = []                                   # 記録の時刻ごとの張力

    def _rig(self, bodies, column):
        """風の力の、船で決まる部分: sail = 前後の力の面積・横の力の面積(係数と高さの補正を掛けたもの)・回す力の面積 × 長さ"""
        L, side, front = 2.0 * self.half[:, 0], column("side", 0.0), column("front", 0.0)
        hull, top = column("hull", math.nan), column("top", math.nan)
        if (np.isnan(hull) != np.isnan(top)).any():
            raise ValueError("give both hull and top, or neither")
        flat = np.isnan(hull)                             # 高さを書いていない船は、横の面積を長さで割った高さの船体だけ
        hull = np.where(flat, side / L, hull)
        house = side - np.where(flat, side, hull * L)
        if (house < 0).any() or (top < hull).any() or (side < 0).any() or (front < 0).any():
            raise ValueError("the areas and heights for the wind do not fit (side must be at least length x hull, and top at least hull)")
        factor = column("f_wind", 1.0)
        tall = (np.where(flat, 0.0, 0.5 * (hull + top)) / 10.0) ** (2.0 / 7.0) * house + (0.5 * hull / 10.0) ** (2.0 / 7.0) * (side - house)
        self.sail = np.stack([front, WIND_SIDE * tall, side * L], 1) * factor[:, None]
        try:
            self.house = np.array([HOUSE[str(b.get("house") or "mid")] for b in bodies])
        except KeyError as e:
            raise ValueError("house must be mid, stern or bow, not %s" % e) from None

    def keep(self, ok):
        super().keep(ok)
        self.index = {q: i for i, q in enumerate(self.names)}

    def coefficient(self, h, rel):
        cd = np.repeat(self.cd[:, :, None], self.m, 2)
        L, auto = 2.0 * self.half[:, 0, None], self.auto[:, :, None]
        re = np.maximum(np.abs(rel[0][:, 0]) * L / NU, 1000.0)
        friction = 0.075 / (np.log10(re) - 2.0) ** 2
        cd[:, 0] = np.where(auto[:, 0], 0.1 + self.skin[:, :1] * friction + self.skin[:, 1:], cd[:, 0])
        deep = self.deep[:, None]
        shallow = np.minimum(1.0, self.draft[:, None] / np.maximum((h[:, 1] * self.wt).sum(2), D.H_DRY))
        cd[:, 1] = np.where(auto[:, 1], deep + (3.2 - deep) * shallow ** 2, cd[:, 1])
        return cd * self.gain[:, None, None]

    def tune(self, h, e, z):
        shallow = np.minimum(1.0, self.draft / np.maximum(self.depth, D.H_DRY))
        self.cm[:, 1] = np.where(self.auto[:, 2], self.cm0 + (self.cm1 - self.cm0) * shallow ** 3.5, self.cm[:, 1])
        surface, ground = ((q * self.wt).sum(3).mean((1, 2)) for q in (e, z))
        self.level = np.maximum(surface, ground + self.draft)

    def forces(self, flow, shapes=None, near=None):
        F, T, mw, drag = super().forces(flow, shapes, near)
        c, s = np.cos(self.angle), np.sin(self.angle)
        (u, v), (fx, fy) = (self.water - self.v).T, drag.T
        theta = np.degrees(np.arctan2(np.abs(-s * u + c * v), c * u + s * v))
        return F, T + self.ship * (-s * fx + c * fy) * 2.0 * self.half[:, 0] * (ARM[0] + ARM[1] * theta), mw, drag

    def _reach(self, ln):
        """綱の (船の番号, 長さ, 水平の成分 x・y, 付け根の、船の中央からの位置 x・y)"""
        i = self.index[ln.ship]
        c, s = math.cos(self.angle[i]), math.sin(self.angle[i])
        ox, oy = c * ln.bx - s * ln.by, s * ln.bx + c * ln.by
        dx, dy = ln.x - self.p[i, 0] - ox, ln.y - self.p[i, 1] - oy
        dz = 0.0 if ln.z is None else ln.z - self.level[i] - ln.bz
        return i, math.sqrt(dx * dx + dy * dy + dz * dz), dx, dy, ox, oy

    def blow(self, F, T):
        """風の力とモーメントを足す"""
        u, v = (np.interp(self.time, self.wind[0], q) - self.v[:, k] for k, q in enumerate(self.wind[1:]))
        c, s = np.cos(self.angle), np.sin(self.angle)
        a, b = c * u + s * v, -s * u + c * v              # 船の軸で見た、船に対する風
        way, port = np.degrees(np.arctan2(np.abs(b), a)), np.sign(b)
        zero, turn, low, high = self.house.T
        q = 0.5 * RHO_AIR * (u * u + v * v)
        x = np.where(way < zero, way / zero, 1.0 + (way - zero) / (180.0 - zero)) * 0.5 * math.pi
        fx = q * self.sail[:, 0] * np.where(way < zero, WIND_STERN, WIND_BOW) * np.cos(x)
        r = np.radians(way)
        fy = port * q * self.sail[:, 1] * (np.sin(r) - 0.05 * np.sin(5.0 * r)) / 0.95
        F += np.stack([c * fx - s * fy, s * fx + c * fy], 1)
        T += port * q * self.sail[:, 2] * np.where(way < turn, -low * np.sin(math.pi * way / turn),
                                                   high * np.sin(math.pi * (way - turn) / (180.0 - turn)))

    def external(self, F, T):
        if self.wind is not None:
            self.blow(F, T)
        for ln in self.lines:
            if ln.parted is not None or ln.ship not in self.index:
                continue
            i, l, dx, dy, ox, oy = self._reach(ln)
            t = float(np.interp(l / ln.length - 1.0, ln.e, ln.t))
            if self.time > ln.release - 1.0e-6 or t > ln.strength:
                ln.end, ln.parted = "parted" if t > ln.strength else "released", self.time
            elif t > 0.0:
                t, k = ln.number * t / l, t
                F[i] += t * dx, t * dy
                T[i] += t * (ox * dy - oy * dx)
                if k > ln.peak:
                    ln.peak, ln.when = k, self.time

    def substeps(self, dt):
        return max(super().substeps(dt), math.ceil(dt * (self.omega or 0.0) / 0.3))    # 揺れの 1 周期を 20 回以上に分ける

    def step(self, flow, dt):
        if self.lines and self.omega is None:             # 初めの位置で、綱の長さと、揺れの角速度(大きめの見積もり)を決める
            self.forces(flow)
            rate = np.zeros(self.n)
            for ln in self.lines:
                i, l, _, _, ox, oy = self._reach(ln)
                if ln.length is None:
                    ln.length = l / (1.0 + float(np.interp(ln.t0, ln.t, ln.e)))
                turn = 3.0 * (ox * ox + oy * oy) / (self.half[i] ** 2).sum()
                rate[i] += ln.number * ln.stiff / ln.length * (1.0 + turn) / self.mass[i]
            self.omega = math.sqrt(rate.max())
            first, self.pulls = self.pulls, []            # それまでの(時刻 0 の)記録を、決まった長さと水位で書き直す
            for t in dict.fromkeys(p[0] for p in first):
                self.note(t)
        super().step(flow, dt)

    def note(self, t):
        for ln in self.lines:
            pull = 0.0
            if ln.length is not None and ln.parted is None and ln.ship in self.index:
                pull = float(np.interp(self._reach(ln)[1] / ln.length - 1.0, ln.e, ln.t))
            self.pulls.append((t, ln.ship, ln.name, pull, int(ln.parted is not None)))


def read_wind(text):
    """--wind の値を、時刻 (s) と、風の東向き・北向きの成分 (m/s) の並びにする"""
    try:
        speed, way = (float(q) for q in text.split(","))
        t, speed, way = np.array([[0.0, speed, way]]).T
    except ValueError:
        t, speed, way = np.array([(float(r["t"]), float(r["speed"]), float(r["from"])) for r in D.read_table(text)]).T
    if (np.diff(t) <= 0).any() or (speed < 0).any():
        raise ValueError("the times of the wind must increase, and its speeds must not be negative")
    return t, -speed * np.sin(np.radians(way)), -speed * np.cos(np.radians(way))


def repeat(ships, fixed, lines, trials, seed=1):
    """出発点・向き・係数を振った trials 回分の、船の行と綱の行を作る"""
    rng = np.random.RandomState(seed)                     # numpy の版が変わっても、同じ種なら同じ数が並ぶ
    names = [str(b.get("name") or i + 1) for i, b in enumerate(ships)]
    span = [[float(b.get(q) or 0.0) for q in ("spread", "turn", "vary")] for b in ships]
    if trials < 1 or any(b.get("group") not in (None, "") for b in ships):
        raise ValueError("the number of trials must be positive, and the column group cannot be used with it")
    if not all(r >= 0.0 and turn >= 0.0 and 0.0 <= vary < 1.0 for r, turn, vary in span):
        raise ValueError("spread and turn must not be negative, and vary must be from 0 to less than 1")
    still = [D.rectangle(b) for b in fixed] + [D.rectangle(b) for b, q in zip(ships, span) if not (q[0] or q[1])]
    out, ropes = [], []
    for k in range(1, trials + 1):
        taken = list(still)                               # この回の、置いた船と固定の四角
        for name, b, (r, turn, vary) in zip(names, ships, span):
            c = dict(b, name="%s/%d" % (name, k), group=k)
            if r or turn:
                for _ in range(1000):
                    way, far = 2.0 * math.pi * rng.uniform(), r * math.sqrt(rng.uniform())
                    c.update(x=float(b["x"]) + far * math.cos(way), y=float(b["y"]) + far * math.sin(way),
                             angle=float(b.get("angle") or 0.0) + turn * rng.uniform(-1.0, 1.0))
                    if all(D.contact(D.rectangle(c), q, 0.0) is None for q in taken):
                        break
                else:
                    raise ValueError("ship %s: no free place to start within its spread" % name)
                taken.append(D.rectangle(c))
            if vary:
                for key, usual in (("f_drag", 1.0), ("f_mass", 1.0), ("f_wind", 1.0), ("mu", D.MU)):
                    c[key] = (usual if b.get(key) in (None, "") else float(b[key])) * rng.uniform(1.0 - vary, 1.0 + vary)
            out.append(c)
        ropes += [dict(q, ship="%s/%d" % (q["ship"], k), name=q.get("name") or i + 1) for i, q in enumerate(lines)]
    return out, ropes


class Share:
    """船が上を通った回の割合と、終わりに船が座礁して止まっていた回の割合の分布。run の watch に渡す"""

    def __init__(self, S):
        self.runs, self.half = np.unique(S.group), S.half.max(0)

    def _under(self, S, ok):
        """回 × 行 × 列の、ok が真の船の下にあるセル(船が一部でもかかったセル。セルの半分より細かい点で調べる)の番号"""
        x0, y0, dx, dy, ny, nx = self.grid
        n = [max(2, math.ceil(4.0 * q / min(dx, dy)) + 1) for q in self.half]
        lx, ly = (S.half[ok, w, None] * q.ravel() for w, q in enumerate(np.meshgrid(*(np.linspace(-1.0, 1.0, k) for k in n))))
        c, s = np.cos(S.angle[ok])[:, None], np.sin(S.angle[ok])[:, None]
        i = np.floor((S.p[ok, 0, None] + c * lx - s * ly - x0) / dx).astype(int)
        j = np.floor((S.p[ok, 1, None] + s * lx + c * ly - y0) / dy).astype(int)
        k = np.broadcast_to(np.searchsorted(self.runs, S.group[ok])[:, None], i.shape)
        q = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
        return k[q], j[q], i[q]

    def __call__(self, m, S):
        if not hasattr(self, "grid"):
            (dy, dx), (y0, x0), (ny, nx) = m.grid_spacing, m.grid_origin, m.grid_shape
            self.grid = x0, y0, dx, dy, ny, nx
            self.passed = np.zeros((self.runs.size, ny, nx), bool)
        self.passed[self._under(S, np.ones(S.n, bool))] = True

    def write(self, name, S):
        """2 枚の地図を書く。S = 終わりの状態"""
        x0, y0, dx, dy, ny, nx = self.grid
        stopped = np.zeros_like(self.passed)
        stopped[self._under(S, resting(S))] = True
        for key, seen in (("pass", self.passed), ("stop", stopped)):
            seen.mean(0)[::-1].astype("<f4").tofile("%s_%s.bil" % (name, key))
            head = (("BYTEORDER", "I"), ("LAYOUT", "BIL"), ("NROWS", ny), ("NCOLS", nx), ("NBANDS", 1), ("NBITS", 32), ("BANDROWBYTES", 4 * nx),
                    ("TOTALROWBYTES", 4 * nx), ("PIXELTYPE", "FLOAT"), ("ULXMAP", "%.12f" % (x0 + 0.5 * dx)),
                    ("ULYMAP", "%.12f" % (y0 + (ny - 0.5) * dy)), ("XDIM", "%.12f" % dx), ("YDIM", "%.12f" % dy))
            with open("%s_%s.hdr" % (name, key), "w", encoding="ascii") as f:
                f.writelines("%-14s %s\n" % q for q in head)


def resting(S):
    """座礁して止まっているか(船ごと)"""
    return (S.aground > AGROUND) & (np.hypot(*S.v.T) < REST)


def tally(S, ships, trials):
    """多数回の計算の結果を、船と綱ごとにまとめて端末に出す"""
    still = resting(S)
    for i, b in enumerate(ships):
        name = str(b.get("name") or i + 1)
        k = [S.index[q] for q in ("%s/%d" % (name, t) for t in range(1, trials + 1)) if q in S.index]
        print("ship %s: %d trials, %d left the grid, %d aground and at rest, %d afloat or moving" % (name, trials, trials - len(k), still[k].sum(), (~still[k]).sum()))
    ropes = {}
    for ln in S.lines:
        ropes.setdefault((ln.ship.rsplit("/", 1)[0], ln.name), []).append(ln)
    for (ship, name), q in ropes.items():
        peak = np.array([ln.peak for ln in q])
        print("line %s of %s: parted in %d of %d trials, largest tension %.4g N (median %.4g N, smallest %.4g N)"
              % (name, ship, sum(ln.end == "parted" for ln in q), trials, peak.max(), np.median(peak), peak.min()))


def report(S):
    """船と綱の終わりの状態を端末に出す"""
    D.report(S)
    for ln in S.lines:
        part = "" if math.isinf(ln.strength) else " (%.0f %% of its strength)" % (100.0 * ln.peak / ln.strength)
        end = ln.end if ln.parted is None else "%s at %.2f s" % (ln.end, ln.parted)
        print("line %s of %s: %s, largest tension %.4g N%s at %.2f s" % (ln.name, ln.ship, end, ln.peak, part, ln.when))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Example of drifting and moored ships in ENCflow through BMI (developer.md, section 260).")
    ap.add_argument("param", help="parameter file of the case")
    ap.add_argument("ships", help="CSV of the ships and boxes: name,x,y,angle,length,width,mass,draft[,kind,midship,propeller,cd,cd_l,cm,cm_l,mu,"
                                  "side,front,hull,top,house,f_drag,f_mass,f_wind,spread,turn,vary,group]")
    ap.add_argument("--fixed", help="CSV of fixed rectangles: x,y,angle,length,width[,open]")
    ap.add_argument("--lines", help="CSV of mooring lines: ship,x,y,bx,by,curve,strength[,name,number,t0,length,z,bz,release]")
    ap.add_argument("--wind", help="wind at a height of 10 m: SPEED,FROM (m/s, degrees clockwise from north), or a CSV with the columns t,speed,from")
    ap.add_argument("--reaction", action="store_true", help="return the drag to the flow as extra roughness under the bodies")
    ap.add_argument("--trials", type=int, default=0, help="number of trials with random starts, headings and coefficients (columns spread, turn, vary)")
    ap.add_argument("--seed", type=int, default=1, help="seed of the random numbers of the trials (default: 1)")
    ap.add_argument("--map", help="write MAP_pass.bil and MAP_stop.bil: share of the trials in which a ship passed over a cell, or lay aground on it at the end")
    ap.add_argument("--csv", default="drift.csv", help="output of the motion (default: drift.csv)")
    ap.add_argument("--tension", default="tension.csv", help="output of the line tensions (default: tension.csv)")
    ap.add_argument("--every", type=float, default=0.5, help="output interval (s)")
    a = ap.parse_args(argv)
    try:
        ships, fixed, lines = (D.read_table(q) if q else () for q in (a.ships, a.fixed, a.lines))
        many = repeat(ships, fixed, lines, a.trials, a.seed) if a.trials else (ships, lines)
        S = Ships(many[0], fixed, many[1], read_wind(a.wind) if a.wind else None)
        share = Share(S) if a.map else None
        rows, S = D.run(a.param, S, reaction=a.reaction, every=a.every, watch=share)
        if share:
            share.write(a.map, S)
    except (BmiError, OSError, KeyError, ValueError) as e:
        print("drift_ships: %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1
    D.write_rows(a.csv, rows)
    if S.lines:
        with open(a.tension, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(TENSION_COLUMNS)
            w.writerows(("%.6g" % t, ship, name, "%.6g" % pull, parted) for t, ship, name, pull, parted in S.pulls)
    if a.trials:
        tally(S, ships, a.trials)
    else:
        report(S)
    return 0


if __name__ == "__main__":
    sys.exit(main())
