#!/usr/bin/env python3
# ENCflow/examples/source_area/vzbasin.py
# VZ 流出(鉛直の不飽和浸透だけで遅らせる)を、この流域に当てはめる設定を作る(追補 4。make vzbasin から呼ぶ)。
#
#   python3 vzbasin.py inputs    区画番号のラスタ(data/vz_zone.txt)と、各ケースの設定(param_vzbasin_<case>.txt)を作る
#   python3 vzbasin.py targets   make の実行ターゲット名(run-vzbasin_<case>)を並べて出す
#   python3 vzbasin.py list      ケースの一覧(名前・元の設定・変える項目)を出す
#
# 手順:
#   1. 斜面のセルから落水線(make_catchment.py と同じ木)をたどり、最初に着く河道セルを、そのセルの水の行き先にする
#   2. 行き先の河道セルを、下流から順に MAXOUT 個ずつまとめて、1 つの区画にする。区画の中では、土層の底から出た水を、
#      各河道セルへ流れ着くセルの数の割合で配る(1 つの区画が水を渡せるのは 99 セルまでなので、区画を分ける)。
#      河道セルは区画に入れない(降った雨は、そのまま地表の水になる)
#   3. 過程計算の設定(param.txt)から地下水の設定を外し、VZ 流出の設定を足す。土は VZ 流出の試算用の既定
#      (谷 (2023) の竜ノ口山の土壌)のままで、土層厚と雨だけをケースで変える
# ほかの流域でも、make_catchment.py が書く z.txt・mask.txt・rw.txt があれば、同じ手順で作れる。
import glob
import os
import re
import sys

import numpy as np

import make_catchment

MAXOUT = 90                    # 1 つの区画が水を渡す河道セルの数の上限(VZ 流出の上限は 99)
SRC = "param.txt"              # 元の設定(過程計算)
RAIN30 = {"fn_precip": "'param_rain30.txt'", "dt": "2.0"}

# 名前: {項目: 値}(元の設定から変える項目)
CASES = {
    "d050": {"sd0": "0.5"},
    "d035": {"sd0": "0.35"},
    "d050_r30": dict(sd0="0.5", **RAIN30),
    "d035_r30": dict(sd0="0.35", **RAIN30),
}
NOTE = {"sd0": "土層厚 (m)。この深さを下向きに通った水が、斜面の外へ出る",
        "fn_precip": "降雨(30 mm/h × 12 時間 × 2 回)", "dt": "時間刻み (s)", "fn_vz": "VZ 流出(下の &list_vz)"}
VZ = """
!----------------------------------------------------------------------
! VZ 流出: 斜面の全セルが、参照柱 1 本を共有する(柱の設定 &list_vz_column は書かず、
! 試算用の既定を使う)。区画の排水は、落水線の先の河道セルへ、遅れなしで移す
!----------------------------------------------------------------------
&list_vz
  fn_vz_zone = 'vz_zone.txt'        ! 区画番号のラスタ(河道セルは 0)
  dt_vz = 60.0                      ! 柱を進める同期間隔 (s)
  vz_out_depth = 0.25, 0.35, 0.5, 1.0     ! vz_column.csv に出す深さ (m)
/

"""


def zones():
    """区画番号のラスタと、区画ごとの (行き先の河道セル, 配分) の一覧を作る。"""
    z = np.loadtxt("data/z.txt")
    mask = np.loadtxt("data/mask.txt") > 0
    river = mask & (np.loadtxt("data/rw.txt") > 0)
    rj, ri, order, _ = make_catchment.flow_tree(z, mask)
    dj, di = np.full(z.shape, -1), np.full(z.shape, -1)
    for j, i in order:                                  # 下流から上流へ: 流下先の行き先を引き継ぐ
        if river[j, i]:
            dj[j, i], di[j, i] = j, i
        elif rj[j, i] >= 0:
            dj[j, i], di[j, i] = dj[rj[j, i], ri[j, i]], di[rj[j, i], ri[j, i]]
    slope = mask & ~river
    if (dj[slope] < 0).any():
        sys.exit("vzbasin.py: some hillslope cells have no channel cell downstream (check rw.txt)")
    count = np.zeros(z.shape, dtype=int)                # 各河道セルへ流れ着く斜面セルの数
    np.add.at(count, (dj[slope], di[slope]), 1)
    receive = [(j, i) for j, i in order if count[j, i] > 0]
    number = np.zeros(z.shape, dtype=int)
    groups = [receive[k:k + MAXOUT] for k in range(0, len(receive), MAXOUT)]
    for n, cells in enumerate(groups, 1):
        for j, i in cells:
            number[j, i] = n
    zone = np.zeros(z.shape, dtype=int)
    zone[slope] = number[dj[slope], di[slope]]
    share = []
    for cells in groups:
        total = sum(count[c] for c in cells)
        share.append([(i + 1, j + 1, count[j, i] / total) for j, i in cells])
    return zone, share


