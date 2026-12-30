##############################################################
#
# 測線の流量の時間変化を、計算結果のディレクトリどうしで重ねて比べる
# (チュートリアル 4: new_case。自分のケースにも、そのまま使えます)
#
# 使い方(ケースのディレクトリで)
#
#  gnuplot -c Plot_compare.plt 4 result result_rain
#    測線 4 の流量を、result と result_rain で比べる。最大値も書き込む。
#    ディレクトリは 1 つでも、3 つ以上でもよい。
#    表示した後は、ターミナルで Enter を押すと終わる
#
#  gnuplot -c Plot_compare.plt 2 result ref=59.8
#    手で計算した流量 (m3/s) を、破線で重ねる
#
#  gnuplot -c Plot_compare.plt 4 result result_rain compare.png
#    .png で終わる名前を書くと、窓を出さずに、その名前の画像に保存する
#
##############################################################

# ラベルの言語("en" か "ja")。README の図は Fig_new_case.sh が両方で描く
if (!exists("lang")) { lang = "en" }
ja = (lang eq "ja")

if (ARGC < 2) {
  print "usage: gnuplot -c Plot_compare.plt TRANSECT DIR [DIR ...] [ref=VALUE] [NAME.png]"
  exit
}

# 引数を読む: 1 つ目 = 測線の番号。残り = ディレクトリ・ref=値・画像の名前(順は自由)
no = int(ARG1)
array dir[8]
n = 0
ref = 0.0
png = ""
do for [k=2:ARGC] {
  a = value("ARG".k)
  len = strlen(a)
  if (len > 4 && a[len-3:len] eq ".png") { png = a } else {
    if (len > 4 && a[1:4] eq "ref=") { ref = real(a[5:len]) } else {
      n = n + 1
      dir[n] = a
    }
  }
}
csv(k) = sprintf("%s/fluxes/flux%04d.csv", dir[k], no)

# 結果のファイルが見つからないときは、いまいる場所を添えて知らせる
do for [k=1:n] {
  if (system("test -s '".csv(k)."' && echo ok || true") ne "ok") {
    print "cannot find ".csv(k)." from ".system("pwd")."  (check the place with pwd and ls)"
    exit
  }
}

if (png ne "") {
  set terminal pngcairo size 760,440 font ",11"
  set output png
}

# 最大値を調べる(列: 1 = 時刻 (hour)、2 = 時刻 (min)、3 = 流量 (m3/s))
set datafile separator comma
array tmax[8]
array qmax[8]
top = ref
do for [k=1:n] {
  stats csv(k) using 2:3 nooutput
  tmax[k] = STATS_pos_max_y
  qmax[k] = STATS_max_y
  top = (qmax[k] > top) ? qmax[k] : top
}

array col[8] = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
set border 3 lc rgb "#666666"
set tics nomirror
set grid lt 1 lw 1 lc rgb "#e4e3df"
set key tmargin right horizontal noenhanced
if (n == 1) { unset key }           # 1 つだけのときは、表題に名前を書く
set xlabel ja ? "時間 (min)" : "time (min)"
set ylabel ja ? "流量 (m^3/s)" : "discharge (m^3/s)"
set title sprintf(ja ? "測線 %d の流量" : "Discharge at transect %d", no) \
    .((n == 1) ? "  (".dir[1].")" : "") noenhanced
set autoscale xfix
set yrange [-0.02*top:top*1.15]     # 0 の線が枠に重ならないように、下に少し空ける

# 最大値(線の頂点の上)と、手で計算した値(破線)
do for [k=1:n] {
  set label k sprintf(qmax[k] < 100 ? "%.1f" : "%.0f", qmax[k]) at tmax[k], qmax[k] center offset 0,0.8
}
if (ref > 0) {
  set arrow 1 from graph 0, first ref to graph 1, first ref nohead dt 2 lw 1.5 lc rgb "#666666"
  set label 9 sprintf(ja ? "手計算 %.1f" : "by hand %.1f", ref) at graph 0.99, first ref right offset 0,0.8
}

plot for [k=1:n] csv(k) using 2:3 with lines lw 2 lc rgb col[k] title dir[k]

if (png eq "") { pause -1 "Press Enter to quit" }
