"""Ranks, threads and cores: terms, binding cases, barrier waiting and diagnosis (Japanese / English).

Rebuild from the repository root:
    python3 docs/figs/make_guide_figs.py parallel_run

Sources of the cases and numbers (developer.md §152.5 and §35.38):
  Open MPI 4.1.6 with --report-bindings: np <= 2 binds each rank to one core; np = 3 and 4 are
  reported as not bound (socket binding on a one-socket machine). MPICH 4.2 (Hydra): no binding by
  default (taskset). Timings on a 4-core machine: test/fluvroute uni0 (9 x 60 cells) and test/wave
  (385 x 385 cells).
The time axes of the waiting figure are schematic. All marks are vector geometry; SVG text is
outlined, with no embedded bitmap or font.
"""
from io import StringIO
from pathlib import Path
import re

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.font_manager import FontProperties

from _schematic import drawing_style, text, line, arrow, INK, MUTED, RULE

DPI = 150
WIDTH = 1560
RANK = ['#3877aa', '#bd6338', '#568344', '#927322']
RANK_FILL = ['#e3edf8', '#fbe9dd', '#e6f1dd', '#f4eed6']
GOOD, WARN, BAD, NEUTRAL = '#426b34', '#9a5f0c', '#b23a2a', '#5f5e5a'
FILL = {GOOD: '#eef5e8', WARN: '#fbf1dd', BAD: '#f9e6e2', NEUTRAL: '#f1f0ec'}
PANEL = '#fbfbf9'

