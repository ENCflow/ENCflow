# ENCflow/examples/ea_2d_benchmark/test6/Makefile
#   make          ../../../bin/ の実行ファイルへのリンクと、入力(input*/)・感度のケースの設定(param_<ケース>.txt)を作る
#   make run      計算する(6A が 8 分、6B が 40 分ほど)
#   make sens     感度のケースを計算する(25 分ほど)
#   make refs     比べるための、独立の 2 次元の解(refs.py。10 分ほど)
#   make figs     図(日英。plot_results.py)。感度の結果も使う図は、make sens が終わっているときだけ描き直す
#   make tables   数表(英語)
#   make clean    リンクと生成物を削除する
# 時間は、4 コアの計算機で 2 スレッドを使ったときの目安。スレッド数は OMP_NUM_THREADS で指定する

# 6A(実験室の大きさ)が param.txt、6B(実物の大きさ)が param_6b.txt
RUNS	= param param_6b
# _dx<m> は格子間隔(p は小数点)、_4nb は 4 近傍、_adv2 は 1 次精度の風上の移流項、_corner は壁の角の規則、_li は局所慣性方程式
SENS	= 6a_dx0p05 6a_4nb 6a_adv2 6a_corner 6a_li 6b_li
BASE	= result_6a
INPUT	= input_6a
REFS	= result_ref/gate_dx0.025.csv

include ../case.mk
