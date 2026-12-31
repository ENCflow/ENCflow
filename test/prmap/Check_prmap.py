#!/usr/bin/env python3
# prmap(降雨分布 prtype = 2・3 の時間の単位と、流出率・遮断の併用・出力 Pr・降雨の更新間隔と再開・分布の値の検査)の検定
# (developer.md §88)
#   使い方: Check_prmap.py [tag ...]   (省略時は全構成と restart・restart_ic・restart_p1・restart_p2)
#   読むもの: result_<tag>/Log.txt・Pr*.txt と Screen_<tag>.log(Run.sh・Run_MPI.sh が作る)
#
#   4 × 8 セルの平坦な閉領域に一様な雨を与えるので、Log の S(領域平均の水深)は
#   降った雨の積算に等しい。ステップ it(時刻 (it−1)·dt → it·dt)の降水強度は
#     prtype = 1: 系列の値 (mm/h)(p1_hold 以外は一定)
#     prtype = 2: 分布の値 × 倍率 / dt_mapunit(倍率は p2_hold 以外は 1 で一定)
#     prtype = 3: フレーム k = it // n + 1 の値 / dt_mapunit(n = dt_maplist / dt
#                 ステップ。切替はステップの終わりの時刻で判定するので、最初の
#                 フレームだけ 1 ステップ短い。リストの後は 0)
#   に流出率 runoff_rate を掛けたもので、これを積算した S と Log の S を比べる
#   (相対 1e-9。Log の表示 14 桁の丸めは最小の正の S(p1_hold・p2_hold の 1800 s)でも 6.0e-10、単位の取り違えは
#   24 倍・60 倍の差になる)。同じ指定の別表現(数値の分・単位付きの文字列・単位を
#   省いた文字列・*_c の優先)の Log がビット一致すること、prtype = 3 では dt_prupdate
#   が効かないこと、画面に採用値の行が行ごと一致で表示され、期待しない種類の採用値の行(既定でない値の
#   "(default)"、流出率・遮断を与えない構成の行)が出ないことも確かめる。流出率を与えた構成
#   (*_rr)では、出力 Pr(番号 k の時刻 k·dt_file)が同じ降水強度を mm/h で表した
#   値であることも確かめる(§88.5。prtype = 3 もファイルの値ではなく mm/h)。
#   p3_ic は流出率の代わりに降雨遮断の固定遮断率 ic_alpha = 0.25 を与え、地表に届く雨
#   (S と出力 Pr)が 1 − 0.25 = 0.75 倍で、Log が p3_rr とビット一致すること(prtype = 3 は
#   分布の作成を毎ステップ呼ぶが、作り直すのはフレームの境のステップだけで、遮断はその
#   直後に 1 回だけ掛かる。境でないステップにも掛かると雨は毎ステップ 0.75 倍ずつ減る)。
#   restart は、prtype = 3 をフレームの途中で保存して再開した結果(p3_restart)の
#   再開後の Log が連続計算(p3_prupdate)とビット一致すること。restart_ic は同じことを
#   遮断を併用した p3_ic_restart と p3_ic で確かめる(再開の直後に読み直すフレームにも
#   遮断が 1 回だけ掛かること)。
#   p1_hold・p2_hold は、時間で増える雨(prtype = 1 は系列の値、prtype = 2 は倍率が 0 分の 0 から 90 分の 9 へ
#   直線)を dt_prupdate = 30 分ごとに作り直して次の更新まで持つ構成で、ステップ it の雨は最後の更新のステップ
#   n·(it // n)(n = dt_prupdate / dt)の時刻の値(0・3・6 mm/h の階段。90 分の最後のステップは 9 mm/h)。
#   restart_p1・restart_p2 は、それを更新の境目でない 45 分で保存して再開した結果(p1_hold_restart・
#   p2_hold_restart)の再開後の Log が連続計算とビット一致すること(再開の初めの雨を最後の更新の 30 分の時刻で
#   作り直す。developer.md §7.8。再開の時刻で作ると 45〜60 分の雨が 3 mm/h でなく 4.5 mm/h になる)。
#   p1_end は p1_hold と同じ直線の系列を 60 分の 6 mm/h で終わらせた構成で、60 分の更新は系列の最後の時刻ちょうど。
#   最後の値 6 mm/h を作り、その後も続ける(60〜90 分の雨は 6 mm/h。developer.md §88.6。以前は最後の時刻ちょうどで
#   0 を返し、次の更新まで雨が 0 だった)。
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
#   ica_nan・ics_nan・temp_nan は、雨と一緒に読む固定遮断率・初期損失の最大貯留量・気温の分布の陸の 1 セルが NaN で、
#   止まること(NaN を見つけられないビルドでは最後まで回ってしまう。developer.md §169.8)。temp_nan は、気温を使う
#   積雪も併用し、地図を読む最初のステップで止まる。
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
#   stop_rec は long_rec の終わりの時刻だけを遠くへ延ばした計算で、run_stop.sh が Log.txt の 11 分の行の後に止める。
#   FILENUMBER.csv とプローブ・測線・ダム・カルバートの CSV の始めの部分が long_rec のものとバイト一致し、Log.txt の
#   最後の行の時刻より前の分布と記録が全部残ること(developer.md §277。以前は約 8 KB たまるまでディスクに出ず、
#   止めると一覧が空で、記録は最後の数十行が消えた)。
import math
import os
import sys

