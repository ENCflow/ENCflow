# ENCflow/examples/debris_dam/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力・設定・依存関係(make_init.py)を作る
#   make run      全ケースを計算する(後半のケースは、再開の元の前半のケースが済んでから。make -j4 run で 4 本並べる)
#   make form     前半(天然ダムの形成と湛水。formation.md)のケースだけを計算する
#   make breach   後半(越流・決壊・下流の洪水。breach.md)のケースを計算する(元の前半のケースも計算する)
#   make figs     図を描く(plot_results.py と plot_chain.py を、日本語と英語(引数 en)で)
#   make clean    リンクと生成物を削除する

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: deps.mk

deps.mk: make_init.py param.txt
	python3 make_init.py

-include deps.mk

# 計算済み(result_<ケース>/Z9998.bil がある)のケースは飛ばす。設定を変えたら make clean から
# Z9998.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@$(MAKE) --no-print-directory $(foreach c,$(CASES_ALL),result_$(c)/Z9998.bil)

form: all
	@$(MAKE) --no-print-directory $(foreach c,$(CASES_FORM),result_$(c)/Z9998.bil)

breach: all
	@$(MAKE) --no-print-directory $(foreach c,$(CASES_BREACH),result_$(c)/Z9998.bil)

# 後半のケースは、再開の元のケースの保存(save_<元>/)を読む(依存関係は deps.mk)。自分も保存するケース
# (COPY_<ケース> がある)は、元の保存を上書きしないように、save_<元>/ を save_<ケース>/ に写してから始める
result_%/Z9998.bil:
	@if [ "$*" = base ]; then p=param.txt; else p=param_$*.txt; fi; \
	    if [ -n "$(COPY_$*)" ]; then rm -rf save_$*; cp -r save_$(COPY_$*) save_$*; fi; \
	    echo "--- $*"; ./encflow $$p > Screen_$*.log 2>&1 || { echo "FAIL: $* (Screen_$*.log)"; exit 1; }

figs:
	python3 plot_results.py
	python3 plot_results.py en
	python3 plot_chain.py
	python3 plot_chain.py en

install: all

clean:
	rm -rf result_* data_* save_*
	rm -f encflow encflow_mpi a.out Screen_*.log param_*.txt deps.mk

.PHONY: all links inputs run form breach figs install clean
