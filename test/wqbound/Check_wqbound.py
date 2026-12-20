#!/usr/bin/env python3
# =====================================================================
# wqbound: wq.csv と濃度分布の reference 非依存検定(developer.md §30.9)
#   closure DIR : 全行で台帳が閉じる
#                 M(0) + 入力の累積 − 除去・系外への流出 = M(t)
#                 (M = mass_* の合計。入力 = in_* の列、除去 = decay・to_gwc・
#                 out_sea・out_edge・out_stage。settle_g・to_dam_g はこのケースでは 0)
#   paths DIR   : 系外との出入りの各経路が働いている(param.txt: in_point・in_edge・
#                 out_sea・out_edge・out_stage がすべて正)
#   reverse DIR : 逆流のケース(param_rev.txt): 全時刻・全セルで濃度が初期値 1 mg/L を
#                 超えない(規定セルに溜まった質量が戻らない)、最終時刻の規定セルに
#                 接するセルの濃度が境界濃度 0.5 mg/L、in_stage・out_stage がともに正
#   map DIR     : 分布面源の構成(param_map.txt): 分布面源から入った量 in_map_g(最後の行)が、
#                 海域マスクの海セルを除く陸のセルの原単位の和 × 単位換算 × セル面積 × 計算時間に
#                 一致する(海セルは物質を持たないので、分布面源を入れない。§187.2)
#   inflow DIR / inflow_series DIR : 判定 7。区間流入から入った量 in_edge_g(最後の行)が、
#                 各ステップの初めの時刻 t_n = n·Δt の境界流入濃度 × 流量 × Δt の和
#                 (最初のステップを含む N = T/Δt 個)に一致する。inflow は param.txt の
#                 一定の 2 mg/L、inflow_series は restart_check.sh の時系列の写し
#                 (0 日 1 mg/L → 0.04 日 3 mg/L。線形補間・端の値を保つ = m_boundary の interp_series)
#   許容は es15.7(有効 8 桁)の出力精度相当の相対 1e-6
# =====================================================================
import csv
import glob
import os
import sys

TOL = 1.0e-6
Q_IN, DT, T_END = 0.5, 0.5, 3600.0          # 区間流入の流量 (m3/s)・時間刻み (s)・計算時間 (s)
SER_CONST = [(0.0, 2.0)]                    # param.txt の wq_in_conc(1) (mg/L)
SER_SERIES = [(0.0, 1.0), (0.04 * 86400.0, 3.0)]   # 時系列の写しの wq_in_series(:,:,1)(秒, mg/L)
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_wqbound")
CELL_AREA = 10.0 * 10.0                     # セル面積 (m2)
UNIT_GSM2 = 1000.0 / 10000.0 / 86400.0      # kg/ha/day -> g/s/m2(m_wq の unit2gsm2)
IN_COLS = ["in_point_g", "in_area_g", "in_map_g", "in_rain_g", "in_gwc_g", "in_bldup_g",
           "in_edge_g", "in_stage_g"]
OUT_COLS = ["decay_g", "to_gwc_g", "out_sea_g", "out_edge_g", "out_stage_g"]
MASS_COLS = ["mass_surface_g", "mass_gw_g", "mass_pool_g", "mass_dam_g", "mass_rs_g"]
rc = 0


def ledger(d):
    rows = list(csv.reader(open(os.path.join(d, "wq.csv"))))
    head = rows[0]
    return [dict(zip(head, (float(x) for x in r))) for r in rows[1:]]


def ng(msg):
    global rc
    print("  NG:", msg)
    rc = 1


def closure(d):
    rows = ledger(d)
    m0 = sum(rows[0][c] for c in MASS_COLS)
    worst = 0.0
    for r in rows:
        ins = sum(r[c] for c in IN_COLS)
        outs = sum(r[c] for c in OUT_COLS)
        res = m0 + ins - outs - sum(r[c] for c in MASS_COLS)
        scale = max(m0 + ins, 1.0)
        worst = max(worst, abs(res) / scale)
    last = rows[-1]
    print(f"  M(0) = {m0:.7e}, inputs = {sum(last[c] for c in IN_COLS):.7e}, "
          f"outflows = {sum(last[c] for c in OUT_COLS):.7e}, "
          f"M(end) = {sum(last[c] for c in MASS_COLS):.7e}")
    print(f"  max relative closure residual over {len(rows)} rows = {worst:.2e}")
    if worst > TOL:
        ng(f"ledger does not close (relative residual {worst:.2e} > {TOL})")


