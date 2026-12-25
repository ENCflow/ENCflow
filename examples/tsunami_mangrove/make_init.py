#!/usr/bin/env python3
"""tsunami_mangrove: マングローブの模型林が背後の建物群に届く津波を弱める水理実験(Tomiczek ら 2020)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_dx<格子>/)と設定(param_<ケース>.txt)
                                       を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: m8_erf2 m0_erf2)

ケース名は <配置>_<波>[_<感度>]。
  配置   m0 = 樹林なし、m4 = 4 列(陸側の 50 本。幹の岸沖の幅 0.51 m)、m8 = 8 列(100 本。1.19 m)
  波     erf1・erf2・erf3 = 論文の表 4 の ERF1〜ERF3(造波の scale factor 400・300・200。ERF3 は林の沖で砕ける)
  感度   _cd05・_cd2 = 樹林の C_D·a を 1/2・2 倍
         _vert = 根の前面の面積を、根の鉛直の広がりだけで見積もる(根を流れに平行に置いた下限。既定は向きで平均)
         _zp100 = 棚の高さを 1.00 m にする(既定 0.993 m。1 m は論文の本文の値)
         _dx10 = 格子 10 cm(既定 5 cm)
         _corner = 壁の角の規則を足す(&list_enc の f_opening_dynamic = 4。既定 3)
  param.txt は m8_erf2(格子 5 cm)の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・入力・結果の
  場所の行と初期水位の行を差し替えて書く。

座標: 計算領域の x は水槽の x(造波板の中立の位置からの岸向きの距離)から X_WEST を引いた値、y は水槽の y(水槽の中心線
からの沿岸方向の距離。岸を向いて左が正)に 5 m を足した値。ラスタの 1 行目(計算の北の枠)が水槽の y = +5 m の導流壁。
README・図の位置は水槽の座標で書く。

入力の作り方(README の「入力の作り方」):
  地盤高   論文の図 3: 水槽の底から x = 11.66 m で 1/20 の斜面が始まり、x = 31.66 m で高さ Z_PLATFORM の棚になる。
           棚は x = 41.66 m で終わり、その先の貯水槽に水が落ちる(東の枠を自由流出にする)。導流壁(y = ±5 m)の間を
           計算し、西の枠を沖の水位計 wg1〜wg3 の位置(x = 14.05 m)に置く。棚の高さは論文の本文で 1 m、樹木の幹の
           根元の測量で 0.989〜0.998 m(平均 0.993 m)、論文の表 3 の建物の模型の底で 0.993 m で、0.993 m にする
           (1.00 m は感度 _zp100)。
  建物     一辺 0.40 m の立方体 100 個(10 列 × 10 列)。中心(structures.csv)から ±0.20 m の中にセル中心がある
           セルを領域から外す(格子 5 cm で 8 × 8 セル)。
  樹林     幹の位置(mangroves.csv)ごとに、1 本が受け持つ岸沖 0.17 m × 沿岸 0.19 m の矩形(表 1 の間隔)に、その木の
           層ごとの前面の面積を一様に広げ、セルと重なる面積の割合で足して前面の面積の密度 a (1/m) にする。
           前面の面積: 幹は直径 0.013 m・高さ 0.26 m の円柱。根は表 2 の 11 組の放物線 z = H_R (1 − (s/x_R)²)
           (|s| ≤ x_R。幹で頂点になり両側の地面に届く直径 2.5 mm の針金 2 本)を、流れに直交する面に投影した長さ × 直径。
           根の向きは鉛直面の中で一様に分布するとして平均する(論文の図 1(b)。らせんに 45° ずつ回した 11 の穴)。
           層は 3 つ: 根の下半分 0〜0.076 m、根の上半分 0.076〜0.152 m、幹だけ 0.152〜0.26 m。C_D = 1。
  沖の境界 西の枠の列 i = 1 のセルを水位規定セルにし、静水深(試行の記録の値)に wg1〜wg3 の水位の平均を足して与える。
  水位計   計測点(gauges.csv)ごとに、点を囲む 4 つのセル中心に置いたプローブを後処理で双 1 次補間の重みで平均する
           (重みは input_dx<格子>/probes.csv)。6 分力計の箱は、前面(沖側)と背面に接するセルのプローブの水深から、
           静水圧の差の力 F = ρ g Δy Σ (h_前² − h_背²)/2 を後処理で見積もる。
"""
import gzip
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_tomiczek")

