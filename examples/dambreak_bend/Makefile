# ENCflow/examples/dambreak_bend/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      直角に曲がる水路(bend)と、比べるための直線の水路(straight)を計算する
#   make sens     感度のケース: 段を越える流れと前縁の設定を既定の 0 に戻す、格子(水路の幅 3・6・12・48 セル)、水路を格子の
#                 軸から 30° 回す、側壁の摩擦をセルの粗度で表す、拡散項を入れる、初めの水面 0.20 m
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_soares2002/ は残す)
# data_soares2002/ は Soares Frazão & Zech (2002) の論文の図から読み取った計測の値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= bend straight
SENS	= bend_ov0 bend_fv0 bend_n3 bend_n6 bend_n12 bend_n48 bend_r30 bend_wall bend_nu bend_h20

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_n24/z.txt

input_n24/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

# -j で並べて計算できる(4 コアの計算機では OMP_NUM_THREADS=1 make -j4 sens。README の「実行方法」)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = bend ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
