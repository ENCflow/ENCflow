#!/usr/bin/env python3
# =====================================================================
# meteo: 気温・可能蒸発散・雨と雪の分離・融雪の reference 非依存検定
#   python3 Check_meteo.py [TAG ...]   (TAG = e2 e3 e4 sm sl。省略時は全部)
#
#   ENCflow と同じ式と同じ手順(時刻はステップの終わり、可能蒸発散は暦日の先頭の気温で
#   日に 1 回、雨は dt_prupdate ごとの更新、気温の地図は dt_tempmap_c ごと)を Python で解き、
#   計算の出力と比べる。式は docs/users_guide/forcing_models.md にある。
#   e2・e3・e4: 開いた水面からの蒸発(平らな閉領域・深い水)
#     (1) evap.csv の pet_ref が、評価した式の値に、印字の最終桁の半分(5e-5 mm/day)に計算の丸め 1e-9 を
#         足した幅の内で合う
#     (2) evap.csv の ev_surface_m3 が、可能蒸発散 × 時間 × 面積の積算に、相対 1e-7(印字 8 桁)の内で合う
#     (3) Log.txt の S(平均水深)が、初期水深から積算の蒸発を引いた値に 1e-11 m の内で合う
#   sm・sl: 積雪水量の分布と水の総量
#     (4) Sw の分布(bil。単精度)が、セルごとの積雪水量の計算に、相対 2e-7 と 1e-6 mm の和の内で合う
#     (5) Log.txt の S_total − S_surf − S_grnd(平均の積雪水量)が、計算に 1e-12 m の内で合う
#     (6) Log.txt の S_total が、初期の積雪 + 降水の積算 − 蒸発散の総量 / 面積 に合う
#         (許容は 1e-12 m と蒸発散の総量の相対 1e-7 の和)
#   sm: (1) も見る(地図の領域のセルの平均気温 + オフセットで評価する)
# 関数(nml・Case・evap_expect・snow_expect・read_*)は Fig.py も使う。標準ライブラリだけを使う(CI のランナーに
# numpy がないため。developer.md §10)。分布は行の並び a[j][i](j = 0 が 1 行目)で持ち、領域の和は行ごとの和を
# 足す(ENCflow の par_sum_rows と同じ順)
# =====================================================================
import csv
import datetime as dtm
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TAGS = ('e2', 'e3', 'e4', 'sm', 'sl')
SECDAY = 86400.0
MMDAY2MS = 1.0e-3 / 86400.0        # mm/day -> m/s(m_evap と同じ)
PI = math.acos(-1.0)
TABS0 = -273.15

TOL_PET = 5.0e-5 + 1.0e-9          # (1) pet_ref の印字(f0.4)の最終桁の半分 + 計算の丸め
TOL_VOL = 1.0e-7                   # (2) 体積の印字(es15.7 = 8 桁)の相対
TOL_S = 1.0e-11                    # (3) 平均水深 (m)
TOL_SW_REL, TOL_SW_ABS = 2.0e-7, 1.0e-6   # (4) 積雪水量の分布 (mm。単精度の bil)
TOL_SWE = 1.0e-12                  # (5) 平均の積雪水量 (m)
TOL_BAL = 1.0e-12                  # (6) 水の総量 (m)

rc = 0


def ng(msg):
    global rc
    print("  NG:", msg)
    rc = 1


# ---------------------------------------------------------------------
# 設定の読み込み
# ---------------------------------------------------------------------
def nml(path):
    """param の namelist → {グループ: {名前: 値}}。値は文字列の並び(カンマ区切り)。
    name(:,k) = a, b の形は {名前: {k: [a, b]}} にまとめる"""
    out, grp = {}, None
    for line in open(os.path.join(HERE, path), encoding='utf-8'):
        s = line.split('!')[0].strip()
        if not s:
            continue
        if s.startswith('&'):
            grp = s[1:].strip()
            out[grp] = {}
        elif s == '/':
            grp = None
        elif grp and '=' in s:
            k, v = s.split('=', 1)
            k = k.strip()
            vals = [x.strip().strip('\'"') for x in v.split(',') if x.strip()]
            if '(' in k:
                name, idx = k.split('(', 1)
                col = int(idx.rstrip(')').split(',')[-1])
                out[grp].setdefault(name.strip(), {})[col] = vals
            else:
                out[grp][k] = vals
    return out


