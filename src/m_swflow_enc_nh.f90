!======================================================================
! 非静水圧(1 層 NH)補正(m_swflow_enc の submodule)
!
!   設計の正本は docs/nonhydrostatic_plan.md(§5 推奨方式、§6 活性集合)、
!   決定の記録は developer.md §69。要点:
!
!   - 現行の静水圧ステップ(momentum: 適応 RK・保存形移流・摩擦・堤防・
!     構造物 → par_edge_merge → boundary_uvmn)を predictor とし、その
!     直後(continuous の前)に 1 回だけ補正する(fractional step)。
!   - 静水圧の全加速度 a*_e = (u*_e − u^n_e)/Δt に対し、1 層 NH を
!         (I − β G D) a = a*,   β_i = (h_i^n)² / 4
!     とみなす。セルスカラー φ_i = β_i (D a)_i を導入すると
!         φ_i − β_i Σ_k w_k (φ_{n_k} − φ_i) = β_i (D a*)_i
!     (w_k = l8(k)/(A·w8dr(k))、和は NH エッジ)で、これを反復で解き
!         u^{n+1}_e = u*_e + Δt (φ_n − φ_c)/w8dr(k),  mn1_e = u^{n+1}_e · he
!     と NH エッジを補正する。he は momentum が面流束に使ったエッジ水深
!     (nh_he)。両セルが同じ mn1 を見るので質量保存は現行どおり厳密。
!   - 線形(1 次元・平坦床)では ω² = gHΛ/(1 + βΛ)(1 層 Keller-box 型)
!     を半離散で厳密に再現する。補正は加速度に 0 < P ≤ 1 のフィルタを
!     掛けるだけなので新しい速い波を生まず CFL は変わらない。
!   - NH セル: x>0・sw=0・h ≥ nh_hmin・gv=1・幅河道外・σ 非適用。
!     NH エッジ: 両セルが NH かつ 堤防壁・海岸堤防の壁・skip8 でない(壁の辺は
!     momentum が流速・流量を上書きするので補正しない。§186.1)。マスク外は
!     φ = 0(Dirichlet)で補正しない(静水圧に退化)。
!   - ソルバ: 1 Jacobi(二重バッファ・毎掃引 halo 交換・残差最大の
!     allreduce)、2 CG(対称形 (1/β)φ + Lφ = Da*)、3 対角の前処理を
!     付けた CG(既定。底面勾配項を含む式は BiCGStab。§69.16)。内積は
!     行部分和 → par_sum_rows の決定的総和。いずれもスレッド数・ランク数に
!     依らずビット一致する。反復回数は全ランク同一(collective を同じ回数)。
!   - 底面勾配項(f_nh_slope=1。Version 2): 鉛直速度に底面の運動学条件
!     w_b = u·∇z_b を加え、圧力項に (φ/h)∇(h + 2z_b) を含める。
!         φ_i = (h_i/4) Σ_k wd_k (h_i − Δz_k) a_k^out
!         a_e = a*_e + (φ_n − φ_c)/d + (φ_c + φ_n)·σ_e,  σ_e = Δ(h+2z)/(2 h_e d)
!     (8 方向の重み Σ_k l8 d_k n_k n_kᵀ/(2A) = I により a·∇z_b を離散化)。
!     作用素が非対称になるため、nh_solver = 2 の CG は平坦部分を解き勾配項を
!     Picard 反復で回す(warm start)。3 は全項を含む式を BiCGStab で 1 回で
!     解き、Jacobi は全項をそのまま回す。f_nh_slope=0 では Version 1 と
!     演算が同一。
!   - 動く底面の加速度項(f_nh_bottom=1。plan §16): w̄ に ż_b が加わり
!     φ に底面の鉛直加速度の源項が入る。z̈_b は射影時に見える s%z と
!     私有の z_prev・ż_prev の 2 階差分(一段遅れ。セル局所・通信なし。
!     bedslide・geomorph・lavaflow・API の z 更新のすべてに効く)。源項は
!     −(h/4)(z̈ + z̈_s)、z̈_s = (1 + βL)⁻¹ z̈(同じ作用素で 1 回余分に解く
!     Helmholtz 平滑化。nh_solver = 2・3 は平坦部分の作用素)。これで底面変位→水面のフィルタが 1/(1 + βk²)²
!     (Kajiura の 1/cosh(kH) に k⁴ まで一致、全波数で非負、格子スケールで 0)
!     になる。素朴な −(h/2) z̈ は (1 − βk²)/(1 + βk²) で kH > 2 で符号が
!     反転し、慣性なしの底層(f_bedslide)と格子スケールの正帰還で発散した
!     (§69.10)。初めからの計算の最初の射影は z̈ = 0(再開では保存した z_prev・ż_prev から続ける)。
!     底面が静止のステップ(max|z̈| = 0。allreduce)は余分な解を省く。
!   - 鉛直加速度の移流項(f_nh_advection=1。developer.md §165): 層平均の鉛直
!     加速度を流れに乗った微分 D w̄/Dt で取る。平坦な床では
!         φ = β [∇·a + u·∇(∇·u) − (∇·u)²]
!     で、後ろの 2 項 N をステップ頭の流速 u^n(uv0)から求め、前のステップの値と
!     外挿した半ステップ先の値 (3/2)N^n − (1/2)N^{n−1} を右辺の D a* に足す
!     (advective_terms)。流れの上の波の分散関係が流れに乗った座標の形に、
!     振幅の大きい波の速さが完全非線形の式に近づく。N^{n−1}(nprv)がないとき
!     (初めからの計算の最初のステップと、NH 候補に入った直後のセル)は N^n だけを使う。
!     f_nh_advection=0 では配列を確保せず、演算は従来と同一。
!   - NH OFF(f_nonhydrostatic=0)では配列を確保せず、何も呼ばない
!     (メモリ・CPU・通信ゼロ追加 = 既存 reference とビット一致)。
!   - リスタート: 次のステップへ持ち越す値(自動で決めた縁の幅 bcm、z_prev・ż_prev、判定 1 の brk、N^{n−1}、
!     ν_b、子格子へ渡す φ)を、使うものだけ swflow_enc.dat の末尾に保存し、再開で読む(nh_save・nh_restore。
!     §69.14)。子格子へ渡さない φ はステップ内の診断量で、保存しない。
!   - ネスティングの帯(nesting_plan §16): 子格子では帯のセルを φ の Dirichlet
!     既知セル(dmask / dval = 親の φ)にする。候補から外し、帯〜内部のエッジは
!     NH エッジ(既知値が右辺に回る = CG・BiCGStab は warm start、Jacobi は近傍を
!     直接読む)。帯〜内部のエッジの補正は親が同じエッジに施した補正と一致するので、
!     比 1:1 では子の内部の φ が親の制限に等しい(解の一意性。CG・BiCGStab の反復列は
!     領域依存なので一致は許容残差の精度)。have_dir が偽なら分岐なし。
!======================================================================
submodule(m_swflow_enc) m_swflow_enc_nh
  use m_state, only : t_state
  use m_parallel, only : dcp, nproc, par_copied_row, par_halo_cell, par_edge_merge, par_allreduce_max, &
                         par_allreduce_sumi, par_sum_rows, par_info, par_warn, par_stop, is_root
  use m_restart, only : restart_write_cell, restart_read_cell, restart_skip
  use m_util, only : itoa
  use, intrinsic :: iso_fortran_env, only : real64
  implicit none

  ! 私有状態 t_enc_nh / nh_mod は親モジュールに置く(§13 の様式。文脈の付け替えの対象)

  ! 8 近傍番号 → エッジ成分・符号(continuous と同じ規約)
  integer, parameter :: ke8(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1 ]
  real, parameter :: sgn8(1:8) = [ 1., 1., 1., 1., -1., -1., -1., -1. ]
  real, parameter :: nprv_none = huge(1.0)    ! nprv の無効値(前のステップで NH 候補でなかったセル・最初のステップ)
  integer, parameter :: nkeep = 6             ! 保存する値の種類の数(nh_save)
  real, parameter :: share_min = 25.0         ! 縁の外にある割合 (%) が、これより少なければ警告する(独自の目安。§69.15)

contains

