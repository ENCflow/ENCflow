#!/usr/bin/env python3
"""test/lake の検定: 湖沼の湖面のラスタ指定・自動の線形 HV・水位固定湖沼・湖水位の地下水頭強制(dam_gw)と、
その保存・再開(developer.md §22.1)。

  python3 Check_lake.py chain   [結果(既定 result_chain)]
  python3 Check_lake.py closed  [結果(既定 result_closed)]
  python3 Check_lake.py restart [通し計算(既定 result_chain)] [再開側(既定 result_rt2)] [保存の時刻 s(既定 21600)]
  python3 Check_lake.py         (3 つとも既定で)

パラメータは param_chain.txt・param_closed.txt と湖沼番号ラスタ(data_lake/lakes.txt)から読む。

chain(構成 1): 水位固定の湖 1(水位 H1)・貯留の湖 2・水位固定の湖 3(水位 H3)が南北いっぱいの帯で、帯水層
(底 b、透水係数 K)でつながる。湖面セルの地下水頭は地下水の周期ごとに湖水位にそろえられる(dam_gw = 1)。定常では、
帯水層の区間ごとに飽和帯厚 h = H − b の 2 乗が距離に比例し(Dupuit)、湖 2 は入る量と出る量が釣り合う水位になる:

  Q = K (h1² − h3²) W / (2 (L1 + L2))、 h2² = (L2 h1² + L1 h3²) / (L1 + L2)

W は湖の南北の幅、L1 は湖 1 の東の列と湖 2 の西の列の中心の距離、L2 は湖 2 の東の列と湖 3 の西の列の中心の距離。
側方流の差分の流束は K (h_c + h_n)/2 · (h_c − h_n)/Δs = K (h_c² − h_n²)/(2 Δs)(底が平らで、界面の厚さは両セルの
平均)なので、離散の定常解も格子点でこの放物線になる(壁沿いの通水能は f_gw_opening = 1 で内部と同じ)。
  - 記録の全行: 水位固定の湖は H = 固定水位・V = 0・放流 0。貯留の湖は H = hmin + V/A(A = 湖面のセル数 × セル面積。
    自動の線形 HV)・放流 0。湧き出しのある湖の Qin は t > 0 で湧き出しの流量、ほかの湖の Qin は 0
  - 最後の行(定常): 湖 1 の Qgw = Q、湖 3 の Qgw = −Q、湖 2 の Qgw = 0、湖 2 の水位 = b + h2
  - 最後の分布(Hg9998): 帯水層の全セルの地下水頭が放物線に 1e-5 m で一致
closed(構成 2): 3 つの湖とも貯留の湖で、湧き出しも放流もない閉じた系。
  - 記録の全行: H = hmin + V/A、Qin・放流 0
  - 全水量: Log.txt の S_total が全行で初めの値に一致(1e-11 m)し、初めの値は設定の水量(湖の貯水量 + 地下の貯留)
    から計算した値に一致
  - 最後(そろう水位): 全水量 = Σ A_n (H − hmin_n) + Sy (H − b) A_all を満たす 1 つの水位 H_eq に、3 つの湖の水位
    (1e-4 m)と全セルの地下水頭(1e-5 m)がそろう
restart: 保存の時刻より後の、湖の記録の全行・Log.txt の全行・分布(0000 と 9999 を除く)が通し計算とバイト一致し、
再開側の 0000(保存時刻の状態)が通し計算の保存時刻の分布と一致する。
CSV の H は小数 4 桁、V は有効 8 桁で書かれるので、H = hmin + V/A の許容は 6e-5 m。分布は bil(float32)で読む。
CI のランナーで回すので標準ライブラリだけで書く(developer.md §10)。
"""
import math
import os
import re
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §4.7)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_lake.py: checks of test/lake: lake surfaces given by a raster, the automatic linear H-V relation,
fixed-level lakes, groundwater heads forced by the lake level (dam_gw) and their save and restart (developer.md §22.1)

  python3 Check_lake.py chain   [result (default result_chain)]
  python3 Check_lake.py closed  [result (default result_closed)]
  python3 Check_lake.py restart [straight run (default result_chain)] [restarted run (default result_rt2)] [save time s (default 21600)]
  python3 Check_lake.py         (all three with the defaults)
