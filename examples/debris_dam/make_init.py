#!/usr/bin/env python3
"""examples/debris_dam の入力と設定ファイルの生成(make が呼ぶ)。

  python3 make_init.py            すべてのケースの入力(data_<地形>/)と設定(param_<ケース>.txt)、
                                  ケースの依存関係(deps.mk)を書く
  python3 make_init.py list       すべてのケース名を、計算できる順に 1 行ずつ出す
  python3 make_init.py form       前半(天然ダムの形成と湛水。formation.md)のケース名を出す
  python3 make_init.py breach     後半(越流・決壊・下流の洪水。breach.md)のケース名を出す

計算は前半と後半に分かれる。前半のケースは、豪雨から崩壊・土石流・せき止めを経て、湛水が天端に届くころ
まで計算し、終わりの状態を保存する(f_state_save = 1。save_<ケース>/)。後半のケースは、その保存を
初期条件にして(f_state_restore = 2)、時刻を続けて越流・決壊・下流の洪水を計算する。堤体の形を与えたり、
計算を途中で切り替えたりはしない(後半で変えるのは、流入量・土砂の式の選び方・係数で、地形と格子は前半の
ままになる)。湛水量の比べは、盆地の幅を変えた地形で前半から計算する。

地形は解析式で与え、各格子のセル中心で標本化する(格子間隔を変えても同じ式)。x は本川を下る向き
(西端 0、東が下流)、y は本川の谷筋を 0 として北が正。入力ファイルは先頭行が北端。

  本川     谷底幅 WG の峡谷(谷壁の勾配 TW)。河床勾配 S0。合流点の上流 XB0〜XB1 は谷底が北へ広がる
           盆地(谷底幅 wb。ここに水がたまる)。下流の XV0〜XV1 で谷が開け、その先は幅 WC の低水路と、
           北岸の幅 WFP の氾濫原(集落。岸から離れるほど高い)になる。
  支流     x = XT で北から合流する。谷底幅 WT、谷壁 TW。谷底の勾配は合流点の SA から谷頭の SB へ
           直線的に増す。
  崩壊斜面 谷頭の上の、勾配 SR の平らな斜面(幅 WS × 長さ LS。谷頭とは長さ LF の漏斗でつながる)。
           厚さ DS の崩積土(土層)が載る。ここだけが土層で、ほかは侵食されない基盤。
  雨域     支流の谷底と崩壊斜面(谷壁には降らせない。谷壁の流出が斜面の縁だけを先に飽和させるのを
           避けるための簡略化)。
  家屋     氾濫原の、低水路の岸から 25〜115 m に 30 m おきの 4 列(建物の空隙率 gv = 0.5 のセル)。

地形の変種(GEOMS。感度のケース):
  dx       格子間隔。
  wb       盆地の谷底幅(WG なら峡谷のまま = 湛水量が小さい)。
  sk       合流点の下流 XK0〜XK1 の河床を急な区間にしたときの勾配(この例題のケースでは使わない。感度実験の入口)。

出力(data_<地形>/):
  z.txt          地盤高 (m)
  sd.txt         土層厚 (m)(崩壊斜面の崩積土。それ以外 0)
  hinit_q<Q>.txt 初期水深 (m)(本川の流量 Q の等流水深)
  prmap.txt      雨域(1: 降る。&list_precip の倍率 × 1 mm/h)
  gv.txt         建物の空隙率(家屋のセル 0.5、ほか 1)
  size.txt       nx ny dx(図化用)
設定: param.txt(前半の基本ケース。注釈つきの雛形)の行を差し替えて param_<ケース>.txt を書く。
"""
import os
import sys

import numpy as np

