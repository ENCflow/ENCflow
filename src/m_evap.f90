module m_evap
  ! ==================== 蒸発散プロセスモジュール(§27) ====================
  ! 気温(または直接指定)から可能蒸発散量 PET を暦日ごとに評価し、
  ! 毎ステップ、各セルの貯留から優先順位付きで減算する加算的プロセス。
  !   有効化: fn_evap の指定(&list_evap。f_evmodel=0 で一時無効化)
  !   PET:    1=一定速度, 2=月別気候値, 3=Hamon, 4=Thornthwaite, 5=時系列(排他切替。
  !           式の追加は pet_mmday に case を足す)。5 は evap_val(経過日, mm/day)を
  !           毎ステップ線形補間で直接与える(暦を使わない。周期強制 t_cycle で折り返す。§145)
  !   気温:   m_meteo(&list_meteo。§29)が提供(一様定数/一様時系列/
  !           分布時系列+標高減率)。モード3,4は fn_meteo が必須
  !   評価粒度: 暦日平均の思想で「日の先頭の気温」から1日1回更新、日内一定。
  !           気温式は本来日平均気温の式のため、日平均系列(日単位の点)を
  !           推奨する(疎な系列も線形補間・端値保持で機能する)
  !   減算:   樹冠保水(貯留型遮断の draw 口)→ 地表水 h → ため池 hrs →
  !           地下水 hg の順に「あるだけ引く」(供給制限。乾燥の抑制は地下水の段の evap_hglim だけ)。
  !           貯留関数法(fn_sfm)の区画セルでは、残りの要求を s%sfe に渡し、
  !           m_sfm_evap が区画ごとにタンクから引く(s%sfe は両方が有効なときだけ
  !           確保される = 無効時は何もしない。§106.7)。
  !           地表水は水面の面積の分だけ蒸発し、河道幅のセルの陸の部分と
  !           σ のセルの水面の外の要求は hrs・hg へ渡す(§27.1)。
  !           evap_hglim を与えると、地下水の段だけ土の乾き具合で抑える
  !           (Ks = min(1, hg/evap_hglim)。FAO-56 の水分ストレス係数と同じ
  !           線形低減。ステップ内で厳密に解く。未指定なら抑制なし。§27.2)。
  !           ダム・湖沼の捕捉帯(hrs)もため池と同様セル面積分ずつ引く
  !           (湛水面積=捕捉セル数×セル面積。湖面をラスタで塗れば実面積。
  !           旧 dam_area の一括評価は 2026-08-20 廃止。§27)。
  !   時刻:   暦は &list_sysparam の date0_c(t=0 の暦)を原点とする
  !           純関数。履歴状態なし = save/restore 対象外(復元後は現在時刻の
  !           暦日で再評価される)。診断 CSV(evap.csv)の累積量のみ
  !           ラン先頭からの積算(restore でリセット。§27)
  !   MPI:    PET は (t, z) の純関数で全ランク同値。分布気温は帯 scatter。
  !           累積診断は行部分和+par_sum_rows(決定的)
  ! ========================================================================
  use iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state, sect_cell, sect_dvh, wfr_of
  use m_boundary, only : t_boundary, interp_series
  use m_intercept, only : t_intercept
  use m_meteo, only : t_meteo, meteo_temp_set, meteo_temp_cell, meteo_temp_mean
  use list_evap, only : t_list_evap, list_evap_read, nevmax
  use m_parallel, only : dcp, is_root, par_info, par_warn, par_stop, par_sum_rows
  use m_util, only : itoa, jdn_to_ymd, ymd_to_jdn, param_default, es_out
  implicit none
  private
  public :: t_evap
  public :: m_evap_init
  public :: m_evap_calc
  public :: m_evap_record
  public :: m_evap_dispose

  real, parameter :: pi = acos(-1.0)
  real, parameter :: secday = 86400.0            ! 1日の秒数
  real, parameter :: mmday2ms = 1.0e-3 / 86400.0 ! mm/day -> m/s

  type t_evap
    ! init に早期 return 経路があるため全成分デフォルト初期化必須(§13)
    logical :: enabled = .false.
    logical :: initialized = .false.
    integer :: model = 0           ! f_evmodel
    real :: kc = 1.0
    logical :: stress = .false.    ! 地下水の段の抑制の有無(evap_hglim の指定。§27.2)
    real :: hglim = 0.0            ! 抑制を始める地下の貯留量 (m。stress 時のみ)
    real :: pet0 = 0.0             ! モード1: PET (mm/day)
    real :: pmon(1:12) = 0.0       ! モード2: 月別 PET (mm/day)
    integer :: nser = 0            ! モード5: 時系列の点数
    real, allocatable :: ser(:,:)  ! モード5: 時系列 (1:2, 1:nser) = (s, mm/day)
    real :: pser = -1.0            ! モード5: いま ev%pet に入れてある値 (mm/day。kc 適用前)
    integer :: jdn0 = 0            ! t=0 の日のユリウス通日(p から転記)
    real :: sec0 = 0.0             ! t=0 の日内秒(同上)
    real :: latrad = 0.0           ! 緯度 (rad)
    real :: tw_i = 0.0             ! Thornthwaite 熱指数 I
    real :: tw_a = 0.0             ! Thornthwaite 指数 a
    integer :: curday = -2147483647  ! 現在の暦日番号(t=0 の日 = 0)
    real, allocatable :: pet(:,:)  ! 現在日の PET (m/s)(帯。kc 適用済み)
    real :: petref = 0.0           ! 基準値 PET (mm/day。CSV 診断用。分布時は領域平均気温で評価)
    real(real64), allocatable :: vrow(:,:) ! 累積蒸発体積の行部分和 (js:je, 1:4) (m3)
                                           !   1=樹冠, 2=地表水 h, 3=hrs, 4=地下水 hg
    integer :: un = 0                      ! CSV 装置番号(rank0。open(newunit=) は負値。§22)
  end type