T = {
 'ja': {
  'terms': {
   'title': 'ランク数・スレッド数・コア数',
   'sub': '1 台の計算機(ノード)に 8 コアの例。4 ランク × 2 スレッドで、どのコアも 1 つのスレッドを実行する。',
   'node': 'ノード(計算機 1 台)', 'node_sub': 'メモリはノードの中で共有する',
   'socket': 'ソケット {s}(CPU)', 'core': 'コア {k}', 'rank': 'rank {r}',
   'legend': 'r = ランク、t = スレッド。色はランク。',
   'head': '用語',
   'items': [
    ('ノード', '1 台の計算機。メモリはノードの中で共有し、ノードどうしは MPI の通信でつなぐ。'),
    ('ソケット', 'CPU のパッケージ。1 つのソケットに複数のコアがある。'),
    ('コア', '計算を実行する単位。1 つのコアは同時に 1 つのスレッドを実行する(SMT のある CPU は、1 つのコアを 2 つの論理 CPU に見せる)。'),
    ('ランク', 'MPI のプロセス。数は mpirun -np で決める。ENCflow では各ランクが領域の帯(行のまとまり)を受け持つ。'),
    ('スレッド', 'ランクの中で OpenMP が立てる作業者。数は OMP_NUM_THREADS で決める。ランクの帯のループを分け合う。'),
   ],
   'rule_head': '規則',
   'rule': '1 ノードの ランク数 × スレッド数 ≤ コア数。この例は 4 × 2 = 8 ≤ 8。超えると、スレッドがコアを取り合う。',
  },
  'binding': {
   'title': 'コアへの割り当てとスレッド数  |  4 コアの計算機の 3 つの場合',
   'sub': '色はランク、r = ランク、t = スレッド。固定しないときにどのコアで動くかは OS が決める(図の配置は説明用)。',
   'machine': '4 コアの計算機', 'core': 'コア {k}', 'idle': '空き',
   'cases': [
    ('(a) ちょうどよい', 'OMP_NUM_THREADS=2\nmpirun -np 2 --bind-to none', '各コアに 1 スレッド', GOOD,
     '2 ランク × 2 スレッド = 4 = コア数。--bind-to none の代わりに、各ランクを 2 コアずつに固定してもよい'
     '(Open MPI 4: --map-by slot:PE=2 --bind-to core、MPICH: -bind-to core:2)。'),
    ('(b) 1 コアに押し込まれる', 'OMP_NUM_THREADS=2\nmpirun -np 2\n(Open MPI 4 の既定: 2 ランク以下は各ランクを 1 コアに固定)',
     '2 コアが空き、速くならない', WARN,
     '固定されたコアより多いスレッドは、そのコアを分け合う。遅くはならないが、スレッドを増やしても速くならない'
     '(9×60 セルの例: 1 スレッドで 5.5 秒、4 スレッドで 6.6 秒)。'),
    ('(c) スレッドが多すぎる', 'OMP_NUM_THREADS を設定しない\nmpirun -np 3\n(Open MPI 4 の既定: 3 ランク以上はソケットに固定 = ここでは全コア)',
     '12 スレッドが 4 コアを取り合う', BAD,
     '各ランクが、使えるコアの数(4)だけスレッドを立てる。小さな領域では数百倍遅くなり、止まったように見える'
     '(9×60 セルの例で約 380 倍)。MPICH の mpiexec(既定で固定しない)と --bind-to none では 2 ランクから起きる。'),
   ],
   'note': '確かめた環境: 4 コア・1 ソケットの Linux、Open MPI 4.1.6、MPICH 4.2、gfortran 13(libgomp)。'
           '既定の固定は MPI の実装と版で違うので、--report-bindings などで確かめる。',
  },
  'wait': {
   'title': 'スレッドが多すぎると止まったように遅くなるわけ  |  概念図',
   'sub': '横軸は時間(長さは目安)。並列区間の終わりでは、ランクのすべてのスレッドがそろうまで待つ。',
   'legend': ['計算', '待ち(CPU を使い続ける)', '区間の終わり'],
   'a': '(a) コアが足りている: 1 ランク × 4 スレッドが 4 コアで動く',
   'b': '(b) スレッドが多すぎる: 3 ランク × 4 スレッドが 4 コアを分け合う',
   'b_scale': '(b) の横軸は (a) よりずっと長い時間を表す',
   'lane': 'コア {k}',
   'a_note': '1 回の並列区間の計算は短い(小さな領域ではマイクロ秒程度)。先に終えたスレッドは CPU を使ったまま残りを待つが、すぐにそろう。',
   'slice': 'OS の割り当て 1 回(ミリ秒程度)',
   'arrive': 'r0 の 4 スレッドがそろう',
   'b_note': '待つスレッドがコアを使い続けるので、まだ計算していないスレッドは OS の順番を待つ。並列区間ごとにミリ秒単位の待ちが入り、'
             '並列区間は 1 ステップにいくつもあるので、1 ステップが数百倍に延びる。',
   'fix_head': '対策',
   'fix': 'ランク数 × スレッド数をコア数以下にする。避けられないときは、OMP_WAIT_POLICY=passive にすると、待つスレッドがすぐに'
          'コアを手放すので、遅れは小さくなる(9×60 セルの例で約 5 倍)。コアが足りているときに passive にすると、かえって遅くなる。',
  },
  'diagnose': {
   'title': '症状から見分ける  |  上から順に確かめる',
   'sub': 'どの段も、短い試し計算と、画面・top などの表示で確かめられる(手順は本文)。',
   'start': '計算が進まない・遅い',
   'yes': 'はい', 'no': 'いいえ',
   'q': [
    '画面の number of threads(1 ランクのスレッド数)× ランク数が、コア数(nproc)を超えている',
    'OMP_NUM_THREADS=1 にして、同じランク数で回すと、ずっと速く進む',
    'スレッドが 2 以上なのに、各プロセスの CPU 使用率が 100 % 前後で、スレッドを増やしても速くならない',
    '表示の間隔(dt_disp)を短くして回すと、表示が少しずつ進む',
    'CPU 使用率がほぼ 0 %',
    '数分おきに backtrace(gdb)を何回か取ると、どのランクも前の回と同じ MPI の関数(MPI_・PMPI_・ompi_ などで始まる名前)で待っている',
   ],
   'o': [
    (BAD, 'スレッドが多すぎる', 'OMP_NUM_THREADS を「コア数 ÷ ランク数」以下にする。'),
    (BAD, 'コアの取り合い', 'ほかの計算も同じコアを使っている(nproc が論理 CPU を数えている場合も)。スレッド数を下げる。'),
    (WARN, '1 コアに押し込まれている', 'mpirun --report-bindings で確かめ、--bind-to none か PE=N の固定にする。'),
    (GOOD, '設定は適正で、計算が重い', '領域の大きさ・時間刻み・ランク数を見直す。'),
    (NEUTRAL, '計算していない', '入出力(ディスクの空き、ネットワークのファイルシステム)やジョブの待ちを確かめる。'),
    (BAD, '通信の待ち合わせ違い(デッドロック)の疑い', 'ランク数・スレッド数と入力を添えて報告する。'),
   ],
   'last': (NEUTRAL, '計算は進んでいる', '止まる場所が変わるなら計算は進んでいる。1 回の backtrace では決めない。'),
  },
 },
 'en': {
  'terms': {
   'title': 'Ranks, threads and cores',
   'sub': 'Example: one machine (node) with 8 cores. Four ranks × two threads: every core runs one thread.',
   'node': 'Node (one machine)', 'node_sub': 'Memory is shared within the node',
   'socket': 'Socket {s} (CPU)', 'core': 'core {k}', 'rank': 'rank {r}',
   'legend': 'r = rank, t = thread. Color identifies the rank.',
   'head': 'Terms',
   'items': [
    ('Node', 'One machine. Memory is shared within a node; nodes are connected by MPI communication.'),
    ('Socket', 'A CPU package. One socket holds several cores.'),
    ('Core', 'The unit that executes computation. A core runs one thread at a time (on a CPU with SMT, one core appears as two logical CPUs).'),
    ('Rank', 'An MPI process. mpirun -np sets the count. In ENCflow each rank owns a band of rows of the domain.'),
    ('Thread', "A worker started by OpenMP inside a rank. OMP_NUM_THREADS sets the count. Threads share the loops over the rank's band."),
   ],
   'rule_head': 'Rule',
   'rule': 'Ranks × threads per node ≤ cores. Here 4 × 2 = 8 ≤ 8. Beyond that, threads compete for cores.',
  },
  'binding': {
   'title': 'Binding and thread count  |  three cases on a 4-core machine',
   'sub': 'Color identifies the rank; r = rank, t = thread. Without binding the OS decides which core runs a thread (placement is illustrative).',
   'machine': '4-core machine', 'core': 'core {k}', 'idle': 'idle',
   'cases': [
    ('(a) Balanced', 'OMP_NUM_THREADS=2\nmpirun -np 2 --bind-to none', 'One thread per core', GOOD,
     '2 ranks × 2 threads = 4 = cores. Instead of --bind-to none, each rank may be bound to two cores '
     '(Open MPI 4: --map-by slot:PE=2 --bind-to core; MPICH: -bind-to core:2).'),
    ('(b) Squeezed onto one core', 'OMP_NUM_THREADS=2\nmpirun -np 2\n(Open MPI 4 default for 2 ranks or fewer: one core per rank)',
     'Two cores idle; no speed-up', WARN,
     'Threads beyond the bound cores share them. The run is not slower, but more threads do not make it faster '
     '(9 × 60 cell example: 5.5 s with 1 thread, 6.6 s with 4).'),
    ('(c) Too many threads', 'OMP_NUM_THREADS not set\nmpirun -np 3\n(Open MPI 4 default for 3 ranks or more: bound to the socket = all cores here)',
     '12 threads compete for 4 cores', BAD,
     'Each rank starts as many threads as the cores it may use (4). A small domain becomes hundreds of times slower '
     "and looks stopped (about 380 times for the 9 × 60 cell example). With MPICH's mpiexec (no binding by default) "
     'and with --bind-to none, this starts at 2 ranks.'),
   ],
   'note': 'Checked on: 4-core, one-socket Linux; Open MPI 4.1.6; MPICH 4.2; gfortran 13 (libgomp). '
           'Default binding differs between MPI implementations and versions; check it with --report-bindings or similar.',
  },
  'wait': {
   'title': 'Why too many threads look like a hang  |  concept',
   'sub': 'Time runs to the right (durations are indicative). At the end of a parallel region, all threads of a rank wait until every one has arrived.',
   'legend': ['compute', 'wait (keeps using the CPU)', 'end of region'],
   'a': '(a) Enough cores: 1 rank × 4 threads on 4 cores',
   'b': '(b) Too many threads: 3 ranks × 4 threads share 4 cores',
   'b_scale': 'The time axis of (b) spans a much longer time than that of (a)',
   'lane': 'core {k}',
   'a_note': 'The computation in one parallel region is short (microseconds for a small domain). '
             'Threads that finish first wait while still using the CPU, but all arrive soon.',
   'slice': 'one OS time slice (milliseconds)',
   'arrive': 'all 4 threads of r0 have arrived',
   'b_note': 'Waiting threads keep their cores busy, so a thread that has not computed yet waits for its turn from the OS. '
             'Every parallel region gains a wait of milliseconds, and a step has many regions, so a step becomes hundreds of times longer.',
   'fix_head': 'Remedy',
   'fix': 'Keep ranks × threads at or below the number of cores. If that cannot be avoided, OMP_WAIT_POLICY=passive makes '
          'waiting threads release their cores at once, so the slowdown shrinks (about 5 times for the 9 × 60 cell example). '
          'With enough cores, passive makes the run slower.',
  },
  'diagnose': {
   'title': 'Telling the causes apart  |  check from the top',
   'sub': 'Each step needs only a short trial run and what the screen or top shows (see the text for the commands).',
   'start': 'The run does not advance or is slow',
   'yes': 'yes', 'no': 'no',
   'q': [
    'number of threads on the screen (threads per rank) × ranks exceeds the number of cores (nproc)',
    'With OMP_NUM_THREADS=1 and the same number of ranks, the run advances much faster',
    'With 2 or more threads, each process stays near 100 % CPU, and more threads do not make it faster',
    'With a shorter display interval (dt_disp), the display advances, if slowly',
    'CPU usage is near 0 %',
    'In backtraces (gdb) taken a few minutes apart, every rank waits in the same MPI function as the time before '
    '(names starting with MPI_, PMPI_, ompi_ and so on)',
   ],
   'o': [
    (BAD, 'Too many threads', 'Set OMP_NUM_THREADS to at most cores ÷ ranks.'),
    (BAD, 'Competing for cores', 'Other computations use the same cores (or nproc counts logical CPUs). Lower the thread count.'),
    (WARN, 'Squeezed onto one core', 'Check with mpirun --report-bindings; use --bind-to none or binding with PE=N.'),
    (GOOD, 'Settings are fine; the computation is heavy', 'Review the domain size, the time step and the rank count.'),
    (NEUTRAL, 'Not computing', 'Check input and output (free disk space, network file systems) and waits in the job system.'),
    (BAD, 'Suspected communication mismatch (deadlock)', 'Report it with the rank and thread counts and the input.'),
   ],
   'last': (NEUTRAL, 'The computation advances', 'If the location changes, the computation advances. Do not decide from one backtrace.'),
  },
 },
}



