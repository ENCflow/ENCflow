# ENCflow/examples/breach_flume/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<ケース>/)・設定(param_<ケース>.txt)を作る
#   make run      試験 38(動かない底)と 53(底も砂)を、解像堤防 2 通り(dem・terr)と仮想壁面(wall)で計算する(6 ケース)
#   make sens     ほかの 4 つの試験、破堤口の扱いを変えた仮想壁面(f_br_flow = 0)、堤防も削らせる計算(ero。格子 0.1 m)
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_rifai/ は残す)
# data_rifai/ は Rifai ら (2019) の実験の計測データ(extract_rifai.py で公開のデータから作ったもの。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= dem_38 dem_53 terr_38 terr_53 wall_38 wall_53
SENS	= ero_38 ero_53 terr_36 wall_36 terr_39 wall_39 terr_52 wall_52 terr_54 wall_54 \
	  wall_36_f0 wall_38_f0 wall_39_f0 wall_52_f0 wall_53_f0 wall_54_f0

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_wall_53/z.txt

input_wall_53/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

# 小さい格子なので、1 スレッドのケースを並べて計算するのが速い(README の「実行方法」)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = wall_53 ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 1 Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