# ---- 水槽(論文の図 3、データの配置の CSV。長さ m、水槽の座標系)
X_GAUGE = 14.05                # 沖の水位計 wg1〜wg3 の岸沖の位置(西の枠の列のセル中心をここに置く)
X_TOE, X_CREST = 11.66, 31.66  # 1/20 の斜面の始まりと棚の沖の縁
X_END = 41.66                  # 棚の陸の端(この先は貯水槽)
Y_WALL = 5.0                   # 導流壁(y = ±5 m)
Z_PLATFORM = 0.993             # 棚の高さ(水槽の底から。幹の根元の測量の平均と、論文の表 3 の建物の模型の底)
BOX_HALF = 0.20                # 建物の模型(一辺 0.40 m の立方体)の半分
LOAD_BOX = "load1Fx"           # 6 分力計の箱(structures.csv の名前)

# ---- 樹木の模型(論文の表 1・表 2。Ohira ら 2013 の Rhizophora の形を縮尺 1/16 にしたもの)
DBH, H_TRUNK = 0.013, 0.26     # 幹の直径と高さ
PHI = 0.0025                   # 根の直径
HR = (0.025, 0.038, 0.051, 0.064, 0.076, 0.089, 0.102, 0.114, 0.127, 0.140, 0.152)   # 根の高さ H_R,i
XR = (0.021, 0.045, 0.069, 0.092, 0.116, 0.140, 0.164, 0.188, 0.212, 0.236, 0.259)   # 根の広がり x_R,i
TILE_X, TILE_Y = 0.17, 0.19    # 1 本が受け持つ岸沖・沿岸の幅(列の間隔と列の中の間隔)
LAYERS = (0.076, 0.152, 0.26)  # 層の上端(地面から)
CD = 1.0                       # 抗力係数(1 本の円柱。幹と根のまわりの Re は 3×10^3〜3×10^4)

# ---- 計算の設定
RN = 0.012                     # Manning の粗度係数(コンクリートの目安。論文に書かれていない)
DX_BASE = 0.05
DT_PER_DX = 0.16               # dt = 0.16 Δx(クーラン数 0.5 前後)
BASE = "m8_erf2"               # param.txt そのもののケース
CONFIGS = ("m0", "m4", "m8")
WAVES = ("erf1", "erf2", "erf3")
CASES = [f"{c}_{w}" for w in WAVES for c in CONFIGS]
SENS = ["m4_erf2_cd05", "m4_erf2_cd2", "m8_erf2_cd05", "m8_erf2_cd2", "m8_erf2_vert", "m0_erf2_zp100",
        "m8_erf2_zp100", "m0_erf2_dx10", "m8_erf2_dx10", "m0_erf2_corner", "m4_erf2_corner", "m8_erf2_corner"]
WAVE_TITLE = {"erf1": "ERF1(scale factor 400)", "erf2": "ERF2(scale factor 300)",
              "erf3": "ERF3(scale factor 200。林の沖で砕ける)"}
CONFIG_TITLE = {"m0": "樹林なし", "m4": "4 列 50 本", "m8": "8 列 100 本"}


