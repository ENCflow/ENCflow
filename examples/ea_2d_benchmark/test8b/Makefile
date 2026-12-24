# ENCflow/examples/ea_2d_benchmark/test8b/Makefile
#   make          ../../../bin/ の実行ファイルへのリンクと、入力(input*/)・感度のケースの設定(param_<ケース>.txt)を作る
#   make run      計算する(50 分ほど)
#   make sens     感度のケースを計算する(1 時間ほど)
#   make figs     図(日英。plot_results.py)。感度の結果も使う図は、make sens が終わっているときだけ描き直す
#   make tables   数表(英語)
#   make clean    リンクと生成物を削除する
# 時間は、4 コアの計算機で 2 スレッドを使ったときの目安。スレッド数は OMP_NUM_THREADS で指定する

# _nobld は建物を無視、_bld25 は建物が 1/4 以上のセルを穴に、_4nb は 4 近傍
SENS	= nobld bld25 4nb
# 取り寄せる公開データ(2 つの記録の、それぞれの最後のファイル。ネットワークが要る。あるものは取り直さない)
DATA	= ../data_test8/manning.asc ../data_test8/pipe_inflow.csv

include ../case.mk
