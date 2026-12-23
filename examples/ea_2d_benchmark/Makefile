# ENCflow/examples/ea_2d_benchmark/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、Test 1〜7 の全ケースの入力(input_<ケース>/)・設定(param_<ケース>.txt)を作る
#   make run      Test 1〜6(7 ケース)を計算する
#   make run7     Test 7(川と氾濫原。72 時間分)を計算する
#   make run8     Test 8A・8B(市街地)の公開データを取得し(fetch_test8.py。初回だけ。ネットワークが要る)、計算する
#   make sens     感度のケース(格子間隔、4 近傍、移流項の補間、局所慣性方程式、河道の移流項)を計算する
#   make refs     比べるための独立の 1 次元の解(refs.py)
#   make figs     図(日英。plot_results.py)。計算が終わったケースだけを描く
#   make tables   数表(英語。plot_results.py tables)
#   make clean    リンクと生成物を削除する(data_ea2013/ と、取得した data_test8/ は残す)
# 計算にかかる時間は README の「実行方法」。スレッド数は OMP_NUM_THREADS で指定する
# data_ea2013/ は英国環境庁の公開データと報告書の図から作ったデータ(extract_inputs.py。README の「データの出典と利用条件」)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
# t2 は param.txt そのもの
RUNS	= t1 t2 t3 t4 t5 t6a t6b
# _dx<m> は格子間隔、_4nb は 4 近傍の対照、_adv1 は 1 次精度の移流、_li は局所慣性方程式、_rivadv は河道の移流項あり
SENS	= t1_dx5 t2_dx10 t3_dx2p5 t3_adv1 t3_li t4_dx10 t4_dx10_4nb t4_dx10_li t5_4nb t5_li t6a_dx0p05 t6b_li t7_rivadv

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_t7/z.txt

input_t7/z.txt: make_init.py param.txt
	python3 make_init.py $(RUNS) t7 $(SENS)

# 2 つの記録から取るので、それぞれの最後のファイルを見る(あるものは取り直さない)
DATA8	= data_test8/manning.asc data_test8/pipe_inflow.csv
$(DATA8):
	python3 fetch_test8.py

input_t8b/z.txt: make_init.py param.txt $(DATA8)
	python3 make_init.py t8a t8b

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
run: all
	@$(MAKE) --no-print-directory $(foreach c,$(RUNS),result_$(c)/H9999.bil)

run7: all
	@$(MAKE) --no-print-directory result_t7/H9999.bil

run8: links input_t8b/z.txt
	@$(MAKE) --no-print-directory result_t8a/H9999.bil result_t8b/H9999.bil

sens: all
	@$(MAKE) --no-print-directory $(foreach c,$(SENS),result_$(c)/H9999.bil)

result_%/H9999.bil:
	@if [ "$*" = t2 ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

refs: result_refs/t7.csv

result_refs/t7.csv: refs.py
	python3 refs.py

figs: refs
	python3 plot_results.py
	python3 plot_results.py en

tables: refs
	python3 plot_results.py tables

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run run7 run8 sens refs figs tables install clean
