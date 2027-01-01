#!/usr/bin/env python3
"""test/stopfile の計算と検定: 合図のファイル(dir_result の stop.txt)で計算を切り上げること(developer.md §279)。

  python3 Check_stopfile.py <起動のコマンド ...>
    例: Check_stopfile.py ./encflow、Check_stopfile.py mpirun -np 2 ./encflow_mpi
  (画面の出力は logs/<名前>.log に残す)

もとの設定(param.txt・param_root.txt と param_child.txt)は 1 億ステップ先まで計算する。Log.txt の行が ROWS 行たまったら
合図のファイルを置き、計算が自分で終わるのを待つ(長くても LIMIT 秒)。どのステップで終わるかは計算機の速さで変わるので、
画面に出たステップ N を読んで、比べる相手の計算の tt を決める。

  1. 切り上げ(cut)
     1a. 終了コード 0。画面に、止めた時刻(N × dt)とステップと、状態を保存する場所が出る。合図のファイルは消えている
     1b. 結果のファイルが、tt を N × dt にした計算(tt)とすべてバイト一致する(Log.txt は、進み具合の % の列を除く)
     1c. 保存した状態が、同じくバイト一致する(save_info.txt の 1 行目の、書いた日時を除く)
     1d. 平均の水深が、止めた時刻までの雨の積算(1 m + r N dt)に一致する(5e-5 m 以内。H9998 は小数 4 桁)
  2. 続き(cont: 保存した状態から MORE ステップ。full: 初めから同じステップまでの通しの計算)
     2a. 最後の分布と保存した状態が、通しの計算とバイト一致する
     2b. 番号の付いた分布と記録の CSV が、止めた時刻の後の分で、通しの計算とバイト一致する
     2c. 最大水深・最大流速が、2 つの区間の大きいほうをとると、全セルで通しの計算と一致する。どちらの区間にも、
         もう片方より大きいセルがある(片方だけでは通しの計算と違う)
  3. 前の計算への合図の残り(空のファイル)と、保存しない計算(left)
     3a. 残っていた合図を始めに消して 1 行で知らせ、計算は続く
     3b. f_state_save = 0 でも切り上げられ、続きを計算できないことを知らせる。保存のディレクトリは作らない
  4. 合図のファイルの名前がふさがっているとき(taken_*)は、始める前に、理由を 1 行で示して止まる(終了コード 1)
     設定ファイルの名前が stop.txt(写しが dir_result に入る)・中身のある stop.txt が残っている(消さない)・ログの名前
  5. ネスト(nest_cut・nest_tt): 親の dir_result に置いた合図で、親子とも同じ時刻に終わり、結果のファイルと保存した状態が、
     tt をそこにした計算とバイト一致する
  6. 計算を始めたどの画面にも、切り上げかたの行が、進み具合の表のすぐ上に 1 回だけ出る
CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import os
import re
import shutil
import subprocess
import sys
import time

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_stopfile.py: runs and checks of test/stopfile: ending a run early with the file stop.txt in dir_result
(developer.md §279)

  python3 Check_stopfile.py <launch command ...>
    e.g. Check_stopfile.py ./encflow, Check_stopfile.py mpirun -np 2 ./encflow_mpi
  (the screen output is kept in logs/<name>.log)
"""

DT, DT_FILE, DT_REC = 1.0, 120, 10   # param.txt の dt・dt_file・dt_recrd (s)
H0 = 1.0                             # 初めの水深 (m)
RAIN = 120.0 / 3.6e6                 # 雨 120 mm/h (m/s)
MORE = 600                           # 続きの計算の長さ(ステップ)
ROWS = 3                             # 合図を置くまでに待つ Log.txt のデータの行の数(120 s)
LIMIT = 120.0                        # 1 本の計算を待つ長さの上限 (s。ふつうは 1〜3 秒で終わる)
TOL = 5.0e-5                         # 平均の水深の許容 (m)
STOP = 'stop.txt'

nbad = 0
started = []                         # 計算を始めた画面: (名前, 画面の行, 合図のファイル)


def judge(ok, text):
    global nbad
    print('  %s %s' % ('ok  ' if ok else 'FAIL', text))
    if not ok:
        nbad += 1


def config(base, path, **changes):
    """設定ファイル base の値を替えて、path に書く。ない名前は f_state_save の次の行に足す"""
    with open(base, encoding='utf-8') as f:
        text = f.read()
    for key, value in changes.items():
        text, n = re.subn(r'(?m)^  %s = .*$' % key, '  %s = %s' % (key, value), text)
        if n == 0:
            text, n = re.subn(r'(?m)^(  f_state_save = .*)$', r'\1\n  %s = %s' % (key, value), text)
        if n != 1:
            sys.exit('Check_stopfile.py: cannot set %s in %s' % (key, base))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return path


