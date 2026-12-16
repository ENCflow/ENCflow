#!/usr/bin/env python3
"""test/lava の図(./Run.sh の後に回す)。

    python3 Fig.py        # figs/ に日本語版
    python3 Fig.py en     # en/figs/ に英語版

- figs/setup.webp      : 配置図(等温の構成)。(a) 平坦床の中央の噴火口(構成 1・4。相似解の半径・ドームの半径・
                        構成 4 の扇形)、(b) 斜面の列噴火口と検定窓(構成 2・3)、(c) 段(壁)の前の噴火口(構成 5・6)、
                        (d)(e) 0° と 45° の谷(構成 11)、(f) 45° の 1 セル幅の谷のセルの 8 方向のエッジ
- figs/setup_temp.webp : 配置図(温度モードの構成)。(a) 静止した層の冷却(構成 7)、(b) 噴出温度の違う 2 つの火口
                        (構成 8)、(c)(f) 一様な斜面と噴出率(構成 9・9n・9r)、(d)(e) 0° と 45° のシート流と検定の線
                        (構成 10・10d)
- figs/lava.webp       : 等温の構成の結果。Huppert の溶岩厚と広がりの半径(構成 1)、斜面の停止厚(構成 2)、
                        塑性ドームの断面と平面(構成 4・4')、壁の前の固化(構成 5)
- figs/temp.webp       : 温度モードの結果。静止した層の温度(構成 7)、冷えて止まった堆積(構成 9・9n)、
                        熱の境目の幅の増え方と横断の拡散係数(構成 10・10d)
- figs/chan.webp       : 谷の通水能(構成 11)。45° の 3 セル幅の谷の溶岩厚、谷に沿う溶岩厚、通水能の比 k

数値は save*/・result*/・param*.txt と、Check_lava.py・make_init.py の定数(Check_lava.py は import すると
動くので、ast で最上位の代入を読む)から取る。
"""
import ast
import math
import operator
import os
import re
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Scripts'))
import figlib as F  # noqa: E402
from figlib import T  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Circle, Patch, Wedge  # noqa: E402

LAVA = '#f6b48f'        # 溶けた溶岩(配置図)
LAVA_LINE = '#c8502a'   # 溶岩の面(配置図)
SOLID = '#a98572'       # 固化した溶岩


def path(*p):
    return os.path.join(HERE, *p)


def consts(name):
    """スクリプトの最上位の代入のうち、定数と定数の四則・math.sqrt で書いたもの。"""
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
           ast.Pow: operator.pow}
    env = {}

    def ev(n):
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Tuple):
            return tuple(ev(e) for e in n.elts)
        if isinstance(n, ast.Dict):
            return {ev(k): ev(v) for k, v in zip(n.keys, n.values)}
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        if isinstance(n, ast.Name) and n.id in env:
            return env[n.id]
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'sqrt'
                and len(n.args) == 1):
            return math.sqrt(ev(n.args[0]))
        raise ValueError
    for node in ast.parse(open(path(name), encoding='utf-8').read()).body:
        if not isinstance(node, ast.Assign):
            continue
        for tg in node.targets:
            pairs = ([(tg, node.value)] if isinstance(tg, ast.Name) else
                     list(zip(tg.elts, node.value.elts)) if isinstance(tg, ast.Tuple) and
                     isinstance(node.value, ast.Tuple) else [])
            for t, v in pairs:
                try:
                    env[t.id] = ev(v)
                except (ValueError, KeyError, TypeError, ZeroDivisionError):
                    pass
    return env


def nml(pfile, key):
    m = re.search(r'^\s*%s\s*=\s*([^!\n]+)' % re.escape(key), open(path(pfile), encoding='utf-8').read(), re.M)
    return float(m.group(1).strip().strip("'\""))


def lv_cells(pfile):
    """param の lv_cell(1:2,k,1) = i, j の並び(噴火口のセル)"""
    txt = open(path(pfile), encoding='utf-8').read()
    return [(int(i), int(j)) for i, j in re.findall(r'^\s*lv_cell\(1:2,\s*\d+,\s*\d+\)\s*=\s*(\d+)\s*,\s*(\d+)', txt, re.M)]


C = consts('Check_lava.py')
G = C['GG']


# ---------------- save(lavaflow.dat・state.dat・lavaflow_temp.dat の RLE)----------------
def _rec(f):
    n = struct.unpack('<i', f.read(4))[0]
    p = f.read(n)
    f.read(4)
    return p


