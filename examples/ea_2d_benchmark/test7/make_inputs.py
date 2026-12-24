#!/usr/bin/env python3
"""ea_2d_benchmark/test7(川と氾濫原のつながり)の入力と、感度のケースの設定を作る

  python3 make_inputs.py     input/ と、感度のケースの入力と設定を書く
    param_rivadv.txt                              川の移流項を落とさない(既定の設定)
    param_river200.txt・param_river600.txt        川のセルだけに、一定の流量(200・600 m³/s)を流す(input_river200/ など)。
    param_river200adv.txt・param_river600adv.txt  同上で、川の移流項を落とさない。refs.py の不等流の水面形と比べる

20 m 格子のセルの表(data_ea2013/test7_cells.csv.gz: 川と氾濫原の別、地盤高、川の占める割合、岸の天端)と、川の横断面
(test7_sections.csv.gz)から作る(表は ../extract_inputs.py が公式データから作ったもの。README の「川を格子で表す」)
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ea2d  # noqa: E402
import refs  # noqa: E402

RN = (refs.RN, 0.04)                                          # 川・氾濫原の粗度係数(報告書の指定)
SECTIONS = ("M015", "M025", "M035", "M045")                   # 川の出力の断面(流量の測線 1〜4)
ADV = {"川のセルどうしの間の移流項を落とす(既定は 1)。": "川のセルどうしの間の移流項も計算する(既定)。"}


def main():
    h, rows = ea2d.cell_table("test7_cells.csv.gz")
    dx = 20.0
    g = ea2d.Grid(float(h["x0"]), float(h["y0"]), int(h["nx"]), int(h["ny"]), dx)
    z, riv, plain = np.full((g.ny, g.nx), np.nan), np.zeros((g.ny, g.nx), bool), np.zeros((g.ny, g.nx), bool)
    share, crest = np.zeros(z.shape), np.full(z.shape, -999.0)
    for r in rows:
        a = int(r["j"]) - 1, int(r["i"]) - 1
        z[a] = float(r["z_m"])
        (riv if r["kind"] == "r" else plain)[a] = True
        share[a], crest[a] = float(r["share"] or 0), float(r["crest_m"] or -999)
    m, S = riv | plain, {"M%03d" % k: v for k, v in refs.sections()[0].items()}

    def across(name, zmax=99.0):
        """横断面の線の通る川のセル(左岸から)と、線がセルを通る長さ (m)"""
        a, out = S[name], {}
        for q in np.arange(a[0, 0], a[-1, 0], 2.0):
            c = g.cell(np.interp(q, a[:, 0], a[:, 2]), np.interp(q, a[:, 0], a[:, 3]))
            if riv[c[1] - 1, c[0] - 1] and z[c[1] - 1, c[0] - 1] < zmax:
                out[c] = out.get(c, 0.0) + 2.0
        return out

    def lowest(x, y, r, sel):
        """(x, y) から r m 以内で地盤高が最も低いセル"""
        k = np.argwhere(sel & (np.hypot(g.X - x, g.Y - y) < r))
        j, i = min(k, key=lambda c: z[c[0], c[1]])
        return int(i) + 1, int(j) + 1

    def crossing(name):
        """断面の最も低いセルを通って川を両岸まで横切る、行か列(短い方)に沿う測線の (右岸の i, j, 左岸の i, j)。両端は川の外の 1 セル"""
        i, j = min(across(name), key=lambda c: z[c[1] - 1, c[0] - 1])
        runs = []
        for a, b in ((1, 0), (0, 1)):
            e = []
            for s in (-1, 1):
                k = 1
                while riv[j + s * k * b - 1, i + s * k * a - 1]:
                    k += 1
                e.append((i + s * k * a, j + s * k * b))
            runs.append(e)
        e = min(runs, key=lambda e: abs(e[1][0] - e[0][0]) + abs(e[1][1] - e[0][1]))
        t = np.subtract(S[name][-1][2:], S[name][0][2:])      # 左岸から右岸へ
        return sum(sorted(e, key=lambda c: c[1] * t[1] - c[0] * t[0]), ())
    # プールブルック川の暗渠(直径 5 m の円形 = 同じ断面積の幅 3.927 × 高さ 5 m)と、氾濫原 1 の南端の堤防の開口(幅 10 m、敷高 10 m)
    L = "&list_struct_culvert\n"
    for n, (a, b, B, H, zb, ln) in enumerate(((lowest(384893, 240875, 25, plain), lowest(384925, 240915, 30, riv), math.pi * 1.25, 5, 6.25, 10),
                                              (lowest(384606, 242500, 28, plain), lowest(384678, 242385, 30, riv), 10, 10, 10, 0)), 1):
        L += ea2d.cells("culv_in_cell", n, [a]) + ea2d.cells("culv_out_cell", n, [b])
        L += "".join("  culv_%s(%d) = %g\n" % (k, n, v) for k, v in
                     (("width", round(B, 3)), ("height", H), ("zin", zb), ("zout", zb), ("length", ln), ("manning", 0.02)))
    # 下流端(断面 M054)は、水位流量曲線の流量を抜く取水。流量はセルに等分されるので、水位が下がっても水に浸かる低いセルを選ぶ
    a, b = S["M054"][[0, -1], 2:]
    t = (b - a) / np.hypot(*(b - a))
    end = np.argwhere(riv & (abs((g.X - a[0]) * t[1] - (g.Y - a[1]) * t[0]) < 1.5 * dx) & (z < 5.0))
    out = "&list_struct_diversion\n" + ea2d.cells("div_in_cell", 1, [(int(i) + 1, int(j) + 1) for j, i in sorted(end, key=lambda c: z[c[0], c[1]])])
    out += "".join("  div_rule(:,%d,1) = %.6g, %.6g\n" % (k, a, b) for k, (a, b) in enumerate(ea2d.series("7", "rating"), 1)) + "/\n"
    P = [(n,) + g.cell(x, y) + (1.0,) for n, x, y in ea2d.points("7")]
    R = [(n,) + min(across(n), key=lambda c: z[c[1] - 1, c[0] - 1]) + (1.0,) for n in SECTIONS]
    top, tv = list(across("M013", 9.0)), ea2d.series("7", "inflow_m3s")

    def write(name, m, h0, tv, P, L):
        d = os.path.join(HERE, name)
        ea2d.write(d, g, z, m, P, rn=np.where(riv, *RN), h0=np.where(m, np.maximum(h0 - np.nan_to_num(z), 0), 0),
                   bc=ea2d.bound("source", top, tv), files={"structure.txt": L}, lines=[crossing(n) for n in SECTIONS])
        np.savetxt(os.path.join(d, "rw.txt"), riv.astype(int), fmt="%d")
        np.savetxt(os.path.join(d, "width.txt"), np.where(riv, np.where(share >= 0.975, 9999.0, share * dx), 0.0), fmt="%.2f")
        np.savetxt(os.path.join(d, "crest.txt"), crest, fmt="%.3f")
    write("input", m, 9.8, tv, P + R, L + "/\n" + out)
    ea2d.check_grid(HERE, g)
    ea2d.write_param(HERE, "rivadv", {"tt": 86400, "dt_disp": 4320, "f_channel_advection": 1},
                     note=dict({"報告書が指定した 72 時間": "感度は 24 時間まで"}, **ADV))
    # 川のセルだけに一定の流量を流す。初めの水面は、いちばん近い断面の、不等流の水面形の水位
    near = np.argmin([np.hypot(g.X - v[:, 2].mean(), g.Y - v[:, 3].mean()) for v in S.values()], axis=0)
    for Q in refs.FLOWS:
        level = refs.backwater(Q, True)                       # {断面の番号: 水位}
        write("input_river%d" % Q, riv, np.array([level[int(k[1:])] for k in S])[near], [(0, Q), (1e5, Q)], R, out)
        for adv in (0, 1):
            ea2d.write_param(HERE, "river%d%s" % (Q, "adv" * adv), {"tt": 57600, "dt_disp": 2880, "dt_file": 57600, "f_channel_advection": adv, "fn_hinit": "'h0.txt'"}, inp="input_river%d" % Q,
                             note=dict({"報告書が指定した 72 時間": "水位がほぼ変わらなくなるまでの 16 時間", "間隔 (s)。6 時間": "間隔 (s)。計算の終わり", "プールブルック川の暗渠、氾濫原 1 の堤防の開口、": "",
                                        "水位 9.8 m の水平な水面。報告書の指定": "refs.py の不等流の水面形"}, **(ADV if adv else {})))


if __name__ == "__main__":
    main()