!----------------------------------------------------------------------
! 初期化: パラメータ検査と NH ON 時だけの確保
!----------------------------------------------------------------------
module subroutine nh_init(p, g, b, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(in) :: s
  integer :: k, i, j, kk, istage, m, i2, j2, i3, j3, jj
  real :: hmax
  real :: vmax(1)
  logical :: forced

  nhp%nh_active = (nhp%f_nonhydrostatic > 0)
  if (.not. nhp%nh_active) return

  if (nhp%f_nonhydrostatic /= 1) call par_stop("list_enc: f_nonhydrostatic must be 0(off) or 1(1-layer)")
  if (s%debris_active) call par_stop("list_enc: f_nonhydrostatic cannot be combined with debris flow")
  if (nhp%nh_hmin <= p%dd) call par_stop("list_enc: nh_hmin must exceed dd (moving depth threshold)")
  select case (nhp%nh_solver)
    case (1)
      call par_info("swflow_enc: non-hydrostatic correction ON (1-layer, beta=h^2/4), solver=Jacobi")
    case (2)
      call par_info("swflow_enc: non-hydrostatic correction ON (1-layer, beta=h^2/4), solver=CG")
    case (3)
      if (nhp%f_nh_slope == 1) then
        call par_info("swflow_enc: non-hydrostatic correction ON (1-layer, beta=h^2/4), solver=BiCGStab with diagonal preconditioning")
      else
        call par_info("swflow_enc: non-hydrostatic correction ON (1-layer, beta=h^2/4), solver=CG with diagonal preconditioning")
      end if
    case default
      call par_stop("list_enc: nh_solver must be 1(Jacobi), 2(CG) or 3(CG or BiCGStab with diagonal preconditioning)")
  end select
  if (nhp%nh_itmax < 1) call par_stop("list_enc: nh_itmax must be >= 1")
  if (nhp%nh_tol <= 0.0) call par_stop("list_enc: nh_tol must be > 0")
  call par_info("  nh_hmin = "//trim(rtoa(nhp%nh_hmin))//" m, nh_itmax = "//itoa(nhp%nh_itmax)// &
                ", nh_tol = "//trim(rtoa(nhp%nh_tol)))
  select case (nhp%f_nh_adaptive)
    case (0)
    case (1)
      select case (nhp%nh_detector)
        case (1)
          call par_info("  adaptive active set: detector = dispersion chi = |bDa*|/(|a*|+|bDa*|), chi_on = " &
                        //trim(rtoa(nhp%nh_chi_on)))
        case (2)
          call par_info("  adaptive active set: detector = |bDa*|/g, chi_on = "//trim(rtoa(nhp%nh_chi_on)))
        case default
          call par_stop("list_enc: nh_detector must be 1(dispersion chi) or 2(absolute)")
      end select
      if (nhp%nh_chi_on <= 0.0) call par_stop("list_enc: nh_chi_on must be > 0")
      if (nhp%nh_amin < 0.0) call par_stop("list_enc: nh_amin must be >= 0")
      if (nhp%nh_arel < 0.0 .or. nhp%nh_arel >= 1.0) call par_stop("list_enc: nh_arel must be in [0, 1)")
      if (nhp%nh_margin < 0) call par_stop("list_enc: nh_margin must be >= 0")
      call par_info("  seed floor |bDa*| >= max("//trim(rtoa(nhp%nh_amin))//" m/s2, "// &
                    trim(rtoa(nhp%nh_arel))//" x domain max)")
      if (nhp%nh_margin > 0) then
        call par_info("  margin = "//itoa(nhp%nh_margin)//" cells")
      else
        call par_info("  margin = automatic (2H/dx)")
      end if
    case default
      call par_stop("list_enc: f_nh_adaptive must be 0(whole mask) or 1(active set)")
  end select
  select case (nhp%f_nh_slope)
    case (0)
    case (1)
      call par_info("  bottom-slope terms ON (Version 2: w_b = u.grad z_b, (phi/h) grad(h + 2 z_b))")
    case default
      call par_stop("list_enc: f_nh_slope must be 0(flat, Version 1) or 1(bottom-slope terms)")
  end select
  select case (nhp%f_nh_bottom)
    case (0)
    case (1)
      call par_info("  moving-bottom acceleration term ON (source -(h/4)(z'' + (1+bL)^-1 z''), one-step lag)")
    case default
      call par_stop("list_enc: f_nh_bottom must be 0(off) or 1(bottom acceleration term)")
  end select
  select case (nhp%f_nh_advection)
    case (0)
    case (1)
      if (nhp%nh_adv_gmax < 0.0) call par_stop("list_enc: nh_adv_gmax must be >= 0")
      if (nhp%nh_adv_gmax > 0.0) then
        call par_info("  vertical-advection terms ON (phi = beta [D a + u.grad(D u) - (D u)^2], limit (h/2)|N| <= " &
                      //trim(rtoa(nhp%nh_adv_gmax))//" g)")
      else
        call par_info("  vertical-advection terms ON (phi = beta [D a + u.grad(D u) - (D u)^2], no limit)")
      end if
    case default
      call par_stop("list_enc: f_nh_advection must be 0(off) or 1(advective terms of the vertical acceleration)")
  end select
  select case (nhp%f_nh_breaking)
    case (0)
    case (1)
      select case (nhp%nh_break_type)
        case (1)
          if (nhp%nh_break_alpha <= 0.0 .or. nhp%nh_break_beta <= 0.0 .or. nhp%nh_break_beta > nhp%nh_break_alpha) then
            call par_stop("list_enc: nh_break_alpha > nh_break_beta > 0 is required")
          end if
          call par_info("  breaking switch: hydrostatic where d(eta)/dt > alpha sqrt(gh), alpha = " &
                        //trim(rtoa(nhp%nh_break_alpha))//", beta = "//trim(rtoa(nhp%nh_break_beta)))
        case (2)
          if (nhp%nh_break_fr <= 0.0) call par_stop("list_enc: nh_break_fr must be > 0")
          call par_info("  breaking switch: hydrostatic where Froude number |V|/sqrt(gh) > " &
                        //trim(rtoa(nhp%nh_break_fr)))
        case (3)
          if (nhp%nh_break_slope <= 0.0) call par_stop("list_enc: nh_break_slope must be > 0")
          call par_info("  breaking switch: hydrostatic where surface slope |grad eta| > " &
                        //trim(rtoa(nhp%nh_break_slope)))
        case default
          call par_stop("list_enc: nh_break_type must be 1(d(eta)/dt), 2(Froude) or 3(surface slope)")
      end select
      if (nhp%nh_break_margin < 0) call par_stop("list_enc: nh_break_margin must be >= 0")
      if (nhp%nh_break_visc > 0.0) then
        if (nhp%nh_break_slope <= 0.0) call par_stop("list_enc: nh_break_visc > 0 requires nh_break_slope > 0 (ramp reference)")
        call par_info("  breaking eddy viscosity: nu_b = "//trim(rtoa(nhp%nh_break_visc)) &
                      //" B h sqrt(gh) |grad eta| in breaking cells (B ramps over |grad eta| = " &
                      //trim(rtoa(nhp%nh_break_slope))//" .. "//trim(rtoa(2.0 * nhp%nh_break_slope))//")")
      end if
    case default
      call par_stop("list_enc: f_nh_breaking must be 0(off) or 1(on)")
  end select

  allocate(nh_mod%uv0(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
  allocate(nhp%nh_he(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
  call alloc_cell(nh_mod%phi, 0.0)        ! alloc_cell: 再開で nh_restore が読んだ配列は、そのまま使う
  allocate(nh_mod%phi1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(nh_mod%rhs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(nh_mod%beta(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(nh_mod%diag(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  allocate(nh_mod%cmask(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)
  ! 強制境界のセル(静的): 水位規定セル群と、枠外に開いた面(区間流入・自由
  ! 流出・放射・側方 Neumann。壁以外の面)を持つセル、およびそこから nh_bc_margin セル以内
  ! (チェビシェフ距離)のセル。規定流束のセルに NH 候補が接すると、規定
  ! 流束と射影の補正が干渉して境界から発散する(developer.md §69.8)ので、
  ! 射影の境界を規定境界から離す。縁の幅の既定は砕波の縁と同じ 2H/Δx
  ! (H = 初期の最大水深。楕円型作用素の影響距離)。再開では、初めの計算が
  ! 決めた幅(nh_restore が読んだ bcm)を使う。復元した水深から決め直すと、
  ! 幅が変わり、中断なしの計算と違ってしまう(§69.14)。強制セルは全域で既知
  ! (規定セルの一覧と辺の面型)なので、確保範囲の各セルについて直接判定
  ! する(halo 交換なし)
  if (nhp%nh_bc_margin < 0) call par_stop("list_enc: nh_bc_margin must be >= 0")
  if (nhp%nh_bc_margin > 0) then
    m = nhp%nh_bc_margin
  else if (nh_mod%bcm > 0) then
    m = nh_mod%bcm
  else
    hmax = 0.0
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        if (g%x(i,j) > 0) hmax = max(hmax, s%h(i,j))
      end do
    end do
    vmax(1) = hmax
    call par_allreduce_max(vmax)
    m = max(2, ceiling(2.0 * vmax(1) / min(g%dx, g%dy)))
  end if
  nh_mod%bcm = m
  allocate(nh_mod%fmask(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)
  do istage = 1, b%nstage
    do k = 1, b%stage(istage)%ncell
      i = b%stage(istage)%cell(1,k)
      ! 周期境界(§272)では、kk 周期ずれた写しからも測る。縁の幅 m は写しの行の数より広くなりうるので、
      ! 写しが格子の外の行に当たるときも、そこから m セル以内の行に印を付ける
      do kk = -2, 2
        if (kk /= 0 .and. dcp%nwrap == 0) cycle
        j = b%stage(istage)%cell(2,k) + kk * (dcp%ny_g - 2 * dcp%nwrap)
        do j2 = max(j - m, dcp%jsh), min(j + m, dcp%jeh)
          do i2 = max(i - m, 1), min(i + m, g%nx)
            nh_mod%fmask(i2,j2) = 1
          end do
        end do
      end do
    end do
  end do
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (i > 1 + m .and. i < g%nx - m .and. j > 1 + m .and. j < dcp%ny_g - m) cycle
      ! m 以内の辺上のセル (i3, j3) が枠外に開いた面を持つか(周期境界では、継ぎ目の向こう側の行も
      ! 1 周期もどした行で見る。§272)
      forced = .false.
      do jj = j - m, j + m
        j3 = jj
        if (dcp%nwrap > 0) j3 = dcp%nwrap + 1 + modulo(jj - dcp%nwrap - 1, dcp%ny_g - 2 * dcp%nwrap)
        if (j3 < 1 .or. j3 > dcp%ny_g) cycle
        do i3 = max(i - m, 1), min(i + m, g%nx)
          if (i3 > 1 .and. i3 < g%nx .and. j3 > 1 .and. j3 < dcp%ny_g) cycle
          do kk = 1, 8
            if (i3+din(kk) >= 1 .and. i3+din(kk) <= g%nx .and. j3+djn(kk) >= 1 .and. j3+djn(kk) <= dcp%ny_g) cycle
            if (bc_open_face(i3+din(kk), j3+djn(kk))) forced = .true.
          end do
          if (forced) exit
        end do
        if (forced) exit
      end do
      if (forced) nh_mod%fmask(i,j) = 1
    end do
  end do
  call report_margin(g, s, m)
  allocate(nh_mod%dast(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (nhp%f_nh_advection == 1) then
    allocate(nh_mod%dun(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    call alloc_cell(nh_mod%nprv, nprv_none)
    if (nhp%f_nh_slope == 1) allocate(nh_mod%adv(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  if (nhp%f_nh_adaptive == 1) allocate(nh_mod%work(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (nhp%f_nh_breaking == 1) call alloc_cell(nh_mod%brk, 0.0)
  if (nhp%nh_break_visc > 0.0) call alloc_cell(nhp%nh_nub, 0.0)
  if (nhp%f_nh_slope == 1) then
    allocate(nh_mod%rhs0(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    if (nhp%nh_solver == 2) allocate(nh_mod%work2(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  if (nhp%f_nh_bottom == 1) then
    ! 再開で z_prev・ż_prev を読んでいなければ、z_prev は今の s%z(m_state_init が先)で、最初の射影は z̈ = 0
    nh_mod%bot_first = .not. allocated(nh_mod%zprev)
    call alloc_cell(nh_mod%zprev, 0.0)
    call alloc_cell(nh_mod%wb, 0.0)
    allocate(nh_mod%zdd(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(nh_mod%zsrc(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(nh_mod%rhsb(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    if (nh_mod%bot_first) then
      do j = dcp%jsh, dcp%jeh
        nh_mod%zprev(:,j) = s%z(:,j)       ! 両者とも列窓 ish:ieh で確保(§80)
      end do
    end if
  end if
  allocate(nh_mod%emask(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = .false.)
  if (nhp%nh_solver >= 2) then
    allocate(nh_mod%rr(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(nh_mod%ap(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(nh_mod%w8(1:8, dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
    allocate(nh_mod%ia(dcp%js:dcp%je), source = 1)
    allocate(nh_mod%ib(dcp%js:dcp%je), source = 0)
  end if
  if (nhp%nh_solver == 3) then
    allocate(nh_mod%dinv(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
    if (nhp%f_nh_slope == 1) then
      allocate(nh_mod%zz(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      allocate(nh_mod%tt(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      allocate(nh_mod%rh(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
  end if
  do k = 1, 8
    nh_mod%wd(k) = geo%l8(k) / (g%dx * g%dy)
    nh_mod%wl(k) = geo%l8(k) / (g%dx * g%dy * geo%w8dr(k))
  end do
  nh_mod%nstep = 0
  nh_mod%itsum = 0
  nh_mod%itmax_seen = 0
  nh_mod%actsum = 0
  nh_mod%brksum = 0
  nh_mod%nfail = 0
  nh_mod%limsum = 0

contains
  function rtoa(x) result(str)
    real, intent(in) :: x
    character(len=16) :: str
    write(str, '(es10.3)') x
    str = adjustl(str)
  end function
end subroutine


!----------------------------------------------------------------------
! 強制境界の縁(幅 m セル)の外にある割合を知らせ、少なければ警告する(表示だけ。§69.15)
!   縁の幅は既定で最大水深の 2 倍なので、水深の割に狭い水域では、縁がほとんどを占めて、非静水圧で解く所が残らないことがある。
!   割合は、いまの水深が nh_hmin 以上のセル(縁がなければ非静水圧で解けるセル)の数で測る。全域の数なので、全ランクで同じ
!----------------------------------------------------------------------
subroutine report_margin(g, s, m)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: m
  integer :: i, j
  integer :: n(3)                      ! 縁のセル、水のあるセル、そのうち縁の外のセル
  real :: share
  n(:) = 0
  do j = dcp%js, dcp%je
    if (par_copied_row(j)) cycle
    do i = dcp%ish, dcp%ieh
      if (nh_mod%fmask(i,j) == 1) n(1) = n(1) + 1
      if (g%x(i,j) <= 0) cycle
      if (s%h(i,j) < nhp%nh_hmin) cycle
      n(2) = n(2) + 1
      if (nh_mod%fmask(i,j) == 0) n(3) = n(3) + 1
    end do
  end do
  call par_allreduce_sumi(n)
  if (n(1) == 0) return
  call par_info("  forced-boundary cells kept hydrostatic (stage / open faces + margin "//itoa(m)//" cells)")
  if (n(2) == 0) return                ! まだ水がない(乾いた床に流し込む計算)
  share = 100.0 * real(n(3)) / real(n(2))
  call par_info("  wet cells outside this margin, where the correction applies: "//itoa(nint(share))//" % (" &
                //itoa(n(3))//" of "//itoa(n(2))//" cells with h >= nh_hmin)")
  if (share < share_min .and. is_root) &
    call par_warn("swflow_enc_nh: the correction applies to only "//itoa(nint(share))//" % of the wet cells, as those within " &
                  //itoa(m)//" cells of forced boundaries stay hydrostatic; widen the domain so that the wave source and " &
                  //"the points of interest lie outside this margin (nh_bc_margin)")
end subroutine


!----------------------------------------------------------------------
! セルの配列を確保して val で埋める。確保してあるもの(再開で nh_restore が読んだ配列)には触らない
!----------------------------------------------------------------------
subroutine alloc_cell(a, val)
  real, allocatable, intent(inout) :: a(:,:)
  real, intent(in) :: val
  if (.not. allocated(a)) allocate(a(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = val)
end subroutine


!----------------------------------------------------------------------
! 保存と復元(swflow_enc.dat の末尾。save_state・restore_state が呼ぶ。collective。§69.14)
!   次のステップへ持ち越す値を書き、再開(f_state_restore = 1)で読んで、中断なしの計算と同じ値で続ける。
!   並びは、見出しの整数 nkeep 個と、見出しが 0 でない表(下の番号の順)。
!     1: 縁の幅 bcm(表はない。見出しの値が幅。自動で決めた計算だけ。nh_bc_margin に数を書いた計算は 0)
!     2: 前の射影で見た底面の標高 zprev と、そのときの底面速度 wb(f_nh_bottom = 1)
!     3: 砕波セル brk(判定型 1。判定型 2・3 は毎ステップ判定し直すので持ち越さない)
!     4: 前のステップの移流項 nprv(f_nh_advection = 1)
!     5: 砕波域の渦粘性 nh_nub(nh_break_visc > 0。次のステップの拡散項が読む)
!     6: 子格子へ渡す φ(子格子の帯は、親格子の 1 ステップの前と後の φ の間を補間する。渡した格子だけ)
!   復元は nh_init より前に呼ばれるので、読む配列をここで確保する(nh_init は、確保してある配列をそのまま使う)。
!   この計算で使わない表は読み飛ばす。使うのに状態にない値は、初めからの計算と同じに始め、知らせを出す
!   (6 がないことは知らせない。子格子を持つ計算かどうかが、復元のときにはまだ分からない)
!----------------------------------------------------------------------
module subroutine nh_save(un)
  integer, intent(in) :: un
  integer :: hd(nkeep)
  hd = merge(1, 0, keeps())
  if (hd(1) == 1) hd(1) = nh_mod%bcm
  if (nh_mod%bot_first) hd(2) = 0             ! まだ 1 回も射影していない(1 つ前の値がない)
  if (.not. nh_mod%phi_out) hd(6) = 0
  if (is_root) write(un) hd
  if (hd(2) == 1) call restart_write_cell(un, nh_mod%zprev)
  if (hd(2) == 1) call restart_write_cell(un, nh_mod%wb)
  if (hd(3) == 1) call restart_write_cell(un, nh_mod%brk)
  if (hd(4) == 1) call restart_write_cell(un, nh_mod%nprv)
  if (hd(5) == 1) call restart_write_cell(un, nhp%nh_nub)
  if (hd(6) == 1) call restart_write_cell(un, nh_mod%phi)
end subroutine

module subroutine nh_restore(un)
  integer, intent(in) :: un
  integer :: hd(nkeep), ios
  logical :: need(nkeep)
  hd = 0
  if (is_root) then
    read(un, iostat=ios) hd                   ! 以前の版・静水圧の計算の状態には見出しがない
    if (ios /= 0) hd = 0
  end if
  call par_allreduce_sumi(hd)                 ! 全ランクで共有する(rank0 以外は 0 を持ち寄る)
  need = keeps()
  if (need(1)) nh_mod%bcm = hd(1)
  call read_table(2, nh_mod%zprev)
  call read_table(2, nh_mod%wb)
  call read_table(3, nh_mod%brk)
  call read_table(4, nh_mod%nprv)
  call read_table(5, nhp%nh_nub)
  call read_table(6, nh_mod%phi)
  if (any(need(1:5) .and. hd(1:5) == 0)) then
    call par_info("swflow_enc: the saved state lacks values that the non-hydrostatic correction carries from step to step " &
                  //"(margin width, terms of the previous step); the result can differ from that of a run without the restart")
  end if

contains
  subroutine read_table(n, a)
    integer, intent(in) :: n
    real, allocatable, intent(inout) :: a(:,:)
    if (hd(n) == 0) return
    if (need(n)) then
      call alloc_cell(a, 0.0)
      call restart_read_cell(un, a)
    else if (is_root) then
      call restart_skip(un)
    end if
  end subroutine
end subroutine

! 次のステップへ持ち越す値のうち、この計算の設定で使うもの(番号は上の 1〜6。全ランク同一)
function keeps() result(k)
  logical :: k(nkeep)
  k(1) = nhp%nh_bc_margin == 0
  k(2) = nhp%f_nh_bottom == 1
  k(3) = nhp%f_nh_breaking == 1 .and. nhp%nh_break_type == 1
  k(4) = nhp%f_nh_advection == 1
  k(5) = nhp%nh_break_visc > 0.0
  k(6) = .true.
end function


!----------------------------------------------------------------------
! ステップ頭: u^n の複製(uv は momentum が上書きする単一バッファ。§7)
!----------------------------------------------------------------------
module subroutine nh_prepare(sx)
  type(t_enc_status), intent(in) :: sx
  integer :: j
  !$omp parallel do schedule(static) private(j) &
  !$omp   default(none) shared(dcp, nh_mod, sx)
  do j = dcp%jsh-1, dcp%jeh
    nh_mod%uv0(:,:,j) = sx%uv(:,:,j)
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! NH 補正(boundary_uvmn の後、continuous の前)
!----------------------------------------------------------------------
module subroutine nh_project(p, g, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j, k, kk, in, jn, ie, je
  integer :: nact, iters, m, it2
  real :: da, wsum, dtinv, r0, ck, sig, ae, rr, dphimax, phimax
  real :: phic, phin, wbn, bedmax
  real :: vmax2(2)
  logical :: ok, ok2, full

  dtinv = 1.0 / p%dt
  full = (nhp%nh_solver == 3 .and. nhp%f_nh_slope == 1)     ! 勾配項まで含めた式を 1 回で解く(BiCGStab)

  ! --- 1. NH 候補セルのマスクと β(確保範囲 jsh..jeh で局所に決まる) ---
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, nh_mod, g, s, nhp, chn, sct)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      nh_mod%cmask(i,j) = 0
      nh_mod%beta(i,j) = 0.0
      nh_mod%phi(i,j) = 0.0
      nh_mod%phi1(i,j) = 0.0
      nh_mod%rhs(i,j) = 0.0
      nh_mod%dast(i,j) = 0.0
      nh_mod%diag(i,j) = 1.0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (nh_mod%fmask(i,j) == 1) cycle
      if (nh_mod%have_dir) then
        if (nh_mod%dmask(i,j) == 1) cycle     ! 帯 = φ の既知セル(§16)
      end if
      if (s%h(i,j) < nhp%nh_hmin) cycle
      if (s%gv(i,j) < 1.0) cycle
      if (chn%have_width) then
        if (chn%wfrac(i,j) < 1.0) cycle
      end if
      if (sct%have_sect) then
        if (sct%sdep(i,j) > 0.0) cycle
      end if
      nh_mod%cmask(i,j) = 1
      nh_mod%beta(i,j) = s%h(i,j)**2 / 4
    end do
  end do
  !$omp end parallel do
  if (nh_mod%have_dir) call apply_dirichlet()

  ! --- 1a. 動く底面の加速度項(f_nh_bottom=1): 底面加速度 z̈_b(担当帯)。
  !   ż = (z − z_prev)/Δt、z̈_b = (ż − ż_prev)/Δt。1 つ前の値がない最初の射影は z̈ = 0。
  !   z_prev・ż_prev はここでだけ更新する = ステップごとに 1 回。zsrc には
  !   検出用の素朴な源 −(h/2) z̈ を置き、3c で平滑化した源に置き換える。
  !   (底面速度の時間緩和は試して捨てた: plan §16.6) ---
  bedmax = 0.0
  if (nhp%f_nh_bottom == 1) then
    !$omp parallel do schedule(static) private(i, j, wbn) reduction(max:bedmax) &
    !$omp   default(none) shared(dcp, s, nh_mod, dtinv)
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        wbn = (s%z(i,j) - nh_mod%zprev(i,j)) * dtinv
        if (nh_mod%bot_first) then
          nh_mod%zdd(i,j) = 0.0
          nh_mod%wb(i,j) = wbn
        else
          nh_mod%zdd(i,j) = (wbn - nh_mod%wb(i,j)) * dtinv
          nh_mod%wb(i,j) = wbn
        end if
        nh_mod%zprev(i,j) = s%z(i,j)
        if (nh_mod%cmask(i,j) == 0) nh_mod%zdd(i,j) = 0.0
        nh_mod%zsrc(i,j) = -0.5 * s%h(i,j) * nh_mod%zdd(i,j)
        bedmax = max(bedmax, abs(nh_mod%zdd(i,j)))
      end do
    end do
    !$omp end parallel do
    nh_mod%bot_first = .false.
    vmax2(1) = bedmax
    vmax2(2) = 0.0
    call par_allreduce_max(vmax2)        ! 底面が動いたか(全ランク同一の判定)
    bedmax = vmax2(1)
  end if

  ! --- 1b. 砕波スイッチ(f_nh_breaking=1): 水面が速く上昇するセルを静水圧に ---
  if (nhp%f_nh_breaking == 1) call breaking_switch(p, g, s, sx)

  ! --- 2. 静水圧加速度の発散 D a*(担当帯。エッジ行 js-1..je は merge 済み) ---
  !   全 8 エッジの寄与(非 NH エッジも含む。momentum が触らなかったエッジは
  !   uv = uv0 で寄与 0)
  !$omp parallel do schedule(static) private(i, j, kk, da) &
  !$omp   default(none) shared(dcp, nh_mod, sx, dtinv)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (nh_mod%cmask(i,j) == 0) cycle
      da = 0.0
      do kk = 1, 8
        da = da + sgn8(kk) * (sx%uv(ke8(kk), i+die(kk), j+dje(kk)) &
                              - nh_mod%uv0(ke8(kk), i+die(kk), j+dje(kk))) * dtinv * nh_mod%wd(kk)
      end do
      nh_mod%dast(i,j) = da
    end do
  end do
  !$omp end parallel do

  ! --- 2a. 鉛直加速度の移流項(f_nh_advection=1): u·∇(D u) − (D u)² を D a* に足す ---
  if (nhp%f_nh_advection == 1) call advective_terms(p, g, s)

  ! --- 2b. 活性集合(f_nh_adaptive=1): 検出セル + 縁だけを NH セルに絞る ---
  if (nhp%f_nh_adaptive == 1) call active_set(p, g, s, sx)

  ! --- 3. NH エッジ(基準セル jsh..jeh の k=1..4。両セルが NH、壁でない) ---
  !   壁 = 河道の堤防(bank_edge)と海岸堤防(swall_edge)の辺。momentum(bank_wall・seawall_wall)が
  !   流速・流量を上書きした辺に φ の差で流量を足すと、閉じた壁を水が越える(§186.1)
  !$omp parallel do schedule(static) private(i, j, k, in, jn, ie, je) &
  !$omp   default(none) shared(dcp, nh_mod, geo, g, chn, s)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      do k = 1, 4
        ie = i + die(k)
        je = j + dje(k)
        nh_mod%emask(k,ie,je) = .false.
        if (nh_mod%cmask(i,j) == 0) then
          if (.not. nh_mod%have_dir) cycle
          if (nh_mod%dmask(i,j) == 0) cycle    ! 既知セルが持つエッジも対象(§16)
        end if
        if (geo%skip8(k)) cycle
        in = i + din(k)
        jn = j + djn(k)
        if (in < 1 .or. in > g%nx) cycle
        if (jn < dcp%jsh .or. jn > dcp%jeh) cycle
        if (nh_mod%cmask(in,jn) == 0) then
          if (.not. nh_mod%have_dir) cycle
          if (nh_mod%dmask(in,jn) == 0) cycle
          if (nh_mod%dmask(i,j) == 1) cycle    ! 既知〜既知(帯の内部)は補正しない
        end if
        if (chn%have_bank) then
          if (bank_edge(g, s, i, j, in, jn)) cycle
        end if
        if (chn%have_swall) then
          if (swall_edge(g, i, j, in, jn)) cycle
        end if
        if (chn%have_wclose) then
          if (chn%frw(k,ie,je) <= 0.0) cycle   ! 壁のある川を角でまたぐ陸どうしの、閉じた斜めの辺(§203)
        end if
        nh_mod%emask(k,ie,je) = .true.
      end do
    end do
  end do
  !$omp end parallel do

  ! --- 3b. 右辺と対角(担当帯 js..je) ---
  !   Version 1: rhs = β D a*(Jacobi)/ D a*(CG)、diag = 1 + β Σ w / 1/β + Σ w。
  !   Version 2(f_nh_slope=1): rhs0 = Σ_k c_k a*_k(c_k = (h/4) wd_k (h − Δz_k))を
  !   Jacobi の右辺、diag = 1 + Σ_NH c_k (1/d_k − σ_k)。CG は平坦部分の
  !   diag のまま、勾配項を Picard で右辺に回す(nh_solver = 2)か、主系を解く
  !   前に、勾配項込みの行列に作り直す(3。4. を参照)
  nact = 0
  !$omp parallel do schedule(static) private(i, j, kk, wsum, r0, ck, sig, ae) reduction(+:nact) &
  !$omp   default(none) shared(dcp, nh_mod, nhp, g, s, sx, dtinv, geo)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (nh_mod%cmask(i,j) == 0) cycle
      nact = nact + 1
      wsum = 0.0
      if (nhp%f_nh_slope == 0) then
        do kk = 1, 8
          if (nh_mod%emask(ke8(kk), i+die(kk), j+dje(kk))) wsum = wsum + nh_mod%wl(kk)
        end do
        if (nhp%nh_solver == 1) then
          nh_mod%rhs(i,j) = nh_mod%beta(i,j) * nh_mod%dast(i,j)
          nh_mod%diag(i,j) = 1.0 + nh_mod%beta(i,j) * wsum
        else
          nh_mod%rhs(i,j) = nh_mod%dast(i,j)
          nh_mod%diag(i,j) = 1.0 / nh_mod%beta(i,j) + wsum
        end if
      else
        r0 = 0.0
        do kk = 1, 8
          call slope_coef(g, s, i, j, kk, ck, sig)
          ae = sgn8(kk) * (sx%uv(ke8(kk), i+die(kk), j+dje(kk)) &
                           - nh_mod%uv0(ke8(kk), i+die(kk), j+dje(kk))) * dtinv
          r0 = r0 + ck * ae
          if (nh_mod%emask(ke8(kk), i+die(kk), j+dje(kk))) then
            if (nhp%nh_solver == 1) then
              wsum = wsum + ck * (1.0 / geo%w8dr(kk) - sig)
            else
              wsum = wsum + nh_mod%wl(kk)
            end if
          end if
        end do
        if (nhp%f_nh_advection == 1) r0 = r0 + nh_mod%beta(i,j) * nh_mod%adv(i,j)
        nh_mod%rhs0(i,j) = r0
        if (nhp%nh_solver == 1) then
          nh_mod%rhs(i,j) = r0
          nh_mod%diag(i,j) = 1.0 + wsum
        else
          nh_mod%rhs(i,j) = r0 / nh_mod%beta(i,j)
          nh_mod%diag(i,j) = 1.0 / nh_mod%beta(i,j) + wsum
        end if
      end if
    end do
  end do
  !$omp end parallel do

  if (nhp%nh_solver >= 2 .and. .not. full) call set_matrix(g, s, .false.)

  ! --- 3c. 動く底面の源項(f_nh_bottom=1。底面が動いたステップのみ):
  !   z̈_s = (1 + βL)⁻¹ z̈ を主系と同じ作用素・同じソルバで解き(Jacobi: 右辺 z̈、
  !   CG: 右辺 z̈/β。Version 2 の Jacobi は勾配項込みの作用素で、nh_solver = 2・3 は
  !   平坦部分の作用素で平滑化)、
  !   源項 −(h/4)(z̈ + z̈_s) を右辺に加える。主系の右辺は rhsb に退避 ---
  iters = 0
  if (nhp%f_nh_bottom == 1 .and. bedmax > 0.0) then
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, nh_mod, nhp)
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        nh_mod%rhsb(i,j) = nh_mod%rhs(i,j)
        nh_mod%rhs(i,j) = 0.0
        if (nh_mod%cmask(i,j) == 0) cycle
        if (nhp%nh_solver == 1) then
          nh_mod%rhs(i,j) = nh_mod%zdd(i,j)
        else
          nh_mod%rhs(i,j) = nh_mod%zdd(i,j) / nh_mod%beta(i,j)
        end if
      end do
    end do
    !$omp end parallel do
    if (nhp%nh_solver == 1) then
      call solve_jacobi(g, s, it2, ok2)
    else
      if (full) call set_matrix(g, s, .false.)
      call solve_cg(it2, ok2, .false.)
    end if
    iters = it2
    ! 収束の判定は全ランク同一(allreduce・決定的な内積)なので、警告は rank0 だけが出す
    if (.not. ok2 .and. is_root) call par_warn("swflow_enc_nh: bottom-acceleration smoothing did not converge")
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, nh_mod, s, nhp)
    do j = dcp%jsh, dcp%jeh
      do i = dcp%ish, dcp%ieh
        nh_mod%zsrc(i,j) = -0.25 * s%h(i,j) * (nh_mod%zdd(i,j) + nh_mod%phi(i,j))
        nh_mod%phi(i,j) = 0.0
        nh_mod%phi1(i,j) = 0.0
        if (j < dcp%js .or. j > dcp%je) cycle
        nh_mod%rhs(i,j) = nh_mod%rhsb(i,j)
        if (nh_mod%cmask(i,j) == 0) cycle
        if (nhp%f_nh_slope == 0) then
          if (nhp%nh_solver == 1) then
            nh_mod%rhs(i,j) = nh_mod%rhs(i,j) + nh_mod%zsrc(i,j)
          else
            nh_mod%rhs(i,j) = nh_mod%rhs(i,j) + nh_mod%zsrc(i,j) / nh_mod%beta(i,j)
          end if
        else
          nh_mod%rhs0(i,j) = nh_mod%rhs0(i,j) + nh_mod%zsrc(i,j)
          if (nhp%nh_solver == 1) then
            nh_mod%rhs(i,j) = nh_mod%rhs0(i,j)
          else
            nh_mod%rhs(i,j) = nh_mod%rhs0(i,j) / nh_mod%beta(i,j)
          end if
        end if
      end do
    end do
    !$omp end parallel do
    ! 平滑化解は帯 φ = 0 の補助解(§16.2 の近似)。主系の既知値を戻す
    if (nh_mod%have_dir) call apply_dirichlet()
  end if

  ! --- 4. 反復解 ---
  if (nhp%nh_solver == 1) then
    call solve_jacobi(g, s, it2, ok)
    iters = iters + it2
  else if (nhp%f_nh_slope == 0) then
    ! 既知セル(帯)があれば warm start: 初期値 = 内部 0・帯 φ_d、r = b − Mφ(既知値を
    ! 右辺へ移した系と同値。§16)。なければ従来どおり x = 0 から
    call solve_cg(it2, ok, nh_mod%have_dir)
    iters = iters + it2
  else if (full) then
    ! 勾配項まで含めた非対称の式 A φ = rhs0 を BiCGStab で 1 回で解く
    call set_matrix(g, s, .true.)
    call solve_bicgstab(it2, ok, nh_mod%have_dir)
    iters = iters + it2
  else
    ! Picard: 平坦部分 (1/β)φ + Lφ = [rhs0 + R(φ)]/β を CG(warm start)で解き、
    ! 勾配項 R(φ) = Σ_NH [(c_k − β wd_k)(φ_n − φ_i)/d_k + c_k (φ_i + φ_n) σ_k] を
    ! 更新して収束まで繰り返す。収束判定は max|Δφ| ≤ nh_tol·max|φ|(allreduce)
    ok = .false.
    do m = 1, nhp%nh_itmax
      call par_halo_cell(nh_mod%phi)
      dphimax = 0.0
      phimax = 0.0
      !$omp parallel do schedule(static) private(i, j, kk, rr, ck, sig, phic, phin) reduction(max:phimax) &
      !$omp   default(none) shared(dcp, nh_mod, g, s, geo)
      do j = dcp%js, dcp%je
        do i = dcp%ish, dcp%ieh
          if (nh_mod%cmask(i,j) == 0) cycle
          phic = nh_mod%phi(i,j)
          phimax = max(phimax, abs(phic))
          rr = 0.0
          do kk = 1, 8
            if (.not. nh_mod%emask(ke8(kk), i+die(kk), j+dje(kk))) cycle
            call slope_coef(g, s, i, j, kk, ck, sig)
            phin = nh_mod%phi(i+din(kk), j+djn(kk))
            rr = rr + (ck - nh_mod%beta(i,j) * nh_mod%wd(kk)) * (phin - phic) / geo%w8dr(kk) &
                    + ck * (phic + phin) * sig
          end do
          nh_mod%rhs(i,j) = (nh_mod%rhs0(i,j) + rr) / nh_mod%beta(i,j)
          nh_mod%work2(i,j) = phic
        end do
      end do
      !$omp end parallel do
      call solve_cg(it2, ok2, m > 1 .or. nh_mod%have_dir)
      iters = iters + it2
      !$omp parallel do schedule(static) private(i, j) reduction(max:dphimax) &
      !$omp   default(none) shared(dcp, nh_mod)
      do j = dcp%js, dcp%je
        do i = dcp%ish, dcp%ieh
          if (nh_mod%cmask(i,j) == 0) cycle
          dphimax = max(dphimax, abs(nh_mod%phi(i,j) - nh_mod%work2(i,j)))
        end do
      end do
      !$omp end parallel do
      vmax2(1) = dphimax
      vmax2(2) = phimax
      call par_allreduce_max(vmax2)
      if (vmax2(1) <= nhp%nh_tol * max(vmax2(2), tiny(1.0))) then
        ok = ok2
        exit
      end if
    end do
    if (.not. ok .and. is_root) call par_warn("swflow_enc_nh: Picard (bottom-slope terms) did not converge")
  end if
  nh_mod%nstep = nh_mod%nstep + 1
  nh_mod%itsum = nh_mod%itsum + iters
  nh_mod%itmax_seen = max(nh_mod%itmax_seen, iters)
  nh_mod%actsum = nh_mod%actsum + nact
  if (.not. ok) nh_mod%nfail = nh_mod%nfail + 1

  ! --- 5. エッジ流速・流量の補正(基準セル js..je の k=1..4。界面行は merge) ---
  call par_halo_cell(nh_mod%phi)
  !$omp parallel do schedule(static) private(i, j, k, in, jn, ie, je, phic, phin, ck, sig) &
  !$omp   default(none) shared(dcp, nh_mod, nhp, sx, p, geo, g, s, chn)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (nh_mod%cmask(i,j) == 0) then
        if (.not. nh_mod%have_dir) cycle
        if (nh_mod%dmask(i,j) == 0) cycle     ! 既知セルが持つ内部向きのエッジも補正(§16)
      end if
      phic = nh_mod%phi(i,j)
      do k = 1, 4
        ie = i + die(k)
        je = j + dje(k)
        if (.not. nh_mod%emask(k,ie,je)) cycle
        in = i + din(k)
        jn = j + djn(k)
        phin = nh_mod%phi(in,jn)
        if (nhp%f_nh_slope == 0) then
          sx%uv(k,ie,je) = sx%uv(k,ie,je) + p%dt * (phin - phic) / geo%w8dr(k)
        else
          call slope_coef(g, s, i, j, k, ck, sig)
          sx%uv(k,ie,je) = sx%uv(k,ie,je) + p%dt * ((phin - phic) / geo%w8dr(k) + (phic + phin) * sig)
        end if
        sx%mn1(k,ie,je) = sx%uv(k,ie,je) * nhp%nh_he(k,ie,je)
        if (chn%have_gvw) sx%mn1(k,ie,je) = sx%mn1(k,ie,je) * gv_edge(s, i, j, in, jn)   ! 辺の通過率(§148)
      end do
    end do
  end do
  !$omp end parallel do
  call par_edge_merge(sx%uv,  esync_s, esync_n)
  call par_edge_merge(sx%mn1, esync_s, esync_n)

contains
  ! 帯の既知セルに φ_d を置く(φ と、Jacobi の書き込み先 φ1 の両方。CG・BiCGStab の
  ! 方向ベクトルとしての φ1 は、solve_cg・solve_bicgstab が改めて 0 にする)
  subroutine apply_dirichlet()
    integer :: i2, j2
    !$omp parallel do schedule(static) private(i2, j2) &
    !$omp   default(none) shared(dcp, g, nh_mod)
    do j2 = dcp%jsh, dcp%jeh
      do i2 = 1, g%nx
        if (nh_mod%dmask(i2,j2) == 0) cycle
        nh_mod%phi(i2,j2) = nh_mod%dval(i2,j2)
        nh_mod%phi1(i2,j2) = nh_mod%dval(i2,j2)
      end do
    end do
    !$omp end parallel do
  end subroutine
end subroutine


!----------------------------------------------------------------------
! 砕波スイッチ(plan §8.2): 砕波と判定したセルを静水圧にする。判定量は nh_break_type で、
!   1: 水面の上昇速度 ∂η/∂t > α√(gh)(SWASH 型。∂η/∂t は predictor の流束 mn1* から
!      (h^{n+1*} − h^n)/Δt。砕波セルに 8 近傍で接して β√(gh) を超えるセルも砕波 = 前線の伝播。
!      前ステップに砕波だったセルは水面が上昇している間は砕波を維持し、brk をステップ間の
!      状態として持つ。リスタートでは保存して読む。§69.14)、2: フルード数、3: 水面勾配(既定。2・3 は状態なし)。
!   砕波セルとその縁(nh_break_margin)は NH マスクから外れ、接するエッジは補正されない
!   (段波として静水圧 ENC が扱う)。nh_break_visc > 0 なら砕波セルに渦粘性 ν_b を置く。
!----------------------------------------------------------------------
subroutine breaking_switch(p, g, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  integer :: i, j, kk, nbrk, m, margin
  real :: dhdt, bb, hmax
  real :: vmax(1)

  ! 判定(担当帯)。brk = 1: 砕波、0.5: 候補(β を超える)、0: なし
  !   前ステップに砕波だったセルは、水面が上昇している間(波頂が通過する
  !   まで)砕波を維持する(SWASH の規則。brk はステップ間で保持する状態。
  !   初めからの計算では 0 から始まる)
  !$omp parallel do schedule(static) private(i, j, kk, dhdt, bb) &
  !$omp   default(none) shared(dcp, nh_mod, nhp, s, p, g, geo, sx)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (nh_mod%cmask(i,j) == 0) then
        nh_mod%brk(i,j) = 0.0
        cycle
      end if
      if (nhp%nh_break_type == 2) then
        ! フルード数判定(stateless。遡上の舌・射流は静水圧)
        if (s%vv(i,j) > nhp%nh_break_fr * sqrt(p%gg * s%h(i,j))) then
          nh_mod%brk(i,j) = 1.0
        else
          nh_mod%brk(i,j) = 0.0
        end if
        cycle
      else if (nhp%nh_break_type == 3) then
        ! 水面勾配判定(stateless・Galilean 不変。8 近傍への |Δη|/距離の最大。
        ! 乾いた近傍は水面が定義できないので除く)
        bb = 0.0
        do kk = 1, 8
          if (i+din(kk) < 1 .or. i+din(kk) > g%nx) cycle
          if (g%x(i+din(kk), j+djn(kk)) <= 0) cycle
          if (s%h(i+din(kk), j+djn(kk)) < p%dd) cycle
          bb = max(bb, abs(s%z(i+din(kk), j+djn(kk)) + s%h(i+din(kk), j+djn(kk)) &
                           - s%z(i,j) - s%h(i,j)) / geo%w8dr(kk))
        end do
        if (bb > nhp%nh_break_slope) then
          nh_mod%brk(i,j) = 1.0
        else
          nh_mod%brk(i,j) = 0.0
        end if
        cycle
      end if
      dhdt = 0.0
      do kk = 1, 8
        dhdt = dhdt - sgn8(kk) * sx%mn1(ke8(kk), i+die(kk), j+dje(kk)) * nh_mod%wd(kk)
      end do
      bb = dhdt / sqrt(p%gg * s%h(i,j))
      if (bb > nhp%nh_break_alpha) then
        nh_mod%brk(i,j) = 1.0
      else if (nh_mod%brk(i,j) == 1.0 .and. dhdt > 0.0) then
        nh_mod%brk(i,j) = 1.0
      else if (bb > nhp%nh_break_beta) then
        nh_mod%brk(i,j) = 0.5
      else
        nh_mod%brk(i,j) = 0.0
      end if
    end do
  end do
  !$omp end parallel do

  ! 前線の伝播: 候補セル(0.5)が砕波セルに 8 近傍で接していれば砕波(1 回)
  call par_halo_cell(nh_mod%brk)
  !$omp parallel do schedule(static) private(i, j, kk) &
  !$omp   default(none) shared(dcp, nh_mod, g)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      nh_mod%phi1(i,j) = nh_mod%brk(i,j)
      if (nh_mod%brk(i,j) /= 0.5) cycle
      nh_mod%phi1(i,j) = 0.0                   ! 候補は接していなければ 0 に戻す
      do kk = 1, 8
        if (i+din(kk) < 1 .or. i+din(kk) > g%nx) cycle
        if (j+djn(kk) < dcp%jsh .or. j+djn(kk) > dcp%jeh) cycle   ! 全域の端の行(確保範囲外)
        if (nh_mod%brk(i+din(kk), j+djn(kk)) == 1.0) then
          nh_mod%phi1(i,j) = 1.0
          exit
        end if
      end do
    end do
  end do
  !$omp end parallel do
  !$omp parallel do schedule(static) private(j) &
  !$omp   default(none) shared(dcp, nh_mod)
  do j = dcp%js, dcp%je
    nh_mod%brk(:,j) = nh_mod%phi1(:,j)
    nh_mod%phi1(:,j) = 0.0
  end do
  !$omp end parallel do

  ! 縁: 砕波セルの周り margin セル(候補セルの中)も静水圧にする。砕波した
  ! 波の前面だけでなく波頂まで含めて静水圧に落とし、NH の圧力が砕波
  ! 前線を押し続けないようにする(hybrid Boussinesq 系の「波全体を NSWE」
  ! に相当)。膨張は活性集合と同じ 8 近傍の論理和(walk 順に依らない)
  if (nhp%nh_break_margin > 0) then
    margin = nhp%nh_break_margin
  else
    hmax = 0.0
    !$omp parallel do schedule(static) private(i, j) reduction(max:hmax) &
    !$omp   default(none) shared(dcp, nh_mod, s)
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        if (nh_mod%cmask(i,j) == 1) hmax = max(hmax, s%h(i,j))
      end do
    end do
    !$omp end parallel do
    vmax(1) = hmax
    call par_allreduce_max(vmax)
    margin = max(2, ceiling(2.0 * vmax(1) / min(g%dx, g%dy)))
  end if
  do m = 1, margin
    call par_halo_cell(nh_mod%brk)
    !$omp parallel do schedule(static) private(i, j, kk) &
    !$omp   default(none) shared(dcp, nh_mod, g)
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        nh_mod%phi1(i,j) = nh_mod%brk(i,j)
        if (nh_mod%cmask(i,j) == 0 .or. nh_mod%brk(i,j) == 1.0) cycle
        do kk = 1, 8
          if (i+din(kk) < 1 .or. i+din(kk) > g%nx) cycle
          if (j+djn(kk) < dcp%jsh .or. j+djn(kk) > dcp%jeh) cycle   ! 全域の端の行(確保範囲外)
          if (nh_mod%brk(i+din(kk), j+djn(kk)) == 1.0) then
            nh_mod%phi1(i,j) = 1.0
            exit
          end if
        end do
      end do
    end do
    !$omp end parallel do
    !$omp parallel do schedule(static) private(j) &
    !$omp   default(none) shared(dcp, nh_mod)
    do j = dcp%js, dcp%je
      nh_mod%brk(:,j) = nh_mod%phi1(:,j)
      nh_mod%phi1(:,j) = 0.0
    end do
    !$omp end parallel do
  end do
  call par_halo_cell(nh_mod%brk)

  ! 砕波セルを NH マスクから外す(ハロ行も交換済みの値で同じ判定)
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, nh_mod)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (nh_mod%brk(i,j) == 1.0) then
        nh_mod%cmask(i,j) = 0
        nh_mod%beta(i,j) = 0.0
      end if
    end do
  end do
  !$omp end parallel do
  nbrk = 0
  !$omp parallel do schedule(static) private(i, j) reduction(+:nbrk) &
  !$omp   default(none) shared(dcp, nh_mod)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (nh_mod%brk(i,j) == 1.0) nbrk = nbrk + 1
    end do
  end do
  !$omp end parallel do
  nh_mod%brksum = nh_mod%brksum + nbrk

  ! 砕波域の渦粘性(plan §15): 砕波セル(縁を含む)に
  !   ν_b = nh_break_visc · B · h · √(gh) · |∇η|、B = clip((|∇η| − s_on)/s_on, 0, 1)
  ! を与える(Kennedy et al. 2000 の ν = B δ_b² h ∂η/∂t を進行波の運動学
  ! ∂η/∂t ≈ c|∂η/∂x| で局所・状態なしにした形。s_on = nh_break_slope)。
  ! 縁のセルは勾配が小さいので B が自然に 0 へ落ちる(距離による減衰は
  ! 持たない)。次ステップの diff_prepare が ν に加える(1 ステップ遅れ)。
  ! td は近傍 ±1 の ν を読むので、ハロ 2 まで交換する
  if (nhp%nh_break_visc > 0.0) then
    !$omp parallel do schedule(static) private(i, j, bb) &
    !$omp   default(none) shared(dcp, nhp, nh_mod, s, p, g)
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        nhp%nh_nub(i,j) = 0.0
        if (nh_mod%brk(i,j) /= 1.0) cycle
        if (s%h(i,j) < p%dd) cycle
        bb = surface_slope(p, g, s, i, j)
        if (bb <= nhp%nh_break_slope) cycle
        nhp%nh_nub(i,j) = nhp%nh_break_visc * min((bb - nhp%nh_break_slope) / nhp%nh_break_slope, 1.0) &
                    * s%h(i,j) * sqrt(p%gg * s%h(i,j)) * bb
      end do
    end do
    !$omp end parallel do
    call par_halo_cell(nhp%nh_nub)
  end if
end subroutine


!----------------------------------------------------------------------
! 水面勾配 |∇η|(8 近傍への |Δη|/距離の最大。乾いた近傍・無効セルは除く)。
!   判定 3 と同じ式(判定 3 のループはそのまま残し、ここでは渦粘性用に別関数とする。
!   reference が -Ofast のビルドの値だったときに、判定 3 のコード生成を変えないために
!   選んだ形。既定のビルドの reference(§169)では、この理由はもう当たらず、判定 3 と
!   まとめてよい。§171.4)
!----------------------------------------------------------------------
function surface_slope(p, g, s, i, j) result(bb)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real :: bb
  integer :: kk
  bb = 0.0
  do kk = 1, 8
    if (i+din(kk) < 1 .or. i+din(kk) > g%nx) cycle
    if (g%x(i+din(kk), j+djn(kk)) <= 0) cycle
    if (s%h(i+din(kk), j+djn(kk)) < p%dd) cycle
    bb = max(bb, abs(s%z(i+din(kk), j+djn(kk)) + s%h(i+din(kk), j+djn(kk)) &
                     - s%z(i,j) - s%h(i,j)) / geo%w8dr(kk))
  end do
end function


!----------------------------------------------------------------------
! 鉛直加速度の移流項(f_nh_advection=1。developer.md §165)
!   層平均の鉛直加速度を流れに乗った微分で取ると、平坦な床で
!       D w̄/Dt = −(h/2) [∇·a + u·∇(∇·u) − (∇·u)²]
!   になる(w̄ = −(h/2)∇·u と連続式 Dh/Dt = −h∇·u から)。nh_project の右辺は
!   第 1 項だけなので、後ろの 2 項 N = u·∇(D u) − (D u)² をここで求めて D a*
!   (dast)に足す。φ = β(D a + N) になり、流れの上の波の分散関係が流れに乗った
!   座標の形 (ω − U k)²(1 + βΛ) = gHΛ に、孤立波の速さが完全非線形の式に近づく。
!   - 流速はステップ頭の u^n(uv0。nh_prepare が毎ステップ複製する)。
!   - 時刻: D a* はステップの中(n → n+1)の加速度なので、N も半ステップ先の値に
!     そろえる。前のステップの N^{n−1}(nprv)と外挿して (3/2)N^n − (1/2)N^{n−1}
!     (2 次の Adams–Bashforth。Δt は一定)。N^n だけを使う形(陽的オイラー)は、
!     時間刻みに比例する振幅の誤差が大きく、予測した流速 u* で N を作る形は格子
!     スケールで不安定だった(§165.7)。nprv は上限を掛ける前の値で、リスタートでは保存して
!     読む(§69.14)。初めからの計算の最初のステップと、前のステップで NH 候補でなかったセルは
!     N^n だけを使う(nprv_none で見分ける)。
!   - D u^n は担当帯で求めて halo 交換する(N は近傍の D u を読む)。
!   - u·∇f は 8 方向の重み Σ_k l8 d_k n_k n_kᵀ/(2A) = I から
!         (u·∇f)_i = Σ_k (wd_k/2) u_k^out (f_{n_k} − f_i)
!     (底面勾配項の a·∇z_b と同じ恒等式)。NH 候補でない近傍(壁の向こう・静水圧の
!     ままのセル・ネストの帯)の方向は落とす(壁のエッジは u_k = 0 で寄与がない)。
!   - 上限: (h/2)|N| ≤ nh_adv_gmax·g(N が作る鉛直加速度を重力加速度の倍数で抑える。
!     独自。初期水位の段差や階段状の壁の角では N が大きく、上限なしでは水位に格子幅の
!     スパイクが出る。孤立波の中の値は a/h = 0.75 でも 0.1 g で、上限は働かない。§165.7)。
!   - 底面勾配つきの移流の分 u·∇(u·∇z_b) は入れない(Version 2 でも上の 2 項だけ。
!     adv に置き、nh_project が Version 2 の右辺に β·adv を足す)。
!----------------------------------------------------------------------
subroutine advective_terms(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, kk, in, jn, nlim
  real :: du, ugd, eex, elim, en

  ! D u^n(担当帯。NH 候補セル以外は 0)
  !$omp parallel do schedule(static) private(i, j, kk, du) &
  !$omp   default(none) shared(dcp, nh_mod)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      nh_mod%dun(i,j) = 0.0
      if (nh_mod%cmask(i,j) == 0) cycle
      du = 0.0
      do kk = 1, 8
        du = du + sgn8(kk) * nh_mod%uv0(ke8(kk), i+die(kk), j+dje(kk)) * nh_mod%wd(kk)
      end do
      nh_mod%dun(i,j) = du
    end do
  end do
  !$omp end parallel do
  call par_halo_cell(nh_mod%dun)

  nlim = 0
  !$omp parallel do schedule(static) private(i, j, kk, in, jn, ugd, eex, elim, en) reduction(+:nlim) &
  !$omp   default(none) shared(dcp, nh_mod, g, nhp, p, s)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (nh_mod%cmask(i,j) == 0) then
        nh_mod%nprv(i,j) = nprv_none
        cycle
      end if
      ugd = 0.0
      do kk = 1, 8
        in = i + din(kk)
        jn = j + djn(kk)
        if (in < 1 .or. in > g%nx) cycle
        if (jn < dcp%jsh .or. jn > dcp%jeh) cycle
        if (nh_mod%cmask(in,jn) == 0) cycle
        ugd = ugd + 0.5 * nh_mod%wd(kk) * sgn8(kk) * nh_mod%uv0(ke8(kk), i+die(kk), j+dje(kk)) &
                    * (nh_mod%dun(in,jn) - nh_mod%dun(i,j))
      end do
      en = ugd - nh_mod%dun(i,j)**2
      eex = en
      if (nh_mod%nprv(i,j) < 0.5 * nprv_none) eex = 1.5 * en - 0.5 * nh_mod%nprv(i,j)
      nh_mod%nprv(i,j) = en
      if (nhp%nh_adv_gmax > 0.0) then
        elim = 2.0 * nhp%nh_adv_gmax * p%gg / s%h(i,j)
        if (abs(eex) > elim) then
          eex = sign(elim, eex)
          nlim = nlim + 1
        end if
      end if
      nh_mod%dast(i,j) = nh_mod%dast(i,j) + eex
      if (nhp%f_nh_slope == 1) nh_mod%adv(i,j) = eex
    end do
  end do
  !$omp end parallel do
  nh_mod%limsum = nh_mod%limsum + nlim
end subroutine


!----------------------------------------------------------------------
! 活性集合(plan §6): 検出量が閾値を超えるセルを種にし、8 近傍で
!   nh_margin セルぶん膨張させた集合だけを NH セルに残す(残りは φ = 0 の
!   静水圧)。楕円型作用素の影響距離は H/2 で減衰するので、縁を 2H
!   程度取れば切り捨て誤差は exp(−2·縁幅/H) ≈ 2% 以下。
!   検出量 1(分散型): χ = |β D a*| / (ā* + |β D a*| + ε)、ā* は 8 エッジの
!     |a*| の RMS。長波では χ ≈ (kH)²/4 で振幅に依らない。
!   検出量 2(絶対型): |β D a*| / g。
!   膨張は 8 近傍の論理和(走査順に依らない)。各掃引で halo 交換するので
!   ランク境界で連結が切れない。ステップ間の状態は持たない(stateless)。
!----------------------------------------------------------------------
subroutine active_set(p, g, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  integer :: i, j, kk, m, margin
  real :: bda, a2, chi, dtinv, hmax, bmax, floor
  real :: vmax(2)
  real, parameter :: eps = 1.0e-30

  dtinv = 1.0 / p%dt

  ! 下限: 絶対値 nh_amin と、そのステップの領域最大 |βDa*| の nh_arel 倍
  !   (比の検出量 χ は振幅に依らないため、陽解法の前駆ノイズ(丸め誤差
  !   レベルの短波)まで拾ってしまう。補正量が無視できるセルを種から外す)
  hmax = 0.0
  bmax = 0.0
  !$omp parallel do schedule(static) private(i, j) reduction(max:hmax, bmax) &
  !$omp   default(none) shared(dcp, nh_mod, s, nhp)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (nh_mod%cmask(i,j) == 0) cycle
      hmax = max(hmax, s%h(i,j))
      if (nhp%f_nh_bottom == 1) then
        bmax = max(bmax, abs(nh_mod%beta(i,j) * nh_mod%dast(i,j) + nh_mod%zsrc(i,j)))
      else
        bmax = max(bmax, abs(nh_mod%beta(i,j) * nh_mod%dast(i,j)))
      end if
    end do
  end do
  !$omp end parallel do
  vmax(1) = hmax
  vmax(2) = bmax
  call par_allreduce_max(vmax)
  hmax = vmax(1)
  floor = max(nhp%nh_amin, nhp%nh_arel * vmax(2))

  ! 種: 検出量 > nh_chi_on(担当帯。候補セルのみ)
  !$omp parallel do schedule(static) private(i, j, kk, bda, a2, chi) &
  !$omp   default(none) shared(dcp, nh_mod, nhp, floor, sx, dtinv, p)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      nh_mod%work(i,j) = 0.0
      if (nh_mod%cmask(i,j) == 0) cycle
      if (nhp%f_nh_bottom == 1) then
        bda = abs(nh_mod%beta(i,j) * nh_mod%dast(i,j) + nh_mod%zsrc(i,j))
      else
        bda = abs(nh_mod%beta(i,j) * nh_mod%dast(i,j))
      end if
      if (bda < floor) cycle
      if (nhp%nh_detector == 1) then
        a2 = 0.0
        do kk = 1, 8
          a2 = a2 + ((sx%uv(ke8(kk), i+die(kk), j+dje(kk)) &
                      - nh_mod%uv0(ke8(kk), i+die(kk), j+dje(kk))) * dtinv)**2
        end do
        chi = bda / (sqrt(a2 / 8) + bda + eps)
      else
        chi = bda / p%gg
      end if
      if (chi > nhp%nh_chi_on) nh_mod%work(i,j) = 1.0
    end do
  end do
  !$omp end parallel do

  ! 帯からの種(nesting_plan §16.2): ネストの子で帯のセルが親の φ の既知セルなら、
  ! |φ_d| が下限以上の帯セルに接する内部候補セルを種に加える。子の検出器が親の
  ! NH 活性に追いつかない局面(波の先端が帯から入る・後端が抜ける、振幅の小さい
  ! 部分)で、帯〜内部のエッジが未補正(φ = 0 の輪で親の φ が遮断)になるのを防ぐ。
  ! 読むのは確保範囲の既知セル(全ランク同じ窓から書かれる)だけ = 通信なし・決定的。
  ! パラメータは増やさない(利用者は子でも f_nh_adaptive をそのまま使える)
  if (nh_mod%have_dir) then
    !$omp parallel do schedule(static) private(i, j, kk) &
    !$omp   default(none) shared(dcp, nh_mod, g, floor)
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        if (nh_mod%cmask(i,j) == 0) cycle
        if (nh_mod%work(i,j) > 0.5) cycle
        do kk = 1, 8
          if (i+din(kk) < 1 .or. i+din(kk) > g%nx) cycle
          if (j+djn(kk) < dcp%jsh .or. j+djn(kk) > dcp%jeh) cycle
          if (nh_mod%dmask(i+din(kk), j+djn(kk)) == 0) cycle
          if (abs(nh_mod%dval(i+din(kk), j+djn(kk))) >= floor) then
            nh_mod%work(i,j) = 1.0
            exit
          end if
        end do
      end do
    end do
    !$omp end parallel do
  end if

  ! 縁の幅(自動なら 2H/Δx。hmax は全ランクで集約済み)
  if (nhp%nh_margin > 0) then
    margin = nhp%nh_margin
  else
    margin = max(2, ceiling(2.0 * hmax / min(g%dx, g%dy)))
  end if

  ! 膨張(各掃引: halo 交換 → 8 近傍の論理和。候補セルの中だけに広がる)
  do m = 1, margin
    call par_halo_cell(nh_mod%work)
    !$omp parallel do schedule(static) private(i, j, kk) &
    !$omp   default(none) shared(dcp, nh_mod, g)
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        nh_mod%phi1(i,j) = 0.0
        if (nh_mod%cmask(i,j) == 0) cycle
        if (nh_mod%work(i,j) > 0.5) then
          nh_mod%phi1(i,j) = 1.0
          cycle
        end if
        do kk = 1, 8
          if (i+din(kk) < 1 .or. i+din(kk) > g%nx) cycle
          if (j+djn(kk) < dcp%jsh .or. j+djn(kk) > dcp%jeh) cycle   ! 全域の端の行(確保範囲外)
          if (nh_mod%work(i+din(kk), j+djn(kk)) > 0.5) then
            nh_mod%phi1(i,j) = 1.0
            exit
          end if
        end do
      end do
    end do
    !$omp end parallel do
    !$omp parallel do schedule(static) private(j) &
    !$omp   default(none) shared(dcp, nh_mod)
    do j = dcp%js, dcp%je
      nh_mod%work(:,j) = nh_mod%phi1(:,j)
      nh_mod%phi1(:,j) = 0.0
    end do
    !$omp end parallel do
  end do
  call par_halo_cell(nh_mod%work)

  ! 候補セル ∧ 活性 → NH セル(ハロ行も交換済みの値で同じ判定)
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, nh_mod)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (nh_mod%cmask(i,j) == 1 .and. nh_mod%work(i,j) < 0.5) then
        nh_mod%cmask(i,j) = 0
        nh_mod%beta(i,j) = 0.0
      end if
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 底面勾配項の係数(Version 2)。セル (i,j) の方向 kk について
!   ck  = (h_i/4) wd_k max(h_i − Δz_k, 0)   (Δz_k = z_n − z_i。φ_i = Σ_k ck a_k^out)
!   sig = Δ(h + 2z) / (2 h_e d_k)           (圧力項 (φ/h)∇(h+2z_b) の係数。
!         (φ_c + φ_n)·sig。|Δ(h+2z)/(2h_e)| ≤ 1/2 にクランプして対角優位を保つ)
!   近傍が領域外・マスク外(g%x <= 0。番兵 0..nx+1 / jsh-1..jeh+1 で判定)の
!   ときは近傍の h, z を自セルの値で外挿する(零勾配: Δz = 0、Δ(h+2z) = 0 →
!   sig = 0、ck = (h²/4) wd_k)。壁のエッジは a*_k = 0 なので寄与せず、開境界面
!   (辺境界)では平坦床と同じ係数で a*_k を取り込む(Version 1 の D a* と同じ
!   扱い)。s%h, s%z には番兵がないので領域外は読まない(2026-10-16 修正。§69.5)
!----------------------------------------------------------------------
subroutine slope_coef(g, s, i, j, kk, ck, sig)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, kk
  real, intent(out) :: ck, sig
  integer :: in, jn
  real :: hi, hn, zi, zn, dz, he, sd
  in = i + din(kk)
  jn = j + djn(kk)
  hi = s%h(i,j)
  zi = s%z(i,j)
  if (g%x(in,jn) > 0) then
    hn = s%h(in,jn)
    zn = s%z(in,jn)
  else
    hn = hi
    zn = zi
  end if
  dz = zn - zi
  ck = 0.25 * hi * nh_mod%wd(kk) * max(hi - dz, 0.0)
  he = 0.5 * (hi + hn)
  if (he > 0.0) then
    sd = (hn + 2.0 * zn) - (hi + 2.0 * zi)
    sd = max(-he, min(he, sd))          ! |sd/(2 he)| ≤ 1/2
    sig = sd / (2.0 * he * geo%w8dr(kk))
  else
    sig = 0.0
  end if
end subroutine


!----------------------------------------------------------------------
! Jacobi 反復: φ_new = (rhs + β Σ_k w_k φ_n) / diag(NH セルのみ)
!   収束判定は残差 |diag·(φ_new − φ)| の最大(allreduce。max は順序不変)
!   が nh_tol × max|rhs| 以下。全ランクが同じ回数だけ halo と allreduce を
!   呼ぶ(collective 規律 §5)
!----------------------------------------------------------------------
subroutine solve_jacobi(g, s, iters, ok)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(out) :: iters
  logical, intent(out) :: ok
  integer :: i, j, kk, it
  real :: rsum, resmax, rhsmax, pnew, ck, sig
  real :: vmax(1)

  rhsmax = 0.0
  !$omp parallel do schedule(static) private(i, j) reduction(max:rhsmax) &
  !$omp   default(none) shared(dcp, nh_mod)
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      rhsmax = max(rhsmax, abs(nh_mod%rhs(i,j)))
    end do
  end do
  !$omp end parallel do
  vmax(1) = rhsmax
  call par_allreduce_max(vmax)
  rhsmax = vmax(1)
  ok = .true.
  iters = 0
  if (rhsmax <= 0.0) return        ! 補正の源がない(静止水など)

  do it = 1, nhp%nh_itmax
    call par_halo_cell(nh_mod%phi)
    resmax = 0.0
    !$omp parallel do schedule(static) private(i, j, kk, rsum, pnew, ck, sig) reduction(max:resmax) &
    !$omp   default(none) shared(dcp, nh_mod, nhp, g, s, geo)
    do j = dcp%js, dcp%je
      do i = dcp%ish, dcp%ieh
        if (nh_mod%cmask(i,j) == 0) cycle
        rsum = 0.0
        if (nhp%f_nh_slope == 0) then
          do kk = 1, 8
            if (nh_mod%emask(ke8(kk), i+die(kk), j+dje(kk))) then
              rsum = rsum + nh_mod%wl(kk) * nh_mod%phi(i+din(kk), j+djn(kk))
            end if
          end do
          pnew = (nh_mod%rhs(i,j) + nh_mod%beta(i,j) * rsum) / nh_mod%diag(i,j)
        else
          do kk = 1, 8
            if (nh_mod%emask(ke8(kk), i+die(kk), j+dje(kk))) then
              call slope_coef(g, s, i, j, kk, ck, sig)
              rsum = rsum + ck * (1.0 / geo%w8dr(kk) + sig) * nh_mod%phi(i+din(kk), j+djn(kk))
            end if
          end do
          pnew = (nh_mod%rhs(i,j) + rsum) / nh_mod%diag(i,j)
        end if
        resmax = max(resmax, abs(nh_mod%diag(i,j) * (pnew - nh_mod%phi(i,j))))
        nh_mod%phi1(i,j) = pnew
      end do
    end do
    !$omp end parallel do
    ! 担当帯の値を φ へ(非 NH セルは 0 のまま。ハロ行は次の交換で更新)
    !$omp parallel do schedule(static) private(j) &
    !$omp   default(none) shared(dcp, nh_mod)
    do j = dcp%js, dcp%je
      nh_mod%phi(:,j) = nh_mod%phi1(:,j)
    end do
    !$omp end parallel do
    iters = it
    vmax(1) = resmax
    call par_allreduce_max(vmax)
    if (vmax(1) <= nhp%nh_tol * rhsmax) return
  end do
  ok = .false.
  ! 収束の判定は全ランク同一(allreduce)なので、警告は rank0 だけが出す
  if (is_root) call par_warn("swflow_enc_nh: Jacobi did not converge in "//itoa(nhp%nh_itmax)//" sweeps")
end subroutine


!----------------------------------------------------------------------
! CG・BiCGStab の行列を作る(担当帯): 非対角 w8(隣の φ に掛ける重み)、行ごとの NH セルの列の範囲 ia..ib、
! nh_solver = 3 の前処理 dinv = 1/対角。反復のたびに、辺を補正するかどうかの判定と、隣のセル・辺の番号の計算を
! 繰り返さないため
!   slope = .false.: 平坦部分 M = diag(1/β) + L。対角は 3b で作った diag
!   slope = .true. : 底面勾配項まで含めた A(φ と同じ単位)。φ_i = Σ_k c_k a_k^out に補正後の加速度を入れた
!       φ_i − Σ_NH c_k [(φ_n − φ_i)/d_k + (φ_i + φ_n) σ_k] = Σ_k c_k a*_k = rhs0_i
!     から、対角 1 + Σ c_k (1/d_k − σ_k)、重み c_k (1/d_k + σ_k)(Jacobi と同じ係数)。|σ_k| ≤ 1/(2 d_k) に
!     抑えてあるので(slope_coef)、対角は 1 以上で、前処理の割り算は 0 割りにならない
!----------------------------------------------------------------------
subroutine set_matrix(g, s, slope)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  logical, intent(in) :: slope
  integer :: i, j, kk
  real :: ck, sig
  !$omp parallel do schedule(static) private(i, j, kk, ck, sig) &
  !$omp   default(none) shared(dcp, nh_mod, nhp, geo, g, s, slope)
  do j = dcp%js, dcp%je
    nh_mod%ia(j) = dcp%ieh + 1
    nh_mod%ib(j) = dcp%ish - 1
    do i = dcp%ish, dcp%ieh
      nh_mod%w8(:,i,j) = 0.0
      if (nhp%nh_solver == 3) nh_mod%dinv(i,j) = 0.0
      if (nh_mod%cmask(i,j) == 0) cycle
      nh_mod%ia(j) = min(nh_mod%ia(j), i)
      nh_mod%ib(j) = i
      if (slope) nh_mod%diag(i,j) = 1.0
      do kk = 1, 8
        if (.not. nh_mod%emask(ke8(kk), i+die(kk), j+dje(kk))) cycle
        if (slope) then
          call slope_coef(g, s, i, j, kk, ck, sig)
          nh_mod%w8(kk,i,j) = ck * (1.0 / geo%w8dr(kk) + sig)
          nh_mod%diag(i,j) = nh_mod%diag(i,j) + ck * (1.0 / geo%w8dr(kk) - sig)
        else
          nh_mod%w8(kk,i,j) = nh_mod%wl(kk)
        end if
      end do
      if (nhp%nh_solver == 3) nh_mod%dinv(i,j) = 1.0 / nh_mod%diag(i,j)
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 行列とベクトルの積 q = M a(担当帯の列 ia..ib)と、内積 q·u・q·q(同じループで取る)
!   (M a)_i = diag_i a_i − Σ_k w8_k a_{n_k}。a のハロは、呼ぶ前に交換しておく。内積は行部分和 →
!   par_sum_rows(決定的総和)。補正しない辺の隣も重み 0 で足すので、a は隣のセルまで有限の値であること
!   (NH でないセルは 0)。確保範囲の端のセルだけは、範囲の外を読まないように、重みが 0 でない隣だけを足す
!----------------------------------------------------------------------
subroutine mat_vec(a, q, u, qu, qq)
  real, intent(in), contiguous :: a(dcp%ish:, dcp%jsh:), u(dcp%ish:, dcp%jsh:)
  real, intent(inout), contiguous :: q(dcp%ish:, dcp%jsh:)
  real(real64), intent(out) :: qu
  real(real64), intent(out), optional :: qq
  integer :: i, j, kk
  real :: w
  real(real64) :: t, t2, row(dcp%js:dcp%je), row2(dcp%js:dcp%je)
  logical :: rim, two
  two = present(qq)
  !$omp parallel do schedule(static) private(i, j, kk, w, t, t2, rim) &
  !$omp   default(none) shared(dcp, nh_mod, a, q, u, row, row2, two)
  do j = dcp%js, dcp%je
    t = 0.0_real64
    t2 = 0.0_real64
    rim = (j == dcp%jsh .or. j == dcp%jeh)
    do i = nh_mod%ia(j), nh_mod%ib(j)
      if (rim .or. i == dcp%ish .or. i == dcp%ieh) then
        w = 0.0
        do kk = 1, 8
          if (nh_mod%w8(kk,i,j) /= 0.0) w = w + nh_mod%w8(kk,i,j) * a(i+din(kk), j+djn(kk))
        end do
      else
        w = nh_mod%w8(1,i,j) * a(i-1,j-1) + nh_mod%w8(2,i,j) * a(i,j-1) + nh_mod%w8(3,i,j) * a(i+1,j-1) &
          + nh_mod%w8(4,i,j) * a(i-1,j) + nh_mod%w8(5,i,j) * a(i+1,j) &
          + nh_mod%w8(6,i,j) * a(i-1,j+1) + nh_mod%w8(7,i,j) * a(i,j+1) + nh_mod%w8(8,i,j) * a(i+1,j+1)
      end if
      q(i,j) = nh_mod%diag(i,j) * a(i,j) - w
      t = t + real(q(i,j), real64) * real(u(i,j), real64)
      if (two) t2 = t2 + real(q(i,j), real64) * real(q(i,j), real64)
    end do
    row(j) = t
    row2(j) = t2
  end do
  !$omp end parallel do
  call par_sum_rows(row, qu)
  if (two) call par_sum_rows(row2, qq)
end subroutine


!----------------------------------------------------------------------
! CG: M φ = b、M = diag(1/β) + L(L は NH エッジの重み w の graph Laplacian。
!   対称正定値)。1 回の反復は 3 つのループ(M p と p·Mp、φ と r の更新と内積、
!   p の更新)で、同じ配列を読み直さない
!   nh_solver = 2: 前処理なし(Hestenes・Stiefel 1952)。収束判定は ||r|| ≤ nh_tol·||b||
!   nh_solver = 3: 対角の前処理 z = r/diag。浅いセルの大きな 1/β が条件数を大きくするのを
!     打ち消す(van der Sluis 1969)。収束判定は ||β r|| ≤ nh_tol·||β b||(φ と同じ単位の残差。
!     1/β の大きい浅いセルの残差だけで決まらないように)
!----------------------------------------------------------------------
subroutine solve_cg(iters, ok, warm)
  integer, intent(out) :: iters
  logical, intent(out) :: ok
  logical, intent(in) :: warm     ! .true.: 現在の φ を初期値にする(r = b − Mφ)
  integer :: i, j, it
  real(real64) :: bb, rz0, rz1, res, pap, alpha, bet, t1, t2
  real(real64) :: s1(dcp%js:dcp%je), s2(dcp%js:dcp%je)
  real :: b, q
  logical :: pc

  pc = (nhp%nh_solver == 3)
  ! r = b − M φ(warm でなければ φ = 0 なので r = b)、p = z。NH でないセル(帯の既知セルを含む)は 0
  if (warm) then
    call par_halo_cell(nh_mod%phi)
    call mat_vec(nh_mod%phi, nh_mod%ap, nh_mod%rhs, pap)
  end if
  !$omp parallel do schedule(static) private(i, j, b, q, t1, t2) &
  !$omp   default(none) shared(dcp, nh_mod, warm, pc, s1, s2)
  do j = dcp%jsh, dcp%jeh
    nh_mod%rr(:,j) = 0.0
    nh_mod%phi1(:,j) = 0.0
    if (j < dcp%js .or. j > dcp%je) cycle
    t1 = 0.0_real64
    t2 = 0.0_real64
    do i = nh_mod%ia(j), nh_mod%ib(j)
      if (nh_mod%cmask(i,j) == 0) cycle
      b = nh_mod%rhs(i,j)
      q = b
      if (warm) q = q - nh_mod%ap(i,j)
      nh_mod%rr(i,j) = q
      if (pc) then
        nh_mod%phi1(i,j) = q * nh_mod%dinv(i,j)
        b = b * nh_mod%beta(i,j)
      else
        nh_mod%phi1(i,j) = q
      end if
      t1 = t1 + real(b, real64) * real(b, real64)
      t2 = t2 + real(q, real64) * real(nh_mod%phi1(i,j), real64)
    end do
    s1(j) = t1
    s2(j) = t2
  end do
  !$omp end parallel do
  call par_sum_rows(s1, bb)
  call par_sum_rows(s2, rz0)
  ok = .true.
  iters = 0
  if (bb <= 0.0_real64 .or. rz0 <= 0.0_real64) return

  do it = 1, nhp%nh_itmax
    call par_halo_cell(nh_mod%phi1)
    call mat_vec(nh_mod%phi1, nh_mod%ap, nh_mod%phi1, pap)
    if (pap <= 0.0_real64) exit
    alpha = rz0 / pap
    !$omp parallel do schedule(static) private(i, j, q, t1, t2) &
    !$omp   default(none) shared(dcp, nh_mod, alpha, pc, s1, s2)
    do j = dcp%js, dcp%je
      t1 = 0.0_real64
      t2 = 0.0_real64
      do i = nh_mod%ia(j), nh_mod%ib(j)
        nh_mod%phi(i,j) = nh_mod%phi(i,j) + real(alpha) * nh_mod%phi1(i,j)
        q = nh_mod%rr(i,j) - real(alpha) * nh_mod%ap(i,j)
        nh_mod%rr(i,j) = q
        if (pc) then
          t2 = t2 + real(q, real64) * real(q * nh_mod%dinv(i,j), real64)
          q = q * nh_mod%beta(i,j)
        end if
        t1 = t1 + real(q, real64) * real(q, real64)
      end do
      s1(j) = t1
      s2(j) = t2
    end do
    !$omp end parallel do
    call par_sum_rows(s1, res)
    iters = it
    if (sqrt(res) <= nhp%nh_tol * sqrt(bb)) return
    rz1 = res
    if (pc) call par_sum_rows(s2, rz1)
    bet = rz1 / rz0
    rz0 = rz1
    !$omp parallel do schedule(static) private(i, j, q) &
    !$omp   default(none) shared(dcp, nh_mod, bet, pc)
    do j = dcp%js, dcp%je
      do i = nh_mod%ia(j), nh_mod%ib(j)
        q = nh_mod%rr(i,j)
        if (pc) q = q * nh_mod%dinv(i,j)
        nh_mod%phi1(i,j) = q + real(bet) * nh_mod%phi1(i,j)
      end do
    end do
    !$omp end parallel do
  end do
  ok = .false.
  ! 収束の判定は全ランク同一(決定的な内積)なので、警告は rank0 だけが出す
  if (is_root) call par_warn("swflow_enc_nh: CG did not converge in "//itoa(nhp%nh_itmax)//" iterations")
end subroutine


!----------------------------------------------------------------------
! BiCGStab(van der Vorst 1992): 底面勾配項まで含めた非対称の式 A φ = rhs0 を、対角の前処理(右側)で
!   解く(nh_solver = 3)。収束判定は ||r|| ≤ nh_tol·||rhs0||(φ と同じ単位)。1 回の反復で、行列とベクトルの積を
!   2 回使う。内積が 0 になって続けられないときは、いまの残差から出直す(r̂ = p = r)
!----------------------------------------------------------------------
subroutine solve_bicgstab(iters, ok, warm)
  integer, intent(out) :: iters
  logical, intent(out) :: ok
  logical, intent(in) :: warm     ! .true.: 現在の φ を初期値にする(r = rhs0 − Aφ)
  integer :: i, j, it
  real(real64) :: bb, res, rho, rho1, rv, ts, t2, alpha, omega, bet, a1, a2
  real(real64) :: s1(dcp%js:dcp%je), s2(dcp%js:dcp%je)
  real :: q
  logical :: fresh

  ! r = rhs0 − A φ(warm でなければ φ = 0 なので r = rhs0)。NH でないセル(帯の既知セルを含む)は 0
  if (warm) then
    call par_halo_cell(nh_mod%phi)
    call mat_vec(nh_mod%phi, nh_mod%ap, nh_mod%rhs0, rv)
  end if
  !$omp parallel do schedule(static) private(i, j, q, a1, a2) &
  !$omp   default(none) shared(dcp, nh_mod, warm, s1, s2)
  do j = dcp%jsh, dcp%jeh
    nh_mod%rr(:,j) = 0.0
    nh_mod%rh(:,j) = 0.0
    nh_mod%phi1(:,j) = 0.0
    nh_mod%zz(:,j) = 0.0
    if (j < dcp%js .or. j > dcp%je) cycle
    a1 = 0.0_real64
    a2 = 0.0_real64
    do i = nh_mod%ia(j), nh_mod%ib(j)
      if (nh_mod%cmask(i,j) == 0) cycle
      q = nh_mod%rhs0(i,j)
      a1 = a1 + real(q, real64) * real(q, real64)
      if (warm) q = q - nh_mod%ap(i,j)
      a2 = a2 + real(q, real64) * real(q, real64)
      nh_mod%rr(i,j) = q
    end do
    s1(j) = a1
    s2(j) = a2
  end do
  !$omp end parallel do
  call par_sum_rows(s1, bb)
  call par_sum_rows(s2, res)
  ok = .true.
  iters = 0
  if (bb <= 0.0_real64 .or. res <= 0.0_real64) return

  fresh = .true.
  rho = res
  bet = 0.0_real64
  omega = 0.0_real64
  do it = 1, nhp%nh_itmax
    ! p = r + β (p − ω v)(出だしと出直しは r̂ = p = r)、z = D⁻¹ p、v = A z
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, nh_mod, fresh, bet, omega)
    do j = dcp%js, dcp%je
      do i = nh_mod%ia(j), nh_mod%ib(j)
        if (fresh) then
          nh_mod%rh(i,j) = nh_mod%rr(i,j)
          nh_mod%phi1(i,j) = nh_mod%rr(i,j)
        else
          nh_mod%phi1(i,j) = nh_mod%rr(i,j) + real(bet) * (nh_mod%phi1(i,j) - real(omega) * nh_mod%ap(i,j))
        end if
        nh_mod%zz(i,j) = nh_mod%phi1(i,j) * nh_mod%dinv(i,j)
      end do
    end do
    !$omp end parallel do
    call par_halo_cell(nh_mod%zz)
    call mat_vec(nh_mod%zz, nh_mod%ap, nh_mod%rh, rv)
    if (rv == 0.0_real64) then
      if (fresh) exit
      fresh = .true.
      rho = res
      cycle
    end if
    alpha = rho / rv
    ! φ に α z を足し、s = r − α v(r に上書き)、z = D⁻¹ s、t = A z
    !$omp parallel do schedule(static) private(i, j, q) &
    !$omp   default(none) shared(dcp, nh_mod, alpha)
    do j = dcp%js, dcp%je
      do i = nh_mod%ia(j), nh_mod%ib(j)
        nh_mod%phi(i,j) = nh_mod%phi(i,j) + real(alpha) * nh_mod%zz(i,j)
        q = nh_mod%rr(i,j) - real(alpha) * nh_mod%ap(i,j)
        nh_mod%rr(i,j) = q
        nh_mod%zz(i,j) = q * nh_mod%dinv(i,j)
      end do
    end do
    !$omp end parallel do
    call par_halo_cell(nh_mod%zz)
    call mat_vec(nh_mod%zz, nh_mod%tt, nh_mod%rr, ts, t2)
    omega = 0.0_real64
    if (t2 > 0.0_real64) omega = ts / t2
    ! φ に ω z を足し、r = s − ω t
    !$omp parallel do schedule(static) private(i, j, q, a1, a2) &
    !$omp   default(none) shared(dcp, nh_mod, omega, s1, s2)
    do j = dcp%js, dcp%je
      a1 = 0.0_real64
      a2 = 0.0_real64
      do i = nh_mod%ia(j), nh_mod%ib(j)
        nh_mod%phi(i,j) = nh_mod%phi(i,j) + real(omega) * nh_mod%zz(i,j)
        q = nh_mod%rr(i,j) - real(omega) * nh_mod%tt(i,j)
        nh_mod%rr(i,j) = q
        a1 = a1 + real(q, real64) * real(q, real64)
        a2 = a2 + real(q, real64) * real(nh_mod%rh(i,j), real64)
      end do
      s1(j) = a1
      s2(j) = a2
    end do
    !$omp end parallel do
    call par_sum_rows(s1, res)
    iters = it
    if (sqrt(res) <= nhp%nh_tol * sqrt(bb)) return
    call par_sum_rows(s2, rho1)
    fresh = (omega == 0.0_real64 .or. rho1 == 0.0_real64)
    if (fresh) then
      rho = res
    else
      bet = (rho1 / rho) * (alpha / omega)
      rho = rho1
    end if
  end do
  ok = .false.
  ! 収束の判定は全ランク同一(決定的な内積)なので、警告は rank0 だけが出す
  if (is_root) call par_warn("swflow_enc_nh: BiCGStab did not converge in "//itoa(iters)//" iterations")
end subroutine


!----------------------------------------------------------------------
! ネスティングの帯の φ(nesting_plan §16)
!   nh_export: 親側。自帯の行 js..je(と i1..i2 のうち 1..nx)の φ を buf に写す。
!     NH 無効なら触らない(buf は呼び出し側がゼロ初期化 → 1 要素 1 寄与の allreduce)
!   nh_import: 子側。dirichlet が真なら帯セルを既知セルにし φ_d を置く(毎サブ
!     ステップ)。偽なら帯 + 余白 bcm(nh_bc_margin。他の強制境界と同じ)を fmask
!     (静水圧。接するエッジも補正しない)にする。帯は外周 nb セルの枠なので余白は
!     枠からの距離で判定する(全ランク同じ式・通信なし)。
!     採らなかった 2 案(examples/nest_reflect の NH 版・test/nest_identity で確認。§75):
!     「帯 φ = 0 の Dirichlet で帯〜内部のエッジを補正する」は親の prolong が上書き
!     するエッジ量と毎サブステップ食い違って界面から成長し、「帯だけを fmask にして
!     余白なし」は §69.8 の規定流束〜NH 候補の干渉で発散した
!----------------------------------------------------------------------
module subroutine nh_export(i1, i2, j1, j2, buf)
  integer, intent(in) :: i1, i2, j1, j2
  real, intent(inout) :: buf(i1:, j1:)
  integer :: i, j
  if (.not. nhp%nh_active) return
  nh_mod%phi_out = .true.                     ! 子格子が φ を読む(nh_save が保存する)
  do j = max(dcp%js, j1), min(dcp%je, j2)
    do i = max(i1, dcp%ish), min(i2, dcp%ieh)
      buf(i, j) = nh_mod%phi(i, j)
    end do
  end do
end subroutine

module subroutine nh_import(nx, ny, ilo, ihi, jlo, jhi, nb, inband, phival, dirichlet)
  integer, intent(in) :: nx, ny, ilo, ihi, jlo, jhi, nb   ! ilo/ihi = 子の列の確保範囲(§80)
  logical, intent(in) :: inband(ilo:, jlo:)
  real, intent(in) :: phival(ilo:, jlo:)
  logical, intent(in) :: dirichlet
  integer :: i, j, w
  if (.not. nhp%nh_active) return
  if (ny < 1) return
  if (.not. dirichlet) then
    ! 静水圧の帯(nest_nh = 0): 帯 + 余白を強制境界に加える(静的。初回だけ意味を持つ)
    w = nb + nh_mod%bcm
    do j = dcp%jsh, dcp%jeh
      if (j < 1 .or. j > ny) cycle
      do i = dcp%ish, dcp%ieh
        if (i <= w .or. i > nx - w .or. j <= w .or. j > ny - w) nh_mod%fmask(i, j) = 1
      end do
    end do
    return
  end if
  if (.not. allocated(nh_mod%dmask)) then
    allocate(nh_mod%dmask(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)
    allocate(nh_mod%dval(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  do j = max(jlo, dcp%jsh), min(jhi, dcp%jeh)
    do i = max(ilo, dcp%ish), min(ihi, dcp%ieh)
      if (inband(i, j)) then
        nh_mod%dmask(i, j) = 1
        nh_mod%dval(i, j) = phival(i, j)
      else
        nh_mod%dmask(i, j) = 0
        nh_mod%dval(i, j) = 0.0
      end if
    end do
  end do
  nh_mod%have_dir = .true.
end subroutine


!----------------------------------------------------------------------
! 終了処理: 統計の表示と解放
!----------------------------------------------------------------------
module subroutine nh_dispose()
  integer :: ivals(3)
  if (.not. nhp%nh_active) return
  if (nh_mod%nstep > 0) then
    ivals(1) = int(min(nh_mod%actsum, int(huge(1), 8)))
    ivals(2) = int(min(nh_mod%brksum, int(huge(1), 8)))
    ivals(3) = nh_mod%nfail
    call par_allreduce_sumi(ivals(1:2))
    call par_info("swflow_enc_nh: steps "//itoa(nh_mod%nstep)// &
                  ", iterations avg "//itoa(int(nh_mod%itsum / nh_mod%nstep))// &
                  " max "//itoa(nh_mod%itmax_seen)// &
                  ", active cells avg "//itoa(ivals(1) / nh_mod%nstep)// &
                  ", breaking cells avg "//itoa(ivals(2) / nh_mod%nstep)// &
                  ", not converged "//itoa(ivals(3)))
    if (nhp%f_nh_advection == 1) then
      ! ランクごとの上限を huge/nproc にして、ランクをまたぐ整数の和をあふれさせない(多いときは頭打ちの数を表示)
      ivals(1) = int(min(nh_mod%limsum, int(huge(1) / nproc, 8)))
      call par_allreduce_sumi(ivals(1:1))
      call par_info("swflow_enc_nh: advective terms limited by nh_adv_gmax in "//itoa(ivals(1))//" cell-steps")
    end if
  end if
  if (allocated(nh_mod%uv0)) deallocate(nh_mod%uv0)
  if (allocated(nhp%nh_he)) deallocate(nhp%nh_he)
  if (allocated(nhp%nh_nub)) deallocate(nhp%nh_nub)
  if (allocated(nh_mod%phi)) deallocate(nh_mod%phi)
  if (allocated(nh_mod%phi1)) deallocate(nh_mod%phi1)
  if (allocated(nh_mod%rhs)) deallocate(nh_mod%rhs)
  if (allocated(nh_mod%beta)) deallocate(nh_mod%beta)
  if (allocated(nh_mod%diag)) deallocate(nh_mod%diag)
  if (allocated(nh_mod%rr)) deallocate(nh_mod%rr)
  if (allocated(nh_mod%ap)) deallocate(nh_mod%ap)
  if (allocated(nh_mod%w8)) deallocate(nh_mod%w8, nh_mod%ia, nh_mod%ib)
  if (allocated(nh_mod%dinv)) deallocate(nh_mod%dinv)
  if (allocated(nh_mod%zz)) deallocate(nh_mod%zz, nh_mod%tt, nh_mod%rh)
  if (allocated(nh_mod%cmask)) deallocate(nh_mod%cmask)
  if (allocated(nh_mod%fmask)) deallocate(nh_mod%fmask)
  if (allocated(nh_mod%dast)) deallocate(nh_mod%dast)
  if (allocated(nh_mod%dun)) deallocate(nh_mod%dun)
  if (allocated(nh_mod%nprv)) deallocate(nh_mod%nprv)
  if (allocated(nh_mod%adv)) deallocate(nh_mod%adv)
  if (allocated(nh_mod%work)) deallocate(nh_mod%work)
  if (allocated(nh_mod%brk)) deallocate(nh_mod%brk)
  if (allocated(nh_mod%rhs0)) deallocate(nh_mod%rhs0)
  if (allocated(nh_mod%work2)) deallocate(nh_mod%work2)
  if (allocated(nh_mod%zprev)) deallocate(nh_mod%zprev)
  if (allocated(nh_mod%wb)) deallocate(nh_mod%wb)
  if (allocated(nh_mod%zdd)) deallocate(nh_mod%zdd)
  if (allocated(nh_mod%zsrc)) deallocate(nh_mod%zsrc)
  if (allocated(nh_mod%rhsb)) deallocate(nh_mod%rhsb)
  if (allocated(nh_mod%emask)) deallocate(nh_mod%emask)
  if (allocated(nh_mod%dmask)) deallocate(nh_mod%dmask)
  if (allocated(nh_mod%dval)) deallocate(nh_mod%dval)
  nh_mod%have_dir = .false.
  nhp%nh_active = .false.
end subroutine

end submodule
