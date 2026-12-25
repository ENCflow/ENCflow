#!/usr/bin/env python3
"""test/gateflow の判定(壁の口を通る流れの流量。&list_enc の f_opening_dynamic = 4。developer.md §232。
Python の標準ライブラリだけ)。

  python3 Check_gateflow.py        result_*_v4(f_opening_dynamic = 4)を判定し、result_*_v3(= 3。既定)の同じ量を並べる

読むもの: result_<格子>_v<値>/ の H・u・v・m・n(float32、北端の行が先頭)。幾何と条件は make_gateflow.py。
流量係数 C は、与えた流量 Q と、口の手前(3b〜4b 上流)の断面の全水頭 E の限界流の流量の比(b は口の幅):
  C = Q / (√(8/27) √g b E^(3/2)),   E = h + V²/2g(h は断面の平均の水深、V = Q/(5b h)。最後の 4 回の出力の平均)
C_ref は、細かい格子の浅水流の解(fv_ref.csv。口を 32 セルで解いた値)を、壁の厚さ ÷ b で内挿したもの

判定(f_opening_dynamic = 4):
  (1) 定常            最後の 4 回の出力の E の変動(最大 − 最小)÷ 平均 ≤ TOL_STD
  (2) 格子に沿う口    │C/C_ref − 1│ ≤ TOL_C(口 1〜8 セル × 壁の厚さ 1〜8 セルの 12 本)
  (3) 向き            西・南・北へ流れる水路の C が、東へ流れる同じ形の水路の C と TOL_DIR 以内で一致
  (4) 斜めの口        18.4°・26.6°・36.9° のそれぞれで、格子の上の置き方 5 通りの C/C_ref の平均が 1 ± TOL_C、
                      1 つずつは OB_LO 以上で、f_opening_dynamic = 3 の C より TOL_UP を超えて大きくならない
  (5) 壁の高さ        水が越える高さの壁(E0 の 0.2〜0.95 倍)では、次に高い壁の E の方が大きく、水が越えない高さの壁
                      (1.1・1.5 倍)の E は、領域外の壁の E と TOL_H 以内で一致
  (6) 働かない形      まっすぐな水路・谷・一様な斜面・1 セルだけ突き出た壁の全出力が、f_opening_dynamic = 3 と一致
                      (同じ float32)。流れがなければ判定の意味がないので、どの形でも流速が V_LO 以上になることも確かめる
  (7) 仮想壁面の壁    壁を仮想壁面(川の堤防・水田の畦畔・海岸堤防)で囲んだ水路の E が、同じ形の、標高の高い壁(E0 の
                      1.5 倍)の E と TOL_W 以内で一致(= 3 でも同じ)
f_opening_dynamic = 3 の記録(判定が違いを見分けることの確認):
  (8) 口が 1・2 セルで壁の厚さが 1 セルの 2 本の C/C_ref が O_LO 以上
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from make_gateflow import DX, G, HEIGHTS, QC, SIZES, angle, flow, layout, norm, width  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_STD = 0.02
TOL_C = 0.08
TOL_DIR = 1.0e-4
OB_LO, TOL_UP = 0.88, 0.02
TOL_H = 0.03
V_LO = 1.0
TOL_W = 1.0e-6
O_LO = 1.4
NB_REF = 32                                       # C_ref に使う、口を割るセルの数(fv_ref.csv)
LAST = {"gate": 9, "oblique": 7, "height": 8, "vwall": 8, "plain": 4}     # 最後の出力の番号(param_*.txt の tt ÷ dt_file と対)
VARS = ("H", "u", "v", "m", "n")


def grid(name, var, k, nx, ny):
    """result_<name>/<var><k>.bil の行のリスト(北端の行が先頭)。"""
    a = array.array("f")
    with open(os.path.join(HERE, "result_" + name, "%s%04d.bil" % (var, k)), "rb") as f:
        a.fromfile(f, nx * ny)
    if sys.byteorder != "little":
        a.byteswap()
    return [a[j * nx:(j + 1) * nx] for j in range(ny)]


def reference():
    """fv_ref.csv: {口を割るセルの数: [(壁の厚さ ÷ b, C), …]}。"""
    res = {}
    for line in open(os.path.join(HERE, "fv_ref.csv"), encoding="utf-8"):
        if line[0].isdigit():
            a, nb, c = line.split(",")
            res.setdefault(int(nb), []).append((float(a), float(c)))
    return {k: sorted(v) for k, v in res.items()}


def c_ref(ref, t, nb=NB_REF):
    """壁の厚さ ÷ b が t の口の C(表の範囲の外は端の値)。"""
    v = ref[nb]
    if t <= v[0][0]:
        return v[0][1]
    for (t0, c0), (t1, c1) in zip(v, v[1:]):
        if t <= t1:
            return c0 + (c1 - c0) * (t - t0) / (t1 - t0)
    return v[-1][1]


def gates(name, val, ref):
    """格子 name の水路ごとの測定値の一覧。"""
    nx, ny, blocks = layout(name)
    ks = range(LAST[name] - 3, LAST[name] + 1)
    H = [grid("%s_v%d" % (name, val), "H", k, nx, ny) for k in ks]
    out = []
    for b, j0, cs in blocks:
        q, bw = flow(b), width(b) * DX
        cells = [(i, j0 + j) for (i, j), c in cs.items() if c["meas"]]
        es = []
        for x in H:
            h = math.fsum(x[j][i] for i, j in cells) / len(cells)
            es.append(h + (q / (5 * bw * h)) ** 2 / (2 * G))
        e = math.fsum(es) / len(es)
        out.append(dict(b, E=e, std=(max(es) - min(es)) / e, C=q / (QC * bw * e ** 1.5), ref=c_ref(ref, b["a"] / b["c"]),
                        angle=angle(b["v"]), width=width(b), thick=b["a"] * norm(b["v"])))
    return out


def plain(val):
    """plain の全出力 {(変数, 出力の番号): 行のリスト}。"""
    nx, ny, _ = layout("plain")
    return {(v, k): grid("plain_v%d" % val, v, k, nx, ny) for v in VARS for k in range(1, LAST["plain"] + 1)}


def speeds(res):
    """plain の形ごとの、全出力の流速の最大 (m/s)。"""
    return [max(math.hypot(res["u", k][j0 + j][i], res["v", k][j0 + j][i]) for k in range(1, LAST["plain"] + 1) for i, j in cs)
            for _, j0, cs in layout("plain")[2]]


def main():
    try:
        ref = reference()
        gt = {v: gates("gate", v, ref) for v in (3, 4)}
        ob = {v: gates("oblique", v, ref) for v in (3, 4)}
        ht = {v: gates("height", v, ref) for v in (3, 4)}
        vw = {v: gates("vwall", v, ref) for v in (3, 4)}
        pl = {v: plain(v) for v in (3, 4)}
    except (OSError, EOFError) as e:
        print("Check_gateflow: cannot read the results: %s" % e, file=sys.stderr)
        return 2
    ok = True

    def judge(label, good, text):
        nonlocal ok
        ok = ok and good
        print("  %s %s: %s" % ("PASS" if good else "FAIL", label, text))

    n = len(SIZES)
    print("discharge coefficient C of the opening, and its ratio to the fine-grid shallow-water solution")
    print("  opening  wall thickness   reference   f_opening_dynamic = 4    = 3 (default)")
    for a, b in zip(gt[4][:n], gt[3][:n]):
        print("  %4d     %4d cell(s)        %.3f       %.3f (%.2f)           %.3f (%.2f)"
              % (a["c"], a["a"], a["ref"], a["C"], a["C"] / a["ref"], b["C"], b["C"] / b["ref"]))
    print("  oblique openings (axis angle, width, positions on the grid)")
    for ang in sorted(set(r["angle"] for r in ob[4])):
        for w in sorted(set(r["width"] for r in ob[4] if r["angle"] == ang)):
            x = {v: [r["C"] / r["ref"] for r in ob[v] if (r["angle"], r["width"]) == (ang, w)] for v in (3, 4)}
            print("  %4.1f deg %.2f cells:  = 4: %s    = 3: %s"
                  % (ang, w, " ".join("%.2f" % c for c in x[4]), " ".join("%.2f" % c for c in x[3])))

    runs = gt[4] + ob[4] + ht[4] + vw[4]
    judge("(1) steady", max(r["std"] for r in runs) <= TOL_STD,
          "range of the upstream head over the last four outputs %.4f <= %g (f_opening_dynamic = 3: %.4f)"
          % (max(r["std"] for r in runs), TOL_STD, max(r["std"] for r in gt[3] + ob[3] + ht[3] + vw[3])))
    x = {v: [r["C"] / r["ref"] for r in gt[v][:n]] for v in (3, 4)}
    judge("(2) openings along the grid", all(abs(c - 1) <= TOL_C for c in x[4]),
          "C / reference %.3f-%.3f within 1 +- %g in %d channels (f_opening_dynamic = 3: %.3f-%.3f)"
          % (min(x[4]), max(x[4]), TOL_C, n, min(x[3]), max(x[3])))
    d = max(abs(r["C"] / [q["C"] for q in gt[4][:n] if (q["c"], q["a"]) == (r["c"], r["a"])][0] - 1) for r in gt[4][n:])
    judge("(3) direction", d <= TOL_DIR, "difference of C between flows to the east and to the west, south and north "
          "%.1e <= %.0e" % (d, TOL_DIR))
    good, txt = True, []
    for ang in sorted(set(r["angle"] for r in ob[4] if r["angle"] < 44)):
        a, b = ([r["C"] / r["ref"] for r in ob[v] if r["angle"] == ang] for v in (4, 3))
        m = math.fsum(a) / len(a)
        good = good and abs(m - 1) <= TOL_C and min(a) >= OB_LO and all(p <= q + TOL_UP for p, q in zip(a, b))
        txt.append("%.1f deg %.3f (%.3f-%.3f; f_opening_dynamic = 3: %.3f)" % (ang, m, min(a), max(a), math.fsum(b) / len(b)))
    judge("(4) oblique openings", good, "mean C / reference of the five positions %s, within 1 +- %g; each >= %g and at most "
          "%g above f_opening_dynamic = 3" % (", ".join(txt), TOL_C, OB_LO, TOL_UP))
    e = [r["E"] for r in ht[4]]                  # 最後の 1 本が領域外の壁(MASK)
    rise = all(p["E"] < q["E"] for p, q in zip(ht[4][:-2], ht[4][1:-1]) if p["wall"] < 1)
    dry = [r["E"] / e[-1] - 1 for r in ht[4][:-1] if r["wall"] > 1]
    judge("(5) height of the wall", rise and max(map(abs, dry)) <= TOL_H,
          "upstream head %s m for walls %s times the given head: increasing; walls above the water %s from the masked wall "
          "(|.| <= %g)" % (" ".join("%.3f" % v for v in e[:-1]), " ".join("%g" % p for p in HEIGHTS),
                           " ".join("%+.4f" % v for v in dry), TOL_H))
    sp = speeds(pl[4])
    judge("(6) shapes the rule must not touch", pl[3] == pl[4] and min(sp) >= V_LO,
          "depth, velocity and discharge identical to f_opening_dynamic = 3: %s; largest speed %s m/s >= %g"
          % (pl[3] == pl[4], " ".join("%.1f" % v for v in sp), V_LO))
    top = {v: [r["E"] for r in ht[v] if r["wall"] == max(HEIGHTS)][0] for v in (3, 4)}      # 標高の高い壁
    d = {v: [abs(r["E"] / top[v] - 1) for r in vw[v]] for v in (3, 4)}
    judge("(7) virtual walls", max(d[3] + d[4]) <= TOL_W,
          "upstream head for walls made of levees, paddy ridges and seawalls differs from the wall of high ground by %s "
          "(f_opening_dynamic = 3: %s) <= %.0e" % (" ".join("%.1e" % x for x in d[4]), " ".join("%.1e" % x for x in d[3]), TOL_W))
    z = [r["C"] / r["ref"] for r in gt[3][:n] if r["c"] <= 2 and r["a"] == 1]
    judge("(8) f_opening_dynamic = 3 (record)", min(z) >= O_LO, "C / reference %s >= %g for openings of 1 and 2 cells in a "
          "one-cell wall" % (" ".join("%.2f" % c for c in z), O_LO))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
