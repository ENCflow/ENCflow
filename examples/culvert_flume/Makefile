# ENCflow/examples/culvert_flume/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<配置>/)・設定(param_<ケース>.txt)を作る
#   make run      基本の計算(free = 下流端が自由な落ち口、既定の係数)
#   make sens     格子・地形・時間刻み・係数・管の長さを変えた計算と、下流の水位を上げる計算
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_texas/ は残す)
# data_texas/ はテキサス大学の水路実験の報告書の値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= free
SENS	= free_g1 free_g9 free_bank free_dt free_ce07 free_l3 free_long tail_q10 tail_q25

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

# 計算済み(result_<ケース>/done がある)のケースは飛ばす。設定を変えたら make clean から。
# セルの数が少ないので 1 スレッドで計算する(README の「実行方法」)。-j で並べて計算できる(make -j4 sens)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/done)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/done)

result_%/done:
	@if [ "$*" = free ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; OMP_NUM_THREADS=1 ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; \
	    tail -n 1 Screen_$*.log; touch $@

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
