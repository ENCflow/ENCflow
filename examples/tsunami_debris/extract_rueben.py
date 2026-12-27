#!/usr/bin/env python3
"""DesignSafe で公開されている津波と瓦礫の水槽実験のデータ(PRJ-3389)から、例題が使う数値だけを data_rueben/ に抜き出す。

  python3 extract_rueben.py <PRJ-3389 のフォルダ> [data_rueben]

元のデータ: Cox, D. and Amini, M. (2022): Experimental Investigation of Tsunami Inundation and Debris Movement in a
Large-Scale Wave Basin. DesignSafe-CI, doi:10.17603/ds2-40x3-ne17(プロジェクト PRJ-3389。利用条件は Open Data Commons
Attribution)。<PRJ-3389 のフォルダ> には、公開のフォルダと同じ並びで、次のファイルを置く。
  Kinematic_Trials_No_Specimen/In_situ_time_series_data.csv・MPIV_analysis_error_bars.csv
  RawData/Fig 05 -- MPIV + Merges/piv/edgesInterp.mat
  Config_1/・Config_3/・Config_4/Trial_<番号>/・Config_7/ の箱ごとの CSV(下の BOXES)

出力(水槽の座標系。長さ m、時間 s、流速 m/s):
  flow.csv      箱を置かない試行(Kinematics Trial 15)の時系列(15〜62 秒、0.1 秒ごと。0.02 秒おきの記録の 5 点の平均)
  surface.csv   同じ試行の、USWG4 の位置の水面の流速(映像の粒子画像流速測定。10 点)
  front.csv     段波の先端の位置(映像。箱を置かない 5 つの試行と、沿岸方向の 125 点の平均)
  boxes.csv     箱の中心の位置(映像。0.5 秒ごと。構成 1・3・4・7)
依存: numpy
"""
import csv
import os
import struct
import sys
import zlib

import numpy as np

SRC = ["出典: Cox, D. and Amini, M. (2022): Experimental Investigation of Tsunami Inundation and Debris Movement in a "
       "Large-Scale Wave Basin. DesignSafe-CI, doi:10.17603/ds2-40x3-ne17 (PRJ-3389)。利用条件: Open Data Commons "
       "Attribution。このファイルは元のデータを加工して作った(examples/tsunami_debris/extract_rueben.py)",
       "文献: Rueben, M., Cox, D., Holman, R., Shin, S. and Stanley, J. (2014): Optical Measurements of Tsunami "
       "Inundation and Debris Movement in a Large-Scale Wave Basin. Journal of Waterway, Port, Coastal, and Ocean "
       "Engineering, 04014029, doi:10.1061/(ASCE)WW.1943-5460.0000267"]
T0, T1, DT_OUT = 15.0, 62.0, 0.1       # flow.csv の時間の範囲と間隔 (s)
TRIALS4 = (33, 39, 40, 41, 42, 43)     # 構成 4 の 6 回の試行
BOXES = [("1", "", 1, "Config_1/Config_1_Box.csv")]
BOXES += [("3", "", k, f"Config_3/Config_3_Box_{k}.csv") for k in range(1, 5)]
BOXES += [("4", str(t), k, f"Config_4/Trial_{t}/Config_4_Trial_{t}_Box_{k}.csv") for t in TRIALS4 for k in range(1, 5)]
BOXES += [("7", "", k, f"Config_7/Config_7_Centroid_Box_{k}.csv") for k in range(1, 10)]
MAT = {1: "i1", 2: "u1", 3: "i2", 4: "u2", 5: "i4", 6: "u4", 7: "f4", 9: "f8", 12: "i8", 13: "u8"}   # .mat の数値の型


def read_csv(path):
    """見出しの 1 行と数値の行を読み、(見出し, 2 次元の配列) を返す(空欄は nan。空の行は飛ばす)"""
    with open(path, encoding="utf-8-sig") as f:
        rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    return [c.strip() for c in rows[0]], np.array([[float(c) if c.strip() else np.nan for c in r] for r in rows[1:]])


def elements(b, e):
    """MATLAB の v5 の .mat の、データの要素を (型, 中身) で順に返す"""
    p = 0
    while p + 8 <= len(b):
        tag, n = struct.unpack_from(e + "II", b, p)
        if tag >> 16:                  # 4 バイト以下の短い要素
            yield tag & 0xffff, b[p + 4:p + 4 + (tag >> 16)]
            p += 8
        else:
            yield tag, b[p + 8:p + 8 + n]
            p += 8 + n + (0 if tag == 15 else -n % 8)


def read_mat(path):
    """MATLAB の v5 の .mat の、実数の配列だけを 名前 → 配列 の辞書で返す"""
    with open(path, "rb") as f:
        b = f.read()
    e = "<" if b[126:128] == b"IM" else ">"
    out = {}
    for tag, d in elements(b[128:], e):
        if tag == 15:                  # 圧縮された要素
            tag, d = next(elements(zlib.decompress(d), e))
        if tag != 14:
            continue
        flags, dims, name, real = list(elements(d, e))[:4]
        if 6 <= flags[1][0] <= 15:
            shape = np.frombuffer(dims[1], e + "i4")
            out[name[1].decode()] = np.frombuffer(real[1], e + MAT[real[0]]).astype(float).reshape(shape, order="F")
    return out


