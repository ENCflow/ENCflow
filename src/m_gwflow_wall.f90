module m_gwflow_wall
  ! ========= 薄い止水壁(セルの境に立てる遮水壁。f_gwwall) =========
  ! 地下ダムの止水壁や矢板のように、セルの幅よりずっと薄い遮水壁を、セルとセルの
  ! 境(エッジ)に立てる(developer.md §233。2026-12-25)。壁は帯水層の底から天端
  ! までをふさぎ、天端より下を通る水は壁の抵抗 1/λ を受ける。漏水係数
  ! λ = K_w/t_w (1/s) は壁の透水係数 K_w を壁の厚さ t_w で割った値で、MODFLOW の
  ! HFB の hydraulic characteristic(Hsieh & Freckleton 1993)と同じ量である。
  !
  ! 【式(適用は m_gwflow_lateral の gw_wall_factor)】
  !   壁のあるエッジの Darcy 流量に、次の係数を掛ける:
  !     F = r + (1 − r)·λ/(λ + g)、 g = K_sh/d⊥
  !     r = 上流側のセルの水のうち、天端より上にある厚さの割合(0〜1)。厚さは
  !         両側の帯水層の底の高い方(界面の底)から測る
  !   天端より上の水は壁がないときと同じに流れ、天端より下の水は帯水層と壁の
  !   直列の抵抗を通る。d⊥ は界面の法線方向の格子間隔(軸リンクは中心間距離、
  !   斜めのリンクは中心間距離/√2。河床交換能の漏水係数形 §157 と同じ割り付けで、
  !   正方格子の軸に沿う壁では、界面を横切る全リンクの合計が帯水層 Δ と壁の直列に
  !   なる)。天端の上と下を断面の割合で分け、どちらも水頭差の全部で動かして足す形は、
  !   米須地下ダムの貯水池モデル(Yoshimoto 2013 の式 (23))と同じ考え方(上下の水の
  !   やりとりは考えない)。セルの面に当てはめ、帯水層の抵抗と直列にした形は独自
  !   - 塩水 zone(m_saltwater)には、塩水の層について同じ形の係数を掛ける
  !     (r = 上流側の塩水のうち天端より上にある割合)。海側境界の塩水と淡水にも
  !     それぞれ同じ形で掛ける = 海のセルとの境にも壁を立てられる
  !   - 河床交換能の漏水係数形(f_gwbed = 2)の抵抗が同じエッジに掛かるときは、
  !     g にその係数を掛けて 3 つの直列にする(適用側で処理する)
  !   - 壁は水を貯めない(準定常)。厚さがセルの幅に比べて無視できない遮水体には
  !     使えない。減らす側の作用だけなので、陽解法の安定条件は変わらない
  !
  ! 【壁に沿う流れ(f_gw_opening = 1。§16.6)】
  !   壁に接するセルの斜めのリンクは壁を横切るので、壁で弱まった分だけ壁沿いの
  !   通水能が欠ける。領域の縁・海セルと同じ規則で、欠けた分 (1 − f)(f = λ/(λ + g))
  !   の通過幅のシェアを、同じ界面を通る軸エッジ(自分は壁を横切らないもの)へ
  !   振り替える。壁に平行な一様な流れは、壁がないときと同じになる。静的な量なので、
  !   天端を越える流れがあるときも天端より下の値を使う。天端が両側の帯水層の底の
  !   高い方以下の所(壁がない)は、何も失わないので振り替えない(起動時の底で決める)。
  !   幅の表は層1と塩水 zone だけが使う(層2は壁を持たないので、共有の表 glt%wlo は
  !   変えない)
  !
  ! 【結合】
  !   静的な係数を init で作り、t_state の s%gwwlk(λ。負 = 壁なし)・s%gwwcr(天端の
  !   標高)・s%gwwwl(振り替え込みの通過幅)に置く。形と格納規約はエッジ流量 q と同じ。
  !   利用側は `allocated(s%gwwlk)` で判定する(s%kbleak と同型 = 無効時は配列未確保・
  !   分岐なし・ビット一致)。毎ステップの更新も私有の save/restore もない(壁の有無と
  !   値を変えて再開できる)
  !
  ! 【入力】&list_gwflow_wall(fn_gwflow 内)
  !   fn_gwwall_zone  : 番号の地図(0 以上の整数)。番号の違う 2 つのセルの間の
  !                     すべてのエッジ(斜めを含む)に壁を立てる(水田の区画
  !                     fn_pd_plot と同じ約束)。必須。海どうしのエッジには立てない
  !   gwwall_leak_1d  : 漏水係数 λ (1/day)。0 を許す(= 不透。既定なし)
  !   fn_gwwall_leak  : λ の地図 (1/day)。指定で一律値より優先
  !   gwwall_crest    : 天端の標高 (m)。省略すると、地下水は壁を越えない
  !   fn_gwwall_crest : 天端の標高の地図 (m)。指定で一律値より優先。天端が、両側の
  !                     帯水層の底の高い方以下の所には壁がない(壁の端・隙間は
  !                     これで表す)
  !   λ と天端は、壁を挟む 2 つのセルのうち番号の大きい側のセルの値を使う。1 つの
  !   セルに面する壁の漏れやすさが、そのセルの値だけで決まる
  ! =====================================================================
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state
  use m_gwflow_lateral, only : t_gwlat, t_latlayer
  use m_fileio, only : fileio_read_matrix
  use m_parallel, only : par_info, par_stop, dcp, is_root, par_scatter_cell, par_scatter_cell_i, &
                         par_allreduce_sumi, par_allreduce_maxi, par_allreduce_max
  use m_util, only : itoa, rtoa
  use, intrinsic :: ieee_arithmetic, only : ieee_is_nan
  implicit none
  private
  public :: gwflow_wall_init
  public :: gwflow_wall_dispose
  public :: t_gwwall

  ! モデル私有の設定(実体は切替器 m_gwflow の t_gwflow が持つ)
  type t_gwwall
    logical :: initialized = .false.
  end type

  ! 8近傍の規約(m_gwflow_lateral と同一。k=1..4 が所有成分)
  integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
  integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]
  integer, parameter :: die(1:8) = [ -1,  0,  0, -1,  0, -1,  0,  0]
  integer, parameter :: dje(1:8) = [ -1, -1, -1,  0,  0,  0,  0,  0]

  integer, parameter :: zone_max = 16777215     ! 番号の上限(単精度の実数で正確に読める 2^24 − 1)
  real, parameter :: crest_none = 9999.0        ! 天端の既定 (m)。どの地下水位よりも高い = 越えない

