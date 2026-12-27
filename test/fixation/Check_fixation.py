#!/usr/bin/env python3
# fixation 検定(developer.md §84.6)
#   off / on / weak ほかの構成(低水 0〜10 分で砂州が乾き、出水 11 分〜で水没)の
#   result_*(Fx・Z・H のテキスト出力)と save_*(state.dat の z、
#   geomorph_fixation.dat の a・zref。RLE 形式)を読む。検定区間は土層厚の
#   ランプを除く I_RAMP < i < I_END。
#     (1) 成長則: 低水期を通して乾いた砂州・河岸セルの a(t = 600 s) が
#         1 − exp(−600/T_fix) に一致(save_rt1 = on の前半の保存値で 1e-9、
#         テキスト出力で印字精度 1e-4)
#     (2) 常に湿潤な河道セルの a は厳密に 0(全出力)
#     (3) 効果: on(c_τ = 100)の砂州は出水で全セル Δz >= 0(定着セルからの
#         流出はゼロ)、off の砂州は NMIN セル以上(72 セルの半分)が Δz < −DZ_ERO
#     (4) リセット: weak(c_τ = 0.5, dz_reset = 0.002)の砂州で a = 0 に
#         戻ったセルが 1 以上あり、終了時の全セルで zref − z <= dz_reset
#         (リセットの不変条件)
#     (5) 0 <= a <= 1(全構成・全出力)
#     (6) 無効時の痕跡なし: result_off に Fx 出力がない(配列未確保)
#     (7) 粗度(rough: c_n = 2): 出水時(1800 s)の定着砂州上の流速が on の
#         RATIO_V 倍未満、断面流量 Σ V h dy は両構成とも Q_in に ±TOL_QSEC(セル中心の
#         V・h による近似。既定の壁際の行の通水能補正 f_opening_dynamic = 3 で on +2.7 %)
#     (8) 浮遊砂(susp_off / susp_on / susp_on2 / susp_on3: 出水時に濃度 0.002 で給砂):
#         定着ありの砂州は出水で全セル正味堆積(Δz > 0)、平均 Δz が定着なしより
#         DZ_SUSP 以上大きい(f_esform = 1・2・3 のどれも)。砂を砂州へ運ぶのは、斜めのエッジの数値の混合なので、
#         この 4 構成は、運ぶ流量の組み替えをしないで(f_scalar_flux = 0)回す
#     (9) 冠水減衰(decay: on + T_dec = 0.1 h = 360 s。§84.13): 出水で水没した砂州の
#         a(1800) = a_on·exp(−(1800 − t_w)/T_dec)。a_on は on の保存値(水没時刻 t_w で
#         凍結した値)で t_w = −T_fix ln(1 − a_on)。保存値どうしで相対 1e-3(乾湿の
#         切り替わりの数ステップ分を許す)。乾いたままの河岸の a は on と同一
#         (減衰は湿潤セルだけ)、河道セルの a は厳密に 0
#     (10) 沈下(sub: on + 20〜21 分に全セルを同じだけ D_SUB 動かす規定底面運動。§219): 変位は定着面からの
#         侵食ではないので、終了時の a が on と TOL_A 以内、地盤高が on + D_SUB と TOL_A 以内(全セル)。
#         定着面が一緒に動かないと、変位が dz_reset を超えた時に、水没した砂州の a が 0 に戻って削られる
#     (11) 横の混合の出どころ(susp_mix: susp_on を、運ぶ流量の組み替えあり(既定)にして、自然の大きさの横の混合
#         susp_disp_t = 0.15 を足す。§255): 砂州は削られず(Δz >= 0)、平均 Δz は定着なしより DZ_SUSP 以上大きいが、
#         奥の 2 行には DZ_IN を超えて積もらない(susp_on の奥の堆積は、斜めのエッジの数値の混合が運んだもの)
#   リスタート往復(rough と同じ設定の rt1 → rt2)と MPI の一致は Run.sh /
#   Run_MPI.sh が cmp で見る
import sys, struct, os, math, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import NX, NY, J1, J2, JB1, JB2, I_RAMP, I_END, D_SUB

