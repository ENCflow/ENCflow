#!/usr/bin/env python3
# berode 検定(developer.md §84.4)
#   save_kb1 / save_kb2(K_b と 2 K_b)の state.dat から z, sd を読み、
#     (1) 土砂体積保存: |Σ(z − z0)| < TOL_SUM(閉領域。河岸→脚部の移動は保存)
#     (2) 侵食される河岸は水路に接する 2 列だけ: 接する河岸セルの Δz < 0 がすべて、
#         接しない河岸セルの Δz は厳密に 0
#     (3) 侵食則の線形性: 河岸の損失体積の比 loss(2K_b)/loss(K_b) が 2 ± TOL_RATIO
#         (脚部の水深・掃流力が同じ間は後退量 ∝ K_b)
#     (4) 共動更新恒等: max|(sd − sd0) − (z − z0)| < TOL_SD
#     (5) 定着の河岸係数(§84.13): fix0(fix_ctau_bank = 0)の z は kb1 と厳密に一致
#         (河岸の a > 0 でも閾値は不変、水路の a = 0)。fix1(既定 = c_τ = 100)の
#         河岸損失は kb1 の RATIO_FIX 未満(定着した河岸は削られない)
#     (6) 崩落土塊(§84.17。slump = kb1 + f_rockfall の河岸モード rf_bank、H_c = 1.5 m、
#         berode_hcover = 0.1 m / slump0 = 遮蔽なし): 体積保存・共動更新は (1)(4) と同じ、
#         崖錐 ht(result_*/Ht9998.txt)は >= 0 で水路の行(脚部)にだけ積もる
#     (7) 遮蔽: slump の側岸侵食の台帳(Screen.log「bank erosion moved」)が slump0 の
#         RATIO_COVER 未満(崖錐 ht >= h_cover の脚部では河岸面に掃流力が届かない)
#     (8) 搬出: 終端の崖錐の総量 Σht·ΔxΔy が崩落の台帳「rockfall moved」(かさ)より小さい
#         (掃流砂が崖錐を運び去った分)かつ > 0
#     (9) 安息角崩落と組むときの起動時の注意(§197.10。slump + f_repose):
#         (9a) 注意(「rockfall hardly occurs」)は rep35・rep35_t10(隣接版、tan 35°·Δx = 0.70 m ≤ H_c)・
#              repwin32(窓版、φ_r = 32° ≤ rf_phi = 35°)・repwin40(窓版、tan 40°·r_c = 0.84 m ≤ H_c)で
#              1 行ずつ(rank 0 だけが出す)、ほかの実行(rep60・rep60_t10・repwin40r3 と (1)〜(8) の実行)で 0 行
#         (9b) rep35 の崩落の台帳(体積・自由面のエッジ更新の数。ランクごとの行の組)は 10 s で打ち切った
#              rep35_t10 と同じ(始めの河岸 2 m が崩れた後は崩落しない)で、10 s から 60 s に安息角崩落が
#              VMIN_REP より多く動かす(流れが作る段差を安息角崩落が緩める)。60 s の地盤で、隣のセル(8 方向)
#              との段差の tan 35°·d_k からの超過は TOL_REP 未満(安息角崩落が段差を保つ = 注意の前提)
#         (9c) rep60(tan 60°·Δx = 1.73 m > H_c、注意なし)では、10 s から 60 s に崩落が VMIN_REP より多く
#              崩し(流れが作る段差で崩落が続く)、安息角崩落の台帳は rep60_t10 と同じ
#         VMIN_REP は、始めの段の緩和の残り(水のない対照で 10 s の後に 1e-4 m3 未満。developer.md §197.10)と
#         分ける下限。台帳のエッジ更新の数は、超過がごく小さい辺も数えるので体積で比べる
#   使い方: Check_berode.py(カレントの save_kb1, save_kb2, …, result_slump*, Screen.log を読む)
import sys, struct, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_init import NX, NY, J1, J2, h_of

SD0 = 10.0
TOL_SUM, TOL_SD, TOL_RATIO, RATIO_FIX, RATIO_COVER = 1.0e-9, 1.0e-10, 0.02, 0.05, 0.1
TOL_REP = 1.0e-3                     # (9b) 安息角からの段差の超過の許容 (m)(緩和の残り)
VMIN_REP = 0.01                      # (9b)(9c) 10 s の後に動いた体積の下限 (m3)(始めの段の緩和の残りと分ける)
DX = 1.0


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


z0 = [[float(v) for v in line.split()] for line in open("zinit.txt")]


def load(tag):
    with open("save_%s/state.dat" % tag, "rb") as f:
        ntot = NX * NY
        read_rle_array(f, ntot)
        z = read_rle_array(f, ntot)
        read_rle_array(f, ntot)
        read_rle_array(f, ntot)
        sd = read_rle_array(f, ntot)
    dz = [[z[(j - 1) * NX + (i - 1)] - z0[j - 1][i - 1] for i in range(1, NX + 1)] for j in range(1, NY + 1)]
    ident = max(abs((sd[(j - 1) * NX + (i - 1)] - SD0) - dz[j - 1][i - 1]) for j in range(1, NY + 1) for i in range(1, NX + 1))
    return dz, ident


