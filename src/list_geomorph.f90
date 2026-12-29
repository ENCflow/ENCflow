module list_geomorph
  ! 地形変化条件設定ファイル(namelist)の読み込み。
  ! この層は生の値(未指定 = 型宣言のデフォルトが番兵)を運ぶだけで、
  ! 解釈・補完・検証は m_geomorph が行う(list_* 層の共通契約)
  use m_sysparam, only : t_sysparam
  use m_parallel, only : par_info, par_stop
  implicit none
  private
  public :: t_list_geomorph
  public :: list_geomorph_read
  public :: nbmixmax

  integer, parameter :: nspstmax = 64  ! 水平層理の表 spl_strata の最大層数
  integer, parameter :: nbmixmax = 8   ! 混合粒径の粒径階の上限(f_bedmix。docs/mixed_sediment_plan.md §10 の 4)

  type t_list_geomorph
    ! --- 実行制御 ---
    real :: dt_geomorph = 0.0        ! 地形変化の更新時間間隔 (s)。0なら毎ステップ
    real :: morfac = 1.0             ! 加速係数(地形時間の加速。全プロセス共通)

    ! --- プロセス別フラグ(排他選択ではなく重ね合わせ。0:無効) ---
    ! 各プロセスは独立に有効化でき、calc は有効なものを順に適用する
    integer :: f_creep = 0           ! 斜面クリープ(線形拡散)(0:無効, 1:有効)
    real :: creep_d = 0.0            ! クリープ拡散係数 (m2/s)。0 = 既定 0.005 m2/yr(§62)
    real :: creep_hstar = 0.0        ! 深さ依存クリープの土層の減衰厚 H_c (m。§89.8)。0 = 従来の z の
                                     ! 線形拡散(sd は不変・裸岩も拡散)。> 0: 流量に供給側(高い側)
                                     ! セルの 1 − exp(−sd/H_c) を掛け、z と sd を共動更新(土層だけが動く)
    real :: creep_diagratio = 1.0 / 3.0  ! クリープの斜め配分 d(既定 1/3 = 8 近傍の 9 点で離散化誤差が
                                     ! 等方。0 = 4 近傍の 5 点 = 2026-11-05 以前の既定。§96)

    integer :: f_fluvial = 0         ! 掃流砂 Exner(河床の浸食・堆積)(0:無効, 1:有効)
    integer :: f_qbform = 1          ! 流砂量式(1:芦田・道上, 2:MPM)
    real :: fluv_d50 = 0.0           ! 代表粒径 (m)。0 = 既定 0.01(§62)
    real :: fluv_tausc = 0.05        ! 限界無次元掃流力 τ*c
    real :: fluv_porosity = 0.4      ! 河床の空隙率 λ
    real :: fluv_sgrav = 1.65        ! 土粒子の水中比重 s = (ρs - ρ)/ρ
    real :: fluv_dzmax = 0.05        ! 1エッジ・1更新の河床変動上限 (m)
    real :: fluv_diagratio = 0.5857864376  ! 斜め方向の通過幅配分(= 2/(2+√2)。
                                     ! m_swflow_enc の p_diagratio と同値の既定)
    integer :: fluv_bcfeed = 0       ! 開境界の掃流砂給砂(0:流入は無給砂,
                                     ! 1:平衡給砂。流出は常に容量輸送)
    real :: fluv_bcfeed_fac = 1.0    ! 容量給砂の倍率(fluv_bcfeed = 1 のとき。0 = 無給砂、0.5 = 半給砂、
                                     ! >1 = 過給砂。流出側には掛けない。§84.9)
    real :: fluv_taufac = 1.0        ! 有効掃流力の比 f_τ(流砂量式に渡す τ* =
                                     ! f_τ × 全抵抗の τ*。砂堆・植生の形状抵抗を
                                     ! 除く簡略分離。1 = 分離なし。§84.3)
    real :: sed_rn = 0.0             ! 砂粒の粗度 n_s(マニング則。m^(-1/3) s。0 = 使わない)。掃流砂と
                                     ! 浮遊砂の巻き上げの τ* を、流れの粗度 n の代わりに min(n, n_s) で
                                     ! 求める。fluv_taufac(≠ 1)・f_taupart とは排他。§212)
    character(len=256) :: fn_vegturb = ""  ! 幹の後流の乱れが砂に足すせん断の係数 c_t の分布ファイル(無次元。>= 0)。
                                     ! 掃流砂と浮遊砂の巻き上げのせん断速度の 2 乗に c_t U² を足す。空 = なし。§208)
    integer :: f_taupart = 0         ! 急勾配礫床の抵抗分割(0: なし、1: 相対水深 h/D84 の係数
                                     ! φ = (1 + 6.76 (h/D84)^(−5/3))^(−e/2) を流砂量式に渡す τ* に
                                     ! 掛ける。Rickenmann & Recking 2011、Nitsche ら 2011。
                                     ! fluv_taufac(≠ 1)とは排他。§89.30)
    real :: fluv_d84 = 0.0           ! 抵抗分割の D84 (m)。0 = 2.2 × fluv_d50
    real :: taupart_e = 1.5          ! 抵抗分割の指数 e(Nitsche ら 2011 の 1.5)
    integer :: fluv_route = -1       ! 掃流砂の 8 方向の配分(1: 浅水流の辺の水の流量に沿う = q_b/q_w × 辺の水の
                                     ! 流量。向きの補正の成分だけ幾何の通過幅。0: 幾何の通過幅 fluv_diagratio。
                                     ! -1: 自動 = 1。波浪場の掃流砂 f_wfsed = 1 のときだけ 0。§152.3・§152.10)
    integer :: fluv_stepcap = 0      ! 上り段差の掃流力の上限(0:なし, 1:流れが供給側の水深の半分より高い段を
                                     ! 上る辺で、辺の掃流力を供給側セル自身の値で頭打ち。§152.2)
    integer :: fluv_slope = 0        ! 河床勾配による流砂方向補正(0:なし, 1:長谷川型
                                     ! q⃗ = q_b(t̂ − γ∇z)、γ = √(τ*c/(μs μk τ*))。§84.3)
    real :: fluv_mus = 1.0           ! 静止摩擦係数 μs(既定 1.0 = Asahi ら 2013 式 (22)、
                                     ! Hasegawa 1984 に拠る。2026-10-21 照合 §84.12)
    real :: fluv_muk = 0.45          ! 動摩擦係数 μk(既定 0.45 = 同上。Hasegawa 1989 は
                                     ! 概算に 0.7 を用いる)
    integer :: f_secflow = 0         ! 二次流による流砂方向補正(0:なし, 1:平衡型
                                     ! r = N* h κ、κ は流速場の流線曲率。§84.3)
    real :: sec_nstar = 7.0          ! N*(Engelund 型の河床近傍横断流速比の係数。既定
                                     ! 7.0 = Engelund 1974 / Asahi ら 2013 式 (18)。§84.12)
    real :: sec_rmax = 1.0           ! |r| の上限(急湾曲での h/R 比例則の打ち切り)
    real :: sec_vmin = 0.01          ! 曲率を評価する最小流速 (m/s)(未満は r = 0)
    integer :: sec_sat = 0           ! 急な湾曲での二次流の飽和(0:なし = 線形の r = N* h κ, 1:Blanckaert・
                                     ! de Vriend 2010 の非線形の補正 r = f(β) N* h κ。f_secflow と
                                     ! susp_secflow が共用する r に掛ける。§183)

    integer :: f_berode = 0          ! 側岸侵食(0:無効, 1:有効。f_fluvial=1 が必須)。
                                     ! 湿潤セルの水面より高い隣接セル(河岸面)を、
                                     ! 脚部セルの掃流力で後退させ、削った土砂を脚部へ
                                     ! 保存的に移す(以後の掃流砂が運ぶ)。§84.4
    real :: berode_kb = 0.0          ! 河岸の侵食速度係数 K_b (m/s)(必須 > 0。
                                     ! 後退速度 E_b = K_b (τ*/τ*c,b − 1)^m。校正値。
                                     ! 既定は置かない)
    real :: berode_tausc = 0.05      ! 河岸の限界無次元掃流力 τ*c,b
    real :: berode_m = 1.0           ! 超過掃流力のべき指数 m
    real :: berode_hcover = 0.0      ! 脚部の崖錐(崩落土塊 ht)がこの厚さで河岸面を完全に遮蔽する (m)。
                                     ! 脚部の τ* に (1 − ht/h_cover)⁺ を乗じる。0 = 遮蔽なし(既定)。
                                     ! f_rockfall(rf_bank=1)が前提。§84.17
    integer :: f_repose = 0          ! 安息角崩落(0:無効, 1:有効)。隣接セル間の勾配が
                                     ! tanφ_r を超えた分を高い側から低い側へ移す
                                     ! (保存形。乾湿を問わない。1 更新 1 スイープ)。§84.4
    real :: repose_phi = 0.0         ! 安息角 φ_r (deg)。0 = 既定 30(§62。slide_phi と同じ)
    real :: repose_relax = 0.5       ! 1 更新で緩和する超過勾配の割合(0〜1)
    integer :: f_rockfall = 0        ! 崩落と崖錐(0:無効, 1:有効。§48.7)。隣接セル間の高さ差
                                     ! (自由面)が rf_hc を超えた分を高い側から低い側へ移し
                                     ! (崩落。保存形)、低い側に崖錐の厚さ ht(出力 Ht)として
                                     ! 積む。崖錐は安息角 rf_phi で広がり、覆われたセルの乾式
                                     ! 侵食 f_splash を rf_ftalus 倍に抑える(崖錐の保護)
    real :: rf_hc = 0.0              ! 自由面(崖)の限界高さ H_c (m)(必須 > 0)
    real :: rf_phi = 0.0             ! 崖錐の安息角 (deg)。0 = 既定 35
    real :: rf_relax = 0.5           ! 1 更新で緩和する超過高さの割合(0〜1)
    real :: rf_ftalus = 0.0          ! 崖錐に覆われたセルの乾式侵食の倍率(> 0。崖錐の除去速度 =
                                     ! 崖の後退速度を律する)。0 = 既定 0.3
    real :: rf_hmin = 0.0            ! 崖錐が安息角で動く最小厚さ h_min (m)(薄い崖錐はその場に
                                     ! 留まる = 微量の崖錐が斜面中に散らばる人工物を防ぐ)。0 = 既定 0.01
    real :: rf_fface = -1.0          ! 崖錐に支えられた面(崖錐律速の後退)の方式(§48.7)。0 以上で有効
                                     ! (rf_rc > 0 が前提): 安息角より急な落差の先(脚部)が崖錐 ht >= h_min
                                     ! に覆われたセルの乾式侵食 E を rf_fface 倍にし、崩落を「面の頂の柱が
                                     ! 脚部まで落ちる」形(柱の崩落)にする = 垂直な面が 1 セルずつ後退し、
                                     ! 崖錐の除去が後退を律する。負 = 無効(既定。窓版の崩落)
    real :: rf_uc = 0.0              ! 限界張り出し量 u_c (m)(§48.7。支え方式と spl_strata が前提)。正なら、
                                     ! 面の頂の柱は、柱より軟らかい脚部(安息角より急な落差の先。層理の倍率が
                                     ! 柱より大きい)の岩盤が前回の埋没以降に乾式侵食で u_c 以上削られたときも
                                     ! 崩れる(H_w > H_c に加えて)= 下の軟層の削り込みでキャップが張り出して
                                     ! 落ちる形。0 = 無効(既定)
    real :: rf_rc = 0.0              ! 自由面の高さを測る窓の半径 r_c (m)。0 = 隣接セル間の段差
                                     ! (Δx に依存)。正なら半径 r_c の窓で測った落差 H_w(測り方は
                                     ! rf_iso)を自由面の高さとし、崖錐の安息角より急なエッジで
                                     ! H_w > H_c の超過分(そのエッジの安息角超過を上限)を移す
    integer :: rf_iso = 2            ! 自由面の高さを斜面の向きによらず測る(§197)。2(既定)=
                                     ! 窓版は半径 r_c の円板の中の最大の落差(円板の中のセルと、
                                     ! 円の上の点を双一次補間で読む。§197.11・§197.12)、隣接版は
                                     ! 限界高さをエッジの長さに比例(対角 H_c·√2)させる(平面の
                                     ! 斜面の限界勾配が軸方向と対角方向で一致)。
                                     ! 1 = 窓版は窓のセルへの落差に min(1, r_c/d)(d = セルまでの
                                     ! 距離)を掛けた最大(凸の肩で r_c より遠いセルの換算が落差を
                                     ! 大きく見積もり、対角方向で大きく出る)、隣接版は 2 と同じ。
                                     ! 0 = 以前の版の既定(nint(r_c/Δx) セルの正方形の窓の最低点・
                                     ! 隣接セルの段差。対角方向の斜面で自由面の高さが √2 倍に出る)
    integer :: rf_bedrock = 0        ! 基岩の崩落(0:無効, 1:有効。§48.7)。1 なら供給側(高い側)に
                                     ! sd <= 0 の基岩も許し、共有の供給量制限(sd による頭打ち)を
                                     ! 使わずに移す: 供給側は z を下げ(sd・崖錐は上から先に減る)、
                                     ! 受け手は z・sd・崖錐 ht を同じ量だけ積む。溶食で裾を切られた
                                     ! 石灰岩の壁など、土層 sd の下の基岩 z − sd が崩れる場合に使う
    integer :: rf_bank = 0           ! 河岸モード(0:無効, 1:有効。§84.17)。1 なら (a) 水面下の段
                                     ! (供給側の地盤が受け手の水面より低い)は崩落の対象外、(b) 崖錐 ht
                                     ! は掃流砂・側岸侵食・安息角崩落の流出でも減る(崩落土塊の搬出)、
                                     ! (c) 定着(f_fixation)で H_c を H_c (1 + c_τ,b a) に上げる
    real :: rf_frac(1:nbmixmax) = -9999.0  ! 混合粒径(f_bedmix)で基岩の崩落(rf_bedrock = 1)のとき、基岩から
                                     ! 出る岩屑の粒径階ごとの割合(粒径階の数だけ。和 1。与件で既定なし。
                                     ! 番兵 -9999。段 2b。developer.md §123)
    integer :: f_fixation = 0        ! 定着(0:無効, 1:有効)。乾いたセルの定着度 a が
                                     ! 1 − exp(−t/T_fix) で育ち、供給側の限界掃流力を
                                     ! τ*c (1 + c_τ a) に上げる(標高・体積には触れない)。§84.6
    real :: fix_tfix = 0.0           ! 定着時間 T_fix (h。地形時間 = morfac 込み)(必須 > 0。
                                     ! 文献に標準値なし: Asahi ら 2013 の T_Land は出水の回帰
                                     ! 時間との比 0.025〜0.5 で蛇行、1 で発達せず。§84.12)
    real :: fix_ctau = 0.0           ! 定着時の限界掃流力の増分比 c_τ(必須 > 0。文献に標準値
                                     ! なし。Asahi ら 2013 は陸地化セルを領域から外す = c_τ → ∞)
    real :: fix_dzreset = 0.0        ! 定着面からの累積浸食深がこれを超えると a = 0 (m)。
                                     ! 0 = 既定 0.1(根系層の厚さの目安)
    real :: fix_cn = 0.0             ! 定着時の粗度(Manning n)の増分比 c_n。流れの摩擦項の n を
                                     ! n (1 + c_n a) にする(流砂の τ* は変えない。形状抵抗の分離)。
                                     ! 0 = 粗度に効かせない(既定)。§84.8
    real :: fix_tdec = 0.0           ! 冠水時の定着の減衰時間 T_dec (h。地形時間)。湿潤(h > dd)の間
                                     ! a ← a exp(−t/T_dec)(植生の枯死・表層の軟化)。0 = 減衰なし
                                     ! (既定 = 露出した砂州は浸食でしか定着を失わない)。§84.13
    real :: fix_ctau_bank = -1.0     ! 河岸侵食(f_berode)の河岸セルに効かせる定着の増分比 c_τ,b。
                                     ! 負 = fix_ctau と同じ(既定)、0 = 河岸には効かせない。§84.13

    integer :: f_suspend = 0         ! 浮遊砂(移流+浸食・沈降)(0:無効, 1:有効)
    integer :: f_esform = 1          ! 平衡濃度(巻き上げ量)の式(1:超過掃流力線形(簡易), 2:板倉・岸,
                                     ! 3:van Rijn の巻き上げ関数(強い流れの減衰つき。§214),
                                     ! 4:川の流砂量の式(van Rijn の簡易式)。流速・水深・粒径だけから決まる平衡の
                                     !   水深平均の濃度 C_e に近づける。粗度・susp_tausc・sed_rn は使わない。§255)
    real :: susp_d50 = 0.0           ! 浮遊砂の代表粒径 (m)。0 = 既定 0.0002(§62)
    real :: susp_wf = 0.0            ! 沈降速度 (m/s)。0 なら Rubey 式で d50 から導出
    real :: susp_tausc = 0.05        ! 浮遊の限界無次元掃流力 τ*c
    real :: susp_beta = 1.0          ! 沈降の底面濃度係数(c_b = β・C)
    integer :: f_suspbeta = 0        ! β の決め方(0: 一定 susp_beta, 1: 濃度の鉛直の指数分布から
                                     ! β = a/(1 − e^(−a))、a = w_f/(c_k κ u*)。c_k = susp_ck。§212)
    real :: susp_esa = 0.0           ! 巻き上げの係数。f_esform = 1: C_eq = esa・(τ*/τ*c - 1) の esa(0 = 既定 1e-4)、
                                     ! 4: 流砂量の式の α(0 = 既定 0.012 = 原式)、
                                     ! 3: 巻き上げ関数の α(0 = 既定 3.3e-4 = 原式)。2 では使わない
    integer :: susp_secflow = 0      ! 浮遊砂の二次流の輸送(0:なし, 1:平衡型。水深平均の流速に加えて
                                     ! α_s r (−v, u) で運ぶ。r = N* h κ は f_secflow と同じ sec_nstar・
                                     ! sec_rmax・sec_vmin で求める。f_suspend=1 が必須。§182)
    real :: susp_ck = -9999.0        ! 浮遊砂の鉛直拡散係数 ε = c_k κ u* h の c_k(α_s と β の濃度分布の a =
                                     ! w_f/(c_k κ u*))。−9999 = 既定 0.2 = 藤井ら 2009 の式 (9)。§182
    real :: susp_cmax = -9999.0      ! 浮遊砂の体積濃度 hs/(h + hs) の上限(超えた分はその場で河床へ。
                                     ! −9999 = 上限なし。0 < susp_cmax ≤ 1 − fluv_porosity。§183)
    real :: susp_disp_l = -9999.0    ! 浮遊砂の、流れの方向の分散の係数 α_L(D_L = α_L h u*。無次元。
                                     ! 省略 = susp_disp_t と同じ = 等方。§255)
    real :: susp_disp_t = -9999.0    ! 同じく、流れを横切る方向の混合の係数 α_T(D_T = α_T h u*。無次元。
                                     ! 省略 = 0。両方省略 = なし。§255)

    integer :: f_bedfines = 0        ! 河床の細粒分の帳簿(0:無効, 1:有効。f_suspend が必須。§84.10)
                                     ! 浮遊砂の浸食を河床に在庫する細粒分 s%sf(出力 Sf)に限る。
                                     ! 掃流砂(側岸侵食・崩落を含む)が動かす河床の細粒分は掃流砂と
                                     ! 一緒に運ばれる(等移動度。浮遊砂との交換は巻き上げ・沈降だけ)
    real :: fines_la = 0.0           ! 交換層厚 L_a (m)。利用可能率 f = min(1, sf/min(L_a, sd))。f_bedfines=1 で必須
    real :: fines_frac0 = 0.0        ! 初期の細粒分割合(sf = fines_frac0 × sd。0 = 粗粒のみ、1 = 細粒のみ)

    integer :: f_bedmix = 0          ! 混合粒径(掃流砂の粒径階 × 交換層 1 枚・下層 1 枚。0:無効, 1:有効。
                                     ! f_fluvial が必須。方針 6 の例外、docs/mixed_sediment_plan.md)
    real :: bmix_d(1:nbmixmax) = -9999.0      ! 粒径階の粒径 (m。細かい順。与えた個数 N = 2〜8。番兵 -9999)
    real :: bmix_frac0(1:nbmixmax) = -9999.0  ! 交換層の初期の割合(一様値。fn_bmix と排他)
    character(len=256) :: fn_bmix(1:nbmixmax) = ""     ! 交換層の初期の割合の分布ファイル(粒径階ごと)
    real :: bmix_sub0(1:nbmixmax) = -9999.0   ! 下層の初期の割合(一様値。未指定 = 交換層と同じ)
    character(len=256) :: fn_bmixsub(1:nbmixmax) = ""  ! 下層の初期の割合の分布ファイル(粒径階ごと)
    real :: bmix_la = 0.0            ! 交換層厚 L_a (m)。0 = 既定(初期の交換層の組成の D90 の 2 倍)
    integer :: bmix_hiding = 1       ! 遮蔽係数(1: 修正 Egiazaroff = 芦田・道上 1972 式 (31), 0: なし)

    integer :: f_wfsed = 0           ! 沿岸の波浪場(fn_wavefield)による掃流砂・浮遊砂の攪拌と
                                     ! Euler 平均流速 u^E での輸送(0:無効, 1:有効。段 W4。§90)。
                                     ! 波・流れの底面せん断の合成は Soulsby(1997)。fn_wave の
                                     ! 沿岸漂砂(CERC)とは同時に使えない
    real :: wfsed_facsk = -9999.0    ! 波の歪度による岸向きの輸送速度の係数 f_Sk(段 W5。
                                     ! u_a = (f_Sk S_k − f_As A_s) u_rms。−9999 = 既定 0.1 =
                                     ! XBeach の facua。0 で無効)
    real :: wfsed_facas = -9999.0    ! 同 非対称の係数 f_As(−9999 = 既定 0.1。0 で無効)
    integer :: f_wfsed_turb = 0      ! 砕波の乱れによる攪拌(0:なし, 1:波平均の乱れ = XBeach の
                                     ! turb = wave_averaged。底面の乱れ k_b を u_rms² + 1.45 k_b で
                                     ! 攪拌の軌道流速に足す。f_wfsed = 1 が必須。§90)
    integer :: f_wfswash = 0         ! 遡上域(swash)の輸送(0:なし, 1:あり。汀線の面の岸沖・沿岸の
                                     ! 正味の輸送 = Larson ら 2004・Larson & Wamsley 2007、遡上高 =
                                     ! Stockdon ら 2006。f_wfsed = 1・f_fluvial = 1 が必須。§90.21)
    real :: wfswash_kc = -9999.0     ! 岸沖の輸送係数 K_c(−9999 = 既定 1.6e-3 = Larson ら 2004 の
                                     ! 細砂の代表値)
    real :: wfswash_kl = -9999.0     ! 沿岸の輸送係数 K_l(−9999 = K_c と同じ = Larson & Wamsley 2007。
                                     ! 0 で沿岸の輸送なし)
    real :: wfswash_tanbe = -9999.0  ! 前浜の平衡勾配 tanβ_e(f_wfswash = 1 で必須。0 < tanβ_e < tanφ_m)
    real :: wfswash_phim = -9999.0   ! 動く粒子の摩擦角 φ_m (度)(−9999 = 既定 30 = Larson ら 2004)

    integer :: f_wash = 0            ! 斜面浸食(雨滴+面状。f_suspend が必須)(0:無効, 1:有効)
    real :: wash_kr = 0.0            ! 雨滴侵食係数(無次元。E_r = kr・降雨強度)
    real :: wash_kf = 0.0            ! 面状侵食係数 (m/s)(E_f = kf・(τ*/τ*c - 1))
    real :: wash_tausc = 0.05        ! 面状侵食の限界無次元掃流力 τ*c
    real :: wet_lw = 0.0             ! 湿潤侵食(f_suspend の巻き上げ・f_wash の剥離)の
                                     ! 剥離深を横方向に広げる相関長 ℓ_w (m)(0 = 無効)。
                                     ! 流路の流れは幅 ℓ_w の帯(リル幅)から削る =
                                     ! 1 セル幅の流路への集中に長さスケールを与え、
                                     ! ガリー間隔の格子収束を得る(§84.16)

    integer :: f_splash = 0          ! 乾式斜面侵食(無流水: 雨滴・サブグリッドリル)
                                     ! (0:無効, 1:有効)。乾燥セル(h <= dd)対象で
                                     ! f_wash(湿潤セル)と相補。剥離土砂は系外排出
                                     ! (開いた系。バッドランド・海食崖向け。§48)
    real :: spl_kr = 0.0             ! 雨滴(スプラッシュ)侵食係数(無次元。
                                     ! E1 = kr・(1 + ca・κ)・P。P: 地表到達降雨強度)
    real :: spl_ca = 0.0             ! 雨滴項の凹地形増幅長 (m)(κ = max(∇²z, 0))
    real :: spl_kt = 0.0             ! サブグリッドリル侵食係数(無次元。
                                     ! E2 = kt・(1 + cb・κ)・S^h・P)
    real :: spl_cb = 0.0             ! リル項の凹地形増幅長 (m)
    real :: spl_h = 1.0              ! リル項の勾配べき指数 h
    real :: spl_dzmax = 0.0          ! 1セル・1更新の侵食上限 (m)(0=無効。
                                     ! 正のフィードバック暴走の安全弁)
    real :: spl_lc = 0.0             ! 曲率 κ を評価する相関長 ℓ (m)(0 = 格子の 5 点
                                     ! ラプラシアン)。正なら z を標準偏差 ℓ のガウス核で
                                     ! 平滑化してから κ を取る(サブグリッドリルの集水
                                     ! スケール。谷間隔の選択と格子収束を与える。§48.3)
    real :: spl_zbase = -9999.0      ! 侵食基準面の標高 (m)(-9000 以下 = なし)。
                                     ! 崖下が海のとき海面を与える(z がこれを下回らない)
    integer :: spl_sgrad = 1         ! 勾配 S の評価(1: 最急降下 = 8 近傍への下り勾配の最大
                                     ! = 既定。稜線の頂のセルも両面の勾配で削れる。
                                     ! 0: 中央差分 = 2026-10-19 以前の挙動。§48.4)
    real :: spl_ksat = 0.0           ! 凹地形増幅の飽和曲率 κ_s (1/m)(§48.6)。正なら有効曲率
                                     ! κ̃ = κ / (1 + κ/κ_s) を増幅項 1 + c κ̃ に使う(κ ≪ κ_s で
                                     ! 従来と同じ、κ ≫ κ_s で 1 + c κ_s に飽和)。0 = 飽和なし(既定)
    real :: spl_diagratio = 1.0 / 3.0  ! 曲率 κ のラプラシアンと平滑化の核の斜め配分 d(既定 1/3 = 9 点で
                                     ! 離散化誤差が等方。0 = 5 点 = 2026-11-05 以前の既定。§96)
    real :: spl_strata(1:2,1:nspstmax) = -9999.0
                                     ! 水平層理(硬軟差)の表(§48.5)。列 k = (層の下端標高
                                     ! z_k [m], 侵食性倍率 f_k)。z_k は昇順、f_k >= 0
                                     ! (0 = 削れない硬層)。地表標高 z が z_k <= z < z_{k+1}
                                     ! の層にあるセルの E を f_k 倍する。最下層より下は 1。
                                     ! 番兵(z <= -9000)の手前までが有効。未指定 = 層理なし

    integer :: f_debris = 0          ! 土石流 E-D(高橋型平衡濃度)(0:無効, 1:有効)。
                                     ! f_suspend と排他(同一 hs 上の E-D 二重計上防止)。
                                     ! morfac=1 必須(イベント計算)。debris_plan.md §2.2
    real :: db_phi = 0.0             ! 土砂の内部摩擦角 (deg)。f_dbed>=1 または
                                     ! f_dbres=1,2 で必須(等価流体構成
                                     ! f_dbed=0 + f_dbres=4,5 では不使用)
    real :: db_delte = 0.0007        ! 侵食速度係数 δe(既定 0.0007 は、高橋・中川・山敷1991
                                     ! 京大防災研年報 34 B-2 が「従来他の実験や実際の土石流に
                                     ! 対して用いてきた」とする値。高橋・中川1991 新砂防 44(3) の
                                     ! 洞谷への適用値は 0.0001。debris_plan.md §1)
    real :: db_deltd = 0.05          ! 堆積速度係数 δd(Kanako 系の慣用値【要文献照合】)
    integer :: f_dbstop = 0          ! 停止条件の切替 (0:なし(E-D の ∝|V| のみ),
                                     ! 1:低速凝集 — vv<db_vstop で超過濃度を河床へ)
    real :: db_vstop = 0.05          ! 停止判定の速度閾値 (m/s)。f_dbstop=1 の凝集と
                                     ! f_dbres=1 の降伏判定(静止維持)が共有する
    real :: db_wstop = 0.0           ! 低速凝集の河床転換レート (m/s)。f_dbstop=1 で使用。0 = 既定 0.05
    integer :: f_dbres = 1           ! 抵抗則 (0:マニングのみ, 1:クーロン+マニング合成,
                                     ! 2:江頭構成則(降伏応力+粒子衝突・間隙流体の
                                     ! 層流抵抗。江頭ら1989 式(25)/Morpho2DH 式(17)(19)),
                                     ! 3:高橋・中川1991 石礫型(降伏 tanα'=0.45 +
                                     ! ダイラタント項 A'=4。濃度・相対水深で
                                     ! 石礫型/掃流状/泥流(マニング)を自動切替),
                                     ! 4:Voellmy 等価流体(降伏 μ + 乱流項 gV²/(ξh)。
                                     ! 岩屑なだれ・火砕流の実務標準(RAMMS/Titan2D 系)),
                                     ! 5:一定停止応力 τ_y + マニング合成(VolcFlow 型。
                                     ! 火砕流のランアウト・堆積形状の再現に実績))
    integer :: f_dbed = 1            ! E-D 式 (0:交換なし(等価流体モード: 移流・停止
                                     ! のみ。河床侵食を持たない火砕流・岩屑なだれ用),
                                     ! 1:高橋型平衡濃度への緩和(δe/δd。簡易形),
                                     ! 2:江頭・芦田1992 — E = |V|・C*・tan(θ−θe)。
                                     ! 流向勾配・パラメータ追加なし。Morpho2DH 式(5)-(7),
                                     ! 3:高橋・中川1991 式(12)(27) — 飽和床侵食+
                                     ! 慣性係数付き堆積。レートは δe/δd・q_T/d_L,
                                     ! 4:速度比例連行 E = δe・|V| — 雪崩・岩屑なだれの
                                     ! 走路連行(連行のみ。堆積は f_dbstop。連行可能層は
                                     ! sd(雪崩では雪の厚さ)。C >= db_cmin のセルのみ),
                                     ! 5:Hungr の連行則 E = E_r・h_t・|V|(Hungr 1995・
                                     ! McDougall & Hungr 2005 の DAN3D の形。E_r = db_er。
                                     ! h_t = h + hs。そのほかの扱いは 4 と同じ。
                                     ! developer.md §129))
    real :: db_er = 0.0              ! Hungr の連行則の成長率 E_r (1/m)。f_dbed=5 で使用
                                     ! (> 0 必須。1 m 進むごとの体積の増加率。連行域に
                                     ! 入る体積 V0 と出る体積 Vf、連行域の長さ L から
                                     ! ln(Vf/V0)/L と見積もる)
    real :: db_hent = 0.0            ! 連行する流動深の下限 (m)。f_dbed=4・5 で使用。
                                     ! h_t = h + hs がこれ未満のセルは連行しない
                                     ! (0 = 下限なし = 従来。流れの縁の薄い流れが
                                     ! 連行可能な層を取り込んで広がるのを止める。雪の
                                     ! 降伏応力 τ_c の流動深への換算 τ_c/(ρ g μ cosθ) が
                                     ! 目安。独自の簡略化。developer.md §129)
    integer :: f_dbmom = 0           ! 侵食・連行で加わる質量の運動量 (0:加わる質量は
                                     ! その場の流速を持って加わる(従来),
                                     ! 1:静止から加速する分を流れから引く — 質量の
                                     ! 相対的な増加率 ṁ/m を半陰の抵抗に足す
                                     ! (u ← u・m/(m + Δm)。f_dbed=1〜5。developer.md §129))
    real :: db_d50 = 0.0             ! 代表粒径 (m)。f_dbres=2,3 / f_dbed=3 で使用。0 = 既定 0.05
    real :: db_erest = 0.0           ! 粒子の反発係数 e(0〜1)。f_dbres=2 で使用。0 = 既定 0.85
                                     ! (材料固有値。文献に既定値なし)
    real :: db_cmin = 0.02           ! 江頭層流則を適用する濃度下限(これ未満は
                                     ! マニング則 = 希薄側の閉じ。層流則は C→0 で
                                     ! 発散するため必要な数値的切替。既定 2% は
                                     ! 高橋・中川1991 の泥流域判定(濃度2%以下)と整合)
    integer :: f_dbwet = 0           ! 間隙水の連行 (0:無視(水相は独立に保存。従来),
                                     ! 1:飽和床の連行 — 侵食で λ・s_b・Δz の間隙水を
                                     ! 地表水 h へ放出、堆積で埋没(高橋・中川1991
                                     ! 式(5)の源泉 i{c*+(1−c*)s_b} 形。Kanako 式(1)は
                                     ! s_b=1 の特別形)。gwflow とは併用不可
                                     ! (容量超過引き渡しと役割重複),
                                     ! 2:gwflow 併用の間隙水 — 堆積で増えた層の容量
                                     ! (sy0・Δz)をその場の地表水で直ちに満たし、
                                     ! 侵食で削られた層の間隙水 sy0・|Δz| を地下貯留
                                     ! から地表へ戻す(hg の範囲で)。gwflow 必須,
                                     ! 3:2 + 保持水 — 土と一緒に動く保持水
                                     ! (λ − sy0)・Δz も授受する(堆積で地表水から取り、
                                     ! 侵食・斜面崩壊・瞬時流動化で地表水へ戻す)。
                                     ! 堆積物は全間隙 λ の水を取り、飽和した土層が
                                     ! 崩れると濃度 C* の混合体になる。gwflow 必須、
                                     ! sy0 <= fluv_porosity。developer.md §28.17)
    real :: db_satbed = 1.0          ! 堆積層の飽和度 s_b(0〜1)。f_dbwet=1 で使用(2・3 では不使用)
                                     ! (高橋・中川1991 式(5)の記号。洞谷適用値は
                                     ! 勾配 21°以上で 0.8、以下で 1.0)
    integer :: f_dbunsat = 0         ! 不飽和床の侵食式(f_dbed=3 で使用。0:飽和床の式だけ(従来),
                                     ! 1:河床が不飽和のセルの侵食に、不飽和床の侵食式
                                     ! i = K sin^{3/2}θ {1 − s C (tanφ/tanθ − 1)}^{1/2}
                                     !     (tanφ/tanθ − 1)(C∞ − C) (h/d_L) √(g h)
                                     ! を使う(高橋・中川1991 新砂防 44(3) 式(10)。導出は
                                     ! 高橋・中川・山敷1991 京大防災研年報 34 B-2 式(8)〜(11))。
                                     ! 飽和の判定: 地下水計算ありは hg >= sy0・sd(飽和帯が地表に
                                     ! 届いている。容量の 0.1 % 以内の不足は届いたとみなす。§28.20)、
                                     ! なしは db_satbed >= 1。developer.md §28.18)
    real :: db_kunsat = 0.0          ! 不飽和床の侵食式の定数 K。0 = 既定 0.01(新砂防 44(3) の
                                     ! 洞谷への適用値)
    integer :: f_dbimm = 0           ! 緩い勾配の掃流状集合流動(f_dbed=3 で使用。0:石礫型の
                                     ! 平衡濃度と堆積速度式を全勾配で使う(従来),
                                     ! 1:平衡濃度を c_LS∞ = 6.7 c∞²(c∞ より小さい勾配の領域。
                                     ! 年報 34 B-2 式(12))にし、濃度 0.4C* 以下の流れの堆積に
                                     ! 掃流状集合流動の式 i = δ'd (c_LS∞ − C)/C* q_T/d_L
                                     ! (新砂防 44(3) 式(28))を使う。developer.md §28.18)
    real :: db_deltdi = 0.0          ! 掃流状集合流動の堆積速度係数 δ'd。f_dbimm=1 で使用。
                                     ! 0 = 既定 0.1(新砂防 44(3) の洞谷への適用値)
    integer :: db_immexp = 1         ! f_dbres=3 の掃流状集合流動(C <= 0.4C*)の抵抗
                                     ! τ = (ρT/0.49)(d_L/h)^n V² の指数 n(1 か 2)。
                                     ! 1(既定)= 新砂防 44(3) 式(24)(25) の印字どおり、
                                     ! 2 = 同論文の等流の式(1)(3)(C = 0.7√g R^{5/6}/d_L)から導く形
                                     ! (年報 34 B-2 の x 方向の式(31) と同じ。式(24)(25) の 1 乗は
                                     ! 指数の脱落とみられる。developer.md §28.18)
    integer :: f_dbsel = 0           ! 土石流の式の侵食を、動ける粒径階に限る(f_dbed=3 と混合粒径
                                     ! f_bedmix=1 で使用。0:粒径を選ばない(従来。河床の組成のまま侵食する),
                                     ! 1:動ける粒径階だけを侵食する。粒径階 k の侵食速度は i K3 F_k
                                     !   (i は粒径を選ばない式の侵食速度、F_k は交換層の割合、K3 は動ける
                                     !   粒径階の F_k の和)で、かさの侵食速度は i K3²。高橋・井上・中川・
                                     !   里深 (2000) 水工学論文集 44 の式(21)、Takahashi, Nakagawa, Satofuka
                                     !   & Kawaike (2001) J. Natural Disaster Science 23(2) の式(26) の印字どおり,
                                     ! 2:同、粒径階 k の侵食速度を i F_k にする(かさの侵食速度は i K3。
                                     !   同じ論文の本文「i K3 がバルクの侵食速度」に合わせた形。薦める形。§143.10)。
                                     ! 動ける粒径階は、流動面の勾配が db_seltan を超えるセル(土石流・掃流状
                                     ! 集合流動の型)では粒径が流動深 h + h_s 以下のもの、db_seltan 以下の
                                     ! セル(掃流の型)では限界掃流力を超えるもの(掃流砂と同じ掃流力・
                                     ! 遮蔽係数)。型の区分は 2001 年の論文。堆積と流動化は粒径を選ばない。
                                     ! developer.md §143)
    real :: db_seltan = -9999.0      ! f_dbsel=1・2 の型を分ける流動面の勾配 tanθ(>= 0)。未指定 = 既定 0.03
                                     ! (同論文の掃流状集合流動の型と掃流の型の境)。0 なら全域で流動深の判定
    real :: db_mu = 0.0              ! Voellmy 摩擦係数 μ(無次元)。f_dbres=4 で使用。0 = 既定 0.2
                                     ! (雪崩 0.15〜0.3、岩屑なだれは体積とともに低下。
                                     ! 見かけ摩擦 H/L を直接与える — 体積依存式は
                                     ! 内蔵しない(§0: 物理量は直接与える))
    real :: db_xi = 0.0              ! Voellmy 乱流係数 ξ (m/s²)。f_dbres=4 で使用。0 = 既定 1000
                                     ! (雪崩の慣用域 1000〜3000 の下端。岩屑なだれは 200〜500。§62)
    real :: db_tauy = 0.0            ! 一定停止応力 τ_y (Pa)。f_dbres=5 で使用。0 = 既定 10000
                                     ! (火砕流の適用例 5〜50 kPa(VolcFlow 系文献))
    integer :: f_dbcurv = 0          ! 曲率項(遠心加速度による垂直応力の増減を
                                     ! 降伏項に乗じる。0:なし, 1:有効。f_dbres=1〜4
                                     ! で使用(5 の τ_y は垂直応力に依らないため不可)。
                                     ! RAMMS(Fischer ら 2012)と同じ扱い。developer.md §28.10
    character(len=256) :: fn_dbinit = ""  ! 瞬時流動化の崩壊深分布ファイル (m)。
                                     ! 指定で f_release 有効(fn_* の有無の慣例)。
                                     ! f_debris=1 が必須。debris_plan.md §2.5
    real :: db_reltime = 0.0         ! 流動化の発生時刻 (s)。t0 以前なら最初の
                                     ! geomorph 更新で発火(1回だけ。リスタート安全)
    real :: db_relsat = 1.0          ! 崩壊土塊の飽和度 0〜1(gwflow 無効時の
                                     ! 間隙水付与 h += λ・relsat・D に使用。
                                     ! gwflow 有効時は容量超過引き渡しが担い不使用)
    integer :: f_slide = 0           ! 無限長斜面安定判定による自動流動化
                                     ! (0:無効, 1:有効)。f_debris=1 必須。
                                     ! Fs < 1 のセルの土層 sd を全層流動化する。
                                     ! 間隙水圧は gwflow の飽和厚 hg/sy0 から
                                     ! (gwflow 無効なら 0)。debris_plan.md §2.5
    real :: slide_c = 0.0            ! 有効粘着力 c' (Pa)。f_slide=1 で必須(0 可)
    real :: slide_phi = 0.0          ! 土のせん断抵抗角 φs (deg)。0 = 既定 30(§62)
    real :: slide_gamma = 0.0        ! 飽和単位体積重量 γt (N/m3)。0 = 既定 18000(§62)
                                     ! (例: 18000〜20000。湿潤・飽和の区別は
                                     ! 一律 γt の近似)
    integer :: f_slide_seep = 0      ! 安全率の駆動に浸透力を全水頭の勾配で入れる(0:斜面に平行な
                                     ! 浸透を仮定(従来), 1:有効。地下水計算が要る)。
                                     ! Fs = [c' + (γt d − γw hw) cos²θ tanφs]
                                     !      / [cos²θ {(γt d − γw hw) tanθ + γw hw J}]
                                     ! J は全水頭 H = (z − sd) + hw + κ (h + hs) の最急降下勾配
                                     ! (h + hs は地表の流動深。κ は地表の水とのつながりで、地表まで
                                     ! 飽和したセルは 1。地下貯留が容量の 99.9〜100 % の間で
                                     ! 0 → 1 に連続。§28.20・§28.21)。土層厚と
                                     ! 飽和厚が一様なら J = tanθ で従来の式と同じ、静水の下では
                                     ! J = 0。developer.md §28.19
    integer :: f_slide_wet = 0       ! 間隙水圧で起きる崩壊に限る(0:無効(従来), 1:間隙水圧が
                                     ! なくても Fs < 1 のセル(段差など幾何的に不安定な所)は
                                     ! 流動化しない。安息角崩落 f_repose に任せる)
    integer :: f_slide_noflow = -9999 ! 濃い混合体が載るセルを判定しない(0:無効(従来),
                                     ! 1:混合体の濃度 hs/(h+hs) が db_cmin 以上で、載っている土砂
                                     ! (堆積に直した厚さ hs/C*)が判定する厚さ d = min(sd, slide_dmax)
                                     ! の半分以上のセルは判定しない。河床と流れの交換は侵食堆積式に
                                     ! 任せ、薄い膜は下の不安定な層の判定を止めない。
                                     ! 未指定 = f_slide を使うとき 1。§28.24・§136)
    real :: slide_dmax = 0.0         ! 判定・流動化する深さの上限 (m)。0 = 全層(従来)。
                                     ! > 0 なら上から d = min(sd, slide_dmax) だけを判定し、
                                     ! 流動化する(飽和厚は hw_d = max(0, hw − (sd − d)))
    integer :: f_wthr = 0            ! 基岩風化=土層生成(0:無効, 1:有効。§32)
    real :: wthr_p0 = -9999.0        ! 裸岩での土層生成速度 (mm/kyr)。未指定 = 既定 50(§62)
    real :: wthr_sdstar = 0.5        ! 生成の減衰深 sd* (m)
    character(len=256) :: fn_wthr = ""  ! 土層生成速度の倍率の分布ファイル(§89.13。未指定 = 全セル 1)。
                                     ! 生成速度 = wthr_p0 × 倍率(>= 0)。岩質の違いを与え、0 のセルは
                                     ! 風化しない(河道の岩盤や人工面など)
    integer :: f_uplift = 0          ! 隆起(0:無効, 1:有効。§32)
    real :: uplift0 = -9999.0        ! 隆起速度 (mm/yr)。未指定 = 既定 1.0(§62)
    character(len=256) :: fn_uplift = ""  ! 隆起速度の倍率の分布ファイル(§89。未指定 = 全セル 1)。
                                     ! 隆起速度 = uplift0 × 倍率。出口のセルを 0 にすれば基準面が
                                     ! 固定され、負にすれば基準面の低下を与えられる
    integer :: f_rockinc = 0         ! 岩盤下刻(0:無効, 1:有効。§89。f_fluvial=1 か f_debris=1 が必須)。
                                     ! 岩盤面 R = z − sd を、流水の剥離・研磨(f_fluvial の構成)か
                                     ! 土石流(f_debris の構成。rock_kdb)で下げる。被覆(可動層 sd)が
                                     ! 露出率 exp(−sd/H*) で下刻を抑え、掃流砂の流出に利用可能率
                                     ! 1 − exp(−sd/H*) を掛ける。剥離物は 1:1 で可動層へ(風化と同じ)、
                                     ! 研磨の細粒分は系外(台帳に記録)
    real :: rock_kp = 0.0            ! 剥離の速度係数 k_p (m/s。校正値で既定なし)。0 = 剥離項なし。
                                     ! 裸岩の下刻速度 E_p = k_p (τ_b/τ_c − 1)^m(τ_b = 2τ_c で k_p)
    real :: rock_tauc = 0.0          ! 剥離の閾値 τ_c (Pa)。rock_kp > 0 で必須
    real :: rock_m = 1.0             ! 剥離のべき指数 m
    real :: rock_beta = 0.0          ! 研磨係数 β (1/m。校正値で既定なし)。0 = 研磨項なし(tools 効果なし)。
                                     ! 裸岩の研磨速度 E_a = β q_b (1 − e^{−sd/H*})(q_b: セルの掃流砂
                                     ! 容量 = 単位幅の固体流砂量。rock_kp と少なくとも一方は正)
    real :: rock_kdb = 0.0           ! 土石流による岩盤侵食の速度係数 k_d (m/s。校正値で既定なし)。
                                     ! 0 = 土石流の項なし。f_debris=1 の構成でだけ使う(流水の項
                                     ! rock_kp・rock_beta とは併用しない)。裸岩の低下速度
                                     ! E_d = k_d (τ_d/τ_cd − 1)^m_d、τ_d = ρ(1 + sC) g_e h_t tanθ
                                     ! (準静的な駆動応力。C >= db_cmin・|V| >= db_vstop のセルのみ。§89)
    real :: rock_taucdb = 0.0        ! 土石流による岩盤侵食の閾値 τ_cd (Pa)。rock_kdb > 0 で必須
    real :: rock_mdb = 1.0           ! 土石流による岩盤侵食のべき指数 m_d
    real :: rock_hstar = 0.0         ! 被覆の長さ H* (m)(必須 > 0。岩盤面の起伏の高さ。流水・土石流で共有)
    character(len=256) :: fn_rock = ""  ! 岩盤の侵食性倍率の分布ファイル(>= 0。0 = 侵食しない。
                                     ! 未指定 = 全セル 1)
    integer :: f_dissol = 0          ! 石灰岩の溶食(化学的削剥。0:無効, 1:有効。§86)。
                                     ! 涵養水量に比例して z を下げる(土砂は出ない)。
                                     ! 溶ける厚さ = (c_eq/ρ_r) × 水量 × 可溶率
    real :: dissol_ceq = -9999.0     ! 有効溶解能 (mg/L CaCO3 換算 = 水 1 m3 が溶かす岩の
                                     ! 質量 g)。未指定 = 既定 100(§62)
    real :: dissol_rho = 0.0         ! 岩の密度 (kg/m3)。0 = 既定 2500(§62)
    integer :: dissol_src = 1        ! 面的溶食の水量(1: 地下水の浸透量の記録、
                                     ! 2: 地上降雨量 s%pre = 浸透の有無によらない最大削剥、
                                     ! 3: 浸透量 + 裸岩で発生する流出水(雨 − 浸透)の
                                     !    dissol_fsurf 倍 = 表面流源。§86.4、
                                     ! 4: 岩への涵養 = 土層/層2 → 管路層の交換量(f_gwconduit と
                                     !    gwc_leak_layer > 0 が前提。管路水頭が土層の水頭より
                                     !    高ければ涵養 0 = 溶食が止まる。§86.8)、5: 4 + 裸岩の流出水)
    real :: dissol_fsurf = 0.0       ! 表面流源: 流出水の溶解能のうち、その岩面で使う割合
                                     ! (裸岩の雨水の溶解能 / 土層下の涵養水の比)。0 = 既定 0.3
    real :: dissol_sdsurf = 0.0      ! 表面流源が効く土層厚の上限 (m)。土層 sd がこれ未満の
                                     ! セルを裸岩とみなし (1 − sd/上限) を掛ける。0 = 既定 0.1
    integer :: dissol_sink = 0       ! 吸込穴(管路層の枡)流入量も溶食源に加える
                                     ! (0:加えない, 1:加える。f_gwconduit の枡が前提)
    real :: dissol_fsink = 1.0       ! 吸込穴流入水の溶解能の比(面的涵養水に対する。校正値)
    real :: dissol_fres = 0.0        ! 不溶性残渣の体積率 0〜1(溶けた岩の体積 × この率が
                                     ! 土層 sd に残る。地表は (1−率) 倍だけ下がる。0 = 基岩の
                                     ! 溶食では sd 不変。崖錐の溶食は sd を下げる)
    real :: dissol_lat = 0.0         ! 側方溶食: 湛水セルの溶解能のうち、水面より高い隣接セル
                                     ! (岩壁)へ配る割合 0〜1(接触幅比で配分。karst_plan §2.5)。
                                     ! 0 = 床のみ(既定)。−1 = 濡れ面の面積比 hΣL/(hΣL + ΔxΔy) で
                                     ! セルごとに自動(推奨。湛水が深いほど壁の分け前が増える)
    character(len=256) :: fn_dissol = ""  ! 可溶率の分布ファイル(>= 0。0 = 不溶、1 = 基準、
                                     ! > 1 = 節理・割れ目帯などの倍率。未指定 = 全セル 1)
    real :: dissol_dzmax = 0.0       ! 1 セル・1 更新の溶食量の上限 (m)。0 = 無効(既定)。
                                     ! 超過分の溶解能は捨てる(飽和とみなす)。吸込穴に水が
                                     ! 集中する正帰還が 1 豪雨の中で暴走するのを抑える安全弁

    integer :: f_bedslide = 0        ! 動く底層(地滑り土塊の底層すべり。z・sd の内数
                                     ! hb を慣性なし摩擦支配流で動かし、移動海底として
                                     ! 水面を変位させる = 地滑り津波)(0:無効, 1:有効)。
                                     ! docs/landslide_tsunami_plan.md
    character(len=256) :: fn_bsinit = ""  ! 底層の崩壊深分布ファイル (m)。指定で発火機構が
                                     ! 有効(f_bedslide=1 では必須)
    real :: bs_reltime = 0.0         ! 底層の発火時刻 (s)。t0 以前なら最初の更新で発火
    real :: bs_rho = 0.0             ! 土塊のかさ密度 ρs (kg/m3。間隙込み)。0 = 既定
                                     ! 2000(飽和土塊・岩屑の代表値。r = 0.5。init が
                                     ! 有効値を表示)。浮力 r = ρw/ρs、ρw = 1000 固定
    integer :: f_bsres = 1           ! 底層の抵抗則(1:Voellmy(慣性なし。速度
                                     ! V = √(ξ hb (S − μ b))), 2:Bingham〔予約〕)
    real :: bs_mu = 0.0              ! Voellmy 摩擦係数 μ。0 = 既定 0.15(慣性なし底層の
                                     ! 校正値。examples/landslide_tsunami と同じ)
    real :: bs_xi = 0.0              ! Voellmy 乱流係数 ξ (m/s²)。0 = 既定 500
    real :: bs_vstop = 0.0           ! 停止判定の速度閾値 (m/s)。0 = 既定 0.05(db_vstop と
                                     ! 同じ)。未満で hb を z に固定
    real :: bs_eps_s = 0.02          ! 降伏近傍の線形化幅(無次元勾配。安定条件の上限を決める)
    real :: bs_diagratio = 0.5857864376  ! 8方向配分の対角比(0 = 4近傍。p_diagratio と同義)
    real :: bs_cfl = 0.4             ! サブサイクルの安全係数
    integer :: bs_nsubmax = 10000    ! サブサイクル数の上限(超過は停止)
    real :: bs_tstop = 0.0           ! 停止(固定)に要求する低速の持続時間 (s)。V < bs_vstop が
                                     ! この時間続いたセルだけ hb を地形に固定する。0 = 即時
                                     ! (突入時の一時的な失速で誤固定しないための閉じ)
    integer :: f_bsplunge = 0        ! 引き渡し判定の水深(0: 現在の水深 h、1: 静水時の水深 =
                                     ! 初期水面 − 現在の底面 z。初期に湿潤だったセルのみ。
                                     ! 突入で一時的に離水した汀線帯でも引き渡す)
    integer :: f_bsvplunge = 0       ! 引き渡しの速度条件(0: 滞水深だけで即時、1: 混合体の速度が
                                     ! 底層の終端速度以下に落ちてから。高速突入の運動量を
                                     ! 混合体(SWE)のまま水柱に渡してから底層へ移す)
    real :: bs_hplunge = 0.0         ! 混合体(hs)から底層への引き渡し(プランジ)の滞水深
                                     ! 閾値 (m)。h >= bs_hplunge のセルの hs をかさ体積で
                                     ! hb・z・sd へ移す。0 = 引き渡しなし。f_debris=1 が必要

    ! 将来のプロセス追加はここにフラグとパラメータを足す
    ! (例: f_badland 崩壊性浸食)
  end type

contains


!----------------------------------------------------------------------
! 地形変化条件設定ファイルを読み込む
!----------------------------------------------------------------------
subroutine list_geomorph_read(p, list)
  type(t_sysparam), intent(in) :: p
  type(t_list_geomorph), intent(out) :: list
  integer :: un, ios

  real :: dt_geomorph
  real :: morfac
  integer :: f_creep
  real :: creep_d, creep_hstar, creep_diagratio
  integer :: f_fluvial
  integer :: f_qbform
  real :: fluv_d50
  real :: fluv_tausc
  real :: fluv_porosity
  real :: fluv_sgrav
  real :: fluv_dzmax
  real :: fluv_diagratio
  integer :: fluv_bcfeed
  real :: fluv_bcfeed_fac
  real :: fluv_taufac, fluv_mus, fluv_muk, sec_nstar, sec_rmax, sec_vmin
  real :: sed_rn
  character(len=256) :: fn_vegturb
  integer :: sec_sat
  integer :: f_taupart
  real :: fluv_d84, taupart_e
  integer :: fluv_slope, f_secflow, fluv_stepcap, fluv_route
  integer :: f_berode, f_repose
  real :: berode_kb, berode_tausc, berode_m, berode_hcover, repose_phi, repose_relax
  integer :: f_rockfall
  real :: rf_hc, rf_phi, rf_relax, rf_ftalus, rf_hmin, rf_rc, rf_fface, rf_uc
  integer :: rf_bedrock, rf_bank, rf_iso
  real :: rf_frac(1:nbmixmax)
  integer :: f_fixation
  real :: fix_tfix, fix_ctau, fix_dzreset, fix_cn, fix_tdec, fix_ctau_bank
  integer :: f_suspend
  integer :: f_esform
  real :: susp_d50
  real :: susp_wf
  real :: susp_tausc
  real :: susp_beta
  integer :: f_suspbeta
  real :: susp_esa
  integer :: susp_secflow
  real :: susp_ck, susp_cmax, susp_disp_l, susp_disp_t
  integer :: f_bedfines
  real :: fines_la, fines_frac0
  integer :: f_bedmix, bmix_hiding
  real :: bmix_d(1:nbmixmax), bmix_frac0(1:nbmixmax), bmix_sub0(1:nbmixmax), bmix_la
  character(len=256) :: fn_bmix(1:nbmixmax), fn_bmixsub(1:nbmixmax)
  integer :: f_wfsed
  real :: wfsed_facsk, wfsed_facas
  integer :: f_wfsed_turb
  integer :: f_wfswash
  real :: wfswash_kc, wfswash_kl, wfswash_tanbe, wfswash_phim
  integer :: f_wash
  real :: wash_kr
  real :: wash_kf
  real :: wash_tausc
  real :: wet_lw
  integer :: f_splash
  real :: spl_kr, spl_ca, spl_kt, spl_cb, spl_h, spl_dzmax, spl_lc, spl_zbase
  integer :: spl_sgrad
  real :: spl_ksat, spl_diagratio
  real :: spl_strata(1:2,1:nspstmax)
  integer :: f_debris
  real :: db_phi
  real :: db_delte
  real :: db_deltd
  integer :: f_dbstop
  real :: db_vstop
  real :: db_wstop
  integer :: f_dbres
  integer :: f_dbed
  real :: db_er, db_hent
  integer :: f_dbmom
  real :: db_d50
  real :: db_erest
  real :: db_cmin
  integer :: f_dbwet
  real :: db_satbed
  integer :: f_dbunsat, f_dbimm, db_immexp
  real :: db_kunsat, db_deltdi
  integer :: f_dbsel
  real :: db_seltan
  real :: db_mu
  real :: db_xi
  real :: db_tauy
  integer :: f_dbcurv
  character(len=256) :: fn_dbinit
  real :: db_reltime
  real :: db_relsat
  integer :: f_slide, f_slide_seep, f_slide_wet, f_slide_noflow
  real :: slide_c, slide_dmax
  real :: slide_phi
  real :: slide_gamma
  integer :: f_wthr
  real :: wthr_p0, wthr_sdstar
  character(len=256) :: fn_wthr
  integer :: f_uplift
  real :: uplift0
  character(len=256) :: fn_uplift
  integer :: f_rockinc
  real :: rock_kp, rock_tauc, rock_m, rock_beta, rock_hstar, rock_kdb, rock_taucdb, rock_mdb
  character(len=256) :: fn_rock
  integer :: f_dissol, dissol_src, dissol_sink
  real :: dissol_ceq, dissol_rho, dissol_fsink, dissol_fres, dissol_lat, dissol_fsurf, dissol_sdsurf
  real :: dissol_dzmax
  character(len=256) :: fn_dissol
  integer :: f_bedslide, f_bsres, bs_nsubmax, f_bsplunge, f_bsvplunge
  character(len=256) :: fn_bsinit
  real :: bs_reltime, bs_rho, bs_mu, bs_xi, bs_vstop, bs_eps_s, bs_diagratio, bs_cfl
  real :: bs_hplunge, bs_tstop

  namelist /list_geomorph/ dt_geomorph, morfac, f_creep, creep_d, creep_hstar, creep_diagratio, &
                           f_fluvial, f_qbform, fluv_d50, fluv_tausc, &
                           fluv_porosity, fluv_sgrav, fluv_dzmax, fluv_diagratio, fluv_stepcap, fluv_route, &
                           fluv_bcfeed, fluv_bcfeed_fac, fluv_taufac, f_taupart, fluv_d84, taupart_e, fluv_slope, fluv_mus, fluv_muk, &
                           sed_rn, fn_vegturb, f_secflow, sec_nstar, sec_rmax, sec_vmin, sec_sat, &
                           f_berode, berode_kb, berode_tausc, berode_m, berode_hcover, &
                           f_repose, repose_phi, repose_relax, &
                           f_rockfall, rf_hc, rf_phi, rf_relax, rf_ftalus, rf_hmin, rf_rc, rf_fface, rf_uc, &
                           rf_bedrock, rf_bank, rf_iso, rf_frac, &
                           f_fixation, fix_tfix, fix_ctau, fix_dzreset, fix_cn, fix_tdec, fix_ctau_bank, &
                           f_suspend, f_esform, susp_d50, susp_wf, susp_tausc, &
                           susp_beta, f_suspbeta, susp_esa, susp_secflow, susp_ck, susp_cmax, susp_disp_l, susp_disp_t, &
                           f_bedfines, fines_la, fines_frac0, &
                           f_bedmix, bmix_d, bmix_frac0, fn_bmix, bmix_sub0, fn_bmixsub, bmix_la, bmix_hiding, &
                           f_wfsed, &
                           wfsed_facsk, wfsed_facas, f_wfsed_turb, &
                           f_wfswash, wfswash_kc, wfswash_kl, wfswash_tanbe, wfswash_phim, &
                           f_wash, wash_kr, wash_kf, wash_tausc, wet_lw, &
                           f_splash, spl_kr, spl_ca, spl_kt, spl_cb, spl_h, spl_dzmax, &
                           spl_lc, spl_zbase, spl_sgrad, spl_ksat, spl_diagratio, spl_strata, &
                           f_debris, db_phi, db_delte, db_deltd, f_dbstop, db_vstop, db_wstop, f_dbres, &
                           f_dbed, db_d50, db_erest, db_cmin, f_dbwet, db_satbed, &
                           db_er, db_hent, f_dbmom, &
                           f_dbunsat, db_kunsat, f_dbimm, db_deltdi, db_immexp, &
                           f_dbsel, db_seltan, &
                           db_mu, db_xi, db_tauy, f_dbcurv, &
                           fn_dbinit, db_reltime, db_relsat, &
                           f_slide, slide_c, slide_phi, slide_gamma, &
                           f_slide_seep, f_slide_wet, f_slide_noflow, slide_dmax, &
                           f_wthr, wthr_p0, wthr_sdstar, fn_wthr, f_uplift, uplift0, fn_uplift, &
                           f_rockinc, rock_kp, rock_tauc, rock_m, rock_beta, rock_hstar, fn_rock, &
                           rock_kdb, rock_taucdb, rock_mdb, &
                           f_dissol, dissol_ceq, dissol_rho, dissol_src, dissol_sink, &
                           dissol_fsink, dissol_fres, dissol_lat, dissol_fsurf, dissol_sdsurf, fn_dissol, &
                           dissol_dzmax, &
                           f_bedslide, fn_bsinit, bs_reltime, bs_rho, f_bsres, bs_mu, bs_xi, &
                           bs_vstop, bs_eps_s, bs_diagratio, bs_cfl, bs_nsubmax, bs_hplunge, bs_tstop, f_bsplunge, f_bsvplunge

  ! 型宣言のデフォルトを namelist 変数の初期値にする
  dt_geomorph = list%dt_geomorph
  morfac = list%morfac
  f_creep = list%f_creep
  creep_d = list%creep_d
  creep_hstar = list%creep_hstar
  creep_diagratio = list%creep_diagratio
  f_fluvial = list%f_fluvial
  f_qbform = list%f_qbform
  fluv_d50 = list%fluv_d50
  fluv_tausc = list%fluv_tausc
  fluv_porosity = list%fluv_porosity
  fluv_sgrav = list%fluv_sgrav
  fluv_dzmax = list%fluv_dzmax
  fluv_diagratio = list%fluv_diagratio
  fluv_bcfeed = list%fluv_bcfeed
  fluv_bcfeed_fac = list%fluv_bcfeed_fac
  fluv_taufac = list%fluv_taufac
  sed_rn = list%sed_rn
  fn_vegturb = list%fn_vegturb
  f_taupart = list%f_taupart
  fluv_d84 = list%fluv_d84
  taupart_e = list%taupart_e
  fluv_slope = list%fluv_slope
  fluv_stepcap = list%fluv_stepcap
  fluv_route = list%fluv_route
  fluv_mus = list%fluv_mus
  fluv_muk = list%fluv_muk
  f_secflow = list%f_secflow
  sec_nstar = list%sec_nstar
  sec_rmax = list%sec_rmax
  sec_vmin = list%sec_vmin
  sec_sat = list%sec_sat
  f_berode = list%f_berode
  berode_kb = list%berode_kb
  berode_tausc = list%berode_tausc
  berode_m = list%berode_m
  berode_hcover = list%berode_hcover
  f_repose = list%f_repose
  repose_phi = list%repose_phi
  repose_relax = list%repose_relax
  f_rockfall = list%f_rockfall
  rf_hc = list%rf_hc
  rf_phi = list%rf_phi
  rf_relax = list%rf_relax
  rf_ftalus = list%rf_ftalus
  rf_hmin = list%rf_hmin
  rf_rc = list%rf_rc
  rf_fface = list%rf_fface
  rf_uc = list%rf_uc
  rf_bedrock = list%rf_bedrock
  rf_bank = list%rf_bank
  rf_iso = list%rf_iso
  rf_frac = list%rf_frac
  f_fixation = list%f_fixation
  fix_tfix = list%fix_tfix
  fix_ctau = list%fix_ctau
  fix_dzreset = list%fix_dzreset
  fix_cn = list%fix_cn
  fix_tdec = list%fix_tdec
  fix_ctau_bank = list%fix_ctau_bank
  f_suspend = list%f_suspend
  f_esform = list%f_esform
  susp_d50 = list%susp_d50
  susp_wf = list%susp_wf
  susp_tausc = list%susp_tausc
  susp_beta = list%susp_beta
  f_suspbeta = list%f_suspbeta
  susp_esa = list%susp_esa
  susp_secflow = list%susp_secflow
  susp_ck = list%susp_ck
  susp_cmax = list%susp_cmax
  susp_disp_l = list%susp_disp_l
  susp_disp_t = list%susp_disp_t
  f_bedfines = list%f_bedfines
  fines_la = list%fines_la
  fines_frac0 = list%fines_frac0
  f_bedmix = list%f_bedmix
  bmix_d = list%bmix_d
  bmix_frac0 = list%bmix_frac0
  fn_bmix = list%fn_bmix
  bmix_sub0 = list%bmix_sub0
  fn_bmixsub = list%fn_bmixsub
  bmix_la = list%bmix_la
  bmix_hiding = list%bmix_hiding
  f_wfsed = list%f_wfsed
  wfsed_facsk = list%wfsed_facsk
  wfsed_facas = list%wfsed_facas
  f_wfsed_turb = list%f_wfsed_turb
  f_wfswash = list%f_wfswash
  wfswash_kc = list%wfswash_kc
  wfswash_kl = list%wfswash_kl
  wfswash_tanbe = list%wfswash_tanbe
  wfswash_phim = list%wfswash_phim
  f_wash = list%f_wash
  wash_kr = list%wash_kr
  wash_kf = list%wash_kf
  wash_tausc = list%wash_tausc
  wet_lw = list%wet_lw
  f_splash = list%f_splash
  spl_kr = list%spl_kr
  spl_ca = list%spl_ca
  spl_kt = list%spl_kt
  spl_cb = list%spl_cb
  spl_h = list%spl_h
  spl_dzmax = list%spl_dzmax
  spl_lc = list%spl_lc
  spl_zbase = list%spl_zbase
  spl_sgrad = list%spl_sgrad
  spl_ksat = list%spl_ksat
  spl_diagratio = list%spl_diagratio
  spl_strata = list%spl_strata
  f_debris = list%f_debris
  db_phi = list%db_phi
  db_delte = list%db_delte
  db_deltd = list%db_deltd
  f_dbstop = list%f_dbstop
  db_vstop = list%db_vstop
  db_wstop = list%db_wstop
  f_dbres = list%f_dbres
  f_dbed = list%f_dbed
  db_er = list%db_er
  db_hent = list%db_hent
  f_dbmom = list%f_dbmom
  db_d50 = list%db_d50
  db_erest = list%db_erest
  db_cmin = list%db_cmin
  f_dbwet = list%f_dbwet
  db_satbed = list%db_satbed
  f_dbunsat = list%f_dbunsat
  db_kunsat = list%db_kunsat
  f_dbimm = list%f_dbimm
  db_deltdi = list%db_deltdi
  db_immexp = list%db_immexp
  f_dbsel = list%f_dbsel
  db_seltan = list%db_seltan
  db_mu = list%db_mu
  db_xi = list%db_xi
  db_tauy = list%db_tauy
  f_dbcurv = list%f_dbcurv
  fn_dbinit = list%fn_dbinit
  db_reltime = list%db_reltime
  db_relsat = list%db_relsat
  f_slide = list%f_slide
  slide_c = list%slide_c
  slide_phi = list%slide_phi
  slide_gamma = list%slide_gamma
  f_slide_seep = list%f_slide_seep
  f_slide_wet = list%f_slide_wet
  f_slide_noflow = list%f_slide_noflow
  slide_dmax = list%slide_dmax
  f_wthr = list%f_wthr
  wthr_p0 = list%wthr_p0
  wthr_sdstar = list%wthr_sdstar
  fn_wthr = list%fn_wthr
  f_uplift = list%f_uplift
  uplift0 = list%uplift0
  fn_uplift = list%fn_uplift
  f_rockinc = list%f_rockinc
  rock_kp = list%rock_kp
  rock_tauc = list%rock_tauc
  rock_m = list%rock_m
  rock_beta = list%rock_beta
  rock_hstar = list%rock_hstar
  rock_kdb = list%rock_kdb
  rock_taucdb = list%rock_taucdb
  rock_mdb = list%rock_mdb
  fn_rock = list%fn_rock
  f_dissol = list%f_dissol
  dissol_ceq = list%dissol_ceq
  dissol_rho = list%dissol_rho
  dissol_src = list%dissol_src
  dissol_sink = list%dissol_sink
  dissol_fsink = list%dissol_fsink
  dissol_fres = list%dissol_fres
  dissol_lat = list%dissol_lat
  dissol_fsurf = list%dissol_fsurf
  dissol_sdsurf = list%dissol_sdsurf
  dissol_dzmax = list%dissol_dzmax
  fn_dissol = list%fn_dissol
  f_bedslide = list%f_bedslide
  fn_bsinit = list%fn_bsinit
  bs_reltime = list%bs_reltime
  bs_rho = list%bs_rho
  f_bsres = list%f_bsres
  bs_mu = list%bs_mu
  bs_xi = list%bs_xi
  bs_vstop = list%bs_vstop
  bs_eps_s = list%bs_eps_s
  bs_diagratio = list%bs_diagratio
  bs_cfl = list%bs_cfl
  bs_nsubmax = list%bs_nsubmax
  bs_hplunge = list%bs_hplunge
  bs_tstop = list%bs_tstop
  f_bsplunge = list%f_bsplunge
  f_bsvplunge = list%f_bsvplunge

  call par_info("reading list_geomorph in " // trim(p%fn_geomorph))
  open(newunit=un, file=trim(p%fn_geomorph), status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("list_geomorph: cannot open " // trim(p%fn_geomorph))
  read(un, nml=list_geomorph, iostat=ios)
  if (ios /= 0) call par_stop("list_geomorph: cannot read namelist")
  close(un)

  list%dt_geomorph = dt_geomorph
  list%morfac = morfac
  list%f_creep = f_creep
  list%creep_d = creep_d
  list%creep_hstar = creep_hstar
  list%creep_diagratio = creep_diagratio
  list%f_fluvial = f_fluvial
  list%f_qbform = f_qbform
  list%fluv_d50 = fluv_d50
  list%fluv_tausc = fluv_tausc
  list%fluv_porosity = fluv_porosity
  list%fluv_sgrav = fluv_sgrav
  list%fluv_dzmax = fluv_dzmax
  list%fluv_diagratio = fluv_diagratio
  list%fluv_bcfeed = fluv_bcfeed
  list%fluv_bcfeed_fac = fluv_bcfeed_fac
  list%fluv_taufac = fluv_taufac
  list%sed_rn = sed_rn
  list%fn_vegturb = fn_vegturb
  list%f_taupart = f_taupart
  list%fluv_d84 = fluv_d84
  list%taupart_e = taupart_e
  list%fluv_slope = fluv_slope
  list%fluv_stepcap = fluv_stepcap
  list%fluv_route = fluv_route
  list%fluv_mus = fluv_mus
  list%fluv_muk = fluv_muk
  list%f_secflow = f_secflow
  list%sec_nstar = sec_nstar
  list%sec_rmax = sec_rmax
  list%sec_vmin = sec_vmin
  list%sec_sat = sec_sat
  list%f_berode = f_berode
  list%berode_kb = berode_kb
  list%berode_tausc = berode_tausc
  list%berode_m = berode_m
  list%berode_hcover = berode_hcover
  list%f_repose = f_repose
  list%repose_phi = repose_phi
  list%repose_relax = repose_relax
  list%f_rockfall = f_rockfall
  list%rf_hc = rf_hc
  list%rf_phi = rf_phi
  list%rf_relax = rf_relax
  list%rf_ftalus = rf_ftalus
  list%rf_hmin = rf_hmin
  list%rf_rc = rf_rc
  list%rf_fface = rf_fface
  list%rf_uc = rf_uc
  list%rf_bedrock = rf_bedrock
  list%rf_bank = rf_bank
  list%rf_iso = rf_iso
  list%rf_frac = rf_frac
  list%f_fixation = f_fixation
  list%fix_tfix = fix_tfix
  list%fix_ctau = fix_ctau
  list%fix_dzreset = fix_dzreset
  list%fix_cn = fix_cn
  list%fix_tdec = fix_tdec
  list%fix_ctau_bank = fix_ctau_bank
  list%f_suspend = f_suspend
  list%f_esform = f_esform
  list%susp_d50 = susp_d50
  list%susp_wf = susp_wf
  list%susp_tausc = susp_tausc
  list%susp_beta = susp_beta
  list%f_suspbeta = f_suspbeta
  list%susp_esa = susp_esa
  list%susp_secflow = susp_secflow
  list%susp_ck = susp_ck
  list%susp_cmax = susp_cmax
  list%susp_disp_l = susp_disp_l
  list%susp_disp_t = susp_disp_t
  list%f_bedfines = f_bedfines
  list%fines_la = fines_la
  list%fines_frac0 = fines_frac0
  list%f_bedmix = f_bedmix
  list%bmix_d = bmix_d
  list%bmix_frac0 = bmix_frac0
  list%fn_bmix = fn_bmix
  list%bmix_sub0 = bmix_sub0
  list%fn_bmixsub = fn_bmixsub
  list%bmix_la = bmix_la
  list%bmix_hiding = bmix_hiding
  list%f_wfsed = f_wfsed
  list%wfsed_facsk = wfsed_facsk
  list%wfsed_facas = wfsed_facas
  list%f_wfsed_turb = f_wfsed_turb
  list%f_wfswash = f_wfswash
  list%wfswash_kc = wfswash_kc
  list%wfswash_kl = wfswash_kl
  list%wfswash_tanbe = wfswash_tanbe
  list%wfswash_phim = wfswash_phim
  list%f_wash = f_wash
  list%wash_kr = wash_kr
  list%wash_kf = wash_kf
  list%wash_tausc = wash_tausc
  list%wet_lw = wet_lw
  list%f_splash = f_splash
  list%spl_kr = spl_kr
  list%spl_ca = spl_ca
  list%spl_kt = spl_kt
  list%spl_cb = spl_cb
  list%spl_h = spl_h
  list%spl_dzmax = spl_dzmax
  list%spl_lc = spl_lc
  list%spl_zbase = spl_zbase
  list%spl_sgrad = spl_sgrad
  list%spl_ksat = spl_ksat
  list%spl_diagratio = spl_diagratio
  list%spl_strata = spl_strata
  list%f_debris = f_debris
  list%db_phi = db_phi
  list%db_delte = db_delte
  list%db_deltd = db_deltd
  list%f_dbstop = f_dbstop
  list%db_vstop = db_vstop
  list%db_wstop = db_wstop
  list%f_dbres = f_dbres
  list%f_dbed = f_dbed
  list%db_er = db_er
  list%db_hent = db_hent
  list%f_dbmom = f_dbmom
  list%db_d50 = db_d50
  list%db_erest = db_erest
  list%db_cmin = db_cmin
  list%f_dbwet = f_dbwet
  list%db_satbed = db_satbed
  list%f_dbunsat = f_dbunsat
  list%db_kunsat = db_kunsat
  list%f_dbimm = f_dbimm
  list%db_deltdi = db_deltdi
  list%db_immexp = db_immexp
  list%f_dbsel = f_dbsel
  list%db_seltan = db_seltan
  list%db_mu = db_mu
  list%db_xi = db_xi
  list%db_tauy = db_tauy
  list%f_dbcurv = f_dbcurv
  list%fn_dbinit = fn_dbinit
  list%db_reltime = db_reltime
  list%db_relsat = db_relsat
  list%f_slide = f_slide
  list%f_wthr = f_wthr
  list%wthr_p0 = wthr_p0
  list%wthr_sdstar = wthr_sdstar
  list%fn_wthr = fn_wthr
  list%f_uplift = f_uplift
  list%uplift0 = uplift0
  list%fn_uplift = fn_uplift
  list%f_rockinc = f_rockinc
  list%rock_kp = rock_kp
  list%rock_tauc = rock_tauc
  list%rock_m = rock_m
  list%rock_beta = rock_beta
  list%rock_hstar = rock_hstar
  list%rock_kdb = rock_kdb
  list%rock_taucdb = rock_taucdb
  list%rock_mdb = rock_mdb
  list%fn_rock = fn_rock
  list%f_dissol = f_dissol
  list%dissol_ceq = dissol_ceq
  list%dissol_rho = dissol_rho
  list%dissol_src = dissol_src
  list%dissol_sink = dissol_sink
  list%dissol_fsink = dissol_fsink
  list%dissol_fres = dissol_fres
  list%dissol_lat = dissol_lat
  list%dissol_fsurf = dissol_fsurf
  list%dissol_sdsurf = dissol_sdsurf
  list%dissol_dzmax = dissol_dzmax
  list%fn_dissol = fn_dissol
  list%slide_c = slide_c
  list%slide_phi = slide_phi
  list%slide_gamma = slide_gamma
  list%f_slide_seep = f_slide_seep
  list%f_slide_wet = f_slide_wet
  list%f_slide_noflow = f_slide_noflow
  list%slide_dmax = slide_dmax
  list%f_bedslide = f_bedslide
  list%fn_bsinit = fn_bsinit
  list%bs_reltime = bs_reltime
  list%bs_rho = bs_rho
  list%f_bsres = f_bsres
  list%bs_mu = bs_mu
  list%bs_xi = bs_xi
  list%bs_vstop = bs_vstop
  list%bs_eps_s = bs_eps_s
  list%bs_diagratio = bs_diagratio
  list%bs_cfl = bs_cfl
  list%bs_nsubmax = bs_nsubmax
  list%bs_hplunge = bs_hplunge
  list%bs_tstop = bs_tstop
  list%f_bsplunge = f_bsplunge
  list%f_bsvplunge = f_bsvplunge

end subroutine

end module
