#!/usr/bin/env python3
"""saltledger の検定(Python 標準ライブラリのみ)。塩水の台帳 salt.csv(developer.md §146)を読む。

  Check_saltledger.py close RESDIR
      台帳の閉合(記録の全行): 地表の体積 = 初期 + 海から − 海へ + 辺から − 辺へ − 水位規定 − 浸透 + 湧出
      − 構造物 − lost_surf、地下の体積 = 初期 + 浸透 − 湧出 + gvadj + 海から − 海へ − 揚水 − lost_gw。
  Check_saltledger.py sea RESDIR NX NY DX N DTFILE
      海から入った塩水: 流入と流出の両方が起き、分布 N(時刻 N·DTFILE。DTFILE は param の dt_file)で陸の
      塩水層の厚さが水深に等しく(全層が塩水)、台帳のその時刻の行の地表の体積が陸の水の体積に等しく、
      整合クランプで消えた量が流入の 1e-6 以下。台帳にその時刻の行がなければ不合格。
  Check_saltledger.py evap RESDIR AREA HSS0 E DT T
      蒸発: 最後の行で lost_surf = (E·(T − DT))·AREA、地表の体積 = (HSS0 − E·(T − DT))·AREA
      (蒸発散は塩水の処理の後に働くので、整合クランプは 1 ステップ遅れる)。
  Check_saltledger.py pump RESDIR AREA VOL STRUCT LOST
      域外へ排水するポンプ: 最後の行の地表の体積 VOL、out_struct = STRUCT、lost_surf = LOST(m3)。
  Check_saltledger.py xfer RESDIR NX NY DX N VOL IW IE HSSE
      域内の転送: 地表の体積が全行で VOL のまま、out_struct = lost_surf = 0、分布 N で西の池(列 1〜IW)の
      塩水層が 0、東の池(列 IE〜NX)が HSSE。
  Check_saltledger.py exin RESDIR AREA INFIL VSURF
      浸透の配分: 最後の行で infil = INFIL、地表の体積 = VSURF、地下の体積 = INFIL(m3)、gvadj = 0(家屋の
      空隙率のセルでも、受け渡しは体積が合うように換算するので丸めの範囲で 0。developer.md §148.7)。
  Check_saltledger.py lock RESDIR NX NY DX N AXIS K FRAC
      家屋の空隙率・サブグリッド河道幅のセルを流れる重力流: 地表の体積が全行で最初の値のまま、整合クランプで
      消えた量 lost_surf が体積の 2e-6 以下、分布 N から数えた Σ hss·gv·wfrac·A(重みは出力 A0000.bil の
      gv·wfrac)が台帳の体積に一致し、広がった側(AXIS = x なら列 K〜NX、y なら上から K 行 = 北)の塩水が全体の
      FRAC 以上(developer.md §148.8・§148.9)。
  Check_saltledger.py well RESDIR QT
      塩水だけの帯水層から汲む井戸: 最後の行で、out_pump が需要 QT(流量 × 時間。m3)の 9 割以上・QT 以下
      (塩水が井戸に届くまでは汲めない)、地下の整合クランプ lost_gw が海からの流入の 1e-6 以下
      (汲んだ水はすべて塩水として揚水に数える)。
  Check_saltledger.py pos RESDIR COLUMN [COLUMN ...]
      最後の行で、挙げた列が正(その経路が実際に働いている)。
"""
import csv
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_saltledger.py: checks of saltledger (Python standard library only); reads the saline-water ledger salt.csv
(developer.md §146)

  Check_saltledger.py close RESDIR
      closure of the ledger in every row: surface volume and subsurface volume against their terms
  Check_saltledger.py sea RESDIR NX NY DX N
      saline water from the sea: both inflow and outflow occur, the saline layer on land in map N is as thick as the
      water depth, and the amount removed by the consistency clamp is at most 1e-6 of the inflow
  Check_saltledger.py evap RESDIR AREA HSS0 E DT T
      evaporation: in the last row lost_surf = (E*(T - DT))*AREA and the surface volume is (HSS0 - E*(T - DT))*AREA
  Check_saltledger.py pump RESDIR AREA VOL STRUCT LOST
      a pump draining out of the domain: last-row surface volume VOL, out_struct = STRUCT, lost_surf = LOST (m3)
  Check_saltledger.py xfer RESDIR NX NY DX N VOL IW IE HSSE
      transfer within the domain: the surface volume stays VOL in every row, out_struct = lost_surf = 0, and in map N
      the west pond (columns 1 to IW) has no saline layer and the east pond (columns IE to NX) has HSSE
  Check_saltledger.py exin RESDIR AREA INFIL VSURF
      split of infiltration: in the last row infil = INFIL, surface volume = VSURF, subsurface volume = INFIL (m3)
      and gvadj = 0
  Check_saltledger.py lock RESDIR NX NY DX N AXIS K FRAC
      gravity current through cells with building porosity and subgrid channel width: the surface volume stays at
      its first value, lost_surf is at most 2e-6 of it, the volume counted from map N matches the ledger, and at
      least FRAC of the saline water is on the spread side (AXIS = x: columns K to NX; y: the top K rows)
  Check_saltledger.py well RESDIR QT
      a well pumping from an aquifer of saline water only: in the last row out_pump is between 90 % of the demand
      QT (rate x time, m3) and QT, and lost_gw is at most 1e-6 of the inflow from the sea
  Check_saltledger.py pos RESDIR COLUMN [COLUMN ...]
      the listed columns are positive in the last row (those paths are active)
