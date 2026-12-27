#!/usr/bin/env python3
"""例題 breach_mississippi の入力(input_<ケース>/)と設定(param_<ケース>.txt)を作る。

  python3 make_init.py            全ケース
  python3 make_init.py <ケース>…  選んだケースだけ

data_millercity/ の格子(100 m)・川の流量と水位・破堤口の幅の計測から、計算の入力を書く。data_millercity/ の作り方は
extract_data.py を参照。時刻は 1993-07-01 00:00(現地の夏時間)からの日数で扱い、河床が動く計算に
合わせて TC 倍に縮めた時刻(分)で ENCflow に渡す。
"""
import csv
import os
import sys
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data_millercity')

# --- 格子(UTM 16N、北が上) ---
DX = 100.0
E0, N0 = 282000.0, 4116300.0            # 左上の角
# --- 計算の条件 ---
TC = 8.0                                # 時間の圧縮(境界と破堤の進みを TC 倍の速さで与える)
N_RIVER = 0.026                         # 川の粗度係数(破堤の前の 7 月 14〜15 日の水位に合わせた値)
DT = 4.2                                # 時間刻み (s)
CREST = 104.2                           # 破堤区間の堤防の天端 (m NAVD88)
D50 = 0.00025                           # 砂の粒径 (m)。堆積物の「fine to medium sand」の境の 0.25 mm
SAND = 25.0                             # 動かせる砂の厚さ (m)
R_MOVE = 4000.0                         # 陸の地盤を動かす範囲(破堤口からの距離、m)
R_RIVER = 100.0                         # 川の側で動かす範囲(破堤した堤防からの距離、m)。堤防と水路の間の川岸の 1 列のセル
BREAK = np.array([[288477.0, 4109182.8], [288823.8, 4108597.3]])   # 破堤した堤防の線の両端(報告書の図 8B)
# 川の距離(Ohio 川との合流点からのマイル)。水位計: Commerce, Price Landing, Thompson Landing, Birds Point
GAUGE_RM = np.array([39.5, 28.2, 20.2, 2.0])

# ケース: 堤防の表し方(wall / terr)、地盤(fix 掘れない / scour 測量した洗掘を与える / mov 流砂で動かす)、f_br_flow。
# 名前の末尾が _es2 のケースは、砂を運ぶ流量を組み替えず(f_scalar_flux = 0)、浮遊砂を板倉・岸の式(f_esform = 2)で計算する
CASES = {
    'wall_fix': ('wall', 'fix', 1), 'wall_scour': ('wall', 'scour', 1), 'wall_mov': ('wall', 'mov', 1),
    'terr_fix': ('terr', 'fix', 1), 'terr_scour': ('terr', 'scour', 1), 'terr_mov': ('terr', 'mov', 1),
    'wall_fix_f0': ('wall', 'fix', 0), 'wall_scour_f0': ('wall', 'scour', 0), 'wall_mov_f0': ('wall', 'mov', 0),
    'wall_mov_es2': ('wall', 'mov', 1),
}
PERIOD = {'fix': (23.0, 56.0), 'scour': (23.0, 56.0), 'mov': (14.0, 56.0)}     # 計算する期間(日)


def day(s):
    """'1993-07-26' -> 7 月 1 日 0 時からの日数(その日の 0 時)"""
    return (date.fromisoformat(s) - date(1993, 7, 1)).days


def table(name):
    with open(os.path.join(DATA, name)) as f:
        return list(csv.DictReader(r for r in f if not r.startswith('#')))


