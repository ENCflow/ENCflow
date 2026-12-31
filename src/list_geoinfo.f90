!======================================================================
module list_geoinfo
  use m_sysparam, only : t_sysparam
  use m_nmlfile, only : nmlfile_open
  use m_parallel, only : par_info, par_stop
  implicit none
  private

  public :: t_list_geoinfo
  public :: list_geoinfo_read

  integer, parameter :: maxpathlen = 256
  integer, parameter :: maxnamelen = 32

  type t_list_geoinfo
    integer :: nx = 0
    integer :: ny = 0
    real :: dx = 0
    real :: dy = 0
    real :: lx = 0
    real :: ly = 0
    integer :: epsg = 0                        ! 格子の CRS の EPSG コード(0:不明。GeoTIFF 用)
    real :: z0 = 0                             ! 地盤高固定値
    real :: rn0 = 0.015                        ! 粗度係数固定値
    real :: mag_z = 1                          ! 地盤高倍率
    real :: min_gv = 0.001                     ! 家屋の空隙率の最小値
    real :: min_bb = 0.001                     ! 家屋の平均サイズの最小値
    real :: depth_rw = 0.0                     ! 河道マスク部の掘り込み深さ(河道マスク有りの場合のみ有効)
    real :: rn0_rw = -1.0                      ! 河道マスク部の固定粗度係数(負値の場合は設定せず。
                                               !   正値なら f_rntype=0/1 いずれの粗度も河道セルで
                                               !   上書きする。掘り込み指定の有無と独立。§38)
    integer :: f_sdtype = 0                    ! 土層厚タイプ (0:固定値, 1:ファイル)。gwflow 用
    real :: sd0 = 0.0                          ! 土層厚固定値 (m)
    real :: sy0 = 0.2                          ! 比湧水量(= 有効間隙率 n_e。gwflow 用)
    character(len=maxnamelen) :: f_user_routine = ""  ! ユーザールーチン識別名
    integer :: f_ztype = 0                     ! 地盤高タイプ (0:固定値, 1:ファイル)
    integer :: f_rntype = 0                    ! 粗度係数タイプ (0:固定値, 1:ファイル)
    integer :: f_masktype = 0                  ! 領域マスクのタイプ (0:なし, 1:ファイル, 2:自動)
    character(len=maxpathlen) :: fn_z = ""     ! 地盤高ファイル名
    character(len=maxpathlen) :: fn_mask = ""  ! 領域マスクファイル名
    character(len=maxpathlen) :: fn_sw = ""    ! 海域マスクファイル名
    character(len=maxpathlen) :: fn_rw = ""    ! 河道マスクファイル名
    ! ---- 海岸堤防(仮想壁面の海岸応用。§17.1。指定は河川堤防と独立)----
    character(len=maxpathlen) :: fn_seaside = ""  ! 海側マスク(0/1)。sw>0 は常に海側扱い
                                                  ! (潮位ケースは省略可・津波ケースは必須)
    character(len=maxpathlen) :: fn_seawall = ""  ! 天端分布(陸側セル位置。-900 以下はなし)
    real :: seawall0 = -9999.0                 ! 一律天端値(fn_seawall と排他。海側に接する
                                               !   全陸セルへ自動付与=海岸線全周の壁)
    integer :: f_seawall_datum = 2             ! 高さの基準(1:自セル地盤基準, 2:絶対標高=既定)
    integer :: f_seawall_mode = 0              ! 水理モード(0:越流のみ, 1:フラップ=陸閘・水門,
                                               !   2:強制排水=排水機場。f_bank_mode と同義)
    character(len=maxpathlen) :: fn_depth_rw = ""  ! 河床掘り込み深さ分布ファイル名(河道セルのみ有効。無指定なら depth_rw)
    character(len=maxpathlen) :: fn_rn = ""    ! 粗度係数ファイル名
    character(len=maxpathlen) :: fn_gv = ""    ! 家屋の空隙率ファイル名
    character(len=maxpathlen) :: fn_bb = ""    ! 家屋の平均寸法ファイル名
    character(len=maxpathlen) :: fn_rscap = "" ! ため池の限界貯留高ファイル名
    character(len=maxpathlen) :: fn_sd = ""    ! 土層厚ファイル名
    ! ---- 樹木・樹林の抵抗(植生の抗力。fn_vegdrag1 を与えると有効。§188)----
    character(len=maxpathlen) :: fn_vegdrag1 = ""  ! 層 1 の抵抗の密度 C_D·a (1/m)
    character(len=maxpathlen) :: fn_vegdrag2 = ""  ! 層 2 の C_D·a(任意)
    character(len=maxpathlen) :: fn_vegdrag3 = ""  ! 層 3 の C_D·a(任意)
    character(len=maxpathlen) :: fn_vegtop1 = ""   ! 層 1 の上端の地面からの高さ (m)
    character(len=maxpathlen) :: fn_vegtop2 = ""   ! 層 2 の上端 (m)
    character(len=maxpathlen) :: fn_vegtop3 = ""   ! 層 3 の上端 (m)。最も上の層の上端を省くと、
                                                   !   その層は無限に高い(水没しない)
    integer :: f_vegsub = 1                        ! 全層が水没したときの式(1: Baptist ら 2007、
                                                   !   0: 樹高までの抗力)
  end type


contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! 地理情報パラメータファイルを読み込む
!----------------------------------------------------------------------
subroutine list_geoinfo_read(p, list)
  type(t_sysparam), intent(in) :: p
  type(t_list_geoinfo), intent(inout) :: list
  integer :: nx, ny
  real :: dx, dy
  real :: lx, ly
  integer :: epsg               ! 格子の CRS の EPSG コード(0:不明)
  real :: z0                    ! 地盤高固定値
  real :: rn0                   ! 粗度係数固定値
  real :: mag_z                 ! 地盤高倍率
  real :: min_gv                ! 家屋の空隙率の最小値
  real :: min_bb                ! 家屋の平均サイズの最小値
  real :: depth_rw              ! 河道マスク部の掘り込み深さ
  real :: rn0_rw                ! 河道マスク部の固定粗度係数
  integer :: f_sdtype           ! 土層厚タイプ (0:固定値, 1:ファイル)
  real :: sd0                   ! 土層厚固定値 (m)
  real :: sy0                   ! 比湧水量(= 有効間隙率 n_e)
  character(len=maxnamelen) :: f_user_routine  ! ユーザールーチン識別名
  integer :: f_ztype            ! 地盤高タイプ (0:固定値, 1:テキストファイル)
  integer :: f_rntype           ! 粗度係数タイプ (0:固定値, 1:ファイル)
  integer :: f_masktype         ! 粗度係数タイプ (0:なし, 1:テキストファイル)
  character(:), allocatable :: fn_z      ! 地盤高ファイル名
  character(:), allocatable :: fn_rn     ! 粗度係数ファイル名
  character(:), allocatable :: fn_mask   ! 領域マスクファイル名
  character(:), allocatable :: fn_sw     ! 海域マスクファイル名
  character(:), allocatable :: fn_rw     ! 河道マスクファイル名
  character(len=maxpathlen) :: fn_seaside, fn_seawall
  real :: seawall0
  integer :: f_seawall_datum, f_seawall_mode
  character(:), allocatable :: fn_depth_rw  ! 河床掘り込み深さ分布ファイル名
  character(:), allocatable :: fn_gv     ! 家屋の空隙率ファイル名
  character(:), allocatable :: fn_bb     ! 家屋の平均寸法ファイル名
  character(:), allocatable :: fn_rscap  ! ため池の限界貯留高ファイル名
  character(:), allocatable :: fn_sd     ! 土層厚ファイル名
  character(len=maxpathlen) :: fn_vegdrag1, fn_vegdrag2, fn_vegdrag3  ! 層ごとの C_D·a
  character(len=maxpathlen) :: fn_vegtop1, fn_vegtop2, fn_vegtop3     ! 層ごとの上端
  integer :: f_vegsub           ! 全層が水没したときの式
  integer :: un
  integer :: ios
  character(len=1024) :: iom
  namelist /list_geoinfo/ nx, ny, dx, dy, lx, ly, epsg, z0, rn0, mag_z, min_gv, min_bb, depth_rw, rn0_rw, &
                          sd0, sy0, &
                          f_user_routine, &
                          f_ztype, f_rntype, f_masktype, f_sdtype, &
                          fn_z, fn_mask, fn_sw, fn_rw, fn_depth_rw, &
                          fn_seaside, fn_seawall, seawall0, f_seawall_datum, f_seawall_mode, &
                          fn_rn, fn_gv, fn_bb, fn_rscap, fn_sd, &
                          fn_vegdrag1, fn_vegdrag2, fn_vegdrag3, fn_vegtop1, fn_vegtop2, fn_vegtop3, &
                          f_vegsub
  ! ネームリストにありながらファイルに記述のなかった変数は、
  ! 事前に保存されていた値がそのまま保持される
  nx = list%nx
  ny = list%ny
  dx = list%dx
  dy = list%dy
  lx = list%lx
  ly = list%ly
  epsg = list%epsg
  z0 = list%z0
  rn0 = list%rn0
  mag_z = list%mag_z
  min_gv = list%min_gv
  min_bb = list%min_bb
  depth_rw = list%depth_rw
  rn0_rw = list%rn0_rw
  f_sdtype = list%f_sdtype
  sd0 = list%sd0
  sy0 = list%sy0
  f_user_routine = list%f_user_routine
  f_ztype = list%f_ztype
  f_rntype = list%f_rntype
  f_masktype = list%f_masktype
  fn_z = list%fn_z
  fn_mask = list%fn_mask
  fn_sw = list%fn_sw
  fn_rw = list%fn_rw
  fn_seaside = list%fn_seaside
  fn_seawall = list%fn_seawall
  seawall0 = list%seawall0
  f_seawall_datum = list%f_seawall_datum
  f_seawall_mode = list%f_seawall_mode
  fn_depth_rw = list%fn_depth_rw
  fn_rn = list%fn_rn
  fn_gv = list%fn_gv
  fn_bb = list%fn_bb
  fn_rscap = list%fn_rscap
  fn_sd = list%fn_sd
  fn_vegdrag1 = list%fn_vegdrag1
  fn_vegdrag2 = list%fn_vegdrag2
  fn_vegdrag3 = list%fn_vegdrag3
  fn_vegtop1 = list%fn_vegtop1
  fn_vegtop2 = list%fn_vegtop2
  fn_vegtop3 = list%fn_vegtop3
  f_vegsub = list%f_vegsub

  call par_info("reading list_geoinfo in "//trim(p%fn_geoinfo))
  call nmlfile_open(un, p%fn_geoinfo, "list_geoinfo")
  read(un, nml=list_geoinfo, iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_geoinfo: failed to read namelist: "//trim(iom))
  close(un)

  ! 領域指定の判別・補完・検証は m_geoinfo(resolve_geometry)が行う。
  ! この層は生の値(未指定 = 0 の番兵)を運ぶだけ(list_* 層の共通契約)

  list%nx = nx
  list%ny = ny
  list%dx = dx
  list%dy = dy
  list%lx = lx
  list%ly = ly
  list%epsg = epsg
  list%z0 = z0
  list%rn0 = rn0
  list%mag_z = mag_z
  list%min_gv = min_gv
  list%min_bb = min_bb
  list%depth_rw = depth_rw
  list%rn0_rw = rn0_rw
  list%f_sdtype = f_sdtype
  list%sd0 = sd0
  list%sy0 = sy0
  list%f_user_routine = f_user_routine
  list%f_ztype = f_ztype
  list%f_rntype = f_rntype
  list%f_masktype = f_masktype
  list%fn_z = fn_z
  list%fn_mask = fn_mask
  list%fn_sw = fn_sw
  list%fn_seaside = fn_seaside
  list%fn_seawall = fn_seawall
  list%seawall0 = seawall0
  list%f_seawall_datum = f_seawall_datum
  list%f_seawall_mode = f_seawall_mode
  list%fn_rw = fn_rw
  list%fn_depth_rw = fn_depth_rw
  list%fn_rn = fn_rn
  list%fn_gv = fn_gv
  list%fn_bb = fn_bb
  list%fn_rscap = fn_rscap
  list%fn_sd = fn_sd
  list%fn_vegdrag1 = fn_vegdrag1
  list%fn_vegdrag2 = fn_vegdrag2
  list%fn_vegdrag3 = fn_vegdrag3
  list%fn_vegtop1 = fn_vegtop1
  list%fn_vegtop2 = fn_vegtop2
  list%fn_vegtop3 = fn_vegtop3
  list%f_vegsub = f_vegsub

end subroutine

!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

end module
