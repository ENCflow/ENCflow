#!/usr/bin/env python3
"""津波防災研究ポータルサイトのベンチマーク問題「津波による港湾内の流況と地形変化に関する実験」(藤井ら 2009)の
データ(WG4_003.zip)から、例題が使う数値だけを data_fujii/ に抜き出す。

  python3 extract_fujii.py <WG4_003.zip> [data_fujii]

元のデータ: 津波防災研究ポータルサイト(防災科学技術研究所)のベンチマーク問題
https://tsunami-portal.bosai.go.jp/benchmarkProblem4#1_3 の「津波による港湾内の流況と地形変化に関する実験」の
データ一式 WG4_003.zip。利用規約は政府標準利用規約(第 2.0 版)。zip の中のデータ説明(PDF)は同梱しない。
data_fujii/ の各ファイルは、zip の中の .dat(水位 cm・流速 cm/s の時系列)と .xlsx(地形変化量 cm)を、単位を
m・m/s に換えて(100 で割るだけ。桁は元のまま)CSV に書き直したもので、各ファイルの冒頭の # 行に出典・加工の内容と、
ポータルサイトがこの実験に付けた注記を書く。

出力(すべて実験のスケール。長さ m、時間 s、流速 m/s):
  offshore_fixed.csv.gz    固定床実験の沖の計測点 AA3 の水位 eta と流速 u(約 0.1 秒ごと、0〜240 秒。時刻は元のまま)
  offshore_movable.csv.gz  移動床実験の沖の計測点 H2 の水位 eta(同。236.7 秒からは元のデータで 0)
  harbor_fixed.csv.gz      固定床実験の港の 9 点(A04・A07・A12・A15・D04・D07・D12・D15・H07)の水位と流速 u・v(同)
  bedchange.csv            移動床実験 2 回(dz1・dz2)の地形変化量(+ 堆積、− 侵食)。移動床の範囲(8 m × 8 m)の
                           0.5 m 間隔の 15 × 15 点。x は移動床の沖の端からの岸沖方向の距離、y は南の端からの沿岸方向の
                           距離。欠測(元の値 999.9 と空欄)は nan
依存: openpyxl(この抜き出しのときだけ。例題の計算・図化は data_fujii/ だけを読む)
"""
import gzip
import io
import os
import sys
import zipfile
from decimal import Decimal

import openpyxl

SRC = ["出典: 津波防災研究ポータルサイトにおけるベンチマーク問題(「土木学会海岸工学委員会津波作用に関する研究レビュー"
       "および活用研究小委員会」及び「防災科学技術研究所地震津波火山ネットワークセンター」)"
       "(https://tsunami-portal.bosai.go.jp/benchmarkProblem4#1_3 「津波による港湾内の流況と地形変化に関する実験」の "
       "WG4_003.zip、政府標準利用規約 第2.0版)を加工して作成",
       "文献: 藤井直樹・池野正明・榊山勉・松山昌史・高尾誠・向原健 (2009): 津波による港湾内の流況と地形変化に関する実験"
       "およびその数値計算, 土木学会論文集B2(海岸工学), Vol.B2-65, No.1, pp.291-295",
       "ポータルサイトの注記: ◇ 本実験は、電力11社による電力共通研究として、土木学会原子力土木委員会津波小委員会の"
       "助言のもと、実施したものである。◇ 実験結果を用いて論文投稿等を行う場合は、上記を付記するとともに、"
       "土木学会原子力土木委員会津波小委員会へ連絡すること。"]

GAUGES = ["A04", "A07", "A12", "A15", "D04", "D07", "D12", "D15", "H07"]


def cm2m(s):
    """cm の値(文字列か数)を m の文字列に。100 で割るだけで、元の桁を保つ(2 進の丸めを入れない)"""
    d = Decimal(repr(s) if isinstance(s, float) else str(s)).scaleb(-2)
    return "0" if d == 0 else format(d, "f")


def open_out(path, header_lines, columns):
    if path.endswith(".gz"):   # 圧縮の時刻を 0 に固定して、抜き出し直しても同じバイト列にする
        f = io.TextIOWrapper(gzip.GzipFile(path, "wb", mtime=0), encoding="utf-8", newline="")
    else:
        f = open(path, "w", encoding="utf-8", newline="")
    for h in SRC + header_lines:
        f.write("# " + h + "\n")
    f.write(",".join(columns) + "\n")
    return f


def read_dat(z, name):
    """空白区切りの時系列(1 行目が列名)。列名と、行ごとの文字列の並びを返す"""
    lines = z.read(name).decode("ascii").split("\n")
    cols = lines[0].split()
    rows = [ln.split() for ln in lines[1:] if ln.strip()]
    for r in rows:
        if len(r) != len(cols):
            raise SystemExit("%s: a row has %d columns (expected %d)" % (name, len(r), len(cols)))
    return cols, rows


