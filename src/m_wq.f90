module m_wq
  ! ============== 水質(負荷流出)プロセスモジュール(§30) ==============
  ! 単一物質の柱状量 s%cq を対象とする簡易環境水理シミュレーション。
  !   輸送:   浮遊砂と同じ保存輸送カーネル(advect_scalar)を swflow_enc が
  !           ステップ内で実行(s%wq_active)。本モジュールは発生源・
  !           鉛直交換・診断を担う加算的プロセス
  !   有効化: fn_wq の指定(&list_wq。f_wq=0 で一時無効化)。ENC 格子のみ
  !   単位系: cq = 柱状量 (g/m2。貯留の意味論は h と同一 = セル内質量 =
  !           cq×gv×wfrac×A)。濃度 cqc = cq/vh (mg/L。vh は σ の矩形換算
  !           水深 = swflow_vh。σ・幅セルでも体積平均濃度が正しく出る)
  !   発生源: 点源(セル群、g/s)・面源(セル群、kg/ha/day)は一定または
  !           時系列(t=0 からの経過日、線形補間・端値保持)。分布面源
  !           (fn_wq_map: 原単位 kg/ha/day のセル別分布×倍率。一定)は
  !           海セルを除く全有効セルへ投入し、点源・面源と排他でなく重ね合わせ。
  !           降雨中濃度(湿性沈着 wq_rain_conc/wq_rain_series、mg/L)は
  !           地表到達雨量 s%pre×濃度を全域投入(これも重ね合わせ)。
  !           境界流入濃度(区間流入ごと、mg/L)は b%cqin テーブル経由で
  !           輸送カーネルに渡す。水位規定セルは系外の水で、その濃度
  !           (水位規定セル群ごと、mg/L。既定 0 = 清水)は b%stage(n)%cq 経由で
  !           swflow_enc の置き直し(§30.9)に渡す
  !   浸透:   f_wq_infil=1(既定)で浸透水に濃度同伴し、地下質量プール
  !           s%cg へ移す。gwflow の鉛直交換が s%fxg に浸透量を記録し、
  !           本モジュールが読んでゼロ戻しする契約。読むのは m_wq_infil
  !           (run_step が地下水の鉛直の段と側方の段の間に呼ぶ。同じステップの
  !           雨の物質を先に投入する)と、側方の段の補充の分を読む m_wq_calc
  !           (§30.13)。0 で地表に残留
  !           (粒子態向け)。cg は幾何面積基底(セル内質量 = cg×A)で
  !           保持し、cq 基底(gv×wfrac)との換算(gwfac_of)は浸透同伴・
  !           湧出還元の両端で行う — 地下横輸送(柱状量の対称交換)の
  !           質量収支が gv・wfrac の分布によらず厳密に閉じる条件(W3)
  !   地下輸送: 側方流動(f_gwlateral=1)有効時、m_gwflow_lateral が水と
  !           同じエッジ流量で cg を風上輸送し、飽和湧出には同率移動
  !           ×1/R を同伴して s%fxs に記録する(W3。§30)。本モジュールは
  !           fxs を読んで地表 cq へ還元(湧出還元)しゼロ戻しする。
  !           遅延化係数 wq_rg(R >= 1。平衡吸着の遅延)は側方移流と
  !           湧出の実効濃度を 1/R に落とす(s%cg_rginv 経由で lateral に
  !           渡す。R→∞ で不動化)。層2(cg2)・gwflow_bucket 系は将来拡張
  !   分配:   wq_kd(L/kg)指定で溶存⇄粒子態の平衡二相分配(K1。§30.6)。
  !           溶存率 fd = 1/(1 + Kd·Css)、Css = hs·ρs/vh(要 f_suspend —
  !           geomorph init が後のため最初のステップの m_wq_infil で遅延検査)。浸透同伴は
  !           fd 分のみ、沈降は fp = 1 − fd 分が浮遊砂の沈降速度 s%sed_wf
  !           で沈む(wq_vs と排他)。水平移流は cq 一本のまま(両相とも
  !           水柱と同速。構造物の取水は溶存分 fd だけを運ぶ。§30.10)。再懸濁は
  !           f_wq_settle=1 + 洗い出し(せん断項)の既存機構が担う
  !   管路:   wq_gwc_conc(mg/L)指定で管路連続体層(f_gwconduit)と連携
  !           (下水噴出の衛生リスク評価。供給側固定濃度近似 = 管内の
  !           質量は解かず、噴出・陸側開放吐口の水量 s%fxco に固定濃度を
  !           乗じた質量を地表 cq へ投入する。晴天時汚水の定数濃度近似)。
  !           枡流入は f_wq_gwc_in=1(既定)で s%fxci の水量に濃度同伴し
  !           管路台帳へ除去(0 で地表残留)。fxci/fxco は fxg と同じ
  !           「conduit が記録し本モジュールが読んでゼロ戻し」の契約。
  !           管内の質量プール・管内移流は将来拡張(§46.5 の議論)
  !   ダム:   捕捉帯セルは毎ステップ全量吸収されるため質量も同伴し、
  !           貯留湖沼(dmode>0)は完全混合プール M へ移す(§30.7)。
  !           放流はこの歩の放流量 × 濃度 M/V を放流セルへ水と同じ
  !           セル数等分で同伴(複数放流工は struct 順の逐次比例縮小)。
  !           水位固定湖沼(dmode=0)は水と同じく系外 = 台帳計上のみ。
  !           M は決定的総和で全ランク同値に維持し、wq.dat に保存する
  !   ため池: rscap の吸収は boundary_h が s%fxr に記録し、本モジュールが
  !           同率移動で質量を同伴してセル別プール s%crs へ移す(§30.7。
  !           fxg と同型の契約)。満水後のあふれ水は吸収されない。プールから
  !           出るのは減衰とため池から汲むポンプ(§30.10)だけ(蒸発は純水のみ)
  !   水田:   水田貯留(fn_paddy)のタンク(表現 A)は種類ごとの物質のプール s%cpn・s%cpd(セル面積基底)を
  !           持つ。水と物質の出入り(落水・越流・双方向の流入・減水深)は水を動かす m_paddy が同じ割合で動かし
  !           (取水・ポンプと同じ契約。§30.10)、本モジュールは水田の上の雨の物質をプールへ入れ(s%pdfa。
  !           集水面積率のときは集水面積の雨の物質も地表から除き(s%pdfc)、近傍から配られた雨の物質を受ける
  !           セルのプールへ入れる(s%pdcr。§127.15))、プールに減衰・沈降を掛け、減水深で系外へ出た物質
  !           (s%fmpd。m_paddy が記録)を台帳に積む。双方向のタンクへ入る水の粒子態(wq_kd)を m_paddy が田面に
  !           落とした物質(s%fspd)は台帳の沈降に積む(§127.19)。
  !           区画の解像(表現 B)の区画の水は地表の水のまま(減水深の持ち出しだけ同じ記録)。
  !           docs/paddy_plan.md §16.1、developer.md §127.10
  !   蒸発:   純水のみが抜けるため質量は残留(濃縮)= 物理的に正しい。
  !           コード上の連携は不要
  !   析出:   wq_csat(mg/L)を与えると、溶解度を超えた分と干上がったセルの水柱の物質を
  !           表面蓄積プール s%bp へ移し(析出)、未飽和の水へ溶かす(wq_kdis の一次の溶解。
  !           未指定は瞬時)。浸透する水は析出物を飽和まで溶かして地下の質量プールへ運ぶ。
  !           地下水と一緒に動く濃度 cg/hg も溶解度で頭打ちにする(s%cg_csat 経由で
  !           m_gwflow_lateral・m_gwflow_pump が読む)。wq.csv に precip_g・dissol_g を足す(§145)
  !   成分:   wq_pool_frac を与えると、表面蓄積プールを洗い出されやすさの違う成分(4 つまで)に
  !           分ける。成分 1 は s%bp、成分 2 以降は s%bpx。初期プール・蓄積レート・蓄積上限・沈降の
  !           戻りを割合で分け、洗い出しの係数だけを成分ごとに変える。水柱の物質 cq は 1 つのまま
  !           (§206)
  !   海:     海域マスクの海セルは質量を持たない(点源・面源のセルに海セルがあれば init で止め、
  !           分布面源・降雨・蓄積は海セルに入れない。§187.2)。海から陸へ入る水は清水だが、wq_sea_conc
  !           (mg/L)を与えると、輸送カーネルが海セルを供給元とする面にその濃度を使う
  !           (s%cq_sea 経由。台帳は in_sea_g。§145)。初期濃度は一様 wq_c0 か分布 fn_wq_c0
  !   混合:   wq_diff(m2/s)を与えると、水のある陸のセルの間に、濃度の勾配に比例する拡散の
  !           流束 D·h_e·ΔC/Δr を足す(湖・湾・幅の広い川の水平の混合。風・二次流などを
  !           係数 1 つに代表させる校正値)。実体は輸送カーネル advect_scalar(§145)
  !   save:   s%cq・cg・プール bp・ため池 crs・ダムの M をモジュール私有ファイル
  !           wq.dat で保存(§7 の契約C と同型。state.dat の形式は不変。cg の
  !           基底変更(2026-08-26)で save_version を更新済み。累積の台帳は保存しない)。
  !           プールを成分に分けたときは、末尾に成分の数の印と成分 2 以降を足す(§206)
  !   診断:   result/wq.csv(投入・浸透・ダム捕捉・減衰など。海セル・開いた辺・
  !           水位規定セルとの出入りは swflow_enc が記録場 s%cqx に積み、末尾の
  !           out_*/in_* 列へ。§30.9。取水で系外へ持ち出した量は boundary_h と
  !           m_gwflow_pump が同じ記録場に積み、列 out_intake_g へ。§30.10。その後ろに水田・
  !           析出と溶解・海から入る量・プールの成分の条件付きの列が続く。rank0、dt_recrd 間隔)。
  !   取水:   内部ソースの吸い込み・ポンプ・カルバート・分水は、取水した水と同じ
  !           割合で取水セルの cq を運ぶ(Kd 分配が有効なら溶存分 fd だけ。粒子態は
  !           浮遊砂と一緒に取水側に残る)。ため池から汲むポンプは crs から、管路から
  !           汲むポンプは管路の水を wq_gwc_conc とみなす(記録場 fxco)。井戸揚水は
  !           層1の溶存分(1/R)を系外へ持ち出す。実体は boundary_h(m_swflow_enc_bc)と
  !           m_gwflow_pump(§30.10)
  !           濃度場 C(m_output)とプローブ・測線負荷列(m_record)は
  !           s%cqc / s%cq を読む
  !   MPI:    発生源はセル局所、台帳集計は par_sum_rows(決定的)
  ! ======================================================================
  use iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state, sect_cell, sect_vh
  use m_boundary, only : t_boundary, e_struct_dam, interp_series, read_cell_file2
  use m_swflow_enc, only : swflow_vh, chn
  use m_gwflow_conduit, only : t_gwcond, gwflow_conduit_ready
  use list_wq, only : t_list_wq, list_wq_read, nwqgmax, nwqcmax, nwqvmax, nwqfmax, nwqsmax, nwqpmax
  use m_fileio, only : fileio_read_matrix
  use m_restart, only : restart_write_cell, restart_read_cell, restart_write_zero, restart_skip
  use m_sysdep_util, only : sysdep_mkdir
  use m_parallel, only : dcp, is_root, par_info, par_stop, par_abort, par_sum_rows, &
                         par_gather_to, par_scatter_cell, par_allreduce_max, &
                         par_allreduce_maxi, par_allreduce_sumr
  use m_util, only : itoa, es_out
  implicit none
  private
  public :: t_wq
  public :: m_wq_init
  public :: m_wq_infil
  public :: m_wq_calc
  public :: m_wq_derive
  public :: m_wq_record
  public :: m_wq_dispose

  real, parameter :: secday = 86400.0
  ! 原単位 kg/ha/day -> g/s/m2(1 kg/ha/day = 1000 g / 10000 m2 / 86400 s)
  real, parameter :: unit2gsm2 = 1000.0 / 10000.0 / 86400.0
  real, parameter :: kgha2gm2 = 0.1          ! kg/ha -> g/m2
  real, parameter :: rhow = 1000.0           ! 水の密度 (kg/m3。せん断応力の次元化)

  ! 発生源グループ(点源・面源共通の骨格)
  type t_wqsrc
    integer :: nc = 0                    ! 自帯内のセル数
    integer, allocatable :: cells(:,:)   ! 自帯内のセル (1:2, 1:nc)
    integer :: ncall = 0                 ! グループ全体のセル数(負荷の等分配用)
    real :: q0 = 0.0                     ! 一定値(点源 g/s、面源 kg/ha/day)
    integer :: nser = 0                  ! 時系列の点数(0 = 一定値)
    real, allocatable :: ser(:,:)        ! 時系列 (1:2, 1:nser) = (s, 値)
  end type

  ! ダム・湖沼の質量台帳+完全混合プール(§30.7)
  type t_wqdam
    integer :: ist = 0                   ! b%struct のインデックス
    integer :: nc = 0                    ! 自帯内の捕捉帯セル数
    integer, allocatable :: cells(:,:)
    integer :: dmode = 0                 ! 運転モード(0 = 水位固定湖沼 = プールなし)
    integer :: lref = 0                  ! >0: 参照先湖沼の wq%dam インデックス
    logical :: pooled = .false.          ! 質量プールを持つ(dmode>0 かつ lref=0)
    integer :: ncout_all = 0             ! 放流セル総数(質量の等分配用)
    integer :: ncout = 0                 ! 自帯内の放流セル数
    integer, allocatable :: cout(:,:)    ! 自帯内の放流セル (1:2, 1:ncout)
    real(real64) :: mass = 0.0_real64    ! 質量プール M (g。全ランク同値に維持。
                                         !   放流濃度 = M/V の完全混合。save 対象)
  end type

  type t_wq
    ! init に早期 return 経路があるため全成分デフォルト初期化必須(§13)
    logical :: enabled = .false.
    logical :: initialized = .false.
    integer :: f_infil = 1
    real :: gwc_conc = -1.0                         ! 管路連携: 噴出・吐口水の固定濃度
                                                    !   (g/m3。負 = 連携無効)
    integer :: f_gwc_in = 1                         ! 管路連携: 枡流入の同伴 (0:残留, 1:台帳へ)
    logical :: gwc_checked = .false.                ! f_gwconduit 有効性の遅延検査済み
    real :: fdec = 1.0                              ! 1ステップの減衰係数 exp(-k·dt)(1=減衰なし)
    real :: vs = 0.0                                ! 沈降速度 (m/s。0=なし)
    real :: kdsi = -1.0                             ! 平衡分配係数 Kd (m3/kg。負 = 分配無効。§30.6)
    logical :: kd_checked = .false.                 ! f_suspend 有効性の遅延検査済み
    real :: rhos = 0.0                              ! 土粒子密度 ρs (kg/m3。= (s+1)·ρw。遅延検査で設定)
    integer :: npt = 0, nar = 0
    type(t_wqsrc), allocatable :: pt(:), ar(:)
    integer :: nin = 0                              ! 境界流入濃度の指定数
    integer, allocatable :: inifl(:)                ! 対象の区間流入番号
    real, allocatable :: incval(:)                  ! 一定濃度 (g/m3)
    type(t_wqsrc), allocatable :: inser(:)          ! 時系列(ser のみ使用)
    integer :: nst = 0                              ! 水位規定セルの境界濃度の指定数(§30.9)
    integer, allocatable :: stgrp(:)                ! 対象の水位規定セル群の番号
    real, allocatable :: stval(:)                   ! 一定濃度 (g/m3)
    type(t_wqsrc), allocatable :: stser(:)          ! 時系列(ser のみ使用)
    real, allocatable :: rmap(:,:)                  ! 分布面源の投入率 (g/s/m2。地理的
                                                    !   面積あたり。帯。未指定なら未確保)
    logical :: have_rain = .false.                  ! 降雨中濃度(湿性沈着)の有効
    type(t_wqsrc) :: rain                           ! 降雨中濃度 (mg/L。q0 か ser)
    ! 表面蓄積プール+洗い出し(buildup-washoff。プール本体は s%bp と s%bpx。§30・§206)
    logical :: have_pool = .false.                  ! プールの有効(確保・保存・出力)
    logical :: have_bd = .false.                    ! 蓄積レートあり
    logical :: map_to_pool = .false.                ! rmap を蓄積レートとして使う
    real :: bdrate = 0.0                            ! 一様蓄積レート (g/s/m2)
    real :: bmax = 0.0                              ! 蓄積上限 (g/m2。0=線形無限)
    integer :: ncp = 1                              ! プールの成分の数(1〜nwqpmax)
    real :: frac(1:nwqpmax) = 1.0                   ! 成分の割合(1:ncp の合計が 1)
    logical :: have_wash = .false.                  ! 洗い出しの有効
    logical :: have_shear = .false.                 ! せん断の項の有効(どれかの成分の wkf > 0)
    real :: wkr(1:nwqpmax) = 0.0                    ! 雨滴洗い出し係数 (1/m。成分ごと)
    real :: wkf(1:nwqpmax) = 0.0                    ! せん断洗い出し係数 (1/s。成分ごと)
    real :: wtauc = 1.0                             ! 限界せん断応力 (N/m2。全成分に共通)
    integer :: f_settle = 0                         ! 沈降の行き先 (0:消失, 1:プール)
    ! 析出と溶解(wq_csat。析出物は表面蓄積プール s%bp に置く。§145)
    logical :: have_sat = .false.                   ! 溶解度の指定あり(wq.csv に析出・溶解の 2 列を足す)
    logical :: have_sea = .false.                   ! 海から入る水の濃度の指定あり(wq.csv に in_sea_g を足す)
    real :: csat = -1.0                             ! 溶解度 (g/m3。負 = 上限なし)
    real :: kdis = -1.0                             ! 溶解の物質移動係数 (m/s。負 = 瞬時に飽和まで)
    integer :: ndam = 0
    type(t_wqdam), allocatable :: dam(:)
    logical :: have_rs = .false.            ! ため池(rscap)同伴の有効(§30.7)
    logical :: have_pd = .false.            ! 水田貯留(fn_paddy)の指定あり = wq.csv に水田の 2 列を足す
                                            !   (§127.10。指定のない計算の wq.csv の形は変えない)
    real(real64) :: dam_decay = 0.0_real64  ! ダムプールの減衰消失の累積 (g。全ランク
                                            !   同値 = 台帳へは rank0 の出力時に加算)
    ! 診断(行部分和 real64。累積 m3 でなく質量 g)
    real(real64), allocatable :: vrow(:,:)  ! (js:je, 1:25) 1=点源 2=面源 3=浸透(→cg)
                                            !   4=ダム捕捉 5=減衰消失 6=沈降
                                            !   7=分布面源 8=降雨沈着 9=蓄積(→bp)
                                            !   10=洗い出し(bp→cq) 13=湧出還元(cg→cq)
                                            !   14=ダム放流(プール→cq) 15=ため池吸収(→crs)
                                            !   11=管路噴出・吐口の投入 12=枡流入(→管路台帳)
                                            !   16=海セルへの流出 17=開いた辺からの流出
                                            !   18=開いた辺からの流入 19=水位規定セルへの
                                            !   流出 20=水位規定セルからの流入(s%cqx から。§30.9)
                                            !   21=取水で系外へ持ち出した量(吐口のない
                                            !   ポンプ・域外分水・内部ソースの吸い込み・
                                            !   井戸揚水。s%cqx から。§30.10)
                                            !   22=水田の減水深で系外へ(s%fmpd から。§127.10)
                                            !   23=析出(cq→bp) 24=析出物の溶解(bp→cq、浸透水が
                                            !   溶かして地下へ運んだ分 bp→cg を含む。§145)
                                            !   25=海セルからの流入(s%cqx の列 7 から。§145)
    integer :: un = 0                       ! CSV 装置番号(rank0。open(newunit=) は負値。§22)
  end type

