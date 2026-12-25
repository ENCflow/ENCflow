#!/usr/bin/env python3
"""tsunami_harbor: 津波による港湾内の流況と地形変化の水理実験(藤井ら 2009)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_dx<格子>/)と設定(param_<ケース>.txt)
                                       を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: fix mov_lin_b2)

ケース名は <床>[_<巻き上げ>][_dx5][_<感度>]。
  fix        固定床実験: 沖の計測点 AA3 の水位で駆動し、港の 9 点の水位・流速を比べる(120 秒)
  mov_ik     移動床実験: 沖の計測点 H2 の水位で駆動し、移動床(8 m × 8 m、厚さ 0.15 m、中央粒径 0.08 mm)の
             地形変化を比べる(240 秒)。掃流砂(芦田・道上)+ 浮遊砂(巻き上げは板倉・岸の式。校正なし)
  mov_lin    mov_ik の浮遊砂の平衡濃度を超過掃流力に線形な簡易式にし、係数 susp_esa を計測の侵食量に合わせたもの
  mov_vr     mov_ik の浮遊砂の巻き上げを van Rijn の巻き上げ関数にしたもの(f_esform = 3。係数は既定の値で、校正なし)
  mov_bl     掃流砂だけ(浮遊砂なし)
  末尾の _dx5 は格子 5 cm(省略時 10 cm。論文の計算は 5 cm)
  末尾の _nobl は掃流砂なし(浮遊砂だけ)
  末尾の _b2 は沈降の底面濃度係数 susp_beta = 2(既定 1。論文の底面濃度の式で u* = 0.04 m/s のときの比に近い)
  末尾の _beta は沈降の底面濃度係数を、論文と同じ濃度の鉛直分布から求める(f_suspbeta = 1。流れの遅い所ほど大きい)
  末尾の _half・_dbl は mov_lin の susp_esa を 1/2・2 倍にしたもの(校正の感度)
  末尾の _raw は沖の水位を平滑化せずに与える(既定は SMOOTH_S 秒の移動平均。README の「沖の水位の与え方」)
  param.txt は mov_ik(格子 10 cm)の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・終了時刻・
  入力・結果の場所の行を差し替え、&list_geomorph の行を変えて書く。

座標: 計算領域の原点は水槽の造波区間の終わり(沖の計測点 AA3・H2 の近く)の南の側壁、x は岸(反射壁)向き、y は北向き
(データ説明の図-3 の右と上)。領域は x 0〜31.1 m、y 0〜18 m(導流壁の間)。

入力の作り方(README の「入力の作り方」):
  地盤高   データ説明の図-1 の断面: x 0〜8.6 m は水深 0.78 m の平坦、8.6〜11.1 m は 1/10 の斜面(水深 0.53 m まで)、
           11.1〜17.1 m は斜面(図の 1/13。図の水深 0.08 m の棚につながるように 0.45 m / 6.0 m = 1/13.3 とした)、
           17.1〜31.1 m は水深 0.08 m の棚。静水面が標高 0。
  移動床   x 23.1〜31.1 m、y 4〜12 m に厚さ 0.15 m の砂(棚の面と同じ高さ。下は固定床)。fn_sd の土層厚 0.15 m。
  防波堤   厚さ 0.15 m の越流しない堤(図-3 の寸法): 主堤 (25.1, 7.5)→(28.6, 11.0)→ 反射壁、副堤 (26.6, 7.5)→
           (29.1, 5.0)→ 反射壁。中心線から 0.075 m 以内にセル中心があるセルを領域から外す(斜めの区間は 4 近傍で
           つながる階段になることを確かめる)。
  反射壁   x = 31.1 m の東の枠(壁。辺の既定)。南北の枠も壁(導流壁)。
  沖の境界 西の枠の列 i = 1 のセルを水位規定セルにし、沖の計測点の水位(固定床は AA3、移動床は H2)の時系列を与える。
           計測点は x = 0.45 m(列 i = 1 のセル中心から 0.4 m。長波の速さで 0.15 秒)で、ずれは無視する。
           H2 の記録は 236.7 秒から終わりまで 0(記録の終わり)なので、末尾の 0 の並びを外して与える(ENCflow の
           時系列は、最後の時刻の後は最後の値を保つ)。
  水位計   港の 9 点(図-4)と AA3。点がセルの境界に乗るので、点を囲む 4 つのセル中心に置いたプローブを後処理で
           双 1 次補間の重みで平均する(重みは input_dx<格子>/probes.csv)。
"""
import gzip
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_fujii")

