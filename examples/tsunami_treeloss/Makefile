# ENCflow/examples/tsunami_treeloss/Makefile
#   make            ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/)・設定(param_<ケース>.txt)を作る
#   make -j4 run    木が失われる loss、失われない stand、林のない none、林床が掘れない loss_floor の 4 ケースを計算する
#   make -j4 sens   津波の高さ、根の強さと深さ、残る抵抗、林床の起伏、格子を変えたケースを計算する
#   make figs       図(日英)と数表(英語。plot_results.py)
#   make clean      リンクと生成物を削除する
# 1 ケースを NT 本のスレッドで動かし、-j の数だけ並べる(例: 8 コアなら make -j4 NT=2 sens)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
NT	= 1
RUNS	= loss stand none loss_floor
SENS	= $(shell python3 -c "import make_init; print(*make_init.SENS)")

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

# 計算済み(result_<ケース>/H9998.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9998.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: $(RUNS:%=result_%/H9998.bil)

sens: $(SENS:%=result_%/H9998.bil)

result_%/H9998.bil: | all
	@if [ "$*" = loss ]; then p=param.txt; else p=param_$*.txt; fi; \
	    OMP_NUM_THREADS=$(NT) ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; \
	    echo "$$p: `tail -n 1 Screen_$*.log`"

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
