# ENCflow/examples/ea_2d_benchmark/case.mk: 各テストの Makefile が読み込む、共通の規則
#   読み込む側が先に決める変数:
#     SENS   感度のケース(param_<ケース>.txt)
#     RUNS   既定の計算の設定(既定は param = param.txt)
#     BASE   図が使う既定の結果のディレクトリ(既定は result)
#     INPUT  make_inputs.py が書く入力のディレクトリのうち、できたかどうかを見るもの(既定は input)
#     REFS   refs.py が書く、比べるための独立の解(refs.py があるテストだけ)
#     DATA   入力の元になる、取り寄せたデータ(Test 8 だけ)

TOPDIR	= ../../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src
RUNS	?= param
BASE	?= result
INPUT	?= input

all: links $(INPUT)/z.txt

links:
	@if [ ! -e $(BINDIR)/encflow ] && [ ! -e $(BINDIR)/encflow_mpi ]; then \
	    $(MAKE) -C $(SRCDIR) install; \
	fi
	@for b in encflow encflow_mpi; do \
	    if [ -e $(BINDIR)/$$b ]; then ln -sf $(BINDIR)/$$b $$b; \
	    else rm -f $$b; fi; \
	done

$(INPUT)/z.txt: make_inputs.py param.txt $(DATA)
	python3 make_inputs.py

# 計算済み(結果に H9999.bil がある = 終わりまで走った)の設定は飛ばす。設定を変えたら make clean から
define CALC
@for p in $(1); do \
    r=`sed -n "s/^ *dir_result = '\(.*\)'.*/\1/p" $$p.txt`; \
    if [ -e $$r/H9999.bil ]; then echo "$$p.txt: done already ($$r/)"; continue; fi; \
    echo "== $$p.txt"; ./encflow $$p.txt | tee Screen_$$p.log; [ -e $$r/H9999.bil ] || exit 1; \
done
endef

run: all
	$(call CALC,$(RUNS))

sens: all
	$(call CALC,$(addprefix param_,$(SENS)))

refs: $(REFS)

$(REFS): refs.py
	python3 refs.py

figs: refs
	@[ -e $(BASE)/H9999.bil ] || { echo "$(BASE)/ is not computed yet: make run first"; exit 1; }
	python3 plot_results.py
	python3 plot_results.py en

tables: refs
	@[ -e $(BASE)/H9999.bil ] || { echo "$(BASE)/ is not computed yet: make run first"; exit 1; }
	@python3 plot_results.py tables

clean:
	rm -rf result result_* input input_* __pycache__
	rm -f encflow encflow_mpi Screen_*.log param_*.txt

.PHONY: all links run sens refs figs tables clean

ifneq ($(DATA),)
$(DATA):
	cd .. && python3 fetch_test8.py
endif
