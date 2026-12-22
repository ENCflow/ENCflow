# ENCflow/test/<case>/Makefile(各ケース共通)
#
#   make        ../../bin/ にある実行ファイル(encflow, encflow_mpi)への
#               シンボリックリンクをここに作る(共存可)。どちらも
#               未ビルドなら src で make install(make.inc の現在の
#               モード)を実行してから作る
#   make clean  リンクと ./result 以下をすべて削除する
#
#   実行は手動で:  ./encflow param_xxx.txt など
#   (MPI 版は mpirun -np N ./encflow_mpi param_xxx.txt)

TOPDIR	= ../..
BINDIR	= $(TOPDIR)/bin
SRCDIR	= $(TOPDIR)/src

all: links inputs

# make_init.py は 4 つの入力を一度に書く。どれかが無いか make_init.py より古ければ作り直す
inputs: z_a10.txt z_a20.txt z_b.txt inflow_b.txt

z_a10.txt z_a20.txt z_b.txt inflow_b.txt: make_init.py
	python3 make_init.py

# シンボリックリンクの作成
#   bin/ に存在する実行ファイルすべてにリンクを張る(常に張り直すので
#   リンク切れも解消される)。実体が消えた側のリンクは削除する。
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
	rm -rf result result_*
	rm -f encflow encflow_mpi a.out Screen*.log z_*.txt inflow_b.txt

cleanref:
	rm -rf reference

.PHONY: all links install clean cleanref
