!======================================================================
! m_geomorph の submodule: 混合粒径(f_bedmix)— 掃流砂の粒径階 × 交換層 1 枚・下層 1 枚(Hirano 型)
!   設計の正本は docs/mixed_sediment_plan.md、採る範囲は developer.md §84.19(基本方針 6 の例外)。
!   無効時は呼ばれない(配列は未確保、ハロ交換も増えない)。既存の掃流砂のループは calc_fluvial の先頭で
!   本 submodule の写しへ分けるだけで、命令列を変えない(無効時ビット一致。plan §4)。
!
!   状態: 交換層の組成 s%bmf(:,:,k)(帯±ハロ。近傍の組成を読むのでハロも保つ)、下層の組成
!     gm%bmx%fs(:,:,k)(自帯だけを読む)。交換層厚は領域で一様の L_a、実効の交換層厚 L_e = min(L_a, sd)、
!     下層厚 sd − L_e(sd は既存の土層厚 = 可動層厚。z と sd の共動更新は既存と同じ)。
!   ループ 1(calc_fluvial_bmix。calc_fluvial のループ 1 の写し): エッジごとに粒径階 k の流束を作る。
!     τ*_k = (既存と同じマニング閉じ・有効掃流力の比・斜面に沿うせん断)/ d_k、
!     限界 τ*c,k = τ*cm ξ_k(遮蔽係数 ξ_k は修正 Egiazaroff = 芦田・道上 1972 式 (31)、d_m は両セルの平均)、
!     流砂量 q_k = F_k(風上)Φ(τ*_k, τ*c,k) √(s g d_k³)(同 式 (32)。Φ は f_qbform の式)、
!     向き t̂ + r n̂ − γ_k ∇z(γ_k = (μs μk)^(−1/2) √(τ*c,k/τ*_k)。r は全粒径階で共通)。
!     河岸面の遮断(R1・R2)・定着・通過幅は既存と同じく粒径階ごとに掛け、変動上限 dzmax は
!     全粒径階の和に掛ける。粒径階ごとの流束は gm%bmx%qk に、等移動度の流束(側岸侵食が足す)は
!     wrk%q に置く(wrk%q は掃流砂の分を 0 で上書きする)。
!   適用(apply_edge_flux_bmix): 粒径階ごとの供給量制限(1 回の更新で流出 ≤ 交換層にある量 L_e F_k。
!     下層から入る分は数えない = 保守側。負の組成を構造的に防ぐ)→ 発散 → z・sd の共動更新と
!     Hirano の交換(界面が下がるとき下層から下層の組成で、上がるとき交換層から交換層の組成で)。
!     等移動度の流束(側岸侵食・安息角崩落)は供給側の交換層の組成で粒径階に分ける(plan §10 の 6)。
!   給砂: 区間流入の粒径階ごとの給砂 b%qbink(apply_bedfeed_bmix)、容量給砂は流入セルの
!     粒径階ごとの正味流出 × 倍率(feed_pass_bmix。正味流出は粒径階ごとの供給量制限の後の量で数える
!     = 入口の z と組成が固定。§123.7)。
!   台帳: 粒径階ごとの在庫(初期・最終)、区間流入の給砂、開境界の正味の流出(容量給砂を負で含む)を
!     行部分和で決定的に集計し、終了時に収支の残差を表示する。
!   私有 save: geomorph_bedmix.dat(粒径階の数・粒径・L_a の見出しと、交換層 N 面・下層 N 面。
!     restart_write_cell。developer.md §83 の契約 5)。土石流との併用では、末尾に粒径階の数の印と
!     流れの土砂の粒径階ごとの柱 N 面を足す(併用しない計算の保存は以前と同じバイト列)。
!   土石流との併用(f_debris。段 2c-1。developer.md §139): 流れの土砂 hs を粒径階ごとの柱 s%hsk(和が hs)で
!     持ち、浅水流が柱を 1 本ずつ運ぶ(m_swflow_enc の advect_solid_classes)。土石流の侵食・堆積・流動化の
!     合計(z・sd・hs)は単一粒径の calc_debris・slide_pass2・release_debris が動かし、本 submodule の
!     debris_exchange_bmix・debris_slide_bmix・debris_release_bmix が同じ量を粒径階に分けて s%hsk と交換層・
!     下層の組成を更新する(侵食と流動化は柱の上から取り去る組成、堆積は流れの組成。粒径を選ばない)。
!======================================================================
submodule(m_geomorph) m_geomorph_bedmix
  use m_parallel, only : par_info, par_warn, par_stop, dcp, is_root, par_halo_cell, par_sum_rows, &
                         par_allreduce_maxi, par_allreduce_sumi
  use m_swflow_enc, only : chn, bcs, bc_open_face, bc_neumann_cell, bc_inflow_nooutflow, &
                          slope_shear_on, slope_shear_factor, slope_shear_factor_e
  use m_swflow_enc, only : sct, sect_v, sect_sigma          ! 浮遊砂の σ 断面の濃度解釈(§26。段 2 の結合)
  use m_swflow_enc, only : gv_edge                           ! 家屋の空隙率の辺の通過率(§148.4)
  use m_swflow_enc, only : m_swflow_enc_edge_flux            ! 辺の水の流量(fluv_route = 1。§152.3)
  use m_sedform, only : sed_ceq_itakura                      ! 浮遊砂の平衡濃度(板倉・岸。§84.9)
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  use m_util, only : itoa, rtoa
  implicit none

contains

