#!/usr/bin/env python3
"""四角い物体の漂流を、BMI で ENCflow につなぐ見本(developer.md §258)。

ENCflow を 1 ステップ進めるごとに水深・流速・標高を get し、その流れで、長方形の剛体(箱・瓦礫など)を 1 個ずつ、
平面の移動と回転について動かす。--reaction を付けると、物体が水から受ける抗力を、物体の下のセルの粗度を増やす形で
流れに返す(set)。個々の物体はラスタの外の量なので、計算本体には入れず、外部連携として本体の外に置く(docs/policy.md 方針2)。

使い方(ケースのディレクトリで):
    python3 ../../bmi/python/drift_bodies.py param.txt bodies.csv [--fixed fixed.csv] [--reaction] [--csv drift.csv] [--every 0.5]

    bodies.csv  1 行目が列名 name,x,y,angle,length,width,mass。続けて cd,cm,mu の列を置くと、物体ごとに係数を変えられる
                (# の行は飛ばす)。x・y は中心の座標 (m。BMI の格子と同じ系 = 計算領域の左下隅が原点か、georef の実座標)、
                angle は長さ方向の向き(度。東から反時計回り)、length・width は長さと幅 (m)、mass は質量 (kg)
    fixed.csv   動かない四角(建物・岸壁・奥の壁)。列は x,y,angle,length,width。物体を止めるのはここに書いた四角だけで、マスクや
                標高の段、格子の縁は物体を止めない。水を止めるには、ENCflow の側でもマスクや標高で同じ形を与える
    drift.csv   出力。時刻ごと・物体ごとに 1 行。時刻 t (s)、名前、中心 x・y (m)、向き angle(度。何回転しても続きの値)、速度 vx・vy
                (m/s)、回転 spin(度/s)、物体の下の水の流速 water_vx・water_vy (m/s) と水深 depth (m)、床が支える重さの割合 aground

式(1 個の物体。V = 速度、u = 物体の下の水の流速、d = min(水深, 喫水)、m_w = 物体が押しのけている水の質量):
    (m + (Cm − 1) m_w) dV/dt = 抗力 + 水面の傾き + 地面の傾き + 床の摩擦 + 接触
    抗力        ½ ρ Cd ∫ d |u − V| (u − V)・n dl。向かい合う 2 組の面を帯に分け、帯ごとに、その帯に沿う平均の流速と回転を
                含めた相対流速から求める(正方形では、力の大きさは向きによらない)
    水面の傾き  − Cm ρ g ∫ d ∇η dA(Cm = 1 なら、箱のまわりの静水圧の合計。残りは、加速する水から受ける付加質量の力)
    地面の傾き  − (m − m_w) g ∇z(水に支えられていない重さの分だけ)
    床の摩擦    μ (m − m_w) g を上限とするクーロン摩擦(並進と回転を別々に扱う)
    回転        (m + (Cm − 1) m_w)(L² + B²)/12 dω/dt = 抗力・水面の傾きのモーメント + 摩擦 + 接触
    接触        重ならない・跳ね返らない・クーロン摩擦。分離軸で向きを決め、撃力を順に繰り返して解く

出典: 抗力・慣性力・摩擦の式と既定の係数(Cd = 1.5、Cm = 1.75、μ = 0.3)は、Takabatake ほか (2021) が比べた津波の漂流物の
モデル(表 1 のモデル 2)。Takabatake, T., Stolle, J., Hiraishi, K., Kihara, N., Nojima, K., Shigihara, Y., Arikawa, T. and
Nistor, I. (2021): Inter-Model Comparison for Tsunami Debris Simulation. Journal of Disaster Research, 16(7), 1030-1044.
接触の撃力を、下限・上限に収めながら 1 つずつ直していく反復は Catto, E. (2005): Iterative Dynamics with Temporal Coherence.
Game Developers Conference 2005(前の時刻の撃力の引き継ぎは使わない)。

ENCflow 独自の簡略化:
    - 抗力を 2 組の面の帯に分ける積分と、すぐ後ろ(物体の大きさの 1/6 まで)に別の物体がある帯の抗力を 0 とする「陰」
    - 反作用は抗力だけ。流れの向きの成分を、粗度の増分に置き換える(流れを速める向きには返せない)。水面の傾き・付加質量の
      反作用と、物体が占める体積は入れない。元の粗度は計算の初めに 1 回だけ読むので、計算の途中で粗度を変える機能とは
      一緒に使えない
    - 物体どうし・物体と固定の四角の間の摩擦係数 0.3(仮定)
この見本は四角い箱で確かめたもの(test/bmi_drift、examples/tsunami_debris)で、船の操縦性・係留、車両の浸水などは入っていない。
依存: numpy
"""
import argparse
import csv
import math
import sys