DT, TT = 10.0, 5400.0
P1 = 4.0                        # param_p1_rr.txt の prval (mm/h)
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
T_SAVE = 2700.0                 # param_*_save.txt(p3・p3_ic・p1_hold・p2_hold)の tt (s)
# 流出率を与えた構成(S と出力 Pr の両方に掛かる)。Pr は dt_file ごとに全 NCELL セルを
# f12.4 で書くので、許容は表示の丸め
RR = {"p1_rr": 0.75, "p2_rr": 0.75, "p3_rr": 0.75}
DT_FILE = 900.0                 # param_p*_rr.txt の dt_file (s)
NCELL = 4 * 8
PR_ATOL = 1e-4
RR_LINE = "precip: runoff_rate = .75000 (applied to the rainfall and Pr)"
# 降雨遮断の固定遮断率を与えた構成: tag: ic_alpha(地表に届く雨と出力 Pr に 1 − α が掛かる。
# 遮断は降雨分布を作り直した直後に 1 回だけ掛かる。developer.md §88.4)
IC = {"p3_ic": 0.25}
IC_LINE = "intercept: ic_alpha = 0.2500"
# 画面の採用値の行の種類(行の先頭)。構成ごとに、この種類の行が CASES の期待する行と行ごとに一致し、
# 期待しない種類の行は出ないこと
SCREEN_KINDS = ("precip: dt_maplist", "precip: dt_mapunit", "precip: runoff_rate", "intercept: ic_alpha")
# 保存 → 再開の構成: 検定の名前: (再開した構成, 比べる連続計算)。再開後の Log の行を比べる
RESTARTS = {"restart": ("p3_restart", "p3_prupdate"), "restart_ic": ("p3_ic_restart", "p3_ic"),
            "restart_p1": ("p1_hold_restart", "p1_hold"), "restart_p2": ("p2_hold_restart", "p2_hold")}
