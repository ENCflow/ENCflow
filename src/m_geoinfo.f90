!======================================================================
module m_geoinfo
  use, intrinsic :: iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use list_geoinfo, only : t_list_geoinfo, list_geoinfo_read
  use list_channel, only : t_list_channel, list_channel_read
  use m_fileio, only : fileio_read_matrix, fileio_read_window, e_fmt_bil, e_fmt_gtif
  use m_georef, only : t_georef, georef_hdr_name, georef_read_hdr, georef_est_cellsize_m
  use m_geotiff, only : t_gtif_info, gtif_inquire
  use m_util, only : itoa, param_default
  use m_parallel, only : par_info, par_stop, par_abort, dcp, is_root, nproc, &
                       par_scatter_win, &
                       par_bcast_cell, par_bcast_cell_i
  implicit none
  private

  public :: t_geoinfo
  public :: t_veglayer
  public :: zbank_none, zbank_min
  public :: m_geoinfo_init
  public :: m_geoinfo_row_ncells
  public :: m_geoinfo_local_xy
  public :: m_geoinfo_scatter_coeffs
  public :: m_geoinfo_band_shrink
  public :: m_geoinfo_require_sd
  public :: m_geoinfo_dispose


  ! 樹木・樹林の抵抗(植生の抗力。fn_vegdrag1〜3。§188)の 1 層。ラスタは係数と同じ扱い
  ! (rank0 が窓形で読み、m_geoinfo_scatter_coeffs で帯+ハロへ配布する。方式2)
  type t_veglayer
    real, allocatable :: cda(:,:)                     ! 抵抗の密度 C_D·a (1/m)
    real, allocatable :: top(:,:)                     ! 上端の地面からの高さ (m)。最も上の層で
                                                      !   fn_vegtop を省いたときは確保しない(無限に高い)
  end type

  type t_geoinfo
    integer :: nx                                     ! x方向セル数
    integer :: ny                                     ! y方向セル数
    real :: dx
    real :: dy
    real :: dr
    real :: lx
    real :: ly
    real :: min_gv                                    ! 家屋の空隙率の最小値
    real :: min_bb                                    ! 家屋の平均サイズの最小値
    type(t_georef) :: gr                              ! 地理座標参照(hdr 由来。未管理なら active=.false.)
    real, allocatable :: z(:,:)                       ! 標高(m)
    real, allocatable :: rn(:,:)                      ! 粗度係数
    real, allocatable :: gv(:,:)                      ! 家屋の空隙率(入力。初期化ゾーンまで。
                                                      ! 時間ループの正本は s%gv。§63)
    real, allocatable :: bb(:,:)                      ! 家屋の平均寸法
    real, allocatable :: lm(:,:)                      ! 有効慣性係数(入力。同上。正本は s%lm)
    real, allocatable :: rscap(:,:)                   ! ため池の限界貯留高(m)
    real, allocatable :: sd(:,:)                      ! 土層厚(m)。gwflow が必要とする
                                                      ! ときだけ確保(m_geoinfo_require_sd)
    real :: sd0 = 0.0                                 ! 土層厚固定値(f_sdtype=0 用)
    real :: sy0 = 0.0                                 ! 有効間隙率 n_e(= 比湧水量。均一スカラー)
    logical :: sd_dist = .false.                      ! 土層厚の分布指定が有効(f_sdtype=1
                                                      ! かつ fn_gwflow 指定。全ランク同値)
    real, allocatable :: zbank(:,:)                   ! 堤防天端の絶対標高(m)。河道セルのみ有効、
                                                      ! 堤防なしは zbank_none(bank_active のときだけ確保)
    real, allocatable :: zswall(:,:)                  ! 海岸堤防天端の絶対標高(m)。陸側(保護側)セル
                                                      ! のみ有効、なしは zbank_none(swall_active の
                                                      ! ときだけ確保。§17.1)
    integer, allocatable :: ssw(:,:)                  ! 海側マスク(1=海側。fn_seaside ∪ sw>0。
                                                      ! swall_active のときだけ確保。壁エッジの向き付け)
    logical :: swall_active = .false.                 ! 海岸堤防の有効(setup_seawall が設定)
    integer :: f_swall_mode = 0                       ! 海岸堤防の水理モード(swflow が転記して使う)
    logical :: bank_active = .false.                  ! 堤防天端が有効(fn_channel の fn_bank / bank0 /
                                                      ! fn_width 指定。全ランク同値)
    real, allocatable :: wrw(:,:)                     ! 河道幅(m)。河道セルのみ有効、0 以下は
                                                      ! 幅情報なし=解像扱い(width_active のときだけ確保)
    real, allocatable :: drw(:,:)                     ! 河道の掘り込み深さ分布 (m。断面形一般化 σ の
                                                      ! 遷移深さ候補。§26。ゾーン2=全域→帯)
    logical :: drw_active = .false.                   ! 掘り込み深さ保持の有無
    logical :: width_active = .false.                 ! サブグリッド河道幅が有効(fn_channel の
                                                      ! fn_width 指定。全ランク同値)
    logical :: gv_active = .false.                    ! 家屋の空隙率分布 fn_gv が与えられた(namelist
                                                      ! 由来 = 全ランク同値。実効面積率 A0000 の出力判定)
    ! ---- 樹木・樹林の抵抗(§188)。層の数と式は namelist 由来 = 全ランク同値 ----
    integer :: nveg = 0                               ! 層の数(0 = 無効。fn_vegdrag1 を与えると 1 以上)
    integer :: nvegtop = 0                            ! 上端を与えた層の数(nveg か nveg − 1)
    integer :: f_vegsub = 1                           ! 全層が水没したときの式(1: Baptist ら 2007、
                                                      !   0: 樹高までの抗力)
    type(t_veglayer), allocatable :: veg(:)           ! 層 1..nveg(無効のときは確保しない)
    integer, allocatable :: x(:,:)                    ! 対象領域判別マスク
    integer, allocatable :: sw(:,:)                   ! 海域マスク
    integer, allocatable :: rw(:,:)                   ! 河道マスク
    integer, allocatable :: wx(:,:)                   ! 行ごとの計算対象範囲
    integer :: n_valcells = 0                         ! 計算対象セル数(海域除く)
    integer :: wy(1:2)                                ! 行の計算対象範囲
    integer :: wxg(1:2)                               ! 列の全域窓(窓の行の wx の最小・最大。確保範囲 ish/ieh の元)
    integer :: iwh(1:2)                               ! 窓形配列の確保範囲 i = 列窓±ハロ(全域端でクリップ。
                                                      !   dcp%ish/ieh と同値。z・係数・ts の全域添字の窓形。§82)
    integer :: jwh(1:2)                               ! 窓形配列の確保範囲 j = 行窓±ハロ(全ランク同一。
                                                      !   各ランクの帯+ハロ jsh..jeh を含む)
    logical :: initialized = .false.
  end type


  ! 堤防天端の番兵値(setup_bank が設定)と有効判定しきい値。
  ! 「zbank > zbank_min なら堤防あり」で判定する(番兵との等値比較を避ける)
  real, parameter :: zbank_none = -1.0e30
  real, parameter :: zbank_min = -1.0e29

  ! user_geoinfo submodule の入口(個々のルーチンへの分岐と識別名簿は
  ! submodule 側に閉じる。ルーチンの追加は user_geoinfo.f90 だけで完結する)
  interface
    module function user_geoinfo_defined(name) result(res)
      character(len=*), intent(in) :: name
      logical :: res
    end function
    module function user_geoinfo_names() result(names)
      character(len=:), allocatable :: names
    end function
    module subroutine user_geoinfo_run(p, g, name)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(inout) :: g
      character(len=*), intent(in) :: name
    end subroutine
  end interface

contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! 地理情報構造体を初期化する
!----------------------------------------------------------------------
subroutine m_geoinfo_init(g, p)
  type(t_sysparam), intent(inout) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(out) :: g             ! 地理情報構造体
  type(t_list_geoinfo) :: list                     ! パラメータファイル中の変数
  type(t_list_channel) :: chlist                   ! 河道条件ファイル中の変数

  call list_geoinfo_read(p, list)
  ! 河道条件(fn_channel)は堤防天端の構築(setup_bank)が使う。
  ! 未指定なら型のデフォルト値(すべて無効)のまま
  if (len_trim(p%fn_channel) > 0) call list_channel_read(p, chlist)
  call set_params(p, g, list)
  if (dcp%nwrap > 0) call check_periodic(g, list)
  call set_veg_params(g, list)

  ! マスク類(x, sw, rw)は全ランクが全域(int)を構築する(窓を決めるのに
  ! 全域が要る。ゾーン2の冗長処理もこれを全域添字で読む)。
  ! 実数ラスタは「マスク類 → 窓確定 → 窓形で確保し窓だけ読む」の順(§82):
  ! z は全ランクが窓形 (iwh, jwh) = 窓±ハロ、物性係数(rn, gv, bb, lm, rscap)は
  ! 方式2で rank0 のみが窓形を構築し、par_decomp_init 後に
  ! m_geoinfo_scatter_coeffs で各ランクの帯+ハロへ配布する
  call allocate_masks(g)
  call read_sw(p, g, list)     ! read_maskよりも先に実行する
  call read_mask(p, g, list)
  call calc_wxy(p, g)          ! 窓の確定(マスクから)
  if (g%wy(1) > g%wy(2)) call par_stop("geoinfo: no valid cell in the entire domain")
  if (dcp%nwrap > 0 .and. (g%wy(1) > 1 .or. g%wy(2) < g%ny)) then
    call par_stop("geoinfo: the periodic boundary needs cells inside the domain mask in the rows at both ends of the grid")
  end if
  call allocate_window(g)
  call read_z(p, g, list)
  call read_rw(p, g, list)
  if (is_root) then
    call read_rn(p, g, list)
    call read_gvbb(p, g, list)
    call read_rscap(p, g, list)
    if (g%sd_dist) call read_sd(p, g, list)
    if (g%nveg > 0) call read_veg(p, g, list)
  end if
  ! 空隙率分布の有無は全ランクで同じ値にする(output_areafactor の collective
  ! 判定に使う。read_gvbb は rank0 だけが呼ぶので、その中で立てた値は rank0
  ! にしか残らず、np>=2 の初期出力で rank0 だけが gather に入って deadlock
  ! した。2026-10-17 の実バグ。§5)
  g%gv_active = len_trim(list%fn_gv) > 0
  call adjust_rw(p, g, list)

  ! user フック: 名前の検証は全ランク(par_stop は collective)。実行は
  ! 係数を含む全配列を持つ rank0 のみ。契約は「全域添字で、配列の確保範囲
  ! (窓形)の中に書く」(docs/users_guide/user_routines.md。§82)。
  ! 指定は f_user_routine(識別名。trim 後完全一致)。
  ! 個々のルーチンへの分岐は user_geoinfo submodule 内。
  ! フックが地形・マスク類を変更した可能性があるため、実行後に rank0 から
  ! 再配布し(フック無指定なら通信なし)、マスクが変わっていれば窓を
  ! 取り直す(窓が広がる変更 = 読んでいない範囲が有効になる変更は停止)。
  ! 注意: フック内から par_stop を呼んではならない(rank0 のみで実行される
  ! ため collective が成立しない。エラーは par_abort を使うこと)
  if (len_trim(list%f_user_routine) > 0) then
    if (.not. user_geoinfo_defined(list%f_user_routine)) then
      call par_stop("list_geoinfo: undefined f_user_routine: "//trim(list%f_user_routine)// &
                    " (defined: "//user_geoinfo_names()//")")
    end if
    if (is_root) call user_geoinfo_run(p, g, list%f_user_routine)
    call par_bcast_cell(g%z)
    call par_bcast_cell_i(g%x)
    call par_bcast_cell_i(g%sw)
    call par_bcast_cell_i(g%rw)
    call refit_window(p, g, list)
  end if


  ! 堤防天端(セルごとの絶対標高)を構築する(検証は全ランク、構築は
  ! rank0 のみ=方式2で scatter_coeffs が帯配布)。掘り込み後の z と
  ! user フックによる地形・マスク変更を反映するため、この位置で行う
  call setup_bank(p, g, list, chlist)
  call setup_seawall(p, g, list)

  ! サブグリッド河道幅を読み込む(検証は全ランク、読み込みは rank0 のみ
  ! =方式2で scatter_coeffs が帯配布)
  call setup_width(p, g, list, chlist)

  ! GeoTIFF 出力には座標参照が必須(geotiff_plan.md §10 条件1)。
  ! 位置の分からない tif を黙って書かず、ここで止める
  if (iand(p%f_output_mode, e_fmt_gtif) /= 0 .and. .not. g%gr%active) then
    call par_stop("list_sysparam: f_output_mode requests GeoTIFF output but georeferencing is" &
                  //" not available (give location info via bil+hdr or GeoTIFF input)")
  end if

  call count_valcells(p, g)

  g%initialized = .true.

end subroutine

!----------------------------------------------------------------------
! 計算対象セル数を数える(海域は除く)
!   sw を全域添字で読むため、係数類の帯配布(scatter_coeffs)より前=
!   m_geoinfo_init 内で実行すること。結果は t_geoinfo が保持し、
!   m_state など後段はコピーして使う(大域値は全ランク同一)。
!   周期境界の写しの行(両端の nwrap 行)は数えない(§272)
!----------------------------------------------------------------------
subroutine count_valcells(p, g)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  integer :: i, j
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  g%n_valcells = 0
  do j = 1 + dcp%nwrap, g%ny - dcp%nwrap
    do i = 1, g%nx
      if (g%x(i,j) > 0 .and. g%sw(i,j) == 0) g%n_valcells = g%n_valcells + 1
    end do
  end do
  if (g%n_valcells <= 0) then
    call par_stop("geoinfo: no valid cell in the entire domain")
  end if
end subroutine


!----------------------------------------------------------------------
! 行ごとの有効セル数を数える(par_decomp_init の行重み用)。
!   カーネルの計算対象と同じ基準(x > 0。海域も x > 0 なら含む)。
!   マスク x を全域添字で読むため、m_geoinfo_init 直後(ゾーン1)で
!   呼ぶこと。全ランクが同一のマスクから同一の値を得るので通信は不要
!----------------------------------------------------------------------
subroutine m_geoinfo_row_ncells(g, rowwork)
  type(t_geoinfo), intent(in) :: g
  integer, intent(out) :: rowwork(:)     ! サイズ ny(行 j の有効セル数)
  integer :: j
  do j = 1, g%ny
    rowwork(j) = count(g%x(1:g%nx, j) > 0)
  end do
end subroutine


!----------------------------------------------------------------------
! 実座標(x 東・y 北が正)を、内部のローカル座標(北西原点・y 南向き, m)に直す(§36)
!   地理参照(hdr/GeoTIFF 由来)があれば絶対座標、なければ領域南西端原点のローカル座標として
!   解釈する(absol = 絶対座標か)。セル番号は floor(xi/dx) + 1・floor(yi/dy) + 1。範囲は呼び出し側で
!   検査する。プローブ・測線(m_record)と漂流物の出発点(m_drifters)が使う
!----------------------------------------------------------------------
subroutine m_geoinfo_local_xy(g, x, y, xi, yi, absol)
  type(t_geoinfo), intent(in) :: g
  real(real64), intent(in) :: x, y            ! 実座標(real64。§36.6)
  real, intent(out) :: xi, yi
  logical, intent(out) :: absol
  if (g%gr%active) then
    ! 絶対座標: 北西隅外縁からセル寸法(経緯度格子では度)で正規化して
    ! 内部座標 (m) へ換算する(投影格子では csx=dx なので恒等)
    absol = .true.
    xi = real((x - g%gr%xul) / g%gr%csx * real(g%dx, real64))
    yi = real((g%gr%yul - y) / g%gr%csy * real(g%dy, real64))
  else
    absol = .false.
    xi = real(x)
    yi = real(real(g%ly, real64) - y)
  end if
end subroutine


!----------------------------------------------------------------------
! 静的配列の帯縮小(確保範囲を ilo:ihi, jlo:jhi に切り詰める)
!   確保範囲が全域(窓 = 全域)のときは自然に何もしない。
!   添字は全域のまま(下限を変えるだけ)。通常境界 (1:nx) の配列にも
!   番兵付き境界 (0:nx+1) の配列にも、呼び出し側が範囲を与えて使う(§80)
!----------------------------------------------------------------------
subroutine shrink_band_r(a, ilo, ihi, jlo, jhi)
  real, allocatable, intent(inout) :: a(:,:)
  integer, intent(in) :: ilo, ihi, jlo, jhi
  real, allocatable :: t(:,:)
  if (lbound(a,1) == ilo .and. ubound(a,1) == ihi .and. &
      lbound(a,2) == jlo .and. ubound(a,2) == jhi) return
  allocate(t(ilo:ihi, jlo:jhi))
  t(:,:) = a(ilo:ihi, jlo:jhi)
  call move_alloc(t, a)
end subroutine


subroutine shrink_band_i(a, ilo, ihi, jlo, jhi)
  integer, allocatable, intent(inout) :: a(:,:)
  integer, intent(in) :: ilo, ihi, jlo, jhi
  integer, allocatable :: t(:,:)
  if (lbound(a,1) == ilo .and. ubound(a,1) == ihi .and. &
      lbound(a,2) == jlo .and. ubound(a,2) == jhi) return
  allocate(t(ilo:ihi, jlo:jhi))
  t(:,:) = a(ilo:ihi, jlo:jhi)
  call move_alloc(t, a)
end subroutine


!----------------------------------------------------------------------
! 物性係数を rank0 の全域配列から各ランクの帯+ハロへ配布する(方式2)。
!   m_main で par_decomp_init の直後に全ランクが揃って呼ぶ(collective)。
!   rank0 は配布後に自身も帯へ縮小し、非 root はここで初めて係数の
!   帯配列を確保する。これ以降、係数類への全域添字アクセスは不可
!   (帯内の大域添字はそのまま有効。旧 shrink_coeffs と同じ規約)。
!   係数を使う全域前処理は m_geoinfo_init 内(=この呼び出しより前)の
!   rank0 実行部に書くこと。
!   注意: マスク類(x, sw, rw。全域)と z(窓形)はここで配布しない。
!   fill_depression(海域 sw・河道 rw を全域窓で参照)など、ゾーン2の
!   冗長処理が使うため band_shrink まで全ランクが保つ(n_valcells の教訓)。
!   行メタデータ wx, wy は微小なので恒久的に全域のまま保持する。
!----------------------------------------------------------------------
subroutine m_geoinfo_scatter_coeffs(g)
  type(t_geoinfo), intent(inout) :: g
  integer :: k
  call scatter_band_r(g%rn)
  call scatter_band_r(g%gv)
  call scatter_band_r(g%bb)
  call scatter_band_r(g%lm)
  call scatter_band_r(g%rscap)
  ! 実行判定 sd_dist / bank_active / width_active は namelist 由来で
  ! 全ランク同一(collective 安全)
  if (g%sd_dist) call scatter_band_r(g%sd)
  if (g%bank_active) call scatter_band_r(g%zbank)
  if (g%swall_active) call scatter_band_r(g%zswall)
  if (g%width_active) call scatter_band_r(g%wrw)
  if (g%drw_active) call scatter_band_r(g%drw)
  ! 樹木・樹林の抵抗(§188。nveg・nvegtop は namelist 由来で全ランク同一)
  do k = 1, g%nveg
    call scatter_band_r(g%veg(k)%cda)
    if (k <= g%nvegtop) call scatter_band_r(g%veg(k)%top)
  end do
end subroutine


!----------------------------------------------------------------------
! 土層厚 sd の帯配列を要求する(sd を必要とする地下水モデルを選んだ
! ときに m_gwflow_init が呼ぶ。scatter_coeffs より後であること)。
!   f_sdtype=1 → scatter_coeffs で配布済みなので何もしない
!   f_sdtype=0 → ここで初めて帯+ハロを確保し固定値 sd0 で埋める
! 一様値でも配列を持つことで、計算カーネルは分布/固定値の区別なく
! 常に sd(i,j) を参照する単一の式になる。gwflow が要求しない限り
! 確保しない、の遅延確保口。通信はなく判定材料は全ランク同一の
! namelist 値のみ(collective 安全)
!----------------------------------------------------------------------
subroutine m_geoinfo_require_sd(g, sd_default)
  type(t_geoinfo), intent(inout) :: g
  real, intent(in), optional :: sd_default   ! 未指定(sd0 = 0)時の既定(呼び出し側の方針)
  if (allocated(g%sd)) return
  if (g%sd0 == 0.0 .and. present(sd_default)) then
    ! 既定の採用と表示(developer.md §64。負値は従来どおり停止)
    g%sd0 = param_default("geoinfo", "sd0", g%sd0, sd_default, " m")
  end if
  if (g%sd0 <= 0.0) then
    call par_stop("list_geoinfo: soil depth is required by gwflow/geomorph/vz " // &
                  "(set sd0 > 0 or f_sdtype=1/fn_sd)")
  end if
  allocate(g%sd(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = g%sd0)
end subroutine


!----------------------------------------------------------------------
! rank0 の全域配列(1:nx, 1:ny)を自ランクの帯+ハロ(jsh:jeh)に
! 置き換える。rank0 は配布してから縮小(move_alloc)、非 root は帯を
! 確保して受信する(非 root の a は未確保で渡されてよい)。
! 逐次・np=1 で確保範囲が全域と一致する場合は何もしない
! (従来の shrink_band と同じ no-op 特性を保つ)
!----------------------------------------------------------------------
subroutine scatter_band_r(a)
  real, allocatable, intent(inout) :: a(:,:)
  real, allocatable :: t(:,:)
  real :: dum(1,1)
  if (nproc == 1) then
    if (lbound(a,1) == dcp%ish .and. ubound(a,1) == dcp%ieh .and. &
        lbound(a,2) == dcp%jsh .and. ubound(a,2) == dcp%jeh) return
  end if
  allocate(t(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh))
  if (is_root) then
    call par_scatter_win(a, t)        ! a は窓形 (iwh, jwh)(§82)
  else
    call par_scatter_win(dum, t)
  end if
  call move_alloc(t, a)
end subroutine


!----------------------------------------------------------------------
! 地形とマスク類を縮小する(全モジュールの初期化完了後、run_main の
! 直前に呼ぶ)。x は番兵境界ごと帯へ、sw / rw / z は通常の帯へ。
! z は 2026-10-16 まで「入力地形の正本」として rank0 だけ全域を保持していたが、
! 時間ループで全域の z を読む処理はなく(初期地形との比較が要るときはその
! 処理が窓を読む)、rank0 の常駐メモリの主因だったので rank0 も帯へ縮める
! (§81。全域出力の旧 output_matrix_full は git 履歴参照)。
! 時間ループでの sw/rw/gv の近傍参照(momentum, rivermouth の ±1)は
! ハロ幅2の帯確保で全て範囲内に収まることを監査済み。
! gv / lm の帯は m_state_init が s%gv / s%lm へ写した後は時間ループで
! 参照されないため、ここで解放する(z と同じ「持ち主の移動」。§63。
! 初期化ゾーンの参照(init_culvert の捕捉帯面積等)はこの呼び出しより前)
!----------------------------------------------------------------------
subroutine m_geoinfo_band_shrink(g)
  type(t_geoinfo), intent(inout) :: g
  if (allocated(g%gv)) deallocate(g%gv)
  if (allocated(g%lm)) deallocate(g%lm)
  ! 列も同じ規則(番兵つきは ish−1..ieh+1、通常は ish..ieh。§80)
  call shrink_band_i(g%x,  dcp%ish - 1, dcp%ieh + 1, dcp%jsh - 1, dcp%jeh + 1)
  ! sw は x と同様に 1 行広く(帯+ハロ 2+1。領域内に収める)持つ: 運動量保存形
  ! 移流の far_ok が行 j − 3 = jsh − 1 の海マスクを見る(§68.35)
  call shrink_band_i(g%sw, max(1, dcp%ish - 1), min(g%nx, dcp%ieh + 1), &
                     max(1, dcp%jsh - 1), min(g%ny, dcp%jeh + 1))
  if (g%swall_active) call shrink_band_i(g%ssw, dcp%ish, dcp%ieh, dcp%jsh, dcp%jeh)
  call shrink_band_i(g%rw, dcp%ish, dcp%ieh, dcp%jsh, dcp%jeh)
  call shrink_band_r(g%z, dcp%ish, dcp%ieh, dcp%jsh, dcp%jeh)
end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine m_geoinfo_dispose(g)
  type(t_geoinfo), intent(inout) :: g
  if (allocated(g%z)) deallocate(g%z)
  if (allocated(g%rn)) deallocate(g%rn)
  if (allocated(g%gv)) deallocate(g%gv)
  if (allocated(g%bb)) deallocate(g%bb)
  if (allocated(g%lm)) deallocate(g%lm)
  if (allocated(g%rscap)) deallocate(g%rscap)
  if (allocated(g%sd)) deallocate(g%sd)
  if (allocated(g%zbank)) deallocate(g%zbank)
  if (allocated(g%zswall)) deallocate(g%zswall)
  if (allocated(g%ssw)) deallocate(g%ssw)
  if (allocated(g%wrw)) deallocate(g%wrw)
  if (allocated(g%drw)) deallocate(g%drw)
  if (allocated(g%veg)) deallocate(g%veg)       ! 層の配列も一緒に解放される
  if (allocated(g%x)) deallocate(g%x)
  if (allocated(g%sw)) deallocate(g%sw)
  if (allocated(g%rw)) deallocate(g%rw)
  if (allocated(g%wx)) deallocate(g%wx)
end subroutine

!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

!----------------------------------------------------------------------
! 周期境界(北と南の辺の組。§272)の前提の検査。両端の dcp%nwrap 行は反対側の行の写しなので、
! その間に少なくとも nwrap 行が要る。user フックは、写しの行をそろえる保証がないので併用しない
!----------------------------------------------------------------------
subroutine check_periodic(g, list)
  type(t_geoinfo), intent(in) :: g
  type(t_list_geoinfo), intent(in) :: list
  if (g%ny < 3 * dcp%nwrap) then
    call par_stop("list_geoinfo: the periodic boundary needs ny >= "//itoa(3 * dcp%nwrap)//" ("// &
                  itoa(dcp%nwrap)//" copied rows at each end and at least as many rows between them): " &
                  //itoa(g%ny))
  end if
  if (len_trim(list%f_user_routine) > 0) then
    call par_stop("list_geoinfo: f_user_routine cannot be combined with the periodic boundary")
  end if
end subroutine


!----------------------------------------------------------------------
! パラメータファイル中の変数を地理情報構造体にセット
!----------------------------------------------------------------------
subroutine set_params(p, g, list)
  type(t_sysparam), intent(inout) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  g%nx = list%nx
  g%ny = list%ny
  g%dx = list%dx
  g%dy = list%dy
  g%lx = list%lx
  g%ly = list%ly

  ! 地理座標参照の取得(bil 入力で地盤高の hdr がある場合のみ)。
  ! nx, ny, dx, dy を補完しうるため resolve_geometry より前に行うこと
  call probe_georef(p, g, list)

  ! 領域指定の判別・補完・検証(dr の計算より前に行うこと)
  call resolve_geometry(g)

  g%dr = sqrt(g%dx**2 + g%dy**2)
  g%min_gv = list%min_gv
  g%min_bb = list%min_bb

  ! 地下水用の土層厚・有効間隙率(所有は geoinfo。2026-08-05 決定。
  ! developer.md §16)。sd_dist の判定材料は全ランク同一の namelist 値のみ
  ! なので、後段の scatter・遅延確保の実行判定に使ってよい(collective 安全)
  ! 粗度の与え方の検証(全ランク同一の namelist 値なので collective 安全)。
  ! f_rntype=2(土地利用から変換)は 2026-08-15 に廃止(developer.md §41。
  ! 粗度は直接与える。変換は前処理で行う)
  if (list%f_rntype == 2) then
    call par_stop("list_geoinfo: f_rntype=2 (roughness from land use) was removed;" &
                  //" give roughness directly via fn_rn (f_rntype=1) or rn0_rw" &
                  //" (see developer.md sec.41)")
  else if (list%f_rntype < 0 .or. list%f_rntype > 1) then
    call par_stop("list_geoinfo: f_rntype must be 0(fixed) or 1(file): "//itoa(list%f_rntype))
  end if

  g%sd0 = list%sd0
  g%sy0 = list%sy0
  if (list%f_sdtype < 0 .or. list%f_sdtype > 1) then
    call par_stop("list_geoinfo: f_sdtype must be 0(fixed) or 1(file): "//itoa(list%f_sdtype))
  end if
  g%sd_dist = (list%f_sdtype == 1)
  if (g%sd_dist .and. len_trim(list%fn_sd) == 0) then
    call par_stop('list_geoinfo: f_sdtype=1 but fn_sd=""')
  end if
  if (g%sd_dist .and. len_trim(p%fn_gwflow) == 0 .and. len_trim(p%fn_geomorph) == 0 &
      .and. len_trim(p%fn_vz) == 0) then
    ! gwflow も geomorph も VZ も無効なら土層厚は読み込みも確保もしない(メモリを
    ! 使わない)。geomorph は土砂プロセスの可動層として sd の分布を使う
    ! (以前は gwflow だけで判定しており、geomorph 単独 + fn_sd が黙って
    ! 読み飛ばされ require_sd で停止する実バグ。§28.12)。VZ は区画の
    ! 読み出し深さとして使う(§87)
    call par_info("list_geoinfo: f_sdtype=1 but none of fn_gwflow, fn_geomorph, fn_vz is set;" &
                  // " skipping soil depth")
    g%sd_dist = .false.
  end if

end subroutine


!----------------------------------------------------------------------
! 地理座標参照の探索・読み込み(docs/geotiff_plan.md §10)
!   対象は地盤高ファイル(f_ztype=1 かつ fn_z 指定)のみ。
!   - bil 入力: fn_z と同じ場所に .hdr があれば読む。無ければ何もしない
!     (従来どおり namelist の nx, ny 等が必須のまま)。
!   - GeoTIFF 入力: fn_z のタグから取得する。位置情報タグの無い TIFF は
!     座標未管理として扱う(nx, ny の検査だけは自己記述性を使って行う)。
!   取得できた場合:
!   - nx, ny, dx, dy の未指定分をファイルの値で補完する。
!   - namelist にも指定がある場合は無言でどちらかを優先せず整合を検査し、
!     矛盾なら par_stop(resolve_geometry の過剰指定と同じ流儀)。
!     一致する場合は namelist の値を保持する(既存設定に hdr を後付け
!     しても計算がビット同値に保たれる)。
!   - 経緯度格子は dx, dy 必須+概算検査(check_geog_cellsize)。
!   - CRS(epsg): hdr には無いので namelist 由来。GeoTIFF は CRS を持つ
!     ので、namelist が未指定(0)ならファイルの値を採用し、両方あれば
!     一致を検査する。
!   全ランクが同一のファイルを冗長に読む(他の入力ファイル読みと同じ方式)
!----------------------------------------------------------------------
subroutine probe_georef(p, g, list)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  real, parameter :: rtol = 1.0e-6   ! dx, dy の整合判定の相対許容差
  character(:), allocatable :: fname, fname_hdr
  type(t_gtif_info) :: tinfo
  integer :: ncols, nrows, stat
  character(len=512) :: msg
  logical :: ex

  g%gr%epsg = list%epsg

  if (list%f_ztype /= 1) return
  if (len_trim(list%fn_z) == 0) return
  fname = trim(p%dir_data) // "/" // trim(list%fn_z)

  if (p%f_input_mode == e_fmt_bil) then
    fname_hdr = georef_hdr_name(fname)
    inquire(file=fname_hdr, exist=ex)
    if (.not. ex) return
    call par_info(" reading "//fname_hdr)
    call georef_read_hdr(fname_hdr, g%gr, ncols, nrows)

  else if (p%f_input_mode == e_fmt_gtif) then
    call gtif_inquire(fname, tinfo, stat, msg)
    if (stat /= 0) call par_stop("geoinfo: failed to probe GeoTIFF: "//trim(msg))
    ncols = tinfo%nx
    nrows = tinfo%ny
    if (tinfo%has_georef) then
      g%gr%active = .true.
      g%gr%xul = tinfo%xul
      g%gr%yul = tinfo%yul
      g%gr%csx = tinfo%csx
      g%gr%csy = tinfo%csy
      g%gr%is_geog = tinfo%is_geog
      g%gr%has_nodata = tinfo%has_nodata
      g%gr%nodata = tinfo%nodata
      if (tinfo%epsg /= 0) then
        if (list%epsg == 0) then
          g%gr%epsg = tinfo%epsg
        else if (list%epsg /= tinfo%epsg) then
          call par_stop("list_geoinfo: epsg("//itoa(list%epsg)//") does not match the GeoTIFF CRS(" &
                        //itoa(tinfo%epsg)//")")
        end if
      end if
    end if

  else
    return
  end if

  ! nx, ny: 未指定なら補完、指定済みなら一致検査
  ! (GeoTIFF は位置情報タグが無くても格子数は自己記述なのでここは通る)
  if (g%nx <= 0) then
    g%nx = ncols
  else if (g%nx /= ncols) then
    call par_stop("list_geoinfo: nx("//itoa(g%nx)//") does not match the grid size in the file(" &
                  //itoa(ncols)//")")
  end if
  if (g%ny <= 0) then
    g%ny = nrows
  else if (g%ny /= nrows) then
    call par_stop("list_geoinfo: ny("//itoa(g%ny)//") does not match the grid size in the file(" &
                  //itoa(nrows)//")")
  end if

  ! dx, dy はファイルから座標参照が取れた場合のみ扱える
  if (.not. g%gr%active) return

  if (.not. g%gr%is_geog) then
    ! 投影座標系(メートル)の格子: セル寸法をそのまま dx, dy に使える。
    ! 未指定なら補完、指定済みなら整合検査(相対許容差 rtol)
    if (g%dx <= 0.0) then
      g%dx = real(g%gr%csx)
    else if (abs(g%dx - g%gr%csx) > rtol * g%gr%csx) then
      call par_stop("list_geoinfo: dx conflicts with the cell size in the file;" &
                    //" specify only one of them")
    end if
    if (g%dy <= 0.0) then
      g%dy = real(g%gr%csy)
    else if (abs(g%dy - g%gr%csy) > rtol * g%gr%csy) then
      call par_stop("list_geoinfo: dy conflicts with the cell size in the file;" &
                    //" specify only one of them")
    end if
  else
    ! 経緯度(度単位)の格子: セル寸法は度なので dx, dy(m)には使えない
    call check_geog_cellsize(g)

    ! 経緯度格子で CRS が決まらない場合は WGS84 を仮定する(表示して仮定。
    ! dx, dy の概算検査が既に WGS84 の弧長式なので設計として一貫する。
    ! 日本域の JGD2000/JGD2011 との差は cm 級で表示用途には実害がない)。
    ! 正確な系を記録したいときは namelist の epsg で指定する(そちらが優先)
    if (g%gr%epsg == 0) then
      g%gr%epsg = 4326
      call par_info(" georef: assuming WGS84 (EPSG:4326) since CRS is unspecified" &
                    //" (set epsg in the namelist for the exact CRS)")
    end if
  end if

end subroutine


!----------------------------------------------------------------------
! 経緯度グリッドのセル寸法検査(docs/geotiff_plan.md §10)
!   国土数値情報・基盤地図情報由来の経緯度格子を「dx=dy=100m, 250m」等の
!   慣習的近似で使う運用を想定する。namelist の dx, dy(m)を必須とし、
!   経緯度からの概算メートル寸法と両方を表示したうえで、相対差が
!   rtol_geog を超える場合は格子の取り違えとみなして停止する
!   (慣習的近似の差は日本周辺で高々 20% 程度、格子の取り違えは倍半分)
!----------------------------------------------------------------------
subroutine check_geog_cellsize(g)
  type(t_geoinfo), intent(inout) :: g
  real, parameter :: rtol_geog = 0.3   ! 停止判定の相対許容差
  real(real64) :: dxm, dym
  character(len=256) :: msg

  if (g%dx <= 0.0 .or. g%dy <= 0.0) then
    call par_stop("list_geoinfo: dx and dy (m) must be given explicitly for a " &
                  //"geographic (lat/lon) grid (hdr in degrees)")
  end if
  call georef_est_cellsize_m(g%gr, g%ny, dxm, dym)
  write(msg, '(a,f0.2,a,f0.2)') &
    " georef: geographic (lat/lon) grid, namelist dx, dy (m) = ", g%dx, ", ", g%dy
  call par_info(trim(msg))
  write(msg, '(a,f0.2,a,f0.2)') &
    " georef: estimated from lat/lon  dx, dy (m) = ", dxm, ", ", dym
  call par_info(trim(msg))
  if (abs(g%dx - dxm) > rtol_geog * dxm .or. &
      abs(g%dy - dym) > rtol_geog * dym) then
    call par_stop("list_geoinfo: dx, dy differ too much from the lat/lon estimate" &
                  //" (shown above); check the grid against the cell size")
  end if

end subroutine


!----------------------------------------------------------------------
! 領域指定の判別・補完・検証(幾何の正本はここで確定する)
!   指定方法A: lx, ly と nx, ny を与える → dx, dy を導出
!   指定方法B: dx, dy と nx, ny を与える → lx, ly を導出
!   過剰指定(lx と dx の両方あり): 整合を検査し、矛盾なら par_stop
!   未指定は 0 が番兵(list_geoinfo は生の値を運ぶだけ)
!   注意: 導出式(lx/nx, nx*dx)の式形を変えないこと。既存 reference との
!         ビット同値の条件になっている(developer.md §12)
!----------------------------------------------------------------------
subroutine resolve_geometry(g)
  type(t_geoinfo), intent(inout) :: g
  real, parameter :: rtol = 1.0e-6   ! 過剰指定の整合判定の相対許容差

  ! セル数はどちらの指定方法でも必須
  if (g%nx <= 0) call par_stop("list_geoinfo: nx is missing or invalid")
  if (g%ny <= 0) call par_stop("list_geoinfo: ny is missing or invalid")

  ! x 方向
  if (g%dx <= 0.0) then
    if (g%lx <= 0.0) then
      call par_stop("list_geoinfo: specify dx or lx")
    end if
    g%dx = g%lx / g%nx                     ! 指定方法A
  else if (g%lx <= 0.0) then
    g%lx = g%nx * g%dx                     ! 指定方法B
  else
    ! 過剰指定: 無言でどちらかを優先せず、整合を検査する
    if (abs(g%nx * g%dx - g%lx) > rtol * g%lx) then
      call par_stop("list_geoinfo: lx conflicts with nx*dx; specify only one of dx and lx")
    end if
  end if

  ! y 方向(x 方向と対称)
  if (g%dy <= 0.0) then
    if (g%ly <= 0.0) then
      call par_stop("list_geoinfo: specify dy or ly")
    end if
    g%dy = g%ly / g%ny                     ! 指定方法A
  else if (g%ly <= 0.0) then
    g%ly = g%ny * g%dy                     ! 指定方法B
  else
    if (abs(g%ny * g%dy - g%ly) > rtol * g%ly) then
      call par_stop("list_geoinfo: ly conflicts with ny*dy; specify only one of dy and ly")
    end if
  end if

end subroutine

!----------------------------------------------------------------------
! マスク類(x, sw, rw)と行窓 wx を確保する(全ランクが全域。int)
!----------------------------------------------------------------------
subroutine allocate_masks(g)
  type(t_geoinfo), intent(inout) :: g
  allocate(g%x(0:g%nx+1,0:g%ny+1), source = 0)   ! 領域マスクは全て領域外で初期化
  allocate(g%sw(1:g%nx,1:g%ny), source = 0)
  allocate(g%rw(1:g%nx,1:g%ny), source = 0)
  allocate(g%wx(1:2,1:g%ny))
end subroutine


!----------------------------------------------------------------------
! 樹木・樹林の抵抗(植生の抗力。§188)の指定を検証し、層の数を決める
!   判定材料は全ランク同一の namelist 値だけ(par_stop は collective 安全)。
!   有効化は fn_vegdrag1 の有無。層は下から詰めて与える(層 k を与えるには層 1〜k−1 の
!   C_D·a と上端が要る。層 k の下端は層 k−1 の上端)。最も上の層の上端(fn_vegtop)は
!   省いてよく、省くとその層は無限に高い(水没しない)
!----------------------------------------------------------------------
subroutine set_veg_params(g, list)
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  logical :: hd(1:3), ht(1:3)
  integer :: k

  hd = [len_trim(list%fn_vegdrag1) > 0, len_trim(list%fn_vegdrag2) > 0, len_trim(list%fn_vegdrag3) > 0]
  ht = [len_trim(list%fn_vegtop1) > 0, len_trim(list%fn_vegtop2) > 0, len_trim(list%fn_vegtop3) > 0]
  g%nveg = 0
  do k = 1, 3
    if (hd(k)) then
      if (k > 1) then
        if (.not. hd(k-1)) then
          call par_stop("list_geoinfo: fn_vegdrag"//itoa(k)//" is given without fn_vegdrag"//itoa(k-1) &
                        //" (give the vegetation layers from the bottom)")
        end if
      end if
      g%nveg = k
    end if
    if (ht(k) .and. .not. hd(k)) then
      call par_stop("list_geoinfo: fn_vegtop"//itoa(k)//" is given without fn_vegdrag"//itoa(k))
    end if
  end do
  if (g%nveg == 0) return
  do k = 1, g%nveg - 1
    if (.not. ht(k)) then
      call par_stop("list_geoinfo: fn_vegtop"//itoa(k)//" is required with fn_vegdrag"//itoa(k+1) &
                    //" (the top of layer "//itoa(k)//" is the bottom of layer "//itoa(k+1)//")")
    end if
  end do
  g%nvegtop = g%nveg
  if (.not. ht(g%nveg)) g%nvegtop = g%nveg - 1
  if (list%f_vegsub < 0 .or. list%f_vegsub > 1) then
    call par_stop("list_geoinfo: f_vegsub must be 0 (drag up to the top of the vegetation) or 1 " &
                  //"(Baptist et al. 2007): "//itoa(list%f_vegsub))
  end if
  g%f_vegsub = list%f_vegsub
  allocate(g%veg(1:g%nveg))
  if (g%f_vegsub == 1) then
    call par_info("geoinfo: vegetation drag with "//itoa(g%nveg)//" layer(s); submerged vegetation by" &
                  //" Baptist et al. 2007 (f_vegsub = 1)")
  else
    call par_info("geoinfo: vegetation drag with "//itoa(g%nveg)//" layer(s); submerged vegetation by" &
                  //" the drag up to the vegetation top (f_vegsub = 0)")
  end if
end subroutine


!----------------------------------------------------------------------
! 窓形の実数ラスタを確保する(calc_wxy で iwh/jwh が決まった後。§82)
!   z は全ランク(ゾーン2の冗長処理が窓内を全域添字で読む)。
!   物性係数は rank0 のみ(方式2)。非 root は scatter_coeffs で帯確保する
!   ため、それまで係数に触れてはならない。
!   ファイル無指定時の既定値はこの source 値が正本(rank0 の値が配布される)
!----------------------------------------------------------------------
subroutine allocate_window(g)
  type(t_geoinfo), intent(inout) :: g
  integer :: k
  associate (i1 => g%iwh(1), i2 => g%iwh(2), j1 => g%jwh(1), j2 => g%jwh(2))
  allocate(g%z(i1:i2, j1:j2), source = 0.0)
  if (.not. is_root) return
  allocate(g%rn(i1:i2, j1:j2), source = 0.0)
  allocate(g%gv(i1:i2, j1:j2), source = 1.0)    ! 空隙率は1.0で初期化
  allocate(g%bb(i1:i2, j1:j2), source = 1.e10)  ! 家屋サイズは大きな値で初期化
  allocate(g%lm(i1:i2, j1:j2), source = 1.0)    ! 有効慣性係数は1.0で初期化
  allocate(g%rscap(i1:i2, j1:j2), source = 0.0) ! ため池の深さは0.0で初期化
  ! 土層厚は分布指定が有効なときだけ確保する(固定値運用の遅延確保は
  ! m_geoinfo_require_sd。gwflow が使わなければ一切確保しない)
  if (g%sd_dist) allocate(g%sd(i1:i2, j1:j2), source = 0.0)
  ! 樹木・樹林の抵抗(§188)は与えた層とその上端の分だけ確保する
  do k = 1, g%nveg
    allocate(g%veg(k)%cda(i1:i2, j1:j2), source = 0.0)
    if (k <= g%nvegtop) allocate(g%veg(k)%top(i1:i2, j1:j2), source = 0.0)
  end do
  end associate
end subroutine


!----------------------------------------------------------------------
! user フックの後に窓を取り直す(§82)
!   フックは x を書き換えてよいが、窓形で読み込み済みの範囲(iwh, jwh)の外を
!   有効にすることはできない(その範囲の z・係数はファイルから読んでいない)。
!   窓が狭まったときは窓形配列をその窓に合わせて縮める(scatter の受け渡し
!   範囲 dcp%ish/ieh・jwh1/jwh2 と確保範囲を一致させるため)
!----------------------------------------------------------------------
subroutine refit_window(p, g, list)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  integer :: iwh0(1:2), jwh0(1:2)
  integer :: k
  iwh0 = g%iwh
  jwh0 = g%jwh
  call calc_wxy(p, g)
  if (g%wy(1) > g%wy(2)) call par_stop("geoinfo: no valid cell after user routine " &
                                       //trim(list%f_user_routine))
  if (g%iwh(1) < iwh0(1) .or. g%iwh(2) > iwh0(2) .or. &
      g%jwh(1) < jwh0(1) .or. g%jwh(2) > jwh0(2)) then
    call par_stop("geoinfo: user routine "//trim(list%f_user_routine)// &
                  " made cells valid outside the window read from the domain mask (" &
                  //itoa(iwh0(1))//":"//itoa(iwh0(2))//", "//itoa(jwh0(1))//":"//itoa(jwh0(2)) &
                  //"); extend the domain mask (fn_mask) to cover them instead")
  end if
  if (all(g%iwh == iwh0) .and. all(g%jwh == jwh0)) return
  associate (i1 => g%iwh(1), i2 => g%iwh(2), j1 => g%jwh(1), j2 => g%jwh(2))
  call shrink_band_r(g%z, i1, i2, j1, j2)
  if (.not. is_root) return
  call shrink_band_r(g%rn, i1, i2, j1, j2)
  call shrink_band_r(g%gv, i1, i2, j1, j2)
  call shrink_band_r(g%bb, i1, i2, j1, j2)
  call shrink_band_r(g%lm, i1, i2, j1, j2)
  call shrink_band_r(g%rscap, i1, i2, j1, j2)
  if (allocated(g%sd)) call shrink_band_r(g%sd, i1, i2, j1, j2)
  if (allocated(g%drw)) call shrink_band_r(g%drw, i1, i2, j1, j2)
  do k = 1, g%nveg
    call shrink_band_r(g%veg(k)%cda, i1, i2, j1, j2)
    if (k <= g%nvegtop) call shrink_band_r(g%veg(k)%top, i1, i2, j1, j2)
  end do
  end associate
end subroutine


!----------------------------------------------------------------------
! 海域マスクを読み込む
!----------------------------------------------------------------------
subroutine read_sw(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  character(:), allocatable :: fname

  if (len_trim(list%fn_sw) > 0) then
    fname = trim(p%dir_data) // "/" // trim(list%fn_sw)
    call par_info(" reading "//fname)
    call fileio_read_matrix(fname, g%nx, g%ny, g%sw, p%f_input_mode)
  end if

end subroutine

!----------------------------------------------------------------------
! 領域マスクデータを読み込む
!----------------------------------------------------------------------
subroutine read_mask(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  character(:), allocatable :: fname
  ! 全域スケールの作業配列はヒープに置く(自動配列はスタック上限で
  ! 無言の Segmentation fault になる。developer.md §40)
  integer, allocatable :: a(:,:)
  character(len=1024) :: msg

  if (list%f_masktype == 0) then
    ! マスク無しを指定の場合
    ! 領域マスク全域を1にセット
    g%x(1:g%nx,1:g%ny) = 1
  else if (list%f_masktype == 1) then
    ! 流域マスクを指定の場合
    ! ファイルから読み込む
    fname = trim(p%dir_data) // "/" // trim(list%fn_mask)
    call par_info(" reading "//fname)
    allocate(a(1:g%nx,1:g%ny))
    call fileio_read_matrix(fname, g%nx, g%ny, a, p%f_input_mode)
        block
        integer :: i, j
        do j = 1, g%ny
          do i = 1, g%nx
            if (a(i,j) /= 0 .and. a(i,j) /= 1) then
              write(msg,'(a,3i7)') "list_geoinfo: invalid value in domain mask at", i, j, a(i,j)
              call par_stop(trim(msg))
            end if
          end do
        end do
        end block
    ! g%xは(0:nx+1,0:ny+1)なので範囲を指定してコピー
    g%x(1:g%nx,1:g%ny) = a(1:g%nx,1:g%ny)
  else if (list%f_masktype == 2) then
    ! 海域マスクから生成を指定の場合
    if (len_trim(list%fn_sw) == 0) then
      call par_stop('list_geoinfo: f_masktype=2 but fn_sw=""')
    end if
    call do_sw2x
  else
    ! 不正なマスクタイプ
    call par_stop("list_geoinfo: unknown f_masktype: "//itoa(list%f_masktype))
  end if


  ! 領域マスクと海域マスクの両方がファイルで与えられた場合、
  ! 領域境界の外側が海域なら領域を1セル分拡張する
  ! (海域指定があるのに純粋な陸域だけのマスクが与えられたとき、
  !  海に接する陸から海への流出境界を確保するための忖度。
  !  f_masktype=2 は do_sw2x が既に海域1セル分を領域内に取り込んで
  !  いるため対象外 = 海域の帯は常に1セル幅)
  if (list%f_masktype == 1 .and. len_trim(list%fn_sw) > 0) then
        block
        integer :: i, j, k, ii, jj
        integer, allocatable :: x1(:,:)  ! ヒープ(§40)
        integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
        integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]
        allocate(x1(0:g%nx+1,0:g%ny+1))
        x1(:,:) = g%x(:,:)
        do j = 2, g%ny-1
          do i = 2, g%nx-1
            if (g%x(i,j) <= 0) cycle
            do k = 1, 8
              ii = i + din(k)
              jj = j + djn(k)
              if (g%x(ii,jj) <= 0 .and. g%sw(ii,jj) > 0) then
                ! 近傍セルが領域外かつ海の場合
                ! 近傍セルを領域内に
                x1(ii,jj) = 1
              end if
            end do
          end do
        end do
        g%x(:,:) = x1(:,:)
        end block
  end if

  ! 周期境界(§272): 海から広げた領域は、格子の端の行では反対側の隣の行を見ていないので、
  ! 写しの行を反対側の行の値でそろえる(ファイルから読んだだけのマスクは照合済みで変わらない)
  block
    integer :: k, nu
    nu = g%ny - 2 * dcp%nwrap
    do k = 1, dcp%nwrap
      g%x(:,k) = g%x(:,k+nu)
      g%x(:,dcp%nwrap+nu+k) = g%x(:,dcp%nwrap+k)
    end do
  end block

contains
  ! 海域マスクから領域マスクを作る
  !   このとき陸域と隣接する海域セルを計算領域に入れる
  subroutine do_sw2x
    integer :: i, j, k, ii, jj
    integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
    integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]
    do j = 1, g%ny
      do i = 1, g%nx
        if (g%sw(i,j) <= 0) then
          ! 海でないセルは有効セル
          g%x(i,j) = 1
          cycle
        end if
        ! 海域セルのうち陸域に隣接するセルは有効セルにする
        do k = 1, 8
          ii = i + din(k)
          jj = j + djn(k)
          if (ii < 1 .or. ii > g%nx) cycle
          if (jj < 1 .or. jj > g%ny) cycle
          if (g%sw(ii,jj) <= 0) then
            ! 近傍に海でないセルがある場合は有効セル
            g%x(i,j) = 1
            exit
          end if
        end do
      end do
    end do
  end subroutine

end subroutine


!----------------------------------------------------------------------
! 標高データを読み込む
!----------------------------------------------------------------------
subroutine read_z(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  character(:), allocatable :: fname
  integer :: i, j

  if (list%f_ztype == 0) then
    g%z = list%z0 * list%mag_z
  else
    fname = trim(p%dir_data) // "/" // trim(list%fn_z)
    call par_info(" reading "//fname)
    call read_window(p, g, fname, g%z)
    g%z(:,:) = g%z(:,:) * list%mag_z
  end if

  ! 海域の標高を0に強制
  do j = g%jwh(1), g%jwh(2)
    do i = g%iwh(1), g%iwh(2)
      if (g%sw(i,j) > 0) g%z(i,j) = 0
    end do
  end do

end subroutine


!----------------------------------------------------------------------
! 窓形の実数ラスタ a(iwh, jwh) をファイルの窓部分で埋める(§82)
!----------------------------------------------------------------------
subroutine read_window(p, g, fname, a)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: fname
  real, intent(inout) :: a(g%iwh(1):, g%jwh(1):)
  call fileio_read_window(fname, g%nx, g%ny, g%iwh(1), g%iwh(2), g%jwh(1), g%jwh(2), &
                          a, p%f_input_mode)
end subroutine


!----------------------------------------------------------------------
! 河道マスクを読み込む
!----------------------------------------------------------------------
subroutine read_rw(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  character(:), allocatable :: fname

  if (len_trim(list%fn_rw) > 0) then
    fname = trim(p%dir_data) // "/" // trim(list%fn_rw)
    call par_info(" reading "//fname)
    call fileio_read_matrix(fname, g%nx, g%ny, g%rw, p%f_input_mode)
  end if

end subroutine

!----------------------------------------------------------------------
! 家屋の空隙率と平均寸法を読み込む
!----------------------------------------------------------------------
subroutine read_gvbb(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  character(:), allocatable :: fname
  integer :: i, j

  if (len_trim(list%fn_gv) > 0) then
    fname = trim(p%dir_data) // "/" // trim(list%fn_gv)
    call par_info(" reading "//fname)
    call read_window(p, g, fname, g%gv)
  end if

  if (len_trim(list%fn_bb) > 0) then
    fname = trim(p%dir_data) // "/" // trim(list%fn_bb)
    call par_info(" reading "//fname)
    call read_window(p, g, fname, g%bb)
  end if

  do j = g%jwh(1), g%jwh(2)
    do i = g%iwh(1), g%iwh(2)
      g%gv(i,j) = max(g%gv(i,j), g%min_gv)
      g%bb(i,j) = max(g%bb(i,j), g%min_bb)
      g%lm(i,j) = g%gv(i,j) + (1 - g%gv(i,j)) * p%cm
    end do
  end do

end subroutine


!----------------------------------------------------------------------
! ため池の限界貯留高を読み込む
!----------------------------------------------------------------------
subroutine read_rscap(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  character(:), allocatable :: fname

  if (len_trim(list%fn_rscap) > 0) then
    fname = trim(p%dir_data) // "/" // trim(list%fn_rscap)
    call par_info(" reading "//fname)
    call read_window(p, g, fname, g%rscap)
  end if

end subroutine


!----------------------------------------------------------------------
! 土層厚データを読み込む(f_sdtype=1 のときのみ。rank0 実行)
!   データ自体の健全性(負値)はここで検査する。可用性の検証
!   (選択モデルが sd を要するか)は m_gwflow_init の分担
!----------------------------------------------------------------------
subroutine read_sd(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  character(:), allocatable :: fname
  integer :: i, j
  character(len=1024) :: msg

  fname = trim(p%dir_data) // "/" // trim(list%fn_sd)
  call par_info(" reading "//fname)
  call read_window(p, g, fname, g%sd)

  do j = g%jwh(1), g%jwh(2)
    do i = g%iwh(1), g%iwh(2)
      if (g%x(i,j) <= 0) cycle
      if (g%sd(i,j) < 0.0) then
        write(msg,'(a,2i7,es12.4)') "geoinfo: negative soil depth at", i, j, g%sd(i,j)
        ! read_sd は rank0 のみで実行されるため par_stop(collective)は不可
        call par_abort(trim(msg))
      end if
    end do
  end do

end subroutine


!----------------------------------------------------------------------
! 樹木・樹林の抵抗(植生の抗力。§188)のラスタを読み込み、検査する(rank0 のみ。方式2)
!   領域の中のセルで、C_D·a は 0 以上、抵抗のある最も上の層までの上端は 0 以上で層の順に
!   減らず、抵抗のある層は下の層の上端より高い(層 k は z_{k−1} < z ≤ z_k。z_0 = 0)。
!   抵抗のない層の上端も、上の層の下端になるので検査する(欠測の値で上の層が地面の下まで
!   伸びないように)。領域の外のセルの C_D·a は 0 にする(辺の計算は領域の外のセルに
!   触れないが、欠測の値を残さない)
!----------------------------------------------------------------------
subroutine read_veg(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  character(len=len(list%fn_vegdrag1)) :: fd(1:3), ft(1:3)
  character(:), allocatable :: fname
  character(len=1024) :: msg
  integer :: i, j, k, ktop
  real :: zb, zt

  fd = [list%fn_vegdrag1, list%fn_vegdrag2, list%fn_vegdrag3]
  ft = [list%fn_vegtop1, list%fn_vegtop2, list%fn_vegtop3]
  do k = 1, g%nveg
    fname = trim(p%dir_data) // "/" // trim(fd(k))
    call par_info(" reading "//fname)
    call read_window(p, g, fname, g%veg(k)%cda)
    if (k <= g%nvegtop) then
      fname = trim(p%dir_data) // "/" // trim(ft(k))
      call par_info(" reading "//fname)
      call read_window(p, g, fname, g%veg(k)%top)
    end if
  end do

  ! read_veg は rank0 のみで実行されるため、止めるときは par_stop(collective)でなく par_abort
  do j = g%jwh(1), g%jwh(2)
    do i = g%iwh(1), g%iwh(2)
      if (g%x(i,j) <= 0) then
        do k = 1, g%nveg
          g%veg(k)%cda(i,j) = 0.0
        end do
        cycle
      end if
      ktop = 0
      do k = 1, g%nveg
        if (.not. (g%veg(k)%cda(i,j) >= 0.0)) then
          write(msg,'(a,i0,a,2i7,es12.4)') "geoinfo: negative vegetation drag C_D*a in fn_vegdrag", k, &
                                            " at", i, j, g%veg(k)%cda(i,j)
          call par_abort(trim(msg))
        end if
        if (g%veg(k)%cda(i,j) > 0.0) ktop = k
      end do
      zb = 0.0
      do k = 1, min(ktop, g%nvegtop)
        zt = g%veg(k)%top(i,j)
        if (.not. (zt >= zb) .or. (g%veg(k)%cda(i,j) > 0.0 .and. .not. (zt > zb))) then
          write(msg,'(a,i0,a,2i7,a,es12.4,a,es12.4)') "geoinfo: vegetation layer top fn_vegtop", k, &
                " must be above the top of the layer below (0 for layer 1) at", i, j, ": top", zt, &
                ", below", zb
          call par_abort(trim(msg))
        end if
        zb = zt
      end do
    end do
  end do

end subroutine


!----------------------------------------------------------------------
! 粗度係数データを読み込む
!----------------------------------------------------------------------
subroutine read_rn(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  integer :: i, j
  character(:), allocatable :: fname

  if (list%f_rntype == 0) then
    g%rn = list%rn0
  else
    ! f_rntype=1(値の検証は set_params が実施済み)
    fname = trim(p%dir_data) // "/" // trim(list%fn_rn)
    call par_info(" reading "//fname)
    call read_window(p, g, fname, g%rn)
  end if

  if (list%f_masktype > 0) then
    do j = g%jwh(1), g%jwh(2)
      do i = g%iwh(1), g%iwh(2)
        if (g%x(i,j) == 0) then
          g%rn(i,j) = 0
        end if
      end do
    end do
  end if

end subroutine


!----------------------------------------------------------------------
! 河道マスク部を掘り込む
!   深さは fn_depth_rw(分布。負値は 0 として扱う)があれば分布、
!   なければ一様値 depth_rw。分布ファイルは z と同様に全ランクが窓形で読む
!   (z は全ランクが窓形を保持のため)
!----------------------------------------------------------------------
subroutine adjust_rw(p, g, list)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  real, allocatable :: dep(:,:)
  character(:), allocatable :: fname
  integer :: i, j
  logical :: set_rn, set_dep, dep_dist
  if (len_trim(list%fn_rw) <= 0) return
  ! 掘り込み(set_dep)と河道粗度の上書き(set_rn)は独立に適用する。
  ! rn0_rw は粗度の与え方(f_rntype=0/1/2)によらず read_rn の結果を
  ! 河道セルで上書きする(掘り込み未指定でも有効。2026-08-14 変更 —
  ! 旧実装は掘り込み未指定だと早期 return で rn0_rw が黙って無視された)
  dep_dist = len_trim(list%fn_depth_rw) > 0
  set_dep = dep_dist .or. list%depth_rw /= 0.0
  set_rn = is_root .and. list%rn0_rw > 0.0
  if (.not. set_dep .and. .not. set_rn) return
  if (set_dep) then
    ! 掘り込み深さを保持する(断面形一般化 σ の遷移深さ候補。§26)
    allocate(g%drw(g%iwh(1):g%iwh(2), g%jwh(1):g%jwh(2)), source = 0.0)
    g%drw_active = .true.
    if (dep_dist) then
      allocate(dep(g%iwh(1):g%iwh(2), g%jwh(1):g%jwh(2)), source = 0.0)
      fname = trim(p%dir_data) // "/" // trim(list%fn_depth_rw)
      call par_info(" reading "//fname)
      call read_window(p, g, fname, dep)
    end if
  end if
  ! z の掘り込みは全ランク(z は全ランクが窓形を保持)、
  ! rn の書き換えは rank0 のみ(rn は rank0 のみ保持。方式2)
  do j = g%jwh(1), g%jwh(2)
    do i = g%iwh(1), g%iwh(2)
      if (g%x(i,j) > 0 .and. g%rw(i,j) > 0) then
        if (set_dep) then
          if (dep_dist) then
            g%z(i,j) = g%z(i,j) - max(dep(i,j), 0.0)
            g%drw(i,j) = max(dep(i,j), 0.0)
          else
            g%z(i,j) = g%z(i,j) - list%depth_rw
            g%drw(i,j) = list%depth_rw
          end if
        end if
        if (set_rn) g%rn(i,j) = list%rn0_rw
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 堤防天端(セルごとの絶対標高 zbank)を構築する
!   入力は fn_channel の fn_bank(河道セル位置の「堤防高さ」分布。
!   -900 以下は堤防なし)または bank0(一律固定値。fn_bank と排他)。
!   f_bank_datum に応じて絶対標高に変換して保持し、時間ループでは
!   基準の違いは消えている。堤内地セル標高基準(f_bank_datum=1)では
!   天端が隣接エッジごとに異なりうるため、セル外周の堤防エッジ
!   (8近傍。対角含む)にわたって f_bank_aggr で1値に集約する。
!   検証は全ランク(par_stop は collective)、構築は rank0 のみ(方式2)
!----------------------------------------------------------------------
subroutine setup_bank(p, g, list, ch)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  type(t_list_channel), intent(in) :: ch        ! 河道条件(fn_channel 未指定ならデフォルト値)
  ! 8近傍のオフセット(m_swflow_enc の din/djn と同値)
  integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
  integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]
  real, parameter :: hb_none = -900.0           ! 入力の「堤防なし」判定しきい値
  real, allocatable :: hb(:,:)
  character(:), allocatable :: fname
  logical :: bank_file, bank_fixed
  integer :: datum
  integer :: i, j, k, in, jn
  integer :: nedge, n_bank, n_low
  real :: zk, za
  character(len=1024) :: msg

  ! 有効判定(namelist 由来で全ランク同一 = collective 安全)。
  ! fn_width のみの指定では堤防を有効化しない(壁なし幅モード = 自然河岸。
  ! 河道—斜面の交換は浅水方程式のまま、塞がれた開口は f_opening_dynamic が
  ! 動的に扱う)。旧仕様の「高さ 0 堤防の自動有効化」は、斜面が天端より
  ! 高い自然河岸で堰越流が落差流になり発散するため廃止(§18・§68.24)
  bank_file = len_trim(ch%fn_bank) > 0
  bank_fixed = ch%bank0 > hb_none
  g%bank_active = bank_file .or. bank_fixed
  if (.not. g%bank_active) then
    if (len_trim(ch%fn_width) > 0) then
      call par_info("geoinfo: subgrid channel width without levee (natural banks: " // &
                    "channel-hillslope exchange by the shallow water equations)")
    end if
    return
  end if
  if (bank_file .and. bank_fixed) then
    call par_stop("list_channel: specify only one of fn_bank and bank0")
  end if
  if (len_trim(list%fn_rw) <= 0) then
    call par_stop("list_channel: levee (fn_bank / bank0) requires " // &
                  "fn_rw (channel mask) in list_geoinfo")
  end if
  if (ch%f_bank_datum < 0 .or. ch%f_bank_datum > 2) then
    call par_stop("list_channel: f_bank_datum must be 0(channel bed), 1(landside cell " // &
                  "elevation) or 2(absolute elevation): "//itoa(ch%f_bank_datum))
  end if
  if (ch%f_bank_aggr < 0 .or. ch%f_bank_aggr > 2) then
    call par_stop("list_channel: f_bank_aggr must be 0(mean), 1(min) or 2(max): " // &
                  itoa(ch%f_bank_aggr))
  end if
  datum = ch%f_bank_datum
  if (.not. is_root) return

  associate (i1 => g%iwh(1), i2 => g%iwh(2), j1 => g%jwh(1), j2 => g%jwh(2))
  allocate(g%zbank(i1:i2, j1:j2), source = zbank_none)
  if (bank_fixed) then
    ! 一律固定値: 全河道セルに同じ「高さ」を与える(基準変換は分布と同じ)
    allocate(hb(i1:i2, j1:j2), source = ch%bank0)
  else
    allocate(hb(i1:i2, j1:j2), source = hb_none)
    fname = trim(p%dir_data) // "/" // trim(ch%fn_bank)
    call par_info(" reading "//fname)
    call read_window(p, g, fname, hb)
  end if
  end associate

  n_bank = 0
  n_low = 0
  do j = g%jwh(1), g%jwh(2)
    do i = g%iwh(1), g%iwh(2)
      if (g%x(i,j) <= 0 .or. g%rw(i,j) <= 0 .or. g%sw(i,j) /= 0) cycle
      if (hb(i,j) <= hb_none) cycle
      select case (datum)
      case (0)      ! 河床(掘り込み後 z)基準
        g%zbank(i,j) = g%z(i,j) + hb(i,j)
      case (2)      ! 絶対標高
        g%zbank(i,j) = hb(i,j)
      case default  ! 堤内地セル標高基準: 隣接する堤内地セル(対角含む)で集約
        nedge = 0
        za = 0
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          ! 窓形配列の範囲検査(有効セルの隣は窓+1 の中なので全域端以外では常に真)
          if (in < g%iwh(1) .or. in > g%iwh(2) .or. jn < g%jwh(1) .or. jn > g%jwh(2)) cycle
          if (g%x(in,jn) <= 0) cycle
          if (g%sw(in,jn) /= 0 .or. g%rw(in,jn) /= 0) cycle
          zk = g%z(in,jn) + hb(i,j)
          nedge = nedge + 1
          select case (ch%f_bank_aggr)
          case (1)
            if (nedge == 1) za = zk
            za = min(za, zk)
          case (2)
            if (nedge == 1) za = zk
            za = max(za, zk)
          case default
            za = za + zk
          end select
        end do
        if (nedge <= 0) cycle       ! 堤内地に接しない河道セル: 堤防エッジなし
        if (ch%f_bank_aggr == 0) za = za / nedge
        g%zbank(i,j) = za
      end select
      n_bank = n_bank + 1
      ! 天端が河床を下回るセル(常時越流状態で始まる)は要注意として数える
      if (g%zbank(i,j) < g%z(i,j)) n_low = n_low + 1
    end do
  end do
  deallocate(hb)

  write(msg,'(a,i0,a)') "geoinfo: levee crest set at ", n_bank, " channel cells"
  call par_info(trim(msg))
  if (n_bank <= 0) then
    ! rank0 のみで実行されるため par_stop(collective)は不可
    call par_abort("geoinfo: no valid levee cell although levee (fn_bank / bank0) is specified")
  end if
  if (n_low > 0) then
    write(msg,'(a,i0,a)') "geoinfo: levee crest below channel bed at ", n_low, " cells"
    call par_info(trim(msg))
  end if

end subroutine


!----------------------------------------------------------------------
! 海岸堤防天端(陸側セルごとの絶対標高 zswall)と海側マスク ssw を構築
! する(§17.1。handoff 1o 改訂設計)
!   天端は陸側(保護側)セルが持つ: fn_seawall(陸側セル位置の分布。
!   -900 以下はなし)か seawall0(一律)の排他。基準 f_seawall_datum は
!   1:自セル地盤基準(z + 値。陸側持ちのため隣接集約は不要)、
!   2:絶対標高(既定。海岸の天端高は T.P.+x m で公表される実態)。
!   海側は fn_seaside(0/1 ラスタ)で明示し、sw>0 セルは常に海側扱い
!   (潮位ケースは fn_seaside 省略可、津波ケース=sw なしでは必須)。
!   壁エッジ = 天端を持つ陸側セル × 海側セルの間の全エッジ(対角含む。
!   判定は m_swflow_enc の seawall_wall)。河道セル(rw>0)上の天端は
!   警告して無視する(河口は開口)
!----------------------------------------------------------------------
subroutine setup_seawall(p, g, list)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
  integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]
  real, parameter :: hb_none = -900.0           ! 入力の「堤防なし」判定しきい値
  real, allocatable :: hb(:,:)
  character(:), allocatable :: fname
  logical :: sw_file, sw_fixed, front
  integer :: i, j, k, in, jn
  integer :: n_wall, n_orph, n_rw, n_sea
  character(len=1024) :: msg

  ! 有効判定(namelist 由来で全ランク同一 = collective 安全)
  sw_file = len_trim(list%fn_seawall) > 0
  sw_fixed = list%seawall0 > hb_none
  g%swall_active = sw_file .or. sw_fixed
  if (.not. g%swall_active) return
  if (sw_file .and. sw_fixed) then
    call par_stop("list_geoinfo: specify only one of fn_seawall and seawall0")
  end if
  if (list%f_seawall_datum < 1 .or. list%f_seawall_datum > 2) then
    call par_stop("list_geoinfo: f_seawall_datum must be 1(own-cell ground elevation) or " &
                  // "2(absolute elevation): "//itoa(list%f_seawall_datum))
  end if
  if (list%f_seawall_mode < 0 .or. list%f_seawall_mode > 2) then
    call par_stop("list_geoinfo: f_seawall_mode must be 0(overtopping only), 1(flap gate) or " &
                  // "2(forced drainage): "//itoa(list%f_seawall_mode))
  end if
  g%f_swall_mode = list%f_seawall_mode

  ! --- 海側マスク(全ランクが全域を冗長構築。sw の読みと同じ流儀) ---
  allocate(g%ssw(1:g%nx,1:g%ny), source = 0)
  if (len_trim(list%fn_seaside) > 0) then
    fname = trim(p%dir_data) // "/" // trim(list%fn_seaside)
    call par_info(" reading "//fname)
    call fileio_read_matrix(fname, g%nx, g%ny, g%ssw, p%f_input_mode)
  end if
  n_sea = 0
  do j = 1, g%ny
    do i = 1, g%nx
      if (g%ssw(i,j) < 0) g%ssw(i,j) = 0
      if (g%sw(i,j) > 0) g%ssw(i,j) = 1        ! 静的海域は常に海側扱い
      if (g%x(i,j) <= 0) g%ssw(i,j) = 0        ! 領域外は対象外
      if (g%ssw(i,j) > 0) n_sea = n_sea + 1
    end do
  end do
  if (n_sea <= 0) then
    call par_stop("list_geoinfo: seawall requires seaside cells (specify fn_seaside or " &
                  // "use the sea mask fn_sw)")
  end if

  if (.not. is_root) return

  ! --- 天端(rank0 が全域を構築 → scatter_band_r で帯配布) ---
  associate (i1 => g%iwh(1), i2 => g%iwh(2), j1 => g%jwh(1), j2 => g%jwh(2))
  allocate(g%zswall(i1:i2, j1:j2), source = zbank_none)
  if (sw_fixed) then
    ! 一律値: 海側に接する全ての陸側セルへ自動付与(海岸線全周の壁)
    allocate(hb(i1:i2, j1:j2), source = list%seawall0)
  else
    allocate(hb(i1:i2, j1:j2), source = hb_none)
    fname = trim(p%dir_data) // "/" // trim(list%fn_seawall)
    call par_info(" reading "//fname)
    call read_window(p, g, fname, hb)
  end if
  end associate

  n_wall = 0
  n_orph = 0
  n_rw = 0
  do j = g%jwh(1), g%jwh(2)
    do i = g%iwh(1), g%iwh(2)
      if (g%x(i,j) <= 0) cycle
      if (g%ssw(i,j) > 0) cycle                 ! 海側セル自身には置かない
      if (hb(i,j) <= hb_none) cycle
      if (g%rw(i,j) > 0) then                   ! 河道セルは開口(河口)
        n_rw = n_rw + 1
        cycle
      end if
      ! 海側セルに接するか(対角含む。接しない天端は壁にならない)
      front = .false.
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (in < 1 .or. in > g%nx .or. jn < 1 .or. jn > g%ny) cycle
        if (g%ssw(in,jn) > 0) front = .true.
      end do
      if (.not. front) then
        if (.not. sw_fixed) n_orph = n_orph + 1  ! 分布指定の孤立天端のみ数える
        cycle
      end if
      select case (list%f_seawall_datum)
      case (1)      ! 自セル地盤基準
        g%zswall(i,j) = g%z(i,j) + hb(i,j)
      case default  ! 絶対標高(既定)
        g%zswall(i,j) = hb(i,j)
      end select
      n_wall = n_wall + 1
    end do
  end do
  deallocate(hb)

  write(msg,'(a,i0,a)') "geoinfo: seawall crest set at ", n_wall, " land cells"
  call par_info(trim(msg))
  if (n_rw > 0) then
    write(msg,'(a,i0,a)') "geoinfo: seawall crest on ", n_rw, &
                          " channel cells ignored (river mouth opening)"
    call par_info(trim(msg))
  end if
  if (n_orph > 0) then
    write(msg,'(a,i0,a)') "geoinfo: seawall crest at ", n_orph, &
                          " cells not adjacent to seaside (no wall effect)"
    call par_info(trim(msg))
  end if
  if (n_wall <= 0) then
    call par_abort("geoinfo: no valid seawall crest cell although seawall is specified" &
                   // " (check crest locations against fn_seaside / fn_sw)")
  end if

end subroutine


!----------------------------------------------------------------------
! サブグリッド河道幅 wrw を読み込む(developer.md §18)
!   入力 fn_width は河道セル位置の「河道幅」分布(m)。0 以下は
!   幅情報なし=解像扱い(通水・貯留補正の対象外)。非河道セルの値は
!   0 に落とす。通水キャップ・貯留補正への解釈は m_swflow_enc が行う。
!   検証は全ランク(par_stop は collective)、読み込みは rank0 のみ(方式2)
!----------------------------------------------------------------------
subroutine setup_width(p, g, list, ch)
  type(t_sysparam), intent(in) :: p             ! システムパラメータ構造体
  type(t_geoinfo), intent(inout) :: g
  type(t_list_geoinfo), intent(in) :: list
  type(t_list_channel), intent(in) :: ch        ! 河道条件(fn_channel 未指定ならデフォルト値)
  character(:), allocatable :: fname
  integer :: i, j
  integer :: n_width
  character(len=1024) :: msg

  g%width_active = len_trim(ch%fn_width) > 0
  if (.not. g%width_active) return
  if (len_trim(list%fn_rw) <= 0) then
    call par_stop("list_channel: fn_width requires fn_rw (channel mask) in list_geoinfo")
  end if
  if (.not. is_root) return

  allocate(g%wrw(g%iwh(1):g%iwh(2), g%jwh(1):g%jwh(2)), source = 0.0)
  fname = trim(p%dir_data) // "/" // trim(ch%fn_width)
  call par_info(" reading "//fname)
  call read_window(p, g, fname, g%wrw)

  n_width = 0
  do j = g%jwh(1), g%jwh(2)
    do i = g%iwh(1), g%iwh(2)
      if (g%x(i,j) <= 0 .or. g%rw(i,j) <= 0 .or. g%sw(i,j) /= 0) then
        g%wrw(i,j) = 0.0                        ! 非河道セルの値は無効化
      else if (g%wrw(i,j) > 0.0) then
        n_width = n_width + 1
      else
        g%wrw(i,j) = 0.0                        ! 負値・番兵は「幅情報なし」に正規化
      end if
    end do
  end do

  write(msg,'(a,i0,a)') "geoinfo: channel width set at ", n_width, " channel cells"
  call par_info(trim(msg))
  if (n_width <= 0) then
    ! rank0 のみで実行されるため par_stop(collective)は不可
    call par_abort("geoinfo: no channel cell with valid width although fn_width is specified")
  end if

end subroutine

!----------------------------------------------------------------------
! 行ごとの計算対象範囲を求める
!----------------------------------------------------------------------
subroutine calc_wxy(p, g)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  integer :: i, j, s
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  g%wx(1,:) = g%nx + 1
  g%wx(2,:) = 0

  do j = 1, g%ny
    do i = 1, g%nx
      s = g%x(i,j) + g%x(i+1,j-1) + g%x(i+1,j) + g%x(i+1,j+1)
      if (s > 0) then
        g%wx(1,j) = i
        exit
      end if
    end do
  end do

  do j = 1, g%ny
    do i = g%nx, 1, -1
      s = g%x(i,j) + g%x(i-1,j-1) + g%x(i-1,j) + g%x(i-1,j+1)
      if (s > 0) then
        g%wx(2,j) = i
        exit
      end if
    end do
  end do

  ! 行の計算対象範囲 wy = x 窓が空でない行(有効セルの行とその上下 1 行)の
  ! 最小・最大。時間ループの行範囲(dcp%js..je)と MPI の帯分割はこの窓の
  ! 中だけで行われ、マスク外の行は走査もしない(全域格子に小さなマスクを
  ! 置く運用の計算負荷を窓の面積に比例させる。developer.md §79)。
  ! 有効セルが 1 つもなければ wy(1) > wy(2)(空窓。n_valcells 検査で停止)
  g%wy(1) = g%ny + 1
  g%wy(2) = 0
  g%wxg(1) = g%nx + 1
  g%wxg(2) = 0
  do j = 1, g%ny
    if (g%wx(1,j) <= g%wx(2,j)) then
      g%wy(1) = min(g%wy(1), j)
      g%wy(2) = max(g%wy(2), j)
      g%wxg(1) = min(g%wxg(1), g%wx(1,j))
      g%wxg(2) = max(g%wxg(2), g%wx(2,j))
    end if
  end do

  ! 窓形配列の確保範囲 = 窓±ハロ(全域端でクリップ)。par_decomp_init が
  ! 同じ規則で dcp%ish/ieh・jwh1/jwh2 を導く(全ランク同一。§82)
  g%iwh(1) = max(1, g%wxg(1) - dcp%nhalo)
  g%iwh(2) = min(g%nx, g%wxg(2) + dcp%nhalo)
  g%jwh(1) = max(1, g%wy(1) - dcp%nhalo)
  g%jwh(2) = min(g%ny, g%wy(2) + dcp%nhalo)

end subroutine



end module
