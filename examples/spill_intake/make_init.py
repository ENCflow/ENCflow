#!/usr/bin/env python3
"""spill_intake: 川の水質事故で、汚染がいつ、どの濃さで取水口に届くか — 模擬の川の入力と設定を作る

  python3 make_init.py                 RUNS・SENS・FINE のすべてのケースの入力(input_<格子>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: normal low)

川(特定の川の再現ではない)
  取水堰が水位を保つ、幅 64 m の曲がった川。南へ流れる(格子の行が流れの方向、列が横断。西が右岸)。
  距離 s は工場(右岸)を 0 として、川の中心に沿って下流へ測る。取水口は s = 2 km の右岸と左岸。
  平面形   中心線の向き(南からの角度)が正弦で変わる曲線(Langbein・Leopold 1966 の正弦生成曲線)
  断面     深さ = D (1 − ξ^4)(1 + a ξ)。ξ は中心からの距離 / 半幅、a は曲がりの強さに比例(外岸が深い)。中央の深さ D は、
           曲がりの頂点(淵)で深く、曲がりと曲がりの間(瀬)で浅い
ケース
  RUNS   normal・low・high   川の流量 100・50・200 m3/s。工場から 1 時間の流れ込み
         release・leak       流れ込みの始まりの 1 時間後に、上流のダムの放流で流量を 100 → 200 m3/s にする。流れ込みは 1 時間・3 時間
         wando               両岸にワンド(水制の間のよどみ)がある川。流量 100 m3/s、1 時間の流れ込み
  SENS   short               流量 100 m3/s、10 分間の流れ込み(重ね合わせの確認と、下の感度の計算の基準)。下の計算も 10 分間
         mix03・mix10        川幅の方向の混合を 0.3・1.0 h u* にする(蛇行する川の範囲の両端)
         mix0                混合を与えない(格子の数値拡散だけで混ざる)
         disp                流れの方向の分散(5.93 h u*。水深方向の流速差による分)も入れる
         rough・dthalf・left・intake・edge0   粗度・時間刻み・流れ込む岸・取水・エッジ水深を変える
         coarse8・coarse16   格子 8 m・16 m
         coarse8_flux0       格子 8 m で、物質を、水の計算の流量のまま運ぶ(f_scalar_flux = 0。既定は、隣の列と混ざらないように組み替えた
                             流量で運ぶ)
  FINE   fine                格子 2 m(10 分間の流れ込み)
川幅の方向の混合
  目安の 0.6 h u*(緩く曲がる自然の川。Fischer ら 1979)を、そのまま wq_disp_t に与える。h は水深、u* は摩擦速度で、混合の強さは、
  セルごと・時刻ごとに、水深・流速・粗度に合わせて変わる
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 川の形
WIDTH = 64.0                      # 川幅 (m)
S_INTAKE = 2000.0                 # 工場から取水口までの距離 (m)
WAVE = S_INTAKE / 3.25            # 曲がりの波長 (m)。工場は右岸が外岸になる曲がりの頂点、取水口は曲がりと曲がりの間
THETA = np.radians(35.0)          # 中心線の向きの振れ幅
DEPTH, POOL, SKEW = 3.6, 0.25, 0.5   # 中央の平均の深さ (m。堰の水位から)、淵と瀬の差(± の割合)、外岸の偏り
SLOPE = 1.0 / 8000.0              # 川底の勾配
LEAD, TAIL = 150.0, 100.0         # 曲がりの上流と下流に足す、まっすぐな区間 (m)
S0, S1 = -0.5 * WAVE, S_INTAKE + 0.75 * WAVE      # 曲がりの始まりと終わり(両端の半波長で振れ幅を 0 にする)
S_UP, S_WEIR = S0 - LEAD, S1 + TAIL              # 上流端と、下流端(取水堰)
# ワンド(水制の間のよどみ)
WANDO = {"s0": 200.0, "s1": 1900.0, "pitch": 48.0, "gap": 8.0, "width": 20.0, "depth": 2.0}
# ---- 流れと、物質の流れ込み
Q_FLOW = {"low": 50.0, "normal": 100.0, "high": 200.0}
RN = 0.030                        # Manning の粗度係数
RATE = 100.0e3 / 3600.0           # 流れ込む速さ (g/s)。1 時間で 100 kg
SECTIONS = (250.0, 500.0, 1000.0, 1500.0, 2000.0)      # 測線とプローブを置く断面 (m)

# spin = 物質が流れ込む前に、流れを落ち着かせる時間 (s)。流量が小さいと、水面の揺れが収まるのに時間がかかる
BASE = {"dx": 4.0, "dt": 0.4, "q": 100.0, "spin": 2400.0, "dur": 3600.0, "after": 3.2, "side": "R", "mix": 0.6, "disp": 0.0, "rn": RN, "wando": False,
        "release": False, "intake": False, "edge": True, "flux": True}        # flux = False は f_scalar_flux = 0
RUNS = {"normal": BASE, "low": dict(BASE, q=50.0, spin=6000.0, after=3.9), "high": dict(BASE, q=200.0, after=2.3, dt=0.35),
        "release": dict(BASE, after=2.6, release=True, dt=0.35), "leak": dict(BASE, dur=10800.0, after=4.6, release=True, dt=0.35),
        "wando": dict(BASE, wando=True, after=10.5)}
SHORT = dict(BASE, dur=600.0, after=1.5)
SENS = {"short": SHORT, "mix03": dict(SHORT, mix=0.3), "mix10": dict(SHORT, mix=1.0), "mix0": dict(SHORT, mix=0.0), "disp": dict(SHORT, disp=5.93),
        "rough": dict(SHORT, rn=0.035), "dthalf": dict(SHORT, dt=0.2), "left": dict(SHORT, side="L"), "intake": dict(SHORT, intake=True),
        "edge0": dict(SHORT, edge=False, after=2.0), "coarse8": dict(SHORT, dx=8.0, dt=0.8), "coarse16": dict(SHORT, dx=16.0, dt=1.6),
        "coarse8_flux0": dict(SHORT, dx=8.0, dt=0.8, flux=False)}
FINE = {"fine": dict(SHORT, dx=2.0, dt=0.2, after=2.0)}
ALL = {**RUNS, **SENS, **FINE}


class River:
    """模擬の川の格子。行 j は上流(北)から下流(南)、列 i は西(右岸)から東(左岸)。s は工場からの距離、n は中心から左岸側へ"""

    def __init__(self, dx=4.0, wando=False):
        self.dx, self.wando = dx, wando
        s = np.arange(S_UP, S_WEIR + 0.5, 1.0)                      # 中心線の点(1 m おき)
        ramp = np.clip(np.minimum(s - S0, S1 - s) / (0.5 * WAVE), 0.0, 1.0)
        ang = -THETA * np.sin(0.5 * np.pi * ramp) * np.sin(2.0 * np.pi * (s - S0) / WAVE)      # 南からの角度(東向きが正)
        mid = 0.5 * (ang[1:] + ang[:-1])
        x = np.concatenate([[0.0], np.cumsum(np.sin(mid))])
        y = -np.concatenate([[0.0], np.cumsum(np.cos(mid))])
        side = 0.5 * WIDTH + (WANDO["width"] if wando else 0.0) + 2.0 * dx
        x -= x.min() - side
        self.nx = int(np.ceil((x.max() + side) / dx))
        self.ny = int(np.floor(-y[-1] / dx))
        y += self.ny * dx                                           # 原点は領域の南西の角
        self.s, self.ang, self.xc, self.yc = s, ang, x, y
        self.curv = np.gradient(ang, s)                             # 中心線の曲率(左へ曲がるとき正)
        gx, gy = (np.arange(self.nx) + 0.5) * dx, (self.ny - np.arange(self.ny) - 0.5) * dx
        self.sg, self.ng = np.empty((self.ny, self.nx)), np.empty((self.ny, self.nx))
        for j, yj in enumerate(gy):                                 # 各セルに最も近い中心線の点
            k = np.nonzero(np.abs(y - yj) < 2.0 * side)[0]
            m = k[np.argmin((gx[:, None] - x[k]) ** 2 + (yj - y[k]) ** 2, axis=1)]
            self.sg[j] = s[m]
            self.ng[j] = (gx - x[m]) * np.cos(ang[m]) + (yj - y[m]) * np.sin(ang[m])
        z = np.where(np.abs(self.ng) <= 0.5 * WIDTH, -self.depth(self.sg, self.ng), np.nan)
        if wando:                                                   # 水制の間のよどみ(両岸)
            w = WANDO
            field = (self.sg >= w["s0"]) & (self.sg < w["s1"]) & ((self.sg - w["s0"]) % w["pitch"] < w["pitch"] - w["gap"])
            field &= (np.abs(self.ng) > 0.5 * WIDTH - 1.5 * dx) & (np.abs(self.ng) <= 0.5 * WIDTH + w["width"])
            z = np.where(field, np.fmin(z, -w["depth"]), z)
            self.field = field & (np.abs(self.ng) > 0.5 * WIDTH)
        self.wet = np.isfinite(z)
        self.z = np.where(self.wet, z + SLOPE * (S_WEIR - self.sg), 10.0)

    def depth(self, s, n):
        """堰の水位(川底の勾配の分を除く)からの深さ (m)"""
        k = np.interp(s, self.s, self.curv)
        kmax = np.abs(self.curv).max()
        xi = np.clip(n / (0.5 * WIDTH), -1.0, 1.0)
        mid = DEPTH * (1.0 - POOL + 2.0 * POOL * np.abs(k) / kmax)
        return mid * (1.0 - xi ** 4) * (1.0 - SKEW * k / kmax * xi)

    def at(self, s, n):
        """(s, n) の点の座標 (m)"""
        a = np.interp(s, self.s, self.ang)
        return np.interp(s, self.s, self.xc) + np.cos(a) * n, np.interp(s, self.s, self.yc) + np.sin(a) * n

    def cell(self, s, n):
        """(s, n) を含むセル(列 i、行 j。0 から数える)"""
        x, y = self.at(s, n)
        return np.floor(x / self.dx).astype(int), self.ny - 1 - np.floor(y / self.dx).astype(int)

    def across(self, s):
        """距離 s の断面のセル(右岸から左岸へ)の (i, j) の並び"""
        n = np.arange(-0.5 * WIDTH + 0.05, 0.5 * WIDTH, self.dx / 10.0)
        out = []
        for c in zip(*self.cell(np.full(n.size, s), n)):
            if self.wet[c[1], c[0]] and c not in out:
                out.append(c)
        return [(int(a), int(b)) for a, b in out]

    def bank(self, s, side, hmin=1.5):
        """距離 s の右岸(R)か左岸(L)から数えて、堰の水位での水深が hmin より深い最初のセル"""
        cells = self.across(s)
        for i, j in cells if side == "R" else cells[::-1]:
            if -self.z[j, i] > hmin:
                return i, j


def surface(r, q):
    """初めの水位 (m): 堰の水位から、流れる水の摩擦の勾配(平均の断面で見積もる)で上流へ上げる"""
    h = 0.8 * DEPTH
    sf = (RN * q / (WIDTH * h)) ** 2 / h ** (4.0 / 3.0)
    return sf * (S_WEIR - r.sg)


def write_list(path, rows, fmt):
    np.savetxt(path, np.array(rows), fmt=fmt)


def grid_dir(opt):
    return f"input_dx{opt['dx']:g}" + ("_wando" if opt["wando"] else "")


def write_grid(opt):
    """格子ごとの入力(地形・初めの水深・境界・流れ込みと取水のセル・記録する地点)"""
    r, d = River(opt["dx"], opt["wando"]), os.path.join(HERE, grid_dir(opt))
    os.makedirs(d, exist_ok=True)
    np.savetxt(os.path.join(d, "z.txt"), r.z, fmt="%.4f")
    np.savetxt(os.path.join(d, "mask.txt"), r.wet.astype(int), fmt="%d")
    for name, q in Q_FLOW.items():
        np.savetxt(os.path.join(d, f"h_{name}.txt"), np.where(r.wet, np.maximum(surface(r, q) - r.z, 0.0), 0.0), fmt="%.4f")
    write_list(os.path.join(d, "upstream.txt"), [(i + 1, 1) for i in range(r.nx) if r.wet[0, i]], "%d")
    write_list(os.path.join(d, "weir.txt"), [(i + 1, r.ny) for i in range(r.nx) if r.wet[-1, i]], "%d")
    for side in "RL":
        i, j = r.bank(0.0, side, 0.5)
        write_list(os.path.join(d, f"factory_{side}.txt"), [(i + 1, j + 1)], "%d")
        i, j = r.bank(S_INTAKE, side)
        write_list(os.path.join(d, f"intake_{side}.txt"), [(i + 1, j + 1)], "%d")
    k = 0
    with open(os.path.join(d, "record.txt"), "w", encoding="utf-8") as f:
        f.write("! 断面のセル(右岸から左岸へ)のプローブと、川を横切る測線(make_init.py が書く)\n&list_record\n  pbxytype = 0\n  flxytype = 1\n")
        for s in SECTIONS:
            for i, j in r.across(s):
                k += 1
                f.write(f"  pbxy(:,{k}) = {i + 1}, {j + 1}\n")
        for m, s in enumerate(SECTIONS, 1):
            a, b = r.at(s, -0.5 * WIDTH - opt["dx"]), r.at(s, 0.5 * WIDTH + opt["dx"])
            f.write(f"  flxy(:,{m}) = {a[0]:.2f}, {a[1]:.2f}, {b[0]:.2f}, {b[1]:.2f}\n")
        f.write("/\n")
    return r


TITLE = {"normal": "流量 100 m3/s、1 時間の流れ込み", "low": "流量 50 m3/s、1 時間の流れ込み", "high": "流量 200 m3/s、1 時間の流れ込み",
         "release": "1 時間の流れ込みと、流れ込みの始まりの 1 時間後からのダムの放流", "leak": "3 時間の流れ込みと、流れ込みの始まりの 1 時間後からのダムの放流",
         "wando": "両岸にワンドがある川、1 時間の流れ込み", "short": "流量 100 m3/s、10 分間の流れ込み(重ね合わせの確認と、感度の計算の基準)",
         "mix0": "感度: 混合を与えない", "mix03": "感度: 川幅の方向の混合 0.3 h u*", "mix10": "感度: 川幅の方向の混合 1.0 h u*",
         "disp": "感度: 流れの方向の分散も入れる", "coarse8_flux0": "感度: 格子 8 m、物質を水の計算の流量のまま運ぶ", "rough": "感度: 粗度 0.035", "dthalf": "感度: 時間刻みを半分", "left": "感度: 左岸からの流れ込み",
         "intake": "感度: 取水口で 2 m3/s を汲む", "edge0": "感度: エッジ水深を既定にする", "coarse8": "感度: 格子 8 m", "coarse16": "感度: 格子 16 m",
         "fine": "感度: 格子 2 m"}


def series(opt):
    """流れ込みの時系列 (経過日, g/s)。始まりと終わりの 0.02 s で立ち上げ、下げる"""
    a, b = opt["spin"], opt["spin"] + opt["dur"]
    t = (a - 0.02, a, b - 0.02, b)
    return [f"{a / 86400.0:.10f}, {b:.6f}" for a, b in zip(t, (0.0, RATE, RATE, 0.0))]


def flow(opt):
    """川の流量の時系列 (分, m3/s)。放流は、流れ込みの始まりの 1 時間後から 10 分で増える"""
    q = opt["q"]
    if opt["release"]:
        t = opt["spin"] / 60.0 + 60.0
        return [(0, q), (t, q), (t + 10, 2 * q), (1440, 2 * q)]
    return [(0, q), (1440, q)]


def write_param(name, r):
    """param.txt(normal の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    opt, d = ALL[name], grid_dir(ALL[name])
    flow_name = {v: k for k, v in Q_FLOW.items()}[opt["q"]]
    ser = series(opt)
    rep = {"dt": f"{opt['dt']:g}", "tt": f"{opt['spin'] + opt['after'] * 3600.0:.0f}", "fn_record": f"'{d}/record.txt'", "dir_data": f"'{d}'",
           "dir_result": f"'result_{name}'", "nx": r.nx, "ny": r.ny, "dx": f"{r.dx:g}", "dy": f"{r.dx:g}", "rn0": f"{opt['rn']:g}",
           "fn_hinit": f"'h_{flow_name}.txt'", "wq_disp_t": f"{opt['mix']:g}", "fn_wq_pt_cell(1)": f"'factory_{opt['side']}.txt'"}
    rep.update({f"wq_pt_series(:,{k},1)": v for k, v in enumerate(ser, 1)})
    q = flow(opt)
    rep.update({f"inflow_val(:,{k},1)": f"{q[k - 1][0]:g}, {q[k - 1][1]:g}" for k in (1, 2)})
    out, done = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"], set()
    in_note = False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/spill_intake:"):            # 見出しの題名をこのケースのものに
            line = line.split("—")[0] + "— " + TITLE[name]
        if "このファイルは normal" in st:                        # 雛形の説明の行は書かない
            in_note = True
        if in_note:
            in_note = not st.endswith("に作る")
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in ("f_hcap_upwind", "f_dry_head_cap") and not opt["edge"]:
            continue
        if key == "wq_disp_t" and opt["mix"] == 0.0:             # 混合を与えない
            done.add(key)
            continue
        if key == "wq_disp_t" and opt["disp"] > 0.0:
            out.append(f"  wq_disp_l = {opt['disp']:g}          ! 流れの方向の分散 (h u* の何倍か)。水深方向の流速差による分(Elder 1959)")
        if key in rep:
            head, _, tail = line.partition("=")
            val, bar, com = tail.partition("!")
            col = line.index("!") if bar else 28
            line = f"{head}= {rep[key]}"
            if bar:
                if key == "wq_pt_series(:,1,1)":
                    com = f" 流れ込み (経過日, g/s): 1 時間に 100 kg の速さで {opt['dur']:.0f} s 間"
                if key == "tt":
                    com = f" 計算終了 (s)。物質が流れ込む前の {opt['spin']:.0f} s で流れを落ち着かせる"
                line = line.ljust(max(col, len(line) + 1)) + "! " + com.strip()
            done.add(key)
        out.append(line)
        if key == "f_scalar_scheme" and not opt["flux"]:
            out.append("  f_scalar_flux = 0         ! 物質を運ぶ流量: 水の計算の流量のまま(既定は、隣の列と混ざらないように組み替える)")
        if key == "inflow_val(:,2,1)":
            out += [f"  inflow_val(:,{k},1) = {a:g}, {b:g}" for k, (a, b) in enumerate(q[2:], 3)]
    if opt["intake"]:
        out += ["", "&list_bound_source", "  fn_src_cell(1) = 'intake_R.txt'          ! 右岸の取水口",
                "  src_val(:,1,1) = 0, -2                   ! 時刻 (min), 流量 (m3/s。負は取水)", "  src_val(:,2,1) = 1440, -2", "/"]
    if set(rep) - done:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(set(rep) - done)}")
    text = "\n".join(out).rstrip() + "\n"
    if name == "normal":                                         # 雛形そのものを使う。値が合っていることだけ確かめる
        body = [ln for ln in text.splitlines()[1:]]
        orig = open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines()
        lines = [ln.split("!")[0].split() for ln in body if "=" in ln.split("!")[0]]
        if lines != [ln.split("!")[0].split() for ln in orig if "=" in ln.split("!")[0]]:
            sys.exit("make_init.py: the values in param.txt differ from the case 'normal'")
        return
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write(text)


def main():
    names = sys.argv[1:] or list(ALL)
    grids = {}
    for name in names:
        d = grid_dir(ALL[name])
        if d not in grids:
            grids[d] = write_grid(ALL[name])
        write_param(name, grids[d])
    print(f"wrote {len(grids)} input folder(s) and the parameter files of {len(names)} case(s) (normal uses param.txt)")


if __name__ == "__main__":
    main()
