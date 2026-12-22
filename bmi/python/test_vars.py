#!/usr/bin/env python3
"""bmi_vars: 機能依存の BMI 変数(動的変数表)の受け入れ試験(test/bmi_vars で実行)。

developer.md §76。変数表は「その量を生産する機能が有効な格子にだけ載る」:

  A. 構成 none(機能なし): 出力 = 基本 12・入力 = 基本 4。地下貯留 hg・
     積雪 swe は変数表になく、get / set は BmiError(機能無効 = 未知名と同じ)。
     粗度 rn(P 区分。§77)は常時存在し、get が rn0 と厳密一致、負値の set は
     BmiError、同値の set は受理(効果の検査は test_set_value.py D1/D2 = wave)。
  B. 構成 full(バケツ地下水 + 気温 + 積雪): hg・swe が出力表に載り、
     - t0 の swe = snow_swe0、hg = 0(厳密)
     - 半分まで進めた hg・swe が解析値(毎ステップ一定増分)と一致
     - get の場が同時刻の分布出力(Hg/Sw/H ファイル。4 桁)と一致 = 行順の整合
     - 期間最大 hmax >= h、終了時の hmax が H9999(期間最大の要約出力)と一致
  C. 構成 ga(Green-Ampt。毛管吸引 ψf > 0): hg・swe の get は full と同じ。土層厚 sd
     (Green-Ampt が使う)も載り、値は sd0。半分まで進めた hg が Green-Ampt の離散式
     (ga_step。累積浸透深 F は hg そのもの)を n ステップ回した値と一致
  D. 同一プロセスでの再 initialize(none → full → none)で変数表が作り直される

hg・swe の set(§76 段 2)は run_set_* が検査する:
  E. full を半分まで進めて get した hg・swe をそのまま set して継続したランの
     Log が、無介入ランの Log と全行一致。負値の set は BmiError。
     違う値の set: 半分で hg・swe に全セル DSET を足した値を set して継続すると、
     終了時の hg・swe が無介入ラン + DSET、h が無介入ランと厳密に一致する
     (バケツの浸透は fx = rate·dt のまま hg によらず、雪は融けない)
  F. ga の hg の set も受理する(Green-Ampt は F を hg そのものとし、私有の状態を
     持たない)。半分で hg に全セル DSET を足して set すると、次の 1 ステップの浸透量が
     置き換えた hg を F とした離散式と一致し(置き換える前の F なら 15 % 大きい)、
     終了時の h + hg が無介入ラン + DSET(閉じた領域で降水は雪)。同じ値の set の前後で
     Log が全行一致。none の hg set は BmiError(A)
"""

import os
import shutil
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from encflow import (ENCflow, BmiError, VAR_DEPTH, VAR_DEPTH_MAX,  # noqa: E402
                     VAR_GW_STORAGE, VAR_SWE, VAR_SOIL_THICKNESS, VAR_MANNING_N)

N_BASE_OUT = 12      # 無条件に存在する出力変数(h, z, pre, e, vv, qq, ux, uy, hmax, vvmax, qqmax, rn)
N_BASE_IN = 4        # 同 入力(h, z, pre, rn)
RATE = 10.0 / 3600.0 / 1000.0     # バケツの浸透能 (m/s。param_full の gw_infil_mmh)
PRE = 36.0 / 3600.0 / 1000.0      # 降雨強度 (m/s。全て雪になる)
SWE0 = 100.0e-3                   # 初期積雪水量 (m)
RN0 = 0.03                        # 粗度係数(param_*.txt の rn0。P 区分の get の検査)
DT = 0.5
T_HALF = 30.0
T_END = 60.0
DSET = 0.01                       # E・F の違う値の set で hg・swe に足す量 (m)
H0 = 0.05                         # 初期水深 (m。param_*.txt の h0)
KSV = 10.0 / 1000.0 / 3600.0      # Green-Ampt の K_sv (m/s。param_ga は既定の gw_ksv_mmh = 10 mm/h)
PSIF = 1.0e-4                     # 同 毛管圧力水頭 ψf (m。param_ga の gw_psif)
DTHETA = 0.2                      # 同 水分不足量 Δθ(= sy0)
SD0 = 1.0                         # 土層厚 (m。param_ga の sd0。容量は SD0·DTHETA)