T1, TFIX = 600.0, 0.1 * 3600.0
DZRESET_WEAK = 0.002
TOL_A, TOL_TXT, DZ_ERO, NMIN = 1.0e-9, 1.0e-4, 0.001, 36
RATIO_V, TOL_QSEC, DZ_SUSP, DZ_IN, Q_IN = 0.7, 0.05, 0.02, 0.001, 1.7   # Σ V h dy はセル中心値の近似。既定の f_opening_dynamic = 3 で壁際の行の V が Manning に揃い on +2.7 %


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


def load_state_z(tag):
    with open("save_%s/state.dat" % tag, "rb") as f:
        ntot = NX * NY
        read_rle_array(f, ntot)
        z = read_rle_array(f, ntot)
    return [[z[(j - 1) * NX + (i - 1)] for i in range(1, NX + 1)] for j in range(1, NY + 1)]


def load_fix(tag):
    with open("save_%s/geomorph_fixation.dat" % tag, "rb") as f:
        ntot = NX * NY
        a = read_rle_array(f, ntot)
        zr = read_rle_array(f, ntot)
    g = lambda v: [[v[(j - 1) * NX + (i - 1)] for i in range(1, NX + 1)] for j in range(1, NY + 1)]
    return g(a), g(zr)


def load_txt(tag, name, k):
    return [[float(v) for v in line.split()] for line in open("result_%s/%s%04d.txt" % (tag, name, k))]


mid = range(I_RAMP + 1, I_END)                       # 1 始まりの列
bar = [(i, j) for j in range(JB1, JB2 + 1) for i in mid]
chan = [(i, j) for j in range(J1, JB1) for i in mid]
bank = [(i, j) for j in (J1 - 1, J2 + 1) for i in mid]
at = lambda m, ij: m[ij[1] - 1][ij[0] - 1]

ok = True
a1 = 1.0 - math.exp(-T1 / TFIX)

# (1) 成長則(save_rt1 = rt1 の t = 600 s の保存値、および on のテキスト出力)
a_rt, _ = load_fix("rt1")
err_rt = max(abs(at(a_rt, ij) - a1) for ij in bar + bank)
fx1 = load_txt("on", "Fx", 1)
err_txt = max(abs(at(fx1, ij) - a1) for ij in bar + bank)
g1 = err_rt < TOL_A and err_txt < TOL_TXT
print("(1) growth law a(600 s) = 1 − exp(−600/360) = %.9f: save error %.2e (tol %.0e), output error %.2e (tol %.0e) : %s"
      % (a1, err_rt, TOL_A, err_txt, TOL_TXT, "PASS" if g1 else "FAIL"))
ok = ok and g1

# (2) 常に湿潤な河道セルの a は厳密に 0
amax = 0.0
for tag in ("on", "weak"):
    for k in (1, 2, 3):
        fx = load_txt(tag, "Fx", k)
        amax = max(amax, max(abs(at(fx, ij)) for ij in chan))
    a_end, _ = load_fix(tag)
    amax = max(amax, max(abs(at(a_end, ij)) for ij in chan))
g2 = amax == 0.0
print("(2) a of the wet channel cells: max = %.1e (exactly 0) : %s" % (amax, "PASS" if g2 else "FAIL"))
ok = ok and g2

# (3) 効果: on の砂州は出水で浸食なし、off の砂州は浸食あり
z1_on, z3_on = load_txt("on", "Z", 1), load_txt("on", "Z", 3)
z1_off, z3_off = load_txt("off", "Z", 1), load_txt("off", "Z", 3)
dz_on = [at(z3_on, ij) - at(z1_on, ij) for ij in bar]
dz_off = [at(z3_off, ij) - at(z1_off, ij) for ij in bar]
n_ero = sum(1 for v in dz_off if v < -DZ_ERO)
g3 = min(dz_on) >= 0.0 and n_ero >= NMIN
print("(3) effect: bar of on min Δz = %.2e (>= 0), bar of off Δz < −%.3f in %d cells (>= %d; mean %.4f m) : %s"
      % (min(dz_on), DZ_ERO, n_ero, NMIN, sum(dz_off) / len(dz_off), "PASS" if g3 else "FAIL"))
