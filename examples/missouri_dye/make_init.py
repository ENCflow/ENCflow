#!/usr/bin/env python3
"""missouri_dye: ミズーリ川の染料の試験(Yotsukura・Fischer・Sayre 1970)の入力と設定を作る

  python3 make_init.py                 すべてのケースの入力(input_<格子>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: bridge fine)

ケース(CASES と SENS)
  bridge     橋の、右岸から 200 ft の所に染料を入れる。横断の混合 0.6 h u*。格子は流れの方向 16 m × 横断 4 m(基準)
  sec1       染料を、断面 1(橋の 516 m 下流)で測った分布のとおりに入れる。報告書の計算と同じ始め方
  straight   sec1 の混合を、まっすぐな水路の値 0.15 h u* にする
  nomix      sec1 で、混合係数を与えない(格子の数値拡散だけ)
  感度(sec1 から 1 つだけ変える)
  flat       川底を平らにする(みお筋がない)
  rough      粗度を砂堆のある川床の値 0.020 にする
  visc       流れの計算に、横断の運動量の混合(渦粘性 0.6 h u*)を入れる
  coarse     格子を流れの方向 32 m × 横断 8 m にする
  long       格子を流れの方向 32 m × 横断 4 m にする
  fine       格子を流れの方向 16 m × 横断 2 m にする
  plan8      川を伸ばさず、地図の上の形のまま、8 m の正方形の格子で計算する
  plan8_flux0  plan8 で、染料を、水の計算の流量のまま運ぶ(f_scalar_flux = 0。既定は、隣の列と混ざらないように組み替えた
             流量で運ぶ)
  param.txt は bridge の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・入力・結果・水質などの行を
  差し替えて書く。

座標: 計算の x は、橋からの流れに沿った距離(東が下流)、y は横断(北が左岸)。橋の位置は x = UP (m)。plan8 と plan8_flux0 は、
x が東、y が北の地図の座標。

入力の作り方(README の「入力の作り方」)。川底は、報告書の計算と同じ仮定で、計測のある 2 断面から作る:
  川幅       10 断面の計測の値を、間は直線でつなぐ。橋の 1,000 ft 上流は 600 ft
  深さの形   橋から断面 5 までは橋の上流の断面、橋の 17,500 ft 下流(マイル 645)はそこの断面、断面 8 と 9 の中間はその左右の
             反転、断面 10 は橋の上流の断面の左右の反転。間は直線でつなぐ。マイル 645 の左岸の 70 ft は除く
  断面積     2 断面の値を同じようにつなぎ、深さを、断面積が合うように伸び縮みさせる
  水面       勾配 0.0002 の直線。地盤高は水面から深さを引いた高さ
  上流端     計測した流速 × 水深の分布の形で、流量 34,500 cfs をセルごとに配る(区間流入)
  下流端     断面 10 の 500 m 先の水位規定セル
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_yotsukura1970")
FT = 0.3048                                # フィート → m


def read_table(name):
    """data_yotsukura1970/ の CSV(# の行を飛ばす)を行の辞書の並びで返す"""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(ln for ln in f if not ln.startswith("#")))


# ---- 試験(報告書の値)
XS = np.array([float(r["x_ft"]) for r in read_table("sections.csv")]) * FT       # 10 断面の橋からの距離 (m)
WS = np.array([float(r["width_ft"]) for r in read_table("sections.csv")]) * FT   # 水面の幅 (m)
HYD = {r["section"]: r for r in read_table("hydraulics.csv")}                    # 流速を測った 2 断面
X_UP, X_645 = (float(HYD[k]["x_ft"]) * FT for k in ("upstream", "mile645"))
DISCHARGE = float(HYD["upstream"]["q_cfs"]) * FT ** 3                             # 流量 (m3/s)
SLOPE = 0.0002                             # 水面の勾配
RATE = 0.151 * 13.05                       # 染料を入れる速さ (g/s): 15.1 % の液を 13.05 mL/s(1 mL を 1 g とみなす)
SOURCE = 200 * FT                          # 染料を入れた所の、右岸からの距離 (m)

# ---- 計算の設定
UP, DOWN = -X_UP, 500.0                    # 橋より上流と、断面 10 より下流に足す長さ (m)
CUT = 70.0                                 # マイル 645 の断面で除く、左岸の浅い所の幅 (ft)
BANK = 20.0                                # 川の外のセルの地盤高 (m)
MARGIN = 1.5                               # 川幅の最大の両側に足すセルの数
RN = 0.015                                 # Manning の n(報告書にある、平らな砂床の値)
MIX = 0.6                                  # 横断の混合係数 / (h u*)
V0 = 1.75                                  # 初期の流速 (m/s。断面の平均の流速)
TT = 10800.0                               # 計算の長さ (s)
GROUPS = 48                                # 区間流入の群の数の上限(計算本体の上限は 50)
MAP_TT = 12600.0                           # 地図の上の形(plan8・plan8_flux0)の計算の長さ (s。静止から始める)

BRIDGE = {"dx": 16.0, "dy": 4.0, "dt": 0.3, "mix": MIX, "start": "bridge", "rn": RN, "bed": "report", "visc": 0.0, "map": False,
          "flux": True}                      # flux = False は f_scalar_flux = 0
SEC1 = dict(BRIDGE, start="sec1")
CASES = {"bridge": BRIDGE, "sec1": SEC1, "straight": dict(SEC1, mix=0.15), "nomix": dict(SEC1, mix=0.0)}
SENS = {"flat": dict(SEC1, bed="flat"), "rough": dict(SEC1, rn=0.020), "visc": dict(SEC1, visc=0.6),
        "coarse": dict(SEC1, dx=32.0, dy=8.0, dt=0.6), "long": dict(SEC1, dx=32.0),
        "fine": dict(SEC1, dy=2.0, dt=0.15), "plan8": dict(SEC1, dx=8.0, dy=8.0, dt=0.6, map=True),
        "plan8_flux0": dict(SEC1, dx=8.0, dy=8.0, dt=0.6, map=True, flux=False)}
ALL = {**CASES, **SENS}
TITLE = {"bridge": "橋の、右岸から 200 ft の所から", "sec1": "断面 1 で測った分布から",
         "straight": "断面 1 から、まっすぐな水路の混合係数", "nomix": "断面 1 から、混合係数なし",
         "flat": "感度: 平らな川底", "rough": "感度: 粗度 0.020(砂堆のある川床)", "visc": "感度: 横断の運動量の混合あり",
         "coarse": "感度: 格子 32 m × 8 m", "long": "感度: 格子 32 m × 4 m", "fine": "感度: 格子 16 m × 2 m",
         "plan8": "感度: 地図の上の形のまま、8 m の正方形の格子",
         "plan8_flux0": "感度: 地図の上の形のまま、8 m の正方形の格子。染料を水の計算の流量のまま運ぶ"}

MIX_NOTE = {"straight": "横断の混合 (h u* の何倍か)。まっすぐな一様な水路の平均の値(Fischer ら 1979)"}

ZG = np.linspace(0.0, 1.0, 2001)           # 左岸からの距離 / 幅


def profile(section, quantity):
    """2 断面の計測の (左岸からの距離 ft, 値) の並び"""
    p = [r for r in read_table("profiles.csv") if r["section"] == section and r["quantity"] == quantity]
    return np.array([[float(r["dist_left_ft"]), float(r["value"])] for r in p])


def shapes():
    """橋の上流とマイル 645 の、(深さの形(ZG の関数。平均 1), 断面積 m2)"""
    out = []
    for name, left in (("upstream", None), ("mile645", CUT)):
        p = profile(name, "depth")
        a, b = p[0, 0] if left is None else left, p[-1, 0]
        d = np.interp(a + ZG * (b - a), p[:, 0], p[:, 1])
        mean = np.trapezoid(d, ZG)
        area = float(HYD[name]["area_ft2"]) if left is None else mean * (b - a)
        out.append((d / mean, area * FT ** 2))
    return out


SHAPE_UP, SHAPE_645 = shapes()


def width(x):
    """川幅 (m)"""
    return np.interp(x, np.r_[X_UP, XS], np.r_[float(HYD["upstream"]["width_ft"]) * FT, WS])


def weights(x):
    """距離 x での、4 つの断面の形の重み: 橋の上流、マイル 645、その左右の反転、橋の上流の左右の反転"""
    p = [XS[4], X_645, (XS[7] + XS[8]) / 2, XS[9]]
    return [np.interp(x, p, w) for w in ([1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1])]


def depth(x, zeta, bed="report"):
    """計測の流量のときの水深 (m)。zeta は左岸からの距離 / 幅(0〜1)"""
    w = weights(x)
    area = (w[0] + w[3]) * SHAPE_UP[1] + (w[1] + w[2]) * SHAPE_645[1]
    if bed == "flat":
        return area / width(x) + 0.0 * zeta
    form = [np.interp(z, ZG, s) for s, z in ((SHAPE_UP[0], zeta), (SHAPE_645[0], zeta), (SHAPE_645[0], 1 - zeta),
                                             (SHAPE_UP[0], 1 - zeta))]
    return sum(a * b for a, b in zip(w, form)) * area / width(x)


def unit_flow(zeta):
    """上流端の、計測した流速 × 水深(比だけを使う)"""
    v, d = profile("upstream", "velocity"), profile("upstream", "depth")
    f = d[0, 0] + zeta * (d[-1, 0] - d[0, 0])
    return np.interp(f, v[:, 0], v[:, 1]) * np.interp(f, d[:, 0], d[:, 1])


def samples(k):
    """断面 k(1〜10)の計測の (左岸からの距離 ft, 濃度 ppb)。左岸から並べ、値のない点は除く"""
    p = np.array([[float(r["dist_left_ft"]), float(r["conc_ppb"])] for r in read_table("concentration.csv")
                  if int(r["section"]) == k and r["conc_ppb"]])
    return p[np.argsort(p[:, 0], kind="stable")]


class Straight:
    """川に沿ってまっすぐに伸ばした格子。x: 橋からの距離、n: 中心線からの距離(左岸の側が正)。行 0 が北(左岸の側)"""

    def __init__(self, opt):
        dx, dy = opt["dx"], opt["dy"]
        self.dx, self.dy = dx, dy
        self.nx = int(np.ceil((UP + XS[-1] + DOWN) / dx))
        self.ny = 2 * int(np.ceil(WS.max() / 2 / dy + MARGIN))
        self.x = (np.arange(self.nx) + 0.5) * dx - UP
        self.n = (self.ny / 2 - np.arange(self.ny) - 0.5) * dy
        zeta = 0.5 - self.n[:, None] / width(self.x)[None, :]
        self.zeta, inside = zeta, (zeta > 0) & (zeta < 1)
        d = np.where(inside, depth(self.x[None, :], np.clip(zeta, 0, 1), opt["bed"]), 0.0)
        self.wet = inside & (d > 0.05)
        self.h = np.where(self.wet, d, 0.0)
        self.level = np.broadcast_to(-SLOPE * (self.x + UP), self.h.shape)
        self.up = np.nonzero(self.wet[:, 0])[0], np.zeros(self.wet[:, 0].sum(), int)          # 上流端のセル (行, 列)
        self.down = np.nonzero(self.wet[:, -1])[0], np.full(self.wet[:, -1].sum(), self.nx - 1)

    def cell(self, x, n):
        """位置 (x, n) を含むセルの (行, 列)"""
        x, n = np.broadcast_arrays(x, n)
        return np.floor(self.ny / 2 - n / self.dy).astype(int), np.floor((x + UP) / self.dx).astype(int)


class Map:
    """地図の上の形のままの格子(plan8)。中心線の上の点と、それに直角な線の上の点の深さを、入ったセルで平均する"""

    def __init__(self, opt):
        self.dx = self.dy = dx = opt["dx"]
        p = np.array([[float(v) for v in r.values()] for r in read_table("centerline.csv")])
        s = np.arange(p[0, 0], p[-1, 0] + 0.1, 2.0)
        x, y = np.interp(s, p[:, 0], p[:, 1]), np.interp(s, p[:, 0], p[:, 2])
        k = np.ones(61) / 61                                          # 折れ目を 120 m の移動平均でならす
        x, y = (np.convolve(np.pad(v, 30, mode="reflect", reflect_type="odd"), k, "valid") for v in (x, y))
        tail = np.arange(2.0, DOWN + 400, 2.0)                        # 下流に、まっすぐな区間を足す
        g = np.hypot(x[-1] - x[-26], y[-1] - y[-26])
        x, y = np.r_[x, x[-1] + (x[-1] - x[-26]) / g * tail], np.r_[y, y[-1] + (y[-1] - y[-26]) / g * tail]
        s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        s -= s[np.argmin(np.hypot(x, y))]
        self.s, self.xc, self.yc = s, x, y
        self.angle = np.unwrap(np.arctan2(np.gradient(x), -np.gradient(y)))              # 流れの向き(南から東回り)
        s_end = XS[-1] + DOWN
        self.y0 = np.interp(-UP, s, y)                                # 北の端は、上流端の中心線の点
        self.ny = int((self.y0 - np.interp(s_end, s, y)) / dx)
        use = (s > -UP - 60) & (s < s_end + 60)
        self.x0 = np.floor((x[use].min() - 130) / dx) * dx
        self.nx = int(np.ceil((x[use].max() + 130 - self.x0) / dx))
        ss, z = np.arange(-UP - 100, s_end + 100, 1.0), (np.arange(400) + 0.5) / 400      # 細かい点: 流れの方向 1 m、幅の 1/400
        w = width(ss)
        n = (0.5 - z)[None, :] * w[:, None]
        j, i = self.cell(ss[:, None], n)
        ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny)
        d = depth(ss[:, None], z[None, :], opt["bed"])
        part = w[:, None] / 400 * (1 + n * np.interp(ss, s, np.gradient(self.angle, s))[:, None])                 # 点の受け持つ面積
        total = [np.bincount((j * self.nx + i)[ok], (part * v)[ok], self.nx * self.ny).reshape(self.ny, self.nx)
                 for v in (np.ones_like(d), d, -SLOPE * (ss[:, None] + UP) + 0 * d)]
        self.wet = total[0] >= 0.5 * dx * dx
        cover = np.where(self.wet, total[0], 1.0)
        self.h = np.where(self.wet, total[1] / cover, 0.0)
        self.level = np.where(self.wet, total[2] / cover, 0.0)
        i = np.nonzero(self.wet[0])[0]
        self.up = np.zeros(len(i), int), i
        k = np.nonzero(self.wet[-1])[0]
        self.down = np.full(len(k), self.ny - 1), k
        self.zeta = np.zeros((1, self.nx))                            # 上流端の行の、左岸からの距離 / 幅
        gx = self.x0 + (np.arange(self.nx) + 0.5) * dx
        near = np.argmin(np.hypot(gx[:, None] - x, self.y0 - dx / 2 - y), axis=1)
        off = (gx - x[near]) * np.cos(self.angle[near]) + (self.y0 - dx / 2 - y[near]) * np.sin(self.angle[near])
        self.zeta[0] = np.clip(0.5 - off / width(s[near]), 0.0, 1.0)

    def point(self, s, n):
        """橋からの距離 s、中心線からの距離 n(左岸の側が正)の、地図の上の座標 (m)"""
        a = np.interp(s, self.s, self.angle)
        return np.interp(s, self.s, self.xc) + np.cos(a) * n, np.interp(s, self.s, self.yc) + np.sin(a) * n

    def cell(self, s, n):
        x, y = self.point(s, n)
        return np.floor((self.y0 - y) / self.dy).astype(int), np.floor((x - self.x0) / self.dx).astype(int)


