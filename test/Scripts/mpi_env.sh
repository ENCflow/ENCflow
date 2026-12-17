# =====================================================================
# MPI のテストの実行の既定(source して使う)
#   使い方:  . ../Scripts/mpi_env.sh <ランク数>
#            ランク数が決まった後、最初の mpirun の前に読む。Run_case.sh と、mpirun を
#            自分で呼ぶ Run_MPI.sh(と nest の実行本体)が読む
#
#   バインド: MPIRUN_OPTS にバインドの指定(--bind-to・--mca hwloc_base_binding_policy・
#            --cpu-set・--cpu-list・--rankfile・--map-by の PE= など)がなければ、先頭に
#            --bind-to none を足す。環境変数や設定ファイルで与えた Open MPI の固定
#            (OMPI_MCA_hwloc_base_binding_policy など)は、この指定が上書きする。
#            Open MPI 4 の mpirun は、既定で 2 ランク以下の各ランクを 1 コアに固定し、その
#            ランクの OpenMP のスレッドが 1 コアに乗る。MPICH の mpiexec(Hydra)は既定で固定
#            しないが、同じ指定を受け付ける。mpirun --version でどちらとも分からない MPI には
#            何も足さない(その MPI の既定に従う)
#   固定するときは MPIRUN_OPTS に書く。利用者が与えた MPIRUN_OPTS(--oversubscribe・
#   --allow-run-as-root など)は残す。
#   詳しくは docs/users_guide/parallel_run.md
# =====================================================================

_mpi_env() {
    local ver
    # 前後に空白を足して語の単位で調べる(--report-bindings は固定の指定ではない)
    case " ${MPIRUN_OPTS:-} " in
        *bind-to*|*binding_policy*|*" -binding "*|*" --binding "*) ;;   # --bind-to・-bind-to・--mca ..._binding_policy
        *cpu-set*|*cpu-list*|*rankfile*|*" -rf "*|*cpus-per-*) ;;
        *:[Pp][Ee]=*|*,[Pp][Ee]=*) ;;                                  # --map-by <対象>:PE=<コア数>
        *)
            ver=$(mpirun --version 2>/dev/null < /dev/null) || ver=
            case "$ver" in
                *Intel*) ;;
                *"Open MPI"*|*OpenRTE*|*HYDRA*)
                    MPIRUN_OPTS="--bind-to none${MPIRUN_OPTS:+ $MPIRUN_OPTS}" ;;
            esac ;;
    esac
    export MPIRUN_OPTS
    echo "mpi_env: ranks $1, MPIRUN_OPTS=${MPIRUN_OPTS:-(none)}"
}
_mpi_env "$1"
unset -f _mpi_env
