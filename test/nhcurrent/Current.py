#!/usr/bin/env python3
"""nhcurrent: 一様流 U0 上の線形波の波数を測り、分散関係と比べる(docs/nonhydrostatic_plan.md §11 Phase 5 Test 2)

  使い方: ./Current.py [result_dir ...]   既定は CASES の 15 構成(result = 順流 NH、result_0 = 静水 NH、
                                          result_c = 逆流 NH、result_h = 順流 静水圧、result_hc = 逆流 静水圧、
                                          時間刻みを半分にした result_dt・result_c_dt・result_hc_dt、鉛直加速度の
                                          移流項つき(f_nh_advection = 1)の result_adv = 順流・result_c_adv = 逆流・
                                          result_c_adv_dt = 逆流で時間刻み半分と、時間中心(f_time_center = 1)の
                                          result_tc = 順流・result_c_tc = 逆流・その時間刻み半分の result_tc_dt・
                                          result_c_tc_dt)
  両端の水位規定セル群の一方を振動させて波を出す(順流: 西端、逆流・静水: 東端)。波を出す端から 60〜100 m の
  プローブ 41 点(順流は x = 60〜100 m、逆流・静水は x = 100〜140 m)の h(t) から、波列がそろった後の窓で複素振幅
  A(x) = (2/N) Σ η e^{−iωt} を取り、位相の x 勾配から波数 k、|A| から進む向きの振幅の変化を得る。

  理論の波数(ENC の半離散の Λ、β = H²/4。README の理論の節):
    'nh'      スキームの式 (ω − U0 k)(ω(1 + βΛ) − U0 k) = gHΛ。静水圧の予測段が作る加速度(移流を含む、地面に固定した
              座標の時間変化)に圧力の補正を掛ける形で、鉛直加速度のうち移流の分を省いている
    'nh_gal'  流れに乗った座標の 1 層の式 (ω − U0 k)²(1 + βΛ) = gHΛ(鉛直加速度に移流の分を入れた形。参考)
    'nh_adv'  移流項つき(f_nh_advection = 1)のスキームの式 (ω − U0 k)(ω(1 + βΛ) − U0 k − βΛ U0 k_s) = gHΛ、
              k_s = sin(kΔx)/Δx。圧力の式の右辺に足す u·∇(∇·u) の勾配が中心差分なので、k_s は k より少し小さい
              (この波長で 1〜2%)。Δx → 0 で 'nh_gal' に一致する
    'hydro'   静水圧 (ω − U0 k)² = gHΛ
    'exact'   水面波の厳密な式 (ω − U0 k)² = g|k| tanh |k|H
  +x へ進む波は k > 0、−x へ進む波は k < 0(どちらも ω − U0 k > 0)。計算本体の外(方針 10)。numpy。

  時間刻みによる振幅の変化(dt_rate・dt_change。README の理論の節、developer.md §165.5): 予測子は移流項を時刻 n の値で
  陽的に入れ、圧力項と連続式を前進・後退の組にしている。線形化した 1 ステップ
    u' = u + Δt F (−U0 ∂x u − g ∂x η)、η' = η − Δt (H ∂x u' + U0 ∂x η)、F = 1/(1 + βΛ)(静水圧は 1)
  の増幅率 z は (z − 1 + i F θa)(z − 1 + i θa) = −F θg² z(θa = U0 k Δt、θg² = gHΛ Δt²)で、Δt の 1 次まで取ると
  振幅が単位時間あたり r = (Δt/2) ω U0 k [(1 + F) ω − 2 F U0 k] / [2 ω − (1 + F) U0 k] の割合で変わる
  (流れと同じ向きに進む波は増幅、逆らう波は減衰。静水圧は r = (Δt/2) ω U0 k)。
  移流項つきは、圧力の式に足す項を前のステップの値から 2 段で外挿する((3/2) N^n − (1/2) N^{n−1})。Δt の 1 次までは
  半ステップ先の値を使うのと同じで、上の u の式の右辺に −Δt F βΛ U0 k_s ∂x(u + (Δt/2) ∂t u) にあたる項が加わり、
    r = (Δt/2) ω U0 k (F X + Y) / (X + Y)、X = ω − U0 k、Y = ω − F (U0 k + βΛ U0 k_s)
  になる(k_s = 0 が移流項なしの上の式。k_s = k では r = (Δt/4)(1 + F) ω U0 k)。dt_rate はこの形で書いてある。
  時間中心(f_time_center = 1。developer.md §166)は、移流項と連続式のエッジ水深を半ステップ先の値にするので、
  Δt の 1 次の r が 0 になる(dt_rate・dt_change は時間中心なしの式。時間中心の構成には使わない)。時間中心なしの
  2 つの時間刻みの計算からは、振幅の倍率が A40(Δt) = A40(0) e^{cΔt} の形なら A40(0) = A40(Δt/2)²/A40(Δt) で
  時間刻み 0 の値が出る(dt0)。時間中心の計算の A40 は、これに合うはずである。
"""
import sys, os, glob, math, re
import numpy as np
G = 9.8; H = 1.0; DX = 0.25; T = 2.24; U0 = 0.5
PD = 2.0 / (2.0 + math.sqrt(2.0))
OMEGA = 2 * math.pi / T
# 構成: (流速 U0, 波の向き, 窓の始め (s), 窓の終わりの上限 (s), 合わせる理論)
# 窓は、波列の先頭(群速度)が計測区間の遠い端に着いた後に始め、向こうの端で反射した波が戻る前に終える
CASES = {"result": (U0, +1, 45, 95, "nh"), "result_0": (0.0, -1, 65, 100, "nh"), "result_c": (U0, -1, 75, 110, "nh"),
         "result_h": (U0, +1, 45, 88, "hydro"), "result_hc": (U0, -1, 65, 100, "hydro"),
         # 時間刻みを半分にした構成(param_dt.txt・param_c_dt.txt・param_hc_dt.txt)。窓は元の構成と同じ
         "result_dt": (U0, +1, 45, 95, "nh"), "result_c_dt": (U0, -1, 75, 110, "nh"), "result_hc_dt": (U0, -1, 65, 100, "hydro"),
         # 鉛直加速度の移流項つき(param_adv.txt・param_c_adv.txt・param_c_adv_dt.txt)。逆流は群速度が 1.28 m/s と
         # 小さく、波列の先頭が計測区間の遠い端に着くのが 78 s なので、窓を遅らせて計算を 120 s まで回す
         "result_adv": (U0, +1, 45, 95, "nh_adv"), "result_c_adv": (U0, -1, 92, 120, "nh_adv"),
         "result_c_adv_dt": (U0, -1, 92, 120, "nh_adv"),
         # 時間中心(f_time_center = 1。param_tc.txt・param_c_tc.txt と、時間刻みを半分にした param_tc_dt.txt・
         # param_c_tc_dt.txt)。窓は時間中心なしの同じ構成と同じ
         "result_tc": (U0, +1, 45, 95, "nh"), "result_c_tc": (U0, -1, 75, 110, "nh"),
         "result_tc_dt": (U0, +1, 45, 95, "nh"), "result_c_tc_dt": (U0, -1, 75, 110, "nh")}
