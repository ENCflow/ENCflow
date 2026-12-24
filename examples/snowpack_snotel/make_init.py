#!/usr/bin/env python3
"""snowpack_snotel: SNOTEL の日値から、積雪の計算の入力と設定を作る

  python3 make_init.py                 CASES と SENS のすべてのケースの設定(param_<ケース>.txt)と、入力(input/・input_adj/)を書く
  python3 make_init.py <ケース> ...    指定したケースだけ書く(例: tm2)

ケース名は base か、次の印を _ でつないだもの。
  tm<n>    融雪の閾値 snow_t_melt を n ℃ にする(tm1・tm2・tm3・tm4。既定は 0)
  ddf<nn>  度日係数 snow_ddf を nn/10 mm/℃/日 にする(ddf15・ddf20・ddf25・ddf30・ddf50。既定は 4)
  mix13    雨と雪が混ざる気温の範囲を 1〜3 ℃ にする(既定は 0〜2 ℃)
  mixm11   雨と雪が混ざる気温の範囲を −1〜1 ℃ にする
  adj      積雪の増えより降水量が少ない日は、降水量を積雪の増えにそろえる(雨量計が雪を取りこぼす影響を見る。入力は input_adj/)
  param.txt は base の注釈付きの雛形で、ほかのケースの param_<ケース>.txt は、係数・入力・結果の場所の行を差し替えて書く。

セルの並び: 東西の列 i = 観測所(data_snotel/stations.csv の順)、南北の行 j = 水年(1 行目が 2009 水年)。

入力の作り方(README の「入力の作り方」):
  降水量   日値(インチ)を mm に直す
  気温     日平均気温(°F)を ℃ に直す。欠測(33 地点・10 年で 70 日)は、前後の日の値から直線で補う
  初期値   10 月 1 日 0 時の観測の積雪水量
  平年の行の 366 日目は、降水 0・気温 0 ℃ とする(結果は使わない)
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_snotel")
INCH = 25.4
YEARS = list(range(2009, 2019))          # 水年
NDAY = 366
BASE = "base"
CASES = ["base", "tm2"]
SENS = ["tm1", "tm3", "tm4", "ddf15", "ddf20", "ddf25", "ddf30", "ddf50", "mix13", "tm2_mix13", "tm2_mixm11", "adj", "tm2_adj"]
TITLE = {"base": "既定のまま"}


def read_table(name):
    """data_snotel/ の CSV(# の行を飛ばす)の行の並び"""
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return [ln.rstrip("\n").split(",") for ln in f if not ln.startswith("#")]


def stations():
    """観測所の並び(辞書: state、class、station、name、elevation_ft、lat、lon)"""
    rows = read_table("stations.csv")
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def daily(name):
    """日値を (366 日, 水年, 観測所) の配列で返す。欠測と、平年の 366 日目は NaN"""
    rows = read_table(name)
    if rows[0][1:] != [s["station"] for s in stations()]:
        sys.exit(f"make_init.py: the columns of data_snotel/{name} differ from stations.csv")
    out = np.full((NDAY, len(YEARS), len(rows[0]) - 1), np.nan)
    count = [0] * len(YEARS)
    for r in rows[1:]:
        j = int(r[0][:4]) + (int(r[0][5:7]) >= 10) - YEARS[0]
        out[count[j], j] = [float(v) if v else np.nan for v in r[1:]]
        count[j] += 1
    return out


def by_day(a):
    """(366 日, 水年, 観測所) を、平年の 366 日目を除いて日付の順に並べる"""
    n = [366 if y % 4 == 0 else 365 for y in YEARS]
    return np.concatenate([a[:n[j], j] for j in range(len(YEARS))]), n


def observed():
    """観測の積雪水量 (mm)、降水量 (mm)、欠測を補った気温 (℃)、補った日数"""
    swe, prec = INCH * daily("swe.csv"), INCH * daily("precip.csv")
    temp, n = by_day((daily("temp.csv") - 32.0) / 1.8)
    gap = np.isnan(temp)
    for k in range(temp.shape[1]):
        g = gap[:, k]
        temp[g, k] = np.interp(np.flatnonzero(g), np.flatnonzero(~g), temp[~g, k])
    out = np.full(swe.shape, np.nan)
    for j, i1 in enumerate(np.cumsum(n)):
        out[:n[j], j] = temp[i1 - n[j]:i1]
    return swe, prec, out, int(gap.sum())


def adjusted(swe, prec):
    """積雪の増えより少ない日の降水量を、積雪の増えにそろえる(水年の終わりをまたぐ日は、そのまま)"""
    rise = np.zeros_like(prec)
    rise[:-1] = np.nan_to_num(np.diff(swe, axis=0))
    return np.maximum(prec, rise)


def write_map(path, a, fmt):
    with open(path, "w") as f:
        for row in a:
            f.write(" ".join(fmt % v for v in row) + "\n")


def write_input(folder, swe, prec, temp):
    """folder/ に、降水量と気温の分布の列・排水口のセル・初期の積雪を書く"""
    d = os.path.join(HERE, folder)
    os.makedirs(os.path.join(d, "maps"), exist_ok=True)
    prec, temp = np.nan_to_num(prec), np.nan_to_num(temp)
    for name, a, fmt in (("precip", prec, "%.2f"), ("temp", temp, "%.3f")):
        for k in range(NDAY):
            write_map(os.path.join(d, "maps", f"{name}_{k + 1:03d}.txt"), a[k], fmt)
        with open(os.path.join(d, name + ".lst"), "w") as f:
            f.write("".join(f"maps/{name}_{k + 1:03d}.txt\n" for k in range(NDAY)))
    write_map(os.path.join(d, "swe0.txt"), swe[0], "%.2f")
    with open(os.path.join(d, "drain.txt"), "w") as f:
        f.write("".join(f"{i} {j}\n" for j in range(1, len(YEARS) + 1) for i in range(1, swe.shape[2] + 1)))


def settings(case):
    """ケース名から (差し替える行 {名前: 値}, 入力のフォルダ, 説明) を返す"""
    sub, folder, text = {}, "input", []
    for t in ([] if case == BASE else case.split("_")):
        if re.fullmatch(r"tm\d", t):
            sub["snow_t_melt"] = f"{int(t[2:]):.1f}"
            text.append(f"融雪の閾値 {t[2:]} ℃")
        elif re.fullmatch(r"ddf\d\d", t):
            sub["snow_ddf"] = f"{int(t[3:]) / 10:.1f}"
            text.append(f"度日係数 {int(t[3:]) / 10:.1f} mm/℃/日")
        elif t in ("mix13", "mixm11"):
            sub["snow_t_snow"], sub["snow_t_rain"] = ("1.0", "3.0") if t == "mix13" else ("-1.0", "1.0")
            text.append("雨と雪が混ざる気温 " + ("1〜3 ℃" if t == "mix13" else "−1〜1 ℃"))
        elif t == "adj":
            folder = "input_adj"
            text.append("降水量を積雪の増えに合わせて補う")
        else:
            sys.exit(f"make_init.py: unknown case {case}")
    return sub, folder, "、".join(text)


def write_param(case):
    """param.txt の行を差し替えて param_<ケース>.txt を書く"""
    sub, folder, text = settings(case)
    sub.update(dir_data=f"'{folder}'", dir_result=f"'result_{case}'")
    with open(os.path.join(HERE, "param.txt"), encoding="utf-8") as f:
        lines = f.read().split("\n")
    for key, val in sub.items():
        hit = [k for k, ln in enumerate(lines) if re.match(r"\s*%s\s*=" % key, ln)]
        if len(hit) != 1:
            sys.exit(f"make_init.py: {key} is not on exactly one line of param.txt")
        note = lines[hit[0]].partition("!")[2]
        note = " ! " + note.replace("(既定)", "").strip() if note else ""
        lines[hit[0]] = f"  {key} = {val}{note}"
    head = [f"! examples/snowpack_snotel: {text}(make_init.py が param.txt から作る)", "&list_sysparam"]
    with open(os.path.join(HERE, f"param_{case}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(head + lines[lines.index("&list_sysparam") + 1:]))


def main():
    todo = sys.argv[1:] or CASES + SENS
    if any(a.startswith("-") for a in todo):
        sys.exit("usage: python3 make_init.py [case ...]\nwrites the input and the settings of the cases: " + " ".join(CASES + SENS))
    folders = {settings(c)[1] for c in todo}
    swe, prec, temp, filled = observed()
    for d in sorted(folders):
        write_input(d, swe, adjusted(swe, prec) if d == "input_adj" else prec, temp)
        print(f"wrote {d}/ ({NDAY} days, {len(YEARS)} water years x {swe.shape[2]} stations)")
    for c in todo:
        if c != BASE:
            write_param(c)
    print(f"filled {filled} missing days of air temperature; wrote the settings of {len(todo)} cases")


if __name__ == "__main__":
    main()
