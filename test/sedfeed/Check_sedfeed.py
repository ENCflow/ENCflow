#!/usr/bin/env python3
# sedfeed 検定(developer.md §84.9)
#   直線水路(幅 5 セル、可動床。東辺が自由流出の構成は、下流端の 4 列だけ侵食しない床)の区間流入への
#   給砂 3 方式を検定する。
#     (1) 無給砂(nofeed): 上流端の河床が DZ_NOFEED 以上低下する(河床低下波)
#     (2) 容量給砂 倍率 1(feed1): 入口セルの河床変動が厳密に 0(供給 = 正味流出)、
#         上流区間 x = X1〜X2 の平均 |Δz| < DZ_FEED1
#     (3) 容量給砂 倍率 0.5(feed05): 入口セルの低下量が無給砂より小さい
#         (非線形: 入口に穴ができると正味流出が減って供給も減る。比例はしない)
#     (4) 掃流砂流砂量 inflow_qb(qb。東辺は壁): 台帳 (1 − λ) Σ(z − z0) A =
#         ∫Qb dt × morfac が TOL_LEDGER(save_qb/state.dat の z を読む)
#     (5) 浮遊砂の平衡濃度給砂 inflow_cs_eq(cseq): 流入列の濃度 hs/h が流入セルの
#         τ* から評価した C_eq に ±TOL_CEQ で一致
#     (6) クリープとの併用(nofeed_creep。creep_d = 1e-30 で 1 回の更新の変化は z の ULP 未満):
#         河床が nofeed とビット一致
#         (クリープが開境界の掃流砂の流出を再集計しないこと。developer.md §19.10)
#     (7) 開境界の掃流砂の台帳(developer.md §89.12): 給砂なし・容量給砂の構成(nofeed・feed1・
#         feed05)で (1 − λ) Σ(z − z0) A + 正味の流出(Screen_<構成>.log の
#         「net bed load out through open boundaries」)= 0 が相対 TOL_NET
#     (8) 流入セルで流れが横に振れる構成(qbturn。qb の流入セルの東隣を高い地盤でふさぎ、水を
#         北の 2 行へ曲げる): 掃流砂が流入区間の面から出ていかない(developer.md §19.12)。
#         台帳 (1 − λ) Σ(z − z0) A = ∫Qb dt × morfac が TOL_LEDGER で閉じ、画面出力に開境界の
#         正味の流出(「net bed load out through open boundaries」)が出ない(東辺は壁なので、
#         開いた面は流入区間の面だけ。この面から出す誤りでは給砂の 6.9 % が流入セルの北西の
#         斜め面から出る)
import sys, os, struct, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import NX, NY, DX, J1, J2, X1, X2, S, N

DZ_NOFEED, DZ_FEED1, TOL_LEDGER, TOL_CEQ, TOL_NET = 0.2, 0.03, 1.0e-9, 0.01, 1.0e-8
LAMBDA, MORFAC_QB, QB, TT_QB = 0.4, 10.0, 0.0005, 1200.0
ESA, STAUSC, SGRAV, DSUSP = 1.0e-4, 0.05, 1.65, 0.0002


def read_rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    payload = f.read(n)
    n2 = struct.unpack("<i", f.read(4))[0]
    assert n == n2, "record marker mismatch"
    return payload