def make_grid(opt):
    return Map(opt) if opt["map"] else Straight(opt)


def input_dir(opt):
    if opt["map"]:
        return f"input_map{opt['dx']:g}"
    return (f"input_{opt['dx']:g}x{opt['dy']:g}" + ("" if opt["bed"] == "report" else "_" + opt["bed"])
            + ("" if opt["rn"] == RN else f"_n{opt['rn']:g}"))


def source(opt, g):
    """染料を入れるセルの (列, 行, 速さ g/s) の並び(1 始まり)"""
    if opt["start"] == "bridge":
        j, i = g.cell(0.0, SOURCE - width(0.0) / 2)
        return [(int(i) + 1, int(j) + 1, RATE)]
    p, w = samples(1), WS[0]                                          # 断面 1: 計測の濃度 × 流量の分布の形
    n = np.arange(-w / 2 + 0.05, w / 2, 0.1)
    zeta = 0.5 - n / w
    q = np.interp(zeta * w / FT, p[:, 0], p[:, 1]) * unit_flow(zeta)
    j, i = g.cell(XS[0], n)
    cells, k = np.unique(np.stack([i, j]), axis=1, return_inverse=True)
    load = np.bincount(k.ravel(), q)
    keep = load > 0.002 * load.sum()
    return [(int(a) + 1, int(b) + 1, RATE * float(v)) for (a, b), v in zip(cells.T[keep], load[keep] / load[keep].sum())]