# ---------------------------------------------------------------- 領域と本川 (m)
LX, Y0, Y1 = 3000.0, -150.0, 650.0   # 領域(x: 0〜LX、y: Y0〜Y1)
S0 = 0.02                            # 本川の河床勾配
ZEND = 10.0                          # 下流端(x = LX)の河床高
WG = 40.0                            # 峡谷部の谷底幅
TW = 0.7                             # 谷壁の勾配(35°)
HCAP = 240.0                         # 北の谷壁の比高の上限(台地)
XB0, XB1, LB = 150.0, 700.0, 80.0    # 上流の盆地の区間と、幅の遷移の長さ
WB = 150.0                           # 盆地の谷底幅(基本)
XV0, XV1 = 1900.0, 2100.0            # 谷が開ける区間(この下流が集落)
WC = 20.0                            # 集落の区間の低水路の幅
WFP = 150.0                          # 氾濫原の幅(北岸)
HFP = 1.2                            # 氾濫原の比高(低水路の河床から岸の肩まで)
SFP = 0.01                           # 氾濫原の横断勾配(岸から離れると高い)
XK0, XK1 = 1000.0, 1400.0            # 合流点の下流の急な区間(地形の sk)
# ---------------------------------------------------------------- 支流と崩壊斜面 (m)
XT, WT = 900.0, 20.0                 # 合流点の x、支流の谷底幅
YH = 320.0                           # 谷頭の y(合流点は y = WG/2)
SA, SB = 0.20, 0.40                  # 支流の谷底の勾配(合流点 → 谷頭)
SR = 0.40                            # 崩壊斜面の勾配
LF, LS, WS = 60.0, 250.0, 200.0      # 漏斗の長さ、崩壊斜面の長さと幅
DS = 3.0                             # 崩積土の厚さ(崩壊斜面の土層)
# ---------------------------------------------------------------- 水理・土砂の定数(param.txt と対)
RN = 0.04                            # マニングの粗度
LAMBDA = 0.4                         # 空隙率
SY0 = 0.2                            # 比湧水量
HOUSE_ROWS = (25.0, 55.0, 85.0, 115.0)   # 家屋の列(低水路の北岸からの距離)
HOUSE_X = (2150.0, 2850.0)           # 家屋のある x の範囲
HOUSE_PITCH = 20.0                   # 家屋の長さ(列に沿う向き)と、隣の家屋との間隔(列ごとに半ピッチずらす)
HOUSE_W = 10.0                       # 家屋の幅(列を横切る向き)
GV_HOUSE = 0.5                       # 家屋のセルの空隙率
# ---------------------------------------------------------------- 計測と対策
PROBE_X = (600.0, 800.0, 880.0, 920.0, 1000.0, 1200.0, 2000.0, 2400.0)   # 計測点の x (m)
FLUX_X = (80.0, 1100.0, 1800.0, 2400.0)                                  # 流量測線の x (m)。上流の線は湖の外
CULV_XIN, CULV_XOUT = 600.0, 1200.0  # 仮排水路(暗渠)の呑口と吐口の x
CULV_B, CULV_D = 4.0, 3.0            # 断面の幅と高さ
CULV_RISE = 1.5                      # 呑口・吐口の敷高(河床からの高さ)

# ---------------------------------------------------------------- 地形
GEOM_DEFAULT = dict(dx=10.0,         # 格子間隔 (m)
                    sk=S0,           # 合流点の下流 XK0〜XK1 の勾配(S0 なら一様)
                    wb=WB)           # 合流点の上流 XB0〜XB1 の谷底幅(WG なら峡谷のまま)
GEOMS = {
    "g10": dict(),
    "g5": dict(dx=5.0),
    "g10s": dict(wb=WG),             # 峡谷だけ(湛水量が小さい)
    "g10l": dict(wb=300.0),          # 広い盆地(湛水量が大きい)
}
DT_PER_DX = 0.01                     # 時間刻み dt = 0.01 Δx (s)
Q_BASE = 40.0                        # 本川の流量 (m³/s)


def geom(name):
    """地形 name の諸元(GEOM_DEFAULT に GEOMS[name] を重ねたもの)。"""
    g = dict(GEOM_DEFAULT)
    g.update(GEOMS[name])
    return g


