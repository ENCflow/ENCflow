#!/usr/bin/env python3
"""test/inflowdist の検定(区間流入の配分 inflow_dist = 1・2。developer.md §283)。

  python3 Check_inflowdist.py

  1. 横揺れ(構成 sw)     : 始めに 1 cm 傾けた流入口の水面の、左右の水位の差の揺れが、終わりの 1/4 の期間に 1 mm を超えない
  2. 配分の割合(構成 sh) : セルの組ごとに入った水の割合が、配分の式を別に計算した値と合う(速い流入の sh_f は、均等な配分の
                          混ざる割合も)。水面が傾いても左右で同じに入り、川より高い水たまりには入らず、堤防の裏の低い土地に
                          入る分が 2 % を超えない
  3. 複断面の川(構成 cs) : 遅い川と速い川の流入口で、本川に入る割合が、終わりの状態から計算した配分の式の割合と合う。遅い川では、
                          水面が横に傾かない

モード 1・0 の川(cs)の値は、判定せずに表示する。定数は make_init.py と共通。
"""
import os
import struct
import sys

sys.dont_write_bytecode = True
import make_init as mi  # noqa: E402

TOL_SWAY = 0.001             # 水位の差の標準偏差 (m)
TOL_SHARE = 0.002            # 測った割合 − 式の割合
TOL_TILT = 0.001             # 配置 d の左右の割合 − 0.5
TOL_LOW = 0.02               # 配置 b の低い土地の割合(モード 2)
TOL_PUD = 0.001              # 配置 c の水たまりの割合
TOL_CS = 0.01                # 本川の割合 − 配分の式の割合(構成 cs、モード 2)
TOL_CS_ETA = 0.01            # 流入口の水位の横の差 (m)(構成 cs_s、モード 2)
DCAP = 1.5                   # 重みに使う深さの上限(セルの水深の倍数。計算本体の infl_dcap)

ng = 0


def check(name, ok, msg):
    global ng
    if not ok:
        ng += 1
    print('  %s %-10s %s' % ('ok  ' if ok else 'FAIL', name, msg))


def probe(c, n):
    rows = []
    with open(os.path.join('result_' + c, 'probes', 'probe%04d.csv' % n), encoding='utf-8') as f:
        for s in f:
            if not s.startswith('#'):
                rows.append([float(a) for a in s.split(',') if a.strip()])
    return rows


def read_bil(c, name, nx, ny):
    """分布(.bil)を、南の行から並べた表で返す。"""
    with open(os.path.join('result_' + c, name + '.bil'), 'rb') as f:
        v = struct.unpack('<%df' % (nx * ny), f.read(4 * nx * ny))
    return [v[j * nx:(j + 1) * nx] for j in reversed(range(ny))]