def _rle(f, ntot):
    n, nrun = struct.unpack('<2q', _rec(f))
    runs = struct.unpack('<%dq' % (2 * nrun), _rec(f))
    raw = _rec(f)
    packed = struct.unpack('<%dd' % (len(raw) // 8), raw)
    out = np.zeros(n)
    i = k = 0
    for r in range(nrun):
        i += runs[2 * r]
        lit = runs[2 * r + 1]
        out[i:i + lit] = packed[k:k + lit]
        i += lit
        k += lit
    return out


def load_hl(sd, nx, ny):
    """溶岩厚(行 0 が j = 1 = 北の行。出力の行列と同じ向き)"""
    with open(path(sd, 'lavaflow.dat'), 'rb') as f:
        return _rle(f, nx * ny).reshape(ny, nx)


def load_tl(sd, nx, ny):
    with open(path(sd, 'lavaflow_temp.dat'), 'rb') as f:
        return _rle(f, nx * ny).reshape(ny, nx)


def load_state(sd, nx, ny):
    with open(path(sd, 'state.dat'), 'rb') as f:
        return {k: _rle(f, nx * ny).reshape(ny, nx) for k in ('h', 'z', 'hrs', 'hg', 'sd', 'hs')}


def frames(rdir):
    """FILENUMBER.csv の (番号, 時刻 s)。9000 番台(最終・統計)は除く。"""
    out = []
    for line in open(path(rdir, 'FILENUMBER.csv')):
        if line.startswith('#'):
            continue
        k, _, t, _ = [s.strip() for s in line.split(',')]
        if int(k) < 9000:
            out.append((int(k), float(t)))
    return out


def r_area(h, eps, area=1.0):
    return math.sqrt((h > eps).sum() * area / math.pi)


def matplotlib_cmap(*colors):
    return ListedColormap(list(colors))


# ---------------- 構成ごとの量(Check_lava.py と同じ式・定数)----------------
def huppert_rn(t):
    nu = C['VISC1'] / C['RHO1']
    return 0.715 * (G * C['Q1'] ** 3 / (3.0 * nu)) ** 0.125 * np.sqrt(t)


def vin_steps(q, dt, tsup, tt, ton=0.0):
    """注入量(tick 時刻 it*dt が [ton, tsup) の間だけ q*dt を足す。Check_lava.py と同じ)"""
    nt = round(tt / dt)
    return sum(q * dt for it in range(1, nt + 1) if ton <= it * dt < tsup)


HINF2 = C['TAUY2'] / (C['RHO2'] * G * C['ST2'])
A4 = 2.0 * C['TAUY4'] / (C['RHO4'] * G)
V4 = vin_steps(C['Q4'], C['DT4'], C['TSUP4'], C['TT4'])
R4 = (V4 / ((8.0 * math.pi / 15.0) * math.sqrt(A4))) ** 0.4
H4 = math.sqrt(A4 * R4)


def stop_thickness_vsol():
    """速度閾値 v_sol で止まる厚さの見積り: 平均の速さ q/h = v_sol となる h(構成 2。式は README の理論)"""
    eta, vsol = nml('param_ty.txt', 'lv_visc'), nml('param_ty.txt', 'lv_vsol')
    rg, s = C['RHO2'] * G, C['ST2']
    h = HINF2
    for _ in range(100):
        h = HINF2 + math.sqrt(6.0 * eta * vsol * h / (rg * s * (2.0 * h + HINF2)))
    return h


def dome_sectors(hl):
    """Check_lava.py dome (2) と同じ扇形の面積等価半径(格子軸・斜め)"""
    n, d = C['NX4'], C['DX4']
    ii = (np.arange(n) + 1 - C['IC4']) * d
    X, Y = np.meshgrid(ii, (np.arange(n) + 1 - C['JC4']) * d)
    r = np.hypot(X, Y)
    th = np.degrees(np.arctan2(np.abs(Y), np.abs(X)))
    wet = hl > C['HL_EPS4']
    nax = (wet & (r > 0) & ((th < 22.5) | (th > 67.5))).sum()
    ndg = (wet & (th >= 22.5) & (th <= 67.5)).sum()
    return math.sqrt(2 * nax * d * d / math.pi), math.sqrt(2 * ndg * d * d / math.pi)


def cool_flux(t):
    ta, eps, hc = C['TA7'], C['EPS7'], C['HC7']
    return eps * C['SIGMA'] * ((t + C['TK0']) ** 4 - (ta + C['TK0']) ** 4), hc * (t - ta)


def cool_be(t0):
    """m_lavaflow の cool_be と同じ後退 Euler の 1 段(Check_lava.py と同じ)"""
    h, dtw, rhocp, ta = C['H7'], C['DTW7'], C['RHO7'] * C['CP7'], C['TA7']
    c = dtw / rhocp
    t = t0
    for _ in range(50):
        tk = t + C['TK0']
        hv = h * (t - t0) + c * (C['EPS7'] * C['SIGMA'] * (tk ** 4 - (ta + C['TK0']) ** 4) + C['HC7'] * (t - ta))
        hd = h + c * (4.0 * C['EPS7'] * C['SIGMA'] * tk ** 3 + C['HC7'])
        dd = hv / hd
        t = max(t - dd, ta)
        if abs(dd) <= 4.0 * 2.220446049250313e-16 * tk:
            break
    return min(t, t0)


def cool_series():
    """後退 Euler の漸化式(更新ごと)と、固化する更新の番号"""
    tbe = [C['TV7']]
    while True:
        tbe.append(cool_be(tbe[-1]))
        if tbe[-1] <= C['TSOL7']:
            return np.array(tbe), len(tbe) - 1


def cool_exact(tend, h=0.5):
    """冷却の式の厳密解(RK4、刻み 0.5 s。Check_lava.py と同じ)を、10 s ごとの値で返す"""
    rhocp = C['RHO7'] * C['CP7']
    f = lambda x: -sum(cool_flux(x)) / (rhocp * C['H7'])  # noqa: E731
    t, tt, out = C['TV7'], 0.0, [(0.0, C['TV7'])]
    while tt < tend - 1e-9:
        k1 = f(t)
        k2 = f(t + 0.5 * h * k1)
        k3 = f(t + 0.5 * h * k2)
        k4 = f(t + h * k3)
        t += h * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
        tt += h
        if abs(tt / C['DTW7'] - round(tt / C['DTW7'])) < 1e-9:
            out.append((tt, t))
    return np.array(out)


def run_profile(tag, z0):
    """構成 9・9n の行平均の堆積厚(dz + hl)と流れの長さ L(Check_lava.py と同じ数え方)"""
    nx, ny, d = C['NX9'], C['NY9'], C['DX9']
    s = load_state('save_' + tag, nx, ny)
    h = load_hl('save_' + tag, nx, ny)
    col = (s['z'] - z0 + h).mean(axis=0)
    front = max(i + 1 for i in range(nx) if col[i] > C['DZ_RUN'])
    return col, (front - C['IV9']) * d


def sigma45(hl, tl, m):
    """Check_lava.py xdiff の境目の幅 σ と、境目の両側のセルの厚さの平均"""
    nb, d = C['NB10'], C['DX10']
    th_h, th_c = C['TV10']
    dn = math.sqrt(2.0) * d
    acc, hb = 0.0, []
    for i in range(1, nb + 1):
        j = m - i
        if j < 1 or j > nb:
            continue
        n = (i - j) * d / math.sqrt(2.0)
        if hl[j - 1, i - 1] <= 0.0 or abs(n) > C['NWIN45']:
            continue
        th = (tl[j - 1, i - 1] - th_c) / (th_h - th_c)
        acc += th * (1.0 - th) * dn
        if abs(i - j) == 1:
            hb.append(hl[j - 1, i - 1])
    return math.sqrt(math.pi) * acc, sum(hb) / len(hb)


def sigma0(hl, tl, i):
    """Check_lava.py xdiff8 の 0° の境目の幅 σ(列 i の上の行の向き)と、中央の 2 行の厚さの平均"""
    ny, d = C['NY10'], C['DX10']
    th_h, th_c = C['TV10']
    th = (tl[:, i - 1] - th_c) / (th_h - th_c)
    return (math.sqrt(math.pi) * float((th * (1.0 - th)).sum()) * d,
            0.5 * (hl[ny // 2 - 1, i - 1] + hl[ny // 2, i - 1]))


def xdiff(tag):
    """(s のリスト, σ のリスト, D⊥/(u Δx))。0° は列 IST0、45° は反対角線 MST45 で測る"""
    d = C['DX10']
    if tag.startswith('x45'):
        nb = C['NB10']
        hl, tl = load_hl('save_' + tag, nb, nb), load_tl('save_' + tag, nb, nb)
        sg, hs = zip(*[sigma45(hl, tl, m) for m in C['MST45']])
        ss = [(m - C['MV45']) * d / math.sqrt(2.0) for m in C['MST45']]
        q = C['Q10']['x45'] / (14 * math.sqrt(2.0) * d)
    else:
        hl = load_hl('save_' + tag, C['NX10'], C['NY10'])
        tl = load_tl('save_' + tag, C['NX10'], C['NY10'])
        sg, hs = zip(*[sigma0(hl, tl, i) for i in C['IST0']])
        ss = [(i - 3) * d for i in C['IST0']]
        q = C['Q10']['x0'] / (10 * d)
    u = q / (sum(hs) / len(hs))
    return ss, sg, (u * (sg[-1] ** 2 - sg[0] ** 2) / (2.0 * (ss[-1] - ss[0]))) / (u * d)


def fcross(phi):
    c, sn = abs(math.cos(phi)), abs(math.sin(phi))
    return 0.5 * (c * sn * sn + sn * c * c)


def d9_theory(phi, d=1.0 / 3.0):
    return (1.0 - d) * fcross(phi) + d * math.sqrt(2.0) * fcross(phi - math.pi / 4.0)


def chan_k(tag):
    """Check_lava.py chan の通水能の比 k と、谷に沿う距離 s ごとの平均の溶岩厚"""
    nx, ny, w = C['CH11'][tag]
    d = C['DX11']
    hl = load_hl('save_' + tag, nx, ny)
    m = (w - 1) // 2
    c11 = C['RHO11'] * G / (3.0 * C['VISC11'])
    if tag.startswith('ch0'):
        weff = w * d
        rows = hl[C['J011'] - 1 - m:C['J011'] + m, :]
        st = rows[:, C['IST11'][0] - 1:C['IST11'][1]].ravel()
        s = (np.arange(1, nx + 1) - 3) * d
        prof = rows.mean(axis=0)
    else:
        weff = w * d / math.sqrt(2.0)
        I, J = np.meshgrid(np.arange(1, nx + 1), np.arange(1, ny + 1))
        band = np.abs(I - J) <= m
        st = hl[band & (I + J >= C['PST11'][0]) & (I + J <= C['PST11'][1])]
        ms = np.arange(2, nx + ny + 1)
        prof = np.array([hl[band & (I + J == k)].mean() if (band & (I + J == k)).any() else np.nan for k in ms])
        s = (ms - 8.5) * d / math.sqrt(2.0)
    qq = float('%.6f' % (c11 * C['ST11'] * weff))
    h = st.mean()
    return qq / (weff * c11 * h ** 3 * C['ST11']), s, prof, h


# =====================================================================================================
def setup():
    fig = plt.figure(figsize=(11.0, 8.4))
    gs = fig.add_gridspec(2, 3, hspace=0.62, wspace=0.34)

    # (a) 構成 1・4: 平坦床と中央の噴火口
    ax = fig.add_subplot(gs[0, 0])
    L1 = C['NX1'] * C['DX1']
    xc = (C['IC4'] - 0.5) * C['DX4']
    F.rect(ax, 0, 0, L1, L1, F.GROUND, ec=F.WALL, lw=1.0, zorder=0)
    for k in range(4):
        ax.add_patch(Wedge((xc, xc), R4 * 1.3, 22.5 + 90 * k, 67.5 + 90 * k, color=F.WINDOW, lw=0, zorder=1,
                           label=T('構成 4 判定 (2) の斜めの扇形', 'configuration 4, check (2): diagonal sectors')
                           if k == 0 else None))
    rn = float(huppert_rn(C['T1']))
    ax.add_patch(Circle((xc, xc), rn, fill=False, ec=F.SERIES[0], lw=1.4, zorder=3,
                        label=T('構成 1: 相似解の半径 r_N(%.0f s) = %.2f m' % (C['T1'], rn),
                                'configuration 1: similarity radius r_N(%.0f s) = %.2f m' % (C['T1'], rn))))
    ax.add_patch(Circle((xc, xc), R4, fill=False, ec=F.SERIES[1], lw=1.4, ls='--', zorder=3,
                        label=T('構成 4: ドームの半径 R = %.2f m' % R4, 'configuration 4: dome radius R = %.2f m' % R4)))
    F.probe(ax, xc, xc)
    F.label(ax, xc + 1.5, xc + 1.2, T('噴火口 (31, 31)', 'vent (31, 31)'), ha='left', va='bottom')
    F.dim(ax, (0, -4), (L1, -4), T('%.0f m(Δx = %.0f m)', '%.0f m (Δx = %.0f m)') % (L1, C['DX1']))
    ax.set_xlim(-2, L1 + 2)
    ax.set_ylim(-8, L1 + 2)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.19), fontsize=7.5)
    ax.set_title(T('(a) 構成 1・4・4\': 平坦床、中央の噴火口', '(a) Config. 1, 4, 4\': central vent'))

    # (b) 構成 2・3: 斜面の列噴火口と検定窓
    ax = fig.add_subplot(gs[0, 1])
    n2, d2 = C['NX2'], C['DX2']
    x2 = (np.arange(n2) + 0.5) * d2
    F.section(ax, x2, C['ST2'] * (C['LX2'] - x2), zmin=-3.0, cells=False)
    ax.axvspan((C['IW1'] - 1) * d2, C['IW2'] * d2, color=F.WINDOW, lw=0, zorder=0)
    F.label(ax, 0.5 * ((C['IW1'] - 1) + C['IW2']) * d2, 19.3,
            T('検定窓\ni = %d〜%d' % (C['IW1'], C['IW2']), 'check window\ni = %d–%d' % (C['IW1'], C['IW2'])),
            ha='center', va='center')
    zv = C['ST2'] * (C['LX2'] - 4.5)
    F.arrow(ax, (4.5, zv + 9.5), (4.5, zv + 0.6), T('列噴火口\ni = 5', 'line vent\ni = 5'),
            text_xy=(6.5, zv + 7.3), ha='left', va='center')
    F.label(ax, 62, 12.5, 'tanθ = %.1f' % C['ST2'], ha='left', va='center')
    ax.set_xlim(0, C['LX2'])
    ax.set_ylim(-3, 32)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(T('(b) 構成 2・3: 斜面の列噴火口', '(b) Config. 2, 3: line vent on a slope'))

    # (c) 構成 5・6: 高さ 10 m の段(壁)の前の噴火口
    ax = fig.add_subplot(gs[0, 2])
    n5, d5, iw = C['NX5'], C['DX5'], C['IWALL5']
    x5 = (np.arange(n5) + 0.5) * d5
    z5 = np.where(np.arange(1, n5 + 1) >= iw, C['ZWALL5'], 0.0)
    F.section(ax, x5, z5, zmin=-2.5, cells=False)
    F.rect(ax, 0, -C['SD06'], (iw - 1) * d5, C['SD06'], F.HIGH, ec=F.GROUND_LINE, lw=0.6, zorder=2, hatch='...')
    F.label(ax, 1.0, -0.5 * C['SD06'], T('構成 6: 土層 %.0f m、地表水 %.0f cm' % (C['SD06'], 100 * C['H06']),
                                         'configuration 6: soil %.0f m, water %.0f cm' % (C['SD06'], 100 * C['H06'])),
            ha='left', va='center', fontsize=7)
    F.rect(ax, (iw - 2) * d5, 0, d5, 0.8, F.SERIES[3], zorder=4)
    iv5 = lv_cells('param_wall.txt')[0][0]
    xv = (iv5 - 0.5) * d5
    F.arrow(ax, (xv, 6.0), (xv, 0.4), T('列噴火口 i = %d' % iv5, 'line vent i = %d' % iv5),
            text_xy=(xv - 1.0, 2.2), ha='right', va='center')
    ax.annotate(T('壁に接する列 i = %d(判定)' % (iw - 1), 'wall column i = %d (checked)' % (iw - 1)),
                xy=((iw - 1.5) * d5, 0.8), xytext=(15.0, 9.0), ha='center', va='center', fontsize=8, color=F.TEXT,
                arrowprops=dict(arrowstyle='-', color=F.TEXT2, lw=0.8, shrinkA=2, shrinkB=1,
                                connectionstyle='angle,angleA=0,angleB=90,rad=0'))
    F.dim(ax, ((iw - 1) * d5 + 4.0, 0), ((iw - 1) * d5 + 4.0, C['ZWALL5']), '%.0f m' % C['ZWALL5'])
    ax.set_xlim(0, n5 * d5)
    ax.set_ylim(-2.5, 12.0)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(T('(c) 構成 5・6: 段(壁)の前の噴火口', '(c) Config. 5, 6: step (wall)'))

    # (d) 構成 11: 0° の谷
    ax = fig.add_subplot(gs[1, 0])
    nx0, ny0, _ = C['CH11']['ch0w3']
    d = C['DX11']
    lx, ly = nx0 * d, ny0 * d
    j0 = C['J011']
    F.rect(ax, 0, 0, lx, ly, F.HIGH, zorder=0)
    y3 = ly - (j0 + 1) * d
    F.rect(ax, 0, y3, lx, 3 * d, F.GROUND, zorder=1)
    F.rect(ax, (C['IST11'][0] - 1) * d, y3, (C['IST11'][1] - C['IST11'][0] + 1) * d, 3 * d, F.WINDOW, zorder=2)
    for yy in (ly - (j0 - 1) * d, ly - j0 * d):
        ax.plot([0, lx], [yy, yy], color=F.GROUND_LINE, lw=0.6, ls=(0, (3, 2)), zorder=3)
    F.rect(ax, 2 * d, y3, d, 3 * d, F.SERIES[1], zorder=4)
    F.arrow(ax, (60, ly / 2), (150, ly / 2))
    F.label(ax, 0.5 * (C['IST11'][0] + C['IST11'][1] - 1) * d, 38.0,
            T('検定の列 i = %d〜%d' % C['IST11'], 'check columns i = %d–%d' % C['IST11']), ha='center', va='bottom')
    F.label(ax, 4.0, 4.0, T('噴火口 i = 3', 'vent i = 3'), ha='left', va='bottom')
    F.label(ax, 496, 4.0, T('谷の外は +20 m', '+20 m outside the valley'), ha='right', va='bottom')
    F.label(ax, 4.0, 51.0, T('3 セル幅: j = 5〜7(色)、1 セル幅: j = 6(破線の間)', '3 cells: j = 5–7 (coloured); '
                             '1 cell: j = 6 (dashes)'), va='top', fontsize=7)
    ax.set_xlim(0, lx)
    ax.set_ylim(0, ly)
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(d) 構成 11: 0° の谷(勾配 0.1)', '(d) Config. 11: valley at 0° (slope 0.1)'))

    # (e) 構成 11: 45° の谷
    ax = fig.add_subplot(gs[1, 1])
    nb = C['CH11']['ch45w3'][0]
    lb = nb * d
    I, J = np.meshgrid(np.arange(1, nb + 1), np.arange(1, nb + 1))
    band = np.abs(I - J) <= 1
    cat = np.where(band, 1, 0)
    cat = np.where(band & (I + J >= C['PST11'][0]) & (I + J <= C['PST11'][1]), 2, cat)
    cat = np.where(band & np.isin(I + J, (8, 9)), 3, cat)
    ax.imshow(cat, origin='upper', extent=[0, lb, 0, lb], interpolation='nearest', vmin=-0.5, vmax=3.5,
              cmap=matplotlib_cmap(F.HIGH, F.GROUND, F.WINDOW, F.SERIES[1]))
    F.arrow(ax, (80, lb - 80), (150, lb - 150))
    F.label(ax, 196, 300, T('|i − j| ≤ 1(3 セル幅)\ni = j(1 セル幅)', '|i − j| ≤ 1 (3 cells wide)\ni = j (1 cell wide)'),
            ha='left', va='center', fontsize=7.5)
    F.label(ax, 222, 150, T('検定の範囲\ni + j = %d〜%d' % C['PST11'], 'check range\ni + j = %d–%d' % C['PST11']),
            ha='left', va='center', fontsize=7.5)
    F.label(ax, 40, 300, T('噴火口\ni + j = 8・9', 'vents\ni + j = 8, 9'), ha='left', va='bottom', fontsize=7.5)
    ax.set_xlim(0, lb)
    ax.set_ylim(0, lb)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(e) 45° の谷(谷の外は +20 m)', '(e) Valley at 45° (+20 m outside)'))

    # (f) 45° の 1 セル幅の谷のセルの 8 方向のエッジ
    ax = fig.add_subplot(gs[1, 2])
    for jj in range(-2, 3):
        for ii in range(-2, 3):
            F.rect(ax, ii - 0.5, -jj - 0.5, 1, 1, F.GROUND if ii == jj else F.HIGH, ec='white', lw=1.2, zorder=1)
    F.links(ax, 0, 0, d=1.0, blocked={'E', 'NE', 'N', 'W', 'SW', 'S'})
    F.label(ax, 0.0, 2.75, T('× は谷の外(壁)へのエッジ', '× : edges into the wall'), ha='center', va='bottom')
    F.note(ax, -2.6, -2.75, T('4 近傍: 軸のエッジ(縦・横)が全て塞がれ、流れない\n9 点(d = 1/3): 斜めのエッジで流れ、塞がれた\n'
                              '軸の配分を斜めのエッジへ振り替える',
                              '4 neighbours: all axis edges are blocked; no flow\n9-point (d = 1/3): flows through the '
                              'diagonal\nedges, which take over the blocked axis shares'), fontsize=7.5, va='top')
    ax.set_xlim(-2.6, 2.6)
    ax.set_ylim(-2.7, 3.2)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(T('(f) 45° の 1 セル幅の谷のセルのエッジ', '(f) Edges of a cell in a 1-cell valley at 45°'))
    F.save(fig, 'setup.webp')


def setup_temp():
    fig = plt.figure(figsize=(11.0, 7.6))
    gs = fig.add_gridspec(2, 3, hspace=0.6, wspace=0.34)

    # (a) 構成 7: 静止した層の冷却
    ax = fig.add_subplot(gs[0, 0])
    n7 = C['NX7']
    x7 = (np.arange(n7) + 0.5) * C['DX7']
    F.section(ax, x7, np.zeros(n7), zmin=-0.6)
    F.rect(ax, 0, 0, n7 * C['DX7'], C['H7'], LAVA, ec=LAVA_LINE, lw=1.0, zorder=4)
    for xx, txt in ((1.0, T('放射', 'radiation')), (3.0, T('対流', 'convection'))):
        F.arrow(ax, (xx, C['H7'] + 0.1), (xx, C['H7'] + 0.9), color=F.SERIES[1])
        F.label(ax, xx, C['H7'] + 1.0, txt, ha='center', va='bottom')
    F.label(ax, 2.0, 0.5 * C['H7'], T('%.0f °C、厚さ %.0f m\n(%d × %d の全セル)' % (C['TV7'], C['H7'], C['NX7'], C['NY7']),
                                     '%.0f °C, %.0f m thick\n(all %d × %d cells)' % (C['TV7'], C['H7'], C['NX7'], C['NY7'])),
            ha='center', va='center')
    F.note(ax, 0.1, 2.8, T('気温 %.0f °C、更新 %.0f s ごと\n固化温度 %.0f °C' % (C['TA7'], C['DTW7'], C['TSOL7']),
                           'air %.0f °C, update every %.0f s\nsolidus %.0f °C' % (C['TA7'], C['DTW7'], C['TSOL7'])),
           va='bottom')
    ax.set_xlim(0, n7 * C['DX7'])
    ax.set_ylim(-0.6, 3.6)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('高さ (m)', 'height (m)'))
    ax.set_title(T('(a) 構成 7・7m: 静止した層の冷却', '(a) Config. 7, 7m: cooling layer at rest'))

    # (b) 構成 8: 2 つの火口
    ax = fig.add_subplot(gs[0, 1])
    lx8, ly8 = C['NX8'] * C['DX8'], C['NY8'] * C['DX8']
    F.rect(ax, 0, 0, lx8, ly8, F.GROUND, ec=F.WALL, lw=1.0, zorder=0)
    for (i, j), tv, col in (((11, 11), C['TV8'][0], F.SERIES[1]), ((31, 11), C['TV8'][1], F.SERIES[0])):
        xv, yv = (i - 0.5) * C['DX8'], ly8 - (j - 0.5) * C['DX8']
        ax.plot([xv], [yv], marker='s', ms=7, color=col, mec='white', zorder=5)
        F.label(ax, xv, yv - 2.2, '(%d, %d)\n%.0f °C' % (i, j, tv), ha='center', va='top')
    F.label(ax, lx8 / 2, ly8 - 1.5, T('%.1f m³/s × %.0f s ずつ' % (C['Q8'], C['TSUP8']),
                                     '%.1f m³/s × %.0f s each' % (C['Q8'], C['TSUP8'])), ha='center', va='top')
    ax.set_xlim(0, lx8)
    ax.set_ylim(0, ly8)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(b) 構成 8・8\': 2 つの火口(平坦床)', '(b) Config. 8, 8\': two vents (flat bed)'))

    # (c) 構成 9: 一様な斜面
    ax = fig.add_subplot(gs[0, 2])
    n9, d9 = C['NX9'], C['DX9']
    x9 = (np.arange(n9) + 0.5) * d9
    F.section(ax, x9, C['ST9'] * (C['LX9'] - x9), zmin=-4.0, cells=False)
    xv = (C['IV9'] - 0.5) * d9
    zv = C['ST9'] * (C['LX9'] - xv)
    F.arrow(ax, (xv, zv + 10), (xv, zv + 0.8), T('列噴火口 i = %d' % C['IV9'], 'line vent i = %d' % C['IV9']),
            text_xy=(xv + 8, zv + 7), ha='left', va='center')
    F.label(ax, 175, 17.5, 'tanθ = %.1f' % C['ST9'], ha='left', va='center')
    F.note(ax, 4, 2.0, T('構成 9n: 地盤に ±1 mm の決まった乱れ', 'configuration 9n:\nfixed ±1 mm noise on the bed'),
           va='bottom', fontsize=7.5)
    ax.set_xlim(0, C['LX9'])
    ax.set_ylim(-4, 46)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.set_title(T('(c) 構成 9・9n・9r: 一様な斜面', '(c) Config. 9, 9n, 9r: uniform slope'))

    # (d) 構成 10: 0° のシート流
    ax = fig.add_subplot(gs[1, 0])
    d = C['DX10']
    lx, ly = C['NX10'] * d, C['NY10'] * d
    F.rect(ax, 0, 0, lx, ly, F.GROUND, zorder=0)
    for i in C['IST0']:
        F.rect(ax, (i - 1) * d, 0, d, ly, F.WINDOW, zorder=1)
    F.rect(ax, 2 * d, ly / 2, d, ly / 2, F.SERIES[1], zorder=2)
    F.rect(ax, 2 * d, 0, d, ly / 2, F.SERIES[0], zorder=2)
    F.label(ax, 3.4 * d, 0.75 * ly, '%.0f °C' % C['TV10'][0], ha='left', va='center')
    F.label(ax, 3.4 * d, 0.25 * ly, '%.0f °C' % C['TV10'][1], ha='left', va='center')
    F.arrow(ax, (190, ly / 2), (280, ly / 2), T('流れ', 'flow'), text_xy=(235, ly / 2 + 5))
    ax.set_xlim(0, lx)
    ax.set_ylim(0, ly)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(d) 構成 10・10d: 0° のシート流', '(d) Config. 10, 10d: sheet flow at 0°'))
    F.note(ax, 0, -0.62, T('噴火口: 列 i = 3 の北半分と南半分(%.0f m³/s ずつ)\n検定の列(色): i = 10・20・30'
                          % C['Q10']['x0'],
                          'vents: north and south halves of column i = 3\n(%.0f m³/s each); check columns '
                          '(coloured): i = 10, 20, 30' % C['Q10']['x0']),
           transform=ax.transAxes, va='top', fontsize=7.5)

    # (e) 構成 10: 45° のシート流
    ax = fig.add_subplot(gs[1, 1])
    nb = C['NB10']
    lb = nb * d
    I, J = np.meshgrid(np.arange(1, nb + 1), np.arange(1, nb + 1))
    cat = np.zeros((nb, nb))
    for m in C['MST45']:
        cat[I + J == m] = 1
    cat[(I + J == C['MV45']) & (I >= 3) & (I <= 16)] = 2
    cat[(I + J == C['MV45']) & (I >= 17) & (I <= 30)] = 3
    ax.imshow(cat, origin='upper', extent=[0, lb, 0, lb], interpolation='nearest', vmin=-0.5, vmax=3.5,
              cmap=matplotlib_cmap(F.GROUND, F.WINDOW, F.SERIES[1], F.SERIES[0]))
    F.arrow(ax, (130, lb - 130), (200, lb - 200), T('流れ', 'flow'), text_xy=(222, lb - 205))
    F.label(ax, 8, 128, '%.0f °C' % C['TV10'][0], ha='left', va='center')
    F.label(ax, 110, 268, '%.0f °C' % C['TV10'][1], ha='left', va='center')
    ax.set_xlim(0, lb)
    ax.set_ylim(0, lb)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(e) 45° のシート流', '(e) Sheet flow at 45°'))
    F.note(ax, 0, -0.22, T('噴火口: 反対角線 i + j = %d の 14 セルずつ(%.1f m³/s ずつ)\n検定の線(色): i + j = 37・43・53・63'
                          % (C['MV45'], C['Q10']['x45']),
                          'vents: 14 cells each on the anti-diagonal i + j = %d\n(%.1f m³/s each); check lines '
                          '(coloured): i + j = 37, 43, 53, 63' % (C['MV45'], C['Q10']['x45'])),
           transform=ax.transAxes, va='top', fontsize=7.5)

    # (f) 構成 9 の噴出率
    ax = fig.add_subplot(gs[1, 2])
    for k, (suf, lab) in enumerate((('', 'Q'), ('4', '4Q'))):
        q, tsup = C['RUNS9'][suf]
        ax.step([0, 0, tsup / 60, tsup / 60, 120], [0, q, q, 0, 0], where='post', color=F.SERIES[k], lw=1.6,
                label=T('構成 9 %s: %.0f m³/s × %.0f 分' % (lab, q, tsup / 60),
                        'configuration 9 %s: %.0f m³/s × %.0f min' % (lab, q, tsup / 60)))
    ax.axvline(30, color=F.TEXT2, lw=0.9, ls=':')
    F.note(ax, 31.5, 6.4, T('構成 9r: 30 分で保存して再開', 'configuration 9r: saved at\n30 min and restarted'),
           va='center')
    F.note(ax, 45, 3.2, T('体積はどちらも 4800 m³\n計算は 120 分まで', '4800 m³ in both\nrun for 120 min'),
           va='center')
    F.grid(ax)
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 9.5)
    ax.set_xlabel(T('時刻 (分)', 'time (min)'))
    ax.set_ylabel(T('総噴出率 (m³/s)', 'total effusion rate (m³/s)'))
    ax.legend(loc='upper right', fontsize=7.5)
    ax.set_title(T('(f) 構成 9 の噴出率', '(f) Effusion rates of config. 9'))
    F.save(fig, 'setup_temp.webp')


