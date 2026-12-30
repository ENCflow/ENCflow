#!/bin/bash
# saltledger: 底層の塩水の流れを以前の形(f_salt_current = 0・salt_ni = 0.025)で回すパラメータ wrk_param_<ケース>_f0.txt を、
#             param_<ケース>.txt から作る(Run.sh と Run_MPI.sh が呼ぶ)。結果は result_<ケース>_f0
#   ./make_f0.sh <ケース> …
for c in "$@"; do
    sed -e "s/^  dir_result = 'result_$c'/  dir_result = 'result_${c}_f0'/" \
        -e 's/^&list_salt$/\&list_salt\n  f_salt_current = 0\n  salt_ni = 0.025/' \
        "param_$c.txt" > "wrk_param_${c}_f0.txt"
done
