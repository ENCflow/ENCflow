#!/usr/bin/env python3
"""woodjam_flume: 流木の集積による堰上げの水路実験(ETH Zurich、Schalko 2018)の入力と設定を作る

  python3 make_init.py            すべての組の計算の入力と設定を runs/<組>/<計算>/ に書く
  python3 make_init.py <組> ...   指定した組だけ書く(例: fit)

組(集積の係数の決め方。C_D = dw_jamcd、φ = dw_jamphi。直径 dw_dlog はどの組も実験の値)
  def    C_D = 1.0、φ = 0.3(どちらも ENCflow の既定)               全 548 回
  phi    C_D = 1.0、φ = 1/a(実験の集積の詰まり方。a = 見かけの体積 ÷ 実材積)   全 548 回
  cd     C_D = 1.7、φ = 0.3                                          全 548 回
  fit    C_D = 1.7、φ = 1/a                                          全 548 回
  fine   C_D = 1.7 × (1 + 35 FM)、φ = 1/a(FM = 枝葉の体積 ÷ 丸太の実材積)  枝葉入りの 214 回
  grid   fit の係数で、格子の幅と、流木を置くセルを変える             系列 A08・A11
  nat    既定の係数で、流木の量だけを 1 つの広いセルに与える             流れてきて溜まった集積の 41 点(data_eth/natural.csv)

計算の作り方(README の「計算の設定」)
  1 行 = 1 回の実験の細い水路(幅 1 セル)を、計算しない行(マスク 0)で隔てて並べる。係数と直径は計算全体で 1 つの値なので、
  同じ値の実験を 1 つの計算にまとめる(1 計算は MAXROWS 行まで)。計算の名前は、最初の系列の番号。
  集積は、捕捉セル(fn_dwtrap = 1)に立木ストック(fn_dwstock)を置いて作る。立木は最初の数秒で流木になり、その場で捕捉される。
"""
import csv
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_eth", "tests.csv")
NATURAL = os.path.join(HERE, "data_eth", "natural.csv")
G = 9.8                           # 計算本体と同じ重力加速度 (m/s2)

# ---- 計算の設定(水路ごと)。格子の幅 (m)、集積の上流・下流の長さ (m)、箱形の集積の高さ (m)、時間刻み (s)、計算時間 (s)、出力間隔 (s)
FLUME = {"small": {"dx": 0.01, "up": 0.3, "down": 0.3, "ha": 0.42, "dt": 0.002, "tt": 20.0, "dt_file": 2.0},
         "large": {"dx": 0.05, "up": 1.5, "down": 1.5, "ha": 1.10, "dt": 0.006, "tt": 36.0, "dt_file": 3.6}}
N_BED = 0.010                     # 水路の粗度係数(仮定。勾配は、集積がないときの水深が実験の h0 になるように決める)
CD0, CD1, PHI0, K_FM = 1.0, 1.7, 0.3, 35.0
LONGER = {"fine": 2.0}            # 計算時間の倍率。抵抗の大きい組は、集積の上流に水が溜まるのに時間がかかる
MAXROWS = 30                      # 1 つの計算に並べる実験の数の上限(流入区間は 1 計算に 50 までの制限がある)
SETS = {"def": "既定の係数(C_D = 1.0、φ = 0.3)", "phi": "C_D = 1.0、φ = 1/a", "cd": "C_D = 1.7、φ = 0.3",
        "fit": "C_D = 1.7、φ = 1/a", "fine": "C_D = 1.7 (1 + 35 FM)、φ = 1/a", "grid": "格子の幅と流木を置くセルを変える",
        "nat": "流れてきて溜まった集積(既定の係数)"}
# grid の計算: 名前 → (格子の幅 (m)、流木を置くセル、与える流木)。
#   セル: "inner" = 集積の範囲より 1 つ少ないセル(本番と同じ。README の「集積の置き方」)、"full" = 集積の範囲のセルの全部
#   流木: "box" = 箱の全部、"wet" = 水面より下の分だけ(漸変流の式の水面。mean_depth)
GRID = {"dx005": (0.005, "inner", "box"), "dx020": (0.02, "inner", "box"), "dx050": (0.05, "inner", "box"),
        "full": (0.01, "full", "box"), "dx100": (0.1, "full", "box"), "dx200": (0.2, "full", "box"),
        "dx100w": (0.1, "full", "wet"), "dx200w": (0.2, "full", "wet")}