# ---------------------------------------------------------------- 時刻 (s)
# 前半は、湖の水位が天端に届くころ(越流の流れが堤体の下流へ出る前)で止めて保存する。後半はその時刻から続ける。
# 湖が天端に届く時刻は、天端までの湛水量から、せき止めのときに谷にある川の水を引いて流入量で割ると見積もれる
# (基本の地形 203 分、峡谷だけ 85 分、広い盆地 358 分)。計算では 206・87・361 分に届き、保存の時点の水位は天端の
# 0.15 m 下・0.5 m 下・5 cm 上(広い盆地も、越流の流れはまだ堤体の下流に出ていない。堤体の直下の流量 0.003 m³/s)。
# 保存して続けても、止めずに計算したのと同じになる
T_FORM = 1800                        # 堤体ができるまで(30 分。前半の感度のケース)
T_SAVE = 12000                       # 前半の保存(200 分)
T_SAVE_SMALL = 4800                  # 同、峡谷だけの地形(80 分)
T_SAVE_LARGE = 21900                 # 同、広い盆地の地形(365 分)
T_CHAIN = 16200                      # 仮排水路(前半から続けて計算する)と、後半の基本ケースの終わり(270 分)
T_AFTER = 3 * 3600                   # 決壊のあとの計算の長さ(3 時間)

# ---------------------------------------------------------------- 粒度の幅(混合粒径と土石流の併用)
# 崩積土を 1・5・40 cm の 3 つの粒径階(割合 0.50・0.30・0.20。平均 10 cm)にする。代表粒径 10 cm の単一粒径の
# ケースと比べる(40 cm の粒径階は、決壊のあとの流量 40 m³/s ではほぼ動かない)
MIX10 = ((0.01, 0.05, 0.40), (0.50, 0.30, 0.20), 0.4)    # 交換層の厚さは最も粗い粒径(既定の「D90 の 2 倍」= 0.28 m はそれより薄い)
BMIX_OUT = "f_out_bmix = 1            ! 交換層の粒径階ごとの割合と、表層の平均粒径 Dm"
D10 = {"db_d50": "0.1", "fluv_d50": "0.1"}               # 代表粒径 10 cm
SEL2_LINE = ("f_dbsel = 2                 ! 土石流の式の侵食を動ける粒径階に限る(粒径階ごとの侵食速度は"
             "変えない。かさの侵食速度が K3 倍)")


def mix_mean(mix):
    """粒度の平均粒径 (m)。"""
    return sum(d * f for d, f in zip(mix[0], mix[1]))


def mix_lines(mix):
    """混合粒径の行(粒径階の粒径、割合、交換層の厚さ)。"""
    d, f, la = mix
    out = ["f_bedmix = 1                ! 混合粒径(粒径階 × 交換層・下層)。土石流は粒径階ごとの組成を運ぶ",
           "bmix_d = %s   ! 粒径階の粒径 (m)" % ", ".join("%g" % v for v in d),
           "bmix_frac0 = %s   ! 割合(平均 %.1f cm)" % (", ".join("%g" % v for v in f), 100 * mix_mean(mix))]
    if la is not None:
        out.append("bmix_la = %g                ! 交換層の厚さ (m)。最も粗い粒径階の粒径" % la)
    return out


# ---------------------------------------------------------------- ケース
# 名前 → dict(geom: 地形, rep: 差し替える行 {キー: 値}, add: 足す行 {namelist 名: [行, ...]},
#              src: 再開の元のケース(後半。その保存を初期条件にする), save: 終わりの状態を保存するか,
#              t0・tt: 計算の始めと終わりの時刻 (s))。
# rep のキー "Q" は本川の流量(初期水深もこの流量の等流水深にする)、"Qin" は流入量だけを変える(後半の再開で
# 流入量を切り替える)。add は、その namelist の終わりの "/" の前に入れる(param.txt にない namelist は末尾に
# 新しく書く)。"culvert" は仮排水路の namelist(culvert_block)に置き換わる
def case(geom="g10", rep=None, add=None, src=None, save=False, tt=None, t0=0):
    return dict(geom=geom, rep=dict(rep or {}), add={k: list(v) for k, v in (add or {}).items()},
                src=src, save=save, tt=tt, t0=t0)


