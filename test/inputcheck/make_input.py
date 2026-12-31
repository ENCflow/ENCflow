#!/usr/bin/env python3
"""test/inputcheck の入力を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

設定ファイルと表を、手で書くとき・表計算ソフトから書き出すときに起きる形で作る(developer.md §274・§276)。

  格子   10 列 × 8 行、Δx = Δy = 10 m
  標高   セル (i, j) に 10 + 0.01 i + 0.1 j (m)(i は西の列から、j は北の行から 1)。どのセルも違う値なので、
         読んだ値から、表のどこを読んだかが分かる
  マスク 北東の隅の 3 セル (9, 1)・(10, 1)・(10, 2) が 0、ほかは 1
  降水   1 枚目は西の 5 列が 10 mm、東の 5 列が 20 mm。2 枚目は 30 mm と 40 mm(1 分の雨量)

  data_inputcheck/z.txt               param.txt の標高
  data_inputcheck/set_nonl/           param.txt とその設定ファイル 6 つの、最後の改行だけを取った写し
  data_inputcheck/set_ignored/        同じ設定で、湧き出しとポンプのグループを書かない写し
  data_inputcheck/set_<名前>/         同じ設定の、ほかの書きかた(SET_OK)・間違い(SET_STOP)・fn_boundary の書き忘れ(SET_NOTE)
  data_inputcheck/<名前>/             表の書きかた(OK)と間違い(STOP)ごとの表と設定 param.txt
"""
import os
import re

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


def each(func):
    """7 つのファイルのすべてに func をかける"""
    return lambda files: {k: func(v) for k, v in files.items()}


def without_groups(files):
    """湧き出しとポンプのグループを取る(説明の行だけを残す)"""
    return {k: ''.join(ln for ln in v.splitlines(True) if ln.startswith('!')) if k in ('boundary.txt', 'structure.txt') else v
            for k, v in files.items()}


def capitals(text):
    """引用符の中と説明を除いて、大文字にする"""
    return re.sub(r"('[^']*'|![^\n]*)|([a-z]+)", lambda m: m.group(1) or m.group(2).upper(), text)


def one_line(text):
    """説明を除いて、グループを 1 行に書く(引用符の中に ! はない)"""
    body = [ln.split('!')[0].strip() for ln in text.splitlines()]
    return ' '.join(b for b in body if b) + NL


def with_notes(text):
    """グループの外に、! を付けないメモと、中身のないグループと、使わない控えのグループを足す"""
    return ("池の計算 / it's a test" + NL + '=' * 30 + NL + text.replace('\n/\n', '\n/ ここまで\n')
            + '&list_bound' + NL + '/' + NL + '--- 10 % ---' + NL + '&list_precip_2' + NL + '  prtype = 9' + NL + '/' + NL)


def one_file(files):
    """7 つのファイルを 1 つにまとめて、fn_* = '-' と書く"""
    text = files['param.txt']
    for name in SETTINGS[1:]:
        text = re.sub(r"'[^']*/%s'" % name, "'-'", text)
    return {'param.txt': text + ''.join(files[name] for name in SETTINGS[1:])}


# 設定ファイルの正しい書きかた: (名前, 説明(日, 英), 7 つのファイルの中身を書き換える関数)
SET_OK = [
    ('set_crlf', ('行末が CRLF(Windows のメモ帳)', 'CRLF line ends (Notepad on Windows)'), each(lambda t: t.replace(NL, CRLF))),
    ('set_bom', ('先頭に BOM(メモ帳の「UTF-8 (BOM 付き)」)', 'a byte order mark ("UTF-8 with BOM" of Notepad)'),
     each(lambda t: '\ufeff' + t[t.index('&'):])),
    ('set_capital', ('大文字の名前', 'names in capital letters'), each(capitals)),
    ('set_end', ('/ の代わりに &end', '&end in place of /'), each(lambda t: t.replace('\n/\n', '\n&end\n'))),
    ('set_line', ('グループを 1 行に書く', 'each group in one line'), each(one_line)),
    ('set_memo', ('グループの外のメモ・中身のないグループ・使わない控え(&list_precip_2)',
                  'notes outside the groups, an empty group, a spare group (&list_precip_2)'), each(with_notes)),
    ('set_mark', ("説明の中の ' \" & / =", "the marks ' \" & / = in the comments"),
     each(lambda t: t.replace(NL, "   ! don't: &list_enc a = 1/10 \"" + NL))),
    ('set_one', ("7 つのグループを 1 つのファイルに書く(fn_* = '-')", "all 7 groups in one file (fn_* = '-')"), one_file),
]

# 設定ファイルの間違い: (名前, 説明(日, 英), ファイル, 元の文, 間違えた文, 止まるときの文)。{f} はそのファイル。
# 止まるときの文が 2 つ組なら、後の文はコンパイラによって違うので、その中にあるはずの語だけを書く
SRC, SLASH, OUTSIDE = '&list_bound_source', 'a / outside quotation marks ends the group, so the rest is not read: ', \
    'is outside the groups and is not read: '
