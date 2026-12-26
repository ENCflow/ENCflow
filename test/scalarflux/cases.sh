# scalarflux: 構成の一覧(Run.sh・Run_MPI.sh が読む。名前の付け方と書き換える行は make_scalarflux.py)
cases=$(python3 "$sdir/make_scalarflux.py" list)
# Run_MPI.sh が np = 1 と比べる構成: 帯の境のまわりの計算が違う組(向きの象限・長方形のセル・MUSCL・溝・側方 Neumann・池・
# 帯の境にある川の出口)を 1 つずつ
cases_np1="c01_022 c11_022 c11_305 c11r_050 c13_022 trench0 trench45 mix pond pond4 outlet"
