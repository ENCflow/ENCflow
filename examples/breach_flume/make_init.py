#!/usr/bin/env python3
"""breach_flume: 川沿いの砂の堤防が越水で壊れる室内実験(Rifai ら 2019)の入力と設定を作る

  python3 make_init.py                 CASES のすべてのケースの入力(input_<ケース>/)と設定(param_<ケース>.txt)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: wall_53 terr_53)

ケース名は <堤防の表し方>_<試験の番号>[_f0]。
  表し方   dem  = 測った地盤高を、時刻を追ってそのまま与える(解像堤防。流れだけを計算する)
           terr = 堤防を地盤高で表し(解像堤防)、測った破堤口の幅に合わせて下げる(規定底面運動)
           wall = 堤防を仮想壁面で表し、測った破堤口の幅に合わせて破堤させる(&list_channel_breach)
           ero  = 堤防を砂の地盤で表し、掃流砂と崩落に削らせる(破堤口の幅も計算する)。格子 0.1 m
  試験     38 = 底が動かない(流入 99 L/s)、53 = 底も砂(100 L/s)。36・52 は流入 72 L/s、39・54 は 120〜125 L/s の組
  _f0      仮想壁面の破堤口の扱いを f_br_flow = 0(入力の地盤を底とする堰の式だけ)にする
  param.txt は wall_53 の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、行を差し替えて書く。

座標: 論文の座標(x = 堤防の上流の端から下流向き、y = 氾濫原の側ののり尻から水路の向き)を、計算の東と北にとる
(ラスタの 1 行目が水路の左岸)。

入力の作り方(README の「入力の作り方」):
  水路     y = 0.7〜2.5 m(堤防の天端の川側の肩から左の側壁まで、幅 1.8 m)。上流の x = −6.6〜−2.8 m は、流入槽の水面積
           (約 1.2 m × 5.8 m)に当たる分だけ水路を延ばしたもの。右岸の、堤防の上下流は固定の 1:2 ののり面
  氾濫原   x = 0〜7 m、y = −1.1〜0 m の平らな台。南の縁は自由流出(実験の台の縁は段落ち)
  流入     測った流入量 − 浸透で抜ける流量(一定。堤防の中の浸透は計算しない)
  初め     越水の始まりの 60 秒前から計算する。実験では、流入と出口の流量の差で水路の水位が上がりながら越水が始まる
           ので、測った初めの水位から、水の収支で 60 秒さかのぼった水位まで水を入れ、流速も与える
  出口     多孔板の水位と流量の関係(rating.csv)で、下流の端の 0.4 m の、底が平らなセルから水を抜く(排水ポンプの機能を使う)
  破堤口   測った端の位置(breach.csv)から、堤防に沿うセルごとに開いた割合 p を求める。一部だけ開いたセルの天端の高さは、
           越流の式の流量が「幅の p 倍だけ全部開いた」流量と同じになる高さ h(1 − p^(2/3)) にする(h は測った水位)。
           一度下がった天端は戻さない
  砂の層   底も砂の試験は、水路(x > −2.8 m)と氾濫原と、破堤口になる堤防の下に 0.10 m。固定ののり面・流入槽・破堤しない
           堤防は 0(ero は堤防も全部が砂)
"""
import csv
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_rifai")
RUNS = ["dem_38", "dem_53", "terr_38", "terr_53", "wall_38", "wall_53"]
SENS = (["%s_%d" % (r, t) for t in (36, 39, 52, 54) for r in ("terr", "wall")]
        + ["wall_%d_f0" % t for t in (36, 38, 39, 52, 53, 54)] + ["ero_38", "ero_53"])
CASES = RUNS + SENS

