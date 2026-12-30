#!/usr/bin/env python3
"""periodic: 周期境界(北と南の辺の組。f_bc_n = f_bc_s = 4。developer.md §269)の検定

Python 標準ライブラリのみ。使い方:
  python3 Check_periodic.py chan  result_chan_s0                  # 摩擦で減速する一様な流れ(厳密解)
  python3 Check_periodic.py wave  result_wave_s0                  # 継ぎ目に節がある定常波(線形の長波の解)
  python3 Check_periodic.py shift hump                            # 行ずらし: result_hump_s0 と result_hump_s7
  python3 Check_periodic.py total hump|sand                       # 水の量(sand は土砂の量も)の保存
  python3 Check_periodic.py strip result_strip_s0 result_strip_n3 # 一様な海岸: 側方 Neumann の計算との比べ
  python3 Check_periodic.py names                                 # 設定ファイルの種類ごとの、使える・止めるの分類

判定:
  chan   流速が V = V0/(1 + g n² V0 t/h^(4/3)) と相対 1e-6 以内(出力は 32 bit)、水深の変化が 1e-6 m 以内
  wave   η の sin(ky) の成分が a cos(ωt) と 0.01 a 以内、cos(ky) の成分が 1e-3 a 以内、平均の水位の変化が 1e-6 m 以内
  shift  2 つの計算の、すべての分布の出力(32 bit)と保存ファイルの h・z・hs など(64 bit)が、行を回し戻すとビット単位で
         一致する。写しの行(両端の 3 行ずつ)が、反対側の行とビット単位で一致する。継ぎ目を流れが横切っている
  total  計算する行の水深の和の変化が相対 1e-12 以内。sand は土砂の量 (1 − λ) Σ(z − z0) + Σ hs の変化が、床の上下の和の 1e-12 以内
  strip  計算する行がどれもビット単位で同じ。沿岸流が、側方 Neumann の計算のどの行とも最大の流速の 1 % 以内、水位が 1 mm 以内
  names  src/list_sysparam.f90 のすべての fn_* が、下の SUPPORTED か、src/m_boundary.f90 の止める一覧のどちらかにある
"""
import glob
import math
import os
import re
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_periodic.py: checks of the periodic boundary (f_bc_n = f_bc_s = 4; developer.md §269)

Python standard library only. Usage:
  python3 Check_periodic.py chan  result_chan_s0                  # uniform flow slowed by friction (exact solution)
  python3 Check_periodic.py wave  result_wave_s0                  # standing wave with its node on the seam (linear long wave)
  python3 Check_periodic.py shift hump                            # row shift: result_hump_s0 against result_hump_s7
  python3 Check_periodic.py total hump|sand                       # conservation of the water (and, for sand, the sediment)
  python3 Check_periodic.py strip result_strip_s0 result_strip_n3 # uniform coast: comparison with lateral Neumann sides
  python3 Check_periodic.py names                                 # every setting file is either supported or refused
