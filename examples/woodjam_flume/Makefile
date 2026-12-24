# ENCflow/examples/woodjam_flume/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全部の計算の入力・設定(runs/<組>/<計算>/)を作る
#   make run      全部の組を計算する(4 コアで make -j4 run)
#   make fit      1 つの組だけを計算する(def・phi・cd・fit・fine・grid・nat。組の意味は make_init.py と README)
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_eth/ は残す)
# data_eth/ は ETH Zurich の水路実験の値(公開された表から写したものと、学位論文の図から読み取ったもの。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
SETS	= def phi cd fit fine grid nat

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: runs/fit/A08/param.txt

runs/fit/A08/param.txt: make_init.py param.txt data_eth/tests.csv data_eth/natural.csv
	python3 make_init.py

# 計算済み(done がある)の計算は飛ばす。設定を変えたら make clean から。
# 1 つの計算はセルの数が少ないので 1 スレッドで動かし、-j で並べる
run: all
	@$(MAKE) --no-print-directory $(foreach s,$(SETS),only-$(s))

$(SETS): all
	@$(MAKE) --no-print-directory only-$@

only-%:
	@$(MAKE) --no-print-directory $(patsubst %/param.txt,%/done,$(wildcard runs/$*/*/param.txt))

runs/%/done:
	@OMP_NUM_THREADS=1 ./encflow runs/$*/param.txt > runs/$*/screen.log 2>&1 || { tail -n 20 runs/$*/screen.log; exit 1; }; \
	    echo "runs/$*: $$(tail -n 1 runs/$*/screen.log)"; touch $@

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf runs result __pycache__
	rm -f encflow encflow_mpi

.PHONY: all links inputs run figs install clean $(SETS)
