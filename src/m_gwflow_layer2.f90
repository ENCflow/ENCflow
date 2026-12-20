module m_gwflow_layer2
  ! ============== 風化基岩層(第2地下水層)モジュール(§16) ==============
  ! 土層(sd, sy0, s%hg)の直下に厚さ d2・比湧水量 sy2 の層を挟む加算的
  ! プロセス。&list_gwflow の f_gwlayer2=1 で有効化(無効時は s%hg2 を
  ! 確保せず、呼び出しもハロ交換も行わない = メモリ・CPU ゼロ追加)。
  !
  ! 【毎 gwflow ステップの処理】
  !  (1) 鉛直浸透(層1→2): fx = min(kv2·dts, s%hg, cap2 − hg2) の
  !      定数浸透能・容量制限。反対称適用(s%hg から引き s%hg2 に足す)
  !  (2) 側方 Darcy 流(層2内。gw2_ksh_mmh > 0 のとき):
  !      m_gwflow_lateral の層非依存カーネル lateral_core を再利用。
  !      水頭 H2 = (z − sd − d2) + hg2/sy2(地表湛水結合なし)。
  !      飽和超過(hg2 > cap2)は層1へ戻し、層1の容量超過はカーネルが
  !      直列に地表へ渡す(湧出の連鎖が同一ステップで閉じる)
  !
  ! 【制約】
  !  - バケツ鉛直モデル(f_gwvertical=1)とは併用不可(底面標高
  !    z − sd − d2 に実土層 sd が要る。bucket×lateral と同じ排他。
  !    m_gwflow_init が停止する)
  !  - 蒸発散は hg2 に触れない(根群域より深い層という意味論)
  !  - 層1→2 の浸透に輸送物質(wq の cg)は同伴しない(cg2 は将来拡張。
  !    handoff 1l)
  !
  ! 【初期値】
  !  gw2_sat0(飽和度 0〜1。既定 0 = 空)の一様指定。hg2 = sat0·cap2。
  !  平衡初期分布が必要な長期計算はスピンアップ→save→restore を初期値と
  !  するワークフローを使う(分布初期値ファイルより正確。§16)
  !
  ! 【リスタート】
  !  s%hg2 はモデル私有ファイル gwflow_layer2.dat(RLE)で保存
  !  (m_gwflow_bucket ヘッダの契約5。state.dat の形式は不変)。
  !  restore 時に自ファイルが無ければ par_stop
  ! ======================================================================
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state
  use m_gwflow_lateral, only : t_latlayer, t_gwlat, gwflow_lateral_geom_init_layer2, &
                               gwflow_lateral_dtcheck, gwflow_lateral_slopecheck, lateral_core
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  use m_parallel, only : par_info, par_stop, dcp, is_root, par_halo_cell, &
                         par_gather_to, par_scatter_cell
  use m_util, only : param_default
  implicit none
  private
  public :: gwflow_layer2_init
  public :: gwflow_layer2_calc
  public :: gwflow_layer2_dispose
  public :: gwflow_layer2_active
  public :: gwflow_layer2_leakinfo
  public :: t_gwl2

  ! モデル私有の設定(実体は切替器 m_gwflow の t_gwflow が持ち、各手続きが引数で受ける(nesting_plan.md §3.2 A 群))
  type t_gwl2
    real :: kv = 0.0                 ! 層1→2 浸透能 (m/s)
    real :: d2 = 0.0                 ! 層厚 (m)
    real :: sy2 = 0.0                ! 比湧水量
    real :: cap = 0.0                ! 容量 d2·sy2 (m)
    logical :: lat = .false.         ! 側方流動の有効(gw2_ksh_mmh > 0)
    type(t_latlayer) :: lay          ! 側方カーネルの層係数
    logical :: initialized = .false.
  end type

contains


