#!/usr/bin/env python3
# gwlateral(地下水の側方流 f_gwlateral = 1)の検定(developer.md §16.1・§16.6)
#   使い方: Check_gwlateral.py gauss [resdir]       (既定 result。構成 1 = param.txt)
#           Check_gwlateral.py strip [resdir]       (既定 result_strip。構成 2 = param_strip.txt)
#           Check_gwlateral.py strip_open [resdir]  (既定 result_strip_open。構成 3)
#           Check_gwlateral.py line_open [resdir]   (既定 result_line_open。構成 4)
#           Check_gwlateral.py slope [resdir [screen]] (既定 result_slope と Screen_slope.log。構成 5)
#   読むもの: resdir/Log.txt と、分布出力 Hg0001.bil 以降(float32・BIL・リトルエンディアン)
#             と FILENUMBER.csv(番号と時刻の対応)。slope は画面の記録(安定条件の表示と警告)も読む
#
#   線形化した Boussinesq 方程式: 平坦な基盤で地下貯留 hg の小さな起伏 η は
#     ∂η/∂t = D ∇²η、D = K_sh h̄ / sy、h̄ = H0 / sy(飽和帯厚)
#   に従う。非線形の効果は小さく、同じ流束の式を倍精度で解いた独立の離散モデルで gauss の傾きを
#   +0.07 % 変える(H0 = 0.2 m、A = 4 mm の振幅比 0.02 の 2 乗 0.04 % より大きいが、許容 0.5 % の
#   7 分の 1 以下)。
#   gauss: ガウス形の小山の 2 次モーメントは初期の形によらず d⟨r²⟩/dt = 4D で伸びる。
#     8 方向の通過幅配分(軸 1 − d、斜め d/2。d = gw_diagratio の既定 1/3)の離散演算子でも、
#     内部では Σ w_k |δ_k|² = 4 なので厳密に同じ(縁に届く前の 300〜1800 s で比べる)。許容 0.5 %。
#   strip: 3 × 40 セルの南北に長い帯の南北方向のコサイン形の起伏 cos(π s / L) の減衰率を、
#     東西の縁の列の通水能の欠け(外へ向かう斜めのリンクがなく、南北方向が内部の
#     1 − diagratio/2 倍)を含む離散の予測 λ = D k² · (2 (1 − diagratio/2) + (nx − 2)) / nx と
#     比べる。許容 0.5 %。
#   strip_open・line_open: 塞がれた斜めの配分を軸エッジへ振り替える(f_gw_opening = 1)と、
#     3 × 40 の帯(構成 3)でも幅 1 セルの帯(構成 4。斜めはすべて塞がれる)でも壁沿いの
#     通水能が内部と同じになり、減衰率が λ = D k² に戻る。許容 0.5 %。
#   構成 1〜4 は Log の S_grnd が初期の水量(最初のステップで全量浸透)のまま不変で、地表水が
#   残らないことも確かめる。
#   slope: 南へ一様な勾配 S の 3 × 40 の帯で、init が表示する安定条件の上限を式と比べる
#     (developer.md §192.5)。拡散の上限 0.5 sy Δ² / (K h_max Σ L_k/Δs_k)(Σ L_k/Δs_k = 4 − 2d)と、
#     勾配の上限 sy Δx Δy / (K max_c Σ_k L_k max(0, S_k))。軸の向きの一様な勾配では、内部のセルで
#     (1 − d)Δ S + 2 (d/2)√2 Δ · S/√2 = Δ S、壁際の列でも振り替えた軸の幅 (1 − d/2)Δ と斜め 1 本で
#     Δ S なので、上限は d によらず sy Δ / (K S)。層1(200 s)・層2(2000 s)・拡散(2 層とも 300 s)を
#     表示の有効 4 桁(相対 5e-4)で比べ、dts = 250 s が上限を超える層1だけに警告が 1 回出ることを
#     確かめる。1 歩後の最小の地下貯留(最上段のセルが貯留の K S dts / (sy Δ) = 1.25 倍を出して
#     負になる)は表示だけで判定しない。
#   構成は param*.txt・make_init.py と対で保守する。
import math
import os
import re
import struct
import sys

H0, A = 0.2, 0.004
H0F = struct.unpack("<f", struct.pack("<f", H0))[0]   # 背景の float32 表現(丸めの偏りを除く)
KSH, SY = 0.01, 0.2                                    # gw_ksh_mmh = 36000、sy0
D = KSH * (H0 / SY) / SY                               # 0.05 m²/s
DIAGRATIO = 1.0 / 3.0                                  # gw_diagratio の既定(2026-11-05 から。§98)
ATOL_LOG = 1e-13
CASES = {"gauss": ("result", 121, 121), "strip": ("result_strip", 3, 40),
         "strip_open": ("result_strip_open", 3, 40), "line_open": ("result_line_open", 1, 40),
         "slope": ("result_slope", 3, 40)}