def duration(s):
    """'366d'・'12h'・'4d' など → 秒(str2sec と同じ単位)"""
    s = s.strip()
    num = s.rstrip('abcdefghijklmnopqrstuvwxyz ')
    unit = s[len(num):].strip()
    mult = {'d': SECDAY, 'day': SECDAY, 'h': 3600.0, 'hour': 3600.0, 'm': 60.0, 'min': 60.0,
            's': 1.0, 'sec': 1.0, '': 1.0}[unit]
    return float(num) * mult


def series(tab, scale):
    """{k: [時刻, 値]} → (時刻×scale の並び, 値の並び)。k の順"""
    ks = sorted(tab)
    return ([float(tab[k][0]) * scale for k in ks], [float(tab[k][1]) for k in ks])


def interp(ser, t):
    """interp_series(m_boundary)と同じ: 線形補間・両端は端の値を保つ(同じ演算順)"""
    ts, vs = ser
    if t <= ts[0]:
        return vs[0]
    if t > ts[-1]:
        return vs[-1]
    for k in range(1, len(ts)):
        if t < ts[k]:
            return vs[k - 1] + (t - ts[k - 1]) / (ts[k] - ts[k - 1]) * (vs[k] - vs[k - 1])
    return vs[-1]


def full(nx, ny, v):
    """値 v の分布 a[j][i]"""
    return [[v] * nx for _ in range(ny)]


def total(a):
    """分布の和(行ごとの和を足す)"""
    s = 0.0
    for row in a:
        r = 0.0
        for v in row:
            r = r + v
        s = s + r
    return s


def mean(a):
    """分布の平均"""
    return total(a) / float(len(a) * len(a[0]))


def read_matrix(path, nx, ny):
    """テキストの行列(1 行目が j = 1)→ a[j-1][i-1]"""
    rows = [[float(x) for x in line.split()] for line in open(path, encoding='utf-8') if line.strip()]
    a = rows[:ny]
    assert len(a) == ny and all(len(r) == nx for r in a), path
    return a


