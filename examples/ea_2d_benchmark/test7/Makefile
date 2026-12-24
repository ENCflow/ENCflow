# ENCflow/examples/ea_2d_benchmark/test7/Makefile
#   make          ../../../bin/ の実行ファイルへのリンクと、入力(input*/)・感度のケースの設定(param_<ケース>.txt)を作る
#   make run      計算する(4 時間ほど)
#   make sens     感度のケースを計算する(2 時間ほど)
#   make refs     比べるための、川の不等流の水面形(refs.py。数秒)
#   make figs     図(日英。plot_results.py)。感度の結果も使う図は、make sens が終わっているときだけ描き直す
#   make tables   数表(英語)
#   make clean    リンクと生成物を削除する
# 時間は、4 コアの計算機で 2 スレッドを使ったときの目安。スレッド数は OMP_NUM_THREADS で指定する

# _rivadv は川の移流項を落とさない計算、_river<流量> は川だけに一定の流量を流す計算(_adv は移流項を落とさない)
SENS	= rivadv river200 river200adv river600 river600adv
REFS	= result_ref/river.csv

include ../case.mk
