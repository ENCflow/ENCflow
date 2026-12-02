# ENCflow/examples/river_bank_storage/Makefile
#   make              ../../bin/ の実行ファイルへのリンクと入力(data/。gen_case.py)を作る
#   make -j4 run      11 の計算を回す(4 並列で 4 分ほど、1 並列で 15 分ほど)
#                       gravel_1d・gravel_30d・sand_1d・sand_30d(洪水の長さと地盤)
#                       spinup → gravel_1d_clog・sand_1d_clog(平衡の状態から始める、目詰まりした河岸)
#                       gravel_30d_narrow・gravel_30d_narrow_fine(狭い谷と、その格子を半分にしたもの)
#                       gravel_30d_pump・gravel_pump_noflood(洪水の後の揚水と、洪水なしの揚水)
#                     目詰まりの計算は、spinup の保存状態を計算の名前の保存先へ写してから計算する(保存先と
#                     読込元は同じディレクトリなので、元の保存状態を分岐の再保存で上書きしないため)
#   make clean
TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
BASE	= gravel_30d_narrow_fine gravel_30d_pump gravel_pump_noflood gravel_30d sand_30d gravel_1d sand_1d \
	  gravel_30d_narrow spinup
BRANCH	= gravel_1d_clog sand_1d_clog
CASES	= $(BASE) $(BRANCH)

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: data/stage_1d.txt

data/stage_1d.txt: gen_case.py
	python3 gen_case.py

run: $(addprefix result_,$(addsuffix /done,$(CASES)))

# 初めから計算する(spinup は終了時に save_spinup へ保存する)
$(addprefix result_,$(addsuffix /done,$(BASE))): result_%/done: | all
	rm -rf result_$* save_$*
	OMP_NUM_THREADS=1 ./encflow param_$*.txt > Screen_$*.log 2>&1
	touch $@
	@echo "done $*"

# spinup の保存状態から始める(保存状態を写してから計算する)
$(addprefix result_,$(addsuffix /done,$(BRANCH))): result_%/done: result_spinup/done
	rm -rf result_$* save_$* && cp -r save_spinup save_$*
	OMP_NUM_THREADS=1 ./encflow param_$*.txt > Screen_$*.log 2>&1
	touch $@
	@echo "done $*"

clean:
	rm -rf data result_* save_*
	rm -f encflow encflow_mpi a.out Screen*.log

.PHONY: all links inputs run clean
