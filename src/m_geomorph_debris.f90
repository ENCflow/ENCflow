!======================================================================
! m_geomorph の submodule: 土石流の E-D 交換(f_debris。高橋型平衡濃度)
!   移流本体は m_swflow_enc のステップ内輸送(advect_scalar)が担い
!   (sed_active は f_debris でも立つ)、ここは河床との侵食・堆積のみ。
!   設計全文は docs/debris_plan.md §2.2。
!
!   平衡濃度 C∞(C は混合体積濃度 hs/(h+hs)。C∞d = min(tanθ / (s(tanφ − tanθ)), 0.9C*) は石礫型の導出式、
!   tanθ ≥ tanφ は上限 0.9C*(C* = 1−λ)):
!     tanθ > 0.03 : C∞ = C∞d(石礫型)。ただし 6.7・C∞d² < C∞d の所(C∞d < 1/6.7)は 6.7・C∞d²(未成熟 =
!                   掃流状集合流動)。境の勾配は s・tanφ/(6.7 + s)(φ = 35°・s = 1.65 で 0.138)
!     tanθ ≤ 0.03 : C∞ = 0(掃流域は堆積側に一本化。Takahashi ら 2001 の式(12)の掃流の式は入れていない)
!   出典: 係数 6.7 と「掃流状集合流動の平衡濃度 c_LS∞ = 6.7 c∞² は c∞ より小さく計算される所でだけ使う」は
!   高橋・中川・山敷1991(京大防災研年報 34 B-2)式(12)。上限 0.9C* は同論文の「急勾配路床上では、およそ
!   0.9c* 程度で流れる」。Takahashi, Nakagawa, Satofuka & Kawaike(2001, J. Natural Disaster Science 23(2))
!   式(10)〜(12)は流れの型を水面勾配の固定の値 0.138・0.03 で分ける。0.138 は年報の規則を tanφ = 0.7・
!   s = 1.65 で解いた勾配(0.1383)に当たる。ここは、φ・s を変えても C∞ が勾配に対して連続になる年報の
!   規則を使い、年報にない 0.03 は 2001 年の値を使う(developer.md §176.1)。
!
!   交換速度(河床深さレート、×|V|。形は高橋(1992)系【要文献照合】):
!     侵食(C < C∞): i_e = δe・(C∞−C)/(C*−C∞)・|V|
!     堆積(C > C∞): i_d = δd・(C∞−C)/C*・|V|(負)
!   fx(hs への固体柱状量)= C*・i・dtw。可動層クランプ(侵食 ≤ sd)、
!   浮遊量クランプ(堆積 ≤ hs)、z・sd の共動更新、gwflow 容量引き渡し、
!   乾燥セル(h ≤ dd)の全量繰り入れは calc_suspend と同一規約。
!   間隙水の授受は既定では無視(suspend と同じ近似。水相は独立に保存)。f_dbwet で
!   1: 飽和床の連行、2: gwflow 併用(排水可能分 sy0)、3: 2 + 保持水 λ − sy0(§28.7・§28.17)。
!
!   停止条件の切替(f_dbstop):
!     0: なし(∝|V| の E-D のみ = Kanako 相当。|V|→0 で交換凍結)
!     1: 低速凝集 — vv < db_vstop かつ C > C∞ のセルで、平衡濃度までの
!        超過分をレート db_wstop(河床深さ換算)で河床へ転換する。
!        停止土塊が z へ固定され天然ダムの地形になる(数値的閉包で
!        あり文献式ではない — debris_plan.md §2.2)
!
!   勾配は最急勾配(地形勾配。D∞ の slope8。流向非依存 = 速度 0 でも
!   定義される)。時刻 n の s%z(自セル+近傍。ハロはステップ頭交換で
!   最新)を読むため、本プロセスは m_geomorph_calc の先頭で適用される。
!   morfac は 1 に限定(init で検証。イベント計算)。
!
!   土石流による岩盤侵食(f_rockinc の rock_kdb > 0。§89.18、plan §12): パス 1 で、濃い混合体
!   (C >= db_cmin)が流れている(|V| >= db_vstop)湿潤セルの裸岩の低下速度
!     E_d0 = f_r k_d max(τ_d/τ_cd − 1, 0)^{m_d}、τ_d = ρ_w (1 + sC) g_e h_t tanθ_f
!   を gm%rk%edb に書く(θ_f は slope_flow の流向の河床勾配(下流側の片側差分)で下りのみ。
!   g_e は運動方程式と同じ有効重力で、f_gravity_correction = 1 なら g cos²θ = g/(1 + |∇z|²)
!   (θ は地盤の傾斜角、|∇z| はセルの地盤の勾配の大きさ。軸方向の両隣との差の minmod =
!   zdiff_minmod。developer.md §91)、0 なら g)。パス 2 は E-D を適用した後の自セルの
!   sd で被覆を厳密に積分し(rock_cover_inc)、生成物を 1:1 で sd に足す(z は不変)。
!======================================================================
submodule(m_geomorph) m_geomorph_debris
  use m_parallel, only : par_stop, dcp, par_halo_cell, is_root
  use m_swflow_enc, only : m_swflow_enc_set_debris, opt, bcs, bc_open_face, zdiff_minmod
  use m_fileio, only : fileio_read_matrix
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  implicit none

  ! 平衡濃度の係数と勾配の閾値(出典はヘッダ。原式固定で namelist にしない — developer.md §19.8 の原則2)
  real, parameter :: db_tan2 = 0.03      ! 未成熟/掃流の境界 tanθ(Takahashi ら 2001)
  real, parameter :: db_immat = 6.7      ! 未成熟の係数(C∞ = 6.7 C∞d²。石礫型より小さい所だけ)
  real, parameter :: db_cfrac = 0.9      ! C∞ の上限係数(C∞ ≤ 0.9 C*)
  real, parameter :: db_tanphi_min = 0.138   ! db_phi の下限の tanφ(φ ≈ 7.9°。入力の確かめ)

  ! 高橋・中川(1991)新砂防 44(3) の定数(原式固定。f_dbed=3)
  real, parameter :: tk_ab = 0.02        ! a_i・sinα_i(式(2)(15)の 0.02)
  real, parameter :: tk_p = 1.0 / 3.0    ! 堆積の慣性係数の定数 p(式(27)。採用値)
  real, parameter :: tk_cbl = 0.4        ! 掃流状集合流動の濃度の上限(C <= 0.4 C*。式(3) の下。
                                         !   m_swflow_enc の db_cbl と同じ値。f_dbimm = 1 の堆積式の切り替え)

  real, parameter :: rk_rhow = 1000.0    ! 水の密度 (kg/m3。岩盤侵食の駆動応力。rockinc と同じ)

  ! 土層が地表まで飽和したとみなす、地下貯留の不足の幅(容量 sy0・sd に対する比。独自。namelist に
  ! しない)。側方の地下水流は、流れのある所の貯留を 1 回ごとに容量の K・J・Δt/(Δx・sy0) 倍(透水係数
  ! 100 mm/h・Δt/Δx = 0.01 s/m で 1e-7〜1e-6 の桁)欠かせるので、丸めだけの余裕では足りない。
  ! 不飽和床の侵食式の切り替え(gw_full)と、斜面安定判定の全水頭に地表水をつなぐ幅(slide_head)に
  ! 使う(developer.md §28.20)
  real, parameter :: gw_wfull = 1.0e-3

  ! 斜面安定判定で、濃い混合体が載るセルを判定から外す下限(f_slide_noflow = 1。独自の定数。namelist に
  ! しない)。載っている土砂を堆積に直した厚さ hs/C* が、判定する厚さ d = min(sd, slide_dmax) のこの比
  ! 以上のセルだけを外す。slide_dmax で流動化した直後は比 1 で、流れ去って比がこの値を切ると下の層を
  ! 判定する。0.25〜0.75 の範囲で、崩れる量はほとんど変わらない(developer.md §28.24)
  real, parameter :: sl_film = 0.5

contains

