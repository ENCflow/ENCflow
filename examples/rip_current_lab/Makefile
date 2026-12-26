# ENCflow/examples/rip_current_lab/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、地形・全ケースの設定(make_init.py)を作る
#   make run      15 ケースを順に計算する(試験 B・C・D・E・G の双方向の結合と片方向の結合 <試験>_1w、試験 C の感度 C_1w_*)
#   make run_1w   片方向の結合の 10 ケースだけを計算する(双方向の結合は 1 スレッドで 1 ケース 1 時間余りかかる)
#   make figs     図を描く(python3 plot_results.py と python3 plot_results.py en)
#   make clean    リンクと生成物を削除する
#   計測値(data_haller2002/)は論文の PDF から extract_figs.py で作り直せる(README の「データの出典と利用条件」)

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

inputs: data/z_lab.txt

data/z_lab.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/E9998.bil がある)のケースは飛ばす。設定を変えたら make clean から
# E9998.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $$(python3 make_init.py list); do $(MAKE) --no-print-directory result_$$c/E9998.bil || exit 1; done

run_1w: all
	@for c in $$(python3 make_init.py list | tr ' ' '\n' | grep _1w); do $(MAKE) --no-print-directory result_$$c/E9998.bil || exit 1; done

# tee を通すと計算の失敗が make に伝わらないので、正常に終わったときの行が記録にあることを確かめる
result_%/E9998.bil:
	@if [ "$*" = B ]; then p=param.txt; else p=param_$*.txt; fi; \
	    ./encflow $$p | tee Screen_$*.log; grep -q "terminated normally" Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* data
	rm -f encflow encflow_mpi a.out Screen_*.log param_*.txt

.PHONY: all links inputs run run_1w figs install clean