GRID_SERIES = ("A08", "A11")      # 詰まった集積(a = 2.50)と緩い集積(a = 4.27)
NAT_DX = {"small": 0.25, "large": 1.25}   # nat のセルの幅 (m)。集積の長さより広く、水深いっぱいにならない(どちらも実物で 7.5 m)
TEMPLATE = ("fit", "A08")         # param.txt(注釈付きの雛形)が指す計算


def read_tests():
    """data_eth/tests.csv を、行ごとの辞書の並びで返す。FM の空欄は 0、hj の空欄は None"""
    with open(DATA, encoding="utf-8") as f:
        rows = list(csv.DictReader(ln for ln in f if not ln.startswith("#")))
    out = []
    for r in rows:
        t = {"test": r["test"], "series": r["test"].split(".")[0], "flume": r["flume"], "size": r["flume"].split("-")[0]}
        t.update({k: float(r[c]) for k, c in (("B", "B_m"), ("Q", "Q_m3s"), ("F0", "F0"), ("a", "a"), ("LA", "LA_m"), ("d", "d_m"),
                                              ("h0", "h0_m"), ("dh", "dh_m"))})
        t["FM"] = float(r["FM"]) if r["FM"] else 0.0
        t["hj"] = float(r["hj_m"]) if r["hj_m"] else None
        t["q"] = t["Q"] / t["B"]
        out.append(t)
    return out


def read_natural():
    """data_eth/natural.csv(流れてきて溜まった集積)を、read_tests と同じ形で返す。vol = 溜まった流木の実材積(単位幅あたり。m2)。
    集積の長さと詰まり方は測られていない(LA = 0。a は論文の式 (5.19) a = 5 − 1.35 F0 の見積もり)"""
    with open(NATURAL, encoding="utf-8") as f:
        rows = list(csv.DictReader(ln for ln in f if not ln.startswith("#")))
    out = []
    for r in rows:
        t = {"test": r["test"], "series": r["test"].split(".")[0], "flume": r["flume"], "size": r["flume"], "hj": None, "LA": 0.0}
        t.update({k: float(r[c]) for k, c in (("B", "B_m"), ("Q", "Q_m3s"), ("d", "d_m"), ("h0", "h0_m"))})
        t["FM"] = float(r["FM"]) if r["FM"] else 0.0
        t["q"] = t["Q"] / t["B"]
        t["F0"] = t["q"] / (t["h0"] * math.sqrt(G * t["h0"]))
        t["a"] = 5.0 - 1.35 * t["F0"]
        t["vol"], t["dh"] = float(r["Vs_m3"]) / t["B"], float(r["dh_h0"]) * t["h0"]
        out.append(t)
    return out


def coefficients(name, t):
    """組の係数 (C_D, φ)"""
    if name in ("def", "nat"):
        return CD0, PHI0
    if name == "phi":
        return CD0, 1.0 / t["a"]
    if name == "cd":
        return CD1, PHI0
    if name == "fine":
        return CD1 * (1.0 + K_FM * t["FM"]), 1.0 / t["a"]
    return CD1, 1.0 / t["a"]


def kappa_phi(d, phi):
    """水深いっぱいの集積の κ0 φ を C_D で割った値 (1/m)。κ0 = 2 C_D/(π d (1 − φ)³)"""
    return 2.0 * phi / (math.pi * d * (1.0 - phi) ** 3)


def exit_depth(t):
    """集積の下流端の水深。下流の水深 h0 と限界水深の大きい方"""
    return max(t["h0"], (t["q"] ** 2 / G) ** (1.0 / 3.0))


def law_depth(t, cd, phi):
    """集積の上流の水深。1 次元の定常流の運動量の式を、水深いっぱいの集積の長さ LA について積分した式(底の摩擦は省く)
    g (h1³ − h2³)/3 − q² ln(h1/h2) = κ0 φ q² LA を、h1 について二分法で解く"""
    q2, h2 = t["q"] ** 2, exit_depth(t)
    loss, lo, hi = cd * kappa_phi(t["d"], phi) * q2 * t["LA"], h2, 20.0
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if G * (m ** 3 - h2 ** 3) / 3.0 - q2 * math.log(m / h2) > loss:
            hi = m
        else:
            lo = m
    return 0.5 * (lo + hi)