def write_grid(opt):
    """input_<格子>/ に地盤高・マスク・初期水深・境界を書く"""
    name = input_dir(opt)
    ddir = os.path.join(HERE, name)
    os.makedirs(ddir, exist_ok=True)
    g = make_grid(opt)
    np.savetxt(os.path.join(ddir, "z.txt"), np.where(g.wet, g.level - g.h, BANK), fmt="%.4f")
    np.savetxt(os.path.join(ddir, "mask.txt"), g.wet.astype(int), fmt="%d")
    np.savetxt(os.path.join(ddir, "h0.txt"), g.h, fmt="%.4f")
    with open(os.path.join(ddir, "geoinfo.txt"), "w", encoding="utf-8") as f:
        f.write(f"! make_init.py が書いた格子\n&list_geoinfo\n  nx = {g.nx}\n  ny = {g.ny}\n  dx = {g.dx:g}\n  dy = {g.dy:g}\n"
                "  f_ztype = 1\n  fn_z = 'z.txt'            ! 地盤高 (m。上流端の水面が 0)\n"
                "  f_masktype = 1\n  fn_mask = 'mask.txt'      ! 河道セル\n"
                "  f_rntype = 0\n  rn0 = " + f"{opt['rn']:g}" + "               ! Manning の n\n/\n")
    row, col = g.up
    q = unit_flow(g.zeta[row, col] if not opt["map"] else g.zeta[0, col])
    q = q / q.sum() * DISCHARGE
    size = int(np.ceil(len(q) / GROUPS))
    with open(os.path.join(ddir, "boundary.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた境界。上流端のセルに、計測した流速 × 水深の分布の形で流量 (m3/s) を配る\n&list_bound_inflow\n")
        for m, k in enumerate(range(0, len(q), size), 1):
            for c, t in enumerate(range(k, min(k + size, len(q))), 1):
                f.write(f"  inflow_cell(:,{c},{m}) = {col[t] + 1}, {row[t] + 1}\n")
            v = q[k:k + size].sum()
            f.write(f"  inflow_val(:,1,{m}) = 0, {v:.4f}\n  inflow_val(:,2,{m}) = 1440, {v:.4f}\n  inflow_dist({m}) = 0\n")
        f.write("/\n! 下流端の水位 (m)\n&list_bound_stage\n  fn_stage_cell(1) = 'downstream.txt'\n"
                f"  stage_eta(1) = {g.level[g.down].mean():.4f}\n/\n")
    with open(os.path.join(ddir, "downstream.txt"), "w", encoding="utf-8") as f:
        f.writelines(f"{i + 1} {j + 1}\n" for j, i in zip(*g.down))
    print(f"{name}: nx = {g.nx}, ny = {g.ny}, {int(g.wet.sum())} channel cells, max depth {g.h.max():.2f} m")
    return g


def param_values(name, opt):
    """param.txt の行の差し替え: 設定の名前 → 値"""
    ddir = input_dir(opt)
    return {"dt": f"{opt['dt']:g}", "tt": f"{MAP_TT if opt['map'] else TT:g}", "fn_geoinfo": f"'{ddir}/geoinfo.txt'",
            "fn_boundary": f"'{ddir}/boundary.txt'", "dir_data": f"'{ddir}'", "dir_result": f"'result_{name}'",
            "u0": f"{0.0 if opt['map'] else V0:g}", "wq_disp_t": f"{opt['mix']:g}"}


def write_param(name, opt, g):
    """param.txt(bridge の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    val, src = param_values(name, opt), source(opt, g)
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/missouri_dye:"):    # 見出しの題名をこのケースのものに
            out.append(line.split("—")[0] + "— " + TITLE[name])
            continue
        if "このファイルは bridge" in st:                # 雛形の説明の行は書かない
            note = True
        if note:
            note = not st.endswith("に作る")
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key == "wq_pt_cell(:,1,1)":                   # 染料を入れるセル
            new = [f"  wq_pt_cell(:,1,{n}) = {i}, {j}" for n, (i, j, _) in enumerate(src, 1)]
            if name == "bridge" and new[0].strip() != line.partition("!")[0].strip():
                sys.exit(f"make_init.py: param.txt has '{line.partition('!')[0].strip()}', expected '{new[0].strip()}'")
            out += [line] if name == "bridge" else new
            continue
        if key == "wq_pt_load(1)":
            new = [f"  wq_pt_load({n}) = {q:.4f}" for n, (_, _, q) in enumerate(src, 1)]
            if name == "bridge" and new[0].strip() != line.partition("!")[0].strip():
                sys.exit(f"make_init.py: param.txt has '{line.partition('!')[0].strip()}', expected '{new[0].strip()}'")
            out += [line] if name == "bridge" else new
            continue
        if key == "wq_disp_t" and opt["mix"] == 0:       # 混合係数を与えない
            done.add(key)
            continue
        if key == "f_scalar_scheme" and opt["visc"]:     # 横断の運動量の混合
            out += [line, "  f_diffusion_term = 2      ! 横断の運動量の混合(渦粘性)",
                    f"  p_diffusion_alpha = {opt['visc']:g}   ! 渦粘性 / (h u*)"]
            continue
        if key == "f_scalar_scheme" and not opt["flux"]: # 運ぶ流量を組み替えない
            out += [line, "  f_scalar_flux = 0         ! 染料を運ぶ流量: 水の計算の流量のまま(既定は、隣の列と混ざらないように組み替える)"]
            continue
        if key in val:
            head, _, tail = line.partition("=")
            _, bar, com = tail.partition("!")
            if key == "wq_disp_t" and name in MIX_NOTE:
                com = MIX_NOTE[name]
            new = f"{head}= {val[key]}"
            if name == "bridge" and new.strip() != line.partition("!")[0].strip():
                sys.exit(f"make_init.py: param.txt has '{line.partition('!')[0].strip()}', expected '{new.strip()}'")
            out.append(new.ljust(max(line.index("!"), len(new) + 1)) + "! " + com.strip() if bar else new)
            done.add(key)
            continue
        out.append(line)
    if set(val) - done:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(set(val) - done)}")
    if name == "bridge":                                 # bridge は param.txt をそのまま使う(値の照合だけ)
        return
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names, built = sys.argv[1:] or list(ALL), {}
    for name in names:
        if name not in ALL:
            sys.exit(f"make_init.py: unknown case {name}")
        opt = ALL[name]
        if input_dir(opt) not in built:
            built[input_dir(opt)] = write_grid(opt)
        write_param(name, opt, built[input_dir(opt)])
    print(f"wrote the parameter files of {len(names)} cases (bridge uses param.txt)")


if __name__ == "__main__":
    main()