"""

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_ROW = 6e-5       # H = hmin + V/A・固定水位 (m)。H の表示の最終桁の半分 + V の丸め
TOL_RATE = 5e-5      # 流量の表示(小数 4 桁)の最終桁の半分 (m3/s)
TOL_Q = 1e-4         # 定常の浸出量 (m3/s)
TOL_H = 1e-4         # 湖の水位の定常値・そろう水位 (m)
TOL_HEAD = 1e-5      # 地下水頭の分布 (m)
TOL_S = 1e-11        # 全水量 S_total (m)
nfail = 0


def check(ok, msg):
    global nfail
    print(("  ok   " if ok else "  FAIL ") + msg)
    nfail += not ok


def namelist(path):
    """param の「名前 = 値」を辞書にする(注釈を除く。配列の要素は名前に添字を含める)。"""
    vals = {}
    for line in open(path, encoding='utf-8'):
        line = line.split('!')[0].strip()
        m = re.match(r"(\w+(?:\([^)]*\))?)\s*=\s*(.+)$", line)
        if m:
            vals[m.group(1).replace(' ', '')] = m.group(2).strip().strip("'")
    return vals


def raster(path):
    with open(path, encoding='utf-8') as f:
        return [[float(v) for v in line.split()] for line in f if line.strip()]


def read_bil(path, nx, ny):
    with open(path, 'rb') as f:
        v = struct.unpack('<%df' % (nx * ny), f.read())
    return [v[j * nx:(j + 1) * nx] for j in range(ny)]


def read_csv(path):
    """湖の記録: (t 分, H, V, Qin, Qout, Qspill, Qgw, 行の文字列) の並び。"""
    rows = []
    for line in open(path):
        if line.startswith('#') or not line.strip():
            continue
        f = [float(s) for s in line.split(',')]
        rows.append((f[1], f[2], f[3], f[4], f[5], f[6], f[7], line))
    return rows


def log_rows(path):
    """Log.txt: (t 秒, S_surf, S_grnd, S_total, 行の文字列) の並び。"""
    rows = []
    for line in open(path):
        p = line.split()
        if p and p[0][0].isdigit() and ':' in p[0]:
            t = sum(x * y for x, y in zip((3600, 60, 1), map(float, p[0].split(':'))))
            rows.append((t, float(p[2]), float(p[3]), float(p[4]), line))
    return rows


def setup(tag):
    """param_<tag>.txt とラスタから、格子・帯水層・湖の量を読む。"""
    P = namelist(os.path.join(HERE, f'param_{tag}.txt'))
    g = dict(nx=int(P['nx']), ny=int(P['ny']), dx=float(P['dx']), dy=float(P['dy']),
             sy=float(P['sy0']), b=float(P['z0']) - float(P['sd0']), sd=float(P['sd0']),
             k=float(P['gw_ksh_mmh']) / 3.6e6, sat0=float(P.get('gw_sat0', '0')),
             tt=float(P['tt']), recrd=float(P['dt_recrd']), res=P['dir_result'])
    lmap = raster(os.path.join(HERE, P['dir_data'], P['fn_dam_map']))
    lakes = {}
    for n in sorted({int(v) for row in lmap for v in row if v > 0}):
        cells = [(i + 1, j + 1) for j, row in enumerate(lmap) for i, v in enumerate(row) if int(v) == n]
        storage = f'f_dam_mode({n})' in P
        lakes[n] = dict(cells=cells, cols=sorted({i for i, _ in cells}), rows={j for _, j in cells},
                        area=len(cells) * g['dx'] * g['dy'], storage=storage,
                        hinit=float(P[f'dam_h_init({n})']),
                        hmin=float(P[f'dam_hmin({n})']) if storage else None)
    src = {}
    for k, v in P.items():
        m = re.match(r'src_cell\(:,1,(\d+)\)', k)
        if m:
            i, j = (int(s) for s in v.split(','))
            q = float(P[f'src_val(:,1,{m.group(1)})'].split(',')[1])
            for n, lk in lakes.items():
                if (i, j) in lk['cells']:
                    src[n] = src.get(n, 0.0) + q
    return g, lmap, lakes, src


def check_rows(g, lakes, src, res):
    """記録の全行の検定(湖ごと)。"""
    nrow_min = int(round(g['tt'] / g['recrd'])) + 1
    data = {}
    for n, lk in lakes.items():
        rows = read_csv(os.path.join(res, 'dams', f'dam{n:04d}.csv'))
        data[n] = rows
        check(len(rows) >= nrow_min, f"lake {n}: {len(rows)} rows (at least {nrow_min})")
        if lk['storage']:
            d = max(abs(r[1] - (lk['hmin'] + r[2] / lk['area'])) for r in rows)
            check(d <= TOL_ROW, f"lake {n} (storage): H = hmin + V/A in every row "
                                f"(A = {len(lk['cells'])} cells x {g['dx'] * g['dy']:g} m2, max |diff| {d:.1e} m)")
        else:
            d = max(max(abs(r[1] - lk['hinit']), abs(r[2])) for r in rows)
            check(d <= TOL_ROW, f"lake {n} (fixed level): H = {lk['hinit']:g} m and V = 0 in every row "
                                f"(max |diff| {d:.1e})")
        q = max(max(abs(r[4]), abs(r[5])) for r in rows)
        check(q <= TOL_RATE, f"lake {n}: no release (Qout = Qspill = 0 in every row)")
        qs = src.get(n, 0.0)
        d = max(abs(r[3] - (qs if r[0] > 0.0 else 0.0)) for r in rows)
        what = f"the source {qs:g} m3/s absorbed (t > 0)" if qs else "no surface inflow"
        check(d <= TOL_RATE, f"lake {n}: Qin = {what} in every row (max |diff| {d:.1e} m3/s)")
    return data


def dupuit(g, lakes):
    """構成 1 の定常解(Dupuit): Q・湖 2 の水位・区間の長さと、列の位置 i(1 から。小数も可)の地下水頭を返す
    関数 head(i)。head は湖 1 の東の列〜湖 2 の西の列と、湖 2 の東の列〜湖 3 の西の列で使う(Fig.py も使う)。"""
    b, k = g['b'], g['k']
    x = {n: (lk['cols'][0], lk['cols'][-1]) for n, lk in lakes.items()}
    l1 = (x[2][0] - x[1][1]) * g['dx']
    l2 = (x[3][0] - x[2][1]) * g['dx']
    w = g['ny'] * g['dy']
    h1, h3 = lakes[1]['hinit'] - b, lakes[3]['hinit'] - b
    q = k * (h1 ** 2 - h3 ** 2) * w / (2.0 * (l1 + l2))
    h2 = math.sqrt((l2 * h1 ** 2 + l1 * h3 ** 2) / (l1 + l2))

    def head(i):
        if i <= x[2][0]:
            return b + math.sqrt(h1 ** 2 - (h1 ** 2 - h2 ** 2) * (i - x[1][1]) / (x[2][0] - x[1][1]))
        return b + math.sqrt(h2 ** 2 - (h2 ** 2 - h3 ** 2) * (i - x[2][1]) / (x[3][0] - x[2][1]))
    return dict(q=q, h2=b + h2, l1=l1, l2=l2, w=w, cols=x, head=head)


def mode_chain(res):
    print(f"chain: {res}")
    g, lmap, lakes, src = setup('chain')
    res = os.path.join(HERE, res)
    data = check_rows(g, lakes, src, res)
    # 1 次元の理論の前提: 3 つの湖が南北いっぱいの列の帯で、湖 1・3 が水位固定、湖 2 が貯留
    strips = all(lk['rows'] == set(range(1, g['ny'] + 1)) and
                 lk['cols'] == list(range(lk['cols'][0], lk['cols'][-1] + 1)) for lk in lakes.values())
    check(sorted(lakes) == [1, 2, 3] and strips and not lakes[1]['storage'] and lakes[2]['storage']
          and not lakes[3]['storage'], "lakes 1-3 are full-width strips (1, 3 fixed level, 2 storage)")
    if nfail:
        return
    b, sy = g['b'], g['sy']
    s = dupuit(g, lakes)
    q, h2 = s['q'], s['h2']
    print(f"  Dupuit: K = {g['k']:g} m/s, W = {s['w']:g} m, L1 = {s['l1']:g} m, L2 = {s['l2']:g} m, "
          f"Q = {q:.5f} m3/s, lake 2 level = {h2:.5f} m")
    last = {n: data[n][-1] for n in lakes}
    t_end = last[1][0]
    check(abs(last[1][6] - q) <= TOL_Q, f"lake 1 Qgw at {t_end / 60:g} h = {last[1][6]:.4f} m3/s (Q = {q:.4f})")
    check(abs(last[3][6] + q) <= TOL_Q, f"lake 3 Qgw at {t_end / 60:g} h = {last[3][6]:.4f} m3/s (-Q = {-q:.4f})")
    check(abs(last[2][6]) <= TOL_Q, f"lake 2 Qgw at {t_end / 60:g} h = {last[2][6]:.4f} m3/s (0 in the steady state)")
    check(abs(last[2][1] - h2) <= TOL_H,
          f"lake 2 level at {t_end / 60:g} h = {last[2][1]:.4f} m (steady state {h2:.4f} m)")
    hg = read_bil(os.path.join(res, 'Hg9998.bil'), g['nx'], g['ny'])
    d, nc = 0.0, 0
    for j in range(g['ny']):
        for i in range(1, g['nx'] + 1):
            if lmap[j][i - 1] > 0:
                continue
            d = max(d, abs(b + hg[j][i - 1] / sy - s['head'](i)))
            nc += 1
    check(d <= TOL_HEAD, f"final groundwater head of all {nc} aquifer cells = Dupuit parabola (max |diff| {d:.1e} m)")


def mode_closed(res):
    print(f"closed: {res}")
    g, lmap, lakes, src = setup('closed')
    res = os.path.join(HERE, res)
    data = check_rows(g, lakes, src, res)
    a_all = g['nx'] * g['ny'] * g['dx'] * g['dy']
    b, sy = g['b'], g['sy']
    vol = sum(lk['area'] * (lk['hinit'] - lk['hmin']) for lk in lakes.values()) + sy * g['sat0'] * g['sd'] * a_all
    logs = log_rows(os.path.join(res, 'Log.txt'))
    s0 = logs[0][3]
    check(abs(s0 - vol / a_all) <= TOL_S, f"initial S_total = {s0:.12f} m = configured water volume / area")
    d = max(abs(r[3] - s0) for r in logs)
    check(len(logs) > 1 and d <= TOL_S, f"S_total constant in all {len(logs)} rows of Log.txt (max |diff| {d:.1e} m)")
    heq = (vol + sum(lk['area'] * lk['hmin'] for lk in lakes.values()) + sy * b * a_all) / \
          (sum(lk['area'] for lk in lakes.values()) + sy * a_all)
    print(f"  common level H_eq = {heq:.5f} m")
    for n in lakes:
        r = data[n][-1]
        check(abs(r[1] - heq) <= TOL_H, f"lake {n} level at {r[0] / 60:g} h = {r[1]:.4f} m (H_eq {heq:.4f} m)")
    hg = read_bil(os.path.join(res, 'Hg9998.bil'), g['nx'], g['ny'])
    d = max(abs(b + v / sy - heq) for row in hg for v in row)
    check(d <= TOL_HEAD, f"final groundwater head of all {g['nx'] * g['ny']} cells = H_eq (max |diff| {d:.1e} m)")


def mode_restart(res, res2, tsave):
    print(f"restart: {res2} continues {res} after {tsave:g} s")
    res, res2 = os.path.join(HERE, res), os.path.join(HERE, res2)
    for fn in sorted(os.listdir(os.path.join(res2, 'dams'))):
        a = {r[0]: r[7] for r in read_csv(os.path.join(res, 'dams', fn))}
        b = [r for r in read_csv(os.path.join(res2, 'dams', fn)) if r[0] * 60.0 > tsave + 1e-6]
        check(len(b) > 0 and all(a.get(r[0]) == r[7] for r in b),
              f"dams/{fn}: all {len(b)} rows after the restart identical to the straight run")
    a = {r[0]: r[4] for r in log_rows(os.path.join(res, 'Log.txt'))}
    b = [r for r in log_rows(os.path.join(res2, 'Log.txt')) if r[0] > tsave + 1e-6]
    check(len(b) > 0 and all(a.get(r[0]) == r[4] for r in b),
          f"Log.txt: all {len(b)} rows after the restart identical to the straight run")

    def numbers(d):
        out = {}
        for line in open(os.path.join(d, 'FILENUMBER.csv')):
            p = [s.strip() for s in line.split(',')]
            if p[0].isdigit():
                out[int(p[0])] = float(p[2])
        return out
    fa, fb = numbers(res), numbers(res2)
    same, diff = 0, []
    for fn in sorted(os.listdir(res2)):
        m = re.match(r'([A-Za-z]+)(\d{4})\.bil$', fn)
        if not m or m.group(2) in ('0000', '9999'):
            continue
        same += 1
        if open(os.path.join(res, fn), 'rb').read() != open(os.path.join(res2, fn), 'rb').read():
            diff.append(fn)
    check(same > 0 and not diff, f"{same} output maps after the restart identical to the straight run"
                                 + (f" (differ: {' '.join(diff[:5])})" if diff else ""))
    ks = [k for k, t in fa.items() if abs(t - tsave) < 1e-6 and k not in (0, 9998, 9999)]
    start = [fn for fn in sorted(os.listdir(res2)) if re.match(r'[A-Za-z]+0000\.bil$', fn) and not fn.startswith(('X', 'Z'))]
    ok = len(ks) == 1 and fb.get(0) == tsave and len(start) > 0 and all(
        open(os.path.join(res2, fn), 'rb').read() ==
        open(os.path.join(res, fn.replace('0000', f'{ks[0]:04d}')), 'rb').read() for fn in start)
    check(ok, f"restored start state (0000: {' '.join(f[:-8] for f in start)}) identical to the straight run "
              f"at {tsave:g} s")


def main():
    a = sys.argv[1:]
    if not a:
        mode_chain('result_chain')
        mode_closed('result_closed')
        mode_restart('result_chain', 'result_rt2', 21600.0)
    elif a[0] == 'chain':
        mode_chain(a[1] if len(a) > 1 else 'result_chain')
    elif a[0] == 'closed':
        mode_closed(a[1] if len(a) > 1 else 'result_closed')
    elif a[0] == 'restart':
        mode_restart(a[1] if len(a) > 1 else 'result_chain', a[2] if len(a) > 2 else 'result_rt2',
                     float(a[3]) if len(a) > 3 else 21600.0)
    else:
        print(USAGE)
        sys.exit(2)
    if nfail:
        print(f"=== lake check FAIL ({nfail}) ===")
        sys.exit(1)
    print("=== lake check PASS ===")


if __name__ == '__main__':
    main()