ok = ok and g3

# (4) リセット(weak)
a_w, zr_w = load_fix("weak")
z_w = load_state_z("weak")
n_reset = sum(1 for ij in bar if at(a_w, ij) == 0.0)
excess = max(at(zr_w, ij) - at(z_w, ij) for ij in bar + chan)
g4 = n_reset >= 1 and excess <= DZRESET_WEAK
print("(4) reset: cells with a = 0 on the bar of weak %d (>= 1), max(zref − z) = %.4e (<= dz_reset %.3f) : %s"
      % (n_reset, excess, DZRESET_WEAK, "PASS" if g4 else "FAIL"))
ok = ok and g4

# (5) 0 <= a <= 1
lo, hi = 1.0, 0.0
for tag in ("on", "weak"):
    for k in (0, 1, 2, 3):
        fx = load_txt(tag, "Fx", k)
        lo = min(lo, min(min(r) for r in fx)); hi = max(hi, max(max(r) for r in fx))
g5 = lo >= 0.0 and hi <= 1.0
print("(5) range: a ∈ [%.4f, %.4f] ⊂ [0, 1] : %s" % (lo, hi, "PASS" if g5 else "FAIL"))
ok = ok and g5

# (6) 無効時は Fx を出さない(配列未確保)
g6 = len(glob.glob("result_off/Fx*.txt")) == 0 and not os.path.exists("save_off/geomorph_fixation.dat")
print("(6) traces when disabled: no Fx output in result_off, no private file in save_off : %s" % ("PASS" if g6 else "FAIL"))
ok = ok and g6

# (7) 粗度: 定着砂州上の流速が下がり、断面流量は保存
def section_q(tag, k=3):
    h = load_txt(tag, "H", k); v = load_txt(tag, "V", k)
    qs = []
    for i in mid:
        qs.append(sum(h[j - 1][i - 1] * v[j - 1][i - 1] for j in range(J1, J2 + 1)) * 1.0)
    return sum(qs) / len(qs)
v_on = load_txt("on", "V", 3); v_rough = load_txt("rough", "V", 3)
vb_on = sum(at(v_on, ij) for ij in bar) / len(bar); vb_rough = sum(at(v_rough, ij) for ij in bar) / len(bar)
q_on, q_rough = section_q("on"), section_q("rough")
g7 = vb_rough / vb_on < RATIO_V and abs(q_on / Q_IN - 1.0) < TOL_QSEC and abs(q_rough / Q_IN - 1.0) < TOL_QSEC
print("(7) roughness: V on the bar rough/on = %.3f/%.3f = %.3f (< %.1f), section discharge on %.3f, rough %.3f (Q_in %.1f ± %.0f%%) : %s"
      % (vb_rough, vb_on, vb_rough / vb_on, RATIO_V, q_on, q_rough, Q_IN, 100 * TOL_QSEC, "PASS" if g7 else "FAIL"))
ok = ok and g7

# (8) 浮遊砂: 定着した砂州は出水で正味堆積
z1_so, z3_so = load_txt("susp_off", "Z", 1), load_txt("susp_off", "Z", 3)
dz_off = [at(z3_so, ij) - at(z1_so, ij) for ij in bar]
for tag in ("susp_on", "susp_on2", "susp_on3"):
    z1s, z3s = load_txt(tag, "Z", 1), load_txt(tag, "Z", 3)
    dzs = [at(z3s, ij) - at(z1s, ij) for ij in bar]
    g8 = min(dzs) > 0.0 and sum(dzs) / len(dzs) > sum(dz_off) / len(dz_off) + DZ_SUSP
    print("(8) suspended sediment %-8s: bar Δz min %.4f (> 0), mean %.4f vs no fixation %.4f (difference > %.2f m) : %s"
          % (tag, min(dzs), sum(dzs) / len(dzs), sum(dz_off) / len(dz_off), DZ_SUSP, "PASS" if g8 else "FAIL"))
    ok = ok and g8

