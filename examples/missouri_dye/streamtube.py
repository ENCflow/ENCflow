#!/usr/bin/env python3
"""定常の流れの中の横断の混合を、格子の数値拡散なしで解く(計算と計測の差の原因を分けるための補助の解)

  python3 streamtube.py          まっすぐな一様な水路の解析解と比べる(検算。約 1 秒)

川を流量の等しい本数 tubes の流管に分ける。流管の番号を累加流量の割合 p(0 = 右岸、1 = 左岸)で表すと、流れの方向に
ゆっくり変わる定常の流れの中の濃度 c(x, p) は次の式に従う(累加流量の座標は Yotsukura・Sayre 1976)。

  dc/dx = d/dp[ (D h^2 V / Q^2) dc/dp ],   D = mix × h u*,   h u* = sqrt(g) n V h^(5/6)

  V 水深平均の流速、h 水深、Q 流量、n Manning の粗度、u* 摩擦速度。D は、計算本体の wq_disp_t = mix と同じ。
  報告書の計算(20 本の流管)と同じ考え方の式で、流れには、計測からの仮定ではなく ENCflow の計算の結果を使う。

流れの方向に、計算の格子の列ごとに陰解法で進む。横断の数値拡散はない。流れの方向の混合は入っていないが、一定の速さで入れ
続けた定常の分布には効かない。
"""
import numpy as np

G = 9.8


def tridiagonal(e, b):
    """(1 + 拡散) c = b を解く。e は流管の境の交換の係数(対称な三重対角行列)"""
    m = len(b)
    diag = np.ones(m)
    diag[:-1] += e
    diag[1:] += e
    c, d = np.zeros(m), np.zeros(m)
    c[0], d[0] = -e[0] / diag[0], b[0] / diag[0]
    for i in range(1, m):
        w = diag[i] + e[i - 1] * c[i - 1]
        c[i] = -e[i] / w if i < m - 1 else 0.0
        d[i] = (b[i] + e[i - 1] * d[i - 1]) / w
    for i in range(m - 2, -1, -1):
        d[i] -= c[i] * d[i + 1]
    return d


def march(x, n, h, v, rn, mix, start, at, tubes=400, extra=0.0):
    """濃度の分布を下流へ進めて求める。
    x: 列の位置 (m)、n: 行の位置 (m。右岸から左岸へ増える)、h・v: 水深と流れの方向の流速 [行, 列]
    start: (始める位置 x, n の並び, 速さ g/s の並び)、at: 濃度を返す位置 x の並び、extra: D に足す一定の値 (m2/s)
    返り値: at ごとの (行の位置での濃度 g/m3)"""
    dn = n[1] - n[0]
    q = np.maximum(h * v, 0.0) * dn
    total = q.sum(axis=0)
    edge = np.vstack([np.zeros(len(x)), np.cumsum(q, axis=0)]) / total              # セルの境の p
    mid = 0.5 * (edge[1:] + edge[:-1])
    d = mix * np.sqrt(G) * rn * np.maximum(v, 0) * np.maximum(h, 0) ** (5 / 6) + extra
    e = np.where(h > 0.01, d * h ** 2 * np.maximum(v, 0), 0.0) / total ** 2
    face, dp = np.arange(1, tubes) / tubes, 1.0 / tubes
    k0 = int(np.searchsorted(x, start[0]))
    c = np.zeros(tubes)
    for y, rate in zip(start[1], start[2]):                                         # 入れる所の流管(両隣に分ける)
        r = np.interp(y, n[0] - dn / 2 + np.arange(len(n) + 1) * dn, edge[:, k0]) * tubes - 0.5
        i = int(np.clip(np.floor(r), 0, tubes - 2))
        w = float(np.clip(r - i, 0.0, 1.0))
        c[i] += (1 - w) * rate
        c[i + 1] += w * rate
    c /= total[k0] * dp
    out, before, wanted = [], (start[0], c), list(at)
    pos = start[0]
    for k in range(k0, len(x)):
        step = x[k] - pos
        if step > 0:
            p, uniq = np.unique(mid[:, k], return_index=True)
            c = tridiagonal(np.interp(face, p, e[uniq, k]) * step / dp ** 2, c)
            pos = x[k]
        while wanted and pos >= wanted[0]:                                          # 前の列との間を直線でつなぐ
            a = (wanted.pop(0) - before[0]) / max(pos - before[0], 1e-9)
            now = (1 - a) * before[1] + a * c
            out.append(np.interp(mid[:, k], (np.arange(tubes) + 0.5) * dp, now))
        if not wanted:
            break
        before = (pos, c)
    return out


def check():
    """幅 200 m・水深 2.8 m・流速 1.7 m/s の一様な水路の点源と、岸で反射する解析解の比べ"""
    n, x = (np.arange(100) + 0.5) * 2.0, np.arange(0.0, 10100.0, 16.0)
    h, v, rn, y0, rate = 2.8, 1.7, 0.016, 60.0, 1.97
    d = 0.6 * np.sqrt(G) * rn * v * h ** (5 / 6)
    at = (500.0, 1000.0, 3000.0, 10000.0)
    res = march(x, n, np.full((100, len(x)), h), np.full((100, len(x)), v), rn, 0.6, (0.0, [y0], [rate]), at, tubes=800)
    for s, c in zip(at, res):
        exact = sum(np.exp(-(n - y - 400.0 * i) ** 2 * v / (4 * d * s)) for i in range(-6, 7) for y in (y0, -y0))
        exact *= rate / (h * np.sqrt(4 * np.pi * d * s * v))
        print(f"x = {s:6.0f} m: peak {c.max():.5f} g/m3, analytic {exact.max():.5f}, "
              f"largest difference {100 * np.abs(c - exact).max() / exact.max():.1f} % of the peak")


if __name__ == "__main__":
    check()