class Case:
    """1 つの構成の設定(ENCflow の init と同じ換算)"""

    def __init__(self, tag):
        self.tag = tag
        self.param = f'param_{tag}.txt'
        p = nml(self.param)
        sp, gi = p['list_sysparam'], p['list_geoinfo']
        self.dt = float(sp['dt'][0])
        self.tt = duration(sp['tt_c'][0])
        self.nt = int(round(self.tt / self.dt))
        self.idt_disp = int(round(duration(sp['dt_disp_c'][0]) / self.dt))
        self.idt_file = int(round(duration(sp['dt_file_c'][0]) / self.dt))
        self.idt_recd = int(round(duration(sp['dt_recrd_c'][0]) / self.dt)) if 'dt_recrd_c' in sp else None
        self.dir = os.path.join(HERE, sp['dir_result'][0])
        self.ddir = os.path.join(HERE, sp.get('dir_data', ['.'])[0])
        self.nx, self.ny = int(gi['nx'][0]), int(gi['ny'][0])
        self.dx, self.dy = float(gi['dx'][0]), float(gi['dy'][0])
        if int(gi.get('f_ztype', ['0'])[0]) == 1:
            self.z = read_matrix(os.path.join(self.ddir, gi['fn_z'][0]), self.nx, self.ny)
        else:
            self.z = full(self.nx, self.ny, float(gi['z0'][0]))
        self.h0 = float(p.get('list_initial', {}).get('h0', ['0'])[0])
        # 暦の原点(date0_c。"YYYY-MM-DD" か "YYYY-MM-DD hh:mm")
        self.date0, self.sec0 = None, 0.0
        if 'date0_c' in sp:
            s = sp['date0_c'][0]
            d = dtm.datetime.strptime(s, '%Y-%m-%d %H:%M' if ':' in s else '%Y-%m-%d')
            self.date0 = d.date()
            self.sec0 = d.hour * 3600.0 + d.minute * 60.0
        self.meteo = self._meteo(p.get('list_meteo'))
        self.precip = self._precip(p.get('list_precip'))
        self.snow = self._snow(p.get('list_snow'))
        self.evap = self._evap(p.get('list_evap'))

    def _meteo(self, m):
        if m is None:
            return None
        out = dict(src=None, ofs=None, lapse=False, plapse=False)
        if 'temp0' in m:
            out.update(src='const', t0c=float(m['temp0'][0]))
        if 'tempval' in m:
            out.update(src='series', tser=series(m['tempval'], SECDAY))
        if 'fn_tempmap' in m:
            names = [x.strip() for x in open(os.path.join(self.ddir, m['fn_tempmap'][0]), encoding='utf-8')
                     if x.strip()]
            maps = [read_matrix(os.path.join(self.ddir, n), self.nx, self.ny) for n in names]
            out.update(src='map', maps=maps, names=names,
                       dtmap=duration(m.get('dt_tempmap_c', ['1 day'])[0].replace(' ', '')))
        if 'tempofs' in m:
            out['ofs'] = series(m['tempofs'], SECDAY)
        if int(m.get('f_temp_lapse', ['0'])[0]) > 0:
            out.update(lapse=True, gam=float(m.get('temp_lapse', ['0.65'])[0]) / 100.0,
                       zref=float(m['temp_zref'][0]))
        if int(m.get('f_prec_lapse', ['0'])[0]) > 0:
            out.update(plapse=True, plgrad=float(m['prec_lapse'][0]) / 100.0 / 100.0,
                       pzref=float(m['prec_zref'][0]))
        return out

    def _precip(self, r):
        if r is None:
            return None
        assert int(r['prtype'][0]) == 1
        tab = r['prval']
        ks = sorted(tab)
        ser = ([float(tab[k][0]) * 60 for k in ks], [float(tab[k][1]) for k in ks])   # 分 → 秒
        idt = max(int(round(float(r.get('dt_prupdate', ['1'])[0]) * 60 / self.dt)), 1)
        return dict(ser=ser, idt=idt, rr=float(r.get('runoff_rate', ['1.0'])[0]))

    def _snow(self, s):
        if s is None:
            return None
        tsnow = float(s.get('snow_t_snow', ['0.0'])[0])
        train = float(s.get('snow_t_rain', ['2.0'])[0])
        return dict(tsnow=tsnow, train=train, tmelt=float(s.get('snow_t_melt', ['0.0'])[0]),
                    rtrans=1.0 / (train - tsnow) if train > tsnow else 0.0,
                    ddf=float(s.get('snow_ddf', ['4.0'])[0]) * 1.0e-3 / SECDAY,
                    swe0=float(s.get('snow_swe0', ['0.0'])[0]) * 1.0e-3)

    def _evap(self, e):
        if e is None:
            return None
        out = dict(model=int(e['f_evmodel'][0]), kc=float(e.get('evap_kc', ['1.0'])[0]))
        if out['model'] == 2:
            out['pmon'] = [float(x) for x in e['evap_monthly']]
        if out['model'] in (3, 4):
            out['latrad'] = float(e['lat'][0]) * PI / 180.0
        if out['model'] == 4:
            tw_i = 0.0
            for x in e['temp_normal']:
                tw_i = tw_i + (max(float(x), 0.0) / 5.0) ** 1.514
            out['tw_i'] = tw_i
            out['tw_a'] = ((6.75e-7 * tw_i - 7.71e-5) * tw_i + 1.792e-2) * tw_i + 0.49239
        return out


# ---------------------------------------------------------------------
# 気温・可能蒸発散(m_meteo・m_evap と同じ式と演算順)
# ---------------------------------------------------------------------
def map_frame(m, t):
    """気温の地図の番号(0 始まり)。need = min(max(floor(t/dtmap) + 1, 1), nmap)"""
    need = min(max(int(math.floor(max(t, 0.0) / m['dtmap'])) + 1, 1), len(m['maps']))
    return need - 1


def temp_set(c, t):
    """評価時刻 t の (基準気温 tb, オフセット tofs)。地図のときの tb は None"""
    m = c.meteo
    tofs = interp(m['ofs'], t) if m['ofs'] else 0.0
    if m['src'] == 'const':
        return m['t0c'] + tofs, tofs
    if m['src'] == 'series':
        return interp(m['tser'], t) + tofs, tofs
    return None, tofs


