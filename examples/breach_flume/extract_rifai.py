#!/usr/bin/env python3
"""breach_flume: Rifai ら(2019)の公開データ(HDF5)から、例題が使う計測値の CSV(data_rifai/)を作る

  python3 -I extract_rifai.py <Test_36.h5 などを置いたディレクトリ>

データ: Rifai, I., El kadi Abderrezzak, K., Erpicum, S., Archambeau, P., Violeau, D., Pirotton, M. and Dewals, B. (2018):
Accompanying dataset for: "Flow and detailed 3D morphodynamic data from laboratory experiments of fluvial dike breaching".
Zenodo, doi:10.5281/zenodo.1494800(CC BY 3.0)。記録の zip の Data_h5/Test_<番号>/Test_<番号>.h5 のうち、6 つの試験
(36・38・39・52・53・54)を使う。h5py が要る。

書くファイル(data_rifai/。時刻 t は、データのまま、越水が始まる時刻を 0 とする):
  tests.csv         試験の条件(流入量・浸透で抜ける流量・初めの水位・動かない底の高さ・水路の出口の多孔板)
  rating.csv        出口の多孔板の水位と流量の関係(133 点から 23 点を抜き出す)
  flow.csv          破堤口の流量・水路の出口の流量・水路の水位(5 秒ごとの平均。600 秒まで)
  breach.csv        破堤口の上流側・下流側の端の位置(堤防の、流れに直角な断面の最高点が、高さの半分の 0.15 m より低い
                    列の範囲。一度開いた列は閉じないとする)
  terrain_38.csv・terrain_53.csv   測った地盤高を 0.2 m のセルで平均したもの(mm。測れていないセルは空欄。
                    時刻は間引く)
"""
import os
import sys

import h5py
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_rifai")
SOURCE = ('# source: Rifai, I., El kadi Abderrezzak, K., Erpicum, S., Archambeau, P., Violeau, D., Pirotton, M. and Dewals, B. '
          '(2018), Accompanying dataset for "Flow and detailed 3D morphodynamic data from laboratory experiments of fluvial '
          'dike breaching", Zenodo, doi:10.5281/zenodo.1494800 (CC BY 3.0)\n')
TESTS = (36, 38, 39, 52, 53, 54)
T_END = 600.0          # 使う時間 (s)
BIN = 5.0              # 流量と水位を平均する幅 (s)
HD = 0.30              # 堤防の高さ (m)
CELL = 0.2             # 地盤高を平均するセル (m)
X0, YT, NX, NY = 0.0, 2.5, 35, 18      # 地盤高のセル: x = 0〜7 m、y = 2.5〜−1.1 m(北から)
GAUGES = ("z_G1", "z_G2", "z_G3")


def load(d, t):
    f = h5py.File(os.path.join(d, "Test_%d.h5" % t), "r")
    h = {k: np.array(v).squeeze() for k, v in f["Hydraulics"].items()}
    c = {k: np.array(v).squeeze() for k, v in f["Experimental_configuration"].items()}
    return h, c, f["Reconstruction"]


def edges(rec):
    """各時刻の (t, 破堤口の上流側の端, 下流側の端)。最初の行は、まだ開いていない最後の時刻(端は None)"""
    y = np.array(rec["y"]).squeeze()
    body = np.where((y >= 0.0) & (y <= 1.3))[0]           # 堤防の敷(のり尻からのり尻まで)
    opened, out, last = np.zeros(700, bool), [], None
    for k, t in enumerate(np.array(rec["t"]).squeeze()):
        if t > T_END + 60:
            break
        z = np.array(rec["z"][k]).T[body][:, :700]
        top = np.max(np.where(np.isnan(z), -9.0, z), axis=0)
        opened |= top < 0.5 * HD
        w = np.where(opened)[0]
        if last is not None and t <= last:
            continue
        if len(w):
            out.append((t, 0.01 * w[0], 0.01 * (w[-1] + 1)))
        else:
            out = [(t, None, None)]
        last = t
    return out


def cells(rec, k):
    """k 番目の地盤高 (1 cm 間隔) を CELL のセルで平均する。点が 3 割に満たないセルは NaN"""
    x, y, z = np.array(rec["x"]).squeeze(), np.array(rec["y"]).squeeze(), np.array(rec["z"][k]).T
    i, j = np.floor((x - X0) / CELL + 1e-6).astype(int), np.floor((YT - y) / CELL + 1e-6).astype(int)
    ii, jj = np.meshgrid(i, j)
    ok = ~np.isnan(z) & (ii >= 0) & (ii < NX) & (jj >= 0) & (jj < NY)
    s, n = np.zeros((NY, NX)), np.zeros((NY, NX))
    np.add.at(s, (jj[ok], ii[ok]), z[ok])
    np.add.at(n, (jj[ok], ii[ok]), 1)
    full = n > 0.3 * (CELL / 0.01) ** 2
    out = np.full((NY, NX), np.nan)
    out[full] = s[full] / n[full]
    return out


