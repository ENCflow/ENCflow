module m_boundary
  ! 境界条件のデータ供給層(スキーム非依存。docs/boundary_plan.md)。
  !   - 辺境界(edge): 計算領域外縁4辺の境界条件型(不透過/自由流出/長波放射/側方 Neumann/周期)。
  !     適用(離散化)は m_swflow_XX 側(ENC は boundary_uvmn)。周期(北と南の組)だけは、並列の層の
  !     ハロの折り返しで実現する(§271。m_boundary_periodic)
  !     方角と添字の正本: 西= i=1、東= i=nx、北= j=1(ラスタ上端)、
  !     南= j=ny(m_georef の北西隅原点・行順に一致)
  !   - 内部ソース(source): 湧き出し・吸い込み(複数。セル集合+
  !     流量時系列 Q(t)、負値=吸い込み)。makebdc が現時刻の
  !     セルあたり水深増分 q を毎ステップ用意し、適用は
  !     m_swflow_enc の boundary_h。
  !   - 水位規定セル群(stage): セル集合の水位を η(t) に強制する
  !     (流域出口の流出境界、背水・感潮域等。複数)。makebdc が
  !     現時刻の η を用意し、適用は boundary_h の最後
  !     (h = max(η − z, 0) のクランプ。最優先)。周囲との面フラックス
  !     は momentum が通常計算するため u,v,m,n・record に自然に乗る。
  !   - 区間流入(inflow): 外縁に接するセル区間に流量時系列 Q(t) を
  !     規定する(河川流入等。複数)。適用は boundary_uvmn(区間の
  !     外縁法線面の mn1 規定=指向性の流入。辺の型を面単位で上書き)。
  !     流入は非負(流出は stage / source を使う)。
  !   - 外部データ付き放射境界(ext): 放射辺(f_bc_* = 2)の境界セルごとに
  !     外部の水位 η_e と外向き法線流速 u_n,e を保持し、放射境界を Flather
  !     条件 u_n = u_n,e + √(g/h)(η − η_e) に一般化する(nesting_plan.md §15)。
  !     値の供給者は差し替え可能: 同一プロセスのネスト(nest_bc = 3。m_nest が
  !     毎サブステップ書く)。ファイル供給は将来。適用は boundary_uvmn の
  !     放射分岐(bcs%bc_ext_*)。
  !   - 内部水理構造物(structure): ポンプ・カルバート等の共通骨格
  !     (2つのセル集合+水理則 Q+質量保存転送。§22)。設定は独立
  !     ファイル fn_structure、実装は submodule m_boundary_structure。
  !     makebdc が水理則で目標流量を決め、適用は boundary_h の転送節。
  ! 族が肥大したら族別モジュールに分割する(boundary_plan.md §4.1。
  ! 内部水理構造物族は 2026-08-07 に submodule へ分割済み)
  use, intrinsic :: iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state
  use m_parallel, only : par_stop, par_warn, par_info, is_root, dcp, par_copied_row, &
                       par_allreduce_sumr, par_allreduce_maxi
  use m_util, only : itoa
  use m_sedform, only : t_ceqpar, sed_ceq, sed_cbar_river, sed_beta_prof    ! 区間流入の平衡濃度給砂(§84.9)
  use list_boundary, only : t_list_boundary, list_boundary_read, list_boundary_read_sides, &
                            nbsrcmax, nsrccmax, nsrcvmax
  use list_geomorph, only : nbmixmax         ! 混合粒径の粒径階の上限(区間流入の給砂の粒径階。§84.19)
  use m_gwflow_conduit, only : t_gwcond      ! 機場の管路取水が参照する管路層の状態(型のみ)
  implicit none
  private

  public :: t_boundary
  public :: m_boundary_periodic
  public :: m_boundary_init
  public :: m_boundary_set_etaref
  public :: m_boundary_set_stage_start
  public :: m_boundary_set_ceq
  public :: m_boundary_ext_setup
  public :: m_boundary_dispose
  public :: m_boundary_makebdc
  public :: m_boundary_dam_seed
  public :: m_boundary_dam_record
  public :: m_boundary_struct_record      ! ポンプ・カルバート・分水の流量の台帳(§156)
  public :: m_boundary_dam_gwcheck
  public :: m_boundary_dam_gwforce
  public :: m_boundary_dam_count, m_boundary_dam_has_ext, m_boundary_dam_get   ! BMI 用(§133)
  public :: m_boundary_dam_set_target, m_boundary_dam_cell
  public :: dam_operate, dam_sink, dam_draw, e_struct_dam, e_struct_culvert
  public :: e_bc_wall, e_bc_outflow, e_bc_radiation, e_bc_neumann, e_bc_periodic, e_bc_inflow
  public :: e_ext_none, e_ext_nest
  public :: e_side_w, e_side_e, e_side_n, e_side_s
  ! 共有補助手続き(submodule m_boundary_structure も使う)。private のままだと
  ! gfortran が全呼び出しをインライン化してシンボルを局所化・消去し、
  ! submodule からのホスト結合参照がリンク不能になる(実際に踏んだ)
  public :: interp_series, read_cell_file2
  public :: read_val_file2               ! 時系列の汎用読み込み(m_gwflow_pump も使う)

  ! 辺境界の型コード
  integer, parameter :: e_bc_wall = 0      ! 不透過(既定)
  integer, parameter :: e_bc_outflow = 1   ! 自由流出(洪水向け: 通過流+段落ち)
  integer, parameter :: e_bc_radiation = 2 ! 長波放射(津波向け: 水位偏差を透過)
  integer, parameter :: e_bc_neumann = 3   ! 側方 Neumann(沿岸流向け: 境界の法線方向の水位・
                                           !   地盤の勾配 0 で境界面の運動方程式を解く。§90)
  integer, parameter :: e_bc_periodic = 4  ! 周期(北と南の辺の組だけ。§271)。並列の層が両端の行を
                                           !   折り返すので、離散化の層には不透過として渡す
                                           !   (btype には入らない)
  integer, parameter :: e_bc_inflow = 9    ! 流量規定面(区間流入。面単位の内部型。
                                           !   f_bc_* の値としては指定不可。利用者向けの
                                           !   型番号と衝突しない値に置く)

  ! 外部データ付き放射境界の供給者
  integer, parameter :: e_ext_none = 0     ! 族なし
  integer, parameter :: e_ext_nest = 1     ! 同一プロセスのネスト(nest_bc = 3。m_nest が書く)

  ! 辺番号(btype の添字)
  integer, parameter :: e_side_w = 1       ! 西 (i=1)
  integer, parameter :: e_side_e = 2       ! 東 (i=nx)
  integer, parameter :: e_side_n = 3       ! 北 (j=1: ラスタ上端)
  integer, parameter :: e_side_s = 4       ! 南 (j=ny)

  ! init に早期 return 経路があるため全成分デフォルト初期化必須(§13)
  type t_bound_edge
    integer :: btype(1:4) = e_bc_wall      ! 4辺の境界条件型 (W, E, N, S)
    real :: eta_man(1:4) = -9999.0         ! 基準水位の明示指定値 (-9999=未指定)
    real, allocatable :: eta_cell(:,:)     ! 確定した基準水位(セル別。
                                           !   (j,W/E)・(i,N/S)。set_etaref が構築)
  end type

  type t_bound_ext                         ! 外部データ付き放射境界(Flather。nesting_plan §15)
    integer :: ncell = 0                   ! 境界セル(面エントリ)数。0 = 族なし。角は辺ごとに複製
    integer, allocatable :: cell(:,:)      ! セル座標 (1:2, 1:ncell)
    integer, allocatable :: side(:)        ! 各エントリの辺 (e_side_*)
    real, allocatable :: eta(:)            ! 現時刻の外部水位 η_e (m。z と同じ標高基準)
    real, allocatable :: une(:)            ! 現時刻の外部流速の辺の外向き法線成分 u_n,e (m/s)
    logical, allocatable :: act(:)         ! 現時刻に有効か(偽 = その面を閉じる。供給側が乾いている等)
    integer :: provider = e_ext_none       ! 供給者(e_ext_*)
  end type

  type t_bound_src                         ! 湧き出し・吸い込み1個
    integer :: ncell = 0                   ! セル数
    integer, allocatable :: cell(:,:)      ! セル座標 (1:2, 1:ncell)
    integer :: nval = 0                    ! 時系列データ数
    real, allocatable :: val(:,:)          ! 時系列 (1:2, 1:nval) (s, m3/s)
    real :: q = 0.0                        ! 現時刻のセルあたり水深増分 (m)。
                                           !   等体積分配の dx·dy 換算値で、
                                           !   空隙率 gv は適用側で除す
  end type

  type t_bound_stage                       ! 水位規定セル群1個
    integer :: ncell = 0                   ! セル数
    integer, allocatable :: cell(:,:)      ! セル座標 (1:2, 1:ncell)
    integer :: nval = 0                    ! 時系列データ数
    real, allocatable :: val(:,:)          ! 時系列 (1:2, 1:nval) (s, m)。
                                           !   固定値指定は1点時系列に退化
    real :: eta = 0.0                      ! 現時刻の規定水位 (m)
    real :: cq = 0.0                       ! 現時刻の輸送物質(水質)の境界濃度 (g/m3 = mg/L)。
                                           !   水位規定セルは輸送物質にとって「系外の水」で、
                                           !   流入はこの濃度(既定 0 = 清水)。m_wq が
                                           !   wq_stage_conc/series から書く。§30.9
  end type

  type t_bound_inflow                      ! 区間流入1個
    integer :: ncell = 0                   ! 面エントリ数(角セルは辺ごとに複製)
    integer, allocatable :: cell(:,:)      ! セル座標 (1:2, 1:ncell)
    integer, allocatable :: side(:)        ! 各エントリの辺 (e_side_*)
    integer :: nval = 0                    ! 時系列データ数
    real, allocatable :: val(:,:)          ! 時系列 (1:2, 1:nval) (s, m3/s)
    real :: q = 0.0                        ! 現時刻の流量 (m3/s)
    integer :: dist = 0                    ! 区間内の配分モード(0:開口幅で均等、
                                           !   1:水深按分=流入流速一様、
                                           !   2:通水能按分=重み h^{5/3})
    integer :: nsval = 0                   ! 流入土砂濃度の時系列データ数(0=指定なし)
    real, allocatable :: sval(:,:)         ! 濃度時系列 (1:2, 1:nsval) (s, m3/m3)
    integer :: nqsval = 0                  ! 流入流砂量の時系列データ数(0=指定なし。
                                           !   濃度時系列と区間ごとに排他)
    real, allocatable :: qsval(:,:)        ! 流砂量時系列 (1:2, 1:nqsval) (s, m3/s 固体体積)
    real :: cs = 0.0                       ! 現時刻の流入体積濃度 (m3/m3)。
                                           !   流砂量指定では cs = Qs(t)/Q(t) の等価濃度
                                           !   (注入総量 = Qs・dt が厳密。Q=0 の間は
                                           !   注入されない=水が運ぶ)
    integer :: ncsclip = 0                 ! 等価濃度の上限クリップ発動回数
    integer :: nqbval = 0                  ! 流入の掃流砂流砂量の時系列データ数(0=指定なし。§84.9)
    real, allocatable :: qbval(:,:)        ! 掃流砂流砂量時系列 (1:2, 1:nqbval) (s, m3/s 固体体積)
    real :: qb = 0.0                       ! 現時刻の掃流砂流砂量 (m3/s 固体体積)
    ! 混合粒径(geomorph の f_bedmix。developer.md §84.19、docs/mixed_sediment_plan.md §3.6)の給砂の粒径階:
    ! 粒径階ごとの時系列(fn_inflow_qbmix)か、合計 qbval の一定の組成(inflow_qbfrac)
    integer :: nqbmval = 0                 ! 粒径階ごとの時系列のデータ数(0 = 指定なし)
    real, allocatable :: qbmval(:,:)       ! 粒径階ごとの時系列 (1:1+nc, 1:nqbmval) (s, m3/s 固体体積 × nc)
    integer :: kqbm = 1                    ! 粒径階ごとの時系列の内挿の区間の控え(時刻は単調に進む)
    integer :: nqbfrac = 0                 ! 合計の組成の粒径階の数(0 = 指定なし)
    real :: qbfrac(1:nbmixmax) = 0.0       ! 合計の組成(和 1)
    ! 混合粒径と土石流の併用(geomorph の f_bedmix と f_debris。developer.md §139)の流入土砂(cs)の粒径階の
    ! 組成: 一定の組成(inflow_csfrac)か、組成の時系列(fn_inflow_csfrac)
    integer :: ncsfrac = 0                 ! 一定の組成の粒径階の数(0 = 指定なし)
    real :: csfrac(1:nbmixmax) = 0.0       ! 一定の組成(和 1)
    integer :: ncsfval = 0                 ! 組成の時系列のデータ数(0 = 指定なし)
    real, allocatable :: csfval(:,:)       ! 組成の時系列 (1:1+nc, 1:ncsfval) (s, 割合 × nc。各時刻の和 1)
    integer :: kcsf = 1                    ! 組成の時系列の内挿の区間の控え(時刻は単調に進む)
    integer :: cs_eq = 0                   ! 浮遊砂の平衡濃度給砂(1: 流入濃度 = cs_fac × 流入セルの平衡濃度)
    real :: cs_fac = 1.0                   ! 平衡濃度給砂の倍率
  end type

  ! 内部水理構造物族の水理則の共通インターフェース(§22)。
  ! 目標流量 Q を上下流の基準値の純関数として返す(履歴状態なし)。
  ! 引数に t_structure 自身を渡さないのは前方参照の循環を避けるため
  ! (手続きポインタ成分の interface は型定義より前に必要)
  abstract interface
    function i_struct_law(rule, nrule, geom, refu, refd, ca) result(q)
      real, intent(in) :: rule(:,:)        ! 運転ルール折れ線(種別ごとの意味)
      integer, intent(in) :: nrule         ! 折れ線の点数
      real, intent(in) :: geom(:)          ! 形状等の定数(種別ごとの意味)
      real, intent(in) :: refu             ! 取水(上流)側の基準値 (m)
      real, intent(in) :: refd             ! 吐口(下流)側の基準値 (m)
      real, intent(in) :: ca               ! 流入口の集積流木の損失係数 C_A(カルバートの
                                           !   culv_jam = 1 だけが使う。ほかは 0。§50.8)
      real :: q                            ! 目標流量 (m3/s。符号付き >0 = cin→cout)
    end function
  end interface

  ! 内部水理構造物の種別コード
  integer, parameter :: e_struct_pump = 1     ! 排水ポンプ
  integer, parameter :: e_struct_culvert = 2  ! カルバート(矩形断面・双方向)
  integer, parameter :: e_struct_diversion = 3 ! 分水(rating による受動的な一方向取水)
  integer, parameter :: e_struct_dam = 4      ! ダム(捕捉帯吸収+hrs バケツ+運転ルール放流)

  type t_structure                         ! 内部水理構造物1基(§22)。
                                           !   共通骨格: 取水セル群 cin → 吐口セル群
                                           !   cout(または域外)+ 水理則 law による
                                           !   目標流量 Q + 質量保存転送(適用は
                                           !   boundary_h)。水理則は手続きポインタ
                                           !   成分で切り替える(排他切替の様式)
    integer :: kind = 0                    ! 種別 (e_struct_*)
    integer :: ncin = 0                    ! 取水セル数
    integer, allocatable :: cin(:,:)       ! 取水セル座標 (1:2, 1:ncin)
    integer :: ncout = 0                   ! 吐口セル数(0 = 域外排水。ポンプのみ)
    integer, allocatable :: cout(:,:)      ! 吐口セル座標 (1:2, 1:ncout)
    integer :: f_ref = 0                   ! 基準の選択(種別ごとの意味。ポンプ:
                                           !   0=水位η, 1=水深h。代表セル=各セル群の
                                           !   先頭)
    integer :: src = 0                     ! 取水源(ポンプのみ。0:地表水(ため池
                                           !   自動), 1:管路連続体層 s%hgc。§46.5 (8a)。
                                           !   1 のとき f_ref の意味は 0=管路水頭,
                                           !   1=貯留量 hgc (m 柱状) に読み替わる)
    integer :: nrule = 0                   ! 運転ルール折れ線の点数
    real, allocatable :: rule(:,:)         ! 折れ線 (1:2, 1:nrule) (基準値 m, m3/s)。
                                           !   ポンプの一定流量 pump_q0 は1点折れ線に
                                           !   退化。線形補間・範囲外端値(=現在状態の
                                           !   純関数。履歴状態なし)
    real :: geom(1:13) = 0.0               ! 形状等の定数(種別ごとの意味。ポンプは未使用)
    integer :: jam = 0                     ! カルバートのみ。1: 取水している側のセル群で流木を
                                           !   捕捉し(m_driftwood)、その集積の損失を流量則に
                                           !   入れる(structure_makebdc。culv_jam。§50.8)
    integer :: gcell(1:2) = 0              ! カルバートのみ。開度ルールの基準セル (i, j)(culv_gate_ref = 2 の
                                           !   とき。geom(9) = 2。開度は law の外で掛ける。§156.7)
    procedure(i_struct_law), pointer, nopass :: law => null()  ! 水理則(ダムは不使用=null。
                                           !   評価は boundary_h のダム節 → dam_operate)
    real :: q = 0.0                        ! 現時刻の目標流量 (m3/s。makebdc が更新。
                                           !   符号付き >0 = cin→cout。ダムは常に 0)
    ! ---- 流量の台帳(ポンプ・カルバート・分水。§156。CSV 出力用の純診断 = save 対象外。
    !      値は全ランク同値: 基準値と転送体積はどちらも総和 allreduce の後の値)----
    integer :: num = 0                     ! 型の中の番号(namelist の n。台帳のファイル名に使う)
    real :: refu = 0.0                     ! 最後のステップの取水(上流)側の基準値(makebdc が書く)
    real :: refd = 0.0                     ! 最後のステップの吐口(下流)側の基準値(同上)
    real(real64) :: vsum = 0.0_real64      ! 実際に送った体積の累積 (m3。符号付き >0 = cin→cout。
                                           !   この計算の開始時刻(再開なら再開の時刻)から。
                                           !   m_swflow_enc_calc が boundary_h の後に足す)
    real(real64) :: vrec = 0.0_real64      ! 台帳の前の行を書いたときの vsum
    ! ---- 以下はダム・湖沼(e_struct_dam)専用 ----
    integer :: dmode = 0                   ! 運転モード (0:水位固定湖沼, 1:一定量,
                                           !   2:一定率カット, 3:自然調節,
                                           !   4:放流量の時系列, 5:貯水位の時系列。§132,
                                           !   6:外部運転 = BMI の目標放流量。§133)
    real :: vfl = 0.0                      ! 運転の放流が下げない床の貯水量 (m3)。
                                           !   制限水位 dam_hlim の貯水量(モード1,2)。
                                           !   省略時は Vmin = geom(1)(従来の死水の下限)
    real :: qon = -1.0                     ! 洪水調節開始流量 (m3/s。モード2。負=指定なし)
    real :: qcap = -1.0                    ! 放流量の上限 (m3/s。モード2 の dam_qmax。負=指定なし)
    real :: qext = 0.0                     ! 外部運転(モード6)の目標放流量 (m3/s。0 以上。init は
                                           !   dam_q0、以後は BMI の set が次の set まで持続。
                                           !   save しない = 再開時は dam_q0 に戻る。§133)
    integer :: nts = 0                     ! 時系列の点数(モード4,5)
    real, allocatable :: ts(:,:)           ! 時系列 (1:2, 1:nts) (時刻 s, 放流量 m3/s
                                           !   または水位 m)。interp_series で補間
    integer :: lref = 0                    ! >0: 湖沼参照(b%struct の通し番号)。自前の
                                           !   湖面を持たず参照先の貯留から自分の運転則で
                                           !   引く追加の放流工(§22。貯留幾何は init が
                                           !   参照先からコピー済み)
    integer :: gwf = 0                     ! 1: 湖水位を湖面セルの地下水頭に強制
                                           !   (dam_gw。§22 第3弾。適用は
                                           !   m_boundary_dam_gwforce)
    integer :: nhv = 0                     ! HV 曲線の点数
    real, allocatable :: hv(:,:)           ! HV 曲線 (1:2, 1:nhv) (水位 m, 貯水量 m3。
                                           !   両列とも単調増加。区間は直線補間)
    ! ダムの診断量(dam_operate が毎ステップ更新。決定的総和により全ランク
    ! 同値。CSV 出力用の純診断=save 対象外。貯留の状態は s%hrs のみ)
    real :: dv = 0.0                       ! 現在貯水量 (m3)
    real :: dh = 0.0                       ! 現在水位 (m)
    real :: dqin = 0.0                     ! 流入量 (m3/s。捕捉帯吸収の積算)
    real :: dqout = 0.0                    ! 放流量 (m3/s。ルール分)
    real :: dqsp = 0.0                     ! スピル (m3/s。サーチャージ超過の強制放流)
    real :: dqgw = 0.0                     ! 湖→地下水の交換率 (m3/s。dam_gw 有効時のみ
                                           !   非ゼロ。負 = 地下水→湖)
    integer :: un = 0                      ! ダム CSV・流量の台帳 CSV の装置番号(rank0。
                                           !   ダムはダム CSV、ほかの型は流量の台帳。§156)
  end type

  type t_boundary
    type(t_bound_edge) :: edge             ! 辺境界
    type(t_bound_ext) :: ext               ! 外部データ付き放射境界(nesting_plan §15。
                                           !   供給者が m_boundary_ext_setup で登録する)
    integer :: nsrc = 0                    ! ソース数
    type(t_bound_src), allocatable :: src(:)  ! 湧き出し・吸い込み
    integer :: nstage = 0                  ! 水位規定セル群の数
    type(t_bound_stage), allocatable :: stage(:)  ! 水位規定セル群
    integer :: ninflow = 0                 ! 区間流入の数
    type(t_bound_inflow), allocatable :: inflow(:)  ! 区間流入
    real, allocatable :: cqin(:,:)         ! 境界流入の輸送物質濃度テーブル (g/m3 =
                                           !   mg/L。m_wq が確保し、init と毎ステップ更新。§30.11)
    real, allocatable :: qbin(:,:)         ! 区間流入の掃流砂流砂量のセル別テーブル (m3/s 固体体積。
                                           !   指定区間が 1 つでもあれば確保。geomorph が河床源泉として読む。§84.9)
    integer :: nqbclass = 0                ! 区間流入の給砂の粒径階の数(混合粒径。0 = 粒径階の指定なし。§84.19)
    real, allocatable :: qbink(:,:,:)      ! 粒径階ごとの給砂のセル別テーブル (ish:ieh, jsh:jeh, 1:nqbclass)
                                           !   (m3/s 固体体積。geomorph の混合粒径が河床源泉として読む)
    integer :: ncsclass = 0                ! 流入土砂の組成の粒径階の数(混合粒径と土石流の併用。0 = 組成の
                                           !   指定なし。§139)
    real, allocatable :: csink(:,:,:)      ! 粒径階ごとの境界流入濃度のセル別テーブル (ish:ieh, jsh:jeh,
                                           !   1:ncsclass) (m3/m3)。csin × 粒径階の割合。組成の指定のある区間が
                                           !   1 つでもあれば確保し、makebdc が毎ステップ自帯の行に書く。
                                           !   swflow_enc が粒径階ごとの土砂柱の移流の風上濃度として読む
    real, allocatable :: csin(:,:)         ! 境界流入濃度のセル別テーブル (m3/m3)。
                                           !   濃度指定のある区間が1つでもあれば確保し、
                                           !   makebdc が毎ステップ現時刻値を書く。
                                           !   swflow_enc の advect_scalar が境界面からの
                                           !   流入の風上濃度として読む(未確保=全て清水)
    type(t_ceqpar) :: ceqpar               ! 平衡濃度給砂(inflow_cs_eq = 1)が使う平衡濃度式の係数。geomorph の
    logical :: have_ceq = .false.          !   浮遊砂の初期化が m_boundary_set_ceq で登録する(have_ceq = 登録済み。
                                           !   インスタンスごとに持つ。§84.9・§167)
    integer :: nstruct = 0                 ! 内部水理構造物の数
    type(t_structure), allocatable :: struct(:)  ! 内部水理構造物(§22)
    logical :: pump_src_checked = .false.  ! 管路取水ポンプ(f_pump_src=1)の遅延検査済み
                                           !   (boundary init は gwflow init より先のため
                                           !   最初の makebdc で検査する。structure_makebdc)
    real(real64) :: st_trec = -1.0_real64  ! 構造物の流量の台帳の前の行の時刻 (s。負 = まだ
                                           !   書いていない。§156)
    logical :: initialized = .false.
  end type

  ! 内部水理構造物族の実装は submodule m_boundary_structure(§22)
  interface
    module subroutine init_structure(b, p, g)
      type(t_boundary), intent(inout) :: b
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
    end subroutine
    module subroutine structure_makebdc(b, p, g, s, gwc)
      type(t_boundary), intent(inout) :: b
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(in) :: s
      type(t_gwcond), intent(in) :: gwc     ! 管路層(f_pump_src=1 の取水水頭。m_gwflow が所有)
    end subroutine
    ! ダムの初期貯留を s%hrs に投入する(m_state_init の後・フレッシュ
    ! ラン時のみ。restore 時は復元された hrs をそのまま使う)
    module subroutine m_boundary_dam_seed(b, p, g, s)
      type(t_boundary), intent(inout) :: b   ! 初期診断量(V,H)を書く
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
    end subroutine
    ! ダムの毎ステップ運転(boundary_h のダム節から呼ばれる)。
    ! 吸収体積・貯留体積の行部分和(呼び出し側が構築)を決定的総和し、
    ! 運転ルールで放流量を決め、担当帯の s%hrs を比例縮小して引き落とす。
    ! 戻り値 vdraw = 放流+スピルの総体積 (m3。呼び出し側が放流セルへ分配)
    module subroutine dam_operate(b, ist, p, g, s, vabs_row, vrow, vdraw)
      type(t_boundary), intent(inout) :: b
      integer, intent(in) :: ist
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real(real64), intent(in) :: vabs_row(dcp%js:)
      real(real64), intent(in) :: vrow(dcp%js:)
      real, intent(out) :: vdraw
    end subroutine
    ! 水位固定湖沼(放流セルなし。dmode=0)の毎ステップ処理: 呼び出し側が
    ! 消去した到達水の行部分和を決定的総和し、診断量のみ更新する
    module subroutine dam_sink(b, ist, p, vabs_row)
      type(t_boundary), intent(inout) :: b
      integer, intent(in) :: ist
      type(t_sysparam), intent(in) :: p
      real(real64), intent(in) :: vabs_row(dcp%js:)
    end subroutine
    ! 湖沼参照構造物(lref>0)の毎ステップ運転: 参照先湖沼の貯留から
    ! 自分の運転則で引き落とし体積を決め、湖沼の hrs を比例縮小する
    ! (参照先の dam_operate の後に呼ぶこと=番号順。collective なし)
    module subroutine dam_draw(b, ist, p, g, s, vdraw)
      type(t_boundary), intent(inout) :: b
      integer, intent(in) :: ist
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(out) :: vdraw
    end subroutine
    ! ダム CSV(t, H, V, Qin, Qout, Qspill, Qgw)の1行出力(記録間隔で呼ぶ)
    module subroutine m_boundary_dam_record(b, p, s)
      type(t_boundary), intent(in) :: b
      type(t_sysparam), intent(in) :: p
      type(t_state), intent(in) :: s
    end subroutine
    ! ポンプ・カルバート・分水の流量の台帳(t, 区間の平均流量 Q, 累積体積 V, 目標流量,
    ! 基準値 2 つ)の1行出力(記録間隔で全ランクが呼ぶ。collective なし。書くのは rank0。§156)
    module subroutine m_boundary_struct_record(b, p, s)
      type(t_boundary), intent(inout) :: b   ! 前の行の時刻と累積体積を控える
      type(t_sysparam), intent(in) :: p
      type(t_state), intent(in) :: s
    end subroutine
    ! 湖水位の地下水頭強制(dam_gw)の前提検査(gwflow init の後に呼ぶ。
    ! gw_ok = gwflow 有効かつ側方流有効)
    module subroutine m_boundary_dam_gwcheck(b, gw_ok)
      type(t_boundary), intent(in) :: b
      logical, intent(in) :: gw_ok
    end subroutine
    ! 湖水位の地下水頭強制の適用(gwflow と同周期・m_gwflow_calc_vert の直前に
    ! 呼ぶ。湖面セルの hg を規定水頭相当へ設定し、差分体積を湖の貯留と
    ! 交換・計上する。§22 第3弾)
    module subroutine m_boundary_dam_gwforce(b, p, g, s, dts)
      type(t_boundary), intent(inout) :: b
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      real, intent(in) :: dts        ! gwflow の実効時間刻み (s)
    end subroutine
    ! --- BMI 向けのダムの量の読み書き(§133。m_main が使う)---
    ! ダム・湖沼の数(&list_struct_dam の番号の数。追加の放流工・水位固定湖沼を含む)
    module function m_boundary_dam_count(b) result(n)
      type(t_boundary), intent(in) :: b
      integer :: n
    end function
    ! 外部運転(f_dam_mode = 6)のダムがあるか
    module function m_boundary_dam_has_ext(b) result(yes)
      type(t_boundary), intent(in) :: b
      logical :: yes
    end function
    ! ダムの量を番号順に vals(1:ダム数) へ写す。what = 'h'(水位 m)、'v'(貯水量 m3)、
    ! 'qin'・'qout'・'qsp'(流入・放流・スピル m3/s)、'qtgt'(目標放流量: 外部運転の
    ! ダムは qext、ほかはその運転則の放流 = qout)。値はこの歩の終わりの診断量
    ! (dam_operate が決定的総和で更新済み = 全ランク同値)
    module subroutine m_boundary_dam_get(b, what, vals)
      type(t_boundary), intent(in) :: b
      character(len=*), intent(in) :: what
      real, intent(out) :: vals(:)
    end subroutine
    ! 外部運転のダムの目標放流量を vals(1:ダム数)(番号順)から設定する。ほかの
    ! ダムの要素は無視する。値の検査(0 以上)と全ランクへの配布は呼び出し側
    module subroutine m_boundary_dam_set_target(b, vals)
      type(t_boundary), intent(inout) :: b
      real, intent(in) :: vals(:)
    end subroutine
    ! ダム k(番号順)の代表セル (i, j): 捕捉集合の先頭セル。捕捉集合を持たない
    ! 追加の放流工(dam_lake)は放流セルの先頭
    module subroutine m_boundary_dam_cell(b, k, i, j)
      type(t_boundary), intent(in) :: b
      integer, intent(in) :: k
      integer, intent(out) :: i, j
    end subroutine
  end interface

contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! 周期境界(北と南の辺の組。f_bc_n = f_bc_s = 4。§271)を使うかを返す
!   写しの行(dcp%nwrap)は格子データを読む前に決まっている必要があるので、m_main が
!   m_geoinfo_init より前に呼ぶ(境界条件の本体 m_boundary_init は格子の確定の後)。型の検証は
!   init_edge が行う。周期のときは、反対側の行を正しく見ることを確かめた機能(test/periodic)
!   だけを通し、ほかの機能の設定ファイルがあれば止める(それぞれの機能の中の設定の一部は、
!   その機能の init が dcp%nwrap を見て止める)
!----------------------------------------------------------------------
function m_boundary_periodic(p, multi) result(yes)
  type(t_sysparam), intent(in) :: p
  logical, intent(in) :: multi           ! 複数インスタンス(ネストなど)か
  logical :: yes
  integer :: f_bc(1:4)
  character(:), allocatable :: names

  call list_boundary_read_sides(p, f_bc)
  yes = f_bc(e_side_n) == e_bc_periodic .and. f_bc(e_side_s) == e_bc_periodic
  if (.not. yes) return

  if (p%f_gridsystem /= 0) then
    call par_stop("list_bound_edge: the periodic boundary requires the ENC grid system (f_gridsystem=0)")
  end if
  if (multi .or. len_trim(p%fn_nest) > 0) then
    call par_stop("list_bound_edge: the periodic boundary cannot be combined with nesting or multiple instances")
  end if
  names = ""
  call add_name(p%fn_structure, "fn_structure")
  call add_name(p%fn_channel, "fn_channel")
  call add_name(p%fn_wave, "fn_wave")
  call add_name(p%fn_gwflow, "fn_gwflow")
  call add_name(p%fn_intercept, "fn_intercept")
  call add_name(p%fn_evap, "fn_evap")
  call add_name(p%fn_meteo, "fn_meteo")
  call add_name(p%fn_wq, "fn_wq")
  call add_name(p%fn_snow, "fn_snow")
  call add_name(p%fn_glacier, "fn_glacier")
  call add_name(p%fn_lavaflow, "fn_lavaflow")
  call add_name(p%fn_bedmotion, "fn_bedmotion")
  call add_name(p%fn_salt, "fn_salt")
  call add_name(p%fn_swi, "fn_swi")
  call add_name(p%fn_driftwood, "fn_driftwood")
  call add_name(p%fn_drifters, "fn_drifters")
  call add_name(p%fn_vegloss, "fn_vegloss")
  call add_name(p%fn_bldgdebris, "fn_bldgdebris")
  call add_name(p%fn_vz, "fn_vz")
  call add_name(p%fn_sfm, "fn_sfm")
  call add_name(p%fn_paddy, "fn_paddy")
  if (len(names) > 0) then
    call par_stop("list_bound_edge: the periodic boundary (f_bc_n = f_bc_s = 4) does not support:"//names)
  end if

contains
  subroutine add_name(fn, name)
    character(len=*), intent(in) :: fn, name
    if (len_trim(fn) > 0) names = names//" "//name
  end subroutine
end function


!----------------------------------------------------------------------
! 境界条件の読み込み・検証・位置解決(初期化ゾーン2: 全域マスク前提)
!----------------------------------------------------------------------
subroutine m_boundary_init(b, p, g)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_boundary) :: list

  b%initialized = .true.

  !--- 境界条件パラメータファイル(fn_boundary)の族 ---
  if (len_trim(p%fn_boundary) > 0) then
    call list_boundary_read(p, list)

    !--- 辺境界 ---
    call init_edge(b, g, list)

    !--- 内部ソース(湧き出し・吸い込み) ---
    call init_source(b, p, g, list)

    !--- 水位規定セル群 ---
    call init_stage(b, p, g, list)

    !--- 区間流入 ---
    call init_inflow(b, p, g, list)
  end if

  !--- 内部水理構造物族(独立ファイル fn_structure。fn_boundary の
  !    有無に依らず初期化する。§22)---
  call init_structure(b, p, g)

