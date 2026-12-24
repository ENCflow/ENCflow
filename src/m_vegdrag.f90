!**********************************************************************
!
! 樹木・樹林の抵抗(植生の抗力。developer.md §188)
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
!   木の流出と倒伏(fn_vegloss。§208)は、C_D·a に掛ける割合(s%vgf)で抵抗を減らし、倒伏の判定に
!   木の根元のモーメント vegdrag_moment を使う(m_vegloss)。
!
!**********************************************************************
module m_vegdrag
  use m_geoinfo, only : t_geoinfo
  implicit none
  private

  public :: vegdrag_coef
  public :: vegdrag_moment

  real, parameter :: kappa = 0.41      ! カルマン定数(Baptist ら 2007 の値)

contains

!----------------------------------------------------------------------
! セル (i, j) の抵抗の係数 R (1/m)
!   h は辺の水深(摩擦と同じ。p%dv 以上)、rn は辺の Manning の n、gg は重力加速度(摩擦と
!   同じ有効値)。呼び出し側が g%nveg > 0 を確かめる。辺の値は両側のセルの R の平均にする
!   (縁の辺は内側の辺の半分の抵抗になる)。fac は C_D·a に掛ける割合(木の流出と倒伏で残っている
!   抵抗の割合 s%vgf。§208。省略時は 1)
!----------------------------------------------------------------------
pure function vegdrag_coef(g, i, j, h, rn, gg, fac) result(r)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  real, intent(in) :: h, rn, gg
  real, intent(in), optional :: fac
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
    if (present(fac)) cda = cda * fac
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


!----------------------------------------------------------------------
! セル (i, j) の木の根元に働くモーメントを、地表の単位面積あたり・水の密度で割った値で返す (m3/s2)
!   抗力 ½ρ(C_D a)U_v² を根元からの高さの腕で積分したもの(developer.md §208)。ρ を掛けると N m/m2、
!   さらに本数密度 N (1/m2) で割ると木 1 本あたりのモーメント (N m) になる。
!     M·N/ρ = ½ U_v² Σ_k (C_D a)_k max(0, min(h, z_k)² − z_{k−1}²)/2
!   U_v は木に当たる流速。幹が水面から出ているときと f_vegsub = 0 では、抗力の式と同じ水深平均の流速 U。
!   f_vegsub = 1 で水没しているときは、Baptist ら(2007)の仮定(樹高まで一様で、河床と植生の抵抗が
!   水面の勾配の力と釣り合う流速)から U_v = U/(C_r √(1/C_b² + D(z_top)/(2g))) で、U より小さい。
!   rn はセルの Manning の n、gg は重力加速度。呼び出し側が g%nveg > 0 を確かめる
!----------------------------------------------------------------------
pure function vegdrag_moment(g, i, j, h, u, rn, gg) result(m)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  real, intent(in) :: h, u, rn, gg
  real :: m
  real :: d                            ! D(min(h, z_top))
  real :: d1                           ! Σ_k (C_D a)_k (min(h, z_k)² − z_{k−1}²)/2
  real :: zb, zt                       ! 層の下端・上端
  real :: ztop                         ! 抵抗のある最も上の層の上端
  real :: cda                          ! 層の C_D·a
  real :: uv                           ! 木に当たる流速 U_v
  integer :: k

  d = 0.0
  d1 = 0.0
  zb = 0.0
  ztop = 0.0
  do k = 1, g%nveg
    cda = g%veg(k)%cda(i,j)
    if (k <= g%nvegtop) then
      zt = g%veg(k)%top(i,j)
    else
      zt = huge(zt)
    end if
    if (cda > 0.0) then
      if (min(h, zt) > zb) then
        d = d + cda * (min(h, zt) - zb)
        d1 = d1 + cda * (min(h, zt)**2 - zb**2) / 2
      end if
      ztop = zt
    end if
    zb = zt
  end do

  m = 0.0
  if (d <= 0.0) return
  uv = u
  if (h > ztop .and. g%f_vegsub == 1) then
    uv = u / (1 + sqrt(rn**2 / h**(1.0 / 3.0) + d / (2 * gg)) * sqrt(gg) / kappa * log(h / ztop))
  end if
  m = uv**2 * d1 / 2
end function

end module
