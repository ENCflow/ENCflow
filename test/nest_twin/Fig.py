#!/usr/bin/env python3
"""test/nest_twin の図: 2 つのケースを 1 つのプロセスで交互に進めた結果と、単独で回した結果の比較。

  python3 Fig.py        → figs/setup.webp(配置と比べ方)・figs/result.webp(比べた量)
  python3 Fig.py en     → en/figs/ に英語ラベル版

配置図は入力(param_wave.txt・param_chichibu.txt と ../chichibu/data_chichibu_500m の流域マスク・河道・地盤高)から
描く。wave の初期水位は src/user_initial.f90 の wave_hump(半径 15 m の円形コサイン、高さ 1 m)を同じ式で描く。
結果図は ./Run.sh の結果(single_<c>/ = encflow の単独実行、result_<c>/ = twin の交互実行)を読み、Log.txt の
時系列を重ね、結果ディレクトリのファイルをバイトごとに比べる(Run.sh の diff -rq と同じ範囲)。
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402

CASES = ('wave', 'chichibu')        # Run_twin.sh の cases(twin に渡す並び順)
HUMP_L, HUMP_H = 30.0, 0.5          # src/user_initial.f90 の initial_wave_hump の ll・hh


def nml(path):
    """param*.txt の「名前 = 値」(コメント行と行末の ! 以降を除く。後の代入が勝つ)。"""
    d = {}
    for ln in open(path, encoding='utf-8'):
        s = ln.split('!', 1)[0].strip()
        m = re.match(r'([A-Za-z_][\w%]*(?:\([^)]*\))?)\s*=\s*(.+)$', s)
        if m:
            d[m.group(1).replace(' ', '')] = m.group(2).strip().strip('"\'')
    return d


def seconds(text):
    """'12.5 sec'・'1 hour'・'10 min' を秒に。"""
    v, u = text.split()
    return float(v) * {'sec': 1, 'min': 60, 'hour': 3600}[u]


def ints(text):
    return [int(v) for v in text.replace(',', ' ').split()]


def wave_conf():
    p = nml(os.path.join(HERE, 'param_wave.txt'))
    c = dict(nx=int(p['nx']), ny=int(p['ny']), lx=float(p['lx']), ly=float(p['ly']), h0=float(p['h0']),
             dt=float(p['dt']), tt=float(p['tt']), dt_file=float(p['dt_file']))
    c['dx'] = c['lx'] / c['nx']
    c['steps'] = int(round(c['tt'] / c['dt']))
    return c


def chichibu_conf():
    p = nml(os.path.join(HERE, 'param_chichibu.txt'))
    c = dict(nx=int(p['nx']), ny=int(p['ny']), dx=float(p['dx']), dt=seconds(p['dt_c']), tt=seconds(p['tt_c']),
             dt_file=seconds(p['dt_file_c']), data=os.path.normpath(os.path.join(HERE, p['dir_data'])),
             fn_z=p['fn_z'], fn_rw=p['fn_rw'], fn_mask=p['fn_mask'])
    c['steps'] = int(round(c['tt'] / c['dt']))
    c['probes'] = [ints(v) for k, v in sorted(p.items()) if k.startswith('pbxy(')]
    c['fluxes'] = [ints(v) for k, v in sorted(p.items()) if k.startswith('flxy(')]
    c['prval'] = [ints(v) for k, v in sorted(p.items(), key=lambda kv: kv[0]) if k.startswith('prval(')]
    return c


def grid_file(c, name):
    a = np.array(open(os.path.join(c['data'], name)).read().split(), float)
    return a.reshape(c['ny'], c['nx'])


def hump(c):
    """wave_hump の初期水深(セル中心。user_initial.f90 と同じ式。中心は lx/2, lx/2)。"""
    x = (np.arange(c['nx']) + 0.5) * c['dx']
    xx, yy = np.meshgrid(x - c['lx'] / 2, x - c['lx'] / 2)
    rr = np.hypot(xx, yy)
    eta = np.where(rr < HUMP_L / 2, HUMP_H * np.cos(rr / HUMP_L * 2 * np.pi) + HUMP_H, 0.0)
    return x, c['h0'] + eta


def setup():
    w, ch = wave_conf(), chichibu_conf()
    fig = F.plt.figure(figsize=(11.0, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.92], width_ratios=[0.78, 1.22], hspace=0.34, wspace=0.30)
    ax = fig.add_subplot(gs[0, 0])
    bx = fig.add_subplot(gs[0, 1])
    cx = fig.add_subplot(gs[1, :])

    # (a) wave: 閉じた水槽の中央の水の山
    x, h = hump(w)
    im = ax.imshow(h, origin='lower', extent=(0, w['lx'], 0, w['ly']), cmap='Blues', vmin=0.6, vmax=2.1,
                   interpolation='nearest')
    ax.contour(x, x, h, levels=[1.25, 1.5, 1.75], colors=[F.TEXT2], linewidths=0.5)
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color(F.WALL)
        s.set_linewidth(2.0)
    F.dim(ax, (w['lx'] / 2, w['ly'] / 2), (w['lx'] / 2 + HUMP_L / 2, w['ly'] / 2), T('15 m', '15 m'), offset=(0, 4))
    F.label(ax, 50, 8, T('4 辺とも壁', 'walls on all four sides'), ha='center', va='center')
    F.label(ax, 50, 88, T('h₀ = %.0f m の静水' % w['h0'], 'still water h₀ = %.0f m' % w['h0']), ha='center', va='center')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(a) wave: %d × %d、Δx = %.3f m' % (w['nx'], w['ny'], w['dx']),
                   '(a) wave: %d × %d, Δx = %.3f m' % (w['nx'], w['ny'], w['dx'])))
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.02)
    cb.set_label(T('初期水深 h (m)', 'initial depth h (m)'))
    cb.outline.set_visible(False)

    # (b) chichibu 500 m: 流域マスク・地盤高・河道・プローブ・フラックス測線
    z = grid_file(ch, ch['fn_z'])
    mask = grid_file(ch, ch['fn_mask']) > 0
    rw = grid_file(ch, ch['fn_rw']) > 0
    ext = (0.5, ch['nx'] + 0.5, ch['ny'] + 0.5, 0.5)
    im2 = bx.imshow(np.where(mask, z, np.nan), extent=ext, cmap='Greys', vmin=0, vmax=2600, interpolation='nearest',
                    aspect='equal')
    jj, ii = np.where(rw & mask)
    hr, = bx.plot(ii + 1, jj + 1, ls='none', marker='s', ms=2.2, color=F.WATER_LINE, mew=0)
    bx.contour(np.arange(1, ch['nx'] + 1), np.arange(1, ch['ny'] + 1), mask.astype(float), levels=[0.5],
               colors=[F.WALL], linewidths=0.9)
    for k, (i, j) in enumerate(ch['probes'], 1):
        F.probe(bx, i, j)
        F.note(bx, i - 0.8, j + 0.6, 'P%d' % k, color=F.TEXT, ha='right', va='top')
    for k, (i1, j1, i2, j2) in enumerate(ch['fluxes'], 1):
        hf, = bx.plot([i1, i2], [j1, j2], color=F.SERIES[1], lw=1.6, solid_capstyle='butt', zorder=5)
        F.note(bx, i1 + 1.2, j2 - 0.6, 'F%d' % k, color=F.TEXT, va='bottom')
    bx.set_xlim(0.5, ch['nx'] + 0.5)
    bx.set_ylim(ch['ny'] + 7.5, 0.5)            # 下の 7 行は凡例の置き場
    bx.set_yticks(np.arange(10, ch['ny'] + 1, 10))
    bx.set_xlabel(T('列 i(東へ)', 'column i (east)'))
    bx.set_ylabel(T('行 j(南へ)', 'row j (south)'))
    rain = ' → '.join('%d' % v[1] for v in ch['prval'])
    tmin = ' · '.join('%d' % v[0] for v in ch['prval'])
    bx.set_title(T('(b) chichibu: %d × %d、Δx = %.0f m(流域マスクの内側だけ計算)' % (ch['nx'], ch['ny'], ch['dx']),
                   '(b) chichibu: %d × %d, Δx = %.0f m (only cells inside the basin mask)' % (ch['nx'], ch['ny'], ch['dx'])))
    F.label(bx, 3, 3, T('流域一様の雨 %s mm/h(%s 分の折れ線)\n流域の外縁は壁、初期は乾いた地表' % (rain, tmin),
                        'uniform rain %s mm/h (polyline at %s min)\nbasin edge: wall; dry at the start' % (rain, tmin)),
            ha='left', va='top')
    hp, = bx.plot([], [], ls='none', marker='o', ms=5, color=F.TEXT, mec='white')
    bx.legend([hr, hf, hp], [T('河道のセル', 'river cells'), T('F: 流量の測線', 'F: discharge lines'),
                             T('P: プローブ', 'P: probes')], loc='lower center', ncol=3, markerscale=1.8)
    cb2 = fig.colorbar(im2, ax=bx, fraction=0.025, pad=0.01)
    cb2.set_label(T('地盤高 (m)', 'elevation (m)'))
    cb2.outline.set_visible(False)

    # (c) 回す順序。単独 2 本と、twin の 1 プロセス(1 周に 1 ステップずつ、終わったインスタンスは飛ばす)
    n1, n2 = w['steps'], ch['steps']
    lanes = [(4.0, T('encflow param_wave.txt', 'encflow param_wave.txt'), 'single_wave/', F.SERIES[0], n1),
             (3.0, T('encflow param_chichibu.txt', 'encflow param_chichibu.txt'), 'single_chichibu/', F.SERIES[1], n2),
             (1.6, T('twin のインスタンス 1(wave)', 'twin instance 1 (wave)'), 'result_wave/', F.SERIES[0], n1),
             (0.8, T('twin のインスタンス 2(chichibu)', 'twin instance 2 (chichibu)'), 'result_chichibu/',
              F.SERIES[1], n2)]
    for y, name, out, col, n in lanes:
        F.rect(cx, 0, y - 0.22, n, 0.44, col, alpha=0.30)
        F.rect(cx, 0, y - 0.22, n, 0.44, 'none', ec=col, lw=1.0)
        F.label(cx, -6, y, name, ha='right', va='center')
        F.arrow(cx, (n + 2, y), (n + 22, y), color=F.TEXT2, lw=1.0)
        F.label(cx, n + 25, y, out, ha='left', va='center')
    F.rect(cx, -2, 0.25, n2 + 4, 1.9, 'none', ec=F.TEXT2, lw=0.8, ls=(0, (4, 3)))
    F.note(cx, n2 / 2, 2.2, T('1 つのプロセス(twin):  1 周 = select(1) → update → select(2) → update、'
                              '終わったインスタンスは飛ばす',
                              'one process (twin):  one round = select(1) → update → select(2) → update; '
                              'a finished instance is skipped'),
           ha='center', va='bottom', color=F.TEXT)
    F.note(cx, n1 / 2, 4.32, T('%d ステップ × Δt %.2f s = %.0f s' % (n1, w['dt'], w['tt']),
                                '%d steps × Δt %.2f s = %.0f s' % (n1, w['dt'], w['tt'])), ha='center', va='bottom')
    F.note(cx, n2 / 2, 3.32, T('%d ステップ × Δt %.1f s = %.0f 時間' % (n2, ch['dt'], ch['tt'] / 3600),
                                '%d steps × Δt %.1f s = %.0f hour' % (n2, ch['dt'], ch['tt'] / 3600)),
           ha='center', va='bottom')
    F.note(cx, n1 + 3, 1.25, T('wave は %d 周で終わり、\n以後は chichibu だけ' % n1,
                                'wave ends after %d rounds;\nthen chichibu alone' % n1), ha='left', va='center')
    # 比べ方
    for (ya, yb), c in (((4.0, 1.6), 0), ((3.0, 0.8), 1)):
        xb = n2 + 112 + 14 * c
        cx.plot([xb - 4, xb, xb, xb - 4], [ya, ya, yb, yb], color=F.TEXT2, lw=0.9)
    F.label(cx, n2 + 135, 2.4, T('diff -rq\n全ファイルが\nバイト一致で合格', 'diff -rq\nall files\nbyte-identical = pass'),
            ha='left', va='center')
    cx.set_xlim(-150, n2 + 205)
    cx.set_ylim(0.2, 4.8)
    cx.set_yticks([])
    cx.spines['left'].set_visible(False)
    cx.set_xticks(np.arange(0, n2 + 1, 50))
    cx.spines['bottom'].set_bounds(0, n2)
    cx.set_xlabel(T('ステップ数(twin では周の数)', 'step count (rounds in twin)'))
    cx.set_title(T('(c) 回す順序と比べ方(上 2 本 = 単独実行、下 2 本 = twin の交互実行)',
                   '(c) What is run and compared (top two = stand-alone runs, bottom two = alternating run in twin)'))
    F.save(fig, 'setup.webp')


def read_log(path):
    """Log.txt の行: 時刻 (s) と、progress・S・Runge・ex_flux・Cn_max・h_max・V_max・Q_max の 8 列(% は除く)。"""
    rows = []
    for ln in open(path):
        p = ln.split()
        if len(p) < 9 or ':' not in p[0]:
            continue
        hh, mm, ss = p[0].split(':')
        rows.append([int(hh) * 3600 + int(mm) * 60 + float(ss)] + [float(v.rstrip('%')) for v in p[1:9]])
    return np.array(rows)


def group(rel):
    """比べるファイルの組(図の 1 本の棒)。"""
    base = os.path.basename(rel)
    if '/' in rel:
        return rel.split('/')[0] + '/'
    m = re.match(r'([EH])\d{4}\.txt$', base)
    if m:
        return T('%s の場(%s0000〜)' % (m.group(1), m.group(1)), '%s fields (%s0000…)' % (m.group(1), m.group(1)))
    return base


def compare(c):
    """single_<c>/ と result_<c>/ の全ファイル: 組ごとの (ファイル数, バイト数, 違うバイト数, 欠け)。"""
    a, b = os.path.join(HERE, 'single_' + c), os.path.join(HERE, 'result_' + c)
    files = sorted(os.path.relpath(os.path.join(r, f), a) for r, _, fs in os.walk(a) for f in fs)
    other = sorted(os.path.relpath(os.path.join(r, f), b) for r, _, fs in os.walk(b) for f in fs)
    out = {}
    for rel in files:
        da = open(os.path.join(a, rel), 'rb').read()
        pb = os.path.join(b, rel)
        db = open(pb, 'rb').read() if os.path.exists(pb) else b''
        n = max(len(da), len(db))
        x = np.frombuffer(da.ljust(n, b'\0'), np.uint8)
        y = np.frombuffer(db.ljust(n, b'\0'), np.uint8)
        g = out.setdefault(group(rel), [0, 0, 0])
        g[0] += 1
        g[1] += len(da)
        g[2] += int(np.count_nonzero(x != y))
    return out, len(files), sorted(set(files) ^ set(other))


def result():
    fig = F.plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.15], hspace=0.42, wspace=0.24)
    axs = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    dx = fig.add_subplot(gs[1, :])

    # (a)(b) Log.txt の時系列: 単独(線)と交互(印)
    for ax, c, col, unit, scale, name, ttl in (
            (axs[0], 'wave', 6, 'm', 1.0, T('最大水深 h_max', 'largest depth h_max'),
             T('(a) wave: 最大水深(0.5 s ごと)', '(a) wave: largest depth (every 0.5 s)')),
            (axs[1], 'chichibu', 2, 'mm', 1000.0, T('領域平均の貯留高 S', 'domain-mean storage S'),
             T('(b) chichibu: 貯留高(10 分ごと)', '(b) chichibu: storage (every 10 min)'))):
        s = read_log(os.path.join(HERE, 'single_' + c, 'Log.txt'))
        r = read_log(os.path.join(HERE, 'result_' + c, 'Log.txt'))
        tu = 1.0 if c == 'wave' else 60.0
        ax.plot(s[:, 0] / tu, s[:, col] * scale, color=F.SERIES[0], lw=1.2, label=T('単独実行 single_%s/' % c,
                                                                                   'stand-alone single_%s/' % c))
        ax.plot(r[:, 0] / tu, r[:, col] * scale, ls='none', marker='o', ms=6, mfc='none', mec=F.SERIES[1], mew=1.2,
                label=T('交互実行 result_%s/' % c, 'alternating result_%s/' % c))
        d = np.max(np.abs(r[:, 1:] - s[:, 1:])) if r.shape == s.shape else np.nan
        F.note(ax, 0.97, 0.62 if c == 'wave' else 0.08,
               T('Log.txt の %d 行 × 8 列で\nmax |交互 − 単独| = %g' % (len(s), d),
                 '%d rows × 8 columns of Log.txt:\nmax |alternating − stand-alone| = %g' % (len(s), d)),
               transform=ax.transAxes, ha='right', va='bottom', color=F.TEXT)
        ax.set_xlabel(T('時刻 (s)', 'time (s)') if c == 'wave' else T('時刻 (分)', 'time (min)'))
        ax.set_ylabel('%s (%s)' % (name, unit))
        ax.set_title(ttl)
        ax.legend(loc='upper right' if c == 'wave' else 'upper left')
        F.grid(ax)

    # (c) ファイルの組ごとの比べたバイト数と、違ったバイト数
    rows, info = [], []
    for k, c in enumerate(CASES):
        g, nfile, odd = compare(c)
        info.append((c, nfile, sum(v[2] for v in g.values()), odd))
        for name, (nf, nb, nd) in g.items():
            rows.append((c, k, name, nf, nb, nd))
    y = np.arange(len(rows))[::-1]
    for yy, (c, k, name, nf, nb, nd) in zip(y, rows):
        dx.barh(yy, nb, height=0.62, color=F.SERIES[k], alpha=0.85, label=None)
        dx.text(nb * 1.15, yy, T('%d ファイル、違うバイト %d' % (nf, nd), '%d file%s, differing bytes %d'
                                 % (nf, '' if nf == 1 else 's', nd)),
                va='center', ha='left', fontsize=7.5, color=F.TEXT)
    dx.set_yticks(y)
    dx.set_yticklabels(['%s: %s' % (r[0], r[2]) for r in rows], fontsize=7.5)
    dx.set_xscale('log')
    dx.set_xlim(100, 3e9)
    dx.set_ylim(-0.7, len(rows) - 0.3)
    dx.set_xlabel(T('比べたバイト数(組ごとの合計。対数)', 'bytes compared (sum over the group, log scale)'))
    hand = [F.plt.Rectangle((0, 0), 1, 1, color=F.SERIES[k], alpha=0.85) for k in range(len(CASES))]
    dx.legend(hand, ['wave', 'chichibu'], loc='lower right')
    txt = ';  '.join(T('%s: %d ファイル、違うバイトの合計 %d' % (c, n, d), '%s: %d files, %d differing bytes in all' % (c, n, d))
                     for c, n, d, _ in info)
    dx.set_title(T('(c) single_<c>/ と result_<c>/ のバイトごとの比較(Run.sh の diff -rq と同じ範囲)  ',
                   '(c) Byte-by-byte comparison of single_<c>/ and result_<c>/ (the files diff -rq compares in Run.sh)  ')
                 + '\n' + txt, fontsize=9.5)
    F.grid(dx, axis='x')
    F.save(fig, 'result.webp')
    for c, n, d, odd in info:
        print('%s: %d files compared, %d differing bytes, files only on one side: %s' % (c, n, d, odd or 'none'))


def main():
    setup()
    if all(os.path.exists(os.path.join(HERE, p + c, 'Log.txt')) for c in CASES for p in ('single_', 'result_')):
        result()
    else:
        print('single_*/ and result_*/ are missing; run ./Run.sh first (only the setup figure was drawn)')


if __name__ == '__main__':
    main()