def data_rows(log):
    """Log.txt のデータの行(時刻 h:mm:ss.ss で始まる行)"""
    if not os.path.exists(log):
        return []
    with open(log) as f:
        return [ln.split() for ln in f if ln.split() and ln.split()[0].count(':') == 2]


def run(name, param, result, signal=False, starts=True):
    """1 本を回す。(終了コード, 画面の行, 合図から終わるまでの秒) を返す。時間切れは終了コード None

    signal なら、result/Log.txt の行が ROWS 行たまったところで、合図のファイルを置く
    """
    log, sent = os.path.join('logs', name + '.log'), None
    with open(log, 'w', encoding='utf-8') as out:
        p = subprocess.Popen(COMMAND + [param], stdout=out, stderr=subprocess.STDOUT)
        t0 = time.monotonic()
        while p.poll() is None and time.monotonic() - t0 < LIMIT:
            if signal and sent is None and len(data_rows(os.path.join(result, 'Log.txt'))) >= ROWS:
                open(os.path.join(result, STOP), 'w').close()
                sent = time.monotonic()
            time.sleep(0.02)
        lag = time.monotonic() - (sent or t0)
        rc = p.poll()
        if rc is None:               # 終わらない計算を止める(mpirun はランクも止める)
            p.terminate()
            p.wait()
    with open(log, encoding='utf-8', errors='replace') as f:
        lines = f.read().splitlines()
    if starts:
        started.append((name, lines, '%s/%s' % (result, STOP)))
    return rc, lines, lag


