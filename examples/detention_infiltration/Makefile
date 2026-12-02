# ENCflow/examples/detention_infiltration/Makefile
#   make        ../../bin/ の実行ファイルへのリンクと、入力(data/)・寸法を決める前のケースの設定(runs/)を作る
#   make run    29 ケースを計算する(先に 15 ケース、その結果で調整池の大きさを決めて残りの 14 ケース。
#               1 ケース 1 スレッドで NP ケースずつ。計算済みのケースは飛ばす)
#   make figs   図(figs/ と en/figs/)を描き、数表を書く
#   make clean  リンクと生成物(data/・runs/)を削除する
# 並列数は NP(既定 4): make run NP=2

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
NP	?= 4

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ]; then $(MAKE) -C $(SRCDIR) install; fi
	@mkdir -p runs
	@ln -sf $(BINDIR)/encflow encflow
	@ln -sf ../$(BINDIR)/encflow runs/encflow

inputs: runs/cases_first.txt

runs/cases_first.txt: make_inputs.py
	python3 make_inputs.py

run: all
	./run_cases.sh $(NP)

figs:
	python3 plot_results.py
	python3 plot_results.py en > /dev/null

install: all

clean:
	rm -rf runs data __pycache__
	rm -f encflow

.PHONY: all links inputs run figs install clean
