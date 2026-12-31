#!/usr/bin/env python3
"""test/inputcheck の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

設定ファイルと表を、手で書くとき・表計算ソフトから書き出すときに起きる形で作る(developer.md §274)。

  格子   10 列 × 8 行、Δx = Δy = 10 m
  標高   セル (i, j) に 10 + 0.01 i + 0.1 j (m)(i は西の列から、j は北の行から 1)。どのセルも違う値なので、
         読んだ値から、表のどこを読んだかが分かる
  マスク 北東の隅の 3 セル (9, 1)・(10, 1)・(10, 2) が 0、ほかは 1
  降水   1 枚目は西の 5 列が 10 mm、東の 5 列が 20 mm。2 枚目は 30 mm と 40 mm(1 分の雨量)

  data_inputcheck/z.txt               param.txt の標高
  data_inputcheck/set_nonl/           param.txt とその設定ファイル 6 つの、最後の改行だけを取った写し
  data_inputcheck/set_ignored/        同じ設定で、湧き出しとポンプのグループを書かない写し
  data_inputcheck/<名前>/             表の書きかた(OK)と間違い(STOP)ごとの表と設定 param.txt
  data_inputcheck/ok.list・stop.list  その名前の一覧(Run.sh が読む)
"""
import os

OUT = 'data_inputcheck'
NX, NY = 10, 8
SETTINGS = ('param.txt', 'geoinfo.txt', 'initial.txt', 'precip.txt', 'boundary.txt', 'structure.txt', 'record.txt')
NL, CRLF = '\n', '\r\n'
LBUF = 65536                     # src/m_fileio.f90 の check_text_table が、長い行を 1 度に読む文字数


def z0(i, j):
    """セル (i, j) の標高 (m)"""
    return 10.0 + 0.01 * i + 0.1 * j


def mask0(i, j):
    """セル (i, j) の領域マスク"""
    return 0 if (i, j) in ((9, 1), (10, 1), (10, 2)) else 1


def rain0(k, i, j):
    """k 枚目(k = 1, 2)の降水の分布の、セル (i, j) の雨量 (mm)"""
    return (10.0 if i <= 5 else 20.0) + 20.0 * (k - 1)


def cells(func, form):
    """表の中身(行ごとの文字列の並び)"""
    return [[form % func(i, j) for i in range(1, NX + 1)] for j in range(1, NY + 1)]


def tables():
    """3 種類の表(ファイル名 → 行ごとの文字列)"""
    return {'z.txt': cells(z0, '%.2f'), 'mask.txt': cells(mask0, '%d'),
            'rain1.txt': cells(lambda i, j: rain0(1, i, j), '%.1f'),
            'rain2.txt': cells(lambda i, j: rain0(2, i, j), '%.1f')}


def join(rows, sep=' ', eol=NL):
    return ''.join(sep.join(r) + eol for r in rows)


def wrap(rows, n=4):
    """1 行を n 個ずつの行に分ける(Fortran の write(un,*) が長い行を折り返す形)"""
    return ''.join(' '.join(r[k:k + n]) + NL for r in rows for k in range(0, len(r), n))


def expo(rows):
    """指数の書きかた。整数の表はそのまま"""
    return join([[c if '.' not in c else '%.3E' % float(c) for c in r] for r in rows])


def repeat(rows):
    """同じ値の続きを「個数*値」で書く(並びの入力の書きかた)"""
    out = []
    for r in rows:
        q = []
        for c in r:
            if q and q[-1][1] == c:
                q[-1][0] += 1
            else:
                q.append([1, c])
        out.append([c if n == 1 else '%d*%s' % (n, c) for n, c in q])
    return join(out)


