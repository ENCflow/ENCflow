#!/usr/bin/env python3
"""モナイ谷の模型実験のデータ(地形・沖の水位・波高計 3 台)を NOAA のページから取り寄せて data_noaa/ に書く(約 5 MB。要ネットワーク)

  python3 fetch_data.py

  z_depth.txt     地形(元のファイルのまま。x (m)、y (m)、水深 (m)。水深は正が下)
  input_wave.txt  沖の端(x = 0)の水位(元のファイルのまま。時刻 (s)、水位 (m))
  gages.csv       波高計 3 台の水位(元の Excel ファイルの数値の列だけを取り出したもの。時刻 (s)、水位 (cm))

配布元のページに利用条件の記載がないので、データはリポジトリに入れない(README の「データの出典と利用条件」)。
Excel の古い形式(BIFF8)は、標準ライブラリだけで読む(数値のセルだけを拾う小さな読み取り。下の read_xls)。
"""
import hashlib
import os
import struct
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_noaa")
URL = "https://nctr.pmel.noaa.gov/benchmark/Laboratory/Laboratory_MonaiValley/"
FILES = (("MonaiValley_Bathymetry.txt", "z_depth.txt", "a3eb54609298710c1be08a1a09d950cdb598eedc7ff23bd33e0b338c7bcd3d90"),
         ("MonaiValley_InputWave.txt", "input_wave.txt", "933677f44782c745466e4de4776d1ff9a2ccfb5658251d4b313d5dfbcd25b63c"),
         ("MonaiValley_WaveGages.xls", "gages.csv", "91ebd3327fb532c59f55aa3da3943d48cb2c8c4276b8d53504f606a5198411da"))


def ole_stream(b, names):
    """OLE の複合ファイルから、名前が names のどれかのストリームを取り出す(4096 バイト以上のものだけ)"""
    size = 1 << struct.unpack_from("<H", b, 30)[0]

    def sector(k):
        return b[(k + 1) * size:(k + 2) * size]
    fat = []
    for k in struct.unpack_from("<109i", b, 76):          # 6.8 MB までのファイルなら、FAT の場所はすべて見出しにある
        if k >= 0:
            fat += struct.unpack("<%di" % (size // 4), sector(k))

    def chain(k):
        out = []
        while k >= 0:
            out.append(sector(k))
            k = fat[k]
        return b"".join(out)
    d = chain(struct.unpack_from("<i", b, 48)[0])
    for p in range(0, len(d), 128):
        n = struct.unpack_from("<H", d, p + 64)[0]
        if d[p:p + max(n - 2, 0)].decode("utf-16-le") in names:
            first, length = struct.unpack_from("<iI", d, p + 116)
            return chain(first)[:length]
    sys.exit("no workbook in the Excel file")


def rk(v):
    """BIFF の RK 形式の数値"""
    x = float(struct.unpack("<i", struct.pack("<I", v))[0] >> 2) if v & 2 else struct.unpack("<d", struct.pack("<Q", (v & 0xfffffffc) << 32))[0]
    return x / 100.0 if v & 1 else x


def read_xls(b):
    """最初のシートの数値のセル {(行, 列): 値}"""
    s, p, cell, sheet = ole_stream(b, ("Workbook", "Book")), 0, {}, 0
    while p + 4 <= len(s):
        kind, n = struct.unpack_from("<HH", s, p)
        d, p = s[p + 4:p + 4 + n], p + 4 + n
        if kind == 0x0809:                                 # BOF: 1 つ目はブック全体、2 つ目が最初のシート
            sheet += 1
            if sheet > 2:
                break
        elif kind == 0x0203:                               # NUMBER
            r, c, _, x = struct.unpack("<HHHd", d[:14])
            cell[r, c] = x
        elif kind == 0x027E:                               # RK
            r, c, _, v = struct.unpack("<HHHI", d[:10])
            cell[r, c] = rk(v)
        elif kind == 0x00BD:                               # MULRK
            r, c = struct.unpack_from("<HH", d)
            for k in range((n - 6) // 6):
                cell[r, c + k] = rk(struct.unpack_from("<I", d, 4 + 6 * k + 2)[0])
    return cell


def main():
    if len(sys.argv) > 1:
        sys.exit("usage: python3 fetch_data.py\n"
                 "downloads the bathymetry, the incident wave and the three wave gauges from NOAA (about 5 MB) into data_noaa/")
    os.makedirs(OUT, exist_ok=True)
    for name, out, sha in FILES:
        path = os.path.join(OUT, out)
        if os.path.exists(path):
            continue
        print("download", URL + name)
        req = urllib.request.Request(URL + name, headers={"User-Agent": "Mozilla/5.0 (python-urllib)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            b = r.read()
        if hashlib.sha256(b).hexdigest() != sha:
            sys.exit("the file differs from the one this example was made with (SHA-256): " + URL + name)
        if out.endswith(".csv"):
            c = read_xls(b)
            rows = sorted(r for r, k in c if k == 0)
            b = ("t_s,gauge5_cm,gauge7_cm,gauge9_cm\n" + "".join(
                ",".join("%.10g" % c[r, k] if (r, k) in c else "" for k in range(4)) + "\n" for r in rows)).encode()
        with open(path, "wb") as f:
            f.write(b)
        print("  %-16s %9d bytes" % (out, len(b)))


if __name__ == "__main__":
    main()