def read_data():
    g = {k: np.loadtxt(os.path.join(DATA, k + '.txt')) for k in ('code', 'ground', 'roughness', 'crest', 'rivermile')}
    g['code'] = g['code'].astype(int)
    g['ny'], g['nx'] = g['code'].shape
    g['E'], g['N'] = np.meshgrid(E0 + DX * (np.arange(g['nx']) + 0.5), N0 - DX * (np.arange(g['ny']) + 0.5))
    r = table('river1993.csv')
    g['q'] = np.array([(day(v['date']) + 0.5, float(v['thebes_discharge_m3s'])) for v in r if v['thebes_discharge_m3s'] != 'nan'])
    t8 = np.array([day(v['date']) + 1.0 / 3.0 for v in r])                     # 水位は朝 8 時の値
    g['stage'] = (t8, np.array([[float(v[k]) for k in ('commerce_m', 'price_landing_m', 'thompson_landing_m', 'birds_point_m')] for v in r]))
    w = [(day(v['date']) + float(v['hour']) / 24, float(v['width_m'])) for v in table('break1993.csv') if v['width_m']]
    g['width'] = np.array(w)
    return g


def level(g, t, rm):
    """時刻 t(日)の、川の距離 rm(マイル)の水位: 水位計の計測を、時刻と距離で直線内挿する"""
    v = [np.interp(t, g['stage'][0], g['stage'][1][:, k]) for k in range(4)]
    return np.interp(rm, GAUGE_RM[::-1], v[::-1])


def break_sides(g):
    """破堤した堤防の線に沿う、川のセルと陸のセルの間の辺。戻り値: (線に沿う区間 a0, a1, 川の i, j, 陸の i, j) と線の長さ"""
    P, Q = BREAK
    length = np.hypot(*(Q - P))
    u = (Q - P) / length
    nrm = np.array([-u[1], u[0]])                                             # 陸の側を向く法線
    river, land = np.isin(g['code'], (1, 2)), np.isin(g['code'], (3, 4))
    out = []
    for j, i in zip(*np.where(river)):
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            jj, ii = j + dj, i + di
            if not (0 <= jj < g['ny'] and 0 <= ii < g['nx'] and land[jj, ii]):
                continue
            c = np.array([g['E'][j, i] + 0.5 * di * DX, g['N'][j, i] - 0.5 * dj * DX])   # 辺の中点
            half = 0.5 * DX * np.array([abs(dj), abs(di)])
            if abs(np.dot(c - P, nrm)) > 1.2 * DX or np.dot(nrm, (di, -dj)) <= 0:
                continue
            a = sorted((np.dot(c - half - P, u), np.dot(c + half - P, u)))
            a0, a1 = max(a[0], 0.0), min(a[1], length)
            if a1 - a0 > 0.05 * DX:
                out.append((a0, a1, i + 1, j + 1, ii + 1, jj + 1))
    return sorted(out), length


