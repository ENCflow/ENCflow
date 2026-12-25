#!/usr/bin/env python3
"""1993 年の奥尻島の津波のデータを取り寄せて data_okushiri/ に書く(約 4.5 MB。要ネットワーク)

  python3 fetch_data.py

  D*.txt        地形と水深 8 枚(NOAA。元のファイルのまま。7 桁ずつの固定幅、行は北から南、水深が正 (m))
  I*-17a.txt    地震による地盤の変位 = 津波の初期水位 6 枚(NOAA。波源モデル DCRC-17a。並びは地形と同じ、上向きが正 (m))
  runup.csv     東北大学の調査の遡上高(NTHMP の課題 9 の FieldData.xlsx の表 Tohoku。経度、緯度、潮位を直した高さ (m)、信頼度の区分)
  esashi.csv    江差の検潮記録(同じファイルの表 Esashi。地震からの時間 (分)、水位 (m))
  iwanai.csv    岩内の検潮記録(同じファイルの表 Iwanai)

配布元に利用条件の記載がないので、データはリポジトリに入れない(README の「データの出典と利用条件」)。
xlsx は zip に入った XML なので、標準ライブラリだけで読む(数値のセルだけを拾う小さな読み取り。下の read_xlsx)。
"""
import hashlib
import io
import os
import re
import sys
import urllib.request
import zipfile
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_okushiri")
NOAA = "https://nctr.pmel.noaa.gov/benchmark/Field/Field_Okushiri/OKUSHIRI-BATHY-INITIAL-WAVE/"
NTHMP = ("https://raw.githubusercontent.com/rjleveque/nthmp-benchmark-problems/6c11fc3f45fb2bbb3f6719ec1be0b2bd6fde97eb/"
         "BP09-FrankG-Okushiri_island/FieldData.xlsx")     # 課題のリポジトリの、版を固定した URL
FILES = (("BATHYMETRY/D379-687-450m.txt", "50d4a59143a47eeab5e518a2430b3413c98efd5f98b1e65378e9d6036a48c31b"),
         ("BATHYMETRY/D154-124-150m.txt", "0113b2dd32d0a222a50c549a42b123d37d5d4116988e97e4de96c5d138e52bed"),
         ("BATHYMETRY/D94-85-150m.txt", "52532e9797102995086a809424866775c72985db2c4e3eb4d98e08347c15c6fa"),
         ("BATHYMETRY/D61-49-150m.txt", "f0937ff2cbeee447032e84a9ff8156d4613f8f2e13eb6a2cd1e85c993c0843d0"),
         ("BATHYMETRY/D112-94-50m.txt", "7f3974b59e37c1d1727241ee61cecad8d776889117dce154aa4d74a91191e8da"),
         ("BATHYMETRY/D40-202-50m.txt", "4c7de9f691c35467e23dd46f690f389d2edfaf227082a5558047438edf936450"),
         ("BATHYMETRY/D91-112-16.7m.txt", "4a6dd4976213d9536af2a8806121692dcc76292bd03497a1bbac2aa8c1179a05"),
         ("BATHYMETRY/D52-49-5.6m.txt", "e62e2f9cd68fc34af04e10cb550568be91b651aa6c47af4437553de865e0a2c5"),
         ("INITIAL-WAVE/I379-687-450m-17a.txt", "ef3c90b228c2b18e6434c64e0e56bf31dbfcc8a5e75eb99d77dcad8dbc5e93a8"),
         ("INITIAL-WAVE/I154-124-150m-17a.txt", "f98a5c3e966531f447aa7fa9a12e2f04057ef4227ca429f2308028afed05a262"),
         ("INITIAL-WAVE/I94-85-150m-17a.txt", "62e5d7bab0cd3c693f764f8fa7120c5123a04b9304579bf0b1e428e1d299810a"),
         ("INITIAL-WAVE/I61-49-150m-17a.txt", "2c466a8a05e442574eec6963390e67afb6791a65a64d2ab522d3364dc63836b6"),
         ("INITIAL-WAVE/I112-94-50m-17a.txt", "94c6b092a423d9a26faa423299cff55ae4b540ca5f05ad385c0479baeb5a4737"),
         ("INITIAL-WAVE/I40-202-50m-17a.txt", "f47c4e38c00e277fae512f86a5c53e9096018666eee9fee2f7292a61fa2e70fa"))
XLSX = "da4570edb989a0a3d9298e049c55bb4236c15fb691eac31b94eb361ee94c0006"
LAST = "iwanai.csv"                                        # 最後に書くファイル(Makefile が、そろったかどうかの目印にする)


def get(url, sha):
    print("download", url)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (python-urllib)"})
    with urllib.request.urlopen(req, timeout=300) as r:
        b = r.read()
    if hashlib.sha256(b).hexdigest() != sha:
        sys.exit("the file differs from the one this example was made with (SHA-256): " + url)
    return b


def read_xlsx(b):
    """{シート名: {(行, 列の文字): 値}}。数値のセルだけ"""
    z = zipfile.ZipFile(io.BytesIO(b))
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    names = [s.get("name") for s in ElementTree.fromstring(z.read("xl/workbook.xml")).iter(ns + "sheet")]
    out = {}
    for k, name in enumerate(names, 1):                    # この FieldData.xlsx では、シートの順とファイルの番号が同じ
        cell = out[name] = {}
        for c in ElementTree.fromstring(z.read("xl/worksheets/sheet%d.xml" % k)).iter(ns + "c"):
            v = c.find(ns + "v")
            if v is not None and c.get("t", "n") == "n":
                col, row = re.match(r"([A-Z]+)(\d+)$", c.get("r")).groups()
                cell[int(row), col] = float(v.text)
    return out


def write(name, text):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(text)
    print("  %-22s %8d bytes" % (name, len(text)))


def main():
    if len(sys.argv) > 1:
        sys.exit("usage: python3 fetch_data.py\n"
                 "downloads the bathymetry, the initial displacement and the field measurements (about 4.5 MB) into data_okushiri/")
    os.makedirs(OUT, exist_ok=True)
    for name, sha in FILES:
        path = os.path.join(OUT, name.split("/")[1])
        if not os.path.exists(path):
            b = get(NOAA + name, sha)
            with open(path, "wb") as f:
                f.write(b)
    if os.path.exists(os.path.join(OUT, LAST)):
        return
    sheet = read_xlsx(get(NTHMP, XLSX))
    t, rows = sheet["Tohoku"], []
    for r in sorted({r for r, c in t if c == "D"}):
        if t[r, "D"] < 90000:                              # 99999 は欠測
            lon, lat = (t[r, a] + t[r, b] / 60 + t[r, c] / 3600 for a, b, c in ("HIJ", "EFG"))
            rows.append("%.6f,%.6f,%.2f,%d" % (lon, lat, t[r, "D"] / 100, t[r, "A"]))
    write("runup.csv", "\n".join(["longitude,latitude,height_m,quality"] + rows) + "\n")
    for name in ("Esashi", "Iwanai"):
        t = sheet[name]
        rows = ["%.4f,%.4f" % (t[r, "A"], t[r, "B"]) for r in sorted({r for r, c in t if c == "A"})]
        write(name.lower() + ".csv", "\n".join(["minute,level_m"] + rows) + "\n")


if __name__ == "__main__":
    main()
