#!/usr/bin/env python3
"""定常の流れの中の平面 2 次元の輸送を、格子の数値拡散なしで解く(計算と計測の差の原因を分けるための補助の解)

  python3 streamtube.py          試験 8 の 5 つの断面の値を、係数を変えて表示する(1 条件 1〜2 秒)

水路を流量の等しい本数 tubes の流管に分ける。流管の番号を累加流量の割合 p(0 = 左岸、1 = 右岸)で表すと、断面が流れの
方向にゆっくり変わる定常の流れの中の濃度 C(x, p, t) は次の式に従う(累加流量の座標は Yotsukura・Sayre 1976)。

  dC/dx + (1/u) dC/dt = d/dp[ (e u h^2 / Q^2) dC/dp ] + (D / u^3) d2C/dt2

  u 水深平均の流速、h 水深、Q 流量、e 横断の混合係数(= mix × h u*)、D 流れの方向の分散係数(= shear × h u*)。
  右辺の 2 つ目は、水深方向の流速差(水面近くが速く、川底近くが遅い)による分散。Elder (1959) の理論値は shear = 5.93 で、
  平面 2 次元の計算には入っていない。u* は断面ごとの sqrt(g R S)(R 径深、S 水面の平均の勾配)。
  流れの方向の 2 階微分は、濃度の形がほぼ保たれたまま速さ u で動くとして時間の微分に置き換えている。
  流速の横断の分布は計測した値の形、水深は測量の値を使う。

時間について離散フーリエ変換し、周波数ごとに下流へ step (m) ずつ進む。1 歩ごとに、流れに乗った移動と流れの方向の分散
(流管ごとの厳密な解)を半歩、横断の混合(行列の指数関数)を 1 歩、移動と分散をもう半歩、の順に掛ける。流れの方向と時間の
数値拡散はない。流管を 1.5 倍、歩幅を半分、時間の分割を 2 倍にしても、ピークは 2 % 以内しか変わらない。
"""
import numpy as np

import make_init as mi

G = 9.8
ELDER = 5.93                           # 水深方向の流速差による分散の理論値 D/(h u*)(Elder 1959。カルマン定数 0.41)
WALL = 1.5                             # 潤辺を、水面の幅にこの長さ (m) を足した値とみなす
NX = 2000                              # 断面を分ける数(流管を作るため)
FINE = 2                               # 時系列の出力を細かくする倍率(8 s → 4 s)


def velocity():
    """6 断面の (左岸からの距離/幅, 水深平均の流速 m/s)。計測した深さの重みは、隣の計測点との中間までの厚さ"""
    rows, out = mi.read_table("sections.csv"), []
    for k in range(1, 7):
        s = [q for q in rows if q["section"] == str(k)]
        y, u = np.array([float(q["dist_ft"]) for q in s]), np.full(len(s), np.nan)
        for n, q in enumerate(s):
            z = np.array([d for d in (.1, .2, .4, .6, .8, .9) if q[f"v_{d}"]])
            if len(z):
                edge = np.concatenate([[0], (z[1:] + z[:-1]) / 2, [1]])
                u[n] = sum(float(q[f"v_{d}"]) * t for d, t in zip(z, np.diff(edge))) * mi.FT
        u[0], u[-1] = u[1] / 2, u[-2] / 2                      # 岸の端は隣の計測点の半分とする
        out.append((y / y[-1], u))
    return out


def sections(test):
    """6 断面を NX に分けた (水深, 流速, 幅)。流速は計測の分布の形のまま、流量が試験の値になるように倍率を掛ける"""
    q, out = mi.DISCHARGE[test], []
    e = (np.arange(NX) + 0.5) / NX
    for (_, w, _, t, d), (tu, u) in zip(mi.survey(), velocity()):
        h = np.maximum(np.interp(e, t, d) + (mi.RISE9 if test == 9 else 0.0), 0.02)
        v = np.interp(e, tu, u)
        out.append((h, v * q / (v * h).sum() / (w / NX), w))
    return out


def mean_flow(test):
    """6 断面の平均の (断面の平均の流速 m/s, 平均の水深 × 摩擦速度 m2/s)"""
    s, u, hu = mi.survey(), [], []
    for h, _, w in sections(test):
        area = h.mean() * w
        u.append(mi.DISCHARGE[test] / area)
        hu.append(area / w * np.sqrt(G * area / (w + WALL) * s[-1][2] / s[-1][0]))
    return float(np.mean(u)), float(np.mean(hu))