def make(name, g):
    levee, bed, br_flow = CASES[name]
    t0, t1 = PERIOD[bed]
    out = os.path.join(HERE, 'input_' + name)
    os.makedirs(out, exist_ok=True)

    def minutes(t):
        return (np.asarray(t, float) - t0) * 1440.0 / TC

    def save(fn, a, fmt):
        np.savetxt(os.path.join(out, fn), a, fmt=fmt)

    code, E, N, rm = g['code'], g['E'], g['N'], g['rivermile']
    x = code > 0
    river = np.isin(code, (1, 2))                                              # 川の側(堤防の線から川側)
    hold = code == 5                                                           # 下流の川: 水位を与えるだけのセル
    z = g['ground'].copy()
    rn = np.where(code == 1, N_RIVER, g['roughness'] / 1000.0)
    crest = np.where(g['crest'] > 0, g['crest'], -999.0)
    z[hold] = np.maximum(z[hold], level(g, t0, rm[hold]) - 5.0)
    rn[hold] = 0.1
    crest[hold] = -999.0
    if bed == 'scour':
        for r in table('scour1994.csv'):
            z[int(r['j']) - 1, int(r['i']) - 1] = float(r['ground_m'])

    # 初めの水深: 川と、川の水が入っている下流の低地は水位計の内挿。破堤の後から始める計算は、堤内地にも、破堤口
    # (101.0 m)から出口の川の水位まで距離で内挿した水位の水を入れる
    wl = level(g, t0, rm)
    wet = river | hold | (E < 287600) | (N < 4102000) | ((E > 298000) & (N < 4107500))
    if t0 > 20:
        k = np.where(hold)
        db = np.empty_like(z)
        lv = np.empty_like(z)
        for j in range(g['ny']):                                               # 最も近い「水位を与えるセル」
            d = np.hypot(E[j][:, None] - E[k][None, :], N[j][:, None] - N[k][None, :])
            m = d.argmin(1)
            db[j], lv[j] = d[np.arange(g['nx']), m], level(g, t0, rm[k][m])
        da = np.hypot(E - 289300, N - 4108600)
        wl = np.where(code == 4, lv + (101.0 - lv) * db / (da + db), wl)
        wet = wet | (code == 4)
    h = np.where(x & wet, np.maximum(wl - z, 0.0), 0.0)

    # 破堤口: 計測した幅で、線の中央から両側へ開く。辺の開いた割合 p から、天端の残りの割合を決める(越流の量が水深の
    # 1.5 乗に比例するとして、幅の p 倍だけが全部開いたときと同じ流量になる高さ。一度下がった天端は戻さない)
    sides, length = break_sides(g)
    if levee == 'terr':
        # 堤防の線は格子に斜めなので、川と角だけで接する陸のセルも堤体になる(同じ川のセルの、横の辺 s と縦の辺 t の間の
        # セル)。このセルは、両隣の辺の中点の間を受け持つとして、一緒に下げる
        sides += [(*sorted((0.5 * (s[0] + s[1]), 0.5 * (t[0] + t[1]))), s[2], s[3], s[4], t[5])
                  for s in sides for t in sides if s[2:4] == t[2:4] and s[4] != s[2] and t[5] != t[3]]
    ts = np.unique(np.r_[g['width'][:, 0], np.arange(18.5, 25.6, 1.0)])
    ts = ts[ts <= t1 + 1.0]
    ts = np.r_[t0 - 0.25, ts[ts > t0 - 0.25]]
    half = 0.5 * np.interp(ts, *g['width'].T)
    opened = [np.clip((np.minimum(a1, 0.5 * length + half) - np.maximum(a0, 0.5 * length - half)) / (a1 - a0), 0, 1)
              for a0, a1, *_ in sides]
    text = ['&list_channel', '  fn_bank = "bank.txt"', '  f_bank_datum = 2', '/']
    if levee == 'wall':
        text += ['&list_channel_breach', '  f_br_flow = %d' % br_flow]
    n = 0
    top = {}                                                                   # 解像堤防のセル: (地盤高, 残っている高さ)
    for (a0, a1, i, j, k, l), p in zip(sides, opened):
        zg = z[l - 1, k - 1]
        left = np.where(p < 1e-6, CREST - zg, max(102.6 - zg, 0.1) * (1.0 - p ** (2.0 / 3.0)))   # 残っている高さ
        left = np.minimum.accumulate(left)
        if levee == 'terr':
            top[k, l] = (zg, np.minimum(top[k, l][1], left) if (k, l) in top else left)
        elif p.max() > 0:
            n += 1
            text.append('  br_cell(:,%d) = %d, %d, %d, %d' % (n, i, j, k, l))
            text += ['  br_series(:,%d,%d) = %.3f, %.4f' % (m + 1, n, t, v / (crest[j - 1, i - 1] - zg))
                     for m, (t, v) in enumerate(zip(minutes(ts), left))]
    if levee == 'wall':
        text.append('/')
    else:
        # 解像堤防: 破堤区間の川のセルから仮想壁面を外し、その 8 近傍の陸のセルを天端の高さにする。破堤口に当たるセルを、
        # 測った幅に合わせて規定底面運動で下げる
        river_side = {(s[2], s[3]) for s in sides}
        body = {(i + di, j + dj) for i, j in river_side for di in (-1, 0, 1) for dj in (-1, 0, 1)
                if np.isin(code[j + dj - 1, i + di - 1], (3, 4))} | set(top)
        for i, j in river_side:
            crest[j - 1, i - 1] = -999.0
        c = np.array(list(top))
        i1, j1 = c.min(0)
        i2, j2 = c.max(0)
        os.makedirs(os.path.join(out, 'bm'), exist_ok=True)
        lst = []
        for m, t in enumerate(ts):
            d = np.zeros((j2 - j1 + 1, i2 - i1 + 1))
            for (k, l), (zg, left) in top.items():
                d[l - j1, k - i1] = zg + left[m] - CREST
            save('bm/d%03d.txt' % m, d, '%.4f')
            lst.append('%.3f bm/d%03d.txt %d %d %d %d' % (minutes(t) * 60, m, i1, j1, i2 - i1 + 1, j2 - j1 + 1))
        with open(os.path.join(out, 'bm', 'bmlist.txt'), 'w') as f:
            f.write('\n'.join(lst) + '\n')
        with open(os.path.join(out, 'bedmotion.txt'), 'w') as f:
            f.write("&list_bedmotion\n  f_bedmotion = 1\n  fn_bmlist = 'bm/bmlist.txt'\n/\n")
        for k, l in body:
            z[l - 1, k - 1] = CREST
            h[l - 1, k - 1] = 0.0
        n = len(body)
    open(os.path.join(out, 'channel.txt'), 'w').write('\n'.join(text) + '\n')

    # 動かせる砂: 破堤口から R_MOVE 以内の陸と、破堤した堤防から R_RIVER 以内の川岸。川底は動かさない(川底の一部だけを
    # 動く砂にすると、その上流の端が、砂を含まない流れで掘れてしまう)
    if bed == 'mov':
        P, Q = BREAK
        u = (Q - P) / length
        s = np.clip((E - P[0]) * u[0] + (N - P[1]) * u[1], 0, length)
        dl = np.hypot(E - P[0] - s * u[0], N - P[1] - s * u[1])
        mv = (river & (dl < R_RIVER)) | ((code == 4) & (np.hypot(E - 288650, N - 4108800) < R_MOVE))
        save('sd.txt', np.where(mv, SAND, 0.0), '%g')

    save('x.txt', x.astype(int), '%d')
    save('rw.txt', river.astype(int), '%d')
    save('z.txt', z, '%.2f')
    save('rn.txt', np.where(x, rn, 0.045), '%.3f')
    save('bank.txt', crest, '%g')
    save('h.txt', h, '%.2f')

    # 境界: 北の端の川に Thebes の流量、Price Landing の断面と下流の川に水位
    q = g['q'][(g['q'][:, 0] > t0 - 1.5) & (g['q'][:, 0] < t1 + 1.5)]
    save('q.txt', np.c_[minutes(q[:, 0]), q[:, 1]], '%.3f')
    text = ['&list_bound_inflow'] + ['  inflow_cell(:,%d,1) = %d, 1' % (m + 1, i + 1) for m, i in enumerate(np.where(river[0])[0])]
    text += ['  fn_inflow_val(1) = "q.txt"', '  inflow_dist(1) = 2', '/', '&list_bound_stage']
    ip = int((290390 - E0) / DX)
    group = [([(ip, j) for j in np.where(river[:, ip])[0]], GAUGE_RM[1])]
    for lo in np.arange(6, 26, 0.5):
        m = hold & (rm >= lo) & (rm < lo + 0.5)
        if m.any():
            group.append(([(i, j) for j, i in zip(*np.where(m))], lo + 0.25))
    td = np.arange(np.floor(t0 - 1), t1 + 1.6, 0.5)
    for b, (cells, r) in enumerate(group, 1):
        text += ['  stage_cell(:,%d,%d) = %d, %d' % (m + 1, b, i + 1, j + 1) for m, (i, j) in enumerate(cells)]
        text.append('  fn_stage_val(%d) = "s%02d.txt"' % (b, b))
        save('s%02d.txt' % b, np.c_[minutes(td), [level(g, t, r) for t in td]], '%.3f')
    open(os.path.join(out, 'boundary.txt'), 'w').write('\n'.join(text + ['/']) + '\n')

    # 記録: 川の水位と破堤口の前後の水位、川の横断の流量(破堤口の流量 = 上流の断面 - 下流の断面)
    def cell(e, n_, ok):
        d = np.where(ok, np.hypot(E - e, N - n_), 1e9)
        j, i = np.unravel_index(d.argmin(), d.shape)
        return i + 1, j + 1
    chan = code == 1
    probe = [cell(283056, 4115709, chan), cell(290356, 4100363, chan), cell(288300, 4109000, chan), cell(288950, 4108850, x),
             cell(289350, 4108650, x), cell(291550, 4110450, x), cell(289850, 4107750, x), cell(293050, 4104450, x)]
    line = []
    for n_, e_max in ((4110050, 289000), (4107000, 290000)):                    # 破堤口の上流・下流の横断
        j = int((N0 - n_) / DX)
        r = [i for i in np.where(river[j])[0] if E[j, i] < e_max]
        w = [i for i in np.where(x[j])[0] if E[j, i] < e_max and i <= r[-1]]
        first = [i for i in r if E[j, i] > (285000 if n_ > 4109000 else 286000)][0]
        line += [(first + 1, j + 1, r[-1] + 1, j + 1), (w[0] + 1, j + 1, r[-1] + 1, j + 1)]
    text = ['&list_record', '  pbxytype = 0'] + ['  pbxy(:,%d) = %d, %d' % (m + 1, *p) for m, p in enumerate(probe)]
    text += ['  flxytype = 0'] + ['  flxy(:,%d) = %d, %d, %d, %d' % (m + 1, *p) for m, p in enumerate(line)] + ['/']
    open(os.path.join(out, 'record.txt'), 'w').write('\n'.join(text) + '\n')
    write_param(name, g, levee, bed, t1 - t0)
    print('%-14s ground %s, days %.1f-%.1f, %s' % (name, bed, t0, t1, 'virtual wall opened at %d sides, f_br_flow = %d' % (n, br_flow) if levee == 'wall'
                                                   else 'levee of %d cells, %d of them lowered' % (n, len(top))))


