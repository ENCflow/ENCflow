#!/usr/bin/env python3
"""wqsalt の検定(Python 標準ライブラリのみ)。

  Check_wqsalt.py mix RESDIR NX NY DX D T1 N1 T2 N2
      静水の中の物質の広がり(水平の混合係数 wq_diff): 分布 C の番号 N1(時刻 T1)から N2(時刻 T2)の間に、
      x・y 方向の分散が 2·D·(T2 − T1) ずつ増え、共分散が増えず、質量が変わらないこと。
  Check_wqsalt.py uniform RESDIR NX NY C0 N [N ...]
      揺れる水の中で、一様な濃度 C0 が一様のままであること(分布 C の番号 N。水のあるセルの最大のずれ)。
  Check_wqsalt.py wall RESDIR NX NY DX IRIDGE N
      乾いた尾根(列 IRIDGE。1 始まり)の東側の濃度が厳密に 0 で、西側が一様に近づき、質量が台帳と合うこと。
  Check_wqsalt.py vwall RESDIR NX NY DX I0 I1 J0 J1 N
      仮想壁面(河道の堤防・海岸堤防・水田の畦畔)で囲った領域(列 I0〜I1・行 J0〜J1。1 始まり)の外の
      濃度が厳密に 0 で、中が一様に近づき、質量が台帳と合うこと。
  Check_wqsalt.py gv RESDIR NX NY DX N
      水の入る面積の割合(家屋の空隙率 × 河道の平面積率。計算が出力する分布 A0000)の違うセルの間の
      混合: 分布 N で濃度が一様で、その値が投入量 ÷ 水の体積(Σ 割合 × 水深 × セル面積)に合い、
      質量が台帳と合うこと。
  Check_wqsalt.py river RESDIR NX NY DX D T1 N1 T2 N2 NRIV
      川幅がセルより狭い川の中の混合: 水のあるセルがつながった NRIV 本の川(1 セル幅。北から順)のそれぞれで、
      分布 C の番号 N1(時刻 T1)から N2(時刻 T2)の間に、川に沿った分散(セルの質量で重み付け。距離はリンクの
      長さの和)が 2·D·(T2 − T1) 増え、質量が変わらないこと。乾いた地面の濃度が厳密に 0 で、分布の質量と台帳が
      投入量と合うこと。
  Check_wqsalt.py sat RESDIR AREA H0 C0 CSAT E DT DD
      蒸発による濃縮と析出(wq_csat): 記録時刻ごとに、水柱の物質 = min(初期量, 溶解度 × その
      ステップの蒸発の前の水深)、析出物 = 残り。AREA は有効セルの面積 (m2)、E は蒸発の速さ (m/s)。
  Check_wqsalt.py dis RESDIR NX NY N CSAT H0 BWEST BEAST
      析出物の瞬時の溶解: 分布 N で、西半分・東半分の濃度と残った析出物(初期の析出物 kg/m2)。
  Check_wqsalt.py disk RESDIR CSAT H0 KDIS BWEST BEAST DTREC
      溶解の速さ(wq_kdis [m/s])つきの溶解: プローブ 1(西)・2(東)の濃度の時系列が
      C = CSAT (1 − exp(−k t / H0)) に合い、東は析出物が尽きた濃度で止まること。DTREC は記録の間隔 (s)。
  Check_wqsalt.py inf RESDIR NX NY N CSAT RAIN BWEST BEAST R DPUMP NSTEP IW JW IE JE
      浸透水による析出物の溶解と、地下水と一緒に動く濃度の上限: 分布 N で、地下の質量プール Cg と
      残った析出物 B、井戸のセル(西 IW,JW・東 IE,JE。1 始まり)が運び出した量。RAIN は浸透した
      雨の総量の名目値 (m。実際の値は井戸のないセルの地下貯留から読み、名目値の 3 % 以内を確かめる)、
      DPUMP は井戸が 1 セルから汲んだ水の総量 (m)、NSTEP はそのステップ数。
  Check_wqsalt.py sea RESDIR NX NY CSEA N [N ...]
      海から入る水の濃度(wq_sea_conc): 分布 N で、水のある陸のセルと海セルの濃度が CSEA。台帳は
      海から入った量 − 海へ出た量 = 地表の質量(記録の全行)で、出入りの両方が起きていること。
  Check_wqsalt.py c0map RESDIR NX NY IRIDGE CW CE N [N ...]
      初期濃度の分布(fn_wq_c0): 分布 N で、尾根(列 IRIDGE)の西の濃度が CW、東が CE。
  Check_wqsalt.py evts RESDIR AREA H0 TOTAL
      可能蒸発散の時系列(f_evmodel = 5): 最後の累積蒸発量が TOTAL (m) × AREA、半分の時刻で半分
      (周期強制の折り返し)、Log.txt の貯留高が H0 − TOTAL。
"""
import csv
import struct
import sys