def temp_cells(c, t):
    """評価時刻 t のセルの気温 [j][i](℃)"""
    m = c.meteo
    tb, tofs = temp_set(c, t)
    if m['src'] == 'map':
        return [[v + tofs for v in row] for row in m['maps'][map_frame(m, t)]]
    if m['lapse']:
        return [[tb - m['gam'] * (z - m['zref']) for z in row] for row in c.z]
    return full(c.nx, c.ny, tb)


def temp_mean(c, t):
    """pet_ref の気温: 一様の入力は基準気温 tb、地図は領域のセル(海を含む)の平均 + オフセット"""
    m = c.meteo
    tb, tofs = temp_set(c, t)
    if m['src'] != 'map':
        return tb
    a = m['maps'][map_frame(m, t)]
    rsum = 0.0
    for j in range(c.ny):
        tsum = 0.0
        for i in range(c.nx):
            tsum = tsum + a[j][i]
        rsum = rsum + tsum
    return rsum / float(c.nx * c.ny) + tofs


def daylight_hours(latrad, doy):
    """可照時間 N (h)。赤緯は Cooper の近似"""
    dec = (23.45 * PI / 180.0) * math.sin(2.0 * PI * float(284 + doy) / 365.0)
    x = -math.tan(latrad) * math.tan(dec)
    x = min(max(x, -1.0), 1.0)
    return 24.0 * math.acos(x) / PI


def pet_mmday(ev, tc, doy):
    """可能蒸発散 (mm/day)。Hamon(model 3。0 ℃ 未満は 0)と Thornthwaite の日割り(model 4。
    26.5 ℃ 以上は Willmott ら 1985 の高温の式で、負になる高温は 0)。developer.md §27.5"""
    dn = daylight_hours(ev['latrad'], doy)
    if ev['model'] == 3:
        if tc < 0.0:
            return 0.0
        es = 6.108 * math.exp(17.27 * tc / (tc + 237.3))
        return 0.1651 * (dn / 12.0) * 216.7 * es / (tc + 273.3)
    if tc >= 26.5:
        return max(-415.85 + 32.24 * tc - 0.43 * tc * tc, 0.0) * (dn / 12.0) / 30.0
    return 16.0 * (10.0 * max(tc, 0.0) / ev['tw_i']) ** ev['tw_a'] * (dn / 12.0) / 30.0


def calendar(c, day):
    """通し日 day(t = 0 の暦日が 0)→ (月, 通日)"""
    d = c.date0 + dtm.timedelta(days=day)
    return d.month, d.timetuple().tm_yday


def pet_day(c, day):
    """暦日 day の (pet_ref mm/day, セルの可能蒸発散 [j][i] m/s)。気温は暦日の先頭の時刻で評価する"""
    ev = c.evap
    mo, doy = calendar(c, day)
    if ev['model'] == 2:
        pref = ev['pmon'][mo - 1]
        return pref * ev['kc'], full(c.nx, c.ny, pref * ev['kc'] * MMDAY2MS)
    tday = float(day) * SECDAY - c.sec0
    tcell = temp_cells(c, tday)
    pet = [[pet_mmday(ev, tc, doy) * ev['kc'] * MMDAY2MS for tc in row] for row in tcell]
    pref = pet_mmday(ev, temp_mean(c, tday), doy)
    return pref * ev['kc'], pet


def evap_expect(c):
    """e2・e3・e4: 深い水からの蒸発を毎ステップ解く。
    → dict(rec=[(t, pet_ref, 体積 m3)], disp=[(t, 平均水深 m)], day_vol=暦日ごとの体積の参考値)"""
    acell = c.dx * c.dy
    h = full(c.nx, c.ny, c.h0)
    vol, curday, pref, pet = 0.0, None, 0.0, None
    rec = [(0.0, 0.0, 0.0)]             # 初期の記録(可能蒸発散は未評価で 0)
    disp = [(0.0, mean(h))]
    for k in range(1, c.nt + 1):
        t = k * c.dt
        day = int(math.floor((t + c.sec0) / SECDAY))
        if day != curday:
            curday = day
            pref, pet = pet_day(c, day)
        w = [[min(hv, pv * c.dt) for hv, pv in zip(hr, pr)] for hr, pr in zip(h, pet)]
        h = [[hv - wv for hv, wv in zip(hr, wr)] for hr, wr in zip(h, w)]
        vol += total(w) * acell
        if c.idt_recd and k % c.idt_recd == 0:
            rec.append((t, pref, vol))
        if k % c.idt_disp == 0:
            disp.append((t, mean(h)))
    return dict(rec=rec, disp=disp)


