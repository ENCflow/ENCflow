module m_util
  use iso_fortran_env, only : real32, real64
  use m_parallel, only : par_stop, par_info
  implicit none
  private

  public :: str2sec
  public :: param_default
  public :: itoa
  public :: rtoa
  public :: ymd_to_jdn
  public :: jdn_to_ymd
  public :: parse_datetime
  public :: es_out
  public :: ftoa_fit

  ! ES 書式で書く値の前処理(developer.md §4.3)。単精度・倍精度の両方を受ける
  interface es_out
    module procedure es_out_r4, es_out_r8
  end interface

  ! 固定幅の F 編集の文字列。幅に収まらなければ最小幅で全桁(developer.md §160.5)
  interface ftoa_fit
    module procedure ftoa_fit_r4, ftoa_fit_r8
  end interface

contains
!=======================================================================
! パラメータの既定値の適用と採用値の表示(developer.md §62・§64)
!   未指定(val == unset。省略時 0.0。unset が −9998 以下なら「それ以下」
!   = §50.6/§63.9 の −9999 番兵)なら def を採用し、採用値を必ず 1 行
!   表示する(既定なら "(default)" を付ける — 物性値を黙って使わない)。
!   各モジュールの init が「そのモデルで必要な値」だけに対して呼ぶ。
!   値域の検証は呼び出し側で従来どおり行う(明示された不正値は停止)。
!   m_geomorph の gm_param・m_driftwood の dw_param・m_bldgdebris の
!   bd_param と同じ書式(prefix で呼び出し元を示す)
!=======================================================================
function param_default(prefix, name, val, def, unit, unset) result(eff)
  character(len=*), intent(in) :: prefix   ! 表示の接頭辞(例 "gwflow")
  character(len=*), intent(in) :: name     ! namelist 名(表示用)
  real, intent(in) :: val                  ! namelist の値
  real, intent(in) :: def                  ! 未指定時の既定値
  character(len=*), intent(in) :: unit     ! 単位(先頭に空白。無次元は "")
  real, intent(in), optional :: unset      ! 未指定の番兵(省略時 0.0)
  real :: eff
  real :: us
  logical :: isdef
  character(len=32) :: buf
  character(len=:), allocatable :: str
  us = 0.0
  if (present(unset)) us = unset
  if (us <= -9998.0) then
    isdef = (val <= us + 1.0)
  else
    isdef = (val == us)
  end if
  eff = val
  if (isdef) eff = def
  if (abs(eff) >= 1.0e5 .or. (abs(eff) < 1.0e-3 .and. eff /= 0.0)) then
    write(buf, '(es12.4)') eff
  else
    write(buf, '(f0.4)') eff
  end if
  buf = adjustl(buf)
  if (buf(1:1) == '.') buf = '0'//trim(buf)      ! gfortran の f0 は先頭 0 を省く
  if (buf(1:2) == '-.') buf = '-0'//trim(buf(2:))
  str = prefix//": "//name//" = "//trim(buf)//unit
  if (isdef) str = str//" (default)"
  call par_info(str)
