module m_drifters
  ! ============ 漂流物の行き先の確率(§267) ============
  ! 船・車・コンテナなどの漂流物を、1 個ずつ追わずに、セルごとの見込みの数の場として運ぶ加算的プロセス。
  ! 1 隻なら、見込みの数は、そのセルにいる確率。行き先を「どの辺りに行きがちか」の地図で答える
  ! (docs/drifters_plan.md の第 1 段)。1 個ずつの力の釣り合い・向き・衝突・流れへの反作用は対象外
  !   場:     群ごとに、流れている分 s%dfn(柱状量。貯留の意味論は h と同一)、座礁した分 s%dfs、出発前の分 s%dfw
  !           (どちらも 1 セルあたりの数。動かない)。3 つと、系外へ出た数・「着いたら終わり」の区域に着いた数の和が、
  !           初めの数に等しい
  !   輸送:   水と同じ速さの移流と、広がり ∇·(K h ∇(N/h))、K = df_disp·u*·h + df_diff を、swflow_enc がステップ内で
  !           行う(drift_advect。ほかの物質と同じカーネル)。境を越える水深が喫水より浅い辺は通さない(drift_pass)
  !   出入り: 本モジュールがステップの終わりに判定する(セル局所のみ = ハロ交換なし)
  !             着いたら終わりの区域 → 着いた数へ(座礁の判定より先 = 浅いセルに着いた分も数える)
  !             ダムの捕捉帯 → 出た数へ
  !             水深 < 喫水 → 座礁、水深 >= 喫水 → 流れ出す(境は 1 つで、レートの係数は置かない)
  !             出発前の分は、動き出す時刻 df_tstart を過ぎ、水深 >= 喫水で、(与えたときは)流速 >= df_vstart のとき
  !           水深は、流木・瓦礫と同じく土砂の分を含む h + hs
  !   有効化: fn_drifters の指定(&list_drifters。f_drifters=0 で一時無効化)。ENC 格子のみ。無効時はメモリ・CPU ゼロ追加
  !   出典:   独自の簡略化。水と同じ速さは、流木・瓦礫と同じ単相の近似。広がりの倍数の既定 20 は、縮尺 1/100 の湾の
  !           模型の実験 1 つ(examples/drifting_ships)から決めた目安で、実物の大きさでは確かめていない
  !   範囲:   群が一度でも入ったセルを囲む長方形 d%box と、流れている分のあるセルを囲む長方形 s%df_box だけを計算する
  !           (帯ごとの値。外の値は 0 なので、結果は変わらない)
  !   save:   群の数・動き出したか・出た数・着いた数と、s%dfn・s%dfs・s%dfw を、私有ファイル drifters.dat で保存(§7 の
  !           契約C。state.dat の形式は不変)。セルにいた時間 s%dft は統計なので保存しない
  !   診断:   result/drifters.csv(時刻と群ごとに 1 行。rank0、dt_recrd 間隔。par_sum_rows = 決定的)と、終わりのまとめ
  !   出力:   Pf<群>_0001…(すべて)・Ps<群>_0001…(止まっている分)・Pt<群>_9999(いた時間)。f_df_out = 0 で書かない
  ! =====================================================
  use iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo, m_geoinfo_local_xy
  use m_state, only : t_state
  use m_boundary, only : t_boundary, e_struct_dam
  use list_drifters, only : t_list_drifters, list_drifters_read, df_ngmax, df_farunset
  use m_swflow_enc, only : chn
  use m_fileio, only : fileio_read_matrix
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  use m_parallel, only : dcp, is_root, par_info, par_warn, par_stop, par_abort, par_sum_rows, &
                         par_scatter_cell, par_scatter_cell_i, par_allreduce_sumi, par_allreduce_maxi, par_allreduce_max
  use m_util, only : itoa, es_out
  implicit none
  private
  public :: t_drifters
  public :: m_drifters_init
  public :: m_drifters_start
  public :: m_drifters_calc
  public :: m_drifters_record
  public :: m_drifters_dispose

  type t_drifters
    ! init に早期 return 経路があるため全成分デフォルト初期化必須(§13)
    logical :: enabled = .false.
    logical :: initialized = .false.
    logical :: fresh = .true.                ! 初めの分布から始めるか(偽 = 保存した場の続き)
    integer :: ng = 0                        ! 群の数
    integer :: nz = -1                       ! 区域の番号の最大(-1 = 区域なし。0 は区域の外)
    integer, allocatable :: zid(:,:)         ! 区域の番号(帯。0 = 区域の外。fn_dfzone のときだけ確保)
    integer, allocatable :: iab(:)           ! 群の、着いたら終わりの区域の番号(0 = なし)
    real, allocatable :: cnt(:)              ! 群の数(初めの合計)
    real, allocatable :: tst(:)              ! 動き出す時刻 (s)
    real, allocatable :: vst(:)              ! 動き出す流速 (m/s。負 = 条件なし)
    integer, allocatable :: box(:,:)         ! 群が一度でも入ったセルを囲む長方形 (i1, i2, j1, j2。自帯の行だけ)
    real(real64), allocatable :: rout(:,:)   ! 系外へ出た数の行ごとの累計 (js:je, 群。保存する)
    real(real64), allocatable :: rarr(:,:)   ! 着いたら終わりの区域に着いた数の行ごとの累計 (js:je, 群。同)
    integer :: ncap = 0                      ! 自帯の、ダムの捕捉帯のセルの数
    integer, allocatable :: cap(:,:)         ! そのセル (1:2, 1:ncap)
    integer :: un = 0                        ! CSV 装置番号(rank0)
  end type

  ! 流れている分がこれより小さいセル(群の数に対する比)は 0 にする。広がりが運ぶ範囲を際限なく広げないための
  ! 打ち切りで、台帳には数えない(丸めの誤差より何桁も小さい)
  real, parameter :: cut_ratio = 1.0e-20

contains


