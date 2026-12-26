
# ENCflow/examples/lava_lab/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<配置>/)・設定(param_<ケース>.txt)を作る
#   make run      3 つの実験(free = 障害物なし、v90 = 90° の障害物、wall = 流れに直交する壁)を計算する
#   make sens     感度のケース: 格子 0.25・1 cm、斜面を格子の軸から 45° 回す、4 近傍、水平の距離と鉛直の厚さで解く、
#                 壁の実験の粘度 52.0 Pa·s、壁の厚さ 3 cm
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_dietterich2017/ は残す)
# data_dietterich2017/ は Dietterich ら (2017) の論文の追加データの値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= free v90 wall
SENS	= free_d1 v90_d1 wall_d1 free_r45 v90_r45 wall_r45 free_diag0 v90_diag0 wall_diag0 free_hor wall_hor \
	  wall_v52 wall_t3 free_d025 v90_d025 wall_d025

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_free/z.txt

input_free/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/Hl9998.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# Hl9998.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

# -j で並べて計算できる(4 コアの計算機では OMP_NUM_THREADS=1 make -j4 sens。README の「実行方法」)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/Hl9998.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/Hl9998.bil)

result_%/Hl9998.bil:
	@if [ "$*" = free ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
