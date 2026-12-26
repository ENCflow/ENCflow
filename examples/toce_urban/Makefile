# ENCflow/examples/toce_urban/Makefile
#   make          ../../bin/ の実行ファイルへのリンクと、全ケースの入力(input_<格子>/)・設定(param_<ケース>.txt)を作る
#   make run      12 の実験(地形 2 × 配置 2 × 流入 3)を格子 2.5 cm・向き 0° で計算する(4 スレッドで 1 時間ほど)
#   make sens     感度のケース(元の地形・流入 Low の整列と千鳥): 格子間隔(10・5・1.25 cm)、格子の向き(22.5°・45°・
#                 元のデータの軸)、4 近傍の対照、流入の入れ方、拡散項、建物を空隙率で表す粗い格子(10・17.5・35 cm)。
#                 4 スレッドで 3 時間半ほど(1.25 cm の 2 ケースが大半)
#   make figs     図と数表(plot_results.py。日英)
#   make clean    リンクと生成物を削除する(data_testa/ は残す)
# data_testa/ は Testa ら (2007) の計測と地形のデータ(extract_testa.py で元のデータから作ったもの。README)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
# 12 の実験(格子 2.5 cm・向き 0°)。ma_h は param.txt そのもの
RUNS	= $(foreach c,ma ms oa os,$(c)_l $(c)_m $(c)_h)
# 格子間隔と格子の向き(元の地形・流入 Low)。_4nb は 4 近傍の対照(p_diagratio = 0)、rin は流入の向きに沿う格子、
# _qin は流入部の帯の代わりに西の枠の区間流入、_ta1・_ta2 は給水槽の貯留(面積 1・2 m²)を差し引いた流入。
# _dfz・_dfc は拡散項(ゼロ方程式モデル・定数の渦動粘性)。_pv は建物を空隙率と寸法(fn_gv・fn_bb)で表し、_dg2・_dg4 は
# 家屋の抗力を既定の 2・4 倍にする。_bare は建物を置かない。dx17p5 は建物を穴で表す 17.5 cm 格子(建物が 1 セル)
SENS	= $(foreach c,oa os,$(c)_l_dx10 $(c)_l_dx5 $(c)_l_r22p5 $(c)_l_r45 $(c)_l_rdtm $(c)_l_4nb $(c)_l_r45_4nb $(c)_l_rin $(c)_l_rin_qin \
	  $(c)_l_ta1 $(c)_l_ta2) oa_l_dx1p25 os_l_dx1p25 \
	  $(foreach c,oa os,$(c)_l_dfz $(c)_l_dfc $(c)_l_dx10_pv $(c)_l_dx10_pv_dg2 $(c)_l_dx17p5 $(c)_l_dx17p5_pv $(c)_l_dx17p5_pv_dg2 \
	  $(c)_l_dx35_bare $(c)_l_dx35_pv $(c)_l_dx35_pv_dg2 $(c)_l_dx35_pv_dg4)

all: links inputs

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

inputs: input_ma_dx2p5_r0/z.txt

input_ma_dx2p5_r0/z.txt: make_init.py param.txt
	python3 make_init.py

# 計算済み(result_<ケース>/H9999.bil がある)のケースは飛ばす。設定を変えたら make clean から
# H9999.bil は途中で止まった計算も書くので、失敗したら消す(.DELETE_ON_ERROR)
.DELETE_ON_ERROR:

run: all
	@for c in $(RUNS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

sens: all
	@for c in $(SENS); do $(MAKE) --no-print-directory result_$$c/H9999.bil || exit 1; done

result_%/H9999.bil:
	@if [ "$*" = ma_h ]; then p=param.txt; else p=param_$*.txt; fi; \
	    echo "== $$p"; ./encflow $$p > Screen_$*.log 2>&1 || { tail -n 20 Screen_$*.log; exit 1; }; tail -n 2 Screen_$*.log | head -n 1

figs:
	python3 plot_results.py
	python3 plot_results.py en

install: all

clean:
	rm -rf result_* input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links inputs run sens figs install clean
