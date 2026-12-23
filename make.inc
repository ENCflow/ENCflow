# =====================================================================
# ENCflow 共通コンパイラ設定
#   src/ と utils/ 以下の各 Makefile から include する。
#
#   FRT, FFLAGS : メインプログラムおよび src のモジュールを使う
#                 ユーティリティ用(.mod/ABI 互換のため PREC を含めて
#                 src と utils/rerecord 等で必ず同一にすること)
#   FRT_UTIL, FFLAGS_UTIL : src のモジュールを使わない独立ユーティリティ用
#                 (calc_catchmentarea, modify_* など。常に既定精度)
#
#   このファイルを書き換えると、次の make で src は自動で全部作り直される
#   (-ipo/-flto の付け外しを含む。src のライブラリを使う utils も追随する)。
#   手動の make clean が要るのは次の 2 つだけ(developer.md §3、docs/install.md 5章):
#     - serial モードでコンパイラ本体(FC。gfortran ⇄ ifx など)を切り替えたとき
#       → src で make clean
#     - FRT_UTIL・FFLAGS_UTIL を変えたとき → 独立ユーティリティ
#       (calc_catchmentarea・modify_*・prep_flux_transect)で make clean
# =====================================================================

# ---------------------------------------------------------------
# 並列モード切り替え
#   serial : 従来の OpenMP 版(m_parallel_serial.f90 を使用)
#   mpi    : MPI+OpenMP ハイブリッド版(m_parallel_mpi.f90 を使用)
#   ここを書き換えるほか、コマンドラインから
#       make MODE=mpi
#   でも上書きできる(トップレベル Makefile 経由でも全体に伝播する)
# ---------------------------------------------------------------
MODE	= serial
#MODE	= mpi

# ---------------------------------------------------------------
# 実数精度切り替え
#   double : 既定 real を倍精度に昇格(従来動作。既定)
#   single : 昇格なし(メモリ半減。結果は倍精度と一致しないため
#            既存 reference との回帰比較は不可。§1 参照)
#   各コンパイラブロックの R8 に「そのコンパイラの倍精度化フラグ」を
#   定義し、FFLAGS には -r8 系を直接書かず $(RFLAG) を使うこと。
#   切替後の全再ビルドは make.inc 依存により自動。
# ---------------------------------------------------------------
PREC	= double
#PREC	= single

# ---------------------------------------------------------------
# 最適化の切り替え
#   strict : 浮動小数点の値を変える最適化を使わない(演算の再結合なし・
#            積和の FMA への縮約なし・ベクトル版の数学関数なし)。結果が
#            コードの形・最適化の段階・コンパイラの版によらない(数学
#            ライブラリ libm の実装には依る)。既定で、回帰テストの
#            reference はこのビルドで作ってある(developer.md §167.6・§169)
#   fast   : 速さを優先する最適化(gfortran では -Ofast)。演算の再結合・
#            FMA への縮約・ベクトル版の数学関数を使うので、結果の最終桁は
#            コードの形・コンパイラの版・CPU で変わる。このビルドの結果は
#            reference と照合しない(test/Scripts/Compare_ref.sh が照合・
#            作成・更新を飛ばす。Check_*.py の検定は回る)。速さの差は
#            計算によって数 %。入力の分布の NaN を見つけられることは
#            gfortran と LLVM flang 20.1 で確かめた(ほかのコンパイラの
#            O_FAST では未検証。developer.md §169.8)
#   各コンパイラブロックの O_FAST・O_STRICT に「そのコンパイラの最適化
#   フラグ」を定義し、FFLAGS には -O 系を直接書かず $(OFLAG) を使うこと。
#   gfortran 以外の O_STRICT は実機で確かめていない(各ブロックに
#   「未検証」と書いてある)。
#   コマンドラインから make OPT=fast でも上書きできる。切替後の全
#   再ビルドはスタンプ(src/Makefile)により自動。
# ---------------------------------------------------------------
OPT	= strict
#OPT	= fast

