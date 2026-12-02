# ENCflow/examples/snowmelt_frost/Makefile
#   make              ../../bin/ の実行ファイルへのリンクと入力(data/。gen_case.py)を作る
#   make -j4 run      7 の計算を回す(4 並列で 7 分ほど、1 並列で 25 分ほど)
#                       段階 A(融雪期 60 日): spring_unfrozen・spring_frozen・spring_frozen_snow・spring_frozen_dry
#                       段階 B(冬から春 200 日): winter_early_snow・winter_late_snow・winter_nofrost
#   make clean
TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
CASES	= winter_early_snow winter_late_snow winter_nofrost spring_unfrozen spring_frozen spring_frozen_snow \
	  spring_frozen_dry

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: data/z.txt

data/z.txt: gen_case.py
	python3 gen_case.py

run: $(addprefix result_,$(addsuffix /done,$(CASES)))

$(addprefix result_,$(addsuffix /done,$(CASES))): result_%/done: | all
	rm -rf result_$*
	OMP_NUM_THREADS=1 ./encflow param_$*.txt > Screen_$*.log 2>&1
	touch $@
	@echo "done $*"

clean:
	rm -rf data result_*
	rm -f encflow encflow_mpi a.out Screen*.log

.PHONY: all links inputs run clean
