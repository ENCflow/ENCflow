#!/usr/bin/env python3
"""比べる相手 fv_ref.csv(細かい格子の浅水流の解)を作り直す(ふだんは要らない。Run.sh は呼ばない)。

  python3 make_ref.py [スレッド数]     fv2d.f90 を gfortran でコンパイルし、ref_work/ で計算して fv_ref.csv を書く。
                                       4 スレッドで約 30 分

形は gate の水路と同じ(幅 5b、口の手前 5b、口の先 3b)。床は水平で摩擦がないので、流量係数は、口の幅 b の実寸に
よらず、壁の厚さ ÷ b と、b を何セルで解くかだけで決まる。初めに、厳密解のある 1 次元のダム破壊(Stoker 1957。
濡れた床)で、fv2d の誤差を確かめる。
"""
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "ref_work")
G = 9.8
QC = math.sqrt(8.0 / 27.0 * G)
B, E0, C0 = 1.0, 0.4, 0.85          # 口の幅 (m)、流量を決める全水頭 (m) と流量係数
THICK = (0.125, 0.25, 0.5, 1.0, 5.0)     # 壁の厚さ ÷ b
NB = (8, 16, 32)                    # b を割るセルの数
TEND = 90.0                         # 計算時間 (s)
TOL_DB = 0.01                       # ダム破壊の水深の、平均の誤差 ÷ 上流の水深


def run(d, threads, **kw):
    """fv2d を d で回し、標準出力の 2 つの水深(tend/2 と tend)を返す。"""
    with open(d + "/fv.nml", "w") as f:
        f.write("&fv\n" + "".join("  %s = %s\n" % (k, "'%s'" % v if isinstance(v, str) else repr(v)) for k, v in kw.items()) + "/\n")
    env = dict(os.environ, OMP_NUM_THREADS=str(threads))
    out = subprocess.run([WORK + "/fv2d", "fv.nml"], cwd=d, env=env, capture_output=True, text=True, check=True).stdout
    return [float(v) for v in out.split()]


def write_mask(d, rows):
    with open(d + "/mask.txt", "w") as f:
        for r in rows:
            f.write(" ".join("1" if v else "0" for v in r) + "\n")


def stoker(x, t, h1, h0):
    """濡れた床のダム破壊の水深(ダムは x = 0。上流 h1、下流 h0)。"""
    c1, c0 = math.sqrt(G * h1), math.sqrt(G * h0)

    def residual(hm):                # 膨張波の後ろの流速 − 段波の後ろの流速
        return 2 * (c1 - math.sqrt(G * hm)) - (hm - h0) * math.sqrt(G * (hm + h0) / (2 * hm * h0))
    lo, hi = h0, h1
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if residual(mid) > 0 else (lo, mid)
    hm = (lo + hi) / 2
    um = 2 * (c1 - math.sqrt(G * hm))
    s = um * hm / (hm - h0)
    if x <= -c1 * t:
        return h1
    if x <= (um - math.sqrt(G * hm)) * t:
        return (2 * c1 - x / t) ** 2 / (9 * G)
    return hm if x <= s * t else h0


def dambreak(threads):
    d = WORK + "/dambreak"
    os.makedirs(d, exist_ok=True)
    nx, dx, t, h1, h0 = 400, 0.05, 2.0, 1.0, 0.2
    write_mask(d, [[True] * nx for _ in range(2)])
    run(d, threads, nx=nx, ny=2, dx=dx, tend=t, hl0=h1, hr0=h0, xsplit=nx * dx / 2, fn_out="line.txt")
    err = 0.0
    for line in open(d + "/line.txt"):
        x, h, _ = (float(v) for v in line.split())
        err += abs(h - stoker(x - nx * dx / 2, t, h1, h0)) / nx
    print("dam break on a wet bed: mean error of the depth %.5f of the upstream depth (<= %g)" % (err / h1, TOL_DB))
    return err / h1 <= TOL_DB


def gate(threads, nb, thick):
    """流量係数(tend/2 と tend の水深から)。"""
    d = WORK + "/gate_%g_%d" % (thick, nb)
    os.makedirs(d, exist_ok=True)
    dx, nu, nt, nd, ny = B / nb, 5 * nb, round(thick * nb), 3 * nb, 5 * nb
    write_mask(d, [[not (nu <= i < nu + nt) or 2 * nb <= j < 3 * nb for i in range(nu + nt + nd)] for j in range(ny)])
    q = C0 * QC * B * E0 ** 1.5
    hs = run(d, threads, nx=nu + nt + nd, ny=ny, dx=dx, q=q, tend=TEND, hl0=E0, hr0=0.0, xsplit=nu * dx, xm1=B, xm2=2 * B)
    return [q / (QC * B * (h + (q / (5 * B * h)) ** 2 / (2 * G)) ** 1.5) for h in hs]


def main():
    threads = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    os.makedirs(WORK, exist_ok=True)
    subprocess.run(["gfortran", "-O3", "-fopenmp", "-o", WORK + "/fv2d", HERE + "/fv2d.f90"], cwd=WORK, check=True)
    if not dambreak(threads):
        return 1
    rows = []
    for nb in NB:
        for a in THICK:
            t0 = time.time()
            c = gate(threads, nb, a)
            rows.append((a, nb, c[1]))
            print("wall thickness %5.3f b, %2d cells across the opening: C = %.4f (%.4f at half the time; %.0f s)"
                  % (a, nb, c[1], c[0], time.time() - t0), flush=True)
    with open(HERE + "/fv_ref.csv", "w") as f:
        f.write("# discharge coefficient of an opening of width b in a wall across a channel of width 5 b (shallow water,\n"
                "# flat frictionless bed, free outflow); second-order finite-volume solution (fv2d.f90, make_ref.py)\n"
                "wall_thickness_over_b,cells_across_opening,discharge_coefficient\n")
        for a, nb, c in sorted(rows):
            f.write("%g,%d,%.4f\n" % (a, nb, c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
