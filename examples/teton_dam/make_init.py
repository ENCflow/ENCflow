#!/usr/bin/env python3
"""teton_dam の入力と設定の生成(1976 年 6 月のティートンダム決壊の洪水)

  python3 make_init.py          入力(input_100m/・input_200m/・input_200m_mean/)と、全ケースの設定(param_<ケース>_<段>.txt)を書く
  python3 make_init.py list     計算するケース名を表示する(Makefile が使う)

地形(terrain/)は fetch_terrain.py が、米国地質調査所の標高と水路網から作ったもの。観測(data_usgs/)と、貯水池から出た流量(data_hec/)は
報告書から写したもの(README の「データの出典と利用条件」)。
座標は UTM 12 帯(NAD83)、標高は NAVD88 (m)。時刻 t = 0 は 1976 年 6 月 5 日 11:00。
設定は param.txt(ケース base の flood の段の、注釈つきの雛形)の行を差し替えて書く。
"""
import csv
import os
import re
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
X0, Y1, LX, LY = 396000.0, 4874000.0, 64000.0, 72000.0         # 計算格子の北西の角と、大きさ (m)
FT3, ACREFT = 0.3048 ** 3, 43560 * 0.3048 ** 3                 # ft3、エーカー・フィート → m3
T0, T_BREACH = 11.0, 11.95                                     # t = 0 と決壊の時刻(6 月 5 日 0 時からの時間)
Q_TETON, Q_HENRYS, Q_SNAKE = 27.0, 71.0, 233.0                 # 川の流量 (m3/s)(README の「計算の設定」)

# ケース: (格子間隔 (m), 地形 crest = 盛土の天端を残す・mean = セルの平均の標高だけ, 粗度の倍率, ダムの流量, 乾いた床へ進む前縁の流速 f_front_velocity,
#          陸のセルから取り除く水: 速さ (mm/h) と、量の上限 (m)。None は取り除かない)
CASES = {"base": (100, "crest", 1.0, "hec", 0, None),
         "g200": (200, "crest", 1.0, "hec", 0, None),
         "mean": (200, "mean", 1.0, "hec", 0, None),
         "n075": (200, "crest", 0.75, "hec", 0, None),
         "n125": (200, "crest", 1.25, "hec", 0, None),
         "qstep": (200, "crest", 1.0, "step", 0, None),
         "qpeak": (200, "crest", 1.0, "peak", 0, None),
         "infil": (200, "crest", 1.0, "hec", 0, (10, 0.2)),
         "hold": (200, "crest", 1.0, "hec", 0, (1000, 0.3)),
         "front": (200, "crest", 1.0, "hec", 1, None)}
# 段: (時間刻み (s)(100 m 格子の値。200 m 格子は 2 倍), 始まりと終わり (h), 復元, 保存, 分布の出力の間隔, 記録の間隔)
STAGES = {"warm": (5, 0, 24, 0, 1, "24 hour", "1 hour"),
          "flood": (2, 0, 11, 2, 1, "30 min", "1 min"),
          "after": (4, 11, 61, 2, 0, "1 hour", "4 min")}
LONG, SHORT = ("base", "g200", "infil", "hold"), 37            # after を最後(61 h)まで回すケースと、ほかのケースの終わり (h)

# 地点: 名前、種類(river = いちばん近い河道のセル、land = いちばん近い陸のセル)、位置。町は中心と、東西南北へ 800 m の 5 点
_CROSS = ((0, 0), (0, 800), (0, -800), (800, 0), (-800, 0))
PLACES = (("Teton Canyon", "river", [(454250, 4862900)]),
          ("Canyon mouth", "river", [(451350, 4864750)]),
          ("Teton", "land", [(445900, 4860800), (445900, 4862000), (445900, 4863500)]),
          ("Sugar City", "land", [(439880 + a, 4858040 + b) for a, b in _CROSS]),
          ("Rexburg", "land", [(436080 + a, 4852850 + b) for a, b in _CROSS]),
          ("Henrys Fork gauge", "river", [(427300, 4852960)]),
          ("Menan bridge", "river", [(422900, 4844000)]),
          ("Roberts", "land", [(409280 + a, 4841410 + b) for a, b in _CROSS]),
          ("Idaho Falls", "river", [(415590, 4816090)]),
          ("Shelley gauge", "river", [(408070, 4807263)]))
