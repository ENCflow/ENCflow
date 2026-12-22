#!/usr/bin/env python3
# prmap(降雨分布 prtype = 2・3 の時間の単位と、流出率・出力 Pr・降雨の更新間隔と再開)の検定
# (developer.md §88)
#   使い方: Check_prmap.py [tag ...]   (省略時は全構成と restart・restart_p1)
#   読むもの: result_<tag>/Log.txt・Pr*.txt と Screen_<tag>.log(Run.sh・Run_MPI.sh が作る)
#
#   4 × 8 セルの平坦な閉領域に一様な雨を与えるので、Log の S(領域平均の水深)は
#   降った雨の積算に等しい。ステップ it(時刻 (it−1)·dt → it·dt)の降水強度は
#     prtype = 1: 系列の値 (mm/h)。系列は dt_prupdate ごとの更新の時刻で評価し、次の更新まで保つ
#                 (ステップ it は最後の更新のステップ it − mod(it, n) の時刻の値。n = dt_prupdate / dt)
#     prtype = 2: 分布の値 × 倍率 / dt_mapunit(倍率は 1 で一定)
#     prtype = 3: フレーム k = it // n + 1 の値 / dt_mapunit(n = dt_maplist / dt
#                 ステップ。切替はステップの終わりの時刻で判定するので、最初の
#                 フレームだけ 1 ステップ短い。リストの後は 0)
#   に流出率 runoff_rate を掛けたもので、これを積算した S と Log の S を比べる
#   (相対 1e-9。Log の表示 14 桁の丸めは最小の S(p2_rr の 600 s)でも 4.0e-11、単位の取り違えは
#   24 倍・60 倍の差になる)。同じ指定の別表現(数値の分・単位付きの文字列・単位を
#   省いた文字列・*_c の優先)の Log がビット一致すること、prtype = 3 では dt_prupdate
#   が効かないこと、画面に採用値が表示されることも確かめる。流出率を与えた構成
#   (*_rr)では、出力 Pr(番号 k の時刻 k·dt_file)が同じ降水強度を mm/h で表した
#   値であることも確かめる(§88.5。prtype = 3 もファイルの値ではなく mm/h)。
#   restart は、prtype = 3 をフレームの途中で保存して再開した結果(p3_restart)の
#   再開後の Log が連続計算(p3_prupdate)とビット一致すること。p1_upd は時間で変わる系列(0 から 100 分で
#   10 mm/h へ直線に増える)を dt_prupdate = 7 分で更新する構成で、S が階段の降水強度の積算に等しいこと。
#   restart_p1 は、p1_upd を更新の間(45 分。更新は 42 分と 49 分)で保存して再開した結果(p1_restart)の再開後の
#   Log が連続計算(p1_upd)とビット一致すること(再開の直後も最後の更新の時刻の値を使う。developer.md §200.2)。
#   構成は param_*.txt と対で保守する。
#   p3_mask は海(1 列目)と領域外(3・4 行目の 4 列目)を含む構成で、出力 Pr が領域内の陸のセル(X0000 = 1)だけで
#   降水強度、海(2)と領域外(0)では 0 であること(フレームの海と領域外の値は -9999 と NaN。prtype = 1・2 と同じ規則。
#   developer.md §200.2)。陸の雨は海へ流れ出るので S は比べない。3 枚目のフレームが 0 でないので、リストの後
#   (ステップ 540)を 0 にする規則も確かめる。
#   入力の検査(developer.md §200.2): p2_nan・p3_nan は陸の 4 セルが NaN の分布・フレームで、NaN のセルの雨を 0 にして
#   (S は領域平均なので 28/32 倍)画面に数を表示すること。p3_bil・p3_gtif はフレームを bil・GeoTIFF で与え、Log が
#   p3_def(text)とバイト一致すること。p3_many は f1.txt を 1100 行並べたリスト(末尾に空行 2 行)で、Run.sh は開ける
#   ファイルの数を 64 に絞って回す(フレームを読むときだけ開くので通る)。p2_neg・p3_neg(陸のセルの負の値)・p3_nofile
#   (リストのファイルがない)・p3_blank(リストの途中の空行)は止まること(STOPS。p3_neg は 2 枚目を読むときに止まる)。
#   long_h・long_y・long_rec(雨なし)は、Log.txt の各行の先頭 12 文字と FILENUMBER.csv の 2 列目の時刻の文字列が、
#   1000 時間未満は 'hhh:mm:ss.ss'、1000 時間から 'hhhhhh:mm:ss'、100 万時間から 'hhhhhhhhh:mm'、10 億時間から
#   時だけ('hhhhhhhhhhhh')で、どれも幅 12 文字であること(developer.md §160)。時刻は t0 + Log の行の順 × dt_disp と
#   t0 + FILENUMBER.csv のステップ it × dt から求める。FILENUMBER.csv の t(s) の列は、その時刻を f15.3 で書いた
#   文字列で、幅 15 に収まらない時刻(long_y の 1e11 s から)では小数 3 桁の最小幅であること(developer.md §160.5)。
#   long_rec(t0 = 200 万時間)は、プローブ・測線・ダム・カルバート(流量の台帳)の CSV の t(hour)・t(min) の列
#   (t0 + 行の順 × dt_recrd)と summary.csv の最大の時刻の列も、プローブは f14.5、ほかの CSV は f13.4、summary.csv は
#   t(hour) が f11.5・t(min) が f14.5 で書いた文字列で、幅に収まらない時刻では同じ小数の桁数の最小幅であること
#   (* が並ばず全桁が残る)。
#   summary.csv の時刻は、プローブの q・測線の Q が最大の記録の行(表示の桁で同じ値の行のどれか)の時刻。
#   long_rec は dt = 1 s で tt / dt = 7.2e9 が既定の整数の上限 2^31 - 1 を超える。出力の窓の終わりの既定 tt の
#   ステップ数への換算は上限で頭打ちになるので(developer.md §160.6)、定時の分布出力(FILENUMBER.csv の番号 1)と
#   記録の全行が計算の終わりまで出ること(以前は換算があふれて窓が 1 ステップ目で閉じ、どちらも出なかった)。
#   long_steps は総ステップ数 (tt - t0) / dt = 2.2e9 が上限を超えるので、開始時に止まること(画面の記録の
#   メッセージ。終了コードが 0 でないことは Run.sh・Run_MPI.sh が確かめる。以前は 1 ステップも回さずに正常終了した)。
import os
import sys

