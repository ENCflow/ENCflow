module m_swflow_enc
  use iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo, zbank_min
  use m_boundary, only : t_boundary, e_struct_dam, e_bc_wall
  use m_state, only : t_state
  use m_ffactor, only : t_ffactor, m_ffactor_init, m_ffactor_calc
  use m_vegdrag, only : vegdrag_coef        ! 樹木・樹林の抵抗(§188)
  use list_enc, only : t_list_enc, list_enc_read
  use list_channel, only : t_list_channel, list_channel_read
  use m_parallel, only : par_info, par_warn, par_stop, dcp, is_root, &
                       par_halo_cell, par_halo_edge, par_edge_merge, &
                       par_gather_edge_to, par_scatter_edge, &
                       par_allreduce_maxi, par_gather_to, par_scatter_cell
  use m_util, only : itoa, rtoa
  use m_paddy_law, only : t_pddev, t_gtab   ! 水田の落水口の装置(区画の解像 B の状態。§127.8)
  use m_secflow, only : t_secflow          ! 平衡二次流の係数(浮遊砂の二次流の輸送。§182)
  implicit none
  private

  !--------------------------------------------------------------------
  ! パブリックルーチンとパブリック変数の宣言
  !--------------------------------------------------------------------
  public :: m_swflow_enc_init
  public :: m_swflow_enc_calc
  public :: m_swflow_enc_dispose
  public :: m_swflow_enc_ctx_alloc, m_swflow_enc_ctx_swap, m_swflow_enc_ctx_dispose   ! 文脈の付け替え(複数インスタンス。§71)
  public :: sblk                      ! 塞がり率(submodule の build_cwd が参照。同下)
  public :: width_closed              ! 幅の極端に狭い河道のセルの判定(submodule の通水率が参照。§137)
  public :: edge_row_span             ! エッジ行の列範囲(submodule の scalar_flux が参照。同下。§255)
  public :: is_wall                   ! 堤防壁の述語(submodule から参照。private だと
                                      !   gfortran の LTO でシンボル未解決になるため公開)
  public :: m_swflow_enc_set_debris   ! 土石流抵抗則の設定口(m_geomorph の
                                      ! init_debris が呼ぶ。swflow init より前)
  public :: m_swflow_enc_set_secflow  ! 浮遊砂の二次流の輸送の設定口(m_geomorph の
                                      ! init_suspend が呼ぶ。swflow init より前。§182)
  public :: zdiff_minmod              ! 地盤の勾配の minmod 差分(重力補正の gravity_prepare と、
                                      ! m_geomorph の土石流の岩盤侵食の有効重力が使う。§91)
  public :: slope_shear_on            ! 斜面に沿う底面せん断の有無(f_gravity_correction >= 2。§93)
  public :: slope_shear_factor        ! 流砂・侵食の無次元掃流力の斜面の倍率(セル。§93)
  public :: slope_shear_factor_e      ! 同じく辺(両セルの平均。§93)

  ! 変数群(§71 0d)。opt/geo は nvfortran の submodule バグ回避(TPR #27323 系)で
  ! 公開(修正され次第 private に戻す)。chn は m_geomorph の掃流砂・m_wq・流木・
  ! 瓦礫・積雪・氷河が読む(have_width, wfrac, frw, fwd。読み取り専用の規約。
  ! protected は付けられない: submodule 内の構築を nvfortran が use 結合とみなす。§13)
  public :: opt, geo, chn
  ! sect_* は submodule(enc_bc の水位規定変換)も呼ぶ。private のままだと
  ! gfortran がシンボルを局所化しリンク不能(§22 の実バグと同型)
  public :: sect_v, sect_hinv, sect_sigma
  ! gv_edge(家屋の空隙率の辺の通過率。§148)も submodule(enc_nh)が呼ぶので同じ理由で public
  public :: gv_edge
  public :: chn_width_cap                      ! 辺の幅キャップ(淡塩2層の重力流が読む。frw と同じ q。§148.9)
  public :: wall_closed                        ! 閉じた斜めの辺か(淡塩2層の重力流と submodule が読む。§203)
  public :: sct                                ! m_geomorph の浮遊砂 E-D が読む(have_sect, sdep。§26)
  public :: m_swflow_enc_post            ! ステップ末尾の u,v 正規化パス(§26)
  public :: m_swflow_enc_sdep_update     ! 河床変動後の σ 遷移深さ D の更新(§26)
  public :: m_swflow_enc_set_step_sect   ! 階段形の断面の登録(水田の二室化。m_paddy が呼ぶ。§26.3・§127.6)
  public :: m_swflow_enc_set_plot_walls  ! 水田の区画の畦畔・落水口の登録(表現 B。m_paddy が呼ぶ。§127.8)
  public :: m_swflow_enc_plot_walls_on   ! 区画の畦畔があるか(m_geomorph の掃流砂の除外。§127.11)
  public :: m_swflow_enc_plot_wall       ! エッジが区画の畦畔・落水口か(同上)
  public :: swall_edge                   ! エッジが海岸堤防の仮想壁面か(m_geomorph の掃流砂の除外。§207)
  public :: breach_share                 ! 河道と堤内地の間のエッジの、全壊した破堤口の割合(m_geomorph が土砂を通す分。§226)
  public :: m_swflow_enc_edge_bedshare   ! 側方 Neumann の辺の面で、掃流砂を通す割合(m_geomorph の境界の面。§220・§226)
  public :: m_swflow_enc_edge_flux             ! 測線計測のエッジ流量の観測口(opt%have_edge_flux と対)
  public :: m_swflow_enc_cell_flux             ! セルの単位幅流量の大きさ(m_geomorph の掃流砂の配分 fluv_route = 1。§152.8)
  public :: m_swflow_enc_nest_export, m_swflow_enc_nest_import   ! ネスティングのエッジ量の窓・帯(nesting_plan §3.5)
  public :: e_bc_wall                          ! m_nest が子の外縁条件(壁)を検査するため
                                         ! (m_record 専用・読み取り専用。§24.1/§24.2)
  public :: swflow_vh                    ! 矩形換算水深 vh の照会(§26/§30。
                                         ! 水質の濃度換算 conc = cq/vh 用)
  public :: m_swflow_enc_bc_ext_init            ! 外部データ付き放射境界の添字表の(再)構築(m_nest が呼ぶ。§15)
  public :: m_swflow_enc_nh_export, m_swflow_enc_nh_import, m_swflow_enc_nh_active   ! ネスティングの帯の φ(§16)
  public :: bcs, bc_open_face                  ! 開境界の面判定(m_geomorph の
                                               ! 開境界土砂フラックスが読む。読み取り専用)
  public :: bc_inflow_nooutflow                ! 区間流入が作った、水が出ていけない境界面
                                               ! (m_geomorph の掃流砂の境界面が読む。§19.12)
  public :: bc_neumann_cell                    ! 側方 Neumann の面と鏡像セル(m_geomorph の
                                               ! 掃流砂の境界面が読む。§90)
  ! submodule(m_swflow_enc_bc の側方 Neumann の境界面。§90)からのホスト結合参照のため
  ! 公開する。private のままだと gfortran が全呼び出しをインライン化してシンボルを
  ! 消し、submodule からリンクできない(m_boundary の interp_series と同じ事情)
  public :: calc_kth_flux
  public :: init_edge_mn                 ! 初めの状態のエッジの流量(submodule m_swflow_enc_bc が参照。同上。§240)
  public :: rivermouth_drop              ! 河口の段落ち(submodule m_swflow_enc_bc が参照。private だとリンクできない。§22)

  !--------------------------------------------------------------------
  ! モジュール内で共有される構造体と変数の宣言
  !   本モジュールの状態は用途別の「変数群」(allocatable スカラー)に束ねる
  !   (§71 0d): opt(選択肢)、nhp(NH)、bcs(境界条件)、dbr(土石流)、
  !   chn(堤防・河道幅・破堤)、sct(断面形 σ)、geo(幾何重み)と、
  !   submodule の私有状態 sx_mod / tx_mod / td_mod / nh_mod。実体は
  !   init(ensure_groups)が確保し、dispose が既定値へ戻す。複数インスタンス
  !   では m_swflow_enc_ctx_swap が move_alloc で丸ごと付け替える。
  !   新しい状態は既存の群の成分として足す(群を増やすときは t_enc_ctx・
  !   ctx_swap・ensure_groups・dispose も同時に更新。Check_modstate.py が検査)
  !--------------------------------------------------------------------
  !--------------------------------------------------------------------
  ! 変数群 opt: スキームの選択肢とパラメータ(sysparam・list_enc・list_channel から init が設定)
  !--------------------------------------------------------------------
  type t_enc_opt
    integer :: f_advection_term               ! 移流項の計算の有無
    integer :: f_pressure_term                ! 圧力項の計算の有無
    integer :: f_gravity_correction != 1       ! 重力の補正
    integer :: f_exflux_reduction != 1         ! reduction of excessive flux
    integer :: f_hcap_upwind != 1              ! セル境界水深 (0:両側平均, 1:上流側水深で頭打ち, 2:上流側水深,
                                            !   3:1 の頭打ちを、深く沈んだ斜面を下る辺でだけ、水面が水平なら
                                            !   両側平均までゆるめる。cap_he_slope。§221)
    integer :: f_adaptive_runge != 0           ! 適応的ルンゲクッタ (0: なし, 1: 流量の急に変わったエッジの再計算)
    integer :: f_time_center = 0              ! 時間中心 (0: なし, 1: 移流項と連続式のエッジ水深を半ステップ先の値に
                                            !   する。§166)
    integer :: f_front_velocity = 0           ! 乾いた床へ進む前縁のエッジの流速 (0: 従来, 1: 濡れた側のセルの水が乾いた
                                            !   側へ進んでいるとき、前ステップのエッジ流速と移流項の代わりに、濡れた
                                            !   側のセルの流速の射影を使う。calc_kth_momentum。§194)
    integer :: f_overfall = 0                 ! 格子の段を越える・落ちる流れの扱い (0: なし, 1: 段の縁の辺の駆動力に
                                            !   静水圧の下限を置き(edge_force_floor)、1 セルの天端へ登る辺の流量を
                                            !   限界流で頭打ちする(crest_flow_cap)。calc_kth_flux。§201)
    integer :: f_wall_length = 1              ! 仮想壁面を越える流量の、辺が受け持つ壁の長さ (1: 壁の長さに合わせた重み
                                            !   chn%wlw を式の流速・流量に掛ける, 0: 通過幅の全部。§203)
    integer :: f_friction_fastmath != 0        ! 摩擦項計算の高速化
    type(t_ffactor) :: ff                     ! 摩擦項の係数 1/h^(4/3) の状態(べき指数と表。m_ffactor。init が設定)
    integer :: f_advection_scheme             ! 移流項のスキーム (1: セル中心勾配 v1,
                                            !   2: 運動量保存形・1次風上, 3: 同+MUSCL。§68)
    integer :: f_rivermouth_drop              ! 河口から海へ段落ち強制
    integer :: f_opening_dynamic              ! 塞がれた開口の動的振り替え (0:なし, 1:河道
                                            !   セル間のエッジのみ, 2:全エッジ, 3:全エッジで
                                            !   塞がりを局所の平面から測る(既定)。§68.14・§68.41)。
                                            !   list_enc の 4 は、init が 3 と fwd_corner に直す
    integer :: f_scalar_scheme                ! スカラー輸送の移流スキーム (1: 1 次風上, 3: MUSCL。§78)
    integer :: f_scalar_flux = 0              ! スカラーを運ぶ流量 (0: 水の計算の流量 mn1 のまま, 1: 隣の列と混ざらない
                                            !   ように組み替えた流量 sx%mns。scalar_flux。§255)。list_enc の -1(自動。
                                            !   既定)は、init が 0 か 1 に直す(§262)
    integer :: f_advection_donor              ! 運動量保存形移流の風上供給元 (0:線 k 上の湿潤
                                            !   セル, 3:線 k の供給元の流量が面のセルへの
                                            !   最大の流入リンクの ε 倍未満なら u_e へ寄せ、
                                            !   側方面の乾湿判定を dd 未満で連続な重みに
                                            !   (§102)。list_enc の 4(既定)は、init が 3 と
                                            !   adv_stream に直す。1(河道セル間のエッジでは
                                            !   河道セルのみ。§68.18)と 2(流入面を全流入リンクの
                                            !   流量で重み付け)は 2026-11-07 に廃止)
    integer :: f_advection_bend = 0           ! 供給元が壁・乾床(3 では薄い水膜も)の流向面の風上値
                                            !   (0:u_e = 中立。§68.8, 1:面のセルへ流入する水が
                                            !   この辺の幅・流入時の水深で流れたときの流速。§110)。
                                            !   値は init が list_enc から写す(既定の 2 は、1 と
                                            !   adv_energy に直す)。ここの初期値 0 は init の前の値
    integer :: f_advection_lateral = 0        ! 側方面で横から入る水の扱い (0:平行リンクの流速(乾いて
                                            !   いれば中立), 1:平行リンクが入ってくる水に比べて薄い
                                            !   水膜なら代表させず、合流の不足分 (1 − cos θ) u_e を
                                            !   数える。斜めエッジの開口率も同じ判定。§110.25)。
                                            !   値は init が list_enc から写す(既定の 2 は、1 と
                                            !   adv_latflux に直す)。ここの初期値 0 は init の前の値
    ! 2026-11 に足した 4 つの値(list_enc の f_advection_donor = 4・f_advection_bend = 2・f_advection_lateral = 2・
    ! f_dry_head_cap = 4。developer.md §113。2026-11-21 から既定 = §114)は、それぞれ 1 つ前の値の規則に、追加の
    ! 規則を重ねたものである。init が「1 つ前の値 + 下のフラグ」に直すので、上の 4 つの整数は従来の値の範囲の
    ! まま読める
    logical :: fric_step = .false.            ! f_adaptive_runge = 0: 摩擦を、1 ステップの中の加速も数えた式で解く
                                            !   (friction_step。§283.25)。1 では、前のステップの速さで摩擦を決める
                                            !   半陰解法のまま。init が決める
    logical :: adv_stream = .false.           ! f_advection_donor = 4: 3 の規則に加えて、線 k の供給元の流速を、
                                            !   その連結が代表する流れの分だけに掛ける(流れごとの重み。stream_share)
    logical :: adv_energy = .false.           ! f_advection_bend = 2: 1 の規則に加えて、流向面の中立の分に、到着した
                                            !   水の速さからの加速を、エネルギー水頭を保存する形の移流項で数える
    logical :: adv_latflux = .false.          ! f_advection_lateral = 2: 1 の規則に加えて、平行リンクが、入ってくる
                                            !   水より速いとき、流量の比で、代表させる度合いを下げる(lateral_flux)
    logical :: cap_cellmean = .false.         ! f_dry_head_cap = 4: 3 の規則の、入ってくる流れの速さ u_a を、送り手の
                                            !   セルの平均流速の、辺の向きの成分で上から止める(cap_approach)
    logical :: cap_meanfloor = .false.        ! f_dry_head_cap = 5: 4 の規則の、沈んだ段の下限の調和平均を、
                                            !   min(両側平均, 受け手の水深の 2 倍) に置き換える(climb_limit。§221)
    logical :: fwd_corner = .false.           ! f_opening_dynamic = 4(§231・§232): 3 の規則に加えて、壁の角を切る斜めの
                                            !   エッジを、角の重み chn%crn の分だけ閉じる(角の規則。corner_fwd と
                                            !   submodule m_swflow_enc_adv)
    logical :: adv_diagonal = .false.         ! f_advection_diagonal = 1: 斜めエッジの側方面を、平行なエッジの検査体積との
                                            !   やり取りで数える(diag_side。§251・§252)
    logical :: adv_wide = .false.             ! 運動量保存形移流が、面のセルの隣のセルの 8 リンクの流量を読む
                                            !   (f_advection_lateral >= 1 の line_flow、f_advection_donor = 4 の
                                            !   src_fwd)。mn・fwd・frw をエッジ幅 2 で交換する(init が設定)
    integer :: f_inflow_edge                  ! 区間流入の外縁セルに接するエッジの扱い (0:接する
                                            !   エッジすべての移流項 0, 1:区間の内側へ向かうエッジ
                                            !   だけ移流項 0, 2:1 + そのエッジの流速のエネルギー
                                            !   上限。§68.40)
    integer :: f_dry_head_cap                 ! 乾燥セルへ向かうエッジ水深をエネルギー頭
                                            !   η + u_n²/2g − z_受け手 で頭打ち (0:なし, 1:受け手が
                                            !   乾燥のとき。§68.16。水面+速度水頭より高い乾いた
                                            !   地盤へは流さず、流せないエッジの流速も 0 にする,
                                            !   2:1 に加えて、受け手が濡れていても、その地盤が
                                            !   送り手の水位より高いとき。§108,
                                            !   3:登る辺(受け手の地盤が送り手の地盤より高い辺)を、
                                            !   受け手の乾湿によらず、送り手へ入ってくる流れの
                                            !   速度水頭も数えたエネルギー頭と、調和平均の下限で
                                            !   頭打ち。cap_he_climb。§110.24)。list_enc の 4(既定)は、
                                            !   init が 3 と cap_cellmean に、5 は、3 と cap_cellmean・
                                            !   cap_meanfloor に直す
    integer :: f_bank_mode                    ! 堤防の水理モード(下の e_bank_*)
    real :: bank_cw = -9999.0                 ! 堤防の越流の自由越流の係数 C(-9998 以下 = 未指定 = 本間の
                                            !   0.35・0.91 の式のまま。指定時は潜り越流を C × 0.91/0.35。§162)
    integer :: f_diffusion_term               ! 拡散項の計算 (0:無効, 1:定数, 2:ゼロ方程式)
    logical :: have_diff = .false.            ! 拡散項を計算する(f_diffusion_term > 0、nh_break_visc > 0
                                            !   または wf_break_visc > 0。init が設定)
    logical :: have_gp = .false.              ! 水面の勾配の項の g′ の補正を足す(f_gravity_correction = 3 かつ
                                            !   f_pressure_term > 0。init が設定。§100)
    real :: wf_break_visc = 0.0               ! 波浪場の砕波による水平混合の係数 M(§90)
    real :: p_diagratio != 2 / (2 + sqrt(2.))  ! ratio of diagonal component
    real :: p_adv_upwind_index != 0.0          ! upwind index of advection term
    real :: p_adv_donor_eps = 0.1             ! f_advection_donor = 3 のしきい値 ε(§102)。f_advection_bend = 1 の
                                            !   流入の割合のしきい値と、流入の線の先のセルが同じ水体かの
                                            !   水深の比のしきい値にも使う(§110)。4 つの値の規則の、分ける元・
                                            !   比べる元の流量が取るに足らない大きさかのしきい値にも使う(§113.9)
    real :: p_adprunge_thresh != 1.5           ! threshold of adaptive Runge-Kutta
    real :: p_diffusion_nu != 0.0              ! 拡散項の動粘性係数 (m2/s。モデル2では
                                            !   加算のバックグラウンド粘性)
    real :: p_diffusion_alpha != 0.41/6        ! ゼロ方程式モデルの係数 α (ν=ν0+α·u*·h)
    integer :: f_bore_visc = 0                ! 段波の先頭だけに働く人工粘性 (0: なし, 1: 水深が増えていて流れが集まって
                                            !   いるセルだけに、水深の増える割合に比例する粘性を置く。submodule
                                            !   m_swflow_enc_diff の bore_visc・bore_edge。§283)
    real :: p_bore_visc = 2.0                 ! その係数 c (ν = c·Δx·Δy·(∂h/∂t)/h)
    integer :: f_bank_opening                 ! 開口補正 (0:なし, 1:振り替え)
    integer :: f_channel_advection            ! 河道セルを含むエッジの移流項 (1:通常, 0:落とす)
    logical :: have_edge_flux = .false.  ! エッジ流量の観測口が使えるか
                                            ! (ENC の init 後 true。STG では false のまま。§24.2)
    ! 浮遊砂の二次流の輸送(geomorph の susp_secflow。m_swflow_enc_set_secflow が swflow init より前に設定。§182)
    logical :: sedsec = .false.               ! 浮遊砂を水深平均の流速に加えて α_s r (−v, u) で運ぶ
    type(t_secflow) :: sec                    ! 平衡二次流の係数(N*・|r| の上限・最小流速。f_secflow と共通)
    real :: sec_ck = 0.0                      ! 浮遊砂の鉛直拡散係数 ε = c_k κ u* h の c_k
    real :: sec_wf = 0.0                      ! 浮遊砂の沈降速度 w_f (m/s)
  end type
  type(t_enc_opt), allocatable :: opt
  !--------------------------------------------------------------------
  ! 変数群 nhp: 非静水圧(1 層 NH)補正の選択肢と親側の作業配列(submodule m_swflow_enc_nh。docs/nonhydrostatic_plan.md)
  !--------------------------------------------------------------------
  type t_enc_nhopt
    integer :: f_nonhydrostatic = 0           ! 0: 静水圧(既定), 1: 1 層 NH 補正
    real :: nh_hmin = 0.1                     ! NH を適用する最小水深 (m)
    integer :: nh_solver = 3                  ! 反復ソルバ (1: Jacobi, 2: CG, 3: 対角の前処理つきの CG・BiCGStab(既定))
    integer :: nh_itmax = 500                 ! 反復回数の上限
    real :: nh_tol = 1.0e-6                   ! 相対収束判定
    integer :: f_nh_adaptive = 0              ! 活性集合 (0: マスク内全域, 1: 検出セル+縁)
    integer :: nh_detector = 1                ! 検出量 (1: 分散型 χ, 2: 絶対型 |βDa*|/g)
    real :: nh_chi_on = 0.06                  ! 検出の閾値
    integer :: nh_margin = 0                  ! 縁の幅(セル数。0: 2H/Δx から自動)
    real :: nh_amin = 1.0e-5                  ! 検出の下限 |βDa*| (m/s²)
    real :: nh_arel = 1.0e-3                  ! 検出の相対下限(領域最大の |βDa*| に対する比)
    integer :: f_nh_breaking = 0              ! 砕波スイッチ (0: なし, 1: ∂η/∂t > α√(gh) のセルを静水圧に)
    real :: nh_break_alpha = 0.6              ! 砕波開始の閾値 α
    real :: nh_break_beta = 0.3               ! 砕波前線の伝播の閾値 β
    integer :: nh_break_type = 3              ! 砕波の判定量 (1: ∂η/∂t, 2: フルード数, 3: 水面勾配)
    real :: nh_break_fr = 0.6                 ! フルード数判定の閾値
    real :: nh_break_slope = 0.3              ! 水面勾配判定の閾値
    integer :: nh_break_margin = 0            ! 砕波セルの縁の幅(セル数。0: 2H/Δx から自動)
    real :: nh_break_visc = 0.0               ! 砕波域の渦粘性係数 δ_b²(0: なし。plan §15)
    integer :: nh_bc_margin = 0               ! 強制境界から静水圧のままにするセル数(0: 2H/Δx から自動)
    integer :: f_nh_slope = 0                 ! 底面勾配項 (0: Version 1 平坦床, 1: Version 2)
    integer :: f_nh_bottom = 0                ! 動く底面の加速度項 (0: なし, 1: z̈_b を NH の源項に。plan §16)
    integer :: f_nh_advection = 0             ! 鉛直加速度の移流項 (0: 省く, 1: u·∇(∇·u) − (∇·u)² を右辺に足す。§165)
    real :: nh_adv_gmax = 0.5                 ! 移流項が作る鉛直加速度の上限(g の倍数。0: 上限なし)
    real, allocatable :: nh_nub(:,:)          ! 砕波域の渦粘性 ν_b (1:nx, jsh:jeh)。nh_break_visc > 0
                                            !   のときだけ確保。nh_project(breaking_switch)が
                                            !   担当帯に書いて halo 交換し、次ステップの
                                            !   diff_prepare が ν に加える(1 ステップ遅れ)
    logical :: nh_active = .false.            ! NH ON(init が f_nonhydrostatic から設定)
    real, allocatable :: nh_he(:,:,:)         ! momentum が面流束に使ったエッジ水深 he
                                            !   (1:4, 0:nx, jsh-1:jeh)。NH ON のときだけ確保。
                                            !   calc_kth_momentum が書き、nh_project が
                                            !   mn1 = uv·he の再構成に読む
  end type
  type(t_enc_nhopt), allocatable :: nhp
  ! 境界条件(t_boundary)から bc_init が構築する私有状態(辺型・面型・基準
  ! 水位等)。型と実体は親、構築は submodule m_swflow_enc_bc(§13 の様式)
  !--------------------------------------------------------------------
  ! 変数群 bcs: 境界条件の私有状態(submodule m_swflow_enc_bc の bc_init が構築)
  !--------------------------------------------------------------------
  type t_enc_bcstate
    logical :: have_open_bc = .false.         ! 開いた面(不透過でない)があるか
                                            !   (bc_init が設定。protected 不可:
                                            !   nvfortran は submodule のホスト結合を
                                            !   use 結合扱いし書き込みを拒否する。§13)
    integer :: f_bc_side(1:4) = e_bc_wall     ! 外縁4辺の境界条件型(W,E,N,S)
    logical :: have_inflow = .false.          ! 区間流入があるか(bc_init が設定。区間流入の
                                            !   外縁セルに接するエッジの判定を、区間流入のない
                                            !   計算で丸ごと飛ばす。§68.40)
    logical :: have_neumann = .false.         ! 側方 Neumann の辺があるか(bc_init が設定。§90)
    logical :: adv_neumann = .false.          ! 側方 Neumann の境界面の移流項を adv_neumann で求めるか
                                            !   (側方 Neumann の辺があり運動量保存形の移流のとき。bc_init)
    logical :: have_nm_void = .false.         ! 側方 Neumann の辺に、計算しないセル(x = 0)が接するか
                                            !   (neumann_void_init が設定。§230)
    logical, allocatable :: nm_void(:,:)      ! 辺に接するそのセルの位置((j,W/E)・(i,N/S)。接するときだけ
                                            !   確保。bc_open_face が、その外への面を閉じる)
    logical :: river_exit = .false.           ! 幅のある川が、西・東の自由流出の辺から出るか(全ランク同値。bc_init が
                                            !   設定)。真なら、エッジの流速の隣の行を毎ステップ交換する(§257)
    integer, allocatable :: bt_cell(:,:)      ! 外縁面の型(セル別。(j,W/E)・(i,N/S)。
                                            !   辺の型を初期値とし流入区間が上書き)
    real, allocatable :: bc_eta_cell(:,:)     ! 放射境界の基準水位(セル別)
    logical :: have_ext = .false.             ! 外部データ付き放射(Flather)の境界セルがあるか
                                            !   (nesting_plan §15。bc_ext_init が設定)
    integer, allocatable :: bc_ext_idx(:,:)   ! 外部データの添字(セル別。(j,W/E)・(i,N/S)。
                                            !   0 = 静的基準水位の従来式)
    real, allocatable :: bc_ext_eta(:)        ! 現時刻の外部水位 η_e(boundary_uvmn が b%ext から写す)
    real, allocatable :: bc_ext_une(:)        ! 現時刻の外部流速の辺の外向き法線成分 u_n,e
    logical, allocatable :: bc_ext_act(:)     ! 現時刻に有効か(偽 = 面を閉じる)
    real, allocatable :: infl_wseg(:)         ! 各流入区間の開口幅の合計 (m)(受け口係数込み)
    real, allocatable :: infl_cfac(:,:)       ! 区間の面エントリ別の受け口係数 (1:ncell, 1:ninflow)。
                                            !   流入セルが流量を渡せる内部エッジ(有効な近傍)の数を
                                            !   区間内の最大数で正規化したもの(壁の角・nodata に接する
                                            !   端のセルで < 1。直線区間の内部は厳密に 1.0)。均等按分と
                                            !   重み按分の両方の重みに乗じる。§69.9 対策 (a)
    real, allocatable :: infl_hseg(:)         ! 区間の面エントリ別の水深と、続けて地盤高(重み按分の
                                            !   作業配列。全ランクが同値を共有)
    real, allocatable :: infl_dseg(:)         ! 同じく、重みに使う深さ(区間の平均の水位から測る。inflow_share)
  end type
  type(t_enc_bcstate), allocatable :: bcs

  ! 土石流モデルの結合(debris_plan.md §2.3-2.4)
  !   有効判定は s%debris_active(m_geomorph_init が設定)。パラメータは
  !   m_geomorph の init_debris が m_swflow_enc_set_debris で渡す
  !   (namelist の所有は list_geomorph。swflow init より前に呼ばれる契約)。
  !   運動量への hs 算入(重力・圧力項の水面 = z+h+hs、摩擦水深 = h+hs)は
  !   debris_active で常時、クーロン抵抗と降伏判定は db_res=1 のとき有効
  !--------------------------------------------------------------------
  ! 変数群 dbr: 土石流抵抗則のパラメータと曲率項(m_geomorph が m_swflow_enc_set_debris で設定。swflow init より前)
  !--------------------------------------------------------------------
  type t_enc_debris
    integer :: db_res = 0                     ! 抵抗則 (0:マニングのみ, 1:クーロン+マニング,
                                            !   2:江頭構成則, 3:高橋・中川1991,
                                            !   4:Voellmy, 5:一定停止応力)
    real :: db_tanphi = 0.0                   ! tan(内部摩擦角)
    real :: db_sgrav = 0.0                    ! 土粒子の水中比重 s
    real :: db_vstop = 0.0                    ! 降伏判定の速度閾値 (m/s)
    real :: db_cstar = 0.0                    ! 河床の充填濃度 C*(降伏応力の (C/C*)^{1/5})
    real :: db_cmin = 0.0                     ! 江頭層流則の濃度下限(未満はマニング)
    real :: db_d50v = 0.0                     ! 代表粒径 d (m)(層流則の (h/d)^{-2})
    real :: db_kcol = 0.0                     ! 前計算 k_d・(σ/ρ)・(1−e²)(層流則第2項)
    real :: db_mu = 0.0                       ! Voellmy 摩擦係数 μ(db_res=4)
    real :: db_xi = 0.0                       ! Voellmy 乱流係数 ξ (m/s²)(db_res=4)
    real :: db_tauy = 0.0                     ! 一定停止応力 τ_y (Pa)(db_res=5)
    integer :: db_curv = 0                    ! 曲率項の有無(f_dbcurv)
    integer :: db_immexp = 1                  ! 高橋・中川の掃流状集合流動の抵抗の (d_L/h) の指数(1 か 2。
                                              !   developer.md §28.18)
    real, allocatable :: acv(:,:)             ! セルの遠心加速度 a_c (m/s²)(1:nx, jsh:jeh)
    real, allocatable :: gsx(:,:), gsy(:,:)   ! セルの流動面の勾配 ∂η/∂x, ∂η/∂y(降伏の静止判定の
                                              !   接線成分。db_res>=1 のみ確保。§28.16)
  end type
  type(t_enc_debris), allocatable :: dbr
  real, parameter :: db_rhow = 1000.0       ! 清水密度 (kg/m³)(τ_y を加速度に落とす
                                            !   換算。混合密度 ρm = ρw(1+sC))
  ! 曲率項(developer.md §28.10。RAMMS: Fischer ら 2012 と同じ扱い)
  !   垂直応力に遠心加速度 a_c = uᵀHu/√(1+|∇z|²)(H = z の Hessian、u = セル
  !   流速ベクトル)を算入し、降伏項に倍率 max(0, 1 + a_c/g_n) を乗じる
  !   (g_n = 垂直方向の重力 = √(g・ge)。ge = g cos²θ の Ni 補正と整合)。
  !   凹(谷底・屈曲部外側)で減速、凸(遷急点・尾根)で摩擦低下。1+a_c/g_n<0
  !   (浮上条件)は 0 に切る。a_c はセルごとに時刻 n の u, v, z で前計算
  !   (curv_prepare。RK 内不変。hs と同じ近似)し、辺では両セルの平均。
  !   f_dbcurv=0 では配列未確保・パス未実行・aye 不変(ビット一致)
  ! 江頭構成則の定数(原式固定。典拠: 江頭・芦田・矢島・高濱(1989)の
  ! 抵抗則 = 江頭(1993)講座 式(25)、Morpho2DH Solver Manual 式(17)(19)。
  ! k_f は 0.16〜0.25 の範囲が示されており Morpho2DH の 0.16 を採用)
  real, parameter :: db_kf = 0.16           ! 間隙流体の乱れの係数 k_f
  real, parameter :: db_kd = 0.0828         ! 粒子非弾性衝突の係数 k_d
  real, parameter :: db_yexp = 0.2          ! 降伏応力の指数 1/n(n=5。Morpho2DH 式(17))
  ! 高橋・中川(1991)新砂防 44(3) の定数(原式固定。db_res=3。式(22)-(25))
  real, parameter :: db_tana = 0.45         ! 石礫群の流動時の摩擦係数 tanα'
  real, parameter :: db_apr = 4.0           ! ダイラタント項の係数 A'
  real, parameter :: db_c49 = 0.49          ! 掃流状集合流動の抵抗係数(= 0.7²)
  real, parameter :: db_cbl = 0.4           ! 掃流状域の濃度閾値(C ≤ 0.4C*)
  real, parameter :: db_hdmud = 30.0        ! 泥流域の相対水深閾値(h/d ≥ 30 でマニング)

  ! 堤防(仮想壁面)モデル(developer.md §17)
  !   有効化は fn_channel の fn_bank / bank0 の有無(g%bank_active)。
  !   天端の絶対標高は geoinfo が河道セルごとに構築済み(g%zbank)。
  !   水理モード f_bank_mode は fn_channel の &list_channel から読む
  !--------------------------------------------------------------------
  ! 変数群 chn: 堤防(仮想壁面)・サブグリッド河道幅・開口補正・動的振り替え・破堤・動的通水率(submodule m_swflow_enc_channel が構築)
  !--------------------------------------------------------------------
  type t_breach
    integer :: ic = 0, jc = 0               ! 河道セル
    integer :: il = 0, jl = 0               ! 堤内地セル
    integer :: nval = 0                     ! 時系列データ数
    real, allocatable :: val(:,:)           ! 時系列 (1:2, 1:nval) = (s, 割合0〜1)
    real :: zcrest0 = 0.0                   ! 初期天端(セル対を帯内に持つランクのみ有効)
    real :: zgnd0 = 0.0                     ! 基準地盤 = 入力の地盤(同上)
    real :: zeff = 0.0                      ! 現時刻の実効天端(breach_update が更新)
  end type
  type t_enc_channel
    logical :: have_bank = .false.            ! 堤防天端が有効か
    integer, allocatable :: nwall(:,:)       ! セルの堤防壁エッジ本数(堰流量の追い越し禁止上限の分母。
                                            !   §68.29 (C')。have_bank のとき bank_init が帯+ハロで構築。
                                            !   水田の区画の畦畔・落水口(have_pwall)のエッジも足す。§127.8)。
                                            !   f_wall_length = 0 だけが使う(1 は wws)
    ! 仮想壁面の辺が受け持つ壁の長さ(f_wall_length = 1。§203)。壁のある計算だけで確保する。静的
    ! (wall_length_init と、水田の区画の登録 m_swflow_enc_set_plot_walls が作る)
    logical :: have_wclose = .false.          ! 閉じた辺(壁のある川を角でまたぐ陸どうしの斜めの辺)があるか。
                                              !   閉じた辺は frw = 0(全ランク同一)
    real, allocatable :: wlw(:,:,:)           ! 壁の辺の重み = 受け持つ壁の長さ / 通過幅。越流の式の流速・流量に
                                              !   掛ける。(1:4, ish-1:ieh, jsh-1:jeh)。壁でない辺は 1
    real, allocatable :: wws(:,:)             ! セルの壁の辺の mn2dh × 重み の合計(1 ステップで水位差を追い越さない
                                              !   上限の分母)。(ish:ieh, jsh:jeh)。水位を与えるセル(sw)は 0
    logical :: have_swall = .false.           ! 海岸堤防天端が有効か(§17 一般化)
    logical :: have_vwall = .false.           ! 移流項の近傍の判定と開口の振り替えで見る仮想壁面があるか(河道の
                                            !   堤防・海岸堤防。f_wall_length = 1 では水田の区画の畦畔も。
                                            !   §134・§134.9・§229)
    integer :: f_swall_mode = 0               ! 海岸堤防の水理モード(e_bank_* と同義)
    logical :: have_bopen = .false.           ! 開口補正が有効か(have_bank との合成)
    logical :: have_width = .false. ! サブグリッド河道幅が有効か(g%width_active)
    logical :: have_frw = .false.  ! エッジ通過幅係数 frw が有効か
                                            !   (have_bopen または have_width)
    logical :: have_gvw = .false.             ! 家屋の空隙率を辺の流量に掛けるか(fn_gv 指定時。developer.md §148)。
                                            !   運動方程式は空隙の中の流速の式なので、辺の流量は
                                            !   u·h_e·(辺の通過率 = 両側の空隙率の調和平均。gv_edge)。
                                            !   流速 uv はそのまま(セル流速の再構成・摩擦・抗力は空隙の中の流速)
    logical :: adv_drop_rw = .false.          ! 河道セルを含むエッジで移流項を落とすか
    real, allocatable :: frw(:,:,:)           ! エッジ別通過幅係数 (1:4, 0:nx, jsh-1:jeh)。
                                            !   開口補正は法線成分 2, 4 のみ、幅キャップは
                                            !   河道—河道の全成分に乗る
    real, allocatable :: wfrac(:,:)           ! セルの河道平面積率 (1:nx, jsh:jeh)。
                                            !   非河道・幅情報なしセルは 1
    logical :: have_fwd = .false.             ! 動的振り替えが有効か
    logical :: fwd_restored = .false.         ! 保存状態から fwd を復元したか(restore_state が設定)
    real, allocatable :: fwd(:,:,:)           ! 動的通過幅係数 (1:4, 0:nx, jsh-1:jeh)
    real, allocatable :: crn(:,:,:)           ! 角の規則(opt%fwd_corner)の、斜めのエッジが壁の角を切る重み c(0〜1)。
                                            !   (1:2, ish-1:ieh, jsh-1:jeh)。1 は成分 1 のエッジ (i,j)-(i+1,j+1)、
                                            !   2 は成分 3 のエッジ (i,j+1)-(i+1,j)。有効なときだけ確保する(§232)
    logical :: have_breach = .false.          ! 破堤サイトがあるか(breach_init が設定)
    integer :: br_diag = 1                    ! 斜めエッジの連動(f_br_diag。0: サイトのエッジだけ、
                                              !   1: 法線サイトに触れる斜めエッジも同じ実効天端。既定。
                                              !   f_wall_length = 1 では、サイトの側の半分だけ(§203)。
                                              !   破堤サイトがあるときだけ breach_init が設定して使う)
    integer :: br_flow = 1                    ! 全壊した破堤口の流れと土砂(f_br_flow。1: 浅水流の解を自由越流の
                                              !   流量で頭打ちにし、土砂も通す。既定, 0: 堰の式だけ。§226)
    integer :: nbr = 0                        ! 破堤サイト数
    type(t_breach), allocatable :: br(:)      ! サイトリスト(全ランク同一)
    integer, allocatable :: ibr0(:), ibr1(:)  ! (jsh:jeh)
    integer, allocatable :: ibrs(:)           ! 行順に整列したサイト番号
    ! 水田の区画の畦畔(仮想壁面)と落水口(水田貯留の表現 B。docs/paddy_plan.md §14、
    ! developer.md §127.8)。m_paddy が m_swflow_enc_set_plot_walls で登録する(無効時は確保
    ! しない)。m_paddy が台帳のために読む
    logical :: have_pwall = .false.           ! 区画の畦畔があるか
    integer, allocatable :: pid(:,:)          ! 区画番号 (ish:ieh, jsh:jeh)。0 = 水田でない
    integer, allocatable :: pod(:,:)          ! 落水口の向き 1〜8(出口セル。ほかは 0)
    integer, allocatable :: pcl(:,:)          ! 装置の種類 1・2(区画のセル。ほかは 0)
    real, allocatable :: pzl(:,:)             ! 畦畔の天端を決めるセルの高さ(初期の地盤 + 畦畔高
                                              !   (区画のセル)、初期の地盤(ほか))。天端はエッジの
                                              !   両端(市松の角は 4 セル)の最大
    type(t_pddev) :: pdev(1:2)                ! 種類ごとの落水口の装置
    type(t_gtab) :: pgt                       ! 円の穴の積分の表
    logical :: have_cwd = .false.
    logical :: cwd_restored = .false.
    real, allocatable :: cwxd(:,:), cwyd(:,:)   ! (1:nx, jsh:jeh)。使うのは js:je
    real, allocatable :: cwx(:,:), cwy(:,:)   ! セルの方向別通水率 (1:nx, js:je)。
                                            !   幅キャップによるセル開口の減衰率
                                            !   (キャップ後/キャップ前の開口和の比)。
                                            !   continuous / restore_uvmn が u,v を
                                            !   これで除算し、vv・摩擦・抗力・移流が
                                            !   河道内流速を見る。m,n は正規化しない
                                            !   (§18。フラックス測線の実流量の条件)
  end type
  type(t_enc_channel), allocatable :: chn
  integer, parameter :: e_bank_weir = 0     ! 越流のみ(単純堤防): 双方向とも天端まで不透過
  integer, parameter :: e_bank_oneway = 1   ! 樋門(逆止弁): 堤内→河道のみ透過、逆は天端まで不透過
  integer, parameter :: e_bank_pump = 2     ! 強制排水: 堤内→河道は河道水位によらず常時段落ち

  ! 堤防時の開口補正(developer.md §18)
  !   壁で恒久的に塞がれた斜め開口の通過幅シェアを、同じ横断方向の
  !   河道—河道「法線」エッジ(成分2, 4)へ振り替える。直線の幅1セル
  !   河道で通過幅が法線開口(lp ≈ 0.414)に縮退する過小通水を治し、
  !   横断方向の開口合計は面全長で厳密に保存される。斜めエッジと
  !   壁エッジ(越流の敷幅)は不変。塞がりゼロのエッジは係数1で
  !   現行と厳密一致(退化性)。frw は init で構築する静的テーブルで、
  !   時間ループでは読み取り専用(w8mx 等の重み定数と同格の扱い)

  ! 幅の極端に狭いサブグリッド河道のセルを閉じた開口と数える幅の比(developer.md §137。独自)。
  !   開口の動的振り替え(build_fwd の角のセル)と通水率の開口和(build_cw・cw_cell・build_cwd の
  !   隣のセル)で、比べる側のセルの幅(面長で頭打ち)のこの割合より狭いセルを、領域の外と同じに数える
  real, parameter :: p_wclose = 0.05

  ! サブグリッド河道幅(developer.md §18)
  !   河道幅 W(g%wrw。セル属性)から2つの静的補正を導く:
  !   (1) 通水: 河道—河道エッジの通過幅係数を min(W_e/面長, 1) 倍する
  !       (W_e = 両セルの正の幅の最小値。frw に開口補正と重畳)。
  !   (2) 貯留: セルの平面積率 wfrac = min(W·L_ch/(dx·dy), 1) で
  !       水深換算を除算補正する(gv と同じ意味論の水深依存なし版。
  !       L_ch = 河道隣接8近傍への半距離の総和)。
  !   W ≥ 面長・平面積率 1 のセルでは係数がちょうど 1 となり、
  !   解像河道(掘り込み+壁)の表現と厳密に一致する(退化性)。
  !   セル内の非河道部の貯留は表現しない(河道セルの水位=河道内水位)
  ! chn(have_width/have_frw/frw/wfrac/have_fwd/fwd)は公開: m_geomorph の
  ! 掃流砂・m_wq・流木・瓦礫・積雪・氷河が「水と同じ開口・同じ貯留補正」で
  ! 読む(読み取り専用の規約。書き手は本モジュールと submodule
  ! m_swflow_enc_channel のみ)。protected は付けられない: submodule 内の
  ! 構築(allocate・代入)を nvfortran がホスト結合でなく use 結合とみなし
  ! 0155 エラーにする(§13)
  ! 塞がれた開口の動的振り替え(developer.md §68.14)
  !   静的な frw(堤防壁)と同じ規則を、「隣接セルの地盤が水面より高い」
  !   ことで塞がれた開口に毎ステップ適用する。塞がり率
  !     s = clamp((z_n − z_c) / h_c, 0, 1)
  !   (z_n: 斜め先セルの地盤、z_c, h_c: 自セルの地盤と水深。領域外・無効
  !   セルは s = 1)は水位の連続関数で、平坦な開水面(z_n = z_c)では 0 =
  !   既存スキームと厳密一致。振り替え先は軸エッジ(成分 2, 4: lp → lp +
  !   nb·ld)と斜めエッジ(成分 1, 3: 自然幅 dx·dy/dr まで)で静的規則と同形。
  !   自然幅までの振り替えなので Σ w8mx·fw = 1 となり u, v の正規化は不要。
  !   表 fwd はステップ頭に h^n, z^n(ハロ幅 2)から各ランクが帯の必要
  !   エッジ行を冗長構築し、frw と同じ読取点で乗じる(frw と併用時は積。
  !   堤防壁で既に静的に振り替えた斜め先は数えない)。状態なし
  !   (リスタートでは復元した h から再構築 → restore_uvmn の u,v,m,n は
  !   保存時の値と最終桁で異なりうる。§68.14)
  ! 破堤(developer.md §18。構築・更新は submodule m_swflow_enc_channel)
  !   サイト=セル対 (ic,jc)-(il,jl) で一意に決まるエッジ。実効天端を
  !   時系列 f(t)(1=天端高, 0=堤内地盤高)で変える:
  !     zeff(t) = zgnd0 + f(t)·(zcrest0 − zgnd0)
  !   f>=1 は zcrest0 に厳密固定=無破堤とのビット一致条件。f<=0(全壊)は、f_br_flow = 1(既定)では
  !   「壁なし」(番兵 zbank_none)で、エッジは両側の動いた地盤を底にした浅水流の解になる(自由越流の流量で
  !   頭打ち。bank_wall の breach_flow。§226)。f_br_flow = 0 では zgnd0 に厳密固定した堰の越流のまま。
  !   履歴状態なし(t の純関数)のため save/restore 対象外。基準地盤
  !   zgnd0 は堤内地セルの入力の地盤 g%z で静的(侵食に追従しない。§7.10)。
  !   型と状態を親に置くのは frw/wfrac/cwx と同じ様式(submodule 内に
  !   置けない理由は §13 の classic flang 系不具合2件)
  ! 行バケット: 行 jc にあるサイトの並び ibrs(ibr0(jc):ibr1(jc))。
  ! bank_wall のゲート(サイトのない行は整数比較1回で素通り)

  ! 動的な通水率(壁なし幅モード = 幅 + 動的開口 fwd のとき。§68.32)。
  ! 非河道近傍のエッジを塞がり率 s(sblk。fwd と同じ)の重み (1 − s) で開口和に
  ! 入れる: 乾いて高い側方は壁と同値(除外)、湿った氾濫原は開いた面。静的
  ! cwx は乾いた側方を q = 1 で数えて希釈され、W < 自然幅のセル流速が過小に
  ! なっていた。ステップ頭に fwd と一緒に構築し、リスタート状態にも保存する
  ! (最終ステップの正規化が使った表を restore_uvmn が再現する条件)

  ! ---- 河道断面形の一般化 σ(h) = (h/D)^m(§26)----
  ! sx%h1 は σ 有効時「矩形換算水深 vh = ∫σdh'」として運用する
  ! (真の体積 = vh×gv×wfrac×セル面積)。既存の加算式は無変更で、
  ! 変換は連続式開始時 sect_v とコミット時 sect_hinv に集約される。
  logical, parameter :: f_sect_rk = .true.  ! RK 内の仮水深更新で σ を再評価する
                                            !   (コンパイル時切替。.false. = RK 中は
                                            !    矩形近似=従来の加算式。コスト比較用。§26)
  !--------------------------------------------------------------------
  ! 変数群 sct: 河道断面形の一般化 σ(h) = (h/D)^m(§26)
  !--------------------------------------------------------------------
  type t_enc_sect
    logical :: have_sect = .false.            ! σ が有効か(p_sect_m>0 かつ遷移深さ源あり)
    real :: sect_m = 0.0                      ! 形状指数 m(0=矩形)
    real :: sect_mp1 = 1.0                    ! m+1(前計算)
    real :: sect_rmp1 = 1.0                   ! 1/(m+1)
    real :: sect_mfac = 0.0                   ! m/(m+1)
    real, allocatable :: screst(:,:)
    real, allocatable :: sdep(:,:)            ! 断面遷移深さ D (1:nx, jsh:jeh)。
                                            !   0 = σ 非適用セル(恒等写像)
    real, allocatable :: sfl(:,:)             ! 床の割合 f (sdep と同じ形)。0 = 冪の形 σ = (h/D)^m(河道)、
                                            !   > 0 = 階段形 σ = f(h < D)、1(h ≥ D)(水田の二室化。§26.3)
    real, allocatable :: frw0(:,:,:)          ! 幅キャップ「前」の frw のコピー
                                            !   (σ 有効時のみ。cw_cell の h 依存
                                            !    再評価が静的 cwx/cwy と同じ比の
                                            !    分母・分子を作るための保存。§26)
  end type
  type(t_enc_sect), allocatable :: sct
  real, parameter :: sect_sgmin = 0.01      ! σ の下限(乾燥近傍の感度増幅の抑制)
  ! σ 断面の天端標高(1:nx, jsh:jeh)。D(t) = screst − s%z(t) で、河床変動
  ! (geomorph・溶岩・外部 z)に D が追従する(§26 の 2026-10-04 改定)。静的
  ! データ(zbank または g%z + drw)から決まるため保存状態は不要(リスタート
  ! では build_sdep が復元した s%z から同じ D を再現)。非適用セルは screst_none
  real, parameter :: screst_none = -1.0e30

  ! 流れの向きに合わせた分散(§243)の、1 つの物質の係数と作業配列。disp_prepare がステップの頭に w を求め、
  ! advect_scalar に渡す。w が確保されていなければ分散なし。w は保存しない
  type t_disp
    real :: al = 0.0                 ! 流れの方向の分散の係数 α_L(D_L = α_L h u*。無次元)
    real :: at = 0.0                 ! 横断の方向の分散の係数 α_T(D_T = α_T h u*。<= α_L)
    real, allocatable :: w(:,:,:)    ! セルごとの係数(第1添字): 1〜4 = 8 近傍のリンクの重み × dt(1 = 東西、
                                     ! 2 = 南北、3 = i と j が同じ向きに進む斜め、4 = 逆の斜め。無次元)、
                                     ! 5 = D_T dt (m2)、6 = (D_L − D_T) dt/|V| (m·s。流量に掛けると分散になる長さ)、
                                     ! 7 = 単位幅流量 |V| vh (m2/s)
    real :: lim = 0.0                ! 重みの和(陽解法の安定数)の上限(水質は wq_diff の安定数の分だけ下げる)
    real :: smax = 0.0               ! 上限を超えたセルの、抑える前の安定数の最大(自帯。この実行の中。警告用)
    integer :: nst = 0               ! 上限を超えたセルのあったステップの数(同上)
    character(len=64) :: what = ""   ! 警告に書く名前(物質と設定)
  end type

  ! 状態変数の構造体の宣言と定義
  type t_enc_status
    real, allocatable :: uv(:,:,:)   ! セル境界での流速(符合は中心セルから近傍セルに向かい正)
    real, allocatable :: mn(:,:,:)   ! セル境界での流量(時刻n。ステップ中は読み取り専用)
    real, allocatable :: mn1(:,:,:)  ! セル境界での流量の書き込み先(時刻n+1。completeでmnへコミット)
    real, allocatable :: h1(:,:)     ! セル中心での計算済み水深
    real, allocatable :: rout(:,:)   ! セルの流出の縮め率(continuous が求め scale_cell_outflow が使う。1 = 縮めない。
                                     ! ステップごとの作業配列で保存しない。f_exflux_reduction > 0
                                     ! のときだけ確保。§94)
    real, allocatable :: hs1(:,:)    ! 浮遊砂柱状量の書き込み先(時刻n+1。completeでs%hsへ
                                     ! コミット。s%sed_active のときだけ確保)
    real, allocatable :: hsk1(:,:,:) ! 粒径階ごとの土砂柱 s%hsk の書き込み先(同上の意味論。混合粒径と土石流の
                                     ! 併用 = s%hsk が確保されているときだけ確保。hs1 はその和。§139)
    real, allocatable :: cq1(:,:)    ! 輸送物質柱状量の書き込み先(同上の意味論。
                                     ! s%wq_active のときだけ確保。§30)
    real, allocatable :: hss1(:,:)   ! 地表塩水層厚の書き込み先(同上の意味論。
                                     ! s%salt_active のときだけ確保。§47)
    real, allocatable :: hd1(:,:)    ! 流動流木柱状量の書き込み先(同上の意味論。
                                     ! s%dw_active のときだけ確保。§50)
    real, allocatable :: hbd1(:,:)   ! 流動瓦礫柱状量の書き込み先(同上の意味論。
                                     ! s%bd_active のときだけ確保。§63)
    ! --- 漂流物(s%df_active のときだけ確保。§267)---
    real, allocatable :: dfn1(:,:)   ! 漂流物の柱状量の書き込み先(drift_advect が 1 群ずつ運んでその場で s%dfn へ
                                     ! 戻すので、全群で共用の 1 枚)
    type(t_disp), allocatable :: dsd(:)  ! 広がりの係数の表(係数の組が同じ群は共用。広がりのない群は使わない)
    integer, allocatable :: kdsd(:)  ! 群 → 表の番号(0 = 広がりの表なし)
    real, allocatable :: sqx(:,:), sqy(:,:)  ! 浮遊砂の二次流の輸送の速度 α_s r (−v, u) (m/s)(湾曲の内側
                                     ! 向き。ステップの頭の水深・流速から sedsec_prepare が求める作業配列で
                                     ! 保存しない。opt%sedsec のときだけ確保。§182)
    real, allocatable :: srt(:,:)    ! 水と違う流束で運ぶ浮遊砂(波浪場・二次流)の、セルから出る流束の縮め率(1 = 縮め
                                     ! ない)。advect_scalar が求めて使う作業配列で保存しない(波浪場の土砂への作用か
                                     ! 二次流の輸送があるときだけ確保。§265)
    integer :: nsrt = 0              ! その率が 1 未満だった自帯のセルとステップの延べ数(この実行の中。警告用。側方 Neumann の
                                     ! 辺の外から入る量を抑えた面の数も足す)
    type(t_disp) :: dsq              ! 水質の分散(s%cq_dl > 0 のときだけ w を確保。§243)
    type(t_disp) :: dss              ! 浮遊砂の分散(s%hs_dl > 0 のときだけ w を確保。§255)
    ! --- スカラーを運ぶ流量の組み替え(f_scalar_flux = 1 で、流れが運ぶ物質があるときだけ確保。scalar_flux がステップごとに
    !     作り直し、保存しない。§255)---
    real, allocatable :: mns(:,:,:)  ! 組み替えた流量(mn1 と同じ並び・単位)。作る途中は、1 ステップに動く水の量(m)。
                                     !   行と列を 1 つずつ多く持つ(側方 Neumann の辺の外のリンクの値を置く所)
    real, allocatable :: sfw(:,:,:)  ! 作業配列(1:4, mn1 と同じ範囲)。2 × 2 のセルごとの、移す量
    integer, allocatable :: sfk(:,:) ! 作業配列。2 × 2 のセルごとの、組み替えてよい組の印(sf_* のビット和)
    real, allocatable :: gzx(:,:), gzy(:,:)  ! セルの地盤の勾配 ∂z/∂x, ∂z/∂y(minmod で制限した
                                     ! 差分。重力補正の cos²θ = 1/(1 + |∇z|²) の接線成分に使う。
                                     ! f_gravity_correction > 0 のときだけ確保。§91)
    real, allocatable :: ghx(:,:), ghy(:,:)  ! セルの流動深(h、土石流が有効なら + hs)の勾配
                                     ! (minmod)。水面の勾配の項の g′ の接線成分に使う。
                                     ! f_gravity_correction = 3 のときだけ確保。§100)
    ! --- 時間中心(f_time_center = 1 のときだけ確保。§166)---
    real, allocatable :: hx(:,:)     ! 半ステップ先のセルの水深(time_center がステップの頭に作る作業配列。
                                     ! 連続式のエッジ水深に使う。保存しない)
    real, allocatable :: hp(:,:)     ! 1 つ前のステップの頭のセルの水深(履歴。保存する。段波の先頭の人工粘性
                                     ! (f_bore_visc = 1)も使うので、どちらかが有効なら確保する)
    real, allocatable :: taep(:,:,:) ! 1 つ前のステップの移流項(外挿する前の値。uv と同じ格納規約。履歴。保存する)。
                                     ! 移流項を計算しなかった辺は 0(計算した値が 0 の辺との区別は time_center)
    logical :: tc_hist = .false.     ! hp・taep が 1 つ前のステップの値を持っているか(最初のステップと、履歴のない
                                     ! 保存状態から始めた直後は偽 = そのステップは外挿しない)
    integer :: tc_ncn = 0            ! ステップの頭の領域最大クーラン数が tc_cn_warn を超えたステップの数(この実行の
                                     ! 中の数。保存しない。警告用。§166.8)
    real :: tc_cnmax = 0.0           ! そのステップの頭の領域最大クーラン数の最大(同上)
    ! --- 段波の先頭だけに働く人工粘性(f_bore_visc = 1 のときだけ確保。§283)---
    real, allocatable :: qbv(:,:)    ! セルの人工粘性の圧力 Q = h ν (−∇·u)(単位質量あたり。m3/s2)。bore_visc がステップの
                                     ! 頭に作る作業配列。保存しない
    logical :: hp_ok = .false.       ! hp が 1 つ前のステップの値を持っているか(最初のステップと、水深の履歴のない保存状態
                                     ! から始めた直後は偽 = そのステップは粘性を置かない)
    logical :: initialized = .false.
  end type
  type(t_enc_status), allocatable :: sx_mod   ! エッジ状態(同上: init が確保、dispose が解放)

  ! 時間中心(f_time_center = 1)のクーラン数の警告の閾値(§166.8)。線形解析の安定の上限(常流 0.6、フルード数 8
  ! 以上の射流 0.50〜0.52。§166.3)から決めた、利用者向けの目安(ユーザーガイドの ENC 格子の解説 §6)と同じ値
  real, parameter :: tc_cn_warn = 0.5

  ! ---- submodule の私有状態(型と実体を親に置く。構築・使用は各 submodule。
  !      developer.md §13「状態は親、構築は submodule」の様式。allocatable
  !      スカラーにしてあるのは文脈の付け替え(ctx_swap)を move_alloc 1 回で
  !      行うため。m_swflow_enc_init が確保し dispose が解放する)----
  type t_enc_adv
    ! --- スキーム1(セル中心勾配 v1)の内部場 ---
    ! セル中心での移流項(第1添字は 1:2 = x, y 成分。風上重み付き勾配)
    real, allocatable :: taxy(:,:,:)
    real, allocatable :: ulm(:,:)    ! セル中心でのu*lm (移流項計算用)
    real, allocatable :: vlm(:,:)    ! セル中心でのv*lm (移流項計算用)
    ! --- スキーム2,3(運動量保存形。developer.md §68.6)の内部場 ---
    ! エッジ上の移流項(1:4, 0:nx, jsh-1:jeh。uv/mn と同じ格納規約)。
    ! prepare が時刻 n の uv/m/n/h から全エッジぶんを前計算し、momentum の
    ! adv_edge は読むだけ(uv は単一バッファで momentum 中に更新されるため、
    ! 他エッジの uv を momentum 内で読んではならない。§7・§8)
    real, allocatable :: tae(:,:,:)
    real :: w8lt(1:4) = 0.0          ! k 方向エッジの運動量検査体積の横断幅
    real :: cwd = 0.0                ! 斜めエッジの側方面を横切る軸リンク 1 本が面の流束に占める割合
                                     ! (方向平均。正方セルで p_diagratio/2 = 0.293。§68.43 の開口率)
    ! 正方形でないセル(dx ≠ dy)の、斜めエッジの側方面の係数(§246)。rect が偽(正方形のセル)なら使わない
    logical :: rect = .false.
    real :: qsd = 1.0, qsa = 0.0     ! 面を横切る流量 = qsd × 対角のリンク + qsa × 短い辺の向きの軸リンク
    integer :: ksa(1:8) = 0          ! 対角のリンク(8 近傍番号)と組む、短い辺の向きの軸リンクの 8 近傍番号
    real :: wpi = 0.5, wpj = 0.5     ! 平行リンク 2 本の重み(1 列ずらした方、1 行ずらした方。和は 1)
    real :: wop = 0.0                ! 開いたリンクに使う幅 (m)。到着した水の速さの換算に使う(conv_width。§257.2)
    real :: rth(1:8,1:8) = 1.0       ! rth(l, kk) = 連結 kk と l の流量の比を、正方形のセルの比に直す係数(stream_share の θ_l。§257.2)
    ! f_advection_diagonal = 1(§252)の係数。prj(l) = 軸リンク l(8 近傍番号)の、斜めのエッジの線への射影
    ! |d_l·d_e|/|d_e|²(x の向きは dx²/dr²、y の向きは dy²/dr²。正方形のセルでは 1/2)
    real :: prj(1:8) = 0.5
    ! 流れごとの重み(f_advection_donor = 4。§113)の幾何の表(1:8, 1:8)。gst(l, kk) × (l 近傍から面のセルへ入る
    ! 実流量)が、その流入が、kk 近傍(線の上流側の隣)から見て前向きの流向面を通る流量に占める分。有効時だけ確保
    real, allocatable :: gst(:,:)
    ! 連結の実流量の表(f_advection_donor = 4・f_advection_bend = 2・f_advection_lateral = 2 のどれかの有効時だけ確保。
    ! §113.7): ql(l, i, j) = セル (i, j) から、その l 近傍(l = 1..8)へ向かう連結の実流量(m3/s。流出が正。
    ! adv_prepare_mc の qlk と同じ値)。毎ステップ、adv_prepare_mc の頭で、濡れたセルの周りだけ作り、移流項と屈曲の
    ! 規則が、面ごとに計算し直す代わりに読む
    real, allocatable :: ql(:,:,:)
    ! 流れごとの重みの控え(f_advection_donor = 4 で、f_advection_bend が 1 以上のときだけ確保。§113.7):
    ! wst(1, k, ie, je)・wst(2, k, ie, je) = エッジ (k, ie, je) の流向面 c・n の流入面の重み(adv_prepare_mc が、その
    ! ステップに計算した値。計算しなかった面は −1)。adv_bend_mc が、同じ重みを計算し直す代わりに読む
    real, allocatable :: wst(:,:,:,:)
    ! 境界として与えたセルの印(f_advection_bend = 2 か f_advection_lateral = 2 で、水位規定セル群か湧き出しがあるとき
    ! だけ確保。§113.9): 規定水位に強制するセル(水位規定セル)と、流量を湧き出し・吸い込みで与えるセルが真。
    ! adv_bend_mc が、そのセルから出る水に、エネルギー形の項を数えないために、adv_prepare_mc が、そのセルの平均の流量を、
    ! 流量の似かよりの相手にしないために読む(セルの確保範囲。初期化で作り、変えない)
    logical, allocatable :: gvn(:,:)
  end type
  type(t_enc_adv), allocatable :: tx_mod    ! 移流項の私有状態(実装は submodule m_swflow_enc_adv)

  type t_enc_diff
    ! セル中心での拡散項(第1添字は1:2でx,y成分)
    real, allocatable :: td(:,:,:)
    ! セル中心での渦動粘性係数 (m2/s)
    real, allocatable :: nu(:,:)
    ! 方向別係数 l8(k)/(w8dr(k)·dx·dy)(diff_init が設定)
    real :: wd8(1:8) = 0.0
    ! 陽解法の安定上界 1/(dt·Σwd8)(diff_init が設定)
    real :: nu_max = 0.0
    ! ゼロ方程式モデルの係数 α·√g(diff_init が設定)
    real :: cnu = 0.0
    ! 安定上界クランプの警告を表示済みか(初回のみ表示)
    logical :: clamp_warned = .false.
  end type
  type(t_enc_diff), allocatable :: td_mod   ! 拡散項の私有状態(実装は submodule m_swflow_enc_diff)

  type t_enc_nh
    real, allocatable :: uv0(:,:,:)       ! ステップ頭のエッジ流速 u^n (1:4, 0:nx, jsh-1:jeh)
    real, allocatable :: phi(:,:)         ! NH ポテンシャル φ (1:nx, jsh:jeh)
    real, allocatable :: phi1(:,:)        ! Jacobi の書き込み先 / CG の方向ベクトル p
    real, allocatable :: rhs(:,:)         ! Jacobi: β D a*、CG: D a*(Version 2 の nh_solver = 2 では Picard ごとに更新)
    real, allocatable :: rhs0(:,:)        ! Version 2: Σ_k c_k a*_k(勾配項つきの右辺の a* 部分)
    real, allocatable :: work2(:,:)       ! Version 2 の nh_solver = 2: Picard の前回の φ
    real, allocatable :: beta(:,:)        ! h²/4(NH セル以外 0)
    real, allocatable :: diag(:,:)        ! Jacobi: 1 + β Σ w、CG: 1/β + Σ w、BiCGStab: 1 + Σ c_k (1/d_k − σ_k)
    real, allocatable :: rr(:,:)          ! CG・BiCGStab の残差
    real, allocatable :: ap(:,:)          ! CG の M p、BiCGStab の A D⁻¹p
    real, allocatable :: w8(:,:,:)        ! CG・BiCGStab の行列の非対角: 隣のセルの φ に掛ける重み (1:8, ish:ieh, js:je)。
                                          !   補正する辺でなければ 0(set_matrix が作る)
    real, allocatable :: dinv(:,:)        ! nh_solver = 3: 対角の前処理 1/diag (ish:ieh, js:je)。NH セル以外 0
    real, allocatable :: zz(:,:)          ! BiCGStab: 前処理をかけた方向 D⁻¹p・D⁻¹s
    real, allocatable :: tt(:,:)          ! BiCGStab: A D⁻¹s
    real, allocatable :: rh(:,:)          ! BiCGStab: 始めの残差 r̂
    integer, allocatable :: ia(:), ib(:)  ! 行ごとの、NH セルがある列の範囲 ia..ib (js:je)。なければ ia > ib
    real, allocatable :: dast(:,:)        ! D a*(NH 候補セル。検出と右辺に使う。f_nh_advection = 1 では移流項を足した値)
    real, allocatable :: dun(:,:)         ! f_nh_advection: ステップ頭の流速の発散 D u^n (ish:ieh, jsh:jeh。NH 候補セル以外 0)
    real, allocatable :: adv(:,:)         ! f_nh_advection + f_nh_slope: 移流項 u·∇(D u) − (D u)²(Version 2 の右辺に足す分)
    real, allocatable :: nprv(:,:)        ! f_nh_advection: 前のステップの移流項 N^{n−1}(ish:ieh, jsh:jeh。無効なセルは nprv_none)
    real, allocatable :: work(:,:)        ! 活性集合の膨張用(0/1。halo 交換のため実数)
    real, allocatable :: brk(:,:)         ! 砕波セル(0/1。halo 交換のため実数)
    integer, allocatable :: cmask(:,:)    ! NH セル (1:nx, jsh:jeh)
    integer, allocatable :: fmask(:,:)    ! 強制境界のセル (1:nx, jsh:jeh)。1: 水位規定セル、
                                          !   または枠外に開いた面(区間流入・自由流出・放射)を
                                          !   持つセル。規定流束・規定水位と射影が干渉して
                                          !   発散するため常に静水圧(init で静的に構築)
    logical, allocatable :: emask(:,:,:)  ! NH エッジ (1:4, 0:nx, jsh-1:jeh)
    real, allocatable :: zprev(:,:)       ! f_nh_bottom: 前の射影で見た z (1:nx, jsh:jeh)
    real, allocatable :: wb(:,:)          ! f_nh_bottom: 前の射影で得た底面速度 ż_b (m/s)
    real, allocatable :: zdd(:,:)         ! f_nh_bottom: 底面加速度 z̈_b(担当帯。NH セル以外 0)
    real, allocatable :: zsrc(:,:)        ! f_nh_bottom: 源項 −(h/4)(z̈_b + z̈_s)(担当帯)
    real, allocatable :: rhsb(:,:)        ! f_nh_bottom: 平滑化の解の間、主系の右辺の退避
    logical :: bot_first = .true.         ! f_nh_bottom: 1 つ前の射影の値がない(次の射影は z̈ = 0)
    ! ネスティングの帯の φ Dirichlet(nesting_plan §16。子格子で nh_import が設定)
    logical :: have_dir = .false.         ! 既知セルがあるか(偽なら以下は未確保・分岐なし)
    integer :: bcm = 0                    ! 強制境界の静水圧の余白(セル数。nh_init が確定。自動の幅は、再開では
                                          !   nh_restore が読んだ値のまま。nest_nh = 0 の帯も同じ余白)
    logical :: phi_out = .false.          ! φ を子格子へ渡したか(nh_export が設定。真なら φ も保存する)
    integer, allocatable :: dmask(:,:)    ! 既知セル(帯)(1:nx, jsh:jeh)。候補から外し φ を固定
    real, allocatable :: dval(:,:)        ! 既知セルの φ(親の φ をサブステップ終了時刻で補間)
    real :: wd(1:8) = 0.0                 ! 発散の重み l8(k)/(dx·dy)
    real :: wl(1:8) = 0.0                 ! ラプラシアンの重み l8(k)/(dx·dy·w8dr(k))
    ! 統計(dispose で表示)
    integer :: nstep = 0
    integer(8) :: itsum = 0
    integer :: itmax_seen = 0
    integer(8) :: actsum = 0              ! 活性セル数の累計(ランク局所)
    integer(8) :: brksum = 0              ! 砕波セル数の累計(ランク局所)
    integer :: nfail = 0                  ! 不収束のステップ数
    integer(8) :: limsum = 0              ! f_nh_advection: 上限 nh_adv_gmax が働いたセル数の累計(ランク局所)
  end type
  type(t_enc_nh), allocatable :: nh_mod     ! NH の私有状態(実装は submodule m_swflow_enc_nh)

  !--------------------------------------------------------------------
  ! モジュール内で共有される重み係数の定義
  !--------------------------------------------------------------------
  ! 中心セルから見たk近傍セルのインデックス
  integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
  integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]

  ! 中心セルから見たk近傍の境界フラックスのインデックス
  integer, parameter :: die(1:8) = [ -1,  0,  0, -1,  0, -1,  0,  0]
  integer, parameter :: dje(1:8) = [ -1, -1, -1,  0,  0,  0,  0,  0]

  ! 界面エッジ行の成分補完マスク(dje(1:4) = [-1,-1,-1,0] に対応)
  !   行 js-1: 南隣セル(j=js-1, dje=0)が書く成分 → k=4 を南から取る
  !   行 je  : 北隣セル(j=je+1, dje=-1)が書く成分 → k=1,2,3 を北から取る
  !   dje を変更する場合はここも必ず更新すること
  logical, parameter :: esync_s(1:4) = [.false., .false., .false., .true. ]
  logical, parameter :: esync_n(1:4) = [.true.,  .true.,  .true.,  .false.]

  !--------------------------------------------------------------------
  ! 変数群 geo: 8 近傍の幾何重み(init が格子幅と p_diagratio から前計算。時間ループでは読み取り専用)
  !--------------------------------------------------------------------
  type t_enc_geom
    integer :: din2(1:8)           ! din(:)**2
    integer :: djn2(1:8)           ! djn(:)**2
    real :: w8x(1:8)               ! 勾配モデルの重み係数
    real :: w8y(1:8)               ! 勾配モデルの重み係数
    real :: w8dr(1:8)              ! 近傍セル中心までの距離
    real :: w8dr2(1:8)             ! 近傍セル中心までの距離の二乗
    real :: l8x(1:8)               ! k軸方向のフラックス通過幅の重み
    real :: l8y(1:8)               ! k軸方向のフラックス通過幅の重み
    real :: l8(1:8)                ! k軸方向のフラックス通過幅の重み
    logical :: skip8(1:8)          ! 通過幅ゼロのエッジ(p_diagratio=0 の対角)
    real :: lpx, lpy, ldx, ldy     ! 通過幅シェア(法線 lp・斜め ld。開口補正が使う)
    real :: r8x(1:8)               ! din(:)/dx
    real :: r8y(1:8)               ! djn(:)/dy
    real :: n8x(1:8)               ! k軸の単位ベクトルのx方向成分
    real :: n8y(1:8)               ! k軸の単位ベクトルのy方向成分
    real :: w8mx(1:8)              ! k軸のフラックスからセル中心でのx方向平均量への寄与率
    real :: w8my(1:8)              ! k軸のフラックスからセル中心でのy方向平均量への寄与率
    real :: mn2dh(1:8)             ! k軸の単位幅流量から中心セルの水深減少量への変換係数
    real :: bcl(1:8)               ! 両側の開口が塞がれたリンクの通過幅の倍率 − 1(= 自然幅/l8 − 1。§243)
  end type
  type(t_enc_geom), allocatable :: geo


  !--------------------------------------------------------------------
  ! 文脈の付け替え(複数インスタンス。developer.md §71・nesting_plan §3.2 B 群)
  !   本モジュールのモジュール変数(parameter を除く全て。上の宣言と
  !   1 対 1)をインスタンスごとに保持する枠。m_swflow_enc_ctx_swap が
  !   現在のモジュール変数と枠の中身を入れ替える(allocatable は
  !   move_alloc、スカラ・固定長配列は代入)。未使用の枠の成分は上の
  !   既定値と同じ(= 起動直後の状態)。
  !   モジュール変数を増減したら、この型と ctx_swap の両方を同時に更新
  !   すること(test/Scripts/Check_modstate.py --check が漏れを検出する)。
  !   単一インスタンスでは alloc も swap も呼ばれない(ゼロ追加)
  !--------------------------------------------------------------------

  !--------------------------------------------------------------------
  ! 文脈の付け替え(複数インスタンス。developer.md §71・nesting_plan §3.2 B 群)
  !   本モジュールのモジュール変数(= 上の変数群 7 つと私有状態 4 つ。
  !   parameter を除く全て)をインスタンスごとに保持する枠。
  !   m_swflow_enc_ctx_swap が現在のモジュール変数と枠の中身を move_alloc で
  !   入れ替える(全て allocatable スカラーなので O(1))。未使用の枠は
  !   未確保 = 起動直後の状態(init / ensure_groups が確保する)。
  !   モジュール変数を増やすときは変数群の成分として増やす(swap は不変)。
  !   新しい群を作るときは、この型と ctx_swap・ensure_groups・dispose を
  !   同時に更新する(test/Scripts/Check_modstate.py --check が漏れを検出)。
  !   単一インスタンスでは alloc も swap も呼ばれない(ゼロ追加)
  !--------------------------------------------------------------------
  type t_enc_ctx
    type(t_enc_opt), allocatable :: opt
    type(t_enc_nhopt), allocatable :: nhp
    type(t_enc_debris), allocatable :: dbr
    type(t_enc_channel), allocatable :: chn
    type(t_enc_sect), allocatable :: sct
    type(t_enc_geom), allocatable :: geo
    type(t_enc_bcstate), allocatable :: bcs
    type(t_enc_status), allocatable :: sx_mod
    type(t_enc_adv), allocatable :: tx_mod
    type(t_enc_diff), allocatable :: td_mod
    type(t_enc_nh), allocatable :: nh_mod
  end type
  type(t_enc_ctx), allocatable :: enc_ctx(:)

  !--------------------------------------------------------------------
  ! submodule 実装の手続きインターフェース
  !--------------------------------------------------------------------
  interface
    module subroutine adv_init(p, g, b)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
    end subroutine
    module subroutine adv_prepare(p, g, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(in) :: sx
    end subroutine
    module function adv_edge(s, sx, i, j, k, in, jn, ie, je) result(ta)
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(in) :: sx
      integer, intent(in) :: i, j, k, in, jn, ie, je
      real :: ta
    end function
    module subroutine adv_neumann(p, g, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(in) :: sx
    end subroutine
    ! エッジの時刻 n の流量を、側方 Neumann の辺の外では移流項と同じ規則(mirror_edge)で読む(§240)
    pure module function mirror_mn(sx, ci, cj, kk) result(q)
      type(t_enc_status), intent(in) :: sx
      integer, intent(in) :: ci, cj, kk
      real :: q
    end function
    module subroutine adv_dispose()
    end subroutine
  end interface

  ! 拡散項の計算層(submodule m_swflow_enc_diff。developer.md §20)
  interface
    module subroutine diff_init(p, g)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
    end subroutine
    module subroutine diff_prepare(p, g, s)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    module subroutine diff_wave_visc(p, g, s)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    module subroutine diff_neumann(p, g, s)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    module subroutine bore_visc(p, g, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    pure module function bore_edge(p, s, sx, i, j, k, in, jn) result(ab)
      type(t_sysparam), intent(in) :: p
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(in) :: sx
      integer, intent(in) :: i, j, k, in, jn
      real :: ab
    end function
    module function diff_edge(i, j, k, in, jn) result(td_e)
      integer, intent(in) :: i, j, k, in, jn
      real :: td_e
    end function
    module subroutine diff_dispose()
    end subroutine
  end interface

  ! 非静水圧補正 submodule(m_swflow_enc_nh)の分離インターフェース
  interface
    module subroutine nh_init(p, g, b, s)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
      type(t_state), intent(in) :: s
    end subroutine
    module subroutine nh_prepare(sx)
      type(t_enc_status), intent(in) :: sx
    end subroutine
    module subroutine nh_project(p, g, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine nh_dispose()
    end subroutine
    module subroutine nh_save(un)
      integer, intent(in) :: un
    end subroutine
    module subroutine nh_restore(un)
      integer, intent(in) :: un
    end subroutine
    module subroutine nh_export(i1, i2, j1, j2, buf)
      integer, intent(in) :: i1, i2, j1, j2
      real, intent(inout) :: buf(i1:, j1:)
    end subroutine
    module subroutine nh_import(nx, ny, ilo, ihi, jlo, jhi, nb, inband, phival, dirichlet)
      integer, intent(in) :: nx, ny, ilo, ihi, jlo, jhi, nb
      logical, intent(in) :: inband(ilo:, jlo:)
      real, intent(in) :: phival(ilo:, jlo:)
      logical, intent(in) :: dirichlet
    end subroutine
  end interface

  ! 境界条件の適用層(submodule m_swflow_enc_bc)
  interface
    module subroutine bc_init(p, g, b)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
    end subroutine
    module subroutine boundary_h(p, g, b, s, sx, vxfer)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
      type(t_state), intent(inout) :: s
      type(t_enc_status), intent(inout) :: sx
      ! 構造物ごとにこのステップで実際に送った体積 (m3。符号付き >0 = cin→cout。
      ! 全ランク同値。流量の台帳の積算用。§156)。init の呼び出しは渡さない
      real(real64), intent(out), optional :: vxfer(:)
    end subroutine
    module subroutine dam_apply(p, g, b, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(inout) :: b    ! ダム診断量を更新(§22)
      type(t_state), intent(inout) :: s
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine boundary_uvmn(p, g, b, s, sx, initial)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(inout) :: sx
      logical, intent(in), optional :: initial    ! 初期化の呼び出しか(省略時は偽。§240)
    end subroutine
    pure module function bc_open_face(in, jn) result(op)
      integer, intent(in) :: in, jn
      logical :: op
    end function
    pure module function bc_inflow_nooutflow(i, j, in, jn) result(r)
      integer, intent(in) :: i, j, in, jn
      logical :: r
    end function
    pure module subroutine bc_neumann_cell(id, jd, ok, im, jm)
      integer, intent(in) :: id, jd
      logical, intent(out) :: ok
      integer, intent(out) :: im, jm
    end subroutine
    ! 側方 Neumann の辺の面が別のセルの鏡像へ向かうか(仮想壁面が辺を横切る所の判定。§220)
    pure module subroutine bc_neumann_link(g, i, j, in, jn, ok, im, jm)
      type(t_geoinfo), intent(in) :: g
      integer, intent(in) :: i, j, in, jn
      logical, intent(out) :: ok
      integer, intent(out) :: im, jm
    end subroutine
    module subroutine bc_neumann_fwd(jlo, jhi)
      integer, intent(in) :: jlo, jhi
    end subroutine
    module subroutine bc_ext_init(g, b)
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
    end subroutine
    module function bc_inflow_face(in, jn) result(r)
      integer, intent(in) :: in, jn
      logical :: r
    end function
    module function bc_inflow_cell(i, j) result(r)
      integer, intent(in) :: i, j
      logical :: r
    end function
    module function bc_inflow_inward(i, j, in, jn) result(r)
      integer, intent(in) :: i, j, in, jn
      logical :: r
    end function
    module function bc_inflow_supply_speed(p, g, s, sx, i, j) result(v)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(in) :: sx
      integer, intent(in) :: i, j
      real :: v
    end function
    module subroutine bc_dispose()
    end subroutine
  end interface

  ! 河道水理モデルの構築・壁面適用層(submodule m_swflow_enc_channel)。
  ! 状態(frw/wfrac/cwx/cwy と有効フラグ)は親カーネルのホットパスが
  ! 読むため親に置き、submodule は構築と壁面上書きを担う(§18)
  interface
    module subroutine build_channel_frw(g)
      type(t_geoinfo), intent(in) :: g
    end subroutine
    module subroutine build_wfrac(g)
      type(t_geoinfo), intent(in) :: g
    end subroutine
    ! 辺 (i1,j1)-(i2,j2) の幅キャップ q = min(W/面長, 1)。build_channel_frw が frw に重ねるのと同じ値
    ! (河道—河道・河道—海の辺。ほかの辺と河道幅が無効なときは 1)。淡塩2層の重力流が使う(§148.9)
    module function chn_width_cap(g, i1, j1, i2, j2) result(q)
      type(t_geoinfo), intent(in) :: g
      integer, intent(in) :: i1, j1, i2, j2
      real :: q
    end function
    ! セル方向別通水率をスケール sig 付きで計算する(§26。sig=1 が静的
    ! cwx/cwy と厳密同値になるよう build_channel_frw と実装を共有)
    module subroutine build_cwd(g, s)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    module subroutine cw_cell(g, i, j, sig, cx, cy)
      type(t_geoinfo), intent(in) :: g
      integer, intent(in) :: i, j
      real, intent(in) :: sig
      real, intent(out) :: cx, cy
    end subroutine
    ! 仮想壁面の辺が受け持つ壁の長さの重みと、閉じる斜めの辺の構築(f_wall_length = 1。§203)
    module subroutine wall_length_init(g)
      type(t_geoinfo), intent(in) :: g
    end subroutine
    module subroutine seawall_wall(p, g, s, i, j, k, in, jn, uve1, mne1)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: i, j, k, in, jn
      real, intent(inout) :: uve1, mne1
    end subroutine

    module subroutine bank_wall(p, g, s, i, j, k, in, jn, uve1, mne1)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: i, j, k, in, jn
      real, intent(inout) :: uve1, mne1
    end subroutine
    module subroutine bank_init(g)
      type(t_geoinfo), intent(in) :: g
    end subroutine
    module subroutine m_swflow_enc_set_plot_walls(g, pid, pod, pcl, hlev, dev, gt)
      type(t_geoinfo), intent(in) :: g
      integer, intent(in) :: pid(dcp%ish:, dcp%jsh:), pod(dcp%ish:, dcp%jsh:), pcl(dcp%ish:, dcp%jsh:)
      real, intent(in) :: hlev
      type(t_pddev), intent(in) :: dev(1:)
      type(t_gtab), intent(in) :: gt
    end subroutine
    ! 2 セルの間に水田の区画の畦畔が立っているか(落水口のエッジを含む)と、その天端
    pure module subroutine pwall_crest(g, i, j, in, jn, wall, zc)
      type(t_geoinfo), intent(in) :: g
      integer, intent(in) :: i, j, in, jn
      logical, intent(out) :: wall
      real, intent(out) :: zc
    end subroutine
    module function pwall_kind(g, i, j, k, in, jn, zc) result(kind)
      type(t_geoinfo), intent(in) :: g
      integer, intent(in) :: i, j, k, in, jn
      real, intent(out) :: zc
      integer :: kind
    end function
    module subroutine pwall_apply(p, g, s, i, j, k, in, jn, ie, je, kind, zc, uve1, mne1)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: i, j, k, in, jn, ie, je, kind
      real, intent(in) :: zc
      real, intent(inout) :: uve1, mne1
    end subroutine
    module function chan_dir(g, i, j, ux, uy) result(ok)
      type(t_geoinfo), intent(in) :: g
      integer, intent(in) :: i, j
      real, intent(out) :: ux, uy
      logical :: ok
    end function
    pure module function bank_edge(g, s, i, j, in, jn) result(res)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: i, j, in, jn
      logical :: res
    end function
    ! エッジに立つ仮想壁面の天端(漂流物が越えられるかの判定。§267)
    module function vwall_top(g, s, i, j, k, in, jn) result(zt)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: i, j, k, in, jn
      real :: zt
    end function
    pure module function breach_crest(ic, jc, il, jl, zc) result(z)
      integer, intent(in) :: ic, jc, il, jl
      real, intent(in) :: zc
      real :: z
    end function
    ! 河道と堤内地の間のエッジのうち、全壊した破堤口として開いている割合(m_geomorph が土砂を通す分。§226)
    pure module function breach_share(g, s, i, j, in, jn, bnd) result(w)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: i, j, in, jn
      logical, intent(in), optional :: bnd
      real :: w
    end function
    ! 静的な開口補正を、全壊した破堤口の割合だけ戻す(build_fwd の最後の段)・その割合(sblk も使う。§226)
    module subroutine release_breach_fwd(g, s, jlo, jhi)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: jlo, jhi
    end subroutine
    pure module function opening_share(g, s, ic, jc, il, jl, bnd) result(w)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: ic, jc, il, jl
      logical, intent(in), optional :: bnd
      real :: w
    end function
    pure module function swall_edge(g, i, j, in, jn) result(res)
      type(t_geoinfo), intent(in) :: g
      integer, intent(in) :: i, j, in, jn
      logical :: res
    end function
    ! 2 セルの間に河道の堤防・海岸堤防の仮想壁面が立っているか(submodule m_swflow_enc_adv。
    ! 移流項の近傍の判定と、下の mixing_wall が使う。§134・§187)
    pure module function vwall_between(g, s, ai, aj, bi, bj) result(res)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: ai, aj, bi, bj
      logical :: res
    end function
    ! エッジが、水平の混合を通さない仮想壁面か(vwall_between の壁と、水田の畦畔・落水口。スカラーの混合 §187 と
    ! 運動量の拡散項 §224 が使う)
    module function mixing_wall(g, s, i, j, k, in, jn) result(res)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      integer, intent(in) :: i, j, k, in, jn
      logical :: res
    end function
    module subroutine breach_init(p, g, ch)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_list_channel), intent(in) :: ch
    end subroutine
    module subroutine breach_update(t)
      real, intent(in) :: t
    end subroutine
    module subroutine breach_dispose()
    end subroutine
  end interface

  ! スカラー輸送(submodule m_swflow_enc_scalar): 柱状量の保存輸送のカーネル advect_scalar、水位規定セルの
  ! 置き直し stage_scalar_reset、粒径階ごとの土砂柱 s%hsk の輸送、浮遊砂の二次流の輸送の速度の準備
  ! sedsec_prepare(§182)、分散の係数の準備 disp_prepare(§243)、スカラーを運ぶ流量の組み替え scalar_flux
  ! (§255)、漂流物の輸送 drift_prepare・drift_advect(§267)。m_swflow_enc_calc と complete が呼ぶ
  interface
    module subroutine stage_scalar_reset(g, b, gv, c, hh, h_is_vh, jlo, jhi, use_cq, xrow)
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
      real, intent(in) :: gv(dcp%ish:, dcp%jsh:)
      real, intent(inout) :: c(dcp%ish:, dcp%jsh:)
      real, intent(in) :: hh(dcp%ish:, dcp%jsh:)
      logical, intent(in) :: h_is_vh, use_cq
      integer, intent(in) :: jlo, jhi
      real(real64), intent(inout), optional :: xrow(dcp%js:, 1:)
    end subroutine
    module subroutine advect_scalar(p, g, s, sx, c, c1, cbin, share, eul, xrow, dcoef, csea, secd, disp, draft, box)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(inout) :: sx
      real, intent(in) :: c(dcp%ish:, dcp%jsh:)
      real, intent(inout) :: c1(dcp%ish:, dcp%jsh:)
      real, intent(in), optional :: cbin(dcp%ish:, dcp%jsh:)
      real, intent(in), optional :: share
      logical, intent(in), optional :: eul
      real(real64), intent(inout), optional :: xrow(dcp%js:, 1:)
      real, intent(in), optional :: dcoef
      real, intent(in), optional :: csea
      logical, intent(in), optional :: secd
      type(t_disp), intent(in), optional :: disp
      real, intent(in), optional :: draft
      integer, intent(in), optional :: box(1:4)
    end subroutine
    ! 漂流物の見込みの数 s%dfn の輸送: ステップの頭の準備と、群ごとの輸送(§267)
    module subroutine drift_prepare(p, g, b, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
      type(t_state), intent(inout) :: s
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine drift_advect(p, g, b, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
      type(t_state), intent(inout) :: s
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine scalar_flux(p, g, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine disp_prepare(p, g, s, ds, box)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_disp), intent(inout) :: ds
      integer, intent(in), optional :: box(1:4)
    end subroutine
    module subroutine sedsec_prepare(p, g, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine halo_solid_classes(s)
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine advect_solid_classes(p, g, s, b, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_boundary), intent(in) :: b
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine commit_solid_classes(g, s, sx)
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_enc_status), intent(in) :: sx
    end subroutine
    module subroutine stage_solid_classes(g, b, s, ck, hh, h_is_vh, jlo, jhi)
      type(t_geoinfo), intent(in) :: g
      type(t_boundary), intent(in) :: b
      type(t_state), intent(inout) :: s
      real, intent(inout) :: ck(dcp%ish:, dcp%jsh:, 1:)
      real, intent(in) :: hh(dcp%ish:, dcp%jsh:)
      logical, intent(in) :: h_is_vh
      integer, intent(in) :: jlo, jhi
    end subroutine
  end interface

  ! 保存と復元(submodule m_swflow_enc_restart): 私有ファイル swflow_enc.dat の読み書きと、復元した辺の量から
  ! セルの量を作り直す restore_uvmn。init_enc_status と m_swflow_enc_dispose が呼ぶ
  interface
    module subroutine restore_uvmn(p, g, s, sx)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine save_state(p, sx)
      type(t_sysparam), intent(in) :: p
      type(t_enc_status), intent(inout) :: sx
    end subroutine
    module subroutine restore_state(p, sx)
      type(t_sysparam), intent(in) :: p
      type(t_enc_status), intent(inout) :: sx
    end subroutine
  end interface

contains
 
!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! ENCの初期化
!----------------------------------------------------------------------
subroutine m_swflow_enc_init(p, g, b, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(inout) :: s
  type(t_list_enc) :: list
  type(t_list_channel) :: chlist

  ! 変数群と私有状態の実体を確保する(allocatable スカラー。文脈の付け替えの対象)
  call ensure_groups()
  if (.not. allocated(sx_mod)) allocate(sx_mod)
  if (.not. allocated(tx_mod)) allocate(tx_mod)
  if (.not. allocated(td_mod)) allocate(td_mod)
  if (.not. allocated(nh_mod)) allocate(nh_mod)

  ! ENCパラメータファイルを読み込む
  ! fn_enc 未指定なら既定値で続行(geoinfo/initial と異なり必須にしない)
  if (len_trim(p%fn_enc) > 0) call list_enc_read(p, list)

  opt%f_gravity_correction = list%f_gravity_correction
  select case (opt%f_gravity_correction)
    case (0)      ! なし
    case (1)      ! 有効重力 g_e = g/(1 + |∇z|²) だけ(§91。2026-11-05 までの既定)。摩擦と流砂のせん断は
                  ! 水平流速・鉛直の水深のまま(水平投影のモデルで校正したマニングの n 向け)
      call par_info("swflow_enc: f_gravity_correction = 1 (effective gravity only; friction and sediment " // &
                    "shear in horizontal coordinates. The default 2 also evaluates them along the slope)")
    case (2)      ! + 斜面に沿う速さと地盤に直角な水深の摩擦・流砂のせん断(既定。§93)
    case (3)      ! 2 + 水面の勾配の項に Yuan ら (2016) の g′(深い水で g に戻る。試作。§100)
      call par_info("swflow_enc: f_gravity_correction = 3 (2 + variable g' of the water-surface gradient " // &
                    "term, Yuan et al. 2016; experimental)")
    case default
      call par_stop("list_enc: f_gravity_correction must be 0(none), 1(effective gravity), " // &
                    "2(effective gravity + slope-parallel friction) or 3(2 + variable g')")
  end select
  opt%f_exflux_reduction = list%f_exflux_reduction
  opt%f_hcap_upwind = list%f_hcap_upwind
  select case (opt%f_hcap_upwind)
    case (0, 1)   ! なし / 上流側水深で頭打ち(既定)
    case (2)      ! 上流側水深そのもの(§68.7)
      call par_info("swflow_enc: f_hcap_upwind = 2 (edge depth = upwind cell depth)")
    case (3)      ! 1 を、深く沈んだ斜面を下る辺でだけゆるめる(§221)。下流側の水深を使う根拠は水面の勾配で
                  ! 決まる流れなので、圧力項のない運動波では受けない
      if (p%f_govequation /= 0 .and. p%f_govequation /= 1) then
        call par_stop("list_enc: f_hcap_upwind = 3 requires the pressure term (f_govequation = 0 or 1)")
      end if
      call par_info("swflow_enc: f_hcap_upwind = 3 (edge depth capped by the upwind depth, but on edges running down " // &
                    "a deeply submerged slope under a nearly level water surface it may rise to the mean depth, at " // &
                    "most twice the upwind depth; ENCflow original, for rivers with sloping banks a few cells wide)")
    case default
      call par_stop("list_enc: f_hcap_upwind must be 0(none), 1(cap by upwind depth), " // &
                    "2(upwind depth) or 3(1, relaxed on edges running down a submerged slope)")
  end select
  opt%f_adaptive_runge = list%f_adaptive_runge
  opt%fric_step = opt%f_adaptive_runge <= 0
  opt%f_friction_fastmath = list%f_friction_fastmath
  opt%f_advection_scheme = list%f_advection_scheme
  opt%f_opening_dynamic = list%f_opening_dynamic
  opt%f_dry_head_cap = list%f_dry_head_cap
  opt%f_advection_donor = list%f_advection_donor
  opt%f_advection_bend = list%f_advection_bend
  opt%f_advection_lateral = list%f_advection_lateral
  ! 2026-11 に足した値(§113)を「1 つ前の値 + 追加の規則のフラグ」に直す。以降の検証と、時間ループの中の判定は、
  ! 従来の値(f_advection_donor = 0・3、f_advection_bend・f_advection_lateral = 0・1、f_dry_head_cap = 0〜3)で読む。
  ! f_dry_head_cap = 5(§221)も同じで、4 の規則に下限の置き換えを重ねる
  opt%adv_stream = opt%f_advection_donor == 4
  if (opt%adv_stream) opt%f_advection_donor = 3
  opt%adv_energy = opt%f_advection_bend == 2
  if (opt%adv_energy) opt%f_advection_bend = 1
  opt%adv_latflux = opt%f_advection_lateral == 2
  if (opt%adv_latflux) opt%f_advection_lateral = 1
  opt%cap_cellmean = opt%f_dry_head_cap == 4 .or. opt%f_dry_head_cap == 5
  opt%cap_meanfloor = opt%f_dry_head_cap == 5
  if (opt%cap_cellmean) opt%f_dry_head_cap = 3
  opt%fwd_corner = opt%f_opening_dynamic == 4      ! 角の規則(§232)も同じ形
  if (opt%fwd_corner) opt%f_opening_dynamic = 3
  opt%f_inflow_edge = list%f_inflow_edge
  opt%f_scalar_scheme = list%f_scalar_scheme
  opt%f_scalar_flux = list%f_scalar_flux
  select case (opt%f_advection_scheme)
    case (1)      ! セル中心勾配(v1。既定)
    case (2)      ! 運動量保存形(Stelling & Duinmeijer)・1次風上
      call par_info("swflow_enc: f_advection_scheme = 2 (momentum-conservative, 1st-order upwind)")
    case (3)      ! 運動量保存形+MUSCL(van Leer)
      call par_info("swflow_enc: f_advection_scheme = 3 (momentum-conservative, MUSCL van Leer)")
    case default
      call par_stop("list_enc: f_advection_scheme must be 1(cell-gradient), " // &
                    "2(momentum-conservative upwind) or 3(momentum-conservative MUSCL)")
  end select
  ! 時間中心(§166)。1 つ前のステップの移流項をエッジの配列で持つので、エッジ上の移流項(スキーム 2・3)が要る。
  ! 移流項と波の項の組み合わせの時間精度を直すものなので、移流項のない基礎式(拡散波・運動波)では受けない
  opt%f_time_center = list%f_time_center
  select case (opt%f_time_center)
    case (0)      ! なし(既定)
    case (1)
      if (opt%f_advection_scheme < 2) then
        call par_stop("list_enc: f_time_center = 1 requires f_advection_scheme = 2 or 3")
      end if
      if (p%f_govequation /= 0) then
        call par_stop("list_enc: f_time_center = 1 requires the dynamic wave equation " // &
                      "(f_govequation = 0)")
      end if
      call par_info("swflow_enc: f_time_center = 1 (advective terms and edge depths of the " // &
                    "continuity equation at the half step)")
      ! クーラン数の警告(time_center)は、画面の Cn_max と同じ値で判定する。f_check_cfl = 2 の Cn_max は
      ! 波速を含まないので、警告が出にくくなることを知らせる(§166.8)
      if (p%f_check_cfl >= 2) then
        call par_info("swflow_enc: f_time_center = 1: with f_check_cfl = 2 Cn_max excludes the wave speed, " // &
                      "so the Courant number warning (above " // tc_ftoa(tc_cn_warn) // ") can miss steps beyond " // &
                      "the stability limit")
      end if
    case default
      call par_stop("list_enc: f_time_center must be 0(none) or 1(time-centered advective terms " // &
                    "and edge depths)")
  end select
  ! 乾いた床へ進む前縁のエッジの流速(§194)。運動量保存形の移流項の、前縁のエッジの検査体積の扱いを置き換えるもの
  ! なので、スキーム 2・3 と、移流項のある基礎式(f_govequation = 0)でだけ受ける。以前の版の再現用の頭打ち 2
  ! (濡れた受け手のエッジ水深もエッジ自身の流速の速度水頭で頭打ちする)と組むと、乾いた岸を持つ急な河道で下流の
  ! 流量が脈打つ(濡れる岸のセルも増える。test/cascade の c2。仕組みは調べていない。§194.9)ので受けない
  ! (opt%f_dry_head_cap は上で設定済み。4・5 は 3 になる)
  opt%f_front_velocity = list%f_front_velocity
  select case (opt%f_front_velocity)
    case (0)      ! ほかのエッジと同じ(既定)
    case (1)
      if (opt%f_advection_scheme < 2) then
        call par_stop("list_enc: f_front_velocity = 1 requires f_advection_scheme = 2 or 3")
      end if
      if (p%f_govequation /= 0) then
        call par_stop("list_enc: f_front_velocity = 1 requires the dynamic wave equation " // &
                      "(f_govequation = 0)")
      end if
      if (opt%f_dry_head_cap == 2) then
        call par_stop("list_enc: f_front_velocity = 1 cannot be used with f_dry_head_cap = 2 (the discharge " // &
                      "pulses in steep channels with dry banks); use f_dry_head_cap = 3 or 4, or f_front_velocity = 0")
      end if
      call par_info("swflow_enc: f_front_velocity = 1 (edges with one dry side start from the wet cell " // &
                    "velocity, without the advective term, while the water of the wet cell heads to the dry " // &
                    "side faster than the edge and the neighbour its flow points to is dry)")
    case default
      call par_stop("list_enc: f_front_velocity must be 0(same as other edges) or 1(wet cell velocity " // &
                    "at edges with one dry side)")
  end select
  ! 格子の段を越える・落ちる流れ(§201)。慣性項のある流れの駆動力と限界流の扱いなので、f_govequation = 0 でだけ
  ! 受ける(拡散波・キネマティック波は試していない)
  opt%f_overfall = list%f_overfall
  select case (opt%f_overfall)
    case (0)      ! なし(既定)
    case (1)
      if (p%f_govequation /= 0) then
        call par_stop("list_enc: f_overfall = 1 requires the dynamic wave equation (f_govequation = 0)")
      end if
      call par_info("swflow_enc: f_overfall = 1 (at step edges the driving force is at least the hydrostatic " // &
                    "force of the water above the higher bed; discharge onto one-cell crests is limited to " // &
                    "critical flow for the upstream total head)")
    case default
      call par_stop("list_enc: f_overfall must be 0(none) or 1(hydrostatic force at step edges and " // &
                    "critical flow at one-cell crests)")
  end select
  ! 斜めのエッジの側方面を、平行なエッジの検査体積とのやり取りで数える(§252)。運動量保存形の移流項の面の扱いなので、
  ! スキーム 2・3 と、移流項のある基礎式(f_govequation = 0)でだけ受ける
  opt%adv_diagonal = list%f_advection_diagonal == 1
  select case (list%f_advection_diagonal)
    case (0)      ! 面を横切る対角のリンクの流量 × 平行なリンク 2 本の流速の平均(既定)
    case (1)
      if (opt%f_advection_scheme < 2) then
        call par_stop("list_enc: f_advection_diagonal = 1 requires f_advection_scheme = 2 or 3")
      end if
      if (p%f_govequation /= 0) then
        call par_stop("list_enc: f_advection_diagonal = 1 requires the dynamic wave equation " // &
                      "(f_govequation = 0)")
      end if
      call par_info("swflow_enc: f_advection_diagonal = 1 (the water crossing the side faces of diagonal edges is " // &
                    "exchanged with the control volumes of the parallel edges, so that the water balance of every " // &
                    "control volume follows the continuity equation and any two of them exchange the same discharge; " // &
                    "ENCflow original)")
      ! 前縁の流速の置き換え(§194)は、0 の側方面の不足を補うための規則なので、組むと、斜めの向きの前縁で余分に働く(§251.6)
      if (opt%f_front_velocity > 0) then
        call par_info("swflow_enc: f_front_velocity = 1 was made to offset the deficit of the side faces that " // &
                      "f_advection_diagonal = 1 removes; with both, fronts spreading over a dry bed depend more on " // &
                      "the direction of the grid")
      end if
    case default
      call par_stop("list_enc: f_advection_diagonal must be 0(discharge of the crossing diagonal links with the " // &
                    "mean velocity of the two parallel links) or 1(exchange with the control volumes of the " // &
                    "parallel edges)")
  end select
  ! 仮想壁面を越える流量の、辺が受け持つ壁の長さ(§203)
  opt%f_wall_length = list%f_wall_length
  select case (opt%f_wall_length)
    case (0)      ! どの辺も通過幅の全部(2026-12-23 までの既定)
      call par_info("swflow_enc: f_wall_length = 0 (overflow of levees, seawalls and paddy ridges uses the full " // &
                    "passage width of every edge, 1.17 to 1.31 times the length of the wall; the default until " // &
                    "2026-12-23)")
    case (1)      ! 壁の長さに合わせる(既定)
    case default
      call par_stop("list_enc: f_wall_length must be 0(full passage width of every edge) or " // &
                    "1(edge shares that add up to the length of the wall)")
  end select
  opt%f_rivermouth_drop = list%f_rivermouth_drop
  opt%f_diffusion_term = list%f_diffusion_term
  ! 河口の強制段落ちは潮位(fn_tide)と両立しない(高潮位時の背水を
  ! 無視して常時射流で流出させてしまう)。判定材料は namelist 由来で
  ! 全ランク同一(par_stop は collective 安全)
  if (opt%f_rivermouth_drop > 0 .and. len_trim(p%fn_tide) > 0) then
    call par_stop("list_enc: f_rivermouth_drop cannot be used together with tide (fn_tide)")
  end if
  opt%p_diagratio = list%p_diagratio
  ! 1 では軸の辺の幅が 0 になり、開口の振り替え(軸の辺の幅で割る)が成り立たない。格子も市松の 2 組に分かれるので
  ! 使い道がない。list_enc は 1 を超える値も 1 に直して渡す
  if (opt%p_diagratio >= 1.0) then
    call par_stop("list_enc: p_diagratio must be less than 1 (at 1 the edges along the grid axes have no width)")
  end if
  opt%p_adv_upwind_index = list%p_adv_upwind_index
  opt%p_adv_donor_eps = list%p_adv_donor_eps
  opt%p_adprunge_thresh = list%p_adprunge_thresh
  opt%p_diffusion_nu = list%p_diffusion_nu
  opt%p_diffusion_alpha = list%p_diffusion_alpha
  nhp%f_nonhydrostatic = list%f_nonhydrostatic
  nhp%nh_hmin = list%nh_hmin
  nhp%nh_solver = list%nh_solver
  nhp%nh_itmax = list%nh_itmax
  nhp%nh_tol = list%nh_tol
  nhp%f_nh_adaptive = list%f_nh_adaptive
  nhp%nh_detector = list%nh_detector
  nhp%nh_chi_on = list%nh_chi_on
  nhp%nh_margin = list%nh_margin
  nhp%nh_amin = list%nh_amin
  nhp%nh_arel = list%nh_arel
  nhp%f_nh_breaking = list%f_nh_breaking
  nhp%nh_break_alpha = list%nh_break_alpha
  nhp%nh_break_beta = list%nh_break_beta
  nhp%nh_break_type = list%nh_break_type
  nhp%nh_break_fr = list%nh_break_fr
  nhp%nh_break_slope = list%nh_break_slope
  nhp%nh_break_margin = list%nh_break_margin
  nhp%nh_break_visc = list%nh_break_visc
  nhp%nh_bc_margin = list%nh_bc_margin
  nhp%f_nh_slope = list%f_nh_slope
  nhp%f_nh_bottom = list%f_nh_bottom
  nhp%f_nh_advection = list%f_nh_advection
  nhp%nh_adv_gmax = list%nh_adv_gmax
  select case (opt%f_diffusion_term)
    case (0)      ! 無効
    case (1)      ! 定数モデル
      if (opt%p_diffusion_nu <= 0) then
        call par_stop("list_enc: f_diffusion_term=1 requires p_diffusion_nu > 0")
      end if
    case (2)      ! ゼロ方程式モデル
      if (opt%p_diffusion_alpha <= 0 .and. opt%p_diffusion_nu <= 0) then
        call par_stop("list_enc: f_diffusion_term=2 requires p_diffusion_alpha > 0 "// &
                      "(or p_diffusion_nu > 0)")
      end if
    case default
      call par_stop("list_enc: f_diffusion_term must be 0(off), 1(constant) or 2(zero-equation)")
  end select
  ! 砕波域の渦粘性(plan §15)は NH の砕波スイッチが前提。拡散項の計算は
  ! f_diffusion_term か nh_break_visc のどちらかが有効なら行う(どちらも
  ! 無効なら従来どおりゼロ追加)
  if (nhp%nh_break_visc < 0.0) call par_stop("list_enc: nh_break_visc must be >= 0")
  if (nhp%nh_break_visc > 0.0 .and. (nhp%f_nonhydrostatic /= 1 .or. nhp%f_nh_breaking /= 1)) then
    call par_stop("list_enc: nh_break_visc > 0 requires f_nonhydrostatic=1 and f_nh_breaking=1")
  end if
  ! 沿岸の波浪場の砕波による水平混合(§90): ν_w = M h (D/ρ)^(1/3)(Battjes 1975)を拡散項の ν に
  ! 足す。ν_w は波浪場が更新ごとに共有状態へ書く(init の順 swflow → wavefield により、要求
  ! s%wv_visc と係数 s%wv_viscm で頼む。波浪場が無効なら m_wavefield_init が停止する)
  opt%wf_break_visc = list%wf_break_visc
  if (opt%wf_break_visc < 0.0) call par_stop("list_enc: wf_break_visc must be >= 0")
  if (opt%wf_break_visc > 0.0) then
    if (len_trim(p%fn_wavefield) == 0) then
      call par_stop("list_enc: wf_break_visc > 0 requires the coastal wave field (fn_wavefield)")
    end if
    s%wv_visc = .true.
    s%wv_viscm = opt%wf_break_visc
  end if
  opt%have_diff = (opt%f_diffusion_term > 0 .or. nhp%nh_break_visc > 0.0 .or. opt%wf_break_visc > 0.0)
  ! 段波の先頭だけに働く人工粘性(§283)。流れの集まりを、運動量保存形の移流項と同じく、ハロを幅 2 で交換したエッジの
  ! 流速から求めるので、スキーム 2・3 が要る。段波は移流項のある基礎式の解なので、f_govequation = 0 でだけ受ける
  opt%f_bore_visc = list%f_bore_visc
  opt%p_bore_visc = list%p_bore_visc
  select case (opt%f_bore_visc)
    case (0)      ! なし(既定)
    case (1)
      if (opt%f_advection_scheme < 2) then
        call par_stop("list_enc: f_bore_visc = 1 requires f_advection_scheme = 2 or 3")
      end if
      if (p%f_govequation /= 0) then
        call par_stop("list_enc: f_bore_visc = 1 requires the dynamic wave equation (f_govequation = 0)")
      end if
      if (opt%p_bore_visc <= 0.0) call par_stop("list_enc: f_bore_visc = 1 requires p_bore_visc > 0")
      call par_info("swflow_enc: f_bore_visc = 1 (artificial viscosity only where the depth rises and the flow " // &
                    "converges, to lower the numerical spike at the front of bores; p_bore_visc = " // &
                    rtoa(opt%p_bore_visc) // "; the choice of the cells is an ENCflow original)")
      ! 適応的ルンゲクッタは、流量が急に変わったエッジだけを計算し直すので、段波の運動量を余分に増やす(§283.3)
      if (opt%f_adaptive_runge > 0) then
        call par_info("swflow_enc: f_bore_visc = 1: f_adaptive_runge = 0 is recommended with it (f_adaptive_runge = 1 " // &
                      "recalculates only part of the edges, which adds momentum to bores and makes them too fast)")
      end if
    case default
      call par_stop("list_enc: f_bore_visc must be 0(none) or 1(artificial viscosity at the front of bores)")
  end select

  ! 河道条件ファイルから堤防の水理モードを読む(未指定ならデフォルト値)
  if (len_trim(p%fn_channel) > 0) call list_channel_read(p, chlist)
  opt%f_bank_mode = chlist%f_bank_mode
  opt%bank_cw = chlist%bank_cw
  opt%f_bank_opening = chlist%f_bank_opening
  opt%f_channel_advection = chlist%f_channel_advection

  ! 堤防(仮想壁面)・河道幅の有効判定は geoinfo の構築結果に従う
  chn%have_bank = g%bank_active
  if (chn%have_bank .and. opt%f_wall_length == 0) call bank_init(g)
  chn%have_swall = g%swall_active
  chn%f_swall_mode = g%f_swall_mode             ! 検証は geoinfo(setup_seawall)済み
  chn%have_vwall = chn%have_bank .or. chn%have_swall   ! 水田の区画の畦畔は m_swflow_enc_set_plot_walls が立てる(§229)
  chn%have_width = g%width_active
  ! 曲率項の作業配列(f_dbcurv=1 のみ。set_debris は geomorph init から
  ! swflow init より前に呼ばれる契約なので db_curv はここで確定済み)
  if (dbr%db_curv > 0) allocate(dbr%acv(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  ! 降伏の静止判定の流動面の勾配(db_res>=1 のみ。§28.16)
  if (dbr%db_res > 0) then
    allocate(dbr%gsx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(dbr%gsy(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  if (opt%f_bank_mode < e_bank_weir .or. opt%f_bank_mode > e_bank_pump) then
    call par_stop("list_channel: f_bank_mode must be 0(overtopping only), " &
                  //"1(one-way sluice) or 2(forced drainage)")
  end if
  if (opt%bank_cw > -9998.0) then
    ! 堤防の越流の係数(§162)。河道の堤防(fn_bank・bank0)だけに掛かり、海岸堤防と水田の畦畔は本間のまま
    if (opt%bank_cw <= 0.0 .or. opt%bank_cw > 1.0) then
      call par_stop("list_channel: bank_cw (free-overflow weir coefficient of the levee) must be in (0, 1]: " &
                    //rtoa(opt%bank_cw))
    end if
    if (.not. chn%have_bank) then
      call par_stop("list_channel: bank_cw needs the levee of the channel (fn_bank or bank0)")
    end if
    call par_info("swflow_enc: bank_cw = "//rtoa(opt%bank_cw)//" (levee overflow; submerged " &
                  //rtoa(opt%bank_cw * (0.91 / 0.35))//")")
  end if
  if (opt%f_bank_opening < 0 .or. opt%f_bank_opening > 1) then
    call par_stop("list_channel: f_bank_opening must be 0(none) or 1(reassign to normal edges)")
  end if
  if (opt%f_channel_advection < 0 .or. opt%f_channel_advection > 1) then
    call par_stop("list_channel: f_channel_advection must be 0(drop) or 1(normal)")
  end if
  ! 有効判定は namelist 由来+geoinfo の構築結果で全ランク同一
  chn%have_bopen = chn%have_bank .and. opt%f_bank_opening > 0
  chn%have_frw = chn%have_bopen .or. chn%have_width
  ! 家屋の空隙率を辺の流量に掛ける(§148)。fn_gv がなければ空隙率は 1 のまま(家屋破壊の
  ! 空隙率への帰還は 1 へ近づけるだけ)なので、fn_gv の有無だけで決める(namelist 由来 = 全ランク同値)
  chn%have_gvw = g%gv_active
  ! 塞がれた開口の動的振り替え(§68.14)。有効判定は namelist 由来で
  ! 全ランク同一。河道限定(1)は河道マスク(rw)が必須
  if (opt%f_opening_dynamic < 0 .or. opt%f_opening_dynamic > 3) then
    call par_stop("list_enc: f_opening_dynamic must be 0(off), 1(channel edges), 2(all edges), " &
                  //"3(all edges, blockage above the local plane) or 4(3 + diagonal edges cutting the corner of a wall " &
                  //"are closed)")
  end if
  ! 4 の角の規則(§232)は、速い流れが壁の角を回るときの流れの縮みを、斜めのエッジを閉じることと、運動量保存形の移流項で
  ! 数える規則。移流項を解かない基礎式と、セル中心勾配の移流項では、確かめていないので 3 と同じにする
  if (opt%fwd_corner .and. (p%f_govequation /= 0 .or. opt%f_advection_scheme < 2)) then
    opt%fwd_corner = .false.
    call par_info("swflow_enc: f_opening_dynamic = 4 needs f_govequation = 0 and f_advection_scheme = 2 or 3 (treated as 3)")
  end if
  chn%have_fwd = opt%f_opening_dynamic > 0
  if (opt%f_scalar_scheme /= 1 .and. opt%f_scalar_scheme /= 3) then
    call par_stop("list_enc: f_scalar_scheme must be 1(first-order upwind) or 3(MUSCL)")
  end if
  if (opt%f_scalar_flux < -1 .or. opt%f_scalar_flux > 1) then
    call par_stop("list_enc: f_scalar_flux must be 0(the water discharge on the eight links), " &
                  //"1(rearranged to suppress the mixing across the flow) or -1(auto: 1 with the diagonal links)")
  end if
  if (opt%f_scalar_flux > 0 .and. opt%p_diagratio <= 0.0) then
    call par_stop("list_enc: f_scalar_flux = 1 needs the diagonal links (p_diagratio > 0)")
  end if
  ! 自動(既定。§262): 組み替えは斜めのリンクを使うので、斜めのリンクがない 4 近傍では 0
  if (opt%f_scalar_flux < 0) opt%f_scalar_flux = merge(1, 0, opt%p_diagratio > 0.0)
  ! f_advection_donor = 1(河道セル間のエッジの供給元を河道セルに限る。§68.18)と 2(流入面の風上値を
  ! 全流入リンクの流量で重み付け)は 2026-11-07 に廃止。2 は通過流の運動量を河岸の交換リンクへ持ち込み、
  ! 横流入・渦・壁の検定を悪くした。1 は効果の大部分が 3 に含まれ(秩父 100 m で 1 + 3 は 3 より +3%)、
  ! 3 と併用できず、本流と浸水谷底の運動量交換を切る操作の正否が未検証だった(developer.md §102)
  if (opt%f_advection_donor == 1) then
    call par_stop("list_enc: f_advection_donor=1 (channel-cell donors on channel edges) was removed;" &
                  //" use f_advection_donor=3 (see developer.md sec.102)")
  else if (opt%f_advection_donor == 2) then
    call par_stop("list_enc: f_advection_donor=2 (flux-weighted inflow links) was removed;" &
                  //" use f_advection_donor=3 (see developer.md sec.102)")
  else if (opt%f_advection_donor /= 0 .and. opt%f_advection_donor /= 3) then
    call par_stop("list_enc: f_advection_donor must be 0(wet cells on the edge line), " &
                  //"3(thin edge-line donor carrying little of the inflow ramped toward u_e) " &
                  //"or 4(3 + the edge-line donor's velocity used only for the streams it represents)")
  end if
  if (opt%f_advection_donor == 3 .and. (opt%p_adv_donor_eps <= 0.0 .or. opt%p_adv_donor_eps > 1.0)) then
    call par_stop("list_enc: p_adv_donor_eps must satisfy 0 < p_adv_donor_eps <= 1")
  end if
  ! 0 は 2026-11-09 までの既定(線 k の供給元をそのまま使う)。斜めのラスタ河道で河岸が濡れると人工的な減速で
  ! 河道が深くなる(test/wetbank。§102)ので、明示した実行は起動時に知らせる
  if (opt%f_advection_donor == 0 .and. opt%f_advection_scheme >= 2) then
    call par_info("swflow_enc: f_advection_donor = 0 (edge-line donor used as is; the default until 2026-11-09. " &
                  //"3 and the default 4 treat thin donors carrying little of the inflow as neutral)")
  end if
  ! 3 は 2026-11-21 までの既定(§114)。4 は、3 の規則に流れごとの重みを重ねる。3 を指定した実行は、そう知らせる
  if (opt%f_advection_donor == 3 .and. .not. opt%adv_stream .and. opt%f_advection_scheme >= 2) then
    call par_info("swflow_enc: f_advection_donor = 3 (edge-line donor ramped toward u_e when it carries " &
                  //"less than p_adv_donor_eps = "//rtoa(opt%p_adv_donor_eps)//" of the largest inflow link " &
                  //"and is shallower than p_adv_donor_eps times the face cell; " &
                  //"side-face wet/dry tests weighted by min(1, h/dd); the default until 2026-11-21. " &
                  //"The default 4 also applies the edge-line donor's velocity only to the streams it represents)")
  end if
  ! 4(§113): 3 の規則に加えて、面の流束を、面のセルへ入ってくる連結ごとの流れに分け、線 k の供給元の流速を、
  ! その連結が代表する流れの分だけに掛ける(残りは中立 = f_advection_bend の経路の値)
  if (opt%adv_stream .and. opt%f_advection_scheme >= 2) then
    call par_info("swflow_enc: f_advection_donor = 4 (the rule of 3 with p_adv_donor_eps = " &
                  //rtoa(opt%p_adv_donor_eps)//", and the face flux is split into the streams of " &
                  //"the inflow links of the face cell: the edge-line donor's velocity is applied to its own stream, " &
                  //"to forward-oblique streams as far as the donor link carries at least 1/2 of their discharge, " &
                  //"and to the other streams with the weight of 3)")
  end if
  ! f_advection_bend(§110): 流向面の風上側の供給元が壁・乾床(f_advection_donor = 3 では薄い水膜も)のとき、
  ! 風上値を u_e(中立。§68.8)でなく、面のセルへ実際に流入する水の経路の値にする。スキーム 1 には
  ! 該当する面がないので無効果
  if (opt%f_advection_bend < 0 .or. opt%f_advection_bend > 1) then
    call par_stop("list_enc: f_advection_bend must be 0(neutral u_e on faces whose edge-line donor is a wall " &
                  //"or dry), 1(velocity of the actual inflow at this edge's width and the inflow depth) " &
                  //"or 2(1 + acceleration from the arrival speed of the inflow charged in energy-head form)")
  end if
  ! 1 は、面のセルへの流入が流出の p_adv_donor_eps 倍に満たないときに中立へ寄せ、流入の線の先のセルが同じ
  ! 水体か(水深が面のセルの p_adv_donor_eps 倍以上か)も見る(path_value)ので、f_advection_donor が 3 で
  ! なくても ε の範囲を確かめる
  if (opt%f_advection_bend == 1 .and. (opt%p_adv_donor_eps <= 0.0 .or. opt%p_adv_donor_eps > 1.0)) then
    call par_stop("list_enc: p_adv_donor_eps must satisfy 0 < p_adv_donor_eps <= 1 (f_advection_bend = 1 uses it too)")
  end if
  ! 0 は 2026-11-15 までの既定(中立 ū = u_e)。屈曲の直後の辺が上流の流れの運動量を受け取らず、屈曲が急な
  ! 加速部では流れが加速しすぎ、段落ちの足元では運動量を失う(test/brink。§110)ので、0 の実行は起動時に
  ! 知らせる。スキーム 1 には該当する面がないので、どちらの値でも知らせない
  if (opt%f_advection_bend == 0 .and. opt%f_advection_scheme >= 2) then
    call par_info("swflow_enc: f_advection_bend = 0 (neutral u_e on faces whose edge-line donor is a wall, dry " &
                  //"or a thin film; the default until 2026-11-15. 1 and the default 2 use the velocity of the actual " &
                  //"inflow of the face cell)")
  end if
  ! 1 は 2026-11-21 までの既定(§114)。2 は、1 の規則にエネルギー形の加速を重ねる。1 を指定した実行は、そう知らせる
  if (opt%f_advection_bend == 1 .and. .not. opt%adv_energy .and. opt%f_advection_scheme >= 2) then
    call par_info("swflow_enc: f_advection_bend = 1 (faces whose edge-line donor is a wall, dry or a thin film " &
                  //"take the velocity the actual inflow of the face cell would have at this edge's width and " &
                  //"the inflow depth, instead of u_e; the default until 2026-11-21. The default 2 also charges " &
                  //"an edge running faster than the arrival speed of that inflow in energy-head form)")
  end if
  ! 2(§113): 1 の規則に加えて、中立の分に、辺の流速が「到着した水の速さ」を上回る分の加速を、エネルギー水頭を
  ! 保存する形の移流項で数える(経路の値の項とは、大きい方)
  if (opt%adv_energy .and. opt%f_advection_scheme >= 2) then
    call par_info("swflow_enc: f_advection_bend = 2 (the rule of 1 (inflow of the face cell at this edge's width and " &
                  //"the inflow depth, instead of u_e, on faces whose edge-line donor is a wall, dry or a thin film), " &
                  //"and on the same faces an edge running faster than the arrival speed a of that inflow is charged " &
                  //"the acceleration (u_e^2 - a^2) / (2 L) in energy-head form, whichever of the two is larger)")
  end if
  ! f_advection_lateral(§110.25): 側方面で、平行リンクが入ってくる水に比べて薄い水膜のときは代表させず、
  ! 辺の線に沿う流れへ別の向きから入る水の運動量の不足を数える。f_advection_donor = 3 の連続な重みの上に
  ! 組み立てているので、3 が前提。スキーム 1 には側方面がないので無効果
  if (opt%f_advection_lateral < 0 .or. opt%f_advection_lateral > 1) then
    call par_stop("list_enc: f_advection_lateral must be 0(side faces take the velocity of the parallel link), " &
                  //"1(parallel links much thinner than the entering water are not used, and water joining " &
                  //"the flow along the edge line from another direction is charged its momentum deficit) " &
                  //"or 2(1 + parallel links carrying more than the entering water are used in proportion)")
  end if
  ! f_advection_lateral = 1・2 は、f_advection_donor = 3・4 の側方面の重みの上に働く。そうでなければ効かない(0 と
  ! 同じ扱いにして、そう表示する。停止はしない: f_advection_donor = 0〜2 を指定した設定が、f_advection_lateral の
  ! 値によらず動くように。§110.28)
  if (opt%f_advection_lateral == 1 .and. opt%f_advection_scheme >= 2 .and. opt%f_advection_donor /= 3) then
    opt%f_advection_lateral = 0
    opt%adv_latflux = .false.
    call par_info("swflow_enc: f_advection_lateral = 1 or 2 has no effect unless f_advection_donor = 3 or 4 (treated as 0)")
  end if
  ! 0 は 2026-11-16 までの既定(側方面は平行リンクの流速をそのまま使う)。雨で濡れた岸の水膜の遅い流速が
  ! 河道の流れを減速し、合流の損失を岸が濡れているときだけ数える(test/wetbank・test/tjunction。§110.25)ので、
  ! 0 を指定した実行は起動時に知らせる(f_advection_donor = 3 のときだけ。3 でなければ、どちらの値でも同じ)
  if (list%f_advection_lateral == 0 .and. opt%f_advection_scheme >= 2 .and. opt%f_advection_donor == 3) then
    call par_info("swflow_enc: f_advection_lateral = 0 (side faces take the velocity of the parallel link, a thin " &
                  //"film on a wet bank included; the default until 2026-11-16. 1 and the default 2 do not use " &
                  //"parallel links much thinner than the entering water and charge joining water its momentum deficit)")
  end if
  ! 1 は 2026-11-21 までの既定(§114)。2 は、1 の規則に流量の比の規則を重ねる。1 を指定した実行は、そう知らせる
  if (opt%f_advection_lateral == 1 .and. .not. opt%adv_latflux .and. opt%f_advection_scheme >= 2) then
    call par_info("swflow_enc: f_advection_lateral = 1 (on side faces, parallel links thinner than " &
                  //"p_adv_donor_eps = "//rtoa(opt%p_adv_donor_eps)//" of the entering water are not used, and " &
                  //"water joining the flow along the edge line from another direction is charged the momentum " &
                  //"deficit (1 - cos(theta)) u_e; the default until 2026-11-21. The default 2 also uses a parallel " &
                  //"link carrying more than twice the unit discharge of the entering water only in proportion)")
  end if
  ! 2(§113): 1 の規則に加えて、平行リンクの単位幅流量が、入ってくる水の出どころのセルの、辺の向きの単位幅流量の
  ! 2 倍を超えるとき、その比で、平行リンクの流速を使う度合いを下げる(速い平行リンクの運動量を持ち込まない)
  if (opt%adv_latflux .and. opt%f_advection_scheme >= 2) then
    call par_info("swflow_enc: f_advection_lateral = 2 (the rule of 1 (thin parallel links not used, joining water " &
                  //"charged its momentum deficit), and a parallel link whose unit discharge exceeds twice that of " &
                  //"the cell the entering water comes from, along the edge, is used in proportion to the ratio)")
  end if
  ! 面のセルの隣のセルの 8 リンクの流量を読むか(mn・fwd・frw のエッジ幅 2 の交換。§110.25・§113)
  opt%adv_wide = opt%f_advection_scheme >= 2 .and. (opt%f_advection_lateral == 1 .or. opt%adv_stream)
  if (opt%f_dry_head_cap < 0 .or. opt%f_dry_head_cap > 3) then
    call par_stop("list_enc: f_dry_head_cap must be 0(off), 1(cap edge depth toward dry cells by energy head), " &
                  //"2(1 + also toward wet cells whose bed is above the water level of the sending cell), " &
                  //"3(cap edge depth on climbing edges by the energy head taken with the approach flow), " &
                  //"4(3 + the approach speed limited by the mean velocity of the sending cell) " &
                  //"or 5(4 + mean depth, at most twice the receiving depth, as the floor on submerged slopes)")
  end if
  ! 2 は 2026-11-16 までの既定(頭打ちの速度水頭を、この辺自身の流速から取る)。河道の水が岸へあふれ始める
  ! 時刻と量が時間刻みに依り(test/bankspill)、急な段々の河道で、乾いた岸へ射流が乗り上げる所の流れの水頭が
  ! 上流の水位を超える(test/cascade。§110.29)ので、2 を指定した実行は起動時に知らせる
  if (opt%f_dry_head_cap == 2) then
    call par_info("swflow_enc: f_dry_head_cap = 2 (edge depth toward dry cells, and toward wet cells whose bed is above " &
                  //"the water level of the sending cell, is capped by the energy head taken with the velocity of the " &
                  //"edge itself; the default until 2026-11-16. 3 and the default 4 cap climbing edges with the " &
                  //"approach flow counted)")
  end if
  ! 3 は 2026-11-21 までの既定(§114)。4 は、3 の入ってくる流れの速さを送り手の平均流速で止める。3 を指定した
  ! 実行は、そう知らせる
  if (opt%f_dry_head_cap == 3 .and. .not. opt%cap_cellmean) then
    call par_info("swflow_enc: f_dry_head_cap = 3 (edge depth on climbing edges, dry or wet, is capped by the energy head " &
                  //"of the sending cell above the receiving bed, with the flow approaching along the edge line counted " &
                  //"by its velocity head (a supercritical approach flow by the specific energy of the critical flow of " &
                  //"the same discharge), and by a harmonic-mean floor for submerged steps; the default until " &
                  //"2026-11-21. The default 4 also limits the approach speed by the mean velocity of the sending cell)")
  end if
  ! 4(§113): 3 の規則の、入ってくる流れの速さ u_a を、送り手のセルの平均の流量(s%m, s%n)の、辺の向きの成分 ÷
  ! 水深で上から止める(階段状の河道の対角の連結の流速を、そのまま速度水頭に数えない)
  if (opt%cap_cellmean .and. .not. opt%cap_meanfloor) then
    call par_info("swflow_enc: f_dry_head_cap = 4 (the rule of 3 (edge depth on climbing edges capped by the energy " &
                  //"head with the approach flow counted, and a harmonic-mean floor), with the speed of the approach " &
                  //"flow limited by the mean velocity of the sending cell projected on the edge)")
  end if
  ! 5(§221): 4 の規則の、沈んだ段の下限(調和平均)を min(両側平均, 受け手の水深の 2 倍) にする。下る辺の
  ! f_hcap_upwind = 3 と組で、水面が水平に近い沈んだ斜面のエッジ水深が、流れの向きによらず同じ値になる。
  ! 片方だけでは向きによる食い違いが残るので、起動時に知らせる
  if (opt%cap_meanfloor) then
    call par_info("swflow_enc: f_dry_head_cap = 5 (the rule of 4, with the harmonic-mean floor on submerged slopes " &
                  //"replaced by the mean depth, at most twice the receiving depth; ENCflow original, for rivers with " &
                  //"sloping banks a few cells wide)")
  end if
  if ((opt%f_hcap_upwind == 3) .neqv. opt%cap_meanfloor) then
    call par_info("swflow_enc: f_hcap_upwind = 3 and f_dry_head_cap = 5 are meant to be used together: with only one " &
                  //"of them the edge depth on submerged slopes still depends on the direction of the flow")
  end if
  if (opt%f_inflow_edge < 0 .or. opt%f_inflow_edge > 2) then
    call par_stop("list_enc: f_inflow_edge must be 0(no advection on edges touching inflow cells), " &
                  //"1(only on edges into the inflow section) or 2(1 + energy cap on those edges)")
  end if
  if (opt%f_inflow_edge > 0) then
    call par_info("swflow_enc: f_inflow_edge = "//itoa(opt%f_inflow_edge)//" (edges into the inflow section)")
  end if
  ! 河道限定(1。既定)は河道マスクがなければ対象エッジが存在しないので無効化
  ! (fwd を確保せず、メモリ・CPU とも追加なし。全エッジに効かせたい氾濫・
  ! ダム破壊は 2 を明示する。§68.19)
  if (opt%f_opening_dynamic == 1 .and. .not. any(g%rw > 0)) then
    call par_info("swflow: f_opening_dynamic=1 has no channel mask (fn_rw); dynamic opening disabled")
    chn%have_fwd = .false.
  end if
  if (chn%have_fwd) then
    allocate(chn%fwd(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 1.0)
    if (opt%fwd_corner) allocate(chn%crn(1:2, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
    if (chn%have_width) then
      chn%have_cwd = .true.
      allocate(chn%cwxd(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
      allocate(chn%cwyd(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
    end if
    if (.not. opt%fwd_corner) then
      call par_info("swflow: dynamic opening reassignment enabled (f_opening_dynamic=" &
                    //itoa(opt%f_opening_dynamic)//")")
    else
      ! 4(§232): 3 の規則に、壁の角の規則を重ねる
      call par_info("swflow: dynamic opening reassignment enabled (f_opening_dynamic=4: 3 + the corner rule, which closes " &
                    //"the diagonal edges cutting the corner of a wall)")
      ! 移流項の以前の設定と組み合わせると、急な階段状の河道で、流れの水頭が上流の水位を大きく超える例がある(§232.6)。
      ! f_dry_head_cap は、4 の規則を含む 5 でもよい(どちらも cap_cellmean。§232.9)
      if (.not. (opt%adv_stream .and. opt%adv_energy .and. opt%adv_latflux .and. opt%cap_cellmean)) then
        if (is_root) call par_warn("swflow_enc: f_opening_dynamic = 4 is meant to be used with f_advection_donor = 4, " &
                                   //"f_advection_bend = 2, f_advection_lateral = 2 and f_dry_head_cap = 4 (the defaults) or 5; " &
                                   //"with other values the flow head may rise above the upstream water level in steep stepped channels")
      end if
    end if
  end if
  ! f_channel_advection = 0 は堤防有効時のみ対応。壁なし幅モードで働かせると
  ! 発散する(§18。2026-10-22 試験)ので、黙って無視せず初期化で停止する
  if (opt%f_channel_advection == 0 .and. .not. chn%have_bank) then
    call par_stop("list_channel: f_channel_advection=0 requires a levee (fn_bank / bank0); " // &
                  "it is not supported in the wall-less width mode (diverges) - remove it or set 1")
  end if
  chn%adv_drop_rw = chn%have_bank .and. opt%f_channel_advection == 0

  ! システムパラメータから継承するENCパラメータをセットする
  select case (p%f_govequation)
    case (0)      ! DynWE
      opt%f_advection_term = 1
      opt%f_pressure_term = 1
    case (1)      ! DifWE
      opt%f_advection_term = 0
      opt%f_pressure_term = 1
    case default  ! KinWE
      opt%f_advection_term = 0
      opt%f_pressure_term = 0
  end select
  ! 水面の勾配の項の g′ の補正(f_gravity_correction = 3。圧力項を解くときだけ。§100)
  opt%have_gp = (opt%f_gravity_correction >= 3 .and. opt%f_pressure_term > 0)

  ! 重み係数をセットする
  call init_weights(p, g)

  ! 水質の水平の混合(wq_diff。§145)の陽解法の安定条件: 1 ステップでセルの濃度が隣の濃度を
  ! 行き過ぎない条件 D·Δt·Σ_k(l_k/Δr_k)/(Δx·Δy) <= 1(界面の水深は浅い側、空隙率・平面積率は小さい側。
  ! 1 を超える通過幅係数(開口の補正)は数えないので、そのリンクのセルでは上限の近くで行き過ぎうる)。s%cq_diff は
  ! namelist 由来で全ランク同一 = par_stop も同時
  if (s%wq_active .and. s%cq_diff > 0.0) then
    block
      real :: sw8
      character(len=32) :: b1, b2
      sw8 = sum(geo%mn2dh(1:8) / geo%w8dr(1:8))
      if (s%cq_diff * sw8 > 1.0) then
        write(b1, '(es12.4)') s%cq_diff
        write(b2, '(es12.4)') 1.0 / sw8
        call par_stop("list_wq: wq_diff = "//trim(adjustl(b1))//" m2/s is too large for dt " &
                      //"(explicit mixing needs wq_diff <= "//trim(adjustl(b2))//" m2/s on this grid; " &
                      //"reduce dt or wq_diff)")
      end if
      write(b1, '(es12.4)') s%cq_diff
      write(b2, '(f6.3)') s%cq_diff * sw8
      call par_info("swflow_enc: horizontal mixing of water quality, wq_diff = "//trim(adjustl(b1)) &
                    //" m2/s (stability number "//trim(adjustl(b2))//", must be <= 1)")
    end block
  end if
  ! 水質の分散(wq_disp_l・wq_disp_t。§243): 流れの向きに合わせた広がりは斜めのリンクを使うので、4 近傍
  ! (p_diagratio = 0)では等方(D_L = D_T)だけを受け付ける。安定条件は流れで変わるので disp_prepare が毎ステップ見る
  if (s%wq_active .and. s%cq_dl > 0.0) then
    if (s%cq_dl > s%cq_dt .and. geo%l8(1) <= 0.0) then
      call par_stop("list_wq: wq_disp_l > wq_disp_t needs the diagonal links (list_enc: p_diagratio > 0)")
    end if
    call par_info("swflow_enc: dispersion of water quality, D_L = "//tc_ftoa(s%cq_dl)//" h u* along the flow and D_T = " &
                  //tc_ftoa(s%cq_dt)//" h u* across it")
  end if
  ! 浮遊砂の分散(geomorph の susp_disp_l・susp_disp_t。§255): 規則は水質と同じ
  if (s%sed_active .and. s%hs_dl > 0.0) then
    if (s%hs_dl > s%hs_dt .and. geo%l8(1) <= 0.0) then
      call par_stop("list_geomorph: susp_disp_l > susp_disp_t needs the diagonal links (list_enc: p_diagratio > 0)")
    end if
    call par_info("swflow_enc: dispersion of suspended sediment, D_L = "//tc_ftoa(s%hs_dl) &
                  //" h u* along the flow and D_T = "//tc_ftoa(s%hs_dt)//" h u* across it")
  end if
  ! 漂流物の広がりの一定の分(df_diff。§267)の陽解法の安定条件。水質の wq_diff と同じ条件
  if (s%df_active) then
    block
      real :: sw8
      integer :: ig
      character(len=32) :: b1, b2
      sw8 = sum(geo%mn2dh(1:8) / geo%w8dr(1:8))
      do ig = 1, size(s%df_diff)
        if (s%df_diff(ig) * sw8 <= 1.0) cycle
        write(b1, '(es12.4)') s%df_diff(ig)
        write(b2, '(es12.4)') 1.0 / sw8
        call par_stop("list_drifters: df_diff("//itoa(ig)//") = "//trim(adjustl(b1))//" m2/s is too large for dt " &
                      //"(explicit mixing needs df_diff <= "//trim(adjustl(b2))//" m2/s on this grid; " &
                      //"reduce dt or df_diff)")
      end do
    end block
  end if

  ! エッジ通過幅係数(開口補正+幅キャップ)とセル平面積率を構築する
  ! (通過幅シェア lp/ld を使うため init_weights より後。zbank / wrw は
  ! 帯+ハロ(scatter_coeffs 済み)、rw/sw/x はゾーン2で全域=
  ! 全ランクが自分の帯+ハロ行を冗長構築する)
  ! 断面形一般化 σ(h)(§26)の有効判定は build_channel_frw より前に行う
  ! (キャップ前 frw の保存 frw0 の要否を build が参照するため)
  sct%sect_m = chlist%p_sect_m
  if (sct%sect_m < 0.0) call par_stop("list_channel: p_sect_m must be >= 0")
  sct%have_sect = sct%sect_m > 0.0 .and. (g%bank_active .or. g%drw_active)
  if (sct%sect_m > 0.0 .and. .not. sct%have_sect) then
    call par_stop("list_channel: p_sect_m > 0 requires a transition depth source " &
                  //"(levee crest via fn_bank/bank0, or incision depth via depth_rw/fn_depth_rw)")
  end if
  if (sct%have_sect) then
    sct%sect_mp1 = sct%sect_m + 1.0
    sct%sect_rmp1 = 1.0 / sct%sect_mp1
    sct%sect_mfac = sct%sect_m * sct%sect_rmp1
  end if

  ! 境界条件の適用層を初期化する(辺型・面型・基準水位・流入区間の
  ! 開口幅の構築。開口幅が l8 を使うため init_weights より後に。
  ! 通過幅係数の構築が境界面の開閉(bc_open_face)を読むためその前に)
  call bc_init(p, g, b)

  if (chn%have_frw) call build_channel_frw(g)
  ! 仮想壁面の辺が受け持つ壁の長さ(閉じる斜めの辺を frw に書くので、build_channel_frw の後・frw の交換の前。§203)
  if (chn%have_vwall .and. opt%f_wall_length > 0) call wall_length_init(g)
  ! f_advection_lateral = 1 は、エッジ行 js − 3 の frw も読む(line_flow の実流量。§110.25)。build_channel_frw の
  ! 冗長構築は行 jsh .. jeh − 1 なので、行 jsh − 1 を隣のランクの値で埋める(静的。1 回だけ)
  if (chn%have_frw .and. opt%adv_wide) call par_halo_edge(chn%frw, 2)
  if (chn%have_width) then
    call build_wfrac(g)
    ! 地下の貯留から地表水への受け渡しの水深換算(gw_to_h。§26.1)用の写し
    if (allocated(s%wfr)) deallocate(s%wfr)
    allocate(s%wfr(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = chn%wfrac)
  end if

  ! σ の遷移深さ D の構築(zbank/drw は帯配布済み)
  if (sct%have_sect) call build_sdep(g, b, s)
  ! 浅水流の外のモジュールが地表水へ体積を足し引きするときの換算(sect_*。
  ! §26.2)用の写し。D は河床変動で m_swflow_enc_sdep_update が更新する
  if (sct%have_sect) then
    if (allocated(s%sdep)) deallocate(s%sdep)
    allocate(s%sdep(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = sct%sdep)
    if (allocated(s%sfl)) deallocate(s%sfl)
    allocate(s%sfl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = sct%sfl)
    s%sect_m = sct%sect_m
    s%sect_mp1 = sct%sect_mp1
    s%sect_rmp1 = sct%sect_rmp1
    s%sect_mfac = sct%sect_mfac
  end if
  ! 実効平面積率 af(§25/§26)。restore 後の統計・gwflow が最初のステップ
  ! 前に読むため init でも埋める(既定は m_state_init の gv のまま。
  ! 空隙率が時間変化する機能(s%gv_active。§63.1)も毎ステップ更新の対象)
  if (chn%have_width .or. sct%have_sect .or. s%gv_active) call update_af(g, s)

  ! 破堤サイトの解釈・検証・行バケット構築(入力の地盤 g%z と zbank の帯を読む。
  ! have_breach を設定する)
  call breach_init(p, g, chlist)

  ! 初期条件を設定する。初めのエッジの流速・流量は、帯の境で隣の帯のセルの値を読む。ここまでの初期化には自分の帯の行だけを
  ! 書くもの(海のセルの地盤と水深を決める m_tide_init)があるので、先に交換する(§257)
  call par_halo_cell(s%h)
  call par_halo_cell(s%z)
  call par_halo_cell(s%u)
  call par_halo_cell(s%v)
  call init_enc_status(p, g, s, sx_mod)

  ! 移流項計算サブモジュールを初期化する(b は、境界として与えたセルの印を作るために渡す。§113.9)
  call adv_init(p, g, b)

  ! 拡散項計算サブモジュールを初期化する(l8/w8dr を使うため
  ! init_weights より後に)
  call diff_init(p, g)

  ! 非静水圧補正サブモジュールを初期化する(f_nonhydrostatic=0 なら
  ! 何も確保しない。l8/w8dr を使うため init_weights より後に)
  call nh_init(p, g, b, s)

  ! 高速摩擦計算ルーチンを初期化する
  call m_ffactor_init(opt%ff, opt%f_friction_fastmath, p%dd, 30.0, 'UV')

  ! 水深の境界条件をセットする
  !   init 時点で実効なのはため池の初期吸収と水位規定セルの置き直しだけ:
  !   降雨は s%pre=0(makepre は run_main が初期化後に呼ぶ)、ソースは q=0
  !   (makebdc 未実行)で、どちらも構造的に +0 となる。規定水位は
  !   m_boundary_set_stage_start が時間ループの開始の時刻で埋めてある。
  !   この前提を崩す変更(makepre の前倒し、pre の初期条件化等)を
  !   する場合はここを要再検討(developer.md §15)。
  ! 再開(f_state_restore = 1)では呼ばない: 保存した水深は、最終ステップの
  ! boundary_h の後に河床変動・浸透・蒸発散が進めた値で、通しの計算はその値で
  ! 次のステップに入る。ここで置き直すと、規定セルの水深がその分だけずれる
  ! (実バグ。§7.10)。f_state_restore = 2 は新しい時間軸で始まるので置き直す
  if (p%f_state_restore /= 1) call boundary_h(p, g, b, s, sx_mod)

  ! 界面エッジ行(js-1, je)の所有成分を南北で補完し合う(時間ループの
  ! momentum 直後と同じ)。init_enc_status は担当帯の基準セルのエッジだけを
  ! 書くため、初回ステップが読む界面行の他ランク所有成分(北ランクから見た
  ! 行 js-1 の k=4 等)はこれがないと 0 のまま: 初期流速が非零のケースで
  ! 非静水圧補正の u^n の複製(nh_prepare)がランク依存になる実バグ
  ! (test/nhbreak の np=2。2026-10-05)。逐次では no-op。
  ! 境界の面は川の流速を読むので、時間ループと同じく、境界の面を置く前に行う(§257)
  call par_edge_merge(sx_mod%uv,  esync_s, esync_n)
  call par_edge_merge(sx_mod%mn1, esync_s, esync_n)
  if (bcs%river_exit) call par_halo_edge(sx_mod%uv)

  ! エッジの強制条件(境界面流量)を初期水深から初期化する(complete が
  ! mn1→mn にコミットするので、初回ステップの RK が読む「前ステップの
  ! 境界流量」が内部エッジ(init_enc_status で初期化)と同格になる)。
  ! 側方 Neumann の面には、内部エッジと同じく初めの流速を置く(initial。§240)。
  ! リスタート時は呼ばない: 保存された uv/mn に境界面の値が含まれており、
  ! 復元後の h(保存時の連続式適用後)から再計算すると保存時の値
  ! (適用前の h 起源)と食い違い、厳密復元が破れる
  if (p%f_state_restore <= 0) then
    call boundary_uvmn(p, g, b, s, sx_mod, initial=.true.)
  end if

  ! 変数を更新して次のタイムステップの準備をする(initial: σ 適用セルの
  ! h は正準のまま保ち、u,v の再正規化もしない。§26)
  call complete(p, g, s, sx_mod, initial=.true.)
  opt%have_edge_flux = .true.

end subroutine


!----------------------------------------------------------------------
! ENCの計算
!----------------------------------------------------------------------
subroutine m_swflow_enc_calc(p, g, b, s, ierror)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(inout) :: b   ! ダム節が診断量を更新(§22)
  type(t_state), intent(inout) :: s
  integer, intent(inout) :: ierror
  integer :: nlim                 ! 流出の合計が水量以上の自帯のセルの数(§94)
  logical :: scaled               ! 流出の辺を縮めたか(連続式を解き直す。§94)

  ! ステップ頭: 前ステップ確定状態のハロ交換
  !   h/u/v/vv は幅2(移流項のハロ再計算=案Aの依存)、mn は幅1。
  !   交換対象と幅の根拠は developer.md §11 のステンシル解析を参照
  call par_halo_cell(s%h)
  call par_halo_cell(s%u)
  call par_halo_cell(s%v)
  call par_halo_cell(s%z)
  call par_halo_cell(s%vv)
  ! f_advection_lateral = 1 は、側方面の流入元のセルの 8 リンクの流量を読む(line_flow)。斜めエッジの
  ! n 側の流入元は行 j − 2 にあり、その南のリンクはエッジ行 j − 3 なので、mn を幅 2 で交換する(§110.25)
  ! f_advection_donor = 4 の src_fwd(斜めの流入元のセルの 8 リンク)も、同じ行まで読む(§113)
  if (opt%adv_wide) then
    call par_halo_edge(sx_mod%mn, 2)
  else
    call par_halo_edge(sx_mod%mn)
  end if
  ! 運動量保存形移流(§68.6)は線 k 上の ±2 エッジ流速と、両セル・側方
  ! セルの流量 m, n を読む: uv をエッジ幅2、m, n をセル幅2で交換する
  ! (スキーム1では呼ばない=通信ゼロ追加。判定は namelist 由来で
  ! 全ランク同一 → collective 安全)
  if (opt%f_advection_scheme >= 2) then
    call par_halo_edge(sx_mod%uv, 2)
    call par_halo_cell(s%m)
    call par_halo_cell(s%n)
  else if (opt%cap_cellmean .or. (chn%have_breach .and. chn%br_flow > 0)) then
    ! f_dry_head_cap = 4 は、スキーム 1 でも、送り手のセル(行 j − 1)の m, n を読む(cap_approach。§113)。
    ! 全壊した破堤口の流量の上限も同じ(breach_flow。§226)
    call par_halo_cell(s%m)
    call par_halo_cell(s%n)
  end if
  ! 浮遊砂柱状量(移流の風上濃度がハロ行の hs/h を読む。E-D による帯の
  ! 更新は前ステップの geomorph なので、ここで交換すれば最新)
  if (s%sed_active) call par_halo_cell(s%hs)
  ! 混合粒径と土石流の併用の粒径階ごとの土砂柱(hs と同じ理由でステップ頭交換。確保は namelist 由来で
  ! 全ランク同一 = collective 安全。§139)
  if (allocated(s%hsk)) call halo_solid_classes(s)
  ! 輸送物質柱状量(浮遊砂と同じ理由でステップ頭交換。§30)
  if (s%wq_active) call par_halo_cell(s%cq)
  if (s%dw_active) call par_halo_cell(s%hd)
  ! 集積流木(辺の抗力項が両側のセルの値を読む。捕捉による更新は前ステップの m_driftwood。§50.7)
  if (s%dw_jam) call par_halo_cell(s%wj)
  ! 侵食・連行で加わる質量の増加率(辺の抵抗が両側のセルの値を読む。更新は前ステップの calc_debris。§129)
  if (allocated(s%dbmr)) call par_halo_cell(s%dbmr)
  if (s%bd_active) call par_halo_cell(s%hbd)
  ! 地表塩水層厚(同上。§47)
  if (s%salt_active) call par_halo_cell(s%hss)
  ! 浮遊砂の二次流の輸送の速度(§182): 直前に交換した時刻 n の水深・流速から求めて、ハロを交換する
  ! (この後の continuous がセルの流速を自帯だけ書き換えるので、ステップの頭で求めて持つ。判定は
  ! namelist 由来で全ランク同一 = collective 安全)
  if (opt%sedsec) call sedsec_prepare(p, g, s, sx_mod)
  ! 水質と浮遊砂の分散の係数(§243・§255): 同じ理由で、直前に交換した時刻 n の水深・流速から、自帯と隣の 1 行を求める
  if (allocated(sx_mod%dsq%w)) call disp_prepare(p, g, s, sx_mod%dsq)
  if (allocated(sx_mod%dss%w)) call disp_prepare(p, g, s, sx_mod%dss)
  ! 漂流物: 流れている分のハロ交換、運ぶ範囲、広がりの係数(§267)
  if (s%df_active) call drift_prepare(p, g, b, s, sx_mod)
  ! 水位規定セルの輸送物質を「系外の水」の値(境界濃度 × 矩形換算水深)に戻す
  ! (§30.9)。ハロ交換の直後に確保範囲の全行(ハロ行を含む)を同じ式で冗長に
  ! 置き直すので、advect_scalar が読む供給元濃度は全ランクで境界濃度になる。
  ! 前ステップ以降に他のモジュールが規定セルへ足した量もここで系外へ出る
  if (b%nstage > 0) call stage_scalars(s%h, .false., dcp%jsh, dcp%jeh)

  ! 破堤サイトの現時刻の実効天端を更新する(サイト数ぶんの時系列補間。
  ! t の純関数なので全ランクが同値を冗長計算する=通信不要)
  if (chn%have_breach) call breach_update(s%t)

  ! 塞がれた開口の動的振り替え表をステップ頭の h, z(ハロ交換済み)から
  ! 構築する(§68.14。無効時は呼ばない=ゼロ追加)
  if (chn%have_fwd) call build_fwd(p, g, s)
  ! 同上: 実流量(mn·l8·frw·fwd)に使う fwd も、行 js − 3(成分 1〜3)と行 js − 2 の成分 4 を、隣のランクの
  ! 値で埋める(build_fwd の冗長構築は、読み手のあった範囲 = 行 js − 2 の成分 1〜3 まで)
  if (chn%have_fwd .and. opt%adv_wide) call par_halo_edge(chn%fwd, 2)
  if (chn%have_cwd) call build_cwd(g, s)

  ! 非静水圧補正: ステップ頭のエッジ流速 u^n を複製する(NH ON のみ)
  if (nhp%nh_active) call nh_prepare(sx_mod)

  ! 移流項を計算する
  call adv_prepare(p, g, s, sx_mod)
  ! 側方 Neumann の境界面の移流項を、枠外を鏡像で読む検査体積で求める(put_neumann_face が
  ! 読む。§90.19)
  if (bcs%adv_neumann) call adv_neumann(p, g, s, sx_mod)
  ! 段波の先頭だけに働く人工粘性(f_bore_visc = 1。§283): セルの Q を、時刻 n の流速と、1 つ前のステップの頭からの水深の
  ! 増えかたから作る(time_center が sx%hp を今の水深に書き換える前に呼ぶ)
  if (opt%f_bore_visc > 0) call bore_visc(p, g, s, sx_mod)
  ! 時間中心(f_time_center = 1。§166): 移流項(内部の面と側方 Neumann の境界面)と、連続式のエッジ水深に使う
  ! セルの水深を、1 つ前のステップの値との外挿で半ステップ先の値にする
  if (opt%f_time_center > 0) call time_center(p, g, s, sx_mod, tx_mod)

  ! 拡散項を計算する
  call diff_prepare(p, g, s)
  ! 沿岸の波浪場の砕波による水平混合 ν_w を ν に足して拡散を求め直す(§90)
  if (opt%wf_break_visc > 0.0) call diff_wave_visc(p, g, s)
  ! 側方 Neumann の辺に接するセルの拡散(diff_prepare が計算しない格子の枠のセル。§90)
  if (opt%have_diff .and. bcs%have_neumann) call diff_neumann(p, g, s)

  ! 曲率項の遠心加速度をセルごとに前計算する(f_dbcurv=1。§28.10)
  if (dbr%db_curv > 0) call curv_prepare(g, s)
  if (allocated(dbr%gsx)) call yield_prepare(p, g, s)
  ! 重力補正のセルの地盤の勾配(f_gravity_correction > 0。§91)
  if (allocated(sx_mod%gzx)) call gravity_prepare(g, s, sx_mod)

  ! 運動方程式を解いて流速を計算する
  call momentum(p, g, s, sx_mod, ierror)

  ! 界面エッジ行(js-1, je)の所有成分を南北で補完し合う
  ! (同一エッジのフラックスを共有 → 質量保存がビット厳密になる)
  call par_edge_merge(sx_mod%uv,  esync_s, esync_n)
  call par_edge_merge(sx_mod%mn1, esync_s, esync_n)
  ! 川の出口の面の流速は、出口のセルに上流から入る川のエッジの、時刻 n+1 の流速から求める(put_bc_faces)。帯の境の行の
  ! 出口は両側のランクが求めるので、隣の帯のエッジもそろえる(§257)
  if (bcs%river_exit) call par_halo_edge(sx_mod%uv)

  ! エッジの流速・流量への強制条件をセットする(辺境界の流出、
  ! 区間流入など。各条件の有効判定は boundary_uvmn 内の節ごとに行う)
  call boundary_uvmn(p, g, b, s, sx_mod)

  ! 非静水圧補正(NH ON のみ): 静水圧 predictor の全加速度に 1 層 NH の
  ! 射影を掛けてエッジ流速・流量を補正する(docs/nonhydrostatic_plan.md §5)
  if (nhp%nh_active) call nh_project(p, g, s, sx_mod)

  ! 連続式を解いて水深を更新する。過大な流出の抑制が有効なら、同じループでセルの流出の
  ! 合計も求め、水量以上のセルの率 rout と数 nlim を返す(§94)
  call continuous(p, g, s, sx_mod, nlim)

  ! セルの流出の合計による過大な流出の抑制(辺ごとの抑制の取りこぼしを塞ぐ。§94)。
  ! 率をハロ交換し(確保の判定は namelist 由来で全ランク同一 = collective 安全)、縮める
  ! セルが自帯かハロ行にあれば、流出の辺を風上のセルの率で縮めて連続式を解き直す
  ! (まれ。縮めてから 1 回だけ解くのと同じ結果になる。解き直しの率は使わない)
  if (allocated(sx_mod%rout)) then
    call par_halo_cell(sx_mod%rout)
    s%n_exfluxes = s%n_exfluxes + nlim
    call scale_cell_outflow(g, sx_mod, nlim > 0, scaled)
    if (scaled) call continuous(p, g, s, sx_mod, nlim)
  end if

  ! スカラーを運ぶ流量を、隣の列と混ざらないように組み替える(f_scalar_flux = 1。§255)。連続式が使った流量(過大な流出の
  ! 抑制の後)から、ステップに 1 回だけ作り、下のすべての advect_scalar が共有する。時刻 n の s%h を使うので complete より前
  ! (確保の判定は namelist 由来で全ランク同一 = 中のハロ交換は collective 安全)。運ぶ物質が漂流物だけなら、動いている
  ! 群があるステップだけ(判定は全ランク同一。§267)
  if (allocated(sx_mod%mns)) then
    if (s%sed_active .or. s%wq_active .or. s%salt_active .or. s%dw_active .or. s%bd_active) then
      call scalar_flux(p, g, s, sx_mod)
    else if (any(s%df_on)) then
      call scalar_flux(p, g, s, sx_mod)
    end if
  end if

  ! 浮遊砂柱状量を移流する(連続式と同一のエッジ流量・係数による
  ! 風上輸送。時刻 n の s%h と s%hs が必要なため complete より前に置く)。
  ! 区間流入に濃度時系列があるときは境界流入濃度テーブルを渡す。波浪場が土砂に
  ! 作用するなら Euler 平均流速(GLM の wf_flow = 2)と岸向きの速度 u_a で運ぶ(§90)。
  ! 浮遊砂の二次流の輸送(susp_secflow)があれば、ステップの頭に求めた α_s r (−v, u) を足す(§182)。
  ! 分散(susp_disp_l・susp_disp_t)があれば、流れの向きに合わせた流束を足す(§255)
  if (s%sed_active) then
    if (allocated(s%hsk)) then
      ! 混合粒径と土石流の併用(§139): 粒径階ごとの土砂柱を同じカーネルで 1 本ずつ運び、hs1 をその和にする
      call advect_solid_classes(p, g, s, b, sx_mod)
    else if (allocated(s%hsx)) then
      ! 混合粒径の粒径階 1 の浮遊砂の台帳(§122): 系外との出入りを記録場に積む呼び出し(c1 の更新は不変)
      if (allocated(b%csin)) then
        call advect_scalar(p, g, s, sx_mod, s%hs, sx_mod%hs1, cbin=b%csin, &
                           eul=(s%wv_sed .and. (allocated(s%wvus) .or. allocated(s%wvua))), xrow=s%hsx, &
                           secd=opt%sedsec, disp=sx_mod%dss)
      else
        call advect_scalar(p, g, s, sx_mod, s%hs, sx_mod%hs1, &
                           eul=(s%wv_sed .and. (allocated(s%wvus) .or. allocated(s%wvua))), xrow=s%hsx, &
                           secd=opt%sedsec, disp=sx_mod%dss)
      end if
    else if (allocated(b%csin)) then
      call advect_scalar(p, g, s, sx_mod, s%hs, sx_mod%hs1, cbin=b%csin, &
                         eul=(s%wv_sed .and. (allocated(s%wvus) .or. allocated(s%wvua))), secd=opt%sedsec, &
                         disp=sx_mod%dss)
    else
      call advect_scalar(p, g, s, sx_mod, s%hs, sx_mod%hs1, &
                         eul=(s%wv_sed .and. (allocated(s%wvus) .or. allocated(s%wvua))), secd=opt%sedsec, &
                         disp=sx_mod%dss)
    end if
  end if

  ! 輸送物質柱状量を移流する(浮遊砂と同一の保存輸送カーネル。境界流入
  ! 濃度テーブル cqin は m_wq が init と毎ステップ更新する。§30・§30.11)。系外との出入り
  ! (海セル・開いた辺)は記録場 s%cqx(m_wq_init が水質有効時に確保)へ
  ! 行部分和で記録し、m_wq が台帳へ移す(§30.9)
  if (s%wq_active) then
    if (allocated(b%cqin)) then
      call advect_scalar(p, g, s, sx_mod, s%cq, sx_mod%cq1, cbin=b%cqin, xrow=s%cqx, dcoef=s%cq_diff, &
                         csea=s%cq_sea, disp=sx_mod%dsq)
    else
      call advect_scalar(p, g, s, sx_mod, s%cq, sx_mod%cq1, xrow=s%cqx, dcoef=s%cq_diff, csea=s%cq_sea, &
                         disp=sx_mod%dsq)
    end if
  end if

  ! 地表塩水層厚を移流する(同一カーネル。分担率 α で底層の流速分担を
  ! 表す。境界流入は清水 = cbin なし。§47)
  if (s%salt_active) then
    ! 系外との出入り(海・開いた辺)は台帳の記録場 s%hssx へ積む(salt.csv。§146)
    call advect_scalar(p, g, s, sx_mod, s%hss, sx_mod%hss1, share=s%salt_alpha, xrow=s%hssx)
  end if

  ! 流動流木柱状量を移流する(同一カーネル。鉛直平均流速と同速の単相
  ! 近似。境界流入は清水 = cbin なし。発生・停止は m_driftwood。§50)
  if (s%dw_active) then
    call advect_scalar(p, g, s, sx_mod, s%hd, sx_mod%hd1)
  end if
  ! 流動瓦礫柱状量を移流する(同上。破壊・停止は m_bldgdebris。§63)
  if (s%bd_active) then
    call advect_scalar(p, g, s, sx_mod, s%hbd, sx_mod%hbd1)
  end if
  ! 漂流物の見込みの数を運ぶ(同じカーネルに、喫水と広がりを渡す。出発・座礁・到着は m_drifters。§267)
  if (s%df_active) call drift_advect(p, g, b, s, sx_mod)

  ! ダムの適用(捕捉帯吸収→運転→放流。時間ループのみ。§22)
  call dam_apply(p, g, b, s, sx_mod)

  ! 水深の境界条件をセットする。構造物があれば、このステップに実際に送った体積を
  ! 受け取り、流量の台帳の累積に足す(§156。値は全ランク同値)
  if (b%nstruct > 0) then
    block
      real(real64) :: vx(1:b%nstruct)
      integer :: ist
      call boundary_h(p, g, b, s, sx_mod, vx)
      do ist = 1, b%nstruct
        b%struct(ist)%vsum = b%struct(ist)%vsum + vx(ist)
      end do
    end block
  else
    call boundary_h(p, g, b, s, sx_mod)
  end if

  ! 水位規定セルの輸送物質を、規定水位に上書きした水深(h1 = 矩形換算水深)の
  ! 系外の水に戻す(§30.9)。このステップの輸送で規定セルへ流れ込んだ質量を
  ! 系外へ出し、後続のモジュール(堆積・沈降など)に残さない。自帯の行のみ
  ! (c1 は自帯でだけ計算される。ハロはステップ頭の交換と置き直しが担う)
  if (b%nstage > 0) call stage_scalars(sx_mod%h1, .true., dcp%js, dcp%je)

  ! 変数を更新して次のタイムステップの準備をする
  call complete(p, g, s, sx_mod)

contains

  ! 有効な輸送物質ごとに水位規定セルを置き直す。水質だけが群ごとの境界濃度
  ! (b%stage(n)%cq)と台帳の記録場 s%cqx(列 4 = 流出、5 = 流入)を使う。
  ! 浮遊砂・流木・瓦礫・塩水層は清水(0)
  subroutine stage_scalars(hh, h_is_vh, jlo, jhi)
    real, intent(in) :: hh(dcp%ish:, dcp%jsh:)
    logical, intent(in) :: h_is_vh
    integer, intent(in) :: jlo, jhi
    if (h_is_vh) then
      if (s%sed_active) then
        if (allocated(s%hsk)) then      ! 混合粒径と土石流の併用の粒径階ごとの土砂柱と台帳(§139)
          call stage_scalar_reset(g, b, s%gv, sx_mod%hs1, hh, h_is_vh, jlo, jhi, .false.)
          call stage_solid_classes(g, b, s, sx_mod%hsk1, hh, h_is_vh, jlo, jhi)
        else if (allocated(s%hsx)) then ! 混合粒径の粒径階 1 の台帳(§122)
          call stage_scalar_reset(g, b, s%gv, sx_mod%hs1, hh, h_is_vh, jlo, jhi, .false., s%hsx)
        else
          call stage_scalar_reset(g, b, s%gv, sx_mod%hs1, hh, h_is_vh, jlo, jhi, .false.)
        end if
      end if
      if (s%wq_active) call stage_scalar_reset(g, b, s%gv, sx_mod%cq1, hh, h_is_vh, jlo, jhi, .true., &
                                               s%cqx)
      if (s%salt_active) call stage_scalar_reset(g, b, s%gv, sx_mod%hss1, hh, h_is_vh, jlo, jhi, .false., &
                                                 s%hssx)
      if (s%dw_active) call stage_scalar_reset(g, b, s%gv, sx_mod%hd1, hh, h_is_vh, jlo, jhi, .false.)
      if (s%bd_active) call stage_scalar_reset(g, b, s%gv, sx_mod%hbd1, hh, h_is_vh, jlo, jhi, .false.)
    else
      if (s%sed_active) then
        if (allocated(s%hsk)) then      ! 混合粒径と土石流の併用の粒径階ごとの土砂柱と台帳(§139)
          call stage_scalar_reset(g, b, s%gv, s%hs, hh, h_is_vh, jlo, jhi, .false.)
          call stage_solid_classes(g, b, s, s%hsk, hh, h_is_vh, jlo, jhi)
        else if (allocated(s%hsx)) then ! 混合粒径の粒径階 1 の台帳(§122)
          call stage_scalar_reset(g, b, s%gv, s%hs, hh, h_is_vh, jlo, jhi, .false., s%hsx)
        else
          call stage_scalar_reset(g, b, s%gv, s%hs, hh, h_is_vh, jlo, jhi, .false.)
        end if
      end if
      if (s%wq_active) call stage_scalar_reset(g, b, s%gv, s%cq, hh, h_is_vh, jlo, jhi, .true., s%cqx)
      if (s%salt_active) call stage_scalar_reset(g, b, s%gv, s%hss, hh, h_is_vh, jlo, jhi, .false., s%hssx)
      if (s%dw_active) call stage_scalar_reset(g, b, s%gv, s%hd, hh, h_is_vh, jlo, jhi, .false.)
      if (s%bd_active) call stage_scalar_reset(g, b, s%gv, s%hbd, hh, h_is_vh, jlo, jhi, .false.)
    end if
  end subroutine
end subroutine


!----------------------------------------------------------------------
! 土石流抵抗則の設定口(m_geomorph の init_debris が呼ぶ)
!   本モジュールの init より前に呼ばれる(m_main の初期化順序)。
!   検証は呼び出し側(init_debris)が済ませている
!----------------------------------------------------------------------
subroutine m_swflow_enc_set_debris(fres, tanphi, sgrav, vstop, cstar, cmin, d50, erest, &
                                   mu, xi, tauy, fcurv, immexp)
  integer, intent(in) :: fres
  real, intent(in) :: tanphi, sgrav, vstop
  real, intent(in) :: cstar             ! 河床の充填濃度 C* = 1−λ
  real, intent(in) :: cmin              ! 希薄側の濃度下限(f_dbres=2,3,4,5)
  real, intent(in) :: d50               ! 代表粒径 (m)(f_dbres=2)
  real, intent(in) :: erest             ! 粒子の反発係数 e(f_dbres=2)
  real, intent(in) :: mu                ! Voellmy 摩擦係数 μ(f_dbres=4)
  real, intent(in) :: xi                ! Voellmy 乱流係数 ξ (m/s²)(f_dbres=4)
  real, intent(in) :: tauy              ! 一定停止応力 τ_y (Pa)(f_dbres=5)
  integer, intent(in) :: fcurv          ! 曲率項の有無(f_dbcurv。§28.10)
  integer, intent(in) :: immexp         ! 掃流状集合流動の抵抗の (d_L/h) の指数(db_immexp。§28.18)
  call ensure_groups()                  ! swflow init より前に呼ばれる(dbr を確保)
  dbr%db_res = fres
  dbr%db_tanphi = tanphi
  dbr%db_sgrav = sgrav
  dbr%db_vstop = vstop
  dbr%db_cstar = cstar
  dbr%db_cmin = cmin
  dbr%db_d50v = d50
  ! 層流則第2項の係数 k_d・(σ/ρ)・(1−e²)(σ/ρ = s+1)
  dbr%db_kcol = db_kd * (sgrav + 1.0) * (1.0 - erest**2)
  dbr%db_mu = mu
  dbr%db_xi = xi
  dbr%db_tauy = tauy
  dbr%db_curv = fcurv
  dbr%db_immexp = immexp
end subroutine


!----------------------------------------------------------------------
! 浮遊砂の二次流の輸送の設定口(m_geomorph の init_suspend が呼ぶ。§182)
!   本モジュールの init より前に呼ばれる(m_main の初期化順序)。
!   検証は呼び出し側(init_suspend)が済ませている
!----------------------------------------------------------------------
subroutine m_swflow_enc_set_secflow(sec, ck, wf)
  type(t_secflow), intent(in) :: sec    ! 平衡二次流の係数(N*・|r| の上限・最小流速)
  real, intent(in) :: ck                ! 浮遊砂の鉛直拡散係数 ε = c_k κ u* h の c_k
  real, intent(in) :: wf                ! 浮遊砂の沈降速度 w_f (m/s)
  call ensure_groups()                  ! swflow init より前に呼ばれる(opt を確保)
  opt%sedsec = .true.
  opt%sec = sec
  opt%sec_ck = ck
  opt%sec_wf = wf
end subroutine


!----------------------------------------------------------------------
! ENCの終了
!----------------------------------------------------------------------
subroutine m_swflow_enc_dispose(p)
  type(t_sysparam), intent(in) :: p
  if (p%f_state_save > 0) call save_state(p, sx_mod)
  ! 時間中心のクーラン数の警告のまとめ(§166.8。数は全ランクで同じなので、ランク 0 が 1 度だけ書く)
  if (allocated(sx_mod)) then
    if (sx_mod%tc_ncn > 0 .and. is_root) then
      call par_warn("swflow_enc: f_time_center = 1: Courant number exceeded " // tc_ftoa(tc_cn_warn) // " in " &
                    // itoa(sx_mod%tc_ncn) // " steps (max " // tc_ftoa(sx_mod%tc_cnmax) &
                    // "); the time centering is unstable above about 0.5 (reduce dt)")
    end if
    ! 分散を抑えたステップのまとめ(§243)
    call disp_report(sx_mod%dsq)
    call disp_report(sx_mod%dss)
    if (allocated(sx_mod%dsd)) then
      block
        integer :: n
        do n = 1, size(sx_mod%dsd)
          call disp_report(sx_mod%dsd(n))
        end do
      end block
    end if
    ! 浮遊砂の持ち出しをセルの持ち分までに縮めた数(§265。帯ごとに違うので、あった全ランクが書く)
    if (sx_mod%nsrt > 0) then
      call par_warn("swflow_enc: the suspended sediment leaving a cell with the wave-induced or secondary-flow " &
                    // "transport was limited to what the cell holds in " // itoa(sx_mod%nsrt) // " cell-steps")
    end if
  end if
  call bc_dispose
  call del_enc_status(sx_mod)
  call breach_dispose
  call adv_dispose
  call diff_dispose
  call nh_dispose
  ! 変数群を既定値へ戻す(解放して確保し直す = 配列成分の解放と既定初期化)。
  ! 実体は残す: dispose の後に他モジュール(m_wq, m_record 等)が
  ! chn%have_width 等を読んでも安全で、再 initialize は起動直後と同じ
  ! 既定値から始まる(§71)
  deallocate(opt, nhp, dbr, chn, sct, geo, bcs)
  call ensure_groups()
  if (allocated(sx_mod)) deallocate(sx_mod)
  if (allocated(tx_mod)) deallocate(tx_mod)
  if (allocated(td_mod)) deallocate(td_mod)
  if (allocated(nh_mod)) deallocate(nh_mod)
end subroutine


!----------------------------------------------------------------------
! 変数群の実体を確保する(未確保のものだけ。既定値で初期化される)。
!   init の冒頭と、init より前に呼ばれる公開口(m_swflow_enc_set_debris・
!   m_swflow_enc_set_secflow)から呼ぶ。dispose は実体を残して既定値へ戻すので、2 回目以降は何もしない
!----------------------------------------------------------------------
subroutine ensure_groups()
  if (.not. allocated(opt)) allocate(opt)
  if (.not. allocated(nhp)) allocate(nhp)
  if (.not. allocated(dbr)) allocate(dbr)
  if (.not. allocated(chn)) allocate(chn)
  if (.not. allocated(sct)) allocate(sct)
  if (.not. allocated(geo)) allocate(geo)
  if (.not. allocated(bcs)) allocate(bcs)
end subroutine


!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

!----------------------------------------------------------------------
! 重み係数の初期化
!----------------------------------------------------------------------
subroutine init_weights(p, g)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g

  integer :: k
  real :: dr

  dr = sqrt(g%dx**2 + g%dy**2)

  forall(k=1:8) geo%din2(k) = din(k)**2
  forall(k=1:8) geo%djn2(k) = djn(k)**2
  forall(k=1:8) geo%r8x(k) = real(din(k)) / g%dx
  forall(k=1:8) geo%r8y(k) = real(djn(k)) / g%dy

  geo%w8dr(1:8) = [ dr, g%dy, dr, g%dx, g%dx, dr, g%dy, dr ]
  forall(k=1:8) geo%w8dr2(k) = geo%w8dr(k)**2

  ! k軸の単位ベクトルのx, y方向成分
  geo%n8x(1:8) = [ -g%dx/dr,  0.0,  g%dx/dr, -1.0, 1.0, -g%dx/dr, 0.0, g%dx/dr ]
  geo%n8y(1:8) = [ -g%dy/dr, -1.0, -g%dy/dr,  0.0, 0.0,  g%dy/dr, 1.0, g%dy/dr ]

  ! フラックスの通過幅の割合
  !   lpy, ldyはy軸に投影したLの長さのΔyに対する割合(x方向フラックスが通過)
  !   lpx, ldxはx軸に投影したLの長さのΔxに対する割合(y方向フラックスが通過)
  !   lpy, lpxは軸方向(法線エッジ)、ldy, ldxは斜め方向
  !   ここで lpx + (ldx * 2) = 1, lpy + (ldy * 2) = 1 である
  if (g%dy > g%dx) then
    geo%lpy = 1 - (g%dx / g%dy)**2 * opt%p_diagratio
    geo%ldy = opt%p_diagratio / 2 * (g%dx / g%dy)**2
    geo%lpx = 1 - opt%p_diagratio
    geo%ldx = opt%p_diagratio / 2
  else
    geo%lpy = 1 - opt%p_diagratio
    geo%ldy = opt%p_diagratio / 2
    geo%lpx = 1 - (g%dy / g%dx)**2 * opt%p_diagratio
    geo%ldx = opt%p_diagratio / 2 * (g%dy / g%dx)**2
  end if

  ! k軸方向フラックスの通過幅の割合
  !   l8yはy軸に投影したLの長さのΔyに対する割合(x方向フラックスが通過)
  !   l8xはx軸に投影したLの長さのΔxに対する割合(y方向フラックスが通過)
  geo%l8y(1:8) = [ geo%ldy, 0.0, geo%ldy, geo%lpy, geo%lpy, geo%ldy, 0.0, geo%ldy ]
  geo%l8x(1:8) = [ geo%ldx, geo%lpx, geo%ldx, 0.0, 0.0, geo%ldx, geo%lpx, geo%ldx ]

  ! 勾配モデルの重み係数
  geo%w8x(1:8) = [ geo%ldy, 0.0, geo%ldy, geo%lpy, geo%lpy, geo%ldy, 0.0, geo%ldy ]
  geo%w8y(1:8) = [ geo%ldx, geo%lpx, geo%ldx, 0.0, 0.0, geo%ldx, geo%lpx, geo%ldx ]


  ! k軸方向フラックスの通過幅
  forall(k=1:8) geo%l8(k) = sqrt((geo%l8y(k) * g%dy)**2 + (geo%l8x(k) * g%dx)**2)

  ! 通過幅ゼロのエッジは運動方程式の対象外(質量交換が常にゼロのまま
  ! 流速の積分だけが続くと、大きな段差のエッジで発散判定に掛かるため)
  forall(k=1:8) geo%skip8(k) = (geo%l8(k) <= 0)

  ! セル境界の流速・流量からセル中心の平均流速・平均流量の増分を計算するための係数
  !   セル中心から近傍に向かうフラックスuvをn8x, n8yで除して投影前のxとyの正の方向成分に戻す
  !   近傍の方向に応じた通過幅(辺長)をl8x, l8yで調整し、
  !   セルの左右(上下)の平均をとるために2で割る
  geo%w8mx(1:8) = [ 1/geo%n8x(1), 0.0, 1/geo%n8x(3), 1/geo%n8x(4), 1/geo%n8x(5), 1/geo%n8x(6), 0.0, 1/geo%n8x(8) ]
  geo%w8my(1:8) = [ 1/geo%n8y(1), 1/geo%n8y(2), 1/geo%n8y(3), 0.0, 0.0, 1/geo%n8y(6), 1/geo%n8y(7), 1/geo%n8y(8) ]
  forall(k=1:8) geo%w8mx(k) = geo%w8mx(k) * geo%l8y(k) / 2
  forall(k=1:8) geo%w8my(k) = geo%w8my(k) * geo%l8x(k) / 2

  ! セル境界での単位幅流量から中心セルの1時間ステップでの水位減少量を計算するための係数
  forall(k=1:8) geo%mn2dh(k) = (geo%l8(k) / (g%dx * g%dy)) * p%dt

  ! 両側の開口が塞がれたリンクの、通過幅の倍率の上限 − 1(build_channel_frw・build_fwd の振り替えと同じ: 軸は
  ! 自然幅 dy・dx、斜めは dx·dy/dr まで広がる)。幅のない斜めの辺(p_diagratio = 0)は 0
  geo%bcl(1:8) = 0.0
  do k = 1, 8
    if (geo%l8(k) <= 0.0) cycle
    if (din(k) == 0) then
      geo%bcl(k) = g%dx / geo%l8(k) - 1
    else if (djn(k) == 0) then
      geo%bcl(k) = g%dy / geo%l8(k) - 1
    else
      geo%bcl(k) = g%dx * g%dy / dr / geo%l8(k) - 1
    end if
  end do

end subroutine




!----------------------------------------------------------------------
! 状態変数の初期化と初期条件の設定
!----------------------------------------------------------------------
subroutine init_enc_status(p, g, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(out) :: sx

  real :: ue, ve, uve
  integer :: i, j, k, in, jn, ie, je

  ! メモリを確保する
  ! エッジ配列の j 範囲: セル j を挟むエッジは j-1 と j なので下限は jsh-1
  allocate(sx%uv(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
  allocate(sx%h1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  ! セルの流出の縮め率(過大な流出の抑制が有効なときだけ。§94)
  if (opt%f_exflux_reduction > 0) allocate(sx%rout(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  allocate(sx%mn1(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
  allocate(sx%mn(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
  ! 時間中心の作業配列と履歴(f_time_center = 1 のときだけ。§166)
  if (opt%f_time_center > 0) then
    allocate(sx%hx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(sx%taep(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
  end if
  ! 段波の先頭の人工粘性(f_bore_visc = 1 のときだけ。§283)と、時間中心と共有する 1 つ前のステップの水深
  if (opt%f_bore_visc > 0) allocate(sx%qbv(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (opt%f_time_center > 0 .or. opt%f_bore_visc > 0) then
    allocate(sx%hp(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  ! 浮遊砂の書き込みバッファ(sed_active は m_geomorph_init が設定済み。
  ! 初期化順序: geomorph init → swflow init)。正準状態 s%hs の複製で
  ! 初期化する(mn1 = mn と同じ流儀): init 末尾の complete は移流を
  ! 経ずにコミットするため、0 のままだと restore 済みの hs を消す
  ! (リスタート往復ビット一致で実検出したバグ)
  if (s%sed_active) then
    allocate(sx%hs1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    sx%hs1(:,:) = s%hs(:,:)
  end if
  ! 浮遊砂の二次流の輸送の速度(opt%sedsec は m_geomorph の init_suspend が設定済み。§182)
  if (opt%sedsec) then
    allocate(sx%sqx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(sx%sqy(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  ! 水と違う流束で運ぶ浮遊砂の、セルから出る流束の縮め率(s%wv_sed は m_geomorph_init が設定済み。§265)
  if (s%sed_active .and. (s%wv_sed .or. opt%sedsec)) then
    allocate(sx%srt(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  end if
  ! 水質の分散の係数(s%cq_dl は m_wq_init が設定済み。§243)。重みの和の上限 0.5 は、陽解法で濃度が周りの最大・
  ! 最小を超えない 1 の半分(移流の分と、負の重みのリンクで勾配を 2 倍まで使う分の余裕)。wq_diff の安定数の分だけ下げる
  if (s%wq_active .and. s%cq_dl > 0.0) then
    call disp_alloc(sx%dsq, s%cq_dl, s%cq_dt, &
                    0.5 * max(1.0 - s%cq_diff * sum(geo%mn2dh(1:8) / geo%w8dr(1:8)), 0.0), &
                    "water quality (wq_disp_l, wq_disp_t)")
  end if
  ! 浮遊砂の分散の係数(s%hs_dl は m_geomorph_init が設定済み。§255)
  if (s%sed_active .and. s%hs_dl > 0.0) then
    call disp_alloc(sx%dss, s%hs_dl, s%hs_dt, 0.5, "suspended sediment (susp_disp_l, susp_disp_t)")
  end if
  ! スカラーを運ぶ流量の組み替え(f_scalar_flux = 1。§255)。流れが運ぶ物質がなければ確保しない。斜めのリンクのある計算で
  ! 既定から 0 に変えたときは、横の混合が格子幅で増えることを書く(4 近傍の自動の 0 では書かない。§262)
  if (s%sed_active .or. s%wq_active .or. s%salt_active .or. s%dw_active .or. s%bd_active .or. s%df_active) then
    if (opt%f_scalar_flux > 0) then
      allocate(sx%mns(1:4, dcp%ish-1:dcp%ieh+1, dcp%jsh-1:dcp%jeh+1), source = 0.0)
      allocate(sx%sfw(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
      allocate(sx%sfk(dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0)
      call par_info("swflow_enc: f_scalar_flux = 1 (scalars are carried by the discharge rearranged to suppress the mixing " &
                    //"across the flow)")
    else if (opt%p_diagratio > 0.0) then
      call par_info("swflow_enc: f_scalar_flux = 0 (scalars are carried by the water discharge of the eight links, which " &
                    //"mixes them across the flow in proportion to the cell size; the default until 2026-12-28)")
    end if
  end if
  ! 粒径階ごとの土砂柱の書き込みバッファ(混合粒径と土石流の併用。s%hsk は m_geomorph_init が確保済み。
  ! hs1 と同じ理由で正準状態の複製で初期化。§139)
  if (allocated(s%hsk)) then
    allocate(sx%hsk1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:size(s%hsk, 3)), source = 0.0)
    sx%hsk1(:,:,:) = s%hsk(:,:,:)
  end if
  ! 輸送物質の書き込みバッファ(hs1 と同じ理由で正準状態の複製で初期化。§30)
  if (s%wq_active) then
    allocate(sx%cq1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    sx%cq1(:,:) = s%cq(:,:)
  end if
  ! 地表塩水層の書き込みバッファ(同上の理由で複製初期化。§47)
  if (s%salt_active) then
    allocate(sx%hss1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    sx%hss1(:,:) = s%hss(:,:)
  end if
  ! 流動流木の書き込みバッファ(同上の理由で複製初期化。§50)
  if (s%dw_active) then
    allocate(sx%hd1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    sx%hd1(:,:) = s%hd(:,:)
  end if
  ! 流動瓦礫の書き込みバッファ(同上。§63)
  if (s%bd_active) then
    allocate(sx%hbd1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    sx%hbd1(:,:) = s%hbd(:,:)
  end if
  ! 漂流物の書き込みバッファと、広がりの係数の表(s%df_* は m_drifters_init が設定済み。§267)。書き込みバッファは
  ! 運んだ直後に戻すので、複製で初期化しない
  if (s%df_active) then
    allocate(sx%dfn1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    call drift_tables(s, sx)
  end if
  ! 重力補正のセルの地盤の勾配(f_gravity_correction > 0 のみ。ステップごとに gravity_prepare が書く。§91)
  if (opt%f_gravity_correction > 0) then
    allocate(sx%gzx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(sx%gzy(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  ! 水面の勾配の項の g′ のセルの流動深の勾配(f_gravity_correction = 3 のみ。gravity_prepare が書く。§100)
  if (opt%f_gravity_correction >= 3) then
    allocate(sx%ghx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(sx%ghy(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if

  ! 流速の初期条件を設定する(uv)。前ステップ流量 mn1 も同時に uv·he で
  ! 整合させる(init 末尾の complete が mn1 → mn にコミットする)。
  !   mn = 0 のまま時間ループに入ると、初回ステップの適応 RK が
  !   「mn(前) = 0 かつ mn(新) ≠ 0 なら再計算」の規則で流速をもつエッジの
  !   ほぼ全部を再計算し、段内の仮水深更新(自エッジだけ新流量、他エッジは
  !   mn = 0)が両側セルに偽の水位差を作って、dt² に比例する 1 回限りの減速
  !   (dt = 0.1 s で 3.5%)を入れていた(test/diffusion で検出。§7)。
  !   初期流速が非零のケースだけが変わる(静止からの計算は mn1 = 0 のまま)。
  !   he は calc_kth_flux の最終段と同じ規則で評価する(init_edge_mn)。uv 自体は
  !   従来どおり(初期出力の u, v と移流項の読み値は不変)
  !$omp parallel do schedule(dynamic) private(i, j, k, in, jn, ie, je, ue, ve, uve) &
  !$omp   default(none) shared(dcp, g, s, geo, sx, p, opt, sct, chn)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      do k = 1, 4
        ! k近傍セルのインデックスを計算する
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) cycle
        ! k近傍セルとの境界フラックスのインデックスを計算する
        ie = i + die(k)
        je = j + dje(k)
        ! セル境界での流速を計算する(座標軸方向が正)
        ue = (s%u(i,j) + s%u(in,jn)) / 2
        ve = (s%v(i,j) + s%v(in,jn)) / 2
        ! セル境界流速の境界法線方向成分を計算する(中心から近傍方向が正)
        uve = ue * geo%n8x(k) + ve * geo%n8y(k)
        sx%uv(k,ie,je) = uve
        sx%mn1(k,ie,je) = init_edge_mn(p, s, i, j, k, in, jn, uve)   ! 前ステップ流量 mn1 = uv·he
      end do
    end do
  end do
  !$omp end parallel do

  ! 水深の初期条件を設定する(σ 有効時は continuous の seeding と同じく
  ! 矩形換算水深 vh。init 中の h1 の読み手は boundary_h のため池節
  ! (sdep=0 = 恒等単位)と complete(initial)のみ。§26)
  !$omp parallel do schedule(dynamic) private(i, j) &
  !$omp   default(none) shared(dcp, g, sct, sx, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (sct%have_sect) then
        sx%h1(i,j) = sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
      else
        sx%h1(i,j) = s%h(i,j)
      end if
    end do
  end do
  !$omp end parallel do

  if (p%f_state_restore > 0) then
    call restore_state(p, sx)
    ! 動的振り替えの表は保存状態から復元する(最終ステップの連続式が使った
    ! ステップ頭 h^n の表。これで u,v,m,n の再導出が保存時とビット一致する。
    ! §68.14)。表なしで保存された状態からの復元は復元した h から作る
    ! (再導出が最終桁で異なりうる旧挙動)
    if (chn%have_fwd .and. .not. chn%fwd_restored) then
      call build_fwd(p, g, s)
      call par_info("swflow_enc: dynamic opening table rebuilt from the restored h " &
                    //"(state saved without the table; u,v,m,n may differ in the last digit)")
    end if
    if (chn%have_cwd .and. .not. chn%cwd_restored) then
      call build_cwd(g, s)
      call par_info("swflow_enc: dynamic conveyance ratio rebuilt from the restored h " &
                    //"(state saved without it; u,v may differ in the last digit)")
    end if
    call restore_uvmn(p, g, s, sx)
  end if

  sx%initialized = .true.

end subroutine


!----------------------------------------------------------------------
! 初めの状態のエッジの単位幅流量 uv·he(中心 → 近傍が正。init_enc_status と、側方 Neumann の境界面の
! init_neumann_face が使う)
!   he は calc_kth_flux の最終段と同じ規則で評価する: 両側平均 → 上流側の頭打ち(cap_he_upwind・cap_he_slope)→
!   登る辺・乾燥セルへのエネルギー頭の頭打ち → 送り手が完全に乾いたエッジの零化 → σ の断面積換算 → 辺の通過率。
!   momentum が流速・流量を 0 にするエッジ(通過幅ゼロ・両側乾燥)は 0。規則を変えるときは calc_kth_flux と
!   同時に変えること
!----------------------------------------------------------------------
pure function init_edge_mn(p, s, i, j, k, in, jn, uve) result(mn)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j     ! 中心セルのインデックス
  integer, intent(in) :: k        ! 近傍セルの方位
  integer, intent(in) :: in, jn   ! 近傍セルのインデックス
  real, intent(in) :: uve         ! 辺の初めの流速(中心 → 近傍が正)
  real :: mn
  real :: hc, hn, he
  mn = 0.0
  hc = s%h(i,j)
  hn = s%h(in,jn)
  if (geo%skip8(k) .or. (hc < p%dd .and. hn < p%dd) .or. uve == 0.0) return
  he = (hc + hn) / 2
  if (opt%f_hcap_upwind == 3) then
    ! 3: 沈んだ斜面を下る辺でゆるめる頭打ち(§221。土石流が有効なら、流れの表面は z + h + hs)
    if (s%debris_active) then
      he = cap_he_slope(he, hc, hn, uve, uve, s%z(i,j) + max(s%hs(i,j), 0.0), &
                        s%z(in,jn) + max(s%hs(in,jn), 0.0), p%gg)
    else
      he = cap_he_slope(he, hc, hn, uve, uve, s%z(i,j), s%z(in,jn), p%gg)
    end if
  else if (opt%f_hcap_upwind > 0) then
    he = cap_he_upwind(he, hc, hn, uve)
  end if
  if (opt%f_dry_head_cap >= 3) then
    ! 3: 登る辺の頭打ち(§110.24。calc_kth_flux と同じ規則。初期状態には前ステップの流量がないので、
    ! 送り手へ入ってくる流れの速さは数えず、この辺の流速だけを使う。土石流が有効なら、水位は
    ! 流れの表面 z + h + hs)
    if (s%debris_active) then
      he = cap_he_climb(he, uve, hc + max(s%hs(i,j), 0.0), hn + max(s%hs(in,jn), 0.0), &
                        s%z(i,j), s%z(in,jn), p%gg, 0.0, 0.0)
    else
      he = cap_he_climb(he, uve, hc, hn, s%z(i,j), s%z(in,jn), p%gg, 0.0, 0.0)
    end if
  else if (opt%f_dry_head_cap > 0) then
    if (uve > 0.0 .and. hn < p%dd) then
      he = min(he, max(s%z(i,j) + hc + uve**2 / (2 * p%gg) - s%z(in,jn), 0.0))
    else if (uve < 0.0 .and. hc < p%dd) then
      he = min(he, max(s%z(in,jn) + hn + uve**2 / (2 * p%gg) - s%z(i,j), 0.0))
    else if (opt%f_dry_head_cap >= 2) then
      ! 濡れた受け手でも、その地盤が送り手の水位より高ければ頭打ち(§108。calc_kth_flux と同じ規則。
      ! 土石流が有効なら、水位は流れの表面 z + h + hs)
      if (s%debris_active) then
        he = cap_he_wet(he, uve, hc + max(s%hs(i,j), 0.0), hn + max(s%hs(in,jn), 0.0), &
                        s%z(i,j), s%z(in,jn), p%gg, &
                        cap_m2(i, j, k, s%gv(i,j)), cap_m2(in, jn, k, s%gv(in,jn)))
      else
        he = cap_he_wet(he, uve, hc, hn, s%z(i,j), s%z(in,jn), p%gg, &
                        cap_m2(i, j, k, s%gv(i,j)), cap_m2(in, jn, k, s%gv(in,jn)))
      end if
    end if
  end if
  if ((uve > 0.0 .and. hc <= 0.0) .or. (uve < 0.0 .and. hn <= 0.0)) he = 0.0
  if (sct%have_sect) then
    mn = uve * 0.5 * (sect_v(he, sct%sdep(i,j), sct%sfl(i,j)) + sect_v(he, sct%sdep(in,jn), sct%sfl(in,jn)))
  else
    mn = uve * he
  end if
  if (chn%have_gvw) mn = mn * gv_edge(s, i, j, in, jn)   ! 辺の通過率(§148)
end function


!----------------------------------------------------------------------
! 流れの向きに合わせた分散(§243)の作業配列の用意と、抑えたステップのまとめ
!----------------------------------------------------------------------
subroutine disp_alloc(ds, al, at, lim, what)
  type(t_disp), intent(inout) :: ds
  real, intent(in) :: al, at, lim
  character(len=*), intent(in) :: what
  ds%al = al
  ds%at = at
  ds%lim = lim
  ds%what = what
  allocate(ds%w(1:7, dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
end subroutine

! 漂流物の群の広がりの係数の表(§267): 係数 (df_disp, df_diff) の組が同じ群は 1 つの表を共用する。流れの向きによらない
! (等方)。重みの和の上限は、水質と同じく、一定の分 df_diff の安定数の分だけ下げる
subroutine drift_tables(s, sx)
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: ig, n, m
  integer :: rep(1:size(s%df_disp))           ! 表の、代表の群
  allocate(sx%kdsd(1:size(s%df_disp)), source = 0)
  n = 0
  do ig = 1, size(s%df_disp)
    if (s%df_disp(ig) <= 0.0) cycle
    do m = 1, n
      if (s%df_disp(rep(m)) == s%df_disp(ig) .and. s%df_diff(rep(m)) == s%df_diff(ig)) sx%kdsd(ig) = m
    end do
    if (sx%kdsd(ig) == 0) then
      n = n + 1
      rep(n) = ig
      sx%kdsd(ig) = n
    end if
  end do
  allocate(sx%dsd(1:n))
  do m = 1, n
    call disp_alloc(sx%dsd(m), s%df_disp(rep(m)), s%df_disp(rep(m)), &
                    0.5 * max(1.0 - s%df_diff(rep(m)) * sum(geo%mn2dh(1:8) / geo%w8dr(1:8)), 0.0), &
                    "drifters (df_disp = "//tc_ftoa(s%df_disp(rep(m)))//")")
  end do
end subroutine

! 数は帯ごとに違うので、抑えた全ランクが書く
subroutine disp_report(ds)
  type(t_disp), intent(in) :: ds
  if (ds%nst <= 0) return
  call par_warn("swflow_enc: the dispersion of " // trim(ds%what) // " was reduced to keep the explicit " &
                // "scheme stable in " // itoa(ds%nst) // " steps (stability number up to " &
                // tc_ftoa(ds%smax) // ", limit " // tc_ftoa(ds%lim) // "; reduce dt)")
end subroutine


!----------------------------------------------------------------------
! 状態変数の削除
!----------------------------------------------------------------------
subroutine del_enc_status(sx)
  type(t_enc_status), intent(inout) :: sx
  if (allocated(sx%uv)) deallocate(sx%uv)
  if (allocated(sx%mn)) deallocate(sx%mn)
  if (allocated(sx%mn1)) deallocate(sx%mn1)
  if (allocated(sx%h1)) deallocate(sx%h1)
  if (allocated(sx%hx)) deallocate(sx%hx)
  if (allocated(sx%hp)) deallocate(sx%hp)
  if (allocated(sx%taep)) deallocate(sx%taep)
  if (allocated(sx%rout)) deallocate(sx%rout)
  if (allocated(sx%hs1)) deallocate(sx%hs1)
  if (allocated(sx%hsk1)) deallocate(sx%hsk1)
  if (allocated(sx%cq1)) deallocate(sx%cq1)
  if (allocated(sx%hd1)) deallocate(sx%hd1)
  if (allocated(sx%hbd1)) deallocate(sx%hbd1)
  if (allocated(sx%dfn1)) deallocate(sx%dfn1)
  if (allocated(sx%dsd)) deallocate(sx%dsd)
  if (allocated(sx%kdsd)) deallocate(sx%kdsd)
  if (allocated(sx%sqx)) deallocate(sx%sqx)
  if (allocated(sx%sqy)) deallocate(sx%sqy)
  if (allocated(sx%srt)) deallocate(sx%srt)
  if (allocated(sx%dsq%w)) deallocate(sx%dsq%w)
  if (allocated(sx%dss%w)) deallocate(sx%dss%w)
  if (allocated(sx%mns)) deallocate(sx%mns)
  if (allocated(sx%sfw)) deallocate(sx%sfw)
  if (allocated(sx%sfk)) deallocate(sx%sfk)
  if (allocated(sx%gzx)) deallocate(sx%gzx)
  if (allocated(sx%gzy)) deallocate(sx%gzy)
  if (allocated(sx%ghx)) deallocate(sx%ghx)
  if (allocated(sx%ghy)) deallocate(sx%ghy)
end subroutine


!----------------------------------------------------------------------
! 
!----------------------------------------------------------------------
! (旧 prepare: mn0=mn の繰り越しコピーは mn1 方式への移行で不要になった。
!  時刻n+1の値のコミットは complete で行う)


!----------------------------------------------------------------------
! 時間中心(f_time_center = 1。developer.md §166)
!   ENC の時間積分は、圧力項と連続式を「新しい流速で水深を進める」組(前進・後退)で解く。この組は波の振幅を
!   保つが、移流項と連続式のエッジ水深をステップの頭(時刻 n)の値で入れるので、移流項と波の項の組み合わせは
!   時間 1 次精度で、流れの上の波・振幅の大きい波の振幅が時間刻みに比例して変わる(§165.5)。ここでは、その
!   2 つを半ステップ先(時刻 n + 1/2)の値にする。半ステップ先の値は、1 つ前のステップの値との外挿で作る:
!     移流項       A(n+1/2) = A(n) + (A(n) − A(n−1))/2   2 次の Adams–Bashforth(Durran 2010 の 2 章)
!     セルの水深   h(n+1/2) = h(n) + (h(n) − h(n−1))/2   下限 h(n)/2
!   - 移流項は、エッジごとの値 tx%tae(adv_prepare と adv_neumann が作った時刻 n の値)をその場で書き換え、
!     書き換える前の値を sx%taep に控える。外挿に上限は付けない(付けた形との比較は §166)。
!     移流項を計算しなかった辺(tae は 0 のまま)は外挿しない。「計算しなかった 0」と「計算した値が厳密に 0」
!     (静水、対称の中心で流れが反転するときなど)は値では区別できないので、片方だけが 0 の辺では、その時刻に
!     両側のセルが乾いていたか(adv_prepare・adv_neumann が移流項を計算しない条件のうち、時間で変わるのはこれだけ。
!     ほかはマスクと境界の種類で決まり、両方の時刻が 0 になる)を、今の水深 s%h と 1 つ前の水深 sx%hp で見て分ける
!     (tc_computed。側方 Neumann の境界面は、adv_neumann と同じ鏡像のセルで見る)。計算した 0 は 0 という値として
!     外挿する。値が 0 かどうかだけで分けると、計算した値が丸めで厳密に 0 になるかどうかで外挿の有無が入れ替わり、
!     丸めの大きさの違いが有限の差になる(§166.5)。最初のステップ(1 つ前の値がない)は、全部の辺を外挿しない。
!     内部の面と側方 Neumann の境界面を同じに扱うために、このランクが tae を書く格納位置(行 js-1..je。内部の面は
!     自帯のセルの k = 1..4、境界面は adv_neumann が書く面。どちらも毎ステップ 0 に戻してから書く)を、格納位置
!     ごとに 1 回ずつ走査する(セルと方位で走査すると、角の斜めの境界面を 2 回数える)。隣のランクと冗長に計算する
!     境界面(共有行)は、両ランクが同じ入力から同じ値を作るので、外挿した値も一致する(交換は要らない)。
!     隣のランクのセルが持つ内部の面(行 js-1 の成分 4、行 je の成分 1〜3)は、このランクが移流項を計算しない
!     (tae は 0 のままで、読まれない)ので、走査から外す。再開で読んだ taep は、その位置にも隣のランクの値を
!     持つ(全域の表を確保範囲に配るため)ので、0 に戻す。
!   - 水深は、ステップの頭のセルの水深 s%h(降雨・浸透などの湧き出しを含む)と、1 つ前のステップの頭の値 sx%hp
!     から sx%hx を作る。calc_kth_flux が、陽的オイラーの経路のエッジ水深(両側の平均と上流側の頭打ち)に使う。
!     下限 h(n)/2 は、ステップの終わりの水深が負にならないことから決まる(半ステップ先の水深は、今の水深の半分を
!     下回らない)。乾いたセル(h ≤ 0)は外挿しない。乾いた床へのエッジ水深の頭打ち(f_dry_head_cap)と 4 段の
!     再計算は、従来どおり時刻 n の水深と段ごとの仮の水深を使う。
!   - 水深は確保範囲の全行で作る。s%h はステップの頭のハロ交換の後の値で、sx%hp も 1 つ前のステップの同じ時点の
!     値なので、ハロ行の hx は隣のランクの値と一致する(交換は要らない)。移流項は sx%hp が 1 つ前の値のうちに
!     処理する(水深より先)。
!   - 時間刻みは一定であること(ENC は固定刻み)を使っている。
!----------------------------------------------------------------------
subroutine time_center(p, g, s, sx, tx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  type(t_enc_adv), intent(inout) :: tx
  integer :: i, j, k, jj, i1, i2
  real :: h, t, tp

  ! クーラン数の警告(§166.8): 時間中心が安定なクーラン数の上限は、線形解析で常流 0.6、フルード数 8 以上の射流
  ! 0.50〜0.52(§166.3)で、超えると従来の形よりずっと速く不安定になる。ステップの頭の領域最大クーラン数
  ! (m_state_calcstat が 1 つ前のステップの終わりに全ランクで集約した s%cnmax。画面の Cn_max と同じ値で、最初の
  ! ステップは初期状態の値)が tc_cn_warn を超えたステップを数え、最初に超えたときに 1 度、終了時
  ! (m_swflow_enc_dispose)に数と最大を知らせる。計算は変えない。s%cnmax は全ランクで同じ値なので、数も同じになる
  if (s%cnmax > tc_cn_warn) then
    if (sx%tc_ncn == 0 .and. is_root) then
      call par_warn("swflow_enc: f_time_center = 1: Courant number " // tc_ftoa(s%cnmax) // " exceeds " &
                    // tc_ftoa(tc_cn_warn) // " at t = " // tc_ftoa(s%t) // " s; the time centering is unstable " &
                    // "above about 0.5 (reduce dt)")
    end if
    sx%tc_ncn = sx%tc_ncn + 1
    sx%tc_cnmax = max(sx%tc_cnmax, s%cnmax)
  end if

  ! 移流項(格納位置の行 j = js-1..je。行 j の格納位置を持つのは、セルの行 j(k = 4 と、k = 5..8 の境界面)と
  ! 行 j + 1(k = 1..3)なので、列はその 2 行の計算対象範囲 g%wx を合わせた範囲に限る)。
  ! 1 つ前の値がない(最初のステップ、履歴のない保存状態から始めた直後)ときは、控えるだけで外挿しない
  !$omp parallel do schedule(static) private(i, j, k, jj, i1, i2, t, tp) &
  !$omp   default(none) shared(dcp, g, sx, tx, s)
  do j = dcp%js - 1, dcp%je
    i1 = dcp%ieh + 1
    i2 = dcp%ish - 2
    do jj = max(j, 1), min(j + 1, dcp%ny_g)
      if (g%wx(1,jj) > g%wx(2,jj)) cycle
      i1 = min(i1, g%wx(1,jj) - 1)
      i2 = max(i2, g%wx(2,jj))
    end do
    do i = max(i1, dcp%ish - 1), min(i2, dcp%ieh)
      do k = 1, 4
        ! 隣のランクのセルが持つ内部の面には触らない(同じ行の側方 Neumann の境界面は、両ランクが計算する)
        if ((j == dcp%js - 1 .and. k == 4) .or. (j == dcp%je .and. k <= 3)) then
          if (tc_interior(k, i, j)) then
            sx%taep(k,i,j) = 0.0
            cycle
          end if
        end if
        t = tx%tae(k,i,j)
        tp = sx%taep(k,i,j)
        sx%taep(k,i,j) = t
        if (.not. sx%tc_hist) cycle
        if (t /= 0.0 .and. tp /= 0.0) then
          tx%tae(k,i,j) = t + 0.5 * (t - tp)
        else if (t /= 0.0) then        ! 1 つ前の値だけが 0
          if (tc_computed(k, i, j, sx%hp)) tx%tae(k,i,j) = t + 0.5 * (t - tp)
        else if (tp /= 0.0) then       ! 今の値だけが 0
          if (tc_computed(k, i, j, s%h)) tx%tae(k,i,j) = t + 0.5 * (t - tp)
        end if
      end do
    end do
  end do
  !$omp end parallel do

  ! セルの水深
  if (sx%tc_hist) then
    !$omp parallel do schedule(static) private(i, j, h) &
    !$omp   default(none) shared(dcp, s, sx)
    do j = dcp%jsh, dcp%jeh
      do i = dcp%ish, dcp%ieh
        h = s%h(i,j)
        if (h > 0.0) then
          sx%hx(i,j) = max(h + 0.5 * (h - sx%hp(i,j)), 0.5 * h)
        else
          sx%hx(i,j) = h
        end if
        sx%hp(i,j) = h
      end do
    end do
    !$omp end parallel do
  else
    ! 1 つ前の値がない(最初のステップ、履歴のない保存状態から始めた直後): このステップは外挿しない
    sx%hx(:,:) = s%h(:,:)
    sx%hp(:,:) = s%h(:,:)
    sx%tc_hist = .true.
  end if

contains
  ! 格納位置 (kk, ie, je) の値が 0 のとき、それが「計算した値が 0」か(真)、「計算しなかった」か(偽)。
  ! 格納位置を持つセル c = (ie − die, je − dje) と、その kk 近傍 n が、水深 hh の時刻にどちらも乾いていた
  ! (adv_prepare・adv_neumann が移流項を計算しない条件 h_c < dd かつ h_n < dd)なら、計算しなかった。
  ! 側方 Neumann の境界面は c か n が枠外で、adv_neumann は枠外の側を鏡像のセル(辺の法線方向に枠内へ寄せた
  ! セル。bc_neumann_cell)で読むので、ここでも添字を枠内へ寄せて同じセルを読む(内部の面の添字は変わらない)。
  ! マスク・通過幅ゼロ・海セル・区間流入で計算しない辺は、両方の時刻が 0 なので、ここには来ない
  function tc_computed(kk, ie, je, hh) result(r)
    integer, intent(in) :: kk, ie, je
    real, intent(in) :: hh(dcp%ish:, dcp%jsh:)
    logical :: r
    integer :: ic, jc, in, jn
    r = .false.
    ic = ie - die(kk)
    jc = je - dje(kk)
    in = min(max(ic + din(kk), 1), dcp%nx_g)
    jn = min(max(jc + djn(kk), 1), dcp%ny_g)
    ic = min(max(ic, 1), dcp%nx_g)
    jc = min(max(jc, 1), dcp%ny_g)
    if (min(ic, in) < dcp%ish .or. max(ic, in) > dcp%ieh) return
    if (min(jc, jn) < dcp%jsh .or. max(jc, jn) > dcp%jeh) return
    if (g%x(ic,jc) <= 0 .or. g%x(in,jn) <= 0) return
    r = .not. (hh(ic,jc) < p%dd .and. hh(in,jn) < p%dd)
  end function

  ! 格納位置 (kk, ie, je) が内部の面か(格納位置を持つセル c と、その kk 近傍 n が、どちらも領域の枠の中)。
  ! 偽は、枠を横切る面(側方 Neumann なら境界面)か、面のない位置
  function tc_interior(kk, ie, je) result(r)
    integer, intent(in) :: kk, ie, je
    logical :: r
    integer :: ic, jc, in, jn
    ic = ie - die(kk)
    jc = je - dje(kk)
    in = ic + din(kk)
    jn = jc + djn(kk)
    r = (min(ic, in) >= 1 .and. max(ic, in) <= dcp%nx_g .and. min(jc, jn) >= 1 .and. max(jc, jn) <= dcp%ny_g)
  end function
end subroutine


!----------------------------------------------------------------------
! 時間中心の警告(time_center・m_swflow_enc_dispose。§166.8)の文に入れる実数: 小数 3 桁で、1 より小さい値にも
! 先頭の 0 を書く(m_util の rtoa は書かない)
!----------------------------------------------------------------------
pure function tc_ftoa(x) result(str)
  real, intent(in) :: x
  character(:), allocatable :: str
  character(len=32) :: buf
  write(buf, '(f20.3)') x
  str = trim(adjustl(buf))
end function


!----------------------------------------------------------------------
! 
!----------------------------------------------------------------------
subroutine momentum(p, g, s, sx, ierror)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(inout) :: ierror

  integer :: i, j, k
  logical :: have_exflux
  logical :: have_runge
  logical :: have_error
  integer :: n_exfluxes
  integer :: n_runge
  integer :: n_error

  ! 全ての有効セルにおいて対象セルと近傍セルとの間の流量流速を計算する
  ! 同時に水を移動させて対象セルと近傍セルの水深を更新する
  ! (ただし連続式をここで解くとスレッドセーフでない)
  n_exfluxes = 0
  n_runge = 0
  n_error = 0
  !$omp parallel do schedule(dynamic) private(i, j, k, have_exflux, have_runge, have_error) &
  !$omp reduction(+:n_exfluxes), reduction(+:n_runge), reduction(+:n_error) &
  !$omp   default(none) shared(dcp, g, p, s, sx)
  ! This loop should be an independ "omp parallel do"
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      do k = 1, 4
        ! 対象セルi,jとそのk近傍との境界における流量流速と水深の計算を実行
        call calc_kth_momentum(p, g, s, sx, i, j, k, have_exflux, have_runge, have_error)
        if (have_exflux) n_exfluxes = n_exfluxes + 1
        if (have_runge) n_runge = n_runge + 1
        if (have_error) n_error = n_error + 1
      end do
    end do
    ! OpenMPのからexitで抜けることはできない?
  end do
  !$omp end parallel do
  s%n_exfluxes = n_exfluxes
  s%n_runge = n_runge

  if (n_error > 0) then
    call par_info("swflow: solution diverged, velocity exceeded 250 m/s")
    call par_info(" review dt, roughness and boundary/input data")
    call par_info(" the run stops after this step")
    ierror = ierror + n_error
  end if

end subroutine


!----------------------------------------------------------------------
! 降伏の静止判定の前計算(db_res>=1。developer.md §28.16)
!   セルごとに流動面 η の勾配 (∂η/∂x, ∂η/∂y) を求める(η = z + h + hs、圧力項なしは z)。
!   辺の静止判定は、辺の法線方向の駆動(移流+重力。辺の差分)に、この勾配の両セル平均を
!   辺の接線へ射影した成分を合わせた駆動の大きさで降伏と比べる(Coulomb 降伏は駆動の
!   ベクトルの大きさに対する条件。法線成分だけで比べると、斜めの辺が止められて動き出しが
!   遅れ、その遅れが斜面の向きで変わる)。差分は濡れた(h + hs > dd)有効セルだけを使い、
!   両隣が濡れていれば中心差分、片方なら片側差分、なしなら 0(乾いたセルの地盤は流動面で
!   ないので使わない。谷壁の勾配が静止判定に入らないように。溶岩流の §51.4 と同じ)。
!   z, h, hs はステップ頭で幅 2 交換済みなので、js-1..je+1 の勾配が帯内で閉じて求まる
!   (辺の両セル平均が js-1 を読む。curv_prepare と同じ)
!----------------------------------------------------------------------
subroutine yield_prepare(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, j1, j2
  real :: rdx, rdy
  logical :: okw, oke, oks, okn

  rdx = 1.0 / g%dx
  rdy = 1.0 / g%dy
  j1 = max(dcp%js - 1, 1)
  j2 = min(dcp%je + 1, g%ny)
  !$omp parallel do schedule(dynamic) private(i, j, okw, oke, oks, okn) &
  !$omp   default(none) shared(j1, j2, g, dbr, rdx, rdy)
  do j = j1, j2
    do i = g%wx(1,j), g%wx(2,j)
      dbr%gsx(i,j) = 0.0
      dbr%gsy(i,j) = 0.0
      if (.not. wet(i, j)) cycle
      okw = wet(i-1, j)
      oke = wet(i+1, j)
      oks = wet(i, j-1)
      okn = wet(i, j+1)
      if (okw .and. oke) then
        dbr%gsx(i,j) = (eta(i+1, j) - eta(i-1, j)) * rdx / 2
      else if (oke) then
        dbr%gsx(i,j) = (eta(i+1, j) - eta(i, j)) * rdx
      else if (okw) then
        dbr%gsx(i,j) = (eta(i, j) - eta(i-1, j)) * rdx
      end if
      if (oks .and. okn) then
        dbr%gsy(i,j) = (eta(i, j+1) - eta(i, j-1)) * rdy / 2
      else if (okn) then
        dbr%gsy(i,j) = (eta(i, j+1) - eta(i, j)) * rdy
      else if (oks) then
        dbr%gsy(i,j) = (eta(i, j) - eta(i, j-1)) * rdy
      end if
    end do
  end do
  !$omp end parallel do

contains

  ! 濡れた有効セルか(領域内・海域でない・h + hs > dd)。x は番兵付き (0:nx+1, 0:ny+1)、
  ! sw は (1:nx, 1:ny) 確保なので x で先に弾く(Fortran の .and. は短絡評価を保証しない)
  pure logical function wet(ii, jj)
    integer, intent(in) :: ii, jj
    wet = .false.
    if (g%x(ii,jj) <= 0) return
    if (g%sw(ii,jj) > 0) return
    wet = s%h(ii,jj) + max(s%hs(ii,jj), 0.0) > p%dd
  end function

  ! 流動面(辺の重力・圧力項と同じ定義。圧力項なしは地盤だけ)
  pure real function eta(ii, jj)
    integer, intent(in) :: ii, jj
    if (opt%f_pressure_term > 0) then
      eta = s%z(ii,jj) + s%h(ii,jj) + max(s%hs(ii,jj), 0.0)
    else
      eta = s%z(ii,jj)
    end if
  end function

end subroutine


!----------------------------------------------------------------------
! 重力補正の前計算(f_gravity_correction > 0。developer.md §91)
!   セルごとに地盤 z の勾配 (∂z/∂x, ∂z/∂y) を、軸方向の両隣との差の minmod で求める
!   (両隣が有効セルなら符号が同じときだけ小さい方、違えば 0。片側だけなら片側差分、
!   なしなら 0)。平面では厳密で、谷底と谷壁・堤の肩のような折れでは緩い側を取るので、
!   谷壁の勾配が谷底のセルに入らない(中心差分だと、粗い格子の谷底の有効重力が谷壁の
!   勾配で大きく下がる)。correct_ge が辺の接線成分に使う。海域セルの地盤も含める
!   (水底は連続)。z はステップ頭で幅 2 交換済みなので、js-1..je+1 の勾配が帯内で
!   閉じて求まる(辺の両セル平均が js-1・je+1 を読む。yield_prepare と同じ)
!----------------------------------------------------------------------
subroutine gravity_prepare(g, s, sx)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j, j1, j2

  j1 = max(dcp%js - 1, 1)
  j2 = min(dcp%je + 1, g%ny)
  !$omp parallel do schedule(dynamic) private(i, j) &
  !$omp   default(none) shared(j1, j2, g, sx, s)
  do j = j1, j2
    do i = g%wx(1,j), g%wx(2,j)
      sx%gzx(i,j) = 0.0
      sx%gzy(i,j) = 0.0
      if (g%x(i,j) <= 0) cycle
      sx%gzx(i,j) = zdiff_minmod(g, s, i, j, 1, 0) / g%dx
      sx%gzy(i,j) = zdiff_minmod(g, s, i, j, 0, 1) / g%dy
    end do
  end do
  !$omp end parallel do

  ! 水面の勾配の項の g′ のセルの流動深の勾配(f_gravity_correction = 3 のみ。§100)。h(と hs)は
  ! ステップの頭でハロ交換済みなので、js−1..je+1 行の minmod が帯の外の 1 行まで読める
  if (allocated(sx%ghx)) then
    !$omp parallel do schedule(dynamic) private(i, j) &
    !$omp   default(none) shared(j1, j2, g, sx, s)
    do j = j1, j2
      do i = g%wx(1,j), g%wx(2,j)
        sx%ghx(i,j) = 0.0
        sx%ghy(i,j) = 0.0
        if (g%x(i,j) <= 0) cycle
        sx%ghx(i,j) = hdiff_minmod(g, s, i, j, 1, 0) / g%dx
        sx%ghy(i,j) = hdiff_minmod(g, s, i, j, 0, 1) / g%dy
      end do
    end do
    !$omp end parallel do
  end if
end subroutine


!----------------------------------------------------------------------
! 軸方向の流動深の差の minmod(f_gravity_correction = 3 の g′。§100)。流動深は水深 h、土石流が
! 有効なら + max(hs, 0)(水面 = z + h + hs と同じ)。差の取り方と無効セルの扱いは zdiff_minmod と
! 同じ(minmod は奇関数なので、水面が水平なら −zdiff_minmod、水深が一様なら 0 になる)
!----------------------------------------------------------------------
pure function hdiff_minmod(g, s, i, j, di, dj) result(d)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, di, dj
  real :: d
  real :: dp, dm, hc
  logical :: okp, okm

  okp = g%x(i+di, j+dj) > 0
  okm = g%x(i-di, j-dj) > 0
  dp = 0.0
  dm = 0.0
  hc = flowdepth(s, i, j)
  if (okp) dp = flowdepth(s, i+di, j+dj) - hc
  if (okm) dm = hc - flowdepth(s, i-di, j-dj)
  if (okp .and. okm) then
    if (dp * dm <= 0.0) then
      d = 0.0
    else if (abs(dp) < abs(dm)) then
      d = dp
    else
      d = dm
    end if
  else if (okp) then
    d = dp
  else if (okm) then
    d = dm
  else
    d = 0.0
  end if
end function


!----------------------------------------------------------------------
! 水面の勾配の項の流動深(f_gravity_correction = 3。§100): 水深 h、土石流が有効なら + max(hs, 0)
! (calc_kth_flux の圧力項の水面 z + h + hs と同じ)
!----------------------------------------------------------------------
pure function flowdepth(s, ii, jj) result(hf)
  type(t_state), intent(in) :: s
  integer, intent(in) :: ii, jj
  real :: hf
  hf = s%h(ii,jj)
  if (s%debris_active) hf = hf + max(s%hs(ii,jj), 0.0)
end function


!----------------------------------------------------------------------
! 水面の勾配の項の重力の補正(f_gravity_correction = 3。developer.md §100)
!   calc_kth_flux は水面の勾配の項(地盤の勾配・水深の勾配・土砂柱)に有効重力
!   g_e = g/(1 + |∇b|²)(correct_ge)を掛ける。3 ではこれを Yuan ら (2016) の式 42 の水の場合
!   (底面の摩擦角の項なし)
!     g′ = g cos²θ / (1 + cos²θ ∇h·∇b) = g / (1 + |∇b|² + ∇b·∇h)
!   に置き換える。水深が一様(∇h = 0)なら g_e と同じ、水面が水平(∇h = −∇b)なら g に戻る(急な
!   湖岸の上の深い水の波速が √(gh) になる。案 D)。一様な流れのまわりでは、下り向きの水深の勾配の
!   係数が薄層の式の g cos⁴θ、斜面を横切る向きが g cos²θ になる(案 E)。置き換えは、時刻 n の水面の
!   差に対する差の力 −(g′ − g_e) g_v (η_n − η_c)/Δs を、移流項・拡散項と同じく辺の外力として
!   calc_kth_momentum が足す形にする(ルンゲクッタの段の間の水深の変化には g_e が掛かる。独自の
!   簡略化。この形は、reference が -Ofast のビルドの値だったときに、calc_kth_flux の文に手を入れると
!   既存の reference の最終桁がずれたので選んだ。既定のビルドの reference(§169)では、
!   この理由はもう当たらない。g′ を calc_kth_flux の中で掛ける形に移すと、段の間の水深の変化にも
!   g′ が掛かり、結果が変わる。§171.4)。
!   勾配の法線成分は辺の差分(地盤は correct_ge と同じ)、接線成分は両セルの minmod の勾配の平均
!   (地盤は gzx・gzy、流動深は ghx・ghy)。∇b·∇h を [−|∇b|², |∇b|²] に制限する(独自の簡略化。
!   上限で g′ ≥ g/(1 + 2|∇b|²)、下限で g′ ≤ g。Yuan らは経験的な減衰係数を使う)。g_e の値と式の順は
!   correct_ge と同じ(流速の下限 p%vv > 0 なので correct_ge は常に補正を返す)
!----------------------------------------------------------------------
function gp_edge(p, s, sx, i, j, k, in, jn) result(ta_e)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  integer, intent(in) :: i, j, k, in, jn
  real :: ta_e
  real :: szn, szt, shn, sht, b2, pb, gec, gpe, gve, hc, hn

  szn = (s%z(in,jn) - s%z(i,j)) / geo%w8dr(k)
  szt = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8y(k) - (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8x(k)) / 2
  hc = flowdepth(s, i, j)
  hn = flowdepth(s, in, jn)
  shn = (hn - hc) / geo%w8dr(k)
  sht = ((sx%ghx(i,j) + sx%ghx(in,jn)) * geo%n8y(k) - (sx%ghy(i,j) + sx%ghy(in,jn)) * geo%n8x(k)) / 2
  b2 = szn**2 + szt**2
  pb = max(-b2, min(b2, szn * shn + szt * sht))
  gec = p%gg / (1.0 + szn**2 + szt**2)
  gpe = p%gg / (1.0 + b2 + pb)
  gve = (s%gv(i,j) + s%gv(in,jn)) / 2
  ta_e = -(gpe - gec) * (s%z(in,jn) + hn - s%z(i,j) - hc) / geo%w8dr(k) * gve
end function


!----------------------------------------------------------------------
! 辺の g′/g_e(f_gravity_correction = 3。developer.md §100)。gp_edge と同じ勾配の組み立てと制限で、
! (1 + |∇b|²)/(1 + |∇b|² + ∇b·∇h)。混合体流動の降伏の垂直応力と停止判定の接線方向の駆動に掛ける
!----------------------------------------------------------------------
function gp_ratio(s, sx, i, j, k, in, jn) result(r)
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  integer, intent(in) :: i, j, k, in, jn
  real :: r
  real :: szn, szt, shn, sht, b2, pb, hc, hn

  szn = (s%z(in,jn) - s%z(i,j)) / geo%w8dr(k)
  szt = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8y(k) - (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8x(k)) / 2
  hc = flowdepth(s, i, j)
  hn = flowdepth(s, in, jn)
  shn = (hn - hc) / geo%w8dr(k)
  sht = ((sx%ghx(i,j) + sx%ghx(in,jn)) * geo%n8y(k) - (sx%ghy(i,j) + sx%ghy(in,jn)) * geo%n8x(k)) / 2
  b2 = szn**2 + szt**2
  pb = max(-b2, min(b2, szn * shn + szt * sht))
  r = (1.0 + b2) / (1.0 + b2 + pb)
end function


!----------------------------------------------------------------------
! 軸方向の地盤の差の minmod(+側の差 z(+) − z と −側の差 z − z(−))。両側が有効セル
! (x > 0)なら符号が同じときだけ絶対値の小さい方、違えば(折れの頂部・底部)0。片側
! だけ有効ならその差、どちらもなければ 0。x は番兵付き (0:nx+1, 0:ny+1) なので、z は
! 有効と分かった近傍だけ読む(Fortran の .and. は短絡評価を保証しない)。
! 重力補正のセルの勾配(gravity_prepare)と、土石流による岩盤侵食の有効重力(m_geomorph_debris
! の calc_debris)が共用する(有効重力の定義を運動方程式と揃える。developer.md §91)
!----------------------------------------------------------------------
pure function zdiff_minmod(g, s, i, j, di, dj) result(d)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, di, dj
  real :: d
  real :: dp, dm
  logical :: okp, okm

  okp = g%x(i+di, j+dj) > 0
  okm = g%x(i-di, j-dj) > 0
  dp = 0.0
  dm = 0.0
  if (okp) dp = s%z(i+di, j+dj) - s%z(i,j)
  if (okm) dm = s%z(i,j) - s%z(i-di, j-dj)
  if (okp .and. okm) then
    if (dp * dm <= 0.0) then
      d = 0.0
    else if (abs(dp) < abs(dm)) then
      d = dp
    else
      d = dm
    end if
  else if (okp) then
    d = dp
  else if (okm) then
    d = dm
  else
    d = 0.0
  end if
end function


!----------------------------------------------------------------------
! 斜面に沿う底面せん断(f_gravity_correction = 2。developer.md §93)
!   slope_shear_on: 有効かどうか(swflow_enc の設定。ENC 以外の格子では偽)
!   slope_shear_factor: 流砂・侵食の無次元掃流力 τ* = n² |V|²/(s d h^{1/3})(水平流速・鉛直の
!     水深のマニング閉じ)を、斜面に沿う速さ |V_s|² = |V|² (1 + (V̂·∇z)²) と地盤に直角な水深
!     h cos θ で評価した値に直す倍率 (1 + (V̂·∇z)²)(1 + |∇z|²)^{1/6} を返す(底面せん断
!     τ_b = ρ g n² |V_s|²/h_n^{1/3}。運動方程式の摩擦 slope_fric_factor と同じ底面せん断)。
!     ∇z はセルの地盤の勾配で、流れのステップ頭に gravity_prepare が時刻 n の z から求めた minmod の
!     勾配(sx_mod%gzx・gzy。摩擦の倍率と同じ場の勾配)を読む。地形変化のプロセスはセルごとに z を
!     その場で更新するループの中で倍率を求めるので、ここで z の近傍を差分すると、ほかのスレッドが
!     更新中の z を読む競合と、ループの順序への依存が起きる(2026-11-05 に wfsed の再開の検定で検出。
!     §93)。gzx・gzy は js−1..je+1 行を持ち、f_gravity_correction > 0 で確保される。V̂ はセルの
!     流速 (u, v) の向き。流速 0 では (1 + |∇z|²)^{1/6}(せん断が 0 なので値は効かない)
!   slope_shear_factor_e: 辺(両セル)の倍率の平均(辺の τ* は両セルの平均の速さ・水深で求めるため)
!----------------------------------------------------------------------
logical function slope_shear_on()
  slope_shear_on = .false.
  if (allocated(opt)) slope_shear_on = (opt%f_gravity_correction >= 2)
end function

pure function slope_shear_factor(g, s, i, j) result(f)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real :: f
  real :: gx, gy, vv2, gv2
  if (g%initialized) continue   ! 引数未使用の警告を抑制(呼び出し側の形を保つ)
  gx = sx_mod%gzx(i,j)
  gy = sx_mod%gzy(i,j)
  vv2 = s%u(i,j)**2 + s%v(i,j)**2
  gv2 = 0.0
  if (vv2 > 0.0) gv2 = (s%u(i,j) * gx + s%v(i,j) * gy)**2 / vv2
  f = (1.0 + gv2) * (1.0 + gx**2 + gy**2)**(1.0 / 6.0)
end function

pure function slope_shear_factor_e(g, s, i, j, in, jn) result(f)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, in, jn
  real :: f
  f = (slope_shear_factor(g, s, i, j) + slope_shear_factor(g, s, in, jn)) / 2
end function


!----------------------------------------------------------------------
! 曲率項の前計算(f_dbcurv=1。developer.md §28.10)
!   セルごとに a_c = (u²z_xx + 2uv z_xy + v²z_yy)/√(1+z_x²+z_y²) を求める。
!   これは地表面の流向法線曲率 κ_n と表面速度 V_s の積 V_s²κ_n を、水平
!   投影の流速 (u, v) と z の Hessian で書いたもの(z のグラフ曲面に対して
!   厳密。1次元では u²z''/√(1+z'²) = V_s²κ)。
!   ステンシルは 3×3(中心差分)。領域外・海域(x<=0, sw>0)を含む差分は
!   その項を 0 とする(壁沿いのセルは壁法線方向の曲率を持たない扱い)。
!   z, u, v はステップ頭で幅2交換済みなので js-1..je+1 の a_c が帯内で
!   閉じて求まる(辺の両セル平均が js-1, je+1 を読む)
!----------------------------------------------------------------------
subroutine curv_prepare(g, s)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, j1, j2
  real :: zc, zxx, zyy, zxy, zx, zy
  real :: rdx, rdy
  logical :: okw, oke, oks, okn

  rdx = 1.0 / g%dx
  rdy = 1.0 / g%dy
  j1 = max(dcp%js - 1, 1)
  j2 = min(dcp%je + 1, g%ny)
  !$omp parallel do schedule(dynamic) private(i, j, zc, zxx, zyy, zxy, zx, zy, okw, oke, oks, okn) &
  !$omp   default(none) shared(j1, j2, g, dbr, s, rdx, rdy)
  do j = j1, j2
    do i = g%wx(1,j), g%wx(2,j)   ! 窓外は valid が偽: acv は確保時の 0 のまま(§79)
      dbr%acv(i,j) = 0.0
      if (.not. valid(i, j)) cycle
      if (s%vv(i,j) <= 0.0) cycle
      zc = s%z(i,j)
      okw = valid(i-1, j)
      oke = valid(i+1, j)
      oks = valid(i, j-1)
      okn = valid(i, j+1)
      zxx = 0.0; zyy = 0.0; zxy = 0.0; zx = 0.0; zy = 0.0
      if (okw .and. oke) then
        zxx = (s%z(i+1,j) - 2 * zc + s%z(i-1,j)) * rdx * rdx
        zx = (s%z(i+1,j) - s%z(i-1,j)) * rdx / 2
      end if
      if (oks .and. okn) then
        zyy = (s%z(i,j+1) - 2 * zc + s%z(i,j-1)) * rdy * rdy
        zy = (s%z(i,j+1) - s%z(i,j-1)) * rdy / 2
      end if
      if (okw .and. oke .and. oks .and. okn) then
        if (valid(i+1, j+1) .and. valid(i+1, j-1) .and. valid(i-1, j+1) .and. valid(i-1, j-1)) then
          zxy = (s%z(i+1,j+1) - s%z(i+1,j-1) - s%z(i-1,j+1) + s%z(i-1,j-1)) * rdx * rdy / 4
        end if
      end if
      dbr%acv(i,j) = (s%u(i,j)**2 * zxx + 2 * s%u(i,j) * s%v(i,j) * zxy + s%v(i,j)**2 * zyy) &
                 / sqrt(1.0 + zx**2 + zy**2)
    end do
  end do
  !$omp end parallel do

contains

  ! 計算対象セルか(領域内かつ海域でない)。x は番兵付き (0:nx+1, 0:ny+1)、
  ! sw は (1:nx, 1:ny) 確保なので x で先に弾く(Fortran の .and. は短絡
  ! 評価を保証しない)
  pure logical function valid(ii, jj)
    integer, intent(in) :: ii, jj
    valid = .false.
    if (g%x(ii,jj) <= 0) return
    valid = g%sw(ii,jj) <= 0
  end function

end subroutine


!----------------------------------------------------------------------
!
!----------------------------------------------------------------------
subroutine calc_kth_momentum(p, g, s, sx, i, j, k, have_exflux, have_runge, have_error)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: i, j
  integer, intent(in) :: k
  logical, intent(out) :: have_exflux
  logical, intent(out) :: have_runge
  logical, intent(out) :: have_error

  integer :: in, jn
  integer :: ie, je
  real :: uve, mne
  real :: uve1, mne1
  real :: hee                     ! 面流束に使ったエッジ水深(calc_kth_flux が返す)
  real :: tae
  real :: dh
  real :: dhc, dhn
  real :: cor
  real :: maglim, maglim_inv
  logical :: wall                 ! 堤防壁エッジ(bank_wall が上書きする)
  integer :: pwk                  ! 水田の区画の畦畔・落水口のエッジの種類(pwall_kind。0 = なし)
  real :: pwz                     ! その天端標高
  integer :: iw, jw               ! 乾いた床へ進む前縁のエッジの、濡れた側のセル(f_front_velocity = 1)
  real :: sgw                     ! その向き(1: 中心セルが濡れた側、−1: 近傍セルが濡れた側)
  real :: wf                      ! 濡れた側のセルの流速の、辺の向きへの射影

  ! この文はこの場所になければならない
  have_exflux = .false.
  have_runge = .false.
  have_error = .false.

  ! k近傍セルのインデックスを計算する
  !   領域外との遮断は x 番兵(x=0。確保 0:nx+1)が一手に担う。
  !   エッジ配列は (0:nx) 確保のため枠上セルのエッジ添字も範囲内で、
  !   枠の添字ガードは不要(境界面の定義は docs/boundary_plan.md §4.3)
  in = i + din(k)
  jn = j + djn(k)
  if (g%x(in,jn) <= 0) return

  ! k近傍セルとの境界フラックスのインデックスを計算する
  ie = i + die(k)
  je = j + dje(k)

  ! 通過幅ゼロのエッジ(p_diagratio=0 の対角等)は流量流速ゼロ
  if (geo%skip8(k)) then
    sx%uv(k,ie,je) = 0
    sx%mn1(k,ie,je) = 0
    return
  end if
  ! 閉じた斜めの辺(壁のある川を角でまたぐ陸どうしの辺。f_wall_length = 1。§203)も同じ
  if (chn%have_wclose) then
    if (chn%frw(k,ie,je) <= 0.0) then
      sx%uv(k,ie,je) = 0
      sx%mn1(k,ie,je) = 0
      return
    end if
  end if
  ! 壁の角を切るので閉じた斜めの辺(角の規則の重み c = 1。§232)も同じ。通過幅が 0 でも流速を解き続けると、水位差で加速し
  ! 続けた流速を、隣の辺の移流項が読んで壊れる(§231.11)
  if (opt%fwd_corner .and. (k == 1 .or. k == 3)) then
    if (chn%crn((k + 1) / 2,ie,je) >= 1.0) then
      sx%uv(k,ie,je) = 0
      sx%mn1(k,ie,je) = 0
      return
    end if
  end if

  ! 移動限界水深未満の場合は流量ゼロ(ddを大きくすると過大流出が増える)
  if (s%h(i,j) < p%dd .and. s%h(in,jn) < p%dd) then
    sx%uv(k,ie,je) = 0
    sx%mn1(k,ie,je) = 0
    return
  end if

  ! セル境界の流速をセットする(前ステップ値=無印から読む)
  uve = sx%uv(k,ie,je)
  mne = sx%mn(k,ie,je)

  ! セル境界の移流項をセットする
  !   f_channel_advection=0 のときは河道セルを含むエッジで移流を落とす
  !   (サブグリッド幅の強い不均質下での安定化オプション。§18)
  if (opt%f_advection_term > 0) then
    tae = adv_edge(s, sx, i, j, k, in, jn, ie, je)
    if (chn%adv_drop_rw) then
      if (g%rw(i,j) > 0 .or. g%rw(in,jn) > 0) tae = 0
    end if
    ! 乾いた床へ進む前縁のエッジ(片側のセルだけ dd 未満。f_front_velocity = 1。§194): 前ステップのエッジ流速と
    !   移流項の代わりに、濡れた側のセルの流速(時刻 n。ステップの頭に幅 2 で交換済み)を辺の向きへ射影した値 wf
    !   から始め、圧力・摩擦などの項だけで更新する。運動量保存形の移流は、前縁のエッジの検査体積へ入る流束の
    !   一部を、それ自身が前縁にある連結から取るので、斜めのエッジは前縁で軸のエッジの半分ほどしか加速しない
    !   (§194.1)。濡れた側のセルの流速は、前縁へ運ばれてくる水の速さの近似(ENCflow 独自の簡略化)。
    !   置き換えるのは、濡れた側のセルの水が乾いた所へ進んでいるときだけ: (a) wf が乾いた側へ向かい、(b) 前
    !   ステップのエッジ流速がそれより遅く、(c) 濡れた側のセルの流れが向かう先の隣が乾いた計算セル。(a)(b) が
    !   ないと、常に空の水位規定セルへの流出を毎ステップ池の端のセルの流速に戻して絞り(§194.7)、(c) がないと、
    !   河道に沿う流れの岸へ向かう斜めのエッジへの射影が、水位より高い乾いた岸へ水を乗せる(§194.8・§194.9)
    if (opt%f_front_velocity > 0) then
      if ((s%h(i,j) < p%dd) .neqv. (s%h(in,jn) < p%dd)) then
        if (s%h(i,j) >= p%dd) then
          sgw = 1.0                ! 濡れた側が中心セル(辺の正の向きが乾いた側)
          iw = i
          jw = j
        else
          sgw = -1.0
          iw = in
          jw = jn
        end if
        wf = s%u(iw,jw) * geo%n8x(k) + s%v(iw,jw) * geo%n8y(k)
        if (sgw * wf > 0 .and. sgw * uve < sgw * wf) then
          if (flow_target_dry(p, g, s, iw, jw)) then
            uve = wf
            tae = 0
          end if
        end if
      end if
    end if
  else
    tae = 0
  end if

  ! セル境界の拡散項を加算する(移流項と独立な重ね合わせ)
  if (opt%have_diff) tae = tae + diff_edge(i, j, k, in, jn)
  ! 段波の先頭だけに働く人工粘性を加算する(f_bore_visc = 1。§283)
  if (opt%f_bore_visc > 0) tae = tae + bore_edge(p, s, sx, i, j, k, in, jn)
  ! 水面の勾配の項の重力の補正 −(g′ − g_e) g_v ∂η/∂n を加算する(f_gravity_correction = 3。§100)
  if (opt%have_gp) tae = tae + gp_edge(p, s, sx, i, j, k, in, jn)

  ! 中心セルi,jからk近傍セルin,jnへの流速uv1と単位幅流量mn1を計算する
  call calc_kth_flux(p, g, s, sx, uve, tae, i, j, k, in, jn, 0, uve1, mne1, hee)

  ! 適応的ルンゲクッタ
  !   流量が maglim 倍を超える、1/maglim を下回る、逆方向に変わるエッジをルンゲクッタで再計算(f_adaptive_runge = 1)
  !   堤防壁エッジは bank_wall が結果を上書きするため判定しない(前ステップ値
  !   が堰流量なので毎ステップ閾値超になり、RK の再計算が無駄になるうえ
  !   Runge 列が壁エッジ数で埋まる。§68.29 原因 2)
  maglim = opt%p_adprunge_thresh
  maglim_inv = 1.0 / maglim
  wall = .false.
  if (chn%have_bank) wall = bank_edge(g, s, i, j, in, jn)
  ! 水田の区画の畦畔・落水口のエッジ(表現 B。pwall_apply が上書きする)も同じ理由で判定しない。
  ! 堤防の壁と重なるエッジは bank_wall が天端の大きい方で扱う(§127.8)
  pwk = 0
  if (chn%have_pwall .and. .not. wall) then
    pwk = pwall_kind(g, i, j, k, in, jn, pwz)
    wall = pwk > 0
  end if
  if (opt%f_adaptive_runge > 0 .and. .not. wall) then
    if ((mne >= 0 .and. (mne1 > mne * maglim .or. mne1 < mne * maglim_inv)) .or. &
        (mne < 0  .and. (mne1 < mne * maglim .or. mne1 > mne * maglim_inv))) then
      have_runge = .true.
      call calc_kth_flux(p, g, s, sx, uve, tae, i, j, k, in, jn, 1, uve1, mne1, hee)
    end if
  end if

  ! 区間流入の内側へ向かうエッジの流速のエネルギー上限(f_inflow_edge = 2。§68.40 の改定 2)
  if (bcs%have_inflow .and. opt%f_inflow_edge == 2) then
    if (bc_inflow_inward(i, j, in, jn)) call inflow_energy_cap
  end if

  ! 発散チェック
  if (abs(uve1) > 250.) then
    have_error = .true.
  end if

  ! 河口から海への段落ち強制
  if (opt%f_rivermouth_drop > 0) call rivermouth_drop(p, g, s, i, j, in, jn, uve1, mne1)

  ! 堤防(仮想壁面)エッジの流速・流量の上書き(submodule m_swflow_enc_channel)
  if (chn%have_bank) call bank_wall(p, g, s, i, j, k, in, jn, uve1, mne1)

  ! 海岸堤防(仮想壁面)エッジの流速・流量の上書き(同 submodule。
  ! bank_wall は sw エッジに触れないため干渉しない)
  if (chn%have_swall) call seawall_wall(p, g, s, i, j, k, in, jn, uve1, mne1)

  ! 水田の区画の畦畔(仮想壁面)と落水口の装置則による上書き(同 submodule。表現 B。§127.8)
  if (pwk > 0) call pwall_apply(p, g, s, i, j, k, in, jn, ie, je, pwk, pwz, uve1, mne1)

  ! セル境界での単位幅流量から境界の両側のセルでの水深の減少量を計算する
  !   通過幅係数有効時はエッジ別係数 frw を乗じる(k<=4 は成分=k)。
  !   河道幅有効時はセルの平面積率 wfrac で水深換算を除算補正する
  dh = mne1 * geo%mn2dh(k)    ! 家屋占有率がゼロの場合の中心セルの水深減少量
  if (chn%have_frw) dh = dh * chn%frw(k,ie,je)
  if (chn%have_fwd) dh = dh * chn%fwd(k,ie,je)
  dhc = dh / s%gv(i,j)
  dhn = -dh / s%gv(in,jn)
  if (chn%have_width) then
    dhc = dhc / chn%wfrac(i,j)
    dhn = dhn / chn%wfrac(in,jn)
  end if

  ! 過大な流出の抑制(この辺だけで水量を超える流出。複数の辺の合計が超える分は
  ! 連続式の後の scale_cell_outflow が縮めて連続式を解き直す。§94)
  !if ((dh > 0 .and. dhc + p%dd > s%h(i,j)) .or. (dh < 0 .and. dhn + p%dd > s%h(in,jn))) then
  if (sct%have_sect) then
    ! σ 有効時は矩形換算水深(体積)で判定・抑制する(dhc/dhn は vh 増分。
    ! 非適用セルは sect_v が恒等のため従来と同値。§26)
    if ((dh > 0 .and. sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j)) - dhc <= 0) .or. &
        (dh < 0 .and. sect_v(s%h(in,jn), sct%sdep(in,jn), sct%sfl(in,jn)) - dhn <= 0)) then
      have_exflux = .true.
      if (opt%f_exflux_reduction > 0) then
        if (dh > 0) then
          cor = max(sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j)) - p%dd, 0.0) / dhc
        else
          cor = max(sect_v(s%h(in,jn), sct%sdep(in,jn), sct%sfl(in,jn)) - p%dd, 0.0) / dhn
        end if
        uve1 = uve1 * cor
        mne1 = mne1 * cor
      end if
    end if
  else
  if ((dh > 0 .and. s%h(i,j) - dhc <= 0) .or. (dh < 0 .and. s%h(in,jn) - dhn <= 0)) then
    have_exflux = .true.
    if (opt%f_exflux_reduction > 0) then
      if (dh > 0) then
        cor = max(s%h(i,j) - p%dd, 0.0) / dhc
      else
        cor = max(s%h(in,jn) - p%dd, 0.0) / dhn
      end if
      uve1 = uve1 * cor
      mne1 = mne1 * cor
    end if
  end if
  end if

  ! 非静水圧補正のためにエッジ水深を記録する(NH ON のみ。書き込み先は
  ! (k, ie, je) ごとに一意で競合なし)
  if (nhp%nh_active) nhp%nh_he(k,ie,je) = hee

  ! セル境界の流速を更新する
  !   uvは単一バッファ(自エッジread-then-writeのみ。developer.md §7の例外)
  sx%uv(k,ie,je) = uve1

  ! セル境界の流量を更新する(書き込みは時刻n+1バッファへ)
  sx%mn1(k,ie,je) = mne1

contains
  !--------------------------------------------------------------------
  ! 区間流入の内側へ向かうエッジの流速のエネルギー上限(§68.40 の改定 2。
  ! 2026-10-29)
  !   移流項を持たない内側エッジ(adv_prepare_mc)の流速は水面勾配と摩擦の
  !   釣り合いに向かい、上流側セルのエネルギー水頭から許される速さを超える
  !   (緩勾配の河道で流入直下に射流のジェットが立ってエネルギー水頭を作る。
  !   流入セルの横の外縁セルが掘れると噴流になって発散する)。Bernoulli の
  !   上限 |u_e| <= √(2g·max(E_up − η_dn, 0))、E_up = η_up + V_up²/2g で頭打ち
  !   し、流量も同じ比で縮める(§68.16 の乾いたセルへのエッジ水深の頭打ちと
  !   同じ考え方。損失を入れない上限で、独自の簡略化)。η は圧力項と同じ
  !   水面(土石流では z + h + hs)、V_up は上流側セルの前ステップの速さ
  !   (upstream_speed)。上流側は流速の符号で決める
  !--------------------------------------------------------------------
  subroutine inflow_energy_cap
    real :: hsc, hsn, eu, ed, umax, r
    hsc = 0.0
    hsn = 0.0
    if (s%debris_active) then
      hsc = max(s%hs(i,j), 0.0)
      hsn = max(s%hs(in,jn), 0.0)
    end if
    if (uve1 >= 0.0) then
      eu = s%z(i,j) + s%h(i,j) + hsc + upstream_speed(i, j)**2 / (2 * p%gg)
      ed = s%z(in,jn) + s%h(in,jn) + hsn
    else
      eu = s%z(in,jn) + s%h(in,jn) + hsn + upstream_speed(in, jn)**2 / (2 * p%gg)
      ed = s%z(i,j) + s%h(i,j) + hsc
    end if
    umax = sqrt(2 * p%gg * max(eu - ed, 0.0))
    if (abs(uve1) > umax) then
      r = umax / abs(uve1)
      uve1 = uve1 * r
      mne1 = mne1 * r
    end if
  end subroutine

  !--------------------------------------------------------------------
  ! エネルギー上限の基準に使う上流側セル (iu, ju) の速さ(前ステップ)。
  !   セルの速さ vv が基本。流入セルでは、等流が射流になる急勾配の流入セルの
  !   供給流速(bc_inflow_supply_speed。緩勾配のセルは 0)との大きい方を使う:
  !   急勾配の射流流入はエネルギーが上流で決まり、上限で絞られるとセルの
  !   速さも下がるため、セルの速さだけでは流入セルが深く出る(45° 斜面の
  !   土石流で流入セルの流動深 +18 %)。緩勾配で供給流速を数えると、流入
  !   セルが浅くなるほど上限が緩んで流入直下のジェットが自己維持する。
  !   急勾配かは流れの状態でなく流量・勾配・粗度で決める(流入セルの今の
  !   フルード数で決めると、射流のジェットの状態から始めたときにジェットが
  !   残る。§68.40)
  !--------------------------------------------------------------------
  function upstream_speed(iu, ju) result(v)
    integer, intent(in) :: iu, ju
    real :: v
    v = s%vv(iu,ju)
    if (bc_inflow_cell(iu, ju)) v = max(v, bc_inflow_supply_speed(p, g, s, sx, iu, ju))
  end function

end subroutine


!----------------------------------------------------------------------
! 河口から海への段落ち強制(f_rivermouth_drop。旧方式)。エッジ (i,j)-(in,jn) の一方が河道セル、もう一方が海セルなら、
! 計算済みの流速・流量(中心→近傍が正)を、河道セルの水深の自由越流の値に置き換える
!----------------------------------------------------------------------
subroutine rivermouth_drop(p, g, s, i, j, in, jn, uve1, mne1)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j       ! 中心セル
  integer, intent(in) :: in, jn     ! 近傍セル
  real, intent(inout) :: uve1, mne1
  real :: h
  if (g%rw(i,j) > 0 .and. g%sw(in,jn) > 0) then
    ! 中心から近傍に段落ち
    h = max(s%h(i,j), 0.0)      ! 中心セルの水深
    uve1 = ((2. / 3.)**(3. / 2)) * sqrt(p%gg * h)
    mne1 = uve1 * h
    if (sct%have_sect) mne1 = uve1 * sect_v(h, sct%sdep(i,j), sct%sfl(i,j))   ! 断面積ベース(§68.28)
    if (chn%have_gvw) mne1 = mne1 * gv_edge(s, i, j, in, jn)                  ! 辺の通過率(§148)
  else if (g%rw(in,jn) > 0 .and. g%sw(i,j) > 0) then
    ! 近傍から中心に段落ち
    h = max(s%h(in,jn), 0.0)    ! 近傍セルの水深
    uve1 = -((2. / 3.)**(3. / 2)) * sqrt(p%gg * h)
    mne1 = uve1 * h
    if (sct%have_sect) mne1 = uve1 * sect_v(h, sct%sdep(in,jn), sct%sfl(in,jn))
    if (chn%have_gvw) mne1 = mne1 * gv_edge(s, i, j, in, jn)
  end if
end subroutine


!----------------------------------------------------------------------
! 中心セルi,jからk近傍セルへin,jnの流速uve1と単位幅流量mne1を計算する
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! セル境界水深が上流側水深よりも深くならないよう調整(f_hcap_upwind)
!   f_hcap_upwind=1: 両側平均 he を上流側水深で頭打ち(既定)
!   f_hcap_upwind=2: 上流側水深そのもの(Stelling & Duinmeijer の連続式。
!     段波先端で両側平均が小さくなり、平坦区間の流量を通すために前線
!     エッジの流速が過大になって手前の 1 セルに水が積み上がるスパイクを
!     防ぐ。乾湿前縁では乾側 h≈0 に対して湿側水深で流出するため前縁の
!     挙動が変わる。§68.7)
!   上流側は引数 uve の符号で決める(uve > 0: 中心セル c、< 0: 近傍セル n、
!   0: 補正なし)。calc_kth_flux(RK の各段)は新しい流速の向きの予測(半陰解法の
!   分子 upre。§95)を、init_enc_status(初期流量 mn1 = uv·he の整合。§7)は流速を渡す
!----------------------------------------------------------------------
pure function cap_he_upwind(he, hc, hn, uve) result(he_corr)
  real, intent(in) :: he          ! 両側平均のセル境界水深
  real, intent(in) :: hc, hn      ! 中心セル・近傍セルの水深
  real, intent(in) :: uve         ! セル境界の流速(中心→近傍が正)
  real :: he_corr
  if (uve > 0) then       ! 中心セルが上流側
    if (opt%f_hcap_upwind == 2) then
      he_corr = hc
    else
      he_corr = min(he, hc)    !   中心セルの水深より深くならないように
    end if
  else if (uve < 0) then  ! 近傍セルが上流側
    if (opt%f_hcap_upwind == 2) then
      he_corr = hn
    else
      he_corr = min(he, hn)    !   近傍セルの水深より深くならないように
    end if
  else
    he_corr = he
  end if
end function


!----------------------------------------------------------------------
! 深く沈んだ斜面を下る辺でゆるめる、上流側水深の頭打ち(f_hcap_upwind = 3。§221。ENCflow 独自)
!   1 の頭打ち min(両側平均, 上流側水深 h_u) は、斜面に沿って流れ下る水(水面が地盤に平行)に合う。水面が水平に
!   近い深い水の下の斜面(川の岸)では、岸から中央へ向かう水の厚さが浅い側の水深になり、両側平均(斜面の中点の
!   水深)より小さく、中央から岸へ向かう水の厚さ(cap_he_climb の下限)とも違う。数セルで表した川は、その分だけ
!   流れにくく、水位が高く出る(test/rivsect)。受け手の地盤が低い辺(z_u > z_d)でだけ、頭打ちに余裕を足す:
!     he ← min( he, h_u + φ w x )
!       x = min( max( (h_d − h_u) − |η_u − η_d|, 0 )/2, h_u )
!       w = clamp( (η_d − z_u)/h_u, 0, 1 )
!       φ = max( 1 − u²/(g h_u), 0 )
!     x: 水面が水平なら深さの差の半分(he = 両側平均)、水面が地盤に平行なら 0。h_u を超えない(he ≤ 2 h_u)
!     w: 下流側の水面が、上流側の地盤をどれだけ超えているか。段落ち・急斜面の薄い流れでは 0
!     φ: 辺の流れが射流に近いほど 0(下流側の水深は、射流の上流へは伝わらない)。u はステップの頭のエッジ流速で、
!        頭打ちの値が時間刻みによらないように、向きの予測 upre(時間刻み 1 つ分の加速を含む)は使わない
!   余裕が 0 なら 1 と同じ値。水面が水平なら he = min(両側平均, 2 h_u) で、登る向きの f_dry_head_cap = 5 の下限
!   min(両側平均, 2 h_受) と同じ値になる(流れの向きが変わっても値が跳ばない。2 つを組で使う)。
!   上流側は uve の符号で決める(cap_he_upwind と同じ)。土石流が有効な計算では、呼び出し側が地盤に固体の柱状量 hs を
!   足して渡す(流れの表面は z + h + hs)
!----------------------------------------------------------------------
pure function cap_he_slope(he, hc, hn, uve, uv0, zc, zn, gg) result(he_corr)
  real, intent(in) :: he          ! 両側平均のセル境界水深
  real, intent(in) :: hc, hn      ! 中心セル・近傍セルの水深
  real, intent(in) :: uve         ! 上流側を決める流速(中心→近傍が正)
  real, intent(in) :: uv0         ! φ に使うエッジの流速(ステップの頭の値)
  real, intent(in) :: zc, zn      ! 中心セル・近傍セルの地盤
  real, intent(in) :: gg          ! 重力加速度(補正前)
  real :: he_corr
  if (uve > 0.0) then             ! 中心セルが上流側
    he_corr = min(he, hc + slope_margin(hc, hn, zc, zn))
  else if (uve < 0.0) then        ! 近傍セルが上流側
    he_corr = min(he, hn + slope_margin(hn, hc, zn, zc))
  else
    he_corr = he
  end if
contains
  ! 上流側水深に足す余裕 φ w x(下る辺でなければ 0)
  pure function slope_margin(hu, hd, zu, zd) result(r)
    real, intent(in) :: hu, hd    ! 上流側・下流側のセルの水深
    real, intent(in) :: zu, zd    ! 上流側・下流側のセルの地盤
    real :: r
    real :: a                     ! 下流側の水面 − 上流側の地盤
    real :: w, gh
    r = 0.0
    if (zu <= zd .or. hu <= 0.0 .or. hd <= hu) return
    a = zd + hd - zu
    if (a <= 0.0) return
    ! w = clamp(a/h_u, 0, 1)。割り算は 0 < a < h_u のときだけ(ごく薄い上流側で商があふれないように)
    w = 1.0
    if (a < hu) w = a / hu
    gh = gg * hu
    r = w * min(0.5 * max((hd - hu) - abs((zu + hu) - (zd + hd)), 0.0), hu) * (max(gh - uv0**2, 0.0) / gh)
  end function
end function


!----------------------------------------------------------------------
! 濡れた受け手へ向かうエッジ水深のエネルギー頭による頭打ち(f_dry_head_cap = 2。§108)
!   受け手(流向の下流側)の地盤が送り手の水位より d 高い(d = z_受 − (z_送 + h_送) > 0)とき、
!   エッジ水深を
!     he ← max( max(u_n²/2g − d, 0),  he − κ d / (|u_n| m_送) )
!   で頭打ちする。
!   第 1 項は、送り手のエネルギー頭が受け手の地盤を超える分(乾いた受け手への頭打ち §68.16 と
!   同じ式)。
!   第 2 項は、境目 d = 0(頭打ちなし)と第 1 項の間のつなぎ(§108.9)。単位幅流量 |u_n| he を
!   κ d / m_送 だけ減らす形で、m_送(cap_m2)は、この辺の単位幅流量を送り手の 1 ステップの水深変化に
!   直す係数なので、「この辺の流れが 1 ステップに送り手の水位を下げる量を、頭打ちなしのときより
!   κ d だけ少なくする」という意味になる。つなぎがないと、送り手の水位が受け手の地盤の高さにある
!   とき、頭打ちが効く(流出が減って水位が上がる)・効かない(流出が増えて水位が下がる)を数ステップ
!   ごとに行き来する。κ = 1/4 なら、同じ高さの受け手へ向かう辺が 4 本あっても、水位の 1 ステップの
!   応答が境目をまたがない。つなぎの幅は辺の法線方向の Courant 数に比例し、時間刻みを縮めると
!   第 1 項だけの規則に収束する(つなぎは ENCflow 独自)
!   受け手の地盤が送り手の水位より低い(水に浸かった段)ときと、流速 0 のエッジは he のまま。
!   0 を返したエッジの流速は、呼び出し側が 0 にする。乾いた受け手(従来の 2 つの分岐)を通らなかった
!   エッジにだけ呼ぶ。
!   土石流が有効な計算では、呼び出し側が hc・hn に固体の柱状量 hs を足して渡す(流れの表面は
!   z + h + hs。圧力項・flowdepth と同じ)
!----------------------------------------------------------------------
pure function cap_he_wet(he, uve, hc, hn, zc, zn, gg, m2c, m2n) result(he_corr)
  real, intent(in) :: he          ! セル境界水深(ここまでの規則を通した後)
  real, intent(in) :: uve         ! セル境界の流速(中心→近傍が正)
  real, intent(in) :: hc, hn      ! 中心セル・近傍セルの流れの深さ(水深。土石流では + hs)
  real, intent(in) :: zc, zn      ! 中心セル・近傍セルの地盤
  real, intent(in) :: gg          ! 重力加速度(補正前。Bernoulli の速度水頭)
  real, intent(in) :: m2c, m2n    ! 単位幅流量を、中心セル・近傍セルの 1 ステップの水深変化に直す係数(cap_m2)
  real :: he_corr
  real, parameter :: kappa = 0.25 ! つなぎの係数 κ(§108.9)
  real :: d                       ! 受け手の地盤 − 送り手の水位
  real :: c2                      ! エネルギー頭による頭打ちの値(第 1 項)
  real :: red, flx
  he_corr = he
  ! 次の行は呼び出し側の判定と重なる。reference が -Ofast のビルドの値だったときは、外すと -Ofast が
  ! この関数を呼び出し側の式と組み替えて、濡れた受け手への頭打ちが一度も掛からない計算でも結果が
  ! 最終桁で変わった(coastal_drain・tracer・wfdoppler の reference とのバイト比較で確認。§108.9)。
  ! 既定のビルドの reference(§169)では、この理由はもう当たらない。§171.4
  if (opt%f_dry_head_cap < 2) return
  if (uve > 0.0) then             ! 中心セルが送り手、近傍セルが受け手
    if (zn > zc + hc) then
      d = zn - (zc + hc)
      c2 = max(uve**2 / (2 * gg) - d, 0.0); red = kappa * d; flx = uve * m2c
      ! つなぎの項 he − κ d / flx は、flx が小さいと割り算が大きくなるので、c2 を上回るときだけ割る
      if ((he - c2) * flx > red) then
        he_corr = he - red / flx
      else
        he_corr = min(he, c2)
      end if
    end if
  else if (uve < 0.0) then        ! 近傍セルが送り手、中心セルが受け手
    if (zc > zn + hn) then
      d = zc - (zn + hn)
      c2 = max(uve**2 / (2 * gg) - d, 0.0); red = kappa * d; flx = -uve * m2n
      if ((he - c2) * flx > red) then
        he_corr = he - red / flx
      else
        he_corr = min(he, c2)
      end if
    end if
  end if
end function


!----------------------------------------------------------------------
! 辺 k の単位幅流量を、セル (i, j) の 1 ステップの水深変化に直す係数(cap_he_wet のつなぎ用)
!   連続式(continuous)が水深の更新に使う geo%mn2dh(k) / gv / 河道の平面積率 と同じ。開口の比
!   (frw・fwd ≤ 1)は入れない(入れないほうが係数が大きく、つなぎが広い側 = 安全側)
!----------------------------------------------------------------------
pure function cap_m2(i, j, k, gv) result(m2)
  integer, intent(in) :: i, j     ! セルのインデックス
  integer, intent(in) :: k        ! 辺の方位
  real, intent(in) :: gv          ! セルの空隙率(家屋を除いた割合)
  real :: m2
  m2 = geo%mn2dh(k) / max(gv, 1.0e-6)
  if (chn%have_width) m2 = m2 / chn%wfrac(i,j)
end function


!----------------------------------------------------------------------
! 家屋の空隙率の辺の通過率(developer.md §148。chn%have_gvw のときだけ呼ぶ)
!   セル (i, j) と (in, jn) を結ぶ辺の、家屋に塞がれていない割合。両側のセルの空隙率の調和平均
!   2 gv_c gv_n / (gv_c + gv_n): 一様な空隙率ではその値、片側がほぼ覆われたセル(gv → min_gv)では
!   ほぼ 0 で、貯留(gv)と流量の釣り合いが保たれる(2 つの半セルを直列に通る流れの通りやすさ)。
!   (in, jn) が空隙率の確保範囲の外なら (i, j) の空隙率を使う。空隙率は min_gv 以上なので分母は正
!----------------------------------------------------------------------
pure function gv_edge(s, i, j, in, jn) result(r)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, in, jn
  real :: r, gc, gn
  gc = s%gv(i,j)
  gn = gc
  if (in >= lbound(s%gv, 1) .and. in <= ubound(s%gv, 1) .and. jn >= lbound(s%gv, 2) .and. jn <= ubound(s%gv, 2)) &
    gn = s%gv(in,jn)
  r = 2.0 * gc * gn / (gc + gn)
end function


!----------------------------------------------------------------------
! 乾いた床へ進む前縁のエッジの、濡れた側のセル (iw, jw) の流れが向かう先の隣が、乾いた計算セル(x > 0 で水深 dd
! 未満)か(f_front_velocity = 1 の置き換えの条件 (c)。calc_kth_momentum。§194)
!   向かう先は、8 方向のうちセルの流速と辺の単位ベクトルの内積が最大の向き(同じ値なら番号の小さい向き。流速が 0
!   なら向き 1 で、このときは呼び手の条件 (a) が満たされないので使われない)。読むのは (iw, jw) の 8 近傍だけで、
!   jw は j − 1..j なので行 j − 2..j + 1(h, u, v はステップの頭に幅 2 で交換済み、x は全域)。計算セルでない隣の
!   水深は読まない
!----------------------------------------------------------------------
pure function flow_target_dry(p, g, s, iw, jw) result(dry)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: iw, jw   ! 濡れた側のセル
  logical :: dry
  integer :: kk, it, jt
  real :: pr, prmax
  prmax = -huge(1.0)
  it = iw
  jt = jw
  do kk = 1, 8
    pr = s%u(iw,jw) * geo%n8x(kk) + s%v(iw,jw) * geo%n8y(kk)
    if (pr > prmax) then
      prmax = pr
      it = iw + din(kk)
      jt = jw + djn(kk)
    end if
  end do
  dry = .false.
  if (g%x(it,jt) > 0) dry = s%h(it,jt) < p%dd
end function


!----------------------------------------------------------------------
! 登る辺のエッジ水深の頭打ち(f_dry_head_cap = 3。§110.23・§110.24・§110.30)
!   受け手(流向の下流側)の地盤が送り手の地盤より高い辺(登る辺。z_受 > z_送)で、受け手の乾湿に
!   よらず、エッジ水深を
!     he ← min( he, max( w·h_harm,  σ + v_h,  0 ) )
!   で頭打ちする。
!     σ      = 送り手の水位 − 受け手の地盤(越える水の厚さ。負なら、水位は地盤に届いていない)
!     v_h    = max( u_n²/2g,  v_a )(速度水頭)。u_n はこの辺の法線流速。v_a は、送り手のセルへ同じ線に沿って
!              入ってくる流れ(速さ u_a。cap_approach。時刻 n)の分で、常流(Fr_a = u_a/√(g h_送) ≤ 1)は
!              u_a²/2g、射流は 1.5 h_c − h_送(h_c = (u_a² h_送²/g)^(1/3) は、同じ流量の限界水深。下の注)
!     h_harm = 2 h_送 h_受/(h_送 + h_受)(両側の流れの深さの調和平均)。f_dry_head_cap = 5(opt%cap_meanfloor。
!              §221)では min( (h_送 + h_受)/2, 2 h_受 )
!     w      = clamp(σ/h_受, 0, 1)(受け手の水位が送り手の水位以下なら 1。受け手が乾いていれば 0)
!   第 2 項: 水は、送り手のエネルギー水頭が受け手の地盤を越える分より厚くは登れない(Bernoulli。乾いた
!   受け手への頭打ち §68.16 と同じ考え方。σ は、セル間の流れの深さを「高い方の水位 − 高い方の地盤高」で
!   取る氾濫モデルの扱いと同じ量 = Bates ら 2010。原文は未照合)。1・2 は速度水頭をこの辺自身の流速から
!   取るが、頭打ちで閉じた辺の流速は毎ステップ 0 に戻るので、開くかどうかが「1 ステップで辺が得る流速」で
!   決まって時間刻みに依り、開いた瞬間に、開く条件と開いたあとの釣り合い(上流のエネルギー水頭)の差が
!   一度に入る(test/bankspill。§110.22)。3 は、閉じていても値を持つ u_a を使うので、開く条件と開いたあとの
!   釣り合いが同じ式になり、エネルギー水頭が地盤に届いた時から浅く入り始めて連続に増える。境目の
!   つなぎ(cap_he_wet の第 2 項)は要らない(頭打ちの値が 0 から連続に立ち上がる)。
!   第 1 項: 段が水に浸かったときの下限。受け手の水位が送り手の水位以下(水面が下がる向きの流れ)なら
!   調和平均、受け手の水位の方が高い(慣性で登る流れ)なら σ/h_受 で減らして第 2 項に寄せる。下限が
!   ないと、流速の小さい流れで、登る辺のエッジ水深が受け手の水深そのものになり、ゆるい上り勾配を進む
!   波が遅くなる(test/steepwave)。調和平均は、受け手が薄い水膜のとき 0 へ、両側の水深が近いとき両側の
!   平均へ寄る(差は水深の差の 2 次)。摩擦に支配される流れで、深さの違う 2 つの半セルを直列につないだ
!   等価な水深が浅い側に寄ること(h_eq^(−10/3) = (h_送^(−10/3) + h_受^(−10/3))/2)にも合う。
!   川の岸のように、続いた斜面が深く沈んでいる所では、調和平均は斜面の中点の水深(両側の平均)より小さく、岸へ
!   向かう水が流れにくい。5 の下限はそこで両側の平均になり、下る向きの f_hcap_upwind = 3(cap_he_slope)と同じ
!   値になる。受け手が薄いときの値 2 h_受 は、調和平均の極限と同じ(ENCflow 独自。§221)。
!   速度水頭を送り手へ入ってくる流れから取ること、調和平均を下限に使うこと、w の形は ENCflow 独自。
!   射流の v_a(§110.26・§110.29・§110.30。独自): u_a は「上流の辺の流量 q_a ÷ 送り手の水深」なので、速度水頭を
!   そのまま数えると、流量が同じなら d(σ + u_a²/2g)/dh_送 = 1 − Fr_a²。射流(Fr_a > 1)では負で、送り手の水深の
!   わずかな変化が逆向きに増幅されて頭打ちに入る(あふれる → 水深が下がる → 速度水頭が増える → もっと
!   あふれる)。落差のあとで射流が正面の斜面に当たる所で、辺が開閉して下流の池の流量が揺れ、水位より 8 m
!   高い斜面のセルへ水が乗った(test/chutepool)。射流では、入ってくる流れの比エネルギー h_送 + u_a²/2g の
!   代わりに、その流量 q_a を流せる最小の比エネルギー(限界流の 1.5 h_c。h_c = (q_a²/g)^(1/3))を数える:
!   σ + v_a = z_送 + 1.5 h_c − z_受 で、流量が同じなら送り手の水深に依らない(頭打ちの値は、送り手の水深に
!   ついて減らない: 勾配は常流で 1 − Fr_a² ≥ 0、射流で 0)。Fr_a = 1 で常流の式と同じ値(h_送/2)になり、連続。
!   射流が正面の岸へ乗り上げる高さは、実際の比エネルギーより低く数える側に倒している(1.5 h_c ≤ h_送 + u_a²/2g)。
!   v_a を h_送/2(限界流の速度水頭)までに絞る形(2026-11-16 の一時の形。§110.27)は、test/chutepool の揺れは
!   止めるが、急な段々の河道で、射流が低い岸へ乗り上げて河道へ戻る所の流れの水頭が、上流の水位を数十 m
!   超える(test/cascade。秩父の 50 m 格子で領域の最大流速が 48.5 m/s。§110.29)。乗り上げを強く絞ると超える
!   仕組みは、突き止めていない
!   登らない辺(z_受 ≤ z_送)と、流速 0 のエッジは he のまま。0 を返したエッジの流速は、呼び出し側が
!   0 にする。土石流が有効な計算では、呼び出し側が hc・hn に固体の柱状量 hs を足して渡す(流れの表面は
!   z + h + hs。cap_he_wet と同じ)
!----------------------------------------------------------------------
pure function cap_he_climb(he, uve, hc, hn, zc, zn, gg, uac, uan) result(he_corr)
  real, intent(in) :: he          ! セル境界水深(ここまでの規則を通した後)
  real, intent(in) :: uve         ! セル境界の流速(中心→近傍が正)
  real, intent(in) :: hc, hn      ! 中心セル・近傍セルの流れの深さ(水深。土石流では + hs)
  real, intent(in) :: zc, zn      ! 中心セル・近傍セルの地盤
  real, intent(in) :: gg          ! 重力加速度(補正前。Bernoulli の速度水頭)
  real, intent(in) :: uac, uan    ! 中心セル・近傍セルへ、線に沿って入ってくる流れの速さ(cap_approach。0 以上)
  real :: he_corr
  he_corr = he
  if (uve > 0.0) then             ! 中心セルが送り手、近傍セルが受け手
    if (zn > zc) he_corr = min(he, climb_limit(hc, hn, zc + hc - zn, uve, uac))
  else if (uve < 0.0) then        ! 近傍セルが送り手、中心セルが受け手
    if (zc > zn) he_corr = min(he, climb_limit(hn, hc, zn + hn - zc, -uve, uan))
  end if
contains
  ! 登る辺のエッジ水深の上限 max(w·h_harm, σ + v_h, 0)
  pure function climb_limit(hs, hr, sig, un, ua) result(c)
    real, intent(in) :: hs, hr    ! 送り手・受け手の流れの深さ
    real, intent(in) :: sig       ! σ = 送り手の水位 − 受け手の地盤
    real, intent(in) :: un        ! この辺の法線流速の大きさ |u_n|
    real, intent(in) :: ua        ! 送り手へ線に沿って入ってくる流れの速さ u_a(0 以上)
    real :: c
    real :: w, harm
    real :: vh                    ! 速度水頭 v_h
    real :: va                    ! 送り手へ入ってくる流れの分 v_a
    w = 0.0
    harm = 0.0
    if (hs > 0.0 .and. hr > 0.0) then
      ! w = clamp(σ/h_受, 0, 1)。割り算は 0 < σ < h_受 のときだけ(薄い受け手で商が大きくならないように)
      if (sig >= hr) then
        w = 1.0
      else if (sig > 0.0) then
        w = sig / hr
      end if
      if (opt%cap_meanfloor) then
        harm = min(0.5 * (hs + hr), 2.0 * hr)
      else
        harm = 2.0 * hs * hr / (hs + hr)
      end if
    end if
    ! 入ってくる流れの分 v_a: 常流(u_a² ≤ g h_送)は速度水頭 u_a²/2g。射流は、同じ流量の限界流の比エネルギー
    ! 1.5 h_c から送り手の流れの深さを引いた分(h_c = (u_a² h_送²/g)^(1/3)。Fr_a = 1 で h_送/2 に一致して連続)。
    ! u_n の速度水頭はそのまま
    if (ua**2 <= gg * hs) then
      va = ua**2 / (2 * gg)
    else
      va = 1.5 * (ua**2 * hs**2 / gg)**(1.0 / 3.0) - hs
    end if
    vh = max(un**2 / (2 * gg), va)
    c = max(w * harm, sig + vh, 0.0)
  end function
end function


!----------------------------------------------------------------------
! 登る辺の頭打ち(cap_he_climb)に使う、送り手のセルへ線 k に沿って入ってくる流れの速さ u_a
!   uac: 中心セル (i, j) が送り手のとき。その (9−k) 近傍(線 k の上流側)から中心セルへ入る辺の、時刻 n の
!        単位幅流量を、中心セルの時刻 n の水深(σ 有効時は矩形換算水深)で割る
!   uan: 近傍セル (in, jn) が送り手のとき。その k 近傍から近傍セルへ入る辺で同じ
!   流量は時刻 n のバッファ sx%mn から読む(時刻 n+1 の値は mn1 に書くので、momentum の並列ループの中で
!   読んでも競合しない。calc_kth_flux の RK の仮水深と同じ読み方。行は j−2..j = エッジのハロ幅 1 の中で、
!   mn はステップ頭に幅 1 で交換済み)。辺の流速 sx%uv は自エッジだけを読み書きする単一バッファなので、
!   隣の辺の流速はここでは読めない(§7)。流量 ÷ 送り手の水深は「送り手のセルへ入ってきた水の、この辺へ
!   向かう速さ」で、一様な流れでは上流の辺の流速に等しい。
!   送り手から線の上流側へ出ていく向きの流量は 0 と数える。水深は dd で下から止める(薄い送り手で商が
!   大きくならないように。そういう辺は上流側の頭打ち cap_he_upwind でほとんど流れない)。
!   側方 Neumann の境界面(相手 (in, jn) は鏡像セル。put_neumann_face が k = 1..8 で呼ぶ)では、線 k は枠の外の
!   位置 (i + din(k), j + djn(k)) を通る。線の上流の辺が枠の外にあれば、移流項と同じ規則(mirror_edge)で、
!   境界面の値を読む(mirror_mn。§240)。家屋の空隙率では、辺の通過率を求める隣のセルも、枠の外では鏡像で読む
!   f_dry_head_cap = 4(opt%cap_cellmean。developer.md §113。ENCflow 独自): u_a を、送り手のセルの平均の流量
!   (s%m, s%n。時刻 n)の、辺の向きの成分 ÷ 送り手の水深で、上から止める。上流の辺の単位幅流量は、その連結の
!   通過幅あたりの値なので、1 セル幅の階段状の河道の対角の連結(通過幅が格子幅の 0.707 倍)では、河道の流速の
!   1.41 倍になる。そのまま速度水頭に数えると、対角の連結の先(線の延長)にある岸のセルへの乗り上げの高さを
!   2 倍に数え、水位より高い岸に水が載る(test/stairbank の段のある階段の河道。§112.11)。セルの平均の流量は、
!   8 リンクの流量を、流れの実際の向きに合成した量で、階段のセル(対角の連結から入り、軸の連結から出る)では、
!   対角の向きの成分が、河道の流速の 1.06 倍になる。一様な流れと、まっすぐな軸・対角の河道では、2 つは同じ値で、
!   3 と変わらない。m, n はステップ頭にセル幅で交換済み(スキーム 1 でも。calc_enc_flux の冒頭)
!----------------------------------------------------------------------
pure subroutine cap_approach(p, s, sx, i, j, k, in, jn, uac, uan)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  integer, intent(in) :: i, j     ! 中心セルのインデックス
  integer, intent(in) :: k        ! 近傍セルの方位
  integer, intent(in) :: in, jn   ! 近傍セルのインデックス
  real, intent(out) :: uac, uan   ! 中心セル・近傍セルへ入ってくる流れの速さ(0 以上)
  real :: qa, qb                   ! 線の上流側から中心セル・近傍セルへ入ってくる単位幅流量(時刻 n。入る向きが正)
  integer :: ia, ja, ib, jb        ! その辺の、上流側のセル(辺の通過率に使う)
  integer :: im, jm
  logical :: ok
  real :: hv
  real :: hve, hvm                 ! 流量を流速に直す水深(家屋の空隙率では、辺は h × 辺の通過率、セルは h × gv。§148)
  if (in == i + din(k) .and. jn == j + djn(k)) then
    qa = sx%mn(k, i+die(9-k), j+dje(9-k))
    qb = -sx%mn(k, in+die(k), jn+dje(k))
  else
    ! 側方 Neumann の境界面(§240)
    qa = -mirror_mn(sx, i, j, 9-k)
    qb = -mirror_mn(sx, i + din(k), j + djn(k), k)
  end if
  hv = s%h(i,j)
  if (sct%have_sect) hv = sect_v(hv, sct%sdep(i,j), sct%sfl(i,j))
  hve = hv
  hvm = hv
  if (chn%have_gvw) then
    ia = i - din(k)
    ja = j - djn(k)
    call bc_neumann_cell(ia, ja, ok, im, jm)
    if (ok) then
      ia = im
      ja = jm
    end if
    hve = hv * gv_edge(s, i, j, ia, ja)
    hvm = hv * s%gv(i,j)
  end if
  uac = max(qa, 0.0) / max(hve, p%dd)
  if (opt%cap_cellmean) uac = min(uac, max(s%m(i,j) * geo%n8x(k) + s%n(i,j) * geo%n8y(k), 0.0) / max(hvm, p%dd))
  hv = s%h(in,jn)
  if (sct%have_sect) hv = sect_v(hv, sct%sdep(in,jn), sct%sfl(in,jn))
  hve = hv
  hvm = hv
  if (chn%have_gvw) then
    ib = i + 2 * din(k)
    jb = j + 2 * djn(k)
    call bc_neumann_cell(ib, jb, ok, im, jm)
    if (ok) then
      ib = im
      jb = jm
    end if
    hve = hv * gv_edge(s, in, jn, ib, jb)
    hvm = hv * s%gv(in,jn)
  end if
  uan = max(qb, 0.0) / max(hve, p%dd)
  if (opt%cap_cellmean) uan = min(uan, max(-(s%m(in,jn) * geo%n8x(k) + s%n(in,jn) * geo%n8y(k)), 0.0) / max(hvm, p%dd))
end subroutine


!----------------------------------------------------------------------
! 段の縁の割合 r_s(f_overfall = 1。developer.md §201.3。ENCflow 独自)
!   格子の地盤はセルごとに一定なので、隣り合う 2 つのセルの落差だけでは、連続する斜面の途中か、段(崖・堤防・
!   堰)の縁かを見分けられない。辺の高い側のセル H の地盤が、線に沿ってその先のセル B(低い側 L と反対の隣)へ
!   どう続くかで見分ける:
!     r_s = 1 − clamp( (z_B − z_H)/(z_H − z_L), 0, 1 )
!   先が平らか下りなら 1(段の縁・天端)、同じ勾配で上り続けるなら 0(一様な斜面)、その間は比例(凸の肩)。
!   勾配と落差の大きさのしきい値を持たない。先のセルが計算の外なら 0(分からないので従来の扱い)。
!   読む行は j − 2..j + 1(z はステップの頭に幅 2 で交換済み、x は全域で確保 0:nx+1)。z_H = z_L では呼ばない
!----------------------------------------------------------------------
pure function step_edge_ratio(g, s, i, j, k, in, jn) result(rs)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j     ! 中心セルのインデックス
  integer, intent(in) :: k        ! 近傍セルの方位
  integer, intent(in) :: in, jn   ! 近傍セルのインデックス
  real :: rs
  integer :: ib, jb               ! 高い側のセルの先のセル
  real :: zh, zl                  ! 高い側・低い側のセルの地盤
  real :: rise                    ! 先のセルまでの上り

  if (s%z(i,j) > s%z(in,jn)) then
    ib = i - din(k)
    jb = j - djn(k)
    zh = s%z(i,j)
    zl = s%z(in,jn)
  else
    ib = in + din(k)
    jb = jn + djn(k)
    zh = s%z(in,jn)
    zl = s%z(i,j)
  end if
  rs = 0.0
  if (g%x(ib,jb) <= 0) return
  rise = s%z(ib,jb) - zh
  if (rise <= 0.0) then
    rs = 1.0
  else if (rise < zh - zl) then
    rs = 1.0 - rise / (zh - zl)
  end if
end function


!----------------------------------------------------------------------
! 段の縁の辺の駆動力の下限(f_overfall = 1。developer.md §201.3。ENCflow 独自)
!   重力の補正(f_gravity_correction)は、地盤に沿って流れる薄い層の式から、水面の勾配の項を 1/(1 + |∇z|²) 倍に
!   する。格子の段では |∇z| が落差 ÷ 格子幅で、段が高いほど、段を越える・落ちる水の駆動力が 0 に近づき、天端を
!   何セルで解いても越流が絞られる。段の縁を通る水は、高い側の地盤の高さで水平に抜けるので、駆動力を、高い側の
!   地盤 z_H より上にある水の静水圧の差で下から止める:
!     |F| ≥ r_s g g_v |d_H − d_L|/Δs,  d_H = h_H(高い側の流れの深さ), d_L = max(z_L + h_L − z_H, 0)
!   落ちる流れ(低い側の水面が z_H より低い)では r_s g g_v h_H/Δs = 縁の水深が Δs の間に 0 になる圧力の勾配、
!   登る流れでは、補正なしの水面の勾配そのもの(水面が連続しているとき)。符号は常に水面の下る向きで、水面が
!   水平なら 0(静止を保つ)。補正のない力(f_gravity_correction = 0)は常にこれ以上なので、0 では何も変わらない。
!   高い側の地盤より上の水だけを数えるのは、静水圧の再構成(Audusse ら 2004)・セル間の流れの深さ(Bates ら
!   2010)と同じ考え方(どちらも原文は未照合)。下限として使うことと r_s は ENCflow 独自。
!   tgp は、移流項の側(tae0)に足してある g′ の補正の力(3 のとき。それ以外は 0)で、合計で下限を判定する
!----------------------------------------------------------------------
pure function edge_force_floor(tge, tgp, rs, hfc, hfn, zc, zn, ggv) result(tge_new)
  real, intent(in) :: tge         ! 水面の勾配の項(地盤の勾配・水深の勾配・土砂柱。中心→近傍が正)
  real, intent(in) :: tgp         ! g′ の補正の力
  real, intent(in) :: rs          ! 段の縁の割合
  real, intent(in) :: hfc, hfn    ! 中心セル・近傍セルの流れの深さ(水深。土石流では + hs)
  real, intent(in) :: zc, zn      ! 中心セル・近傍セルの地盤
  real, intent(in) :: ggv         ! g g_v/Δs
  real :: tge_new
  real :: ff                      ! 下限の力(中心→近傍が正)

  if (zc > zn) then
    ff = rs * ggv * (hfc - max(zn + hfn - zc, 0.0))
  else
    ff = rs * ggv * (max(zc + hfc - zn, 0.0) - hfn)
  end if
  tge_new = tge
  if (ff > 0.0) then
    if (tge + tgp < ff) tge_new = ff - tgp
  else if (ff < 0.0) then
    if (tge + tgp > ff) tge_new = ff - tgp
  end if
end function


!----------------------------------------------------------------------
! 1 セルの天端へ登る辺の流量の頭打ち(f_overfall = 1。developer.md §201.4。ENCflow 独自)
!   天端が流れの向きに 1 セルしかないと、天端へ登る辺の駆動力が、天端のセルの水深(先の落差へ吸い出されて薄い)で
!   決まり、限界流より多く流れる(試算で最大 10 倍ほど。2 セル以上なら 1 倍以下)。静水圧の浅水流が、全水頭 E(受け手の地盤
!   から測る)で運べる単位幅流量は、水深によらず限界流の値を超えないので、これで上から止める:
!     |u| h_e ≤ c √(8/27) √g E^(3/2) max(1, E/D),   E = z_送 + h_送 + u_a²/2g − z_受
!   受け手の地盤が送り手より高い辺(登る辺)だけに掛ける。下る辺では、常流から射流へ移る所を絞ってしまう。
!     D: 受け手の地盤から、その先の 3 つの隣(流れの向きと ±45°)のうち最も低い地盤までの落差。同じ向きの隣が
!        送り手から見ても低いときは、その下がりを引いてから比べる(急な谷で、谷底から側壁へ斜めに登る辺では、
!        ±45° の隣が谷の勾配 × 格子幅だけ受け手より低い。側壁は先へ登り続けていて、天端ではない。§201.12)。
!        0 以下(先が平らか上り)なら 1 セルの天端でないので掛けない。E より小さい段では E/D 倍に緩め、D → 0 で
!        連続に外れる(凹凸のある河床の小さな山に掛けると、流れの抵抗になる)。
!     c: 辺の向きと、受け手のセルの流速の向きの余弦(1/√2 以上)。8 近傍の辺の幅の合計は、軸に沿う線の長さの
!        1.243 倍(既定の p_diagratio)で、余弦を掛けると 1 倍になる(自由流出の境界の §68.30 と同じ補正)。4 近傍
!        (対角の通過幅 0)では 1。
!   下流の水位は使わない(上限なので、潜って流量がこれより小さければ何もしない)。流速だけを縮め、エッジ水深は
!   変えない。経験的な越流係数は使っていない(E が定常の上限であることだけを使う)。読む行は j − 2..j + 1
!----------------------------------------------------------------------
pure subroutine crest_flow_cap(g, s, i, j, k, in, jn, hfc, hfn, hfe, uac, uan, gg, uve)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j     ! 中心セルのインデックス
  integer, intent(in) :: k        ! 近傍セルの方位
  integer, intent(in) :: in, jn   ! 近傍セルのインデックス
  real, intent(in) :: hfc, hfn    ! 中心セル・近傍セルの流れの深さ(水深。土石流では + hs)
  real, intent(in) :: hfe         ! エッジの流れの深さ(エッジ水深。土石流では + hs の両側の平均)
  real, intent(in) :: uac, uan    ! 中心セル・近傍セルへ、線に沿って入ってくる流れの速さ(cap_approach。0 以上)
  real, intent(in) :: gg          ! 重力加速度(補正前)
  real, intent(inout) :: uve      ! セル境界の流速(中心→近傍が正)
  real, parameter :: ccrit = 0.54433105395181736   ! (2/3)^(3/2) = √(8/27)
  real, parameter :: cdiag = 0.70710678118654752   ! 1/√2
  integer :: ir, jr               ! 受け手のセル
  integer :: is, js               ! 送り手のセル
  integer :: idn, jdn             ! 流れの向き(添字の増分)
  integer :: kk, ii, jj
  real :: zr                      ! 受け手の地盤
  real :: fs                      ! 送り手から見た、同じ向きの隣への下がり(登りなら 0)
  real :: ee                      ! 送り手の全水頭 E(受け手の地盤から)
  real :: qe, qm                  ! 辺の単位幅流量、その上限
  real :: zf, dd                  ! 受け手の先で最も低い地盤(fs を足して比べる)、そこまでの落差 D
  real :: cmin, c, sp

  if (uve > 0.0 .and. s%z(in,jn) > s%z(i,j)) then         ! 中心セルが送り手
    ir = in
    jr = jn
    idn = din(k)
    jdn = djn(k)
    zr = s%z(in,jn)
    ee = s%z(i,j) + hfc + uac**2 / (2 * gg) - zr
  else if (uve < 0.0 .and. s%z(i,j) > s%z(in,jn)) then    ! 近傍セルが送り手
    ir = i
    jr = j
    idn = -din(k)
    jdn = -djn(k)
    zr = s%z(i,j)
    ee = s%z(in,jn) + hfn + uan**2 / (2 * gg) - zr
  else
    return
  end if
  qe = abs(uve) * hfe
  if (qe <= 0.0) return
  ee = max(ee, 0.0)
  qm = ccrit * sqrt(gg * ee) * ee
  cmin = cdiag
  if (geo%skip8(1)) cmin = 1.0
  if (qe <= cmin * qm) return

  ! 受け手の先(流れの向きと ±45°)で最も低い地盤。地形の全体の下がり(送り手の同じ向きの隣への下がり)は除く。
  ! 流れの向きの隣は、送り手から見ると受け手そのもの(登り)なので、除く分は 0
  is = ir - idn
  js = jr - jdn
  zf = zr
  do kk = 1, 8
    if (din(kk) * idn + djn(kk) * jdn <= 0 .or. geo%skip8(kk)) cycle
    ii = ir + din(kk)
    jj = jr + djn(kk)
    if (g%x(ii,jj) <= 0) cycle
    fs = 0.0
    if (g%x(is+din(kk),js+djn(kk)) > 0) fs = max(s%z(is,js) - s%z(is+din(kk),js+djn(kk)), 0.0)
    zf = min(zf, s%z(ii,jj) + fs)
  end do
  dd = zr - zf
  if (dd <= 0.0) return
  if (ee > dd) qm = qm * (ee / dd)
  if (qe <= cmin * qm) return

  ! 辺の向きと受け手の流れの向きの余弦
  c = cmin
  if (cmin < 1.0) then
    sp = sqrt(s%u(ir,jr)**2 + s%v(ir,jr)**2)
    if (sp > 0.0) c = min(max(sign(1.0, uve) * (s%u(ir,jr) * geo%n8x(k) + s%v(ir,jr) * geo%n8y(k)) / sp, cmin), 1.0)
  end if
  if (qe > c * qm) uve = uve * (c * qm / qe)
end subroutine


subroutine calc_kth_flux(p, g, s, sx, uve0, tae0, i, j, k, in, jn, f_runge, uve1, mne1, hee)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  real, intent(in) :: uve0        ! セル境界での流速
  real, intent(in) :: tae0        ! セル境界での移流項
  integer, intent(in) :: i, j     ! 中心セルのインデックス
  integer, intent(in) :: k        ! 近傍セルの方位
  integer, intent(in) :: in, jn   ! 近傍セルのインデックス
  integer, intent(in) :: f_runge  ! ルンゲクッタのフラグ
  real, intent(out) :: uve1       ! 中心セルから近傍セルに向かう流速
  real, intent(out) :: mne1       ! 中心セルから近傍セルに向かう単位幅流量
  real, intent(out) :: hee        ! 最終段で面流束に使ったセル境界の水深 he
                                  !   (mne1 = uve1·he の he。非静水圧補正が流速を
                                  !   変えたあと同じ he で mn1 を再構成するため。
                                  !   σ 有効時は he そのもので、断面積換算は含まない)

  real :: he                      ! セル境界の水深
  real :: ge                      ! セル境界での重力加速度
  real :: tae                     ! セル境界での移流項(更新後)
  real :: tg0e, tge, tfe          ! セル境界での重力項、摩擦項
  real :: rne, hhe, vve           ! セル境界での粗度係数、摩擦項用水深、摩擦項用絶対流速
  real :: gve, bbe                ! セル境界での家屋の空隙率、家屋の平均サイズ
  real :: lme                     ! セル境界での付加質量力補正係数
  real :: vue2                    ! セル境界でのuveと直交する方向の流速の二乗
  real :: kfe                     ! 速さの 2 乗に比例する抵抗の係数 (1/m)(f_adaptive_runge = 0。friction_step)
  real :: dve                     ! 摩擦以外の力による、このステップの流速の変化(同上)
  real, parameter :: a(1:4) = [ 4., 3., 2., 1. ]
  real :: hc0, hn0
  real :: hc, hn
  real :: hxc, hxn                ! エッジ水深を作る両セルの水深(時間中心なら半ステップ先の値。§166)
  real :: dtl
  real :: upre                    ! 新しい流速の向きの予測(半陰解法の分子。上流側の頭打ちに使う。§95)
  real :: uac, uan                ! 中心セル・近傍セルへ線 k に沿って入ってくる流れの速さ(f_dry_head_cap = 3)
  integer :: l
  ! 土石流(debris_active。debris_plan.md §2.3-2.4)
  logical :: have_db              ! 運動量への hs 算入の有無
  real :: hsc, hsn, hse           ! 両セル・エッジの土砂柱状量(時刻 n。負値クランプ)
  real :: tgs                     ! 圧力項への hs 寄与(RK 内で不変)
  real :: aye                     ! 降伏減速度 (m/s²)(db_res>=1 のとき > 0)
  real :: cme                     ! エッジの混合体積濃度
  real :: fbe                     ! 江頭層流則の抵抗係数 f_b(db_res=2 かつ C>=cmin)
  real :: hte                     ! エッジの混合流動深(時刻 n。層流則用)
  real :: rme                     ! 1 + s・C(混合密度比 ρm/ρ)
  real :: vv0e                    ! 辺の速さ |V|(下限 p%vv 適用前。降伏停止判定用。§28.11)
  real :: tte                     ! 辺の接線方向の駆動(流動面の勾配の接線成分。降伏停止判定用。§28.16)
  real :: slf                     ! 斜面に沿う摩擦の倍率(f_gravity_correction >= 2 のときだけ > 0。§93)
  real :: ayh                     ! 降伏減速度の水平の値(斜面に沿う倍率の前。停止判定が駆動の向きの倍率を掛ける。§101)
  real :: ayt                     ! 停止判定の降伏の閾値(§28.16・§101)
  real :: fyf, fvf, fv1f          ! 斜面に沿う混合体流動の抵抗の倍率(降伏・速度の 2 乗・掃流状集合流動。§101)
  logical :: fb1                  ! 速度の 2 乗の抵抗が (d/h)^1 の形(高橋・中川の掃流状集合流動。§101)
  real :: gpr                     ! 3 の降伏の垂直応力と停止判定の接線方向の駆動の倍率 g′/g_e(§100。それ以外は 1)
  real :: emr                     ! 侵食・連行で加わる質量の相対的な増加率 ṁ/m の両セルの平均 (1/s。f_dbmom = 1。§129)
  ! 格子の段を越える・落ちる流れ(f_overfall = 1。§201)
  logical :: ovf                  ! この辺で使う(両側のセルの地盤の高さが違う内部の辺)
  logical :: brf                  ! 全壊した破堤口の辺(f_br_flow = 1。§226)。ovf によらず段の縁として扱う
  logical :: bnd                  ! 側方 Neumann の辺の境界の面(相手が鏡像のセル。put_neumann_face)
  real :: rse                     ! 段の縁の割合(step_edge_ratio。0 = 一様な斜面の途中、1 = 段の縁・天端)
  real :: tgpe                    ! tae0 に足してある g′ の補正の力(gp_edge。f_gravity_correction = 3 のとき)
  ! 波→流れ(段 W2。s%wv_flow > 0 のときだけ使う。§90)
  real :: wfe                     ! 辺の外力の成分 F_k/ρ (m2/s2。中心から近傍が正)
  real :: use_                    ! 辺の Stokes 輸送の成分 u^S_k (m/s。wv_flow = 2)
  real :: vvw, vue2w              ! 辺の波・流れの摩擦の速さ (m/s。wv_flow = 2。下限 p%vv)と、
                                  ! そのうち辺に直交する成分の二乗(ルンゲクッタの更新用)

  ! セル境界での物理量を求める
  vve = (s%vv(i,j) + s%vv(in,jn)) / 2       ! 速度の絶対値
  vv0e = vve
  if (allocated(s%rnv)) then
    rne = (s%rnv(i,j) + s%rnv(in,jn)) / 2   ! 動的粗度(定着の植生。§84.8)
  else
    rne = (g%rn(i,j) + g%rn(in,jn)) / 2     ! 粗度係数
  end if
  gve = (s%gv(i,j) + s%gv(in,jn)) / 2       ! 家屋の空隙率
  bbe = (g%bb(i,j) + g%bb(in,jn)) / 2       ! 家屋の平均サイズ
  lme = (s%lm(i,j) + s%lm(in,jn)) / 2       ! 有効慣性係数
  if (gve == 1) bbe = 1.e10                 ! 家屋なしの場合は家屋サイズは大きな値

  ! 摩擦項で使用する流速
  !   静止からの流動開始直後に流速が小さいために摩擦が過小となることを防ぐために
  !   (この現象は正攻法では時間刻みを極めて小さくしないと解消しない)
  vve = max(vve, p%vv)

  ! セル境界での有効重力加速度を計算
  ge = p%gg                                 ! 重力加速度
  if (opt%f_gravity_correction > 0) ge = correct_ge()

  ! 斜面に沿う摩擦の倍率(f_gravity_correction >= 2。§93)。時刻 n の量から辺ごとに 1 回求め、
  ! ルンゲクッタの段の間は変えない。0・1 では 0 のままで、摩擦の文は従来のまま
  slf = 0.0
  if (opt%f_gravity_correction >= 2) slf = slope_fric_factor()

  ! セル境界での底面勾配項(符合は中心セルから近傍セルに向かい正)
  tg0e = -ge * (s%z(in,jn) - s%z(i,j)) / geo%w8dr(k) * gve

  ! セル境界でのuveと直交する流速成分の二乗を計算
  !   ルンゲクッタで流速の絶対値を更新する際に使用する
  vue2 = max(vve**2 - uve0**2, 0.0)

  ! 波→流れ(段 W2。§90): 外力 F = −∇·S(セル中心)の両セル平均を辺の向きへ射影した
  ! F_k/ρ と、GLM の Stokes 輸送の辺の成分 u^S_k(どちらも立ち上げの係数 wv_ramp を
  ! 掛ける)。浅水流の流速は Lagrangian 平均 u^L と読み、摩擦はオイラー流速
  ! u^E = u^L − u^S に作用させる。摩擦の速さは √(|u^E|² + (1.16 u_rms)²)(Ruessink ら
  ! 2001 の波・流れの摩擦。XBeach と同じ)のセル値 s%wvsp(m_wavefield が毎ステップ
  ! 計算)の両セル平均。従来の文はそのまま残し、有効時だけ上書き・補正する(wv_flow = 0 では
  ! 従来の文の並びを変えない形。reference が -Ofast のビルドの値だったときに、分岐の中でも量の
  ! 多い計算を置くと、既存の reference の最終桁がずれたので選んだ。§90。既定のビルドの
  ! reference(§169)では、この理由はもう当たらない。§171.4)
  wfe = 0.0
  use_ = 0.0
  vvw = 0.0
  vue2w = 0.0
  if (s%wv_flow > 0) then
    wfe = s%wv_ramp * 0.5 * ((s%wvfx(i,j) + s%wvfx(in,jn)) * geo%n8x(k) &
                             + (s%wvfy(i,j) + s%wvfy(in,jn)) * geo%n8y(k)) / s%wv_rho
    if (s%wv_flow >= 2) then
      use_ = s%wv_ramp * 0.5 * ((s%wvus(i,j) + s%wvus(in,jn)) * geo%n8x(k) &
                                + (s%wvvs(i,j) + s%wvvs(in,jn)) * geo%n8y(k))
      vvw = max(0.5 * (s%wvsp(i,j) + s%wvsp(in,jn)), p%vv)
      vue2w = max(vvw**2 - (uve0 - use_)**2, 0.0)
    end if
  end if

  ! 中心セルと近傍セルの水深をセット
  hc0 = s%h(i,j)
  hn0 = s%h(in,jn)
  hc = hc0
  hn = hn0

  ! 土石流: 運動量への hs 算入と抵抗則の前計算(RK 内で不変の量。
  ! hs は時刻 n の値 = ステップ頭交換済み。負値(強い乾燥化の名残)は
  ! クランプ。debris_active=偽 なら全て 0 で以降の加算は厳密に不変)
  have_db = s%debris_active
  hse = 0.0
  tgs = 0.0
  aye = 0.0
  fbe = 0.0
  hte = 0.0
  rme = 1.0
  fb1 = .false.
  emr = 0.0
  if (have_db) then
    ! 侵食・連行で加わった質量を静止から加速する分(f_dbmom = 1。§129): 前のステップの calc_debris が書いた
    ! ṁ/m の両セルの平均。半陰の抵抗に足すので、u ← u/(1 + ṁ/m·Δt) = u·m/(m + Δm) になる
    if (allocated(s%dbmr)) emr = 0.5 * (s%dbmr(i,j) + s%dbmr(in,jn))
    hsc = max(s%hs(i,j), 0.0)
    hsn = max(s%hs(in,jn), 0.0)
    hse = (hsc + hsn) / 2
    ! 圧力項への hs 寄与(水面 = z + h + hs。f_pressure_term に整合)
    if (opt%f_pressure_term > 0) tgs = -ge * (hsn - hsc) / geo%w8dr(k) * gve
    if (dbr%db_res > 0) then
      if (hsc + hsn > 0.0) then
        cme = (hsc + hsn) / (hc0 + hn0 + hsc + hsn)
        rme = 1.0 + dbr%db_sgrav * cme
        if (dbr%db_res == 4) then
          ! Voellmy 等価流体(RAMMS/Titan2D 系): 降伏 μ + 乱流項 ge・V²/(ξ・h_t)。
          ! μ は流動体全体の見かけ摩擦(濃度に依らず直接与える — §0)。
          ! 希薄側(C < db_cmin)はマニング+降伏なしに退化(数値的閉じ)
          if (cme >= dbr%db_cmin) then
            aye = ge * dbr%db_mu
            hte = max((hc0 + hn0) / 2 + hse, p%dv)
            ! 乱流項 減速度 ge・V²/(ξ・h_t) を −fbe・vve/(rme・hte) 形に載せる
            ! (fbe = ge・rme/ξ で rme が相殺)。マニング則は置換される
            fbe = ge * rme / dbr%db_xi
          end if
        else if (dbr%db_res == 5) then
          ! 一定停止応力(VolcFlow 型): a_y = τ_y/(ρm・h_t)+マニング合成。
          ! ρm = ρw(1+sC)。希薄側(C < db_cmin)は降伏なしに退化
          if (cme >= dbr%db_cmin) then
            aye = dbr%db_tauy / (db_rhow * rme * max((hc0 + hn0) / 2 + hse, p%dv))
          end if
        else
        ! 降伏減速度: a_y = ge・tanφ・sC/(1+sC)(水中固体重量の底面摩擦を
        ! 混合密度 ρ(1+sC) で除した加速度形。ge は correct_ge 済み =
        ! cos²θ を重力・圧力項と共有)。江頭構成則(db_res=2)はさらに
        ! (C/C*)^{1/5} を乗じる(Morpho2DH 式(17)。n=5 は原式固定)
        aye = ge * dbr%db_tanphi * dbr%db_sgrav * cme / rme
        if (dbr%db_res == 2) then
          aye = aye * (cme / dbr%db_cstar)**db_yexp
          ! 江頭層流則(江頭ら1989 式(25)/Morpho2DH 式(19)):
          !   f_b = (25/4){k_f(1−C)^{5/3}/C^{2/3} + k_d(σ/ρ)(1−e²)C^{1/3}}(h/d)^{−2}
          ! C < cmin の希薄側はマニングで閉じる(層流則は C→0 で発散)。
          ! 混合流動深 hte は時刻 n で固定(RK 内不変。hse と同じ近似)
          if (cme >= dbr%db_cmin) then
            hte = max((hc0 + hn0) / 2 + hse, p%dv)
            fbe = 6.25 * (db_kf * (1.0 - cme)**(5.0/3.0) / cme**(2.0/3.0) &
                          + dbr%db_kcol * cme**(1.0/3.0)) * (dbr%db_d50v / hte)**2
          end if
        else if (dbr%db_res == 3) then
          ! 高橋・中川(1991)石礫型(式(22)-(25)。単一粒径 ρm=ρ):
          !   降伏項の摩擦係数は流動時の tanα' = 0.45(原式固定。tanφ でなく)
          aye = ge * db_tana * dbr%db_sgrav * cme / rme
          hte = max((hc0 + hn0) / 2 + hse, p%dv)
          ! 流動型の自動切替(泥流域 C<cmin または h/d≥30 はマニング=式(4))
          if (cme >= dbr%db_cmin .and. hte < db_hdmud * dbr%db_d50v) then
            if (cme > db_cbl * dbr%db_cstar) then
              ! 石礫型(式(22)第2項): A'・{(1−C)/C}^{2/3}・(dL/h)²
              !   減速度 = A'ρm{...}(dL/h)²V²/(ρT h) → fbe/(rme・hte) 形
              fbe = db_apr * ((1.0 - cme) / cme)**(2.0/3.0) * (dbr%db_d50v / hte)**2
            else if (dbr%db_immexp == 2) then
              ! 掃流状集合流動を (dL/h)² で(db_immexp = 2。developer.md §28.18): 等流の式(1)(3)
              ! (q_T = C h R^{2/3} sin^{1/2}θ、C = 0.7√g R^{5/6}/dL)を等流のつり合い τ = ρT g R sinθ に
              ! 入れた τ = (ρT/0.49)(dL/h)² V²(年報 34 B-2 の x 方向の式(31) と同じ。年報の石礫型の
              ! 式(29)(30) も同じ導き方の形)。斜面に沿う評価の倍率は石礫型と同じ r/cos³θ(fb1 は立てない)
              fbe = rme * (dbr%db_d50v / hte)**2 / db_c49
            else
              ! 掃流状集合流動(式(24)): (ρT/0.49)(dL/h)。ρT/ρT が相殺する
              ! ため rme を fbe に含めて同じ −fbe・vve/(rme・hte) 形に載せる
              ! (新砂防 44(3) 式(24)(25) の印字どおり 1 乗。既定)
              fbe = rme * (dbr%db_d50v / hte) / db_c49
              fb1 = .true.
            end if
          else
            hte = 0.0     ! マニング経路(fbe=0)へ
          end if
        end if
        end if
      end if
    end if
  end if

  ! 曲率項(§28.10): 垂直応力 g_n → g_n + a_c による降伏項の倍率。
  !   a_c は辺の両セルの平均(c/n 対称)。g_n = √(g・ge)(ge = g cos²θ の
  !   Ni 補正下で g cosθ。補正なしなら g)。浮上条件は 0 に切る
  if (dbr%db_curv > 0 .and. aye > 0.0) then
    aye = aye * max(0.0, 1.0 + (dbr%acv(i,j) + dbr%acv(in,jn)) / 2 / sqrt(p%gg * ge))
  end if

  ! 3(水面の勾配の項の g′。§100)では、重力で決まる降伏(クーロン型。f_dbres = 1〜4)の垂直応力も g′ で
  ! 評価する(Yuan ら 2016 と同じ。一定の停止応力 f_dbres = 5 は重力によらない)。駆動と降伏が同じ g′ を
  ! 共有するので、静止の閾値 |∇η| ≤ μ は 2 と同じ。停止判定の接線方向の駆動 tte にも同じ倍率を掛ける(下)
  gpr = 1.0
  if (opt%have_gp .and. have_db) then
    gpr = gp_ratio(s, sx, i, j, k, in, jn)
    if (dbr%db_res /= 5) aye = aye * gpr
  end if

  ! 斜面に沿う混合体流動の抵抗(f_gravity_correction >= 2。developer.md §101)。マニングの摩擦の倍率 slf
  ! (§93)と同じく、抵抗を斜面に沿う速さ |V_s| = r|V| と地盤に直角な厚さ h cos θ で評価し直す倍率を
  ! 掛ける: 降伏(クーロン・Voellmy の μ・一定の停止応力)は 1/(r cos θ)、速度の 2 乗の抵抗(Voellmy の
  ! 乱流項 g V²/(ξ h)・江頭の層流則・高橋・中川の石礫型)は r/cos³θ、掃流状集合流動は r/cos²θ。
  ! 停止判定の閾値には、流れの向きでなく駆動の向きの倍率を掛ける(ayh。下の停止判定)
  if (have_db) then
    ayh = aye
    if (slf > 0.0 .and. (aye > 0.0 .or. fbe > 0.0)) then
      call slope_db_factors(fyf, fvf, fv1f)
      aye = aye * fyf
      if (fb1) then
        fbe = fbe * fv1f
      else
        fbe = fbe * fvf
      end if
    end if
  end if

  ! 格子の段を越える・落ちる流れ(f_overfall = 1。§201): 地盤だけで決まる段の縁の割合と、g′ の補正の力は、
  ! ルンゲクッタの段の間で変わらないので、ここで 1 回求める。側方 Neumann の境界面(相手が鏡像セル。
  ! put_neumann_face が k = 1..8 で呼ぶ)には使わない
  ovf = .false.
  rse = 0.0
  tgpe = 0.0
  if (opt%f_overfall > 0 .and. k <= 4) then
    if (in == i + din(k) .and. jn == j + djn(k) .and. s%z(i,j) /= s%z(in,jn)) then
      ovf = .true.
      rse = step_edge_ratio(g, s, i, j, k, in, jn)
      if (opt%have_gp) tgpe = gp_edge(p, s, sx, i, j, k, in, jn)
    end if
  end if
  ! 全壊した破堤口の辺(f_br_flow = 1。§226)は、f_overfall によらず段の縁(r_s = 1)として、駆動力に静水圧の下限を
  ! 置く。破堤口の底(両側の地盤の高い方)を越える水は、底の高さで水平に抜けるので、重力の補正で、川底と堤内地の
  ! 段が格子幅より高いほど流量が小さくなる(段が格子幅の 3 倍で半分)のを防ぐ。流量の上限は bank_wall の breach_flow が
  ! 掛けるので、crest_flow_cap は使わない。両側の地盤が同じ高さの辺には置かない(水面の勾配の項が下限と同じ大きさ。違いは
  ! 辺に沿う地盤の傾きによる重力の補正だけ)。ただし、水深の勾配を解かない運動波(f_pressure_term = 0)では、その辺の
  ! 駆動力が 0 になり、破堤口が流れなくなるので置く。側方 Neumann の辺まで続く破堤口では、境界の斜めの面も同じに扱う
  ! (put_neumann_face は tae0 に g′ の補正を足さないので、tgpe は 0)
  brf = .false.
  if (chn%have_breach) then
    if (s%z(i,j) /= s%z(in,jn) .or. opt%f_pressure_term == 0) then
      bnd = in /= i + din(k) .or. jn /= j + djn(k)
      brf = breach_share(g, s, i, j, in, jn, bnd) > 0.0
      if (brf) then
        rse = 1.0
        if (opt%have_gp .and. .not. bnd) tgpe = gp_edge(p, s, sx, i, j, k, in, jn)
      end if
    end if
  end if

  ! ルンゲクッタの段数を初期化
  if (f_runge > 0) then
    l = 1                ! ルンゲクッタの場合は1段目から
  else
    l = 4                ! 陽的オイラーの場合は4段目のみを実行
  end if

  ! ルンゲクッタでの更新後流速を初期流速で初期化
  uve1 = uve0

  ! ルンゲクッタのループ
  do while (l <= 4)
    ! セル境界での水深を求める
    he = (hc + hn) / 2
    ! 時間中心(f_time_center = 1。§166): 陽的オイラーの経路では、両セルの半ステップ先の水深(time_center が
    ! ステップの頭に作った sx%hx)から求める。4 段の再計算の経路は、段ごとの仮の水深(最終段は半ステップ先の値)を
    ! 従来どおり使う。従来の文は変えずに、有効時だけ上書きする(無効時の結果を変えないため)
    hxc = hc
    hxn = hn
    if (f_runge == 0 .and. opt%f_time_center > 0) then
      hxc = sx%hx(i,j)
      hxn = sx%hx(in,jn)
      he = (hxc + hxn) / 2
    end if

    ! セル境界での移流項(時刻 n の値で固定。RK 段内の更新は比例形・
    ! アフィン形とも評価のうえ不採用。developer.md §68.19, §68.23)
    tae = tae0

    ! セル境界での重力項(符合は中心セルから近傍セルに向かい正)
    !   土石流有効時は水面勾配に hs を算入(z+h+hs。tgs は RK 内で不変)
    if (opt%f_pressure_term > 0) then
      tge = tg0e - ge * (hn - hc) / geo%w8dr(k) * gve + tgs
    else
      tge = tg0e
    end if
    ! 段の縁の辺の駆動力の下限(f_overfall = 1。§201.3。全壊した破堤口の辺ではいつも。§226)。土石流では流れの深さ
    ! h + hs で(水面 = z + h + hs)
    if (ovf .or. brf) then
      if (have_db) then
        tge = edge_force_floor(tge, tgpe, rse, hc + hsc, hn + hsn, s%z(i,j), s%z(in,jn), p%gg * gve / geo%w8dr(k))
      else
        tge = edge_force_floor(tge, tgpe, rse, hc, hn, s%z(i,j), s%z(in,jn), p%gg * gve / geo%w8dr(k))
      end if
    end if

    ! l段目の時間刻み
    dtl = p%dt / a(l) / lme

    ! セル境界での水深が上流側水深よりも深くならない様に調整(f_hcap_upwind。3 は cap_he_slope)
    !   上流側は新しい流速の向きで決める(developer.md §95)。半陰解法の分母 1 − tfe·dtl は
    !   1 以上(tfe ≤ 0)なので、新しい流速の向きは分子 upre = uve0 + (tae + tge)·dtl(波の外力
    !   があればその項も)の符号で、摩擦より先に決まる。前ステップの流速 uve0 の向きで決めると、
    !   静止から流れ出す辺(uve0 = 0)では頭打ちが掛からず、深いセルに接する薄い水膜からの
    !   流出が両側の平均の水深で運ばれて毎ステップ過大流出の抑制で止められ、向きが反転する
    !   辺では逆の側で頭打ちしていた(§94)。Stokes 輸送の摩擦の項(wv_flow = 2 の −tfe·use_·dtl)
    !   は tfe によるので向きの予測には入れない(独自の簡略化)
    if (opt%f_hcap_upwind > 0) then
      upre = uve0 + (tae + tge) * dtl
      if (s%wv_flow > 0) upre = upre + wfe / max((hc + hn) / 2, p%dv) * dtl
      if (opt%f_hcap_upwind == 3) then
        ! 深く沈んだ斜面を下る辺では、頭打ちをゆるめる(§221)。土石流が有効なら、流れの表面は z + h + hs
        if (have_db) then
          he = cap_he_slope(he, hxc, hxn, upre, uve0, s%z(i,j) + hsc, s%z(in,jn) + hsn, p%gg)
        else
          he = cap_he_slope(he, hxc, hxn, upre, uve0, s%z(i,j), s%z(in,jn), p%gg)
        end if
      else
        he = cap_he_upwind(he, hxc, hxn, upre)
      end if
    end if

    ! 摩擦項で使用する水深
    !   水深が浅い場合に摩擦が過大となることを防ぐために水深の最小値を制限
    !   (土石流有効時は混合流動深 h + hs。hse=0 なら厳密に従来と同値)
    hhe = max(he + hse, p%dv)

    ! セル境界での摩擦項
    !   摩擦項は半陰解法で計算するため、次元が他の項と異なる(値は常に正)。
    !   江頭層流則が有効なエッジ(fbe > 0)ではマニング則を置き換える:
    !   減速度 = f_b・V²/((1+sC)・h_t) → 半陰形 f_b・vve/((1+sC)・h_t)
    !   分母の max(hte, dv) は fbe > 0 のとき恒等(hte は dv 以上で設定済み)。
    !   fbe = 0 の経路では hte = 0 のままで、-Ofast の if 変換が両分岐を
    !   投機評価すると 0 除算の浮動小数点例外(-ffpe-trap=zero)を起こす
    !   ため、値を変えずに除算を安全にする(§63.6 の A1 記録。2026-10-01)
    if (fbe > 0.0) then
      tfe = -fbe * vve / (rme * max(hte, p%dv)) * gve
    else
      tfe = -ge * rne**2 * vve * m_ffactor_calc(opt%ff, hhe) * gve
    end if
    ! 斜面に沿う摩擦(f_gravity_correction = 2。§93): マニングの摩擦だけを、斜面に沿う速さと
    ! 地盤に直角な水深で、g で評価した値に置き換える(既定の文は変えずに上書きする。§90 の注)。
    ! 波・流れの摩擦(wv_flow = 2)の差分の項には掛けない(波浪場を使う海浜の勾配では倍率がほぼ 1。
    ! reference が -Ofast のビルドの値だったときは、その分岐に文を足すと、既定の経路の最終桁が
    ! 波浪場のケースで動いた。§93。既定のビルドの reference(§169)では、この理由はもう当たらない。
    ! §171.4)
    if (slf > 0.0 .and. fbe <= 0.0) tfe = tfe * slf

    ! セル境界での抗力項(家屋群の抗力)
    !   摩擦項と一緒に半陰解法で計算するため、次元が他の項と異なる(値は常に正)。
    !   単位面積あたりの抗力は ½ρ C_D (1−gv)(h/B)|V|V(家屋の数密度 (1−gv)/B² ×
    !   没水した前面積 B·h)で、流速の式ではこれを水柱の質量 ρh で割るので、係数は
    !   (kk·C_D/2)(1−gv)|V|/B(1/s)になり、水深を含まない(h/B が現れるのは、流量
    !   フラックスの式の項を流速で書いたときだけ)。2026-11-12 までここに hhe を掛けて
    !   いて、次元が合わなかった(developer.md §107)
    tfe = tfe - p%kk * p%cd / bbe * (1 - gve) * vve / 2

    ! 樹木・樹林の抵抗(fn_vegdrag1〜3。§188)
    !   辺の両側のセルの係数 R (1/m) を、摩擦と同じ辺の水深 hhe と辺の Manning の n で計算して
    !   平均し、半陰の抗力 R_e·|V| を足す。家屋の抗力と同じく gv を掛けない(単位面積あたりの
    !   力を ρh で割った項)。無効のときは配列がなく、この判定だけが増える
    if (g%nveg > 0) then
      if (s%vl_active) then
        ! 木の流出と倒伏(fn_vegloss。§208): セルの C_D·a に、残っている抵抗の割合 s%vgf を掛ける
        tfe = tfe - 0.5 * (vegdrag_coef(g, i, j, hhe, rne, ge, s%vgf(i,j)) &
                           + vegdrag_coef(g, in, jn, hhe, rne, ge, s%vgf(in,jn))) * vve
      else
        tfe = tfe - 0.5 * (vegdrag_coef(g, i, j, hhe, rne, ge) &
                           + vegdrag_coef(g, in, jn, hhe, rne, ge)) * vve
      end if
    end if

    ! 集積流木の抵抗(fn_dwtrap と f_dwjam = 1。§50.7)
    !   集積を多孔質の障害物として、半陰の抗力 κ0·min(w_e/h_f, φ)·|V| を足す。
    !   κ0 = 2 C_D/(π d (1−φ)³)(1/m)、w_e は辺の両側のセルの集積流木の平均、
    !   min は水柱に入りきらない分が抵抗を増やさないことを表す
    if (s%dw_jam) tfe = tfe - s%dw_jamk * min(0.5 * (s%wj(i,j) + s%wj(in,jn)) / hhe, s%dw_jamphi) * vve

    ! ここまでの抵抗は、どれも速さの 2 乗に比例する(tfe = −K·vve)。その係数 K (1/m)
    kfe = 0.0
    if (opt%fric_step) kfe = -tfe / vve

    ! 土石流の降伏抵抗(db_res>=1)
    !   速度非依存の降伏減速度 a_y を半陰解法に合成(÷|V| で次元を合わせる)
    if (aye > 0.0) tfe = tfe - aye / max(vve, p%vv)

    ! 侵食・連行で加わった質量の加速(f_dbmom = 1。§129)
    if (emr > 0.0) tfe = tfe - emr

    ! 波・流れの摩擦(wv_flow = 2): マニング則の摩擦の速さを vve から vvw へ差し替える
    ! (家屋の抗力・降伏の項は流れの速さ vve のまま)
    if (s%wv_flow >= 2 .and. fbe <= 0.0) tfe = tfe - ge * rne**2 * (vvw - vve) * m_ffactor_calc(opt%ff, hhe) * gve

    ! セル境界での流速(符合は中心セルから近傍セルに向かい正)を更新
    !   摩擦項を半陰解法で計算する(f_adaptive_runge = 0 では、下の friction_step の値で置き換える)
    !   どちらも中心セルから近傍セルに向かい正
    uve1 = (uve0 + (tae + tge) * dtl) / (1 - tfe * dtl)
    ! 波の外力 F_k/(ρ h) を加速度に加え、摩擦は u^E = uve1 − u^S_k に作用させる
    ! (半陰解法: uve1 − uve0 = dtl·(tae + tge + F_k/(ρh) + tfe·(uve1 − u^S_k)))。
    ! F_k/(ρh) の h は両セルの平均水深(流速の符号に依らない)。風上の上限
    ! (cap_he_upwind)を掛けた he を使うと、静止に近い釣り合い(セットアップ)で
    ! 流速の符号の揺らぎごとに外力が切り替わり、行ごとに違う平均の駆動が残って
    ! 循環がゆっくり育つ(§90。W2 の検証で確認)
    if (s%wv_flow > 0) then
      uve1 = (uve0 + (tae + tge + wfe / max((hc + hn) / 2, p%dv)) * dtl - tfe * use_ * dtl) &
             / (1 - tfe * dtl)
    end if
    ! 再計算をしない計算(f_adaptive_runge = 0)では、このステップの中で速くなる分の摩擦も数えた式で解く(§283.25)。
    ! 摩擦が掛かる流速は、波の輸送を除いたオイラー流速 uve − use_(波の結合がなければ use_ = 0)
    if (opt%fric_step) then
      dve = (tae + tge) * dtl
      if (s%wv_flow > 0) dve = dve + wfe / max((hc + hn) / 2, p%dv) * dtl
      uve1 = friction_step(uve0 - use_, dve, kfe * dtl, -tfe * dtl) + use_
    end if

    ! 乾燥セルへ向かうエッジ水深のエネルギー頭による頭打ち(§68.16)
    !   受け手(流向の下流側)が乾燥(h < dd)のとき、運べる水深は送り手の
    !   エネルギー頭 η + u_n²/2g が受け手の地盤 z を超える分まで
    !   (Bernoulli。堰越流の越流水深と同じ考え方)。地盤が水面より低い
    !   通常の前縁では頭打ちが効かず現状と厳密に同じ。超えられないエッジは
    !   流速も 0 にして、再構成・移流に幻の流速が残らないようにする。
    !   移流項が圧力項に勝って水面より高い乾いた地盤へ水が登る漏れ
    !   (§68.15 の掘込水路の発散)を物理条件で塞ぐ
    !   f_dry_head_cap = 2(§108): 受け手が濡れていても、受け手の地盤が送り手の水位より
    !   高ければ(z_受 > z_送 + h_送)同じ頭打ちを掛ける。河岸のセルが薄く濡れると 1 の
    !   頭打ちが外れ、水位が河岸より低い河道の水が、移流項で生じたエッジ流速 × 両側の
    !   平均水深で河岸へ登る(§50.9)のを塞ぐ。受け手の地盤が送り手の水位より低い
    !   (水に浸かった段)ときは掛けない(地盤の高低だけを条件にすると、濡れた斜面を
    !   登る流れ全般に効いて、波の伝播や潮の遡上が変わる。§108 の試験)。送り手の水位が
    !   受け手の地盤のすぐ下にあるときは、頭打ちの値を「頭打ちなし」へ向けてつなぐ(1 ステップで
    !   水位が境目をまたがない勾配。つなぎがないと、効く・効かないを数ステップごとに行き来する。
    !   cap_he_wet と §108.9)
    !   2 の分岐は、従来の 2 つの分岐(受け手が乾燥)の後ろに別の手続きで置く(reference が -Ofast の
    !   ビルドの値だったときに選んだ形。従来の分岐の条件に同じ和 z + h を書き足すと、-Ofast が頭打ちの
    !   式の足し算の順序を変え、1 の結果が最終桁で動いた。丸めに敏感な遡上の検定で確認。§108.4。
    !   既定のビルドの reference(§169)では、この理由はもう当たらない。§171.4)
    !   f_dry_head_cap = 3(§110.24): 登る辺(受け手の地盤が送り手の地盤より高い辺)を、受け手の
    !   乾湿によらず、送り手へ入ってくる流れの速度水頭も数えたエネルギー頭と、調和平均の下限で
    !   頭打ちする(cap_he_climb。1・2 の 3 つの分岐を置き換える)
    if (opt%f_dry_head_cap >= 3) then
      call cap_approach(p, s, sx, i, j, k, in, jn, uac, uan)
      if (have_db) then
        he = cap_he_climb(he, uve1, hc + hsc, hn + hsn, s%z(i,j), s%z(in,jn), p%gg, uac, uan)
      else
        he = cap_he_climb(he, uve1, hc, hn, s%z(i,j), s%z(in,jn), p%gg, uac, uan)
      end if
      if (he <= 0.0) uve1 = 0.0
    else if (opt%f_dry_head_cap > 0) then
      if (uve1 > 0.0 .and. hn < p%dd) then
        he = min(he, max(s%z(i,j) + hc + uve1**2 / (2 * p%gg) - s%z(in,jn), 0.0))
        if (he <= 0.0) uve1 = 0.0
      else if (uve1 < 0.0 .and. hc < p%dd) then
        he = min(he, max(s%z(in,jn) + hn + uve1**2 / (2 * p%gg) - s%z(i,j), 0.0))
        if (he <= 0.0) uve1 = 0.0
      else if (opt%f_dry_head_cap >= 2) then
        ! 土石流が有効なら、送り手の水位は流れの表面 z + h + hs(圧力項と同じ。hsc・hsn は時刻 n の値)。
        ! 水深 h だけで判定すると、固体の厚い流れが、流れの表面より低い地盤へも進めなくなる
        ! (test/volcano の平坦部の堆積が 44 mm → 3 mm。§108.7)
        if (have_db) then
          he = cap_he_wet(he, uve1, hc + hsc, hn + hsn, s%z(i,j), s%z(in,jn), p%gg, &
                          cap_m2(i, j, k, s%gv(i,j)), cap_m2(in, jn, k, s%gv(in,jn)))
        else
          he = cap_he_wet(he, uve1, hc, hn, s%z(i,j), s%z(in,jn), p%gg, &
                          cap_m2(i, j, k, s%gv(i,j)), cap_m2(in, jn, k, s%gv(in,jn)))
        end if
        if (he <= 0.0) uve1 = 0.0
      end if
    end if
    ! 1 セルの天端へ登る辺の流量の頭打ち(f_overfall = 1。§201.4)。送り手へ入ってくる流れの速さは、登る辺の
    ! エッジ水深の頭打ち(f_dry_head_cap >= 3)が求めた値を使う
    if (ovf .and. .not. brf) then
      if (opt%f_dry_head_cap < 3) call cap_approach(p, s, sx, i, j, k, in, jn, uac, uan)
      if (have_db) then
        call crest_flow_cap(g, s, i, j, k, in, jn, hc + hsc, hn + hsn, he + hse, uac, uan, p%gg, uve1)
      else
        call crest_flow_cap(g, s, i, j, k, in, jn, hc, hn, he, uac, uan, p%gg, uve1)
      end if
    end if
    ! 送り手(流向の上流側)が完全に乾いた(h <= 0)エッジは流速・流量を 0 に
    ! する(§68.31)。壁なし幅モードの河道—乾いた堤内地エッジでは、高い地盤
    ! から河道へ向く圧力勾配が毎ステップ流速を生み、過大流出の抑制が
    ! cor = 0 で零化していた(結果は同値だが ex_flux / Runge の計数が壁エッジ
    ! 数で埋まり、RK 再計算が無駄になる)。符号つきゼロは抑制の uve1·0 と
    ! 同じにして出力の表記も揃える。流量 0 で流速だけ残るエッジ(he = 0)も
    ! 同時に零化される(再構成・移流に幻の流速を残さない)
    if (uve1 > 0.0 .and. s%h(i,j) <= 0.0) uve1 = sign(0.0, uve1)
    if (uve1 < 0.0 .and. s%h(in,jn) <= 0.0) uve1 = sign(0.0, uve1)
    ! 面流束 = 流速 × 断面積(単位幅あたり)。σ(断面形 §26)有効時は矩形
    ! 換算水深 vh = ∫σ dh(断面積/W)を使う(両セルの D で評価した平均。
    ! σ 非適用セルは sect_v が恒等)。真の水深 h で流すと貯留 W·vh に対して
    ! 通水能が (m+1) 倍になり、段落ち・自由流出で終端セルが抜け切って
    ! 発散する(§68.27・§68.28。2026-10-04 に u·h から変更)
    if (sct%have_sect) then
      mne1 = uve1 * 0.5 * (sect_v(he, sct%sdep(i,j), sct%sfl(i,j)) + sect_v(he, sct%sdep(in,jn), sct%sfl(in,jn)))
    else
      mne1 = uve1 * he
    end if
    ! 家屋の空隙率(fn_gv。§148): 運動方程式は空隙の中の流速の式なので、辺の流量は u·h_e に辺の
    ! 通過率(両側のセルの空隙率の調和平均)を掛けた量。連続式・輸送物質・セル流量はこの流量を使う
    if (chn%have_gvw) mne1 = mne1 * gv_edge(s, i, j, in, jn)

    ! 土石流の降伏判定(動き出し・停止): 低速かつ駆動(移流+重力)が
    ! 降伏減速度以下なら静止を維持する(半陰解法の漸近だけでは完全静止に
    ! ならないための明示的な零化。debris_plan.md §2.3)。
    !   低速の判定は辺の**速さ** |V|(vv0e)で行う。辺の法線成分 uve0 で
    !   判定すると、速い一方向流の横断方向の辺(法線成分 ≈ 0、横断駆動 <
    !   a_y)が毎ステップ零化され、行間の質量交換が凍結して横断方向に
    !   一様にならない(§28.11 の実バグ)。Coulomb 降伏は速度ベクトルの
    !   大きさに対する条件で、動いている流れの一成分には掛からない
    !   駆動の大きさは、辺の法線成分(移流+重力。辺の差分)と、流動面の勾配の両セル平均を
    !   辺の接線へ射影した成分を合わせて求める(§28.16。法線成分だけで比べると、斜めの辺が
    !   止められて流動の組み立ての速さが小さく出て、動いている辺の降伏摩擦 a_y/|V| が過大に
    !   なり、動き出しの勾配が a_y の最大 √2 倍に高く出て、その値が斜面の向きで変わった)
    if (aye > 0.0) then
      if (vv0e < dbr%db_vstop) then
        tte = ge * gve * ((dbr%gsx(i,j) + dbr%gsx(in,jn)) * geo%n8y(k) &
                          - (dbr%gsy(i,j) + dbr%gsy(in,jn)) * geo%n8x(k)) / 2
        ! 3 では法線方向の駆動(tae + tge)が g′ なので、接線方向も g′ に揃える(§100)
        if (opt%have_gp) tte = tte * gpr
        ! 閾値: 動き出す向き = 駆動の向き(辺の法線成分 tae + tge、接線成分 −tte)の、斜面に沿う降伏の倍率
        ! (f_gravity_correction >= 2。§101。一様な斜面では最急勾配の向きで 1)
        ayt = ayh
        if (slf > 0.0) ayt = ayh * yield_dir_factor(tae + tge, -tte)
        if ((tae + tge)**2 + tte**2 <= ayt**2) then
          uve1 = 0.0
          mne1 = 0.0
        end if
      end if
    end if

    ! これ以降はルンゲクッタ最終段(陽的オイラー)では不要
    if (l >= 4) exit

    ! ルンゲクッタの次段のために流速の絶対値と水深を更新
    !   移流項はルンゲクッタのループに含まれないため精度は陽的オイラーのまま
    block
      integer :: kk
      real :: mnec, mnen
      real :: fwc, fwn
      real :: winvc, winvn
      integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
      real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]
      ! セル境界での流速の絶対値を更新(波・流れの摩擦の速さはオイラー流速の成分で)
      vve = sqrt(uve1**2 + vue2)
      if (s%wv_flow >= 2) vvw = sqrt((uve1 - use_)**2 + vue2w)

      ! 河道幅有効時のセル平面積率の逆数(無効時は 1.0 の乗算で厳密に不変)
      winvc = 1.0
      winvn = 1.0
      if (chn%have_width) then
        winvc = 1.0 / chn%wfrac(i,j)
        winvn = 1.0 / chn%wfrac(in,jn)
      end if

      ! 仮の水深を更新
      !   式の詳細は連続式を解くルーチン内のコメントを参照のこと
      if (sct%have_sect .and. f_sect_rk) then
        ! σ 有効(かつ RK 再評価オン)時: vh 増分を積算してから逆変換する
        ! (§26。f_sect_rk=.false. なら下の従来経路=RK 中は矩形近似)
        block
          real :: dvc, dvn
          dvc = 0.0
          dvn = 0.0
          do kk = 1, 8
            mnec = sign_e(kk) * sx%mn(ke(kk),i+die(kk),j+dje(kk))
            mnen = sign_e(kk) * sx%mn(ke(kk),in+die(kk),jn+dje(kk))
            if (kk == k) mnec = mne1
            if (kk == 9 - k) mnen = -mne1
            fwc = 1.0
            fwn = 1.0
            if (chn%have_frw) then
              fwc = chn%frw(ke(kk),i+die(kk),j+dje(kk))
              fwn = chn%frw(ke(kk),in+die(kk),jn+dje(kk))
            end if
            if (chn%have_fwd) then
              fwc = fwc * chn%fwd(ke(kk),i+die(kk),j+dje(kk))
              fwn = fwn * chn%fwd(ke(kk),in+die(kk),jn+dje(kk))
            end if
            dvc = dvc + mnec * geo%mn2dh(kk) * fwc * winvc / s%gv(i,j) / a(l)
            dvn = dvn + mnen * geo%mn2dh(kk) * fwn * winvn / s%gv(in,jn) / a(l)
          end do
          hc = sect_hinv(sect_v(hc0, sct%sdep(i,j), sct%sfl(i,j)) - dvc, sct%sdep(i,j), sct%sfl(i,j))
          hn = sect_hinv(sect_v(hn0, sct%sdep(in,jn), sct%sfl(in,jn)) - dvn, sct%sdep(in,jn), sct%sfl(in,jn))
        end block
      else
      hc = hc0       ! 中心セルの水深
      hn = hn0       ! 近傍セルの水深
      do kk = 1, 8
        ! 中心セルと近傍セルの方位kkにおける流量
        !   前ステップ確定値(無印mn)を参照する。更新中のmn1を読むと
        !   スレッドタイミング依存のデータ競合になる(developer.md §8)
        mnec = sign_e(kk) * sx%mn(ke(kk),i+die(kk),j+dje(kk))   ! 中心セルからそのkk近傍への流量
        mnen = sign_e(kk) * sx%mn(ke(kk),in+die(kk),jn+dje(kk)) ! 近傍セルからそのkk近傍への流量
        ! 方位k(近傍セルでは方位9-k)は今回更新された流量
        if (kk == k) mnec = mne1
        if (kk == 9 - k) mnen = -mne1     ! 近傍セルの流出量は中心セルの流出量の逆符号
        ! 通過幅係数有効時はエッジ別係数を乗じる(無効時は 1.0 の
        ! 乗算で厳密に不変)
        fwc = 1.0
        fwn = 1.0
        if (chn%have_frw) then
          fwc = chn%frw(ke(kk),i+die(kk),j+dje(kk))
          fwn = chn%frw(ke(kk),in+die(kk),jn+dje(kk))
        end if
        if (chn%have_fwd) then
          fwc = fwc * chn%fwd(ke(kk),i+die(kk),j+dje(kk))
          fwn = fwn * chn%fwd(ke(kk),in+die(kk),jn+dje(kk))
        end if
        ! 仮の水深を更新
        hc = hc - mnec * geo%mn2dh(kk) * fwc * winvc / s%gv(i,j) / a(l)
        hn = hn - mnen * geo%mn2dh(kk) * fwn * winvn / s%gv(in,jn) / a(l)
      end do
      end if
    end block

    ! 段数を更新して次の段へ
    l = l + 1
  end do

  ! 最終段のエッジ水深を返す(mne1 = uve1·he の he)
  hee = he

contains
  !--------------------------------------------------------------------
  ! 摩擦を含む 1 ステップの流速の更新(f_adaptive_runge = 0。§283.25)
  !   摩擦以外の力による加速 G と、速さの 2 乗に比例する抵抗の係数 K を、ステップの間は一定とみなした式
  !     du/dt = G − K|u|u
  !   を解く。G が流れと同じ向きのとき、解は、定常の流速 U = √(G/K) と T = tanh(Δt √(GK)) で
  !     u1 = (u0 + U T)/(1 + u0 T/U)
  !   となる。tanh x を x/√(1 + x²) で置き換えると
  !     u1 = (r u0 + G Δt)/(r + K u0 Δt)、 r = √(1 + G Δt · K Δt)
  !   1 ステップの中で速くなる分の摩擦が入るので、静止からの動き出しでも、流速が U を超えない(エッジごとに
  !   1 方向の流れとして解くので、流れの向きから角度 θ だけずれたエッジは、静止からの 1 ステップ目だけ、
  !   つり合いの U cosθ でなく U √cosθ になる)。r = 1 にすると、前のステップの速さで摩擦を決める半陰解法に
  !   なる(動き出しの摩擦が足りず、急な斜面の薄い流れの 1 ステップ目の流速が、定常の流速の何倍にもなる。
  !   §283.19)。定常の流れ(G = K u0²)は、どちらの式でも変わらない。
  !   G が流れと逆向きのとき: このステップの中で向きが変わらなければ、減速だけなので r = 1。向きが変わるときは、
  !   止まった後の加速の分 |u0 + G Δt| を、静止から動き出すときの G Δt とみなして r を決める。
  !   分母の K u0 Δt には、前のステップの速さ |V| で決めた抵抗の合計(降伏など、速さの 2 乗に比例しない抵抗も
  !   含む)を使う。tanh の置き換えと、向きが変わるときの扱いは ENCflow 独自の簡略化
  !--------------------------------------------------------------------
  pure real function friction_step(u0, dv, kdt, rdt) result(u1)
    real, intent(in) :: u0        ! 前のステップの流速
    real, intent(in) :: dv        ! 摩擦以外の力による流速の変化 G Δt
    real, intent(in) :: kdt       ! 速さの 2 乗に比例する抵抗の係数 × 時間刻み K Δt (s/m。0 以上)
    real, intent(in) :: rdt       ! 前のステップの速さで決めた抵抗の合計 × 時間刻み(無次元。0 以上)
    real :: r
    if (u0 * dv >= 0.0) then
      r = sqrt(1.0 + abs(dv) * kdt)
      u1 = (r * u0 + dv) / (r + rdt)
    else
      r = sqrt(1.0 + max(abs(dv) - abs(u0), 0.0) * kdt)
      u1 = (u0 + dv) / (r + rdt)
    end if
  end function

  !--------------------------------------------------------------------
  ! 重力加速度を急勾配地形に合わせて調整: g_e = g cos²θ = g / (1 + |∇z|²)
  !   Ni, Y., Cao, Z., & Liu, Q. (2019). 
  !     Mathematical modeling of shallow-water flows on steep slopes.
  !     Journal of Hydrology and Hydromechanics, 67(3), 252–259. DOI:10.2478/johh-2019-0012
  !   θ は地盤の傾斜角(地盤の法線と鉛直のなす角。最急勾配の向きの角)で、辺の向きによらない。
  !   |∇z|² は、辺の法線成分(辺の差分)と、両セルの地盤の勾配(gravity_prepare の minmod)の
  !   平均を辺の接線へ射影した成分の二乗和(developer.md §91。2026-11-04 まで、辺の法線成分だけで
  !   求めていたため、斜面に斜めの辺で g_e が大きく出ていた)
  function correct_ge() result(ge_corr)
    real :: ge_corr
    real :: szn, szt
    if (vve > 0) then
      szn = (s%z(in,jn) - s%z(i,j)) / geo%w8dr(k)
      szt = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8y(k) - (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8x(k)) / 2
      ge_corr = ge / (1.0 + szn**2 + szt**2)
    else
      ge_corr = ge
    end if
  end function

  !--------------------------------------------------------------------
  ! 斜面に沿う摩擦の倍率(f_gravity_correction = 2。developer.md §93)
  !   マニングの底面せん断を、斜面に沿う速さ |V_s| = |V| √(1 + (V̂·∇z)²) と地盤に直角な水深
  !   h_n = h cos θ で評価し(τ_b/ρ = g n² |V_s|²/h_n^{1/3})、斜面の面積 1/cos θ に掛かる力を
  !   水平面積あたりに直すと、水平流速 V の減速度は g n² |V_s| V/h_n^{4/3} になる(本書の導出は
  !   docs/users_guide/steep_slope.md §2.3)。1 の摩擦 g_e n² |V| u/h^{4/3}(g_e = g/(1 + |∇z|²))に対する
  !   倍率 (1 + |∇z|²)^{5/3} √(1 + (V̂·∇z)²) を返す。∇z は両セルの地盤の勾配(minmod。
  !   gravity_prepare)の平均 = 場の勾配で、法線成分も辺の差分(correct_ge の s_n)ではなくこれから
  !   求める(流砂のせん断の倍率 slope_shear_factor と同じ勾配)。平面の斜面では辺の差分と一致して
  !   等流は斜面に沿う式になり、1 辺だけの段(壁・縁石・DEM の段)では minmod がほぼ 0 なので倍率は
  !   ほぼ 1(1 と同じ扱い。斜面の薄層流の幾何を段に当てはめない。§93)。V̂ は両セルの時刻 n の流速の
  !   平均の向きで、流れがなければ辺の法線の向き(その辺の流速だけが動き出すため)。斜面に沿う等流は
  !   u_s = h_n^{2/3} sin^{1/2}θ / n(Chow 1959。Van Emelen ら 2014 の MSW)になる
  !--------------------------------------------------------------------
  function slope_fric_factor() result(f)
    real :: f
    real :: szn, szt, ub, vb, vn, vt, vb2, gzv2
    szn = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8x(k) + (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8y(k)) / 2
    szt = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8y(k) - (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8x(k)) / 2
    ub = (s%u(i,j) + s%u(in,jn)) / 2
    vb = (s%v(i,j) + s%v(in,jn)) / 2
    vn = ub * geo%n8x(k) + vb * geo%n8y(k)          ! 平均流速の辺の法線成分
    vt = ub * geo%n8y(k) - vb * geo%n8x(k)          ! 同じく接線成分(t = (n_y, −n_x))
    vb2 = vn**2 + vt**2
    if (vb2 > 0.0) then
      gzv2 = (vn * szn + vt * szt)**2 / vb2          ! (V̂·∇z)²
    else
      gzv2 = szn**2
    end if
    f = (1.0 + szn**2 + szt**2)**(5.0 / 3.0) * sqrt(1.0 + gzv2)
  end function

  !--------------------------------------------------------------------
  ! 斜面に沿う混合体流動の抵抗の倍率(f_gravity_correction >= 2。developer.md §101)
  !   斜面に沿う抵抗の応力 τ(−V̂_s の向き。V_s は斜面に沿う速度)を水平の流速の半陰の係数に直すと
  !   F = −τ/(ρ_m h_n |V_s|)(h_n = h cos θ。§93 のマニングと同じ導出)。r = |V_s|/|V| = √(1 + (V̂·∇z)²)、
  !   cos²θ = 1/(1 + |∇z|²) として、現状の水平の形(g_e = g cos²θ、|V|、h)に対する倍率は
  !     fy  = √(1 + |∇z|²)/r       = 1/(r cos θ)  降伏(a_y = g_e μ' の重力形、一定の停止応力 τ_y/(ρ_m h))
  !     fv  = (1 + |∇z|²)^{3/2} r  = r/cos³θ      Voellmy の乱流項(g_e → g)、江頭の層流則・高橋・中川の石礫型
  !                                               (f_b ∝ (d/h)² の h → h_n)
  !     fv1 = (1 + |∇z|²) r        = r/cos²θ      高橋・中川の掃流状集合流動(f ∝ d/h)
  !   最急勾配の向きの流れ(r = 1/cos θ)では fy = 1・fv = 1/cos⁴θ・fv1 = 1/cos³θ、等高線に沿う流れ(r = 1)
  !   では fy = 1/cos θ。∇z と V̂ は slope_fric_factor と同じ(場の勾配 = 両セルの minmod の平均、両セルの
  !   流速の平均の向き。流れがなければ辺の法線の向き)。1 辺だけの段では場の勾配がほぼ 0 で倍率はほぼ 1
  !--------------------------------------------------------------------
  subroutine slope_db_factors(fy, fv, fv1)
    real, intent(out) :: fy, fv, fv1
    real :: szn, szt, ub, vb, vn, vt, vb2, gzv2, g2, rr
    szn = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8x(k) + (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8y(k)) / 2
    szt = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8y(k) - (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8x(k)) / 2
    ub = (s%u(i,j) + s%u(in,jn)) / 2
    vb = (s%v(i,j) + s%v(in,jn)) / 2
    vn = ub * geo%n8x(k) + vb * geo%n8y(k)
    vt = ub * geo%n8y(k) - vb * geo%n8x(k)
    vb2 = vn**2 + vt**2
    if (vb2 > 0.0) then
      gzv2 = (vn * szn + vt * szt)**2 / vb2
    else
      gzv2 = szn**2
    end if
    g2 = szn**2 + szt**2
    rr = sqrt(1.0 + gzv2)
    fy = sqrt(1.0 + g2) / rr
    fv1 = (1.0 + g2) * rr
    fv = fv1 * sqrt(1.0 + g2)
  end subroutine

  !--------------------------------------------------------------------
  ! 停止判定の降伏の倍率(f_gravity_correction >= 2。developer.md §101): 動き出す向き = 駆動の向き
  ! d = (dn, dt)(辺の法線・接線の成分。t = (n_y, −n_x))の、斜面に沿う降伏の倍率
  ! √(1 + |∇z|²)/√(1 + (d̂·∇z)²)。一様な斜面では駆動が最急勾配の向きなので 1(閾値 tan θ = μ は変わらない)
  !--------------------------------------------------------------------
  function yield_dir_factor(dn, dt) result(f)
    real, intent(in) :: dn, dt
    real :: f
    real :: szn, szt, d2, gzd2
    szn = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8x(k) + (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8y(k)) / 2
    szt = ((sx%gzx(i,j) + sx%gzx(in,jn)) * geo%n8y(k) - (sx%gzy(i,j) + sx%gzy(in,jn)) * geo%n8x(k)) / 2
    d2 = dn**2 + dt**2
    if (d2 > 0.0) then
      gzd2 = (dn * szn + dt * szt)**2 / d2
    else
      gzd2 = szn**2
    end if
    f = sqrt((1.0 + szn**2 + szt**2) / (1.0 + gzd2))
  end function

end subroutine


!----------------------------------------------------------------------
! セルの流出の合計による過大な流出の抑制の、辺を縮める段(developer.md §94)
!   calc_kth_momentum と put_bc_faces の抑制は辺ごと(その辺の流出だけで水量を
!   超えるか)なので、複数の辺から同時に出ると合計がセルの水量を超えて、連続式の
!   後の水深が負になりうる(dd 未満の水膜が深いセルに接し、斜めの 2 辺がそれぞれ
!   水量をわずかに下回る流出を持つ例。§94)。continuous が連続式と同じ換算・同じ
!   飛ばす辺でセルの流出の合計 O を求め、O が水量 h(σ 有効時は矩形換算水深)以上の
!   セルに率 r = max(h − dd, 0)/O を置く(辺ごとの抑制と同じく dd を残す。辺の向きに
!   よる偏りを作らないよう、流出する辺はすべて同率。それ以外のセルは 1)。率は呼び出し
!   側がハロ交換する(帯の境界の辺は風上のセルが隣のランクのことがある)。
!   ここでは、自帯のセルが使う辺(エッジ行 js−1..je)ごとに、風上(流出する側)のセルの
!   率を流量 mn1 と流速 uv に掛ける。辺の両側で同じ値になるので保存は保たれる。各辺を
!   書くのは 1 回だけ(行 je・列 ie・成分 k の反復)なので OpenMP の競合はない。縮める
!   セルが自帯にもハロ行にもなければ何もせず scaled = 偽(呼び出し側は連続式を解き直さ
!   ない = 抑制が働かないステップの追加の計算は率の判定とハロ交換だけ)
!----------------------------------------------------------------------
subroutine scale_cell_outflow(g, sx, own_any, scaled)
  type(t_geoinfo), intent(in) :: g
  type(t_enc_status), intent(inout) :: sx
  logical, intent(in) :: own_any      ! 自帯に率 < 1 のセルがある(continuous の nlim > 0)
  logical, intent(out) :: scaled      ! 縮める段を実行した(連続式を解き直す)

  integer :: i, k, ie, je, i1, i2, jc, in, jn
  real :: mne, r

  scaled = own_any
  if (.not. scaled .and. dcp%js - 1 >= dcp%jsh) scaled = any(sx%rout(:, dcp%js-1) < 1.0)
  if (.not. scaled .and. dcp%je + 1 <= dcp%jeh) scaled = any(sx%rout(:, dcp%je+1) < 1.0)
  if (.not. scaled) return
  !$omp parallel do schedule(dynamic) private(i, k, ie, je, i1, i2, jc, in, jn, mne, r) &
  !$omp   default(none) shared(dcp, g, sx)
  do je = dcp%js - 1, dcp%je
    call edge_row_span(g, je, i1, i2)
    do ie = i1, i2
      do k = 1, 4
        mne = sx%mn1(k,ie,je)
        if (mne == 0.0) cycle
        i = ie - die(k)              ! この辺を書くセル(流量は (i,jc) → (in,jn) が正)
        jc = je - dje(k)
        in = i + din(k)
        jn = jc + djn(k)
        if (mne > 0.0) then
          r = rate(i, jc)
        else
          r = rate(in, jn)
        end if
        if (r < 1.0) then
          sx%mn1(k,ie,je) = mne * r
          sx%uv(k,ie,je) = sx%uv(k,ie,je) * r
        end if
      end do
    end do
  end do
  !$omp end parallel do

contains

  ! 風上のセルの率(確保範囲外・領域外は 1 = 縮めない。海セルは continuous で 1 のまま)
  real function rate(ii, jj)
    integer, intent(in) :: ii, jj
    rate = 1.0
    if (ii < dcp%ish .or. ii > dcp%ieh .or. jj < dcp%jsh .or. jj > dcp%jeh) return
    if (g%x(ii,jj) <= 0) return
    rate = sx%rout(ii,jj)
  end function

end subroutine


!----------------------------------------------------------------------
! 連続式による水深の更新と平均流速・流量の計算
!----------------------------------------------------------------------
subroutine continuous(p, g, s, sx, nlim)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(out) :: nlim     ! 流出の合計が水量以上の自帯のセルの数(§94。rout 無効なら 0)

  integer :: i, j, k
  integer :: in, jn, ie, je
  real :: uve, mne
  real :: dh
  real :: fw, winv
  real :: mnmax
  real :: outf, hv                 ! セルの流出の合計と水量(§94)
  logical :: have_rout
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]

  ! セルの流出の合計による過大な流出の抑制(§94)の率を同じループで求めるか
  have_rout = allocated(sx%rout)
  nlim = 0
  !$omp parallel do schedule(dynamic) private(i, j, k, in, jn, ie, je, uve, mne, dh, fw, winv, mnmax, outf, hv) &
  !$omp reduction(+:nlim) &
  !$omp   default(none) shared(dcp, g, have_rout, sx, s, sct, chn, p, bcs, geo)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (have_rout) sx%rout(i,j) = 1.0
      if (g%sw(i,j) > 0) cycle
      if (g%x(i,j) <= 0) cycle
      s%u(i,j) = 0
      s%v(i,j) = 0
      s%m(i,j) = 0
      s%n(i,j) = 0
      ! σ 有効時は h1 を矩形換算水深 vh で初期化(非適用セルは恒等。§26)
      if (sct%have_sect) then
        sx%h1(i,j) = sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
      else
        sx%h1(i,j) = s%h(i,j)
      end if
      ! 河道幅有効時のセル平面積率の逆数(無効時は 1.0 の乗算で厳密に不変)
      winv = 1.0
      if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
      mnmax = 0
      outf = 0.0
      ! 対象セルi,jの8近傍全ての水の流出入を計算し平均流量・流速と水位を更新する
      s%ddir1(i,j) = 0
      s%ddir8(i,j) = 0
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) > 0) then
          ! ここでddと比較するのは前時間ステップでの値hでなければならない
          ! そのためこのループ内でhを直接更新してはいけない
          if (s%h(i,j) < p%dd .and. s%h(in,jn) < p%dd) cycle
        else
          ! 開いた辺の境界面は取り込む(流出が h1 と u,v,m,n に乗る)。
          ! 枠外近傍の s%h は確保範囲外のため dd 判定はしない
          ! (乾燥時は boundary_uvmn が 0 を書いており寄与も 0)
          if (.not. bcs%have_open_bc) cycle
          if (.not. bc_open_face(in, jn)) cycle
        end if
        ! 中心セルi,jから見たk近傍の境界フラックスのインデックス
        ie = i + die(k)
        je = j + dje(k)
        ! 境界での流速と流量を求める(中心から近傍に向かい正)
        !   近傍5~8は隣接するセルから見た(9-k)近傍に相当する(向きは逆)
        uve = sign_e(k) * sx%uv(ke(k),ie,je)
        mne = sign_e(k) * sx%mn1(ke(k),ie,je)
        ! 通過幅係数有効時はエッジ別係数を乗じる(無効時は 1.0 の
        ! 乗算で厳密に不変。質量換算と平均量の重みを同時に補正する)
        fw = 1.0
        if (chn%have_frw) fw = chn%frw(ke(k),ie,je)
        if (chn%have_fwd) fw = fw * chn%fwd(ke(k),ie,je)
        ! 水深の減少量(m)に換算
        !   家屋占有率が0.0で無い場合はここで補正係数を乗じる。
        !   河道幅有効時は平面積率 wfrac の逆数 winv も乗じる
        dh = mne * geo%mn2dh(k) * fw * winv / s%gv(i,j)
        ! 水深を更新
        sx%h1(i,j) = sx%h1(i,j) - dh
        ! 流出の合計(§94。h1 とは別に足すので h1 の演算列は変わらない)
        if (dh > 0.0) outf = outf + dh
        ! セル中心の平均流速・流量への寄与分を加算
        s%u(i,j) = s%u(i,j) + uve * (geo%w8mx(k) * fw)
        s%v(i,j) = s%v(i,j) + uve * (geo%w8my(k) * fw)
        s%m(i,j) = s%m(i,j) + mne * (geo%w8mx(k) * fw)
        s%n(i,j) = s%n(i,j) + mne * (geo%w8my(k) * fw)
        ! 流下方向を判定
        !if (mne > mnmax) s%ddir1(i,j) = 2**k             ! 最大流出方向
        if (mne > mnmax) then
          s%ddir1(i,j) = 2**k             ! 最大流出方向
          mnmax = mne
        end if
        if (dh > 0) s%ddir8(i,j) = s%ddir8(i,j) + 2**k   ! 全ての流出方向
      end do
      ! 流出の合計が水量(σ 有効時は矩形換算水深)以上なら、流出する辺をすべて同じ率
      ! max(h − dd, 0)/O で縮める率を置く(縮めるのは呼び出し側の scale_cell_outflow。§94)
      if (have_rout .and. outf > 0.0) then
        hv = s%h(i,j)
        if (sct%have_sect) hv = sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
        if (hv - outf <= 0.0) then
          sx%rout(i,j) = max(hv - p%dd, 0.0) / outf
          nlim = nlim + 1
        end if
      end if
      ! 河道幅有効セルは u,v をセル方向別通水率で正規化する(vv・摩擦・
      ! 抗力・移流が河道内流速を見る。m,n は流量積分の意味論を保つため
      ! 正規化しない=フラックス測線の実流量が保たれる条件。§18)
      ! σ 有効時はここでは正規化しない: この後の boundary_h・dam が h1 を
      ! さらに更新するため、確定水深 h(n+1) の σ で complete が正規化する
      ! (u,v と h の時刻整合、かつ restore_uvmn が保存 h から厳密に
      ! 再現できる条件。§26)
      if (chn%have_width .and. .not. sct%have_sect) then
        if (chn%have_cwd) then
          s%u(i,j) = s%u(i,j) / chn%cwxd(i,j)
          s%v(i,j) = s%v(i,j) / chn%cwyd(i,j)
        else
          s%u(i,j) = s%u(i,j) / chn%cwx(i,j)
          s%v(i,j) = s%v(i,j) / chn%cwy(i,j)
        end if
      end if
    end do
  end do
  !$omp end parallel do

end subroutine


!----------------------------------------------------------------------
! エッジ行 j に書き込みが起こりうる列範囲 [i1, i2](空なら i1 > i2)
!   エッジ行 j のスロットはセル行 j(k=4。dje=0)とセル行 j+1(k=1..3。
!   dje=-1)が書き、die(k) ∈ {-1, 0} なので、列は各セル行の x 窓
!   g%wx を西へ 1 列広げた範囲の和集合に収まる(境界条件・NH 射影・
!   構造物の書き込みも有効セル由来なので同じ範囲)。行 0 と行 ny は
!   片側のセル行しか持たない。x 窓が空の行(wx(1) = nx+1, wx(2) = 0)は
!   寄与しない。die/dje を変えたらここも更新すること
!----------------------------------------------------------------------
pure subroutine edge_row_span(g, j, i1, i2)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: j
  integer, intent(out) :: i1, i2
  i1 = g%nx + 1
  i2 = 0
  if (j >= 1) then
    i1 = g%wx(1,j) - 1
    i2 = g%wx(2,j)
  end if
  if (j + 1 <= g%ny) then
    i1 = min(i1, g%wx(1,j+1) - 1)
    i2 = max(i2, g%wx(2,j+1))
  end if
  i1 = max(i1, dcp%ish - 1)   ! エッジ確保範囲 ish-1..ieh に収める(wx は窓の中なので実質不変)
  i2 = min(i2, dcp%ieh)
end subroutine


!----------------------------------------------------------------------
! 変数の更新
!----------------------------------------------------------------------
subroutine complete(p, g, s, sx, initial)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  ! initial=.true. は init 末尾からの呼び出し(σ 有効時のみ意味を持つ):
  !   σ 適用セルでは h が正準(初期条件・復元状態)なので h1→h の逆変換
  !   コミットをせず、u,v の正規化もしない(初期条件・restore_uvmn が
  !   正規化済みの値を持つ)。恒等コミットに見えて hinv(h) を書いてしまい
  !   復元水深が最大 D·m/(m+1) 膨張する実バグの対策(hs1 の複製初期化と
  !   同族の問題。§26)
  logical, intent(in), optional :: initial
  integer :: i, j, i1, i2
  logical :: linit
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  linit = .false.
  if (present(initial)) linit = initial

  ! 流量のコミット: 時刻n+1の値を正準状態へ(セルの h1→h と対をなす)
  !   エッジの書き込み集合はセル窓より i,j とも1つ外側(die/dje=-1)に
  !   張り出すため、セルループに畳み込まず、行範囲 js-1..je で行う。
  !   列範囲は edge_row_span(エッジ行 j の書き手セル行 j, j+1 の x 窓の
  !   和集合を西へ 1 列広げたもの)に限る。窓外のエッジは mn も mn1 も
  !   確保時の 0 のまま(書き手がいない)なので複写不要(§79)。
  !   行ごとの連続メモリ転送なので schedule(static) でよい
  !$omp parallel do schedule(static) private(j, i1, i2) &
  !$omp   default(none) shared(dcp, g, sx)
  do j = dcp%js - 1, dcp%je
    call edge_row_span(g, j, i1, i2)
    if (i1 <= i2) sx%mn(:, i1:i2, j) = sx%mn1(:, i1:i2, j)
  end do
  !$omp end parallel do

  !$omp parallel do schedule(dynamic) private(i, j) &
  !$omp   default(none) shared(dcp, g, sct, linit, s, sx)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      ! σ 有効時は矩形換算水深 vh から真の水深へ逆変換(非適用セルは恒等。§26)
      if (sct%have_sect) then
        if (linit) then
          ! init 呼び出し: σ 適用セルは h が正準(h1 は seeding 済みで
          ! boundary_h の init 時実効対象はため池 = sdep=0 のみ)。
          ! sdep=0 セルは従来通り h1 をコミット(ため池初期吸収の反映)
          if (sct%sdep(i,j) <= 0.0) s%h(i,j) = sx%h1(i,j)
        else
          s%h(i,j) = sect_hinv(sx%h1(i,j), sct%sdep(i,j), sct%sfl(i,j))
          ! u,v の正規化はここでは行わない: complete の後に h を変える
          ! モジュール(gwflow/evap)があるため、最終確定 h の σ で
          ! ステップ末尾パス m_swflow_enc_post が1回だけ行う(§26。
          ! ここで計算する vv は暫定値で、post が正規化後に上書きする)
        end if
      else
        s%h(i,j) = sx%h1(i,j)
      end if
      s%e(i,j) = s%h(i,j) + s%z(i,j)
      s%vv(i,j) = sqrt(s%u(i,j)**2 + s%v(i,j)**2)
      s%qq(i,j) = sqrt(s%m(i,j)**2 + s%n(i,j)**2)
    end do
  end do
  !$omp end parallel do

  ! 浮遊砂柱状量のコミット(セルの h1→h と同じ意味論。範囲・スキップは
  ! advect_scalar の書き込み集合と一致させる — 海セルは移流対象外)
  if (s%sed_active) then
    !$omp parallel do schedule(dynamic) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, sx)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        s%hs(i,j) = sx%hs1(i,j)
      end do
    end do
    !$omp end parallel do
  end if
  ! 粒径階ごとの土砂柱のコミット(混合粒径と土石流の併用。hs と同じ意味論。§139)
  if (allocated(s%hsk)) call commit_solid_classes(g, s, sx)

  ! 輸送物質柱状量のコミット(hs と同じ意味論。§30)
  if (s%wq_active) then
    !$omp parallel do schedule(dynamic) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, sx)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        s%cq(i,j) = sx%cq1(i,j)
      end do
    end do
    !$omp end parallel do
  end if

  ! 地表塩水層厚のコミット(hs と同じ意味論。§47)
  if (s%salt_active) then
    !$omp parallel do schedule(dynamic) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, sx)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        s%hss(i,j) = sx%hss1(i,j)
      end do
    end do
    !$omp end parallel do
  end if

  ! 流動流木柱状量のコミット(hs と同じ意味論。§50)
  if (s%dw_active) then
    !$omp parallel do schedule(dynamic) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, sx)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        s%hd(i,j) = sx%hd1(i,j)
      end do
    end do
    !$omp end parallel do
  end if

  ! 流動瓦礫柱状量のコミット(同上。§63)
  if (s%bd_active) then
    !$omp parallel do schedule(dynamic) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, sx)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        s%hbd(i,j) = sx%hbd1(i,j)
      end do
    end do
    !$omp end parallel do
  end if

  ! 実効平面積率 af の更新(§25/§26。幅・σ・可動 gv のいずれも無効なら
  ! af=gv のまま不変)
  if (chn%have_width .or. sct%have_sect .or. s%gv_active) call update_af(g, s)

end subroutine


!----------------------------------------------------------------------
! 塞がれた開口の動的振り替え表 fwd の構築(developer.md §68.14)
!   静的 build_channel_frw(堤防壁)と同じ振り替え規則を、塞がり率
!   s = clamp((z_n − z_c)/h_c, 0, 1) の実数版で毎ステップ適用する。
!   f_opening_dynamic = 3 は z_n − z_c を局所の平面からの盛り上がりで頭打ちにする
!   (sblk の io, jo, kap。一様な斜面の上流側の地盤を壁と数えない。§68.41)。
!   エッジの格納: 成分4 (i,j)-(i+1,j)、成分2 (i,j)-(i,j+1)、
!   成分1 (i,j)-(i+1,j+1)、成分3 (i,j+1)-(i+1,j)。
!   読み手(連続式・運動量の仮水深・再構成)は帯セル js..je とその
!   8近傍のエッジを読む → エッジ行 js-2..je+1(成分4は js-1..je+1)、
!   斜め先セル行 js-2..je+2 = セルハロ幅 2(jsh..jeh)に収まる(frw と
!   同じ確保範囲)。
!   各 (k,ie,je) の書き手は 1 つ(行 je のループ)= OpenMP 競合なし。
!   全ランクがハロ交換済みの h, z から同じ式で冗長構築する(決定的)。
!   f_opening_dynamic = 4 は、3 の表を作ってから、壁の角を切る斜めの辺を閉じて、その幅を軸の辺へ移す(corner_fwd。§232)。
!   全壊した破堤口のそば(f_br_flow = 1。§226)では、静的な開口補正 frw が河道どうしの辺へ振り替えたままの
!   通過幅を、壁が開いた割合だけ戻す(最後の段の release_breach_fwd)。開いた斜め先は、sblk がその割合だけ塞がり率を数える
!----------------------------------------------------------------------
subroutine build_fwd(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, jlo, jhi
  integer :: mw                   ! 仮想壁面の辺の扱い(fwd_wall の 0〜3)
  real :: nb, sh, s1d, ka, kb
  logical :: ok_c, ok_n, plane, walls

  if (p%initialized) continue  ! 引数未使用の警告を抑制
  walls = opt%f_wall_length > 0 .and. chn%have_vwall
  ! 斜めの振り替え量: 斜め先 1 つあたり (自然幅 − l8_d)/2(静的規則と同形)
  s1d = (g%dx * g%dy / sqrt(g%dx**2 + g%dy**2) - geo%l8(1)) / 2
  jlo = max(dcp%js - 2, 1)
  jhi = min(dcp%je + 1, g%ny)
  plane = opt%f_opening_dynamic == 3
  ka = huge(1.0)
  kb = huge(1.0)

  ! 走査はセル行 jlo..jhi の x 窓 g%wx に限る。書き込みスロット (k,i,j) は
  ! すべて fwd_cell(i,j) または fwd_cell(i+1,j)(成分3)が真のときだけで、
  ! どちらも x 窓の中(wx(1,j) <= i, i+1 <= wx(2,j))。窓外・行範囲外の
  ! スロットは書き手がなく確保時の 1.0 のままなので、毎ステップの全域
  ! 初期化は不要: 走査する各スロットを計算の直前に 1.0 へ戻す(書き手は
  ! 行 j のループだけなので OpenMP の競合もない。§79)
  !$omp parallel do schedule(dynamic) private(i, j, nb, sh, ok_c, ok_n, mw) firstprivate(ka, kb) &
  !$omp   default(none) shared(jlo, jhi, g, chn, dcp, plane, walls, s, geo, s1d)
  do j = jlo, jhi
    do i = g%wx(1,j), g%wx(2,j)
      chn%fwd(:, i, j) = 1.0
      ok_c = fwd_cell(g, i, j)
      mw = 0
      ! 成分4: (i,j)-(i+1,j)。斜め先は (i+1,j±1)(自セル側)と (i,j±1)(近傍側)
      !   読み手が参照する成分4の行は js-1..je+1(行 js-2 の成分4は近傍セル
      !   の 8 近傍にも含まれない)。行 js-2 で計算すると斜め先 js-3 が
      !   セル確保範囲 jsh の外になるため除く
      if (i < g%nx .and. j >= dcp%js - 1) then
        ok_n = fwd_cell(g, i+1, j)
        if (walls) mw = fwd_wall(g, s, i, j, 5, i+1, j)
        if (mw == 1) then
          ! 流量が式だけで決まる壁の辺: 受け持つ壁の長さの、通過幅を超える分だけを持つ(壁の端・閉じた角。§211)
          chn%fwd(4,i,j) = max(chn%wlw(4,i,j), 1.0)
        else if (ok_c .and. ok_n .and. mw /= 3 .and. fwd_pair(g, i, j, i+1, j)) then
          ! 3: 斜め先は相手の端の横のセル。κ は相手の端の横断(j 方向)の 2 階差分
          if (plane) then
            ka = kap_lat(g, s, i+1, j, 0, 1)
            kb = kap_lat(g, s, i, j, 0, 1)
          end if
          nb = (sblk(g, s, i, j, i+1, j-1, i+1, j, ka, mw == 2) + sblk(g, s, i, j, i+1, j+1, i+1, j, ka, mw == 2) &
              + sblk(g, s, i+1, j, i, j-1, i, j, kb, mw == 2) + sblk(g, s, i+1, j, i, j+1, i, j, kb, mw == 2)) / 2
          if (nb > 0) chn%fwd(4,i,j) = (geo%lpy + nb * geo%ldy) / geo%lpy
        end if
      end if
      if (j < g%ny) then
        ! 成分2: (i,j)-(i,j+1)。斜め先は (i±1,j+1) と (i±1,j)
        ok_n = fwd_cell(g, i, j+1)
        if (walls) mw = fwd_wall(g, s, i, j, 7, i, j+1)
        if (mw == 1) then
          chn%fwd(2,i,j) = max(chn%wlw(2,i,j), 1.0)
        else if (ok_c .and. ok_n .and. mw /= 3 .and. fwd_pair(g, i, j, i, j+1)) then
          if (plane) then
            ka = kap_lat(g, s, i, j+1, 1, 0)
            kb = kap_lat(g, s, i, j, 1, 0)
          end if
          nb = (sblk(g, s, i, j, i-1, j+1, i, j+1, ka, mw == 2) + sblk(g, s, i, j, i+1, j+1, i, j+1, ka, mw == 2) &
              + sblk(g, s, i, j+1, i-1, j, i, j, kb, mw == 2) + sblk(g, s, i, j+1, i+1, j, i, j, kb, mw == 2)) / 2
          if (nb > 0) chn%fwd(2,i,j) = (geo%lpx + nb * geo%ldx) / geo%lpx
        end if
        if (i < g%nx) then
          ! 成分1: (i,j)-(i+1,j+1)。両端が共有する側方セル (i+1,j), (i,j+1)
          if (walls) mw = fwd_wall(g, s, i, j, 8, i+1, j+1)
          if (ok_c .and. mw /= 1 .and. mw /= 3 .and. fwd_cell(g, i+1, j+1) .and. fwd_pair(g, i, j, i+1, j+1)) then
            ! 3: κ は両端と側方セルの組の 2 階差分(側方セルの和 − 両端の和)
            if (plane) ka = kap_diag(g, s, i+1, j, i, j+1, i, j, i+1, j+1)
            sh = (sblk(g, s, i, j, i+1, j, i+1, j+1, ka, mw == 2) + sblk(g, s, i, j, i, j+1, i+1, j+1, ka, mw == 2) &
                + sblk(g, s, i+1, j+1, i+1, j, i, j, ka, mw == 2) &
                + sblk(g, s, i+1, j+1, i, j+1, i, j, ka, mw == 2)) / 2 * s1d
            if (sh > 0 .and. geo%l8(1) > 0) chn%fwd(1,i,j) = 1.0 + sh / geo%l8(1)
          end if
          ! 成分3: (i,j+1)-(i+1,j)。共有する側方セル (i+1,j+1), (i,j)
          if (walls) mw = fwd_wall(g, s, i, j+1, 3, i+1, j)
          if (ok_n .and. mw /= 1 .and. mw /= 3 .and. fwd_cell(g, i+1, j) .and. fwd_pair(g, i, j+1, i+1, j)) then
            if (plane) ka = kap_diag(g, s, i+1, j+1, i, j, i, j+1, i+1, j)
            sh = (sblk(g, s, i, j+1, i+1, j+1, i+1, j, ka, mw == 2) + sblk(g, s, i, j+1, i, j, i+1, j, ka, mw == 2) &
                + sblk(g, s, i+1, j, i+1, j+1, i, j+1, ka, mw == 2) &
                + sblk(g, s, i+1, j, i, j, i, j+1, ka, mw == 2)) / 2 * s1d
            if (sh > 0 .and. geo%l8(3) > 0) chn%fwd(3,i,j) = 1.0 + sh / geo%l8(3)
          end if
        end if
      end if
    end do
  end do
  !$omp end parallel do

  ! 側方 Neumann の辺の境界面(枠外へ出る面)は上の走査が書かない(1.0 のまま)。辺の
  ! 法線方向に一つ内側の(平行移動した)内部の面の係数を写す(§90)
  if (bcs%have_neumann) then
    call bc_neumann_fwd(jlo, jhi)
    if (walls) call fwd_edge_walls(g, s, jlo, jhi)
  end if

  ! 角の規則(f_opening_dynamic = 4。§232)。境界の面には掛けないので、上で写した後に行う
  if (opt%fwd_corner) call corner_fwd(g, s, jlo, jhi, walls)

  ! 全壊した破堤口のそばの開口補正(§226)。破堤のない計算の上の走査に手間を足さないように、別に走査する。境界の面が
  ! 戻す割合は 1 つ内側の面と違いうるので、上で写した後に、面ごとに戻す
  if (chn%have_breach) call release_breach_fwd(g, s, jlo, jhi)
end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の辺の境界の面のうち、仮想壁面が絡む面の動的な振り替えの係数を 1 に戻す(bc_neumann_fwd が、1 つ内側の
! 面の係数を写した後に呼ぶ。f_wall_length = 1 だけ。§220)
!   - 壁が辺を横切る所の斜めの面(自セルと、壁の向こうのセルの鏡像の間。bc_neumann_link)で、流量が越流などの式だけで
!     決まる面(fwd_wall の 1)。塞がりによる振り替えはしない。受け持つ壁の長さは重み wlw が決めていて、斜めの面では
!     1 を超えないので、軸の辺のように係数に持たせる分もない
!   - 写す元の辺が壁のときの、法線方向の面(fwd_wall の 1・3。堤防・海岸堤防のほか、外周のセルと 1 つ内側の水田の
!     区画の間の畦畔)。元の係数は、辺に平行に走るその壁の、辺が受け持つ壁の長さで、この面の開口ではない
!   逆止弁が開いている壁(fwd_wall の 2)では、内部の面と同じく、写した係数のままにする。
!   jlo..jhi は build_fwd が作った行(スロットの行 0 は北の辺の境界の面)
!----------------------------------------------------------------------
subroutine fwd_edge_walls(g, s, jlo, jhi)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: jlo, jhi
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  integer :: i, j, k, in, jn, im, jm, je, ist, mw
  logical :: ok
  do j = jlo, min(jhi + 1, g%ny)
    ist = 1
    if (j /= 1 .and. j /= g%ny) ist = max(g%nx - 1, 1)     ! 南北の辺の行のほかは、東西の端のセルだけ
    do i = 1, g%nx, ist
      if (.not. fwd_cell(g, i, j)) cycle
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (in >= 1 .and. in <= g%nx .and. jn >= 1 .and. jn <= g%ny) cycle
        je = j + dje(k)
        if (je > jhi .or. (je < jlo .and. je /= 0)) cycle
        call bc_neumann_link(g, i, j, in, jn, ok, im, jm)
        if (ok) then
          mw = fwd_wall(g, s, i, j, k, im, jm)
        else
          if (din(k) /= 0 .and. djn(k) /= 0) cycle          ! 角の斜めの面
          call bc_neumann_cell(in, jn, ok, im, jm)
          if (.not. ok) cycle
          im = i - din(k)                                   ! 写す元の辺の、もう一方のセル
          jm = j - djn(k)
          if (im < 1 .or. im > g%nx .or. jm < 1 .or. jm > g%ny) cycle
          if (.not. fwd_cell(g, im, jm)) cycle
          mw = fwd_wall(g, s, i, j, 9 - k, im, jm)
        end if
        if (mw == 1 .or. mw == 3) chn%fwd(ke(k), i+die(k), je) = 1.0
      end do
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 角の規則: 壁の角を切る斜めの辺を閉じて、その幅を軸の辺へ移す(f_opening_dynamic = 4。§232。ENCflow 独自)
!
!      A | P(壁)      A・B: 斜めの辺の両端のセル
!     ---+-------     P  : 辺の脇の、塞がれたセル(壁の角)
!      Q | B          Q  : 辺の脇の、開いたセル
!
!   門・破堤口の縁、建物の角、直角の合流の角では、斜めの辺 A–B が、角を切って近道をする。速い流れでは、この水が、向きを
!   変えるときの損失を受けずに口へ入り、口の通過幅も半セル分余るので、口を通る流量が多すぎる(§231.4)。ここでは、斜めの辺ごとに
!   角を切る重み c(0〜1。corner_weight)を求めて chn%crn に置き、3 の規則で作った fwd を、次のように直す。
!     斜めの辺: fwd ← fwd (1 − c)
!     軸の辺  : 斜め先ごとの塞がり率 s を max(s, c) に替えて、振り替えを受け直す(閉じた幅は、辺 A–Q・Q–B へ移る)
!   c = 1 の辺の流速・流量は、calc_kth_momentum が 0 にする。角を回る水の運動量の数え方は、submodule m_swflow_enc_adv
!   (crn_at を読む所)が直す。
!   - 直線の岸を写した階段・一様な斜面・谷では c = 0 で、fwd は 3 と同じ値のまま。
!   - 相手にするのは、build_fwd が振り替えの対象にする辺だけ(fwd_open。仮想壁面の辺・落水口と、サブグリッド河道のセルと斜面の
!     セルの間の辺は除く)。側方 Neumann の辺の境界の面も除く: 辺の外には、縁のセルの地形がそのまま続くとみなすので、角がない。
!   - 壁は、sblk が塞がりと数えるものすべて。仮想壁面の角も、壁の向こうを塞がり率 1 と数える側(堤防の堤内地の側、海岸堤防と
!     水田の畦畔の両側)から見れば、標高の高いセルの角と同じに扱う。堤防の河道の側から見た角と、仮想壁面に開いた口(破堤口・
!     海岸堤防の切れ目)の端では、壁に厚さがないか、向こうを数えないので、c = 0(§232.10)。
!   - 並列: 行 j の成分 1・3 の c は、行 j − 1 .. j + 2 のセルから決まる。各ランクは行 js − 1 .. je を求め(界面の行は、両側の
!     ランクが同じ入力から同じ値を求める)、行 js − 3 .. js − 2 と je + 1 .. je + 2 を交換で埋める(軸の辺の振り替えが行
!     js − 2 .. je + 1、移流項が行 js − 3 .. je + 2 を読む)。
!----------------------------------------------------------------------
subroutine corner_fwd(g, s, jlo, jhi, walls)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: jlo, jhi      ! build_fwd が作った行
  logical, intent(in) :: walls         ! 仮想壁面の辺を調べるか(build_fwd と同じ)
  integer :: i, j
  real :: c1, c2, c3, c4, ka, kb, nb
  logical :: thru

  !$omp parallel do schedule(dynamic) private(i, j) &
  !$omp   default(none) shared(dcp, g, s, chn, walls)
  do j = max(dcp%js - 1, 1), min(dcp%je, g%ny - 1)
    do i = g%wx(1,j), min(g%wx(2,j), g%nx - 1)
      chn%crn(1,i,j) = corner_weight(g, s, i, j, i+1, j+1, 8, walls)
      chn%crn(2,i,j) = corner_weight(g, s, i, j+1, i+1, j, 3, walls)
    end do
  end do
  !$omp end parallel do
  call par_halo_edge(chn%crn, 2)

  !$omp parallel do schedule(dynamic) private(i, j, c1, c2, c3, c4, ka, kb, nb, thru) &
  !$omp   default(none) shared(jlo, jhi, dcp, g, s, geo, chn, walls)
  do j = jlo, jhi
    do i = g%wx(1,j), g%wx(2,j)
      ! 斜めの辺(成分 1・3)
      if (i < g%nx .and. j < g%ny) then
        if (chn%crn(1,i,j) > 0.0) chn%fwd(1,i,j) = chn%fwd(1,i,j) * (1.0 - chn%crn(1,i,j))
        if (chn%crn(2,i,j) > 0.0) chn%fwd(3,i,j) = chn%fwd(3,i,j) * (1.0 - chn%crn(2,i,j))
      end if
      ! 成分 4: (i,j)-(i+1,j)。斜め先と κ の取り方、行の範囲は build_fwd と同じ
      if (i < g%nx .and. j >= dcp%js - 1) then
        c1 = chn%crn(2,i,j-1)      ! (i,j)-(i+1,j-1)
        c2 = chn%crn(1,i,j)        ! (i,j)-(i+1,j+1)
        c3 = chn%crn(1,i,j-1)      ! (i+1,j)-(i,j-1)
        c4 = chn%crn(2,i,j)        ! (i+1,j)-(i,j+1)
        if (max(c1, c2, c3, c4) > 0.0) then
          if (fwd_open(g, s, i, j, 5, i+1, j, walls, thru)) then
            ka = kap_lat(g, s, i+1, j, 0, 1)
            kb = kap_lat(g, s, i, j, 0, 1)
            nb = (max(sblk(g, s, i, j, i+1, j-1, i+1, j, ka, thru), c1) + max(sblk(g, s, i, j, i+1, j+1, i+1, j, ka, thru), c2) &
                + max(sblk(g, s, i+1, j, i, j-1, i, j, kb, thru), c3) + max(sblk(g, s, i+1, j, i, j+1, i, j, kb, thru), c4)) / 2
            chn%fwd(4,i,j) = (geo%lpy + nb * geo%ldy) / geo%lpy
          end if
        end if
      end if
      ! 成分 2: (i,j)-(i,j+1)
      if (j < g%ny) then
        c1 = chn%crn(2,i-1,j)      ! (i,j)-(i-1,j+1)
        c2 = chn%crn(1,i,j)        ! (i,j)-(i+1,j+1)
        c3 = chn%crn(1,i-1,j)      ! (i,j+1)-(i-1,j)
        c4 = chn%crn(2,i,j)        ! (i,j+1)-(i+1,j)
        if (max(c1, c2, c3, c4) > 0.0) then
          if (fwd_open(g, s, i, j, 7, i, j+1, walls, thru)) then
            ka = kap_lat(g, s, i, j+1, 1, 0)
            kb = kap_lat(g, s, i, j, 1, 0)
            nb = (max(sblk(g, s, i, j, i-1, j+1, i, j+1, ka, thru), c1) + max(sblk(g, s, i, j, i+1, j+1, i, j+1, ka, thru), c2) &
                + max(sblk(g, s, i, j+1, i-1, j, i, j, kb, thru), c3) + max(sblk(g, s, i, j+1, i+1, j, i, j, kb, thru), c4)) / 2
            chn%fwd(2,i,j) = (geo%lpx + nb * geo%ldx) / geo%lpx
          end if
        end if
      end if
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 開口の動的な振り替えの対象になる辺か(build_fwd と同じ条件: 両端が有効な陸セルで、流量が式だけで決まる仮想壁面・水田の
! 落水口でなく、サブグリッド河道のセルが絡むなら両端が河道)。k は (i,j) から (in,jn) への向き 1〜8。thru は、壁の向こうの
! セルを塞がりと数えない辺か(sblk の thru)
!----------------------------------------------------------------------
function fwd_open(g, s, i, j, k, in, jn, walls, thru) result(res)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, k, in, jn
  logical, intent(in) :: walls
  logical, intent(out) :: thru
  logical :: res
  integer :: mw
  res = .false.
  thru = .false.
  if (.not. fwd_cell(g, i, j)) return
  if (.not. fwd_cell(g, in, jn)) return
  if (walls) then
    mw = fwd_wall(g, s, i, j, k, in, jn)
    if (mw == 1 .or. mw == 3) return
    thru = mw == 2
  end if
  res = fwd_pair(g, i, j, in, jn)
end function


!----------------------------------------------------------------------
! 斜めの辺 A–B(A = (ia,ja)、B = (ib,jb)。k は A から B への向き)が、壁の角を切る重み c(0〜1。§231.7・§232。ENCflow 独自)
!   脇の 2 セルのうち、塞がれた方を P、開いた方を Q、A と B の、Q と反対側のセルを A' = 2A − Q、B' = 2B − Q とする
!   (P は A' と B' の中点にある)。塞がり率 s(X→Y)(X から見た Y。sblk。水深と地盤とともに連続に変わる)から、
!     c = max(0, min(s(A→P), s(B→P)) − max(s(A→A'), s(B→B')))     P が、両隣のセルを結ぶ線から出っ張っている
!         × (1 − max(s(A→Q), s(B→Q)))                              Q が開いている
!         × (1 − s(Q→2Q−A) s(Q→2Q−B))                              1 セル幅の河道の屈曲でない(その損失は f_advection_bend)
!         × min(1, 10 (1 − s_AB))                                  辺自身が、水より高い段でない
!   s_AB は、A と B の地盤の段差 ÷ 低い側のセルの水深(1 まで)。低い側の水深の 1 割以上が段を越えていれば、最後の因子は 1。
!   - 直線の岸を写した階段・一様な斜面・V 字の谷では、P が塞がると A' か B' も同じだけ塞がるので、c = 0。
!   - 河道と、水より高い岸を結ぶ辺には、角を回る水がないので、c = 0(河道の折れ点で水深が変わらないように。§231.7)。
!   - 平らな床では、P が塞がらない(sblk は、相手が自分より高いときだけ正)ので、2 回の sblk で終わる
!----------------------------------------------------------------------
function corner_weight(g, s, ia, ja, ib, jb, k, walls) result(c)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: ia, ja, ib, jb, k
  logical, intent(in) :: walls
  real :: c
  real :: ka, a1, a2, b1, b2         ! 脇のセル 1 = (ib,ja)・2 = (ia,jb) の、A・B から見た塞がり率
  logical :: thru
  c = 0.0
  if (.not. fwd_open(g, s, ia, ja, k, ib, jb, walls, thru)) return
  ka = kap_diag(g, s, ib, ja, ia, jb, ia, ja, ib, jb)
  a1 = sblk(g, s, ia, ja, ib, ja, ib, jb, ka, thru)
  a2 = sblk(g, s, ia, ja, ia, jb, ib, jb, ka, thru)
  if (max(a1, a2) <= 0.0) return
  b1 = sblk(g, s, ib, jb, ib, ja, ia, ja, ka, thru)
  b2 = sblk(g, s, ib, jb, ia, jb, ia, ja, ka, thru)
  c = max(corner(min(a1, b1), max(a2, b2), ia, jb), corner(min(a2, b2), max(a1, b1), ib, ja))
  if (c > 0.0) c = c * min(1.0, 10.0 * (1.0 - own_step()))

contains

  ! P の塞がり率 sp(A・B から見た小さい方)と、Q = (iq,jq) の塞がり率 sq(大きい方)から、上の式の初めの 3 つの因子の積
  function corner(sp, sq, iq, jq) result(r)
    real, intent(in) :: sp, sq
    integer, intent(in) :: iq, jq
    real :: r
    r = 0.0
    if (sp <= 0.0 .or. sq >= 1.0) return
    r = max(0.0, sp - max(beyond(ia, ja, iq, jq), beyond(ib, jb, iq, jq)))
    if (r <= 0.0) return
    r = r * (1.0 - sq) * (1.0 - beyond(iq, jq, ia, ja) * beyond(iq, jq, ib, jb))
  end function

  ! セル C = (ic,jc) から見た、O = (io,jo) と反対側のセル 2C − O の塞がり率。頭打ちの κ は、この線の上の 2 階差分
  function beyond(ic, jc, io, jo) result(r)
    integer, intent(in) :: ic, jc, io, jo
    real :: r, kp
    integer :: id, jd
    id = 2*ic - io
    jd = 2*jc - jo
    kp = huge(1.0)
    if (kap_cell(g, id, jd)) kp = s%z(id,jd) + s%z(io,jo) - 2 * s%z(ic,jc)
    r = sblk(g, s, ic, jc, id, jd, ic, jc, kp, thru)
  end function

  ! s_AB: A と B の地盤の段差 ÷ 低い側のセルの水深(流れの深さ。flowdepth)。1 まで
  function own_step() result(r)
    real :: r, dz, hl
    dz = s%z(ib,jb) - s%z(ia,ja)
    if (dz >= 0.0) then
      hl = flowdepth(s, ia, ja)
    else
      hl = flowdepth(s, ib, jb)
      dz = -dz
    end if
    r = 0.0
    if (dz <= 0.0) return
    r = 1.0
    if (hl > dz) r = dz / hl
  end function
end function


!----------------------------------------------------------------------
! 仮想壁面の辺 (i,j)-(in,jn) の、開口の動的な振り替えの扱い(f_wall_length = 1 だけが呼ぶ。§203)。k は向き 1〜8
!   0: 壁でない辺。塞がりに応じて振り替える(ほかの壁の向こうも塞がりと数える。sblk)
!   1: 流量が越流などの式だけで決まる壁(閉じた逆止弁を含む)。塞がりによる振り替えはしない。受け持つ壁の長さは重み wlw が
!      決めていて、軸の辺の重みが 1 を超える所(壁の端・閉じた角)では、fwd = 重みにする。辺の流速を式の流速より大きく
!      せずに、セルの平均の流速も、流量と同じ重みで足すため(fwd はセルの平均の流速・流量と連続式の両方に掛かる。§211)
!   2: 逆止弁(f_bank_mode・f_seawall_mode = 1)の壁が開いているとき(陸の水位 ≥ 川・海の水位。水は壁のない計算と
!      同じに流れる)。0 と同じだが、壁の向こうのセルを塞がりと数えない
!   3: 水田の区画の落水口。振り替えない(装置の流量は管・堰の流量そのもので、壁の長さによらない)
!   壁の式の流量は、重みを fwd で割って掛ける(wall_weight)ので、ここの扱いによらない
!----------------------------------------------------------------------
function fwd_wall(g, s, i, j, k, in, jn) result(mode)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, k, in, jn
  integer :: mode
  integer :: kp
  real :: zc, wsd                 ! wsd: 水位の差(中心 − 近傍)
  mode = 0
  if (chn%have_swall) then
    if (swall_edge(g, i, j, in, jn)) then
      mode = 1
      if (chn%f_swall_mode == e_bank_oneway) then
        wsd = (s%z(i,j) + max(s%h(i,j), 0.0)) - (s%z(in,jn) + max(s%h(in,jn), 0.0))
        if (g%ssw(i,j) > 0) wsd = -wsd
        if (wsd >= 0.0) mode = 2
      end if
      return
    end if
  end if
  if (chn%have_bank) then
    if (bank_edge(g, s, i, j, in, jn)) then
      mode = 1
      if (opt%f_bank_mode == e_bank_oneway) then
        wsd = (s%z(i,j) + max(s%h(i,j), 0.0)) - (s%z(in,jn) + max(s%h(in,jn), 0.0))
        if (g%rw(i,j) > 0) wsd = -wsd
        if (wsd >= 0.0) mode = 2
      end if
      return
    end if
  end if
  if (chn%have_pwall) then
    kp = pwall_kind(g, i, j, k, in, jn, zc)
    if (kp == 1) mode = 1
    if (kp == 2) mode = 3
  end if
end function


! 動的振り替えの対象になりうるセルか(有効な陸セル)
function fwd_cell(g, i, j) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  logical :: res
  res = g%x(i,j) > 0 .and. g%sw(i,j) == 0
end function


! エッジ (i1,j1)-(i2,j2) が適用範囲か(f_opening_dynamic=1 は両端が河道セル)。
! 2(全エッジ)でも、サブグリッド河道幅(fn_width。wfrac < 1)のセルが絡む
! エッジは 1 と同じ条件に限る: 幅セルと斜面の間の通水は幅モデル(frw と
! 通水率の正規化。channel_models.md)が担っており、そこに振り替えを重ねると
! 二重補正で流速が過大になり、tutorials/chichibu の補足(200 m 格子に幅 50 m)が
! 55 分で発散した(§68.38。2026-10-19 実検出)
function fwd_pair(g, i1, j1, i2, j2) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i1, j1, i2, j2
  logical :: res
  res = .true.
  if (opt%f_opening_dynamic == 1) then
    res = g%rw(i1,j1) > 0 .and. g%rw(i2,j2) > 0
  else if (chn%have_width) then
    if (chn%wfrac(i1,j1) < 1.0 .or. chn%wfrac(i2,j2) < 1.0) res = g%rw(i1,j1) > 0 .and. g%rw(i2,j2) > 0
  end if
end function


!----------------------------------------------------------------------
! セル (ic,jc) から見た斜め先セル (id,jd) の塞がり率 s(0〜1)
!   領域外・無効セル = 壁(1)。海セル = 開水面(0)。それ以外は
!   s = clamp((z_d − z_c)/h_c, 0, 1): 水面が斜め先の地盤より低ければ 1、
!   地盤を越えた分は斜めが運ぶので地盤より下の水柱の割合だけ塞がる。
!   h_c は流れの深さ(土砂流動モデルの計算では流動深 h + hs。2026-11-25 までは水深 h だけで測っていた。§130)。
!   f_opening_dynamic = 3 では z_d − z_c を、面のもう一方の端 (io,jo) との差
!   z_d − z_o(縦断の勾配を含まない)と、面の両側の 2 階差分 kap(局所の平面からの
!   盛り上がり。平面の上で 0)で頭打ちにする(§68.41)。両岸が高い河道では
!   河岸の高さで決まり、2 とほぼ同じ値になる(差は河床の縦断の勾配の分)。
!   サブグリッド河道幅のある計算では、斜め先 (id,jd) が幅の極端に狭い河道のセル
!   (corner_closed。§137)なら 1(その道は斜め先の幅キャップでほぼ閉じている)。
!   仮想壁面(海岸堤防・河道の堤防・水田の区画の畦畔)の向こうのセルは、水位と地盤によらず 1(§134.9・§229)。
!   河道の堤防の河道の側だけは 0(静的な開口補正 frw が振り替え済み。have_bopen)。
!   全壊した破堤口(f_br_flow = 1。§226)では、壁が開いた割合 w だけ、上の s を数える: 河道の側は w s(静的な
!   振り替えは、opening_release が同じ割合だけ戻す)、堤内地の側は 1 − w + w s。全部が開けば、どちらの側からも、
!   堤防のない計算と同じになる。f_br_flow = 0 では、開いた破堤口も壁と数える(w = 0。辺の流量は堰の式で決まり、
!   壁に沿う流れを運ばない)。
!   f_bank_opening = 0 では、河道の堤防の壁を、どちらの側からも見ない(地盤の高さだけで数える)。f_wall_length = 0 では、
!   堤防の堤内地の側と畦畔を見ない(以前の結果と比べるときの扱い。§229)。
!   io, jo, kap は build_fwd と角の規則(corner_fwd・corner_weight)だけが渡す。thru が真なら、仮想壁面の向こうを
!   塞がりと数えない(逆止弁の開いている壁の辺。fwd_wall の 2。§203)
!----------------------------------------------------------------------
function sblk(g, s, ic, jc, id, jd, io, jo, kap, thru) result(res)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: ic, jc, id, jd
  integer, intent(in), optional :: io, jo
  real, intent(in), optional :: kap
  logical, intent(in), optional :: thru
  real :: res
  real :: dz, hc
  real :: w                       ! 全壊した破堤口として開いた割合
  real :: zp                      ! 畦畔の天端(pwall_crest の出力。使わない)
  integer :: ii, jj
  logical :: ok, seen, wall
  res = 1.0
  ii = id
  jj = jd
  ! 枠外の側方セルは塞がり 1(壁)。側方 Neumann の辺の外は、境界面と同じく辺の法線方向に
  ! 枠内へ寄せた鏡像セルで判定する(壁とみなすと境界の行の軸の面だけに斜めの分の
  ! 通過幅が上乗せされ、開いた斜めの境界面と二重になる。§90)
  if (id < 1 .or. id > g%nx .or. jd < 1 .or. jd > g%ny) then
    if (.not. bcs%have_neumann) return
    call bc_neumann_cell(id, jd, ok, ii, jj)
    if (.not. ok) return
  end if
  if (g%x(ii,jj) <= 0) return
  res = 0.0
  if (g%sw(ii,jj) <= 0) then
    ! 幅の極端に狭いサブグリッド河道の斜め先は、領域の外と同じに塞がり 1(§137。幅を 0 に近づけた
    ! セルが、そのセルの無い構成と同じ振り替えになる)。io, jo を渡すのは build_fwd と角の規則だけ
    if (present(io) .and. chn%have_width) then
      if (corner_closed(g, ic, jc, id, jd, ii, jj, io, jo)) then
        res = 1.0
        return
      end if
    end if
    dz = s%z(ii,jj) - s%z(ic,jc)
    if (opt%f_opening_dynamic == 3 .and. present(kap)) dz = min(dz, s%z(ii,jj) - s%z(io,jo), kap)
    if (dz > 0.0) then
      ! 水柱 h_c は流れの深さ: 水だけの計算では水深 h、土砂流動モデルの計算では流動深 h + hs(flowdepth。流れの
      ! 表面は z + h + hs。水深 h だけで測ると、キャリアの薄い流れが浸かっている斜め先まで塞がりと数え、
      ! 流れ続けている斜めの辺と、振り替えを受けた軸の辺が、同じ通過幅を二重に数える。developer.md §130)
      hc = flowdepth(s, ic, jc)
      if (hc <= dz) then
        res = 1.0
      else
        res = dz / hc
      end if
    end if
  end if
  ! 仮想壁面の向こう。この関数は計算の手間が大きいので、壁のない計算の手間が増えないように、判定を最後の 1 つの if に
  ! まとめる(§226.18・§229.5)
  if (chn%have_vwall) then
    seen = .true.                            ! 壁を数えるか(壁のない計算と同じに流れるエッジでは数えない)
    if (present(thru)) seen = .not. thru
    if (chn%have_swall .and. seen) then      ! 海岸堤防の両側(領域の外・無効のセルと同じ振り替え。§134.9)
      if (swall_edge(g, ic, jc, ii, jj)) then
        res = 1.0
        return
      end if
    end if
    seen = seen .and. opt%f_wall_length > 0  ! 0 は以前の扱い(畦畔と、堤内地の側から見た堤防を数えない)
    if (chn%have_pwall .and. seen) then      ! 水田の区画の畦畔の両側
      call pwall_crest(g, ic, jc, ii, jj, wall, zp)
      if (wall) res = 1.0
    end if
    if (chn%have_bopen) then                 ! 河道の堤防
      if (bank_edge(g, s, ic, jc, ii, jj)) then
        if (g%rw(ic,jc) > 0) then
          res = res * opening_share(g, s, ic, jc, ii, jj, ii /= id .or. jj /= jd)
        else if (seen) then
          w = breach_share(g, s, ic, jc, ii, jj, ii /= id .or. jj /= jd)
          res = 1.0 - w + w * res
        end if
      end if
    end if
  end if
end function


!----------------------------------------------------------------------
! 幅の極端に狭いサブグリッド河道のセルか(developer.md §137。独自)
!   wx: そのセルの河道幅、wref: 比べる側のセルの幅(幅情報なしは huge)、face: その道の
!   面長(軸の面 dy・dx、斜めの面 dx·dy/dr)。wx < p_wclose·min(wref, face) なら真。
!   幅情報なし(wx <= 0)のセルは解像扱いで閉じない。比べる側と同じ幅のセル(一様な幅の
!   河道)は閉じないので、格子幅より狭い一様な河道(1 セル幅の線の河道・4 連結の階段)は
!   変わらない。占有率で作った河道マスクの角をかすめる細片(幅が数 m)が対象
!----------------------------------------------------------------------
pure function width_closed(wx, wref, face) result(res)
  real, intent(in) :: wx, wref, face
  logical :: res
  res = .false.
  if (wx <= 0.0) return
  res = wx < p_wclose * min(wref, face)
end function


!----------------------------------------------------------------------
! 辺 (ic,jc)–(io,jo) の振り替えで、角のセル (ii,jj)(方向は (id,jd))を閉じた開口と
! 数えるか(§137)。辺の両端と角がすべて河道のセルで(道 c→角 に幅キャップが掛かる)、
! 角のセルの幅が、両端の狭い方の幅(道の面長で頭打ち)の p_wclose 未満のとき真。
! (ii,jj) は sblk が側方 Neumann の鏡像で寄せた後のセル。wrw > 0 は有効な河道の
! 陸セルに限られる(setup_width が非河道を 0 にする)。読むのは帯+ハロの wrw・rw
! (sblk が読む s%z と同じ範囲)
!----------------------------------------------------------------------
function corner_closed(g, ic, jc, id, jd, ii, jj, io, jo) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ic, jc, id, jd, ii, jj, io, jo
  logical :: res
  real :: face, wc, wo
  res = .false.
  if (g%wrw(ii,jj) <= 0.0) return
  if (g%rw(ic,jc) <= 0 .or. g%rw(io,jo) <= 0) return
  if (abs(id - ic) + abs(jd - jc) == 1) then
    ! 道 c→角 が軸の面(斜めの辺の側方セル)
    if (id /= ic) then
      face = g%dy
    else
      face = g%dx
    end if
  else
    ! 道 c→角 が斜めの面(軸の辺の斜め先)
    face = g%dx * g%dy / sqrt(g%dx**2 + g%dy**2)
  end if
  wc = g%wrw(ic,jc)
  if (wc <= 0.0) wc = huge(1.0)
  wo = g%wrw(io,jo)
  if (wo <= 0.0) wo = huge(1.0)
  res = width_closed(g%wrw(ii,jj), min(wc, wo), face)
end function


!----------------------------------------------------------------------
! f_opening_dynamic = 3 の頭打ち κ(§68.41)。kap_lat: セル (i,j) の (di,dj) 方向の
! 2 階差分 z(i+di,j+dj) + z(i−di,j−dj) − 2 z(i,j)。kap_diag: 斜めのエッジ
! (ia,ja)-(ib,jb) と両側のセル (i1,j1), (i2,j2) の z1 + z2 − za − zb。どちらも
! 使うセルが領域外・無効・海なら huge(κ の頭打ちだけを外す。z_d − z_o は残る)。読むセルは
! エッジの両端とその横のセルだけで、build_fwd の行範囲ではハロ幅 2 に収まる
!----------------------------------------------------------------------
function kap_lat(g, s, i, j, di, dj) result(res)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, di, dj
  real :: res
  res = huge(1.0)
  if (.not. (kap_cell(g, i+di, j+dj) .and. kap_cell(g, i-di, j-dj))) return
  res = s%z(i+di,j+dj) + s%z(i-di,j-dj) - 2 * s%z(i,j)
end function

function kap_diag(g, s, i1, j1, i2, j2, ia, ja, ib, jb) result(res)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i1, j1, i2, j2, ia, ja, ib, jb
  real :: res
  res = huge(1.0)
  if (.not. (kap_cell(g, i1, j1) .and. kap_cell(g, i2, j2))) return
  res = s%z(i1,j1) + s%z(i2,j2) - s%z(ia,ja) - s%z(ib,jb)
end function

! κ に使えるセルか(領域内の有効な陸セル。x の読みは範囲の検査の内側)
function kap_cell(g, i, j) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  logical :: res
  res = .false.
  if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) return
  if (g%x(i,j) <= 0) return
  res = g%sw(i,j) == 0
end function


!----------------------------------------------------------------------
! 河道セルの天端 zb が地盤 zc(河床)と zl(堤内地)の両方より高いとき
! だけ、そのエッジに堤防壁がある(§68.29 (B))。天端が地盤以下の部分は
! 地盤そのものが段差として通常計算(SWE)に入り、堤防としては非実体。
! bank_wall(動的 s%z)・静的開口表(g%z)・動的開口 sblk(s%z)・
! 通水率 build_cw/cw_cell(g%z)の壁判定はすべてこの述語を使う
!----------------------------------------------------------------------
pure function is_wall(zb, zc, zl) result(res)
  real, intent(in) :: zb, zc, zl
  logical :: res
  res = zb > zbank_min .and. zb > max(zc, zl)
end function


!----------------------------------------------------------------------
! 隣り合う 2 セルの間が、閉じた斜めの辺か(壁のある川を角でまたぐ陸どうしの辺。f_wall_length = 1。§203)
!   移流項の近傍の仮想壁面の判定(vwall_between)と、淡塩2層の地表の重力流が読む。閉じた辺がない計算では常に偽
!----------------------------------------------------------------------
pure function wall_closed(ai, aj, bi, bj) result(res)
  integer, intent(in) :: ai, aj, bi, bj
  logical :: res
  integer :: kk
  res = .false.
  if (.not. chn%have_wclose) return
  if (abs(ai - bi) /= 1 .or. abs(aj - bj) /= 1) return
  kk = 3
  if ((bi - ai) * (bj - aj) > 0) kk = 1
  res = chn%frw(kk, min(ai, bi), min(aj, bj)) <= 0.0
end function



!===== 8方位コロケート格子計算終了 ====================================
!======================================================================
!----------------------------------------------------------------------
! 断面形一般化(§26)の変換関数群
!   vh(矩形換算水深)= ∫0^h σ(h')dh'。真の体積 = vh×gv×wfrac×セル面積。
!   d<=0(σ 非適用セル)は恒等写像(ビット厳密)。h<=0/v<=0 も恒等
!   (強い乾燥化での僅かな負値の扱いを従来と同一に保つ)。
!   σ(h) = (h/D)^m (h<D), 1 (h>=D)。h=D で v・hinv とも連続
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! ステップ末尾の u,v 正規化パス(§26。σ 有効時のみ実効)
!   σ 有効時の u,v 正規化は complete でなくここで行う: complete の後に
!   h を変えるモジュール(gwflow の鉛直交換、evap の蒸発)があるため、
!   「最終確定 h の σ で1回だけ割る」ことが (a) u,v と h の整合、
!   (b) restore_uvmn(保存 h で同じ式を再評価)による厳密復元、の
!   両方の条件になる(complete 内正規化では σ+gwflow/evap のリスタート
!   が ULP 単位で破れることをリスタート実検証で発見)。
!   run_main が gwflow・evap の後、geomorph・統計・出力の前に呼ぶ。
!   σ 無効(正規化は従来どおり continuous の静的 cw)・STG では no-op。
!   対象セル集合(窓・x・sw スキップ)は restore_uvmn と完全に一致させる
!----------------------------------------------------------------------
subroutine m_swflow_enc_post(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: cxv, cyv
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  if (.not. sct%have_sect) return
  if (.not. chn%have_width) return
  !$omp parallel do schedule(dynamic) private(i, j, cxv, cyv) &
  !$omp   default(none) shared(dcp, g, chn, sct, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%sw(i,j) > 0) cycle
      if (g%x(i,j) <= 0) cycle
      if (chn%have_cwd) then
        cxv = chn%cwxd(i,j)
        cyv = chn%cwyd(i,j)
      else if (sct%sdep(i,j) > 0.0 .and. sct%sfl(i,j) <= 0.0) then   ! 冪の形の σ(河道)のセル(§26.3)
        call cw_cell(g, i, j, sect_sigma(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j)), cxv, cyv)
      else
        cxv = chn%cwx(i,j)
        cyv = chn%cwy(i,j)
      end if
      s%u(i,j) = s%u(i,j) / cxv
      s%v(i,j) = s%v(i,j) / cyv
      s%vv(i,j) = sqrt(s%u(i,j)**2 + s%v(i,j)**2)
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 矩形換算水深 vh の照会(§26/§30)。σ 非適用セル・σ 無効時は h を返す。
! 水質の体積平均濃度 conc = cq/vh の分母(m_wq が使う)
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! 測線計測用のエッジ流量の観測口(§24.1 観測者規律。m_record 専用・
! 読み取り専用。2026-10-04)
!   セル (i,j) から 8 近傍セル (in,jn) へ向かうエッジの流量 [m³/s]
!   (中心セルから出る向きが正)。直前ステップで確定したエッジの単位幅
!   流量 sx_mod%mn に通過幅 l8 と通過幅係数 frw·fwd を乗じたもので、
!   連続式が水深変化に換算する体積 mne·l8·fw·dt を dt で割った量に等しい
!   (サブグリッド幅・動的開口・σ の面積ベース流束がそのまま乗る)。
!   (i,j) は自帯(js..je)のセルであること(エッジ添字 je は確定済み範囲
!   js-1..je に収まる。ハロは読まない)。(in,jn) が 8 近傍でなければ 0。
!   閉じた境界面・乾いた対・通過幅ゼロのエッジは momentum/boundary_uvmn が
!   mn を 0 にしているので、ここでは判定しない(continuous と同じ集合)。
!----------------------------------------------------------------------
! 水田の区画の畦畔・落水口のエッジの問い合わせ(表現 B。§127.8)。地形変化の掃流砂が区画の境を越えないように
! m_geomorph_fluvial が使う(§127.11。河道の堤防の okbank と同じ扱い)。区画の解像がなければ常に .false.
!----------------------------------------------------------------------
logical function m_swflow_enc_plot_walls_on()
  m_swflow_enc_plot_walls_on = chn%have_pwall
end function


logical function m_swflow_enc_plot_wall(g, i, j, k, in, jn)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j, k, in, jn      ! k は 1〜8(din/djn の向き)。(in, jn) = (i + din(k), j + djn(k))
  real :: zc
  m_swflow_enc_plot_wall = .false.
  if (.not. chn%have_pwall) return
  m_swflow_enc_plot_wall = pwall_kind(g, i, j, k, in, jn, zc) > 0
end function


!----------------------------------------------------------------------
! 側方 Neumann の辺の境界の面(自セル (i,j)、鏡像のセル (im,jm))の掃流砂に掛ける割合。m_geomorph_fluvial と
! m_geomorph_bedmix が、1 つ内側のエッジ (it,jt)-(im,jm) の流砂量をこの面へ写した後に掛ける
!   0: 掃流砂を通さない仮想壁面が横切る面。内部のエッジで掃流砂を止める壁(okbank)と同じ組: 河道の堤防(堤防のある
!      計算の、河道と陸の間。§17)と海岸堤防(§207)。水田の畦畔は外周のセルに立たない。§220
!   全壊した破堤口の続きの面(breach_share)は、全部が開いている。写す元のエッジが半分だけ開いている所(破堤口の端)では、
!      写した流砂量も半分なので、その割合で割り戻す(1 か 2)。§226
!   1: それ以外
!----------------------------------------------------------------------
function m_swflow_enc_edge_bedshare(g, s, i, j, im, jm, it, jt) result(w)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, im, jm, it, jt
  real :: w
  real :: ws                      ! 写す元のエッジが開いている割合
  w = 1.0
  if (g%bank_active) then
    if ((g%rw(i,j) > 0) .neqv. (g%rw(im,jm) > 0)) then
      w = breach_share(g, s, i, j, im, jm, .true.)
      if (w > 0.0) then
        ws = breach_share(g, s, it, jt, im, jm)
        if (ws > 0.0) w = w / ws
      end if
    end if
  end if
  if (g%swall_active) then
    if (swall_edge(g, i, j, im, jm)) w = 0.0
  end if
end function


!----------------------------------------------------------------------
function m_swflow_enc_edge_flux(i, j, in, jn) result(q)
  integer, intent(in) :: i, j, in, jn
  real :: q
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]
  integer :: k, ie, je
  real :: fw
  q = 0.0
  do k = 1, 8
    if (in - i == din(k) .and. jn - j == djn(k)) exit
  end do
  if (k > 8) return
  ie = i + die(k)
  je = j + dje(k)
  fw = 1.0
  if (chn%have_frw) fw = chn%frw(ke(k),ie,je)
  if (chn%have_fwd) fw = fw * chn%fwd(ke(k),ie,je)
  q = sign_e(k) * sx_mod%mn(ke(k),ie,je) * geo%l8(k) * fw
end function


!----------------------------------------------------------------------
! セルの単位幅流量の大きさ (m2/s)(掃流砂を辺の水の流量に沿って配る fluv_route = 1 の、割る流量。§152.8)
!   辺の流量の合成 (m, n) の大きさを、水が通る幅あたりに直したもの: 流速 u, v と同じ方向別の通水率(河道幅。§18・§26。
!   m, n はセル幅あたりのまま持っている)と、家屋の空隙率 gv で割る。自帯の有効セルだけに書く(ハロの交換は呼び出し側)。
!   m, n は時間ステップの終わりの値で、再開の直後も restore_uvmn が作り直してある。
!   rq(k) は、辺 k だけを水が通るときの、セルの単位幅流量の大きさ / 辺の流量 (1/m)(流量 (m, n) の合成の重みから。
!   正方格子では、軸の辺で 1/(2 Δx)、斜めの辺で 1/(√2 Δx)。通過幅 0 の辺は 0)
!----------------------------------------------------------------------
subroutine m_swflow_enc_cell_flux(g, s, qc, rq)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real, intent(inout) :: qc(dcp%ish:, dcp%jsh:)
  real, intent(out) :: rq(1:8)
  integer :: i, j, k
  real :: cxv, cyv
  rq(1:8) = 0.0
  do k = 1, 8
    if (geo%l8(k) > 0.0) rq(k) = sqrt(geo%w8mx(k)**2 + geo%w8my(k)**2) / geo%l8(k)
  end do
  !$omp parallel do schedule(dynamic) private(i, j, cxv, cyv) &
  !$omp   default(none) shared(dcp, g, s, chn, sct, qc)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      cxv = 1.0
      cyv = 1.0
      if (chn%have_width) then
        if (chn%have_cwd) then
          cxv = chn%cwxd(i,j)
          cyv = chn%cwyd(i,j)
        else
          cxv = chn%cwx(i,j)
          cyv = chn%cwy(i,j)
          if (sct%have_sect) then
            if (sct%sdep(i,j) > 0.0 .and. sct%sfl(i,j) <= 0.0) then   ! 冪の形の σ(河道)のセル(m_swflow_enc_post と同じ)
              call cw_cell(g, i, j, sect_sigma(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j)), cxv, cyv)
            end if
          end if
        end if
      end if
      qc(i,j) = sqrt((s%m(i,j) / cxv)**2 + (s%n(i,j) / cyv)**2) / s%gv(i,j)
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! ネスティング: エッジ量(uv, mn)の窓の書き出しと帯の書き込み
! (docs/nesting_plan.md §3.5。m_nest 専用)
!   エッジのスロット (k, ie, je)(k=1..4)はセル (ie-die(k), je-dje(k)) が
!   所有し、その k 近傍との間のエッジを表す(m_swflow_enc_edge_flux と同じ
!   規約)。export は自帯(js..je)のセルが所有するスロットだけを buf に
!   書き、他は触らない(呼び出し側がゼロ初期化し、全ランクの和 =
!   1 要素 1 寄与の allreduce で窓を共有する。§3.7)。import は帯セル
!   (inband)に接するスロット = 所有セルか近傍セルが帯にあるものを
!   vals で置換する(行は確保範囲 jsh-1..jeh 内に限る)。
!----------------------------------------------------------------------
subroutine m_swflow_enc_nest_export(ie1, ie2, je1, je2, buf)
  integer, intent(in) :: ie1, ie2, je1, je2        ! buf のエッジ添字範囲
  real, intent(inout) :: buf(1:, 1:, ie1:, je1:)   ! (1:2 = uv,mn, 1:4, ie1:ie2, je1:je2)
  integer :: i, j, k, ie, je
  do j = dcp%js, dcp%je
    do k = 1, 4
      je = j + dje(k)
      if (je < je1 .or. je > je2) cycle
      do i = dcp%ish, dcp%ieh              ! 列の確保範囲(エッジは ish-1..ieh)
        ie = i + die(k)
        if (ie < ie1 .or. ie > ie2) cycle
        buf(1, k, ie, je) = sx_mod%uv(k, ie, je)
        buf(2, k, ie, je) = sx_mod%mn(k, ie, je)
      end do
    end do
  end do
end subroutine

subroutine m_swflow_enc_nest_import(ilo, ihi, jlo, jhi, inband, vals)
  integer, intent(in) :: ilo, ihi                  ! inband の列範囲(子の確保範囲 ish..ieh。§80)
  integer, intent(in) :: jlo, jhi                  ! inband の行範囲(1..ny に切った確保範囲)
  logical, intent(in) :: inband(ilo:, jlo:)        ! 帯セルか (ilo:ihi, jlo:jhi)
  real, intent(in) :: vals(1:, 1:, ilo-1:, jlo-1:) ! (1:2 = uv,mn, 1:4, ilo-1:ihi, jlo-1:jhi)
  integer :: i, j, k, ie, je, in, jn
  logical :: band
  do je = max(jlo - 1, dcp%jsh - 1), min(jhi, dcp%jeh)
    do k = 1, 4
      j = je - dje(k)
      jn = j + djn(k)
      do ie = max(ilo - 1, dcp%ish - 1), min(ihi, dcp%ieh)
        i = ie - die(k)
        in = i + din(k)
        band = .false.
        if (i >= ilo .and. i <= ihi .and. j >= jlo .and. j <= jhi) band = inband(i, j)
        if (.not. band .and. in >= ilo .and. in <= ihi .and. jn >= jlo .and. jn <= jhi) band = inband(in, jn)
        if (.not. band) cycle
        sx_mod%uv(k, ie, je) = vals(1, k, ie, je)
        sx_mod%mn(k, ie, je) = vals(2, k, ie, je)
      end do
    end do
  end do
end subroutine


function swflow_vh(i, j, h) result(vh)
  integer, intent(in) :: i, j
  real, intent(in) :: h
  real :: vh
  if (sct%have_sect) then
    vh = sect_v(h, sct%sdep(i,j), sct%sfl(i,j))
  else
    vh = h
  end if
end function


pure function sect_v(h, d, f) result(v)
  real, intent(in) :: h, d
  real, intent(in) :: f           ! 床の割合(0 = 冪の形。> 0 = 階段形。§26.3)
  real :: v
  if (d <= 0.0) then
    v = h
  else if (f > 0.0) then
    ! 階段形: σ = f(0 < h < D)、1(h ≥ D)。vh = f·h、h ≥ D で f·D + (h − D)
    if (h >= d) then
      v = h - d * (1.0 - f)
    else if (h <= 0.0) then
      v = h
    else
      v = f * h
    end if
  else if (h >= d) then
    v = h - d * sct%sect_mfac
  else if (h <= 0.0) then
    v = h
  else
    v = d * (h / d)**sct%sect_mp1 * sct%sect_rmp1
  end if
end function


pure function sect_hinv(v, d, f) result(h)
  real, intent(in) :: v, d
  real, intent(in) :: f           ! 床の割合(sect_v と同じ)
  real :: h
  real :: vd
  if (d <= 0.0) then
    h = v
  else if (f > 0.0) then
    ! 階段形の逆写像(満杯遷移点 h = D の vh は f·D)
    if (v >= d * f) then
      h = v + d * (1.0 - f)
    else if (v <= 0.0) then
      h = v
    else
      h = v / f
    end if
  else
    vd = d * sct%sect_rmp1              ! 満杯遷移点(h=D)の vh
    if (v >= vd) then
      h = v + d * sct%sect_mfac
    else if (v <= 0.0) then
      h = v
    else
      h = d * (v * sct%sect_mp1 / d)**sct%sect_rmp1
    end if
  end if
end function


pure function sect_sigma(h, d, f) result(sg)
  real, intent(in) :: h, d
  real, intent(in) :: f           ! 床の割合(sect_v と同じ)
  real :: sg
  if (d <= 0.0 .or. h >= d) then
    sg = 1.0
  else if (f > 0.0) then
    sg = f
  else if (h <= 0.0) then
    sg = sect_sgmin
  else
    sg = max((h / d)**sct%sect_m, sect_sgmin)
  end if
end function


!----------------------------------------------------------------------
! 断面遷移深さ D の構築(§26)
!   優先: 堤防有効かつ天端が有効なセルは D = zbank − 河床(σ の満杯
!   遷移点と堰天端が入力から整合する)。なければ掘り込み深さ分布 g%drw。
!   河道セル(rw>0)のみ。ため池(rscap>0)とダム捕捉帯は hrs 系の
!   機構と競合するため σ 非適用(D=0)。天端 screst を記録して init 時点の
!   河床 s%z との差で D を作り、河床変動後は m_swflow_enc_sdep_update が追従させる。
!   どの天端を記録するかは入力の河床 g%z で決める。s%z で決めると、河床が天端より
!   高い時に保存して再開したセルだけ天端の記録がなくなり、河床が下がっても D が
!   戻らない(実バグ。§7.10)
!----------------------------------------------------------------------
subroutine build_sdep(g, b, s)
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(in) :: s
  integer :: i, j, ist, k
  real :: d
  logical :: okbank

  allocate(sct%sdep(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(sct%sfl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)   ! 河道は冪の形(§26.3)
  allocate(sct%screst(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = screst_none)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (g%x(i,j) <= 0) cycle
      if (g%rw(i,j) <= 0) cycle
      if (g%rscap(i,j) > 0.0) cycle
      ! 天端: 堤防の天端が入力の河床より上ならそれ、なければ掘り込み指定の
      ! 元地盤 g%z + drw(g%z は入力地形 = 初期河床。河床が動いても天端は
      ! 動かない = 河床低下で D が増え、堆積で減る。天端まで埋まれば D = 0 で
      ! 矩形に退化)。初期(s%z = g%z)の D は従来の定義と同値
      d = 0.0
      okbank = .false.
      if (g%bank_active) okbank = g%zbank(i,j) > max(zbank_min, g%z(i,j))
      if (okbank) then
        sct%screst(i,j) = g%zbank(i,j)
        d = max(sct%screst(i,j) - s%z(i,j), 0.0)
      else if (g%drw_active) then
        if (g%drw(i,j) > 0.0) then
          sct%screst(i,j) = g%z(i,j) + g%drw(i,j)
          d = max(sct%screst(i,j) - s%z(i,j), 0.0)
        end if
      end if
      sct%sdep(i,j) = d
    end do
  end do

  ! ダム捕捉帯セルは σ 非適用(hrs へ h1 をそのまま移すため。§22)
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_dam) cycle
    do k = 1, b%struct(ist)%ncin
      i = b%struct(ist)%cin(1,k)
      j = b%struct(ist)%cin(2,k)
      if (j < dcp%jsh .or. j > dcp%jeh) cycle
      sct%sdep(i,j) = 0.0
      sct%screst(i,j) = screst_none
    end do
  end do

end subroutine


!----------------------------------------------------------------------
! 河床変動後の σ 遷移深さ D の更新(§26。2026-10-04)
!   D(t) = 天端 screst − s%z(t)。D が変わったセルは保存量の矩形換算水深
!   vh = ∫σ dh を保ったまま真の水深 h を読み替える(体積は sect_v/hinv の
!   往復精度 1 ULP で保存)。e = z + h も回復する。
!   呼び出しは z を更新するプロセス(geomorph・溶岩・外部 z)の後、統計・
!   出力の前(run_step)。z のハロは各プロセスが交換済みなので sdep は
!   帯+ハロで更新できる。h の読み替えは自帯のみ(ハロ h は次ステップ頭の
!   交換で最新化)。σ 無効なら no-op。D が変わらなければ何も書かない
!----------------------------------------------------------------------
subroutine m_swflow_enc_sdep_update(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j, ich
  real :: dnew, vh
  logical :: changed
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  if (.not. sct%have_sect) return
  changed = .false.
  !$omp parallel do schedule(dynamic) private(i, j, dnew, vh) reduction(.or.:changed) &
  !$omp   default(none) shared(dcp, g, sct, s)
  do j = dcp%jsh, dcp%jeh
    do i = g%wx(1,j), g%wx(2,j)   ! screst は有効セルにしかない(§79)
      if (sct%screst(i,j) <= screst_none) cycle
      dnew = max(sct%screst(i,j) - s%z(i,j), 0.0)
      if (dnew == sct%sdep(i,j)) cycle
      if (j >= dcp%js .and. j <= dcp%je) then
        vh = sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
        s%h(i,j) = sect_hinv(vh, dnew, sct%sfl(i,j))
        s%e(i,j) = s%z(i,j) + s%h(i,j)
        changed = .true.
      end if
      sct%sdep(i,j) = dnew
      s%sdep(i,j) = dnew                 ! 写し(§26.2)
    end do
  end do
  !$omp end parallel do
  ! af(実効平面積率)は σ(h, D) を含むため更新する。D が変わったかは全ランクで集める
  ! (逐次は領域のどこかで変われば全セルを更新するので、それと同じにする。update_af は
  ! ハロの行も交換する collective。§128)
  ich = 0
  if (changed) ich = 1
  call par_allreduce_maxi(ich)
  if (ich > 0) call update_af(g, s)
end subroutine


!----------------------------------------------------------------------
! 階段形の断面の登録(水田の二室化。§26.3・§127.6)
!   dstep > 0 のセルを、遷移深さ D = dstep・床の割合 f = fstep の σ のセル(h < D で σ = f、h ≥ D で 1)に
!   する。m_paddy_init が swflow の init の後に 1 度だけ呼ぶ(collective: update_af がハロを交換する)。
!   河道の σ(冪の形)と同じ配列に載せる(水田のセルは河道セルに置けないので重ならない)。D は河床変動に
!   追従しない(天端の記録 screst を持たない = m_swflow_enc_sdep_update の対象外)。真の水深 s%h はそのまま
!   (水位として読み替え、矩形換算水深 vh は次の連続式の頭で作る)
!----------------------------------------------------------------------
subroutine m_swflow_enc_set_step_sect(g, s, dstep, fstep)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dstep(dcp%ish:, dcp%jsh:)   ! 遷移深さ D (m。0 = 登録しない)
  real, intent(in) :: fstep(dcp%ish:, dcp%jsh:)   ! 床の割合 f (0 < f < 1)
  integer :: i, j
  if (.not. sct%have_sect) then
    ! 河道の σ がない計算: 配列をここで作る(冪の形の定数は既定の m = 0 のまま。河道のセルはない)
    allocate(sct%sdep(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(sct%sfl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(sct%screst(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = screst_none)
    sct%have_sect = .true.
    s%sect_m = sct%sect_m
    s%sect_mp1 = sct%sect_mp1
    s%sect_rmp1 = sct%sect_rmp1
    s%sect_mfac = sct%sect_mfac
  end if
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (dstep(i,j) <= 0.0) cycle
      sct%sdep(i,j) = dstep(i,j)
      sct%sfl(i,j) = fstep(i,j)
      sct%screst(i,j) = screst_none
    end do
  end do
  if (allocated(s%sdep)) deallocate(s%sdep)
  allocate(s%sdep(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = sct%sdep)
  if (allocated(s%sfl)) deallocate(s%sfl)
  allocate(s%sfl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = sct%sfl)
  call update_af(g, s)
end subroutine


!----------------------------------------------------------------------
! 実効平面積率 af の更新(§25/§26)
!   af = gv × wfrac × (v(h)/h)。h×af = 真の貯水体積/セル面積 となる
!   (v(h)/h は深さ平均の湿潤率)。幅・σ とも無効の場合は呼ばれず、
!   af は m_state_init の gv のまま(従来の S とビット一致)
!----------------------------------------------------------------------
subroutine update_af(g, s)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: base

  !$omp parallel do schedule(dynamic) private(i, j, base) &
  !$omp   default(none) shared(dcp, g, s, chn, sct)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      base = s%gv(i,j)
      if (chn%have_width) base = base * chn%wfrac(i,j)
      if (sct%have_sect) then
        if (sct%sdep(i,j) > 0.0) then
          if (s%h(i,j) > 0.0) then
            base = base * (sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j)) / s%h(i,j))
          else
            base = base * sect_sgmin
          end if
        end if
      end if
      s%af(i,j) = base
    end do
  end do
  !$omp end parallel do
  ! ハロの行も持ち主の値にそろえる(堤防の越流の追い越し上限 cap_overshoot が、帯の境の
  ! 堤防エッジで隣の行(ハロ)のセルの af を読む。§128)。呼ぶ条件(幅・σ・可動 gv)は
  ! 全ランク同値なので collective の条件を満たす
  call par_halo_cell(s%af)

end subroutine

!----------------------------------------------------------------------
! 文脈の付け替え(複数インスタンス。§71)
!   alloc は m_main_instances_alloc が n > 1 のときだけ呼ぶ。swap は現在
!   のモジュール変数を枠 kout に退避し、枠 kin の中身を現在にする
!   (Check_modstate.py が名前の網羅を検査する)
!----------------------------------------------------------------------
subroutine m_swflow_enc_ctx_alloc(n)
  integer, intent(in) :: n
  if (allocated(enc_ctx)) call par_stop("m_swflow_enc_ctx_alloc: already allocated")
  if (n < 1) call par_stop("m_swflow_enc_ctx_alloc: n must be >= 1")
  allocate(enc_ctx(n))
end subroutine

subroutine m_swflow_enc_ctx_swap(kout, kin)
  integer, intent(in) :: kout, kin
  if (.not. allocated(enc_ctx)) call par_stop("m_swflow_enc_ctx_swap: not allocated")
  if (kout == kin) return
  associate (c => enc_ctx(kout), d => enc_ctx(kin))
    call move_alloc(opt, c%opt);     call move_alloc(d%opt, opt)
    call move_alloc(nhp, c%nhp);     call move_alloc(d%nhp, nhp)
    call move_alloc(dbr, c%dbr);     call move_alloc(d%dbr, dbr)
    call move_alloc(chn, c%chn);     call move_alloc(d%chn, chn)
    call move_alloc(sct, c%sct);     call move_alloc(d%sct, sct)
    call move_alloc(geo, c%geo);     call move_alloc(d%geo, geo)
    call move_alloc(bcs, c%bcs);     call move_alloc(d%bcs, bcs)
    call move_alloc(sx_mod, c%sx_mod);  call move_alloc(d%sx_mod, sx_mod)
    call move_alloc(tx_mod, c%tx_mod);  call move_alloc(d%tx_mod, tx_mod)
    call move_alloc(td_mod, c%td_mod);  call move_alloc(d%td_mod, td_mod)
    call move_alloc(nh_mod, c%nh_mod);  call move_alloc(d%nh_mod, nh_mod)
  end associate
end subroutine

subroutine m_swflow_enc_ctx_dispose()
  ! 枠を解放する(全インスタンスの finalize 後に m_main が呼ぶ)
  if (allocated(enc_ctx)) deallocate(enc_ctx)
end subroutine

!----------------------------------------------------------------------
! 外部データ付き放射境界(Flather)の適用層の添字表を b%ext から作り直す
!   (nesting_plan §15.3)。bc_init も同じ手続きを呼ぶが、ネストの供給者は
!   swflow の init より後(nest_setup_child)に b%ext を登録するため、登録後に
!   これを呼ぶ。現在のインスタンス(select 済み)の bcs に対して働く
!----------------------------------------------------------------------
subroutine m_swflow_enc_bc_ext_init(g, b)
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  call bc_ext_init(g, b)
end subroutine

!----------------------------------------------------------------------
! ネスティングの帯の φ(非静水圧。nesting_plan §16)
!   nh_active: 現在のインスタンスで NH が有効か(m_nest が窓の φ スロットの
!     要否を決める)。
!   nh_export: 親側。自帯の行の φ(前回の射影の解 = 窓を写す時刻の φ)を
!     buf(i1:i2, j1:j2) に写す(NH 無効なら触らない = 0 のまま。帯外は触らない)。
!   nh_import: 子側。dirichlet が真なら帯セル(inband)を φ の Dirichlet 既知セルに
!     し、その値を置く(毎サブステップ)。偽なら帯 + 余白(nh_bc_margin。他の強制
!     境界と同じ)を強制境界(fmask)として静水圧に退化させる(nest_nh = 0)。
!     NH 無効なら何もしない
!----------------------------------------------------------------------
logical function m_swflow_enc_nh_active()
  m_swflow_enc_nh_active = nhp%nh_active
end function

subroutine m_swflow_enc_nh_export(i1, i2, j1, j2, buf)
  integer, intent(in) :: i1, i2, j1, j2
  real, intent(inout) :: buf(i1:, j1:)
  call nh_export(i1, i2, j1, j2, buf)
end subroutine

subroutine m_swflow_enc_nh_import(nx, ny, ilo, ihi, jlo, jhi, nb, inband, phival, dirichlet)
  integer, intent(in) :: nx, ny, ilo, ihi, jlo, jhi, nb   ! nb = 帯の幅(nest_nh = 0 の余白の基準)。ilo/ihi = 子の列の確保範囲
  logical, intent(in) :: inband(ilo:, jlo:)
  real, intent(in) :: phival(ilo:, jlo:)
  logical, intent(in) :: dirichlet
  call nh_import(nx, ny, ilo, ihi, jlo, jhi, nb, inband, phival, dirichlet)
end subroutine

end module