def sway(c):
    """左右の端のセルの水位の差(終わりの 1/4 の期間の標準偏差。流入口と、川の中ほど)(m)。"""
    out = []
    for n in (1, 3):
        a, b = probe(c, n), probe(c, n + 1)
        e = [p[2] + p[3] - q[2] - q[3] for p, q in zip(a, b)]
        e = e[3 * len(e) // 4:]
        m = sum(e) / len(e)
        out.append((sum((x - m) ** 2 for x in e) / len(e)) ** 0.5)
    return out


def share_formula(r, dist, q, dx):
    """配分の式から求めた、(行ごとの配分の割合、均等な配分と混ぜる割合 α)。r は (地盤高, 水深, 有効か)、q は総流量 (m3/s)。

    組の端の、計算外の行に接するセルの流入面は閉じる。α は、重みだけで配ったときの、最も深いセルに入る流れのフルード数
    (セルの幅あたりの流量と、区間の最大の水深)から決まる。
    """
    p = 1.0 if dist == 1 else 5.0 / 3.0
    on = [j for j in range(len(r)) if r[j][2] and r[j - 1][2] and r[j + 1][2]]
    w = {j: r[j][1] ** p for j in on}
    eta = sum(w[j] * (r[j][0] + r[j][1]) for j in on) / sum(w.values())
    d = {j: min(max(eta - r[j][0], 0.0), DCAP * r[j][1]) ** p for j in on}
    s = sum(d.values())
    hmax = max(r[j][1] for j in on)
    fr = q * max(d.values()) / s / dx / (hmax * (mi.G * hmax) ** 0.5)
    a = min(1.0, max(0.0, 2.0 * (1.0 - fr)))
    return [a * d[j] / s + (1.0 - a) / len(on) if j in d else 0.0 for j in range(len(r))], a


def groups_of(c):
    """セルの組ごとの行の番号(南から)。"""
    g = mi.SH[c.split('_')[1]][0] if c[:2] == 'sh' else mi.CS_CELLS
    r = mi.geometry(c)[0]
    on = [j for j in range(len(r)) if r[j][2]]
    if c[:4] == 'sh_d':
        return [on[:len(on) // 2], on[len(on) // 2:]]
    out, k = [], 0
    for m, _, _ in g:
        out.append(on[k:k + m])
        k += m
    return out


def share_run(c):
    """短い計算で、行ごとに増えた水の量の割合。"""
    r, dx, nx, _, q, _, _, tt, _ = mi.geometry(c)
    a, b = read_bil(c, 'H0000', nx, len(r)), read_bil(c, 'H9998', nx, len(r))
    return [sum(b[j][i] - a[j][i] for i in range(nx)) * dx * dx / (q * tt) for j in range(len(r))]


def compound(c):
    """(流入口の列の本川の割合, 流入口の水位の横の差 (m), 列ごとの (本川の平均の水位 − 河川敷の平均の水位),
    終わりの状態から計算した配分の式の本川の割合, α)。"""
    r, dx, _, _, qt, _, _, _, _ = mi.geometry(c)
    on = [j for j in range(len(r)) if r[j][2]]
    n = len(on)
    last = [probe(c, k + 1)[-1] for k in range(len(mi.CS_COLS) * n)]
    main = mi.CS_CELLS[0][0]
    col = [last[k * n:(k + 1) * n] for k in range(len(mi.CS_COLS))]
    q = [p[3] * p[4] for p in col[0]]
    e = [[p[2] + p[3] for p in a] for a in col]
    now = list(r)
    for j, p in zip(on, col[0]):
        now[j] = (p[2], p[3], 1)
    f, al = share_formula(now, int(c[-1]), qt, dx) if c[-1] != '0' else ([0.0] * len(r), 0.0)
    return (sum(q[:main]) / sum(q), max(e[0]) - min(e[0]),
            [sum(a[:main]) / main - sum(a[main:]) / (n - main) for a in e], sum(f[j] for j in on[:main]), al)


def main():
    print('1. Sway of the water surface at the inflow (standard deviation of the level difference between the banks, last quarter)')
    for c in [c for c in mi.cases() if c[:2] == 'sw']:
        s = sway(c)
        check(c, s[0] <= TOL_SWAY, '%.2f mm at the inflow (<= %g), %.2f mm half way down' % (1000 * s[0], 1000 * TOL_SWAY, 1000 * s[1]))
    print('2. Share of the inflow taken by each group of cells (measured from the water that entered, and the formula)')
    for c in [c for c in mi.cases() if c[:2] == 'sh']:
        r, dx, _, _, qt, _, _, _, _ = mi.geometry(c)
        m, g = share_run(c), groups_of(c)
        f = share_formula(r, int(c[-1]), qt, dx)[0]
        sm, sf = [sum(m[j] for j in k) for k in g], [sum(f[j] for j in k) for k in g]
        txt = 'measured ' + ' '.join('%.4f' % a for a in sm) + ', formula ' + ' '.join('%.4f' % a for a in sf)
        ok = max(abs(a - b) for a, b in zip(sm, sf)) <= TOL_SHARE
        k = c[3]
        if k in 'af':
            p = 1.0 if c[-1] == '1' else 5.0 / 3.0
            h = [a[2] ** p for a in mi.SH[k][0]]
            want = h[0] * 3 / (h[0] * 3 + h[1] * 7)              # 端のセルは閉じるので、本川 3・河川敷 7 セル
            fr = qt * h[0] / (h[0] * 3 + h[1] * 7) / dx / (mi.SH[k][0][0][2] * (mi.G * mi.SH[k][0][0][2]) ** 0.5)
            bl = min(1.0, max(0.0, 2.0 * (1.0 - fr)))
            want = bl * want + (1.0 - bl) * 0.3                  # 均等な配分では 3/10
            ok = ok and abs(sm[0] - want) <= TOL_SHARE and (bl == 1.0 if k == 'a' else 0.1 < bl < 0.9)
            txt += '; depth to the power %.3g, Froude number %.3f, blend %.3f gives %.4f' % (p, fr, bl, want)
        elif k == 'b' and c[-1] == '2':
            ok = ok and sm[1] <= TOL_LOW
            txt += '; low land <= %g' % TOL_LOW
        elif k == 'c':
            ok = ok and sm[1] <= TOL_PUD
            txt += '; puddle <= %g' % TOL_PUD
        elif k == 'd':
            ok = ok and abs(sm[0] - 0.5) <= TOL_TILT
            txt += '; each half 0.5 +- %g' % TOL_TILT
        check(c, ok, txt)
    print('3. Main channel and flood plain (main channel share of the flow at the inflow, level difference across the section)')
    for c in [c for c in mi.cases() if c[:2] == 'cs']:
        w, d, e, want, al = compound(c)
        txt = 'main channel %.4f%s, level difference %.1f mm, main - flood plain in columns %s: %s mm' % (
            w, ' (formula %.4f, blend %.3f)' % (want, al) if c[-1] != '0' else '', 1000 * d,
            '/'.join(str(i) for i in mi.CS_COLS), ' '.join('%+.1f' % (1000 * a) for a in e))
        if c[-1] == '2':
            check(c, abs(w - want) <= TOL_CS and (d <= TOL_CS_ETA or c != 'cs_s_2'), txt)
        else:
            print('       %-10s %s' % (c, txt))
    if ng:
        print('FAIL: %d check(s) out of tolerance' % ng, file=sys.stderr)
        sys.exit(1)
    print('=== inflowdist: PASS ===')


if __name__ == '__main__':
    main()