# 使い方の表示(端末に出す文は英語。developer.md §34.2)。冒頭の docstring は日本語の説明として残す
USAGE = """Check_wqsalt.py: checks of wqsalt (Python standard library only)

  Check_wqsalt.py mix RESDIR NX NY DX D T1 N1 T2 N2
      spreading in still water (horizontal mixing coefficient wq_diff): from map N1 (time T1) to map N2 (time T2)
      the x and y variances grow by 2*D*(T2 - T1), the covariance does not grow and the mass does not change
  Check_wqsalt.py uniform RESDIR NX NY C0 N [N ...]
      a uniform concentration C0 stays uniform in moving water (largest deviation over the wet cells of map N)
  Check_wqsalt.py wall RESDIR NX NY DX IRIDGE N
      east of a dry ridge (column IRIDGE, 1-based) the concentration is exactly 0, the west side approaches a uniform
      value, and the mass matches the ledger
  Check_wqsalt.py vwall RESDIR NX NY DX I0 I1 J0 J1 N
      outside the region enclosed by virtual walls (levees, seawalls, paddy bunds; columns I0-I1, rows J0-J1,
      1-based) the concentration is exactly 0, the region approaches a uniform value, and the mass matches the ledger
  Check_wqsalt.py gv RESDIR NX NY DX N
      mixing between cells of different wetted area fractions (output map A0000): in map N the concentration is
      uniform and equals the load / water volume, and the mass matches the ledger
  Check_wqsalt.py river RESDIR NX NY DX D T1 N1 T2 N2 NRIV
      mixing in rivers narrower than the cell: in each of the NRIV one-cell-wide rivers (connected wet cells, from the
      north) the variance along the river (distance along the links, cells weighted by mass) grows by 2*D*(T2 - T1)
      from map N1 to N2 and the mass does not change; the concentration on the dry land is exactly 0, and the mass of
      the map and the ledger match the input
  Check_wqsalt.py sat RESDIR AREA H0 C0 CSAT E DT DD
      concentration and precipitation by evaporation (wq_csat). AREA = area of the active cells (m2),
      E = evaporation rate (m/s)
  Check_wqsalt.py dis RESDIR NX NY N CSAT H0 BWEST BEAST
      instant dissolution of the precipitate: concentration and remaining precipitate of the west and east halves
      in map N (BWEST, BEAST = initial precipitate, kg/m2)
  Check_wqsalt.py disk RESDIR CSAT H0 KDIS BWEST BEAST DTREC
      dissolution at a finite rate (wq_kdis, m/s): the probe series follow C = CSAT (1 - exp(-k t / H0)), and the
      east probe stops when its precipitate is used up. DTREC = record interval (s)
  Check_wqsalt.py inf RESDIR NX NY N CSAT RAIN BWEST BEAST R DPUMP NSTEP IW JW IE JE
      dissolution by infiltrating water and the concentration cap of the water moving with the groundwater:
      subsurface mass pool, remaining precipitate and the amount removed by the well cells (west IW,JW and east
      IE,JE, 1-based) in map N. RAIN = nominal infiltrated rain (m), DPUMP = water pumped per well cell (m),
      NSTEP = number of pumping steps
  Check_wqsalt.py sea RESDIR NX NY CSEA N [N ...]
      concentration of the water entering from the sea (wq_sea_conc): CSEA in the wet land cells and the sea cells
      of map N, and in every row of the ledger inflow from the sea - outflow to the sea = surface mass, with both
      inflow and outflow occurring
  Check_wqsalt.py c0map RESDIR NX NY IRIDGE CW CE N [N ...]
      initial concentration map (fn_wq_c0): CW west of the ridge (column IRIDGE) and CE east of it in map N
  Check_wqsalt.py evts RESDIR AREA H0 TOTAL
      time series of potential evapotranspiration (f_evmodel = 5): the last cumulative evaporation is
      TOTAL (m) x AREA, half of it at half time, and the storage height in Log.txt is H0 - TOTAL
"""