# 測線: 名前、始点(右岸)と終点(左岸)。始点から終点へ向かって右へ抜ける流れが正
LINES = (("Teton Canyon", (454650, 4863600), (454650, 4860300)), ("Teton", (443000, 4866800), (445700, 4857800)),
         ("Menan Buttes", (423600, 4853500), (423600, 4840500)), ("Snake River above Idaho Falls", (412400, 4826800), (418400, 4826800)),
         ("Idaho Falls", (413000, 4818000), (418000, 4818000)), ("Shelley gauge", (408050, 4810500), (408050, 4803600)))


def table(*path):
    with open(os.path.join(HERE, *path), encoding="utf-8") as fp:
        return list(csv.DictReader(l for l in fp if not l.startswith("#")))


def grid(name, dx):
    return np.loadtxt(os.path.join(HERE, "terrain", "%s_%dm.txt.gz" % (name, dx)))


def outflow(kind):
    """ダムから出る流量の折れ線 [(時刻 min(t = 0 は 11:00), 流量 m3/s)]。川の流量を含む
    hec   貯水池の水位の記録から 1 次元の不定流の計算で求められた曲線(data_hec/outflow.csv)
    step  貯水池の記録(水位の読みの間に出た量)を、そのまま区間の平均の流量にしたもの
    peak  峡谷で痕跡から求められた最大流量 230 万 ft3/s が 13:00 に出たとする三角形。総量は貯水池の記録と同じ"""
    res = [(float(r["hour"]), float(r["volume_acreft"]) * ACREFT) for r in table("data_usgs", "reservoir.csv")]
    total = sum(v for _, v in res)
    if kind == "hec":
        q = [((float(r["hour"]) - T0) * 60, max(float(r["q_ft3s"]) * FT3, Q_TETON)) for r in table("data_hec", "outflow.csv")]
        q = [(0, Q_TETON), (q[0][0] - 0.1, Q_TETON)] + q
    elif kind == "step":
        q = [(0, Q_TETON), ((T_BREACH - T0) * 60, Q_TETON)]
        for (a, _), (b, v) in zip(res[:-1], res[1:]):
            f = Q_TETON + v / ((b - a) * 3600)
            q += [((a - T0) * 60 + 0.1, f), ((b - T0) * 60, f)]
    else:
        peak = 2.3e6 * FT3
        t = 2 * total / peak / 3600
        q = [(0, Q_TETON), ((T_BREACH - T0) * 60, Q_TETON), ((13.0 - T0) * 60, peak), ((T_BREACH + t - T0) * 60, Q_TETON)]
    return q + [(q[-1][0] + 0.1, Q_TETON), (99999, Q_TETON)]


def steady_depth():
    """川の中心線の点ごとの (x, y, 水深)。与える流量が定常に流れるときの水深で、助走の初めに置く。下流の端は等流とし、上流へ 100 m ずつ、
    水面の勾配が摩擦の勾配に等しくなる水深を求める(速度水頭は省く。限界水深より浅くしない)"""
    rows, out = table("terrain", "rivers.csv"), []
    for name, q in (("Snake River", Q_SNAKE + Q_HENRYS + Q_TETON), ("Henrys Fork", Q_HENRYS + Q_TETON), ("Teton River", Q_TETON), ("South Teton River", Q_TETON)):
        x, y, bed, w = np.array([[float(r[k]) for k in ("x_m", "y_m", "bed_m", "width_m")] for r in rows if r["river"] == name]).T
        k, critical = 0.038 * q / w, (q * q / 9.81 / w ** 2) ** (1 / 3)
        friction = lambda i, h: 100.0 * k[i] ** 2 / h ** (10 / 3)                  # 100 m で下がる水面 (m)
        h = np.maximum((k / np.sqrt(max((bed[-20] - bed[-1]) / 1900, 1e-4))) ** 0.6, critical)
        for i in range(len(h) - 2, -1, -1):
            lo, hi = critical[i], 30.0
            for _ in range(40):
                m = (lo + hi) / 2
                if bed[i] + m - (friction(i, m) + friction(i + 1, h[i + 1])) / 2 > bed[i + 1] + h[i + 1]:
                    hi = m
                else:
                    lo = m
            h[i] = hi
        out.append(np.c_[x, y, h])
    return np.vstack(out)


