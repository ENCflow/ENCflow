!**********************************************************************
!
! 樹木・樹林の抵抗(植生の抗力。developer.md §184)
!
!   層ごとの抵抗の密度 C_D·a (1/m) と上端の高さ (m) から、セルの抵抗の係数 R (1/m) を辺の
!   水深で計算する。流速の式の半陰の抗力は R·|V| (1/s) で、家屋の抗力と同じく、単位面積
!   あたりの力を ρh で割った項である(空隙率 gv を掛けない)。
!
!     D(h) = Σ_k (C_D a)_k max(0, min(h, z_k) − z_{k−1})      (z_0 = 0)
!     h ≤ z_top:                R = D(h)/(2h)       幹が水面から出ている(Nepf 1999 ほか)
!     h > z_top、f_vegsub = 0:  R = D(z_top)/(2h)   樹高までの抗力(福岡ら・Nays2DH の扱い)
!     h > z_top、f_vegsub = 1:  1/C_b² = n²/h^(1/3)
!                               C_r = 1/√(1/C_b² + D(z_top)/(2g)) + (√g/κ) ln(h/z_top)
!                               R = max(0, g/C_r² − g/C_b²)/h      Baptist ら(2007)
!
!   z_top は抵抗のある最も上の層の上端、κ = 0.41(Baptist ら 2007 と同じ)。h = z_top で 3 つの
!   式は一致する。Baptist の式の河床の C_b を Manning の n から h^(1/6)/n で作るのは独自の組み
!   合わせ(Delft3D は C_b を一定値で与える)。深く水没して C_r が C_b を超える(植生が抵抗を
!   減らす向きの)ときは 0 にする。
!   層のラスタは t_geoinfo が持つ(係数と同じ帯+ハロ。m_geoinfo の read_veg・set_veg_params)。
!
!**********************************************************************
module m_vegdrag
  use m_geoinfo, only : t_geoinfo
  implicit none
  private

  public :: vegdrag_coef

  real, parameter :: kappa = 0.41      ! カルマン定数(Baptist ら 2007 の値)

contains

!----------------------------------------------------------------------
! セル (i, j) の抵抗の係数 R (1/m)
!   h は辺の水深(摩擦と同じ。p%dv 以上)、rn は辺の Manning の n、gg は重力加速度(摩擦と
!   同じ有効値)。呼び出し側が g%nveg > 0 を確かめる。辺の値は両側のセルの R の平均にする
!   (縁の辺は内側の辺の半分の抵抗になる)
!----------------------------------------------------------------------
pure function vegdrag_coef(g, i, j, h, rn, gg) result(r)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  real, intent(in) :: h, rn, gg
  real :: r
  real :: d                            ! D(min(h, z_top))
  real :: zb, zt                       ! 層の下端・上端
  real :: ztop                         ! 抵抗のある最も上の層の上端
  real :: cda                          ! 層の C_D·a
  real :: icb2                         ! 河床の 1/C_b² = n²/h^(1/3)
  real :: cr                           ! 植生を含む Chézy 係数 C_r
  integer :: k

  d = 0.0
  zb = 0.0
  ztop = 0.0
  do k = 1, g%nveg
    cda = g%veg(k)%cda(i,j)
    if (k <= g%nvegtop) then
      zt = g%veg(k)%top(i,j)
    else
      zt = huge(zt)                    ! 最も上の層の上端を省いた: 無限に高い
    end if
    if (cda > 0.0) then
      d = d + cda * max(0.0, min(h, zt) - zb)
      ztop = zt
    end if
    zb = zt
  end do

  r = 0.0
  if (d <= 0.0) return                 ! 植生がない、または水面が抵抗のある層に届かない
  if (h <= ztop .or. g%f_vegsub == 0) then
    r = d / (2 * h)
  else
    ! ここでは d = D(z_top) > 0 なので z_top > 0
    icb2 = rn**2 / h**(1.0 / 3.0)
    cr = 1 / sqrt(icb2 + d / (2 * gg)) + sqrt(gg) / kappa * log(h / ztop)
    r = max(0.0, gg / cr**2 - gg * icb2) / h
  end if
end function

end module
