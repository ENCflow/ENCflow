# ENCflow/examples/ea_2d_benchmark/test4/Makefile
#   make          ../../../bin/ の実行ファイルへのリンクと、入力(input*/)・感度のケースの設定(param_<ケース>.txt)を作る
#   make run      計算する(40 分ほど)
#   make sens     感度のケースを計算する(13 分ほど)
#   make refs     比べるための、独立の 1 次元の解(refs.py。10 秒ほど)
#   make figs     図(日英。plot_results.py)。感度の結果も使う図は、make sens が終わっているときだけ描き直す
#   make tables   数表(英語)
#   make clean    リンクと生成物を削除する
# 時間は、4 コアの計算機で 2 スレッドを使ったときの目安。スレッド数は OMP_NUM_THREADS で指定する

# _dx<m> は格子間隔、_4nb は 4 近傍、_li は局所慣性方程式
SENS	= dx10 dx10_4nb dx10_li
REFS	= result_ref/series.csv

include ../case.mk
