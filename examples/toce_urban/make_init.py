#!/usr/bin/env python3
"""toce_urban: Toce 川模型の市街地の洪水実験(Testa ら 2007)の入力と設定を作る

  python3 make_init.py                 CASES のすべてのケースの入力(input_<格子>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: ma_h ms_h_dx1p25 oa_h_r45)

ケース名は <地形><配置>_<流入>[_dx<格子 cm>][_r<向き °>][_qin][_4nb][_ta<A>][_pv[_dg2|_dg4|_dg8]|_bare][_dfz|_dfc]。
  地形 o = 元の地形(Original)、m = 側壁を置いた地形(Modified)
  配置 a = 整列(Aligned)、s = 千鳥(Staggered)
  流入 l・m・h = 流入のハイドログラフ Low・Medium・High(計測のポンプの流量)
  格子 dx2p5 = 2.5 cm(省略時)、dx5・dx1p25・dx10・dx17p5・dx35 など
  向き r0 = 建物の辺が格子に沿う(省略時)、r22p5・r45 = 建物の並びを格子に対して 22.5°・45° 回す、
       rdtm = 元の地形データの座標軸に沿う格子(建物は格子に対して −8.0°)
       rin = 格子の x 軸を流入の向き(−23.4°)に合わせる(建物は格子に対して 15.4°)
  末尾の _4nb は 4 近傍の対照(p_diagratio = 0。斜めのエッジを使わない。入力は 8 近傍と同じ)
  末尾の _qin は、流入部の帯の代わりに区間流入(&list_bound_inflow。運動量を持つ流入。断面に沿って均等)で入れる
  (向き rin だけ。流入断面が格子の西の枠に乗る)
  末尾の _ta<A>(例 _ta1・_ta1p5)は、給水槽の貯留を入れた流入: 槽の面積を A (m²) と仮定し、ポンプの流量から
  A × (計測の給水槽の水位 P1 の上昇の速さ)を引く(P1 は 2 秒の移動平均。負の流入は 0)
  末尾の _pv は、建物を穴にせず、家屋の空隙率と寸法で表す(fn_gv = セルの中で建物に覆われていない面積の割合、
  fn_bb = 建物の辺 0.15 m)。格子 10・17.5・35 cm で使う(17.5・35 cm では、どの建物も 1 つのセルの中に収まる)。
  末尾の _pv_dg2・_pv_dg4・_pv_dg8 は、家屋の抗力を既定の 2・4・8 倍にする(&list_sysparam の cd・kk。cd = 1 棟の
  家屋の抗力係数、kk = 群の抗力係数の補正(遮蔽で 1 より小さく、閉塞で 1 より大きい)。2 倍 = cd 2.0(正方形断面の
  柱の値。既定 1.0)、4 倍 = さらに kk 1.0(補正なし。既定 0.5)、8 倍 = cd 2.0・kk 2.0(建物の脇で流れが速まる閉塞の
  補正。README))。末尾の _bare は建物を置かない(空隙率の
  効き目を、同じ格子の建物のない地形と比べるため)
  末尾の _dfz・_dfc は運動方程式の拡散項(&list_enc の f_diffusion_term)を入れる: _dfz = ゼロ方程式モデル
  (f_diffusion_term = 2。係数は既定の κ/6)、_dfc = 定数の渦動粘性 ν = 0.01 m²/s(f_diffusion_term = 1)
  param.txt は ma_h(格子 2.5 cm・向き 0°)の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・
  入力の場所・結果の場所・流入の行を差し替え、抗力の係数(&list_sysparam)と &list_enc の行を足して書く。

座標: 元のデータの座標 (X, Y)(m。原点は給水槽の下流の右の隅の近く。論文と同じ)を、建物の並びの角度 θb(元のデータで
−8.0°)と向き φ から決まる角度 α = φ − θb だけ回して格子の座標にする。格子の原点は、建物 2 の角(並びの座標で最小の
隅)がセルの角に来るように置く(向き 0° で 2.5 cm・1.25 cm の格子なら、どの建物の辺もセルの境界に乗る)。

入力の作り方(README の「入力の作り方」):
  地盤高   元のデータ(5 cm 間隔の点)をセル中心へ双 1 次補間する。元の地形は地盤高 7.95 m より高いセルを領域から外す
           (計算で水が載るのは 7.83 m 以下のセル)。
  建物     セル中心が建物の中にあるセルを領域から外す(穴。建物は越流しない高さ 0.15 m)。側壁を置いた地形では
           建物 1・6・11・16 を除く(論文)。_pv のケースは穴にせず、建物の輪郭(四角形)とセルの正方形の重なりの面積を
           厳密に求めて(多角形の切り抜き)、空隙率 gv = 1 − 重なり / セルの面積を fn_gv に書く。
  側壁     側壁を置いた地形は、2 本の側壁の内側(側壁の下流端を結ぶ線より上流)と、その線より下流の地形データの範囲を
           領域にする(側壁は格子の階段)。
  流入部   流入断面(側壁の上流端を結ぶ線。流入の向き −23.4°)の上流に、幅 INLET_W の帯を置き、ポンプの流量を帯の
           セルへ均等に湧き出させる(&list_bound_source)。帯の地盤高は、流入断面のすぐ下流の地盤高を上流へそのまま
           延ばしたもの(段差なし)。水は帯から流入断面を越えて、断面に垂直に谷へ流れ出す(給水槽からあふれる流れの
           代わり)。初期は帯も谷も乾いている。
  下流端   地形データの下流端の帯(幅 SINK_W。格子間隔の半分より狭いときは半分。側壁を置いた地形では側壁より下流の
           左右の端の帯も)を、水位 −999 m の水位規定セル(完全排水口)にする。
  水深計   P2〜P10 は論文の表 2 の位置。セルの値は補間しないので、位置を囲む 4 つのセル中心のうち領域の中にあるものに
           プローブを置き、後処理で双 1 次補間の重みで平均する(重みは probes.csv)。P1(給水槽の中)の比べには、
           流入部の帯の最も上流の列の、地盤高が最も低いセルの水位を記録する(流入断面の最も低い地盤高からの高さを、
           給水槽の水位の上昇と比べる)。
"""
import gzip
import math
import os
import re
import sys

