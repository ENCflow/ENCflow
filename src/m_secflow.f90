!======================================================================
! 平衡二次流の河床近傍の横断流速比 r = N* h κ(developer.md §84.3・§181)
!   湾曲した流れの河床近くの横断流速と主流速の比を、水深平均の流速場の流線の曲率 κ から
!   Engelund(1974)の平衡二次流の関係 r = N* h κ(係数は Asahi ら 2013 の式 (18))で求める。
!   掃流砂の向きの補正(m_geomorph の f_secflow)と、浮遊砂の二次流の輸送(susp_secflow。
!   m_swflow_enc の浮遊砂の移流が使う。§181)が使う。
!   sec_sat = 1 では、急な湾曲で二次流が曲率に比例して強くならない飽和を、Blanckaert・de Vriend(2010)の
!   非線形の補正係数 f(β) で表す(§182)。
!   係数を状態や流れのモジュールにも持たせられるように、本モジュールは m_state を使わず、
!   水深・流速の配列を引数で受ける(依存は m_sysparam・m_geoinfo・m_parallel だけ)
!======================================================================
module m_secflow
  use, intrinsic :: iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_parallel, only : dcp
  implicit none
  private
  public :: t_secflow
  public :: secflow_ratio
  public :: secflow_alpha
  public :: secflow_susp

  real, parameter :: vkarman = 0.4   ! カルマン定数(浮遊砂の鉛直拡散係数 ε = c_k κ u* h の κ。藤井ら 2009 の式 (9))
  ! 二次流の飽和の補正 f(β) = [1 + (β/β_s)^m]^(−2/m) の β_s と m(Blanckaert・de Vriend 2010 の図 2b の曲線
  ! α_τ∞/α_τ0 を読み取った 32 点への独自の当てはめ。差は相対 4 % 以内、絶対 0.02 以内。§182)
  real, parameter :: bsat = 0.765
  real, parameter :: msat = 4.5
  real, parameter :: bsat4 = bsat**4

  ! 係数(namelist の sec_nstar・sec_rmax・sec_vmin。検証と設定は m_geomorph の init)
  type t_secflow
    real :: nstar = 0.0              ! N*
    real :: rmax = 1.0               ! |r| の上限
    real :: vmin = 0.0               ! 曲率評価の最小流速 (m/s)
    integer :: sat = 0               ! 急な湾曲での二次流の飽和(0: 線形のまま, 1: 非線形の補正 f(β)。§182)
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
!   sat = 1 では打ち切りの前に飽和の補正 f(β)(secflow_satf)を掛ける(§182)。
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
            if (sec%sat > 0 .and. kap /= 0.0) rr = rr * secflow_satf(p, g, h, u, v, vv, kap, i, j)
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
! 急な湾曲での二次流の飽和の補正 f(β)(sec_sat = 1。Blanckaert・de Vriend 2010。§182)
!   線形の r = N* h κ に掛ける。β は曲げの指標(同論文の式 (16))
!     β = C_f^(−0.275) (h κ)^(1/2) (α_U + 1)^(1/4)
!   C_f = g n²/h^(1/3) は摩擦係数(マニング則。水深の下限 dv は secflow_susp の u* と同じ)、α_U = (R/U) ∂U/∂n
!   は主流速 U = |V| の横断の勾配の比(n は曲率中心から外向き。強制渦で 1、自由渦で −1。論文の α_s を、浮遊砂の
!   係数 α_s と区別してこう書く)。α_U < −1 は (α_U + 1) を 0 とする(β = 0 で補正なし)。
!   f(β) = [1 + (β/β_s)^m]^(−2/m)、β_s = 0.765・m = 4.5 は同論文の図 2b の河床のせん断の向きの補正
!   α_τ∞/α_τ0 の曲線への独自の当てはめ。β ≪ β_s で 1(線形のまま)、大きい β で β_s²/β² になり、r は曲率に
!   よらない値 N* β_s² C_f^0.55/(α_U + 1)^(1/2) に近づく(飽和)。
!   (β/β_s)^4 = C_f^(−1.1) (h κ)² (α_U + 1)/β_s^4 で、(h κ)² (α_U + 1) = h² κ (κ + κ α_U)、
!   κ α_U = (v ∂U/∂x − u ∂U/∂y)/U² と書いて κ で割らない(κ → 0 で桁あふれしない)。
!   ∂U/∂x・∂U/∂y は κ と同じ中央差分(呼ぶのは 4 近傍がすべて有効な湿潤セルだけ。vv の 4 近傍を読む)。
!   摩擦のない流れ(n = 0)は鉛直の流速分布が二次流を生まないので f = 0
!----------------------------------------------------------------------
pure function secflow_satf(p, g, h, u, v, vv, kap, i, j) result(f)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: h(dcp%ish:, dcp%jsh:)
  real, intent(in) :: u(dcp%ish:, dcp%jsh:)
  real, intent(in) :: v(dcp%ish:, dcp%jsh:)
  real, intent(in) :: vv(dcp%ish:, dcp%jsh:)
  real, intent(in) :: kap
  integer, intent(in) :: i, j
  real :: f
  real :: cf, spx, spy, kau, x
  cf = p%gg * g%rn(i,j)**2 / max(h(i,j), p%dv)**(1.0/3.0)
  if (cf <= 0.0) then
    f = 0.0
    return
  end if
  spx = (vv(i+1,j) - vv(i-1,j)) / (2 * g%dx)
  spy = (vv(i,j+1) - vv(i,j-1)) / (2 * g%dy)
  kau = (v(i,j) * spx - u(i,j) * spy) / vv(i,j)**2
  x = cf**(-1.1) * h(i,j)**2 * max(kap * (kap + kau), 0.0) / bsat4      ! (β/β_s)^4
  f = 1.0
  if (x > 0.0) f = (1.0 + x**(0.25 * msat))**(-2.0 / msat)