def restart(src, tt, rep=None, add=None, save=False):
    """後半のケース: ケース src の終わりの保存から、時刻を続けて計算する(src の差し替えた行と足した行を引き継ぎ、
    rep・add をその上に重ねる)。"""
    c = CASES[src]
    adds = {k: list(v) for k, v in c["add"].items()}
    for k, v in (add or {}).items():
        adds.setdefault(k, []).extend(v)
    return case(geom=c["geom"], rep=dict(c["rep"], **(rep or {})), add=adds, src=src, save=save,
                tt=tt, t0=c["tt"])


NO_DEBRIS = {"f_debris": "0", "f_slide": "0", "f_out_hs": "0", "f_out_fs": "0", "f_out_dmax": "0", "f_out_fmax": "0"}
CASES = {}
# ---- 前半: 天然ダムの形成と湛水(formation.md)
CASES["base"] = case(save=True, tt=T_SAVE)                                         # param.txt そのもの
CASES["drain"] = case(add={"&list_sysparam": ["fn_structure = '-'"], "culvert": []}, tt=T_CHAIN)   # 仮排水路
CASES["wet2"] = case(rep={"f_dbwet": "2"}, tt=T_FORM)                             # 保持水を授受しない
CASES["wet0"] = case(rep={"f_dbwet": "0", "f_dbunsat": "0"}, tt=T_FORM)           # 間隙水を連行しない
CASES["noflow0"] = case(rep={"f_slide_noflow": "0"}, tt=T_FORM)                   # 濃い混合体が載るセルも判定する
CASES["slide0"] = case(rep={"f_slide_seep": "0", "f_slide_wet": "0", "f_slide_noflow": "0", "slide_dmax": "0.0"},
                       tt=T_FORM)                                                 # 斜面安定判定の選択子を使わない
# 判定・流動化する深さの上限を土層の半分にする。はじめの飽和度は、崩壊の時刻が基本ケースと同じになる値
# (崩れる飽和度が 0.853 → 0.927 に上がる分。崩れるまでに要る水 14 mm を同じにする)
CASES["dmax15"] = case(rep={"slide_dmax": "1.5", "gw_sat0": "0.9035"}, tt=T_FORM)
CASES["g5"] = case(geom="g5", tt=T_FORM)                                          # 5 m 格子
CASES["fill_d10"] = case(rep=D10, save=True, tt=T_SAVE)                           # 粒径 10 cm(後半の粒径の比べの元)
CASES["fill_mix10"] = case(rep=D10, add={"&list_geomorph": mix_lines(MIX10), "&list_sysparam": [BMIX_OUT]},
                           save=True, tt=T_SAVE)                                  # 1・5・40 cm(同)
CASES["fill_small"] = case(geom="g10s", save=True, tt=T_SAVE_SMALL)               # 峡谷だけ(後半の湛水量の比べの元)
CASES["fill_large"] = case(geom="g10l", save=True, tt=T_SAVE_LARGE)               # 広い盆地(同)
FORM = tuple(CASES)
# ---- 後半: 越流・決壊・下流の洪水(breach.md)。前半の保存から続ける
CASES["breach"] = restart("base", T_CHAIN)
for name, q in (("breach_m1", "39.6"), ("breach_eps", "40.0001"), ("breach_p1", "40.4")):
    CASES[name] = restart("base", T_CHAIN, rep={"Qin": q})                        # 結果の幅(流入量だけを少し変える)