def parse_case(name):
    """ケース名から (配置, 波, 格子, 感度の印の集合) を返す"""
    m = re.fullmatch(r"(m0|m4|m8)_(erf1|erf2|erf3)((?:_cd05|_cd2|_vert|_zp100|_dx10|_corner)*)", name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    tags = set(re.findall(r"_(cd05|cd2|vert|zp100|dx10|corner)", m.group(3)))
    if m.group(1) == "m0" and tags & {"cd05", "cd2", "vert"}:
        sys.exit(f"make_init.py: case {name} has no forest to scale")
    dx = 0.10 if "dx10" in tags else DX_BASE
    return m.group(1), m.group(2), dx, tags


def case_title(name):
    """設定ファイルの見出しに書くケースの説明"""
    cfg, wave, dx, tags = parse_case(name)
    t = f"{CONFIG_TITLE[cfg]}、{WAVE_TITLE[wave].split('(')[0]}"
    t += "".join(s for k, s in (("cd05", "、C_D·a を 1/2"), ("cd2", "、C_D·a を 2 倍"),
                                ("vert", "、根の前面の面積を鉛直の広がりだけで見積もる"),
                                ("zp100", "、棚の高さ 1.00 m"),
                                ("corner", "、壁の角の規則(f_opening_dynamic = 4)")) if k in tags)
    return t + f"、格子 {dx * 100:g} cm"


def grid_tag(dx):
    return f"dx{dx * 100:g}".replace(".", "p")


def read_csv(path):
    """data_tomiczek/ の CSV(# の行を飛ばし、1 行目が列名)を列名 → 値の並びの辞書で返す(数値でない列は文字列)"""
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
    cols = lines[0].split(",")
    rows = [ln.split(",") for ln in lines[1:] if ln]
    out = {}
    for k, c in enumerate(cols):
        vals = [r[k] for r in rows]
        try:
            out[c] = np.array([float(v) for v in vals])
        except ValueError:
            out[c] = vals
    return out


def frontal_width(vert=False, n_theta=180, n_s=20000):
    """1 本の樹木の模型の層ごとの平均の前面の幅 (m)(層の中の前面の面積 / 層の厚さ)。

    根は鉛直面の中の放物線 z = H_R (1 − (s/x_R)²)(|s| ≤ x_R)で、流れに直交する面への投影の長さは、鉛直面と流れの
    なす角 θ について √((ds sinθ)² + dz²) の和。θ を 0〜π で一様に平均する。vert は θ = 0(根が流れに平行)の値で、
    鉛直の広がり |dz| だけを数える(下限)。重なり(根どうし・幹の陰)は数えない"""
    tops = np.array(LAYERS)
    zb = np.concatenate([[0.0], tops[:-1]])
    area = DBH * np.clip(np.minimum(tops, H_TRUNK) - zb, 0.0, None)
    sn = np.abs(np.sin((np.arange(n_theta) + 0.5) * np.pi / n_theta))
    for hr, xr in zip(HR, XR):
        s = np.linspace(-xr, xr, n_s + 1)
        z = hr * (1.0 - (s / xr) ** 2)
        ds, dz = np.diff(s), np.diff(z)
        zm = 0.5 * (z[1:] + z[:-1])
        if vert:
            seg = np.abs(dz)
        else:
            seg = np.sqrt((ds[:, None] * sn[None, :]) ** 2 + dz[:, None] ** 2).mean(axis=1)
        k = np.searchsorted(tops, zm, side="right")
        np.add.at(area, k, PHI * seg)
    return area / (tops - zb)


def bed(x, zp):
    """地盤高(水槽の底から)。棚の高さ zp"""
    return np.where(x < X_TOE, 0.0, np.where(x < X_CREST, zp * (x - X_TOE) / (X_CREST - X_TOE), zp))


def geometry(dx):
    """格子の大きさと、セル中心の水槽の座標 (X, Y)(行 0 が y = −5 m の側)"""
    x_west = X_GAUGE - 0.5 * dx
    nx, ny = int(round((X_END - x_west) / dx)), int(round(2 * Y_WALL / dx))
    X, Y = np.meshgrid(x_west + (np.arange(nx) + 0.5) * dx, -Y_WALL + (np.arange(ny) + 0.5) * dx)
    return x_west, nx, ny, X, Y


def build_grid(dx):
    """input_dx<格子>/ に地盤高・マスク・水位規定セル・プローブを書き、(入力のフォルダ, 情報の辞書) を返す"""
    ddir = os.path.join(HERE, "input_" + grid_tag(dx))
    os.makedirs(ddir, exist_ok=True)
    x_west, nx, ny, X, Y = geometry(dx)
    st = read_csv(os.path.join(DATA, "structures.csv"))
    wall = np.zeros(X.shape, dtype=bool)
    load_cells = None
    for name, bx, by in zip(st["name"], st["x"], st["y"]):
        inside = (np.abs(X - bx) <= BOX_HALF) & (np.abs(Y - by) <= BOX_HALF)
        wall |= inside
        if name == LOAD_BOX:
            load_cells = inside
    jj, ii = np.nonzero(load_cells)
    if len(set(jj)) * len(set(ii)) != load_cells.sum():
        sys.exit("make_init.py: the load-cell box is not a rectangle of cells")
    mask = (~wall).astype(int)
    for zp, tag in ((Z_PLATFORM, ""), (1.00, "_zp100")):
        np.savetxt(os.path.join(ddir, f"z{tag}.txt"), bed(X, zp)[::-1], fmt="%.5f")    # ファイルは 1 行目が北
    np.savetxt(os.path.join(ddir, "mask.txt"), mask[::-1], fmt="%d")
    # 沖の境界: 西の枠の列 i = 1 の全セル(行 j は北から)
    with open(os.path.join(ddir, "stage_cells.txt"), "w") as f:
        for j in range(1, ny + 1):
            f.write(f"1 {j}\n")
    # プローブ: 計測点を囲む 4 つのセル中心(重み 0 と建物のセルは置かない)
    g = read_csv(os.path.join(DATA, "gauges.csv"))
    probes = []
    for name, px, py in zip(g["name"], g["x"], g["y"]):
        if name == LOAD_BOX or name in ("wg4", "wg5", "wg6", "wg7"):
            continue
        ax, ay = (px - x_west) / dx - 0.5, (py + Y_WALL) / dx - 0.5
        i0, j0 = math.floor(ax + 1e-9), math.floor(ay + 1e-9)
        wx, wy = ax - i0, ay - j0
        cand = [(i0, j0, (1 - wx) * (1 - wy)), (i0 + 1, j0, wx * (1 - wy)), (i0, j0 + 1, (1 - wx) * wy),
                (i0 + 1, j0 + 1, wx * wy)]
        ok = [(i_, j_, w) for i_, j_, w in cand if w > 1e-6 and 0 <= i_ < nx and 0 <= j_ < ny and not wall[j_, i_]]
        ws = sum(w for _, _, w in ok)
        for i_, j_, w in ok:
            probes.append((name, w / ws, i_, j_))
    # 6 分力計の箱の前面(沖側)と背面に接するセル(沿岸方向に箱の幅のセルの数だけ)
    for k, j_ in enumerate(sorted(set(jj)), 1):
        probes.append((f"front{k}", 1.0, min(ii) - 1, j_))
        probes.append((f"back{k}", 1.0, max(ii) + 1, j_))
    with open(os.path.join(ddir, "record.txt"), "w") as f:
        f.write("! make_init.py が書いたプローブ(計算領域の南西端を原点とする座標 m)。計測点との対応は probes.csv\n"
                "&list_record\n  pbxytype = 1\n")
        for n, (_, _, i_, j_) in enumerate(probes, 1):
            f.write(f"  pbxy(:,{n}) = {(i_ + 0.5) * dx:.5f}, {(j_ + 0.5) * dx:.5f}\n")
        f.write("/\n")
    with open(os.path.join(ddir, "probes.csv"), "w") as f:
        f.write(f"# dx={dx:g} nx={nx} ny={ny} x_west={x_west:g} cells={int(mask.sum())} "
                f"box_cells={int(wall.sum())} load_box_width={len(set(jj)) * dx:g}\n")
        f.write("# gauge = 計測点の名前(同じ名前のプローブを重み w で平均する)。front・back = 6 分力計の箱の前面・背面に"
                "接するセル。x・y = プローブの位置(水槽の座標 m)\n")
        f.write("no,gauge,w,x,y\n")
        for n, (name, w, i_, j_) in enumerate(probes, 1):
            f.write(f"{n},{name},{w:.6f},{x_west + (i_ + 0.5) * dx:.4f},{-Y_WALL + (j_ + 0.5) * dx:.4f}\n")
    print(f"{os.path.relpath(ddir, HERE)}: nx = {nx}, ny = {ny}, cells = {int(mask.sum())} "
          f"(boxes {int(wall.sum())}), probes = {len(probes)}")
    return ddir, {"nx": nx, "ny": ny, "X": X, "Y": Y, "wall": wall}


def write_forest(ddir, info, cfg, dx, tags):
    """樹林の層ごとの C_D·a (1/m) と層の上端のラスタを書き、ファイルの名前の接尾辞を返す(m0 は書かない)"""
    if cfg == "m0":
        return None
    trees = read_csv(os.path.join(DATA, "mangroves.csv"))
    sel = trees["rows8"] >= (5 if cfg == "m4" else 1)
    w = frontal_width(vert="vert" in tags)
    fac = 0.5 if "cd05" in tags else 2.0 if "cd2" in tags else 1.0
    X, Y = info["X"], info["Y"]
    frac = np.zeros(X.shape)                    # セルの中で樹木の矩形が占める面積の割合の和
    for tx, ty in zip(trees["x"][sel], trees["y"][sel]):
        ox = np.clip(np.minimum(X + dx / 2, tx + TILE_X / 2) - np.maximum(X - dx / 2, tx - TILE_X / 2), 0.0, None)
        oy = np.clip(np.minimum(Y + dx / 2, ty + TILE_Y / 2) - np.maximum(Y - dx / 2, ty - TILE_Y / 2), 0.0, None)
        frac += ox * oy / (dx * dx)
    if (frac[info["wall"]] > 0).any():
        sys.exit("make_init.py: the forest overlaps a box")
    suffix = cfg + "".join(f"_{k}" for k in ("cd05", "cd2", "vert") if k in tags)
    cda = fac * CD * w / (TILE_X * TILE_Y)      # 矩形に覆われたセルの C_D·a
    for k, top in enumerate(LAYERS, 1):
        a = cda[k - 1] * frac
        np.savetxt(os.path.join(ddir, f"vd{k}_{suffix}.txt"), a[::-1], fmt="%.5f")
        np.savetxt(os.path.join(ddir, f"vt{k}.txt"), np.full(X.shape, top)[::-1], fmt="%.3f")
    print(f"  forest {suffix}: trees = {int(sel.sum())}, frontal width per tree = "
          + ", ".join(f"{v:.4f}" for v in w) + " m, C_D a = " + ", ".join(f"{v:.3f}" for v in cda)
          + f" 1/m, area = {frac.sum() * dx * dx:.3f} m2, max cover = {frac.max():.3f}")
    return suffix


def write_geoinfo(ddir, dx, info, suffix, tags):
    """geoinfo_<接尾辞>.txt を書いて名前を返す"""
    zt = "_zp100" if "zp100" in tags else ""
    zp = 1.00 if zt else Z_PLATFORM

    def kv(text, com):                          # 注釈の桁をそろえる
        return f"  {text}".ljust(29) + "! " + com + "\n"

    name = f"geoinfo_{suffix or 'm0'}{zt}.txt"
    with open(os.path.join(ddir, name), "w") as f:
        f.write(f"! make_init.py が書いた格子(格子 {dx * 100:g} cm)\n&list_geoinfo\n  nx = {info['nx']}\n"
                f"  ny = {info['ny']}\n  dx = {dx:g}\n  dy = {dx:g}\n  f_ztype = 1\n"
                + kv(f"fn_z = 'z{zt}.txt'", f"地盤高(水槽の底から。1/20 の斜面と高さ {zp:.3f} m の棚)")
                + "  f_masktype = 1\n" + kv("fn_mask = 'mask.txt'", "建物の模型のセルを領域から外す")
                + "  f_rntype = 0\n" + kv(f"rn0 = {RN}", "Manning の粗度係数(コンクリートの目安)"))
        if suffix:
            for k in range(1, len(LAYERS) + 1):
                f.write(kv(f"fn_vegdrag{k} = 'vd{k}_{suffix}.txt'", f"層 {k} の C_D·a (1/m)"))
                f.write(kv(f"fn_vegtop{k} = 'vt{k}.txt'", f"層 {k} の上端 (m。一様に {LAYERS[k - 1]:g})"))
        f.write("/\n")
    return name


def stage_series(trial):
    """沖の境界に与える水位 (t s, 水位 m。水槽の底から) と静水深"""
    tr = read_csv(os.path.join(DATA, "trials.csv"))
    swl = float(tr["swl"][tr["name"].index(trial)])
    d = read_csv(os.path.join(DATA, trial + ".csv.gz"))
    eta = (d["wg1"] + d["wg2"] + d["wg3"]) / 3.0
    if not np.all(np.isfinite(eta)):
        sys.exit(f"make_init.py: missing offshore water levels in {trial}")
    return d["t"], swl + eta, swl


def write_boundary(ddir, trial):
    """沖の水位の時系列(時刻 min、水位 m)と境界の設定を書き、(設定のファイル名, 静水深) を返す"""
    t, stage, swl = stage_series(trial)
    with open(os.path.join(ddir, f"stage_{trial}.txt"), "w") as f:
        for tk, e in zip(t, stage):
            f.write(f"{tk / 60.0:.7f} {e:.5f}\n")
    name = f"boundary_{trial}.txt"
    with open(os.path.join(ddir, name), "w") as f:
        f.write(f"! make_init.py が書いた境界(試行 {trial})\n"
                "&list_bound_edge\n  f_bc_e = 1                 ! 東の枠(棚の陸の端): 自由流出(貯水槽に落ちる)\n/\n"
                "&list_bound_stage\n  fn_stage_cell(1) = 'stage_cells.txt'   ! 西の枠の列のセル\n"
                f"  fn_stage_val(1) = 'stage_{trial}.txt'     ! 静水深 {swl:.5f} m + 沖の水位計 wg1〜wg3 の平均\n/\n")
    return name, swl


def write_param(name, ddir, dx, geo, bfile, swl):
    """param.txt(m8_erf2 の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く。

    差し替えは キー → (値, 注釈)。注釈が None なら雛形の注釈を残す。"""
    if name == BASE:
        return
    cfg, wave, _, tags = parse_case(name)
    rel = os.path.relpath(ddir, HERE)
    rep = {"dt": (f"{DT_PER_DX * dx:g}", None), "dir_data": (f"'{rel}'", None),
           "fn_geoinfo": (f"'{rel}/{geo}'", "格子・地盤高・建物のマスク・粗度(樹林なし。make_init.py)" if cfg == "m0" else None),
           "fn_boundary": (f"'{rel}/{bfile}'", None),
           "fn_record": (f"'{rel}/record.txt'", None), "dir_result": (f"'result_{name}'", None),
           "e0": (f"{swl:.5f}", None)}
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note = set(), False

    def put(line, val, com):
        head, _, tail = line.partition("=")
        vc = tail.split("!", 1)
        col = line.index("!") if len(vc) > 1 else 28          # 注釈の桁は雛形の行にそろえる
        line = f"{head}= {val}"
        c = com if com is not None else (vc[1].strip() if len(vc) > 1 else None)
        return line.ljust(max(col, len(line) + 1)) + "! " + c if c else line

    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/tsunami_mangrove:"):      # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは m8_erf2" in st:                     # 雛形の説明の 3 行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in rep:
            done.add(key)
            line = put(line, *rep[key])
        out.append(line)
    missing = set(rep) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    if "corner" in tags:                                       # 雛形にない &list_enc を足す(既定の設定で動く雛形のままにする)
        k = next(i for i, s in enumerate(out) if s.lstrip().startswith("fn_initial"))
        out.insert(k, put("  fn_enc = 0", "'-'", "ENC の設定(下の &list_enc)"))
        out = "\n".join(out).rstrip().splitlines()
        out += ["", "&list_enc", put("  f_opening_dynamic = 0", "4", "塞がれた開口の振り替えに、壁の角の規則を足す(既定は 3)"), "/"]
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS
    built, forests = {}, {}
    for name in names:
        cfg, wave, dx, tags = parse_case(name)
        if dx not in built:
            built[dx] = build_grid(dx)
        ddir, info = built[dx]
        key = (dx, cfg, tuple(sorted(tags & {"cd05", "cd2", "vert"})))
        if key not in forests:
            forests[key] = write_forest(ddir, info, cfg, dx, tags)
        suffix = forests[key]
        geo = write_geoinfo(ddir, dx, info, suffix, tags)
        bfile, swl = write_boundary(ddir, f"{cfg}_{wave}")
        write_param(name, ddir, dx, geo, bfile, swl)


if __name__ == "__main__":
    main()
