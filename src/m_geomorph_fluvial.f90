!======================================================================
! m_geomorph の submodule: 掃流砂 Exner(f_fluvial)
!   親モジュールの型・定数・共有作業領域(flv/wrk)・require_work には
!   ホスト結合でアクセスする(単段参照。§13)。サブグリッド河道幅の
!   係数と開境界の面判定は m_swflow_enc から直接 use する
!   (protected 読み取り専用。STG では geomorph 自体が par_stop する
!   ため ENC 私有への依存で問題ない)
!======================================================================
submodule(m_geomorph) m_geomorph_fluvial
  use m_parallel, only : par_info, par_stop, dcp, par_halo_cell
  use m_swflow_enc, only : m_swflow_enc_plot_walls_on, m_swflow_enc_plot_wall   ! 区画の畦畔(§127.11)
  use m_swflow_enc, only : swall_edge   ! 海岸堤防のエッジ(§207)
  use m_swflow_enc, only : breach_share   ! 全壊した破堤口として開いている割合(§226)
  use m_swflow_enc, only : m_swflow_enc_edge_bedshare   ! 側方 Neumann の辺の面を横切る壁と破堤口(§220・§226)
  use m_swflow_enc, only : chn, bcs, bc_open_face, bc_neumann_cell, bc_inflow_nooutflow, &
                          slope_shear_on, slope_shear_factor, slope_shear_factor_e
  use m_swflow_enc, only : gv_edge   ! 家屋の空隙率の辺の通過率(水の辺の流量と同じ。§148.4)
  use m_swflow_enc, only : m_swflow_enc_edge_flux, m_swflow_enc_cell_flux   ! 辺の水の流量とセルの単位幅流量(fluv_route = 1。
                                                    !   §152.3・§152.8)
  use m_util, only : rtoa
  use m_secflow, only : secflow_ratio   ! 平衡二次流の横断流速比 r = N* h κ(§84.3)
  implicit none

contains