def positive(d, cols):
    last = ledger(d)[-1]
    for c in cols:
        print(f"  {c} = {last[c]:.7e}")
        if not last[c] > 0.0:
            ng(f"{c} must be positive (path inactive?)")


def interp(ser, t):
    """時系列 (時刻, 値) の線形補間。最初の時刻より前と最後の時刻より後は端の値(interp_series と同じ)"""
    if t <= ser[0][0]:
        return ser[0][1]
    for (t0, v0), (t1, v1) in zip(ser, ser[1:]):
        if t < t1:
            return v0 + (t - t0) / (t1 - t0) * (v1 - v0)
    return ser[-1][1]


def inflow(d, ser):
    nstep = round(T_END / DT)
    expect = sum(Q_IN * interp(ser, n * DT) * DT for n in range(nstep))
    got = ledger(d)[-1]["in_edge_g"]
    rel = abs(got - expect) / expect
    print(f"  in_edge_g = {got:.7e}, sum of Q C(n dt) dt over {nstep} steps = {expect:.7e} "
          f"(relative difference {rel:.1e})")
    if rel > TOL:
        ng(f"inflow mass differs from the sum over all steps (relative {rel:.1e} > {TOL}; "
           "first step missing?)")


def read_matrix(path):
    return [[float(x) for x in line.split()] for line in open(path) if line.strip()]


def loadmap(d):
    """分布面源の投入量の理論値と比べる。海セル(sw > 0)と陸のセルを sw.txt で分ける"""
    sw = read_matrix(os.path.join(DATA, "sw.txt"))
    q = read_matrix(os.path.join(DATA, "loadmap.txt"))
    land = sum(qq for srow, qrow in zip(sw, q) for s_, qq in zip(srow, qrow) if s_ == 0)
    # 領域に入る海セル: 陸のセルに 4 近傍で接する海セル(f_masktype = 2 の自動の領域)
    ny, nx = len(sw), len(sw[0])
    sea = 0.0
    for j in range(ny):
        for i in range(nx):
            if sw[j][i] == 0:
                continue
            nb = [(j + dj, i + di) for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0))]
            if any(0 <= jj < ny and 0 <= ii < nx and sw[jj][ii] == 0 for jj, ii in nb):
                sea += q[j][i]
    expect = land * UNIT_GSM2 * CELL_AREA * T_END
    with_sea = (land + sea) * UNIT_GSM2 * CELL_AREA * T_END
    got = ledger(d)[-1]["in_map_g"]
    rel = abs(got - expect) / expect
    print(f"  in_map_g = {got:.7e}, land cells only = {expect:.7e} (relative difference {rel:.1e}); "
          f"with the sea cells it would be {with_sea:.7e}")
    if rel > TOL:
        ng(f"map load differs from the land-only expectation (relative {rel:.1e} > {TOL}; "
           "load put on sea cells?)")


def reverse(d):
    cmax = 0.0
    files = sorted(glob.glob(os.path.join(d, "C[0-9][0-9][0-9][0-9].txt")))
    files = [f for f in files if not f.endswith("C9998.txt") and not f.endswith("C9999.txt")]
    for f in files:
        cmax = max(cmax, max(max(row) for row in read_matrix(f)))
    print(f"  max C over {len(files)} outputs = {cmax:.7e} (initial 1 mg/L)")
    if cmax > 1.0 * (1.0 + TOL):
        ng("concentration exceeds the initial 1 mg/L (mass returned from the water-level cell?)")
    clast = read_matrix(files[-1])[0]
    print(f"  final C next to the water-level cell (i = 29) = {clast[28]:.7e} (boundary 0.5 mg/L)")
    if abs(clast[28] - 0.5) > 1.0e-3:
        ng("inflow from the water-level cell does not carry the boundary concentration")
    positive(d, ["in_stage_g", "out_stage_g"])


if len(sys.argv) != 3 or sys.argv[1] not in ("closure", "paths", "reverse", "inflow", "inflow_series",
                                             "map"):
    print("usage: Check_wqbound.py {closure|paths|reverse|inflow|inflow_series|map} RESULT_DIR")
    sys.exit(2)
mode, d = sys.argv[1], sys.argv[2]
print(f"Check_wqbound {mode}: {d}")
if mode == "closure":
    closure(d)
elif mode == "paths":
    positive(d, ["in_point_g", "in_edge_g", "out_sea_g", "out_edge_g", "out_stage_g"])
elif mode == "inflow":
    inflow(d, SER_CONST)
elif mode == "inflow_series":
    inflow(d, SER_SERIES)
elif mode == "map":
    loadmap(d)
else:
    reverse(d)
sys.exit(rc)