# =====================================================================================================
def lava_fig():
    fig, axs = F.figure(2, 3, width=11.0, height=7.4)
    fig.subplots_adjust(hspace=0.42, wspace=0.34)

    # (a) 構成 1 の溶岩厚
    ax = axs[0, 0]
    n1, d1 = C['NX1'], C['DX1']
    h1 = load_hl('save', n1, n1)
    im = ax.imshow(np.ma.masked_where(h1 <= 1e-4, h1), origin='upper', extent=[0, n1 * d1, 0, n1 * d1], cmap='OrRd',
                   vmin=0, vmax=1.3)
    cb = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.03)
    cb.set_label(T('溶岩厚 hl (m)', 'lava thickness hl (m)'))
    xc = (C['IC4'] - 0.5) * d1
    rn = float(huppert_rn(C['T1']))
    ra = r_area(h1, C['HL_EPS'], d1 * d1)
    ax.add_patch(Circle((xc, xc), rn, fill=False, ec=F.THEORY, lw=1.2, ls='--', label=T('相似解 r_N', 'similarity r_N')))
    ax.add_patch(Circle((xc, xc), ra, fill=False, ec=F.SERIES[0], lw=1.2, label=T('計算 r_A(厚さ 1 cm 以上)',
                                                                                'computed r_A (hl > 1 cm)')))
    ax.set_xlim(10, 51)
    ax.set_ylim(10, 51)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.legend(loc='upper left', fontsize=7.5)
    ax.set_title(T('(a) 構成 1: %.0f s 後の溶岩厚' % C['T1'], '(a) Configuration 1: thickness at %.0f s' % C['T1']))

    # (b) 構成 1 の広がりの半径
    ax = axs[0, 1]
    tt = np.linspace(1.0, C['T1'], 200)
    ax.fill_between(tt, (1 - C['TOL_ANA']) * huppert_rn(tt), (1 + C['TOL_ANA']) * huppert_rn(tt), color=F.BAND, lw=0,
                    label=T('判定 (2) の許容 ±10 %', 'check (2) tolerance ±10 %'))
    ax.plot(tt, huppert_rn(tt), color=F.THEORY, lw=1.3, label=T('相似解 r_N ∝ √t', 'similarity r_N ∝ √t'))
    ts, rs = [], []
    for k, t in frames('result'):
        if k == 0:
            continue
        ts.append(t)
        rs.append(r_area(np.loadtxt(path('result', 'Hl%04d.txt' % k)), C['HL_EPS'], d1 * d1))
    ax.plot(ts, rs, 'o', color=F.SERIES[0], ms=6, mec='white', label=T('計算 r_A(厚さ 1 cm 以上)',
                                                                      'computed r_A (hl > 1 cm)'))
    r6 = r_area(h1, 1e-6, d1 * d1)
    ax.plot([C['T1']], [r6], 'D', color=F.SERIES[1], ms=6, mfc='white', mew=1.4,
            label=T('同じ(厚さ 1e-6 m 以上で数える)', 'same, counting hl > 1e-6 m'))
    F.note(ax, 610, 0.6, T('r_A(600 s) = %.2f m(%+.1f %%)\nr(600 s)/r(300 s) = %.3f(√2 = 1.414)'
                           % (ra, 100 * (ra / rn - 1), ra / rs[ts.index(C['T1'] / 2)]),
                           'r_A(600 s) = %.2f m (%+.1f %%)\nr(600 s)/r(300 s) = %.3f (√2 = 1.414)'
                           % (ra, 100 * (ra / rn - 1), ra / rs[ts.index(C['T1'] / 2)])), va='bottom', ha='right')
    F.grid(ax)
    ax.set_xlim(0, C['T1'] + 20)
    ax.set_ylim(0, 15.5)
    ax.set_xlabel('t (s)')
    ax.set_ylabel(T('半径 (m)', 'radius (m)'))
    ax.legend(loc='upper left', fontsize=7.5)
    ax.set_title(T('(b) 構成 1: 広がりの半径', '(b) Configuration 1: spreading radius'))

    # (c) 構成 2 の停止厚
    ax = axs[0, 2]
    n2, ny2, d2 = C['NX2'], C['NY2'], C['DX2']
    x2 = (np.arange(n2) + 0.5) * d2
    s2 = load_state('save_ty', n2, ny2)
    h2 = load_hl('save_ty', n2, ny2)
    dz2 = s2['z'] - C['ST2'] * (C['LX2'] - x2)[None, :]
    F.band(ax, (1 - C['TOL_HINF']) * HINF2, (1 + C['TOL_HINF']) * HINF2,
           label=T('判定 (2) の許容 ±20 %', 'tolerance ±20 %'))
    ax.axvspan((C['IW1'] - 1) * d2, C['IW2'] * d2, color=F.WINDOW, lw=0, zorder=0)
    ax.axhline(HINF2, color=F.THEORY, lw=1.3, label=T('h∞ = τ_y/(ρg tanθ) = %.4f m' % HINF2,
                                                      'h∞ = τ_y/(ρg tanθ) = %.4f m' % HINF2))
    hs = stop_thickness_vsol()
    ax.axhline(hs, color=F.THEORY, lw=1.0, ls='--', label=T('速度閾値を入れた見積り %.4f m' % hs,
                                                            'estimate with v_sol: %.4f m' % hs))
    xs, ys = F.steps(x2, (h2 + dz2).mean(axis=0))
    ax.plot(xs, ys, color=F.SERIES[0], lw=1.5, label=T('計算 hl + dz(行平均)', 'computed hl + dz (row mean)'))
    win = (h2 + dz2)[:, C['IW1'] - 1:C['IW2']]
    F.label(ax, 0.5 * (C['IW1'] - 1 + C['IW2']) * d2, 0.12, T('検定窓\n平均 %.4f m' % win.mean(),
                                                             'window\nmean %.4f m' % win.mean()), ha='center',
            va='center')
    F.grid(ax)
    ax.set_xlim(0, 60)
    ax.set_ylim(0, 0.75)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('厚さ (m)', 'thickness (m)'))
    ax.legend(loc='upper right', fontsize=7)
    ax.set_title(T('(c) 構成 2: 斜面の停止厚', '(c) Configuration 2: stopping thickness'))

    # (d) 構成 4・4' の断面
    ax = axs[1, 0]
    n4, d4, ic = C['NX4'], C['DX4'], C['IC4'] - 1
    rr = np.linspace(0, R4, 300)
    ax.plot(np.r_[-rr[::-1], rr], np.r_[np.sqrt(A4 * (R4 - rr[::-1])), np.sqrt(A4 * (R4 - rr))], color=F.THEORY,
            lw=1.4, label=T('塑性ドーム h² = a(R − r)', 'plastic dome h² = a(R − r)'))
    kk = np.arange(n4) - ic
    for sd, k0, lab in (('save_dome', 0, T('構成 4', 'config. 4')), ('save_dome4', 2, T('構成 4\'', 'config. 4\''))):
        h4 = load_hl(sd, n4, n4)
        ax.plot(kk * d4, h4[ic, :], 'o-', color=F.SERIES[k0], ms=3.2, lw=0.8,
                label=lab + T('・格子軸の向き', ', along an axis'))
        ax.plot(kk * d4 * math.sqrt(2.0), h4[ic + kk, ic + kk], 's--', color=F.SERIES[k0 + 1], ms=3.2, lw=0.8,
                label=lab + T('・斜めの向き', ', along the diagonal'))
    F.grid(ax)
    ax.set_xlim(-24, 24)
    ax.set_ylim(0, 6.4)
    ax.set_xlabel(T('噴火口からの距離 (m)', 'distance from the vent (m)'))
    ax.set_ylabel(T('溶岩厚 hl (m)', 'lava thickness hl (m)'))
    ax.legend(loc='upper left', fontsize=7)
    ax.set_title(T('(d) 構成 4・4\': 静止形の断面', '(d) Configurations 4, 4\': section at rest'))

    # (e) 構成 4 の平面
    ax = axs[1, 1]
    h4 = load_hl('save_dome', n4, n4)
    half = n4 * d4 / 2
    im = ax.imshow(np.ma.masked_where(h4 <= C['HL_EPS4'], h4), origin='upper', extent=[-half, half, -half, half],
                   cmap='OrRd', vmin=0, vmax=4.0)
    cb = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.03)
    cb.set_label(T('溶岩厚 hl (m)', 'lava thickness hl (m)'))
    th = np.linspace(0, 2 * math.pi, 300)
    ax.plot(R4 * np.cos(th), R4 * np.sin(th), color=F.THEORY, lw=1.1, ls='--')
    for a in (22.5, 67.5, 112.5, 157.5):
        ax.plot([-24 * math.cos(math.radians(a)), 24 * math.cos(math.radians(a))],
                [-24 * math.sin(math.radians(a)), 24 * math.sin(math.radians(a))], color=F.TEXT2, lw=0.6, ls=':')
    rax, rdg = dome_sectors(h4)
    F.label(ax, -23, -23.2, T('破線: R = %.2f m\n扇形の等価半径の比 %.3f' % (R4, rdg / rax),
                              'dashed: R = %.2f m\nsector radius ratio %.3f' % (R4, rdg / rax)),
            ha='left', va='bottom', fontsize=7)
    ax.set_xlim(-24, 24)
    ax.set_ylim(-24, 24)
    ax.set_aspect('equal')
    ax.set_xlabel(T('x − x_vent (m)', 'x − x_vent (m)'))
    ax.set_ylabel(T('y − y_vent (m)', 'y − y_vent (m)'))
    ax.set_title(T('(e) 構成 4: 静止形(点線は扇形の境)', '(e) Config. 4: at rest (dotted: sectors)'))

    # (f) 構成 5 の壁の前の固化
    ax = axs[1, 2]
    n5, ny5, d5, iw = C['NX5'], C['NY5'], C['DX5'], C['IWALL5']
    x5 = (np.arange(n5) + 0.5) * d5
    z05 = np.where(np.arange(1, n5 + 1) >= iw, C['ZWALL5'], 0.0)
    s5 = load_state('save_wall', n5, ny5)
    h5 = load_hl('save_wall', n5, ny5)
    dz5 = s5['z'] - z05[None, :]
    F.section(ax, x5, z05, zmin=-0.3)
    xs, top = F.steps(x5, z05 + dz5.mean(axis=0))
    _, bot = F.steps(x5, z05)
    ax.fill_between(xs, bot, top, where=top > bot + 1e-9, color=SOLID, lw=0, zorder=4,
                    label=T('固化した溶岩 dz(行平均)', 'solidified lava dz (row mean)'))
    wall = dz5[:, iw - 2]
    F.label(ax, 15.5, 1.45, T('壁に接する列 i = %d: dz = %.3f m\n(最大 %.3f m の %.0f %%)\n残る溶岩 hl: 最大 %.0f m'
                              % (iw - 1, wall.min(), dz5.max(), 100 * wall.min() / dz5.max(), h5.max()),
                              'column at the wall i = %d: dz = %.3f m\n(%.0f %% of the maximum %.3f m)\n'
                              'molten lava left: max hl = %.0f m'
                              % (iw - 1, wall.min(), 100 * wall.min() / dz5.max(), dz5.max(), h5.max())),
            ha='left', va='bottom', fontsize=7.5)
    F.grid(ax)
    ax.set_xlim(15, n5 * d5)
    ax.set_ylim(-0.3, 2.2)
    ax.set_xlabel('x (m)')
    ax.set_ylabel(T('標高 (m)', 'elevation (m)'))
    ax.legend(loc='upper left', fontsize=7)
    ax.set_title(T('(f) 構成 5: 壁の前の固化(壁は 10 m)', '(f) Config. 5: solidified at a 10 m wall'))
    F.save(fig, 'lava.webp')


