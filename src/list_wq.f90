module list_wq
  ! ============ 水質(負荷流出)設定ファイルの読み込み(&list_wq) ============
  ! list_* は namelist を読むだけ。解釈・検証・導出(セル検証、単位換算、
  ! 系列の変換など)は m_wq の init が行う(developer.md §12, §30)
  ! ==========================================================================
  use m_sysparam, only : t_sysparam
  use m_parallel, only : par_info, par_stop
  implicit none
  private
  public :: t_list_wq
  public :: list_wq_read
  public :: nwqgmax, nwqcmax, nwqvmax, nwqfmax, nwqsmax, nwqpmax

  integer, parameter :: maxpathlen = 256
  integer, parameter :: nwqgmax = 20     ! 発生源グループの最大数(点源・面源各)
  integer, parameter :: nwqcmax = 400    ! 1グループのセル最大数(inline 指定時)
  integer, parameter :: nwqvmax = 400    ! 負荷・濃度時系列の最大点数
  integer, parameter :: nwqfmax = 40     ! 境界流入区間の最大数
  integer, parameter :: nwqsmax = 50     ! 水位規定セル群の最大数(&list_bound_stage と同じ)
  integer, parameter :: nwqpmax = 4      ! 表面蓄積プールの成分の最大数(wq_pool_frac。§206)

  type t_list_wq
    integer :: f_wq = 1                            ! 0 でファイルを残したまま一時無効化
    real :: wq_c0 = 0.0                            ! 初期濃度 (mg/L。一様)
    character(len=maxpathlen) :: fn_wq_c0 = ""     ! 初期濃度の分布ファイル (mg/L。wq_c0 と排他。§145)
    real :: wq_sea_conc = -9999.0                  ! 海域マスクの海セルから陸へ入る水の濃度 (mg/L。
                                                   !   省略 = 清水。§145)
    integer :: f_wq_infil = 1                      ! 浸透時の輸送物質 (0:地表に残留=粒子態向け,
                                                   !   1:濃度同伴で地下質量プール cg へ=溶存態向け)
    real :: wq_rg = -9999.0                        ! 地下輸送の遅延化係数 R (>=1。平衡吸着の
                                                   !   遅延 = 側方移流・湧出の実効濃度を 1/R に。
                                                   !   省略 = 1(遅延なし)。§30 W3)
    real :: wq_kd = -9999.0                        ! 平衡分配係数 Kd (L/kg。溶存⇄粒子態の
                                                   !   二相分配。要 f_suspend。wq_vs と排他。
                                                   !   省略 = 分配なし(単相)。§30.6)
    real :: wq_thalf = -9999.0                     ! 半減期 (day。放射性核種等。wq_k20 と排他)
    real :: wq_k20 = -9999.0                       ! 一次減衰係数 (1/day。20℃基準。温度補正は将来)
    real :: wq_vs = -9999.0                        ! 沈降速度 (m/day。地表水と水田のタンク。行き先は f_wq_settle)
    real :: wq_diff = -9999.0                      ! 水平の混合係数 D (m2/s。地表水の濃度の勾配に
                                                   !   比例する拡散。省略 = 混合なし。§145)
    real :: wq_disp_l = -9999.0                    ! 流れの方向の分散の係数 α_L (D_L = α_L h u*。無次元。
                                                   !   省略 = wq_disp_t と同じ = 等方。§243)
    real :: wq_disp_t = -9999.0                    ! 流れに横断する方向の分散の係数 α_T (D_T = α_T h u*。
                                                   !   無次元。省略 = 0。両方省略 = 分散なし。§243)
    real :: wq_csat = -9999.0                      ! 溶解度(飽和濃度 mg/L)。超えた分と干上がった
                                                   !   セルの物質を表面蓄積プールへ析出させ、未飽和の
                                                   !   水へ溶かす。省略 = 上限なし(§145)
    real :: wq_kdis = -9999.0                      ! 析出物の溶解の物質移動係数 (m/day。要 wq_csat)。
                                                   !   省略 = 水に触れた分は飽和まで瞬時に溶ける
    ! ---- 点源(セル群+負荷 g/s。一定 wq_pt_load か時系列 wq_pt_series の排他)----
    integer, allocatable :: wq_pt_cell(:,:,:)      ! セル (1:2, 1:nwqcmax, 1:nwqgmax)
    character(len=maxpathlen) :: fn_wq_pt_cell(1:nwqgmax) = ""  ! セル一覧ファイル(inline との排他)
    real :: wq_pt_load(1:nwqgmax) = -9999.0        ! 一定負荷 (g/s。グループ合計)
    real, allocatable :: wq_pt_series(:,:,:)       ! 負荷時系列 (1:2, 1:nwqvmax, 1:nwqgmax)
                                                   !   = (t=0 からの経過日, g/s)
    ! ---- 面源(セル群+原単位 kg/ha/day。同上)----
    integer, allocatable :: wq_ar_cell(:,:,:)
    character(len=maxpathlen) :: fn_wq_ar_cell(1:nwqgmax) = ""
    real :: wq_ar_load(1:nwqgmax) = -9999.0        ! 原単位 (kg/ha/day)
    real, allocatable :: wq_ar_series(:,:,:)       ! (経過日, kg/ha/day)
    ! ---- 分布面源(全有効セル。原単位 kg/ha/day のセル別分布。一定)----
    !   点源・面源・境界流入と排他でなく重ね合わせ(背景負荷+特定源)
    character(len=maxpathlen) :: fn_wq_map = ""    ! 原単位分布ファイル名 (kg/ha/day)
    real :: wq_map_factor = 1.0                    ! 分布への倍率(校正用)
    integer :: f_wq_map = 0                        ! 分布の解釈 (0:地表水へ直接投入,
                                                   !   1:表面蓄積プールへの蓄積レート)
    ! ---- 表面蓄積プール+洗い出し(buildup-washoff。L-Q 非線形の機構)----
    real :: wq_bd_rate = -9999.0                   ! 一様蓄積レート (kg/ha/day。
                                                   !   f_wq_map=1 と排他)
    real :: wq_bd_max = -9999.0                    ! 蓄積上限 (kg/ha。省略で線形無限)
    real :: wq_bd0 = -9999.0                       ! 一様初期プール (kg/ha)
    character(len=maxpathlen) :: fn_wq_bd0 = ""    ! 初期プール分布 (kg/ha。wq_bd0 と排他)
    real :: wq_pool_frac(1:nwqpmax) = -9999.0      ! プールを洗い出されやすさの違う成分に分ける割合
                                                   !   (合計 1。省略 = 1 成分。§206)
    real :: wq_wash_kr(1:nwqpmax) = -9999.0        ! 雨滴洗い出し係数 (1/m。雨 1 m あたりの
                                                   !   洗い出し割合 = SWMM c1[1/mm]×1000。成分ごと)
    real :: wq_wash_kf(1:nwqpmax) = -9999.0        ! せん断洗い出し係数 (1/s。成分ごと)
    real :: wq_wash_tauc = -9999.0                 ! 限界せん断応力 (N/m2。kf に必須。全成分に共通)
    integer :: f_wq_settle = 0                     ! 沈降の行き先 (0:河床へ消失,
                                                   !   1:蓄積プールへ=再懸濁サイクル)
    ! ---- 降雨中濃度(湿性沈着。地表到達雨量 × 濃度で全域投入)----
    ! ---- 管路連続体層との連携(下水噴出の衛生リスク評価。§30 追記)----
    real :: wq_gwc_conc = -9999.0                  ! 噴出・陸側吐口水の固定濃度 (mg/L。
                                                   !   >= 0 で管路連携が有効。要 f_gwconduit=1)
    integer :: f_wq_gwc_in = 1                     ! 枡流入時の輸送物質 (0:地表に残留,
                                                   !   1:濃度同伴で管路台帳へ除去)
    real :: wq_rain_conc = -9999.0                 ! 一定濃度 (mg/L。wq_rain_series と排他)
    real, allocatable :: wq_rain_series(:,:)       ! (1:2, 1:nwqvmax) = (経過日, mg/L)
    ! ---- 境界流入濃度(list_boundary の区間流入番号ごと。一定か時系列)----
    real :: wq_in_conc(1:nwqfmax) = -9999.0        ! 一定濃度 (mg/L)
    real, allocatable :: wq_in_series(:,:,:)       ! (1:2, 1:nwqvmax, 1:nwqfmax) = (経過日, mg/L)
    ! ---- 水位規定セルの境界濃度(list_boundary の水位規定セル群の番号ごと。一定か時系列。
    !      省略 = 清水。水位規定セルは輸送物質にとって系外の水。§30.9)----
    real :: wq_stage_conc(1:nwqsmax) = -9999.0     ! 一定濃度 (mg/L)
    real, allocatable :: wq_stage_series(:,:,:)    ! (1:2, 1:nwqvmax, 1:nwqsmax) = (経過日, mg/L)
  end type

