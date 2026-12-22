!======================================================================
! m_geomorph の submodule: 石灰岩の溶食(f_dissol。化学的削剥)
!   設計の正本は docs/karst_plan.md、決定の記録は developer.md §86。
!
!   水に溶けて岩が消える更新(土砂は出ない)。風化 f_wthr(sd を増やし z を
!   保つ)の対になる「z を下げ sd を保つ」プロセス。
!     w = k_d · f_sol · (F_r + f_sink · F_sink) · morfac   (溶ける岩の厚さ)
!     z  ← z − (1 − f_res) w,   sd ← sd + f_res w   (f_res > 0 のときのみ sd)
!   k_d = c_eq / ρ_r(水 1 m あたり溶ける岩の厚さ。c_eq は有効溶解能
!   mg/L = g/m3、ρ_r は岩の密度 kg/m3)。F_r は地形更新の間隔に積算された
!   面的涵養水量 (m)、F_sink は吸込穴(管路層の枡)流入水量 (m)。
!
!   記録場(fxg と同型の契約。§30・§86):
!     s%fxd  — 涵養量の積算。dissol_src=1: gwflow の鉛直交換(bucket /
!              greenampt)が allocated 判定で書く。dissol_src=2: 本 submodule
!              が毎ステップ s%pre·dt を積む(accum_dissol_rain)
!     s%fxdi — 吸込穴流入量の積算。m_gwflow_conduit の枡流入が書く
!     s%fxdr — 岩への涵養(土層/層2 → 管路層の交換量)の積算(dissol_src=4, 5)。
!              m_gwflow_conduit の層間交換が書く。水量はこれになり、浸透量 fxd は
!              5 の流出水の算出にだけ使う(§86.8)
!     gm%dis%frn — 表面流源(dissol_src=3, 5)の地上降雨量の積算(私有)。水量は
!              浸透量(5 では岩への涵養)+ fsurf·fb·max(雨 − 浸透, 0)、
!              fb = max(0, 1 − sd/sdsurf)
!              (裸岩で発生した流出水のうち fsurf がその岩面で溶解能を使う。
!              通過流は飽和とみなし数えない = 飽和の距離 ≪ Δx。§86.6)
!     いずれも calc_dissol が読んでゼロ戻し。確保は init_dissol(無効時は
!     未確保 = 書き手の分岐は allocated 判定のみ = ゼロコスト)
!     書き手(gwflow の鉛直モデル・層間交換・枡)の有無は m_geomorph_dissol_gwcheck が
!     開始時に検査する(どの項にも書き手がなければ停止、一部の項だけなら警告。§177.5)
!   更新間隔の途中で save されると積算が失われるため、モジュール私有
!   ファイル geomorph_dissol.dat(契約 5。fxd、sink 有効時は fxdi、表面流源では frn、
!   岩への涵養では fxdr も)で
!   save/restore する → リスタート往復が ULP=0 で閉じる。
!
!   局所更新(近傍参照なし)・線形で無条件安定。海セル(侵食基準面)と無効
!   セルは対象外。台帳: 溶けた岩の体積を行部分和(real64)で積み、dispose で
!   par_sum_rows(決定的)により総括して報告する。
!   MPI: 更新は自帯 js..je のみ。z・sd のハロ交換は親の calc 末尾が担う。
!
!   側方溶食(dissol_lat = p > 0。karst_plan.md §2.5): 湛水セル w(h > dd)の
!   溶解能 W_w = k_d·F_w·morfac のうち p を、w の水面 e_w より床が高い 8 近傍の
!   陸セル(岩壁)へ接触幅 L_k(軸 Δx、斜め Δx·2/(2+√2))比で配り、残り 1−p を
!   床へ。壁のない湛水セル・乾いたセルは床に全量。壁の後退は壁セルの z の
!   低下で表す(berode と同じ慣習)。dissol_lat = −1 では p をセルごとに
!   濡れ面の面積比 p_w = h_w ΣL / (h_w ΣL + ΔxΔy)(ΣL = 壁の接触幅の和、
!   L = L_k·Δx)で決める(深い湛水ほど壁の分け前が増える。Δx = Δy を想定)。
!   3 パス(owner-compute):
!     (1) 自帯の各セルで W を作り、壁の有無で qw(壁向け)/ wfl(床向け)へ
!         (先頭で z・h のハロを交換し、時刻 n の z・h で判定)
!     (2) qw のハロを交換し、各セル n が 8 近傍 w の qw から分け前を dzl(n) に
!         集める(w の壁集合の重み和は n から ±2 行以内 = ハロ幅 2 で足りる。
!         z は読むだけ = OpenMP の競合なし。順序固定 = ランク数不変)
!     (3) wfl + dzl を z(・sd)に適用
!   p = 0 では従来の 1 パスのまま(ビット一致)。
!======================================================================
submodule(m_geomorph) m_geomorph_dissol
  use, intrinsic :: iso_fortran_env, only : real64
  use m_parallel, only : par_info, par_warn, par_stop, dcp, is_root, par_scatter_cell, par_sum_rows
  use m_fileio, only : fileio_read_matrix
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  use m_util, only : rtoa, itoa
  implicit none

