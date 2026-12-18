#!/usr/bin/env python3
"""Toce 川模型の市街地の洪水実験(Testa ら 2007)の元のデータから、例題が使うファイルを data_testa/ に書く。

  python3 extract_testa.py <peerj-09-11667-s001.zip か、元のファイルを置いたディレクトリ> [data_testa]

元のデータ: Testa ら (2007) の論文に付いていた DVD-ROM の中身(論文の付録に一覧)。Mustafa and Szydłowski (2021) が PeerJ の論文の
Supplemental Information 1(peerj-09-11667-s001.zip。doi:10.7717/peerj.11667/supp-1)にそのまま収めている。
中の Readme.txt の利用条件: 「データの作成・収集・取りまとめの仕事を正しく示せば自由に使ってよい」。使うときは
Testa ら (2007) を出典として示す。

書くもの(長さ m、時間 s):
  SHORT_TOCE_ORI.DAT.gz   元の地形(5 cm 間隔の X Y Z、13741 点)。元のファイルをそのまま gzip
  SHORT_TOCE_MOD.DAT.gz   側壁を置いた地形(河道を埋めて上流へ延ばしたもの、9928 点)。同上
  Houses_aligned.dat      建物 20 棟の 4 隅の座標(整列配置)。元のファイルのまま
  House_staggered.dat     建物 18 棟の 4 隅の座標(千鳥配置)。元のファイルのまま
  Readme.txt              元のデータの利用条件。元のファイルのまま
  <シート名>.csv          計測(OA_Low … MS_High の 12 シート): 時刻 t (s)、ポンプの流量 Q (L/s)、水深計 P1〜P10 の
                          水深 (cm)。Excel の値を小数 4 桁に丸めて書く(計測の分解能 0.005 cm より細かい)。負の値も
                          そのまま書く(論文: 到達前の雑音で、0 と読んでよい)
依存: xlrd(この抜き出しのときだけ。例題の計算・図化は data_testa/ だけを読む)
"""
import gzip
import os
import shutil
import sys
import tempfile
import zipfile

TOPO = ("SHORT_TOCE_ORI.DAT", "SHORT_TOCE_MOD.DAT")
VERBATIM = ("Houses_aligned.dat", "House_staggered.dat", "Readme.txt")
BOOKS = {"Original_aligned.xls": "OA", "Original_staggered.xls": "OS",
         "Modified_aligned.xls": "MA", "Modified_staggered.xls": "MS"}
TOPONAME = {"O": "元の地形(Original)", "M": "側壁を置いた地形(Modified)"}
LAYOUTNAME = {"A": "整列配置(Aligned)", "S": "千鳥配置(Staggered)"}
SRC = ("出典: Testa, G., Zuccala, D., Alcrudo, F., Mulet, J. and Soares-Frazao, S. (2007): Flash flood flow experiment "
       "in a simplified urban district. J. Hydraul. Res., 45(sup1), 37-44. doi:10.1080/00221686.2007.9521831 の DVD-ROM の "
       "データ(Mustafa and Szydłowski 2021 の PeerJ の論文の Supplemental Information 1 に収録)を加工して作成")


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python3 extract_testa.py <peerj-09-11667-s001.zip or a directory with the original files> "
                 "[data_testa]\n"
                 "writes the files the example uses (topography, building corners, the 12 measurement sheets as "
                 "CSV) from the original data of Testa et al. (2007); needs xlrd")
    src, out = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "data_testa")
    try:
        import xlrd
    except ImportError:
        sys.exit("xlrd is required (pip install xlrd); it is used only to read the .xls files")
    tmp = None
    if zipfile.is_zipfile(src):
        tmp = tempfile.mkdtemp()
        with zipfile.ZipFile(src) as z:
            for n in z.namelist():
                if os.path.basename(n) in TOPO + VERBATIM + tuple(BOOKS):
                    with z.open(n) as fi, open(os.path.join(tmp, os.path.basename(n)), "wb") as fo:
                        shutil.copyfileobj(fi, fo)
        src = tmp
    os.makedirs(out, exist_ok=True)
    for n in TOPO:
        with open(os.path.join(src, n), "rb") as fi, gzip.GzipFile(os.path.join(out, n + ".gz"), "wb", mtime=0) as fo:
            shutil.copyfileobj(fi, fo)
    for n in VERBATIM:
        shutil.copyfile(os.path.join(src, n), os.path.join(out, n))
    for book, code in BOOKS.items():
        wb = xlrd.open_workbook(os.path.join(src, book))
        for sh in wb.sheets():
            rows = []
            for r in range(sh.nrows):
                v = [sh.cell_value(r, c) for c in range(min(12, sh.ncols))]
                if len(v) == 12 and all(isinstance(x, float) for x in v):
                    rows.append(v)
            assert sh.name.startswith(code + "_") and len(rows) >= 300, (book, sh.name, len(rows))
            level = sh.name.split("_")[1]
            with open(os.path.join(out, sh.name + ".csv"), "w", encoding="utf-8", newline="") as f:
                f.write("# " + SRC + "\n")
                f.write(f"# {book} のシート {sh.name}: {TOPONAME[code[0]]}・{LAYOUTNAME[code[1]]}・流入 {level}。"
                        f"値は Excel の値を小数 4 桁に丸めたもの(負の水深は到達前の雑音)\n")
                f.write("# t_s = 時刻 (s)、Q_Lps = ポンプの流量 (L/s)、P1_cm〜P10_cm = 水深計の水深 (cm)。P1 は給水槽の中\n")
                f.write("t_s,Q_Lps," + ",".join(f"P{k}_cm" for k in range(1, 11)) + "\n")
                for v in rows:
                    f.write(",".join(f"{x:.4f}".rstrip("0").rstrip(".") if x != 0 else "0" for x in v) + "\n")
            print(f"{sh.name}: {len(rows)} rows, t = {rows[0][0]:g}..{rows[-1][0]:g} s, Qmax = {max(v[1] for v in rows):.1f} L/s")
    if tmp:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