def mean_depth(t, cd, phi):
    """同じ式の、集積の中の水深の平均(流れの方向の平均)"""
    q2, h2, h1 = t["q"] ** 2, exit_depth(t), law_depth(t, cd, phi)
    return (G * (h1 ** 4 - h2 ** 4) / 4.0 - q2 * (h1 - h2)) / (G * (h1 ** 3 - h2 ** 3) / 3.0 - q2 * math.log(h1 / h2))


def plan(tests, names):
    """計算の並び。{(組, 計算の名前): {"tests": 実験の並び, "cd": C_D, "phi": φ, "d": 直径, "size": 水路, "grid": grid・nat の設定か None}}"""
    runs = {}
    for name in names:
        if name == "grid":
            for s in GRID_SERIES:
                ts = [t for t in tests if t["series"] == s]
                cd, phi = coefficients("fit", ts[0])
                for g, v in GRID.items():
                    runs[(name, f"{s}_{g}")] = {"tests": ts, "cd": cd, "phi": phi, "d": ts[0]["d"], "size": ts[0]["size"], "grid": v}
            continue
        groups, last = {}, {}
        for t in read_natural() if name == "nat" else tests:
            if name == "fine" and not t["FM"]:
                continue
            cd, phi = coefficients(name, t)
            key = (t["size"], round(cd, 6), round(phi, 6), t["d"], t["FM"] > 0.0 and name != "nat")
            g = last.get(key)
            if g is None or (len(groups[g]["tests"]) >= MAXROWS and groups[g]["tests"][-1]["series"] != t["series"]):
                g = last[key] = (name, t["series"])
                groups[g] = {"tests": [], "cd": cd, "phi": phi, "d": t["d"], "size": t["size"],
                             "grid": (NAT_DX[t["size"]], "full", "volume") if name == "nat" else None}
            groups[g]["tests"].append(t)
        runs.update(groups)
    return runs


def layout(run):
    """計算の格子。行ごとの辞書(j = 行の番号(1 から)、jam = 集積のセルの範囲(1 から)、w = 流木 (m3/m2)、slope = 勾配)を返す"""
    f = FLUME[run["size"]]
    dx, cells, wood = run["grid"] or (f["dx"], "inner", "box")
    nup, ndown = max(2, round(f["up"] / dx)), max(2, round(f["down"] / dx))
    njam = [max(1, round(t["LA"] / dx)) for t in run["tests"]]
    nx, ny = nup + max(njam) + ndown, 2 * len(njam) + 1
    rows = []
    for k, (t, n) in enumerate(zip(run["tests"], njam)):
        m = n - 1 if cells == "inner" and n > 1 else n       # 流木を置くセルの数。材積は変えない
        if wood == "volume":                                 # 流木の実材積(単位幅あたり)
            vol = t["vol"]
        else:
            vol = (f["ha"] if wood == "box" else mean_depth(t, run["cd"], run["phi"])) / t["a"] * t["LA"]
        rows.append({"test": t, "j": 2 * k + 2, "jam": (nup + 1, nup + m), "w": vol / (m * dx),
                     "slope": (N_BED * t["q"]) ** 2 / t["h0"] ** (10.0 / 3.0)})
    return dx, nx, ny, nup, rows


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(" ".join(r) for r in rows) + "\n")