def write_input(dx, terrain):
    """1 つの格子の入力。返り値は、ディレクトリの名前と、格子の大きさ"""
    name = "input_%dm%s" % (dx, "" if terrain == "crest" else "_mean")
    os.makedirs(name, exist_ok=True)
    save = lambda f, a, fmt: np.savetxt(os.path.join(name, f), a, fmt=fmt)
    z, mask = grid("z", dx), grid("mask", dx) > 0
    crest = grid("crest", dx)
    if terrain == "crest":
        z = np.maximum(z, crest)
    ny, nx = z.shape
    kind, width = np.zeros((ny, nx), int), np.zeros((ny, nx))
    for r in table("terrain", "channel_%dm.csv" % dx):
        j, i = int(r["j"]) - 1, int(r["i"]) - 1
        kind[j, i], width[j, i], z[j, i] = int(r["kind"]), float(r["width_m"]), float(r["bed_m"])
    x, y = np.meshgrid(X0 + (np.arange(nx) + 0.5) * dx, Y1 - (np.arange(ny) + 0.5) * dx)
    river = kind > 0
    save("z.txt", z, "%.2f")
    save("mask.txt", mask, "%d")
    save("rw.txt", river, "%d")
    save("width.txt", np.where(width >= 0.95 * dx, 9999.0, width), "%.1f")
    h0, p = np.zeros((ny, nx)), steady_depth()
    for j, i in np.argwhere(kind == 1):
        h0[j, i] = p[((p[:, 0] - x[j, i]) ** 2 + (p[:, 1] - y[j, i]) ** 2).argmin(), 2]
    save("h0.txt", h0, "%.2f")

    rough, s, t = table("data_usgs", "roughness.csv"), 0.0, 0.0  # 粗度: 断面の真ん中からの距離の重みで補間
    for r in rough:
        w = ((x - float(r["x_m"])) ** 2 + (y - float(r["y_m"])) ** 2 + 1000.0 ** 2) ** -1.5
        s, t = s + w * float(r["n"]), t + w
    for f in sorted({c[2] for c in CASES.values() if c[0] == dx and c[1] == terrain}):
        save("rn%s.txt" % ("" if f == 1.0 else "_%03d" % round(100 * f)), s / t * f, "%.4f")
    for c in CASES.values():
        if c[0] == dx and c[1] == terrain and c[5]:
            save("ksv_%d.txt" % c[5][0], np.where(river, 0, c[5][0]), "%d")  # 水を取り除く速さ (mm/h)。河道のセルは 0

    def cells(f, c):
        with open(os.path.join(name, f), "w") as fp:
            fp.writelines("%d %d\n" % (i + 1, j + 1) for j, i in c)

    def series(f, q):
        with open(os.path.join(name, f), "w") as fp:
            fp.writelines("%.1f %.1f\n" % p for p in q)

    dam = np.argwhere((kind == 2) & (x > 456000) & (width > 0.3 * dx))
    c = np.argwhere(kind == 1)
    henrys = c[c[:, 0].argmin()]                                  # いちばん北の河道のセル
    c = c[Y1 - (c[:, 0] + 0.5) * dx < 4846500]
    c = c[c[:, 1] >= c[:, 1].max() - 1]
    snake = c[width[c[:, 0], c[:, 1]].argmax()]                   # スネーク川の上流の端(いちばん東の 2 列)の、いちばん広いセル
    cells("src_dam.txt", dam)
    cells("src_henrys.txt", [henrys])
    cells("src_snake.txt", [snake])
    series("q_teton.txt", [(0, Q_TETON), (99999, Q_TETON)])
    series("q_henrys.txt", [(0, Q_HENRYS), (99999, Q_HENRYS)])
    series("q_snake.txt", [(0, Q_SNAKE), (99999, Q_SNAKE)])
    for k in ("hec", "step", "peak"):
        series("q_%s.txt" % k, outflow(k))

    with open(os.path.join(name, "record.txt"), "w", encoding="utf-8") as fp:
        fp.write("&list_record\n  pbxytype = 0             ! セル番号(列, 行)で指定\n")
        n = 0
        for place, k, points in PLACES:
            ok = mask & (river if k == "river" else ~river & ~(crest > 0))
            j, i = np.where(ok)
            for px, py in points:
                n += 1
                a = np.hypot(x[j, i] - px, y[j, i] - py).argmin()
                fp.write("  pbxy(:,%d) = %d, %d   ! %s\n" % (n, i[a] + 1, j[a] + 1, place))
        fp.write("  flxytype = 0\n")
        for n, (place, a, b) in enumerate(LINES, 1):
            ij = [min(max(int(v), 1), m) for p in (a, b) for v, m in (((p[0] - X0) // dx + 1, nx), ((Y1 - p[1]) // dx + 1, ny))]
            fp.write("  flxy(:,%d) = %d, %d, %d, %d   ! %s\n" % (n, *ij, place))
        fp.write("/\n")
    print("wrote %s/: %d x %d cells, %d in the domain, %d channel cells, %d source cells below the dam"
          % (name, nx, ny, mask.sum(), river.sum(), len(dam)))


def write_param(case, stage):
    dx, terrain, rough, q, front, loss = CASES[case]
    dt, t0, t1, restore, keep, dt_file, dt_record = STAGES[stage]
    if stage == "after" and case not in LONG:
        t1 = SHORT
    k = dx // 100
    inp = "input_%dm%s" % (dx, "" if terrain == "crest" else "_mean")
    sub = {"dt": "%g" % (dt * k), "t0_c": "'%d hour'" % t0, "tt_c": "'%d hour'" % t1, "dt_file_c": "'%s'" % dt_file, "dt_recrd_c": "'%s'" % dt_record,
           "fn_record": "'%s/record.txt'" % inp, "dir_data": "'%s'" % inp, "dir_result": "'result_%s_%s'" % (case, stage), "dir_save": "'save_%s'" % case,
           "f_state_restore": str(restore), "f_state_save": str(keep), "nx": "%d" % (LX / dx), "ny": "%d" % (LY / dx), "dx": str(dx), "dy": str(dx),
           "fn_rn": "'rn%s.txt'" % ("" if rough == 1.0 else "_%03d" % round(100 * rough)), "fn_src_val(1)": "'q_%s.txt'" % ("teton" if stage == "warm" else q),
           "f_front_velocity": str(front), "fn_gwflow": "'-'" if loss else "''"}
    if loss:
        sub.update({"fn_gw_ksv": "'ksv_%d.txt'" % loss[0], "sd0": "%g" % (loss[1] / 0.2)})     # 0.2 は比湧水量 sy0 の既定
    out = []
    for line in open(os.path.join(HERE, "param.txt"), encoding="utf-8"):
        m = re.match(r"^(\s*)([\w()]+)(\s*=\s*)([^!\n]*?)(\s*)(!.*)?$", line.rstrip("\n"))
        if m and sub.get(m.group(2), m.group(4)) != m.group(4):           # 値の変わる行: 値だけを差し替え、注釈は落とす
            line = m.group(1) + m.group(2) + m.group(3) + sub[m.group(2)] + "\n"
        out.append(line)
    end = [i for i, l in enumerate(out) if l.startswith("!====")][1]
    out[1:end] = ["! examples/teton_dam — ケース %s の %s の段(param.txt から make_init.py が書いた。値の意味は param.txt の注釈)\n" % (case, stage)]
    with open("param_%s_%s.txt" % (case, stage), "w", encoding="utf-8") as fp:
        fp.writelines(out)


def main():
    if sys.argv[1:] == ["list"]:
        print(" ".join(CASES))
        return
    for f in os.listdir("."):
        if re.match(r"input_\d+m", f):
            shutil.rmtree(f)
    for dx, terrain in sorted({c[:2] for c in CASES.values()}):
        write_input(dx, terrain)
    for k in ("hec", "step", "peak"):
        q = outflow(k)
        v = sum((b[0] - a[0]) * 60 * (a[1] + b[1] - 2 * Q_TETON) / 2 for a, b in zip(q[:-1], q[1:]))
        print("outflow %-4s: peak %6.0f m3/s, volume of reservoir water %.0f million m3" % (k, max(b for _, b in q), v / 1e6))
    for case in CASES:
        for stage in STAGES:
            write_param(case, stage)
    print("wrote param_<case>_<stage>.txt of %d cases" % len(CASES))


if __name__ == "__main__":
    main()
