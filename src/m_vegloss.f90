module m_vegloss
  ! ============ 木の流出と倒伏(fn_vegloss。§207) ============
  ! 樹木・樹林の抵抗(fn_vegdrag1〜3。§188)を与えたセルの木が、地盤の侵食と流れの力で失われる過程を、
  ! セルごとの「立っている木の割合」f_s(1: すべて立っている、0: 失われた)で概算する加算的プロセス。
  ! 木 1 本ずつの位置と大きさのばらつき・倒れる途中の姿勢・幹のまわりの局所洗掘・流木の衝突は対象外
  ! (§0 方針2・4)。
  !   判定(毎ステップ。セルの木は一度にすべて失われる):
  !     侵食: Δz = max(0, z_ref − z) が根の深さ D_root に達した
  !     倒伏: 木 1 本の根元に働くモーメント M が、残っている根の強さを超えた
  !             M > M_c·max(0, 1 − Δz/D_root)      (D_root を与えないときは M > M_c)
  !           M = ½ρU_v² Σ_k ((C_D a)_k/N)·(min(h, z_k)² − z_{k−1}²)/2(m_vegdrag の vegdrag_moment)
  !           M_c は木 1 本が倒れる(根返り・幹折れの小さい方の)モーメント (N m)、N は本数密度 (1/m2)
  !     根の強さが掘れた深さに比例して減る形と、セルの木が一度に失われる扱いは【独自】。流れの力だけで
  !     抜ける場合(Type I)と、掘れて根の支えが減ってから抜ける場合(Type II)の区別は Edmaier ら(2011。
  !     doi:10.5194/hess-15-1615-2011)、根の深さまで掘れたら植生の抵抗を消す扱いは Caponi と Siviglia
  !     (2018。doi:10.1029/2018GL078696)にならう
  !   流れへの作用: 樹木の抵抗の (C_D a)_k に F = r_b + (1 − r_b)·f_s を掛ける(swflow_enc が s%vgf を読む)。
  !     r_b は失われた木がその場に残す抵抗の割合。既定の 0.2 は、折れた木の抗力係数を 1.0 から 0.2 に
  !     落とすと浸水の痕跡に合うとした Tanaka(2012。doi:10.2208/jscejhe.68.II_7)の値
  !   砂への作用: 幹の後流の乱れ(fn_vegturb)の係数に F^(2/3) を掛ける(m_geomorph の vegturb_follow_loss)
  !   流木: fn_driftwood があれば、失われた木の材積の (1 − r_b) の分を流動流木へ渡す(s%vgl に、この
  !     ステップに流れ出す割合を書き、m_driftwood が直後に読む。木を管理しないセルは −1)
  !   基準の高さ z_ref: 計算の始めの地盤高 s%vgz。規定底面運動(fn_bedmotion)の変位は木と地盤が一緒に
  !     動くので侵食に数えない(m_bedmotion が s%vgz も動かす)。海セル(sw > 0)は z が潮位に追随するので対象外
  !   有効化: fn_vegloss の指定(&list_vegloss。f_vegloss=0 で一時無効化)。fn_vegdrag1 が要る。ENC 格子のみ。
  !     無効時はメモリ・CPU ゼロ追加
  !   順序: geomorph の後(同一ステップの z を見る)・driftwood の前。セル局所の判定で、末尾に s%vgf の
  !     ハロを交換する(辺の抵抗が隣のセルの値を読む。判定は全ランク同一 = collective 安全)
  !   save: s%vgs・s%vgz の 2 成分を私有ファイル vegloss.dat で保存(§7 の契約C。state.dat の形式は不変)
  !   診断: result/vegloss.csv(立っている面積と、侵食・倒伏で失われた面積。rank0、dt_recrd 間隔。
  !     par_sum_rows = 決定的。失われた面積の累積はラン先頭からの積算 = restore でリセット)
  !   出力: f_out_vgs(立っている割合 Vs0001…。木を管理しないセルは −1。M_c を与えたときは、残っている根の
  !     強さに対するモーメントの比の期間最大 Vm9999 も。統計は save 対象外)
  ! ================================================================
  use iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state
  use m_vegdrag, only : vegdrag_moment
  use list_vegloss, only : t_list_vegloss, list_vegloss_read
  use m_fileio, only : fileio_read_matrix
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  use m_parallel, only : dcp, is_root, par_info, par_stop, par_abort, par_sum_rows, &
                         par_scatter_cell, par_halo_cell, par_allreduce_sumi
  use m_util, only : itoa, rtoa, param_default, es_out
  implicit none
  private
  public :: t_vegloss
  public :: m_vegloss_init
  public :: m_vegloss_calc
  public :: m_vegloss_record
  public :: m_vegloss_dispose

  real, parameter :: rhow = 1000.0       ! 水の密度 (kg/m3)

  type t_vegloss
    ! init に早期 return 経路があるため全成分デフォルト初期化必須(§13)
    logical :: enabled = .false.
    logical :: initialized = .false.
    logical :: have_mc = .false.         ! 倒伏を判定する(根の強さ M_c を与えた)
    logical :: have_dr = .false.         ! 侵食を判定する(根の深さ D_root を与えた)
    real :: resid = 0.0                  ! 失われた木がその場に残す抵抗の割合 r_b
    real, allocatable :: rmc(:,:)        ! 根の強さ N·M_c/ρ (m3/s2。0 = 倒伏を判定しない。have_mc のとき)
    real, allocatable :: dr(:,:)         ! 根の深さ D_root (m。0 = 侵食を判定しない。have_dr のとき)
    real(real64), allocatable :: vrow(:,:)  ! 失われた面積 (m2。js:je, 1:2) 1 = 侵食、2 = 倒伏
    integer :: un = 0                    ! CSV 装置番号(rank0)
  end type

