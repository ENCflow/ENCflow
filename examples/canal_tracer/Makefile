# ENCflow/examples/canal_tracer/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<格子と区間>/)・設定(param_<ケース>.txt)を作る
#   make run      試験 8(t8)と試験 9(t9)、岸からの流入(bank)、流れの方向の分散を入れない試験 8(t8_nodisp)を、投入の断面
#                 から 5.5 km 先まで計算する
#   make sens     感度: 岸の粗度(flat。5.5 km 先まで)と、2.7 km 先までの短い区間で横断の混合・輸送のスキーム・格子の幅を
#                 変えたもの、細かい格子で分散を入れないもの、物質を水の計算の流量のまま運ぶもの(名前が _flux0 で終わる
#                 2 ケース。5.5 km 先まで)の 15 ケース
#   make figs     図(日英。plot_results.py)
#   make tables   数表(英語。plot_results.py tables。約 2 分)
#   make clean    リンクと生成物を削除する(data_godfrey1970/ は残す)
# data_godfrey1970/ は USGS の報告書(Godfrey・Frederick 1963・1970)の表から写した計測の値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= t8 t9 bank t8_nodisp
SENS	= flat short mix0 mix06 upwind noadv dx2 dx8 dy1 dy4 fine dy1_nodisp fine_nodisp t8_flux0 t8_nodisp_flux0

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_dx4dy2/z.txt

input_dx4dy2/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = t8 ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

tables:
	python3 plot_results.py tables

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs tables install clean