def main():
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_fujii")
    os.makedirs(out, exist_ok=True)
    z = zipfile.ZipFile(src)

    # --- 沖の水位(固定床は流速も)。元のファイル名の綴り(Unmovabe)はそのまま ---
    cols, rows = read_dat(z, "BC_Unmovabe_AA3.dat")
    assert cols == ["time", "H-AA3", "U-AA3"], cols
    f = open_out(os.path.join(out, "offshore_fixed.csv.gz"),
                 ["BC_Unmovabe_AA3.dat(固定床実験の沖の計測点 AA3)の時刻 time (s)・水位 H-AA3 (cm)・流速 U-AA3 (cm/s)",
                  "加工: 水位と流速を 100 で割って m・m/s にした(桁は元のまま)。t は元の time",
                  "eta: 静水面からの水位 (m)。u: 岸沖方向の流速 (m/s。岸向きが正)"],
                 ["t", "eta", "u"])
    for r in rows:
        f.write("%s,%s,%s\n" % (r[0], cm2m(r[1]), cm2m(r[2])))
    f.close()
    print("offshore_fixed.csv.gz: %d rows" % len(rows))

    cols, rows = read_dat(z, "BC_Movable_H2.dat")
    assert cols == ["time", "H_H2"], cols
    f = open_out(os.path.join(out, "offshore_movable.csv.gz"),
                 ["BC_Movable_H2.dat(移動床実験の沖の計測点 H2。AA3 と同じ位置)の時刻 time (s)・水位 H_H2 (cm)",
                  "加工: 水位を 100 で割って m にした(桁は元のまま)。t は元の time",
                  "eta: 静水面からの水位 (m)"],
                 ["t", "eta"])
    for r in rows:
        f.write("%s,%s\n" % (r[0], cm2m(r[1])))
    f.close()
    print("offshore_movable.csv.gz: %d rows" % len(rows))

    # --- 港の 9 点の水位と流速(固定床実験)。2 つのファイルの時刻が同じことを確かめて横に並べる ---
    ch, rh = read_dat(z, "Unmovable_H.dat")
    cu, ru = read_dat(z, "Unmovable_UV.dat")
    assert ch == ["time"] + ["H-" + g for g in GAUGES], ch
    assert cu == ["time"] + [c + "-" + g for g in GAUGES for c in ("U", "V")], cu
    assert len(rh) == len(ru) and all(a[0] == b[0] for a, b in zip(rh, ru))
    f = open_out(os.path.join(out, "harbor_fixed.csv.gz"),
                 ["Unmovable_H.dat と Unmovable_UV.dat(固定床実験の港の 9 点)を時刻 time (s) で並べたもの",
                  "加工: 水位 H (cm) と流速 U・V (cm/s) を 100 で割って m・m/s にした(桁は元のまま)。t は元の time",
                  "eta_<点>: 静水面からの水位 (m)。u_<点>: 岸沖方向の流速 (m/s。岸(反射壁)向きが正)。"
                  "v_<点>: 沿岸方向の流速 (m/s。データ説明の図-4 の上向きが正)"],
                 ["t"] + ["eta_" + g for g in GAUGES] + [c + "_" + g for g in GAUGES for c in ("u", "v")])
    for a, b in zip(rh, ru):
        f.write(",".join([a[0]] + [cm2m(v) for v in a[1:]] + [cm2m(v) for v in b[1:]]) + "\n")
    f.close()
    print("harbor_fixed.csv.gz: %d rows" % len(rh))

    # --- 地形変化量(移動床実験 2 回)。シートの行が岸沖方向 x(上が 750 cm = 反射壁の側)、列が沿岸方向 y ---
    grids = []
    for n in ("Movable_Bedchange_1.xlsx", "Movable_Bedchange_2.xlsx"):
        wb = openpyxl.load_workbook(io.BytesIO(z.read(n)), read_only=True, data_only=True)
        rows = list(wb.worksheets[0].iter_rows(values_only=True))
        ys = [int(v) for v in rows[1][2:]]
        g = {}
        for r in rows[2:]:
            if r[1] is None:
                continue
            for y, v in zip(ys, r[2:]):
                g[(int(r[1]), y)] = v
        grids.append(g)
    keys = sorted(grids[0])
    assert keys == sorted(grids[1]) and len(keys) == 225

    def val(v):
        return "nan" if v is None or v == 999.9 else cm2m(v)

    f = open_out(os.path.join(out, "bedchange.csv"),
                 ["Movable_Bedchange_1.xlsx と Movable_Bedchange_2.xlsx(移動床実験の 1 回目と 2 回目)の地形変化量 (cm)",
                  "加工: 100 で割って m にし、シートの格子(岸沖方向 x × 沿岸方向 y。0.5 m 間隔)を 1 点 1 行に並べた。"
                  "欠測(元の値 999.9 と空欄)は nan",
                  "x: 移動床の沖の端からの岸沖方向の距離 (m)。y: 移動床の南の端(データ説明の図-3 の下の端)からの"
                  "沿岸方向の距離 (m)。dz1・dz2: 地形変化量 (m。+ 堆積、− 侵食)"],
                 ["x", "y", "dz1", "dz2"])
    for (x, y) in keys:
        f.write("%s,%s,%s,%s\n" % (cm2m(x), cm2m(y), val(grids[0][(x, y)]), val(grids[1][(x, y)])))
    f.close()
    print("bedchange.csv: %d points (missing: run 1 %d, run 2 %d)" % (
        len(keys), sum(val(grids[0][k]) == "nan" for k in keys), sum(val(grids[1][k]) == "nan" for k in keys)))


if __name__ == "__main__":
    main()
