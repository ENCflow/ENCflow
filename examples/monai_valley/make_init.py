#!/usr/bin/env python3
"""monai_valley の入力と設定の生成(Matsuyama・Tanaka 2001 の模型実験)

    python3 make_init.py        入力(input_<格子>/)と、ケースごとの設定(param_<ケース>.txt。入れ子の一覧 nest_dx7.txt)を書く
    python3 make_init.py list   ケース名を表示する

座標は配布元と同じ: x は沖の端から岸へ、y は水槽の幅の方向。格子は列 i が x の増える向き、行 j は 1 が y の最も大きい側。
  地形    data_noaa/z_depth.txt(393 × 244 点、1.4 cm 間隔)の点を、そのままセルの中心の標高にする(符号だけ変える)。
          2.8 cm の格子は 2 × 2 点の平均
  沖の波  data_noaa/input_wave.txt を西の 1 列の水位規定セルに与える。22.5 s より後は最後の値のまま
  long    沖の端を、水深一定(沖の端の値)のまま西へ EXT だけ延ばした格子。岸で反射した波が、水位を与えるセルから
          戻ってくるまでの時間を延ばして、沖の境界の反射の影響を見る
  dx7     谷のまわりだけを、1.4 cm の格子の中に置いた 0.7 cm の子格子で計算する(双方向)。配布された地形は 1.4 cm 間隔
          なので、子の標高は点の間を双一次で内挿した値(地形は細かくならない)。子の下の親の標高は、子の平均にそろえる
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_noaa")
D0 = 0.014                                                 # 地形の点の間隔 (m)
GAUGES = ((5, 4.521, 1.196), (7, 4.521, 1.696), (9, 4.521, 2.196))   # 番号、x、y (m)
H0 = 0.13535                                               # 沖の端の水深 (m)
EXT = 300                                                  # long で延ばす長さ(1.4 cm のセルの数。4.2 m)
I0, J0, NI, NJ = 304, 46, 88, 112                          # 子格子の左上の親セル(1 始まり)と、親セルで数えた大きさ
_NH = {"f_nonhydrostatic": "1", "nh_hmin": "0.01", "f_nh_slope": "1"}
_BR = dict(_NH, f_hcap_upwind="2", f_nh_breaking="1", nh_break_visc="1.44")

# ケース: (格子の細かさ m = 1.4 cm の何倍か、沖の延長、param.txt から差し替える(ない行は足す)設定)。base は param.txt
CASES = {"base": (1, 0, {}), "c_base": (2, 0, {}),
         "c_n000": (2, 0, {"rn0": "0.0"}), "c_n030": (2, 0, {"rn0": "0.030"}),
         "c_dd1": (2, 0, {"dd": "0.001", "dv": "0.001"}), "c_dd05": (2, 0, {"dd": "0.00005", "dv": "0.00005"}),
         "c_grav2": (2, 0, {"f_gravity_correction": "2"}), "c_dthalf": (2, 0, {"dt": "0.004"}),
         "c_long": (2, EXT, {"tt": "26.2"}), "c_tc": (2, 0, {"f_time_center": "1"}), "c_front": (2, 0, {"f_front_velocity": "1"}),
         "c_cap2": (2, 0, {"f_hcap_upwind": "2"}), "c_open4": (2, 0, {"f_opening_dynamic": "4"}), "c_head5": (2, 0, {"f_hcap_upwind": "3", "f_dry_head_cap": "5"}),
         "c_nh": (2, 0, _NH), "c_nhbr": (2, 0, _BR), "c_head0": (2, 0, {"f_dry_head_cap": "0"}), "dx7": (1, "nest", {"fn_nest": "nest_dx7.txt"}), "dx7_child": (0.5, 0, {}),
         "c_adv1": (2, 0, {"f_advection_scheme": "2"})}


CHILD = "dx7_child"                                        # dx7 の子格子(親と一緒に計算する)


def grid(m, ext):
    """標高 (m)(行 0 が y の最も大きい側)"""
    a = np.loadtxt(os.path.join(DATA, "z_depth.txt"), skiprows=1)
    xs, ys = np.unique(a[:, 0]), np.unique(a[:, 1])
    z = -a[np.lexsort((a[:, 0], a[:, 1])), 2].reshape(len(ys), len(xs))[::-1]
    if m == 0.5:                                           # 子格子: 双一次の内挿
        q = z
        for ax, k, n in ((0, J0, NJ), (1, I0, NI)):
            p = k - 1 + (np.arange(2 * n) + 0.5) / 2 - 0.5
            i = np.floor(p).astype(int)
            f = (p - i).reshape((-1, 1) if ax == 0 else (1, -1))
            q = q.take(i, ax) * (1 - f) + q.take(i + 1, ax) * f
        return q
    if ext == "nest":
        z[J0 - 1:J0 - 1 + NJ, I0 - 1:I0 - 1 + NI] = grid(0.5, 0).reshape(NJ, 2, NI, 2).mean(axis=(1, 3))
    elif ext:
        z = np.hstack([np.repeat(z[:, :1], ext, axis=1), z])
    ny, nx = z.shape[0] // m, z.shape[1] // m
    return z[:ny * m, :nx * m].reshape(ny, m, nx, m).mean(axis=(1, 3))


def centers(m, ext, shape):
    """セルの中心の x と y (m)"""
    ny, nx = shape
    if m == 0.5:
        return ((I0 - 1 + (np.arange(nx) + 0.5) / 2 - 0.5) * D0, (243 - (J0 - 1 + (np.arange(ny) + 0.5) / 2 - 0.5)) * D0)
    ext = 0 if ext == "nest" else ext
    x = (m * np.arange(nx) + (m - 1) / 2 - ext) * D0
    y = (243 - (m * np.arange(ny) + (m - 1) / 2)) * D0
    return x, y


def folder(m, ext):
    return "input_%s%d" % ("nest" if ext == "nest" else "long" if ext else "dx", 14 * m)


def write_inputs(m, ext):
    d = os.path.join(HERE, folder(m, ext))
    os.makedirs(d, exist_ok=True)
    z = grid(m, ext)
    np.savetxt(os.path.join(d, "z.txt"), z, fmt="%.6f")
    b = np.loadtxt(os.path.join(DATA, "input_wave.txt"), skiprows=1)
    b = np.vstack([b, [[60.0, b[-1, 1]]]])
    np.savetxt(os.path.join(d, "wave.txt"), np.c_[b[:, 0] / 60.0, b[:, 1]], fmt="%.8f %.8f")   # 時刻は分
    with open(os.path.join(d, "west.txt"), "w") as f:
        f.writelines("1 %d\n" % (j + 1) for j in range(z.shape[0]))
    return z.shape


def write_param(case, shape):
    m, ext, sub = CASES[case]
    x, y = centers(m, ext, shape)
    s = {"nx": "%d, ny = %d" % shape[::-1], "dx": "%g, dy = %g" % (D0 * m, D0 * m), "dt": "%g" % (0.004 * m),
         "dt_recrd": "%g" % (0.02 if m == 1 else 0.024), "dir_data": "'%s'" % folder(m, ext), "dir_result": "'result_%s'" % case}
    for k, (_, gx, gy) in enumerate(GAUGES, 1):
        s["pbxy(:,%d)" % k] = "%d, %d" % (np.argmin(abs(x - gx)) + 1, np.argmin(abs(y - gy)) + 1)
    s.update(sub)
    out = []
    with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
        for ln in f:
            g = re.match(r"  ([\w(:,)]+) = ", ln)
            if g and g.group(1) in s:
                ln = "  %s = %s\n" % (g.group(1), s.pop(g.group(1)))
            elif ln.startswith("! examples/"):
                ln = "! examples/monai_valley: case %s (written by make_init.py from param.txt)\n" % case
            elif ln.startswith("!   "):
                continue
            if ln.startswith("  dir_data = ") and "fn_nest" in s:
                ln = "  fn_nest = '%s'\n" % s.pop("fn_nest") + ln
            if ln.startswith("&list_enc"):
                ln += "".join("  %s = %s\n" % (k, s.pop(k)) for k in [k for k in s if k.startswith(("f_nonh", "nh_", "f_nh", "f_front", "p_"))])
            out.append(ln)
    if m == 0.5:                                           # 子格子には沖の水位を与えない
        i = next(k for k, ln in enumerate(out) if ln.startswith("&list_bound_stage"))
        out[i:i + 4] = ["&list_nest\n", "/\n"]
    if s:
        sys.exit("unknown settings in case %s: %s" % (case, " ".join(s)))
    with open(os.path.join(HERE, "param_%s.txt" % case), "w", encoding="utf-8") as f:
        f.writelines(out)


def main():
    if sys.argv[1:] == ["list"]:
        print(" ".join(c for c in CASES if c != CHILD))
        return
    if sys.argv[1:]:
        sys.exit("usage: python3 make_init.py [list]")
    if not os.path.exists(os.path.join(DATA, "gages.csv")):
        sys.exit("data_noaa/ is missing: run python3 fetch_data.py first")
    shapes = {}
    for m, ext, _ in CASES.values():
        if (m, ext) not in shapes:
            shapes[m, ext] = write_inputs(m, ext)
            print("%s: %d x %d cells" % ((folder(m, ext),) + shapes[m, ext][::-1]))
    with open(os.path.join(HERE, "nest_dx7.txt"), "w") as f:
        f.write("# id parent param r r_t i0 j0\n1 0 param_dx7.txt\n2 1 param_dx7_child.txt 2 2 %d %d\n" % (I0, J0))
    for case in CASES:
        if case != "base":
            write_param(case, shapes[CASES[case][:2]])


if __name__ == "__main__":
    main()