import numpy as np

from encflow import (ENCflow, BmiError, VAR_DEPTH, VAR_ELEVATION, VAR_MANNING_N,
                     VAR_VELOCITY_X, VAR_VELOCITY_Y)

G, RHO = 9.8, 1000.0             # 重力加速度(計算本体と同じ)と水の密度
CD, CM, MU = 1.5, 1.75, 0.3      # 抗力係数・慣性係数(1 + 付加質量係数)・床の摩擦係数の既定
MU_BODY = 0.3                    # 物体どうし・固定の四角との摩擦係数(仮定)
SHADE = 1.0 / 6.0                # 陰とみなすすき間(物体の大きさ √(長さ × 幅) に対する比)
STEP = 0.02                      # 1 回に動く距離と、接触を調べ始めるすき間の上限(いちばん短い辺に対する比)
H_DRY = 1.0e-4                   # これより浅いセルは乾いているとみなす (m)
N_MAX = 1.0                      # 反作用で増やす粗度の上限 (s/m^(1/3))
# ENC 格子の辺(東西・南北・2 つの斜め)の両側のセルと、セルの流速 u・v の中での重み(既定の通過幅。docs/users_guide/encgrid.md)
EDGES = ((np.s_[:, :-1], np.s_[:, 1:], 2 ** 0.5 - 1, 0.0), (np.s_[:-1, :], np.s_[1:, :], 0.0, 2 ** 0.5 - 1),
         (np.s_[:-1, :-1], np.s_[1:, 1:], 1 - 0.5 ** 0.5, 1 - 0.5 ** 0.5), (np.s_[:-1, 1:], np.s_[1:, :-1], 1 - 0.5 ** 0.5, 1 - 0.5 ** 0.5))
CSV_COLUMNS = ("t", "name", "x", "y", "angle", "vx", "vy", "spin", "water_vx", "water_vy", "depth", "aground")


class Flow:
    """物体の周りの流れ(セル中心の値の窓。行 0 = 南、列 0 = 西)。

    乾いたセルの水面は、隣の水面が地面より高ければ地面の高さ(乾いた床へ進む先端)、低ければ隣の水面と同じにする(岸。
    静水で力が出ない)。solid(固定の四角の中)のセルは、水深と流速も隣の水のあるセルの平均で埋める(壁ぎわを浅いと
    数えないため)。
    """

    def __init__(self, x0, y0, dx, dy, h, u, v, z, solid=None):
        self.x0, self.y0, self.dx, self.dy = x0, y0, dx, dy
        solid = np.zeros(h.shape, bool) if solid is None else solid
        wet = (h > H_DRY) & ~solid
        e = h + z
        near = [np.pad(a.astype(float), 1) for a in (wet, wet * h, wet * h * u, wet * h * v, wet * e)]
        shift = [(j, i) for j in (0, 1, 2) for i in (0, 1, 2) if (j, i) != (1, 1)]
        ny, nx = h.shape
        cnt, sh, shu, shv, se = (sum(a[j:j + ny, i:i + nx] for j, i in shift) for a in near)
        some = cnt > 0
        c1 = 1.0 / np.maximum(cnt, 1.0)
        # 乾いた地面: 隣の水面と地面の低い方の平均
        low = sum(near[0][j:j + ny, i:i + nx] * np.minimum(near[4][j:j + ny, i:i + nx], z) for j, i in shift)
        e = np.where(wet, e, np.where(some, np.where(solid, se, low) * c1, z))
        hh = np.where(wet, h, np.where(solid, sh * c1, 0.0))
        hu = np.where(wet, h * u, np.where(solid, shu * c1, 0.0))
        hv = np.where(wet, h * v, np.where(solid, shv * c1, 0.0))
        self.f = np.stack([hh, hu, hv, e, z])

    def at(self, px, py):
        """点の (水深, 流速 x・y, 水面, 地面)。双線形の内挿で、流速は水深で重み付けする"""
        _, ny, nx = self.f.shape
        a = np.clip((px - self.x0) / self.dx, 0.0, nx - 1.0 - 1e-9)
        b = np.clip((py - self.y0) / self.dy, 0.0, ny - 1.0 - 1e-9)
        i, j = a.astype(int), b.astype(int)
        a, b = a - i, b - j
        f = self.f
        h, hu, hv, e, z = ((f[:, j, i] * (1 - a) + f[:, j, i + 1] * a) * (1 - b)
                           + (f[:, j + 1, i] * (1 - a) + f[:, j + 1, i + 1] * a) * b)
        w = np.where(h > H_DRY, 1.0 / np.maximum(h, H_DRY), 0.0)
        return h, hu * w, hv * w, e, z


