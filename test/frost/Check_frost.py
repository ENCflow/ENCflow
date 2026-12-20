#!/usr/bin/env python3
# frost(凍土による浸透抑制 f_gwfrost)の解析検定(developer.md §16.4)
#   使い方: Check_frost.py [resdir]   (既定 result)
#           Check_frost.py restart <result> <result_rt2>   (再開の往復。判定の 7。developer.md §192.4)
#   読むもの: resdir/Log.txt、resdir/Ff000k.txt(低減係数)、resdir/Hg0002.txt(3600 s の地下貯留)
#
#   restart: 構成 R1(0 → 1800 s で保存)から再開した構成 R2(1800 → 3600 s)の出力の分布
#   (Ff・Hg・H・Sd)が、通しの計算の同じ時刻の分布とバイト一致し(再開の最初の出力
#   Ff0000 = 1800 s を含む。9999 はそのラン内の統計で再開の前を含まないので比べない)、Log の行が同じ時刻で一致する
#   (再開の時刻の行は保存量の列、その後の行は全ての列)ことを確かめる。
#
#   平坦な閉領域に h0 = 0.05 m を置き、一定浸透能 K = 1e-5 m/s(Green-Ampt の ψ = 0)に低減係数
#   Ff = 1 − FI/fro_fifull を掛ける。気温 −8.64 ℃一定でステップごとに ΔFI = 8.64·dt/86400
#   = 5e-5 ℃·day 積まれ、fro_fifull = 0.36 = N·ΔFI(N = 7200 = 3600 s / dt)なので、ステップ n の
#   低減係数は Ff_n = 1 − n/N。浸透は地表水が尽きない(合計 0.018 m < h0)ので
#     S_grnd(t_n) = K·dt·Σ_{k=1..n} (1 − k/N) = K·dt·(n − n(n+1)/(2N))、S_surf = h0 − S_grnd、
#     S_total = h0(一定)
#   を Log の全有効桁で比べる(相対 1e-9)。Ff の分布(0・1800・3600 s で 1・0.5・0)と 3600 s の
#   地下貯留の分布(一様に S_grnd(3600))は分布出力の表示(f12.4)の丸めの範囲で比べる。
#   構成は param.txt と対で保守する。
import os
import sys

H0, K, DT = 0.05, 1.0e-5, 0.5
N = 7200                        # fro_fifull / ΔFI = 0.36 / 5e-5
T_END = 3600.0
RTOL = 1e-9
ATOL_LOG = 1e-13
ATOL_MAP = 5e-5 + 1e-9          # f12.4 の表示の丸め(半量子 5e-5)+ 計算値の誤差の余裕