contains


!----------------------------------------------------------------------
! 水質モジュールを初期化する
!   fn_wq 未指定 or f_wq=0 なら何もしない(enabled = .false.)。
!   swflow init より前に呼ぶこと(s%wq_active を立てるため)。
!   セル検証はゾーン2(全域 x/rw が使える帯縮小前)で行う
!----------------------------------------------------------------------
subroutine m_wq_init(wq, p, g, b, s)
  type(t_wq), intent(out) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(inout) :: b   ! cqin テーブルの確保
  type(t_state), intent(inout) :: s      ! cq/cqc/fxg の確保と wq_active
  type(t_list_wq) :: list
  integer :: k
  real :: rsmax(1)

  if (len_trim(p%fn_wq) == 0) return
  if (p%f_gridsystem /= 0) then
    call par_stop("list_wq: water quality transport supports the ENC grid only " &
                  //"(same restriction as suspended sediment)")
  end if

  call list_wq_read(p, list)
  if (list%f_wq == 0) return    ! fn を書いたまま一時無効化する経路

  if (list%wq_c0 < 0.0) call par_stop("list_wq: wq_c0 must be >= 0")
  if (list%f_wq_infil < 0 .or. list%f_wq_infil > 1) then
    call par_stop("list_wq: f_wq_infil must be 0(remain at surface) or 1(carry with infiltration)")
  end if
  wq%f_infil = list%f_wq_infil

  ! --- 地下輸送の遅延化係数(W3。平衡吸着の遅延 R = 1 + ρb·Kd/θ を
  !     物理量として直接与える — 導出は前処理。§0)---
  if (list%wq_rg > -9998.0) then
    if (list%wq_rg < 1.0) call par_stop("list_wq: wq_rg must be >= 1 (retardation factor)")
    if (wq%f_infil /= 1) then
      call par_stop("list_wq: wq_rg requires f_wq_infil=1 (groundwater mass pool)")
    end if
    s%cg_rginv = 1.0 / list%wq_rg
  end if

  ! --- 管路連続体層との連携(下水噴出の衛生リスク評価。§30 追記) ---
  !     f_gwconduit の有効性は gwflow init が後のため最初の calc で遅延検査
  if (list%wq_gwc_conc > -9998.0) then
    if (list%wq_gwc_conc < 0.0) call par_stop("list_wq: wq_gwc_conc must be >= 0")
    wq%gwc_conc = list%wq_gwc_conc                  ! mg/L = g/m3(換算不要)
  end if
  if (list%f_wq_gwc_in < 0 .or. list%f_wq_gwc_in > 1) then
    call par_stop("list_wq: f_wq_gwc_in must be 0(remain at surface) or 1(carry to conduit)")
  end if
  wq%f_gwc_in = list%f_wq_gwc_in

  ! --- 一次減衰(半減期か k20 の排他。W2)と沈降 ---
  if (list%wq_thalf > -9998.0 .and. list%wq_k20 > -9998.0) then
    call par_stop("list_wq: specify decay by either wq_thalf (half-life) or wq_k20, " &
                  //"not both")
  end if
  if (list%wq_thalf > -9998.0) then
    if (list%wq_thalf <= 0.0) call par_stop("list_wq: wq_thalf must be > 0")
    wq%fdec = exp(-log(2.0) / (list%wq_thalf * secday) * p%dt)
  else if (list%wq_k20 > -9998.0) then
    if (list%wq_k20 < 0.0) call par_stop("list_wq: wq_k20 must be >= 0")
    wq%fdec = exp(-list%wq_k20 / secday * p%dt)
  end if
  if (list%wq_vs > -9998.0) then
    if (list%wq_vs < 0.0) call par_stop("list_wq: wq_vs must be >= 0")
    wq%vs = list%wq_vs / secday
  end if

  ! --- 水平の混合係数(§145)。輸送カーネル(swflow_enc の advect_scalar)が読む。
  !     陽解法の安定条件は幾何の確定する m_swflow_enc_init が検査する ---
  if (list%wq_diff > -9998.0) then
    if (list%wq_diff < 0.0) call par_stop("list_wq: wq_diff must be >= 0 (m2/s)")
    s%cq_diff = list%wq_diff
  end if

  ! --- 流れの向きに合わせた分散(§242)。流れの方向に D_L = wq_disp_l·h u*、横断の方向に D_T = wq_disp_t·h u*。
  !     wq_disp_l を省くと横断と同じ値(等方)、wq_disp_t を省くと 0。輸送カーネル(swflow_enc の advect_scalar)が
  !     読む。陽解法の安定条件は流れで変わるので、カーネルの側が毎ステップ検査する ---
  if (list%wq_disp_t > -9998.0) then
    if (list%wq_disp_t < 0.0) call par_stop("list_wq: wq_disp_t must be >= 0 (coefficient of h u*)")
    s%cq_dt = list%wq_disp_t
    s%cq_dl = list%wq_disp_t
  end if
  if (list%wq_disp_l > -9998.0) then
    if (list%wq_disp_l < 0.0) call par_stop("list_wq: wq_disp_l must be >= 0 (coefficient of h u*)")
    if (list%wq_disp_l < s%cq_dt) then
      call par_stop("list_wq: wq_disp_l (along the flow) must be >= wq_disp_t (across the flow)")
    end if
    s%cq_dl = list%wq_disp_l
  end if

  ! --- 溶解度と析出物の溶解の速さ(§145)。析出物は表面蓄積プールに置くので、プールを
  !     有効にする(setup_pool)。二相分配 wq_kd との併用は初版では止める(溶解度は溶存態の
  !     濃度の上限で、粒子態との配分の定義が要る) ---
  if (list%wq_csat > -9998.0) then
    if (list%wq_csat <= 0.0) call par_stop("list_wq: wq_csat must be > 0 (mg/L)")
    if (list%wq_kd > -9998.0) then
      call par_stop("list_wq: wq_csat cannot be combined with wq_kd (two-phase partition) in this version")
    end if
    wq%have_sat = .true.
    wq%csat = list%wq_csat
    s%cg_csat = wq%csat
  end if
  if (list%wq_kdis > -9998.0) then
    if (.not. wq%have_sat) call par_stop("list_wq: wq_kdis requires wq_csat (solubility)")
    if (list%wq_kdis < 0.0) call par_stop("list_wq: wq_kdis must be >= 0 (m/day)")
    wq%kdis = list%wq_kdis / secday
  end if

  ! --- 海域マスクの海セルから陸へ入る水の濃度(§145)。輸送カーネルが海セルを供給元とする面の
  !     濃度に使う(海セルは質量を持たないまま。台帳は in_sea_g) ---
  if (list%wq_sea_conc > -9998.0) then
    if (list%wq_sea_conc < 0.0) call par_stop("list_wq: wq_sea_conc must be >= 0 (mg/L)")
    if (wq%have_sat .and. list%wq_sea_conc > wq%csat) then
      call par_stop("list_wq: wq_sea_conc must not exceed the solubility wq_csat")
    end if
    wq%have_sea = .true.
    s%cq_sea = list%wq_sea_conc
  end if

  ! --- 平衡分配係数 Kd(K1。溶存⇄粒子態の二相分配。§30.6)---
  !     f_suspend の有効性は geomorph init が後のため最初の calc で遅延検査
  if (list%wq_kd > -9998.0) then
    if (list%wq_kd <= 0.0) call par_stop("list_wq: wq_kd must be > 0 (L/kg)")
    if (list%wq_vs > -9998.0) then
      call par_stop("list_wq: wq_kd and wq_vs are mutually exclusive (with Kd the " &
                    //"particulate fraction settles at the suspended-sediment velocity)")
    end if
    wq%kdsi = list%wq_kd * 1.0e-3                   ! L/kg -> m3/kg
    ! 取水で運ぶ溶存分 fd を boundary_h が求めるための写し(§30.10)
    s%cq_kd = wq%kdsi
  end if

  ! --- 発生源グループの解釈(点源・面源) ---
  call setup_sources(wq, p, g, list)

  ! --- 分布面源(全有効セル・一定。点源・面源と重ね合わせ) ---
  if (len_trim(list%fn_wq_map) > 0) call setup_map_source(wq, p, g, list)

  ! --- 降雨中濃度(湿性沈着。点源・面源・分布と重ね合わせ) ---
  call setup_rain_conc(wq, list)

  ! --- 表面蓄積プール+洗い出し(buildup-washoff) ---
  call setup_pool(wq, p, g, s, list)

  ! --- 境界流入濃度 ---
  call setup_inflow_conc(wq, g, b, list)

  ! --- 水位規定セルの境界濃度(既定 0 = 清水。§30.9)---
  call setup_stage_conc(wq, b, list)

  ! --- ダム捕捉台帳(全ダム・湖沼が対象) ---
  call setup_dams(wq, g, b)

  ! --- ため池(rscap)同伴の有効判定(§30.7): rscap セルがどこかの帯に
  !     あれば全ランクで有効化する(確保・saveの読み書き順が全ランク・
  !     全ケースで同一になる条件。判定は allreduce = 決定的)---
  rsmax(1) = 0.0
  do k = dcp%js, dcp%je
    rsmax(1) = max(rsmax(1), maxval(g%rscap(:,k)))
  end do
  call par_allreduce_max(rsmax)
  wq%have_rs = rsmax(1) > 0.0

  ! --- 状態の確保 ---
  allocate(s%cq(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%cqc(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (wq%have_rs) then
    ! ため池の吸収量記録場と質量プール(boundary_h が fxr に記録し、
    ! 本モジュールが消費して crs へ同伴する契約。§30.7)
    allocate(s%fxr(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(s%crs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  if (wq%f_infil == 1) then
    allocate(s%fxg(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(s%cg(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    ! 湧出同伴質量の記録場(W3。gwflow_lateral が書き、本モジュールが
    ! 読んで cq へ還元しゼロ戻し。側方無効時は恒久 0 のまま)
    allocate(s%fxs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  if (wq%gwc_conc >= 0.0) then
    ! 管路連携の交換量記録場(fxg と同じ契約。conduit は allocated 判定で
    ! 記録するだけ = wq を知らない)
    allocate(s%fxco(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    if (wq%f_gwc_in == 1) allocate(s%fxci(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  ! 初期濃度(mg/L)から柱状量へ: cq = conc × vh。init 時点は swflow 未初期化
  ! (σ の sdep 未構築)だが、restore 前のフレッシュ初期 h に対する換算は
  ! vh=h の矩形でよい(σ 有効時の初期水深は通常 0。非 0 初期水面に σ を
  ! 併用する場合の初期質量は矩形換算=既知の妥協)
  if (len_trim(list%fn_wq_c0) > 0) then
    ! 初期濃度の分布(mg/L。§145)。一様値 wq_c0 と排他。換算は下の一様値と同じ
    ! (cq = 濃度 × 水深)で、海セルに置かないのも同じ
    if (list%wq_c0 > 0.0) then
      call par_stop("list_wq: specify the initial concentration by either wq_c0 (uniform) " &
                    //"or fn_wq_c0 (map), not both")
    end if
    block
      real, allocatable :: c0m(:,:)
      integer :: i2, j2
      allocate(c0m(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      call read_map_scatter(p, g, list%fn_wq_c0, "fn_wq_c0", 1.0, c0m)
      do j2 = max(dcp%jsh, 1), min(dcp%jeh, g%ny)
        do i2 = max(dcp%ish, 1), min(dcp%ieh, g%nx)
          if (g%x(i2,j2) <= 0) cycle
          if (g%sw(i2,j2) > 0) cycle
          s%cq(i2,j2) = c0m(i2,j2) * max(s%h(i2,j2), 0.0)
        end do
      end do
      deallocate(c0m)
    end block
  end if
  if (list%wq_c0 > 0.0) then
    do k = dcp%jsh, dcp%jeh
      s%cq(:,k) = list%wq_c0 * max(s%h(:,k), 0.0)
    end do
    ! 海セル(sw>0)には質量を置かない(2026-10-22。§30.8): 海セルは水位を
    ! 強制する境界で、advect_scalar の受け手から外れるため cq が輸送で
    ! 減らず、風上の供給元としては読まれて海から陸への流入が c0×h_init/hsea0
    ! の濃度を持ち続ける(無限供給)実バグの修正。表面蓄積プール・積雪・
    ! 氷河と同じ「海セルには置かない」原則(ゾーン2 = sw は帯行で使える)
    block
      integer :: i2, j2
      do j2 = max(dcp%jsh, 1), min(dcp%jeh, g%ny)
        do i2 = max(dcp%ish, 1), min(dcp%ieh, g%nx)
          if (g%sw(i2,j2) > 0) s%cq(i2,j2) = 0.0
        end do
      end do
    end block
  end if

  ! --- リスタート ---
  if (p%f_state_restore > 0) call restore_state(wq, p, g, s)

  allocate(wq%vrow(dcp%js:dcp%je, 1:25), source = 0.0_real64)
  ! 系外との出入りの記録場(swflow_enc の輸送カーネルと水位規定セルの置き直しが
  ! 行部分和で書き、m_wq_calc が台帳へ移してゼロ戻し。fxg と同型の契約。§30.9。
  ! 列 6 は取水で系外へ持ち出した量。boundary_h と m_gwflow_pump が書く。§30.10。
  ! 列 7 は海セルから入った量。輸送カーネルが wq_sea_conc の指定のあるときだけ書く。§145)
  allocate(s%cqx(dcp%js:dcp%je, 1:7), source = 0.0_real64)
  ! 境界の濃度の初期値: 区間流入の濃度の表と水位規定セルの境界濃度(最初のステップの輸送と
  ! 置き直しが読む。以後は m_wq_calc が毎ステップ更新する)。時刻は時間ループの開始の時刻
  ! t0 + dt·it0(再開では保存した時刻)で、連続ランがそのステップの終わりに埋めた値と同じになる。
  ! init の時点の s%t は再開でも t0 のまま(m_main が全モジュールの init の後に進める)なので
  ! 使わない。式は m_state_updatetime の s%t と同じ(§30.11)
  call update_bound_conc(wq, g, b, p%t0 + p%dt * s%it0)

  ! --- 診断 CSV(rank0。累積はラン先頭からの積算 = restore でリセット) ---
  !     系外との出入りの列(out_sea_g 以降)は末尾に追加した(§30.9。既存の
  !     列の位置は変えない)。out_intake_g は §30.10 で、水田の 2 列(タンクのプールの質量・減水深の
  !     持ち出し)は §127.10 で最後に追加した(水田貯留 fn_paddy を指定した計算だけ)
  wq%have_pd = len_trim(p%fn_paddy) > 0
  if (is_root) then
    open(newunit=wq%un, file=trim(p%dir_result)//"/wq.csv", status='replace')
    ! 条件付きの列は末尾に、水田(fn_paddy)→ 析出と溶解(wq_csat)→ 海からの流入(wq_sea_conc)→
    ! プールの成分ごとの質量(wq_pool_frac)の順で足す(指定のない計算の列は変わらない)
    block
      character(len=:), allocatable :: head
      head = "time_s,in_point_g,in_area_g,in_map_g,in_rain_g,in_gwc_g," &
             //"in_bldup_g,wash_g,to_gw_g,seep_g,to_gwc_g,to_dam_g,rel_dam_g," &
             //"to_rs_g,decay_g,settle_g,mass_surface_g,mass_gw_g,mass_pool_g," &
             //"mass_dam_g,mass_rs_g,out_sea_g,out_edge_g,in_edge_g,out_stage_g," &
             //"in_stage_g,out_intake_g"
      if (wq%have_pd) head = head//",mass_paddy_g,out_paddy_perc_g"
      if (wq%have_sat) head = head//",precip_g,dissol_g"
      if (wq%have_sea) head = head//",in_sea_g"
      if (wq%ncp > 1) then
        do k = 1, wq%ncp
          head = head//",mass_pool"//itoa(k)//"_g"
        end do
      end if
      write(wq%un, '(a)') head
    end block
  end if

  s%wq_active = .true.
  wq%enabled = .true.
  wq%initialized = .true.
  call par_info("water quality (load runoff) enabled")
end subroutine


!----------------------------------------------------------------------
! 発生源グループの解釈(点源=g/s、面源=kg/ha/day。セルは inline か
! ファイル。負荷は一定か時系列の排他)
!----------------------------------------------------------------------
subroutine setup_sources(wq, p, g, list)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_wq), intent(in) :: list
  integer :: igrp

  ! グループ数(セルを指定した最後の番号。1 からの連続を要求し、飛びは止める)
  call count_groups("point source", list%wq_pt_cell, list%fn_wq_pt_cell, &
                    list%wq_pt_load, list%wq_pt_series, wq%npt)
  call count_groups("diffuse source", list%wq_ar_cell, list%fn_wq_ar_cell, &
                    list%wq_ar_load, list%wq_ar_series, wq%nar)
  if (wq%npt > 0) allocate(wq%pt(1:wq%npt))
  if (wq%nar > 0) allocate(wq%ar(1:wq%nar))

  do igrp = 1, wq%npt
    call setup_one_source(wq%pt(igrp), p, g, "point source", igrp, &
                          list%wq_pt_cell(:,:,igrp), list%fn_wq_pt_cell(igrp), &
                          list%wq_pt_load(igrp), list%wq_pt_series(:,:,igrp))
  end do
  do igrp = 1, wq%nar
    call setup_one_source(wq%ar(igrp), p, g, "diffuse source", igrp, &
                          list%wq_ar_cell(:,:,igrp), list%fn_wq_ar_cell(igrp), &
                          list%wq_ar_load(igrp), list%wq_ar_series(:,:,igrp))
  end do
end subroutine


!----------------------------------------------------------------------
! 発生源のグループ数 = セル(inline かファイル)を指定した最後のグループの番号。
! それより前にセルのない番号があれば止める(後ろのグループが黙って落ちないように)。
! セルのないグループに負荷(一定・時系列)を書いたときも止める(§187.3)
!----------------------------------------------------------------------
subroutine count_groups(label, cells, fns, q0, series, n)
  character(len=*), intent(in) :: label
  integer, intent(in) :: cells(:,:,:)
  character(len=*), intent(in) :: fns(:)
  real, intent(in) :: q0(:)
  real, intent(in) :: series(:,:,:)
  integer, intent(out) :: n
  integer :: igrp
  n = 0
  do igrp = 1, size(fns)
    if (cells(1,1,igrp) /= -9999 .or. len_trim(fns(igrp)) > 0) n = igrp
  end do
  do igrp = 1, size(fns)
    if (cells(1,1,igrp) /= -9999 .or. len_trim(fns(igrp)) > 0) cycle
    if (igrp < n) then
      call par_stop("list_wq: "//label//" "//itoa(igrp)//" has no cells but group " &
                    //itoa(n)//" has (number the groups from 1 without gaps)")
    end if
    if (q0(igrp) > -9998.0 .or. series(1,1,igrp) > -9998.0) then
      call par_stop("list_wq: "//label//" "//itoa(igrp)//" has a load but no cells")
    end if
  end do
end subroutine


subroutine setup_one_source(src, p, g, label, igrp, cells, fn, q0, series)
  type(t_wqsrc), intent(inout) :: src
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: label
  integer, intent(in) :: igrp
  integer, intent(in) :: cells(:,:)
  character(len=*), intent(in) :: fn
  real, intent(in) :: q0
  real, intent(in) :: series(:,:)
  integer, allocatable :: wkcell(:,:)
  integer :: n, k, i, j

  ! --- セル集合(inline かファイルの排他) ---
  if (len_trim(fn) > 0 .and. cells(1,1) /= -9999) then
    call par_stop("list_wq: specify the cells of "//label//" "//itoa(igrp) &
                  //" either inline or by file, not both")
  end if
  if (len_trim(fn) > 0) then
    call read_cell_file2(trim(p%dir_data)//"/"//trim(fn), n, wkcell)
  else
    n = 0
    do k = 1, size(cells, 2)
      if (cells(1,k) == -9999) exit
      n = n + 1
    end do
    allocate(wkcell(1:2, 1:max(n,1)))
    wkcell(1:2, 1:n) = cells(1:2, 1:n)
  end if
  if (n < 1) call par_stop("list_wq: "//label//" "//itoa(igrp)//" has no cells")
  src%ncall = n

  ! --- 検証(全域マスク。ゾーン2で全ランク冗長・同一判定) ---
  do k = 1, n
    i = wkcell(1,k)
    j = wkcell(2,k)
    if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
      call par_stop("list_wq: "//label//" "//itoa(igrp)//" has a cell outside the domain")
    end if
    if (g%x(i,j) <= 0) then
      call par_stop("list_wq: "//label//" "//itoa(igrp)//" has a cell outside the valid area")
    end if
    ! 海域マスクの海セルは質量を持たない(§30.8)。入れた負荷は在庫に数えられず、海から陸へ
    ! 入る水の供給元として読まれ続けるので止める(§187.2)
    if (g%sw(i,j) > 0) then
      call par_stop("list_wq: "//label//" "//itoa(igrp) &
                    //" has a sea cell of the sea mask (sea cells hold no substance)")
    end if
  end do

  ! --- 自帯内のセルだけ保持 ---
  src%nc = 0
  do k = 1, n
    if (wkcell(2,k) >= dcp%js .and. wkcell(2,k) <= dcp%je) src%nc = src%nc + 1
  end do
  allocate(src%cells(1:2, 1:max(src%nc,1)), source = 0)
  src%nc = 0
  do k = 1, n
    if (wkcell(2,k) < dcp%js .or. wkcell(2,k) > dcp%je) cycle
    src%nc = src%nc + 1
    src%cells(1:2, src%nc) = wkcell(1:2, k)
  end do

  ! --- 負荷(一定か時系列の排他。時系列は 経過日 -> 秒) ---
  n = 0
  do k = 1, size(series, 2)
    if (series(1,k) <= -9998.0) exit
    n = n + 1
  end do
  if (n > 0 .and. q0 > -9998.0) then
    call par_stop("list_wq: specify the load of "//label//" "//itoa(igrp) &
                  //" by either a constant or a time series, not both")
  end if
  if (n == 0 .and. q0 <= -9998.0) then
    call par_stop("list_wq: no load specified for "//label//" "//itoa(igrp))
  end if
  if (n > 0) then
    do k = 2, n
      if (series(1,k) <= series(1,k-1)) then
        call par_stop("list_wq: time series of "//label//" "//itoa(igrp) &
                      //" must have monotonically increasing times (elapsed days)")
      end if
    end do
    ! 負荷の値は一定値と同じく 0 以上(負の負荷は質量を消し、濃度を負にしうる。§187.3)
    do k = 1, n
      if (series(2,k) < 0.0) then
        call par_stop("list_wq: time series of "//label//" "//itoa(igrp)//" loads must be >= 0")
      end if
    end do
    allocate(src%ser(1:2, 1:n))
    src%ser(1,1:n) = series(1,1:n) * secday
    src%ser(2,1:n) = series(2,1:n)
    src%nser = n
  else
    if (q0 < 0.0) call par_stop("list_wq: load of "//label//" "//itoa(igrp)//" must be >= 0")
    src%q0 = q0
  end if
end subroutine


!----------------------------------------------------------------------
! 境界流入濃度の解釈(区間流入番号ごと。b%cqin テーブルを確保する)
!----------------------------------------------------------------------
subroutine setup_inflow_conc(wq, g, b, list)
  type(t_wq), intent(inout) :: wq
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(inout) :: b
  type(t_list_wq), intent(in) :: list
  integer :: ifl, n, k, m

  wq%nin = 0
  do ifl = 1, nwqfmax
    if (list%wq_in_conc(ifl) > -9998.0 .or. list%wq_in_series(1,1,ifl) > -9998.0) then
      wq%nin = wq%nin + 1
    end if
  end do
  if (wq%nin == 0) return

  if (b%ninflow <= 0) then
    call par_stop("list_wq: wq_in_conc/wq_in_series require inflow sections " &
                  //"in &list_bound_inflow")
  end if
  allocate(wq%inifl(1:wq%nin), source = 0)
  allocate(wq%incval(1:wq%nin), source = 0.0)
  allocate(wq%inser(1:wq%nin))
  m = 0
  do ifl = 1, nwqfmax
    if (list%wq_in_conc(ifl) <= -9998.0 .and. list%wq_in_series(1,1,ifl) <= -9998.0) cycle
    m = m + 1
    if (ifl > b%ninflow) then
      call par_stop("list_wq: wq_in_*("//itoa(ifl)//") has no matching inflow section")
    end if
    wq%inifl(m) = ifl
    n = 0
    do k = 1, nwqvmax
      if (list%wq_in_series(1,k,ifl) <= -9998.0) exit
      n = n + 1
    end do
    if (n > 0 .and. list%wq_in_conc(ifl) > -9998.0) then
      call par_stop("list_wq: specify wq_in_*("//itoa(ifl)//") by either a constant " &
                    //"or a time series, not both")
    end if
    if (n > 0) then
      do k = 2, n
        if (list%wq_in_series(1,k,ifl) <= list%wq_in_series(1,k-1,ifl)) then
          call par_stop("list_wq: wq_in_series("//itoa(ifl)//") must have monotonically " &
                        //"increasing times (elapsed days)")
        end if
      end do
      ! 濃度は一定値と同じく 0 以上(§187.3)
      do k = 1, n
        if (list%wq_in_series(2,k,ifl) < 0.0) then
          call par_stop("list_wq: wq_in_series("//itoa(ifl)//") concentrations must be >= 0")
        end if
      end do
      allocate(wq%inser(m)%ser(1:2, 1:n))
      wq%inser(m)%ser(1,1:n) = list%wq_in_series(1,1:n,ifl) * secday
      wq%inser(m)%ser(2,1:n) = list%wq_in_series(2,1:n,ifl)
      wq%inser(m)%nser = n
    else
      if (list%wq_in_conc(ifl) < 0.0) then
        call par_stop("list_wq: wq_in_conc("//itoa(ifl)//") must be >= 0")
      end if
      wq%incval(m) = list%wq_in_conc(ifl)
    end if
  end do

  ! 濃度テーブル(mg/L = g/m3。カーネルの風上濃度 cq/h と同じ単位系。
  ! 値の充填は init の最後と m_wq_calc が毎ステップ行う = update_bound_conc。§30.11)
  allocate(b%cqin(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
end subroutine


!----------------------------------------------------------------------
! 水位規定セルの境界濃度の解釈(水位規定セル群の番号ごと。§30.9)
!   水位規定セルは輸送物質にとって系外の水(swflow_enc が毎ステップ柱状量を
!   境界濃度 × 水深に置き直す)。指定のない群は清水(b%stage(n)%cq = 0 のまま)
!----------------------------------------------------------------------
subroutine setup_stage_conc(wq, b, list)
  type(t_wq), intent(inout) :: wq
  type(t_boundary), intent(inout) :: b
  type(t_list_wq), intent(in) :: list
  integer :: ist, n, k, m

  wq%nst = 0
  do ist = 1, nwqsmax
    if (list%wq_stage_conc(ist) > -9998.0 .or. list%wq_stage_series(1,1,ist) > -9998.0) then
      wq%nst = wq%nst + 1
    end if
  end do
  if (wq%nst == 0) return

  if (b%nstage <= 0) then
    call par_stop("list_wq: wq_stage_conc/wq_stage_series require water-level cell groups " &
                  //"in &list_bound_stage")
  end if
  allocate(wq%stgrp(1:wq%nst), source = 0)
  allocate(wq%stval(1:wq%nst), source = 0.0)
  allocate(wq%stser(1:wq%nst))
  m = 0
  do ist = 1, nwqsmax
    if (list%wq_stage_conc(ist) <= -9998.0 .and. list%wq_stage_series(1,1,ist) <= -9998.0) cycle
    m = m + 1
    if (ist > b%nstage) then
      call par_stop("list_wq: wq_stage_*("//itoa(ist)//") has no matching water-level cell group")
    end if
    wq%stgrp(m) = ist
    n = 0
    do k = 1, nwqvmax
      if (list%wq_stage_series(1,k,ist) <= -9998.0) exit
      n = n + 1
    end do
    if (n > 0 .and. list%wq_stage_conc(ist) > -9998.0) then
      call par_stop("list_wq: specify wq_stage_*("//itoa(ist)//") by either a constant " &
                    //"or a time series, not both")
    end if
    if (n > 0) then
      do k = 1, n
        if (list%wq_stage_series(2,k,ist) < 0.0) then
          call par_stop("list_wq: wq_stage_series("//itoa(ist)//") concentrations must be >= 0")
        end if
        if (wq%have_sat .and. list%wq_stage_series(2,k,ist) > wq%csat) then
          call par_stop("list_wq: wq_stage_series("//itoa(ist)//") must not exceed the solubility wq_csat")
        end if
        if (k > 1) then
          if (list%wq_stage_series(1,k,ist) <= list%wq_stage_series(1,k-1,ist)) then
            call par_stop("list_wq: wq_stage_series("//itoa(ist)//") must have monotonically " &
                          //"increasing times (elapsed days)")
          end if
        end if
      end do
      allocate(wq%stser(m)%ser(1:2, 1:n))
      wq%stser(m)%ser(1,1:n) = list%wq_stage_series(1,1:n,ist) * secday
      wq%stser(m)%ser(2,1:n) = list%wq_stage_series(2,1:n,ist)
      wq%stser(m)%nser = n
    else
      if (list%wq_stage_conc(ist) < 0.0) then
        call par_stop("list_wq: wq_stage_conc("//itoa(ist)//") must be >= 0")
      end if
      if (wq%have_sat .and. list%wq_stage_conc(ist) > wq%csat) then
        call par_stop("list_wq: wq_stage_conc("//itoa(ist)//") must not exceed the solubility wq_csat")
      end if
      wq%stval(m) = list%wq_stage_conc(ist)
    end if
  end do
end subroutine


!----------------------------------------------------------------------
! 水位規定セル群の境界濃度を時刻 t の値にする(mg/L = g/m3。全ランクが同じ値を
! 冗長に計算する = t の純関数。§30.9)
!----------------------------------------------------------------------
subroutine update_stage_conc(wq, b, t)
  type(t_wq), intent(in) :: wq
  type(t_boundary), intent(inout) :: b
  real, intent(in) :: t
  integer :: m
  do m = 1, wq%nst
    if (wq%stser(m)%nser > 0) then
      b%stage(wq%stgrp(m))%cq = interp_series(wq%stser(m)%ser, wq%stser(m)%nser, t)
    else
      b%stage(wq%stgrp(m))%cq = wq%stval(m)
    end if
  end do
end subroutine


!----------------------------------------------------------------------
! 分布面源の読み込み(原単位 kg/ha/day のセル別分布 × 倍率。
! rank0 読み+帯 scatter。負値はエラー。海セルを除く全有効セルへ一定率で投入。§30・§187.2。
! f_wq_map=1 のときは蓄積プールへのレートとして使われる(setup_pool))
!----------------------------------------------------------------------
subroutine setup_map_source(wq, p, g, list)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_wq), intent(in) :: list

  if (list%wq_map_factor < 0.0) call par_stop("list_wq: wq_map_factor must be >= 0")
  allocate(wq%rmap(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh))
  ! kg/ha/day -> g/s/m2 に倍率込みで換算(rank0 で乗じてから配布)
  call read_map_scatter(p, g, list%fn_wq_map, "fn_wq_map", &
                        unit2gsm2 * list%wq_map_factor, wq%rmap)
end subroutine


!----------------------------------------------------------------------
! 分布ファイルの rank0 読み+倍率+帯 scatter(共通ヘルパ)。
! 使用セルの負値はエラー(0 は「なし」として許す)
!----------------------------------------------------------------------
subroutine read_map_scatter(p, g, fn, label, factor, a)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: fn, label
  real, intent(in) :: factor
  real, intent(inout) :: a(dcp%ish:, dcp%jsh:)
  real, allocatable :: wk(:,:)
  real :: dum(1,1)
  character(:), allocatable :: fname
  character(len=1024) :: msg
  logical :: found
  integer :: i, j

  fname = trim(p%dir_data)//"/"//trim(fn)
  inquire(file=fname, exist=found)
  if (.not. found) call par_stop("list_wq: "//label//" not found: "//fname)

  if (is_root) then
    allocate(wk(1:g%nx, 1:g%ny))
    call par_info(" reading "//fname)
    call fileio_read_matrix(fname, g%nx, g%ny, wk, p%f_input_mode)
    do j = 1, g%ny
      do i = 1, g%nx
        if (g%x(i,j) <= 0) cycle
        if (wk(i,j) < 0.0) then
          write(msg,'(a,2i7,es12.4)') "list_wq: "//label//" has a negative value at cell", &
                                      i, j, wk(i,j)
          call par_abort(trim(msg))
        end if
      end do
    end do
    wk(:,:) = wk(:,:) * factor
    call par_scatter_cell(wk, a)
  else
    call par_scatter_cell(dum, a)
  end if
end subroutine


!----------------------------------------------------------------------
! 表面蓄積プール+洗い出し(buildup-washoff)の解釈(§30)
!   蓄積 dB/dt = r·(1 − B/Bmax)(Bmax 省略で線形 dB/dt = r)。
!   洗い出し率 λ = kr·P + kf·max(τ/τc − 1, 0)(m_geomorph_wash と同型。
!   kr は SWMM 指数型洗い出し c1[1/mm]×1000 と互換)。
!   wq_pool_frac を与えると、プールを成分に分ける(§206)。どの成分も独立したプールとして、
!   蓄積レート・蓄積上限・初期プールを割合の分だけ受け取り、自分の係数で洗い出される。
!   プール本体 s%bp(成分 2 以降は s%bpx)はここで確保する(restore より前に呼ぶこと)
!----------------------------------------------------------------------
subroutine setup_pool(wq, p, g, s, list)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_list_wq), intent(in) :: list
  logical :: have_bd0
  integer :: k

  ! --- 蓄積レート(一様値か分布の排他) ---
  if (list%f_wq_map < 0 .or. list%f_wq_map > 1) then
    call par_stop("list_wq: f_wq_map must be 0(direct input) or 1(buildup rate)")
  end if
  if (list%f_wq_map == 1 .and. len_trim(list%fn_wq_map) == 0) then
    call par_stop("list_wq: f_wq_map=1 requires fn_wq_map")
  end if
  wq%map_to_pool = (list%f_wq_map == 1)
  if (list%wq_bd_rate > -9998.0) then
    if (wq%map_to_pool) then
      call par_stop("list_wq: specify the buildup rate by either wq_bd_rate (uniform) " &
                    //"or fn_wq_map (f_wq_map=1), not both")
    end if
    if (list%wq_bd_rate < 0.0) call par_stop("list_wq: wq_bd_rate must be >= 0")
    wq%bdrate = list%wq_bd_rate * unit2gsm2
  end if
  wq%have_bd = wq%map_to_pool .or. wq%bdrate > 0.0

  ! --- 蓄積上限(飽和指数形。レートと併用のみ意味を持つ) ---
  if (list%wq_bd_max > -9998.0) then
    if (list%wq_bd_max <= 0.0) call par_stop("list_wq: wq_bd_max must be > 0")
    if (.not. wq%have_bd) then
      call par_stop("list_wq: wq_bd_max requires a buildup rate (wq_bd_rate " &
                    //"or f_wq_map=1)")
    end if
    wq%bmax = list%wq_bd_max * kgha2gm2
  end if

  ! --- 成分の割合と洗い出し係数 ---
  call setup_pool_frac(wq, list)
  call wash_coef("wq_wash_kr", list%wq_wash_kr, wq%ncp, wq%wkr)
  call wash_coef("wq_wash_kf", list%wq_wash_kf, wq%ncp, wq%wkf)
  wq%have_shear = any(wq%wkf > 0.0)
  if (wq%have_shear) then
    if (list%wq_wash_tauc <= -9998.0) then
      call par_stop("list_wq: wq_wash_kf requires wq_wash_tauc (N/m2)")
    end if
    if (list%wq_wash_tauc <= 0.0) call par_stop("list_wq: wq_wash_tauc must be > 0")
    wq%wtauc = list%wq_wash_tauc
  end if
  wq%have_wash = any(wq%wkr > 0.0) .or. wq%have_shear
  if (wq%ncp > 1 .and. .not. wq%have_wash) then
    call par_stop("list_wq: wq_pool_frac requires a washoff coefficient (wq_wash_kr or wq_wash_kf)")
  end if

  ! --- 沈降の行き先 ---
  if (list%f_wq_settle < 0 .or. list%f_wq_settle > 1) then
    call par_stop("list_wq: f_wq_settle must be 0(lost to the bed) or 1(to the pool)")
  end if
  wq%f_settle = list%f_wq_settle
  if (wq%f_settle == 1 .and. wq%vs <= 0.0 .and. wq%kdsi <= 0.0) then
    call par_stop("list_wq: f_wq_settle=1 requires settling, one of wq_vs or wq_kd")
  end if

  ! --- 初期プール(一様か分布の排他) ---
  have_bd0 = list%wq_bd0 > -9998.0 .or. len_trim(list%fn_wq_bd0) > 0
  if (list%wq_bd0 > -9998.0 .and. len_trim(list%fn_wq_bd0) > 0) then
    call par_stop("list_wq: specify the initial pool by either wq_bd0 (uniform) " &
                  //"or fn_wq_bd0 (map), not both")
  end if
  if (list%wq_bd0 > -9998.0 .and. list%wq_bd0 < 0.0) then
    call par_stop("list_wq: wq_bd0 must be >= 0")
  end if

  ! --- プールの有効判定と確保 ---
  wq%have_pool = wq%have_bd .or. have_bd0 .or. wq%f_settle == 1 .or. wq%have_sat
  if (wq%have_wash .and. .not. wq%have_pool) then
    call par_stop("list_wq: washoff (wq_wash_*) requires a pool supply, one of " &
                  //"a buildup rate, an initial pool or f_wq_settle=1")
  end if
  if (.not. wq%have_pool) return

  allocate(s%bp(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (list%wq_bd0 > 0.0) then
    s%bp(:,:) = list%wq_bd0 * kgha2gm2
  else if (len_trim(list%fn_wq_bd0) > 0) then
    call read_map_scatter(p, g, list%fn_wq_bd0, "fn_wq_bd0", kgha2gm2, s%bp)
  end if
  ! 海セルにはプールを置かない(蓄積・洗い出しとも sw 除外と整合。
  ! ゾーン2 = sw は全域が使える)
  block
    integer :: i2, j2
    do j2 = dcp%jsh, dcp%jeh
      do i2 = 1, g%nx
        if (g%sw(i2,j2) > 0) s%bp(i2,j2) = 0.0
      end do
    end do
  end block

  ! --- 初期プールを成分に分ける ---
  if (wq%ncp > 1) then
    allocate(s%bpx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh, 2:wq%ncp))
    do k = 2, wq%ncp
      s%bpx(:,:,k) = s%bp(:,:) * wq%frac(k)
    end do
    s%bp(:,:) = s%bp(:,:) * wq%frac(1)
  end if
end subroutine


!----------------------------------------------------------------------
! プールの成分の割合 wq_pool_frac の解釈(省略 = 1 成分。§206)
!   値は成分 1 から詰めて書き、どれも正で、合計が 1(1e-5 までのずれは、合計で割って 1 にする)。
!   析出物(wq_csat)とは併用しない(溶け戻る物質がどの成分のものかを決められない)
!----------------------------------------------------------------------
subroutine setup_pool_frac(wq, list)
  type(t_wq), intent(inout) :: wq
  type(t_list_wq), intent(in) :: list
  integer :: n
  real :: total

  if (all(list%wq_pool_frac <= -9998.0)) return
  n = count(list%wq_pool_frac > -9998.0)
  if (any(list%wq_pool_frac(1:n) <= 0.0)) then
    call par_stop("list_wq: wq_pool_frac must be > 0 and given from component 1 without gaps")
  end if
  total = sum(list%wq_pool_frac(1:n))
  if (abs(total - 1.0) > 1.0e-5) then
    call par_stop("list_wq: the sum of wq_pool_frac must be 1")
  end if
  if (n > 1 .and. wq%have_sat) then
    call par_stop("list_wq: wq_pool_frac cannot be combined with wq_csat (the component of the " &
                  //"dissolving precipitate is not defined)")
  end if
  wq%ncp = n
  wq%frac(1:n) = list%wq_pool_frac(1:n) / total
end subroutine


!----------------------------------------------------------------------
! 洗い出し係数(wq_wash_kr・wq_wash_kf)の解釈。書くときは、プールの成分と同じ数だけ書く
! (0 = その項では洗い出されない)。書かなければ全成分 0
!----------------------------------------------------------------------
subroutine wash_coef(name, val, ncp, coef)
  character(len=*), intent(in) :: name
  real, intent(in) :: val(1:)
  integer, intent(in) :: ncp
  real, intent(inout) :: coef(1:)

  if (all(val <= -9998.0)) return
  if (any(val(1:ncp) <= -9998.0) .or. any(val(ncp+1:) > -9998.0)) then
    call par_stop("list_wq: "//name//" needs one value for each component of the surface pool " &
                  //"(wq_pool_frac gives "//itoa(ncp)//")")
  end if
  if (any(val(1:ncp) < 0.0)) call par_stop("list_wq: "//name//" must be >= 0")
  coef(1:ncp) = val(1:ncp)
end subroutine


!----------------------------------------------------------------------
! 降雨中濃度の解釈(一定 wq_rain_conc か時系列 wq_rain_series の排他。
! 未指定なら無効。時系列は 経過日 -> 秒)
!----------------------------------------------------------------------
subroutine setup_rain_conc(wq, list)
  type(t_wq), intent(inout) :: wq
  type(t_list_wq), intent(in) :: list
  integer :: n, k

  n = 0
  do k = 1, size(list%wq_rain_series, 2)
    if (list%wq_rain_series(1,k) <= -9998.0) exit
    n = n + 1
  end do
  if (n == 0 .and. list%wq_rain_conc <= -9998.0) return    ! 未指定 = 無効
  if (n > 0 .and. list%wq_rain_conc > -9998.0) then
    call par_stop("list_wq: specify the concentration in precipitation by either " &
                  //"wq_rain_conc (constant) or wq_rain_series, not both")
  end if
  if (n > 0) then
    do k = 2, n
      if (list%wq_rain_series(1,k) <= list%wq_rain_series(1,k-1)) then
        call par_stop("list_wq: wq_rain_series must have monotonically increasing " &
                      //"times (elapsed days)")
      end if
    end do
    ! 濃度は一定値と同じく 0 以上(§187.3)
    do k = 1, n
      if (list%wq_rain_series(2,k) < 0.0) call par_stop("list_wq: wq_rain_series concentrations must be >= 0")
    end do
    allocate(wq%rain%ser(1:2, 1:n))
    wq%rain%ser(1,1:n) = list%wq_rain_series(1,1:n) * secday
    wq%rain%ser(2,1:n) = list%wq_rain_series(2,1:n)
    wq%rain%nser = n
  else
    if (list%wq_rain_conc < 0.0) call par_stop("list_wq: wq_rain_conc must be >= 0")
    wq%rain%q0 = list%wq_rain_conc
  end if
  wq%have_rain = .true.
end subroutine


!----------------------------------------------------------------------
! ダム捕捉台帳の構築(全ダムの捕捉帯セル。自帯分のみ)
!----------------------------------------------------------------------
subroutine setup_dams(wq, g, b)
  type(t_wq), intent(inout) :: wq
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  integer :: ist, nd, n, k, j
  if (g%nx < 0) continue  ! 引数未使用の警告を抑制

  nd = 0
  if (allocated(b%struct)) then
    do ist = 1, size(b%struct)
      if (b%struct(ist)%kind == e_struct_dam) nd = nd + 1
    end do
  end if
  wq%ndam = nd
  if (nd == 0) return

  allocate(wq%dam(1:nd))
  nd = 0
  do ist = 1, size(b%struct)
    if (b%struct(ist)%kind /= e_struct_dam) cycle
    nd = nd + 1
    wq%dam(nd)%ist = ist
    n = 0
    do k = 1, b%struct(ist)%ncin
      j = b%struct(ist)%cin(2,k)
      if (j >= dcp%js .and. j <= dcp%je) n = n + 1
    end do
    wq%dam(nd)%nc = n
    allocate(wq%dam(nd)%cells(1:2, 1:max(n,1)), source = 0)
    n = 0
    do k = 1, b%struct(ist)%ncin
      j = b%struct(ist)%cin(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      n = n + 1
      wq%dam(nd)%cells(1,n) = b%struct(ist)%cin(1,k)
      wq%dam(nd)%cells(2,n) = j
    end do
    ! --- 完全混合プールと放流同伴のための追加情報(§30.7)---
    wq%dam(nd)%dmode = b%struct(ist)%dmode
    ! 参照先湖沼(lref = struct 通し番号)を wq%dam のインデックスへ
    ! (参照先は小さい番号の湖沼 = 構築済みのエントリにある)
    if (b%struct(ist)%lref > 0) then
      do k = 1, nd - 1
        if (wq%dam(k)%ist == b%struct(ist)%lref) wq%dam(nd)%lref = k
      end do
      if (wq%dam(nd)%lref == 0) then
        call par_stop("wq: dam pool setup failed to resolve the referenced lake")
      end if
    end if
    wq%dam(nd)%pooled = (wq%dam(nd)%dmode > 0 .and. wq%dam(nd)%lref == 0)
    ! 放流セルの帯内サブセット(質量は水と同じセル数等分で同伴する)
    wq%dam(nd)%ncout_all = b%struct(ist)%ncout
    n = 0
    do k = 1, b%struct(ist)%ncout
      j = b%struct(ist)%cout(2,k)
      if (j >= dcp%js .and. j <= dcp%je) n = n + 1
    end do
    wq%dam(nd)%ncout = n
    allocate(wq%dam(nd)%cout(1:2, 1:max(n,1)), source = 0)
    n = 0
    do k = 1, b%struct(ist)%ncout
      j = b%struct(ist)%cout(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      n = n + 1
      wq%dam(nd)%cout(1,n) = b%struct(ist)%cout(1,k)
      wq%dam(nd)%cout(2,n) = j
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 雨の物質の投入と浸透の同伴(毎ステップ。run_step が地下水の鉛直の段 m_gwflow_calc_vert と
! 側方の段 m_gwflow_calc_lat の間に呼ぶ。§30.13)
!   (3c) 降雨中濃度の投入 → (2) 浸透同伴 cq→cg(鉛直の段が記録した fxg を消費)の順。
!   雨の物質を雨水と同じく浸透より前に地表へ入れ、しみ込む水に雨の濃度を持たせる。
!   側方の段は、このステップにしみ込んだ水とその物質の両方を含む地下の貯留から
!   濃度を出す。無効時は no-op。冒頭の return 判定は全ランクで同一 = collective 安全
!----------------------------------------------------------------------
subroutine m_wq_infil(wq, p, g, s)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real(real64) :: acell

  if (.not. wq%enabled) return
  ! Kd 分配の前提の遅延検査(浸透同伴が溶存率を使う)
  call check_kd(wq, s)
  acell = real(g%dx, real64) * real(g%dy, real64)
  ! (3c) 降雨中濃度(湿性沈着)の投入
  call rain_input(wq, p, g, s, acell)
  ! (2) 浸透同伴 cq→cg
  call infil_transport(wq, p, g, s, acell)
end subroutine


!----------------------------------------------------------------------
! 水質過程を適用する(毎ステップ。run_step が swflow・gwflow の後に呼ぶ。雨の物質の投入と鉛直の
! 浸透の同伴は、その前に m_wq_infil が済ませている)
!   順序: (0) 系外との出入りの記録場 cqx を台帳へ (1) 境界の濃度の表の更新(次ステップが読む)
!         (2) 浸透同伴の残り(fxg。地下水の側方の段の補充の分。析出物の溶解を含む) (2a) 湧出還元 cg→cq(fxs。W3)
!         (2r) ため池の吸収 cq→crs (2p)(2q) 水田の減水深・田面に落ちた粒子態 (2b) 管路との交換
!         (3)〜(3b) 点源・面源・分布面源の投入(降雨の (3c) は m_wq_infil) (3d)(3e) 蓄積と洗い出し
!         (4) ダム・湖沼の捕捉 (4b) ダムの放流 (5) 減衰と沈降 (6) 析出と溶解
!         導出濃度 cqc の更新は m_wq_derive(run_step が別に呼ぶ)
!   無効時は no-op。冒頭の return 判定は全ランクで同一 = collective 安全
!----------------------------------------------------------------------
subroutine m_wq_calc(wq, p, g, b, s, gwc, it)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(inout) :: b
  type(t_state), intent(inout) :: s
  type(t_gwcond), intent(in) :: gwc    ! 管路層の状態(wq_gwc_conc の有効性検査。m_gwflow が所有)
  integer, intent(in) :: it
  integer :: i, j, k, m, nd, lk
  real :: w, dw, rate, fx, fp, a1
  real :: vb, cap                      ! 析出と溶解(wq_csat。§145)
  real(real64) :: acell, w8, m8
  real(real64) :: drow(dcp%js:dcp%je)
  real(real64) :: vout(wq%ndam), vrun(wq%ndam)

  if (it < 0) continue  ! 引数未使用の警告を抑制
  if (.not. wq%enabled) return

  ! Kd 分配の前提の遅延検査(check_kd)
  call check_kd(wq, s)

  acell = real(g%dx, real64) * real(g%dy, real64)

  ! (0) 系外との出入り(このステップの輸送で swflow_enc が s%cqx に記録した
  !     行部分和 g)を台帳へ移しゼロ戻し(fxg と同型の契約。§30.9)。列 6 は
  !     取水で系外へ持ち出した量(boundary_h と m_gwflow_pump。§30.10)
  if (allocated(s%cqx)) then
    do j = dcp%js, dcp%je
      wq%vrow(j,16:21) = wq%vrow(j,16:21) + s%cqx(j,1:6)
      wq%vrow(j,25) = wq%vrow(j,25) + s%cqx(j,7)
    end do
    s%cqx(:,:) = 0.0_real64
  end if

  ! (1) 境界の濃度: 区間流入の濃度の表(次ステップの advect_scalar が読む)と
  !     水位規定セルの境界濃度(次ステップの swflow_enc の置き直しが読む。§30.9)
  call update_bound_conc(wq, g, b, s%t)

  ! (2) 浸透同伴の残り: 鉛直の段の浸透は m_wq_infil が側方の段の前に同伴させた。ここでは
  !     側方の段の補充(湛水の下で満ちていたセルが側方流で欠けた分を、同じステップに湛水から
  !     補う。Green-Ampt のとき。§198.7)が記録した fxg を、同じステップのうちに同伴させる
  if (s%gw_refill) call infil_transport(wq, p, g, s, acell)

  ! (2a) 湧出還元(W3): gwflow_lateral の飽和湧出に同伴して地下プールを
  !      抜けた質量(s%fxs。幾何面積基底)を、水と同じセルの地表 cq へ
  !      還元する(cq 基底へ換算)。fxg と同型の「lateral が記録し
  !      本モジュールが消費してゼロ戻し」の契約。側方無効時は恒久 0
  if (allocated(s%fxs)) then
    !$omp parallel do schedule(static) private(i, j, fx) &
    !$omp   default(none) shared(dcp, g, s, wq, acell)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        fx = s%fxs(i,j)
        if (fx <= 0.0) cycle
        s%fxs(i,j) = 0.0
        s%cq(i,j) = s%cq(i,j) + fx / gwfac_of(s, i, j)
        wq%vrow(j,13) = wq%vrow(j,13) + real(fx, real64) * acell
      end do
    end do
    !$omp end parallel do
  end if

  ! (2r) ため池吸収の同伴(§30.7): boundary_h が記録した吸収量 fxr に
  !      同率移動で質量を同伴し、セル別プール crs(幾何面積基底)へ移す。
  !      ため池は吸収のみ(満水後のあふれ水は吸収されない)。プールから出るのは
  !      減衰とため池から汲むポンプ(boundary_h)だけ。蒸発は hrs から純水だけが抜けるため
  !      質量残留 = 連携不要。fxg と同型の契約
  if (allocated(s%fxr)) then
    !$omp parallel do schedule(static) private(i, j, fx, w) &
    !$omp   default(none) shared(dcp, g, s, wq)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        fx = s%fxr(i,j)
        if (fx <= 0.0) cycle
        s%fxr(i,j) = 0.0
        if (s%cq(i,j) <= 0.0) cycle
        w = s%cq(i,j) * (fx / max(s%h(i,j) + fx, tiny(fx)))
        s%cq(i,j) = s%cq(i,j) - w
        s%crs(i,j) = s%crs(i,j) + w * gwfac_of(s, i, j)
        wq%vrow(j,15) = wq%vrow(j,15) + mass_of(g, s, i, j, w)
      end do
    end do
    !$omp end parallel do
  end if

  ! (2p) 水田の減水深の持ち出し(§127.10): m_paddy が減水深に同伴させて系外へ出した物質 fmpd
  !      (セル面積基底)を台帳に積んでゼロに戻す(fxr と同じ契約)
  if (allocated(s%fmpd)) then
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, wq, acell)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (s%fmpd(i,j) == 0.0) cycle
        wq%vrow(j,22) = wq%vrow(j,22) + real(s%fmpd(i,j), real64) * acell
        s%fmpd(i,j) = 0.0
      end do
    end do
    !$omp end parallel do
  end if

  ! (2q) 双方向の水田のタンクへ入る水の粒子態(§127.19): m_paddy が浮遊砂と一緒に田面へ落とした物質 fspd(セル面積
  !      基底)を台帳の沈降 settle に積んでゼロに戻す(田面の土に残る。タンクの沈降 wq_vs と同じく表面蓄積プールには
  !      入れない)
  if (allocated(s%fspd)) then
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, g, s, wq, acell)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (s%fspd(i,j) == 0.0) cycle
        wq%vrow(j,6) = wq%vrow(j,6) + real(s%fspd(i,j), real64) * acell
        s%fspd(i,j) = 0.0
      end do
    end do
    !$omp end parallel do
  end if

  ! (2b) 管路連続体層との交換同伴(供給側固定濃度近似。fxci/fxco は
  !      conduit が記録 = fxg と同じ契約。消費後ゼロ戻し)
  if (wq%gwc_conc >= 0.0) then
    if (.not. wq%gwc_checked) then
      ! f_gwconduit の有効性の遅延検査(wq init は gwflow init より先の
      ! ため。状態フラグは全ランク同一 = par_stop も同時)
      if (.not. gwflow_conduit_ready(gwc)) then
        call par_stop("list_wq: wq_gwc_conc requires f_gwconduit=1 (conduit layer)")
      end if
      wq%gwc_checked = .true.
    end if
    ! 噴出・陸側吐口 = 下水固定濃度の源(fxco は h と同基底の柱状水量)
    if (allocated(s%fxco)) then
      !$omp parallel do schedule(static) private(i, j, fx, w) &
      !$omp   default(none) shared(dcp, g, s, wq)
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0) cycle
          fx = s%fxco(i,j)
          if (fx <= 0.0) cycle
          s%fxco(i,j) = 0.0
          w = fx * wq%gwc_conc                       ! (m)×(g/m3) = g/m2 柱状
          s%cq(i,j) = s%cq(i,j) + w
          wq%vrow(j,11) = wq%vrow(j,11) + mass_of(g, s, i, j, w)
        end do
      end do
      !$omp end parallel do
    end if
    ! 枡流入 = 濃度同伴で管路台帳へ(浸透同伴と同じ同率移動)
    if (wq%f_gwc_in == 1 .and. allocated(s%fxci)) then
      !$omp parallel do schedule(static) private(i, j, fx, w) &
      !$omp   default(none) shared(dcp, g, s, wq)
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0) cycle
          fx = s%fxci(i,j)
          if (fx <= 0.0) cycle
          s%fxci(i,j) = 0.0
          if (s%cq(i,j) <= 0.0) cycle
          ! 断面形 σ のセルの fx は体積(矩形換算水深)なので、水深も vh で(§26.2)
          if (sect_cell(s, i, j)) then
            w = s%cq(i,j) * (fx / max(sect_vh(s, i, j, s%h(i,j)) + fx, tiny(fx)))
          else
            w = s%cq(i,j) * (fx / max(s%h(i,j) + fx, tiny(fx)))
          end if
          s%cq(i,j) = s%cq(i,j) - w
          wq%vrow(j,12) = wq%vrow(j,12) + mass_of(g, s, i, j, w)
        end do
      end do
      !$omp end parallel do
    end if
  end if

  ! (3) 発生源の投入(グループ負荷をセルへ配分し柱状量に加算)
  do k = 1, wq%npt
    if (wq%pt(k)%nser > 0) then
      rate = interp_series(wq%pt(k)%ser, wq%pt(k)%nser, s%t)   ! g/s(グループ合計)
    else
      rate = wq%pt(k)%q0
    end if
    rate = rate / real(wq%pt(k)%ncall)                          ! g/s/セル(等分配)
    do m = 1, wq%pt(k)%nc
      i = wq%pt(k)%cells(1,m)
      j = wq%pt(k)%cells(2,m)
      w = rate * p%dt / real(mass_of(g, s, i, j, 1.0))             ! g -> 柱状量
      s%cq(i,j) = s%cq(i,j) + w
      wq%vrow(j,1) = wq%vrow(j,1) + real(rate, real64) * real(p%dt, real64)
    end do
  end do
  do k = 1, wq%nar
    if (wq%ar(k)%nser > 0) then
      rate = interp_series(wq%ar(k)%ser, wq%ar(k)%nser, s%t)    ! kg/ha/day
    else
      rate = wq%ar(k)%q0
    end if
    rate = rate * unit2gsm2                                     ! g/s/m2(地理的面積あたり)
    do m = 1, wq%ar(k)%nc
      i = wq%ar(k)%cells(1,m)
      j = wq%ar(k)%cells(2,m)
      ! セルの負荷 = 原単位×セル面積。柱状量へは実効面積で除す
      w = rate * real(acell) * p%dt / real(mass_of(g, s, i, j, 1.0))
      s%cq(i,j) = s%cq(i,j) + w
      wq%vrow(j,2) = wq%vrow(j,2) + real(rate, real64) * acell * real(p%dt, real64)
    end do
  end do

  ! (3b) 分布面源の投入(海セルを除く全有効セル。一定率の前計算配列。
  !      f_wq_map=1 のときは直接投入せず蓄積プールのレートとして使う)
  if (allocated(wq%rmap) .and. .not. wq%map_to_pool) then
    !$omp parallel do schedule(static) private(i, j, w) &
    !$omp   default(none) shared(dcp, g, wq, acell, p, s)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%sw(i,j) > 0) cycle          ! 海セルは質量を持たない(降雨・蓄積と同じ。§30.8・§187.2)
        if (g%x(i,j) <= 0) cycle
        if (wq%rmap(i,j) <= 0.0) cycle
        w = wq%rmap(i,j) * real(acell) * p%dt / real(mass_of(g, s, i, j, 1.0))
        s%cq(i,j) = s%cq(i,j) + w
        wq%vrow(j,7) = wq%vrow(j,7) + real(wq%rmap(i,j), real64) * acell * real(p%dt, real64)
      end do
    end do
    !$omp end parallel do
  end if

  ! (3c) 降雨中濃度(湿性沈着)の投入は m_wq_infil(浸透の同伴より前。§30.13)

  ! (3d) 蓄積(buildup): dB/dt = r·(1 − B/Bmax)。Bmax=0 は線形 dB/dt = r。
  !      指数厳密更新(無条件安定)。B が既に Bmax 以上のセルは蓄積しない
  !      (沈降還流などで上限超過したプールを蓄積式が削らない条件)。成分に分けた
  !      ときは、割合の分のレートと上限で成分ごとに解く(上限を超える成分がなければ、
  !      合計は分けないときの式になる。§206)
  if (wq%have_bd) then
    !$omp parallel do schedule(static) private(i, j, k, w, dw, rate) &
    !$omp   default(none) shared(dcp, g, wq, s, p, acell)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%sw(i,j) > 0) cycle
        if (g%x(i,j) <= 0) cycle
        if (wq%map_to_pool) then
          rate = wq%rmap(i,j)
        else
          rate = wq%bdrate
        end if
        if (rate <= 0.0) cycle
        w = buildup(s%bp(i,j), rate * wq%frac(1), wq%bmax * wq%frac(1), p%dt)
        s%bp(i,j) = s%bp(i,j) + w
        do k = 2, wq%ncp
          dw = buildup(s%bpx(i,j,k), rate * wq%frac(k), wq%bmax * wq%frac(k), p%dt)
          s%bpx(i,j,k) = s%bpx(i,j,k) + dw
          w = w + dw
        end do
        if (w <= 0.0) cycle
        wq%vrow(j,9) = wq%vrow(j,9) + real(w, real64) * acell
      end do
    end do
    !$omp end parallel do
  end if

  ! (3e) 洗い出し(washoff): λ = kr·P + kf·max(τ/τc − 1, 0)。
  !      P = 地表到達降雨強度(m/s)、τ = ρg·n²·vv²/h^(1/3)(マニング閉じ。
  !      m_geomorph_wash の面状侵食と同型)。湿潤セルのみ。
  !      移送 ΔB = B·(1 − e^(−λΔt))(指数厳密・質量保存厳密)。成分に分けたときは、
  !      係数 kr・kf だけを成分ごとに変え、洗い出した合計を 1 つの水柱に入れる(§206)
  if (wq%have_wash) then
    !$omp parallel do schedule(static) private(i, j, k, w, dw, fx, rate) &
    !$omp   default(none) shared(dcp, g, s, p, wq, acell)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%sw(i,j) > 0) cycle
        if (g%x(i,j) <= 0) cycle
        if (s%bp(i,j) <= 0.0 .and. wq%ncp == 1) cycle
        if (s%h(i,j) <= p%dd) cycle          ! 乾燥セルは輸送水がなく洗えない
        fx = 0.0                             ! せん断の項 max(τ/τc − 1, 0)
        if (wq%have_shear) then
          fx = max(s%h(i,j), p%dv)
          fx = rhow * p%gg * g%rn(i,j)**2 * s%vv(i,j)**2 / fx**(1.0/3.0)  ! τ (N/m2)
          fx = max(fx / wq%wtauc - 1.0, 0.0)
        end if
        rate = wq%wkr(1) * s%pre(i,j) + wq%wkf(1) * fx     ! 雨滴項+せん断項 (1/s)
        w = washoff(s%bp(i,j), rate, p%dt)                 ! g/m2(幾何面積基底)
        s%bp(i,j) = s%bp(i,j) - w
        do k = 2, wq%ncp
          rate = wq%wkr(k) * s%pre(i,j) + wq%wkf(k) * fx
          dw = washoff(s%bpx(i,j,k), rate, p%dt)
          s%bpx(i,j,k) = s%bpx(i,j,k) - dw
          w = w + dw
        end do
        if (w <= 0.0) cycle
        s%cq(i,j) = s%cq(i,j) + w * real(acell) / real(mass_of(g, s, i, j, 1.0))
        wq%vrow(j,10) = wq%vrow(j,10) + real(w, real64) * acell
      end do
    end do
    !$omp end parallel do
  end if

  ! (4) ダム・湖沼の捕捉同伴(§30.7): 水は毎ステップ全量吸収されるため
  !     質量も同伴し、貯留湖沼(dmode>0)は完全混合プール M へ移す
  !     (決定的総和 = M は全ランク同値に保たれる。collective の実行判定は
  !     namelist 由来で全ランク同一)。水位固定湖沼(dmode=0)は水と同じく
  !     系外扱い = 台帳計上のみ(従来どおり)
  do nd = 1, wq%ndam
    drow(:) = 0.0_real64
    do k = 1, wq%dam(nd)%nc
      i = wq%dam(nd)%cells(1,k)
      j = wq%dam(nd)%cells(2,k)
      if (s%cq(i,j) <= 0.0) cycle
      wq%vrow(j,4) = wq%vrow(j,4) + mass_of(g, s, i, j, s%cq(i,j))
      drow(j) = drow(j) + mass_of(g, s, i, j, s%cq(i,j))
      s%cq(i,j) = 0.0
    end do
    if (wq%dam(nd)%pooled) then
      call par_sum_rows(drow, w8)
      wq%dam(nd)%mass = wq%dam(nd)%mass + w8
    end if
  end do

  ! (4b) ダム放流の質量同伴(§30.7): この歩の放流量(診断量 dqout/dqsp は
  !      全ランク同値)に完全混合濃度 M/V を乗じ、放流セルへ水と同じ
  !      セル数等分で投入する。複数放流工(湖沼参照 lref)は struct 順の
  !      逐次比例縮小 = 水の引き落とし順の鏡写し。V は引き落とし後の
  !      貯水量 dv に全放流量を足し戻して復元する
  if (wq%ndam > 0) then
    vout(:) = 0.0_real64
    vrun(:) = 0.0_real64
    do nd = 1, wq%ndam
      lk = nd
      if (wq%dam(nd)%lref > 0) lk = wq%dam(nd)%lref
      if (.not. wq%dam(lk)%pooled) cycle
      if (wq%dam(nd)%lref > 0) then
        ! 参照放流工はルール分のみ(スピルは主放流が処理)
        vout(nd) = real(b%struct(wq%dam(nd)%ist)%dqout, real64) * real(p%dt, real64)
      else
        vout(nd) = (real(b%struct(wq%dam(nd)%ist)%dqout, real64) &
                    + real(b%struct(wq%dam(nd)%ist)%dqsp, real64)) * real(p%dt, real64)
      end if
      vrun(lk) = vrun(lk) + vout(nd)
    end do
    do nd = 1, wq%ndam
      if (wq%dam(nd)%pooled) then
        vrun(nd) = vrun(nd) + real(b%struct(wq%dam(nd)%ist)%dv, real64)
      end if
    end do
    do nd = 1, wq%ndam
      if (vout(nd) <= 0.0_real64) cycle
      if (wq%dam(nd)%ncout_all <= 0) cycle
      lk = nd
      if (wq%dam(nd)%lref > 0) lk = wq%dam(nd)%lref
      if (vrun(lk) <= 0.0_real64) cycle
      if (wq%dam(lk)%mass <= 0.0_real64) then
        vrun(lk) = vrun(lk) - vout(nd)
        cycle
      end if
      m8 = wq%dam(lk)%mass * min(vout(nd) / vrun(lk), 1.0_real64)
      wq%dam(lk)%mass = wq%dam(lk)%mass - m8
      vrun(lk) = vrun(lk) - vout(nd)
      ! 放流セルへ等分(自帯分のみ。点源と同じ換算で柱状量へ)
      m8 = m8 / real(wq%dam(nd)%ncout_all, real64)
      do k = 1, wq%dam(nd)%ncout
        i = wq%dam(nd)%cout(1,k)
        j = wq%dam(nd)%cout(2,k)
        s%cq(i,j) = s%cq(i,j) + real(m8 / mass_of(g, s, i, j, 1.0))
        wq%vrow(j,14) = wq%vrow(j,14) + m8
      end do
    end do
  end if

  ! (5) 一次減衰(地表 cq・地下 cg・プール bp・ため池 crs・水田のタンク・ダムの M。c·exp(-kΔt)。W2)
  !     と沈降(地表のみ。W2/K1)。沈降は wq_vs(単相の線形近似
  !     c·(1 - vs·Δt/vh)、下限 0)か wq_kd(粒子態 fp = 1 − fd のみが
  !     浮遊砂の沈降速度 wf で沈む。§30.6)の排他
  if (wq%fdec < 1.0 .or. wq%vs > 0.0 .or. wq%kdsi > 0.0) then
    !$omp parallel do schedule(static) private(i, j, k, w, dw, fx, fp) &
    !$omp   default(none) shared(dcp, g, wq, s, acell, p)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle          ! 海セルは質量を持たない(§30.8)
        if (wq%fdec < 1.0) then
          if (s%cq(i,j) > 0.0) then
            w = s%cq(i,j) * (1.0 - wq%fdec)
            s%cq(i,j) = s%cq(i,j) - w
            wq%vrow(j,5) = wq%vrow(j,5) + mass_of(g, s, i, j, w)
          end if
          if (allocated(s%cg)) then
            if (s%cg(i,j) > 0.0) then
              w = s%cg(i,j) * (1.0 - wq%fdec)
              s%cg(i,j) = s%cg(i,j) - w
              ! cg は幾何面積基底(質量 = w×A。W3)
              wq%vrow(j,5) = wq%vrow(j,5) + real(w, real64) * acell
            end if
          end if
          if (wq%have_pool) then
            if (s%bp(i,j) > 0.0) then
              w = s%bp(i,j) * (1.0 - wq%fdec)
              s%bp(i,j) = s%bp(i,j) - w
              wq%vrow(j,5) = wq%vrow(j,5) + real(w, real64) * acell
            end if
            do k = 2, wq%ncp                  ! 成分 2 以降も同じ割合で減る(§206)
              w = s%bpx(i,j,k) * (1.0 - wq%fdec)
              s%bpx(i,j,k) = s%bpx(i,j,k) - w
              wq%vrow(j,5) = wq%vrow(j,5) + real(w, real64) * acell
            end do
          end if
          if (wq%have_rs) then
            if (s%crs(i,j) > 0.0) then
              w = s%crs(i,j) * (1.0 - wq%fdec)
              s%crs(i,j) = s%crs(i,j) - w
              ! crs は幾何面積基底(質量 = w×A。§30.7)
              wq%vrow(j,5) = wq%vrow(j,5) + real(w, real64) * acell
            end if
          end if
          ! 水田貯留のタンクのプール(セル面積基底。§127.10)
          if (allocated(s%cpn)) then
            if (s%cpn(i,j) > 0.0) then
              w = s%cpn(i,j) * (1.0 - wq%fdec)
              s%cpn(i,j) = s%cpn(i,j) - w
              wq%vrow(j,5) = wq%vrow(j,5) + real(w, real64) * acell
            end if
          end if
          if (allocated(s%cpd)) then
            if (s%cpd(i,j) > 0.0) then
              w = s%cpd(i,j) * (1.0 - wq%fdec)
              s%cpd(i,j) = s%cpd(i,j) - w
              wq%vrow(j,5) = wq%vrow(j,5) + real(w, real64) * acell
            end if
          end if
        end if
        ! 水田貯留のタンクのプールの沈降(wq_vs だけ。湛水深で割る。沈んだ物質は田面に残り、台帳の
        ! settle に数える。wq_kd の二相分配はタンクの中では扱わない。§127.10)
        if (wq%vs > 0.0 .and. wq%kdsi <= 0.0) then
          if (allocated(s%cpn)) then
            if (s%cpn(i,j) > 0.0 .and. s%hpn(i,j) > p%dd) then
              w = s%cpn(i,j) * min(wq%vs * p%dt / s%hpn(i,j), 1.0)
              s%cpn(i,j) = s%cpn(i,j) - w
              wq%vrow(j,6) = wq%vrow(j,6) + real(w, real64) * acell
            end if
          end if
          if (allocated(s%cpd)) then
            if (s%cpd(i,j) > 0.0 .and. s%hpd(i,j) > p%dd) then
              w = s%cpd(i,j) * min(wq%vs * p%dt / s%hpd(i,j), 1.0)
              s%cpd(i,j) = s%cpd(i,j) - w
              wq%vrow(j,6) = wq%vrow(j,6) + real(w, real64) * acell
            end if
          end if
        end if
        if ((wq%vs > 0.0 .or. wq%kdsi > 0.0) .and. s%cq(i,j) > 0.0) then
          fx = swflow_vh(i, j, s%h(i,j))
          if (fx > p%dd) then
            if (wq%kdsi > 0.0) then
              ! K1: 粒子態 fp = 1 − 1/(1 + Kd·ρs·hs/vh) のみが浮遊砂の
              ! 沈降速度 wf で沈む(浮遊砂なしのセルは沈降なし)
              fp = 0.0
              if (s%hs(i,j) > 0.0) then
                fp = 1.0 - 1.0 / (1.0 + wq%kdsi * wq%rhos * s%hs(i,j) / fx)
              end if
              w = s%cq(i,j) * fp * min(s%sed_wf * p%dt / fx, 1.0)
            else
              w = s%cq(i,j) * min(wq%vs * p%dt / fx, 1.0)
            end if
            if (w > 0.0) then
              s%cq(i,j) = s%cq(i,j) - w
              ! 行き先: 消失(河床外)かプール(再懸濁サイクル。f_wq_settle=1)。
              ! 台帳 settle は行き先によらず沈降量を数える(閉合の解釈は §30)。
              ! 水柱の物質は成分を区別しないので、プールの割合で分けて戻す(独自の簡略化。§206)
              if (wq%f_settle == 1) then
                dw = real(mass_of(g, s, i, j, w)) / real(acell)
                s%bp(i,j) = s%bp(i,j) + dw * wq%frac(1)
                do k = 2, wq%ncp
                  s%bpx(i,j,k) = s%bpx(i,j,k) + dw * wq%frac(k)
                end do
              end if
              wq%vrow(j,6) = wq%vrow(j,6) + mass_of(g, s, i, j, w)
            end if
          end if
        end if
      end do
    end do
    !$omp end parallel do
    ! ダムプールの減衰(M は全ランク同値。台帳は行部分和に載せると
    ! ランク数倍に数えてしまうため wq%dam_decay に別置し、rank0 が
    ! 出力時に decay_g へ加算する。§30.7)
    if (wq%fdec < 1.0) then
      do nd = 1, wq%ndam
        if (.not. wq%dam(nd)%pooled) cycle
        if (wq%dam(nd)%mass <= 0.0_real64) cycle
        w8 = wq%dam(nd)%mass * real(1.0 - wq%fdec, real64)
        wq%dam(nd)%mass = wq%dam(nd)%mass - w8
        wq%dam_decay = wq%dam_decay + w8
      end do
    end if
  end if

  ! (6) 析出と溶解(wq_csat。§145)。析出物は表面蓄積プール bp(幾何面積基底)に置く。
  !     - 水のあるセル(矩形換算水深 vh > dd): 溶解度を超えた分 cq − Csat·vh をプールへ(析出)。
  !       未飽和でプールがあれば溶かす: 物質移動係数 k の一次の溶解 dC/dt = (k/vh)(Csat − C) を
  !       ステップの中で厳密に解いた (Csat·vh − cq)(1 − exp(−k·Δt/vh))。wq_kdis 未指定なら
  !       飽和まで瞬時に。上限はプールの在庫
  !     - 干上がったセル(vh <= dd): 水柱に残る物質をすべてプールへ(析出)
  !     蒸発散はこの後(evap_calc)に働くので、出力の濃度は溶解度を 1 ステップの蒸発の分だけ
  !     超えうる。台帳は析出 = 23 列、溶解 = 24 列(wq.csv の precip_g・dissol_g)
  if (wq%have_sat) then
    !$omp parallel do schedule(static) private(i, j, w, vb, cap, a1) &
    !$omp   default(none) shared(dcp, g, s, p, wq)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        vb = swflow_vh(i, j, s%h(i,j))
        a1 = gwfac_of(s, i, j)                       ! 柱状量(gv × wfrac 基底)→ 幾何面積基底
        if (vb > p%dd) then
          cap = wq%csat * vb                         ! 飽和の柱状量 (g/m2)
          if (s%cq(i,j) > cap) then
            w = s%cq(i,j) - cap
            s%cq(i,j) = cap
            s%bp(i,j) = s%bp(i,j) + w * a1
            wq%vrow(j,23) = wq%vrow(j,23) + mass_of(g, s, i, j, w)
          else if (s%bp(i,j) > 0.0) then
            w = cap - max(s%cq(i,j), 0.0)
            if (wq%kdis >= 0.0) w = w * (1.0 - exp(-wq%kdis * p%dt / vb))
            w = min(w, s%bp(i,j) / a1)
            if (w > 0.0) then
              s%cq(i,j) = s%cq(i,j) + w
              s%bp(i,j) = max(s%bp(i,j) - w * a1, 0.0)
              wq%vrow(j,24) = wq%vrow(j,24) + mass_of(g, s, i, j, w)
            end if
          end if
        else if (s%cq(i,j) > 0.0) then
          w = s%cq(i,j)
          s%cq(i,j) = 0.0
          s%bp(i,j) = s%bp(i,j) + w * a1
          wq%vrow(j,23) = wq%vrow(j,23) + mass_of(g, s, i, j, w)
        end if
      end do
    end do
    !$omp end parallel do
  end if

end subroutine


!----------------------------------------------------------------------
! 1 ステップの蓄積の量 (g/m2)。b = 今のプール、r = 蓄積レート (g/s/m2)、
! bmax = 蓄積上限(0 = 上限なし)。dB/dt = r·(1 − B/Bmax) の厳密解
!----------------------------------------------------------------------
pure real function buildup(b, r, bmax, dt) result(w)
  real, intent(in) :: b, r, bmax, dt
  if (bmax <= 0.0) then
    w = r * dt
  else if (b >= bmax) then
    w = 0.0
  else
    w = (bmax - b) * (1.0 - exp(-r * dt / bmax))
  end if
end function


!----------------------------------------------------------------------
! 1 ステップの洗い出しの量 (g/m2)。b = 今のプール、rate = 洗い出し率 λ (1/s)。
! dB/dt = −λB の厳密解
!----------------------------------------------------------------------
pure real function washoff(b, rate, dt) result(w)
  real, intent(in) :: b, rate, dt
  w = 0.0
  if (b > 0.0 .and. rate > 0.0) w = b * (1.0 - exp(-rate * dt))
end function


!----------------------------------------------------------------------
! Kd 分配の前提の遅延検査(wq init は geomorph init より先のため、最初の計算の
! ステップで確かめる。判定は全ランク同一 = par_stop も同時。§30.6)
!----------------------------------------------------------------------
subroutine check_kd(wq, s)
  type(t_wq), intent(inout) :: wq
  type(t_state), intent(in) :: s
  if (wq%kdsi > 0.0 .and. .not. wq%kd_checked) then
    if (.not. s%sed_active .or. s%sed_wf <= 0.0) then
      call par_stop("list_wq: wq_kd requires suspended sediment " &
                    //"(f_suspend=1 in fn_geomorph)")
    end if
    wq%rhos = (s%sed_sgrav + 1.0) * rhow            ! 水中比重 s -> ρs (kg/m3)
    wq%kd_checked = .true.
  end if
end subroutine


!----------------------------------------------------------------------
! (2) 浸透同伴 cq→cg(m_wq_infil と m_wq_calc から呼ぶ)。fxg = このステップの浸透量。
!     柱状量の同率移動なので面積基底によらず質量保存が厳密。消費後ゼロ戻し
!----------------------------------------------------------------------
subroutine infil_transport(wq, p, g, s, acell)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real(real64), intent(in) :: acell    ! セル面積 dx·dy (m2)
  integer :: i, j
  real :: fx, w, vb, wd

  if (wq%f_infil == 1 .and. allocated(s%fxg)) then
    !$omp parallel do schedule(static) private(i, j, fx, w, vb, wd) &
    !$omp   default(none) shared(dcp, g, s, wq, p, acell)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        fx = s%fxg(i,j)
        if (fx <= 0.0) cycle
        s%fxg(i,j) = 0.0
        ! 析出物を浸透水が溶かして地下へ運ぶ(wq_csat。§145): 浸透する水(浸透前の地表水の濃度。
        ! このステップの雨の物質は m_wq_infil が先に入れるので、乾いた地面にしみ込む雨なら
        ! 雨の濃度 wq_rain_conc。§30.13)は、析出物を通るときに飽和までの余地 (Csat − C)·fx だけ
        ! 溶かして地下の質量プールへ運ぶ。wq_kdis を与えたときは、水柱の溶解と同じ形
        ! 1 − exp(−k·Δt/fx) を掛ける。上限は析出物の在庫。台帳は溶解と浸透の両方に数える
        ! (析出物 → 溶存 → 地下。地表の水柱 cq は通らない)
        if (wq%have_sat) then
          if (s%bp(i,j) > 0.0) then
            if (sect_cell(s, i, j)) then
              vb = sect_vh(s, i, j, s%h(i,j)) + fx
            else
              vb = s%h(i,j) + fx
            end if
            wd = max(wq%csat - max(s%cq(i,j), 0.0) / max(vb, tiny(fx)), 0.0) * fx
            if (wq%kdis >= 0.0) wd = wd * (1.0 - exp(-wq%kdis * p%dt / fx))
            wd = min(wd * gwfac_of(s, i, j), s%bp(i,j))       ! 幾何面積基底 (g/m2)
            if (wd > 0.0) then
              s%bp(i,j) = s%bp(i,j) - wd
              s%cg(i,j) = s%cg(i,j) + wd
              wq%vrow(j,24) = wq%vrow(j,24) + real(wd, real64) * acell
              wq%vrow(j,3) = wq%vrow(j,3) + real(wd, real64) * acell
            end if
          end if
        end if
        if (s%cq(i,j) <= 0.0) cycle
        ! 移動割合 = fx / 浸透前水深(浸透後の h に fx を足し戻して復元)。
        ! 断面形 σ のセルの fx は体積(矩形換算水深)なので、水深も vh で(§26.2)
        if (sect_cell(s, i, j)) then
          w = s%cq(i,j) * (fx / max(sect_vh(s, i, j, s%h(i,j)) + fx, tiny(fx)))
        else
          w = s%cq(i,j) * (fx / max(s%h(i,j) + fx, tiny(fx)))
        end if
        ! Kd 分配有効時は溶存分 fd のみが浸透水に同伴する(粒子態は地表に残留。K1。§30.6)。
        ! fd は浸透後の水深で求め、矩形換算水深が dd 以下(干上がる)なら fd = 1 で粒子態も入る
        if (wq%kdsi > 0.0) w = w * fd_of(wq, p, i, j, s%h(i,j), s%hs(i,j))
        if (w <= 0.0) cycle
        s%cq(i,j) = s%cq(i,j) - w
        ! cg は幾何面積基底 = cq 基底(gv×wfrac)から換算して積む
        ! (台帳 to_gw = mass_of(w) = Δcg×A と厳密整合。W3)
        s%cg(i,j) = s%cg(i,j) + w * gwfac_of(s, i, j)
        wq%vrow(j,3) = wq%vrow(j,3) + mass_of(g, s, i, j, w)
      end do
    end do
    !$omp end parallel do
  end if
end subroutine


!----------------------------------------------------------------------
! (3c) 降雨中濃度(湿性沈着)の投入(m_wq_infil から、浸透の同伴より前に呼ぶ): このステップに swflow が加えた
!      有効雨量 s%pre·dt(遮断適用後 = 地表到達分)× 濃度。セル判定は
!      swflow の降雨適用と同一(sw セル除外)= 水と質量が厳密整合。
!      樹冠に遮断された雨の沈着分は水と同伴して系外(既知の妥協。§30)
!----------------------------------------------------------------------
subroutine rain_input(wq, p, g, s, acell)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real(real64), intent(in) :: acell    ! セル面積 dx·dy (m2)
  integer :: i, j
  real :: w, rate, a1, a2

  if (wq%have_rain) then
    if (wq%rain%nser > 0) then
      rate = interp_series(wq%rain%ser, wq%rain%nser, s%t)     ! mg/L = g/m3
    else
      rate = wq%rain%q0
    end if
    if (rate > 0.0) then
      !$omp parallel do schedule(static) private(i, j, w, a1, a2) &
      !$omp   default(none) shared(dcp, g, s, rate, p, acell, wq)
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          if (g%sw(i,j) > 0) cycle
          if (g%x(i,j) <= 0) cycle
          ! 水田貯留の集水面積率(fn_pd_catch。§127.15): 近傍の雨の降るセルから配られた雨の物質を、受けるセルの
          ! タンクのプールへ(このセルの雨の有無によらない。水は m_paddy が s%pdcr の水深でタンクに入れている)
          if (allocated(s%pdcr) .and. allocated(s%pdfa)) then
            if (s%pdcr(i,j) > 0.0) then
              if (allocated(s%cpn)) s%cpn(i,j) = s%cpn(i,j) + rate * s%pdcr(i,j) * s%pdfa(i,j,1)
              if (allocated(s%cpd)) s%cpd(i,j) = s%cpd(i,j) + rate * s%pdcr(i,j) * s%pdfa(i,j,2)
            end if
          end if
          if (s%pre(i,j) <= 0.0) cycle
          ! セルの質量 = 濃度×雨量×面積。柱状量へは実効面積で除す
          w = rate * s%pre(i,j) * p%dt * real(acell) / real(mass_of(g, s, i, j, 1.0))
          if (allocated(s%pdfa)) then
            ! 水田貯留のタンク(表現 A)のあるセル: 水田の上の雨の物質はタンクのプールへ(セル面積基底。
            ! 水は m_paddy が地表から回収してタンクに入れている。§127.10)。集水面積率があれば、集水面積の
            ! 雨の物質も地表から除く(行き先は上の近傍のプール。§127.15)
            a1 = s%pdfa(i,j,1)
            a2 = s%pdfa(i,j,2)
            if (a1 + a2 > 0.0) then
              if (allocated(s%pdfc)) then
                w = w * (1.0 - a1 - a2 - s%pdfc(i,j))
              else
                w = w * (1.0 - a1 - a2)
              end if
              if (allocated(s%cpn)) s%cpn(i,j) = s%cpn(i,j) + rate * s%pre(i,j) * p%dt * a1
              if (allocated(s%cpd)) s%cpd(i,j) = s%cpd(i,j) + rate * s%pre(i,j) * p%dt * a2
            end if
          end if
          s%cq(i,j) = s%cq(i,j) + w
          wq%vrow(j,8) = wq%vrow(j,8) &
                         + real(rate, real64) * real(s%pre(i,j), real64) &
                           * real(p%dt, real64) * acell
        end do
      end do
      !$omp end parallel do
    end if
  end if
end subroutine


!----------------------------------------------------------------------
! 導出濃度 cqc = cq / vh の更新 (mg/L。σ・幅の換算込み。乾燥セルは 0)
!   run_main がステップ末尾パス(post)の後・統計/出力の前に呼ぶ
!   (h が確定した後の濃度を出力・プローブ・測線負荷が読む条件)
!----------------------------------------------------------------------
subroutine m_wq_derive(wq, p, g, s)
  type(t_wq), intent(in) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: vh
  if (.not. wq%enabled) return
  !$omp parallel do schedule(static) private(i, j, vh) &
  !$omp   default(none) shared(dcp, g, s, p)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      vh = swflow_vh(i, j, s%h(i,j))
      if (vh > p%dd) then
        s%cqc(i,j) = s%cq(i,j) / vh
      else
        s%cqc(i,j) = 0.0
      end if
      ! 海セルは質量を持たないが、海から入る水の濃度の指定(wq_sea_conc)があれば、分布 C には
      ! その濃度を出す(陸へ入る水の濃度が分布の上で続いて見えるように。§145)
      if (s%cq_sea > 0.0) then
        if (g%sw(i,j) > 0) s%cqc(i,j) = s%cq_sea
      end if
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! セル (i,j) の溶存率 fd = 1/(1 + Kd·Css)(K1 平衡分配。§30.6)
!   Css = hs·ρs/vh = 浮遊砂の質量体積濃度 (kg/m3。vh は σ・幅の矩形換算
!   水深 = 濃度 cqc と同じ基底)。浮遊砂なし・水なしのセルは fd = 1
!   (全量溶存扱い)。呼び手は wq%kdsi > 0(かつ遅延検査済み)を保証する
!----------------------------------------------------------------------
function fd_of(wq, p, i, j, h, hs) result(fd)
  type(t_wq), intent(in) :: wq
  type(t_sysparam), intent(in) :: p
  integer, intent(in) :: i, j
  real, intent(in) :: h, hs
  real :: fd, vh
  fd = 1.0
  if (hs <= 0.0) return
  vh = swflow_vh(i, j, h)
  if (vh > p%dd) fd = 1.0 / (1.0 + wq%kdsi * wq%rhos * hs / vh)
end function


!----------------------------------------------------------------------
! セル (i,j) の cq 基底(gv×wfrac)→ cg の幾何面積基底への換算係数(W3)。
! cg×A = 質量 となる基底に揃えることで、地下横輸送(柱状量の対称交換)の
! 質量収支が gv・wfrac の分布によらず厳密に閉じる(§30)
!----------------------------------------------------------------------
function gwfac_of(s, i, j) result(f)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real :: f
  f = s%gv(i,j)
  if (chn%have_width) f = f * chn%wfrac(i,j)
end function


!----------------------------------------------------------------------
! セル (i,j) の柱状量 w に対応する質量 (g)(real64)。
! 質量 = w × gv × wfrac × A(幅無効時は wfrac=1 の乗算で厳密に不変)
!----------------------------------------------------------------------
function mass_of(g, s, i, j, w) result(mass)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: w
  real(real64) :: mass
  real :: wf
  wf = 1.0
  if (chn%have_width) wf = chn%wfrac(i,j)
  mass = real(w, real64) * real(s%gv(i,j), real64) * real(wf, real64) &
         * real(g%dx, real64) * real(g%dy, real64)
end function


!----------------------------------------------------------------------
! 境界の濃度を時刻 t の値にする: 区間流入の濃度の表 b%cqin(帯内の流入セル)と
! 水位規定セル群の境界濃度(次のステップの輸送が読む。m_wq_calc が毎ステップ、m_wq_init が
! 時間ループの開始の時刻で呼ぶ。§30.9・§30.11)
!----------------------------------------------------------------------
subroutine update_bound_conc(wq, g, b, t)
  type(t_wq), intent(in) :: wq
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(inout) :: b
  real, intent(in) :: t
  integer :: m
  real :: conc
  do m = 1, wq%nin
    if (wq%inser(m)%nser > 0) then
      conc = interp_series(wq%inser(m)%ser, wq%inser(m)%nser, t)
    else
      conc = wq%incval(m)
    end if
    call fill_inflow_conc(g, b, wq%inifl(m), conc)
  end do
  call update_stage_conc(wq, b, t)
end subroutine


!----------------------------------------------------------------------
! 区間流入 ifl の流入セルへ濃度 conc を充填する(帯内のみ)
!----------------------------------------------------------------------
subroutine fill_inflow_conc(g, b, ifl, conc)
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(inout) :: b
  integer, intent(in) :: ifl
  real, intent(in) :: conc
  integer :: k, i2, j2
  if (g%nx < 0) continue  ! 引数未使用の警告を抑制
  do k = 1, b%inflow(ifl)%ncell
    i2 = b%inflow(ifl)%cell(1,k)
    j2 = b%inflow(ifl)%cell(2,k)
    if (j2 >= dcp%js .and. j2 <= dcp%je) b%cqin(i2,j2) = conc
  end do
end subroutine


!----------------------------------------------------------------------
! 診断 CSV の出力(record 間隔。collective: 全ランクで呼ぶ)
!   地表・地下の現在貯留質量も台帳化(par_sum_rows = 決定的)
!----------------------------------------------------------------------
subroutine m_wq_record(wq, p, g, s)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64) :: v(1:25), msur, mgw, mpool(1:wq%ncp), mdam, mrs, mpd, acell
  real(real64), allocatable :: vals(:)
  character(len=40) :: fmt
  real(real64) :: rows(dcp%js:dcp%je), rows2(dcp%js:dcp%je), rows3(dcp%js:dcp%je, 1:wq%ncp)
  real(real64) :: rows4(dcp%js:dcp%je), rows5(dcp%js:dcp%je)
  integer :: i, j, k
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  if (.not. wq%enabled) return

  acell = real(g%dx, real64) * real(g%dy, real64)
  do k = 1, 25
    call par_sum_rows(wq%vrow(:,k), v(k))
  end do
  rows(:) = 0.0_real64
  rows2(:) = 0.0_real64
  rows3(:,:) = 0.0_real64
  rows4(:) = 0.0_real64
  rows5(:) = 0.0_real64
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle          ! 海セルは質量を持たない(§30.8)
      rows(j) = rows(j) + mass_of(g, s, i, j, s%cq(i,j))
      ! cg は幾何面積基底(質量 = cg×A。W3)
      if (allocated(s%cg)) rows2(j) = rows2(j) + real(s%cg(i,j), real64) * acell
      if (wq%have_pool) rows3(j,1) = rows3(j,1) + real(s%bp(i,j), real64) * acell
      do k = 2, wq%ncp
        rows3(j,k) = rows3(j,k) + real(s%bpx(i,j,k), real64) * acell
      end do
      ! crs も幾何面積基底(§30.7)
      if (wq%have_rs) rows4(j) = rows4(j) + real(s%crs(i,j), real64) * acell
      ! 水田貯留のタンクのプール(セル面積基底。§127.10)
      if (allocated(s%cpn)) rows5(j) = rows5(j) + real(s%cpn(i,j), real64) * acell
      if (allocated(s%cpd)) rows5(j) = rows5(j) + real(s%cpd(i,j), real64) * acell
    end do
  end do
  call par_sum_rows(rows, msur)
  call par_sum_rows(rows2, mgw)
  do k = 1, wq%ncp                      ! プールの成分ごと(分けないときは 1 つ。§206)
    call par_sum_rows(rows3(:,k), mpool(k))
  end do
  call par_sum_rows(rows4, mrs)
  call par_sum_rows(rows5, mpd)
  ! ダムプールの現在質量(M は全ランク同値 = 集計不要)と減衰の別置台帳
  mdam = 0.0_real64
  do k = 1, wq%ndam
    mdam = mdam + wq%dam(k)%mass
  end do

  if (is_root .and. wq%un /= 0) then
    ! 条件付きの列(水田・析出と溶解・海からの流入・プールの成分)は末尾に足す。書式は列数だけが
    ! 変わる(既存の列の値と表記は変わらない)
    vals = [v(1), v(2), v(7), v(8), v(11), v(9), v(10), v(3), v(13), v(12), v(4), v(14), v(15), &
            v(5) + wq%dam_decay, v(6), msur, mgw, sum(mpool), mdam, mrs, &
            v(16), v(17), v(18), v(19), v(20), v(21)]
    if (wq%have_pd) vals = [vals, mpd, v(22)]
    if (wq%have_sat) vals = [vals, v(23), v(24)]
    if (wq%have_sea) vals = [vals, v(25)]
    if (wq%ncp > 1) vals = [vals, mpool]
    write(fmt, '(a,i0,a)') '(f0.2,', size(vals), '(",",es15.7))'
    write(wq%un, fmt) s%t, es_out(vals)
    flush(wq%un)
  end if
end subroutine


!----------------------------------------------------------------------
! 内部状態の保存・復元(モジュール私有ファイル wq.dat。契約C。§7)
!   保存対象: s%cq・cg・bp・crs・ダムの数と M(cqc は導出量、fxg 等はスクラッチ、累積の台帳は対象外)。
!   プールを成分に分けたときだけ、末尾に成分の数の印と成分 2 以降 s%bpx を足す(§206。分けない計算の
!   ファイルは変わらないので save_version は変えていない)
!----------------------------------------------------------------------
subroutine save_state(wq, p, g, s)
  type(t_wq), intent(in) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: un, k
  if (g%initialized) continue  ! 引数未使用の警告を抑制
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/wq.dat', form='unformatted', status='replace')
  end if
  ! 帯配列を窓形に集約しながら rank0 が RLE で書く(§83。読み並びは restore と対)
  call restart_write_cell(un, s%cq)
  ! cg(f_wq_infil=0 では不使用 = ゼロを書いて形式を固定)
  if (allocated(s%cg)) then
    call restart_write_cell(un, s%cg)
  else
    call restart_write_zero(un)
  end if
  ! bp(プール無効時もゼロを書いて形式を固定 = 常に4成分)
  if (wq%have_pool) then
    call restart_write_cell(un, s%bp)
  else
    call restart_write_zero(un)
  end if
  ! crs(ため池無効時もゼロを書いて形式を固定。§30.7)
  if (wq%have_rs) then
    call restart_write_cell(un, s%crs)
  else
    call restart_write_zero(un)
  end if
  ! ダムプール(基数+質量 real64。ダムなしでも基数 0 を書いて形式を固定)
  if (is_root) then
    write(un) wq%ndam
    if (wq%ndam > 0) write(un) (wq%dam(k)%mass, k = 1, wq%ndam)
  end if
  ! プールの成分 2 以降(2 成分以上のときだけ)
  if (wq%ncp > 1) then
    if (is_root) write(un) wq%ncp
    do k = 2, wq%ncp
      call restart_write_cell(un, s%bpx(:,:,k))
    end do
  end if
  if (is_root) close(un)
end subroutine


subroutine restore_state(wq, p, g, s)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real :: mv(max(wq%ndam, 1))
  real(real64) :: mv8(max(wq%ndam, 1))
  character(:), allocatable :: fname
  logical :: found
  integer :: un, k, nd0, nc0, ios

  ! 版・格子・精度の検証は m_state(check_save_info)が済ませている。
  ! 自ファイルの有無のみ確認(無ければ「保存時は wq 無効だった」として
  ! ゼロ初期のまま続行を許すのではなく停止する — 意図しない質量消失を防ぐ)
  fname = trim(p%dir_save)//'/wq.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("wq: state file not found (was fn_wq enabled when saving): "//fname)
  end if

  if (g%initialized) continue  ! 引数未使用の警告を抑制
  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_cell(un, s%cq)
  if (allocated(s%cg)) then
    call restart_read_cell(un, s%cg)
  else
    call restart_skip(un)                       ! cg 不使用 = 読み飛ばし
  end if
  if (wq%have_pool) then
    call restart_read_cell(un, s%bp)
  else
    call restart_skip(un)                       ! bp 不使用 = 読み飛ばし
  end if
  ! crs(常に4成分。§30.7)
  if (wq%have_rs) then
    call restart_read_cell(un, s%crs)
  else
    call restart_skip(un)                       ! crs 不使用 = 読み飛ばし
  end if
  ! ダムプール(基数の一致を検証し、rank0 の読み値を allreduce で共有。
  ! 「寄与ランクがちょうど1つ」の使い方 = ビット決定的。§11)
  nd0 = 0
  if (is_root) read(un) nd0
  call par_allreduce_maxi(nd0)
  if (nd0 /= wq%ndam) then
    call par_stop("wq: number of dams in the state file ("//itoa(nd0) &
                  //") does not match the current setup ("//itoa(wq%ndam)//")")
  end if
  if (wq%ndam > 0) then
    if (is_root) then
      read(un) (mv8(k), k = 1, wq%ndam)
      mv(1:wq%ndam) = real(mv8(1:wq%ndam))
    else
      mv(:) = 0.0
    end if
    call par_allreduce_sumr(mv)
    do k = 1, wq%ndam
      wq%dam(k)%mass = real(mv(k), real64)
    end do
  end if
  ! プールの成分 2 以降(§206): 成分に分けた計算の保存だけが、末尾に成分の数の印を持つ
  ! (なければ 1 成分)。数が今の設定と違えば、質量の行き先が決まらないので止める
  nc0 = 0
  if (is_root) then
    read(un, iostat=ios) nc0
    if (ios /= 0) nc0 = 1
  end if
  call par_allreduce_maxi(nc0)
  if (nc0 /= wq%ncp) then
    call par_stop("wq: number of surface-pool components in the state file ("//itoa(nc0) &
                  //") does not match the current setup ("//itoa(wq%ncp)//", wq_pool_frac)")
  end if
  do k = 2, wq%ncp
    call restart_read_cell(un, s%bpx(:,:,k))
  end do
  if (is_root) close(un)
end subroutine


!----------------------------------------------------------------------
! 水質モジュールを破棄する(save は dispose で行う。契約C)
!----------------------------------------------------------------------
subroutine m_wq_dispose(wq, p, g, s)
  type(t_wq), intent(inout) :: wq
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  if (.not. wq%enabled) return
  if (p%f_state_save > 0) call save_state(wq, p, g, s)
  if (is_root .and. wq%un /= 0) close(wq%un)
  wq%un = 0
  if (allocated(wq%pt)) deallocate(wq%pt)
  if (allocated(wq%ar)) deallocate(wq%ar)
  if (allocated(wq%inifl)) deallocate(wq%inifl)
  if (allocated(wq%incval)) deallocate(wq%incval)
  if (allocated(wq%inser)) deallocate(wq%inser)
  if (allocated(wq%stgrp)) deallocate(wq%stgrp)
  if (allocated(wq%stval)) deallocate(wq%stval)
  if (allocated(wq%stser)) deallocate(wq%stser)
  if (allocated(wq%rmap)) deallocate(wq%rmap)
  if (allocated(wq%dam)) deallocate(wq%dam)
  if (allocated(wq%vrow)) deallocate(wq%vrow)
  wq%enabled = .false.
  wq%initialized = .false.
end subroutine

end module
