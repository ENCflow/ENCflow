# ENCflow/examples/tsunami_deposit/Makefile
#   make            ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/)・設定(param_<ケース>.txt)を作る
#   make -j4 run    海岸の条件 4 つ(none・levee・forest・both)を、砂の設定 3 通り(基準、_beta、_def)で計算する。
#                   幅 1 行の格子なので 1 ケースを 1 スレッドで動かし、-j の数だけ並べる
#   make -j4 sens   感度: 格子 10 m(_dx10)、堤防の天端、海岸林の幅と密度、粒径、泥の侵食の係数、海岸林の林床(FLOOR)
#   make figs       図(日英)と数表(英語。plot_results.py)
#   make clean      リンクと生成物を削除する(data_odaka/ は残す)
# data_odaka/ は 2011 年の津波の堆積物の公開データ(Mitra ら 2024。README)から写した厚さの値

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
SCEN	= none levee forest both
RUNS	= $(SCEN) $(SCEN:%=%_beta) $(SCEN:%=%_def)
FLOOR	= forest_turb both_turb forest_beta_turb forest_def_turb forest_turb3 forest_turb_floor
SENS	= $(SCEN:%=%_dx10) levee_h52 levee_h72 forest_w150 forest_w600 forest_n05 forest_n2 none_g03 none_mlo none_mhi $(FLOOR)

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_dx20/z.txt

input_dx20/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: $(RUNS:%=result_%/H9999.bil)

sens: $(SENS:%=result_%/H9999.bil)

result_%/H9999.bil: | all
	@if [ "$*" = none ]; then p=param.txt; else p=param_$*.txt; fi; \
	    OMP_NUM_THREADS=1 ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; \
	    echo "$$p: `tail -n 1 Screen_$*.log`"

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