end function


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

!----------------------------------------------------------------------
! 浮遊砂の二次流の輸送の係数 α_s = 1 − 2 (1/a − 1/(e^a − 1))(藤井ら 2009 の式 (8)〜(10)。§181)
!   濃度の鉛直分布 c ∝ exp(−a ζ)(ζ = z/h。鉛直拡散係数 ε = c_k κ u* h が水深方向に一様なときの
!   平衡の分布で、a = w_f h/ε = w_f/(c_k κ u*))と、河床で r U・水深平均で 0・水面で −r U の
!   直線の二次流の分布(独自の簡略化)の積を水深で積分した浮遊砂の横断輸送を、r U C h で割った値。
!   C は水深平均濃度。a → 0(一様な濃度)で 0、a → ∞(河床に集中)で 1。
!   1/a − 1/(e^a − 1) は小さい a で桁落ちするので、a < 1e-2 は級数 a/6 − a³/360(次の項は相対 4e-12 未満)、
!   a > 40 は 1 − 2/a(e^−40 は 4e-18。e^a の桁あふれも避ける)で求める。計算は倍精度(単精度の実行でも)
!----------------------------------------------------------------------
pure function secflow_alpha(a) result(al)
  real, intent(in) :: a
  real :: al
  real(real64) :: ad
  if (a <= 0.0) then
    al = 0.0
    return
  end if
  ad = real(a, real64)
  if (ad < 1.0e-2_real64) then
    al = real(ad / 6.0_real64 - ad**3 / 360.0_real64)
  else if (ad > 40.0_real64) then
    al = real(1.0_real64 - 2.0_real64 / ad)
  else
    al = real(1.0_real64 - 2.0_real64 * (1.0_real64 / ad - 1.0_real64 / (exp(ad) - 1.0_real64)))
  end if
end function


!----------------------------------------------------------------------
! 浮遊砂の二次流の輸送の横断流速比 r_s = α_s r(§181)
!   r = N* h κ(secflow_ratio)に、濃度の鉛直分布から求めた係数 α_s(secflow_alpha)を掛ける。
!   浮遊砂は水深平均の流速 (u, v) に加えて r_s (−v, u)(湾曲の内側向き。r n̂ |V| と同じ向き)で動く。
!   a = w_f/(c_k κ u*) の摩擦速度は u* = √(g n² |V|²/h^(1/3))(マニング則。水深の下限 dv は浮遊砂の
!   巻き上げ calc_suspend と同じ。斜面に沿うせん断の補正 §93 は掛けない)。u* = 0 のセルは r = 0。
!   読み: secflow_ratio と同じ(h・u・v・vv の自帯と 4 近傍)と自帯の g%rn。書き: 自帯 js..je の rs
!   (全セル。不活性は 0)。ハロ交換は呼び出し側。呼ぶのは m_swflow_enc の浮遊砂の移流の準備(sedsec_prepare)
!----------------------------------------------------------------------
subroutine secflow_susp(sec, ck, wf, p, g, h, u, v, vv, rs)
  type(t_secflow), intent(in) :: sec
  real, intent(in) :: ck                 ! 鉛直拡散係数の係数 c_k(ε = c_k κ u* h)
  real, intent(in) :: wf                 ! 沈降速度 w_f (m/s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: h(dcp%ish:, dcp%jsh:)
  real, intent(in) :: u(dcp%ish:, dcp%jsh:)
  real, intent(in) :: v(dcp%ish:, dcp%jsh:)
  real, intent(in) :: vv(dcp%ish:, dcp%jsh:)
  real, intent(inout) :: rs(dcp%ish:, dcp%jsh:)
  integer :: i, j
  real :: hh, us

  call secflow_ratio(sec, p, g, h, u, v, vv, rs)
  !$omp parallel do schedule(static) private(i, j, hh, us) &
  !$omp   default(none) shared(dcp, g, h, vv, p, ck, wf, rs)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (rs(i,j) == 0.0) cycle
      hh = max(h(i,j), p%dv)
      us = sqrt(p%gg * g%rn(i,j)**2 * vv(i,j)**2 / hh**(1.0/3.0))
      if (us > 0.0) then
        rs(i,j) = secflow_alpha(wf / (ck * vkarman * us)) * rs(i,j)
      else
        rs(i,j) = 0.0
      end if
    end do
  end do
  !$omp end parallel do
end subroutine

end module m_secflow
