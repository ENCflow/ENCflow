#!/usr/bin/env python3
"""street_washoff: Naves ら(2020)の街路の実験の公開データから、例題が使う計測値の CSV(data_naves2020/)を作る

  python3 -I extract_naves2020.py <展開したファイルのあるディレクトリ>

データ(どちらも CC BY 4.0):
  Naves, J., Anta, J., Suárez, J. and Puertas, J. (2019a): WASHTREET - Hydraulic, wash-off and sediment transport
  experimental data obtained in an urban drainage physical model. Zenodo, doi:10.5281/zenodo.3935914
    2_Rain_intensity_maps.zip・3_Elevation_data.zip・5_Hydraulic_tests.rar・7_Wash-off_tests.zip
  Naves, J., Anta, J., Suárez, J. and Puertas, J. (2019b): WASHTREET. Runoff velocity data using different Particle
  Image Velocimetry (PIV) techniques in a full scale urban drainage physical model. Zenodo, doi:10.5281/zenodo.3239401
    5_VelocityResults.zip
この 5 つを 1 つのディレクトリの中に展開し(rar は bsdtar -xf などで。展開した先の並びは問わない)、そのディレクトリを
引数に渡す。例題の計算と図は data_naves2020/ だけを使うので、このスクリプトを動かすのはデータを作り直すときだけ。

書くファイル(data_naves2020/。座標は x = 縁石から車道の向き、y = 上流の端から排水溝の向き。単位は列名):
  rain.csv             雨量計(容器 144 個)の位置と、3 つの雨の強さ
  elevation_dx10.csv   写真測量(5 mm 間隔の点)の標高の、10 cm の格子の中の中央値(行は y の大きい側から)
  elevation_dx5.csv    同じく 5 cm の格子
  flow.csv             水理試験の桝 1・桝 2・排水溝の流量(5 秒おきに抜き出す。値は変えない)
  depth.csv            水理試験の路面の水深 S7〜S12(同じ)
  velocity.csv         粒子画像流速測定(LSPIV)の表面流速の、10 cm の格子の中の平均(粒子・気泡の 2 つの方法)
  tss.csv              洗い出し試験の浮遊物質濃度(桝 1・桝 2 の入口と、管路の出口)
  mass_balance.csv     洗い出し試験の後に集めた土砂(路面の 7 区画・桝・排水溝・管)
  psd.csv              土砂 5 種の粒度分布(粒径 d より細かい分の体積の累積)
"""
import glob
import os
import sys
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_naves2020")
SRC_MAIN = ("# source: Naves, J., Anta, J., Suarez, J. and Puertas, J. (2019), WASHTREET - Hydraulic, wash-off and "
            "sediment transport experimental data obtained in an urban drainage physical model, Zenodo, "
            "doi:10.5281/zenodo.3935914 (CC BY 4.0)")
SRC_PIV = ("# source: Naves, J., Anta, J., Suarez, J. and Puertas, J. (2019), WASHTREET. Runoff velocity data using "
           "different Particle Image Velocimetry (PIV) techniques in a full scale urban drainage physical model, Zenodo, "
           "doi:10.5281/zenodo.3239401 (CC BY 4.0)")
RAINS = (30, 50, 80)
HYDRO = {30: "HY01_30_GP", 50: "HY03_50_GP", 80: "HY05_80_GP"}      # 桝の流量を測った水理試験
X_WEST, X_EAST, Y_SOUTH, Y_NORTH = -1.2, 4.5, 0.0, 5.8              # 計算の領域 (m。make_init.py と同じ)
DT_OUT = 5.0                                                        # 時系列を抜き出す間隔 (s)
PIV_X = (0.05, 2.0)                                                 # 使う LSPIV の点の x の範囲(両端の列は異常値)


def find(root, name):
    """root の下から name(相対の並び)で終わるファイルを探す"""
    hits = [p for p in glob.glob(os.path.join(root, "**", "*"), recursive=True)
            if p.replace(os.sep, "/").endswith("/" + name)]
    if len(hits) != 1:
        sys.exit(f"extract_naves2020.py: found {len(hits)} files for {name} under {root}")
    return hits[0]


def read(path, sep=";"):
    """見出しの行と数値の行(空欄は NaN)"""
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        rows = [ln.strip().split(sep) for ln in f if ln.strip()]
    return rows[0], rows[1:]


def num(v):
    v = v.strip()
    return float(v) if v not in ("", "-") else float("nan")


def fmt(v, spec):
    return "" if v != v else format(v, spec)


def write(name, notes, header, rows):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("\n".join(notes) + "\n" + header + "\n")
        f.writelines(",".join(r) + "\n" for r in rows)
    print(f"wrote data_naves2020/{name}: {len(rows)} rows")