# ---- 水槽(データ説明の図-1・図-3・図-4。長さ m)
LX, LY = 31.1, 18.0            # 計算領域(造波区間の終わりから反射壁まで × 導流壁の間)
H_OFF = 0.78                   # 沖の平坦部の水深
X_S1, X_S2, X_SHELF = 8.6, 11.1, 17.1     # 1/10 の斜面の始まり、2 つ目の斜面の始まり、棚の始まり
H_SHELF = 0.08                 # 棚の水深
BED = (23.1, 31.1, 4.0, 12.0)  # 移動床の範囲 (x0, x1, y0, y1)
SAND = 0.15                    # 砂の厚さ
BW_HALF = 0.075                # 防波堤の厚さの半分
BREAKWATERS = {"main": [(25.1, 7.5), (28.6, 11.0), (LX + 0.2, 11.0)],   # 主堤(北)。反射壁の外まで延ばす
               "sub": [(26.6, 7.5), (29.1, 5.0), (LX + 0.2, 5.0)]}      # 副堤(南)
GAUGES = {"A04": (30.6, 10.0), "A07": (30.6, 8.5), "A12": (30.6, 7.0), "A15": (30.6, 5.5),
          "D04": (29.1, 10.0), "D07": (29.1, 8.5), "D12": (29.1, 7.0), "D15": (29.1, 5.5),
          "H07": (27.1, 8.5), "AA3": (0.45, 9.0)}

# ---- 計算の設定
RN = 0.012                     # Manning の粗度係数(論文)
DX_BASE = 0.10
DT_PER_DX = 0.16               # dt = 0.16 Δx(クーラン数 0.5 前後)
TT = {"fix": 120.0, "mov": 240.0}
SMOOTH_S = 1.0                 # 沖の水位の中心移動平均の幅 (s)。_raw は平滑化しない
ESA = 0.0037                   # mov_lin の susp_esa(計測の侵食量に合わせた値。README の「侵食量・堆積量と校正」)
BASE = "mov_ik"                # param.txt そのもののケース
CASES = ["fix", "mov_ik", "mov_lin"]
SENS = ["fix_raw", "fix_corner", "mov_bl", "mov_ik_nobl", "mov_ik_beta", "mov_vr_beta", "mov_lin_half", "mov_lin_dbl", "mov_lin_b2",
        "mov_lin_sec", "mov_lin_ssec", "mov_lin_ssec_sat", "fix_dx5", "mov_lin_dx5"]


