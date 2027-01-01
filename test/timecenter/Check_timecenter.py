#!/usr/bin/env python3
"""test/timecenter の検定(時間中心 f_time_center = 1。developer.md §166)。

  (1) dam    : 閉じた水槽の部分ダム破壊(param.txt)。クーラン数の最大が CN_WARN 未満、水量の保存
               (Log の S の変化が TOL_VOL 以下)、濡れていくセル・乾いていくセル・濡れないセルが
               どれも十分にあること(N_WET・N_DRY・N_NEVER 以上。構成が乾湿の両方を通っていることの確認)。
  (2) restart: 途中で保存して再開した計算が、通しの計算と一致する(終了時の H・u・v の bil、再開した時刻より
               後の Log.txt の行、再開後のプローブの行がバイト一致)。
  (3) nohist : 時間中心なしで保存した状態から時間中心ありで再開した計算(1 つ前のステップの値がない)が、
               最後まで進み、水量を保存する。
  (4) wave   : 一様流の上の小さな山。分かれた 2 つの山の高さと位置を終了時の H(bil)から読む。
        (a) 時間中心の高さが時間刻みによらない(Δt と Δt/2 の差が a/2 の TOL_TC_DT 以下。エッジ水深の
            取り方 f_hcap_upwind = 0・1 の両方)。
        (b) 時間中心(f_hcap_upwind = 0)の高さが線形の理論 a/2 と TOL_TC_A 以内、位置が X0 + (U0 ± c) T と
            TOL_X 以内。
        (c) 既定の形の高さの時間中心に対する比が、線形の解析の値 σ/√(σ² + 2 D± T) と TOL_DF 以内
            (D± = ∓(Δt/2)(c ± U0) U0。Δt と Δt/2 の両方)。
        (d) f_hcap_upwind = 1(既定)の時間中心の高さが a/2 と TOL_UP_A 以内(風上のエッジ水深による
            減衰を含む。表に出す)。
        (e) 流れに直角な向きに一様(行の差が TOL_ROW 以下)、山から離れた所が乱れない(TOL_FAR 以下)。
  (5) warn   : クーラン数の警告。クーラン数が CN_WARN を超える tc_cn で、最初に超えたときの 1 行と終了時の
               まとめの 1 行が出て、数えたステップが全ステップ(TT/Δt)に一致する。CN_WARN 未満の計算では
               警告が出ない。tc_cn の山の高さが tc と TOL_CN 以内(常流の安定の上限 0.6 の内)。

  python3 Check_timecenter.py dam [結果の場所]            (1)
  python3 Check_timecenter.py restart <通し> <再開>        (2)
  python3 Check_timecenter.py nohist <再開>                (3)
  python3 Check_timecenter.py wave [table]                 (4)(5)。table で表も出す
失敗があれば終了コード 1。
"""
import array
import math
import os
import re
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_timecenter.py: checks of test/timecenter (time centering f_time_center = 1; developer.md §166)

  python3 Check_timecenter.py dam [result directory]           (1) partial dam break in a closed tank
  python3 Check_timecenter.py restart <full run> <restarted>   (2) a restarted run matches the full run
  python3 Check_timecenter.py nohist <restarted>               (3) restart without the previous step's values
  python3 Check_timecenter.py wave [table]                     (4)(5) small humps on a uniform flow and the
                                                               Courant-number warning; table also prints the table
