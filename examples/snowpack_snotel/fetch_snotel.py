#!/usr/bin/env python3
"""snowpack_snotel: 米国の自動観測網 SNOTEL の日値を取り寄せ、観測所を選んで data_snotel/ に書く(要ネットワーク)

  python3 fetch_snotel.py             data_snotel/stations.csv の観測所の日値を取り直し、swe.csv・precip.csv・temp.csv を書く
  python3 fetch_snotel.py --select    下の規則で観測所を選び直して stations.csv を書いてから、同じように日値を書く

data_snotel/ の 4 つの CSV は同梱してあるので、例題を動かすだけなら要らない。データは改訂されることがあるので、取り直すと
値が同梱のものと変わりうる。ほかの観測所を試すときは、stations.csv の行を書き換えて引数なしで動かす(州と番号があればよい)。

取り寄せ先: 米国農務省 自然資源保全局 (USDA NRCS) の AWDB REST API
  https://wcc.sc.egov.usda.gov/awdbRestApi/

観測所を選ぶ規則(モデルの結果は使わない):
  対象    本土の西部 11 州の SNOTEL 観測所のうち、2008 年 10 月 1 日より前に始まり、今も動いているもの
  条件    2008 年 10 月〜2018 年 9 月(10 水年)の日値が、次の 4 つを満たす
          (a) 積雪水量と日降水量に欠測がない
          (b) 日平均気温の欠測が MAX_GAP 日以下
          (c) 日平均気温の MIN_CORR 以上に、品質フラグ C(センサーの電圧に別の換算式を当て直した値)が付いている
          (d) 年最大の積雪水量の 10 年の平均が MIN_PEAK mm 以上(季節の積雪がある)
  選び方  州ごとに、標高のいちばん低い所・対象の標高の中央値にいちばん近い所・いちばん高い所から順に調べ、条件を満たす最初の
          観測所を 1 つずつ選ぶ(同じ標高なら番号の小さい方)。11 州 × 3 = 33 地点
"""
import csv
import datetime
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data_snotel")
API = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1"
STATES = ("AZ", "CA", "CO", "ID", "MT", "NV", "NM", "OR", "UT", "WA", "WY")
DAY0, DAY1 = datetime.date(2008, 10, 1), datetime.date(2018, 10, 1)      # 期間 [DAY0, DAY1)
DAYS = [(DAY0 + datetime.timedelta(k)).isoformat() for k in range((DAY1 - DAY0).days)]
MAX_GAP, MIN_CORR, MIN_PEAK = 10, 0.9, 100.0
INCH = 25.4
CLASSES = ("low", "mid", "high")
ELEMENTS = {"WTEQ": ("swe.csv", "snow water equivalent (inch), value at the start of the day"),
            "PRCP": ("precip.csv", "precipitation of the day (inch)"),
            "TAVG": ("temp.csv", "average air temperature of the day (deg F)")}