def parse_case(name):
    """ケース名から (床, 巻き上げ, 格子, 感度の印の集合) を返す"""
    m = re.fullmatch(r"(fix|mov_ik|mov_vr|mov_lin|mov_bl)((?:_dx5|_nobl|_b2|_beta|_half|_dbl|_raw|_corner|_ssec|_sec|_sat)*)", name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    tags = set(re.findall(r"_(dx5|nobl|b2|beta|half|dbl|raw|corner|ssec|sec|sat)", m.group(2)))
    bed = "fix" if m.group(1) == "fix" else "mov"
    pick = {"mov_ik": "ik", "mov_vr": "vr", "mov_lin": "lin"}.get(m.group(1))
    dx = 0.05 if "dx5" in tags else DX_BASE
    return bed, pick, dx, tags


def case_title(name):
    """設定ファイルの見出しに書くケースの説明"""
    bed, pick, dx, tags = parse_case(name)
    if bed == "fix":
        t = "固定床実験"
    else:
        t = "移動床実験、" + {"ik": "巻き上げは板倉・岸(校正なし)",
                             "vr": "巻き上げは van Rijn の巻き上げ関数(校正なし)",
                             "lin": "巻き上げは超過掃流力に線形な簡易式(係数を計測の侵食量に合わせた)",
                             None: "掃流砂だけ"}[pick]
    t += "".join(s for k, s in (("nobl", "、掃流砂なし(浮遊砂だけ)"), ("half", "、係数 1/2"), ("dbl", "、係数 2 倍"),
                                ("b2", "、沈降の底面濃度係数 2"),
                                ("beta", "、沈降の底面濃度係数を濃度の鉛直分布から"), ("sec", "、掃流砂の向きの補正(河床勾配と二次流)"),
                                ("ssec", "、浮遊砂の二次流の輸送"), ("sat", "、急な湾曲での二次流の飽和の補正"),
                                ("raw", "、沖の水位を平滑化しない"), ("corner", "、壁の角の規則(f_opening_dynamic = 4)"))
                 if k in tags)
    return t + f"、格子 {dx * 100:g} cm"


def grid_tag(dx):
    return f"dx{dx * 100:g}".replace(".", "p")


def read_csv(path):
    """data_fujii/ の CSV(# の行を飛ばし、1 行目が列名)を列名 → 配列の辞書で返す"""
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    cols = lines[0].strip().split(",")
    a = np.array([[float(v) for v in ln.split(",")] for ln in lines[1:]])
    return {c: a[:, k] for k, c in enumerate(cols)}


def smooth(t, v, width):
    """中心移動平均(幅 width 秒。端では窓を縮める)。width = 0 はそのまま"""
    if width <= 0:
        return v.copy()
    out = np.empty_like(v)
    for k in range(len(t)):
        sel = np.abs(t - t[k]) <= 0.5 * width + 1e-9
        out[k] = v[sel].mean()
    return out


def depth(x):
    """静水深(図-1 の断面)"""
    s2 = (H_OFF - (X_S2 - X_S1) / 10.0 - H_SHELF) / (X_SHELF - X_S2)    # 2 つ目の斜面の勾配(0.45 / 6.0)
    return np.where(x <= X_S1, H_OFF,
                    np.where(x <= X_S2, H_OFF - (x - X_S1) / 10.0,
                             np.where(x <= X_SHELF, H_OFF - (X_S2 - X_S1) / 10.0 - (x - X_S2) * s2, H_SHELF)))


def breakwater_cells(X, Y):
    wall = np.zeros(X.shape, dtype=bool)
    for pts in BREAKWATERS.values():
        for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
            L = math.hypot(x2 - x1, y2 - y1)
            tx, ty = (x2 - x1) / L, (y2 - y1) / L
            s = (X - x1) * tx + (Y - y1) * ty
            n = -(X - x1) * ty + (Y - y1) * tx
            wall |= (s >= 0) & (s <= L) & (np.abs(n) <= BW_HALF)
        for (px, py) in pts[1:-1]:                       # 折れ点を丸く閉じる
            wall |= np.hypot(X - px, Y - py) <= BW_HALF
    return wall


def build_grid(dx):
    """input_dx<格子>/ に地盤高・マスク・土層厚・geoinfo・水位規定セル・プローブを書く"""
    ddir = os.path.join(HERE, "input_" + grid_tag(dx))
    os.makedirs(ddir, exist_ok=True)
    nx, ny = int(round(LX / dx)), int(round(LY / dx))
    X, Y = np.meshgrid((np.arange(nx) + 0.5) * dx, (np.arange(ny) + 0.5) * dx)   # 行 0 が南
    z = -depth(X)
    wall = breakwater_cells(X, Y)
    # 斜めの堤が 4 近傍でつながっていること(2 × 2 の市松模様がないこと)を確かめる
    chk = (wall[:-1, :-1] & wall[1:, 1:] & ~wall[1:, :-1] & ~wall[:-1, 1:]) | \
          (wall[1:, :-1] & wall[:-1, 1:] & ~wall[:-1, :-1] & ~wall[1:, 1:])
    if chk.any():
        sys.exit(f"make_init.py: breakwater cells touch only at corners at dx = {dx}")
    mask = (~wall).astype(int)
    x0, x1, y0, y1 = BED
    sd = np.where((X > x0) & (X < x1) & (Y > y0) & (Y < y1) & ~wall, SAND, 0.0)
    # ファイルは 1 行目が北
    np.savetxt(os.path.join(ddir, "z.txt"), z[::-1], fmt="%.5f")
    np.savetxt(os.path.join(ddir, "mask.txt"), mask[::-1], fmt="%d")
    np.savetxt(os.path.join(ddir, "sd.txt"), sd[::-1], fmt="%.3f")
    head = (f"! make_init.py が書いた格子(格子 {dx * 100:g} cm)\n&list_geoinfo\n  nx = {nx}\n  ny = {ny}\n"
            f"  dx = {dx:g}\n  dy = {dx:g}\n"
            f"  f_ztype = 1\n  fn_z = 'z.txt'             ! 地盤高(静水面 = 0。図-1 の断面)\n"
            f"  f_masktype = 1\n  fn_mask = 'mask.txt'       ! 防波堤のセルを領域から外す(越流しない)\n"
            f"  f_rntype = 0\n" + f"  rn0 = {RN}".ljust(29) + "! Manning の粗度係数(論文)\n")
    with open(os.path.join(ddir, "geoinfo.txt"), "w") as f:
        f.write(head + "/\n")
    with open(os.path.join(ddir, "geoinfo_mov.txt"), "w") as f:
        f.write(head + "  f_sdtype = 1\n  fn_sd = 'sd.txt'           ! 侵食できる土層の厚さ(移動床 0.15 m、ほかは 0 = 固定床)\n"
                "/\n")
    # 沖の境界: 西の枠の列 i = 1 の全セル(行 j は北から)
    with open(os.path.join(ddir, "stage_cells.txt"), "w") as f:
        for j in range(1, ny + 1):
            f.write(f"1 {j}\n")
    # プローブ: 点を囲む 4 つのセル中心(重み 0 のセルは置かない)
    probes = []
    for name, (px, py) in GAUGES.items():
        ax, ay = px / dx - 0.5, py / dx - 0.5
        i0, j0 = math.floor(ax + 1e-9), math.floor(ay + 1e-9)
        wx, wy = ax - i0, ay - j0
        cand = [(i0, j0, (1 - wx) * (1 - wy)), (i0 + 1, j0, wx * (1 - wy)), (i0, j0 + 1, (1 - wx) * wy),
                (i0 + 1, j0 + 1, wx * wy)]
        ok = [(i_, j_, w) for i_, j_, w in cand if w > 1e-6 and not wall[j_, i_]]
        ws = sum(w for _, _, w in ok)
        for i_, j_, w in ok:
            probes.append((name, w / ws, (i_ + 0.5) * dx, (j_ + 0.5) * dx))
    with open(os.path.join(ddir, "record.txt"), "w") as f:
        f.write("! make_init.py が書いたプローブ(南西端を原点とする座標 m)。水位計との対応は probes.csv\n"
                "&list_record\n  pbxytype = 1\n")
        for n, p in enumerate(probes, 1):
            f.write(f"  pbxy(:,{n}) = {p[2]:.5f}, {p[3]:.5f}\n")
        f.write("/\n")
    with open(os.path.join(ddir, "probes.csv"), "w") as f:
        f.write(f"# dx={dx:g} nx={nx} ny={ny} cells={int(mask.sum())} breakwater_cells={int(wall.sum())}\n")
        f.write("# gauge = 水位計の名前(同じ名前のプローブを重み w で平均する)。x・y = プローブの座標 (m。南西端が原点)\n")
        f.write("no,gauge,w,x,y\n")
        for n, p in enumerate(probes, 1):
            f.write(f"{n},{p[0]},{p[1]:.6f},{p[2]:.5f},{p[3]:.5f}\n")
    print(f"{os.path.relpath(ddir, HERE)}: nx = {nx}, ny = {ny}, cells = {int(mask.sum())} "
          f"(breakwater {int(wall.sum())}), sand = {sd.sum() * dx * dx:.3f} m3, probes = {len(probes)}")
    return ddir


def stage_series(bed, raw):
    """沖の境界に与える水位の時系列 (t s, eta m) と計測点の名前。末尾の 0 の並び(記録の終わり。H2 の 236.7 秒から)を
    外し、raw でなければ SMOOTH_S 秒の中心移動平均にする"""
    src, gauge = ("offshore_fixed.csv.gz", "AA3") if bed == "fix" else ("offshore_movable.csv.gz", "H2")
    d = read_csv(os.path.join(DATA, src))
    n = np.nonzero(d["eta"] != 0.0)[0][-1] + 1
    t = d["t"][:n]
    return t, smooth(t, d["eta"][:n], 0.0 if raw else SMOOTH_S), gauge


def write_stage(ddir, bed, raw):
    """沖の水位の時系列(時刻 min、水位 m)と水位規定の設定を書く"""
    t_all, eta, gauge = stage_series(bed, raw)
    w = 0.0 if raw else SMOOTH_S
    tag = f"{bed}{'_raw' if raw else ''}"
    with open(os.path.join(ddir, f"stage_{tag}.txt"), "w") as f:
        for t, e in zip(t_all, eta):
            f.write(f"{t / 60.0:.7f} {e:.6f}\n")
    with open(os.path.join(ddir, f"boundary_{tag}.txt"), "w") as f:
        f.write(f"! make_init.py が書いた沖の境界: 西の枠の列のセルに、沖の計測点 {gauge} の水位"
                f"({'平滑化なし' if raw else f'{w:g} 秒の中心移動平均'})を与える\n"
                f"&list_bound_stage\n  fn_stage_cell(1) = 'stage_cells.txt'\n  fn_stage_val(1) = 'stage_{tag}.txt'\n/\n")
    return f"boundary_{tag}.txt"


def write_param(name, ddir, dx, bed, pick, tags, bfile):
    """param.txt(mov_ik の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く。

    差し替えは キー → (値, 注釈)。注釈が None なら雛形の注釈を残し、値が None なら行を消す。"""
    if name == BASE:
        return
    rel = os.path.relpath(ddir, HERE)
    rep = {"dt": (f"{DT_PER_DX * dx:g}", None), "dir_data": (f"'{rel}'", None),
           "fn_record": (f"'{rel}/record.txt'", None), "dir_result": (f"'result_{name}'", None)}
    gm = {}                         # &list_geomorph の差し替え
    drop = set()                    # &list_sysparam から消す行
    if bed == "fix":
        rep["tt"] = (f"{TT[bed]:g}", "計算終了 (s)。港の 9 点の水位・流速を 0〜120 秒で比べる(段波は 30 秒ごろ港に着く)")
        rep["fn_geoinfo"] = (f"'{rel}/geoinfo.txt'", "格子・地盤高・防波堤のマスク・粗度(make_init.py)")
        rep["fn_boundary"] = (f"'{rel}/{bfile}'", "西の枠の列に沖の計測点 AA3 の水位(固定床実験)を与える")
        drop = {"f_out_z", "f_out_hs", "fn_geomorph"}
    else:
        rep["fn_geoinfo"] = (f"'{rel}/geoinfo_mov.txt'", None)
        rep["fn_boundary"] = (f"'{rel}/{bfile}'", None)
        if pick == "lin":
            esa = ESA * (0.5 if "half" in tags else 2.0 if "dbl" in tags else 1.0)
            gm["f_esform"] = ("1", "平衡濃度の式: 超過掃流力に線形な簡易式 Ceq = susp_esa (τ*/τ*c − 1)")
            gm["susp_esa"] = (f"{esa:g}", "係数。計測の侵食量に合わせた値" + ("" if esa == ESA else
                              f"の {esa / ESA:g} 倍(校正の感度)"))
            gm["susp_tausc"] = ("0.12", "浮遊の限界無次元掃流力(掃流砂と同じ)")
        if pick == "vr":            # van Rijn の巻き上げ関数(developer.md §214)。限界無次元掃流力は mov_lin と同じ
            gm["f_esform"] = ("3", "平衡濃度(巻き上げ量)の式: van Rijn の巻き上げ関数。係数は既定の 3.3e-4 で、校正しない")
            gm["susp_tausc"] = ("0.12", "浮遊の限界無次元掃流力(掃流砂と同じ)")
        if pick is None:            # mov_bl: 浮遊砂なし
            gm["f_suspend"] = ("0", "浮遊砂なし(掃流砂だけ)")
            gm["f_esform"] = (None, None)
            gm["susp_d50"] = (None, None)
            drop.add("f_out_hs")
        if "nobl" in tags:
            gm["f_fluvial"] = ("0", "掃流砂なし(浮遊砂だけ)")
            for k in ("f_qbform", "fluv_d50", "fluv_tausc"):
                gm[k] = (None, None)
        if "b2" in tags:
            gm["susp_beta"] = ("2.0", "沈降の底面濃度係数(既定 1)。論文の底面濃度の式で u* = 0.04 m/s のときの比 2 に近い")
        if "beta" in tags:          # 論文と同じ指数分布の底面濃度(developer.md §212)
            gm["f_suspbeta"] = ("1", "沈降の底面濃度係数 β = a/(1 − e^(−a))、a = w_f/(c_k κ u*)(c_k = 0.2 は既定)")
        if "sec" in tags:           # 掃流砂の向きの補正(蛇行の例題と同じ 2 つの項。係数は既定)
            gm["fluv_slope"] = ("1", "掃流砂の向きの補正: 河床勾配の項(係数は既定)")
            gm["f_secflow"] = ("1", "掃流砂の向きの補正: 平衡二次流の項 r = N* h κ(N* = 7.0 は既定)")
        if "ssec" in tags:          # 浮遊砂を渦の内側へ運ぶ二次流の輸送(developer.md §182)
            gm["susp_secflow"] = ("1", "浮遊砂の二次流の輸送(平衡型。N* = 7.0・c_k = 0.2 は既定)")
        if "sat" in tags:           # 急な湾曲での二次流の飽和の補正(developer.md §183)
            gm["sec_sat"] = ("1", "急な湾曲での二次流の飽和の補正 f(β)(Blanckaert・de Vriend 2010)")
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_gm, in_note = set(), False, False

    def put(line, val, com):
        head, _, tail = line.partition("=")
        vc = tail.split("!", 1)
        col = line.index("!") if len(vc) > 1 else 28          # 注釈の桁は雛形の行にそろえる
        line = f"{head}= {val}"
        c = com if com is not None else (vc[1].strip() if len(vc) > 1 else None)
        return line.ljust(max(col, len(line) + 1)) + "! " + c if c else line

    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/tsunami_harbor:"):        # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは mov_ik" in st:                       # 雛形の説明の 3 行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        if st.startswith("&list_geomorph"):
            if bed == "fix":
                break                # 固定床は &list_geomorph を書かない(param.txt の最後の群)
            in_gm = True
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if not in_gm and key in drop:
            continue
        table = gm if in_gm else rep
        if key in table:
            done.add(key)
            val, com = table[key]
            if val is None:
                continue
            line = put(line, val, com)
        if in_gm and st == "/":
            for k, (val, com) in gm.items():    # 雛形にない行(susp_esa など)は群の終わりに足す
                if k not in done and val is not None:
                    out.append(put(f"  {k} = 0", val, com))
                    done.add(k)
            in_gm = False
        out.append(line)
    missing = (set(rep) | {k for k, (v, _) in gm.items() if v is not None}) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    if "corner" in tags:            # 雛形にない &list_enc を足す(既定の設定で動く雛形のままにする)
        k = next(i for i, s in enumerate(out) if s.lstrip().startswith("fn_initial"))
        out.insert(k, put("  fn_enc = 0", "'-'", "ENC の設定(下の &list_enc)"))
        out = "\n".join(out).rstrip().splitlines()
        out += ["", "&list_enc", put("  f_opening_dynamic = 0", "4", "塞がれた開口の振り替えに、壁の角の規則を足す(既定は 3)"), "/"]
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS
    built = {}
    for name in names:
        bed, pick, dx, tags = parse_case(name)
        if dx not in built:
            built[dx] = build_grid(dx)
        ddir = built[dx]
        bfile = write_stage(ddir, bed, "raw" in tags)
        write_param(name, ddir, dx, bed, pick, tags, bfile)


if __name__ == "__main__":
    main()