# 構成 5(param_slope.txt・make_init.py の z_slope.txt)
SLOPE, DTS5 = 0.1, 250.0                               # 斜面の勾配、地下水の時間刻み dt_gwflow
SD5, D2 = 0.01, 0.1                                    # 土層厚 sd0、層2の厚さ gw2_depth
SY2, KSH2 = 0.2, 0.001                                 # 層2の gw2_sy、gw2_ksh_mmh = 3600
RTOL_PRINT = 5e-4                                      # es10.3 の表示(有効 4 桁)の丸め


def hms(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def frames(resdir):
    out = []
    with open(os.path.join(resdir, "FILENUMBER.csv")) as f:
        for line in f:
            if line.startswith("#"):
                continue
            c = [v.strip() for v in line.split(",")]
            k, t = int(c[0]), float(c[2])
            if 0 < k < 9000:
                out.append((k, t))
    return out


def read_bil(resdir, k, nx, ny):
    with open(os.path.join(resdir, "Hg%04d.bil" % k), "rb") as f:
        v = struct.unpack("<%df" % (nx * ny), f.read())
    return [v[j * nx:(j + 1) * nx] for j in range(ny)]


def read_log(resdir):
    rows = []
    with open(os.path.join(resdir, "Log.txt")) as f:
        head = f.readline().replace(",", " ").split()
        i_s, i_g = head.index("S_surf(m)"), head.index("S_grnd(m)")
        for line in f:
            c = line.split()
            rows.append((hms(c[0]), float(c[i_s]), float(c[i_g])))
    return rows


def limits_printed(screen):
    """init が表示する安定条件の上限: {(ラベル, 'diffusion'|'slope'): [(上限, dts), ...]}"""
    pat = re.compile(r"^(gwflow_lateral|gwflow_layer2): (slope )?dt limit =\s*(\S+) s \(dts =\s*(\S+) s\)")
    out = {}
    with open(screen) as f:
        for line in f:
            m = pat.match(line.strip())
            if m:
                key = (m.group(1), "slope" if m.group(2) else "diffusion")
                out.setdefault(key, []).append((float(m.group(3)), float(m.group(4))))
    return out


def count_warnings(screen, label):
    """勾配の上限の警告の行数(MPI 版の par_warn は「WARNING (rank N): 」で始まる)"""
    pat = re.compile(r"^WARNING( \(rank \d+\))?: " + label + r": dts exceeds the slope")
    with open(screen) as f:
        return sum(1 for line in f if pat.match(line))


def check_slope(resdir, screen, nx, ny, check):
    print("== gwlateral slope: stability limits printed at start-up on a uniform slope S = %g" % SLOPE)
    lim = limits_printed(screen)
    sum_ldr = 4 - 2 * DIAGRATIO                        # Σ L_k/Δs_k(Δ = 1 m)
    expect = {("gwflow_lateral", "diffusion"): 0.5 * SY / (KSH * SD5 * sum_ldr),
              ("gwflow_layer2", "diffusion"): 0.5 * SY2 / (KSH2 * D2 * sum_ldr),
              ("gwflow_lateral", "slope"): SY / (KSH * SLOPE),
              ("gwflow_layer2", "slope"): SY2 / (KSH2 * SLOPE)}
    for key, v in expect.items():
        got = lim.get(key, [])
        ok = len(got) == 1 and abs(got[0][0] / v - 1) <= RTOL_PRINT and got[0][1] == DTS5
        shown = "%.3e s (dts %g s)" % got[0] if len(got) == 1 else "%d lines" % len(got)
        check(ok, f"{key[0]} {key[1]} limit printed once: {shown}, formula {v:.4e} s "
                  f"(relative tolerance {RTOL_PRINT:g} for the 4 printed digits; dts {DTS5:g} s)")
    n1 = count_warnings(screen, "gwflow_lateral")
    n2 = count_warnings(screen, "gwflow_layer2")
    check(n1 == 1, f"layer 1 (dts {DTS5:g} s > slope limit {expect[('gwflow_lateral', 'slope')]:g} s): "
                   f"the slope warning is printed {n1} time(s) (expected 1)")
    check(n2 == 0, f"layer 2 (dts {DTS5:g} s < slope limit {expect[('gwflow_layer2', 'slope')]:g} s): "
                   f"the slope warning is printed {n2} time(s) (expected 0)")
    # 表示だけ(判定しない): 上限を超えた 1 歩で、最上段の中央のセルは 3 本の下りエッジから
    # 貯留の K S dts / (sy Δ) 倍を出す(エッジごとの抑制はかからない)
    k, t = frames(resdir)[0]
    a = read_bil(resdir, k, nx, ny)
    vmin = min(min(r) for r in a)
    neg = [(j + 1, i + 1) for j in range(ny) for i in range(nx) if a[j][i] < 0.0]
    rows = sorted({j for j, i in neg})
    hg0 = SY * SD5
    ratio = KSH * SLOPE * DTS5 / SY
    print(f"  info (not judged): after one groundwater step (t = {t:g} s) {len(neg)} cells have negative Hg "
          f"(row{'s' if len(rows) > 1 else ''} {', '.join(map(str, rows)) or '-'} counted from the north; minimum {vmin:.4e} m); the top middle cell drains "
          f"{ratio:g} times its storage through three downslope edges: {hg0:g} x (1 - {ratio:g}) = "
          f"{hg0 * (1 - ratio):.4e} m")


def main(case="gauss", resdir=None, screen=None):
    if case not in CASES:
        print("usage: %s gauss|strip|strip_open|line_open|slope [resdir [screen]]" % os.path.basename(sys.argv[0]),
              file=sys.stderr)
        return 2
    resdir = resdir or CASES[case][0]
    nx, ny = CASES[case][1:]
    nfail = 0

    def check(ok, msg):
        nonlocal nfail
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            nfail += 1

    if case == "slope":
        check_slope(resdir, screen or "Screen_slope.log", nx, ny, check)
        print(f"=== gwlateral {case} check {'PASS' if nfail == 0 else f'FAIL ({nfail})'} ===")
        return 1 if nfail else 0

    log = read_log(resdir)
    s0 = log[0][1] + log[0][2]
    err = max(abs(sg - s0) for t, ss, sg in log[1:])
    check(err < ATOL_LOG and max(ss for t, ss, sg in log[1:]) == 0.0,
          f"the initial water infiltrates in the first step and S_grnd stays {s0:.14f} m "
          f"(max abs change {err:.1e} m; no surface water left)")

    fr = frames(resdir)
    if case == "gauss":
        print("== gwlateral gauss: spreading of a Gaussian mound, d<r^2>/dt = 4D (D = %.3f m^2/s)" % D)
        xc, yc = nx * 0.5, ny * 0.5
        ts, r2s = [], []
        for k, t in fr:
            if t < 300 - 1e-6 or t > 1800 + 1e-6:
                continue
            a = read_bil(resdir, k, nx, ny)
            m0 = m2 = 0.0
            for j in range(ny):
                y = j + 0.5 - yc
                for i in range(nx):
                    x = i + 0.5 - xc
                    e = a[j][i] - H0F
                    m0 += e
                    m2 += (x * x + y * y) * e
            ts.append(t)
            r2s.append(m2 / m0)
        n = len(ts)
        tm, rm = sum(ts) / n, sum(r2s) / n
        slope = sum((t - tm) * (r - rm) for t, r in zip(ts, r2s)) / sum((t - tm) ** 2 for t in ts)
        resid = max(abs(r - (rm + slope * (t - tm))) for t, r in zip(ts, r2s))
        check(abs(slope / (4 * D) - 1) <= 0.005,
              f"d<r^2>/dt = {slope:.6f} m^2/s over {ts[0]:g}-{ts[-1]:g} s ({n} frames), "
              f"theory 4D = {4 * D:.6f} (ratio {slope / (4 * D):.5f}, limit 1 +- 0.005)")
        check(resid <= 1e-3 * (r2s[-1] - r2s[0]),
              f"<r^2> grows linearly in time (max deviation from the fitted line {resid:.2e} m^2)")
    else:
        opening = case.endswith("_open")
        print("== gwlateral %s: decay of a cosine mode along a %d x %d strip %s" % (
            case, nx, ny, "with the blocked diagonal shares transferred (f_gw_opening = 1)" if opening
            else "with the wall columns"))
        kk = math.pi / (ny * 1.0)
        fwall = 1.0 if opening else (2 * (1 - DIAGRATIO / 2) + (nx - 2)) / nx
        amps = []
        for k, t in fr:
            a = read_bil(resdir, k, nx, ny)
            s = sum((a[j][i] - H0F) * math.cos(math.pi * (j + 0.5) / ny) for j in range(ny) for i in range(nx))
            amps.append((t, 2.0 * s / (nx * ny)))
        (t1, a1), (t2, a2) = amps[0], amps[-1]
        lam = math.log(a1 / a2) / (t2 - t1)
        lam_int, lam_d = D * kk * kk, D * kk * kk * fwall
        check(abs(lam / lam_d - 1) <= 0.005,
              f"decay rate {lam:.5e} 1/s over {t1:g}-{t2:g} s, discrete prediction "
              f"{'with the transfer (no wall deficit)' if opening else 'with the wall columns'} "
              f"D k^2 x {fwall:.4f} = {lam_d:.5e} (ratio {lam / lam_d:.5f}, limit 1 +- 0.005; "
              f"interior theory D k^2 = {lam_int:.5e}, ratio {lam / lam_int:.4f})")
        rates = [math.log(amps[n][1] / amps[n + 1][1]) / (amps[n + 1][0] - amps[n][0]) for n in range(len(amps) - 1)]
        spread = (max(rates) - min(rates)) / lam
        check(spread <= 0.005, f"the decay is exponential (rate in each interval within {spread:.1e} of the mean)")

    print(f"=== gwlateral {case} check {'PASS' if nfail == 0 else f'FAIL ({nfail})'} ===")
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
