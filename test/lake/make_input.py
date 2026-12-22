#!/usr/bin/env python3
"""test/lake の入力と派生の設定を書く。Run.sh・Run_MPI.sh が頭で呼ぶ。

湖沼(&list_struct_dam の湖沼番号ラスタ fn_dam_map・自動の線形 HV・水位固定湖沼・湖水位の地下水頭強制
dam_gw)と、その保存・再開の検定(developer.md §22.1)。平らな地表の帯水層に、西から湖 1・湖 2・湖 3 を
南北いっぱいの帯で置く。

  格子     24 列 × 21 行(Δx = Δy = 10 m)
  湖 1     1 列目
  湖 2     11〜13 列目
  湖 3     23〜24 列目

  data_lake/lakes.txt       湖沼番号ラスタ(0 = 湖なし、n = 湖 n の湖面)。地盤高・土層厚は param の一様値
  data_lake/cells_n.txt     湖 n の湖面セルの一覧("i j" を 1 行に 1 つ)。ラスタの走査と同じ順(北の行から、
                            行の中は西から)に並べる
  wrk_param_list.txt        構成 1 の湖面を、ラスタの代わりにセルの一覧(fn_dam_in_cell)で与える
  wrk_param_rt1.txt         構成 1 を 6 時間で止めて状態を wrk_save_rt/ へ保存する
  wrk_param_rt2.txt         wrk_save_rt/ から再開して 72 時間まで計算する
派生の設定は param_chain.txt の文字列の置き換えで作る(置き換える文字列が 1 回だけ現れることを確かめる)。
"""
import os

OUT = 'data_lake'
NX, NY = 24, 21        # 列数・行数
LAKES = {1: (1, 1), 2: (11, 13), 3: (23, 24)}   # 湖の番号: (西端の列, 東端の列)(1 から数える)
T_SAVE = 21600         # 保存の時刻 (s) = 6 時間


def lake_of(i):
    for n, (i1, i2) in LAKES.items():
        if i1 <= i <= i2:
            return n
    return 0


def variant(out, pairs):
    p = open('param_chain.txt', encoding='utf-8').read()
    for k, (a, b) in enumerate(pairs):
        assert p.count(a) == 1, f'{out}: replacement {k + 1} is not found exactly once in param_chain.txt'
        p = p.replace(a, b)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(p)


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'lakes.txt'), 'w') as f:
        for j in range(1, NY + 1):
            f.write(' '.join(str(lake_of(i)) for i in range(1, NX + 1)) + '\n')
    for n in LAKES:
        with open(os.path.join(OUT, f'cells_{n}.txt'), 'w') as f:
            for j in range(1, NY + 1):          # ラスタの走査と同じ順(北の行から、行の中は西から)
                for i in range(1, NX + 1):
                    if lake_of(i) == n:
                        f.write(f'{i} {j}\n')
    res = "dir_result = 'result_chain'"
    variant('wrk_param_list.txt', [
        (res, "dir_result = 'result_list'"),
        ("  fn_dam_map = 'lakes.txt'  ! 湖沼番号ラスタ(0 = 湖なし、n = 湖 n の湖面)\n",
         ''.join(f"  fn_dam_in_cell({n}) = 'cells_{n}.txt'\n" for n in LAKES))])
    variant('wrk_param_rt1.txt', [
        (res, "dir_result = 'result_rt1'"),
        ('  tt = 259200 ', f'  tt = {T_SAVE} '),
        ('  f_check_cfl = 1\n', "  f_check_cfl = 1\n  f_state_save = 1\n  dir_save = 'wrk_save_rt'\n")])
    variant('wrk_param_rt2.txt', [
        (res, "dir_result = 'result_rt2'"),
        ('  f_check_cfl = 1\n', "  f_check_cfl = 1\n  f_state_restore = 1\n  dir_save = 'wrk_save_rt'\n")])
    print(f'make_input: {NX} x {NY} cells, lakes ' +
          ', '.join(f'{n}: columns {i1}-{i2}' for n, (i1, i2) in LAKES.items()) +
          f'; variants list, rt1 (save at {T_SAVE} s), rt2')


if __name__ == '__main__':
    main()
