!======================================================================
! m_sedform: 浮遊砂の平衡濃度式・沈降速度式・沈降の係数 β(葉モジュール。m_* への依存なし)
!   m_geomorph_suspend(E-D)と m_boundary(区間流入の平衡濃度給砂 inflow_cs_eq。
!   §84.9)が同じ式を使うために切り出した(m_boundary → m_geomorph の依存を
!   作ると m_geomorph → m_swflow_enc → m_boundary と循環するため、両者が
!   参照する葉モジュールに置く)。このモジュールは式と係数の型 t_ceqpar だけを
!   持ち、状態を持たない。係数の値は、geomorph の init_suspend が
!   m_boundary_set_ceq でそのインスタンスの t_boundary に登録する(§167)。
!   板倉・岸の浮上量式の定数は原式の値(実践河川水理学(iRIC)第4章 式(3)-(5)。
!   原典: 板倉忠興, 土木試験所報告 第83号, 1984)で namelist にしない。
!======================================================================
module m_sedform
  use, intrinsic :: iso_fortran_env, only : real64
  implicit none
  private
  public :: t_ceqpar, sed_ceq, sed_ceq_itakura, sed_ceq_vanrijn, sed_cbar_river, sed_rubey_wf, sed_beta_prof

  type t_ceqpar
    integer :: form = 1              ! 平衡濃度式(1: 超過掃流力線形, 2: 板倉・岸, 3: van Rijn の巻き上げ関数,
                                     !   4: 川の流砂量の式。4 は掃流力でなく流速と水深から sed_cbar_river で求める)
    real :: esa = 0.0                ! 線形式の係数(3 では巻き上げ関数の α、4 では流砂量の式の α)
    real :: stausc = 0.05            ! 浮遊の限界無次元掃流力
    real :: sgrav = 1.65             ! 土粒子の水中比重
    real :: d50 = 0.0                ! 浮遊砂の代表粒径 (m)
    real :: wf = 0.0                 ! 沈降速度 (m/s)
    real :: gg = 9.8                 ! 重力加速度
    real :: rns = huge(1.0)          ! 砂粒の粗度(sed_rn。huge = 使わない。§212)
    logical :: bprof = .false.       ! 沈降の係数 β を濃度の指数分布から求める(f_suspbeta = 1。§212)
    real :: ck = 0.2                 ! β の鉛直拡散係数 ε = c_k κ u* h の c_k(bprof のとき)
  end type

  real, parameter :: vkarman = 0.4       ! カルマン定数(β の ε = c_k κ u* h。m_secflow の α_s と同じ値)
  real, parameter :: abeta_max = 1.0e6   ! β の a = w_f/(c_k κ u*) の数値の上限(u* → 0 の桁あふれを避ける。独自)

  real, parameter :: nu_w = 1.0e-6       ! 水の動粘性係数 (m2/s。Rubey 式と van Rijn の D*)

  real, parameter :: ik_k = 0.008        ! K
  real, parameter :: ik_alpha = 0.14     ! α*
  real, parameter :: ik_bstar = 0.143    ! B*
  real, parameter :: ik_eta0 = 0.5       ! η0

contains

! 平衡濃度(浸食レート E = wf・ceq に相当する濃度換算)。掃流力 τ* で決まる式(form = 1〜3)だけ
pure function sed_ceq(par, taus) result(ceq)
  type(t_ceqpar), intent(in) :: par
  real, intent(in) :: taus
  real :: ceq
  ceq = 0.0
  if (par%form == 1) then
    if (taus > par%stausc) ceq = par%esa * (taus / par%stausc - 1.0)
  else if (par%form == 3) then
    ceq = sed_ceq_vanrijn(par%sgrav, par%gg, par%d50, par%wf, par%esa, par%stausc, taus)
  else
    ceq = sed_ceq_itakura(par%sgrav, par%gg, par%d50, par%wf, taus)
  end if
end function