X0, X1, Y0, Y1 = -6.6, 12.6, -1.1, 2.5     # 計算の範囲 (m)
X_CH = -2.8                                # 水路の上流端(これより上流は流入槽の分)
LD = 7.0                                   # 堤防の長さ(x = 0〜LD)
Y_WALL = 0.7                               # 仮想壁面の位置 = 堤防の天端の川側の肩 = 水路の右の縁
Y_TOE = 1.3                                # 川側ののり尻(陸側ののり尻は y = 0)
HD = 0.30                                  # 堤防の高さ (m)
SPIN = 60.0                                # 助走 (s)。越水の始まり(実験の t = 0)は計算の 60 秒
T_RUN = 600.0                              # 計算する時間 (s。越水の始まりから)
SAND = 0.10                                # 底の砂の厚さ (m)
N_FIXED, N_SAND = 0.013, 0.015             # 粗度係数(動かない底、砂の底)
NOTCH = (2.5, 2.6, 0.02)                   # 天端の切り欠き(x の範囲、深さ)
PHI = 33.0                                 # ero の崩落の角度 (deg)
GAUGE = ((-0.3, 1.9), (7.0, 1.9), (10.5, 1.9))    # 水位計 G1〜G3 の位置(論文の図 3 から)


def table(name):
    """data_rifai/ の CSV(# で始まる行は説明)を、見出しの行と残りの行に分けて返す"""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        rows = list(csv.reader(l for l in f if not l.startswith("#")))
    return rows[0], rows[1:]


def tests():
    head, rows = table("tests.csv")
    return {int(r[0]): dict(zip(head, r)) for r in rows}


def flow(test):
    """5 秒ごとの平均 (t, Qb, Qo, 水位 G1, G2, G3)。流量は m3/s、水位は m"""
    a = np.array([[float(v) for v in r[1:]] for r in table("flow.csv")[1] if int(r[0]) == test])
    return np.column_stack([a[:, 0], a[:, 1:3] / 1e3, a[:, 3:] / 1e3])


def edges(test):
    """破堤口の端の時系列 (t, x1, x2)。まだ開いていない時刻は x1 = x2"""
    out = []
    for r in table("breach.csv")[1]:
        if int(r[0]) == test:
            out.append((float(r[1]), float(r[2] or 0.0), float(r[3] or 0.0)))
    return out


def terrain(test):
    """測った地盤高 {t: (行 = 北から, 列 = 上流から)} (m)。測れていないセルは NaN。0.2 m のセル"""
    out = {}
    for r in table("terrain_%d.csv" % test)[1]:
        out.setdefault(float(r[0]), []).append([float(v) / 1e3 if v else np.nan for v in r[2:]])
    return {t: np.array(z) for t, z in out.items()}


class Grid:
    def __init__(self, dx):
        self.dx = dx
        self.nx, self.ny = int(round((X1 - X0) / dx)), int(round((Y1 - Y0) / dx))
        self.x = X0 + dx * (np.arange(self.nx) + 0.5)
        self.y = Y1 - dx * (np.arange(self.ny) + 0.5)
        x, y = np.meshgrid(self.x, self.y)
        self.dike = (x > 0) & (x < LD)                     # 堤防のある列
        self.chan = y > Y_WALL                             # 水路(仮想壁面の川側)
        self.mask = self.chan | self.dike
        self.body = self.dike & (y > 0) & (y < Y_TOE)      # 堤防の敷
        self.slope = np.where((y < Y_TOE) & self.chan & ~self.dike & (x > X_CH), (Y_TOE - y) / 2, 0.0)   # 固定ののり面
        self.levee = np.where(self.body, np.clip(np.minimum(y, Y_TOE - y) / 2, 0.0, HD), 0.0)            # 堤防の断面(1:2)
        self.basin = x < X_CH

    def cell(self, x, y):
        """点を含むセルの番号(1 スタート)"""
        return int(math.floor((x - X0) / self.dx + 1e-9)) + 1, int(math.floor((Y1 - y) / self.dx + 1e-9)) + 1