def main(d):
    os.makedirs(OUT, exist_ok=True)
    data = {t: load(d, t) for t in TESTS}
    with open(os.path.join(OUT, "tests.csv"), "w") as f:
        f.write(SOURCE)
        f.write("# Qi = inflow discharge; Qd = drainage (seepage) discharge; z0 = mean of the water levels at G1-G3 over the first 2 s; "
                "zrigid = level of the rigid bottom (-0.1 = 0.1 m of erodible sand in the channel and on the floodplain); "
                "plate = perforated plane at the downstream end (rating.csv); tend = end of the record\n")
        f.write("test,Qi_m3s,Qd_m3s,z0_m,zrigid_m,plate,tend_s\n")
        for t, (h, c, _) in data.items():
            z0 = np.mean([np.mean(h[g][:20]) for g in GAUGES])
            plate = [k for k in c if k.startswith("Rating")][0].split("_")[-1]
            f.write("%d,%.4f,%.5f,%.4f,%.1f,%s,%.0f\n" % (t, c["Q_i"], h["Q_d"], z0, c["z_bt"], plate, h["t"][-1]))
    with open(os.path.join(OUT, "rating.csv"), "w") as f:
        f.write(SOURCE)
        f.write("# rating curves of the perforated planes (every 6th point of the original curves)\n")
        f.write("plate,z_m,Q_m3s\n")
        for t in (36, 38, 39):
            c = data[t][1]
            k = [k for k in c if k.startswith("Rating")][0]
            for a, b in list(zip(*c[k]))[::6]:
                f.write("%s,%.4f,%.6f\n" % (k.split("_")[-1], a, b))
    with open(os.path.join(OUT, "flow.csv"), "w") as f:
        f.write(SOURCE)
        f.write("# means over %g s centred at t (original: 10 values per second). Qb = breach discharge (from the mass balance of the "
                "channel); Qo = outflow at the downstream end; zG1-zG3 = water levels in the channel\n" % BIN)
        f.write("test,t_s,Qb_Ls,Qo_Ls,zG1_mm,zG2_mm,zG3_mm\n")
        for t, (h, c, _) in data.items():
            for n in range(int(T_END / BIN)):
                k = (h["t"] >= n * BIN) & (h["t"] < (n + 1) * BIN)
                f.write("%d,%.1f,%.2f,%.2f,%s\n" % (t, (n + 0.5) * BIN, 1e3 * np.mean(h["Q_b"][k]), 1e3 * np.mean(h["Q_o"][k]),
                                                   ",".join("%.1f" % (1e3 * np.mean(h[g][k])) for g in GAUGES)))
    with open(os.path.join(OUT, "breach.csv"), "w") as f:
        f.write(SOURCE)
        f.write("# upstream and downstream edges of the breach, derived from the digital elevation models: range of the 1 cm columns whose "
                "highest point across the dike (y = 0-1.3 m) is below half the dike height (0.15 m); a column once open stays open; "
                "blank = last survey before the breach opens\n")
        f.write("test,t_s,x1_m,x2_m\n")
        for t, (_, _, rec) in data.items():
            for row in edges(rec):
                f.write("%d,%.0f,%s\n" % (t, row[0], ",".join("" if v is None else "%.2f" % v for v in row[1:])))
    for t in (38, 53):
        rec = data[t][2]
        times = np.array(rec["t"]).squeeze()
        with open(os.path.join(OUT, "terrain_%d.csv" % t), "w") as f:
            f.write(SOURCE)
            f.write("# elevation (mm) averaged over %g m cells from the 1 cm digital elevation models; blank = fewer than 30 %% of the "
                    "points measured. Not all times are kept. y = centre of the row, xNNN = centre of the column (cm)\n" % CELL)
            f.write("t_s,y_m," + ",".join("x%03.0f" % (100 * (X0 + CELL * (i + 0.5))) for i in range(NX)) + "\n")
            last = -9e9
            for k, tm in enumerate(times):
                if tm > T_END + 60:
                    break
                if tm - last < max(4.0, 0.08 * tm):
                    continue
                last = tm
                z = cells(rec, k)
                for j in range(NY):
                    f.write("%.0f,%.1f," % (tm, YT - CELL * (j + 0.5))
                            + ",".join("" if np.isnan(v) else "%.0f" % (1e3 * v) for v in z[j]) + "\n")
    for n in sorted(os.listdir(OUT)):
        print("wrote data_rifai/%s (%d bytes)" % (n, os.path.getsize(os.path.join(OUT, n))))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 -I extract_rifai.py <directory with Test_36.h5, Test_38.h5, ...>")
    main(sys.argv[1])