end function
!=======================================================================
!=======================================================================
function str2sec(str, message, default_unit) result(t)
  character(len=*), intent(in) :: str        ! NNN.N[d day h hour m min s sec]
  character(len=*), intent(in) :: message    ! error message
  real, intent(in), optional :: default_unit ! 単位を省いた数値の単位 (s)。省略時は秒(1)
  real :: t                                  ! second
  character(:), allocatable :: s
  integer :: l, ll, ierr
  integer :: id, ih, im, is
  real :: c

  t = 0.0         ! 戻り値
  c = 1.0         ! 換算係数
  s = trim(str)   ! 文字列
  l = len(s)      ! 文字列長
  ll = 0          ! 数字の最後の位置
  ierr = 0

  id = index(s, "d")   ! 最初の"d"の位置
  ih = index(s, "h")   ! 最初の"h"の位置
  im = index(s, "m")   ! 最初の"m"の位置
  is = index(s, "s")   ! 最初の"s"の位置

  if (id > 0) then
    if (s(id:l) == "d" .or. s(id:l) == "day") then
      c = 60 * 60 * 24
      ll = id - 1
    else
      ierr = 1
    end if
  else if (ih > 0) then
    if (s(ih:l) == "h" .or. s(ih:l) == "hour") then
      c = 60 * 60
      ll = ih - 1
    else
      ierr = 1
    end if
  else if (im > 0) then
    if (s(im:l) == "m" .or. s(im:l) == "min") then
      c = 60
      ll = im - 1
    else
      ierr = 1
    end if
  else if (is > 0) then
    if (s(is:l) == "s" .or. s(is:l) == "sec") then
      ll = is - 1
    else
      ierr = 1
    end if
  else
    ll = l
    if (present(default_unit)) c = default_unit
  end if

  if (ierr > 0) then
    call par_stop(message//" (bad time unit): "//trim(s))
  end if

  if (isnumber(s(1:ll))) then
    read(s(1:ll), *) t
    t = t * c
  else
    call par_stop(message//" (not a number): "//trim(s))
  end if
end function str2sec


!-----------------------------------------------------------------------
!-----------------------------------------------------------------------
function isnumber(str) result(r)
  character(len=*), intent(in) :: str
  logical :: r
  integer :: i, l
  character :: c
  r = .false.
  l = len(trim(str))
  if (l < 1) return
  do i = 1, l
    c = str(i:i)
    if ((c >= "0" .and. c <= "9") .or. c == "." .or. c == " ") then
      r = .true.
    else
      r = .false.
      return
    end if
  end do
end function isnumber


!-----------------------------------------------------------------------
!-----------------------------------------------------------------------
pure function itoa(i) result(s)
  integer, intent(in) :: i
  character(:), allocatable :: s
  character(len=32) :: buf
  write(buf,'(i0)') i
  s = trim(buf)
end function itoa


!-----------------------------------------------------------------------
!-----------------------------------------------------------------------
pure function rtoa(r) result(s)
  real, intent(in) :: r
  character(:), allocatable :: s
  character(len=32) :: buf
  if (abs(r) >= 1.0e20 .and. abs(r) <= huge(r)) then
    write(buf,'(es18.9e3)') r     ! 桁数の多い値は f0.5 だと 32 文字に入らず、書くと異常終了する(§257)
  else
    write(buf,'(f0.5)') r
  end if
  s = trim(adjustl(buf))
end function rtoa


!-----------------------------------------------------------------------
! ES 書式で書く値の前処理(developer.md §4.3): 絶対値が 1e-99 より小さい
! 値を 0 にする。指数の桁数を指定しない ES 書式(es15.7 など)は、指数の
! 絶対値が 99 を超えると E を省いた 3 桁の指数(1.6125214-103)を書き、
! CSV として読めなくなる。倍精度の計算で、運ばれる量の数値拡散の裾が
! 合計・累積に入ったときに起きる(物理的には 0)。0・負のゼロ・NaN は
! そのまま返す。単精度の最小値(約 1e-45)は 2 桁の指数で書けるので、
! 単精度版は値を変えない
!-----------------------------------------------------------------------
elemental function es_out_r8(x) result(y)
  real(real64), intent(in) :: x
  real(real64) :: y
  y = x
  if (x /= 0.0_real64 .and. abs(x) < 1.0e-99_real64) y = 0.0_real64
end function es_out_r8

elemental function es_out_r4(x) result(y)
  real(real32), intent(in) :: x
  real(real32) :: y
  y = x
end function es_out_r4


!-----------------------------------------------------------------------
! 時刻の列などの値を、F 編集の書式 fdesc(例 'f15.3')で書いた文字列にする
! (developer.md §160.5)。値が幅に収まらず F 編集が * を並べるときは、同じ
! 小数の桁数の最小幅(例 f0.3)で書き直す(幅が広がり、全桁が残る)。幅に
! 収まる値は、fdesc で直接書いたときと同じ文字列(先頭の空白を含む)になる。
! fdesc は 'f<幅>.<小数の桁数>' の形
!-----------------------------------------------------------------------
pure function ftoa_fit_r8(x, fdesc) result(s)
  real(real64), intent(in) :: x
  character(len=*), intent(in) :: fdesc
  character(:), allocatable :: s
  character(len=400) :: buf   ! 倍精度の最大値も f0.<小数の桁数> で入る長さ
  character(len=32) :: fmt
  fmt = '('//trim(fdesc)//')'
  write(buf, fmt) x
  if (index(buf, '*') > 0) then
    fmt = '(f0'//fdesc(index(fdesc, '.'):len_trim(fdesc))//')'
    write(buf, fmt) x
  end if
  s = trim(buf)
end function ftoa_fit_r8

pure function ftoa_fit_r4(x, fdesc) result(s)
  real(real32), intent(in) :: x
  character(len=*), intent(in) :: fdesc
  character(:), allocatable :: s
  character(len=400) :: buf
  character(len=32) :: fmt
  fmt = '('//trim(fdesc)//')'
  write(buf, fmt) x
  if (index(buf, '*') > 0) then
    fmt = '(f0'//fdesc(index(fdesc, '.'):len_trim(fdesc))//')'
    write(buf, fmt) x
  end if
  s = trim(buf)
end function ftoa_fit_r4


!----------------------------------------------------------------------
! 暦(グレゴリオ暦)とユリウス通日の相互変換(Fliegel & Van Flandern。
! 整数演算・うるう年規則込み。往復・2100年平年を Python 対照で検証済み。§27)
!----------------------------------------------------------------------
pure function ymd_to_jdn(y, mo, d) result(jdn)
  integer, intent(in) :: y, mo, d
  integer :: jdn
  integer :: a
  a = (mo - 14) / 12
  jdn = (1461 * (y + 4800 + a)) / 4 + (367 * (mo - 2 - 12 * a)) / 12 &
        - (3 * ((y + 4900 + a) / 100)) / 4 + d - 32075
end function

pure subroutine jdn_to_ymd(jdn, y, mo, d)
  integer, intent(in) :: jdn
  integer, intent(out) :: y, mo, d
  integer :: l, n, i, j
  l = jdn + 68569
  n = (4 * l) / 146097
  l = l - (146097 * n + 3) / 4
  i = (4000 * (l + 1)) / 1461001
  l = l - (1461 * i) / 4 + 31
  j = (80 * l) / 2447
  d = l - (2447 * j) / 80
  l = j / 11
  mo = j + 2 - 12 * l
  y = 100 * (n - 49) + i + l
end subroutine


!----------------------------------------------------------------------
! 日時文字列の解析("YYYY-MM-DD" または "YYYY-MM-DD hh:mm"。
! 区切りは - : / 可)。jdn = その日のユリウス通日、sec = 日内秒
!----------------------------------------------------------------------
subroutine parse_datetime(str, jdn, sec, message)
  character(len=*), intent(in) :: str
  integer, intent(out) :: jdn
  real, intent(out) :: sec
  character(len=*), intent(in) :: message
  character(len=len(str)) :: buf
  integer :: y, mo, d, hh, mi, k, ios
  buf = str
  do k = 1, len_trim(buf)
    if (buf(k:k) == '-' .or. buf(k:k) == ':' .or. buf(k:k) == '/') buf(k:k) = ' '
  end do
  hh = 0
  mi = 0
  read(buf, *, iostat=ios) y, mo, d, hh, mi
  if (ios /= 0) then
    hh = 0
    mi = 0
    read(buf, *, iostat=ios) y, mo, d
    if (ios /= 0) call par_stop(message//" (unreadable date): "//trim(str))
  end if
  if (mo < 1 .or. mo > 12 .or. d < 1 .or. d > 31 .or. &
      hh < 0 .or. hh > 23 .or. mi < 0 .or. mi > 59) then
    call par_stop(message//" (out of range): "//trim(str))
  end if
  jdn = ymd_to_jdn(y, mo, d)
  sec = real(hh) * 3600.0 + real(mi) * 60.0
end subroutine


end module
