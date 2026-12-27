# ENCflow/examples/floodplain_forest/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      円柱の樹林あり(veg)と樹林なし(noveg)を格子 20 cm で計算する
#   make sens     感度のケース: C_D = 0.74・1.28、C_D·a を 5 倍、渦動粘性の係数 0.3、粗度を一様、格子 40 cm・10 cm
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_ji/ は残す)
# data_ji/ は Ji ら (2026) の実験の計測データ(extract_ji.py で公開のデータから作ったもの。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= veg noveg
SENS	= veg_cd074 veg_cd128 veg_cd5 veg_a03 veg_nuni veg_dx40 veg_dx10

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_dx20/z.txt

input_dx20/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $(RUNS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

sens: all
	@for c in $(SENS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

result_%/H9999.bil:
	@if [ "$*" = veg ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
