#!/usr/bin/env python3
"""test/inputcheck の計算と検定: 設定ファイルの最後の改行と書き間違い・テキストの表の検査・いまいる場所の表示
(developer.md §274・§276)。

  python3 Check_inputcheck.py <起動のコマンド ...>
    例: Check_inputcheck.py ./encflow、Check_inputcheck.py mpirun -np 2 ./encflow_mpi
  (先に make_input.py を回しておく。画面の出力は logs/<名前>.log に残す)

  1. 設定ファイルの最後の改行(3 本)
     1a. 設定ファイルの最後の改行を取っても(set_nonl)、結果のファイルがすべて元の計算(set)とバイト一致する
     1b. 水量の増え方が、湧き出し・ポンプ・雨の差に一致する(任意のグループの設定が効いている)。
         平均の水深 S が、どの表示の時刻でも S0 + ((Qs − Qp) / A + r) t と 1e-4 m 以内(Log.txt は小数 4 桁)
     1c. 湧き出しとポンプのグループを書かない計算(set_ignored)は S0 + r t になる(黙って無視されれば見分けられる)
  2. テキストの表(28 本)
     2a. 正しい書きかた 12 通りは、どれも結果のファイルが空白区切り(space)とバイト一致する。space の Z0000・X0000 は、
         書いた標高とマスクに一致する(空白区切りの降水の分布が正しく読めることは test/prmap が確かめる)
     2b. 間違い 16 通りは、終了コード 1 で、間違いの場所と中身を示す文(make_input.py の STOP)を出して止まり、
         最初の出力(H0001)まで進まない
  3. いまいる場所の表示(5 本と、ほかのすべて)
     3a. どの計算でも、場所の行が 1 回だけ出る。逐次ではそれが最初の行
     3b. 空白を含むディレクトリ・シンボリックリンクをたどった先(シェルの pwd と同じ道。mpirun が実際の場所に
         直していれば、その場所)・シェルを通さない起動(環境変数 PWD が別の場所のまま)で、起動した場所と一致する
     3c. 設定ファイルの名前を間違えると(起動のときと、param.txt の中の fn_initial)、終了コード 1 で、エラーの文は
         1 行だけ(cp の文とバックトレースを出さない)
  4. 設定ファイルの書き間違い(25 本。MPI では MPI_RUNS の 4 本だけ。どのランクも同じファイルを同じように読むため)
     4a. 正しい書きかた 8 通りは、どれも結果のファイルが元の計算(set)とバイト一致し、読まれないグループの知らせを出さない
     4b. 間違い 15 通りは、終了コード 1 で、間違いの場所と中身を示す文(make_input.py の SET_STOP)を 1 行だけ出して
         止まり、最初の出力(H0000)まで進まない
     4c. fn_boundary がないと、そのグループが読まれないことを 1 行で知らせて、計算は続ける。fn_boundary = '' と書いて
         あれば知らせない。どちらも結果のファイルは同じで、湧き出しの分だけ水量が少ない
CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import filecmp
import os
import shutil
import subprocess
import sys

import make_input as M

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_inputcheck.py: runs and checks of test/inputcheck: settings files without a line break at the end or with
mistakes, the check of the text tables, and the line with the working directory (developer.md §274 and §276)

  python3 Check_inputcheck.py <launch command ...>
    e.g. Check_inputcheck.py ./encflow, Check_inputcheck.py mpirun -np 2 ./encflow_mpi
  (run make_input.py first; the screen output is kept in logs/<name>.log)
"""

HERE = os.getcwd()
WHERE = 'main: working directory: '
AREA = 100.0                         # セルの面積 (m2)
POND = M.NX * M.NY * AREA            # 池の面積 (m2)
E0 = 12.0                            # 初期水位 (m)
QS, QP, RAIN = 8.0, 2.0, 1.0e-4      # 湧き出し・ポンプ (m3/s)、雨 360 mm/h (m/s)
TOL = 1.0e-4                         # 平均の水深の許容 (m)。Log.txt は小数 4 桁
MPI_RUNS = ('set_one', 'set_name', 'set_word', 'set_nofn')      # 4 のうち、MPI でも回すもの

nbad = 0
nrun = 0
nplace = 0                           # 場所の行が期待どおりだった計算の数


def judge(ok, text):
    global nbad
    print('  %s %s' % ('ok  ' if ok else 'FAIL', text))
    if not ok:
        nbad += 1


def run(name, param, cwd='.', via_shell=False):
    """1 本を回す。(終了コード, 画面の行) を返す。

    cwd で起動する。via_shell なら、シェルの cd でそこへ移ってから起動する(環境変数 PWD が付いてくる)。
    そうでなければ PWD は元の場所のままになる(Python の cwd= や make -C と同じ)
    """
    global nrun
    nrun += 1
    cmd = COMMAND[:-1] + [os.path.join(HERE, COMMAND[-1]), param]
    if via_shell:
        cmd = ['sh', '-c', 'cd "$1" && shift && exec "$@"', 'sh', cwd] + cmd
        cwd = '.'
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = r.stdout.decode('utf-8', 'replace')
    with open(os.path.join('logs', name + '.log'), 'w', encoding='utf-8') as f:
        f.write(text)
    return r.returncode, text.splitlines()