import numpy as np

DATA = "data_testa"
TOPO = {"o": "SHORT_TOCE_ORI.DAT.gz", "m": "SHORT_TOCE_MOD.DAT.gz"}
LAYOUT = {"a": "Houses_aligned.dat", "s": "House_staggered.dat"}
HYDRO = {"l": "Low", "m": "Medium", "h": "High"}
REMOVED_MOD = (1, 6, 11, 16)              # 側壁を置いた地形で除く建物(論文 4.2)
WALL_L = ((0.941, 7.548), (5.701, 7.022))  # 左の側壁の上流端・下流端(論文の表 1)
WALL_R = ((0.208, 5.855), (5.445, 5.128))  # 右の側壁
GAUGES = [(0.331, 7.655), (1.111, 7.317), (3.797, 5.959), (3.870, 6.479), (4.192, 6.257),
          (4.514, 6.035), (4.663, 5.837), (4.712, 6.184), (4.861, 5.986), (5.183, 5.764)]  # P1〜P10(論文の表 2)
RN = 0.0162            # Manning の粗度係数(論文 6.4。実験の担当者の推奨値)
DDTM = 0.05            # 元のデータの点の間隔 (m)
Z_CROP = 7.95          # 元の地形で、これより高いセルは領域から外す (m)
INLET_W = 0.20         # 流入部の帯の幅(流入断面に垂直な方向)(m)。格子間隔の 2 倍より狭いときは 2 倍にする
SINK_W = 0.05          # 下流端の完全排水口の帯の幅 (m)。格子間隔の半分より狭いときは半分にする
DT_PER_DX = 0.16       # 時間刻み = 0.16 Δx (s)(2.5 cm で 0.004 s。クーラン数は 0.4 前後)
BASE = "ma_h"          # param.txt そのもののケース
DX_BASE = 0.025
BB_PV = 0.15           # _pv のケースの家屋の平均寸法 fn_bb (m)(建物の辺)
NU_DFC = 0.01          # _dfc のケースの定数の渦動粘性 (m²/s)

# 計算するケース(Makefile の RUNS・SENS と同じ)
CONFIGS = ("ma", "ms", "oa", "os")
CASES = [f"{c}_{q}" for c in CONFIGS for q in ("l", "m", "h")]                      # 12 の実験(2.5 cm・0°)
CASES += [f"{c}_l_{g}" for c in ("oa", "os") for g in ("dx10", "dx5", "r22p5", "r45", "rdtm")]   # 格子間隔・向き
CASES += [f"{c}_l{r}_4nb" for c in ("oa", "os") for r in ("", "_r45")]                          # 4 近傍の対照
CASES += [f"{c}_l_rin{q}" for c in ("oa", "os") for q in ("", "_qin")]                         # 流入の入れ方
CASES += [f"{c}_l_ta{a}" for c in ("oa", "os") for a in ("1", "2")]                            # 給水槽の貯留
CASES += ["oa_l_dx1p25", "os_l_dx1p25"]
CASES += [f"{c}_l_{v}" for c in ("oa", "os") for v in ("dfz", "dfc")]                       # 拡散項
CASES += [f"{c}_l_dx{g}" for c in ("oa", "os") for g in ("10_pv", "10_pv_dg4", "17p5", "17p5_pv", "17p5_pv_dg4",
                                                       "35_bare", "35_pv", "35_pv_dg2", "35_pv_dg4", "35_pv_dg8")]  # 建物を空隙率で表す