TOL_VAR = 1.0e-5      # 分散の増分の相対誤差(分布は float32 で出力)
TOL_MASS = 1.0e-6     # 質量の相対誤差


def read_bil(path, nx, ny):
    """bil(float32・リトルエンディアン・ヘッダなし・先頭行が北端)を行のリストで返す"""
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) != 4 * nx * ny:
        raise SystemExit(f"FAIL: the size of {path} does not match {nx} x {ny} float32")
    v = struct.unpack("<%df" % (nx * ny), raw)
    return [v[j * nx:(j + 1) * nx] for j in range(ny)]


def read_csv(path):
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    head = [h.strip() for h in rows[0]]
    data = [[float(x) for x in r[:len(head)]] for r in rows[1:] if r]
    return head, data


def moments(c, dx):
    """分布 c(行のリスト)の質量(Σc)、重心、x・y の分散と共分散(セル中心の座標 [m])"""
    m = sx = sy = 0.0
    for j, row in enumerate(c):
        for i, v in enumerate(row):
            m += v
            sx += v * i
            sy += v * j
    xc, yc = sx / m, sy / m
    vxx = vyy = vxy = 0.0
    for j, row in enumerate(c):
        for i, v in enumerate(row):
            vxx += v * (i - xc) ** 2
            vyy += v * (j - yc) ** 2
            vxy += v * (i - xc) * (j - yc)
    return m, xc, yc, vxx / m * dx * dx, vyy / m * dx * dx, vxy / m * dx * dx


def check_mix(args):
    res, nx, ny, dx, d, t1, n1, t2, n2 = (args[0], int(args[1]), int(args[2]), float(args[3]), float(args[4]),
                                           float(args[5]), int(args[6]), float(args[7]), int(args[8]))
    a = moments(read_bil(f"{res}/C{n1:04d}.bil", nx, ny), dx)
    b = moments(read_bil(f"{res}/C{n2:04d}.bil", nx, ny), dx)
    want = 2.0 * d * (t2 - t1)
    ok = True
    for name, k in (("x", 3), ("y", 4)):
        got = b[k] - a[k]
        err = abs(got - want) / want
        flag = "ok  " if err <= TOL_VAR else "FAIL"
        ok = ok and err <= TOL_VAR
        print(f"  {flag} increment of the variance in {name} {got:.6f} m2 (theory 2·D·Δt = {want:.6f}; relative difference {err:.1e})")
    cov = abs(b[5] - a[5]) / want
    flag = "ok  " if cov <= TOL_VAR else "FAIL"
    ok = ok and cov <= TOL_VAR
    print(f"  {flag} increment of the covariance / theoretical increment of the variance = {cov:.1e} (0 if isotropic)")
    dm = abs(b[0] - a[0]) / a[0]
    flag = "ok  " if dm <= TOL_MASS else "FAIL"
    ok = ok and dm <= TOL_MASS
    print(f"  {flag} relative change of the mass of the map {dm:.1e}")
    head, data = read_csv(f"{res}/wq.csv")
    ms = [r[head.index("mass_surface_g")] for r in data]
    inp = data[-1][head.index("in_point_g")]
    dl = abs(ms[-1] - inp) / inp
    flag = "ok  " if dl <= 1.0e-12 else "FAIL"
    ok = ok and dl <= 1.0e-12
    print(f"  {flag} ledger: surface mass {ms[-1]:.7e} g = input {inp:.7e} g (relative difference {dl:.1e})")
    return ok


def river_moments(c, h, a, cells, dx):
    """川のセル(西から順の (i, j))に沿った、質量 C·a·h·A の和 [g] と、リンクの長さで測った分散 [m2]"""
    s, dist = [], 0.0
    for n, (i, j) in enumerate(cells):
        if n > 0:
            dist += dx * ((i - cells[n - 1][0]) ** 2 + (j - cells[n - 1][1]) ** 2) ** 0.5
        s.append((c[j][i] * a[j][i] * h[j][i] * dx * dx, dist))
    m = sum(v for v, _ in s)
    xc = sum(v * x for v, x in s) / m
    return m, sum(v * (x - xc) ** 2 for v, x in s) / m