def write_param(name, g, levee, bed, days):
    """param.txt(ケース wall_mov の注釈付きの雛形)の行を差し替えて、param_<ケース>.txt を書く"""
    p = []
    skip = False
    for line in open(os.path.join(HERE, 'param.txt')):
        s = line.strip()
        if bed != 'mov' and s.startswith(('fn_geomorph', 'fn_enc', 'f_sdtype', 'fn_sd')):
            continue
        if bed != 'mov' and s.startswith(('&list_geomorph', '&list_enc')):
            skip = True
        if not skip:
            line = line.replace('input_wall_mov', 'input_' + name).replace('result_wall_mov', 'result_' + name)
            if s.startswith('tt '):
                line = '  tt = %g\n' % (days * 86400 / TC)
            if name.endswith('_es2') and s.startswith('f_scalar_flux'):
                line = '  f_scalar_flux = 0\n'
            if name.endswith('_es2') and s.startswith('f_esform'):
                line = '  f_esform = 2\n'
            p.append(line)
            if s.startswith('fn_channel') and levee == 'terr':
                p.append("  fn_bedmotion = 'input_%s/bedmotion.txt'\n" % name)
        if skip and s == '/':
            skip = False
    open(os.path.join(HERE, 'param_%s.txt' % name), 'w').write(''.join(p))


if __name__ == '__main__':
    data = read_data()
    for c in (sys.argv[1:] or CASES):
        if c not in CASES:
            sys.exit('make_init.py: unknown case %s (choose from %s)' % (c, ' '.join(CASES)))
        make(c, data)