# ---------------------------------------------------------------- ケース名
def parse_case(name):
    """(地形, 配置, 流入, 格子間隔 m, 向き)。向きは角度 (°)、None(元のデータの軸)、"in"(流入の向き)"""
    name = re.sub(r"(_qin|_4nb|_ta\d+(?:p\d+)?|_pv|_dg[248]|_bare|_dfz|_dfc)+$", "", name)
    m = re.fullmatch(r"([om])([as])_([lmh])(?:_dx(\d+(?:p\d+)?))?(?:_r(\d+(?:p\d+)?|dtm|in))?", name)
    if not m:
        sys.exit(f"ケース名 {name} が読めません(例: ma_h, ms_h_dx1p25, oa_h_r45)")
    topo, lay, hyd, sdx, srot = m.groups()
    dx = float(sdx.replace("p", ".")) / 100.0 if sdx else DX_BASE
    rot = None if srot == "dtm" else ("in" if srot == "in" else (float(srot.replace("p", ".")) if srot else 0.0))
    return topo, lay, hyd, dx, rot


def inlet_kind(name):
    return "qin" if "_qin" in name else "strip"


def bldg_mode(name):
    """建物の表し方: "hole" = 穴(既定)、"pv" = 空隙率と寸法(_pv)、"bare" = 置かない(_bare)"""
    return "pv" if "_pv" in name else ("bare" if "_bare" in name else "hole")


def tank_area(name):
    """_ta<A> の A (m²)。なければ 0(ポンプの流量のまま)"""
    m = re.search(r"_ta(\d+(?:p\d+)?)", name)
    return float(m.group(1).replace("p", ".")) if m else 0.0


def tag_grid(topo, lay, dx, rot, kind="strip", bmode="hole"):
    """入力のディレクトリ名(流入のハイドログラフによらない)"""
    sdx = f"{dx * 100:g}".replace(".", "p")
    srot = "dtm" if rot is None else ("in" if rot == "in" else f"{rot:g}".replace(".", "p"))
    return f"input_{topo}{lay}_dx{sdx}_r{srot}" + ("_qin" if kind == "qin" else "") + ("" if bmode == "hole" else "_" + bmode)


# ---------------------------------------------------------------- 元のデータ
def load_dtm(topo):
    with gzip.open(os.path.join(DATA, TOPO[topo]), "rt") as f:
        a = np.loadtxt(f)
    X0, Y0 = a[:, 0].min(), a[:, 1].min()
    ix = np.rint((a[:, 0] - X0) / DDTM).astype(int); iy = np.rint((a[:, 1] - Y0) / DDTM).astype(int)
    Z = np.full((iy.max() + 1, ix.max() + 1), np.nan)
    Z[iy, ix] = a[:, 2]
    return X0, Y0, Z


def dtm_sample(dtm, X, Y):
    """元のデータの双 1 次補間(ない点は除いて重みを規格化。4 点ともなければ最も近い点)と、
    点を中心とする 5 cm 角の範囲に入っているか(covered)"""
    X0, Y0, Z = dtm
    ny, nx = Z.shape
    fx = (X - X0) / DDTM; fy = (Y - Y0) / DDTM
    i0 = np.floor(fx).astype(int); j0 = np.floor(fy).astype(int); wx = fx - i0; wy = fy - j0
    num = np.zeros_like(X); den = np.zeros_like(X)
    for di, dj, w in ((0, 0, (1 - wx) * (1 - wy)), (1, 0, wx * (1 - wy)), (0, 1, (1 - wx) * wy), (1, 1, wx * wy)):
        ii = i0 + di; jj = j0 + dj
        ok = (ii >= 0) & (ii < nx) & (jj >= 0) & (jj < ny)
        zz = np.full(X.shape, np.nan); zz[ok] = Z[jj[ok], ii[ok]]
        v = ~np.isnan(zz)
        num[v] += w[v] * zz[v]; den[v] += w[v]
    inear = np.rint(fx).astype(int); jnear = np.rint(fy).astype(int)
    okn = (inear >= 0) & (inear < nx) & (jnear >= 0) & (jnear < ny)
    znear = np.full(X.shape, np.nan); znear[okn] = Z[jnear[okn], inear[okn]]
    covered = ~np.isnan(znear)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.where(den > 1e-9, num / den, znear)
    return z, covered


def load_houses(lay, topo):
    houses = {}; cur = None
    for line in open(os.path.join(DATA, LAYOUT[lay]), encoding="latin-1"):
        s = line.split()
        if len(s) == 1 and re.fullmatch(r"\d+", s[0]):
            cur = int(s[0]); houses[cur] = []; continue
        if cur is not None and len(s) >= 2:
            try:
                houses[cur].append((float(s[0]), float(s[1])))
            except ValueError:
                pass
    if topo == "m":
        houses = {k: v for k, v in houses.items() if k not in REMOVED_MOD}
    return {k: np.array(v) for k, v in houses.items()}


def building_angle():
    """建物の辺の向きの平均(元のデータの座標で。−8.0°)"""
    ang = []
    for c in load_houses("a", "o").values():
        for i in range(4):
            v = c[(i + 1) % 4] - c[i]
            a = math.degrees(math.atan2(v[1], v[0])) % 90.0
            ang.append(a if a < 45 else a - 90)
    return float(np.mean(ang))


