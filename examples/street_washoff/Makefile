# ENCflow/examples/street_washoff/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      3 つの雨(30・50・80 mm/h)について、流れだけ(tr)、土砂 5 種の雨滴型の洗い出し(d1〜d5)、2 成分の
#                 速い成分(fast)、D5 の 2 成分の 1 回の計算(d5two)、せん断型(shear)を格子 10 cm で計算する(27 ケース)
#   make sens     感度のケース(50 mm/h): 巻き上げと沈降の釣り合い、格子 5 cm、粗度、初期損失、速い成分の係数(15 ケース)
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_naves2020/ は残す)
# data_naves2020/ は Naves ら (2019) の公開データから extract_naves2020.py で作った計測の値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RAINS	= 30 50 80
SERIES	= tr d1 d2 d3 d4 d5 fast d5two shear
RUNS	= $(foreach r,$(RAINS),$(foreach s,$(SERIES),$(s)_$(r)))
SENS	= tr_50_dx5 d1_50_dx5 d4_50_dx5 fast_50_dx5 settle_50 tr_50_n12 d1_50_n12 tr_50_n20 d1_50_n20 \
	  tr_50_il0 d1_50_il0 tr_50_il15 d1_50_il15 fast_50_k250 fast_50_k1000

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_dx10/z.txt

input_dx10/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

# 1 ケースは小さいので、1 スレッドのケースを並べると速い(4 コアの計算機では OMP_NUM_THREADS=1 make -j4 run)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = d1_50 ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
