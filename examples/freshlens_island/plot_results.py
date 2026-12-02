#!/usr/bin/env python3
"""examples/freshlens_island の図と数表。

  python3 plot_results.py        → figs/tarama.png・figs/slr.png・figs/slr_time.png(日本語)
  python3 plot_results.py en     → en/figs/ に英語版

1. 多良間島に似せた島(tarama・tarama_thick・tarama_thin)の 60 年後の界面と地下水位を、石田ら(2010)の
   電気伝導度 2,000 mS/m の面(obs/tarama_ec2000.csv)と、同じ楕円の Dupuit–Ghyben–Herzberg の厳密解
   (Strack の放流ポテンシャル)と比べる
2. 海面上昇の模擬実験: 崖の海岸の島(cliff)・不透水の基盤が浅い島(shallow)・低い島(low)の、海面 0・+0.5・
   +1.0 m の 60 年後の淡水の体積と断面、海面を一度に上げた後の淡水の体積の時間変化
3. 水槽から島へ(scale.png): 室内実験の例題 freshlens_lab の 1/10 の降雨の定常と、多良間島に似せた島のレンズを、
   大きさと時間の物差しでそろえて比べる(freshlens_lab で make run を先に回す)
"""
import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

EN = len(sys.argv) > 1 and sys.argv[1] == 'en'
matplotlib.rcParams['font.family'] = ['DejaVu Sans'] if EN else ['IPAGothic', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False
T = (lambda ja, en: en) if EN else (lambda ja, en: ja)
FIGDIR = os.path.join('en', 'figs') if EN else 'figs'
os.makedirs(FIGDIR, exist_ok=True)

A, B, DX, NX, NY = 2843.5, 2055.4, 200.0, 33, 25
SY = 0.17
GAM = 0.025
YR = 365.25 * 86400.0
C_FRESH, C_SALT, C_OBS, C_MODEL = '#9ecae1', '#1f4e9c', '#c0392b', '#1f4e9c'
C_VAR = {'cliff': '#257de0', 'shallow': '#00b894', 'low': '#f47230'}
X = (np.arange(NX) - NX // 2) * DX
Y = (NY // 2 - np.arange(NY)) * DX          # 先頭行が北端
XX, YY = np.meshgrid(X, Y)
RE = np.sqrt((XX / A) ** 2 + (YY / B) ** 2)


def frames(tag):
    res = f'result_{tag}'
    return sorted(int(f[2:6]) for f in os.listdir(res) if f.startswith('Hg0') and f.endswith('.bil'))


def load(tag, geo, k=None):
    """(地下水位 η, 界面 ζ, 陸のマスク, 底)"""
    res = f'result_{tag}'
    if k is None:
        k = frames(tag)[-1]
    hg = np.fromfile(os.path.join(res, f'Hg{k:04d}.bil'), dtype='<f4').reshape(NY, NX).astype(float)
    hgs = np.fromfile(os.path.join(res, f'Hgs{k:04d}.bil'), dtype='<f4').reshape(NY, NX).astype(float)
    z = np.loadtxt(f'data/z_{geo}.txt')
    sd = np.loadtxt(f'data/sd_{geo}.txt')
    land = np.loadtxt(f'data/sw_{geo}.txt') == 0
    base = z - sd
    return base + hg / SY, base + hgs / SY, land, base, hg - hgs


def strack(K, Rmm, H=0.0, base=-45.0, re=None):
    """楕円の島の厳密解(Strack の単一ポテンシャル)の η・ζ"""
    R = Rmm / 1000.0 / YR
    C = R / (2.0 * K * (1.0 / A ** 2 + 1.0 / B ** 2))
    phi = C * np.clip(1.0 - re ** 2, 0.0, None)
    d = H - base
    phit = (1.0 + GAM) * GAM * d * d / 2.0
    eta = np.where(phi <= phit, H + np.sqrt(2.0 * GAM * phi / (1.0 + GAM)), base + np.sqrt(2.0 * phi + (1.0 + GAM) * d * d))
    zeta = np.where(phi <= phit, H - (eta - H) / GAM, base)
    return eta, zeta


def read_ledger(tag):
    """塩水の台帳 salt.csv(1 年ごと)を列名の辞書で"""
    rows = list(csv.reader(open(f'result_{tag}/salt.csv', encoding='utf-8')))
    head = [h.strip() for h in rows[0]]
    data = np.array([[float(x) for x in r] for r in rows[1:] if r])
    return {h: data[:, k] for k, h in enumerate(head)}


def read_obs():
    rows = [r for r in csv.reader(open('obs/tarama_ec2000.csv', encoding='utf-8')) if r and not r[0].startswith('#')]
    head = rows[0]
    return [dict(zip(head, r)) for r in rows[1:]]


def at(field, east, north):
    i = int(round(east / DX)) + NX // 2
    j = NY // 2 - int(round(north / DX))
    return field[j, i]


def part1():
    obs = read_obs()
    runs = [('tarama', 2e-2, 500, T('基本 K = 2e-2・500 mm/年', 'base K = 2e-2, 500 mm/y')),
            ('tarama_thick', 1e-2, 820, T('厚い側 1e-2・820', 'thick side 1e-2, 820')),
            ('tarama_thin', 3e-2, 400, T('薄い側 3e-2・400', 'thin side 3e-2, 400'))]
    out = {}
    print('--- Tarama look-alike after 60 years: interface (m) at the observation points (model cell) vs EC 2,000 mS/m')
    print('name    kind       r_e    obs     ' + '  '.join(f'{t:>12s}' for t, *_ in runs) + '   exact(base)')
    for tag, K, Rm, lab in runs:
        out[tag] = load(tag, 'cliff_000')
    ea, za = strack(2e-2, 500, re=RE)
    for o in obs:
        e, n = float(o['east_m']), float(o['north_m'])
        vals = '  '.join(f'{at(out[t][1], e, n):12.2f}' for t, *_ in runs)
        print(f'{o["name"]:7s} {o["kind"]:9s} {float(o["r_e"]):.3f} {float(o["el2000_m"]):7.2f}  {vals}   {at(za, e, n):9.2f}')
    for tag, K, Rm, lab in runs:
        eta, zeta, land, base, fw = out[tag]
        jc, ic = NY // 2, NX // 2
        ea_, za_ = strack(K, Rm, re=np.array(0.0))
        ee, ze = strack(K, Rm, re=RE)
        vex = (SY * (ee - ze))[land].sum() * DX * DX / 1e6      # 同じ陸のセルの中心で評価した厳密解の淡水の体積
        print(f'{tag:13s} centre: water table {eta[jc, ic]:.3f} m (exact {float(ea_):.3f}), interface {zeta[jc, ic]:.2f} m '
              f'(exact {float(za_):.2f}); fresh-water volume {fw[land].sum() * DX * DX / 1e6:.1f} million m3 '
              f'(exact at the land-cell centres {vex:.1f}, ratio {fw[land].sum() * DX * DX / 1e6 / vex:.3f})')
        led = read_ledger(tag)
        v = led['vol_gw_m3']
        print(f'{tag:13s} salt-water volume: change in the last 10 years = {100 * abs(v[-1] - v[-11]) / abs(v[0] - v[-1]):.2f} % '
              f'of the change over 60 years; exchange with the sea in the last 10 years: in {(led["in_sea_gw_m3"][-1] - led["in_sea_gw_m3"][-11]) / 10:.3g}, '
              f'out {(led["out_sea_gw_m3"][-1] - led["out_sea_gw_m3"][-11]) / 10:.3g} m3/year (recharge {Rm / 1000.0 * land.sum() * DX * DX:.3g} m3/year)')
    for kind, sel in [('7 boreholes', lambda o: o['kind'] == 'borehole'), ('12 wells (EM)', lambda o: o['kind'] != 'borehole'),
                      ('all 19 points', lambda o: True)]:
        pts = [o for o in obs if sel(o)]
        for tag, *_ in runs:
            d = np.array([at(out[tag][1], float(o['east_m']), float(o['north_m'])) - float(o['el2000_m']) for o in pts])
            print(f'{tag:13s} model - observed, {kind:13s}: mean {d.mean():+.2f} m, RMS {np.sqrt((d ** 2).mean()):.2f} m, '
                  f'range {d.min():+.2f} to {d.max():+.2f} m')

    fig, axs = plt.subplots(1, 2, figsize=(13, 5.6), gridspec_kw={'width_ratios': [1.25, 1]})
    ax = axs[0]
    r = np.linspace(0, 1, 201)
    Z = np.array([strack(K, Rm, re=r)[1] for K in (1e-2, 2e-2, 3e-2) for Rm in (400, 500, 820)])
    ax.fill_between(r, Z.min(0), Z.max(0), color=C_FRESH, alpha=0.6, lw=0,
                    label=T('厳密解の幅(K 1〜3e-2 m/s、涵養 400〜820 mm/年)', 'exact solution, range (K 1-3e-2 m/s, recharge 400-820 mm/y)'))
    ax.plot(r, strack(2e-2, 500, re=r)[1], color='0.25', lw=1.2, ls='--', label=T('厳密解(基本)', 'exact solution (base)'))
    for (tag, K, Rm, lab), mk in zip(runs, ['o', 'v', '^']):
        eta, zeta, land, base, fw = out[tag]
        ax.plot(RE[land], zeta[land], mk, color=C_MODEL, ms=3 if tag == 'tarama' else 2.5, alpha=0.6 if tag == 'tarama' else 0.35,
                label=T(f'計算({lab})', f'model ({lab})'))
    ax.plot([float(o['r_e']) for o in obs if o['kind'] == 'borehole'], [float(o['el2000_m']) for o in obs if o['kind'] == 'borehole'],
            'o', color=C_OBS, ms=8, mec='k', mew=0.5, label=T('観測: 2,000 mS/m の面(観測孔)', 'observed: 2,000 mS/m surface (observation wells)'))
    ax.plot([float(o['r_e']) for o in obs if o['kind'] != 'borehole'], [float(o['el2000_m']) for o in obs if o['kind'] != 'borehole'],
            'o', mfc='white', mec=C_OBS, ms=7, mew=1.2, label=T('観測: 同(既存井戸、電磁探査の推定)', 'observed: same (existing wells, EM estimate)'))
    ax.axhline(0, color='0.5', lw=0.8)
    ax.set_xlim(0, 1.02)
    ax.set_ylim(-20, 1)
    ax.set_xlabel(T('楕円半径 r_e(0 = 中央、1 = 海岸)', 'elliptical radius r_e (0 = centre, 1 = coast)'))
    ax.set_ylabel(T('界面の標高 (m)', 'elevation of the interface (m)'))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc='upper center', bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)
    ax.set_title(T('界面: 計算・厳密解・観測', 'interface: model, exact solution and observations'), fontsize=9)
    # 地図: 基本ケースの淡水の厚さ(η − ζ)と観測点
    ax = axs[1]
    eta, zeta, land, base, fw = out['tarama']
    th = np.where(land, eta - zeta, np.nan)
    im = ax.imshow(th, extent=[X[0] - DX / 2, X[-1] + DX / 2, Y[-1] - DX / 2, Y[0] + DX / 2], cmap='Blues', vmin=0, vmax=10)
    tt = np.linspace(0, 2 * np.pi, 200)
    ax.plot(A * np.cos(tt), B * np.sin(tt), color='0.3', lw=0.8)
    for o in obs:
        e, n = float(o['east_m']), float(o['north_m'])
        ax.plot(e, n, 'o', color=C_OBS if o['kind'] == 'borehole' else 'white', mec=C_OBS, ms=5)
        ax.annotate(f'{-float(o["el2000_m"]):.1f}', (e, n), xytext=(3, 3), textcoords='offset points', fontsize=6.5, color='0.1')
    fig.colorbar(im, ax=ax, shrink=0.8, label=T('計算の淡水の厚さ η − ζ (m)', 'model fresh-water thickness η − ζ (m)'))
    ax.set_xlabel(T('東西 (m)', 'east-west (m)'))
    ax.set_ylabel(T('南北 (m)', 'north-south (m)'))
    ax.set_title(T('基本の組の淡水の厚さと、観測の 2,000 mS/m の深さ(海面下 m)',
                   'base pair: model fresh-water thickness and\nobserved depth of 2,000 mS/m (m below sea level)'), fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'tarama.png'), dpi=110)
    plt.close(fig)


def part2():
    variants = [('cliff', T('崖の海岸(底 −45 m)', 'cliff coast (base −45 m)')),
                ('shallow', T('不透水の基盤が浅い(底 −8 m)', 'shallow impermeable base (−8 m)')),
                ('low', T('低い島(地盤高 0.3〜2.3 m)', 'low island (ground 0.3-2.3 m)'))]
    sect_title = {'cliff': T('崖の海岸(地表 12 m、底 −45 m)', 'cliff coast (ground 12 m, base −45 m)'),
                  'shallow': T('不透水の基盤が浅い(地表 12 m、底 −8 m)', 'shallow impermeable base (ground 12 m, base −8 m)'),
                  'low': T('低い島(地盤高 0.3〜2.3 m、底 −45 m)', 'low island (ground 0.3-2.3 m, base −45 m)')}
    runs = {'cliff': ['tarama', 'cliff_050', 'cliff_100'], 'shallow': ['shallow_000', 'shallow_050', 'shallow_100'],
            'low': ['low_000', 'low_050', 'low_100']}
    levels = [0.0, 0.5, 1.0]
    vol = {}
    print('--- sea-level rise: fresh-water volume after 60 years (million m3), island area (km2), centre interface (m)')
    for v, lab in variants:
        vol[v] = []
        for h, tag in zip(levels, runs[v]):
            geo = f'{v}_{int(round(h * 100)):03d}'
            eta, zeta, land, base, fw = load(tag, geo)
            V = fw[land].sum() * DX * DX / 1e6
            vol[v].append(V)
            jc, ic = NY // 2, NX // 2
            z = np.loadtxt(f'data/z_{geo}.txt')
            seep = int((land & (eta >= z - 0.01)).sum())          # 地下水面が地表(から 1 cm 以内)に届いた陸のセル
            # Ghyben–Herzberg の関係(静止した塩水)からのずれ。海に接するセルは別に数え、湛水したセルは水頭に湛水深を
            # 含める(出力の Hg は満杯からわずかに下がった時点の値で、湛水深が水頭に入らないため)
            pond = np.fromfile(os.path.join(f'result_{tag}', f'H{frames(tag)[-1]:04d}.bil'), dtype='<f4').reshape(NY, NX).astype(float)
            head = np.where(land & (pond > 0.0), z + pond, eta)
            gh = np.maximum(h - (head - h) / GAM, base)
            sea = ~land
            pad = np.pad(sea, 1)
            coast = land & np.any([pad[1 + dj:1 + dj + NY, 1 + di:1 + di + NX] for dj in (-1, 0, 1) for di in (-1, 0, 1)], axis=0)
            above = land & (zeta > base + 0.01)
            din_ = (zeta - gh)[above & ~coast]
            dco = (zeta - gh)[above & coast]
            print(f'  {v:8s} +{h:.1f} m: volume {V:6.2f}, area {land.sum() * DX * DX / 1e6:5.2f}, '
                  f'water table {eta[jc, ic]:.3f} m, interface {zeta[jc, ic]:.2f} m, cells with the water table at the ground {seep}; '
                  f'interface - GH: interior mean {din_.mean():+.3f} m, max {np.abs(din_).max():.3f} m; '
                  f'cells next to the sea (head with the pond) mean {dco.mean():+.3f} m, max {np.abs(dco).max():.3f} m')
        print(f'  {v:8s} change at +0.5 / +1.0 m: {100 * (vol[v][1] / vol[v][0] - 1):+.1f} % / {100 * (vol[v][2] / vol[v][0] - 1):+.1f} %')

    fig, axs = plt.subplots(1, 4, figsize=(16, 5.2), gridspec_kw={'width_ratios': [0.9, 1, 1, 1]})
    ax = axs[0]
    for v, lab in variants:
        ax.plot(levels, [x / vol[v][0] for x in vol[v]], 'o-', color=C_VAR[v], lw=2, label=lab)
    ax.axhline(1, color='0.5', lw=0.8)
    ax.set_xlabel(T('海面の上昇 (m)', 'sea-level rise (m)'))
    ax.set_ylabel(T('60 年後の淡水の体積(海面 0 m との比)', 'fresh-water volume after 60 years (ratio to 0 m)'))
    ax.set_xticks(levels)
    ax.set_ylim(0, 1.3)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=1, frameon=False)
    ax.set_title(T('淡水の体積', 'fresh-water volume'), fontsize=9)
    ic = NX // 2
    for ax, (v, lab) in zip(axs[1:], variants):
        # 海面 0 m の淡水域を塗り、+1.0 m は界面と地下水位の線だけ(重ねて読めるように)
        for h, tag in zip([0.0, 1.0], [runs[v][0], runs[v][2]]):
            geo = f'{v}_{int(round(h * 100)):03d}'
            eta, zeta, land, base, fw = load(tag, geo)
            col = land[:, ic]
            y = Y[col] / 1000.0
            if h == 0.0:
                ax.fill_between(y, zeta[col, ic], eta[col, ic], color=C_FRESH, alpha=0.7, lw=0,
                                label=T('淡水(海面 0 m)', 'fresh water (sea level 0 m)'))
                ax.plot(y, zeta[col, ic], '-', color=C_SALT, lw=1.6, label=T('界面(海面 0 m)', 'interface (sea level 0 m)'))
                ax.plot(y, eta[col, ic], '-', color=C_SALT, lw=0.8)
            else:
                ax.plot(y, zeta[col, ic], '--', color='#e6550d', lw=1.8,
                        label=T('界面と地下水位(海面 +1.0 m)', 'interface and water table (+1.0 m)'))
                ax.plot(y, eta[col, ic], '--', color='#e6550d', lw=0.9)
        b = (np.loadtxt(f'data/z_{v}_000.txt') - np.loadtxt(f'data/sd_{v}_000.txt'))[:, ic]
        isl = np.loadtxt(f'data/sw_{v}_000.txt')[:, ic] == 0
        if v == 'low':
            z = np.loadtxt(f'data/z_{v}_000.txt')[:, ic]
            ax.plot(Y[isl] / 1000.0, z[isl], color='#8c6d31', lw=1, label=T('地表', 'ground'))
        elif v == 'shallow':
            ax.plot(Y[isl] / 1000.0, b[isl], color='0.2', lw=1, ls=':', label=T('帯水層の底', 'aquifer base'))
        ax.set_ylim(-30 if v != 'shallow' else -10, 4)
        ax.set_xlim(-2.4, 2.4)
        ax.grid(alpha=0.3)
        ax.set_xlabel(T('南北 (km)', 'north-south (km)'))
        ax.set_title(sect_title[v], fontsize=9)
        ax.legend(fontsize=7, loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=1, frameon=False)
    axs[1].set_ylabel(T('標高 (m)', 'elevation (m)'))
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'slr.png'), dpi=110)
    plt.close(fig)

    # 時間変化(保存状態から海面を一度に上げた分岐)
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for v, tags in [('cliff', ['cliff_050', 'cliff_100']), ('shallow', ['shallow_050', 'shallow_100'])]:
        base_tag = runs[v][0]
        V0 = vol[v][0]
        for tag, ls in zip(tags, ['--', '-']):
            geo = f'{tag}'
            ks = frames(tag)
            t = np.array(ks, float)                    # 出力は 1 年ごと
            Vt = []
            for k in ks:
                eta, zeta, land, base, fw = load(tag, geo, k)
                Vt.append(fw[land].sum() * DX * DX / 1e6)
            h = int(tag[-3:]) / 100.0
            Vt = np.array(Vt)
            fin = Vt[-1]
            k99 = next(k for k in range(len(Vt)) if np.all(np.abs(Vt[k:] - fin) <= 0.01 * V0))
            print(f'  {tag:12s} after the rise: volume ratio min {Vt.min() / V0:.3f}, max {Vt.max() / V0:.3f}, '
                  f'final {fin / V0:.3f}; within 1 % (of the volume before the rise) of the final value after {t[k99]:.0f} years')
            ax.plot(t, np.array(Vt) / V0, ls, color=C_VAR[v], lw=2,
                    label=T(f'{dict(variants)[v]}、+{h:.1f} m', f'{dict(variants)[v]}, +{h:.1f} m'))
    ax.axhline(1, color='0.5', lw=0.8)
    ax.set_xlabel(T('海面を上げてからの年数', 'years after the sea-level rise'))
    ax.set_ylabel(T('淡水の体積(上げる前との比)', 'fresh-water volume (ratio to before)'))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    ax.set_title(T('海面を一度に上げた後の淡水の体積', 'fresh-water volume after an instantaneous sea-level rise'), fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'slr_time.png'), dpi=110)
    plt.close(fig)