# ---------------------------------------------------------------- 幾何
A_IN = np.array(WALL_R[0]); B_IN = np.array(WALL_L[0])        # 流入断面の両端(側壁の上流端)
T_IN = (B_IN - A_IN) / np.linalg.norm(B_IN - A_IN)             # 流入断面に沿う向き
N_IN = np.array([T_IN[1], -T_IN[0]])                           # 流入断面の下流向きの法線(−23.4°)
L_IN = float(np.linalg.norm(B_IN - A_IN))


def side(p, q, X, Y):
    """直線 p→q の左側で正"""
    return (q[0] - p[0]) * (Y - p[1]) - (q[1] - p[1]) * (X - p[0])


def in_quad(c, X, Y):
    s = [side(c[i], c[(i + 1) % 4], X, Y) for i in range(4)]
    return (np.all([v >= 0 for v in s], axis=0)) | (np.all([v <= 0 for v in s], axis=0))


def inlet_trange(dtm, topo):
    """給水槽の、流入断面に沿う範囲 (t の最小・最大)。側壁を置いた地形は側壁の間、元の地形は谷の低い所
    (流入断面のすぐ下流の地盤高が、最も低い所 + 0.2 m より低い範囲)"""
    if topo == "m":
        return 0.0, L_IN
    X0, Y0, Z = dtm
    jj, ii = np.nonzero(~np.isnan(Z))
    X = X0 + ii * DDTM; Y = Y0 + jj * DDTM; z = Z[jj, ii]
    s = (X - A_IN[0]) * N_IN[0] + (Y - A_IN[1]) * N_IN[1]
    t = (X - A_IN[0]) * T_IN[0] + (Y - A_IN[1]) * T_IN[1]
    near = s <= 0.2
    zmin = z[near].min()
    low = near & (z < zmin + 0.2)
    return float(t[low].min() - DDTM), float(t[low].max() + DDTM)