!----------------------------------------------------------------------
! 初期化(init_fluvial・init_bank・init_fixation の後。s%sd は setup_sd 済み)
!----------------------------------------------------------------------
module subroutine init_bedmix(gm, p, g, s, b, list)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_boundary), intent(in) :: b
  type(t_list_geomorph), intent(in) :: list
  integer :: nc, kc, ifl, nfr
  real :: fmean(1:nbmixmax), d90, la, d84
  character(len=512) :: msg

  ! --- 粒径階(与えた個数 N = 2〜nbmixmax。細かい順。同じ値も許す = 検定の単一粒径の極限) ---
  nc = 0
  do kc = 1, nbmixmax
    if (list%bmix_d(kc) <= -9000.0) exit
    nc = nc + 1
  end do
  if (nc < 2) then
    call par_stop("list_geomorph: f_bedmix=1 requires 2 to " // itoa(nbmixmax) // " class diameters bmix_d " &
                  // "(for a single grain size use fluv_d50 without f_bedmix)")
  end if
  do kc = 1, nc
    if (list%bmix_d(kc) <= 0.0) call par_stop("list_geomorph: bmix_d must be > 0")
    if (kc > 1) then
      if (list%bmix_d(kc) < list%bmix_d(kc-1)) then
        call par_stop("list_geomorph: bmix_d must be in increasing order (fine to coarse; equal values allowed)")
      end if
    end if
  end do
  gm%bmx%nc = nc
  gm%bmx%d(1:nc) = list%bmix_d(1:nc)
  gm%bmx%qc(1:nc) = sqrt(gm%sgrav * p%gg * gm%bmx%d(1:nc)**3)
  if (list%bmix_hiding < 0 .or. list%bmix_hiding > 1) then
    call par_stop("list_geomorph: bmix_hiding must be 1 (modified Egiazaroff) or 0 (none)")
  end if
  gm%bmx%hiding = list%bmix_hiding

  ! --- 状態(有効時のみ確保) ---
  allocate(s%bmf(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:nc), source = 0.0)
  allocate(s%bmdm(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(gm%bmx%fs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:nc), source = 0.0)
  allocate(gm%bmx%qk(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh, 1:nc), source = 0.0)
  allocate(gm%bmx%fdk(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:nc), source = 1.0)
  allocate(gm%bmx%feedrow(dcp%js:dcp%je, 1:nc), source = 0.0_real64)
  allocate(gm%bmx%voutrow(dcp%js:dcp%je, 1:nc), source = 0.0_real64)

  ! --- 交換層・下層の初期の組成(一様値か粒径階ごとの分布ファイル。下層は未指定なら交換層と同じ) ---
  call init_composition(p, g, s, nc, list%bmix_frac0, list%fn_bmix, "bmix_frac0", "fn_bmix", s%bmf, .true.)
  if (.not. init_composition_given(nc, list%bmix_sub0, list%fn_bmixsub)) then
    gm%bmx%fs(:,:,1:nc) = s%bmf(:,:,1:nc)
  else
    call init_composition(p, g, s, nc, list%bmix_sub0, list%fn_bmixsub, "bmix_sub0", "fn_bmixsub", &
                          gm%bmx%fs, .false.)
  end if

  ! --- 交換層厚(既定は初期の交換層の領域平均の組成の D90 の 2 倍。plan §10 の 2) ---
  ! 既定と代表粒径は初期の組成(namelist の一様値か、読んだ分布と入力の土層厚)だけから決める。現在の
  ! 状態(再開なら復元した土層厚)から数えると、土層のあるセルの集合が変わって 1 ulp ずれ、再開が
  ! ビット一致しなくなる(実検出)
  if (list%bmix_frac0(1) > -9000.0) then
    fmean(1:nc) = list%bmix_frac0(1:nc) / sum(list%bmix_frac0(1:nc))
  else
    call domain_mean_composition(g, s, nc, fmean)
  end if
  d90 = bmix_dpct(nc, gm%bmx%d, fmean, 0.9)
  gm%bmx%dref = sum(fmean(1:nc) * gm%bmx%d(1:nc))
  la = gm_param("bmix_la", list%bmix_la, 2.0 * d90, " m")
  if (la <= 0.0) call par_stop("list_geomorph: bmix_la must be > 0")
  if (la < gm%bmx%d(nc)) then
    call par_warn("geomorph: bmix_la = " // rtoa(la) // " m is thinner than the largest class diameter " &
                  // rtoa(gm%bmx%d(nc)) // " m")
  end if
  gm%bmx%la = la
  ! 急勾配礫床の抵抗分割の D84(f_taupart = 1 で fluv_d84 を与えないとき。段 2。§122): 掃流砂は交換層の組成から
  ! セルごとに求める(calc_fluvial_bmix_tp)。単一粒径と共用の側岸侵食の脚部は、初期の交換層の領域平均の
  ! 組成の D84 の一定値を使う
  if (gm%flv%d84map) then
    d84 = bmix_dpct(nc, gm%bmx%d, fmean, 0.84)
    gm%flv%d84inv = 1.0 / d84
    call par_info("geomorph: resistance partition on: tau* x (1 + 6.76 (h/D84)^(-5/3))^(-e/2), D84 from the " &
                  // "exchange-layer composition of each cell (bank toe: " // rtoa(d84) // " m of the initial " &
                  // "mean composition), e = " // rtoa(list%taupart_e))
  end if
  ! 代表粒径(側岸侵食則の脚部の τ* が使う。段 1 は初期の交換層の領域平均の d_m。plan §3.7)
  gm%d50 = gm%bmx%dref
  gm%flv%qbcoef = sqrt(gm%sgrav * p%gg * gm%d50**3)
  write(msg, '(a,i0,a)') "geomorph: mixed-size bed on (", nc, " classes, d ="
  do kc = 1, nc
    msg = trim(msg) // " " // rtoa(gm%bmx%d(kc))
  end do
  msg = trim(msg) // " m, D90 of the initial exchange layer = " // rtoa(d90) // " m, mean d_m = " &
        // rtoa(gm%bmx%dref) // " m, hiding = " // trim(merge("modified Egiazaroff", "none               ", &
        gm%bmx%hiding == 1)) // ")"
  call par_info(trim(msg))

  ! --- 区間流入の給砂の組成(与件なので既定を置かない。plan §3.6・§10 の 3) ---
  do ifl = 1, b%ninflow
    if (b%inflow(ifl)%nqbval > 0 .and. b%inflow(ifl)%nqbfrac == 0) then
      call par_stop("list_bound_inflow: with f_bedmix=1 the bed-load feed of segment " // itoa(ifl) &
                    // " needs its composition (inflow_qbfrac) or a per-class series (fn_inflow_qbmix)")
    end if
  end do
  if (b%nqbclass > 0 .and. b%nqbclass /= nc) then
    call par_stop("list_bound_inflow: the bed-load feed has " // itoa(b%nqbclass) // " grain-size classes, " &
                  // "but bmix_d has " // itoa(nc))
  end if

  ! --- 浮遊砂との結合(f_suspend。粒径階 1 = 浮遊砂。段 2。§122) ---
  if (gm%f_suspend > 0) then
    gm%bmx%susp = .true.
    allocate(gm%bmx%exrow(dcp%js:dcp%je), source = 0.0_real64)
    allocate(gm%bmx%esrow(dcp%js:dcp%je), source = 0.0_real64)
    allocate(s%hsx(dcp%js:dcp%je, 1:5), source = 0.0_real64)
    call par_info("geomorph: suspended load = class 1 (d = " // rtoa(gm%bmx%d(1)) // " m): pickup x the class-1 " &
                  // "fraction of the exchange layer, deposition into the exchange layer; class 1 also moves as bed load")
  end if

  ! --- 崩落と崖錐・深さ依存クリープ・沿岸漂砂(段 2b。§123) ---
  if (list%f_rockfall > 0) then
    ! 崩落は柱の上から(交換層 → 下層 → 基岩)取り去った組成で運ぶ(apply_rockfall_bmix)。河岸モードの
    ! 崖錐の搬出(掃流砂・側岸侵食の流出で ht を減らす)は混合粒径の適用に入れていないので止める
    if (list%rf_bank > 0) then
      call par_stop("list_geomorph: f_bedmix=1 cannot be combined with rf_bank=1 yet (the talus removed by " &
                    // "bed load is not tracked in the mixed-size application)")
    end if
    nfr = 0
    do kc = 1, nbmixmax
      if (list%rf_frac(kc) <= -9000.0) exit
      nfr = nfr + 1
    end do
    if (list%rf_bedrock > 0) then
      ! 基岩から出る岩屑の組成は与件(既定を置かない。給砂の組成と同じ)
      if (nfr == 0) then
        call par_stop("list_geomorph: f_rockfall with rf_bedrock=1 and f_bedmix=1 requires rf_frac (the class " &
                      // "fractions of the debris from bedrock, one per class of bmix_d; given data, no default)")
      end if
      if (nfr /= nc) call par_stop("list_geomorph: rf_frac needs " // itoa(nc) // " values (one per class of bmix_d)")
      if (any(list%rf_frac(1:nc) < 0.0)) call par_stop("list_geomorph: rf_frac must be >= 0")
      if (abs(sum(list%rf_frac(1:nc)) - 1.0) > 1.0e-6) call par_stop("list_geomorph: rf_frac must sum to 1")
      gm%bmx%rfr(1:nc) = list%rf_frac(1:nc) / sum(list%rf_frac(1:nc))
      write(msg, '(a)') "geomorph: rockfall of bedrock produces debris of class fractions"
      do kc = 1, nc
        msg = trim(msg) // " " // rtoa(gm%bmx%rfr(kc))
      end do
      call par_info(trim(msg) // " (rf_frac)")
    else if (nfr > 0) then
      call par_info("geomorph: rf_frac is not used (rf_bedrock = 0: only the soil layer collapses)")
    end if
    allocate(gm%bmx%rfrock(dcp%js:dcp%je, 1:nc), source = 0.0_real64)
    allocate(gm%bmx%rfsea(dcp%js:dcp%je, 1:nc), source = 0.0_real64)
    call par_info("geomorph: rockfall and talus carry the column from the top (exchange layer, substrate, " &
                  // "bedrock), not limited by the exchange-layer thickness")
  end if
  if (gm%crp%hcinv > 0.0) then
    call par_info("geomorph: depth-dependent creep carries the composition of the supplying exchange layer")
  end if
  if (gm%f_wave_long > 0) then
    call par_info("geomorph: wave-driven longshore transport carries the composition of the supplying exchange layer")
  end if

  ! --- 土石流との併用(f_debris。段 2c-1。§139): 流れの土砂を粒径階ごとの柱で運ぶ ---
  if (gm%f_debris > 0) then
    gm%bmx%debris = .true.
    allocate(s%hsk(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:nc), source = 0.0)
    allocate(s%hskx(dcp%js:dcp%je, 1:5, 1:nc), source = 0.0_real64)
    allocate(gm%bmx%dbxrow(dcp%js:dcp%je, 1:nc), source = 0.0_real64)
    allocate(gm%bmx%dbsrow(dcp%js:dcp%je, 1:nc), source = 0.0_real64)
    ! 境界から入る土砂(inflow_cs・inflow_qs)の組成は与件(既定を置かない。給砂の組成と同じ)
    do ifl = 1, b%ninflow
      if ((b%inflow(ifl)%nsval > 0 .or. b%inflow(ifl)%nqsval > 0) &
          .and. b%inflow(ifl)%ncsfrac == 0 .and. b%inflow(ifl)%ncsfval == 0) then
        call par_stop("list_bound_inflow: with f_bedmix=1 and f_debris=1 the sediment inflow of segment " &
                      // itoa(ifl) // " needs its composition (inflow_csfrac) or a composition series " &
                      // "(fn_inflow_csfrac)")
      end if
    end do
    if (b%ncsclass > 0 .and. b%ncsclass /= nc) then
      call par_stop("list_bound_inflow: the sediment inflow composition has " // itoa(b%ncsclass) &
                    // " grain-size classes, but bmix_d has " // itoa(nc))
    end if
    call par_info("geomorph: debris flow carries the class composition (per-class solid columns in the flow): " &
                  // "entrainment and fluidization take the column from the top (exchange layer, substrate), " &
                  // "deposition lays the composition of the flow; the debris-flow laws keep the single grain " &
                  // "size db_d50")
    if (gm%f_dbsel == 1) then
      call par_info("geomorph: debris-law erosion takes only the movable classes (f_dbsel=1): classes not larger " &
                    // "than the flow depth where the flow-surface slope exceeds db_seltan, classes above the " &
                    // "critical shear stress of the bed load elsewhere; class rate = i*K3*F_k (K3 = sum of the " &
                    // "movable fractions F_k of the exchange layer; bulk rate i*K3**2)")
    else if (gm%f_dbsel == 2) then
      call par_info("geomorph: debris-law erosion takes only the movable classes (f_dbsel=2): classes not larger " &
                    // "than the flow depth where the flow-surface slope exceeds db_seltan, classes above the " &
                    // "critical shear stress of the bed load elsewhere; class rate = i*F_k (bulk rate i*K3, K3 = " &
                    // "sum of the movable fractions F_k of the exchange layer)")
    end if
  end if

  ! --- 再開(私有 save) ---
  if (p%f_state_restore > 0) call restore_bedmix(gm, p, g, s)
  do kc = 1, nc
    call par_halo_cell(s%bmf(:,:,kc))
  end do
  call bmix_update_dm(gm, s)
  ! 初期の在庫(台帳)は最初の更新の頭で数える(河道幅の係数 chn は swflow の init で確保されるため)
end subroutine


!----------------------------------------------------------------------
! 組成の初期値: 一様値(和が 1。N 個)か、粒径階ごとの分布ファイル(セルごとに和が 1 に近いこと)。
! 必須でないとき(下層)の未指定は呼び出し側が判定する
!----------------------------------------------------------------------
subroutine init_composition(p, g, s, nc, frac0, fnmap, name0, namemap, a, required)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: nc
  real, intent(in) :: frac0(:)
  character(len=*), intent(in) :: fnmap(:)
  character(len=*), intent(in) :: name0, namemap
  real, intent(inout) :: a(dcp%ish:, dcp%jsh:, 1:)
  logical, intent(in) :: required
  integer :: kc, i, j, n0, nm, bad
  real :: sm

  n0 = 0
  do kc = 1, size(frac0)
    if (frac0(kc) <= -9000.0) exit
    n0 = n0 + 1
  end do
  nm = 0
  do kc = 1, size(fnmap)
    if (len_trim(fnmap(kc)) == 0) exit
    nm = nm + 1
  end do
  if (n0 > 0 .and. nm > 0) call par_stop("list_geomorph: give either " // name0 // " or " // namemap // ", not both")
  if (n0 == 0 .and. nm == 0) then
    if (required) call par_stop("list_geomorph: f_bedmix=1 requires the initial composition of the exchange layer (" &
                                // name0 // " or " // namemap // ")")
    return
  end if
  if (n0 > 0) then
    if (n0 /= nc) call par_stop("list_geomorph: " // name0 // " needs " // itoa(nc) // " values (one per class of bmix_d)")
    if (any(frac0(1:nc) < 0.0)) call par_stop("list_geomorph: " // name0 // " must be >= 0")
    sm = sum(frac0(1:nc))
    if (abs(sm - 1.0) > 1.0e-6) call par_stop("list_geomorph: " // name0 // " must sum to 1")
    do kc = 1, nc
      a(:,:,kc) = frac0(kc) / sm
    end do
    return
  end if
  if (nm /= nc) call par_stop("list_geomorph: " // namemap // " needs " // itoa(nc) // " files (one per class)")
  do kc = 1, nc
    call read_cellmap(p, g, fnmap(kc), a(:,:,kc))
  end do
  ! セルごとの検査と正規化(自帯。土層のないセル・領域外は一様の組成で埋める = 使われない)
  bad = 0
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      sm = sum(a(i,j,1:nc))
      if (g%x(i,j) > 0 .and. s%sd(i,j) > 0.0) then
        if (any(a(i,j,1:nc) < 0.0) .or. abs(sm - 1.0) > 1.0e-3) bad = 1
      end if
      if (sm > 0.0 .and. all(a(i,j,1:nc) >= 0.0)) then
        a(i,j,1:nc) = a(i,j,1:nc) / sm
      else
        a(i,j,1:nc) = 1.0 / nc
      end if
    end do
  end do
  call par_allreduce_maxi(bad)
  if (bad > 0) then
    call par_stop("list_geomorph: the class fractions of " // namemap // " must be >= 0 and sum to 1 " &
                  // "(within 1e-3) in every cell with soil (sd > 0)")
  end if
end subroutine


logical function init_composition_given(nc, frac0, fnmap) result(given)
  integer, intent(in) :: nc
  real, intent(in) :: frac0(:)
  character(len=*), intent(in) :: fnmap(:)
  if (nc < 0) continue
  given = (frac0(1) > -9000.0 .or. len_trim(fnmap(1)) > 0)
end function


!----------------------------------------------------------------------
! 交換層の初期の領域平均の組成(分布ファイルで与えたとき。入力の土層厚 g%sd が正の有効セル。決定的な
! 総和。init の中で、復元の前に呼ぶ = 再開でも同じ値)
!----------------------------------------------------------------------
subroutine domain_mean_composition(g, s, nc, fmean)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: nc
  real, intent(out) :: fmean(:)
  real(real64), allocatable :: rows(:,:)
  real(real64) :: tot(1:nbmixmax + 1)
  integer :: i, j, kc

  allocate(rows(dcp%js:dcp%je, 1:nc+1), source = 0.0_real64)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (allocated(g%sd)) then
        if (g%sd(i,j) <= 0.0) cycle
      end if
      rows(j,1:nc) = rows(j,1:nc) + real(s%bmf(i,j,1:nc), real64)
      rows(j,nc+1) = rows(j,nc+1) + 1.0_real64
    end do
  end do
  do kc = 1, nc + 1
    call par_sum_rows(rows(:,kc), tot(kc))
  end do
  if (tot(nc+1) > 0.0_real64) then
    fmean(1:nc) = real(tot(1:nc) / tot(nc+1))
  else
    fmean(1:nc) = 1.0 / nc
  end if
end subroutine


!----------------------------------------------------------------------
! 終了処理: 保存と台帳(粒径階ごとの収支)
!----------------------------------------------------------------------
module subroutine dispose_bedmix(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64) :: v1(1:nbmixmax), vf, vo, res, vx, hs1, ves, vin, vin2, vo1, vo2, vo4, vrk, vsk
  real(real64) :: vdb, hk1(1:nbmixmax)
  integer :: kc
  integer :: nsel(2)
  character(len=512) :: msg
  character(len=96) :: tail

  if (p%f_state_save > 0) call save_bedmix(gm, p, s)
  ! 台帳の値は指数 3 桁の書式(esw.de3)。es16.9 は指数が 3 桁の値(1e-245 など)で E を落とし、表示が
  ! 6.946728363-245 のようになって数として読めない(§123.7)
  call bmix_stock(gm, g, s, v1)
  vx = 0.0_real64
  if (gm%bmx%susp) then
    call par_sum_rows(gm%bmx%exrow, vx)
    vx = vx / real(gm%wrk%ainv, real64) / real(gm%poroi, real64)
  end if
  do kc = 1, gm%bmx%nc
    call par_sum_rows(gm%bmx%feedrow(:,kc), vf)
    call par_sum_rows(gm%bmx%voutrow(:,kc), vo)
    res = v1(kc) - (gm%bmx%v0(kc) + vf - vo)
    write(msg, '(a,i0,a,es12.5,a,4(a,es17.9e3),a)') "geomorph: bed mixture ledger class ", kc, " (d = ", &
          gm%bmx%d(kc), " m): stock", " initial ", gm%bmx%v0(kc), " final ", v1(kc), " feed ", vf, &
          " out ", vo, " m3 (solid)"
    call par_info(trim(msg))
    if (allocated(gm%bmx%rfrock)) then
      ! 崩落(段 2b。§123): 基岩から出て土層に加わった分と、海セルへ落ちた分
      call par_sum_rows(gm%bmx%rfrock(:,kc), vrk)
      vrk = vrk / real(gm%wrk%ainv, real64) / real(gm%poroi, real64)
      call par_sum_rows(gm%bmx%rfsea(:,kc), vsk)
      res = res - vrk + vsk
      write(msg, '(a,i0,a,es17.9e3,a,es17.9e3,a)') "geomorph: bed mixture ledger class ", kc, &
            " rockfall: from bedrock ", vrk, " to sea cells ", vsk, " m3 (solid)"
      call par_info(trim(msg))
    end if
    if (gm%bmx%susp .and. kc == 1) then
      ! 浮遊砂へ出た分(巻き上げ − 沈降。河床の側の重み)を収支に含める(§122)
      res = res + vx
      write(msg, '(a,es17.9e3,a)') "geomorph: bed mixture ledger class 1 to suspended load (pickup - deposition) ", &
            vx, " m3 (solid, bed side)"
      call par_info(trim(msg))
      write(msg, '(a,es13.5e3,a)') "geomorph: bed mixture ledger class 1 residual ", res, &
            " m3 (final - initial - feed + out + to suspended load" // trim(merge(" - from bedrock + to sea)", &
            ")                        ", allocated(gm%bmx%rfrock)))
    else
      tail = " m3 (final - initial - feed + out"
      if (allocated(gm%bmx%rfrock)) tail = trim(tail) // " - from bedrock + to sea"
      if (gm%bmx%debris) then
        ! 土石流へ出た分(侵食・流動化 − 堆積。河床の側の重み)を収支に含める(§139)
        call par_sum_rows(gm%bmx%dbxrow(:,kc), vdb)
        vdb = vdb / real(gm%wrk%ainv, real64) / real(gm%poroi, real64)
        res = res + vdb
        write(msg, '(a,i0,a,es17.9e3,a)') "geomorph: bed mixture ledger class ", kc, &
              " to debris flow (entrainment + fluidization - deposition) ", vdb, " m3 (solid, bed side)"
        call par_info(trim(msg))
        tail = trim(tail) // " + to debris flow"
      end if
      write(msg, '(a,i0,a,es13.5e3,a)') "geomorph: bed mixture ledger class ", kc, " residual ", res, &
            trim(tail) // ")"
    end if
    call par_info(trim(msg))
  end do
  ! 浮遊砂(粒径階 1)の台帳: 在庫 Σ hs·gv·wfrac·A、浮遊砂の側で数えた交換、系外との出入り(advect_scalar・
  ! 水位規定セルの記録場 s%hsx)。巻き上げと沈降の河床の側と浮遊砂の側は morfac = 1 で一致する(§122)
  if (gm%bmx%susp) then
    call bmix_hs_stock(gm, g, s, hs1)
    call par_sum_rows(gm%bmx%esrow, ves)
    call par_sum_rows(s%hsx(:,3), vin)
    call par_sum_rows(s%hsx(:,5), vin2)
    call par_sum_rows(s%hsx(:,1), vo1)
    call par_sum_rows(s%hsx(:,2), vo2)
    call par_sum_rows(s%hsx(:,4), vo4)
    vin = vin + vin2
    vo = vo1 + vo2 + vo4
    res = hs1 - (gm%bmx%hs0 + ves + vin - vo)
    write(msg, '(a,5(a,es17.9e3),a)') "geomorph: suspended load (class 1) ledger:", " stock initial ", gm%bmx%hs0, &
          " final ", hs1, " pickup - deposition ", ves, " in ", vin, " out ", vo, " m3 (solid)"
    call par_info(trim(msg))
    write(msg, '(a,es13.5e3,a)') "geomorph: suspended load (class 1) ledger residual ", res, &
          " m3 (final - initial - (pickup - deposition) - in + out)"
    call par_info(trim(msg))
  end if
  ! 土石流の流れの土砂の粒径階ごとの台帳(§139): 在庫 Σ hsk·gv·wfrac·A、流れの側で数えた河床との交換、
  ! 系外との出入り(advect_scalar・水位規定セルの記録場 s%hskx)
  if (gm%bmx%debris) then
    call bmix_hsk_stock(gm, g, s, hk1)
    do kc = 1, gm%bmx%nc
      call par_sum_rows(gm%bmx%dbsrow(:,kc), ves)
      call par_sum_rows(s%hskx(:,3,kc), vin)
      call par_sum_rows(s%hskx(:,5,kc), vin2)
      call par_sum_rows(s%hskx(:,1,kc), vo1)
      call par_sum_rows(s%hskx(:,2,kc), vo2)
      call par_sum_rows(s%hskx(:,4,kc), vo4)
      vin = vin + vin2
      vo = vo1 + vo2 + vo4
      res = hk1(kc) - (gm%bmx%hk0(kc) + ves + vin - vo)
      write(msg, '(a,i0,a,5(a,es17.9e3),a)') "geomorph: debris-flow solids ledger class ", kc, ":", &
            " stock initial ", gm%bmx%hk0(kc), " final ", hk1(kc), " from bed ", ves, " in ", vin, " out ", vo, &
            " m3 (solid)"
      call par_info(trim(msg))
      write(msg, '(a,i0,a,es13.5e3,a)') "geomorph: debris-flow solids ledger class ", kc, " residual ", res, &
            " m3 (final - initial - from bed - in + out)"
      call par_info(trim(msg))
    end do
    if (gm%bmx%nhneg > 0) then
      call par_warn("geomorph: debris-flow deposition used the exchange-layer composition in " &
                    // itoa(gm%bmx%nhneg) // " cell-updates (the class columns of the flow summed to <= 0)")
    end if
    if (gm%f_dbsel > 0) then
      ! 侵食を動ける粒径階に限った数(§143): 動けない粒径階があって侵食を減らした数と、そのうち交換層にある
      ! 動ける粒径階の量で頭打ちにした数。全ランクの合計(整数和は厳密。判定は namelist 由来で全ランク同一 =
      ! collective 安全)
      nsel(1) = gm%bmx%nselk
      nsel(2) = gm%bmx%nsell
      call par_allreduce_sumi(nsel)
      call par_info("geomorph: debris-law erosion was reduced to the movable classes in " // itoa(nsel(1)) &
                    // " cell-updates (f_dbsel=" // itoa(gm%f_dbsel) // ")")
      if (nsel(2) > 0) then
        call par_info("geomorph: debris-law erosion of the movable classes was capped by their content in the " &
                      // "exchange layer in " // itoa(nsel(2)) &
                      // " cell-updates (shorten dt_geomorph or thicken bmix_la if frequent)")
      end if
    end if
  end if
  ! ランク局所の診断
  if (gm%bmx%nlimk > 0) then
    call par_warn("geomorph: bed mixture class supply limiter (exchange layer) fired in " // itoa(gm%bmx%nlimk) &
                  // " cell-classes (shorten dt_geomorph or thicken bmix_la if frequent)")
  end if
  if (gm%bmx%nclip > 0) then
    call par_warn("geomorph: bed mixture dzmax clip fired on " // itoa(gm%bmx%nclip) // " edges")
  end if
  if (gm%bmx%vclip > 0.0) then
    call par_warn("geomorph: bed mixture rounding clip moved " // rtoa(gm%bmx%vclip) // " m3 (bulk)")
  end if
  if (gm%f_fixation > 0 .and. gm%bmx%nfix > 0) then
    call par_info("geomorph: bed mixture fixation raised the class thresholds on " // itoa(gm%bmx%nfix) // " fluxes")
  end if
end subroutine


!----------------------------------------------------------------------
! 最初の更新の頭: 河道平面積率の写しと初期の在庫(台帳)。chn は swflow の init で確保されるので、
! geomorph の init ではなくここで取る
!----------------------------------------------------------------------
subroutine bmix_first_step(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  if (chn%have_width) allocate(gm%bmx%wf, source = chn%wfrac)
  call bmix_stock(gm, g, s, gm%bmx%v0)
  gm%bmx%stock0 = .true.
  ! 浮遊砂の在庫(段 2。§122): ここから系外との出入りを数え直す(それまでの輸送の分は在庫に含まれる)
  if (gm%bmx%susp) then
    call bmix_hs_stock(gm, g, s, gm%bmx%hs0)
    s%hsx(:,:) = 0.0_real64
  end if
  ! 土石流の流れの土砂の粒径階ごとの在庫(§139): 同じく、ここから系外との出入りを数え直す
  if (gm%bmx%debris) then
    call bmix_hsk_stock(gm, g, s, gm%bmx%hk0)
    s%hskx(:,:,:) = 0.0_real64
  end if
end subroutine


!----------------------------------------------------------------------
! 土石流の流れの土砂の粒径階ごとの在庫 Σ hsk·gv·wfrac·A(固体 m3。全域。決定的な総和。bmix_hs_stock の
! 粒径階版。§139)
!----------------------------------------------------------------------
subroutine bmix_hsk_stock(gm, g, s, v)
  type(t_geomorph), intent(in) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64), intent(out) :: v(:)
  real(real64), allocatable :: rows(:,:)
  integer :: i, j, kc, nc
  real :: w

  nc = gm%bmx%nc
  allocate(rows(dcp%js:dcp%je, 1:nc), source = 0.0_real64)
  !$omp parallel do schedule(static) private(i, j, kc, w) &
  !$omp   default(none) shared(dcp, g, gm, nc, rows, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      w = 1.0
      if (allocated(gm%bmx%wf)) w = gm%bmx%wf(i,j)
      do kc = 1, nc
        rows(j,kc) = rows(j,kc) + real(s%hsk(i,j,kc), real64) * real(s%gv(i,j), real64) * real(w, real64)
      end do
    end do
  end do
  !$omp end parallel do
  v(:) = 0.0_real64
  do kc = 1, nc
    call par_sum_rows(rows(:,kc), v(kc))
    v(kc) = v(kc) * real(g%dx, real64) * real(g%dy, real64)
  end do
end subroutine


!----------------------------------------------------------------------
! 浮遊砂(粒径階 1)の在庫 Σ hs·gv·wfrac·A(固体 m3。全域。決定的な総和。advect_scalar の記録場と同じ重み)
!----------------------------------------------------------------------
subroutine bmix_hs_stock(gm, g, s, v)
  type(t_geomorph), intent(in) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64), intent(out) :: v
  real(real64), allocatable :: rows(:)
  integer :: i, j
  real :: w

  allocate(rows(dcp%js:dcp%je), source = 0.0_real64)
  !$omp parallel do schedule(static) private(i, j, w) &
  !$omp   default(none) shared(dcp, g, gm, rows, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      w = 1.0
      if (allocated(gm%bmx%wf)) w = gm%bmx%wf(i,j)
      rows(j) = rows(j) + real(s%hs(i,j), real64) * real(s%gv(i,j), real64) * real(w, real64)
    end do
  end do
  !$omp end parallel do
  call par_sum_rows(rows, v)
  v = v * real(g%dx, real64) * real(g%dy, real64)
end subroutine


!----------------------------------------------------------------------
! 粒径階ごとの在庫(固体体積 m3。全域。決定的な総和)
!----------------------------------------------------------------------
subroutine bmix_stock(gm, g, s, v)
  type(t_geomorph), intent(in) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64), intent(out) :: v(:)
  real(real64), allocatable :: rows(:,:)
  integer :: i, j, kc, nc
  real :: le, ls, w

  nc = gm%bmx%nc
  allocate(rows(dcp%js:dcp%je, 1:nc), source = 0.0_real64)
  !$omp parallel do schedule(static) private(i, j, kc, le, ls, w) &
  !$omp   default(none) shared(dcp, g, gm, s, nc, rows)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      le = min(gm%bmx%la, max(s%sd(i,j), 0.0))
      ls = max(s%sd(i,j), 0.0) - le
      w = 1.0
      if (allocated(gm%bmx%wf)) w = gm%bmx%wf(i,j)
      do kc = 1, nc
        rows(j,kc) = rows(j,kc) + real((le * s%bmf(i,j,kc) + ls * gm%bmx%fs(i,j,kc)) * w, real64)
      end do
    end do
  end do
  !$omp end parallel do
  v(:) = 0.0_real64
  do kc = 1, nc
    call par_sum_rows(rows(:,kc), v(kc))
    v(kc) = v(kc) / real(gm%wrk%ainv, real64) / real(gm%poroi, real64)
  end do
end subroutine


!----------------------------------------------------------------------
! 私有 save(geomorph_bedmix.dat。見出し = 粒径階の数と粒径・L_a。書き並びは restore と同時に更新)
!----------------------------------------------------------------------
subroutine save_bedmix(gm, p, s)
  type(t_geomorph), intent(in) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer :: un, kc

  un = -1
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/geomorph_bedmix.dat', form='unformatted', status='replace')
    write(un) gm%bmx%nc
    write(un) gm%bmx%d(1:gm%bmx%nc), gm%bmx%la
  end if
  do kc = 1, gm%bmx%nc
    call restart_write_cell(un, s%bmf(:,:,kc))
  end do
  do kc = 1, gm%bmx%nc
    call restart_write_cell(un, gm%bmx%fs(:,:,kc))
  end do
  ! 土石流との併用(§139): 末尾に粒径階の数の印と、流れの土砂の粒径階ごとの柱 N 面を足す。併用しない計算の
  ! 保存には書かない(以前と同じバイト列。読む側は印の有無で分ける)
  if (gm%bmx%debris) then
    if (is_root) write(un) gm%bmx%nc
    do kc = 1, gm%bmx%nc
      call restart_write_cell(un, s%hsk(:,:,kc))
    end do
  end if
  if (is_root) close(un)
end subroutine


subroutine restore_bedmix(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  character(:), allocatable :: fname
  logical :: found
  integer :: un, kc, ncr, bad, nhk, ios
  real :: dr(1:nbmixmax), lar
  real, allocatable :: hk(:,:,:)

  fname = trim(p%dir_save)//'/geomorph_bedmix.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("geomorph: mixed-size bed state file not found (was f_bedmix enabled when saving): " // fname)
  end if
  un = -1
  bad = 0
  if (is_root) then
    open(newunit=un, file=fname, form='unformatted', status='old')
    read(un) ncr
    if (ncr /= gm%bmx%nc) then
      bad = 1
    else
      read(un) dr(1:ncr), lar
      if (any(abs(dr(1:ncr) - gm%bmx%d(1:ncr)) > 1.0e-6 * gm%bmx%d(1:ncr)) &
          .or. abs(lar - gm%bmx%la) > 1.0e-6 * gm%bmx%la) bad = 1
    end if
  end if
  call par_allreduce_maxi(bad)
  if (bad > 0) then
    if (is_root) close(un)
    call par_stop("geomorph: the saved mixed-size bed (geomorph_bedmix.dat) has other classes (bmix_d) or " &
                  // "another exchange-layer thickness (bmix_la) than the current settings")
  end if
  do kc = 1, gm%bmx%nc
    call restart_read_cell(un, s%bmf(:,:,kc))
  end do
  do kc = 1, gm%bmx%nc
    call restart_read_cell(un, gm%bmx%fs(:,:,kc))
  end do
  ! 土石流との併用の保存(§139)は、末尾に粒径階の数の印と、流れの土砂の粒径階ごとの柱 N 面を持つ。
  ! 印がなければ(併用しない計算の保存)柱はない
  nhk = 0
  if (is_root) then
    read(un, iostat=ios) nhk
    if (ios /= 0) nhk = 0
  end if
  call par_allreduce_maxi(nhk)
  if (nhk > 0) then
    if (gm%bmx%debris) then
      do kc = 1, gm%bmx%nc
        call restart_read_cell(un, s%hsk(:,:,kc))
      end do
    else
      ! 土石流のない構成に復元した: 柱をその場の河床に、その組成で堆積させる(交互計算。§89.20)
      allocate(hk(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:gm%bmx%nc), source = 0.0)
      do kc = 1, gm%bmx%nc
        call restart_read_cell(un, hk(:,:,kc))
      end do
      call deposit_restored_hsk(gm, g, s, hk)
    end if
  else if (gm%bmx%debris) then
    ! 柱のない保存(流れの土砂のない計算か、混合粒径 + 浮遊砂の計算)を土石流との併用で復元した:
    ! 復元した hs は粒径階 1(浮遊砂は粒径階 1。§122)
    s%hsk(:,:,1) = s%hs(:,:)
  end if
  if (is_root) close(un)
end subroutine


!----------------------------------------------------------------------
! 復元した流れの土砂の粒径階ごとの柱の堆積(§139。土石流のない混合粒径の構成に、土石流との併用の保存を
! 復元したときだけ呼ばれる。単一粒径の deposit_restored_hs(§89.20)の粒径階版)。
!   柱 hk をその場の河床に、その組成で堆積させる(z・sd += Σ hk/(1 − λ)。交換層に入り、Hirano の界面の
!   規則で下層へ)。浮遊砂(f_suspend)のある構成では、粒径階 1 は浮遊砂として流れに残し(hs = 粒径階 1 の
!   柱)、粒径階 2 以上だけを堆積させる。固体の台帳 Σ hs + (1 − λ) Σ z は変えない。
!   堆積した固体の体積は行部分和(real64 → par_sum_rows = 決定的)で表示する。組成のハロは呼び出し側
!   (init_bedmix)が交換する
!----------------------------------------------------------------------
subroutine deposit_restored_hsk(gm, g, s, hk)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: hk(dcp%ish:, dcp%jsh:, 1:)
  integer :: i, j, kc, nc, k1
  real :: dz, dsum, sd0, le, vc
  real :: a(1:nbmixmax), fa(1:nbmixmax), fb(1:nbmixmax), dk(1:nbmixmax)
  real(real64) :: vtot
  real(real64), allocatable :: vrow(:)
  character(len=32) :: buf

  nc = gm%bmx%nc
  k1 = 1
  if (gm%f_suspend > 0) k1 = 2
  allocate(vrow(dcp%js:dcp%je), source = 0.0_real64)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      ! 柱は符号つきのまま積む(移流の MUSCL で丸めの水準の負の柱ができうる。正の分だけを積むと、その分だけ
      ! 粒径階ごとの総量が合わなくなる)。負の内容は bmix_update が 0 に丸める
      dk(1:nc) = 0.0
      do kc = k1, nc
        dk(kc) = hk(i,j,kc)
      end do
      dsum = sum(dk(1:nc))
      if (k1 == 2) then
        s%hs(i,j) = hk(i,j,1)
      else
        s%hs(i,j) = 0.0
      end if
      if (all(dk(1:nc) == 0.0)) cycle
      ! 家屋の空隙率(fn_gv)のセルは、空隙の柱 hk の固体を gv 倍でセル全体に均す(§148.4)
      if (g%gv_active) then
        dk(1:nc) = dk(1:nc) * s%gv(i,j)
        dsum = dsum * s%gv(i,j)
      end if
      dz = dsum * gm%poroi
      sd0 = max(s%sd(i,j), 0.0)
      if (sd0 + dz <= 0.0) cycle                 ! 土層のないセルの、丸めの水準の負の柱は捨てる
      le = min(gm%bmx%la, sd0)
      fa(1:nc) = s%bmf(i,j,1:nc)
      fb(1:nc) = gm%bmx%fs(i,j,1:nc)
      a(1:nc) = le * fa(1:nc) + dk(1:nc) * gm%poroi
      call bmix_update(nc, gm%bmx%la, sd0, dz, a, fa, fb, vc)
      s%bmf(i,j,1:nc) = fa(1:nc)
      gm%bmx%fs(i,j,1:nc) = fb(1:nc)
      s%z(i,j) = s%z(i,j) + dz
      s%e(i,j) = s%z(i,j) + s%h(i,j)
      s%sd(i,j) = s%sd(i,j) + dz
      vrow(j) = vrow(j) + real(dsum, real64) * real(g%dx * g%dy, real64)
    end do
  end do
  call par_sum_rows(vrow, vtot)
  call par_halo_cell(s%z)
  call par_halo_cell(s%e)
  call par_halo_cell(s%sd)
  call par_halo_cell(s%hs)
  if (vtot > 0.0_real64) then
    write(buf, '(es16.8)') vtot
    call par_info("geomorph: the restored flow carried solids in class columns but no debris flow runs here; " &
                  // "deposited " // trim(adjustl(buf)) // " m3 (solid) on the bed in place with their composition" &
                  // trim(merge(" (class 1 stays in the flow as suspended load)", &
                                "                                              ", k1 == 2)))
  end if
end subroutine


!----------------------------------------------------------------------
! 交換層の平均粒径 d_m = Σ F_k d_k(帯±ハロ。組成のハロは最新であること)
!----------------------------------------------------------------------
subroutine bmix_update_dm(gm, s)
  type(t_geomorph), intent(in) :: gm
  type(t_state), intent(inout) :: s
  integer :: i, j, kc
  real :: dm

  !$omp parallel do schedule(static) private(i, j, kc, dm) &
  !$omp   default(none) shared(dcp, gm, s)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      dm = 0.0
      do kc = 1, gm%bmx%nc
        dm = dm + s%bmf(i,j,kc) * gm%bmx%d(kc)
      end do
      s%bmdm(i,j) = dm
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 掃流砂の 1 ステップ(混合粒径版。calc_fluvial の写し)
!   ループ 1 の判定・水理量・河岸面の遮断・定着・通過幅・開境界の扱いは calc_fluvial と同じ。
!   calc_fluvial のループ 1 を変えるときはこちらも同じく変えること(plan §4 の保守の約束)
!----------------------------------------------------------------------
module subroutine calc_fluvial_bmix(gm, p, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt, kc, nc, iu, ju
  real :: ue, vve, hhe, rne, base, taus, tsc, tsce, qbs, gq, sdze, winvd, afx, dze, capk
  real :: dxv, dyv, dirp0, dirp, ubar, vbar, re, gam, dme
  real :: gqk(1:nbmixmax)
  integer :: nclip, nfix
  logical :: okc, okbank, ssh

  nc = gm%bmx%nc
  nclip = 0
  nfix = 0
  ssh = slope_shear_on()
  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)

  ! --- ステップ頭のハロ交換(calc_fluvial と同じ理由) ---
  call par_halo_cell(s%h)
  call par_halo_cell(s%u)
  call par_halo_cell(s%v)
  call par_halo_cell(s%vv)
  if (gm%flv%f_sec) then
    call eval_secflow_bmix(gm, p, g, s)
    call par_halo_cell(gm%flv%rsec)
  end if
  ! 交換層の平均粒径(帯±ハロ。組成のハロは前回の適用・給砂の末尾で交換済み)
  call bmix_update_dm(gm, s)

  ! --- ループ1: エッジの粒径階ごとの掃流砂フラックス(各成分の書き手は一意) ---
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) reduction(+: nclip, nfix) &
  !$omp   private(i, j, k, in, jn, kc, iu, ju, okc, okbank, ue, vve, hhe, rne, base, taus, tsc, tsce, &
  !$omp           qbs, gq, sdze, winvd, afx, dxv, dyv, dirp0, dirp, ubar, vbar, re, gam, dme, gqk, dze, capk) &
  !$omp   default(none) shared(dcp, jt, g, nc, s, p, gm, ssh, chn, dts, bcs)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      okc = (g%sw(i,j) <= 0)
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        gqk(1:nc) = 0.0
        if (okc .and. g%x(in,jn) > 0) then
          if (g%sw(in,jn) <= 0) then
            okbank = .true.
            if (g%bank_active) then
              okbank = ((g%rw(i,j) > 0) .eqv. (g%rw(in,jn) > 0))
            end if
            vve = (s%vv(i,j) + s%vv(in,jn)) / 2
            hhe = (s%h(i,j) + s%h(in,jn)) / 2
            if (okbank .and. vve > 0.0 .and. hhe > p%dd) then
              ue = (s%u(i,j) + s%u(in,jn)) / 2 * gm%flv%ex(k) &
                 + (s%v(i,j) + s%v(in,jn)) / 2 * gm%flv%ey(k)
              hhe = max(hhe, p%dv)
              rne = (g%rn(i,j) + g%rn(in,jn)) / 2
              ! 粒径によらない部分(τ*_k = base / d_k。calc_fluvial と同じ閉じと補正)
              base = taufac_h(gm%flv, hhe) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))
              if (ssh) base = base * slope_shear_factor_e(g, s, i, j, in, jn)
              ! 遮蔽係数の d_m は両セルの平均。片側の土層厚が 0(岩盤・固定床)ならもう片側(plan §3.2)
              if (s%sd(i,j) <= 0.0) then
                dme = s%bmdm(in,jn)
              else if (s%sd(in,jn) <= 0.0) then
                dme = s%bmdm(i,j)
              else
                dme = 0.5 * (s%bmdm(i,j) + s%bmdm(in,jn))
              end if
              ! 向きの補正のうち粒径階によらない部分(t̂ + r n̂ の射影)
              if (gm%flv%f_dir) then
                ubar = (s%u(i,j) + s%u(in,jn)) / 2
                vbar = (s%v(i,j) + s%v(in,jn)) / 2
                dxv = ubar / vve
                dyv = vbar / vve
                if (gm%flv%f_sec) then
                  re = (gm%flv%rsec(i,j) + gm%flv%rsec(in,jn)) / 2
                  dxv = dxv - re * vbar / vve
                  dyv = dyv + re * ubar / vve
                end if
                dirp0 = dxv * gm%flv%ex(k) + dyv * gm%flv%ey(k)
              else
                dirp0 = ue / vve
              end if
              sdze = 0.0
              do kc = 1, nc
                taus = base / gm%bmx%d(kc)
                tsc = gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme)
                if (taus <= tsc) cycle
                dirp = dirp0
                if (gm%flv%f_dir .and. gm%flv%f_slope) then
                  gam = gm%flv%gcoef * sqrt(tsc / taus)
                  dirp = dirp - gam * (s%z(in,jn) - s%z(i,j)) * gm%flv%rdist(k)
                end if
                if (dirp == 0.0) cycle
                qbs = bmix_qbs(gm%f_qbform, taus, tsc)
                gq = qbs * gm%bmx%qc(kc) * dirp * gm%flv%wl(k)
                ! 河岸面の遮断(§84.2)と供給側(風上)
                if (gq > 0.0) then
                  if (s%h(i,j) <= p%dd .or. s%z(in,jn) >= s%z(i,j) + s%h(i,j)) gq = 0.0
                  iu = i
                  ju = j
                else
                  if (s%h(in,jn) <= p%dd .or. s%z(i,j) >= s%z(in,jn) + s%h(in,jn)) gq = 0.0
                  iu = in
                  ju = jn
                end if
                if (gq == 0.0) cycle
                ! 利用可能率 = 供給側の交換層の粒径階の割合(芦田・道上 式 (32) の p_i)
                gq = gq * s%bmf(iu,ju,kc)
                ! 定着(§84.6): 供給側の定着度で粒径階の限界を τ*c,k (1 + c_τ a) に上げる
                if (gm%f_fixation > 0 .and. gq /= 0.0) then
                  afx = s%fx(iu,ju)
                  if (afx > 0.0) then
                    tsce = tsc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (bmix_qbs(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    nfix = nfix + 1
                  end if
                end if
                ! 通過幅係数と動的振り替えの表(水と同じ。calc_fluvial と同じ)
                if (chn%have_frw) gq = gq * chn%frw(k, i+die(k), j+dje(k))
                if (chn%have_fwd) gq = gq * chn%fwd(k, i+die(k), j+dje(k))
                if (chn%have_gvw) gq = gq * gv_edge(s, i, j, in, jn)   ! 家屋の空隙率の辺の通過率 φ(§148.4)
                ! 可動層クランプ(calc_fluvial と同じ。粒径階版): 供給側の交換層にある粒径階 k の量
                ! L_e F_k を超える流出をこのエッジ単独で起こさない(複数エッジの同時流出の超過は
                ! apply_edge_flux_bmix の粒径階ごとの供給量制限が受ける)
                winvd = 1.0
                if (chn%have_width) winvd = 1.0 / chn%wfrac(iu,ju)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                capk = min(gm%bmx%la, max(s%sd(iu,ju), 0.0)) * s%bmf(iu,ju,kc)
                if (capk <= 0.0) then
                  gq = 0.0
                  dze = 0.0
                else if (dze > capk) then
                  gq = gq * (capk / dze)
                  dze = capk
                end if
                sdze = sdze + dze
                gqk(kc) = gq
              end do
              ! 変動上限(全粒径階の和で。流量段階のクリップ = 保存則は保つ)
              if (sdze > gm%dzmax) then
                gqk(1:nc) = gqk(1:nc) * (gm%dzmax / sdze)
                nclip = nclip + 1
              end if
            end if
          end if
        end if
        gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) = gqk(1:nc)
        gm%wrk%q(k, i+die(k), j+dje(k)) = 0.0          ! 等移動度の流束(側岸侵食が足す)
      end do

      ! --- 開境界面(流出は自セルの組成で容量輸送。流入は 0 を書き、容量給砂は feed_pass_bmix) ---
      if (bcs%have_open_bc .and. okc) then
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) > 0) cycle
          if (.not. bc_open_face(in, jn)) cycle
          gqk(1:nc) = 0.0
          vve = s%vv(i,j)
          hhe = s%h(i,j)
          if (vve > 0.0 .and. hhe > p%dd) then
            ue = s%u(i,j) * gm%flv%ex(k) + s%v(i,j) * gm%flv%ey(k)   ! 正 = 域外へ
            if (ue > 0.0 .and. .not. bc_inflow_nooutflow(i, j, in, jn)) then
              hhe = max(hhe, p%dv)
              rne = g%rn(i,j)
              base = taufac_h(gm%flv, hhe) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))
              if (ssh) base = base * slope_shear_factor(g, s, i, j)
              dme = s%bmdm(i,j)
              winvd = 1.0
              if (chn%have_width) winvd = 1.0 / chn%wfrac(i,j)
              sdze = 0.0
              do kc = 1, nc
                taus = base / gm%bmx%d(kc)
                tsc = gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme)
                if (taus <= tsc) cycle
                qbs = bmix_qbs(gm%f_qbform, taus, tsc)
                gq = qbs * gm%bmx%qc(kc) * (ue / vve) * gm%flv%wl(k) * s%bmf(i,j,kc)
                if (gm%f_fixation > 0 .and. gq > 0.0) then
                  afx = s%fx(i,j)
                  if (afx > 0.0) then
                    tsce = tsc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (bmix_qbs(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    nfix = nfix + 1
                  end if
                end if
                if (chn%have_gvw) gq = gq * s%gv(i,j)   ! 家屋の空隙率: 枠の面は自セルの空隙率(§148.4)
                ! 流出: 供給側 = 自セルの可動層クランプ(粒径階版)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                capk = min(gm%bmx%la, max(s%sd(i,j), 0.0)) * s%bmf(i,j,kc)
                if (dze > capk) then
                  gq = gq * (max(capk, 0.0) / dze)
                  dze = max(capk, 0.0)
                end if
                sdze = sdze + dze
                gqk(kc) = gq
              end do
              if (sdze > gm%dzmax) then
                gqk(1:nc) = gqk(1:nc) * (gm%dzmax / sdze)
                nclip = nclip + 1
              end if
            end if
          end if
          ! 格納は所有者正準の向き(calc_fluvial と同じ)
          gm%bmx%qk(ke(k), i+die(k), j+dje(k), 1:nc) = sign_e(k) * gqk(1:nc)
          gm%wrk%q(ke(k), i+die(k), j+dje(k)) = 0.0
        end do
      end if
    end do
  end do
  !$omp end parallel do

  ! --- 側方 Neumann の辺(粒径階ごとに内側の流束を写す) ---
  if (bcs%have_open_bc) call neumann_bed_pass_bmix(gm, g)
  ! --- 容量給砂は apply_edge_flux_bmix の中で、粒径階ごとの供給量制限の後に作る(feed_pass_bmix。§123.7) ---
  ! --- 側岸侵食(等移動度の流束として wrk%q に加算。脚部の τ* は代表粒径 gm%d50) ---
  if (gm%f_berode > 0) call bank_edge_pass(gm, p, g, s, dts)
  ! --- 粒径階ごとの供給量制限 → 発散 → z・sd と交換層・下層の更新 ---
  call apply_edge_flux_bmix(gm, g, s, dts, .true., p)

  gm%bmx%nclip = gm%bmx%nclip + nclip
  gm%bmx%nfix = gm%bmx%nfix + nfix
end subroutine


!----------------------------------------------------------------------
! calc_fluvial_bmix の写し: 芦田・道上 (1972) の有効掃流力(f_taupart = 2。§121)
!   式 (32) の先頭の τ*ei^(3/2) を式 (11) の u*e で求める = エッジごとに d = d_m で taueff_fac = (u*e/u*)^3 を
!   1 回求め、全粒径階の流束に掛ける(閾値・遮蔽係数・向きの係数は全 τ* のまま。d_m は原典に書かれて
!   いない ENCflow の選択。§121.2)。calc_fluvial_bmix との違いは fte を求める 2 か所と、それを掛ける 2 行だけ。
!   calc_fluvial_bmix のループ 1 を変えるときは、ここも同じく変える
!----------------------------------------------------------------------
module subroutine calc_fluvial_bmix_te(gm, p, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt, kc, nc, iu, ju
  real :: ue, vve, hhe, rne, base, taus, tsc, tsce, qbs, gq, sdze, winvd, afx, dze, capk
  real :: dxv, dyv, dirp0, dirp, ubar, vbar, re, gam, dme, fte
  real :: gqk(1:nbmixmax)
  integer :: nclip, nfix
  logical :: okc, okbank, ssh

  nc = gm%bmx%nc
  nclip = 0
  nfix = 0
  ssh = slope_shear_on()
  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)

  ! --- ステップ頭のハロ交換(calc_fluvial と同じ理由) ---
  call par_halo_cell(s%h)
  call par_halo_cell(s%u)
  call par_halo_cell(s%v)
  call par_halo_cell(s%vv)
  if (gm%flv%f_sec) then
    call eval_secflow_bmix(gm, p, g, s)
    call par_halo_cell(gm%flv%rsec)
  end if
  ! 交換層の平均粒径(帯±ハロ。組成のハロは前回の適用・給砂の末尾で交換済み)
  call bmix_update_dm(gm, s)

  ! --- ループ1: エッジの粒径階ごとの掃流砂フラックス(各成分の書き手は一意) ---
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) reduction(+: nclip, nfix) &
  !$omp   private(i, j, k, in, jn, kc, iu, ju, okc, okbank, ue, vve, hhe, rne, base, taus, tsc, tsce, &
  !$omp           qbs, gq, sdze, winvd, afx, dxv, dyv, dirp0, dirp, ubar, vbar, re, gam, dme, fte, gqk, dze, capk) &
  !$omp   default(none) shared(dcp, jt, g, nc, s, p, gm, ssh, chn, dts, bcs)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      okc = (g%sw(i,j) <= 0)
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        gqk(1:nc) = 0.0
        if (okc .and. g%x(in,jn) > 0) then
          if (g%sw(in,jn) <= 0) then
            okbank = .true.
            if (g%bank_active) then
              okbank = ((g%rw(i,j) > 0) .eqv. (g%rw(in,jn) > 0))
            end if
            vve = (s%vv(i,j) + s%vv(in,jn)) / 2
            hhe = (s%h(i,j) + s%h(in,jn)) / 2
            if (okbank .and. vve > 0.0 .and. hhe > p%dd) then
              ue = (s%u(i,j) + s%u(in,jn)) / 2 * gm%flv%ex(k) &
                 + (s%v(i,j) + s%v(in,jn)) / 2 * gm%flv%ey(k)
              hhe = max(hhe, p%dv)
              rne = (g%rn(i,j) + g%rn(in,jn)) / 2
              ! 粒径によらない部分(τ*_k = base / d_k。calc_fluvial と同じ閉じと補正)
              base = taufac_h(gm%flv, hhe) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))
              if (ssh) base = base * slope_shear_factor_e(g, s, i, j, in, jn)
              ! 遮蔽係数の d_m は両セルの平均。片側の土層厚が 0(岩盤・固定床)ならもう片側(plan §3.2)
              if (s%sd(i,j) <= 0.0) then
                dme = s%bmdm(in,jn)
              else if (s%sd(in,jn) <= 0.0) then
                dme = s%bmdm(i,j)
              else
                dme = 0.5 * (s%bmdm(i,j) + s%bmdm(in,jn))
              end if
              ! 有効掃流力(§121): 粒径階によらない比 (u*e/u*)^3(d = d_m)
              fte = 1.0
              if (dme > 0.0) fte = taueff_fac(p%gg, rne, hhe, base / dme, dme)
              ! 向きの補正のうち粒径階によらない部分(t̂ + r n̂ の射影)
              if (gm%flv%f_dir) then
                ubar = (s%u(i,j) + s%u(in,jn)) / 2
                vbar = (s%v(i,j) + s%v(in,jn)) / 2
                dxv = ubar / vve
                dyv = vbar / vve
                if (gm%flv%f_sec) then
                  re = (gm%flv%rsec(i,j) + gm%flv%rsec(in,jn)) / 2
                  dxv = dxv - re * vbar / vve
                  dyv = dyv + re * ubar / vve
                end if
                dirp0 = dxv * gm%flv%ex(k) + dyv * gm%flv%ey(k)
              else
                dirp0 = ue / vve
              end if
              sdze = 0.0
              do kc = 1, nc
                taus = base / gm%bmx%d(kc)
                tsc = gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme)
                if (taus <= tsc) cycle
                dirp = dirp0
                if (gm%flv%f_dir .and. gm%flv%f_slope) then
                  gam = gm%flv%gcoef * sqrt(tsc / taus)
                  dirp = dirp - gam * (s%z(in,jn) - s%z(i,j)) * gm%flv%rdist(k)
                end if
                if (dirp == 0.0) cycle
                qbs = bmix_qbs(gm%f_qbform, taus, tsc)
                gq = qbs * gm%bmx%qc(kc) * dirp * gm%flv%wl(k)
                gq = gq * fte                                    ! 有効掃流力(§121)
                ! 河岸面の遮断(§84.2)と供給側(風上)
                if (gq > 0.0) then
                  if (s%h(i,j) <= p%dd .or. s%z(in,jn) >= s%z(i,j) + s%h(i,j)) gq = 0.0
                  iu = i
                  ju = j
                else
                  if (s%h(in,jn) <= p%dd .or. s%z(i,j) >= s%z(in,jn) + s%h(in,jn)) gq = 0.0
                  iu = in
                  ju = jn
                end if
                if (gq == 0.0) cycle
                ! 利用可能率 = 供給側の交換層の粒径階の割合(芦田・道上 式 (32) の p_i)
                gq = gq * s%bmf(iu,ju,kc)
                ! 定着(§84.6): 供給側の定着度で粒径階の限界を τ*c,k (1 + c_τ a) に上げる
                if (gm%f_fixation > 0 .and. gq /= 0.0) then
                  afx = s%fx(iu,ju)
                  if (afx > 0.0) then
                    tsce = tsc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (bmix_qbs(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    nfix = nfix + 1
                  end if
                end if
                ! 通過幅係数と動的振り替えの表(水と同じ。calc_fluvial と同じ)
                if (chn%have_frw) gq = gq * chn%frw(k, i+die(k), j+dje(k))
                if (chn%have_fwd) gq = gq * chn%fwd(k, i+die(k), j+dje(k))
                if (chn%have_gvw) gq = gq * gv_edge(s, i, j, in, jn)   ! 家屋の空隙率の辺の通過率 φ(§148.4)
                ! 可動層クランプ(calc_fluvial と同じ。粒径階版): 供給側の交換層にある粒径階 k の量
                ! L_e F_k を超える流出をこのエッジ単独で起こさない(複数エッジの同時流出の超過は
                ! apply_edge_flux_bmix の粒径階ごとの供給量制限が受ける)
                winvd = 1.0
                if (chn%have_width) winvd = 1.0 / chn%wfrac(iu,ju)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                capk = min(gm%bmx%la, max(s%sd(iu,ju), 0.0)) * s%bmf(iu,ju,kc)
                if (capk <= 0.0) then
                  gq = 0.0
                  dze = 0.0
                else if (dze > capk) then
                  gq = gq * (capk / dze)
                  dze = capk
                end if
                sdze = sdze + dze
                gqk(kc) = gq
              end do
              ! 変動上限(全粒径階の和で。流量段階のクリップ = 保存則は保つ)
              if (sdze > gm%dzmax) then
                gqk(1:nc) = gqk(1:nc) * (gm%dzmax / sdze)
                nclip = nclip + 1
              end if
            end if
          end if
        end if
        gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) = gqk(1:nc)
        gm%wrk%q(k, i+die(k), j+dje(k)) = 0.0          ! 等移動度の流束(側岸侵食が足す)
      end do

      ! --- 開境界面(流出は自セルの組成で容量輸送。流入は 0 を書き、容量給砂は feed_pass_bmix) ---
      if (bcs%have_open_bc .and. okc) then
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) > 0) cycle
          if (.not. bc_open_face(in, jn)) cycle
          gqk(1:nc) = 0.0
          vve = s%vv(i,j)
          hhe = s%h(i,j)
          if (vve > 0.0 .and. hhe > p%dd) then
            ue = s%u(i,j) * gm%flv%ex(k) + s%v(i,j) * gm%flv%ey(k)   ! 正 = 域外へ
            if (ue > 0.0 .and. .not. bc_inflow_nooutflow(i, j, in, jn)) then
              hhe = max(hhe, p%dv)
              rne = g%rn(i,j)
              base = taufac_h(gm%flv, hhe) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))
              if (ssh) base = base * slope_shear_factor(g, s, i, j)
              dme = s%bmdm(i,j)
              fte = 1.0
              if (dme > 0.0) fte = taueff_fac(p%gg, rne, hhe, base / dme, dme)   ! 有効掃流力(§121)
              winvd = 1.0
              if (chn%have_width) winvd = 1.0 / chn%wfrac(i,j)
              sdze = 0.0
              do kc = 1, nc
                taus = base / gm%bmx%d(kc)
                tsc = gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme)
                if (taus <= tsc) cycle
                qbs = bmix_qbs(gm%f_qbform, taus, tsc)
                gq = qbs * gm%bmx%qc(kc) * (ue / vve) * gm%flv%wl(k) * s%bmf(i,j,kc)
                gq = gq * fte                                    ! 有効掃流力(§121)
                if (gm%f_fixation > 0 .and. gq > 0.0) then
                  afx = s%fx(i,j)
                  if (afx > 0.0) then
                    tsce = tsc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (bmix_qbs(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    nfix = nfix + 1
                  end if
                end if
                if (chn%have_gvw) gq = gq * s%gv(i,j)   ! 家屋の空隙率: 枠の面は自セルの空隙率(§148.4)
                ! 流出: 供給側 = 自セルの可動層クランプ(粒径階版)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                capk = min(gm%bmx%la, max(s%sd(i,j), 0.0)) * s%bmf(i,j,kc)
                if (dze > capk) then
                  gq = gq * (max(capk, 0.0) / dze)
                  dze = max(capk, 0.0)
                end if
                sdze = sdze + dze
                gqk(kc) = gq
              end do
              if (sdze > gm%dzmax) then
                gqk(1:nc) = gqk(1:nc) * (gm%dzmax / sdze)
                nclip = nclip + 1
              end if
            end if
          end if
          ! 格納は所有者正準の向き(calc_fluvial と同じ)
          gm%bmx%qk(ke(k), i+die(k), j+dje(k), 1:nc) = sign_e(k) * gqk(1:nc)
          gm%wrk%q(ke(k), i+die(k), j+dje(k)) = 0.0
        end do
      end if
    end do
  end do
  !$omp end parallel do

  ! --- 側方 Neumann の辺(粒径階ごとに内側の流束を写す) ---
  if (bcs%have_open_bc) call neumann_bed_pass_bmix(gm, g)
  ! --- 容量給砂は apply_edge_flux_bmix の中で、粒径階ごとの供給量制限の後に作る(feed_pass_bmix。§123.7) ---
  ! --- 側岸侵食(等移動度の流束として wrk%q に加算。脚部の τ* は代表粒径 gm%d50) ---
  if (gm%f_berode > 0) call bank_edge_pass(gm, p, g, s, dts)
  ! --- 粒径階ごとの供給量制限 → 発散 → z・sd と交換層・下層の更新 ---
  call apply_edge_flux_bmix(gm, g, s, dts, .true., p)

  gm%bmx%nclip = gm%bmx%nclip + nclip
  gm%bmx%nfix = gm%bmx%nfix + nfix
end subroutine


!----------------------------------------------------------------------
! calc_fluvial_bmix の写し: 急勾配礫床の抵抗分割の D84 を交換層の組成から求める(f_taupart = 1 で fluv_d84 を
!   与えないとき。段 2。§122)。ステップの頭にセルごとの D84(bmix_dpct)を帯±ハロで作り、エッジの値は d_m と
!   同じく両セルの平均(片側の土層厚が 0 ならもう片側)、開境界の面は自セルの値で φ(h/D84) を掛ける
!   (taufac_h の代わりに taupart_phi)。calc_fluvial_bmix との違いは D84 の場を作る数行と base の 2 か所だけ。
!   有効掃流力の写し calc_fluvial_bmix_te とは選択子(f_taupart = 1 と 2)が排他なので分けた(1 つの写しに
!   同居させると、-Ofast のコード生成が変わって有効掃流力の結果が最終桁で変わった。§122.2)。
!   calc_fluvial_bmix のループ 1 を変えるときは、ここも同じく変える
!----------------------------------------------------------------------
module subroutine calc_fluvial_bmix_tp(gm, p, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt, kc, nc, iu, ju
  real :: ue, vve, hhe, rne, base, taus, tsc, tsce, qbs, gq, sdze, winvd, afx, dze, capk
  real :: dxv, dyv, dirp0, dirp, ubar, vbar, re, gam, dme, d84e
  real :: gqk(1:nbmixmax)
  real, allocatable :: d84c(:,:)        ! セルごとの D84(帯±ハロ)
  integer :: nclip, nfix
  logical :: okc, okbank, ssh

  nc = gm%bmx%nc
  nclip = 0
  nfix = 0
  ssh = slope_shear_on()
  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)

  ! --- ステップ頭のハロ交換(calc_fluvial と同じ理由) ---
  call par_halo_cell(s%h)
  call par_halo_cell(s%u)
  call par_halo_cell(s%v)
  call par_halo_cell(s%vv)
  if (gm%flv%f_sec) then
    call eval_secflow_bmix(gm, p, g, s)
    call par_halo_cell(gm%flv%rsec)
  end if
  ! 交換層の平均粒径(帯±ハロ。組成のハロは前回の適用・給砂の末尾で交換済み)
  call bmix_update_dm(gm, s)
  ! セルごとの D84(帯±ハロ。組成のハロは交換済みなので通信は要らない。§122)
  allocate(d84c(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh))
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, d84c, nc, gm, s)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      d84c(i,j) = bmix_dpct(nc, gm%bmx%d, s%bmf(i,j,1:nc), 0.84)
    end do
  end do
  !$omp end parallel do

  ! --- ループ1: エッジの粒径階ごとの掃流砂フラックス(各成分の書き手は一意) ---
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) reduction(+: nclip, nfix) &
  !$omp   private(i, j, k, in, jn, kc, iu, ju, okc, okbank, ue, vve, hhe, rne, base, taus, tsc, tsce, &
  !$omp           qbs, gq, sdze, winvd, afx, dxv, dyv, dirp0, dirp, ubar, vbar, re, gam, dme, d84e, gqk, dze, capk) &
  !$omp   default(none) shared(dcp, jt, g, nc, s, p, gm, d84c, ssh, chn, dts, bcs)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      okc = (g%sw(i,j) <= 0)
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        gqk(1:nc) = 0.0
        if (okc .and. g%x(in,jn) > 0) then
          if (g%sw(in,jn) <= 0) then
            okbank = .true.
            if (g%bank_active) then
              okbank = ((g%rw(i,j) > 0) .eqv. (g%rw(in,jn) > 0))
            end if
            vve = (s%vv(i,j) + s%vv(in,jn)) / 2
            hhe = (s%h(i,j) + s%h(in,jn)) / 2
            if (okbank .and. vve > 0.0 .and. hhe > p%dd) then
              ue = (s%u(i,j) + s%u(in,jn)) / 2 * gm%flv%ex(k) &
                 + (s%v(i,j) + s%v(in,jn)) / 2 * gm%flv%ey(k)
              hhe = max(hhe, p%dv)
              rne = (g%rn(i,j) + g%rn(in,jn)) / 2
              ! 粒径によらない部分(τ*_k = base / d_k。calc_fluvial と同じ閉じと補正)
              ! 抵抗分割の D84 はセルごとの組成からの値(d_m と同じ平均の取り方。§122)
              if (s%sd(i,j) <= 0.0) then
                d84e = d84c(in,jn)
              else if (s%sd(in,jn) <= 0.0) then
                d84e = d84c(i,j)
              else
                d84e = 0.5 * (d84c(i,j) + d84c(in,jn))
              end if
              base = taupart_phi(gm%flv, hhe, d84e) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))
              if (ssh) base = base * slope_shear_factor_e(g, s, i, j, in, jn)
              ! 遮蔽係数の d_m は両セルの平均。片側の土層厚が 0(岩盤・固定床)ならもう片側(plan §3.2)
              if (s%sd(i,j) <= 0.0) then
                dme = s%bmdm(in,jn)
              else if (s%sd(in,jn) <= 0.0) then
                dme = s%bmdm(i,j)
              else
                dme = 0.5 * (s%bmdm(i,j) + s%bmdm(in,jn))
              end if
              ! 向きの補正のうち粒径階によらない部分(t̂ + r n̂ の射影)
              if (gm%flv%f_dir) then
                ubar = (s%u(i,j) + s%u(in,jn)) / 2
                vbar = (s%v(i,j) + s%v(in,jn)) / 2
                dxv = ubar / vve
                dyv = vbar / vve
                if (gm%flv%f_sec) then
                  re = (gm%flv%rsec(i,j) + gm%flv%rsec(in,jn)) / 2
                  dxv = dxv - re * vbar / vve
                  dyv = dyv + re * ubar / vve
                end if
                dirp0 = dxv * gm%flv%ex(k) + dyv * gm%flv%ey(k)
              else
                dirp0 = ue / vve
              end if
              sdze = 0.0
              do kc = 1, nc
                taus = base / gm%bmx%d(kc)
                tsc = gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme)
                if (taus <= tsc) cycle
                dirp = dirp0
                if (gm%flv%f_dir .and. gm%flv%f_slope) then
                  gam = gm%flv%gcoef * sqrt(tsc / taus)
                  dirp = dirp - gam * (s%z(in,jn) - s%z(i,j)) * gm%flv%rdist(k)
                end if
                if (dirp == 0.0) cycle
                qbs = bmix_qbs(gm%f_qbform, taus, tsc)
                gq = qbs * gm%bmx%qc(kc) * dirp * gm%flv%wl(k)
                ! 河岸面の遮断(§84.2)と供給側(風上)
                if (gq > 0.0) then
                  if (s%h(i,j) <= p%dd .or. s%z(in,jn) >= s%z(i,j) + s%h(i,j)) gq = 0.0
                  iu = i
                  ju = j
                else
                  if (s%h(in,jn) <= p%dd .or. s%z(i,j) >= s%z(in,jn) + s%h(in,jn)) gq = 0.0
                  iu = in
                  ju = jn
                end if
                if (gq == 0.0) cycle
                ! 利用可能率 = 供給側の交換層の粒径階の割合(芦田・道上 式 (32) の p_i)
                gq = gq * s%bmf(iu,ju,kc)
                ! 定着(§84.6): 供給側の定着度で粒径階の限界を τ*c,k (1 + c_τ a) に上げる
                if (gm%f_fixation > 0 .and. gq /= 0.0) then
                  afx = s%fx(iu,ju)
                  if (afx > 0.0) then
                    tsce = tsc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (bmix_qbs(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    nfix = nfix + 1
                  end if
                end if
                ! 通過幅係数と動的振り替えの表(水と同じ。calc_fluvial と同じ)
                if (chn%have_frw) gq = gq * chn%frw(k, i+die(k), j+dje(k))
                if (chn%have_fwd) gq = gq * chn%fwd(k, i+die(k), j+dje(k))
                if (chn%have_gvw) gq = gq * gv_edge(s, i, j, in, jn)   ! 家屋の空隙率の辺の通過率 φ(§148.4)
                ! 可動層クランプ(calc_fluvial と同じ。粒径階版): 供給側の交換層にある粒径階 k の量
                ! L_e F_k を超える流出をこのエッジ単独で起こさない(複数エッジの同時流出の超過は
                ! apply_edge_flux_bmix の粒径階ごとの供給量制限が受ける)
                winvd = 1.0
                if (chn%have_width) winvd = 1.0 / chn%wfrac(iu,ju)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                capk = min(gm%bmx%la, max(s%sd(iu,ju), 0.0)) * s%bmf(iu,ju,kc)
                if (capk <= 0.0) then
                  gq = 0.0
                  dze = 0.0
                else if (dze > capk) then
                  gq = gq * (capk / dze)
                  dze = capk
                end if
                sdze = sdze + dze
                gqk(kc) = gq
              end do
              ! 変動上限(全粒径階の和で。流量段階のクリップ = 保存則は保つ)
              if (sdze > gm%dzmax) then
                gqk(1:nc) = gqk(1:nc) * (gm%dzmax / sdze)
                nclip = nclip + 1
              end if
            end if
          end if
        end if
        gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) = gqk(1:nc)
        gm%wrk%q(k, i+die(k), j+dje(k)) = 0.0          ! 等移動度の流束(側岸侵食が足す)
      end do

      ! --- 開境界面(流出は自セルの組成で容量輸送。流入は 0 を書き、容量給砂は feed_pass_bmix) ---
      if (bcs%have_open_bc .and. okc) then
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) > 0) cycle
          if (.not. bc_open_face(in, jn)) cycle
          gqk(1:nc) = 0.0
          vve = s%vv(i,j)
          hhe = s%h(i,j)
          if (vve > 0.0 .and. hhe > p%dd) then
            ue = s%u(i,j) * gm%flv%ex(k) + s%v(i,j) * gm%flv%ey(k)   ! 正 = 域外へ
            if (ue > 0.0 .and. .not. bc_inflow_nooutflow(i, j, in, jn)) then
              hhe = max(hhe, p%dv)
              rne = g%rn(i,j)
              base = taupart_phi(gm%flv, hhe, d84c(i,j)) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))   ! §122
              if (ssh) base = base * slope_shear_factor(g, s, i, j)
              dme = s%bmdm(i,j)
              winvd = 1.0
              if (chn%have_width) winvd = 1.0 / chn%wfrac(i,j)
              sdze = 0.0
              do kc = 1, nc
                taus = base / gm%bmx%d(kc)
                tsc = gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme)
                if (taus <= tsc) cycle
                qbs = bmix_qbs(gm%f_qbform, taus, tsc)
                gq = qbs * gm%bmx%qc(kc) * (ue / vve) * gm%flv%wl(k) * s%bmf(i,j,kc)
                if (gm%f_fixation > 0 .and. gq > 0.0) then
                  afx = s%fx(i,j)
                  if (afx > 0.0) then
                    tsce = tsc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (bmix_qbs(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    nfix = nfix + 1
                  end if
                end if
                if (chn%have_gvw) gq = gq * s%gv(i,j)   ! 家屋の空隙率: 枠の面は自セルの空隙率(§148.4)
                ! 流出: 供給側 = 自セルの可動層クランプ(粒径階版)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                capk = min(gm%bmx%la, max(s%sd(i,j), 0.0)) * s%bmf(i,j,kc)
                if (dze > capk) then
                  gq = gq * (max(capk, 0.0) / dze)
                  dze = max(capk, 0.0)
                end if
                sdze = sdze + dze
                gqk(kc) = gq
              end do
              if (sdze > gm%dzmax) then
                gqk(1:nc) = gqk(1:nc) * (gm%dzmax / sdze)
                nclip = nclip + 1
              end if
            end if
          end if
          ! 格納は所有者正準の向き(calc_fluvial と同じ)
          gm%bmx%qk(ke(k), i+die(k), j+dje(k), 1:nc) = sign_e(k) * gqk(1:nc)
          gm%wrk%q(ke(k), i+die(k), j+dje(k)) = 0.0
        end do
      end if
    end do
  end do
  !$omp end parallel do

  ! --- 側方 Neumann の辺(粒径階ごとに内側の流束を写す) ---
  if (bcs%have_open_bc) call neumann_bed_pass_bmix(gm, g)
  ! --- 容量給砂は apply_edge_flux_bmix の中で、粒径階ごとの供給量制限の後に作る(feed_pass_bmix。§123.7) ---
  ! --- 側岸侵食(等移動度の流束として wrk%q に加算。脚部の τ* は代表粒径 gm%d50) ---
  if (gm%f_berode > 0) call bank_edge_pass(gm, p, g, s, dts)
  ! --- 粒径階ごとの供給量制限 → 発散 → z・sd と交換層・下層の更新 ---
  call apply_edge_flux_bmix(gm, g, s, dts, .true., p)

  gm%bmx%nclip = gm%bmx%nclip + nclip
  gm%bmx%nfix = gm%bmx%nfix + nfix
end subroutine


!----------------------------------------------------------------------
! calc_fluvial_bmix の拡張の写し(上り段差の掃流力の上限 fluv_stepcap = 1。§152.2。辺の水の流量に沿う配分
! fluv_route = 1。§152.3)。本文は calc_fluvial_bmix の写しで、違いは (1) 粒径によらない部分 base を step_cap_tau
! で頭打ちにする、(2) 有効掃流力(f_taupart = 2。calc_fluvial_bmix_te)と組成からの D84 の抵抗分割
! (calc_fluvial_bmix_tp)を taueff・d84map の分岐で含む、(3) 辺の流量を route の分岐で浅水流の辺の水の流量に
! 沿って作る、の 3 点だけ。既存の手続きのループに分岐を足すと -Ofast で無効時の結果が最終桁で変わるので、新しい選択子は
! この写しに入れる(§121.3)。ループ 1 を変えるときは calc_fluvial_bmix・_te・_tp・この写しを同じく変える
module subroutine calc_fluvial_bmix_ext(gm, p, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt, kc, nc, iu, ju
  real :: ue, vve, hhe, rne, base, taus, tsc, tsce, qbs, gq, sdze, winvd, afx, dze, capk
  real :: qwk, qwf, cbw              ! 辺・面の水の流量と 1 / q_w(fluv_route = 1。§152.3)
  logical :: okout
  real :: dxv, dyv, dirp0, dirp, ubar, vbar, re, gam, dme, fte, d84e, hs
  real, allocatable :: d84c(:,:)        ! セルごとの D84(帯±ハロ。d84map のときだけ。§122)
  real :: gqk(1:nbmixmax)
  integer :: nclip, nfix
  logical :: okc, okbank, ssh

  nc = gm%bmx%nc
  nclip = 0
  nfix = 0
  ssh = slope_shear_on()
  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)

  ! --- ステップ頭のハロ交換(calc_fluvial と同じ理由) ---
  call par_halo_cell(s%h)
  call par_halo_cell(s%u)
  call par_halo_cell(s%v)
  call par_halo_cell(s%vv)
  if (gm%flv%f_sec) then
    call eval_secflow_bmix(gm, p, g, s)
    call par_halo_cell(gm%flv%rsec)
  end if
  ! 交換層の平均粒径(帯±ハロ。組成のハロは前回の適用・給砂の末尾で交換済み)
  call bmix_update_dm(gm, s)
  ! セルごとの D84(組成からの抵抗分割 f_taupart = 1 の d84map。calc_fluvial_bmix_tp と同じ。§122)
  if (gm%flv%d84map) then
    allocate(d84c(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh))
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, d84c, nc, gm, s)
    do j = dcp%jsh, dcp%jeh
      do i = dcp%ish, dcp%ieh
        d84c(i,j) = bmix_dpct(nc, gm%bmx%d, s%bmf(i,j,1:nc), 0.84)
      end do
    end do
    !$omp end parallel do
  end if

  ! --- ループ1: エッジの粒径階ごとの掃流砂フラックス(各成分の書き手は一意) ---
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) reduction(+: nclip, nfix) &
  !$omp   private(qwk, qwf, cbw, okout) &
  !$omp   private(i, j, k, in, jn, kc, iu, ju, okc, okbank, ue, vve, hhe, rne, base, taus, tsc, tsce, &
  !$omp           qbs, gq, sdze, winvd, afx, dxv, dyv, dirp0, dirp, ubar, vbar, re, gam, dme, gqk, dze, capk, &
  !$omp           fte, d84e, hs) &
  !$omp   default(none) shared(dcp, jt, g, nc, s, p, gm, d84c, ssh, chn, dts, bcs)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      okc = (g%sw(i,j) <= 0)
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        gqk(1:nc) = 0.0
        if (okc .and. g%x(in,jn) > 0) then
          if (g%sw(in,jn) <= 0) then
            okbank = .true.
            if (g%bank_active) then
              okbank = ((g%rw(i,j) > 0) .eqv. (g%rw(in,jn) > 0))
            end if
            vve = (s%vv(i,j) + s%vv(in,jn)) / 2
            hhe = (s%h(i,j) + s%h(in,jn)) / 2
            if (okbank .and. vve > 0.0 .and. hhe > p%dd) then
              ue = (s%u(i,j) + s%u(in,jn)) / 2 * gm%flv%ex(k) &
                 + (s%v(i,j) + s%v(in,jn)) / 2 * gm%flv%ey(k)
              hhe = max(hhe, p%dv)
              rne = (g%rn(i,j) + g%rn(in,jn)) / 2
              ! 粒径によらない部分(τ*_k = base / d_k。calc_fluvial と同じ閉じと補正)
              if (gm%flv%d84map) then
                ! 抵抗分割の D84 はセルごとの組成からの値(d_m と同じ平均の取り方。calc_fluvial_bmix_tp。§122)
                if (s%sd(i,j) <= 0.0) then
                  d84e = d84c(in,jn)
                else if (s%sd(in,jn) <= 0.0) then
                  d84e = d84c(i,j)
                else
                  d84e = 0.5 * (d84c(i,j) + d84c(in,jn))
                end if
                base = taupart_phi(gm%flv, hhe, d84e) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))
              else
                base = taufac_h(gm%flv, hhe) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))
              end if
              ! 上り段差では供給側セル自身の掃流力で頭打ちにする(§152.2。粒径によらない部分。段でなければ不変)。
              ! 組成からの D84 の抵抗分割では、係数は辺の D84 のまま、水深・流速だけを供給側の値にする
              if (gm%flv%stepcap) then
                if (gm%flv%d84map) then
                  if (ue > 0.0 .and. s%z(in,jn) - s%z(i,j) > 0.5 * s%h(i,j)) then
                    hs = max(s%h(i,j), p%dv)
                    base = min(base, taupart_phi(gm%flv, hs, d84e) * rne**2 * s%vv(i,j)**2 &
                                     / (gm%sgrav * hs**(1.0/3.0)))
                  else if (ue < 0.0 .and. s%z(i,j) - s%z(in,jn) > 0.5 * s%h(in,jn)) then
                    hs = max(s%h(in,jn), p%dv)
                    base = min(base, taupart_phi(gm%flv, hs, d84e) * rne**2 * s%vv(in,jn)**2 &
                                     / (gm%sgrav * hs**(1.0/3.0)))
                  end if
                else
                  base = min(base, step_cap_tau(gm%flv, s%z(i,j), s%z(in,jn), s%h(i,j), s%h(in,jn), &
                                                s%vv(i,j), s%vv(in,jn), ue, rne, gm%sgrav, 1.0, p%dv))
                end if
              end if
              if (ssh) base = base * slope_shear_factor_e(g, s, i, j, in, jn)
              ! 辺の水の流量に沿う配分(§152.3): 辺の水の流量 Q_k と 1 / q_w(粒径階によらない)
              if (gm%flv%route) then
                qwk = m_swflow_enc_edge_flux(i, j, in, jn)
                cbw = 1.0 / max(hhe * vve, tiny(1.0))
              end if
              ! 遮蔽係数の d_m は両セルの平均。片側の土層厚が 0(岩盤・固定床)ならもう片側(plan §3.2)
              if (s%sd(i,j) <= 0.0) then
                dme = s%bmdm(in,jn)
              else if (s%sd(in,jn) <= 0.0) then
                dme = s%bmdm(i,j)
              else
                dme = 0.5 * (s%bmdm(i,j) + s%bmdm(in,jn))
              end if
              ! 有効掃流力(§121。calc_fluvial_bmix_te と同じ): 粒径階によらない比 (u*e/u*)^3(d = d_m)
              if (gm%flv%taueff) then
                fte = 1.0
                if (dme > 0.0) fte = taueff_fac(p%gg, rne, hhe, base / dme, dme)
              end if
              ! 向きの補正のうち粒径階によらない部分(t̂ + r n̂ の射影)
              if (gm%flv%f_dir) then
                ubar = (s%u(i,j) + s%u(in,jn)) / 2
                vbar = (s%v(i,j) + s%v(in,jn)) / 2
                dxv = ubar / vve
                dyv = vbar / vve
                if (gm%flv%f_sec) then
                  re = (gm%flv%rsec(i,j) + gm%flv%rsec(in,jn)) / 2
                  dxv = dxv - re * vbar / vve
                  dyv = dyv + re * ubar / vve
                end if
                dirp0 = dxv * gm%flv%ex(k) + dyv * gm%flv%ey(k)
              else
                dirp0 = ue / vve
              end if
              sdze = 0.0
              do kc = 1, nc
                taus = base / gm%bmx%d(kc)
                tsc = gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme)
                if (taus <= tsc) cycle
                dirp = dirp0
                if (gm%flv%f_dir .and. gm%flv%f_slope) then
                  gam = gm%flv%gcoef * sqrt(tsc / taus)
                  dirp = dirp - gam * (s%z(in,jn) - s%z(i,j)) * gm%flv%rdist(k)
                end if
                if (dirp == 0.0 .and. .not. gm%flv%route) cycle
                qbs = bmix_qbs(gm%f_qbform, taus, tsc)
                if (gm%flv%route) then
                  ! 移流の成分は q_b,k / q_w × Q_k、向きの補正の成分(dirp − ue/vve)だけ幾何の通過幅と通過幅係数
                  gq = qbs * gm%bmx%qc(kc) * (dirp - ue / vve) * gm%flv%wl(k)
                  if (chn%have_frw) gq = gq * chn%frw(k, i+die(k), j+dje(k))
                  if (chn%have_fwd) gq = gq * chn%fwd(k, i+die(k), j+dje(k))
                  if (chn%have_gvw) gq = gq * gv_edge(s, i, j, in, jn)
                  gq = gq + qbs * gm%bmx%qc(kc) * cbw * qwk
                else
                  gq = qbs * gm%bmx%qc(kc) * dirp * gm%flv%wl(k)
                end if
                if (gm%flv%taueff) gq = gq * fte                 ! 有効掃流力(§121)
                ! 河岸面の遮断(§84.2)と供給側(風上)
                if (gq > 0.0) then
                  if (s%h(i,j) <= p%dd .or. s%z(in,jn) >= s%z(i,j) + s%h(i,j)) gq = 0.0
                  iu = i
                  ju = j
                else
                  if (s%h(in,jn) <= p%dd .or. s%z(i,j) >= s%z(in,jn) + s%h(in,jn)) gq = 0.0
                  iu = in
                  ju = jn
                end if
                if (gq == 0.0) cycle
                ! 利用可能率 = 供給側の交換層の粒径階の割合(芦田・道上 式 (32) の p_i)
                gq = gq * s%bmf(iu,ju,kc)
                ! 定着(§84.6): 供給側の定着度で粒径階の限界を τ*c,k (1 + c_τ a) に上げる
                if (gm%f_fixation > 0 .and. gq /= 0.0) then
                  afx = s%fx(iu,ju)
                  if (afx > 0.0) then
                    tsce = tsc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (bmix_qbs(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    nfix = nfix + 1
                  end if
                end if
                ! 通過幅係数と動的振り替えの表(水と同じ。calc_fluvial と同じ)
                if (.not. gm%flv%route) then
                if (chn%have_frw) gq = gq * chn%frw(k, i+die(k), j+dje(k))
                if (chn%have_fwd) gq = gq * chn%fwd(k, i+die(k), j+dje(k))
                if (chn%have_gvw) gq = gq * gv_edge(s, i, j, in, jn)   ! 家屋の空隙率の辺の通過率 φ(§148.4)
                end if
                ! 可動層クランプ(calc_fluvial と同じ。粒径階版): 供給側の交換層にある粒径階 k の量
                ! L_e F_k を超える流出をこのエッジ単独で起こさない(複数エッジの同時流出の超過は
                ! apply_edge_flux_bmix の粒径階ごとの供給量制限が受ける)
                winvd = 1.0
                if (chn%have_width) winvd = 1.0 / chn%wfrac(iu,ju)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                capk = min(gm%bmx%la, max(s%sd(iu,ju), 0.0)) * s%bmf(iu,ju,kc)
                if (capk <= 0.0) then
                  gq = 0.0
                  dze = 0.0
                else if (dze > capk) then
                  gq = gq * (capk / dze)
                  dze = capk
                end if
                sdze = sdze + dze
                gqk(kc) = gq
              end do
              ! 変動上限(全粒径階の和で。流量段階のクリップ = 保存則は保つ)
              if (sdze > gm%dzmax) then
                gqk(1:nc) = gqk(1:nc) * (gm%dzmax / sdze)
                nclip = nclip + 1
              end if
            end if
          end if
        end if
        gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) = gqk(1:nc)
        gm%wrk%q(k, i+die(k), j+dje(k)) = 0.0          ! 等移動度の流束(側岸侵食が足す)
      end do

      ! --- 開境界面(流出は自セルの組成で容量輸送。流入は 0 を書き、容量給砂は feed_pass_bmix) ---
      if (bcs%have_open_bc .and. okc) then
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) > 0) cycle
          if (.not. bc_open_face(in, jn)) cycle
          gqk(1:nc) = 0.0
          vve = s%vv(i,j)
          hhe = s%h(i,j)
          if (vve > 0.0 .and. hhe > p%dd) then
            ue = s%u(i,j) * gm%flv%ex(k) + s%v(i,j) * gm%flv%ey(k)   ! 正 = 域外へ
            okout = (ue > 0.0)
            if (gm%flv%route) then
              qwf = m_swflow_enc_edge_flux(i, j, in, jn)
              okout = (qwf > 0.0)
            end if
            if (okout .and. .not. bc_inflow_nooutflow(i, j, in, jn)) then
              hhe = max(hhe, p%dv)
              rne = g%rn(i,j)
              if (gm%flv%d84map) then
                base = taupart_phi(gm%flv, hhe, d84c(i,j)) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))   ! §122
              else
                base = taufac_h(gm%flv, hhe) * rne**2 * vve**2 / (gm%sgrav * hhe**(1.0/3.0))
              end if
              if (ssh) base = base * slope_shear_factor(g, s, i, j)
              dme = s%bmdm(i,j)
              if (gm%flv%taueff) then
                fte = 1.0
                if (dme > 0.0) fte = taueff_fac(p%gg, rne, hhe, base / dme, dme)   ! 有効掃流力(§121)
              end if
              winvd = 1.0
              if (chn%have_width) winvd = 1.0 / chn%wfrac(i,j)
              sdze = 0.0
              do kc = 1, nc
                taus = base / gm%bmx%d(kc)
                tsc = gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme)
                if (taus <= tsc) cycle
                qbs = bmix_qbs(gm%f_qbform, taus, tsc)
                if (gm%flv%route) then
                  gq = qbs * gm%bmx%qc(kc) / max(hhe * vve, tiny(1.0)) * qwf * s%bmf(i,j,kc)   ! 面の水の流量は空隙率を含む
                else
                  gq = qbs * gm%bmx%qc(kc) * (ue / vve) * gm%flv%wl(k) * s%bmf(i,j,kc)
                end if
                if (gm%flv%taueff) gq = gq * fte                 ! 有効掃流力(§121)
                if (gm%f_fixation > 0 .and. gq > 0.0) then
                  afx = s%fx(i,j)
                  if (afx > 0.0) then
                    tsce = tsc * (1.0 + gm%fix%ctau * afx)
                    if (taus <= tsce) then
                      gq = 0.0
                    else
                      gq = gq * (bmix_qbs(gm%f_qbform, taus, tsce) / qbs)
                    end if
                    nfix = nfix + 1
                  end if
                end if
                if (chn%have_gvw .and. .not. gm%flv%route) gq = gq * s%gv(i,j)   ! 家屋の空隙率: 枠の面は自セルの空隙率(§148.4)
                ! 流出: 供給側 = 自セルの可動層クランプ(粒径階版)
                dze = abs(gq) * dts * gm%wrk%ainv * winvd * gm%poroi
                capk = min(gm%bmx%la, max(s%sd(i,j), 0.0)) * s%bmf(i,j,kc)
                if (dze > capk) then
                  gq = gq * (max(capk, 0.0) / dze)
                  dze = max(capk, 0.0)
                end if
                sdze = sdze + dze
                gqk(kc) = gq
              end do
              if (sdze > gm%dzmax) then
                gqk(1:nc) = gqk(1:nc) * (gm%dzmax / sdze)
                nclip = nclip + 1
              end if
            end if
          end if
          ! 格納は所有者正準の向き(calc_fluvial と同じ)
          gm%bmx%qk(ke(k), i+die(k), j+dje(k), 1:nc) = sign_e(k) * gqk(1:nc)
          gm%wrk%q(ke(k), i+die(k), j+dje(k)) = 0.0
        end do
      end if
    end do
  end do
  !$omp end parallel do

  ! --- 側方 Neumann の辺(粒径階ごとに内側の流束を写す) ---
  if (bcs%have_open_bc) call neumann_bed_pass_bmix(gm, g)
  ! --- 容量給砂は apply_edge_flux_bmix の中で、粒径階ごとの供給量制限の後に作る(feed_pass_bmix。§123.7) ---
  ! --- 側岸侵食(等移動度の流束として wrk%q に加算。脚部の τ* は代表粒径 gm%d50) ---
  if (gm%f_berode > 0) call bank_edge_pass(gm, p, g, s, dts)
  ! --- 粒径階ごとの供給量制限 → 発散 → z・sd と交換層・下層の更新 ---
  call apply_edge_flux_bmix(gm, g, s, dts, .true., p)

  gm%bmx%nclip = gm%bmx%nclip + nclip
  gm%bmx%nfix = gm%bmx%nfix + nfix