# 正しい書きかた: (名前, 説明(日, 英), 表を書く関数)
OK = [
    ('space', ('空白 1 つで区切る', 'single blanks'), join),
    ('align', ('桁をそろえる(空白を続ける)', 'aligned columns (several blanks)'),
     lambda rows: join([['%9s' % c for c in r] for r in rows], '')),
    ('tab', ('タブで区切る', 'tabs'), lambda rows: join(rows, '\t')),
    ('csv', ('コンマで区切る(CSV)', 'commas (CSV)'), lambda rows: join(rows, ',')),
    ('crlf', ('CSV、行末が CRLF(Windows の Excel)', 'CSV with CRLF line ends (Excel on Windows)'),
     lambda rows: join(rows, ',', CRLF)),
    ('trail', ('CSV、行末に余分なコンマ', 'CSV with a comma at the end of each line'),
     lambda rows: join(rows, ',', ',' + NL)),
    ('wrap', ('1 行を 4 個ずつの行に折り返す', 'rows wrapped after every 4 values'), wrap),
    ('expo', ('指数の書きかた(1.011E+01)', 'exponent form (1.011E+01)'), expo),
    ('repeat', ('同じ値の続きを 5*10.0 と書く', 'repeat counts (5*10.0)'), repeat),
    ('blank', ('行の間と終わりに空行', 'empty lines between the rows and at the end'),
     lambda rows: join(rows, ' ', NL + NL) + NL),
    ('nonl', ('最後の行に改行がない', 'no line break at the end of the last row'),
     lambda rows: join(rows).rstrip(NL)),
    ('long', ('1 行がちょうど 65,536 文字で、最後の行に改行がない', 'lines of exactly 65,536 characters, no line break at the end'),
     lambda rows: NL.join(' '.join(r[:-1]).ljust(LBUF - len(r[-1])) + r[-1] for r in rows)),
]


def edit(name, func):
    """空白区切りの表のうち、name だけを func(行ごとの文字列)で作り直す"""
    t = tables()
    text = {k: join(v) for k, v in t.items()}
    text[name] = func(t[name])
    return text


def setcell(rows, i, j, value):
    rows[j - 1][i - 1] = value
    return rows


def droplast(rows, j):
    """j 行目の最後の値を落とす"""
    rows[j - 1].pop()
    return rows