def contact(A, B, reach):
    """2 つの長方形 (x, y, cos, sin, 長さ/2, 幅/2) の接触。離れていれば None、近ければ (nx, ny, [(px, py, すき間), ...])。

    法線は A から B の向き。すき間は、重なっていれば負。分離軸(2 つの長方形の辺の向き)のうち最も離れた軸を選び、相手の
    向かい合う辺を、基準の辺の幅で切り取って接点(2 つまで)にする。
    """
    xa, ya, ca, sa, ax, ay = A
    xb, yb, cb, sb, bx, by = B
    dx, dy = xb - xa, yb - ya
    c, s = abs(ca * cb + sa * sb), abs(ca * sb - sa * cb)
    pa = (ca * dx + sa * dy, -sa * dx + ca * dy)
    pb = (cb * dx + sb * dy, -sb * dx + cb * dy)
    sep = (abs(pa[0]) - ax - c * bx - s * by, abs(pa[1]) - ay - s * bx - c * by,
           abs(pb[0]) - bx - c * ax - s * ay, abs(pb[1]) - by - s * ax - c * ay)
    if max(sep) > reach:
        return None
    tie = 1.0e-4 * min(ax, ay, bx, by)                    # ほとんど同じなら A の辺を選ぶ(選ぶ辺が毎回入れ替わらないように)
    k = max(range(4), key=lambda q: sep[q] - (tie if q > 1 else 0.0))
    p, (co, si) = (pa, (ca, sa)) if k < 2 else (pb, (cb, sb))
    sign = 1.0 if p[k % 2] > 0 else -1.0
    n = (sign * co, sign * si) if k % 2 == 0 else (-sign * si, sign * co)
    if k < 2:
        (rx, ry), m, (hn, ht), (ox, oy, oc, os_, ohx, ohy) = (xa, ya), n, (ax, ay) if k == 0 else (ay, ax), B
    else:
        (rx, ry), m, (hn, ht), (ox, oy, oc, os_, ohx, ohy) = (xb, yb), (-n[0], -n[1]), (bx, by) if k == 2 else (by, bx), A
    # 相手の辺のうち、基準の辺と最も向かい合うもの
    mx, my = oc * m[0] + os_ * m[1], -os_ * m[0] + oc * m[1]
    if abs(mx) > abs(my):
        e = -math.copysign(ohx, mx)
        q = [(e, -ohy), (e, ohy)]
    else:
        e = -math.copysign(ohy, my)
        q = [(-ohx, e), (ohx, e)]
    pt = [(ox + oc * u - os_ * v, oy + os_ * u + oc * v) for u, v in q]
    tan = [(u - rx) * -m[1] + (v - ry) * m[0] for u, v in pt]
    for sgn in (1.0, -1.0):                               # 基準の辺の両端で切り取る
        d0, d1 = sgn * tan[0] - ht, sgn * tan[1] - ht
        if d0 > 0 and d1 > 0:
            return None
        if d0 > 0 or d1 > 0:
            r = d0 / (d0 - d1)
            cut = tuple(pt[0][w] + r * (pt[1][w] - pt[0][w]) for w in (0, 1))
            t = tan[0] + r * (tan[1] - tan[0])
            w = 0 if d0 > 0 else 1
            pt[w], tan[w] = cut, t
    out = []
    for u, v in pt:
        gap = (u - rx) * m[0] + (v - ry) * m[1] - hn
        if gap <= reach:
            out.append((u - 0.5 * gap * m[0], v - 0.5 * gap * m[1], gap))
    return (n[0], n[1], out) if out else None