end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の辺(neumann_bed_pass の粒径階版)
!----------------------------------------------------------------------
subroutine neumann_bed_pass_bmix(gm, g)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  integer :: i, j, k, in, jn, im, jm, it, jt, nc
  logical :: nmn

  nc = gm%bmx%nc
  !$omp parallel do schedule(static) private(i, j, k, in, jn, im, jm, it, jt, nmn) &
  !$omp   default(none) shared(dcp, g, gm, nc)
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
        it = i + (im - in)
        jt = j + (jm - jn)
        if (it < 1 .or. it > dcp%nx_g .or. jt < 1 .or. jt > dcp%ny_g) cycle
        if (g%x(it,jt) <= 0 .or. g%x(im,jm) <= 0) cycle
        if (g%sw(it,jt) > 0 .or. g%sw(im,jm) > 0) cycle
        gm%bmx%qk(ke(k), i+die(k), j+dje(k), 1:nc) = gm%bmx%qk(ke(k), it+die(k), jt+dje(k), 1:nc)
      end do
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 容量給砂(feed_pass の粒径階版。§84.9・§123.7): 流入面の粒径階 k の供給 = 倍率 × 流入セルの k の正味流出 /
! 流入面の数。倍率 1 で流入セルの z と組成が固定される(f_bedfines の容量給砂と同じ考え方)。供給は
! 開境界の流入(負の流出)として台帳 voutrow に入る。
!   正味流出は、粒径階ごとの供給量制限の後の量(ループ 2 が実際に適用する量: 流出は自セルの縮小率 fdk、
!   近傍からの流入は近傍の fdk、開境界からの流入は 1 を掛ける)で数える。制限の前の流出で数えると、制限は
!   流出だけを削るので、その差が流入セルに溜まった(実検出: examples/delta を砂だけにした計算で、既定の
!   交換層厚 1.6 mm の流入セルに 8.4 m。§123.6)。そのため apply_edge_flux_bmix の中で、ループ 1.5(fdk の
!   ハロ交換)の後、ループ 2 の前に呼ぶ。流入面のスロットはループ 1 が 0 を書いたままで、制限には入らない。
!   ループ 1.4 が足した等移動度の流束(側岸侵食)は除く(単一粒径の feed_pass が側岸侵食の前に数えるのと同じ。
!   辺の書き手 = ループ 1.4 で辺を扱う前のセルで、正 = 前のセル → 後ろのセル、供給側の組成を掛けた分)。
!   8 スロットの順に足すので、制限が働かず側岸侵食がなければ、制限の前に数えた値とビット一致する。
!   供給が負(正味が堆積で、面から持ち出す)のときは、ループ 2 と台帳が自セルの fdk を掛けるので、その分を
!   割っておく(fdk = 0 = 交換層にその粒径階がないときは持ち出せない)
!----------------------------------------------------------------------
subroutine feed_pass_bmix(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, k, in, jn, nin, m, im, jm, nc, kc, ifw, jfw, ibw, jbw
  integer :: kin(1:8)
  real :: ue, qe, qw, ff
  real :: dvk(1:nbmixmax), qv(1:nbmixmax), fl(1:nbmixmax)
  logical :: nmn

  nc = gm%bmx%nc
  !$omp parallel do schedule(static) private(i, j, k, in, jn, nin, m, kin, dvk, qv, fl, ue, qe, qw, ff, kc, &
  !$omp   ifw, jfw, ibw, jbw, im, jm, nmn) &
  !$omp   default(none) shared(dcp, g, s, p, gm, nc)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) <= p%dd) cycle
      ! 流入面(開いた面のうち側方 Neumann でなく、面法線流速が域内へ向くもの)
      nin = 0
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) > 0) cycle
        if (.not. bc_open_face(in, jn)) cycle
        call bc_neumann_cell(in, jn, nmn, im, jm)
        if (nmn) cycle
        ue = s%u(i,j) * gm%flv%ex(k) + s%v(i,j) * gm%flv%ey(k)   ! 正 = 域外へ
        if (ue < 0.0) then
          nin = nin + 1
          kin(nin) = k
        end if
      end do
      if (nin == 0) cycle
      ! 制限の後の掃流砂の正味流出(正 = 流出)
      dvk(1:nc) = 0.0
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        qv(1:nc) = sign_e(k) * gm%bmx%qk(ke(k), i+die(k), j+dje(k), 1:nc)
        do kc = 1, nc
          if (qv(kc) > 0.0) then
            fl(kc) = gm%bmx%fdk(i,j,kc)
          else if (qv(kc) < 0.0 .and. g%x(in,jn) > 0) then
            fl(kc) = gm%bmx%fdk(in,jn,kc)
          else
            fl(kc) = 1.0
          end if
        end do
        qe = gm%wrk%q(ke(k), i+die(k), j+dje(k))
        if (qe /= 0.0) then
          if (k <= 4) then
            ifw = i
            jfw = j
            ibw = in
            jbw = jn
          else
            ifw = in
            jfw = jn
            ibw = i
            jbw = j
          end if
          if (g%x(ifw,jfw) > 0) then
            if (qe > 0.0) then
              qv(1:nc) = qv(1:nc) - sign_e(k) * qe * s%bmf(ifw,jfw,1:nc)
            else if (g%x(ibw,jbw) > 0) then
              qv(1:nc) = qv(1:nc) - sign_e(k) * qe * s%bmf(ibw,jbw,1:nc)
            end if
          end if
        end if
        dvk(1:nc) = dvk(1:nc) + qv(1:nc) * fl(1:nc)
      end do
      do m = 1, nin
        k = kin(m)
        do kc = 1, nc
          qw = -(gm%flv%bcfac * dvk(kc) / nin)             ! 正 = 面からの流出(持ち出し)
          if (qw > 0.0) then
            ff = gm%bmx%fdk(i,j,kc)
            if (ff < 1.0 .and. ff > 0.0) qw = qw / ff
          end if
          gm%bmx%qk(ke(k), i+die(k), j+dje(k), kc) = sign_e(k) * qw
        end do
      end do
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! エッジ流量の適用(混合粒径版)。with_classes = .true.: 掃流砂(bmx%qk の粒径階ごとの流束 +
! wrk%q の等移動度の流束)、.false.: 崩落(wrk%q だけ)。
!   ループ 1.4: 等移動度の流束(側岸侵食・崩落)を、供給側の交換層の更新前の組成で粒径階ごとの流束に
!     直して bmx%qk に足す(.false. のときは qk を上書きし、領域外へ向く面は 0)。ループ 2 は組成を
!     その場で書き換えるので、近傍の組成をループ 2 で読むと、先に更新された組成で流入を数えて保存が
!     破れる(実検出: 河岸のある構成で収支が 1e-8 m3 ずれた)
!   ループ 1.5: 粒径階ごとの供給量制限(流出 ≤ 交換層にある量 L_e F_k)。縮小率 fdk をハロ交換して
!     エッジの両側が同じ値を読む(反対称性 = 粒径階ごとの保存)
!   容量給砂(掃流砂の呼び出しで p を渡したとき): 制限の後の流入セルの正味流出から流入面の供給を作る
!     (feed_pass_bmix。§123.7)
!   ループ 2: 発散 → z・sd の共動更新 → Hirano の交換(bmix_update)→ 地下水容量の整合(apply_edge_flux と同じ)
!----------------------------------------------------------------------
module subroutine apply_edge_flux_bmix(gm, g, s, dts, with_classes, p)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  logical, intent(in) :: with_classes
  type(t_sysparam), intent(in), optional :: p
  integer :: i, j, k, in, jn, jt, kc, nc, istep, nlim
  real :: qe, qq, winv, cvt, le, sd0, dz, cap, fx, vc, vclip, dm
  real :: outk(1:nbmixmax), ink(1:nbmixmax), a(1:nbmixmax), fa(1:nbmixmax), fb(1:nbmixmax)

  nc = gm%bmx%nc
  nlim = 0
  vclip = 0.0

  ! --- ループ 1.4: 等移動度の流束を粒径階ごとの流束に直す(所有成分 k = 1..4。帯界面の je+1 行は冗長計算) ---
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) private(i, j, k, in, jn, qe) &
  !$omp   default(none) shared(dcp, jt, g, gm, with_classes, nc, s)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        qe = gm%wrk%q(k, i+die(k), j+dje(k))                 ! 正 = (i,j) → 近傍
        if (.not. with_classes) gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) = 0.0
        if (qe > 0.0) then
          gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) = gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) &
                                                   + qe * s%bmf(i,j,1:nc)
        else if (qe < 0.0 .and. g%x(in,jn) > 0) then
          gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) = gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) &
                                                   + qe * s%bmf(in,jn,1:nc)
        end if
      end do
      ! 崩落(.false.)では領域外へ向く面の粒径階の流束を 0 にする(前回の掃流砂の値を残さない)
      if (.not. with_classes) then
        do k = 5, 8
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) <= 0) gm%bmx%qk(ke(k), i+die(k), j+dje(k), 1:nc) = 0.0
        end do
        do k = 1, 4
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) <= 0) gm%bmx%qk(k, i+die(k), j+dje(k), 1:nc) = 0.0
        end do
      end if
    end do
  end do
  !$omp end parallel do

  ! --- ループ 1.5: 粒径階ごとの供給量制限 ---
  !$omp parallel do schedule(static) reduction(+: nlim) private(i, j, k, kc, qq, winv, cvt, le, cap, outk) &
  !$omp   default(none) shared(dcp, g, gm, nc, chn, dts, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%bmx%fdk(i,j,1:nc) = 1.0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      outk(1:nc) = 0.0
      do k = 1, 8
        do kc = 1, nc
          qq = sign_e(k) * gm%bmx%qk(ke(k), i+die(k), j+dje(k), kc)     ! 正 = 流出
          if (qq > 0.0) outk(kc) = outk(kc) + qq
        end do
      end do
      winv = 1.0
      if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
      cvt = dts * gm%wrk%ainv * winv * gm%poroi            ! 流量 (m3/s) → 厚さ (m)
      le = min(gm%bmx%la, max(s%sd(i,j), 0.0))
      do kc = 1, nc
        if (outk(kc) > 0.0) then
          cap = le * s%bmf(i,j,kc) / cvt
          if (outk(kc) > cap) then
            gm%bmx%fdk(i,j,kc) = cap / outk(kc)
            nlim = nlim + 1
          end if
        end if
      end do
    end do
  end do
  !$omp end parallel do
  do kc = 1, nc
    call par_halo_cell(gm%bmx%fdk(:,:,kc))
  end do

  ! --- 容量給砂(制限の後の流入セルの正味流出から。§123.7) ---
  if (with_classes .and. present(p)) then
    if (bcs%have_open_bc .and. gm%f_bcfeed > 0) call feed_pass_bmix(gm, p, g, s)
  end if

  ! --- ループ 2: 発散 → z・sd と交換層・下層の更新 ---
  !$omp parallel do schedule(static) reduction(+: vclip) &
  !$omp   private(i, j, k, in, jn, kc, qq, winv, cvt, le, sd0, dz, cap, fx, vc, dm, outk, ink, a, fa, fb) &
  !$omp   default(none) shared(dcp, g, nc, gm, chn, dts, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      outk(1:nc) = 0.0
      ink(1:nc) = 0.0
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        do kc = 1, nc
          qq = sign_e(k) * gm%bmx%qk(ke(k), i+die(k), j+dje(k), kc)
          if (qq > 0.0) then
            outk(kc) = outk(kc) + qq * gm%bmx%fdk(i,j,kc)
          else if (qq < 0.0) then
            if (g%x(in,jn) > 0) then
              ink(kc) = ink(kc) - qq * gm%bmx%fdk(in,jn,kc)
            else
              ink(kc) = ink(kc) - qq                       ! 開境界からの流入(容量給砂・Neumann)
            end if
          end if
        end do
      end do
      winv = 1.0
      if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
      cvt = dts * gm%wrk%ainv * winv * gm%poroi
      outk(1:nc) = outk(1:nc) * cvt
      ink(1:nc) = ink(1:nc) * cvt
      sd0 = s%sd(i,j)
      le = min(gm%bmx%la, max(sd0, 0.0))
      a(1:nc) = le * s%bmf(i,j,1:nc) - outk(1:nc) + ink(1:nc)
      dz = sum(ink(1:nc)) - sum(outk(1:nc))
      ! 岩盤床クリップ(粒径階の供給量制限の後は丸め誤差分しか残らない最終防衛。台帳に計上)
      if (dz < -max(sd0, 0.0)) then
        vclip = vclip + (-dz - max(sd0, 0.0)) / gm%wrk%ainv / winv
        dz = -max(sd0, 0.0)
      end if
      ! 共動更新(z と sd が同じ Δz で動く → 帯水層底 (z - sd) は不変)
      s%z(i,j) = s%z(i,j) + dz
      s%sd(i,j) = s%sd(i,j) + dz
      ! Hirano の交換と組成の更新
      fa(1:nc) = s%bmf(i,j,1:nc)
      fb(1:nc) = gm%bmx%fs(i,j,1:nc)
      call bmix_update(nc, gm%bmx%la, sd0, dz, a, fa, fb, vc)
      s%bmf(i,j,1:nc) = fa(1:nc)
      gm%bmx%fs(i,j,1:nc) = fb(1:nc)
      vclip = vclip + vc / gm%wrk%ainv / winv
      dm = 0.0
      do kc = 1, nc
        dm = dm + fa(kc) * gm%bmx%d(kc)
      end do
      s%bmdm(i,j) = dm
      ! 浸食で地下水容量が現在の貯留を下回ったら、超過分を地表水へ渡す(apply_edge_flux と同じ)
      if (s%gw_active) then
        cap = s%sd(i,j) * g%sy0
        if (s%hg(i,j) > cap) then
          fx = s%hg(i,j) - cap
          s%hg(i,j) = cap
          if (sect_cell(s, i, j)) then
            call sect_add_vh(s, i, j, fx * gw_to_h(s, i, j))
          else
            s%h(i,j) = s%h(i,j) + fx * gw_to_h(s, i, j)
          end if
        end if
      end if
    end do
  end do
  !$omp end parallel do

  ! --- 台帳: 開境界を通った粒径階ごとの正味の固体体積(流出 − 流入。容量給砂は負の流出) ---
  if (with_classes .and. bcs%have_open_bc) then
    !$omp parallel do schedule(static) private(i, j, k, in, jn, kc, istep, qq) &
    !$omp   default(none) shared(dcp, g, nc, gm, dts)
    do j = dcp%js, dcp%je
      istep = 1
      if (j /= 1 .and. j /= dcp%ny_g) istep = max(1, dcp%nx_g - 1)
      do i = 1, dcp%nx_g, istep
        if (i < g%wx(1,j) .or. i > g%wx(2,j)) cycle
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (in >= 1 .and. in <= dcp%nx_g .and. jn >= 1 .and. jn <= dcp%ny_g) cycle
          do kc = 1, nc
            qq = sign_e(k) * gm%bmx%qk(ke(k), i+die(k), j+dje(k), kc)
            if (qq > 0.0) qq = qq * gm%bmx%fdk(i,j,kc)
            if (qq /= 0.0) gm%bmx%voutrow(j,kc) = gm%bmx%voutrow(j,kc) + real(qq * dts, real64)
          end do
        end do
      end do
    end do
    !$omp end parallel do
  end if

  do kc = 1, nc
    call par_halo_cell(s%bmf(:,:,kc))
  end do
  gm%bmx%nlimk = gm%bmx%nlimk + nlim
  gm%bmx%vclip = gm%bmx%vclip + vclip
end subroutine


!----------------------------------------------------------------------
! 崩落と崖錐の適用の混合粒径版(f_rockfall と f_bedmix。段 2b。§123)。calc_rockfall の apply_edge_flux・
! apply_bedrock と崖錐の収支の代わりに、z・sd・崖錐 ht・組成・張り出し量 u をまとめて更新する。
!   流束(wrk%q。固体体積。calc_rockfall が崩落と崖錐の安息角の分を書く)は、供給側の柱の上から順に
!   交換層 → 下層 → 基岩と取り去った組成で運ぶ(崩落は粒径を選ばない。掃流砂・安息角崩落と違い交換層厚で
!   頭打ちにしない。ENCflow の選択)。基岩から出た分の組成は rf_frac(与件)。土層だけが崩れる形
!   (rf_bedrock = 0)は供給側の流出を土層厚で頭打ちにし(apply_edge_flux の供給量制限と同じ)、基岩の崩落
!   (rf_bedrock = 1)は頭打ちにしない(apply_bedrock と同じ)。各セルは流出(柱の上から取り去る)→ 流入
!   (入ってきた組成で積む。Hirano の界面の規則)の順に更新する(bmix_update を 2 回)。
!   崖錐 ht は単一粒径と同じく、流出の厚さだけ先に減らし(0 でクランプ)、流入の厚さを積む。海セルは受け手
!   として更新しない(系外。粒径階ごとの量を台帳 rfsea に積む)。基岩から土層に加わった分は台帳 rfrock。
!   MPI: 供給側の頭打ちの係数と流出の組成を帯で求めてハロ交換し、発散は帯で(書き手は自セルだけ)
!----------------------------------------------------------------------
module subroutine apply_rockfall_bmix(gm, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, kc, nc
  real :: qk, dvo, dvi, winv, cvt, hout, hin, sd0, sdr, le, t1, t2, t3, w, vc, vclip, cap, fx, dm
  real :: ink(1:nbmixmax), a(1:nbmixmax), fa(1:nbmixmax), fb(1:nbmixmax)
  real, allocatable :: fdr(:,:)          ! 供給側の流出の頭打ちの係数(土層だけが崩れる形。帯±ハロ)
  real, allocatable :: cmp(:,:,:)        ! 供給側から出る土砂の組成(帯±ハロ。1:nc)

  nc = gm%bmx%nc
  vclip = 0.0
  allocate(fdr(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  allocate(cmp(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:nc), source = 0.0)

  ! --- ループ 1: 供給側の流出の厚さ・頭打ち・取り去る柱の組成(帯) ---
  !$omp parallel do schedule(static) private(i, j, k, qk, dvo, winv, cvt, hout, sd0, le, t1, t2, t3) &
  !$omp   default(none) shared(dcp, g, gm, chn, dts, s, fdr, cmp, nc)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dvo = 0.0
      do k = 1, 8
        qk = sign_e(k) * gm%wrk%q(ke(k), i+die(k), j+dje(k))      ! 正 = 流出
        if (qk > 0.0) dvo = dvo + qk
      end do
      if (dvo <= 0.0) cycle
      winv = 1.0
      if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
      cvt = dts * gm%wrk%ainv * winv * gm%poroi             ! 流量 (m3/s) → 厚さ (m)
      hout = dvo * cvt
      sd0 = max(s%sd(i,j), 0.0)
      if (.not. gm%rf%bedrock .and. hout > sd0) then
        fdr(i,j) = sd0 / hout                              ! 土層だけが崩れる形: 土層厚で頭打ち
        hout = sd0
      end if
      if (hout <= 0.0) cycle
      le = min(gm%bmx%la, sd0)
      t1 = min(hout, le)                                   ! 交換層から
      t2 = min(max(hout - le, 0.0), sd0 - le)              ! 下層から
      t3 = max(hout - sd0, 0.0)                            ! 基岩から(rf_bedrock = 1 のときだけ正)
      cmp(i,j,1:nc) = (t1 * s%bmf(i,j,1:nc) + t2 * gm%bmx%fs(i,j,1:nc) + t3 * gm%bmx%rfr(1:nc)) / hout
    end do
  end do
  !$omp end parallel do
  call par_halo_cell(fdr)
  do kc = 1, nc
    call par_halo_cell(cmp(:,:,kc))
  end do

  ! --- ループ 2: 流出(柱の上から取り去る)→ 流入(積む)。z・sd・ht・組成・u・地下水と台帳 ---
  !$omp parallel do schedule(static) reduction(+: vclip) &
  !$omp   private(i, j, k, in, jn, kc, qk, dvo, dvi, winv, cvt, hout, hin, sd0, sdr, le, t3, w, vc, cap, fx, dm, &
  !$omp           ink, a, fa, fb) &
  !$omp   default(none) shared(dcp, g, nc, gm, fdr, cmp, dts, chn, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dvo = 0.0
      dvi = 0.0
      ink(1:nc) = 0.0
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        qk = sign_e(k) * gm%wrk%q(ke(k), i+die(k), j+dje(k))
        if (qk > 0.0) then
          dvo = dvo + qk * fdr(i,j)
          ! 海セルへの流出は系外(台帳。粒径階ごとの固体体積)
          if (g%x(in,jn) > 0) then
            if (g%sw(in,jn) > 0) then
              do kc = 1, nc
                gm%bmx%rfsea(j,kc) = gm%bmx%rfsea(j,kc) + real(qk * fdr(i,j) * cmp(i,j,kc) * dts, real64)
              end do
            end if
          end if
        else if (qk < 0.0) then
          if (g%x(in,jn) > 0) then
            dvi = dvi - qk * fdr(in,jn)
            ink(1:nc) = ink(1:nc) - qk * fdr(in,jn) * cmp(in,jn,1:nc)
          end if
        end if
      end do
      if (dvi > 0.0 .or. dvo > 0.0) then
        winv = 1.0
        if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
        cvt = dts * gm%wrk%ainv * winv * gm%poroi
        hout = dvo * cvt
        hin = dvi * cvt
        ink(1:nc) = ink(1:nc) * cvt
        sd0 = max(s%sd(i,j), 0.0)
        fa(1:nc) = s%bmf(i,j,1:nc)
        fb(1:nc) = gm%bmx%fs(i,j,1:nc)
        ! (a) 流出: 柱の上から hout を取り去る(土層は min(hout, sd0)、残りは基岩)
        sdr = sd0
        if (hout > 0.0) then
          le = min(gm%bmx%la, sd0)
          a(1:nc) = max(le - hout, 0.0) * fa(1:nc)          ! 交換層に残る分(深い流出なら 0 = 下層から作り直す)
          call bmix_update(nc, gm%bmx%la, sd0, -min(hout, sd0), a, fa, fb, vc)
          vclip = vclip + vc / gm%wrk%ainv / winv
          sdr = sd0 - min(hout, sd0)
          t3 = max(hout - sd0, 0.0)
          if (t3 > 0.0) then
            w = 1.0
            if (allocated(gm%bmx%wf)) w = gm%bmx%wf(i,j)
            do kc = 1, nc
              gm%bmx%rfrock(j,kc) = gm%bmx%rfrock(j,kc) + real(t3 * gm%bmx%rfr(kc) * w, real64)
            end do
          end if
        end if
        ! (b) 流入: 入ってきた組成で積む(土層厚 0 なら流入の組成で交換層を作る)
        if (hin > 0.0) then
          le = min(gm%bmx%la, sdr)
          a(1:nc) = le * fa(1:nc) + ink(1:nc)
          call bmix_update(nc, gm%bmx%la, sdr, hin, a, fa, fb, vc)
          vclip = vclip + vc / gm%wrk%ainv / winv
        end if
        s%z(i,j) = s%z(i,j) + (hin - hout)
        s%sd(i,j) = sdr + hin
        s%ht(i,j) = max(s%ht(i,j) - hout, 0.0) + hin
        s%bmf(i,j,1:nc) = fa(1:nc)
        gm%bmx%fs(i,j,1:nc) = fb(1:nc)
        dm = 0.0
        do kc = 1, nc
          dm = dm + fa(kc) * gm%bmx%d(kc)
        end do
        s%bmdm(i,j) = dm
        ! 浸食で地下水容量が現在の貯留を下回ったら、超過分を地表水へ渡す(apply_bedrock と同じ)
        if (s%gw_active) then
          cap = s%sd(i,j) * g%sy0
          if (s%hg(i,j) > cap) then
            fx = s%hg(i,j) - cap
            s%hg(i,j) = cap
            if (sect_cell(s, i, j)) then
              call sect_add_vh(s, i, j, fx * gw_to_h(s, i, j))
            else
              s%h(i,j) = s%h(i,j) + fx * gw_to_h(s, i, j)
            end if
          end if
        end if
      end if
      ! 張り出し量 u は、岩屑が到着した(埋没)か、自身が崩落中の柱なら 0 に戻す(calc_rockfall と同じ)
      if (gm%rf%uc > 0.0) then
        if (dvi > 0.0 .or. gm%rf%col(i,j) > 0.5) gm%rf%u(i,j) = 0.0
      end if
    end do
  end do
  !$omp end parallel do
  gm%bmx%vclip = gm%bmx%vclip + vclip
  do kc = 1, nc
    call par_halo_cell(s%bmf(:,:,kc))
  end do
  call bmix_update_dm(gm, s)
end subroutine


!----------------------------------------------------------------------
! 区間流入の粒径階ごとの給砂(apply_bedfeed の粒径階版。§84.9): 流入セルの交換層に入れ、
! z・sd を共動更新する(土層厚 0 のセルでは給砂の組成で交換層を作る)
!----------------------------------------------------------------------
module subroutine apply_bedfeed_bmix(gm, g, s, b, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_boundary), intent(in) :: b
  real, intent(in) :: dts
  integer :: i, j, kc, nc
  real :: winvd, cvt, sd0, dz, le, vc, vclip, dm
  real :: a(1:nbmixmax), fa(1:nbmixmax), fb(1:nbmixmax), dzk(1:nbmixmax)

  nc = gm%bmx%nc
  vclip = 0.0
  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)
  !$omp parallel do schedule(static) reduction(+: vclip) private(i, j, kc, winvd, cvt, sd0, dz, le, vc, dm, a, fa, fb, dzk) &
  !$omp   default(none) shared(dcp, g, b, nc, chn, dts, gm, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (all(b%qbink(i,j,1:nc) <= 0.0)) cycle
      winvd = 1.0
      if (chn%have_width) winvd = 1.0 / chn%wfrac(i,j)
      cvt = dts * gm%wrk%ainv * winvd * gm%poroi
      dzk(1:nc) = max(b%qbink(i,j,1:nc), 0.0) * cvt
      dz = sum(dzk(1:nc))
      sd0 = s%sd(i,j)
      le = min(gm%bmx%la, max(sd0, 0.0))
      a(1:nc) = le * s%bmf(i,j,1:nc) + dzk(1:nc)
      s%z(i,j) = s%z(i,j) + dz
      s%sd(i,j) = s%sd(i,j) + dz
      fa(1:nc) = s%bmf(i,j,1:nc)
      fb(1:nc) = gm%bmx%fs(i,j,1:nc)
      call bmix_update(nc, gm%bmx%la, sd0, dz, a, fa, fb, vc)
      s%bmf(i,j,1:nc) = fa(1:nc)
      gm%bmx%fs(i,j,1:nc) = fb(1:nc)
      vclip = vclip + vc / gm%wrk%ainv / winvd
      dm = 0.0
      do kc = 1, nc
        dm = dm + fa(kc) * gm%bmx%d(kc)
      end do
      s%bmdm(i,j) = dm
      do kc = 1, nc
        gm%bmx%feedrow(j,kc) = gm%bmx%feedrow(j,kc) + real(max(b%qbink(i,j,kc), 0.0) * dts, real64)
      end do
    end do
  end do
  !$omp end parallel do
  gm%bmx%vclip = gm%bmx%vclip + vclip
  call par_halo_cell(s%z)
  call par_halo_cell(s%sd)
  do kc = 1, nc
    call par_halo_cell(s%bmf(:,:,kc))
  end do
end subroutine


!----------------------------------------------------------------------
! 浮遊砂の E-D 交換の混合粒径版(f_suspend と f_bedmix。段 2。§122。calc_suspend の写し)
!   浮遊砂 hs は最も細かい粒径階 1(susp_d50 = d_1)。平衡濃度に交換層の粒径階 1 の割合 F_1 を掛け
!   (利用可能率。f_bedfines の min(1, sf/min(L_a, sd)) と同じ考え方)、
!   1 回の巻き上げは交換層にある粒径階 1 の量
!   L_e F_1 まで(掃流砂の粒径階ごとの供給量制限と同じ)。沈降と乾いたセルへの繰り入れは交換層の粒径階 1 に
!   入る(Hirano の界面の規則。bmix_update)。粒径階 1 は掃流砂としても動く(別の輸送形態として足し合わせる)。
!   台帳は交換を河床の側(exrow。在庫と同じ重み)と浮遊砂の側(esrow。Σ Δhs·gv·wfrac·A)の両方で数える。
!   z・sd の更新と地下水の容量の整合は calc_suspend と同じ。calc_suspend の浸食・沈降の式を変えるときは
!   こちらも同じく変える(波浪場の攪拌・剥離深の拡散・細粒分の帳簿は混合粒径と併用停止なので写していない)
!----------------------------------------------------------------------
module subroutine calc_suspend_bmix(gm, p, g, s, dtw)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dtw       ! 水柱側の実効時間刻み(morfac を含まない)
  integer :: i, j, kc, nc
  real :: hh, taus, ceq, cc, fx, dzb, cap, fxg, afx, tsce, le, sd0, vc, w, wfh, dm, vclip
  real :: a(1:nbmixmax), fa(1:nbmixmax), fb(1:nbmixmax)
  real(real64) :: acell8
  logical :: ssh                  ! 斜面に沿う底面せん断(f_gravity_correction = 2。§93)
  logical :: gva                  ! 家屋の空隙率(fn_gv。§148.4。河床の変化は fx·gv をセル全体に均す)

  nc = gm%bmx%nc
  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)
  ssh = slope_shear_on()
  gva = g%gv_active
  acell8 = real(g%dx, real64) * real(g%dy, real64)
  vclip = 0.0
  !$omp parallel do schedule(static) reduction(+: vclip) &
  !$omp   private(i, j, kc, hh, taus, ceq, cc, fx, dzb, cap, fxg, afx, tsce, le, sd0, vc, w, wfh, dm, a, fa, fb) &
  !$omp   default(none) shared(dcp, g, s, gm, p, ssh, sct, dtw, gva, nc, chn, acell8)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      sd0 = s%sd(i,j)
      le = min(gm%bmx%la, max(sd0, 0.0))
      if (s%h(i,j) <= p%dd) then
        ! 乾燥セル: 浮遊分を全量河床へ(交換層の粒径階 1 に入る)
        if (s%hs(i,j) <= 0.0) cycle
        fx = -s%hs(i,j)
      else
        ! 平衡濃度(粒径 d_1。浸食レート E = wf・ceq に相当する濃度換算)
        hh = max(s%h(i,j), p%dv)
        taus = g%rn(i,j)**2 * s%vv(i,j)**2 / (gm%sgrav * gm%sd50 * hh**(1.0/3.0))
        if (ssh) taus = taus * slope_shear_factor(g, s, i, j)   ! 斜面に沿うせん断(§93)
        ceq = 0.0
        if (gm%f_esform == 1) then
          if (taus > gm%stausc) ceq = gm%esa * (taus / gm%stausc - 1.0)
        else
          ceq = sed_ceq_itakura(gm%sgrav, p%gg, gm%sd50, gm%wf, taus)
        end if
        ! 定着(§84.8): calc_suspend と同じ
        if (gm%f_fixation > 0 .and. ceq > 0.0) then
          afx = s%fx(i,j)
          if (afx > 0.0) then
            if (gm%f_esform == 1) then
              tsce = gm%stausc * (1.0 + gm%fix%ctau * afx)
              ceq = 0.0
              if (taus > tsce) ceq = gm%esa * (taus / tsce - 1.0)
            else
              ceq = ceq / (1.0 + gm%fix%ctau * afx)
            end if
          end if
        end if
        ! 利用可能率 = 交換層の粒径階 1 の割合 F_1(§122)
        ceq = ceq * s%bmf(i,j,1)
        cc = 0.0
        if (s%hs(i,j) > 0.0) then
          if (sct%have_sect) then
            cc = s%hs(i,j) / sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
          else
            cc = s%hs(i,j) / s%h(i,j)
          end if
        end if
        fx = gm%wf * (ceq - gm%beta * cc) * dtw
        if (sct%have_sect) fx = fx * sect_sigma(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
        if (fx > 0.0) then
          ! 交換層にある粒径階 1 の量まで(河床側は ×morfac・poroi で減るため換算して制限。
          ! 家屋の空隙率のセルは ×gv も。§148.4)
          if (gva) then
            fx = min(fx, le * s%bmf(i,j,1) / (gm%morfac * gm%poroi * s%gv(i,j)))
          else
            fx = min(fx, le * s%bmf(i,j,1) / (gm%morfac * gm%poroi))
          end if
        else
          fx = max(fx, -max(s%hs(i,j), 0.0))    ! 沈降は浮遊量まで
        end if
        if (fx == 0.0) cycle
      end if
      s%hs(i,j) = s%hs(i,j) + fx
      dzb = -fx * gm%morfac * gm%poroi
      if (gva) dzb = dzb * s%gv(i,j)       ! 家屋の空隙率: セル全体に均す(§148.4)
      if (dzb < -max(sd0, 0.0)) dzb = -max(sd0, 0.0)
      ! Hirano の交換(粒径階 1 だけが出入りする)
      a(1:nc) = le * s%bmf(i,j,1:nc)
      a(1) = a(1) + dzb
      fa(1:nc) = s%bmf(i,j,1:nc)
      fb(1:nc) = gm%bmx%fs(i,j,1:nc)
      call bmix_update(nc, gm%bmx%la, sd0, dzb, a, fa, fb, vc)
      s%bmf(i,j,1:nc) = fa(1:nc)
      gm%bmx%fs(i,j,1:nc) = fb(1:nc)
      dm = 0.0
      do kc = 1, nc
        dm = dm + fa(kc) * gm%bmx%d(kc)
      end do
      s%bmdm(i,j) = dm
      ! 共動更新(z と sd が同じ Δz で動く。calc_suspend と同じ)
      s%z(i,j) = s%z(i,j) + dzb
      s%sd(i,j) = s%sd(i,j) + dzb
      ! 台帳: 河床の側(在庫と同じ重み = 河道平面積率)と浮遊砂の側(gv·wfrac·A)
      w = 1.0
      if (allocated(gm%bmx%wf)) w = gm%bmx%wf(i,j)
      vclip = vclip + vc * w / gm%wrk%ainv
      gm%bmx%exrow(j) = gm%bmx%exrow(j) - real(dzb * w, real64)
      wfh = 1.0
      if (chn%have_width) wfh = chn%wfrac(i,j)
      gm%bmx%esrow(j) = gm%bmx%esrow(j) + real(fx, real64) * real(s%gv(i,j), real64) * real(wfh, real64) * acell8
      ! 浸食で地下水容量が現在の貯留を下回ったら、超過分を地表水へ渡す(calc_suspend と同じ)
      if (s%gw_active) then
        cap = s%sd(i,j) * g%sy0
        if (s%hg(i,j) > cap) then
          fxg = s%hg(i,j) - cap
          s%hg(i,j) = cap
          if (sect_cell(s, i, j)) then
            call sect_add_vh(s, i, j, fxg * gw_to_h(s, i, j))
          else
            s%h(i,j) = s%h(i,j) + fxg * gw_to_h(s, i, j)
          end if
        end if
      end if
    end do
  end do
  !$omp end parallel do
  gm%bmx%vclip = gm%bmx%vclip + vclip
  ! 次の掃流砂の更新が近傍の組成を読むので、交換層の組成と d_m をハロまで揃える
  do kc = 1, nc
    call par_halo_cell(s%bmf(:,:,kc))
  end do
  call bmix_update_dm(gm, s)
end subroutine


!----------------------------------------------------------------------
! Hirano の交換と組成の更新(1 セル。plan §3.4)
!   a: 交換層の内容(厚さ。流出入・給砂を反映した後。和 = L_e + dz)
!   界面(z − L_e)が上がるとき: 交換層の余り t を交換層の組成で下層へ(下層は一様に混ぜる)
!   下がるとき: 不足 dd を下層から下層の組成で交換層へ
!   土層がなくなったら組成は前の値のまま(次に積もるとき入る土砂の組成で作り直す)。
!   丸めの負の内容は 0 にして、動かした厚さを vc に返す。
!   厚さが倍精度の下限に近い膜(1e-307 m 級。流れの土砂が幾何級数で減った末の堆積でできる)では、内容と下層
!   からの補充の積がすべて 0 に落ちて(-Ofast では正規化数より小さい値が 0 になる)割合の和が 0 になりうる。
!   そのときは交換層を下層の組成にする(割合がすべて 0 のままだと、平均粒径 d_m が 0 になり、遮蔽係数の
!   計算が 0 除算になる。developer.md §139.7)
!----------------------------------------------------------------------
pure subroutine bmix_update(nc, la, sd0, dz, a, fa, fb, vc)
  integer, intent(in) :: nc
  real, intent(in) :: la, sd0, dz
  real, intent(inout) :: a(:)
  real, intent(inout) :: fa(:), fb(:)
  real, intent(out) :: vc
  real :: le, ls, sd1, le1, ls1, tot, t, dd, sm
  integer :: kc

  vc = 0.0
  le = min(la, max(sd0, 0.0))
  ls = max(sd0, 0.0) - le
  sd1 = max(sd0, 0.0) + dz
  if (sd1 <= 0.0) return
  le1 = min(la, sd1)
  ls1 = sd1 - le1
  do kc = 1, nc
    if (a(kc) < 0.0) then
      vc = vc - a(kc)
      a(kc) = 0.0
    end if
  end do
  tot = sum(a(1:nc))
  if (tot >= le1) then
    if (tot > 0.0) fa(1:nc) = a(1:nc) / tot
    t = tot - le1
    if (t > 0.0 .and. ls1 > 0.0) fb(1:nc) = (ls * fb(1:nc) + t * fa(1:nc)) / (ls + t)
  else
    dd = le1 - tot
    fa(1:nc) = (a(1:nc) + dd * fb(1:nc)) / le1
  end if
  sm = sum(fa(1:nc))
  if (sm > 0.0) then
    fa(1:nc) = fa(1:nc) / sm
  else
    fa(1:nc) = fb(1:nc)
  end if
  sm = sum(fb(1:nc))
  if (sm > 0.0) fb(1:nc) = fb(1:nc) / sm
end subroutine


!----------------------------------------------------------------------
! 遮蔽係数 ξ = τ*c,k / τ*cm(修正 Egiazaroff。芦田・道上 1972 式 (31))。r = d_k / d_m
!   r < 0.4: ξ = 0.85 / r、r ≥ 0.4: ξ = {log10 19 / log10(19 r)}²。hid = 0 は遮蔽なし(ξ = 1)
!   原典の式 (31) は u*c,k² / u*cm² = τc,k / τcm(r < 0.4 で 0.85、r ≥ 0.4 で {log10 19 / log10(19 r)}² r)で
!   書かれ、ξ はその無次元形(1/r 倍)。境界 r = 0.4 は原典どおり対数の側(本文で確認。2026-11-23)
!----------------------------------------------------------------------
pure function bmix_xi(hid, r) result(xi)
  integer, intent(in) :: hid
  real, intent(in) :: r
  real :: xi
  if (hid == 0) then
    xi = 1.0
  else if (r < 0.4) then
    xi = 0.85 / r
  else
    xi = (log10(19.0) / log10(19.0 * r))**2
  end if
end function


!----------------------------------------------------------------------
! 無次元流砂量(qbs_form と同じ式。芦田・道上 / MPM)
!----------------------------------------------------------------------
pure function bmix_qbs(form, taus, tsc) result(qbs)
  integer, intent(in) :: form
  real, intent(in) :: taus, tsc
  real :: qbs
  if (form == 1) then
    qbs = 17.0 * taus**1.5 * (1.0 - tsc / taus) * (1.0 - sqrt(tsc / taus))
  else
    qbs = 8.0 * (taus - tsc)**1.5
  end if
end function


!----------------------------------------------------------------------
! 累積割合 pct の粒径(粒径階の累積を粒径の対数で補間。最初の粒径階で届けばその粒径)
!----------------------------------------------------------------------
pure function bmix_dpct(nc, d, f, pct) result(dp)
  integer, intent(in) :: nc
  real, intent(in) :: d(:), f(:), pct
  real :: dp
  real :: cum, cprev, w
  integer :: kc
  cum = 0.0
  dp = d(nc)
  do kc = 1, nc
    cprev = cum
    cum = cum + f(kc)
    if (cum >= pct) then
      if (kc == 1 .or. cum <= cprev) then
        dp = d(kc)
      else
        w = (pct - cprev) / (cum - cprev)
        dp = exp(log(d(kc-1)) + w * (log(d(kc)) - log(d(kc-1))))
      end if
      return
    end if
  end do
end function


!----------------------------------------------------------------------
! 平衡二次流の河床近傍横断流速比 r = N* h κ(eval_secflow の写し。§84.3)
!----------------------------------------------------------------------
subroutine eval_secflow_bmix(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j
  real :: ux, uy, vx, vy, kap, r

  !$omp parallel do schedule(static) private(i, j, ux, uy, vx, vy, kap, r) &
  !$omp   default(none) shared(dcp, g, s, p, gm)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      r = 0.0
      if (g%x(i,j) > 0) then
        if (g%sw(i,j) <= 0 .and. s%h(i,j) > p%dd .and. s%vv(i,j) > gm%flv%vmin) then
          if (wet4_bmix(p, g, s, i, j)) then
            ux = (s%u(i+1,j) - s%u(i-1,j)) / (2 * g%dx)
            vx = (s%v(i+1,j) - s%v(i-1,j)) / (2 * g%dx)
            uy = (s%u(i,j+1) - s%u(i,j-1)) / (2 * g%dy)
            vy = (s%v(i,j+1) - s%v(i,j-1)) / (2 * g%dy)
            kap = (s%u(i,j)**2 * vx - s%v(i,j)**2 * uy &
                   + s%u(i,j) * s%v(i,j) * (vy - ux)) / s%vv(i,j)**3
            r = gm%flv%nstar * s%h(i,j) * kap
            r = max(-gm%flv%rmax, min(gm%flv%rmax, r))
          end if
        end if
      end if
      gm%flv%rsec(i,j) = r
    end do
  end do
  !$omp end parallel do
end subroutine


pure function wet4_bmix(p, g, s, i, j) result(ok)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  logical :: ok
  integer :: k, in, jn
  ok = .true.
  do k = 2, 7, 5               ! k = 2 (j-1), 7 (j+1)
    in = i + din(k); jn = j + djn(k)
    if (g%x(in,jn) <= 0) then
      ok = .false.; return
    end if
    if (g%sw(in,jn) > 0 .or. s%h(in,jn) <= p%dd) then
      ok = .false.; return
    end if
  end do
  do k = 4, 5                  ! k = 4 (i-1), 5 (i+1)
    in = i + din(k); jn = j + djn(k)
    if (g%x(in,jn) <= 0) then
      ok = .false.; return
    end if
    if (g%sw(in,jn) > 0 .or. s%h(in,jn) <= p%dd) then
      ok = .false.; return
    end if
  end do
end function


!----------------------------------------------------------------------
! 土石流との併用(f_debris と f_bedmix。段 2c-1。developer.md §139)の、河床との交換の組成
!   流れの土砂 hs は粒径階ごとの柱 s%hsk(和が hs)で運ばれる(m_swflow_enc の advect_solid_classes)。
!   土石流の侵食・堆積は粒径を選ばない: 侵食は河床の組成のまま流れへ、堆積は流れの組成のまま河床へ
!   (高橋・中川・原田 1990 の §1「ある深さにわたって全ての粒子を剥す」、高橋・中川・山敷 1991 の式 (6))。
!   土石流の式(平衡濃度・抵抗・交換速度)は代表粒径 db_d50 の単一粒径のままで、合計の交換量 fx
!   (固体の柱。calc_debris のパス 1 が gm%dbr%fx に書く)と z・sd・hs の更新は calc_debris のパス 2 が行う。
!   本手続きはパス 1 の後・パス 2 の前(s%sd・s%hs が時刻 n のまま)に呼ばれ、同じ fx を粒径階に分ける:
!     侵食(fx > 0): 柱の上から e = fx·morfac/(1 − λ) を取り去る。交換層から t1 = min(e, L_e)、残り t2 は
!       下層から(掃流砂と違い交換層厚で頭打ちにしない。崩落と同じ。§123)。その組成で s%hsk へ
!     堆積(fx < 0。乾いたセルへの全量の繰り入れと低速凝集を含む): そのセルの流れの組成 hsk_k / Σ hsk で
!       河床へ(交換層に入り、Hirano の界面の規則で下層へ。bmix_update)。全量の堆積では柱をすべて移す
!   ここに入るときは hs = Σ hsk(浅水流が毎ステップ hs を柱の和に置き換える)。柱の和が 0 以下で流れの
!   組成が決まらないセル(丸めの水準の hs だけで起こる)は、交換層の組成で積んで数える(nhneg)。
!   台帳: 河床から流れへ出た粒径階ごとの量を、河床の側(dbxrow。在庫と同じ重み)と流れの側(dbsrow)で数える。
!   calc_debris の交換量の作り方(可動層クランプ・浮遊量クランプ)を変えるときは、ここの取り去り方・
!   積み方がその fx と合うことを確かめること。組成のハロは debris_slide_bmix が同期する
!----------------------------------------------------------------------
module subroutine debris_exchange_bmix(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j, kc, nc, nneg
  real :: fx, e, dz, sd0, le, t1, t2, hsum, vc, vclip, w, wfh, dm, cvt
  real :: cv                            ! セルの換算(家屋の空隙率のセルは cvt·gv。§148.4)
  logical :: gva
  real :: a(1:nbmixmax), fa(1:nbmixmax), fb(1:nbmixmax), dk(1:nbmixmax), dh(1:nbmixmax)
  real(real64) :: acell8

  nc = gm%bmx%nc
  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)
  acell8 = real(g%dx, real64) * real(g%dy, real64)
  cvt = gm%morfac * gm%poroi            ! 固体の柱 → 河床のかさの厚さ(calc_debris の dzb と同じ換算)
  gva = g%gv_active                     ! 家屋の空隙率: 河床(セル平均)の変化は ×gv(calc_debris の dzc と同じ)
  vclip = 0.0
  nneg = 0
  !$omp parallel do schedule(static) reduction(+: vclip, nneg) &
  !$omp   private(i, j, kc, fx, e, dz, sd0, le, t1, t2, hsum, vc, w, wfh, dm, a, fa, fb, dk, dh, cv) &
  !$omp   default(none) shared(dcp, g, gm, cvt, gva, s, nc, chn, acell8)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      fx = gm%dbr%fx(i,j)
      if (fx == 0.0) cycle
      cv = cvt
      if (gva) cv = cvt * s%gv(i,j)
      sd0 = max(s%sd(i,j), 0.0)
      le = min(gm%bmx%la, sd0)
      fa(1:nc) = s%bmf(i,j,1:nc)
      fb(1:nc) = gm%bmx%fs(i,j,1:nc)
      if (fx > 0.0) then
        ! 侵食: 柱の上から e を取り去る(交換層 t1 → 下層 t2)
        e = min(fx * cv, sd0)
        if (e <= 0.0) cycle
        t1 = min(e, le)
        t2 = e - t1
        dk(1:nc) = t1 * fa(1:nc) + t2 * fb(1:nc)        ! 河床を出る粒径階ごとのかさの厚さ(和 e)
        dh(1:nc) = dk(1:nc) * (fx / e)                  ! 流れに入る粒径階ごとの固体の柱(和 fx)
        a(1:nc) = (le - t1) * fa(1:nc)                  ! 交換層に残る分(深い侵食なら 0 = 下層から作り直す)
        call bmix_update(nc, gm%bmx%la, sd0, -e, a, fa, fb, vc)
      else
        ! 堆積: 流れの組成で河床へ
        hsum = 0.0
        do kc = 1, nc
          dh(kc) = max(s%hsk(i,j,kc), 0.0)
          hsum = hsum + dh(kc)
        end do
        dz = -fx * cv
        if (hsum <= 0.0) then
          ! 流れの組成が決まらない: 交換層の組成で積み、柱は動かさない
          nneg = nneg + 1
          dh(1:nc) = 0.0
          dk(1:nc) = dz * fa(1:nc)
        else
          if (-fx < hsum) dh(1:nc) = dh(1:nc) * (-fx / hsum)   ! 一部の堆積(全量なら柱の正の分をすべて)
          dk(1:nc) = dh(1:nc) * cv
          dh(1:nc) = -dh(1:nc)
        end if
        a(1:nc) = le * fa(1:nc) + dk(1:nc)
        dk(1:nc) = -dk(1:nc)                            ! 河床を出る量(負 = 河床に入る)
        call bmix_update(nc, gm%bmx%la, sd0, dz, a, fa, fb, vc)
      end if
      s%hsk(i,j,1:nc) = s%hsk(i,j,1:nc) + dh(1:nc)
      s%bmf(i,j,1:nc) = fa(1:nc)
      gm%bmx%fs(i,j,1:nc) = fb(1:nc)
      dm = 0.0
      do kc = 1, nc
        dm = dm + fa(kc) * gm%bmx%d(kc)
      end do
      s%bmdm(i,j) = dm
      ! 台帳: 河床の側(在庫と同じ重み = 河道平面積率)と流れの側(gv·wfrac·A)
      w = 1.0
      if (allocated(gm%bmx%wf)) w = gm%bmx%wf(i,j)
      wfh = 1.0
      if (chn%have_width) wfh = chn%wfrac(i,j)
      vclip = vclip + vc * w / gm%wrk%ainv
      do kc = 1, nc
        gm%bmx%dbxrow(j,kc) = gm%bmx%dbxrow(j,kc) + real(dk(kc) * w, real64)
        gm%bmx%dbsrow(j,kc) = gm%bmx%dbsrow(j,kc) &
                              + real(dh(kc), real64) * real(s%gv(i,j), real64) * real(wfh, real64) * acell8
      end do
    end do
  end do
  !$omp end parallel do
  gm%bmx%vclip = gm%bmx%vclip + vclip
  gm%bmx%nhneg = gm%bmx%nhneg + nneg
end subroutine


!----------------------------------------------------------------------
! 土石流との併用の、河床との交換の組成: 侵食を動ける粒径階に限る写し(f_dbsel = 1・2。段 2c-4。developer.md §143)
!   debris_exchange_bmix の写しで、違うのは侵食(fx > 0)の枝だけ(堆積の枝と台帳は同じ。debris_exchange_bmix の
!   それらを変えるときは、ここも同じく変えること)。calc_debris がパス 1 の後・パス 2 の前に呼び、本手続きは
!   侵食量 gm%dbr%fx を書き換える(パス 2 はその値を適用する)。
!   出典: 高橋・井上・中川・里深 (2000) 水工学論文集 44, 717–722(式 (19)〜(21))、Takahashi, Nakagawa, Satofuka &
!     Kawaike (2001) J. Natural Disaster Science 23(2), 65–82(式 (26) と型の区分)。
!     土石流・掃流状集合流動の型: 流れで動かせる最大の粒子の粒径は流動深と同じと仮定する。動ける粒径階
!       k ≤ k2(d_k ≤ h)だけを侵食し、動ける粗粒子の割合を K3 = Σ_{動ける} f_bLk(f_bLk は河床表層の割合)として、
!       粒径階ごとの(実質の)侵食速度を i_sbk = i_sb0 K3 f_bLk C*L(動けない粒径階は 0)とする(2000 年の式 (21)、
!       2001 年の式 (26)。i_sb0 は粒径を選ばない侵食速度)。同じ箇所の本文は「i_sb0 K3 がバルクの侵食速度を表す」と
!       述べるが、式 (21) の和を空隙込みに直すと Σ_k i_sbk / C*L = i_sb0 K3² で、本文と式が K3 の 1 乗分合わない
!       (2001 年の式 (31) は i_sb = Σ_k i_sbk / C*L)。
!     掃流の型(2001 年の論文は水面勾配 tanθ ≤ 0.03。式 (10)〜(12) の区分): 限界掃流力が、侵食される粒径を決める
!       (修正 Egiazaroff。式 (16)・(17))。
!     河床表層の組成は厚さ δm の層で追う(2001 年の式 (39)・(40))。本コードでは交換層(厚さ bmix_la)と Hirano の
!       交換(bmix_update)がその役をする。
!   ここでの扱い:
!     - f_dbsel = 1 は式の印字どおり: 粒径階 k の侵食速度 i K3 F_k(かさの侵食速度 i K3²)。f_dbsel = 2 は本文の
!       かさの侵食速度に合わせた形: 粒径階 k の侵食速度 i F_k(かさの侵食速度 i K3。動ける粒径階の侵食速度が
!       粒径を選ばない式と同じになる)。i は、パス 1 が作った fx(代表粒径 db_d50 の単一粒径の式)。F_k は交換層の
!       割合(細粒を別の相にしないので、全粒径階が原典の粗粒子に当たる)。河床の低下は、どちらも出ていった
!       粒径階の和(粒径階ごとの保存が厳密)。
!     - 型の区分は、パス 1 の高橋・中川の式が平衡濃度に使うのと同じ流動面の勾配(gm%dbr%tsel。calc_debris が
!       侵食するセルだけ入れる)が db_seltan(既定 0.03)を超えるかどうか。
!     - 流動深は h + h_s(パス 1 の混合流動深と同じ。時刻 n)。
!     - 掃流の型の判定は、掃流砂の写し(calc_fluvial_bmix・_tp)と同じ掃流力と限界(τ*_k = base / d_k >
!       τ*c ξ_k。base はマニング閉じ・有効掃流力の比・斜面に沿うせん断。d_m と D84 はそのセルの交換層)を、
!       エッジの平均ではなくセルの値で求める(独自の当てはめ。出典の式 (13)〜(15) は水深 × 勾配の掃流力と
!       勾配に依存する限界)。
!     - 動けない粒径階が 1 つもないセル(全粒径階が動ける)は、debris_exchange_bmix と同じ取り去り方
!       (柱の上から。交換層厚で頭打ちにしない)にする。f_dbsel = 0 の結果と丸めまで同じ。
!     - 動けない粒径階があるセルは、交換層から動ける粒径階だけを、その割合の比で取り去る。1 回の更新で
!       取り去れるのは、交換層にある動ける粒径階の量 L_e K3 まで(独自の上限。掃流砂の粒径階ごとの
!       供給量制限と同じ考え方。下層から入る分は次の更新から数える)。取り去った分は Hirano の交換で下層から
!       下層の組成で補われるので、動けない粒径階の割合が増えていく(F_k の増え方は dF_k/dΔ = 下層の割合 / L_a)。
!   回数(ランク局所に数え、終了時に全ランクの合計を表示): 動けない粒径階があって侵食を減らした数 nselk、
!     そのうち上限が働いた数 nsell
!----------------------------------------------------------------------
module subroutine debris_exchange_bmix_sel(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j, kc, nc, nneg, nsel, nlim
  real :: fx, e, dz, sd0, le, t1, t2, hsum, vc, vclip, w, wfh, dm, cvt
  real :: cv                            ! セルの換算(家屋の空隙率のセルは cvt·gv。§148.4)
  logical :: gva
  real :: hm, hh, base, dme, kmov, kfac
  logical :: ssh, d84m, allmv, kprint
  real :: a(1:nbmixmax), fa(1:nbmixmax), fb(1:nbmixmax), dk(1:nbmixmax), dh(1:nbmixmax)
  logical :: mv(1:nbmixmax)
  real(real64) :: acell8

  nc = gm%bmx%nc
  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)
  acell8 = real(g%dx, real64) * real(g%dy, real64)
  cvt = gm%morfac * gm%poroi            ! 固体の柱 → 河床のかさの厚さ(calc_debris の dzb と同じ換算)
  gva = g%gv_active                     ! 家屋の空隙率: 河床(セル平均)の変化は ×gv(calc_debris の dzc と同じ)
  ssh = slope_shear_on()
  d84m = gm%flv%d84map                  ! 抵抗分割の D84 を組成から求める構成(calc_fluvial_bmix_tp と同じ)
  kprint = (gm%f_dbsel == 1)            ! 粒径階ごとの侵食速度に K3 をもう 1 つ掛ける(式の印字どおり)
  vclip = 0.0
  nneg = 0
  nsel = 0
  nlim = 0
  !$omp parallel do schedule(static) reduction(+: vclip, nneg, nsel, nlim) &
  !$omp   private(i, j, kc, fx, e, dz, sd0, le, t1, t2, hsum, vc, w, wfh, dm, a, fa, fb, dk, dh, &
  !$omp           hm, hh, base, dme, kmov, kfac, allmv, mv, cv) &
  !$omp   default(none) shared(dcp, g, gm, cvt, gva, s, nc, p, d84m, ssh, kprint, chn, acell8)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      fx = gm%dbr%fx(i,j)
      if (fx == 0.0) cycle
      cv = cvt
      if (gva) cv = cvt * s%gv(i,j)
      sd0 = max(s%sd(i,j), 0.0)
      le = min(gm%bmx%la, sd0)
      fa(1:nc) = s%bmf(i,j,1:nc)
      fb(1:nc) = gm%bmx%fs(i,j,1:nc)
      if (fx > 0.0) then
        ! --- 侵食: 動ける粒径階の判定 ---
        if (gm%dbr%tsel(i,j) > gm%db_seltan) then
          ! 土石流・掃流状集合流動の型: 粒径が流動深以下の粒径階が動ける
          hm = s%h(i,j) + max(s%hs(i,j), 0.0)
          do kc = 1, nc
            mv(kc) = (gm%bmx%d(kc) <= hm)
          end do
        else
          ! 掃流の型: 限界掃流力を超える粒径階が動ける(掃流砂の写しと同じ閉じを、セルの値で)
          dme = 0.0
          do kc = 1, nc
            dme = dme + fa(kc) * gm%bmx%d(kc)
          end do
          hh = max(s%h(i,j), p%dv)
          if (d84m) then
            base = taupart_phi(gm%flv, hh, bmix_dpct(nc, gm%bmx%d, fa, 0.84))
          else
            base = taufac_h(gm%flv, hh)
          end if
          base = base * g%rn(i,j)**2 * s%vv(i,j)**2 / (gm%sgrav * hh**(1.0/3.0))
          if (ssh) base = base * slope_shear_factor(g, s, i, j)
          do kc = 1, nc
            mv(kc) = .false.
            if (dme > 0.0) then
              mv(kc) = (base / gm%bmx%d(kc) > gm%tausc * bmix_xi(gm%bmx%hiding, gm%bmx%d(kc) / dme))
            end if
          end do
        end if
        allmv = .true.
        kmov = 0.0
        do kc = 1, nc
          if (mv(kc)) then
            kmov = kmov + fa(kc)
          else
            allmv = .false.
          end if
        end do
        if (allmv) then
          ! 全粒径階が動ける: debris_exchange_bmix と同じ(柱の上から e を取り去る。交換層 t1 → 下層 t2)
          e = min(fx * cv, sd0)
          if (e <= 0.0) cycle
          t1 = min(e, le)
          t2 = e - t1
          dk(1:nc) = t1 * fa(1:nc) + t2 * fb(1:nc)        ! 河床を出る粒径階ごとのかさの厚さ(和 e)
          dh(1:nc) = dk(1:nc) * (fx / e)                  ! 流れに入る粒径階ごとの固体の柱(和 fx)
          a(1:nc) = (le - t1) * fa(1:nc)                  ! 交換層に残る分(深い侵食なら 0 = 下層から作り直す)
          call bmix_update(nc, gm%bmx%la, sd0, -e, a, fa, fb, vc)
        else
          ! 動けない粒径階がある: 交換層から動ける粒径階だけを取り去る。かさの侵食量は、粒径を選ばない式の
          ! 侵食量に、f_dbsel = 1 では K3²(粒径階ごとに i K3 F_k。式の印字どおり)、2 では K3(粒径階ごとに
          ! i F_k)を掛けた値。K3 = kmov は動ける粒径階の交換層の割合の和。交換層にある動ける粒径階の量までで
          ! 頭打ち
          nsel = nsel + 1
          kfac = kmov
          if (kprint) kfac = kmov * kmov
          e = min(fx * kfac * cv, sd0)
          if (e > le * kmov) then
            e = le * kmov
            nlim = nlim + 1
          end if
          if (e <= 0.0) then
            gm%dbr%fx(i,j) = 0.0                          ! 動ける粒径階が表層にない: 侵食しない
            cycle
          end if
          fx = e / cv
          gm%dbr%fx(i,j) = fx                             ! パス 2 が適用する侵食量を書き換える
          do kc = 1, nc
            dk(kc) = 0.0
            if (mv(kc)) dk(kc) = e * (fa(kc) / kmov)      ! 河床を出る粒径階ごとのかさの厚さ(和 e)
          end do
          dh(1:nc) = dk(1:nc) * (fx / e)                  ! 流れに入る粒径階ごとの固体の柱(和 fx)
          a(1:nc) = le * fa(1:nc) - dk(1:nc)              ! 交換層に残る分(不足は bmix_update が下層から補う)
          call bmix_update(nc, gm%bmx%la, sd0, -e, a, fa, fb, vc)
        end if
      else
        ! 堆積: 流れの組成で河床へ(debris_exchange_bmix と同じ)
        hsum = 0.0
        do kc = 1, nc
          dh(kc) = max(s%hsk(i,j,kc), 0.0)
          hsum = hsum + dh(kc)
        end do
        dz = -fx * cv
        if (hsum <= 0.0) then
          ! 流れの組成が決まらない: 交換層の組成で積み、柱は動かさない
          nneg = nneg + 1
          dh(1:nc) = 0.0
          dk(1:nc) = dz * fa(1:nc)
        else
          if (-fx < hsum) dh(1:nc) = dh(1:nc) * (-fx / hsum)   ! 一部の堆積(全量なら柱の正の分をすべて)
          dk(1:nc) = dh(1:nc) * cv
          dh(1:nc) = -dh(1:nc)
        end if
        a(1:nc) = le * fa(1:nc) + dk(1:nc)
        dk(1:nc) = -dk(1:nc)                            ! 河床を出る量(負 = 河床に入る)
        call bmix_update(nc, gm%bmx%la, sd0, dz, a, fa, fb, vc)
      end if
      s%hsk(i,j,1:nc) = s%hsk(i,j,1:nc) + dh(1:nc)
      s%bmf(i,j,1:nc) = fa(1:nc)
      gm%bmx%fs(i,j,1:nc) = fb(1:nc)
      dm = 0.0
      do kc = 1, nc
        dm = dm + fa(kc) * gm%bmx%d(kc)
      end do
      s%bmdm(i,j) = dm
      ! 台帳: 河床の側(在庫と同じ重み = 河道平面積率)と流れの側(gv·wfrac·A)
      w = 1.0
      if (allocated(gm%bmx%wf)) w = gm%bmx%wf(i,j)
      wfh = 1.0
      if (chn%have_width) wfh = chn%wfrac(i,j)
      vclip = vclip + vc * w / gm%wrk%ainv
      do kc = 1, nc
        gm%bmx%dbxrow(j,kc) = gm%bmx%dbxrow(j,kc) + real(dk(kc) * w, real64)
        gm%bmx%dbsrow(j,kc) = gm%bmx%dbsrow(j,kc) &
                              + real(dh(kc), real64) * real(s%gv(i,j), real64) * real(wfh, real64) * acell8
      end do
    end do
  end do
  !$omp end parallel do
  gm%bmx%vclip = gm%bmx%vclip + vclip
  gm%bmx%nhneg = gm%bmx%nhneg + nneg
  gm%bmx%nselk = gm%bmx%nselk + nsel
  gm%bmx%nsell = gm%bmx%nsell + nlim
end subroutine


!----------------------------------------------------------------------
! 土石流との併用の、斜面安定判定による流動化の組成(f_slide = 1。§139)と、組成のハロの同期
!   calc_debris の中、slide_pass2 の前(s%sd が流動化の前のまま。debris_exchange_bmix とパス 2 の後)に
!   呼ばれる。流動化するセル(gm%dbr%sld)と厚さ dd の決め方は slide_pass2 と同じ(土層の全層、
!   slide_dmax > 0 なら上から slide_dmax)。その厚さの柱の組成を s%hsk へ移す(fluidize_cell_bmix)。
!   slide_pass2 の流動化の厚さの決め方を変えるときは、ここも同じく変えること。
!   f_slide によらず呼ばれ、末尾で交換層の組成のハロを交換して d_m を揃える(このあとの掃流砂が近傍の
!   組成を読む。collective。呼び出しの判定は namelist 由来で全ランク同一)
!----------------------------------------------------------------------
module subroutine debris_slide_bmix(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: dd, vclip
  real(real64) :: acell8

  if (gm%f_slide == 1) then
    acell8 = real(g%dx, real64) * real(g%dy, real64)
    vclip = 0.0
    !$omp parallel do schedule(static) reduction(+: vclip) private(i, j, dd) &
    !$omp   default(none) shared(dcp, g, gm, s, acell8)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (.not. gm%dbr%sld(i,j)) cycle
        dd = s%sd(i,j)
        if (dd <= 0.0) cycle
        if (gm%sl_dmax > 0.0 .and. gm%sl_dmax < dd) dd = gm%sl_dmax
        call fluidize_cell_bmix(gm, s, i, j, dd, acell8, vclip)
      end do
    end do
    !$omp end parallel do
    gm%bmx%vclip = gm%bmx%vclip + vclip
  end if
  call bmix_sync_halo(gm, s)
end subroutine


!----------------------------------------------------------------------
! 土石流との併用の、瞬時流動化の組成(fn_dbinit。§139)
!   release_debris の発火の中、適用の前(s%sd が流動化の前のまま)に呼ばれる。流動化するセルと厚さ dd の
!   決め方は release_debris と同じ(崩壊深、土層厚で頭打ち)。release_debris のそれを変えるときは、
!   ここも同じく変えること。末尾で組成のハロを同期する(発火の判定は全ランク同一 = collective 安全)
!----------------------------------------------------------------------
module subroutine debris_release_bmix(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: dd, vclip
  real(real64) :: acell8

  if (.not. gm%bmx%stock0) call bmix_first_step(gm, g, s)
  acell8 = real(g%dx, real64) * real(g%dy, real64)
  vclip = 0.0
  !$omp parallel do schedule(static) reduction(+: vclip) private(i, j, dd) &
  !$omp   default(none) shared(dcp, g, gm, s, acell8)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dd = gm%dbr%rel(i,j)
      if (dd <= 0.0) cycle
      if (dd > s%sd(i,j)) dd = s%sd(i,j)
      if (dd <= 0.0) cycle
      call fluidize_cell_bmix(gm, s, i, j, dd, acell8, vclip)
    end do
  end do
  !$omp end parallel do
  gm%bmx%vclip = gm%bmx%vclip + vclip
  call bmix_sync_halo(gm, s)
end subroutine


!----------------------------------------------------------------------
! 1 セルの流動化の組成(§139): 柱の上から厚さ dd(かさ)を取り去り(交換層 → 下層)、その組成の固体
! dd/(1 − λ)·… = dd (1 − λ) を粒径階ごとの土砂柱 s%hsk へ移す。z・sd・hs の合計は呼び出し側の後で
! 単一粒径の手続き(slide_pass2・release_debris)が動かす。台帳は debris_exchange_bmix と同じ 2 つの側。
! 並列ループの中から呼ばれる(書くのは自セルと自分の行の台帳だけ。vclip は呼び出し側の reduction の変数)
!----------------------------------------------------------------------
subroutine fluidize_cell_bmix(gm, s, i, j, dd, acell8, vclip)
  type(t_geomorph), intent(inout) :: gm
  type(t_state), intent(inout) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: dd
  real(real64), intent(in) :: acell8
  real, intent(inout) :: vclip
  integer :: kc, nc
  real :: sd0, le, t1, t2, vc, w, wfh, dm
  real :: a(1:nbmixmax), fa(1:nbmixmax), fb(1:nbmixmax), dk(1:nbmixmax)

  nc = gm%bmx%nc
  sd0 = max(s%sd(i,j), 0.0)
  le = min(gm%bmx%la, sd0)
  fa(1:nc) = s%bmf(i,j,1:nc)
  fb(1:nc) = gm%bmx%fs(i,j,1:nc)
  t1 = min(dd, le)
  t2 = dd - t1
  dk(1:nc) = t1 * fa(1:nc) + t2 * fb(1:nc)              ! 河床を出る粒径階ごとのかさの厚さ(和 dd)
  a(1:nc) = (le - t1) * fa(1:nc)
  call bmix_update(nc, gm%bmx%la, sd0, -dd, a, fa, fb, vc)
  if (chn%have_gvw) then
    ! 家屋の空隙率(fn_gv。§148.4): セル平均の厚さ dd の固体を、
    ! 空隙の柱へ 1/gv 倍で(slide_pass2 と同じ)
    s%hsk(i,j,1:nc) = s%hsk(i,j,1:nc) + dk(1:nc) / (gm%poroi * s%gv(i,j))
  else
    s%hsk(i,j,1:nc) = s%hsk(i,j,1:nc) + dk(1:nc) / gm%poroi   ! 固体分 (1 − λ)·dd を粒径階に分けて
  end if
  s%bmf(i,j,1:nc) = fa(1:nc)
  gm%bmx%fs(i,j,1:nc) = fb(1:nc)
  dm = 0.0
  do kc = 1, nc
    dm = dm + fa(kc) * gm%bmx%d(kc)
  end do
  s%bmdm(i,j) = dm
  w = 1.0
  if (allocated(gm%bmx%wf)) w = gm%bmx%wf(i,j)
  wfh = 1.0
  if (chn%have_width) wfh = chn%wfrac(i,j)
  vclip = vclip + vc * w / gm%wrk%ainv
  do kc = 1, nc
    gm%bmx%dbxrow(j,kc) = gm%bmx%dbxrow(j,kc) + real(dk(kc) * w, real64)
    if (chn%have_gvw) then
      gm%bmx%dbsrow(j,kc) = gm%bmx%dbsrow(j,kc) &
                            + real(dk(kc) / (gm%poroi * s%gv(i,j)), real64) * real(s%gv(i,j), real64) &
                              * real(wfh, real64) * acell8
    else
      gm%bmx%dbsrow(j,kc) = gm%bmx%dbsrow(j,kc) &
                            + real(dk(kc) / gm%poroi, real64) * real(s%gv(i,j), real64) * real(wfh, real64) * acell8
    end if
  end do
end subroutine


!----------------------------------------------------------------------
! 交換層の組成のハロを交換し、d_m を揃える(collective)
!----------------------------------------------------------------------
subroutine bmix_sync_halo(gm, s)
  type(t_geomorph), intent(in) :: gm
  type(t_state), intent(inout) :: s
  integer :: kc
  do kc = 1, gm%bmx%nc
    call par_halo_cell(s%bmf(:,:,kc))
  end do
  call bmix_update_dm(gm, s)
end subroutine

end submodule