# 間違い: (名前, 説明(日, 英), 表, nx, ny, 止まるときの文。{d} は表のあるディレクトリ)
STOP = [
    ('nx_small', ('設定の nx が表の列の数より小さい', 'nx smaller than the columns of the table'),
     edit('z.txt', join), 8, 8, 'fileio: line 1 of {d}/mask.txt has 10 values, but nx = 8'),
    ('nx_large', ('nx が表の列の数より大きい', 'nx larger than the columns'),
     edit('z.txt', join), 12, 8, 'fileio: line 1 of {d}/mask.txt has 10 values, but nx = 12'),
    ('ny_small', ('ny が表の行の数より小さい', 'ny smaller than the rows'),
     edit('z.txt', join), 10, 6, 'fileio: {d}/mask.txt has 8 rows, but ny = 6'),
    ('ny_large', ('ny が表の行の数より大きい', 'ny larger than the rows'),
     edit('z.txt', join), 10, 9, 'fileio: {d}/mask.txt has 8 rows, but ny = 9'),
    ('swapped', ('nx と ny が入れ替わっている', 'nx and ny swapped'),
     edit('z.txt', join), 8, 10, 'fileio: line 1 of {d}/mask.txt has 10 values, but nx = 8'),
    ('missing', ('3 行目の値が 1 つ足りない', 'one value missing in line 3'),
     edit('z.txt', lambda r: join(droplast(r, 3))), 10, 8, 'fileio: line 3 of {d}/z.txt has 9 values, but nx = 10'),
    ('extra', ('3 行目の値が 1 つ多い', 'one value too many in line 3'),
     edit('z.txt', lambda r: join(setcell(r, 10, 3, r[2][9] + ' 0.00'))), 10, 8,
     'fileio: line 3 of {d}/z.txt has 11 values, but nx = 10'),
    ('split', ('数の途中に空白(3 行目の 10. 34)', 'a blank inside a number (10. 34 in line 3)'),
     edit('z.txt', lambda r: join(setcell(r, 4, 3, '10. 34'))), 10, 8,
     'fileio: line 3 of {d}/z.txt has 11 values, but nx = 10'),
    ('emptycell', ('空のセル(CSV の 3 行目の 4 列目)', 'an empty cell (CSV, line 3, column 4)'),
     edit('z.txt', lambda r: join(setcell(r, 4, 3, ''), ',')), 10, 8,
     'fileio: line 3 of {d}/z.txt has an empty cell at column 4'),
    ('slash', ('値の代わりの /(3 行目の 4 列目)', 'a slash in place of a value (line 3, column 4)'),
     edit('z.txt', lambda r: join(setcell(r, 4, 3, '/'))), 10, 8,
     'fileio: line 3 of {d}/z.txt has a slash (/), which is not part of a number'),
    ('word', ('値の代わりの文字(3 行目の nodata)', 'a word in place of a value (nodata in line 3)'),
     edit('z.txt', lambda r: join(setcell(r, 4, 3, 'nodata'))), 10, 8,
     'fileio: cannot read row 3 of {d}/z.txt (file truncated or malformed)'),
    ('title', ('1 行目に表の題', 'a title in the first line'),
     edit('z.txt', lambda r: 'elevation(m)' + NL + join(r)), 10, 8,
     'fileio: line 1 of {d}/z.txt has 1 values, but nx = 10'),
    ('header', ('1 行目に列の見出し', 'column names in the first line'),
     edit('z.txt', lambda r: join([['x%d' % i for i in range(1, NX + 1)]] + r)), 10, 8,
     'fileio: {d}/z.txt has 9 rows, but ny = 8'),
    ('bom', ('先頭に BOM(Excel の CSV UTF-8)', 'a byte order mark (CSV UTF-8 of Excel)'),
     edit('z.txt', lambda r: '\ufeff' + join(r, ',')), 10, 8,
     'fileio: {d}/z.txt starts with a byte order mark (BOM)'),
    ('mask', ('領域マスクの列が 1 つ多い', 'one column too many in the domain mask'),
     edit('mask.txt', lambda r: join([q + ['1'] for q in r])), 10, 8,
     'fileio: line 1 of {d}/mask.txt has 11 values, but nx = 10'),
    ('rain', ('2 枚目の降水の分布の行が 1 つ足りない', 'one row missing in the second rainfall map'),
     edit('rain2.txt', lambda r: join(r[:-1])), 10, 8, 'fileio: {d}/rain2.txt has 7 rows, but ny = 8'),
]


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def read(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


def replaced(text, pairs):
    for old, new in pairs:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


def write_settings():
    """param.txt の設定の写し: 最後の改行を取ったもの(set_nonl)と、任意のグループを書かないもの(set_ignored)"""
    for tag in ('set_nonl', 'set_ignored'):
        for name in SETTINGS:
            text = read(name)
            if name == 'param.txt':
                text = replaced(text, [("'%s'" % n, "'%s/%s/%s'" % (OUT, tag, n)) for n in SETTINGS[1:]]
                                + [("'result_set'", "'result_%s'" % tag)])
            if tag == 'set_nonl':
                text = text.rstrip()
            elif name in ('boundary.txt', 'structure.txt'):
                text = ''.join(ln for ln in text.splitlines(True) if ln.startswith('!'))
            write(os.path.join(OUT, tag, name), text)


def write_variant(name, files, nx=NX, ny=NY):
    d = '%s/%s' % (OUT, name)
    for k, text in files.items():
        write('%s/%s' % (d, k), text)
    write(d + '/rain.txt', 'rain1.txt\nrain2.txt\n')
    write(d + '/param.txt', replaced(read('param_table.txt'), [
        ("'data_inputcheck/space'", "'%s'" % d), ("'result_space'", "'result_%s'" % name),
        ('  nx = 10\n', '  nx = %d\n' % nx), ('  ny = 8\n', '  ny = %d\n' % ny)]))


def main():
    write(OUT + '/z.txt', join(tables()['z.txt']))
    write_settings()
    for name, _, func in OK:
        write_variant(name, {k: func(v) for k, v in tables().items()})
    for name, _, files, nx, ny, _ in STOP:
        write_variant(name, files, nx, ny)
    write(OUT + '/ok.list', ''.join(v[0] + NL for v in OK))
    write(OUT + '/stop.list', ''.join(v[0] + NL for v in STOP))
    print('make_input: %d x %d cells, %d ways of writing the tables, %d mistakes' % (NX, NY, len(OK), len(STOP)))


if __name__ == '__main__':
    main()
