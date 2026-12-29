module m_saltwater
  ! ============== 淡塩2層(鋭利界面)モジュール m_saltwater ==============
  ! 地表水(s%h)と浅層地下水(層1 s%hg)に塩水層を導入し、SWI2(MODFLOW)
  ! 型の準静的・鋭利界面近似で塩水くさび・海水浸入・淡水レンズを扱う。
  ! 設計の正本は docs/swi_plan.md、決定は developer.md §47。
  ! fn_salt で有効化(未指定なら状態もエッジ配列も確保しない = ゼロ追加)。
  !
  ! 【簿記(§47 決定)】
  !   s%h / s%hg は淡塩「合計」のまま(既存機構は不変)。塩水層厚
  !   s%hss(地表)/ s%hgs(地下)は合計の内数で、常に層の最下部にある
  !   (鋭利界面。塩水が加わった瞬間に最下部へ置かれる = 即時入替規則)。
  !   密度は 2 値。ε = (ρs − ρf)/ρf。Boussinesq 近似(質量≒体積)。
  !
  ! 【完全加算方式(§47 決定。既存ムーバー無変更の分解)】
  !   2 zone 系の合計流束 = T_total·∇η + ε·T_s·∇ζ と分解でき、第1項は
  !   既存の側方流(lateral_core)/浅水流がそのまま計算している。本
  !   モジュールは
  !     (a) 塩水 zone 流束 q_s = K·b_s·∇(η + εζ) で hgs を更新
  !     (b) その ε バロクリニック成分 ε·K·b_s·∇ζ を合計 hg にも加算
  !   だけを「追加」する(暗黙の淡水流束 = 合計 − 塩水 = K·b_f·∇η と
  !   なり 2 zone の式に厳密一致)。地表は SWE が合計を動かし、塩水層は
  !     (c) swflow_enc のスカラー移流フック(分担率 α)による輸送
  !     (d) 底層重力流(Manning 型・駆動水頭 Φs = η + εζ の拡散型
  !         1 方程式。摩擦支配の近似。方針 §0 の「SWE+1方程式拡散」の内側)。
  !         各エッジの敷居(両セルの高い方の河床、堤防・海岸堤防の仮想壁の
  !         天端)より上の塩水だけが越える(§47.8)
  !   で動く((d) は交換流なので h には触れない)。
  !
  ! 【毎ステップの処理(run_main で gwflow の後・wq の前)】
  !  (0) 地表→層1 の浸透の淡塩配分(f_salt_exch=1。§47.5): gwflow が記録した
  !      浸透量(s%fxsli)は河床に接する底層(塩水)から先に地下へ入れる。
  !      合計(h・hg)は gwflow が移し済みなので内数の付け替えだけ。
  !      逆向き(飽和湧出 s%fxslo)は (3) の連続式の後で配分する(下記)
  !  (1) 整合クランプ(乾燥・蒸発等による hss > h の解消)。hgs ≤ hg は
  !      ここでは課さない(側方流が先に動かした合計に対応する塩水を、直後の
  !      (3) が運ぶ前に消さないため。(3) の連続式の後のクランプが担う。§47.7)
  !  (2) 地表の底層重力流(f_salt_surf=1): 適応サブサイクリング
  !      (m_glacier の SIA と同じ「D_max の allreduce → 分割数」方式。
  !       全ランク同一 = collective 安全・決定的)。流入の合計が受け側のセルの
  !      空き容量 h − hss を超えないよう、セルごとに縮める(§146.5)
  !  (3) 地下の塩水 zone 側方流(f_salt_gw=1): 上記 (a)(b)。水頭 η と飽和の
  !      判定は層1の側方流の直前の写し(s%hgsnap・s%hsnap)で評価する = 合計と
  !      塩水 zone が同じ状態の流束になる(§47.7。別々の状態だと飽和の判定で
  !      水頭が地表水深ぶん切り替わる湧出面などで塩水が整合クランプに消えた)。
  !      (3)(4) と湧出の配分は側方流が走ったステップだけ同じ実効刻み
  !      (s%gw_dts。dt_gwflow)で実行する。
  !      帯水層の底の段の敷居(f_salt_sill = 1。§154): 塩水の上流側(Φs の高い側)の底が
  !      相手の底より低い辺では、相手の底(高い方の底)より上の塩水だけが通る。合計と同じ
  !      向きの辺は、合計の界面厚(lateral_core と同じ。段を見ない)× 上流側の高い方の底より
  !      上の水の塩水の割合(底より下の塩水は、上の淡水と一緒に組成の割合で運ばない)。乾燥判定と
  !      過大流出の抑制も高い方の底より上の塩水の厚さで行う。合計の側方流(lateral_core)は変えない
  !      (1 セル幅の敷居を越える合計の抵抗は、段を見ない式のままで、半セルずつの調和平均の見積もりと
  !      同じ大きさになる。§154)。合計に足す浮力の項 qb は縮めた塩水の厚さで計算するので、段の下の
  !      塩水を通さない分だけ変わる。無効時(既定)は分岐に入らない = 従来とビット一致
  !      容量超過(hg > sd·sy)は層1の規則どおり地表へ湧出。f_salt_exch=1
  !      なら、このステップの湧出(側方流の記録 s%fxslo+ここでの湧出)は
  !      帯水層の上部 = 淡水から先に出し、淡水で足りない分の塩水を地表の
  !      底層へ移す。塩水 zone の流束が届いた後に配分するのは、側方流が
  !      合計を先に溢れさせ、その分の塩水が (3) で後から届く逐次分割の
  !      ため(先に配分すると届いた塩水が整合クランプで消える。§47.5)
  !      薄い止水壁(f_gwwall = 1。§235)のあるエッジでは、qs・qb の両方に、塩水の上流側
  !      (Φs の高い側)の塩水のうち天端より上の割合で決まる係数(gw_wall_factor)を掛ける。
  !      合計(lateral_core)には全厚で決まる係数が掛かるので、暗黙の淡水流束は、天端より
  !      上の淡水がそのまま、下の淡水が壁の抵抗を受けて流れる量になる。(4) の塩水と淡水にも
  !      同じ形で掛ける(海のセルとの境に立てた壁)
  !  (4) 地下の海側境界: 海域セル(sw>0)を「全塩水・水位 = 潮位」の
  !      規定水頭とし、塩水は双方向(hg と hgs を同時更新)、淡水は
  !      流出のみ(海に淡水はない)。等化量で制限し振動を防ぐ。界面厚は
  !      塩水・淡水とも両側の平均を上流側でキャップ(淡水は海側 0 なので
  !      陸側の半分。§149.2)。写しで土層が満杯(湛水深を水頭に含む)のセルの
  !      陸側の水頭は、(3) と同じ写し(層1の側方流の直前の状態。§47.7)で評価する(§149.6)
  !  【湛水の塩水層の重さ(§151)】地表と地下の両方の塩水層が有効なとき、土層が満杯で
  !      湛水したセルの水頭(地下水位 + 湛水深)に、湛水の底の塩水層の重さを淡水の水頭に
  !      直した割増し s%hload = ε·min(hss, h) を足す(湛水の底の圧力 = ρf·g·(h − hss)
  !      + ρs·g·hss = ρf·g·(h + ε·hss))。gwflow_lateral_calc が写しと同時に計算し、層1の
  !      側方流(合計)・(3)・(4) が同じ値を使う。地下が全層塩水なら Φs = η + ε(z + hss) で、
  !      (2) の底層重力流の Φs と同じになる。海側の Φs = (1+ε)η_sea は hss = h の場合に当たる。
  !      鉛直の浸透には足さない(Green-Ampt は湛水深を浸透能に含めない。漏水係数形 f_gwbed=2 の
  !      河道セルは湛水深 h を使うが、この割増しは足さない)
  !  (5) 海域セルの hss 維持(hss = h。移流フックの風上濃度が
  !      「海water = 全塩水」を読むため。潮位更新に対し 1 ステップ遅れ)
  !
  ! 【前提・制約】
  !  - f_salt_gw=1 は層1側方流(f_gwlateral=1)の有効化が前提
  !    (K_sh・sy を共有し、バロトロピック応答を lateral が担うため)
  !  - 浸透・飽和湧出の淡塩配分は f_salt_exch=1(地表・地下の両方が有効なら
  !    既定)のときだけ (0)・(3) が担う。無効時と、蒸発散・層2への浸透・管路層との
  !    交換は暗黙に淡水扱い(swi_plan.md の段 4 の残り)。整合は (1) の
  !    クランプが保証する
  !  - この配分と即時入替規則の組では「満潮で塩水が入り干潮で淡水が出る」片方向の
  !    交換になり、河床直下の塩水化は上限側の評価になる(§47.5)
  !  - 混合・連行なし(界面は鋭利のまま)。内部波の慣性なし
  !
  ! 【初期値】salt_hss0(既存 h のうち塩水と見なす厚。min(h, 値))/
  !  salt_hgs0(塩水の追加投入 = hgs と hg の両方に加算)。分布はマップ
  !  (fn_salt_hss0 / fn_salt_hgs0)。restore 時は置かない(復元値が勝つ。
  !  2026-11-30 までは hgs0 を復元した hg に加算していた。§149.1)
  !
  ! 【リスタート】hss・hgs はモデル私有ファイル saltwater.dat(RLE 2 面)。
  !  restore 時に自ファイルが無ければ par_stop(契約5)
  !
  ! 【台帳 salt.csv(§146)】塩水の体積 (m3) の現在量(地表 = Σ hss·gv·wfrac·A、地下 = Σ hgs·A。
  !  海セルを除く)と、出入りの累積を記録間隔 dt_recrd ごとに書く。
  !    地表: 海からの流入・海への流出・開いた辺の出入り・水位規定セルへの流出(輸送
  !          カーネルと水位規定セルの置き直しが記録場 s%hssx に積む)、構造物・吸い込みが
  !          系外へ運んだ量(f_salt_struct >= 1 のとき boundary_h が積む)、(1) の整合クランプで消えた量
  !          (蒸発散・取水・ため池やダムの吸収、交換の配分が無効(f_salt_exch=0)のときの浸透、α < 1 の
  !          全層塩水のセルからの流出、薄い水の MUSCL の移流などで、水深が塩水層を下回った分 = lost_surf)
  !    地下: 海側境界 (4) の出入り、井戸が汲んだ量(汲んだ時点で淡水が足りなかった分は
  !          m_gwflow_pump が s%hssx に積む。汲んだ時点で淡水と数えた水 s%gwpf を、後から側方流で
  !          入った塩水が埋めた分は、(3) の整合クランプが揚水に数える。井戸は側方流の後・
  !          塩水の輸送の前に汲むので、帯水層が塩水だけのときは後者になる)、(3) の整合
  !          クランプで消えた量(蒸発散・層2 への浸透・管路層との交換、交換の配分が無効のときの湧出で
  !          hg が hgs を下回った分と、塩水 zone の流束が受け手の hg を超えて塩水を届けた分 = lost_gw。
  !          流束の上限は送り手の辺ごとで、受け手の上限はない。負値の切り上げは負の損失として数える)
  !    受け渡し: 浸透 (0)・湧出 (3) の配分(地表の側の体積で数える)。地下の貯留は、水と同じ
  !          換算(浸透は af/gv、湧出は 1/wfrac。家屋の空隙率 fn_gv があれば浸透は af、湧出は
  !          1/(gv·wfrac)で、地表の側と体積が合う。§148.7)で増減する。地下の側の増減と地表の側の
  !          差を gvadj に積む(丸めの範囲で 0。2026-11-29 より前は gv < 1 のセルで gv の分だけずれた)
  !  地表の体積 = 初期 + 流入 − 流出 − 水位規定 − 浸透 + 湧出 − 構造物 − lost_surf、
  !  地下の体積 = 初期 + 浸透 − 湧出 + gvadj + 海から − 海へ − 揚水 − lost_gw が、丸めの
  !  範囲で成り立つ
  !  (底層重力流と地下の塩水 zone 流束は陸のセルの間の交換で、合計を変えない)。累積は保存
  !  しない(再開すると 0 から。wq.csv と同じ)。ネスティングの帯の置換は数えない
  !
  ! 【構造物による転送 f_salt_struct(§146)】0(既定)= ポンプ・カルバート・分水・内部ソースの
  !  吸い込みは地表の塩水層を運ばない(取水側に残り、水深が下回れば (1) で消える)。
  !  1 = 底層の塩水から先に運ぶ(取水口が底にある)。2 = 混合比 hss/h で運ぶ(感度ケース)。
  !  実体は m_swflow_enc の boundary_h(s%salt_struct を読む)
  ! =====================================================================
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo, zbank_min
  use m_state, only : t_state, gw_to_h, sect_cell, sect_add_vh, wfr_of
  use m_swflow_enc, only : gv_edge, chn, chn_width_cap   ! 辺の通過率・河道幅のキャップ(重力流。§148.9)
  use m_swflow_enc, only : wall_closed                   ! 壁のある川を角でまたぐ陸どうしの、閉じた斜めの辺(§203)
  use m_gwflow_lateral, only : t_gwlat, t_latlayer, gwflow_lateral_geom_init, &
                               gwflow_lateral_geom_get, gwflow_lateral_layer1_get, gw_wall_factor, &
                               gwflow_lateral_open_get
  use m_fileio, only : fileio_read_matrix
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  use m_parallel, only : par_info, par_stop, dcp, is_root, par_halo_cell, &
                         par_gather_to, par_scatter_cell, par_allreduce_max, par_sum_rows
  use m_util, only : es_out
  use, intrinsic :: iso_fortran_env, only : real64
  implicit none
  private
  public :: t_saltwater
  public :: m_saltwater_init
  public :: m_saltwater_calc
  public :: m_saltwater_record
  public :: m_saltwater_dispose

  type t_salt
    real :: epsr = 0.0               ! ε = (ρs − ρf)/ρf
    logical :: surf = .false.        ! 地表塩水層の有効化
    logical :: gw = .false.          ! 地下塩水 zone の有効化
    logical :: exch = .false.        ! 地表—層1 の交換の淡塩配分(§47.5)
    logical :: exch_mix = .false.    ! 湧出を混合比 hgs/hg で配分(f_salt_exch=2。§47.9)
    real :: rni = 0.0                ! 界面 Manning n の逆数 1/n_i(地表)
    real :: eps = 1.0e-3             ! 乾燥判定の正則化量 (m 柱状)
    real :: eps_h = 1.0e-2           ! sqrt 則の線形化幅 (m 水頭差)
    integer :: nsubmax = 200         ! 地表サブサイクルの上限
    real :: ksh = 0.0                ! 層1の側方飽和透水係数 (m/s。getter)
    real :: sy = 0.0                 ! 層1の比湧水量
    real :: syinv = 0.0              ! 1 / sy
    real :: rdr(1:8) = 0.0           ! 幾何(gwflow_lateral_geom_get)
    real :: wl(1:8) = 0.0
    real :: ainv = 0.0
    real, allocatable :: wlo(:,:,:)  ! 側方流の振り替え込みの有効通過幅(f_gw_opening = 1 の
                                     !   ときだけ。gwflow_lateral_open_get。地下の塩水 zone 流束が
                                     !   側方流と同じ幅を使う。§16.6)
    logical :: sill = .false.        ! 帯水層の底の段の敷居(f_salt_sill = 1。地下の塩水 zone 流束で、
                                     !   高い方の底より下の塩水を辺に通さない。§154)
    real, allocatable :: qs(:,:,:)   ! エッジ流量4成分。一時作業領域(共用)
    real, allocatable :: qb(:,:,:)   ! 同(バロクリニック成分。gw のみ)
    real, allocatable :: frc(:,:)    ! 底層重力流の受け側のセルごとの倍率(流入の合計が空き容量を
                                     !   超えるセルで 1 未満。一時作業領域。surf のみ。§146.5)
    ! 台帳 salt.csv(§146)。行部分和(real64。体積 m3 の累積)
    !   1 = 海から地表へ、2 = 地表から海へ、3 = 開いた辺から内へ、4 = 開いた辺から外へ、
    !   5 = 水位規定セルへ(正味)、6 = 浸透の配分(地表 → 地下)、7 = 湧出の配分(地下 → 地表)、
    !   8 = 海から地下へ、9 = 地下から海へ、10 = 井戸の揚水、11 = 構造物・吸い込みで系外へ、
    !   12 = 地表の整合クランプ、13 = 地下の整合クランプ、14 = 受け渡しの換算の差(gvadj)
    real(real64), allocatable :: vrow(:,:)
    integer :: un = 0                ! salt.csv の装置番号(rank0。open(newunit=) は負値)
    logical :: initialized = .false.
  end type

  type t_saltwater
    ! init に早期 return 経路があるため全成分デフォルト初期化必須(§13)
    logical :: enabled = .false.
    logical :: initialized = .false.
    type(t_salt) :: sw               ! 設定・係数・作業領域(モジュール変数から成分へ。nesting_plan.md §3.2 A 群)
  end type

  integer, parameter :: nled = 14    ! 台帳の累積の列数(t_salt の vrow)

  ! 8近傍の規約(m_swflow_enc / m_gwflow_lateral と同一)
  integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
  integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]
  integer, parameter :: die(1:8) = [ -1,  0,  0, -1,  0, -1,  0,  0]
  integer, parameter :: dje(1:8) = [ -1, -1, -1,  0,  0,  0,  0,  0]
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]

  ! モジュール私有の設定・作業領域(単一インスタンス前提。developer.md §12)