# (11) 計算の誤差の横の混合を除くと、浮遊砂は砂州の奥へ届かない(自然の大きさの横の混合を足しても)
z1_om, z3_om = load_txt("on", "Z", 1), load_txt("on", "Z", 3)
rowm = lambda z1, z3, j: sum(at(z3, ij) - at(z1, ij) for ij in bar if ij[1] == j) / sum(1 for ij in bar if ij[1] == j)
z1m, z3m = load_txt("susp_mix", "Z", 1), load_txt("susp_mix", "Z", 3)
dzm = {ij: at(z3m, ij) - at(z1m, ij) for ij in bar}
dz_in = max(v for ij, v in dzm.items() if ij[1] > JB1)
mean_m = sum(dzm.values()) / len(dzm)
g11 = min(dzm.values()) >= 0.0 and mean_m > sum(dz_off) / len(dz_off) + DZ_SUSP and dz_in <= DZ_IN
z1s, z3s = load_txt("susp_on", "Z", 1), load_txt("susp_on", "Z", 3)
print("(11) no mixing by the scheme (susp_mix): bar Δz min %.4f (>= 0), mean %.4f, inner rows max %.4f (<= %.3f m) : %s"
      % (min(dzm.values()), mean_m, dz_in, DZ_IN, "PASS" if g11 else "FAIL"))
print("     row next to the channel, difference from on (no suspended sediment): susp_on %+.4f, susp_mix %+.4f m"
      % (rowm(z1s, z3s, JB1) - rowm(z1_om, z3_om, JB1), rowm(z1m, z3m, JB1) - rowm(z1_om, z3_om, JB1)))
ok = ok and g11

# (9) 冠水減衰(decay): 水没した砂州の a は水没時刻から exp(−t/T_dec) で落ち、乾いた河岸は on と同じ
TDEC = 0.1 * 3600.0
a_on, _ = load_fix("on")
a_dc, _ = load_fix("decay")
dev = 0.0
for ij in bar:
    ao = at(a_on, ij)
    tw = -TFIX * math.log(1.0 - ao)                     # on は水没時刻で a が凍結する
    pred = ao * math.exp(-(1800.0 - tw) / TDEC)
    dev = max(dev, abs(at(a_dc, ij) / pred - 1.0))
bank_d = max(abs(at(a_dc, ij) - at(a_on, ij)) for ij in bank)
chan_d = max(abs(at(a_dc, ij)) for ij in chan)
g9 = dev < 1.0e-3 and bank_d == 0.0 and chan_d == 0.0
print("(9) decay under water: relative deviation of a(1800) on the bar from a_on·exp(−(1800 − t_w)/360) %.2e (< 1e-3), a of the banks differs from on by %.1e (= 0), channel %.1e (= 0) : %s"
      % (dev, bank_d, chan_d, "PASS" if g9 else "FAIL"))
ok = ok and g9

# (10) 沈下(sub): 規定底面運動の変位を、定着面からの侵食に数えない
a_sb, _ = load_fix("sub")
z_on, z_sb = load_state_z("on"), load_state_z("sub")
cells = [(i, j) for j in range(1, NY + 1) for i in range(1, NX + 1)]
da = max(abs(at(a_sb, ij) - at(a_on, ij)) for ij in cells)
dz = max(abs(at(z_sb, ij) - (at(z_on, ij) + D_SUB)) for ij in cells)
g10 = da < TOL_A and dz < TOL_A
print("(10) uniform bed motion of %+.1f m: a(1800) differs from on by %.1e, z from on %+.1f m by %.1e m (tol %.0e); a on the bar mean %.4f : %s"
      % (D_SUB, da, D_SUB, dz, TOL_A, sum(at(a_sb, ij) for ij in bar) / len(bar), "PASS" if g10 else "FAIL"))
ok = ok and g10

print("=== fixation checks %s ===" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
