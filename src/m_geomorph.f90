module m_geomorph
  ! ================= 地形変化プロセスモジュール =================
  ! 河道床の浸食・堆積、badland の浸食、斜面クリープなど、複数の
  ! 地形変化モデルを「重ね合わせ可能なプロセス」として実装する場所。
  !
  ! 設計方針:
  !   - 有効化は list_sysparam の fn_geomorph 指定の有無で決まる
  !     (precip/record と同じ流儀。未指定なら本モジュールは完全に不活性)
  !   - プロセスは排他選択でなく独立フラグの重ね合わせ(演算子分割。
  !     適用順は fluvial → creep)。新モデルの追加 = 「フラグ+パラメータ+
  !     サブルーチン1本」で閉じ、既存プロセスには触れない
  !   - 更新は dt_geomorph 間隔の間欠実行(流れと地形の時定数分離)
  !   - 加速係数 morfac(地形時間の加速。MORFAC 方式): 各プロセスには
  !     実効時間刻み dts = dt * idt_geomorph * morfac を渡す(gwflow の
  !     dts 供給と同じ慣習)。morfac は全プロセス共通の1個
  !     (プロセス別にすると「地形の時間」が分裂するため)。
  !     解釈: 1回の計算 = morfac 回の同一イベントぶんの地形変化
  !   - 土層厚 s%sd との結合(geomorph_plan.md §2.5): 掃流砂(fluvial)は
  !     Δz を s%sd に共動適用する(浸食で土層が薄くなり、gwflow の容量
  !     sd*sy0 が縮む=飽和・流出の早期化。z と sd が同じ Δz で動くため
  !     帯水層底 (z - sd) は不変=岩盤固定が構造的に成立)。浸食は
  !     sd >= 0 の範囲(sd=0 は岩盤露出)。クリープは既定では sd に触れない
  !     (土層のない理想地形のベンチマーク用途を保つ)。creep_hstar > 0 では
  !     土層だけが動く深さ依存クリープとして sd と共動し、供給量制限を共有する(§89.8)
  !
  ! MPI 規約(developer.md §11):
  !   - s%z / s%sd の更新は自帯 js..je のみ(owner-compute)
  !   - calc の末尾で s%z, s%sd のハロ交換を行う(次回の自プロセスの
  !     近傍参照と、流れの重力項・gwflow 側方の近傍参照を賄う。
  !     初回呼び出しのハロは初期化の帯+ハロ切り出し/転記で有効)
  !   - enabled / idt / morfac の実行判定は全ランクで同一(collective 安全)
  !   - s%z を更新したら s%e の整合を必ず回復する(河床が変化しても
  !     水面 e でなく水深 h を保存する、が本モジュールの契約)
  !
  ! 制約(実装済みの明示ガード):
  !   - STG(f_gridsystem=1)は非対応(init 時コピーのため z の時間発展に
  !     追従しない。init で par_stop)
  ! サブグリッド河道幅(fn_width)との併用(2026-08-07 対応):
  !   掃流砂はエッジ流量に frw(水と同じ開口・幅キャップ)と動的振り替えの
  !   表 fwd(§68.14。2026-10-04 反映)、Δz 換算に 1/wfrac(河道底のみ変動)を
  !   乗じる。浮遊砂は移流・E-D とも無修正で
  !   整合(calc_suspend ヘッダ参照)。堤防(§17)エッジ=河道—非河道の
  !   境界では掃流砂を運ばない(掃流砂は河道内に閉じる。越流時の土砂は
  !   浮遊砂が壁込みの実フラックス mn1 で運ぶ)
  ! ==============================================================
  use, intrinsic :: iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo, m_geoinfo_require_sd
  use m_state, only : t_state, gw_to_h, sect_cell, sect_vh, sect_add_vh
  use m_boundary, only : t_boundary, &     ! 区間流入の掃流砂給砂表 b%qbin(§84.9。読み取り専用。書くのは init の
                                           !   平衡濃度式の係数の登録 m_boundary_set_ceq だけ。§167)
                         e_side_w, e_side_e, e_side_n, e_side_s, e_bc_neumann   ! 辺の型とセルの数の照合(§210)
  use list_geomorph, only : t_list_geomorph, list_geomorph_read, nbmixmax
  use list_wave, only : t_list_wave, list_wave_read   ! 波浪条件(沿岸漂砂。§84.15)
  use m_parallel, only : par_info, par_warn, par_stop, is_root, dcp, par_halo_cell, &
                         par_allreduce_max, par_sum_rows
  use m_util, only : itoa, rtoa, param_default, es_out
  use m_secflow, only : t_secflow     ! 平衡二次流の係数(§84.3・§182)
  implicit none
  private

  ! 長期プロセスの時間換算(ユリウス年)
  real, parameter :: yr_s = 365.25 * 86400.0        ! 1 年 (s)
  real, parameter :: kyr_s = 1000.0 * 365.25 * 86400.0  ! 1 千年 (s)
  public :: t_geomorph
  ! gm_param は submodule の init が呼ぶ。private のままだと gfortran(LTO)が
  ! シンボルを局所化しリンク不能(§22 の実バグと同型。swflow の sect_* と同じ対処)
  public :: gm_param
  public :: taufac_h                ! 有効掃流力の比(submodule から呼ぶため public。§89.30)
  public :: outface_dir             ! 流出の面の、流砂の向きの補正の成分(submodule から呼ぶため public)
  public :: route_q                 ! 辺の水の流量に沿う配分で割る、単位幅流量(同上。§152.8)
  public :: step_cap_tau            ! 上り段差の掃流力の上限(submodule から呼ぶため public。§152.2)
  public :: vegturb_tau_e           ! 幹の後流の乱れが辺の掃流力に足す分(submodule から呼ぶため public。§208)
  public :: taueff_fac              ! 芦田・道上の有効掃流力の流砂量の比(submodule から呼ぶ。§121)
  public :: taupart_phi             ! 抵抗分割の係数を D84 を与えて求める(混合粒径の掃流砂から呼ぶ。§122)
  public :: retain_exchange         ! 保持水の授受(debris・bedslide の submodule から呼ぶため public。§28.17)
  ! wfsed_taumax・wfsed_cphi も submodule(fluvial・suspend)が呼ぶので public(gm_param と同じ理由)
  public :: wfsed_taumax, wfsed_cphi
  public :: m_geomorph_init
  public :: m_geomorph_calc
  public :: m_geomorph_dispose
  public :: m_geomorph_dissol_gwcheck  ! 溶食の水量の書き手の検査(m_main が gwflow init の後に呼ぶ。§177.5)

  ! 8近傍の規約(m_swflow_enc と同一。din/djn=近傍、die/dje/ke/sign_e=
  ! エッジ成分の格納位置と向き。k=1..4 が所有成分、k=5..8 は近傍の所有)
  integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
  integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]
  integer, parameter :: die(1:8) = [ -1,  0,  0, -1,  0, -1,  0,  0]
  integer, parameter :: dje(1:8) = [ -1, -1, -1,  0,  0,  0,  0,  0]
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]

  ! (板倉・岸の浮上量式の定数は m_sedform に移した。§84.9)

  type t_creep
    real :: cw(1:4) = 0.0            ! エッジ伝導度重み(= 通過幅/距離)
    real :: hcinv = 0.0              ! 1 / H_c(深さ依存クリープ。0 = 従来の線形拡散。§89.8)
    real :: diag = 0.0               ! 斜め配分 d(creep_diagratio。0 = 4 近傍の 5 点。§96)
    real, allocatable :: cwo(:,:,:)  ! d > 0 のエッジ伝導度の表(壁で塞がれた斜めの配分を
                                     !   軸エッジへ振り替えた値。q と同形状・同格納規約。§96)
  end type

  ! 石灰岩の溶食(f_dissol。§86。docs/karst_plan.md)
  type t_dissol
    real :: kd = 0.0                 ! 溶解能/岩密度 = 水 1 m あたり溶ける岩の厚さ (m/m)
    integer :: src = 1               ! 面的溶食の水量(1: 浸透量の記録, 2: 地上降雨量,
                                     !   3: 浸透量 + 裸岩の流出水 × fsurf = 表面流源)
    real :: fsurf = 0.0              ! 表面流源: 流出水の溶解能のうち岩面で使う割合
    real :: sdsurf = 0.0             ! 表面流源が効く土層厚の上限 (m)
    real :: sdsinv = 0.0             ! 1 / sdsurf
    real, allocatable :: frn(:,:)    ! 表面流源: 地上降雨量の積算 (m。帯±ハロ。私有 save)
    real :: dzmax = 0.0              ! 1 セル・1 更新の溶食量の上限 (m。0 = 無効)
    integer :: nclip = 0             ! dzmax クリップの回数(累計。ランク局所)
    logical :: sink = .false.        ! 吸込穴(管路層の枡)流入項の有効
    real :: fsink = 1.0              ! 吸込穴流入水の溶解能の比
    real :: fres = 0.0               ! 不溶性残渣の体積率(0〜1)
    logical :: res = .false.         ! fres > 0(sd を共動更新する)
    logical :: map = .false.         ! 可溶率の分布 fn_dissol の指定あり
    real :: plat = 0.0               ! 側方溶食の配分割合 p(0 = 床のみ。karst_plan §2.5)
    logical :: lat = .false.         ! 側方溶食の有効(plat > 0 または auto)
    logical :: auto = .false.        ! p を濡れ面の面積比 hΣL/(hΣL + ΔxΔy) でセルごとに決める
    real, allocatable :: fsol(:,:)   ! 可溶率 0〜1(帯±ハロ。壁セルの参照のためハロも使う)
    real, allocatable :: qw(:,:)     ! 側方溶食: 湛水セルの壁向け溶解能 (m。帯±ハロ。ハロ交換)
    real, allocatable :: wfl(:,:)    ! 側方溶食: 床向けの溶解能 (m。自帯)
    real, allocatable :: dzl(:,:)    ! 側方溶食: 壁セルが集めた溶解能 (m。自帯)
    real(real64), allocatable :: vrow(:)  ! 溶けた岩の体積の行部分和 (m3。台帳)
    real(real64), allocatable :: vtrow(:) ! うち崖錐(石灰岩の岩屑 ht)として溶けた体積の行部分和 (m3)
  end type

  ! 流水による岩盤下刻(f_rockinc。§89。docs/mountain_stream_plan.md 第 1 段)
  type t_rockinc
    real :: kp = 0.0                 ! 剥離の速度係数 k_p (m/s)(0 = 剥離項なし)
    real :: tauc = 0.0               ! 剥離の閾値 τ_c (Pa)
    real :: pm = 1.0                 ! 剥離のべき指数 m
    real :: beta = 0.0               ! 研磨係数 β (1/m)(0 = 研磨項なし)
    real :: hstar = 0.0              ! 被覆の長さ H* (m)
    real :: hsinv = 0.0              ! 1 / H*(掃流砂の利用可能率 1 − exp(−sd/H*) でも使う)
    logical :: map = .false.         ! 侵食性倍率の分布 fn_rock の指定あり
    real, allocatable :: fr(:,:)     ! 侵食性倍率(>= 0。帯±ハロ。fn_rock 指定時のみ確保)
    real(real64), allocatable :: vprow(:)  ! 剥離した岩盤のかさ体積の行部分和 (m3。台帳)
    real(real64), allocatable :: varow(:)  ! 研磨した岩盤(系外の細粒分)のかさ体積の行部分和 (m3)
    real :: bmax = 0.0               ! 1 セル・1 更新の剥離・研磨厚 / H* の最大(診断。ランク局所)
    real :: lmax = 0.0               ! 薄層の排出率 × dts の最大(診断。ランク局所。目安 <= 0.5)
    logical :: fl = .false.          ! 流水の項(剥離・研磨)あり(rock_kp > 0 か rock_beta > 0)
    ! 土石流による岩盤侵食(rock_kdb > 0。f_debris の構成。§89.18。plan §12)
    logical :: db = .false.          ! 土石流の項あり
    real :: kdb = 0.0                ! 速度係数 k_d (m/s)
    real :: taucdb = 0.0             ! 閾値 τ_cd (Pa)
    real :: mdb = 1.0                ! べき指数 m_d
    real, allocatable :: edb(:,:)    ! 裸岩の低下速度 E_d0 (m/s)(ish:ieh, js:je)。calc_debris の
                                     !   パス 1 が時刻 n の場(近傍の z を読む流向の勾配)から書き、
                                     !   パス 2 が E-D の適用後の自セルの sd で被覆を積分する
    real(real64), allocatable :: vdrow(:)  ! 土石流が削った岩盤のかさ体積の行部分和 (m3。台帳)
    real :: bdmax = 0.0              ! 土石流の項の 1 セル・1 更新の侵食厚 / H* の最大(診断。ランク局所)
  end type

  type t_fluvial
    real :: wl(1:8) = 0.0            ! k軸方向フラックスの通過幅 (m)
    real :: ex(1:8) = 0.0            ! k軸方向の単位ベクトル x 成分
    real :: ey(1:8) = 0.0            ! k軸方向の単位ベクトル y 成分
    real :: rdist(1:8) = 0.0         ! 1 / 近傍セル中心間距離 (1/m)(河床勾配項)
    real :: qbcoef = 0.0             ! 流砂量の次元化係数 sqrt(s g d50^3)
    real :: taufac = 1.0             ! 有効掃流力の比 f_τ(§84.3)
    logical :: taupart = .false.     ! 急勾配礫床の抵抗分割(§89.30。taufac_h が参照)
    logical :: taueff = .false.      ! 芦田・道上の有効掃流力(f_taupart = 2。§121。taueff_fac を掛ける)
    logical :: d84map = .false.      ! 混合粒径で抵抗分割の D84 を交換層の組成からセルごとに求める(f_taupart = 1 で
                                     !   fluv_d84 を与えないとき。§122。d84inv は側岸侵食の脚部が使う初期の値)
    real :: d84inv = 0.0             ! 1/D84 (1/m)
    real :: tpe = 0.75               ! 指数 e/2
    real :: tpc = 6.76               ! (a1/a2)^2 = (6.5/2.5)^2(Ferguson の VPE の係数の比)
    logical :: f_dir = .false.       ! 流砂方向補正あり(f_slope か f_sec)
    logical :: f_slope = .false.     ! 河床勾配項(長谷川型)
    logical :: stepcap = .false.     ! 上り段差の掃流力の上限(fluv_stepcap = 1。§152.2)
    logical :: route = .false.       ! 移流の成分を浅水流の辺の水の流量に沿って配る(fluv_route = 1。§152.3)
    real, allocatable :: qc(:,:)     ! セルの単位幅流量の大きさ (m2/s。帯±ハロ。route のときだけ。§152.8)
    real :: rq(1:8) = 0.0            ! 辺 1 本の流量 (m3/s) から、割る流量の下限を求める係数 (1/m。qc と一緒に求める)
    real :: gcoef = 0.0              ! 1/√(μs μk)(γ = gcoef·√(τ*c/τ*))
    logical :: f_sec = .false.       ! 平衡二次流項(係数は gm%sec)
    real, allocatable :: rsec(:,:)   ! 河床近傍の横断流速比 r = N* h κ(セル。帯±ハロ。
                                     !   自帯で評価しハロ交換、エッジ値は両セル平均)
    real, allocatable :: fdon(:,:)   ! 供給量制限係数(0〜1。セルの総流出要求が可動層
                                     !   sd を超えるとき、そのセルを風上とする全エッジ
                                     !   流量に乗じる縮小率。帯±ハロ。自帯で評価し
                                     !   ハロ交換して両側が同じ値を読む = 反対称性を保つ)
    integer :: nclip = 0             ! dzmax クリップの発生エッジ数(累計)
    integer :: nlim = 0              ! 供給量制限の発動セル数(累計)
    real :: bcfac = 1.0              ! 開境界・区間流入面の容量給砂の倍率(fluv_bcfeed_fac。§84.9)
    real :: vfeed = 0.0              ! 区間流入の掃流砂源泉 inflow_qb で河床に加えた固体体積 (m3。ランク局所)
    real :: vcfeed = 0.0             ! 容量給砂(f_bcfeed)で流入面から供給した固体体積 (m3。ランク局所)
    real :: vleak = 0.0              ! 岩盤床クリップで失った土砂体積 (m3)(累計)
    real(real64), allocatable :: voutrow(:)  ! 開境界を通った掃流砂の正味の固体体積(流出 − 流入)
                                     !   の行部分和 (m3。台帳。js..je。par_sum_rows で決定的に集計。§89.12)
  end type

  type t_bank
    ! 側岸侵食(f_berode)と安息角崩落(f_repose)。§84.4
    real :: kb = 0.0                 ! 河岸の侵食速度係数 K_b (m/s)
    real :: tausc = 0.05             ! 河岸の限界無次元掃流力
    real :: pm = 1.0                 ! べき指数 m
    real :: hcover = 0.0             ! 脚部の崖錐がこの厚さで河岸面を完全遮蔽 (m)。0 = なし(§84.17)
    real :: tanphi = 0.0             ! tan(安息角)
    real :: relax = 0.5              ! 崩落の緩和率
    real :: dist(1:4) = 0.0          ! k=1..4 の近傍セル中心間距離 (m)
    real :: area = 0.0               ! セル面積 (m2)
    integer :: nbank = 0             ! 侵食した河岸エッジ数(累計。ランク局所)
    integer :: nbclip = 0            ! 河岸の dzmax クリップ数(累計)
    real :: vbank = 0.0              ! 河岸から脚部へ移した体積 (m3 かさ。累計)
    integer :: nrep = 0              ! 崩落したエッジ数(累計)
    integer :: nrclip = 0            ! 崩落の dzmax クリップ数(累計)
    real :: vrep = 0.0               ! 崩落で移した体積 (m3 かさ。累計)
  end type

  type t_rockfall
    ! 崩落と崖錐(f_rockfall)。§48.7。崖錐の厚さは s%ht(出力 Ht)
    real :: hc = 0.0                 ! 自由面(崖)の限界高さ H_c (m)
    real :: tanphi = 0.0             ! tan(崖錐の安息角)
    real :: relax = 0.5              ! 1 更新の緩和率
    real :: ftalus = 0.3             ! 崖錐に覆われたセルの乾式侵食の倍率
    real :: hmin = 0.0               ! 崖錐が安息角で動く最小厚さ (m)
    integer :: npass = 0             ! 自由面の高さの窓の半径(セル。0 = 隣接セル間の段差)
    real, allocatable :: zmin(:,:)   ! 窓内の最低標高(帯±ハロ。npass > 0 のみ)
    real, allocatable :: zt(:,:)     ! 同、作業面(帯)
    logical :: iso = .false.         ! 自由面の高さを斜面の向きによらず測る(rf_iso >= 1。§197)
    logical :: circ = .false.        ! 窓版の落差を半径 r_c の円板の中で測る(rf_iso = 2。§197.11)
    real :: wd(1:4) = 1.0            ! k=1..4 のエッジの限界高さの倍率(iso: dist/min(Δx,Δy)。従来 1)
    real, allocatable :: wtab(:,:)   ! 等方の窓の重み min(1, r_c/d)(列のずれ −n:n、行のずれ 0:n。
                                     ! iso の窓版のみ)
    real, allocatable :: up(:,:)     ! 等方の窓の行送りの作業面: 行 j に z(j − t)(帯±ハロ。
                                     ! iso の窓版のみ)
    real, allocatable :: dn(:,:)     ! 同、行 j に z(j + t)
    integer, allocatable :: nw(:)    ! 行のずれ t(0:n)で読む窓のセルの列の半幅(iso の窓版。rf_iso = 1 は n、
                                     ! 2 は円板の中のセル)
    integer, allocatable :: cs_k(:)  ! 円の上の読み点の、行送り t で読む範囲 cs_k(t − 1) + 1 .. cs_k(t)
                                     ! (−1:n。cs_k(−1) = 0。circ のみ。以下 cs_* も)
    integer, allocatable :: cs_s(:)  ! 読み点の側: −1 = 上(行 j − t、作業面 up)、+1 = 下(行 j + t、dn)、0 = 中心の行
    integer, allocatable :: cs_i(:)  ! 読み点の左の列のずれ
    real, allocatable :: cs_fx(:)    ! 右の列の重み(0 = 左の列だけ)
    real, allocatable :: cs_fy(:)    ! 近い行(t − 1)の重み(0 = 行 t だけ)
    real, allocatable :: upp(:,:)    ! 行送りの 1 回前の作業面(行 j に z(j − t + 1)。帯。circ のみ)
    real, allocatable :: dnp(:,:)    ! 同、行 j に z(j + t − 1)
    logical :: face = .false.        ! 崖錐に支えられた面の方式(rf_fface >= 0)
    real :: fface = 0.0              ! 支えられた面の乾式侵食の倍率
    real, allocatable :: col(:,:)    ! 崩落中の柱のフラグ(0/1。帯±ハロ。更新をまたいで持ち越す。face のみ)
    real, allocatable :: colt(:,:)   ! 同、作業面(帯)
    real, allocatable :: sup(:,:)    ! 支えられた面のフラグ(0/1。帯±ハロ。前回更新の値を splash が読む)
    real :: uc = 0.0                 ! 限界張り出し量 u_c (m)。0 = 張り出しによる崩落なし
    real, allocatable :: u(:,:)      ! 脚部の岩盤が前回の埋没以降に削られた深さ(帯±ハロ。更新をまたぐ。uc > 0 のみ)
    real, allocatable :: ftf(:,:)    ! 脚部(上に安息角より急な段がある)のフラグ(0/1。帯。前回更新)
    integer :: nund = 0              ! 張り出しで始まった柱の数(累計。ランク局所)
    real :: dist(1:4) = 0.0          ! k=1..4 の近傍セル中心間距離 (m)
    real :: area = 0.0               ! セル面積 (m2)
    integer :: nrock = 0             ! 崩落したエッジ数(累計。ランク局所)
    integer :: ntal = 0              ! 崖錐の安息角で動いたエッジ数(累計)
    integer :: nclip = 0             ! dzmax クリップ数(累計)
    real :: vmove = 0.0              ! 移した体積 (m3 かさ。累計)
    real :: vsea = 0.0               ! 海セルへ崩落して系外へ出た体積 (m3 かさ。累計。ランク局所)
    logical :: bedrock = .false.     ! 基岩の崩落(rf_bedrock = 1): 供給側に sd <= 0 を許し専用の適用で移す
    logical :: bank = .false.        ! 河岸モード(rf_bank = 1。§84.17): 水面下の段を除外、崖錐は掃流で減る
    logical :: own = .false.         ! calc_rockfall 自身の適用中(apply_edge_flux が崖錐を減らさない)
  end type

  type t_fixation
    ! 定着(f_fixation)。§84.6。定着度 a は s%fx(出力 Fx)、定着面の基準高 zref は s%fxz
    real :: tfix = 0.0               ! 定着時間 T_fix (s。地形時間)
    real :: ctau = 0.0               ! 定着時の限界掃流力の増分比 c_τ
    real :: dzreset = 0.0            ! 定着面からの累積浸食深のリセット閾値 (m)
    real :: cn = 0.0                 ! 定着時の粗度の増分比 c_n(0 = 粗度に効かせない。§84.8)
    real :: tdec = 0.0               ! 冠水時の減衰時間 T_dec (s。地形時間。0 = 減衰なし。§84.13)
    real :: ctaub = 0.0              ! 河岸侵食の河岸セルに効かせる増分比 c_τ,b(§84.13)
    integer :: nreset = 0            ! 浸食でリセットしたセル更新数(累計。ランク局所)
    integer :: nfix = 0              ! τ*c,eff で流砂を止めた/減らしたエッジ数(累計)
  end type

  type t_fines
    ! 河床の細粒分の帳簿(f_bedfines)。§84.10。細粒分の厚さは s%sf(出力 Sf)
    real :: la = 0.0                 ! 交換層厚 L_a (m)
    real :: lainv = 0.0              ! 1 / L_a
    real :: frac0 = 0.0              ! 初期の細粒分割合
    real, allocatable :: ff(:,:)     ! 流出に占める細粒分の割合(帯±ハロ。apply_edge_flux のループ 1.5 が作る)
    real :: vfree = 0.0              ! 掃流砂に同伴して動いた細粒分の固体体積 (m3。ランク局所)
  end type

  type t_bedmix
    ! 混合粒径(f_bedmix)。掃流砂の粒径階 × 交換層 1 枚・下層 1 枚(Hirano 型)。設計の正本は
    ! docs/mixed_sediment_plan.md、採る範囲は developer.md §84.19(方針 6 の例外)。交換層の組成は
    ! s%bmf(出力 Fa<k>_)、交換層の平均粒径は s%bmdm(出力 Dm)。無効時は全成分が未確保・既定値のまま
    integer :: nc = 0                ! 粒径階の数 N(2〜nbmixmax)
    real :: d(1:nbmixmax) = 0.0      ! 粒径 (m。細かい順)
    real :: qc(1:nbmixmax) = 0.0     ! 流砂量の次元化係数 √(s g d_k³) (m3/2/s)
    real :: la = 0.0                 ! 交換層厚 L_a (m)
    integer :: hiding = 1            ! 遮蔽係数(1: 修正 Egiazaroff = 芦田・道上 1972 式 (31), 0: なし)
    real :: dref = 0.0               ! 代表粒径(初期の交換層の領域平均の d_m。側岸侵食則の τ* に使う)
    real, allocatable :: fs(:,:,:)  ! 下層の組成 (ish:ieh, jsh:jeh, 1:nc)。私有 save。近傍は読まない
    real, allocatable :: qk(:,:,:,:) ! 粒径階ごとのエッジ流量 (1:4, ish-1:ieh, jsh-1:jeh, 1:nc) (m3/s 固体)。
                                     !   wrk%q と同じ格納規約(wrk%q は等移動度の流束 = 側岸侵食・崩落が使う)
    real, allocatable :: fdk(:,:,:)  ! 粒径階ごとの供給量制限係数 (ish:ieh, jsh:jeh, 1:nc)。ハロ交換
    real(real64), allocatable :: feedrow(:,:)  ! 区間流入の給砂と容量給砂の粒径階ごとの固体体積の
                                     !   行部分和 (js:je, 1:nc) (m3。台帳。par_sum_rows で決定的に集計)
    real(real64), allocatable :: voutrow(:,:)  ! 開境界を通った粒径階ごとの正味の固体体積(流出 − 流入)の
                                     !   行部分和 (js:je, 1:nc) (m3。台帳)
    real(real64) :: v0(1:nbmixmax) = 0.0_real64  ! 初期の在庫(固体 m3。全域。台帳の閉合の確認用。最初の更新の
                                     !   頭で数える = 河道幅の係数 chn が swflow の init で確保された後)
    logical :: stock0 = .false.      ! 初期の在庫を数えたか
    real, allocatable :: wf(:,:)     ! 河道平面積率 chn%wfrac の写し(サブグリッド河道幅のときだけ。最初の更新で
                                     !   取る。終了時の在庫を chn の解放の後でも数えられるように)
    real :: vclip = 0.0              ! 組成の丸め・岩盤床クリップで動かした厚さ × 面積 (m3 かさ。ランク局所)
    integer :: nlimk = 0             ! 粒径階の供給量制限の発動(セル × 粒径階。ランク局所の累計)
    integer :: nclip = 0             ! 変動上限 dzmax の発動エッジ数(ランク局所の累計)
    integer :: nfix = 0              ! 定着で限界を上げた流束の数(ランク局所の累計)
    ! 浮遊砂との結合(f_suspend。粒径階 1 = 浮遊砂の粒径。段 2。§122)
    logical :: susp = .false.        ! 粒径階 1 を浮遊砂と行き来させる
    real(real64), allocatable :: exrow(:)  ! 河床の粒径階 1 から浮遊砂へ出た正味の固体体積(巻き上げ − 沈降)の
                                     !   行部分和 (js:je) (m3。河床の在庫と同じ重み = 河道平面積率)
    real(real64), allocatable :: esrow(:)  ! 浮遊砂の側で数えた同じ交換(Σ Δhs·gv·wfrac·A)の行部分和 (js:je) (m3)
    real(real64) :: hs0 = 0.0_real64 ! 最初の更新の頭の浮遊砂の在庫(Σ hs·gv·wfrac·A。m3)
    ! 崩落と崖錐(f_rockfall。柱の上から運ぶ。段 2b。§123)
    real :: rfr(1:nbmixmax) = 0.0    ! 基岩から出る岩屑の組成(rf_frac。rf_bedrock = 1 のとき)
    real(real64), allocatable :: rfrock(:,:)  ! 基岩から出て土層に加わった粒径階ごとの量の行部分和 (js:je, 1:nc)
                                     !   (厚さ × 河道平面積率。台帳で /(ainv·poroi) して固体 m3)
    real(real64), allocatable :: rfsea(:,:)   ! 海セルへ落ちた粒径階ごとの固体体積の行部分和 (js:je, 1:nc) (m3)
    ! 土石流との併用(f_debris。流れの土砂を粒径階ごとの柱 s%hsk で運ぶ。段 2c-1。§139)
    logical :: debris = .false.      ! 土石流の侵食・堆積・流動化の組成を s%hsk と交換層・下層の間で出し入れする
    real(real64), allocatable :: dbxrow(:,:)  ! 河床から流れへ出た正味の粒径階ごとの量(侵食・流動化 − 堆積)の
                                     !   行部分和 (js:je, 1:nc)(かさの厚さ × 河道平面積率。河床の在庫と同じ重み。
                                     !   台帳で /(ainv·poroi) して固体 m3)
    real(real64), allocatable :: dbsrow(:,:)  ! 流れの側で数えた同じ交換(Σ Δhsk·gv·wfrac·A)の行部分和
                                     !   (js:je, 1:nc) (m3)
    real(real64) :: hk0(1:nbmixmax) = 0.0_real64  ! 最初の更新の頭の、流れの土砂の粒径階ごとの在庫
                                     !   (Σ hsk·gv·wfrac·A。m3)
    integer :: nhneg = 0             ! 流れの組成が決まらず(粒径階の柱の和が 0 以下)、堆積を交換層の組成で
                                     !   積んだセルの数(ランク局所の累計。丸めの水準の柱だけで起こる)
    ! 土石流の式の侵食を動ける粒径階に限る(f_dbsel = 1・2。段 2c-4。§143)
    integer :: nselk = 0             ! 動けない粒径階があって侵食を減らしたセル × 更新の数(ランク局所の累計。
                                     !   終了時に全ランクの合計を表示する)
    integer :: nsell = 0             ! 交換層にある動ける粒径階の量で侵食を頭打ちにした数(同上)
  end type

  type t_wave
    ! 波浪による沿岸漂砂(f_wave_long。fn_wave)。§84.15、docs/wave_plan.md 案 A
    real :: h0 = 0.0                 ! 沖の有義波高 H0 (m)(固定値または時系列の現在値)
    real :: tp = 0.0                 ! 周期 T (s)
    real :: dir = 0.0                ! 進行方向 (deg。x 軸から反時計回り。北 = 90°)
    real :: dvec(1:2) = 0.0          ! 進行方向の単位ベクトル(格子の i, j 成分)
    integer :: clock = 1             ! 時系列の時計(1: 地形時間, 0: 水理時間)
    integer :: shadow = 0            ! 水没砂州の部分遮蔽(0/1。§84.15 段 3 (b))
    real :: k2 = 0.34                ! 沖波 CERC 式の係数 K2 (m^{3/5} s^{-6/5})
    real :: gamma = 0.78             ! 砕波指標 γ
    real :: smin = 1.0e-3            ! 汀線方位を定義する海底勾配の下限
    real :: vmax = -1.0              ! 河口の規則の流速しきい値 (m/s)。負 = 無効
    integer :: smooth = 2            ! 平滑化半径(セル。lsm = 0 のとき)
    real :: lsm = 0.0                ! 平滑化長 σ (m)。> 0 で多パス核(nsm パス)
    integer :: nsm = 0               ! 多パス核のパス数(= 4(σ/Δmin)²。0 = セル半径の核)
    real :: bslp = 0.0               ! 局所勾配項の係数 β(多パス核のときのみ)
    real :: wsx = 0.0, wsy = 0.0     ! 1 パスの x・y 近傍重み(§84.16 と同じ)
    real, allocatable :: hs2(:,:)    ! 多パス核の作業領域(帯)
    real, allocatable :: hm(:,:)     ! 多パス核の正規化用マスク(湿潤 = 1。帯±ハロ)
    real, allocatable :: hm2(:,:)    ! 同作業領域(帯)
    real :: hbd = 0.0                ! 砕波水深 h_b = H_b/γ (m)(現在値)
    real, allocatable :: val(:,:)    ! 時系列 (1:4, n)(時刻 s, H0, T, 方向)
    real, allocatable :: hs(:,:)     ! 平滑化した水深(帯±ハロ)
    real, allocatable :: qx(:,:)     ! 沿岸漂砂の単位幅流束ベクトル x 成分 (m2/s 固体)(帯±ハロ)
    real, allocatable :: qy(:,:)     ! 同 y 成分
    real, allocatable :: ex(:,:)     ! 露出度(0/1。風上が沖の湿潤セルに続くか。f_wave_shadow = 1 では透過率。帯±ハロ。
                                     !   前の更新の値から Jacobi 更新。私有 save は geomorph_wave.dat。§84.27)
    real, allocatable :: ex2(:,:)    ! 露出度の更新作業領域(帯)
    real :: vlong = 0.0              ! 沿岸漂砂でエッジを通った固体体積 (m3。累計。ランク局所)
    integer :: nact = 0              ! 流束を持った砕波帯セルの数(累計。ランク局所)
  end type

  ! 沿岸の波浪場による攪拌と輸送(f_wfsed。段 W4。§90)。波浪場が共有状態へ書き出す
  ! 軌道流速 u_rms(wvub)・軌道の振幅 A(wvae)・平均波向(wvex・wvey)を読む
  type t_wfsed
    real :: z0b = 0.0                ! 掃流砂の粒子粗度 z0 = d50/12 (m)(k_s = 2.5 d50、z0 = k_s/30)
    real :: z0s = 0.0                ! 浮遊砂の z0 (m)
    real :: twb = 0.0                ! 1/(2 s g d50)(τ*_w = twb·f_w·u_w²。掃流砂)
    real :: tws = 0.0                ! 同(浮遊砂)
  end type

  ! 遡上域の輸送(f_wfswash。§90.21)。汀線の面(湿ったセルと地盤の高い乾いたセルの間)に
  ! 位相平均の外の経験式で岸沖・沿岸の正味の輸送を与える。波浪場の波高・波向と入射波を読む
  type t_wfswash
    real :: kc = 0.0                 ! 岸沖の輸送係数 K_c(Larson ら 2004)
    real :: kl = 0.0                 ! 沿岸の輸送係数 K_l(Larson & Wamsley 2007。0 = 沿岸なし)
    real :: tbe = 0.0                ! 前浜の平衡勾配 tanβ_e
    real :: tphi = 0.0               ! tan φ_m(動く粒子の摩擦角)
    real, allocatable :: r(:,:)      ! 汀線セルの遡上高 R (m)(ish:ieh, jsh:jeh。0 = 遡上なし)
    real, allocatable :: qx(:,:)     ! 汀線セルの沿岸の流束の x 成分 (m2/s。固体。同形)
    real, allocatable :: qy(:,:)     ! 同 y 成分(南が正)
    integer :: nact = 0              ! 遡上のある汀線セルの更新数(累計。ランク局所)
    integer :: nclip = 0             ! 遡上の上限・変動上限で縮めた面の数(累計。ランク局所)
    real :: von = 0.0                ! 岸沖の流束が乾いたセルへ運んだ固体体積 (m3。累計。ランク局所)
    real :: voff = 0.0               ! 同 乾いたセルから運び出した固体体積 (m3)
    real :: vlong = 0.0              ! 沿岸の流束が面を通した固体体積の絶対値の和 (m3)
  end type

  type t_gmwork
    real :: ainv = 0.0               ! 1 / (dx*dy)
    real, allocatable :: q(:,:,:)    ! エッジ流量4成分 (m3/s)。プロセス間で
                                     ! 共有する一時作業領域(各プロセスの
                                     ! ループ1は対象セルの4成分すべてを
                                     ! 0 を含めて必ず上書きする契約)
  end type

  type t_debris
    real :: dist8(1:8) = 0.0         ! 8近傍セル中心までの距離 (m)(最急勾配 slope8 用)
    real, allocatable :: fx(:,:)     ! E-D 交換量の作業領域 (1:nx, js:je)。
                                     !   2パス構造用: パス1が時刻 n の z(近傍参照)
                                     !   から fx を計算し、パス2が適用する。
                                     !   1パスのその場更新は slope8 の近傍読みと
                                     !   競合する(OpenMP データ競合の実バグ)
    real, allocatable :: rel(:,:)    ! 瞬時流動化の崩壊深 (m)(1:nx, js:je)。
                                     !   発火後に解放(発火は1回だけ)
    integer :: nrelclip = 0          ! 崩壊深 > sd でクリップしたセル数(dispose で報告)
    logical, allocatable :: sld(:,:) ! f_slide の崩壊フラグ (1:nx, js:je)。
                                     !   Fs 評価(時刻 n の z)と適用を分離する
                                     !   2パス用(fx と同じ理由)
    integer :: nslide = 0            ! この run で流動化したセル数(dispose で報告)
    real :: fsmin = huge(1.0)        ! この run の Fs 最小値(ランク局所の診断)
    real, allocatable :: hd(:,:)     ! 斜面安定判定の全水頭 (m)(ish:ieh, jsh:jeh。f_slide_seep = 1 の
                                     !   ときだけ確保。評価のたびに作り直す作業面。§28.19)
    integer :: nslgeo = 0            ! Fs < 1 だが間隙水圧なしでも不安定なので流動化しなかった回数
                                     !   (f_slide_wet = 1。セル × 評価。ランク局所の診断)
    integer :: nslflow = 0           ! 濃い混合体が載るので判定しなかった回数(f_slide_noflow = 1。同上)
    real, allocatable :: tsel(:,:)   ! 侵食するセルの流動面の勾配 tanθ (ish:ieh, js:je)。f_dbsel > 0 のときだけ確保
                                     !   (calc_debris がパス 1 の後に入れ、debris_exchange_bmix_sel が型の区分に
                                     !   使う作業面。§143)
    real(real64), allocatable :: wdrow(:)  ! 保持水の不足(f_dbwet = 3。堆積のとき地表水・地下貯留から
                                     !   取れなかった保持水のかさ体積 m3)の行部分和 (js:je)。
                                     !   f_dbwet = 3 のときだけ確保し、dispose が決定的な総和で報告する(§28.17)
  end type

  type t_splash
    real, allocatable :: fx(:,:)     ! 評価済みの侵食深(河床 Δz の絶対値, m)
                                     !   (1:nx, js:je)。2パス構造用: eval_splash が
                                     !   時刻 n の z(近傍参照)から計算し、
                                     !   apply_splash が局所適用する(debris の
                                     !   fx と同じ理由 = 近傍読みと更新の分離)
    real, allocatable :: zs(:,:)     ! 相関長 ℓ で平滑化した z(spl_lc > 0 のみ。
                                     !   (ish:ieh, jsh:jeh)。κ の評価元)
    real, allocatable :: zt(:,:)     ! 平滑化の作業面(同形)
    integer :: nsm = 0               ! 平滑化のパス数(= 4(ℓ/Δ)²。0 = 平滑化なし)
    real :: wsx = 0.0, wsy = 0.0     ! 1 パスの x・y 近傍重み(各方向の分散 2w Δ²)
    real :: diag = 0.0               ! 曲率と平滑化の斜め配分 d(spl_diagratio。0 = 5 点。§96)
    real :: w8(1:8) = 0.0            ! d > 0 の 9 点ラプラシアンの近傍重み (1/m2)(k = 1..8)
    real :: tsm = 0.0                ! d > 0 の平滑化 1 パスの拡散量 τ (m2)(z += τ ∇²z)
    integer :: nclip = 0             ! spl_dzmax クリップの発生セル数(累計)
    real :: vout = 0.0               ! 系外排出した固体土砂体積 (m3)(ランク局所累計)
  end type

  type t_wetlw
    ! 湿潤侵食の剥離深の横方向拡散(wet_lw > 0 のみ。§84.16)
    real :: lw = 0.0                 ! 相関長 ℓ_w (m)
    integer :: nsm = 0               ! 平滑化のパス数(= 4(ℓ_w/Δmin)²。0 = 無効)
    real :: wsx = 0.0, wsy = 0.0     ! 1 パスの x・y 近傍重み(spl_lc と同じ核)
    real, allocatable :: e(:,:)      ! 剥離深の集積面 [m](ish:ieh, jsh:jeh。calc_suspend・
                                     !   calc_wash が帯内に加算し、spread_wet が平滑化して
                                     !   z・sd から引いた後 0 に戻す)
    real, allocatable :: et(:,:)     ! 平滑化の作業面(同形)
    real :: vlost = 0.0              ! 受け側の土層 sd が足りず捨てた固体体積 (m3)
                                     !   (ランク局所累計。dispose で報告)
  end type

  type t_bedslide
    real :: wl(1:8) = 0.0            ! k軸方向フラックスの通過幅 (m)(bs_diagratio 配分)
    real :: rdr(1:8) = 0.0           ! 1 / 近傍セル中心間距離 (1/m)
    real :: area = 0.0               ! セル面積 (m2)
    real :: rdx2 = 0.0               ! 1/dx² + 1/dy²(拡散型安定条件用)
    real :: dxmin = 0.0              ! min(dx, dy)(移流型 CFL 用)
    real, allocatable :: vc(:,:)     ! セルの底層速度 V (m/s)(1:nx, jsh:jeh。帯±1 行を評価)
    real, allocatable :: qt(:,:)     ! セルの総流出 hb・V・ws/S_c (m3/s)(同上)
    real, allocatable :: ws(:,:)     ! 下り方向の配分重みの和 Σ ΔΦ_k/dist_k・wl_k (同上)
    real, allocatable :: q(:,:,:)    ! エッジ流量4成分 (m3/s)。本プロセス私有(共有 gm%wrk%q は
                                     !   fluvial が開境界面の k>=5 スロットを書くため使わない)
    real, allocatable :: rel(:,:)    ! 発火前の崩壊深 (m)(1:nx, js:je)。発火後に解放
    real, allocatable :: nst(:,:)    ! V < bs_vstop の連続 tick 数(1:nx, jsh:jeh。実数で保持 =
                                     !   私有 save の RLE 面として hb と同じ経路で往復する)
    real, allocatable :: eref(:,:)   ! f_bsplunge=1 の基準水面(初期の z+h。初期に乾いたセルは
                                     !   -huge = 引き渡し対象外)(1:nx, jsh:jeh。私有 save の 3 面目)
    integer :: nrelclip = 0          ! 崩壊深 > sd でクリップしたセル数(dispose で報告)
    real :: vrel = 0.0               ! 発火した底層の体積 (m3。ランク局所)
    real :: vstop = 0.0              ! 停止して固定した体積 (m3。ランク局所)
    real :: vplunge = 0.0            ! 混合体から引き渡された体積 (m3 かさ。ランク局所)
    real :: pmix = 0.0               ! 引き渡し時の混合体速度の体積重み和 (m3・m/s。診断)
    real :: pbed = 0.0               ! 引き渡し時の底層終端速度の体積重み和 (同上)
    integer :: nsubtot = 0           ! サブサイクル総数(ランク共通)
    integer :: ntick = 0             ! 底層が動いた更新回数
    integer :: nsubpk = 0            ! 1 更新あたりのサブサイクル数の最大(診断)
  end type

  type t_geomorph
    ! init に早期 return 経路があるため全成分デフォルト初期化必須(§13)
    logical :: enabled = .false.     ! fn_geomorph 指定の有無で決まる
    integer :: idt_geomorph = 1      ! 更新間隔(ステップ数)
    real :: morfac = 1.0             ! 加速係数(全プロセス共通)
    integer :: f_creep = 0           ! 斜面クリープ(0:無効, 1:有効)
    real :: creep_d = 0.0            ! クリープ拡散係数 (m2/s)
    integer :: f_fluvial = 0         ! 掃流砂 Exner(0:無効, 1:有効)
    integer :: f_qbform = 1          ! 流砂量式(1:芦田・道上, 2:MPM)
    real :: d50 = 0.0                ! 掃流砂の代表粒径 (m)
    real :: tausc = 0.05             ! 掃流の限界無次元掃流力 τ*c
    real :: poroi = 0.0              ! 1 / (1 - λ)(λ: 河床の空隙率。掃流・浮遊共有)
    real :: sgrav = 1.65             ! 土粒子の水中比重 s = (ρs - ρ)/ρ(共有)
    real :: dzmax = 0.0              ! 1エッジ・1更新の河床変動上限 (m)
    integer :: f_bcfeed = 0          ! 開境界の掃流砂給砂(0:流入は無給砂, 1:平衡給砂)
    integer :: f_suspend = 0         ! 浮遊砂(0:無効, 1:有効)
    integer :: f_esform = 1          ! 平衡濃度(巻き上げ量)の式(1:超過掃流力線形, 2:板倉・岸, 3:van Rijn の巻き上げ
                                     !   関数, 4:川の流砂量の式。§255)
    real :: sd50 = 0.0               ! 浮遊砂の代表粒径 (m)
    real :: stausc = 0.05            ! 浮遊の限界無次元掃流力 τ*c
    real :: wf = 0.0                 ! 沈降速度 (m/s)(指定 or Rubey 式で導出)
    real :: beta = 1.0               ! 沈降の底面濃度係数(c_b = β・C)
    logical :: bprof = .false.       ! β を濃度の鉛直の指数分布から求める(f_suspbeta = 1。sed_beta_prof。§212)
    real :: sck = 0.2                ! その鉛直拡散係数 ε = c_k κ u* h の c_k(susp_ck。bprof のとき init_suspend が設定)
    real :: rns = huge(1.0)          ! 砂粒の粗度 n_s(sed_rn)。流砂の τ* は min(n, n_s) で求める(huge = 使わない。§212)
    logical :: vtb = .false.         ! 幹の後流の乱れによるせん断の増し(fn_vegturb の指定あり。§208)
    real, allocatable :: ct(:,:)     ! その係数 c_t = 足すせん断速度の 2 乗 / 流速の 2 乗(>= 0。帯±ハロ。指定時のみ確保)
    real, allocatable :: ct0(:,:)    ! 木の流出と倒伏(fn_vegloss)があるときの、すべての木が立っている c_t(与えた値の写し)
    real :: esa = 0.0                ! 平衡濃度係数(C_eq = esa・(τ*/τ*c - 1))
    ! 濃い浮遊砂(§183): 体積濃度 hs/(vh + hs) の上限と、希薄の目安 0.1 を超えたセル更新の診断
    real :: scmax = 0.0              ! 上限 susp_cmax(体積濃度。0 = 上限なし)
    real :: scap = 0.0               ! 上限の換算 c/(1 − c)(交換の後の hs ≤ scap·vh。0 = 上限なし)
    integer :: ndil = 0              ! 体積濃度が 0.1 を超えたセル更新の数(ランク局所の累計)
    integer :: ncap = 0              ! 上限で浮遊砂を河床へ移したセル更新の数(ランク局所の累計)
    real :: cstep = 0.0              ! calc_suspend の直近の更新で 0.1 を超えたセルの最大の hs/vh(なければ 0)
    real :: cdil = 0.0               ! 計算を通した最大の hs/vh(ランク局所)
    real :: tdil = 0.0               ! その時刻 (s)
    integer :: f_wash = 0            ! 斜面浸食(0:無効, 1:有効。f_suspend 必須)
    real :: wkr = 0.0                ! 雨滴侵食係数(無次元)
    real :: wkf = 0.0                ! 面状侵食係数 (m/s)
    real :: wtausc = 0.05            ! 面状侵食の限界無次元掃流力 τ*c
    integer :: f_splash = 0          ! 乾式斜面侵食(0:無効, 1:有効。§48)
    real :: skr = 0.0                ! 雨滴侵食係数(無次元)
    real :: sca = 0.0                ! 雨滴項の凹地形増幅長 (m)
    real :: skt = 0.0                ! サブグリッドリル侵食係数(無次元)
    real :: scb = 0.0                ! リル項の凹地形増幅長 (m)
    real :: shexp = 1.0              ! リル項の勾配べき指数
    real :: sdzmax = 0.0             ! 1セル・1更新の侵食上限 (m)(0=無効)
    real :: slc = 0.0                ! κ の相関長 ℓ (m)(0 = 格子ラプラシアン。§48.3)
    real :: szbase = -9999.0         ! 侵食基準面 (m)(-9000 以下 = なし)
    integer :: ssgrad = 1            ! 勾配の評価(1: 最急降下 = 既定, 0: 中央差分。§48.4)
    real :: sksat = 0.0              ! 凹地形増幅の飽和曲率 κ_s (1/m)(0 = 飽和なし。§48.6)
    integer :: snst = 0              ! 水平層理の層数(0 = 層理なし。§48.5)
    real, allocatable :: sstz(:)     ! 層の下端標高 (m)(昇順。snst > 0 のみ確保)
    real, allocatable :: sstf(:)     ! 層の侵食性倍率(0 = 削れない硬層)
    integer :: f_debris = 0          ! 土石流 E-D(0:無効, 1:有効。f_suspend と排他)
    real :: db_tanphi = 0.0          ! tan(内部摩擦角)
    real :: db_delte = 0.0           ! 侵食速度係数 δe
    real :: db_deltd = 0.0           ! 堆積速度係数 δd
    real :: db_cstar = 0.0           ! 河床の充填濃度 C* = 1 - λ(fluv_porosity から導出)
    integer :: f_dbstop = 0          ! 停止条件の切替(0:なし, 1:低速凝集)
    real :: db_vstop = 0.0           ! 停止判定の速度閾値 (m/s)
    real :: db_wstop = 0.0           ! 低速凝集の河床転換レート (m/s)
    integer :: f_dbres = 0           ! 抵抗則(0:マニング, 1:クーロン+マニング,
                                     !   2:江頭構成則, 3:高橋・中川1991,
                                     !   4:Voellmy, 5:一定停止応力。実体は
                                     !   m_swflow_enc(set_debris で通知))
    integer :: f_dbed = 1            ! E-D 式(0:交換なし(等価流体),
                                     !   1:高橋型平衡濃度緩和, 2:江頭・芦田1992,
                                     !   3:高橋・中川1991, 4:速度比例連行(雪崩),
                                     !   5:Hungr の連行則 E = E_r・h_t・|V|。§129)
    real :: db_er = 0.0              ! Hungr の連行則の成長率 E_r (1/m。f_dbed = 5)
    real :: db_hent = 0.0            ! 連行する流動深の下限 (m。f_dbed = 4・5。0 = 下限なし)
    integer :: f_dbmom = 0           ! 侵食・連行で加わる質量の運動量(0:流速を持って加わる,
                                     !   1:静止から加速する分を数える。s%dbmr と対。§129)
    real :: db_d50v = 0.0            ! 代表粒径 (m)(f_dbres=2)
    real :: db_erest = 0.0           ! 粒子の反発係数 e(f_dbres=2)
    real :: db_cmin = 0.0            ! 江頭層流則の濃度下限(f_dbres=2)
    real :: db_mu = 0.0              ! Voellmy 摩擦係数 μ(f_dbres=4)
    real :: db_xi = 0.0              ! Voellmy 乱流係数 ξ (m/s²)(f_dbres=4)
    real :: db_tauy = 0.0            ! 一定停止応力 τ_y (Pa)(f_dbres=5)
    integer :: f_dbcurv = 0          ! 曲率項(降伏項の垂直応力に遠心加速度を算入。
                                     !   実体は m_swflow_enc。§28.10)
    integer :: f_dbwet = 0           ! 間隙水の連行(0:無視, 1:飽和床の連行, 2:gwflow 併用の間隙水,
                                     !   3:2 + 保持水 λ − sy0 の授受。§28.17)
    real :: db_lamsb = 0.0           ! λ・s_b(前計算。連行水深 = λ・s_b・|Δz|)
    real :: db_wret = 0.0            ! 保持水 w_r = λ − sy0(f_dbwet = 3。土と一緒に動く暗黙の間隙水)
    integer :: f_dbunsat = 0         ! 不飽和床の侵食式(f_dbed = 3。0:飽和床の式だけ, 1:不飽和のセルは式(10)。§28.18)
    real :: db_kuns = 0.0            ! 不飽和床の侵食式の K / s(前計算。s = 土粒子の水中比重)
    logical :: db_unsat0 = .false.   ! 地下水計算なしのときの河床の状態(db_satbed < 1 なら不飽和)
    integer :: f_dbimm = 0           ! 緩い勾配の掃流状集合流動(f_dbed = 3。0:石礫型の式を全勾配で,
                                     !   1:平衡濃度 6.7 c∞² と掃流状集合流動の堆積速度式。§28.18)
    real :: db_deltdi = 0.0          ! 掃流状集合流動の堆積速度係数 δ'd(f_dbimm = 1)
    integer :: f_dbsel = 0           ! 土石流の式の侵食を動ける粒径階に限る(f_dbed = 3 と f_bedmix。0:粒径を選ばない,
                                     !   1:動ける粒径階だけ(粒径階ごとの侵食速度 i K3 F_k。式の印字どおり),
                                     !   2:同(i F_k。本文のかさの侵食速度 i K3 に合わせた形)。段 2c-4。§143)
    real :: db_seltan = 0.03         ! 同、型を分ける流動面の勾配(これ以下のセルは掃流の型 = 限界掃流力の判定、
                                     !   超えるセルは流動深の判定)
    integer :: f_release = 0         ! 瞬時流動化(0:無効, 1:有効 = fn_dbinit 指定)
    real :: db_reltime = 0.0         ! 流動化の発生時刻 (s)
    real :: db_relsat = 1.0          ! 崩壊土塊の飽和度(gwflow 無効時のみ使用)
    integer :: f_slide = 0           ! 無限長斜面安定判定(0:無効, 1:判定+流動化,
                                     !   2:判定のみ = Fs 診断・危険度マップ用。§28.9)
    real :: sl_c = 0.0               ! 有効粘着力 c' (Pa)
    real :: sl_tanphi = 0.0          ! tan(せん断抵抗角 φs)
    real :: sl_gamma = 0.0           ! 飽和単位体積重量 γt (N/m3)
    integer :: f_slide_seep = 0      ! 安全率の駆動に浸透力を全水頭の勾配で入れる(0:無効, 1:有効。§28.19)
    integer :: f_slide_wet = 0       ! 間隙水圧がなくても Fs < 1 のセルは流動化しない(0:無効, 1:有効。同上)
    integer :: f_slide_noflow = 0    ! 濃い混合体(C >= db_cmin)が載り、載っている土砂が判定する層に比べて
                                     !   薄くないセルを判定しない(0:無効, 1:有効。f_slide を使うときの既定
                                     !   は 1。同上・§28.24・§136)
    real :: sl_dmax = 0.0            ! 判定・流動化する深さの上限 (m。slide_dmax。0 = 全層。同上)
    integer :: f_wthr = 0            ! 基岩風化=土層生成(0:無効, 1:有効。§32)
    real :: wp0 = 0.0                ! 裸岩生成速度 (m/s。mm/kyr から換算)
    real :: wsdstar = 0.0            ! 生成の減衰深 sd* (m)
    real :: wsdinv = 0.0             ! 1 / sd*
    real, allocatable :: wmap(:,:)   ! 土層生成速度の倍率(fn_wthr。帯±ハロ。指定時のみ確保。§89.13)
    integer :: f_uplift = 0          ! 隆起(0:無効, 1:有効。§32)
    real :: uprate = 0.0             ! 隆起速度 (m/s。mm/yr から換算)
    real, allocatable :: upmap(:,:)  ! 隆起速度の倍率(fn_uplift。帯±ハロ。指定時のみ確保。§89)
    integer :: f_rockinc = 0         ! 流水による岩盤下刻(0:無効, 1:有効。§89)
    integer :: f_dissol = 0          ! 石灰岩の溶食(0:無効, 1:有効。§86)
    integer :: f_bedslide = 0        ! 動く底層(0:無効, 1:有効。landslide_tsunami_plan.md)
    integer :: f_berode = 0          ! 側岸侵食(0:無効, 1:有効。§84.4)
    integer :: f_repose = 0          ! 安息角崩落(0:無効, 1:有効。§84.4)
    integer :: f_fixation = 0        ! 定着(0:無効, 1:有効。§84.6)
    integer :: f_wave_long = 0       ! 波浪による沿岸漂砂(0:無効, 1:有効。fn_wave。§84.15)
    integer :: f_rockfall = 0        ! 崩落と崖錐(0:無効, 1:有効。§48.7)
    integer :: f_bedfines = 0        ! 河床の細粒分の帳簿(0:無効, 1:有効。§84.10)
    integer :: f_bedmix = 0          ! 混合粒径(0:無効, 1:有効。§84.19、docs/mixed_sediment_plan.md)
    integer :: f_wfsed = 0           ! 波浪場による攪拌と輸送(0:無効, 1:有効。段 W4。§90)
    integer :: f_wfsed_turb = 0      ! 砕波の乱れによる攪拌(0:なし, 1:波平均の乱れ。§90)
    integer :: f_wfswash = 0         ! 遡上域の輸送(0:なし, 1:あり。§90.21)
    real :: bs_r = 0.0               ! 浮力比 r = ρw/ρs
    integer :: f_bsres = 1           ! 底層の抵抗則(1:Voellmy, 2:Bingham〔予約〕)
    real :: bs_mu = 0.0              ! Voellmy 摩擦係数 μ
    real :: bs_xi = 0.0              ! Voellmy 乱流係数 ξ (m/s²)
    real :: bs_vstop = 0.0           ! 停止判定の速度閾値 (m/s)
    real :: bs_eps_s = 0.0           ! 降伏近傍の線形化幅(無次元勾配)
    real :: bs_cfl = 0.4             ! サブサイクルの安全係数
    integer :: bs_nsubmax = 10000    ! サブサイクル数の上限
    real :: bs_reltime = 0.0         ! 底層の発火時刻 (s)
    real :: bs_hplunge = 0.0         ! 混合体 hs → 底層 hb の引き渡し滞水深 (m。0 = なし)
    integer :: bs_nstop = 1          ! 固定に要する低速の連続 tick 数(= bs_tstop/dtw。1 = 即時)
    integer :: f_bsplunge = 0        ! 引き渡し判定の水深(0: 現在の h、1: 静水深 = eref − z)
    integer :: f_bsvplunge = 0       ! 引き渡しの速度条件(0: なし、1: 混合体速度 ≤ 底層の終端速度)
    logical :: initialized = .false.
    ! --- 各過程の私有状態と共有作業領域(親のモジュール変数から成分へ移した。
    !     submodule は引数 gm 経由で参照する。nesting_plan.md §3.2 A 群) ---
    type(t_creep) :: crp             ! 斜面クリープ
    type(t_fluvial) :: flv           ! 掃流砂
    type(t_secflow) :: sec           ! 平衡二次流の係数 N*・|r| の上限・最小流速(掃流砂の向きの補正 f_secflow が
                                     !   使う。r の評価は m_secflow の secflow_ratio。§84.3)
    type(t_debris) :: dbr            ! 土石流 E-D
    type(t_splash) :: spl            ! 乾式斜面侵食
    type(t_wetlw) :: wlw             ! 湿潤侵食の剥離深の横方向拡散(§84.16)
    type(t_bedslide) :: bsl          ! 動く底層(地滑り津波)
    type(t_bank) :: bnk              ! 側岸侵食・安息角崩落
    type(t_fixation) :: fix          ! 定着
    type(t_rockfall) :: rf           ! 崩落と崖錐
    type(t_fines) :: fin             ! 河床の細粒分の帳簿
    type(t_bedmix) :: bmx            ! 混合粒径(粒径階 × 交換層・下層)
    type(t_dissol) :: dis            ! 石灰岩の溶食
    type(t_rockinc) :: rk            ! 流水による岩盤下刻
    type(t_wave) :: wav              ! 波浪による沿岸漂砂
    type(t_wfsed) :: wfs             ! 波浪場による攪拌と輸送
    type(t_wfswash) :: sws           ! 遡上域の輸送
    type(t_gmwork) :: wrk            ! 共有スクラッチ(require_work が確保)
  end type

  ! プロセス私有の作業領域(単一インスタンス前提。developer.md §12。
  ! t_geomorph は calc に intent(in) で渡るため、スクラッチは
  ! m_gwflow_lateral の glt と同じモジュール私有に置く)

  ! プロセス実装(init/calc)は submodule に分割(m_geomorph_creep /
  ! m_geomorph_fluvial / m_geomorph_suspend。m_swflow_enc の adv/bc/channel と
  ! 同じコード分割用途)。親に残るのは型・定数・共有作業領域・配線
  ! (init/calc の分配)・setup_sd・require_work・dispose。
  ! 注意(§13): submodule 内では contained を使わない(nvfortran の
  ! 二段ホスト結合不具合)。dcp 等の use 経由の名前は submodule 側で
  ! 直接 use する
  interface
    module subroutine init_creep(gm, p, g)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
    end subroutine
    module subroutine calc_creep(gm, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine init_fluvial(gm, p, g, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine calc_fluvial(gm, p, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine init_suspend(gm, p, b, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_boundary), intent(inout) :: b
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    ! 平衡二次流の係数 sec_nstar・sec_rmax・sec_vmin・sec_sat の検査と設定(gm%sec。掃流砂の向きの補正
    ! f_secflow と浮遊砂の二次流の輸送 susp_secflow が共用する。実装は m_geomorph_fluvial。§182・§183)
    module subroutine set_secflow_coef(gm, list, flag)
      type(t_geomorph), intent(inout) :: gm
      type(t_list_geomorph), intent(in) :: list
      character(len=*), intent(in) :: flag
    end subroutine
    module subroutine calc_suspend(gm, p, g, s, dtw)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dtw
    end subroutine
    module subroutine init_wash(gm, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine calc_wash(gm, p, g, s, dtw)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dtw
    end subroutine
    module subroutine init_wetlw(gm, g, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine spread_wet(gm, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine init_splash(gm, g, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine eval_splash(gm, p, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine apply_splash(gm, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine init_debris(gm, p, g, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine init_debris_state(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine dispose_debris(gm, p, g, s)
      type(t_geomorph), intent(in) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    module subroutine calc_debris(gm, p, g, s, dtw)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dtw
    end subroutine
    module subroutine release_debris(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine init_bedslide(gm, p, g, s, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine release_bedslide(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine calc_bedslide(gm, g, s, dtw)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dtw
    end subroutine
    module subroutine dispose_bedslide(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    ! 共有スクラッチの確保口(実装は m_geomorph_creep 側。gfortran は
    ! private なモジュール手続きをローカルシンボルにするため、submodule
    ! から呼ぶ手続きは分離インターフェース+submodule 実装にする)
    module subroutine require_work(gm, g)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
    end subroutine
    ! 共有エッジ流量 wrk%q の適用(供給量制限 → 発散 → z・sd の共動更新。
    ! 実装は m_geomorph_fluvial。fluvial と bank(崩落)が共用する)
    module subroutine apply_edge_flux(gm, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    ! 区間流入の掃流砂源泉 inflow_qb(m_geomorph_fluvial。§84.9)
    module subroutine apply_bedfeed(gm, g, s, b, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_boundary), intent(in) :: b
      real, intent(in) :: dts
    end subroutine
    ! 側岸侵食・安息角崩落(m_geomorph_bank。§84.4)
    module subroutine init_bank(gm, p, g, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine bank_edge_pass(gm, p, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine calc_repose(gm, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    ! 波浪による沿岸漂砂(m_geomorph_wave。§84.15)
    module subroutine init_wave(gm, p, g, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_list_wave), intent(in) :: list
    end subroutine
    module subroutine calc_wave_longshore(gm, p, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine dispose_wave(gm, p)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
    end subroutine
    ! 遡上域の輸送(m_geomorph_swash。§90.21)
    module subroutine init_wfswash(gm, s, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_state), intent(inout) :: s
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine calc_wfswash(gm, p, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine dispose_wfswash(gm)
      type(t_geomorph), intent(inout) :: gm
    end subroutine
    ! 崩落と崖錐(m_geomorph_rockfall。§48.7)
    module subroutine init_rockfall(gm, p, g, s, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine calc_rockfall(gm, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine dispose_rockfall(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    ! 定着(m_geomorph_fixation。§84.6)
    module subroutine init_fixation(gm, p, g, s, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine update_fixation(gm, p, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine dispose_fixation(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    ! 河床の細粒分の帳簿(m_geomorph_fines。§84.10)
    module subroutine init_fines(gm, p, g, s, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine init_dissol(gm, p, g, s, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine accum_dissol_rain(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine calc_dissol(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine dispose_dissol(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    module subroutine m_geomorph_dissol_gwcheck(gm, infil_ok, recharge_ok, inlet_ok)
      type(t_geomorph), intent(in) :: gm
      logical, intent(in) :: infil_ok, recharge_ok, inlet_ok
    end subroutine
    module subroutine dispose_fines(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    ! 細粒分の利用可能率 f = min(1, sf / min(L_a, sd))(浮遊砂の浸食・掃流砂への同伴・
    ! 斜面浸食が共用。実装は m_geomorph_fines。§84.10・§84.20)
    module pure function fines_avail(fin, sf, sd) result(f)
      type(t_fines), intent(in) :: fin
      real, intent(in) :: sf, sd
      real :: f
    end function
    ! 混合粒径(m_geomorph_bedmix。§84.19、docs/mixed_sediment_plan.md)。無効時は呼ばない
    module subroutine init_bedmix(gm, p, g, s, b, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_boundary), intent(in) :: b
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine dispose_bedmix(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    ! 掃流砂の 1 ステップの混合粒径版(calc_fluvial の先頭から分ける。有効掃流力・組成からの D84 の抵抗分割・
    ! 上り段差の掃流力の上限・辺の水の流量に沿う配分を分岐で含む。§121・§122・§152)
    module subroutine calc_fluvial_bmix(gm, p, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    ! 浮遊砂の E-D 交換の混合粒径版(f_suspend と f_bedmix。粒径階 1 と交換層の行き来。calc_suspend の写し。§122)
    module subroutine calc_suspend_bmix(gm, p, g, s, dtw)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dtw
    end subroutine
    ! 土石流との併用(f_debris と f_bedmix。段 2c-1。§139): 河床との交換と流動化の組成を、粒径階ごとの土砂柱
    ! s%hsk と交換層・下層の間で出し入れする。calc_debris・slide_pass2・release_debris の命令列は変えず、
    ! 呼び出しの鉤だけを置く(判定はループの外)。無効時は呼ばない
    module subroutine debris_exchange_bmix(gm, g, s)      ! 侵食・堆積(calc_debris のパス 1 の後・パス 2 の前)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine debris_exchange_bmix_sel(gm, p, g, s)  ! 同、動ける粒径階だけを侵食する写し(f_dbsel = 1・2。§143)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine debris_slide_bmix(gm, g, s)         ! 斜面安定判定の流動化(slide_pass2 の前)と組成のハロの同期
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    module subroutine debris_release_bmix(gm, g, s)       ! 瞬時流動化(release_debris の発火の中、適用の前)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    ! 崩落と崖錐の適用の混合粒径版(柱の上から交換層 → 下層 → 基岩の順に取り去った組成で運ぶ。段 2b。§123)
    module subroutine apply_rockfall_bmix(gm, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    ! エッジ流量の適用の混合粒径版(粒径階ごとの供給量制限 → 発散 → z・sd と交換層・下層の更新)。
    ! with_classes = .true. は掃流砂(粒径階ごとの流束 bmx%qk + 等移動度の wrk%q)、.false. は崩落(wrk%q だけ)。
    ! p は掃流砂の呼び出しだけが渡す(容量給砂を制限の後に作る。§123.7)
    module subroutine apply_edge_flux_bmix(gm, g, s, dts, with_classes, p)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
      logical, intent(in) :: with_classes
      type(t_sysparam), intent(in), optional :: p
    end subroutine
    ! 区間流入の粒径階ごとの給砂(b%qbink)を流入セルの河床へ
    module subroutine apply_bedfeed_bmix(gm, g, s, b, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_boundary), intent(in) :: b
      real, intent(in) :: dts
    end subroutine
    ! 流水による岩盤下刻(m_geomorph_rockinc。§89)
    module subroutine init_rockinc(gm, p, g, s, list)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      type(t_list_geomorph), intent(in) :: list
    end subroutine
    module subroutine calc_rockinc(gm, p, g, s, dts)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts
    end subroutine
    module subroutine dispose_rockinc(gm, p, g, s)
      type(t_geomorph), intent(inout) :: gm
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
    end subroutine
    ! 被覆の利用可能率 1 − exp(−h·hsinv)(小さい引数で桁落ちしない形。掃流砂の
    ! 供給側にも掛けるので fluvial からも呼ぶ。実装は m_geomorph_rockinc)
    module pure function rock_avail(h, hsinv) result(f)
      real, intent(in) :: h, hsinv
      real :: f
    end function
    ! 露出率を厳密に積分した 1 更新の岩盤の侵食厚 B = H* ln(1 + (E dts/H*) e^{−h/H*})
    ! (流水の剥離と同じ伝播子。土石流の項(§89.18)が calc_debris から呼ぶ。実装は
    ! m_geomorph_rockinc)
    module pure function rock_cover_inc(edt, h, hstar, hsinv) result(b)
      real, intent(in) :: edt, h, hstar, hsinv
      real :: b
    end function
    ! 分布ファイル(全域の行列)を rank0 が読み帯±ハロへ配る(方式 2。値の検査は
    ! 呼び出し側。実装は m_geomorph_rockinc。fn_rock・fn_uplift・fn_wthr が使う)
    module subroutine read_cellmap(p, g, fn, a)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      character(len=*), intent(in) :: fn
      real, intent(inout) :: a(dcp%ish:, dcp%jsh:)
    end subroutine
  end interface

contains

!----------------------------------------------------------------------
! パラメータの既定値の適用と採用値の表示(developer.md §62)
!   未指定(val == unset。通常 0)なら def を採用し、採用値を必ず 1 行
!   表示する(既定なら "(default)" を付ける — 物性値を黙って使わない)。
!   submodule の各 init が「そのプロセスで必要な値」だけに対して呼ぶ。
!   値域の検証は呼び出し側で従来どおり行う(明示された不正値は停止)。
!   実体は m_util の param_default(§64。本関数は接頭辞 "geomorph" を
!   与える薄い包み。submodule から呼ぶため public のまま)
!----------------------------------------------------------------------
function gm_param(name, val, def, unit, unset) result(eff)
  character(len=*), intent(in) :: name     ! namelist 名(表示用)
  real, intent(in) :: val                  ! namelist の値
  real, intent(in) :: def                  ! 未指定時の既定値
  character(len=*), intent(in) :: unit     ! 単位(先頭に空白。無次元は "")
  real, intent(in), optional :: unset      ! 未指定の番兵(省略時 0.0)
  real :: eff
  eff = param_default("geomorph", name, val, def, unit, unset)
end function


!----------------------------------------------------------------------
! 波・流れの最大の無次元底面せん断 τ*_max(Soulsby 1997 式 69・70。段 W4。§90)
!   τ*_w = ½ f_w u_w²/(s g d)、f_w = min(1.39 (A/z0)^−0.52, 0.3)(粗面乱流の式 62a。
!   上限 0.3 は小さな A での Swart 1974 の値)、
!   τ*_m = τ*_c [1 + 1.2 (τ*_w/(τ*_c + τ*_w))^3.2](流れの向きの平均)、
!   τ*_max = √((τ*_m + τ*_w |cos φ|)² + (τ*_w sin φ)²)(波の周期内の最大)。
!   波がなければ(u_w ≤ 0 か A ≤ 0)τ*_max = τ*_c(呼び出し側の値をそのまま返す)
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! 流砂量式に渡す τ* に掛ける有効掃流力の比(f_fluvial・f_berode・f_rockinc の容量が共用)
!   抵抗分割なし: fluv_taufac(既定 1.0。1.0 の乗算は厳密に不変)
!   抵抗分割あり(f_taupart = 1): φ(h) = (1 + (a1/a2)² (h/D84)^(−5/3))^(−e/2)。
!   Ferguson (2007) の VPE √(8/f_tot) = a1 a2 x/√(a1² + a2² x^(5/3)) と基準の抵抗
!   √(8/f0) = a1 x^(1/6)(a1 = 6.5、a2 = 2.5、x = h/D84)の比 (f0/f_tot)^(e/2)
!   (Rickenmann & Recking 2011 式 (32)、Nitsche ら 2011 式 (26)。developer.md §89.30)
!----------------------------------------------------------------------
pure function taufac_h(flv, hh) result(f)
  type(t_fluvial), intent(in) :: flv
  real, intent(in) :: hh
  real :: f
  if (flv%taupart) then
    f = (1.0 + flv%tpc * (hh * flv%d84inv)**(-5.0/3.0))**(-flv%tpe)
  else
    f = flv%taufac
  end if
end function

!----------------------------------------------------------------------
! 自由流出・放射の辺の面での、流砂の向きの補正の成分(外向きが正。単一粒径と混合粒径が共用。§152.14)
!   内部の辺では、流砂の向きに二次流の項と河床勾配の項 −γ ∇z が入る(calc_fluvial の dirp − ue/vve)。面にも同じ成分を
!   入れないと、出口の辺だけが内部の辺より少なく運び、急な川では出口から堆積が上流へ広がる(§152.12)。
!   河床勾配の項: 辺の法線の向きに 1 つ内側のセルとの勾配(外にも同じ勾配の河床が続くとみなす。側方 Neumann の辺の
!   neumann_bed_pass と同じ考え)の、面の向きの成分。辺に沿う勾配の分は、両側の斜めの面で打ち消し合うので入れない。
!   内側のセルが掃流砂の通わない相手(inner_slope)なら 0。二次流の項: 自セルの値。独自
!   (ut, vt) は砂を運ぶ流速の向き(流速 / 速さ)、gam は γ。通過幅の係数は呼び出し側が掛ける
!----------------------------------------------------------------------
pure function outface_dir(flv, p, g, s, i, j, in, jn, k, ut, vt, gam) result(c)
  type(t_fluvial), intent(in) :: flv
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, in, jn, k
  real, intent(in) :: ut, vt, gam
  real :: c
  c = 0.0
  if (flv%f_sec) c = flv%rsec(i,j) * (ut * flv%ey(k) - vt * flv%ex(k))
  if (.not. flv%f_slope) return
  if (in < 1) then                    ! 西の辺: 1 つ内側は東のセル
    c = c + gam * inner_slope(i+1, j) / g%dx * abs(flv%ex(k))
  else if (in > dcp%nx_g) then        ! 東
    c = c + gam * inner_slope(i-1, j) / g%dx * abs(flv%ex(k))
  end if
  if (jn < 1) then                    ! 北
    c = c + gam * inner_slope(i, j+1) / g%dy * abs(flv%ey(k))
  else if (jn > dcp%ny_g) then        ! 南
    c = c + gam * inner_slope(i, j-1) / g%dy * abs(flv%ey(k))
  end if
contains
  ! 1 つ内側のセルとの河床の高さの差(正 = 外へ下る)。掃流砂の通わない相手なら 0
  pure function inner_slope(ii, ji) result(dz)
    integer, intent(in) :: ii, ji
    real :: dz
    dz = 0.0
    if (ii < 1 .or. ii > dcp%nx_g .or. ji < 1 .or. ji > dcp%ny_g) return
    if (g%x(ii,ji) <= 0) return
    if (g%sw(ii,ji) > 0) return
    if (s%h(ii,ji) <= p%dd) return
    if (g%bank_active) then
      if ((g%rw(ii,ji) > 0) .neqv. (g%rw(i,j) > 0)) return
    end if
    if (s%z(i,j) >= s%z(ii,ji) + s%h(ii,ji)) return      ! 内側から端のセルへ運べない段(内部の辺の河岸面の遮断と同じ)
    dz = s%z(ii,ji) - s%z(i,j)
  end function
end function

!----------------------------------------------------------------------
! 上り段差の掃流力の上限(§152.2。掃流砂の辺の流砂量の全経路が共用)
!   辺の水理量は両セルの平均なので、深く遅いセルと、その地盤から深いセルの水深の半分より
!   高い段の上の浅く速いセルの間(ダムの越流部の手前の深い池など)では、平均の流速・水深が
!   深いセルの河床に大きな掃流力を与え、砂礫が段の面を駆け上がった。流れ(両セル平均の
!   法線流速 ue。正 = c → n)が段を上る向きの辺では、供給側セル自身の流速・水深で求めた
!   τ* を返す(呼び出し側が min で頭打ちにする = 減らすだけ)。段でない辺・流れのない辺は
!   huge を返す(min の値は厳密に不変)。段の高さの閾値(供給側の水深の 0.5 倍)は独自の選択。
!   粗度 rne と粒径 d は呼び出し側の値(混合粒径は d = 1 で粒径によらない部分 τ* × d を返す)。
!   斜面に沿うせん断の補正(§93)は呼び出し側が両方に同じ比を掛ける
!----------------------------------------------------------------------
pure function step_cap_tau(flv, zc, zn, hc, hn, vc, vn, ue, rne, sgrav, d, dv) result(t)
  type(t_fluvial), intent(in) :: flv
  real, intent(in) :: zc, zn               ! 地盤高(c = 中心、n = 近傍)
  real, intent(in) :: hc, hn               ! 水深
  real, intent(in) :: vc, vn               ! 流砂量式に使う流速の大きさ(各セル自身の値)
  real, intent(in) :: ue                   ! 両セル平均の法線流速(正 = c → n)
  real, intent(in) :: rne                  ! 粗度(呼び出し側の辺の値)
  real, intent(in) :: sgrav, d             ! 水中比重・粒径(混合粒径は 1)
  real, intent(in) :: dv                   ! 極浅水深での τ* の発散を防ぐ水深の下限
  real :: t, hs
  t = huge(1.0)
  if (ue > 0.0) then
    if (zn - zc > 0.5 * hc) then
      hs = max(hc, dv)
      t = taufac_h(flv, hs) * rne**2 * vc**2 / (sgrav * d * hs**(1.0/3.0))
    end if
  else if (ue < 0.0) then
    if (zc - zn > 0.5 * hn) then
      hs = max(hn, dv)
      t = taufac_h(flv, hs) * rne**2 * vn**2 / (sgrav * d * hs**(1.0/3.0))
    end if
  end if
end function

!----------------------------------------------------------------------
! 辺の水の流量に沿う配分(fluv_route = 1)で、流砂量を割る単位幅流量 q_w (m2/s)(§152.8)
!   両側のセルの単位幅流量の大きさの平均。辺の流砂量 q_b Q_k / q_w は、定常の一様でない流れ(水深が流れの向きに
!   変わる所)でも q_b × 水の通る幅になる。両セルの平均の水深と平均の流速の積は、水深が流れの向きに変わる所で
!   実際の単位幅流量より大きく(深いほうの水深と速いほうの流速を掛けるため)、砂を少なく運ぶ。
!   辺の流量と釣り合わないほど小さい平均では割らない: 水がその辺だけを通るときのセルの単位幅流量を下限にする
!----------------------------------------------------------------------
pure function route_q(qa, qb, qw, rq) result(q)
  real, intent(in) :: qa, qb       ! 両側のセルの単位幅流量の大きさ (m2/s)(開いた面では、どちらも自セルの値)
  real, intent(in) :: qw           ! 辺の水の流量 (m3/s)
  real, intent(in) :: rq           ! 下限の係数(flv%rq)
  real :: q
  q = max((qa + qb) / 2, abs(qw) * rq, tiny(1.0))
end function

!----------------------------------------------------------------------
! 幹の後流の乱れが辺の無次元掃流力に足す分 c_t U²/(s g d)(fn_vegturb。§208。掃流砂の内部の辺の全経路が共用)
!   c_t は両セルの平均、U は流砂量式に使う辺の流速 vve(両セルの流速の大きさの平均)。粗度による分(taufac_h の
!   係数・step_cap_tau の頭打ちを適用した値)とは別の量として足す。上り段差の上限(fluv_stepcap = 1)が
!   働く辺では、step_cap_tau と同じ段の判定で、供給側セル自身の値で頭打ちにする。粒径 d は呼び出し側の値
!   (混合粒径は 1 で、粒径によらない部分 τ* × d を返す)
!----------------------------------------------------------------------
pure function vegturb_tau_e(gm, gg, s, i, j, in, jn, vve, ue, d) result(t)
  type(t_geomorph), intent(in) :: gm
  real, intent(in) :: gg                   ! 重力加速度 (m/s2)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, in, jn      ! 辺の両側のセル
  real, intent(in) :: vve                  ! 辺の流速の大きさ (m/s)
  real, intent(in) :: ue                   ! 両セル平均の法線流速(正 = (i,j) → (in,jn))
  real, intent(in) :: d                    ! 粒径 (m)(混合粒径は 1)
  real :: t
  t = (gm%ct(i,j) + gm%ct(in,jn)) / 2 * vve**2
  if (gm%flv%stepcap) then
    if (ue > 0.0) then
      if (s%z(in,jn) - s%z(i,j) > 0.5 * s%h(i,j)) t = min(t, gm%ct(i,j) * s%vv(i,j)**2)
    else if (ue < 0.0) then
      if (s%z(i,j) - s%z(in,jn) > 0.5 * s%h(in,jn)) t = min(t, gm%ct(in,jn) * s%vv(in,jn)**2)
    end if
  end if
  t = t / (gm%sgrav * gg * d)
end function

!----------------------------------------------------------------------
! 木の流出と倒伏(fn_vegloss。§208)で抵抗が減ったセルの、幹の後流の乱れの係数 c_t を減らす
!   後流の乱れのエネルギーは (C_D φ/(1 − φ))^(2/3) に比例する(Tanino と Nepf 2008)。樹林の φ は小さく 1 − φ の
!   変化は無視できるので、C_D·a に掛ける割合 F = s%vgf に対して c_t = c_t0·F^(2/3) とする。すべての木が立っている
!   セル(F = 1)は与えた値のまま。s%vgf はハロまで交換済み(m_vegloss。判定は前のステップの末尾の値)
!----------------------------------------------------------------------
subroutine vegturb_follow_loss(gm, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_state), intent(in) :: s
  integer :: i, j
  if (.not. allocated(gm%ct0)) allocate(gm%ct0, source = gm%ct)
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, gm, s)
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (s%vgf(i,j) < 1.0) gm%ct(i,j) = gm%ct0(i,j) * s%vgf(i,j)**(2.0/3.0)
    end do
  end do
  !$omp end parallel do
end subroutine

!----------------------------------------------------------------------
! 抵抗分割の係数 φ(h) を、セルごとの D84 で求める(taufac_h の抵抗分割の式。混合粒径の組成からの D84 の
!   分岐で calc_fluvial_bmix が呼ぶ。§122)
!----------------------------------------------------------------------
pure function taupart_phi(flv, hh, d84) result(f)
  type(t_fluvial), intent(in) :: flv
  real, intent(in) :: hh, d84
  real :: f
  f = (1.0 + flv%tpc * (hh / d84)**(-5.0/3.0))**(-flv%tpe)
end function

!----------------------------------------------------------------------
! 芦田・道上 (1972) の有効掃流力(f_taupart = 2。§121)で掃流砂量に掛ける比 (u*e/u*)^3
!   原典 式 (11): U/u*e = 6.0 + 5.75 log10{R/(d(1 + 2τ*))}(式 (7) の対数則と相当粗度
!   ks = d(1 + 2τ*) の式 (9)。水深平均の 2 次元では R を水深 h とする)。u* はマニング閉じ
!   (u*^2 = g n^2 U^2 / h^(1/3))なので (u*e/u*)^2 = h^(1/3) / (g n^2 D^2)、D は式 (11) の右辺。
!   式 (23)・(32) で τ*e が入るのは先頭の τ*^(3/2) だけで、閾値の 2 因子は全 τ* のまま。
!   よって流砂量に (u*e/u*)^3 を掛ける形になる(τ* に比を掛ける taufac_h とは別)。
!   u*e > u* は u*e = u* で頭打ち(Upper Regime の式 (38) は u*e = u*)。h/ks が小さく D <= 0 の
!   所も頭打ちと同じ扱い(比 1)。混合粒径は d に d_m を渡す(原典は一様砂の式。§121)
!----------------------------------------------------------------------
pure function taueff_fac(gg, rn, hh, taus, d) result(f)
  real, intent(in) :: gg               ! 重力加速度 (m/s2)
  real, intent(in) :: rn               ! マニングの粗度係数(τ* と同じ値)
  real, intent(in) :: hh               ! 水深 (m)
  real, intent(in) :: taus             ! 全掃流力の τ*(粒径 d で無次元化)
  real, intent(in) :: d                ! 粒径 (m)(混合粒径は d_m)
  real :: f, den, r
  f = 1.0
  if (rn <= 0.0 .or. d <= 0.0) return
  den = 6.0 + 5.75 * log10(hh / (d * (1.0 + 2.0 * taus)))
  if (den <= 0.0) return
  r = hh**(1.0/3.0) / (gg * rn**2 * den**2)
  if (r < 1.0) f = r * sqrt(r)
end function

pure function wfsed_taumax(tauc, uw, aw, cphi, z0, twc) result(tmax)
  real, intent(in) :: tauc               ! 流れの τ*_c
  real, intent(in) :: uw                 ! 底面の軌道流速の振幅 u_w = √2 u_rms (m/s)
  real, intent(in) :: aw                 ! 軌道の振幅 A (m)
  real, intent(in) :: cphi               ! |cos φ|(φ: 流れと平均波向のなす角)
  real, intent(in) :: z0                 ! 粒子粗度 z0 (m)
  real, intent(in) :: twc                ! 1/(2 s g d)
  real :: tmax, fw, tw, tm
  tmax = tauc
  if (uw <= 0.0 .or. aw <= 0.0) return
  fw = min(1.39 * (aw / z0)**(-0.52), 0.3)
  tw = twc * fw * uw * uw
  tm = tauc * (1.0 + 1.2 * (tw / (tauc + tw))**3.2)
  tmax = sqrt((tm + tw * cphi)**2 + tw * tw * (1.0 - cphi * cphi))
end function


!----------------------------------------------------------------------
! 流れ (ub, vb) と平均波向 (wx, wy) のなす角の |cos φ|(どちらかが 0 なら 0。段 W4)
!----------------------------------------------------------------------
pure function wfsed_cphi(ub, vb, wx, wy) result(c)
  real, intent(in) :: ub, vb, wx, wy
  real :: c, un, wn
  c = 0.0
  un = sqrt(ub * ub + vb * vb)
  wn = sqrt(wx * wx + wy * wy)
  if (un > 0.0 .and. wn > 0.0) c = min(abs(ub * wx + vb * wy) / (un * wn), 1.0)
end function


!----------------------------------------------------------------------
! 保持水の授受(f_dbwet = 3。developer.md §28.17)
!   土層のかさ厚の変化 dzb (m。堆積が正)に伴う保持水 w_r·dzb(w_r = λ − sy0 = gm%db_wret)を、
!   セル (i, j) の地表水と授受する。保持水は土と一緒に動く暗黙の水で、状態量を持たない
!   (Green-Ampt の水分不足量 Δθ = sy0 は、初期含水率 λ − sy0 を意味する)。
!     堆積(dzb > 0): 地表水から取る。足りなければ地下貯留 hg から(乾いた土砂が層の水を吸う)、
!                    それも足りなければ不足 def(層の平面の水深 m)を返す。呼び出し側が台帳に数える
!     侵食(dzb < 0): 地表水へ戻す(def = 0)
!   水深は層の平面のもので、地表側は河道幅セルで gw_to_h 倍(§26.1)、断面形 σ のセルは体積で
!   出し入れする(§26.2)。f_dbwet = 2 の授受(排水可能分 sy0·dzb)とは別で、呼び出し側は
!   堆積ではこちらを先に呼ぶ(保持水を先に満たし、残りの地表水で増えた容量を満たす)。
!   書き込みは自セルに閉じる(OpenMP の行ループの中から呼べる)
!----------------------------------------------------------------------
subroutine retain_exchange(gm, s, i, j, dzb, def)
  type(t_geomorph), intent(in) :: gm
  type(t_state), intent(inout) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: dzb
  real, intent(out) :: def
  real :: fwh, dwr, tk, tg

  def = 0.0
  fwh = gw_to_h(s, i, j)
  dwr = gm%db_wret * dzb
  if (dzb > 0.0) then
    if (sect_cell(s, i, j)) then
      tk = min(dwr, max(sect_vh(s, i, j, s%h(i,j)), 0.0) / fwh)
      call sect_add_vh(s, i, j, -tk * fwh)
    else
      tk = min(dwr, max(s%h(i,j), 0.0) / fwh)
      s%h(i,j) = s%h(i,j) - tk * fwh
    end if
    def = dwr - tk
    if (def > 0.0) then
      tg = min(def, max(s%hg(i,j), 0.0))
      s%hg(i,j) = s%hg(i,j) - tg
      def = def - tg
    end if
  else
    if (sect_cell(s, i, j)) then
      call sect_add_vh(s, i, j, -dwr * fwh)
    else
      s%h(i,j) = s%h(i,j) - dwr * fwh
    end if
  end if
end subroutine


!----------------------------------------------------------------------
! 地形変化モジュールを初期化する
!   fn_geomorph が未指定なら何もしない(enabled = .false. のまま)。
!   g は m_geoinfo_require_sd(土層厚の遅延確保)のため inout。
!   s は s%sd への初期値転記のため inout
!----------------------------------------------------------------------
subroutine m_geomorph_init(gm, p, g, s, b)
  type(t_geomorph), intent(out) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_state), intent(inout) :: s
  type(t_boundary), intent(inout) :: b      ! 区間流入の給砂の粒径階の組成の照合(混合粒径。§84.19)と、平衡濃度
                                            !   給砂が使う平衡濃度式の係数の登録(init_suspend。§84.9・§167)に使う
  type(t_list_geomorph) :: list
  real :: wp0                          ! wthr_p0 の有効値(既定適用後。§62)
  integer :: i, j
  real :: bad(1), ctm(1)               ! 分布の検査(負値の有無、fn_vegturb の最大)

  ! 設定ファイル未指定 = 地形変化なし(デフォルトの enabled = .false.)
  if (len_trim(p%fn_geomorph) == 0) then
    ! 土砂系の危険度出力は地形変化モジュールが前提(§28.9)
    if (p%f_out_hs > 0 .or. p%f_out_dmax > 0 .or. p%f_out_dmaxt > 0) then
      call par_stop("list_sysparam: f_out_hs/f_out_dmax requires fn_geomorph with f_suspend or f_debris")
    end if
    if (p%f_out_fs > 0) then
      call par_stop("list_sysparam: f_out_fs requires fn_geomorph with f_slide")
    end if
    if (p%f_out_bmix > 0) then
      call par_stop("list_sysparam: f_out_bmix requires the mixed-size bed (f_bedmix=1 in fn_geomorph)")
    end if
    if (b%nqbclass > 0) then
      call par_stop("list_bound_inflow: inflow_qbfrac / fn_inflow_qbmix require the mixed-size bed " &
                    // "(f_bedmix=1 in fn_geomorph)")
    end if
    if (b%ncsclass > 0) then
      call par_stop("list_bound_inflow: inflow_csfrac / fn_inflow_csfrac require the mixed-size bed with debris " &
                    // "flow (f_bedmix=1 and f_debris=1 in fn_geomorph)")
    end if
    return
  end if

  ! STG は非対応(init 時コピーのため z の時間発展に追従しない)
  if (p%f_gridsystem /= 0) then
    call par_stop("list_sysparam: geomorphic change (fn_geomorph) is not supported " &
                  // "with STG (f_gridsystem=1)")
  end if

  call list_geomorph_read(p, list)

  ! --- 解釈と検証(設定ファイル由来の決定的エラーは par_stop で即停止) ---
  if (list%dt_geomorph > 0.0) then
    gm%idt_geomorph = nint(list%dt_geomorph / p%dt)
    if (gm%idt_geomorph <= 0) then
      call par_stop("list_geomorph: dt_geomorph must be >= dt")
    end if
  else
    gm%idt_geomorph = 1                          ! 毎ステップ更新
  end if

  if (list%morfac <= 0.0) then
    call par_stop("list_geomorph: morfac must be > 0")
  end if
  gm%morfac = list%morfac
  ! 加速係数を共有状態へ通知(m_glacier_init が「morfac は全プロセス共通の
  ! 1個」を検査する。§45。本 init は m_glacier_init より前に走る)
  s%geo_morfac = gm%morfac

  gm%f_creep = list%f_creep
  if (gm%f_creep > 0) then
    ! 既定 0.005 m²/yr = 1.6e-10 m²/s(斜面拡散係数の文献域 0.001〜0.05 m²/yr。
    ! 地形時間の量 — morfac と組で解釈する。§62)
    gm%creep_d = gm_param("creep_d", list%creep_d, 0.005 / yr_s, " m2/s")
    if (gm%creep_d <= 0.0) then
      call par_stop("list_geomorph: f_creep requires creep_d > 0")
    end if
    ! 8 近傍の 9 点(§96。既定 d = 1/3)。0 = 4 近傍の 5 点(2026-11-05 以前の既定と同じ経路)
    if (list%creep_diagratio < 0.0 .or. list%creep_diagratio > 1.0) then
      call par_stop("list_geomorph: creep_diagratio must be in [0, 1]")
    end if
    gm%crp%diag = list%creep_diagratio
    ! 深さ依存クリープ(§89.8。docs/mountain_stream_plan.md §5.1): 土層 sd だけが動く
    if (list%creep_hstar < 0.0) call par_stop("list_geomorph: creep_hstar must be >= 0")
    if (list%creep_hstar > 0.0) then
      gm%crp%hcinv = 1.0 / gm_param("creep_hstar", list%creep_hstar, 0.0, " m")
      call par_info("geomorph: depth-dependent creep on (the soil layer sd moves with z)")
    end if
    call init_creep(gm, p, g)
  else if (list%creep_hstar > 0.0) then
    call par_stop("list_geomorph: creep_hstar requires f_creep=1")
  end if

  gm%f_fluvial = list%f_fluvial
  ! 側方 Neumann(f_bc_* = 3)の辺の掃流砂は、辺の法線方向に 1 つ内側へ平行移動した内部のエッジの流束を境界面に写す
  ! (neumann_bed_pass。混合粒径も同じ)。法線方向に 1 セルしかない格子には写す元のエッジがなく、斜めの境界面が開境界の
  ! 扱い(流出は容量、流入は 0)のまま残って、一様な流れでも河床が全域で下がり続けるので止める(§210)
  if (gm%f_fluvial > 0) then
    if ((dcp%ny_g < 2 .and. (b%edge%btype(e_side_n) == e_bc_neumann .or. b%edge%btype(e_side_s) == e_bc_neumann)) .or. &
        (dcp%nx_g < 2 .and. (b%edge%btype(e_side_w) == e_bc_neumann .or. b%edge%btype(e_side_e) == e_bc_neumann))) then
      call par_stop("list_geomorph: f_fluvial=1 requires at least 2 cells in the direction normal to a side with " &
                    // "f_bc=3 (lateral Neumann); use walls (f_bc=0) for a grid one cell wide")
    end if
  end if
  gm%f_suspend = list%f_suspend
  gm%f_wash = list%f_wash
  gm%f_splash = list%f_splash
  gm%f_debris = list%f_debris

  ! 土石流 E-D と浮遊砂 E-D は同一の s%hs 上で動くため排他
  ! (二重計上防止。debris_plan.md §2.2)
  if (gm%f_debris > 0 .and. gm%f_suspend > 0) then
    call par_stop("list_geomorph: f_debris and f_suspend cannot be combined " &
                  // "(E-D on the same hs would be counted twice)")
  end if
  ! 浮遊砂の二次流の輸送(§182)。係数と組み合わせの検査は init_suspend
  if (list%susp_secflow < 0 .or. list%susp_secflow > 1) then
    call par_stop("list_geomorph: susp_secflow must be 0(none) or 1(equilibrium)")
  end if
  if (list%susp_secflow > 0 .and. gm%f_suspend <= 0) then
    call par_stop("list_geomorph: susp_secflow=1 requires f_suspend=1")
  end if
  ! 沈降の係数 β の決め方(§212)。組み合わせの検査と c_k は init_suspend
  if (list%f_suspbeta < 0 .or. list%f_suspbeta > 1) then
    call par_stop("list_geomorph: f_suspbeta must be 0(constant susp_beta) or 1(exponential concentration profile)")
  end if
  if (list%f_suspbeta > 0 .and. gm%f_suspend <= 0) then
    call par_stop("list_geomorph: f_suspbeta=1 requires f_suspend=1")
  end if
  ! 砂粒の粗度(§212): 掃流砂の容量を使う所と浮遊砂の巻き上げの τ* を、流れの粗度 n の代わりに min(n, n_s) で求める
  if (list%sed_rn < 0.0) call par_stop("list_geomorph: sed_rn must be >= 0 (0 = the flow roughness is used)")
  if (list%sed_rn > 0.0) then
    if (gm%f_fluvial <= 0 .and. gm%f_suspend <= 0) then
      call par_stop("list_geomorph: sed_rn requires f_fluvial=1 or f_suspend=1")
    end if
    if (list%fluv_taufac /= 1.0 .or. list%f_taupart > 0) then
      call par_stop("list_geomorph: sed_rn cannot be combined with fluv_taufac or f_taupart " &
                    // "(the shear would be partitioned twice)")
    end if
    gm%rns = list%sed_rn
    call par_info("geomorph: shear stress on the grains of the bed load and the entrained sand from the grain " &
                  // "roughness sed_rn = " // rtoa(gm%rns) // " (where it is below the flow roughness)")
  end if
  ! 幹の後流の乱れによるせん断の増し(§208): 掃流砂の辺・開境界の面と、浮遊砂の巻き上げの τ* に c_t U²/(s g d) を足す。
  ! 側岸侵食の脚部・岩盤の研磨の容量・土石流の動ける粒径階の判定・平衡濃度の給砂には足さない
  if (len_trim(list%fn_vegturb) > 0) then
    if (gm%f_fluvial <= 0 .and. gm%f_suspend <= 0) then
      call par_stop("list_geomorph: fn_vegturb requires f_fluvial=1 or f_suspend=1")
    end if
    if (list%f_wfsed > 0) then
      call par_stop("list_geomorph: fn_vegturb cannot be combined with f_wfsed yet " &
                    // "(the joint shear of waves, current and stem turbulence is not defined)")
    end if
    if (list%f_taupart == 2) then
      call par_stop("list_geomorph: fn_vegturb cannot be combined with f_taupart = 2 " &
                    // "(the effective shear is defined for the friction of the bed only)")
    end if
    gm%vtb = .true.
    allocate(gm%ct(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    call read_cellmap(p, g, list%fn_vegturb, gm%ct)
    bad(1) = 0.0
    ctm(1) = 0.0
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (.not. (gm%ct(i,j) >= 0.0)) bad(1) = 1.0          ! 負値と非数
        ctm(1) = max(ctm(1), gm%ct(i,j))
      end do
    end do
    call par_allreduce_max(bad)
    if (bad(1) > 0.0) call par_stop("list_geomorph: fn_vegturb must be >= 0: " // trim(list%fn_vegturb))
    call par_allreduce_max(ctm)
    call par_info("geomorph: turbulence of the stem wakes added to the shear on the sand (u*^2 + c_t U^2, " &
                  // "largest c_t = " // rtoa(ctm(1)) // ")")
    if (is_root .and. ctm(1) > 0.2) then
      call par_warn("geomorph: the largest c_t in fn_vegturb is " // rtoa(ctm(1)) // "; the formula of the users " &
                    // "guide gives less than 0.1 for stems filling up to 30 % of the volume (check the input)")
    end if
    if (is_root .and. g%nveg == 0) then
      call par_warn("geomorph: fn_vegturb is given without the drag of the trees (fn_vegdrag1 in list_geoinfo)")
    end if
  end if
  ! 急な湾曲での二次流の飽和(§183)。f_secflow と susp_secflow が共用する r に掛けるので、どちらかが要る
  ! (値は set_secflow_coef が gm%sec に置く)
  if (list%sec_sat < 0 .or. list%sec_sat > 1) then
    call par_stop("list_geomorph: sec_sat must be 0(linear) or 1(nonlinear saturation of Blanckaert and de Vriend 2010)")
  end if
  if (list%sec_sat > 0 .and. list%f_secflow <= 0 .and. list%susp_secflow <= 0) then
    call par_stop("list_geomorph: sec_sat=1 requires f_secflow=1 or susp_secflow=1")
  end if
  ! 土石流はイベント計算であり地形時間の加速は適用外
  if (gm%f_debris > 0 .and. gm%morfac /= 1.0) then
    call par_stop("list_geomorph: f_debris requires morfac=1 (event-scale computation)")
  end if
  ! 斜面安定判定・瞬時流動化は f_debris の付属機構(流動化した土砂の
  ! 輸送・抵抗・停止を土石流モデルが担う)
  if (list%f_slide > 0 .and. gm%f_debris <= 0) then
    call par_stop("list_geomorph: f_slide requires f_debris=1")
  end if
  if (len_trim(list%fn_dbinit) > 0 .and. gm%f_debris <= 0) then
    call par_stop("list_geomorph: fn_dbinit requires f_debris=1")
  end if

  ! --- 土砂プロセス(掃流・浮遊・斜面・乾式・土石流)の共有設定 ---
  ! (f_wash は f_suspend 必須なので条件には現れない — init_wash が検証)
  gm%f_bedslide = list%f_bedslide
  if (gm%f_bedslide /= 0 .and. gm%f_bedslide /= 1) then
    call par_stop("list_geomorph: f_bedslide must be 0 or 1")
  end if
  gm%f_berode = list%f_berode
  gm%f_repose = list%f_repose
  if (gm%f_berode < 0 .or. gm%f_berode > 1) call par_stop("list_geomorph: f_berode must be 0 or 1")
  if (gm%f_repose < 0 .or. gm%f_repose > 1) call par_stop("list_geomorph: f_repose must be 0 or 1")
  gm%f_fixation = list%f_fixation
  if (gm%f_fixation < 0 .or. gm%f_fixation > 1) call par_stop("list_geomorph: f_fixation must be 0 or 1")
  gm%f_rockfall = list%f_rockfall
  if (gm%f_rockfall < 0 .or. gm%f_rockfall > 1) call par_stop("list_geomorph: f_rockfall must be 0 or 1")
  gm%f_bedfines = list%f_bedfines
  if (gm%f_bedfines < 0 .or. gm%f_bedfines > 1) call par_stop("list_geomorph: f_bedfines must be 0 or 1")
  ! 混合粒径(§84.19)。init_fluvial が fluv_d50 の既定の表示を省くため、ここで読む(検証と確保は init_bedmix)
  gm%f_bedmix = list%f_bedmix
  if (gm%f_bedmix < 0 .or. gm%f_bedmix > 1) call par_stop("list_geomorph: f_bedmix must be 0 or 1")
  if (gm%f_fixation > 0 .and. gm%f_fluvial <= 0) then
    call par_stop("list_geomorph: f_fixation requires f_fluvial=1 (fixation acts on the bed-load threshold)")
  end if
  if (gm%f_berode > 0 .and. gm%f_fluvial <= 0) then
    call par_stop("list_geomorph: f_berode requires f_fluvial=1 (bank erosion feeds the bed-load path)")
  end if
  ! 岩盤下刻(§89)の組合せの検査(値と項の検査は init_rockinc)。流水の項は f_fluvial、土石流の
  ! 項(§89.18)は f_debris の構成で使う。判定はすべて namelist 由来で全ランク同一(collective 安全)
  gm%f_rockinc = list%f_rockinc
  if (gm%f_rockinc < 0 .or. gm%f_rockinc > 1) call par_stop("list_geomorph: f_rockinc must be 0 or 1")
  if (gm%f_rockinc > 0) then
    if (gm%f_fluvial <= 0 .and. gm%f_debris <= 0) then
      call par_stop("list_geomorph: f_rockinc requires f_fluvial=1 (bed load carries the plucked rock) " &
                    // "or f_debris=1 (rock erosion by debris flows)")
    end if
    if (gm%f_bedslide > 0) then
      call par_stop("list_geomorph: f_rockinc cannot be combined with f_bedslide yet " &
                    // "(moving bed layer; see docs/mountain_stream_plan.md sec.6.1)")
    end if
    if (g%width_active) then
      call par_stop("list_geomorph: f_rockinc does not support the subgrid channel width (fn_width) yet " &
                    // "(the bed area basis of the rock source is the full cell)")
    end if
    if (len_trim(p%fn_nest) > 0) then
      call par_stop("list_geomorph: f_rockinc is not supported with nesting (fn_nest) yet")
    end if
  end if
  if (gm%f_fluvial > 0 .or. gm%f_suspend > 0 .or. gm%f_debris > 0 &
      .or. gm%f_splash > 0 .or. gm%f_bedslide > 0 .or. gm%f_repose > 0 .or. gm%f_rockfall > 0 &
      .or. gm%crp%hcinv > 0.0) then
    ! 河床の物性(共有)
    if (list%fluv_porosity < 0.0 .or. list%fluv_porosity >= 1.0) then
      call par_stop("list_geomorph: fluv_porosity must be in [0,1)")
    end if
    if (list%fluv_sgrav <= 0.0) call par_stop("list_geomorph: fluv_sgrav must be > 0")
    gm%poroi = 1.0 / (1.0 - list%fluv_porosity)
    gm%sgrav = list%fluv_sgrav
    ! サブグリッド河道幅(fn_width)併用時の扱い(geomorph_plan.md §2.1):
    !   掃流砂 = frw·fwd(水と同じ開口)× Δz の 1/wfrac(河道底のみ変動)。
    !   浮遊砂 = 移流が continuous のミラーで自動整合、E-D は hs・Δz とも
    !   河道断面あたりの量なので wfrac が相殺し無修正(calc_suspend 参照)。
    !   注意: gwflow 併用時の容量 sd*sy0 はセル全面の土層解釈のままで、
    !   幅セルの sd(河道底の土層)とは近似的な整合(既知の妥協)
    ! 土層厚(=可動層厚)の確保と s%sd への転記
    call setup_sd(p, g, s, allow_bare = (gm%f_rockinc > 0))
  end if

  ! --- 基岩風化(土層生成関数。§32)---
  !   dsd/dt = W0·exp(−sd/sd*)。s%sd を要する(土砂プロセス未使用でも確保)
  gm%f_wthr = list%f_wthr
  if (gm%f_wthr > 0) then
    ! 既定 50 mm/kyr(土層生成速度 0.01〜0.1 mm/yr の中央。§62)
    wp0 = gm_param("wthr_p0", list%wthr_p0, 50.0, " mm/kyr", unset=-9999.0)
    if (wp0 <= 0.0) call par_stop("list_geomorph: wthr_p0 must be > 0")
    if (list%wthr_sdstar <= 0.0) call par_stop("list_geomorph: wthr_sdstar must be > 0")
    gm%wp0 = wp0 * 1.0e-3 / kyr_s                   ! mm/kyr -> m/s
    gm%wsdstar = list%wthr_sdstar
    gm%wsdinv = 1.0 / list%wthr_sdstar
    if (.not. (gm%f_fluvial > 0 .or. gm%f_suspend > 0 .or. gm%f_debris > 0 &
               .or. gm%f_splash > 0 .or. gm%f_bedslide > 0 .or. gm%f_repose > 0 .or. gm%f_rockfall > 0 &
               .or. gm%crp%hcinv > 0.0)) then
      call setup_sd(p, g, s)                        ! 風化のみでも sd を確保・転記
    end if
    ! 生成速度の分布(§89.13): 生成速度 = wthr_p0 × 倍率(岩質の違い。0 = 風化しない
    ! 渓流の岩盤など)。rank0 が全域を読み帯±ハロへ配る(方式 2)。>= 0 を検査
    ! (判定は全ランク集約 = collective)
    if (len_trim(list%fn_wthr) > 0) then
      allocate(gm%wmap(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      call read_cellmap(p, g, list%fn_wthr, gm%wmap)
      bad(1) = 0.0
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0) cycle
          if (.not. (gm%wmap(i,j) >= 0.0)) bad(1) = 1.0      ! 負値と非数
        end do
      end do
      call par_allreduce_max(bad)
      if (bad(1) > 0.0) call par_stop("list_geomorph: fn_wthr must be >= 0: " // trim(list%fn_wthr))
      call par_info("geomorph: distributed weathering on (rate = wthr_p0 x map from " &
                    // trim(list%fn_wthr) // ")")
    end if
  else if (len_trim(list%fn_wthr) > 0) then
    call par_stop("list_geomorph: fn_wthr requires f_wthr=1")
  end if

  ! --- 隆起(§32)---
  gm%f_uplift = list%f_uplift
  if (gm%f_uplift > 0) then
    ! 既定 1 mm/yr(造山帯の代表値の下限。負 = 沈降も可。§62)
    gm%uprate = gm_param("uplift0", list%uplift0, 1.0, " mm/yr", unset=-9999.0) &
                * 1.0e-3 / yr_s                     ! mm/yr -> m/s
    ! 分布隆起(§89): 隆起速度 = uplift0 × 倍率の分布(出口を 0 = 基準面の固定、
    ! 負 = 基準面の低下)。rank0 が全域を読み帯±ハロへ配る(方式 2)
    if (len_trim(list%fn_uplift) > 0) then
      allocate(gm%upmap(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      call read_cellmap(p, g, list%fn_uplift, gm%upmap)
      call par_info("geomorph: distributed uplift on (rate = uplift0 x map from " &
                    // trim(list%fn_uplift) // ")")
    end if
  else if (len_trim(list%fn_uplift) > 0) then
    call par_stop("list_geomorph: fn_uplift requires f_uplift=1")
  end if

  ! --- 石灰岩の溶食(§86。docs/karst_plan.md)---
  !   残渣率 > 0 のときだけ sd を共動更新する(土層のない構成でも動く)。
  !   記録場 s%fxd / s%fxdi の確保・分布の読み込み・restore は init_dissol
  gm%f_dissol = list%f_dissol
  if (gm%f_dissol > 0) then
    if ((list%dissol_fres > 0.0 .or. list%dissol_src == 3 .or. list%dissol_src == 5) .and. .not. (gm%f_fluvial > 0 &
        .or. gm%f_suspend > 0 .or. gm%f_debris > 0 .or. gm%f_splash > 0 .or. gm%f_bedslide > 0 &
        .or. gm%f_repose > 0 .or. gm%f_wthr > 0 .or. gm%crp%hcinv > 0.0)) then
      call setup_sd(p, g, s)                        ! 残渣の堆積先・裸岩判定として sd を確保・転記
    end if
    call init_dissol(gm, p, g, s, list)
  end if

  if (gm%f_fluvial > 0) call init_fluvial(gm, p, g, list)
  ! 深さ依存クリープ(§89.8)は共有の apply_edge_flux(供給量制限)で z・sd を動かす。
  ! 掃流砂が無効なら供給量制限の係数の配列だけここで確保する(init_fluvial と同形)
  if (gm%crp%hcinv > 0.0 .and. .not. allocated(gm%flv%fdon)) then
    allocate(gm%flv%fdon(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  end if
  ! 流水による岩盤下刻(fluvial の後 = 流砂量の次元化係数・通過幅を共有する。§89)
  if (gm%f_rockinc > 0) call init_rockinc(gm, p, g, s, list)
  if (gm%f_suspend > 0) call init_suspend(gm, p, b, list)
  if (gm%f_wash > 0) call init_wash(gm, list)
  if (list%wet_lw > 0.0) call init_wetlw(gm, g, list)
  if (gm%f_splash > 0) call init_splash(gm, g, list)
  if (gm%f_debris > 0) call init_debris(gm, p, g, list)
  ! 侵食・連行で加わる質量の増加率の配列(f_dbmom = 1 のときだけ。確保と私有 save の復元。§129)
  if (gm%f_debris > 0 .and. gm%f_dbmom == 1) call init_debris_state(gm, p, g, s)
  ! 瞬時流動化(f_release)は f_debris の付属機構(fn_dbinit の有無で有効化。
  ! 検証・読み込みは init_debris 内)
  ! 動く底層(f_bedslide。s%hb の確保・restore・発火与件の読み込みまで)
  if (gm%f_bedslide > 0) call init_bedslide(gm, p, g, s, list)
  ! 側岸侵食・安息角崩落(fluvial の後 = dzmax 等の共有値を参照する)
  if (gm%f_berode > 0 .or. gm%f_repose > 0) call init_bank(gm, p, g, list)
  ! 定着(fluvial の後。s%fx の確保・restore まで)
  if (gm%f_fixation > 0) call init_fixation(gm, p, g, s, list)
  if (gm%f_rockfall > 0) call init_rockfall(gm, p, g, s, list)
  ! 河床の細粒分の帳簿(suspend・setup_sd の後。s%sf の確保・初期値・restore まで)
  if (gm%f_bedfines > 0) call init_fines(gm, p, g, s, list)
  ! 波浪による沿岸漂砂(fn_wave の有無で有効化。fluvial の後 = 通過幅・単位ベクトル・
  ! 供給量制限を共有する。dzmax の頭打ちは掛けない。§84.15・§177.4)
  if (len_trim(p%fn_wave) > 0) then
    block
      type(t_list_wave) :: wlist
      call list_wave_read(p, wlist)
      if (wlist%f_wave_longshore < 0 .or. wlist%f_wave_longshore > 1) then
        call par_stop("list_wave: f_wave_longshore must be 0 or 1")
      end if
      gm%f_wave_long = wlist%f_wave_longshore
      if (gm%f_wave_long > 0) then
        if (gm%f_fluvial <= 0) then
          call par_stop("list_wave: f_wave_longshore requires f_fluvial=1 (longshore transport rides the bed-load path)")
        end if
        ! 岩盤下刻(§89)の利用可能率を沿岸漂砂に掛けるかの規約が未定のため、初期版は併用しない
        if (gm%f_rockinc > 0) then
          call par_stop("list_wave: f_wave_longshore cannot be combined with f_rockinc yet")
        end if
        call init_wave(gm, p, g, wlist)
        ! 波による流れ(wf_flow >= 1)との併用は m_wavefield_init が止める(init の順は geomorph →
        ! wavefield。§90.26)
        s%wv_cerc = .true.
      end if
    end block
  end if

  ! 沿岸の波浪場による攪拌と輸送(f_wfsed。段 W4・W5。§90): 波浪場の軌道流速・波向で掃流砂・
  ! 浮遊砂の τ* を Soulsby(1997)の波・流れの最大のせん断にし、Euler 平均流速 u^E と岸向きの
  ! 速度 u_a で運ぶ。
  ! init の順(geomorph → wavefield)により、共有状態の要求 s%wv_sed を立てて波浪場に
  ! 書き出しを頼む(波浪場が無効なら m_wavefield_init が停止する)
  gm%f_wfsed = list%f_wfsed
  if (gm%f_wfsed < 0 .or. gm%f_wfsed > 1) call par_stop("list_geomorph: f_wfsed must be 0 or 1")
  if (gm%f_wfsed > 0) then
    if (len_trim(p%fn_wavefield) == 0) then
      call par_stop("list_geomorph: f_wfsed requires the coastal wave field (fn_wavefield)")
    end if
    if (gm%f_fluvial <= 0 .and. gm%f_suspend <= 0) then
      call par_stop("list_geomorph: f_wfsed requires f_fluvial=1 or f_suspend=1")
    end if
    if (gm%f_wave_long > 0) then
      call par_stop("list_geomorph: f_wfsed cannot be combined with the longshore transport of fn_wave " &
                    // "(f_wave_longshore=1): the same transport would be counted twice")
    end if
    if (gm%f_debris > 0) call par_stop("list_geomorph: f_wfsed cannot be combined with f_debris")
    ! 岩盤下刻(§89)の利用可能率を波浪場の掃流砂に掛けるかの規約が未定(沿岸漂砂 §84.15・遡上域 §90.21 と
    ! 同じ)のため、併用しない。岩盤下刻は掃流砂(f_fluvial)を要求するので、f_rockinc の有無だけで決まる
    if (gm%f_rockinc > 0) call par_stop("list_geomorph: f_wfsed cannot be combined with f_rockinc yet")
    ! 粒子粗度と τ*_w の係数、漂砂の推定(出力。有効な過程の分だけ)
    if (gm%f_fluvial > 0) then
      gm%wfs%z0b = gm%d50 / 12.0
      gm%wfs%twb = 1.0 / (2.0 * gm%sgrav * p%gg * gm%d50)
      allocate(s%sqbx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      allocate(s%sqby(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
    if (gm%f_suspend > 0) then
      gm%wfs%z0s = gm%sd50 / 12.0
      gm%wfs%tws = 1.0 / (2.0 * gm%sgrav * p%gg * gm%sd50)
      allocate(s%sqsx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      allocate(s%sqsy(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
    s%wv_sed = .true.
    call par_info("geomorph: the wave field stirs the sediment (wave-current bed shear stress of Soulsby 1997)" &
                  // " and the sediment moves with the Eulerian mean velocity u^E (f_wfsed = 1)")
    ! 波の歪度・非対称による岸向きの輸送速度 u_a(段 W5。van Thiel de Vries 2009 の
    ! u_a = (f_Sk S_k − f_As A_s) u_rms、S_k・A_s は Ruessink ら 2012。既定の係数 0.1 は XBeach の
    ! facua)。土砂は u^E + u_a ê_θ で運ばれる(戻り流れの沖向きと岸向きの釣り合い)
    s%wv_facsk = gm_param("wfsed_facsk", list%wfsed_facsk, 0.1, "", unset=-9999.0)
    s%wv_facas = gm_param("wfsed_facas", list%wfsed_facas, 0.1, "", unset=-9999.0)
    if (s%wv_facsk < 0.0 .or. s%wv_facas < 0.0) then
      call par_stop("list_geomorph: wfsed_facsk and wfsed_facas must be >= 0")
    end if
    s%wv_asym = (s%wv_facsk > 0.0 .or. s%wv_facas > 0.0)
  end if
  ! 砕波の乱れによる攪拌(f_wfsed_turb。§90): 波浪場が底面の乱れ k_b を求め、攪拌の軌道流速を
  ! √(u_rms² + 1.45 k_b) にする(van Thiel de Vries 2009 = XBeach の turb = wave_averaged)。
  ! 要求 s%wv_turb で波浪場に頼む(攪拌の手続きは変わらず s%wvub を読む)
  gm%f_wfsed_turb = list%f_wfsed_turb
  if (gm%f_wfsed_turb < 0 .or. gm%f_wfsed_turb > 1) call par_stop("list_geomorph: f_wfsed_turb must be 0 or 1")
  if (gm%f_wfsed_turb > 0) then
    if (gm%f_wfsed <= 0) call par_stop("list_geomorph: f_wfsed_turb requires f_wfsed=1")
    s%wv_turb = .true.
    call par_info("geomorph: the turbulence of wave breaking adds to the stirring (f_wfsed_turb = 1)")
  end if
  ! 遡上域の輸送(f_wfswash。§90.21): 汀線の面に岸沖(Larson ら 2004)・沿岸(Larson & Wamsley 2007)の
  ! 正味の輸送を与える。要求 s%wv_swash で波浪場に入射波と波高のハロを頼む(init の順は
  ! geomorph → wavefield)
  gm%f_wfswash = list%f_wfswash
  if (gm%f_wfswash < 0 .or. gm%f_wfswash > 1) call par_stop("list_geomorph: f_wfswash must be 0 or 1")
  if (gm%f_wfswash > 0) call init_wfswash(gm, s, list)

  ! 混合粒径(f_bedmix。§84.19、docs/mixed_sediment_plan.md §3.7): 段 1 は掃流砂と、側岸侵食・安息角崩落・
  ! 定着・給砂・河道幅の組み合わせだけを扱い、粒径階の組成を運ぶ規則を決めていない過程との併用は止める。
  ! 判定はすべて namelist 由来で全ランク同一(collective 安全)
  if (gm%f_bedmix > 0) then
    if (gm%f_fluvial <= 0) call par_stop("list_geomorph: f_bedmix=1 requires f_fluvial=1")
    ! 浮遊砂(f_suspend)は粒径階 1 と結合する(段 2。§122)。斜面浸食と細粒分の帳簿はまだ止める
    if (gm%f_wash > 0 .or. gm%f_bedfines > 0) then
      call par_stop("list_geomorph: f_bedmix=1 cannot be combined with f_wash or f_bedfines yet " &
                    // "(see docs/mixed_sediment_plan.md sec.3.7)")
    end if
    if (list%wet_lw > 0.0) then
      call par_stop("list_geomorph: f_bedmix=1 cannot be combined with wet_lw yet (the spread pickup " &
                    // "would not update the class composition)")
    end if
    ! 崩落と崖錐・深さ依存クリープ・沿岸漂砂は運ぶ(段 2b。§123)。土石流は、流れの土砂を粒径階ごとの柱で
    ! 運んで併用する(段 2c-1。§139)。動く底層と乾式侵食はまだ止める
    if (gm%f_bedslide > 0 .or. gm%f_splash > 0) then
      call par_stop("list_geomorph: f_bedmix=1 cannot be combined with f_bedslide or f_splash yet " &
                    // "(see docs/mixed_sediment_plan.md sec.3.7)")
    end if
    if (gm%f_debris > 0 .and. len_trim(p%fn_nest) > 0) then
      call par_stop("list_geomorph: f_bedmix=1 with f_debris=1 is not supported with nesting (fn_nest) yet " &
                    // "(the class columns of the flow are not passed between the grids)")
    end if
    if (gm%f_wthr > 0 .or. gm%f_dissol > 0 .or. gm%f_rockinc > 0) then
      call par_stop("list_geomorph: f_bedmix=1 cannot be combined with f_wthr, f_dissol or f_rockinc yet " &
                    // "(stage 1 of docs/mixed_sediment_plan.md)")
    end if
    if (gm%f_wfsed > 0 .or. gm%f_wfswash > 0) then
      call par_stop("list_geomorph: f_bedmix=1 cannot be combined with f_wfsed or f_wfswash yet (the wave " &
                    // "stirring of the bed load is not carried per class; f_wfswash requires f_wfsed)")
    end if
    if (len_trim(p%fn_glacier) > 0 .or. len_trim(p%fn_lavaflow) > 0) then
      call par_stop("list_geomorph: f_bedmix=1 cannot be combined with fn_glacier or fn_lavaflow yet " &
                    // "(they change the soil layer without the class composition)")
    end if
    call init_bedmix(gm, p, g, s, b, list)
  else
    if (p%f_out_bmix > 0) then
      call par_stop("list_sysparam: f_out_bmix requires the mixed-size bed (f_bedmix=1 in fn_geomorph)")
    end if
    if (b%nqbclass > 0) then
      call par_stop("list_bound_inflow: inflow_qbfrac / fn_inflow_qbmix require the mixed-size bed " &
                    // "(f_bedmix=1 in fn_geomorph)")
    end if
  end if
  ! 流入土砂の粒径階の組成(inflow_csfrac・fn_inflow_csfrac)は、混合粒径と土石流の併用だけが使う(§139)
  if (b%ncsclass > 0 .and. .not. (gm%f_bedmix > 0 .and. gm%f_debris > 0)) then
    call par_stop("list_bound_inflow: inflow_csfrac / fn_inflow_csfrac require the mixed-size bed with debris " &
                  // "flow (f_bedmix=1 and f_debris=1 in fn_geomorph)")
  end if

  ! 浮遊砂輸送の有効化を通知(swflow_enc がステップ内で s%hs を移流する。
  ! 初期化順序: 本 init は m_swflow_init より前)。土石流(f_debris)も
  ! 同じ advect_scalar による hs 輸送を使う
  s%sed_active = (gm%f_suspend > 0 .or. gm%f_debris > 0)
  if (s%sed_active) s%sed_sgrav = gm%sgrav   ! fmax の混合密度係数用(§28.9)
  ! 交互計算(出水 ⇄ 土石流。§89.20): h_s を運ぶ過程のない構成に h_s > 0 の save を復元したら、
  ! その場の河床に堆積させる。そのままでは h_s が流れに凍って残る。判定は namelist 由来で
  ! 全ランク同一(collective 安全)。混合粒径では、保存に粒径階ごとの土砂柱があれば(土石流との併用の
  ! 保存)、init_bedmix の復元がその組成で先に堆積させて h_s を 0 にしている(§139)。粒径階ごとの柱の
  ! ない保存の h_s は、ここで止める(組成が決まらない。§122)
  if (p%f_state_restore > 0 .and. .not. s%sed_active) then
    call deposit_restored_hs(g, s, list%fluv_porosity, gm%f_bedmix > 0)
  end if
  ! 浮遊砂の沈降速度(f_suspend のみ。m_wq の Kd 分配が粒子態の沈降に
  ! 読む — debris の hs は流動体の固相で対象外。§30.6)
  if (gm%f_suspend > 0) s%sed_wf = gm%wf
  ! 浮遊砂の、流れの向きに合わせた分散(§255): 流れの方向に D_L = susp_disp_l·h u*、横断の方向に D_T = susp_disp_t·h u*。
  ! 規則は水質の wq_disp_l・wq_disp_t(m_wq_init)と同じで、susp_disp_l を省くと横断と同じ値(等方)、susp_disp_t を
  ! 省くと 0。輸送カーネル(swflow_enc の advect_scalar)が読み、陽解法の安定条件もカーネルの側が毎ステップ検査する
  s%hs_dl = 0.0
  s%hs_dt = 0.0
  if (list%susp_disp_l > -9998.0 .or. list%susp_disp_t > -9998.0) then
    if (gm%f_suspend <= 0) call par_stop("list_geomorph: susp_disp_l and susp_disp_t require f_suspend=1")
    if (list%susp_disp_t > -9998.0) then
      if (list%susp_disp_t < 0.0) call par_stop("list_geomorph: susp_disp_t must be >= 0 (coefficient of h u*)")
      s%hs_dt = list%susp_disp_t
      s%hs_dl = list%susp_disp_t
    end if
    if (list%susp_disp_l > -9998.0) then
      if (list%susp_disp_l < 0.0) call par_stop("list_geomorph: susp_disp_l must be >= 0 (coefficient of h u*)")
      if (list%susp_disp_l < s%hs_dt) then
        call par_stop("list_geomorph: susp_disp_l (along the flow) must be >= susp_disp_t (across the flow)")
      end if
      s%hs_dl = list%susp_disp_l
    end if
  end if

  ! 土砂系の危険度出力の前提検証(§28.9。配列確保は m_state_init 済み)
  if ((p%f_out_hs > 0 .or. p%f_out_dmax > 0 .or. p%f_out_dmaxt > 0) &
      .and. .not. s%sed_active) then
    call par_stop("list_sysparam: f_out_hs/f_out_dmax requires f_suspend or f_debris")
  end if
  if (p%f_out_fs > 0 .and. gm%f_slide == 0) then
    call par_stop("list_sysparam: f_out_fs requires f_slide = 1 or 2(judge only)")
  end if
  ! 土石流モデルの有効化を通知(swflow_enc が運動量へ hs を算入し抵抗則を
  ! 切り替える。抵抗則のパラメータは init_debris が set_debris で渡し済み)
  s%debris_active = (gm%f_debris > 0)
  s%rainero_active = ((gm%f_wash > 0 .and. gm%wkr > 0.0) .or. gm%f_splash > 0)   ! 雨滴侵食(§127.13)

  ! (将来のプロセスの検証をここに追加する)

  gm%enabled = .true.
  gm%initialized = .true.
end subroutine


!----------------------------------------------------------------------
! 土層厚(=可動層厚)の確保と s%sd への転記(m_gwflow_init と同じ規約の
! 第2の利用者。geomorph init が先に走るため、gwflow 併用時はこちらの
! 転記が先に行われる — 値は同じ g%sd 由来で同一)
!----------------------------------------------------------------------
subroutine setup_sd(p, g, s, allow_bare)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_state), intent(inout) :: s
  logical, intent(in), optional :: allow_bare  ! 全域で土層ゼロの restore を受け入れる(岩盤下刻。§89)
  real :: sdmax(1)

  call m_geoinfo_require_sd(g)
  if (p%f_state_restore > 0) then
    ! restore 時は転記しない(復元値が勝つ)。土層ゼロの save を
    ! 浸食計算に使う設定齟齬は停止(判定は全ランク同一 = collective 安全)。
    ! 岩盤下刻(f_rockinc)の構成では裸岩の全域が正当な状態なので情報表示に留める
    sdmax(1) = maxval(s%sd(:, dcp%js:dcp%je))
    call par_allreduce_max(sdmax)
    if (sdmax(1) <= 0.0) then
      if (present(allow_bare)) then
        if (allow_bare) then
          call par_info("geomorph: restored soil depth is zero everywhere (bare rock; accepted " &
                        // "because f_rockinc is on)")
          return
        end if
      end if
      call par_stop("geomorph: restored state file has no soil depth (saved by an old " &
                    // "configuration), disable restore or recreate the state file")
    end if
  else
    s%sd(:,:) = g%sd(:,:)
  end if
end subroutine


!----------------------------------------------------------------------
! 復元した流れの土砂 h_s の堆積(§89.20。h_s を運ぶ過程 f_suspend・f_debris のない構成で
! restore したときだけ呼ばれる)。h_s > 0 のセルで z・sd += h_s/(1 − λ)、h_s = 0 にする
! (固体の台帳 Σh_s + (1 − λ)Σz は不変。細粒分 sf は持たないので粗粒として扱う)。
! 堆積した固体の体積は行部分和(real64 → par_sum_rows = 決定的)で表示する。
! 家屋の空隙率(fn_gv)のセルでは h_s は空隙の柱なので、固体は h_s·gv·A で、
! gv を掛けてセル全体に均す(§148.4)
!----------------------------------------------------------------------
subroutine deposit_restored_hs(g, s, lam, bmix)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: lam          ! 河床の空隙率 λ(fluv_porosity)
  logical, intent(in) :: bmix      ! 混合粒径(f_bedmix)。組成を更新できないので h_s があれば止める(§122)
  integer :: i, j
  real :: dz
  real(real64) :: vtot
  real(real64), allocatable :: vrow(:)
  character(len=32) :: buf

  allocate(vrow(dcp%js:dcp%je), source = 0.0_real64)
  if (bmix) then
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (s%hs(i,j) > 0.0) vrow(j) = vrow(j) + real(s%hs(i,j), real64)
      end do
    end do
    call par_sum_rows(vrow, vtot)
    if (vtot > 0.0_real64) then
      call par_stop("geomorph: the restored flow carries solids (hs), but this mixed-size run (f_bedmix=1) " &
                    // "has no f_suspend to carry them (deposition without the class composition is not " &
                    // "supported; enable f_suspend or restore a state without hs)")
    end if
    return
  end if
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (s%hs(i,j) <= 0.0) cycle
      dz = s%hs(i,j) / (1.0 - lam)
      if (g%gv_active) dz = dz * s%gv(i,j)
      s%z(i,j) = s%z(i,j) + dz
      s%e(i,j) = s%z(i,j) + s%h(i,j)
      s%sd(i,j) = s%sd(i,j) + dz
      if (g%gv_active) then
        vrow(j) = vrow(j) + real(s%hs(i,j), real64) * real(s%gv(i,j), real64) * real(g%dx * g%dy, real64)
      else
        vrow(j) = vrow(j) + real(s%hs(i,j), real64) * real(g%dx * g%dy, real64)
      end if
      s%hs(i,j) = 0.0
    end do
  end do
  call par_sum_rows(vrow, vtot)
  call par_halo_cell(s%z)
  call par_halo_cell(s%e)
  call par_halo_cell(s%sd)
  call par_halo_cell(s%hs)
  if (vtot > 0.0_real64) then
    write(buf, '(es16.8)') vtot
    call par_info("geomorph: the restored flow carried solids (hs) but no process carries them in " &
                  // "this run; deposited " // trim(adjustl(buf)) // " m3 (solid) on the bed in place")
  end if
end subroutine


!----------------------------------------------------------------------
! 基岩風化=土層生成(§32): dsd/dt = W0·exp(−sd/sd*)(Heimsath 型)。
!   指数厳密更新(オーバーフロー安全な ln1p 形):
!     sd_new = sd + sd*·ln(1 + (W0·dts/sd*)·e^(−sd/sd*))
!   z は不変(体積膨張 bulking は無視)= 基岩面 z − sd が下がる。
!   地下水容量 sd·sy0 と層2の底 z−sd−d2 は自動で追随する。
!   wash 侵食の「sd=0 で岩盤露出・停止」と対になり、風化→土層化→侵食の
!   収支が閉じる。海セルは対象外。fn_wthr があれば W0 に倍率の分布を掛ける
!   (§89.13。未指定なら従来の一様な式のまま = ビット一致)
!----------------------------------------------------------------------
subroutine calc_wthr(gm, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j
  real :: w

  if (allocated(gm%wmap)) then
    ! 生成速度の分布(fn_wthr。§89.13): W0 × 倍率。倍率 0 のセルは不変(ln 1 = 0)
    !$omp parallel do schedule(static) private(i, j, w) &
    !$omp   default(none) shared(dcp, g, gm, dts, s)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        w = gm%wsdstar * log(1.0 + (gm%wp0 * dts * gm%wsdinv) * gm%wmap(i,j) &
                                   * exp(-s%sd(i,j) * gm%wsdinv))
        s%sd(i,j) = s%sd(i,j) + w
      end do
    end do
    !$omp end parallel do
    return
  end if
  !$omp parallel do schedule(static) private(i, j, w) &
  !$omp   default(none) shared(dcp, g, gm, dts, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      w = gm%wsdstar * log(1.0 + (gm%wp0 * dts * gm%wsdinv) &
                                 * exp(-s%sd(i,j) * gm%wsdinv))
      s%sd(i,j) = s%sd(i,j) + w
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 隆起(§32): z += U·dts(sd 不変 = 基岩ごと剛体上昇。負値=沈降)。
!   海セルは対象外(海=侵食基準面。内陸の基準面制御は境界条件側で行う。§32)。
!   fn_uplift があれば速度に倍率の分布を掛ける(断層ブロック・基準面の固定。§89)
!----------------------------------------------------------------------
subroutine calc_uplift(gm, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j

  if (allocated(gm%upmap)) then
    ! 分布隆起(fn_uplift。§89): 速度 = uplift0 × 倍率
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, gm, dts)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        s%z(i,j) = s%z(i,j) + gm%uprate * gm%upmap(i,j) * dts
      end do
    end do
    !$omp end parallel do
    return
  end if
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, g, s, gm, dts)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      s%z(i,j) = s%z(i,j) + gm%uprate * dts
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 地形変化を計算する(dt_geomorph 間隔で run_main から毎ステップ呼ばれる)
!   有効なプロセスを順に適用して s%z(fluvial は s%sd も)を更新する
!   (演算子分割)。各プロセスは実効時間刻み dts(加速係数込み)ぶんの
!   変化を適用する。
!   注意: 冒頭の return 判定はすべて全ランクで同一(collective 安全)
!----------------------------------------------------------------------
subroutine m_geomorph_calc(gm, p, g, s, b, it)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_boundary), intent(in) :: b
  integer, intent(in) :: it
  integer :: i, j
  real :: dts

  if (.not. gm%enabled) return
  ! 溶食の降雨源(dissol_src=2)は毎ステップの積算(間欠更新の前。§86)
  if (gm%f_dissol > 0 .and. (gm%dis%src == 2 .or. gm%dis%src == 3 .or. gm%dis%src == 5)) call accum_dissol_rain(gm, p, g, s)
  if (mod(it, gm%idt_geomorph) /= 0) return

  ! 実効時間刻み(間欠実行 × 加速係数)
  dts = p%dt * gm%idt_geomorph * gm%morfac

  ! 木の流出と倒伏(fn_vegloss。§208)で抵抗が減ったセルは、幹の後流の乱れの係数も減らす
  if (gm%vtb .and. s%vl_active) call vegturb_follow_loss(gm, s)

  ! --- 有効なプロセスを順に適用(それぞれ自帯 js..je を更新) ---
  ! 浮遊砂の E-D は水柱側が水理時間(morfac なし)、河床側が ×morfac の
  ! 台帳分離(MORFAC 方式。geomorph_plan.md §4)のため dtw を別に渡す
  ! 土石流 E-D は最初に適用する: 最急勾配(slope8)が近傍の s%z を読むため、
  ! 他プロセスが帯内の z を先に動かすとハロ行(時刻 n のまま)との
  ! 不整合でランク数依存になる。先頭なら全セル・ハロとも時刻 n の z で
  ! 一貫する(ハロはステップ頭の swflow 交換で最新)
  ! 乾式斜面侵食(f_splash)も勾配・曲率で近傍の s%z を読むため、
  ! 評価は debris の適用より前(=全プロセスが時刻 n の z を見る)、
  ! 適用(局所)は debris の後に置く(§48)
  if (gm%f_splash > 0) call eval_splash(gm, p, g, s, dts)
  if (gm%f_debris > 0) call calc_debris(gm, p, g, s, p%dt * gm%idt_geomorph)
  if (gm%f_splash > 0) call apply_splash(gm, g, s)
  ! splash・debris が帯内の z(・sd)を更新した後に近傍参照プロセス
  ! (fluvial・creep)が続く場合は、ここで z のハロを最新化する。
  ! これを怠ると帯界面のエッジ計算が「自帯=更新後・ハロ=時刻 n」の
  ! 混在入力になり、ランク数依存が生じる(test/splashslide が検出した
  ! 実バグ。debris + fluvial も同じ構図で、条件に debris が抜けていた —
  ! test/debris の構成 5 が検出。§28.13。判定は全ランク同一 = collective 安全)
  if ((gm%f_splash > 0 .or. gm%f_debris > 0) .and. (gm%f_creep > 0 .or. gm%f_fluvial > 0)) then
    call par_halo_cell(s%z)
    if (gm%f_fluvial > 0) call par_halo_cell(s%sd)
  end if
  ! 区間流入の掃流砂源泉(§84.9): 流入セルの河床に Qb(t) を加えてから運ぶ。
  ! 判定(表の確保)は全ランク同一 = 中のハロ交換は collective 安全
  if (gm%f_bedmix > 0) then
    ! 混合粒径(§84.19): 粒径階ごとの給砂(組成の指定は init_bedmix が必須にした)
    if (allocated(b%qbink)) call apply_bedfeed_bmix(gm, g, s, b, dts)
  else if (gm%f_fluvial > 0 .and. allocated(b%qbin)) then
    call apply_bedfeed(gm, g, s, b, dts)
  end if
  ! 流水による岩盤下刻(§89): 区間流入の給砂の後・掃流砂の前(上流から入った土砂の
  ! 被覆を先に見て、生成物を同じ更新の掃流砂で運ぶ)。セル局所で sd(研磨があれば z も)を
  ! 書き、近傍を読む calc_fluvial のために末尾でハロを交換する(判定は全ランク同一)。
  ! 流水の項がある構成だけ(土石流の項は calc_debris の中。§89.18)
  if (gm%f_rockinc > 0 .and. gm%rk%fl) call calc_rockinc(gm, p, g, s, dts)
  if (gm%f_fluvial > 0) call calc_fluvial(gm, p, g, s, dts)
  ! 波浪による沿岸漂砂(§84.15): fluvial が帯内の z を更新した後に、更新後の地形で
  ! 砕波帯と汀線方位を見る(近傍参照のため z・sd のハロを先に最新化。平滑化は
  ! h を ±wave_smooth(≤ 2)行読むので h のハロも最新化する — 時間ループ中の h の
  ! ハロは ±1 行しか現ステップの値でないため、これを欠くと帯境界で逐次と食い違い
  ! 得る(bedslide のプランジと同じ扱い)。判定は全ランク同一 = collective 安全)
  if (gm%f_wave_long > 0) then
    call par_halo_cell(s%z)
    call par_halo_cell(s%sd)
    call par_halo_cell(s%h)
    call calc_wave_longshore(gm, p, g, s, dts)
  end if
  ! 遡上域の輸送(§90.21): fluvial(f_wfsed の掃流砂を含む)が帯内の z を更新した後に、更新後の
  ! 地形で汀線の面を見る。近傍参照のため z・sd のハロを先に最新化し、露出度の窓(±2 行)と
  ! 乾いたセルの近傍が h を読むので h のハロも最新化する(沿岸漂砂と同じ理由。判定は全ランク同一 =
  ! collective 安全)
  if (gm%f_wfswash > 0) then
    call par_halo_cell(s%z)
    call par_halo_cell(s%sd)
    call par_halo_cell(s%h)
    call calc_wfswash(gm, p, g, s, dts)
  end if
  ! 安息角崩落(§84.4): fluvial(・側岸侵食)が帯内の z を更新した後に、
  ! 更新後の地形で勾配を見る。近傍参照のため z・sd のハロを先に最新化する
  ! (splash と同じ理由。判定は全ランク同一 = collective 安全)
  if (gm%f_repose > 0) then
    call par_halo_cell(s%z)
    call par_halo_cell(s%sd)
    call calc_repose(gm, g, s, dts)
  end if
  ! 崩落と崖錐(§48.7): 崩落と同じ理由で z・sd・崖錐厚 ht のハロを先に最新化する
  ! (ht は apply_splash が自帯で減らしている)。判定は全ランク同一
  if (gm%f_rockfall > 0) then
    call par_halo_cell(s%z)
    call par_halo_cell(s%sd)
    call par_halo_cell(s%ht)
    call calc_rockfall(gm, g, s, dts)
  end if
  if (gm%f_suspend > 0) then
    call calc_suspend(gm, p, g, s, p%dt * gm%idt_geomorph)
    ! 濃い浮遊砂の診断の最大と、その時刻(ランク局所。§183)
    if (gm%cstep > gm%cdil) then
      gm%cdil = gm%cstep
      gm%tdil = s%t
    end if
  end if
  if (gm%f_wash > 0) call calc_wash(gm, p, g, s, p%dt * gm%idt_geomorph)
  ! 湿潤侵食の剥離深の横方向拡散(wet_lw > 0。§84.16): suspend・wash が集積した
  ! 剥離深を相関長 ℓ_w で平滑化して z・sd から引く(中でハロ交換。判定は
  ! namelist 由来で全ランク同一 = collective 安全)
  if (gm%wlw%nsm > 0) call spread_wet(gm, g, s)
  ! クリープは近傍の z を読む(帯界面のエッジは両ランクがハロから冗長計算する)。
  ! 先行のプロセス(掃流砂・浮遊砂・斜面侵食・崩落など)が帯内の z を更新しただけで
  ! ハロが古いままだと、帯界面のエッジが両ランクで食い違い、ランク数依存と土砂体積の
  ! 誤差になる(2026-10-27 実検出: fluvial + creep の np = 2 で Σ(z − z0) = 2.5e-5)。
  ! 先行して z を書くプロセスがあるときだけ交換する(判定は全ランク同一 = collective 安全)
  if (gm%f_creep > 0 .and. (gm%f_fluvial > 0 .or. gm%f_suspend > 0 .or. gm%f_wash > 0 &
      .or. gm%f_debris > 0 .or. gm%f_splash > 0 .or. gm%f_repose > 0 .or. gm%f_rockfall > 0)) then
    call par_halo_cell(s%z)
    ! 深さ依存クリープ(§89.8)は供給側の近傍の sd も読む
    if (gm%crp%hcinv > 0.0) call par_halo_cell(s%sd)
  end if
  if (gm%f_creep > 0) call calc_creep(gm, g, s, dts)
  if (gm%f_wthr > 0) call calc_wthr(gm, g, s, dts)
  if (gm%f_uplift > 0) call calc_uplift(gm, g, s, dts)
  ! 石灰岩の溶食(局所。更新間隔に積算された涵養・吸込穴流入の記録を消費。
  ! morfac は記録場の水量に掛ける = dts と同じ意味。§86)
  if (gm%f_dissol > 0) call calc_dissol(gm, p, g, s)
  ! 動く底層(地滑り土塊。z 更新プロセス群の末尾 = 他プロセスの z 更新を
  ! 見た上で動く。calc_bedslide は冒頭で z・h のハロを最新化し、
  ! サブサイクルごとに hb・z を交換する。発火(release_bedslide)は
  ! hb を可動化するだけで z・sd・h を変えない — landslide_tsunami_plan.md §4.1)
  if (gm%f_bedslide > 0) then
    call release_bedslide(gm, p, g, s)
    call calc_bedslide(gm, g, s, p%dt * gm%idt_geomorph)
  end if
  ! 定着(§84.6): 全プロセスの z 更新の後に、このステップの乾湿と地盤高で
  ! 定着度 a(s%fx)と基準高を更新し、a のハロを交換する(次の更新の
  ! calc_fluvial が供給側の a をハロ込みで読む。判定は全ランク同一)
  if (gm%f_fixation > 0) call update_fixation(gm, p, g, s, dts)
  ! (将来のプロセスの適用をここに追加する)

  ! 瞬時流動化(時刻交差で1回だけ発火。プロセス群の後に置く理由:
  ! 発火ステップの z 変更が末尾のハロ交換で配布されてから、次ステップの
  ! calc_debris の勾配計算に入る = 帯界面でランク数不変)
  if (gm%f_release > 0) call release_debris(gm, p, g, s)

  ! --- s%e の整合を回復する(本モジュールは水深 h を保存する契約) ---
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, g, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      s%e(i,j) = s%z(i,j) + s%h(i,j)
    end do
  end do
  !$omp end parallel do

  ! --- s%z / s%sd のハロ交換 ---
  ! 自プロセスの次回の近傍参照(±1)と、流れの重力項・gwflow 側方の
  ! 近傍参照が、この1回の交換で賄われる(developer.md §11)
  call par_halo_cell(s%z)
  if (gm%f_fluvial > 0 .or. gm%f_suspend > 0 .or. gm%f_debris > 0 .or. gm%f_wthr > 0 &
      .or. gm%f_splash > 0 .or. gm%f_bedslide > 0 .or. gm%f_repose > 0 .or. gm%f_rockfall > 0 &
      .or. (gm%f_dissol > 0 .and. gm%dis%res) .or. gm%crp%hcinv > 0.0) then
    call par_halo_cell(s%sd)
  end if
  ! s%hs のハロは swflow_enc のステップ頭交換が担う(移流の直前に最新化)

end subroutine


!----------------------------------------------------------------------
! 斜面クリープの初期化(重み・スクラッチ・安定条件の静的検査)
!   離散化は4近傍の保存形フラックス(5点ラプラシアン)。等方線形拡散
!   D∇²z に厳密に整合し、ガウス丘の解析解ベンチマークと直接比較できる。
!   斜め成分の枠(cw(1), cw(3) = 0)は構造として確保してあり、8近傍化は
!   cw の重み定義の変更で閉じる(その際は実効拡散係数が D と一致する
!   重みの正規化を必ず検証すること)


!----------------------------------------------------------------------
! 掃流砂 Exner の初期化(検証・重み。共有設定(物性・sd・幅ガード)は
! m_geomorph_init の土砂プロセス共有部で設定済み)


!----------------------------------------------------------------------
! 浮遊砂の初期化(検証・沈降速度の導出)
!   移流は m_swflow_enc がステップ内で行う(sed_active。エッジ作業領域は
!   不要)。ここは E-D 交換(calc_suspend)のパラメータのみ


!----------------------------------------------------------------------
! 板倉・岸の浮上量式による平衡濃度 ceq = q_su / w_f
!   実践河川水理学(iRIC)第4章 式(4)(5)。原典: 板倉(1984)。
!     q_su/√(sgd) = K( α*・(ρ/ρs)・Ω/√τ* − w_f/√(sgd) )
!     Ω = (τ*/B*)・[∫_{a'}^∞ ξ(1/√π)e^{−ξ²}dξ / ∫_{a'}^∞ (1/√π)e^{−ξ²}dξ]
!         + τ*/(B*η0) − 1
!       = (τ*/B*)・e^{−a'²}/(√π・erfc(a')) + τ*/(B*η0) − 1
!     a' = B*/τ* − 1/η0、ρ/ρs = 1/(s+1)(s: 水中比重)
!   自己整合性: τ*→0 で a'→∞、比 → a' の漸近から Ω→0(E は必ず負で
!   浸食なし)。a' > 20 は erfc のアンダーフロー域なので 0 で打ち切る
!   (その領域では q_su < 0 が保証される)


!----------------------------------------------------------------------
! Rubey 式の沈降速度
!   w_f = F * sqrt(s g d), F = sqrt(2/3 + 36ν²/(s g d³)) − sqrt(36ν²/(s g d³))
!   (ν = 1.0e-6 m²/s: 清水 20℃ 相当)




!----------------------------------------------------------------------
! 掃流砂 Exner(平衡流砂量による河床の浸食・堆積)
!   保存形の2ループ構造(m_gwflow_lateral と同型):
!     ループ1: エッジの掃流砂フラックス(時刻 n の状態から。
!              書き手はハロ行 je+1 まで=帯界面の冗長計算)
!     ループ2: 発散を取り z と sd を共動更新(自帯 js..je のみ)+
!              gwflow 有効時の容量縮小超過分の地表水への引き渡し
!   エッジ水理量は両セル平均(摩擦項 calc_kth_flux と同じ閉じ方)、
!   流向はセル平均流速のエッジ法線射影。土砂体積は反対称集計により
!   機械精度で保存される(岩盤床クリップ時の損失は vleak に計上)。
!   平衡仮定: 掃流砂の適応距離は局所(格子スケールで平衡が成立)。
!   τ* = n^2 V^2 / (s d50 h^{1/3})(マニング閉じ。有効掃流力の分離は
!   簡略化して省く — 平坦床相当)


!----------------------------------------------------------------------
! 浮遊砂の浸食・沈降(E-D 交換。セル内の鉛直交換のみ=エッジ・ハロ不要)
!   移流は swflow_enc がステップ内で実施済み(sed_active)。ここでは
!   平衡濃度 C_eq への緩和として河床との交換を行う:
!     E = w_f・C_eq(浸食。可動層 sd の範囲でクランプ)
!     D = w_f・β・C (沈降。浮遊量 hs の範囲でクランプ。C = hs/h)
!   C_eq は f_esform で選択(1: 超過掃流力線形 C_eq = esa・(τ*/τ*c − 1)、2: 板倉・岸、
!   3: van Rijn の巻き上げ関数 C_eq = E/(ρ_s w_f)、4: 川の流砂量の式の平衡の水深平均の濃度 C_e から
!   C_eq = β・C_e。式は m_sedform。§84.9・§214・§255)。
!   τ* はセル値(rn, vv, h)からマニング閉じで導出(calc_fluvial と同型)。
!   乾燥セル(h <= dd)は浮遊分を全量河床へ繰り入れる(水のない浮遊砂を
!   残さない。乾湿の激しい氾濫原で必須の閉じ)。
!   サブグリッド河道幅(fn_width)セルでも本ルーチンは無修正で整合する:
!   hs は h と同じ貯留規約(河道断面あたりの柱状量)、Δz も河道底の
!   厚さ変化なので、交換式 dzb = -fx・morfac・poroi から wfrac が相殺する
!   (セル内の実体積は両辺とも ×wfrac・dx・dy)。
!   MORFAC の台帳分離: 水柱側(hs)は水理時間 dtw、河床側(z, sd)は
!   ×morfac(1回の計算 = morfac 回のイベントぶんの河床変化)。
!   morfac=1 では hs と河床の交換が厳密に反対称になり、
!   Σhs + (1−λ)Σ(z−z0) が機械精度で保存される(test/suspend が検定)


!----------------------------------------------------------------------
! 斜面クリープ(線形拡散 dz/dt = D * div(grad z))
!   creep_hstar > 0 は土層だけが動く深さ依存クリープ(calc_creep_soil が流量を書き、
!   共有の apply_edge_flux が z・sd を共動更新する。近傍の sd も読む。§89.8)。
!   以下は既定(線形拡散)の経路:
!   保存形の2ループ構造(m_gwflow_lateral と同型):
!     ループ1: エッジ流量(時刻 n の z から。書き手はハロ行 je+1 まで)
!     ループ2: 発散を取り z を更新(自帯 js..je のみ)
!   エッジ流量の反対称集計により土砂体積は機械精度で厳密に保存される。
!   帯界面のエッジは両ランクが同一のハロ入力から冗長計算する
!   (ビット厳密な配布。§11「冗長計算=配布機構」)。
!   読み: s%z の自セルと4近傍(ハロは前回 calc 末尾の交換、初回は
!         初期化の帯+ハロ切り出しで有効)
!   書き: 自帯 js..je の s%z のみ(e の回復とハロ交換は呼び出し側)
!   境界: 領域外(x=0)・海(sw>0)とは無フラックス(海域の地形は不変)


!----------------------------------------------------------------------
! 地形変化モジュールを破棄する
!   fluvial のガード発動(dzmax クリップ・岩盤床クリップ)を報告する
!   (ランク局所の診断なので par_warn。stderr のため回帰比較には入らない)
!----------------------------------------------------------------------
subroutine m_geomorph_dispose(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64) :: vbout
  character(len=160) :: msg
  character(len=16) :: tbuf
  ! 底層 hb の私有 save と台帳報告(契約5。無効時は何もしない)
  if (gm%f_bedslide > 0) call dispose_bedslide(gm, p, g, s)
  ! 侵食・連行で加わる質量の増加率 s%dbmr の私有 save(f_dbmom = 1 のときだけ。§129)
  if (gm%f_debris > 0 .and. gm%f_dbmom == 1) call dispose_debris(gm, p, g, s)
  ! 定着度 a・基準高の私有 save と台帳報告(契約5)
  if (gm%f_fixation > 0) call dispose_fixation(gm, p, g, s)
  if (gm%f_rockfall > 0) call dispose_rockfall(gm, p, g, s)
  ! 河床の細粒分 sf の私有 save と台帳報告(契約5)
  if (gm%f_bedfines > 0) call dispose_fines(gm, p, g, s)
  if (gm%f_bedmix > 0) call dispose_bedmix(gm, p, g, s)
  ! 溶食の記録場の私有 save と台帳報告(契約5。§86)
  if (gm%f_dissol > 0) call dispose_dissol(gm, p, g, s)
  ! 岩盤下刻の累積下刻の私有 save と台帳報告(契約5。§89)
  if (gm%f_rockinc > 0) call dispose_rockinc(gm, p, g, s)
  ! 波の露出度の私有 save と台帳報告(契約5)。沿岸漂砂のない計算の保存では、同じ場所に残っている前の計算の
  ! geomorph_wave.dat を消すので、いつも呼ぶ(§84.27)
  call dispose_wave(gm, p)
  if (gm%f_wfswash > 0) call dispose_wfswash(gm)
  if (gm%flv%nclip > 0) then
    call par_warn("geomorph: fluvial dzmax clip fired on " &
                  // itoa(gm%flv%nclip) // " edges" &
                  // " (review dt_geomorph/morfac)")
  end if
  if (gm%flv%nlim > 0) then
    ! ランク局所の診断(発動は正常動作。回数が多ければ dt_geomorph/morfac の見直し)
    call par_warn("geomorph: fluvial supply limiter (soil depth) fired in " &
                  // itoa(gm%flv%nlim) // " cell-updates")
  end if
  ! 濃い浮遊砂(§183。ランク局所の診断): 体積濃度 hs/(vh + hs) が希薄の目安 0.1 を超えた更新(浮遊砂の
  ! モデルの前提の外)と、上限 susp_cmax で河床へ移した更新
  if (gm%ndil > 0) then
    write(tbuf, '(f16.2)') gm%tdil
    write(msg, '(a,i0,a,f5.3,a,a,a)') "geomorph: suspended volume fraction exceeded 0.1 (dilute limit) in ", &
          gm%ndil, " cell-updates (max ", gm%cdil / (1.0 + gm%cdil), " at t = ", trim(adjustl(tbuf)), " s)"
    call par_warn(trim(msg))
  end if
  if (gm%ncap > 0) then
    write(msg, '(a,f5.3,a,i0,a)') "geomorph: susp_cmax = ", gm%scmax, &
          " moved the excess suspended sediment to the bed in ", gm%ncap, " cell-updates"
    call par_warn(trim(msg))
  end if
  ! 給砂の台帳(ランク局所)。値は ES 書式で出す(f0.5 の rtoa では 5e-6 m3 未満が ".00000" になる)。
  ! 容量給砂は符号付きの正味: 流入セルが正味に堆積した更新では流入面から持ち出す(負。feed_pass・
  ! §89.12)ので、0 でなければ出す
  if (gm%flv%vcfeed /= 0.0) then
    write(msg, '(a,es16.9,a)') "geomorph: capacity feed (fluv_bcfeed) supplied ", es_out(gm%flv%vcfeed), &
                               " m3 (solid; net, negative = carried out) through the inflow faces"
    call par_warn(trim(msg))
  end if
  if (gm%flv%vfeed > 0.0) then
    write(msg, '(a,es16.9,a)') "geomorph: bed-load feed (inflow_qb) added ", es_out(gm%flv%vfeed), &
                               " m3 (solid) to the inflow cells"
    call par_warn(trim(msg))
  end if
  ! 開境界を通った掃流砂の正味の台帳(流出 − 流入。§89.12。全域の決定的な総和。確保は
  ! 掃流砂の有効時 = 全ランク同一なので par_sum_rows の collective 条件を満たす)
  if (allocated(gm%flv%voutrow)) then
    call par_sum_rows(gm%flv%voutrow, vbout)
    if (vbout /= 0.0_real64) then
      write(msg, '(a,es16.9,a)') "geomorph: net bed load out through open boundaries (out - in) ", &
                                 es_out(vbout), " m3 (solid)"
      call par_info(trim(msg))
    end if
  end if
  ! 岩盤床クリップ(ランク局所の台帳)。供給量制限(§84.1)の後に残るのは丸め誤差だけなので、意味のある量
  ! (1e-9 m3 超)のときだけ警告する。値は ES 書式(f0.5 では ".00000 m3" の空警告になる)
  if (gm%flv%vleak > 1.0e-9) then
    write(msg, '(a,es16.9,a)') "geomorph: bedrock floor clip caused a sediment budget imbalance of ", &
                               es_out(gm%flv%vleak), " m3"
    call par_warn(trim(msg))
  end if
  if (gm%f_berode > 0) then
    ! ランク局所の台帳(河岸から脚部へ移した体積と、クリップの発動)
    call par_warn("geomorph: bank erosion moved " // rtoa(gm%bnk%vbank) &
                  // " m3 (bulk) from banks to toes over " // itoa(gm%bnk%nbank) // " edge-updates")
    if (gm%bnk%nbclip > 0) then
      call par_warn("geomorph: bank erosion dzmax clip fired on " // itoa(gm%bnk%nbclip) &
                    // " edges (review dt_geomorph/morfac/berode_kb)")
    end if
  end if
  if (gm%f_repose > 0) then
    call par_warn("geomorph: angle-of-repose avalanching moved " // rtoa(gm%bnk%vrep) &
                  // " m3 (bulk) over " // itoa(gm%bnk%nrep) // " edge-updates")
    if (gm%bnk%nrclip > 0) then
      call par_warn("geomorph: avalanching dzmax clip fired on " // itoa(gm%bnk%nrclip) &
                    // " edges (review dt_geomorph/morfac/repose_relax)")
    end if
  end if
  if (gm%dbr%nrelclip > 0) then
    call par_warn("geomorph: instantaneous release depth exceeded soil depth sd " &
                  // "and was clipped to sd in " // itoa(gm%dbr%nrelclip) // " cells" &
                  // " (check consistency between fn_dbinit and the soil depth input)")
  end if
  if (gm%f_slide > 0) then
    ! ランク局所の診断(帯内の最小 Fs と流動化セル数)。どのセルも判定していなければ(平らな地形・土層がない。並列では
    ! その帯に斜面がない)最小 Fs は初期値のままなので、値の代わりにそう書く(§257)
    if (gm%dbr%fsmin < huge(1.0)) then
      call par_warn("geomorph: slide min Fs = " // rtoa(gm%dbr%fsmin) &
                    // ", fluidized cells = " // itoa(gm%dbr%nslide))
    else
      call par_warn("geomorph: slide min Fs = none (no cell was judged), fluidized cells = " // itoa(gm%dbr%nslide))
    end if
    ! 選択子で流動化・判定から外した回数(セル × 評価。§28.19。ランク局所の診断)
    if (gm%f_slide_wet == 1) then
      call par_warn("geomorph: slide cells with Fs < 1 left to f_repose because they are unstable " &
                    // "without pore pressure (f_slide_wet=1) = " // itoa(gm%dbr%nslgeo) // " cell-evaluations")
    end if
    if (gm%f_slide_noflow == 1) then
      call par_warn("geomorph: slide cells not judged under a dense mixture (f_slide_noflow=1) = " &
                    // itoa(gm%dbr%nslflow) // " cell-evaluations")
    end if
  end if
  ! 保持水の不足の台帳(f_dbwet = 3。§28.17。全域の決定的な総和。確保は f_dbwet = 3 のとき =
  ! 全ランク同一なので par_sum_rows の collective 条件を満たす)。水の台帳は
  ! Σh + Σhg + w_r·Σ(z − z0) = 供給した水 + この不足、の形で閉じる
  if (allocated(gm%dbr%wdrow)) then
    call par_sum_rows(gm%dbr%wdrow, vbout)
    write(msg, '(a,es16.9,a)') "geomorph: retained pore water shortfall in deposition (f_dbwet=3) ", &
                               es_out(vbout), " m3"
    call par_info(trim(msg))
    deallocate(gm%dbr%wdrow)
  end if
  if (gm%f_splash > 0) then
    ! ランク局所の診断(系外排出の台帳。開いた系の収支確認用)
    call par_warn("geomorph: splash exported sediment volume = " &
                  // rtoa(gm%spl%vout) // " m3 (solid)")
    if (gm%spl%nclip > 0) then
      call par_warn("geomorph: splash spl_dzmax clip fired on " &
                    // itoa(gm%spl%nclip) // " cells (review dt_geomorph/morfac)")
    end if
  end if
  if (allocated(gm%wrk%q)) deallocate(gm%wrk%q)
  if (allocated(gm%wav%hs)) deallocate(gm%wav%hs, gm%wav%qx, gm%wav%qy, gm%wav%ex, gm%wav%ex2)
  if (allocated(gm%wav%hs2)) deallocate(gm%wav%hs2, gm%wav%hm, gm%wav%hm2)
  if (allocated(gm%wav%val)) deallocate(gm%wav%val)
  if (allocated(gm%sws%r)) deallocate(gm%sws%r, gm%sws%qx, gm%sws%qy)
  if (allocated(gm%flv%fdon)) deallocate(gm%flv%fdon)
  if (allocated(gm%flv%voutrow)) deallocate(gm%flv%voutrow)
  if (allocated(gm%upmap)) deallocate(gm%upmap)
  if (allocated(gm%wmap)) deallocate(gm%wmap)
  if (allocated(gm%ct)) deallocate(gm%ct)
  if (allocated(gm%ct0)) deallocate(gm%ct0)
  if (allocated(gm%flv%rsec)) deallocate(gm%flv%rsec)
  if (allocated(gm%flv%qc)) deallocate(gm%flv%qc)
  if (allocated(gm%dbr%fx)) deallocate(gm%dbr%fx)
  if (allocated(gm%dbr%tsel)) deallocate(gm%dbr%tsel)
  if (allocated(gm%dbr%rel)) deallocate(gm%dbr%rel)
  if (allocated(gm%dbr%sld)) deallocate(gm%dbr%sld)
  if (allocated(gm%dbr%hd)) deallocate(gm%dbr%hd)
  if (gm%wlw%nsm > 0) then
    ! ランク局所の診断(受け側の土層不足で捨てた固体体積。0 なら厳密保存)
    call par_warn("geomorph: wet_lw spreading: solid volume lost to bedrock floor = " &
                  // rtoa(gm%wlw%vlost) // " m3")
  end if
  if (allocated(gm%wlw%e)) deallocate(gm%wlw%e)
  if (allocated(gm%wlw%et)) deallocate(gm%wlw%et)
  gm%wlw%nsm = 0
  gm%wlw%vlost = 0.0
  if (allocated(gm%spl%fx)) deallocate(gm%spl%fx)
  if (allocated(gm%spl%zs)) deallocate(gm%spl%zs)
  if (allocated(gm%spl%zt)) deallocate(gm%spl%zt)
  if (allocated(gm%dis%fsol)) deallocate(gm%dis%fsol)
  if (allocated(gm%dis%frn)) deallocate(gm%dis%frn)
  gm%dis%nclip = 0
  if (allocated(gm%dis%qw)) deallocate(gm%dis%qw)
  if (allocated(gm%dis%wfl)) deallocate(gm%dis%wfl)
  if (allocated(gm%dis%dzl)) deallocate(gm%dis%dzl)
  if (allocated(gm%dis%vrow)) deallocate(gm%dis%vrow)
  if (allocated(gm%dis%vtrow)) deallocate(gm%dis%vtrow)
  if (allocated(gm%rf%zmin)) deallocate(gm%rf%zmin)
  if (allocated(gm%rf%zt)) deallocate(gm%rf%zt)
  if (allocated(gm%rf%wtab)) deallocate(gm%rf%wtab)
  if (allocated(gm%rf%up)) deallocate(gm%rf%up)
  if (allocated(gm%rf%dn)) deallocate(gm%rf%dn)
  if (allocated(gm%rf%col)) deallocate(gm%rf%col)
  if (allocated(gm%rf%colt)) deallocate(gm%rf%colt)
  if (allocated(gm%rf%sup)) deallocate(gm%rf%sup)
  if (allocated(gm%rf%u)) deallocate(gm%rf%u)
  if (allocated(gm%rf%ftf)) deallocate(gm%rf%ftf)
  gm%spl%nclip = 0
  gm%spl%vout = 0.0
  gm%dbr%nrelclip = 0
  gm%dbr%nslide = 0
  gm%dbr%fsmin = huge(1.0)
  gm%dbr%nslgeo = 0
  gm%dbr%nslflow = 0
  gm%flv%nclip = 0
  gm%flv%nlim = 0
  gm%flv%vleak = 0.0
  gm%ndil = 0; gm%ncap = 0; gm%cstep = 0.0; gm%cdil = 0.0; gm%tdil = 0.0
  gm%bnk%nbank = 0; gm%bnk%nbclip = 0; gm%bnk%vbank = 0.0
  gm%bnk%nrep = 0; gm%bnk%nrclip = 0; gm%bnk%vrep = 0.0
  gm%enabled = .false.
  gm%initialized = .false.
end subroutine

end module