def set_item(text, key, value):
    """「key = 値 ! コメント」の行を 1 行だけ置き換える(元の設定の書き方が変わったら止める)。"""
    pat = re.compile(rf"^(\s*){re.escape(key)}\s*=.*$", re.M)
    if len(pat.findall(text)) != 1:
        sys.exit(f"vzbasin.py: {SRC} does not have exactly one '{key} = ...' line")
    note = f"! {NOTE[key]}" if key in NOTE else ""
    def line(m):
        head = f"{m.group(1)}{key} = {value}"
        return ((head.ljust(28) if len(head) < 28 else head + " ") + note).rstrip()
    return pat.sub(line, text)


def inputs():
    for p in glob.glob("param_vzbasin_*.txt"):          # 前回の設定を残さない
        os.remove(p)
    zone, share = zones()
    np.savetxt("data/vz_zone.txt", zone, fmt="%d")
    lines = ["&list_vz_zone"]
    for n, cells in enumerate(share, 1):
        lines.append(f"  vz_zone_col({n}) = 1")
        lines.append(f"  vz_out_kind({n}) = 1                ! 排水を、下の河道セル(i, j)へ、割合 w で配る")
        lines += [f"  vz_out_cell(:,{k},{n}) = {i}, {j}   vz_out_w({k},{n}) = {w:.9f}" for k, (i, j, w) in enumerate(cells, 1)]
    zone_text = "\n".join(lines) + "\n/\n"
    base = open(SRC, encoding="utf-8").read()
    if base.count("&list_sysparam\n") != 1 or base.count("&list_gwflow\n") != 1:
        sys.exit(f"vzbasin.py: {SRC} does not have exactly one &list_sysparam and one &list_gwflow")
    head = base[base.index("&list_sysparam\n"):base.index("&list_gwflow\n")]      # 冒頭の説明と、末尾の地下水の設定を外す
    head = re.sub(r"^\s*fn_gwflow\s*=.*$", "  fn_vz = '-'               ! " + NOTE["fn_vz"], head, count=1, flags=re.M)
    head = re.sub(r"^\s*(f_out_hg|sy0)\s*=.*\n", "", head, flags=re.M)               # 地下水だけが使う項目
    for case, items in CASES.items():
        s = head
        for key, value in items.items():
            s = set_item(s, key, value)
        s = set_item(s, "dir_result", f"'result_vzbasin_{case}'")
        note = (f"! source_area VZ 流出: 斜面の遅れを、鉛直の不飽和浸透だけで作る(ケース {case}。{', '.join(f'{k} = {v}' for k, v in items.items())})\n"
                f"! vzbasin.py が {SRC} から、地下水の設定を外し、VZ 流出の設定を足して作った(make vzbasin)。\n"
                f"! 手で編集せず、vzbasin.py か元の設定を直して作り直す。詳細は README.md の追補 4\n")
        with open(f"param_vzbasin_{case}.txt", "w", encoding="utf-8") as f:
            f.write(note + s.rstrip("\n") + "\n" + VZ + zone_text)
    print(f"written: data/vz_zone.txt ({len(share)} zones, {(zone > 0).sum()} hillslope cells, "
          f"{sum(len(c) for c in share)} receiving channel cells)")
    print(f"written: param_vzbasin_<case>.txt ({len(CASES)} cases)")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "inputs":
        inputs()
    elif cmd == "targets":
        print(" ".join(f"run-vzbasin_{c}" for c in CASES))
    elif cmd == "list":
        for case, items in CASES.items():
            print(f"{case:10s} {SRC:12s} " + ", ".join(f"{k} = {v}" for k, v in items.items()))
    else:
        sys.exit("usage: python3 vzbasin.py inputs | targets | list")


if __name__ == "__main__":
    main()