def fail(msg):
    print(f"test_vars: FAIL: {msg}")
    sys.exit(1)


def expect_error(what, func):
    try:
        func()
    except BmiError:
        return
    fail(f"{what} did not raise BmiError")


def ga_step(hg, h):
    """Green-Ampt の 1 ステップの浸透量(src/m_gwflow_greenampt.f90 の calc と同じ式)。

    f_v = K_sv (1 + ψf Δθ / max(F, K_sv Δt))、浸透量 = min(f_v Δt, h, s_d Δθ − hg)。累積浸透深 F は hg そのもの
    (F ≡ hg の閉包)。平坦・閉領域で全セル同じなので、Δt は時間刻み(dt_gwflow なし)"""
    fv = KSV * (1.0 + PSIF * DTHETA / np.maximum(hg, KSV * DT))
    return np.maximum(np.minimum(np.minimum(fv * DT, h), SD0 * DTHETA - hg), 0.0)


def ga_series(n):
    """Green-Ampt の離散式を t = 0(hg = 0、h = H0)から n ステップ回した hg"""
    hg, h = 0.0, H0
    for _ in range(n):
        fx = ga_step(hg, h)
        hg, h = hg + fx, h - fx
    return hg


def load_field(path):
    """分布出力(行 1 = 北)を BMI 標準形(行 0 = 南)に"""
    return np.flipud(np.loadtxt(path))


def check_names(m, tag, extra_out, extra_in):
    names = m.output_var_names
    inames = m.input_var_names
    if len(names) != N_BASE_OUT + len(extra_out):
        fail(f"{tag}: {len(names)} output names, expected {N_BASE_OUT + len(extra_out)}: {names}")
    if len(inames) != N_BASE_IN + len(extra_in):
        fail(f"{tag}: {len(inames)} input names, expected {N_BASE_IN + len(extra_in)}: {inames}")
    for v in extra_out:
        if v not in names or not m.has(v):
            fail(f"{tag}: {v} missing from output names")
    for v in extra_in:
        if v not in inames:
            fail(f"{tag}: {v} missing from input names")
    for v in (VAR_GW_STORAGE, VAR_SWE):
        if v not in extra_out and (v in names or v in inames or m.has(v)):
            fail(f"{tag}: {v} listed although the feature is disabled")


def run_none():
    with ENCflow("param_none.txt") as m:
        check_names(m, "none", [], [])
        expect_error("none: get(hg)", lambda: m.get(VAR_GW_STORAGE))
        expect_error("none: get(swe)", lambda: m.get(VAR_SWE))
        zeros = np.zeros(m.nx * m.ny)
        expect_error("none: set(hg)", lambda: m.set(VAR_GW_STORAGE, zeros))
        expect_error("none: set(swe)", lambda: m.set(VAR_SWE, zeros))
        rn = m.get(VAR_MANNING_N)
        if VAR_MANNING_N not in m.input_var_names or np.any(rn != RN0):
            fail(f"none: rn: listed {VAR_MANNING_N in m.input_var_names}, {rn.min()}..{rn.max()} != {RN0}")
        expect_error("none: set(rn < 0)", lambda: m.set(VAR_MANNING_N, rn - 1.0))
        m.set(VAR_MANNING_N, rn)
        m.update_until(m.end_time)
        if np.any(m.get(VAR_MANNING_N) != RN0):
            fail("none: rn changed after same-value set")
    print("test_vars: A (none): hg/swe absent, get/set rejected; rn = rn0, set accepted")


