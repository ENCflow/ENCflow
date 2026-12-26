# ENCflow/examples/tsunami_harbor/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_dx<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      固定床(fix。120 秒)と移動床の 2 ケース(mov_ik・mov_lin。240 秒)を格子 10 cm で計算する
#                 (4 スレッドで 35 分ほど: fix 5 分、mov_ik 15 分、mov_lin 14 分)
#   make sens     感度のケース: 沖の水位を平滑化しない固定床、壁の角の規則を足した固定床、掃流砂だけ・浮遊砂だけ、校正の係数の 1/2・2 倍、
#                 沈降の底面濃度係数 2 と、濃度の鉛直分布から求める係数、van Rijn の巻き上げ関数、掃流砂の向きの補正・
#                 浮遊砂の二次流の輸送(と急な湾曲での飽和の補正)、格子 5 cm の固定床と移動床(4 スレッドで 5 時間
#                 ほど。うち 5 cm の 2 ケースが 2 時間 25 分)
#   make figs     図(日英)と数表(英語。plot_results.py)
#   make clean    リンクと生成物を削除する(data_fujii/ は残す)
# data_fujii/ は藤井ら (2009) の実験の計測データ(extract_fujii.py で元のデータから作ったもの。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	= fix mov_ik mov_lin
SENS	= fix_raw fix_corner mov_bl mov_ik_nobl mov_ik_beta mov_vr_beta mov_lin_half mov_lin_dbl mov_lin_b2 mov_lin_sec mov_lin_ssec \
	  mov_lin_ssec_sat fix_dx5 mov_lin_dx5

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
	@if [ "$*" = mov_ik ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