# ---------------------------------------------------------------- 1 つの格子の入力
def build_grid(topo, lay, dx, rot, kind="strip", bmode="hole"):
    ddir = tag_grid(topo, lay, dx, rot, kind, bmode)
    pv = bmode == "pv"
    assert kind == "strip" or rot == "in", "区間流入(_qin)は向き rin だけ"
    os.makedirs(ddir, exist_ok=True)
    dtm = load_dtm(topo)
    houses = load_houses(lay, topo) if bmode != "bare" else {}
    thb = building_angle()
    if rot == "in":                              # 格子の x 軸 = 流入の向き
        phi = thb - math.degrees(math.atan2(N_IN[1], N_IN[0]))
    else:
        phi = thb if rot is None else rot        # 格子に対する建物の並びの角度
    al = math.radians(phi - thb)                 # 元のデータの座標 → 格子の座標の回転角
    ca, sa = math.cos(al), math.sin(al)
    to_g = lambda X, Y: (ca * X - sa * Y, sa * X + ca * Y)
    to_d = lambda gx, gy: (ca * gx + sa * gy, -sa * gx + ca * gy)
    trange = inlet_trange(dtm, topo)
    tw = max(INLET_W, 2 * dx)
    # ---- 格子の範囲: 地形データの点と給水槽の 4 隅
    X0, Y0, Z = dtm
    jj, ii = np.nonzero(~np.isnan(Z))
    PX = X0 + ii * DDTM; PY = Y0 + jj * DDTM
    keep = Z[jj, ii] < Z_CROP + 0.1 if topo == "o" else np.ones(len(PX), bool)
    inlet_pts = [A_IN + T_IN * t - N_IN * s for t in trange for s in ((0.0, tw) if kind == "strip" else (0.0,))]
    allx = np.r_[PX[keep], [p[0] for p in inlet_pts]]; ally = np.r_[PY[keep], [p[1] for p in inlet_pts]]
    gx, gy = to_g(allx, ally)
    # 原点: 建物 2 の並びの座標で最小の隅がセルの角に来るように(1 mm ずらして、セル中心が建物の辺に乗るのを避ける)
    c2 = load_houses(lay, "o")[2]
    rx, ry = to_g(c2[:, 0], c2[:, 1]); rx, ry = rx.min() - 0.001, ry.min() - 0.001
    mrg = 2 * dx
    x0 = rx - math.ceil((rx - (gx.min() - mrg)) / dx) * dx
    y0 = ry - math.ceil((ry - (gy.min() - mrg)) / dx) * dx
    if kind == "qin":                            # 流入断面(s = 0)を格子の西の枠に置く
        x0 = to_g(A_IN[0], A_IN[1])[0]
    nx = int(math.ceil((gx.max() + mrg - x0) / dx)); ny = int(math.ceil((gy.max() + mrg - y0) / dx))
    xc = x0 + (np.arange(nx) + 0.5) * dx
    yc = y0 + (ny - np.arange(ny) - 0.5) * dx          # 行 0 が北端
    GX, GY = np.meshgrid(xc, yc)
    DX_, DY_ = to_d(GX, GY)                              # セル中心の元のデータの座標
    z, covered = dtm_sample(dtm, DX_, DY_)
    s = (DX_ - A_IN[0]) * N_IN[0] + (DY_ - A_IN[1]) * N_IN[1]
    t = (DX_ - A_IN[0]) * T_IN[0] + (DY_ - A_IN[1]) * T_IN[1]
    # ---- 谷(計算する地表)
    valley = covered & (s >= 0)
    if topo == "o":
        valley &= z < Z_CROP
    else:
        inside = (side(*WALL_L, DX_, DY_) <= 0) & (side(*WALL_R, DX_, DY_) >= 0)
        beyond = side(WALL_R[1], WALL_L[1], DX_, DY_) < 0      # 側壁の下流端を結ぶ線より下流
        valley &= inside | beyond
    bld = np.zeros_like(valley)
    for c in houses.values():
        bld |= in_quad(c, DX_, DY_)
    if pv:      # 建物を穴にせず、セルの中で建物に覆われた面積の割合を求める(空隙率 gv = 1 − その割合)
        cover = cover_fraction(houses, to_g, x0, y0, nx, ny, dx)
        bld[:] = False
    valley &= ~bld
    # 元の地形: 谷とつながっていない飛び地(地盤高 7.95 m 未満の窪み)を外す
    valley = connected_from(valley, s, t, trange)
    # ---- 流入部の帯: 流入断面の上流の幅 tw(元の地形は、地形データの縁までの隙間も含める)。地盤高は、流入断面の
    #      すぐ下流の地盤高を、流入の向きに上流へそのまま延ばしたもの
    inlet = (~valley) & (~bld) & (s < 0) & (s >= -tw) & (t >= trange[0]) & (t <= trange[1])
    if topo == "o":
        inlet |= (~valley) & (~covered) & (s >= 0) & (s < 0.2) & (t >= trange[0]) & (t <= trange[1])
    tq = np.clip(t, trange[0], trange[1]); zin = np.full(t.shape, np.nan)
    for s_in in (0.025, 0.05, 0.1, 0.15, 0.2, 0.25):        # 地形データのある最初の位置
        zi, ci = dtm_sample(dtm, A_IN[0] + T_IN[0] * tq + N_IN[0] * s_in, A_IN[1] + T_IN[1] * tq + N_IN[1] * s_in)
        zin = np.where(np.isnan(zin) & ci, zi, zin)
    if kind == "qin":       # 帯は置かない。元の地形の縁までの隙間は谷にして、流入断面の地盤高を延ばす
        gap = inlet & (s >= 0)
        valley |= gap; z = np.where(gap, zin, z); inlet[:] = False
        qcells = valley & (GX < x0 + dx) & (t >= trange[0]) & (t <= trange[1])   # 西の枠の列
    assert not np.isnan(zin[inlet]).any()
    zs = float(zin[inlet].min()) if inlet.any() else float(np.where(qcells, z, np.inf).min())   # 流入断面の最も低い地盤高(P1 の基準)
    # ---- 完全排水口(下流端と、側壁を置いた地形の側壁より下流の左右の端)
    Xend = X0 + (Z.shape[1] - 1) * DDTM
    sw = max(SINK_W, dx / 2)                               # 粗い格子(17.5・35 cm)でも下流端の帯が途切れないように
    sink = valley & (DX_ >= Xend - sw)
    if topo == "m":
        Ymin = Y0; Ymax = Y0 + (Z.shape[0] - 1) * DDTM
        beyond = side(WALL_R[1], WALL_L[1], DX_, DY_) < 0
        sink |= valley & beyond & ((DY_ <= Ymin + sw) | (DY_ >= Ymax - sw))
    mask = valley | inlet
    zz = np.where(inlet, zin, np.where(valley, z, 8.2))
    zz = np.where(np.isnan(zz), 8.2, zz)                    # 領域外(値は使われない)
    np.savetxt(os.path.join(ddir, "z.txt"), zz, fmt="%.4f")
    np.savetxt(os.path.join(ddir, "mask.txt"), mask.astype(int), fmt="%d")
    if pv:
        gv = np.where(mask, 1.0 - cover, 1.0)
        np.savetxt(os.path.join(ddir, "gv.txt"), gv, fmt="%.4f")
        np.savetxt(os.path.join(ddir, "bb.txt"), np.full(gv.shape, BB_PV), fmt="%.2f")
        lost = float(((1.0 - gv) * mask).sum() * dx * dx)
    # セル番号(1 始まり。i = 西から、j = 北から)
    with open(os.path.join(ddir, "inlet_cells.txt" if kind == "strip" else "inflow_cells.txt"), "w") as f:
        for j, i in zip(*np.nonzero(inlet if kind == "strip" else qcells)):
            f.write(f"{i + 1} {j + 1}\n")
    with open(os.path.join(ddir, "sink_cells.txt"), "w") as f:
        for j, i in zip(*np.nonzero(sink)):
            f.write(f"{i + 1} {j + 1}\n")
    # ---- 地理情報・初期条件
    with open(os.path.join(ddir, "geoinfo.txt"), "w") as f:
        f.write(f"! make_init.py が書いた地理情報({ddir}: 格子 {dx * 100:g} cm、建物の並びは格子に対して {phi:.2f}°、"
                f"有効セル {int(mask.sum())}、うち流入部の帯 {int(inlet.sum())}、完全排水口 {int(sink.sum())})\n"
                f"&list_geoinfo\n  nx = {nx}\n  ny = {ny}\n  dx = {dx}\n  dy = {dx}\n"
                f"  f_ztype = 1\n  fn_z = 'z.txt'             ! 地盤高(元のデータの双 1 次補間。流入部の帯は流入断面の地盤高を延ばしたもの)\n"
                f"  f_masktype = 1\n  fn_mask = 'mask.txt'       ! 谷と流入部の帯(建物・側壁の外・高い所は領域外)\n"
                f"  f_rntype = 0\n  rn0 = {RN}                 ! Manning の粗度係数(論文 6.4)\n"
                + (f"  fn_gv = 'gv.txt'           ! 家屋の空隙率(セルの中で建物に覆われていない面積の割合。建物 {len(houses)} 棟、"
                   f"覆う面積 {lost:.4f} m²)\n"
                   f"  fn_bb = 'bb.txt'           ! 家屋の平均寸法 (m)(建物の辺 {BB_PV} m。一様)\n" if pv else "")
                + "/\n")
    # ---- 水深計
    probes = []
    for k, (PXg, PYg) in enumerate(GAUGES, 1):
        if k == 1:      # 流入部の帯の最も上流の列(s < −tw + dx)で、地盤高が最も低いセル(区間流入では流入の列)
            back = inlet & (s < -tw + dx) if kind == "strip" else qcells
            j2, i2 = np.unravel_index(np.argmin(np.where(back, zz, np.inf)), back.shape)
            probes.append((1, 1.0, (i2 + 0.5) * dx, (ny - 1 - j2 + 0.5) * dx))
            continue
        gxp, gyp = to_g(PXg, PYg)
        ax = (gxp - x0) / dx - 0.5; ay = (gyp - y0) / dx - 0.5
        i0 = math.floor(ax); j0 = math.floor(ay); wx = ax - i0; wy = ay - j0
        cand = [(i0, j0, (1 - wx) * (1 - wy)), (i0 + 1, j0, wx * (1 - wy)), (i0, j0 + 1, (1 - wx) * wy),
                (i0 + 1, j0 + 1, wx * wy)]
        ok = [(i_, j_, w) for i_, j_, w in cand if w > 1e-6 and valley[ny - 1 - j_, i_] and not sink[ny - 1 - j_, i_]]
        ws = sum(w for _, _, w in ok)
        for i_, j_, w in ok:
            probes.append((k, w / ws, (i_ + 0.5) * dx, (j_ + 0.5) * dx))
    with open(os.path.join(ddir, "record.txt"), "w") as f:
        f.write("! make_init.py が書いたプローブ(南西端を原点とする格子の座標 m)。水深計との対応は probes.csv\n"
                "&list_record\n  pbxytype = 1\n")
        for n, p in enumerate(probes, 1):
            f.write(f"  pbxy(:,{n}) = {p[2]:.5f}, {p[3]:.5f}\n")
        f.write("/\n")
    with open(os.path.join(ddir, "probes.csv"), "w") as f:
        f.write(f"# topo={topo} layout={lay} dx={dx} phi={phi:.4f} theta_b={thb:.4f} alpha={math.degrees(al):.4f} "
                f"nx={nx} ny={ny} x0={x0:.6f} y0={y0:.6f} z_sill={zs:.4f} inlet_w={tw:.3f} "
                f"inlet_area={inlet.sum() * dx * dx:.4f} cells={int(mask.sum())}\n")
        f.write("# gauge = 水深計の番号(同じ番号のプローブを重み w で平均する)。x・y = プローブの格子の座標 (m。南西端が原点)。"
                "P1 は流入部の帯の最も上流の列で地盤高が最も低いセル\n")
        f.write("no,gauge,w,x,y\n")
        for n, p in enumerate(probes, 1):
            f.write(f"{n},{p[0]},{p[1]:.6f},{p[2]:.5f},{p[3]:.5f}\n")
    print(f"{ddir}: nx = {nx}, ny = {ny}, cells = {int(mask.sum())} (inlet {int(inlet.sum())}, sink {int(sink.sum())}), "
          f"z_sill = {zs:.3f}, inlet area = {inlet.sum() * dx * dx:.3f} m2, probes = {len(probes)}"
          + (f", building area = {lost:.4f} m2 in {int(((gv < 1) & mask).sum())} cells, min gv = {gv[mask].min():.3f}" if pv else ""))
    return ddir, nx, ny