OPEN_CH = '(([「『“'
CLOSE_CH = ')）]」』”。、,.;:'
TOKEN = re.compile(r"-{0,2}[A-Za-z0-9_][A-Za-z0-9_.:=/+'-]*|\s+|.")


def wrapx(ax, s, width, size, weight='normal'):
    """Wrap by measured width. Option names such as --map-by stay whole; a line never starts with a
    closing bracket or punctuation and never ends with an opening bracket. Explicit breaks are kept."""
    renderer = ax.figure.canvas.get_renderer()
    px = abs(ax.transData.transform((width, 0))[0] - ax.transData.transform((0, 0))[0])
    fp = FontProperties(family=matplotlib.rcParams['font.family'], size=size, weight=weight)

    def wide(t):
        return renderer.get_text_width_height_descent(t, fp, False)[0] > px
    out = []
    for para in s.split('\n'):
        cur = ''
        for tok in TOKEN.findall(para):
            if cur.strip() and tok not in CLOSE_CH and wide(cur + tok):
                carry = ''
                if cur[-1] in OPEN_CH:
                    carry, cur = cur[-1], cur[:-1]
                out.append(cur.rstrip())
                cur = carry + tok.lstrip()
            else:
                cur += tok
        out.append(cur.rstrip())
    return '\n'.join(out)