def request(query):
    req = urllib.request.Request(API + query, headers={"User-Agent": "Mozilla/5.0 (python-urllib)"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())


def daily(state, number):
    """観測所の日値 {要素: {日: (値, 品質フラグ)}}。積雪水量は日の始まりの値、降水量と気温はその日の値"""
    d = request(f"/data?stationTriplets={number}:{state}:SNTL&elements={','.join(ELEMENTS)}&duration=DAILY"
                f"&beginDate={DAY0}&endDate={DAY1}&periodRef=START&returnFlags=true")
    return {e["stationElement"]["elementCode"]: {v["date"][:10]: (v.get("value"), v.get("qcFlag")) for v in e["values"]}
            for e in (d[0]["data"] if d else [])}


def passes(e):
    """条件 (a)〜(d) を確かめて (満たすか, 説明) を返す"""
    val = {c: [e.get(c, {}).get(d, (None, None)) for d in DAYS] for c in ELEMENTS}
    miss = {c: sum(v[0] is None for v in val[c]) for c in ELEMENTS}
    corr = sum(v[1] == "C" for v in val["TAVG"]) / len(DAYS)
    peak = {}
    for d, v in zip(DAYS, val["WTEQ"]):
        wy = int(d[:4]) + (int(d[5:7]) >= 10)
        peak[wy] = max(peak.get(wy, 0.0), v[0] or 0.0)
    mean = INCH * sum(peak.values()) / len(peak)
    ok = miss["WTEQ"] == miss["PRCP"] == 0 and miss["TAVG"] <= MAX_GAP and corr >= MIN_CORR and mean >= MIN_PEAK
    return ok, "missing days %d/%d/%d, corrected temperature %.1f %%, mean peak %.0f mm" % (
        miss["WTEQ"], miss["PRCP"], miss["TAVG"], 100.0 * corr, mean)


def select():
    """規則で選んだ観測所の行 [州, 区分, 番号, 名前, 標高 ft, 緯度, 経度]"""
    every = [s for s in request("/stations?stationTriplets=*:*:SNTL&activeOnly=true")
             if s["stateCode"] in STATES and s["beginDate"][:10] < DAY0.isoformat()]

    def search(job):
        state, cls = job
        own = [s for s in every if s["stateCode"] == state]
        elev = sorted(s["elevation"] for s in own)
        mid = 0.5 * (elev[len(elev) // 2] + elev[(len(elev) - 1) // 2])
        key = {"low": lambda s: s["elevation"], "mid": lambda s: abs(s["elevation"] - mid), "high": lambda s: -s["elevation"]}[cls]
        log = [f"{state} {cls}: {len(own)} stations, median {mid:.0f} ft"]
        for s in sorted(own, key=lambda s: (key(s), int(s["stationId"]))):
            ok, why = passes(daily(state, s["stationId"]))
            log.append("  %s %-24s %6.0f ft  %s: %s" % (s["stationId"], s["name"], s["elevation"], "taken" if ok else "passed over", why))
            if ok:
                return [state, cls, s["stationId"], s["name"], "%.0f" % s["elevation"], "%.4f" % s["latitude"], "%.4f" % s["longitude"]], log
        sys.exit(f"no station meets the rule in {state} ({cls})")

    with ThreadPoolExecutor(6) as ex:
        found = list(ex.map(search, [(st, c) for st in STATES for c in CLASSES]))
    for _, log in found:
        print("\n".join(log))
    return [row for row, _ in found]


def note(text):
    return (f"# {text}\n# SNOTEL daily data, U.S. Department of Agriculture, Natural Resources Conservation Service "
            f"(AWDB REST API)\n# downloaded {datetime.date.today()}; the data are subject to revision by NRCS\n")


def main():
    args = sys.argv[1:]
    if args not in ([], ["--select"]):
        sys.exit("usage: python3 fetch_snotel.py [--select]\n"
                 "downloads the SNOTEL daily data of the stations in data_snotel/stations.csv\n"
                 "--select: chooses the stations by the rule in the header of this script first")
    path = os.path.join(DATA, "stations.csv")
    if args:
        os.makedirs(DATA, exist_ok=True)
        rows = select()
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(note("stations: lowest, middle and highest station of each state that meets the rule in fetch_snotel.py"))
            csv.writer(f, lineterminator="\n").writerows([["state", "class", "station", "name", "elevation_ft", "lat", "lon"]] + rows)
    with open(path, encoding="utf-8") as f:
        st = list(csv.DictReader(ln for ln in f if not ln.startswith("#")))
    with ThreadPoolExecutor(6) as ex:
        val = list(ex.map(lambda r: daily(r["state"], r["station"]), st))
    for code, (name, text) in ELEMENTS.items():
        with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
            f.write(note(text + "; empty = missing") + "date," + ",".join(r["station"] for r in st) + "\n")
            for d in DAYS:
                v = [e.get(code, {}).get(d, (None, None))[0] for e in val]
                f.write(d + "," + ",".join("" if x is None else "%g" % x for x in v) + "\n")
        print("wrote data_snotel/" + name)


if __name__ == "__main__":
    main()