!----------------------------------------------------------------------
! 風化基岩層の初期化(固有グループ &list_gwflow_layer2 を自分で読む)。
! g%sd は m_gwflow_init が m_geoinfo_require_sd で確保済み
!----------------------------------------------------------------------
subroutine gwflow_layer2_init(gl2, lat, p, g, s, dts)
  type(t_gwl2), intent(inout) :: gl2
  type(t_gwlat), intent(inout) :: lat    ! 層間共有の幾何・作業領域
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: un, ios, i, j
  real :: gw2_depth, gw2_sy, gw2_infil_mmh, gw2_ksh_mmh, gw2_sat0
  namelist /list_gwflow_layer2/ gw2_depth, gw2_sy, gw2_infil_mmh, gw2_ksh_mmh, gw2_sat0

  gw2_depth = 0.0
  gw2_sy = 0.0
  gw2_infil_mmh = 0.0
  gw2_ksh_mmh = 0.0
  gw2_sat0 = 0.0

  call par_info("reading list_gwflow_layer2 in " // trim(p%fn_gwflow))
  open(newunit=un, file=trim(p%fn_gwflow), status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("list_gwflow_layer2: cannot open " // trim(p%fn_gwflow))
  read(un, nml=list_gwflow_layer2, iostat=ios)
  if (ios /= 0) call par_stop("list_gwflow_layer2: cannot read namelist")
  close(un)

  ! 既定値(未指定 = 0 なら採用し、採用値を表示。developer.md §64)。
  ! gw2_ksh_mmh の 0 は「側方なし」、gw2_sat0 の 0 は「空」の明示なので
  ! 既定を置かない
  gw2_depth = param_default("gwflow", "gw2_depth", gw2_depth, 3.0, " m")
  gw2_sy = param_default("gwflow", "gw2_sy", gw2_sy, 0.05, "")
  gw2_infil_mmh = param_default("gwflow", "gw2_infil_mmh", gw2_infil_mmh, 1.0, " mm/h")
  if (gw2_depth <= 0.0) call par_stop("list_gwflow_layer2: gw2_depth must be > 0")
  if (gw2_sy <= 0.0 .or. gw2_sy > 1.0) then
    call par_stop("list_gwflow_layer2: gw2_sy must be in (0,1]")
  end if
  if (gw2_infil_mmh <= 0.0) call par_stop("list_gwflow_layer2: gw2_infil_mmh must be > 0")
  if (gw2_ksh_mmh < 0.0) call par_stop("list_gwflow_layer2: gw2_ksh_mmh must be >= 0")
  if (gw2_sat0 < 0.0 .or. gw2_sat0 > 1.0) then
    call par_stop("list_gwflow_layer2: gw2_sat0 must be in [0,1]")
  end if
  if (.not. allocated(g%sd)) call par_stop("gwflow_layer2: g%sd (soil depth) is not allocated")

  gl2%kv = gw2_infil_mmh / 1000.0 / 3600.0    ! mm/h -> m/s
  gl2%d2 = gw2_depth
  gl2%sy2 = gw2_sy
  gl2%cap = gw2_depth * gw2_sy
  gl2%lat = (gw2_ksh_mmh > 0.0)

  ! --- 状態の確保と初期値(海セル・無効セルには置かない) ---
  allocate(s%hg2(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (gw2_sat0 > 0.0) then
    ! ゾーン2 = x/sw は全域が使える(帯行 jsh:jeh は全域の有効行)
    do j = dcp%jsh, dcp%jeh
      do i = dcp%ish, dcp%ieh
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        s%hg2(i,j) = gw2_sat0 * gl2%cap
      end do
    end do
  end if

  ! --- 側方カーネルの層係数と幾何(層1側方と共有・冪等) ---
  if (gl2%lat) then
    gl2%lay%ksh = gw2_ksh_mmh / 1000.0 / 3600.0
    gl2%lay%sy = gw2_sy
    gl2%lay%syinv = 1.0 / gw2_sy
    gl2%lay%dbot = gw2_depth
    gl2%lay%cap_const = gl2%cap
    gl2%lay%to_surface = .false.
    ! 土層の側方流が有効ならその幾何と振り替えの表が既にある(冪等口が勝つ)。
    ! 層2の側方流だけのときは &list_gwflow_lateral の幾何の項目(なければ既定値)で
    ! 作り、塞がれた斜めの配分の振り替え(f_gw_opening。既定 1)も効かせる(§16.6)
    call gwflow_lateral_geom_init_layer2(lat, p, g)
    call gwflow_lateral_dtcheck(lat, g, "gwflow_layer2", gl2%lay%ksh, gl2%lay%sy, &
                                gl2%d2, dts)
    ! 勾配(移流)の条件。層2の水頭の底 z − sd − d2 の勾配は層1と同じ。超えると警告(§188.5)
    call gwflow_lateral_slopecheck(lat, g, s, "gwflow_layer2", gl2%lay%ksh, gl2%lay%sy, dts)
  end if

  ! --- リスタート ---
  if (p%f_state_restore > 0) call restore_state(p, g, s)

  gl2%initialized = .true.
  call par_info("gwflow layer2 (weathered bedrock) enabled")
end subroutine


!----------------------------------------------------------------------
! 風化基岩層の計算(毎 gwflow ステップ。鉛直浸透→側方流動)
!----------------------------------------------------------------------
subroutine gwflow_layer2_calc(gl2, lat, p, g, s, it, dts)
  type(t_gwl2), intent(inout) :: gl2
  type(t_gwlat), intent(inout) :: lat
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: it
  real, intent(in) :: dts
  integer :: i, j
  real :: fx

  if (it < 0) continue  ! 引数未使用の警告を抑制
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  ! (1) 鉛直浸透(層1→2。反対称適用。s%h に触れないため s%e の回復は不要)
  !$omp parallel do schedule(static) private(i, j, fx) &
  !$omp   default(none) shared(dcp, g, gl2, dts, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      fx = min(gl2%kv * dts, s%hg(i,j), gl2%cap - s%hg2(i,j))
      if (fx <= 0.0) cycle
      s%hg(i,j) = s%hg(i,j) - fx
      s%hg2(i,j) = s%hg2(i,j) + fx
    end do
  end do
  !$omp end parallel do

  ! (2) 側方 Darcy 流(層2内。飽和超過はカーネルが層1→地表へ直列に渡す)
  if (gl2%lat) then
    call par_halo_cell(s%hg2)
    call lateral_core(lat, g, s, s%hg2, gl2%lay, dts)
  end if
end subroutine


!----------------------------------------------------------------------
! 層2の有効状態と層間交換に要する定数の公開口(管路連続体層の
! gwc_leak_layer=2 が水頭 H2 = (z − sd − d2) + hg2/sy2 と容量 cap2 を
! 計算するために使う。m_gwflow_conduit の init は layer2 init より後)
!----------------------------------------------------------------------
pure logical function gwflow_layer2_active(gl2)
  type(t_gwl2), intent(in) :: gl2
  gwflow_layer2_active = gl2%initialized
end function


pure subroutine gwflow_layer2_leakinfo(gl2, d2, sy2, cap)
  type(t_gwl2), intent(in) :: gl2
  real, intent(out) :: d2            ! 層厚 (m)
  real, intent(out) :: sy2           ! 比湧水量
  real, intent(out) :: cap           ! 容量 d2·sy2 (m)
  d2 = gl2%d2
  sy2 = gl2%sy2
  cap = gl2%cap
end subroutine


!----------------------------------------------------------------------
! 内部状態の保存・復元(モデル私有ファイル gwflow_layer2.dat。契約5。§7)
!----------------------------------------------------------------------
subroutine save_state(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/gwflow_layer2.dat', form='unformatted', &
         status='replace')
  end if
  call restart_write_cell(un, s%hg2)       ! 帯を窓形に集約しながら RLE で書く(§83)
  if (is_root) close(un)
end subroutine


subroutine restore_state(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  character(:), allocatable :: fname
  logical :: found
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制

  ! 版・格子・精度の検証は m_state(check_save_info)が済ませている。
  ! 自ファイルの有無のみ確認(無ければ「保存時は層2無効だった」として
  ! ゼロ継続を許さず停止 — 意図しない水収支の断絶を防ぐ)
  fname = trim(p%dir_save)//'/gwflow_layer2.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("gwflow_layer2: state file not found " &
                  // "(was f_gwlayer2 enabled when saving): "//fname)
  end if

  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_cell(un, s%hg2)
  if (is_root) close(un)
end subroutine


!----------------------------------------------------------------------
! 風化基岩層の破棄(save は dispose で行う。契約5)
!----------------------------------------------------------------------
subroutine gwflow_layer2_dispose(gl2, p, g, s)
  type(t_gwl2), intent(inout) :: gl2
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  if (.not. gl2%initialized) return
  if (p%f_state_save > 0) call save_state(p, g, s)
  gl2%initialized = .false.
end subroutine

end module