def outputs(d):
    """結果のファイルの一覧(設定ファイルの写しを除く。d からの相対パス)"""
    skip = set(M.SETTINGS) | {'rain.txt'}
    found = []
    for base, _, files in os.walk(d):
        found += [os.path.relpath(os.path.join(base, f), d) for f in files if f not in skip]
    return sorted(found)


def same_results(a, b):
    """2 つの結果のファイルがすべてバイト一致するか"""
    fa = outputs(a)
    return len(fa) > 5 and fa == outputs(b) and all(filecmp.cmp(os.path.join(a, f), os.path.join(b, f), False) for f in fa)


def log_storage(d):
    """Log.txt の (時刻 s, 平均の水深 S m) の並び"""
    out = []
    with open(os.path.join(d, 'Log.txt')) as f:
        for ln in f:
            w = ln.split()
            if len(w) == 8 and w[0].count(':') == 2:
                h, m, s = (float(x) for x in w[0].split(':'))
                out.append((3600 * h + 60 * m + s, float(w[2])))
    return out


def table(path):
    with open(path) as f:
        return [[float(x) for x in ln.split()] for ln in f]


def storage_error(d, rate):
    """平均の水深の、理論の直線 S0 + rate t からの最大のずれ (m)。記録が 7 つなければ 9.9"""
    s0 = E0 - sum(M.z0(i, j) for i in range(1, M.NX + 1) for j in range(1, M.NY + 1)) / (M.NX * M.NY)
    sim = log_storage(d)
    dev = max(abs(s - (s0 + rate * t)) for t, s in sim) if len(sim) == 7 else 9.9
    return dev, 'S(120 s) = %.4f m (theory %.4f), max deviation %.1e m' % (sim[-1][1] if sim else 0.0, s0 + rate * 120.0, dev)


def check_settings():
    print('1. settings files without a line break at the end')
    for name, param in (('set', 'param.txt'), ('set_nonl', M.OUT + '/set_nonl/param.txt'),
                        ('set_ignored', M.OUT + '/set_ignored/param.txt')):
        rc, lines = run(name, param)
        judge(rc == 0, '%s: exit code %d' % (name, rc))
        check_where(name, lines, HERE)
        if rc != 0:
            return
    judge(same_results('result_set', 'result_set_nonl'), '1a all %d result files identical with and without the last'
          ' line breaks' % len(outputs('result_set')))
    for tag, d, rate in (('1b', 'result_set_nonl', (QS - QP) / POND + RAIN), ('1c', 'result_set_ignored', RAIN)):
        dev, text = storage_error(d, rate)
        judge(dev <= TOL, '%s %s: %s' % (tag, d, text))


def check_tables():
    print('2. text tables')
    for name, label, _ in M.OK:
        rc, lines = run(name, '%s/%s/param.txt' % (M.OUT, name))
        check_where(name, lines, HERE)
        judge(rc == 0 and same_results('result_space', 'result_' + name), '2a %-8s %s: exit code %d, same results'
              % (name, label[1], rc))
    cells = [(i, j) for j in range(1, M.NY + 1) for i in range(1, M.NX + 1)]
    z, x = table('result_space/Z0000.txt'), table('result_space/X0000.txt')
    judge([v for r in z for v in r] == [round(M.z0(i, j), 4) for i, j in cells], '2a elevations as written')
    judge([v for r in x for v in r] == [M.mask0(i, j) for i, j in cells], '2a domain mask as written')
    for name, label, _, _, _, message in M.STOP:
        d = '%s/%s' % (M.OUT, name)
        rc, lines = run(name, d + '/param.txt')
        check_where(name, lines, HERE)
        want = message.format(d=d)
        hit = [ln for ln in lines if ln.startswith('ABORT') and want in ln]
        judge(rc == 1 and bool(hit) and not os.path.exists('result_%s/H0001.txt' % name),
              '2b %-9s %s: exit code %d, "%s"' % (name, label[1], rc, want))


def check_where(name, lines, *places):
    """場所の行が 1 回だけ出て、places のどれかを示すか(逐次では最初の行か)。合えば数えるだけで、何も表示しない"""
    global nplace
    hit = [ln for ln in lines if ln.startswith(WHERE)]
    ok = len(hit) == 1 and hit[0][len(WHERE):] in places and (not SERIAL or lines[0] == hit[0])
    if ok:
        nplace += 1
    else:
        judge(False, '3a %s: the line with the working directory (%s; expected %s)' % (name, hit, ' or '.join(places)))
    return ok


