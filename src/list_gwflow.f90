module list_gwflow
  ! 地下水条件設定ファイル(namelist)の読み込み。
  ! この層は生の値を運ぶだけで、解釈・検証・モデル束縛は m_gwflow が行う。
  ! 各モデル固有の設定グループ(&list_gwflow_bucket 等)は、選択された
  ! モデルの init が同じファイルから自分で読む(このモジュールは関知しない)
  use m_sysparam, only : t_sysparam
  use m_parallel, only : par_info, par_stop
  implicit none
  private
  public :: t_list_gwflow
  public :: list_gwflow_read

  type t_list_gwflow
    integer :: f_gwvertical = 0      ! 鉛直モデル(0:なし, 1:バケツ, 2:Green-Ampt)
                                     ! fn_gwflow を書いたまま 0 で一時無効化できる
    integer :: f_gwlateral = 0       ! 側方モデル(0:なし=鉛直のみ, 1:非線形Boussinesq)
                                     ! 未指定(=0)なら側方流動の資源は一切確保されない
    integer :: f_gwlayer2 = 0        ! 風化基岩層(0:なし, 1:有効。&list_gwflow_layer2)
                                     ! 未指定(=0)なら層2の資源は一切確保されない
    integer :: f_gwconduit = 0       ! 管路連続体層(0:なし, 1:有効。&list_gwflow_conduit)
                                     ! 未指定(=0)なら管路層の資源は一切確保されない
    integer :: f_gwpump = 0          ! 井戸揚水・地下水取水(0:なし, 1:有効。
                                     ! &list_gwflow_pump)。無効時は資源を確保しない
    integer :: f_gwfrost = 0         ! 凍土による浸透抑制(0:なし, 1:有効。
                                     ! &list_gwflow_frost。要 fn_meteo)。無効時は資源を確保しない
    integer :: f_gwbed = 0           ! 河床交換能(0:なし, 1:上限形, 2:漏水係数形(§157)。
                                     ! &list_gwflow_bed。要 fn_rw)。無効時は資源を確保しない
    integer :: f_gwwall = 0          ! 薄い止水壁(0:なし, 1:有効。&list_gwflow_wall。
                                     ! 要 f_gwlateral=1)。無効時は資源を確保しない(§235)
    real :: dt_gwflow = 0.0          ! 地下水計算の更新時間間隔 (s)。0なら毎ステップ
    real :: gw_sat0 = 0.0            ! 層1(土層)の初期飽和度(0〜1。既定 0 = 空)。初期の地下貯留を
                                     ! hg = gw_sat0・sy0・sd(排水可能な間隙のうち水で満ちた割合)に
                                     ! する。保存状態から始めるとき(f_state_restore > 0)は使わない。
                                     ! 容量が sd・sy0 の構成(f_gwvertical=2 か f_gwlateral=1)で使う
                                     ! (developer.md §28.17)
  end type

contains


!----------------------------------------------------------------------
! 地下水条件設定ファイルを読み込む
!----------------------------------------------------------------------
subroutine list_gwflow_read(p, list)
  type(t_sysparam), intent(in) :: p
  type(t_list_gwflow), intent(out) :: list
  integer :: un, ios

  integer :: f_gwvertical
  integer :: f_gwlateral
  integer :: f_gwlayer2
  integer :: f_gwconduit
  integer :: f_gwpump
  integer :: f_gwfrost
  integer :: f_gwbed
  integer :: f_gwwall
  real :: dt_gwflow
  real :: gw_sat0

  namelist /list_gwflow/ f_gwvertical, f_gwlateral, f_gwlayer2, f_gwconduit, &
                         f_gwpump, f_gwfrost, f_gwbed, f_gwwall, dt_gwflow, gw_sat0

  f_gwvertical = list%f_gwvertical
  f_gwlateral = list%f_gwlateral
  f_gwlayer2 = list%f_gwlayer2
  f_gwconduit = list%f_gwconduit
  f_gwpump = list%f_gwpump
  f_gwfrost = list%f_gwfrost
  f_gwbed = list%f_gwbed
  f_gwwall = list%f_gwwall
  dt_gwflow = list%dt_gwflow
  gw_sat0 = list%gw_sat0

  call par_info("reading list_gwflow in " // trim(p%fn_gwflow))
  open(newunit=un, file=trim(p%fn_gwflow), status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("list_gwflow: cannot open " // trim(p%fn_gwflow))
  read(un, nml=list_gwflow, iostat=ios)
  if (ios /= 0) call par_stop("list_gwflow: cannot read namelist")
  close(un)

  list%f_gwvertical = f_gwvertical
  list%f_gwlateral = f_gwlateral
  list%f_gwlayer2 = f_gwlayer2
  list%f_gwconduit = f_gwconduit
  list%f_gwpump = f_gwpump
  list%f_gwfrost = f_gwfrost
  list%f_gwbed = f_gwbed
  list%f_gwwall = f_gwwall
  list%dt_gwflow = dt_gwflow
  list%gw_sat0 = gw_sat0

end subroutine

end module