def rivers(h):
    """水のあるセルを、8 近傍でつながった 1 セル幅の川に分けて、北から順に、それぞれ西の端から順に並べる"""
    wet = {(i, j) for j, row in enumerate(h) for i, v in enumerate(row) if v > 0.01}
    near = lambda q: [(q[0] + di, q[1] + dj) for dj in (-1, 0, 1) for di in (-1, 0, 1)
                      if (di or dj) and (q[0] + di, q[1] + dj) in wet]
    ends = sorted(q for q in wet if len(near(q)) == 1)
    out = []
    while ends:
        line = [ends[0]]
        while True:
            nxt = [q for q in near(line[-1]) if q not in line]
            if not nxt:
                break
            line.append(nxt[0])
        ends = [q for q in ends if q not in line]
        out.append(line)
    if sum(len(q) for q in out) != len(wet):
        raise SystemExit("rivers: the wet cells are not separate one-cell-wide rivers")
    return sorted(out, key=lambda q: min(j for _, j in q))


def check_river(args):
    res, nx, ny, dx, d, t1, n1, t2, n2, nriv = (
        args[0], int(args[1]), int(args[2]), float(args[3]), float(args[4]), float(args[5]), int(args[6]),
        float(args[7]), int(args[8]), int(args[9]))
    a, b = (read_bil(f"{res}/C{n:04d}.bil", nx, ny) for n in (n1, n2))
    h, frac = read_bil(f"{res}/H{n2:04d}.bil", nx, ny), read_bil(f"{res}/A0000.bil", nx, ny)
    want = 2.0 * d * (t2 - t1)
    lines = rivers(h)
    ok = len(lines) == nriv
    print(f"  {'ok  ' if ok else 'FAIL'} number of rivers {len(lines)} (expected {nriv})")
    total = 0.0
    for n, cells in enumerate(lines):
        name = f"river {n + 1}"
        (m1, v1), (m2, v2) = (river_moments(c, h, frac, cells, dx) for c in (a, b))
        total += m2
        err = abs(v2 - v1 - want) / want
        good = err <= TOL_VAR
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} {name} ({len(cells)} cells): increment of the variance along the river "
              f"{v2 - v1:.6f} m2 (theory 2·D·Δt = {want:.6f}; relative difference {err:.1e})")
        dm = abs(m2 - m1) / m1
        good = dm <= TOL_MASS
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} {name}: relative change of the mass of the map {dm:.1e}")
    dry = max(abs(b[j][i]) for j in range(ny) for i in range(nx) if h[j][i] <= 0.01)
    good = dry == 0.0
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} max concentration on the dry land {dry:.3e} mg/L (exactly 0)")
    head, data = read_csv(f"{res}/wq.csv")
    ms, inp = data[-1][head.index("mass_surface_g")], data[-1][head.index("in_point_g")]
    dl = abs(ms - inp) / inp
    good = dl <= 1.0e-12
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} ledger: surface mass {ms:.7e} g = input {inp:.7e} g (relative difference {dl:.1e})")
    dl = abs(total - inp) / inp
    good = dl <= TOL_MASS
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} mass of the rivers in the map {total:.7e} g = input (relative difference {dl:.1e})")
    return ok


def check_uniform(args):
    res, nx, ny, c0 = args[0], int(args[1]), int(args[2]), float(args[3])
    ok = True
    for n in [int(a) for a in args[4:]]:
        c = read_bil(f"{res}/C{n:04d}.bil", nx, ny)
        h = read_bil(f"{res}/H{n:04d}.bil", nx, ny)
        dev = max(abs(c[j][i] - c0) for j in range(ny) for i in range(nx) if h[j][i] > 0.01)
        hmin = min(min(r) for r in h)
        hmax = max(max(r) for r in h)
        good = dev <= 1.0e-5 * c0
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} map {n}: max deviation of the concentration {dev:.2e} mg/L"
              f" (depth {hmin:.3f}-{hmax:.3f} m)")
    return ok