def block(ax, x, y, s, width, size=8.3, color=INK, weight='normal'):
    return text(ax, x, y, wrapx(ax, s, width, size, weight), size=size, color=color, weight=weight)

def rect(ax, x, y, w, h, fill='white', edge=RULE, lw=.9, hatch=None, z=2):
    p = Rectangle((x, y), w, h, facecolor=fill, edgecolor=edge, linewidth=lw, hatch=hatch, zorder=z)
    ax.add_patch(p)
    return p


def canvas(height):
    fig = plt.figure(figsize=(WIDTH / DPI, height / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, WIDTH), ylim=(height, 0))
    ax.axis('off')
    return fig, ax


def header(ax, t):
    text(ax, 35, 22, t['title'], size=12, weight='bold')
    block(ax, 35, 60, t['sub'], 1490, size=8.8, color=MUTED)


def token(ax, x, y, w, h, r, t, size=8.6):
    rect(ax, x, y, w, h, RANK_FILL[r], RANK[r], 1.0, z=4)
    text(ax, x + w / 2, y + h / 2, f'r{r} t{t}', size=size, ha='center', va='center', color=RANK[r], weight='bold')


def build_terms(lang):
    t = T[lang]['terms']
    fig, ax = canvas(740)
    header(ax, t)
    rect(ax, 35, 110, 735, 495, PANEL, INK, 1.1, z=1)
    text(ax, 55, 122, t['node'], size=9.6, weight='bold')
    text(ax, 55, 152, t['node_sub'], size=8.4, color=MUTED)
    for s, sx in enumerate((55, 415)):
        rect(ax, sx, 195, 345, 390, 'white', MUTED, .9)
        text(ax, sx + 15, 205, t['socket'].format(s=s), size=8.8, weight='bold')
        for i in range(4):
            k = 4 * s + i
            r, th = divmod(k, 2)
            cx = sx + 15 + i * 82
            rect(ax, cx, 240, 70, 280, '#f4f3ee', RULE, .9, z=3)
            text(ax, cx + 35, 248, t['core'].format(k=k), size=7.9, ha='center', color=MUTED)
            rect(ax, cx + 8, 290, 54, 210, RANK_FILL[r], RANK[r], 1.0, z=4)
            text(ax, cx + 35, 340, f'r{r}', size=10, ha='center', va='center', color=RANK[r], weight='bold')
            text(ax, cx + 35, 380, f't{th}', size=10, ha='center', va='center', color=RANK[r], weight='bold')
        for j in range(2):
            r = 2 * s + j
            x1 = sx + 15 + 2 * j * 82
            x2 = x1 + 82 + 70
            line(ax, [(x1, 528), (x1, 536), (x2, 536), (x2, 528)], RANK[r], 1.2)
            text(ax, (x1 + x2) / 2, 543, t['rank'].format(r=r), size=8.4, ha='center', color=RANK[r], weight='bold')
    text(ax, 35, 618, t['legend'], size=8.4, color=MUTED)
    text(ax, 810, 110, t['head'], size=10.5, weight='bold')
    for i, (term, desc) in enumerate(t['items']):
        y = 152 + i * 92
        text(ax, 810, y, term, size=9.4, weight='bold')
        block(ax, 915, y, desc, 610, size=8.6)
    rect(ax, 35, 655, 1490, 62, FILL[GOOD], RULE, .9, z=1)
    text(ax, 55, 672, t['rule_head'], size=10, weight='bold', color=GOOD)
    block(ax, 150, 673, t['rule'], 1355, size=9.2)
    return fig