MODELS = ("nh", "nh_gal", "hydro", "exact")
ALL_MODELS = MODELS + ("nh_adv",)           # 移流項つきのスキームの式を含む全部
DT = 0.02                                   # 時間刻みを半分にしていない構成の時間刻み (s)
DT_PAIRS = {"result": "result_dt", "result_c": "result_c_dt", "result_hc": "result_hc_dt",
            "result_c_adv": "result_c_adv_dt"}                                               # 元の構成: 半分の構成
# 時間中心の構成: (その時間刻み半分, 時間中心なしの同じ構成, その時間刻み半分)
TC_PAIRS = {"result_tc": ("result_tc_dt", "result", "result_dt"), "result_c_tc": ("result_c_tc_dt", "result_c", "result_c_dt")}
TC_NAMES = set(TC_PAIRS) | {v[0] for v in TC_PAIRS.values()}
DIST = 40.0                                 # 振幅の変化を測る距離 (m)(計測区間の長さ)

def enc_lambda(k, dx=DX):
    lp = 1.0 - PD; ld = PD / 2.0
    return 2.0 * (lp * (1 - math.cos(k * dx)) + 2 * ld * (1 - math.cos(k * dx))) / dx**2

def adv_symbol(k, u0):
    """移流項つきの圧力の式に足す u·∇(∇·u) の、流れの向きの勾配(中心差分)の記号 U0 k_s = U0 sin(kΔx)/Δx"""
    return u0 * math.sin(k * DX) / DX