!----------------------------------------------------------------------
! 土石流 E-D の初期化(検証と距離テーブル。エッジ作業領域は不要)
!----------------------------------------------------------------------
module subroutine init_debris(gm, p, g, list)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_geomorph), intent(in) :: list
  integer :: k
  real, parameter :: deg2rad = acos(-1.0) / 180.0
  real :: phi, wstop, d50, erest, mu, xi, tauy, sphi, sgam   ! 既定適用後の有効値(§62)
  real :: kuns                                               ! 不飽和床の侵食式の K(§28.18)

  ! 既定を適用しない経路では namelist の値をそのまま持つ(従来と同値)
  wstop = list%db_wstop
  erest = list%db_erest
  mu = list%db_mu
  xi = list%db_xi
  tauy = list%db_tauy

  ! 内部摩擦角 φ は平衡濃度系の E-D(f_dbed=1,2,3)と濃度依存の降伏抵抗
  ! (f_dbres=1,2)が使う。等価流体構成(f_dbed=0,4 + f_dbres=0,3,4,5)では不要
  if ((list%f_dbed >= 1 .and. list%f_dbed <= 3) &
      .or. list%f_dbres == 1 .or. list%f_dbres == 2) then
    phi = gm_param("db_phi", list%db_phi, 35.0, " deg")   ! 礫質土砂の代表(§62)
    if (phi <= 0.0 .or. phi >= 90.0) then
      call par_stop("list_geomorph: f_debris requires db_phi in (0, 90) deg")
    end if
    gm%db_tanphi = tan(phi * deg2rad)
    ! 入力の確かめ: φ の下限(tanφ > 0.138、φ ≈ 7.9°)。礫質土砂の内部摩擦角は 30〜40° で、
    ! これより小さい値は入力の誤りとして止める
    if (gm%db_tanphi <= db_tanphi_min) then
      call par_stop("list_geomorph: db_phi is too small, tan(phi) > 0.138 is required " &
                    // "(internal friction angle of sediment is usually 30-40 deg)")
    end if
  end if
  if (list%f_dbed >= 1 .and. list%f_dbed <= 4) then       ! 5(Hungr の則)は δe を使わない
    if (list%db_delte <= 0.0) call par_stop("list_geomorph: db_delte must be > 0")
  end if
  if (list%f_dbed >= 1 .and. list%f_dbed <= 3) then
    if (list%db_deltd <= 0.0) call par_stop("list_geomorph: db_deltd must be > 0")
  end if
  gm%db_delte = list%db_delte
  gm%db_deltd = list%db_deltd
  ! C* = 1 − λ(空隙率は土砂プロセス共有の fluv_porosity。新パラメータに
  ! しない — 物理パラメータの共有原則 §19.8)
  gm%db_cstar = 1.0 / gm%poroi

  select case (list%f_dbstop)
    case (0)      ! なし
      continue
    case (1)      ! 低速凝集
      if (list%db_vstop <= 0.0) then
        call par_stop("list_geomorph: f_dbstop=1 requires db_vstop > 0")
      end if
      wstop = gm_param("db_wstop", list%db_wstop, 0.05, " m/s")
      if (wstop <= 0.0) then
        call par_stop("list_geomorph: f_dbstop=1 requires db_wstop > 0")
      end if
    case default
      call par_stop("list_geomorph: f_dbstop must be 0(none) or 1(low-velocity settling)")
  end select
  gm%f_dbstop = list%f_dbstop
  gm%db_vstop = list%db_vstop
  gm%db_wstop = wstop

  ! E-D 式の選択
  !   2 = 江頭・芦田1992: E = |V|・C*・tan(θ−θe)。追加パラメータなし。
  !       典拠: Egashira & Ashida (1992), Morpho2DH Solver Manual 式(5)-(7)
  !   3 = 高橋・中川1991: 飽和床侵食(式12)+慣性係数付き堆積(式27)。
  !       レートは δe/δd・q_T/d_L(粒径 db_d50。既定 0.05 m)。
  !       典拠: 高橋・中川, 新砂防 44(3), 1991, 12-19
  ! 代表粒径は f_dbed=3 / f_dbres=2,3 が使う(既定 0.05 m = 石礫型の d_L。§62)
  d50 = list%db_d50
  if (list%f_dbed == 3 .or. list%f_dbres == 2 .or. list%f_dbres == 3) then
    d50 = gm_param("db_d50", list%db_d50, 0.05, " m")
  end if
  select case (list%f_dbed)
    case (0, 1, 2)      ! 0 = 交換なし(等価流体モード: 移流・停止のみ)
      gm%f_dbed = list%f_dbed
    case (3)
      if (d50 <= 0.0) then
        call par_stop("list_geomorph: f_dbed=3 requires db_d50 > 0 (grain size d_L of the rate q_T/d_L)")
      end if
      gm%f_dbed = list%f_dbed
    case (4)            ! 速度比例連行(E = δe・|V|。雪崩・岩屑なだれの走路連行)
      if (list%db_cmin <= 0.0 .or. list%db_cmin >= gm%db_cstar) then
        call par_stop("list_geomorph: db_cmin must be in (0, C*)")
      end if
      gm%f_dbed = list%f_dbed
    case (5)            ! Hungr の連行則(E = E_r・h_t・|V|。developer.md §129)
      if (list%db_cmin <= 0.0 .or. list%db_cmin >= gm%db_cstar) then
        call par_stop("list_geomorph: db_cmin must be in (0, C*)")
      end if
      if (list%db_er <= 0.0) then
        call par_stop("list_geomorph: f_dbed=5 (Hungr's entrainment law) requires db_er > 0 (growth rate, 1/m)")
      end if
      gm%f_dbed = list%f_dbed
    case default
      call par_stop("list_geomorph: f_dbed must be 0(no exchange), 1(simplified)," &
                    // " 2(Egashira-Ashida), 3(Takahashi-Nakagawa 1991)," &
                    // " 4(velocity-proportional entrainment) or 5(Hungr's entrainment law)")
  end select
  ! 連行則の追加の選択子(developer.md §129。どれも既定は従来のまま)
  !   db_er   : Hungr の則の成長率 E_r(f_dbed = 5 だけが使う)
  !   db_hent : 連行する流動深の下限(f_dbed = 4・5。ほかの式で指定されたら止める)
  !   f_dbmom : 侵食・連行で加わる質量を静止から加速する分を数える(f_dbed = 1〜5。配列の確保は init_debris_state)
  gm%db_er = list%db_er
  if (list%db_hent < 0.0) call par_stop("list_geomorph: db_hent must be >= 0")
  if (list%db_hent > 0.0 .and. list%f_dbed /= 4 .and. list%f_dbed /= 5) then
    call par_stop("list_geomorph: db_hent (minimum flow depth for entrainment) is for f_dbed=4 or 5")
  end if
  gm%db_hent = list%db_hent
  select case (list%f_dbmom)
    case (0)
    case (1)
      if (list%f_dbed == 0) then
        call par_stop("list_geomorph: f_dbmom=1 needs an exchange law (f_dbed=1..5); f_dbed=0 has no entrainment")
      end if
    case default
      call par_stop("list_geomorph: f_dbmom must be 0(entrained mass joins at the flow velocity) " &
                    // "or 1(accelerated from rest)")
  end select
  gm%f_dbmom = list%f_dbmom

  ! 抵抗則(実体は m_swflow_enc。パラメータをここで検証して渡す。
  ! 初期化順序: geomorph init は swflow init より前 — m_main 参照)
  select case (list%f_dbres)
    case (0)      ! マニングのみ(E-D の単独検証用)
      continue
    case (1)      ! クーロン+マニング合成
      if (list%db_vstop <= 0.0) then
        call par_stop("list_geomorph: f_dbres=1 requires db_vstop > 0 (yield threshold)")
      end if
    case (2)      ! 江頭構成則(τy + 層流抵抗。江頭ら1989 式(25)/Morpho2DH 式(17)(19))
      if (list%db_vstop <= 0.0) then
        call par_stop("list_geomorph: f_dbres=2 requires db_vstop > 0 (yield threshold)")
      end if
      if (d50 <= 0.0) then
        call par_stop("list_geomorph: f_dbres=2 requires db_d50 > 0 (h/d of the laminar resistance)")
      end if
      erest = gm_param("db_erest", list%db_erest, 0.85, "")   ! 江頭系の慣用値(§62)
      if (erest <= 0.0 .or. erest > 1.0) then
        call par_stop("list_geomorph: f_dbres=2 requires db_erest in (0, 1]" &
                      // " (particle restitution coefficient; a material value with no default in the literature)")
      end if
      if (list%db_cmin <= 0.0 .or. list%db_cmin >= gm%db_cstar) then
        call par_stop("list_geomorph: db_cmin must be in (0, C*)")
      end if
    case (3)      ! 高橋・中川1991 石礫型(式(22)-(25)。tanα'=0.45, A'=4 は原式固定)
      if (list%db_vstop <= 0.0) then
        call par_stop("list_geomorph: f_dbres=3 requires db_vstop > 0 (yield threshold)")
      end if
      if (d50 <= 0.0) then
        call par_stop("list_geomorph: f_dbres=3 requires db_d50 > 0 (d_L/h of the resistance law)")
      end if
      if (list%db_cmin <= 0.0 .or. list%db_cmin >= gm%db_cstar) then
        call par_stop("list_geomorph: db_cmin must be in (0, C*)")
      end if
    case (4)      ! Voellmy 等価流体(降伏 μ + 乱流項 gV²/(ξh)。RAMMS/Titan2D 系)
      ! 既定 μ=0.2, ξ=1000(RAMMS の雪崩の慣用域 0.15〜0.3/1000〜3000 の、μ は中ほど・ξ は下端。
      ! 岩屑なだれは μ 0.1・ξ 200〜500 と小さめ。慣性なし底層の bs_mu/bs_xi とは別の値。§62)
      mu = gm_param("db_mu", list%db_mu, 0.2, "")
      xi = gm_param("db_xi", list%db_xi, 1000.0, " m/s2")
      if (mu <= 0.0) then
        call par_stop("list_geomorph: f_dbres=4 requires db_mu > 0 (Voellmy friction coefficient)")
      end if
      if (xi <= 0.0) then
        call par_stop("list_geomorph: f_dbres=4 requires db_xi > 0 (Voellmy turbulence coefficient, m/s2)")
      end if
      if (list%db_vstop <= 0.0) then
        call par_stop("list_geomorph: f_dbres=4 requires db_vstop > 0 (yield threshold)")
      end if
      if (list%db_cmin <= 0.0 .or. list%db_cmin >= gm%db_cstar) then
        call par_stop("list_geomorph: db_cmin must be in (0, C*)")
      end if
    case (5)      ! 一定停止応力 τ_y + マニング合成(VolcFlow 型)
      tauy = gm_param("db_tauy", list%db_tauy, 10000.0, " Pa")  ! 火砕流 5〜50 kPa の下寄り(§62)
      if (tauy <= 0.0) then
        call par_stop("list_geomorph: f_dbres=5 requires db_tauy > 0 (constant retarding stress, Pa)")
      end if
      if (list%db_vstop <= 0.0) then
        call par_stop("list_geomorph: f_dbres=5 requires db_vstop > 0 (yield threshold)")
      end if
      if (list%db_cmin <= 0.0 .or. list%db_cmin >= gm%db_cstar) then
        call par_stop("list_geomorph: db_cmin must be in (0, C*)")
      end if
    case default
      call par_stop("list_geomorph: f_dbres must be 0(Manning), 1(Coulomb+Manning)," &
                    // " 2(Egashira), 3(Takahashi-Nakagawa 1991), 4(Voellmy)" &
                    // " or 5(constant retarding stress)")
  end select
  ! 曲率項(§28.10): 降伏項 a_y = ge・(摩擦係数) に遠心加速度の倍率
  ! max(0, 1 + a_c/g_n) を乗じる。垂直応力に比例する降伏則(f_dbres=1〜4)
  ! だけが対象で、τ_y 一定(f_dbres=5)には物理的に掛ける理由がない
  select case (list%f_dbcurv)
    case (0)
      continue
    case (1)
      if (list%f_dbres < 1 .or. list%f_dbres > 4) then
        call par_stop("list_geomorph: f_dbcurv=1 requires f_dbres=1..4" &
                      // " (resistance laws whose yield term is proportional to the normal stress)")
      end if
    case default
      call par_stop("list_geomorph: f_dbcurv must be 0 or 1")
  end select
  gm%f_dbcurv = list%f_dbcurv
  gm%db_mu = mu
  gm%db_xi = xi
  gm%db_tauy = tauy
  gm%f_dbres = list%f_dbres
  gm%db_d50v = d50
  gm%db_erest = erest
  gm%db_cmin = list%db_cmin
  ! f_dbres = 3 の掃流状集合流動の抵抗の (d_L/h) の指数(developer.md §28.18。既定 1 = 新砂防 44(3)
  ! 式(24)(25) の印字どおり、2 = 同論文の等流の式(3) から導く形 = 年報 34 B-2 式(31))
  if (list%db_immexp /= 1 .and. list%db_immexp /= 2) then
    call par_stop("list_geomorph: db_immexp must be 1 or 2")
  end if
  if (list%db_immexp == 2 .and. list%f_dbres /= 3) then
    call par_stop("list_geomorph: db_immexp=2 requires f_dbres=3 (Takahashi-Nakagawa 1991)")
  end if
  call m_swflow_enc_set_debris(gm%f_dbres, gm%db_tanphi, gm%sgrav, gm%db_vstop, &
                               gm%db_cstar, gm%db_cmin, gm%db_d50v, gm%db_erest, &
                               gm%db_mu, gm%db_xi, gm%db_tauy, gm%f_dbcurv, list%db_immexp)

  ! 高橋・中川の式の追加の選択子(developer.md §28.18。どれも f_dbed = 3 / f_dbres = 3 の中の切り替えで、
  ! 既定では従来の経路だけを通る)
  !   f_dbunsat = 1: 河床が不飽和のセルの侵食に、不飽和床の侵食式(新砂防 44(3) 式(10))を使う。
  !     K = db_kunsat(既定 0.01 = 同論文の洞谷への適用値)。地下水計算なしのときは db_satbed < 1 を
  !     不飽和と読む(同論文は洞谷の計算で、勾配 21° 以上の区間の飽和度を s_b = 0.8、それ以下を 1.0 とする)
  !   f_dbimm = 1: 緩い勾配の掃流状集合流動の平衡濃度 6.7 c∞²(年報 34 B-2 式(12))と堆積速度式
  !     (新砂防 式(28)。δ'd = db_deltdi、既定 0.1 = 洞谷への適用値)
  select case (list%f_dbunsat)
    case (0)
      continue
    case (1)
      if (list%f_dbed /= 3) then
        call par_stop("list_geomorph: f_dbunsat=1 requires f_dbed=3 (Takahashi-Nakagawa 1991)")
      end if
      if (list%db_satbed < 0.0 .or. list%db_satbed > 1.0) then
        call par_stop("list_geomorph: db_satbed must be in [0, 1]")
      end if
      kuns = gm_param("db_kunsat", list%db_kunsat, 0.01, "")
      if (kuns <= 0.0) call par_stop("list_geomorph: db_kunsat must be > 0")
      gm%db_kuns = kuns / gm%sgrav
      gm%db_unsat0 = (list%db_satbed < 1.0)
    case default
      call par_stop("list_geomorph: f_dbunsat must be 0(saturated-bed erosion only) or " &
                    // "1(unsaturated-bed erosion where the bed is unsaturated)")
  end select
  gm%f_dbunsat = list%f_dbunsat
  select case (list%f_dbimm)
    case (0)
      continue
    case (1)
      if (list%f_dbed /= 3) then
        call par_stop("list_geomorph: f_dbimm=1 requires f_dbed=3 (Takahashi-Nakagawa 1991)")
      end if
      gm%db_deltdi = gm_param("db_deltdi", list%db_deltdi, 0.1, "")
      if (gm%db_deltdi <= 0.0) call par_stop("list_geomorph: db_deltdi must be > 0")
    case default
      call par_stop("list_geomorph: f_dbimm must be 0(stony-type laws at all slopes) or " &
                    // "1(immature debris flow on gentle slopes)")
  end select
  gm%f_dbimm = list%f_dbimm

  ! 侵食を動ける粒径階に限る(f_dbsel。混合粒径との併用の選択子。段 2c-4。developer.md §143)
  !   高橋・井上・中川・里深 (2000) の式(19)〜(21)、高橋・中川・里深・川池 (2001) の式(26): 流れで動かせる最大の
  !   粒子の粒径は流動深と同じとして、動ける粒径階だけを侵食する(土石流・掃流状集合流動の型)。掃流の型
  !   (2001 年の論文は水面勾配 0.03 以下)では、限界掃流力が侵食される粒径を決める。
  !   粒径階 k の侵食速度は、1 = 式の印字どおり i K3 F_k(K3 は動ける粒径階の表層の割合の和。かさでは i K3²)、
  !   2 = i F_k(かさでは i K3。同じ論文の本文「i K3 がバルクの侵食速度」に合わせた形)。
  !   型を分ける勾配 db_seltan(既定 0.03)は、パス 1 の式が平衡濃度に使うのと同じ流動面の勾配で判定する。
  !   判定と侵食量の書き換えは m_geomorph_bedmix の debris_exchange_bmix_sel(calc_debris のパス 1 の後)
  select case (list%f_dbsel)
    case (0)
      continue
    case (1, 2)
      if (list%f_dbed /= 3) then
        call par_stop("list_geomorph: f_dbsel=1,2 requires f_dbed=3 (Takahashi-Nakagawa 1991)")
      end if
      if (list%f_bedmix /= 1) then
        call par_stop("list_geomorph: f_dbsel=1,2 requires the mixed-size bed (f_bedmix=1)")
      end if
      gm%db_seltan = gm_param("db_seltan", list%db_seltan, 0.03, "", unset=-9999.0)
      if (gm%db_seltan < 0.0) call par_stop("list_geomorph: db_seltan must be >= 0")
      if (.not. allocated(gm%dbr%tsel)) then
        allocate(gm%dbr%tsel(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
      end if
    case default
      call par_stop("list_geomorph: f_dbsel must be 0(erosion takes the bed composition), " &
                    // "1(only the movable grain-size classes; class rate i*K3*F_k as printed in the papers) or " &
                    // "2(only the movable classes; class rate i*F_k)")
  end select
  gm%f_dbsel = list%f_dbsel

  ! 間隙水の連行(f_dbwet。高橋・中川・山敷1991(京大防災研年報 34 B-2)式(5)の源泉 i{c*+(1−c*)s_b} 形)
  select case (list%f_dbwet)
    case (0)
      continue
    case (1)
      if (list%db_satbed < 0.0 .or. list%db_satbed > 1.0) then
        call par_stop("list_geomorph: db_satbed must be in [0, 1]")
      end if
      ! gwflow との併用は不可: 侵食時の間隙水放出は gwflow 併用時は
      ! 容量超過引き渡し(hg → h)が担っており、二重計上になる。
      ! (gw_active は gwflow init 後に確定するため、ここでは設定ファイル
      !  指定の有無で判定する。fn_gwflow を書いたまま f_gwvertical=0 で
      !  無効化している構成もエラーになるが、メッセージで案内する)
      if (len_trim(p%fn_gwflow) > 0) then
        call par_stop("list_geomorph: f_dbwet=1 cannot be combined with gwflow (the pore water released by " &
                      // "erosion would be counted twice with the hand-over of the excess over the capacity); " &
                      // "remove fn_gwflow, or use f_dbwet=2 with gwflow")
      end if
    case (2)
      ! gwflow 併用の間隙水(developer.md §28.7): 堆積で増えた層の容量を地表水で
      ! 満たし、侵食で削られた層の間隙水を地下貯留から戻す。hg を使うので gwflow が要る
      if (len_trim(p%fn_gwflow) == 0) then
        call par_stop("list_geomorph: f_dbwet=2 requires gwflow (fn_gwflow); to treat pore water " &
                      // "without gwflow, use f_dbwet=1")
      end if
    case (3)
      ! 2 に保持水 w_r = λ − sy0 の授受を足す(developer.md §28.17)。2 は排水可能分 sy0 しか
      ! 授受しないので、sy0 < λ では堆積物が間隙の一部しか水を取らず、残りが地表に余る。
      ! 3 は土と一緒に動く保持水も授受し、堆積物は全間隙 λ の水を取る(侵食・崩壊では戻す)
      if (len_trim(p%fn_gwflow) == 0) then
        call par_stop("list_geomorph: f_dbwet=3 requires gwflow (fn_gwflow); to treat pore water " &
                      // "without gwflow, use f_dbwet=1")
      end if
      if (g%sy0 > (1.0 - gm%db_cstar) * (1.0 + 1.0e-12)) then
        call par_stop("list_geomorph: f_dbwet=3 requires sy0 <= fluv_porosity " &
                      // "(the drainable porosity cannot exceed the total porosity)")
      end if
      gm%db_wret = max((1.0 - gm%db_cstar) - g%sy0, 0.0)
      if (.not. allocated(gm%dbr%wdrow)) then
        allocate(gm%dbr%wdrow(dcp%js:dcp%je), source = 0.0_real64)
      end if
    case default
      call par_stop("list_geomorph: f_dbwet must be 0(ignore), 1(saturated-bed entrainment), " &
                    // "2(pore water with gwflow) or 3(2 + retained pore water)")
  end select
  gm%f_dbwet = list%f_dbwet
  gm%db_lamsb = (1.0 - gm%db_cstar) * list%db_satbed    ! λ・s_b(λ = 1−C*)

  ! 8近傍距離テーブル(最急勾配 slope8 用)
  do k = 1, 8
    gm%dbr%dist8(k) = sqrt((din(k) * g%dx)**2 + (djn(k) * g%dy)**2)
  end do

  ! E-D 交換量の作業領域(2パス構造。calc_debris ヘッダ参照)
  if (.not. allocated(gm%dbr%fx)) then
    allocate(gm%dbr%fx(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
  end if

  ! --- 瞬時流動化(f_release)。fn_dbinit の有無で有効化 ---
  if (len_trim(list%fn_dbinit) > 0) then
    if (list%db_relsat < 0.0 .or. list%db_relsat > 1.0) then
      call par_stop("list_geomorph: fn_dbinit requires db_relsat in [0, 1]")
    end if
    gm%f_release = 1
    gm%db_reltime = list%db_reltime
    gm%db_relsat = list%db_relsat
    call read_release(gm, p, g, trim(list%fn_dbinit))
  end if

  ! --- 無限長斜面安定判定(f_slide。2 = 判定のみ = Fs 診断・危険度
  !     マップ用で流動化しない(§28.9)。パラメータ要件は 1 と同じ)---
  if (list%f_slide > 0) then
    if (list%f_slide /= 1 .and. list%f_slide /= 2) then
      call par_stop("list_geomorph: f_slide must be 0, 1(judge+fluidize) or 2(judge only)")
    end if
    if (list%slide_c < 0.0) call par_stop("list_geomorph: slide_c must be >= 0")
    ! 既定 φs=30°, γt=18000 N/m³(表層崩壊の安定解析の慣用値。§62)
    sphi = gm_param("slide_phi", list%slide_phi, 30.0, " deg")
    sgam = gm_param("slide_gamma", list%slide_gamma, 18000.0, " N/m3")
    if (sphi <= 0.0 .or. sphi >= 90.0) then
      call par_stop("list_geomorph: f_slide requires slide_phi in (0, 90) deg")
    end if
    if (sgam <= 0.0) then
      call par_stop("list_geomorph: f_slide requires slide_gamma > 0 (N/m3)")
    end if
    if (list%db_relsat < 0.0 .or. list%db_relsat > 1.0) then
      call par_stop("list_geomorph: f_slide requires db_relsat in [0, 1]")
    end if
    gm%f_slide = list%f_slide
    gm%sl_c = list%slide_c
    gm%sl_tanphi = tan(sphi * deg2rad)
    gm%sl_gamma = sgam
    gm%db_relsat = list%db_relsat      ! gwflow 無効時の間隙水付与(release と共有)
    if (.not. allocated(gm%dbr%sld)) then
      allocate(gm%dbr%sld(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = .false.)
    end if
  end if

  ! --- 斜面安定判定の選択子(developer.md §28.19。f_slide_noflow のほかは既定が従来の経路。
  !     f_slide_noflow は未指定なら、f_slide を使うとき 1・使わないとき 0。§136) ---
  if (list%f_slide == 0 .and. (list%f_slide_seep /= 0 .or. list%f_slide_wet /= 0 &
      .or. (list%f_slide_noflow /= 0 .and. list%f_slide_noflow /= -9999) .or. list%slide_dmax /= 0.0)) then
    call par_stop("list_geomorph: f_slide_seep, f_slide_wet, f_slide_noflow and slide_dmax require " &
                  // "f_slide = 1 or 2")
  end if
  select case (list%f_slide_seep)
    case (0)
      continue
    case (1)
      ! 浸透力は地下水の飽和厚から求める。地下水計算がなければ間隙水圧は 0 で、式は従来と同じになる
      if (len_trim(p%fn_gwflow) == 0) then
        call par_stop("list_geomorph: f_slide_seep=1 requires the groundwater computation (fn_gwflow)")
      end if
      if (.not. allocated(gm%dbr%hd)) then
        allocate(gm%dbr%hd(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      end if
    case default
      call par_stop("list_geomorph: f_slide_seep must be 0(slope-parallel seepage) or " &
                    // "1(seepage force from the total-head gradient)")
  end select
  if (list%f_slide_wet /= 0 .and. list%f_slide_wet /= 1) then
    call par_stop("list_geomorph: f_slide_wet must be 0 or 1(fluidize only failures caused by pore pressure)")
  end if
  if (list%f_slide_noflow /= -9999 .and. list%f_slide_noflow /= 0 .and. list%f_slide_noflow /= 1) then
    call par_stop("list_geomorph: f_slide_noflow must be 0(judge every cell) or 1(do not judge cells under " &
                  // "a dense mixture unless the mixture is thin compared with the judged layer)")
  end if
  if (list%slide_dmax < 0.0) call par_stop("list_geomorph: slide_dmax must be >= 0 (0 = whole soil layer)")
  gm%f_slide_seep = list%f_slide_seep
  gm%f_slide_wet = list%f_slide_wet
  if (list%f_slide_noflow == -9999) then
    gm%f_slide_noflow = merge(1, 0, list%f_slide > 0)     ! 未指定: f_slide を使うとき 1(§136)
  else
    gm%f_slide_noflow = list%f_slide_noflow
  end if
  gm%sl_dmax = list%slide_dmax
end subroutine


!----------------------------------------------------------------------
! 崩壊深分布ファイルを読み帯を切り出す(全ランク冗長の全域読み。
! read_hinit と同じ流儀。負値は設定誤りとして停止)
!----------------------------------------------------------------------
subroutine read_release(gm, p, g, fname)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: fname
  real, allocatable :: wk(:,:)
  allocate(wk(1:g%nx, 1:g%ny), source = 0.0)
  call fileio_read_matrix(trim(p%dir_data)//"/"//fname, g%nx, g%ny, wk, p%f_input_mode)
  if (minval(wk) < 0.0) then
    call par_stop("list_geomorph: fn_dbinit release depth has negative values: "//fname)
  end if
  allocate(gm%dbr%rel(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = wk(dcp%ish:dcp%ieh, dcp%js:dcp%je))
end subroutine


!----------------------------------------------------------------------
! 土石流の侵食・堆積(2パス構造)
!   パス1: 時刻 n の z(自セル+近傍の最急勾配)から交換量 fx を
!          gm%dbr%fx に計算する(s への書き込みなし)
!   パス2: fx を適用する(書き込みは自セルに閉じる。近傍読みなし)
!   1パスのその場更新は「slope8 の近傍 z 読み vs 他スレッドの z 書き」の
!   OpenMP データ競合になる(np=4 の state.dat 非決定で実検出)。
!   suspend/wash は近傍を読まないため1パスで安全 — この差に注意
!----------------------------------------------------------------------
module subroutine calc_debris(gm, p, g, s, dtw)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dtw       ! 実効時間刻み(morfac=1 を init で保証済み)
  integer :: i, j
  real :: tanth, cinf, cc, hm, fx, dzb, cap, fxg, hseq, dhw, fwh
  real :: fxcap                               ! 可動層クランプの上限(固体の柱)
  real :: dzc                                 ! 河床(セル平均)の変化。家屋の空隙率のセルは dzb·gv(§148.4)
  logical :: gva                              ! 家屋の空隙率(fn_gv。§148.4)
  real :: tanthc, sinthc, vcr, fac
  real :: cstn, sinth                         ! 石礫型の平衡濃度と流動面の勾配の sin(不飽和床の侵食式。§28.18)
  logical :: immd                             ! 緩い勾配の掃流状集合流動の式を使うか(f_dbimm = 1。同上)
  real :: tanf, ge, taud, fr, bd, bdm, area   ! 土石流による岩盤侵食(§89.18)
  real :: gzx, gzy                            ! 同上の有効重力の地盤の勾配(§91)
  real :: wdf                                 ! 保持水の不足(f_dbwet = 3。層の平面の水深 m)
  real(real64) :: vd, wd
  logical :: rkd, gcorr, wret
  logical :: hent                             ! 連行する流動深の下限があるか(db_hent > 0。§129)
  logical :: mom                              ! 加わる質量の運動量を数えるか(f_dbmom = 1。§129)
  real :: m0                                  ! 交換の前の流動体の質量(水の厚さに換算。h + (1 + s) hs)

  ! --- f_dbed=3 の流動面勾配は近傍の h・hs を読む。両者のハロは
  !     ステップ頭交換のままで、swflow が帯内を更新済み = 帯界面で
  !     古い(calc_fluvial の冒頭交換と同じ構図。np=2 の state.dat
  !     不一致で実検出)。ここで最新化する(判定は namelist 由来で
  !     全ランク同一 = collective 安全。z は交換済みで不要) ---
  ! 斜面安定判定の全水頭(f_slide_seep = 1。§28.19)も近傍の流動面(h・hs)と地下貯留 hg を読むので、
  ! 同じ理由で最新化する(hg は地下水計算が帯内を更新済み。z・sd は geomorph の末尾の交換で最新)
  if (gm%f_dbed == 3 .or. gm%f_slide_seep == 1) call par_halo_cell(s%h)
  if (gm%f_dbed == 3 .or. gm%f_slide_seep == 1) call par_halo_cell(s%hs)
  if (gm%f_slide_seep == 1) call par_halo_cell(s%hg)

  ! --- 斜面安定のパス1: Fs 評価(時刻 n の z。E-D パス2 より前に評価する
  !     ことで、勾配読みが帯内更新とハロの不整合を起こさない) ---
  if (gm%f_slide > 0) call slide_pass1(gm, p, g, s)

  ! --- 土石流による岩盤侵食(§89.18)の有無と、駆動応力の有効重力(運動方程式と同じ) ---
  rkd = gm%rk%db
  gcorr = .false.
  if (rkd .and. allocated(opt)) gcorr = (opt%f_gravity_correction > 0)

  ! --- パス1: 交換量の計算(時刻 n の状態のみを読む) ---
  immd = (gm%f_dbimm == 1)
  hent = (gm%db_hent > 0.0)
  ! 家屋の空隙率(fn_gv。§148.4): hs は h と同じ空隙の柱なので、交換 fx で動く固体は fx·gv·A。
  ! 河床 z はセル平均なので、河床の変化は fx·gv を(家屋の下も含めて)セル全体に均した厚さに
  ! する(calc_suspend と同じ)
  gva = g%gv_active
  !$omp parallel do schedule(static) private(i, j, tanth, cinf, cc, hm, fx, hseq, &
  !$omp                                      tanthc, sinthc, vcr, fac, tanf, ge, taud, fr, gzx, gzy, &
  !$omp                                      cstn, sinth, fxcap) &
  !$omp   default(none) shared(dcp, g, gm, rkd, gva, s, p, dtw, hent, immd, gcorr)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%dbr%fx(i,j) = 0.0
      if (rkd) gm%rk%edb(i,j) = 0.0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      ! 可動層クランプの上限: 河床側は ×morfac・poroi(家屋の空隙率のセルは ×gv も)で減るため
      ! 換算して制限
      if (gva) then
        fxcap = s%sd(i,j) / (gm%morfac * gm%poroi * s%gv(i,j))
      else
        fxcap = s%sd(i,j) / (gm%morfac * gm%poroi)
      end if
      if (s%h(i,j) <= p%dd) then
        ! 乾燥セル: 浮遊分を全量河床へ(calc_suspend と同一の閉じ)
        if (s%hs(i,j) <= 0.0) cycle
        fx = -s%hs(i,j)
      else
        ! 混合体積濃度 C = hs/(h+hs)(希薄極限で hs/h に漸近)
        hm = s%h(i,j) + max(s%hs(i,j), 0.0)
        cc = 0.0
        if (s%hs(i,j) > 0.0) cc = s%hs(i,j) / hm
        if (gm%f_dbed == 0) then
          ! 交換なし(等価流体モード: 移流・停止のみ。火砕流・岩屑なだれ —
          ! debris_plan.md 火山編)。f_dbstop=1 の平衡濃度は 0 扱い =
          ! 低速セルの hs 全量が db_wstop レートで河床へ固定される
          fx = 0.0
          cinf = 0.0
        else if (gm%f_dbed == 4) then
          ! 速度比例連行(E = δe・|V|。雪崩・岩屑なだれの走路連行 —
          ! users_guide/geomorph.md 雪崩の項)。連行のみで堆積はなし
          ! (停止・堆積は f_dbstop=1 が担う。平衡濃度は 0 扱い)。
          ! 密な流動体(C >= db_cmin)のセルだけが連行する — 移流の
          ! 希薄な裾(微小 hs)が全速で削るのを防ぐ閾値
          fx = 0.0
          cinf = 0.0
          if (s%vv(i,j) > 0.0 .and. cc >= gm%db_cmin) then
            fx = gm%db_cstar * gm%db_delte * s%vv(i,j) * dtw
            ! 可動層クランプ(連行可能層 = sd。雪崩では雪の厚さ)
            fx = min(fx, fxcap)
            ! 連行する流動深の下限(db_hent > 0 のときだけ。§129)
            if (hent) then
              if (hm < gm%db_hent) fx = 0.0
            end if
          end if
        else if (gm%f_dbed == 5) then
          ! Hungr の連行則(E = E_r・h_t・|V|。河床の低下速度が流動深と流速に比例する。Hungr 1995・
          ! McDougall & Hungr 2005 の DAN3D の形。§129)。連行だけで堆積はなく、停止・堆積は f_dbstop、
          ! 連行可能層は sd、密な流動体(C >= db_cmin)だけが連行するのは 4 と同じ
          fx = 0.0
          cinf = 0.0
          if (s%vv(i,j) > 0.0 .and. cc >= gm%db_cmin) then
            fx = gm%db_cstar * gm%db_er * hm * s%vv(i,j) * dtw
            fx = min(fx, fxcap)
            if (hent) then
              if (hm < gm%db_hent) fx = 0.0
            end if
          end if
        else if (gm%f_dbed == 2) then
          ! 江頭・芦田(1992): E = |V|・C*・tan(θ−θe)(流向の河床勾配。
          ! 侵食・堆積が1本の式で連続。Morpho2DH 式(5)-(7))
          if (s%vv(i,j) > 0.0) then
            tanth = slope_flow(g, s, i, j)
            fx = gm%db_cstar * s%vv(i,j) &
                 * tan(atan(tanth) - atan(gm%sgrav * cc / (gm%sgrav * cc + 1.0) &
                                          * gm%db_tanphi)) * dtw
            if (fx > 0.0) then
              ! 可動層クランプ(河床側は ×morfac・poroi で減るため換算して制限)
              fx = min(fx, fxcap)
            end if
          else
            ! 静止セルは E-D なし(E ∝ |V|)。停止判定用の勾配は地形勾配
            tanth = slope8(gm, g, s, i, j)
            fx = 0.0
          end if
          ! 停止条件(f_dbstop=1)の平衡濃度は同式の逆関数(勾配→濃度)
          cinf = ceq_egashira(gm, tanth)
        else if (gm%f_dbed == 3) then
          ! 高橋・中川(1991)新砂防 44(3)。単一粒径・飽和床形
          ! (多粒径の式(12)(27)は単一粒径 ρm=ρ, c_L=c_T=C, c*DL=C* で
          !  以下に帰着する — debris_plan.md §1)
          if (s%vv(i,j) > 0.0) then
            ! 流速ベクトル方向の流動面(z+h+hs)勾配(式(26))
            tanth = slope_flow_surf(g, s, i, j)
            cinf = ceq_egashira(gm, tanth)   ! 式(11)(13)の単一粒径形(上限 0.9C*)
            ! 緩い勾配の掃流状集合流動(f_dbimm = 1。§28.18): 平衡濃度を c_LS∞ = 6.7 c∞² に替える
            ! (c∞ より小さくなる勾配の領域だけ。年報 34 B-2 式(12))。石礫型の c∞ は cstn に残す
            cstn = cinf
            if (immd) cinf = ceq_immature(cinf)
            if (cc < cinf) then
              if (bed_unsat(gm, g, s, i, j)) then
                ! 不飽和床の侵食(f_dbunsat = 1。新砂防 44(3) 式(10)、年報 34 B-2 式(8)〜(11)):
                !   i/√(g h) = K sin^{3/2}θ {1 − s C (tanφ/tanθ − 1)}^{1/2} (tanφ/tanθ − 1)(C∞ − C) h/d_L
                ! 単一粒径では (tanφ/tanθ − 1) = 1/(s c∞) なので、石礫型の平衡濃度 c∞(cstn)で
                !   i = (K/s) √(g h) sin^{3/2}θ (1 − C/c∞)^{1/2} (C∞ − C)/c∞ h/d_L
                ! と書ける(C∞ は緩い勾配の掃流状集合流動では c_LS∞。それ以外は c∞ で (1 − C/c∞)^{3/2})。
                ! 上限濃度 0.9C* の急勾配でも、頭打ちした c∞ をこの形のまま使う(独自の閉じ。論文は
                ! この領域の C < 0.9C* の侵食速度を書いていない)。h は混合流動深、θ は飽和床の式と同じ
                sinth = tanth / sqrt(1.0 + tanth**2)
                fx = gm%db_cstar * gm%db_kuns * sqrt(p%gg * hm) * sinth * sqrt(sinth) &
                     * sqrt(1.0 - cc / cstn) * (cinf - cc) / cstn * hm / gm%db_d50v * dtw
              else
                ! 飽和床の侵食(式(12): δe・(C∞−C)/(C*−C∞)・q_T/d_L。
                ! 固体換算 fx = C*・i・dtw)
                fx = gm%db_cstar * gm%db_delte * (cinf - cc) / (gm%db_cstar - cinf) &
                     * s%vv(i,j) * hm / gm%db_d50v * dtw
              end if
              fx = min(fx, fxcap)
            else if (immd .and. cc <= tk_cbl * gm%db_cstar) then
              ! 掃流状集合流動(C <= 0.4C*)の堆積(f_dbimm = 1。新砂防 44(3) 式(28):
              ! δ'd・(C∞−C)/C*・q_T/d_L。慣性の係数を持たない)
              fx = gm%db_deltdi * (cinf - cc) * s%vv(i,j) * hm / gm%db_d50v * dtw
            else
              ! 堆積(式(27): δd・(1−V/(p・vc))⁴・(C∞−C)/C*・q_T/d_L。
              ! vc は限界速度(式(15))、tanθc は限界勾配(式(16))。
              ! 慣性係数が負(V ≥ p・vc)の間は堆積しない(慣性走行)
              ! 濃度が非正規化数(< tiny)のときは 0 と同じに扱う(堆積しない)。下の C*/C が C < C*/huge
              ! (3.3e-309)でオーバーフローするため。-Ofast のビルドは非正規化数を 0 に落とすので起きないが、
              ! 非正規化数を残すビルド(-Og -fcheck=all)では、侵食されない河床(濡れた基盤など)の上を進む
              ! 流れの先端の、ごく小さい土砂の柱の濃度で止まった(developer.md §142)
              fx = 0.0
              if (cc >= tiny(cc)) then
                tanthc = gm%sgrav * cc / (gm%sgrav * cc + 1.0) * gm%db_tanphi
                sinthc = tanthc / sqrt(1.0 + tanthc**2)
                vcr = 0.4 / gm%db_d50v &
                      * sqrt(p%gg * sinthc / tk_ab * (cc + (1.0 - cc) / (gm%sgrav + 1.0))) &
                      * ((gm%db_cstar / cc)**(1.0/3.0) - 1.0) * hm**1.5
                if (vcr > 0.0) then
                  fac = 1.0 - s%vv(i,j) / (tk_p * vcr)
                  if (fac > 0.0) then
                    fx = gm%db_deltd * fac**4 * (cinf - cc) &
                         * s%vv(i,j) * hm / gm%db_d50v * dtw
                  end if
                end if
              end if
            end if
          else
            ! 静止セルは E-D なし(レート ∝ q_T)。停止判定用の勾配は地形勾配
            tanth = slope8(gm, g, s, i, j)
            cinf = ceq_egashira(gm, tanth)
            if (immd) cinf = ceq_immature(cinf)
            fx = 0.0
          end if
        else
          ! 高橋型: 平衡濃度 C∞(θ) への緩和(最急勾配 = D∞ の slope8。時刻 n の z)
          tanth = slope8(gm, g, s, i, j)
          cinf = ceq_debris(gm, tanth)
          if (cc < cinf) then
            ! 侵食(C* − C∞ ≥ 0.1C* が上限 0.9C* により保証される)
            fx = gm%db_cstar * gm%db_delte * (cinf - cc) / (gm%db_cstar - cinf) &
                 * s%vv(i,j) * dtw
            ! 可動層クランプ(河床側は ×morfac・poroi で減るため換算して制限)
            fx = min(fx, fxcap)
          else
            ! 堆積(C*・δd・(C∞−C)/C* = δd・(C∞−C))
            fx = gm%db_deltd * (cinf - cc) * s%vv(i,j) * dtw
          end if
        end if
        ! 停止条件(低速凝集): 低速かつ過飽和なら平衡までの超過分を
        ! レート db_wstop(河床深さ)で河床へ(f_dbstop=1)
        if (gm%f_dbstop == 1) then
          if (s%vv(i,j) < gm%db_vstop .and. cc > cinf) then
            ! 平衡濃度に対応する浮遊量 hs_eq = C∞・h/(1−C∞)
            hseq = cinf * s%h(i,j) / (1.0 - cinf)
            fx = fx - min(max(s%hs(i,j) - hseq, 0.0), &
                          gm%db_wstop * gm%db_cstar * dtw)
          end if
        end if
        if (fx < 0.0) fx = max(fx, -max(s%hs(i,j), 0.0))    ! 堆積は浮遊量まで
        ! 土石流による岩盤侵食の裸岩の低下速度(§89.18): 濃い混合体が流れているセルだけ。
        ! 時刻 n の近傍の z から流向の河床勾配を求める(f_dbed = 2 と同じ slope_flow)
        if (rkd) then
          if (cc >= gm%db_cmin .and. s%vv(i,j) > 0.0 .and. s%vv(i,j) >= gm%db_vstop) then
            fr = 1.0
            if (gm%rk%map) fr = gm%rk%fr(i,j)
            if (fr > 0.0) then
              tanf = slope_flow(g, s, i, j)
              if (tanf > 0.0) then
                ! 有効重力は運動方程式(correct_ge)と同じ g cos²θ = g/(1 + |∇z|²)。θ は地盤の
                ! 傾斜角で流向によらない(流向の勾配 θ_f で求めると、斜面を斜めに流れるセルで
                ! g_e を大きく見積もる。§91)
                ge = p%gg
                if (gcorr) then
                  gzx = zdiff_minmod(g, s, i, j, 1, 0) / g%dx
                  gzy = zdiff_minmod(g, s, i, j, 0, 1) / g%dy
                  ge = p%gg / (1.0 + gzx**2 + gzy**2)
                end if
                taud = rk_rhow * (1.0 + gm%sgrav * cc) * ge * hm * tanf
                if (taud > gm%rk%taucdb) then
                  gm%rk%edb(i,j) = fr * gm%rk%kdb * (taud / gm%rk%taucdb - 1.0)**gm%rk%mdb
                end if
              end if
            end if
          end if
        end if
      end if
      gm%dbr%fx(i,j) = fx
    end do
  end do
  !$omp end parallel do

  ! --- 混合粒径との併用(§139): 交換量 fx の組成を、適用の前(s%sd・s%hs が時刻 n のまま)に、粒径階ごとの
  !     土砂柱 s%hsk と交換層・下層の間で出し入れする(パス 2 の命令列は変えない。判定は namelist 由来で
  !     全ランク同一) ---
  if (gm%f_bedmix > 0) then
    if (gm%f_dbsel > 0) then
      ! 侵食を動ける粒径階に限る(§143): 型の区分に使う流動面の勾配を、侵食するセルだけ作業面に入れてから
      ! (パス 1 の高橋・中川の式と同じ slope_flow_surf。近傍の h・hs・z は時刻 n のまま)、写しの手続きを呼ぶ。
      ! 侵食量 fx はそこで書き換わり、パス 2 はその値を適用する
      !$omp parallel do schedule(static) private(i, j) &
      !$omp   default(none) shared(dcp, g, gm, s)
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          gm%dbr%tsel(i,j) = 0.0
          if (gm%dbr%fx(i,j) > 0.0) gm%dbr%tsel(i,j) = slope_flow_surf(g, s, i, j)
        end do
      end do
      !$omp end parallel do
      call debris_exchange_bmix_sel(gm, p, g, s)
    else
      call debris_exchange_bmix(gm, g, s)
    end if
  end if

  ! --- パス2: 適用(書き込みは自セルに閉じる) ---
  area = g%dx * g%dy
  bdm = 0.0
  wret = (gm%f_dbwet == 3 .and. s%gw_active)   ! 保持水の授受(§28.17)
  mom = (gm%f_dbmom == 1)                      ! 加わる質量の運動量(§129)
  !$omp parallel do schedule(static) private(i, j, fx, dzb, dzc, cap, fxg, dhw, fwh, bd, vd, wd, wdf, m0) &
  !$omp   reduction(max: bdm) &
  !$omp   default(none) shared(dcp, g, gm, mom, s, gva, wret, p, dtw, rkd, area)
  do j = dcp%js, dcp%je
    vd = 0.0_real64
    wd = 0.0_real64
    do i = g%wx(1,j), g%wx(2,j)
      fx = gm%dbr%fx(i,j)
      ! 交換の前の流動体の質量(f_dbmom = 1 のときだけ。水の厚さに換算した h + (1 + s) hs)
      if (mom) m0 = s%h(i,j) + (1.0 + gm%sgrav) * max(s%hs(i,j), 0.0)
      if (fx /= 0.0) then
        s%hs(i,j) = s%hs(i,j) + fx
        ! 共動更新(z と sd が同じ Δz で動く → 帯水層底 (z - sd) は不変)。dzb は空隙の柱
        ! あたりの厚さ、dzc はセル平均の厚さ(家屋の空隙率のセルは dzb·gv。§148.4。土層 sd と
        ! 地下水の容量はセル平均)
        dzb = -fx * gm%morfac * gm%poroi
        dzc = dzb
        if (gva) dzc = dzb * s%gv(i,j)
        s%z(i,j) = s%z(i,j) + dzc
        s%sd(i,j) = s%sd(i,j) + dzc
        ! 間隙水の連行(f_dbwet=1。高橋・中川・山敷1991 式(5)の源泉 i{c*+(1−c*)s_b} の水側。原式は
        ! s_b を侵食だけに使い堆積を飽和(1)とするが、河床の飽和度をいつも s_b とみなして堆積にも掛ける(独自)。
        ! gwflow 併用は init で排除済み。地表水 h と同じ空隙の柱の dzb で数える = 家屋の空隙率の
        ! セルでも、出入りする水の体積は河床の変化 dzc の間隙の水と同じ。§148.4):
        !   侵食(Δz<0): λ・s_b・|Δz| の間隙水を地表水 h へ放出(飽和床)
        !   堆積(Δz>0): 同量を埋没(地表水の範囲で。不足分は不飽和堆積。堆積と侵食の往復で水が消えない)
        if (gm%f_dbwet == 1) then
          dhw = -gm%db_lamsb * dzb
          if (sect_cell(s, i, j)) then
            ! 断面形 σ のセルは体積(矩形換算水深)で出し入れする(§26.2)
            if (dhw < 0.0) dhw = max(dhw, -max(sect_vh(s, i, j, s%h(i,j)), 0.0))
            call sect_add_vh(s, i, j, dhw)
          else
            if (dhw < 0.0) dhw = max(dhw, -max(s%h(i,j), 0.0))
            s%h(i,j) = s%h(i,j) + dhw
          end if
        end if
        ! gwflow 併用の間隙水(f_dbwet=2。developer.md §28.7):
        !   堆積(Δz>0): 増えた層の容量 sy0・Δz を、その場の地表水で直ちに満たす
        !     (流れの下に積もった土砂は飽和する。空き容量・地表水でクランプ)
        !   侵食(Δz<0): 削られた層の間隙水 sy0・|Δz| を地下貯留から地表へ戻す
        !     (地下貯留は上から満たされる = 削られるのは濡れた上部から。hg で
        !      クランプ)。堆積と侵食が入れ替わっても往復で水を汲み上げない
        !     (容量超過だけを戻す規則だと、不飽和の層で堆積のたびに地表水が
        !      地下へ移るだけの片方向の汲み上げになる)。水の総量は保存
        !   dhw は地下の水深(層の平面)。地表側は河道幅セルで河道の平面に
        !   載るので gw_to_h 倍で出し入れする(体積を保つ換算。§26.1)
        ! 保持水の授受(f_dbwet = 3。§28.17): 排水可能分(下の f_dbwet = 2 の授受)より先に、
        ! 土と一緒に動く保持水 w_r·Δz を地表水と授受する(堆積は地表水 → hg の順に取り、
        ! 取れなかった分は行の台帳に数える。侵食は地表水へ戻す)
        if (wret) then
          call retain_exchange(gm, s, i, j, dzc, wdf)
          if (wdf > 0.0) wd = wd + real(wdf, real64)
        end if
        if (gm%f_dbwet >= 2 .and. s%gw_active) then
          fwh = gw_to_h(s, i, j)
          if (dzc > 0.0) then
            cap = s%sd(i,j) * g%sy0
            if (sect_cell(s, i, j)) then
              ! 断面形 σ のセルは地表の体積(矩形換算水深)までしか埋められない(§26.2)
              dhw = min(max(cap - s%hg(i,j), 0.0), g%sy0 * dzc, &
                        max(sect_vh(s, i, j, s%h(i,j)), 0.0) / fwh)
            else
              dhw = min(max(cap - s%hg(i,j), 0.0), g%sy0 * dzc, max(s%h(i,j), 0.0) / fwh)
            end if
          else
            dhw = -min(-g%sy0 * dzc, max(s%hg(i,j), 0.0))
          end if
          if (sect_cell(s, i, j)) then
            call sect_add_vh(s, i, j, -dhw * fwh)       ! σ は体積で(§26.2)
          else
            s%h(i,j) = s%h(i,j) - dhw * fwh
          end if
          s%hg(i,j) = s%hg(i,j) + dhw
        end if
        ! 浸食で地下水容量が現在の貯留を下回ったら、超過分を地表水へ渡す
        ! (calc_suspend と同じ整合。反対称適用)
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
      end if
      ! 侵食・連行で加わった質量の相対的な増加率 ṁ/m(f_dbmom = 1。§129)。加わった質量は、固体 (1 + s) fx と、
      ! 一緒に地表へ出た間隙水(f_dbwet = 1〜3 の授受の正味)で、交換の前後の質量の差で数える。次のステップの
      ! 運動方程式が、辺の両セルの平均を半陰の抵抗に足す(静止していた質量を流速まで加速する分の減速
      ! −u ṁ/m。u ← u m/(m + Δm) に当たる)。堆積(fx < 0)は流速を変えない(運動量を持って出ていく)
      if (mom) then
        s%dbmr(i,j) = 0.0
        if (fx > 0.0) then
          s%dbmr(i,j) = max(s%h(i,j) + (1.0 + gm%sgrav) * max(s%hs(i,j), 0.0) - m0, 0.0) &
                        / (max(m0, p%dd) * dtw)
        end if
      end if
      ! 土石流による岩盤侵食(§89.18): E-D の適用後の自セルの sd で被覆を厳密に積分し、
      ! 生成物を 1:1 で可動層へ(z は不変。地下水の容量は増えるだけ)
      if (rkd) then
        if (gm%rk%edb(i,j) > 0.0) then
          bd = rock_cover_inc(gm%rk%edb(i,j) * dtw, s%sd(i,j), gm%rk%hstar, gm%rk%hsinv)
          s%sd(i,j) = s%sd(i,j) + bd
          s%ri(i,j) = s%ri(i,j) + bd
          vd = vd + real(bd, real64)
          bdm = max(bdm, bd * gm%rk%hsinv)
        end if
      end if
    end do
    if (rkd) gm%rk%vdrow(j) = gm%rk%vdrow(j) + vd * real(area, real64)
    if (wret) gm%dbr%wdrow(j) = gm%dbr%wdrow(j) + wd * real(area, real64)
  end do
  !$omp end parallel do
  if (rkd) gm%rk%bdmax = max(gm%rk%bdmax, bdm)

  ! --- 混合粒径との併用(§139): 流動化する土層の組成を粒径階ごとの土砂柱へ(slide_pass2 の前 = s%sd が
  !     流動化の前のまま)。組成のハロの同期もここで行う(f_slide によらず呼ぶ。中で collective) ---
  if (gm%f_bedmix > 0) call debris_slide_bmix(gm, g, s)

  ! --- 斜面安定のパス2: Fs < 1 のセルの土層を全層流動化 ---
  if (gm%f_slide == 1) call slide_pass2(gm, g, s)   ! 2(判定のみ)は流動化しない

end subroutine


!----------------------------------------------------------------------
! 無限長斜面安定の評価(パス1)
!   Fs = (c' + (γt・sd − γw・hw)・cos²θ・tanφs) / (γt・sd・sinθ・cosθ)
!   (有効応力のクーロン則。斜面平行浸透の間隙水圧 u = γw・hw・cos²θ。
!    導出式で経験定数なし — debris_plan.md §2.5)
!   hw = 飽和厚 = min(hg/sy0, sd)(gwflow 有効時。無効なら 0 = 静的判定)。
!   近似(文書化): セル独立の無限長斜面(側方支持なし)、浅層崩壊限定、
!   γt は湿潤・飽和一律。tanθ ≈ 0 は駆動なし = 判定対象外。
!   γw = 1000・g(淡水の単位体積重量)
!   選択子(developer.md §28.19。どれも既定は上の式のまま):
!     slide_dmax > 0   : 上から d = min(sd, slide_dmax) だけを判定する。式の sd を d に、hw を
!                        hw_d = max(0, hw − (sd − d)) に替える(飽和帯は土層の底から積もる)
!     f_slide_seep = 1 : 駆動に浸透力を全水頭の勾配 J で入れる。土粒子の骨格に働く力を、水中重量と
!                        浸透力(単位体積あたり γw × 動水勾配。斜面に沿う向きとみなす)で書くと
!                          Fs = [c' + (γt・d − γw・hw)・cos²θ・tanφs]
!                               / [cos²θ・{(γt・d − γw・hw)・tanθ + γw・hw・J}]
!                        J は全水頭 H = (z − sd) + hw + κ・(h + hs)(h + hs は地表の流動深、κ は地表の
!                        水と飽和帯のつながり。土層が地表まで飽和したセルは 1。slide_head)の最急降下
!                        勾配(水平距離あたり。地形の tanθ と同じ D∞ の演算)。土層厚と飽和厚が一様な斜面では J = tanθ で
!                        上の式に一致し、静水の下では J = 0 で Fs = tanφs/tanθ(c' = 0)になる。
!                        標準的な無限長斜面の有効応力と浸透力のつり合いを独自に整理した形
!     f_slide_wet = 1  : Fs < 1 でも、間隙水圧なし(hw = 0)で Fs < 1 のセルは流動化しない
!                        (段差など幾何的に不安定な所は安息角崩落 f_repose の担当)
!     f_slide_noflow = 1: 濃い混合体(hs/(h + hs) >= db_cmin)が載り、載っている土砂を堆積に直した厚さ
!                        hs/C* が判定する厚さ d の sl_film(= 0.5)倍以上のセルは判定しない(河床と流れの
!                        交換は侵食堆積式の担当)。薄い膜が残るだけのセルは判定するので、膜が下の不安定な
!                        層の判定を止め続けない(§28.24・§136。比で切るのは独自の整理)。f_slide を使う
!                        計算の既定
!----------------------------------------------------------------------
subroutine slide_pass1(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: tanth, cos2, w, hw, u, fs
  real :: dj, fs0
  real :: fsmin_loc
  integer :: ngeo, nflow
  logical :: dofs, seep
  real, parameter :: rhow = 1000.0          ! 水の密度 (kg/m3。淡水)

  ! 全水頭の面(f_slide_seep = 1。帯とハロの全セル。ハロの h・hg は calc_debris の冒頭で最新)
  seep = (gm%f_slide_seep == 1)
  if (seep) call slide_head(gm, g, s)

  ! Fs 分布出力(f_out_fs。§28.9)。評価のたびに自セルへ書く。
  ! 未評価セル(無効・海・岩盤・勾配なし)は -1(番兵)へ戻す
  dofs = allocated(s%fs)
  fsmin_loc = huge(1.0)
  ngeo = 0
  nflow = 0
  !$omp parallel do schedule(static) private(i, j, tanth, cos2, w, hw, u, fs, dj, fs0) &
  !$omp reduction(min: fsmin_loc) reduction(+: ngeo, nflow) &
  !$omp   default(none) shared(dcp, g, gm, dofs, s, p, seep)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%dbr%sld(i,j) = .false.
      if (dofs) s%fs(i,j) = -1.0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%sd(i,j) <= 0.0) cycle
      if (gm%f_slide_noflow == 1) then
        ! 濃い混合体が載るセルは判定しない
        if (s%hs(i,j) > 0.0) then
          if (s%hs(i,j) >= gm%db_cmin * (max(s%h(i,j), 0.0) + s%hs(i,j))) then
            ! 載っている土砂(堆積に直した厚さ hs/C*)が、判定する厚さの sl_film 倍以上のときに限る
            dj = s%sd(i,j)
            if (gm%sl_dmax > 0.0) dj = min(dj, gm%sl_dmax)
            if (s%hs(i,j) * gm%poroi >= sl_film * dj) then
              nflow = nflow + 1
              cycle
            end if
          end if
        end if
      end if
      tanth = slope8(gm, g, s, i, j)
      if (tanth <= 1.0e-6) cycle              ! 駆動なし(Fs=∞ 扱い)
      cos2 = 1.0 / (1.0 + tanth**2)
      dj = s%sd(i,j)                          ! 判定する厚さ(slide_dmax > 0 なら上から d)
      if (gm%sl_dmax > 0.0) dj = min(dj, gm%sl_dmax)
      w = gm%sl_gamma * dj                    ! 単位面積の土塊重量 (N/m2)
      hw = 0.0
      if (s%gw_active .and. g%sy0 > 0.0) hw = min(s%hg(i,j) / g%sy0, s%sd(i,j))
      if (gm%sl_dmax > 0.0) hw = max(0.0, hw - (s%sd(i,j) - dj))
      u = rhow * p%gg * hw                    ! γw・hw(cos²θ は下で共通に乗算)
      if (seep) then
        ! 浸透力を全水頭の勾配 J で(分母は w > u >= 0・tanθ > 0 なので正)
        fs = (gm%sl_c + (w - u) * cos2 * gm%sl_tanphi) &
             / (((w - u) * tanth + u * steep8(gm, g, gm%dbr%hd, i, j)) * cos2)
      else
        fs = (gm%sl_c + (w - u) * cos2 * gm%sl_tanphi) / (w * tanth * cos2)
      end if
      if (dofs) then
        s%fs(i,j) = fs
        if (s%fsmin(i,j) < 0.0 .or. fs < s%fsmin(i,j)) s%fsmin(i,j) = fs
      end if
      if (fs < fsmin_loc) fsmin_loc = fs
      if (fs < 1.0) then
        if (gm%f_slide_wet == 1) then
          ! 間隙水圧なしの安全率(u = 0)。これも 1 未満なら幾何的な不安定で、流動化しない
          fs0 = (gm%sl_c + w * cos2 * gm%sl_tanphi) / (w * tanth * cos2)
          if (fs0 < 1.0) then
            ngeo = ngeo + 1
          else
            gm%dbr%sld(i,j) = .true.
          end if
        else
          gm%dbr%sld(i,j) = .true.
        end if
      end if
    end do
  end do
  !$omp end parallel do
  if (fsmin_loc < gm%dbr%fsmin) gm%dbr%fsmin = fsmin_loc
  gm%dbr%nslgeo = gm%dbr%nslgeo + ngeo
  gm%dbr%nslflow = gm%dbr%nslflow + nflow
end subroutine


!----------------------------------------------------------------------
! 斜面安定判定の全水頭の面(f_slide_seep = 1。developer.md §28.19)
!   H = (z − sd) + hw + κ・(h + hs)。h + hs は地表の流動深(水と流動中の土砂。流動面 z + h + hs は
!   f_dbed = 3 の勾配と同じ読み方)。流動中の土砂が載ったセルも、間隙を満たす水の水面は流動面にある。
!   水深 h だけで読むと、流動化したセルの水頭が hs だけ下がり、隣のセルとの間に水頭の段ができて
!   流動化が連鎖する(§28.21)。
!   κ は地表の水と飽和帯のつながり(0〜1)で、地下貯留 hg が容量 sy0・sd の (1 − gw_wfull) 倍から
!   容量までの間で 0 から 1 へ連続に変わる(独自の正則化。§28.20)。土層のないセル(容量 0)は
!   κ = 1(H = z + h + hs)。
!   側方地下水は「容量に届いたセルだけ h を足す」と 2 値で読む。同じ読み方をここで使うと、水没した
!   セルの貯留が 1 回の側方流ぶん(容量の 1e-7〜1e-6 倍の桁)欠けるたびに水頭が水深 h だけ下がり、
!   隣のセルとの間に h の段差ができる(J = h/Δx。静水の下の斜面が Fs < 1 になる)。連続な κ では、
!   同じ欠けが水頭を h × (欠け/幅) しか変えない。
!   確保した範囲(帯とハロ)の全セルで作る(無効なセルの値は steep8 が読まない)
!----------------------------------------------------------------------
subroutine slide_head(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j
  real :: hw, cap, conn

  !$omp parallel do schedule(static) private(i, j, hw, cap, conn) &
  !$omp   default(none) shared(dcp, s, g, gm)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      hw = 0.0
      if (s%gw_active .and. g%sy0 > 0.0) hw = min(s%hg(i,j) / g%sy0, s%sd(i,j))
      ! 地表水とのつながり κ(容量の不足が幅 gw_wfull・cap の中で 0 → 1。容量に届けば 1。
      ! gw_full と同じく、土層のないセルは 1、地下水計算なしは 0)
      conn = 0.0
      if (s%gw_active) then
        cap = s%sd(i,j) * g%sy0
        conn = 1.0
        if (cap > 0.0) conn = min(1.0, max(0.0, 1.0 - (cap - s%hg(i,j)) / (gw_wfull * cap)))
      end if
      gm%dbr%hd(i,j) = (s%z(i,j) - s%sd(i,j)) + hw + conn * (max(s%h(i,j), 0.0) + max(s%hs(i,j), 0.0))
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 斜面崩壊セルの全層流動化(パス2。書き込みは自セルに閉じる)
!   転換は release_debris と同じ台帳整合の fluidize。slide_dmax > 0 なら上から
!   d = min(sd, slide_dmax) だけを流動化し、残った土層の容量を超える地下貯留を地表へ出す(§28.19)
!----------------------------------------------------------------------
subroutine slide_pass2(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: dd, cap, fxg, wdf
  logical :: gva

  ! 家屋の空隙率(fn_gv。§148.4): 流動化する土層はセル平均の厚さ dd(家屋の下も含む)。その固体と
  ! 間隙水を、空隙の柱の hs・h へ 1/gv 倍で入れる(体積を保つ)
  gva = g%gv_active
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (.not. gm%dbr%sld(i,j)) cycle
      dd = s%sd(i,j)
      if (dd <= 0.0) cycle
      if (gm%sl_dmax > 0.0 .and. gm%sl_dmax < dd) then
        dd = gm%sl_dmax                        ! 上から slide_dmax だけ(残りは次の評価で判定)
        s%sd(i,j) = s%sd(i,j) - dd
      else
        s%sd(i,j) = 0.0                        ! 岩盤露出(堆積で再生すれば再判定)
      end if
      if (gva) then
        s%hs(i,j) = s%hs(i,j) + dd / (gm%poroi * s%gv(i,j))   ! 空隙の柱へ(§148.4)
      else
        s%hs(i,j) = s%hs(i,j) + dd / gm%poroi   ! 固体分 (1−λ)・D
      end if
      s%z(i,j) = s%z(i,j) - dd
      gm%dbr%nslide = gm%dbr%nslide + 1
      ! 保持水 w_r・D も土と一緒に流動体へ(f_dbwet = 3。§28.17。飽和した土層なら下の hg と
      ! 合わせて λ・D の水が出て、混合体の濃度は C* になる)
      if (gm%f_dbwet == 3 .and. s%gw_active) call retain_exchange(gm, s, i, j, -dd, wdf)
      if (s%gw_active) then
        ! 残った土層の容量を超える帯水を地表へ(全層なら容量 0 = 全量。容量超過引き渡し)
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
      else
        if (sect_cell(s, i, j)) then
          if (gva) then
            call sect_add_vh(s, i, j, (1.0 - 1.0 / gm%poroi) * gm%db_relsat * dd / s%gv(i,j))   ! 空隙の柱へ(§148.4)
          else
            call sect_add_vh(s, i, j, (1.0 - 1.0 / gm%poroi) * gm%db_relsat * dd)   ! σ は体積で(§26.2)
          end if
        else
          if (gva) then
            s%h(i,j) = s%h(i,j) + (1.0 - 1.0 / gm%poroi) * gm%db_relsat * dd / s%gv(i,j)   ! 空隙の柱へ(§148.4)
          else
            s%h(i,j) = s%h(i,j) + (1.0 - 1.0 / gm%poroi) * gm%db_relsat * dd
          end if
        end if
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 瞬時流動化(f_release)の発火判定と適用
!   発火は時刻交差(前回の geomorph 呼び出し時刻 < db_reltime ≤ 現時刻)で
!   1回だけ。呼び出しは it の絶対格子(idt_geomorph の倍数)上にあるため、
!   リスタート後も交差判定だけで再発火しない(新規保存状態なし)。
!   最初の呼び出し(it−idt ≤ 0 = それ以前に呼び出しなし)は t0 以前の
!   指定も拾う。判定材料は全ランク同一(collective 安全)。
!   転換(台帳整合の fluidize。debris_plan.md §2.5):
!     hs += (1−λ)・D、z −= D、sd −= D(固体台帳 Δhs = −(1−λ)Δz が構造的に閉合)
!     水: gw_active なら容量超過引き渡し(間隙水は hg から出る)、
!         無効なら h += λ・relsat・D(シナリオ的な間隙水付与)
!----------------------------------------------------------------------
module subroutine release_debris(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: tprev, dd, fx, cap, fxg, wdf
  logical :: gva

  if (.not. allocated(gm%dbr%rel)) return          ! この run で発火済み
  if (gm%db_reltime > s%t) return
  if (s%it - gm%idt_geomorph > 0) then
    tprev = p%t0 + p%dt * (s%it - gm%idt_geomorph)
    if (gm%db_reltime <= tprev) return          ! 前回呼び出し以前に発火済み
  end if

  ! --- 混合粒径との併用(§139): 流動化する崩壊深の組成を粒径階ごとの土砂柱へ(適用の前 = s%sd が
  !     流動化の前のまま。発火の判定は全ランク同一なので、中のハロ交換は collective 安全) ---
  if (gm%f_bedmix > 0) call debris_release_bmix(gm, g, s)

  ! --- 発火: 帯内の崩壊深 > 0 のセルを流動化する(セル局所)。家屋の空隙率(fn_gv。§148.4)の
  !     セルは、セル平均の崩壊深 D の固体と間隙水を、空隙の柱の hs・h へ 1/gv 倍で入れる
  !     (体積を保つ) ---
  gva = g%gv_active
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dd = gm%dbr%rel(i,j)
      if (dd <= 0.0) cycle
      if (dd > s%sd(i,j)) then
        dd = s%sd(i,j)                          ! 可動層クランプ(dispose で報告)
        gm%dbr%nrelclip = gm%dbr%nrelclip + 1
        if (dd <= 0.0) cycle
      end if
      fx = dd / gm%poroi                        ! 固体分 (1−λ)・D
      if (gva) fx = fx / s%gv(i,j)              ! 空隙の柱へ(§148.4)
      s%hs(i,j) = s%hs(i,j) + fx
      s%z(i,j) = s%z(i,j) - dd
      s%sd(i,j) = s%sd(i,j) - dd
      ! 保持水 w_r・D も土と一緒に流動体へ(f_dbwet = 3。§28.17)
      if (gm%f_dbwet == 3 .and. s%gw_active) call retain_exchange(gm, s, i, j, -dd, wdf)
      if (s%gw_active) then
        ! 間隙水は地下水から出る(容量超過引き渡し。suspend と同じ整合)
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
      else
        ! gwflow 無効: 飽和度 relsat の間隙水をシナリオ的に付与(家屋の空隙率のセルは空隙の柱へ
        ! 1/gv 倍。§148.4)
        if (sect_cell(s, i, j)) then
          if (gva) then
            call sect_add_vh(s, i, j, (1.0 - 1.0 / gm%poroi) * gm%db_relsat * dd / s%gv(i,j))
          else
            call sect_add_vh(s, i, j, (1.0 - 1.0 / gm%poroi) * gm%db_relsat * dd)   ! σ は体積で(§26.2)
          end if
        else
          if (gva) then
            s%h(i,j) = s%h(i,j) + (1.0 - 1.0 / gm%poroi) * gm%db_relsat * dd / s%gv(i,j)
          else
            s%h(i,j) = s%h(i,j) + (1.0 - 1.0 / gm%poroi) * gm%db_relsat * dd
          end if
        end if
      end if
    end do
  end do

  deallocate(gm%dbr%rel)                           ! 発火は1回だけ
end subroutine


!----------------------------------------------------------------------
! 最急勾配 tanθ(D∞。Tarboton 1997。下限 0。領域外・海近傍は対象外)
!   自セルと、軸方向の近傍 1 つ・それに隣り合う斜めの近傍 1 つで作る 8 つの三角形の面
!   ごとに、面内の下り向きの最大勾配を求め、その最大を返す(Tarboton, D. G. (1997): A new
!   method for the determination of flow directions and upslope areas in grid digital
!   elevation models. Water Resour. Res., 33(2), 309–319。面の勾配 s1・s2 の向き
!   r = atan(s2/s1) を面の角の範囲 [0, atan(d2/d1)] に制限する同論文の式。向きの判定は
!   atan2 を使わない同値な比較にした(平らな面の atan2(0, 0) は規格で定まらない)。範囲の
!   外では 2 辺の向きの勾配の大きい方をとる(どちらも負のときの選び方だけが同論文と異なり、
!   下限 0 の結果は同じ)。Δx ≠ Δy では d1・d2 を面の向きの格子間隔にした)。平面では
!   最急勾配の向きによらず厳密で、8 方向の勾配の最大(2026-11-04 までの方式)は、最急
!   勾配の向きが 8 方向の間にあると最大 cos 22.5° = 0.924 倍に小さく出た(developer.md §92)。
!   近傍の扱いは従来どおり: 領域外(x = 0)・海は対象外。開いた辺(格子枠の辺のうち不透過で
!   ない面。自由流出・長波放射・区間流入など)の外の近傍だけは、その位置の標高を辺の法線
!   方向に内側の 2 セルから線形外挿して補う(z_外 = 2 z_a − z_b。a は辺の法線方向に枠内へ
!   寄せたセル、b はその一つ内側。角の外は両方向に寄せる)。内側が 1 セルしかなければ
!   z_a のまま(勾配 0 で延長)、a が領域外・海なら対象外(developer.md §28.15。自セルの
!   反対側の近傍で外挿しないのは、斜めの向きで谷壁・堤の上り勾配が外向きの急な下りに
!   化けるため)。面の片方の近傍が対象外なら、残る近傍への勾配だけを候補にする(面の勾配は
!   面の 2 辺の向きの勾配以上なので、結果は常に 8 方向の勾配の最大以上)
!----------------------------------------------------------------------
pure function slope8(gm, g, s, i, j) result(tanth)
  type(t_geomorph), intent(in) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real :: tanth
  tanth = steep8(gm, g, s%z, i, j)
end function


!----------------------------------------------------------------------
! セル中心の面 a の最急降下勾配(D∞。slope8 の本体。a は帯確保の面 = 標高 s%z や、
! 斜面安定判定の全水頭。近傍の扱いと面の式は slope8 のヘッダ)
!----------------------------------------------------------------------
pure function steep8(gm, g, a, i, j) result(tanth)
  type(t_geomorph), intent(in) :: gm
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: a(dcp%ish:, dcp%jsh:)
  integer, intent(in) :: i, j
  real :: tanth
  ! 面 = (軸方向の近傍 k1, 斜めの近傍 k2)。k は din/djn の番号(1:(−1,−1) 2:(0,−1) 3:(1,−1)
  ! 4:(−1,0) 5:(1,0) 6:(−1,1) 7:(0,1) 8:(1,1))
  integer, parameter :: fk1(1:8) = [5, 5, 4, 4, 7, 7, 2, 2]
  integer, parameter :: fk2(1:8) = [8, 3, 6, 1, 8, 6, 3, 1]
  integer :: k, f, in, jn, ia, ja, ib, jb, k1, k2
  real :: zn(1:8), s1, s2, d1, d2, dd, sl
  logical :: ok(1:8)

  ! 8 近傍の標高(対象外は ok = .false.)
  do k = 1, 8
    ok(k) = .false.
    zn(k) = 0.0
    in = i + din(k)
    jn = j + djn(k)
    if (g%x(in,jn) > 0) then
      if (g%sw(in,jn) > 0) cycle
      zn(k) = a(in,jn)
      ok(k) = .true.
    else
      if (.not. bcs%have_open_bc) cycle
      if (.not. bc_open_face(in, jn)) cycle
      ia = min(max(in, 1), g%nx)
      ja = min(max(jn, 1), g%ny)
      if (g%x(ia,ja) <= 0) cycle
      if (g%sw(ia,ja) > 0) cycle
      zn(k) = a(ia,ja)
      ib = 2 * ia - in
      jb = 2 * ja - jn
      if (g%x(ib,jb) > 0) then
        if (g%sw(ib,jb) <= 0) zn(k) = 2.0 * a(ia,ja) - a(ib,jb)
      end if
      ok(k) = .true.
    end if
  end do

  tanth = 0.0
  do f = 1, 8
    k1 = fk1(f)
    k2 = fk2(f)
    if (din(k1) /= 0) then
      d1 = g%dx
      d2 = g%dy
    else
      d1 = g%dy
      d2 = g%dx
    end if
    dd = gm%dbr%dist8(k2)
    if (ok(k1) .and. ok(k2)) then
      ! 面の下り勾配のベクトル (s1, s2)(s1 は軸方向、s2 はそれに直交する向き)。向きが面の
      ! 角(0 〜 atan(d2/d1))の内なら面の勾配の大きさ、外なら面の 2 辺の向きの勾配の大きい方
      s1 = (a(i,j) - zn(k1)) / d1
      s2 = (zn(k1) - zn(k2)) / d2
      if (s2 >= 0.0 .and. s2 * d1 <= s1 * d2) then
        sl = sqrt(s1**2 + s2**2)
      else
        sl = max(s1, (a(i,j) - zn(k2)) / dd)
      end if
    else if (ok(k1)) then
      sl = (a(i,j) - zn(k1)) / d1
    else if (ok(k2)) then
      sl = (a(i,j) - zn(k2)) / dd
    else
      cycle
    end if
    if (sl > tanth) tanth = sl
  end do
end function


!----------------------------------------------------------------------
! 流向の河床勾配 tanθ(Morpho2DH 式(6): sinθ = (u sinθx + v sinθy)/|V|)
!   θx, θy は時刻 n の z の、流向の下流側の片側差分(drop_axis。下流側の
!   近傍が領域外・海なら上流側、どちらもなければ勾配 0)。中央差分は
!   2 セル周期の凹凸を見ず、凸部で浅い土石流の侵食が凸部を残して段差を
!   育てた(developer.md §89.23・§89.24)。流向が上り勾配なら負を返す
!   (江頭・芦田式の堆積側)。|V| = 0 は呼び出し側で除外済み
!----------------------------------------------------------------------
pure function slope_flow(g, s, i, j) result(tanth)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real :: tanth
  real :: sinthx, sinthy, sinth
  real, parameter :: smax = 0.999

  ! x 方向(u >= 0 なら東が下流)と y 方向(v >= 0 なら j+1 が下流)の河床勾配角(下り正)
  sinthx = sin(atan(drop_axis(g, s, i, j, 1, 0, g%dx, s%u(i,j) >= 0.0)))
  sinthy = sin(atan(drop_axis(g, s, i, j, 0, 1, g%dy, s%v(i,j) >= 0.0)))

  sinth = (s%u(i,j) * sinthx + s%v(i,j) * sinthy) / s%vv(i,j)
  sinth = max(-smax, min(smax, sinth))
  tanth = sinth / sqrt(1.0 - sinth**2)
end function


!----------------------------------------------------------------------
! slope_flow の 1 軸分: +軸の向きの下り勾配(z の差 / 間隔 dl)。fwd なら +側の
! 近傍(下流)で、なければ −側の近傍で求める(片側差分)。どちらの近傍も
! 領域外・海なら 0。近傍マスク(sw)の読みは x 番兵ガードの内側で
! (.and. は短絡評価が保証されない — §12 の帯確保規則の系。-fcheck np=2 で実検出)
!----------------------------------------------------------------------
pure function drop_axis(g, s, i, j, di, dj, dl, fwd) result(sl)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, di, dj
  real, intent(in) :: dl
  logical, intent(in) :: fwd
  real :: sl
  logical :: okp, okm

  okp = .false.
  if (g%x(i+di,j+dj) > 0) then
    if (g%sw(i+di,j+dj) <= 0) okp = .true.
  end if
  okm = .false.
  if (g%x(i-di,j-dj) > 0) then
    if (g%sw(i-di,j-dj) <= 0) okm = .true.
  end if
  sl = 0.0
  if (okp .and. (fwd .or. .not. okm)) then
    sl = (s%z(i,j) - s%z(i+di,j+dj)) / dl
  else if (okm) then
    sl = (s%z(i-di,j-dj) - s%z(i,j)) / dl
  end if
end function


!----------------------------------------------------------------------
! 流速ベクトル方向の流動面勾配 tanθ(高橋・中川1991 式(26)):
!   tanθ = (u sinθ'x + v sinθ'y) / √(u²cos²θ'x + v²cos²θ'y)
!   θ' は流動面(z + h + hs)の傾斜角で、slope_flow と同じ流向の下流側の
!   片側差分(drop_axis_surf)。中央差分は 2 セル周期の凹凸を見ず、侵食の
!   領域で凹凸を育てた(developer.md §89.27・§89.28)。
!   |V| = 0 は呼び出し側で除外済み
!----------------------------------------------------------------------
pure function slope_flow_surf(g, s, i, j) result(tanth)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real :: tanth
  real :: thx, thy, sx_, cx_, sy_, cy_, den

  ! x 方向(u >= 0 なら東が下流)と y 方向(v >= 0 なら j+1 が下流)の流動面勾配角 θ'(下り正)
  thx = atan(drop_axis_surf(g, s, i, j, 1, 0, g%dx, s%u(i,j) >= 0.0))
  thy = atan(drop_axis_surf(g, s, i, j, 0, 1, g%dy, s%v(i,j) >= 0.0))

  sx_ = sin(thx); cx_ = cos(thx)
  sy_ = sin(thy); cy_ = cos(thy)
  den = sqrt((s%u(i,j) * cx_)**2 + (s%v(i,j) * cy_)**2)
  tanth = 0.0
  if (den > 0.0) tanth = (s%u(i,j) * sx_ + s%v(i,j) * sy_) / den
end function


!----------------------------------------------------------------------
! slope_flow_surf の 1 軸分: drop_axis と同じ近傍の選び方(fwd なら +側 = 下流、
! なければ −側。どちらも領域外・海なら 0)で、流動面 surf の下り勾配を求める。
! 近傍の選び方を変えるときは drop_axis と揃える
!----------------------------------------------------------------------
pure function drop_axis_surf(g, s, i, j, di, dj, dl, fwd) result(sl)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, di, dj
  real, intent(in) :: dl
  logical, intent(in) :: fwd
  real :: sl
  logical :: okp, okm

  okp = .false.
  if (g%x(i+di,j+dj) > 0) then
    if (g%sw(i+di,j+dj) <= 0) okp = .true.
  end if
  okm = .false.
  if (g%x(i-di,j-dj) > 0) then
    if (g%sw(i-di,j-dj) <= 0) okm = .true.
  end if
  sl = 0.0
  if (okp .and. (fwd .or. .not. okm)) then
    sl = (surf(s, i, j) - surf(s, i+di, j+dj)) / dl
  else if (okm) then
    sl = (surf(s, i-di, j-dj) - surf(s, i, j)) / dl
  end if
end function


!----------------------------------------------------------------------
! 流動面標高(z + h + hs。hs の負値はクランプ)
!----------------------------------------------------------------------
pure function surf(s, i, j) result(e)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real :: e
  e = s%z(i,j) + s%h(i,j) + max(s%hs(i,j), 0.0)
end function


!----------------------------------------------------------------------
! 江頭の平衡濃度(平衡勾配式 tanθe = sC/(sC+1)・tanφ の逆関数。
! 石礫型 C∞ 式(高橋・中川1991 式(11)(13)の単一粒径形)と同形 —
! 独立導出の一致。上限 0.9C* は高橋側と共通。f_dbed=2, 3 が共用)
!----------------------------------------------------------------------
pure function ceq_egashira(gm, tanth) result(cinf)
  type(t_geomorph), intent(in) :: gm
  real, intent(in) :: tanth
  real :: cinf
  cinf = 0.0
  if (tanth <= 0.0) return
  if (tanth >= gm%db_tanphi) then
    cinf = db_cfrac * gm%db_cstar
  else
    cinf = min(tanth / (gm%sgrav * (gm%db_tanphi - tanth)), db_cfrac * gm%db_cstar)
  end if
end function


!----------------------------------------------------------------------
! 緩い勾配の掃流状集合流動の平衡濃度(f_dbimm = 1。developer.md §28.18)
!   c_LS∞ = 6.7 c∞²(高橋・中川・山敷1991 京大防災研年報 34 B-2 式(12)。「従来の実験の結果に
!   よれば」)。c_LS∞ が石礫型の平衡濃度 c∞ より小さく計算される領域(c∞ < 1/6.7)だけで使い、
!   それ以外は c∞ のまま返す。引数は石礫型の平衡濃度(f_dbed = 3 は ceq_egashira の値、f_dbed = 1 は
!   ceq_debris の C∞d。どちらも上限 0.9C* つき)
!----------------------------------------------------------------------
pure function ceq_immature(cstn) result(cinf)
  real, intent(in) :: cstn
  real :: cinf
  cinf = cstn
  if (db_immat * cstn < 1.0) cinf = db_immat * cstn**2
end function


!----------------------------------------------------------------------
! 河床が不飽和か(f_dbunsat = 1 のときの侵食式の切り替え。developer.md §28.18)
!   地下水計算あり: 地下貯留 hg が容量 sy0・sd に届いていなければ不飽和(飽和帯は土層の底から
!     積もると読む。f_slide・側方流と同じ。容量に対する不足が gw_wfull 倍以内なら届いたとみなす。
!     gw_full)
!   地下水計算なし: db_satbed < 1 なら全域が不飽和(新砂防 44(3) は洞谷の計算で、勾配 21° 以上の
!     区間の飽和度を s_b = 0.8、それ以下を 1.0 とする。2 つの式の見出しは「堆積層が不飽和である場合」
!     「堆積層が飽和である場合」)
!   f_dbunsat = 0 なら常に .false.(従来どおり飽和床の式だけ)
!----------------------------------------------------------------------
pure function bed_unsat(gm, g, s, i, j) result(unsat)
  type(t_geomorph), intent(in) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  logical :: unsat
  unsat = .false.
  if (gm%f_dbunsat == 0) return
  if (s%gw_active) then
    unsat = .not. gw_full(g, s, i, j)
  else
    unsat = gm%db_unsat0
  end if
end function


!----------------------------------------------------------------------
! 土層が地表まで飽和しているか(地下貯留 hg が容量 sy0・sd に届いている。地下水計算ありのとき)
!   容量に対する不足が gw_wfull 倍以内なら届いたとみなす(側方の地下水流が 1 回ごとに作る欠けと
!   授受の丸めで、飽和のセルを不飽和と読まない。幅の根拠は gw_wfull の宣言と developer.md §28.20)。
!   土層のないセル(容量 0)は飽和とみなす。地下水計算なしは .false.
!----------------------------------------------------------------------
pure function gw_full(g, s, i, j) result(full)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  logical :: full
  real :: cap
  full = .false.
  if (.not. s%gw_active) return
  cap = s%sd(i,j) * g%sy0
  full = .not. ((cap - s%hg(i,j)) > gw_wfull * cap)
end function


!----------------------------------------------------------------------
! 高橋型の平衡濃度 C∞(f_dbed = 1。石礫型と、それより小さい所の未成熟。式と出典はヘッダ)
!   未成熟の選び方は f_dbimm の ceq_immature と同じ(年報の規則。境の勾配は φ・s で動く)
!----------------------------------------------------------------------
pure function ceq_debris(gm, tanth) result(cinf)
  type(t_geomorph), intent(in) :: gm
  real, intent(in) :: tanth
  real :: cinf
  real :: cmax
  cinf = 0.0
  if (tanth <= db_tan2) return                  ! 掃流域: 堆積側に一本化
  cmax = db_cfrac * gm%db_cstar
  if (tanth >= gm%db_tanphi) then
    cinf = cmax
    return
  end if
  cinf = ceq_immature(min(tanth / (gm%sgrav * (gm%db_tanphi - tanth)), cmax))
end function


!----------------------------------------------------------------------
! 侵食・連行で加わる質量の増加率 s%dbmr(f_dbmom = 1。developer.md §129)
!   確保は帯 + ハロ(辺の両セルを読む。ハロはステップ頭に m_swflow_enc が交換する)。値は calc_debris が
!   毎ステップ書き、次のステップの運動方程式が読むので、リスタートをまたいで同じ結果にするために
!   私有ファイル geomorph_debris.dat に保存する(契約5。§7。書き並びは restore と同時に更新)
!----------------------------------------------------------------------
module subroutine init_debris_state(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  if (gm%f_dbmom /= 1) return
  if (.not. allocated(s%dbmr)) allocate(s%dbmr(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (p%f_state_restore > 0) call restore_debris(p, g, s)
end subroutine


module subroutine dispose_debris(gm, p, g, s)
  type(t_geomorph), intent(in) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  if (gm%f_dbmom /= 1) return
  if (p%f_state_save > 0) call save_debris(p, g, s)
end subroutine


subroutine save_debris(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制
  un = -1
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/geomorph_debris.dat', form='unformatted', status='replace')
  end if
  call restart_write_cell(un, s%dbmr)
  if (is_root) close(un)
end subroutine


subroutine restore_debris(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  character(:), allocatable :: fname
  logical :: found
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制
  fname = trim(p%dir_save)//'/geomorph_debris.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("geomorph: debris state file not found (was f_dbmom = 1 when saving): " // fname)
  end if
  un = -1
  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_cell(un, s%dbmr)
  if (is_root) close(un)
end subroutine


end submodule
