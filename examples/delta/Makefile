# ENCflow/examples/delta/Makefile
#   make        ../../bin/ の実行ファイルへのリンクを作り、入力(z_*.txt, sd_*.txt, sw_tide.txt, tide_m2.txt)を生成する
#   make ens    実現ごとの違いを見るアンサンブル 6 実現の入力と設定(z_ens_*.txt, param_ens_*.txt)を生成する
#   make morfac 段 7 の morfac の確かめの設定(param_tidedom_mf120.txt・param_tidedom_mf60.txt)を生成する
#   make clean  リンクと生成物を削除する

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
CASES	= base sand mud varq fix wave baseqb
ENS	= ens_w1 ens_w2 ens_w3 ens_w4 ens_w5 ens_c1

all: links inputs

inputs: $(foreach c,$(CASES),z_$(c).txt sd_$(c).txt) sw_tide.txt tide_m2.txt

z_%.txt: make_init.py
	@python3 make_init.py $* z > $@

sd_%.txt: make_init.py
	@python3 make_init.py $* sd > $@

sw_tide.txt: make_init.py
	@python3 make_init.py tide sw > $@

tide_m2.txt: make_init.py
	@python3 make_init.py tide tide > $@

ens: all $(foreach c,$(ENS),z_$(c).txt param_$(c).txt)

param_ens_%.txt: make_init.py param.txt
	@python3 make_init.py ens_$* param > $@

# 段 7 の morfac の確かめ: param_tidedom.txt の morfac を 120・60 に替え、同じ地形時間 8942 h(= 32192640 s。tidedom の潮 3 周期)
# まで計算する設定(潮 6・12 周期)
morfac: all param_tidedom_mf120.txt param_tidedom_mf60.txt

param_tidedom_mf%.txt: param_tidedom.txt
	@sed -e "s/^\( *morfac *= *\)240\.0 .*/\1$*.0   ! 地形時間の加速(param_tidedom.txt の 240 を make morfac が書き換えた)/" \
	    -e "s/^\( *tt *= *\)223560 .*/\1$$((32192640 / $*))   ! 地形 8942 h まで(param_tidedom.txt の潮 3 周期と同じ地形時間)/" \
	    -e "s/'result_tidedom'/'result_tidedom_mf$*'/" $< > $@

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

install: all

clean:
	rm -rf result_* save_*
	rm -f encflow encflow_mpi a.out Screen*.log z_*.txt sd_*.txt sw_tide.txt tide_m2.txt timeseries_*.csv param_ens_*.txt \
	    param_tidedom_mf*.txt

.PHONY: all links inputs install clean ens morfac
