# ENCflow/examples/okushiri_tsunami/Makefile
#   make          ../../bin/ の実行ファイルへのリンク、データの取得(NOAA と NTHMP の課題のリポジトリ。約 4.5 MB。要ネットワーク)、入力と設定を作る
#   make run      主な計算(base = 島の全体を 1 時間、valley = モナイの谷を 5.6 m の格子で 9 分)
#   make sens     格子・粗度・初期条件・時間刻みを変えた計算
#   make lab      モナイの谷の切り分け(../monai_valley の地形に、base の沖の波を入れる。base の後に行う)
#   make figs     図(日英)と比較の表(plot_results.py)
#   make clean    リンクと生成物を削除する(data_okushiri/ は残す)
# 主な計算は 4 スレッドで約 20 分。感度の計算は 1 スレッドずつ並べると速い: OMP_NUM_THREADS=1 make -j4 sens

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= base valley
SENS	= $(filter-out $(RUNS),$(shell python3 make_init.py list))

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: set_base/nest.txt

data_okushiri/iwanai.csv: | fetch_data.py
	python3 fetch_data.py

set_base/nest.txt: make_init.py param.txt data_okushiri/iwanai.csv
	python3 make_init.py

# 計算済み(result_<ケース>/a/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/a/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/a/H9999.bil)

lab: all result_base/a/H9999.bil
	$(MAKE) --no-print-directory -C ../monai_valley
	@$(MAKE) --no-print-directory result_lab/H9999.bil

result_lab/H9999.bil: valley_lab.py
	python3 valley_lab.py
	@echo "== set_lab/param.txt"; ./encflow set_lab/param.txt > Screen_lab.log 2>&1 || { tail -n 20 Screen_lab.log; exit 1; }; tail -n 1 Screen_lab.log

result_%/a/H9999.bil:
	@if [ "$*" = base ]; then p=param.txt; else p=set_$*/a.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 1 Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* set_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log

.PHONY: all links inputs run sens lab figs install clean