contains


!----------------------------------------------------------------------
! 蒸発散モジュールを初期化する
!   fn_evap 未指定 or f_evmodel=0 なら何もしない(enabled = .false.)。
!   検証はすべてここで行う(list_evap は読むだけ。§12)
!----------------------------------------------------------------------
subroutine m_evap_init(ev, p, g, b, s, mt)
  type(t_evap), intent(out) :: ev
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(in) :: s
  type(t_meteo), intent(in) :: mt
  type(t_list_evap) :: list
  integer :: m, n
  character(len=32) :: buf
  if (allocated(b%struct) .or. allocated(s%h)) continue  ! 引数未使用の警告を抑制

  if (len_trim(p%fn_evap) == 0) return

  call list_evap_read(p, list)
  if (list%f_evmodel == 0) then      ! fn を書いたまま一時無効化する経路(黙って無効にしない。§200.2)
    call par_info("evap: f_evmodel = 0, evapotranspiration is off")
    return
  end if

  if (list%f_evmodel < 1 .or. list%f_evmodel > 5) then
    call par_stop("list_evap: f_evmodel must be 0(none), 1(constant), 2(monthly), " &
                  //"3(Hamon), 4(Thornthwaite) or 5(time series): "//itoa(list%f_evmodel))
  end if
  ev%model = list%f_evmodel
  if (list%evap_kc <= 0.0) call par_stop("list_evap: evap_kc must be > 0")
  ev%kc = list%evap_kc

  ! --- 土の乾き具合による地下水の段の抑制(§27.2)。未指定(番兵)なら抑制なし
  !     (既定値は置かない: 土と植生の与件・校正値) ---
  if (list%evap_hglim > -9998.0) then
    if (list%evap_hglim <= 0.0) then
      call par_stop("list_evap: evap_hglim must be > 0 (m); leave it unset for no suppression")
    end if
    ev%stress = .true.
    ev%hglim = list%evap_hglim
  end if

  ! --- 暦の原点(モード2〜4で必須。正本は &list_sysparam の date0_c。§29) ---
  if (ev%model >= 2 .and. ev%model <= 4) then
    if (.not. p%has_date) then
      call par_stop("list_evap: f_evmodel>=2 requires date0_c in &list_sysparam " &
                    //'(calendar at t=0, "YYYY-MM-DD" or "YYYY-MM-DD hh:mm")')
    end if
    ev%jdn0 = p%jdn0
    ev%sec0 = p%sec0
  end if

  ! --- モード別の必須パラメータ ---
  select case (ev%model)
    case (1)
      ! 未指定(番兵 −9999)なら既定 3 mm/day を採用し表示(developer.md §66)。
      ! 月別値・緯度・平年気温(モード 2〜4)は与件なので既定なし
      list%evap0 = param_default("evap", "evap0", list%evap0, 3.0, " mm/day", unset=-9999.0)
      if (list%evap0 < 0.0) call par_stop("list_evap: f_evmodel=1 requires " &
                                          //"evap0 >= 0 (mm/day)")
      ev%pet0 = list%evap0
    case (2)
      do m = 1, 12
        if (list%evap_monthly(m) < 0.0) then
          call par_stop("list_evap: f_evmodel=2 requires all 12 months of " &
                        //"evap_monthly (mm/day, non-negative)")
        end if
      end do
      ev%pmon = list%evap_monthly
    case (3, 4)
      if (list%lat < -90.0 .or. list%lat > 90.0) then
        call par_stop("list_evap: f_evmodel>=3 requires lat (-90 to 90 deg)")
      end if
      ev%latrad = list%lat * pi / 180.0
    case (5)
      ! 時系列(経過日 -> 秒。interp_series の規約 = 線形補間・端値保持。気温の tempval と同じ)
      n = 0
      do m = 1, nevmax
        if (list%evap_val(1,m) <= -9998.0) exit     ! 番兵で終端
        n = n + 1
      end do
      if (n < 1) call par_stop("list_evap: f_evmodel=5 requires evap_val (elapsed days, mm/day)")
      do m = 1, n
        if (list%evap_val(2,m) < 0.0) call par_stop("list_evap: evap_val rates must be >= 0 (mm/day)")
        if (m > 1) then
          if (list%evap_val(1,m) <= list%evap_val(1,m-1)) then
            call par_stop("list_evap: evap_val must have monotonically increasing times (elapsed days)")
          end if
        end if
      end do
      ev%nser = n
      allocate(ev%ser(1:2, 1:n))
      ev%ser(1,1:n) = list%evap_val(1,1:n) * secday
      ev%ser(2,1:n) = list%evap_val(2,1:n)
  end select

  ! --- Thornthwaite の熱指数(平年月平均気温から) ---
  if (ev%model == 4) then
    ev%tw_i = 0.0
    do m = 1, 12
      if (list%temp_normal(m) <= -9998.0) then
        call par_stop("list_evap: f_evmodel=4 requires temp_normal (12 monthly " &
                      //"normal air temperatures, degC)")
      end if
      ev%tw_i = ev%tw_i + (max(list%temp_normal(m), 0.0) / 5.0)**1.514
    end do
    if (ev%tw_i <= 0.0) then
      call par_stop("list_evap: Thornthwaite heat index I is 0 when temp_normal " &
                    //"is <= 0 degC for all months (use f_evmodel=3)")
    end if
    ev%tw_a = ((6.75e-7 * ev%tw_i - 7.71e-5) * ev%tw_i + 1.792e-2) * ev%tw_i + 0.49239
  end if

  ! --- 気温(モード3,4。&list_meteo が提供する。§29) ---
  if (ev%model == 3 .or. ev%model == 4) then
    if (.not. mt%enabled) then
      call par_stop("list_evap: f_evmodel>=3 requires air temperature input (&list_meteo, fn_meteo)")
    end if
  end if

  ! --- 作業配列と診断 ---
  allocate(ev%pet(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(ev%vrow(dcp%js:dcp%je, 1:4), source = 0.0_real64)

  ! --- 診断 CSV(rank0。累積はラン先頭からの積算 = restore でリセット) ---
  if (is_root) then
    open(newunit=ev%un, file=trim(p%dir_result)//"/evap.csv", status='replace')
    write(ev%un, '(a)') "time_s,pet_ref_mmday,ev_canopy_m3,ev_surface_m3," &
                        //"ev_pond_m3,ev_gw_m3,ev_total_m3"
  end if

  ev%enabled = .true.
  ev%initialized = .true.
  call par_info("evapotranspiration enabled (f_evmodel="//itoa(ev%model)//")")
  if (ev%stress) then
    write(buf, '(es12.4)') ev%hglim
    call par_info("evap: groundwater draw reduced below evap_hglim = "//trim(adjustl(buf)) &
                  //" m (Ks = min(1, hg/evap_hglim))")
    ! 地下水を計算しないと地下水の段がないので効かない(§200.2。設定だけで決まる警告は rank 0。§4.4)
    if (.not. s%gw_active .and. is_root) then
      call par_warn("list_evap: evap_hglim has no effect without groundwater (fn_gwflow)")
    end if
  end if
end subroutine


!----------------------------------------------------------------------
! 蒸発散を適用する(毎ステップ。run_main が gwflow の後に呼ぶ。
! 無効時は no-op。冒頭の return 判定は全ランクで同一 = collective 安全)
!----------------------------------------------------------------------
subroutine m_evap_calc(ev, p, g, b, s, ic, mt, it)
  type(t_evap), intent(inout) :: ev
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(inout) :: s
  type(t_intercept), intent(inout) :: ic   ! 貯留型遮断の draw が樹冠貯留を減じる
  type(t_meteo), intent(inout) :: mt
  integer, intent(in) :: it
  integer :: i, j, day
  real :: dem, w, hb, dv
  real(real64) :: acell
  logical :: canopy, to_tank

  if (it < 0 .or. allocated(b%struct)) continue  ! 引数未使用の警告を抑制
  if (.not. ev%enabled) return

  if (ev%model == 5) then
    ! 時系列(§145): 毎ステップ、この時刻の値を線形補間で求める。周期強制 t_cycle の指定が
    ! あれば折り返す(降雨・気温の時系列と同じ。§32.4)。値が変わったときだけ分布を埋め直す
    if (p%t_cycle > 0.0) then
      w = interp_series(ev%ser, ev%nser, mod(max(s%t, 0.0), p%t_cycle))
    else
      w = interp_series(ev%ser, ev%nser, s%t)
    end if
    if (w /= ev%pser) then
      ev%pser = w
      ev%pet(:,:) = w * ev%kc * mmday2ms
      ev%petref = w * ev%kc
    end if
  else
    ! 暦日が変わったら PET を再評価(t=0 の暦日を 0 とする通し日)
    day = floor((s%t + ev%sec0) / secday)
    if (day /= ev%curday) call update_pet(ev, p, g, s, day, mt)
  end if

  canopy = ic%enabled .and. associated(ic%draw)
  to_tank = allocated(s%sfe)
  acell = real(g%dx, real64) * real(g%dy, real64)

  ! 優先順位付き減算: 樹冠保水 → 地表水 h → hrs → 地下水 hg(§27)。
  ! 体積診断の面積基底: 樹冠 = セル面積(pre と同基底)、h = af(σ・幅・
  ! 空隙を含む実効面積)、hrs = gv 面積、hg = セル面積(§148.7。家屋の空隙率
  ! fn_gv がなければ gv = 1 なので、従来の gv 面積の式のまま)
  !$omp parallel do schedule(static) private(i, j, dem, w, hb, dv) &
  !$omp   default(none) shared(dcp, g, ev, p, canopy, ic, acell, s, to_tank)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dem = ev%pet(i,j) * p%dt
      if (dem <= 0.0) cycle
      ! (1) 樹冠保水(貯留型遮断モデルのみ。draw が状態を減じる)
      if (canopy) then
        w = ic%draw(ic%st, i, j, dem)
        dem = dem - w
        ev%vrow(j,1) = ev%vrow(j,1) + real(w, real64) * acell
        if (dem <= 0.0) cycle
      end if
      ! (2) 地表水 h。水面はその面積の分だけ蒸発する(水深から w を引く。σ 有効
      !     セルは dV = σ(h)dh の関係により、現在の水面幅に比例した体積減)。
      !     要求から差し引くのは実際に減った体積の分(セルの gv 面積あたりの水深)
      !     だけで、残り(河道幅のセルの陸の部分、σ のセルの水面の外の河岸)は
      !     hrs・hg へ渡す(§27.1。幅も σ もないセルは wfrac = 1 で dem − w のまま)
      if (s%h(i,j) > 0.0) then
        w = min(s%h(i,j), dem)
        hb = s%h(i,j)
        s%h(i,j) = s%h(i,j) - w
        s%e(i,j) = s%z(i,j) + s%h(i,j)
        if (sect_cell(s, i, j)) then
          ! σ のセルは実際に減った体積(矩形換算水深の差)で数える(§26.2。
          ! af は水深の平均の湿潤率 v/h を含むので w × af は水面幅の分を過小に数える)
          dv = sect_dvh(s, i, j, hb, s%h(i,j))
          dem = dem - dv * wfr_of(s, i, j)
          ev%vrow(j,2) = ev%vrow(j,2) + real(dv, real64) &
                         * real(s%gv(i,j), real64) * real(wfr_of(s, i, j), real64) * acell
        else
          dem = dem - w * wfr_of(s, i, j)
          ev%vrow(j,2) = ev%vrow(j,2) + real(w, real64) * real(s%af(i,j), real64) * acell
        end if
        if (dem <= 0.0) cycle
      end if
      ! (3) ため池・ダム/湖沼捕捉帯の貯留 hrs。河道幅のセルのため池の水は河道の平面に
      !     載るので、要求からは (2) と同じく体積の分だけを引き、残りの陸の部分は hg へ
      !     渡す(§218。幅のないセルは wfrac = 1 で dem − w のまま)
      if (s%hrs(i,j) > 0.0) then
        w = min(s%hrs(i,j), dem)
        s%hrs(i,j) = s%hrs(i,j) - w
        dem = dem - w * wfr_of(s, i, j)
        ev%vrow(j,3) = ev%vrow(j,3) + real(w, real64) &
                       * real(s%gv(i,j), real64) * real(wfr_of(s, i, j), real64) * acell
        if (dem <= 0.0) cycle
      end if
      ! (4) 地下水 hg(地下水を計算するときだけ。計算しないときの hg は 0 か、fn_gwflow を
      !     外した再開で復元したまま更新されない値で、台帳の S_grnd に数えないので引かない。
      !     §192.2)。evap_hglim を与えたときは土の乾き具合で抑える(§27.2)
      if (s%gw_active .and. s%hg(i,j) > 0.0) then
        if (s%gv_gw) then
          ! 家屋の空隙率(fn_gv): hg はセルの面積あたり(§148.7)。gv 面積あたりの要求を gv 倍してセルの
          ! 水深で引き(土は家屋のあいだの部分から蒸発する)、残りの要求を gv 面積あたりに戻す
          if (ev%stress) then
            w = hg_draw(s%hg(i,j), dem * s%gv(i,j), ev%hglim)
          else
            w = min(s%hg(i,j), dem * s%gv(i,j))
          end if
          s%hg(i,j) = s%hg(i,j) - w
          ev%vrow(j,4) = ev%vrow(j,4) + real(w, real64) * acell
          dem = dem - w / s%gv(i,j)
        else
          if (ev%stress) then
            w = hg_draw(s%hg(i,j), dem, ev%hglim)
          else
            w = min(s%hg(i,j), dem)
          end if
          s%hg(i,j) = s%hg(i,j) - w
          ev%vrow(j,4) = ev%vrow(j,4) + real(w, real64) * real(s%gv(i,j), real64) * acell
          dem = dem - w
        end if
      end if
      ! (5) 貯留関数法のタンク(fn_sfm と併用時のみ。残りの要求を gv 面積からセル面積の
      !     水深に直して渡す。区画外のセルの値は m_sfm_evap が使わずに 0 に戻す。§106.7)
      if (to_tank .and. dem > 0.0) s%sfe(i,j) = s%sfe(i,j) + dem * s%gv(i,j)
    end do
  end do
  !$omp end parallel do

end subroutine


!----------------------------------------------------------------------
! 土の乾き具合で抑える地下水の段の取り分(§27.2)
!   dhg/dt = −E·min(1, hg/hl) を、ステップ内で要求の速さ E を一定として厳密に
!   解いた hg の減少量(dem = E·dt)。hg ≥ hl の間は速さ E で線形に減り、下回ると
!   時定数 hl/E で指数的に減る。Ks = min(1, hg/hl) は FAO-56 の水分ストレス係数
!   Ks = (TAW − Dr)/((1 − p)TAW) で残りの有効水分を hg、(1 − p)TAW を hl と
!   読んだもの(HBV の LP による低減と同じ形)。結果は hg を超えない
!----------------------------------------------------------------------
pure real function hg_draw(hg, dem, hl) result(w)
  real, intent(in) :: hg, dem, hl
  real :: lin
  if (hg - dem >= hl) then
    w = dem                                   ! ステップの間ずっと抑制なし
  else
    lin = max(hg - hl, 0.0)                   ! hl まで線形に引ける分(時間 lin/E)
    w = lin + (hg - lin) * one_minus_exp((dem - lin) / hl)
  end if
end function


!----------------------------------------------------------------------
! 1 − exp(−x)(x ≥ 0)。小さい x で桁落ちしないよう 1e-2 未満は級数で評価する
! (打ち切り誤差は相対 x^5/720 以下 = 1.4e-13 以下)
!----------------------------------------------------------------------
pure real function one_minus_exp(x) result(y)
  real, intent(in) :: x
  if (x < 1.0e-2) then
    y = x * (1.0 - 0.5 * x * (1.0 - x / 3.0 * (1.0 - 0.25 * x * (1.0 - 0.2 * x))))
  else
    y = 1.0 - exp(-x)
  end if
end function


!----------------------------------------------------------------------
! 暦日の PET 評価(日1回。全ランクが同一の day で呼ぶ = collective 安全)
!----------------------------------------------------------------------
subroutine update_pet(ev, p, g, s, day, mt)
  type(t_evap), intent(inout) :: ev
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_meteo), intent(inout) :: mt   ! 分布気温の読み進みを含むため inout
  integer, intent(in) :: day
  integer :: i, j, y, mo, d, doy
  real :: tday, pref

  pref = 0.0
  ev%curday = day
  tday = real(day) * secday - ev%sec0     ! この暦日の先頭のシミュレーション時刻

  ! 暦(モード2〜4)
  y = 0; mo = 1; d = 1; doy = 1
  if (ev%model >= 2) then
    call jdn_to_ymd(ev%jdn0 + day, y, mo, d)
    doy = (ev%jdn0 + day) - ymd_to_jdn(y, 1, 1) + 1
  end if

  select case (ev%model)
    case (1)
      pref = ev%pet0
      ev%pet(:,:) = pref * ev%kc * mmday2ms
    case (2)
      pref = ev%pmon(mo)
      ev%pet(:,:) = pref * ev%kc * mmday2ms
    case (3, 4)
      ! 気温は m_meteo が提供する(評価時刻のセットは collective。§29)
      call meteo_temp_set(mt, p, g, tday)
      !$omp parallel do schedule(static) private(i, j) &
      !$omp   default(none) shared(dcp, g, ev, mt, s, doy)
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0) cycle
          ev%pet(i,j) = pet_mmday(ev, meteo_temp_cell(mt, i, j, s%z(i,j)), doy) &
                        * ev%kc * mmday2ms
        end do
      end do
      !$omp end parallel do
      ! 診断の基準値: 一様系は基準気温、分布は使用セル平均気温で評価(collective)
      pref = pet_mmday(ev, meteo_temp_mean(mt, g), doy)
  end select

  ev%petref = pref * ev%kc
end subroutine


!----------------------------------------------------------------------
! PET の式 (mm/day)。式の追加はここに case を足し、§27 に記録する
!----------------------------------------------------------------------
function pet_mmday(ev, tc, doy) result(petd)
  type(t_evap), intent(in) :: ev
  real, intent(in) :: tc          ! 気温 (℃)
  integer, intent(in) :: doy      ! 通日 (1-366)
  real :: petd
  real :: dn, es

  dn = daylight_hours(ev%latrad, doy)
  select case (ev%model)
    case (3)
      ! Hamon: Lu ら (2005) の付録 A の形 0.1651・(N/12)・飽和水蒸気密度 216.7 es/(T+273.3)。
      !   0 ℃ 未満は 0(同付録の "PET = 0 when T < 0")。Lu らの係数 1.2 は evap_kc に任せる
      !   (developer.md §27.4・§27.5)。es (hPa) = 6.108 exp(17.27 T / (T + 237.3))(Tetens)
      if (tc < 0.0) then
        petd = 0.0
      else
        es = 6.108 * exp(17.27 * tc / (tc + 237.3))
        petd = 0.1651 * (dn / 12.0) * 216.7 * es / (tc + 273.3)
      end if
    case (4)
      ! Thornthwaite (1948) の日割り: 月の値 E (mm/month) × (N/12)/30。E は 0 ℃ 以下で 0、
      !   26.5 ℃ 未満で 16・(10 T/I)^a、26.5 ℃ 以上で Willmott ら (1985) の高温の式
      !   −415.85 + 32.24 T − 0.43 T²(I によらない。37.5 ℃ で最大)。58.4 ℃ を超えると
      !   高温の式が負になるので 0 で止める(独自の安全策。§27.5)
      if (tc >= 26.5) then
        petd = max(-415.85 + 32.24 * tc - 0.43 * tc * tc, 0.0) * (dn / 12.0) / 30.0
      else
        petd = 16.0 * (10.0 * max(tc, 0.0) / ev%tw_i)**ev%tw_a * (dn / 12.0) / 30.0
      end if
    case default
      petd = 0.0
  end select
end function


!----------------------------------------------------------------------
! 可照時間 N (hour)。太陽赤緯は Cooper の近似
!----------------------------------------------------------------------
function daylight_hours(latrad, doy) result(dn)
  real, intent(in) :: latrad
  integer, intent(in) :: doy
  real :: dn
  real :: dec, x
  dec = (23.45 * pi / 180.0) * sin(2.0 * pi * real(284 + doy) / 365.0)
  x = -tan(latrad) * tan(dec)
  x = min(max(x, -1.0), 1.0)      ! 高緯度の白夜・極夜のクランプ
  dn = 24.0 * acos(x) / pi
end function


!----------------------------------------------------------------------
! 診断 CSV の出力(record 間隔で run_main から呼ばれる。collective:
! par_sum_rows を全ランクで呼び、書き込みは rank0 のみ)
!----------------------------------------------------------------------
subroutine m_evap_record(ev, p, s)
  type(t_evap), intent(inout) :: ev
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  real(real64) :: v(1:4), vtotal
  integer :: k
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  if (.not. ev%enabled) return
  do k = 1, 4
    call par_sum_rows(ev%vrow(:,k), v(k))
  end do
  vtotal = v(1) + v(2) + v(3) + v(4)
  if (is_root .and. ev%un /= 0) then
    write(ev%un, '(f0.2,",",f0.4,5(",",es15.7))') &
          s%t, ev%petref, es_out([v(1:4), vtotal])
    flush(ev%un)
  end if
end subroutine


!----------------------------------------------------------------------
! 蒸発散モジュールを破棄する
!----------------------------------------------------------------------
subroutine m_evap_dispose(ev, p)
  type(t_evap), intent(inout) :: ev
  type(t_sysparam), intent(in) :: p
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  if (.not. ev%enabled) return
  if (is_root .and. ev%un /= 0) close(ev%un)
  ev%un = 0
  if (allocated(ev%pet)) deallocate(ev%pet)
  if (allocated(ev%ser)) deallocate(ev%ser)
  if (allocated(ev%vrow)) deallocate(ev%vrow)
  ev%enabled = .false.
  ev%initialized = .false.
end subroutine

end module