def run_full(param, tag, extra_in):
    with ENCflow(param) as m:
        extra_out = [VAR_GW_STORAGE, VAR_SWE]
        if tag == "ga":
            extra_out.append(VAR_SOIL_THICKNESS)      # Green-Ampt は土層厚を使う
        check_names(m, tag, extra_out, extra_in)
        if tag == "ga" and np.max(np.abs(m.get(VAR_SOIL_THICKNESS) - 1.0)) > 0.0:
            fail(f"{tag}: sd != sd0")
        swe = m.get(VAR_SWE)
        hg = m.get(VAR_GW_STORAGE)
        if np.max(np.abs(swe - SWE0)) > 1e-15 or np.any(hg != 0.0):
            fail(f"{tag}: initial swe/hg: swe {swe.min()}..{swe.max()}, hg max {hg.max()}")
        m.update_until(T_HALF)
        nstep = round(T_HALF / DT)
        swe = m.get2d(VAR_SWE)
        hg = m.get2d(VAR_GW_STORAGE)
        h = m.get2d(VAR_DEPTH)
        if tag == "full":
            # バケツ: fx = min(rate·dt, h, cap − hg) = rate·dt(h・容量は十分)。
            # 雪: 全て雪なので swe += pre·dt。いずれも毎ステップ一定増分
            if np.max(np.abs(hg - nstep * RATE * DT)) > 1e-9 * nstep * RATE * DT:
                fail(f"{tag}: hg at t={T_HALF}: {hg.min()}..{hg.max()} != {nstep * RATE * DT}")
        else:
            # Green-Ampt: 毛管吸引の項で浸透能が F(= hg)とともに下がる。離散式を同じ回数回した値と比べる
            hg_ga = ga_series(nstep)
            if np.max(np.abs(hg - hg_ga)) > 1e-9 * hg_ga:
                fail(f"{tag}: hg at t={T_HALF}: {hg.min()}..{hg.max()} != {hg_ga} (Green-Ampt recursion)")
        if np.max(np.abs(swe - (SWE0 + nstep * PRE * DT))) > 1e-9 * SWE0:
            fail(f"{tag}: swe at t={T_HALF}: {swe.min()}..{swe.max()} != {SWE0 + nstep * PRE * DT}")
        # 分布出力(dt_file = 30 s → 番号 1)との一致(4 桁。行順の整合を含む)
        rdir = {"full": "result_full", "ga": "result_ga"}[tag]
        for name, arr, scale in ((f"{rdir}/Hg0001.txt", hg, 1.0),
                                 (f"{rdir}/Sw0001.txt", swe, 1000.0),
                                 (f"{rdir}/H0001.txt", h, 1.0)):
            f = load_field(name)
            if f.shape != arr.shape or np.max(np.abs(f - arr * scale)) > 6e-5:
                fail(f"{tag}: get != file {name}: max diff {np.max(np.abs(f - arr * scale))}")
        m.update_until(m.end_time)
        hmax = m.get2d(VAR_DEPTH_MAX)
        h = m.get2d(VAR_DEPTH)
        if np.any(hmax < h):
            fail(f"{tag}: hmax < h")
    f = load_field(f"{rdir}/H9999.txt")
    if np.max(np.abs(f - hmax)) > 6e-5:
        fail(f"{tag}: hmax != H9999: max diff {np.max(np.abs(f - hmax))}")
    print(f"test_vars: {'B' if tag == 'full' else 'C'} ({tag}): hg/swe listed, values and files consistent")


def run_reinit():
    counts = []
    for param in ("param_none.txt", "param_full.txt", "param_none.txt"):
        with ENCflow(param) as m:
            counts.append(len(m.output_var_names))
    if counts != [N_BASE_OUT, N_BASE_OUT + 2, N_BASE_OUT]:   # full は hg・swe の 2 つが増える
        fail(f"re-initialize: output counts {counts}")
    print("test_vars: D (re-initialize): variable table regenerated per initialize")


