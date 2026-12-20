#!/usr/bin/env python3
"""DesignSafe で公開されている Tomiczek ら(2021)のマングローブの模型実験のデータ(PRJ-3218)から、例題が使う数値
だけを data_tomiczek/ に抜き出す。

  python3 extract_tomiczek.py <PRJ-3218 のフォルダ> [data_tomiczek]

元のデータ: Tomiczek, T., Cox, D., Lomonaco, P., Wargula, A., Kennedy, A., Lynett, P. and Maddux, T. (2021):
Transient Wave Transformation though Reduced-Scale Physical Model of Mangrove Forests of Moderate Cross-Shore Width.
DesignSafe-CI, doi:10.17603/ds2-j0j1-5827(プロジェクト PRJ-3218。利用条件は Open Data Commons Attribution)。
<PRJ-3218 のフォルダ> には、公開のフォルダと同じ並びで、配置の CSV 3 つ(Instrumentation_Locations.csv・
Mangrove_Locations_final.csv・Structure_Locations.csv)と、下の TRIALS の試行のフォルダ(例 8Rows_ERF/Trial02_SF300/)
の中の CHANNELS と荷重 load1Fx の .txt を置く(README の「データの出典と利用条件」)。

出力(すべて実験のスケールと、水槽の座標系。長さ m、時間 s、流速 m/s、力 N):
  trials.csv        9 試行の名前・元のフォルダ・静水深(各試行の記録の StillWaterDepth)・記録の始まりの時刻
  gauges.csv        水位計・超音波水位計・流速計・6 分力計の位置(Instrumentation_Locations.csv から)
  mangroves.csv     樹木模型 100 本の幹の位置(Mangrove_Locations_final.csv から)。rows8 は 8 列の配置の列番号
                    (沖から 1〜8。4 列の配置は 5〜8 列)
  structures.csv    建物の模型 100 個の中心(Structure_Locations.csv の xcenter・ycenter)
  <配置>_<波>.csv.gz  試行ごとの時系列(0〜60 秒、0.05 秒ごと)。100 Hz の記録(荷重は 1000 Hz)に 0.1 秒の中心
                    移動平均をかけて抜き出した値(論文の図・表と同じ平滑化)
依存: numpy
"""
import csv
import gzip
import io
import os
import sys

import numpy as np

SRC = ["出典: Tomiczek, T., Cox, D., Lomonaco, P., Wargula, A., Kennedy, A., Lynett, P. and Maddux, T. (2021): "
       "Transient Wave Transformation though Reduced-Scale Physical Model of Mangrove Forests of Moderate Cross-Shore "
       "Width. DesignSafe-CI, doi:10.17603/ds2-j0j1-5827 (PRJ-3218)。利用条件: Open Data Commons Attribution。"
       "このファイルは元のデータを加工して作った(examples/tsunami_mangrove/extract_tomiczek.py)",
       "文献: Tomiczek, T., Wargula, A., Lomonaco, P., Goodwin, S., Cox, D., Kennedy, A. and Lynett, P. (2020): "
       "Physical model investigation of mid-scale mangrove effects on flow hydrodynamics and pressures and loads in "
       "the built environment. Coastal Engineering, 162, 103791"]

# 試行: (配置, 波) → 元のフォルダ。波の名前は論文の表 4(ERF1・ERF2・ERF3 = 造波の scale factor 400・300・200)
TRIALS = {("m0", "erf1"): "0Rows_ERF/Trial04_SF400", ("m0", "erf2"): "0Rows_ERF/Trial01_SF300",
          ("m0", "erf3"): "0Rows_ERF/Trial03_SF200",
          ("m4", "erf1"): "4Rows_ERF/Trial01_SF400", ("m4", "erf2"): "4Rows_ERF/Trial02_SF300",
          ("m4", "erf3"): "4Rows_ERF/Trial03_SF200",
          ("m8", "erf1"): "8Rows_ERF/Trial01_SF400", ("m8", "erf2"): "8Rows_ERF/Trial02_SF300",
          ("m8", "erf3"): "8Rows_ERF/Trial03_SF200"}
WG = ["wg1", "wg2", "wg3", "wg8", "wg9"]                   # 沖の水位計(wg4〜wg7 は wg3 と同じ y の列で使わない)
USWG = ["uswg%d" % k for k in range(1, 9)]                 # 超音波水位計(乾いた地面の上で 0 に合わせた水深)
ADV = ["u%d" % k for k in range(1, 8)] + ["v%d" % k for k in range(1, 8)]   # 流速計の岸沖 u・沿岸 v
CHANNELS = WG + USWG + ADV
T_END, DT_OUT = 60.0, 0.05                                 # 抜き出す時間の範囲と間隔 (s)
HALF = 0.05                                                # 中心移動平均の窓の半分 (s。窓は 0.1 秒)
F_ZERO = 5.0                                               # 荷重の零点: 記録の始めの 5 秒の中央値


