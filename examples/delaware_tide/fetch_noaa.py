#!/usr/bin/env python3
"""delaware_tide: 観測所の調和定数・標高・川の流量を取り寄せ、data_noaa/ に書く(要ネットワーク)

  python3 fetch_noaa.py            下の 5 つのファイルを取り直す
  python3 fetch_noaa.py tide       調和定数だけ(stations.csv と harmonics.csv)
  python3 fetch_noaa.py dem        標高だけ(dem_100m.txt.gz)
  python3 fetch_noaa.py flow       川の流量だけ(discharge.csv)
  python3 fetch_noaa.py day        1957 年に流量を測った日の予報潮位だけ(tide_1957.csv)

data_noaa/ のファイルは同梱してあるので、例題を動かすだけなら要らない。元のデータは改訂されることがあるので、取り直すと値が
同梱のものと変わりうる。

  stations.csv      観測所の番号・名前・位置、定数を求めた期間、平均海面の標高(基準面の期間は 1983〜2001 年)、この例題での役割
  harmonics.csv     調和定数(振幅 m、世界時を基準にした遅れ 度)。この例題で使う 7 つの分潮
  dem_100m.txt.gz   100 m 格子の標高(cm、整数。基準は NAVD88)。UTM 18N(EPSG:26918)の東西 446〜528 km、南北 4350〜4455 km。
                    1 行目は北端。+20 m より高い所と、タイルのない所は 2000 とする(計算には使わない)
  discharge.csv     川の流量の年平均(m³/s)
  tide_1957.csv     1957-08-21 に USGS が記念橋で流量を測った日の、NOAA の予報潮位(平均海面から。m、12 分ごと)。時刻は 21 日 0 時からの
                    世界時(h)
  bridge_1957.csv   そのときの実測の流量。Miller (1962)、USGS Water-Supply Paper 1586-C、表 1 を手で写したもの(この
                    スクリプトでは取らない)。東部標準時(h)、水位(ft)、流量(1000 ft³/s。正は上流向き)

取り寄せ先(どれも米国政府の公開データ):
  調和定数・基準面  NOAA CO-OPS の Metadata API  https://api.tidesandcurrents.noaa.gov/mdapi/prod/
  予報潮位          NOAA CO-OPS の Data API  https://api.tidesandcurrents.noaa.gov/api/prod/
  標高              NOAA NCEI の画像サービス DEM_all から、1/9 秒格子(CUDEM。doi:10.25921/ds9v-ky35)のタイルだけを使う。
                    25 m で取り、4 × 4 個を平均して 100 m にする
  流量              USGS の Statistics Service(01463500 トレントン、01474500 スクールキル川)
依存: numpy, Pillow。
"""
import csv
import gzip
import io
import json
import os
import sys
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_noaa")
sys.path.insert(0, HERE)
from geo import utm_to_latlon  # noqa: E402

MDAPI = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/%s%s.json?units=metric"
DAY = ("https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=predictions&begin_date=19570821&end_date=19570822"
       "&datum=MSL&station=%s&time_zone=gmt&units=metric&interval=6&format=csv")
DEM = "https://gis.ngdc.noaa.gov/arcgis/rest/services/DEM_mosaics/DEM_all/ImageServer/exportImage"
FLOW = ("https://waterservices.usgs.gov/nwis/stat/?format=rdb&sites=01463500,01474500"
        "&statReportType=annual&statTypeCd=mean&parameterCd=00060")
CONST = ("M2", "S2", "N2", "K1", "O1", "M4", "M6")
# 役割: boundary = 下流の境界に与える、compare = 比べる、old = 定数が古いか短期なので、分けて示す
STATIONS = [("8537121", "boundary", "2016-2020"), ("8551910", "compare", "2016-2020"), ("8551762", "compare", "2016-2020"),
            ("8540433", "compare", "2010-2014"), ("8538512", "old", "1978 (4 x 29 days)"), ("8545240", "compare", "2016-2020"),
            ("8545530", "old", "1955 (369 days)"), ("8546252", "compare", "2016-2020"), ("8538886", "compare", "2002-12 to 2003-11"),
            ("8539094", "compare", "2016-2020"), ("8548989", "compare", "2016-2020"), ("8539487", "old", "1984 (2 x 29 days)"),
            ("8539993", "compare", "1987-1991")]
# 1/9 秒格子のタイル(0.25 度四方)の北西の角の緯度・経度。川の範囲を覆う 11 枚
TILES = [(39.5, -74.75), (39.5, -75.25), (39.5, -75.5), (39.5, -75.75), (39.75, -75.5), (39.75, -75.75), (40.0, -75.25),
         (40.0, -75.5), (40.25, -74.75), (40.25, -75.0), (40.25, -75.25)]
X0, X1, Y0, Y1 = 446000, 528000, 4350000, 4455000
FINE, COARSE = 25, 100


