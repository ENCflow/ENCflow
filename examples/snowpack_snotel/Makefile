# ENCflow/examples/snowpack_snotel/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、入力(input/・input_adj/)・設定(param_<ケース>.txt)を作る
#   make run      2 つの計算(base = 積雪の係数が既定のまま、tm2 = 融雪の閾値 2 ℃)
#   make sens     係数を変えた計算(融雪の閾値 1・3・4 ℃、度日係数 1.5〜5、雨と雪が混ざる気温)と、降水量を補った計算
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_snotel/ は残す)
# data_snotel/ は米国農務省 自然資源保全局 (USDA NRCS) の観測網 SNOTEL の日値(README。取り直すのは fetch_snotel.py)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= base tm2
SENS	= tm1 tm3 tm4 ddf15 ddf20 ddf25 ddf30 ddf50 mix13 tm2_mix13 tm2_mixm11 adj tm2_adj

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input/drain.txt

input/drain.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/Sw0366.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# -j で並べて計算できる(4 コアの計算機では OMP_NUM_THREADS=1 make -j4 sens。README の「実行方法」)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/Sw0366.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/Sw0366.bil)

result_%/Sw0366.bil:
	@if [ "$*" = base ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 1 Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input input_adj __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