!----------------------------------------------------------------------
module subroutine init_fluvial(gm, p, g, list)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_geomorph), intent(in) :: list
  real :: lpx, lpy, ldx, ldy, dr
  real :: d50                          ! 既定適用後の有効値(§62)
  real :: d84                          ! 抵抗分割の D84(§89.30)

  ! --- パラメータ検証 ---
  if (gm%f_bedmix > 0) then
    ! 混合粒径(§84.19)では粒径階の粒径 bmix_d を使い、fluv_d50 は使わない。代表粒径 gm%d50 は
    ! init_bedmix が初期の交換層の領域平均の d_m に置き換える(側岸侵食則の τ* が使う)
    d50 = 0.01
    if (list%fluv_d50 > 0.0) call par_info("geomorph: fluv_d50 is not used with f_bedmix=1 " &
                                           // "(the class diameters bmix_d are used)")
  else
    d50 = gm_param("fluv_d50", list%fluv_d50, 0.01, " m")   ! 砂礫床の中庸(§62)
  end if
  if (d50 <= 0.0) call par_stop("list_geomorph: f_fluvial requires fluv_d50 > 0")
  if (list%fluv_tausc <= 0.0) call par_stop("list_geomorph: fluv_tausc must be > 0")
  if (list%fluv_dzmax <= 0.0) call par_stop("list_geomorph: fluv_dzmax must be > 0")
  if (list%fluv_diagratio < 0.0 .or. list%fluv_diagratio > 1.0) then
    call par_stop("list_geomorph: fluv_diagratio must be in [0,1]")
  end if
  if (list%f_qbform < 1 .or. list%f_qbform > 2) then
    call par_stop("list_geomorph: f_qbform must be 1(Ashida-Michiue) or 2(MPM)")
  end if

  if (list%fluv_bcfeed < 0 .or. list%fluv_bcfeed > 1) then
    call par_stop("list_geomorph: fluv_bcfeed must be 0(no feed) or 1(equilibrium feed)")
  end if

  gm%f_qbform = list%f_qbform
  gm%d50 = d50
  gm%tausc = list%fluv_tausc
  gm%dzmax = list%fluv_dzmax
  gm%f_bcfeed = list%fluv_bcfeed
  if (list%fluv_bcfeed_fac < 0.0) call par_stop("list_geomorph: fluv_bcfeed_fac must be >= 0")
  gm%flv%bcfac = list%fluv_bcfeed_fac
  if (gm%f_bcfeed > 0 .and. gm%flv%bcfac /= 1.0) then
    call par_info("geomorph: capacity feed factor fluv_bcfeed_fac = " // rtoa(gm%flv%bcfac))
  end if

  ! --- 有効掃流力の分離と流砂方向補正(§84.3) ---
  if (list%fluv_taufac <= 0.0 .or. list%fluv_taufac > 1.0) then
    call par_stop("list_geomorph: fluv_taufac must be in (0,1]")
  end if
  gm%flv%taufac = list%fluv_taufac
  ! --- 急勾配礫床の抵抗分割(§89.30。mountain_stream_plan.md §14) ---
  if (list%f_taupart < 0 .or. list%f_taupart > 2) call par_stop("list_geomorph: f_taupart must be 0, 1 or 2")
  gm%flv%taupart = (list%f_taupart == 1)
  ! --- 芦田・道上 (1972) の有効掃流力(f_taupart = 2。§121): 式 (23)・(32) の先頭の τ*^(3/2) を
  !     式 (11) の τ*e にする(閾値の 2 因子は全 τ*)。流砂量に taueff_fac = (u*e/u*)^3 を掛ける ---
  gm%flv%taueff = (list%f_taupart == 2)
  if (gm%flv%taueff) then
    if (list%f_qbform /= 1) then
      call par_stop("list_geomorph: f_taupart = 2 (effective shear of Ashida and Michiue, eq. (11)) " &
                    // "requires f_qbform = 1 (the Ashida-Michiue formula)")
    end if
    if (list%fluv_taufac /= 1.0) then
      call par_stop("list_geomorph: f_taupart = 2 requires fluv_taufac = 1 (the two partitions are exclusive)")
    end if
    if (list%f_wfsed > 0) then
      call par_stop("list_geomorph: f_taupart = 2 cannot be combined with f_wfsed " &
                    // "(eq. (11) is not defined for the combined wave-current shear)")
    end if
    if (list%f_rockinc > 0) then
      call par_stop("list_geomorph: f_taupart = 2 cannot be combined with f_rockinc " &
                    // "(bedrock streams are the domain of f_taupart = 1)")
    end if
    call par_info("geomorph: effective shear of Ashida and Michiue (1972) on (f_taupart = 2): bed load x " &
                  // "(u*e/u*)^3, U/u*e = 6.0 + 5.75 log10(h/(d(1+2 tau*))), capped at u*e = u*; " &
                  // "the thresholds keep the total tau*")
  end if
  if (gm%flv%taupart) then
    if (list%fluv_taufac /= 1.0) then
      call par_stop("list_geomorph: f_taupart = 1 requires fluv_taufac = 1 (the two partitions are exclusive)")
    end if
    if (list%taupart_e <= 0.0 .or. list%taupart_e > 2.0) call par_stop("list_geomorph: taupart_e must be in (0,2]")
    d84 = list%fluv_d84
    if (d84 < 0.0) call par_stop("list_geomorph: fluv_d84 must be >= 0 (0 = 2.2 x fluv_d50)")
    if (gm%f_bedmix > 0 .and. d84 == 0.0) then
      ! 混合粒径: D84 は交換層の組成からセルごとに求める(側岸侵食の脚部の値と表示は init_bedmix。§122)
      gm%flv%d84map = .true.
      d84 = 2.2 * d50
    else if (d84 == 0.0) then
      d84 = 2.2 * d50
    end if
    gm%flv%d84inv = 1.0 / d84
    gm%flv%tpe = 0.5 * list%taupart_e
    gm%flv%tpc = (6.5 / 2.5)**2
    if (.not. gm%flv%d84map) then
      call par_info("geomorph: resistance partition on: tau* x (1 + 6.76 (h/D84)^(-5/3))^(-e/2), D84 = " &
                    // rtoa(d84) // " m, e = " // rtoa(list%taupart_e))
    end if
  end if
  if (list%fluv_slope < 0 .or. list%fluv_slope > 1) then
    call par_stop("list_geomorph: fluv_slope must be 0 or 1")
  end if
  ! 上り段差の掃流力の上限(§152.2)。既定 0 は従来どおり(辺の掃流力は両セルの平均の流速・水深のまま)
  if (list%fluv_stepcap < 0 .or. list%fluv_stepcap > 1) then
    call par_stop("list_geomorph: fluv_stepcap must be 0 or 1")
  end if
  gm%flv%stepcap = (list%fluv_stepcap > 0)
  if (gm%flv%stepcap) then
    if (list%f_wfsed > 0) then
      call par_stop("list_geomorph: fluv_stepcap = 1 cannot be combined with f_wfsed = 1 " &
                    // "(the wave-driven bed load has no step-cap path)")
    end if
    call par_info("geomorph: step cap on: on edges where the flow climbs a step higher than half the depth " &
                  // "of the supplying cell, the edge tau* is capped by the supplying cell's own value")
  end if
  ! 辺の水の流量に沿う配分(§152.3・§152.10)。既定 -1 は自動 = 1。波浪場の掃流砂(f_wfsed = 1)は水の流量に沿わないので、
  ! そのときだけ 0(幾何の通過幅 fluv_diagratio の配分)にする
  if (list%fluv_route < -1 .or. list%fluv_route > 1) then
    call par_stop("list_geomorph: fluv_route must be 0, 1 or -1 (automatic)")
  end if
  gm%flv%route = (list%fluv_route > 0 .or. (list%fluv_route < 0 .and. list%f_wfsed <= 0))
  if (gm%flv%route) then
    if (list%f_wfsed > 0) then
      call par_stop("list_geomorph: fluv_route = 1 cannot be combined with f_wfsed = 1 " &
                    // "(the wave-driven bed load is not carried by the water edge flux)")
    end if
    call par_info("geomorph: bed load routed along the water edge fluxes (fluv_route = 1): " &
                  // "q_b / q_w x the edge discharge (q_w: mean of the unit discharges of the two cells), " &
                  // "direction corrections on the geometric pass widths")
    if (list%fluv_slope <= 0) then
      call par_info("geomorph: note: with fluv_route = 1, turn on the bed-slope term as well (fluv_slope = 1): " &
                    // "without it a sediment front that enters deep water becomes uneven across the flow")
    end if
  else if (list%fluv_route < 0) then
    call par_info("geomorph: bed load routed on the geometric pass widths (fluv_route = 0, " &
                  // "because the wave-driven bed load f_wfsed = 1 does not follow the water edge fluxes)")
  end if
  if (list%f_secflow < 0 .or. list%f_secflow > 1) then
    call par_stop("list_geomorph: f_secflow must be 0(none) or 1(equilibrium)")
  end if
  gm%flv%f_slope = (list%fluv_slope > 0)
  gm%flv%f_sec = (list%f_secflow > 0)
  gm%flv%f_dir = (gm%flv%f_slope .or. gm%flv%f_sec)
  if (gm%flv%f_slope) then
    ! 既定 μs = 1.0、μk = 0.45(Asahi ら 2013、Hasegawa 1984。§84.12)。採用値は表示する(§62 方式)
    if (list%fluv_mus <= 0.0 .or. list%fluv_muk <= 0.0) then
      call par_stop("list_geomorph: fluv_slope=1 requires fluv_mus > 0 and fluv_muk > 0 " &
                    // "(static/kinetic friction coefficients of the Hasegawa-type slope term)")
    end if
    gm%flv%gcoef = 1.0 / sqrt(list%fluv_mus * list%fluv_muk)
    call par_info("geomorph: bed-slope direction term on (mus = " // rtoa(list%fluv_mus) &
                  // trim(merge(" (default)", "          ", abs(list%fluv_mus - 1.0) < 1.0e-6)) &
                  // ", muk = " // rtoa(list%fluv_muk) &
                  // trim(merge(" (default)", "          ", abs(list%fluv_muk - 0.45) < 1.0e-6)) // ")")
  end if
  if (gm%flv%f_sec) then
    ! 既定 N* = 7.0(Engelund 1974、Asahi ら 2013。§84.12)。採用値は表示する(§62 方式)
    call set_secflow_coef(gm, list, "f_secflow")
    call par_info("geomorph: equilibrium secondary-flow direction term on (N* = " &
                  // rtoa(list%sec_nstar) &
                  // trim(merge(" (default)", "          ", abs(list%sec_nstar - 7.0) < 1.0e-6)) &
                  // ", rmax = " // rtoa(list%sec_rmax) &
                  // ", vmin = " // rtoa(list%sec_vmin) // " m/s" &
                  // trim(merge("; saturation f(beta) on", "                       ", list%sec_sat > 0)) // ")")
  end if

  ! --- 8近傍の通過幅と方向余弦(m_gwflow_lateral と同一の配分則) ---
  dr = sqrt(g%dx**2 + g%dy**2)
  if (g%dy > g%dx) then
    lpy = 1 - (g%dx / g%dy)**2 * list%fluv_diagratio
    ldy = list%fluv_diagratio / 2 * (g%dx / g%dy)**2
    lpx = 1 - list%fluv_diagratio
    ldx = list%fluv_diagratio / 2
  else
    lpy = 1 - list%fluv_diagratio
    ldy = list%fluv_diagratio / 2
    lpx = 1 - (g%dy / g%dx)**2 * list%fluv_diagratio
    ldx = list%fluv_diagratio / 2 * (g%dy / g%dx)**2
  end if
  ! 通過幅(k=1: 斜め, k=2: y法線, k=3: 斜め, k=4: x法線。k=5..8 は
  ! 対向方位で同幅。k>=5 は開境界面の書き手が使う)
  gm%flv%wl(1) = sqrt((ldy * g%dy)**2 + (ldx * g%dx)**2)
  gm%flv%wl(2) = lpx * g%dx
  gm%flv%wl(3) = gm%flv%wl(1)
  gm%flv%wl(4) = lpy * g%dy
  gm%flv%wl(5) = gm%flv%wl(4)
  gm%flv%wl(6) = gm%flv%wl(3)
  gm%flv%wl(7) = gm%flv%wl(2)
  gm%flv%wl(8) = gm%flv%wl(1)
  ! k軸方向の近傍セル中心間距離の逆数(河床勾配項の直接差分用)
  gm%flv%rdist(1) = 1.0 / dr;  gm%flv%rdist(2) = 1.0 / g%dy
  gm%flv%rdist(3) = 1.0 / dr;  gm%flv%rdist(4) = 1.0 / g%dx
  gm%flv%rdist(5:8) = gm%flv%rdist(4:1:-1)
  ! k軸方向(中心→近傍)の単位ベクトル
  gm%flv%ex(1) = -g%dx / dr;  gm%flv%ey(1) = -g%dy / dr
  gm%flv%ex(2) = 0.0;         gm%flv%ey(2) = -1.0
  gm%flv%ex(3) = g%dx / dr;   gm%flv%ey(3) = -g%dy / dr
  gm%flv%ex(4) = -1.0;        gm%flv%ey(4) = 0.0
  gm%flv%ex(5) = 1.0;         gm%flv%ey(5) = 0.0
  gm%flv%ex(6) = -g%dx / dr;  gm%flv%ey(6) = g%dy / dr
  gm%flv%ex(7) = 0.0;         gm%flv%ey(7) = 1.0
  gm%flv%ex(8) = g%dx / dr;   gm%flv%ey(8) = g%dy / dr

  ! 流砂量の次元化係数(無次元流砂量 → m2/s)
  gm%flv%qbcoef = sqrt(gm%sgrav * p%gg * gm%d50**3)

  call require_work(gm, g)
  ! 供給量制限係数(帯±ハロ。1 = 制限なし。自帯以外は交換で埋まる)
  allocate(gm%flv%fdon(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  ! 開境界から出た掃流砂の台帳の行部分和(§89.12。集計は開いた面があるときだけ)
  allocate(gm%flv%voutrow(dcp%js:dcp%je), source = 0.0_real64)
  ! 二次流の横断流速比(帯±ハロ。有効時のみ)
  if (gm%flv%f_sec) allocate(gm%flv%rsec(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  ! 辺の水の流量に沿う配分で割る、セルの単位幅流量(帯±ハロ。有効時のみ。§152.8)
  if (gm%flv%route) allocate(gm%flv%qc(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
end subroutine


!----------------------------------------------------------------------
! 掃流砂の 1 ステップ(単一粒径)
!   ループ 1 で辺の流砂量を作り、側方 Neumann・容量給砂・側岸侵食の流束を重ねて、発散と z・sd の共動更新を
!   apply_edge_flux で行う。ループ 1 の選択子は分岐で入れてある(切ってあれば、その分岐に入らない):
!     - 有効掃流力(f_taupart = 2。§121): 芦田・道上 (1972) の式 (23) の先頭の τ*^(3/2) だけを式 (11) の τ*e に
!       する = 辺の流砂量に taueff_fac = (u*e/u*)^3 を掛ける(閾値の 2 因子・向きの係数 γ・定着の限界は
!       全 τ* のまま)。内部の辺と開境界の面で gq を作った直後に掛ける(定着の補正と可動層のクランプより前)。
!     - 上り段差の掃流力の上限(fluv_stepcap = 1。§152.2): 内部の辺の τ* を step_cap_tau で頭打ちにする。
!     - 辺の水の流量に沿う配分(fluv_route = 1。§152.3): 辺の流量を、浅水流の辺の水の流量に沿って作る
!       (内部の辺と開境界の面)。
!     - 沿岸の波浪場による攪拌と輸送(f_wfsed = 1。段 W4・W5。§90): 掃流力を波・流れの最大のせん断 τ*_max
!       (Soulsby 1997)に、輸送の速度を u_s = u^E + u_a ê_θ にする(内部の辺と開境界の面。セルの速度は
!       wfsed_cell_vel)。上の 3 つとの併用と、岩盤下刻(f_rockinc。§89)との併用は、初期化が止める
!   同じ形のループ 1 を、混合粒径(f_bedmix = 1。§84.19)の calc_fluvial_bmix(m_geomorph_bedmix)が別に持つ。
!   ループ 1 を変えるときは、そちらも同じく変える
!----------------------------------------------------------------------
module subroutine calc_fluvial(gm, p, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt
  real :: gq, ue, vve, hhe, rne, taus, qbs, qb, sdup, dze, winvd
  real :: gqx, qwf                 ! 辺の水の流量に沿う配分の向きの補正の成分・面の水の流量(§152.3)
  logical :: okout
  real :: dirp, ubar, vbar, dxv, dyv, re, gam
  real :: afx, tsce
  ! 波浪場の攪拌と輸送(f_wfsed。§90): 両セルの Euler 平均流速 u^E と土砂を運ぶ速度 u_s = u^E + u_a ê_θ、
  ! u^E の速さと掃流力 τ*_c、流れと平均波向の |cos φ|、波・流れの最大のせん断 τ*_max、輸送の倍率 √(τ*_s/τ*_max)
  real :: uec, vec, uen, ven, usc, vsc, usn, vsn, vvc, tauc, cphi, tmax, fadv
  integer :: nclip, nfix
  logical :: okc, okbank
  logical :: wfon, stk, asym      ! 波浪場の攪拌と輸送が有効・Stokes ドリフトを引く(GLM)・歪度と非対称の速度を足す
  logical :: pwon                 ! 水田の区画の畦畔がある(表現 B。掃流砂は畦畔を越えない。§127.11)
  logical :: ssh                  ! 斜面に沿う底面せん断(f_gravity_correction = 2。§93)
  real :: wbr                     ! 堤防エッジのうち、全壊した破堤口として開いている割合(§226。堤防エッジでなければ 1)

  ! 混合粒径(f_bedmix。§84.19)は、粒径階ごとの流束を作る手続きで(docs/mixed_sediment_plan.md §4)
  if (gm%f_bedmix > 0) then
    call calc_fluvial_bmix(gm, p, g, s, dts)
    return
  end if

  nclip = 0
  nfix = 0
  ssh = slope_shear_on()
  pwon = m_swflow_enc_plot_walls_on()
  ! 沿岸の波浪場による攪拌と輸送(f_wfsed = 1。§90): 攪拌の流れは Euler 平均流速 u^E = u − r u^S(GLM のときだけ
  ! Stokes を引く。r は立ち上げの係数)、τ* は波・流れの最大のせん断(wfsed_taumax)。土砂を運ぶ速度は u^E に
  ! 波の歪度・非対称の岸向きの速度 u_a ê_θ を加えた u_s
  wfon = (gm%f_wfsed > 0)
  stk = wfon .and. allocated(s%wvus)
  asym = wfon .and. allocated(s%wvua)

  ! --- ステップ頭のハロ交換(m_gwflow_lateral と同じ「冒頭に置く」理由) ---
  ! 界面エッジの冗長計算(ハロ行 je+1 の書き手)が読む u, v, vv, h は
  ! swflow・gwflow が帯のみを更新するため、ステップ頭交換のままでは
  ! 前ステップの値に古びている。ここで交換しないと隣接ランクと異なる
  ! 入力から同一エッジを計算し、反対称性(=土砂体積保存)が壊れる
  ! (np=2 の保存則検定で実検出したバグ)。z, sd のハロは本モジュール
  ! calc 末尾の交換で維持されているため不要
  call par_halo_cell(s%h)
  call par_halo_cell(s%u)
  call par_halo_cell(s%v)
  call par_halo_cell(s%vv)

  ! --- 波浪場の攪拌と輸送の掃流砂の推定(出力 Qbx・Qby。自帯のセル。§90) ---
  if (wfon) call wfsed_bed_diag(gm, p, g, s)

  ! --- 平衡二次流の横断流速比 r = N* h κ(自帯で評価 → ハロ交換。§84.3) ---
  if (gm%flv%f_sec) then
    call secflow_ratio(gm%sec, p, g, s%h, s%u, s%v, s%vv, gm%flv%rsec)
    call par_halo_cell(gm%flv%rsec)
  end if

  ! --- 辺の水の流量に沿う配分: セルの単位幅流量(自帯で評価 → ハロ交換。§152.8) ---
  if (gm%flv%route) then
    call m_swflow_enc_cell_flux(g, s, gm%flv%qc, gm%flv%rq)
    call par_halo_cell(gm%flv%qc)
  end if

  ! --- ループ1: エッジの掃流砂フラックス(各成分の書き手は一意) ---
  ! je + 1 の行は帯の上の境のエッジ(隣のランクも自分の js の行として作る)のためにも回る。台帳は体積も数も
  ! 自帯の行(j <= je)だけで数え、ランクごとの値の和が逐次の値と一致するようにする(§84.22)
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) reduction(+: nclip, nfix) &
  !$omp   private(gqx, qwf, okout, wbr) &
  !$omp   private(i, j, k, in, jn, okc, okbank, gq, ue, vve, hhe, rne, taus, qbs, qb, &
  !$omp           sdup, dze, winvd, dirp, ubar, vbar, dxv, dyv, re, gam, afx, tsce, &
  !$omp           uec, vec, uen, ven, usc, vsc, usn, vsn, vvc, tauc, cphi, tmax, fadv) &
  !$omp   default(none) shared(dcp, jt, g, pwon, s, wfon, stk, asym, p, gm, ssh, chn, dts, bcs)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      okc = (g%sw(i,j) <= 0)
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        ! 乾湿・流向は動的なので、条件を満たさない場合も必ず 0 を代入する
        gq = 0.0
        ! 堤防(仮想壁面)エッジ = 河道—非河道の境界では掃流砂を運ばない
        ! (掃流砂は河道内に閉じる。越流時の土砂輸送は浮遊砂(移流が
        ! 壁を含む実フラックス mn1 を使う)が担う。§17 の壁は水理側で
        ! 動的(越流)だが、河床材料の掃流は堤防を越えないとする)。
        ! 全壊した破堤口のエッジは、開いた割合 wbr だけ通す(f_br_flow = 1。§226)
        if (okc .and. g%x(in,jn) > 0) then
          if (g%sw(in,jn) <= 0) then
            ! 堤防エッジ判定は近傍が有効セルと確定してから行う
            ! (rw の確保範囲は x と違い番兵なし。x 番兵ガードより先に
            ! rw(in,jn) を読むと i=0/nx+1 で範囲外 — -fcheck np=2 で実検出)
            okbank = .true.
            wbr = 1.0
            if (g%bank_active) then
              okbank = ((g%rw(i,j) > 0) .eqv. (g%rw(in,jn) > 0))
              if (.not. okbank) then
                wbr = breach_share(g, s, i, j, in, jn)
                okbank = (wbr > 0.0)
              end if
            end if
            ! 海岸堤防の仮想壁面のエッジ(海側のセルと、天端を持つ陸側のセルの間)も掃流砂を運ばない(§207)
            if (g%swall_active .and. okbank) okbank = .not. swall_edge(g, i, j, in, jn)
            ! 水田の区画の畦畔・落水口のエッジ(表現 B)も掃流砂を運ばない(§127.11。越流で運ばれるのは浮遊砂)
            if (pwon .and. okbank) okbank = .not. m_swflow_enc_plot_wall(g, i, j, k, in, jn)
            ! エッジ水理量(両セル平均)と法線流速。土砂を運ぶ速度 (ubar, vbar) は両セルの流速の平均、速さ vve は
            ! セルの流速の大きさ s%vv の平均。波浪場(§90)では、運ぶ速度が u_s = u^E + u_a ê_θ の平均、vve が
            ! その大きさの平均で、攪拌の流れの速さ vvc を Euler 平均流速 u^E から別に持つ。波浪場を使わない
            ! 計算では、下の判定の前に読むのは速さ s%vv だけにする(流速は判定を通った辺でだけ読む)。水深 hhe は
            ! 波の分岐の後で読む(分岐の中の手続きの呼び出しをまたぐ値にしない。またぐと、波浪場を使わない計算でも
            ! 値の退避が入る。§170.3)
            if (wfon) then
              call wfsed_cell_vel(s, stk, asym, i, j, uec, vec, usc, vsc)
              call wfsed_cell_vel(s, stk, asym, in, jn, uen, ven, usn, vsn)
              vvc = (sqrt(uec * uec + vec * vec) + sqrt(uen * uen + ven * ven)) / 2
              vve = (sqrt(usc * usc + vsc * vsc) + sqrt(usn * usn + vsn * vsn)) / 2
            else
              vve = (s%vv(i,j) + s%vv(in,jn)) / 2
            end if
            hhe = (s%h(i,j) + s%h(in,jn)) / 2
            if (okbank .and. vve > 0.0 .and. hhe > p%dd) then
              if (wfon) then
                ubar = (usc + usn) / 2
                vbar = (vsc + vsn) / 2
              else
                ubar = (s%u(i,j) + s%u(in,jn)) / 2
                vbar = (s%v(i,j) + s%v(in,jn)) / 2
              end if
              ue = ubar * gm%flv%ex(k) + vbar * gm%flv%ey(k)
              hhe = max(hhe, p%dv)           ! 極浅水深での τ* 発散を防ぐ
              rne = min((g%rn(i,j) + g%rn(in,jn)) / 2, gm%rns)   ! 砂粒の粗度(sed_rn。指定しなければ n のまま。§212)
              ! 無次元掃流力(マニング閉じ。g は分子分母で相殺)。taufac は
              ! 有効掃流力の比(1 = 分離なし。1.0 の乗算は厳密に不変)
              taus = taufac_h(gm%flv, hhe) * rne**2 * vve**2 / (gm%sgrav * gm%d50 * hhe**(1.0/3.0))
              ! 上り段差では供給側セル自身の掃流力で頭打ちにする(§152.2。段でなければ値は不変)
              if (gm%flv%stepcap) taus = min(taus, step_cap_tau(gm%flv, s%z(i,j), s%z(in,jn), s%h(i,j), s%h(in,jn), &
                                            s%vv(i,j), s%vv(in,jn), ue, rne, gm%sgrav, gm%d50, p%dv))
              if (gm%vtb) taus = taus + vegturb_tau_e(gm, p%gg, s, i, j, in, jn, vve, ue, gm%d50)   ! 幹の後流の乱れ(§208)
              if (ssh) taus = taus * slope_shear_factor_e(g, s, i, j, in, jn)   ! 斜面に沿うせん断(§93)
              if (wfon) then
                ! 攪拌(§90): 閾値と流砂量は波・流れ(u^E)の最大のせん断 τ*_max、輸送は u_s。
                ! 流砂量に √(τ*_s/τ*_max) を掛ける(τ*_max の流れが運ぶ掃流の量を u_s の速さで
                ! 運ぶ。τ*_s は上の taus = u_s の速さの Manning のせん断。波がなければ
                ! τ*_max = τ*_s = τ*_c で既存の式に一致)
                tauc = taufac_h(gm%flv, hhe) * rne**2 * vvc**2 / (gm%sgrav * gm%d50 * hhe**(1.0/3.0))
                if (ssh) tauc = tauc * slope_shear_factor_e(g, s, i, j, in, jn)
                cphi = wfsed_cphi((uec + uen) / 2, (vec + ven) / 2, (s%wvex(i,j) + s%wvex(in,jn)) / 2, &
                                  (s%wvey(i,j) + s%wvey(in,jn)) / 2)
                tmax = wfsed_taumax(tauc, sqrt(2.0) * (s%wvub(i,j) + s%wvub(in,jn)) / 2, &
                                    (s%wvae(i,j) + s%wvae(in,jn)) / 2, cphi, gm%wfs%z0b, gm%wfs%twb)
                fadv = 0.0
                if (tmax > 0.0) fadv = sqrt(taus / tmax)
                taus = tmax
              end if
              if (taus > gm%tausc) then
                ! 流砂方向の射影 dirp = (q⃗_b/q_b)·ê_k。補正なしは水深平均流向
                ! ue/vve(|dirp| <= 1)。補正ありは q⃗_b/q_b = t̂ + r n̂ − γ∇z
                ! (§84.3。t̂ = (ū, v̄)/vve、n̂ = (−v̄, ū)/vve = 左法線、
                ! r = 両セル平均の rsec、γ = √(τ*c/(μs μk τ*))、∇z のリンク方向
                ! 成分はエッジをまたぐ直接差分。下の注釈)。水の法線流速がゼロのエッジでも横断
                ! 流砂が通るため、入口条件は補正後の dirp で判定する
                if (gm%flv%f_dir) then
                  dxv = ubar / vve
                  dyv = vbar / vve
                  if (gm%flv%f_sec) then
                    re = (gm%flv%rsec(i,j) + gm%flv%rsec(in,jn)) / 2
                    dxv = dxv - re * vbar / vve
                    dyv = dyv + re * ubar / vve
                  end if
                  dirp = dxv * gm%flv%ex(k) + dyv * gm%flv%ey(k)
                  if (gm%flv%f_slope) then
                    ! 射影に効くのは ∇z のリンク方向成分だけなので、エッジをまたぐ
                    ! 直接差分 (z_n − z_c)/d_k で評価する(§84.3 の改訂: 中央差分は
                    ! 2 セル周期の市松モードを見ない = 減衰せず、長時間計算で河床に
                    ! 市松が育った実検出。直接差分は市松を拡散で抑える)
                    gam = gm%flv%gcoef * sqrt(gm%tausc / taus)
                    dirp = dirp - gam * (s%z(in,jn) - s%z(i,j)) * gm%flv%rdist(k)
                  end if
                else
                  dirp = ue / vve
                end if
                if (dirp /= 0.0 .or. gm%flv%route) then
                  ! 平衡流砂量(無次元)
                  if (gm%f_qbform == 1) then       ! 芦田・道上
                    qbs = 17.0 * taus**1.5 * (1.0 - gm%tausc / taus) &
                                           * (1.0 - sqrt(gm%tausc / taus))
                  else                             ! MPM
                    qbs = 8.0 * (taus - gm%tausc)**1.5
                  end if
                  qb = qbs * gm%flv%qbcoef            ! 固体体積の単位幅流砂量 (m2/s)
                  if (wfon) qb = qb * fadv            ! 波浪場の攪拌の輸送(上の注)
                  ! 方向射影 × 通過幅でエッジ流量に
                  if (gm%flv%route) then
                    ! 辺の水の流量に沿う配分(§152.3): 移流の成分は q_b/q_w × 辺の水の流量 Q_k(浅水流の辺の流量。
                    ! 通過幅・開口・河道幅・家屋の空隙率を含む)。向きの補正(二次流・河床勾配)の成分
                    ! dirp − ue/vve だけを幾何の通過幅で配り、通過幅係数をここで掛ける。q_w は両セルの単位幅流量の
                    ! 平均(route_q。水深が流れの向きに変わっても、定常の流れで Q_k / q_w が水の通る幅になる。§152.8)
                    gqx = qb * (dirp - ue / vve) * gm%flv%wl(k)
                    if (chn%have_frw) gqx = gqx * chn%frw(k, i+die(k), j+dje(k))
                    if (chn%have_fwd) gqx = gqx * chn%fwd(k, i+die(k), j+dje(k))
                    if (chn%have_gvw) gqx = gqx * gv_edge(s, i, j, in, jn)
                    if (wbr < 1.0) gqx = gqx * wbr         ! 破堤口の端。Q_k は開いた分の流量を既に含む
                    qwf = m_swflow_enc_edge_flux(i, j, in, jn)
                    gq = qb / route_q(gm%flv%qc(i,j), gm%flv%qc(in,jn), qwf, gm%flv%rq(k)) * qwf + gqx
                  else
                    gq = qb * dirp * gm%flv%wl(k)
                  end if
                  ! 有効掃流力(f_taupart = 2。§121): 先頭の項だけ τ*e(閾値は全 τ*)
                  if (gm%flv%taueff) gq = gq * taueff_fac(p%gg, rne, hhe, taus, gm%d50)
                  ! 河岸面の遮断(§84.2): 掃流砂は河床面を転がる。
                  !   (R1) 風上(供給)セルは湿潤でなければ供給しない(乾いた
                  !        セルの τ* は両セル平均の見かけで、実体がない)
                  !   (R2) 受け手の地盤が供給セルの水面以上なら運ばない(土砂は
                  !        水面より上へ登れない = そのエッジは河岸面であり、
                  !        河岸面の交換は側岸侵食 f_berode の担当)
                  if (gq > 0.0) then
                    if (s%h(i,j) <= p%dd .or. s%z(in,jn) >= s%z(i,j) + s%h(i,j)) gq = 0.0
                  else
                    if (s%h(in,jn) <= p%dd .or. s%z(i,j) >= s%z(in,jn) + s%h(in,jn)) gq = 0.0
                  end if
                  ! 定着(§84.6): 供給(風上)側セルの定着度 a で限界掃流力を
                  ! τ*c (1 + c_τ a) に上げ、閾値判定と流砂量式の両方に効かせる
                  ! (受け手側の a は見ない = 定着面への堆積は妨げない。a = 0 の
                  ! セルは分岐に入らず厳密に不変)
                  if (gm%f_fixation > 0 .and. gq /= 0.0) then
                    if (gq > 0.0) then
                      afx = s%fx(i,j)
                    else
                      afx = s%fx(in,jn)
                    end if
                    if (afx > 0.0) then
                      tsce = gm%tausc * (1.0 + gm%fix%ctau * afx)
                      if (taus <= tsce) then
                        gq = 0.0
                      else
                        gq = gq * (qbs_form(gm%f_qbform, taus, tsce) / qbs)
                      end if
                      if (j <= dcp%je) nfix = nfix + 1
                    end if
                  end if
                  ! 岩盤下刻(§89)の薄層の利用可能率: 供給(風上)側セルの可動層 sd から
                  ! 1 − exp(−sd/H*) を掛ける(露出率と同じ H*。厚い沖積層では 1 に近づく)。
                  ! 無効時は分岐に入らず演算は不変
                  if (gm%f_rockinc > 0 .and. gq /= 0.0) then
                    if (gq > 0.0) then
                      gq = gq * rock_avail(s%sd(i,j), gm%rk%hsinv)
                    else
                      gq = gq * rock_avail(s%sd(in,jn), gm%rk%hsinv)
                    end if
                  end if
                  ! 通過幅係数(水と同じ開口・幅キャップ。無効時は乗算なし)。
                  ! 動的振り替えの表 fwd(§68.14)も水と同じく乗じる: geomorph は
                  ! swflow の後に走り、fwd はこのステップの頭で作られて連続式が
                  ! 使った表のまま(次ステップ頭で作り直される)
                  if (.not. gm%flv%route) then
                  if (chn%have_frw) gq = gq * chn%frw(k, i+die(k), j+dje(k))
                  if (chn%have_fwd) gq = gq * chn%fwd(k, i+die(k), j+dje(k))
                  ! 家屋の空隙率の辺の通過率 φ(水の辺の流量と同じ調和平均。§148.4)
                  if (chn%have_gvw) gq = gq * gv_edge(s, i, j, in, jn)
                  if (wbr < 1.0) gq = gq * wbr             ! 破堤口の端の半分だけ開いたエッジ(§226)
                  end if
                  ! 可動層クランプ: 供給側(風上)セルの土層厚を超える
                  ! 浸食をこのエッジ単独で起こさない(複数エッジの同時
                  ! 流出による僅かな超過はループ2の床クリップが受ける)。
                  ! 河道幅有効時は供給側の河道底面積あたりに換算(winvd)
                  if (gq > 0.0) then
                    sdup = s%sd(i,j)
                  else
                    sdup = s%sd(in,jn)
                  end if
                  winvd = 1.0
                  if (chn%have_width) then
                    if (gq > 0.0) then
                      winvd = 1.0 / chn%wfrac(i,j)
                    else
                      winvd = 1.0 / chn%wfrac(in,jn)
                    end if
                  end if
                  dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                  if (sdup <= 0.0) then
                    gq = 0.0                       ! 岩盤露出(sd <= 0。丸めの負値も)= 供給なし
                    dze = 0.0
                  else if (dze > sdup) then
                    gq = gq * (sdup / dze)
                    dze = sdup
                  end if
                  ! 変動上限ガード(地形波の CFL 相当。morfac を上げた
                  ! ときの暴走防止。クリップは流量段階=保存則は保たれる)
                  if (dze > gm%dzmax) then
                    gq = gq * (gm%dzmax / dze)
                    if (j <= dcp%je) nclip = nclip + 1
                  end if
                end if
              end if
            end if
          end if
        end if
        gm%wrk%q(k, i+die(k), j+dje(k)) = gq
      end do

      ! --- 開境界面の掃流フラックス(境界土砂供給・流出の第1段) ---
      ! 面に接する唯一の有効セルが全8方位を検査して書く(k>=5 の面
      ! スロットの所有者は域外に居ないため、内側セルが代わりに書く。
      ! 単一書き手は保たれる)。水理量は内側セルの一方側値、流向は
      ! セル流速の面法線射影。ue > 0(流出)は常に容量輸送(河床低下波が
      ! 域外へ抜ける)。ue < 0(流入)はここでは 0 を書き、f_bcfeed=1 の
      ! 供給はループ 1 の後の feed_pass が「流入セルの正味流出 × 倍率」で
      ! 書く(§84.9。2026-10-18 までの「流入セル自身の τ* による容量供給」は
      ! 河床上昇 → 流速増 → 供給増の正帰還で発散した実検出)。境界面の
      ! 通過幅補正 frw・fwd は、fluv_route = 1 では面の水の流量に入っていて、向きの
      ! 補正の分にも掛ける(§152.14)。0 では面の流砂量に掛ける(§152.15)。
      ! 家屋の空隙率は自セルの値を掛ける(水の自由流出・放射の面と同じ。§148.4)。
      ! 区間流入が作った面(bc_inflow_nooutflow: 流入区間の法線面と、壁の辺で
      ! 流入区間のために開いた斜め面)からは流出させない。水はそこから出ていけない
      ! (法線面は規定流量で入るだけ、壁の辺の斜め面は流束 0)のに、流入セルで流れが
      ! 横に振れるとセル流速の射影が正になり、掃流砂だけが領域の外へ出ていた
      ! (固定給砂の入口で給砂の 2 割が消えた実バグ。§19.12)
      if (bcs%have_open_bc .and. okc) then
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) > 0) cycle
          if (.not. bc_open_face(in, jn)) cycle
          ! 開面は毎ステップ必ず代入する(乾湿・流向は動的)
          gq = 0.0
          if (wfon) then                   ! 波浪場(§90。内部の辺と同じ。自セルの値で)
            call wfsed_cell_vel(s, stk, asym, i, j, uec, vec, usc, vsc)
            vvc = sqrt(uec * uec + vec * vec)
            vve = sqrt(usc * usc + vsc * vsc)
          else
            vve = s%vv(i,j)
          end if
          hhe = s%h(i,j)
          if (vve > 0.0 .and. hhe > p%dd) then
            if (wfon) then
              ubar = usc
              vbar = vsc
            else
              ubar = s%u(i,j)
              vbar = s%v(i,j)
            end if
            ue = ubar * gm%flv%ex(k) + vbar * gm%flv%ey(k)   ! 正 = 域外へ
            ! 辺の水の流量に沿う配分(§152.3)では、面の水の流量が外向きのときだけ流出させる
            okout = (ue > 0.0)
            if (gm%flv%route) then
              qwf = m_swflow_enc_edge_flux(i, j, in, jn)
              okout = (qwf > 0.0)
            end if
            if (okout .and. .not. bc_inflow_nooutflow(i, j, in, jn)) then
              hhe = max(hhe, p%dv)
              rne = min(g%rn(i,j), gm%rns)   ! 砂粒の粗度(sed_rn。§212)
              taus = taufac_h(gm%flv, hhe) * rne**2 * vve**2 / (gm%sgrav * gm%d50 * hhe**(1.0/3.0))
              if (gm%vtb) taus = taus + gm%ct(i,j) * vve**2 / (gm%sgrav * p%gg * gm%d50)   ! 幹の後流の乱れ(§208)
              if (ssh) taus = taus * slope_shear_factor(g, s, i, j)   ! 斜面に沿うせん断(§93)
              if (wfon) then                 ! 攪拌(§90。内部の辺と同じ)
                tauc = taufac_h(gm%flv, hhe) * rne**2 * vvc**2 / (gm%sgrav * gm%d50 * hhe**(1.0/3.0))
                if (ssh) tauc = tauc * slope_shear_factor(g, s, i, j)
                cphi = wfsed_cphi(uec, vec, s%wvex(i,j), s%wvey(i,j))
                tmax = wfsed_taumax(tauc, sqrt(2.0) * s%wvub(i,j), s%wvae(i,j), cphi, &
                                    gm%wfs%z0b, gm%wfs%twb)
                fadv = 0.0
                if (tmax > 0.0) fadv = sqrt(taus / tmax)
                taus = tmax
              end if
              if (taus > gm%tausc) then
                if (gm%f_qbform == 1) then       ! 芦田・道上
                  qbs = 17.0 * taus**1.5 * (1.0 - gm%tausc / taus) &
                                         * (1.0 - sqrt(gm%tausc / taus))
                else                             ! MPM
                  qbs = 8.0 * (taus - gm%tausc)**1.5
                end if
                qb = qbs * gm%flv%qbcoef
                if (wfon) qb = qb * fadv
                dirp = ue / vve
                gqx = 0.0
                if (gm%flv%f_dir) then           ! 向きの補正(内部の辺と同じ。外向きの流出だけ。§152.14)
                  gam = gm%flv%gcoef * sqrt(gm%tausc / taus)
                  gqx = outface_dir(gm%flv, p, g, s, i, j, in, jn, k, ubar / vve, vbar / vve, gam)
                  dirp = max(dirp + gqx, 0.0)
                end if
                if (gm%flv%route) then
                  ! 面の水の流量は家屋の空隙率を含む。割る流量は自セルの値
                  gq = qb / route_q(gm%flv%qc(i,j), gm%flv%qc(i,j), qwf, gm%flv%rq(k)) * qwf
                  if (gm%flv%f_dir) then
                    gqx = qb * gqx * gm%flv%wl(k)
                    if (chn%have_frw) gqx = gqx * chn%frw(ke(k), i+die(k), j+dje(k))
                    if (chn%have_fwd) gqx = gqx * chn%fwd(ke(k), i+die(k), j+dje(k))
                    if (chn%have_gvw) gqx = gqx * s%gv(i,j)
                    gq = max(gq + gqx, 0.0)
                  end if
                else
                  gq = qb * dirp * gm%flv%wl(k)
                  if (chn%have_frw) gq = gq * chn%frw(ke(k), i+die(k), j+dje(k))
                  if (chn%have_fwd) gq = gq * chn%fwd(ke(k), i+die(k), j+dje(k))
                end if
                if (gm%flv%taueff) gq = gq * taueff_fac(p%gg, rne, hhe, taus, gm%d50)   ! 有効掃流力(§121)
                ! 定着(§84.6): 域外への流出は自セルが供給側(流入の給砂は不変)
                if (gm%f_fixation > 0 .and. gq > 0.0) then
                  afx = s%fx(i,j)
                  if (afx > 0.0) then
                    tsce = gm%tausc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (qbs_form(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    if (j <= dcp%je) nfix = nfix + 1
                  end if
                end if
                ! 岩盤下刻(§89)の利用可能率: 域外への流出は自セルが供給側
                if (gm%f_rockinc > 0 .and. gq > 0.0) gq = gq * rock_avail(s%sd(i,j), gm%rk%hsinv)
                ! 家屋の空隙率(§148.4): 枠の面の通過率は自セルの空隙率(水の自由流出の面と同じ)
                if (chn%have_gvw .and. .not. gm%flv%route) gq = gq * s%gv(i,j)
                winvd = 1.0
                if (chn%have_width) winvd = 1.0 / chn%wfrac(i,j)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                if (gq > 0.0) then
                  ! 流出: 供給側 = 自セルの可動層クランプ
                  if (dze > s%sd(i,j)) then
                    gq = gq * (s%sd(i,j) / dze)
                    dze = s%sd(i,j)
                  end if
                end if
                ! 変動上限ガード(流出・流入とも)
                if (dze > gm%dzmax) then
                  gq = gq * (gm%dzmax / dze)
                  if (j <= dcp%je) nclip = nclip + 1
                end if
              end if
            end if
          end if
          ! 格納は所有者正準の向き(sign_e を乗じて格納すると、ループ2の
          ! sign_e(k) 倍の読み出しで gq = 域外向き正 が復元される)
          gm%wrk%q(ke(k), i+die(k), j+dje(k)) = sign_e(k) * gq
        end do
      end if
    end do
  end do
  !$omp end parallel do

  ! --- 側方 Neumann の辺(§90): 境界面に内側へ平行移動した内部のエッジの流束を写す ---
  if (bcs%have_open_bc) call neumann_bed_pass(gm, g, s)

  ! --- 容量給砂(§84.9): 流入面の供給 = 倍率 × 流入セルの内部エッジへの正味流出 ---
  if (bcs%have_open_bc .and. gm%f_bcfeed > 0) call feed_pass(gm, p, g, s, dts)

  ! --- 側岸侵食(§84.4): 河岸面エッジに河岸→脚部の流砂を加算する ---
  if (gm%f_berode > 0) call bank_edge_pass(gm, p, g, s, dts)

  ! --- 供給量制限 → 発散 → z と sd の共動更新(共有の適用経路) ---
  call apply_edge_flux(gm, g, s, dts)

  ! ガード発動の累計(dispose で報告。nlim・vleak は apply_edge_flux が加算)
  gm%flv%nclip = gm%flv%nclip + nclip
  gm%fix%nfix = gm%fix%nfix + nfix

end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の辺の掃流砂(§90。外に同じ海岸が続く = 勾配 0): 境界面 (i,j)→(in,jn) に、
! 辺の法線方向に一つ内側へ平行移動した内部のエッジ (i+dI, j+dJ)→(im,jm) の流束を写す
! ((im,jm) は鏡像セル、(dI, dJ) = (im − in, jm − jn))。流れの境界面の通過幅(bc_neumann_fwd)
! と同じ平行移動。開境界の面の扱い(流出は容量、流入は 0 か給砂)では、岸沖の輸送が斜めの面
! から域外へ抜け、流入の行の河床が固定されて、岸沿いに一様な海浜でも辺の行だけ地形が
! 変わった(W4 の海浜の検定で実検出: 沿岸流の行の差が 1 時間で最大の 13%)。
! 写す元のエッジはループ 1 が計算済み(北の辺は行 2 のセル、南の辺は行 ny のセルが所有し、
! 行 je+1 の冗長計算が含む)。写す元が域外・無効セルにかかる面(角)は従来のまま。
! 鏡像が海セル(fn_sw)の面は、内部の陸と海の境のエッジと同じく掃流砂を通さない(§238)。
! 自セルと鏡像のセルの間に仮想壁面がある面は 0(内部の壁のエッジと同じ。§220。壁が辺に直角にまっすぐなら、写す元の
! エッジも壁で 0 なので、変わるのは壁が辺の手前で折れているときだけ)。全壊した破堤口が辺まで続く所では、境界の面も
! 通す(m_swflow_enc_edge_bedshare。§226)。
! 書き手は境界面に接するセルだけ(ループ 1 の開境界の面と同じ = 競合なし)
!----------------------------------------------------------------------
subroutine neumann_bed_pass(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, k, in, jn, im, jm, it, jt
  logical :: nmn
  real :: w
  !$omp parallel do schedule(static) private(i, j, k, in, jn, im, jm, it, jt, nmn, w) &
  !$omp   default(none) shared(dcp, g, s, gm)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) > 0) cycle
        call bc_neumann_cell(in, jn, nmn, im, jm)
        if (.not. nmn) cycle
        if (g%x(im,jm) <= 0) cycle
        if (g%sw(im,jm) > 0) then                  ! 海セルとの境の面(§238)
          gm%wrk%q(ke(k), i+die(k), j+dje(k)) = 0.0
          cycle
        end if
        it = i + (im - in)
        jt = j + (jm - jn)
        if (it < 1 .or. it > dcp%nx_g .or. jt < 1 .or. jt > dcp%ny_g) cycle
        if (g%x(it,jt) <= 0) cycle
        if (g%sw(it,jt) > 0) cycle
        gm%wrk%q(ke(k), i+die(k), j+dje(k)) = gm%wrk%q(ke(k), it+die(k), jt+dje(k))
        w = m_swflow_enc_edge_bedshare(g, s, i, j, im, jm, it, jt)
        if (w /= 1.0) gm%wrk%q(ke(k), i+die(k), j+dje(k)) = gm%wrk%q(ke(k), i+die(k), j+dje(k)) * w
      end do
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 容量給砂(f_bcfeed = 1。§84.9): 開いた流入面(面法線流速 < 0)をもつセルに
! ついて、8 スロット全部(内部エッジと、過渡で流出面になった境界面を含む。
! 壁の面スロットは書かれず 0)の正味流出 dv(流出が正)を読み、流入面の供給を
! −bcfac·dv/n_in(面が複数なら等分)として面スロットに書く。bcfac = 1 なら
! 流入セルの河床は厳密に固定(供給 = 正味流出)、0 は無給砂。0 < bcfac < 1 は
! 入口の低下を減らすが比例はしない(穴ができると正味流出が減り供給も減る。
! 部分給砂は inflow_qb で与える)。正味が堆積(dv < 0)なら供給は負 = 流入面から
! 持ち出す(過渡の横方向輸送で入口の一部の行が受け取る分。bcfac = 1 の河床
! 固定を厳密にする条件)。
! ループ 1 の後に自帯のセルで実行する(近傍が書いた k>=5 のエッジも
! 行 je+1 の冗長計算で揃っている。面スロットの書き手は本セルだけ = 競合なし)。
! 台帳 vcfeed は自帯の供給の固体体積。
!----------------------------------------------------------------------
subroutine feed_pass(gm, p, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, nin, m, im, jm
  integer :: kin(1:8)
  real :: dv, ue, feed, vcfeed
  logical :: nmn
  vcfeed = 0.0
  !$omp parallel do schedule(static) reduction(+: vcfeed) &
  !$omp   private(i, j, k, in, jn, nin, m, kin, dv, ue, feed, im, jm, nmn) &
  !$omp   default(none) shared(dcp, g, s, p, gm, dts)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) <= p%dd) cycle
      nin = 0
      dv = 0.0
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        dv = dv + sign_e(k) * gm%wrk%q(ke(k), i+die(k), j+dje(k))
        if (g%x(in,jn) > 0) cycle
        if (.not. bc_open_face(in, jn)) cycle
        ! 側方 Neumann の面は neumann_bed_pass が内側の流束を写した(給砂しない)
        call bc_neumann_cell(in, jn, nmn, im, jm)
        if (nmn) cycle
        ue = s%u(i,j) * gm%flv%ex(k) + s%v(i,j) * gm%flv%ey(k)   ! 正 = 域外へ
        if (ue < 0.0) then
          nin = nin + 1
          kin(nin) = k
        end if
      end do
      if (nin == 0) cycle
      feed = gm%flv%bcfac * dv / nin           ! 符号付き(正味堆積なら負 = 持ち出し)
      do m = 1, nin
        k = kin(m)
        gm%wrk%q(ke(k), i+die(k), j+dje(k)) = sign_e(k) * (-feed)
      end do
      vcfeed = vcfeed + feed * nin * dts
    end do
  end do
  !$omp end parallel do
  gm%flv%vcfeed = gm%flv%vcfeed + vcfeed
end subroutine


!----------------------------------------------------------------------
! 区間流入の掃流砂源泉 inflow_qb(§84.9): m_boundary が makebdc で書く
! セル別の固体流砂量表 b%qbin (m3/s) を、流入セルの河床へ Δz = Qb·dts·poroi/A
! (河道幅有効時は河道底面積あたり)として加え、z・sd を共動更新する。
! 流入セルは容量輸送でこれを運ぶ(容量を超えれば盛り上がる = 置き土)。
! 近傍参照の calc_fluvial が続くので z・sd のハロを最新化する
!----------------------------------------------------------------------
module subroutine apply_bedfeed(gm, g, s, b, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_boundary), intent(in) :: b
  real, intent(in) :: dts
  integer :: i, j
  real :: dz, winvd, vfeed
  vfeed = 0.0
  !$omp parallel do schedule(static) private(i, j, dz, winvd) reduction(+: vfeed) &
  !$omp   default(none) shared(dcp, g, b, chn, dts, gm, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (b%qbin(i,j) <= 0.0) cycle
      winvd = 1.0
      if (chn%have_width) winvd = 1.0 / chn%wfrac(i,j)
      dz = b%qbin(i,j) * dts * gm%wrk%ainv * winvd * gm%poroi
      s%z(i,j) = s%z(i,j) + dz
      s%sd(i,j) = s%sd(i,j) + dz
      vfeed = vfeed + b%qbin(i,j) * dts
    end do
  end do
  !$omp end parallel do
  gm%flv%vfeed = gm%flv%vfeed + vfeed
  call par_halo_cell(s%z)
  call par_halo_cell(s%sd)
end subroutine


!----------------------------------------------------------------------
! 共有エッジ流量 wrk%q(固体体積の流量。k=1..4 の所有成分+開境界面の
! k>=5 スロット)を河床に適用する: 供給量制限(ループ 1.5)→ 発散(ループ 2)
! → z と sd の共動更新+地下水容量の整合。fluvial と bank(崩落)が共用
! (§84.1)。書き手の契約: 呼び出し側は対象セルの 4 成分と、x<=0 の近傍に
! 向く面スロットを 0 を含めて必ず上書きしてから呼ぶ
!----------------------------------------------------------------------
module subroutine apply_edge_flux(gm, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, istep
  real :: dv8, dz, cap, fx, winv, qk, fd, vout, vcap
  integer :: nlim
  real :: vleak
  logical :: have_sf, have_ht
  real :: ff, tout, vfo, vfi, dsf, vfree, vo8

  nlim = 0
  vleak = 0.0
  ! 河床の細粒分の帳簿(§84.10)の有無(全ランク同一)。無効時は下の分岐が
  ! 一切入らず既存の式のまま(ビット一致)
  have_sf = (gm%f_bedfines > 0)
  vfree = 0.0
  ! 崩落土塊の搬出(§84.17。rf_bank = 1): calc_rockfall 自身の適用以外(掃流砂・
  ! 側岸侵食・安息角崩落)では、セルの総流出の厚さ分だけ崖錐 ht を先に減らす
  ! (流入は崖錐にしない)。無効時は分岐に入らず既存の式のまま(ビット一致)
  have_ht = .false.
  if (gm%f_rockfall > 0) have_ht = (gm%rf%bank .and. .not. gm%rf%own)

  ! --- ループ1.5: 供給量制限(セルの総流出要求 > 可動層 sd なら縮小) ---
  ! エッジ別の可動層クランプは「このエッジ単独」の上限なので、複数エッジが
  ! 同時に流出すると合計が sd を超え、ループ2の岩盤床クリップ(保存則の
  ! 破れ = vleak)に落ちていた。ここで風上セルごとに総流出要求を集計し、
  ! 超過分を縮小率 fdon(0〜1)にして「そのセルを風上とする全エッジ」に
  ! 乗じる(bedslide のドナー律速と同型)。評価は自帯のみ、ハロ交換で
  ! 隣接ランクの帯界面セルの値を受け取り、ループ2の両側が同じ fdon を
  ! 読む = 反対称性(土砂体積保存)は保たれる。制限が発動しないセルは
  ! fdon = 1.0 の乗算で結果は厳密に不変(発動なしの既存ケースはビット一致)
  !$omp parallel do schedule(static) reduction(+: nlim) private(i, j, k, qk, vout, vcap, winv, ff, tout) &
  !$omp   default(none) shared(dcp, g, gm, have_sf, chn, s, dts)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%flv%fdon(i,j) = 1.0
      if (have_sf) gm%fin%ff(i,j) = 0.0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      vout = 0.0
      do k = 1, 8
        qk = sign_e(k) * gm%wrk%q(ke(k), i+die(k), j+dje(k))   ! 正 = 流出
        if (qk > 0.0) vout = vout + qk
      end do
      if (vout > 0.0) then
        winv = 1.0
        if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
        ! 供給可能量を流量に換算: sd = vcap * dts * ainv * winv * poroi
        ! (sd の丸めの負値は 0 と見なす = 供給なし)
        vcap = max(s%sd(i,j), 0.0) / (dts * gm%wrk%ainv * winv * gm%poroi)
        if (vout > vcap) then
          gm%flv%fdon(i,j) = vcap / vout         ! sd = 0(岩盤)なら 0
          nlim = nlim + 1
        end if
        ! 河床の細粒分の帳簿(§84.10): このセルの流出に占める細粒分の割合 ff。
        ! 交換層の組成 min(1, sf/min(L_a, sd)) から始め、細粒分の流出 <= sf、粗粒分の
        ! 流出 <= sd − sf を満たす範囲に入れる(流出の総厚 tout <= sd は供給量
        ! 制限が保証するので両立する区間は空でない)
        if (have_sf) then
          ff = 0.0
          if (s%sf(i,j) > 0.0) then
            ff = fines_avail(gm%fin, s%sf(i,j), s%sd(i,j))
            tout = vout * gm%flv%fdon(i,j) * dts * gm%wrk%ainv * winv * gm%poroi
            if (tout > 0.0) then
              ff = min(ff, s%sf(i,j) / tout)
              ff = max(ff, 1.0 - max(s%sd(i,j) - s%sf(i,j), 0.0) / tout)
              ff = min(ff, 1.0)
            end if
          end if
          gm%fin%ff(i,j) = ff
        end if
      end if
    end do
  end do
  !$omp end parallel do
  call par_halo_cell(gm%flv%fdon)
  if (have_sf) call par_halo_cell(gm%fin%ff)

  ! --- ループ2: 発散 → z と sd の共動更新 + 地下水容量の整合 ---
  !   各エッジ流量に風上セルの fdon を乗じて集計する(風上が域外 = 開境界
  !   からの流入は縮小なし。近傍の fdon 読みは x 番兵ガードの内側で — §12)
  !   (集計式は従来の dv8 + sign_e(k)*(…) の形のまま。fdon = 1 のとき q*1.0 = q が
  !   厳密なので、縮小のない計算は縮小を入れる前と同じ値になる。この形は、reference が
  !   -Ofast のビルドの値だったときに、積和の縮約の形を変えないために選んだ(縮小率を
  !   加算後に掛ける形に書き換えると、縮約の形が変わり最終桁が動いた)。既定のビルドの
  !   reference(§169)では、この理由はもう当たらない。§171.4)
  !$omp parallel do schedule(static) reduction(+: vleak, vfree) &
  !$omp   private(i, j, k, in, jn, dv8, dz, cap, fx, winv, qk, fd, vfo, vfi, dsf, vo8) &
  !$omp   default(none) shared(dcp, g, gm, have_ht, have_sf, chn, dts, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dv8 = 0.0
      vfo = 0.0
      vfi = 0.0
      vo8 = 0.0
      do k = 1, 8
        qk = gm%wrk%q(ke(k), i+die(k), j+dje(k))
        fd = 1.0
        if (sign_e(k) * qk > 0.0) then
          fd = gm%flv%fdon(i,j)
        else if (sign_e(k) * qk < 0.0) then
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) > 0) fd = gm%flv%fdon(in,jn)
        end if
        dv8 = dv8 + sign_e(k) * (qk * fd)
        if (have_ht) then
          if (sign_e(k) * qk > 0.0) vo8 = vo8 + sign_e(k) * (qk * fd)
        end if
        if (have_sf) then
          ! 河床の細粒分の帳簿(§84.10): 細粒分は掃流砂と一緒に動く(等移動度。
          ! 流出は供給側の組成 ff_own、流入は供給側の ff_nb の分だけ sf に入る)。
          ! 域外(開境界 = 容量給砂)からの流入は受け手自身の ff の組成(給砂 =
          ! 流入セルが出すものと同じ → 入口の z・sf とも固定)。浮遊砂との交換は
          ! calc_suspend の E-D だけが担う(掃流砂の浸食で解放された細粒分を
          ! その場で懸濁させると、浮遊の容量 C_eq と無関係に hs が増えて滞水域に
          ! 積もり、morfac 併用で発散した。実検出)
          if (sign_e(k) * qk > 0.0) then
            vfo = vfo + sign_e(k) * (qk * fd)
          else if (sign_e(k) * qk < 0.0) then
            if (g%x(in,jn) > 0) then
              vfi = vfi - sign_e(k) * (qk * fd) * gm%fin%ff(in,jn)
            else
              vfi = vfi - sign_e(k) * (qk * fd) * gm%fin%ff(i,j)
            end if
          end if
        end if
      end do
      ! 河道幅有効時は体積発散を河道底面積 wfrac*dx*dy で厚さに換算
      ! (Δz の河道底集中。無効時は 1.0 の乗算で厳密に不変)
      winv = 1.0
      if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
      dz = -dv8 * dts * gm%wrk%ainv * winv * gm%poroi
      ! 岩盤床クリップ(供給量制限の後は丸め誤差分しか残らないはずの
      ! 最終防衛。失った体積は vleak に計上して黙らない)
      if (dz < -s%sd(i,j)) then
        vleak = vleak + (-dz - s%sd(i,j)) / gm%poroi / gm%wrk%ainv / winv
        dz = -s%sd(i,j)
      end if
      ! 共動更新(z と sd が同じ Δz で動く → 帯水層底 (z - sd) は不変)
      s%z(i,j) = s%z(i,j) + dz
      s%sd(i,j) = s%sd(i,j) + dz
      ! 崩落土塊の搬出(§84.17): 総流出の厚さ分だけ崖錐を先に減らす(0 でクランプ)
      if (have_ht) then
        if (vo8 > 0.0) s%ht(i,j) = max(s%ht(i,j) - vo8 * dts * gm%wrk%ainv * winv * gm%poroi, 0.0)
      end if
      ! 河床の細粒分の帳簿(§84.10): 掃流砂に同伴する細粒分の収支で sf を動かす
      ! (ff の構成で流出 <= sf。丸めの分は 0 <= sf <= sd にクリップ)
      if (have_sf) then
        dsf = (vfi - vfo * gm%fin%ff(i,j)) * dts * gm%wrk%ainv * winv * gm%poroi
        if (dsf < -s%sf(i,j)) dsf = -s%sf(i,j)
        s%sf(i,j) = s%sf(i,j) + dsf
        if (s%sf(i,j) > s%sd(i,j)) s%sf(i,j) = s%sd(i,j)
        if (vfo > 0.0) vfree = vfree + vfo * gm%fin%ff(i,j) * dts
      end if
      ! 浸食で地下水容量が現在の貯留を下回ったら、超過分を地表水へ渡す
      ! (飽和表土が削られ、含まれていた水が地表に出る。反対称適用)
      if (s%gw_active) then
        cap = s%sd(i,j) * g%sy0
        if (s%hg(i,j) > cap) then
          fx = s%hg(i,j) - cap
          s%hg(i,j) = cap
          if (sect_cell(s, i, j)) then
            call sect_add_vh(s, i, j, fx * gw_to_h(s, i, j))   ! σ は体積で(§26.2)
          else
            s%h(i,j) = s%h(i,j) + fx * gw_to_h(s, i, j)   ! 河道の平面へ(§26.1)
          end if
        end if
      end if
    end do
  end do
  !$omp end parallel do

  gm%flv%nlim = gm%flv%nlim + nlim
  if (have_sf) gm%fin%vfree = gm%fin%vfree + vfree
  gm%flv%vleak = gm%flv%vleak + vleak

  ! --- 台帳: 開境界を通った掃流砂の正味の固体体積(流出 − 流入。§89.12。結果は変えない) ---
  !   開いた面は領域の枠(bc_open_face)にしかないので、枠に接するセルだけを見る(枠の行は
  !   全列、ほかの行は i = 1 と nx_g)。ループ 2 と同じく、流出は供給量制限の後の q × fdon、
  !   流入(容量給砂。入口の持ち出しは負の給砂 = 流出)は q のまま。壁の面のスロットは書き手が
  !   0 にしている(§19.10)ので、枠外に向く面の和が開境界の正味の出入りになる。行ごとの
  !   部分和(par_sum_rows で決定的に集計)。掃流砂が無効なら確保されない
  if (bcs%have_open_bc .and. allocated(gm%flv%voutrow)) then
    !$omp parallel do schedule(static) private(i, j, k, in, jn, istep, qk, vout) &
    !$omp   default(none) shared(dcp, g, gm, dts)
    do j = dcp%js, dcp%je
      istep = 1
      if (j /= 1 .and. j /= dcp%ny_g) istep = max(1, dcp%nx_g - 1)
      do i = 1, dcp%nx_g, istep
        if (i < g%wx(1,j) .or. i > g%wx(2,j)) cycle
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        vout = 0.0
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (in >= 1 .and. in <= dcp%nx_g .and. jn >= 1 .and. jn <= dcp%ny_g) cycle
          qk = sign_e(k) * gm%wrk%q(ke(k), i+die(k), j+dje(k))
          if (qk > 0.0) then
            vout = vout + qk * gm%flv%fdon(i,j)
          else
            vout = vout + qk
          end if
        end do
        if (vout /= 0.0) gm%flv%voutrow(j) = gm%flv%voutrow(j) + real(vout * dts, real64)
      end do
    end do
    !$omp end parallel do
  end if

end subroutine


!----------------------------------------------------------------------
! 波浪場の攪拌と輸送の掃流砂の推定(f_wfsed。出力 Qbx・Qby。§90)
!   セルの値で q_b = q*(τ*_max) √(τ*_s/τ*_max) √(sgd³)(calc_fluvial のエッジと同じ式。τ*_s は
!   輸送の速度 u_s = u^E + u_a ê_θ の Manning のせん断)を u_s の向きに置く。河床勾配・二次流の補正、可動層・変動上限のクランプ、河岸面の
!   規則は含まない(輸送の容量の目安。土砂の保存はエッジの流束が担う)
!----------------------------------------------------------------------
subroutine wfsed_bed_diag(gm, p, g, s)
  type(t_geomorph), intent(in) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: uec, vec, usc, vsc, vv, vs, hh, rne, tauc, taus, tmax, qb
  logical :: stk, asym
  logical :: ssh                  ! 斜面に沿う底面せん断(f_gravity_correction = 2。§93)
  stk = allocated(s%wvus)
  asym = allocated(s%wvua)
  ssh = slope_shear_on()
  !$omp parallel do schedule(static) private(i, j, uec, vec, usc, vsc, vv, vs, hh, rne, tauc, taus, tmax, qb) &
  !$omp   default(none) shared(dcp, g, s, p, stk, asym, gm, ssh)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      s%sqbx(i,j) = 0.0
      s%sqby(i,j) = 0.0
      if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
      if (s%h(i,j) <= p%dd) cycle
      call wfsed_cell_vel(s, stk, asym, i, j, uec, vec, usc, vsc)
      vv = sqrt(uec * uec + vec * vec)
      vs = sqrt(usc * usc + vsc * vsc)
      if (vs <= 0.0) cycle
      hh = max(s%h(i,j), p%dv)
      rne = min(g%rn(i,j), gm%rns)       ! 砂粒の粗度(sed_rn。§212)
      tauc = taufac_h(gm%flv, hh) * rne**2 * vv**2 / (gm%sgrav * gm%d50 * hh**(1.0/3.0))
      taus = taufac_h(gm%flv, hh) * rne**2 * vs**2 / (gm%sgrav * gm%d50 * hh**(1.0/3.0))
      if (ssh) taus = taus * slope_shear_factor(g, s, i, j)   ! 斜面に沿うせん断(§93)
      if (ssh) tauc = tauc * slope_shear_factor(g, s, i, j)
      tmax = wfsed_taumax(tauc, sqrt(2.0) * s%wvub(i,j), s%wvae(i,j), &
                          wfsed_cphi(uec, vec, s%wvex(i,j), s%wvey(i,j)), gm%wfs%z0b, gm%wfs%twb)
      if (tmax <= gm%tausc) cycle
      qb = qbs_form(gm%f_qbform, tmax, gm%tausc) * gm%flv%qbcoef * sqrt(taus / tmax)
      s%sqbx(i,j) = qb * usc / vs
      s%sqby(i,j) = qb * vsc / vs
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 波浪場の攪拌と輸送(f_wfsed。§90)の、セルの 2 つの速度
!   (ue, ve): 攪拌の流れ = Euler 平均流速 u^E = u − r u^S(stk: GLM のときだけ Stokes ドリフトを引く。
!             r = s%wv_ramp は立ち上げの係数)
!   (us, vs): 土砂を運ぶ速度 u_s = u^E + u_a ê_θ(asym: 波の歪度・非対称の岸向きの速度 u_a を波向きに足す)
!   calc_fluvial のループ 1(内部の辺の両セルと開境界の面の自セル)と wfsed_bed_diag が呼ぶ
!----------------------------------------------------------------------
pure subroutine wfsed_cell_vel(s, stk, asym, i, j, ue, ve, us, vs)
  type(t_state), intent(in) :: s
  logical, intent(in) :: stk, asym
  integer, intent(in) :: i, j
  real, intent(out) :: ue, ve, us, vs
  ue = s%u(i,j)
  ve = s%v(i,j)
  if (stk) then
    ue = ue - s%wv_ramp * s%wvus(i,j)
    ve = ve - s%wv_ramp * s%wvvs(i,j)
  end if
  us = ue
  vs = ve
  if (asym) then
    us = us + s%wvua(i,j) * s%wvex(i,j)
    vs = vs + s%wvua(i,j) * s%wvey(i,j)
  end if
end subroutine


!----------------------------------------------------------------------
! 平衡流砂量(無次元)。ループ 1 の式と同じ形(定着の τ*c,eff で再評価する用)
!----------------------------------------------------------------------
pure function qbs_form(form, taus, tsc) result(qbs)
  integer, intent(in) :: form
  real, intent(in) :: taus, tsc
  real :: qbs
  if (form == 1) then                ! 芦田・道上
    qbs = 17.0 * taus**1.5 * (1.0 - tsc / taus) * (1.0 - sqrt(tsc / taus))
  else                               ! MPM
    qbs = 8.0 * (taus - tsc)**1.5
  end if
end function

!----------------------------------------------------------------------
! 平衡二次流の係数 sec_nstar・sec_rmax・sec_vmin・sec_sat の検査と設定(gm%sec。§84.3・§182・§183)
!   掃流砂の向きの補正(f_secflow。init_fluvial)と浮遊砂の二次流の輸送(susp_secflow。init_suspend)が
!   共用する。先に呼んだ方が設定し、2 度目は何もしない(同じ namelist の値なので食い違わない)。
!   flag は係数を使う機能の namelist 名(停止のメッセージ用)。採用値の表示は呼び出し側
!----------------------------------------------------------------------
module subroutine set_secflow_coef(gm, list, flag)
  type(t_geomorph), intent(inout) :: gm
  type(t_list_geomorph), intent(in) :: list
  character(len=*), intent(in) :: flag
  if (gm%sec%nstar > 0.0) return
  if (list%sec_nstar <= 0.0) then
    call par_stop("list_geomorph: " // flag // "=1 requires sec_nstar > 0 " &
                  // "(coefficient of the near-bed transverse velocity ratio r = N* h kappa)")
  end if
  if (list%sec_rmax <= 0.0) call par_stop("list_geomorph: sec_rmax must be > 0")
  if (list%sec_vmin < 0.0) call par_stop("list_geomorph: sec_vmin must be >= 0")
  gm%sec%nstar = list%sec_nstar
  gm%sec%rmax = list%sec_rmax
  gm%sec%vmin = list%sec_vmin
  gm%sec%sat = list%sec_sat            ! 急な湾曲での二次流の飽和(値の検査は m_geomorph_init。§183)
end subroutine

end submodule
