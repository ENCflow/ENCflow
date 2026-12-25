#!/usr/bin/env python3
"""ケース lab の入力(input_lab/)と設定(set_lab/param.txt)を書く(make lab が呼ぶ)

モナイの谷の遡上高が低く出る原因を、地形と沖の波に分けるための計算。模型実験の例題(../monai_valley)の地形に、実験の波の
代わりに、この例題の沖の波を入れる。ほかの設定は ../monai_valley/param.txt のまま。
  沖の波  base のモナイの沖のプローブ(水深 55 m)の水位。初めの水位(地盤と一緒に沈んだ水面)から測り、実験の縮尺
          (長さ 1/400、時間 1/20)に縮める。模型の地形は地震の前の標高なので、沈下はどちらにも入らない
../monai_valley の入力(そこで make)と、base の結果(make run)が要る。遡上高は compare.py が読む
"""
import os
import re
import shutil
import sys

import numpy as np

import compare as cp

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.join(HERE, "..", "monai_valley")
LENGTH, TIME = 400.0, 20.0                                 # 実物 / 模型


def main():
    if sys.argv[1:]:
        sys.exit("usage: python3 valley_lab.py")
    if not os.path.exists(os.path.join(LAB, "input_dx14", "z.txt")):
        sys.exit("../monai_valley/input_dx14 is missing: run make in ../monai_valley first")
    if not cp.done("base"):
        sys.exit("result_base is missing: run make run first")
    for d in ("input_lab", "set_lab"):
        os.makedirs(os.path.join(HERE, d), exist_ok=True)
    for name in ("z.txt", "west.txt"):
        shutil.copyfile(os.path.join(LAB, "input_dx14", name), os.path.join(HERE, "input_lab", name))
    t, e = cp.probe("base", "b", 1)                        # 時刻 (分) と水位 (m)
    np.savetxt(os.path.join(HERE, "input_lab", "wave.txt"), np.c_[t / TIME, (e - e[0]) / LENGTH], fmt="%.8f %.8f")
    with open(os.path.join(LAB, "param.txt"), encoding="utf-8") as f:
        s = re.sub(r"^!   .*\n", "", f.read(), flags=re.M)
    for key, value in (("dir_data", "'input_lab'"), ("dir_result", "'result_lab'")):
        s, n = re.subn(r"^  %s = .*" % key, "  %s = %s" % (key, value), s, flags=re.M)
        if n != 1:
            sys.exit("%s was not found in ../monai_valley/param.txt" % key)
    s = re.sub(r"^! examples/.*", "! examples/okushiri_tsunami: case lab (written by valley_lab.py from ../monai_valley/param.txt)", s, flags=re.M)
    with open(os.path.join(HERE, "set_lab", "param.txt"), "w", encoding="utf-8") as f:
        f.write(s)


if __name__ == "__main__":
    main()