DT, TT = 10.0, 5400.0
P1 = 4.0                        # param_p1_rr.txt の prval (mm/h)
# 時間で変わる系列の構成: tag: (系列 [(時刻 (min), 値 (mm/h))], 更新の間隔 dt_prupdate のステップ数)
SERIES = {"p1_upd": ([(0.0, 0.0), (100.0, 10.0)], 42)}
MAP2 = 24.0                     # prmap.txt の値 (mm)
FRAMES = [6.0, 12.0, 0.0]       # f1〜f3.txt の値 (mm)
# 構成ごとのフレームの値 (mm)。p3_mask は m1〜m3.txt の陸のセルの値、p3_nan は領域平均(1 枚目 n1.txt の陸の 4 セルは
# NaN で雨は 0 なので 28/32 倍)、p3_many は f1.txt の 1100 枚
FRAMES_TAG = {"p3_mask": [6.0, 12.0, 3.0], "p3_nan": [6.0 * 28 / 32, 12.0, 0.0], "p3_many": [6.0] * 1100}
# prtype = 2 の分布の領域平均の値 (mm)。p2_nan は prmap_nan.txt の陸の 4 セルが NaN(雨は 0)
MAP2_TAG = {"p2_nan": MAP2 * 28 / 32}
# 海と領域外を含む構成: tag: X0000 の陸(1)・海(2)・領域外(0)のセルの数
MASKED = {"p3_mask": (22, 8, 2)}
RTOL = 1e-9
T_SAVE = 2700.0                 # param_p3_save.txt・param_p1_save.txt の tt (s)
# 保存・再開の組: tag: (再開の構成, 連続計算の構成, 保存の時刻の説明)
RESTARTS = {"restart": ("p3_restart", "p3_prupdate", "in the middle of the second frame"),
            "restart_p1": ("p1_restart", "p1_upd", "between the rain updates at 2520 s and 2940 s")}
