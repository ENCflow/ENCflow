# ENCflow/examples/estuary_compound/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力と設定(make_init.py)を作る
#   make run      本体の 10 ケースを順に計算する(高潮・洪水・高波の 6 ケースと、津波の 4 ケース)
#   make check    確認の 6 ケースを計算する(波を解き直す間隔・混合なし・流れが波を変えない・津波の先頭の粘性なし・
#                 格子 20 m)
#   make figs     図と数表を描く(python3 plot_results.py と python3 plot_results.py en)
#   make clean    リンクと生成物を削除する

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: data/z_storm_dx10.txt

data/z_storm_dx10.txt: make_init.py param.txt param_ts_all.txt
	rm -rf data
	python3 make_init.py

# 計算済み(result_<ケース>/E9998.bil がある)のケースは飛ばす。設定を変えたら make clean から
# E9998.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $$(python3 make_init.py list); do $(MAKE) --no-print-directory result_$$c/E9998.bil || exit 1; done

check: all
	@for c in $$(python3 make_init.py check); do $(MAKE) --no-print-directory result_$$c/E9998.bil || exit 1; done

# tee を通すと計算の失敗が make に伝わらないので、正常に終わったときの行が記録にあることを確かめる
result_%/E9998.bil:
	@if [ "$*" = all ]; then p=param.txt; else p=param_$*.txt; fi; \
	    ./encflow $$p | tee Screen_$*.log; grep -q "terminated normally" Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

# param_ts_all.txt は雛形なので残す
clean:
	rm -rf result_* data __pycache__
	rm -f encflow encflow_mpi a.out Screen_*.log
	find . -maxdepth 1 -name 'param_*.txt' ! -name param_ts_all.txt -delete

.PHONY: all links inputs run check figs install clean
