!======================================================================
! m_geomorph の submodule: 浮遊砂の E-D 交換(f_suspend)
!   移流本体は m_swflow_enc のステップ内輸送(advect_scalar)が担い、
!   ここは浸食・沈降(E-D)と平衡濃度式のみ。平衡濃度式・沈降速度の
!   補助関数は submodule レベルの私有手続き(contained は使わない。§13)
!======================================================================
submodule(m_geomorph) m_geomorph_suspend
  use m_parallel, only : par_info, par_warn, par_stop, dcp, is_root
  use m_swflow_enc, only : sct, sect_v, sect_sigma   ! σ 断面の濃度解釈(sct%have_sect, sct%sdep。§26)
  use m_swflow_enc, only : slope_shear_on, slope_shear_factor   ! 斜面に沿うせん断(§93)
  use m_sedform, only : t_ceqpar, sed_ceq_itakura, sed_ceq_vanrijn, sed_cbar_river, sed_rubey_wf, &
                        sed_beta_prof        ! 平衡濃度・沈降速度・沈降の係数の式(§84.9・§212・§214・§251)
  use m_boundary, only : m_boundary_set_ceq   ! 平衡濃度給砂が使う係数の登録(§84.9・§167)
  use m_swflow_enc, only : m_swflow_enc_set_secflow   ! 浮遊砂の二次流の輸送の設定口(§182)
  use m_util, only : rtoa
  implicit none

contains