def rain(root):
    cols = []
    for r in RAINS:
        _, rows = read(find(root, f"Rain_intensity_{r}mmh.csv"))
        cols.append(np.array([[num(v) for v in q] for q in rows]))
    if any(np.abs(c[:, :2] - cols[0][:, :2]).max() > 1e-9 for c in cols):
        sys.exit("extract_naves2020.py: rain gauge positions differ between the files")
    write("rain.csv", [SRC_MAIN, "# 2_Rain_intensity_maps/Rain_intensity_*mmh.csv: rain intensity measured with 144 "
                       "containers. x = distance from the curb towards the roadway, y = distance from the upstream edge "
                       "towards the outflow channel (m)"],
          "x_m,y_m,I30_mmh,I50_mmh,I80_mmh",
          [[f"{a[0]:.4f}", f"{a[1]:.4f}"] + [f"{c[k, 2]:g}" for c in cols] for k, a in enumerate(cols[0])])


def elevation(root):
    a = np.fromfile(find(root, "XYZ_SFM.xyz"), sep=" ").reshape(-1, 3)
    # 点は 5 mm の格子に並ぶ。欠けている点は NaN
    k = np.round(a[:, :2] / 0.005).astype(int)
    k0 = k.min(axis=0)
    g = np.full((k[:, 1].max() - k0[1] + 1, k[:, 0].max() - k0[0] + 1), np.nan)
    g[k[:, 1] - k0[1], k[:, 0] - k0[0]] = a[:, 2]
    for cm in (10, 5):
        dx, n = cm / 100.0, cm * 2
        nx, ny = int(round((X_EAST - X_WEST) / dx)), int(round((Y_NORTH - Y_SOUTH) / dx))
        i0, j0 = int(round(X_WEST / 0.005)) - k0[0], int(round(Y_SOUTH / 0.005)) - k0[1]
        z = np.full((ny, nx), np.nan)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)          # 点が 1 つもない格子(中央値は NaN)
            for j in range(ny):
                for i in range(nx):
                    z[j, i] = np.nanmedian(g[max(j0 + j * n, 0):j0 + (j + 1) * n, max(i0 + i * n, 0):i0 + (i + 1) * n])
        if np.isnan(z).any():
            sys.exit(f"extract_naves2020.py: {int(np.isnan(z).sum())} cells of {cm} cm have no elevation point")
        write(f"elevation_dx{cm}.csv",
              [SRC_MAIN, f"# 3_Elevation_data/XYZ_SFM.xyz: median of the points (5 mm spacing, structure from motion) in "
               f"each {cm} cm cell (m, local datum). columns: x from {X_WEST:g} to {X_EAST:g} m; rows: y from "
               f"{Y_NORTH:g} (first row, the outflow channel) to {Y_SOUTH:g} m"],
              f"# nx = {nx}, ny = {ny}, dx = {dx:g}", [[f"{v:.4f}" for v in q] for q in z[::-1]])


def hydraulics(root):
    flow, depth = [], []
    for r in RAINS:
        _, rows = read(find(root, f"{HYDRO[r]}/Flow_Processed(Ls).csv"), ",")
        for q in rows:
            t = num(q[0])
            if abs(t / DT_OUT - round(t / DT_OUT)) < 1e-6:
                flow.append([str(r), f"{t:g}"] + [fmt(num(q[c]), ".4f") for c in (2, 3, 1)])
        _, rows = read(find(root, f"{HYDRO[r]}/Depth_Processed(mm).csv"))
        for q in rows:
            t = num(q[0])
            if abs(t / DT_OUT - round(t / DT_OUT)) < 1e-6:
                depth.append([str(r), f"{t:g}"] + [fmt(num(q[c]), ".2f") for c in range(7, 13)])
    note = ("# 5_Hydraulic_tests/" + ", ".join(HYDRO.values()) + ": rain from t = 0 to 300 s. The processed records of the "
            "authors (20 s moving median), every 5 s")
    write("flow.csv", [SRC_MAIN, note + "; GP1, GP2 = gully pots, channel = outflow channel at the downstream edge"],
          "rain_mmh,t_s,QGP1_Ls,QGP2_Ls,Qchannel_Ls", flow)
    write("depth.csv", [SRC_MAIN, note + "; S7 to S12 = depth of the surface runoff (ultrasonic sensors)"],
          "rain_mmh,t_s,S7_mm,S8_mm,S9_mm,S10_mm,S11_mm,S12_mm", depth)


