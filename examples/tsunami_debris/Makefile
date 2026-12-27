# ENCflow/examples/tsunami_debris/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      箱 1・4・9 個と、箱 4 個 + 固定の箱の 4 ケースを格子 10 cm で計算する
#   make sens     感度のケース: 格子 20 cm・5 cm、段波の先端の設定、粗度、沖の水位の換算の係数、奥の砕石の代わりの壁、瓦礫の設定
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_rueben/ は残す)
# data_rueben/ は Rueben ら (2014) の実験の計測データ(extract_rueben.py で公開のデータから作ったもの。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= box4 box1 box9 box4f
SENS	= box4_dx20 box4_front box4_n012 box4_wave95 box4_wave105 box4_wall box4_crit10 box4_nofloat box4_slowstop \
	  box4_dx5

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_dx10/z.txt

input_dx10/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $(RUNS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

sens: all
	@for c in $(SENS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

result_%/H9999.bil:
	@if [ "$*" = box4 ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
