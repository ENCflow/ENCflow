module m_gwflow
  ! ================= 地下水プロセスモジュール(切替器) =================
  ! 鉛直浸透・貯留(vertical)と側方流動(lateral)の2群を持ち、それぞれ
  ! 複数のモデルを排他切替で使う(handoff_gwflow_tani.md §2.2)。
  !   - 有効化は fn_gwflow の指定の有無(未指定なら完全に不活性)
  !   - 鉛直モデルは fn_gwflow 内 &list_gwflow の f_gwvertical で選択
  !     (0 なら fn を書いたまま一時無効化できる)
  !   - 側方モデルは同 f_gwlateral で選択(0:なし, 1:非線形Boussinesq)。
  !     未指定(=0)なら鉛直のみで実行し、側方流動のための資源
  !     (配列・ハロ交換)は一切確保しない
  !   - 加算的な層: f_gwlayer2(風化基岩層)と f_gwconduit(管路連続体層。
  !     下水道網・岩盤亀裂網の等価被圧連続体。m_gwflow_conduit)。
  !     いずれも無効時は資源を一切確保しない
  !   - 加算的なシンク: f_gwpump(井戸揚水・地下水取水。m_gwflow_pump。
  !     無効時は資源を一切確保しない)
  !   - 加算的な修飾: f_gwfrost(凍土による浸透抑制。m_gwflow_frost。
  !     気温(fn_meteo)必須 — 初期化順序の制約により存在検査は m_main が
  !     meteo init 後に m_gwflow_check_meteo で行う。無効時は資源ゼロ)
  !   - 加算的な修飾: f_gwbed(河床交換能。m_gwflow_bed。河道セルの鉛直
  !     浸透能の置き換えと層1側方の河道・非河道間エッジ流量の上限。
  !     河道マスク fn_rw 必須。静的係数 s%kbed のみで無効時は資源ゼロ。§16.5)。
  !     f_gwbed=2 は漏水係数形(静的係数 s%kbed = K_b と s%kbleak = λ。側方は
  !     直列抵抗の係数、鉛直はつながった河川で補給を制限せず、切り離された河川で
  !     K_b + λh。Green-Ampt のみ。§157)
  !   - 加算的な修飾: f_gwwall(薄い止水壁。m_gwflow_wall。番号の地図の境のエッジに
  !     立て、天端より下の層1の側方流・地下の塩水・海側境界の流量に、帯水層と壁の
  !     直列抵抗の係数を掛ける。静的係数 s%gwwlk・s%gwwcr・s%gwwwl のみで無効時は
  !     資源ゼロ。層2・管路層には効かない。§231)
  !   - 鉛直の束縛は t_gwflow の手続きポインタ成分(abstract interface +
  !     nopass)。側方は当面単一モデルのため直接呼び出し(第2の側方
  !     モデルが実在した時点でポインタ束へ昇格する。等価リファクタとして
  !     逐次ビット一致で検証できる。developer.md §16)
  !   - 各モデルの固有設定・内部状態・リスタート保存はモデル私有
  !     (実装の契約は m_gwflow_bucket のヘッダを参照)
  !   - 土層厚 g%sd を要するモデルを選んだときは、モデル init より前に
  !     m_geoinfo_require_sd で帯配列を要求する(developer.md §16)
  ! 呼び出し順: swflow(流れ)→ gwflow の鉛直の段 → 水質の雨の物質と浸透の同伴(m_wq_infil)
  !           → gwflow の側方の段(水収支)→ geomorph(地形)。§30.13
  ! ====================================================================
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo, m_geoinfo_require_sd
  use m_state, only : t_state
  use list_gwflow, only : t_list_gwflow, list_gwflow_read
  use m_gwflow_bucket, only : t_bucket, gwflow_bucket_init, gwflow_bucket_calc, gwflow_bucket_dispose
  use m_gwflow_greenampt, only : t_greenampt, gwflow_greenampt_init, gwflow_greenampt_calc, &
                                 gwflow_greenampt_dispose
  use m_gwflow_lateral, only : t_gwlat, t_latlayer, gwflow_lateral_init, gwflow_lateral_calc, &
                               gwflow_lateral_dispose
  use m_gwflow_layer2, only : t_gwl2, gwflow_layer2_init, gwflow_layer2_calc, &
                              gwflow_layer2_dispose
  use m_gwflow_conduit, only : t_gwcond, gwflow_conduit_init, gwflow_conduit_calc, &
                               gwflow_conduit_dispose
  use m_gwflow_pump, only : t_gwpump, gwflow_pump_init, gwflow_pump_calc, gwflow_pump_dispose
  use m_gwflow_frost, only : t_frost, gwflow_frost_init, gwflow_frost_calc, gwflow_frost_dispose
  use m_gwflow_bed, only : t_gwbed, gwflow_bed_init, gwflow_bed_dispose
  use m_gwflow_wall, only : t_gwwall, gwflow_wall_init, gwflow_wall_dispose
  use m_meteo, only : t_meteo
  use m_parallel, only : par_info, par_warn, par_stop, par_allreduce_max, dcp, is_root
  use m_util, only : itoa, rtoa
  implicit none
  private
  public :: t_gwflow
  public :: m_gwflow_init
  public :: m_gwflow_check_meteo
  public :: m_gwflow_calc_vert
  public :: m_gwflow_calc_lat
  public :: m_gwflow_dispose
  public :: m_gwflow_can_replace_hg

  !-------------------------------------------
  ! 鉛直モデルの状態の容器(排他切替なので有効なモデルの成分だけを確保する)。
  ! 各モデルの私有状態はモジュール変数でなくここに置き、束縛した手続きへ
  ! 第 1 引数で渡す(nesting_plan.md §3.2 A 群)。抽象インターフェースが
  ! この型を受けるため、インターフェースより前に定義する
  !-------------------------------------------
  type t_gwvert
    type(t_bucket), allocatable :: bucket      ! バケツ(f_gwvertical=1)
    type(t_greenampt), allocatable :: ga       ! Green-Ampt(f_gwvertical=2)
  end type

  !-------------------------------------------
  ! 地下水モデルのインターフェース
  ! (型成分で参照するため、型定義より前に置くこと)
  !-------------------------------------------
  abstract interface
    subroutine procedure_gwflow_init(v, p, g, s)
      import :: t_gwvert, t_sysparam, t_geoinfo, t_state
      type(t_gwvert), intent(inout) :: v
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine

    subroutine procedure_gwflow_calc(v, p, g, s, it, dts)
      import :: t_gwvert, t_sysparam, t_geoinfo, t_state
      type(t_gwvert), intent(inout) :: v
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      integer, intent(in) :: it
      real, intent(in) :: dts        ! 実効時間刻み(p%dt * idt_gwflow)(s)
    end subroutine

    subroutine procedure_gwflow_dispose(v, p)
      import :: t_gwvert, t_sysparam
      type(t_gwvert), intent(inout) :: v
      type(t_sysparam), intent(in) :: p
    end subroutine
  end interface
  !-------------------------------------------


  type t_gwflow
    ! init に早期 return 経路があるため全成分デフォルト初期化必須(§13)
    ! init/calc/dispose は鉛直モデルの束縛(f_gwvertical=0 なら null の
    ! まま)。側方は単一モデル直接呼び出しで lat_enabled が実行判定
    procedure(procedure_gwflow_init),    pointer, nopass :: init    => null()
    procedure(procedure_gwflow_calc),    pointer, nopass :: calc    => null()
    procedure(procedure_gwflow_dispose), pointer, nopass :: dispose => null()
    ! --- 各モデルの私有状態(モジュール変数から成分へ。nesting_plan.md §3.2 A 群。
    !     無効なモデルの成分は配列未確保のまま = メモリ追加ゼロ) ---
    type(t_gwvert) :: vert           ! 鉛直モデル(束縛した手続きへ第 1 引数で渡す)
    type(t_gwlat) :: lat             ! 側方系の幾何・エッジ作業領域(層1・層2・管路層・塩水で共有)
    type(t_latlayer) :: lay1         ! 層1(土層)の側方係数
    type(t_gwl2) :: l2               ! 風化基岩層
    type(t_gwcond) :: cond           ! 管路連続体層(機場・水質が参照する)
    type(t_gwpump) :: pump           ! 井戸揚水
    type(t_frost) :: frost           ! 凍土
    type(t_gwbed) :: bed             ! 河床交換能(静的係数 s%kbed の構築のみ)
    type(t_gwwall) :: wall           ! 薄い止水壁(静的係数 s%gwwlk などの構築のみ)
    logical :: enabled = .false.     ! モジュール有効(鉛直・側方・層2・管路層のいずれか)
    logical :: lat_enabled = .false. ! 側方流動の有効化(f_gwlateral=1)
    logical :: l2_enabled = .false.  ! 風化基岩層の有効化(f_gwlayer2=1)
    logical :: c_enabled = .false.   ! 管路連続体層の有効化(f_gwconduit=1)
    logical :: pump_enabled = .false. ! 井戸揚水の有効化(f_gwpump=1)
    logical :: frost_enabled = .false. ! 凍土による浸透抑制の有効化(f_gwfrost=1)
    logical :: bed_enabled = .false. ! 河床交換能の有効化(f_gwbed=1, 2)
    logical :: wall_enabled = .false. ! 薄い止水壁の有効化(f_gwwall=1)
    integer :: idt_gwflow = 1        ! 更新間隔(ステップ数)
    real :: dts = 0.0                ! 実効時間刻み(p%dt * idt_gwflow)(s)
    logical :: initialized = .false.
  end type