def read_daq(path):
    """WRL の DAQ のテキスト(% で始まる見出しの行と、1 行 1 値)を読み、値の配列と見出しの辞書を返す"""
    meta, vals = {}, []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("%"):
                s = line[1:].strip()
                if ":" in s and "%" not in s:
                    k, v = s.split(":", 1)
                    meta[k.strip()] = v.strip()
                continue
            if line.strip():
                vals.append(float(line))
    return np.array(vals), meta


def running_mean(a, n_half):
    """前後 n_half 点(計 2 n_half + 1 点)の中心移動平均。端では窓の中の点だけで平均する"""
    c = np.concatenate([[0.0], np.cumsum(a)])
    idx = np.arange(len(a))
    lo = np.maximum(idx - n_half, 0)
    hi = np.minimum(idx + n_half + 1, len(a))
    return (c[hi] - c[lo]) / (hi - lo)


def sample(a, fs, t_shift, t_out):
    """周波数 fs の記録 a を 0.1 秒の中心移動平均にし、時刻 t_out(+ t_shift)の点を返す(範囲の外は nan)"""
    s = running_mean(a, int(round(HALF * fs)))
    k = np.rint((t_out + t_shift) * fs).astype(int)
    out = np.full(len(t_out), np.nan)
    ok = (k >= 0) & (k < len(s))
    out[ok] = s[k[ok]]
    return out


def open_out(path, header_lines, columns):
    if path.endswith(".gz"):   # 圧縮の時刻を 0 に固定して、抜き出し直しても同じバイト列にする
        f = io.TextIOWrapper(gzip.GzipFile(path, "wb", mtime=0), encoding="utf-8", newline="")
    else:
        f = open(path, "w", encoding="utf-8", newline="")
    for h in SRC + header_lines:
        f.write("# " + h + "\n")
    f.write(",".join(columns) + "\n")
    return f


def fmt(v, nd):
    return "nan" if not np.isfinite(v) else ("%.*f" % (nd, v))


def read_layout(src):
    """配置の CSV 3 つを読む。返り値は (計測器の行の並び, 幹の並び, 建物の並び)"""
    gauges = []
    with open(os.path.join(src, "Instrumentation_Locations.csv"), encoding="utf-8-sig") as f:
        for r in csv.reader(f):
            if r and (r[0] in CHANNELS + ["wg4", "wg5", "wg6", "wg7", "adv1", "adv2", "adv3", "adv4", "adv5", "adv6",
                                         "adv7", "load1Fx"]):
                gauges.append((r[0], float(r[3]), float(r[4]), float(r[5]) if r[5].strip() else float("nan")))
    trees = []
    with open(os.path.join(src, "Mangrove_Locations_final.csv"), encoding="utf-8-sig") as f:
        for r in csv.reader(f):
            if len(r) > 4 and r[4] == "Mangrove":
                trees.append((float(r[0]), float(r[1]), float(r[2])))
    boxes = []
    with open(os.path.join(src, "Structure_Locations.csv"), encoding="utf-8-sig") as f:
        for r in csv.reader(f):
            if r and r[0] and r[0] != "" and len(r) > 2:
                try:
                    boxes.append((r[0], float(r[1]), float(r[2])))
                except ValueError:
                    continue
    if len(trees) != 100 or len(boxes) != 100:
        sys.exit("extract_tomiczek.py: expected 100 trees and 100 structures, found %d and %d"
                 % (len(trees), len(boxes)))
    return gauges, trees, boxes


