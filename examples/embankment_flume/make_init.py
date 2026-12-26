#!/usr/bin/env python3
"""embankment_flume: 盛土を越える流れの水路実験(米国地質調査所、Kindsvater 1964)の入力と設定を作る

  python3 make_init.py                 すべての計算の入力(input_<計算>/)と設定(param_<計算>.txt)を書く
  python3 make_init.py <計算> ...      指定した計算だけ書く(例: base1 g1_ov)

1 回の計算に、幅 8 セルの水路を最大 45 本並べる(間は計算しないセルの行)。1 本の水路が実験の 1 回に当たり、上流端に測った流量、
下流端に測った水位を与えて、盛土の上流の水位を計算する。本数の上限は、境界の区間の数の上限(50)による。

計算の組(後ろの数字は、水路を分けて計算する番号)
  base1〜3       基本。高さ 0.36 m の盛土(模型 A)の 105 回。道路の幅 = 9 セル
  height1〜3     高さの違う盛土(模型 B・C・D)の 115 回
  rough1〜3      粗い盛土(模型 AA = 金網、AC = 散弾)の 128 回
次の組は、模型 A の 45 回で、設定を変えて比べる
  fine1〜3       道路の幅を 18 セルにする
  g3・g2・g1     道路の幅を 3・2・1 セルにする
  g3_ov・g2_ov・g1_ov 同、f_overfall = 1
  g1_wall        道路の幅が 1 セルの格子で、盛土を仮想壁面(本間の式)で表す
  g1_wall385     同、越流の係数を 0.35 から 0.385(限界流に当たる値)に上げる
  gc0・gc3       急斜面の重力の補正を変える(f_gravity_correction = 0・3)
  g3_gc3・g2_gc3 道路の幅を 3・2 セルにして、f_gravity_correction = 3
次の組は、その 45 回のうちの自由越流 9 回で、下流の水位を盛土の頂の高さと、頂より P/2 低い所に替える(P = 盛土の高さ)
  tail           道路の幅 = 9 セル
  g3_tail・g2_tail・g1_tail・g1_ov_tail  道路の幅 = 3・2・1 セルと、1 セルで f_overfall = 1
次の組は、報告書の図 1 の 3 回(水が下流側の法面を流れ下る自由越流)の、水面の縦断を比べる
  prof・prof_gc0・prof_gc3                 道路の幅 = 9 セル。f_gravity_correction = 2(既定)・0・3
  prof_fine・prof_fine_gc0・prof_fine_gc3  同、18 セル

長さは ft で決め、ファイルには m で書く(報告書の表の単位のまま比べるため)。標高の基準は、盛土の頂(路面の中心)= 0。
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FT = 0.3048
SCALE = 9.0                       # 模型の縮尺(1/9)

# ---- 実験の盛土(報告書の図 9。実物の寸法を 1/9 にする。ft)
LP, LS = 18.0 / SCALE, 6.0 / SCALE              # 舗装の幅(両側の車線)と、路肩の幅(片側)
L = LP + 2.0 * LS                               # 道路の幅 3.33 ft
DP, DS = 1.5 / 12.0 / SCALE, 4.5 / 12.0 / SCALE  # 舗装の片側・路肩で下がる高さ
SE = 0.5                                        # 法勾配(1:2)
P_FT = {"A": 10.5 / SCALE, "B": 0.875, "C": 5.25 / SCALE, "D": 2.625 / SCALE}   # 盛土の高さ。AA・AC は A と同じ
X_UP = 1.75                                     # 上流の水位を測る位置(法尻から上流へ)
X_DOWN = 9.0                                    # 下流の水位を測る位置(頂から下流へ)

# ---- 計算の設定
NY = 8                            # 1 本の水路の行の数(基本の格子で 0.90 m。実験の水路は 0.91 m)
N_BASE = 9                        # 道路の幅のセルの数
UP, DOWN = 3, 4                   # 道路の上流・下流に置く長さ(道路の幅の倍数)
TT, RAMP = 160.0, 30.0            # 計算の時間と、流量を 0 から上げる時間 (s)
# 粗度係数(README の「計算の設定」)。A6 = 報告書の図 1 の、縮尺 1/6 の模型(形は A と同じ)。0.010 を縮尺の 1/6 乗で 1/9 の寸法に直した値
RN = {"A": 0.010, "B": 0.010, "C": 0.010, "D": 0.010, "AA": 0.012, "AC": 0.017, "A6": 0.00935}
DT = {18: 0.01, 9: 0.02, 3: 0.05, 2: 0.05, 1: 0.05}                               # 時間刻み (s)
MAXLANE = 45                      # 1 回の計算に並べる水路の本数(境界の区間の上限は 50)
MAXLANE_FINE = 15                 # 同、基本より細かい格子(1 回の計算が長いので、分けて並べる)
# 設定を変えて比べる回(模型 A の試験)。流量 0.04〜1.9 ft2/s の自由越流 9 つと、潜り越流 27
SUBSET = [("A-2", 1), ("A-2", 2), ("A-2", 3), ("A-2", 6), ("A-3", 3), ("A-3", 4), ("A-4", 1), ("A-4", 2), ("A-4", 9)]


def profile(x, p):
    """盛土の頂からの距離 x (ft) の高さ (ft。頂 = 0)。p = 盛土の高さ"""
    x = abs(x)
    if x <= LP / 2:
        return -DP * x / (LP / 2)
    if x <= L / 2:
        return -DP - DS * (x - LP / 2) / LS
    return max(-p, -DP - DS - SE * (x - L / 2))


def cell_z(x0, x1, p):
    """セル(x0〜x1)の地盤高 (ft)。道路のセルは、越流の流量を決める天端の高さを残すように、セルの中で最も高い所の高さにする。
    法面と床のセルは平均にする"""
    if abs(x0 + x1) < L - 1e-9:
        return profile(0.0 if x0 * x1 < 0 else min(abs(x0), abs(x1)), p)
    toe = L / 2 + (p - DP - DS) / SE
    b = sorted({x0, x1} | {s * v for s in (-1, 1) for v in (L / 2, toe) if x0 < s * v < x1})
    return sum((profile(l, p) + profile(r, p)) * 0.5 * (r - l) for l, r in zip(b, b[1:])) / (x1 - x0)


def read_csv(name):
    with open(os.path.join(HERE, "data_usgs", name), encoding="utf-8") as f:
        return list(csv.DictReader(ln for ln in f if ln.strip() and not ln.startswith("#")))


class Test:
    """実験の 1 回。q = 幅あたりの流量 (ft2/s)、t・h = 下流・上流の水位 (ft。頂から)、state = F(自由越流)・IS(潜り始め)・S(潜り越流)"""

    def __init__(self, r):
        self.model, self.test, self.run = r["model"], int(r["test"]), int(r["run"])
        self.kind = self.model.split("-")[0]
        self.key = f"{self.model}/{self.test}/{self.run}"
        self.q, self.h = float(r["q_cfs_ft"]), float(r["h_ft"])
        if self.key == "A-2/5/1":                        # 印字 0.647 は 0.674 の誤植(同じ流量のほかの 3 回と H0 の値から)
            self.h = 0.674
        self.state = "UL" if self.key == "D/7/16" else r["remark"].split("+")[0]        # 印字の IS は、同じ流量の次の回があり UL の誤植
        self.t = float(r["t_ft"]) if r["t_ft"] else None
        self.p = P_FT[self.kind[0]]

    def tail(self):
        """下流端に与える水位 (ft)。測っていない回(自由越流)は、越流水深の半分に置く"""
        return self.t if self.t is not None else 0.5 * self.h


def tests(models, only=None):
    """計算する回。自由越流(F)・潜り始め(IS)・潜り越流(S)。下流の流れの形が変わる境目の回(UL・LL)と、同じ条件の繰り返しは除く"""
    out, seen = [], set()
    for r in read_csv("table3.csv"):
        c = Test(r)
        if c.model not in models or c.state not in ("F", "IS", "S") or (only and (c.model, c.test) not in only):
            continue
        k = (c.model, c.test, c.q, c.state, c.t if c.state == "S" else None)
        if k in seen:
            continue
        seen.add(k)
        out.append(c)
    return out


def tail_tests():
    """SUBSET の自由越流 9 回で、下流の水位だけを、盛土の頂の高さ(crest)と、頂より P/2 低い所(low)に替えた 18 回"""
    out = []
    for name, f in (("crest", 0.0), ("low", -0.5)):
        for c in tests(A_MODELS, SUBSET):
            if c.state == "F":
                c.t, c.key = f * c.p, f"{c.key}/{name}"
                out.append(c)
    return out


def profile_tests():
    """報告書の図 1 の、下流の水位が盛土の頂より低い自由越流の 3 回。縮尺 1/6 の模型の計測で、値は実物の寸法なので、1/9 に縮める"""
    flows = sorted({tuple(float(r[k]) for k in ("q_cfs_ft", "h_ft", "t_ft")) for r in read_csv("figure1.csv")})
    return [Test(dict(model="A6", test=k, run=1, q_cfs_ft=q / SCALE ** 1.5, h_ft=h / SCALE, t_ft=t / SCALE, remark="F"))
            for k, (q, h, t) in enumerate(flows, 1)]


A_MODELS = ("A-2", "A-3", "A-4")
# 組: 名前 → (実験の回, 道路の幅のセルの数, &list_enc の設定, 仮想壁面の越流係数(0 = 地形で表す), 説明)
GROUPS = {
    "base": (lambda: tests(A_MODELS), N_BASE, {}, 0.0, "模型 A。道路の幅 = 9 セル"),
    "height": (lambda: tests(("B", "C", "D")), N_BASE, {}, 0.0, "高さの違う模型 B・C・D"),
    "rough": (lambda: tests(("AA-2", "AC")), N_BASE, {}, 0.0, "粗い模型 AA(金網)・AC(散弾)"),
    "fine": (None, 18, {}, 0.0, "道路の幅 = 18 セル"),
    "g3": (None, 3, {}, 0.0, "道路の幅 = 3 セル"),
    "g2": (None, 2, {}, 0.0, "道路の幅 = 2 セル"),
    "g1": (None, 1, {}, 0.0, "道路の幅 = 1 セル"),
    "g3_ov": (None, 3, {"f_overfall": 1}, 0.0, "道路の幅 = 3 セル、f_overfall = 1"),
    "g2_ov": (None, 2, {"f_overfall": 1}, 0.0, "道路の幅 = 2 セル、f_overfall = 1"),
    "g1_ov": (None, 1, {"f_overfall": 1}, 0.0, "道路の幅 = 1 セル、f_overfall = 1"),
    "g1_wall": (None, 1, {}, 0.35, "道路の幅 = 1 セルの格子で、盛土を仮想壁面で表す"),
    "g1_wall385": (None, 1, {}, 0.385, "道路の幅 = 1 セルの格子で、盛土を仮想壁面で表す(越流の係数 0.385)"),
    "gc0": (None, N_BASE, {"f_gravity_correction": 0}, 0.0, "急斜面の重力の補正なし"),
    "gc3": (None, N_BASE, {"f_gravity_correction": 3}, 0.0, "急斜面の重力の補正 3"),
    "g3_gc3": (None, 3, {"f_gravity_correction": 3}, 0.0, "道路の幅 = 3 セル、急斜面の重力の補正 3"),
    "g2_gc3": (None, 2, {"f_gravity_correction": 3}, 0.0, "道路の幅 = 2 セル、急斜面の重力の補正 3"),
    "tail": (tail_tests, N_BASE, {}, 0.0, "下流の水位を変えた自由越流"),
    "g3_tail": (tail_tests, 3, {}, 0.0, "下流の水位を変えた自由越流。道路の幅 = 3 セル"),
    "g2_tail": (tail_tests, 2, {}, 0.0, "下流の水位を変えた自由越流。道路の幅 = 2 セル"),
    "g1_tail": (tail_tests, 1, {}, 0.0, "下流の水位を変えた自由越流。道路の幅 = 1 セル"),
    "g1_ov_tail": (tail_tests, 1, {"f_overfall": 1}, 0.0, "下流の水位を変えた自由越流。道路の幅 = 1 セル、f_overfall = 1"),
    "prof": (profile_tests, N_BASE, {}, 0.0, "報告書の図 1 の 3 回"),
    "prof_gc0": (profile_tests, N_BASE, {"f_gravity_correction": 0}, 0.0, "報告書の図 1 の 3 回。急斜面の重力の補正なし"),
    "prof_gc3": (profile_tests, N_BASE, {"f_gravity_correction": 3}, 0.0, "報告書の図 1 の 3 回。急斜面の重力の補正 3"),
    "prof_fine": (profile_tests, 18, {}, 0.0, "報告書の図 1 の 3 回。道路の幅 = 18 セル"),
    "prof_fine_gc0": (profile_tests, 18, {"f_gravity_correction": 0}, 0.0, "報告書の図 1 の 3 回。道路の幅 = 18 セル、急斜面の重力の補正なし"),
    "prof_fine_gc3": (profile_tests, 18, {"f_gravity_correction": 3}, 0.0, "報告書の図 1 の 3 回。道路の幅 = 18 セル、急斜面の重力の補正 3"),
}


def parts():
    """計算の名前 → (組の名前, 実験の回の並び)。1 回に並べる本数を超える組は、等分して番号を付ける"""
    out = {}
    for g, (sel, cells, *_) in GROUPS.items():
        c = sel() if sel else tests(A_MODELS, SUBSET)
        n = -(-len(c) // (MAXLANE_FINE if cells > N_BASE else MAXLANE))
        for k in range(n):
            out[g if n == 1 else f"{g}{k + 1}"] = (g, c[k * len(c) // n:(k + 1) * len(c) // n])
    return out


class Grid:
    """水路の縦断の格子。列 i は 1 から数える。x = 頂からの距離 (ft。下流が正)"""

    def __init__(self, n):
        self.n, self.d = n, L / n
        self.nup = UP * n
        self.nx = (UP + 1 + DOWN) * n
        self.x0 = -(UP + 0.5) * L                         # 上流端
        self.xe = [self.x0 + i * self.d for i in range(self.nx + 1)]
        self.xc = [0.5 * (a + b) for a, b in zip(self.xe, self.xe[1:])]

    def z(self, p):
        return [cell_z(a, b, p) for a, b in zip(self.xe, self.xe[1:])]

    def bracket(self, x):
        """位置 x をはさむ 2 つの列(1 から数える)と、下流側の列の重み"""
        s = (x - self.x0) / self.d + 0.5                  # 列の番号の単位の位置(列 i の中心 = i)
        i = max(1, min(self.nx - 1, int(s + 1e-9)))
        return i, min(max(s - i, 0.0), 1.0)


def gauges(c):
    """水位を読む位置 (ft): 上流・頂・下流"""
    toe = L / 2 + (c.p - DP - DS) / SE
    return {"up": -(toe + X_UP), "crown": 0.0, "down": X_DOWN}


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(" ".join(r) for r in rows) + "\n")


def write_input(name, group, cs):
    """input_<計算>/ に、格子・地盤高・初期の水位・境界・水位を読む点を書く"""
    _, n, _, wall, _ = GROUPS[group]
    g = Grid(n)
    ddir = os.path.join(HERE, "input_" + name)
    os.makedirs(ddir, exist_ok=True)

    def path(f):
        return os.path.join(ddir, f)

    z, eta, mask, rn, rw, inflow, stage, probe = [], [], [], [], [], [], [], []
    np = 0
    for k, c in enumerate(cs, 1):
        zz = g.z(c.p) if not wall else [-c.p] * g.nx      # 仮想壁面のときは、盛土を置かない平らな床
        j0 = len(z) + 1
        for wet in [True] * NY + ([False] if k < len(cs) else []):         # 水路の後ろに、計算しないセルを 1 行はさむ
            z.append([f"{v * FT:.6f}" for v in zz])
            # 始まりは静水。水位は下流の水位で、それが盛土の頂より低いときは、上流側だけ頂の高さまで張る
            eta.append([f"{(max(c.tail(), 0.0) if x < 0 else c.tail()) * FT:.6f}" for x in g.xc])
            mask.append(["1" if wet else "0"] * g.nx)
            rn.append([f"{RN[c.kind]:g}"] * g.nx)
            rw.append(["1" if i <= g.nup + n // 2 else "0" for i in range(1, g.nx + 1)])
        js = range(j0, j0 + NY)
        q = c.q * FT ** 2 * NY * g.d * FT                 # 水路の全体の流量 (m3/s)
        inflow.append(f"  ! 水路 {k}: 実験 {c.key}({c.state})")
        inflow += [f"  inflow_cell(:,{m},{k}) = 1, {j}" for m, j in enumerate(js, 1)]
        inflow += [f"  inflow_val(:,{m},{k}) = {t:g}, {v:.8f}" for m, (t, v) in enumerate(((0.0, 0.0), (RAMP / 60.0, q), (1e4, q)), 1)]
        stage += [f"  stage_cell(:,{m},{k}) = {g.nx}, {j}" for m, j in enumerate(js, 1)] + [f"  stage_eta({k}) = {c.tail() * FT:.6f}"]
        for x in gauges(c).values():
            i, _ = g.bracket(x)
            for ii in (i, i + 1):
                np += 1
                probe.append(f"  pbxy(:,{np}) = {ii}, {j0 + NY // 2 - 1}")
    write_rows(path("z.txt"), z)
    write_rows(path("eta.txt"), eta)
    write_rows(path("mask.txt"), mask)
    write_rows(path("rn.txt"), rn)
    extra = ""
    if wall:
        write_rows(path("rw.txt"), rw)
        extra = "  fn_rw = 'rw.txt'          ! 河道マスク。盛土の上流側を 1 にして、その縁に仮想壁面を置く\n  rn0_rw = %g\n" % RN["A"]
    with open(path("geoinfo.txt"), "w", encoding="utf-8") as f:
        f.write(f"! make_init.py が書いた格子(セルの幅 {g.d * FT:.4g} m、水路 {len(cs)} 本)\n&list_geoinfo\n  nx = {g.nx}\n  ny = {len(z)}\n"
                f"  dx = {g.d * FT:.10g}\n  dy = {g.d * FT:.10g}\n  f_ztype = 1\n  fn_z = 'z.txt'\n  f_masktype = 1\n  fn_mask = 'mask.txt'\n"
                f"  f_rntype = 1\n  fn_rn = 'rn.txt'\n{extra}/\n")
    with open(path("boundary.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた境界。上流端 = 測った流量(30 秒で 0 から上げる)、下流端 = 測った水位\n&list_bound_inflow\n"
                + "\n".join(inflow) + "\n/\n&list_bound_stage\n" + "\n".join(stage) + "\n/\n")
    with open(path("record.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた、水位を記録するセル。水路ごとに、上流の計測位置・頂・下流の計測位置をはさむ 2 列ずつ\n&list_record\n"
                + "\n".join(probe) + "\n/\n")
    print(f"input_{name}: {len(cs)} lanes, dx = {g.d * FT:.4f} m, nx = {g.nx}, ny = {len(z)}")


def write_param(name, group):
    """param.txt(base1 の注釈付きの雛形)の行を差し替えて param_<計算>.txt を書く"""
    if name == BASE:
        return
    _, n, enc, wall, title = GROUPS[group]
    rep = {"fn_geoinfo": f"'input_{name}/geoinfo.txt'", "fn_boundary": f"'input_{name}/boundary.txt'", "fn_record": f"'input_{name}/record.txt'",
           "dir_data": f"'input_{name}'", "dir_result": f"'result_{name}'", "dt": f"{DT[n]:g}"}
    rep.update({k: str(v) for k, v in enc.items()})
    out = [f"! このファイルは make_init.py が param.txt から生成する({name}: {title})。編集は param.txt と make_init.py で"]
    with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
        lines = f.read().split("\n")
    for ln in lines:
        m = re.match(r"^(\s*)([A-Za-z_0-9()]+)(\s*=\s*)([^!]*?)(\s*)(!.*)?$", ln)
        if m and m.group(2) in rep:
            ln = f"{m.group(1)}{m.group(2)}{m.group(3)}{rep.pop(m.group(2))}{m.group(5)}{m.group(6) or ''}".rstrip()
        if wall and m and m.group(2) == "fn_enc":
            ln += "\n  fn_channel = '-'"
        out.append(ln)
    if rep:
        sys.exit(f"make_init.py: keys not found in param.txt: {sorted(rep)}")
    if wall:
        out.append(f"! 盛土の代わりの仮想壁面(本間の式)。天端は盛土の頂の高さ\n&list_channel\n  bank0 = 0.0\n  f_bank_datum = 2          ! bank0 は標高\n"
                   f"  bank_cw = {wall:<15g} ! 自由越流の流量係数(既定 0.35、限界流に当たる値 0.385)\n/\n")
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))


BASE = "base1"

if __name__ == "__main__":
    RUNS = parts()
    names = sys.argv[1:] or list(RUNS)
    bad = [k for k in names if k not in RUNS]
    if bad:
        sys.exit(f"make_init.py: unknown run: {' '.join(bad)} (choose from {' '.join(RUNS)})")
    for k in names:
        write_input(k, *RUNS[k])
        write_param(k, RUNS[k][0])