end subroutine


!----------------------------------------------------------------------
! 現時刻の境界条件値を用意する(毎ステップ、swflow より前に呼ぶ)
!----------------------------------------------------------------------
subroutine m_boundary_makebdc(b, p, g, s, gwc)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_gwcond), intent(in) :: gwc      ! 管路層の状態(機場の管路取水が参照。m_gwflow が所有)
  integer :: isrc, istage, ifl
  real :: q

  !--- 各ソースの現時刻の流量をセル1個・1ステップあたりの水深増分に換算 ---
  do isrc = 1, b%nsrc
    q = interp_series(b%src(isrc)%val, b%src(isrc)%nval, s%t)
    b%src(isrc)%q = q / (b%src(isrc)%ncell * g%dx * g%dy) * p%dt
  end do

  !--- 各水位規定セル群の現時刻の規定水位を補間 ---
  do istage = 1, b%nstage
    b%stage(istage)%eta = interp_series(b%stage(istage)%val, b%stage(istage)%nval, s%t)
  end do

  !--- 各区間流入の現時刻の流量を補間 ---
  do ifl = 1, b%ninflow
    b%inflow(ifl)%q = interp_series(b%inflow(ifl)%val, b%inflow(ifl)%nval, s%t)
    ! 流入土砂濃度(指定のある区間のみ)。セル別テーブルは自帯の行だけ書く
    ! (advect_scalar が読むのは自帯セルのみ=ハロ不要)
    if (b%inflow(ifl)%nsval > 0) then
      b%inflow(ifl)%cs = interp_series(b%inflow(ifl)%sval, b%inflow(ifl)%nsval, s%t)
    else if (b%inflow(ifl)%nqsval > 0) then
      ! 流砂量指定: cs = Qs/Q の等価濃度に還元(按分が水と自動連動し、
      ! 注入総量 = cs×流入水量 = Qs・dt が厳密)。Q=0 の間は注入なし。
      ! Qs/Q が体積濃度として非物理(>=1)になる設定はクリップして
      ! dispose で警告する(黙らない)
      block
        real :: qs2
        qs2 = interp_series(b%inflow(ifl)%qsval, b%inflow(ifl)%nqsval, s%t)
        if (b%inflow(ifl)%q > 0.0) then
          b%inflow(ifl)%cs = qs2 / b%inflow(ifl)%q
          if (b%inflow(ifl)%cs >= 1.0) then
            b%inflow(ifl)%cs = 1.0
            b%inflow(ifl)%ncsclip = b%inflow(ifl)%ncsclip + 1
          end if
        else
          b%inflow(ifl)%cs = 0.0
        end if
      end block
    end if
    if (b%inflow(ifl)%nsval > 0 .or. b%inflow(ifl)%nqsval > 0) then
      block
        integer :: m2, i2, j2
        do m2 = 1, b%inflow(ifl)%ncell
          i2 = b%inflow(ifl)%cell(1,m2)
          j2 = b%inflow(ifl)%cell(2,m2)
          if (j2 >= dcp%js .and. j2 <= dcp%je) b%csin(i2,j2) = b%inflow(ifl)%cs
        end do
      end block
    end if
    ! 混合粒径と土石流の併用の粒径階ごとの流入濃度(§139): 上の cs に粒径階の割合(一定か時系列の内挿)を掛ける
    if (b%inflow(ifl)%ncsfrac > 0 .or. b%inflow(ifl)%ncsfval > 0) then
      block
        integer :: m2, i2, j2, nc
        real :: fk(1:nbmixmax), sm
        nc = b%ncsclass
        if (b%inflow(ifl)%ncsfval > 0) then
          call interp_series_multi(b%inflow(ifl)%csfval, b%inflow(ifl)%ncsfval, nc, s%t, &
                                   b%inflow(ifl)%kcsf, fk)
          sm = sum(fk(1:nc))
          if (sm > 0.0) fk(1:nc) = fk(1:nc) / sm
        else
          fk(1:nc) = b%inflow(ifl)%csfrac(1:nc)
        end if
        do m2 = 1, b%inflow(ifl)%ncell
          i2 = b%inflow(ifl)%cell(1,m2)
          j2 = b%inflow(ifl)%cell(2,m2)
          if (j2 >= dcp%js .and. j2 <= dcp%je) b%csink(i2,j2,1:nc) = b%inflow(ifl)%cs * fk(1:nc)
        end do
      end block
    end if
    ! 浮遊砂の平衡濃度給砂(§84.9): 流入セルごとに、そのセルの無次元掃流力
    ! (geomorph の浮遊砂と同じマニング閉じ)から平衡濃度を評価し倍率を乗じる。
    ! 乾いたセルは 0。係数は geomorph の init_suspend が m_boundary_set_ceq で b に登録済み。
    ! 混合粒径(s%bmf がある)では、流入セルの交換層の粒径階 1 の割合も掛ける(河床からの巻き上げと
    ! 同じ = 流入が流入セルの河床と釣り合う。掛けないと割合が 1 未満のとき入口に粒径階 1 が溜まる。§123.7)
    ! 砂粒の粗度 sed_rn は巻き上げと同じく τ* に使い、沈降の係数を流れで変えるとき(f_suspbeta = 1)は平衡の
    ! 水深平均濃度 C_eq/β にする(一定の susp_beta では割らない。§212)
    if (b%inflow(ifl)%cs_eq > 0) then
      if (.not. b%have_ceq) then
        call par_stop("list_bound_inflow: inflow_cs_eq=1 requires suspended sediment (f_suspend=1)")
      end if
      block
        integer :: m2, i2, j2
        real :: hh, taus
        logical :: bmx
        bmx = allocated(s%bmf)
        do m2 = 1, b%inflow(ifl)%ncell
          i2 = b%inflow(ifl)%cell(1,m2)
          j2 = b%inflow(ifl)%cell(2,m2)
          if (j2 < dcp%js .or. j2 > dcp%je) cycle
          b%csin(i2,j2) = 0.0
          if (s%h(i2,j2) <= p%dd) cycle
          hh = max(s%h(i2,j2), p%dv)
          if (b%ceqpar%form == 4) then
            ! 川の流砂量の式(f_esform = 4)は、水深平均の濃度そのもの(β で割らない。§255)
            b%csin(i2,j2) = b%inflow(ifl)%cs_fac * sed_cbar_river(b%ceqpar%sgrav, b%ceqpar%gg, b%ceqpar%d50, &
                                                                  b%ceqpar%esa, s%vv(i2,j2), hh)
          else
            taus = min(g%rn(i2,j2), b%ceqpar%rns)**2 * s%vv(i2,j2)**2 / (b%ceqpar%sgrav * b%ceqpar%d50 * hh**(1.0/3.0))
            b%csin(i2,j2) = b%inflow(ifl)%cs_fac * sed_ceq(b%ceqpar, taus)
            if (b%ceqpar%bprof) b%csin(i2,j2) = b%csin(i2,j2) / sed_beta_prof(b%ceqpar%wf, b%ceqpar%ck, &
                                                  b%ceqpar%gg, g%rn(i2,j2), s%vv(i2,j2), hh)
          end if
          if (bmx) b%csin(i2,j2) = b%csin(i2,j2) * s%bmf(i2,j2,1)
        end do
      end block
    end if
    ! 掃流砂流砂量(§84.9): 区間の Qb(t) をセル数で等分した源泉表(自帯の行のみ)
    if (b%inflow(ifl)%nqbval > 0) then
      b%inflow(ifl)%qb = interp_series(b%inflow(ifl)%qbval, b%inflow(ifl)%nqbval, s%t)
      block
        integer :: m2, i2, j2
        do m2 = 1, b%inflow(ifl)%ncell
          i2 = b%inflow(ifl)%cell(1,m2)
          j2 = b%inflow(ifl)%cell(2,m2)
          if (j2 >= dcp%js .and. j2 <= dcp%je) then
            b%qbin(i2,j2) = b%inflow(ifl)%qb / b%inflow(ifl)%ncell
          end if
        end do
      end block
    end if
    ! 混合粒径の粒径階ごとの給砂(§84.19): 区間の Qb_k(t) をセル数で等分した源泉表(自帯の行のみ)
    if (b%inflow(ifl)%nqbmval > 0 .or. b%inflow(ifl)%nqbfrac > 0) then
      block
        integer :: m2, i2, j2, nc
        real :: qk(1:nbmixmax)
        nc = b%nqbclass
        if (b%inflow(ifl)%nqbmval > 0) then
          call interp_series_multi(b%inflow(ifl)%qbmval, b%inflow(ifl)%nqbmval, nc, s%t, &
                                   b%inflow(ifl)%kqbm, qk)
        else
          qk(1:nc) = b%inflow(ifl)%qb * b%inflow(ifl)%qbfrac(1:nc)   ! qb は上の区間の合計の内挿
        end if
        do m2 = 1, b%inflow(ifl)%ncell
          i2 = b%inflow(ifl)%cell(1,m2)
          j2 = b%inflow(ifl)%cell(2,m2)
          if (j2 >= dcp%js .and. j2 <= dcp%je) then
            b%qbink(i2,j2,1:nc) = qk(1:nc) / b%inflow(ifl)%ncell
          end if
        end do
      end block
    end if
  end do

  !--- 各内部水理構造物の現時刻の目標流量を水理則から決める(§22。
  !    実装は submodule m_boundary_structure)---
  if (b%nstruct > 0) call structure_makebdc(b, p, g, s, gwc)

