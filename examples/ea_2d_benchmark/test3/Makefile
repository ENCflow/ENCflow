# ENCflow/examples/ea_2d_benchmark/test3/Makefile
#   make          ../../../bin/ の実行ファイルへのリンクと、入力(input*/)・感度のケースの設定(param_<ケース>.txt)を作る
#   make run      計算する(2 秒)
#   make sens     感度のケースを計算する(2.5 分ほど)
#   make refs     比べるための、独立の 1 次元の解(refs.py。数秒)
#   make figs     図(日英。plot_results.py)。感度の結果も使う図は、make sens が終わっているときだけ描き直す
#   make tables   数表(英語)
#   make clean    リンクと生成物を削除する
# 時間は、4 コアの計算機で 2 スレッドを使ったときの目安。スレッド数は OMP_NUM_THREADS で指定する

# _dx<m> は格子間隔(p は小数点)、_src は運動量を持たない流入、_adv<n> は移流項の選択、_li は局所慣性方程式、
# _n<値> は粗度係数
SENS	= dx2p5 dx1p25 src adv2 adv1 li n0p009 n0p011
REFS	= result_ref/profiles.csv

include ../case.mk