def compare_logs(fa, fb, what):
    la = open(fa, encoding="utf-8").read().splitlines()
    lb = open(fb, encoding="utf-8").read().splitlines()
    if la != lb:
        for i, (a, b) in enumerate(zip(la, lb)):
            if a != b:
                fail(f"{what}: Log differs at line {i + 1}:\n  {a}\n  {b}")
        fail(f"{what}: Log differs in length ({len(la)} vs {len(lb)})")
    print(f"test_vars: {what}: Log identical ({len(la)} lines)")


def run_set_invariance():
    """E. 同値 set の不変性と、違う値の set が効くこと(hg・swe)"""
    with ENCflow("param_full.txt") as m:
        m.update_until(m.end_time)
        ref = {v: m.get(v) for v in (VAR_GW_STORAGE, VAR_SWE, VAR_DEPTH)}   # 無介入ランの終了時
    shutil.copy("result_full/Log.txt", "Log_full_noset.txt")
    with ENCflow("param_full.txt") as m:
        m.update_until(T_HALF)
        hg = m.get(VAR_GW_STORAGE)
        swe = m.get(VAR_SWE)
        expect_error("full: set(hg < 0)", lambda: m.set(VAR_GW_STORAGE, -np.ones_like(hg)))
        expect_error("full: set(swe < 0)", lambda: m.set(VAR_SWE, -np.ones_like(swe)))
        m.set(VAR_GW_STORAGE, hg)
        m.set(VAR_SWE, swe.reshape(m.ny, m.nx))
        m.update_until(m.end_time)
        if np.any(m.get(VAR_GW_STORAGE) < hg) or np.any(m.get(VAR_SWE) < swe):
            fail("full: state decreased after same-value set")
    compare_logs("Log_full_noset.txt", "result_full/Log.txt",
                 "E (full): same-value set of hg/swe is invariant")
    # 違う値の set: 次のステップの冒頭で置き換わり、その後は無介入ランと同じ増分が積まれる。
    # バケツの fx = min(rate·dt, h, cap − hg) は hg を DSET 上げても rate·dt のままなので h は変わらない。
    # 許容 1e-9·DSET は、足し算の順序による丸め(1e-16 m 程度)より十分大きく、1 ステップの増分
    # (hg 1.4e-6 m、swe 5e-6 m。set が 1 ステップずれる・毎ステップ再適用される誤り)より十分小さい
    with ENCflow("param_full.txt") as m:
        m.update_until(T_HALF)
        m.set(VAR_GW_STORAGE, m.get(VAR_GW_STORAGE) + DSET)
        m.set(VAR_SWE, m.get(VAR_SWE) + DSET)
        m.update_until(m.end_time)
        out = {v: m.get(v) for v in (VAR_GW_STORAGE, VAR_SWE, VAR_DEPTH)}
    d = max(np.max(np.abs(out[v] - (ref[v] + DSET))) for v in (VAR_GW_STORAGE, VAR_SWE))
    if d > 1e-9 * DSET:
        fail(f"full: hg/swe after set(+{DSET}) differ from the no-set run + {DSET}: max |d| = {d:.3e}")
    if not np.array_equal(out[VAR_DEPTH], ref[VAR_DEPTH]):
        fail(f"full: h changed by set(hg/swe +{DSET}): max |d| = "
             f"{np.max(np.abs(out[VAR_DEPTH] - ref[VAR_DEPTH])):.3e}")
    print(f"test_vars: E (full): set of hg/swe + {DSET} m at t = {T_HALF:g} s carried to the end "
          f"(max |d| = {d:.1e}), h unchanged")