def crest(test, g):
    """セルの列ごとの天端の高さの割合(1 = もとの高さ、0 = 氾濫原の高さ)の時系列 (t, 割合[時刻, 列])"""
    e, m = edges(test), flow(test)
    level = np.interp([t for t, _, _ in e], m[:, 0], m[:, 3:].mean(axis=1))
    lo, hi = g.x - g.dx / 2, g.x + g.dx / 2
    out, f = [], np.ones(g.nx)
    for (t, x1, x2), h in zip(e, level):
        p = np.clip((np.minimum(hi, x2) - np.maximum(lo, x1)) / g.dx, 0.0, 1.0)
        r = np.where(p < 1e-6, 1.0, np.where(p > 1 - 1e-6, 0.0, h / HD * (1 - p ** (2 / 3))))
        f = np.minimum(f, np.clip(r, 0.0, 1.0))
        out.append(f)
    return np.array([t for t, _, _ in e]), np.array(out)


def filled(z, g):
    """測った地盤高の空いたセルを埋める: 列の中で挟まれたセルは内挿、川の側は左の側壁で 0 になる直線、陸の側は端の値"""
    out = g.slope.copy()
    cols = np.where(g.dike[0])[0]
    for c, i in enumerate(cols):
        k = np.where(~np.isnan(z[:, c]))[0]
        v = np.interp(np.arange(g.ny), k, z[k, c])
        top = np.arange(k[0])
        v[top] = z[k[0], c] * (Y1 - g.y[top]) / (Y1 - g.y[k[0]])
        out[:, i] = v
    return out


def write(d, name, a, fmt="%.4f"):
    np.savetxt(os.path.join(HERE, d, name), a, fmt=fmt)


def bedmotion(d, g, series):
    """規定底面運動の表とファイル。series = [(計算の時刻, 累積変位)]。堤防の列だけの窓で書く"""
    os.makedirs(os.path.join(HERE, d, "bm"), exist_ok=True)
    i = np.where(g.dike[0])[0]
    with open(os.path.join(HERE, d, "bm", "bmlist.txt"), "w") as f:
        for n, (t, dz) in enumerate(series):
            write(d, "bm/d%03d.txt" % n, dz[:, i])
            f.write("%.1f bm/d%03d.txt %d 1 %d %d\n" % (t, n, i[0] + 1, len(i), g.ny))
    with open(os.path.join(HERE, d, "bedmotion.txt"), "w") as f:
        f.write("&list_bedmotion\n  fn_bmlist = 'bm/bmlist.txt'\n/\n")


def channel(d, g, test, f0):
    """仮想壁面の堤防と、破堤口(堤防に沿うセルごとに 1 サイト)"""
    t, f = crest(test, g)
    river = g.cell(0.0, Y_WALL + g.dx / 2)[1]
    s, n = [], 0
    for i in range(g.nx):
        if f[-1, i] > 0.999:
            continue
        n += 1
        s.append("  br_cell(:,%d) = %d, %d, %d, %d\n" % (n, i + 1, river, i + 1, river + 1))
        pts = [(0.0, 1.0)] + [((SPIN + a) / 60, b) for a, b in zip(t, f[:, i])]
        s += ["  br_series(:,%d,%d) = %.5f, %.4f\n" % (k + 1, n, *p) for k, p in enumerate(pts)]
    with open(os.path.join(HERE, d, "channel.txt"), "w") as fo:
        fo.write("&list_channel\n  bank0 = %.2f\n  f_bank_datum = 1\n/\n&list_channel_breach\n%s%s/\n"
                 % (HD, "  f_br_flow = 0\n" if f0 else "", "".join(s)))


def rating(c):
    """出口の多孔板の (水位, 流量)"""
    return np.array([[float(r[1]), float(r[2])] for r in table("rating.csv")[1] if r[0] == c["plate"]])


def inflow(c):
    return float(c["Qi_m3s"]) - float(c["Qd_m3s"])


def start(c, g, z):
    """計算の初めの水位と流速。測った初めの水位から、水路の水の収支(流入 − 出口の流量)で SPIN 秒さかのぼる"""
    q, e, dt = rating(c), float(c["z0_m"]), 0.1
    for _ in range(int(round(SPIN / dt))):
        e -= dt * (inflow(c) - np.interp(e, *q.T)) / (g.dx ** 2 * np.sum(g.chan & g.mask & (z < e)))
    volume = g.dx ** 2 * np.sum(np.maximum(e - z, 0.0)[g.chan & g.mask])
    return e, 0.5 * (inflow(c) + np.interp(e, *q.T)) * (X1 - X0) / volume