def evap_exact_total(c):
    """参考: 各ステップの可能蒸発散を、そのステップの中点を含む暦日の値にしたときの総蒸発量 (m3)
    (ENCflow はステップの終わりの時刻で暦日を決めるので、暦日の境のステップは次の日の値になる)"""
    acell = c.dx * c.dy
    vol, cache = 0.0, {}
    for k in range(1, c.nt + 1):
        tm = (k - 0.5) * c.dt
        day = int(math.floor((tm + c.sec0) / SECDAY))
        if day not in cache:
            cache[day] = pet_day(c, day)[1]
        vol += total([[p * c.dt for p in row] for row in cache[day]]) * acell
    return vol


# ---------------------------------------------------------------------
# 雨と雪の分離・融雪(m_precip・m_snow と同じ式と演算順)
# ---------------------------------------------------------------------
def snow_expect(c, every=None):
    """sm・sl: セルごとの積雪水量を毎ステップ解く。every は記録のステップ間隔(既定は分布の出力の間隔)。
    降水の強度は interp と同じ線形補間で、dt_prupdate ごとに更新の時刻の値を保つ(m_precip。系列の最後の
    時刻は計算の終わりより後に置く)。
    → dict(t=記録の時刻, swe=[k][j][i] m, rain=降水の積算の領域平均 m(disp の時刻), tdisp, swe_mean,
           tc=[k][j][i] 気温(記録の時刻), fsnow=[k][j][i] 雪の割合(記録の時刻。雨がなければ nan))"""
    every = every or c.idt_file
    pr, sn, m = c.precip, c.snow, c.meteo
    f = 1.0 / 1000.0 / 3600.0 * pr['rr']
    fac = full(c.nx, c.ny, 1.0)
    if m['plapse']:
        fac = [[max(0.0, 1.0 + m['plgrad'] * (z - m['pzref'])) for z in row] for row in c.z]

    def precip_at(tv):
        p = interp(pr['ser'], tv) * f
        return [[p * fa for fa in row] for row in fac]

    swe = full(c.nx, c.ny, sn['swe0'])
    raincum = full(c.nx, c.ny, 0.0)
    pre = precip_at(0.0)                                  # 初期の降水分布(it = 0)
    tout, sout, tcs, fss = [0.0], [[r[:] for r in swe]], [temp_cells(c, 0.0)], [full(c.nx, c.ny, math.nan)]
    tdisp, rdisp, smean = [0.0], [0.0], [mean(swe)]
    for k in range(1, c.nt + 1):
        t = k * c.dt
        if k % pr['idt'] == 0:
            pre = precip_at(c.dt * (k - k % pr['idt']))
        tc = temp_cells(c, t)
        fsg = full(c.nx, c.ny, math.nan)
        for j in range(c.ny):
            for i in range(c.nx):
                p, tcv = pre[j][i], tc[j][i]
                if tcv <= sn['tsnow']:
                    fs = 1.0
                elif tcv >= sn['train'] or sn['rtrans'] <= 0.0:
                    fs = 0.0
                else:
                    fs = (sn['train'] - tcv) * sn['rtrans']
                if not p > 0.0:
                    fs = 0.0
                s = swe[j][i]
                if fs > 0.0:
                    s = s + p * fs * c.dt
                if s > 0.0 and tcv > sn['tmelt']:
                    s = s - min(s, sn['ddf'] * (tcv - sn['tmelt']) * c.dt)
                swe[j][i] = s
                raincum[j][i] = raincum[j][i] + p * c.dt
                if p > 0.0:
                    fsg[j][i] = fs
        if k % every == 0:
            tout.append(t)
            sout.append([r[:] for r in swe])
            tcs.append(tc)
            fss.append(fsg)
        if k % c.idt_disp == 0:
            tdisp.append(t)
            rdisp.append(mean(raincum))
            smean.append(mean(swe))
    return dict(t=tout, swe=sout, tc=tcs, fsnow=fss, tdisp=tdisp, rain=rdisp, swe_mean=smean)