contains

!----------------------------------------------------------------------
! 水質設定ファイルを読み込む(大配列は allocatable 成分とし、グループが
! 存在した場合のみ充填する — list_boundary / list_structure の流儀)
!----------------------------------------------------------------------
subroutine list_wq_read(p, list)
  type(t_sysparam), intent(in) :: p
  type(t_list_wq), intent(inout) :: list

  integer :: f_wq
  real :: wq_c0
  character(len=maxpathlen) :: fn_wq_c0
  real :: wq_sea_conc
  integer :: f_wq_infil
  real :: wq_rg
  real :: wq_kd
  real :: wq_thalf, wq_k20, wq_vs
  real :: wq_diff, wq_csat, wq_kdis
  real :: wq_disp_l, wq_disp_t
  integer :: wq_pt_cell(1:2,1:nwqcmax,1:nwqgmax)
  character(len=maxpathlen) :: fn_wq_pt_cell(1:nwqgmax)
  real :: wq_pt_load(1:nwqgmax)
  real :: wq_pt_series(1:2,1:nwqvmax,1:nwqgmax)
  integer :: wq_ar_cell(1:2,1:nwqcmax,1:nwqgmax)
  character(len=maxpathlen) :: fn_wq_ar_cell(1:nwqgmax)
  real :: wq_ar_load(1:nwqgmax)
  real :: wq_ar_series(1:2,1:nwqvmax,1:nwqgmax)
  character(len=maxpathlen) :: fn_wq_map
  real :: wq_map_factor
  integer :: f_wq_map
  real :: wq_bd_rate, wq_bd_max, wq_bd0
  character(len=maxpathlen) :: fn_wq_bd0
  real :: wq_pool_frac(1:nwqpmax), wq_wash_kr(1:nwqpmax), wq_wash_kf(1:nwqpmax), wq_wash_tauc
  integer :: f_wq_settle
  real :: wq_gwc_conc
  integer :: f_wq_gwc_in
  real :: wq_rain_conc
  real :: wq_rain_series(1:2,1:nwqvmax)
  real :: wq_in_conc(1:nwqfmax)
  real :: wq_in_series(1:2,1:nwqvmax,1:nwqfmax)
  real :: wq_stage_conc(1:nwqsmax)
  real :: wq_stage_series(1:2,1:nwqvmax,1:nwqsmax)
  integer :: un
  integer :: ios
  character(len=1024) :: iom

  namelist /list_wq/ f_wq, wq_c0, f_wq_infil, wq_rg, wq_kd, wq_thalf, wq_k20, wq_vs, &
                     wq_diff, wq_disp_l, wq_disp_t, wq_csat, wq_kdis, &
                     fn_wq_c0, wq_sea_conc, &
                     wq_pt_cell, fn_wq_pt_cell, wq_pt_load, wq_pt_series, &
                     wq_ar_cell, fn_wq_ar_cell, wq_ar_load, wq_ar_series, &
                     fn_wq_map, wq_map_factor, f_wq_map, &
                     wq_bd_rate, wq_bd_max, wq_bd0, fn_wq_bd0, &
                     wq_pool_frac, wq_wash_kr, wq_wash_kf, wq_wash_tauc, f_wq_settle, &
                     wq_gwc_conc, f_wq_gwc_in, &
                     wq_rain_conc, wq_rain_series, &
                     wq_in_conc, wq_in_series, &
                     wq_stage_conc, wq_stage_series

  f_wq = list%f_wq
  wq_c0 = list%wq_c0
  fn_wq_c0 = list%fn_wq_c0
  wq_sea_conc = list%wq_sea_conc
  f_wq_infil = list%f_wq_infil
  wq_rg = list%wq_rg
  wq_kd = list%wq_kd
  wq_thalf = list%wq_thalf
  wq_k20 = list%wq_k20
  wq_vs = list%wq_vs
  wq_diff = list%wq_diff
  wq_disp_l = list%wq_disp_l
  wq_disp_t = list%wq_disp_t
  wq_csat = list%wq_csat
  wq_kdis = list%wq_kdis
  wq_pt_cell = -9999
  fn_wq_pt_cell = list%fn_wq_pt_cell
  wq_pt_load = list%wq_pt_load
  wq_pt_series = -9999.0
  wq_ar_cell = -9999
  fn_wq_ar_cell = list%fn_wq_ar_cell
  wq_ar_load = list%wq_ar_load
  wq_ar_series = -9999.0
  fn_wq_map = list%fn_wq_map
  wq_map_factor = list%wq_map_factor
  f_wq_map = list%f_wq_map
  wq_bd_rate = list%wq_bd_rate
  wq_bd_max = list%wq_bd_max
  wq_bd0 = list%wq_bd0
  fn_wq_bd0 = list%fn_wq_bd0
  wq_pool_frac = list%wq_pool_frac
  wq_wash_kr = list%wq_wash_kr
  wq_wash_kf = list%wq_wash_kf
  wq_wash_tauc = list%wq_wash_tauc
  f_wq_settle = list%f_wq_settle
  wq_gwc_conc = list%wq_gwc_conc
  f_wq_gwc_in = list%f_wq_gwc_in
  wq_rain_conc = list%wq_rain_conc
  wq_rain_series = -9999.0
  wq_in_conc = list%wq_in_conc
  wq_in_series = -9999.0
  wq_stage_conc = list%wq_stage_conc
  wq_stage_series = -9999.0

  call par_info("reading list_wq in "//trim(p%fn_wq))
  open(newunit=un, file=trim(p%fn_wq), status='old', iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_wq: cannot open "//trim(p%fn_wq)//": "//trim(iom))
  read(un, nml=list_wq, iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_wq: cannot read namelist: "//trim(iom))
  close(un)

  list%f_wq = f_wq
  list%wq_c0 = wq_c0
  list%fn_wq_c0 = fn_wq_c0
  list%wq_sea_conc = wq_sea_conc
  list%f_wq_infil = f_wq_infil
  list%wq_rg = wq_rg
  list%wq_kd = wq_kd
  list%wq_thalf = wq_thalf
  list%wq_k20 = wq_k20
  list%wq_vs = wq_vs
  list%wq_diff = wq_diff
  list%wq_disp_l = wq_disp_l
  list%wq_disp_t = wq_disp_t
  list%wq_csat = wq_csat
  list%wq_kdis = wq_kdis
  allocate(list%wq_pt_cell(1:2,1:nwqcmax,1:nwqgmax), source = wq_pt_cell)
  list%fn_wq_pt_cell = fn_wq_pt_cell
  list%wq_pt_load = wq_pt_load
  allocate(list%wq_pt_series(1:2,1:nwqvmax,1:nwqgmax), source = wq_pt_series)
  allocate(list%wq_ar_cell(1:2,1:nwqcmax,1:nwqgmax), source = wq_ar_cell)
  list%fn_wq_ar_cell = fn_wq_ar_cell
  list%wq_ar_load = wq_ar_load
  allocate(list%wq_ar_series(1:2,1:nwqvmax,1:nwqgmax), source = wq_ar_series)
  list%fn_wq_map = fn_wq_map
  list%wq_map_factor = wq_map_factor
  list%f_wq_map = f_wq_map
  list%wq_bd_rate = wq_bd_rate
  list%wq_bd_max = wq_bd_max
  list%wq_bd0 = wq_bd0
  list%fn_wq_bd0 = fn_wq_bd0
  list%wq_pool_frac = wq_pool_frac
  list%wq_wash_kr = wq_wash_kr
  list%wq_wash_kf = wq_wash_kf
  list%wq_wash_tauc = wq_wash_tauc
  list%f_wq_settle = f_wq_settle
  list%wq_gwc_conc = wq_gwc_conc
  list%f_wq_gwc_in = f_wq_gwc_in
  list%wq_rain_conc = wq_rain_conc
  allocate(list%wq_rain_series(1:2,1:nwqvmax), source = wq_rain_series)
  list%wq_in_conc = wq_in_conc
  allocate(list%wq_in_series(1:2,1:nwqvmax,1:nwqfmax), source = wq_in_series)
  list%wq_stage_conc = wq_stage_conc
  allocate(list%wq_stage_series(1:2,1:nwqvmax,1:nwqsmax), source = wq_stage_series)

end subroutine

end module