end subroutine


!----------------------------------------------------------------------
! 放射境界の基準水位を確定する(m_state_init の直後に呼ぶ)
!   優先順位:
!     (1) bc_eta_* の明示指定(一様値)
!     (2) 初期条件が水位固定(f_htype=2)なら一様 e0(乾いた境界セルも
!         海面基準で排水される)
!     (3) それ以外は境界セルの初期水位 s%e(セルごと)
!   (3) は初期条件と厳密に整合し、t=0 の放射フラックスが全境界セルで
!   厳密にゼロになる。restore 時は復元状態から再導出する(「保存状態を
!   初期条件に使う」restore の意味論と整合。復元時に波が境界を通過中だと
!   基準がずれる点は既知の制約)。
!   MPI: 各ランクは自分が参照しうる行(帯+ハロ)だけを埋める。共有行は
!   隣接ランクが同じ s%e(帯切り出しで同値)から冗長に導出する(通信不要)
!----------------------------------------------------------------------
subroutine m_boundary_set_etaref(b, p, g, s)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: sd, i, j
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  if (.not. any(b%edge%btype == e_bc_radiation)) return
  allocate(b%edge%eta_cell(1:max(g%nx, g%ny), 1:4), source = 0.0)

  do sd = 1, 4
    if (b%edge%btype(sd) /= e_bc_radiation) cycle
    if (b%edge%eta_man(sd) > -9998.0) then
      b%edge%eta_cell(:,sd) = b%edge%eta_man(sd)       ! 明示指定(一様)
    else if (s%ini%f_htype == 2) then
      b%edge%eta_cell(:,sd) = s%ini%e0                 ! 水位固定の初期条件と同値
    else
      ! 境界セルの初期水位から導出
      select case (sd)
        case (e_side_w)
          if (dcp%ish <= 1) then                        ! 列 1 が確保範囲にあるときだけ(§80)
            do j = dcp%jsh, dcp%jeh
              b%edge%eta_cell(j,sd) = s%e(1,j)
            end do
          end if
        case (e_side_e)
          if (dcp%ieh >= g%nx) then
            do j = dcp%jsh, dcp%jeh
              b%edge%eta_cell(j,sd) = s%e(g%nx,j)
            end do
          end if
        case (e_side_n)
          if (dcp%jsh <= 1 .and. 1 <= dcp%jeh) then
            do i = dcp%ish, dcp%ieh
              b%edge%eta_cell(i,sd) = s%e(i,1)
            end do
          end if
        case (e_side_s)
          if (dcp%jsh <= g%ny .and. g%ny <= dcp%jeh) then
            do i = dcp%ish, dcp%ieh
              b%edge%eta_cell(i,sd) = s%e(i,g%ny)
            end do
          end if
      end select
    end if
  end do