def velocity(root):
    def table(name):
        _, rows = read(find(root, name))
        first, _ = read(find(root, name))
        return np.array([[num(v) for v in q if v.strip()] for q in [first] + rows])

    x, y = table("5.0_X(m).csv").ravel(), table("5.0_Y(m).csv").ravel()
    use = (x >= PIV_X[0]) & (x <= PIV_X[1])
    out = []
    dx = 0.1
    fields = {}
    for k, (kind, tag) in enumerate((("Particles", "p"), ("NoParticles", "b"))):
        for m, r in enumerate(RAINS):
            name = f"5.{3 * k + m + 1}_{kind}_{r}mmh_v"
            u, v = table(name + "x(ms).csv"), table(name + "y(ms).csv")
            none = (u == 0.0) & (v == 0.0)                           # データのない点は 0
            fields[tag, r] = np.where(none, np.nan, u), np.where(none, np.nan, v)
    for r in RAINS:
        for j in range(int(round(Y_NORTH / dx))):
            sj = (y >= j * dx) & (y < (j + 1) * dx)
            for i in range(int(round(PIV_X[1] / dx))):
                si = use & (x >= i * dx) & (x < (i + 1) * dx)
                vals = []
                for tag in ("p", "b"):
                    for c in fields[tag, r]:
                        q = c[np.ix_(si, sj)]
                        ok = ~np.isnan(q)
                        vals.append(q[ok].mean() if ok.sum() * 2 >= q.size and q.size else float("nan"))
                if not all(v != v for v in vals):
                    out.append([str(r), f"{(i + 0.5) * dx:.2f}", f"{(j + 0.5) * dx:.2f}"] + [fmt(v, ".4f") for v in vals])
    write("velocity.csv",
          [SRC_PIV, "# 5_VelocityResults: surface velocity in the steady state, averaged over 10 cm cells (cells where less "
           f"than half of the points have data are blank; the points at x < {PIV_X[0]:g} m and x > {PIV_X[1]:g} m are not "
           "used because the outermost columns are outliers). up, vp = fluorescent particles as tracer; ub, vb = bubbles "
           "generated by the raindrops as tracer; u is positive towards the roadway (away from the curb), v towards the "
           "outflow channel. To get a depth average the authors multiply the surface velocity by 0.85"],
          "rain_mmh,x_m,y_m,up_ms,vp_ms,ub_ms,vb_ms", out)


def tests(root):
    head, rows = read(find(root, "Mass_Balance.csv"))
    names = [q[0].strip() for q in rows if q[0].startswith("ST")]
    bal, tss = [], []
    for q in rows:
        if q[0].startswith("ST"):
            _, r, cls, _ = q[0].split("_")
            bal.append([q[0], cls, r] + [fmt(num(v), ".3f") for v in q[1:12]])
    write("mass_balance.csv",
          [SRC_MAIN, "# 7_Wash-off_tests/Mass_Balance.csv: sediment collected after the test (g; the mean of the blank tests "
           "is subtracted by the authors, so small values can be negative). The initial mass is 99.44 g in every test. "
           "S1 to S7 = areas of the street surface (README), GP1, GP2 = gully pots. The rest left through the pipe outlet"],
          "test,class,rain_mmh,S1,S2,S3,S4,S5,S6,S7,GP1,GP2,channel,pipes", bal)
    for name in names:
        _, r, cls, _ = name.split("_")
        _, rows = read(find(root, f"{name}/TSSsamples.csv"))
        for k, point in enumerate(("GP1", "GP2", "outlet")):
            for q in rows:
                q = q + [""] * 6
                t, c = num(q[2 * k]), num(q[2 * k + 1])
                if t == t and c == c:
                    tss.append([name, cls, r, point, f"{t:g}", f"{c:.1f}"])
    write("tss.csv", [SRC_MAIN, "# 7_Wash-off_tests/ST*/TSSsamples.csv: total suspended solids of the grab samples at the "
                      "entrance of the gully pots (GP1, GP2; about 180 mL) and at the outlet of the pipe system"],
          "test,class,rain_mmh,point,t_s,tss_mgL", tss)
    _, rows = read(find(root, "SedimentClasses_granulometries.csv"))
    write("psd.csv", [SRC_MAIN, "# 7_Wash-off_tests/SedimentClasses_granulometries.csv: volume finer than d (cumulative, %) of the "
                      "five sediments (laser diffraction). d = grain diameter (micrometres)"],
          "d_um,D1,D2,D3,D4,D5", [[f"{num(q[0]):.6g}"] + [f"{num(v):.5g}" for v in q[1:6]] for q in rows if num(q[0]) == num(q[0])])


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("usage: python3 -I extract_naves2020.py <directory with the unpacked files>")
    os.makedirs(OUT, exist_ok=True)
    for f in (rain, elevation, hydraulics, velocity, tests):
        f(sys.argv[1])


if __name__ == "__main__":
    main()
