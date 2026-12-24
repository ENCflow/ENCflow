#!/usr/bin/env python3
# driftwood 構成 7・7′: 規定底面運動(fn_bedmotion)の変位を、侵食連行の侵食に数えないことの検定
#   全セルを同じだけ動かすと、流れも侵食も構成 1 と変わらない。流木の台帳と終了時の状態を構成 1(result/・save/)と
#   比べる。
#     (1) 台帳: 全部の出力時刻で、侵食連行で流木になった量(rec_ero_m3)と残った立木(vol_stock_m3)が構成 1 と
#         TOL_V 以内。構成 1 で立木が流木になる(> MIN_REC)ことも確かめる
#     (2) 終了時の hd・wd・wst(driftwood.dat)が、全セルで構成 1 と TOL 以内
#     (3) 終了時の地盤高が、全セルで構成 1 の地盤高 + 変位 D に TOL 以内、水深が構成 1 と TOL 以内
#   侵食を測る基準の地盤高が一緒に動かないと、沈下では最初の出力までに全部が流木になり、隆起では 1 本もならない
#   使い方: Check_bedmotion.py <result> <save> <D>   (D は変位 m。沈下が負)
import sys
from Check_woodjam import read_rle_array
from make_bed import NX, NY

TOL, TOL_V, MIN_REC = 1.0e-9, 1.0e-6, 1.0e-3


def table(d):
    with open(d + "/driftwood.csv") as f:
        rows = [ln.strip().split(",") for ln in f if ln.strip()]
    return rows[0], [[float(v) for v in r] for r in rows[1:]]


def arrays(name, n):
    with open(name, "rb") as f:
        return [read_rle_array(f, NX * NY) for _ in range(n)]


def dmax(a, b, d=0.0):
    return max(abs(x - (y + d)) for x, y in zip(a, b))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: Check_bedmotion.py <result> <save> <D>")
    rdir, sdir, D = sys.argv[1], sys.argv[2], float(sys.argv[3])
    col, a = table(rdir)
    col0, b = table("result")
    assert col == col0 and [r[0] for r in a] == [r[0] for r in b], "the ledgers have different columns or times"
    kr, ks = col.index("rec_ero_m3"), col.index("vol_stock_m3")
    d1 = max(max(abs(x[k] - y[k]) for k in (kr, ks)) for x, y in zip(a, b))
    ok1 = d1 < TOL_V and b[-1][kr] > MIN_REC
    print("(1) ledger               : max |rec_ero, vol_stock - config. 1| over %d times = %.1e m3 (tol %.0e); recruited %.4f m3, config. 1 %.4f m3 : %s"
          % (len(a), d1, TOL_V, a[-1][kr], b[-1][kr], "PASS" if ok1 else "FAIL"))
    d2 = max(dmax(x, y) for x, y in zip(arrays(sdir + "/driftwood.dat", 3), arrays("save/driftwood.dat", 3)))
    ok2 = d2 < TOL
    print("(2) final driftwood      : max |hd, wd, wst - config. 1| = %.1e m (tol %.0e) : %s" % (d2, TOL, "PASS" if ok2 else "FAIL"))
    (h, z), (h0, z0) = arrays(sdir + "/state.dat", 2), arrays("save/state.dat", 2)
    dz, dh = dmax(z, z0, D), dmax(h, h0)
    ok3 = dz < TOL and dh < TOL
    print("(3) final ground, depth  : max |z - (z of config. 1 %+g m)| = %.1e m, max |h - h of config. 1| = %.1e m (tol %.0e) : %s"
          % (D, dz, dh, TOL, "PASS" if ok3 else "FAIL"))
    ok = ok1 and ok2 and ok3
    print("== driftwood bed motion check (%s): %s ==" % (rdir, "PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)
