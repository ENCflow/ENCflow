# ENCflow/examples/tidal_aquifer/Makefile
#   make              ../../bin/ の実行ファイルへのリンクと入力(data/。gen_case.py)を作る
#   make -j4 run      10 の計算を回す(依存のない計算は並列に。4 並列で 20 分ほど、1 並列で 1 時間ほど。
#                     いちばん長い 10 年の 3 本から先に始める)
#                       natural → natural_tide(止水壁のない帯水層の塩水くさびと潮汐応答)
#                       dam → dam_wet・dam_dry(止水壁のある帯水層と、越流している・していない期間の潮汐応答)
#                       plan_intact・plan_gap(平面の健全な壁と一部が欠けた壁)
#                       salinized_nodam・salinized_dam・salinized_dam_nosill(塩水化した帯水層に壁を造った場合)
#                     分岐は、元の計算の保存状態を分岐の名前の保存先へ写してから計算する(保存先と読込元は
#                     同じディレクトリなので、元の保存状態を分岐の再保存で上書きしないため)
#   make clean
TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
BASE	= salinized_nodam salinized_dam salinized_dam_nosill natural dam plan_intact plan_gap
BRANCH	= natural_tide dam_wet dam_dry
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

inputs: data/sec_z.txt

data/sec_z.txt: gen_case.py
	python3 gen_case.py

run: $(addprefix result_,$(addsuffix /done,$(CASES)))

# 初めから計算する(natural・dam は終了時に save_<名前> へ保存する)
$(addprefix result_,$(addsuffix /done,$(BASE))): result_%/done: | all
	rm -rf result_$* save_$*
	OMP_NUM_THREADS=1 ./encflow param_$*.txt > Screen_$*.log 2>&1
	touch $@
	@echo "done $*"

# 保存状態からの分岐(元の保存状態を写してから計算する)
result_natural_tide/done: result_natural/done
	rm -rf result_natural_tide save_natural_tide && cp -r save_natural save_natural_tide
	OMP_NUM_THREADS=1 ./encflow param_natural_tide.txt > Screen_natural_tide.log 2>&1
	touch $@
	@echo "done natural_tide"

result_dam_wet/done result_dam_dry/done: result_dam_%/done: result_dam/done
	rm -rf result_dam_$* save_dam_$* && cp -r save_dam save_dam_$*
	OMP_NUM_THREADS=1 ./encflow param_dam_$*.txt > Screen_dam_$*.log 2>&1
	touch $@
	@echo "done dam_$*"

clean:
	rm -rf data result_* save_*
	rm -f encflow encflow_mpi a.out Screen*.log

.PHONY: all links inputs run clean
