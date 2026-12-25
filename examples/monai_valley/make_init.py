#!/usr/bin/env python3
"""monai_valley の入力と設定の生成(Matsuyama・Tanaka 2001 の模型実験)

    python3 make_init.py        入力(input_<格子>/)と、ケースごとの設定(param_<ケース>.txt。入れ子の一覧 nest_*.txt)を書く
    python3 make_init.py list   ケース名を表示する

座標は配布元と同じ: x は沖の端から岸へ、y は水槽の幅の方向。格子は列 i が x の増える向き、行 j は 1 が y の最も大きい側。
  地形    data_noaa/z_depth.txt(393 × 244 点、1.4 cm 間隔)の点を、そのままセルの中心の標高にする(符号だけ変える)。
          2.8 cm の格子は 2 × 2 点の平均
  沖の波  data_noaa/input_wave.txt を西の 1 列の水位規定セルに与える。22.5 s より後は最後の値のまま
  long    沖の端を、水深一定(沖の端の値)のまま西へ EXT だけ延ばした格子。岸で反射した波が、水位を与えるセルから
          戻ってくるまでの時間を延ばして、沖の境界の反射の影響を見る
  dx7・dx35  谷のまわりだけを、1.4 cm の格子の中に置いた 0.7 cm・0.35 cm の子格子で計算する(双方向)。配布された地形は 1.4 cm 間隔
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
_NH = {"f_nonhydrostatic": "1", "nh_hmin": "0.01", "f_nh_slope": "1"}      # 1 層の非静水圧の補正
_BR = dict(_NH, f_hcap_upwind="2", f_nh_breaking="1", nh_break_visc="1.44")   # それに、砕波スイッチと砕波の渦粘性(エッジ水深の 2 は砕波の扱いに必須)

# ケース: (格子の細かさ m = 1.4 cm の何倍か、沖の延長、param.txt から差し替える(ない行は足す)設定)。base は param.txt
CASES = {"base": (1, 0, {}),
         "long": (1, EXT, {"tt": "26.2"}),
         "dx7": (1, "nest2", {"fn_nest": "nest_dx7.txt"}), "dx7_child": (0.5, 0, {}),
         "dx35": (1, "nest4", {"fn_nest": "nest_dx35.txt"}), "dx35_child": (0.25, 0, {}),
         "nhbr": (1, 0, _BR), "nh28": (2, 0, _NH),
         "n000": (1, 0, {"rn0": "0.0"}), "n010": (1, 0, {"rn0": "0.010"}), "n014": (1, 0, {"rn0": "0.014"}),
         "n030": (1, 0, {"rn0": "0.030"}),
         "dthalf": (1, 0, {"dt": "0.002"}), "dx28": (2, 0, {}),
         "cap2": (1, 0, {"f_hcap_upwind": "2"}), "grav2": (1, 0, {"f_gravity_correction": "2"}),
         "dd1": (1, 0, {"dd": "0.001", "dv": "0.001"})}


CHILD = {"dx7": "dx7_child", "dx35": "dx35_child"}         # 入れ子のケースの子格子(親と一緒に計算する)


def nested(ext):
    return isinstance(ext, str)


def grid(m, ext):
    """標高 (m)(行 0 が y の最も大きい側)"""
    a = np.loadtxt(os.path.join(DATA, "z_depth.txt"), skiprows=1)
    xs, ys = np.unique(a[:, 0]), np.unique(a[:, 1])
    z = -a[np.lexsort((a[:, 0], a[:, 1])), 2].reshape(len(ys), len(xs))[::-1]
    if m < 1:                                              # 子格子: 双一次の内挿
        q, r = z, round(1 / m)
        for ax, k, n in ((0, J0, NJ), (1, I0, NI)):
            p = k - 1 + (np.arange(r * n) + 0.5) / r - 0.5
            i = np.floor(p).astype(int)
            f = (p - i).reshape((-1, 1) if ax == 0 else (1, -1))
            q = q.take(i, ax) * (1 - f) + q.take(i + 1, ax) * f
        return q
    if nested(ext):
        r = int(ext[4:])
        z[J0 - 1:J0 - 1 + NJ, I0 - 1:I0 - 1 + NI] = grid(1 / r, 0).reshape(NJ, r, NI, r).mean(axis=(1, 3))
    elif ext:
        z = np.hstack([np.repeat(z[:, :1], ext, axis=1), z])
    ny, nx = z.shape[0] // m, z.shape[1] // m
    return z[:ny * m, :nx * m].reshape(ny, m, nx, m).mean(axis=(1, 3))


def centers(m, ext, shape):
    """セルの中心の x と y (m)"""
    ny, nx = shape
    if m < 1:
        return (I0 - 1.5 + (np.arange(nx) + 0.5) * m) * D0, (243 - (J0 - 1.5 + (np.arange(ny) + 0.5) * m)) * D0
    ext = 0 if nested(ext) else ext
    x = (m * np.arange(nx) + (m - 1) / 2 - ext) * D0
    y = (243 - (m * np.arange(ny) + (m - 1) / 2)) * D0
    return x, y


def folder(m, ext):
    return "input_" + (ext if nested(ext) else ("long%g" if ext else "dx%g") % (14 * m)).replace(".", "")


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
         "dt_recrd": "%g" % (0.024 if m == 0.5 or m == 2 else 0.02), "dir_data": "'%s'" % folder(m, ext), "dir_result": "'result_%s'" % case}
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
                ln += "".join("  %s = %s\n" % (k, s.pop(k)) for k in [k for k in s if k.startswith(("f_nonh", "nh_", "f_nh"))])
            out.append(ln)
    if m < 1:                                              # 子格子には沖の水位を与えない
        i = next(k for k, ln in enumerate(out) if ln.startswith("&list_bound_stage"))
        out[i:i + 4] = ["&list_nest\n", "/\n"]
    if s:
        sys.exit("unknown settings in case %s: %s" % (case, " ".join(s)))
    with open(os.path.join(HERE, "param_%s.txt" % case), "w", encoding="utf-8") as f:
        f.writelines(out)


def main():
    if sys.argv[1:] == ["list"]:
        print(" ".join(c for c in CASES if c not in CHILD.values()))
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
    for p, c in CHILD.items():
        r = round(1 / CASES[c][0])
        with open(os.path.join(HERE, "nest_%s.txt" % p), "w") as f:
            f.write("# id parent param r r_t i0 j0\n1 0 param_%s.txt\n2 1 param_%s.txt %d %d %d %d\n" % (p, c, r, r, I0, J0))
    for case in CASES:
        if case != "base":
            write_param(case, shapes[CASES[case][:2]])


if __name__ == "__main__":
    main()
