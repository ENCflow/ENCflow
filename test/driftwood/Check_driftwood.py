#!/usr/bin/env python3
# driftwood(流木ラスタ場)疎通・保存則検定
#   <savedir>/driftwood.dat(ゼロ抑制 RLE。developer.md §7)から
#   hd, wd, wst を読み(zref は読み飛ばし)、
#     (1) 材積保存: |Σhd + Σwd + Σwst − 初期ストック総量| < TOL
#         (閉領域・ダムなし・gv=wfrac=1 の平地格子が前提)
#     (2) 活性確認: 流木化の発生(Σwst < 初期総量 − MIN_REC)と
#         堆積(Σwd > MIN_DEP)
#     (3) 遷緩点を越えた正味の運搬: 平坦部(列 i > IBREAK)の流木 Σ(hd+wd) から
#         平坦部で流木化した量 Σ(stock0 − wst) を引いた量 > MIN_TRANSFER。
#         (1) の保存と閉領域から、この差は列 IBREAK と IBREAK+1 の境を越えて
#         斜面から平坦部へ移った正味の材積で、平坦部での流木化に左右されない
#   を検定する。--no-transfer を付けると (3) は値を表示するだけで判定しない
#   (構成 1。斜面の流れが喫水より浅く、流木は流木化した場所の近くで止まり、
#   遷緩点を越えない。developer.md §50)。初期ストック総量 = dw_stock0 × nx × ny は
#   param と対で保守する。
#   使い方: Check_driftwood.py <savedir> [stock0] [--no-transfer]   (stock0 省略時 0.01)
import sys, struct

NX, NY = 60, 20
STOCK0 = 0.01                 # dw_stock0(param.txt / param_flood.txt と対)
TOL = 1.0e-9
MIN_REC, MIN_DEP = 1.0e-3, 1.0e-3
MIN_TRANSFER = 1.0e-3         # (3) の閾値 (m*cell)
IBREAK = 30                   # 斜面の最後の列(slope_break の遷緩点 x = 30 m は列 30 と 31 の境)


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


args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = [a for a in sys.argv[1:] if a.startswith("--")]
if not 1 <= len(args) <= 2 or any(a != "--no-transfer" for a in flags):
    sys.exit("usage: Check_driftwood.py <savedir> [stock0] [--no-transfer]")
savedir = args[0]
if len(args) > 1:
    STOCK0 = float(args[1])
judge3 = "--no-transfer" not in flags
ntot = NX * NY
with open(savedir + "/driftwood.dat", "rb") as f:
    hd = read_rle_array(f, ntot)
    wd = read_rle_array(f, ntot)
    wst = read_rle_array(f, ntot)

total0 = STOCK0 * NX * NY
total = sum(hd) + sum(wd) + sum(wst)
rec = total0 - sum(wst)
dep = sum(wd)
flat = [k for k in range(ntot) if (k % NX + 1) > IBREAK]
wood_flat = sum(hd[k] + wd[k] for k in flat)
rec_flat = sum(STOCK0 - wst[k] for k in flat)
transfer = wood_flat - rec_flat

ok1 = abs(total - total0) < TOL
ok2 = rec > MIN_REC and dep > MIN_DEP
ok3 = transfer > MIN_TRANSFER or not judge3
print("(1) volume conservation  : sum(hd+wd+wst) - total0 = %.3e m*cell (tol %.0e) : %s"
      % (total - total0, TOL, "PASS" if ok1 else "FAIL"))
print("(2) activity check       : recruited %.3e m*cell (need > %.0e), deposited %.3e m*cell (need > %.0e) : %s"
      % (rec, MIN_REC, dep, MIN_DEP, "PASS" if ok2 else "FAIL"))
print("(3) net transport        : wood on the flat part (i>=%d) %.3e - recruited on the flat part %.3e = %.3e m*cell (need > %.0e) : %s"
      % (IBREAK + 1, wood_flat, rec_flat, transfer, MIN_TRANSFER,
         ("PASS" if ok3 else "FAIL") if judge3 else "not judged (--no-transfer)"))

ok = ok1 and ok2 and ok3
print("== driftwood check (%s): %s ==" % (savedir, "PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
