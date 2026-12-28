# ENCflow/examples/moored_ship/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input/)・設定(param_<ケース>.txt)を作る
#   make run      26 の実験を、綱の曲線 2 通り(設計・実測)で計算する(52 ケース)
#   make sens     横の抗力係数 1.6 倍(26 ケース)、抗力を流れに返す計算、時間刻み、綱が切れる計算
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_yoneyama/ は残す)
# make -j4 run のように書くと、4 ケースずつ並べて計算する(1 ケースは 1 スレッド)
# 船と係留索は、BMI の見本 ../../bmi/python/drift_ships.py が動かす(Python 3 と numpy)
# data_yoneyama/ は米山ら (2010) の報告書の表と図の値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
BMIDIR	= $(TOPDIR)/bmi
NUMBERS	= $(shell seq 1 26)
RUNS	= $(foreach c,design test,$(foreach n,$(NUMBERS),$(n)_$(c)))
SENS	= $(foreach n,$(NUMBERS),$(n)_design_cd16) 16_design_react 21_design_react 24_design_react 16_design_dt 16_design_break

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

input/written: make_init.py param.txt data_yoneyama/motion.csv
	python3 make_init.py
	@touch $@

# 計算済み(result_<ケース>/drift.csv がある)のケースは飛ばす。設定を変えたら make clean から
.DELETE_ON_ERROR:

run: $(foreach c,$(RUNS),result_$(c)/drift.csv)

sens: $(foreach c,$(SENS),result_$(c)/drift.csv)

$(BMIDIR)/libencflow_bmi.so:
	$(MAKE) -C $(BMIDIR)

result_%/drift.csv: | links inputs $(BMIDIR)/libencflow_bmi.so
	@echo "== param_$*.txt"
	@OMP_NUM_THREADS=1 python3 $(BMIDIR)/python/drift_ships.py param_$*.txt input/$*/ship.csv --fixed input/$*/pier.csv \
	    --lines input/$*/lines.csv $(if $(findstring _react,$*),--reaction) --csv $@ --tension result_$*/tension.csv --every $(if $(findstring _break,$*),0.05,0.25) \
	    > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
