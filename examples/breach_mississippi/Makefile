# ENCflow/examples/breach_mississippi/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<ケース>/)・設定(param_<ケース>.txt)を作る
#   make run      仮想壁面の 3 ケース(掘れない地盤 fix・測量した洗掘 scour・流砂で動く地盤 mov)を計算する
#   make sens     解像堤防の 3 ケース(terr_*)と、破堤口の扱いを変えた仮想壁面の 3 ケース(f_br_flow = 0。*_f0)、砂の運び方と
#                 浮遊砂の式を変えた 1 ケース(wall_mov_es2)を計算する
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_millercity/ は残す)
# data_millercity/ は米国政府の公開データから作った格子と計測値(extract_data.py。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= wall_fix wall_scour wall_mov
SENS	= terr_fix terr_scour terr_mov wall_fix_f0 wall_scour_f0 wall_mov_f0 wall_mov_es2

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_wall_mov/z.txt

input_wall_mov/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から。
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

# 計算の時間は README の「実行方法」
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = wall_mov ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 1 Screen_$*.log

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