def boundary(d, g, c):
    q = rating(c)
    rows = [j + 1 for j in range(g.ny) if g.chan[j, 0]]
    with open(os.path.join(HERE, d, "boundary.txt"), "w") as f:
        f.write("&list_bound_edge\n  f_bc_s = 1\n/\n&list_bound_inflow\n")
        f.writelines("  inflow_cell(:,%d,1) = 1, %d\n" % (k + 1, j) for k, j in enumerate(rows))
        f.write("  inflow_val(:,1,1) = 0.0, %.6f\n  inflow_dist(1) = 2\n/\n" % inflow(c))
    # 出口: 下流の端の 0.4 m の、底が平らなセルから等分に抜く(のり面のセルは水位が下がると乾き、その分が抜けなくなる)。
    # 流量は先頭のセルの水位で決まるので、水位計 G3 と同じ y の、上流側のセルを先頭にする
    n = int(round(0.4 / g.dx))
    out = [(g.nx - k, j) for k in range(n) for j in rows if g.slope[j - 1, g.nx - 1] == 0]
    out.sort(key=lambda a: (abs(g.y[a[1] - 1] - GAUGE[2][1]), a[0]))
    with open(os.path.join(HERE, d, "structure.txt"), "w") as f:
        f.write("&list_struct_pump\n")
        f.writelines("  pump_in_cell(:,%d,1) = %d, %d\n" % (k + 1, *a) for k, a in enumerate(out))
        f.write("  f_pump_ref(1) = 0\n")
        f.writelines("  pump_rule(:,%d,1) = %.4f, %.6f\n" % (k + 1, *p) for k, p in enumerate(q))
        f.write("/\n")


def record(d, g):
    """測線 1 = 破堤口から氾濫原へ出る流量(y = −0.4 m)、2・3 = 水路の流量、プローブ = 水位計 G1〜G3"""
    a, b = g.cell(0.001, -0.35), g.cell(LD - 0.001, -0.35)
    j = [k + 1 for k in range(g.ny) if g.chan[k, 0]]
    with open(os.path.join(HERE, d, "record.txt"), "w") as f:
        f.write("&list_record\n  pbxytype = 0\n")
        f.writelines("  pbxy(:,%d) = %d, %d\n" % (k + 1, *g.cell(*p)) for k, p in enumerate(GAUGE))
        f.write("  flxytype = 0\n  flxy(:,1) = %d, %d, %d, %d\n" % (*a, *b))
        for k, x in ((2, -1.0), (3, 10.0)):
            i = g.cell(x, 1.9)[0]
            f.write("  flxy(:,%d) = %d, %d, %d, %d\n" % (k, i, max(j), i, min(j)))
        f.write("/\n")


def param(case, new, drop):
    """param.txt の行を差し替えて param_<ケース>.txt を書く。new = {キー: 値}、drop = 消すキーとグループの名前"""
    out, skip = [], False
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8"):
        if line.startswith("!"):
            continue
        if line.startswith("&"):
            skip = line.strip()[1:] in drop
        m = re.match(r"\s+(\w+)\s*=", line)
        if skip or (m and m.group(1) in drop):
            if line.startswith("/"):
                skip = False
            continue
        if m and m.group(1) in new:
            line = "  %s = %s\n" % (m.group(1), new[m.group(1)])
        out.append(line)
        if m and m.group(1) == "fn_initial":
            out += ["  %s = %s\n" % (k, v) for k, v in new.items() if k == "fn_bedmotion"]
        if m and m.group(1) == "fluv_sgrav":
            out += ["  %s = %s\n" % (k, v) for k, v in new.items() if k in ("f_repose", "repose_phi")]
    with open(os.path.join(HERE, "param_%s.txt" % case), "w", encoding="utf-8") as f:
        f.write("! examples/breach_flume: %s(make_init.py が param.txt から作る)\n" % case)
        f.writelines(re.sub(r"\n\n\n+", "\n\n", "".join(out)))


