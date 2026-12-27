# ENCflow/examples/sediment_bypass/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、入力・設定(make_init.py)を作る
#   make run      4 ケースを計算する(計算済みのケースは飛ばす。make -j2 run で 2 本並べる)
#   make corner   bypass_flood に壁の角の規則(f_opening_dynamic = 4)を足したケースを計算する(README の「幅 1 セルの呑口」)
#   make figs     図を描き、数表を出す(python3 plot_results.py と python3 plot_results.py en)
#   make clean    リンクと生成物を削除する

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
CASES	= bypass nobypass bypass_flood nobypass_flood

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ]; then $(MAKE) -C $(SRCDIR) install; fi
	@ln -sf $(BINDIR)/encflow encflow

inputs: param_nobypass.txt

param_nobypass.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/Z9998.bil がある)のケースは飛ばす。設定を変えたら make clean から
# Z9998.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@$(MAKE) --no-print-directory $(foreach c,$(CASES),result_$(c)/Z9998.bil)

corner: all
	@$(MAKE) --no-print-directory result_bypass_flood_corner/Z9998.bil

result_%/Z9998.bil:
	@if [ "$*" = bypass ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "--- $*"; ./encflow $$p > Screen_$*.log 2>&1 || { echo "FAIL: $* (Screen_$*.log)"; exit 1; }

figs:
	python3 plot_results.py
	python3 plot_results.py en > /dev/null

install: all

clean:
	rm -rf result_* data_* __pycache__
	rm -f encflow Screen_*.log param_*.txt

.PHONY: all links inputs run corner figs install clean