contains

!----------------------------------------------------------------------
module subroutine init_dissol(gm, p, g, s, list)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_list_geomorph), intent(in) :: list
  real :: ceq, rho

  ! 既定 100 mg/L(土壌 CO2 を経た涵養水の CaCO3 溶解能の代表。裸岩の雨水は
  ! 50〜80、土層下は 100〜300)、岩の密度 2500 kg/m3(石灰岩 2500〜2700)。§62
  ceq = gm_param("dissol_ceq", list%dissol_ceq, 100.0, " mg/L", unset=-9999.0)
  if (ceq <= 0.0) call par_stop("list_geomorph: dissol_ceq must be > 0")
  rho = gm_param("dissol_rho", list%dissol_rho, 2500.0, " kg/m3")
  if (rho <= 0.0) call par_stop("list_geomorph: dissol_rho must be > 0")
  gm%dis%kd = ceq * 1.0e-3 / rho                   ! (g/m3) / (kg/m3) = 1e-3 m/m

  gm%dis%src = list%dissol_src
  select case (gm%dis%src)
    case (1)
      ! 浸透量の記録は gwflow の鉛直交換が書く。fn_gwflow 未指定なら記録は
      ! 恒久 0 = 溶食が起きない設定齟齬なので停止(降雨源を案内)
      if (len_trim(p%fn_gwflow) == 0) then
        call par_stop("list_geomorph: dissol_src=1 (infiltration) requires fn_gwflow; " &
                      // "use dissol_src=2 (rainfall) without groundwater")
      end if
    case (2)
      ! 地上降雨量(遮断後の s%pre)。浸透の有無によらない最大削剥速度モデル
    case (3, 5)
      ! 浸透量(3)または岩への涵養(5)+ 裸岩で発生する流出水の fsurf 倍(表面流源。§86.6)。
      ! 5 の fn_gwflow の検査は下の 4・5 の共通の検査が担う(管路層を案内する)
      if (gm%dis%src == 3 .and. len_trim(p%fn_gwflow) == 0) then
        call par_stop("list_geomorph: dissol_src=3 (infiltration + surface runoff) requires fn_gwflow; " &
                      // "use dissol_src=2 (rainfall) without groundwater")
      end if
      ! 既定 0.3 = 裸岩の雨水の溶解能(50〜80 mg/L)/ 土層下の涵養水(100〜300)の比。§62
      gm%dis%fsurf = gm_param("dissol_fsurf", list%dissol_fsurf, 0.3, "")
      if (gm%dis%fsurf < 0.0) call par_stop("list_geomorph: dissol_fsurf must be >= 0")
      ! 既定 0.1 m = 土層がこれより薄いセルを裸岩とみなす(線形に漸減)
      gm%dis%sdsurf = gm_param("dissol_sdsurf", list%dissol_sdsurf, 0.1, " m")
      if (gm%dis%sdsurf <= 0.0) call par_stop("list_geomorph: dissol_sdsurf must be > 0")
      gm%dis%sdsinv = 1.0 / gm%dis%sdsurf
      allocate(gm%dis%frn(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    case (4)
      ! 岩への涵養(土層/層2 → 管路層の交換量)。管路層の水頭が土層の水頭より高い所(地下水面より
      ! 下)では涵養がなく溶食が止まる = 基準面。§86.8(5 = 4 + 裸岩の流出水。3 と同じ組)
    case default
      call par_stop("list_geomorph: dissol_src must be 1 (infiltration), 2 (rainfall), 3 (infiltration + runoff), " &
                    // "4 (recharge to the conduit layer) or 5 (recharge + runoff)")
  end select
  if (gm%dis%src >= 4) then
    if (len_trim(p%fn_gwflow) == 0) then
      call par_stop("list_geomorph: dissol_src=4/5 requires fn_gwflow with f_gwconduit=1 and gwc_leak_layer > 0")
    end if
    allocate(s%fxdr(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if

  select case (list%dissol_sink)
    case (0)
      gm%dis%sink = .false.
    case (1)
      gm%dis%sink = .true.
      if (len_trim(p%fn_gwflow) == 0) then
        call par_stop("list_geomorph: dissol_sink=1 requires fn_gwflow with f_gwconduit=1 " &
                      // "and an inlet density (gwc_inlet / fn_gwc_inlet)")
      end if
    case default
      call par_stop("list_geomorph: dissol_sink must be 0 or 1")
  end select
  if (list%dissol_fsink < 0.0) call par_stop("list_geomorph: dissol_fsink must be >= 0")
  gm%dis%fsink = list%dissol_fsink
  if (list%dissol_fres < 0.0 .or. list%dissol_fres > 1.0) then
    call par_stop("list_geomorph: dissol_fres must be in [0, 1]")
  end if
  gm%dis%fres = list%dissol_fres
  gm%dis%res = (gm%dis%fres > 0.0)
  if (list%dissol_dzmax < 0.0) call par_stop("list_geomorph: dissol_dzmax must be >= 0 (0 = no cap)")
  gm%dis%dzmax = list%dissol_dzmax
  if (list%dissol_lat > 1.0) then
    call par_stop("list_geomorph: dissol_lat must be in [0, 1] or -1 (automatic, wetted-area ratio)")
  end if
  gm%dis%auto = (list%dissol_lat < 0.0)
  gm%dis%plat = max(list%dissol_lat, 0.0)
  gm%dis%lat = (gm%dis%plat > 0.0 .or. gm%dis%auto)
  if (gm%dis%lat) then
    allocate(gm%dis%qw(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(gm%dis%wfl(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
    allocate(gm%dis%dzl(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
  end if

  ! 可溶率の分布(石灰岩の分布マスク。rank0 が全域を読んで帯配布 = 方式2。§12)
  gm%dis%map = (len_trim(list%fn_dissol) > 0)
  if (gm%dis%map) then
    allocate(gm%dis%fsol(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    call read_solmap(gm, p, g, list%fn_dissol)
  end if

  ! 記録場(有効時のみ確保 = 無効時ゼロコスト。書き手は allocated 判定)
  allocate(s%fxd(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (gm%dis%sink) allocate(s%fxdi(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(gm%dis%vrow(dcp%js:dcp%je), source = 0.0_real64)
  allocate(gm%dis%vtrow(dcp%js:dcp%je), source = 0.0_real64)
  if (p%f_state_restore > 0) call restore_dissol(gm, p, g, s)

  call par_info("geomorph: limestone dissolution on (k_d = " // rtoa(gm%dis%kd) &
                // " m/m, source = " // trim(srcname(gm%dis%src)) &
                // ", sink term = " // trim(merge("on ", "off", gm%dis%sink)) &
                // ", residue = " // rtoa(gm%dis%fres) // ")")
  if (gm%dis%src == 3 .or. gm%dis%src == 5) then
    call par_info("geomorph: surface-runoff dissolution on bare rock (fsurf = " // rtoa(gm%dis%fsurf) &
                  // ", bare below sd = " // rtoa(gm%dis%sdsurf) // " m)")
  end if
  if (gm%dis%dzmax > 0.0) then
    call par_info("geomorph: dissolution per cell and update capped at dissol_dzmax = " &
                  // rtoa(gm%dis%dzmax) // " m (excess capacity discarded)")
  end if
  if (gm%dis%auto) then
    call par_info("geomorph: lateral dissolution on (wall share = wetted-area ratio h*sum(L)/(h*sum(L)+dx*dy))")
  else if (gm%dis%lat) then
    call par_info("geomorph: lateral dissolution on (wall share dissol_lat = " &
                  // rtoa(gm%dis%plat) // ")")
  end if
  if (gm%dis%sink) then
    call par_info("geomorph: dissolution sink term reads the conduit inlet inflow")
  end if
end subroutine


!----------------------------------------------------------------------
! 水量の記録の書き手の検査(m_main が m_gwflow_init の後に呼ぶ。geomorph init は
! s%sed_active を立てるため gwflow init より先に走り、init_dissol では gwflow の
! 構成がまだ分からない。§177.5)
!   浸透量の記録 s%fxd を書くのは gwflow の鉛直モデル(f_gwvertical = 1, 2)だけ、
!   岩への涵養の記録 s%fxdr は管路層の層間交換(f_gwconduit = 1 かつ
!   gwc_leak_layer > 0)だけ、吸込穴流入の記録 s%fxdi は管路層の枡(f_gwconduit = 1
!   かつ gwc_inlet / fn_gwc_inlet)だけ。降雨(2)と裸岩の流出水(3・5)は本
!   submodule が s%pre から積むので、書き手は常にある。
!   どの項にも書き手がない構成(1・4 の面的項がなく、吸込穴項もない)は水量が
!   恒久 0 = 溶食が起きない設定齟齬なので停止する。一部の項だけが恒久 0 の構成は
!   警告して続ける(吸込穴項だけを確かめる test/dissol の構成 B のように、
!   面的項を 0 にする使い方があるため)。判定は namelist 由来の全ランク同一の値
!   (par_stop は全ランク同時。警告は rank0 だけが出す)
!----------------------------------------------------------------------
module subroutine m_geomorph_dissol_gwcheck(gm, infil_ok, recharge_ok, inlet_ok)
  type(t_geomorph), intent(in) :: gm
  logical, intent(in) :: infil_ok      ! s%fxd の書き手(gwflow の鉛直モデル)がある
  logical, intent(in) :: recharge_ok   ! s%fxdr の書き手(管路層の層間交換)がある
  logical, intent(in) :: inlet_ok      ! s%fxdi の書き手(管路層の枡)がある
  character(len=:), allocatable :: term
  logical :: area_ok

  if (gm%f_dissol <= 0) return
  term = ""
  select case (gm%dis%src)
    case (1, 3)
      area_ok = infil_ok
      term = "dissol_src=" // itoa(gm%dis%src) // " reads the infiltration, which only a vertical " &
             // "groundwater model writes (f_gwvertical=1 or 2 in fn_gwflow)"
    case (4, 5)
      area_ok = recharge_ok
      term = "dissol_src=" // itoa(gm%dis%src) // " reads the recharge to the conduit layer, which only " &
             // "the layer exchange writes (f_gwconduit=1 with gwc_leak_layer > 0 in fn_gwflow)"
    case default
      area_ok = .true.                       ! 2: 降雨は本 submodule が s%pre から積む
  end select
  ! どの項にも書き手がない = 水量が恒久 0(3・5 には裸岩の流出水の項が常にある)
  if (.not. area_ok .and. (gm%dis%src == 1 .or. gm%dis%src == 4) &
      .and. .not. (gm%dis%sink .and. inlet_ok)) then
    if (gm%dis%src == 1) then
      call par_stop("list_geomorph: the dissolution water stays 0: " // term &
                    // "; use dissol_src=2 (rainfall) without it")
    else
      call par_stop("list_geomorph: the dissolution water stays 0: " // term)
    end if
  end if
  if (.not. area_ok .and. is_root) then
    call par_warn("geomorph: " // term // "; that part of the dissolution water stays 0")
  end if
  if (gm%dis%sink .and. .not. inlet_ok .and. is_root) then
    call par_warn("geomorph: dissol_sink=1 reads the conduit inlet inflow, which only the conduit inlets " &
                  // "write (f_gwconduit=1 with gwc_inlet or fn_gwc_inlet); the sink term stays 0")
  end if
end subroutine


!----------------------------------------------------------------------
function srcname(src) result(nm)
  integer, intent(in) :: src
  character(len=24) :: nm
  select case (src)
    case (1); nm = "infiltration"
    case (2); nm = "rainfall"
    case (3); nm = "infiltration + runoff"
    case (4); nm = "recharge to conduit"
    case default; nm = "recharge + runoff"
  end select
end function


!----------------------------------------------------------------------
! 可溶率 0〜1 の分布を読む(rank0 が全域を読み par_scatter_cell で帯配布。
! 値域外は設定誤りとして停止)
!----------------------------------------------------------------------
subroutine read_solmap(gm, p, g, fn)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: fn
  real, allocatable :: wk(:,:)
  real :: dum(1,1)
  character(:), allocatable :: fname
  integer :: i, j

  fname = trim(p%dir_data) // "/" // trim(fn)
  call par_info(" reading " // fname)
  if (is_root) then
    allocate(wk(1:g%nx, 1:g%ny), source = 0.0)
    call fileio_read_matrix(fname, g%nx, g%ny, wk, p%f_input_mode)
    call par_scatter_cell(wk, gm%dis%fsol)
  else
    call par_scatter_cell(dum, gm%dis%fsol)
  end if
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      ! 0 = 不溶、1 = 基準、> 1 = 節理や割れ目帯など溶けやすい所の倍率(上限なし。
      ! 2026-11-03 に上限 1 を外した: 石林型の柱や溝は節理に沿った溶解の集中が起点)
      if (gm%dis%fsol(i,j) < 0.0) then
        call par_stop("list_geomorph: fn_dissol must be >= 0 (0 = insoluble, 1 = reference, > 1 = joints): " // fname)
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 降雨の毎ステップ積算(遮断後の地上降雨 pre·dt): dissol_src=2 は fxd へ
! (= 水量そのもの)、dissol_src=3, 5 は私有の frn へ(流出 = 雨 − 浸透 の算出用)
!----------------------------------------------------------------------
module subroutine accum_dissol_rain(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  if (gm%dis%src == 3 .or. gm%dis%src == 5) then
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, g, gm, s, p)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        gm%dis%frn(i,j) = gm%dis%frn(i,j) + s%pre(i,j) * p%dt
      end do
    end do
    !$omp end parallel do
  else
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, p)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        s%fxd(i,j) = s%fxd(i,j) + s%pre(i,j) * p%dt
      end do
    end do
    !$omp end parallel do
  end if
end subroutine


!----------------------------------------------------------------------
! 1 セルの水量の消費(記録場を読んでゼロ戻し): 浸透または岩への涵養(+ 表面流源)+ 吸込穴
!----------------------------------------------------------------------
function take_water(gm, s, i, j) result(fw)
  type(t_geomorph), intent(inout) :: gm
  type(t_state), intent(inout) :: s
  integer, intent(in) :: i, j
  real :: fw, fb, finf
  finf = s%fxd(i,j)
  s%fxd(i,j) = 0.0
  fw = finf
  if (gm%dis%src >= 4) then
    ! 岩への涵養(管路層への交換量)を水量にする。浸透量 fxd は水量に数えない(土層に入っただけの水。
    ! 5 では下の流出水 = 雨 − 浸透 の算出にだけ使う)
    fw = s%fxdr(i,j)
    s%fxdr(i,j) = 0.0
  end if
  if (gm%dis%src == 3 .or. gm%dis%src == 5) then
    ! 裸岩で発生した流出水(雨 − 浸透)のうち fsurf をその岩面で使う
    fb = max(0.0, 1.0 - s%sd(i,j) * gm%dis%sdsinv)
    fw = fw + gm%dis%fsurf * fb * max(gm%dis%frn(i,j) - finf, 0.0)
    gm%dis%frn(i,j) = 0.0
  end if
  if (gm%dis%sink) then
    fw = fw + gm%dis%fsink * s%fxdi(i,j)
    s%fxdi(i,j) = 0.0
  end if
end function


!----------------------------------------------------------------------
! 溶食の適用(地形更新ごと。積算水量を消費してゼロ戻し)
!----------------------------------------------------------------------
module subroutine calc_dissol(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j, nclip
  real :: fw, w
  real(real64) :: rsum, tsum
  logical :: talus

  if (gm%dis%lat) then
    call calc_dissol_lat(gm, p, g, s)
    return
  end if

  nclip = 0
  talus = allocated(s%ht)                                ! 崖錐(f_rockfall)があれば先に溶かす
  !$omp parallel do schedule(static) reduction(+: nclip) private(i, j, fw, w, rsum, tsum) &
  !$omp   default(none) shared(dcp, g, gm, s, talus)
  do j = dcp%js, dcp%je
    rsum = 0.0_real64
    tsum = 0.0_real64
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      ! 積算水量は海セルでも消費して捨てる(次の間隔へ持ち越さない)
      fw = take_water(gm, s, i, j)
      if (g%sw(i,j) > 0) cycle
      if (fw <= 0.0) cycle
      w = gm%dis%kd * fw * gm%morfac
      if (gm%dis%map) w = w * gm%dis%fsol(i,j)
      if (w <= 0.0) cycle
      if (gm%dis%dzmax > 0.0 .and. w > gm%dis%dzmax) then
        w = gm%dis%dzmax                                 ! 超過分の溶解能は捨てる(飽和)
        nclip = nclip + 1
      end if
      call apply_dissol(gm, s, i, j, w, talus, tsum)
      rsum = rsum + real(w, real64)
    end do
    gm%dis%vrow(j) = gm%dis%vrow(j) + rsum * g%dx * g%dy
    gm%dis%vtrow(j) = gm%dis%vtrow(j) + tsum * g%dx * g%dy
  end do
  !$omp end parallel do
  gm%dis%nclip = gm%dis%nclip + nclip
end subroutine


!----------------------------------------------------------------------
! 1 セルの溶食量 w の適用(床・側方の共通。§86.7):
!   崖錐 ht(f_rockfall の落下物 = 石灰岩の岩屑)が載っていれば、先に崖錐を溶かす
!   (ht を減らし、sd・z は残渣率を除いた分だけ下げる = 岩屑の残渣は土層に残る)。
!   残りは基岩に当てる(z を下げ sd は保つ。残渣は sd に積む = 従来の規則)。
!   崖錐がなければ(ht 未確保・ht = 0)従来の式そのもの = 既存構成とビット一致。
!   崖錐を不死身にすると、裾に崩れ込んだ塔の岩屑の下で基岩だけが溶け続ける
!   「コンベア」になる(examples/tower_karst の準定常強制で実検出)。
!----------------------------------------------------------------------
subroutine apply_dissol(gm, s, i, j, w, talus, tsum)
  type(t_geomorph), intent(in) :: gm
  type(t_state), intent(inout) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: w
  logical, intent(in) :: talus
  real(real64), intent(inout) :: tsum
  real :: wb, dh

  wb = w
  if (talus) then
    if (s%ht(i,j) > 0.0) then
      dh = min(s%ht(i,j), w)
      s%ht(i,j) = s%ht(i,j) - dh
      if (gm%dis%res) then
        s%sd(i,j) = max(s%sd(i,j) - (1.0 - gm%dis%fres) * dh, 0.0)
        s%z(i,j) = s%z(i,j) - (1.0 - gm%dis%fres) * dh
      else
        s%sd(i,j) = max(s%sd(i,j) - dh, 0.0)
        s%z(i,j) = s%z(i,j) - dh
      end if
      tsum = tsum + real(dh, real64)
      wb = w - dh
      if (wb <= 0.0) return
    end if
  end if
  if (gm%dis%res) then
    s%z(i,j) = s%z(i,j) - (1.0 - gm%dis%fres) * wb
    s%sd(i,j) = s%sd(i,j) + gm%dis%fres * wb
  else
    s%z(i,j) = s%z(i,j) - wb
  end if
end subroutine


!----------------------------------------------------------------------
! 側方溶食つきの適用(3 パス。ヘッダ参照)
!----------------------------------------------------------------------
subroutine calc_dissol_lat(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, parameter :: wdiag = 2.0 / (2.0 + sqrt(2.0))   ! 斜め接触幅の比(p_diagratio の既定と同値)
  real, parameter :: lk(1:8) = [wdiag, 1.0, wdiag, 1.0, 1.0, wdiag, 1.0, wdiag]
  integer :: i, j, k, in, jn, m, im, jm, nclip
  real :: fw, wcap, ew, sumw, fs, pw
  logical :: wall, talus
  real(real64) :: rsum, tsum

  ! 壁判定は時刻 n の z・h で行う(ハロ行を含めて最新化。collective)
  call par_halo_cell(s%z)
  call par_halo_cell(s%h)
  gm%dis%qw(:,:) = 0.0

  ! (1) 湛水セルの溶解能を壁向け / 床向けに分ける(自帯のみ書く)
  !$omp parallel do schedule(static) private(i, j, k, in, jn, fw, wcap, ew, wall, sumw, pw) &
  !$omp   default(none) shared(dcp, g, gm, s, p)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%dis%wfl(i,j) = 0.0
      gm%dis%dzl(i,j) = 0.0
      if (g%x(i,j) <= 0) cycle
      fw = take_water(gm, s, i, j)
      if (g%sw(i,j) > 0) cycle
      if (fw <= 0.0) cycle
      wcap = gm%dis%kd * fw * gm%morfac
      wall = .false.
      sumw = 0.0
      if (s%h(i,j) > p%dd) then
        ew = s%z(i,j) + s%h(i,j)
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (in < dcp%ish .or. in > dcp%ieh .or. jn < dcp%jsh .or. jn > dcp%jeh) cycle
          if (g%x(in,jn) <= 0) cycle
          if (g%sw(in,jn) > 0) cycle
          if (s%z(in,jn) > ew) then
            wall = .true.
            sumw = sumw + lk(k)
          end if
        end do
      end if
      if (wall) then
        if (gm%dis%auto) then
          ! 濡れ面の面積比: 壁 h·ΣL(L = lk·Δx)対 床 Δx·Δy
          pw = s%h(i,j) * sumw * g%dx / (s%h(i,j) * sumw * g%dx + g%dx * g%dy)
        else
          pw = gm%dis%plat
        end if
        gm%dis%qw(i,j) = pw * wcap
        gm%dis%wfl(i,j) = (1.0 - pw) * wcap
      else
        gm%dis%wfl(i,j) = wcap
      end if
    end do
  end do
  !$omp end parallel do

  ! (2) 壁セル n が 8 近傍の湛水セル w から分け前を集める(近傍の z・h は読むだけ)
  call par_halo_cell(gm%dis%qw)
  !$omp parallel do schedule(static) private(i, j, k, in, jn, m, im, jm, ew, sumw) &
  !$omp   default(none) shared(dcp, g, gm, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (in < dcp%ish .or. in > dcp%ieh .or. jn < dcp%jsh .or. jn > dcp%jeh) cycle
        if (gm%dis%qw(in,jn) <= 0.0) cycle
        ew = s%z(in,jn) + s%h(in,jn)
        if (.not. (s%z(i,j) > ew)) cycle           ! 自分は w の壁ではない
        ! w の壁集合の重みの和(w の 8 近傍。n から ±2 行以内 = ハロ幅 2)
        sumw = 0.0
        do m = 1, 8
          im = in + din(m)
          jm = jn + djn(m)
          if (im < dcp%ish .or. im > dcp%ieh .or. jm < dcp%jsh .or. jm > dcp%jeh) cycle
          if (g%x(im,jm) <= 0) cycle
          if (g%sw(im,jm) > 0) cycle
          if (s%z(im,jm) > ew) sumw = sumw + lk(m)
        end do
        ! n は w から見て方向 9-k(din(9-k) = -din(k))。接触幅は同じ lk(k)
        gm%dis%dzl(i,j) = gm%dis%dzl(i,j) + gm%dis%qw(in,jn) * lk(k) / sumw
      end do
    end do
  end do
  !$omp end parallel do

  ! (3) 床と壁の量をまとめて適用し、台帳に積む
  nclip = 0
  talus = allocated(s%ht)
  !$omp parallel do schedule(static) reduction(+: nclip) private(i, j, fs, rsum, tsum) &
  !$omp   default(none) shared(dcp, g, gm, s, talus)
  do j = dcp%js, dcp%je
    rsum = 0.0_real64
    tsum = 0.0_real64
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      fs = gm%dis%wfl(i,j) + gm%dis%dzl(i,j)
      if (fs <= 0.0) cycle
      if (gm%dis%map) fs = fs * gm%dis%fsol(i,j)
      if (fs <= 0.0) cycle
      if (gm%dis%dzmax > 0.0 .and. fs > gm%dis%dzmax) then
        fs = gm%dis%dzmax                                ! 床+壁の合計を頭打ち(超過は飽和として捨てる)
        nclip = nclip + 1
      end if
      call apply_dissol(gm, s, i, j, fs, talus, tsum)
      rsum = rsum + real(fs, real64)
    end do
    gm%dis%vrow(j) = gm%dis%vrow(j) + rsum * g%dx * g%dy
    gm%dis%vtrow(j) = gm%dis%vtrow(j) + tsum * g%dx * g%dy
  end do
  !$omp end parallel do
  gm%dis%nclip = gm%dis%nclip + nclip
end subroutine


!----------------------------------------------------------------------
module subroutine dispose_dissol(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64) :: vtot, vtal
  if (p%f_state_save > 0) call save_dissol(gm, p, g, s)
  ! 溶けた岩の体積の総括(par_sum_rows = 決定的。collective は全ランクが呼ぶ)
  call par_sum_rows(gm%dis%vrow, vtot)
  call par_sum_rows(gm%dis%vtrow, vtal)
  call par_info("geomorph: dissolution removed " // rtoa(real(vtot)) // " m3 of rock")
  if (vtal > 0.0_real64) then
    call par_info("geomorph: dissolution removed talus (limestone debris) = " // rtoa(real(vtal)) // " m3 of the above")
  end if
  if (gm%dis%nclip > 0) then
    ! ランク局所の診断(発動は正常動作。多ければ dt_geomorph/morfac/dissol_dzmax の見直し)
    call par_warn("geomorph: dissolution dzmax clip fired in " // itoa(gm%dis%nclip) &
                  // " cell-updates (review dt_geomorph/morfac/dissol_dzmax)")
  end if
end subroutine


!----------------------------------------------------------------------
! 記録場の保存・復元(モデル私有ファイル geomorph_dissol.dat。契約5。§7)
!   書き並びは restore と同時に更新する。sink の有無で面数が変わるため
!   restore 側は同じ設定であることを前提とする(他の私有ファイルと同じ)
!----------------------------------------------------------------------
subroutine save_dissol(gm, p, g, s)
  type(t_geomorph), intent(in) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/geomorph_dissol.dat', form='unformatted', &
         status='replace')
  end if
  call restart_write_cell(un, s%fxd)
  if (gm%dis%sink) call restart_write_cell(un, s%fxdi)
  if (gm%dis%src == 3 .or. gm%dis%src == 5) call restart_write_cell(un, gm%dis%frn)
  if (gm%dis%src >= 4) call restart_write_cell(un, s%fxdr)
  if (is_root) close(un)
end subroutine


subroutine restore_dissol(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  character(:), allocatable :: fname
  logical :: found
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制

  fname = trim(p%dir_save)//'/geomorph_dissol.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("geomorph: dissolution state file not found (was f_dissol enabled when saving): " &
                  // fname)
  end if
  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_cell(un, s%fxd)
  if (gm%dis%sink) call restart_read_cell(un, s%fxdi)
  if (gm%dis%src == 3 .or. gm%dis%src == 5) call restart_read_cell(un, gm%dis%frn)
  if (gm%dis%src >= 4) call restart_read_cell(un, s%fxdr)
  if (is_root) close(un)
end subroutine

end submodule
