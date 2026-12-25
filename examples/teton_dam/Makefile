# ENCflow/examples/teton_dam/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、入力(input_*/)・設定(param_<ケース>_<段>.txt)を作る
#   make run      基本のケース(base。200 m 格子)。1 スレッドで約 36 分(ほかの 3 ケースと並べたとき)
#   make sens     設定を変えた 8 ケース(README の表 4)。1 スレッドで 1 ケース 26〜33 分(4 ケースずつ並べたとき)
#   make fine     格子を 100 m にしたケース。4 スレッドで約 1.4 時間
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(terrain/・data_usgs/・data_hec/ は残す)
# 地形の表 terrain/ は同梱している。作り直すのは fetch_terrain.py(要ネットワーク。README の「データの出典と利用条件」)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
SENS	= $(filter-out base fine,$(shell python3 make_init.py list))

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_200m/record.txt

input_200m/record.txt: make_init.py param.txt $(wildcard terrain/* data_usgs/* data_hec/*)
	python3 make_init.py

# 計算済み(result_<ケース>_after/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# -j で並べて計算できる(4 コアの計算機では OMP_NUM_THREADS=1 make -j4 sens)
run: all
	@$(MAKE) --no-print-directory result_base_after/H9999.bil

fine: all
	@$(MAKE) --no-print-directory result_fine_after/H9999.bil

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)_after/H9999.bil)

# 1 つのケース: 助走 → 決壊から 11 時間 → 続き。段の間は save_<ケース>/ の保存した状態でつなぐ
# (異常終了した計算も H9999.bil を書くので、失敗したら消して「計算済み」とみなさない)
.DELETE_ON_ERROR:
result_%_after/H9999.bil:
	@for s in warm flood after; do \
	    echo "== $* $$s"; ./encflow param_$*_$$s.txt > Screen_$*_$$s.log 2>&1 || { tail -n 20 Screen_$*_$$s.log; exit 1; }; \
	done; tail -n 1 Screen_$*_after.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf input_* result_* save_* work __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*_*.txt

.PHONY: all links inputs run fine sens figs install clean