def residual(k, omega, u0, model):
    """分散関係の左辺 − 右辺(k は符号つき)。根が、その流れの上を角振動数 omega で進む波の波数"""
    lam = enc_lambda(abs(k)); mu = 0.25 * H * H * lam; s = omega - u0 * k
    if model == "nh":
        return s * (omega * (1 + mu) - u0 * k) - G * H * lam
    if model == "nh_adv":
        return s * (omega * (1 + mu) - u0 * k - mu * adv_symbol(k, u0)) - G * H * lam
    if model == "nh_gal":
        return s * s * (1 + mu) - G * H * lam
    if model == "hydro":
        return s * s - G * H * lam
    return s * s - G * abs(k) * math.tanh(abs(k) * H)

def solve_k(u0, sgn, model):
    """sgn = +1: +x へ進む波(k > 0)、−1: −x へ進む波(k < 0)。model: MODELS のどれか"""
    # 二分法: k の絶対値 0.05〜5 /m
    lo, hi = 0.05 * sgn, 5.0 * sgn
    flo = residual(lo, OMEGA, u0, model)
    for _ in range(200):
        mid = 0.5 * (lo + hi); fm = residual(mid, OMEGA, u0, model)
        if (fm > 0) == (flo > 0): lo, flo = mid, fm
        else: hi = mid
    return 0.5 * (lo + hi)

def omega_k(k, u0, model):
    """波数 k(符号つき)の波の、地面に固定した座標の角振動数(ω − U0 k > 0 の枝)"""
    lam = enc_lambda(abs(k)); mu = 0.25 * H * H * lam
    if model in ("nh", "nh_adv"):   # (1 + μ) ω² − [a (2 + μ) + μ a_N] ω + a (a + μ a_N) − gHΛ = 0 の大きい方の根
        a = u0 * k; an = adv_symbol(k, u0) if model == "nh_adv" else 0.0      # a = U0 k、a_N = U0 k_s(移流項なしは 0)
        b = a * (2 + mu) + mu * an
        return (b + math.sqrt(b * b - 4 * (1 + mu) * (a * (a + mu * an) - G * H * lam))) / (2 * (1 + mu))
    if model == "nh_gal":
        return u0 * k + math.sqrt(G * H * lam / (1 + mu))
    if model == "hydro":
        return u0 * k + math.sqrt(G * H * lam)
    return u0 * k + math.sqrt(G * abs(k) * math.tanh(abs(k) * H))

def group_velocity(k, u0, model):
    """群速度 dω/dk(符号つき。+x が正)"""
    e = 1e-5
    return (omega_k(k + e, u0, model) - omega_k(k - e, u0, model)) / (2 * e)

def dt_rate(k, u0, model, dt):
    """時間刻み dt による振幅の変化の割合 r (1/s)。k は符号つき(+x が正)、model は "nh"・"nh_adv"・"hydro"。
    Δt の 1 次まで。r = (Δt/2) ω a (F X + Y)/(X + Y)、X = ω − a、Y = ω − F (a + μ a_N)(冒頭の説明)"""
    lam = enc_lambda(abs(k)); mu = 0.25 * H * H * lam
    f = 1.0 / (1.0 + mu) if model in ("nh", "nh_adv") else 1.0
    om = omega_k(k, u0, model); a = u0 * k
    an = adv_symbol(k, u0) if model == "nh_adv" else 0.0
    x = om - a; y = om - f * (a + mu * an) if model != "hydro" else om - a
    return 0.5 * dt * om * a * (f * x + y) / (x + y)