# 時間で増える雨を dt_prupdate ごとに作り直して持つ構成(developer.md §7.8): tag: (dt_prupdate (min),
# 系列の傾き(prtype = 1 は mm/h、prtype = 2 は倍率の、1 分あたりの増分), 系列の最後の時刻 (min。None は計算の
# 終わりより後)。最後の時刻より後は最後の値を続ける。p1_end は最後の時刻 60 分が更新の時刻に重なる。§88.6)
HOLD = {"p1_hold": (30.0, 0.1, None), "p2_hold": (30.0, 0.1, None), "p1_end": (30.0, 0.1, 60.0)}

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
# 途中で止める構成(run_stop.sh。§277): tag: (最後まで回した同じ設定の構成, dt_disp, dt_file, dt_recrd (s),
# 待った Log.txt の行の数(11 分まで))
STOPPED = {"stop_rec": ("long_rec", 60.0, 600.0, 10.0, 12)}
# 止まる構成: tag: 画面の記録(Screen_<tag>.log)に出る停止のメッセージ(§160.6・§200.2・§169.8)。p3_neg は
# 2 枚目のフレームを読むとき(30 分)、temp_nan は気温の地図を読む最初のステップに止まり、ほかは開始時に止まる
# (STOP_WHEN)。遮断の 2 つは rank 0 だけが見つけて止めるので、行の先頭が逐次は「ABORT: 」、MPI は
# 「ABORT (rank 0): 」で、その後を比べる
STOPS = {"long_steps": "ERROR: list_sysparam: the number of steps (tt - t0) / dt exceeds the largest step number",
         "p2_neg": "ERROR: precip: data_prmap/prmap_neg.txt has negative values on 1 land cell(s)",
         "p3_neg": "ERROR: precip: data_prmap/neg2.txt has negative values on 1 land cell(s)",
         "p3_nofile": "ERROR: list_precip: precipitation map not found: data_prmap/f2_missing.txt "
                      "(line 2 of fn_maplist)",
         "p3_blank": "ERROR: list_precip: line 2 of fn_maplist (data_prmap/maplist_blank.txt) is empty",
         "ica_nan": "list_intercept_fixed: fn_icalpha has a value outside [0,1) or NaN at cell      3      4         NaN",
         "ics_nan": "list_intercept_initloss: fn_icsmax has a negative or NaN value at cell      3      4         NaN",
         "temp_nan": "ERROR: list_meteo: data_prmap/temp_nan.txt has 1 land cells with NaN or values below absolute zero"}
STOP_WHEN = {"p3_neg": "when it reads the second frame", "temp_nan": "when it reads the map at the first step"}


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
    "p2_rr": (2, 1440.0, None, ["precip: dt_mapunit = 1440.00000 min (default)", RR_LINE], None),
    "p3_rr": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                              "precip: dt_mapunit = 30.00000 min (default)", RR_LINE], None),
    "p3_ic": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                              "precip: dt_mapunit = 30.00000 min (default)", IC_LINE], "p3_rr"),
    "p1_hold": (1, None, None, [], None),
    "p2_hold": (2, 1440.0, None, ["precip: dt_mapunit = 1440.00000 min (default)"], None),
    "p1_end": (1, None, None, [], None),
    "p3_mask": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                                "precip: dt_mapunit = 30.00000 min (default)",
                                "precip: the precipitation map list (3 frames) has ended; rainfall is 0 from here"],
                None),
    # 入力の検査(§200.2)
    "p2_nan": (2, 1440.0, None, ["precip: dt_mapunit = 1440.00000 min (default)",
                                 "precip: data_prmap/prmap_nan.txt: NaN on 4 land cell(s), treated as 0"], None),
    "p3_nan": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                               "precip: dt_mapunit = 30.00000 min (default)",
                               "precip: data_prmap/n1.txt: NaN on 4 land cell(s), treated as 0"], None),
    "p3_bil": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                               "precip: dt_mapunit = 30.00000 min (default)"], "p3_def"),
    "p3_gtif": (3, 30.0, 30.0, ["precip: dt_maplist = 30.00000 min (180 steps)",
                                "precip: dt_mapunit = 30.00000 min (default)"], "p3_def"),
    "p3_many": (3, 30.0, 30.0, ["precip: 1100 precipitation map files listed, all found",
                                "precip: dt_maplist = 30.00000 min (180 steps)",
                                "precip: dt_mapunit = 30.00000 min (default)"], None),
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


