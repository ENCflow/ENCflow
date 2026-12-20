#!/usr/bin/env python3
"""floodplain_forest: 高水敷に円柱の樹林を置いた野外規模の複断面水路の実験(Ji ら 2026)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_dx<格子>/)と設定(param_<ケース>.txt)
                                       を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: veg noveg)

ケース名は <樹林>[_<感度>...]。
  樹林   veg = 円柱の樹林あり(C_D = 1)、noveg = 樹林なし(計測はない。樹林の効果を見るための比較)
  感度   _cd074・_cd128 = C_D を 0.74・1.28(データの 8 つの式の見積もりの最小と最大)
         _cd5 = C_D·a を 5 倍(高水敷の流速の計測に近づくのに要る抵抗の目安)
         _a03 = 渦動粘性の係数 α を 0.3(既定 0.068)
         _nuni = 粗度を全体で一様にする(既定は主流路と高水敷で別)
         _dx10・_dx40 = 格子 10 cm・40 cm(既定 20 cm)
  param.txt は veg(格子 20 cm)の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・入力・結果の
  場所・渦動粘性の係数の行を差し替えて書く。

座標: 計算の x は実験の x(上流の境界の断面からの距離。データの x)から X_WEST を引いた値、y は測量の Y から Y_SOUTH を
引いた値。ラスタの 1 行目(計算の北の枠)が測量の Y の大きい側(左岸。下流を向いて左)。README・図の位置は実験の x と
測量の Y、計測点の横断の位置は計測の y(高水敷の縁から主流路の向きに正。データは cm、README と図は m)で書く。

入力の作り方(README の「入力の作り方」):
  地盤高   断面 A(x = 40 m)と B(x = 100 m)の測量の 8 点を、点ごとに x の 1 次式で内挿した横断形(A より上流は A の形、
           B より下流は B の形を、河床の勾配 S0 で上げ下げする)。横断方向は点の間を直線で結ぶ。実験の区間(x = 0〜150 m)の
           上流に、A の形の助走区間を APPROACH m 足す(実験の流入のしかたがわからないため、流れが整ってから x = 0 に
           入るようにする)。
  粗度     主流路(右岸の法面・河床・高水敷の縁までの法面)と高水敷(左岸の法面を含む)で別の Manning の n。データに
           河床の粗度がないので、2 つの値を、樹林のない断面 A の高水敷の流量の割合と、C1〜C4 の水位の落差に合わせた
           (README の「粗度の決め方」)。
  樹林     x = 60〜120 m(断面 B が林の上流の端から 40 m、長さ 60 m)の高水敷(縁から左岸の法尻まで)に、円柱の配列の
           C_D·a = C_D m d(m = 5.56 本/m²、d = 0.05 m)を 1 層で与える。円柱は水面から出ている(高さはデータにないので
           層の上端は 1 m にする。水面より高ければ結果は変わらない)。セルが林の範囲にかかる面積の割合で重みをつける。
  境界     上流の枠(西)の列に区間流入 Q = 1.67 m³/s(最初の RAMP 分で 0 から上げる。配分は h^(5/3))。下流の枠(東)の
           列を水位規定セルにし、水位 E_DOWN(C4 の水位の計算が計測の 99.193 m に合うように決めた)。
  計測     断面 A・B の横断のすべての濡れたセルと、C1〜C4 の主流路と高水敷の中央、主流路の中央の 2 m おきにプローブを
           置く。plot_results.py が後半 AVG 分の時間平均を計測と比べる。
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_ji")

# ---- 実験(データの表計算)
Q = 1.67                       # 流量 (m3/s。ADCP)
S0 = 0.00151                   # 河床の勾配(表の区間の値)
X_A, X_B = 40.0, 100.0         # 測量した断面の位置
X_VEG = (60.0, 120.0)          # 樹林の範囲(B は林の上流の端から 40 m、林の長さ L = 60 m)
X_END = 150.0                  # 実験の区間の下流の端
M_CYL, D_CYL = 50.0 / 9.0, 0.05   # 円柱の本数密度 (1/m2) と直径 (m)
VEG_TOP = 1.0                  # 層の上端(地面から m。円柱は水面から出ている。高さはデータにない)
WL_C4 = 99.193                 # C4 の水位(計算の下流の水位を合わせる目標)

# ---- 計算の設定
APPROACH = 40.0                # x = 0 の上流に足す助走区間の長さ (m)
X_WEST = -APPROACH
Y_SOUTH, Y_NORTH = 87.95, 99.45  # 計算の南北の枠(測量の Y。右岸と左岸の天端の外)
DX_BASE = 0.20
DT_PER_DX = 0.20               # dt = 0.2 Δx(クーラン数の最大は格子 20 cm で 0.75、10 cm で 0.81。上流の端の列)
RN_MC, RN_FP = 0.051, 0.031    # 主流路と高水敷の Manning の n(較正。README)
RN_UNI = 0.050                 # _nuni の一様な n(C1〜C4 の水位の落差に合わせた)
E_DOWN = 99.190                # 下流の枠の水位(C4 の計算が計測に合うように決めた)
E_INIT = 99.21                 # 初期の水位(一様)
RAMP = 5.0                     # 流量を 0 から上げる時間 (min)
TT = 20.0                      # 計算の終了 (min。15 分で定常になる)
AVG = 5.0                      # 時間平均をとる最後の時間 (min)
DT_RECRD = 5.0                 # プローブの記録の間隔 (s)
CD_BASE = 1.0                  # 円柱の抗力係数(データの見積もり 0.74〜1.28 の中ほど。単独の円柱の値)
BASE = "veg"
CASES = ["veg", "noveg"]
SENS = ["veg_cd074", "veg_cd128", "veg_cd5", "veg_a03", "veg_nuni", "veg_dx40", "veg_dx10"]
TAGS = ("cd074", "cd128", "cd5", "a03", "nuni", "dx10", "dx40")


def parse_case(name):
    """ケース名から (樹林の有無, 格子, 感度の印の集合) を返す"""
    m = re.fullmatch(r"(veg|noveg)((?:_(?:%s))*)" % "|".join(TAGS), name)
    if not m:
        sys.exit(f"make_init.py: unknown case {name}")
    tags = set(re.findall(r"_(%s)" % "|".join(TAGS), m.group(2)))
    if m.group(1) == "noveg" and tags & {"cd074", "cd128", "cd5"}:
        sys.exit(f"make_init.py: case {name} has no vegetation to scale")
    if len(tags & {"cd074", "cd128", "cd5"}) > 1:
        sys.exit(f"make_init.py: case {name} has two drag coefficients")
    dx = 0.10 if "dx10" in tags else 0.40 if "dx40" in tags else DX_BASE
    return m.group(1) == "veg", dx, tags


def drag_factor(tags):
    """C_D·a の C_D(_cd5 は C_D = 1 の 5 倍)"""
    return 0.74 if "cd074" in tags else 1.28 if "cd128" in tags else 5.0 if "cd5" in tags else CD_BASE


def case_title(name):
    """設定ファイルの見出しに書くケースの説明"""
    veg, dx, tags = parse_case(name)
    t = "円柱の樹林あり" if veg else "樹林なし"
    t += "".join(s for k, s in (("cd074", "、C_D = 0.74"), ("cd128", "、C_D = 1.28"), ("cd5", "、C_D·a を 5 倍"),
                                ("a03", "、渦動粘性の係数 0.3"), ("nuni", "、粗度を一様")) if k in tags)
    return t + f"、格子 {dx * 100:g} cm"


def grid_tag(dx):
    return f"dx{dx * 100:g}".replace(".", "p")


def read_csv(path):
    """data_ji/ の CSV(# の行を飛ばし、1 行目が列名)を列名 → 値の並びの辞書で返す(数値でない列は文字列)"""
    with open(path, encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
    cols = lines[0].split(",")
    rows = [ln.split(",") for ln in lines[1:] if ln]
    out = {}
    for k, c in enumerate(cols):
        vals = [r[k] for r in rows]
        try:
            out[c] = np.array([float(v) if v != "" else np.nan for v in vals])
        except ValueError:
            out[c] = vals
    return out


def survey():
    """断面 A・B の測量の 8 点 (Y, Z) の配列の組(左岸から右岸)"""
    s = read_csv(os.path.join(DATA, "sections.csv"))
    pts = {}
    for name in ("A", "B"):
        idx = [k for k, sec in enumerate(s["section"]) if sec == name]
        pts[name] = (s["Y_m"][idx], s["Z_m"][idx])
    return pts


def profile_points(x, pts):
    """位置 x の横断形の 8 点 (Y, Z)。A・B の間は点ごとに x の 1 次式で内挿し、外は端の断面を河床の勾配で上げ下げする"""
    (ya, za), (yb, zb) = pts["A"], pts["B"]
    if x <= X_A:
        return ya, za + S0 * (X_A - x)
    if x >= X_B:
        return yb, zb - S0 * (x - X_B)
    w = (x - X_A) / (X_B - X_A)
    return (1 - w) * ya + w * yb, (1 - w) * za + w * zb


def geometry(dx):
    """格子の大きさと、セル中心の実験の x と測量の Y(配列は行 0 が南)"""
    nx = int(round((X_END - X_WEST) / dx))
    ny = int(round((Y_NORTH - Y_SOUTH) / dx))
    xc = X_WEST + (np.arange(nx) + 0.5) * dx
    yc = Y_SOUTH + (np.arange(ny) + 0.5) * dx
    return nx, ny, xc, yc


def build_grid(dx):
    """input_dx<格子>/ に地盤高・粗度・樹林の範囲の割合・境界のセル・プローブを書き、(入力のフォルダ, 情報の辞書) を返す"""
    ddir = os.path.join(HERE, "input_" + grid_tag(dx))
    os.makedirs(ddir, exist_ok=True)
    nx, ny, xc, yc = geometry(dx)
    pts = survey()
    z = np.empty((ny, nx))
    fp = np.zeros((ny, nx), dtype=bool)          # 高水敷(左岸の法面を含む)
    vfrac = np.zeros((ny, nx))                   # 樹林の範囲にかかる面積の割合
    edge = np.empty(nx)
    toe = np.empty(nx)
    for i, x in enumerate(xc):
        yp, zp = profile_points(x, pts)
        z[:, i] = np.interp(yc, yp[::-1], zp[::-1])  # 測量の点は左岸(Y が大)から右岸の順
        edge[i], toe[i] = yp[3], yp[1]             # 高水敷の縁(点 4)と左岸の法尻(点 2)
        fp[:, i] = yc > edge[i]
        fy = np.clip(np.minimum(yc + dx / 2, toe[i]) - np.maximum(yc - dx / 2, edge[i]), 0.0, None) / dx
        fx = max(0.0, min(x + dx / 2, X_VEG[1]) - max(x - dx / 2, X_VEG[0])) / dx
        vfrac[:, i] = fx * fy
    np.savetxt(os.path.join(ddir, "z.txt"), z[::-1], fmt="%.4f")            # ファイルは 1 行目が北
    for tag, (a, b) in (("", (RN_MC, RN_FP)), ("_nuni", (RN_UNI, RN_UNI))):
        np.savetxt(os.path.join(ddir, f"rn{tag}.txt"), np.where(fp, b, a)[::-1], fmt="%.4f")
    # 上流の枠の列(i = 1)の濡れるセルに区間流入、下流の枠の列(i = nx)の濡れるセルに水位規定
    inflow = [j for j in range(ny) if z[j, 0] < E_INIT - 0.05]
    stage = [j for j in range(ny) if z[j, -1] < E_DOWN - 0.02]
    with open(os.path.join(ddir, "inflow_cells.txt"), "w") as f:
        for j in inflow:
            f.write(f"1 {ny - j}\n")                 # 行の番号は北から
    with open(os.path.join(ddir, "stage_cells.txt"), "w") as f:
        for j in stage:
            f.write(f"{nx} {ny - j}\n")
    # プローブ: 断面 A・B の横断の濡れるセル、C1〜C4 の主流路と高水敷の中央、主流路の中央の 2 m おき
    probes = []
    hyd = read_csv(os.path.join(DATA, "hydraulics.csv"))
    for name, x in (("A", X_A), ("B", X_B)):
        i = int(math.floor((x - X_WEST) / dx))
        for j in range(ny):
            if z[j, i] < E_INIT - 0.005:
                probes.append((f"{name}", i, j))
    for name, x in zip(hyd["section"], hyd["x_m"]):
        if name in ("A", "B"):
            continue
        i = int(math.floor((x - X_WEST) / dx))
        yp, _ = profile_points(x, pts)
        for part, ymid in (("mc", 0.5 * (yp[4] + yp[6])), ("fp", 0.5 * (yp[1] + yp[3]))):
            probes.append((f"{name}_{part}", i, int(math.floor((ymid - Y_SOUTH) / dx))))
    for x in np.arange(0.0, X_END + 1e-9, 2.0):
        i = min(int(math.floor((x - X_WEST) / dx)), nx - 1)
        yp, _ = profile_points(x, pts)
        probes.append(("axis", i, int(math.floor((0.5 * (yp[4] + yp[6]) - Y_SOUTH) / dx))))
    if len(probes) > 1000:
        sys.exit(f"make_init.py: {len(probes)} probes, more than 1000")
    with open(os.path.join(ddir, "record.txt"), "w") as f:
        f.write("! make_init.py が書いたプローブ(セル番号。行は北から)と測線。位置は probes.csv\n&list_record\n")
        for n, (_, i, j) in enumerate(probes, 1):
            f.write(f"  pbxy(:,{n}) = {i + 1}, {ny - j}\n")
        for n, x in enumerate((X_A, X_B), 1):            # 断面 A・B の全幅の測線(右岸から左岸へ)
            i = int(math.floor((x - X_WEST) / dx))
            f.write(f"  flxy(:,{n}) = {i + 1}, {ny}, {i + 1}, 1\n")
        f.write("/\n")
    with open(os.path.join(ddir, "probes.csv"), "w") as f:
        f.write(f"# dx={dx:g} nx={nx} ny={ny} x_west={X_WEST:g} y_south={Y_SOUTH:g}\n")
        f.write("# name = 断面 A・B の横断(A・B)、C1〜C4 の主流路と高水敷の中央(<断面>_mc・_fp)、主流路の中央の 2 m おき"
                "(axis)。x = 実験の x、Y = 測量の Y、zb = 地盤高 (m)、y_cm = 計測の横断の位置(高水敷の縁から主流路の向きに正)\n")
        f.write("no,name,x,Y,zb,y_cm\n")
        for n, (name, i, j) in enumerate(probes, 1):
            x, y = xc[i], yc[j]
            f.write(f"{n},{name},{x:.3f},{y:.3f},{z[j, i]:.4f},{(edge[i] - y) * 100:.1f}\n")
    vegarea = (vfrac * dx * dx).sum()
    print(f"{os.path.relpath(ddir, HERE)}: nx = {nx}, ny = {ny}, inflow cells = {len(inflow)}, stage cells = "
          f"{len(stage)}, probes = {len(probes)}, vegetated area = {vegarea:.1f} m2 "
          f"({vegarea * M_CYL:.0f} cylinders at {M_CYL:.3f} per m2)")
    return ddir, {"nx": nx, "ny": ny, "vfrac": vfrac}


def write_veg(ddir, info, tags):
    """樹林の C_D·a (1/m) と層の上端のラスタを書き、ファイルの名前の接尾辞を返す"""
    cd = drag_factor(tags)
    suffix = "veg" + "".join(f"_{k}" for k in ("cd074", "cd128", "cd5") if k in tags)
    cda = cd * M_CYL * D_CYL
    np.savetxt(os.path.join(ddir, f"vd1_{suffix}.txt"), (cda * info["vfrac"])[::-1], fmt="%.5f")
    np.savetxt(os.path.join(ddir, "vt1.txt"), np.full(info["vfrac"].shape, VEG_TOP)[::-1], fmt="%.2f")
    print(f"  vegetation {suffix}: C_D = {cd:g}, C_D a = {cda:.4f} 1/m")
    return suffix


def write_geoinfo(ddir, dx, info, suffix, tags):
    """geoinfo_<接尾辞>.txt を書いて名前を返す"""
    nt = "_nuni" if "nuni" in tags else ""

    def kv(text, com):                          # 注釈の桁をそろえる
        return f"  {text}".ljust(31) + "! " + com + "\n"

    name = f"geoinfo_{suffix or 'noveg'}{nt}.txt"
    rn = (f"Manning の n(一様に {RN_UNI})" if nt else
          f"Manning の n(主流路 {RN_MC}、高水敷 {RN_FP}。較正)")
    with open(os.path.join(ddir, name), "w") as f:
        f.write(f"! make_init.py が書いた格子(格子 {dx * 100:g} cm)\n&list_geoinfo\n  nx = {info['nx']}\n"
                f"  ny = {info['ny']}\n  dx = {dx:g}\n  dy = {dx:g}\n  f_ztype = 1\n"
                + kv("fn_z = 'z.txt'", "地盤高(標高 m。断面 A・B の測量から)")
                + "  f_rntype = 1\n" + kv(f"fn_rn = 'rn{nt}.txt'", rn))
        if suffix:
            f.write(kv(f"fn_vegdrag1 = 'vd1_{suffix}.txt'", "円柱の配列の C_D·a (1/m)"))
            f.write(kv("fn_vegtop1 = 'vt1.txt'", f"層の上端 (m。一様に {VEG_TOP:g}。水面より高い)"))
        f.write("/\n")
    return name


def write_boundary(ddir):
    """流入と下流の水位の設定を書いて名前を返す"""
    name = "boundary.txt"
    with open(os.path.join(ddir, name), "w") as f:
        f.write("! make_init.py が書いた境界\n"
                "&list_bound_inflow\n  fn_inflow_cell(1) = 'inflow_cells.txt'   ! 上流の枠(西)の列の濡れるセル\n"
                f"  inflow_val(:,1,1) = 0, 0\n  inflow_val(:,2,1) = {RAMP:g}, {Q}        ! (分, m3/s)。最初の "
                f"{RAMP:g} 分で上げて一定\n"
                "  inflow_dist(1) = 2                       ! h^(5/3) の重みで配分\n/\n"
                "&list_bound_stage\n  fn_stage_cell(1) = 'stage_cells.txt'     ! 下流の枠(東)の列の濡れるセル\n"
                f"  stage_eta(1) = {E_DOWN}                    ! 下流の水位 (m)\n/\n")
    return name


def write_param(name, ddir, dx, geo, bfile, tags):
    """param.txt(veg の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く。

    差し替えは キー → (値, 注釈)。注釈が None なら雛形の注釈を残す。"""
    if name == BASE:
        return
    rel = os.path.relpath(ddir, HERE)
    rep = {"dt": (f"{DT_PER_DX * dx:g}", None), "dir_data": (f"'{rel}'", None),
           "fn_geoinfo": (f"'{rel}/{geo}'", None), "fn_boundary": (f"'{rel}/{bfile}'", None),
           "fn_record": (f"'{rel}/record.txt'", None), "dir_result": (f"'result_{name}'", None),
           "p_diffusion_alpha": ("0.3" if "a03" in tags else "0.068", None)}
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
        if st.startswith("! examples/floodplain_forest:"):     # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは veg" in st:                         # 雛形の説明の行は書かない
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
            key = (dx, tuple(sorted(tags & {"cd074", "cd128", "cd5"})))
            if key not in vegs:
                vegs[key] = write_veg(ddir, info, tags)
            suffix = vegs[key]
        geo = write_geoinfo(ddir, dx, info, suffix, tags)
        write_param(name, ddir, dx, geo, "boundary.txt", tags)


if __name__ == "__main__":
    main()