def hms(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def sgrnd(t):
    n = int(round(t / DT))
    return K * DT * (n - n * (n + 1) / (2.0 * N))


def read_map(path):
    with open(path) as f:
        return [float(v) for line in f for v in line.split()]


def frames(resdir):
    """FILENUMBER.csv の (番号, 時刻 s) の並び。"""
    out = []
    with open(os.path.join(resdir, "FILENUMBER.csv")) as f:
        for line in f:
            if line.startswith("#"):
                continue
            c = [v.strip() for v in line.split(",")]
            out.append((int(c[0]), float(c[2])))
    return out


def log_table(resdir):
    """Log.txt の 時刻 s → 列の文字列の並び。"""
    with open(os.path.join(resdir, "Log.txt")) as f:
        f.readline()
        return {hms(line.split()[0]): line.split() for line in f if line.strip()}


def main_restart(res0, res2):
    nfail = 0

    def check(ok, msg):
        nonlocal nfail
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            nfail += 1

    print("== frost restart: straight run (0-3600 s) vs R1 (0-1800 s, save) -> R2 (restore, 1800-3600 s)")
    f0 = {t: k for k, t in frames(res0) if k < 9000}
    nsame, bad = 0, []
    for k2, t in frames(res2):
        if k2 == 9999:                      # そのラン内の統計は再開の前を含まないので比べない
            continue
        if k2 < 9000 and t not in f0:
            bad.append(f"frame {k2} (t = {t:g} s, not in {res0})")
            continue
        k0 = 9998 if k2 == 9998 else f0[t]
        for v in ("Ff", "Hg", "H", "Sd"):
            p = os.path.join(res0, f"{v}{k0:04d}.txt")
            q = os.path.join(res2, f"{v}{k2:04d}.txt")
            if os.path.exists(p) and os.path.exists(q) and open(p, "rb").read() == open(q, "rb").read():
                nsame += 1
            else:
                bad.append(os.path.basename(q))
    ff0 = read_map(os.path.join(res2, "Ff0000.txt"))
    check(not bad and nsame > 0,
          f"{nsame} output maps at common times identical (Ff, Hg, H, Sd; the first Ff of R2 at 1800 s is "
          f"{min(ff0):.4f}-{max(ff0):.4f})" + (": differ " + ", ".join(bad) if bad else ""))
    l0, l2 = log_table(res0), log_table(res2)
    common = sorted(t for t in l2 if t in l0)
    bad_s = [t for t in common if l0[t][2:5] != l2[t][2:5]]
    bad_o = [t for t in common[1:] if l0[t] != l2[t]]
    check(not bad_s and not bad_o and len(common) > 2,
          f"Log rows at common times agree ({len(common)} rows; storage columns in all, all columns from the "
          f"second row)" + (": differ at t = " + ", ".join(f"{t:g}" for t in bad_s + bad_o) if bad_s or bad_o else ""))
    print(f"=== frost restart check {'PASS' if nfail == 0 else f'FAIL ({nfail})'} ===")
    return 1 if nfail else 0


def main(resdir="result"):
    nfail = 0

    def check(ok, msg):
        nonlocal nfail
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            nfail += 1

    print("== frost: infiltration reduced linearly to zero by the freezing index")
    rows = []
    with open(os.path.join(resdir, "Log.txt")) as f:
        head = f.readline().replace(",", " ").split()
        i_surf, i_grnd, i_tot = head.index("S_surf(m)"), head.index("S_grnd(m)"), head.index("S_total(m)")
        for line in f:
            c = line.split()      # 見出しと同じ並び(time, progress, S_surf, S_grnd, S_total, ...)
            rows.append((hms(c[0]), float(c[i_surf]), float(c[i_grnd]), float(c[i_tot])))
    check(abs(rows[-1][0] - T_END) < 1e-6, f"Log reaches t = {T_END:g} s ({len(rows)} rows)")
    err = max(abs(sg - sgrnd(t)) / max(sgrnd(t), 1e-30) for t, _ss, sg, _st in rows if t > 0)
    check(err < RTOL and rows[0][2] == 0.0,
          f"S_grnd = K dt (n - n(n+1)/2N) at every row (max rel err {err:.1e}; "
          f"S_grnd(end) = {rows[-1][2]:.14f} m, analytical {sgrnd(T_END):.14f} m)")
    err_s = max(abs(ss - (H0 - sgrnd(t))) for t, ss, _sg, _st in rows)
    err_t = max(abs(st - H0) for _t, _ss, _sg, st in rows)
    check(err_s < ATOL_LOG and err_t < ATOL_LOG,
          f"S_surf = h0 - S_grnd and S_total = h0 (max abs err {err_s:.1e} / {err_t:.1e} m)")

    for k, t in ((0, 0.0), (1, 1800.0), (2, 3600.0)):
        ff = read_map(os.path.join(resdir, f"Ff{k:04d}.txt"))
        want = 1.0 - (t / DT) / N
        check(len(ff) == 441 and max(abs(v - want) for v in ff) <= ATOL_MAP,
              f"Ff({t:g} s) = 1 - FI/fro_fifull = {want:.4f} in every cell ({min(ff):.4f}-{max(ff):.4f})")
    hg = read_map(os.path.join(resdir, "Hg0002.txt"))
    check(len(hg) == 441 and max(abs(v - sgrnd(T_END)) for v in hg) <= ATOL_MAP,
          f"Hg(3600 s) = S_grnd(3600 s) = {sgrnd(T_END):.4f} m in every cell ({min(hg):.4f}-{max(hg):.4f})")

    print(f"=== frost check {'PASS' if nfail == 0 else f'FAIL ({nfail})'} ===")
    return 1 if nfail else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "restart":
        if len(sys.argv) != 4:
            print("usage: Check_frost.py restart <result> <result_rt2>")
            sys.exit(2)
        sys.exit(main_restart(sys.argv[2], sys.argv[3]))
    sys.exit(main(*sys.argv[1:2]))