ok = True
loss = {}
for tag in ("kb1", "kb2"):
    dz, ident = load(tag)
    sum_dz = sum(sum(r) for r in dz)
    adj = [dz[j - 1][i - 1] for j in (J1 - 1, J2 + 1) for i in range(1, NX + 1)]       # 水路に接する河岸
    far = [dz[j - 1][i - 1] for j in range(1, NY + 1) if h_of(1, j) <= 0.0 and j not in (J1 - 1, J2 + 1) for i in range(1, NX + 1)]
    loss[tag] = -sum(adj)
    g1 = abs(sum_dz) < TOL_SUM
    g2 = all(v < 0.0 for v in adj) and max(abs(v) for v in far) == 0.0
    g4 = ident < TOL_SD
    print("(1) %s volume conservation: sum(z - z0) = %.3e m*cell (tol %.0e) : %s" % (tag, sum_dz, TOL_SUM, "PASS" if g1 else "FAIL"))
    print("(2) %s bank selectivity   : adjacent banks, all %d cells Δz < 0 (Δz %.2e to %.2e), other banks max|Δz| = %.1e : %s"
          % (tag, len(adj), min(adj), max(adj), max(abs(v) for v in far), "PASS" if g2 else "FAIL"))
    print("(4) %s co-moving update   : max|(sd-sd0)-(z-z0)| = %.3e m : %s" % (tag, ident, "PASS" if g4 else "FAIL"))
    ok = ok and g1 and g2 and g4
ratio = loss["kb2"] / loss["kb1"]
g3 = abs(ratio - 2.0) < 2.0 * TOL_RATIO
print("(3) linearity loss(2Kb)/loss(Kb) = %.4f (2 ± %.0f%%) [loss = %.4f, %.4f m*cell] : %s"
      % (ratio, 100 * TOL_RATIO, loss["kb1"], loss["kb2"], "PASS" if g3 else "FAIL"))
ok = ok and g3

# (5) 定着の河岸係数: fix0 は kb1 と厳密一致、fix1 は河岸がほぼ削られない
dz_kb1, _ = load("kb1")
dz_f0, _ = load("fix0")
dz_f1, _ = load("fix1")
diff0 = max(abs(dz_f0[j][i] - dz_kb1[j][i]) for j in range(NY) for i in range(NX))
loss_f1 = -sum(dz_f1[j - 1][i - 1] for j in (J1 - 1, J2 + 1) for i in range(1, NX + 1))
g5 = diff0 == 0.0 and loss_f1 < RATIO_FIX * loss["kb1"]
print("(5) bank coefficient of fixation: z of fix0 (c_tau_bank = 0) vs kb1 max|Δ| = %.1e (= 0), bank loss of fix1 (default = c_tau) %.5f = %.3f times kb1 (< %.2f) : %s"
      % (diff0, loss_f1, loss_f1 / loss["kb1"], RATIO_FIX, "PASS" if g5 else "FAIL"))
ok = ok and g5

# (6)〜(8) 崩落土塊(f_rockfall の河岸モード)
import re
# 台帳は Screen.log の各実行(「reading list_sysparam in param_<tag>.txt」で区切る)から
# 取る。台帳の行はランク局所の値で、MPI では各ランクが「WARNING (rank N):」を付けて 1 行ずつ
# 印字する(逐次は 1 行)ので、同じ実行の行を合算する。値が同じ行も別のランクの分なので足す
# (対称な 2 つの帯の np = 2 では、両ランクが同じ値を印字する)
lb, lr, cur = {}, {}, None
for line in open("Screen.log", encoding="utf-8", errors="replace"):
    m = re.search(r"reading list_sysparam in param_(\w+)\.txt", line)
    if m: cur = m.group(1); continue
    m = re.search(r"bank erosion moved\s+([0-9.Ee+-]+)\s*m3", line)
    if m and cur: lb.setdefault(cur, []).append(float(m.group(1)))
    m = re.search(r"rockfall moved\s+([0-9.Ee+-]+)\s*m3", line)
    if m and cur: lr.setdefault(cur, []).append(float(m.group(1)))
vbank = {k: sum(v) for k, v in lb.items()}
vrock = {k: sum(v) for k, v in lr.items()}
for tag in ("slump", "slump0"):
    dz, ident = load(tag)
    sum_dz = sum(sum(r) for r in dz)
    ht = [[float(v) for v in line.split()] for line in open("result_%s/Ht9998.txt" % tag)]
    htmin = min(min(r) for r in ht)
    out_rows = max(max(ht[j - 1]) for j in range(1, NY + 1) if not (J1 <= j <= J2))
    g6 = abs(sum_dz) < TOL_SUM and ident < TOL_SD and htmin >= 0.0 and out_rows == 0.0
    print("(6) %s slump blocks: sum(z - z0) = %.2e, co-moving %.1e, min ht = %.1e, max ht outside the channel = %.1e : %s"
          % (tag, sum_dz, ident, htmin, out_rows, "PASS" if g6 else "FAIL"))
    ok = ok and g6
    if tag == "slump":
        httot = sum(sum(r) for r in ht) * DX * DX