def get(url):
    with urllib.request.urlopen(url, timeout=170) as r:
        return r.read()


def tide():
    st, ha = [], []
    for sid, role, period in STATIONS:
        s = json.loads(get(MDAPI % (sid, "")))["stations"][0]
        h = {c["name"]: c for c in json.loads(get(MDAPI % (sid, "/harcon")))["HarmonicConstituents"]}
        d = {x["name"]: x["value"] for x in json.loads(get(MDAPI % (sid, "/datums"))).get("datums") or []}
        msl = "%.3f" % (d["MSL"] - d["NAVD88"]) if "MSL" in d and "NAVD88" in d else ""
        st.append([sid, s["name"].strip(), "%.5f" % s["lat"], "%.5f" % s["lng"], role, period, msl])
        ha += [[sid, c, "%.3f" % h[c]["amplitude"], "%.1f" % h[c]["phase_GMT"]] for c in CONST]
        print("%s %s: %s" % (sid, s["name"].strip(), h["M2"]["comments"]))
    write("stations.csv", ["station", "name", "lat", "lon", "role", "period_of_constants", "msl_navd88_m"], st)
    write("harmonics.csv", ["station", "constituent", "amplitude_m", "phase_gmt_deg"], ha)


def dem():
    from PIL import Image
    nx, ny = (X1 - X0) // FINE, (Y1 - Y0) // FINE
    z = np.empty((ny, nx), np.float32)
    rule = json.dumps({"mosaicMethod": "esriMosaicAttribute", "sortField": "ZOrder", "ascending": True, "where": "Name LIKE 'ncei19_n%'"})
    bx, by = 1640, 1050                                     # 1 回に取る画素の数
    for j in range(0, ny, by):
        for i in range(0, nx, bx):
            box = (X0 + i * FINE, Y1 - (j + by) * FINE, X0 + (i + bx) * FINE, Y1 - j * FINE)
            q = dict(bbox="%d,%d,%d,%d" % box, bboxSR=26918, imageSR=26918, size="%d,%d" % (bx, by), format="tiff", pixelType="F32",
                     interpolation="RSP_BilinearInterpolation", mosaicRule=rule, f="image")
            z[j:j + by, i:i + bx] = np.array(Image.open(io.BytesIO(get(DEM + "?" + urllib.parse.urlencode(q)))))
            print("DEM block x %d-%d, y %d-%d" % (box[0], box[2], box[1], box[3]))
    x, y = np.meshgrid(X0 + (np.arange(nx) + 0.5) * FINE, Y1 - (np.arange(ny) + 0.5) * FINE)
    lat, lon = utm_to_latlon(x, y)
    ok = np.zeros(z.shape, bool)                            # タイルのない所の値は不定なので、タイルの範囲だけを使う
    for n, w in TILES:
        ok |= (lat <= n) & (lat > n - 0.25) & (lon >= w) & (lon < w + 0.25)
    z = np.where(ok & np.isfinite(z), z, 20.0).astype(float)
    k = COARSE // FINE
    z = z.reshape(ny // k, k, nx // k, k).mean(axis=(1, 3))
    cm = np.rint(100.0 * np.minimum(z, 20.0)).astype(int)
    buf = io.StringIO()
    np.savetxt(buf, cm, fmt="%d")
    with open(os.path.join(OUT, "dem_100m.txt.gz"), "wb") as f, gzip.GzipFile("", "wb", 9, f, 0) as g:
        g.write(buf.getvalue().encode())
    print("dem_100m.txt.gz: %d x %d cells, lowest %.2f m" % (cm.shape[1], cm.shape[0], cm.min() / 100.0))


def flow():
    rows = []
    for line in get(FLOW).decode().splitlines():
        p = line.split("\t")
        if p[0] == "USGS" and 1983 <= int(p[-2]) <= 2020:
            rows.append([p[1], p[-2], "%.1f" % (float(p[-1]) * 0.3048 ** 3)])
    write("discharge.csv", ["usgs_station", "year", "mean_discharge_m3s"], rows)


def day():
    """比べる観測所のうち、記念橋より上流の潮を決めるのに要る 8 か所(Delaware City より上流)"""
    ids = [s for s, role, _ in STATIONS if role == "compare" and s != "8551910"]
    level = [[r[1] for r in csv.reader(io.StringIO(get(DAY % s).decode()))][1:] for s in ids]
    write("tide_1957.csv", ["utc_h_of_21_aug"] + ids, [["%.1f" % (0.1 * k), *v] for k, v in enumerate(zip(*level)) if 60 <= k <= 330 and k % 2 == 0])


def write(name, head, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)
    print("%s: %d rows" % (name, len(rows)))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or ("tide", "dem", "flow", "day"):
        {"tide": tide, "dem": dem, "flow": flow, "day": day}[name]()
