#!/usr/bin/env python3
"""test/wqdisp の判定(水質の分散 wq_disp_l・wq_disp_t。developer.md §242。Python の標準ライブラリだけ)。

  python3 Check_wqdisp.py        result_<構成>/ を判定する(構成は param_<構成>.txt。名前の末尾の off は分散なし、
                                 rivergv は river に家屋の空隙率 0.5 を足したもの)

読むもの: 分布 C(mg/L)・H(m)(float32、北端の行が先頭)、測線 probes/、台帳 wq.csv、画面の記録 Screen_<構成>.log。
条件は make_wqdisp.py と設定ファイルから読む。
理論: 流れの方向 D_L = wq_disp_l × h u*、横断の方向 D_T = wq_disp_t × h u*(wq_diff はその上に足す)。一定の係数で
広がる雲の 2 次のモーメント(濃度 × 水深の重み)は、方向ごとに 2 D t ずつ増える。1 次風上の構成では、分散の有無だけが
違う 2 つの計算の増分の差が、格子の数値拡散を打ち消して、分散の分だけになる。

判定(K = モーメントの増分 ÷ 2 Δt):
  (1) 一様流      u00・u22・u45・iso の K(あり)− K(なし)が、流れの方向で D_L、横断の方向で D_T、混合の成分で 0 と、
                  D_L の TOL_K 倍以内で一致(どの出力の間隔でも)
  (2) 上限        over の K の差が、理論の (上限 ÷ 安定数) 倍と、同じ許容で一致
  (3) 角ばった雲  sharp の濃度が 0 以上 100 mg/L 以下。最後の 20 秒の K が、流れの方向で D_L の TOL_SL 倍以内、
                  横断の方向で D_T の 1 倍以上 MAX_ST 倍以下
  (4) 型 3 の辺   edge のどの行・列も同じ分布のまま(TOL_U mg/L 以内)。4 辺に接する行・列の前線の K の差と、分散で辺を
                  出入りした量が、理論の TOL_K 倍以内で一致
  (5) 1 セル幅    river・rivergv の川に沿った K の差が、まっすぐな川 4 本で D_L の TOL_RS 倍以内、曲がる川で TOL_RB 倍以内で一致
  (6) 堤防        river・rivergv の堤防の外の水の濃度が、終わりまで 0 のまま
  (7) 10 km の川  long の濃度の山が、1 次元の解析解の、まっすぐな川と斜めの川で 1 ± TOL_P 倍、曲がる川で RNG_B の範囲
  (8) 台帳        どの構成でも、初めの量 + 入った量 − 出た量 = 残りの量(TOL_M 倍以内)
  (9) 警告        over だけに、分散を抑えたことの警告が出る
終了コード: 0 = すべて合格、1 = 不合格がある、2 = 判定する結果が読めない
"""
import array
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import make_wqdisp as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOL_K = 1.0e-4
TOL_U = 1.0e-3
TOL_SL = 0.03
MAX_ST = 1.5
TOL_RS = 1.0e-3
TOL_RB = 0.03
TOL_P = 0.06
RNG_B = (0.80, 1.06)
TOL_M = 1.0e-6
LIMIT = 0.5                                        # 陽解法の安定数の上限(m_swflow_enc)
WARN = "swflow_enc: the dispersion of water quality (wq_disp_l, wq_disp_t)"
FLOWS = ("u00", "u22", "u45", "iso", "over", "sharp")
CASES = FLOWS + ("edge", "river", "rivergv", "long")
OFF = ("u00off", "u22off", "u45off", "edgeoff", "riveroff", "rivergvoff", "longoff")

_ok = True


def judge(good, text):
    global _ok
    _ok = _ok and good
    print(("  ok   " if good else "  FAIL ") + text)
    return good


def grid(case, name, k, nx, ny):
    """result_<case>/<name><k>.bil の行のリスト(北端の行が先頭)。計算の外・乾いたセルの濃度(欠測)は 0"""
    a = array.array("f")
    with open(os.path.join(HERE, "result_%s" % case, "%s%04d.bil" % (name, k)), "rb") as f:
        a.fromfile(f, nx * ny)
    return [[0.0 if v < -1.0e30 else v for v in a[j * nx:(j + 1) * nx]] for j in range(ny)]


def coef(tag):
    """設定ファイルの分散の係数 (D_L, D_T) と wq_diff (m2/s)。wq_disp_l を省くと、どの向きにも D_T"""
    p = M.params(tag)
    dt = float(p.get("wq_disp_t", 0.0)) * M.HUS
    dl = float(p["wq_disp_l"]) * M.HUS if "wq_disp_l" in p else dt
    return dl, dt, float(p.get("wq_diff", 0.0))


