!**********************************************************************
!
! 摩擦項の計算に必要な 1/h^(4/3) または 1/h^(7/3) を計算する
!
!   状態(べき指数と、表近似の表)は型 t_ffactor が持つ。実体は使う側が持つ(m_swflow_enc は変数群 opt の成分
!   opt%ff。複数インスタンスの文脈の付け替えは、変数群と一緒に動く)。本モジュールはモジュール変数を持たない
!   (§171)
!
!**********************************************************************
module m_ffactor
  use m_parallel, only : par_stop
  use m_util, only : itoa, rtoa
  implicit none
  private

  !--------------------------------------------------------------------
  ! パブリックルーチンの宣言
  !--------------------------------------------------------------------
  public :: t_ffactor
  public :: m_ffactor_init
  public :: m_ffactor_calc


  !--------------------------------------------------------------------
  ! 摩擦項の係数の状態
  !   既定値(table = .false.、powf = 0)は「init していない」状態。m_ffactor_init が全成分を設定する
  !--------------------------------------------------------------------
  type t_ffactor
    ! 表近似を使うか(.false. = 厳密な 1/h^powf。f_friction_fastmath = 0)
    logical :: table = .false.
    ! 摩擦項中の水深のべき乗 (4/3 または 7/3)
    real :: powf = 0.0
    ! 高速摩擦項計算のためのテーブル
    integer :: nn = 0                       ! テーブルのサイズ
    real, allocatable :: h(:)               ! 水深
    real, allocatable :: f(:)               ! 1/h^(4/3) または 1/h^(7/3)
    real, allocatable :: a0(:)              ! h(i)からh(i+1/2)までの近似直線の傾き
    real, allocatable :: a1(:)              ! h(i+1/2)からh(i+1)までの近似直線の傾き
  end type


contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine m_ffactor_init(ff, level, hmin, hmax, mode)
  type(t_ffactor), intent(out) :: ff
  integer, intent(in) :: level
  real, intent(in) :: hmin, hmax
  character(len=2), intent(in) :: mode

  if (mode == 'uv' .or. mode == 'UV') then
    ff%powf = 4. / 3.
  else if (mode == 'mn' .or. mode == 'MN') then
    ff%powf = 7. / 3.
  else
    call par_stop("ffactor_init: unknown mode "//mode)
  end if

  if (hmin <= 0) then
    call par_stop("ffactor_init: hmin is out of range "//rtoa(hmin))
  end if
  if (hmax <= hmin) then
    call par_stop("ffactor_init: hmax is out of range "//rtoa(hmax))
  end if

  if (level < 0 .or. level > 5) then
    call par_stop("ffactor_init: level is out of range "//itoa(level))
  end if

  if (level > 0) then
    ff%table = .true.
    call init_ffactor_fast(ff, level, hmin, hmax)
  else
    ff%table = .false.
  end if
end subroutine


!----------------------------------------------------------------------
! 摩擦項の係数 1/h^powf(最内のループから呼ぶ。厳密な式は、呼び出し側に展開される)
!----------------------------------------------------------------------
function m_ffactor_calc(ff, h) result(f)
  type(t_ffactor), intent(in) :: ff
  real, intent(in) :: h
  real :: f
  if (ff%table) then
    f = ffactor_fast(ff, h)
  else
    f = 1 / h**(ff%powf)
  end if
end function


!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

!----------------------------------------------------------------------
! 摩擦項の高速計算用ルーチンの初期化
!----------------------------------------------------------------------
subroutine init_ffactor_fast(ff, level, hmin, hmax)
  type(t_ffactor), intent(inout) :: ff
  integer, intent(in) :: level
  real, intent(in) :: hmin, hmax
  integer :: fflevel
  real :: c, c0, c1, dc
  real :: h, h0, h1, hc
  real :: f, f0, f1, fc
  integer :: i

  fflevel = max(4, min(8, (9 - level)))     ! 4 <= fflevel <= 8
  ff%nn = 2**fflevel                         ! 16 <= ff%nn <= 256
  allocate(ff%h(1:ff%nn))
  allocate(ff%f(1:ff%nn))
  allocate(ff%a0(1:ff%nn))
  allocate(ff%a1(1:ff%nn))

  ! テーブルはlog(h)が等間隔になる様に作成
  c0 = log(hmin)
  c1 = log(hmax)
  dc = (c1 - c0) / (ff%nn - 1)
  ! hとfを計算
  do i = 1, ff%nn
    c = c0 + dc * (i - 1)
    h = exp(c)
    f = 1 / h**(ff%powf)
    ff%h(i) = h
    ff%f(i) = f
  end do
  ! 各区間の中点を挟んだ前後をそれぞれ直線で近似
  do i = 1, ff%nn - 1
    h0 = ff%h(i)
    f0 = ff%f(i)
    h1 = ff%h(i+1)
    f1 = ff%f(i+1)
    hc = (h0 + h1) / 2
    fc = 1 / hc**(ff%powf)
    ! 区間前半の近似直線の傾きa0と後半の傾きa1を保存
    ff%a0(i) = (fc - f0) / (hc - h0)
    ff%a1(i) = (f1 - fc) / (h1 - hc)
  end do
  ff%a0(ff%nn) = ff%a0(ff%nn-1)
  ff%a1(ff%nn) = ff%a1(ff%nn-1)
end subroutine


!----------------------------------------------------------------------
! 摩擦項の高速計算用ルーチン
!----------------------------------------------------------------------
function ffactor_fast(ff, h) result(f)
  type(t_ffactor), intent(in) :: ff
  real, intent(in) :: h
  real :: f, f0, f1
  integer :: i, j
  ! 地表面流れの計算では水深の浅い領域が大部分なので浅い方から線形探索する
  ! (テーブルが小さいため二分木探索など工夫しても速くならず逆に遅くなる)
  ! 判定回数を減らすためにテーブル下端からひとつ飛ばしで水深を検索する
  ! テーブルの範囲外h<h(1)の場合はi=2に、h>h(nn)の場合はi=nnとする
  ! その場合fは線形に補外した値となる
  do i = 3, ff%nn, 2
    if (h <= ff%h(i)) exit
  end do
  if (i > ff%nn) then
    i = ff%nn
  else
    ! ひとつ下のテーブルと比較して位置を確定
    j = i - 1
    if (h <= ff%h(j)) i = j
  end if
  ! この時点でhはh(i-1)とh(i)の間に存在する
  ! 区間前半の近似直線による近似値と後半の直線による近似値を計算
  f1 = ff%f(i)   + ff%a1(i)   * (h - ff%h(i))
  f0 = ff%f(i-1) + ff%a0(i-1) * (h - ff%h(i-1))
  ! 厳密解の曲線が下に凸なのでf0とf1のうち大きな方を採用
  ! 水深がテーブル上端よりも極端に大きい場合に線形補外でfが負値にならないよう
  ! max(f,0.0)が必要
  f = max(max(f0, f1), 0.)
end function


end module
