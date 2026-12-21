#!/usr/bin/env python3
"""breach_forest: 破堤の氾濫流を水害防備林で抑える水槽の実験(重枝ら 2002)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_dx<格子>/)と設定(param_<ケース>.txt)
                                       を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: veg noveg)

ケース名は <樹林>[_<感度>...]。
  樹林   veg = 家屋と水害防備林(論文の Case 2)、noveg = 家屋だけ(Case 1)
  感度   _cd1 = 円柱の抗力係数 C_D を 1.0(単独の円柱の値。既定は論文の 1.29)
         _x2 = C_D·a を 2 倍
         _dx05 = 格子 0.5 cm(既定 1 cm。計算は TT_FINE 秒まで)
         _fv1 = 乾いた床へ進む前縁の遅れを減らす f_front_velocity = 1(&list_enc。入力は既定と同じ)
         _dd5 = 移動限界水深 dd と摩擦項の水深の下限 dv を 1e-5 m(既定 1e-3 m。論文の計算の乾湿の閾値と同じ。
                計算は TT_FINE 秒まで。入力は既定と同じ)
         _dx10・_dx25 = 家屋を解像しない粗い格子 10・25 cm(家屋は空隙率と寸法で表す。下の「粗い格子」)
         _dg2 = 粗い格子の家屋の抗力係数 cd を 2.0(正方形断面の柱の値。既定 1.0)
  param.txt は veg(格子 1 cm)の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・計算の終了・入力・
  結果の場所の行を差し替えて書く(_fv1 は &list_enc を、_dd5 は &list_sysparam の dd・dv を、_dg2 は cd を足す)。

座標: 論文の座標(x = 隔壁の上流の面(原点 O)から下流向き、y = ゲートの中心線から論文の図の上向き)を、そのまま計算の
東と北にとる(ラスタの 1 行目が y の大きい側)。セルの境界は x・y が格子間隔の整数倍の位置にあり、家屋の辺とゲートの端が
セルの境界に乗る。

入力の作り方(README の「入力の作り方」):
  領域     貯水槽(x = −1.93〜0 m、y = −2.24〜0.74 m)、隔壁(x = 0〜0.085 m)のゲート(|y| < 0.25 m)、氾濫部の台
           (x = 0.085〜2.875 m、y = −2.05〜0.55 m)。底はどれも高さ 0(水平)。隔壁・家屋と、台の縁より外は領域の外
           (壁)にする。隔壁はセルの中心が x = 0〜0.085 m にあるセル(格子 1 cm では厚さ 0.09 m)。
  段落ち   台の北・南・東の縁の外(格子の枠まで)を地盤高 Z_MOAT の低い床にし、格子の枠の北・南・東の辺を自由流出
           (f_bc_n・f_bc_s・f_bc_e = 1)にする。台の縁を越えた水は低い床へ落ち、枠から出ていく(段の先を普通のセルに
           する形。test/brink と同じ)。常に空の水位規定セル(水位 −999 m)を段の先に置くと、段を落ちる流量が限界流の
           4 割ほどに絞られて台の縁に水がたまる(README の「精度の限界」)ので、使わない。
  家屋     一辺 0.06 m の角柱 10 棟(上流の面 x = 0.96・1.11 m の 2 列、中心 y = 0・±0.15・±0.30 m)のセルを領域の外に
           する(高さ 0.2 m で水をかぶらない)。
  樹林     直径 0.01 m の円柱 42 本(4 列の千鳥。中心間隔 S = 0.10 m の正三角形)を、C_D·a = C_D n' D の 1 層で与える
           (n' = 2/(√3 S²) = 115.5 本/m²、C_D = 1.29。論文の表 1)。範囲は 4 列を囲む長方形(端の円柱から間隔の半分の
           余白)のうち隔壁より下流の部分で、セルが範囲にかかる面積の割合で重みをつける。円柱は水面から出ている
           (高さ 0.15 m)。
  初期     貯水槽に水深 0.2 m。ほかは乾いている。ゲートは t = 0 に瞬時に開く(実験は約 0.1 s で開けた)。
  計測     計測点 a〜e は論文の図 1 の位置。プローブはセルの値を補間しないので、点を囲むセル中心(点がセルの中心なら 1 つ、
           境界に乗ると 2 つ、角に乗ると 4 つ)にプローブを置き、plot_results.py が双 1 次の重みで平均する(重みは
           probes.csv)。

粗い格子(_dx10・_dx25。README の「家屋を解像しない粗い格子」):
  配置     セルの境界を隔壁の下流の面(台の上流の縁 x = 0.085 m)とゲートの端(y = ±0.25 m)に乗せる。隔壁は 1 列の
           セル(厚さ Δx。貯水槽の側に厚くなる)。貯水槽の南北の壁は近いセルの境界に移し(y = −2.25〜0.75 m)、面積が
           実験に最も近くなる列の数をとる。台の縁は、セルの中心が台の中にあるセルを台にする(最も近いセルの境界に移る)。
           枠は、貯水槽の西・北・南に壁の 1 列、台の東に低い床の 1 列を置く。
  家屋     穴にせず、家屋の空隙率 fn_gv(セルの中で家屋に覆われていない面積の割合。家屋の正方形とセルの重なりの面積から
           求める)と家屋の平均寸法 fn_bb(家屋の一辺 0.06 m。家屋のないセルも同じ値で埋める)で表す。抗力の係数は既定
           (cd = 1.0、kk = 1.0。_dg2 は cd = 2.0)。
  樹林     格子 1 cm と同じく、セルが樹林の範囲にかかる面積の割合で C_D·a に重みをつける。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_shigeeda")

# ---- 実験(論文の図 1・図 2・表 1)
H_R = 0.20                       # 貯水槽の水深 (m)
X_RES = -1.93                    # 貯水槽の上流の壁(x = 0 は隔壁の上流の面 O)
Y_RES = (-2.24, 0.74)            # 貯水槽の南北の壁(幅 2.98 m。図 1 の 0.75 m・2.25 m は壁の線までの寸法)
X_PART = 0.085                   # 隔壁の下流の面(隔壁の厚さ)
GATE = 0.25                      # ゲートの半幅(幅 0.50 m)
X_PLAT = 2.875                   # 台の下流の縁(長さ 2.79 m)
Y_PLAT = (-2.05, 0.55)           # 台の南北の縁(幅 2.60 m。槽の壁から 0.19 m)
HOUSE_X = (0.96, 1.11)           # 家屋の上流の面の x(2 列)
HOUSE_Y = (-0.30, -0.15, 0.0, 0.15, 0.30)   # 家屋の中心の y
HOUSE_W = 0.06                   # 家屋の一辺 (m。高さ 0.2 m)
S_CYL, D_CYL = 0.10, 0.01        # 円柱の中心間隔(正三角形の千鳥)と直径 (m。高さ 0.15 m)
CYL_X = tuple(0.100 + k * S_CYL * math.sqrt(3.0) / 2.0 for k in range(4))   # 円柱の列の x(0.100〜0.360 m)
CYL_Y = 0.50                     # 端の円柱の |y|(奇数列は ±0.50、偶数列は ±0.45 m。計 42 本)
N_CYL = 2.0 / (math.sqrt(3.0) * S_CYL ** 2)  # 本数密度 n'(115.5 本/m²)
CD_BASE = 1.29                   # 円柱の抗力係数(論文の表 1。林ら 2001 の λ との関係)
VEG_TOP = 0.15                   # 層の上端 (m。円柱の高さ)
RN = 0.01                        # Manning の n(論文のアクリルの値)
POINTS = {"a": (0.585, 0.00), "b": (1.335, 0.00), "c": (0.585, -0.50), "d": (0.835, -0.75), "e": (1.135, -1.00)}

# ---- 計算の設定
X_WEST, X_EAST = -1.94, 2.90     # 格子の西・東の枠(外側の壁のセルを含む)
Y_SOUTH, Y_NORTH = -2.25, 0.75   # 格子の南・北の枠
Z_MOAT = -0.10                   # 台の縁の外の低い床の地盤高 (m。台の縁の段落ちの先)
Z_OUT = 0.30                     # 領域の外のセルの地盤高(使われない)
DX_BASE = 0.01
DT_PER_DX = 0.2                  # dt = 0.2 Δx(s。クーラン数の最大は README。time_step)
DT_REC = 0.05                    # プローブの出力の間隔 (s。param.txt の dt_recrd)
TT = 30.0                        # 計算の終了 (s。論文の図 4・5 の範囲)
TT_FINE = 10.0                   # 格子 0.5 cm と移動限界水深の感度の計算の終了 (s)
DD_FINE = "1e-5"                 # 移動限界水深の感度の dd・dv (m。論文の計算の乾湿の閾値)
GRID_TAG = {"dx05": 0.005, "dx10": 0.10, "dx25": 0.25}   # 格子の感度の印と格子間隔 (m)
CD_HOUSE2 = 2.0                  # _dg2 の家屋の抗力係数 cd(正方形断面の柱の値。Hoerner 1965。既定 1.0)
BASE = "veg"
CASES = ["veg", "noveg"]
SENS = ["veg_cd1", "veg_x2", "veg_fv1", "noveg_fv1", "veg_dx05", "noveg_dx05", "veg_dd5", "noveg_dd5",
        "veg_dx10", "noveg_dx10", "veg_dx25", "noveg_dx25", "veg_dx10_dg2", "noveg_dx10_dg2", "veg_dx25_dg2",
        "noveg_dx25_dg2"]
TAGS = ("cd1", "x2", "dx05", "dx10", "dx25", "fv1", "dd5", "dg2")
EPS = 1e-9


def parse_case(name):
    """ケース名から (樹林の有無, 格子, 感度の印の集合) を返す"""
    m = re.fullmatch(r"(veg|noveg)((?:_(?:%s))*)" % "|".join(TAGS), name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    tags = set(re.findall(r"_(%s)" % "|".join(TAGS), m.group(2)))
    if m.group(1) == "noveg" and tags & {"cd1", "x2"}:
        sys.exit(f"make_init.py: case {name} has no vegetation to scale")
    grids = sorted(tags & set(GRID_TAG))
    if len(grids) > 1:
        sys.exit(f"make_init.py: case {name} has more than one grid")
    dx = GRID_TAG[grids[0]] if grids else DX_BASE
    if "dg2" in tags and not coarse(dx):
        sys.exit(f"make_init.py: case {name} has no house porosity to scale (use a coarse grid)")
    return m.group(1) == "veg", dx, tags


def coarse(dx):
    """家屋を解像しない粗い格子か(家屋を空隙率と寸法で表す)"""
    return dx > DX_BASE + EPS


def drag(tags):
    """C_D·a (1/m) と C_D"""
    cd = 1.0 if "cd1" in tags else CD_BASE
    return cd * N_CYL * D_CYL * (2.0 if "x2" in tags else 1.0), cd


def end_time(dx, tags):
    return TT_FINE if dx < DX_BASE - EPS or "dd5" in tags else TT


def time_step(dx):
    """時間刻み (s): 0.2 Δx 以上で最も近い、プローブの出力の間隔 DT_REC を割り切る値(格子 0.5・1・25 cm は 0.2 Δx、
    10 cm は 0.25 Δx。0.2 Δx の 0.02 s では出力の時刻がずれる)"""
    return DT_REC / math.floor(DT_REC / (DT_PER_DX * dx) + 1e-9)


def case_title(name):
    """設定ファイルの見出しに書くケースの説明"""
    veg, dx, tags = parse_case(name)
    t = "家屋と水害防備林" if veg else "家屋だけ(樹林なし)"
    t += "".join(s for k, s in (("cd1", "、C_D = 1.0"), ("x2", "、C_D·a を 2 倍"), ("fv1", "、f_front_velocity = 1"),
                                ("dd5", f"、移動限界水深 {DD_FINE} m"), ("dg2", f"、家屋の抗力係数 {CD_HOUSE2:.1f}"))
                if k in tags)
    return t + f"、格子 {dx * 100:g} cm" + ("(家屋は空隙率と寸法)" if coarse(dx) else "")


def grid_tag(dx):
    return f"dx{dx * 100:g}".replace(".", "p")


def coarse_frame(dx):
    """粗い格子の配置(モジュールの説明の「粗い格子」): 貯水槽の南北の壁の y、貯水槽の列の数、格子の西・南の枠、列・行の数"""
    ys, yn = (GATE + round((y - GATE) / dx) * dx for y in Y_RES)
    nres = int(round(-X_RES * (Y_RES[1] - Y_RES[0]) / ((yn - ys) * dx)))
    nplat = int(round((X_PLAT - X_PART) / dx))
    return {"ys": ys, "yn": yn, "nres": nres, "x_west": X_PART - (nres + 2) * dx, "y_south": ys - dx,
            "nx": nres + nplat + 3, "ny": int(round((yn - ys) / dx)) + 2}


def frame(dx):
    """格子の (西の枠の x, 南の枠の y, 列の数, 行の数)"""
    if coarse(dx):
        f = coarse_frame(dx)
        return f["x_west"], f["y_south"], f["nx"], f["ny"]
    return X_WEST, Y_SOUTH, int(round((X_EAST - X_WEST) / dx)), int(round((Y_NORTH - Y_SOUTH) / dx))


def geometry(dx):
    """格子の大きさと、セル中心の x・y(配列は行 0 が南)"""
    x_west, y_south, nx, ny = frame(dx)
    xc = x_west + (np.arange(nx) + 0.5) * dx
    yc = y_south + (np.arange(ny) + 0.5) * dx
    return nx, ny, xc, yc


def regions(dx):
    """領域の部分のマスク(行 0 が南)の辞書: res = 貯水槽、gate = ゲート、plat = 台、moat = 台の外の低い床、house = 家屋"""
    nx, ny, xc, yc = geometry(dx)
    X, Y = np.meshgrid(xc, yc)
    if coarse(dx):                                # 隔壁は 1 列、家屋は穴にしない(空隙率)
        f = coarse_frame(dx)
        res = (X > X_PART - (f["nres"] + 1) * dx) & (X < X_PART - dx) & (Y > f["ys"]) & (Y < f["yn"])
        gate = (X > X_PART - dx) & (X < X_PART) & (np.abs(Y) < GATE)
    else:
        res = (X > X_RES) & (X < 0.0) & (Y > Y_RES[0]) & (Y < Y_RES[1])
        gate = (X > 0.0) & (X < X_PART + EPS) & (np.abs(Y) < GATE)
    inx = (X > X_PART + EPS) & (X < X_PLAT + EPS)
    iny = (Y > Y_PLAT[0]) & (Y < Y_PLAT[1])
    plat = inx & iny
    moat = (X > X_PART + EPS) & ~plat             # 隔壁より下流で台の外(格子の枠まで)
    house = np.zeros_like(plat)
    for x0 in HOUSE_X if not coarse(dx) else ():
        for y0 in HOUSE_Y:
            house |= (X > x0) & (X < x0 + HOUSE_W) & (np.abs(Y - y0) < HOUSE_W / 2.0)
    return {"res": res, "gate": gate, "plat": plat & ~house, "moat": moat, "house": house, "X": X, "Y": Y}


def veg_fraction(dx):
    """樹林の範囲(4 列を囲む長方形のうち隔壁より下流)にセルがかかる面積の割合(行 0 が南)"""
    nx, ny, xc, yc = geometry(dx)
    half = S_CYL * math.sqrt(3.0) / 4.0                  # 列の間隔の半分
    xa, xb = max(CYL_X[0] - half, X_PART), CYL_X[-1] + half
    ya, yb = -CYL_Y - S_CYL / 2.0, CYL_Y + S_CYL / 2.0
    fx = np.clip(np.minimum(xc + dx / 2, xb) - np.maximum(xc - dx / 2, xa), 0.0, None) / dx
    fy = np.clip(np.minimum(yc + dx / 2, yb) - np.maximum(yc - dx / 2, ya), 0.0, None) / dx
    return np.outer(fy, fx)


def house_porosity(dx):
    """家屋の空隙率(セルの中で家屋に覆われていない面積の割合。行 0 が南)。家屋の正方形とセルの重なりの面積から求める"""
    nx, ny, xc, yc = geometry(dx)
    cover = np.zeros((ny, nx))
    for x0 in HOUSE_X:
        for y0 in HOUSE_Y:
            fx = np.clip(np.minimum(xc + dx / 2, x0 + HOUSE_W) - np.maximum(xc - dx / 2, x0), 0.0, None)
            fy = np.clip(np.minimum(yc + dx / 2, y0 + HOUSE_W / 2) - np.maximum(yc - dx / 2, y0 - HOUSE_W / 2), 0.0, None)
            cover += np.outer(fy, fx)
    return 1.0 - cover / (dx * dx)


def probes_for(dx, ok):
    """計測点ごとの (点, セルの列 i, 行 j(行 0 が南), 重み) の並び。重みは点を囲むセル中心の双 1 次の重み"""
    out = []
    x_west, y_south = frame(dx)[:2]
    for name, (px, py) in POINTS.items():
        ax = round((px - x_west) / dx - 0.5, 6)
        ay = round((py - y_south) / dx - 0.5, 6)
        i0, j0 = math.floor(ax), math.floor(ay)
        wx, wy = ax - i0, ay - j0
        cand = [(i0, j0, (1 - wx) * (1 - wy)), (i0 + 1, j0, wx * (1 - wy)), (i0, j0 + 1, (1 - wx) * wy),
                (i0 + 1, j0 + 1, wx * wy)]
        cells = [(i, j, w) for i, j, w in cand if w > 1e-6]
        if not all(ok[j, i] for i, j, _ in cells):
            sys.exit(f"make_init.py: point {name} touches a cell outside the domain")
        out += [(name, i, j, w) for i, j, w in cells]
    return out


def build_grid(dx):
    """input_dx<格子>/ に地盤高・領域・初期水深・プローブを書き、(入力のフォルダ, 情報の辞書) を返す"""
    ddir = os.path.join(HERE, "input_" + grid_tag(dx))
    os.makedirs(ddir, exist_ok=True)
    nx, ny, xc, yc = geometry(dx)
    r = regions(dx)
    mask = r["res"] | r["gate"] | r["plat"] | r["moat"]
    z = np.where(r["moat"], Z_MOAT, np.where(mask, 0.0, Z_OUT))
    h = np.where(r["res"], H_R, 0.0)
    np.savetxt(os.path.join(ddir, "z.txt"), z[::-1], fmt="%.2f")              # ファイルは 1 行目が北
    np.savetxt(os.path.join(ddir, "mask.txt"), mask[::-1].astype(int), fmt="%d")
    np.savetxt(os.path.join(ddir, "hinit.txt"), h[::-1], fmt="%.2f")
    probes = probes_for(dx, r["plat"])
    with open(os.path.join(ddir, "record.txt"), "w") as f:
        f.write("! make_init.py が書いたプローブ(セル番号。行は北から)。計測点との対応と重みは probes.csv\n"
                "&list_record\n")
        for n, (_, i, j, _) in enumerate(probes, 1):
            f.write(f"  pbxy(:,{n}) = {i + 1}, {ny - j}\n")
        f.write("/\n")
    with open(os.path.join(ddir, "probes.csv"), "w") as f:
        f.write(f"# dx={dx:g} nx={nx} ny={ny} x_west={frame(dx)[0]:g} y_south={frame(dx)[1]:g}\n")
        f.write("# point = 計測点(同じ点のプローブを重み w で平均する)。x・y = プローブのセル中心(論文の座標 m)\n")
        f.write("no,point,w,x,y\n")
        for n, (name, i, j, w) in enumerate(probes, 1):
            f.write(f"{n},{name},{w:.4f},{xc[i]:.4f},{yc[j]:.4f}\n")
    vfrac = veg_fraction(dx) * r["plat"]
    vegarea = float(vfrac.sum() * dx * dx)
    ncyl = 2 * (2 * round(CYL_Y / S_CYL) + 1) + 2 * (2 * round(CYL_Y / S_CYL))
    print(f"{os.path.relpath(ddir, HERE)}: nx = {nx}, ny = {ny}, cells = {int(mask.sum())} (reservoir "
          f"{int(r['res'].sum())}, gate {int(r['gate'].sum())}, platform {int(r['plat'].sum())}, low floor "
          f"{int(r['moat'].sum())}, house cells {int(r['house'].sum())}), probes = {len(probes)}, vegetated area = "
          f"{vegarea:.4f} m2 ({vegarea * N_CYL:.1f} of {ncyl} cylinders at {N_CYL:.1f} per m2)")
    if coarse(dx):                                # 家屋の空隙率と寸法
        gv = house_porosity(dx)
        np.savetxt(os.path.join(ddir, "gv.txt"), gv[::-1], fmt="%.4f")
        np.savetxt(os.path.join(ddir, "bb.txt"), np.full(gv.shape, HOUSE_W)[::-1], fmt="%.2f")
        print(f"  houses as porosity: {int((gv < 1.0 - EPS).sum())} cells, gv {gv.min():.3f}-1, covered area "
              f"{float(((1.0 - gv) * dx * dx).sum()):.4f} m2 ({len(HOUSE_X) * len(HOUSE_Y)} houses of "
              f"{HOUSE_W * HOUSE_W:.4f} m2); reservoir area {float(r['res'].sum() * dx * dx):.4f} m2 "
              f"(experiment {-X_RES * (Y_RES[1] - Y_RES[0]):.4f} m2)")
    return ddir, {"nx": nx, "ny": ny, "vfrac": vfrac, "cells": int(mask.sum())}


def write_veg(ddir, info, tags):
    """樹林の C_D·a (1/m) と層の上端のラスタを書き、ファイルの名前の接尾辞を返す"""
    cda, cd = drag(tags)
    suffix = "veg" + "".join(f"_{k}" for k in ("cd1", "x2") if k in tags)
    np.savetxt(os.path.join(ddir, f"vd1_{suffix}.txt"), (cda * info["vfrac"])[::-1], fmt="%.4f")
    np.savetxt(os.path.join(ddir, "vt1.txt"), np.full(info["vfrac"].shape, VEG_TOP)[::-1], fmt="%.2f")
    print(f"  vegetation {suffix}: C_D = {cd:g}, C_D a = {cda:.4f} 1/m")
    return suffix


def write_geoinfo(ddir, dx, info, suffix):
    """geoinfo_<接尾辞>.txt を書いて名前を返す"""
    def kv(text, com):                          # 注釈の桁をそろえる
        return f"  {text}".ljust(31) + "! " + com + "\n"

    name = f"geoinfo_{suffix or 'noveg'}.txt"
    with open(os.path.join(ddir, name), "w") as f:
        f.write(f"! make_init.py が書いた格子(格子 {dx * 100:g} cm、有効なセル {info['cells']})\n&list_geoinfo\n"
                f"  nx = {info['nx']}\n  ny = {info['ny']}\n  dx = {dx:g}\n  dy = {dx:g}\n  f_ztype = 1\n"
                + kv("fn_z = 'z.txt'", f"地盤高 (m。水平な底 0、台の縁の外の低い床 {Z_MOAT:g})")
                + "  f_masktype = 1\n"
                + kv("fn_mask = 'mask.txt'", "領域(貯水槽・ゲート・台・台の外の低い床。隔壁" +
                     ("は 0。家屋は空隙率で表す)" if coarse(dx) else "・家屋は 0)"))
                + "  f_rntype = 0\n" + kv(f"rn0 = {RN:g}", "Manning の n(論文)"))
        if coarse(dx):
            f.write(kv("fn_gv = 'gv.txt'", "家屋の空隙率(セルの中で家屋に覆われていない面積の割合)"))
            f.write(kv("fn_bb = 'bb.txt'", f"家屋の平均寸法 (m。家屋の一辺 {HOUSE_W:g}。家屋のないセルも同じ値)"))
        if suffix:
            f.write(kv(f"fn_vegdrag1 = 'vd1_{suffix}.txt'", "円柱の配列の C_D·a (1/m)"))
            f.write(kv("fn_vegtop1 = 'vt1.txt'", f"層の上端 (m。円柱の高さ {VEG_TOP:g}。水面より高い)"))
        f.write("/\n")
    return name


def write_boundary(ddir):
    """格子の枠の辺の境界を書いて名前を返す"""
    name = "boundary.txt"
    with open(os.path.join(ddir, name), "w") as f:
        f.write("! make_init.py が書いた境界。台の縁の外の低い床が格子の枠の北・南・東に接し、そこから水が出る\n"
                "! (西の枠と、貯水槽の北・南の 1 列は領域の外なので壁)\n"
                "&list_bound_edge\n  f_bc_n = 1                ! 自由流出\n  f_bc_s = 1\n  f_bc_e = 1\n/\n")
    return name


def write_param(name, ddir, dx, geo):
    """param.txt(veg の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    if name == BASE:
        return
    rel = os.path.relpath(ddir, HERE)
    veg, _, tags = parse_case(name)
    tt = end_time(dx, tags)
    # 差し替えは キー → (値, 注釈)。注釈が None なら雛形の注釈を残す
    dt = time_step(dx)
    rep = {"dt": (f"{dt:g}", None if abs(dt - DT_PER_DX * dx) < EPS else
                  f"時間刻み (s)。dt = {dt / dx:g} Δx(0.2 Δx では出力の時刻が刻みの倍数にならない)"),
           "tt": (f"{tt:g}", None if tt == TT else f"計算終了 (s。この感度のケースは計算の時間を抑えるため "
                                                    f"{tt:g} s まで。t = 0 にゲートが開く)"),
           "fn_geoinfo": (f"'{rel}/{geo}'", ("格子・地盤高・領域・粗度・" + ("樹林の抵抗・" if veg else "") +
                                             "家屋の空隙率と寸法" + ("" if veg else "(樹林なし)") + "(make_init.py)")
                          if coarse(dx) else None if veg else "格子・地盤高・領域・粗度(樹林なし。make_init.py)"),
           "fn_boundary": (f"'{rel}/boundary.txt'", None), "fn_record": (f"'{rel}/record.txt'", None),
           "dir_data": (f"'{rel}'", None), "dir_result": (f"'result_{name}'", None)}
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/breach_forest:"):       # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは veg" in st:                       # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in rep:
            head, _, tail = line.partition("=")
            vc = tail.split("!", 1)
            col = line.index("!") if len(vc) > 1 else 28          # 注釈の桁は雛形の行にそろえる
            val, com = rep[key]
            line = f"{head}= {val}"
            com = com if com is not None else (vc[1].strip() if len(vc) > 1 else None)
            if com:
                line = line.ljust(max(col, len(line) + 1)) + "! " + com
            done.add(key)
        out.append(line)
    missing = set(rep) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    if "dd5" in tags:                                      # 移動限界水深の感度: &list_sysparam に dd・dv を足す
        k = next(i for i, line in enumerate(out) if line.strip().startswith("f_check_cfl"))
        out[k + 1:k + 1] = [f"  dd = {DD_FINE}".ljust(28) + "! 移動限界水深 (m。既定 1e-3。論文の計算の乾湿の閾値と同じ)",
                            f"  dv = {DD_FINE}".ljust(28) + "! 摩擦項の水深の下限 (m。既定 1e-3。dd と同程度にする)"]
    if "dg2" in tags:                                      # 家屋の抗力係数: &list_sysparam に cd を足す
        k = next(i for i, line in enumerate(out) if line.strip().startswith("f_check_cfl"))
        out.insert(k + 1, f"  cd = {CD_HOUSE2:.1f}".ljust(28) + "! 家屋の抗力係数(既定 1.0。正方形断面の柱の値)")
    if "fv1" in tags:                                      # 前縁の流速の感度: &list_enc を足す
        k = next(i for i, line in enumerate(out) if line.strip().startswith("fn_initial"))
        out.insert(k + 1, "  fn_enc = '-'              ! 浅水流の計算の調整(下の &list_enc。前縁の流速)")
        out += ["", "&list_enc", "  f_front_velocity = 1      ! 乾いた床へ進む前縁の遅れを減らす(既定 0)", "/"]
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS
    built, vegs = {}, {}
    for name in names:
        veg, dx, tags = parse_case(name)
        if dx not in built:
            built[dx] = build_grid(dx)
            write_boundary(built[dx][0])
        ddir, info = built[dx]
        suffix = None
        if veg:
            key = (dx, tuple(sorted(tags & {"cd1", "x2"})))
            if key not in vegs:
                vegs[key] = write_veg(ddir, info, tags)
            suffix = vegs[key]
        geo = write_geoinfo(ddir, dx, info, suffix)
        write_param(name, ddir, dx, geo)


if __name__ == "__main__":
    main()