g7 = vbank["slump"] < RATIO_COVER * vbank["slump0"]
print("(7) shielding: bank erosion slump %.5f m3 / slump0 %.5f m3 = %.3f (< %.1f) : %s"
      % (vbank["slump"], vbank["slump0"], vbank["slump"] / vbank["slump0"], RATIO_COVER, "PASS" if g7 else "FAIL"))
g8 = 0.0 < httot < vrock["slump"]
print("(8) removal: final talus %.3f m3 < rockfall ledger %.3f m3 (bulk) : %s" % (httot, vrock["slump"], "PASS" if g8 else "FAIL"))
ok = ok and g7 and g8

# (9) 安息角崩落と組むときの起動時の注意(developer.md §197.10)。注意は rank 0 だけが出すので
#     MPI でも 1 実行に 1 行。台帳の行はランクごとなので、行の組(体積の文字列・更新の数)を並べ替えて比べる
WARN_TAGS = ("rep35", "rep35_t10", "repwin32", "repwin40")
ALL_TAGS = ("kb1", "kb2", "fix0", "fix1", "slump", "slump0", "rep35", "rep35_t10", "rep60", "rep60_t10",
            "repwin32", "repwin40", "repwin40r3")
nwarn, rock, aval, cur = {}, {}, {}, None
for line in open("Screen.log", encoding="utf-8", errors="replace"):
    m = re.search(r"reading list_sysparam in param_(\w+)\.txt", line)
    if m:
        cur = m.group(1)
        nwarn[cur] = 0
        continue
    if cur is None:
        continue
    if "rockfall hardly occurs" in line:
        nwarn[cur] += 1
    m = re.search(r"rockfall moved\s+(\S+)\s*m3 \(bulk\) over (\d+) free-face", line)
    if m: rock.setdefault(cur, []).append((m.group(1), int(m.group(2))))
    m = re.search(r"avalanching moved\s+(\S+)\s*m3 \(bulk\) over (\d+) edge-updates", line)
    if m: aval.setdefault(cur, []).append((m.group(1), int(m.group(2))))
missing = [t for t in ALL_TAGS if t not in nwarn]
g9a = not missing and all(nwarn[t] == (1 if t in WARN_TAGS else 0) for t in ALL_TAGS)
print("(9a) start-up note: %s line(s) in %s, %d line(s) in total in the other %d runs%s : %s"
      % ("/".join(str(nwarn.get(t, "-")) for t in WARN_TAGS), ", ".join(WARN_TAGS),
         sum(nwarn.get(t, 0) for t in ALL_TAGS if t not in WARN_TAGS), len(ALL_TAGS) - len(WARN_TAGS),
         " (no run: %s)" % " ".join(missing) if missing else "", "PASS" if g9a else "FAIL"))


def tot(d, t):
    return sum(float(v) for v, n in d.get(t, [])), sum(n for v, n in d.get(t, []))


r0, r1 = tot(rock, "rep35_t10"), tot(rock, "rep35")
a0, a1 = tot(aval, "rep35_t10"), tot(aval, "rep35")
dz35, _ = load("rep35")
z35 = [[z0[j][i] + dz35[j][i] for i in range(NX)] for j in range(NY)]
t35 = math.tan(math.radians(35.0))
exc35 = max(abs(z35[j][i] - z35[j + dj][i + di]) - t35 * DX * math.hypot(di, dj)
            for j in range(NY) for i in range(NX) for di, dj in ((1, 0), (0, 1), (1, 1), (-1, 1))
            if 0 <= i + di < NX and j + dj < NY)
g9b = (len(rock.get("rep35", [])) > 0 and sorted(rock.get("rep35_t10", [])) == sorted(rock["rep35"])
       and a1[0] - a0[0] > VMIN_REP and exc35 < TOL_REP)
print("(9b) rep35: rockfall ledger 10 s %.5f m3, %d updates -> 60 s %.5f m3, %d updates (same), avalanching over "
      "10-60 s %.5f m3 (> %.2f), max excess of the 60 s steps over tan35°·d %.1e m (< %.0e) : %s"
      % (r0[0], r0[1], r1[0], r1[1], a1[0] - a0[0], VMIN_REP, exc35, TOL_REP, "PASS" if g9b else "FAIL"))
r0, r1 = tot(rock, "rep60_t10"), tot(rock, "rep60")
a0, a1 = tot(aval, "rep60_t10"), tot(aval, "rep60")
g9c = (r1[0] - r0[0] > VMIN_REP and len(aval.get("rep60", [])) > 0
       and sorted(aval.get("rep60_t10", [])) == sorted(aval["rep60"]))
print("(9c) rep60: rockfall over 10-60 s %.5f m3 (> %.2f; ledger %.5f -> %.5f m3), avalanching ledger "
      "10 s %.5f m3 -> 60 s %.5f m3 (same) : %s"
      % (r1[0] - r0[0], VMIN_REP, r0[0], r1[0], a0[0], a1[0], "PASS" if g9c else "FAIL"))
ok = ok and g9a and g9b and g9c
print("== berode check: %s ==" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