def dt_change(u0, sgn, model, dt, dist=DIST):
    """波列が群速度で dist 進む間の、時間刻みによる振幅の変化(倍率)"""
    k = solve_k(u0, sgn, model)
    return math.exp(dt_rate(k, u0, model, dt) * dist / abs(group_velocity(k, u0, model)))

def dt0(a_dt, a_half):
    """時間刻み dt と dt/2 の振幅の倍率から、時間刻み 0 へ外挿した倍率(倍率が A(0) e^{c dt} の形として)"""
    return a_half * a_half / a_dt

def probe(csv):
    t, h = [], []
    for line in open(csv):
        if line.startswith("#"): continue
        c = [float(x) for x in line.split(",")]
        t.append(c[1] * 60.0); h.append(c[3])      # 時刻は分の列(5 桁。時の列より細かい)
    return np.array(t), np.array(h)

def probe_x(csv):
    """プローブの x(見出しの列番号 ix から。セルの中心)"""
    return (int(re.search(r"ix =,\s*(\d+)", open(csv).read(400)).group(1)) - 0.5) * DX

def analyze(resdir, u0, sgn, t1, t2):
    """x、測った波数、振幅 |A|(x の順)、進む向きに 40 m での振幅の変化(負なら進む向きに減る)"""
    files = sorted(glob.glob(os.path.join(resdir, "probes", "probe*.csv")))
    x = np.array([probe_x(f) for f in files])
    n_per = int((t2 - t1) / T); tw = n_per * T
    A = []
    for f in files:
        t, h = probe(f)
        sel = (t >= t1) & (t < t1 + tw)
        eta = h[sel] - h[sel].mean()
        A.append(2.0 / sel.sum() * np.sum(eta * np.exp(-1j * OMEGA * t[sel])))
    A = np.array(A)
    phase = np.unwrap(np.angle(A))
    k_meas = abs(np.polyfit(x, phase, 1)[0])     # |dφ/dx|(符号は進行方向の約束に依るので大きさで比べる)
    amp = np.abs(A)
    slope = np.polyfit(x, np.log(np.maximum(amp, 1e-12)), 1)[0]
    return x, k_meas, amp, math.exp(sgn * slope * DIST) - 1.0

def table(dirs):
    """構成ごとの (名前, 測った波数, 理論の波数の辞書, 合わせる理論, 波を出す端に近い端の振幅, 振幅の変化)"""
    rows = []
    for d in dirs:
        if not os.path.isdir(d): continue
        u0, sgn, t1, t2, model = CASES.get(os.path.basename(os.path.normpath(d)), (U0, +1, 45, 95, "nh"))
        x, km, amp, chg = analyze(d, u0, sgn, t1, t2)
        kth = {m: abs(solve_k(u0, sgn, m)) for m in ALL_MODELS}
        rows.append((d, u0, sgn, km, kth, model, amp[0] if sgn > 0 else amp[-1], chg))
    return rows

if __name__ == "__main__":
    print(f"{'case':15s} {'U0':>5s} dir {'k_meas':>8s} {'k_NH':>8s} {'k_NHadv':>8s} {'k_NHgal':>8s} {'k_hyd':>8s} {'k_exact':>8s} {'theory':>7s} {'k/k_th':>7s} {'a(near)':>8s} {'change/40m':>10s} {'by dt':>7s}")
    for d, u0, sgn, km, kth, model, a0, chg in table(sys.argv[1:] or list(CASES)):
        name = os.path.basename(os.path.normpath(d))
        dt = DT / 2 if name.endswith("_dt") else DT
        by_dt = 0.0 if name in TC_NAMES else dt_change(u0, sgn, model, dt) - 1      # 時間中心は Δt の 1 次の分が 0
        print(f"{d:15s} {u0:5.2f} {'+x' if sgn > 0 else '-x':>3s} {km:8.4f} {kth['nh']:8.4f} {kth['nh_adv']:8.4f} {kth['nh_gal']:8.4f} {kth['hydro']:8.4f} {kth['exact']:8.4f} {model:>7s} {km/kth[model]:7.4f} {a0*100:6.2f}cm {chg:+10.3f} {by_dt:+7.3f}")