LAB = os.path.join('..', 'freshlens_lab', 'result_steady')    # 室内実験の例題の 1/10 の降雨の定常(600 時間)


def part3():
    """水槽から島へ: 室内実験の水槽(freshlens_lab の steady)と多良間島に似せた島(tarama)のレンズを、
    大きさと時間の物差しでそろえて比べる(scale.png)。freshlens_lab で make run を先に回しておく"""
    if not os.path.isdir(LAB):
        print('part3: skipped (run "make && make run" in ../freshlens_lab first to draw scale.png)')
        return
    # 水槽: Δx = 0.1 m、8 列 × 23 行(両端の行が塩水貯留槽)、底 0 m、貯留槽の水位 0.85 m、有効間隙率 0.42、
    # 降雨 6.8 mm/h。仕切板(海のセルの中心)から中心まで 1.1 m。角の列を除いた列平均
    nxl, nyl, dxl, syl, hl, rl = 8, 23, 0.1, 0.42, 0.85, 6.8e-3
    kl = sorted(int(f[2:6]) for f in os.listdir(LAB) if f.startswith('Hg0') and f.endswith('.bil'))[-1]
    hg = np.fromfile(os.path.join(LAB, f'Hg{kl:04d}.bil'), dtype='<f4').reshape(nyl, nxl).astype(float)[:, 2:nxl - 2].mean(axis=1)
    hgs = np.fromfile(os.path.join(LAB, f'Hgs{kl:04d}.bil'), dtype='<f4').reshape(nyl, nxl).astype(float)[:, 2:nxl - 2].mean(axis=1)
    xl = np.arange(nyl) * dxl
    land = slice(1, nyl - 1)
    dep_l = hl - hgs[land] / syl                           # 界面の深さ(貯留槽の水位から)
    r_l = np.abs(xl[land] - 1.1) / 1.1
    jc_l = (nyl - 1) // 2
    th_l = (hg[jc_l] - hgs[jc_l]) / syl                     # 中央の淡水の厚さ
    rows = list(csv.reader(open(os.path.join(LAB, 'salt.csv'), encoding='utf-8')))
    head = [h.strip() for h in rows[0]]
    led = np.array([[float(x) for x in r] for r in rows[1:] if r])
    s_l = led[:, head.index('vol_gw_m3')]
    tt_l = led[:, head.index('time_s')] / 3600.0
    a_l = float((np.loadtxt(os.path.join('..', 'freshlens_lab', 'data', 'sw_tank10.txt')) == 0).sum()) * dxl * dxl
    # 時間の物差し T: 雨が全部たまったとして、最後に押し出された塩水の量になるまでの時間 (h)
    t_l = (s_l[0] - s_l[-1]) / (rl * a_l)
    # 島: 60 年後の東西・南北の軸
    eta, zeta, landm, base, fresh = load('tarama', 'cliff_000')
    jc, ic = NY // 2, NX // 2
    ew = landm[jc]
    ns = landm[:, ic]
    dep_ew, r_ew = -zeta[jc][ew], np.abs(X[ew]) / A
    dep_ns, r_ns = -zeta[:, ic][ns], np.abs(Y[ns]) / B
    th_i = eta[jc, ic] - zeta[jc, ic]
    ri = 0.5                                               # 涵養 (m/年)
    led_i = read_ledger('tarama')
    s_i = led_i['vol_gw_m3']
    tt_i = led_i['time_s'] / YR
    a_i = float(landm.sum()) * DX * DX
    t_i = (s_i[0] - s_i[-1]) / (ri * a_i)                  # (年)

    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6))
    ax = axs[0]
    rr = np.linspace(0, 1, 200)
    ax.plot(rr, np.sqrt(1 - rr ** 2), color='0.15', lw=1.2, label=T('√(1 − r²)(Dupuit–Ghyben–Herzberg の解の形)',
                                                                  '√(1 − r²) (shape of the Dupuit–Ghyben–Herzberg solution)'))
    ax.plot(r_l, dep_l / dep_l[r_l.argmin()], 'o', ms=5, mfc='w', mec='#d95f02', mew=1.3,
            label=T('水槽(半幅 1.1 m、中央の深さ %.2f m)' % dep_l[r_l.argmin()], 'tank (half-width 1.1 m, centre depth %.2f m)' % dep_l[r_l.argmin()]))
    d0 = -zeta[jc, ic]
    ax.plot(r_ew, dep_ew / d0, 's', ms=4, color=C_MODEL, label=T('島の東西の軸(半幅 2843 m、中央の深さ %.1f m)' % d0,
                                                                 'island, east–west axis (half-width 2843 m, centre depth %.1f m)' % d0))
    ax.plot(r_ns, dep_ns / d0, '^', ms=4, color='#00b894', label=T('島の南北の軸(半幅 2055 m)', 'island, north–south axis (half-width 2055 m)'))
    ax.set_xlim(0, 1.1)
    ax.set_ylim(0, 1.12)
    ax.set_xlabel(T('中心からの距離 ÷ 半幅', 'distance from the centre / half-width'))
    ax.set_ylabel(T('界面の深さ ÷ 中央の深さ', 'interface depth / centre depth'))
    ax.set_title(T('(a) 形: 2.2 m の水槽と 5.7 km の島', '(a) Shape: a 2.2 m tank and a 5.7 km island'), loc='left', fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.5, loc='lower left')
    ax = axs[1]
    f_l = (s_l[0] - s_l) / (s_l[0] - s_l[-1])
    f_i = (s_i[0] - s_i) / (s_i[0] - s_i[-1])
    ax.plot(tt_l / t_l, f_l, '-', color='#d95f02', lw=1.5, label=T('水槽(T = %.0f 時間)' % t_l, 'tank (T = %.0f hours)' % t_l))
    ax.plot(tt_i / t_i, f_i, 'o', ms=3.5, color=C_MODEL, label=T('島(T = %.1f 年)' % t_i, 'island (T = %.1f years)' % t_i))
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 1.05)
    ax.plot([0, 1], [0, 1], color='0.6', lw=0.8, ls=':', label=T('雨が全部たまる場合', 'if all the rain stayed'))
    ax.set_xlabel(T('時間 ÷ T(T = 押し出された塩水の量 ÷ (涵養 × 陸の面積))', 'time / T (T = salt water pushed out / (recharge × land area))'))
    ax.set_ylabel(T('押し出された塩水の割合(最後の量に対して)', 'fraction of salt water pushed out (of the final amount)'))
    ax.set_title(T('(b) でき方の速さ: 全層が塩水の初めから', '(b) How fast it forms: from salt water over the full thickness'),
                 loc='left', fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc='lower right')
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'scale.png'), dpi=110)
    plt.close(fig)
    print('--- part3: tank vs island')
    print('  tank: centre depth %.3f m, centre fresh thickness %.3f m, salt pushed out %.4f m3 over %.2f m2, T = %.1f h, run %.0f h = %.1f T'
          % (dep_l[r_l.argmin()], th_l, s_l[0] - s_l[-1], a_l, t_l, tt_l[-1], tt_l[-1] / t_l))
    print('  island: centre depth %.2f m, centre fresh thickness %.2f m, salt pushed out %.3e m3 over %.3e m2, T = %.2f yr, run %.0f yr = %.1f T'
          % (d0, th_i, s_i[0] - s_i[-1], a_i, t_i, tt_i[-1], tt_i[-1] / t_i))
    for target in (0.5, 0.9, 0.99):
        tl = np.interp(target, f_l, tt_l / t_l)
        ti = np.interp(target, f_i, tt_i / t_i)
        print('  fraction %.2f reached at t/T: tank %.2f, island %.2f' % (target, tl, ti))
    dev_l = np.abs(dep_l / dep_l[r_l.argmin()] - np.sqrt(np.clip(1 - r_l ** 2, 0, None)))
    dev_i = np.abs(dep_ew / d0 - np.sqrt(np.clip(1 - r_ew ** 2, 0, None)))
    dev_n = np.abs(dep_ns / d0 - np.sqrt(np.clip(1 - r_ns ** 2, 0, None)))
    print('  shape: max |normalized depth - sqrt(1-r^2)| for r <= 0.8: tank %.3f, island EW %.3f, NS %.3f'
          % (dev_l[r_l <= 0.8].max(), dev_i[r_ew <= 0.8].max(), dev_n[r_ns <= 0.8].max()))
    # 式の中央の深さ d0 = L √(R / (K ε (1 + ε))): 水槽は帯(L = 1.1 m、ε = 0.03。param_steady の salt_rhos = 1030)、
    # 島は楕円の厳密解(実効の半幅 1 / √(1/A² + 1/B²))
    el = 0.03
    d0_l = 1.1 * np.sqrt((rl / 3600.0) / (1.7e-4 * el * (1.0 + el)))
    d0_i = -strack(2.0e-2, 500.0, re=np.zeros(1))[1][0]
    print('  formula centre depth: tank (strip) %.3f m, island (ellipse, L_eff %.0f m) %.2f m'
          % (d0_l, 1.0 / np.sqrt(1.0 / A ** 2 + 1.0 / B ** 2), d0_i))
    # レンズの淡水を雨で満たす時間(淡水の体積 ÷ (涵養 × 陸の面積))と、レンズの厚さと幅の比
    fr_l = float(((hg - hgs)[land]).sum()) * dxl
    fr_i = float(fresh[landm].sum()) * DX * DX
    print('  fresh-water fill time: tank %.1f h, island %.2f yr; aspect (centre thickness / half-width): tank %.3f, island %.4f'
          % (fr_l / (rl * (nyl - 2) * dxl), fr_i / (ri * a_i), th_l / 1.1, th_i / (1.0 / np.sqrt(1.0 / A ** 2 + 1.0 / B ** 2))))


if __name__ == '__main__':
    part1()
    part2()
    part3()
    print('saved', FIGDIR)
