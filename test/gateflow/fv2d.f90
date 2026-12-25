!======================================================================
! fv2d: 水平で摩擦のない床の 2 次元浅水流を、有限体積法で解く
!
!   test/gateflow の比べる相手を作る(make_ref.py が呼ぶ)。ENCflow とは独立の実装で、計算本体のコードは使わない。
!     ./fv2d CASE.nml
!   - 未知数はセルの水深と 2 方向の単位幅流量(正方形の格子)
!   - セルの中の分布は MUSCL の 1 次式。勾配の制限は van Leer (1979) の調和平均
!   - 面の流束は HLLC(Toro 2001)
!   - 時間は 2 段の Runge–Kutta(予測値と修正値の平均)。時間刻みは Courant 数 cfl から毎ステップ決める
!   - マスクが 0 のセルは壁。壁の面では、法線の流速を反転した鏡像を向こう側に置く
!   - 左端の面から、流量 q を開いたセルに均等に与える(q = 0 なら壁と同じ)。右端の面は自由流出(勾配 0)
!   出力: 標準出力に、区間 xm1 < x < xm2 の平均の水深(時刻 tend/2 と tend)。fn_out があれば、行 1 の水深
!======================================================================
program fv2d
  use iso_fortran_env, only: real64
  implicit none
  integer, parameter :: r8 = real64
  real(r8), parameter :: g = 9.8_r8
  real(r8), parameter :: eps = 1.0e-7_r8       ! これより浅い面は乾いているとみなす (m)
  integer :: nx = 0, ny = 0
  real(r8) :: dx = 0.1_r8                      ! 格子 (m)
  real(r8) :: q = 0.0_r8                       ! 左端の流量 (m3/s)
  real(r8) :: tend = 60.0_r8                   ! 終了時刻 (s)
  real(r8) :: cfl = 0.45_r8
  real(r8) :: hl0 = 0.4_r8, hr0 = 0.0_r8       ! x < xsplit と x > xsplit の初期水深 (m)
  real(r8) :: xsplit = 0.0_r8
  real(r8) :: xm1 = 0.0_r8, xm2 = 0.0_r8       ! 平均の水深を測る区間 (m)
  character(256) :: fn_mask = 'mask.txt', fn_out = ''
  namelist /fv/ nx, ny, dx, q, tend, cfl, hl0, hr0, xsplit, xm1, xm2, fn_mask, fn_out
  real(r8), allocatable :: h(:,:), a(:,:), b(:,:)       ! 水深、x・y 方向の単位幅流量
  real(r8), allocatable :: h1(:,:), a1(:,:), b1(:,:)    ! 予測値
  real(r8), allocatable :: r(:,:,:)                     ! 時間変化率
  integer, allocatable :: m(:,:)                        ! 1: 水の入るセル、0: 壁
  character(256) :: fn_nml
  real(r8) :: t, dt, smax, qin, hhalf
  integer :: i, j, u
  logical :: half

  call get_command_argument(1, fn_nml)
  open(newunit=u, file=fn_nml, status='old', action='read')
  read(u, nml=fv)
  close(u)
  allocate(m(0:nx+1,0:ny+1), source = 0)
  allocate(h(0:nx+1,0:ny+1), a(0:nx+1,0:ny+1), b(0:nx+1,0:ny+1), source = 0.0_r8)
  allocate(h1(0:nx+1,0:ny+1), a1(0:nx+1,0:ny+1), b1(0:nx+1,0:ny+1), r(3,nx,ny), source = 0.0_r8)
  open(newunit=u, file=fn_mask, status='old', action='read')
  do j = 1, ny
    read(u, *) m(1:nx,j)
  end do
  close(u)
  qin = q / (count(m(1,1:ny) > 0) * dx)
  do j = 1, ny
    do i = 1, nx
      if (m(i,j) > 0) h(i,j) = merge(hl0, hr0, (i - 0.5_r8) * dx < xsplit)
    end do
  end do

  t = 0
  half = .false.
  hhalf = 0
  do while (t < tend)
    call rates(h, a, b, r, smax)
    dt = min(cfl * dx / smax, tend - t)
    call advance(h, a, b, r, dt, h1, a1, b1)
    call rates(h1, a1, b1, r, smax)
    call advance(h1, a1, b1, r, dt, h1, a1, b1)
    !$omp parallel do default(none) shared(h, a, b, h1, a1, b1, nx, ny) private(i, j)
    do j = 1, ny
      do i = 1, nx
        h(i,j) = (h(i,j) + h1(i,j)) / 2
        a(i,j) = (a(i,j) + a1(i,j)) / 2
        b(i,j) = (b(i,j) + b1(i,j)) / 2
      end do
    end do
    !$omp end parallel do
    t = t + dt
    if (.not. half .and. t >= tend / 2) then
      half = .true.
      hhalf = mean_depth()
    end if
  end do
  print '(2f12.8)', hhalf, mean_depth()
  if (fn_out /= '') then
    open(newunit=u, file=fn_out, status='replace', action='write')
    do i = 1, nx
      write(u, '(3es16.8)') (i - 0.5_r8) * dx, h(i,1), a(i,1)
    end do
    close(u)
  end if

