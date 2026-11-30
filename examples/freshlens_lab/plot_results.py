#!/usr/bin/env python3
"""examples/freshlens_lab の図と数表: 計算の淡水域の広がりを石田ら(2016)の観測と比べる。

  python3 plot_results.py        → figs/arrival.png・figs/section.png・figs/steady.png(日本語)
  python3 plot_results.py en     → en/figs/ に英語版

計算の界面 ζ(= 地下の塩水の厚さ Hgs / 有効間隙率)が、センサや採水点の高さを下回った時刻を
「淡水域に入った時刻」とし、論文の Table 4(抵抗値が 1×10^5 Ω を超えた時刻)・Table 2(採水の EC が
2,000 mS/m を下回った最初の時刻。30 分ごとの採水)と比べる。比べるのは貯留槽の水位 0.85 m より下
(飽和帯)のセンサだけ。センサの列 A〜G は仕切板からの距離 0.1〜1.1 m(G が中心)。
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

H = 0.85                       # 貯留槽の水位 (m)
COLX = {'A': 0.1, 'B': 0.2, 'C': 0.3, 'D': 0.5, 'E': 0.7, 'F': 0.9, 'G': 1.1}
RUNS = {'lab': 0.42, 'lab_n38': 0.38, 'lab_n46': 0.46, 'lab_r1030': 0.42}
NX, NY, DX = 16, 45, 0.05
C_FRESH, C_SALT, C_OBS, C_MODEL = '#9ecae1', '#1f4e9c', '#c0392b', '#1f4e9c'


def hm(s):
    s = s.strip()
    if s in ('', '-', 'x'):
        return s
    h, m = s.split(':')
    return int(h) + int(m) / 60.0


def fmt(v):
    if v is None or v == '':
        return '  --  '
    if v == '-' or v == 'n':
        return ' none '
    h = int(v)
    m = int(round((v - h) * 60))
    if m == 60:
        h, m = h + 1, 0
    return f'{h:2d}:{m:02d} '


def read_table4():
    rows = [r for r in csv.reader(open('obs/table4_resistance.csv', encoding='utf-8')) if r and not r[0].startswith('#')]
    head = rows[0]
    out = {}
    for r in rows[1:]:
        out[float(r[0])] = {c: hm(v) for c, v in zip(head[1:], r[1:])}
    return out


def read_table2():
    rows = [r for r in csv.reader(open('obs/table2_ec.csv', encoding='utf-8')) if r and not r[0].startswith('#')]
    head = rows[0]
    times = [hm(t) for t in head[3:]]
    out = {}
    for r in rows[1:]:
        vals = []
        for t, v in zip(times, r[3:]):
            if v.strip() not in ('-', 'x', ''):
                vals.append((t, float(v)))
        first = next((t for t, v in vals if v < 2000.0), None)
        prev = None
        if first is not None:
            before = [t for t, v in vals if t < first]
            prev = max(before) if before else None
        out[r[0]] = dict(x=float(r[1]), y=float(r[2]), first=first, prev=prev, vals=vals)
    return out


def load(tag, sy):
    """界面 ζ(列平均)の時系列。行 j の陸のセル中心は仕切板から j·Δx"""
    res = f'result_{tag}'
    frames = sorted(int(f[3:7]) for f in os.listdir(res) if f.startswith('Hgs') and f.endswith('.bil')
                    and f[3:7].isdigit() and int(f[3:7]) < 9998)
    x = np.arange(NY) * DX
    Z, E, t = [], [], []
    for k in frames:
        hgs = np.fromfile(os.path.join(res, f'Hgs{k:04d}.bil'), dtype='<f4').reshape(NY, NX).astype(float)
        hg = np.fromfile(os.path.join(res, f'Hg{k:04d}.bil'), dtype='<f4').reshape(NY, NX).astype(float)
        Z.append(hgs[:, 2:NX - 2].mean(axis=1) / sy)      # 角の列(壁と貯留槽の接する列)を除く平均
        E.append(hg[:, 2:NX - 2].mean(axis=1) / sy)
        t.append(k / 60.0)                                  # 出力は 1 分ごと
    return x, np.array(t), np.array(Z), np.array(E)


def arrival(x, t, Z, xs, zs):
    """界面が高さ zs を下回った時刻 (h)。下回らなければ 'n'"""
    zt = np.array([np.interp(xs, x[1:-1], Zk[1:-1]) for Zk in Z])
    idx = np.where(zt < zs)[0]
    if len(idx) == 0:
        return 'n'
    k = idx[0]
    if k == 0:
        return 0.0
    return t[k - 1] + (t[k] - t[k - 1]) * (zt[k - 1] - zs) / (zt[k - 1] - zt[k])


def descent_rate(times):
    """(時刻, 高さ) の組の最小二乗の下降速度 (m/h)"""
    tt = np.array([p[0] for p in times])
    zz = np.array([p[1] for p in times])
    return -np.polyfit(tt, zz, 1)[0]


def main():
    t4 = read_table4()
    t2 = read_table2()
    data = {k: load(k, sy) for k, sy in RUNS.items()}
    heights = sorted([z for z in t4 if z < H], reverse=True)

    # ---- 数表(標準出力。README の表の元)
    x, t, Z, E = data['lab']
    print('--- Table 4 (resistance > 1e5 ohm): observed / model (lab, n = 0.42), h:mm; "none" = not within 4.5 h')
    print('height ' + ''.join(f'      {c} (x={COLX[c]:.1f})  ' for c in COLX))
    lead = {c: [] for c in COLX}
    for zs in heights:
        line = f'{zs:.3f} '
        for c in COLX:
            o = t4[zs][c]
            m = arrival(x, t, Z, COLX[c], zs)
            line += f' {fmt(o)}/{fmt(m)}'
            if o not in ('', '-') and m != 'n':
                lead[c].append(o - m)
        print(line)
    print('--- mean lead of the model (observed - model, hours), Table 4, sensors below 0.85 m')
    for c in COLX:
        v = lead[c]
        print(f'  {c}: {np.mean(v):.2f} h (n = {len(v)}, range {min(v):.2f} - {max(v):.2f})' if v else f'  {c}: no pairs')
    print('--- Table 2 (EC < 2,000 mS/m; first sample, previous sample) / model arrival (lab)')
    for k, d in t2.items():
        if d['y'] > H:
            continue
        m = arrival(x, t, Z, d['x'], d['y'])
        print(f'  {k}: x={d["x"]:.3f} y={d["y"]:.3f} obs first {fmt(d["first"])} (previous sample {fmt(d["prev"])})'
              f' model {fmt(m)}')
    print('--- descent rate of the fresh-water front in column G (centre), m/h, sensors 0.825-0.545 m')
    obs_g = [(t4[z]['G'], z) for z in heights if 0.5 < z < 0.84 and t4[z]['G'] not in ('', '-')]
    print(f'  observed {descent_rate(obs_g):.3f}')
    for k, sy in RUNS.items():
        xx, tt, ZZ, EE = data[k]
        mod = [(arrival(xx, tt, ZZ, 1.1, z), z) for z in heights if 0.5 < z < 0.84]
        mod = [p for p in mod if p[0] != 'n']
        print(f'  model {k:10s} {descent_rate(mod):.3f}   (centre interface at 4.5 h {np.interp(1.1, xx, ZZ[-1]):.3f} m,'
              f' water table {np.interp(1.1, xx, EE[-1]):.3f} m)')

    # ---- 図 1: 列ごとの到達時刻
    zfine = np.linspace(0.40, 0.849, 80)
    fig, axs = plt.subplots(1, 7, figsize=(15, 4.4), sharey=True)
    for ax, c in zip(axs, COLX):
        curves = {}
        for k in RUNS:
            xx, tt, ZZ, EE = data[k]
            a = [arrival(xx, tt, ZZ, COLX[c], z) for z in zfine]
            curves[k] = np.array([np.nan if v == 'n' else v for v in a], float)
        ax.fill_betweenx(zfine, curves['lab_n38'], curves['lab_n46'], color=C_FRESH, alpha=0.7, lw=0,
                         label=T('計算(有効間隙率 0.38〜0.46)', 'model (effective porosity 0.38-0.46)'))
        ax.plot(curves['lab'], zfine, color=C_MODEL, lw=2, label=T('計算(0.42)', 'model (0.42)'))
        ob = [(t4[z][c], z) for z in sorted(t4, reverse=True) if t4[z][c] not in ('', '-')]
        ax.plot([o[0] for o in ob], [o[1] for o in ob], 'o', color=C_OBS, ms=5,
                label=T('観測: 抵抗値 > 1e5 Ω(Table 4)', 'observed: resistance > 1e5 Ω (Table 4)'))
        for k, d in t2.items():
            if abs(d['x'] - COLX[c]) < 0.06 and d['first'] is not None:
                ax.plot([d['prev'] if d['prev'] is not None else 0.0, d['first']], [d['y'], d['y']], '-', color='0.2', lw=1)
                ax.plot(d['first'], d['y'], 's', mfc='white', mec='0.2', ms=6,
                        label=T('観測: EC < 2,000 mS/m(Table 2。線は直前の採水から)',
                                'observed: EC < 2,000 mS/m (Table 2; line from the previous sample)'))
        ax.axhline(H, color='0.5', lw=0.8, ls='--')
        ax.set_title(f'{c}  x = {COLX[c]:.1f} m', fontsize=9)
        ax.set_xlim(0, 4.6)
        ax.set_ylim(0.38, 0.98)
        ax.grid(alpha=0.3)
        ax.set_xlabel(T('経過時間 (h)', 'time (h)'))
    axs[0].set_ylabel(T('底面からの高さ (m)', 'height above the tank bottom (m)'))
    h, l = axs[-1].get_legend_handles_labels()
    for a in axs[:-1]:
        hh, ll = a.get_legend_handles_labels()
        h += hh; l += ll
    d = dict(zip(l, h))
    fig.legend(d.values(), d.keys(), loc='upper center', ncol=4, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(os.path.join(FIGDIR, 'arrival.png'), dpi=110)
    plt.close(fig)

    # ---- 図 2: 1・2・3・4 時間の断面
    fig, axs = plt.subplots(1, 4, figsize=(15, 3.6), sharey=True)
    xx, tt, ZZ, EE = data['lab']
    for ax, th in zip(axs, [1, 2, 3, 4]):
        k = int(np.argmin(np.abs(tt - th)))
        land = slice(1, NY - 1)
        ax.fill_between(xx[land], ZZ[k][land], EE[k][land], color=C_FRESH, alpha=0.8, lw=0,
                        label=T('計算の淡水域(0.42)', 'model fresh water (0.42)'))
        ax.fill_between(xx[land], 0.0, ZZ[k][land], color=C_SALT, alpha=0.35, lw=0,
                        label=T('計算の塩水域', 'model salt water'))
        # 観測: 各列で t までに淡水になった最も低いセンサ(Table 4)
        for c in COLX:
            fresh = [z for z in t4 if t4[z][c] not in ('', '-') and t4[z][c] <= th + 1e-9 and z < H]
            salt = [z for z in t4 if (t4[z][c] == '-' or (t4[z][c] != '' and t4[z][c] > th + 1e-9)) and z < H]
            for xc in {COLX[c], 2.2 - COLX[c]}:
                if fresh:
                    ax.plot(xc, min(fresh), 'v', color=C_OBS, ms=7,
                            label=T('観測: 淡水になった最も低いセンサ', 'observed: lowest sensor already fresh'))
                if salt:
                    ax.plot(xc, max(salt), '^', mfc='white', mec=C_OBS, ms=7,
                            label=T('観測: まだ塩水の最も高いセンサ', 'observed: highest sensor still saline'))
        ax.axhline(H, color='0.5', lw=0.8, ls='--')
        ax.set_title(T(f'{th} 時間後', f'after {th} h'), fontsize=9)
        ax.set_xlim(0, 2.2)
        ax.set_ylim(0.3, 1.0)
        ax.grid(alpha=0.3)
        ax.set_xlabel(T('仕切板からの距離 (m)', 'distance from the partition (m)'))
    axs[0].set_ylabel(T('底面からの高さ (m)', 'height above the tank bottom (m)'))
    h, l = [], []
    for a in axs:
        hh, ll = a.get_legend_handles_labels()
        h += hh; l += ll
    d = dict(zip(l, h))
    fig.legend(d.values(), d.keys(), loc='upper center', ncol=4, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.savefig(os.path.join(FIGDIR, 'section.png'), dpi=110)
    plt.close(fig)

    # ---- 図 3: 1/10 の降雨の定常(論文 §5.2)
    nx2, ny2, dx2, sy2 = 8, 23, 0.1, 0.42
    res = 'result_steady'
    k = max(int(f[3:7]) for f in os.listdir(res) if f.startswith('Hgs') and f[3:7].isdigit() and int(f[3:7]) < 9998)
    hgs = np.fromfile(os.path.join(res, f'Hgs{k:04d}.bil'), dtype='<f4').reshape(ny2, nx2).astype(float)
    hg = np.fromfile(os.path.join(res, f'Hg{k:04d}.bil'), dtype='<f4').reshape(ny2, nx2).astype(float)
    xs = np.arange(ny2) * dx2
    zm = hgs[:, 2:nx2 - 2].mean(axis=1) / sy2
    em = hg[:, 2:nx2 - 2].mean(axis=1) / sy2
    L, K, N, gam = 2.2, 1.7e-4, 6.8 / 3.6e6, 0.03
    xa = np.linspace(0, L, 401)
    ea = H + np.sqrt(gam * N * (L * xa - xa * xa) / ((1 + gam) * K))   # 論文の式 (5)(6)(井内ら 2000)
    za = H - (ea - H) / gam                                            # 式 (7)
    print('--- steady state with 1/10 of the rain (paper §5.2): interface at x = 1.1 m')
    print(f'  paper equations (5)-(7) with the paper\'s values: {np.interp(1.1, xa, za):.3f} m (water table {np.interp(1.1, xa, ea):.4f} m)')
    print(f'  value stated in the paper: 0.15 m')
    print(f'  model (dx = 0.1 m, 600 h): {np.interp(1.1, xs[1:-1], zm[1:-1]):.3f} m (water table {np.interp(1.1, xs[1:-1], em[1:-1]):.4f} m)')
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    ax.fill_between(xa, za, ea, color=C_FRESH, alpha=0.7, lw=0, label=T('淡水(論文の式 (5)〜(7))', 'fresh water (equations (5)-(7) of the paper)'))
    ax.fill_between(xa, 0, za, color=C_SALT, alpha=0.35, lw=0, label=T('塩水(論文の式)', 'salt water (the equations)'))
    ax.plot(xs[1:-1], em[1:-1], 'o', color=C_OBS, ms=4, label=T('計算の水位', 'model water table'))
    ax.plot(xs[1:-1], zm[1:-1], 's', mfc='none', mec=C_OBS, ms=4, label=T('計算の界面', 'model interface'))
    ax.plot([1.1], [0.15], '*', color='k', ms=10, label=T('論文に記載の値 0.15 m', 'value stated in the paper, 0.15 m'))
    ax.axhline(H, color='0.5', lw=0.8, ls='--')
    ax.set_xlim(0, L)
    ax.set_ylim(0, 1.0)
    ax.grid(alpha=0.3)
    ax.set_xlabel(T('仕切板からの距離 (m)', 'distance from the partition (m)'))
    ax.set_ylabel(T('底面からの高さ (m)', 'height above the tank bottom (m)'))
    ax.set_title(T('降雨 6.8 mm/h(実験の 1/10)の定常(600 時間)', 'steady state with 6.8 mm/h (1/10 of the experiment), 600 h'), fontsize=9)
    ax.legend(fontsize=7, loc='lower center')
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'steady.png'), dpi=110)
    plt.close(fig)
    print('saved', FIGDIR)


if __name__ == '__main__':
    main()