end subroutine


!----------------------------------------------------------------------
! 水位規定セル群の規定水位を時間ループの開始の時刻で確定する
! (m_state_init の直後・m_swflow_init より前に呼ぶ。§7.4)
!   時刻は t0 + dt·it0(新しい計算は t0、再開(f_state_restore = 1)は保存の
!   時刻)。式は m_state_updatetime が s%t に入れる式と同じで(既定のビルドは
!   -ffp-contract=off なので同じ値)、通しの計算がステップ it0 の makebdc で
!   埋めた値と一致する。新しい計算と f_state_restore = 2 では、swflow の init の
!   boundary_h がこの値で規定セルの水深を置くので、埋めないと型既定値 0 で置かれて
!   規定セルが計算の初めに不正に排水される(実際に踏んだバグ)。再開
!   (f_state_restore = 1)の init は、保存した水深をそのまま使い、置き直さない
!   (§7.10)。m_boundary_init は状態の読み込みより前に走って it0 を知らないので、
!   ここで埋める。init の時点の s%t は再開でも t0 のまま(m_main が全モジュールの
!   init の後で進める)なので使わない。
!   MPI: 値は群ごとのスカラーで、全ランクが同じ時系列から同じ値を求める(通信不要)
!----------------------------------------------------------------------
subroutine m_boundary_set_stage_start(b, p, s)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer :: istage

  do istage = 1, b%nstage
    b%stage(istage)%eta = interp_series(b%stage(istage)%val, b%stage(istage)%nval, &
                                        p%t0 + p%dt * s%it0)
  end do

end subroutine