def temp_fig():
    fig, axs = F.figure(2, 2, width=11.0, height=8.0)
    fig.subplots_adjust(hspace=0.36, wspace=0.24)

    # (a) 構成 7 の温度
    ax = axs[0, 0]
    tbe, nsol = cool_series()
    tw = np.arange(len(tbe)) * C['DTW7']
    ex = cool_exact(nsol * C['DTW7'])
    ax.plot(ex[:, 0] / 60.0, ex[:, 1], color=F.THEORY, lw=1.2, ls='--', label=T('厳密解(RK4)', 'exact solution (RK4)'))
    ax.plot(tw / 60.0, tbe, color=F.SERIES[0], lw=1.4, label=T('後退 Euler の漸化式(10 s 刻み)',
                                                                'backward-Euler recurrence (10 s steps)'))
    tf, tl_out, e1, e2 = [], [], 0.0, 0.0
    exd = dict((round(t), v) for t, v in ex)
    for k, t in frames('result_cool'):
        n = round(t / C['DTW7'])
        if k == 0 or n >= nsol:
            continue
        tl = np.loadtxt(path('result_cool', 'Tl%04d.txt' % k))
        tf.append(t)
        tl_out.append(tl.mean())
        e1 = max(e1, float(np.abs(tl - tbe[n]).max()))
        e2 = max(e2, abs((C['TV7'] - tbe[n]) - (C['TV7'] - exd[round(t)])) / (C['TV7'] - exd[round(t)]))
    ax.plot(np.array(tf) / 60.0, tl_out, 'o', color=F.SERIES[0], ms=6, mec='white',
            label=T('計算(分布出力 Tl、全セル一様)', 'computed (output Tl, uniform)'))
    ax.axhline(C['TSOL7'], color=F.TEXT2, lw=0.9, ls=':')
    ax.axvline(nsol * C['DTW7'] / 60.0, color=F.TEXT2, lw=0.9, ls=':')
    F.note(ax, nsol * C['DTW7'] / 60.0 + 1.5, 900, T('更新 %d 回目\n(%.0f s)で\n%.2f °C ≤ %.0f °C\n→ 全セル固化'
                                                      % (nsol, nsol * C['DTW7'], tbe[nsol], C['TSOL7']),
                                                      'update %d\n(%.0f s):\n%.2f °C ≤ %.0f °C\n→ all cells solidify'
                                                      % (nsol, nsol * C['DTW7'], tbe[nsol], C['TSOL7'])),
           va='center')
    F.note(ax, 2, 805, T('出力と漸化式の差 ≤ %.1e °C\n温度の低下の厳密解との相対差 ≤ %.1e' % (e1, e2),
                         'output vs recurrence ≤ %.1e °C\ndrop vs exact solution ≤ %.1e (relative)' % (e1, e2)),
           va='bottom')
    F.grid(ax)
    ax.set_xlim(0, 120)
    ax.set_ylim(780, 1120)
    ax.set_xlabel(T('時刻 (分)', 'time (min)'))
    ax.set_ylabel(T('溶岩の温度 (°C)', 'lava temperature (°C)'))
    ax.legend(loc='upper right', fontsize=7.5)
    ax.set_title(T('(a) 構成 7: 静止した厚さ 1 m の層の温度', '(a) Configuration 7: temperature of a 1 m layer at rest'))

    # (b) 構成 9・9n の堆積
    ax = axs[0, 1]
    n9, d9 = C['NX9'], C['DX9']
    x9 = (np.arange(n9) + 0.5) * d9
    z9 = np.broadcast_to(C['ST9'] * (C['LX9'] - x9), (C['NY9'], n9))
    znz = np.loadtxt(path('wrk_zrunnz.txt'))
    runs = (('run', z9, 0, '-', T('温度モード Q', 'temperature mode Q')),
            ('run4', z9, 1, '-', T('温度モード 4Q', 'temperature mode 4Q')),
            ('runi', z9, 2, '-', T('等温 Q', 'isothermal Q')),
            ('runi4', z9, 3, '-', T('等温 4Q', 'isothermal 4Q')),
            ('runnz', znz, 0, ':', T('構成 9n Q(乱れあり)', 'configuration 9n Q (noise)')),
            ('run4nz', znz, 1, ':', T('構成 9n 4Q(乱れあり)', 'configuration 9n 4Q (noise)')))
    lens = {}
    for tag, z0, k, ls, lab in runs:
        col, ll = run_profile(tag, z0)
        lens[tag] = ll
        xs, ys = F.steps(x9, col)
        ax.plot(xs, ys, color=F.SERIES[k], lw=1.5 if ls == '-' else 1.3, ls=ls, label='%s: L = %.0f m' % (lab, ll))
    ax.axhline(C['DZ_RUN'], color=F.TEXT2, lw=0.8, ls='--')
    F.note(ax, 200, C['DZ_RUN'] + 0.06, T('先端の判定厚 %.2f m' % C['DZ_RUN'], 'front threshold %.2f m' % C['DZ_RUN']))
    F.note(ax, 136, 1.55, T('L(4Q)/L(Q): 温度モード %.2f(許容 > %.1f)\n等温 %.2f(許容 1 ± %.1f)'
                            % (lens['run4'] / lens['run'], C['RATIO_T9'], lens['runi4'] / lens['runi'], C['TOL_I9']),
                            'L(4Q)/L(Q): temperature %.2f (tol. > %.1f)\nisothermal %.2f (tol. 1 ± %.1f)'
                            % (lens['run4'] / lens['run'], C['RATIO_T9'], lens['runi4'] / lens['runi'], C['TOL_I9'])),
           va='bottom')
    F.grid(ax)
    ax.set_xlim(0, 260)
    ax.set_ylim(0, 2.9)
    ax.set_xlabel(T('x (m)(噴火口は x = 10〜15 m)', 'x (m) (vent at x = 10–15 m)'))
    ax.set_ylabel(T('堆積厚 dz + hl(行平均, m)', 'deposit dz + hl (row mean, m)'))
    ax.legend(loc='upper right', fontsize=7, ncol=1)
    ax.set_title(T('(b) 構成 9・9n: 冷えて止まった堆積', '(b) Configurations 9, 9n: deposits after cooling'))

    # (c) 構成 10・10d の σ² の増え方
    ax = axs[1, 0]
    dx = C['DX10']
    cases = (('x45', 'x45m', 0, T('45°・4 近傍', '45°, 4 neighbours'), C['DTH45']),
             ('x45d', 'x45dm', 1, T('45°・9 点', '45°, 9-point'), d9_theory(math.pi / 4.0)),
             ('x0d', 'x0dm', 2, T('0°・9 点', '0°, 9-point'), d9_theory(0.0)))
    dd = {}
    for t1, tm, k, lab, th in cases:
        ss, sg, d1 = xdiff(t1)
        dd[t1] = d1
        ax.plot(ss, np.square(sg), 'o-', color=F.SERIES[k], ms=5, lw=1.3, label=lab + T('・1 次風上', ', 1st-order upwind'))
        s2 = np.array([ss[0], ss[-1]])
        ax.plot(s2, sg[0] ** 2 + 2.0 * th * dx * (s2 - ss[0]), color=F.THEORY, lw=0.9, ls=':',
                label=T('修正方程式の傾き 2D⊥/u', 'modified-equation slope 2D⊥/u') if k == 0 else None)
        ss, sg, dm = xdiff(tm)
        dd[tm] = dm
        ax.plot(ss, np.square(sg), 's--', color=F.SERIES[k], ms=4.5, lw=1.1, mfc='white', label=lab + '・MUSCL'
                if not F.EN else lab + ', MUSCL')
    F.grid(ax)
    ax.set_xlim(0, 150)
    ax.set_ylim(0, 560)
    ax.set_xlabel(T('噴火口からの距離 s (m)', 'distance from the vents s (m)'))
    ax.set_ylabel(T('境目の幅の 2 乗 σ² (m²)', 'squared boundary width σ² (m²)'))
    ax.legend(loc='upper left', fontsize=7, ncol=2)
    ax.set_title(T('(c) 構成 10・10d: 温度の境目の幅の増え方', '(c) Config. 10, 10d: growth of the boundary width'))

    # (d) 横断の拡散係数
    ax = axs[1, 1]
    hl0 = load_hl('save_x0', C['NX10'], C['NY10'])
    tl0 = load_tl('save_x0', C['NX10'], C['NY10'])
    dev0 = 0.0
    for i in C['IST0']:
        for j in range(1, C['NY10'] + 1):
            if hl0[j - 1, i - 1] > 0:
                dev0 = max(dev0, abs(tl0[j - 1, i - 1] - (C['TV10'][0] if j <= C['NY10'] // 2 else C['TV10'][1])))
    items = ((0, 0.0, xdiff('x0')[2], xdiff('x0m')[2], T('0°\n4 近傍', '0°\n4 neighbours')),
             (1, C['DTH45'], dd['x45'], dd['x45m'], T('45°\n4 近傍', '45°\n4 neighbours')),
             (2, d9_theory(0.0), dd['x0d'], dd['x0dm'], T('0°\n9 点', '0°\n9-point')),
             (3, d9_theory(math.pi / 4.0), dd['x45d'], dd['x45dm'], T('45°\n9 点', '45°\n9-point')))
    for x, th, v1, vm, _ in items:
        if th > 0:
            ax.fill_between([x - 0.32, x + 0.32], (1 - C['TOL_D45']) * th, (1 + C['TOL_D45']) * th, color=F.BAND, lw=0,
                            label=T('判定の許容 ±15 %', 'tolerance ±15 %') if x == 1 else None)
        ax.plot([x - 0.32, x + 0.32], [th, th], color=F.THEORY, lw=1.6,
                label=T('理論(1 次風上)', 'theory (1st-order upwind)') if x == 0 else None)
        if x > 0:
            ax.plot([x - 0.32, x + 0.32], [C['RATIO_M45'] * v1] * 2, color=F.SERIES[1], lw=1.0, ls='--',
                    label=T('MUSCL の許容の上限(1 次の 0.25 倍)', 'MUSCL limit (0.25 × 1st order)') if x == 1 else None)
        ax.plot([x - 0.1], [v1], 'o', color=F.SERIES[0], ms=7, mec='white',
                label=T('計算・1 次風上', 'computed, 1st-order upwind') if x == 0 else None)
        ax.plot([x + 0.1], [vm], 's', color=F.SERIES[1], ms=6.5, mec='white',
                label=T('計算・MUSCL', 'computed, MUSCL') if x == 0 else None)
        F.note(ax, x + 0.18, v1 + 0.012, '%.3f' % v1 if v1 > 0.001 else '0', va='bottom', fontsize=7.5)
        F.note(ax, x + 0.18, vm - 0.004, '%.3f' % vm if vm > 0.001 else '', va='top', fontsize=7.5)
    F.note(ax, -0.4, 0.49, T('0°・4 近傍は判定 (2): 列 i = 10・20・30 の温度が\n噴出温度のまま(差 ≤ %.1e °C)' % dev0,
                             '0°, 4 neighbours, check (2): columns i = 10, 20, 30 keep\nthe vent temperatures '
                             '(difference ≤ %.1e °C)' % dev0), va='top', fontsize=7.5)
    ax.set_xticks([it[0] for it in items])
    ax.set_xticklabels([it[4] for it in items])
    F.grid(ax, axis='y')
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(-0.02, 0.64)
    ax.set_ylabel(T('横断の拡散係数 D⊥/(u Δx)', 'crosswind diffusivity D⊥/(u Δx)'))
    ax.legend(loc='upper left', fontsize=7, ncol=2)
    ax.set_title(T('(d) 構成 10・10d: 熱の横断の数値拡散', '(d) Config. 10, 10d: crosswind numerical diffusion'))
    F.save(fig, 'temp.webp')


def chan_fig():
    fig = plt.figure(figsize=(11.0, 3.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.25, 1.0], wspace=0.42)

    # (a) 45° の 3 セル幅の谷の溶岩厚
    ax = fig.add_subplot(gs[0])
    nb, _, _ = C['CH11']['ch45w3']
    d = C['DX11']
    lb = nb * d
    hl = load_hl('save_ch45w3', nb, nb)
    I, J = np.meshgrid(np.arange(1, nb + 1), np.arange(1, nb + 1))
    ax.imshow(np.where(np.abs(I - J) <= 1, 1.0, 0.0), origin='upper', extent=[0, lb, 0, lb],
              cmap=matplotlib_cmap(F.HIGH, F.GROUND), vmin=0, vmax=1, interpolation='nearest')
    im = ax.imshow(np.ma.masked_where(hl <= 0.01, hl), origin='upper', extent=[0, lb, 0, lb], cmap='OrRd', vmin=0,
                   vmax=1.25, interpolation='nearest')
    cb = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.03)
    cb.set_label(T('溶岩厚 hl (m)', 'lava thickness hl (m)'))
    for m in C['PST11']:
        xa = np.array([(m / 2 - 12) * d, (m / 2 + 12) * d])
        ax.plot(xa, lb + xa - (m - 1) * d, color=F.TEXT2, lw=0.8, ls='--')
    F.label(ax, 190, 270, T('検定の範囲\ni + j = %d〜%d' % C['PST11'], 'check range\ni + j = %d–%d' % C['PST11']),
            ha='left', va='center', fontsize=7.5)
    ax.set_xlim(0, lb)
    ax.set_ylim(0, lb)
    ax.set_aspect('equal')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title(T('(a) 45°・3 セル幅の谷', '(a) 3-cell valley at 45°'))

    # (b) 谷に沿う溶岩厚
    ax = fig.add_subplot(gs[1])
    labs = {'ch0w1': T('0°・1 セル', '0°, 1 cell'), 'ch0w3': T('0°・3 セル', '0°, 3 cells'),
            'ch45w1': T('45°・1 セル', '45°, 1 cell'), 'ch45w3': T('45°・3 セル', '45°, 3 cells'),
            'ch45w3q': T('45°・3 セル・4 近傍', '45°, 3 cells, 4 nb.')}
    s45 = [(m - 8.5) * d / math.sqrt(2.0) for m in C['PST11']]
    ax.axvspan(*s45, color=F.WINDOW, lw=0, zorder=0, label=T('45° の検定の範囲', 'check range at 45°'))
    ax.axhline(1.0, color=F.THEORY, lw=1.3, label=T('k = 1 のときの厚さ 1 m', 'thickness for k = 1: 1 m'))
    kk = {}
    for k, tag in enumerate(('ch0w1', 'ch0w3', 'ch45w1', 'ch45w3', 'ch45w3q')):
        kv, s, prof, h = chan_k(tag)
        kk[tag] = kv
        ax.plot(s, prof, color=F.SERIES[k], lw=1.4 if k != 1 else 1.0, ls='-' if k != 1 else '--', label=labs[tag])
    s0 = [(i - 3) * d for i in C['IST11']]
    F.dim(ax, (s0[0], 1.36), (s0[1], 1.36), T('0° の検定の列', 'check columns at 0°'), offset=(0, 0.035), fontsize=7)
    F.grid(ax)
    ax.set_xlim(0, 460)
    ax.set_ylim(0, 1.6)
    ax.set_xlabel(T('噴火口からの谷に沿う距離 s (m)', 'distance along the valley from the vent s (m)'))
    ax.set_ylabel(T('谷のセルの平均の溶岩厚 (m)', 'mean lava thickness in the valley (m)'))
    ax.legend(loc='lower left', fontsize=6.8, ncol=2)
    ax.set_title(T('(b) 谷に沿う溶岩厚(500 s)', '(b) Thickness along the valley (500 s)'))

    # (c) 通水能の比 k
    ax = fig.add_subplot(gs[2])
    tol = {'ch0w1': C['TOL_K0'], 'ch0w3': C['TOL_K0'], 'ch45w1': C['TOL_K1'], 'ch45w3': C['TOL_K3']}
    order = ('ch0w1', 'ch0w3', 'ch45w1', 'ch45w3', 'ch45w3q')
    for x, tag in enumerate(order):
        if tag in tol:
            ax.fill_between([x - 0.3, x + 0.3], 1 - tol[tag], 1 + tol[tag], color=F.BAND, lw=0,
                            label=T('判定の許容', 'tolerance') if x == 0 else None)
        else:
            ax.fill_between([x - 0.3, x + 0.3], 0.5, C['KQ3'], color=F.BAND, lw=0)
        ax.plot([x], [kk[tag]], 'o', color=F.SERIES[x], ms=7, mec='white')
        F.note(ax, x + 0.12, kk[tag] + 0.02, '%.4f' % kk[tag], fontsize=7.5, va='bottom', rotation=90)
    ax.axhline(1.0, color=F.THEORY, lw=1.0, label=T('k = 1(幅 W のシート流と同じ)', 'k = 1 (same as a sheet of width W)'))
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([labs[t].replace('・', '\n').replace(', ', '\n') for t in order], fontsize=7.5)
    F.grid(ax, axis='y')
    ax.set_ylim(0.5, 1.3)
    ax.set_ylabel(T('通水能の比 k', 'conveyance ratio k'))
    ax.legend(loc='lower left', fontsize=7)
    ax.set_title(T('(c) 通水能の比 k', '(c) Conveyance ratio k'))
    F.save(fig, 'chan.webp')


if __name__ == '__main__':
    setup()
    setup_temp()
    lava_fig()
    temp_fig()
    chan_fig()