# ---------------------------------------------------------------
# コンパイラ本体(FC)と MPI ラッパー(FC_MPI)
#   使う組をコメント切り替え。FRT は MODE に応じて自動決定される。
# ---------------------------------------------------------------
# Intel oneAPI (-ipo: リンク時に全体最適化。アーカイバは oneAPI の llvm-ar)
#FC	= ifx
#FC_MPI	= mpiifx
#R8	= -r8
#O_FAST	= -Ofast -xHost -ipo
#O_STRICT	= -O3 -xHost -ipo -fp-model=precise -no-fma
#   (O_STRICT は未検証。-fp-model=precise は再結合とベクトル版の数学関数を
#    止めるが FMA の縮約は残すので -no-fma を足す)
#FFLAGS	= -g -fopenmp -warn all -fpe0 $(OFLAG) $(RFLAG)
#FFLAGS	= -g -O0 -traceback -check all -warn all -fpe0 $(RFLAG)
#LDFLAGS =

# GNU Fortran (with MPICH or OpenMPI)
#   -flto=auto: リンク時最適化(-ipo 相当)。auto で LTO 処理を並列化。
#   アーカイバは gcc-ar(LTO プラグイン対応。llvm-ar は不可)
#   -ffree-line-length-none: gfortran は行長 132 桁をバイト数で数えるため、
#     日本語コメントを含む行が誤って弾かれるのを防ぐ(生成コードに影響なし)。
#     ただし行長の検査役もなくなるので、他コンパイラ(nfort 等)のために
#     1 行 132 バイト以内を目安に保つこと
#   O_FAST: -Ofast から、NaN と無限大が現れないと仮定する最適化
#     (-ffinite-math-only)だけを外す。仮定すると ieee_is_nan がいつも偽に
#     なり、入力の分布(降雨・気温・遮断)の NaN を見つけられない。
#     -Ofast を -O3 -ffast-math に替えるときは、-fno-finite-math-only を
#     その後に書く(前に書くと効かない。developer.md §169.8)
#   O_STRICT: -ffast-math なし(-O3)・FMA の縮約なし(-ffp-contract=off)・
#     ベクトル化なし(-fno-tree-vectorize)。最後のものが要るのは、gfortran が
#     -ffast-math なしでも、ベクトル化したループの exp・pow・cos・atan2 を
#     libmvec のベクトル版(スカラー版と最終桁が違う)に置き換えるため。
#     gfortran 13.3 と 14.2 で結果が一致することを確かめてある(§167.1)
#   -ffpe-trap=zero,overflow(ゼロ除算とオーバーフローで止める)は O_STRICT に
#     入れ、fast には付けない。-Ofast は -fno-trapping-math を含み、例外を
#     起こしうる演算をコンパイラが分岐の前やベクトルの使わないレーンで
#     実行してよいことになるので、ゼロ除算を分岐で避けている式でも止まる
#     ことがある(gfortran 14.2 の test/stg と、AVX2 向けの非静水圧の Jacobi と
#     底面勾配項の組(gfortran 13.3 でも)で実際に止まった。止まるかは
#     コンパイラの版と CPU の命令セットで変わる。§167.1・§69.12・§69.13)
FC	= gfortran
FC_MPI	= mpifort
R8	= -fdefault-real-8 -fdefault-double-8
O_FAST	= -Ofast -fno-finite-math-only -march=native -flto=auto
O_STRICT	= -O3 -march=native -flto=auto -ffp-contract=off -fno-tree-vectorize -ffpe-trap=zero,overflow
FFLAGS	= -g -fopenmp $(OFLAG) -Wall -ffree-line-length-none $(RFLAG)
#FFLAGS	= -g -fopenmp $(OFLAG) -Wall -ffree-line-length-none $(RFLAG) -fcheck=all -fbacktrace
#FFLAGS	= -g -Og -fcheck=all -fbacktrace -Wall -ffpe-trap=invalid,zero,overflow -ffree-line-length-none $(RFLAG) -Wno-conversion -finit-real=snan -finit-integer=-88888888
#LDFLAGS =

