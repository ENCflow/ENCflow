# ENCflow/examples/tsunami_mangrove/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      樹林の 3 つの配置(なし・4 列・8 列)× 3 つの波(ERF1〜ERF3)の 9 ケースを格子 5 cm で計算する
#   make sens     感度のケース: 樹林の C_D·a を 1/2・2 倍、根の前面の面積の下限の見積もり、棚の高さ 1.00 m、格子 10 cm、
#                 壁の角の規則(f_opening_dynamic = 4)
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_tomiczek/ は残す)
# data_tomiczek/ は Tomiczek ら (2020) の実験の計測データ(extract_tomiczek.py で公開のデータから作ったもの。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= m0_erf1 m4_erf1 m8_erf1 m0_erf2 m4_erf2 m8_erf2 m0_erf3 m4_erf3 m8_erf3
SENS	= m4_erf2_cd05 m4_erf2_cd2 m8_erf2_cd05 m8_erf2_cd2 m8_erf2_vert m0_erf2_zp100 m8_erf2_zp100 \
	  m0_erf2_dx10 m8_erf2_dx10 m0_erf2_corner m4_erf2_corner m8_erf2_corner

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_dx5/z.txt

input_dx5/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $(RUNS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

sens: all
	@for c in $(SENS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

result_%/H9999.bil:
	@if [ "$*" = m8_erf2 ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
