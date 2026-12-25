# ENCflow/examples/delaware_tide/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<ケース>/)・設定(param_<ケース>.txt)を作る
#   make run      7 分潮で 32 日の計算: 粗度の 3 ケース(base = 0.025、n020、n030)、エッジ水深をそろえるケース(hcap)と、そこから
#                 干潟と湿地を外したケース(hcap_noflat)
#   make sens     感度のケース(M2・M4・M6 だけの潮位で 6 日。エッジ水深・区間ごとの粗度・湿地の粗度・干潟・運河・川の流量)
#   make fine     感度のケースのうち、格子 100 m のもの(ほかの感度のケースの 7 倍の計算量)
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make scan     1 次元の計算の表と、観測の潮から求めた橋の流量・粗度(英語。model_1d.py。ENCflow の結果は使わない)
#   make clean    リンクと生成物を削除する(data_noaa/ は残す)
# data_noaa/ は NOAA と USGS の公開データ(README。取り直すのは fetch_noaa.py)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= base n020 n030 hcap hcap_noflat
SENS	= m2 m2_hcap m2_reach m2_marsh m2_noflat m2_canal m2_qhalf m2_qdouble
FINE	= m2_dx100

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_m2/record.txt

input_m2/record.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# 1 スレッドのケースを並べると速い(4 コアの計算機では OMP_NUM_THREADS=1 make -j4 run)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

fine: all
	@$(MAKE) --no-print-directory $(foreach c,$(FINE),result_$(c)/H9999.bil)

# 途中で止まった計算も H9999.bil を書くので、失敗したら消す
.DELETE_ON_ERROR:

result_%/H9999.bil:
	@if [ "$*" = base ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

scan:
	python3 model_1d.py

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens fine figs scan install clean
