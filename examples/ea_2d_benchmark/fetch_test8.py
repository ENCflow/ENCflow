#!/usr/bin/env python3
"""Test 8(グラスゴーの市街地)の地形などを Zenodo から取り寄せて data_test8/ に書く(約 23 MB。要ネットワーク)

  python3 fetch_test8.py

Test 8 のデータは、GOV.UK にある公式データの zip に入っていない。ここでは、次の 2 つの記録から取る。例題には同梱しない。
  10.5281/zenodo.6907286    Sharifian ら (2022) の LISFLOOD-FP 8.1 のデータ(CC BY 4.0)。4-Glasgow.zip の中の 0.5 m の地形
                            (公式の Test8DEM.asc と同じファイル)・粗度係数・8A の流入
  10.5281/zenodo.15256842   Test 8B の公式データの写し(記録に利用条件の記載がない)。建物の範囲と、管への流入
書くもの: dem.asc、manning.asc、inflow_8a.csv(8A)、buildings.asc、pipe_inflow.csv(8B)
"""
import hashlib
import io
import os
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data_test8")
FILES = (("https://zenodo.org/records/6907286/files/4-Glasgow.zip?download=1", "3fea077ae126a8970d55dbcee45e122d1cc50ef94708a92f44b06fe72e69342c",
          {"Setup/ea8-0p5m.dem.raw": "dem.asc", "Setup/ea8-0p5m.n": "manning.asc", "Setup/ea8-0p5m.bdy": "inflow_8a.csv"}),
         ("https://zenodo.org/records/15256842/files/Test8B_dataset_2010.zip?download=1", "83f521d681ed59335459b2bf8c60067ac434675322fdf8bc5ba52e2afaaadb09",
          {"Test8Buildings.asc": "buildings.asc", "Test8B-pipe-inflow.csv": "pipe_inflow.csv"}))


def main():
    if len(sys.argv) > 1:
        sys.exit("usage: python3 fetch_test8.py\n"
                 "downloads the terrain, roughness, inflow and buildings of Test 8 from Zenodo (about 23 MB) into data_test8/")
    os.makedirs(OUT, exist_ok=True)
    for url, sha, names in FILES:
        if all(os.path.exists(os.path.join(OUT, v)) for v in names.values()):
            continue
        print("download", url)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (python-urllib)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            b = r.read()
        if hashlib.sha256(b).hexdigest() != sha:
            sys.exit("the file differs from the one this example was made with (SHA-256): " + url)
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for n in z.namelist():
                for k, v in names.items():
                    if n.endswith("/" + k) or n == k:
                        t = z.read(n).decode("latin-1").replace("\r", "")
                        if v == "inflow_8a.csv":          # 幅 1 m あたりの流量 (m²/s)と時刻 (分)。0.5 m のセル 1 つに入れるので、流量は 0.5 倍
                            r = [s.split() for s in t.split("\n")[3:] if len(s.split()) == 2]
                            t = "t_min,inflow_m3s\n" + "".join("%s,%g\n" % (b_, 0.5 * float(a)) for a, b_ in r)
                        with open(os.path.join(OUT, v), "w") as f:
                            f.write(t)
        for v in names.values():
            print("  %-16s %9d bytes" % (v, os.path.getsize(os.path.join(OUT, v))))


if __name__ == "__main__":
    main()
