# =====================================================================
# serial_cmp.sh: Run_MPI.sh で、MPI の結果を逐次の結果(Run.sh が残した *_serial)とバイトで
#   比べて違ったときの扱い。Run_MPI.sh から source して使う:
#     . ../Scripts/serial_cmp.sh
#     ...
#     if cmp -s save/state.dat save_serial/state.dat; then
#         echo "=== state.dat is bit-identical to the serial result ==="
#     else
#         serial_mismatch "save/state.dat" || rc=1
#     fi
#   既定のビルド(make.inc の OPT = strict)では、逐次と MPI の結果はバイトで一致する(developer.md
#   §169.5)ので、違えば不合格にする(MISMATCH を出して 1 を返す)。fast のビルド(-Ofast)では、
#   最終桁がコードの形とビルドの間で動きうるので、警告だけにして 0 を返す(developer.md §172.2)。
#   直近のビルドの OPT は src のスタンプ .mode_<MODE>_<MPIID>_<PREC>_<OPT> の末尾から読む
#   (Compare_ref.sh と同じ。fast・strict 以外 = スタンプがない・古い形式のときは既定のビルドと
#   同じに扱う)。逐次の結果は別のビルドで作るので、逐次と MPI を同じ OPT でビルドしておくこと。
# =====================================================================
serial_build_opt=
_serial_stamp=$(ls ../../src/.mode_* 2>/dev/null | head -n 1)
case ${_serial_stamp##*_} in
    fast|strict) serial_build_opt=${_serial_stamp##*_} ;;
esac
unset _serial_stamp

# serial_mismatch <比べたもの>: 不一致を報告する。既定のビルドでは 1、fast のビルドでは 0 を返す
serial_mismatch() {
    if [ "$serial_build_opt" = fast ]; then
        echo "WARNING: $1 does not match the serial result (with an OPT = fast build the last digits can move between builds, so this does not count toward pass/fail)" >&2
        return 0
    fi
    echo "MISMATCH: $1 does not match the serial result (with the default build the serial and MPI results are byte-identical;" >&2
    echo "          also check that serial and MPI were built with the same OPT. developer.md §172.2)" >&2
    return 1
}