class Bodies:
    """長方形の物体の群れ。body = dict(name, x, y, angle, length, width, mass[, cd, cm, mu])、fixed = 動かない四角の並び"""

    def __init__(self, bodies, fixed=(), points=6, iterations=12):
        def column(key, default=None):
            v = [b.get(key) for b in bodies]
            if default is None and any(q in (None, "") for q in v):
                raise ValueError("the bodies need the column %s" % key)
            return np.array([default if q in (None, "") else float(q) for q in v])

        self.names = [str(b.get("name") or i + 1) for i, b in enumerate(bodies)]
        self.n = len(bodies)
        self.p = np.stack([column("x"), column("y")], 1)
        self.angle = np.radians(column("angle", 0.0))
        self.half = np.stack([column("length"), column("width")], 1) / 2.0
        self.mass = column("mass")
        if not ((self.half > 0).all() and (self.mass > 0).all()):
            raise ValueError("the length, width and mass of the bodies must be positive")
        self.cd, self.cm, self.mu = column("cd", CD), column("cm", CM), column("mu", MU)
        self.v, self.spin = np.zeros((self.n, 2)), np.zeros(self.n)
        self.area = 4.0 * self.half[:, 0] * self.half[:, 1]
        self.draft = self.mass / (RHO * self.area)
        self.size = np.sqrt(self.area)
        self.radius = np.hypot(self.half[:, 0], self.half[:, 1])
        self.fixed = [(float(b["x"]), float(b["y"]), math.cos(math.radians(float(b.get("angle") or 0))),
                       math.sin(math.radians(float(b.get("angle") or 0))), float(b["length"]) / 2, float(b["width"]) / 2) for b in fixed]
        self.iterations = iterations
        self._grid(points)
        self.water, self.depth = np.zeros((self.n, 2)), np.zeros(self.n)
        self.aground = np.ones(self.n)
        self.drag = np.zeros((self.n, 2))                 # 抗力(直前の step の平均。N。反作用に使う)

    def _grid(self, m):
        """物体の下の標本点。長さ方向(w = 0)・幅方向(w = 1)に走る m 本の線の、両端を含む m + 1 点(半分の長さ・幅を 1 とする)"""
        self.m = m
        self.s = (2.0 * np.arange(m) + 1.0) / m - 1.0     # 線の、中心からのずれ
        along, across = np.meshgrid(np.linspace(-1.0, 1.0, m + 1), self.s)
        self.gx, self.gy = np.stack([along, across]), np.stack([across, along])        # (w, 線, 点)
        self.wt = np.full(m + 1, 1.0 / m)                 # 線に沿う台形則の重み
        self.wt[[0, -1]] *= 0.5
        a, b = np.meshgrid(self.s, self.s)
        self.arm = np.hypot(self.half[:, 0, None, None] * a, self.half[:, 1, None, None] * b).mean((1, 2))   # 床の摩擦の回転の腕

    def keep(self, ok):
        """ok が真の物体だけを残す(格子の外へ出た物体の計算をやめる)"""
        self.names = [q for q, k in zip(self.names, ok) if k]
        self.n = len(self.names)
        for k in ("p", "angle", "half", "mass", "cd", "cm", "mu", "v", "spin", "area", "draft", "size", "radius", "arm",
                  "water", "depth", "aground", "drag"):
            setattr(self, k, getattr(self, k)[ok])

    def window(self, x0, y0, dx, dy, nx, ny):
        """物体の全部が入る窓 (j0, j1, i0, i1)。(x0, y0) は南西の端のセルの中心"""
        lo, hi = (self.p - self.radius[:, None]).min(0), (self.p + self.radius[:, None]).max(0)
        i0, i1 = int((lo[0] - x0) / dx) - 2, int((hi[0] - x0) / dx) + 4
        j0, j1 = int((lo[1] - y0) / dy) - 2, int((hi[1] - y0) / dy) + 4
        i0, j0 = min(max(i0, 0), nx - 2), min(max(j0, 0), ny - 2)
        return j0, max(min(j1, ny), j0 + 2), i0, max(min(i1, nx), i0 + 2)

    def _shapes(self):
        c, s = np.cos(self.angle), np.sin(self.angle)
        return [(self.p[i, 0], self.p[i, 1], c[i], s[i], self.half[i, 0], self.half[i, 1]) for i in range(self.n)] + self.fixed

    def _pairs(self, shapes):
        """近い組 (a, b) の番号の配列。a は動く物体、b はほかの物体か固定の四角(動く物体どうしは a と b の両方の順で入る)"""
        q = np.array(shapes)
        r = np.hypot(q[:, 4], q[:, 5])
        d = np.hypot(q[:self.n, None, 0] - q[:, 0], q[:self.n, None, 1] - q[:, 1])
        near = d < r[:self.n, None] + r + SHADE * self.size[:, None]
        near[np.arange(self.n), np.arange(self.n)] = False
        return np.nonzero(near)

    def _open(self, shapes, near, side):
        """線(帯)の上流側の面のすぐ外に、別の物体があれば 0、なければ 1。side は長さ方向・幅方向の相対流速の符号(物体 × 2)"""
        q = np.array(shapes)[:, :, None]
        a, b = near
        (xa, ya, ca, sa), (xb, yb, cb, sb, bx, by) = q[a, :4].transpose(1, 0, 2), q[b].transpose(1, 0, 2)
        out = np.ones((self.n, 2, self.m))
        for w in (0, 1):
            across = self.half[a, 1 - w, None] * self.s
            for f in (0.25, 1.0):
                face = (-side[a, w] * (self.half[a, w] + f * SHADE * self.size[a]))[:, None]
                lx, ly = (face, across) if w == 0 else (across, face)
                dx, dy = xa + ca * lx - sa * ly - xb, ya + sa * lx + ca * ly - yb
                np.minimum.at(out[:, w], a, 1.0 - ((np.abs(cb * dx + sb * dy) <= bx) & (np.abs(-sb * dx + cb * dy) <= by)))
        return out

    def forces(self, flow, shapes=None, near=None):
        """水と地面から受ける力 (N)・モーメント (N m)・押しのけている水の質量 (kg)・抗力 (N)"""
        shapes = self._shapes() if shapes is None else shapes
        near = self._pairs(shapes) if near is None else near
        m = self.m
        c, s = (q[:, None, None, None] for q in (np.cos(self.angle), np.sin(self.angle)))
        hx, hy = (self.half[:, w, None, None, None] for w in (0, 1))
        h, u, v, e, z = flow.at(self.p[:, 0, None, None, None] + c * hx * self.gx - s * hy * self.gy,
                                self.p[:, 1, None, None, None] + s * hx * self.gx + c * hy * self.gy)
        # 物体 × 向き × 線 × 点(区間)の、水に触れる深さ min(水深, 喫水)。seg は、水深が直線で変わる区間の中の平均
        d0 = self.draft[:, None, None, None]
        d = np.minimum(h, d0)
        lo, hi = np.minimum(h[..., 1:], h[..., :-1]), np.maximum(h[..., 1:], h[..., :-1])
        r = np.clip((d0 - lo) / np.maximum(hi - lo, 1e-12), 0.0, 1.0)
        seg = r * 0.5 * (lo + np.minimum(hi, d0)) + (1.0 - r) * d0
        dm = seg.mean(3)                                  # 線に沿う平均
        mean = dm.mean((1, 2))
        mw = RHO * self.area * mean
        wd = d * self.wt                                  # 流速の平均の重み
        w = 1.0 / np.maximum(wd.sum(3), H_DRY)
        us, vs = (u * wd).sum(3) * w, (v * wd).sum(3) * w
        w = (1.0 / np.maximum(2 * m * mean, H_DRY))[:, None, None]
        self.water = np.stack([(us * dm * w).sum((1, 2)), (vs * dm * w).sum((1, 2))], 1)
        self.depth = (h * self.wt).sum(3).mean((1, 2))
        up = np.maximum(self.mass - mw, 0.0)              # 水に支えられていない質量
        self.aground = up / self.mass
        # 水面の傾き(付加質量を含む): 線ごとに d dη を積分する。乾いた端の水面は、水のある端より高くしない(岸で静水が押さない)
        width = 2.0 * self.half[:, ::-1, None] / m        # 線 1 本が受け持つ幅
        de, dry = np.diff(e, axis=3), h <= H_DRY
        de = np.where(dry[..., 1:], np.minimum(de, 0.0), de)
        de = np.where(dry[..., :-1], np.maximum(de, 0.0), de)
        f = -self.cm[:, None, None] * RHO * G * width * (seg * de).sum(3)
        # 地面の傾き
        f -= (up * G / m)[:, None, None] * (z[..., -1] - z[..., 0]) / (2.0 * self.half[:, :, None])
        # 抗力: 線(帯)ごとの、物体の軸で見た相対流速(中央の、回転による動きを含む)
        c, s = c[..., 0], s[..., 0]
        wet = dm > H_DRY
        du, dv = (np.where(wet, q - self.v[:, k, None, None], 0.0) for k, q in enumerate((us, vs)))
        rel = [c * du + s * dv, -s * du + c * dv]
        off = self.half[:, ::-1, None] * self.s           # 線の、中心からのずれ
        rel[0][:, 0] += np.where(wet[:, 0], self.spin[:, None] * off[:, 0], 0.0)
        rel[1][:, 1] -= np.where(wet[:, 1], self.spin[:, None] * off[:, 1], 0.0)
        face = np.stack([rel[0][:, 0], rel[1][:, 1]], 1)  # 面に直角な成分
        q = 0.5 * RHO * self.cd[:, None, None] * width * d.max(3) * np.hypot(*rel) * face
        if near[0].size:
            q = q * self._open(shapes, near, np.sign(face.mean(2)))
        f += q
        T = (off[:, 1] * f[:, 1]).sum(1) - (off[:, 0] * f[:, 0]).sum(1)
        c, s = c[:, 0, 0], s[:, 0, 0]
        (fl, fb), (ql, qb) = f.sum(2).T, q.sum(2).T
        return np.stack([c * fl - s * fb, s * fl + c * fb], 1), T, mw, np.stack([c * ql - s * qb, s * ql + c * qb], 1)

    def step(self, flow, dt):
        """dt 秒進める。1 回の移動が、物体のいちばん短い辺の STEP 倍を超えないように分ける"""
        fast = max(np.hypot(*self.v.T).max(), np.hypot(*self.water.T).max())
        sub = min(20, max(1, math.ceil(dt * fast / (STEP * 2.0 * self.half.min()))))
        self.drag[:] = 0.0
        for _ in range(sub):
            shapes = self._shapes()
            near = self._pairs(shapes)
            F, T, mw, drag = self.forces(flow, shapes, near)
            self.drag += drag / sub
            dts = dt / sub
            M = self.mass + (self.cm - 1.0) * mw
            inertia = M * (self.half ** 2).sum(1) / 3.0
            self.v += dts * F / M[:, None]
            self.spin += dts * T / inertia
            push = self._solve(dts, 1.0 / M, 1.0 / inertia, self.mu * np.maximum(self.mass - mw, 0.0) * G * dts, shapes, near)
            self.p += dts * self.v + push
            self.angle += dts * self.spin

    def _solve(self, dt, im, ii, fric, shapes, near):
        """床の摩擦と接触の撃力で速度を直し、重なりを戻す移動 (m) を返す"""
        n = self.n
        con = []
        for a, b in zip(near[0].tolist(), near[1].tolist()):
            if b < a:
                continue
            small = 2.0 * min(shapes[a][4:] + shapes[b][4:])
            hit = contact(shapes[a], shapes[b], STEP * small)
            if hit is None:
                continue
            nx, ny, pts = hit
            for px, py, gap in pts:
                con.append([a, b, nx, ny, px - shapes[a][0], py - shapes[a][1], px - shapes[b][0], py - shapes[b][1], gap, small, 0.0, 0.0])
        nf = len(shapes) - n
        V = [[self.v[i, 0], self.v[i, 1], self.spin[i]] for i in range(n)] + [[0.0, 0.0, 0.0] for _ in range(nf)]
        IM, II = im.tolist() + [0.0] * nf, ii.tolist() + [0.0] * nf
        pre = []
        for a, b, nx, ny, ax, ay, bx, by, gap, *_ in con:
            ra, rb = ax * ny - ay * nx, bx * ny - by * nx
            ta, tb = ax * nx + ay * ny, bx * nx + by * ny               # 接線 (−ny, nx) の腕
            pre.append((ra, rb, ta, tb, 1.0 / (IM[a] + IM[b] + II[a] * ra * ra + II[b] * rb * rb),
                        1.0 / (IM[a] + IM[b] + II[a] * ta * ta + II[b] * tb * tb), -max(gap, 0.0) / dt))
        floor = [[0.0, 0.0, 0.0] for _ in range(n)]
        rub = [i for i in range(n) if fric[i] > 0.0]
        for _ in range(self.iterations if con else 1):
            for i in rub:
                w, J, lim = V[i], floor[i], fric[i]
                ox, oy, oz = J
                jx, jy = ox - w[0] / IM[i], oy - w[1] / IM[i]
                q = math.hypot(jx, jy)
                if q > lim:
                    jx, jy = jx * lim / q, jy * lim / q
                jz = min(lim * self.arm[i], max(-lim * self.arm[i], oz - w[2] / II[i]))
                w[0] += (jx - ox) * IM[i]
                w[1] += (jy - oy) * IM[i]
                w[2] += (jz - oz) * II[i]
                J[:] = jx, jy, jz
            for k, (ra, rb, ta, tb, mn, mt, bias) in zip(con, pre):
                a, b, nx, ny = k[0], k[1], k[2], k[3]
                va, vb = V[a], V[b]
                old = k[10]
                k[10] = max(0.0, old + mn * (bias - (vb[0] - va[0]) * nx - (vb[1] - va[1]) * ny - vb[2] * rb + va[2] * ra))
                j = k[10] - old
                va[0] -= j * nx * IM[a]
                va[1] -= j * ny * IM[a]
                va[2] -= j * ra * II[a]
                vb[0] += j * nx * IM[b]
                vb[1] += j * ny * IM[b]
                vb[2] += j * rb * II[b]
                old, lim = k[11], MU_BODY * k[10]
                k[11] = min(lim, max(-lim, old - mt * ((va[0] - vb[0]) * ny + (vb[1] - va[1]) * nx + vb[2] * tb - va[2] * ta)))
                j = k[11] - old
                va[0] += j * ny * IM[a]
                va[1] -= j * nx * IM[a]
                va[2] -= j * ta * II[a]
                vb[0] -= j * ny * IM[b]
                vb[1] += j * nx * IM[b]
                vb[2] += j * tb * II[b]
        for i in range(n):
            self.v[i], self.spin[i] = V[i][:2], V[i][2]
        push = np.zeros((n, 2))
        for a, b, nx, ny, *_, gap, small, _, _ in con:    # 重なりの一部を、速度を変えずに戻す
            over = 0.2 * max(0.0, -gap - 0.002 * small) / (IM[a] + IM[b])
            push[a] -= over * IM[a] * np.array([nx, ny])
            if b < n:
                push[b] += over * IM[b] * np.array([nx, ny])
        return push

    def reaction(self, x0, y0, dx, dy, h, u, v, n0):
        """抗力の反作用に等しい、粗度の 2 乗の増分(格子の窓と同じ形)。n0 は元の粗度。

        物体の下のセルに、抗力のうち水の流れの向きの成分を配る(流れを速める向きには返せない)。計算本体は、辺の粗度を両側の
        セルの平均で求めるので、物体の縁のセルの増分は、そのままでは小さくしか効かない。辺ごとに実際にかかる力を数え、両側の
        セルに f の比で割り振った合計が f に等しくなるように、増分を直す。
        """
        ny, nx = h.shape
        speed = np.maximum(np.hypot(u, v), 1.0e-3)
        f = np.zeros(h.shape)                             # セルごとに返す力 (N)
        for i in range(self.n):
            if not self.drag[i].any():
                continue
            c, s = math.cos(self.angle[i]), math.sin(self.angle[i])
            mx, my = (max(12, 4 * math.ceil(2.0 * q / min(dx, dy))) for q in self.half[i])
            gx = np.tile((2.0 * np.arange(mx) + 1.0) / mx - 1.0, my) * self.half[i, 0]
            gy = np.repeat((2.0 * np.arange(my) + 1.0) / my - 1.0, mx) * self.half[i, 1]
            ii = np.floor((self.p[i, 0] + c * gx - s * gy - x0) / dx + 0.5).astype(int)
            jj = np.floor((self.p[i, 1] + s * gx + c * gy - y0) / dy + 0.5).astype(int)
            ok = (ii >= 0) & (ii < nx) & (jj >= 0) & (jj < ny)
            share = np.bincount(jj[ok] * nx + ii[ok], minlength=nx * ny).reshape(ny, nx) * (h > H_DRY)
            q = share > 0
            f[q] += np.maximum(0.0, self.drag[i, 0] * u[q] + self.drag[i, 1] * v[q]) / speed[q] * share[q] / max(share.sum(), 1)
        if not f.any():
            return f
        w = np.where(h > H_DRY, RHO * dx * dy * G / np.cbrt(np.maximum(h, H_DRY)), 0.0)     # 粗度の 2 乗 1 あたりの摩擦力
        wx, wy = w * u ** 2, w * v ** 2
        add = np.where(f > 0, f / np.maximum(w * speed ** 2, 1.0e-30), 0.0)
        for _ in range(4):
            n = np.sqrt(n0 ** 2 + add)
            felt = np.zeros(h.shape)
            for a, b, kx, ky in EDGES:
                e = ((n[a] + n[b]) ** 2 - (n0[a] + n0[b]) ** 2) / 8.0 * (kx * (wx[a] + wx[b]) + ky * (wy[a] + wy[b]))
                e = e / np.maximum(f[a] + f[b], 1.0e-30)
                felt[a] += e * f[a]
                felt[b] += e * f[b]
            add = add * np.where(felt > 0, f / np.maximum(felt, 1.0e-30), 1.0)
        return add