!----------------------------------------------------------------------
module subroutine init_suspend(gm, p, b, list)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_boundary), intent(inout) :: b
  type(t_list_geomorph), intent(in) :: list
  character(len=256) :: msg
  real :: d50, esa                     ! 既定適用後の有効値(§62)
  real :: ck                           ! 浮遊砂の鉛直拡散係数の c_k(susp_secflow・f_suspbeta。§182・§212)

  esa = list%susp_esa
  if (list%f_bedmix > 0) then
    ! 混合粒径(段 2。§122): 浮遊砂は最も細かい粒径階 1。粒径は d_1 で、違う値の指定は止める
    if (list%bmix_d(1) <= 0.0) call par_stop("list_geomorph: f_bedmix=1 requires the class diameters bmix_d")
    if (list%susp_d50 > 0.0 .and. abs(list%susp_d50 - list%bmix_d(1)) > 1.0e-6 * list%bmix_d(1)) then
      call par_stop("list_geomorph: with f_bedmix=1 the suspended load is the finest class; susp_d50 must be " &
                    // "omitted or equal to bmix_d(1)")
    end if
    d50 = gm_param("susp_d50", list%susp_d50, list%bmix_d(1), " m")   ! 粒径階 1 の粒径
  else
    d50 = gm_param("susp_d50", list%susp_d50, 0.0002, " m")   ! 細砂(§62)
  end if
  if (d50 <= 0.0) call par_stop("list_geomorph: f_suspend requires susp_d50 > 0")
  if (list%susp_tausc <= 0.0) call par_stop("list_geomorph: susp_tausc must be > 0")
  if (list%susp_beta <= 0.0) call par_stop("list_geomorph: susp_beta must be > 0")
  if (list%susp_wf < 0.0) call par_stop("list_geomorph: susp_wf must be >= 0")
  select case (list%f_esform)
    case (1)      ! 超過掃流力線形(簡易式)。esa は校正係数(既定 1e-4。§62)
      esa = gm_param("susp_esa", list%susp_esa, 1.0e-4, "")
      if (esa <= 0.0) then
        call par_stop("list_geomorph: f_esform=1 requires susp_esa > 0")
      end if
    case (2)      ! 板倉・岸(定数は原式固定。esa/tausc は不使用)
      continue
    case (3)      ! van Rijn の巻き上げ関数(強い流れの減衰つき。§214)。esa は原式の α、tausc は限界無次元掃流力
      esa = gm_param("susp_esa", list%susp_esa, 3.3e-4, "")
      if (esa <= 0.0) then
        call par_stop("list_geomorph: f_esform=3 requires susp_esa > 0 (coefficient alpha of the pickup function)")
      end if
    case (4)      ! 川の流砂量の式(van Rijn の簡易式)の平衡濃度(§251)。esa は原式の α。流速・水深・粒径だけを使う
      esa = gm_param("susp_esa", list%susp_esa, 0.012, "")
      if (esa <= 0.0) then
        call par_stop("list_geomorph: f_esform=4 requires susp_esa > 0 (coefficient of the transport formula)")
      end if
      if (list%f_wfsed > 0) then
        call par_stop("list_geomorph: f_esform=4 cannot be combined with f_wfsed=1 " &
                      // "(the river transport formula does not include the stirring by waves)")
      end if
      if (gm%vtb) then
        call par_stop("list_geomorph: f_esform=4 cannot be combined with fn_vegturb " &
                      // "(the river transport formula does not use the bed shear stress)")
      end if
      if (is_root .and. (d50 < 0.1e-3 .or. d50 > 2.0e-3)) then
        call par_warn("list_geomorph: the transport formula of f_esform=4 is for sand of 0.1 to 2 mm; susp_d50 = " &
                      // rtoa(d50) // " m is outside this range")
      end if
      call par_info("geomorph: entrainment E = wf*beta*Ce with the equilibrium depth-mean concentration Ce = qs/(U h) of " &
                    // "a river transport formula (f_esform = 4; susp_tausc and sed_rn are not used for it)")
    case default
      call par_stop("list_geomorph: f_esform must be 1(excess-shear linear), 2(Itakura-Kishi), 3(van Rijn pickup) " &
                    // "or 4(river transport formula)")
  end select

  gm%f_esform = list%f_esform
  gm%sd50 = d50
  gm%stausc = list%susp_tausc
  gm%beta = list%susp_beta
  ! 沈降の係数 β を濃度の鉛直の指数分布から求める(§212)。c_k は二次流の輸送(susp_secflow)と共用
  gm%bprof = (list%f_suspbeta > 0)
  if (gm%bprof) then
    if (list%susp_beta /= 1.0) then
      call par_stop("list_geomorph: f_suspbeta=1 takes the settling coefficient from the concentration profile " &
                    // "and cannot be combined with susp_beta (leave it at 1)")
    end if
    if (list%f_wfsed > 0) then
      call par_stop("list_geomorph: f_suspbeta=1 cannot be combined with f_wfsed=1 yet " &
                    // "(the profile does not include the mixing by waves)")
    end if
    gm%sck = gm_param("susp_ck", list%susp_ck, 0.2, "", unset=-9999.0)   ! 藤井ら 2009 の式 (9)
    if (gm%sck <= 0.0) call par_stop("list_geomorph: susp_ck must be > 0")
    call par_info("geomorph: settling coefficient from the exponential concentration profile on " &
                  // "(beta = a/(1 - exp(-a)), a = wf/(ck kappa u*), ck = " // rtoa(gm%sck) // ")")
  end if
  gm%esa = esa
  if (list%susp_wf > 0.0) then
    gm%wf = list%susp_wf
  else
    gm%wf = sed_rubey_wf(gm%sgrav, p%gg, gm%sd50)
    write(msg,'(a,es10.3,a)') "geomorph: suspended sediment settling velocity (Rubey) = ", &
                              gm%wf, " m/s"
    call par_info(trim(msg))
  end if
  ! 平衡濃度式の係数を、このインスタンスの境界条件に登録する(区間流入の平衡濃度給砂
  ! inflow_cs_eq が m_boundary から同じ式で評価するため。§84.9。モジュール変数ではなく
  ! t_boundary に持たせるのは、格子ごとに係数が違う複数インスタンスのため。§167)
  block
    type(t_ceqpar) :: par
    par%form = gm%f_esform; par%esa = gm%esa; par%stausc = gm%stausc
    par%sgrav = gm%sgrav; par%d50 = gm%sd50; par%wf = gm%wf; par%gg = p%gg
    par%rns = gm%rns; par%bprof = gm%bprof; par%ck = gm%sck
    call m_boundary_set_ceq(b, par)
  end block
  ! 浮遊砂の二次流の輸送(§182): 浮遊砂を水深平均の流速に加えて α_s r (−v, u) で運ぶ。r = N* h κ は
  ! 掃流砂の f_secflow と同じ係数、α_s は濃度の鉛直分布(a = w_f/(c_k κ u*))から求める(m_secflow)。
  ! 輸送は流れの側の移流が担うので、係数を m_swflow_enc へ渡す(swflow init より前)
  if (list%susp_secflow > 0) then
    if (list%f_bedmix > 0) then
      call par_stop("list_geomorph: susp_secflow=1 is not supported with f_bedmix=1 yet " &
                    // "(alpha_s depends on the settling velocity of each class)")
    end if
    if (list%f_wfsed > 0) then
      call par_stop("list_geomorph: susp_secflow=1 cannot be combined with f_wfsed=1 yet " &
                    // "(the curvature and alpha_s do not include the wave-driven flow and friction)")
    end if
    if (len_trim(p%fn_nest) > 0) then
      call par_stop("list_geomorph: susp_secflow=1 is not supported with nesting (fn_nest) yet")
    end if
    call set_secflow_coef(gm, list, "susp_secflow")
    if (gm%bprof) then
      ck = gm%sck                      ! 上で読んだ値(β と同じ濃度分布)
    else
      ck = gm_param("susp_ck", list%susp_ck, 0.2, "", unset=-9999.0)   ! 藤井ら 2009 の式 (9)
      if (ck <= 0.0) call par_stop("list_geomorph: susp_ck must be > 0")
    end if
    call m_swflow_enc_set_secflow(gm%sec, ck, gm%wf)
    if (gm%sec%sat > 0) then
      call par_info("geomorph: secondary-flow transport of the suspended sediment on (N* = " &
                    // rtoa(gm%sec%nstar) // ", rmax = " // rtoa(gm%sec%rmax) &
                    // ", vmin = " // rtoa(gm%sec%vmin) // " m/s; saturation f(beta) on)")
    else
      call par_info("geomorph: secondary-flow transport of the suspended sediment on (N* = " &
                    // rtoa(gm%sec%nstar) // ", rmax = " // rtoa(gm%sec%rmax) &
                    // ", vmin = " // rtoa(gm%sec%vmin) // " m/s)")
    end if
  end if
  ! 浮遊砂の体積濃度の上限(§183): 交換の後の体積濃度 hs/(vh + hs) が susp_cmax を超えた分を、その場で河床へ
  ! 移す(XBeach の cmax と同じ扱い)。上限は河床の固体の割合 1 − λ まで。既定(−9999)は上限なし
  if (list%susp_cmax /= -9999.0) then
    if (list%f_bedmix > 0) then
      call par_stop("list_geomorph: susp_cmax is not supported with f_bedmix=1 yet")
    end if
    if (list%susp_cmax <= 0.0 .or. list%susp_cmax > 1.0 - list%fluv_porosity) then
      call par_stop("list_geomorph: susp_cmax must satisfy 0 < susp_cmax <= 1 - fluv_porosity " &
                    // "(volume fraction of the suspended sediment)")
    end if
    gm%scmax = list%susp_cmax
    gm%scap = list%susp_cmax / (1.0 - list%susp_cmax)
    write(msg, '(a,f5.3,a)') "geomorph: suspended volume fraction capped at susp_cmax = ", gm%scmax, &
                             " (the excess deposits at each exchange)"
    call par_info(trim(msg))
  end if
end subroutine


!----------------------------------------------------------------------
module subroutine calc_suspend(gm, p, g, s, dtw)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dtw       ! 水柱側の実効時間刻み(morfac を含まない)
  integer :: i, j
  real :: hh, rne, taus, ceq, cc, be, fx, dzb, cap, fxg, afx, tsce
  real :: uec, vec, rs                 ! 波浪場の攪拌(f_wfsed。§90)
  logical :: spread, wsed, stk
  logical :: ssh                  ! 斜面に沿う底面せん断(f_gravity_correction = 2。§93)
  logical :: gva                  ! 家屋の空隙率(fn_gv。§148.4)
  ! 濃い浮遊砂(§183): 交換の前の hs/vh が 1/9(体積濃度 0.1。希薄の目安)を超えたセルの数と最大、
  ! 上限 susp_cmax が働いたセルの数(ランク局所の診断。結果は変えない)
  real, parameter :: cdil_lim = 1.0 / 9.0
  integer :: ndil, ncap
  real :: cmx, vh

  ! 水田貯留の双方向のタンクへ入った水が運んだ浮遊砂(m_paddy の記録 s%pdsd)を田面に堆積させる
  ! (§127.11。記録して読んでゼロに戻す契約。確保は双方向と f_suspend の併用のときだけ)
  if (allocated(s%pdsd)) call deposit_paddy(gm, g, s)

  ! 混合粒径(f_bedmix。段 2。§122)は写しの手続きで(粒径階 1 と交換層の行き来。本手続きの命令列を変えない)
  if (gm%f_bedmix > 0) then
    call calc_suspend_bmix(gm, p, g, s, dtw)
    return
  end if
  spread = (gm%wlw%nsm > 0)
  ! 波浪場の土砂への作用(段 W4・W5): τ* は Euler 平均流速 u^E の流れと波の最大のせん断
  wsed = (gm%f_wfsed > 0)
  stk = .false.
  if (wsed) stk = allocated(s%wvus)
  rs = s%wv_ramp
  ssh = slope_shear_on()
  ! 家屋の空隙率(fn_gv。§148.4): hs は h と同じ空隙の柱なので、交換 fx で動く固体は fx·gv·A。
  ! 河床 z はセル平均なので、河床の変化は fx·gv を(家屋の下も含めて)セル全体に均した厚さに
  ! する
  gva = g%gv_active
  ndil = 0
  ncap = 0
  cmx = 0.0
  !$omp parallel do schedule(static) private(i, j, hh, taus, ceq, cc, fx, dzb, cap, fxg, afx, tsce, &
  !$omp                                      uec, vec, vh, rne, be) &
  !$omp   default(none) shared(dcp, g, s, p, gm, ssh, wsed, stk, rs, sct, dtw, gva, spread) &
  !$omp   reduction(+: ndil, ncap) reduction(max: cmx)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) <= p%dd) then
        ! 乾燥セル: 浮遊分を全量河床へ
        if (s%hs(i,j) <= 0.0) cycle
        fx = -s%hs(i,j)
      else
        ! 平衡濃度(浸食レート E = wf・ceq に相当する濃度換算)
        hh = max(s%h(i,j), p%dv)
        rne = min(g%rn(i,j), gm%rns)       ! 砂粒の粗度(sed_rn。指定しなければ n のまま。§212)
        taus = rne**2 * s%vv(i,j)**2 / (gm%sgrav * gm%sd50 * hh**(1.0/3.0))
        if (gm%vtb) taus = taus + gm%ct(i,j) * s%vv(i,j)**2 / (gm%sgrav * p%gg * gm%sd50)   ! 幹の後流の乱れ(§208)
        if (ssh) taus = taus * slope_shear_factor(g, s, i, j)   ! 斜面に沿うせん断(§93)
        if (wsed) then
          ! 攪拌(§90): 平衡濃度は波・流れの最大のせん断 τ*_max(Soulsby 1997)で決める。
          ! 流れのせん断は u^E の速さで(輸送は advect_scalar が u^E と岸向きの速度 u_a で行う)
          uec = s%u(i,j)
          vec = s%v(i,j)
          if (stk) then
            uec = uec - rs * s%wvus(i,j)
            vec = vec - rs * s%wvvs(i,j)
          end if
          taus = rne**2 * (uec * uec + vec * vec) / (gm%sgrav * gm%sd50 * hh**(1.0/3.0))
          if (ssh) taus = taus * slope_shear_factor(g, s, i, j)
          taus = max(taus, wfsed_taumax(taus, sqrt(2.0) * s%wvub(i,j), s%wvae(i,j), &
                                        wfsed_cphi(uec, vec, s%wvex(i,j), s%wvey(i,j)), &
                                        gm%wfs%z0s, gm%wfs%tws))
        end if
        ceq = 0.0
        if (gm%f_esform == 1) then
          ! 超過掃流力線形(簡易式)
          if (taus > gm%stausc) ceq = gm%esa * (taus / gm%stausc - 1.0)
        else if (gm%f_esform == 3) then
          ! van Rijn の巻き上げ関数(ceq = E / (ρ_s wf)。§214)
          ceq = sed_ceq_vanrijn(gm%sgrav, p%gg, gm%sd50, gm%wf, gm%esa, gm%stausc, taus)
        else if (gm%f_esform == 4) then
          ! 川の流砂量の式の平衡の水深平均の濃度 C_e(§251)。下で沈降の係数 β を掛けて E = wf·β·C_e にする。
          ! 斜面に沿うせん断は、同じ水深で同じせん断になる流速(倍率の平方根)で入れる
          uec = s%vv(i,j)
          if (ssh) uec = uec * sqrt(slope_shear_factor(g, s, i, j))
          ceq = sed_cbar_river(gm%sgrav, p%gg, gm%sd50, gm%esa, uec, hh)
        else
          ! 板倉・岸(ceq = q_su / wf)
          ceq = sed_ceq_itakura(gm%sgrav, p%gg, gm%sd50, gm%wf, taus)
        end if
        ! 定着(§84.8): 浸食項(平衡濃度)だけを定着度 a で減らす。沈降は不変。
        ! f_esform=1・3 は限界掃流力を τ*c,s (1 + c_τ a) に上げ、2・4(τ*c を持たない)は
        ! ceq に 1/(1 + c_τ a) を乗じる。a = 0 のセルは分岐に入らず厳密に不変
        if (gm%f_fixation > 0 .and. ceq > 0.0) then
          afx = s%fx(i,j)
          if (afx > 0.0) then
            if (gm%f_esform == 1) then
              tsce = gm%stausc * (1.0 + gm%fix%ctau * afx)
              ceq = 0.0
              if (taus > tsce) ceq = gm%esa * (taus / tsce - 1.0)
            else if (gm%f_esform == 3) then
              tsce = gm%stausc * (1.0 + gm%fix%ctau * afx)
              ceq = sed_ceq_vanrijn(gm%sgrav, p%gg, gm%sd50, gm%wf, gm%esa, tsce, taus)
            else
              ceq = ceq / (1.0 + gm%fix%ctau * afx)
            end if
          end if
        end if
        ! 河床の細粒分の帳簿(§84.10): 浸食は在庫の利用可能率 f = min(1, sf/min(L_a, sd))
        ! で減らす(f = 1 のセルは 1.0 の乗算で厳密に不変。§84.20)
        if (gm%f_bedfines > 0) ceq = ceq * fines_avail(gm%fin, s%sf(i,j), s%sd(i,j))
        ! 濃度は水の体積あたり = hs / vh(vh = σ の矩形換算水深。swflow の
        ! 移流の供給元濃度・水質の cqc と同じ解釈。σ 非適用セルは vh = h)
        cc = 0.0
        if (s%hs(i,j) > 0.0) then
          if (sct%have_sect) then
            cc = s%hs(i,j) / sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
          else
            cc = s%hs(i,j) / s%h(i,j)
          end if
        end if
        ! 希薄の目安(体積濃度 0.1)を超えた交換の診断(§183)
        if (cc > cdil_lim) then
          ndil = ndil + 1
          cmx = max(cmx, cc)
        end if
        ! 正味の交換(>0: 浸食で hs へ、<0: 沈降で河床へ)。σ 有効セルでは
        ! 水に接する河床の幅が湿潤幅率 σ(h) 倍なので、河道平面積あたりの
        ! 交換量に σ(h) を掛ける(満杯以上・矩形では 1)。河床変動 Δz は
        ! 平面積平均のまま(§26 の近似)
        be = gm%beta
        if (gm%bprof) be = sed_beta_prof(gm%wf, gm%sck, p%gg, g%rn(i,j), s%vv(i,j), hh)   ! 濃度分布から(§212)
        if (gm%f_esform == 4) ceq = be * ceq      ! E = wf·β·C_e(沈降 wf·β·C と C = C_e で釣り合う。§251)
        fx = gm%wf * (ceq - be * cc) * dtw
        if (sct%have_sect) fx = fx * sect_sigma(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
        if (fx > 0.0) then
          ! 可動層クランプ(河床側は ×morfac・poroi で減るため換算して制限)。細粒分の在庫も
          ! 超えない(sf = sd なら同じ値 = 厳密に不変)。家屋の空隙率のセルは河床側が ×gv も
          ! 減る(§148.4)
          if (gva) then
            fx = min(fx, s%sd(i,j) / (gm%morfac * gm%poroi * s%gv(i,j)))
            if (gm%f_bedfines > 0) fx = min(fx, s%sf(i,j) / (gm%morfac * gm%poroi * s%gv(i,j)))
          else
            fx = min(fx, s%sd(i,j) / (gm%morfac * gm%poroi))
            if (gm%f_bedfines > 0) fx = min(fx, s%sf(i,j) / (gm%morfac * gm%poroi))
          end if
        else
          fx = max(fx, -max(s%hs(i,j), 0.0))    ! 沈降は浮遊量まで
        end if
        ! 体積濃度の上限(susp_cmax。§183): 交換の後の hs が scap·vh(体積濃度 susp_cmax)を超えれば、
        ! 超えた分を沈降に足す(浸食を減らし、足りなければ移流で集まった分も河床へ)
        if (gm%scap > 0.0) then
          vh = s%h(i,j)
          if (sct%have_sect) vh = sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
          if (s%hs(i,j) + fx > gm%scap * vh) then
            fx = gm%scap * vh - s%hs(i,j)
            ncap = ncap + 1
          end if
        end if
        if (fx == 0.0) cycle
      end if
      s%hs(i,j) = s%hs(i,j) + fx
      ! 剥離深の横方向拡散(wet_lw > 0。§84.16): 巻き上げ分は河床から直接引かず
      ! 集積面に積み、spread_wet が ℓ_w で平滑化して z・sd から引く。沈降
      ! (fx < 0)と乾燥繰り入れは従来どおり局所適用(堆積は水のある所に起きる)
      if (spread .and. fx > 0.0) then
        if (gva) then
          gm%wlw%e(i,j) = gm%wlw%e(i,j) + fx * gm%morfac * gm%poroi * s%gv(i,j)   ! セル平均の厚さ(§148.4)
        else
          gm%wlw%e(i,j) = gm%wlw%e(i,j) + fx * gm%morfac * gm%poroi
        end if
        cycle
      end if
      ! 共動更新(z と sd が同じ Δz で動く → 帯水層底 (z - sd) は不変)
      dzb = -fx * gm%morfac * gm%poroi
      if (gva) dzb = dzb * s%gv(i,j)       ! 家屋の空隙率: セル全体に均す(§148.4)
      ! 土層を使い切るとき sd を厳密に 0 で止める(上のクランプ fx = sd/(morfac·poroi)
      ! は往復の丸めで sd を −1e-22 にし得る。負の sd は掃流砂の可動層クランプで
      ! 流砂の符号を反転させ FPE に至った実バグ。§84.5)
      if (dzb < -s%sd(i,j)) dzb = -s%sd(i,j)
      s%z(i,j) = s%z(i,j) + dzb
      s%sd(i,j) = s%sd(i,j) + dzb
      ! 細粒分の帳簿: 浸食も沈降も細粒分なので sf を同じ Δz で動かす(sd − sf は
      ! 不変)。在庫クランプの往復の丸めで僅かに負になれば 0 で止める
      if (gm%f_bedfines > 0) s%sf(i,j) = max(s%sf(i,j) + dzb, 0.0)
      ! 浸食で地下水容量が現在の貯留を下回ったら、超過分を地表水へ渡す
      ! (calc_fluvial と同じ整合。反対称適用)
      if (s%gw_active) then
        cap = s%sd(i,j) * g%sy0
        if (s%hg(i,j) > cap) then
          fxg = s%hg(i,j) - cap
          s%hg(i,j) = cap
          if (sect_cell(s, i, j)) then
            call sect_add_vh(s, i, j, fxg * gw_to_h(s, i, j))   ! σ は体積で(§26.2)
          else
            s%h(i,j) = s%h(i,j) + fxg * gw_to_h(s, i, j)   ! 河道の平面へ(§26.1)
          end if
        end if
      end if
    end do
  end do
  !$omp end parallel do
  gm%ndil = gm%ndil + ndil
  gm%ncap = gm%ncap + ncap
  gm%cstep = cmx

  ! 波浪場の攪拌と輸送の浮遊砂の輸送量 hs·u_s(u_s = u^E + u_a ê_θ。出力 Qsx・Qsy。§90)
  if (wsed) then
    !$omp parallel do schedule(static) private(i, j, uec, vec) &
    !$omp   default(none) shared(dcp, g, s, p, stk, rs)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        s%sqsx(i,j) = 0.0
        s%sqsy(i,j) = 0.0
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
        if (s%h(i,j) <= p%dd .or. s%hs(i,j) <= 0.0) cycle
        uec = s%u(i,j)
        vec = s%v(i,j)
        if (stk) then
          uec = uec - rs * s%wvus(i,j)
          vec = vec - rs * s%wvvs(i,j)
        end if
        if (allocated(s%wvua)) then
          uec = uec + s%wvua(i,j) * s%wvex(i,j)
          vec = vec + s%wvua(i,j) * s%wvey(i,j)
        end if
        s%sqsx(i,j) = s%hs(i,j) * uec
        s%sqsy(i,j) = s%hs(i,j) * vec
      end do
    end do
    !$omp end parallel do
  end if

end subroutine





!----------------------------------------------------------------------
! 水田貯留(fn_paddy)の双方向のタンクへ入った浮遊砂の堆積(§127.11。独自の簡略化): 落水口の逆流と
! 畦畔を越える満水で地表の水がタンクへ入るとき、その水の浮遊砂を m_paddy が hs から引いて s%pdsd に記録する。
! ここでそれを田面(セルの河床 z と土層 sd。細粒分の帳簿 sf も)に E-D の沈降と同じ換算(× morfac × 1/(1 − λ))で
! 積み、記録をゼロに戻す。セル単位で帯の中だけ。家屋の空隙率(fn_gv)のセルでは、記録は
! hs と同じ空隙の柱なので、gv を掛けてセル全体に均す(§148.4)
!----------------------------------------------------------------------
subroutine deposit_paddy(gm, g, s)
  type(t_geomorph), intent(in) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: dzb
  logical :: gva
  gva = g%gv_active
  !$omp parallel do schedule(static) private(i, j, dzb) &
  !$omp   default(none) shared(dcp, g, s, gm, gva)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (s%pdsd(i,j) == 0.0) cycle
      dzb = s%pdsd(i,j) * gm%morfac * gm%poroi
      if (gva) dzb = dzb * s%gv(i,j)
      s%z(i,j) = s%z(i,j) + dzb
      s%sd(i,j) = s%sd(i,j) + dzb
      if (gm%f_bedfines > 0) s%sf(i,j) = s%sf(i,j) + dzb
      s%pdsd(i,j) = 0.0
    end do
  end do
  !$omp end parallel do
end subroutine

end submodule
