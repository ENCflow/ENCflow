#!/usr/bin/env python3
# test/chichibu_icmap の水収支の検定(標準ライブラリだけ。reference との比較とは独立)。
#   python3 Check_icmap.py [結果のディレクトリ(既定 result)]
#
# 境界は壁で、浸透・蒸発散・流出はない。固定遮断率のモデル(f_icmodel = 1)は、セル i の雨のうち α_i を遮断して
# 地表に落とさないので、領域平均の貯留高 S は、流域平均の遮断率 ᾱ(領域マスクの有効セルの平均)を使って
#     S(t) = (1 − ᾱ) P(t)
# になる(P は累積雨量)。P は、計算が与えるとおり、降雨強度を dt_prupdate(既定 1 分)ごとに更新して、その間は
# 一定に保った累積にする(更新するステップの強度は、そのステップの終わりの時刻 t_n + dt で評価する)。
# 分布ファイルの帯配布が窓の原点の分ずれると、帯が受け取る α が変わって S が数 % ずれる(README の理論)。
#   判定: Log.txt の全行で |S − (1 − ᾱ) P| <= TOL
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOL = 1.0e-9                      # 許容 (m)。倍精度で印字の桁(1e-14 m)まで一致する値に対し、十分に緩く、
                                  # 窓の原点のずれ(1 時間で数 mm)よりはるかに小さい


def param(text, key):
    """param.txt の 'key = 値' を読む(! で始まる行・行末の ! 以降は無視)。"""
    for ln in text.splitlines():
        ln = ln.split("!")[0].strip()
        m = re.match(r"%s\s*=\s*(.+)$" % re.escape(key), ln)
        if m:
            return m.group(1).strip().strip("'\"")
    return None


def seconds(s):
    """'2.5 sec'・'1 min' などを秒にする。"""
    v, unit = s.split()
    return float(v) * {"sec": 1.0, "min": 60.0, "hour": 3600.0}[unit]


def prval(text):
    """prval(:,k) = 分, mm/h の折れ線 → [(分, mm/h)]"""
    pts = []
    for ln in text.splitlines():
        ln = ln.split("!")[0]
        m = re.match(r"\s*prval\(:,\s*\d+\)\s*=\s*([-\d.eE+]+)\s*,\s*([-\d.eE+]+)", ln)
        if m:
            pts.append((float(m.group(1)), float(m.group(2))))
    return pts


def intensity(t_s, pts):
    """降雨強度 (mm/h)。prval の折れ線を線形補間(範囲の外は端の値)。"""
    t = t_s / 60.0
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, r0), (t1, r1) in zip(pts[:-1], pts[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return pts[-1][1]


def rain_held(t_s, pts, dt, upd):
    """計算が与える累積雨量 (mm)。強度を upd 秒ごとに更新し、その間は一定に保つ。"""
    n_full = int(t_s // upd)
    acc = sum(intensity(n * upd + dt, pts) * upd for n in range(n_full))
    acc += intensity(n_full * upd + dt, pts) * (t_s - n_full * upd)
    return acc / 3600.0


def grid(path):
    return [[float(v) for v in ln.split()] for ln in open(path) if ln.strip()]


def main():
    rdir = sys.argv[1] if len(sys.argv) > 1 else "result"
    text = open(os.path.join(HERE, "param.txt"), encoding="utf-8").read()
    data = os.path.join(HERE, param(text, "dir_data"))
    dt = seconds(param(text, "dt_c"))
    upd = 60.0 * float(param(text, "dt_prupdate") or 1.0)
    pts = prval(text)
    mask = grid(os.path.join(data, param(text, "fn_mask")))
    alpha = grid(os.path.join(data, param(text, "fn_icalpha")))
    vals = [a for mrow, arow in zip(mask, alpha) for m, a in zip(mrow, arow) if m > 0]
    abar = sum(vals) / len(vals)
    print("basin-mean interception ratio ᾱ = %.6f (%d active cells); rainfall intensity updated every %.0f s (dt = %g s)" % (abar, len(vals), upd, dt))
    ok, worst = True, 0.0
    for ln in open(os.path.join(HERE, rdir, "Log.txt")):
        p = ln.split()
        if len(p) < 3 or ":" not in p[0]:
            continue
        h, m, s = p[0].split(":")
        t = int(h) * 3600 + int(m) * 60 + float(s)
        S = float(p[2])
        pred = (1.0 - abar) * rain_held(t, pts, dt, upd) / 1000.0
        d = abs(S - pred)
        worst = max(worst, d)
        ok = ok and d <= TOL
        print("  t = %6.0f s: S = %.14f m, (1 − ᾱ) P = %.14f m, difference %.1e m" % (t, S, pred, d))
    print("== chichibu_icmap water balance: max |S − (1 − ᾱ) P| over all rows %.1e m (<= %.0e) : %s =="
          % (worst, TOL, "PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
