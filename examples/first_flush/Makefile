# ENCflow/examples/first_flush/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      夕立(20 mm)の 13 ケース: 汚れの多い街区の場所・貯留槽の場所・屋根の雨の浸透を変える
#   make sens     雨の大きさと強さ、洗い出しの係数、時間刻みを変えた 12 ケース
#   make fine     格子を 3.33 m にした 2 ケース(格子の感度。ほかのケースの 30 倍ほどの計算量)
#   make figs     図(日英。plot_results.py)
#   make tables   数表(英語。plot_results.py tables)
#   make clean    リンクと生成物を削除する

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= shower_up_none shower_up_outlet shower_up_streets shower_up_dirty shower_up_streetsmax shower_up_dirtymax \
	  shower_down_none shower_down_dirtymax shower_even_none shower_even_streetsmax shower_even_dirtymax \
	  shower_up_none_roof shower_up_dirtymax_roof
SENS	= small_up_none small_up_dirtymax gentle_up_none gentle_up_dirtymax large_up_none large_up_dirtymax \
	  shower_up_none_k200 shower_up_dirtymax_k200 shower_up_none_k37 shower_up_dirtymax_k37 \
	  shower_up_none_dthalf shower_up_dirtymax_dthalf
FINE	= shower_up_none_dx333 shower_up_dirtymax_dx333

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

fine: all
	@$(MAKE) --no-print-directory $(foreach c,$(FINE),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = shower_up_outlet ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

tables:
	python3 plot_results.py tables

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens fine figs tables install clean