# NVIDIA HPC SDK (-ipo/-flto 相当なし: -Mipa は 23.3 で無効化済み)
#   行長: gfortran の -ffree-line-length-none に相当するオプションは無いが、
#   既定で 132 桁を超える自由形式行を受け付けるため不要(-Mextend は
#   固定形式専用)。行長で弾かれる報告があれば要再確認
#FC	= nvfortran
#FC_MPI	= mpif90
#R8	= -Mr8
#O_FAST	= -Ofast
#O_STRICT	= -O2 -Kieee -Mnofma
#   (O_STRICT は未検証。-Kieee が IEEE 754 に厳密な演算と数学関数を選び、
#    -Mnofma が FMA の縮約を止める)
#FFLAGS	= -gopt -mp=multicore $(OFLAG) -Minform=inform -Ktrap=divz,ovf $(RFLAG)
#FFLAGS	= -gopt -mp=multicore $(OFLAG) -Minform=inform -Ktrap=divz,ovf $(RFLAG) -Mbounds -Mchkptr -Mchkstk
#LDFLAGS =

# AMD AOCC (with Open MPI build by AOCC)
#   -flto: リンク時最適化(-ipo 相当)。アーカイバは AOCC 同梱の llvm-ar
#FC	= flang
#FC_MPI	= mpifort
#R8	= -r8
#O_FAST	= -Ofast -march=native -flto -ffast-math
#O_STRICT	= -O3 -march=native -flto -ffp-contract=off
#   (O_STRICT は未検証)
#FFLAGS	= -g -fopenmp $(OFLAG) -Wall $(RFLAG) -Mcache_align
#LDFLAGS =

# LLVM flang-22 + libomp-22-dev
#FC	= flang-22
#FC_MPI	= mpifort
#R8	= -fdefault-real-8 -fdefault-double-8
#O_FAST	= -O3 -ffast-math -fhonor-nans -fhonor-infinities
#   (後ろの 2 つは、gfortran の -fno-finite-math-only と同じく、NaN と無限大が
#    現れないと仮定する最適化だけを外す。ないと、入力の分布の NaN を見落とす
#    ことがある。-ffast-math の後に書く(前に書くと効かない)。developer.md
#    §169.8)
#O_STRICT	= -O3 -ffp-contract=off
#   (O_STRICT は flang 20.1 の逐次で確かめた(x86-64 の Linux。gfortran の
#    reference と、回した 37 ケースのうち 35 が全桁一致。developer.md §169.4)。
#    LLVM flang は -ffast-math なしでも FMA に縮約するので -ffp-contract=off を
#    足す。R8 に -fdefault-double-8 がないと倍精度定数(0.0d0)が 4 倍精度に
#    なり、コンパイルが通らない)
#FFLAGS	= -g $(OFLAG) -fopenmp $(RFLAG)
#LDFLAGS =

# NEC SDK (SX-Aurora TSUBASA, Vector Engine 向けクロスコンパイル)
#   MPI ラッパーは NEC MPI の mpinfort。-flto/-ipo 相当なし(AR は素の ar)。
#   注意(他コンパイラとの流儀の違い):
#   - -ffast-math と -fassociative-math は nfort では既定で有効。
#     他コンパイラの -Ofast 相当が最初から入っている(developer.md §9 の
#     fast-math の差の範囲。無効化して確認したいときは -fno-associative-math)
#   - FPE トラップはコンパイルオプションでなく実行時環境変数:
#       export VE_FPE_ENABLE=DIV,FOF,INV   (ゼロ除算, オーバーフロー, 無効演算)
#       export VE_TRACEBACK=VERBOSE        (-traceback でビルドした場合)
#     ジョブスクリプトか modulefile に入れておくこと
#   - -proginf は既定で有効(実行後に性能サマリが出る)。関数別の計測は
#     -ftrace を付けて ftrace コマンドで解析
#   - ベクトル化診断は -report-all(.L ファイルに整形リストが出る)
#FC	= nfort
#FC_MPI	= mpinfort
#R8	= -fdefault-real=8
#O_FAST	= -O3 -finline-functions
#O_STRICT	= -O3 -finline-functions -fno-fast-math -fno-associative-math -mno-vector-fma
#   (O_STRICT は未検証。ベクトル化は残すので、ベクトル版の数学関数は
#    スカラー版と最終桁が違いうる)
#FFLAGS	= -g -fopenmp $(OFLAG) -Wall -traceback $(RFLAG)
#FFLAGS	= -g -fopenmp $(OFLAG) -Wall -traceback -report-all $(RFLAG)
#FFLAGS	= -g -O0 -fopenmp -fcheck=all -traceback=verbose -Wall $(RFLAG)
#LDFLAGS =