"""

TOL = 2.0e-6          # 台帳の閉合の相対誤差(CSV は有効 8 桁)


def read_bil(path, nx, ny):
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) != 4 * nx * ny:
        raise SystemExit(f"FAIL: the size of {path} does not match {nx} x {ny} float32")
    v = struct.unpack("<%df" % (nx * ny), raw)
    return [v[j * nx:(j + 1) * nx] for j in range(ny)]


def read_ledger(res):
    with open(f"{res}/salt.csv", newline="") as f:
        rows = list(csv.reader(f))
    head = [h.strip() for h in rows[0]]
    return [dict(zip(head, [float(x) for x in r])) for r in rows[1:] if r]


def line(good, text):
    print(f"  {'ok  ' if good else 'FAIL'} {text}")
    return good


def near(a, b, scale=None, tol=TOL):
    s = max(abs(b), 1.0e-30) if scale is None else scale
    return abs(a - b) <= tol * s


def check_close(args):
    L = read_ledger(args[0])
    v0 = L[0]
    worst_s = worst_g = 0.0
    scale = 1.0e-30
    for v in L:
        scale = max(scale, v["vol_surf_m3"], v["vol_gw_m3"], v["in_sea_m3"], v["in_sea_gw_m3"], v["infil_m3"], v["seep_m3"])
    for v in L:
        rs = v["vol_surf_m3"] - (v0["vol_surf_m3"] + v["in_sea_m3"] - v["out_sea_m3"] + v["in_edge_m3"]
                                 - v["out_edge_m3"] - v["out_stage_m3"] - v["infil_m3"] + v["seep_m3"]
                                 - v["out_struct_m3"] - v["lost_surf_m3"])
        rg = v["vol_gw_m3"] - (v0["vol_gw_m3"] + v["infil_m3"] - v["seep_m3"] + v["gvadj_m3"]
                               + v["in_sea_gw_m3"] - v["out_sea_gw_m3"] - v["out_pump_m3"] - v["lost_gw_m3"])
        worst_s = max(worst_s, abs(rs))
        worst_g = max(worst_g, abs(rg))
    ok = line(worst_s <= TOL * scale, f"residual of the surface salt-water balance {worst_s:.2e} m3 ({worst_s/scale:.1e} of the largest term {scale:.4e} m3)")
    ok = line(worst_g <= TOL * scale, f"residual of the subsurface salt-water balance {worst_g:.2e} m3 ({worst_g/scale:.1e})") and ok
    return ok


def check_sea(args):
    res, nx, ny, dx, n, dtf = args[0], int(args[1]), int(args[2]), float(args[3]), int(args[4]), float(args[5])
    L = read_ledger(res)
    v = L[-1]
    ok = line(v["in_sea_m3"] > 0.0 and v["out_sea_m3"] > 0.0,
              f"inflow from the sea {v['in_sea_m3']:.6e} m3, outflow to the sea {v['out_sea_m3']:.6e} m3 (both occur)")
    lost = max(r["lost_surf_m3"] for r in L)
    ok = line(lost <= 1.0e-6 * v["in_sea_m3"],
              f"volume removed by the consistency clamp {lost:.3e} m3 ({lost/v['in_sea_m3']:.1e} of the inflow; at most 1e-6)") and ok
    h = read_bil(f"{res}/H{n:04d}.bil", nx, ny)
    s = read_bil(f"{res}/Hss{n:04d}.bil", nx, ny)
    dev = max(abs(s[j][i] - h[j][i]) for j in range(ny) for i in range(1, nx))
    hmax = max(h[j][i] for j in range(ny) for i in range(1, nx))
    ok = line(dev <= 1.0e-6 * hmax, f"distribution {n}: max difference between the salt layer and the depth on land {dev:.2e} m (max depth {hmax:.3f} m; the whole column is salt water)") and ok
    vol = sum(h[j][i] for j in range(ny) for i in range(1, nx)) * dx * dx
    tn = dtf * n
    it = [k for k in range(len(L)) if abs(L[k]["time_s"] - tn) <= 1.0e-6 * max(1.0, tn)]
    if not it:
        return line(False, f"no ledger row at the time {tn:g} s of frame {n} (check the record times and dt_file)")
    ok = line(near(L[it[0]]["vol_surf_m3"], vol, tol=1.0e-5),
              f"surface volume in the ledger {L[it[0]]['vol_surf_m3']:.6e} m3 ({tn:g} s) = volume of water on land {vol:.6e} m3") and ok
    return ok


def check_evap(args):
    res, area, hss0, e, dt, t = args[0], float(args[1]), float(args[2]), float(args[3]), float(args[4]), float(args[5])
    v = read_ledger(res)[-1]
    want = e * (t - dt) * area
    ok = line(near(v["lost_surf_m3"], want), f"lost_surf {v['lost_surf_m3']:.7e} m3 = evaporation rate × (time − 1 step) × area {want:.7e}")
    want = (hss0 - e * (t - dt)) * area
    ok = line(near(v["vol_surf_m3"], want), f"surface volume {v['vol_surf_m3']:.7e} m3 = {want:.7e} (depth + evaporation of 1 step)") and ok
    return ok


def check_pump(args):
    res, area, vol, st, lost = args[0], float(args[1]), float(args[2]), float(args[3]), float(args[4])
    v = read_ledger(res)[-1]
    sc = 0.3 * area
    ok = line(near(v["vol_surf_m3"], vol, sc), f"surface volume {v['vol_surf_m3']:.7e} m3 (expected {vol:.7e})")
    ok = line(near(v["out_struct_m3"], st, sc), f"out_struct {v['out_struct_m3']:.7e} m3 (expected {st:.7e})") and ok
    ok = line(near(v["lost_surf_m3"], lost, sc), f"lost_surf {v['lost_surf_m3']:.7e} m3 (expected {lost:.7e})") and ok
    return ok


def check_xfer(args):
    res, nx, ny, dx, n, vol = args[0], int(args[1]), int(args[2]), float(args[3]), int(args[4]), float(args[5])
    iw, ie, hsse = int(args[6]), int(args[7]), float(args[8])
    L = read_ledger(res)
    dev = max(abs(v["vol_surf_m3"] - vol) for v in L)
    ok = line(dev <= TOL * vol, f"surface volume stays at {vol:.1f} m3 (max difference {dev:.2e})")
    v = L[-1]
    ok = line(v["out_struct_m3"] == 0.0 and abs(v["lost_surf_m3"]) <= TOL * vol,
              f"out_struct {v['out_struct_m3']:.2e}, lost_surf {v['lost_surf_m3']:.2e} m3 (a transfer within the domain does not change the total)") and ok
    s = read_bil(f"{res}/Hss{n:04d}.bil", nx, ny)
    west = max(abs(s[j][i]) for j in range(ny) for i in range(iw))
    east = max(abs(s[j][i] - hsse) for j in range(ny) for i in range(ie - 1, nx))
    ok = line(west <= 1.0e-6, f"max salt layer in the west pond {west:.2e} m (all carried away)") and ok
    ok = line(east <= 1.0e-6, f"max difference of the salt layer in the east pond from {hsse} m: {east:.2e} m") and ok
    return ok


def check_exin(args):
    res, area, infil, vsurf = args[0], float(args[1]), float(args[2]), float(args[3])
    v = read_ledger(res)[-1]
    ok = line(near(v["infil_m3"], infil), f"infil {v['infil_m3']:.7e} m3 (expected {infil:.7e} = aquifer capacity × area)")
    ok = line(near(v["vol_surf_m3"], vsurf), f"surface volume {v['vol_surf_m3']:.7e} m3 (expected {vsurf:.7e})") and ok
    ok = line(near(v["vol_gw_m3"], infil), f"subsurface volume {v['vol_gw_m3']:.7e} m3 (expected {infil:.7e})") and ok
    ok = line(near(v["gvadj_m3"], 0.0, scale=infil),
              f"gvadj {v['gvadj_m3']:.2e} m3 (0 within rounding, as the hand-over is converted to conserve volume)") and ok
    return ok


def check_lock(args):
    res, nx, ny, dx, n = args[0], int(args[1]), int(args[2]), float(args[3]), int(args[4])
    axis, kk, frac = args[5], int(args[6]), float(args[7])
    L = read_ledger(res)
    vol = L[0]["vol_surf_m3"]
    dev = max(abs(v["vol_surf_m3"] - vol) for v in L)
    ok = line(dev <= TOL * vol, f"surface salt-water volume stays at {vol:.4e} m3 (max difference {dev:.2e} m3)")
    v = L[-1]
    ok = line(abs(v["lost_surf_m3"]) <= TOL * vol, f"volume removed by the consistency clamp lost_surf {v['lost_surf_m3']:.2e} m3") and ok
    w = read_bil(f"{res}/A0000.bil", nx, ny)         # gv·wfrac(台帳の地表の体積の重み)
    s = read_bil(f"{res}/Hss{n:04d}.bil", nx, ny)
    area = dx * dx
    tot = sum(s[j][i] * w[j][i] * area for j in range(ny) for i in range(nx))
    if axis == "x":
        part = sum(s[j][i] * w[j][i] * area for j in range(ny) for i in range(kk - 1, nx))
        where = f"east (columns {kk}-{nx})"
    else:
        part = sum(s[j][i] * w[j][i] * area for j in range(kk) for i in range(nx))
        where = f"north ({kk} rows from the top)"
    ok = line(abs(tot - v["vol_surf_m3"]) <= 1.0e-5 * vol,
              f"Σ hss × gv × wfrac × A counted from the distribution = {tot:.4e} m3 (ledger {v['vol_surf_m3']:.4e} m3)") and ok
    ok = line(part >= frac * tot, f"salt water spread to the {where} {part:.4e} m3 = {part / tot:.3f} of the total (lower bound {frac})") and ok
    return ok


def check_well(args):
    res, qt = args[0], float(args[1])
    v = read_ledger(res)[-1]
    ok = line(0.9 * qt <= v["out_pump_m3"] <= qt * (1.0 + 1.0e-6),
              f"out_pump {v['out_pump_m3']:.6e} m3 ({v['out_pump_m3']/qt:.3f} of the demand {qt:.6e} m3; between 0.9 and 1)")
    ok = line(abs(v["lost_gw_m3"]) <= 1.0e-6 * v["in_sea_gw_m3"],
              f"lost_gw {v['lost_gw_m3']:.3e} m3 (at most 1e-6 of the inflow from the sea {v['in_sea_gw_m3']:.6e} m3)") and ok
    return ok


def check_pos(args):
    v = read_ledger(args[0])[-1]
    ok = True
    for c in args[1:]:
        ok = line(v[c] > 0.0, f"{c} = {v[c]:.6e} m3(> 0)") and ok
    return ok


def main():
    if len(sys.argv) < 3:
        raise SystemExit(USAGE)
    mode, args = sys.argv[1], sys.argv[2:]
    table = {"close": check_close, "sea": check_sea, "evap": check_evap, "pump": check_pump,
             "xfer": check_xfer, "exin": check_exin, "lock": check_lock, "well": check_well, "pos": check_pos}
    if mode not in table:
        raise SystemExit(USAGE)
    ok = table[mode](args)
    print(("PASS" if ok else "FAIL") + f": saltledger {mode} {args[0]}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