def ctime(t):
    """画面の時刻の書式(h:mm:ss.ss。1000 時間未満)"""
    return '%d:%02d:%05.2f' % (t // 3600, t % 3600 // 60, t % 60)


def ended(lines, result):
    """画面の「合図を見つけた」行から、止めたステップ。時刻と場所が合わなければ 0"""
    hit = [re.match(r'main: found (\S+); ending the run at (\S+) \(step (\d+) of (\d+)\)$', ln) for ln in lines]
    hit = [m for m in hit if m]
    if len(hit) != 1:
        return 0
    n = int(hit[0].group(3))
    ok = hit[0].group(1) == '%s/%s' % (result, STOP) and hit[0].group(2) == ctime(n * DT) and n < int(hit[0].group(4))
    return n if ok else 0


def files(d):
    """d の下のファイルの一覧(設定ファイルの写しを除く。d からの相対パス)"""
    found = []
    for base, _, names in os.walk(d):
        found += [os.path.relpath(os.path.join(base, f), d) for f in names if not f.startswith('wrk_')]
    return sorted(found)


def content(path):
    """比べる中身。Log.txt は進み具合の % の列を、save_info.txt は書いた日時の行を除く"""
    with open(path, 'rb') as f:
        data = f.read()
    if os.path.basename(path) == 'Log.txt':
        rows = [ln.split() for ln in data.splitlines()]
        return [w[:1] + w[2:] if len(w) > 2 and w[1].endswith(b'%') else w for w in rows]
    if os.path.basename(path) == 'save_info.txt':
        return data.split(b'\n', 1)[1]
    return data


def compare(a, b, least):
    """2 つのディレクトリのファイルがすべて同じか。(合否, 説明) を返す。least はファイルの数の下限"""
    fa, fb = files(a), files(b)
    bad = sorted(set(fa) ^ set(fb)) + [f for f in fa if f in fb and content(a + '/' + f) != content(b + '/' + f)]
    return len(fa) >= least and not bad, '%d files, %s' % (len(fa), 'identical' if not bad else 'DIFFERENT: ' + ' '.join(bad[:5]))


def field(path):
    with open(path) as f:
        return [float(x) for ln in f for x in ln.split()]


def csv(path):
    """# で始まる行と列の名前の行を除いた CSV の行"""
    with open(path) as f:
        return [ln for ln in f if ln.lstrip()[:1].isdigit() or ln.lstrip()[:1] == '-']


def check_cut():
    """1. 切り上げた計算と、tt をそこにした計算。止めたステップを返す"""
    param = config('param.txt', 'wrk_cut.txt')
    rc, lines, lag = run('cut', param, 'result_cut', signal=True)
    n = ended(lines, 'result_cut')
    saving = [ln for ln in lines if ln.startswith('main: saving the state in save_cut/')]
    gone = not os.path.exists('result_cut/' + STOP)
    judge(rc == 0 and n > 0 and len(saving) == 1 and gone,
          '1a the run ended at step %d (%s), %.1f s after the signal: exit code %s, stop.txt %s'
          % (n, ctime(n * DT), lag, rc, 'removed' if gone else 'LEFT'))
    if rc != 0 or n == 0:            # 結果がそろっていないので、比べられない
        return 0
    rc, _, _ = run('tt', config('param.txt', 'wrk_tt.txt', tt='%.1f' % (n * DT), dir_result="'result_tt'", dir_save="'save_tt'"),
                   'result_tt')
    ok, text = compare('result_cut', 'result_tt', 15)
    judge(rc == 0 and ok, '1b results against the run with tt = %.0f s (Log.txt without the %% column): %s' % (n * DT, text))
    ok, text = compare('save_cut', 'save_tt', 3)
    judge(ok, '1c saved state against the same run: %s' % text)
    h = field('result_cut/H9998.txt')
    mean, theory = sum(h) / len(h), H0 + RAIN * n * DT
    judge(abs(mean - theory) <= TOL, '1d mean depth %.6f m (rain until then: %.6f m)' % (mean, theory))
    return n


def check_continued(n):
    """2. 保存した状態からの続きと、通しの計算"""
    shutil.copytree('save_cut', 'save_cont')
    tt = '%.1f' % ((n + MORE) * DT)
    rc1, _, _ = run('cont', config('param.txt', 'wrk_cont.txt', tt=tt, dir_result="'result_cont'", dir_save="'save_cont'",
                                   f_state_restore='1'), 'result_cont')
    rc2, _, _ = run('full', config('param.txt', 'wrk_full.txt', tt=tt, dir_result="'result_full'", dir_save="'save_full'"),
                    'result_full')
    last = [f for f in files('result_full') if '9998' in f]
    same = [f for f in last if content('result_cont/' + f) == content('result_full/' + f)]
    ok, text = compare('save_cont', 'save_full', 3)
    judge(rc1 == 0 and rc2 == 0 and ok and len(last) >= 2 and same == last,
          '2a continued for %d steps against the uninterrupted run: last maps %d of %d identical; saved state: %s'
          % (MORE, len(same), len(last), text))

    # 止めた時刻の後の、番号の付いた分布と記録
    want = range(n // DT_FILE + 1, (n + MORE) // DT_FILE + 1)
    maps = [f for f in files('result_full') if re.match(r'[HV]\d{4}\.txt$', f) and int(f[1:5]) in want]
    bad = [f for f in maps if not os.path.exists('result_cont/' + f) or content('result_cont/' + f) != content('result_full/' + f)]
    nrec = (n + MORE) // DT_REC - n // DT_REC
    recs = [f for f in files('result_full') if os.path.dirname(f) in ('probes', 'fluxes')]
    for f in recs:                   # 続きの最初の行は、再開した時刻の値
        a, b = csv('result_cont/' + f), csv('result_full/' + f)
        if len(a) != nrec + 1 or a[1:] != b[-nrec:]:
            bad.append(f)
    judge(len(maps) == 2 * len(want) and len(recs) == 2 and not bad,
          '2b after the end of the first part: %d numbered maps and %d rows in each of %d records: %s'
          % (len(maps), nrec, len(recs), 'identical' if not bad else 'DIFFERENT: ' + ' '.join(bad[:5])))

    count, ok = [], True
    for f in ('H9999.txt', 'V9999.txt'):
        a, b, c = field('result_cut/' + f), field('result_cont/' + f), field('result_full/' + f)
        count += [sum(x > y for x, y in zip(a, b)), sum(x < y for x, y in zip(a, b))]
        ok = ok and [max(x, y) for x, y in zip(a, b)] == c
    judge(ok and count[1] > 0 and count[2] > 0,
          '2c the larger of the two parts %s the maxima of the uninterrupted run (the first part is larger in %d cells for '
          'the depth and %d for the speed, the second in %d and %d)'
          % ('gives' if ok else 'does NOT give', count[0], count[2], count[1], count[3]))


def check_left():
    """3. 前の計算への合図の残りと、保存しない計算"""
    os.makedirs('result_left')
    open('result_left/' + STOP, 'w').close()
    rc, lines, _ = run('left', config('param.txt', 'wrk_left.txt', dir_result="'result_left'", dir_save="'save_left'",
                                      f_state_save='0'), 'result_left', signal=True)
    n = ended(lines, 'result_left')
    told = lines.count('main: removed result_left/%s, left from before this run' % STOP)
    judge(told == 1 and n > (ROWS - 1) * 60, '3a an old signal is removed at the start (%d line), and the run goes on to step %d' % (told, n))
    told = lines.count('main: the state is not saved (f_state_save = 0), so this run cannot be continued')
    judge(rc == 0 and told == 1 and os.path.exists('result_left/H9999.txt') and not os.path.exists('save_left'),
          '3b without f_state_save: exit code %s, the maximum maps are written, no saved state (%d line)' % (rc, told))


def check_taken():
    """4. 合図のファイルの名前がふさがっているとき"""
    os.makedirs('wrk_taken')
    cases = (('taken_param', 'the settings file is called stop.txt', 'wrk_taken/' + STOP, {}, None),
             ('taken_note', 'a stop.txt with something in it is left', 'wrk_note.txt', {}, 'my notes\n'),
             ('taken_log', "fn_log = 'stop.txt'", 'wrk_log.txt', {'fn_log': "'%s'" % STOP}, None))
    for name, label, path, changes, note in cases:
        d = 'result_' + name
        if note:
            os.makedirs(d)
            with open(d + '/' + STOP, 'w') as f:
                f.write(note)
        rc, lines, _ = run(name, config('param.txt', path, dir_result="'%s'" % d, dir_save="'save_%s'" % name, **changes),
                           d, starts=False)
        told = sum(ln.startswith('ERROR: main: the name %s/%s is taken, but a file of this name ends the run' % (d, STOP))
                   for ln in lines)
        trace = any('Backtrace' in ln for ln in lines)       # 呼び出しの一覧は、利用者には読めない
        kept = not note or (os.path.exists(d + '/' + STOP) and content(d + '/' + STOP) == note.encode())
        judge(rc == 1 and told == 1 and not trace and kept and not os.path.exists(d + '/H0000.txt'),
              '4  %s: exit code %s, %d message(s)%s, nothing computed%s'
              % (label, rc, told, ' and a BACKTRACE' if trace else '',
                 '' if not note else ', the file is kept' if kept else ', the file is LOST'))


def check_nest():
    """5. ネスト"""
    def grids(tag, **changes):
        for g in ('root', 'child'):
            config('param_%s.txt' % g, 'wrk_%s_%s.txt' % (g, tag), dir_result="'result_%s_%s'" % (g, tag),
                   dir_save="'save_%s_%s'" % (g, tag), **changes)
        with open('nest.txt', encoding='utf-8') as f:
            text = f.read()
        with open('wrk_nest_%s.txt' % tag, 'w', encoding='utf-8') as f:
            f.write(re.sub(r'param_(root|child)\.txt', r'wrk_\1_%s.txt' % tag, text))
        return config('wrk_root_%s.txt' % tag, 'wrk_root_%s.txt' % tag, fn_nest="'wrk_nest_%s.txt'" % tag)

    rc, lines, lag = run('nest_cut', grids('cut'), 'result_root_cut', signal=True)
    n = ended(lines, 'result_root_cut')
    judge(rc == 0 and n > 0, '5a nested grids: the signal of the parent ends the run at step %d (%s), %.1f s later: exit code %s'
          % (n, ctime(n * DT), lag, rc))
    if rc != 0 or n == 0:
        return
    rc, _, _ = run('nest_tt', grids('tt', tt='%.1f' % (n * DT)), 'result_root_tt')
    for g, label in (('root', 'parent'), ('child', 'child ')):
        ok1, text1 = compare('result_%s_cut' % g, 'result_%s_tt' % g, 10)
        ok2, text2 = compare('save_%s_cut' % g, 'save_%s_tt' % g, 3)
        judge(rc == 0 and ok1 and ok2, '5b %s against the run with tt = %.0f s: results %s; saved state %s' % (label, n * DT, text1, text2))


def main():
    for d in os.listdir('.'):
        if d.startswith(('result_', 'save_', 'wrk_')) or d == 'logs':
            shutil.rmtree(d) if os.path.isdir(d) else os.remove(d)
    os.makedirs('logs')
    n = check_cut()
    if n > 0:
        check_continued(n)
    check_left()
    check_taken()
    check_nest()
    how = 'main: to end this run early and keep the maximum maps: touch '
    good = [name for name, lines, stop in started if sum(how in ln for ln in lines) == 1 and how + stop in lines
            and lines[lines.index(how + stop) + 1].startswith('time, progress')]
    judge(len(good) == len(started), '6  the line that says how to end the run stands once, right above the table, in %d of %d runs'
          % (len(good), len(started)))
    if nbad:
        print('stopfile: %d item(s) FAILED (see logs/)' % nbad)
        return 1
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1].startswith('-'):
        print(USAGE)
        sys.exit(2)
    COMMAND = sys.argv[1:]
    sys.exit(main())
