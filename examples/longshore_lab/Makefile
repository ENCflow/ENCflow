# ENCflow/examples/longshore_lab/Makefile
#   make            ../../bin/ の実行ファイルへのリンクと、地形・全ケースの設定(make_init.py)を作る
#   make run        全ケースを順に計算する(帯の計算、水槽全体の計算)
#   make run_beach  岸沿いに一様な海浜(帯)のケースだけを計算する(水槽全体は 1 スレッドで 1 ケース 40 分ほどかかる)
#   make figs       図を描く(python3 plot_results.py と python3 plot_results.py en)
#   make clean      リンクと生成物を削除する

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

inputs: data/z_beach.txt

data/z_beach.txt: make_init.py param.txt data_hamilton2001/pumps.csv
	python3 make_init.py

# 計算済み(result_<ケース>/E9998.bil がある)のケースは飛ばす。設定を変えたら make clean から
# E9998.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $$(python3 make_init.py list); do $(MAKE) --no-print-directory result_$$c/E9998.bil || exit 1; done

run_beach: all
	@for c in $$(python3 make_init.py list beach); do $(MAKE) --no-print-directory result_$$c/E9998.bil || exit 1; done

# tee を通すと計算の失敗が make に伝わらないので、正常に終わったときの行が記録にあることを確かめる
result_%/E9998.bil:
	@if [ "$*" = 8E ]; then p=param.txt; else p=param_$*.txt; fi; \
	    ./encflow $$p | tee Screen_$*.log; grep -q "terminated normally" Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* data
	rm -f encflow encflow_mpi a.out Screen_*.log param_*.txt

.PHONY: all links inputs run run_beach figs install clean