def times(tag):
    p = M.params(tag)
    return [k * float(p["dt_file"]) for k in range(int(round(float(p["tt"]) / float(p["dt_file"]))) + 1)]


def moments(case, geo, k):
    """雲の 2 次の中心モーメント (流れの方向, 横断の方向, 混合) (m2)"""
    c = M.FLOW[geo]
    lon, lat = M.coords(c)
    cc, hh = (grid(case, q, k, c["nx"], c["ny"]) for q in "CH")
    w = [[a * b for a, b in zip(r, s)] for r, s in zip(cc, hh)]
    m0 = math.fsum(map(math.fsum, w))
    mean = [math.fsum(a * b for r, s in zip(w, x) for a, b in zip(r, s)) / m0 for x in (lon, lat)]
    acc = lambda x, y, p, q: math.fsum(a * (b - p) * (d - q) for r, s, t in zip(w, x, y)
                                       for a, b, d in zip(r, s, t) if a) / m0
    return acc(lon, lon, mean[0], mean[0]), acc(lat, lat, mean[1], mean[1]), acc(lon, lat, mean[0], mean[1])


def growth(case, geo, t):
    """出力の間隔ごとの K = モーメントの増分 ÷ 2 Δt [(流れの方向, 横断の方向, 混合)]"""
    m = [moments(case, geo, k) for k in range(len(t))]
    return [tuple((b - a) / (2 * (t[k + 1] - t[k])) for a, b in zip(m[k], m[k + 1])) for k in range(len(t) - 1)]


def snum(tag, geo):
    """陽解法の安定数 2 Σ|W| Δt(8 近傍の重み 4 組。D_L/D_T が小さく、どの重みも負にならない)"""
    c, (dl, dt, _d) = M.FLOW[geo], coef(tag)
    a = math.radians(c["deg"])
    s = (dl - dt) * abs(math.sin(a) * math.cos(a)) / (c["dx"] * c["dy"])
    wx = (dt + (dl - dt) * math.cos(a) ** 2) / c["dx"] ** 2 - s
    wy = (dt + (dl - dt) * math.sin(a) ** 2) / c["dy"] ** 2 - s
    return 2 * (abs(wx) + abs(wy) + s) * float(M.params(tag)["dt"])


def check_flow(tag, geo, factor=1.0):
    dl, dt, dc = coef(tag)
    want = (dl * factor + dc, dt * factor + dc, 0.0)
    t = times(tag)
    on, off = growth(tag, geo, t), growth(geo + "off", geo, t)
    diff = [tuple(a - b for a, b in zip(p, q)) for p, q in zip(on, off)]
    worst = max(abs(a - b) for r in diff for a, b in zip(r, want)) / want[0]
    last = diff[-1]
    judge(worst <= TOL_K, "uniform:  %-4s along %.4f (theory %.4f), across %.4f (theory %.4f), mixed %.4f m2/s "
          "(largest difference %.1e of D_L, at most %.0e)" % (tag, last[0], want[0], last[1], want[1], last[2], worst, TOL_K))


def check_over():
    s = snum("over", "u22")
    print("  the stability number of the dispersion in over is %.3f; the limit is %.2f" % (s, LIMIT))
    check_flow("over", "u22", LIMIT / s)


def check_sharp():
    c = M.FLOW["sharp"]
    t = times("sharp")
    lo, hi = 1.0e30, -1.0e30
    for k in range(len(t)):
        g = grid("sharp", "C", k, c["nx"], c["ny"])
        lo, hi = min(lo, min(map(min, g))), max(hi, max(map(max, g)))
    judge(lo >= 0.0 and hi <= 100.0, "sharp:    concentration between %.1e and %.4f mg/L (must stay within 0-100)" % (lo, hi))
    dl, dt, _d = coef("sharp")
    k = growth("sharp", "sharp", t)[-1]
    judge(abs(k[0] / dl - 1) <= TOL_SL, "sharp:    along the flow %.3f times D_L (within %.2f of 1)" % (k[0] / dl, TOL_SL))
    judge(1.0 <= k[1] / dt <= MAX_ST, "sharp:    across the flow %.3f times D_T (1 to %.2f; the excess is the price of the limiter)"
          % (k[1] / dt, MAX_ST))


def front(p, d):
    """前線の幅の 2 乗 (m2): 間隔 d (m) で並ぶ濃度 p の、隣との差を重みにした位置の 2 次の中心モーメント"""
    w = [a - b for a, b in zip(p, p[1:])]
    m0 = math.fsum(w)
    mean = math.fsum(a * k for k, a in enumerate(w)) / m0
    return math.fsum(a * (k - mean) ** 2 for k, a in enumerate(w)) / m0 * d * d