CASES["breach_q20"] = restart("base", 18000, rep={"Qin": "20"})                   # 流入量を 20 m³/s に切り替える
CASES["breach_q80"] = restart("base", 15600, rep={"Qin": "80"})                   # 同、80 m³/s
CASES["breach_nofluv"] = restart("base", 18000, rep={"f_fluvial": "0"})           # 掃流砂を併用しない
CASES["breach_imm0"] = restart("base", T_CHAIN, rep={"f_dbimm": "0"})             # 緩い勾配の平衡濃度の式を使わない
CASES["breach_delte"] = restart("base", 18000, rep={"db_delte": "0.0001"})        # 侵食係数 δe を 1/7 に
CASES["breach_d10cm"] = restart("fill_d10", 18000, save=True)                    # 粒径 10 cm の堤体
CASES["breach_mix10"] = restart("fill_mix10", 18000, save=True)                  # 1・5・40 cm の堤体
CASES["breach_mix10_sel2"] = restart("fill_mix10", 21600, add={"&list_geomorph": [SEL2_LINE]})   # 侵食を動ける粒径階に限る
CASES["breach_small"] = restart("fill_small", 9000)                               # 湛水量 小
CASES["breach_large"] = restart("fill_large", 27600)                              # 湛水量 大
# 決壊のあとの 3 時間: 土石流モデルと斜面安定判定を使わない構成(掃流砂だけ)で、本川の流量を流し続ける
# (流れに残っていた土砂は、復元のときにその場の河床に積もる)
CASES["after_one"] = restart("breach_d10cm", 18000 + T_AFTER, rep=dict(NO_DEBRIS, dt_file="600", dt_disp="1800"))
CASES["after_mix"] = restart("breach_mix10", 18000 + T_AFTER, rep=dict(NO_DEBRIS, dt_file="600", dt_disp="1800"))
BREACH = tuple(c for c in CASES if c not in FORM)


def copy_src(name):
    """保存の写しから始めるケースの元のケース(自分も保存する後半のケースは、元の保存を上書きしないように、
    元の save_<元>/ を save_<名前>/ に写してから始める。make が写す)。"""
    c = CASES[name]
    return c["src"] if c["src"] and c["save"] else None


def order():
    """計算できる順(元のケースを先に)。"""
    out = []
    def visit(n):
        if n in out:
            return
        if CASES[n]["src"]:
            visit(CASES[n]["src"])
        out.append(n)
    for n in CASES:
        visit(n)
    return out


def zf_axis(x, sk=S0):
    """本川の河床高。sk は XK0〜XK1 の区間の勾配(S0 なら一様)。"""
    x = np.asarray(x, dtype=float)
    zf0 = ZEND + S0 * LX + (sk - S0) * (XK1 - XK0)
    return zf0 - S0 * x - (sk - S0) * np.clip(x - XK0, 0.0, XK1 - XK0)


def village_frac(x):
    """集落の区間への遷移(峡谷 0 → 集落 1)。"""
    return np.clip((np.asarray(x, dtype=float) - XV0) / (XV1 - XV0), 0.0, 1.0)


def channel_half(x):
    """本川の低水路の半幅(峡谷 WG/2 → 集落 WC/2)。"""
    return WG / 2 + (WC / 2 - WG / 2) * village_frac(x)


def basin_north(x, wb=WB):
    """上流の盆地で、谷底が北へ広がる幅(XB0〜XB1 で wb − WG。両端は長さ LB で 0 へ)。"""
    x = np.asarray(x, dtype=float)
    return (wb - WG) * np.clip((x - XB0) / LB, 0.0, 1.0) * np.clip((XB1 + LB - x) / LB, 0.0, 1.0)


def trib_axis(y, sk=S0):
    """支流の谷筋〜崩壊斜面の軸の標高(y: 合流点 WG/2 から北へ)。"""
    y = np.asarray(y, dtype=float)
    yj = WG / 2
    t = np.clip(y - yj, 0.0, YH - yj)
    rise = SA * t + 0.5 * (SB - SA) * t * t / (YH - yj)
    s = y - YH
    return (zf_axis(XT, sk) + rise + SR * np.clip(s, 0.0, LF + LS)
            + TW * np.clip(s - (LF + LS), 0.0, None))


def trib_half(y):
    """支流の谷底〜漏斗〜崩壊斜面の半幅。"""
    s = np.asarray(y, dtype=float) - YH
    return np.where(s <= 0, WT / 2, WT / 2 + (WS / 2 - WT / 2) * np.clip(s / LF, 0.0, 1.0))