# 流出率を与えた構成(S と出力 Pr の両方に掛かる)。Pr は dt_file ごとに全 NCELL セルを
# f12.4 で書くので、許容は表示の丸め
RR = {"p1_rr": 0.75, "p2_rr": 0.75, "p3_rr": 0.75}
DT_FILE = 900.0                 # param_p*_rr.txt の dt_file (s)
NCELL = 4 * 8
PR_ATOL = 1e-4
RR_LINE = "precip: runoff_rate = .75000 (applied to the rainfall and Pr)"

# 時刻の欄の構成: tag: (t0, dt, dt_disp, tt) (s) と、Log.txt に現れる時刻の書式(KINDS の番号)
LONG = {"long_h": ((0.0, 3600.0, 180000.0, 3960000.0), [3, 4]),
        "long_y": ((0.0, 3.6e9, 3.6e9, 4.32e12), [1, 2, 4]),
        "long_rec": ((7.2e9, 1.0, 60.0, 7.2000006e9), [2])}
KINDS = {1: "hours", 2: "h:mm", 3: "h:mm:ss", 4: "h:mm:ss.ss"}
# 記録の時刻の列を確かめる構成: tag: dt_recrd (s)。記録: (ファイル, 種類, 幅, 小数の桁数, summary.csv の
# 最大を比べる流量の列。None は summary.csv に載らない記録)
REC = {"long_rec": 10.0}
REC_FILES = (("probes/probe0001.csv", "probe", 14, 5, 7), ("fluxes/flux0001.csv", "flux", 13, 4, 2),
             ("dams/dam0001.csv", "dam", 13, 4, None), ("structures/culvert0001.csv", "culvert", 13, 4, None))
# 出力の窓のステップ換算を確かめる構成(tt / dt が既定の整数の上限を超える。§160.6): tag: dt_file (s)
WINDOW = {"long_rec": 600.0}
# 止まる構成: tag: 画面の記録(Screen_<tag>.log)に出る停止のメッセージ(§160.6・§200.2)。p3_neg だけは 2 枚目の
# フレームを読むとき(30 分)に止まり、ほかは開始時に止まる
STOPS = {"long_steps": "ERROR: list_sysparam: the number of steps (tt - t0) / dt exceeds the largest step number",
         "p2_neg": "ERROR: precip: data_prmap/prmap_neg.txt has negative values on 1 land cell(s)",
         "p3_neg": "ERROR: precip: data_prmap/neg2.txt has negative values on 1 land cell(s)",
         "p3_nofile": "ERROR: list_precip: precipitation map not found: data_prmap/f2_missing.txt "
                      "(line 2 of fn_maplist)",
         "p3_blank": "ERROR: list_precip: line 2 of fn_maplist (data_prmap/maplist_blank.txt) is empty"}


def csv_rows(path):
    """# で始まる行を除いた CSV の行(各列の文字列。前後の空白はそのまま)"""
    with open(path) as f:
        return [ln.rstrip("\n").split(",") for ln in f if not ln.startswith("#")]


def ctime(t):
    """m_state.f90 の t2ctime と同じ規則の時刻の文字列(幅 12 文字)"""
    th = t / 3600.0
    if th < 1000.0:
        h = int(t / 60.0 / 60.0)
        m = int(t / 60.0) - h * 60
        sec = int(t) - h * 3600 - m * 60
        ss = int((t - int(t)) * 100 + 0.5)
        return f"{h:3d}:{m:02d}:{sec:02d}.{ss:02d}"
    hl = int(th)
    rem = max(t - hl * 3600.0, 0.0)
    ml = min(int(rem / 60.0), 59)
    sl = min(int(rem - ml * 60.0), 59)
    if hl < 10 ** 6:
        return f"{hl:6d}:{ml:02d}:{sl:02d}"
    if hl < 10 ** 9:
        return f"{hl:9d}:{ml:02d}"
    return f"{hl:12d}"


