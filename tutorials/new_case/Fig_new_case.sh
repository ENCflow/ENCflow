#!/bin/bash
# チュートリアル本文(README.md・en/README.md)の図 figs/*.png・en/figs/*.png を描き直す。
#   使い方: ./Fig_new_case.sh   (要 gnuplot・python3 と、ビルド済みの ../../bin/encflow)
# 本文の手順と同じことを、wrk_mycase/(Step 1・2)と wrk_valley/(Step 3)の中で行う。編集した後の
# 設定には、答え合わせ用の param_rain.txt・param_valley.txt を使う。作図も、読者が使う Plot_compare.plt と
# Plot_grid.plt で行い、ラベルの言語だけを lang で切り替える。計算済みの結果があれば、計算を飛ばして
# 描画だけを行う(計算し直すときは、wrk_mycase・wrk_valley を消してから実行する)。
# ../chichibu の param_step5.txt か標高のデータを変えたときは、param_rain.txt・param_valley.txt(日英)と
# 本文の数字も直す(developer.md §270.6)。
set -eu
cd "$(dirname "$0")"
here=$(pwd)
mkdir -p figs en/figs

# --- Step 1・2: 秩父の写しと、雨を半分にした計算 ---
mkdir -p wrk_mycase
cd wrk_mycase
ln -sf ../../../bin/encflow .
cp ../../chichibu/param_step5.txt param.txt
cp ../param_rain.txt .
cp -R ../../chichibu/data_chichibu .
[ -f result/summary.csv ] || ./encflow param.txt
[ -f result_rain/summary.csv ] || ./encflow param_rain.txt
for lang in ja en; do
  out=$here/figs; [ "$lang" = en ] && out=$here/en/figs
  gnuplot -e "lang='$lang'" -c ../Plot_compare.plt 4 result result_rain "$out/step2_compare.png"
done
cd "$here"

# --- Step 3: 手で作った谷 ---
mkdir -p wrk_valley
cd wrk_valley
ln -sf ../../../bin/encflow .
cp ../param_valley.txt param.txt
python3 ../make_valley.py
[ -f result/summary.csv ] || ./encflow param.txt
for lang in ja en; do
  out=$here/figs; [ "$lang" = en ] && out=$here/en/figs
  gnuplot -e "lang='$lang'" -c ../Plot_grid.plt result/Z0000.txt "$out/step3_terrain.png"
  gnuplot -e "lang='$lang'" -c ../Plot_grid.plt result/H0004.txt "$out/step3_depth.png"
  gnuplot -e "lang='$lang'" -c ../Plot_compare.plt 2 result ref=59.8 "$out/step3_hydro.png"
done
echo "generated figures in figs/ and en/figs/"
