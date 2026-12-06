#!/usr/bin/env python3
# prmap(降雨分布 prtype = 2・3 の時間の単位と、流出率・出力 Pr)の検定
# (developer.md §88)
#   使い方: Check_prmap.py [tag ...]   (省略時は全構成と restart)
#   読むもの: result_<tag>/Log.txt・Pr*.txt と Screen_<tag>.log(Run.sh・Run_MPI.sh が作る)
#
#   4 × 8 セルの平坦な閉領域に一様な雨を与えるので、Log の S(領域平均の水深)は
#   降った雨の積算に等しい。ステップ it(時刻 (it−1)·dt → it·dt)の降水強度は
#     prtype = 1: 系列の値 (mm/h)(一定)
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
#   再開後の Log が連続計算(p3_prupdate)とビット一致すること。構成は param_*.txt と
#   対で保守する。
#   long_h・long_y(雨なし)は、Log.txt の各行の先頭 12 文字と FILENUMBER.csv の 2 列目の時刻の文字列が、
#   1000 時間未満は 'hhh:mm:ss.ss'、1000 時間から 'hhhhhh:mm:ss'、100 万時間から 'hhhhhhhhh:mm'、10 億時間から
#   時だけ('hhhhhhhhhhhh')で、どれも幅 12 文字であること(developer.md §160)。時刻は Log の行の順 × dt_disp と
#   FILENUMBER.csv のステップ it × dt から求める(long_y の t(s) の列は f15.3 で 1e11 s から桁あふれするため)。
import os
import sys

DT, TT = 10.0, 5400.0
P1 = 4.0                        # param_p1_rr.txt の prval (mm/h)
MAP2 = 24.0                     # prmap.txt の値 (mm)
FRAMES = [6.0, 12.0, 0.0]       # f1〜f3.txt の値 (mm)
RTOL = 1e-9
T_SAVE = 2700.0                 # param_p3_save.txt の tt (s)
# 流出率を与えた構成(S と出力 Pr の両方に掛かる)。Pr は dt_file ごとに全 NCELL セルを
# f12.4 で書くので、許容は表示の丸め
RR = {"p1_rr": 0.75, "p2_rr": 0.75, "p3_rr": 0.75}
DT_FILE = 900.0                 # param_p*_rr.txt の dt_file (s)
NCELL = 4 * 8
PR_ATOL = 1e-4
RR_LINE = "precip: runoff_rate = .75000 (applied to the rainfall and Pr)"

# 時刻の欄の構成: tag: (dt, dt_disp, tt) (s)
LONG = {"long_h": (3600.0, 180000.0, 3960000.0), "long_y": (3.6e9, 3.6e9, 4.32e12)}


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


def rate(tag, it):
    # ステップ it の降水強度 (m/s)。流出率を含む
    prtype, unit_min, list_min = CASES[tag][:3]
    rr = RR.get(tag, 1.0)
    if prtype == 1:
        return P1 / 1000.0 / 3600.0 * rr
    if prtype == 2:
        val = MAP2
    else:
        k = it // int(round(list_min * 60 / DT))
        val = FRAMES[k] if k < len(FRAMES) else 0.0
    return val / 1000.0 / (unit_min * 60.0) * rr


def expected(tag, t):
    return sum(rate(tag, it) * DT for it in range(1, int(round(t / DT)) + 1))


def main(tags):
    nfail = 0

    def check(ok, msg):
        nonlocal nfail
        print(("  ok   " if ok else "  FAIL ") + msg)
        if not ok:
            nfail += 1

    for tag in tags:
        if tag in LONG:
            dt, dtd, tt = LONG[tag]
            print(f"== prmap {tag} (time strings)")
            log, fno = f"result_{tag}/Log.txt", f"result_{tag}/FILENUMBER.csv"
            if not (os.path.exists(log) and os.path.exists(fno)):
                check(False, f"{log} or {fno} not found")
                continue
            with open(log) as f:
                lines = [ln.rstrip("\n") for ln in f if len(ln.split()) > 1 and ln.split()[1].endswith("%")]
            bad = [f"row {i}: '{ln[:12]}' (expected '{ctime(i * dtd)}')" for i, ln in enumerate(lines)
                   if ln[:12] != ctime(i * dtd) or ln[12:13] != " "]
            check(not bad and abs((len(lines) - 1) * dtd - tt) < 1e-6 * tt,
                  f"Log.txt: the first 12 characters of all {len(lines)} rows are the time string of t = row × dt_disp "
                  f"(last '{lines[-1][:12].strip()}')" + ("" if not bad else ": " + "; ".join(bad[:3])))
            # 書式の種類: 時だけ = 1、h:mm = 2、h:mm:ss = 3、h:mm:ss.ss = 4
            kinds = sorted({len(ln[:12].strip().split(":")) + (1 if "." in ln[:12] else 0) for ln in lines})
            check(not any("*" in ln[:12] for ln in lines) and kinds == ([1, 2, 4] if tag == "long_y" else [3, 4]),
                  f"no overflow (*) and the expected formats appear ({'hours / h:mm / h:mm:ss.ss' if tag == 'long_y' else 'h:mm:ss / h:mm:ss.ss'})")
            rows, bad = 0, []
            with open(fno) as f:
                for ln in f:
                    if ln.startswith("#"):
                        continue
                    c = ln.rstrip("\n").split(",")
                    t = int(c[3]) * dt
                    rows += 1
                    if c[1] != ctime(t):
                        bad.append(f"No. {c[0].strip()}: '{c[1]}' (expected '{ctime(t)}')")
            check(rows > 2 and not bad, f"FILENUMBER.csv: the time string of all {rows} rows matches t = it × dt"
                  + ("" if not bad else ": " + "; ".join(bad[:3])))
            continue
        if tag == "restart":
            print("== prmap restart: result_p3_restart vs result_p3_prupdate")
            if not all(os.path.exists(f"result_{t}/Log.txt") for t in ("p3_restart", "p3_prupdate")):
                check(False, "result_p3_restart/Log.txt or result_p3_prupdate/Log.txt not found")
                continue
            a = log_lines("result_p3_restart/Log.txt")
            b = log_lines("result_p3_prupdate/Log.txt")
            rows = [t for t in sorted(a) if t > T_SAVE]
            check(len(rows) >= 5 and all(t in b and a[t] == b[t] for t in rows),
                  f"Log.txt rows after the restart at {T_SAVE:g} s identical to the "
                  f"continuous run ({len(rows)} rows)")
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
    known = list(CASES) + ["restart"] + list(LONG)
    args = sys.argv[1:] or known
    bad = [a for a in args if a not in known]
    if bad:
        sys.exit(f"usage: Check_prmap.py [tag ...]  (unknown: {' '.join(bad)}; known: {' '.join(known)})")
    sys.exit(main(args))