# ---------------------------------------------------------------------
# 出力の読み込み
# ---------------------------------------------------------------------
def read_log(c):
    """Log.txt → (時刻 s の並び, 列の並び [S] か [S_surf, S_grnd, S_total])"""
    ts, vals = [], []
    for line in open(os.path.join(c.dir, 'Log.txt'), encoding='utf-8'):
        if line.startswith('time'):
            ncol = 3 if 'S_total' in line else 1
            continue
        w = line.split()
        if not w or ':' not in w[0]:
            continue
        hms = [float(x) for x in w[0].split(':')]
        ts.append(hms[0] * 3600.0 + hms[1] * 60.0 + (hms[2] if len(hms) > 2 else 0.0))
        vals.append([float(x) for x in w[2:2 + ncol]])
    return ts, vals


def read_evap(c):
    """evap.csv → 列名 → 並び"""
    with open(os.path.join(c.dir, 'evap.csv'), encoding='utf-8') as fp:
        rows = list(csv.DictReader(fp))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def read_sw(c, k):
    """Sw の分布(bil。単精度・リトルエンディアン。1 行目が j = 1)→ [j][i] mm"""
    with open(os.path.join(c.dir, f'Sw{k:04d}.bil'), 'rb') as fp:
        v = struct.unpack('<%df' % (c.nx * c.ny), fp.read())
    return [list(v[j * c.nx:(j + 1) * c.nx]) for j in range(c.ny)]


def argmax(v):
    """最大の値の位置(最初のもの)"""
    return max(range(len(v)), key=lambda k: v[k])


# ---------------------------------------------------------------------
# 判定
# ---------------------------------------------------------------------
def check_evap(c):
    ex = evap_expect(c)
    ev = read_evap(c)
    n = len(ex['rec'])
    if len(ev['time_s']) != n:
        ng(f"{c.tag}: evap.csv has {len(ev['time_s'])} rows, expected {n}")
        return
    if max(abs(a - r[0]) for a, r in zip(ev['time_s'], ex['rec'])) > 0.01:
        ng(f"{c.tag}: evap.csv times differ from the record interval")
    dp = [abs(a - r[1]) for a, r in zip(ev['pet_ref_mmday'], ex['rec'])]
    kp = argmax(dp)
    if c.tag != 'sm':
        vex = [r[2] for r in ex['rec']]
        dv = [abs(a - b) / b if b != 0.0 else abs(a) for a, b in zip(ev['ev_surface_m3'], vex)]
        kv = argmax(dv)
        print(f"  {c.tag}: (1) pet_ref over {n} rows: max |diff| {dp[kp]:.2e} mm/day (tol {TOL_PET:.0e})")
        print(f"  {c.tag}: (2) ev_surface_m3: max relative diff {dv[kv]:.2e} (tol {TOL_VOL:.0e}); "
              f"total {ev['ev_surface_m3'][-1]:.7e} m3 = {ev['ev_surface_m3'][-1] / (c.nx * c.ny * c.dx * c.dy) * 1e3:.2f} mm")
        if dp[kp] > TOL_PET:
            ng(f"{c.tag}: pet_ref differs by {dp[kp]:.2e} mm/day at t = {ev['time_s'][kp]:.0f} s")
        if dv[kv] > TOL_VOL:
            ng(f"{c.tag}: ev_surface_m3 differs by {dv[kv]:.2e} (relative) at t = {ev['time_s'][kv]:.0f} s")
        tl, lv = read_log(c)
        dex = dict(ex['disp'])
        ds = max(abs(lv[k][0] - dex[tl[k]]) for k in range(len(tl)))
        print(f"  {c.tag}: (3) Log S over {len(tl)} rows: max |diff| {ds:.2e} m (tol {TOL_S:.0e})")
        if len(tl) != len(ex['disp']):
            ng(f"{c.tag}: Log.txt has {len(tl)} rows, expected {len(ex['disp'])}")
        if ds > TOL_S:
            ng(f"{c.tag}: Log S differs by {ds:.2e} m")
        exact = evap_exact_total(c)
        print(f"  {c.tag}: info: total with each step on the day of its midpoint {exact:.7e} m3 "
              f"(relative {(vex[-1] - exact) / exact:+.2e})")
    else:
        print(f"  {c.tag}: (1) pet_ref over {n} rows (mean of the map + offset): max |diff| {dp[kp]:.2e} mm/day "
              f"(tol {TOL_PET:.0e})")
        if dp[kp] > TOL_PET:
            ng(f"{c.tag}: pet_ref differs by {dp[kp]:.2e} mm/day at t = {ev['time_s'][kp]:.0f} s")


