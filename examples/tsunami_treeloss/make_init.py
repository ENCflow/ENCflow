#!/usr/bin/env python3
"""tsunami_treeloss: 津波で海岸林の林床が掘れ、木が倒れて流される平面の計算の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_dx<格子>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: loss_h80 stand none)

ケース名は <林の扱い>[_<設定>]...。
  loss     木が失われる(侵食と倒伏。fn_vegloss)。param.txt はこのケース
  stand    木は失われず、抵抗も幹の後流の乱れも最後まで変わらない
  none     林がない
設定
  _h80〜_h120   海側の端の放射条件の基準水位 8.0〜12.0 m(省略時 10.5 m)。入ってくる波の高さを決める
  _floor        林床が下草・根に守られて掘れない(林の中の砂の厚さ 0)
  _nt・_t3      幹の後流の乱れが砂を動かす分を入れない(fn_vegturb なし)・係数を 3 分の 1 にする
  _m10          根の強さを下限の式で決める(9.8 kN·m。省略時は平均の式で 30.6 kN·m)
  _d05・_d15    根の深さの平均 0.5 m・1.5 m(省略時 1 m)
  _b0・_b10     失われた木がその場に残す抵抗の割合 0・1(省略時 0.2。1 は倒れても流れが変わらない仮の計算)
  _flat         林床に起伏がない
  _scat         林床に起伏がなく、根の強さがセルごとにばらつく(対数正規分布、変動係数 0.3)
  _s2〜_s5      林床の起伏(と根の深さ)の乱数を変える(省略時 1 番)
  _dx10・_dx25  格子 10 m・2.5 m(省略時 5 m)
  _t10          10 分で止める(省略時 20 分)。帯の形を見比べるケース用

地形(標高は静水面が 0、x は汀線が 0 で陸向きが正。海岸に沿う幅は 300 m):
  勾配 1/200 の海底、砂浜(x = 0〜60 m で 0 → 3 m)、浜堤(3 m)、低地(x = 300 m の 1.5 m から勾配 1/2000 で上がる)。
  tsunami_deposit の断面の、海岸のまわりと同じ形。林(x = 150〜450 m)の床にだけ、小さな起伏を加える。
  根の深さは地下水面で決まり、地下水面は小さな起伏に沿わないとして、起伏の高い所で深く、低い所で浅くする
津波: 海側の端(x = −600 m)から、長い波を入れ続ける。端は長波の放射条件(f_bc_w = 2)で、水位が基準水位
  bc_eta_w より低い間は差に比例した流れが入り、岸や林で反射した波は外へ出る
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 地形
X_W, X_E, WIDTH = -600.0, 900.0, 300.0
SEC_X = [X_W, 0.0, 60.0, 120.0, 180.0, 300.0, X_E]
SEC_Z = [X_W / 200.0, 0.0, 3.0, 3.0, 2.0, 1.5, 1.5 + (X_E - 300.0) / 2000.0]
RN_SEA, RN_LAND = 0.025, 0.030
SAND_X, SAND_SEA, SAND_LAND = 480.0, 5.0, 3.0            # 砂があるのは x < 480 m。砂の厚さ (m) 海・陸
UND_Z, UND_L, UND_DX = 0.15, 30.0, 2.5                   # 林床の起伏: 標準偏差 (m)、残す波長の下限の目安 (m)、作る格子 (m)

ETA_REF = 10.5                                           # 海側の端の放射条件の基準水位 (m)

# ---- 海岸林
FOREST_X, FOREST_W = 150.0, 300.0                        # 海側の端 (m)、幅 (m)
STEM_N, STEM_D, STEM_CD = 0.1, 0.2, 1.25                 # 本数密度 (1/m²)、幹の直径 (m)、抵抗係数
STEM_L, STEM_F = 12.0, 0.5                               # 樹高 (m) と幹の形状係数。材積だけに使う
ALPHA, ALPHA_LOW = 76.4, 24.5                            # 根返りのモーメント M_c = α d² の α(N·m/cm²)。平均と下限
D_ROOT, D_MIN = 1.0, 0.2                                 # 根の深さ (m): 平均と最小
SCAT = 0.3                                               # _scat の根の強さの変動係数

# ---- 計算の設定
DX_BASE, DT_PER_DX = 5.0, 0.03
T_END, T_SHORT = 1200, 600                               # 計算の長さ (s)。_t10 は短いほう
BASE = "loss"
KIND = ["loss", "stand", "none"]
CASES = ["loss", "loss_floor", "stand", "none"]
LEVELS = ["loss_h80", "loss_h90", "loss_h100", "loss_h110", "loss_h120", "loss_floor_h110", "loss_floor_h115", "loss_floor_h120"]
ROOTS = ["loss_nt", "loss_t3", "loss_d05", "loss_d15", "loss_m10_h80", "loss_m10_h90", "loss_b10", "loss_s2", "loss_s3",
         "loss_dx10", "loss_dx25"]
STRIPS = ["loss_floor_h110_" + a + "_t10" for a in ("s2", "s3", "s4", "s5", "flat", "scat", "b0", "b10", "dx10", "dx25")]
SENS = LEVELS + ROOTS + STRIPS
TAGS = re.compile(r"h\d+|floor|nt|t3|m10|d05|d15|b0|b10|flat|scat|s[2-9]|dx10|dx25|t10")


def parse_case(name):
    """ケース名から (林の扱い, 格子, 設定の印の集合) を返す"""
    k, *t = name.split("_")
    if k not in KIND or not all(TAGS.fullmatch(a) for a in t):
        sys.exit(f"make_init.py: unknown case {name}")
    return k, {"dx10": 10.0, "dx25": 2.5}.get(next((a for a in t if a[:2] == "dx"), ""), DX_BASE), set(t)


def eta_ref(tags):
    return next((int(t[1:]) / 10 for t in tags if t[0] == "h"), ETA_REF)


def seed(tags):
    return next((int(t[1]) for t in tags if re.fullmatch(r"s\d", t)), 1)


def root_strength(low):
    """木 1 本が根返りするモーメント (N·m)。引き倒し試験の式 M_c = α d²(d は cm)"""
    return (ALPHA_LOW if low else ALPHA) * (100 * STEM_D) ** 2


def stem_ct():
    """幹の後流の乱れが砂に足すせん断の係数 c_t(ユーザーガイドの土砂輸送の解説 §3 の式)"""
    phi = np.pi / 4 * STEM_N * STEM_D ** 2                # 幹が占める体積の割合
    return 0.19 * 1.2 * (STEM_CD * phi / ((1 - phi) * np.pi / 2)) ** (2 / 3)


def input_dir(dx):
    return f"input_dx{dx:g}"


def undulation(dx, k):
    """林床の起伏 (m)。乱数を 2.5 m の格子で作って短い波を落とし、格子 dx に平均する(格子を変えても同じ起伏になる)"""
    n = [int(round(a / UND_DX)) for a in (WIDTH, X_E - X_W)]
    a = np.random.default_rng(k).standard_normal(n)
    a = np.concatenate([a, a[::-1]], axis=0)              # 端で折り返して、つなぎ目の段差をなくす
    a = np.concatenate([a, a[:, ::-1]], axis=1)
    ky, kx = np.fft.fftfreq(a.shape[0], UND_DX)[:, None], np.fft.fftfreq(a.shape[1], UND_DX)[None, :]
    b = np.fft.ifft2(np.fft.fft2(a) * np.exp(-0.5 * (np.pi * UND_L / 2) ** 2 * (kx ** 2 + ky ** 2))).real[:n[0], :n[1]]
    b = UND_Z * (b - b.mean()) / b.std()
    m = int(round(dx / UND_DX))
    return b.reshape(n[0] // m, m, n[1] // m, m).mean(axis=(1, 3))


def terrain(dx, tags=()):
    """(セル中心の x, y, 地盤高, 砂の厚さ, 林のセル)"""
    x = X_W + (np.arange(int(round((X_E - X_W) / dx))) + 0.5) * dx
    y = (np.arange(int(round(WIDTH / dx))) + 0.5) * dx
    z = np.tile(np.interp(x, SEC_X, SEC_Z), (len(y), 1))
    forest = np.tile((x > FOREST_X) & (x < FOREST_X + FOREST_W), (len(y), 1))
    if not {"flat", "scat"} & set(tags):
        ramp = np.clip(np.minimum(x - FOREST_X + 20, FOREST_X + FOREST_W + 20 - x) / 20, 0, 1)      # 林の外 20 m で 0 にする
        z = z + undulation(dx, seed(tags)) * ramp
    sd = np.where(x < 0, SAND_SEA, np.where(x < SAND_X, SAND_LAND, 0.0)) * np.ones_like(z)
    if "floor" in tags:
        sd = np.where(forest, 0.0, sd)
    return x, y, z, sd, forest


def root_mean(tags):
    return 0.5 if "d05" in tags else 1.5 if "d15" in tags else D_ROOT


def ground_name(tags, var="z"):
    """起伏ごとの分布のファイル名(var = z は地盤高、droot は根の深さ)"""
    s = "_flat" if {"flat", "scat"} & tags else "" if seed(tags) == 1 else f"_s{seed(tags)}"
    return f"{var}{s}" + (f"_{root_mean(tags):g}m" if var == "droot" and root_mean(tags) != D_ROOT else "") + ".txt"


def build_input(dx, names):
    """input_dx<格子>/ に地形・砂・粗度・林を書く"""
    ddir = os.path.join(HERE, input_dir(dx))
    os.makedirs(ddir, exist_ok=True)

    def write(name, a, fmt):
        np.savetxt(os.path.join(ddir, name), a, fmt=fmt)

    x, y, z, sd, forest = terrain(dx)
    write("sd.txt", sd, "%.0f")
    write("rn.txt", np.where(x < 0, RN_SEA, RN_LAND) * np.ones_like(z), "%.3f")
    write("forest.txt", np.where(forest, STEM_N * STEM_D * STEM_CD, 0.0), "%.3f")
    write("vegturb.txt", np.where(forest, stem_ct(), 0.0), "%.5f")
    level = terrain(dx, {"flat"})[2]
    write("wood.txt", np.where(forest, STEM_N * np.pi / 4 * STEM_D ** 2 * STEM_L * STEM_F, 0.0), "%.4f")
    for name in names:
        tags = parse_case(name)[2]
        zc = terrain(dx, tags)[2]
        write(ground_name(tags), zc, "%.3f")
        write(ground_name(tags, "droot"), np.where(forest, np.maximum(root_mean(tags) + zc - level, D_MIN), 0.0), "%.3f")
        if "floor" in tags:
            write("sd_floor.txt", terrain(dx, tags)[3], "%.0f")
        if "t3" in tags:
            write("vegturb_t3.txt", np.where(forest, stem_ct() / 3, 0.0), "%.5f")
        if "scat" in tags:
            s = np.sqrt(np.log(1 + SCAT ** 2))
            r = np.random.default_rng(1).standard_normal(z.shape)
            write("mcrit_scat.txt", root_strength("m10" in tags) * np.exp(s * r - 0.5 * s * s), "%.0f")
    print(f"{input_dir(dx)}: {len(x)} x {len(y)} cells, forest {forest.sum() * dx * dx:.0f} m2, "
          f"forest floor {z[forest].min():.2f} to {z[forest].max():.2f} m")
    return len(x), len(y)


def write_param(name, nx, ny):
    """param.txt(loss の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    if name == BASE:
        return
    kind, dx, tags = parse_case(name)
    title = {"loss": "木が失われる", "stand": "木は失われない", "none": "林がない"}[kind] + f"、沖の基準水位 {eta_ref(tags):g} m"
    rep = {"dt": (f"{DT_PER_DX * dx:g}", None), "tt": (f"{T_SHORT if 't10' in tags else T_END}", None), "nx": (f"{nx}", None), "ny": (f"{ny}", None), "dx": (f"{dx:g}", None),
           "dy": (f"{dx:g}", None), "dir_data": (f"'{input_dir(dx)}'", None), "dir_result": (f"'result_{name}'", None),
           "fn_z": (f"'{ground_name(tags)}'", None), "bc_eta_w": (f"{eta_ref(tags):g}", None)}
    drop = set()                                                    # 使わない行と namelist 群
    if kind != "loss":
        drop |= {"fn_vegloss", "f_out_vgs", "fn_driftwood", "f_out_hd", "&list_vegloss", "&list_driftwood"}
    else:
        rep["fn_vl_droot"] = (f"'{ground_name(tags, 'droot')}'", None if root_mean(tags) == D_ROOT
                              else f"根の深さ (m)。平均 {root_mean(tags):g} m で、林床の低い所ほど浅い")
    if kind == "none":
        drop |= {"fn_vegdrag1", "fn_vegturb"}
    if "floor" in tags:
        rep["fn_sd"] = ("'sd_floor.txt'", "砂の厚さ: 林の中は 0(下草と根に守られて掘れない)")
        title += "、掘れない林床"
    if "nt" in tags:
        drop.add("fn_vegturb")
        title += "、幹の後流の乱れなし"
    if "t3" in tags:
        rep["fn_vegturb"] = ("'vegturb_t3.txt'", "幹の後流の乱れが砂に足すせん断の係数。基準の 3 分の 1")
        title += "、幹の後流の乱れの係数 1/3"
    if "m10" in tags:
        rep["vl_mcrit"] = (f"{root_strength(True):.0f}", "木 1 本が倒れるモーメント (N·m)。引き倒し試験の下限の式 24.5 d²")
        title += "、根の強さは下限"
    if root_mean(tags) != D_ROOT:
        title += f"、根の深さの平均 {root_mean(tags):g} m"
    for t, v in (("b0", 0.0), ("b10", 1.0)):
        if t in tags:
            rep["vl_resid"] = (f"{v:g}", None)
            title += f"、残る抵抗 {v:g}"
    if "scat" in tags:
        rep["vl_mcrit"] = ("'mcrit_scat.txt'", f"木 1 本が倒れるモーメント (N·m) の分布。セルごとの対数正規分布(変動係数 {SCAT:g})",
                           "fn_vl_mcrit")
        title += "、根の強さがばらつく"
    title += "、平らな林床" if "flat" in tags else "" if seed(tags) == 1 else f"、起伏の乱数 {seed(tags)} 番"
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note, skip = set(), False, False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/tsunami_treeloss:"):          # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + f"— {name}({title}、格子 {dx:g} m)"
        if "このファイルは loss" in st:                             # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        if st in drop:                                               # 使わない namelist 群を丸ごと落とす
            skip = True
            done.add(st)
        if skip:
            skip = st != "/"
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in drop:
            done.add(key)
            continue
        if key in rep:
            done.add(key)
            val, com, *new = rep[key]                               # new: 行のパラメータ名を差し替えるとき
            head, _, tail = line.partition("=")
            head = head.replace(key, new[0]) if new else head
            vc = tail.split("!", 1)
            col = line.index("!") if len(vc) > 1 else 28
            c = com if com is not None else (vc[1].strip() if len(vc) > 1 else None)
            line = f"{head}= {val}"
            line = line.ljust(max(col, len(line) + 1)) + "! " + c if c else line
        out.append(line)
    missing = (set(rep) | drop) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write(re.sub(r"\n{3,}", "\n\n", "\n".join(out)).rstrip() + "\n")


def check_param():
    """param.txt に手で書いた値が、上の定数と同じかを確かめる(片方だけを変えると、抵抗と根の強さが別の木の値になる)"""
    p = open(os.path.join(HERE, "param.txt"), encoding="utf-8").read()
    for key, v in (("dx", DX_BASE), ("dt", DT_PER_DX * DX_BASE), ("tt", T_END), ("bc_eta_w", ETA_REF), ("vl_mcrit", root_strength(False)),
                   ("vl_ntree", STEM_N)):
        a = float(re.search(rf"\n  {key} = (\S+)", p).group(1))
        if abs(a - v) > 1e-6 * abs(v):
            sys.exit(f"make_init.py: param.txt has {key} = {a:g}, but make_init.py gives {v:g}; set both to the same value")


def main():
    check_param()
    names = sys.argv[1:] or CASES + SENS
    grids = {}
    for name in names:
        grids.setdefault(parse_case(name)[1], []).append(name)
    for dx, ns in grids.items():
        n = build_input(dx, ns)
        for name in ns:
            write_param(name, *n)


if __name__ == "__main__":
    main()