def terrain(x, y, sk=S0, wb=WB):
    """地盤高(堤体を除く)。本川の谷と、支流の谷・崩壊斜面の低い方。"""
    fv = village_frac(x)
    half = channel_half(x)
    yn = y - half - basin_north(x, wb)                      # 谷底(低水路)の北の縁からの距離
    wfp, hfp = WFP * fv, HFP * fv
    bank = np.minimum(hfp, TW * np.clip(yn, 0.0, None))     # 岸の法面(勾配 TW で氾濫原の高さまで)
    zn = np.where(yn <= wfp, bank + SFP * np.clip(yn, 0.0, None),
                  bank + SFP * wfp + TW * (yn - wfp))
    zn = np.minimum(np.where(yn <= 0, 0.0, zn), HCAP)
    zs = TW * np.clip(-y - half, 0.0, None)
    zmain = zf_axis(x, sk) + np.where(y >= 0, zn, zs)
    ztrib = trib_axis(y, sk) + TW * np.clip(np.abs(x - XT) - trib_half(y), 0.0, None)
    return np.where(y > WG / 2, np.minimum(zmain, ztrib), zmain)


def slab_mask(x, y):
    """崩積土の載る範囲(崩壊斜面)。"""
    s = y - YH
    return (s >= LF) & (s <= LF + LS) & (np.abs(x - XT) <= WS / 2)


def rain_mask(x, y):
    """雨域(支流の谷底・漏斗・崩壊斜面)。"""
    return (np.abs(x - XT) <= trib_half(y)) & (y > WG / 2) & (y - YH <= LF + LS)


def normal_depth(q, width):
    """幅の広い長方形断面の等流水深(マニング)。"""
    return (q * RN / (width * np.sqrt(S0))) ** 0.6


def grid(dx):
    nx = int(round(LX / dx))
    ny = int(round((Y1 - Y0) / dx))
    xc = (np.arange(nx) + 0.5) * dx
    yc = Y1 - (np.arange(ny) + 0.5) * dx
    return nx, ny, xc, yc


def house_mask(x, y, dx):
    """家屋のセル(氾濫原の 4 列。長さ HOUSE_PITCH × 幅 HOUSE_W の家屋を、列ごとに半ピッチずらして並べる。
    セル中心が家屋の中にあるセル。10 m 格子で 1 棟 2 セル、5 m 格子で 8 セル)。"""
    d = y - channel_half(x)
    m = np.zeros(x.shape, dtype=bool)
    inx = (x >= HOUSE_X[0]) & (x <= HOUSE_X[1])
    for k, yy in enumerate(HOUSE_ROWS):
        col = (np.floor(x / HOUSE_PITCH).astype(int) % 2) == (k % 2)
        m |= inx & col & (np.abs(d - yy) < HOUSE_W / 2)
    return m


def fields(name):
    """地形 name の格子と、地盤高・土層厚。返り値は (諸元, x, y, 地盤高, 土層厚)。"""
    g = geom(name)
    nx, ny, xc, yc = grid(g["dx"])
    x, y = np.meshgrid(xc, yc)
    z = terrain(x, y, g["sk"], g["wb"])
    sd = np.where(slab_mask(x, y), DS, 0.0)
    return g, x, y, z, sd


def initial_depth(g, x, y, q):
    """初期水深。本川の谷底(盆地は広がった谷底の全幅)の等流水深。"""
    half = channel_half(x)
    north = basin_north(x, g["wb"])
    return np.where((y > -half) & (y < half + north), normal_depth(q, 2 * half + north), 0.0)


def write_geom(name, flows):
    g, x, y, z, sd = fields(name)
    dx = g["dx"]
    nx, ny, xc, yc = grid(dx)
    d = f"data_{name}"
    os.makedirs(d, exist_ok=True)
    np.savetxt(f"{d}/z.txt", z, fmt="%.3f")
    np.savetxt(f"{d}/sd.txt", sd, fmt="%.3f")
    np.savetxt(f"{d}/prmap.txt", np.where(rain_mask(x, y), 1.0, 0.0), fmt="%.1f")
    np.savetxt(f"{d}/gv.txt", np.where(house_mask(x, y, dx), GV_HOUSE, 1.0), fmt="%.2f")
    for q in sorted(flows):
        np.savetxt(f"{d}/hinit_q{q:g}.txt", initial_depth(g, x, y, q), fmt="%.4f")
    with open(f"{d}/size.txt", "w") as f:
        f.write(f"{nx} {ny} {dx:g}\n")