def write_input(ddir, run):
    """格子・地盤高・初期水深・流木・境界を書く。行の並びは rows.csv"""
    os.makedirs(ddir, exist_ok=True)
    dx, nx, ny, nup, rows = layout(run)

    def path(f):
        return os.path.join(ddir, f)

    z, mask, h0, stock, trap = ([["0"] * nx for _ in range(ny)] for _ in range(5))
    for r in rows:
        j = r["j"] - 1
        z[j] = [f"{r['slope'] * (nx - i - 0.5) * dx:.7f}" for i in range(nx)]
        mask[j] = ["1"] * nx
        h0[j] = [f"{r['test']['h0']:.6f}"] * nx
        for i in range(r["jam"][0] - 1, r["jam"][1]):
            stock[j][i], trap[j][i] = f"{r['w']:.6f}", "1"
    for f, a in (("z.txt", z), ("mask.txt", mask), ("h0.txt", h0), ("stock.txt", stock), ("trap.txt", trap)):
        write_rows(path(f), a)
    with open(path("geoinfo.txt"), "w", encoding="utf-8") as f:
        f.write(f"! make_init.py が書いた格子(実験 {len(rows)} 回を 1 行おきに並べる)\n&list_geoinfo\n  nx = {nx}\n  ny = {ny}\n"
                f"  dx = {dx:g}\n  dy = {dx:g}\n  f_ztype = 1\n  fn_z = 'z.txt'\n  f_masktype = 1\n  fn_mask = 'mask.txt'\n"
                f"  f_rntype = 0\n  rn0 = {N_BED:g}\n/\n")
    with open(path("boundary.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた境界(実験ごとに、上流端の流量 = 単位幅流量 × 格子の幅、下流端の水位 = 底 + h0)\n&list_bound_inflow\n")
        for n, r in enumerate(rows, 1):
            q = r["test"]["q"] * dx
            f.write(f"  inflow_cell(:,1,{n}) = 1, {r['j']}\n  inflow_val(:,1,{n}) = 0, {q:.8f}\n  inflow_val(:,2,{n}) = 9999, {q:.8f}\n")
        f.write("/\n\n&list_bound_stage\n")
        for n, r in enumerate(rows, 1):
            f.write(f"  stage_cell(:,1,{n}) = {nx}, {r['j']}\n  stage_eta({n}) = {float(z[r['j'] - 1][-1]) + r['test']['h0']:.7f}\n")
        f.write("/\n")
    with open(path("rows.csv"), "w", encoding="utf-8") as f:
        f.write("test,j,i1,i2,nup,dx\n")
        for r in rows:
            f.write(f"{r['test']['test']},{r['j']},{r['jam'][0]},{r['jam'][1]},{nup},{dx:g}\n")
    return dx, nx, ny


def write_param(ddir, name, run, dx):
    """param.txt(注釈付きの雛形)の行を差し替えて、runs/<組>/<計算>/param.txt を書く"""
    rel = os.path.relpath(ddir, HERE).replace(os.sep, "/")
    f = FLUME[run["size"]]
    dt = f["dt"] * min(dx / f["dx"], 5.0)
    tt, dt_file = (v * LONGER.get(name, 1.0) for v in (f["tt"], f["dt_file"]))
    rep = {"dt": f"{dt:g}", "tt": f"{tt:g}", "dt_disp": f"{0.5 * tt:g}", "dt_file": f"{dt_file:g}",
           "fn_geoinfo": f"'{rel}/geoinfo.txt'", "fn_boundary": f"'{rel}/boundary.txt'", "dir_data": f"'{rel}'",
           "dir_result": f"'{rel}/result'", "dw_dlog": f"{run['d']:.6g}", "dw_jamcd": f"{run['cd']:.6g}", "dw_jamphi": f"{run['phi']:.6g}"}
    out = [f"! このファイルは make_init.py が ../../../param.txt から生成する(組 {name}: {SETS[name]})"]
    done = set()
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        line = line.split("!", 1)[0].rstrip()                       # 注釈は雛形だけに置く
        m = re.match(r"\s*([a-z_0-9]+)\s*=", line)
        if m and m.group(1) in rep:
            done.add(m.group(1))
            line = f"  {m.group(1)} = {rep[m.group(1)]}"
        if line:
            out.append(line)
    if set(rep) - done:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(set(rep) - done)}")
    with open(os.path.join(ddir, "param.txt"), "w", encoding="utf-8") as g:
        g.write("\n".join(out) + "\n")


def main():
    names = sys.argv[1:] or list(SETS)
    unknown = [n for n in names if n not in SETS]
    if unknown:
        sys.exit(f"make_init.py: unknown set {unknown[0]}")
    runs = plan(read_tests(), names)
    count = {}
    for (name, first), run in runs.items():
        ddir = os.path.join(HERE, "runs", name, first)
        dx, _, _ = write_input(ddir, run)
        write_param(ddir, name, run, dx)
        c = count.setdefault(name, [0, 0])
        c[0], c[1] = c[0] + 1, c[1] + len(run["tests"])
    for name, (n, m) in count.items():
        print(f"runs/{name}: {n} runs, {m} tests")


if __name__ == "__main__":
    main()