! 板倉・岸(ceq = q_su / wf)
pure function sed_ceq_itakura(sgrav, gg, d50, wf, taus) result(ceq)
  real, intent(in) :: sgrav, gg, d50, wf
  real, intent(in) :: taus    ! 無次元掃流力 τ*
  real :: ceq
  real :: ap, ratio, omega, ustar, qsu
  real, parameter :: pi = acos(-1.0)

  ceq = 0.0
  ! 非正規化数の τ* は 0 と同じに扱う(B*/τ* がオーバーフローするため。-Ofast の
  ! ビルドが非正規化数を 0 とみなすのと同じ扱い。正規化数なら B*/τ* は収まる。§142.6)
  if (taus < tiny(taus)) return
  ap = ik_bstar / taus - 1.0 / ik_eta0
  if (ap > 20.0) return
  ratio = exp(-ap**2) / (sqrt(pi) * erfc(ap))
  omega = taus / ik_bstar * ratio + taus / (ik_bstar * ik_eta0) - 1.0
  ustar = sqrt(taus * sgrav * gg * d50)
  qsu = ik_k * (ik_alpha / (sgrav + 1.0) &
                * (sgrav * gg * d50 / ustar) * omega - wf)
  ceq = max(qsu, 0.0) / wf
end function


!----------------------------------------------------------------------
! van Rijn の巻き上げ関数(強い流れの減衰つき。f_esform = 3。§214)。ceq = E/(ρ_s w_f)
!   E/ρ_s = α √(s g d) D*^0.3 f_D [(θ − θ_c)/θ_c]^1.5(θ > θ_c。以下では 0)
!   D* = d (s g/ν²)^(1/3)、f_D = min(1, 1/θ)
!   van Rijn・Bisschop・van Rhee (2019, J. Hydraul. Eng. 145(1)) の式 (5)。f_D = 1 とすると van Rijn (1984) の式。
!   原式の α は 0.00033(±30 %)で、θ は砂粒の抵抗だけのせん断で定義される(呼び出し側が min(n, sed_rn) で渡す)。
!   s は水中比重(原論文の s − 1)。θ_c は namelist の値(原論文は Shields の値)
!----------------------------------------------------------------------
pure function sed_ceq_vanrijn(sgrav, gg, d50, wf, alpha, tausc, taus) result(ceq)
  real, intent(in) :: sgrav, gg, d50, wf
  real, intent(in) :: alpha    ! 巻き上げの係数 α
  real, intent(in) :: tausc    ! 限界無次元掃流力 θ_c(> 0)
  real, intent(in) :: taus     ! 無次元掃流力 θ
  real :: ceq
  real :: dstar, fd
  ceq = 0.0
  if (taus <= tausc) return
  dstar = d50 * (sgrav * gg / nu_w**2)**(1.0/3.0)
  fd = 1.0
  if (taus > 1.0) fd = 1.0 / taus
  ceq = alpha * sqrt(sgrav * gg * d50) * dstar**0.3 * fd * ((taus - tausc) / tausc)**1.5 / wf
end function