def write(path, notes, cols, rows):
    """注記(# の行)・列の名前・値の行を書く"""
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(f"# {n}\n" for n in SRC + notes)
        f.write(",".join(cols) + "\n")
        f.writelines(",".join(r) + "\n" for r in rows)
    print(f"{path}: {len(rows)} rows")


def flow(src, out):
    head, a = read_csv(os.path.join(src, "Kinematic_Trials_No_Specimen", "In_situ_time_series_data.csv"))
    want = ["Time (s)", "WMDISP (m)", "WG2 (m)", "WG4 (m)", "WG6 (m)", "USWG3 (m)", "USWG4 (m)", "ADV2 (m/s)"]
    a = a[:, [head.index(c) for c in want]]
    rows = []
    for t in np.arange(round(T0 / DT_OUT), round(T1 / DT_OUT) + 1) * DT_OUT:
        q = a[np.abs(a[:, 0] - t) < 0.05]
        v = [np.mean(c[np.isfinite(c)]) if np.isfinite(c).sum() >= 3 else np.nan for c in q[:, 1:].T]
        rows.append([f"{t:.1f}"] + [f"{x:.4f}" for x in v])
    write(os.path.join(out, "flow.csv"), [
        "箱を置かない試行(Kinematics Trial 15)の時系列(In_situ_time_series_data.csv)。0.02 秒おきの記録を 5 点ずつ平均した",
        "wm: 造波板の位置 (m)。wg2・wg4・wg6: 抵抗線式の水位計の値。元の見出しは m だが、記録計の電圧 (V) のままとみられる"
        "(README の「水位計の単位」)。us3・us4: 超音波水位計 USWG3・USWG4 の値 (m。乾いた底の上で 0 に合わせたので水深)。"
        "adv2: 流速計 ADV2 の岸沖方向の流速 (m/s。岸向きが正)。nan は記録なし"],
        ["t", "wm", "wg2", "wg4", "wg6", "us3", "us4", "adv2"], rows)
    _, a = read_csv(os.path.join(src, "Kinematic_Trials_No_Specimen", "MPIV_analysis_error_bars.csv"))
    write(os.path.join(out, "surface.csv"), [
        "箱を置かない試行の、USWG4・ADV2 の位置の水面の流速(MPIV_analysis_error_bars.csv)。映像の粒子画像流速測定の値で、"
        "err は元のデータの誤差の幅 (m/s)"], ["t", "u", "err"], [[f"{t:.2f}", f"{u:.3f}", f"{d:.3f}"] for t, u, d in a[:, :3]])


def front(src, out):
    m = read_mat(os.path.join(src, "RawData", "Fig 05 -- MPIV + Merges", "piv", "edgesInterp.mat"))
    x, s = m["edgeMean"], m["edgeSdev"]                       # 時刻 × 沿岸方向の位置
    rows = [[f"{t:.2f}", f"{a.mean():.3f}", f"{np.sqrt((b ** 2).mean()):.3f}", f"{a.std():.3f}"]
            for t, a, b in zip(m["tInterp"].ravel(), x, s)]
    write(os.path.join(out, "front.csv"), [
        "段波の先端の岸沖方向の位置(edgesInterp.mat)。箱を置かない 5 つの試行(Kinematics Trial 15・28・32・37・42)の映像から"
        f"読んだ値の平均。沿岸方向は y {m['y'].min():.2f}〜{m['y'].max():.2f} m の {m['y'].size} 点の平均",
        "sd_trial: 試行の間の標準偏差 (m)。sd_y: 沿岸方向の標準偏差 (m)"], ["t", "x", "sd_trial", "sd_y"], rows)


def boxes(src, out):
    rows = []
    for cfg, trial, k, fn in BOXES:
        _, a = read_csv(os.path.join(src, *fn.split("/")))
        a = a[np.isfinite(a[:, :3]).all(axis=1)]
        rows += [[cfg, trial, str(k), f"{t:.2f}", f"{x:.2f}", f"{y:.2f}"] for t, x, y in a[:, :3] if t < T1]
    write(os.path.join(out, "boxes.csv"), [
        "箱の中心の位置(Config_1・Config_3・Config_4・Config_7 の箱ごとの CSV)。映像から 0.5 秒ごとに読んだ値で、0.02 m に"
        "丸められている",
        "config: 構成(1・3・7 = 箱 1・4・9 個。4 = 箱 4 個と固定の箱)。trial: 構成 4 の 6 回の試行の番号。box: 箱の番号"
        "(沖の列から、y の小さい順)"], ["config", "trial", "box", "t", "x", "y"], rows)


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: extract_rueben.py <folder of PRJ-3389> [data_rueben]")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_rueben")
    os.makedirs(out, exist_ok=True)
    flow(sys.argv[1], out)
    front(sys.argv[1], out)
    boxes(sys.argv[1], out)


if __name__ == "__main__":
    main()
