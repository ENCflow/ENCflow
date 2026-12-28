#!/usr/bin/env python3
"""canal_tracer: Coachella 運河のトレーサ実験(Godfrey・Frederick 1970)の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの入力(input_<格子と区間>/)と設定(param_<ケース>.txt)
                                       を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: t9 dx2)

ケース
  t8・t9     試験 8(25.5 m3/s)・試験 9(26.9 m3/s)。投入の断面から 5.5 km 先まで。格子は流れの方向 4 m × 横断 2 m。
             混合は、流れの向きに合わせた分散で与える。流れの方向は水深方向の流速差による分 5.93 h u*(wq_disp_l)、
             横断は 0.24 h u*(wq_disp_t)
  bank       t8 の流れで、投入を左岸のセルだけにする(水質事故を想定した応用。実験にはない)
  t8_nodisp  t8 で、分散を入れない。横断と同じ 0.24 h u* の一定の混合係数(wq_diff)だけにする
  感度(試験 8)
  flat       岸のセルの粗度を大きくしない(一様な粗度)。5.5 km 先まで
  short      t8 と同じ設定を 2.7 km 先までの短い区間で計算する。次の感度のケースは、short から 1 つだけ変える
    mix0・mix06  横断の混合 wq_disp_t を 0・0.6 h u*(蛇行する川の値)にする(基準は 0.24 h u*)
    upwind       物質の輸送を 1 次風上(f_scalar_scheme = 1)にする
    noadv        流れの計算で、運動量の移流項を省く(f_govequation = 1)
    dx2・dx8     流れの方向の格子幅を 2・8 m にする
    dy1・dy4     横断の格子幅を 1・4 m にする
    fine         流れの方向 2 m × 横断 1 m にする(両方の向きの数値拡散を小さくする)
  dy1_nodisp・fine_nodisp  dy1・fine で、t8_nodisp と同じように分散を入れない
  t8_flux0・t8_nodisp_flux0  t8・t8_nodisp で、物質を、水の計算の流量のまま運ぶ(f_scalar_flux = 0。既定は、隣の列と
               混ざらないように組み替えた流量で運ぶ)
  param.txt は t8 の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、時間刻み・入力・結果・境界の水位・水質の行を
  差し替えて書く(分散を入れないケースは、wq_disp_l・wq_disp_t の 2 行を wq_diff の行に替える)。

座標: 計算の x は流れの方向(東)、y は横断(北が左岸)。x の原点は計算の領域の西の端で、投入の断面は x = UP (m)。

入力の作り方(README の「入力の作り方」):
  水路の形   6 断面の深さ(data_godfrey1970/sections.csv)を、左岸からの距離を幅で割った位置どうしで、流れの方向に直線で
             つなぐ。断面 1 より上流は断面 1、いちばん下流の断面より下流はその断面のまま
  地盤高     水面(断面の間は、実測の落差を直線でつなぐ)から深さを引いた高さの、セルの中の平均。岸のセルは、
             水路にかかる割合が COVER(4 割)以上なら水路に入れる(外れたセルの分の面積は隣のセルに足し、断面積を保つ)。
             水路の外は水面より 1 m 高い岸
  粗度       Manning の n に、セルの中の潤辺 P(川底と岸の斜面の長さ)とセルの幅の比の 2/3 乗を掛ける。水深平均の計算は
             摩擦の径深を水深(断面積 / 幅)とするので、これで径深が断面積 / P になる。変わるのは岸のセルだけ
  境界       上流端と下流端の水路のセルを、水位規定セルにする。流量は、実測の落差のもとで粗度が決める
  トレーサ   投入の断面の、岸から 1.5 m より内側のセルに、合わせて 1 kg を 60 s 間一定の速さで入れる。計測の濃度は
             単位が違うので、どちらも流した量 1 kg あたりの濃度に直して比べる(plot_results.py)
  計測       6 断面の、水路の中央の 2 点と、水路のすべてのセルのプローブ、水路を横切る測線
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_godfrey1970")
FT, CFS = 0.3048, 0.3048 ** 3              # フィート → m、立方フィート毎秒 → m3/s

# ---- 実験(報告書の値)
DISCHARGE = {8: 900 * CFS, 9: 950 * CFS}   # 流量 (m3/s)
SECTIONS = {8: (1000, 3000, 6000, 9000, 18000), 9: (1000, 3000, 9000, 13000, 18000)}      # 濃度を測った断面 (ft)
T_INJECT = 60.0                            # 投入の長さ (s)
MASS = 1000.0                              # 計算で入れる量 (g)

# ---- 計算の設定
UP, DOWN = 120.0, 200.0                    # 投入の断面より上流と、最後の断面より下流に足す長さ (m)
BANK = 1.0                                 # 岸の高さ (水面から。m)
OFFSET = 1.5                               # 投入の線の端から岸までの距離 (m)
COVER = 0.4                                # 岸のセルを水路に入れる、水路にかかる割合の下限
RN = 0.0201                                # Manning の n(試験 8 の流量に合わせた値。格子 4 m × 2 m)
RISE9 = 0.060                              # 試験 9 の水位の上昇 (m。等流の水深が流量の 0.6 乗に比例するとして)
HU = 0.0637                                # 平均の水深 × 摩擦速度 (m2/s。README の「計算の設定」)
MIX = 0.24                                 # 横断の混合係数 / (h u*)(Fischer 1967)
SHEAR = 5.93                               # 水深方向の流速差による分散係数 / (h u*)(Elder 1959)
SPINUP = {18000: 3600.0, 9000: 3600.0}     # 投入の前に流れを落ち着かせる時間 (s)
T_AFTER = {18000: 9600.0, 9000: 4800.0}    # 投入の後に計算する時間 (s)
DROP = {18000: 0.0, 9000: -0.0326}         # 下流端の水位の、実測の落差からの差 (m。短い区間は t8 の計算の水位に合わせる)

BASE = {"test": 8, "reach": 18000, "dx": 4.0, "dy": 2.0, "dt": 0.3, "mix": MIX, "scheme": 3, "source": "source.txt",
        "bank_rn": True, "rn": RN, "eq": 0, "disp": True, "flux": True}     # flux = False は f_scalar_flux = 0
SHORT = dict(BASE, reach=9000)
CASES = {"t8": BASE, "t9": dict(BASE, test=9), "bank": dict(BASE, source="source_bank.txt"), "t8_nodisp": dict(BASE, disp=False)}
SENS = {"flat": dict(BASE, bank_rn=False, rn=0.0209), "short": SHORT,            # flat の n は、一様な粗度で流量に合わせた値
        "mix0": dict(SHORT, mix=0.0), "mix06": dict(SHORT, mix=0.6), "upwind": dict(SHORT, scheme=1),
        "noadv": dict(SHORT, eq=1), "dx2": dict(SHORT, dx=2.0, dt=0.25), "dx8": dict(SHORT, dx=8.0),
        "dy1": dict(SHORT, dy=1.0, dt=0.15), "dy4": dict(SHORT, dy=4.0, dt=0.5), "fine": dict(SHORT, dx=2.0, dy=1.0, dt=0.15)}
SENS.update({k + "_nodisp": dict(SENS[k], disp=False) for k in ("dy1", "fine")})
SENS.update({k + "_flux0": dict(CASES[k], flux=False) for k in ("t8", "t8_nodisp")})
ALL = {**CASES, **SENS}
TITLE = {"t8": "試験 8(25.5 m3/s)、5.5 km 先まで", "t9": "試験 9(26.9 m3/s)、5.5 km 先まで",
         "bank": "応用: 左岸からの流入、5.5 km 先まで",
         "t8_nodisp": "試験 8、水深方向の流速差による分散なし、5.5 km 先まで",
         "flat": "感度: 粗度を一様にした計算、5.5 km 先まで",
         "short": "試験 8、2.7 km 先まで(感度の基準)", "mix0": "感度: 横断の混合なし", "mix06": "感度: 横断の混合 0.6 h u*",
         "upwind": "感度: 物質の輸送を 1 次風上", "noadv": "感度: 運動量の移流項なし",
         "dx2": "感度: 流れの方向の格子幅 2 m", "dx8": "感度: 流れの方向の格子幅 8 m",
         "dy1": "感度: 横断の格子幅 1 m", "dy4": "感度: 横断の格子幅 4 m",
         "fine": "感度: 流れの方向 2 m × 横断 1 m",
         "dy1_nodisp": "感度: 横断の格子幅 1 m、水深方向の流速差による分散なし",
         "fine_nodisp": "感度: 流れの方向 2 m × 横断 1 m、水深方向の流速差による分散なし",
         "t8_flux0": "感度: 物質を水の計算の流量のまま運ぶ、5.5 km 先まで",
         "t8_nodisp_flux0": "感度: 物質を水の計算の流量のまま運ぶ、水深方向の流速差による分散なし、5.5 km 先まで"}


def read_table(name):
    """data_godfrey1970/ の CSV(# の行を飛ばす)を行の辞書の並びで返す"""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(ln for ln in f if not ln.startswith("#")))


def survey():
    """6 断面の (投入の断面からの距離 m, 幅 m, 水面の落差 m, 左岸からの距離/幅, 深さ m)"""
    rows, out = read_table("sections.csv"), []
    for r in read_table("reach.csv"):
        s = [q for q in rows if q["section"] == r["section"]]
        y = np.array([float(q["dist_ft"]) for q in s]) * FT
        h = np.array([float(q["depth_ft"]) for q in s]) * FT
        out.append((float(r["x_ft"]) * FT, y[-1], float(r["fall_ft"]) * FT, y / y[-1], h))
    return out


def geometry(opt):
    """格子の大きさと、投入の断面を 0 とするセル中心の x (m)"""
    nx = int(np.ceil((UP + opt["reach"] * FT + DOWN) / opt["dx"]))
    ny = 8 if opt["dy"] == 4.0 else int(round(28.0 / opt["dy"]))
    return nx, ny, (np.arange(nx) + 0.5) * opt["dx"] - UP


def surface(x):
    """実測の水面の高さ (m。投入の断面を 0 とする)。区間の外は、端の勾配・全体の平均の勾配で延ばす"""
    s = survey()
    xs, w = np.array([0.0] + [q[0] for q in s]), -np.array([0.0] + [q[2] for q in s])
    e = np.interp(x, xs, w)
    e = np.where(x < 0, x * (w[1] - w[0]) / (xs[1] - xs[0]), e)
    return np.where(x > xs[-1], w[-1] + (x - xs[-1]) * w[-1] / xs[-1], e)


def channel(opt, sub=40):
    """水路のセルの深さ (m)、水路のセルのマスク、潤辺(川底と岸の斜面の長さ)とセルの幅の比(行 0 が左岸 = 北)。
    sub はセルの横断の分割数"""
    nx, ny, xc = geometry(opt)
    dy, s = opt["dy"], survey()
    xs = np.array([q[0] for q in s])
    eta = np.linspace(0.0, 1.0, 2001)
    prof = np.array([np.interp(eta, q[3], q[4]) for q in s])
    depth, wet, peri = np.zeros((ny, nx)), np.zeros((ny, nx), bool), np.ones((ny, nx))
    y = (np.arange(ny * sub) + 0.5) * dy / sub
    for i, x in enumerate(xc):
        k = int(np.clip(np.searchsorted(xs, x), 1, len(xs) - 1))
        a = float(np.clip((x - xs[k - 1]) / (xs[k] - xs[k - 1]), 0.0, 1.0))
        width = s[k - 1][1] * (1 - a) + s[k][1] * a
        t = (y - (ny * dy - width) / 2) / width                       # 左岸からの距離 / 幅
        inside = (t > 0) & (t < 1)
        h = np.where(inside, np.interp(t, eta, prof[k - 1] * (1 - a) + prof[k] * a), 0.0)
        d = h.reshape(ny, sub).mean(axis=1)
        p = (np.hypot(np.diff(h, prepend=0.0), dy / sub) * inside).reshape(ny, sub).sum(axis=1) / dy
        ok = inside.reshape(ny, sub).mean(axis=1) >= COVER
        j0, j1 = np.nonzero(ok)[0][[0, -1]]
        for v in (d, p):                                              # 外れたセルの分の面積と潤辺を隣へ
            v[j0] += v[:j0].sum()
            v[j1] += v[j1 + 1:].sum()
        depth[:, i], wet[:, i], peri[ok, i] = np.where(ok, d, 0.0), ok, p[ok]
    return depth, wet, peri


def input_dir(opt):
    return f"input_dx{opt['dx']:g}dy{opt['dy']:g}" + ("" if opt["reach"] == 18000 else "_short") + ("" if opt["bank_rn"] else "_flat")


def probe_cells(opt):
    """プローブの (断面 ft, 列 i, 行 j) の並び(0 始まり。行 0 が左岸)と、断面 ft の並び(測線の順)。初めの 2 点ずつが
    水路の中央、その後が断面ごとの水路のすべてのセル(左岸から)"""
    _, ny, xc = geometry(opt)
    wet = channel(opt)[1]
    secs = sorted({s for q in SECTIONS.values() for s in q if s <= opt["reach"]})
    col = {s: int(np.argmin(np.abs(xc - s * FT))) for s in secs}
    pts = [(s, col[s], j) for s in secs for j in (ny // 2, ny // 2 - 1)]
    return pts + [(s, col[s], int(j)) for s in secs for j in np.nonzero(wet[:, col[s]])[0]], secs


def write_grid(opt):
    """input_<格子と区間>/ に地盤高・初期水深・粗度・セルの一覧・計測の位置を書く"""
    ddir = os.path.join(HERE, input_dir(opt))
    os.makedirs(ddir, exist_ok=True)
    nx, ny, xc = geometry(opt)
    dx, dy = opt["dx"], opt["dy"]
    depth, wet, peri = channel(opt)
    e = surface(xc)
    np.savetxt(os.path.join(ddir, "z.txt"), np.where(wet, e - depth, e + BANK), fmt="%.4f")
    np.savetxt(os.path.join(ddir, "h0.txt"), depth, fmt="%.4f")
    rough = "  f_rntype = 1\n  fn_rn = 'rn.txt'          ! Manning の n(試験 8 の流量に合わせた。岸のセルは岸の斜面の分だけ大きい)\n"
    if opt["bank_rn"]:
        np.savetxt(os.path.join(ddir, "rn.txt"), opt["rn"] * peri ** (2 / 3), fmt="%.5f")
    else:
        rough = f"  f_rntype = 0\n  rn0 = {opt['rn']:g}             ! Manning の n(試験 8 の流量に合わせた一様な値)\n"
    i0 = int(np.argmin(np.abs(xc)))                                   # 投入の断面の列(0 始まり)

    def cells(i, margin=0.0):
        j = np.nonzero(wet[:, i])[0]
        y = (j - j[0] + 0.5) * dy                                     # 水路の端からの距離
        return j[(y > margin - 1e-6) & (y < len(j) * dy - margin + 1e-6)]

    for name, i, margin, last in (("upstream.txt", 0, 0.0, None), ("downstream.txt", nx - 1, 0.0, None),
                                  ("source.txt", i0, OFFSET, None), ("source_bank.txt", i0, 0.0, 1)):
        with open(os.path.join(ddir, name), "w", encoding="utf-8") as f:
            f.writelines(f"{i + 1} {j + 1}\n" for j in cells(i, margin)[:last])
    with open(os.path.join(ddir, "geoinfo.txt"), "w", encoding="utf-8") as f:
        f.write(f"! make_init.py が書いた格子(流れの方向 {dx:g} m × 横断 {dy:g} m)\n&list_geoinfo\n  nx = {nx}\n  ny = {ny}\n"
                f"  dx = {dx:g}\n  dy = {dy:g}\n  f_ztype = 1\n"
                "  fn_z = 'z.txt'            ! 地盤高 (m。6 断面の測量をつないだ水路。水面の高さは投入の断面が 0)\n"
                + rough + "/\n")
    pts, secs = probe_cells(opt)
    with open(os.path.join(ddir, "record.txt"), "w", encoding="utf-8") as f:
        f.write("! make_init.py が書いた計測。座標は格子の西の端・南の端からの距離 (m)。測線は右岸から左岸へ引く(下流向きが正)\n"
                "&list_record\n  pbxytype = 1\n")
        for n, (s, i, j) in enumerate(pts):
            note = "の断面の中央" if n < 2 * len(secs) else "の断面"
            f.write(f"  pbxy(:,{n + 1}) = {(i + 0.5) * dx:g}, {(ny - j - 0.5) * dy:g}     ! {s} ft {note}\n")
        f.write("  flxytype = 1\n")
        for n, s in enumerate(secs, 1):
            i = int(np.argmin(np.abs(xc - s * FT)))
            f.write(f"  flxy(:,{n}) = {(i + 0.5) * dx:g}, 0.1, {(i + 0.5) * dx:g}, {ny * dy - 0.1:g}\n")
        f.write("/\n")
    area = depth.sum(axis=0) * dy
    print(f"{input_dir(opt)}: nx = {nx}, ny = {ny}, {int(wet.sum())} channel cells, area {area.min():.1f}-{area.max():.1f} m2")


def param_values(name, opt):
    """param.txt の行の差し替え: 設定の名前 → 値"""
    ddir = input_dir(opt)
    _, _, xc = geometry(opt)
    rise = RISE9 if opt["test"] == 9 else 0.0
    t0 = SPINUP[opt["reach"]]
    e = surface(xc[[0, -1]])
    v = {"dt": f"{opt['dt']:g}", "tt": f"{t0 + T_AFTER[opt['reach']]:g}",
         "f_govequation": f"{opt['eq']}", "fn_geoinfo": f"'{ddir}/geoinfo.txt'", "fn_record": f"'{ddir}/record.txt'", "dir_data": f"'{ddir}'",
         "dir_result": f"'result_{name}'", "f_scalar_scheme": f"{opt['scheme']}",
         "stage_eta(1)": f"{e[0] + rise:.4f}", "stage_eta(2)": f"{e[1] + rise + DROP[opt['reach']]:.4f}",
         "fn_wq_pt_cell(1)": f"'{opt['source']}'", "wq_disp_l": f"{SHEAR:g}", "wq_disp_t": f"{opt['mix']:g}"}
    rate = MASS / T_INJECT
    for n, (t, q) in enumerate(((t0 - 0.02, 0.0), (t0 - 0.01, rate), (t0 + T_INJECT - 0.02, rate),
                                (t0 + T_INJECT - 0.01, 0.0)), 1):
        v[f"wq_pt_series(:,{n},1)"] = f"{t / 86400:.10f}, {q:.6f}"
    return v


def write_param(name, opt):
    """param.txt(t8 の注釈付きの雛形)の行を差し替えて param_<ケース>.txt を書く"""
    val = param_values(name, opt)
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done, note = set(), False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read().splitlines():
        st = line.strip()
        if st.startswith("! examples/canal_tracer:"):    # 見出しの題名をこのケースのものに
            out.append(line.split("—")[0] + "— " + TITLE[name])
            continue
        if "このファイルは t8" in st:                    # 雛形の説明の行は書かない
            note = True
        if note:
            note = not st.endswith("に作る")
            continue
        key = line.split("=")[0].strip() if "=" in line and not st.startswith("!") else None
        if key in ("wq_disp_l", "wq_disp_t") and not opt["disp"]:   # 分散の代わりに、どの向きにも同じ一定の混合係数を入れる
            if key == "wq_disp_l":
                out.append(f"  wq_diff = {opt['mix'] * HU:.4f}          ! 水平の混合係数 (m2/s)。横断の混合 {opt['mix']:g} h u*(Fischer 1967)")
            done.add(key)
            continue
        if key in val:
            head, _, tail = line.partition("=")
            _, bar, com = tail.partition("!")
            col = line.index("!") if bar else 0
            new = f"{head}= {val[key]}"
            if name == "t8" and new.strip() != line.partition("!")[0].strip():
                sys.exit(f"make_init.py: param.txt has '{line.partition('!')[0].strip()}', expected '{new.strip()}'")
            line = new
            if bar:
                line = line.ljust(max(col, len(line) + 1)) + "! " + com.strip()
            done.add(key)
        out.append(line)
        if key == "f_scalar_scheme" and not opt["flux"]: # 運ぶ流量を組み替えない
            out.append("  f_scalar_flux = 0         ! 物質を運ぶ流量: 水の計算の流量のまま(既定は、隣の列と混ざらないように組み替える)")
    if set(val) - done:
        sys.exit(f"make_init.py: param.txt has no line for {sorted(set(val) - done)}")
    if name == "t8":                                     # t8 は param.txt をそのまま使う(値の照合だけ)
        return
    with open(os.path.join(HERE, f"param_{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out).rstrip() + "\n")


def main():
    names, built = sys.argv[1:] or list(ALL), set()
    for name in names:
        if name not in ALL:
            sys.exit(f"make_init.py: unknown case {name}")
        opt = ALL[name]
        if input_dir(opt) not in built:
            write_grid(opt)
            built.add(input_dir(opt))
        write_param(name, opt)
    print(f"wrote the parameter files of {len(names)} cases (t8 uses param.txt)")


if __name__ == "__main__":
    main()