def read_rle_array(f, ntot):
    n, nrun = struct.unpack("<2q", read_rec(f))
    assert n == ntot, "unexpected array size %d != %d" % (n, ntot)
    runs = struct.unpack("<%dq" % (2 * nrun), read_rec(f))
    packed_raw = read_rec(f)
    packed = struct.unpack("<%dd" % (len(packed_raw) // 8), packed_raw)
    out = [0.0] * n
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def load_state(tag, n):
    """save_<構成>/state.dat の n 番目の配列(並びは h, z, hrs, hg, sd, hs。丸めのない値)"""
    with open("save_%s/state.dat" % tag, "rb") as f:
        for _ in range(n):
            a = read_rle_array(f, NX * NY)
    return [[a[(j - 1) * NX + (i - 1)] for i in range(1, NX + 1)] for j in range(1, NY + 1)]


def load_state_z(tag):
    return load_state(tag, 2)


def load_txt(tag, name, k):
    return [[float(v) for v in line.split()] for line in open("result_%s/%s%04d.txt" % (tag, name, k))]


z0 = [[float(v) for v in line.split()] for line in open("zinit.txt")]


def channel_profile(z):
    return [sum(z[j - 1][i] - z0[j - 1][i] for j in range(J1, J2 + 1)) / (J2 - J1 + 1) for i in range(NX)]


ok = True
p_no = channel_profile(load_txt("nofeed", "Z", 3))
p_f1 = channel_profile(load_txt("feed1", "Z", 3))
p_f05 = channel_profile(load_txt("feed05", "Z", 3))

g1 = p_no[0] < -DZ_NOFEED
print("(1) no feed: Δz of the inlet cells = %.3f m (< −%.1f) : %s" % (p_no[0], DZ_NOFEED, "PASS" if g1 else "FAIL"))
ok = ok and g1

zf1 = load_state_z("feed1")
dz_inlet = max(abs(zf1[j - 1][0] - z0[j - 1][0]) for j in range(J1, J2 + 1))
reach = sum(abs(v) for v in p_f1[X1:X2]) / (X2 - X1)
g2 = dz_inlet < 1.0e-9 and reach < DZ_FEED1
print("(2) capacity feed fac=1: max|Δz| of the inlet cells = %.1e (< 1e-9), mean|Δz| over x=%d-%d = %.4f m (< %.2f; no feed %.4f) : %s"
      % (dz_inlet, X1, X2, reach, DZ_FEED1, sum(abs(v) for v in p_no[X1:X2]) / (X2 - X1), "PASS" if g2 else "FAIL"))
ok = ok and g2

g3 = p_no[0] < p_f05[0] < 0.0
print("(3) capacity feed fac=0.5: Δz of the inlet cells = %.3f m (a smaller drop than no feed %.3f, not proportional) : %s"
      % (p_f05[0], p_no[0], "PASS" if g3 else "FAIL"))
ok = ok and g3

zq = load_state_z("qb")
vol = sum((zq[j - 1][i] - z0[j - 1][i]) for j in range(1, NY + 1) for i in range(NX)) * DX * DX * (1.0 - LAMBDA)
fed = QB * TT_QB * MORFAC_QB
g4 = abs(vol / fed - 1.0) < TOL_LEDGER
print("(4) inflow_qb ledger: (1−λ)Σ(z−z0)A = %.9f m3, ∫Qb dt × morfac = %.9f m3, relative difference %.1e (< %.0e) : %s"
      % (vol, fed, abs(vol / fed - 1.0), TOL_LEDGER, "PASS" if g4 else "FAIL"))
ok = ok and g4

# 水深と浮遊土砂は保存ファイルの値で比べる(Hs の出力は小数 4 桁で、0.002 m の値では丸めだけで ±2.5 % 変わる)
h = load_state("cseq", 1); hs = load_state("cseq", 6); v = load_txt("cseq", "V", 9998)
cc = []; ce = []
for j in range(J1, J2 + 1):
    hh = max(h[j - 1][0], 1.0e-3)
    taus = N ** 2 * v[j - 1][0] ** 2 / (SGRAV * DSUSP * hh ** (1.0 / 3.0))
    ce.append(ESA * (taus / STAUSC - 1.0) if taus > STAUSC else 0.0)
    cc.append(hs[j - 1][0] / h[j - 1][0])
ratio = (sum(cc) / len(cc)) / (sum(ce) / len(ce))
g5 = abs(ratio - 1.0) < TOL_CEQ
print("(5) inflow_cs_eq: hs/h of the inflow column = %.5f, C_eq (τ* of the inflow cells) = %.5f, ratio %.4f (1 ± %.2f) : %s"
      % (sum(cc) / len(cc), sum(ce) / len(ce), ratio, TOL_CEQ, "PASS" if g5 else "FAIL"))
ok = ok and g5

zc = load_state_z("nofeed_creep")
zn = load_state_z("nofeed")
dzc = max(abs(zc[j][i] - zn[j][i]) for j in range(NY) for i in range(NX))
g6 = dzc == 0.0
print("(6) with creep (creep_d = 1e-30): max|Δz| from nofeed = %.2e m (bit-identical) : %s"
      % (dzc, "PASS" if g6 else "FAIL"))
ok = ok and g6

worst, nets = 0.0, []
for tag in ("nofeed", "feed1", "feed05"):
    zt = load_state_z(tag)
    vol = sum((zt[j - 1][i] - z0[j - 1][i]) for j in range(1, NY + 1) for i in range(NX)) * DX * DX * (1.0 - LAMBDA)
    log = open("Screen_%s.log" % tag, encoding="utf-8", errors="replace").read()
    net = sum(float(v) for v in re.findall(r"open boundaries \(out - in\)\s+(\S+) m3", log))
    nets.append(net)
    worst = max(worst, abs(vol + net) / max(abs(net), 1.0e-30))
g7 = worst < TOL_NET and min(nets) > 0.0
print("(7) open-boundary bed-load ledger: net outflow %s m3, max relative difference of (1−λ)Σ(z−z0)A + outflow %.1e (< %.0e) : %s"
      % (", ".join("%.4f" % v for v in nets), worst, TOL_NET, "PASS" if g7 else "FAIL"))
ok = ok and g7

z0t = [[float(v) for v in line.split()] for line in open("zturn.txt")]
zt = load_state_z("qbturn")
vol = sum((zt[j][i] - z0t[j][i]) for j in range(NY) for i in range(NX)) * DX * DX * (1.0 - LAMBDA)
log = open("Screen_qbturn.log", encoding="utf-8", errors="replace").read()
outs = [float(v) for v in re.findall(r"open boundaries \(out - in\)\s+(\S+) m3", log)]
g8 = abs(vol / fed - 1.0) < TOL_LEDGER and not outs
print("(8) flow turning sideways at the inflow cells (qbturn): (1−λ)Σ(z−z0)A = %.9f m3, ∫Qb dt × morfac = %.9f m3, "
      "relative difference %.1e (< %.0e), net outflow at open boundaries %s : %s"
      % (vol, fed, abs(vol / fed - 1.0), TOL_LEDGER, ("%.4e m3" % sum(outs)) if outs else "none",
         "PASS" if g8 else "FAIL"))
ok = ok and g8

print("=== sedfeed checks %s ===" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
