# ENCflow/examples/runoff_contrast/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、5 ケースの入力と設定(make_init.py)を作る
#   make run      5 ケースを順に計算する
#   make -j 4 run OMP_NUM_THREADS=1
#                 -j を付けると、ケースを並べて計算する(所要時間は README.md)
#   make figs     図と数表を描く(python3 plot_results.py と python3 plot_results.py en)
#   make clean    リンクと生成物を削除する

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
CASES	= forest bare town aquifer gentle

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: data/rn_town.txt

data/rn_town.txt: make_init.py param.txt ../source_area/make_catchment.py
	rm -rf data
	python3 make_init.py

# 計算は別の make に渡す(-j を付けても、リンクと入力ができてから始まる)。計算済み(result_<ケース>/H0096.bil が
# ある)のケースは飛ばす。設定を変えたら make clean から
.DELETE_ON_ERROR:

run: all
	@$(MAKE) --no-print-directory $(foreach c,$(CASES),result_$(c)/H0096.bil)

# tee を通すと計算の失敗が make に伝わらないので、正常に終わったときの行が記録にあることを確かめる
result_%/H0096.bil:
	@if [ "$*" = forest ]; then p=param.txt; else p=param_$*.txt; fi; \
	    ./encflow $$p | tee Screen_$*.log; grep -q "terminated normally" Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* data __pycache__
	rm -f encflow encflow_mpi a.out Screen_*.log param_*.txt

.PHONY: all links inputs run figs install clean