def check_wall(args):
    res, nx, ny, dx, ir, n = args[0], int(args[1]), int(args[2]), float(args[3]), int(args[4]), int(args[5])
    c = read_bil(f"{res}/C{n:04d}.bil", nx, ny)
    h = read_bil(f"{res}/H{n:04d}.bil", nx, ny)
    east = max(abs(c[j][i]) for j in range(ny) for i in range(ir, nx))
    west = [c[j][i] for j in range(ny) for i in range(ir - 1)]
    mass = sum(c[j][i] * h[j][i] for j in range(ny) for i in range(nx)) * dx * dx
    head, data = read_csv(f"{res}/wq.csv")
    inp = data[-1][head.index("in_point_g")]
    ok = True
    good = east == 0.0
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} max concentration east of the ridge {east:.3e} mg/L (exactly 0)")
    spread = (max(west) - min(west)) / (sum(west) / len(west))
    good = spread <= 0.05
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} range / mean of the concentration in the west = {spread:.3f} (approaches uniform; at most 0.05)")
    err = abs(mass - inp) / inp
    good = err <= TOL_MASS
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} mass of the map {mass:.6e} g = input {inp:.6e} g (relative difference {err:.1e})")
    return ok


def check_vwall(args):
    res, nx, ny, dx = args[0], int(args[1]), int(args[2]), float(args[3])
    i0, i1, j0, j1, n = (int(v) for v in args[4:9])
    c = read_bil(f"{res}/C{n:04d}.bil", nx, ny)
    h = read_bil(f"{res}/H{n:04d}.bil", nx, ny)
    inside = [(i, j) for j in range(j0 - 1, j1) for i in range(i0 - 1, i1)]
    ins = set(inside)
    out = max(abs(c[j][i]) for j in range(ny) for i in range(nx) if (i, j) not in ins)
    reg = [c[j][i] for i, j in inside]
    mass = sum(c[j][i] * h[j][i] for j in range(ny) for i in range(nx)) * dx * dx
    head, data = read_csv(f"{res}/wq.csv")
    inp = data[-1][head.index("in_point_g")]
    ok = True
    good = out == 0.0
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} max concentration outside the walls {out:.3e} mg/L (exactly 0)")
    spread = (max(reg) - min(reg)) / (sum(reg) / len(reg))
    good = spread <= 0.05
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} range / mean of the concentration inside = {spread:.3f} (approaches uniform; at most 0.05)")
    err = abs(mass - inp) / inp
    good = err <= TOL_MASS
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} mass of the map {mass:.6e} g = input {inp:.6e} g (relative difference {err:.1e})")
    return ok


def check_gv(args):
    res, nx, ny, dx, n = args[0], int(args[1]), int(args[2]), float(args[3]), int(args[4])
    c = read_bil(f"{res}/C{n:04d}.bil", nx, ny)
    h = read_bil(f"{res}/H{n:04d}.bil", nx, ny)
    gv = read_bil(f"{res}/A0000.bil", nx, ny)
    amin = min(min(r) for r in gv)
    vol = sum(gv[j][i] * h[j][i] for j in range(ny) for i in range(nx)) * dx * dx
    mass = sum(c[j][i] * gv[j][i] * h[j][i] for j in range(ny) for i in range(nx)) * dx * dx
    head, data = read_csv(f"{res}/wq.csv")
    inp = data[-1][head.index("in_point_g")]
    msur = data[-1][head.index("mass_surface_g")]
    flat = [v for row in c for v in row]
    mean = sum(flat) / len(flat)
    ok = True
    spread = (max(flat) - min(flat)) / mean
    good = spread <= 1.0e-5
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} range / mean of the concentration = {spread:.1e} (uniform whatever the fraction of the area open to water, {amin:.2f}-1; at most 1e-5)")
    want = inp / vol
    err = abs(mean - want) / want
    good = err <= 1.0e-5
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} concentration {mean:.6f} mg/L = input {inp:.1f} g ÷ water volume {vol:.1f} m3 = {want:.6f}"
          f" (relative difference {err:.1e})")
    err = abs(msur - inp) / inp
    good = err <= 1.0e-12
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} ledger: surface mass {msur:.7e} g = input {inp:.7e} g (relative difference {err:.1e})")
    err = abs(mass - inp) / inp
    good = err <= TOL_MASS
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} mass of the map {mass:.6e} g = input (relative difference {err:.1e})")
    return ok