def make(case):
    rep, test, *opt = case.split("_")
    test, d = int(test), "input_" + case
    c = tests()[test]
    g = Grid(0.1 if rep == "ero" else 0.2)
    sand = float(c["zrigid_m"]) < 0
    os.makedirs(os.path.join(HERE, d), exist_ok=True)
    z = np.where(g.mask, g.slope, 0.0)
    if rep == "dem":
        low = -SAND if sand else 0.0                           # 動かない底より下は測定の誤差
        m = {t: np.maximum(filled(v, g), low) for t, v in terrain(test).items()}
        t0 = min(m)
        z = np.where(g.mask, m[t0], 0.0)
        bedmotion(d, g, [(0.0, np.zeros_like(z))] + [(SPIN + t, np.where(g.mask, v - m[t0], 0.0)) for t, v in m.items() if t > t0])
    elif rep == "terr":
        z = z + g.levee
        t, f = crest(test, g)
        dz = [np.where(g.body, np.minimum(g.levee, HD * v[None, :]) - g.levee, 0.0) for v in f]
        bedmotion(d, g, [(0.0, np.zeros_like(z))] + [(SPIN + a, b) for a, b in zip(t, dz)])
    elif rep == "ero":
        z = z + g.levee
        i = (g.x > NOTCH[0]) & (g.x < NOTCH[1])
        z[:, i] = np.minimum(z[:, i], HD - NOTCH[2])
    write(d, "x.txt", g.mask.astype(int), "%d")
    write(d, "z.txt", z)
    e, u = start(c, g, z)
    write(d, "h.txt", np.where(g.mask & g.chan, np.maximum(e - z, 0.0), 0.0))
    boundary(d, g, c)
    record(d, g)
    new = {k: "'%s/%s'" % (d, v) for k, v in (("fn_boundary", "boundary.txt"), ("fn_structure", "structure.txt"),
                                               ("fn_channel", "channel.txt"), ("fn_record", "record.txt"))}
    new.update(dir_data="'%s'" % d, dir_result="'result_%s'" % case, rn0=repr(N_SAND if sand else N_FIXED), u0="%.3f" % u)
    drop = set()
    if rep == "wall":
        write(d, "rw.txt", g.chan.astype(int), "%d")
        channel(d, g, test, "f0" in opt)
    else:
        drop |= {"fn_channel", "fn_rw"}
    if rep in ("dem", "terr"):
        new["fn_bedmotion"] = "'%s/bedmotion.txt'" % d
    if rep == "ero" or (sand and rep != "dem"):
        lay = np.where(g.mask & ~g.basin & (g.slope == 0), SAND if sand else 0.0, 0.0)
        if rep != "ero":                                   # 破堤しない堤防(と、その下の砂)は動かない
            lay[g.body & (crest(test, g)[1][-1] > 0.5)] = 0.0
        write(d, "sd.txt", lay + (z if rep == "ero" else 0.0) * g.body)
    else:
        drop |= {"fn_geomorph", "f_sdtype", "fn_sd", "list_geomorph"}
    if rep == "ero":
        new.update(dt="0.02", nx=str(g.nx), ny=str(g.ny), dx="0.1", dy="0.1", f_repose="1", repose_phi=repr(PHI))
    if case != "wall_53":
        param(case, new, drop)
    elif "u0 = %.3f " % u not in open(os.path.join(HERE, "param.txt"), encoding="utf-8").read():
        sys.exit("param.txt: u0 should be %.3f" % u)
    print("%-10s input_%s/ %d x %d cells of %g m" % (case, case, g.nx, g.ny, g.dx))


if __name__ == "__main__":
    for name in sys.argv[1:] or CASES:
        if name not in CASES:
            sys.exit("unknown case: %s (known: %s)" % (name, " ".join(CASES)))
        make(name)
