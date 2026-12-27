#!/usr/bin/env python3
"""tsunami_debris: 津波に流される箱(瓦礫の模型)の水槽実験(Rueben ら 2014)の入力と設定を作る

  python3 make_init.py                 CASES・SENS・BMI のすべてのケースの入力(input_<格子>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: box9 box4_wall)

ケース名は <箱の配置>[_<感度>]。
  箱の配置   box1・box4・box9 = 自由に動く箱 1・4・9 個(論文の構成 1・3・7)
             box4f = 箱 4 個と、その岸側の角に接する固定の箱(構成 4)
  感度       _dx20・_dx5 = 格子 20 cm・5 cm(既定 10 cm)
             _n012 = Manning の粗度係数 0.012(既定 0.010)
             _wave95・_wave105 = 沖の水位計の換算の係数を 5 % 小さく・大きくする
             _wall = 奥の砕石の代わりに、砕石の前の面(x 42.2 m)を壁にする
             _front = 乾いた面へ進む段波の先端の遅れを減らす設定にする(f_front_velocity = 1。既定 0)
             _crit10 = 瓦礫が動き始める水深を 0.10 m にする(既定は喫水の 0.0403 m)
             _nofloat = 止まった瓦礫を再び動かさない(bd_wfloat = 0)
             _slowstop = 止まる速さと再び動く速さを ENCflow の既定(bd_wstop = 0.01、bd_wfloat = 0)にする
  BMI の計算 <箱の配置>_bmi・<箱の配置>_react = 瓦礫のラスタの代わりに、箱を 1 個ずつ動かす(bmi/python/drift_bodies.py)。
             _react は、箱が水から受ける抗力を流れに返す。どちらも格子・先端の印を挟める(box4_dx20_react など)
  param.txt は box4(格子 10 cm)の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、行を差し替えて書く。

座標: 計算領域の x は水槽の x(造波板の中立の位置からの岸向きの距離)から X_WEST を引いた値、y は水槽の y(水槽の中心線
からの沿岸方向の距離)から Y_S を引いた値。ラスタの 1 行目(計算の北の枠)が水槽の y の大きい側の仕切り壁。
README・図の位置は水槽の座標で書く。

入力の作り方(README の「入力の作り方」):
  地盤高   水槽の底から、x = 10 m で 1/15 の斜面、x = 17.5 m(高さ 0.5 m)で 1/30 の斜面が始まり、x = 32.5 m から先が高さ
           1 m の平らな面(論文の Fig. 2)。幅は仕切り壁の間の 8.4 m。
  砕石     平らな面の奥(x 42.2〜43.75 m)の、反射を弱めるための砕石(径 5 cm ほど)。空隙率 p = 0.4(仮定)と、Ergun の式の
           慣性の項の抵抗 C_D·a = 3.5 (1 − p)/d で与える。
  沖の境界 西の枠の列 i = 1 のセルを沖の水位計 WG2 の位置に置き、水位規定セルにする。水位 = 静水深 + 0.232 × 記録の値
           (0.232 m/V は、造波板の動きから計算した波と合わせた換算の係数。plot_results.py の図 wave)。
  箱       箱が占める面積の割合 × 箱の高さ 0.4 m を、瓦礫の量 (m3/m2) としてセルに置く。固定の箱は領域マスクで外す。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_rueben")

# ---- 水槽(論文の Fig. 2・公開のデータの配置図。長さ m、水槽の座標系)
SWL = 0.9056                           # 静水深
X_WG2 = 2.26                           # 沖の水位計 WG2(西の枠の列のセル中心をここに置く)
SLOPES = ((10.0, 0.0), (17.5, 0.5), (32.5, 1.0))   # 斜面の折れ点 (x, 高さ)
X_ROCK, X_END = 42.2, 43.75            # 奥の砕石の前の面と、水槽の奥の壁
Y_S, Y_N = -3.75, 4.65                 # 仕切り壁(この間 8.4 m を計算する)
GAUGES = (("wg4", 9.55, 0.55), ("wg6", 19.22, 0.56), ("us3", 30.68, -3.20), ("us4", 31.89, 0.54))
X_LINE, Y_LINE = 30.0, 0.54            # 岸沖方向の 1 列のプローブの始まりと、沿岸方向の位置(USWG4・ADV2 と同じ)

# ---- 箱(論文の本文と、公開のデータの構成ごとの配置の表)
BOX, H_BOX, M_BOX = 0.60, 0.40, 14.5   # 一辺・高さ (m)・質量 (kg)
X_BOX, Y_BOX = 34.34, 0.22             # 沖・y の小さい側の角の箱の、角の位置
N_SIDE = {"box1": 1, "box4": 2, "box9": 3, "box4f": 2}   # 1 辺に並ぶ箱の数
FIXED = (35.54, 1.22)                  # 固定の箱の角の位置(構成 4)
DRAFT = M_BOX / (1000.0 * BOX ** 2)    # 喫水 (m)
SG_BOX = M_BOX / (1000.0 * BOX ** 2 * H_BOX)       # 見かけの比重

# ---- 計算の設定
WG_SCALE = 0.232                       # 沖の水位計の値(記録計の電圧)→ 水位 (m/V)。図 wave の比較で決めた
RN = 0.010
P_ROCK, D_ROCK = 0.4, 0.05             # 砕石の空隙率(仮定)と径 (m)
CDA_ROCK = 3.5 * (1.0 - P_ROCK) / D_ROCK           # Ergun の式の慣性の項に等しい C_D·a (1/m)
DT_PER_DX = 0.125
BASE = "box4"
CASES = ["box1", "box4", "box9", "box4f"]
TAGS = ("dx20", "dx5", "front", "n012", "wave95", "wave105", "wall", "crit10", "nofloat", "slowstop")
SENS = [f"{BASE}_{t}" for t in TAGS]
BMI = [f"{c}_{k}" for c in ("box1", "box4", "box9", "box4f", "box4_dx20", "box4_front", "box4_dx5") for k in ("bmi", "react")]
TITLE = {"box1": "箱 1 個", "box4": "箱 4 個", "box9": "箱 9 個", "box4f": "箱 4 個と固定の箱"}
TAG_TITLE = {"n012": "粗度 0.012", "wave95": "沖の水位の換算の係数を 0.95 倍", "wave105": "沖の水位の換算の係数を 1.05 倍",
             "wall": "奥の砕石の前の面を壁にする", "front": "段波の先端の遅れを減らす設定", "crit10": "動き始める水深 0.10 m",
             "nofloat": "止まった瓦礫を再び動かさない", "slowstop": "止まる速さ・再び動く速さを既定の値にする"}


def parse_case(name):
    """ケース名から (箱の配置, 感度の印, 格子) を返す"""
    m = re.fullmatch(r"(box1|box4f|box4|box9)(?:_(%s))?(?:_(bmi|react))?" % "|".join(TAGS), name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    tag = m.group(2) or ""
    return m.group(1), tag, {"dx20": 0.20, "dx5": 0.05}.get(tag, 0.10)


def bmi_kind(name):
    """BMI で箱を 1 個ずつ動かすケースなら、反作用を返すか(bmi・react)。それ以外は空"""
    m = re.search(r"_(bmi|react)$", name)
    return m.group(1) if m else ""


def case_title(name):
    """設定ファイルの見出しに書くケースの説明"""
    cfg, tag, dx = parse_case(name)
    kind = {"bmi": "、箱を BMI で 1 個ずつ動かす", "react": "、箱を BMI で 1 個ずつ動かす(流れへの反作用あり)"}.get(bmi_kind(name), "")
    return TITLE[cfg] + (f"、{TAG_TITLE[tag]}" if tag in TAG_TITLE else "") + f"、格子 {dx * 100:g} cm" + kind


def read_csv(name):
    """data_rueben/ の CSV(# の行を飛ばし、1 行目が列名)を列名 → 値の並びの辞書で返す(空欄は nan)"""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
    rows = [[float(v) if v else math.nan for v in ln.split(",")] for ln in lines[1:]]
    return dict(zip(lines[0].split(","), np.array(rows).T))


def bed(x):
    """地盤高(水槽の底から)"""
    xs, zs = zip(*SLOPES)
    return np.interp(x, xs, zs)


def geometry(dx, x_end=X_END):
    """格子の大きさと、セル中心の水槽の座標 (x, y)(y は小さい順)"""
    x_west = X_WG2 - 0.5 * dx
    nx, ny = int(round((x_end - x_west) / dx)), int(round((Y_N - Y_S) / dx))
    return x_west, nx, ny, x_west + (np.arange(nx) + 0.5) * dx, Y_S + (np.arange(ny) + 0.5) * dx


def cover(c, dx, a, b):
    """幅 dx のセル(中心 c)が区間 a〜b と重なる割合"""
    return np.clip(np.minimum(c + dx / 2, b) - np.maximum(c - dx / 2, a), 0.0, None) / dx


def log_diameter(draft, sg):
    """比重 sg の横向きの円柱が喫水 draft で浮く直径 (m)。沈む弓形の中心角 θ は θ − sinθ = 2π sg(流木の喫水の式)"""
    lo, hi = 0.0, 2.0 * math.pi
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if mid - math.sin(mid) < 2.0 * math.pi * sg else (lo, mid)
    return draft / (0.5 * (1.0 - math.cos(0.5 * lo)))


def build_grid(dx, wall):
    """input_<格子>/ に地盤高・砕石・箱の量・マスク・境界・プローブを書き、(フォルダの名前, nx, ny) を返す"""
    name = f"input_dx{dx * 100:g}" + ("_wall" if wall else "")
    ddir = os.path.join(HERE, name)
    os.makedirs(ddir, exist_ok=True)
    x_west, nx, ny, x, y = geometry(dx, X_ROCK if wall else X_END)

    def save(fn, a, fmt):                       # ファイルの 1 行目が北(水槽の y の大きい側)
        np.savetxt(os.path.join(ddir, fn), np.broadcast_to(a, (ny, nx))[::-1], fmt=fmt)

    rock = x > X_ROCK
    save("z.txt", bed(x), "%.5f")
    save("gv.txt", np.where(rock, P_ROCK, 1.0), "%.2f")
    save("cda.txt", np.where(rock, CDA_ROCK, 0.0), "%.1f")
    for cfg, n in N_SIDE.items():
        if cfg == "box4f":
            continue                            # 箱の量は box4 と同じ
        s = H_BOX * np.outer(cover(y, dx, Y_BOX, Y_BOX + n * BOX), cover(x, dx, X_BOX, X_BOX + n * BOX))
        save(f"stock_{cfg}.txt", s, "%.5f")
    hole = np.outer((y > FIXED[1]) & (y < FIXED[1] + BOX), (x > FIXED[0]) & (x < FIXED[0] + BOX))
    save("mask_box4f.txt", (~hole).astype(int), "%d")
    # BMI の見本に渡す物体: 動く箱と、動かない四角(奥の砕石・両側の壁・固定の箱)。座標は計算領域の左下隅から
    for cfg, n in N_SIDE.items():
        with open(os.path.join(ddir, f"bodies_{cfg}.csv"), "w", encoding="utf-8") as f:
            f.write("name,x,y,angle,length,width,mass\n")
            for k in range(n * n):
                xb, yb = X_BOX + (k // n + 0.5) * BOX - x_west, Y_BOX + (k % n + 0.5) * BOX - Y_S
                f.write(f"{k + 1},{xb:.4f},{yb:.4f},0,{BOX:g},{BOX:g},{M_BOX:g}\n")
        with open(os.path.join(ddir, f"fixed_{cfg}.csv"), "w", encoding="utf-8") as f:
            f.write("x,y,angle,length,width\n")
            f.write(f"{(X_ROCK + X_END) / 2 - x_west:.4f},{(Y_N - Y_S) / 2:.4f},0,{X_END - X_ROCK:.4f},{Y_N - Y_S:.4f}\n")
            for yw in (-0.5, Y_N - Y_S + 0.5):  # 両側の壁(厚さ 1 m)
                f.write(f"{(X_END - x_west) / 2:.4f},{yw:.4f},0,{X_END - x_west:.4f},1\n")
            if cfg == "box4f":
                f.write(f"{FIXED[0] + BOX / 2 - x_west:.4f},{FIXED[1] + BOX / 2 - Y_S:.4f},0,{BOX:g},{BOX:g}\n")
    with open(os.path.join(ddir, "stage_cells.txt"), "w") as f:
        f.writelines(f"1 {j}\n" for j in range(1, ny + 1))
    # プローブ: 計測点の両側のセル中心(x で内挿する)と、岸沖方向の 1 列
    row = lambda yp: int(np.argmin(np.abs(y - yp)))   # noqa: E731
    probes = []
    for g, gx, gy in GAUGES[:3]:
        a = (gx - x_west) / dx - 0.5
        i = math.floor(a + 1e-9)
        probes += [(g, 1.0 - (a - i), i, row(gy)), (g, a - i, i + 1, row(gy))]
    probes += [("line", 1.0, i, row(Y_LINE)) for i in np.nonzero(x > X_LINE)[0]]
    with open(os.path.join(ddir, "record.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いたプローブ(計算領域の南西端を原点とする座標 m)。計測点との対応は probes.csv\n"
                "&list_record\n  pbxytype = 1\n")
        f.writelines(f"  pbxy(:,{n}) = {(i + 0.5) * dx:.5f}, {(j + 0.5) * dx:.5f}\n" for n, (_, _, i, j) in enumerate(probes, 1))
        f.write("/\n")
    with open(os.path.join(ddir, "probes.csv"), "w", encoding="utf-8") as f:
        f.write(f"# dx={dx:g} nx={nx} ny={ny} x_west={x_west:g} y_south={Y_S:g}\n"
                "# gauge = 計測点の名前(同じ名前のプローブを重み w で平均する)。line = 岸沖方向の 1 列。x・y = 水槽の座標 (m)\n"
                "no,gauge,w,x,y\n")
        f.writelines(f"{n},{g},{w:.6f},{x[i]:.4f},{y[j]:.4f}\n" for n, (g, w, i, j) in enumerate(probes, 1))
    d = read_csv("flow.csv")
    for tag, fac in (("", 1.0), ("_wave95", 0.95), ("_wave105", 1.05)):
        with open(os.path.join(ddir, f"stage{tag}.txt"), "w") as f:
            f.writelines(f"{t / 60.0:.7f} {SWL + fac * WG_SCALE * v:.5f}\n" for t, v in zip(d["t"], d["wg2"]))
    print(f"{name}: nx = {nx}, ny = {ny}, probes = {len(probes)}, rock cells = {int(rock.sum())} columns, "
          f"fixed box = {int(hole.sum())} cells")
    return name, nx, ny


def write_param(name, ddir, nx, ny):
    """param.txt(box4 の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く。差し替えは キー → (値, 注釈 か None)"""
    cfg, tag, dx = parse_case(name)
    stock = "box4" if cfg == "box4f" else cfg
    rep = {"dt": (f"{DT_PER_DX * dx:g}", None), "nx": (nx, None), "ny": (ny, None), "dx": (f"{dx:g}", None),
           "dy": (f"{dx:g}", None), "fn_record": (f"'{ddir}/record.txt'", None), "dir_data": (f"'{ddir}'", None),
           "dir_result": (f"'result_{name}'", None), "fn_bdstock": (f"'stock_{stock}.txt'", None)}
    if cfg == "box4f":
        rep["f_masktype"] = ("1", "固定の箱のセルを、次の行のマスクで領域から外す")
    if tag == "n012":
        rep["rn0"] = ("0.012", "Manning の粗度係数")
    if tag in ("wave95", "wave105"):
        rep["fn_stage_val(1)"] = (f"'stage_{tag}.txt'", f"静水面 + WG2 の水位の {'0.95' if tag == 'wave95' else '1.05'} 倍")
    if tag == "front":
        rep["f_front_velocity"] = ("1", "乾いた面へ進む段波の先端の遅れを減らす(既定 0)")
    if tag == "crit10":
        rep["bd_hcrit"] = ("0.10", "動き始める水深 (m)")
    if tag in ("nofloat", "slowstop"):
        rep["bd_wfloat"] = ("0", "止まった瓦礫は、また動き始めない(既定)")
    if tag == "slowstop":
        rep["bd_wstop"] = ("0.01", "水深が喫水より浅くなったときに止まる速さ (m/s。既定)")
    if bmi_kind(name):
        rep["fn_bldgdebris"] = ("''", "瓦礫のラスタの計算は使わない。箱は bmi/python/drift_bodies.py が動かす(make bmi)")
        rep["f_out_hbd"] = rep["f_out_wbd"] = ("0", "瓦礫は出力しない")
        rep["dt_file"] = ("0.5", "0.5 秒おき")
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/tsunami_debris:"):        # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは box4" in st:                         # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in rep:
            done.add(key)
            val, com = rep[key]
            head, _, tail = line.partition("=")
            old = tail.split("!", 1)
            com = com if com is not None else (old[1].strip() if len(old) > 1 else None)
            col = line.index("!") if len(old) > 1 else 28       # 注釈の桁は雛形の行にそろえる
            line = f"{head}= {val}"
            line = line.ljust(max(col, len(line) + 1)) + "! " + com if com else line
        out.append(line)
        if key == "f_masktype" and cfg == "box4f":
            out.append("  fn_mask = 'mask_box4f.txt'")
    if set(rep) - done:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(set(rep) - done)}")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS + BMI
    print(f"box: draft = {DRAFT:.4f} m, specific gravity = {SG_BOX:.4f} -> bd_dlog = {log_diameter(DRAFT, SG_BOX):.4f} m; "
          f"rock: C_D a = {CDA_ROCK:g} 1/m")
    built = {}
    for name in names:
        _, tag, dx = parse_case(name)
        key = (dx, tag == "wall")
        if key not in built:
            built[key] = build_grid(*key)
        if name != BASE:
            write_param(name, *built[key])


if __name__ == "__main__":
    main()