def read_probe(path):
    """プローブ CSV(# の行は見出し)。列名 → 値のリストの辞書を返す"""
    names, cols = None, None
    with open(path) as f:
        for line in f:
            if line.startswith("#"):
                if "t(hour)" in line:
                    names = [n.strip() for n in line.lstrip("#").split(",")]
                    cols = {n: [] for n in names}
                continue
            v = [float(x) for x in line.split(",")]
            for n, x in zip(names, v):
                cols[n].append(x)
    return cols


def check_sat(args):
    res = args[0]
    area, h0, c0, csat, e, dt, dd = [float(a) for a in args[1:8]]
    head, data = read_csv(f"{res}/wq.csv")
    it, im, ip = head.index("time_s"), head.index("mass_surface_g"), head.index("mass_pool_g")
    ipr, idi = head.index("precip_g"), head.index("dissol_g")
    m0 = c0 * h0 * area
    worst = wclose = wled = 0.0
    nsat = ndry = 0
    for r in data:
        t = r[it]
        hb = h0 - e * max(t - dt, 0.0)           # そのステップの蒸発の前の水深
        want = min(m0, csat * hb * area) if hb > dd else 0.0
        if t == 0.0:
            want = m0
        worst = max(worst, abs(r[im] - want) / m0)
        wclose = max(wclose, abs(r[im] + r[ip] - m0) / m0)
        wled = max(wled, abs(r[ipr] - r[idi] - r[ip]) / m0)
        nsat += 0.0 < want < m0
        ndry += want == 0.0
    ok = True
    for name, v, tol in (("mass in the water column matches min(initial amount, solubility × depth before evaporation)", worst, 3.0e-7),
                         ("water column + precipitate = initial amount", wclose, 3.0e-7),
                         ("precipitation − dissolution = current precipitate", wled, 3.0e-7)):
        good = v <= tol
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} {name} (max difference relative to the initial amount {v:.1e})")
    good = nsat >= 5 and ndry >= 3
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} of {len(data)} recorded rows, {nsat} during precipitation and {ndry} after drying up")
    return ok


def check_dis(args):
    res, nx, ny, n = args[0], int(args[1]), int(args[2]), int(args[3])
    csat, h0, bw, be = [float(a) for a in args[4:8]]
    c = read_bil(f"{res}/C{n:04d}.bil", nx, ny)
    b = read_bil(f"{res}/B{n:04d}.bil", nx, ny)          # kg/ha
    ok = True
    for name, cols, b0 in (("west", range(0, nx // 2), bw), ("east", range(nx // 2, nx), be)):
        cw = min(csat, b0 * 1000.0 / h0)                 # 濃度 (mg/L = g/m3)
        bwant = (b0 - cw * h0 / 1000.0) * 1.0e4          # 残った析出物 (kg/ha)
        ec = max(abs(c[j][i] - cw) for j in range(ny) for i in cols) / csat
        eb = max(abs(b[j][i] - bwant) for j in range(ny) for i in cols) / (bw * 1.0e4)
        good = ec <= 1.0e-6 and eb <= 1.0e-6
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} {name} half: concentration {cw/1000:.1f} g/L (difference {ec:.1e}), "
              f"remaining precipitate {bwant/1e4:.1f} kg/m2 (difference {eb:.1e})")
    head, data = read_csv(f"{res}/wq.csv")
    r = data[-1]
    tot = r[head.index("mass_surface_g")] + r[head.index("mass_pool_g")]
    m0 = (bw + be) / 2.0 * 1000.0 * nx * ny * 100.0
    good = abs(tot - m0) / m0 <= 3.0e-7
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} ledger: water column + precipitate = initial precipitate (relative difference {abs(tot - m0) / m0:.1e})")
    return ok


