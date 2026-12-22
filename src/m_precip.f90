module m_precip
  use,intrinsic :: ieee_arithmetic
  use m_sysparam, only : t_sysparam
  use m_state, only : t_state
  use m_geoinfo, only : t_geoinfo
  use m_meteo, only : t_meteo, meteo_prec_factor
  use m_util, only : str2sec, itoa, rtoa
  use m_fileio, only : fileio_read_window
  use list_precip, only : t_list_precip, list_precip_read
  use m_parallel, only : par_info, par_stop, par_warn, is_root, dcp, par_allreduce_sumi
  implicit none
  private

  public :: t_precip
  public :: m_precip_init
  public :: m_precip_dispose
  public :: m_precip_makepre

  ! 降雨分布ファイル(prtype = 3)の 1 枚のパス(dir_data/名前。長さは名前に合わせる)
  type t_mapname
    character(:), allocatable :: f
  end type

  type t_precip
    ! 降雨タイプ(0:降雨なし, 1:一様時系列, 2:分布×割合時系列, 3:分布時系列ファイル)
    integer :: prtype = 0
    real :: dt_prupdate = 0.0           ! 降雨分布更新時間間隔 (min)
    integer :: idt_prupdate = 0         ! 降雨分布更新時間ステップ数(prtype=3 は 1)
    integer :: npr = 0                  ! 時系列データの個数
    real, allocatable :: prval(:,:)     ! 降雨時系列 (時刻(s), 降水強度(mm/h)または倍率)
    real, allocatable :: prmap(:,:)     ! 降雨分布 (mm/dt_mapunit。既定は mm/day)
    real :: dt_maplist = 0.0            ! 降雨分布ファイル時間間隔 (s)
    real :: dt_mapunit = 0.0            ! 降雨分布ファイルの値の積算時間 (s)
    integer :: idt_maplist = 0          ! 降雨分布ファイル更新時間ステップ数
    type(t_mapname), allocatable :: maplist(:)  ! 降雨分布ファイル(フレームの順。読むときに開く。§200.2)
    real :: runoff_rate = 0.0           ! 流出率(pre と prh に同率で掛ける。§88.5)
    logical :: initialized = .false.
  end type

contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! 降水構造体を初期化
!----------------------------------------------------------------------
subroutine m_precip_init(pr, p, g)
  type(t_precip), intent(out) :: pr
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_precip) :: list
  integer :: prtype
  real, allocatable :: prval(:,:)

  !--- システムパラメータファイル内で設定ファイルが指定されている場合 ---
  if (len_trim(p%fn_precip) > 0) then
    !---- 設定ファイルを読み込む ----
    call list_precip_read(p, list)
    prtype = list%prtype
    prval = list%prval
  else
    prtype = 0
    pr%idt_prupdate = p%nt + 1     ! 降雨分布の更新間隔を全時間ステップ以上に
    return
  end if

  if (prtype == 1 .or. prtype == 2) then
    call set_precip                  ! 降水時系列データを保存
    if (prtype == 2 ) call set_prmap ! 降水分布データを保存
  else if (prtype == 3) then
    call set_maplist
  else
    call par_stop("list_precip: prtype must be 1(uniform series), 2(map with factor series) or " &
                  //"3(map list): "//itoa(prtype))
  end if

  pr%prtype = prtype
  pr%dt_prupdate = list%dt_prupdate
  pr%idt_prupdate = max(nint(pr%dt_prupdate * 60 / p%dt), 1)
  ! 流出率: 負は誤りなので止め、1 を超える値(雨を増やす)は使うが警告する(§200.2。
  ! namelist の値だけで決まるので警告は rank 0 だけ。§4.4)
  if (list%runoff_rate < 0.0) call par_stop("list_precip: runoff_rate must be >= 0")
  pr%runoff_rate = list%runoff_rate
  if (pr%runoff_rate /= 1.0) call par_info("precip: runoff_rate = "//rtoa(pr%runoff_rate)// &
                                           " (applied to the rainfall and Pr)")
  if (pr%runoff_rate > 1.0 .and. is_root) then
    call par_warn("list_precip: runoff_rate > 1 increases the rainfall reaching the ground")
  end if

  ! 分布ファイルの時間(内部は秒。developer.md §88)。数値の dt_maplist・
  ! dt_mapunit は分。文字列の *_c は単位付き(単位を省いた数値は分)で、
  ! 両方あれば *_c が優先(time.md の規約)
  if (prtype == 3) then
    pr%dt_maplist = list%dt_maplist * 60
    if (len_trim(list%dt_maplist_c) > 0) pr%dt_maplist = str2sec(list%dt_maplist_c, &
                  "list_precip: dt_maplist_c is not a valid duration", default_unit=60.0)
    if (pr%dt_maplist <= 0.0) call par_stop("list_precip: dt_maplist must be a positive interval")
    pr%idt_maplist = max(nint(pr%dt_maplist / p%dt), 1)
    call par_info("precip: dt_maplist = "//rtoa(pr%dt_maplist / 60)//" min ("// &
                  itoa(pr%idt_maplist)//" steps)")
    ! dt_prupdate は使わない(文書どおり)。makepre を毎ステップ呼び、フレームの
    ! 切替は idt_maplist の境界で判定する(idt_prupdate ごとに呼ぶと、両者の
    ! 公倍数のステップでしか切り替わらない。developer.md §88.4)
    pr%idt_prupdate = 1
  end if
  if (prtype == 2 .or. prtype == 3) call set_mapunit

  pr%initialized = .true.

contains
!----------------------------------------------------------------------
subroutine set_precip
  integer :: npr
  integer :: i
  character(len=256) :: msg

  !---- 降水時系列データ数をカウント----
  npr = 0
  do i = 1, ubound(prval, 2)
    if (prval(1,i) < 0) exit  ! 有効なデータが無い場合は終了
    npr = npr + 1
  end do
  if (npr <= 0) call par_stop("list_precip: prval has no valid entries (required for prtype=1 and 2)")

  !---- 系列の検査(§200.2)----
  !   終端(時刻 < 0 の最初の点)より後ろに時刻のある点があれば歯抜け。値の負は誤りか書き忘れ
  !   (番兵 -9999 のまま)。時刻の逆行は補間が壊れるので止める。同じ時刻が続くのは
  !   値を段で切り替える書き方として認める(後の点の区間が使われる)
  do i = npr + 2, ubound(prval, 2)
    if (prval(1,i) >= 0) then
      write(msg, '(a,i0,a,i0,a)') "list_precip: prval(:,", i, ") comes after the end of the series at prval(:,", &
                                  npr + 1, "); entries must be consecutive from prval(:,1)"
      call par_stop(trim(msg))
    end if
  end do
  do i = 1, npr
    if (prval(2,i) < 0) then
      write(msg, '(a,i0,a)') "list_precip: prval(2,", i, ") is negative or missing; give a value >= 0"
      call par_stop(trim(msg))
    end if
  end do
  do i = 2, npr
    if (prval(1,i) < prval(1,i-1)) then
      write(msg, '(a,i0,a)') "list_precip: prval(1,", i, ") is earlier than the previous time; times must not decrease"
      call par_stop(trim(msg))
    end if
  end do

  !---- 降水時系列データを保存 ----
  allocate(pr%prval(1:2,npr))
  pr%prval(1,1:npr) = prval(1,1:npr) * 60    ! 分を秒に換算
  pr%prval(2,1:npr) = prval(2,1:npr)
  pr%npr = npr

end subroutine

!----------------------------------------------------------------------
subroutine set_prmap
  character(:), allocatable :: fname
  integer :: i, j, nbad(2)
  logical :: own_land
  if (len_trim(list%fn_prmap) == 0) then
    call par_stop("list_precip: prtype=2 requires fn_prmap")
  end if

  ! 降水分布の読み込み: 各ランクが自分の帯+ハロだけをファイルから窓読みする
  ! (§81・§82。全域一時を持たない)
  fname = trim(p%dir_data)//"/"//trim(list%fn_prmap)
  allocate(pr%prmap(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh))
  call fileio_read_window(fname, g%nx, g%ny, dcp%ish, dcp%ieh, dcp%jsh, dcp%jeh, &
                          pr%prmap, p%f_input_mode)

  ! NaN は 0 にする(窓の全体。海・領域外の値は使わないが NaN を残さない)。陸のセルの NaN は
  ! 数を表示し、陸のセルの負の値(欠損値の取り込み)は止める。海・領域外は欠損値で埋めてよい
  ! (prtype = 3 のフレームと同じ規則。§200.2)。数は担当帯で数えて全ランクで足す(collective)
  nbad(:) = 0
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      own_land = .false.
      if (j >= dcp%js .and. j <= dcp%je) then
        if (i >= g%wx(1,j) .and. i <= g%wx(2,j)) own_land = g%x(i,j) > 0 .and. g%sw(i,j) <= 0
      end if
      if (ieee_is_nan(pr%prmap(i,j))) then
        pr%prmap(i,j) = 0
        if (own_land) nbad(1) = nbad(1) + 1
      else if (own_land .and. pr%prmap(i,j) < 0.0) then
        nbad(2) = nbad(2) + 1
      end if
    end do
  end do
  call par_allreduce_sumi(nbad)
  call check_map_counts(fname, nbad)
end subroutine

!----------------------------------------------------------------------
subroutine set_maplist
  character(:), allocatable :: fname
  character(len=4096) :: line
  character(len=512) :: iom
  integer :: un, i, n, nlast, ios
  logical :: ex
  if (len_trim(list%fn_maplist) == 0) then
    call par_stop("list_precip: prtype=3 requires fn_maplist")
  end if

  ! 分布リスト(1 行に 1 ファイル。行の順がフレームの順)。末尾の空行は数えず、途中の空行は
  ! フレームがずれるので止める。ファイルは開始時に全部あるか確かめ、フレームを読むときに
  ! 開いて閉じる(開いたままにしないので枚数の上限はない。§200.2)
  fname = trim(p%dir_data)//"/"//trim(list%fn_maplist)
  call par_info(" reading precipitation map list "//trim(fname))
  open(newunit=un, file=fname, status='old', action='read', iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_precip: cannot open fn_maplist ("//fname//"): "//trim(iom))
  n = 0
  nlast = 0
  do
    read(un, '(a)', iostat=ios) line
    if (ios < 0) exit
    if (ios > 0) call par_stop("list_precip: cannot read fn_maplist ("//fname//") at line "//itoa(n + 1))
    n = n + 1
    if (len_trim(line) > 0) nlast = n
  end do
  if (nlast == 0) call par_stop("list_precip: fn_maplist ("//fname//") lists no files")
  allocate(pr%maplist(nlast))
  rewind(un)
  do i = 1, nlast
    read(un, '(a)') line
    if (len_trim(line) == 0) then
      call par_stop("list_precip: line "//itoa(i)//" of fn_maplist ("//fname// &
                    ") is empty; list one file per line (a blank line would shift the frames)")
    end if
    pr%maplist(i)%f = trim(p%dir_data)//"/"//trim(adjustl(line))
    inquire(file=pr%maplist(i)%f, exist=ex)
    if (.not. ex) then
      call par_stop("list_precip: precipitation map not found: "//pr%maplist(i)%f// &
                    " (line "//itoa(i)//" of fn_maplist)")
    end if
  end do
  close(un)
  call par_info("precip: "//itoa(nlast)//" precipitation map files listed, all found")
end subroutine

!----------------------------------------------------------------------
! 分布ファイルの値が何秒間の積算雨量 (mm) かを決める。未指定(dt_mapunit = 0
! かつ dt_mapunit_c が空)なら prtype=2 は1日(mm/day)、prtype=3 はファイルの
! 間隔 dt_maplist。採用値は必ず表示する(単位の取り違えを画面で確かめる)
subroutine set_mapunit
  logical :: isdef
  isdef = .false.
  if (len_trim(list%dt_mapunit_c) > 0) then
    pr%dt_mapunit = str2sec(list%dt_mapunit_c, &
                  "list_precip: dt_mapunit_c is not a valid duration", default_unit=60.0)
  else if (list%dt_mapunit /= 0.0) then
    pr%dt_mapunit = list%dt_mapunit * 60     ! 分を秒に換算
  else
    isdef = .true.
    if (prtype == 2) then
      pr%dt_mapunit = 24 * 3600              ! 分布×倍率: 1日の積算 (mm/day)
    else
      pr%dt_mapunit = pr%dt_maplist          ! 分布時系列: ファイルの間隔の積算
    end if
  end if
  if (pr%dt_mapunit <= 0.0) call par_stop("list_precip: dt_mapunit must be a positive duration")
  if (isdef) then
    call par_info("precip: dt_mapunit = "//rtoa(pr%dt_mapunit / 60)//" min (default)")
  else
    call par_info("precip: dt_mapunit = "//rtoa(pr%dt_mapunit / 60)//" min")
  end if
end subroutine

end subroutine m_precip_init

!----------------------------------------------------------------------
! 時刻tでの降水分布を作成
!   updated: このコールで s%pre / s%prh を実際に更新したか。
!   m_intercept_calc(遮断)の呼び出しガードに使う(prtype=3 は呼ばれても
!   更新しないステップがあり、そこで遮断を再適用すると二重減衰になる)。
!   判定は全ランクで同一(s%it は全ランク共通)。
!   mt: 降水の標高勾配(f_prec_lapse。§45)。更新時に倍率を乗じる
!   (更新のたび元データから作り直すため二重適用はない)。無効時は
!   乗算経路に入らず従来とビット同一
!   流出率 runoff_rate は全 prtype で水収支へ渡す pre (m/s) と出力用の
!   prh (mm/h) の両方に掛ける。prh は常に pre を mm/h で表した値(§88.5)
!----------------------------------------------------------------------
subroutine m_precip_makepre(pr, p, g, s, mt, updated)
  type(t_precip), intent(in) :: pr
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_meteo), intent(in) :: mt
  logical, intent(out) :: updated
  real :: prval     ! 降水強度(mm/h)
  real :: f
  integer :: i, j, k

  updated = .false.

  !---- 降水無しの場合は何もしない ----
  if (pr%prtype == 0) return


  !---- 降雨強度時系列から一様分布データを作成 ----
  if (pr%prtype == 1) then
    updated = .true.
    call get_prval(teval_cyc(), prval)   ! 最後の更新の時刻での降水強度を計算
    f = 1. / 1000. / 3600. * pr%runoff_rate   ! 単位を(mm/h)から(m/s)に換算し、流出率を掛ける
    !$omp parallel do &
    !$omp   default(none) shared(dcp, g, s, prval, f)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
        s%pre(i,j) = prval * f                  ! (m/s)
        s%prh(i,j) = s%pre(i,j) * 3600 * 1000    ! (mm/h)
      end do
    end do
    !$omp end parallel do
  !---- 時系列倍率から分布データを作成 ----
  else if (pr%prtype == 2) then
    updated = .true.
    call get_prval(teval_cyc(), prval)   ! 最後の更新の時刻での倍率を計算
    !f = 1. / 1000. / 3600. / 24.   ! 単位を(mm/day)から(m/s)に換算
    f = 1. / 1000. / pr%dt_mapunit * pr%runoff_rate   ! 単位を(m/s)に換算し、流出率を掛ける
    !$omp parallel do &
    !$omp   default(none) shared(dcp, g, s, pr, prval, f)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
        s%pre(i,j) = pr%prmap(i,j) * prval * f  ! (m/s)
        s%prh(i,j) = s%pre(i,j) * 3600 * 1000    ! (mm/h)
      end do
    end do
    !$omp end parallel do
  !---- 降雨分布ファイルから作成 ----
  else if (pr%prtype == 3) then
    ! 分布境界ステップで次のフレームへ。restore 直後の初回呼び出し
    ! (s%it = s%it0 > 0)は境界ステップでなくても現在時刻を含む
    ! フレームを読み直す(中断なしランと同じ分布で継続する条件。§7)
    ! 雨を置くのは prtype = 1・2 と同じく領域内の陸のセル(担当帯 js..je)だけで、
    ! 海(sw > 0)・領域外(x <= 0)・ハロは 0(§200.2)
    if (mod(s%it, pr%idt_maplist) == 0 .or. (s%it0 > 0 .and. s%it == s%it0)) then
      updated = .true.
      s%pre(:,:) = 0.0
      s%prh(:,:) = 0.0
      k = s%it / pr%idt_maplist + 1
      if (k <= size(pr%maplist)) then
        call read_frame(pr, p, g, s, k)
      else if (k == size(pr%maplist) + 1 .or. s%it == s%it0) then
        ! リストの後は雨 0(切り替わったときと、リストの後から再開したときに 1 回表示する)
        call par_info("precip: the precipitation map list ("//itoa(size(pr%maplist))// &
                      " frames) has ended; rainfall is 0 from here")
      end if
    end if
  end if

  ! ---- 降水の標高勾配(f_prec_lapse。§45)----
  !   標高は氷河有効時は氷面 z+hi(涵養は氷面の標高で決まる)。
  !   書き手は自帯 js..je のみ(pre のハロは全経路で従来から未使用)
  if (updated .and. mt%plapse) then
    !$omp parallel do private(i, j, f) &
    !$omp   default(none) shared(dcp, g, s, mt)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
        if (allocated(s%hi)) then
          f = meteo_prec_factor(mt, s%z(i,j) + s%hi(i,j))
        else
          f = meteo_prec_factor(mt, s%z(i,j))
        end if
        s%pre(i,j) = s%pre(i,j) * f
        s%prh(i,j) = s%prh(i,j) * f
      end do
    end do
    !$omp end parallel do
  end if

contains
 !----------------------------------------------------
 ! 系列参照の評価時刻。prtype = 1・2 の雨は idt_prupdate ステップごとに作り直して次の
 ! 更新まで保つので、評価するのは最後の更新のステップ it - mod(it, idt_prupdate) の
 ! 時刻(再開の直後の初回呼び出しが更新の境でなくても、中断なしの計算と同じ値になる。
 ! 更新の境では s%t と同じ式 = 従来とビット同一。§200.2)。
 ! 周期強制 t_cycle 指定時は mod で折り返す(§32.4)
 function teval_cyc() result(tv)
  real :: tv
  tv = p%t0 + p%dt * (s%it - mod(s%it, pr%idt_prupdate))
  if (p%t_cycle > 0.0) tv = mod(max(tv, 0.0), p%t_cycle)
 end function
 !----------------------------------------------------
 ! 時刻tでの降水強度または倍率を計算。点の間は線形補間し、最初の時刻までは最初の値、
 ! 最後の時刻からは最後の値(最後の時刻ちょうども。同じ時刻の点が続けば後ろの値。§200.2)
 subroutine get_prval(t, val)
  real, intent(in) :: t
  real, intent(out) :: val
  real :: t0, t1, pre0, pre1
  integer :: k
  if (t <= pr%prval(1,1)) then
    val = pr%prval(2,1)
  else if (t >= pr%prval(1,pr%npr)) then
    val = pr%prval(2,pr%npr)
  else
    val = pr%prval(2,pr%npr)        ! t が最後の時刻ちょうど(下の区間に入らない)は最後の値(interp_series と同じ)
    do k = 2, pr%npr
      t1 = pr%prval(1,k)
      if (t < t1) then
        t0 = pr%prval(1,k-1)
        pre0 = pr%prval(2,k-1)
        pre1 = pr%prval(2,k)
        val = pre0 + (t - t0) / (t1 - t0) * (pre1 - pre0)
        exit
      end if
    end do
  end if
 end subroutine
 !----------------------------------------------------
end subroutine

!----------------------------------------------------------------------
! 降水構造体を破棄
!----------------------------------------------------------------------
subroutine m_precip_dispose(pr)
  type(t_precip), intent(inout) :: pr
  if (allocated(pr%prval)) deallocate(pr%prval)
  if (allocated(pr%prmap)) deallocate(pr%prmap)
  if (allocated(pr%maplist)) deallocate(pr%maplist)
end subroutine


!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

!----------------------------------------------------------------------
! prtype = 3 のフレーム k を読み、担当帯の陸のセルに雨を置く(§200.2)
!   各ランクが自分の担当帯の行だけを窓読みする(全域の一時配列を持たない。§82。
!   形式は f_input_mode の text・bil・GeoTIFF)。陸のセルの NaN は 0 にして数を表示し、
!   負の値(欠損値の取り込み)は止める。海・領域外の値は見ない(欠損値で埋めてよい)。
!   数は担当帯で数えて全ランクで足す(collective。全ランクが同じステップで呼ぶ)
!----------------------------------------------------------------------
subroutine read_frame(pr, p, g, s, k)
  type(t_precip), intent(in) :: pr
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: k
  real, allocatable :: wk(:,:)
  integer :: i, j, nnan, nneg, nbad(2)

  call par_info(" reading precipitation map "//pr%maplist(k)%f)
  nnan = 0
  nneg = 0
  if (dcp%je >= dcp%js) then
    allocate(wk(dcp%ish:dcp%ieh, dcp%js:dcp%je))
    call fileio_read_window(pr%maplist(k)%f, g%nx, g%ny, dcp%ish, dcp%ieh, dcp%js, dcp%je, &
                            wk, p%f_input_mode)                     ! (mm/dt_mapunit)
    !$omp parallel do private(i, j) reduction(+:nnan, nneg) &
    !$omp   default(none) shared(dcp, g, s, pr, wk)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
        if (ieee_is_nan(wk(i,j))) then
          nnan = nnan + 1
        else if (wk(i,j) < 0.0) then
          nneg = nneg + 1
        else
          s%pre(i,j) = wk(i,j) / pr%dt_mapunit / 1000. * pr%runoff_rate   ! (m/s)
          s%prh(i,j) = s%pre(i,j) * 3600 * 1000                           ! (mm/h)
        end if
      end do
    end do
    !$omp end parallel do
  end if
  nbad = [nnan, nneg]
  call par_allreduce_sumi(nbad)
  call check_map_counts(pr%maplist(k)%f, nbad)
end subroutine


!----------------------------------------------------------------------
! 降雨分布(prtype = 2 の fn_prmap・prtype = 3 のフレーム)の陸のセルの NaN と負の値の数を
! 確かめる(全ランクで足した数。collective)。負は止め、NaN は 0 にしたことを表示する
!----------------------------------------------------------------------
subroutine check_map_counts(fname, nbad)
  character(*), intent(in) :: fname
  integer, intent(in) :: nbad(2)      ! (1) NaN、(2) 負の値の陸のセルの数
  if (nbad(2) > 0) then
    call par_stop("precip: "//fname//" has negative values on "//itoa(nbad(2))//" land cell(s);" &
                  //" rainfall must be >= 0 (put missing values only on sea or outside cells)")
  end if
  if (nbad(1) > 0) then
    call par_info("precip: "//fname//": NaN on "//itoa(nbad(1))//" land cell(s), treated as 0")
  end if
end subroutine

end module