def run_set_ga():
    """F. Green-Ampt の hg の set: 受理され、置き換えた hg が累積浸透深 F として次のステップの浸透能に効く"""
    with ENCflow("param_ga.txt") as m:
        m.update_until(m.end_time)
        ref = {v: m.get(v) for v in (VAR_GW_STORAGE, VAR_DEPTH)}   # 無介入ランの終了時
    shutil.copy("result_ga/Log.txt", "Log_ga_noset.txt")
    # 違う値の set: 30 s の hg に DSET を足して set し、1 ステップだけ進めて浸透量を離散式と比べる。
    # 置き換えた hg が F なら f_v は 1 + ψf·Δθ/hg の hg が DSET だけ大きい値で決まる。置き換える前の F
    # (私有の F を持つ実装)なら浸透量は 15 % 大きく、set が次のステップの後に効く実装なら浸透量は 0 に見える
    with ENCflow("param_ga.txt") as m:
        m.update_until(T_HALF)
        hg_a = m.get(VAR_GW_STORAGE)
        h_a = m.get(VAR_DEPTH)
        hg_s = hg_a + DSET
        m.set(VAR_GW_STORAGE, hg_s)
        m.update()
        hg_b = m.get(VAR_GW_STORAGE)
        h_b = m.get(VAR_DEPTH)
        fx = ga_step(hg_s, h_a)
        fx_old = ga_step(hg_a, h_a)
        d = max(np.max(np.abs((hg_b - hg_s) - fx)), np.max(np.abs((h_a - h_b) - fx)))
        if d > 1e-9 * np.min(fx):
            fail(f"ga: infiltration in the step after set(hg + {DSET}) is {np.max(hg_b - hg_s):.6e} m (h: "
                 f"{np.max(h_a - h_b):.6e} m), expected {np.max(fx):.6e} m with F = the set hg "
                 f"({np.max(fx_old):.6e} m with the old F)")
        m.update_until(m.end_time)
        out = {v: m.get(v) for v in (VAR_GW_STORAGE, VAR_DEPTH)}
    # 閉じた領域で降水はすべて雪なので、各セルの h + hg は一定。set で足した DSET だけ無介入ランより多い
    dm = np.max(np.abs((out[VAR_GW_STORAGE] + out[VAR_DEPTH]) - (ref[VAR_GW_STORAGE] + ref[VAR_DEPTH] + DSET)))
    if dm > 1e-9 * DSET:
        fail(f"ga: h + hg after set(hg + {DSET}) differs from the no-set run + {DSET}: max |d| = {dm:.3e}")
    print(f"test_vars: F (ga): set of hg + {DSET} m accepted; infiltration in the next step "
          f"{np.max(fx):.4e} m = the recursion with F = the set hg (max |d| = {d:.1e}; the old F gives "
          f"{np.max(fx_old):.4e} m); h + hg at the end = no-set run + {DSET} (max |d| = {dm:.1e})")
    # 同じ値の set(hg・swe)。このランの result_ga/ が残る(Fig.py が読む。Log は無介入ランと同じ)
    with ENCflow("param_ga.txt") as m:
        if VAR_GW_STORAGE not in m.input_var_names:
            fail("ga: hg missing from input names")
        m.update_until(T_HALF)
        hg = m.get(VAR_GW_STORAGE)
        expect_error("ga: set(hg < 0)", lambda: m.set(VAR_GW_STORAGE, -np.ones_like(hg)))
        m.set(VAR_GW_STORAGE, hg)
        m.set(VAR_SWE, m.get(VAR_SWE))
        m.update_until(m.end_time)
    compare_logs("Log_ga_noset.txt", "result_ga/Log.txt", "F (ga): same-value set of hg/swe is invariant")


def main():
    os.chdir(os.getcwd())
    for d in ("result_none", "result_full", "result_ga"):
        shutil.rmtree(d, ignore_errors=True)
    run_none()
    run_full("param_full.txt", "full", extra_in=[VAR_GW_STORAGE, VAR_SWE] if "--set" in sys.argv else [])
    run_full("param_ga.txt", "ga", extra_in=[VAR_GW_STORAGE, VAR_SWE] if "--set" in sys.argv else [])
    run_reinit()
    if "--set" in sys.argv:
        run_set_invariance()
        run_set_ga()
    print("test_vars: all checks passed")


if __name__ == "__main__":
    main()