def rate(tag, it, at=None):
    # ステップ it の地表に届く降水強度 (m/s)。流出率と遮断(1 − α)を含む。
    # HOLD の構成は、雨を作ったステップ at(省略時は最後の更新のステップ)の時刻の系列の値を使う
    prtype, unit_min, list_min = CASES[tag][:3]
    rr = RR.get(tag, 1.0) * (1.0 - IC.get(tag, 0.0))
    if tag in HOLD:
        # 最後の更新のステップ n·(it // n) の時刻 (min) の系列の値(prtype = 1 は mm/h、prtype = 2 は倍率)
        upd, slope, tend = HOLD[tag]
        n = int(round(upd * 60 / DT))
        tm = ((it // n) * n if at is None else at) * DT / 60.0
        v = slope * (tm if tend is None else min(tm, tend))
        if prtype == 1:
            return v / 1000.0 / 3600.0 * rr
        return MAP2 * v / 1000.0 / (unit_min * 60.0) * rr
    if prtype == 1:
        return P1 / 1000.0 / 3600.0 * rr
    if prtype == 2:
        val = MAP2_TAG.get(tag, MAP2)
    else:
        k = it // int(round(list_min * 60 / DT))
        frames = FRAMES_TAG.get(tag, FRAMES)
        val = frames[k] if k < len(frames) else 0.0
    return val / 1000.0 / (unit_min * 60.0) * rr


def check_screen(tag, expect, check):
    """画面の記録(Screen_<tag>.log)の採用値の行と、ほかの期待する文。"""
    with open(f"Screen_{tag}.log") as f:
        screen = [s.strip() for s in f]
    # 採用値の行は行ごと一致で、行の種類(SCREEN_KINDS)ごとに、期待する行だけが出る(部分一致では、
    # 与えた値に "(default)" が付く誤りと、流出率・遮断を与えない構成に行が出る誤りを見逃す)
    kinds = [s for s in expect if s.startswith(SCREEN_KINDS)]
    bad = []
    for kind in SCREEN_KINDS:
        got = [s for s in screen if s.startswith(kind)]
        want = [s for s in kinds if s.startswith(kind)]
        if got != want:
            bad.append(f"'{kind} ...' lines {got if got else 'none'} (expected {want if want else 'none'})")
    what = (("screen shows " + ", ".join(f"'{s}'" for s in kinds) + " and no other line of the adopted values")
            if kinds else "screen shows no line of the adopted values")
    check(not bad, what + ("" if not bad else ": " + "; ".join(bad)))
    # 採用値の種類に入らない文(NaN の数・リストの枚数と終わり)は、その文が画面に出ること
    for line in expect:
        if not line.startswith(SCREEN_KINDS):
            check(any(line in s for s in screen), f"screen shows '{line}'")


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


def check_stopped(tag, check):
    """途中で止めた計算に残った FILENUMBER.csv と記録(developer.md §277)。

    1 つのステップの中では、Log.txt の行、分布のファイル、FILENUMBER.csv の行、記録の行の順に書き、どの行もその場で
    ディスクへ出す。どこで止めても、Log.txt の最後の行の時刻 tl より前の分布と記録は残っている。"""
    full, dtd, dtf, dtr, nwait = STOPPED[tag]

    def lines(path):
        # 改行まで書かれた行(止めた瞬間に書きかけだった行は除く)
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return [ln for ln in f if ln.endswith("\n")]

    def data(ls):
        return [ln for ln in ls if not ln.startswith("#")]

    log = [ln for ln in lines(f"result_{tag}/Log.txt") if len(ln.split()) > 1 and ln.split()[1].endswith("%")]
    tl = (len(log) - 1) * dtd                    # 最後の行の時刻(計算の始めから。s)
    scr = open(f"Screen_{tag}.log").read() if os.path.exists(f"Screen_{tag}.log") else ""
    check(len(log) >= nwait and "program terminated" not in scr and not os.path.exists(f"result_{tag}/summary.csv"),
          f"the run was stopped part-way ({len(log)} rows in Log.txt, the last {tl / 60:g} min after the start; "
          f"no summary.csv, which is written at the end of a run)")

    # 分布の番号の一覧: 0 からの連番で、tl より前の分布が全部載り、始めの部分が最後まで回した計算と同じ。載っている
    # 番号の分布のファイルは、最後まで書かれている
    fn = "FILENUMBER.csv"
    a, b = lines(f"result_{tag}/{fn}"), lines(f"result_{full}/{fn}")
    b = [ln for ln in b if ln.startswith("#") or int(ln.split(",")[0]) < 9000]     # 9998・9999 は終わりの出力
    nos = [int(ln.split(",")[0]) for ln in data(a)]
    need = math.ceil(tl / dtf)
    whole = 0
    for k in nos:
        m = [ln.split() for ln in lines(f"result_{tag}/H{k:04d}.txt")]
        whole += len(m) == 8 and all(len(c) == 4 for c in m)
    check(len(b) > 1 and a[:len(b)] == b and nos == list(range(len(nos))) and len(nos) >= need and whole == len(nos),
          f"{fn}: {len(nos)} rows (at least {need} rasters precede the last row of Log.txt), the first "
          f"{len(data(b))} byte-identical to {full}; {whole} of the listed raster files H are complete")

    # 記録: 始めの部分が最後まで回した計算のファイルの全体(見出しと全行)とバイト一致し、tl より前の行が全部ある
    need = int(round(tl / dtr))
    for fcsv, *_ in REC_FILES:
        a, b = lines(f"result_{tag}/{fcsv}"), lines(f"result_{full}/{fcsv}")
        check(len(data(b)) > 1 and a[:len(b)] == b and len(data(a)) >= need,
              f"{fcsv}: {len(data(a))} rows (at least {need} precede the last row of Log.txt), the header and the "
              f"first {len(data(b))} rows byte-identical to {full}")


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
        if tag in STOPPED:
            print(f"== prmap {tag} (stopped part-way; what is left in result_{tag})")
            check_stopped(tag, check)
            continue
        if tag in STOPS:
            when = STOP_WHEN.get(tag, "at start-up")
            print(f"== prmap {tag} (stops {when})")
            fn = f"Screen_{tag}.log"
            text = open(fn).read() if os.path.exists(fn) else ""
            check(STOPS[tag] in text, f"{fn}: the run stops {when} with '{STOPS[tag]}'")
            continue
        if tag in RESTARTS:
            ta, tb = RESTARTS[tag]
            print(f"== prmap {tag}: result_{ta} vs result_{tb}")
            if not all(os.path.exists(f"result_{t}/Log.txt") for t in (ta, tb)):
                check(False, f"result_{ta}/Log.txt or result_{tb}/Log.txt not found")
                continue
            a = log_lines(f"result_{ta}/Log.txt")
            b = log_lines(f"result_{tb}/Log.txt")
            rows = [t for t in sorted(a) if t > T_SAVE]
            check(len(rows) >= 5 and all(t in b and a[t] == b[t] for t in rows),
                  f"Log.txt rows after the restart at {T_SAVE:g} s identical to the "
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
            check_screen(tag, CASES[tag][3], check)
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
        if tag in HOLD:
            what += f" held for dt_prupdate = {HOLD[tag][0]:g} min (the value at the last update)"
            if HOLD[tag][2] is not None:
                what += (f"; the series ends at {HOLD[tag][2]:g} min, on an update, and its last value "
                         f"continues after it")
        if tag in RR:
            what += f" × runoff_rate {RR[tag]:g}"
        if tag in IC:
            what += f" × (1 - ic_alpha {IC[tag]:g})"
        check(err < RTOL, f"S = {what} (max rel err {err:.1e}; "
              f"S(end) = {rows[-1][1] * 1000:.4f} mm)")
        if tag in RR or tag in IC:
            # 出力 Pr (mm/h) = その時刻の地表に届く降水強度(流出率・遮断を含む)。番号 k の時刻は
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
            fac = "runoff_rate" if tag in RR else "(1 - ic_alpha)"
            check(not bad, f"Pr0000-Pr{nk:04d} = rainfall intensity × {fac} in mm/h "
                  f"({', '.join(shown)})" + ("" if not bad else ": " + "; ".join(bad)))
        check_screen(tag, case[3], check)
        if case[4]:
            with open(log, "rb") as f1, open(f"result_{case[4]}/Log.txt", "rb") as f2:
                check(f1.read() == f2.read(), f"Log.txt identical to {case[4]}")

    if nfail:
        print(f"=== prmap check FAIL ({nfail}) ===")
        return 1
    print("=== prmap check PASS ===")
    return 0


if __name__ == "__main__":
    known = list(CASES) + list(RESTARTS) + list(LONG) + list(STOPPED) + list(STOPS)
    args = sys.argv[1:] or known
    bad = [a for a in args if a not in known]
    if bad:
        sys.exit(f"usage: Check_prmap.py [tag ...]  (unknown: {' '.join(bad)}; known: {' '.join(known)})")
    sys.exit(main(args))
