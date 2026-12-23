#!/usr/bin/env python3
"""tsunami_deposit: 津波の砂と泥の堆積の理想化した断面の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_dx<格子>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: none both_beta levee_h72)

ケース名は <海岸の条件>[_<設定>]。
  none・levee・forest・both   堤防も林もない、海岸堤防(天端 6.2 m)、海岸林(幅 300 m)、その両方
  なし     砂に働くせん断を砂粒の粗度 0.012 で求める(sed_rn)。浮遊砂の沈降の係数は既定の 1
  _beta    それに、沈降の係数を濃度の鉛直分布から求める設定を足す(f_suspbeta = 1)
  _def     どちらの設定も使わない(既定。砂に働くせん断を地表の粗度 0.025〜0.030 で求める)
  _dx10    格子 10 m(省略時 20 m)
  _h52・_h72    堤防の天端 5.2 m・7.2 m
  _w150・_w600  海岸林の幅 150 m・600 m(海側の端は x = 150 m のまま)
  _n05・_n2     海岸林の抵抗 C_D a を 0.5 倍・2 倍(本数を変えたとみなす)
  _turb・_turb3 海岸林の幹の後流の乱れが砂を動かす分を足す(fn_vegturb)。_turb3 は係数を 3 分の 1 にする
  _floor   海岸林の林床を、下草・落ち葉・根に守られて掘れない床にする(林の中の砂の厚さ 0)
  _g03     粒径 0.3 mm(省略時 0.2 mm)
  _mlo・_mhi    泥の洗い出しの速さを 1/10・5 倍(侵食の係数 M = 1e-5・5e-4 kg/m²/s)
  param.txt は none の注釈付きの雛形で、ほかのケースはその行を差し替えて書く。

断面(標高は静水面が 0、x は汀線が 0 で陸向きが正):
  水深 30 m の平らな海底(x = −62〜−6 km)、勾配 1/200 の斜面、砂浜(x = 0〜60 m で 0 → 3 m)、浜堤(3 m)、
  低地(x = 300 m の 1.5 m から勾配 1/2000 で上がる)
津波: 沖に置いた高さ 2A の水の山 2A cos²(π(x − xc)/L)。L = √(g h) T。半分の高さ A の波が岸へ進む
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GRAV = 9.8

# ---- 断面と津波
X_W, X_E = -62000.0, 6000.0                  # 沖の端は、沖へ出た波が計算の終わりまでに岸へ戻らない遠さ
SEC_X = [X_W, -6000.0, 0.0, 60.0, 120.0, 180.0, 300.0, X_E]
SEC_Z = [-30.0, -30.0, 0.0, 3.0, 3.0, 2.0, 1.5, 1.5 + (X_E - 300.0) / 2000.0]
WAVE_A, WAVE_T = 4.0, 1200.0                 # 岸へ進む波の高さ (m) と長さ(時間。s)
WAVE_GAP = 1000.0                            # 水の山の岸側の端と斜面の沖の端の間 (m)
RN_SEA, RN_LAND = 0.025, 0.030
SAND = [(0.0, 5.0), (180.0, 3.0), (480.0, 1.0)]    # (x の上限, 砂の厚さ m)。480 m から先は 0
MUD_X, MUD_B = -500.0, 5.0                   # 泥を置く範囲の岸側の端 (m) と量 (kg/m²)

# ---- 海岸堤防と海岸林
LEVEE_X, LEVEE_Z = 60.0, 6.2
FOREST_X, FOREST_W, FOREST_D = 150.0, 300.0, 0.025       # 海側の端 (m)、幅 (m)、C_D a (1/m)
STEM_D, STEM_CD = 0.2, 1.25                              # 幹の直径 (m) と抵抗係数。本数 = C_D a/(C_D d) = 0.1 本/m²

GAUGES = [-5000.0, -10.0, 600.0, 1500.0, 2500.0]         # プローブの x (m)

# ---- 計算の設定
DX_BASE = 20.0
DT_PER_DX = 0.02
BASE = "none"
SCEN = ["none", "levee", "forest", "both"]
CASES = [s + t for t in ("", "_beta", "_def") for s in SCEN]
FLOOR = ["forest_turb", "both_turb", "forest_beta_turb", "forest_def_turb", "forest_turb3", "forest_turb_floor"]
SENS = [s + "_dx10" for s in SCEN] + ["levee_h52", "levee_h72", "forest_w150", "forest_w600", "forest_n05", "forest_n2",
                                      "none_g03", "none_mlo", "none_mhi"] + FLOOR
TAGS = {"beta", "def", "dx10", "h52", "h72", "w150", "w600", "n05", "n2", "g03", "mlo", "mhi",
        "turb", "turb3", "floor"}


def parse_case(name):
    """ケース名から (海岸の条件, 格子, 設定の印の集合) を返す"""
    s, *t = name.split("_")
    if s not in SCEN or not set(t) <= TAGS:
        sys.exit(f"make_init.py: unknown case {name}")
    return s, 10.0 if "dx10" in t else DX_BASE, set(t)


def options(tags):
    """(堤防の天端 m, 林の幅 m, 林の C_D a 1/m)"""
    return ({"h52": 5.2, "h72": 7.2}.get(next((t for t in tags if t[0] == "h"), ""), LEVEE_Z),
            {"w150": 150.0, "w600": 600.0}.get(next((t for t in tags if t[0] == "w"), ""), FOREST_W),
            {"n05": 0.5, "n2": 2.0}.get(next((t for t in tags if t in ("n05", "n2")), ""), 1.0) * FOREST_D)


def stem_ct(n):
    """本数密度 n (1/m²) の林で、幹の後流の乱れが砂に足すせん断の係数 c_t(ユーザーガイドの土砂輸送の解説 §3 の式。
    乱れのエネルギーは Tanino・Nepf 2008、せん断への換算は Tseng・Tinoco 2021)"""
    phi = np.pi / 4 * n * STEM_D ** 2                    # 幹が占める体積の割合
    return 0.19 * 1.2 * (STEM_CD * phi / ((1 - phi) * np.pi / 2)) ** (2 / 3)


def input_dir(dx):
    return f"input_dx{dx:g}"


def section(dx):
    """(セル中心の x, 地盤高, 砂の厚さ, 初期水位)"""
    x = X_W + (np.arange(int(round((X_E - X_W) / dx))) + 0.5) * dx
    z = np.interp(x, SEC_X, SEC_Z)
    sd = np.zeros(len(x))
    for hi, t in reversed(SAND):
        sd[x < hi] = t
    lw = np.sqrt(GRAV * -SEC_Z[0]) * WAVE_T
    xc = SEC_X[1] - WAVE_GAP - 0.5 * lw
    eta = np.where(abs(x - xc) < 0.5 * lw, 2 * WAVE_A * np.cos(np.pi * (x - xc) / lw) ** 2, 0.0)
    return x, z, sd, eta


def write_row(ddir, name, a, fmt):
    np.savetxt(os.path.join(ddir, name), a[None, :], fmt=fmt)


def seawall_name(h):
    return "seawall.txt" if h == LEVEE_Z else f"seawall_{h * 10:.0f}.txt"


def forest_name(w, d):
    return "forest.txt" if (w, d) == (FOREST_W, FOREST_D) else f"forest_{w:g}_{d * 1e4:.0f}.txt"


def turb_name(w, d, tags):
    return forest_name(w, d).replace("forest", "vegturb" + "3" * ("turb3" in tags) + "_floor" * ("floor" in tags))


def floor_name(w):
    return "sd_floor.txt" if w == FOREST_W else f"sd_floor_{w:g}.txt"


def build_input(dx, names):
    """input_dx<格子>/ に断面・初期水位・泥・堤防・樹林・プローブを書く"""
    ddir = os.path.join(HERE, input_dir(dx))
    os.makedirs(ddir, exist_ok=True)
    x, z, sd, eta = section(dx)
    write_row(ddir, "z.txt", z, "%.4f")
    write_row(ddir, "sd.txt", sd, "%.2f")
    write_row(ddir, "rn.txt", np.where(x < 0, RN_SEA, RN_LAND), "%.3f")
    write_row(ddir, "eta.txt", np.maximum(eta, z), "%.4f")
    write_row(ddir, "mud0.txt", np.where(x < MUD_X, MUD_B * 1e4, 0.0), "%.0f")          # kg/m² → kg/ha
    write_row(ddir, "seaside.txt", (x < LEVEE_X).astype(int), "%d")
    for name in names:
        tags = parse_case(name)[2]
        h, w, d = options(tags)
        wall = np.full(len(x), -999.0)
        wall[np.argmax(x > LEVEE_X)] = h                                                # 堤防のすぐ陸側のセル
        write_row(ddir, seawall_name(h), wall, "%.2f")
        part = np.clip(np.minimum(x + dx / 2, FOREST_X + w) - np.maximum(x - dx / 2, FOREST_X), 0, dx) / dx
        write_row(ddir, forest_name(w, d), d * part, "%.6f")                            # 林の端のセルは、重なる割合を掛ける
        if tags & {"turb", "turb3"}:
            # 林床が掘れないとき、林の端のセルの砂は林の外の分だけなので、幹の乱れを受けない
            ct = stem_ct(d * np.where((part < 1) & ("floor" in tags), 0, part) / (STEM_CD * STEM_D))
            write_row(ddir, turb_name(w, d, tags), ct / (3 if "turb3" in tags else 1), "%.6f")
        if "floor" in tags:
            write_row(ddir, floor_name(w), sd * (1 - part), "%.3f")
    with open(os.path.join(ddir, "record.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いたプローブ(セル番号 i, j)。x (m) は " + "、".join(f"{g:g}" for g in GAUGES) + "\n"
                "&list_record\n  pbxytype = 0\n")
        for k, g in enumerate(GAUGES, 1):
            f.write(f"  pbxy(:,{k}) = {int((g - X_W) // dx) + 1}, 1\n")
        f.write("/\n")
    print(f"{input_dir(dx)}: nx = {len(x)}, initial wave {eta.max():.2f} m high over x = {x[eta > 0].min() / 1e3:.1f} to "
          f"{x[eta > 0].max() / 1e3:.1f} km, erodible sand on land {sd[x > 0].sum() * dx:.0f} m3/m")
    return len(x)


def write_param(name, nx):
    """param.txt(none の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    if name == BASE:
        return
    scen, dx, tags = parse_case(name)
    h, w, d = options(tags)
    title = {"none": "堤防も海岸林もない", "levee": f"海岸堤防(天端 {h:g} m)", "forest": f"海岸林(幅 {w:g} m、C_D a = {d:g} 1/m)",
             "both": "海岸堤防と海岸林"}[scen]
    rep = {"dt": (f"{DT_PER_DX * dx:g}", None), "fn_record": (f"'{input_dir(dx)}/record.txt'", None),
           "dir_data": (f"'{input_dir(dx)}'", None), "dir_result": (f"'result_{name}'", None), "nx": (f"{nx}", None),
           "dx": (f"{dx:g}", None), "dy": (f"{dx:g}", None)}
    use = {}                                             # 雛形のコメントアウトの行のうち、有効にするもの
    if scen in ("levee", "both"):
        use["fn_seaside"] = ("'seaside.txt'", "海岸堤防: 海側のマスク")
        use["fn_seawall"] = (f"'{seawall_name(h)}'", f"同: 天端高 {h:g} m を、堤防の陸側のセルに与える")
    if scen in ("forest", "both"):
        use["fn_vegdrag1"] = (f"'{forest_name(w, d)}'",
                              f"海岸林: C_D a = {d:g} 1/m を x = {FOREST_X:g}〜{FOREST_X + w:g} m に与える")
    if tags & {"turb", "turb3"}:
        k = "turb3" in tags
        use["fn_vegturb"] = (f"'{turb_name(w, d, tags)}'",
                             f"海岸林の幹の後流の乱れ: 係数 c_t = {stem_ct(d / (STEM_CD * STEM_D)) / (3 if k else 1):.4f}")
        title += "、幹の後流の乱れあり" + ("(係数 1/3)" if k else "")
    if "floor" in tags:
        rep["fn_sd"] = (f"'{floor_name(w)}'", None)
        title += "、掘れない林床"
    if "beta" in tags:
        use["f_suspbeta"] = ("1", "沈降の係数を濃度の鉛直分布から求める(c_k = 0.2 は既定)")
        title += "、沈降の係数は濃度の鉛直分布から"
    if "def" in tags:
        rep["sed_rn"] = (None, None)
        title += "、砂の設定は既定"
    if "g03" in tags:
        rep["fluv_d50"], rep["susp_d50"] = ("0.0003", "粒径 0.3 mm"), ("0.0003", None)
        title += "、粒径 0.3 mm"
    for t, k in (("mlo", 2e-6), ("mhi", 1e-4)):
        if t in tags:
            rep["wq_wash_kf"] = (f"{k:g}", f"洗い出しの速さ (1/s)。床の泥 5 kg/m² で M = {k * MUD_B:g} kg/m²/s")
            title += f"、泥の侵食の係数 M = {k * MUD_B:g} kg/m²/s"
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/tsunami_deposit:"):         # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + f"— {name}({title}、格子 {dx:g} m)"
        if "このファイルは none" in st:                            # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        off = re.match(r"\s*!(\w+) = ", line)
        if off:                                                    # コメントアウトの行: 使うものだけ有効にする
            key = off.group(1)
            if key not in use:
                continue
            val, com = use[key]
            new = f"  {key} = {val}"
            out.append(new.ljust(max(32, len(new) + 1)) + f"! {com}")
            done.add(key)
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in rep:
            done.add(key)
            val, com = rep[key]
            if val is None:
                continue
            head, _, tail = line.partition("=")
            vc = tail.split("!", 1)
            col = line.index("!") if len(vc) > 1 else 28
            c = com if com is not None else (vc[1].strip() if len(vc) > 1 else None)
            line = f"{head}= {val}"
            line = line.ljust(max(col, len(line) + 1)) + "! " + c if c else line
        out.append(line)
    missing = (set(rep) | set(use)) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS
    grids = {}
    for name in names:
        grids.setdefault(parse_case(name)[1], []).append(name)
    for dx, ns in grids.items():
        nx = build_input(dx, ns)
        for name in ns:
            write_param(name, nx)


if __name__ == "__main__":
    main()