# MODE に応じて実際に使うコンパイラを決定
ifeq ($(MODE),mpi)
FRT	= $(FC_MPI)
else ifeq ($(MODE),serial)
FRT	= $(FC)
else
$(error MODE は serial か mpi を指定してください (現在: '$(MODE)'))
endif

# PREC に応じて精度フラグを決定(R8 は各コンパイラブロックで定義)
ifeq ($(PREC),double)
RFLAG	= $(R8)
else ifeq ($(PREC),single)
RFLAG	=
else
$(error PREC は double か single を指定してください (現在: '$(PREC)'))
endif

# OPT に応じて最適化フラグを決定(O_FAST・O_STRICT は各コンパイラブロックで定義)
ifeq ($(OPT),fast)
OFLAG	= $(O_FAST)
else ifeq ($(OPT),strict)
OFLAG	= $(O_STRICT)
else
$(error OPT は fast か strict を指定してください (現在: '$(OPT)'))
endif

# ---------------------------------------------------------------
# 独立ユーティリティ用(MODE の影響を受けず常に逐次ビルド)
#   LTO 不要のため -flto は付けない
# ---------------------------------------------------------------
#FRT_UTIL	= ifx
#FFLAGS_UTIL	= -g -O2 -warn all -fpe0
#FFLAGS_UTIL	= -g -O0 -traceback -check all -warn all -fpe0

FRT_UTIL	= gfortran
FFLAGS_UTIL	= -g -O2 -Wall -ffpe-trap=invalid,zero,overflow -ffree-line-length-none
#FFLAGS_UTIL	= -g -Og -fcheck=all -Wall -ffpe-trap=invalid,zero,overflow -ffree-line-length-none -Wno-conversion

#FRT_UTIL	= nvfortran
#FFLAGS_UTIL	= -g -O2 -Minform=inform -Ktrap=fp

#FRT_UTIL	= flang
#FFLAGS_UTIL	= -g -O2 -march=native

#FRT_UTIL	= flang-22
#FFLAGS_UTIL	= -g -O2

# NEC SDK: ユーティリティは VH(x86 側)で動かすなら gfortran のままが楽。
# VE で動かす場合のみ nfort を使う
#FRT_UTIL	= nfort
#FFLAGS_UTIL	= -g -O2 -Wall -traceback

# ---------------------------------------------------------------
# 静的ライブラリ作成コマンド(コンパイラと LTO の有無で自動選択)
#
#   ifx の -ipo および flang 系の -flto は .o が LLVM ビットコードに、
#   gfortran の -flto は GIMPLE バイトコードになるため、いずれも
#   システムの ar ではシンボル索引を作れない。対応表:
#     ifx (+-ipo)        → oneAPI 同梱の llvm-ar (bin/compiler/ 下)
#     gfortran + -flto   → gcc-ar (LTO プラグインを自動ロードする
#                          ラッパー。llvm-ar は不可)。FC が gfortran-14 の
#                          ような版番号付きの名前なら、同じ版の gcc-ar-14
#     flang 系 + -flto   → llvm-ar (AOCC なら module load で PATH に入る)
#     それ以外           → ar
#   mpiifx/mpifort 等のラッパー使用時も判定は FC 側で行う。
#   nfort は LTO 相当が無いため素の ar(既定分岐)でよい。
# ---------------------------------------------------------------
ifneq (,$(findstring ifx,$(FC)))
IFXBIN	:= $(dir $(shell which ifx))
AR	= $(IFXBIN)compiler/llvm-ar
else ifneq (,$(findstring -flto,$(FFLAGS)))
  ifneq (,$(findstring gfortran,$(FC)))
AR	= $(subst gfortran,gcc-ar,$(FC))
  else
AR	= llvm-ar
  endif
else
AR	= ar
endif
ARFLAGS	= rcs