def check_place():
    print('3. the line with the working directory')
    d = os.path.join(M.OUT, 'my case')                       # 空白を含む名前
    os.makedirs(d, exist_ok=True)
    text = M.read(M.OUT + '/space/param.txt').replace("'%s/space'" % M.OUT, "'../space'")
    M.write(os.path.join(d, 'param.txt'), text)
    link = os.path.join(M.OUT, 'link')
    if os.path.islink(link):
        os.remove(link)
    os.symlink('my case', link)
    real = os.path.join(os.path.realpath(HERE), d)
    # リンクをたどって移った場所は、シェルの pwd と同じ道で示す。mpirun は、起動する前に実際の場所へ直すことがある
    through = (os.path.join(HERE, link),) if SERIAL else (os.path.join(HERE, link), real)
    for name, cwd, via_shell, places, label in (
            ('where_blank', d, True, (os.path.join(HERE, d),), 'a directory name with a blank, from a shell'),
            ('where_link', link, True, through, 'through a symbolic link, from a shell'),
            ('where_noshell', d, False, (real,), 'started without a shell (PWD still names another directory)')):
        rc, lines = run(name, 'param.txt', cwd, via_shell)
        judge(rc == 0 and check_where(name, lines, *places), '3b %s: exit code %d' % (label, rc))
    d = M.OUT + '/typo'
    os.makedirs(d, exist_ok=True)
    text = M.read(M.OUT + '/space/param.txt').replace("result_space", "result_typo")
    M.write(d + '/param.txt', text.replace("fn_initial = '-'", "fn_initial = 'initail.txt'"))
    for name, param, want, label in (
            ('typo', 'parm.txt', 'list_sysparam: cannot open parm.txt: no such file', 'a mistyped settings file name'),
            ('typo_in', d + '/param.txt', 'sysdep: cannot open initail.txt: no such file', 'a mistyped name inside it')):
        rc, lines = run(name, param)
        extra = [ln for ln in lines if 'acktrace' in ln or ln.startswith(('#', 'cp:'))]
        judge(rc == 1 and lines.count('ERROR: ' + want) == 1 and not extra and check_where(name, lines, HERE),
              '3c %s: exit code %d, "ERROR: %s", one line' % (label, rc, want))


def check_mistakes():
    print('4. mistakes in the settings files')

    def runs(cases):
        """(名前, 英語の説明, 残り, 終了コード, 画面の行)"""
        for name, label, *rest in cases:
            if SERIAL or name in MPI_RUNS:
                rc, lines = run(name, '%s/%s/param.txt' % (M.OUT, name))
                check_where(name, lines, HERE)
                yield name, label[1], rest, rc, lines

    def notices(lines):              # MPI では、先頭が WARNING (rank 0): になる。出すのは rank 0 だけ
        return [ln.replace('WARNING (rank 0):', 'WARNING:', 1) for ln in lines if ln.startswith('WARNING') and 'is not read' in ln]

    for name, label, _, rc, lines in runs(M.SET_OK):
        judge(rc == 0 and same_results('result_set', 'result_' + name) and not notices(lines),
              '4a %-13s %s: exit code %d, same results' % (name, label, rc))
    for name, label, (file, _, _, message), rc, lines in runs(M.SET_STOP):
        err = [ln for ln in lines if ln.startswith('ERROR: ')]
        if isinstance(message, str):
            ok = err == ['ERROR: ' + message.format(f='%s/%s/%s' % (M.OUT, name, file))]
        else:
            ok = len(err) == 1 and err[0].startswith('ERROR: ' + message[0]) and message[1] in err[0]
        judge(rc == 1 and ok and not os.path.exists('result_%s/H0000.txt' % name),
              '4b %-13s %s: exit code %d, "%s"' % (name, label, rc, ' | '.join(err).replace('%s/%s/' % (M.OUT, name), '')))
    for name, label, (_, noticed), rc, lines in runs(M.SET_NOTE):
        param = '%s/%s/param.txt' % (M.OUT, name)
        want = 'WARNING: list_sysparam: &list_bound_source (line %d of %s) is not read, because fn_boundary is not written in ' \
               '&list_sysparam' % (M.read(param).splitlines().index('&list_bound_source') + 1, param)
        dev, text = storage_error('result_' + name, -QP / POND + RAIN)
        judge(rc == 0 and notices(lines) == ([want] if noticed else []) and dev <= TOL,
              '4c %-13s %s: exit code %d, %s, %s' % (name, label, rc, '%d notice(s)' % len(notices(lines)), text))


def main():
    shutil.rmtree('logs', ignore_errors=True)
    os.makedirs('logs')
    for d in os.listdir('.'):
        if d.startswith('result_') and os.path.isdir(d):
            shutil.rmtree(d)
    check_settings()
    check_tables()
    check_place()
    check_mistakes()
    judge(nplace == nrun, '3a the line appears once in %d of the %d runs%s'
          % (nplace, nrun, ', as the first line' if SERIAL else ''))
    if nbad:
        print('inputcheck: %d item(s) FAILED (see logs/)' % nbad)
        return 1
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1].startswith('-'):
        print(USAGE)
        sys.exit(2)
    COMMAND = sys.argv[1:]
    SERIAL = len(COMMAND) == 1
    sys.exit(main())
