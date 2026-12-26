# ENCflow/examples/embankment_flume/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、すべての計算の入力(input_<計算>/)・設定(param_<計算>.txt)を作る
#   make run      基本の計算(模型 A の 105 回。base1〜base3)
#   make sens     高さ・粗さの違う模型と、格子・設定を変えた計算
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_usgs/ は残す)
# data_usgs/ は米国地質調査所の水路実験の報告書の値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= base1 base2 base3
SENS	= fine1 fine2 fine3 height1 height2 height3 rough1 rough2 rough3 gc0 gc3 g3 g3_ov g3_gc3 g2 g2_ov g2_gc3 g1 g1_ov g1_wall g1_wall385 \
	  tail g3_tail g2_tail g1_tail g1_ov_tail prof prof_gc0 prof_gc3 prof_fine prof_fine_gc0 prof_fine_gc3

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_base1/z.txt

input_base1/z.txt: make_init.py param.txt data_usgs/table3.csv data_usgs/figure1.csv
	python3 make_init.py

# 計算済み(result_<計算>/done がある)の計算は飛ばす。設定を変えたら make clean から。
# セルの数が少ないので 1 スレッドで計算し、-j で並べる(make -j4 run。README の「実行方法」)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/done)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/done)

result_%/done:
	@if [ "$*" = base1 ]; then p=param.txt; else p=param_$*.txt; fi; \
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