def floor_rows(dx):
    """本川の谷底(峡谷部)の行番号(1 始まり。北端が 1)。"""
    nx, ny, xc, yc = grid(dx)
    return [j + 1 for j in range(ny) if abs(yc[j]) < WG / 2]


def inflow_block(dx, q):
    """上流端(西辺)の流入セル(本川の谷底)と流量の行。"""
    lines = [f"  inflow_cell(:,{k},1) = 1, {j}" for k, j in enumerate(floor_rows(dx), 1)]
    lines += [f"  inflow_val(:,1,1) = 0, {q:g}", f"  inflow_val(:,2,1) = 99999, {q:g}"]
    return "\n".join(lines)


def record_block(dx):
    """計測点(本川の谷筋)と流量測線の行。"""
    nx, ny, xc, yc = grid(dx)
    jm = int(np.argmin(np.abs(yc + dx / 2))) + 1      # 谷筋のすぐ南の行(y = −Δx/2)
    ix = lambda xx: int(xx / dx) + 1
    lines = ["  pbxytype = 0"]
    lines += [f"  pbxy(:,{n}) = {ix(xx)}, {jm}" for n, xx in enumerate(PROBE_X, 1)]
    lines += ["  flxytype = 0"]
    lines += [f"  flxy(:,{n}) = {ix(xx)}, {ny}, {ix(xx)}, 1" for n, xx in enumerate(FLUX_X, 1)]
    return "\n".join(lines)


def culvert_block(dx):
    """仮排水路(暗渠 1 本。呑口は堤体の上流、吐口は下流の、谷底の幅のセル)の行。"""
    ix = lambda xx: int(xx / dx) + 1
    rows = floor_rows(dx)
    lines = [f"culv_in_cell(:,{k},1) = {ix(CULV_XIN)}, {j}" for k, j in enumerate(rows, 1)]
    lines += [f"culv_out_cell(:,{k},1) = {ix(CULV_XOUT)}, {j}" for k, j in enumerate(rows, 1)]
    zin = float(zf_axis(CULV_XIN)) + CULV_RISE
    zout = float(zf_axis(CULV_XOUT)) + CULV_RISE
    lines += [f"culv_width(1) = {CULV_B:g}             ! 断面の幅 (m)",
              f"culv_height(1) = {CULV_D:g}            ! 断面の高さ (m)",
              f"culv_zin(1) = {zin:.2f}             ! 呑口の敷高(河床 + {CULV_RISE:g} m。平常の水位より高い)",
              f"culv_zout(1) = {zout:.2f}            ! 吐口の敷高",
              f"culv_length(1) = {CULV_XOUT - CULV_XIN:g}          ! 管路の長さ (m)"]
    return lines