!----------------------------------------------------------------------
! 漂流物モジュールを初期化する
!   fn_drifters 未指定 or f_drifters=0 なら何もしない(enabled = .false.)。
!   s%df_active を立てるため swflow init より前、morfac の検査(s%geo_morfac)のため geomorph init より後に呼ぶこと。
!   出発点の検査はゾーン2(全域 x/sw が使える帯縮小前)で行う
!   multi: 複数インスタンス(ネスト等)で実行中か(初版は非対応)
!----------------------------------------------------------------------
subroutine m_drifters_init(d, p, g, b, s, multi)
  type(t_drifters), intent(out) :: d
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b      ! ダムの捕捉帯
  type(t_state), intent(inout) :: s      ! 場の確保と df_active
  logical, intent(in) :: multi
  type(t_list_drifters) :: list
  integer :: ig

  if (len_trim(p%fn_drifters) == 0) return
  call list_drifters_read(p, list)
  select case (list%f_drifters)
    case (0)      ! fn を書いたまま一時無効化する経路
      call par_info("list_drifters: f_drifters=0, the drifters are not computed")
      return
    case (1)
    case default
      call par_stop("list_drifters: f_drifters must be 0 or 1: "//itoa(list%f_drifters))
  end select
  if (p%f_gridsystem /= 0) call par_stop("list_drifters: the drifters support the ENC grid only")
  if (multi) call par_stop("list_drifters: the drifters cannot be used with nested grids (fn_nest) or multiple instances")
  if (s%geo_morfac /= 0.0 .and. s%geo_morfac /= 1.0) then
    call par_stop("list_drifters: the drifters require morfac=1 (event-scale computation)")
  end if
  if (list%f_df_out /= 0 .and. list%f_df_out /= 1) then
    call par_stop("list_drifters: f_df_out must be 0 (drifters.csv only) or 1 (maps Pf, Ps and Pt)")
  end if

  d%ng = count_groups(list)
  if (d%ng == 0) then
    call par_stop("list_drifters: no drifter is given (df_x and df_y, or fn_dfn, and df_draft)")
  end if
  call setup_zones(d, p, g, b, list)
  call setup_groups(d, p, s, list)

  ! --- 場の確保と、初めの分布(すべて出発前。浮いているかは m_drifters_start が判定する)---
  allocate(s%dfn(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:d%ng), source = 0.0)
  allocate(s%dfs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:d%ng), source = 0.0)
  allocate(s%dfw(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:d%ng), source = 0.0)
  if (list%f_df_out > 0) allocate(s%dft(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:d%ng), source = 0.0)
  allocate(s%dfx(dcp%js:dcp%je, 1:5, 1:d%ng), source = 0.0_real64)
  allocate(s%df_on(1:d%ng), source = .false.)
  allocate(s%df_box(1:4, 1:d%ng), source = 0)
  allocate(d%box(1:4, 1:d%ng), source = 0)
  allocate(d%rout(dcp%js:dcp%je, 1:d%ng), source = 0.0_real64)
  allocate(d%rarr(dcp%js:dcp%je, 1:d%ng), source = 0.0_real64)
  if (p%f_state_restore > 0) call restore_state(d, p, s)
  if (d%fresh) then
    do ig = 1, d%ng
      if (len_trim(list%fn_dfn(ig)) > 0) then
        call start_map(d, p, g, ig, list%fn_dfn(ig), s%dfw(:,:,ig))
      else
        call start_circle(d, g, ig, list%df_x(ig), list%df_y(ig), max(list%df_radius(ig), 0.0), s%dfw(:,:,ig))
      end if
    end do
  end if
  call setup_dams(d, b)

  ! --- 診断 CSV(rank0)---
  if (is_root) then
    open(newunit=d%un, file=trim(p%dir_result)//"/drifters.csv", status='replace')
    write(d%un, '(a)', advance='no') "time_s,group,floating,stranded,waiting,left,arrived"
    do ig = 0, d%nz
      write(d%un, '(a)', advance='no') ",zone"//itoa(ig)
    end do
    write(d%un, '(a)') ""
  end if

  s%df_active = .true.
  d%enabled = .true.
  d%initialized = .true.
  call par_info("drifter module enabled")
end subroutine


!----------------------------------------------------------------------
! 群の数(値を 1 つでも与えた群の番号の最大)
!----------------------------------------------------------------------
function count_groups(list) result(n)
  type(t_list_drifters), intent(in) :: list
  integer :: n, ig
  n = 0
  do ig = 1, df_ngmax
    if (given_xy(list%df_x(ig)) .or. given_xy(list%df_y(ig)) .or. len_trim(list%fn_dfn(ig)) > 0 .or. &
        given(list%df_radius(ig)) .or. given(list%df_count(ig)) .or. given(list%df_draft(ig)) .or. &
        list%df_tstart(ig) > 0.9 * df_farunset .or. given(list%df_vstart(ig)) .or. given(list%df_disp(ig)) .or. &
        given(list%df_diff(ig)) .or. list%df_absorb(ig) /= -9999) n = ig
  end do
end function

! 値を与えたか(番兵でないか)
pure function given(v) result(ok)
  real, intent(in) :: v
  logical :: ok
  ok = v > -9998.0
end function

pure function given_xy(v) result(ok)
  real(real64), intent(in) :: v
  logical :: ok
  ok = v > -9.0e33_real64
end function


!----------------------------------------------------------------------
! 群の諸元の検査と既定値(省略した値は、群 1 の値ではなく一般の既定)
!----------------------------------------------------------------------
subroutine setup_groups(d, p, s, list)
  type(t_drifters), intent(inout) :: d
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(inout) :: s
  type(t_list_drifters), intent(in) :: list
  integer :: ig
  logical :: map
  character(:), allocatable :: tag, msg

  allocate(d%cnt(1:d%ng), source = 1.0)
  allocate(d%tst(1:d%ng), source = df_farunset)
  allocate(d%vst(1:d%ng), source = -1.0)
  allocate(d%iab(1:d%ng), source = 0)
  allocate(s%df_draft(1:d%ng), source = 0.0)
  allocate(s%df_disp(1:d%ng), source = 20.0)
  allocate(s%df_diff(1:d%ng), source = 0.0)
  do ig = 1, d%ng
    tag = "("//itoa(ig)//")"
    map = len_trim(list%fn_dfn(ig)) > 0
    ! 出発点
    if (map .and. (given_xy(list%df_x(ig)) .or. given_xy(list%df_y(ig)) .or. given(list%df_radius(ig)))) then
      call par_stop("list_drifters: group "//itoa(ig)//": give the start by either df_x, df_y (and df_radius) or fn_dfn, " &
                    //"not both")
    end if
    if (.not. map .and. .not. (given_xy(list%df_x(ig)) .and. given_xy(list%df_y(ig)))) then
      call par_stop("list_drifters: group "//itoa(ig)//" has no start: give df_x"//tag//" and df_y"//tag//", or fn_dfn"//tag &
                    //" (group numbers must be consecutive from 1)")
    end if
    if (given(list%df_radius(ig)) .and. list%df_radius(ig) < 0.0) then
      call par_stop("list_drifters: df_radius"//tag//" must be >= 0")
    end if
    ! 数
    if (given(list%df_count(ig))) then
      if (map) call par_stop("list_drifters: df_count"//tag//" cannot be used with fn_dfn"//tag//" (the sum of the map is the count)")
      if (list%df_count(ig) <= 0.0) call par_stop("list_drifters: df_count"//tag//" must be > 0")
      d%cnt(ig) = list%df_count(ig)
    end if
    ! 喫水
    if (.not. given(list%df_draft(ig))) call par_stop("list_drifters: df_draft"//tag//" (m) is required")
    if (list%df_draft(ig) < p%dd .or. list%df_draft(ig) <= 0.0) then
      call par_stop("list_drifters: df_draft"//tag//" must be > 0 and not less than dd (the depth of a dry cell)")
    end if
    s%df_draft(ig) = list%df_draft(ig)
    ! 動き出す条件
    if (list%df_tstart(ig) > 0.9 * df_farunset) d%tst(ig) = list%df_tstart(ig)
    if (given(list%df_vstart(ig))) then
      if (list%df_vstart(ig) < 0.0) call par_stop("list_drifters: df_vstart"//tag//" must be >= 0")
      d%vst(ig) = list%df_vstart(ig)
    end if
    ! 広がり
    if (given(list%df_disp(ig))) then
      if (list%df_disp(ig) < 0.0) call par_stop("list_drifters: df_disp"//tag//" must be >= 0")
      s%df_disp(ig) = list%df_disp(ig)
    end if
    if (given(list%df_diff(ig))) then
      if (list%df_diff(ig) < 0.0) call par_stop("list_drifters: df_diff"//tag//" must be >= 0")
      s%df_diff(ig) = list%df_diff(ig)
    end if
    ! 着いたら終わりの区域
    if (list%df_absorb(ig) /= -9999) then
      if (list%df_absorb(ig) < 0) call par_stop("list_drifters: df_absorb"//tag//" must be a zone number (0 = none)")
      if (list%df_absorb(ig) > 0) then
        if (d%nz < 0) call par_stop("list_drifters: df_absorb"//tag//" needs the zones (fn_dfzone)")
        call check_zone(d, list%df_absorb(ig), "df_absorb"//tag)
      end if
      d%iab(ig) = list%df_absorb(ig)
    end if

    msg = "drifters: group "//itoa(ig)//": draft "//ftoa(s%df_draft(ig))//" m, spread K = "//ftoa(s%df_disp(ig))//" u* h"
    if (.not. given(list%df_disp(ig))) msg = msg//" (default)"
    if (s%df_diff(ig) > 0.0) msg = msg//" + "//ftoa(s%df_diff(ig))//" m2/s"
    if (d%tst(ig) > 0.9 * df_farunset) msg = msg//", starts at t >= "//ftoa(d%tst(ig))//" s"
    if (d%vst(ig) >= 0.0) msg = msg//", starts when the speed >= "//ftoa(d%vst(ig))//" m/s"
    if (d%iab(ig) > 0) msg = msg//", ends on arrival in zone "//itoa(d%iab(ig))
    call par_info(msg)
  end do
end subroutine


! 表示用の実数の文字列(桁の大きい値・小さい値は指数で)
function ftoa(x) result(str)
  real, intent(in) :: x
  character(:), allocatable :: str
  character(len=32) :: buf
  if (abs(x) >= 1.0e7 .or. (abs(x) < 1.0e-2 .and. x /= 0.0)) then
    write(buf, '(es12.4)') x
  else
    write(buf, '(f16.3)') x
  end if
  str = trim(adjustl(buf))
end function


! 表示用の実数の文字列(小数の桁数を決める。1 より小さい値にも先頭の 0 を付ける)
function fixed(x, nd) result(str)
  real(real64), intent(in) :: x
  integer, intent(in) :: nd
  character(:), allocatable :: str
  character(len=40) :: buf
  write(buf, '(f40.'//itoa(nd)//')') x + 0.0_real64      ! 負の 0 は 0 にする
  str = trim(adjustl(buf))
end function


!----------------------------------------------------------------------
! 区域の番号のラスタ(整数。0 = 区域の外、1〜999)を読む(rank0 読み + 帯 scatter)。計算しないセルの番号は使わない。
! 海域マスクの海セルと水位規定セルでは、着いたと数える前に「出た」になるので、区域がかかっていれば警告する
!----------------------------------------------------------------------
subroutine setup_zones(d, p, g, b, list)
  type(t_drifters), intent(inout) :: d
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_list_drifters), intent(in) :: list
  integer, parameter :: nzmax = 999
  integer, allocatable :: zm(:,:), nc(:)
  integer :: idum(1,1)
  character(:), allocatable :: fname
  logical :: found
  integer :: i, j, k, n, nz, nn, nsea

  if (len_trim(list%fn_dfzone) == 0) return
  fname = trim(p%dir_data)//"/"//trim(list%fn_dfzone)
  inquire(file=fname, exist=found)
  if (.not. found) call par_stop("list_drifters: fn_dfzone not found: "//fname)
  allocate(d%zid(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)
  nz = 0
  if (is_root) then
    allocate(zm(1:g%nx, 1:g%ny))
    call par_info(" reading "//fname)
    call fileio_read_matrix(fname, g%nx, g%ny, zm, p%f_input_mode)
    nsea = 0
    do j = 1, g%ny
      do i = 1, g%nx
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) then
          if (g%x(i,j) > 0 .and. zm(i,j) > 0) nsea = nsea + 1
          zm(i,j) = 0
        else if (zm(i,j) < 0 .or. zm(i,j) > nzmax) then
          call par_abort("list_drifters: fn_dfzone must be 0 to "//itoa(nzmax)//": "//itoa(zm(i,j))//" at cell " &
                         //itoa(i)//","//itoa(j))
        end if
      end do
    end do
    do n = 1, b%nstage
      do k = 1, b%stage(n)%ncell
        if (zm(b%stage(n)%cell(1,k),b%stage(n)%cell(2,k)) > 0) nsea = nsea + 1
      end do
    end do
    if (nsea > 0) call par_warn("list_drifters: fn_dfzone: "//itoa(nsea)//" cell(s) of the zones are sea cells or "// &
      "prescribed-stage cells; drifters that reach them have left (they are not counted in the zone, nor as arrived)")
    nz = maxval(zm)
    call par_scatter_cell_i(zm, d%zid)
  else
    call par_scatter_cell_i(idum, d%zid)
  end if
  call par_allreduce_maxi(nz)
  d%nz = nz
  if (nz == 0) call par_stop("list_drifters: fn_dfzone has no zone (all computed cells are 0)")
  allocate(nc(1:nz), source = 0)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (d%zid(i,j) > 0) nc(d%zid(i,j)) = nc(d%zid(i,j)) + 1
    end do
  end do
  call par_allreduce_sumi(nc)
  nn = count(nc > 0)
  call par_info("drifters: "//itoa(nn)//" zone(s) (numbers up to "//itoa(nz)//", "//itoa(sum(nc))//" cells)")
end subroutine


! 区域 z にセルがあるか(collective)
subroutine check_zone(d, z, what)
  type(t_drifters), intent(in) :: d
  integer, intent(in) :: z
  character(len=*), intent(in) :: what
  integer :: n(1)
  n(1) = count(d%zid(:,dcp%js:dcp%je) == z)
  call par_allreduce_sumi(n)
  if (n(1) == 0) call par_stop("list_drifters: "//what//" = "//itoa(z)//": fn_dfzone has no cell of this zone")
end subroutine


!----------------------------------------------------------------------
! 出発点の円の中に一様に置く(1 セルあたりの数)
!   セルと円の重なりは、32 × 32 点で数える。計算しないセル・海域マスクの海セルにかかる分は、残りのセルに配り直して、
!   その割合を表示する。半径 0(と、点が 1 つも入らない小さい円)は、中心のセルに全部を置く。
!   全域のマスクを使って全ランクが同じ計算をする(通信なし)
!----------------------------------------------------------------------
subroutine start_circle(d, g, ig, x, y, r, w)
  type(t_drifters), intent(in) :: d
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ig
  real(real64), intent(in) :: x, y
  real, intent(in) :: r
  real, intent(inout) :: w(dcp%ish:, dcp%jsh:)
  integer, parameter :: ns = 32
  real :: xi, yi
  real(real64) :: xc, yc, dx, dy, rr, px, py
  integer, allocatable :: hit(:,:)            ! セルごとの、円の中の点の数
  integer(kind=selected_int_kind(18)) :: nin, nall
  integer :: i, j, m, n, ic, jc, i1, i2, j1, j2, nc
  logical :: absol
  character(len=200) :: msg

  call m_geoinfo_local_xy(g, x, y, xi, yi, absol)
  xc = real(xi, real64)
  yc = real(yi, real64)
  dx = real(g%dx, real64)
  dy = real(g%dy, real64)
  ic = floor(xc / dx) + 1                     ! 下の i1〜i2・j1〜j2 と同じ精度で求める(中心が、囲む範囲の中に入るように)
  jc = floor(yc / dy) + 1
  msg = "group "//itoa(ig)//" starts at ("//fixed(x, 2)//", "//fixed(y, 2)//")"
  if (ic < 1 .or. ic > g%nx .or. jc < 1 .or. jc > g%ny) then
    call par_stop("list_drifters: "//trim(msg)//", which is outside of the grid")
  end if
  if (real(r, real64) > hypot(dx * g%nx, dy * g%ny)) then
    call par_stop("list_drifters: "//trim(msg)//": the radius is larger than the grid")
  end if
  rr = real(r, real64)
  i1 = floor((xc - rr) / dx) + 1
  i2 = floor((xc + rr) / dx) + 1
  j1 = floor((yc - rr) / dy) + 1
  j2 = floor((yc + rr) / dy) + 1
  allocate(hit(i1:i2, j1:j2), source = 0)
  if (rr > 0.0_real64) then
    !$omp parallel do schedule(dynamic) private(i, j, m, n, px, py) &
    !$omp   default(none) shared(i1, i2, j1, j2, dx, dy, xc, yc, rr, hit)
    do j = j1, j2
      do i = i1, i2
        do n = 1, ns
          py = (real(j - 1, real64) + (real(n, real64) - 0.5_real64) / ns) * dy - yc
          do m = 1, ns
            px = (real(i - 1, real64) + (real(m, real64) - 0.5_real64) / ns) * dx - xc
            if (px * px + py * py <= rr * rr) hit(i,j) = hit(i,j) + 1
          end do
        end do
      end do
    end do
    !$omp end parallel do
  end if
  if (.not. any(hit > 0)) hit(ic,jc) = 1
  nin = 0
  nall = 0
  nc = 0
  do j = j1, j2
    do i = i1, i2
      nall = nall + hit(i,j)
      if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
        hit(i,j) = 0
      else if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) then
        hit(i,j) = 0
      end if
      nin = nin + hit(i,j)
      if (hit(i,j) > 0) nc = nc + 1
    end do
  end do
  if (nin == 0) then
    call par_stop("list_drifters: "//trim(msg)//", which has no computed cell (outside of the domain, or sea cells)")
  end if
  do j = max(j1, dcp%js), min(j2, dcp%je)
    do i = max(i1, 1), min(i2, g%nx)
      if (hit(i,j) > 0) w(i,j) = real(real(d%cnt(ig), real64) * real(hit(i,j), real64) / real(nin, real64))
    end do
  end do
  call par_info("drifters: "//trim(msg)//", radius "//ftoa(r)//" m ("//itoa(nc)//" cells), count "//ftoa(d%cnt(ig)))
  if (nin < nall) then
    call par_info("drifters: group "//itoa(ig)//": "//fixed(100.0_real64 * real(nall - nin, real64) / real(nall, real64), 1)// &
                  " % of the starting circle is not in computed cells; it is spread over the rest of the circle")
  end if
  deallocate(hit)
end subroutine


!----------------------------------------------------------------------
! 出発点の分布(1 セルあたりの数)のラスタを読む(rank0 読み + 帯 scatter)。計算しないセル・海域マスクの海セルの値は
! 使わない(あれば警告)。使うセルの合計が、群の数になる
!----------------------------------------------------------------------
subroutine start_map(d, p, g, ig, fn, w)
  type(t_drifters), intent(inout) :: d
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ig
  character(len=*), intent(in) :: fn
  real, intent(inout) :: w(dcp%ish:, dcp%jsh:)
  real, allocatable :: wk(:,:)
  real :: dum(1,1)
  real(real64) :: tot, bad
  real(real64) :: rows(dcp%js:dcp%je)
  character(:), allocatable :: fname
  character(len=400) :: msg
  logical :: found
  integer :: i, j

  fname = trim(p%dir_data)//"/"//trim(fn)
  inquire(file=fname, exist=found)
  if (.not. found) call par_stop("list_drifters: fn_dfn("//itoa(ig)//") not found: "//fname)
  if (is_root) then
    allocate(wk(1:g%nx, 1:g%ny))
    call par_info(" reading "//fname)
    call fileio_read_matrix(fname, g%nx, g%ny, wk, p%f_input_mode)
    bad = 0.0_real64
    do j = 1, g%ny
      do i = 1, g%nx
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) then
          if (wk(i,j) > 0.0) bad = bad + real(wk(i,j), real64)
          wk(i,j) = 0.0
        else if (wk(i,j) < 0.0) then
          call par_abort("list_drifters: fn_dfn("//itoa(ig)//") has a negative value at cell "//itoa(i)//","//itoa(j))
        end if
      end do
    end do
    if (bad > 0.0_real64) then
      write(msg, '(a,i0,a,es10.3,a)') "drifters: fn_dfn(", ig, "): the values in cells that are not computed (", bad, &
        " in total) are not used"
      call par_warn(trim(msg))
    end if
    call par_scatter_cell(wk, w)
  else
    call par_scatter_cell(dum, w)
  end if
  rows(:) = 0.0_real64
  do j = dcp%js, dcp%je
    rows(j) = sum(real(w(:,j), real64))
  end do
  call par_sum_rows(rows, tot)
  if (tot <= 0.0_real64) call par_stop("list_drifters: fn_dfn("//itoa(ig)//") has no drifter in the computed cells: "//fname)
  d%cnt(ig) = real(tot)
  call par_info("drifters: group "//itoa(ig)//" starts from the map "//trim(fn)//", count "//ftoa(d%cnt(ig)))
end subroutine


!----------------------------------------------------------------------
! ダムの捕捉帯のセル(自帯分だけ)。そこへ流れ着いた分は、貯水池へ出たと数える
!----------------------------------------------------------------------
subroutine setup_dams(d, b)
  type(t_drifters), intent(inout) :: d
  type(t_boundary), intent(in) :: b
  integer :: ist, k, n, pass
  if (.not. allocated(b%struct)) return
  do pass = 1, 2
    n = 0
    do ist = 1, size(b%struct)
      if (b%struct(ist)%kind /= e_struct_dam) cycle
      do k = 1, b%struct(ist)%ncin
        if (b%struct(ist)%cin(2,k) < dcp%js .or. b%struct(ist)%cin(2,k) > dcp%je) cycle
        n = n + 1
        if (pass == 2) d%cap(1:2,n) = b%struct(ist)%cin(1:2,k)
      end do
    end do
    if (pass == 1) then
      d%ncap = n
      allocate(d%cap(1:2, 1:max(n,1)), source = 0)
    end if
  end do
end subroutine


!----------------------------------------------------------------------
! 計算の始め(run_init。水深・流速の初期状態が確定した後): 初めの時刻に動ける分を流し始め、計算する範囲を求める。
! 保存した場の続きなら、判定はすんでいるので、範囲だけを求める
!----------------------------------------------------------------------
subroutine m_drifters_start(d, p, g, s)
  type(t_drifters), intent(inout) :: d
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: ig, i, j
  real(real64) :: rows(dcp%js:dcp%je), tot

  if (.not. d%enabled) return
  do ig = 1, d%ng
    s%df_on(ig) = s%df_on(ig) .or. started(d, p, s, ig)   ! 保存した場の続きなら、保存した時に動いていた群は動き続ける
    d%box(:,ig) = empty_box()
    s%df_box(:,ig) = empty_box()
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (s%dfn(i,j,ig) /= 0.0) s%df_box(:,ig) = grow(s%df_box(:,ig), i, j)
        if (s%dfn(i,j,ig) /= 0.0 .or. s%dfs(i,j,ig) /= 0.0 .or. s%dfw(i,j,ig) /= 0.0) d%box(:,ig) = grow(d%box(:,ig), i, j)
      end do
    end do
    if (.not. d%fresh) cycle
    ! 初めの時刻に、水深が喫水以上のセルにある割合(出発点が岸や陸に載っていないかの確かめ)
    rows(:) = 0.0_real64
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (s%dfw(i,j,ig) /= 0.0 .and. afloat(s, i, j, ig)) rows(j) = rows(j) + real(s%dfw(i,j,ig), real64)
      end do
    end do
    call par_sum_rows(rows, tot)
    call par_info("drifters: group "//itoa(ig)//": "//fixed(100.0_real64 * tot / real(d%cnt(ig), real64), 1)// &
                  " % is afloat at the start (water depth >= draft)")
    call settle(d, g, s, ig, 0.0)
    if (d%iab(ig) > 0) call arrive(d, g, s, ig)           ! 区域の中から動き出した分
  end do
end subroutine


!----------------------------------------------------------------------
! 毎ステップ(このステップの水深・流速・地盤が確定した後): 系外への出入りを台帳へ移し、着いたら終わりの区域とダムの捕捉帯の
! 分を取り除いてから、出発・座礁・浮き直しを判定する。区域の中で動き出した分も、その場で着いたと数える(次に運ぶと、
! 一部が区域の外へ出てしまう)。セル局所のみでハロ交換なし
!----------------------------------------------------------------------
subroutine m_drifters_calc(d, p, g, s, it)
  type(t_drifters), intent(inout) :: d
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: it
  integer :: ig, i, j, k

  if (it < 0) continue  ! 引数未使用の警告を抑制
  if (.not. d%enabled) return
  do ig = 1, d%ng
    if (s%df_on(ig)) then
      do j = dcp%js, dcp%je
        d%rout(j,ig) = d%rout(j,ig) + ((s%dfx(j,1,ig) + s%dfx(j,2,ig) + s%dfx(j,4,ig)) - (s%dfx(j,3,ig) + s%dfx(j,5,ig)))
      end do
      s%dfx(:,:,ig) = 0.0_real64
      if (d%iab(ig) > 0) call arrive(d, g, s, ig)
      do k = 1, d%ncap
        i = d%cap(1,k)
        j = d%cap(2,k)
        if (s%dfn(i,j,ig) == 0.0) cycle
        d%rout(j,ig) = d%rout(j,ig) + real(s%dfn(i,j,ig), real64) * real(cellnum(g, s, i, j), real64)
        s%dfn(i,j,ig) = 0.0
      end do
    end if
    s%df_on(ig) = s%df_on(ig) .or. started(d, p, s, ig)
    call settle(d, g, s, ig, p%dt)
    if (d%iab(ig) > 0 .and. s%df_on(ig)) call arrive(d, g, s, ig)     ! 区域の中で動き出した分
  end do
end subroutine


! 群の、動き出す時刻を過ぎたか(全ランク同一。時刻の丸めの分の余裕を持たせる)
function started(d, p, s, ig) result(ok)
  type(t_drifters), intent(in) :: d
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer, intent(in) :: ig
  logical :: ok
  ok = s%t + 1.0e-3 * p%dt >= d%tst(ig)
end function


! 柱状量(1/m2)→ 1 セルあたりの数 の換算係数(空隙率 × 河道の平面積率 × セルの面積)
function cellnum(g, s, i, j) result(cf)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real :: cf
  cf = s%gv(i,j) * g%dx * g%dy
  if (chn%have_width) cf = cf * chn%wfrac(i,j)
end function


! セルの水深(土砂の分を含む)が、群の喫水以上か
function afloat(s, i, j, ig) result(ok)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, ig
  logical :: ok
  ok = s%h(i,j) + max(s%hs(i,j), 0.0) >= s%df_draft(ig)
end function


! 空の長方形、セルを含む長方形か、セル (i,j) を含むように広げた長方形。空の長方形をループの範囲に使わないこと
! (両端の差が整数の桁をあふれ、OpenMP のループが回ってしまう)
pure function empty_box() result(bx)
  integer :: bx(1:4)
  bx = [huge(1), -huge(1), huge(1), -huge(1)]
end function

pure function has_cells(bx) result(ok)
  integer, intent(in) :: bx(1:4)
  logical :: ok
  ok = bx(1) <= bx(2) .and. bx(3) <= bx(4)
end function

pure function grow(b0, i, j) result(bx)
  integer, intent(in) :: b0(1:4), i, j
  integer :: bx(1:4)
  bx = [min(b0(1), i), max(b0(2), i), min(b0(3), j), max(b0(4), j)]
end function


!----------------------------------------------------------------------
! 着いたら終わりの区域に入った分を取り除いて、着いた数に足す
!----------------------------------------------------------------------
subroutine arrive(d, g, s, ig)
  type(t_drifters), intent(inout) :: d
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: ig
  integer :: i, j, bx(1:4)
  bx = s%df_box(:,ig)
  if (.not. has_cells(bx)) return
  !$omp parallel do schedule(static) private(i, j) default(none) shared(bx, d, g, s, ig)
  do j = bx(3), bx(4)
    do i = max(g%wx(1,j), bx(1)), min(g%wx(2,j), bx(2))
      if (d%zid(i,j) /= d%iab(ig)) cycle
      if (s%dfn(i,j,ig) == 0.0) cycle
      d%rarr(j,ig) = d%rarr(j,ig) + real(s%dfn(i,j,ig), real64) * real(cellnum(g, s, i, j), real64)
      s%dfn(i,j,ig) = 0.0
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 出発・座礁・浮き直しの判定と、セルにいた時間の積算(dt = 0 なら判定だけ)。計算する範囲も求め直す
!----------------------------------------------------------------------
subroutine settle(d, g, s, ig, dt)
  type(t_drifters), intent(inout) :: d
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: ig
  real, intent(in) :: dt
  integer :: i, j, i1, i2, j1, j2
  integer :: bx(1:4)
  real :: cf, cut
  logical :: on, stay

  ! 群が一度でも入ったセルの範囲に、このステップで運んだ範囲を足す
  bx = s%df_box(:,ig)
  if (has_cells(bx)) d%box(:,ig) = grow(grow(d%box(:,ig), bx(1), bx(3)), bx(2), bx(4))
  s%df_box(:,ig) = empty_box()
  bx = d%box(:,ig)
  if (.not. has_cells(bx)) return                  ! この帯には、まだ一度も入っていない
  cut = cut_ratio * d%cnt(ig)
  on = s%df_on(ig)
  stay = allocated(s%dft) .and. dt > 0.0
  i1 = huge(1)
  i2 = -huge(1)
  j1 = huge(1)
  j2 = -huge(1)
  !$omp parallel do schedule(static) private(i, j, cf) reduction(min:i1, j1) reduction(max:i2, j2) &
  !$omp   default(none) shared(bx, d, g, s, ig, dt, cut, on, stay)
  do j = bx(3), bx(4)
    do i = max(g%wx(1,j), bx(1)), min(g%wx(2,j), bx(2))
      if (s%dfn(i,j,ig) == 0.0 .and. s%dfs(i,j,ig) == 0.0 .and. s%dfw(i,j,ig) == 0.0) cycle
      cf = cellnum(g, s, i, j)
      if (afloat(s, i, j, ig)) then
        if (s%dfs(i,j,ig) /= 0.0) then             ! 浮き直し
          s%dfn(i,j,ig) = s%dfn(i,j,ig) + s%dfs(i,j,ig) / cf
          s%dfs(i,j,ig) = 0.0
        end if
        if (on .and. s%dfw(i,j,ig) /= 0.0) then    ! 出発
          if (d%vst(ig) < 0.0 .or. s%vv(i,j) >= d%vst(ig)) then
            s%dfn(i,j,ig) = s%dfn(i,j,ig) + s%dfw(i,j,ig) / cf
            s%dfw(i,j,ig) = 0.0
          end if
        end if
      else if (s%dfn(i,j,ig) /= 0.0) then          ! 座礁
        s%dfs(i,j,ig) = s%dfs(i,j,ig) + s%dfn(i,j,ig) * cf
        s%dfn(i,j,ig) = 0.0
      end if
      if (s%dfn(i,j,ig) /= 0.0) then
        if (abs(s%dfn(i,j,ig)) * cf < cut) then
          s%dfn(i,j,ig) = 0.0
        else
          i1 = min(i1, i)
          i2 = max(i2, i)
          j1 = min(j1, j)
          j2 = max(j2, j)
        end if
      end if
      if (stay) s%dft(i,j,ig) = s%dft(i,j,ig) + (s%dfn(i,j,ig) * cf + s%dfs(i,j,ig) + s%dfw(i,j,ig)) * dt
    end do
  end do
  !$omp end parallel do
  s%df_box(:,ig) = [i1, i2, j1, j2]
end subroutine


!----------------------------------------------------------------------
! 群 ig の内訳(数)を求める(collective: 全ランクで呼ぶ。par_sum_rows = ランク数によらない)
!   v(1:5) = 流れている分・座礁した分・出発前の分・系外へ出た数・着いたら終わりの区域に着いた数(和が群の数)、
!   v(6:) = 区域 0(区域の外)〜 nz にいる数。着いたら終わりの区域は、着いた数を含む(区域の和 + 出た数 = 群の数)
!----------------------------------------------------------------------
subroutine balance(d, g, s, ig, v)
  type(t_drifters), intent(in) :: d
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: ig
  real(real64), intent(out) :: v(1:6+d%nz)
  real(real64), allocatable :: rows(:,:)
  real(real64) :: fl
  integer :: i, j, k, bx(1:4)

  allocate(rows(dcp%js:dcp%je, 1:6+d%nz), source = 0.0_real64)
  bx = d%box(:,ig)
  if (.not. has_cells(bx)) bx = [1, 0, 1, 0]
  do j = bx(3), bx(4)
    do i = max(g%wx(1,j), bx(1)), min(g%wx(2,j), bx(2))
      if (s%dfn(i,j,ig) == 0.0 .and. s%dfs(i,j,ig) == 0.0 .and. s%dfw(i,j,ig) == 0.0) cycle
      fl = real(s%dfn(i,j,ig), real64) * real(cellnum(g, s, i, j), real64)
      rows(j,1) = rows(j,1) + fl
      rows(j,2) = rows(j,2) + real(s%dfs(i,j,ig), real64)
      rows(j,3) = rows(j,3) + real(s%dfw(i,j,ig), real64)
      if (d%nz >= 0) then
        k = 6 + d%zid(i,j)
        rows(j,k) = rows(j,k) + (fl + real(s%dfs(i,j,ig), real64) + real(s%dfw(i,j,ig), real64))
      end if
    end do
  end do
  rows(:,4) = d%rout(:,ig)
  rows(:,5) = d%rarr(:,ig)
  do k = 1, 6 + d%nz
    call par_sum_rows(rows(:,k), v(k))
  end do
  if (d%iab(ig) > 0) v(6+d%iab(ig)) = v(6+d%iab(ig)) + v(5)
  deallocate(rows)
end subroutine


!----------------------------------------------------------------------
! 診断 CSV の出力(record 間隔。collective: 全ランクで呼ぶ)。時刻と群ごとに 1 行
!----------------------------------------------------------------------
subroutine m_drifters_record(d, g, s)
  type(t_drifters), intent(in) :: d
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64), allocatable :: v(:)
  integer :: ig, k
  if (.not. d%enabled) return
  allocate(v(1:6+d%nz))
  do ig = 1, d%ng
    call balance(d, g, s, ig, v)
    if (is_root) then
      write(d%un, '(f0.2,",",i0)', advance='no') s%t, ig
      do k = 1, size(v)
        write(d%un, '(",",es14.6)', advance='no') es_out(v(k))
      end do
      write(d%un, '(a)') ""
    end if
  end do
  if (is_root) flush(d%un)
  deallocate(v)
end subroutine


!----------------------------------------------------------------------
! 終わりのまとめ(群ごとに、内訳の割合。区域があれば、区域ごとの割合も。collective)
!----------------------------------------------------------------------
subroutine report(d, g, s)
  type(t_drifters), intent(in) :: d
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  character(len=9), parameter :: nm(1:5) = [character(len=9) :: "floating", "stranded", "waiting", "left", "arrived"]
  real(real64), allocatable :: v(:)
  character(:), allocatable :: msg
  integer :: ig, k
  allocate(v(1:6+d%nz))
  do ig = 1, d%ng
    call balance(d, g, s, ig, v)
    v(:) = 100.0_real64 * v(:) / real(d%cnt(ig), real64)
    msg = "drifters: group "//itoa(ig)//" at the end:"
    do k = 1, 5
      if (k == 5 .and. d%iab(ig) == 0) cycle
      if (k > 1) msg = msg//","
      msg = msg//" "//trim(nm(k))//" "//fixed(v(k), 1)//" %"
    end do
    call par_info(msg)
    if (d%nz < 0 .or. d%nz > 20) cycle
    msg = "drifters: group "//itoa(ig)//" at the end: outside of the zones "//fixed(v(6), 1)//" %"
    do k = 1, d%nz
      msg = msg//", zone "//itoa(k)//" "//fixed(v(6+k), 1)//" %"
    end do
    call par_info(msg)
  end do
  deallocate(v)
end subroutine


!----------------------------------------------------------------------
! 内部状態の保存・復元(モジュール私有ファイル drifters.dat。契約C。§7)
!   群の個数と、群ごとの、初めの数・動き出す時刻を過ぎたか・着いたら終わりの区域・出た数と着いた数の行ごとの累計・s%dfn・
!   s%dfs・s%dfw。累計は合計でなく行ごとに持つので、続けた計算と保存して再開した計算が、丸めまで同じになる。セルにいた
!   時間 s%dft は統計 = 対象外
!----------------------------------------------------------------------
subroutine save_state(d, p, s)
  type(t_drifters), intent(in) :: d
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer :: un, ig
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/drifters.dat', form='unformatted', status='replace')
    write(un) d%ng
    write(un) d%cnt(1:d%ng), merge(1.0, 0.0, s%df_on(1:d%ng)), real(d%iab(1:d%ng))
  end if
  do ig = 1, d%ng
    call write_rows(un, d%rout(:,ig))
    call write_rows(un, d%rarr(:,ig))
    call restart_write_cell(un, s%dfn(:,:,ig))
    call restart_write_cell(un, s%dfs(:,:,ig))
    call restart_write_cell(un, s%dfw(:,:,ig))
  end do
  if (is_root) close(un)
end subroutine


subroutine restore_state(d, p, s)
  type(t_drifters), intent(inout) :: d
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(inout) :: s
  character(:), allocatable :: fname
  logical :: found
  integer :: un, ig, ng, iz
  real, allocatable :: v(:)              ! 群の数・動き出す時刻を過ぎたか(1 = 過ぎた)・着いたら終わりの区域。rank0 が読んで配る
  real(real64) :: tot

  ! 版・格子・精度の検証は m_state(check_save_info)が済ませている。
  ! 保存した側に漂流物がなければ、初めの分布から始める(流れだけを先に計算して、同じ流れに漂流物を置く使い方)
  fname = trim(p%dir_save)//'/drifters.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_info("drifters: the saved state has no drifters ("//fname//"); they start from the given starts")
    return
  end if
  ng = 0
  if (is_root) then
    open(newunit=un, file=fname, form='unformatted', status='old')
    read(un) ng
  end if
  call par_allreduce_maxi(ng)
  if (ng /= d%ng) then
    call par_stop("drifters: the saved state has "//itoa(ng)//" groups, but list_drifters gives "//itoa(d%ng)//": "//fname)
  end if
  allocate(v(1:3*ng), source = 0.0)
  if (is_root) read(un) v
  call par_allreduce_max(v)
  d%cnt(1:ng) = v(1:ng)
  s%df_on(1:ng) = v(ng+1:2*ng) > 0.5
  do ig = 1, ng
    call read_rows(un, d%rout(:,ig))
    call read_rows(un, d%rarr(:,ig))
    call restart_read_cell(un, s%dfn(:,:,ig))
    call restart_read_cell(un, s%dfs(:,:,ig))
    call restart_read_cell(un, s%dfw(:,:,ig))
    ! すでに着いた分は、その区域に着いた数。区域を変えて続けると、別の区域に着いたことになってしまう
    iz = nint(v(2*ng+ig))
    call par_sum_rows(d%rarr(:,ig), tot)
    if (tot > 0.0_real64 .and. iz /= d%iab(ig)) then
      call par_stop("drifters: group "//itoa(ig)//" of the saved state has already arrived in zone "//itoa(iz)// &
                    "; df_absorb("//itoa(ig)//") must stay "//itoa(iz)//": "//fname)
    end if
  end do
  if (is_root) close(un)
  d%fresh = .false.
  call par_info("drifters: the drifters continue from the saved state (the given starts are not used)")
end subroutine


! 漂流物のない計算が状態を保存するとき、同じ場所に残っている前の計算の drifters.dat を消す。残すと、後で fn_drifters を
! 足して再開したときに、新しい流れの上の古い位置から、黙って始まってしまう
subroutine drop_saved(p)
  type(t_sysparam), intent(in) :: p
  character(:), allocatable :: fname
  logical :: found
  integer :: un
  if (.not. is_root) return
  fname = trim(p%dir_save)//'/drifters.dat'
  inquire(file=fname, exist=found)
  if (.not. found) return
  open(newunit=un, file=fname, form='unformatted', status='old')
  close(un, status='delete')
  call par_info("drifters: deleted "//fname//" of an earlier run (this run saves a state without drifters)")
end subroutine


! 行ごとの値(real64)を、セル配列の 1 列目に入れて保存・復元する(collective)。既定の実数 3 つの和に分けるので、単精度の
! ビルドでも値が変わらない(倍精度では 2 つ目と 3 つ目が 0)
subroutine write_rows(un, r)
  integer, intent(in) :: un
  real(real64), intent(in) :: r(dcp%js:)
  real, allocatable :: wk(:,:)
  real(real64) :: rest(dcp%js:dcp%je)
  integer :: k, j
  allocate(wk(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  rest(:) = r(:)
  do k = 1, 3
    do j = dcp%js, dcp%je
      wk(dcp%ish,j) = real(rest(j))
      rest(j) = rest(j) - real(wk(dcp%ish,j), real64)
    end do
    call restart_write_cell(un, wk)
  end do
end subroutine

subroutine read_rows(un, r)
  integer, intent(in) :: un
  real(real64), intent(out) :: r(dcp%js:)
  real, allocatable :: wk(:,:)
  integer :: k
  allocate(wk(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  r(:) = 0.0_real64
  do k = 1, 3
    call restart_read_cell(un, wk)
    r(:) = r(:) + real(wk(dcp%ish,dcp%js:dcp%je), real64)
  end do
end subroutine


!----------------------------------------------------------------------
! 漂流物モジュールを破棄する(終わりのまとめと、save は dispose で行う。契約C)
!----------------------------------------------------------------------
subroutine m_drifters_dispose(d, p, g, s)
  type(t_drifters), intent(inout) :: d
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  if (.not. d%enabled) then
    if (p%f_state_save > 0) call drop_saved(p)
    return
  end if
  call report(d, g, s)
  if (p%f_state_save > 0) call save_state(d, p, s)
  if (is_root .and. d%un /= 0) close(d%un)
  d%un = 0
  if (allocated(d%zid)) deallocate(d%zid)
  if (allocated(d%iab)) deallocate(d%iab)
  if (allocated(d%cnt)) deallocate(d%cnt)
  if (allocated(d%tst)) deallocate(d%tst)
  if (allocated(d%vst)) deallocate(d%vst)
  if (allocated(d%box)) deallocate(d%box)
  if (allocated(d%rout)) deallocate(d%rout)
  if (allocated(d%rarr)) deallocate(d%rarr)
  if (allocated(d%cap)) deallocate(d%cap)
  d%enabled = .false.
  d%initialized = .false.
end subroutine

end module