def clip_rect(poly, xa, xb, ya, yb):
    """多角形(頂点の並び)を軸に平行な長方形 [xa, xb] × [ya, yb] で切り抜く(Sutherland–Hodgman)"""
    def cut(pts, inside, cross):
        out = []
        for k in range(len(pts)):
            p, q = pts[k - 1], pts[k]
            if inside(q):
                if not inside(p):
                    out.append(cross(p, q))
                out.append(q)
            elif inside(p):
                out.append(cross(p, q))
        return out
    def at_x(x0):
        return lambda p, q: (x0, p[1] + (q[1] - p[1]) * (x0 - p[0]) / (q[0] - p[0]))
    def at_y(y0):
        return lambda p, q: (p[0] + (q[0] - p[0]) * (y0 - p[1]) / (q[1] - p[1]), y0)
    pts = [tuple(p) for p in poly]
    for inside, cross in ((lambda p: p[0] >= xa, at_x(xa)), (lambda p: p[0] <= xb, at_x(xb)),
                          (lambda p: p[1] >= ya, at_y(ya)), (lambda p: p[1] <= yb, at_y(yb))):
        pts = cut(pts, inside, cross)
        if not pts:
            return []
    return pts


def poly_area(pts):
    if len(pts) < 3:
        return 0.0
    x = np.array([p[0] for p in pts]); y = np.array([p[1] for p in pts])
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def cover_fraction(houses, to_g, x0, y0, nx, ny, dx):
    """セルごとの、建物に覆われた面積の割合(行 0 が北端)。建物の輪郭を格子の座標に移し、重なるセルの正方形で切り抜く"""
    cov = np.zeros((ny, nx))
    for c in houses.values():
        gx, gy = to_g(c[:, 0], c[:, 1])
        poly = list(zip(gx, gy))
        i1, i2 = int(math.floor((gx.min() - x0) / dx)), int(math.floor((gx.max() - x0) / dx))
        k1, k2 = int(math.floor((gy.min() - y0) / dx)), int(math.floor((gy.max() - y0) / dx))
        for i in range(i1, i2 + 1):
            for k in range(k1, k2 + 1):          # k = 南から数えた行
                a = poly_area(clip_rect(poly, x0 + i * dx, x0 + (i + 1) * dx, y0 + k * dx, y0 + (k + 1) * dx))
                if a > 0:
                    cov[ny - 1 - k, i] += a / (dx * dx)
    return np.minimum(cov, 1.0)


