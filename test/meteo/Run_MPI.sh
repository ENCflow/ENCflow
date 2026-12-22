#!/bin/bash
# meteo: MPI 実行(N ランク)+ 解析検定 + 出力のバイト一致の確認(developer.md §200)
#   ./Run_MPI.sh [N](既定 2。行は 8 なので N <= 4)
# 逐次(Run.sh)と同じ 5 構成を N ランクで回して同じ検定を行い、同じバイナリの np = 1 と、全構成の出力の
# ファイル(Log.txt・evap.csv・分布。結果のフォルダに写した設定ファイルを除く)をバイト比較する。帯の境は
# 構成 sm の気温の帯・構成 sl の標高の段を横切る。逐次の結果(Run.sh が result_serial/ に残す)があれば、
# それともバイト比較する(CI の MPI のジョブには無い)
NP=${1:-2}
sdir=$(dirname "$(readlink -f "$0")")
"$sdir/../Scripts/Check_mode.sh" mpi || exit 1
. "$sdir/../Scripts/mpi_env.sh" "$NP"

run() {   # run <ランク数> <param> <ログ>
    ENCFLOW_EXPECT_NP="$1" mpirun -np "$1" $MPIRUN_OPTS ./encflow_mpi "$2" > "$3" 2>&1 \
        || { echo "ERROR: $2 (np=$1) run failed (see $3)" >&2; exit 1; }
}

same() {  # same <N ランクの結果のフォルダ> <比べるフォルダ> <比べる計算の名前>
    for f in "$1"/*; do
        case ${f##*/} in param_*) continue ;; esac
        cmp -s "$f" "$2/${f##*/}" || { echo "ERROR: $f differs from $3" >&2; exit 1; }
    done
}

tags="e2 e3 e4 sm sl"
for tag in $tags; do
    rm -rf result_$tag
    run "$NP" param_$tag.txt Screen_$tag.log
done
python3 "$sdir/Check_meteo.py" $tags || exit 1

if [ "$NP" != 1 ]; then
    tmp=$(mktemp)
    for tag in $tags; do
        sed -e "s/dir_result = '[^']*'/dir_result = 'result_${tag}_np1'/" param_$tag.txt > "$tmp"
        rm -rf result_${tag}_np1
        run 1 "$tmp" Screen_${tag}_np1.log
        same result_$tag result_${tag}_np1 "the np=1 run"
        rm -rf result_${tag}_np1
    done
    rm -f "$tmp"
    echo "  ok   all output files of all configurations identical between np=$NP and np=1"
fi
if [ -d result_serial ]; then
    for tag in $tags; do same result_$tag result_serial/$tag "the serial run"; done
    echo "  ok   all output files of all configurations identical to the serial run (np=$NP)"
else
    echo "WARNING: result_serial not found (run ./Run.sh first); not compared with the serial run" >&2
fi
echo "=== meteo verification PASS (np=$NP) ==="