contains


!----------------------------------------------------------------------
! 木の流出と倒伏のモジュールを初期化する
!   fn_vegloss 未指定 or f_vegloss=0 なら何もしない(enabled = .false.)。
!   s%vgz に地盤高を写すので m_geomorph_init の後、s%vgl を m_driftwood が使うので
!   m_driftwood_init の前に呼ぶこと。セル検証はゾーン2(全域 x/sw が使える帯縮小前)で行う
!----------------------------------------------------------------------
subroutine m_vegloss_init(vl, p, g, s)
  type(t_vegloss), intent(out) :: vl
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s      ! vgs・vgf・vgz ほかの確保と vl_active
  type(t_list_vegloss) :: list
  real, allocatable :: tn(:,:)           ! 本数密度 N (1/m2)
  integer :: i, j, k
  integer :: nc(1:3)                     ! セル数: 木を管理する・倒伏を判定する・侵食を判定する
  logical :: have_nt, veg, bymc, bydr

  if (len_trim(p%fn_vegloss) == 0) then
    if (p%f_out_vgs > 0) call par_stop("list_sysparam: f_out_vgs requires the tree-loss module (fn_vegloss)")
    return
  end if
  call list_vegloss_read(p, list)
  if (list%f_vegloss == 0) then          ! fn を書いたまま一時無効化する経路
    if (p%f_out_vgs > 0) call par_stop("list_sysparam: f_out_vgs requires the tree-loss module " &
                                       //"(f_vegloss=0 disables it)")
    return
  end if
  if (list%f_vegloss /= 1) call par_stop("list_vegloss: f_vegloss must be 0 or 1")
  if (p%f_gridsystem /= 0) call par_stop("list_vegloss: the tree-loss module supports the ENC grid only")
  if (g%nveg == 0) then
    call par_stop("list_vegloss: the tree-loss module requires the drag of the trees " &
                  //"(fn_vegdrag1 in list_geoinfo)")
  end if

  ! --- 入力(一様か分布の排他。与えたものだけが働く)---
  vl%have_mc = is_given("vl_mcrit", list%vl_mcrit, list%fn_vl_mcrit)
  have_nt = is_given("vl_ntree", list%vl_ntree, list%fn_vl_ntree)
  vl%have_dr = is_given("vl_droot", list%vl_droot, list%fn_vl_droot)
  if (.not. vl%have_mc .and. .not. vl%have_dr) then
    call par_stop("list_vegloss: give the overturning moment of a tree (vl_mcrit or fn_vl_mcrit) " &
                  //"or the root depth (vl_droot or fn_vl_droot), or both")
  end if
  if (vl%have_mc .and. .not. have_nt) then
    call par_stop("list_vegloss: the overturning moment (vl_mcrit or fn_vl_mcrit) requires the number " &
                  //"of trees per m2 (vl_ntree or fn_vl_ntree)")
  end if
  if (have_nt .and. .not. vl%have_mc) then
    call par_stop("list_vegloss: the number of trees (vl_ntree or fn_vl_ntree) is used only with the " &
                  //"overturning moment (vl_mcrit or fn_vl_mcrit)")
  end if
  vl%resid = param_default("vegloss", "vl_resid", list%vl_resid, 0.2, "", unset=-9999.0)
  if (vl%resid < 0.0 .or. vl%resid > 1.0) call par_stop("list_vegloss: vl_resid must be in [0,1]")

  if (vl%have_mc) then
    allocate(vl%rmc(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(tn(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    call set_map(p, g, "vl_mcrit", list%vl_mcrit, list%fn_vl_mcrit, " N m per tree", vl%rmc)
    call set_map(p, g, "vl_ntree", list%vl_ntree, list%fn_vl_ntree, " trees/m2", tn)
    vl%rmc(:,:) = vl%rmc(:,:) * tn(:,:) / rhow
    deallocate(tn)
  end if
  if (vl%have_dr) then
    allocate(vl%dr(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    call set_map(p, g, "vl_droot", list%vl_droot, list%fn_vl_droot, " m", vl%dr)
  end if

  ! --- 状態の確保と、木を管理するセルの決定(ハロを含む。海セルは対象外)---
  allocate(s%vgs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = -1.0)
  allocate(s%vgf(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  allocate(s%vgz(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (p%f_out_vgs > 0 .and. vl%have_mc) then
    allocate(s%vgm(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = -1.0)
  end if
  nc(:) = 0
  do j = dcp%jsh, dcp%jeh
    s%vgz(:,j) = s%z(dcp%ish:dcp%ieh,j)
    do i = max(dcp%ish, 1), min(dcp%ieh, g%nx)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      veg = .false.
      do k = 1, g%nveg
        if (g%veg(k)%cda(i,j) > 0.0) veg = .true.
      end do
      if (.not. veg) cycle
      bymc = .false.
      if (vl%have_mc) bymc = vl%rmc(i,j) > 0.0
      bydr = .false.
      if (vl%have_dr) bydr = vl%dr(i,j) > 0.0
      if (.not. bymc .and. .not. bydr) cycle
      s%vgs(i,j) = 1.0
      if (bymc .and. allocated(s%vgm)) s%vgm(i,j) = 0.0
      if (j < dcp%js .or. j > dcp%je) cycle
      nc(1) = nc(1) + 1
      if (bymc) nc(2) = nc(2) + 1
      if (bydr) nc(3) = nc(3) + 1
    end do
  end do
  call par_allreduce_sumi(nc)
  if (nc(1) == 0) then
    call par_stop("list_vegloss: no land cell has both the drag of trees (fn_vegdrag1) and a root " &
                  //"strength or a root depth above 0")
  end if
  call par_info("vegloss: trees in "//itoa(nc(1))//" cells; overturning is judged in "//itoa(nc(2)) &
                //" and scour in "//itoa(nc(3))//" of them")

  ! --- リスタート ---
  if (p%f_state_restore > 0) call restore_state(p, s)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (s%vgs(i,j) >= 0.0) s%vgf(i,j) = drag_share(vl%resid, s%vgs(i,j))
    end do
  end do

  ! 流木への引き渡し(流木のモジュールがあるときだけ。木を管理しないセルは −1)
  if (len_trim(p%fn_driftwood) > 0) then
    allocate(s%vgl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = -1.0)
    where (s%vgs >= 0.0) s%vgl = 0.0
  end if

  allocate(vl%vrow(dcp%js:dcp%je, 1:2), source = 0.0_real64)
  if (is_root) then
    open(newunit=vl%un, file=trim(p%dir_result)//"/vegloss.csv", status='replace')
    write(vl%un, '(a)') "time_s,standing_m2,lost_scour_m2,lost_overturn_m2"
  end if

  s%vl_active = .true.
  vl%enabled = .true.
  vl%initialized = .true.
  call par_info("vegloss module enabled")
end subroutine


!----------------------------------------------------------------------
! 一様値 name か分布 fn_<name> のどちらかが与えられたか(両方は止める。一様値は正だけ)
!   判定材料は全ランク同一の namelist 値(par_stop は collective 安全)
!----------------------------------------------------------------------
function is_given(name, val, fn) result(ok)
  character(len=*), intent(in) :: name     ! 一様値の namelist 名(分布の名前は "fn_"//name)
  real, intent(in) :: val                  ! 一様値(番兵 -9999 = 未指定)
  character(len=*), intent(in) :: fn       ! 分布のファイル名(空 = 未指定)
  logical :: ok
  ok = len_trim(fn) > 0
  if (val <= -9998.0) return
  if (ok) call par_stop("list_vegloss: specify either "//name//" (uniform) or fn_"//name//" (map), not both")
  if (.not. (val > 0.0)) call par_stop("list_vegloss: "//name//" must be > 0")
  ok = .true.
end function


!----------------------------------------------------------------------
! 一様値か分布を帯+ハロの配列に入れる(分布は rank0 読み+帯 scatter。方式2。使用セルの負値と
! 非数はエラー)
!----------------------------------------------------------------------
subroutine set_map(p, g, name, val, fn, unit, a)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: name, fn, unit
  real, intent(in) :: val
  real, intent(inout) :: a(dcp%ish:, dcp%jsh:)
  real, allocatable :: wk(:,:)
  real :: dum(1,1)
  character(:), allocatable :: fname
  character(len=256) :: msg
  logical :: found
  integer :: i, j

  if (len_trim(fn) == 0) then
    a(:,:) = param_default("vegloss", name, val, 0.0, unit, unset=-9999.0)   ! 採用値を 1 行表示する
    return
  end if
  fname = trim(p%dir_data)//"/"//trim(fn)
  inquire(file=fname, exist=found)
  if (.not. found) call par_stop("list_vegloss: fn_"//name//" not found: "//fname)
  if (is_root) then
    allocate(wk(1:g%nx, 1:g%ny))
    call par_info(" reading "//fname)
    call fileio_read_matrix(fname, g%nx, g%ny, wk, p%f_input_mode)
    do j = 1, g%ny
      do i = 1, g%nx
        if (g%x(i,j) <= 0) cycle
        if (.not. (wk(i,j) >= 0.0)) then     ! 負値と非数
          write(msg, '(a,2i7,es12.4)') "list_vegloss: fn_"//name//" must be >= 0; cell", i, j, wk(i,j)
          call par_abort(trim(msg))
        end if
      end do
    end do
    call par_scatter_cell(wk, a)
  else
    call par_scatter_cell(dum, a)
  end if
end subroutine


!----------------------------------------------------------------------
! 抵抗に掛ける割合 F = r_b + (1 − r_b)·f_s
!   すべて立っているセルは厳密に 1(抵抗の値を変えない)、すべて失われたセルは厳密に r_b
!----------------------------------------------------------------------
pure function drag_share(resid, fs) result(f)
  real, intent(in) :: resid, fs
  real :: f
  f = 1.0
  if (fs < 1.0) f = resid + (1.0 - resid) * fs
end function


!----------------------------------------------------------------------
! 木の流出と倒伏を判定する(毎ステップ。run_main が geomorph の後・driftwood の前に呼ぶ)
!   更新は自帯 js..je のセル内だけ(近傍を読まない)。末尾で s%vgf のハロを交換する。
!   無効時は no-op。冒頭の return 判定は全ランクで同一 = collective 安全
!----------------------------------------------------------------------
subroutine m_vegloss_calc(vl, p, g, s)
  type(t_vegloss), intent(inout) :: vl
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  integer :: cause                       ! 失われた原因 0: なし、1: 侵食、2: 倒伏
  real :: root                           ! 残っている根の強さの割合 max(0, 1 − Δz/D_root)
  real :: hh                             ! 流動深 (m)
  real :: rn                             ! Manning の n
  real :: am                             ! 単位面積の木に働くモーメント / ρ (m3/s2)

  if (.not. vl%enabled) return

  !$omp parallel do schedule(dynamic) private(i, j, cause, root, hh, rn, am) &
  !$omp   default(none) shared(dcp, g, s, vl, p)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (s%vgs(i,j) < 0.0) cycle                        ! 木を管理しないセル
      if (allocated(s%vgl)) s%vgl(i,j) = 0.0             ! 前のステップの引き渡しを消す
      if (s%vgs(i,j) <= 0.0) cycle                       ! すでに失われた
      cause = 0

      ! 侵食: 初めの地盤からの低下が根の深さに達した
      root = 1.0
      if (vl%have_dr) then
        if (vl%dr(i,j) > 0.0) then
          root = max(0.0, 1.0 - max(0.0, s%vgz(i,j) - s%z(i,j)) / vl%dr(i,j))
          if (root <= 0.0) cause = 1
        end if
      end if

      ! 倒伏: モーメントが、残っている根の強さを超えた(濡れたセルだけ)
      if (cause == 0 .and. vl%have_mc) then
        if (vl%rmc(i,j) > 0.0 .and. s%h(i,j) > p%dd) then
          hh = s%h(i,j)
          if (s%debris_active) hh = hh + max(s%hs(i,j), 0.0)   ! 混合流動深(抵抗の辺の水深と同じ)
          rn = g%rn(i,j)
          if (allocated(s%rnv)) rn = s%rnv(i,j)                ! 動的粗度(§84.8)
          am = vegdrag_moment(g, i, j, hh, s%vv(i,j), rn, p%gg)
          if (allocated(s%vgm)) s%vgm(i,j) = max(s%vgm(i,j), am / (vl%rmc(i,j) * root))
          if (am > vl%rmc(i,j) * root) cause = 2
        end if
      end if

      if (cause == 0) cycle
      vl%vrow(j,cause) = vl%vrow(j,cause) + real(s%vgs(i,j), real64) * real(g%dx, real64) * real(g%dy, real64)
      if (allocated(s%vgl)) s%vgl(i,j) = (1.0 - vl%resid) * s%vgs(i,j)
      s%vgs(i,j) = 0.0
      s%vgf(i,j) = vl%resid
    end do
  end do
  !$omp end parallel do

  call par_halo_cell(s%vgf)
end subroutine


!----------------------------------------------------------------------
! 診断 CSV の出力(record 間隔。collective: 全ランクで呼ぶ)
!----------------------------------------------------------------------
subroutine m_vegloss_record(vl, g, s)
  type(t_vegloss), intent(in) :: vl
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64) :: v(1:3)
  if (.not. vl%enabled) return
  call sum_area(vl, g, s, v)
  if (is_root .and. vl%un /= 0) then
    write(vl%un, '(f0.2,3(",",es15.7))') s%t, es_out(v)
    flush(vl%un)
  end if
end subroutine


!----------------------------------------------------------------------
! 面積の集計 (m2): 立っている木、侵食・倒伏で失われた木(collective)
!----------------------------------------------------------------------
subroutine sum_area(vl, g, s, v)
  type(t_vegloss), intent(in) :: vl
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64), intent(out) :: v(1:3)
  real(real64) :: rows(dcp%js:dcp%je)
  integer :: i, j
  rows(:) = 0.0_real64
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (s%vgs(i,j) > 0.0) rows(j) = rows(j) + real(s%vgs(i,j), real64)
    end do
    rows(j) = rows(j) * real(g%dx, real64) * real(g%dy, real64)
  end do
  call par_sum_rows(rows, v(1))
  call par_sum_rows(vl%vrow(:,1), v(2))
  call par_sum_rows(vl%vrow(:,2), v(3))
end subroutine


!----------------------------------------------------------------------
! 内部状態の保存・復元(モジュール私有ファイル vegloss.dat。契約C。§7)
!   保存対象: s%vgs(木を管理しないセルは −1)、s%vgz の 2 成分固定。
!   復元では、いまの入力で木を管理するセルだけに保存した割合を入れる(保存した側で管理していなかった
!   セルは、すべて立っている = 1 のまま)
!----------------------------------------------------------------------
subroutine save_state(p, s)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer :: un
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/vegloss.dat', form='unformatted', status='replace')
  end if
  call restart_write_cell(un, s%vgs, fill = -1.0)
  call restart_write_cell(un, s%vgz)
  if (is_root) close(un)
end subroutine


subroutine restore_state(p, s)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(inout) :: s
  real, allocatable :: wk(:,:)
  character(:), allocatable :: fname
  logical :: found
  integer :: un

  ! 版・格子・精度の検証は m_state(check_save_info)が済ませている。
  ! 自ファイルの有無のみ確認(無ければ停止 — 失われた木が黙って立ち直るのを防ぐ)
  fname = trim(p%dir_save)//'/vegloss.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("vegloss: state file not found (was fn_vegloss enabled when saving): "//fname)
  end if
  allocate(wk(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = -1.0)
  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_cell(un, wk)
  call restart_read_cell(un, s%vgz)
  if (is_root) close(un)
  where (s%vgs >= 0.0 .and. wk >= 0.0) s%vgs = wk
end subroutine


!----------------------------------------------------------------------
! 木の流出と倒伏のモジュールを破棄する(save は dispose で行う。契約C)
!----------------------------------------------------------------------
subroutine m_vegloss_dispose(vl, p, g, s)
  type(t_vegloss), intent(inout) :: vl
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64) :: v(1:3)
  if (.not. vl%enabled) return
  call sum_area(vl, g, s, v)
  call par_info("vegloss: trees stand on "//rtoa(real(v(1)))//" m2; lost by scour on "//rtoa(real(v(2))) &
                //" m2 and by overturning on "//rtoa(real(v(3)))//" m2 in this run")
  if (p%f_state_save > 0) call save_state(p, s)
  if (is_root .and. vl%un /= 0) close(vl%un)
  vl%un = 0
  if (allocated(vl%rmc)) deallocate(vl%rmc)
  if (allocated(vl%dr)) deallocate(vl%dr)
  if (allocated(vl%vrow)) deallocate(vl%vrow)
  vl%enabled = .false.
  vl%initialized = .false.
end subroutine

end module