def build_binding(lang):
    t = T[lang]['binding']
    fig, ax = canvas(800)
    header(ax, t)
    layouts = [
        [[(0, 0)], [(0, 1)], [(1, 0)], [(1, 1)]],
        [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [], []],
        [[(r, k) for r in range(3)] for k in range(4)],
    ]
    for c, (head, cmd, verdict, vcol, note) in enumerate(t['cases']):
        x0 = 35 + c * 513
        text(ax, x0, 112, head, size=10.2, weight='bold')
        block(ax, x0, 148, cmd, 465, size=8.2, color=MUTED)
        rect(ax, x0, 262, 465, 270, PANEL, INK, 1.0, z=1)
        text(ax, x0 + 12, 270, t['machine'], size=7.9, color=MUTED)
        for k in range(4):
            cx = x0 + 12 + k * 113
            bound = c == 1 and k < 2
            rect(ax, cx, 298, 100, 222, '#f4f3ee', RANK[k] if bound else RULE, 2.0 if bound else .9, z=3)
            text(ax, cx + 50, 306, t['core'].format(k=k), size=8.0, ha='center', color=MUTED)
            cell = layouts[c][k]
            if not cell:
                text(ax, cx + 50, 410, t['idle'], size=8.6, ha='center', va='center', color=MUTED)
            for n, (r, th) in enumerate(cell):
                token(ax, cx + 8, 334 + n * 58, 84, 48, r, th)
        text(ax, x0, 548, verdict, size=9.4, weight='bold', color=vcol)
        block(ax, x0, 584, note, 465, size=8.2)
    block(ax, 35, 728, t['note'], 1490, size=8.2, color=MUTED)
    return fig