def check_disk(args):
    import math
    res = args[0]
    csat, h0, k, bw, be, dtr = [float(a) for a in args[1:7]]
    ok = True
    for num, name, b0 in ((1, "west", bw), (2, "east", be)):
        p = read_probe(f"{res}/probes/probe{num:04d}.csv")
        cend = min(csat, b0 * 1000.0 / h0)
        worst = 0.0
        nrise = nflat = 0
        for tm, c in zip(p["t(min)"], p["C(mg/L)"]):
            t = round(tm * 60.0 / dtr) * dtr          # 記録の時刻(印字は 5 桁なので間隔の整数倍に戻す)
            want = min(csat * (1.0 - math.exp(-k * t / h0)), cend)
            worst = max(worst, abs(c - want) / csat)
            nrise += want < cend * (1.0 - 1.0e-9)
            nflat += want >= cend * (1.0 - 1.0e-9)
        good = worst <= 1.0e-9 and nrise >= 3 and (nflat >= 3 or cend >= csat)
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} {name} probe: C = Csat (1 − exp(−k t / h)) capped at {cend/1000:.0f} g/L"
              f" (max difference relative to Csat {worst:.1e}; {nrise} points rising, {nflat} points capped)")
    return ok


def check_inf(args):
    res, nx, ny, n = args[0], int(args[1]), int(args[2]), int(args[3])
    csat, rain, bw, be, rr, dpump = [float(a) for a in args[4:10]]
    nstep, iw, jw, ie, je = [int(a) for a in args[10:15]]
    cg = read_bil(f"{res}/Cg{n:04d}.bil", nx, ny)        # g/m2
    hg = read_bil(f"{res}/Hg{n:04d}.bil", nx, ny)        # m
    b = read_bil(f"{res}/B{n:04d}.bil", nx, ny)          # kg/ha
    ok = True
    nominal = rain
    rain = hg[0][0]                                      # 浸透した雨の総量 = 井戸のないセルの地下貯留
    good = abs(rain - nominal) / nominal <= 0.03
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} total infiltrated rain {rain*1000:.3f} mm (within 3 % of the nominal {nominal*1000:.1f} mm)")
    cap = csat * rain                                    # 浸透水が溶かせる上限 (g/m2)
    removed = 0.0
    for name, cols, b0, (ip, jp) in (("west", range(0, nx // 2), bw, (iw, jw)),
                                     ("east", range(nx // 2, nx), be, (ie, je))):
        m_in = min(b0 * 1000.0, cap)                     # 地下へ入った量 (g/m2)
        # 井戸のセル: 汲む水は min(cg/hg, Csat)/R の濃度を運ぶ(ステップごとに同じ式で進める)
        m, w = m_in, rain
        fx = dpump / nstep
        for _ in range(nstep):
            m -= min(m / w, csat) / rr * fx
            w -= fx
        removed += (m_in - m) * 100.0
        e1 = e2 = e3 = 0.0
        for j in range(ny):
            for i in cols:
                pumped = (i + 1, j + 1) == (ip, jp)
                e1 = max(e1, abs(cg[j][i] - (m if pumped else m_in)) / cap)
                e2 = max(e2, abs(hg[j][i] - (rain - dpump if pumped else rain)) / rain)
                e3 = max(e3, abs(b[j][i] / 10.0 - (b0 * 1000.0 - m_in)) / (bw * 1000.0))
        good = max(e1, e2, e3) <= 2.0e-6
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} {name} half: substance entering the subsurface {m_in/1000:.2f} kg/m2, substance left in the well cell "
              f"{m/1000:.4f} kg/m2, remaining precipitate {(b0 * 1000.0 - m_in)/1000:.1f} kg/m2"
              f" (max difference: Cg {e1:.1e}, Hg {e2:.1e}, B {e3:.1e})")
    head, data = read_csv(f"{res}/wq.csv")
    r = data[-1]
    out = r[head.index("out_intake_g")]
    good = abs(out - removed) / removed <= 3.0e-7
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} ledger: amount carried out by the wells {out:.7e} g = formula {removed:.7e} g"
          f" (relative difference {abs(out - removed) / removed:.1e})")
    m0 = (bw + be) / 2.0 * 1000.0 * nx * ny * 100.0
    tot = r[head.index("mass_surface_g")] + r[head.index("mass_pool_g")] + r[head.index("mass_gw_g")] + out
    good = abs(tot - m0) / m0 <= 3.0e-7
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} ledger: water column + precipitate + subsurface + wells = initial precipitate (relative difference {abs(tot - m0) / m0:.1e})")
    dis, tog = r[head.index("dissol_g")], r[head.index("to_gw_g")]
    good = abs(dis - tog) / tog <= 3.0e-7
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} ledger: dissolution = infiltration (what infiltrating water dissolves is counted in both; relative difference {abs(dis - tog) / tog:.1e})")
    return ok


