!======================================================================
! 平衡二次流の河床近傍の横断流速比 r = N* h κ(developer.md §84.3)
!   湾曲した流れの河床近くの横断流速と主流速の比を、水深平均の流速場の流線の曲率 κ から
!   Engelund(1974)の平衡二次流の関係 r = N* h κ(係数は Asahi ら 2013 の式 (18))で求める。
!   掃流砂の向きの補正(m_geomorph の f_secflow)が使う。
!   係数を状態や流れのモジュールにも持たせられるように、本モジュールは m_state を使わず、
!   水深・流速の配列を引数で受ける(依存は m_sysparam・m_geoinfo・m_parallel だけ)
!======================================================================
module m_secflow
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_parallel, only : dcp
  implicit none
  private
  public :: t_secflow
  public :: secflow_ratio

  ! 係数(namelist の sec_nstar・sec_rmax・sec_vmin。検証と設定は m_geomorph の init)
  type t_secflow
    real :: nstar = 0.0              ! N*
    real :: rmax = 1.0               ! |r| の上限
    real :: vmin = 0.0               ! 曲率評価の最小流速 (m/s)
  end type

contains

!----------------------------------------------------------------------
! 平衡二次流の河床近傍の横断流速比 r = N* h κ(§84.3)
!   κ = n̂·[(t̂·∇)t̂] = (u² v_x − v² u_y + u v (v_y − u_x)) / |V|³ は水深平均
!   流速場の幾何学的な流線曲率(左曲がり正。κ n̂ は曲率中心向きなので
!   r n̂ は常に湾曲内側 = 座標系の向きによらない)。
!   流速の勾配は 4 近傍がすべて有効な湿潤セル(x>0, sw<=0, h>dd)のときだけ
!   中央差分で評価し、それ以外(河岸沿い・開境界列・水際)は r = 0 とする。
!   片側差分や乾いた近傍(u=0)を使うと河岸沿い・境界列に偽の曲率が立ち、
!   横断流砂の発散で穴が育つ(実検出: 直線水路の自由流出列で 4.8 m)。
!   評価は湿潤(h > dd)かつ |V| > vmin のセルのみ、|r| <= rmax で打ち切る。
!   読み: h・u・v・vv の自帯 js..je と 4 近傍(帯±ハロの配列。近傍の行のハロは呼び出し側が
!   交換しておく)。書き: 自帯 js..je の r(全セル。不活性は 0)。ハロ交換は呼び出し側。
!   呼ぶのは掃流砂の calc_fluvial(m_geomorph_fluvial)と混合粒径の calc_fluvial_bmix(m_geomorph_bedmix)
!----------------------------------------------------------------------
subroutine secflow_ratio(sec, p, g, h, u, v, vv, r)
  type(t_secflow), intent(in) :: sec
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: h(dcp%ish:, dcp%jsh:)
  real, intent(in) :: u(dcp%ish:, dcp%jsh:)
  real, intent(in) :: v(dcp%ish:, dcp%jsh:)
  real, intent(in) :: vv(dcp%ish:, dcp%jsh:)
  real, intent(inout) :: r(dcp%ish:, dcp%jsh:)
  integer :: i, j
  real :: ux, uy, vx, vy, kap, rr

  !$omp parallel do schedule(static) private(i, j, ux, uy, vx, vy, kap, rr) &
  !$omp   default(none) shared(dcp, g, h, u, v, vv, p, sec, r)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      rr = 0.0
      if (g%x(i,j) > 0) then
        if (g%sw(i,j) <= 0 .and. h(i,j) > p%dd .and. vv(i,j) > sec%vmin) then
          if (wet4(p, g, h, i, j)) then
            ux = (u(i+1,j) - u(i-1,j)) / (2 * g%dx)
            vx = (v(i+1,j) - v(i-1,j)) / (2 * g%dx)
            uy = (u(i,j+1) - u(i,j-1)) / (2 * g%dy)
            vy = (v(i,j+1) - v(i,j-1)) / (2 * g%dy)
            kap = (u(i,j)**2 * vx - v(i,j)**2 * uy &
                   + u(i,j) * v(i,j) * (vy - ux)) / vv(i,j)**3
            rr = sec%nstar * h(i,j) * kap
            rr = max(-sec%rmax, min(sec%rmax, rr))
          end if
        end if
      end if
      r(i,j) = rr
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 4 近傍(j − 1, j + 1, i − 1, i + 1)がすべて有効な湿潤セルか(近傍マスクの読みは x 番兵ガードの内側で)
!----------------------------------------------------------------------
pure function wet4(p, g, h, i, j) result(ok)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: h(dcp%ish:, dcp%jsh:)
  integer, intent(in) :: i, j
  logical :: ok
  integer :: k, in, jn
  integer, parameter :: di(1:4) = [0, 0, -1, 1]
  integer, parameter :: dj(1:4) = [-1, 1, 0, 0]
  ok = .true.
  do k = 1, 4
    in = i + di(k); jn = j + dj(k)
    if (g%x(in,jn) <= 0) then
      ok = .false.; return
    end if
    if (g%sw(in,jn) > 0 .or. h(in,jn) <= p%dd) then
      ok = .false.; return
    end if
  end do
end function

end module m_secflow