def curves(test, mix, shear, xout, hold=mi.T_INJECT, across=None, bank=None, flow=None, tubes=32, step=8.0, nt=1536,
           period=12288.0):
    """断面 xout (ft) の濃度の時系列。(時刻 s(投入の始まりから), [濃度 g/m3(1 g あたり), ...]) を返す。
    hold = 投入の長さ (s)。across = 濃度を読む位置(左岸からの距離/幅)の並び(省略すると水路の中央だけ)。
    bank = 投入を左岸からこの幅 (m) だけにする(省略すると、両岸の 1.5 m を除く線)。
    flow = 6 断面の (水深, 流速, 幅)。sections と同じ形で、流量はどの断面も同じ(省略すると計測の分布と試験の流量)"""
    s = mi.survey()
    q = mi.DISCHARGE[test] if flow is None else float((flow[0][0] * flow[0][1]).sum() * flow[0][2] / NX)
    xs, slope = np.array([r[0] for r in s]), s[-1][2] / s[-1][0]
    pe = np.linspace(0.0, 1.0, tubes + 1)                     # 流管の境
    pc = (pe[1:] + pe[:-1]) / 2
    want = np.array([0.5] if across is None else across)
    tu, td, tl, pos = [], [], [], []                          # 流管ごとの流速・横断の混合・流れの方向の分散・読む位置
    src = None
    for h, u, w in flow or sections(test):
        dy = w / NX
        cum = np.concatenate([[0.0], np.cumsum(u * h * dy)]) / q
        c = (cum[1:] + cum[:-1]) / 2
        ustar = np.sqrt(G * (h * dy).sum() / (w + WALL) * slope)
        vol = np.interp(pe, cum, np.concatenate([[0.0], np.cumsum(h * dy)]))
        tu.append(q / tubes / np.diff(vol))
        td.append(np.interp(pe[1:-1], c, mix * h * ustar * u * h ** 2 / q ** 2) * tubes ** 2)
        tl.append(np.interp(pc, c, shear * h * ustar))
        pos.append(np.interp(np.interp(want, np.arange(NX + 1) / NX, cum), pc, np.arange(tubes)))
        if src is None:                                       # 投入の幅が流管にかかる割合
            y = np.interp(pe, cum, np.arange(NX + 1) * dy)
            a, b = (mi.OFFSET, w - mi.OFFSET) if bank is None else (0.0, bank)
            src = np.clip(np.minimum(y[1:], b) - np.maximum(y[:-1], a), 0.0, None)
    tu, td, tl, pos = (np.array(v) for v in (tu, td, tl, pos))

    def at(v, x):
        k = int(np.clip(np.searchsorted(xs, x), 1, len(xs) - 1))
        f = float(np.clip((x - xs[k - 1]) / (xs[k] - xs[k - 1]), 0.0, 1.0))
        return v[k - 1] * (1 - f) + v[k] * f

    dt = period / nt
    om = 2 * np.pi * np.fft.rfftfreq(nt, dt)
    pulse = np.ones(len(om), complex)                         # hold の間の一定の投入のフーリエ変換
    pulse[1:] = (1 - np.exp(-1j * om[1:] * hold)) / (1j * om[1:] * hold)
    pulse *= np.sinc(np.arange(len(om)) / (nt / 2))           # 急な前線の両側に出る波を抑える(Lanczos の σ 因子)
    c = (src / src.sum() / (q / tubes))[None, :] * pulse[:, None]
    i, x, out = np.arange(tubes - 1), 0.0, []
    for goal in (v * mi.FT for v in xout):
        n = int(np.ceil((goal - x) / step))
        dx = (goal - x) / n
        for _ in range(n):
            u, d, dl = (at(v, x + dx / 2) for v in (tu, td, tl))
            m = np.zeros((tubes, tubes))
            m[i, i] -= d
            m[i + 1, i + 1] -= d
            m[i, i + 1] = m[i + 1, i] = d
            lam, vec = np.linalg.eigh(m)
            half = np.exp(-(1j * om[:, None] / u + om[:, None] ** 2 * dl / u ** 3) * dx / 2)
            c = half * ((half * c) @ ((vec * np.exp(lam * dx)) @ vec.T))
            x += dx
        t = np.fft.irfft(c, n=nt * FINE, axis=0) * FINE / dt  # 高い周波数に 0 を足し、時刻を細かく出す
        r = at(pos, goal)
        j = np.clip(r.astype(int), 0, tubes - 2)
        v = t[:, j] * (1 - r + j) + t[:, j + 1] * (r - j)
        out.append(v[:, 0] if across is None else v)
    return np.arange(nt * FINE) * dt / FINE, out


if __name__ == "__main__":
    import plot_results as pr
    for mix, shear in ((0.24, 0.0), (0.24, ELDER), (0.15, ELDER), (0.40, ELDER)):
        t, cs = curves(8, mix, shear, mi.SECTIONS[8])
        print(f"mix {mix:.2f} shear {shear:.2f}: " + "  ".join(
            "peak {peak:5.1f} at {t_peak:5.0f} s, half-width {half:4.0f} s".format(**pr.metrics(t, c * 1e6)) for c in cs))