# tag: (prtype, dt_mapunit (min), dt_maplist (min), 画面の採用値, ビット一致すべき構成)
CASES = {
    "p2_def": (2, 1440.0, None, ["precip: dt_mapunit = 1440.00000 min (default)"], None),
    "p2_min": (2, 60.0, None, ["precip: dt_mapunit = 60.00000 min"], None),
    "p2_c1h": (2, 60.0, None, ["precip: dt_mapunit = 60.00000 min"], "p2_min"),
    "p2_c60": (2, 60.0, None, ["precip: dt_mapunit = 60.00000 min"], "p2_min"),
    "p2_prio": (2, 1440.0, None, ["precip: dt_mapunit = 1440.00000 min"], "p2_def"),
    "p3_def": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                               "precip: dt_mapunit = 30.00000 min (default)"], None),
    "p3_c30": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                               "precip: dt_mapunit = 30.00000 min (default)"], "p3_def"),
    "p3_unit": (3, 60.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                                "precip: dt_mapunit = 60.00000 min"], None),
    "p3_prupdate": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                                    "precip: dt_mapunit = 30.00000 min (default)"], "p3_def"),
    "p1_rr": (1, None, None, [RR_LINE], None),
    "p1_upd": (1, None, None, [], None),
    "p2_rr": (2, 1440.0, None, ["precip: dt_mapunit = 1440.00000 min (default)", RR_LINE], None),
    "p3_rr": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                              "precip: dt_mapunit = 30.00000 min (default)", RR_LINE], None),
    "p3_mask": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                                "precip: dt_mapunit = 30.00000 min (default)",
                                "precip: the precipitation map list (3 frames) has ended; rainfall is 0 from here"],
                None),
    # 入力の検査(§200.2)
    "p2_nan": (2, 1440.0, None, ["precip: dt_mapunit = 1440.00000 min (default)",
                                 "precip: data_prmap/prmap_nan.txt: NaN on 4 land cell(s), treated as 0"], None),
    "p3_nan": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                               "precip: data_prmap/n1.txt: NaN on 4 land cell(s), treated as 0"], None),
    "p3_bil": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                               "precip: dt_mapunit = 30.00000 min (default)"], "p3_def"),
    "p3_gtif": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                                "precip: dt_mapunit = 30.00000 min (default)"], "p3_def"),
    "p3_many": (3, 30.0, 30.0, ["precip: 1100 precipitation map files listed, all found",
                                "precip: dt_maplist = 30.00000 min (180 steps)"], None),
}


