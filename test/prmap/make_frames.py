#!/usr/bin/env python3
"""test/prmap の入力の検査の構成が読む分布ファイルとリストを data_prmap/ に作る(developer.md §200.2・§169.8)。

  python3 make_frames.py

作るもの(どれも 4 × 8 セル。先頭の行が北):
  prmap_nan.txt・prmap_neg.txt  prtype = 2 の分布(24 mm)。陸の 4 セルが NaN・陸の 1 セルが −1
  n1.txt・neg2.txt              prtype = 3 のフレーム。n1 は 6 mm で陸の 4 セルが NaN、neg2 は 12 mm で
                                陸の 1 セルが −9999(欠損値の取り込み)
  icalpha_nan.txt・icsmax_nan.txt・temp_nan.txt
                                雨と一緒に読む分布。固定遮断率 0.3・最大貯留量 1 mm・気温 5 ℃ で、どれも
                                陸の 1 セルが NaN。tempmap_nan.txt は temp_nan.txt の 1 枚のリスト
  b1〜b3.bil(+ .hdr)           f1〜f3.txt と同じ値(6・12・0 mm)の bil(32 ビット浮動小数点、リトル
                                エンディアン、1 バンド)
  g1〜g3.tif                    同じ値の GeoTIFF(32 ビット浮動小数点、圧縮なし、1 ストリップ、位置情報なし)
  maplist_*.txt                 リスト(nan・neg・nofile・blank・bil・gtif・many)。many は f1.txt を 1100 行
                                並べ、末尾に空行を 2 行置く(開けるファイルの数より多い枚数と、末尾の空行)

値は f1〜f3.txt・prmap.txt と同じ一様な値で、NaN と負の値の位置だけを決めて書く(乱数は使わない)。
コミット済みなので、通常は再実行しなくてよい。
"""
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data_prmap')
NX, NY = 4, 8
NAN_CELLS = [(1, 1), (1, 2), (5, 0), (5, 3)]     # (行, 列)。0 始まり、先頭の行が北
NEG_CELL = (3, 2)
FRAMES = [6.0, 12.0, 0.0]                        # f1〜f3.txt の値 (mm)
NMANY = 1100


def write_text(name, value, cells=(), mark=''):
    """一様な値の行列。cells のセルだけ mark(NaN や負の値の文字列)にする。"""
    rows = [['%.1f' % value] * NX for _ in range(NY)]
    for j, i in cells:
        rows[j][i] = mark
    with open(os.path.join(D, name), 'w') as f:
        f.write(''.join(' '.join(r) + '\n' for r in rows))


def write_bil(name, value):
    with open(os.path.join(D, name + '.bil'), 'wb') as f:
        f.write(struct.pack('<%df' % (NX * NY), *([value] * (NX * NY))))
    with open(os.path.join(D, name + '.hdr'), 'w') as f:
        f.write('BYTEORDER I\nLAYOUT BIL\nNROWS %d\nNCOLS %d\nNBANDS 1\nNBITS 32\nPIXELTYPE FLOAT\n' % (NY, NX))


def write_tif(name, value):
    """位置情報のない最小の TIFF(リトルエンディアン、IFD 1 つ、float32 の 1 ストリップ)。"""
    data = struct.pack('<%df' % (NX * NY), *([value] * (NX * NY)))
    # (タグ, 型(3 = SHORT, 4 = LONG), 値)。273 StripOffsets はデータの位置で後から埋める
    tags = [(256, 3, NX), (257, 3, NY), (258, 3, 32), (259, 3, 1), (262, 3, 1), (273, 4, None),
            (277, 3, 1), (278, 3, NY), (279, 4, len(data)), (284, 3, 1), (339, 3, 3)]
    ifd = 8
    off = ifd + 2 + 12 * len(tags) + 4
    out = bytearray(b'II*\x00' + struct.pack('<I', ifd) + struct.pack('<H', len(tags)))
    for tag, typ, val in tags:
        val = off if val is None else val
        out += struct.pack('<HHIHH', tag, typ, 1, val, 0) if typ == 3 else struct.pack('<HHII', tag, typ, 1, val)
    out += struct.pack('<I', 0) + data
    with open(os.path.join(D, name + '.tif'), 'wb') as f:
        f.write(out)


def write_list(name, lines):
    with open(os.path.join(D, name), 'w') as f:
        f.write(''.join(s + '\n' for s in lines))


def main():
    write_text('prmap_nan.txt', 24.0, NAN_CELLS, 'NaN')
    write_text('prmap_neg.txt', 24.0, [NEG_CELL], '-1.0')
    write_text('n1.txt', FRAMES[0], NAN_CELLS, 'NaN')
    write_text('neg2.txt', FRAMES[1], [NEG_CELL], '-9999')
    for k, v in enumerate(FRAMES, 1):
        write_bil('b%d' % k, v)
        write_tif('g%d' % k, v)
    write_text('icalpha_nan.txt', 0.3, [NEG_CELL], 'NaN')
    write_text('icsmax_nan.txt', 1.0, [NEG_CELL], 'NaN')
    write_text('temp_nan.txt', 5.0, [NEG_CELL], 'NaN')
    write_list('tempmap_nan.txt', ['temp_nan.txt'])
    write_list('maplist_nan.txt', ['n1.txt', 'f2.txt', 'f3.txt'])
    write_list('maplist_neg.txt', ['f1.txt', 'neg2.txt', 'f3.txt'])
    write_list('maplist_nofile.txt', ['f1.txt', 'f2_missing.txt', 'f3.txt'])
    write_list('maplist_blank.txt', ['f1.txt', '', 'f2.txt', 'f3.txt'])
    write_list('maplist_bil.txt', ['b1.bil', 'b2.bil', 'b3.bil'])
    write_list('maplist_gtif.txt', ['g1.tif', 'g2.tif', 'g3.tif'])
    write_list('maplist_many.txt', ['f1.txt'] * NMANY + ['', ''])
    print('wrote the input-check maps and lists in %s' % os.path.relpath(D))


if __name__ == '__main__':
    main()