!----------------------------------------------------------------------
! 外部データ付き放射境界(Flather)の境界セルを登録する(nesting_plan §15.3)
!   open(sd) が真の辺の外縁セルを全て登録する(W: i=1, E: i=nx, N: j=1,
!   S: j=ny。角は辺ごとに複製 = inflow と同じ)。その辺の型は放射
!   (f_bc_* = 2)でなければならない。無効セル(x <= 0・海セル)も登録する
!   (適用側 put_bc_faces が従来どおり読み飛ばす。帯縮小後の g%x は帯の
!   行しか持たないため、ここでは判定しない)。eta/une は供給者が書く
!   (登録直後は eta = 0・une = 0・act = 偽 = 面を閉じる)。
!   boundary init の後・swflow の bc_init の後に呼ばれ得るので、呼び出し側は
!   m_swflow_enc_bc_ext_init で適用層の添字表を作り直すこと。
!   MPI: 一覧は全ランク同一(通信なし)
!----------------------------------------------------------------------
subroutine m_boundary_ext_setup(b, g, open, provider)
  type(t_boundary), intent(inout) :: b
  type(t_geoinfo), intent(in) :: g
  logical, intent(in) :: open(1:4)       ! 外部データを与える辺(e_side_* の順)
  integer, intent(in) :: provider        ! e_ext_*
  character(len=1), parameter :: side_name(1:4) = ['w', 'e', 'n', 's']
  integer :: sd, n, m, i, j
  n = 0
  do sd = 1, 4
    if (.not. open(sd)) cycle
    if (b%edge%btype(sd) /= e_bc_radiation) then
      call par_stop("boundary: external-data radiation (Flather) on side "//side_name(sd)// &
                    " needs f_bc_"//side_name(sd)//" = 2 (radiation)")
    end if
    if (sd == e_side_w .or. sd == e_side_e) then
      n = n + g%ny
    else
      n = n + g%nx
    end if
  end do
  if (allocated(b%ext%cell)) deallocate(b%ext%cell, b%ext%side, b%ext%eta, b%ext%une, b%ext%act)
  b%ext%ncell = n
  b%ext%provider = provider
  if (n == 0) then
    b%ext%provider = e_ext_none
    return
  end if
  allocate(b%ext%cell(1:2, 1:n), b%ext%side(1:n))
  allocate(b%ext%eta(1:n), b%ext%une(1:n), source = 0.0)
  allocate(b%ext%act(1:n), source = .false.)
  m = 0
  do sd = 1, 4
    if (.not. open(sd)) cycle
    select case (sd)
    case (e_side_w, e_side_e)
      i = 1
      if (sd == e_side_e) i = g%nx
      do j = 1, g%ny
        m = m + 1
        b%ext%cell(1, m) = i
        b%ext%cell(2, m) = j
        b%ext%side(m) = sd
      end do
    case default
      j = 1
      if (sd == e_side_s) j = g%ny
      do i = 1, g%nx
        m = m + 1
        b%ext%cell(1, m) = i
        b%ext%cell(2, m) = j
        b%ext%side(m) = sd
      end do
    end select
  end do
end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine m_boundary_dispose(b)
  type(t_boundary), intent(inout) :: b
  if (allocated(b%ext%cell)) deallocate(b%ext%cell, b%ext%side, b%ext%eta, b%ext%une, b%ext%act)
  b%ext%ncell = 0
  b%ext%provider = e_ext_none
  if (allocated(b%src)) deallocate(b%src)
  if (allocated(b%stage)) deallocate(b%stage)
  if (allocated(b%inflow)) then
    ! 流砂量指定の等価濃度クリップの報告(全ランク同値のため root のみ表示)
    block
      integer :: ifl2
      do ifl2 = 1, b%ninflow
        if (b%inflow(ifl2)%ncsclip > 0 .and. is_root) then
          call par_warn("boundary: Qs/Q of inflow segment "//itoa(ifl2)//" exceeded volume" &
                        //" concentration 1 and was clipped "//itoa(b%inflow(ifl2)%ncsclip) &
                        //" times (check consistency of discharge and sediment discharge)")
        end if
      end do
    end block
    deallocate(b%inflow)
  end if
  if (allocated(b%csin)) deallocate(b%csin)
  if (allocated(b%csink)) deallocate(b%csink)
  if (allocated(b%qbin)) deallocate(b%qbin)
  if (allocated(b%qbink)) deallocate(b%qbink)
  if (allocated(b%cqin)) deallocate(b%cqin)
  if (allocated(b%struct)) then
    ! ダム CSV と流量の台帳を閉じる(開いているのは rank0 のみ)
    if (is_root) then
      block
        integer :: ist2
        do ist2 = 1, b%nstruct
          if (b%struct(ist2)%un /= 0) close(b%struct(ist2)%un)  ! newunit は負値
        end do
      end block
    end if
    deallocate(b%struct)
  end if
  if (allocated(b%edge%eta_cell)) deallocate(b%edge%eta_cell)
  b%nsrc = 0
  b%nstage = 0
  b%ninflow = 0
  b%nstruct = 0
  b%pump_src_checked = .false.
  b%st_trec = -1.0_real64
  b%ceqpar = t_ceqpar()
  b%have_ceq = .false.
  b%initialized = .false.
end subroutine


!----------------------------------------------------------------------
! 区間流入の平衡濃度給砂(inflow_cs_eq = 1。§84.9)が使う平衡濃度式の係数を登録する。
!   geomorph の浮遊砂の初期化(init_suspend)が、そのインスタンスの値で呼ぶ。
!   係数はインスタンスごとに t_boundary が持つ(モジュール変数に置くと、
!   ネスティングなどの複数インスタンスで最後に初期化した格子の値になる。§167)
!----------------------------------------------------------------------
subroutine m_boundary_set_ceq(b, par)
  type(t_boundary), intent(inout) :: b
  type(t_ceqpar), intent(in) :: par
  b%ceqpar = par
  b%have_ceq = .true.
end subroutine


!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

!----------------------------------------------------------------------
! 辺境界の解釈と検証
!----------------------------------------------------------------------
subroutine init_edge(b, g, list)
  type(t_boundary), intent(inout) :: b
  type(t_geoinfo), intent(in) :: g
  type(t_list_boundary), intent(in) :: list
  character(len=1), parameter :: side_name(1:4) = ['w', 'e', 'n', 's']
  integer :: bt(1:4)
  integer :: sd

  if (.not. list%present_edge) return

  bt(e_side_w) = list%f_bc_w
  bt(e_side_e) = list%f_bc_e
  bt(e_side_n) = list%f_bc_n
  bt(e_side_s) = list%f_bc_s
  do sd = 1, 4
    if (bt(sd) < e_bc_wall .or. bt(sd) > e_bc_periodic) then
      call par_stop("list_bound_edge: f_bc_"//side_name(sd)//" must be 0(wall), 1(free outflow), " &
                    //"2(radiation), 3(lateral Neumann) or 4(periodic): "//itoa(bt(sd)))
    end if
  end do
  ! 周期(§271)は北と南の辺の組だけ。折り返しは並列の層がするので、離散化の層には不透過として
  ! 渡す(両端の行はどのランクも計算しないので、辺の面の処理には当たらない)
  if (bt(e_side_w) == e_bc_periodic .or. bt(e_side_e) == e_bc_periodic) then
    call par_stop("list_bound_edge: 4 (periodic) is available only for the pair of the north and south " &
                  //"sides (f_bc_n = f_bc_s = 4), not for f_bc_w and f_bc_e")
  end if
  if ((bt(e_side_n) == e_bc_periodic) .neqv. (bt(e_side_s) == e_bc_periodic)) then
    call par_stop("list_bound_edge: f_bc_n and f_bc_s must both be 4 for the periodic boundary: " &
                  //itoa(bt(e_side_n))//", "//itoa(bt(e_side_s)))
  end if
  if (bt(e_side_n) == e_bc_periodic) then
    bt(e_side_n) = e_bc_wall
    bt(e_side_s) = e_bc_wall
    call par_info("boundary: periodic in the north-south direction: rows 1-"//itoa(dcp%nwrap)//" and " &
                  //itoa(g%ny - dcp%nwrap + 1)//"-"//itoa(g%ny)//" are copies, the computed rows are " &
                  //itoa(dcp%nwrap + 1)//"-"//itoa(g%ny - dcp%nwrap)//" ("//itoa(g%ny - 2*dcp%nwrap)//" rows)")
  end if
  b%edge%btype = bt
  b%edge%eta_man(e_side_w) = list%bc_eta_w
  b%edge%eta_man(e_side_e) = list%bc_eta_e
  b%edge%eta_man(e_side_n) = list%bc_eta_n
  b%edge%eta_man(e_side_s) = list%bc_eta_s

end subroutine


!----------------------------------------------------------------------
! 内部ソースの解釈・検証・格納
!   セル集合と時系列は namelist 配列(番兵 -9999 で終端)または
!   ファイル指定。位置の検証は全域マスク(ゾーン2)で全ランク冗長に行う
!----------------------------------------------------------------------
subroutine init_source(b, p, g, list)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_boundary), intent(in) :: list
  logical :: active(1:nbsrcmax)
  integer :: isrc, n, k, i, j

  if (.not. list%present_source) return

  !--- 有効なソース(セルか時系列かファイル指定がある)を数える ---
  do isrc = 1, nbsrcmax
    active(isrc) = (list%src_cell(1,1,isrc) > -9999) &
                   .or. (list%src_val(1,1,isrc) > -9999) &
                   .or. (len_trim(list%fn_src_cell(isrc)) > 0) &
                   .or. (len_trim(list%fn_src_val(isrc)) > 0)
  end do
  b%nsrc = count(active)
  if (b%nsrc <= 0) return
  if (.not. all(active(1:b%nsrc))) then
    call par_stop("list_bound_source: source numbers must be consecutive from 1")
  end if

  allocate(b%src(1:b%nsrc))

  do isrc = 1, b%nsrc

    !--- セル集合(ファイル指定が優先) ---
    if (len_trim(list%fn_src_cell(isrc)) > 0) then
      call read_cell_file(trim(p%dir_data)//"/"//trim(list%fn_src_cell(isrc)), b%src(isrc))
    else
      n = 0
      do k = 1, nsrccmax
        if (list%src_cell(1,k,isrc) <= -9999) exit   ! 番兵で終端
        n = n + 1
      end do
      allocate(b%src(isrc)%cell(1:2,1:max(n,1)))
      b%src(isrc)%cell(1:2,1:n) = list%src_cell(1:2,1:n,isrc)
      b%src(isrc)%ncell = n
    end if

    !--- 流量時系列(ファイル指定が優先。namelist の時刻は分→秒に換算) ---
    if (len_trim(list%fn_src_val(isrc)) > 0) then
      call read_val_file(trim(p%dir_data)//"/"//trim(list%fn_src_val(isrc)), b%src(isrc))
    else
      n = 0
      do k = 1, nsrcvmax
        if (list%src_val(1,k,isrc) <= -9999) exit    ! 番兵で終端
        n = n + 1
      end do
      allocate(b%src(isrc)%val(1:2,1:max(n,1)))
      b%src(isrc)%val(1,1:n) = list%src_val(1,1:n,isrc) * 60   ! 分を秒に換算
      b%src(isrc)%val(2,1:n) = list%src_val(2,1:n,isrc)
      b%src(isrc)%nval = n
    end if

    !--- 検証 ---
    if (b%src(isrc)%ncell <= 0) then
      call par_stop("list_bound_source: source "//itoa(isrc)//" has no cells")
    end if
    if (b%src(isrc)%nval <= 0) then
      call par_stop("list_bound_source: source "//itoa(isrc)//" has no time series")
    end if
    do k = 1, b%src(isrc)%ncell
      i = b%src(isrc)%cell(1,k)
      j = b%src(isrc)%cell(2,k)
      if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
        call par_stop("list_bound_source: source "//itoa(isrc)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain")
      end if
      if (par_copied_row(j)) then
        call par_stop("list_bound_source: source "//itoa(isrc)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is in the copied rows of the periodic boundary")
      end if
      if (g%x(i,j) <= 0) then
        call par_stop("list_bound_source: source "//itoa(isrc)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain mask (x=0)")
      end if
      if (g%sw(i,j) /= 0) then
        ! 海セルは continuous が更新しない境界セル(水位は m_tide が強制)。
        ! 湧き出し・吸い込みを置いても boundary_h が読み飛ばすため無効(§23)
        call par_stop("list_bound_source: source "//itoa(isrc)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is a sea cell (sea mask fn_sw)")
      end if
    end do

  end do

end subroutine


!----------------------------------------------------------------------
! 水位規定セル群の解釈・検証・格納
!   セル集合は namelist 配列(番兵 -9999 終端)またはファイル。
!   規定水位は固定値(stage_eta)か時系列(stage_val / fn_stage_val)。
!   固定値は1点時系列に退化させ、実行時は単一経路にする
!----------------------------------------------------------------------
subroutine init_stage(b, p, g, list)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_boundary), intent(in) :: list
  logical :: active(1:nbsrcmax)
  integer :: istage, n, k, i, j

  if (.not. list%present_stage) return

  !--- 有効な群(セルか水位かファイル指定がある)を数える ---
  do istage = 1, nbsrcmax
    active(istage) = (list%stage_cell(1,1,istage) > -9999) &
                     .or. (list%stage_eta(istage) > -9998.0) &
                     .or. (list%stage_val(1,1,istage) > -9999) &
                     .or. (len_trim(list%fn_stage_cell(istage)) > 0) &
                     .or. (len_trim(list%fn_stage_val(istage)) > 0)
  end do
  b%nstage = count(active)
  if (b%nstage <= 0) return
  if (.not. all(active(1:b%nstage))) then
    call par_stop("list_bound_stage: group numbers must be consecutive from 1")
  end if

  allocate(b%stage(1:b%nstage))

  do istage = 1, b%nstage

    !--- セル集合(ファイル指定が優先) ---
    if (len_trim(list%fn_stage_cell(istage)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_stage_cell(istage)), &
                           b%stage(istage)%ncell, b%stage(istage)%cell)
    else
      n = 0
      do k = 1, nsrccmax
        if (list%stage_cell(1,k,istage) <= -9999) exit   ! 番兵で終端
        n = n + 1
      end do
      allocate(b%stage(istage)%cell(1:2,1:max(n,1)))
      b%stage(istage)%cell(1:2,1:n) = list%stage_cell(1:2,1:n,istage)
      b%stage(istage)%ncell = n
    end if

    !--- 規定水位(時系列ファイル > namelist 時系列 > 固定値の優先順) ---
    if (len_trim(list%fn_stage_val(istage)) > 0) then
      call read_val_file2(trim(p%dir_data)//"/"//trim(list%fn_stage_val(istage)), &
                          b%stage(istage)%nval, b%stage(istage)%val)
    else if (list%stage_val(1,1,istage) > -9999) then
      n = 0
      do k = 1, nsrcvmax
        if (list%stage_val(1,k,istage) <= -9999) exit    ! 番兵で終端
        n = n + 1
      end do
      allocate(b%stage(istage)%val(1:2,1:max(n,1)))
      b%stage(istage)%val(1,1:n) = list%stage_val(1,1:n,istage) * 60   ! 分を秒に換算
      b%stage(istage)%val(2,1:n) = list%stage_val(2,1:n,istage)
      b%stage(istage)%nval = n
    else if (list%stage_eta(istage) > -9998.0) then
      ! 固定値は1点時系列に退化(補間は常に固定値を返す)
      allocate(b%stage(istage)%val(1:2,1:1))
      b%stage(istage)%val(1,1) = 0.0
      b%stage(istage)%val(2,1) = list%stage_eta(istage)
      b%stage(istage)%nval = 1
    end if

    !--- 検証 ---
    if (b%stage(istage)%ncell <= 0) then
      call par_stop("list_bound_stage: group "//itoa(istage)//" has no cells")
    end if
    if (b%stage(istage)%nval <= 0) then
      call par_stop("list_bound_stage: group "//itoa(istage) &
                    //" has no prescribed water level (specify stage_eta or a time series)")
    end if
    do k = 1, b%stage(istage)%ncell
      i = b%stage(istage)%cell(1,k)
      j = b%stage(istage)%cell(2,k)
      if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
        call par_stop("list_bound_stage: group "//itoa(istage)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain")
      end if
      if (par_copied_row(j)) then
        call par_stop("list_bound_stage: group "//itoa(istage)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is in the copied rows of the periodic boundary")
      end if
      if (g%x(i,j) <= 0) then
        call par_stop("list_bound_stage: group "//itoa(istage)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain mask (x=0)")
      end if
      if (g%sw(i,j) /= 0) then
        ! 海セルの水位は m_tide が z で表す(h = hsea0 一定)。水位規定を
        ! 置くと boundary_h の最終クランプが海セルの h を上書きし、潮位
        ! 境界の前提が壊れる(§23)
        call par_stop("list_bound_stage: group "//itoa(istage)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is a sea cell (sea mask fn_sw; " &
                      //"the sea level is prescribed by the tide module fn_tide)")
      end if
    end do

    ! 規定水位 eta は m_boundary_set_stage_start が時間ループの開始の時刻で埋める
    ! (m_state_init の後。再開の時刻はここではまだ分からない。§7.4)

  end do

end subroutine


!----------------------------------------------------------------------
! セル一覧ファイルを読む(各行 "i j")
!----------------------------------------------------------------------
subroutine read_cell_file(fname, src)
  character(len=*), intent(in) :: fname
  type(t_bound_src), intent(inout) :: src
  integer :: un, n, k, ios

  open(newunit=un, file=fname, status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("boundary: cannot open source cell file "//fname)
  n = 0
  do
    read(un, *, iostat=ios)
    if (ios < 0) exit
    n = n + 1
  end do
  rewind(un)
  allocate(src%cell(1:2,1:max(n,1)))
  do k = 1, n
    read(un, *) src%cell(1,k), src%cell(2,k)
  end do
  close(un)
  src%ncell = n

end subroutine


!----------------------------------------------------------------------
! 流量時系列ファイルを読む(各行 "時刻(min) 流量(m3/s)"。時刻は秒に換算)
!----------------------------------------------------------------------
subroutine read_val_file(fname, src)
  character(len=*), intent(in) :: fname
  type(t_bound_src), intent(inout) :: src
  integer :: un, n, k, ios
  real :: t, val

  open(newunit=un, file=fname, status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("boundary: cannot open source time series file "//fname)
  n = 0
  do
    read(un, *, iostat=ios)
    if (ios < 0) exit
    n = n + 1
  end do
  rewind(un)
  allocate(src%val(1:2,1:max(n,1)))
  do k = 1, n
    read(un, *) t, val
    src%val(1,k) = t * 60
    src%val(2,k) = val
  end do
  close(un)
  src%nval = n

end subroutine


!----------------------------------------------------------------------
! 区間流入の解釈・検証・格納
!   セル集合(外縁に接するセル列)は namelist 配列またはファイル。
!   流量は時系列(namelist かファイル)で、非負のみ(流出は stage /
!   source を使う)。角セル(2辺に接する)は辺ごとにエントリを複製し、
!   両方の法線面から按分流入する
!----------------------------------------------------------------------
subroutine init_inflow(b, p, g, list)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_boundary), intent(in) :: list
  logical :: active(1:nbsrcmax)
  integer :: ncell
  integer, allocatable :: cell(:,:)
  integer :: sides(1:4), nsides
  integer :: ifl, n, k, m, i, j

  if (.not. list%present_inflow) return

  !--- 有効な区間(セルか時系列かファイル指定がある)を数える ---
  do ifl = 1, nbsrcmax
    active(ifl) = (list%inflow_cell(1,1,ifl) > -9999) &
                  .or. (list%inflow_val(1,1,ifl) > -9999) &
                  .or. (len_trim(list%fn_inflow_cell(ifl)) > 0) &
                  .or. (len_trim(list%fn_inflow_val(ifl)) > 0)
  end do
  b%ninflow = count(active)
  if (b%ninflow <= 0) return
  if (.not. all(active(1:b%ninflow))) then
    call par_stop("list_bound_inflow: segment numbers must be consecutive from 1")
  end if

  allocate(b%inflow(1:b%ninflow))

  do ifl = 1, b%ninflow

    !--- セル集合(ファイル指定が優先) ---
    if (len_trim(list%fn_inflow_cell(ifl)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_inflow_cell(ifl)), &
                           ncell, cell)
    else
      n = 0
      do k = 1, nsrccmax
        if (list%inflow_cell(1,k,ifl) <= -9999) exit   ! 番兵で終端
        n = n + 1
      end do
      allocate(cell(1:2,1:max(n,1)))
      cell(1:2,1:n) = list%inflow_cell(1:2,1:n,ifl)
      ncell = n
    end if
    if (ncell <= 0) then
      call par_stop("list_bound_inflow: segment "//itoa(ifl)//" has no cells")
    end if

    !--- 流量時系列(ファイル指定が優先) ---
    if (len_trim(list%fn_inflow_val(ifl)) > 0) then
      call read_val_file2(trim(p%dir_data)//"/"//trim(list%fn_inflow_val(ifl)), &
                          b%inflow(ifl)%nval, b%inflow(ifl)%val)
    else
      n = 0
      do k = 1, nsrcvmax
        if (list%inflow_val(1,k,ifl) <= -9999) exit    ! 番兵で終端
        n = n + 1
      end do
      allocate(b%inflow(ifl)%val(1:2,1:max(n,1)))
      b%inflow(ifl)%val(1,1:n) = list%inflow_val(1,1:n,ifl) * 60   ! 分を秒に換算
      b%inflow(ifl)%val(2,1:n) = list%inflow_val(2,1:n,ifl)
      b%inflow(ifl)%nval = n
    end if
    if (b%inflow(ifl)%nval <= 0) then
      call par_stop("list_bound_inflow: segment "//itoa(ifl)//" has no discharge time series")
    end if
    do k = 1, b%inflow(ifl)%nval
      if (b%inflow(ifl)%val(2,k) < 0) then
        call par_stop("list_bound_inflow: discharge of segment "//itoa(ifl) &
                      //" must be >= 0 (use stage / source for outflow)")
      end if
    end do

    !--- 流入土砂の濃度時系列(任意。未指定 = 清水流入)---
    if (len_trim(list%fn_inflow_cs(ifl)) > 0) then
      call read_val_file2(trim(p%dir_data)//"/"//trim(list%fn_inflow_cs(ifl)), &
                          b%inflow(ifl)%nsval, b%inflow(ifl)%sval)
    else
      n = 0
      do k = 1, ubound(list%inflow_cs, 2)
        if (list%inflow_cs(1,k,ifl) <= -9999) exit    ! 番兵で終端
        n = n + 1
      end do
      if (n > 0) then
        allocate(b%inflow(ifl)%sval(1:2,1:n))
        b%inflow(ifl)%sval(1,1:n) = list%inflow_cs(1,1:n,ifl) * 60   ! 分を秒に換算
        b%inflow(ifl)%sval(2,1:n) = list%inflow_cs(2,1:n,ifl)
        b%inflow(ifl)%nsval = n
      end if
    end if
    do k = 1, b%inflow(ifl)%nsval
      if (b%inflow(ifl)%sval(2,k) < 0.0 .or. b%inflow(ifl)%sval(2,k) >= 1.0) then
        call par_stop("list_bound_inflow: concentration of segment "//itoa(ifl) &
                      //" must be a volume concentration in [0,1)")
      end if
    end do

    !--- 流入土砂の流砂量時系列(任意。濃度時系列と区間ごとに排他)---
    if (len_trim(list%fn_inflow_qs(ifl)) > 0) then
      call read_val_file2(trim(p%dir_data)//"/"//trim(list%fn_inflow_qs(ifl)), &
                          b%inflow(ifl)%nqsval, b%inflow(ifl)%qsval)
    else
      n = 0
      do k = 1, ubound(list%inflow_qs, 2)
        if (list%inflow_qs(1,k,ifl) <= -9999) exit    ! 番兵で終端
        n = n + 1
      end do
      if (n > 0) then
        allocate(b%inflow(ifl)%qsval(1:2,1:n))
        b%inflow(ifl)%qsval(1,1:n) = list%inflow_qs(1,1:n,ifl) * 60   ! 分を秒に換算
        b%inflow(ifl)%qsval(2,1:n) = list%inflow_qs(2,1:n,ifl)
        b%inflow(ifl)%nqsval = n
      end if
    end if
    do k = 1, b%inflow(ifl)%nqsval
      if (b%inflow(ifl)%qsval(2,k) < 0.0) then
        call par_stop("list_bound_inflow: sediment discharge of segment "//itoa(ifl) &
                      //" must be >= 0")
      end if
    end do
    if (b%inflow(ifl)%nsval > 0 .and. b%inflow(ifl)%nqsval > 0) then
      call par_stop("list_bound_inflow: specify only one of inflow_cs and inflow_qs" &
                    //" for segment "//itoa(ifl))
    end if

    !--- 掃流砂流砂量時系列(河床への源泉。§84.9)と浮遊砂の平衡濃度給砂 ---
    if (len_trim(list%fn_inflow_qb(ifl)) > 0) then
      call read_val_file2(trim(p%dir_data)//"/"//trim(list%fn_inflow_qb(ifl)), &
                          b%inflow(ifl)%nqbval, b%inflow(ifl)%qbval)
    else
      n = 0
      do k = 1, ubound(list%inflow_qb, 2)
        if (list%inflow_qb(1,k,ifl) <= -9999) exit    ! 番兵で終端
        n = n + 1
      end do
      if (n > 0) then
        allocate(b%inflow(ifl)%qbval(1:2,1:n))
        b%inflow(ifl)%qbval(1,1:n) = list%inflow_qb(1,1:n,ifl) * 60   ! 分を秒に換算
        b%inflow(ifl)%qbval(2,1:n) = list%inflow_qb(2,1:n,ifl)
        b%inflow(ifl)%nqbval = n
      end if
    end if
    do k = 1, b%inflow(ifl)%nqbval
      if (b%inflow(ifl)%qbval(2,k) < 0.0) then
        call par_stop("list_bound_inflow: bed-load discharge (inflow_qb) of segment "//itoa(ifl) &
                      //" must be >= 0")
      end if
    end do
    !--- 混合粒径の給砂の粒径階(§84.19): 合計の組成 inflow_qbfrac か、粒径階ごとの時系列
    !    fn_inflow_qbmix。どちらを使うかの検証(f_bedmix では必須)は geomorph の init_bedmix ---
    block
      integer :: nfr, ncol
      nfr = 0
      do k = 1, nbmixmax
        if (list%inflow_qbfrac(k,ifl) <= -9000.0) exit
        nfr = nfr + 1
      end do
      if (nfr > 0) then
        if (b%inflow(ifl)%nqbval <= 0) then
          call par_stop("list_bound_inflow: inflow_qbfrac of segment "//itoa(ifl) &
                        //" gives the composition of the total bed-load feed; it requires inflow_qb or fn_inflow_qb")
        end if
        if (any(list%inflow_qbfrac(1:nfr,ifl) < 0.0)) then
          call par_stop("list_bound_inflow: inflow_qbfrac of segment "//itoa(ifl)//" must be >= 0")
        end if
        if (abs(sum(list%inflow_qbfrac(1:nfr,ifl)) - 1.0) > 1.0e-6) then
          call par_stop("list_bound_inflow: inflow_qbfrac of segment "//itoa(ifl)//" must sum to 1")
        end if
        b%inflow(ifl)%nqbfrac = nfr
        b%inflow(ifl)%qbfrac(1:nfr) = list%inflow_qbfrac(1:nfr,ifl)
      end if
      if (len_trim(list%fn_inflow_qbmix(ifl)) > 0) then
        if (b%inflow(ifl)%nqbval > 0 .or. nfr > 0) then
          call par_stop("list_bound_inflow: fn_inflow_qbmix of segment "//itoa(ifl) &
                        //" excludes inflow_qb, fn_inflow_qb and inflow_qbfrac (give either the per-class series" &
                        //" or the total with its composition)")
        end if
        call read_series_multi(trim(p%dir_data)//"/"//trim(list%fn_inflow_qbmix(ifl)), ncol, &
                               b%inflow(ifl)%nqbmval, b%inflow(ifl)%qbmval)
        nfr = ncol - 1
        if (nfr > nbmixmax) then
          call par_stop("list_bound_inflow: fn_inflow_qbmix of segment "//itoa(ifl)//" has more than " &
                        //itoa(nbmixmax)//" classes")
        end if
        if (any(b%inflow(ifl)%qbmval(2:ncol,1:b%inflow(ifl)%nqbmval) < 0.0)) then
          call par_stop("list_bound_inflow: the per-class bed-load feed (fn_inflow_qbmix) of segment " &
                        //itoa(ifl)//" must be >= 0")
        end if
      end if
      if (nfr > 0) then
        if (b%nqbclass == 0) then
          b%nqbclass = nfr
        else if (b%nqbclass /= nfr) then
          call par_stop("list_bound_inflow: the number of grain-size classes of the bed-load feed differs " &
                        //"between segments (segment "//itoa(ifl)//")")
        end if
      end if
    end block
    b%inflow(ifl)%cs_eq = list%inflow_cs_eq(ifl)
    b%inflow(ifl)%cs_fac = list%inflow_cs_fac(ifl)
    if (b%inflow(ifl)%cs_eq < 0 .or. b%inflow(ifl)%cs_eq > 1) then
      call par_stop("list_bound_inflow: inflow_cs_eq must be 0 or 1 (segment "//itoa(ifl)//")")
    end if
    if (b%inflow(ifl)%cs_fac < 0.0) then
      call par_stop("list_bound_inflow: inflow_cs_fac must be >= 0 (segment "//itoa(ifl)//")")
    end if
    if (b%inflow(ifl)%cs_eq > 0 .and. (b%inflow(ifl)%nsval > 0 .or. b%inflow(ifl)%nqsval > 0)) then
      call par_stop("list_bound_inflow: inflow_cs_eq=1 excludes inflow_cs and inflow_qs" &
                    //" (segment "//itoa(ifl)//")")
    end if
    !--- 混合粒径と土石流の併用の流入土砂の粒径階の組成(§139): 一定の組成 inflow_csfrac か、組成の時系列
    !    fn_inflow_csfrac。併用のときに必須とする検証と、粒径階の数の照合は geomorph の init_bedmix ---
    block
      integer :: nfr, ncol, kk
      nfr = 0
      do k = 1, nbmixmax
        if (list%inflow_csfrac(k,ifl) <= -9000.0) exit
        nfr = nfr + 1
      end do
      if (nfr > 0 .or. len_trim(list%fn_inflow_csfrac(ifl)) > 0) then
        if (b%inflow(ifl)%nsval <= 0 .and. b%inflow(ifl)%nqsval <= 0) then
          call par_stop("list_bound_inflow: inflow_csfrac / fn_inflow_csfrac of segment "//itoa(ifl) &
                        //" give the composition of the sediment inflow; they require inflow_cs, fn_inflow_cs, " &
                        //"inflow_qs or fn_inflow_qs")
        end if
      end if
      if (nfr > 0) then
        if (len_trim(list%fn_inflow_csfrac(ifl)) > 0) then
          call par_stop("list_bound_inflow: give either inflow_csfrac or fn_inflow_csfrac for segment " &
                        //itoa(ifl)//", not both")
        end if
        if (any(list%inflow_csfrac(1:nfr,ifl) < 0.0)) then
          call par_stop("list_bound_inflow: inflow_csfrac of segment "//itoa(ifl)//" must be >= 0")
        end if
        if (abs(sum(list%inflow_csfrac(1:nfr,ifl)) - 1.0) > 1.0e-6) then
          call par_stop("list_bound_inflow: inflow_csfrac of segment "//itoa(ifl)//" must sum to 1")
        end if
        b%inflow(ifl)%ncsfrac = nfr
        b%inflow(ifl)%csfrac(1:nfr) = list%inflow_csfrac(1:nfr,ifl) / sum(list%inflow_csfrac(1:nfr,ifl))
      else if (len_trim(list%fn_inflow_csfrac(ifl)) > 0) then
        call read_series_multi(trim(p%dir_data)//"/"//trim(list%fn_inflow_csfrac(ifl)), ncol, &
                               b%inflow(ifl)%ncsfval, b%inflow(ifl)%csfval)
        nfr = ncol - 1
        if (nfr > nbmixmax) then
          call par_stop("list_bound_inflow: fn_inflow_csfrac of segment "//itoa(ifl)//" has more than " &
                        //itoa(nbmixmax)//" classes")
        end if
        do kk = 1, b%inflow(ifl)%ncsfval
          if (any(b%inflow(ifl)%csfval(2:ncol,kk) < 0.0) &
              .or. abs(sum(b%inflow(ifl)%csfval(2:ncol,kk)) - 1.0) > 1.0e-6) then
            call par_stop("list_bound_inflow: the class fractions of fn_inflow_csfrac of segment "//itoa(ifl) &
                          //" must be >= 0 and sum to 1 on every line (line "//itoa(kk)//")")
          end if
        end do
      end if
      if (nfr > 0) then
        if (b%ncsclass == 0) then
          b%ncsclass = nfr
        else if (b%ncsclass /= nfr) then
          call par_stop("list_bound_inflow: the number of grain-size classes of the sediment inflow composition " &
                        //"differs between segments (segment "//itoa(ifl)//")")
        end if
      end if
    end block

    !--- 検証と (セル, 辺) エントリの構築(角セルは辺ごとに複製) ---
    ! 複製は 1 セルに最大 4(角のセルは 2、1 行・1 列だけの格子の端のセルは 3、1 セルだけの格子は 4。§257)
    allocate(b%inflow(ifl)%cell(1:2,1:4*ncell))
    allocate(b%inflow(ifl)%side(1:4*ncell))
    m = 0
    do k = 1, ncell
      i = cell(1,k)
      j = cell(2,k)
      if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
        call par_stop("list_bound_inflow: segment "//itoa(ifl)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain")
      end if
      if (par_copied_row(j)) then
        call par_stop("list_bound_inflow: segment "//itoa(ifl)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is in the copied rows of the periodic boundary")
      end if
      if (g%x(i,j) <= 0) then
        call par_stop("list_bound_inflow: segment "//itoa(ifl)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain mask (x=0)")
      end if
      if (g%sw(i,j) /= 0) then
        ! 海セルの外縁面は put_bc_faces が読み飛ばすため、流入区間に含めても
        ! その面の流量は黙って失われる(§23)
        call par_stop("list_bound_inflow: segment "//itoa(ifl)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is a sea cell (sea mask fn_sw)")
      end if
      nsides = 0
      if (i == 1)    then; nsides = nsides + 1; sides(nsides) = e_side_w; end if
      if (i == g%nx) then; nsides = nsides + 1; sides(nsides) = e_side_e; end if
      if (j == 1)    then; nsides = nsides + 1; sides(nsides) = e_side_n; end if
      if (j == g%ny) then; nsides = nsides + 1; sides(nsides) = e_side_s; end if
      if (nsides == 0) then
        call par_stop("list_bound_inflow: segment "//itoa(ifl)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is not on the outer edge of the domain")
      end if
      do n = 1, nsides
        m = m + 1
        b%inflow(ifl)%cell(1,m) = i
        b%inflow(ifl)%cell(2,m) = j
        b%inflow(ifl)%side(m) = sides(n)
      end do
    end do
    b%inflow(ifl)%ncell = m
    deallocate(cell)

    !--- 配分モード ---
    b%inflow(ifl)%dist = list%inflow_dist(ifl)
    if (b%inflow(ifl)%dist < 0 .or. b%inflow(ifl)%dist > 2) then
      call par_stop("list_bound_inflow: inflow_dist of segment "//itoa(ifl) &
                    //" must be 0(uniform), 1(depth) or 2(conveyance)")
    end if

    !--- 計算開始時刻の流量を初期化する(stage と同じ理由。swflow init の
    !    boundary_uvmn が makebdc より先に走る) ---
    b%inflow(ifl)%q = interp_series(b%inflow(ifl)%val, b%inflow(ifl)%nval, p%t0)
    if (b%inflow(ifl)%nsval > 0) then
      b%inflow(ifl)%cs = interp_series(b%inflow(ifl)%sval, b%inflow(ifl)%nsval, p%t0)
    else if (b%inflow(ifl)%nqsval > 0) then
      if (b%inflow(ifl)%q > 0.0) then
        b%inflow(ifl)%cs = min(interp_series(b%inflow(ifl)%qsval, &
                               b%inflow(ifl)%nqsval, p%t0) / b%inflow(ifl)%q, 1.0)
      end if
    end if

  end do

  !--- 境界流入濃度のセル別テーブル(濃度指定のある区間が1つでもあれば
  !    確保。値は makebdc が毎ステップ書く。未確保 = 全区間清水) ---
  do ifl = 1, b%ninflow
    if (b%inflow(ifl)%nsval > 0 .or. b%inflow(ifl)%nqsval > 0 .or. b%inflow(ifl)%cs_eq > 0) then
      allocate(b%csin(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      exit
    end if
  end do
  !--- 掃流砂流砂量のセル別テーブル(指定区間が 1 つでもあれば確保。§84.9) ---
  do ifl = 1, b%ninflow
    if (b%inflow(ifl)%nqbval > 0) then
      allocate(b%qbin(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      exit
    end if
  end do
  !--- 混合粒径の粒径階ごとの給砂のセル別テーブル(粒径階の指定が 1 区間でもあれば確保。§84.19) ---
  if (b%nqbclass > 0) allocate(b%qbink(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:b%nqbclass), source = 0.0)
  !--- 粒径階ごとの境界流入濃度のセル別テーブル(流入土砂の組成の指定が 1 区間でもあれば確保。§139) ---
  if (b%ncsclass > 0) allocate(b%csink(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 1:b%ncsclass), source = 0.0)

end subroutine


!----------------------------------------------------------------------
! セル一覧ファイルを読む(各行 "i j"。汎用版)
!----------------------------------------------------------------------
subroutine read_cell_file2(fname, ncell, cell)
  character(len=*), intent(in) :: fname
  integer, intent(out) :: ncell
  integer, allocatable, intent(out) :: cell(:,:)
  integer :: un, n, k, ios

  open(newunit=un, file=fname, status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("boundary: cannot open cell list file "//fname)
  n = 0
  do
    read(un, *, iostat=ios)
    if (ios < 0) exit
    n = n + 1
  end do
  rewind(un)
  allocate(cell(1:2,1:max(n,1)))
  do k = 1, n
    read(un, *) cell(1,k), cell(2,k)
  end do
  close(un)
  ncell = n

end subroutine


!----------------------------------------------------------------------
! 時系列ファイルを読む(各行 "時刻(min) 値"。時刻は秒に換算。汎用版)
!----------------------------------------------------------------------
subroutine read_val_file2(fname, nval, val)
  character(len=*), intent(in) :: fname
  integer, intent(out) :: nval
  real, allocatable, intent(out) :: val(:,:)
  integer :: un, n, k, ios
  real :: t, v

  open(newunit=un, file=fname, status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("boundary: cannot open time series file "//fname)
  n = 0
  do
    read(un, *, iostat=ios)
    if (ios < 0) exit
    n = n + 1
  end do
  rewind(un)
  allocate(val(1:2,1:max(n,1)))
  do k = 1, n
    read(un, *) t, v
    val(1,k) = t * 60
    val(2,k) = v
  end do
  close(un)
  nval = n

end subroutine


!----------------------------------------------------------------------
! 時系列 val(1,:)=時刻(s), val(2,:)=値 を時刻 t で線形補間する
! (範囲外は端の値を保持)
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! 多列の時系列ファイルを読む(混合粒径の粒径階ごとの給砂 fn_inflow_qbmix。§84.19)
!   1 行に「時刻 (min) 値_1 … 値_N」(空白・タブ・カンマ区切り)。空行は飛ばす。行を文字列で読んで
!   値の数を数え、全行で同じ数(3 以上)でなければ止める(リスト入力は、値が足りない行では黙って
!   次の行を読み、余った値は捨てるため、列の数を確かめずには読まない)。時刻は秒に換算する
!----------------------------------------------------------------------
subroutine read_series_multi(fname, ncol, nval, val)
  character(len=*), intent(in) :: fname
  integer, intent(out) :: ncol, nval
  real, allocatable, intent(out) :: val(:,:)
  integer :: un, ios, n, k, nt
  character(len=4096) :: line

  open(newunit=un, file=fname, status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("boundary: cannot open time series file "//fname)
  n = 0
  ncol = 0
  do
    read(un, '(a)', iostat=ios) line
    if (ios < 0) exit
    if (ios > 0) call par_stop("boundary: cannot read "//fname)
    nt = count_tokens(line)
    if (nt == 0) cycle
    if (ncol == 0) ncol = nt
    if (nt /= ncol) then
      call par_stop("boundary: "//fname//": every line must have the same number of values (line " &
                    //itoa(n + 1)//" has "//itoa(nt)//", the first has "//itoa(ncol)//")")
    end if
    n = n + 1
  end do
  if (n == 0 .or. ncol < 3) then
    call par_stop("boundary: "//fname//" needs lines of the time (min) and the values of 2 or more classes")
  end if
  rewind(un)
  allocate(val(1:ncol,1:n))
  k = 0
  do
    read(un, '(a)', iostat=ios) line
    if (ios < 0) exit
    if (count_tokens(line) == 0) cycle
    k = k + 1
    read(line, *, iostat=ios) val(1:ncol,k)
    if (ios /= 0) call par_stop("boundary: "//fname//": cannot read the values of line "//itoa(k))
    val(1,k) = val(1,k) * 60                 ! 分を秒に換算
  end do
  close(un)
  nval = n
end subroutine


!----------------------------------------------------------------------
! 文字列の値の数(空白・タブ・カンマで区切る)
!----------------------------------------------------------------------
pure function count_tokens(line) result(n)
  character(len=*), intent(in) :: line
  integer :: n, i
  logical :: inw
  n = 0
  inw = .false.
  do i = 1, len_trim(line)
    if (line(i:i) == ' ' .or. line(i:i) == achar(9) .or. line(i:i) == ',') then
      inw = .false.
    else if (.not. inw) then
      n = n + 1
      inw = .true.
    end if
  end do
end function


!----------------------------------------------------------------------
! 多列の時系列の線形内挿(1 列目が時刻 s、2〜nc+1 列が値)。kc は前回の区間の控え(時刻が単調に
! 進むときに先頭から探し直さない。戻ったときは先頭から探す)
!----------------------------------------------------------------------
subroutine interp_series_multi(val, n, nc, t, kc, q)
  real, intent(in) :: val(:,:)
  integer, intent(in) :: n, nc
  real, intent(in) :: t
  integer, intent(inout) :: kc
  real, intent(out) :: q(:)
  integer :: k
  real :: w

  if (t <= val(1,1)) then
    q(1:nc) = val(2:nc+1,1)
    kc = 1
    return
  end if
  if (t > val(1,n)) then
    q(1:nc) = val(2:nc+1,n)
    return
  end if
  if (kc < 2 .or. kc > n) kc = 2
  if (val(1,kc-1) > t) kc = 2
  do k = kc, n
    if (t < val(1,k)) exit
  end do
  k = min(k, n)
  kc = k
  w = (t - val(1,k-1)) / (val(1,k) - val(1,k-1))
  q(1:nc) = val(2:nc+1,k-1) + w * (val(2:nc+1,k) - val(2:nc+1,k-1))
end subroutine


function interp_series(val, n, t) result(q)
  real, intent(in) :: val(:,:)
  integer, intent(in) :: n
  real, intent(in) :: t
  real :: q
  real :: t0, t1, q0, q1
  integer :: k

  if (t <= val(1,1)) then             ! 最初の時刻よりも前の場合
    q = val(2,1)
  else if (t > val(1,n)) then         ! 最後の時刻より後の場合
    q = val(2,n)
  else
    q = val(2,n)
    do k = 2, n
      t1 = val(1,k)
      if (t < t1) then
        t0 = val(1,k-1)
        q0 = val(2,k-1)
        q1 = val(2,k)
        q = q0 + (t - t0) / (t1 - t0) * (q1 - q0)
        exit
      end if
    end do
  end if

end function

end module