contains


!----------------------------------------------------------------------
! 淡塩2層モジュールを初期化する(fn_salt 未指定なら何もしない)
!----------------------------------------------------------------------
subroutine m_saltwater_init(sl, p, g, s, lat, lay1)
  type(t_saltwater), intent(out) :: sl
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_gwlat), intent(inout) :: lat    ! gwflow の側方系の幾何(共有・冪等初期化。m_gwflow が所有)
  type(t_latlayer), intent(in) :: lay1   ! 層1の側方係数(同一媒体の K_sh・sy)
  integer :: un, ios, i, j
  logical :: lat_active
  real :: sdmax(1), sum_ldr, dt_lim
  character(len=256) :: msg
  integer :: f_salt_surf, f_salt_gw, salt_nsubmax, f_salt_exch, f_salt_struct, f_salt_sill
  real :: salt_rhof, salt_rhos, salt_alpha, salt_ni
  real :: salt_hss0, salt_hgs0, salt_eps, salt_eps_h, salt_diagratio
  character(len=1024) :: fn_salt_hss0, fn_salt_hgs0
  namelist /list_salt/ f_salt_surf, f_salt_gw, salt_rhof, salt_rhos, &
    salt_alpha, salt_ni, salt_hss0, fn_salt_hss0, salt_hgs0, fn_salt_hgs0, &
    salt_eps, salt_eps_h, salt_diagratio, salt_nsubmax, f_salt_exch, f_salt_struct, f_salt_sill

  if (len_trim(p%fn_salt) == 0) return

  ! STG(f_gridsystem = 1。旧互換の比較用)は非対応: 地表の塩水層を流れに乗せる移流と底層の
  ! 重力流は ENC 格子の流れの計算(と ENC だけが確保する河道の状態 chn)に依り、STG で回すと
  ! 最初のステップで異常終了する。地下の塩水 zone だけの使い方も STG では確かめていないので、
  ! fn_salt の指定で初期化の前に止める(§7.6)
  if (p%f_gridsystem /= 0) then
    call par_stop("list_salt: the two-layer fresh/salt model (fn_salt) is not supported with STG " &
                  // "(f_gridsystem=1); remove fn_salt to run STG")
  end if

  f_salt_surf = 1
  f_salt_gw = 1
  salt_rhof = 1000.0
  salt_rhos = 1025.0
  salt_alpha = 1.0
  salt_ni = 0.025
  salt_hss0 = 0.0
  fn_salt_hss0 = ""
  salt_hgs0 = 0.0
  fn_salt_hgs0 = ""
  salt_eps = 1.0e-3
  salt_eps_h = 1.0e-2
  salt_diagratio = 1.0 / 3.0                 ! gw_diagratio の既定と同じ(土層の側方流と通過幅を共有する。§98)
  salt_nsubmax = 200
  f_salt_exch = -1          ! 負 = 未指定(地表・地下の両方が有効なら 1、それ以外は 0)。
                            ! 2 = 湧出を混合比で配分する下限側の感度ケース(§47.9)
  f_salt_struct = 0         ! 構造物・吸い込みによる地表の塩水層の転送(0 = 運ばない、
                            ! 1 = 底層から先に、2 = 混合比で。§146)
  f_salt_sill = 0           ! 地下の塩水 zone の、帯水層の底の段の敷居(0 = なし、1 = 高い方の底より
                            ! 下の塩水を辺に通さない。§154)

  call par_info("reading list_salt in " // trim(p%fn_salt))
  open(newunit=un, file=trim(p%fn_salt), status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("list_salt: cannot open " // trim(p%fn_salt))
  read(un, nml=list_salt, iostat=ios)
  if (ios /= 0) call par_stop("list_salt: cannot read namelist")
  close(un)

  ! --- 検証(範囲・整合) ---
  if (f_salt_surf /= 0 .and. f_salt_surf /= 1) then
    call par_stop("list_salt: f_salt_surf must be 0 or 1")
  end if
  if (f_salt_gw /= 0 .and. f_salt_gw /= 1) then
    call par_stop("list_salt: f_salt_gw must be 0 or 1")
  end if
  if (f_salt_surf == 0 .and. f_salt_gw == 0) then
    call par_stop("list_salt: enable at least one of f_salt_surf / f_salt_gw")
  end if
  if (salt_rhof <= 0.0 .or. salt_rhos <= salt_rhof) then
    call par_stop("list_salt: densities must satisfy 0 < salt_rhof < salt_rhos")
  end if
  if (salt_alpha < 0.0 .or. salt_alpha > 1.0) then
    call par_stop("list_salt: salt_alpha must be in [0,1]")
  end if
  if (f_salt_surf == 1 .and. salt_ni <= 0.0) then
    call par_stop("list_salt: salt_ni must be > 0")
  end if
  if (salt_hss0 < 0.0 .or. salt_hgs0 < 0.0) then
    call par_stop("list_salt: salt_hss0 / salt_hgs0 must be >= 0")
  end if
  if (salt_eps <= 0.0) call par_stop("list_salt: salt_eps must be > 0")
  if (salt_eps_h <= 0.0) call par_stop("list_salt: salt_eps_h must be > 0")
  if (salt_diagratio < 0.0 .or. salt_diagratio > 1.0) then
    call par_stop("list_salt: salt_diagratio must be in [0,1]")
  end if
  if (salt_nsubmax < 1) call par_stop("list_salt: salt_nsubmax must be >= 1")
  if (f_salt_exch < -1 .or. f_salt_exch > 2) then
    call par_stop("list_salt: f_salt_exch must be 0, 1 or 2")
  end if
  if (f_salt_exch >= 1 .and. (f_salt_surf == 0 .or. f_salt_gw == 0)) then
    call par_stop("list_salt: f_salt_exch=1,2 requires f_salt_surf=1 and f_salt_gw=1")
  end if
  if (f_salt_struct < 0 .or. f_salt_struct > 2) then
    call par_stop("list_salt: f_salt_struct must be 0, 1 or 2")
  end if
  if (f_salt_struct >= 1 .and. f_salt_surf == 0) then
    call par_stop("list_salt: f_salt_struct=1,2 requires f_salt_surf=1 (the surface salt layer)")
  end if
  if (f_salt_sill /= 0 .and. f_salt_sill /= 1) then
    call par_stop("list_salt: f_salt_sill must be 0 or 1")
  end if
  if (f_salt_sill == 1 .and. f_salt_gw == 0) then
    call par_stop("list_salt: f_salt_sill=1 requires f_salt_gw=1 (the groundwater salt zone)")
  end if
  ! 計算しない層の初期値は止める(§196): f_salt_gw = 0 の salt_hgs0 は、塩水 zone を計算しないのに
  ! その分だけ地下水 hg を増やし、f_salt_surf = 0 の salt_hss0 は、流れに乗らない塩水層として水深に
  ! 残る(どちらも半分だけ効いて、黙って違う初期状態になる)
  if (f_salt_surf == 0 .and. (salt_hss0 > 0.0 .or. len_trim(fn_salt_hss0) > 0)) then
    call par_stop("list_salt: salt_hss0 / fn_salt_hss0 require f_salt_surf=1 (the surface salt layer)")
  end if
  if (f_salt_gw == 0 .and. (salt_hgs0 > 0.0 .or. len_trim(fn_salt_hgs0) > 0)) then
    call par_stop("list_salt: salt_hgs0 / fn_salt_hgs0 require f_salt_gw=1 (the groundwater salt zone)")
  end if

  sl%sw%surf = (f_salt_surf == 1)
  sl%sw%gw = (f_salt_gw == 1)
  sl%sw%epsr = (salt_rhos - salt_rhof) / salt_rhof
  sl%sw%rni = 0.0
  if (sl%sw%surf) sl%sw%rni = 1.0 / salt_ni
  sl%sw%eps = salt_eps
  sl%sw%eps_h = salt_eps_h
  sl%sw%nsubmax = salt_nsubmax
  if (f_salt_exch < 0) then
    sl%sw%exch = sl%sw%surf .and. sl%sw%gw
  else
    sl%sw%exch = (f_salt_exch >= 1)
  end if
  sl%sw%exch_mix = (f_salt_exch == 2)
  sl%sw%sill = (f_salt_sill == 1)
  if (sl%sw%sill) then
    call par_info("saltwater_gw: across a step in the aquifer base, only the salt above the higher base passes " // &
                  "an edge (f_salt_sill = 1)")
  end if

  ! --- 層1側方流の前提(f_salt_gw=1)と係数の取得 ---
  if (sl%sw%gw) then
    call gwflow_lateral_layer1_get(lat, lay1, lat_active, sl%sw%ksh, sl%sw%sy)
    if (.not. lat_active) then
      call par_stop("saltwater: f_salt_gw=1 requires f_gwlateral=1 " &
                    // "(the barotropic response and K_sh/sy0 come from layer-1 lateral flow)")
    end if
    sl%sw%syinv = 1.0 / sl%sw%sy
  end if

  ! --- 幾何(gwflow の側方系と共有・冪等)とエッジ作業領域 ---
  call gwflow_lateral_geom_init(lat, g, salt_diagratio, 1.0e-3, "salt_diagratio")
  call gwflow_lateral_geom_get(lat, sl%sw%rdr, sl%sw%wl, sl%sw%ainv)
  if (sl%sw%gw) call gwflow_lateral_open_get(lat, sl%sw%wlo)
  allocate(sl%sw%qs(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)
  if (sl%sw%surf) allocate(sl%sw%frc(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  if (sl%sw%gw) allocate(sl%sw%qb(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0.0)

  ! --- 状態の確保と初期値(海セル・無効セルには置かない) ---
  ! hss0 は既存 h のうち塩水と見なす厚(min クランプ)、hgs0 は塩水の
  ! 追加投入(hgs と hg の両方に加算 = 塩水も水)。ゾーン2 = x/sw は
  ! 全域が使える(帯行 jsh:jeh は全域の有効行)
  allocate(s%hss(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%hgs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  ! 層1の側方流の直前の hg・h の写し(gwflow_lateral_calc が写す。§47.7)
  if (sl%sw%gw) then
    allocate(s%hgsnap(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(s%hsnap(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    ! 井戸が汲んだ水のうち、汲んだ時点で淡水と数えた分(m_gwflow_pump が積み、地下の
    ! 整合クランプが読む。§146.1)
    allocate(s%gwpf(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    ! 湛水の底の塩水層の重さを淡水の水頭に直した割増し ε·min(hss, h)(地表と地下の両方の
    ! 塩水層を使うときだけ。gwflow_lateral_calc が写しと同時に計算する。§151)
    if (sl%sw%surf) then
      allocate(s%hload(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      s%load_epsr = sl%sw%epsr
    end if
  end if
  ! 地表—層1 の交換量の記録場(gwflow が書き (0) が読んでゼロ戻し。§47.5)
  if (sl%sw%exch) then
    allocate(s%fxsli(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(s%fxslo(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  ! 初期値は保存状態から始めるときは置かない(復元値が勝つ。gwflow の gw_sat0 と同じ
  ! 意味論。hgs0 は合計 hg にも加算するので、置くと復元した hg に初期の塩水が二重に
  ! 足されていた。developer.md §149.1)。判定は namelist 由来で全ランク同一
  if (p%f_state_restore <= 0) then
    if (len_trim(fn_salt_hss0) > 0) then
      call read_map_scatter(p, g, fn_salt_hss0, s%hss, "salt_hss0")
    else if (salt_hss0 > 0.0) then
      s%hss(:,:) = salt_hss0
    end if
    if (len_trim(fn_salt_hgs0) > 0) then
      call read_map_scatter(p, g, fn_salt_hgs0, s%hgs, "salt_hgs0")
    else if (salt_hgs0 > 0.0) then
      s%hgs(:,:) = salt_hgs0
    end if
  else if (len_trim(fn_salt_hss0) > 0 .or. len_trim(fn_salt_hgs0) > 0 &
           .or. salt_hss0 > 0.0 .or. salt_hgs0 > 0.0) then
    call par_info("saltwater: salt_hss0 / salt_hgs0 are not used when restoring " &
                  // "(the saved state is used)")
  end if
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (g%x(i,j) <= 0) then
        s%hss(i,j) = 0.0
        s%hgs(i,j) = 0.0
        cycle
      end if
      if (g%sw(i,j) > 0) then
        s%hss(i,j) = s%h(i,j)          ! 海域セルは常に全塩水
        s%hgs(i,j) = 0.0
        cycle
      end if
      s%hss(i,j) = min(s%hss(i,j), s%h(i,j))
      if (s%hgs(i,j) > 0.0) s%hg(i,j) = s%hg(i,j) + s%hgs(i,j)
    end do
  end do

  ! --- 地下塩水 zone の安定条件(静的検査。§47) ---
  ! 塩水 zone 流束の水頭感度は (1+ε)/sy(∇η と ε∇ζ の和)、厚さ上界は
  ! max(sd)。層1側方の検査と同型で、地下水の実効刻み s%gw_dts(側方流と
  ! 同じステップに同じ刻みで実行する。§47.7)を検査する
  if (sl%sw%gw) then
    sdmax(1) = 0.0
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        sdmax(1) = max(sdmax(1), s%sd(i,j))
      end do
    end do
    call par_allreduce_max(sdmax)
    sum_ldr = 0.0
    do i = 1, 8
      sum_ldr = sum_ldr + sl%sw%wl(i) * sl%sw%rdr(i)
    end do
    if (sl%sw%ksh * sdmax(1) * sum_ldr > 0.0) then
      dt_lim = 0.5 * sl%sw%sy * g%dx * g%dy &
               / (sl%sw%ksh * (1.0 + sl%sw%epsr) * sdmax(1) * sum_ldr)
      write(msg,'(a,es10.3,a,es10.3,a)') "saltwater_gw: dt limit = ", dt_lim, &
                                         " s (dts = ", s%gw_dts, " s)"
      call par_info(trim(msg))
      if (s%gw_dts > dt_lim) then
        call par_stop("saltwater_gw: dt exceeds the explicit stability limit " &
                      // "(reduce dt/dt_gwflow or K_sh)")
      end if
    end if
  end if

  ! --- リスタート ---
  if (p%f_state_restore > 0) call restore_state(p, g, s)

  ! --- 地表移流フックの有効化(swflow init より前に立てる契約) ---
  s%salt_active = sl%sw%surf
  s%salt_alpha = salt_alpha
  s%salt_struct = f_salt_struct

  ! --- 台帳(§146): 系外との出入りの記録場(swflow_enc・boundary_h・m_gwflow_pump が書く)と
  !     累積の行部分和、salt.csv。累積は保存しない(再開すると 0 から) ---
  allocate(s%hssx(dcp%js:dcp%je, 1:8), source = 0.0_real64)
  allocate(sl%sw%vrow(dcp%js:dcp%je, 1:nled), source = 0.0_real64)
  if (is_root) then
    call sysdep_mkdir(p%dir_result)
    open(newunit=sl%sw%un, file=trim(p%dir_result)//"/salt.csv", status='replace')
    write(sl%sw%un, '(a)') "time_s,vol_surf_m3,vol_gw_m3,in_sea_m3,out_sea_m3,in_edge_m3,out_edge_m3," &
      //"out_stage_m3,infil_m3,seep_m3,in_sea_gw_m3,out_sea_gw_m3,out_pump_m3,out_struct_m3," &
      //"lost_surf_m3,lost_gw_m3,gvadj_m3"
  end if

  sl%sw%initialized = .true.
  sl%enabled = .true.
  sl%initialized = .true.
  if (f_salt_struct == 1) then
    call par_info("saltwater: structures and sinks carry the surface salt layer (f_salt_struct=1: bottom layer first)")
  else if (f_salt_struct == 2) then
    call par_info("saltwater: structures and sinks carry the surface salt layer (f_salt_struct=2: by mixing ratio)")
  end if
  if (sl%sw%exch_mix) then
    call par_info("saltwater: surface-aquifer salt partition enabled (f_salt_exch=2: seepage by mixing ratio)")
  else if (sl%sw%exch) then
    call par_info("saltwater: surface-aquifer salt partition enabled (f_salt_exch=1)")
  end if
  call par_info("saltwater two-fluid (fresh/salt) layers enabled")
end subroutine


!----------------------------------------------------------------------
! rank0 が全域マップを読み par_scatter_cell で帯+ハロへ配布する(方式2)
!----------------------------------------------------------------------
subroutine read_map_scatter(p, g, fn, a, label)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  character(len=*), intent(in) :: fn
  real, intent(inout) :: a(dcp%ish:, dcp%jsh:)
  character(len=*), intent(in) :: label
  real, allocatable :: wk(:,:)
  real :: dum(1,1)
  character(:), allocatable :: fname
  integer :: i, j
  character(len=1024) :: msg

  fname = trim(p%dir_data) // "/" // trim(fn)
  call par_info(" reading " // fname)
  if (is_root) then
    allocate(wk(1:g%nx, 1:g%ny), source = 0.0)
    call fileio_read_matrix(fname, g%nx, g%ny, wk, p%f_input_mode)
    call par_scatter_cell(wk, a)
  else
    call par_scatter_cell(dum, a)
  end if
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (g%x(i,j) <= 0) cycle
      if (a(i,j) < 0.0) then
        write(msg,'(a,2i7,es12.4)') "saltwater: negative " // label // " at", &
                                    i, j, a(i,j)
        call par_stop(trim(msg))
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 淡塩2層の計算(毎ステップ。ヘッダの (1)〜(5) の順で固定)
!----------------------------------------------------------------------
subroutine m_saltwater_calc(sl, p, g, s, it)
  type(t_saltwater), intent(inout) :: sl
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: it
  integer :: i, j
  real(real64) :: acell

  if (.not. sl%enabled) return
  if (it < 0) continue  ! 引数未使用の警告を抑制
  acell = real(g%dx, real64) * real(g%dy, real64)

  ! 台帳(§146): このステップの系外との出入りの記録場(浅水流の輸送・水位規定セル・構造物・
  ! 井戸が書いた行部分和)を累積へ移してゼロに戻す
  do j = dcp%js, dcp%je
    sl%sw%vrow(j,1) = sl%sw%vrow(j,1) + s%hssx(j,7)
    sl%sw%vrow(j,2) = sl%sw%vrow(j,2) + s%hssx(j,1)
    sl%sw%vrow(j,3) = sl%sw%vrow(j,3) + s%hssx(j,3)
    sl%sw%vrow(j,4) = sl%sw%vrow(j,4) + s%hssx(j,2)
    sl%sw%vrow(j,5) = sl%sw%vrow(j,5) + (s%hssx(j,4) - s%hssx(j,5))
    sl%sw%vrow(j,10) = sl%sw%vrow(j,10) + s%hssx(j,8)
    sl%sw%vrow(j,11) = sl%sw%vrow(j,11) + s%hssx(j,6)
  end do
  s%hssx(:,:) = 0.0_real64

  ! (0) 地表→層1 の浸透の淡塩配分(セル局所。ハロ不要)
  if (sl%sw%exch) call infiltration_partition(sl, g, s)

  ! (1) 整合クランプ(乾燥・蒸発等が h を hss より下げた場合の解消)。消えた体積は台帳の
  !     lost_surf に数える(§146)
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, g, s, sl, acell)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%hss(i,j) > s%h(i,j)) then
        sl%sw%vrow(j,12) = sl%sw%vrow(j,12) + real(s%hss(i,j) - max(s%h(i,j), 0.0), real64) &
                           * real(s%gv(i,j), real64) * real(wfr_of(s, i, j), real64) * acell
        s%hss(i,j) = max(s%h(i,j), 0.0)
      end if
    end do
  end do
  !$omp end parallel do

  ! ステップ頭のハロ交換(h は swflow のステップ頭交換の後に gwflow 等が
  ! 帯のみ更新しているため、ここで再交換する。z は swflow 交換済み)
  call par_halo_cell(s%h)
  if (sl%sw%gw) then
    call par_halo_cell(s%hg)
    call par_halo_cell(s%hgs)
  end if

  ! (2) 地表の底層重力流(適応サブサイクリング。hss のハロは
  !     サブサイクルごとに内部で交換する)
  if (sl%sw%surf) call surf_gravity_current(sl, g, s, p%dt)

  ! (3) 地下の塩水 zone 側方流+(4) 海側境界。側方流が走ったステップだけ、
  !     その実効刻みで(dt_gwflow > dt でも合計と同期する。§47.7)
  if (sl%sw%gw .and. s%gw_lat_done) then
    call gw_salt_zone(sl, g, s, s%gw_dts)
    call gw_sea_exchange(sl, g, s, s%gw_dts)
    s%gw_lat_done = .false.
  end if

  ! (5) 海域セルの hss 維持(次ステップの移流フックの風上濃度用。
  !     潮位更新に対して 1 ステップ遅れ = ヘッダ参照)
  if (sl%sw%surf) then
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, g, s)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) s%hss(i,j) = s%h(i,j)
      end do
    end do
    !$omp end parallel do
  end if
end subroutine


!----------------------------------------------------------------------
! 地表の底層重力流(拡散型 1 方程式。交換流なので h には触れない)
!   Φs = (z + h) + ε(z + hss)。流束は Manning 型
!     q = (1/n_i)·hse^{5/3}·sqrt(|ΔΦ|·rdr)·sign·wl(|ΔΦ| < eps_h は線形化)
!   安定条件は ∂Φ/∂hss = ε の線形化枝で評価し、適応サブサイクリング
!   (分割数は hss 最大値の allreduce から全ランク同一に決める)
!   家屋の空隙率(fn_gv)・サブグリッド河道幅(fn_width)のセルは、水の連続式と同じ規則で数える:
!   辺の流量に辺の倍率(空隙率の通過率 gv_edge × 河道—河道の辺の幅キャップ
!   chn_width_cap)を掛け、セルの塩水層の厚さの変化は 流量 × Δt / (A·gv·wfrac)
!   (空隙の柱・河道の平面)。安定条件の係数には 辺の倍率 ÷ セルの平面の率 の最大を
!   掛ける(§148.8・§148.9)
!----------------------------------------------------------------------
subroutine surf_gravity_current(sl, g, s, dts)
  type(t_saltwater), intent(inout) :: sl
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt, isub, nsub, jlo, jhi, jr1, jr2
  real :: hmax(2), sum_fac, dcoef, dt_lim, dtsub
  real :: pc, pn, zc, zn, hup, hse, dp, gq, dh_up, dh_rcv, cap_rcv, dhg
  real :: zsill, zbup, qin, gup, grc, dhin
  logical :: scaled, gva
  character(len=256) :: msg

  ! --- 分割数(全ランク同一。hss=0 なら何もしない) ---
  !     hmax(2) は家屋の空隙率・河道幅のときの安定条件の係数(辺の倍率 ÷ セルの平面の率
  !     の最大)。乾いたセル(h ≤ eps)を含む辺は数えない(重力流は h を変えず、乾いた
  !     セルの辺には受け側の容量の制限で流れが立たない。細い河道のセルと乾いた堤内地の
  !     辺で分割数を増やさない。§148.9)
  gva = s%gv_gw .or. chn%have_width
  hmax(:) = 0.0
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      hmax(1) = max(hmax(1), s%hss(i,j))
      if (gva .and. s%h(i,j) > sl%sw%eps) then
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) <= 0) cycle
          if (g%sw(in,jn) > 0) cycle
          if (s%h(in,jn) <= sl%sw%eps) cycle
          hmax(2) = max(hmax(2), gc_edge_fac(s, g, i, j, in, jn) / gc_plan_fac(s, i, j))
        end do
      end if
    end do
  end do
  call par_allreduce_max(hmax)
  if (hmax(1) <= sl%sw%eps) return
  sum_fac = 0.0
  do k = 1, 8
    sum_fac = sum_fac + sl%sw%wl(k) * sqrt(sl%sw%rdr(k) / sl%sw%eps_h)
  end do
  dcoef = sl%sw%epsr * sl%sw%rni * hmax(1)**(5.0/3.0) * sum_fac * sl%sw%ainv
  if (gva) dcoef = dcoef * hmax(2)
  nsub = 1
  if (dcoef > 0.0) then
    dt_lim = 0.5 / dcoef
    nsub = max(1, ceiling(dts / dt_lim))
  end if
  if (nsub > sl%sw%nsubmax) then
    write(msg,'(a,i8,a,i8,a)') "saltwater_surf: required subcycles ", nsub, &
                               " exceed salt_nsubmax ", sl%sw%nsubmax, &
                               " (reduce dt, increase salt_ni/salt_eps_h or raise salt_nsubmax)"
    call par_stop(trim(msg))
  end if
  dtsub = dts / nsub

  do isub = 1, nsub
    call par_halo_cell(s%hss)

    ! --- ループ1: エッジ流量(書き手はハロ行まで冗長計算) ---
    !     連続式(ループ2)が読むのは行 js..je+1 が持つエッジ。受け側のセルごとの上限
    !     (ループ1b)が行 js−1..je+1 のセルの流入の合計を数えるので、そのセルを囲むエッジ =
    !     行 js−1..je+2 が持つエッジまで計算する(読むのは行 js−2..je+2 = ハロ 2 行の範囲。
    !     全域端でクリップ)
    jt = min(dcp%je + 1, dcp%jeh)
    jlo = max(dcp%js - 1, dcp%jsh)
    jhi = min(dcp%je + 2, dcp%jeh)
    !$omp parallel do schedule(static) &
    !$omp   private(i, j, k, in, jn, pc, pn, zc, zn, hup, hse, dp, gq, dh_up, dh_rcv, cap_rcv, &
    !$omp           zsill, zbup, gup, grc) &
    !$omp   default(none) shared(jlo, jhi, g, s, sl, gva, dtsub)
    do j = jlo, jhi
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        zc = s%z(i,j) + s%hss(i,j)
        pc = (s%z(i,j) + s%h(i,j)) + sl%sw%epsr * zc
        do k = 1, 4
          in = i + din(k)
          jn = j + djn(k)
          gq = 0.0
          if (g%sw(i,j) <= 0 .and. g%x(in,jn) > 0) then
            if (g%sw(in,jn) <= 0) then
              if (s%hss(i,j) > sl%sw%eps .or. s%hss(in,jn) > sl%sw%eps) then
                zn = s%z(in,jn) + s%hss(in,jn)
                pn = (s%z(in,jn) + s%h(in,jn)) + sl%sw%epsr * zn
                if (pc /= pn) then
                  if (pc > pn) then
                    hup = s%hss(i,j)
                    zbup = s%z(i,j)
                  else
                    hup = s%hss(in,jn)
                    zbup = s%z(in,jn)
                  end if
                  ! 越えられるのは上流側の塩水層のうち敷居(edge_sill)より上の部分だけ
                  ! (§47.8)。敷居が上流側の河床より高いときだけ削るので、平坦・下り勾配の
                  ! エッジは従来と同値
                  zsill = edge_sill(g, s%z(i,j), s%z(in,jn), i, j, in, jn)
                  if (zsill > zbup) hup = max(hup - (zsill - zbup), 0.0)
                  if (wall_closed(i, j, in, jn)) hup = 0.0        ! 浅水流が閉じる辺は重力流も通さない(§203)
                  if (hup > sl%sw%eps) then
                    hse = min(0.5 * (s%hss(i,j) + s%hss(in,jn)), hup)
                    dp = pc - pn
                    if (abs(dp) >= sl%sw%eps_h) then
                      gq = sl%sw%rni * hse**(5.0/3.0) &
                           * sign(sqrt(abs(dp) * sl%sw%rdr(k)), dp) * sl%sw%wl(k)
                    else
                      gq = sl%sw%rni * hse**(5.0/3.0) &
                           * dp * sqrt(sl%sw%rdr(k) / sl%sw%eps_h) * sl%sw%wl(k)
                    end if
                    ! 過大流出の抑制(上流側)と受け側容量(hss <= h)の制限
                    if (gva) then
                      ! 家屋の空隙率・河道幅: 辺の流量に辺の倍率を掛け、厚さの変化は
                      ! 送り側・受け側のセルの平面(gv·wfrac)で数える(§148.8・§148.9)
                      gq = gq * gc_edge_fac(s, g, i, j, in, jn)
                      if (gq > 0.0) then
                        gup = gc_plan_fac(s, i, j)
                        grc = gc_plan_fac(s, in, jn)
                      else
                        gup = gc_plan_fac(s, in, jn)
                        grc = gc_plan_fac(s, i, j)
                      end if
                      dh_up = abs(gq) * dtsub * sl%sw%ainv / gup
                      if (hup - dh_up <= sl%sw%eps) then
                        gq = gq * (max(hup - sl%sw%eps, 0.0) / dh_up)
                      end if
                      if (gq > 0.0) then
                        cap_rcv = max(s%h(in,jn) - s%hss(in,jn), 0.0)
                      else
                        cap_rcv = max(s%h(i,j) - s%hss(i,j), 0.0)
                      end if
                      dh_rcv = abs(gq) * dtsub * sl%sw%ainv / grc
                      if (dh_rcv > cap_rcv) then
                        gq = gq * (cap_rcv / dh_rcv)
                      end if
                    else
                      dh_up = abs(gq) * dtsub * sl%sw%ainv
                      if (hup - dh_up <= sl%sw%eps) then
                        gq = gq * (max(hup - sl%sw%eps, 0.0) / dh_up)
                        dh_up = abs(gq) * dtsub * sl%sw%ainv
                      end if
                      if (gq > 0.0) then
                        cap_rcv = max(s%h(in,jn) - s%hss(in,jn), 0.0)
                      else
                        cap_rcv = max(s%h(i,j) - s%hss(i,j), 0.0)
                      end if
                      dh_rcv = abs(gq) * dtsub * sl%sw%ainv
                      if (dh_rcv > cap_rcv) then
                        gq = gq * (cap_rcv / dh_rcv)
                      end if
                    end if
                  end if
                end if
              end if
            end if
          end if
          sl%sw%qs(k, i+die(k), j+dje(k)) = gq
        end do
      end do
    end do
    !$omp end parallel do

    ! --- ループ1b: 受け側のセルごとの上限(§146.5) ---
    !     上のエッジごとの制限は、1 本のエッジの流入を受け側の空き容量 h − hss までに
    !     抑えるだけで、複数のエッジから同時に入ると合計が空き容量を超える。超えた分は次の
    !     ステップの整合クランプ(m_saltwater_calc の (1))で消え、送り側には不足が残る
    !     (全層が塩水の水が水面勾配を持つとき、丸めの大きさの不足がステップごとに増えて
    !     塩水が失われた)。受け側のセルごとに流入の合計を数え、空き容量を超えるセルへの
    !     流入を同じ倍率で縮める。超えるセルがなければ流量は変えない(従来とビット一致)。
    !     倍率は行 js−1..je+1 のセルについて求める(ハロ行のセルの倍率は、その行を担当する
    !     ランクと同じ値・同じ演算順になる)
    jr1 = max(dcp%js - 1, dcp%jsh)
    jr2 = min(dcp%je + 1, dcp%jeh)
    scaled = .false.
    !$omp parallel do schedule(static) private(i, j, k, qin, cap_rcv, dhin) reduction(.or.:scaled) &
    !$omp   default(none) shared(jr1, jr2, g, sl, s, gva, dtsub)
    do j = jr1, jr2
      do i = g%wx(1,j), g%wx(2,j)
        sl%sw%frc(i,j) = 1.0
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        qin = 0.0
        do k = 1, 8
          qin = qin + max(-sign_e(k) * sl%sw%qs(ke(k), i+die(k), j+dje(k)), 0.0)
        end do
        if (qin <= 0.0) cycle
        cap_rcv = max(s%h(i,j) - s%hss(i,j), 0.0)
        if (gva) then
          dhin = qin * dtsub * sl%sw%ainv / gc_plan_fac(s, i, j)   ! 空隙の柱・河道の平面の厚さ(§148.8・§148.9)
          if (dhin > cap_rcv) then
            sl%sw%frc(i,j) = cap_rcv / dhin
            scaled = .true.
          end if
        else if (qin * dtsub * sl%sw%ainv > cap_rcv) then
          sl%sw%frc(i,j) = cap_rcv / (qin * dtsub * sl%sw%ainv)
          scaled = .true.
        end if
      end do
    end do
    !$omp end parallel do
    if (scaled) then
      ! エッジの受け側(流れの向きの先)の倍率を掛ける。連続式が読む行 js..je+1 のエッジだけ
      !$omp parallel do schedule(static) private(i, j, k, in, jn, gq) &
      !$omp   default(none) shared(dcp, jt, g, sl)
      do j = dcp%js, jt
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0) cycle
          do k = 1, 4
            gq = sl%sw%qs(k, i+die(k), j+dje(k))
            if (gq > 0.0) then
              in = i + din(k)
              jn = j + djn(k)
              if (sl%sw%frc(in,jn) < 1.0) sl%sw%qs(k, i+die(k), j+dje(k)) = gq * sl%sw%frc(in,jn)
            else if (gq < 0.0) then
              if (sl%sw%frc(i,j) < 1.0) sl%sw%qs(k, i+die(k), j+dje(k)) = gq * sl%sw%frc(i,j)
            end if
          end do
        end do
      end do
      !$omp end parallel do
    end if

    ! --- ループ2: 連続式(発散)。h は不変(交換流) ---
    !$omp parallel do schedule(static) private(i, j, k, dhg) &
    !$omp   default(none) shared(dcp, g, sl, gva, s, dtsub)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        dhg = 0.0
        do k = 1, 8
          dhg = dhg + sign_e(k) * sl%sw%qs(ke(k), i+die(k), j+dje(k))
        end do
        if (gva) then
          s%hss(i,j) = s%hss(i,j) - dhg * dtsub * sl%sw%ainv / gc_plan_fac(s, i, j)   ! §148.8・§148.9
        else
          s%hss(i,j) = s%hss(i,j) - dhg * dtsub * sl%sw%ainv
        end if
      end do
    end do
    !$omp end parallel do
  end do
end subroutine


!----------------------------------------------------------------------
! 辺 (i,j)-(in,jn) の敷居の標高 (m): 両セルの地盤 zc・zn の高い方。河道と堤内地の境は堤防の天端(河道のセルが持つ
! g%zbank)、海側と陸の境は海岸堤防の天端(陸のセルが持つ g%zswall)でも上げる(浅水流の壁と同じセル対の取り方。§47.8)。
! 河道のセルと海域マスクのセルの間(河口)には堤防がない。確保されていなければ壁なし。破堤で下がった天端は見ない
!----------------------------------------------------------------------
pure real function edge_sill(g, zc, zn, i, j, in, jn) result(zsill)
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: zc, zn
  integer, intent(in) :: i, j, in, jn
  zsill = max(zc, zn)
  if (allocated(g%zbank) .and. g%sw(i,j) <= 0 .and. g%sw(in,jn) <= 0) then
    if (g%rw(i,j) > 0 .and. g%rw(in,jn) <= 0) then
      if (g%zbank(i,j) > zbank_min) zsill = max(zsill, g%zbank(i,j))
    else if (g%rw(in,jn) > 0 .and. g%rw(i,j) <= 0) then
      if (g%zbank(in,jn) > zbank_min) zsill = max(zsill, g%zbank(in,jn))
    end if
  end if
  if (allocated(g%zswall)) then
    if (g%ssw(i,j) > 0 .and. g%ssw(in,jn) <= 0) then
      if (g%zswall(in,jn) > zbank_min) zsill = max(zsill, g%zswall(in,jn))
    else if (g%ssw(in,jn) > 0 .and. g%ssw(i,j) <= 0) then
      if (g%zswall(i,j) > zbank_min) zsill = max(zsill, g%zswall(i,j))
    end if
  end if
end function


!----------------------------------------------------------------------
! 底層重力流の辺の倍率: 家屋の空隙率の通過率(gv_edge)× 河道—河道の辺の幅キャップ
! (chn_width_cap。浅水流の frw に重ねるのと同じ q)。どちらも無効なら 1(§148.8・§148.9)
!----------------------------------------------------------------------
real function gc_edge_fac(s, g, i, j, in, jn) result(f)
  type(t_state), intent(in) :: s
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j, in, jn
  f = 1.0
  if (s%gv_gw) f = gv_edge(s, i, j, in, jn)
  if (chn%have_width) f = f * chn_width_cap(g, i, j, in, jn)
end function

! 底層重力流のセルの平面の率 gv·wfrac(塩水層は家屋のあいだの空隙の柱で、河道幅のセルでは
! 河道の平面に載る。台帳の地表の体積 Σ hss·gv·wfrac·A の重みと同じ。§148.8・§148.9)
real function gc_plan_fac(s, i, j) result(f)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  f = s%gv(i,j) * wfr_of(s, i, j)
end function


!----------------------------------------------------------------------
! 地表→層1 の浸透の淡塩配分(ヘッダ (0)。§47.5)
!   浸透(s%fxsli。h 基底): 鋭利界面では河床に接するのは底層の塩水なので、
!   塩水から先に地下へ入れる(地下側は実効平面積率 af/gv で体積整合 =
!   鉛直モデルの hg 加算と同じ換算。家屋の空隙率のセルは af。§148.7)。
!   地下では即時入替規則で最下部に置く。
!   合計(h・hg)は gwflow が移し済みで、ここは内数の付け替えだけ
!----------------------------------------------------------------------
subroutine infiltration_partition(sl, g, s)
  type(t_saltwater), intent(inout) :: sl
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: fs
  real(real64) :: acell, vs, vg

  acell = real(g%dx, real64) * real(g%dy, real64)
  !$omp parallel do schedule(static) private(i, j, fs, vs, vg) &
  !$omp   default(none) shared(dcp, g, s, acell, sl)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%fxsli(i,j) > 0.0) then
        fs = min(s%fxsli(i,j), s%hss(i,j))
        if (fs > 0.0) then
          s%hss(i,j) = s%hss(i,j) - fs
          ! 断面形 σ のセルの浸透の記録は体積(矩形換算水深)なので、河道幅の
          ! 係数だけを掛ける(§26.2。鉛直モデルの hg 加算と同じ換算)
          if (s%gv_gw) then
            ! 家屋の空隙率(fn_gv)のセル: 地下の貯留はセルの面積あたりなので、減った地表の体積を
            ! セルの面積で割る(水の浸透と同じ換算。§148.7。gvadj は丸めの範囲で 0 になる)
            if (sect_cell(s, i, j)) then
              s%hgs(i,j) = s%hgs(i,j) + fs * wfr_of(s, i, j) * s%gv(i,j)
              vg = real(fs, real64) * real(wfr_of(s, i, j) * s%gv(i,j), real64) * acell
            else
              s%hgs(i,j) = s%hgs(i,j) + fs * s%af(i,j)
              vg = real(fs, real64) * real(s%af(i,j), real64) * acell
            end if
          else if (sect_cell(s, i, j)) then
            s%hgs(i,j) = s%hgs(i,j) + fs * wfr_of(s, i, j)
            vg = real(fs, real64) * real(wfr_of(s, i, j), real64) * acell
          else
            s%hgs(i,j) = s%hgs(i,j) + fs * (s%af(i,j) / s%gv(i,j))
            vg = real(fs, real64) * real(s%af(i,j) / s%gv(i,j), real64) * acell
          end if
          ! 台帳(§146): 地表の塩水層から出た体積と、換算の差(地下の側の増分 − 地表の側の減少)
          vs = real(fs, real64) * real(s%gv(i,j), real64) * real(wfr_of(s, i, j), real64) * acell
          sl%sw%vrow(j,6) = sl%sw%vrow(j,6) + vs
          sl%sw%vrow(j,14) = sl%sw%vrow(j,14) + (vg - vs)
        end if
        s%fxsli(i,j) = 0.0
      end if
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 地下の塩水 zone 側方流(完全加算方式。ヘッダ (a)(b))
!   η は lateral_core の層1定義と同一(z − sd + hg/sy。飽和セルは + h、地表と地下の
!   両方の塩水層が有効なら さらに + hload = ε·min(hss, h)。§151)で、
!   hg・h は側方流の直前の写し(s%hgsnap・s%hsnap)を使う(§47.7)。
!   ζ = z − sd + hgs/sy。qs = K·b_s·ΔΦs·rdr·wl(Φs = η + εζ)、
!   qb = K·b_s·ε·Δζ·rdr·wl(合計 hg への追加分)。制限は両者に同率適用。
!   f_salt_sill = 1 では、底の段で相手の底より下の塩水は通らない(ヘッダ (3)。§154)
!----------------------------------------------------------------------
subroutine gw_salt_zone(sl, g, s, dts)
  type(t_saltwater), intent(inout) :: sl
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt
  real :: bc, bn, etac, etan, zetac, zetan, psc, psn, bup, bse, btc, btn, btup
  real :: gqs, gqb, dh_up, r, dhs, dhb, capc, fx, fs, qcap, wle, ex, mv, dstep, lkb
  real :: lkw, gkw, zbe
  real :: rdn(1:4)
  real(real64) :: acell, vs
  logical :: do_bed, do_open, do_load, do_sill, stepped, do_leak, do_wall, do_wallw

  ! 河床交換能(f_gwbed。§16.5・§47.5): 河道・非河道間のエッジの塩水 zone 流束にも
  ! 側方流と同じ形の上限をかける。無効時は分岐に入らない
  do_bed = allocated(s%kbed)
  ! 漏水係数形(f_gwbed=2。§157): 上限の代わりに、合計(lateral_core)と同じ直列抵抗の
  ! 係数 λ/(λ + K_sh/d⊥) を qs・qb に掛ける(同じエッジの合計と同じ係数 = 比を保つ)
  do_leak = do_bed .and. allocated(s%kbleak)
  rdn(1:4) = sl%sw%rdr(1:4)
  rdn(1) = rdn(1) * sqrt(2.0)
  rdn(3) = rdn(3) * sqrt(2.0)
  ! 側方流の振り替え(f_gw_opening = 1。§16.6): 合計(lateral_core)と同じ有効通過幅を使う
  do_open = allocated(sl%sw%wlo)
  ! 薄い止水壁(f_gwwall = 1。§235。ヘッダ (3))。無効時は分岐に入らない
  do_wall = allocated(s%gwwlk)
  do_wallw = do_wall .and. allocated(s%gwwwl)
  ! 湛水の塩水層の重さ(§151): 合計(lateral_core)と同じ割増しを満杯なセルの水頭に足す
  do_load = allocated(s%hload)
  ! 帯水層の底の段の敷居(f_salt_sill = 1。§154。ヘッダ (3))。無効時は分岐に入らない
  do_sill = sl%sw%sill
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) &
  !$omp   private(i, j, k, in, jn, bc, bn, etac, etan, zetac, zetan, psc, psn, &
  !$omp           bup, bse, btc, btn, btup, gqs, gqb, dh_up, r, qcap, wle, dstep, stepped, lkb, lkw, gkw, zbe) &
  !$omp   default(none) shared(dcp, jt, g, s, sl, do_load, do_sill, do_open, do_bed, do_leak, rdn, dts, do_wall, do_wallw)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      bc = s%hgs(i,j) * sl%sw%syinv
      zetac = s%z(i,j) - s%sd(i,j) + bc
      ! 水頭は層1の側方流と同じ状態(直前の写し)で評価する(§47.7)
      etac = s%z(i,j) - s%sd(i,j) + s%hgsnap(i,j) * sl%sw%syinv
      if (s%hgsnap(i,j) >= s%sd(i,j) * sl%sw%sy) then
        etac = etac + s%hsnap(i,j)
        if (do_load) etac = etac + s%hload(i,j)
      end if
      psc = etac + sl%sw%epsr * zetac
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        gqs = 0.0
        gqb = 0.0
        if (g%sw(i,j) <= 0 .and. g%x(in,jn) > 0) then
          if (g%sw(in,jn) <= 0) then
            ! 乾燥判定は lateral_core と同じ飽和帯厚単位(柱状量単位だと
            ! sy 倍だけ保守的になり、前線で塩水輸送だけが削られて
            ! 見かけの淡水が残る系統誤差になる — 実検出 2026-08-18)
            bn = s%hgs(in,jn) * sl%sw%syinv
            if (bc > sl%sw%eps .or. bn > sl%sw%eps) then
              zetan = s%z(in,jn) - s%sd(in,jn) + bn
              etan = s%z(in,jn) - s%sd(in,jn) + s%hgsnap(in,jn) * sl%sw%syinv
              if (s%hgsnap(in,jn) >= s%sd(in,jn) * sl%sw%sy) then
                etan = etan + s%hsnap(in,jn)
                if (do_load) etan = etan + s%hload(in,jn)
              end if
              psn = etan + sl%sw%epsr * zetan
              if (psc /= psn) then
                ! 上流側(Φs の高い側)の塩水飽和帯厚
                if (psc > psn) then
                  bup = bc
                else
                  bup = bn
                end if
                ! 帯水層の底の段の敷居(f_salt_sill = 1。§154): 塩水の上流側の底が相手の底より
                ! 低いとき、通れるのは相手の底(高い方の底)より上の塩水だけ。以下の乾燥判定・
                ! 界面厚・過大流出の抑制は、高い方の底より上の塩水の厚さで行う
                stepped = .false.
                if (do_sill) then
                  if (psc > psn) then
                    dstep = (s%z(in,jn) - s%sd(in,jn)) - (s%z(i,j) - s%sd(i,j))
                  else
                    dstep = (s%z(i,j) - s%sd(i,j)) - (s%z(in,jn) - s%sd(in,jn))
                  end if
                  if (dstep > 0.0) then
                    bup = bup - dstep
                    stepped = .true.
                  end if
                end if
                if (bup > sl%sw%eps) then
                  ! 界面の塩水飽和帯厚。合計(lateral_core)と塩水が同じ向きに流れる
                  ! ときは、合計の界面飽和帯厚 h_e(写しの全厚の算術平均を上流側で
                  ! キャップ = lateral_core と同一)に上流側セルの塩水割合を掛ける =
                  ! セルから出る水はそのセルの組成(全層塩水のセルからは塩水だけが
                  ! 出る)。両側の塩水厚の平均を使うと、全層塩水のセルが淡水を含む
                  ! 隣へ流れるときに塩水の流束が合計より小さくなり、無いはずの淡水の
                  ! 流出を整合クランプが塩水で埋め合わせて塩水が消えた(§47.7)。
                  ! 逆向き(海水浸入の先端など、塩水が淡水流に逆らって入る)は両側の
                  ! 塩水厚の平均を上流側(Φs)でキャップする従来の形
                  btc = s%hgsnap(i,j) * sl%sw%syinv
                  btn = s%hgsnap(in,jn) * sl%sw%syinv
                  if (etac /= etan .and. ((etac > etan) .eqv. (psc > psn))) then
                    btup = merge(btc, btn, etac > etan)
                    bse = 0.0
                    if (stepped) then
                      ! 敷居: 合計の上流側は塩水の上流側と同じセルなので段差も同じ。合計の界面厚は
                      ! lateral_core と同じ(段を見ない)で、通る水の組成は上流側の高い方の底より上の
                      ! 水の組成(塩水は上で縮めた bup、全厚は btup − 段差)
                      if (btup - dstep > 0.0) bse = min(0.5 * (btc + btn), btup) * min(bup / (btup - dstep), 1.0)
                    else
                      if (btup > 0.0) bse = min(0.5 * (btc + btn), btup) * min(bup / btup, 1.0)
                    end if
                  else
                    bse = min(0.5 * (bc + bn), bup)
                  end if
                  wle = sl%sw%wl(k)
                  if (do_open) wle = sl%sw%wlo(k, i+die(k), j+dje(k))
                  if (do_wallw) wle = s%gwwwl(k, i+die(k), j+dje(k))
                  gqs = sl%sw%ksh * bse * (psc - psn) * sl%sw%rdr(k) * wle
                  gqb = sl%sw%ksh * bse * sl%sw%epsr * (zetac - zetan) * sl%sw%rdr(k) * wle
                  ! 薄い止水壁(§235): 合計(lateral_core)と同じ形の係数を、塩水の上流側の塩水の
                  ! 厚さで計算して掛ける(河床の漏水係数形も掛かるエッジでは 3 つの直列)
                  if (do_wall) then
                    lkw = s%gwwlk(k, i+die(k), j+dje(k))
                    if (lkw >= 0.0) then
                      gkw = sl%sw%ksh * rdn(k)
                      if (do_leak) then
                        if ((g%rw(i,j) > 0) .neqv. (g%rw(in,jn) > 0)) then
                          if (g%rw(i,j) > 0) then
                            lkb = s%kbleak(i,j)
                          else
                            lkb = s%kbleak(in,jn)
                          end if
                          if (lkb > 0.0) gkw = gkw * (lkb / (lkb + gkw))
                        end if
                      end if
                      zbe = max(s%z(i,j) - s%sd(i,j), s%z(in,jn) - s%sd(in,jn))
                      r = gw_wall_factor(lkw, s%gwwcr(k, i+die(k), j+dje(k)), zbe, merge(zetac, zetan, psc > psn), gkw)
                      gqs = gqs * r
                      gqb = gqb * r
                    end if
                  end if
                  ! 河床交換能による上限: |q_s| <= k_bed(河道側セル)·l_k·b_s,e
                  ! (界面の塩水飽和帯厚 = 塩水を運ぶ面の面積。lateral_core の
                  ! k_bed·l_k·h_e と同型)。qb にも同率を適用(zone 流束の成分)
                  if (do_bed) then
                    if ((g%rw(i,j) > 0) .neqv. (g%rw(in,jn) > 0)) then
                      if (do_leak) then
                        ! 漏水係数形(§157): 合計と同じ直列抵抗の係数(λ = 0 は不透)
                        if (g%rw(i,j) > 0) then
                          lkb = s%kbleak(i,j)
                        else
                          lkb = s%kbleak(in,jn)
                        end if
                        if (lkb > 0.0) then
                          r = lkb / (lkb + sl%sw%ksh * rdn(k))
                          gqs = gqs * r
                          gqb = gqb * r
                        else if (lkb >= 0.0) then
                          gqs = 0.0
                          gqb = 0.0
                        end if
                      else
                        if (g%rw(i,j) > 0) then
                          qcap = s%kbed(i,j) * wle * bse
                        else
                          qcap = s%kbed(in,jn) * wle * bse
                        end if
                        if (qcap >= 0.0 .and. abs(gqs) > qcap) then
                          r = qcap / abs(gqs)
                          gqs = gqs * r
                          gqb = gqb * r
                        end if
                      end if
                    end if
                  end if
                  ! 過大流出の抑制(上流側。厚さ単位 = lateral_core と同一)。
                  ! 同率を qb にも適用(zone 流束の成分なので一体で縮小)
                  dh_up = abs(gqs) * dts * sl%sw%ainv * sl%sw%syinv
                  if (bup - dh_up <= sl%sw%eps) then
                    r = max(bup - sl%sw%eps, 0.0) / dh_up
                    gqs = gqs * r
                    gqb = gqb * r
                  end if
                end if
              end if
            end if
          end if
        end if
        sl%sw%qs(k, i+die(k), j+dje(k)) = gqs
        sl%sw%qb(k, i+die(k), j+dje(k)) = gqb
      end do
    end do
  end do
  !$omp end parallel do

  ! --- ループ2: 発散+容量超過の湧出(層1の規則)+整合クランプ ---
  acell = real(g%dx, real64) * real(g%dy, real64)
  !$omp parallel do schedule(static) private(i, j, k, dhs, dhb, capc, fx, fs, vs, ex, mv) &
  !$omp   default(none) shared(dcp, g, sl, s, dts, acell)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dhs = 0.0
      dhb = 0.0
      do k = 1, 8
        dhs = dhs + sign_e(k) * sl%sw%qs(ke(k), i+die(k), j+dje(k))
        dhb = dhb + sign_e(k) * sl%sw%qb(ke(k), i+die(k), j+dje(k))
      end do
      s%hgs(i,j) = s%hgs(i,j) - dhs * dts * sl%sw%ainv
      s%hg(i,j) = s%hg(i,j) - dhb * dts * sl%sw%ainv
      ! 容量超過は地表へ湧出(層1の既存規則と同じ)
      capc = s%sd(i,j) * sl%sw%sy
      fx = 0.0
      if (s%hg(i,j) > capc) then
        fx = s%hg(i,j) - capc
        s%hg(i,j) = capc
        ! 地表は河道幅セルで河道の平面に載る(体積を保つ換算。§26.1)。
        ! 断面形 σ のセルは体積(矩形換算水深)で足す(§26.2。底層 hss は
        ! 元々体積の単位なので下の配分はそのまま)
        if (sect_cell(s, i, j)) then
          call sect_add_vh(s, i, j, fx * gw_to_h(s, i, j))
        else
          s%h(i,j) = s%h(i,j) + fx * gw_to_h(s, i, j)
        end if
        s%e(i,j) = s%z(i,j) + s%h(i,j)
      end if
      ! 湧出の淡塩配分(f_salt_exch=1。ヘッダ (3)・§47.5): このステップの湧出
      ! (側方流が記録した分+上の分)を上限に、淡水で足りなかった分 =
      ! hg を超えた hgs を地表の底層へ移す(上限は層2への浸透・蒸発による
      ! 減少と区別するため)。f_salt_exch=2 は湧出量に湧出前の塩水の割合
      ! hgs/(hg + 湧出量) を掛けた分を移す(混合して湧く = 下限側の感度ケース。
      ! §47.9)。無効時は合計のみ動き、超過は下のクランプが消す
      if (sl%sw%exch) then
        if (sl%sw%exch_mix) then
          fx = s%fxslo(i,j) + fx
          fs = 0.0
          if (fx > 0.0 .and. s%hgs(i,j) > 0.0) then
            fs = fx * min(s%hgs(i,j) / (s%hg(i,j) + fx), 1.0)
          end if
        else
          fs = min(s%fxslo(i,j) + fx, max(s%hgs(i,j) - s%hg(i,j), 0.0))
        end if
        if (fs > 0.0) then
          s%hgs(i,j) = s%hgs(i,j) - fs
          s%hss(i,j) = s%hss(i,j) + fs * gw_to_h(s, i, j)   ! 地表の底層も河道の平面(§26.1)
          ! 台帳(§146): 地表の塩水層へ入った体積と、換算の差(地表の側の増分 − 地下の側の減少)
          vs = real(fs * gw_to_h(s, i, j), real64) * real(s%gv(i,j), real64) &
               * real(wfr_of(s, i, j), real64) * acell
          sl%sw%vrow(j,7) = sl%sw%vrow(j,7) + vs
          sl%sw%vrow(j,14) = sl%sw%vrow(j,14) + (vs - real(fs, real64) * acell)
        end if
        s%fxslo(i,j) = 0.0
      end if
      ! 整合クランプ。変えた体積は台帳の lost_gw に数える(負値の切り上げは負の損失。§146)
      if (s%hgs(i,j) < 0.0) then
        sl%sw%vrow(j,13) = sl%sw%vrow(j,13) + real(s%hgs(i,j), real64) * acell
        s%hgs(i,j) = 0.0
      end if
      if (s%hgs(i,j) > s%hg(i,j)) then
        ! 井戸が汲んだ水(汲んだ時点で淡水と数えた分 s%gwpf)を、側方から入った塩水が
        ! 埋めた分は、井戸が汲んだ塩水として out_pump に数える。残りが lost_gw(状態の
        ! 変え方は同じ。§146.1)
        ex = s%hgs(i,j) - s%hg(i,j)
        mv = min(ex, s%gwpf(i,j))
        sl%sw%vrow(j,10) = sl%sw%vrow(j,10) + real(mv, real64) * acell
        sl%sw%vrow(j,13) = sl%sw%vrow(j,13) + real(ex - mv, real64) * acell
        s%hgs(i,j) = s%hg(i,j)
      end if
      s%gwpf(i,j) = 0.0
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 地下の海側境界(規定水頭の交換。owner-compute のセル局所処理)
!   海域セル = 全塩水・水位 = 潮位(s%e)。塩水は双方向(hg と hgs を
!   同時更新)、淡水は流出のみ。行き過ぎ防止に等化量で制限する。
!   界面厚は両側の平均を上流側でキャップ(淡水は 0.5·bf。§149.2)。
!   写しで土層が満杯のセルの陸側の水頭は gw_salt_zone と同じ写し(hgsnap・hsnap)で評価する(§149.6)
!   湛水深を水頭に含めるセルには、湛水の塩水層の重さ hload も足す(§151)
!   薄い止水壁が海のセルとの境に立つときは、塩水と淡水にそれぞれ壁の係数を掛ける(§235)
!----------------------------------------------------------------------
subroutine gw_sea_exchange(sl, g, s, dts)
  type(t_saltwater), intent(inout) :: sl
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn
  real :: base, bc, bsea, bse, zetac, etac, etasea, psc, pssea, capc
  real :: fx, bf
  real :: lkw, crw, zbf
  real :: rdn(1:8)
  real(real64) :: acell
  logical :: do_load, do_wall

  acell = real(g%dx, real64) * real(g%dy, real64)
  ! 湛水の塩水層の重さ(地表と地下の両方の塩水層が有効なとき。§151)
  do_load = allocated(s%hload)
  ! 薄い止水壁(f_gwwall = 1。§235)。rdn(k) = 界面の法線方向の格子間隔の逆数(gw_salt_zone と同じ)
  do_wall = allocated(s%gwwlk)
  rdn(1:8) = sl%sw%rdr(1:8)
  rdn([1, 3, 6, 8]) = rdn([1, 3, 6, 8]) * sqrt(2.0)
  !$omp parallel do schedule(static) &
  !$omp   private(i, j, k, in, jn, base, bc, bsea, bse, zetac, etac, etasea, &
  !$omp           psc, pssea, capc, fx, bf, lkw, crw, zbf) &
  !$omp   default(none) shared(dcp, g, s, sl, do_load, dts, acell, do_wall, rdn)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) cycle
        if (g%sw(in,jn) <= 0) cycle
        ! --- 海域セルとの交換(セル局所。複数の海隣接は k 順に直列) ---
        etasea = s%z(in,jn) + s%h(in,jn)              ! 潮位(m_tide が強制)
        base = s%z(i,j) - s%sd(i,j)                   ! 陸側の帯水層底
        if (etasea <= base) cycle                     ! 海が底より低い = 無接続
        capc = s%sd(i,j) * sl%sw%sy
        bc = s%hgs(i,j) * sl%sw%syinv
        zetac = base + bc
        ! 写し(層1の側方流の直前の状態。§47.7)で土層が満杯のセル(湛水深を水頭に含む = 湧水のある
        ! 海岸など)は、水頭を塩水 zone の側方流(gw_salt_zone)と同じ写しで評価する。2026-11-30 までは
        ! 今の状態で評価していて、側方流の後に浮力の項で hg が下がると満杯でなくなり、水頭から湛水深が
        ! 落ちて、同じセルの水頭が側方流と海側境界で食い違った。そのため塩水が海から入って内陸へ
        ! 流れ続け、内陸の界面が Ghyben–Herzberg の関係より 0.1〜0.2 m 高く出ていた。満杯でないセルは
        ! 今の状態のまま(すべてのセルを写しで評価すると、塩水が静止した精度の低い準定常に長くとどまり、
        ! 丸めの誤差から移行する時刻が計算機に依存した。§149.6)
        ! 湛水深を水頭に含めるときは、湛水の底の塩水層の重さ hload = ε·min(hss, h)(写しと同時に
        ! 計算した値)も足す。海側の Φs は水柱がすべて塩水(hss = h)の場合に当たり、陸側の湛水を
        ! 淡水として数えると、同じ水位でも海側が ε·hss 高く出て、計算する海の下へ塩水が入り続けた
        ! (例題 estuary_barrage で 0.11 m³/s。§151)
        if (s%hgsnap(i,j) >= capc) then
          etac = base + s%hgsnap(i,j) * sl%sw%syinv + s%hsnap(i,j)
          if (do_load) etac = etac + s%hload(i,j)
        else
          etac = base + s%hg(i,j) * sl%sw%syinv
          if (s%hg(i,j) >= capc) then
            etac = etac + s%h(i,j)
            if (do_load) etac = etac + s%hload(i,j)
          end if
        end if
        psc = etac + sl%sw%epsr * zetac
        pssea = (1.0 + sl%sw%epsr) * etasea              ! 海側 Φs(ζ_sea = η_sea)
        bsea = etasea - base                          ! 海側の塩水飽和厚
        ! 薄い止水壁(§235)の漏水係数と天端(負 = 壁なし)
        lkw = -1.0
        crw = 0.0
        if (do_wall) then
          lkw = s%gwwlk(ke(k), i+die(k), j+dje(k))
          crw = s%gwwcr(ke(k), i+die(k), j+dje(k))
        end if
        ! 塩水交換(流入正)。界面厚は算術平均を上流側でキャップ
        if (pssea /= psc) then
          if (pssea > psc) then
            bse = min(0.5 * (bc + bsea), bsea)
          else
            bse = min(0.5 * (bc + bsea), bc)
          end if
          if (bse > 0.0) then
            fx = sl%sw%ksh * bse * (pssea - psc) * sl%sw%rdr(k) * sl%sw%wl(k) * dts * sl%sw%ainv
            ! 壁: 上流側(海なら潮位、陸なら界面)より下の塩水のうち、天端より下の割合に抵抗を掛ける
            if (lkw >= 0.0) then
              fx = fx * gw_wall_factor(lkw, crw, base, merge(etasea, zetac, pssea > psc), sl%sw%ksh * rdn(k))
            end if
            ! 等化量・在庫・容量の制限
            fx = sign(min(abs(fx), abs(pssea - psc) * sl%sw%sy / (1.0 + sl%sw%epsr)), fx)
            if (fx > 0.0) then
              fx = min(fx, max(capc - s%hg(i,j), 0.0))
            else
              fx = -min(-fx, s%hgs(i,j))
            end if
            s%hgs(i,j) = s%hgs(i,j) + fx
            s%hg(i,j) = s%hg(i,j) + fx
            ! 台帳(§146): 海から地下へ入った体積・地下から海へ出た体積
            if (fx > 0.0) then
              sl%sw%vrow(j,8) = sl%sw%vrow(j,8) + real(fx, real64) * acell
            else
              sl%sw%vrow(j,9) = sl%sw%vrow(j,9) - real(fx, real64) * acell
            end if
          end if
        end if
        ! 淡水流出(η_land > 潮位のとき。海に淡水は存在しないため流入なし)。
        ! 界面の淡水飽和帯厚は、陸側の淡水厚 bf と海側の淡水厚 0 の算術平均を上流側
        ! (陸)でキャップした 0.5·bf(上の塩水の交換・層1の側方流 lateral_core の界面厚と
        ! 同じ規則)。2026-11-30 までは陸側の bf そのもので、海岸で淡水厚が 0 になる
        ! Dupuit–Ghyben–Herzberg の解に対して境界の通水能が 2 倍になり、淡水レンズが
        ! 薄く出ていた(test/freshlens。§149.2)。乾燥判定は陸側の bf のまま
        bf = (s%hg(i,j) - s%hgs(i,j)) * sl%sw%syinv
        if (etac > etasea .and. bf > sl%sw%eps) then
          fx = sl%sw%ksh * (0.5 * bf) * (etac - etasea) * sl%sw%rdr(k) * sl%sw%wl(k) * dts * sl%sw%ainv
          ! 壁: 陸側の淡水(界面の上の厚さ bf)のうち、天端より下の割合に抵抗を掛ける
          if (lkw >= 0.0) then
            zbf = base + s%hgs(i,j) * sl%sw%syinv
            fx = fx * gw_wall_factor(lkw, crw, zbf, zbf + bf, sl%sw%ksh * rdn(k))
          end if
          fx = min(fx, (etac - etasea) * sl%sw%sy, s%hg(i,j) - s%hgs(i,j))
          if (fx > 0.0) s%hg(i,j) = s%hg(i,j) - fx
        end if
      end do
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 台帳 salt.csv の 1 行を書く(記録間隔 dt_recrd ごとに m_main が呼ぶ。§146)
!   現在の塩水の体積(地表 = Σ hss·gv·wfrac·A、地下 = Σ hgs·A。海セルを除く)と、出入りの累積。
!   総和は行部分和の決定的な集約(par_sum_rows)。collective なので全ランクが呼ぶ
!----------------------------------------------------------------------
subroutine m_saltwater_record(sl, p, g, s)
  type(t_saltwater), intent(inout) :: sl
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real(real64) :: v(1:nled), vsur, vgw, acell
  real(real64) :: rows(dcp%js:dcp%je), rows2(dcp%js:dcp%je)
  integer :: i, j, k
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  if (.not. sl%enabled) return

  acell = real(g%dx, real64) * real(g%dy, real64)
  do k = 1, nled
    call par_sum_rows(sl%sw%vrow(:,k), v(k))
  end do
  rows(:) = 0.0_real64
  rows2(:) = 0.0_real64
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      rows(j) = rows(j) + real(s%hss(i,j), real64) * real(s%gv(i,j), real64) &
                * real(wfr_of(s, i, j), real64) * acell
      rows2(j) = rows2(j) + real(s%hgs(i,j), real64) * acell
    end do
  end do
  call par_sum_rows(rows, vsur)
  call par_sum_rows(rows2, vgw)
  if (is_root .and. sl%sw%un /= 0) then
    write(sl%sw%un, '(f0.2,16(",",es15.7))') s%t, es_out([vsur, vgw, v(1:nled)])
    flush(sl%sw%un)
  end if
end subroutine


!----------------------------------------------------------------------
! 内部状態の保存・復元(モデル私有ファイル saltwater.dat。契約5。§7)
!   書き並び: hss, hgs(2 面 RLE。read も同順で更新すること)
!----------------------------------------------------------------------
subroutine save_state(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/saltwater.dat', form='unformatted', &
         status='replace')
  end if
  ! 帯配列を窓形に集約しながら rank0 が RLE で書く(§83。読み並びは restore と対)
  call restart_write_cell(un, s%hss)
  call restart_write_cell(un, s%hgs)
  if (is_root) close(un)
end subroutine


subroutine restore_state(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  character(:), allocatable :: fname
  logical :: found
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制

  ! 版・格子・精度の検証は m_state(check_save_info)が済ませている
  fname = trim(p%dir_save)//'/saltwater.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("saltwater: state file not found " &
                  // "(was fn_salt enabled when saving): "//fname)
  end if

  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_cell(un, s%hss)
  call restart_read_cell(un, s%hgs)
  if (is_root) close(un)
end subroutine


!----------------------------------------------------------------------
! 淡塩2層モジュールを破棄する(save は dispose で行う。契約5)
!----------------------------------------------------------------------
subroutine m_saltwater_dispose(sl, p, g, s)
  type(t_saltwater), intent(inout) :: sl
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  if (.not. sl%enabled) return
  if (p%f_state_save > 0) call save_state(p, g, s)
  if (allocated(sl%sw%qs)) deallocate(sl%sw%qs)
  if (allocated(sl%sw%qb)) deallocate(sl%sw%qb)
  if (allocated(sl%sw%wlo)) deallocate(sl%sw%wlo)
  if (allocated(sl%sw%frc)) deallocate(sl%sw%frc)
  if (allocated(sl%sw%vrow)) deallocate(sl%sw%vrow)
  if (is_root .and. sl%sw%un /= 0) close(sl%sw%un)
  sl%sw%un = 0
  sl%sw%initialized = .false.
  sl%enabled = .false.
  sl%initialized = .false.
end subroutine

end module
