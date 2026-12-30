# ENCflow/examples/drifting_ships/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input/)・設定(param_<ケース>.txt)を作る
#   make run      船の計算 6 ケース(実験と同じ 9 隻 × 120 回、図-4 の出発点、3 か所に 1 隻ずつ × 200 回)と、瓦礫モデル 12 ケース、
#                 行き先の確率の地図 2 ケース(ENCflow だけで計算する)
#   make sens     力の式と係数(1 回の計算に 6 通り)、格子 8 cm・2 cm、造波板の周期 20 秒(8 ケース。格子 2 cm は時間がかかる)
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_heo/ は残す)
# make -j4 run のように書くと、4 ケースずつ並べて計算する。1 ケースのスレッドの数は、OMP_NUM_THREADS(既定 1)で変えられる
# 船は、BMI の見本 ../../bmi/python/drift_ships.py が動かす(Python 3 と numpy)
# data_heo/ は許ら (2015) の論文の表と図の値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
BMIDIR	= $(TOPDIR)/bmi
SHIPS	= $(foreach w,fleet start place,1_$(w) 2_$(w))
DEBRIS	= $(foreach k,A B C A_start B_start C_start,1_debris$(k) 2_debris$(k))
DRIFTERS	= 1_drifters 2_drifters
SENS	= $(foreach w,force ships_dx8 ships_t20 ships_dx2,1_$(w) 2_$(w))
OMP_NUM_THREADS	?= 1
export OMP_NUM_THREADS

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input/written

input/written: make_init.py param.txt data_heo/ships.csv data_heo/tracks.csv
	python3 make_init.py
	@touch $@

# 計算済み(result_<ケース>/drift.csv・result_<ケース>/done がある)のケースは飛ばす。設定を変えたら make clean から
.DELETE_ON_ERROR:

run: $(foreach c,$(SHIPS),result_$(c)/drift.csv) $(foreach c,$(DEBRIS) $(DRIFTERS),result_$(c)/done)

sens: $(foreach c,$(SENS),result_$(c)/drift.csv)

$(BMIDIR)/libencflow_bmi.so:
	$(MAKE) -C $(BMIDIR)

result_%/drift.csv: | links inputs $(BMIDIR)/libencflow_bmi.so
	@echo "== param_$*.txt"
	@python3 $(BMIDIR)/python/drift_ships.py param_$*.txt input/$*/ships.csv --fixed input/$*/walls.csv \
	    $(if $(findstring _place,$*),--trials 200 --map result_$*/drift) --csv $@ --every 0.5 \
	    > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }

result_%/done: | links inputs
	@echo "== param_$*.txt"
	@./encflow param_$*.txt > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }
	@touch $@

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
