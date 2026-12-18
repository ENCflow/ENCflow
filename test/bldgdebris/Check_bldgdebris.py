#!/usr/bin/env python3
# bldgdebris(家屋破壊・瓦礫ラスタ場)疎通・保存則検定
#   <savedir>/bldgdebris.dat(ゼロ抑制 RLE。developer.md §7)から
#   hbd, wbd, wbs, wbs0, gv0, gv を読み、
#     (1) 材積保存: |Σ(hbd + wbd)·gv + Σwbs − Σwbs0| < TOL
#         (閉領域・ダムなし・wfrac=1 が前提。hbd・wbd は空隙面積基底なので
#          現在の空隙率 gv で重み付けする = 空隙率帰還の再スケールも検定)
#     (2) 活性確認: 破壊の発生(Σwbs < Σwbs0 − MIN_DES)と
#         堆積(Σwbd·gv > MIN_DEP。wbd は空隙面積基底なので gv を掛けて体積にする)
#     (3) 運搬確認: 瓦礫が流れで運ばれていること。列 e と e+1 の境(e = 1〜NX−1)
#         より東の瓦礫の量から、そこで壊れた量を引いた
#         N_e = Σ_{列 i > e}[(hbd + wbd)·gv − (wbs0 − wbs)] の絶対値の最大
#         max_e |N_e| > MIN_TRANSPORT(向きは問わない。正は東向き)。
#         (1) の保存と閉領域から、N_e は境を越えて東へ移った正味の材積で、
#         壊れた場所に左右されない(構成 1・4・5 は平坦部で壊れる。developer.md §63.10)
#   を検定する。初期ストック総量は保存された wbs0 から取る。
#   使い方: Check_bldgdebris.py <savedir>
import sys, struct

NX, NY = 60, 20
TOL = 1.0e-9
MIN_DES, MIN_DEP = 1.0e-3, 1.0e-3
MIN_TRANSPORT = 1.0e-3        # (3) の閾値 (m*cell)


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    payload = f.read(n)
    n2 = struct.unpack("<i", f.read(4))[0]
    assert n == n2, "record marker mismatch"
    return payload


def read_rle_array(f, ntot):
    hdr = read_rec(f)
    n, nrun = struct.unpack("<2q", hdr)
    assert n == ntot, "unexpected array size %d != %d" % (n, ntot)
    runs = struct.unpack("<%dq" % (2 * nrun), read_rec(f))
    packed_raw = read_rec(f)
    packed = struct.unpack("<%dd" % (len(packed_raw) // 8), packed_raw)
    out = [0.0] * n
    i = 0
    k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


savedir = sys.argv[1]
ntot = NX * NY
with open(savedir + "/bldgdebris.dat", "rb") as f:
    hbd = read_rle_array(f, ntot)
    wbd = read_rle_array(f, ntot)
    wbs = read_rle_array(f, ntot)
    wbs0 = read_rle_array(f, ntot)
    gv0 = read_rle_array(f, ntot)
    gv = read_rle_array(f, ntot)

total0 = sum(wbs0)
total = sum((hbd[i] + wbd[i]) * gv[i] for i in range(ntot)) + sum(wbs)
des = total0 - sum(wbs)
dep = sum(wbd[i] * gv[i] for i in range(ntot))
# 列 i(1〜NX)ごとの「瓦礫の量 − そこで壊れた量」と、その東側の和 N_e
col = [sum((hbd[k] + wbd[k]) * gv[k] - (wbs0[k] - wbs[k]) for k in range(i - 1, ntot, NX))
       for i in range(1, NX + 1)]
net = [sum(col[e:]) for e in range(1, NX)]          # net[e - 1] = N_e
emax = max(range(1, NX), key=lambda e: abs(net[e - 1]))
move = net[emax - 1]

ok1 = abs(total - total0) < TOL
ok2 = des > MIN_DES and dep > MIN_DEP
ok3 = abs(move) > MIN_TRANSPORT
print("(1) volume conservation  : sum((hbd+wbd)*gv+wbs) - sum(wbs0) = %.3e m*cell (tol %.0e) : %s"
      % (total - total0, TOL, "PASS" if ok1 else "FAIL"))
print("(2) activity check       : destroyed %.3e m*cell (need > %.0e), deposited %.3e m*cell (need > %.0e) : %s"
      % (des, MIN_DES, dep, MIN_DEP, "PASS" if ok2 else "FAIL"))
print("(3) transport check      : max net volume across an edge |N_e| = %.3e m*cell (edge of columns %d|%d, toward the %s) (need > %.0e) : %s"
      % (abs(move), emax, emax + 1, "east" if move > 0 else "west", MIN_TRANSPORT, "PASS" if ok3 else "FAIL"))

ok = ok1 and ok2 and ok3
print("== bldgdebris check (%s): %s ==" % (savedir, "PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