def check_snow(c):
    ex = snow_expect(c)
    nf = len(ex['t'])
    worst, where = 0.0, None
    for k in range(nf):
        path = os.path.join(c.dir, f'Sw{k:04d}.bil')
        if not os.path.isfile(path):
            ng(f"{c.tag}: {os.path.basename(path)} is missing")
            return
        a = read_sw(c, k)
        d, bad = 0.0, False
        for j in range(c.ny):
            for i in range(c.nx):
                b = 1000.0 * ex['swe'][k][j][i]
                e = abs(a[j][i] - b)
                d = max(d, e)
                bad = bad or e > TOL_SW_REL * abs(b) + TOL_SW_ABS
        if d > worst:
            worst, where = d, k
        if bad:
            ng(f"{c.tag}: Sw{k:04d} differs from the computed SWE by up to {d:.2e} mm")
    last = ' '.join(f'{1000.0 * v:.3f}' for v in ex['swe'][-1][0])
    print(f"  {c.tag}: (4) Sw over {nf} frames x {c.nx * c.ny} cells: max |diff| {worst:.2e} mm"
          f"{'' if where is None else f' (frame {where})'}; final SWE by column [{last}] mm")
    tl, lv = read_log(c)
    if len(tl) != len(ex['tdisp']) or max(abs(a - b) for a, b in zip(tl, ex['tdisp'])) > 0.01:
        ng(f"{c.tag}: Log.txt rows ({len(tl)}) do not match the display interval ({len(ex['tdisp'])})")
        return
    d5 = max(abs(r[2] - r[0] - r[1] - s) for r, s in zip(lv, ex['swe_mean']))
    print(f"  {c.tag}: (5) mean SWE from Log (S_total - S_surf - S_grnd) over {len(tl)} rows: "
          f"max |diff| {d5:.2e} m (tol {TOL_SWE:.0e})")
    if d5 > TOL_SWE:
        ng(f"{c.tag}: mean SWE from Log differs by {d5:.2e} m")
    vev = balance_et(c, tl)
    area = c.nx * c.ny * c.dx * c.dy
    d6 = [abs(r[2] - (c.snow['swe0'] + p - v / area)) for r, p, v in zip(lv, ex['rain'], vev)]
    tol6 = [TOL_BAL + TOL_VOL * v / area for v in vev]
    print(f"  {c.tag}: (6) S_total = initial SWE + rain - ET over {len(tl)} rows: max |diff| {max(d6):.2e} m; "
          f"final S_total {lv[-1][2]:.12f} m (rain {ex['rain'][-1] * 1e3:.4f} mm, ET {vev[-1] / area * 1e3:.4f} mm)")
    if any(d > t for d, t in zip(d6, tol6)):
        ng(f"{c.tag}: S_total differs from the balance by {max(d6):.2e} m")


def balance_et(c, tl):
    """Log.txt の時刻 tl の蒸発散の総量 (m3。evap.csv の ev_total_m3。蒸発散がなければ 0)"""
    if c.evap is None:
        return [0.0] * len(tl)
    ev = read_evap(c)
    vmap = dict(zip([round(t, 2) for t in ev['time_s']], ev['ev_total_m3']))
    return [vmap[round(t, 2)] for t in tl]


def main(argv):
    tags = argv[1:] or list(TAGS)
    for tag in tags:
        if tag not in TAGS:
            print(f"usage: Check_meteo.py [{' '.join(TAGS)}]")
            return 2
    for tag in tags:
        c = Case(tag)
        if c.evap is not None:
            check_evap(c)
        if c.snow is not None:
            check_snow(c)
    print(f"meteo check {' '.join(tags)}: {'PASS' if rc == 0 else 'FAIL'}")
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv))
