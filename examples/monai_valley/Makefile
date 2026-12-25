# ENCflow/examples/monai_valley/Makefile
#   make          ../../bin/ の実行ファイルへのリンク、データの取得(NOAA。約 5 MB。要ネットワーク)、入力と設定を作る
#   make run      基本の 2 ケース(base = 浅水流、nhbr = 非静水圧 + 砕波)
#   make sens     設定・格子・境界を変えた計算
#   make figs     図(日英)と比較の表(plot_results.py)
#   make clean    リンクと生成物を削除する(data_noaa/ は残す)
# 1 スレッドずつ並べると速い: OMP_NUM_THREADS=1 make -j4 run sens

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= base nhbr
SENS	= $(filter-out $(RUNS),$(shell python3 make_init.py list))

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: nest_dx7.txt

data_noaa/gages.csv: | fetch_data.py
	python3 fetch_data.py

nest_dx7.txt: make_init.py param.txt data_noaa/gages.csv
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = base ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 1 Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__ nest_*.txt
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