"""

G = 9.8                  # 重力加速度(既定 p%gg)
NW = 3                   # 両端の写しの行の数
SHIFT = 7                # 行ずらしの数(make_periodic.py と同じ)
NX, NU = 32, 16          # 行ずらしの試験の列の数と、独立な行の数(同上)
PORO = 0.4               # fluv_porosity(param_sand.txt)

# 継ぎ目の両側の行で、流速(m/s)と地盤高の変化(m)がこの値より大きいこと(何も起きない計算を合格にしない)
MOVES = {"hump": (0.2, None), "nh": (0.3, None), "rain": (0.1, None), "sand": (0.3, 1.0e-3), "mix": (0.3, 1.0e-3),
         "debris": (0.3, 1.0e-2), "coast": (0.1, 1.0e-3), "sea": (0.1, None)}

# 周期境界と一緒に使える設定ファイル(行ずらしの試験で確かめたもの。developer.md §269)と、設定ファイルでないもの
SUPPORTED = {"fn_geoinfo", "fn_initial", "fn_precip", "fn_tide", "fn_boundary", "fn_record", "fn_geomorph", "fn_wavefield",
             "fn_enc"}
NOT_SETTINGS = {"fn_log", "fn_reservoir"}      # ログの名前と、廃止した設定

failed = []


def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        failed.append(msg)


def bil(path, nx):
    """32 bit の分布を行の表で返す"""
    with open(path, "rb") as f:
        data = f.read()
    v = struct.unpack("<%df" % (len(data) // 4), data)
    return [v[k:k + nx] for k in range(0, len(v), nx)]


def raw(path, nx):
    """32 bit の分布を、行ごとのバイト列で返す"""
    with open(path, "rb") as f:
        data = f.read()
    return [data[k:k + 4 * nx] for k in range(0, len(data), 4 * nx)]


def rec(f):
    n = struct.unpack("<i", f.read(4))[0]
    b = f.read(n)
    f.read(4)
    return b


def rle(f):
    n, nrun = struct.unpack("<2q", rec(f))
    runs = struct.unpack("<%dq" % (2 * nrun), rec(f))
    b = rec(f)
    packed = struct.unpack("<%dd" % (len(b) // 8), b)
    out = [0.0] * n
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        m = runs[2 * r + 1]
        out[i:i + m] = packed[k:k + m]
        i += m
        k += m
    return out


def state(d, nx=NX):
    """保存ファイル state.dat の 6 つの分布(h, z, hrs, hg, sd, hs。64 bit)を行の表で返す"""
    with open(d + "/state.dat", "rb") as f:
        a = [rle(f) for _ in range(6)]
    return {k: [v[j:j + nx] for j in range(0, len(v), nx)] for k, v in zip(("h", "z", "hrs", "hg", "sd", "hs"), a)}


def text(path):
    with open(path) as f:
        return [[float(v) for v in line.split()] for line in f]


def chan(d):
    nx, h0, v0, rn = 6, 2.0, 1.5, 0.03      # param_chan.txt
    print("chan: uniform flow slowed by friction in a periodic channel")
    ev = eh = 0.0
    for k in range(1, 11):
        t = 60.0 * k
        th = v0 / (1.0 + G * rn ** 2 * v0 * t / h0 ** (4.0 / 3.0))
        ev = max([ev] + [abs(v / th - 1.0) for r in bil("%s/v%04d.bil" % (d, k), nx) for v in r])
        eh = max([eh] + [abs(h - h0) for r in bil("%s/H%04d.bil" % (d, k), nx) for h in r])
    check(ev <= 1.0e-6, "velocity against V0/(1 + g n^2 V0 t/h^(4/3)): largest relative error %.1e (<= 1e-6)" % ev)
    check(eh <= 1.0e-6, "water depth stays at %.1f m: largest change %.1e m (<= 1e-6)" % (h0, eh))


def wave_series(d):
    """(時刻, sin(ky) の成分, cos(ky) の成分, 平均)の表。振幅 a で割った値"""
    nx, nu, h0, a = 4, 40, 10.0, 0.01       # make_periodic.py
    out = []
    for k in range(82):
        e = [r[1] - h0 for r in bil("%s/H%04d.bil" % (d, k), nx)[NW:NW + nu]]
        q = [2.0 * math.pi * (j + 0.5) / nu for j in range(nu)]
        out.append((float(k), sum(v * math.sin(p) for v, p in zip(e, q)) * 2 / nu / a, sum(v * math.cos(p) for v, p in zip(e, q)) * 2 / nu / a,
                    sum(e) / nu))
    return out


def wave(d):
    print("wave: standing long wave with its node on the seam")
    om = 2.0 * math.pi / 400.0 * math.sqrt(G * 10.0)
    s = wave_series(d)
    es = max(abs(v[1] - math.cos(om * v[0])) for v in s)
    ec = max(abs(v[2]) for v in s)
    em = max(abs(v[3]) for v in s)
    check(es <= 0.01, "sin(ky) component against a cos(omega t) over 2 periods: largest error %.4f a (<= 0.01)" % es)
    check(ec <= 1.0e-3, "cos(ky) component stays zero: %.1e a (<= 1e-3)" % ec)
    check(em <= 1.0e-6, "mean level: %.1e m (<= 1e-6)" % em)


def copies(rows):
    """写しの行が、反対側の行と同じか"""
    n = len(rows)
    return rows[:NW] == rows[n - 2 * NW:n - NW] and rows[n - NW:] == rows[NW:2 * NW]


def shift(case):
    a, b = "result_%s_s0" % case, "result_%s_s%d" % (case, SHIFT)
    print("shift %s: the same input rotated by %d rows" % (case, SHIFT))
    names = sorted(os.path.basename(p) for p in glob.glob(a + "/*.bil"))
    other = sorted(os.path.basename(p) for p in glob.glob(b + "/*.bil"))
    check(len(names) > 0 and names == other, "both runs wrote the same %d maps" % len(names))
    bad, badc = [], []
    for n in names:
        p, q = raw(a + "/" + n, NX), raw(b + "/" + n, NX)
        if any(p[NW + j] != q[NW + (j + SHIFT) % NU] for j in range(NU)):
            bad.append(n)
        if not (copies(p) and copies(q)):
            badc.append(n)
    check(not bad, "maps (32 bit) are identical after rotating back: %d differ %s" % (len(bad), " ".join(bad[:4])))
    check(not badc, "the copied rows equal the opposite rows: %d maps differ %s" % (len(badc), " ".join(badc[:4])))
    p, q = state("save_%s_s0" % case), state("save_%s_s%d" % (case, SHIFT))
    nb = sum(p[k][NW + j] != q[k][NW + (j + SHIFT) % NU] for k in p for j in range(NU))
    nc = sum(not copies(m[k]) for m in (p, q) for k in m)
    check(nb == 0 and nc == 0, "saved state (64 bit) is identical after rotating back: %d rows differ, %d copies differ" % (nb, nc))
    # 継ぎ目の両側の行(独立な行の最後と最初)で、流れと地盤が動いていること
    vmin, zmin = MOVES[case]
    seam = (NW + NU - 1, NW)
    vm = max(abs(v) for f in glob.glob(a + "/v0*.bil") for j in seam for v in bil(f, NX)[j])
    check(vm >= vmin, "water moves along the periodic direction next to the seam: %.2f m/s (>= %.1f)" % (vm, vmin))
    if zmin:
        z = sorted(glob.glob(a + "/Z0*.bil"))
        z0, z1 = bil(z[0], NX), bil(z[-1], NX)
        dz = max(abs(z1[j][i] - z0[j][i]) for j in seam for i in range(NX))
        check(dz >= zmin, "the bed changes next to the seam: %.4f m (>= %g)" % (dz, zmin))


def total(case):
    print("total %s: closed basin (walls on the west and east sides)" % case)
    s = state("save_%s_s0" % case)
    h0 = text("data_%s_s0/h.txt" % case)
    rows = range(NW, NW + NU)
    v0, v1 = math.fsum(v for j in rows for v in h0[j]), math.fsum(v for j in rows for v in s["h"][j])
    # 浮遊砂を運ぶ計算では、保存した h に浮遊砂の体積は入らない
    check(abs(v1 / v0 - 1.0) <= 1.0e-12, "water: relative change of the total depth %.1e (<= 1e-12)" % abs(v1 / v0 - 1.0))
    if case != "sand":
        return
    z0 = text("data_%s_s0/z.txt" % case)
    d = [s["z"][j][i] - z0[j][i] for j in rows for i in range(NX)]
    hs = math.fsum(v for j in rows for v in s["hs"][j])
    r = abs((1.0 - PORO) * math.fsum(d) + hs) / ((1.0 - PORO) * math.fsum(abs(v) for v in d))
    check(r <= 1.0e-12, "sediment: change of (1 - porosity) sum(z - z0) + sum(hs) over the moved volume %.1e (<= 1e-12)" % r)


def last(d, name, nx):
    """最後の時刻の出力(行の表)"""
    k = max(int(os.path.basename(p)[1:5]) for p in glob.glob(d + "/v0*.bil"))
    return bil("%s/%s%04d.bil" % (d, name, k), nx)


def strip(d, dn):
    nx, nu = 40, 8
    print("strip: longshore current on a uniform coast")
    names = sorted(glob.glob(d + "/*.bil"))
    bad = [os.path.basename(p) for p in names if len(set(raw(p, nx)[NW:NW + nu])) != 1]
    check(names != [] and not bad, "all computed rows are identical in %d maps: %d differ" % (len(names), len(bad)))
    v, e, h = (last(d, n, nx)[NW] for n in ("v", "E", "H"))
    vn, en = (last(dn, n, nx)[NW:NW + nu] for n in ("v", "E"))
    vmax = max(abs(x) for x in v)
    dv = max(abs(x - y) for r in vn for x, y in zip(v, r)) / vmax
    de = max(abs(x - y) for r in en for x, y, c in zip(e, r, h) if c > 0.0)
    check(vmax >= 0.3, "a longshore current develops: %.3f m/s (>= 0.3)" % vmax)
    check(dv <= 0.01, "current against the run with lateral Neumann sides: largest difference %.2f %% of the peak (<= 1 %%)" % (100 * dv))
    check(de <= 1.0e-3, "level against the run with lateral Neumann sides: largest difference %.1e m (<= 1e-3)" % de)


def names():
    print("names: setting files allowed with the periodic boundary")
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src")
    with open(os.path.join(src, "list_sysparam.f90"), encoding="utf-8") as f:
        every = set(re.findall(r"^\s*character\(len=maxpathlen\) :: (fn_\w+)", f.read(), re.M))
    with open(os.path.join(src, "m_boundary.f90"), encoding="utf-8") as f:
        refused = set(re.findall(r'call add_name\(p%fn_\w+, "(fn_\w+)"\)', f.read())) | {"fn_nest"}
    lost = sorted(every - SUPPORTED - NOT_SETTINGS - refused)
    both_ = sorted((SUPPORTED | NOT_SETTINGS) & refused)
    check(len(every) >= 30 and len(refused) >= 20, "%d setting names, %d refused" % (len(every), len(refused)))
    check(not lost, "every setting file is either tested here or refused: %s" % (" ".join(lost) or "none left"))
    check(not both_, "no setting file is in both lists: %s" % (" ".join(both_) or "none"))


def main():
    a = sys.argv[1:]
    table = {"chan": (chan, 1), "wave": (wave, 1), "shift": (shift, 1), "total": (total, 1), "strip": (strip, 2), "names": (names, 0)}
    if not a or a[0] not in table or len(a) != table[a[0]][1] + 1:
        print(USAGE, end="")
        return 2
    table[a[0]][0](*a[1:])
    if failed:
        print("%d check(s) FAILED" % len(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