def check_sea(args):
    res, nx, ny, csea = args[0], int(args[1]), int(args[2]), float(args[3])
    ok = True
    for n in [int(a) for a in args[4:]]:
        c = read_bil(f"{res}/C{n:04d}.bil", nx, ny)
        h = read_bil(f"{res}/H{n:04d}.bil", nx, ny)
        land = [abs(c[j][i] - csea) for j in range(ny) for i in range(1, nx) if h[j][i] > 0.01]
        sea = max(abs(c[j][0] - csea) for j in range(ny))
        good = len(land) > 0 and max(land) <= 1.0e-5 * csea and sea <= 1.0e-5 * csea
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} map {n}: max deviation of the concentration in the {len(land)} wet land cells "
              f"{max(land) if land else float('nan'):.2e} mg/L, deviation in the sea cells {sea:.2e} mg/L")
    head, data = read_csv(f"{res}/wq.csv")
    ii, io, im = head.index("in_sea_g"), head.index("out_sea_g"), head.index("mass_surface_g")
    scale = max(r[ii] for r in data)
    worst = max(abs(r[ii] - r[io] - r[im]) for r in data) / scale
    good = worst <= 3.0e-7
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} ledger: in from the sea − out to the sea = surface mass (max difference / inflow = {worst:.1e})")
    r = data[-1]
    good = r[ii] > 0.0 and r[io] > 0.05 * r[ii]
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} in from the sea {r[ii]:.4e} g, out to the sea {r[io]:.4e} g (both on the flood and on the ebb)")
    return ok


def check_c0map(args):
    res, nx, ny, ir, cw, ce = args[0], int(args[1]), int(args[2]), int(args[3]), float(args[4]), float(args[5])
    ok = True
    for n in [int(a) for a in args[6:]]:
        c = read_bil(f"{res}/C{n:04d}.bil", nx, ny)
        dw = max(abs(c[j][i] - cw) for j in range(ny) for i in range(ir - 1))
        de = max(abs(c[j][i] - ce) for j in range(ny) for i in range(ir, nx))
        good = dw <= 1.0e-5 * cw and de <= 1.0e-5 * ce
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} map {n}: west of the ridge {cw:g} mg/L (deviation {dw:.1e}), east {ce:g} mg/L (deviation {de:.1e})")
    return ok


def check_evts(args):
    res, area, h0, total = args[0], float(args[1]), float(args[2]), float(args[3])
    head, data = read_csv(f"{res}/evap.csv")
    it, iv = head.index("time_s"), head.index("ev_total_m3")
    tend = data[-1][it]
    ok = True
    for frac in (0.5, 1.0):
        r = min(data, key=lambda x: abs(x[it] - frac * tend))
        want = frac * total * area
        err = abs(r[iv] - want) / (total * area)
        good = err <= 3.0e-7
        ok = ok and good
        print(f"  {'ok  ' if good else 'FAIL'} cumulative evaporation at t = {r[it]:.0f} s {r[iv]:.7e} m3 (formula {want:.7e}; difference {err:.1e})")
    s_last = None
    with open(f"{res}/Log.txt") as f:
        for line in f:
            p = line.split()
            if len(p) >= 3 and p[0].count(":") == 2 and p[1].endswith("%"):
                s_last = float(p[2])
    err = abs(s_last - (h0 - total))
    good = err <= 1.0e-12
    ok = ok and good
    print(f"  {'ok  ' if good else 'FAIL'} last storage height in Log.txt {s_last:.14f} m (initial {h0} m − {total} m; difference {err:.1e})")
    return ok


def main():
    if len(sys.argv) < 2:
        raise SystemExit(USAGE)
    mode, args = sys.argv[1], sys.argv[2:]
    table = {"mix": check_mix, "uniform": check_uniform, "wall": check_wall, "vwall": check_vwall, "gv": check_gv,
             "river": check_river,
             "sat": check_sat, "dis": check_dis, "disk": check_disk, "inf": check_inf,
             "sea": check_sea, "c0map": check_c0map, "evts": check_evts}
    if mode not in table:
        raise SystemExit(USAGE)
    ok = table[mode](args)
    print(("PASS" if ok else "FAIL") + f": wqsalt {mode}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
