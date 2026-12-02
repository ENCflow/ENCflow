# ENCflow/examples/freshlens_lab/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと入力(data/。gen_case.py)を作る
#   make run      5 ケースを順に計算する(1 スレッドで計 3 分ほど)
#                   lab・lab_n38・lab_n46・lab_r1030(降雨 68 mm/h・4.5 時間)と steady(6.8 mm/h・600 時間)
#   make clean
TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
CASES	= lab lab_n38 lab_n46 lab_r1030 steady

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: data/sw_tank.txt

data/sw_tank.txt: gen_case.py
	python3 gen_case.py

run: all
	@for c in $(CASES); do OMP_NUM_THREADS=1 ./encflow param_$$c.txt > Screen_$$c.log 2>&1 && echo "done $$c"; done

clean:
	rm -rf data $(addprefix result_,$(CASES))
	rm -f encflow encflow_mpi a.out Screen*.log

.PHONY: all links inputs run clean
