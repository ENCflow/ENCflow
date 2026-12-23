#!/usr/bin/env python3
"""street_washoff: 実物大の街路に敷いた土砂の洗い出しの実験(Naves ら 2020)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_dx<格子>/)と設定(param_<ケース>.txt)
                                       を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: tr_50 d1_50)

ケース名は <計算>_<雨>[_<感度>]。雨は 30・50・80(mm/h。公称)。
  tr         流れだけ: 雨に濃度 1000 mg/L の標識を付ける(負荷 1 g/s が流量 1 L/s にあたる。土砂は入れない)
  d1〜d5     土砂 5 種の洗い出し。雨滴型の係数 1 つ(KR。50 mm/h の試験の残留量から決めた値を、3 つの雨に使う)
  fast       2 成分の「速い成分」: 雨滴型の係数 KR_FAST(「遅い成分」は d4 の計算と同じ。plot_results.py が重ねる)
  d5two      土砂 D5 を 2 成分(割合 FRAC_D5、係数 KR_FAST と KR["d4"])に分けて、1 回で計算する(wq_pool_frac)
  shear      土砂 D1 の洗い出しを、せん断型(KF・TAUC)で計算する
  settle     土砂 D1 の巻き上げ(KR_SETTLE)と、沈んで路面に戻る沈降(VS_SETTLE)の釣り合いで計算する
  感度       _dx5 = 格子 5 cm(既定 10 cm)、_n12・_n20 = Manning の n を 0.012・0.020(既定 0.015)、
             _il0・_il15 = 初期損失を 0・1.5 mm(既定 0.5 mm)、_k250・_k1000 = 速い成分の係数を 250・1000 /m
             (fast だけ。既定 KR_FAST)
  param.txt は d1_50 の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・入力・結果・雨・初期損失・
  水質の行を差し替えて書く。洗い出しの式は初めの土砂の量に比例するので、どの計算も同じ量(99.44 g)を敷き、
  成分の割合や土砂の混合は plot_results.py が計算の後で掛けて足す。

座標: 実験の座標(x = 縁石から車道の向き、y = 上流の端から排水溝の向き。単位 m)を、そのまま計算の東と北にとる(ラスタの
1 行目が y の大きい側)。領域は歩道の x = −1.2 m から車道の x = 4.5 m、y = 0〜5.8 m。

入力の作り方(README の「入力の作り方」):
  地盤高   写真測量の標高(5 mm 間隔の点)の、格子の中の中央値(data_naves2020/elevation_dx*.csv)
  桝       縁石に接する 0.3 m 角の 2 つ(桝 1 は y = 1.4〜1.7 m、桝 2 は y = 5.0〜5.3 m)。桝のセルは、地盤高を周りの
           いちばん低いセルに合わせ、常に空の水位規定セル(stage_eta = −999)にして、入った水と土砂を取り除く
  排水溝   下流の端(y = 5.8 m)の辺を自由流出(f_bc_n = 1)にする。ほかの辺は壁
  雨       雨量計 144 個の値の双 1 次の補間を、格子の中で平均する。雨量計の範囲の外(歩道の奥の x < −0.788 m と
           上流の端の y < 0.239 m。著者の雨の分布の範囲の外)は 0
  土砂     縁石からの距離で 4 段(論文の図 4a)に、y = 0.30〜5.80 m(桝の前を除く)へ敷く。格子が段にかかる面積の割合で
           重みをつけ、合計を実験の 99.44 g にそろえる
  計測     水深の計測点 S7〜S12 のプローブと、桝を囲む測線(4 辺。桝へ入る向きが正)
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_naves2020")

# ---- 実験(Naves ら 2020 の論文と、データの説明書)
X_WEST, X_EAST, Y_SOUTH, Y_NORTH = -1.2, 4.5, 0.0, 5.8
RAINS = (30, 50, 80)                       # 雨の強さの公称 (mm/h)
T_RAIN = 300.0                             # 雨の長さ (s)
POTS = ((0.0, 0.3, 1.4, 1.7), (0.0, 0.3, 5.0, 5.3))      # 桝 1・桝 2 の範囲 (x0, x1, y0, y1)
MASS0 = 99.44                              # 敷いた土砂 (g)
BANDS = ((0.0, 0.15, 104.0), (0.15, 0.30, 13.3), (0.30, 1.0, 2.6), (1.0, 2.0, 0.6))   # 縁石からの距離 (m) と g/m2
Y_BED = (0.30, 5.80)                       # 土砂を敷いた y の範囲
AREAS = ((0.0, 0.3, 0.30, 1.40), (0.0, 0.3, 1.70, 2.80), (0.0, 0.3, 2.80, 3.80), (0.0, 0.3, 3.80, 5.00),
         (0.0, 0.3, 5.30, 5.80), (0.3, 2.0, 0.30, 2.55), (0.3, 2.0, 2.55, 5.80))      # 残った土砂を集めた 7 区画
SENSORS = {"S7": (0.100, 1.048), "S8": (0.100, 2.798), "S9": (0.100, 4.535), "S10": (1.000, 1.551),
           "S11": (1.000, 3.022), "S12": (1.000, 4.533)}
RAIN_X0, RAIN_Y0 = -0.788, 0.239           # 著者の雨の分布の範囲(この外は 0)

# ---- 計算の設定
DX_BASE = 0.10
RN = 0.015                                 # Manning の n(ENCflow の既定値)
LOSS = 0.5                                 # 初期損失 (mm)
TRACER = 1000.0                            # 標識の濃度 (mg/L)
KR = {"d1": 200, "d2": 135, "d3": 120, "d4": 60, "d5": 88}     # 雨滴型の係数 (1/m)
KR_FAST = 500                              # 速い成分の係数 (1/m。D1 の濃度の下がり方から選んだ。遅い成分は d4 の 60)
FRAC_D5 = (0.12, 0.88)                     # D5 の速い成分・遅い成分の割合(50 mm/h の試験の残留量から決めた)
KF, TAUC = 0.003, 0.1                      # せん断型の係数 (1/s) と限界せん断応力 (N/m2)
KR_SETTLE, VS_SETTLE = 10000, 64.0         # 沈降つきの計算の巻き上げの係数 (1/m) と沈降速度 (m/day = 0.74 mm/s)
SENS_TAG = {"dx5": ("dx", 0.05), "n12": ("rn", 0.012), "n20": ("rn", 0.020), "il0": ("loss", 0.0),
            "il15": ("loss", 1.5), "k250": ("kfast", 250), "k1000": ("kfast", 1000)}
SENS_KIND = {"dx5": ("tr", "d1", "d4", "fast"), "k250": ("fast",), "k1000": ("fast",)}     # 感度ごとの計算(既定は tr と d1)
SERIES = ("tr", "d1", "d2", "d3", "d4", "d5", "fast", "d5two", "shear")
BASE = "d1_50"
CASES = [f"{s}_{r}" for r in RAINS for s in SERIES]
SENS = ["settle_50"] + [f"{s}_50_{t}" for t in SENS_TAG for s in SENS_KIND.get(t, ("tr", "d1"))]


def parse_case(name):
    """ケース名から (計算の種類, 雨, 設定の辞書) を返す"""
    m = re.fullmatch(r"(tr|d[1-5]|d5two|fast|shear|settle)_(30|50|80)(?:_(%s))?" % "|".join(SENS_TAG), name)
    if not m or (m.group(3) in ("k250", "k1000") and m.group(1) != "fast"):
        sys.exit(f"make_init.py: unknown case {name}")
    opt = {"dx": DX_BASE, "rn": RN, "loss": LOSS, "kfast": KR_FAST}
    if m.group(3):
        k, v = SENS_TAG[m.group(3)]
        opt[k] = v
    return m.group(1), int(m.group(2)), opt


def grid_tag(dx):
    return f"dx{dx * 100:g}"


def read_table(name):
    """data_naves2020/ の CSV(# の行を飛ばし、1 行目が列名)を列名 → 値の並びの辞書で返す(数値でない列は文字列)"""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
    rows = [ln.split(",") for ln in lines[1:] if ln]
    out = {}
    for k, c in enumerate(lines[0].split(",")):
        vals = [r[k] for r in rows]
        try:
            out[c] = np.array([float(v) if v else np.nan for v in vals])
        except ValueError:
            out[c] = np.array(vals)
    return out


def geometry(dx):
    """格子の大きさと、セル中心の x・y(配列は行 0 が南)"""
    nx, ny = int(round((X_EAST - X_WEST) / dx)), int(round((Y_NORTH - Y_SOUTH) / dx))
    return nx, ny, X_WEST + (np.arange(nx) + 0.5) * dx, Y_SOUTH + (np.arange(ny) + 0.5) * dx


def overlap(xc, yc, dx, box):
    """長方形 box = (x0, x1, y0, y1) にセルがかかる面積の割合(行 0 が南)"""
    fx = np.clip(np.minimum(xc + dx / 2, box[1]) - np.maximum(xc - dx / 2, box[0]), 0.0, None) / dx
    fy = np.clip(np.minimum(yc + dx / 2, box[3]) - np.maximum(yc - dx / 2, box[2]), 0.0, None) / dx
    return np.outer(fy, fx)


def pot_cells(dx):
    """桝 1・桝 2 のセル(行 0 が南)のマスク。桝の辺は格子の線に乗る"""
    _, _, xc, yc = geometry(dx)
    return [overlap(xc, yc, dx, p) > 0.5 for p in POTS]


def elevation(dx):
    """地盤高 (m。行 0 が南)。桝のセルは周りのいちばん低いセルの高さ"""
    z = np.loadtxt(os.path.join(DATA, f"elevation_{grid_tag(dx)}.csv"), delimiter=",", comments="#")[::-1].copy()
    for m in pot_cells(dx):
        j, i = np.nonzero(m)
        j0, j1, i0, i1 = j.min() - 1, j.max() + 2, i.min(), i.max() + 2       # 縁石の側(西)は数えない
        ring = np.ones((j1 - j0, i1 - i0), bool)
        ring[1:-1, :-1] = False
        z[m] = z[j0:j1, i0:i1][ring].min()
    return z


def sediment(dx):
    """敷いた土砂 (g/m2。行 0 が南)。合計は MASS0"""
    _, _, xc, yc = geometry(dx)
    b = sum(v * overlap(xc, yc, dx, (x0, x1) + Y_BED) for x0, x1, v in BANDS)
    for m in pot_cells(dx):
        b[m] = 0.0
    total = b.sum() * dx * dx
    if abs(total / MASS0 - 1.0) > 0.01:
        sys.exit(f"make_init.py: the sediment bands give {total:.2f} g, expected {MASS0} g")
    return b * MASS0 / total, total


def rainfall(dx, rain, sub=5):
    """雨の強さ (mm/h。行 0 が南)。雨量計の値の双 1 次の補間を、格子を sub × sub に分けた点で平均する"""
    r = read_table("rain.csv")
    n = 12                                              # 雨量計は 12 × 12(x の順、その中で y の順)
    gx, gy = r["x_m"].reshape(n, n).mean(axis=1), r["y_m"].reshape(n, n).mean(axis=0)
    v = r[f"I{rain}_mmh"].reshape(n, n)
    nx, ny, _, _ = geometry(dx)
    d = dx / sub
    x, y = X_WEST + (np.arange(nx * sub) + 0.5) * d, Y_SOUTH + (np.arange(ny * sub) + 0.5) * d
    i, j = np.clip(np.searchsorted(gx, x) - 1, 0, n - 2), np.clip(np.searchsorted(gy, y) - 1, 0, n - 2)
    s, t = np.clip((x - gx[i]) / (gx[i + 1] - gx[i]), 0, 1), np.clip((y - gy[j]) / (gy[j + 1] - gy[j]), 0, 1)
    f = np.empty((ny * sub, nx * sub))
    for m in range(ny * sub):
        a = (1 - t[m]) * v[:, j[m]] + t[m] * v[:, j[m] + 1]
        f[m] = (1 - s) * a[i] + s * a[i + 1]
    f[:, x < RAIN_X0] = 0.0
    f[y < RAIN_Y0] = 0.0
    return f.reshape(ny, sub, nx, sub).mean(axis=(1, 3))


def write_grid(dx):
    """input_dx<格子>/ に地盤高・土砂・雨・境界・計測を書く"""
    ddir = os.path.join(HERE, "input_" + grid_tag(dx))
    os.makedirs(ddir, exist_ok=True)
    nx, ny, xc, yc = geometry(dx)
    z, (b, total) = elevation(dx), sediment(dx)
    np.savetxt(os.path.join(ddir, "z.txt"), z[::-1], fmt="%.4f")                 # ファイルは 1 行目が北
    np.savetxt(os.path.join(ddir, "bd0.txt"), b[::-1] * 10.0, fmt="%.4f")        # g/m2 → kg/ha
    print(f"input_{grid_tag(dx)}: nx = {nx}, ny = {ny}, elevation {z.min():.3f}-{z.max():.3f} m, sediment "
          f"{total:.2f} g by the bands -> {b.sum() * dx * dx:.2f} g")
    for r in RAINS:
        q = rainfall(dx, r)
        np.savetxt(os.path.join(ddir, f"rain{r}.txt"), q[::-1], fmt="%.3f")
        print(f"  rain {r}: {q.sum() * dx * dx / 3600.0:.4f} L/s over the domain, {q[q > 0].mean():.2f} mm/h on "
              f"{(q > 0).sum() * dx * dx:.2f} m2")
    write_boundary(ddir, dx)
    write_record(ddir, dx)
    return ddir


def write_geoinfo(ddir, dx, rn):
    """geoinfo.txt(粗度の感度のケースは geoinfo_n<値>.txt)を書いて名前を返す"""
    nx, ny, _, _ = geometry(dx)
    name = "geoinfo.txt" if rn == RN else f"geoinfo_n{rn * 1000:.0f}.txt"
    with open(os.path.join(ddir, name), "w", encoding="utf-8") as f:
        f.write(f"! make_init.py が書いた格子(格子 {dx * 100:g} cm)\n&list_geoinfo\n  nx = {nx}\n  ny = {ny}\n"
                f"  dx = {dx:g}\n  dy = {dx:g}\n  f_ztype = 1\n"
                "  fn_z = 'z.txt'            ! 地盤高 (m。写真測量の標高の、格子の中の中央値)\n"
                f"  f_rntype = 0\n  rn0 = {rn:g}               ! Manning の n\n/\n")
    return name


def write_boundary(ddir, dx):
    _, ny, _, _ = geometry(dx)
    with open(os.path.join(ddir, "boundary.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた境界。下流の端の排水溝(自由流出)と、雨水桝(常に空の水位規定セル)\n"
                "&list_bound_edge\n  f_bc_n = 1                ! 自由流出(ほかの辺は壁)\n/\n&list_bound_stage\n")
        for n, m in enumerate(pot_cells(dx), 1):
            cells = [(i + 1, ny - j) for j, i in zip(*np.nonzero(m))]
            f.writelines(f"  stage_cell(:,{k},{n}) = {i}, {j}\n" for k, (i, j) in enumerate(sorted(cells), 1))
            f.write(f"  stage_eta({n}) = -999.0     ! 桝 {n}: 入った水と物質を取り除く\n")
        f.write("/\n")


def write_record(ddir, dx):
    """計測点のプローブと、桝を囲む測線(桝の辺から半セル外側。桝の入口は縁石の側を含む 4 辺)"""
    with open(os.path.join(ddir, "record.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた計測。座標は格子の西の端・南の端からの距離 (m)\n&list_record\n  pbxytype = 1\n")
        for n, (k, (x, y)) in enumerate(SENSORS.items(), 1):
            f.write(f"  pbxy(:,{n}) = {x - X_WEST:.3f}, {y:.3f}     ! {k}\n")
        f.write("  flxytype = 1              ! 測線 1〜4 = 桝 1、5〜8 = 桝 2(南・東・北・西の辺。桝へ入る向きが正)\n")
        n, h = 0, dx / 2.0
        for x0, x1, y0, y1 in POTS:
            w, e, s, t = x0 - h - X_WEST, x1 + h - X_WEST, y0 - h, y1 + h
            for a in ((e, s, w, s), (e, t, e, s), (w, t, e, t), (w, s, w, t)):
                n += 1
                f.write(f"  flxy(:,{n}) = " + ", ".join(f"{v:.3f}" for v in a) + "\n")
        f.write("/\n")


def wq_lines(kind, kfast):
    """&list_wq の中の行((設定, 注釈) の並び)"""
    bed = ("fn_wq_bd0 = 'bd0.txt'", "雨の前に敷いた土砂 (kg/ha = 0.1 g/m2。合計 99.44 g)")
    if kind == "tr":
        return [(f"wq_rain_conc = {TRACER:g}", "雨の標識の濃度 (mg/L)。負荷 1 g/s が流量 1 L/s にあたる")]
    if kind == "shear":
        return [bed, (f"wq_wash_kf = {KF:g}", "せん断型の洗い出し係数 (1/s)"),
                (f"wq_wash_tauc = {TAUC:g}", "限界せん断応力 (N/m2)")]
    if kind == "settle":
        return [bed, (f"wq_wash_kr = {KR_SETTLE}", "雨滴の巻き上げの係数 (1/m)"),
                (f"wq_vs = {VS_SETTLE:g}", "沈降速度 (m/day)。30 µm の土砂の 0.74 mm/s"),
                ("f_wq_settle = 1", "沈んだ土砂を路面のプールへ戻す")]
    if kind == "d5two":
        return [bed, (f"wq_pool_frac = {FRAC_D5[0]:g}, {FRAC_D5[1]:g}", "土砂を分ける 2 成分の割合(50 mm/h の試験の残留量から決めた)"),
                (f"wq_wash_kr = {KR_FAST}, {KR['d4']}", "雨滴型の洗い出し係数 (1/m)。速い成分、遅い成分")]
    if kind == "fast":
        return [bed, (f"wq_wash_kr = {kfast}", "雨滴型の洗い出し係数 (1/m)。2 成分の速い成分")]
    return [bed, (f"wq_wash_kr = {KR[kind]}", "雨滴型の洗い出し係数 (1/m。50 mm/h の試験の残留量から決めた)")]


def case_title(name):
    kind, rain, opt = parse_case(name)
    t = {"tr": "流れだけ(雨に標識)", "fast": "2 成分の速い成分", "shear": "土砂 D1、せん断型",
         "settle": "土砂 D1、巻き上げと沈降", "d5two": "土砂 D5、2 成分を 1 回で計算"}.get(kind, f"土砂 {kind.upper()}、雨滴型")
    t += f"、雨 {rain} mm/h"
    if opt["rn"] != RN:
        t += f"、n = {opt['rn']:g}"
    if opt["loss"] != LOSS:
        t += f"、初期損失 {opt['loss']:g} mm"
    if opt["kfast"] != KR_FAST:
        t += f"、係数 {opt['kfast']} /m"
    return t + f"、格子 {opt['dx'] * 100:g} cm"


def write_param(name, ddir, geo):
    """param.txt(d1_50 の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    if name == BASE:
        return
    kind, rain, opt = parse_case(name)
    rel = os.path.relpath(ddir, HERE)
    rep = {"dt": f"{opt['dx']:g}", "fn_geoinfo": f"'{rel}/{geo}'", "fn_boundary": f"'{rel}/boundary.txt'",
           "fn_record": f"'{rel}/record.txt'", "dir_data": f"'{rel}'", "dir_result": f"'result_{name}'",
           "fn_prmap": f"'rain{rain}.txt'", "ic_smax_mm": f"{opt['loss']:g}"}
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, in_note, in_wq = set(), False, False
    group = None
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("&"):
            group = st[1:]
        if opt["loss"] == 0.0 and (group in ("list_intercept", "list_intercept_initloss") or
                                   st.startswith("fn_intercept")):
            done.add("ic_smax_mm")                       # 初期損失なし: 遮断を使わない
            continue
        if st.startswith("! examples/street_washoff:"):  # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + case_title(name)
        if "このファイルは d1_50" in st:                 # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        if in_wq:                                        # &list_wq の中身をこのケースのものに
            if st == "/":
                out += [f"  {a}".ljust(28) + f"! {c}" for a, c in wq_lines(kind, opt["kfast"])] + ["/"]
                in_wq = False
            continue
        in_wq = st == "&list_wq"
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in rep:
            head, _, tail = line.partition("=")
            val, bar, com = tail.partition("!")
            col = line.index("!") if bar else 0
            line = f"{head}= {rep[key]}"
            if bar:
                line = line.ljust(max(col, len(line) + 1)) + "! " + com.strip()
            done.add(key)
        out.append(line)
    missing = set(rep) - done
    if missing:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(missing)}")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names = sys.argv[1:] or CASES + SENS
    built = {}
    for name in names:
        opt = parse_case(name)[2]
        if opt["dx"] not in built:
            built[opt["dx"]] = write_grid(opt["dx"])
        write_param(name, built[opt["dx"]], write_geoinfo(built[opt["dx"]], opt["dx"], opt["rn"]))
    print(f"wrote the parameter files of {len(names)} cases ({BASE} uses param.txt)")


if __name__ == "__main__":
    main()