!----------------------------------------------------------------------
! 川の流砂量の式から求める、平衡の水深平均の濃度 C_e = q_s/(U h)(体積。f_esform = 4。§252)
!   q_s = α U d M_e^2.4 D*^(-0.6)(単位幅あたりの固体の体積 m2/s)、M_e = (U − U_cr)/√(s g d)(U > U_cr。以下では 0)、
!   U_cr = 0.19 d^0.1 log10(2h/d)(d <= 0.5 mm)、8.5 d^0.6 log10(2h/d)(それより粗い砂。d・h は m、U_cr は m/s)、
!   D* = d (s g/ν²)^(1/3)
!   van Rijn の簡易式(Simple general formulae for sand transport in rivers, estuaries and coastal waters の式 (3.5)・
!   (6.3a) を、波のない流れだけに使う。(3.5) は d90 = 2 d50 と置いた式)。原式の α は 0.012(1984 年の値。同じ文献の
!   勧める幅は 0.008〜0.012)。使える粒径は 0.1〜2 mm。s は水中比重(原著の s − 1)。
!   使うのは水深平均の流速 U・水深 h・粒径だけで、粗度と掃流力は使わない。log10 の下限 1(水深が粒径の 5 倍より浅い所で
!   効く)は、U_cr が 0 以下になるのを避ける独自の扱い
!----------------------------------------------------------------------
pure function sed_cbar_river(sgrav, gg, d50, alpha, vv, hh) result(cb)
  real, intent(in) :: sgrav, gg, d50
  real, intent(in) :: alpha    ! 係数 α
  real, intent(in) :: vv, hh   ! 水深平均の流速 U (m/s)・水深 h (m。> 0)
  real :: cb
  real :: ucr, sme, dstar
  cb = 0.0
  ucr = log10(max(2.0 * hh / d50, 10.0))
  if (d50 <= 0.5e-3) then
    ucr = 0.19 * d50**0.1 * ucr
  else
    ucr = 8.5 * d50**0.6 * ucr
  end if
  if (vv <= ucr) return
  sme = (vv - ucr) / sqrt(sgrav * gg * d50)
  dstar = d50 * (sgrav * gg / nu_w**2)**(1.0/3.0)
  cb = alpha * d50 * sme**2.4 * dstar**(-0.6) / hh
end function


!----------------------------------------------------------------------
! 沈降の係数 β = c_b/C(河床の濃度と水深平均濃度の比)を、濃度の鉛直の指数分布から求める(f_suspbeta = 1。§212)
!   c(z) = c_b exp(−a z/h)、a = w_f h/ε = w_f/(c_k κ u*)(鉛直拡散係数 ε = c_k κ u* h が水深方向に一様なときの
!   平衡の分布。藤井ら 2009 の式 (8)・(9)。二次流の輸送の α_s(m_secflow の secflow_alpha)と同じ分布)を水深で
!   平均すると C = c_b (1 − e^(−a))/a なので、β = a/(1 − e^(−a))(同じ論文の式 (10))。強い流れ(a → 0)で 1
!   (鉛直に一様)、弱い流れ(a → ∞)で a(河床に集中)に近づく。u* = √(g n² U²/h^(1/3)) は流れの粗度 n
!   (流れ全体の抵抗 = 鉛直混合の強さ)で求め、砂粒の粗度 sed_rn は使わない(hh は水深の下限 dv を適用した値)。
!   小さい a で桁落ちするので a < 1e-2 は級数 1 + a/2 + a²/12(次の項は a⁴/720 = 1.4e-11 未満)、a > 40 は a。
!   計算は倍精度(単精度の実行でも)
!----------------------------------------------------------------------
pure function sed_beta_prof(wf, ck, gg, rn, vv, hh) result(be)
  real, intent(in) :: wf, ck, gg    ! 沈降速度 (m/s)・c_k・重力加速度
  real, intent(in) :: rn, vv, hh    ! 流れの粗度 n・流速 |V| (m/s)・水深 (m。> 0)
  real :: be
  real :: us, a
  real(real64) :: ad
  us = sqrt(gg) * rn * vv / hh**(1.0/6.0)
  a = abeta_max
  if (ck * vkarman * us * abeta_max > wf) a = wf / (ck * vkarman * us)
  ad = real(a, real64)
  if (ad < 1.0e-2_real64) then
    be = real(1.0_real64 + ad / 2.0_real64 + ad**2 / 12.0_real64)
  else if (ad > 40.0_real64) then
    be = a
  else
    be = real(ad / (1.0_real64 - exp(-ad)))
  end if
end function


! Rubey 式の沈降速度
pure function sed_rubey_wf(sgrav, gg, d) result(wf)
  real, intent(in) :: sgrav, gg, d
  real :: wf
  real :: bb
  real, parameter :: nu = 1.0e-6
  bb = 36.0 * nu**2 / (sgrav * gg * d**3)
  wf = (sqrt(2.0 / 3.0 + bb) - sqrt(bb)) * sqrt(sgrav * gg * d)
end function

end module
