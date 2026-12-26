# ENCflow/examples/underground_mall/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、入力・全ケースの設定(gen_data.py)を作る
#   make run      Δx = 2 m の 7 ケースを計算する(基本ケースは 4 スレッドで 6 分ほど)
#   make fine     Δx = 1 m の基本ケースを計算する(格子による違いの確認。4 スレッドで 45 分ほど)
#   make figs     図を描く(python3 plot_results.py と python3 plot_results.py en)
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

inputs: data_2m/z.txt

data_2m/z.txt: gen_data.py param.txt
	python3 gen_data.py

# 計算済み(result_<case>/H9999.txt がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.txt は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $$(python3 gen_data.py list); do $(MAKE) --no-print-directory result_$$c/H9999.txt || exit 1; done

fine: all
	@for c in $$(python3 gen_data.py fine); do $(MAKE) --no-print-directory result_$$c/H9999.txt || exit 1; done

# tee を通すと計算の失敗が make に伝わらないので、正常に終わったときの行が記録にあることを確かめる
result_%/H9999.txt:
	@if [ "$*" = base ]; then p=param.txt; else p=param_$*.txt; fi; \
	    ./encflow $$p | tee Screen_$*.log; grep -q "terminated normally" Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* data_2m data_1m __pycache__
	rm -f encflow encflow_mpi a.out Screen_*.log run_all.log param_*.txt

.PHONY: all links inputs run fine figs install clean
