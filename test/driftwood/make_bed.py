#!/usr/bin/env python3
# test/driftwood 構成 7・7′・7a・7b の規定底面運動の入力(param_sub*.txt・param_up.txt・Check_bedmotion.py と対で保守する)
#   全セルを同じだけ動かす: T1 秒まで動かさず、T2 秒までに一定の速さで sub は −D、up は +D。構成 1 の立木は 20〜25 s に
#   侵食連行で流木になるので、地盤が動いている間に起きる
#   使い方: python3 make_bed.py(カレントに bm_*.txt を書く)
NX, NY = 60, 20                # param_sub.txt の格子
T1, T2, D = 5.0, 25.0, 1.0     # 動き始めと動き終わりの時刻 (s)、変位の大きさ (m)

if __name__ == "__main__":
    for name, d in (("bm_d0.txt", 0.0), ("bm_dsub.txt", -D), ("bm_dup.txt", D)):
        with open(name, "w") as f:
            for _ in range(NY):
                f.write(" ".join("%.1f" % d for _ in range(NX)) + "\n")
    for case in ("sub", "up"):
        with open("bm_%s.txt" % case, "w") as f:
            f.write("# time(s)  file\n0.0 bm_d0.txt\n%.1f bm_d0.txt\n%.1f bm_d%s.txt\n" % (T1, T2, case))