Exit code 1 on any failure.
"""

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_init as mi   # noqa: E402

CN_WARN = 0.5                      # クーラン数の警告の閾値(src/m_swflow_enc.f90 の tc_cn_warn)
TOL_VOL = 1e-12                    # 水量の保存(相対)
N_WET, N_DRY, N_NEVER = 1000, 20, 100
DD = 1e-3                          # 移動限界水深 dd (m。既定)
TOL_TC_DT = 0.005
TOL_TC_A, TOL_X = 0.03, 0.75
TOL_DF = 0.02
TOL_UP_A = 0.12
TOL_ROW, TOL_FAR = 2e-7, 1e-6
TOL_CN = 0.03


def read_bil(resdir, name, nx, ny):
    """bil(float32・リトルエンディアン。先頭行が北端)を、行ごとのリストの並び(ny 行 × nx 列)で返す。
    標準ライブラリだけで読む(CI のランナーには numpy がない。developer.md §10)。"""
    a = array.array("f")
    with open(f"{resdir}/{name}.bil", "rb") as f:
        a.frombytes(f.read())
    if sys.byteorder != "little":
        a.byteswap()
    if len(a) != nx * ny:
        raise SystemExit(f"FAIL: {resdir}/{name}.bil is not {nx} × {ny} ({len(a)})")
    return [a[j * nx:(j + 1) * nx].tolist() for j in range(ny)]


def read_log(resdir):
    """Log.txt の行を (時刻 s, S, Cn_max, 行の文字列) の並びで返す。"""
    rows = []
    for line in open(f"{resdir}/Log.txt"):
        c = line.split()
        if not c or not c[0][0].isdigit():
            continue
        hh, mm, ss = c[0].split(":")
        rows.append((int(hh) * 3600 + int(mm) * 60 + float(ss), float(c[2]), float(c[5]), line))
    return rows


def param_value(path, key):
    m = re.search(rf"^\s*{key}\s*=\s*([^!\s]+)", open(path, encoding="utf-8").read(), re.M)
    if not m:
        raise SystemExit(f"FAIL: {path} has no {key}")
    return float(m.group(1))


# ---------------- (1) dam ----------------
def check_dam(resdir):
    ok = True
    # param.txt が make_init.py の定数と同じ格子・時間であること
    here = os.path.dirname(os.path.abspath(__file__))
    for key, val in (("dt", mi.DAM_DT), ("tt", mi.DAM_TT), ("nx", mi.DAM_NX), ("ny", mi.DAM_NY),
                     ("dx", mi.DAM_DX), ("dy", mi.DAM_DX), ("rn0", mi.DAM_RN)):
        if param_value(f"{here}/param.txt", key) != val:
            print(f"FAIL (1) dam: {key} in param.txt differs from the value {val} in make_init.py")
            ok = False
    rows = read_log(resdir)
    cn = max(r[2] for r in rows)
    s0 = rows[0][1]
    dvol = max(abs(r[1] - s0) for r in rows) / s0
    nx, ny = mi.DAM_NX, mi.DAM_NY
    h0, h1, hmax = ([v for row in read_bil(resdir, n, nx, ny) for v in row] for n in ("H0000", "H9998", "H9999"))
    n_wet = sum(1 for a, b in zip(h0, h1) if a < DD and b >= DD)
    n_dry = sum(1 for m, b in zip(hmax, h1) if m >= DD and b < DD)
    n_never = sum(1 for m in hmax if m <= 0.0)
    print(f"  dam: Cn_max {cn:.4f}, change of the water volume (relative) {dvol:.1e}, wetted cells {n_wet}, dried cells {n_dry}, "
          f"never-wetted cells {n_never} (of {nx * ny})")
    if not cn < CN_WARN:
        print(f"FAIL (1) dam: max Courant number {cn:.4f} is {CN_WARN} or more")
        ok = False
    if dvol > TOL_VOL:
        print(f"FAIL (1) dam: the water volume is not conserved (relative {dvol:.2e} > {TOL_VOL:.0e})")
        ok = False
    for n, lim, what in ((n_wet, N_WET, "wetted cells"), (n_dry, N_DRY, "dried cells"), (n_never, N_NEVER, "never-wetted cells")):
        if n < lim:
            print(f"FAIL (1) dam: {what} {n} (< {lim}); the configuration does not go through wetting and drying")
            ok = False
    return ok


# ---------------- (2) restart ----------------
def check_restart(full, rst):
    ok = True
    for name in ("H9998", "u9998", "v9998"):
        a, b = (open(f"{d}/{name}.bil", "rb").read() for d in (full, rst))
        if a != b:
            print(f"FAIL (2) restart: {name}.bil differs between the uninterrupted and the restarted runs")
            ok = False
    # Log.txt の最大の列(Cn_max・h_max・V_max)は、前の行からの間の最大なので、再開した計算の最初の行
    # (再開した時刻の瞬間の値)は通しの計算の同じ時刻の行と違う。その後の行を比べる
    rr = read_log(rst)
    t1 = rr[0][0]
    rr = rr[1:]
    rf = [r for r in read_log(full) if r[0] > t1 + 1e-9]
    if not rr or [r[3] for r in rf] != [r[3] for r in rr]:
        print(f"FAIL (2) restart: the lines of Log.txt for t > {t1:g} s differ")
        ok = False
    nrow = 0
    for k in range(1, len(mi.DAM_PROBES) + 1):
        pf, pr = ([ln for ln in open(f"{d}/probes/probe{k:04d}.csv") if not ln.startswith("#")] for d in (full, rst))
        tail = pf[len(pf) - len(pr):]
        nrow += len(pr)
        if not pr or tail != pr:
            print(f"FAIL (2) restart: the lines of probe {k} after the restart differ")
            ok = False
    print(f"  restart: restarted at t = {t1:g} s; compared H, u, v at the end (bil), {len(rr)} lines of Log.txt, {nrow} probe lines")
    return ok


# ---------------- (3) nohist ----------------
def check_nohist(rst):
    ok = True
    rows = read_log(rst)
    dvol = max(abs(r[1] - rows[0][1]) for r in rows) / rows[0][1]
    cn = max(r[2] for r in rows)
    print(f"  nohist: t = {rows[0][0]:g}-{rows[-1][0]:g} s, Cn_max {cn:.4f}, change of the water volume (relative) {dvol:.1e}")
    if rows[-1][0] < mi.DAM_TT - 2.0 * mi.DAM_DT * 10:
        print("FAIL (3) nohist: the run did not reach the end time")
        ok = False
    if dvol > TOL_VOL or not cn < CN_WARN:
        print(f"FAIL (3) nohist: the change of the water volume {dvol:.2e} or the Courant number {cn:.4f} is outside the criteria")
        ok = False
    return ok


# ---------------- (4) wave ----------------
def wave_theory():
    """波速 c、終了時の山の位置(下流・上流)。"""
    c = math.sqrt(mi.G * mi.WAVE_H)
    return c, mi.WAVE_X0 + (c + mi.WAVE_U0) * mi.WAVE_TT, mi.WAVE_X0 - (c - mi.WAVE_U0) * mi.WAVE_TT


def wave_ratio(dt):
    """既定の形の山の高さの倍率(下流・上流)。時間刻みの 1 次の振幅の変化 r = (Δt/2) ω U0 k(独自の線形の
    解析。developer.md §165.5)は、波数 k の 2 乗に比例するので拡散係数 D± = ∓(Δt/2)(c ± U0) U0 の拡散
    (下流は負 = 逆拡散)と同じで、ガウス形の山は高さが σ/√(σ² + 2 D T) 倍になる。"""
    c, _, _ = wave_theory()
    dp = -(dt / 2.0) * (c + mi.WAVE_U0) * mi.WAVE_U0
    dm = (dt / 2.0) * (c - mi.WAVE_U0) * mi.WAVE_U0
    s2 = mi.WAVE_SIG ** 2
    return mi.WAVE_SIG / math.sqrt(s2 + 2.0 * dp * mi.WAVE_TT), mi.WAVE_SIG / math.sqrt(s2 + 2.0 * dm * mi.WAVE_TT)


def wave_profile(name):
    """終了時の水深の x 方向の分布(中央の行)、行の間の差の最大、山から離れた所の乱れの最大。"""
    h = read_bil(f"result_{name}", "H9998", mi.WAVE_NX, mi.WAVE_NY)
    row = max(abs(v - w) for r in h for v, w in zip(r, h[0]))
    hm = h[mi.WAVE_NY // 2]
    n = int(20.0 / mi.WAVE_DX)
    far = max(abs(v - mi.WAVE_H) for v in hm[:n] + hm[-n:])
    return hm, row, far


def wave_crest(hm, x0):
    """x0 のまわり ±3σ の最大を放物線で補間した、山の高さ (m) と位置 (m)。"""
    dx = mi.WAVE_DX
    i0 = int(round(x0 / dx - 0.5))
    w = int(3.0 * mi.WAVE_SIG / dx)
    seg = hm[i0 - w:i0 + w + 1]
    i = i0 - w + max(range(len(seg)), key=seg.__getitem__)
    y0, y1, y2 = hm[i - 1], hm[i], hm[i + 1]
    den = y0 - 2.0 * y1 + y2
    d = 0.5 * (y0 - y2) / den if den != 0.0 else 0.0
    return y1 - 0.25 * (y0 - y2) * d - mi.WAVE_H, (i + 0.5 + d) * dx


def wave_results():
    """ケース名 → (下流の高さ, 下流の位置, 上流の高さ, 上流の位置, 行の差, 遠方の乱れ)。"""
    _, xd, xu = wave_theory()
    res = {}
    for name in mi.WAVE_CASES:
        hm, row, far = wave_profile(name)
        res[name] = wave_crest(hm, xd) + wave_crest(hm, xu) + (row, far)
    return res


def read_warnings(name):
    """Screen_<name>.log の時間中心のクーラン数の警告(最初の超過の行の並び、まとめの行の並び、時間中心の
    WARNING の行数。MPI では行の頭が WARNING (rank 0): になる)。"""
    text = open(f"Screen_{name}.log", errors="replace").read()
    first = re.findall(r"f_time_center = 1: Courant number ([0-9.]+) exceeds ([0-9.]+) at t = ([0-9.]+) s", text)
    last = re.findall(r"f_time_center = 1: Courant number exceeded ([0-9.]+) in ([0-9]+) steps \(max ([0-9.]+)\)", text)
    return first, last, len(re.findall(r"WARNING[^\n]*f_time_center", text))


def check_wave(table):
    ok = True
    a2 = mi.WAVE_A / 2.0
    _, xd, xu = wave_theory()
    res = wave_results()
    rows = []
    for name, (tc, dt, hcap) in mi.WAVE_CASES.items():
        ad, pd, au, pu, row, far = res[name]
        rows.append(f"{name:9s} f_time_center {tc}  Δt {dt:.6f} s  f_hcap_upwind {hcap}  downstream {ad / a2:.4f} (x {pd:.2f} m)"
                    f"  upstream {au / a2:.4f} (x {pu:.2f} m)")
        # (e)
        if row > TOL_ROW or far > TOL_FAR:
            print(f"FAIL (4e) {name}: difference between rows {row:.1e} (> {TOL_ROW:.0e}) or disturbance far from the hump {far:.1e} (> {TOL_FAR:.0e})")
            ok = False
    rows.append(f"theory: heights relative to a/2 = {a2 * 1e3:.1f} mm; positions downstream {xd:.2f} m, upstream {xu:.2f} m")

    # (a) 時間中心は時間刻みによらない
    for base in ("tc", "tc_up"):
        for k, lab in ((0, "downstream"), (2, "upstream")):
            d = abs(res[base][k] - res[base + "_dt"][k]) / a2
            rows.append(f"(a) difference between {base} and {base}_dt ({lab}): {d:.5f} (≤ {TOL_TC_DT})")
            if d > TOL_TC_DT:
                print(f"FAIL (4a) {base}: the {lab} crest height changes by {d:.4f} with the time step (> {TOL_TC_DT})")
                ok = False
    # (b) 時間中心と線形の理論
    for name in ("tc", "tc_dt"):
        for k, lab, xt in ((0, "downstream", xd), (2, "upstream", xu)):
            e, ex = abs(res[name][k] / a2 - 1.0), abs(res[name][k + 1] - xt)
            rows.append(f"(b) {name} ({lab}): height difference {e:.4f} (≤ {TOL_TC_A}), position difference {ex:.3f} m (≤ {TOL_X})")
            if e > TOL_TC_A or ex > TOL_X:
                print(f"FAIL (4b) {name}: {lab} crest height difference {e:.4f} (> {TOL_TC_A}) or position difference {ex:.3f} m (> {TOL_X})")
                ok = False
    # (c) 既定の形と線形の解析
    for df, tcn in (("df", "tc"), ("df_dt", "tc_dt")):
        rp, rm = wave_ratio(mi.WAVE_CASES[df][1])
        for k, lab, rt in ((0, "downstream", rp), (2, "upstream", rm)):
            r = res[df][k] / res[tcn][k]
            rows.append(f"(c) {df} / {tcn} ({lab}): {r:.4f}, linear analysis {rt:.4f}, difference {abs(r - rt):.4f} (≤ {TOL_DF})")
            if abs(r - rt) > TOL_DF:
                print(f"FAIL (4c) {df}: the {lab} crest height ratio {r:.4f} does not match the linear analysis {rt:.4f} (> {TOL_DF})")
                ok = False
    # (d) 既定のエッジ水深(風上)
    for name in ("tc_up", "tc_up_dt"):
        for k, lab in ((0, "downstream"), (2, "upstream")):
            e = abs(res[name][k] / a2 - 1.0)
            rows.append(f"(d) {name} ({lab}): height difference {e:.4f} (≤ {TOL_UP_A})")
            if e > TOL_UP_A:
                print(f"FAIL (4d) {name}: {lab} crest height difference {e:.4f} (> {TOL_UP_A})")
                ok = False

    # (5) クーラン数の警告
    nstep = int(round(mi.WAVE_TT / mi.WAVE_CASES["tc_cn"][1]))
    first, last, nwarn = read_warnings("tc_cn")
    rows.append(f"(5) warnings of tc_cn: first exceedance {first}, summary {last}, WARNING lines {nwarn} (number of steps {nstep})")
    good = (len(first) == 1 and len(last) == 1 and nwarn == 2)
    if good:
        cn1, lim1, t1 = (float(v) for v in first[0])
        lim2, n2, cn2 = float(last[0][0]), int(last[0][1]), float(last[0][2])
        good = (lim1 == CN_WARN and lim2 == CN_WARN and CN_WARN < cn1 <= cn2 < 0.6 and n2 == nstep
                and abs(t1 - mi.WAVE_CASES["tc_cn"][1]) < 1e-3)
    if not good:
        print("FAIL (5) tc_cn: the Courant number warnings (1 line at the first exceedance, 1 summary line, all steps) are not as expected")
        ok = False
    for name in mi.WAVE_CASES:
        if name == "tc_cn":
            continue
        f, l, n = read_warnings(name)
        if f or l or n:
            print(f"FAIL (5) {name}: a warning is printed although the Courant number is below {CN_WARN}")
            ok = False
    for k, lab in ((0, "downstream"), (2, "upstream")):
        d = abs(res["tc_cn"][k] - res["tc"][k]) / a2
        rows.append(f"(5) difference between tc_cn and tc ({lab}): {d:.5f} (≤ {TOL_CN})")
        if d > TOL_CN:
            print(f"FAIL (5) tc_cn: the {lab} crest height differs from tc by {d:.4f} (> {TOL_CN})")
            ok = False
    if table:
        print("\n".join("  " + r for r in rows))
    return ok


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "dam":
        ok = check_dam(sys.argv[2] if len(sys.argv) > 2 else "result")
    elif mode == "restart" and len(sys.argv) == 4:
        ok = check_restart(sys.argv[2], sys.argv[3])
    elif mode == "nohist" and len(sys.argv) == 3:
        ok = check_nohist(sys.argv[2])
    elif mode == "wave":
        ok = check_wave(len(sys.argv) > 2 and sys.argv[2] == "table")
    else:
        print(USAGE)
        sys.exit(2)
    if not ok:
        sys.exit(1)
    print(f"  ok   Check_timecenter.py {mode}")


if __name__ == "__main__":
    main()