contains

  ! 区間 xm1 < x < xm2 の平均の水深
  function mean_depth() result(res)
    real(r8) :: res
    integer :: i, j, n
    res = 0
    n = 0
    do j = 1, ny
      do i = 1, nx
        if (m(i,j) == 0) cycle
        if ((i - 0.5_r8) * dx < xm1 .or. (i - 0.5_r8) * dx > xm2) cycle
        res = res + h(i,j)
        n = n + 1
      end do
    end do
    res = res / max(n, 1)
  end function

  ! 時間変化率 r を dt だけ進める
  subroutine advance(h, a, b, r, dt, h2, a2, b2)
    real(r8), intent(in) :: h(0:,0:), a(0:,0:), b(0:,0:), r(:,:,:), dt
    real(r8), intent(inout) :: h2(0:,0:), a2(0:,0:), b2(0:,0:)
    integer :: i, j
    real(r8) :: hn, an, bn
    !$omp parallel do default(none) shared(h, a, b, r, dt, h2, a2, b2, nx, ny, m) private(i, j, hn, an, bn)
    do j = 1, ny
      do i = 1, nx
        if (m(i,j) == 0) cycle
        hn = max(h(i,j) + dt * r(1,i,j), 0.0_r8)
        an = a(i,j) + dt * r(2,i,j)
        bn = b(i,j) + dt * r(3,i,j)
        if (hn <= 1.0e-6_r8) then
          an = 0
          bn = 0
        end if
        h2(i,j) = hn
        a2(i,j) = an
        b2(i,j) = bn
      end do
    end do
    !$omp end parallel do
  end subroutine

  ! 時間変化率(x 方向の列と y 方向の列を順に掃く)と、波の最大の速さ
  subroutine rates(h, a, b, r, smax)
    real(r8), intent(in) :: h(0:,0:), a(0:,0:), b(0:,0:)
    real(r8), intent(out) :: r(:,:,:), smax
    real(r8), dimension(0:max(nx,ny)+1) :: hs, un, ut
    real(r8) :: f(3,0:max(nx,ny)), s
    integer :: ms(0:max(nx,ny)+1)
    integer :: i, j
    smax = 1.0e-6_r8
    !$omp parallel default(none) shared(h, a, b, r, nx, ny, m, dx, qin) &
    !$omp   private(i, j, hs, un, ut, ms, f, s) reduction(max:smax)
    !$omp do
    do j = 1, ny
      ms(0:nx+1) = m(0:nx+1,j)
      do i = 1, nx
        call velocities(h(i,j), a(i,j), b(i,j), hs(i), un(i), ut(i))
      end do
      call faces(nx, hs, un, ut, ms, .true., qin, f, s)
      smax = max(smax, s)
      do i = 1, nx
        r(1,i,j) = -(f(1,i) - f(1,i-1)) / dx
        r(2,i,j) = -(f(2,i) - f(2,i-1)) / dx
        r(3,i,j) = -(f(3,i) - f(3,i-1)) / dx
      end do
    end do
    !$omp end do
    !$omp do
    do i = 1, nx
      ms(0:ny+1) = m(i,0:ny+1)
      do j = 1, ny
        call velocities(h(i,j), b(i,j), a(i,j), hs(j), un(j), ut(j))
      end do
      call faces(ny, hs, un, ut, ms, .false., 0.0_r8, f, s)
      smax = max(smax, s)
      do j = 1, ny
        r(1,i,j) = r(1,i,j) - (f(1,j) - f(1,j-1)) / dx
        r(3,i,j) = r(3,i,j) - (f(2,j) - f(2,j-1)) / dx
        r(2,i,j) = r(2,i,j) - (f(3,j) - f(3,j-1)) / dx
      end do
    end do
    !$omp end do
    !$omp end parallel
  end subroutine

  pure subroutine velocities(h, qn, qt, hs, un, ut)
    real(r8), intent(in) :: h, qn, qt
    real(r8), intent(out) :: hs, un, ut
    hs = h
    un = 0
    ut = 0
    if (h > 1.0e-6_r8) then
      un = qn / h
      ut = qt / h
    end if
  end subroutine

  ! 1 列の面の流束 f(1:3,0:n)(質量、法線の運動量、接線の運動量)
  !   ends が真の列(x 方向)は、面 0 から単位幅流量 qi を与え、面 n は自由流出。偽の列の両端は壁
  subroutine faces(n, h, u, v, m, ends, qi, f, smax)
    integer, intent(in) :: n, m(0:)
    real(r8), intent(in) :: h(0:), u(0:), v(0:), qi
    logical, intent(in) :: ends
    real(r8), intent(out) :: f(3,0:max(nx,ny)), smax
    real(r8), dimension(0:n) :: hl, ul, vl, hr, ur, vr       ! 面の左・右の値
    real(r8) :: sh, su, sv
    integer :: i
    logical :: wl, wr
    smax = 0
    f(:,0:n) = 0
    hl = 0; ul = 0; vl = 0; hr = 0; ur = 0; vr = 0
    do i = 1, n
      if (m(i) == 0) cycle
      ! 勾配(壁の側は鏡像との差。流入・流出の端のセルは 0)
      sh = 0; su = 0; sv = 0
      if (.not. (ends .and. (i == 1 .or. i == n))) then
        wl = m(i-1) == 0
        wr = m(i+1) == 0
        if (.not. wl .and. .not. wr) then
          sh = limited(h(i) - h(i-1), h(i+1) - h(i))
          su = limited(u(i) - u(i-1), u(i+1) - u(i))
          sv = limited(v(i) - v(i-1), v(i+1) - v(i))
        else if (wl .and. .not. wr) then
          su = limited(2 * u(i), u(i+1) - u(i))
        else if (wr .and. .not. wl) then
          su = limited(u(i) - u(i-1), -2 * u(i))
        end if
      end if
      hl(i) = h(i) + sh / 2;  ul(i) = u(i) + su / 2;  vl(i) = v(i) + sv / 2
      hr(i-1) = h(i) - sh / 2;  ur(i-1) = u(i) - su / 2;  vr(i-1) = v(i) - sv / 2
    end do
    do i = 0, n
      if (i == 0 .and. ends) then
        if (m(1) == 0) cycle
        f(1,0) = qi
        f(2,0) = g * h(1)**2 / 2
        if (h(1) > 1.0e-6_r8) f(2,0) = f(2,0) + qi**2 / h(1)
        cycle
      end if
      if (i == n .and. ends) then
        hr(n) = hl(n); ur(n) = ul(n); vr(n) = vl(n)
      else if (m(i) == 0 .and. m(i+1) == 0) then
        cycle
      else if (m(i) == 0) then
        hl(i) = hr(i); ul(i) = -ur(i); vl(i) = vr(i)
      else if (m(i+1) == 0) then
        hr(i) = hl(i); ur(i) = -ul(i); vr(i) = vl(i)
      end if
      call hllc(hl(i), ul(i), vl(i), hr(i), ur(i), vr(i), f(:,i), smax)
    end do
  end subroutine

  ! van Leer の調和平均の制限
  pure function limited(p, q) result(s)
    real(r8), intent(in) :: p, q
    real(r8) :: s
    s = 0
    if (p * q > 0) s = 2 * p * q / (p + q)
  end function

  ! HLLC の流束(乾いた側の波の速さは、水のない床へ進む膨張波の先端)
  pure subroutine hllc(hl, ul, vl, hr, ur, vr, f, smax)
    real(r8), intent(in) :: hl, ul, vl, hr, ur, vr
    real(r8), intent(out) :: f(3)
    real(r8), intent(inout) :: smax
    real(r8) :: cl, cr, us, cs, sl, sr, den, sm, pl, pr
    f = 0
    if (hl <= eps .and. hr <= eps) return
    cl = sqrt(g * max(hl, 0.0_r8))
    cr = sqrt(g * max(hr, 0.0_r8))
    us = (ul + ur) / 2 + cl - cr
    cs = max((cl + cr) / 2 + (ul - ur) / 4, 0.0_r8)
    sl = ur - 2 * cr
    if (hl > eps) sl = min(ul - cl, us - cs)
    sr = ul + 2 * cl
    if (hr > eps) sr = max(ur + cr, us + cs)
    pl = hl * ul**2 + g * hl**2 / 2
    pr = hr * ur**2 + g * hr**2 / 2
    if (sl >= 0) then
      f(1) = hl * ul
      f(2) = pl
    else if (sr <= 0) then
      f(1) = hr * ur
      f(2) = pr
    else
      f(1) = (sr * hl * ul - sl * hr * ur + sl * sr * (hr - hl)) / (sr - sl)
      f(2) = (sr * pl - sl * pr + sl * sr * (hr * ur - hl * ul)) / (sr - sl)
    end if
    den = hr * (ur - sr) - hl * (ul - sl)                    ! 接触面の速さ sm(接線の運動量の風上の向き)
    sm = 0
    if (abs(den) > 1.0e-12_r8) sm = (sl * hr * (ur - sr) - sr * hl * (ul - sl)) / den
    f(3) = f(1) * merge(vl, vr, sm >= 0)
    smax = max(smax, abs(sl), abs(sr))
  end subroutine
end program