contains


!----------------------------------------------------------------------
! hg(層1の貯留)の外部置換(BMI set_value。developer.md §76 の S 区分)を
! 受理できるか。条件 = 置換後に不整合が残らないこと = 鉛直モデルが hg 以外に
! 私有の状態を持たないこと。今の鉛直モデルはどれも満たす: バケツは私有の状態を
! 持たず、Green-Ampt は累積浸透深 F を hg そのものとする(F ≡ hg の閉包。
! m_gwflow_greenampt の冒頭)ので、置換した hg が次のステップの浸透能に
! そのまま効く。鉛直モデルなし(側方のみ)も水頭を毎ステップ hg から導く。
! hg 以外に私有の状態を持つ鉛直モデルを足すときは、ここでそのモデルを拒否する
! (§76.2)。層2(hg2)・管路層(hgc)は別のプールで hg の置換に関与しない
!----------------------------------------------------------------------
logical function m_gwflow_can_replace_hg(gw)
  type(t_gwflow), intent(in) :: gw
  m_gwflow_can_replace_hg = gw%enabled
end function


!----------------------------------------------------------------------
! 地下水モジュールを初期化する
!   fn_gwflow 未指定、またはモデルがすべて無効なら計算しない(enabled = .false.)。
!   保存状態から再開するときは、その前に設定齟齬を検査する(§192.2)
!   g は m_geoinfo_require_sd(土層厚の遅延確保)のため inout
!----------------------------------------------------------------------
subroutine m_gwflow_init(gw, p, g, s)
  type(t_gwflow), intent(out) :: gw
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_state), intent(inout) :: s
  type(t_list_gwflow) :: list
  logical :: needs_sd
  real :: sdmax(1)
  integer :: i, j

  if (len_trim(p%fn_gwflow) == 0) then
    ! fn_gwflow を外して保存状態から再開する設定齟齬(§192.2)。各モデルの init(restore_state)が
    ! 走らないので、私有ファイル(層2・管路・凍土)の貯留は黙って捨てられ、state.dat に常に載る
    ! 層1の貯留 hg は更新されないまま台帳(S_grnd)から外れる。前者は止め、後者は警告する
    if (p%f_state_restore > 0) then
      call stop_if_state_without_gwflow(p, 'gwflow_layer2.dat', 'f_gwlayer2')
      call stop_if_state_without_gwflow(p, 'gwflow_conduit.dat', 'f_gwconduit')
      call stop_if_state_without_gwflow(p, 'gwflow_frost.dat', 'f_gwfrost')
      call warn_frozen_hg(s, "fn_gwflow is not given")
    end if
    return
  end if

  call list_gwflow_read(p, list)

  ! --- 側方モデルの選択(当面 Boussinesq のみ。直接呼び出し) ---
  select case (list%f_gwlateral)
    case (0)
      gw%lat_enabled = .false.
    case (1)
      gw%lat_enabled = .true.
    case default
      call par_stop("list_gwflow: f_gwlateral must be 0(none) or 1(boussinesq): " &
                    // itoa(list%f_gwlateral))
  end select

  ! --- 風化基岩層(加算的プロセス。無効時は資源を一切確保しない) ---
  select case (list%f_gwlayer2)
    case (0)
      gw%l2_enabled = .false.
    case (1)
      gw%l2_enabled = .true.
    case default
      call par_stop("list_gwflow: f_gwlayer2 must be 0(none) or 1(weathered bedrock): " &
                    // itoa(list%f_gwlayer2))
  end select

  ! --- 管路連続体層(加算的プロセス。無効時は資源を一切確保しない) ---
  select case (list%f_gwconduit)
    case (0)
      gw%c_enabled = .false.
    case (1)
      gw%c_enabled = .true.
    case default
      call par_stop("list_gwflow: f_gwconduit must be 0(none) or 1(conduit continuum): " &
                    // itoa(list%f_gwconduit))
  end select

  ! --- 井戸揚水(加算的プロセス。無効時は資源を一切確保しない) ---
  select case (list%f_gwpump)
    case (0)
      gw%pump_enabled = .false.
    case (1)
      gw%pump_enabled = .true.
    case default
      call par_stop("list_gwflow: f_gwpump must be 0(none) or 1(wells): " &
                    // itoa(list%f_gwpump))
  end select

  ! --- 凍土による浸透抑制(鉛直浸透能の修飾。無効時は資源ゼロ) ---
  select case (list%f_gwfrost)
    case (0)
      gw%frost_enabled = .false.
    case (1)
      if (list%f_gwvertical == 0) then
        call par_stop("list_gwflow: f_gwfrost=1 requires a vertical model " &
                      // "(f_gwvertical=1 or 2)")
      end if
      gw%frost_enabled = .true.
    case default
      call par_stop("list_gwflow: f_gwfrost must be 0(none) or 1(frozen ground): " &
                    // itoa(list%f_gwfrost))
  end select

  ! --- 河床交換能(鉛直浸透能の置き換え+層1側方エッジの上限。無効時は資源ゼロ) ---
  select case (list%f_gwbed)
    case (0)
      gw%bed_enabled = .false.
    case (1)
      if (list%f_gwvertical == 0 .and. .not. gw%lat_enabled) then
        call par_stop("list_gwflow: f_gwbed=1 requires a vertical model " &
                      // "(f_gwvertical=1 or 2) or the lateral model (f_gwlateral=1)")
      end if
      gw%bed_enabled = .true.
    case (2)
      ! 漏水係数形(§157): 鉛直の作用点は Green-Ampt だけ(地下水面の深さを土層厚と
      ! 有効間隙率から読む。バケツは容量が土層厚と無関係なので組めない)
      if (list%f_gwvertical == 1) then
        call par_stop("list_gwflow: f_gwbed=2 (leakance form) cannot be combined with " &
                      // "f_gwvertical=1 (bucket); use f_gwvertical=2 (greenampt)")
      end if
      if (list%f_gwvertical == 0 .and. .not. gw%lat_enabled) then
        call par_stop("list_gwflow: f_gwbed=2 requires f_gwvertical=2 (greenampt) " &
                      // "or the lateral model (f_gwlateral=1)")
      end if
      gw%bed_enabled = .true.
    case default
      call par_stop("list_gwflow: f_gwbed must be 0(none), 1(bed exchange limit) or " &
                    // "2(bed leakance): " // itoa(list%f_gwbed))
  end select

  ! --- 薄い止水壁(層1の側方流のエッジの係数。無効時は資源ゼロ) ---
  select case (list%f_gwwall)
    case (0)
      gw%wall_enabled = .false.
    case (1)
      if (.not. gw%lat_enabled) then
        call par_stop("list_gwflow: f_gwwall=1 (thin cutoff wall) requires the lateral model (f_gwlateral=1)")
      end if
      gw%wall_enabled = .true.
    case default
      call par_stop("list_gwflow: f_gwwall must be 0(none) or 1(thin cutoff wall): " &
                    // itoa(list%f_gwwall))
  end select

  ! すべて 0 なら fn を書いたまま一時無効化する経路
  ! 保存時に有効だった層モデル・凍土を再開時に無効にする設定齟齬を検出する
  ! (全モデル無効の早期 return より前に置き、層だけを外した設定も捕まえる)。
  ! 各モデルの restore_state は「有効なのに自ファイルがない」側だけを見るので、
  ! 逆向き(自ファイルがあるのに無効)は貯留が検査なしに失われていた(§16.2。
  ! 2026-10-22)。inquire は全ランク同一の判定(collective 安全)
  if (p%f_state_restore > 0) then
    call stop_if_orphan_state(p, gw%l2_enabled, 'gwflow_layer2.dat', 'f_gwlayer2')
    call stop_if_orphan_state(p, gw%c_enabled, 'gwflow_conduit.dat', 'f_gwconduit')
    call stop_if_orphan_state(p, gw%frost_enabled, 'gwflow_frost.dat', 'f_gwfrost')
  end if
  if (list%f_gwvertical == 0 .and. .not. gw%lat_enabled .and. .not. gw%l2_enabled &
      .and. .not. gw%c_enabled .and. .not. gw%pump_enabled) then
    ! 一時無効化のまま再開しても、層1の貯留 hg は更新されず台帳から外れる(§192.2)
    if (p%f_state_restore > 0) call warn_frozen_hg(s, "all groundwater models are disabled")
    return
  end if

  ! --- 鉛直モデルの束縛(新モデルの追加はここに case を足す) ---
  needs_sd = gw%lat_enabled .or. gw%l2_enabled   ! 側方・層2は土層厚を常に要する
  select case (list%f_gwvertical)
    case (0)
      ! 鉛直なし(側方のみ。初期条件の h_gw を側方流動だけで緩和する用途)
    case (1)
      ! バケツは側方と組めない: 容量が gw_capacity と sd*sy0 で二重定義に
      ! なり、どちらが小さくても意図しない挙動になる(developer.md §16.1)。
      ! 土層厚を容量とする定数浸透能モデルは greenampt + gw_psif=0 で表現できる
      if (gw%lat_enabled) then
        call par_stop("list_gwflow: f_gwvertical=1(bucket) cannot be combined with " &
                      // "f_gwlateral=1 (use f_gwvertical=2 greenampt; gw_psif=0 " &
                      // "gives a constant infiltration rate with capacity sd*sy0)")
      end if
      ! 層2も同じ理由で不可(底面標高 z-sd-d2 に実土層 sd が要る)
      if (gw%l2_enabled) then
        call par_stop("list_gwflow: f_gwvertical=1(bucket) cannot be combined with " &
                      // "f_gwlayer2=1 (use f_gwvertical=2 greenampt)")
      end if
      gw%init    => bind_bucket_init        ! 束縛先は末尾の薄いラッパ(容器から成分を取り出す)
      gw%calc    => bind_bucket_calc
      gw%dispose => bind_bucket_dispose
    case (2)
      gw%init    => bind_greenampt_init
      gw%calc    => bind_greenampt_calc
      gw%dispose => bind_greenampt_dispose
      needs_sd = .true.
    case default
      call par_stop("list_gwflow: f_gwvertical must be 0(none), 1(bucket) or 2(greenampt): " &
                    // itoa(list%f_gwvertical))
  end select

  ! --- 共通制御の解釈 ---
  if (list%dt_gwflow > 0.0) then
    gw%idt_gwflow = nint(list%dt_gwflow / p%dt)
    if (gw%idt_gwflow <= 0) call par_stop("list_gwflow: dt_gwflow must be >= dt")
  else
    gw%idt_gwflow = 1
  end if
  gw%dts = p%dt * gw%idt_gwflow
  s%gw_dts = gw%dts                ! 淡塩2層の地下の処理が同じ刻みで追従する(§47.7)

  ! 土層厚を要するモデルの遅延確保口(モデル init より前に。§16)。
  ! 確保後、動的共有状態 s%sd へ初期値を転記する(以後のカーネルは
  ! s%sd を読む。g%sd は入力係数として init 検証にのみ残る。
  ! geomorph_plan.md §2.5: 浸食・堆積は s%sd を z と共動更新する)
  if (needs_sd) then
    ! 一様土層厚の未指定は既定 1 m(developer.md §64。分布指定 f_sdtype=1
    ! では require_sd は何もしない)
    call m_geoinfo_require_sd(g, sd_default = 1.0)
    if (p%f_state_restore > 0) then
      ! restore 時は転記しない(復元値が勝つ。「保存状態を初期条件に
      ! 使う」意味論。sd の入力係数を変えても restore には効かない)。
      ! ただし土層ゼロの save(gwflow 無効時に作成された save)を
      ! sd 必須モデルで使う設定齟齬は停止する(黙って容量ゼロの
      ! 地下水になるのを防ぐ)。判定は全ランク同一(collective 安全)
      sdmax(1) = maxval(s%sd(:, dcp%js:dcp%je))
      call par_allreduce_max(sdmax)
      if (sdmax(1) <= 0.0) then
        call par_stop("gwflow: restored state has zero soil depth (the state file was " &
                      // "created with gwflow disabled), disable restore or recreate the state file")
      end if
    else
      s%sd(:,:) = g%sd(:,:)
    end if
  end if

  gw%enabled = .true.
  s%gw_active = .true.               ! 質量台帳(S_grnd/S_total)と Log 列の拡張を有効化
  ! 河床交換能(s%kbed の構築。g%rw が全域形であるこの時点で行う。鉛直・側方の
  ! 各モデルは init で kbed を読まないため、順序は calc より前であればよい)
  if (gw%bed_enabled) call gwflow_bed_init(gw%bed, p, g, s, list%f_gwbed)
  if (associated(gw%init)) call gw%init(gw%vert, p, g, s)
  ! 層1の初期地下水(gw_sat0。developer.md §28.17): 初期の地下貯留を hg = gw_sat0・sy0・sd に
  ! する(陸の有効セル。海セル・無効セルには置かない)。容量が sd・sy0 の構成だけ(バケツの
  ! 容量 gw_capacity は sd と無関係)。保存状態から始めるときは置かない(復元値が勝つ。
  ! 上の sd の転記と同じ意味論)。Green-Ampt の累積浸透は hg そのものなので、浸透能も
  ! 湿った土層のものから始まる。判定は namelist 由来で全ランク同一
  if (list%gw_sat0 < 0.0 .or. list%gw_sat0 > 1.0) then
    call par_stop("list_gwflow: gw_sat0 must be in [0,1]")
  end if
  if (list%gw_sat0 > 0.0) then
    if (list%f_gwvertical == 1 .or. .not. needs_sd) then
      call par_stop("list_gwflow: gw_sat0 requires a soil layer whose capacity is sd*sy0 " &
                    // "(f_gwvertical=2 greenampt or f_gwlateral=1)")
    end if
    if (p%f_state_restore == 0) then
      ! ゾーン2 = x/sw は全域が使える(帯行 jsh:jeh は全域の有効行。層2の gw2_sat0 と同じ)
      do j = dcp%jsh, dcp%jeh
        do i = dcp%ish, dcp%ieh
          if (g%x(i,j) <= 0) cycle
          if (g%sw(i,j) > 0) cycle
          s%hg(i,j) = list%gw_sat0 * g%sy0 * s%sd(i,j)
        end do
      end do
      call par_info("gwflow: initial storage of the soil layer set to gw_sat0 = " &
                    // rtoa(list%gw_sat0) // " of its capacity sd*sy0")
    end if
  end if
  if (gw%lat_enabled) call gwflow_lateral_init(gw%lat, gw%lay1, p, g, s, gw%dts)
  ! 薄い止水壁は側方流の幾何と層1の係数を使うので、その後に作る
  if (gw%wall_enabled) then
    call gwflow_wall_init(gw%wall, gw%lat, gw%lay1, p, g, s)
    if (gw%l2_enabled .or. gw%c_enabled) then
      call par_info("gwflow_wall: the wall stands in the soil layer only (the weathered-bedrock layer " &
                    // "and the conduit layer are not cut off)")
    end if
  end if
  if (gw%l2_enabled) call gwflow_layer2_init(gw%l2, gw%lat, p, g, s, gw%dts)
  ! 管路層は層2より後(gwc_leak_layer=2 が層2の有効化・定数を参照する)
  if (gw%c_enabled) call gwflow_conduit_init(gw%cond, gw%lat, gw%l2, p, g, s, gw%dts, needs_sd)
  ! 井戸揚水は層2より後(gwp_layer=2 が層2の有効化を参照する)
  if (gw%pump_enabled) call gwflow_pump_init(gw%pump, gw%l2, p, g, s)
  ! 凍土(s%frofac の確保。気温の存在検査は m_gwflow_check_meteo)
  if (gw%frost_enabled) call gwflow_frost_init(gw%frost, p, g, s)
  gw%initialized = .true.
end subroutine

!----------------------------------------------------------------------
! 無効なモデルの私有状態ファイルが dir_save に残っていれば停止する
!   (保存時には有効だった層の貯留を黙って捨てないための門番。意図して
!   捨てる場合はファイルを消すか、別の dir_save を使う)
!----------------------------------------------------------------------
subroutine stop_if_orphan_state(p, enabled, fname, flag)
  type(t_sysparam), intent(in) :: p
  logical, intent(in) :: enabled
  character(len=*), intent(in) :: fname, flag
  logical :: found
  if (enabled) return
  inquire(file=trim(p%dir_save)//'/'//fname, exist=found)
  if (found) then
    call par_stop("gwflow: "//fname//" exists in "//trim(p%dir_save)//" but "//flag// &
                  " is disabled at restart (its stored state would be dropped); enable "//flag// &
                  " or remove the file if the drop is intended")
  end if
end subroutine


!----------------------------------------------------------------------
! fn_gwflow を外した再開で、モデルの私有状態ファイルが dir_save に残っていれば停止する
!   (stop_if_orphan_state と同じ門番。fn_gwflow がないとモデルの init が走らないので
!   ここで見る。§192.2)。inquire は全ランク同一の判定(collective 安全)
!----------------------------------------------------------------------
subroutine stop_if_state_without_gwflow(p, fname, flag)
  type(t_sysparam), intent(in) :: p
  character(len=*), intent(in) :: fname, flag
  logical :: found
  inquire(file=trim(p%dir_save)//'/'//fname, exist=found)
  if (found) then
    call par_stop("gwflow: "//fname//" exists in "//trim(p%dir_save)//" but fn_gwflow is not given "// &
                  "at restart (its stored state would be dropped); give fn_gwflow with "//flag// &
                  "=1 or remove the file if the drop is intended")
  end if
end subroutine


!----------------------------------------------------------------------
! 地下水を計算しない再開で、復元した層1の貯留 hg が残っていれば警告する(§192.2)
!   hg は gwflow の有無によらず state.dat に載る。計算しなければ更新されず(蒸発も引かない。
!   m_evap の (4) は s%gw_active のときだけ)、台帳の S_grnd にも数えない。最大値の
!   allreduce は全ランクで呼ぶ collective。警告は全域の値で決まるので rank 0 だけが出す(§4.4)
!----------------------------------------------------------------------
subroutine warn_frozen_hg(s, why)
  type(t_state), intent(in) :: s
  character(len=*), intent(in) :: why
  real :: hgmax(1)
  character(len=16) :: buf
  hgmax(1) = maxval(s%hg(:, dcp%js:dcp%je))
  call par_allreduce_max(hgmax)
  if (is_root .and. hgmax(1) > 0.0) then
    write(buf,'(es10.3)') hgmax(1)
    call par_warn("gwflow: the restored state holds groundwater storage (max hg = "//trim(adjustl(buf))// &
                  " m) but "//why//"; it stays unchanged and is left out of the water balance")
  end if
end subroutine


!----------------------------------------------------------------------
! 凍土モデルの気温入力の存在検査(m_main が m_meteo_init の後に呼ぶ。
! m_gwflow_init は初期化順序の制約で meteo より先に走るため)
!----------------------------------------------------------------------
subroutine m_gwflow_check_meteo(gw, mt)
  type(t_gwflow), intent(in) :: gw
  type(t_meteo), intent(in) :: mt
  if (gw%frost_enabled .and. .not. mt%enabled) then
    call par_stop("list_gwflow: f_gwfrost=1 requires air temperature " &
                  // "(specify fn_meteo)")
  end if
end subroutine


!----------------------------------------------------------------------
! 地下水を計算する: 鉛直(セル内)の段(run_step から毎ステップ呼ばれる)
!   凍土の係数の更新 → 鉛直浸透モデル(s%h から s%hg へ。浸透量を s%fxg に記録)。
!   側方(近傍結合)の段 m_gwflow_calc_lat と対で、m_main が鉛直 → 側方の順に呼ぶ
!   (間に水質の m_wq_infil が浸透の同伴を済ませる。この実行順序が結合仕様。§30.13)。
!   冒頭の return 判定は全ランクで同一(collective 安全)
!----------------------------------------------------------------------
subroutine m_gwflow_calc_vert(gw, p, g, s, mt, it)
  type(t_gwflow), intent(inout) :: gw
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_meteo), intent(inout) :: mt   ! 凍土の気温評価(分布気温の読み進みを保持)
  integer, intent(in) :: it

  if (.not. gw%enabled) return
  if (mod(it, gw%idt_gwflow) /= 0) return
  ! 凍土(s%frofac の更新)は鉛直浸透モデルより前(実行順序が結合仕様)
  if (gw%frost_enabled) call gwflow_frost_calc(gw%frost, p, g, s, mt, gw%dts)
  if (associated(gw%calc)) call gw%calc(gw%vert, p, g, s, it, gw%dts)
end subroutine


!----------------------------------------------------------------------
! 地下水を計算する: 側方(近傍結合)の段(run_step から毎ステップ、鉛直の段の後に呼ばれる)
!   層1の側方流・湧出 → 風化基岩層 → 管路連続体層 → 井戸揚水。側方 calc の冒頭で
!   s%hg, s%h のハロを交換する(m_gwflow_lateral ヘッダ参照)。
!   冒頭の return 判定は全ランクで同一(collective 安全)
!----------------------------------------------------------------------
subroutine m_gwflow_calc_lat(gw, p, g, s, it)
  type(t_gwflow), intent(inout) :: gw
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: it

  if (.not. gw%enabled) return
  if (mod(it, gw%idt_gwflow) /= 0) return
  if (gw%lat_enabled) call gwflow_lateral_calc(gw%lat, gw%lay1, p, g, s, it, gw%dts)
  ! 風化基岩層(層1→2 の鉛直浸透と層2内の側方流動。加算的)
  if (gw%l2_enabled) call gwflow_layer2_calc(gw%l2, gw%lat, p, g, s, it, gw%dts)
  ! 管路連続体層(地表交換→側方通水→層間交換。加算的。層2より後 =
  ! 上から下の順。この実行順序が結合仕様)
  if (gw%c_enabled) call gwflow_conduit_calc(gw%cond, gw%lat, p, g, s, it, gw%dts)
  ! 井戸揚水(輸送の後に取水 = 水位低下を次ステップの輸送が見る)
  if (gw%pump_enabled) call gwflow_pump_calc(gw%pump, p, g, s, it, gw%dts)
end subroutine


!----------------------------------------------------------------------
! 地下水モジュールを破棄する
!----------------------------------------------------------------------
subroutine m_gwflow_dispose(gw, p, g, s)
  type(t_gwflow), intent(inout) :: gw
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  if (gw%enabled .and. associated(gw%dispose)) call gw%dispose(gw%vert, p)
  if (allocated(gw%vert%bucket)) deallocate(gw%vert%bucket)
  if (allocated(gw%vert%ga)) deallocate(gw%vert%ga)
  if (gw%l2_enabled) call gwflow_layer2_dispose(gw%l2, p, g, s)      ! save は dispose で(契約5)
  if (gw%c_enabled) call gwflow_conduit_dispose(gw%cond, p, g, s)    ! save は dispose で(契約5)
  if (gw%pump_enabled) call gwflow_pump_dispose(gw%pump, p, g)       ! 取水総括の表示(内部状態なし)
  if (gw%frost_enabled) call gwflow_frost_dispose(gw%frost, p, g)    ! save は dispose で(契約5)
  if (gw%bed_enabled) call gwflow_bed_dispose(gw%bed)                ! 私有状態なし(s%kbed は m_state が解放)
  if (gw%wall_enabled) call gwflow_wall_dispose(gw%wall)             ! 私有状態なし(s%gwwlk などは m_state が解放)
  ! 幾何・エッジ作業領域は層間共有のため、どれかが使っていれば破棄する
  if (gw%lat_enabled .or. gw%l2_enabled .or. gw%c_enabled) call gwflow_lateral_dispose(gw%lat, gw%lay1, p)
  gw%init    => null()
  gw%calc    => null()
  gw%dispose => null()
  gw%enabled = .false.
  gw%lat_enabled = .false.
  gw%l2_enabled = .false.
  gw%c_enabled = .false.
  gw%pump_enabled = .false.
  gw%frost_enabled = .false.
  gw%bed_enabled = .false.
  gw%wall_enabled = .false.
  gw%initialized = .false.
end subroutine

!======================================================================
!========================= PRIVATE ROUTINES ===========================
!======================================================================
! 鉛直モデルの手続きポインタの束縛先(容器から当該モデルの成分を取り出して
! 実装へ渡すだけ)。init は成分を確保する(排他切替なので有効なモデルの
! 成分だけが確保される)

subroutine bind_bucket_init(v, p, g, s)
  type(t_gwvert), intent(inout) :: v
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  if (.not. allocated(v%bucket)) allocate(v%bucket)
  call gwflow_bucket_init(v%bucket, p, g, s)
end subroutine

subroutine bind_bucket_calc(v, p, g, s, it, dts)
  type(t_gwvert), intent(inout) :: v
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: it
  real, intent(in) :: dts
  call gwflow_bucket_calc(v%bucket, p, g, s, it, dts)
end subroutine

subroutine bind_bucket_dispose(v, p)
  type(t_gwvert), intent(inout) :: v
  type(t_sysparam), intent(in) :: p
  call gwflow_bucket_dispose(v%bucket, p)
end subroutine

subroutine bind_greenampt_init(v, p, g, s)
  type(t_gwvert), intent(inout) :: v
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  if (.not. allocated(v%ga)) allocate(v%ga)
  call gwflow_greenampt_init(v%ga, p, g, s)
end subroutine

subroutine bind_greenampt_calc(v, p, g, s, it, dts)
  type(t_gwvert), intent(inout) :: v
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: it
  real, intent(in) :: dts
  call gwflow_greenampt_calc(v%ga, p, g, s, it, dts)
end subroutine

subroutine bind_greenampt_dispose(v, p)
  type(t_gwvert), intent(inout) :: v
  type(t_sysparam), intent(in) :: p
  call gwflow_greenampt_dispose(v%ga, p)
end subroutine

end module
