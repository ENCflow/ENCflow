# ENCflow/examples/tsunami_debris/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      箱 1・4・9 個と、箱 4 個 + 固定の箱の 4 ケースを格子 10 cm で計算する
#   make sens     感度のケース: 格子 20 cm・5 cm、段波の先端の設定、粗度、沖の水位の換算の係数、奥の砕石の代わりの壁、瓦礫の設定
#   make bmi      箱を BMI で 1 個ずつ動かす計算(../../bmi/python/drift_bodies.py)。4 つの配置と、格子・先端の設定の感度を、
#                 箱が受けた抗力を流れに返さない(_bmi)・返す(_react)の 2 通りで
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_rueben/ は残す)
# data_rueben/ は Rueben ら (2014) の実験の計測データ(extract_rueben.py で公開のデータから作ったもの。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= box4 box1 box9 box4f
SENS	= box4_dx20 box4_front box4_n012 box4_wave95 box4_wave105 box4_wall box4_crit10 box4_nofloat box4_slowstop \
	  box4_dx5
BMIDIR	= $(TOPDIR)/bmi
BMIRUNS	= $(foreach c,box4 box1 box9 box4f box4_dx20 box4_front box4_dx5,$(c)_bmi $(c)_react)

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

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $(RUNS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

sens: all
	@for c in $(SENS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

result_%/H9999.bil:
	@if [ "$*" = box4 ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

# 箱の一覧(input_<格子>/bodies_<配置>.csv・fixed_<配置>.csv)は make_init.py が書く
cfg	= $(firstword $(subst _, ,$*))
grid	= input_$(if $(findstring _dx20,$*),dx20,$(if $(findstring _dx5,$*),dx5,dx10))

bmi: all $(BMIDIR)/libencflow_bmi.so
	@for c in $(BMIRUNS); do $(MAKE) --no-print-directory result_$$c/drift.csv || exit 1; done

$(BMIDIR)/libencflow_bmi.so:
	$(MAKE) -C $(BMIDIR)

result_%/drift.csv:
	@echo "== param_$*.txt"
	@python3 $(BMIDIR)/python/drift_bodies.py param_$*.txt $(grid)/bodies_$(cfg).csv --fixed $(grid)/fixed_$(cfg).csv \
	    $(if $(findstring _react,$*),--reaction) --csv $@ --every 0.05 > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens bmi figs install clean
