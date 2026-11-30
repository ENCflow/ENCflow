# ENCflow/examples/freshlens_island/Makefile
#   make              ../../bin/ の実行ファイルへのリンクと入力(data/。gen_case.py)を作る
#   make -j4 run      11 の計算を回す(依存のない計算は並列に。4 並列で 40 分ほど、1 並列で 2 時間半ほど)
#                       tarama・tarama_thick・tarama_thin(多良間島に似せた島と観測の比較)
#                       tarama → cliff_050・cliff_100(崖の海岸の島の海面上昇。保存状態から分岐)
#                       shallow_000 → shallow_050・shallow_100(不透水の基盤が浅い島。保存状態から分岐)
#                       low_000・low_050・low_100(低い島。海面ごとに全層塩水から)
#                     分岐は、元の計算の保存状態を分岐の名前の保存先へ写してから計算する(保存先と読込元は
#                     同じディレクトリなので、元の保存状態を分岐の再保存で上書きしないため)
#   make clean
TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
SPINUP	= tarama tarama_thick tarama_thin shallow_000 low_000 low_050 low_100
BRANCH	= cliff_050 cliff_100 shallow_050 shallow_100
CASES	= $(SPINUP) $(BRANCH)

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: data/z_cliff_000.txt

data/z_cliff_000.txt: gen_case.py
	python3 gen_case.py

run: $(addprefix result_,$(addsuffix /done,$(CASES)))

# 全層塩水からの計算(終了時に save_<名前> へ保存する計算もある)
$(addprefix result_,$(addsuffix /done,$(SPINUP))): result_%/done: | all
	rm -rf result_$* save_$*
	OMP_NUM_THREADS=1 ./encflow param_$*.txt > Screen_$*.log 2>&1
	touch $@
	@echo "done $*"

# 保存状態からの分岐(元の保存状態を写してから計算する)
result_cliff_%/done: result_tarama/done
	rm -rf result_cliff_$* save_cliff_$* && cp -r save_tarama save_cliff_$*
	OMP_NUM_THREADS=1 ./encflow param_cliff_$*.txt > Screen_cliff_$*.log 2>&1
	touch $@
	@echo "done cliff_$*"

result_shallow_050/done result_shallow_100/done: result_shallow_%/done: result_shallow_000/done
	rm -rf result_shallow_$* save_shallow_$* && cp -r save_shallow_000 save_shallow_$*
	OMP_NUM_THREADS=1 ./encflow param_shallow_$*.txt > Screen_shallow_$*.log 2>&1
	touch $@
	@echo "done shallow_$*"

clean:
	rm -rf data result_* save_*
	rm -f encflow encflow_mpi a.out Screen*.log

.PHONY: all links inputs run clean