contains


!----------------------------------------------------------------------
! 薄い止水壁の初期化(固有グループを自分で読み、エッジの静的な係数を作る)。
! 側方流の幾何と層1の係数を使うので、gwflow_lateral_init より後に呼ぶ
!----------------------------------------------------------------------
subroutine gwflow_wall_init(gww, glt, lay1, p, g, s)
  type(t_gwwall), intent(inout) :: gww
  type(t_gwlat), intent(in) :: glt
  type(t_latlayer), intent(in) :: lay1
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: un, ios
  character(len=1024) :: fn_gwwall_zone, fn_gwwall_leak, fn_gwwall_crest
  real :: gwwall_leak_1d, gwwall_crest
  integer, allocatable :: zid(:,:)              ! 番号(帯+ハロ)
  real, allocatable :: lkc(:,:), crc(:,:)       ! セルごとの λ (1/s) と天端の標高 (m)(帯+ハロ)
  namelist /list_gwflow_wall/ fn_gwwall_zone, gwwall_leak_1d, fn_gwwall_leak, gwwall_crest, fn_gwwall_crest

  fn_gwwall_zone = ""
  gwwall_leak_1d = -1.0        ! 負 = 未指定(0 は有効な指定 = 不透)
  fn_gwwall_leak = ""
  gwwall_crest = crest_none
  fn_gwwall_crest = ""

  call par_info("reading list_gwflow_wall in " // trim(p%fn_gwflow))
  open(newunit=un, file=trim(p%fn_gwflow), status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("list_gwflow_wall: cannot open " // trim(p%fn_gwflow))
  read(un, nml=list_gwflow_wall, iostat=ios)
  if (ios /= 0) call par_stop("list_gwflow_wall: cannot read namelist")
  close(un)

  if (len_trim(fn_gwwall_zone) == 0) then
    call par_stop("list_gwflow_wall: fn_gwwall_zone is required (the wall stands between cells with " &
                  // "different numbers)")
  end if
  if (len_trim(fn_gwwall_leak) == 0 .and. .not. gwwall_leak_1d >= 0.0) then
    call par_stop("list_gwflow_wall: set gwwall_leak_1d >= 0 (leakance 1/day = wall conductivity / " &
                  // "thickness; 0 = impervious) or fn_gwwall_leak")
  end if

  allocate(zid(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)
  allocate(lkc(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = gwwall_leak_1d)
  allocate(crc(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = gwwall_crest)
  call read_maps(p, g, trim(fn_gwwall_zone), trim(fn_gwwall_leak), trim(fn_gwwall_crest), zid, lkc, crc)
  lkc(:,:) = lkc(:,:) / 86400.0                 ! 1/day -> 1/s

  call build_edges(g, s, zid, lkc, crc)
  if (allocated(glt%wlo)) call build_widths(glt, lay1, g, s, zid, lkc, crc)
  call report(g, s, lay1)

  gww%initialized = .true.
end subroutine


!----------------------------------------------------------------------
! 番号・漏水係数・天端の地図を rank0 が全域で読み、検査して帯+ハロへ配る(方式2)。
! 省略した地図は一律値のまま。検査の結論は全ランクで同じにして par_stop で止める
!----------------------------------------------------------------------
subroutine read_maps(p, g, fn_zone, fn_leak, fn_crest, zid, lkc, crc)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: fn_zone, fn_leak, fn_crest
  integer, intent(inout) :: zid(dcp%ish:, dcp%jsh:)
  real, intent(inout) :: lkc(dcp%ish:, dcp%jsh:)
  real, intent(inout) :: crc(dcp%ish:, dcp%jsh:)
  real, allocatable :: wz(:,:), wl(:,:), wc(:,:)
  integer, allocatable :: iz(:,:)
  real :: dum(1,1)
  integer :: idum(1,1)
  integer :: i, j, ierr, ie, je
  character(len=256) :: msg

  ierr = 0
  ie = 0
  je = 0
  if (is_root) then
    allocate(wz(1:g%nx, 1:g%ny), source = 0.0)
    allocate(iz(1:g%nx, 1:g%ny), source = 0)
    call read_one(p, g, fn_zone, wz)
    if (len(fn_leak) > 0) then
      allocate(wl(1:g%nx, 1:g%ny), source = 0.0)
      call read_one(p, g, fn_leak, wl)
    end if
    if (len(fn_crest) > 0) then
      allocate(wc(1:g%nx, 1:g%ny), source = 0.0)
      call read_one(p, g, fn_crest, wc)
    end if
    ! 番号は計算するセルのすべてで 0 以上の整数(海のセルも。NoData のまま残すと、そこに壁が立つ)
    outer: do j = 1, g%ny
      do i = 1, g%nx
        if (g%x(i,j) <= 0) cycle
        if (.not. (wz(i,j) >= 0.0 .and. wz(i,j) <= real(zone_max))) ierr = 1
        if (ierr == 0) then
          if (abs(wz(i,j) - anint(wz(i,j))) > 1.0e-3) ierr = 1
        end if
        if (ierr > 0) then
          ie = i
          je = j
          exit outer
        end if
        iz(i,j) = nint(wz(i,j))
      end do
    end do outer
    ! 漏水係数と天端は、壁に値を渡すセル(番号の大きい側)だけを調べる
    if (ierr == 0) call check_values(g, iz, wl, wc, ierr, ie, je)
  end if
  call par_allreduce_maxi(ierr)
  call par_allreduce_maxi(ie)
  call par_allreduce_maxi(je)
  if (ierr > 0) then
    select case (ierr)
      case (1)
        msg = "list_gwflow_wall: the number in fn_gwwall_zone must be an integer from 0 to "//itoa(zone_max) &
              // " in every active cell (sea cells included)"
      case (2)
        msg = "list_gwflow_wall: fn_gwwall_leak must be >= 0 in the cells beside the wall (the side with the " &
              // "larger number)"
      case default
        msg = "list_gwflow_wall: fn_gwwall_crest is NaN in a cell beside the wall (the side with the larger number)"
    end select
    call par_stop(trim(msg)//": ("//itoa(ie)//","//itoa(je)//")")
  end if

  if (is_root) then
    call par_scatter_cell_i(iz, zid)
    if (len(fn_leak) > 0) call par_scatter_cell(wl, lkc)
    if (len(fn_crest) > 0) call par_scatter_cell(wc, crc)
  else
    call par_scatter_cell_i(idum, zid)
    if (len(fn_leak) > 0) call par_scatter_cell(dum, lkc)
    if (len(fn_crest) > 0) call par_scatter_cell(dum, crc)
  end if
end subroutine


!----------------------------------------------------------------------
! 全域の実数の地図を 1 枚読む(rank0 だけが呼ぶ)
!----------------------------------------------------------------------
subroutine read_one(p, g, fn, a)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: fn
  real, intent(inout) :: a(1:, 1:)
  character(:), allocatable :: fname
  fname = trim(p%dir_data)//"/"//fn
  call par_info(" reading "//fname)
  call fileio_read_matrix(fname, g%nx, g%ny, a, p%f_input_mode)
end subroutine


!----------------------------------------------------------------------
! 漏水係数と天端の地図の検査(rank0。全域の配列で): 壁に値を渡すセル(番号の大きい側)の
! 漏水係数が 0 以上で、天端が NaN でないか。ほかのセルの値は使わないので調べない
!   (地図を指定していない配列は未確保のまま渡す)
!----------------------------------------------------------------------
subroutine check_values(g, iz, wl, wc, ierr, ie, je)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: iz(1:, 1:)
  real, allocatable, intent(in) :: wl(:,:), wc(:,:)
  integer, intent(inout) :: ierr, ie, je
  integer :: i, j, k, in, jn
  logical :: gives
  do j = 1, g%ny
    do i = 1, g%nx
      if (g%x(i,j) <= 0) cycle
      gives = .false.
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) cycle
        if (g%sw(i,j) > 0 .and. g%sw(in,jn) > 0) cycle
        if (iz(i,j) > iz(in,jn)) gives = .true.
      end do
      if (.not. gives) cycle
      if (allocated(wl)) then
        if (.not. wl(i,j) >= 0.0) ierr = 2
      end if
      if (allocated(wc) .and. ierr == 0) then
        if (ieee_is_nan(wc(i,j))) ierr = 3
      end if
      if (ierr > 0) then
        ie = i
        je = j
        return
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 2 つのセルの間の壁の漏水係数 (1/s)。壁がなければ負を返す
!   (どちらも計算するセルであること。番号の大きい側のセルの値)
!----------------------------------------------------------------------
pure real function edge_leak(g, zid, lkc, i1, j1, i2, j2)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: zid(dcp%ish:, dcp%jsh:)
  real, intent(in) :: lkc(dcp%ish:, dcp%jsh:)
  integer, intent(in) :: i1, j1, i2, j2
  edge_leak = -1.0
  if (g%sw(i1,j1) > 0 .and. g%sw(i2,j2) > 0) return      ! 海どうし
  if (zid(i1,j1) > zid(i2,j2)) then
    edge_leak = lkc(i1,j1)
  else if (zid(i1,j1) < zid(i2,j2)) then
    edge_leak = lkc(i2,j2)
  end if
end function


!----------------------------------------------------------------------
! エッジの静的な係数 s%gwwlk(λ。負 = 壁なし)と s%gwwcr(天端の標高)を作る。
! 書き手の範囲(ハロ行 je+1 まで)と格納規約は lateral_core のループ1と同じ
!----------------------------------------------------------------------
subroutine build_edges(g, s, zid, lkc, crc)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: zid(dcp%ish:, dcp%jsh:)
  real, intent(in) :: lkc(dcp%ish:, dcp%jsh:)
  real, intent(in) :: crc(dcp%ish:, dcp%jsh:)
  integer :: i, j, k, in, jn
  real :: lk

  allocate(s%gwwlk(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = -1.0)
  allocate(s%gwwcr(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = crest_none)
  do j = dcp%js, min(dcp%je + 1, dcp%jeh)
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) cycle
        lk = edge_leak(g, zid, lkc, i, j, in, jn)
        if (lk < 0.0) cycle
        s%gwwlk(k, i+die(k), j+dje(k)) = lk
        if (zid(i,j) > zid(in,jn)) then
          s%gwwcr(k, i+die(k), j+dje(k)) = crc(i,j)
        else
          s%gwwcr(k, i+die(k), j+dje(k)) = crc(in,jn)
        end if
      end do
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 壁を横切る斜めのリンクが失う通過幅を、同じ界面を通る軸エッジへ振り替えた幅の表
! s%gwwwl を作る(f_gw_opening = 1。ヘッダ【壁に沿う流れ】)。領域の縁・海セルの分は
! 共有の表 glt%wlo に入っているので、それに壁の分を足す。自分が壁を横切る軸エッジは
! 振り替えない(壁を横切る全リンクの合計が、もう帯水層と壁の直列になっている)
!----------------------------------------------------------------------
subroutine build_widths(glt, lay1, g, s, zid, lkc, crc)
  type(t_gwlat), intent(in) :: glt
  type(t_latlayer), intent(in) :: lay1
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: zid(dcp%ish:, dcp%jsh:)
  real, intent(in) :: lkc(dcp%ish:, dcp%jsh:)
  real, intent(in) :: crc(dcp%ish:, dcp%jsh:)
  integer :: i, j, in, jn
  real :: gdg, nb

  allocate(s%gwwwl(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = glt%wlo)
  gdg = lay1%ksh * glt%rdr(1) * sqrt(2.0)          ! 斜めのリンクの K_sh/d⊥
  do j = dcp%js, min(dcp%je + 1, dcp%jeh)
    do i = g%wx(1,j), g%wx(2,j)
      if (blocked(i, j)) cycle
      ! 北の軸エッジ(成分 2。c → (i, j−1)): 界面を横切る斜めは c の北西・北東と n の南西・南東
      in = i
      jn = j - 1
      if (.not. blocked(in, jn)) then
        if (edge_leak(g, zid, lkc, i, j, in, jn) < 0.0) then
          nb = 0.5 * (lost(i, j, i-1, j-1) + lost(i, j, i+1, j-1) &
                    + lost(in, jn, i-1, j) + lost(in, jn, i+1, j))
          if (nb > 0.0) s%gwwwl(2, i, j-1) = s%gwwwl(2, i, j-1) + nb * glt%ldx * g%dx
        end if
      end if
      ! 西の軸エッジ(成分 4。c → (i−1, j)): 界面を横切る斜めは c の北西・南西と n の北東・南東
      in = i - 1
      jn = j
      if (.not. blocked(in, jn)) then
        if (edge_leak(g, zid, lkc, i, j, in, jn) < 0.0) then
          nb = 0.5 * (lost(i, j, i-1, j-1) + lost(i, j, i-1, j+1) &
                    + lost(in, jn, i, j-1) + lost(in, jn, i, j+1))
          if (nb > 0.0) s%gwwwl(4, i-1, j) = s%gwwwl(4, i-1, j) + nb * glt%ldy * g%dy
        end if
      end if
    end do
  end do
contains
  ! 側方流の無流束セル(領域外か海セル)。sw は x > 0 のときだけ読む
  pure logical function blocked(ii, jj)
    integer, intent(in) :: ii, jj
    blocked = .true.
    if (g%x(ii,jj) > 0) blocked = (g%sw(ii,jj) > 0)
  end function
  ! (i1, j1) から斜めの先 (i2, j2) へのリンクが壁で失う割合(壁がなければ 0。領域の縁・
  ! 海セルで塞がれた分は glt%wlo が数えているので 0。天端が界面の底以下の所も壁がない =
  ! gw_wall_factor が 1 を返すので 0)
  pure real function lost(i1, j1, i2, j2)
    integer, intent(in) :: i1, j1, i2, j2
    real :: lk, cr
    lost = 0.0
    if (blocked(i2, j2)) return
    lk = edge_leak(g, zid, lkc, i1, j1, i2, j2)
    if (lk < 0.0) return
    cr = crc(i2, j2)
    if (zid(i1,j1) > zid(i2,j2)) cr = crc(i1, j1)
    if (cr <= max(s%z(i1,j1) - s%sd(i1,j1), s%z(i2,j2) - s%sd(i2,j2))) return
    lost = gdg / (lk + gdg)
  end function
end subroutine


!----------------------------------------------------------------------
! 壁の面の数・延長・漏水係数と天端の範囲を画面へ(軸のエッジだけを数える = セルの面)。
! 番号の境が 1 つもなければ停止する。全ランクが呼ぶこと(集約)
!----------------------------------------------------------------------
subroutine report(g, s, lay1)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_latlayer), intent(in) :: lay1
  integer :: n(4)                 ! 面の数。1: x 向き(長さ Δx)、2: y 向き(Δy)、3: そのうち天端の制限なし、
                                  !   4: 番号の境だが、天端が帯水層の底以下で壁の高さがない
  real :: v(4)                    ! −λ の最小、λ の最大、−天端の最小、天端の最大(壁の高さのある面)
  integer :: i, j, k, in, jn, nw
  real :: lk, cr, zb
  character(len=256) :: msg

  n(:) = 0
  v(:) = -huge(1.0)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      do k = 2, 4, 2
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) cycle
        lk = s%gwwlk(k, i+die(k), j+dje(k))
        if (lk < 0.0) cycle
        cr = s%gwwcr(k, i+die(k), j+dje(k))
        ! 界面の底 = 両側の帯水層の底の高い方(海のセルとの境では陸の側の底)
        zb = -huge(1.0)
        if (g%sw(i,j) <= 0) zb = max(zb, s%z(i,j) - s%sd(i,j))
        if (g%sw(in,jn) <= 0) zb = max(zb, s%z(in,jn) - s%sd(in,jn))
        if (cr <= zb) then
          n(4) = n(4) + 1
          cycle
        end if
        n(k/2) = n(k/2) + 1
        v(1) = max(v(1), -lk)
        v(2) = max(v(2), lk)
        if (cr >= crest_none) then
          n(3) = n(3) + 1
        else
          v(3) = max(v(3), -cr)
          v(4) = max(v(4), cr)
        end if
      end do
    end do
  end do
  call par_allreduce_sumi(n)
  call par_allreduce_max(v)

  nw = n(1) + n(2)
  if (nw + n(4) == 0) then
    call par_stop("list_gwflow_wall: no wall in the domain (fn_gwwall_zone has the same number everywhere)")
  end if
  if (nw > 0) then
    write(msg,'(a,i0,a,f0.1,a)') "gwflow_wall: thin cutoff wall on ", nw, " cell faces (", &
          n(1) * g%dx + n(2) * g%dy, " m along the faces)"
    call par_info(trim(msg))
    write(msg,'(a,es10.3,a,es10.3,a)') "gwflow_wall: leakance = ", -v(1) * 86400.0, " to ", v(2) * 86400.0, " 1/day"
    call par_info(trim(msg))
    if (v(2) > 0.0) then
      ! 壁の抵抗を帯水層の長さに直した値 K_sh/λ(大きいほどよく遮る。最も漏れやすい面の値)
      write(msg,'(a,es10.3,a)') "gwflow_wall: the leakiest face resists the flow like ", lay1%ksh / v(2), " m of aquifer"
      call par_info(trim(msg))
    end if
  end if
  if (nw > n(3)) then
    call par_info("gwflow_wall: crest elevation = " // rtoa(-v(3)) // " to " // rtoa(v(4)) // " m on " &
                  // itoa(nw - n(3)) // " faces")
  end if
  if (n(3) > 0) then
    call par_info("gwflow_wall: no crest is given on " // itoa(n(3)) // " faces (the groundwater never passes over them)")
  end if
  if (n(4) > 0) then
    call par_info("gwflow_wall: the crest is at or below the aquifer base on " // itoa(n(4)) &
                  // " faces (no wall there)")
  end if
end subroutine


!----------------------------------------------------------------------
! 破棄(s%gwwlk などの解放は m_state_dispose が行う。私有状態なし)
!----------------------------------------------------------------------
subroutine gwflow_wall_dispose(gww)
  type(t_gwwall), intent(inout) :: gww
  gww%initialized = .false.
end subroutine

end module