def read_table(path):
    """CSV(# の行を飛ばし、1 行目が列名)を辞書の並びで返す"""
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(ln for ln in f if ln.strip() and not ln.startswith("#")))


def inside(shape, px, py):
    """点が四角 (x, y, cos, sin, 長さ/2, 幅/2) の中にあるか"""
    x, y, c, s, hx, hy = shape
    return (np.abs(c * (px - x) + s * (py - y)) <= hx) & (np.abs(-s * (px - x) + c * (py - y)) <= hy)


def run(param, bodies, fixed=(), reaction=False, every=0.0, watch=None):
    """param のケースを最後まで進めながら物体を動かし、(時刻ごとの記録, Bodies) を返す。

    every: 記録の間隔 (s。0 なら毎ステップ)。watch(model, bodies) は毎ステップの後に呼ぶ関数(検証・表示用)。
    中心が格子の外へ出た物体は、そこで計算をやめる(記録もそこまで。最後の物体が出たら、粗度を元に戻す)。
    """
    B = Bodies(bodies, fixed)
    rows = []
    with ENCflow(param) as m:
        (dy, dx), (yo, xo), (ny, nx) = m.grid_spacing, m.grid_origin, m.grid_shape
        x0, y0 = xo + 0.5 * dx, yo + 0.5 * dy             # 南西の端のセルの中心

        def inner():
            return ((B.p > (xo, yo)) & (B.p < (xo + nx * dx, yo + ny * dy))).all(1)

        if not inner().all():
            raise ValueError("body %s starts outside the grid" % B.names[int(np.argmin(inner()))])
        B._grid(int(min(24, max(6, math.ceil(2.0 * B.half.max() / min(dx, dy))))))
        X, Y = np.meshgrid(x0 + np.arange(nx) * dx, y0 + np.arange(ny) * dy)
        solid = np.zeros((ny, nx), bool)
        for q in B.fixed:
            solid |= inside(q, X, Y)
        rough = m.get2d(VAR_MANNING_N) if reaction else None      # 元の粗度

        def record():
            for i in range(B.n):
                rows.append((m.time, B.names[i], B.p[i, 0], B.p[i, 1], math.degrees(B.angle[i]), B.v[i, 0], B.v[i, 1],
                             math.degrees(B.spin[i]), B.water[i, 0], B.water[i, 1], B.depth[i], B.aground[i]))

        record()
        t_next = m.time + every
        while m.time < m.end_time - 0.5 * m.time_step:
            dt = m.time_step
            m.update()
            if B.n:
                h, u, v, z = (m.get2d(k) for k in (VAR_DEPTH, VAR_VELOCITY_X, VAR_VELOCITY_Y, VAR_ELEVATION))
                j0, j1, i0, i1 = B.window(x0, y0, dx, dy, nx, ny)
                w = np.s_[j0:j1, i0:i1]
                B.step(Flow(x0 + i0 * dx, y0 + j0 * dy, dx, dy, h[w], u[w], v[w], z[w], solid[w]), dt)
                if not inner().all():
                    B.keep(inner())
                if reaction:                              # 次のステップの粗度に、抗力の反作用を足す
                    n = rough.copy()
                    if B.n:
                        add = B.reaction(x0 + i0 * dx, y0 + j0 * dy, dx, dy, h[w], u[w], v[w], rough[w])
                        n[w] = np.minimum(np.sqrt(rough[w] ** 2 + add), np.maximum(N_MAX, rough[w]))
                    m.set(VAR_MANNING_N, n)
            if watch is not None:
                watch(m, B)
            if m.time >= t_next - 0.5 * dt or m.time >= m.end_time - 0.5 * dt:
                record()
                t_next += every
    return rows, B