def edge_coef(t0, t1):
    """edge の、時刻 t0〜t1 の平均の (D_xx, D_yy, |D_xy|) (m2/s)
    水平な底の一様流は、底の摩擦だけで V = U/(1 + g n² U t/h^(4/3)) と遅くなる。係数は、ステップの初めの流速で決まる"""
    dl, dt, _d = coef("edge")
    step = float(M.params("edge")["dt"])
    fr = M.GRAV * M.N ** 2 * M.U / M.H ** (4.0 / 3.0)
    n = int(round((t1 - t0) / step))
    v = math.fsum(1.0 / (1.0 + fr * (t0 + k * step)) for k in range(n)) / n
    a = math.radians(M.FLOW["edge"]["deg"])
    return (v * (dt + (dl - dt) * math.cos(a) ** 2), v * (dt + (dl - dt) * math.sin(a) ** 2),
            v * (dl - dt) * abs(math.sin(a) * math.cos(a)))


def ledger(case):
    """台帳 wq.csv の行(列の名前 → 値。出入りは計算の初めからの累計)"""
    with open(os.path.join(HERE, "result_%s" % case, "wq.csv"), encoding="utf-8") as f:
        return [{k.strip(): float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def check_edge():
    c, t = M.FLOW["edge"], times("edge")
    g = [[grid(case, "C", k, c["nx"], c["ny"]) for k in range(len(t))] for case in ("edge", "edgeoff")]
    worst = max(abs(v - r[0] - h + q[0][0]) for q in g[0] for r in q for v, h in zip(r, q[0]))
    judge(worst <= TOL_U, "edges:    every row and every column keeps the same profile (largest difference %.1e mg/L, at most %.0e)"
          % (worst, TOL_U))
    line = (("north", c["dx"], 0, lambda q: q[0]), ("south", c["dx"], 0, lambda q: q[-1]),
            ("west", c["dy"], 1, lambda q: [r[0] for r in q]), ("east", c["dy"], 1, lambda q: [r[-1] for r in q]))
    text, worst = [], 0.0
    for name, d, n, cut in line:
        v = [[front(cut(q), d) for q in r] for r in g]
        k = [((v[0][m + 1] - v[0][m]) - (v[1][m + 1] - v[1][m])) / (2 * (t[m + 1] - t[m])) for m in range(len(t) - 1)]
        want = [edge_coef(t[m], t[m + 1])[n] for m in range(len(t) - 1)]
        worst = max([worst] + [abs(a / b - 1) for a, b in zip(k, want)])
        text.append("%s %.4f" % (name, k[-1]))
    judge(worst <= TOL_K, "edges:    K of the fronts in the rows and columns at the four edges: %s m2/s (theory %.4f along x, "
          "%.4f along y; largest difference %.1e, at most %.0e)"
          % (", ".join(text), edge_coef(t[-2], t[-1])[0], edge_coef(t[-2], t[-1])[1], worst, TOL_K))
    want = 2 * edge_coef(t[0], t[-1])[2] * M.H * M.DC * (t[-1] - t[0])      # 出る辺・入る辺が 2 つずつ
    on, off = ledger("edge")[-1], ledger("edgeoff")[-1]
    got = [on[k] - off[k] for k in ("out_edge_g", "in_edge_g")]
    judge(max(abs(x / want - 1) for x in got) <= TOL_K, "edges:    the dispersion carries %.0f g out and %.0f g in through the four edges "
          "(theory %.0f g each)" % (got[0], got[1], want))


def along(case, cells, k, nx, ny):
    """川に沿った 2 次の中心モーメント (m2)"""
    cc, hh = (grid(case, q, k, nx, ny) for q in "CH")
    w = [(cc[j - 1][i - 1] * hh[j - 1][i - 1], s) for i, j, s in cells]   # 1 本の川の中では、川幅もセルの幅も同じ
    m0 = math.fsum(a for a, _s in w)
    mean = math.fsum(a * s for a, s in w) / m0
    return math.fsum(a * (s - mean) ** 2 for a, s in w) / m0


def check_river(tag):
    cells, (nx, ny) = M.river_cells()
    dl, _dt, _dc = coef("river")
    t = times("river")
    for name, _pat, _w, _bank in M.RIVERS:
        v = [[along(c, cells[name], k, nx, ny) for k in range(len(t))] for c in (tag, tag + "off")]
        r = [((v[0][k + 1] - v[0][k]) - (v[1][k + 1] - v[1][k])) / (2 * (t[k + 1] - t[k])) / dl for k in range(len(t) - 1)]
        tol = TOL_RB if name == "bend" else TOL_RS
        judge(max(abs(x - 1) for x in r) <= tol, "%-9s %-6s along the river %.4f to %.4f times D_L (within %g of 1)"
              % (tag + ":", name, min(r), max(r), tol))
    j = cells["levee"][0][1]
    worst = max(abs(c) for k in range(len(t)) for q, row in enumerate(grid(tag, "C", k, nx, ny), 1)
                if q != j and abs(q - j) <= 3 for c in row)
    judge(worst == 0.0, "%-9s the water outside the levees stays at 0 mg/L (largest %.1e)" % (tag + ":", worst))


def exact(x, t, u, d, dur):
    """1 次元の無限に長い川の、強さ M'(g/s)の点源が時刻 0 から dur まで続くときの濃度 ÷ (M'/Q)(x > 0)"""
    def cont(t):
        if t <= 0:
            return 0.0
        s = 2 * math.sqrt(d * t)
        z, e = (x + u * t) / s, u * x / d
        if z > 5:                                  # exp(ux/D) erfc(z) を漸近展開で(指数を先にまとめる)
            b = math.exp(e - z * z) / (z * math.sqrt(math.pi)) * (1 - 1 / (2 * z * z) + 3 / (4 * z ** 4))
        else:
            b = math.exp(e) * math.erfc(z)
        return 0.5 * (math.erfc((x - u * t) / s) - b)
    return cont(t) - cont(t - dur)


def probe(case, n):
    """測線 n の [(時刻 s, 濃度 mg/L)]"""
    rows, names = [], []
    with open(os.path.join(HERE, "result_%s" % case, "probes", "probe%04d.csv" % n), encoding="utf-8") as f:
        for line in f:
            v = [x.strip() for x in line.lstrip("#").split(",")]
            if line.startswith("#"):
                names = v
            elif len(v) > 1:
                rows.append((float(v[names.index("t(min)")]) * 60, float(v[names.index("C(mg/L)")])))
    return rows


def long_theory():
    """長い川の組の、流速・分散係数・初めの濃度 M'/Q(mg/L)・注入の時刻と長さ (s)"""
    u = M.LNG["h"] ** (2.0 / 3.0) * math.sqrt(M.LNG["slope"]) / M.N
    d = float(M.params("long")["wq_disp_l"]) * math.sqrt(M.GRAV) * M.N * u * M.LNG["h"] ** (5.0 / 6.0)
    return u, d, 1000.0 / (u * M.LNG["h"] * M.LNG["width"]), 600.0, 600.0


def check_long():
    u, d, c0, t0, dur = long_theory()
    n = 0
    for name, (_head, src, probes) in M.place_long().items():
        r, ro = [], []
        for p in probes:
            n += 1
            on, off = probe("long", n), probe("longoff", n)
            top = max(c0 * exact(p[2] - src[2], t - t0, u, d, dur) for t, _c in on)
            r.append(max(c for _t, c in on) / top)
            ro.append(max(c for _t, c in off) / top)
        lo, hi = RNG_B if name == "bend" else (1 - TOL_P, 1 + TOL_P)
        judge(all(lo <= x <= hi for x in r), "10 km:    %-8s peak / analytical %.3f %.3f %.3f at 2.5, 5, 10 km (%.2f to %.2f); "
              "without the dispersion %.2f %.2f %.2f" % ((name,) + tuple(r) + (lo, hi) + tuple(ro)))


def check_ledger(cases):
    worst = 0.0
    for c in cases:
        rows = ledger(c)
        start = rows[0]["mass_surface_g"]
        came = [r["in_point_g"] + r["in_edge_g"] for r in rows]
        for r, x in zip(rows, came):
            worst = max(worst, abs(start + x - r["out_edge_g"] - r["mass_surface_g"]) / (start + came[-1]))
    judge(worst <= TOL_M, "ledger:   start + inputs - outputs = what remains in all %d runs (largest difference %.1e, at most %.0e)"
          % (len(cases), worst, TOL_M))


def check_warnings(cases):
    seen = []
    for c in cases:
        with open(os.path.join(HERE, "Screen_%s.log" % c), encoding="utf-8", errors="replace") as f:
            if any(WARN in line for line in f):
                seen.append(c)
    judge(seen == ["over"], "warnings: the dispersion was reduced in %s (expected: over only)" % (", ".join(seen) or "no run"))


def main():
    print("=== Check_wqdisp: dispersion of water quality along and across the flow ===")
    for tag, geo in (("u00", "u00"), ("u22", "u22"), ("u45", "u45"), ("iso", "u22")):
        check_flow(tag, geo)
    check_over()
    check_sharp()
    check_edge()
    check_river("river")
    check_river("rivergv")
    check_long()
    check_ledger(CASES + OFF)
    check_warnings(CASES + OFF)
    return 0 if _ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, EOFError, KeyError, IndexError, ValueError) as e:
        print("ERROR: cannot read the results (run ./Run.sh first): %s: %s" % (type(e).__name__, e), file=sys.stderr)
        sys.exit(2)