def main():
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                             "data_tomiczek")
    os.makedirs(out, exist_ok=True)
    gauges, trees, boxes = read_layout(src)

    # --- 配置 ---
    f = open_out(os.path.join(out, "gauges.csv"),
                 ["Instrumentation_Locations.csv の計測器の位置(水槽の座標系: x は造波板の中立の位置からの岸向きの"
                  "距離、y は水槽の中心線からの沿岸方向の距離(岸を向いて左が正)、z は水槽の底からの高さ)",
                  "name: wg = 抵抗線式の水位計、uswg = 超音波水位計、adv = 流速計(z は計測点の高さ)、"
                  "load1Fx = 6 分力計(建物の模型の中の取り付けの高さ)。z の nan は元のデータの空欄"],
                 ["name", "x", "y", "z"])
    for name, x, y, z in gauges:
        f.write("%s,%.3f,%.3f,%s\n" % (name, x, y, fmt(z, 3)))
    f.close()
    row_of, row = {}, 0                                          # 8 列の岸沖の位置(0.17 m 間隔)で列を数える
    for k, x in enumerate(sorted(x for x, _, _ in trees)):
        if k == 0 or x - prev > 0.08:
            row += 1
        row_of[x], prev = row, x
    if row != 8:
        sys.exit("extract_tomiczek.py: expected 8 rows of trees, found %d" % row)
    f = open_out(os.path.join(out, "mangroves.csv"),
                 ["Mangrove_Locations_final.csv の樹木模型 100 本の幹の位置(座標は gauges.csv と同じ)",
                  "rows8: 8 列の配置の列番号(沖から 1〜8)。4 列の配置は 5〜8 列の 50 本。z は幹の根元の高さ"],
                 ["x", "y", "z", "rows8"])
    for x, y, z in sorted(trees):
        f.write("%.3f,%.3f,%.3f,%d\n" % (x, y, z, row_of[x]))
    f.close()
    f = open_out(os.path.join(out, "structures.csv"),
                 ["Structure_Locations.csv の建物の模型(一辺 0.40 m の立方体)100 個の中心(xcenter・ycenter。座標は "
                  "gauges.csv と同じ)。元の CSV の前面・背面の列(中心と中心 + 0.4 m)は使わない(README)"],
                 ["name", "x", "y"])
    for name, x, y in boxes:
        f.write("%s,%.3f,%.3f\n" % (name, x, y))
    f.close()

    # --- 試行ごとの時系列 ---
    t_out = np.round(np.arange(0.0, T_END + 0.5 * DT_OUT, DT_OUT), 2)
    rows_trials = []
    for (cfg, wave), folder in TRIALS.items():
        cols, meta0 = {}, None
        for ch in CHANNELS:
            p = os.path.join(src, folder, ch + ".txt")
            if not os.path.exists(p):           # 0 列の配置には流速計 2〜4 がない
                cols[ch] = np.full(len(t_out), np.nan)
                continue
            a, meta = read_daq(p)
            if meta0 is None:
                meta0 = meta
            if ch in ADV and not np.any(a != 0.0):   # 8 列の配置の流速計 1〜4 は記録がすべて 0(計測なし)
                cols[ch] = np.full(len(t_out), np.nan)
                continue
            cols[ch] = sample(a, 100.0, 0.0, t_out)
        fa, fmeta = read_daq(os.path.join(src, folder, "load1Fx.txt"))
        fa = fa - np.median(fa[: int(F_ZERO * 1000)])
        # 荷重の記録の始まりは水位の記録と少しずれる(CalibratedStartDateNumUTC の差。日単位)
        shift = (float(meta0["CalibratedStartDateNumUTC"]) - float(fmeta["CalibratedStartDateNumUTC"])) * 86400.0
        cols["fx"] = sample(fa, 1000.0, shift, t_out)
        swl = float(meta0["StillWaterDepth"])
        name = "%s_%s" % (cfg, wave)
        rows_trials.append((name, folder, swl, meta0["CalibratedStartDateTimeUTC"], shift))
        f = open_out(os.path.join(out, name + ".csv.gz"),
                     ["試行 %s(%s)。静水深 %.5f m(記録の StillWaterDepth)" % (name, folder, swl),
                      "加工: 100 Hz の記録(荷重は 1000 Hz)に 0.1 秒の中心移動平均をかけ、0〜%g 秒を %g 秒ごとに抜き出した。"
                      "t は水位の記録の始まり(CalibratedStartDateTimeUTC)からの時刻。荷重は記録の始まりのずれ %.3f 秒を"
                      "直し、始めの %g 秒の中央値を引いて 0 に合わせた" % (T_END, DT_OUT, shift, F_ZERO),
                      "wg*: 静水面からの水位 (m)。uswg*: 超音波水位計の値 (m。乾いた地面の上で 0 に合わせたので水深)。"
                      "u*・v*: 流速計の岸沖方向(岸向きが正)・沿岸方向(y の正の向きが正)の流速 (m/s)。nan は記録なし。"
                      "fx: 6 分力計の岸沖方向の力 (N。岸向きが正)"],
                     ["t"] + CHANNELS + ["fx"])
        for k, t in enumerate(t_out):
            vals = [fmt(cols[c][k], 4 if c in WG + USWG else 3) for c in CHANNELS]
            f.write(",".join(["%.2f" % t] + vals + [fmt(cols["fx"][k], 2)]) + "\n")
        f.close()
        print("%s.csv.gz: %d rows (swl %.5f m)" % (name, len(t_out), swl))
    f = open_out(os.path.join(out, "trials.csv"),
                 ["9 試行の一覧。swl: 静水深 (m。各試行の記録の StillWaterDepth)。start_utc: 水位の記録の始まり。"
                  "load_shift: 荷重の記録の始まりからのずれ (s)"],
                 ["name", "folder", "swl", "start_utc", "load_shift"])
    for name, folder, swl, start, shift in rows_trials:
        f.write("%s,%s,%.5f,%s,%.3f\n" % (name, folder, swl, start, shift))
    f.close()
    print("trials.csv, gauges.csv, mangroves.csv, structures.csv written to %s" % out)


if __name__ == "__main__":
    main()