def main(argv=None):
    ap = argparse.ArgumentParser(description="Example of rigid rectangular bodies drifting in ENCflow through BMI (developer.md, section 258).")
    ap.add_argument("param", help="parameter file of the case")
    ap.add_argument("bodies", help="CSV of the bodies: name,x,y,angle,length,width,mass[,cd,cm,mu]")
    ap.add_argument("--fixed", help="CSV of fixed rectangles: x,y,angle,length,width")
    ap.add_argument("--reaction", action="store_true", help="return the drag to the flow as extra roughness under the bodies")
    ap.add_argument("--csv", default="drift.csv", help="output (default: drift.csv)")
    ap.add_argument("--every", type=float, default=0.5, help="output interval (s)")
    a = ap.parse_args(argv)
    try:
        rows, B = run(a.param, read_table(a.bodies), read_table(a.fixed) if a.fixed else (), a.reaction, a.every)
    except (BmiError, OSError, KeyError, ValueError) as e:
        print("drift_bodies: %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1
    with open(a.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for r in rows:
            w.writerow(["%.6g" % r[0], r[1]] + ["%.6f" % q for q in r[2:]])
    for i in range(B.n):
        print("body %s: x %.3f, y %.3f, angle %.1f deg, speed %.3f m/s, %.0f %% of the weight on the bed"
              % (B.names[i], B.p[i, 0], B.p[i, 1], math.degrees(B.angle[i]), math.hypot(*B.v[i]), 100.0 * B.aground[i]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
