# ENCflow/examples/breach_forest/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      家屋と水害防備林(veg)と家屋だけ(noveg)を格子 1 cm で計算する
#   make sens     感度のケース: C_D = 1.0、C_D·a を 2 倍、f_front_velocity = 1(樹林あり・なし)、格子 0.5 cm と移動限界水深 1e-5 m
#                 (どちらも 10 s まで。樹林あり・なし)と、家屋を空隙率で表す粗い格子 10・25 cm(家屋の抗力の係数は
#                 既定と 2 倍。樹林あり・なし)
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_shigeeda/ は残す)
# data_shigeeda/ は重枝ら (2002) の論文の図から読み取った計測の値(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= veg noveg
SENS	= veg_cd1 veg_x2 veg_fv1 noveg_fv1 veg_dx05 noveg_dx05 veg_dd5 noveg_dd5 \
	  veg_dx10 noveg_dx10 veg_dx25 noveg_dx25 veg_dx10_dg2 noveg_dx10_dg2 veg_dx25_dg2 noveg_dx25_dg2

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_dx1/z.txt

input_dx1/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

# -j で並べて計算できる(4 コアの計算機では OMP_NUM_THREADS=2 make -j2 run。README の「実行方法」)
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = veg ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
