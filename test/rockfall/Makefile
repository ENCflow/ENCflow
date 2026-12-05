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

all: links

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
	rm -rf result result_rc result_face result_uc result_sea save save_rc save_face save_uc save_sea save_serial save_rc_serial save_face_serial save_uc_serial save_sea_serial
	rm -rf result_bed result_talus0 result_talus1 result_talus1_serial save_bed save_bed_serial save_talus0
	rm -f encflow encflow_mpi a.out Screen.log Screen_*.log zinit.txt zinit_sea.txt sw_sea.txt sd_zero.txt

cleanref:
	rm -rf reference

.PHONY: all links install clean cleanref
