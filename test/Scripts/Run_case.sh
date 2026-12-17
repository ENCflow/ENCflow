#!/bin/bash
# =====================================================================
# テストケース共通実行エンジン
#   使い方1(ラッパー経由・推奨):
#     各ケースの Run.sh / Run_MPI.sh から
#       exec ../Scripts/Run_case.sh serial "$@"
#       exec ../Scripts/Run_case.sh mpi    "$@"
#   使い方2(シンボリックリンク):
#     Run.sh / Run_MPI.sh という名前でこのファイルへリンクを張ると、
#     呼び出し名からモードを自動判別する(名前に MPI を含めば mpi)
#
#   引数:  [serial|mpi] [ランク数] [-u]   (順不同、すべて省略可)
#   環境変数(ラッパーや実行時に上書き可):
#     PARAM  : パラメータファイル (既定 param.txt)
#     FILES  : reference と比較するファイル。RESDIR 内のベース名で
#              指定する (既定 Log.txt = result/Log.txt を比較)
#     RESDIR : 計算結果ディレクトリ (既定 result)
#     EXE    : 実行ファイルのベース名 (既定 encflow。MPI は <EXE>_mpi)。
#              ライブラリ API を使うドライバ型のケース(test/nhbottom の
#              uplift)が上書きする
#              画面出力の保存先は Screen.log(比較には使わない)
#     NP     : MPI ランク数の既定値 (既定 2)
#     MPIRUN_OPTS : mpirun 追加オプション (--oversubscribe 等)。バインドの指定が
#              なければ mpi_env.sh が先頭に --bind-to none を足す
#     OMP_NUM_THREADS : MPI の各ランクのスレッド数。未設定なら mpi_env.sh が
#              コア数 ÷ ランク数(1 以上)にする
#     ULP, RTOL, SKIPCOLS : reference との照合の許容と、比較から除外する列番号
#              (既定は許容 0・全列。逐次・MPI とも。ケースの Run スクリプトでは
#              設定せず、別のコンパイラの結果を見比べるときなどに実行時に与える。
#              詳細は Compare_ref.sh 参照)
# =====================================================================

# エンジン自身の場所(シンボリックリンク経由でも実体の場所を得る)
sdir=$(dirname "$(readlink -f "$0")")

# --- モード判定: 第1引数 > 呼び出し名 > 既定 serial ---
mode=
case $1 in
    serial|mpi) mode=$1; shift ;;
esac
if [ -z "$mode" ]; then
    case $(basename "$0") in
        *MPI*|*mpi*) mode=mpi ;;
        *)           mode=serial ;;
    esac
fi

# --- 残りの引数解析: 数値はランク数、-u は reference 更新 ---
NP=${NP:-2}
update=
for a in "$@"; do
    case $a in
        -u)          update=-u ;;
        *[!0-9]*|'') echo "usage: $(basename "$0") [serial|mpi] [nranks] [-u]" >&2
                     exit 2 ;;
        *)           NP=$a ;;
    esac
done
if [ -n "$update" ] && [ "$mode" = serial ] && [ "$NP" != 2 ]; then
    : # (serial でランク数が指定されても無視するだけなので特に何もしない)
fi

PARAM=${PARAM:-param.txt}
FILES=${FILES:-Log.txt}
EXE=${EXE:-encflow}

# --- ビルドモードの整合性確認 ---
"$sdir/Check_mode.sh" "$mode" || exit 1

# --- 実行(pipefail: tee でなく計算本体の終了コードを拾う) ---
# 実行ファイルはモードごとに別名(serial: encflow / mpi: encflow_mpi)。
# Compare_ref.sh の環境記録にも同じものを伝える
set -o pipefail
if [ "$mode" = mpi ]; then
    # スレッド数とバインドの既定(mpi_env.sh の冒頭の説明)
    . "$sdir/mpi_env.sh" "$NP"
    export ENCFLOW_EXE=./${EXE}_mpi
    # 期待ランク数をバイナリに伝え、シングルトン化(PMI 不整合で全プロセス
    # が nproc=1 で独立起動する事故)を par_init で検出させる
    export ENCFLOW_EXPECT_NP="$NP"
    time mpirun -np "$NP" $MPIRUN_OPTS ./${EXE}_mpi "$PARAM" | tee Screen.log
else
    export ENCFLOW_EXE=./$EXE
    time ./$EXE "$PARAM" | tee Screen.log
fi
rc=$?
set +o pipefail

if [ $rc -ne 0 ]; then
    echo "ERROR: run terminated abnormally (rc=$rc); skipping the regression test" >&2
    exit $rc
fi
echo ""

# --- 回帰テスト ---
# 逐次も MPI も、既定は完全一致(許容 0・全列)。reference は既定のビルド
# (OPT = strict)の逐次の結果で、MPI の結果も同じ reference と比べる(確かめた
# 範囲は developer.md §169)。直近のビルドが OPT = fast のときは Compare_ref.sh が
# 照合を飛ばす。
export ULP=${ULP:-0}
export RTOL=${RTOL:-0}

"$sdir/Compare_ref.sh" $update $FILES