def build_wait(lang):
    t = T[lang]['wait']
    fig, ax = canvas(945)
    header(ax, t)
    x0, x1 = 160, 1520
    # Legend
    lx = 860
    rect(ax, lx, 112, 26, 16, RANK[0], RANK[0], .8, z=4)
    text(ax, lx + 34, 111, t['legend'][0], size=8.2)
    rect(ax, lx + 130, 112, 26, 16, RANK_FILL[0], RANK[0], .6, hatch='////', z=4)
    text(ax, lx + 164, 111, t['legend'][1], size=8.2)
    line(ax, [(lx + 430, 108), (lx + 430, 132)], INK, 1.1, ls='--')
    text(ax, lx + 440, 111, t['legend'][2], size=8.2)
    # (a) enough cores: many short regions
    text(ax, 35, 150, t['a'], size=10, weight='bold')
    ya = [192 + 38 * k for k in range(4)]
    rw = (x1 - x0) / 13
    for k, y in enumerate(ya):
        text(ax, 35, y + 14, t['lane'].format(k=k), size=8.2, va='center', color=MUTED)
    for m in range(13):
        xs = x0 + m * rw
        for k, y in enumerate(ya):
            cl = 38 + ((k * 7 + m * 13) % 5) * 9
            rect(ax, xs, y, cl, 28, RANK[0], RANK[0], .6, z=4)
            rect(ax, xs + cl, y, rw - 10 - cl, 28, RANK_FILL[0], RANK[0], .5, hatch='////', z=4)
        line(ax, [(xs + rw - 5, ya[0] - 5), (xs + rw - 5, ya[-1] + 33)], INK, .9, ls='--')
    block(ax, 35, 352, t['a_note'], 1490, size=8.5)
    # (b) too many threads: time slices shared by three ranks
    text(ax, 35, 425, t['b'], size=10, weight='bold')
    text(ax, 1525, 428, t['b_scale'], size=8.2, ha='right', color=MUTED)
    yb = [520 + 56 * k for k in range(4)]
    S = (x1 - x0) / 6
    for k, y in enumerate(yb):
        text(ax, 35, y + 23, t['lane'].format(k=k), size=8.2, va='center', color=MUTED)
    line(ax, [(x0 + 2, 500), (x0 + 2, 492), (x0 + S - 2, 492), (x0 + S - 2, 500)], MUTED, 1.0)
    text(ax, x0 + 2, 466, t['slice'], size=8.2, color=MUTED)
    for s in range(6):
        for k, y in enumerate(yb):
            r = (k + s) % 3
            xs = x0 + s * S + 2
            rect(ax, xs, y, 16, 46, RANK[r], RANK[r], .6, z=4)
            rect(ax, xs + 16, y, S - 20, 46, RANK_FILL[r], RANK[r], .5, hatch='////', z=4)
            text(ax, xs + 26, y + 23, f'r{r} t{k}', size=8.2, va='center', color=RANK[r], weight='bold',
                 bbox=dict(facecolor='white', edgecolor='none', pad=1.2))
    for s in (2, 5):
        xm = x0 + s * S + 2 + 16
        line(ax, [(xm, 506), (xm, yb[-1] + 54)], RANK[0], 1.7, z=8)
        if s == 5:
            text(ax, xm - 6, 470, t['arrive'], size=8.2, color=RANK[0], weight='bold', ha='right')
        else:
            text(ax, xm + 6, 470, t['arrive'], size=8.2, color=RANK[0], weight='bold')
    block(ax, 35, 755, t['b_note'], 1490, size=8.5)
    rect(ax, 35, 835, 1490, 92, FILL[GOOD], RULE, .9, z=1)
    text(ax, 55, 849, t['fix_head'], size=10, weight='bold', color=GOOD)
    block(ax, 150, 850, t['fix'], 1355, size=8.8)
    return fig


