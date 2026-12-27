# ENCflow/examples/tsunami_dune/Makefile
#   make            ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/<実験>/)・設定
#                   (param_<ケース>.txt)を作る
#   make -j4 run    9 つの実験を 3 通りの浮遊砂の設定で計算する: 板倉・岸の巻き上げの式と沈降の係数 1(C1〜C13)、
#                   沈降の係数を濃度の鉛直分布から求める設定(_beta)、さらに巻き上げを van Rijn の巻き上げ関数にした
#                   設定(_vr)。幅 1 行の格子なので 1 ケースを 1 スレッドで動かし、-j の数だけ並べる
#   make -j4 sens   5 つの実験(C2・C3・C7・C8・C13)の感度: 一定の沈降の係数 3(_b3)、砂粒の粗度(_rn)、
#                   巻き上げ関数の係数を半分に(_vrh)、格子 5 cm(_dx5)、固定床(_fix。水位・流速の比べ)
#   make figs       図(日英)と数表(英語。plot_results.py)
#   make clean      リンクと生成物を削除する(data_yoshii/ は残す)
# data_yoshii/ は Yoshii ら (2018) の実験の公開データ(CC BY 4.0)から extract_yoshii.py で作ったもの(README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
EXPS	= C1 C2 C3 C6 C7 C8 C11 C12 C13
SEXPS	= C2 C3 C7 C8 C13
RUNS	= $(EXPS) $(EXPS:%=%_beta) $(EXPS:%=%_vr)
SENS	= $(SEXPS:%=%_b3) $(SEXPS:%=%_rn) $(SEXPS:%=%_vrh) $(SEXPS:%=%_dx5) $(SEXPS:%=%_fix)

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_dx10/C8/z.txt

input_dx10/C8/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: $(RUNS:%=result_%/H9999.bil)

sens: $(SENS:%=result_%/H9999.bil)

result_%/H9999.bil: | all
	@if [ "$*" = C8 ]; then p=param.txt; else p=param_$*.txt; fi; \
	    OMP_NUM_THREADS=1 ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; \
	    echo "$$p: `tail -n 1 Screen_$*.log`"

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
