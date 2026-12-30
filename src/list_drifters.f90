module list_drifters
  ! ======== 漂流物の設定ファイルの読み込み(&list_drifters) ========
  ! list_* は namelist を読むだけ。解釈・検証・導出(出発点の分布・区域・既定値)は
  ! m_drifters の init が行う(developer.md §12, §267)
  ! 未指定の番兵は、座標と時刻が −9.999e33、ほかの実数と整数が −9999
  ! ======================================================================
  use iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_parallel, only : par_info, par_stop
  implicit none
  private
  public :: t_list_drifters
  public :: list_drifters_read
  public :: df_ngmax, df_farunset

  integer, parameter :: maxpathlen = 256
  integer, parameter :: df_ngmax = 1000                 ! 群の番号の上限(入力の配列の大きさ)
  real, parameter :: df_farunset = -9.999e33            ! 座標と時刻の番兵

  type t_list_drifters
    integer :: f_drifters = 1                           ! 0 でファイルを残したまま一時無効化
    ! ---- 群ごと(添字 = 群の番号。1 隻なら 1 番だけ)----
    real(real64) :: df_x(1:df_ngmax) = -9.999e33_real64 ! 出発点の円の中心の x・y 座標(x 東・y 北が正。地理参照があれば
    real(real64) :: df_y(1:df_ngmax) = -9.999e33_real64 !   絶対座標、なければ領域南西端原点のローカル座標 (m)。§36)
    real :: df_radius(1:df_ngmax) = -9999.0             ! 出発点の円の半径 (m。円の中に一様に置く。既定 0 = 中心のセルに全部)
    character(len=maxpathlen) :: fn_dfn(1:df_ngmax) = ""   ! 出発点の分布(1 セルあたりの数)のラスタ(円の代わり)
    real :: df_count(1:df_ngmax) = -9999.0              ! 円に置く数(既定 1。ラスタではラスタの合計が数になる)
    real :: df_draft(1:df_ngmax) = -9999.0              ! 喫水・浮き始める水深 (m。必須)
    real :: df_tstart(1:df_ngmax) = df_farunset         ! 動き出す時刻 (s。計算の時刻 t0 からの軸。省略 = 初めから)
    real :: df_vstart(1:df_ngmax) = -9999.0             ! 動き出す流速 (m/s。係留が切れる目安。省略 = 条件なし)
    real :: df_disp(1:df_ngmax) = -9999.0               ! 広がりの係数 K の、摩擦速度 × 水深の倍数(既定 20)
    real :: df_diff(1:df_ngmax) = -9999.0               ! 広がりの係数 K の、一定の分 (m2/s。既定 0)
    integer :: df_absorb(1:df_ngmax) = -9999            ! 着いたら終わりの区域の番号(省略 = なし)
    ! ---- 共通 ----
    character(len=maxpathlen) :: fn_dfzone = ""         ! 区域の番号のラスタ(整数。0 = 区域の外)
    integer :: f_df_out = 1                             ! 1: 確率の地図(Pf・Ps・Pt)を書く、0: drifters.csv だけ
  end type

contains

!----------------------------------------------------------------------
! 漂流物の設定ファイルを読み込む
!----------------------------------------------------------------------
subroutine list_drifters_read(p, list)
  type(t_sysparam), intent(in) :: p
  type(t_list_drifters), intent(inout) :: list

  integer :: f_drifters, f_df_out
  real(real64) :: df_x(1:df_ngmax), df_y(1:df_ngmax)
  real :: df_radius(1:df_ngmax), df_count(1:df_ngmax), df_draft(1:df_ngmax)
  real :: df_tstart(1:df_ngmax), df_vstart(1:df_ngmax)
  real :: df_disp(1:df_ngmax), df_diff(1:df_ngmax)
  integer :: df_absorb(1:df_ngmax)
  character(len=maxpathlen) :: fn_dfn(1:df_ngmax), fn_dfzone
  integer :: un
  integer :: ios
  character(len=1024) :: iom

  namelist /list_drifters/ f_drifters, df_x, df_y, df_radius, fn_dfn, df_count, df_draft, &
                           df_tstart, df_vstart, df_disp, df_diff, df_absorb, fn_dfzone, f_df_out

  ! ネームリストにありながらファイルに記述のなかった変数は、
  ! 事前に保存されていた値がそのまま保持される
  f_drifters = list%f_drifters
  df_x = list%df_x
  df_y = list%df_y
  df_radius = list%df_radius
  fn_dfn = list%fn_dfn
  df_count = list%df_count
  df_draft = list%df_draft
  df_tstart = list%df_tstart
  df_vstart = list%df_vstart
  df_disp = list%df_disp
  df_diff = list%df_diff
  df_absorb = list%df_absorb
  fn_dfzone = list%fn_dfzone
  f_df_out = list%f_df_out

  call par_info("reading list_drifters in "//trim(p%fn_drifters))
  open(newunit=un, file=trim(p%fn_drifters), status='old', action='read', iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_drifters: cannot open "//trim(p%fn_drifters) &
                              //": "//trim(iom))
  read(un, nml=list_drifters, iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_drifters: cannot read namelist: "//trim(iom))
  close(un)

  list%f_drifters = f_drifters
  list%df_x = df_x
  list%df_y = df_y
  list%df_radius = df_radius
  list%fn_dfn = fn_dfn
  list%df_count = df_count
  list%df_draft = df_draft
  list%df_tstart = df_tstart
  list%df_vstart = df_vstart
  list%df_disp = df_disp
  list%df_diff = df_diff
  list%df_absorb = df_absorb
  list%fn_dfzone = fn_dfzone
  list%f_df_out = f_df_out

end subroutine

end module