def build_diagnose(lang):
    t = T[lang]['diagnose']
    fig, ax = canvas(1110)
    header(ax, t)
    qx, qw, ox, ow, h, step = 35, 870, 975, 550, 100, 132
    cx = qx + qw / 2
    rect(ax, cx - 230, 102, 460, 48, '#f4f3ee', INK, 1.1, z=3)
    text(ax, cx, 126, t['start'], size=10, ha='center', va='center', weight='bold')
    arrow(ax, [(cx, 150), (cx, 176)], INK, lw=1.2, size=9)
    for k, q in enumerate(t['q']):
        y = 176 + k * step
        rect(ax, qx, y, qw, h, PANEL, INK, 1.0, z=3)
        ax.add_patch(Circle((qx + 28, y + h / 2), 16, facecolor=INK, edgecolor='none', zorder=5))
        text(ax, qx + 28, y + h / 2, str(k + 1), size=9.5, ha='center', va='center', color='white', weight='bold')
        block(ax, qx + 58, y + 16, q, qw - 75, size=9)
        col, head, body = t['o'][k]
        rect(ax, ox, y, ow, h, FILL[col], col, 1.0, z=3)
        rect(ax, ox, y, 9, h, col, col, .5, z=4)
        block(ax, ox + 24, y + 12, head, ow - 36, size=9.2, color=col, weight='bold')
        block(ax, ox + 24, y + 44, body, ow - 36, size=8.4)
        arrow(ax, [(qx + qw, y + h / 2), (ox, y + h / 2)], INK, lw=1.2, size=9)
        text(ax, (qx + qw + ox) / 2, y + h / 2 - 8, t['yes'], size=8.4, ha='center', va='bottom', weight='bold')
        arrow(ax, [(cx, y + h), (cx, y + step)], INK, lw=1.2, size=9)
        text(ax, cx + 12, y + h + 16, t['no'], size=8.4, va='center', weight='bold', color=MUTED)
    y = 176 + len(t['q']) * step
    col, head, body = t['last']
    rect(ax, qx, y, qw, 88, FILL[col], col, 1.0, z=3)
    rect(ax, qx, y, 9, 88, col, col, .5, z=4)
    block(ax, qx + 24, y + 12, head, qw - 40, size=9.2, color=col, weight='bold')
    block(ax, qx + 24, y + 44, body, qw - 40, size=8.4)
    return fig


BUILDERS = {
    'parallel_run_terms': build_terms,
    'parallel_run_binding': build_binding,
    'parallel_run_wait': build_wait,
    'parallel_run_diagnose': build_diagnose,
}


def export(fig, stem, lang):
    dest = Path(__file__).resolve().parents[1] / (stem + ('' if lang == 'ja' else '_en'))
    fig.savefig(dest.with_suffix('.png'), dpi=DPI)
    svg = StringIO()
    fig.savefig(svg, format='svg', metadata={'Date': None})
    content = '\n'.join(s.rstrip() for s in svg.getvalue().splitlines()) + '\n'
    dest.with_suffix('.svg').write_text(content, encoding='utf-8', newline='\n')
    plt.close(fig)
    return str(dest.with_suffix('.png'))


def draw(lang):
    if lang not in T:
        raise ValueError('lang must be ja or en')
    with drawing_style():
        for stem, builder in BUILDERS.items():
            result = export(builder(lang), stem, lang)
    return result
