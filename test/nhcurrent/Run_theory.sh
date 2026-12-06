#!/bin/bash
# nhcurrent の理論との検定: 順流・静水・逆流の非静水圧(param.txt・param_0.txt・param_c.txt)と、順流・逆流の
# 静水圧(param_h.txt・param_hc.txt)の 5 構成、時間刻みを半分にした 3 構成(param_dt.txt・param_c_dt.txt・
# param_hc_dt.txt)、鉛直加速度の移流項つき(f_nh_advection = 1)の 3 構成(param_adv.txt・param_c_adv.txt・
# param_c_adv_dt.txt)、時間中心(f_time_center = 1)の 4 構成(param_tc.txt・param_c_tc.txt と、時間刻みを半分にした
# param_tc_dt.txt・param_c_tc_dt.txt)を回し、Check_nhcurrent.py で、測った波数をその構成の分散関係と、時間刻みによる
# 振幅の変化を線形解析の式と比べ、時間中心の構成の振幅が時間刻みで変わらないことを確かめる
#   ./Run_theory.sh     (逐次・1 スレッドで約 110 分。Check_nhcurrent.py は numpy を使う)
# 回帰テスト(reference との比較)は ./Run.sh。図は検定のあと python3 Fig.py
sdir=$(dirname "$(readlink -f "$0")")
cd "$sdir" || exit 1
../Scripts/Check_mode.sh serial || exit 1
for p in param param_0 param_c param_h param_hc param_dt param_c_dt param_hc_dt param_adv param_c_adv param_c_adv_dt \
         param_tc param_c_tc param_tc_dt param_c_tc_dt; do
    ./encflow $p.txt > Screen_$p.log 2>&1 \
        || { echo "ERROR: $p.txt run failed (see Screen_$p.log)" >&2; exit 1; }
done
python3 ./Check_nhcurrent.py || exit 1