def connected_from(valley, s, t, trange):
    """給水槽の縁(流入断面の近く)から 8 近傍でつながる谷のセルだけを残す"""
    ny, nx = valley.shape
    seed = valley & (s < 0.3) & (t >= trange[0]) & (t <= trange[1])
    out = np.zeros_like(valley); stack = list(zip(*np.nonzero(seed)))
    for j, i in stack:
        out[j, i] = True
    while stack:
        j, i = stack.pop()
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                jn, i_n = j + dj, i + di
                if 0 <= jn < ny and 0 <= i_n < nx and valley[jn, i_n] and not out[jn, i_n]:
                    out[jn, i_n] = True; stack.append((jn, i_n))
    return out


def write_inflow(ddir, topo, lay, hyd, kind="strip", area=0.0):
    """ポンプの流量(計測。負の値は 0)を、流入部の帯の湧き出し(区間流入のケースは西の枠の区間流入)の時系列にする。
    area > 0 なら給水槽の貯留を入れる: 流入 = ポンプの流量 − area × d(P1)/dt(P1 は 2 秒の移動平均。負は 0)"""
    sheet = f"{topo.upper()}{lay.upper()}_{HYDRO[hyd]}"
    a = np.loadtxt(os.path.join(DATA, sheet + ".csv"), delimiter=",", skiprows=4)
    t_, q_ = a[:, 0], np.maximum(a[:, 1], 0.0) / 1000.0
    tag = hyd
    if area > 0:
        p1 = np.maximum(a[:, 2], 0.0) / 100.0
        k = 5                                               # 0.2 s × (2k + 1) = 2.2 s の移動平均
        p1s = np.convolve(np.r_[[p1[0]] * k, p1, [p1[-1]] * k], np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
        q_ = np.maximum(q_ - area * np.gradient(p1s, t_), 0.0)
        tag = f"{hyd}_ta{area:g}".replace(".", "p")
    with open(os.path.join(ddir, f"q_{tag}.txt"), "w") as f:
        for tt_, q in zip(t_, q_):
            f.write(f"{tt_ / 60.0:.6f} {q:.6f}\n")
    note = f"。給水槽の面積 {area:g} m² の貯留を差し引く" if area > 0 else ""
    with open(os.path.join(ddir, f"boundary_{tag}.txt"), "w") as f:
        if kind == "qin":
            f.write(f"! make_init.py が書いた境界条件: 西の枠の区間流入 = ポンプの流量({sheet}。負の値は 0{note}。断面に沿って均等)と、"
                    f"下流端の完全排水口\n"
                    f"&list_bound_inflow\n  fn_inflow_cell(1) = 'inflow_cells.txt'\n  fn_inflow_val(1) = 'q_{tag}.txt'   ! 時刻 (min)、流量 (m3/s)\n"
                    f"  inflow_dist(1) = 0           ! 均等(単位幅流量が断面に一様)\n/\n")
        else:
            f.write(f"! make_init.py が書いた境界条件: 流入部の帯への湧き出し = ポンプの流量({sheet}。負の値は 0{note})と、下流端の完全排水口\n"
                    f"&list_bound_source\n  fn_src_cell(1) = 'inlet_cells.txt'\n  fn_src_val(1) = 'q_{tag}.txt'   ! 時刻 (min)、流量 (m3/s)\n/\n")
        f.write("&list_bound_stage\n  fn_stage_cell(1) = 'sink_cells.txt'\n  stage_eta(1) = -999.0        ! 地盤より低い水位 = 完全排水口\n/\n")


def write_param(name, ddir, dx, hyd, btag=None):
    """param.txt(ma_h の注釈付きの雛形)の時間刻み・入力・結果・流入の行を差し替えて書く"""
    if name == BASE:
        return
    rep = {"dt": f"{DT_PER_DX * dx:g}", "fn_geoinfo": f"'{ddir}/geoinfo.txt'",
           "fn_boundary": f"'{ddir}/boundary_{btag or hyd}.txt'", "fn_record": f"'{ddir}/record.txt'",
           "dir_data": f"'{ddir}'", "dir_result": f"'result_{name}'"}
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done = set()
    for line in open("param.txt").read().splitlines():
        key = line.split("=")[0].strip() if "=" in line and not line.lstrip().startswith("!") else None
        if key in rep:
            head, _, tail = line.partition("=")
            vc = tail.split("!", 1)
            line = f"{head}= {rep[key]}"
            if len(vc) > 1:
                line = line.ljust(max(28, len(line) + 2)) + "!" + vc[1]
            done.add(key)
        out.append(line)
    missing = set(rep) - done
    if missing:
        sys.exit(f"param.txt に {sorted(missing)} の行がありません")
    mg = re.search(r"_dg([248])", name)    # 家屋の抗力を既定の 2・4・8 倍に(&list_sysparam の終わりの / の前に足す)
    if mg:
        f = int(mg.group(1)); k = out.index("/")
        add = ["  cd = 2.0                  ! 1 棟の家屋の抗力係数(正方形断面の柱の値。既定 1.0)"]
        if f >= 4:                      # kk = 群の抗力係数の補正(遮蔽で 1 より小さく、閉塞で 1 より大きい)
            add.append(f"  kk = {f / 4:.1f}                  ! 群の抗力係数の補正(既定 0.5)。"
                       + ("補正なし" if f == 4 else "閉塞(建物の脇で流れが速まる)の補正"))
        add[-1] += f"。抗力は既定の {f} 倍"
        out[k:k] = add
    enc = []                            # &list_enc を同じファイルに足すケース
    if "_4nb" in name:                  # 4 近傍の対照
        enc.append("  p_diagratio = 0.0         ! 4 近傍の対照(斜めのエッジの通過幅 0。既定 0.586 = 8 近傍)")
    if "_dfz" in name:                  # 拡散項: ゼロ方程式モデル
        enc.append("  f_diffusion_term = 2      ! 拡散項(ゼロ方程式モデル ν = α u* h。α は既定の κ/6)")
    if "_dfc" in name:                  # 拡散項: 定数の渦動粘性
        enc.append("  f_diffusion_term = 1      ! 拡散項(定数の渦動粘性)")
        enc.append(f"  p_diffusion_nu = {NU_DFC:g}      ! 渦動粘性 (m2/s)(安定の上限は Δx²/(2.83 Δt) = "
                   f"{dx * dx / (2.83 * DT_PER_DX * dx):.3f})")
    if enc:
        k = next(i for i, line in enumerate(out) if line.strip().startswith("dir_result"))
        out.insert(k + 1, "  fn_enc = '-'                ! 浅水流計算の調整(下の &list_enc)")
        out += ["", "&list_enc"] + enc + ["/"]
    with open(f"param_{name}.txt", "w") as f:
        f.write("\n".join(out) + "\n")


def main():
    names = sys.argv[1:] or CASES
    built = {}
    for name in names:
        topo, lay, hyd, dx, rot = parse_case(name)
        kind = inlet_kind(name)
        bmode = bldg_mode(name)
        key = (topo, lay, dx, rot, kind, bmode)
        if key not in built:
            built[key] = build_grid(topo, lay, dx, rot, kind, bmode)
        ddir = built[key][0]
        area = tank_area(name)
        write_inflow(ddir, topo, lay, hyd, kind, area)
        write_param(name, ddir, dx, hyd, f"{hyd}_ta{area:g}".replace(".", "p") if area > 0 else None)


if __name__ == "__main__":
    main()
