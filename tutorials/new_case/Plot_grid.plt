##############################################################
#
# 分布のファイル 1 つを、セル番号の目盛りの地図にする
# (チュートリアル 3: new_case。自分のケースにも、そのまま使えます)
#
# 使い方(ケースのディレクトリで)
#
#  gnuplot -c Plot_grid.plt result/Z0000.txt
#    計算に使われた標高。測線(赤い矢印。右岸 → 左岸)とプローブ(黒い点)も重ねる。
#    表示した後は、ターミナルで Enter を押すと終わる
#
#  gnuplot -c Plot_grid.plt result/H9999.txt
#    最大水深。ほかの分布のファイル(テキスト)も、同じように描ける
#
#  gnuplot -c Plot_grid.plt result/Z0000.txt terrain.png
#    2 つ目に .png の名前を書くと、窓を出さずに、その名前の画像に保存する
#
# 横の目盛りは西から数えた列の番号 i、縦の目盛りは北から数えた行の番号 j で、どちらも
# 1 から始まる。窓の上でマウスを動かすと、窓の下の端に、その場所の番号が出る
# (小数で出るので、四捨五入する)。値が 0 のセルは白のままにする。
#
##############################################################

# ラベルの言語("en" か "ja")。README の図は Fig_new_case.sh が両方で描く
if (!exists("lang")) { lang = "en" }
ja = (lang eq "ja")

if (ARGC < 1) {
  print "usage: gnuplot -c Plot_grid.plt result/Z0000.txt [NAME.png]"
  exit
}
file = ARG1
png = (ARGC >= 2) ? ARG2 : ""
dir  = system("dirname '".file."'")
name = system("basename '".file."'")

# ファイルが見つからないときは、いまいる場所を添えて知らせる
if (system("test -s '".file."' && echo ok || true") ne "ok") {
  print "cannot find ".file." from ".system("pwd")."  (check the place with pwd and ls)"
  exit
}

if (png ne "") {
  set terminal pngcairo size 760,440 font ",11"
  set output png
}

# 列と行の数
stats file matrix nooutput
nx = STATS_size_x
ny = STATS_size_y

# 色: 標高は薄い茶 → 濃い茶、水深などは薄い青 → 濃い青
if (name[1:1] eq "Z") {
  set palette defined (0 "#f4efe4", 1 "#cfc0a3", 2 "#9c8867", 3 "#5f4f38")
} else {
  set palette defined (0 "#cce3fd", 1 "#84b9f3", 2 "#338ced", 3 "#1b64be", 4 "#0e3d7e")
}
unit = name[1:1] eq "Z" ? (ja ? "標高 (m)" : "elevation (m)") \
     : name[1:1] eq "H" ? (ja ? "水深 (m)" : "depth (m)") \
     : name[1:1] eq "V" ? (ja ? "流速 (m/s)" : "velocity (m/s)") : ""

set size ratio -1
set xrange [0.5:nx+0.5]
set yrange [ny+0.5:0.5]
set border lc rgb "#666666"
set tics out nomirror
set key tmargin right horizontal
set style textbox opaque noborder fillcolor "#ffffff" margins 0.5,0.5
set xlabel ja ? "列の番号 i(西 → 東)" : "column number i (west to east)"
set ylabel ja ? "行の番号 j(北 → 南)" : "row number j (north to south)"
set cblabel unit offset 1,0
set title file noenhanced offset 0,0.5

# 測線とプローブの位置は、同じディレクトリの summary.csv から読む(計測していなければ描かない)
sumcsv = dir."/summary.csv"
nflux  = int(system("grep -s -c '^flux'  '".sumcsv."' || true") + 0)
nprobe = int(system("grep -s -c '^probe' '".sumcsv."' || true") + 0)
flux  = "< awk -F, '$1==\"flux\"  {print $2, $7, $8, $9-$7, $10-$8}' '".sumcsv."'"
probe = "< awk -F, '$1==\"probe\" {print $2, $7, $8}' '".sumcsv."'"

plot file matrix using ($1+1):($2+1):($3 == 0 ? NaN : $3) with image notitle, \
     for [k=1:(nflux > 0)] flux using 2:3:4:5 with vectors head filled lw 2 lc rgb "#ec4647" \
         title (ja ? "測線(右岸 → 左岸)" : "transect (right to left bank)"), \
     for [k=1:(nflux > 0)] flux using 2:3:(sprintf("%d", $1)) with labels boxed offset -1.2,0.8 notitle, \
     for [k=1:(nprobe > 0)] probe using 2:3 with points pt 7 ps 1.6 lc rgb "#ffffff" notitle, \
     for [k=1:(nprobe > 0)] probe using 2:3 with points pt 7 ps 1.1 lc rgb "#191919" \
         title (ja ? "プローブ" : "probe")

if (png eq "") { pause -1 "Press Enter to quit" }