def hms(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def read_log(path):
    rows = []
    with open(path) as f:
        for line in f:
            if line.startswith("time"):
                continue
            c = line.split()
            rows.append((hms(c[0]), float(c[2])))
    return rows


def log_lines(path):
    # 時刻 (s) → Log の行
    with open(path) as f:
        return {hms(line.split()[0]): line for line in f if not line.startswith("time")}


def series(pts, t_min):
    # 系列の線形補間(最後の時刻の後は最後の値)
    for (t1, v1), (t2, v2) in zip(pts, pts[1:]):
        if t_min <= t2:
            return v1 + (v2 - v1) * (t_min - t1) / (t2 - t1)
    return pts[-1][1]


def rate(tag, it):
    # ステップ it の降水強度 (m/s)。流出率を含む
    prtype, unit_min, list_min = CASES[tag][:3]
    rr = RR.get(tag, 1.0)
    if prtype == 1:
        if tag in SERIES:
            pts, n = SERIES[tag]
            return series(pts, (it - it % n) * DT / 60.0) / 1000.0 / 3600.0 * rr   # 最後の更新の時刻の値
        return P1 / 1000.0 / 3600.0 * rr
    if prtype == 2:
        val = MAP2_TAG.get(tag, MAP2)
    else:
        k = it // int(round(list_min * 60 / DT))
        frames = FRAMES_TAG.get(tag, FRAMES)
        val = frames[k] if k < len(frames) else 0.0
    return val / 1000.0 / (unit_min * 60.0) * rr


def expected(tag, t):
    return sum(rate(tag, it) * DT for it in range(1, int(round(t / DT)) + 1))


def check_records(tag, t0, tt, dtr, check):
    """プローブ・測線・ダム・構造物の台帳の CSV と summary.csv の時刻の列の文字列(developer.md §160.5)"""
    nrow = int(round((tt - t0) / dtr)) + 1
    tmax = {}
    for fcsv, kind, w, d, qcol in REC_FILES:
        fn = f"result_{tag}/{fcsv}"
        if not os.path.exists(fn):
            check(False, f"{fn} not found")
            continue
        rows = csv_rows(fn)
        bad = []
        for k, c in enumerate(rows):
            t = t0 + k * dtr
            want = (f"{t / 3600:{w}.{d}f}", f"{t / 60:{w}.{d}f}")
            if (c[0], c[1]) != want:
                bad.append(f"row {k}: '{c[0]},{c[1]}' (expected '{want[0]},{want[1]}')")
        with open(fn) as f:
            star = "*" in f.read()
        wide = sum(len(c[1]) > w for c in rows)
        check(len(rows) == nrow and not bad and not star,
              f"{fn}: t(hour), t(min) of all {len(rows)} rows (expected {nrow}) are f{w}.{d} of t = t0 + row × "
              f"dt_recrd, or the minimal width with {d} decimals when they do not fit (t(min): {wide} rows; "
              f"last '{rows[-1][1].strip() if rows else '-'}'), and no * in the file"
              + ("" if not bad else ": " + "; ".join(bad[:3])))
        # 流量が最大の行(表示の桁で同じ値の行のどれか)の時刻が summary.csv の時刻の候補
        q = [float(c[qcol]) for c in rows] if qcol is not None else []
        if q:
            tmax[kind] = (max(q), d, [t0 + k * dtr for k, v in enumerate(q) if v == max(q)])
    fn = f"result_{tag}/summary.csv"
    if not os.path.exists(fn):
        check(False, f"{fn} not found")
        return
    with open(fn) as f:
        star = "*" in f.read()
    rows = [c for c in csv_rows(fn) if c[0] in tmax]
    check(len(rows) == len(tmax), f"{fn}: one row for each of {', '.join(tmax)} ({len(rows)} rows)")
    for c in rows:
        qm, d, ts = tmax[c[0]]
        # summary.csv の t(hour) は tp / 60(tp = t / 60。m_record_summary)
        wants = [(f"{t / 60 / 60:11.5f}", f"{t / 60:14.5f}") for t in ts]
        check((c[2], c[3]) in wants and abs(float(c[4]) - qm) <= 0.5 * 10.0 ** -d + 0.5e-5 and not star,
              f"{fn}: t(hour), t(min) of the {c[0]} row '{c[2]},{c[3]}' are f11.5, f14.5 (or the minimal width with "
              f"5 decimals) of the time of the maximum in {c[0]}0001.csv ('{wants[0][0]},{wants[0][1]}'"
              f"{'' if len(wants) == 1 else f' and {len(wants) - 1} more'}; Qmax {c[4].strip()}), and no * in the file")


def main(tags):
    nfail = 0

    def check(ok, msg):
        nonlocal nfail
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            nfail += 1

    for tag in tags:
        if tag in LONG:
            (t0, dt, dtd, tt), kinds_want = LONG[tag]
            print(f"== prmap {tag} (time strings and time columns)")
            log, fno = f"result_{tag}/Log.txt", f"result_{tag}/FILENUMBER.csv"
            if not (os.path.exists(log) and os.path.exists(fno)):
                check(False, f"{log} or {fno} not found")
                continue
            with open(log) as f:
                lines = [ln.rstrip("\n") for ln in f if len(ln.split()) > 1 and ln.split()[1].endswith("%")]
            bad = [f"row {i}: '{ln[:12]}' (expected '{ctime(t0 + i * dtd)}')" for i, ln in enumerate(lines)
                   if ln[:12] != ctime(t0 + i * dtd) or ln[12:13] != " "]
            check(bool(lines) and not bad and abs((len(lines) - 1) * dtd - (tt - t0)) < 1e-6 * (tt - t0),
                  f"Log.txt: the first 12 characters of all {len(lines)} rows are the time string of "
                  f"t = t0 + row × dt_disp (last '{lines[-1][:12].strip() if lines else '-'}')"
                  + ("" if not bad else ": " + "; ".join(bad[:3])))
            # 書式の種類(KINDS): 時だけ = 1、h:mm = 2、h:mm:ss = 3、h:mm:ss.ss = 4
            kinds = sorted({len(ln[:12].strip().split(":")) + (1 if "." in ln[:12] else 0) for ln in lines})
            check(not any("*" in ln[:12] for ln in lines) and kinds == kinds_want,
                  f"no overflow (*) and the expected formats appear ({' / '.join(KINDS[k] for k in kinds_want)})")
            rows = csv_rows(fno)
            bad, bad_s = [], []
            for c in rows:
                t = t0 + int(c[3]) * dt
                if c[1] != ctime(t):
                    bad.append(f"No. {c[0].strip()}: '{c[1]}' (expected '{ctime(t)}')")
                if c[2] != f"{t:15.3f}":
                    bad_s.append(f"No. {c[0].strip()}: '{c[2]}' (expected '{t:15.3f}')")
            check(len(rows) > 2 and not bad, f"FILENUMBER.csv: the time string of all {len(rows)} rows matches "
                  f"t = t0 + it × dt" + ("" if not bad else ": " + "; ".join(bad[:3])))
            # t(s) は f15.3。幅 15 に収まらない時刻は小数 3 桁の最小幅(§160.5)
            wide = sum(len(c[2]) > 15 for c in rows)
            check(len(rows) > 2 and not bad_s,
                  f"FILENUMBER.csv: t(s) of all {len(rows)} rows is f15.3 of t, or the minimal width with 3 decimals "
                  f"when it does not fit ({wide} rows; last '{rows[-1][2].strip() if rows else '-'}')"
                  + ("" if not bad_s else ": " + "; ".join(bad_s[:3])))
            if tag in REC:
                check_records(tag, t0, tt, REC[tag], check)
            if tag in WINDOW:
                # 窓の終わりの既定 tt の換算が上限で頭打ちになり、定時の分布出力が計算の終わりまで出る(§160.6)
                nos = [int(c[0]) for c in rows if int(c[0]) < 9000]
                want = list(range(int(round((tt - t0) / WINDOW[tag])) + 1))
                check(tt / dt > 2 ** 31 - 1 and nos == want,
                      f"FILENUMBER.csv: with tt / dt = {tt / dt:.3g} > 2^31 - 1, the raster outputs before the "
                      f"summary are No. {', '.join(map(str, nos))} (expected {', '.join(map(str, want))}; "
                      f"the end of the output window is capped at the largest step number)")
            continue
        if tag in STOPS:
            when = "when it reads the second frame" if tag == "p3_neg" else "at start-up"
            print(f"== prmap {tag} (stops {when})")
            fn = f"Screen_{tag}.log"
            text = open(fn).read() if os.path.exists(fn) else ""
            check(STOPS[tag] in text, f"{fn}: the run stops {when} with '{STOPS[tag]}'")
            continue
        if tag in RESTARTS:
            rst, cont, when = RESTARTS[tag]
            print(f"== prmap {tag}: result_{rst} vs result_{cont}")
            if not all(os.path.exists(f"result_{t}/Log.txt") for t in (rst, cont)):
                check(False, f"result_{rst}/Log.txt or result_{cont}/Log.txt not found")
                continue
            a = log_lines(f"result_{rst}/Log.txt")
            b = log_lines(f"result_{cont}/Log.txt")
            rows = [t for t in sorted(a) if t > T_SAVE]
            check(len(rows) >= 5 and all(t in b and a[t] == b[t] for t in rows),
                  f"Log.txt rows after the restart at {T_SAVE:g} s ({when}) identical to the "
                  f"continuous run ({len(rows)} rows)")
            continue
        if tag in MASKED:
            # 雨は領域内の陸のセルだけ(海と領域外は 0)。S は海への流出があるので比べない
            print(f"== prmap {tag} (rain only on the land cells)")
            log, xfn = f"result_{tag}/Log.txt", f"result_{tag}/X0000.txt"
            if not (os.path.exists(log) and os.path.exists(xfn)):
                check(False, f"{log} or {xfn} not found")
                continue
            rows = read_log(log)
            check(abs(rows[-1][0] - TT) < 1e-6, f"Log reaches t = {TT:g} s ({len(rows)} rows)")
            with open(xfn) as f:
                x = [int(round(float(v))) for line in f for v in line.split()]
            cnt = (x.count(1), x.count(2), x.count(0))
            check(cnt == MASKED[tag], f"X0000: {cnt[0]} land, {cnt[1]} sea and {cnt[2]} outside cells "
                  f"(expected {MASKED[tag][0]}, {MASKED[tag][1]} and {MASKED[tag][2]})")
            nk = int(round(TT / DT_FILE))
            bad, shown = [], []
            for k in range(nk + 1):
                fn = f"result_{tag}/Pr{k:04d}.txt"
                if not os.path.exists(fn):
                    bad.append(f"{fn} not found")
                    continue
                with open(fn) as f:
                    vals = [float(v) for line in f for v in line.split()]
                want = rate(tag, int(round(k * DT_FILE / DT))) * 1000.0 * 3600.0
                shown.append(f"{want:g}")
                land = [v for v, c in zip(vals, x) if c == 1]
                other = [v for v, c in zip(vals, x) if c != 1]
                # NaN も外れにする(比較が偽になる向きで書く)
                if len(vals) != len(x) or any(not abs(v - want) <= PR_ATOL for v in land) \
                        or any(not abs(v) <= PR_ATOL for v in other):
                    bad.append(f"{fn}: land {sorted(set(land))}, sea and outside {sorted(set(other))} "
                               f"(expected {want:g} and 0)")
            check(not bad, f"Pr0000-Pr{nk:04d} = rainfall intensity in mm/h on the {cnt[0]} land cells "
                  f"({', '.join(shown)}) and 0 on the sea and outside cells" + ("" if not bad else ": " + "; ".join(bad)))
            with open(f"Screen_{tag}.log") as f:
                screen = f.read()
            for line in CASES[tag][3]:
                check(line in screen, f"screen shows '{line}'")
            continue
        case = CASES[tag]
        print(f"== prmap {tag}")
        log = f"result_{tag}/Log.txt"
        if not os.path.exists(log):
            check(False, f"{log} not found")
            continue
        rows = read_log(log)
        check(abs(rows[-1][0] - TT) < 1e-6, f"Log reaches t = {TT:g} s ({len(rows)} rows)")
        err = max(abs(s - expected(tag, t)) / max(expected(tag, t), 1e-30)
                  for t, s in rows if t > 0)
        what = "rainfall" if case[0] == 1 else "accumulated map value / dt_mapunit"
        if tag in RR:
            what += f" × runoff_rate {RR[tag]:g}"
        check(err < RTOL, f"S = {what} (max rel err {err:.1e}; "
              f"S(end) = {rows[-1][1] * 1000:.4f} mm)")
        if tag in RR:
            # 出力 Pr (mm/h) = その時刻の降水強度(流出率を含む)。番号 k の時刻は
            # k·dt_file(k = 0 は開始時の makepre = ステップ 0 の規則)
            nk = int(round(TT / DT_FILE))
            bad, shown = [], []
            for k in range(nk + 1):
                fn = f"result_{tag}/Pr{k:04d}.txt"
                if not os.path.exists(fn):
                    bad.append(f"{fn} not found")
                    continue
                with open(fn) as f:
                    vals = [float(v) for line in f for v in line.split()]
                want = rate(tag, int(round(k * DT_FILE / DT))) * 1000.0 * 3600.0
                shown.append(f"{want:g}")
                if len(vals) != NCELL or any(abs(v - want) > PR_ATOL for v in vals):
                    bad.append(f"{fn}: {sorted(set(vals))} (expected {want:g})")
            check(not bad, f"Pr0000-Pr{nk:04d} = rainfall intensity × runoff_rate in mm/h "
                  f"({', '.join(shown)})" + ("" if not bad else ": " + "; ".join(bad)))
        with open(f"Screen_{tag}.log") as f:
            screen = f.read()
        for line in case[3]:
            check(line in screen, f"screen shows '{line}'")
        if case[4]:
            with open(log, "rb") as f1, open(f"result_{case[4]}/Log.txt", "rb") as f2:
                check(f1.read() == f2.read(), f"Log.txt identical to {case[4]}")

    if nfail:
        print(f"=== prmap check FAIL ({nfail}) ===")
        return 1
    print("=== prmap check PASS ===")
    return 0


if __name__ == "__main__":
    known = list(CASES) + list(RESTARTS) + list(LONG) + list(STOPS)
    args = sys.argv[1:] or known
    bad = [a for a in args if a not in known]
    if bad:
        sys.exit(f"usage: Check_prmap.py [tag ...]  (unknown: {' '.join(bad)}; known: {' '.join(known)})")
    sys.exit(main(args))