def write_param(name):
    """param.txt(前半の基本ケースの注釈つきの雛形)の行を差し替えて param_<name>.txt を書く。
    基本ケース(base)は param.txt を使うので書かない。値を差し替えた行は、注釈を「基本ケースは …」に替える。"""
    if name == "base":
        return
    c = CASES[name]
    gname = c["geom"]
    add = {k: list(v) for k, v in c["add"].items()}
    dx = geom(gname)["dx"]
    dx0 = geom("g10")["dx"]
    nx, ny, xc, yc = grid(dx)
    rep = dict(c["rep"])
    q = float(rep.pop("Q", Q_BASE))
    qin = float(rep.pop("Qin", q))                 # 流入量だけを変える(初期水深は q のまま)
    rep.update({"dir_data": f"'data_{gname}'", "dir_result": f"'result_{name}'",
                "fn_hinit": f"'hinit_q{q:g}.txt'", "tt": f"{c['tt']}", "t0": f"{c['t0']}",
                "f_state_save": "1" if c["save"] else "0"})
    if c["save"] or c["src"]:
        rep["dir_save"] = f"'save_{name}'" if (c["save"] or not c["src"]) else f"'save_{c['src']}'"
    if c["src"]:
        add.setdefault("&list_sysparam", []).insert(
            0, f"f_state_restore = 2        ! save_{c['src']}(ケース {c['src']} の終わり)を初期条件にして時刻を続ける")
    if dx != dx0:
        rep.update({"dt": f"{DT_PER_DX * dx:g}", "nx": f"{nx}", "ny": f"{ny}",
                    "dx": f"{dx:g}", "dy": f"{dx:g}"})
    if "culvert" in add:
        add.pop("culvert")
        add["&list_struct_culvert"] = culvert_block(dx)
    lines = open("param.txt", encoding="utf-8").read().splitlines()
    out = [f"! このファイルは make_init.py が param.txt から生成する(ケース {name})。編集は param.txt と make_init.py で"]
    done = set()
    skip = None
    cur = None                                      # いま読んでいる namelist の名前
    for line in lines:
        if skip:                                    # 差し替える namelist の本体を読み飛ばす
            if line.strip() == "/":
                out.append("/")
                skip = None
                cur = None
            continue
        head = line.strip()
        if head.startswith("&"):
            cur = head.split()[0]
        elif head == "/":
            out += ["  " + a for a in add.pop(cur, [])]
            cur = None
        if cur == "&list_bound_inflow" and head.startswith("&") and (qin != Q_BASE or dx != dx0):
            out += [line, inflow_block(dx, qin)]
            skip = True
            continue
        if cur == "&list_record" and head.startswith("&") and dx != dx0:
            out += [line, record_block(dx)]
            skip = True
            continue
        key = line.split("=")[0].strip() if "=" in line and not line.lstrip().startswith("!") else None
        if key in rep:
            lhs, _, tail = line.partition("=")
            old = tail.split("!", 1)[0].strip()
            if old != rep[key]:                     # 値が同じなら行(注釈も)をそのまま残す
                line = f"{lhs}= {rep[key]}"
                line = f"{line:<27} ! 基本ケースは {old}"
            done.add(key)
        out.append(line)
    missing = set(rep) - done
    if missing:
        sys.exit(f"param.txt has no line for {sorted(missing)} (case {name})")
    for nl, rows in add.items():                    # param.txt にない namelist
        out += ["", nl] + ["  " + a for a in rows] + ["/"]
    with open(f"param_{name}.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def case_flow(name):
    """初期水深を決める本川の流量 (m³/s)。"""
    return float(CASES[name]["rep"].get("Q", Q_BASE))


def case_inflow(name):
    """上流端から入れる流量 (m³/s)。"""
    return float(CASES[name]["rep"].get("Qin", case_flow(name)))


def write_deps():
    """make が読むケースの一覧と依存関係(後半のケースは、元のケースの計算が済んでから)。"""
    out = ["# make_init.py が書く(編集しない)",
           "CASES_ALL = " + " ".join(order()),
           "CASES_FORM = " + " ".join(FORM),
           "CASES_BREACH = " + " ".join(BREACH)]
    for n in order():
        c = CASES[n]
        if c["src"]:
            out.append(f"result_{n}/Z9998.bil: result_{c['src']}/Z9998.bil")
        if copy_src(n):
            out.append(f"COPY_{n} = {copy_src(n)}")
    with open("deps.mk", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def main():
    args = sys.argv[1:]
    for key, names in (("list", order()), ("form", FORM), ("breach", BREACH)):
        if args and args[0] == key:
            print("\n".join(names))
            return
    flows = {}
    for name, c in CASES.items():
        flows.setdefault(c["geom"], set()).add(case_flow(name))
    for gname, qs in flows.items():
        write_geom(gname, qs)
    for name in CASES:
        write_param(name)
    write_deps()


if __name__ == "__main__":
    main()