FRACTION = ' (write 0.1 for 1/10, and put file names and dates in quotation marks)'
HEAD = ' (a group begins with a half-width & and its name, with no space between them)'
SET_STOP = [
    ('set_name', ('書かなくてもよいグループの名前のつづり違い', 'the name of an optional group misspelled'), 'boundary.txt',
     SRC, '&list_bound_sorce',
     'list_boundary: line 2 of {f}: there is no group named &list_bound_sorce (did you mean &list_bound_source?)'),
    ('set_noname', ('ないグループの名前', 'the name of a group that does not exist'), 'precip.txt', '&list_precip', '&list_rainfall',
     'list_precip: line 2 of {f}: there is no group named &list_rainfall (see examples/List_samples for the names)'),
    ('set_noend', ('終わりの / がない', 'no / at the end'), 'structure.txt', '\n/\n', '\n',
     'list_structure: &list_struct_pump (line 2 of {f}) has no / at its end'),
    ('set_wideend', ('全角の ／', 'a full-width /'), 'boundary.txt', '\n/\n', '\n\uff0f\n',
     'list_boundary: &list_bound_source (line 2 of {f}) has no / at its end; the / in line 5 is a full-width character'),
    ('set_quote', ('閉じていない引用符', 'a quotation mark that is not closed'), 'param.txt', "/precip.txt'", '/precip.txt',
     'list_sysparam: line 18 of {f}: the quotation mark is not closed'),
    ('set_fraction', ('分数(dt = 1/2)', 'a fraction (dt = 1/2)'), 'param.txt', 'dt = 0.5', 'dt = 1/2',
     'list_sysparam: line 10 of {f}: ' + SLASH + 'dt = 1/2' + FRACTION),
    ('set_unit', ('! のない単位(8.0 m3/s)', 'a unit without ! (8.0 m3/s)'), 'boundary.txt', '0, 8.0', '0, 8.0 m3/s',
     'list_boundary: line 4 of {f}: ' + SLASH + 'src_val(:,1,1) = 0, 8.0 m3/s' + FRACTION),
    ('set_behind', ('/ の後ろに書いた設定', 'a setting behind the /'), 'record.txt', '  pbxy(:,1) = 3, 3\n/\n', '/\n  pbxy(:,1) = 3, 3\n',
     'list_record: line 5 of {f} ' + OUTSIDE + 'pbxy(:,1) = 3, 3 (write it before the end of &list_record in line 4, '
     'or begin it with ! if it is a comment)'),
    ('set_noamp', ('& がない', 'no &'), 'boundary.txt', SRC, SRC[1:],
     'list_boundary: line 2 of {f} ' + OUTSIDE + 'list_bound_source' + HEAD),
    ('set_wideamp', ('全角の ＆', 'a full-width &'), 'boundary.txt', SRC, '\uff06' + SRC[1:],
     'list_boundary: line 2 of {f} ' + OUTSIDE + '\uff06list_bound_source' + HEAD),
    ('set_twoamp', ('& が 2 つ', 'two &'), 'boundary.txt', SRC, '&' + SRC,
     'list_boundary: line 2 of {f}: put only one & in front of the group name'),
    ('set_wideblank', ('名前の直後の全角の空白', 'a full-width space right after the name'), 'boundary.txt', SRC, SRC + '\u3000',
     'list_boundary: line 2 of {f}: put a half-width space or a line break right after &list_bound_source'),
    ('set_twice', ('同じグループを 2 回書いた', 'a group written twice'), 'boundary.txt', '\n/\n', '\n/\n' + SRC + ' src_val(:,1,1) = 0, 4.0 /\n',
     'list_boundary: &list_bound_source is written twice in {f} (lines 2 and 6), and only the first one is read'),
    ('set_word', ('! のないメモ(最後のグループの中)', 'a note without ! (in the last group)'), 'boundary.txt', '\n/\n',
     '\n/\n&list_bound_edge\n  f_bc_w = 0  closed\n/\n', ('list_bound_edge: ', 'closed')),
    ('set_variable', ('変数の名前のつづり違い', 'a variable misspelled'), 'boundary.txt', 'src_val(', 'src_vall(',
     ('list_bound_source: ', 'src_vall')),
]

# fn_boundary がない設定(7 つのグループは 1 つのファイルに書く): (名前, 説明(日, 英), fn_boundary の行に書く文, 知らせが出るか)
SET_NOTE = [
    ('set_nofn', ('fn_boundary を書き忘れた', 'fn_boundary forgotten'), '', True),
    ('set_off', ("fn_boundary = '' と書いて切った", "switched off with fn_boundary = ''"), "fn_boundary = ''", False),
]


def write_settings(tag, func):
    """param.txt とその設定ファイル 6 つを func で書き換えて、data_inputcheck/<tag>/ に置く(結果は result_<tag>)"""
    files = {name: read(name) for name in SETTINGS}
    files['param.txt'] = replaced(files['param.txt'], [("'%s'" % n, "'%s/%s/%s'" % (OUT, tag, n)) for n in SETTINGS[1:]]
                                  + [("'result_set'", "'result_%s'" % tag)])
    for name, text in func(files).items():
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
    write_settings('set_nonl', each(str.rstrip))
    write_settings('set_ignored', without_groups)
    for name, _, func in SET_OK:
        write_settings(name, func)
    for name, _, file, old, new, _ in SET_STOP:
        write_settings(name, lambda t: dict(t, **{file: replaced(t[file], [(old, new)])}))
    for name, _, line, _ in SET_NOTE:
        write_settings(name, lambda t: {'param.txt': replaced(one_file(t)['param.txt'], [("fn_boundary = '-'", line)])})
    for name, _, func in OK:
        write_variant(name, {k: func(v) for k, v in tables().items()})
    for name, _, files, nx, ny, _ in STOP:
        write_variant(name, files, nx, ny)
    print('make_input: %d x %d cells, %d ways of writing the settings files and %d mistakes, %d ways of writing the tables and %d mistakes'
          % (NX, NY, len(SET_OK), len(SET_STOP), len(OK), len(STOP)))


if __name__ == '__main__':
    main()
