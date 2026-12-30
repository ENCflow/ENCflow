module m_state
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use list_initial, only : t_list_initial, list_initial_read
  use m_parallel, only : is_root, par_info, par_stop, dcp, &
                       par_sum_rows, par_allreduce_max, par_allreduce_sumi, &
                       par_gather_to, par_bcast_cell
  use m_util, only : itoa, rtoa
  use m_sysdep_util, only : sysdep_mkdir
  use m_fileio, only : fileio_read_rle_win, fileio_read_window
  use m_restart, only : restart_write_cell, restart_write_zero
  use iso_fortran_env, only : real64, int64
  implicit none
  private

  public :: t_state
  public :: t_initial
  public :: m_state_init
  public :: m_state_dispose
  public :: m_state_updatetime
  public :: m_state_calcstat
  public :: m_state_set_gv
  public :: m_state_printstate
  public :: gw_to_h
  public :: gw_infil_fac, gw_room_h   ! 浸透の換算係数と、残容量を受け取れる地表の水深(§198)
  public :: sect_cell, sect_vh, sect_h_of, sect_add_vh, sect_dvh, sect_sig, wfr_of   ! σ 断面のセルの体積換算(§26.2)


  ! 画面出力用変数
  ! 解釈済みの初期条件(list_initial から m_state_init が構築)。
  ! t_state の成分(s%ini)として保持され、set_z/set_h/set_uv・
  ! user フック・他モジュール(放射境界の基準水位導出等)が参照する。
  ! init に早期 return 経路がある型は全成分デフォルト初期化必須(§13)
  type t_initial
    integer :: f_htype = 0        ! 初期水深タイプ (0:水深固定, 1:水深ファイル,
                                  !                 2:水位固定, 3:水位ファイル)
    integer :: f_uvtype = 0       ! 初期流速タイプ
    integer :: f_fill_depres = 0  ! 窪地の充填 (0:なし, 1:全域で満水, 2:河道のみ,
                                  !   3:河道のみ満水後に地盤高へ転換)
    real :: h0 = 0.0              ! 初期水深固定値 (m)
    real :: e0 = 0.0              ! 初期水位固定値 (m。z と同じ基準)
    real :: u0 = 0.0              ! 初期x方向流速 (m/s)
    real :: v0 = 0.0              ! 初期y方向流速 (m/s)
    real :: h0_rw = 0.0           ! 河道マスク部の初期水深増分 (m)
    character(len=256) :: fn_hinit = ""  ! 初期水深/水位の分布ファイル名
  end type

  type t_state4prt
    real :: h = 0.0
    real :: vv = 0.0
    real :: qq = 0.0
    real :: cn = 0.0
    real :: runger = 0.0
    integer :: n_exf = 0
    integer :: count_disp = 0
  end type


  type t_state
    real :: t                           ! 現在時刻 (s)
    integer :: it                       ! 時刻カウンタ
    character(len=12) :: ctime          ! 現在時刻文字列 'hhh:mm:ss.ss'
    real, allocatable :: h(:,:)         ! 全水深(m)
    real, allocatable :: u(:,:)         ! x方向流速(m/s)
    real, allocatable :: v(:,:)         ! y方向流速(m/s)
    real, allocatable :: m(:,:)         ! x方向線流量(m^2/s)
    real, allocatable :: n(:,:)         ! y方向線流量(m^2/s)
    real, allocatable :: qq(:,:)        ! 線流量の絶対値(m^2/s)
    real, allocatable :: vv(:,:)        ! 流速の絶対値(m/s)
    real, allocatable :: e(:,:)         ! 水位(m)
    real, allocatable :: z(:,:)         ! 標高(m)
    real, allocatable :: pre(:,:)       ! precipitation (m/s)
    real, allocatable :: prh(:,:)       ! precipitation (mm/h)
    real, allocatable :: hrs(:,:)       ! water depth of reservoir (m)
    real, allocatable :: af(:,:)        ! 実効平面積率(gv×wfrac×平均湿潤率。§26)。
                                        !   h×af = 真の貯水体積/セル面積 となるよう
                                        !   swflow(complete)が毎ステップ更新する導出量
                                        !   (save 対象外。既定・非河道セルは gv と同値)
    real, allocatable :: wfr(:,:)       ! 河道幅の平面積率 wfrac の写し(§26.1)。地下の貯留
                                        !   (hg・hgs・hgc)から地表水 h へ水を移すときの
                                        !   水深の換算(gw_to_h)に使う。swflow_enc の init が
                                        !   build_wfrac の直後に埋める静的な導出量(save
                                        !   対象外)。河道幅が無効なら確保しない(係数 1)
    real, allocatable :: sdep(:,:)      ! 断面形 σ の遷移深さ D の写し(§26.2。0 = σ を
                                        !   使わないセル)。浅水流の外のモジュールが地表水 h
                                        !   (σ のセルでは水位としての水深)へ体積を足し引き
                                        !   するときの換算(sect_*)に使う。swflow_enc が
                                        !   build_sdep の直後と河床変動で D を更新するとき
                                        !   (m_swflow_enc_sdep_update)に埋める導出量(save
                                        !   対象外)。σ が無効なら確保しない
    real, allocatable :: sfl(:,:)       ! 断面形 σ の床の割合 f の写し(sdep と同時に確保。0 = 冪の形、
                                        !   > 0 = 階段形。§26.3)
    real :: sect_m = 0.0                ! σ の形状指数の写し m(§26.2。swflow_enc が設定)
    real :: sect_mp1 = 1.0              ! m+1
    real :: sect_rmp1 = 1.0             ! 1/(m+1)
    real :: sect_mfac = 0.0             ! m/(m+1)
    real, allocatable :: gv(:,:)        ! 家屋の空隙率(時間ループの正本。§63)。初期値は
                                        !   入力 g%gv の帯写しで、g%gv/g%lm の帯は
                                        !   band_shrink で解放される(z と同じ持ち主の移動)。
                                        !   空隙率を変える機能は state_set_gv 経由で更新
                                        !   する。無効時は入力と同値のため save 対象外
    real, allocatable :: lm(:,:)        ! 有効慣性係数 gv+(1−gv)·cm(gv の導出量。同上)
    logical :: gv_active = .false.      ! 空隙率が時間変化する機能の有効化(gv を変える
                                        !   モジュールの init が立てる。swflow_enc が
                                        !   update_af の呼び出し条件に加える。§63.1)
    logical :: gv_gw = .false.          ! 家屋の空隙率 fn_gv があるか(地下の貯留(セルの面積あたり)と
                                        !   地表の水(空隙の柱)の受け渡しの換算に gv を入れる。§148.7)
    real, allocatable :: hg(:,:)        ! 地下貯留水深(柱状換算)(m)。どの地下水
                                        ! モデルも毎ステップここに反映する契約
    real, allocatable :: hs(:,:)        ! 浮遊砂柱状量(m。単位床面積あたりの固体
                                        ! 体積)。濃度 C = hs/h は導出量。移流は
                                        ! swflow_enc がステップ内で行い(sed_active
                                        ! フラグ)、浸食・沈降(E-D)は m_geomorph が
                                        ! 行う(geomorph_plan.md §2.2)
    real, allocatable :: sd(:,:)        ! 土層厚(=可動層厚)(m)。動的共有状態。
                                        ! 初期値は g%sd(入力係数)から sd を要する
                                        ! モジュールの init が転記する(restore 時は
                                        ! 復元値が勝つ)。gwflow の容量 sd*sy0・
                                        ! 全水頭と、geomorph の浸食限界(sd>=0)を
                                        ! 兼ねる。浸食・堆積は z と同じ Δz で共動
                                        ! 更新される(geomorph_plan.md §2.5)
    real, allocatable :: tide(:,:)      ! tidal level (m)
    real, allocatable :: hmax(:,:)      ! maximum depth (m)
    real, allocatable :: hmaxt(:,:)     ! maximum depth time (min)
    real, allocatable :: vvmax(:,:)     ! maximum velocity (m/s)
    ! --- 土砂災害の危険度統計(f_out_* 指定時のみ確保。§28.9)---
    real, allocatable :: dmax(:,:)      ! 最大流動深 h+hs (m)(f_out_dmax/dmaxt)
    real, allocatable :: dmaxt(:,:)     ! 最大流動深の時刻 (min)
    real, allocatable :: fmax(:,:)      ! 最大流体力 (ρm/ρw)・(h+hs)・vv² (m3/s2。
                                        ! 清水密度で規格化 = 水のみでは u²h と同一。
                                        ! ×ρw で N/m)(f_out_fmax)
    real, allocatable :: fs(:,:)        ! 斜面安全率 Fs(f_out_fs。slide_pass1 が
                                        ! dt_geomorph 周期で更新。-1 = 評価対象外)
    real, allocatable :: fsmin(:,:)     ! Fs の期間最小(-1 = 未評価。危険度マップ)
    real, allocatable :: qqmax(:,:)     ! maximum discharge (m^2/s)
    real, allocatable :: qqdir(:,:)     ! maximum discharge direction (angle from x-axis, -pi~pi)
    real, allocatable :: qdir(:,:)      ! discharge direction (angle from x-axis, -pi~pi)
    real, allocatable :: qqt(:,:)       ! maximum discharge time (min)
    real, allocatable :: qcum(:,:)      ! cumulative flow rate (me
    real, allocatable :: fr(:,:)        ! Froude number
    real, allocatable :: cn(:,:)        ! Courant number
    integer, allocatable :: ddir1(:,:)  ! dominant down stream direction flag (2**(1~8))
    integer, allocatable :: ddir8(:,:)  ! all down stream direction flag (sum(2**(1~8)))
    real :: hgmean = 0.0     ! 領域平均の地下貯留高(m)。gw_active 時のみ更新
    real :: swemean = 0.0    ! 領域平均の積雪水量(m)。fn_snow 有効時のみ更新
    real :: himean = 0.0     ! 領域平均の氷河貯留(m 水当量)。fn_glacier 有効時のみ更新
    logical :: gw_active = .false.  ! 地下水モデルの有効化(m_gwflow_init が設定)
    ! 鉛直不飽和浸透(VZ。§87)の台帳。vz_active は m_vzflow_init が立てる。
    ! VZ 貯留は共有柱の解を区画の土層厚で読んだ値で、セル配列を持たない
    ! (vzstore は全ランク同値のスカラー)。vzp は同期前の回収済み雨量
    real(real64) :: vzstore = 0.0_real64  ! VZ 貯留の総和 Σ V_VZ,g/(dx·dy) (m。同期時に更新)
    real :: vzmean = 0.0     ! 領域平均の VZ 貯留(m。回収済み未同期の雨を含む)。vz_active 時のみ更新
    logical :: vz_active = .false.  ! VZ の有効化(m_vzflow_init が設定)
    real, allocatable :: vzp(:,:)   ! 回収済み・未同期の雨 (m。セル面積基底 pre·dt の積算。
                                    ! 確保は m_vzflow_init(有効時のみ)、同期でゼロ戻し)
    ! 貯留関数法の区画流出(§106)の台帳。sf_active は m_sfm_init が立てる。
    ! タンクの貯留は区画ごとのスカラー(sfstore は全ランク同値)。sfp は同期前の回収済み雨量
    real(real64) :: sfstore = 0.0_real64  ! タンク貯留の総和 Σ S_g·A_g/(dx·dy) (m。同期時に更新)
    real :: sfmean = 0.0     ! 領域平均のタンク貯留(m。回収済み未同期の雨を含む)。sf_active 時のみ更新
    logical :: sf_active = .false.  ! 貯留関数法の有効化(m_sfm_init が設定)
    real, allocatable :: sfp(:,:)   ! 回収済み・未同期の雨 (m。セル面積基底 pre·dt の積算。
                                    ! 確保は m_sfm_init(有効時のみ)、同期でゼロ戻し)
    real, allocatable :: sfe(:,:)   ! タンクへ渡す蒸発散の要求 (m。セル面積基底。そのステップの
                                    ! m_evap の残りの要求。確保は m_sfm_init(fn_sfm と fn_evap の
                                    ! 両方が有効なときのみ)、m_sfm_evap が引いてゼロ戻し。§106.7)
    ! 水田貯留(水田のサブグリッドのタンク。§127)の状態と台帳。pd_active は m_paddy_init が
    ! 立てる。確保は m_paddy_init(有効時のみ。hpn・hpd はその種類の水田がある格子だけ)
    logical :: pd_active = .false.  ! 水田のタンクの有効化
    real, allocatable :: hpn(:,:)   ! 通常の落水口の水田の湛水深 (m。その種類の水田面積の上。田面から)
    real, allocatable :: hpd(:,:)   ! 田んぼダムの落水口の水田の湛水深 (m。同上)
    real, allocatable :: pdv(:,:)   ! 水田のタンクの貯留 (m。セル面積基底。calcstat が S に足す)
    real, allocatable :: pdfr(:,:)  ! 水田面積率 a (セル面積基底。帯+ハロ。地形変化 fn_geomorph と併用する
                                    ! ときだけ m_paddy_init が確保し、雨滴侵食(f_wash の雨滴の項・f_splash)
                                    ! に 1 − a を掛けるのに使う。§127.5)
    real, allocatable :: pdcr(:,:)  ! そのステップに近傍の集水面積から配られた雨 (m。水田の面積あたりの水深。帯。
                                    ! 集水面積率 fn_pd_catch のときだけ m_paddy_init が確保し、m_paddy が毎ステップ
                                    ! 書いてタンクに足す。水質と併用すると m_wq がその雨の物質をプールへ入れる。§127.15)
    ! 水質(fn_wq)と併用するときの水田の物質(段 4a。docs/paddy_plan.md §16.1、developer.md §127.10)。
    ! 確保は m_paddy_init(水質が有効なときだけ)。cpn・cpd・pdfa はタンク(表現 A)のその種類の水田がある
    ! 格子だけ、fmpd は A・B とも
    real, allocatable :: cpn(:,:)   ! 通常の落水口の水田のタンクの物質 (g/m2。セル面積基底 = ため池の crs と同じ)
    real, allocatable :: cpd(:,:)   ! 田んぼダムの落水口の水田のタンクの物質 (g/m2。同上)
    real, allocatable :: pdfa(:,:,:) ! 種類ごとの水田面積率 (ish:ieh, jsh:jeh, 1:2。m_wq が水田の上の雨の物質を
                                    ! タンクへ入れるのに使う)
    real, allocatable :: pdfc(:,:)  ! 集水面積率 c (セル面積基底。帯+ハロ。集水面積率 fn_pd_catch のときだけ。m_wq が
                                    ! 雨の降るセルの地表から雨の物質を除く割合 a + c の c。§127.15)
    real, allocatable :: pdsd(:,:)  ! 双方向の水田のタンクへ入った水が運んだ浮遊砂(hs と同じ柱状量 m。m_paddy が足し、
                                    ! m_geomorph の浮遊砂が田面 z・sd に堆積させてゼロに戻す。fxr と同じ契約。
                                    ! 双方向と浮遊砂 f_suspend の併用のときだけ m_paddy_init が確保。§127.11)
    real, allocatable :: fmpd(:,:)  ! 減水深で系外へ出た物質 (g/m2。セル面積基底。m_paddy が足し、m_wq が
                                    ! 台帳に積んでゼロに戻す。fxr と同じ契約)
    real, allocatable :: fspd(:,:)  ! 双方向の水田のタンクへ入る水の物質のうち、浮遊砂に付いた粒子態を田面に落とした量
                                    ! (g/m2。セル面積基底。m_paddy が足し、m_wq が台帳の沈降 settle に積んでゼロに戻す。
                                    ! fxr と同じ契約。双方向・浮遊砂・水質の二相分配 wq_kd の併用のときだけ m_paddy_init が
                                    ! 確保。§127.19)
    real :: pdmean = 0.0     ! 領域平均の水田の貯留(m)。pd_active 時のみ更新
    ! 沿岸の波浪場(fn_wavefield。§90)の診断量。確保と wv_active の設定は m_wavefield_init
    ! (有効時のみ)。状態(ビン別のエネルギー)は t_wavefield の私有で、ここは書き出しと
    ! 他プロセスへの受け渡し用の導出量(帯 js..je を更新ごとに上書き)
    logical :: wv_active = .false.      ! 波浪場の有効化
    logical :: wv_outdiag = .false.     ! 砕波散逸・軌道流速も分布出力するか(f_wf_outdiag)
    real, allocatable :: wvh(:,:)       ! 波高 (m。不規則波は H_m0、規則波は H)
    real, allocatable :: wvdir(:,:)     ! 平均波向 (deg。進む向き、x 軸から反時計回り。無波 −9999)
    real, allocatable :: wvub(:,:)      ! 底面軌道流速 u_rms (m/s)
    real, allocatable :: wvdw(:,:)      ! 砕波の散逸 (W/m2。不規則波)
    ! 波→流れ(段 W2。wf_flow >= 1 のときだけ確保。向きは流速 u・v と同じ = x 東・
    ! y はラスタの行の向き(南)。帯±ハロで、m_wavefield が更新ごとにハロまで埋める)
    integer :: wv_flow = 0              ! 0: 作用なし / 1: 外力 / 2: 外力+GLM(Stokes)+波・流れの摩擦
    real :: wv_rho = 1025.0             ! 外力の換算に使う密度 (kg/m3。m_wavefield が設定)
    real :: wv_ramp = 1.0               ! 外力・Stokes 輸送の立ち上げの係数 0..1(wf_tramp。毎ステップ)
    real, allocatable :: wvsp(:,:)      ! 波・流れの摩擦の速さ √(|u − u^S|² + (1.16 u_rms)²) (m/s。wf_flow = 2。毎ステップ)
    real, allocatable :: wvfx(:,:)      ! 波の外力 F = −∇·S の x 成分 (N/m2)
    real, allocatable :: wvfy(:,:)      ! 同 y 成分 (N/m2)
    real, allocatable :: wvgx(:,:)      ! F の x 成分のうち、流れの側方 Neumann の辺の法線方向の勾配による分 (N/m2。
    real, allocatable :: wvgy(:,:)      ! 同 y 成分。  辺に接するセルだけ。その辺があるときだけ確保。§271)
    real, allocatable :: wvus(:,:)      ! Stokes 輸送の流速 u^S (m/s。wf_flow = 2)
    real, allocatable :: wvvs(:,:)      ! 同 v^S (m/s)
    real, allocatable :: wver(:,:)      ! ローラーのエネルギー E_r (J/m2。f_wf_roller = 1。診断・出力用)
    ! 波浪場の砕波による水平混合(swflow の wf_break_visc > 0 のときだけ)。wv_visc は
    ! m_swflow_enc_init が立てる要求(init の順は swflow → wavefield)、係数は wv_viscm。
    ! m_wavefield が更新ごとに ν_w = M h (D/ρ)^(1/3) を帯±ハロへ書き、拡散項が ν に足す(§90)
    logical :: wv_visc = .false.        ! 砕波による水平混合の要求
    real :: wv_viscm = 0.0              ! 係数 M(Battjes 1975)
    real, allocatable :: wvnub(:,:)     ! 砕波による渦動粘性 ν_w (m2/s)
    ! 波→土砂(段 W4。geomorph の f_wfsed = 1 のときだけ)。wv_sed は m_geomorph_init が
    ! 立てる要求(init の順は geomorph → wavefield)。書き出しは m_wavefield_init が確保し、
    ! 更新ごとにハロまで埋める(向きは流速 u・v と同じ = x 東・y 南)。漂砂の推定
    ! (固体体積の単位幅輸送量)は m_geomorph が更新ごとに帯へ書く
    logical :: wv_sed = .false.         ! 波浪場の土砂への作用(攪拌と、Euler 平均流速・岸向きの速度の輸送)
    ! fn_wave の沿岸漂砂(CERC 型。f_wave_longshore = 1)が有効(m_geomorph_init が立てる)。波による
    ! 流れ(wf_flow >= 1)との併用を m_wavefield_init が止めるためだけに使う(§90.26)
    logical :: wv_cerc = .false.
    real, allocatable :: wvex(:,:)      ! 平均波向の単位ベクトルの x 成分(無波 0)
    real, allocatable :: wvey(:,:)      ! 同 y 成分(南が正)
    real, allocatable :: wvae(:,:)      ! 底面の軌道の振幅 A = √2 u_rms/σ̄ (m)
    ! 岸向きの輸送速度(段 W5。geomorph が係数を渡し、m_wavefield が更新ごとに求める)
    logical :: wv_asym = .false.        ! u_a を使うか(係数のどちらかが正)
    real :: wv_facsk = 0.0              ! 歪度の係数 f_Sk
    real :: wv_facas = 0.0              ! 非対称の係数 f_As
    real, allocatable :: wvua(:,:)      ! u_a = (f_Sk S_k − f_As A_s) u_rms(平均波向の向きが正。m/s)
    ! 砕波の乱れによる攪拌(geomorph の f_wfsed_turb = 1 のときだけ。要求 wv_turb は m_geomorph_init が
    ! 立てる)。m_wavefield が更新ごとに底面の乱れ k_b を求め、wvub を攪拌の速さ √(u_rms² + 1.45 k_b)
    ! にする。純粋な u_rms は wvub0 に退避し、波・流れの摩擦と出力 Wu が読む(§90)
    logical :: wv_turb = .false.        ! 砕波の乱れによる攪拌の要求
    real, allocatable :: wvub0(:,:)     ! 底面軌道流速 u_rms(乱れを含まない。m/s)
    real, allocatable :: wvkb(:,:)      ! 底面の乱れのエネルギー k_b (m2/s2)
    ! 遡上域の輸送(geomorph の f_wfswash = 1 のときだけ。要求 wv_swash は m_geomorph_init が立てる)。
    ! m_wavefield が入射波の波高・周期を毎ステップその時刻の与件から求め(準定常の更新の間も
    ! 時刻の関数 = 再開でも通し計算と同じ値)、波高 wvh のハロも更新ごとに埋める(§90.21)
    logical :: wv_swash = .false.       ! 遡上域の輸送の要求
    real :: wv_hinc = 0.0               ! 入射波高 (m。境界の与件。不規則波は H_m0、規則波は H)
    real :: wv_tinc = 0.0               ! 入射波の周期 (s。境界の与件の代表周期)
    real :: wv_hsat = 0.0               ! 飽和した波高と水深の比(不規則波 √2 γmax、規則波 γ。wvh と同じ波高の定義)
    real, allocatable :: sqbx(:,:)      ! 掃流砂の輸送量の推定 x 成分 (m2/s。固体体積)
    real, allocatable :: sqby(:,:)      ! 同 y 成分
    real, allocatable :: sqsx(:,:)      ! 浮遊砂の輸送量 hs·u_s の x 成分(u_s = u^E + u_a ê_θ。m2/s。固体体積)
    real, allocatable :: sqsy(:,:)      ! 同 y 成分
    real, allocatable :: cq(:,:)        ! 輸送物質柱状量 (g/m2。§30。濃度 = cq/vh は
                                        ! 導出量 cqc。移流は swflow_enc がステップ内で
                                        ! 行い(wq_active)、発生源・浸透同伴・減衰は
                                        ! m_wq が担う。確保は m_wq_init(有効時のみ))
    real, allocatable :: cqc(:,:)       ! 体積平均濃度 (mg/L。導出量。m_wq が毎ステップ
                                        ! 更新。σ・河道幅の換算込み。出力・プローブ用)
    real, allocatable :: cg(:,:)        ! 地下質量プール (g/m2。幾何面積基底 =
                                        ! セル内質量 cg×A。§30 W3。地下横輸送は
                                        ! m_gwflow_lateral がステップ内で行い、
                                        ! 浸透同伴・湧出還元・減衰・保存は m_wq が
                                        ! 担う。確保は m_wq_init(f_wq_infil=1 のみ))
    real, allocatable :: bp(:,:)        ! 表面蓄積プール (g/m2。幾何面積基底 =
                                        ! セル内質量 bp×A。m_wq が確保・更新・保存し、
                                        ! m_output が B 場(kg/ha)を書く。§30)。プールを
                                        ! 成分に分けたとき(wq_pool_frac)は成分 1
    real, allocatable :: bpx(:,:,:)     ! 表面蓄積プールの成分 2 以降 (g/m2。基底と担当は
                                        ! bp と同じ。第 3 添字 2:成分の数。2 成分以上の
                                        ! ときだけ m_wq が確保する。§206)
    real, allocatable :: hg2(:,:)       ! 風化基岩層の貯留水深 (m。柱状換算。
                                        ! m_gwflow_layer2 が確保・更新・保存する。
                                        ! f_gwlayer2=0 なら未確保。§16)
    real, allocatable :: hgc(:,:)       ! 管路連続体層の貯留水量 (m。柱状換算。
                                        ! m_gwflow_conduit が確保・更新・保存する。
                                        ! f_gwconduit=0 なら未確保。§46)
    real, allocatable :: hss(:,:)       ! 地表水の塩水層厚 (m。柱状換算。h の内数 =
                                        ! 最下層の塩水。m_saltwater が確保・更新・
                                        ! 保存する。fn_salt 未指定なら未確保。§47)
    real, allocatable :: hgs(:,:)       ! 地下水(層1)の塩水貯留 (m。柱状換算。
                                        ! hg の内数。m_saltwater が確保・更新・
                                        ! 保存する。fn_salt 未指定なら未確保。§47)
    real(real64), allocatable :: hssx(:,:) ! 塩水(地表の塩水層 hss・地下の塩水 hgs)の系外との
                                        ! 出入りの記録 (m3。行部分和 (js:je, 1:8)。1〜7 は cqx と
                                        ! 同じ並び: 1 = 海セルへの流出、2 = 開いた辺から外への流出、
                                        ! 3 = 開いた辺から内への流入、4 = 水位規定セルへの流出、
                                        ! 5 = 水位規定セルからの流入、6 = 構造物・内部ソースの
                                        ! 吸い込みが系外へ運んだ量(salt_struct >= 1 のとき
                                        ! boundary_h が書く)、7 = 海セルから陸への流入、
                                        ! 8 = 井戸が汲んだ地下の塩水(m_gwflow_pump)。1〜5・7 は
                                        ! swflow_enc の輸送カーネルと水位規定セルの置き直しが書く。
                                        ! m_saltwater が読んで台帳 salt.csv へ移しゼロ戻し。確保は
                                        ! m_saltwater_init(fn_salt 指定時)。§146)
    real, allocatable :: gwpf(:,:)      ! 井戸(層 1)が汲んだ水のうち、汲んだ時点で淡水と数えた分
                                        ! (m。セル面積の柱状量。m_gwflow_pump が積む。その水を、後から
                                        ! 側方流で入る塩水が埋めた分 = 地下の整合クランプで hg を超えた
                                        ! hgs は、m_saltwater が台帳の out_pump に数えてゼロ戻し。確保は
                                        ! m_saltwater_init(f_salt_gw = 1 のとき。帯+ハロ)。§146.1)
    integer :: salt_struct = 0          ! 構造物・内部ソースの吸い込みによる地表の塩水層の転送
                                        ! (0 = 運ばない、1 = 底層の塩水から先に、2 = 混合比で。
                                        ! m_saltwater_init が設定し boundary_h が読む。§146)
    logical :: salt_active = .false.    ! 地表塩水層の有効化(m_saltwater_init が設定。
                                        ! swflow_enc がステップ内で s%hss を移流する)
    real :: salt_alpha = 1.0            ! 塩水層のバロトロピック移流分担率 α
                                        ! (m_saltwater_init が設定。§47)
    real, allocatable :: salt_q(:,:,:)  ! 地表の底層の塩水の流れ(f_salt_current = 1)が覚えている、辺の
                                        ! 入れ替わりの流量 (m2/s。通過幅 1 m あたり。(1:4, ish-1:ieh,
                                        ! jsh-1:jeh)。辺の持ち方は swflow_enc の uv と同じ)。
                                        ! m_saltwater が確保・更新・保存し、ネスティングが帯で親から
                                        ! 渡す(m_nest)。f_salt_current = 0 なら未確保。§266
    real, allocatable :: salt_cx(:,:)   ! 同、セルの入れ替わりの流量のベクトル (m2/s。帯+ハロ)
    real, allocatable :: salt_cy(:,:)
    real :: gw_dts = 0.0                ! 地下水の実効時間刻み (s。p%dt × 更新間隔。
                                        ! m_gwflow_init が設定。m_saltwater が地下の
                                        ! 塩水の処理と安定条件に使う。§47.7)
    logical :: gw_lat_done = .false.    ! このステップで層1の側方流が走った(写し
                                        ! hgsnap/hsnap を取った)。gwflow_lateral_calc が
                                        ! 立て、m_saltwater が読んで下ろす(§47.7)
    real :: load_epsr = 0.0             ! hload の係数 ε = (ρs − ρf)/ρf(m_saltwater_init が
                                        ! hload を確保するときに設定。§151)
    real, allocatable :: swe(:,:)       ! 積雪水量 SWE (m 水柱。幾何面積基底。
                                        ! m_snow が確保・更新・保存する。
                                        ! fn_snow 未指定なら未確保。§31)
    real, allocatable :: swi(:,:)       ! 土壌雨量指数 SWI (mm)。m_swi が確保・
                                        ! 更新(タンクは私有、SWI は診断和)。
                                        ! fn_swi 未指定なら未確保。§49
    real, allocatable :: swimax(:,:)    ! SWI の期間最大 (mm)(save 対象外。§7)
    real, allocatable :: swimaxt(:,:)   ! SWI 最大の発生時刻 (min)
    real, allocatable :: hi(:,:)        ! 氷河の氷厚 (m 氷柱。幾何面積基底。水当量は
                                        ! hi×(ρi/ρw)。m_glacier が確保・更新・保存する。
                                        ! fn_glacier 未指定なら未確保。§45)
    real, allocatable :: dbmr(:,:)      ! 土石流の侵食・連行で加わる質量の相対的な増加率 ṁ/m (1/s)。
                                        !   f_dbmom = 1 のときだけ確保する。calc_debris が毎ステップ書き、
                                        !   次のステップの運動方程式(m_swflow_enc の calc_kth_flux)が
                                        !   辺の両セルの平均を半陰の抵抗に足す。私有 save は
                                        !   geomorph_debris.dat(developer.md §129)
    real, allocatable :: hb(:,:)        ! 動く底層の厚さ (m。かさ体積 = 間隙込み。s%z と
                                        ! s%sd の内数で常に土層の最上部にある。m_geomorph
                                        ! の f_bedslide が確保・更新・私有保存する。無効
                                        ! なら未確保。docs/landslide_tsunami_plan.md)
    real, allocatable :: sf(:,:)        ! 河床の細粒分の厚さ (m。0 <= sf <= sd。f_bedfines。geomorph が
                                        !   確保・更新し出力 Sf。私有 save は geomorph_fines.dat。§84.10)
    real, allocatable :: bmf(:,:,:)     ! 混合粒径の交換層の組成 (ish:ieh, jsh:jeh, 1:N。和 1。f_bedmix。
                                        !   geomorph が確保・更新し出力 Fa<k>_(f_out_bmix)。私有 save は
                                        !   geomorph_bedmix.dat。§84.19、docs/mixed_sediment_plan.md)
    real, allocatable :: bmdm(:,:)      ! 混合粒径の交換層の平均粒径 d_m = Σ F_k d_k (m。f_bedmix。出力 Dm)
    real, allocatable :: hsk(:,:,:)     ! 混合粒径と土石流の併用の、流れの土砂の粒径階ごとの柱 (ish:ieh, jsh:jeh,
                                        !   1:N) (m。固体の柱。粒径階の和が hs)。f_bedmix と f_debris のとき
                                        !   geomorph が確保する。swflow_enc が粒径階ごとに advect_scalar で運んで
                                        !   hs をその和に置き換え、geomorph が河床との交換の組成を出し入れする。
                                        !   私有 save は geomorph_bedmix.dat の末尾(developer.md §139)
    real(real64), allocatable :: hskx(:,:,:) ! 同上の粒径階ごとの系外との出入りの記録(行部分和 (js:je, 1:5, 1:N)。
                                        !   列は cqx・hsx と同じ 1〜5。geomorph が確保し、swflow_enc が
                                        !   advect_scalar・stage_scalar_reset の xrow に渡す。台帳だけに使う)
    real(real64), allocatable :: hsx(:,:) ! 混合粒径の粒径階 1 の浮遊砂 hs の系外との出入りの記録(行部分和
                                        !   (js:je, 1:5)。列は cqx と同じ 1〜5。f_bedmix と f_suspend のとき
                                        !   geomorph が確保し、swflow_enc が advect_scalar・stage_scalar_reset の
                                        !   xrow に渡す。台帳だけに使う。§122)
    real, allocatable :: fx(:,:)        ! 定着度 a ∈ [0,1](f_fixation。geomorph が確保・更新し
                                        !   出力 Fx。私有 save は geomorph_fixation.dat。§84.6)
    real, allocatable :: fxz(:,:)       ! 定着面の基準高 (m。f_fixation。geomorph が確保・更新し、
                                        !   規定底面運動の変位は m_bedmotion が一緒に加える。
                                        !   geomorph_fixation.dat の 2 面目。§219)
    real, allocatable :: ht(:,:)        ! 崖錐の厚さ (m。f_rockfall。geomorph が確保・更新し
                                        !   出力 Ht。私有 save は geomorph_rockfall.dat。§48.7)
    real, allocatable :: ri(:,:)        ! 流水による岩盤の累積下刻 (m。剥離 + 研磨。f_rockinc。geomorph が
                                        !   確保・更新し出力 Ri。私有 save は geomorph_rockinc.dat。§89)
    real, allocatable :: rnv(:,:)       ! 動的粗度 n_eff = n (1 + c_n a)(fix_cn > 0 のときだけ geomorph が
                                        !   確保・更新。流れの摩擦項が allocated なら g%rn の代わりに読む。
                                        !   a の純関数で save 対象外。§84.8)
    real, allocatable :: vb(:,:)        ! 動く底層の速度 |V| (m/s。診断。tick 末尾の
                                        ! 評価値。save 対象外。f_bedslide 有効時のみ確保)
    real, allocatable :: hl(:,:)        ! 溶岩厚 (m 溶岩柱。幾何面積基底。水柱でない
                                        ! ため S 台帳には算入しない。m_lavaflow が
                                        ! 確保・更新・保存する。fn_lavaflow 未指定
                                        ! なら未確保。lava_plan.md)
    real, allocatable :: tl(:,:)        ! 溶岩の深さ平均温度 (°C。溶岩のないセルは 0。
                                        ! m_lavaflow が f_lvtemp=1 のときだけ確保・
                                        ! 更新・保存する。lava_plan.md §8)
    real, allocatable :: hd(:,:)        ! 流動流木柱状量 (m3/m2 = m。貯留の意味論は
                                        ! h・hs と同一)。移流は swflow_enc がステップ
                                        ! 内で行い(dw_active)、発生・停止・再流動は
                                        ! m_driftwood が担う。確保・保存は
                                        ! m_driftwood_init(有効時のみ)。§50
    real, allocatable :: wd(:,:)        ! 堆積流木 (m3/m2。柱状量。m_driftwood が
                                        ! 確保・更新・保存し、m_output が Wd 場を
                                        ! 書く。fn_driftwood 未指定なら未確保。§50)
    real, allocatable :: wdmax(:,:)     ! 流木の期間最大到達量 max(hd+wd)
                                        ! (f_out_wd 指定時のみ確保。save 対象外。§7)
    logical :: dw_active = .false.      ! 流木輸送の有効化(m_driftwood_init が設定。
                                        ! swflow_enc がステップ内で s%hd を移流する)
    real, allocatable :: dwz(:,:)       ! 立木の侵食連行が侵食を測る基準の地盤高 (m。計算の始めの
                                        ! s%z。確保・保存は m_driftwood。規定底面運動の変位は
                                        ! m_bedmotion が一緒に加える。§219)
    real :: dw_sg = 0.0                 ! 流木の材比重(m_driftwood_init が設定。
                                        ! m_bldgdebris が荷重の付加質量に使う。§63.3)
    real, allocatable :: wj(:,:)        ! 集積流木 (m3/m2。柱状量。基底は hd・wd と同じ)。
                                        ! 捕捉セル(fn_dwtrap)で流動流木から移る台帳で、
                                        ! 動かない。確保・更新・保存は m_driftwood
                                        ! (fn_dwtrap 指定時のみ)。§50.7
    logical :: dw_jam = .false.         ! 集積流木の抵抗を運動方程式に入れる
                                        ! (m_driftwood_init が設定。swflow_enc が
                                        ! ステップ頭で s%wj のハロを交換し、辺の半陰の
                                        ! 抗力項に足す。§50.7)
    real :: dw_jamk = 0.0               ! 集積の抵抗の係数 κ0 = 2 C_D / (π d (1−φ)³) (1/m)
    real :: dw_jamphi = 0.0             ! 集積体の充填率 φ(水柱に占める実材積の割合の上限)
    logical :: vl_active = .false.      ! 木の流出と倒伏の有効化(m_vegloss_init が設定。
                                        ! swflow_enc・geomorph・driftwood・bedmotion が下の
                                        ! 配列を読み書きする判定。§208)
    real, allocatable :: vgs(:,:)       ! 立っている木の割合(0〜1。木を管理しないセルは −1)。
                                        ! 確保・更新・保存は m_vegloss、m_output が Vs 場を書く
    real, allocatable :: vgf(:,:)       ! 樹木の抵抗 C_D·a に掛ける割合 r_b + (1 − r_b)·vgs
                                        ! (木を管理しないセルと、すべて立っているセルは 1。
                                        ! m_vegloss が更新してハロまで交換し、swflow_enc が読む)
    real, allocatable :: vgz(:,:)       ! 侵食を測る基準の地盤高 (m。計算の始めの s%z。
                                        ! 規定底面運動の変位は m_bedmotion が一緒に加える)
    real, allocatable :: vgl(:,:)       ! このステップに流木へ渡す立木の割合(m_vegloss が書き、
                                        ! m_driftwood が直後に読む。木を管理しないセルは −1。
                                        ! fn_driftwood の指定があるときだけ確保)
    real, allocatable :: vgm(:,:)       ! 残っている根の強さに対するモーメントの比の期間最大
                                        ! (f_out_vgs 指定時のみ確保。save 対象外。§7)
    real, allocatable :: hbd(:,:)       ! 流動瓦礫柱状量 (m3/m2 = m。貯留の意味論は
                                        ! h・hd と同一)。移流は swflow_enc がステップ
                                        ! 内で行い(bd_active)、破壊・停止・再流動は
                                        ! m_bldgdebris が担う。確保・保存は
                                        ! m_bldgdebris_init(有効時のみ)。§63
    real, allocatable :: wbd(:,:)       ! 堆積瓦礫 (m3/m2。柱状量。m_bldgdebris が
                                        ! 確保・更新・保存し、m_output が Bd 場を書く)
    real, allocatable :: wbdmax(:,:)    ! 瓦礫の期間最大到達量 max(hbd+wbd)
                                        ! (f_out_wbd 指定時のみ確保。save 対象外。§7)
    real, allocatable :: bds(:,:)       ! 家屋の破壊率 1 − wbs/wbs0(導出量。f_out_bds
                                        ! 指定時のみ確保。m_output が Bs 場を書く)
    real, allocatable :: fdmax(:,:)     ! 流木・瓦礫込み最大流体力 (h+(1+s)hs+sg_log·hd
                                        ! +sg_bd·hbd)·V² (m3/s2。f_out_fdmax 指定時のみ
                                        ! 確保。save 対象外。既存 F9999 の定義は不変)
    logical :: bd_active = .false.      ! 瓦礫輸送の有効化(m_bldgdebris_init が設定。
                                        ! swflow_enc がステップ内で s%hbd を移流する)
    ! --- 漂流物の見込みの数(1 隻なら、いる確率)。第 3 添字は群の番号。確保・更新・保存は m_drifters
    !     (fn_drifters 有効時のみ)、m_output が Pf・Ps・Pt の場を書く。§267 ---
    logical :: df_active = .false.      ! 漂流物の有効化(m_drifters_init が設定)
    real, allocatable :: dfn(:,:,:)     ! 流れている分 (1/m2。柱状量。貯留の意味論は h・hd と同一)。移流と
                                        ! 広がりは swflow_enc がステップ内で行い(drift_advect)、出発・座礁・
                                        ! 到着は m_drifters が担う
    real, allocatable :: dfs(:,:,:)     ! 座礁した分 (1 セルあたりの数。動かないので柱状量にしない)
    real, allocatable :: dfw(:,:,:)     ! 出発前の分 (同上)
    real, allocatable :: dft(:,:,:)     ! セルにいた時間の見込み (数 × s。地図を書く計算だけ確保。save 対象外)
    real(real64), allocatable :: dfx(:,:,:)  ! このステップに系外と出入りした数の行部分和 (js:je, 1:5, 群)。
                                        ! 第 2 添字は advect_scalar・stage_scalar_reset の xrow の列。m_drifters が
                                        ! 台帳へ移してゼロに戻す
    real, allocatable :: df_draft(:)    ! 群の喫水 (m。境を越える水深がこれより浅い辺は通れない)
    real, allocatable :: df_disp(:)     ! 群の広がりの係数の、摩擦速度 × 水深の倍数(無次元)
    real, allocatable :: df_diff(:)     ! 群の広がりの係数の、一定の分 (m2/s)
    logical, allocatable :: df_on(:)    ! 運ぶ群か(動き出す時刻を過ぎた。全ランク同一)
    integer, allocatable :: df_box(:,:) ! 流れている分のあるセルを囲む長方形 (i1, i2, j1, j2。自帯の行だけ。帯ごとに
                                        ! 違う。空なら i1 > i2)。計算する範囲を絞るためのもので、結果に影響しない
    real :: geo_morfac = 0.0 ! geomorph の地形時間加速係数(m_geomorph_init が設定。
                             ! 0 = geomorph 無効。m_glacier_init が「morfac は
                             ! 全プロセス共通の1個」の検査に使う。§45)
    real :: gl_ir = 0.0      ! 氷の密度比 ρi/ρw(m_glacier_init が設定。himean の
                             ! 水当量換算に使う。fn_glacier 無効時は未使用)
    real, allocatable :: fxg(:,:)       ! 浸透フラックスの記録 (m。gwflow の鉛直交換が
                                        ! 書き、m_wq が読んでゼロ戻し。§30 の契約。
                                        ! 確保は m_wq_init(f_wq_infil=1 のときのみ))
    real, allocatable :: fxci(:,:)      ! 地表→管路(枡流入)交換量の記録 (m。fxg と
                                        ! 同じ契約: m_gwflow_conduit が書き、m_wq が
                                        ! 読んでゼロ戻し。確保は m_wq_init(管路連携
                                        ! wq_gwc_conc 指定かつ f_wq_gwc_in=1 のみ)。§30)
    real, allocatable :: fxco(:,:)      ! 管路→地表(噴出・陸側吐口)交換量の記録 (m。
                                        ! 同上。確保は m_wq_init(管路連携指定時)。§30)
    real, allocatable :: fxd(:,:)       ! 溶食(f_dissol)用の涵養量の積算 (m。fxg と同型の
                                        ! 契約: gwflow の鉛直交換が書き(dissol_src=2 なら
                                        ! geomorph 自身が降雨を積む)、m_geomorph が地形更新
                                        ! ごとに読んでゼロ戻し。確保は m_geomorph_init。
                                        ! 更新間隔の途中の値は geomorph_dissol.dat で save。§86)
    real, allocatable :: fxdi(:,:)      ! 溶食用の吸込穴(管路層の枡)流入量の積算 (m。
                                        ! m_gwflow_conduit が書く。同上。dissol_sink=1 のみ確保)
    real, allocatable :: fxdr(:,:)      ! 溶食用の岩への涵養量の積算 (m。土層/層2 → 管路層の
                                        ! 交換量。m_gwflow_conduit が書く。同上。dissol_src=4,5
                                        ! のみ確保 = 地下水面より下では涵養がなく溶食が止まる。§86.8)
    real, allocatable :: crs(:,:)       ! ため池(rscap)の質量プール (g/m2。幾何面積
                                        ! 基底 = cg と同基底。吸収同伴で蓄積・減衰のみの
                                        ! シンク(あふれ水は吸収されないため放出経路
                                        ! なし)。m_wq が確保・更新・保存。§30.7)
    real, allocatable :: fxr(:,:)       ! ため池(rscap)吸収量の記録 (m。h 基底。
                                        ! boundary_h が書き、m_wq が読んで crs へ
                                        ! 同伴しゼロ戻し。fxg と同型の契約。
                                        ! 確保は m_wq_init(rscap 存在時のみ)。§30.7)
    real, allocatable :: fxs(:,:)       ! 飽和湧出に同伴した地下質量の記録 (g/m2。
                                        ! 幾何面積基底 = cg と同基底。m_gwflow_lateral が
                                        ! 書き、m_wq が読んで地表 cq へ還元しゼロ戻し。
                                        ! fxg と同型の契約。確保は m_wq_init
                                        ! (f_wq_infil=1 のみ)。§30 W3)
    real(real64), allocatable :: cqx(:,:) ! 輸送物質 cq の系外との出入りの記録 (g。行部分和
                                        ! (js:je, 1:7)。1 = 海セルへの流出、2 = 開いた辺から
                                        ! 外への流出、3 = 開いた辺から内への流入(区間流入の
                                        ! 濃度・側方 Neumann の鏡像濃度)、4 = 水位規定セルへの
                                        ! 流出、5 = 水位規定セルからの流入、6 = 取水で系外へ
                                        ! 持ち出した量(吐口のないポンプ・域外分水・内部ソースの
                                        ! 吸い込み・井戸揚水。§30.10)、7 = 海セルから陸への
                                        ! 流入(cq_sea > 0 のときだけ。§145)。m_swflow_enc の
                                        ! advect_scalar(1〜3・7。更新と同じ流束)と水位規定セルの
                                        ! 置き直し stage_scalar_reset(4・5)、boundary_h の
                                        ! 取水と m_gwflow_pump の揚水(6)が書き、m_wq が読んで
                                        ! 台帳へ移しゼロ戻し。fxg と同型の契約。確保は
                                        ! m_wq_init(水質有効時)。§30.9)
    real, allocatable :: fxsli(:,:)     ! 地表→層1 の浸透量の記録 (m。h 基底。淡塩2層の
                                        ! 配分用。gwflow の鉛直モデルが書き、m_saltwater が
                                        ! 読んでゼロ戻し。fxg と同型の契約。確保は
                                        ! m_saltwater_init(f_salt_exch=1 のみ)。§47.5)
    real, allocatable :: fxslo(:,:)     ! 層1→地表 の飽和湧出量の記録 (m。同上の契約。
                                        ! m_gwflow_lateral が書く。§47.5)
    real, allocatable :: hgsnap(:,:)    ! 層1の側方流の直前の hg・h の写し(帯+ハロ。
    real, allocatable :: hsnap(:,:)     ! gwflow_lateral_calc がハロ交換の直後に写し、
                                        ! m_saltwater の塩水 zone が合計と同じ状態で
                                        ! 水頭を評価するのに使う。確保は m_saltwater_init
                                        ! (f_salt_gw=1 のみ)。§47.7)
    real, allocatable :: hload(:,:)     ! 湛水の底の塩水層の重さを淡水の水頭に直した割増し
                                        ! ε·min(hss, h) (m。帯+ハロ)。gwflow_lateral_calc が
                                        ! 写し hgsnap/hsnap と同時に計算し、層1の側方流・
                                        ! 塩水 zone・海側境界が土層の満杯なセルの水頭に足す。
                                        ! 確保は m_saltwater_init(f_salt_surf=1 かつ
                                        ! f_salt_gw=1 のみ)。§151)
    real, allocatable :: frofac(:,:)    ! 凍土の浸透低減係数 [fro_fmin,1](m_gwflow_frost
                                        ! が書き、鉛直浸透モデルが浸透能に乗じる。
                                        ! 確保は gwflow_frost_init(f_gwfrost=1 のみ)。§16.4)
    real, allocatable :: kbed(:,:)      ! 河床交換能 (m/s。河道セルのみ >= 0、非河道セルは
                                        ! 負の番兵)。m_gwflow_bed が init で構築する静的係数。
                                        ! 鉛直浸透モデルが河道セルの浸透能を置き換え、層1の
                                        ! 側方流が河道・非河道間エッジの流量上限に使う。
                                        ! 確保は gwflow_bed_init(f_gwbed=1, 2)。§16.5。
                                        ! f_gwbed=2 では河床層の透水係数 K_b。§157)
    real, allocatable :: kbleak(:,:)    ! 河床の漏水係数 λ = K_b/M (1/s。河道セルのみ >= 0、
                                        ! 非河道セルは負の番兵)。m_gwflow_bed が init で構築
                                        ! する静的係数(漏水係数形)。層1の側方流・塩水 zone が
                                        ! 河道・非河道間エッジに直列抵抗の係数を掛け、鉛直
                                        ! 浸透モデルが河道セルの鉛直交換を決める。
                                        ! 確保は gwflow_bed_init(f_gwbed=2 のみ)。§157)
    real, allocatable :: gwwlk(:,:,:)   ! 薄い止水壁の漏水係数 λ = K_w/t_w (1/s。エッジごと =
                                        ! 所有4成分。形と格納規約は側方流のエッジ流量と同じ。
                                        ! 負 = 壁なし)。m_gwflow_wall が init で構築する静的
                                        ! 係数。層1の側方流・塩水 zone・海側境界が、壁のある
                                        ! エッジの流量に直列抵抗の係数を掛ける
                                        ! (m_gwflow_lateral の gw_wall_factor)。確保は
                                        ! gwflow_wall_init(f_gwwall=1 のみ)。§235)
    real, allocatable :: gwwcr(:,:,:)   ! 同じ壁の天端の標高 (m。エッジごと。同上)
    real, allocatable :: gwwwl(:,:,:)   ! 壁を横切る斜めの配分を壁沿いの軸エッジへ振り替えた
                                        ! 有効通過幅 (m。エッジごと。f_gwwall=1 かつ
                                        ! f_gw_opening=1 のときだけ確保。同上)
    logical :: gw_refill = .false.      ! 層1の側方流で満ちていたセルが容量を下回ったら、同じ
                                        ! ステップで湛水から補う(鉛直が Green-Ampt のとき。
                                        ! gwflow_greenampt_init が立て、lateral_core が読む。§198)
    logical, allocatable :: gwseal(:,:) ! K_sv = 0(マップで指定した不浸透)のセル。上の補充を
                                        ! しない。確保は gwflow_greenampt_init(K_sv のマップに
                                        ! 0 があるときのみ。§198)
    logical :: wq_active = .false.  ! 水質輸送の有効化(m_wq_init が設定。
                                    ! swflow_enc がステップ内で s%cq を移流する)
    real :: cg_rginv = 1.0          ! 地下輸送の移流分担率 1/R(遅延化係数 wq_rg の
                                    ! 逆数。m_wq_init が設定し、m_gwflow_lateral が
                                    ! 側方移流と湧出同伴の実効濃度に乗じる。§30 W3)
                                    ! m_gwflow_pump の揚水の同伴にも乗じる(§30.10)
    real :: cg_csat = -1.0          ! 水質の溶解度 (g/m3。負 = 上限なし)。m_wq_init が
                                    ! 設定し、m_gwflow_lateral・m_gwflow_pump が地下水と
                                    ! 一緒に動かす濃度 cg/hg の上限に使う(§145)
    real :: cq_kd = 0.0             ! 水質の平衡分配係数 Kd (m3/kg。0 = 分配なし)。
                                    ! m_wq_init が設定し、boundary_h が取水で運ぶ
                                    ! 溶存分 fd = 1/(1 + Kd·ρs·hs/vh) に使う(§30.10)
    real :: cq_sea = 0.0            ! 海域マスクの海セルから陸へ入る水の水質の濃度
                                    ! (g/m3。0 = 清水)。m_wq_init が設定し、swflow_enc の
                                    ! 輸送カーネルが海セルを供給元とする面の濃度に使う(§145)
    real :: cq_diff = 0.0           ! 水質の水平の混合係数 D (m2/s。0 = 混合なし)。
                                    ! m_wq_init が設定し、swflow_enc の輸送カーネルが
                                    ! 濃度の勾配に比例する流束を足す(§145)
    real :: cq_dl = 0.0             ! 水質の分散の係数(D ÷ h u*。無次元): 流れの方向 α_L(0 = 分散なし)と、
    real :: cq_dt = 0.0             ! 横断の方向 α_T(<= α_L)。m_wq_init が設定し、swflow_enc の輸送カーネルが
                                    ! 流れの向きに合わせた分散の流束を足す(§243)
    real :: hs_dl = 0.0             ! 浮遊砂の分散の係数(D ÷ h u*。無次元): 流れの方向 α_L(0 = 分散なし)と、
    real :: hs_dt = 0.0             ! 横断の方向 α_T(<= α_L)。m_geomorph_init が設定し(susp_disp_l・susp_disp_t)、
                                    ! 使い方は cq_dl・cq_dt と同じ(§255)
    logical :: sed_active = .false. ! 浮遊砂輸送の有効化(m_geomorph_init が設定。
                                    ! swflow_enc がステップ内で s%hs を移流する)
    real :: sed_sgrav = 0.0         ! 土粒子の水中比重 s(m_geomorph_init が
                                    ! sed_active とともに設定。fmax の混合密度
                                    ! 係数 ρm/ρw = 1+sC に使用。無効時 0 = 水)
    real :: sed_wf = 0.0            ! 浮遊砂の沈降速度 (m/s。f_suspend 有効時のみ
                                    ! >0。m_geomorph_init が設定し、m_wq の
                                    ! Kd 分配(wq_kd)が粒子態の沈降に読む。§30.6)
    logical :: debris_active = .false. ! 土石流モデルの有効化(m_geomorph_init が
                                    ! 設定。swflow_enc が運動量へ hs を算入し、
                                    ! 抵抗則を切り替える。debris_plan.md §2.3-2.4)
    logical :: rainero_active = .false. ! 雨滴侵食(f_wash の雨滴の項 wash_kr > 0・
                                    ! f_splash)の有効化(m_geomorph_init が設定。
                                    ! 水田貯留の集水面積率との併用の停止に使う。§127.13)
    real :: hmean
    real :: cnmax
    integer :: it0 = 0       ! 時間ループの開始ステップ(フレッシュランは 0。
                             ! restore 時は save 記録の it から継続する = 時間軸は
                             ! 絶対時刻1本で、s%t = t0 + dt*it の式が中断なしランと
                             ! 全ステップでビット同一になる。§7)
    integer :: ifn = 0       ! 出力ファイル通し番号(run_main が更新。save に記録し
                             ! restore 時は続き番号から再開する)
    integer :: n_valcells               ! number of valid cells
    integer :: n_exfluxes               ! number of excessive fluxes
    integer :: n_runge                  ! number of Runge-Kutta flux calculations
    integer :: un_log                   ! ログファイルの装置番号
    type(t_initial) :: ini              ! 解釈済み初期条件
    type(t_state4prt) :: sp             ! 画面出力用
    logical :: initialized = .false.
  end type



  ! user_initial submodule の入口(個々のルーチンへの分岐と識別名簿は
  ! submodule 側に閉じる。ルーチンの追加は user_initial.f90 だけで完結する)
  interface
    module function user_initial_defined(name) result(res)
      character(len=*), intent(in) :: name
      logical :: res
    end function
    module function user_initial_names() result(names)
      character(len=:), allocatable :: names
    end function
    module subroutine user_initial_run(p, g, s, name)
      type(t_sysparam), intent(in) :: p
      type(t_geoinfo), intent(in) :: g
      type(t_state), intent(inout) :: s
      character(len=*), intent(in) :: name
    end subroutine
  end interface


  ! ---- save/restore 形式の版 ----
  !   仕様変更日の日付文字列。save の並び・成分・メタデータ・圧縮形式を
  !   変更したら必ずこの日付を更新する(restore 時の照合に使う。§7)。
  !   同日に複数回変更した場合は英字サフィックスで区別する
  character(len=*), parameter :: save_version_cur = "2026-10-04b"
  integer, parameter :: n_state_save = 6     ! state.dat の成分数(h,z,hrs,hg,sd,hs)


contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! 状態構造体を初期化
!----------------------------------------------------------------------
subroutine m_state_init(s, p, g)
  type(t_state), intent(out) :: s
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_list_initial) :: list
  type(t_state) :: ts    ! 初期化用の全域一時状態(h, u, v, z のみ確保。
                         ! 全ランクが全域で冗長に初期化し、最後に帯を切り出す。
                         ! user フックと fill_depression の「全域添字」契約を
                         ! 帯確保の下でも保つための方式。developer.md §11)

  ! メモリ確保
  allocate(s%h(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%u(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%v(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%m(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%n(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%qq(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%vv(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%e(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%z(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%pre(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%prh(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%hrs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  ! 空隙率と有効慣性係数は入力係数(帯)の写しを状態として持つ(§63)
  allocate(s%gv(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = g%gv(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh))
  allocate(s%lm(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = g%lm(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh))
  allocate(s%af(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  s%af(:,dcp%jsh:dcp%jeh) = s%gv(:,dcp%jsh:dcp%jeh)   ! 実効平面積率の初期値 = gv
  s%gv_gw = g%gv_active                                 ! 地下と地表の受け渡しの換算(gw_to_h ほか。§148.7)
  allocate(s%hg(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  ! 土層厚 sd は利用モジュール(fn_geomorph / fn_gwflow)があるときのみ
  ! 確保する(§0 方針8: 有効化しないモデルはメモリを確保しない)。
  ! state は list を読まない層のためファイル指定の有無で判定する
  ! (bucket 等 sd 不要モデルでも確保される粗い判定 = 既知の妥協)
  if (len_trim(p%fn_geomorph) > 0 .or. len_trim(p%fn_gwflow) > 0) then
    allocate(s%sd(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  allocate(s%hs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%tide(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%hmax(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%hmaxt(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%vvmax(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%qqmax(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%qqdir(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%qdir(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%qqt(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%qcum(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%fr(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%cn(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(s%ddir1(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)
  allocate(s%ddir8(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)

  ! 土砂災害の危険度統計(指定時のみ確保 = 無効時ゼロコスト。§28.9。
  ! 前提条件(土砂モジュール・f_slide)の検証は m_geomorph_init が行う)
  if (p%f_out_dmax > 0 .or. p%f_out_dmaxt > 0) then
    allocate(s%dmax(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(s%dmaxt(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  if (p%f_out_fmax > 0) allocate(s%fmax(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (p%f_out_fs > 0) then
    allocate(s%fs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = -1.0)
    allocate(s%fsmin(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = -1.0)
  end if

  ! 初期条件設定ファイル読み込み(fn_initial 未指定なら読まず、
  ! t_list_initial の既定値=乾いた状態 h=0 から開始する。
  ! 空文字のまま open して実行時エラーになる実バグの修正 2026-08-14)
  if (len_trim(p%fn_initial) > 0) call list_initial_read(p, list)

  ! 周期境界(§272)では、格子の端を排水口とみなす窪地の充填と、写しの行をそろえる保証のない
  ! user フックを併用しない
  if (dcp%nwrap > 0) then
    if (list%f_fill_depres > 0) then
      call par_stop("list_initial: f_fill_depres cannot be combined with the periodic boundary")
    end if
    if (len_trim(list%f_user_routine) > 0) then
      call par_stop("list_initial: f_user_routine cannot be combined with the periodic boundary")
    end if
  end if

  ! 解釈済み初期条件を構築する(層契約: list は生値のまま、解釈はここ)
  ts%ini%f_htype = list%f_htype
  ts%ini%f_uvtype = list%f_uvtype
  ts%ini%f_fill_depres = list%f_fill_depres
  ts%ini%h0 = list%h0
  ts%ini%e0 = list%e0
  ts%ini%u0 = list%u0
  ts%ini%v0 = list%v0
  ts%ini%h0_rw = list%h0_rw
  ts%ini%fn_hinit = list%fn_hinit

  ! --- 初期条件は全域一時状態 ts 上で全ランク冗長に構築する ---
  ! 窓形(窓±ハロ。全域添字。全ランク同形なので par_bcast_cell が成立する。
  ! 各ランクの帯+ハロを含む。§82)
  associate (i1 => g%iwh(1), i2 => g%iwh(2), j1 => g%jwh(1), j2 => g%jwh(2))
  allocate(ts%h(i1:i2, j1:j2), source = 0.0)
  allocate(ts%u(i1:i2, j1:j2), source = 0.0)
  allocate(ts%v(i1:i2, j1:j2), source = 0.0)
  allocate(ts%z(i1:i2, j1:j2), source = 0.0)
  allocate(ts%hrs(i1:i2, j1:j2), source = 0.0)
  allocate(ts%hg(i1:i2, j1:j2), source = 0.0)
  allocate(ts%sd(i1:i2, j1:j2), source = 0.0)
  allocate(ts%hs(i1:i2, j1:j2), source = 0.0)
  end associate

  call m_state_updatetime(s, p, 0)
  call set_z(p, g, ts)
  call set_h(p, g, ts)     ! set_z()よりも後に実行
  call set_uv(p, g, ts)

  s%n_valcells = 0           ! number of valid cells
  s%n_exfluxes = 0           ! number of excessive fluxes
  s%n_runge = 0              ! number of Runge-Kutta flux calculations

  if (p%f_state_restore > 0) call restore_state(p, ts)

  ! ユーザールーチンによる初期条件をセット(全域添字契約: ts に書く)。
  ! 指定は f_user_routine(識別名。trim 後完全一致)。
  ! 個々のルーチンへの分岐は user_initial submodule 内。実行は全ランク冗長。
  ! restore 時は名前の検証だけ行い実行しない: 保存状態が正本であり、
  ! 加算型のフック(wave_hump 等)を復元値に重ねると初期擾乱が二重に
  ! 乗る(リスタート往復ビット一致で実検出)。フックによる地形改変
  ! (壁等)は保存された z に含まれているので、スキップしても失われない
  if (len_trim(list%f_user_routine) > 0) then
    if (.not. user_initial_defined(list%f_user_routine)) then
      call par_stop("list_initial: undefined f_user_routine: "//trim(list%f_user_routine)// &
                    " (defined: "//user_initial_names()//")")
    end if
    if (p%f_state_restore <= 0) call user_initial_run(p, g, ts, list%f_user_routine)
  end if

  ! --- 担当帯(+ハロ)を切り出す。ts はスコープ終了で自動解放 ---
  s%h(:,:) = ts%h(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  s%u(:,:) = ts%u(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  s%v(:,:) = ts%v(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  s%z(:,:) = ts%z(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  s%hrs(:,:) = ts%hrs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  s%hg(:,:) = ts%hg(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  if (allocated(s%sd)) s%sd(:,:) = ts%sd(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  s%hs(:,:) = ts%hs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  s%ini = ts%ini
  s%it0 = ts%it0        ! restore 時は save 記録の it(フレッシュランは 0)
  s%ifn = ts%ifn        ! restore 時は save 記録の出力番号(続き番号で再開)

  ! 初期水位をセット
  s%e(:,:) = s%z(:,:) + s%h(:,:)

  ! 計算対象セルの数をセット(海域は除く)
  ! カウント自体は m_geoinfo_init 内(sw が全域のゾーン1)で実施済み。
  ! ここ(ゾーン2)で sw を全域添字で読んではならない(帯縮小済みのため。
  ! 実際に np=2 で1セル誤除外し S がずれた実バグ)
  s%n_valcells = g%n_valcells

  ! 状態ログファイルをオープン
  !   ログファイルを出力するのはランクゼロのみ
  if (is_root) s%un_log = open_logfile()

  s%initialized = .true.

contains
  function open_logfile() result(un)
    integer :: un
    character(:), allocatable :: fname
    fname = trim(p%dir_result) // "/" // trim(p%fn_log)
    open(newunit=un, file=fname, status='replace')
  end function 

end subroutine

!----------------------------------------------------------------------
! 統計量を計算

!----------------------------------------------------------------------
! セル (i,j) の空隙率を gvnew に変える(§63.1 A2・§63.13。空隙率を変える唯一の経路)
!   空隙面積基底の柱状量(h, hs, hrs と、確保されていれば hsk, hd, wd, wj, cq, hss,
!   hbd, wbd, dfn。空隙面積基底の柱状量を新設するモジュールはここに追記する)に
!   r = gv_old/gv_new を掛け、体積 = 柱状量 × gv × A を機械精度で保存する。s%lm = gv + (1−gv)·cm を再計算し、e = z + h と af(gv の因子
!   だけ比例更新。wfrac・湿潤率の因子は不変)を追随させる。
!   触れないもの: 幾何面積基底の量(swe, hi, hl, hb, cg, bp, wst 等)、地下
!   貯留 hg 系(セルの面積あたり。地表との受け渡しは gw_to_h・浸透の af で
!   体積を合わせる。§148.7 = 家屋の破壊は地下水に影響しない)、線流量 m/n と
!   流速(次ステップの運動量式が新しい h で更新する。運動量の保存は
!   二次の効果として受容)。
!   呼び出し側の契約: 自帯 js..je のセルだけを更新し、更新後に
!   par_halo_cell(s%gv)・par_halo_cell(s%lm)・par_halo_cell(s%af) を行うこと(運動量項が
!   ±1 近傍の gv・lm を平均し、堤防の越流の追い越し上限が隣の行の af を読む。§128)。gvnew >= gv_old のみ(第1段 = 破壊で空隙が増える
!   方向)。gvnew == gv_old は no-op
!----------------------------------------------------------------------
subroutine m_state_set_gv(p, s, i, j, gvnew)
  type(t_sysparam), intent(in) :: p      ! cm(家屋の付加質量力係数)
  type(t_state), intent(inout) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: gvnew
  real :: r
  if (gvnew == s%gv(i,j)) return
  if (gvnew < s%gv(i,j) .or. gvnew > 1.0) then
    call par_stop("m_state_set_gv: the void ratio may only increase towards 1 " &
                  //"(gv_old <= gv_new <= 1)")
  end if
  r = s%gv(i,j) / gvnew
  if (sect_cell(s, i, j)) then
    ! 断面形 σ のセルの h は水位としての水深なので、体積(矩形換算水深)を
    ! r 倍にして水深を求め直す(§26.2。下の柱状量は元々体積の単位)
    s%h(i,j) = sect_h_of(s, i, j, sect_vh(s, i, j, s%h(i,j)) * r)
  else
    s%h(i,j) = s%h(i,j) * r
  end if
  s%hs(i,j) = s%hs(i,j) * r
  if (allocated(s%hsk)) s%hsk(i,j,:) = s%hsk(i,j,:) * r   ! 粒径階ごとの土砂柱も同じ比で(§139)
  s%hrs(i,j) = s%hrs(i,j) * r
  if (allocated(s%hd)) s%hd(i,j) = s%hd(i,j) * r
  if (allocated(s%wd)) s%wd(i,j) = s%wd(i,j) * r
  if (allocated(s%wj)) s%wj(i,j) = s%wj(i,j) * r
  if (allocated(s%cq)) s%cq(i,j) = s%cq(i,j) * r
  if (allocated(s%hss)) s%hss(i,j) = s%hss(i,j) * r
  if (allocated(s%hbd)) s%hbd(i,j) = s%hbd(i,j) * r
  if (allocated(s%dfn)) s%dfn(i,j,:) = s%dfn(i,j,:) * r   ! 漂流物(座礁・出発前は 1 セルあたりの数なので不変。§267)
  if (allocated(s%wbd)) s%wbd(i,j) = s%wbd(i,j) * r
  s%af(i,j) = s%af(i,j) / r
  s%gv(i,j) = gvnew
  s%lm(i,j) = gvnew + (1.0 - gvnew) * p%cm
  s%e(i,j) = s%z(i,j) + s%h(i,j)
end subroutine

!----------------------------------------------------------------------
subroutine m_state_calcstat(s, p, g)
  type(t_state), intent(inout) :: s
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  real :: hmax
  real :: vvmax
  real :: ht
  real :: qqmax
  real :: cnmax
  ! 診断集約の総和は PREC によらず real64 で行う(単精度ビルドでの
  ! 桁落ち防止。倍精度ビルドでは real64=既定 real で従来と同一。§1)
  real(real64) :: hsum
  real(real64) :: hsum_j(dcp%js:dcp%je)
  real(real64) :: hgsum
  real(real64) :: hgsum_j(dcp%js:dcp%je)
  real(real64) :: swesum_j(dcp%js:dcp%je), swesum
  real(real64) :: hisum_j(dcp%js:dcp%je), hisum
  real(real64) :: vzsum_j(dcp%js:dcp%je), vzsum
  real(real64) :: sfsum_j(dcp%js:dcp%je), sfsum
  real(real64) :: pdsum_j(dcp%js:dcp%je), pdsum
  real :: qcumf
  real :: dtpdx     ! dt / min(dx, dy)
  real :: cosdir
  real :: cc
  real :: rmax(4)      ! 全ランク集約用 [hmax, vvmax, qqmax, cnmax]
  integer :: nglob(2)  ! 全ランク集約用 [n_exfluxes, n_runge]
  integer :: i, j

  hsum = 0
  hsum_j(:) = 0.0
  hgsum = 0
  hgsum_j(:) = 0.0
  swesum_j(:) = 0.0
  hisum_j(:) = 0.0
  hmax = 0
  vvmax = 0
  qqmax = 0
  cnmax = 0
  qcumf = p%dt / g%dx / g%dy / s%n_valcells * 1000
  dtpdx = p%dt / min(g%dx, g%dy)

  !$omp parallel do schedule(dynamic) private(i, j, cosdir, cc, ht), & 
  !$omp reduction(max: hmax, vvmax, qqmax, cnmax) &
  !$omp   default(none) shared(dcp, g, s, hsum_j, swesum_j, hisum_j, hgsum_j, p, dtpdx, qcumf)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) == 0) cycle
      ! 海セル(sw>0)は「解かない・水位を強制する」セル(§23)なので、
      ! 貯留の総和(S 列)と最大値統計の対象外。分母 n_valcells は元から
      ! 海セルを除いており、分子だけが海セルの一定の水柱 hsea0(潮位
      ! 無効時は初期水深)を含んでいた不整合の修正(2026-10-22。§23.1)
      if (g%sw(i,j) > 0) cycle
      ! ため池・ダムの貯留(hrs)は h と独立に貯水量へ計上する
      ! (h=0 のセルでも貯留は存在する。ゼロ加算はスキップ=従来ケースと
      !  総和のビット一致を保つ)。河道幅のセルのため池の水は、地表水と同じく
      ! 河道の平面(wfrac)に載る(§218。幅のないセルは wfrac = 1)
      if (s%hrs(i,j) > 0.0) then
        hsum_j(j) = hsum_j(j) + real(s%hrs(i,j), real64) * s%gv(i,j) * wfr_of(s, i, j)
      end if
      ! 積雪は乾燥セルにも存在するため h 判定より前に計上する(§31)
      if (allocated(s%swe)) then
        if (s%swe(i,j) > 0.0) swesum_j(j) = swesum_j(j) + s%swe(i,j)
      end if
      ! 氷河の氷も同様(氷厚のまま総和し、平均化の際に水当量へ換算。§45)
      if (allocated(s%hi)) then
        if (s%hi(i,j) > 0.0) hisum_j(j) = hisum_j(j) + s%hi(i,j)
      end if
      ! 地下水も乾燥セルに存在するため h 判定より前に計上する
      ! (浸透で乾いたセルの hg が S_grnd から漏れ、S_total が見かけ上
      !  減る実バグの修正 2026-08-14。ゼロ加算はスキップ=湿潤のみの
      !  既存ケースと総和のビット一致を保つ)
      if (s%gw_active) then
        if (s%hg(i,j) > 0.0) hgsum_j(j) = hgsum_j(j) + s%hg(i,j)
        if (allocated(s%hg2)) then
          if (s%hg2(i,j) > 0.0) hgsum_j(j) = hgsum_j(j) + s%hg2(i,j)
        end if
        if (allocated(s%hgc)) then
          if (s%hgc(i,j) > 0.0) hgsum_j(j) = hgsum_j(j) + s%hgc(i,j)
        end if
      end if
      if (s%h(i,j) <= 0) cycle
      if (s%h(i,j) > s%hmax(i,j)) then
        s%hmax(i,j) = s%h(i,j)                                 ! 最大水深
        s%hmaxt(i,j) = s%t / 60.                               ! 最大水深発生時刻(min)
      end if
      if (s%vv(i,j) > s%vvmax(i,j)) s%vvmax(i,j) = s%vv(i,j)   ! 最大流速
      ! 土砂災害の危険度統計(確保時のみ。§28.9。混合流動深 h+hs)
      if (allocated(s%dmax)) then
        ht = s%h(i,j) + max(s%hs(i,j), 0.0)
        if (ht > s%dmax(i,j)) then
          s%dmax(i,j) = ht                                     ! 最大流動深
          s%dmaxt(i,j) = s%t / 60.                             ! 発生時刻(min)
        end if
      end if
      if (allocated(s%fmax)) then
        ! 流体力 = (ρm/ρw)(h+hs)V² = (h + (1+s)hs)V²(混合密度
        ! ρm = ρw(1+sC)、C = hs/(h+hs) より。清水規格化 = 水のみでは
        ! u²h と厳密に同一。§28.9)
        ht = (s%h(i,j) + (1.0 + s%sed_sgrav) * max(s%hs(i,j), 0.0)) * s%vv(i,j)**2
        if (ht > s%fmax(i,j)) s%fmax(i,j) = ht                 ! 最大流体力
      end if
      if (s%qq(i,j) > 0.0) then
        cosdir = min(1.,max(-1.,s%m(i,j) / s%qq(i,j)))         ! 流向のcos
        s%qdir(i,j) = acos(cosdir) * sign(1., s%n(i,j))        ! 流向
        if (s%qq(i,j) > s%qqmax(i,j)) then
          s%qqmax(i,j) = s%qq(i,j)                             ! 最大流量
          s%qqdir(i,j) = s%qdir(i,j)                           ! 最大流量時の流向
          s%qqt(i,j) = s%t / 60.                               ! 最大流量発生時刻(min)
        end if
      end if
      cc = sqrt(p%gg * s%h(i,j))                               ! 長波の波速
      s%fr(i,j) = s%vv(i,j) / cc                               ! フルード数
      if (p%f_check_cfl >= 2) then
        s%cn(i,j) = s%vv(i,j) * dtpdx                          ! クーラン数(波速を無視)
      else
        s%cn(i,j) = (s%vv(i,j) + cc) * dtpdx                   ! クーラン数(波速を考慮)
      end if
      ! 真の貯水量: 空隙率 gv と河道幅の平面積率 wfrac で体積換算した水深
      ! (af = gv × wfrac × 湿潤率。gv も幅もないセルは 1)
      hsum_j(j) = hsum_j(j) + real(s%h(i,j), real64) * s%af(i,j)
      hmax = max(hmax, s%h(i,j))
      vvmax = max(vvmax, s%vv(i,j))
      qqmax = max(qqmax, s%qq(i,j))
      cnmax = max(cnmax, s%cn(i,j))
      s%qcum(i,j) = s%qcum(i,j) + (abs(s%m(i,j)) * g%dy + abs(s%n(i,j)) * g%dx) * qcumf
    end do
  end do
  !$omp end parallel do

  ! 断面形 σ のセルの貯水量の補正(§26.2): 上の h × af の af は浅水流の終わりの
  ! 水深の湿潤率 v/h を含み、その後に地下水などが h を変えると古くなるので、
  ! σ のセルは体積(矩形換算水深 × gv × wfrac)との差を足して真の体積にする。
  ! σ が無効なら何もしない(上の和の演算列は従来のまま)
  if (allocated(s%sdep)) then
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) == 0 .or. g%sw(i,j) > 0) cycle
        if (.not. sect_cell(s, i, j)) cycle
        if (s%h(i,j) <= 0) cycle
        hsum_j(j) = hsum_j(j) + (real(sect_vh(s, i, j, s%h(i,j)), real64) &
                    * s%gv(i,j) * wfr_of(s, i, j) - real(s%h(i,j), real64) * s%af(i,j))
      end do
    end do
  end if

  ! --- 全ランク集約 ---
  ! 総和は「全域窓の行部分和を j 昇順に並べて一括総和」で決定化
  ! (ランク数に依存しない)。max は順序不変な厳密演算なので allreduce。
  ! 事象カウント(ランク局所)は全ランク合計に集約してから使う。
  call par_sum_rows(hsum_j, hsum)
  ! 地下貯留の総和(collective なので判定 gw_active は全ランク同一)
  if (s%gw_active) then
    call par_sum_rows(hgsum_j, hgsum)
    s%hgmean = hgsum / s%n_valcells
  end if
  ! 積雪水量の総和(判定 allocated(s%swe) は namelist 由来 = 全ランク同一)
  if (allocated(s%swe)) then
    call par_sum_rows(swesum_j, swesum)
    s%swemean = swesum / s%n_valcells
  end if
  ! 氷河貯留の総和(判定 allocated(s%hi) は namelist 由来 = 全ランク同一)。
  ! 水当量への密度比換算 gl_ir は m_glacier_init が s に設定する
  if (allocated(s%hi)) then
    call par_sum_rows(hisum_j, hisum)
    s%himean = hisum / s%n_valcells * s%gl_ir
  end if
  ! VZ 貯留(§87)。既存の走査ループに手を入れず別ループで数える(無効時は
  ! 何もしない = 既存の総和の演算順は不変)。判定 vz_active は全ランク同一
  if (s%vz_active) then
    vzsum_j(:) = 0.0
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) == 0 .or. g%sw(i,j) > 0) cycle
        if (s%vzp(i,j) > 0.0) vzsum_j(j) = vzsum_j(j) + s%vzp(i,j)
      end do
    end do
    call par_sum_rows(vzsum_j, vzsum)
    s%vzmean = (vzsum + s%vzstore) / s%n_valcells
  end if
  ! 貯留関数法のタンク貯留(§106)。VZ と同じく別ループ(無効時は何もしない)
  if (s%sf_active) then
    sfsum_j(:) = 0.0
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) == 0 .or. g%sw(i,j) > 0) cycle
        if (s%sfp(i,j) > 0.0) sfsum_j(j) = sfsum_j(j) + s%sfp(i,j)
      end do
    end do
    call par_sum_rows(sfsum_j, sfsum)
    s%sfmean = (sfsum + s%sfstore) / s%n_valcells
  end if
  ! 水田のタンクの貯留(§127)。VZ と同じく別ループ(無効時は何もしない)。判定 pd_active は全ランク同一
  if (s%pd_active) then
    pdsum_j(:) = 0.0
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) == 0 .or. g%sw(i,j) > 0) cycle
        if (s%pdv(i,j) > 0.0) pdsum_j(j) = pdsum_j(j) + s%pdv(i,j)
      end do
    end do
    call par_sum_rows(pdsum_j, pdsum)
    s%pdmean = pdsum / s%n_valcells
  end if
  rmax = [hmax, vvmax, qqmax, cnmax]
  call par_allreduce_max(rmax)
  hmax  = rmax(1)
  vvmax = rmax(2)
  qqmax = rmax(3)
  cnmax = rmax(4)
  nglob = [s%n_exfluxes, s%n_runge]
  call par_allreduce_sumi(nglob)

  s%hmean = hsum / s%n_valcells                                ! 領域平均貯留高(m。
                                                               !   gv 換算+ため池・ダム貯留込み)
  s%cnmax = cnmax                                              ! 領域最大クーラン数(全域値)

  ! 画面出力ステップ内での最大値(画面出力時にリセットされる)
  s%sp%h = max(s%sp%h, hmax)
  s%sp%vv = max(s%sp%vv, vvmax)
  s%sp%qq = max(s%sp%qq, qqmax)
  s%sp%cn = max(s%sp%cn, cnmax)
  s%sp%n_exf = max(s%sp%n_exf, nglob(1))
  s%sp%runger = max(s%sp%runger, nglob(2) / (real(s%n_valcells) * 4) * 100)

end subroutine


!----------------------------------------------------------------------
! 時間情報を更新
!----------------------------------------------------------------------
subroutine m_state_updatetime(s, p, it)
  type(t_state), intent(inout) :: s
  type(t_sysparam), intent(in) :: p
  integer, intent(in) :: it
  s%it = it
  s%t = p%t0 + p%dt * it
  call t2ctime(s%t, s%ctime)
end subroutine


!----------------------------------------------------------------------
! 計算状態を画面に出力
!----------------------------------------------------------------------
subroutine m_state_printstate(p, s)
  ! 列は「ヘッダ名と値を同じ場所で積む」方式で組み立てる(addcol)。
  ! 列を追加・削除するときはヘッダと値がずれないよう addcol を使うこと
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(inout) :: s
  real :: progress      ! 進行割合(%)
  character(len=256) :: fmt, fmt0, hdr
  character(len=1024) :: msg
  integer :: digi1, digi2, digi3
  real :: hmean
  real :: sblk(3)       ! 保存量列 S(1列)または S_surf/S_grnd/S_total(3列)
  real :: tail(4)       ! 場の最大値の列(f10.4 固定書式)
  integer :: ns, ntl

  if (.not. is_root) return

  hmean = s%hmean

  ! --- 保存量列: 地下水か積雪の有効時は S_surf / S_grnd / S_total に拡張。
  !     S_total には積雪水量も算入(閉じた系の保存監視列) ---
  ns = 1
  sblk(1) = hmean
  if (s%gw_active .or. allocated(s%swe) .or. allocated(s%hi)) then
    ! 全水量列は積雪水量・氷河貯留(水当量)も算入
    ! (fn_snow / fn_glacier 無効時は 0 で従来と同値)
    sblk(2) = s%hgmean
    sblk(3) = hmean + s%hgmean + s%swemean + s%himean
    ns = 3
  end if
  ! VZ 貯留は S_grnd に算入(§87。無効時は既存の式に触れない別枝)
  if (s%vz_active) then
    if (ns == 1) then
      sblk(2) = 0.0
      sblk(3) = hmean
      ns = 3
    end if
    sblk(2) = sblk(2) + s%vzmean
    sblk(3) = sblk(3) + s%vzmean
  end if
  ! 貯留関数法のタンク貯留も S_grnd に算入(§106。無効時は既存の式に触れない別枝)
  if (s%sf_active) then
    if (ns == 1) then
      sblk(2) = 0.0
      sblk(3) = hmean
      ns = 3
    end if
    sblk(2) = sblk(2) + s%sfmean
    sblk(3) = sblk(3) + s%sfmean
  end if
  ! 水田のタンクの貯留は地表の水として S(S_surf)に算入(§127。無効時は既存の式に触れない別枝)
  if (s%pd_active) then
    sblk(1) = sblk(1) + s%pdmean
    if (ns == 3) sblk(3) = sblk(3) + s%pdmean
  end if

  ! --- 保存量列の書式 ---
  !     f_disp_debug=1: 全有効桁を表示(バグ発見用。回帰テストはこちら)。
  !     桁数は最大の量(1列なら S、3列なら S_total)に合わせる。
  !     既定(0)は他列と同じ f10.4
  if (p%f_disp_debug > 0) then
    digi1 = p%real_precision + 5                          ! 全体の表示桁数
    digi2 =  max(1, int(log10(max(sblk(ns), 1e-6))) + 1)  ! 整数部の桁数(1未満の場合も1桁)
    digi3 = max(p%real_precision - digi2, 1)              ! 小数点以下の表示桁数
    write(fmt0, '("f",i2,".",i0)') digi1, digi3
  else
    fmt0 = "f10.4"
  end if

  ! --- 行全体の書式(RN は round='nearest' に相当) ---
  if (ns == 3) then
    fmt = '(RN,a," ",f5.1,"%",3(' //trim(fmt0)// ',1x)," ",f5.1,"%",i7,*(f10.4))'
  else
    fmt = '(RN,a," ",f5.1,"%",' //trim(fmt0)// '," ",f5.1,"%",i7,*(f10.4))'
  end if

  ! --- ヘッダの組み立てと、場の最大値の列の選択(f_disp_*) ---
  !     並びは 固定(time, progress)→ 保存量(S 系列)→ 健康監視
  !     (Runge, ex_flux, Cn_max)→ 場の最大値。時刻・保存量・Runge・
  !     ex_flux は常設
  if (ns == 3) then
    hdr = "time, progress, S_surf(m), S_grnd(m), S_total(m), Runge, ex_flux"
  else
    hdr = "time, progress, S(m), Runge, ex_flux"
  end if
  ntl = 0
  call addcol(p%f_disp_cn, s%sp%cn, "Cn_max")
  call addcol(p%f_disp_h, s%sp%h, "h_max(m)")
  call addcol(p%f_disp_vv, s%sp%vv, "V_max(m/s)")
  call addcol(p%f_disp_qq, s%sp%qq, "Q_max(m2/s)")

  ! 凡例を表示
  if (mod(s%sp%count_disp, 36) == 0) then
    call par_info(trim(hdr))
    write(s%un_log, '(a)') trim(hdr)
    flush(s%un_log)
  end if

  progress = (s%it) / real(p%nt) * 100
  write(msg, fmt) s%ctime, progress, sblk(1:ns), s%sp%runger, s%sp%n_exf, tail(1:ntl)
  call par_info(trim(msg))
  write(s%un_log, fmt) s%ctime, progress, sblk(1:ns), s%sp%runger, s%sp%n_exf, tail(1:ntl)
  flush(s%un_log)

  ! 画面出力用の最大値のリセット
  s%sp%h = 0
  s%sp%vv = 0
  s%sp%qq = 0
  s%sp%cn = 0
  s%sp%n_exf = 0
  s%sp%runger = 0

  ! 凡例表示のカウンタを更新
  s%sp%count_disp = s%sp%count_disp + 1

contains
  !--------------------------------------------------------------------
  ! 列の登録: ヘッダ名の追記と値の格納を同時に行う(flag<=0 なら非表示)
  !--------------------------------------------------------------------
  subroutine addcol(flag, val, name)
    integer, intent(in) :: flag
    real, intent(in) :: val
    character(len=*), intent(in) :: name
    if (flag <= 0) return
    ntl = ntl + 1
    tail(ntl) = val
    hdr = trim(hdr)//", "//name
  end subroutine
end subroutine


!----------------------------------------------------------------------
! 状態構造体を破棄
!----------------------------------------------------------------------
subroutine m_state_dispose(s, p)
  type(t_state), intent(inout) :: s
  type(t_sysparam), intent(in) :: p

  if (p%f_state_save > 0) call save_state(p, s)

  ! ログファイルを閉じる(単体実行ではプロセス終了が閉じるため実害が
  ! なかったが、同一プロセスでの再 initialize(BMI ライブラリ利用)では
  ! 開いたままの装置が次回の open と衝突する。§59)
  if (is_root) close(s%un_log)

  s%t = 0
  s%it = 0
  s%ctime = ""
  if (allocated(s%h)) deallocate(s%h)
  if (allocated(s%u)) deallocate(s%u)
  if (allocated(s%v)) deallocate(s%v)
  if (allocated(s%m)) deallocate(s%m)
  if (allocated(s%n)) deallocate(s%n)
  if (allocated(s%z)) deallocate(s%z)
  if (allocated(s%vv)) deallocate(s%vv)
  if (allocated(s%qq)) deallocate(s%qq)
  if (allocated(s%pre)) deallocate(s%pre)
  if (allocated(s%prh)) deallocate(s%prh)
  if (allocated(s%hrs)) deallocate(s%hrs)
  if (allocated(s%af)) deallocate(s%af)
  if (allocated(s%wfr)) deallocate(s%wfr)
  if (allocated(s%sdep)) deallocate(s%sdep)
  if (allocated(s%sfl)) deallocate(s%sfl)
  if (allocated(s%gv)) deallocate(s%gv)
  if (allocated(s%lm)) deallocate(s%lm)
  if (allocated(s%hg)) deallocate(s%hg)
  if (allocated(s%sd)) deallocate(s%sd)
  if (allocated(s%hs)) deallocate(s%hs)
  if (allocated(s%cq)) deallocate(s%cq)
  if (allocated(s%cqc)) deallocate(s%cqc)
  if (allocated(s%cg)) deallocate(s%cg)
  if (allocated(s%bp)) deallocate(s%bp)
  if (allocated(s%bpx)) deallocate(s%bpx)
  if (allocated(s%hg2)) deallocate(s%hg2)
  if (allocated(s%vzp)) deallocate(s%vzp)
  if (allocated(s%sfp)) deallocate(s%sfp)
  if (allocated(s%sfe)) deallocate(s%sfe)
  if (allocated(s%hpn)) deallocate(s%hpn)
  if (allocated(s%hpd)) deallocate(s%hpd)
  if (allocated(s%pdv)) deallocate(s%pdv)
  if (allocated(s%pdfr)) deallocate(s%pdfr)
  if (allocated(s%cpn)) deallocate(s%cpn)
  if (allocated(s%cpd)) deallocate(s%cpd)
  if (allocated(s%pdfa)) deallocate(s%pdfa)
  if (allocated(s%pdfc)) deallocate(s%pdfc)
  if (allocated(s%pdcr)) deallocate(s%pdcr)
  if (allocated(s%fmpd)) deallocate(s%fmpd)
  if (allocated(s%fspd)) deallocate(s%fspd)
  if (allocated(s%pdsd)) deallocate(s%pdsd)
  if (allocated(s%wvh)) deallocate(s%wvh)
  if (allocated(s%wvdir)) deallocate(s%wvdir)
  if (allocated(s%wvub)) deallocate(s%wvub)
  if (allocated(s%wvdw)) deallocate(s%wvdw)
  if (allocated(s%wvfx)) deallocate(s%wvfx)
  if (allocated(s%wvsp)) deallocate(s%wvsp)
  if (allocated(s%wvfy)) deallocate(s%wvfy)
  if (allocated(s%wvgx)) deallocate(s%wvgx)
  if (allocated(s%wvgy)) deallocate(s%wvgy)
  if (allocated(s%wvus)) deallocate(s%wvus)
  if (allocated(s%wvvs)) deallocate(s%wvvs)
  if (allocated(s%wver)) deallocate(s%wver)
  if (allocated(s%wvnub)) deallocate(s%wvnub)
  if (allocated(s%wvub0)) deallocate(s%wvub0)
  if (allocated(s%wvkb)) deallocate(s%wvkb)
  if (allocated(s%wvex)) deallocate(s%wvex)
  if (allocated(s%wvey)) deallocate(s%wvey)
  if (allocated(s%wvae)) deallocate(s%wvae)
  if (allocated(s%wvua)) deallocate(s%wvua)
  if (allocated(s%sqbx)) deallocate(s%sqbx)
  if (allocated(s%sqby)) deallocate(s%sqby)
  if (allocated(s%sqsx)) deallocate(s%sqsx)
  if (allocated(s%sqsy)) deallocate(s%sqsy)
  if (allocated(s%hgc)) deallocate(s%hgc)
  if (allocated(s%hss)) deallocate(s%hss)
  if (allocated(s%hgs)) deallocate(s%hgs)
  if (allocated(s%hssx)) deallocate(s%hssx)
  if (allocated(s%salt_q)) deallocate(s%salt_q)
  if (allocated(s%salt_cx)) deallocate(s%salt_cx)
  if (allocated(s%salt_cy)) deallocate(s%salt_cy)
  if (allocated(s%gwpf)) deallocate(s%gwpf)
  if (allocated(s%swe)) deallocate(s%swe)
  if (allocated(s%swi)) deallocate(s%swi)
  if (allocated(s%swimax)) deallocate(s%swimax)
  if (allocated(s%swimaxt)) deallocate(s%swimaxt)
  if (allocated(s%hi)) deallocate(s%hi)
  if (allocated(s%hl)) deallocate(s%hl)
  if (allocated(s%tl)) deallocate(s%tl)
  if (allocated(s%hb)) deallocate(s%hb)
  if (allocated(s%dbmr)) deallocate(s%dbmr)
  if (allocated(s%fx)) deallocate(s%fx)
  if (allocated(s%fxz)) deallocate(s%fxz)
  if (allocated(s%ht)) deallocate(s%ht)
  if (allocated(s%ri)) deallocate(s%ri)
  if (allocated(s%sf)) deallocate(s%sf)
  if (allocated(s%bmf)) deallocate(s%bmf)
  if (allocated(s%bmdm)) deallocate(s%bmdm)
  if (allocated(s%hsx)) deallocate(s%hsx)
  if (allocated(s%hsk)) deallocate(s%hsk)
  if (allocated(s%hskx)) deallocate(s%hskx)
  if (allocated(s%rnv)) deallocate(s%rnv)
  if (allocated(s%vb)) deallocate(s%vb)
  if (allocated(s%hd)) deallocate(s%hd)
  if (allocated(s%hbd)) deallocate(s%hbd)
  if (allocated(s%dfn)) deallocate(s%dfn)
  if (allocated(s%dfs)) deallocate(s%dfs)
  if (allocated(s%dfw)) deallocate(s%dfw)
  if (allocated(s%dft)) deallocate(s%dft)
  if (allocated(s%dfx)) deallocate(s%dfx)
  if (allocated(s%df_draft)) deallocate(s%df_draft)
  if (allocated(s%df_disp)) deallocate(s%df_disp)
  if (allocated(s%df_diff)) deallocate(s%df_diff)
  if (allocated(s%df_on)) deallocate(s%df_on)
  if (allocated(s%df_box)) deallocate(s%df_box)
  if (allocated(s%wbd)) deallocate(s%wbd)
  if (allocated(s%wbdmax)) deallocate(s%wbdmax)
  if (allocated(s%bds)) deallocate(s%bds)
  if (allocated(s%fdmax)) deallocate(s%fdmax)
  if (allocated(s%wd)) deallocate(s%wd)
  if (allocated(s%wdmax)) deallocate(s%wdmax)
  if (allocated(s%wj)) deallocate(s%wj)
  if (allocated(s%dwz)) deallocate(s%dwz)
  if (allocated(s%vgs)) deallocate(s%vgs)
  if (allocated(s%vgf)) deallocate(s%vgf)
  if (allocated(s%vgz)) deallocate(s%vgz)
  if (allocated(s%vgl)) deallocate(s%vgl)
  if (allocated(s%vgm)) deallocate(s%vgm)
  if (allocated(s%fxg)) deallocate(s%fxg)
  if (allocated(s%fxs)) deallocate(s%fxs)
  if (allocated(s%cqx)) deallocate(s%cqx)
  if (allocated(s%fxsli)) deallocate(s%fxsli)
  if (allocated(s%fxslo)) deallocate(s%fxslo)
  if (allocated(s%hgsnap)) deallocate(s%hgsnap)
  if (allocated(s%hsnap)) deallocate(s%hsnap)
  if (allocated(s%hload)) deallocate(s%hload)
  if (allocated(s%crs)) deallocate(s%crs)
  if (allocated(s%fxr)) deallocate(s%fxr)
  if (allocated(s%fxci)) deallocate(s%fxci)
  if (allocated(s%fxco)) deallocate(s%fxco)
  if (allocated(s%fxd)) deallocate(s%fxd)
  if (allocated(s%fxdi)) deallocate(s%fxdi)
  if (allocated(s%fxdr)) deallocate(s%fxdr)
  if (allocated(s%frofac)) deallocate(s%frofac)
  if (allocated(s%kbed)) deallocate(s%kbed)
  if (allocated(s%kbleak)) deallocate(s%kbleak)
  if (allocated(s%gwwlk)) deallocate(s%gwwlk)
  if (allocated(s%gwwcr)) deallocate(s%gwwcr)
  if (allocated(s%gwwwl)) deallocate(s%gwwwl)
  if (allocated(s%gwseal)) deallocate(s%gwseal)
  if (allocated(s%tide)) deallocate(s%tide)
  if (allocated(s%hmax)) deallocate(s%hmax)
  if (allocated(s%hmaxt)) deallocate(s%hmaxt)
  if (allocated(s%vvmax)) deallocate(s%vvmax)
  if (allocated(s%dmax)) deallocate(s%dmax)
  if (allocated(s%dmaxt)) deallocate(s%dmaxt)
  if (allocated(s%fmax)) deallocate(s%fmax)
  if (allocated(s%fs)) deallocate(s%fs)
  if (allocated(s%fsmin)) deallocate(s%fsmin)
  if (allocated(s%qqmax)) deallocate(s%qqmax)
  if (allocated(s%qqdir)) deallocate(s%qqdir)
  if (allocated(s%qdir)) deallocate(s%qdir)
  if (allocated(s%qqt)) deallocate(s%qqt)
  if (allocated(s%qcum)) deallocate(s%qcum)
  if (allocated(s%cn)) deallocate(s%cn)
  if (allocated(s%ddir1)) deallocate(s%ddir1)
  if (allocated(s%ddir8)) deallocate(s%ddir8)
  s%initialized = .false.
end subroutine


!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

!----------------------------------------------------------------------
! 初期水深をセット
!----------------------------------------------------------------------
subroutine set_h(p, g, s)
  ! f_htype 0: 水深固定 h0 / 1: 水深ファイル / 2: 水位固定 e0 /
  ! 3: 水位ファイル。水位指定は h = max(η − z, 0)(z は set_z 済みの s%z)。
  ! 分布ファイルは全ランク冗長の窓読み(ゾーン2)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g
  type(t_state), intent(inout) :: s
  real, allocatable :: wk(:,:)
  integer :: i, j

  ! s は窓形の全域一時 ts(窓の外に有効セルはない。§82)
  associate (i1 => g%iwh(1), i2 => g%iwh(2), j1 => g%jwh(1), j2 => g%jwh(2))
  select case (s%ini%f_htype)
    case (0)      ! 水深固定値
      forall(i=i1:i2, j=j1:j2, g%x(i,j) > 0) s%h(i,j) = s%ini%h0
    case (1)      ! 水深ファイル
      call read_hinit(p, g, s%ini, wk)
      forall(i=i1:i2, j=j1:j2, g%x(i,j) > 0) s%h(i,j) = max(wk(i,j), 0.0)
    case (2)      ! 水位固定値
      forall(i=i1:i2, j=j1:j2, g%x(i,j) > 0) s%h(i,j) = max(s%ini%e0 - s%z(i,j), 0.0)
    case (3)      ! 水位ファイル
      call read_hinit(p, g, s%ini, wk)
      forall(i=i1:i2, j=j1:j2, g%x(i,j) > 0) s%h(i,j) = max(wk(i,j) - s%z(i,j), 0.0)
    case default
      call par_stop("list_initial: f_htype must be 0(fixed depth), 1(depth file), " &
                    //"2(fixed water level) or 3(water level file): "//itoa(s%ini%f_htype))
  end select
  end associate
  if (s%ini%f_fill_depres > 0)  call fill_depression(p, g, s)
  if (s%ini%h0_rw > 0.0) call adjust_h0rw(p, g, s)

end subroutine


!----------------------------------------------------------------------
! 初期水深/水位の分布ファイルを窓形で読む(全ランク冗長。ゾーン2。§82)
!----------------------------------------------------------------------
subroutine read_hinit(p, g, ini, wk)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_initial), intent(in) :: ini
  real, allocatable, intent(out) :: wk(:,:)
  if (len_trim(ini%fn_hinit) <= 0) then
    call par_stop("list_initial: f_htype="//itoa(ini%f_htype) &
                  //" requires fn_hinit")
  end if
  allocate(wk(g%iwh(1):g%iwh(2), g%jwh(1):g%jwh(2)), source = 0.0)
  call fileio_read_window(trim(p%dir_data)//"/"//trim(ini%fn_hinit), g%nx, g%ny, &
                          g%iwh(1), g%iwh(2), g%jwh(1), g%jwh(2), wk, p%f_input_mode)
end subroutine

!----------------------------------------------------------------------
! 窪地を水で埋める(f_fill_depres。初期化で全ランクが全域窓で冗長に実行する)
!   優先度付きの充填(Priority-Flood。Barnes et al. 2014, Computers & Geosciences 62,
!   117–127): 排水口のセルから水位の低い順に広げ、対象のセルの水位を「排水口へ下る
!   経路の最も高い地盤」(越流点)の高さにする。水深 = 水位 − 地盤高。
!   対象: 1 は海を除く有効なセル、2・3 はそのうち河道のセル(近傍も河道のセルどうしだけ)。
!   排水口: 8 近傍に格子の外・計算の外(x = 0)・海のセルを持つ対象のセル(水深 0)。
!   結果は経路の最小・最大の値だけで決まり、広げる順序(同じ水位の並び)によらない。
!   排水口に届かない対象のセル(2・3 の、河道のつながりが排水口に接しない部分)があれば止める。
!   3 は求めた水深を地盤高へ移す(z ← z + h、h ← 0)
!----------------------------------------------------------------------
subroutine fill_depression(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, parameter :: din(1:8) = [ -1,  0,  1, -1,  1, -1,  0,  1]
  integer, parameter :: djn(1:8) = [ -1, -1, -1,  0,  0,  1,  1,  1]
  integer :: i, j, k, in, jn, i0, j0, ni, nj, kc
  integer :: nheap, npit, nfill, nunreach, iu, ju
  real :: lc, hmax
  real, allocatable :: lev(:,:)          ! 水位(未到達は huge)
  real, allocatable :: hl(:)             ! ヒープの水位
  integer, allocatable :: hk(:)          ! ヒープのセル番号(窓内の 0 始まりの通し番号)
  integer, allocatable :: pk(:)          ! 窪地の中のセル(水位 = 今の水位。スタック)
  logical :: river_only

  if (p%initialized) continue  ! 引数未使用の警告を抑制

  ! 注意: 本ルーチンは全域窓(g%wy)で全ランク冗長実行する(結果は全ランク同一)。
  !       受け取る s は全域一時状態 ts(m_state_init 参照)なので、
  !       帯確保の下でも全域添字で安全に動く。z・h は窓形 (iwh, jwh)、
  !       マスク x は格子の外に 1 セルの枠(0)を持ち、sw・rw は格子の範囲だけ

  river_only = s%ini%f_fill_depres >= 2
  i0 = g%iwh(1); j0 = g%jwh(1)
  ni = g%iwh(2) - g%iwh(1) + 1
  nj = g%jwh(2) - g%jwh(1) + 1
  if (real(ni) * real(nj) >= real(huge(ni))) then
    call par_stop("list_initial: f_fill_depres: the window has too many cells for the cell numbering")
  end if

  allocate(lev(g%iwh(1):g%iwh(2), g%jwh(1):g%jwh(2)), source = huge(1.0))
  allocate(hl(1024), hk(1024), pk(1024))
  nheap = 0
  npit = 0

  ! 排水口のセルを水深 0 で積む
  do j = g%wy(1), g%wy(2)
    do i = g%wx(1,j), g%wx(2,j)
      if (.not. is_target(i, j)) cycle
      if (.not. is_outlet(i, j)) cycle
      lev(i,j) = g%z(i,j)
      call heap_push(lev(i,j), (j - j0) * ni + (i - i0))
    end do
  end do

  ! 水位の低い順に広げる。今の水位以下の地盤の近傍は今の水位で満たし(窪地の中)、
  ! 先に処理する(水位が今の水位に等しいので順序は崩れない)
  do
    if (npit > 0) then
      kc = pk(npit)
      npit = npit - 1
      j = kc / ni + j0
      i = mod(kc, ni) + i0
      lc = lev(i,j)
    else if (nheap > 0) then
      call heap_pop(lc, kc)
      j = kc / ni + j0
      i = mod(kc, ni) + i0
    else
      exit
    end if
    do k = 1, 8
      in = i + din(k)
      jn = j + djn(k)
      if (in < 1 .or. in > g%nx .or. jn < 1 .or. jn > g%ny) cycle
      if (.not. is_target(in, jn)) cycle
      if (lev(in,jn) < huge(1.0)) cycle            ! 到達済み
      if (g%z(in,jn) <= lc) then
        lev(in,jn) = lc
        call pit_push((jn - j0) * ni + (in - i0))
      else
        lev(in,jn) = g%z(in,jn)
        call heap_push(lev(in,jn), (jn - j0) * ni + (in - i0))
      end if
    end do
  end do

  ! 水深を置く。排水口に届かない対象のセルがあれば止める
  nfill = 0
  nunreach = 0
  hmax = 0.0
  iu = 0; ju = 0
  do j = g%wy(1), g%wy(2)
    do i = g%wx(1,j), g%wx(2,j)
      if (.not. is_target(i, j)) cycle
      if (lev(i,j) >= huge(1.0)) then
        nunreach = nunreach + 1
        if (iu == 0) then
          iu = i; ju = j
        end if
        cycle
      end if
      s%h(i,j) = lev(i,j) - g%z(i,j)
      if (s%h(i,j) > 0.0) nfill = nfill + 1
      hmax = max(hmax, s%h(i,j))
    end do
  end do
  if (nunreach > 0) then
    call par_stop("list_initial: f_fill_depres = "//itoa(s%ini%f_fill_depres)//": "//itoa(nunreach) &
                  //" channel cell(s) cannot drain to an outlet (a channel cell next to the sea, the grid edge" &
                  //" or a cell outside the computational area), e.g. (i, j) = ("//itoa(iu)//", "//itoa(ju) &
                  //"). Connect the channel mask fn_rw to an outlet")
  end if
  call par_info("initial: f_fill_depres = "//itoa(s%ini%f_fill_depres)//": filled "//itoa(nfill) &
                //" cell(s), max depth "//rtoa(hmax)//" m")

  ! 3: 充填水を地盤高へ移す
  if (s%ini%f_fill_depres >= 3) then
    do j = g%wy(1), g%wy(2)
      do i = g%wx(1,j), g%wx(2,j)
        if (.not. is_target(i, j)) cycle
        if (s%h(i,j) > 0) then
          s%z(i,j) = s%z(i,j) + s%h(i,j)
          s%h(i,j) = 0
        end if
      end do
    end do
  end if

contains

  ! 充填の対象のセル(有効・海でない・2・3 は河道)
  logical function is_target(ii, jj)
    integer, intent(in) :: ii, jj
    is_target = .false.
    if (g%x(ii,jj) < 1) return
    if (g%sw(ii,jj) > 0) return
    if (river_only) then
      if (g%rw(ii,jj) < 1) return
    end if
    is_target = .true.
  end function

  ! 排水口(8 近傍に格子の外・計算の外・海のセルがある)
  logical function is_outlet(ii, jj)
    integer, intent(in) :: ii, jj
    integer :: kk, ia, ja
    is_outlet = .true.
    do kk = 1, 8
      ia = ii + din(kk)
      ja = jj + djn(kk)
      if (ia < 1 .or. ia > g%nx .or. ja < 1 .or. ja > g%ny) return
      if (g%x(ia,ja) < 1) return
      if (g%sw(ia,ja) > 0) return
    end do
    is_outlet = .false.
  end function

  ! 最小ヒープ(水位、セル番号)に積む
  subroutine heap_push(lv, kv)
    real, intent(in) :: lv
    integer, intent(in) :: kv
    integer :: c, pa
    if (nheap == size(hl)) call grow_heap()
    nheap = nheap + 1
    c = nheap
    do while (c > 1)
      pa = c / 2
      if (hl(pa) <= lv) exit
      hl(c) = hl(pa); hk(c) = hk(pa)
      c = pa
    end do
    hl(c) = lv; hk(c) = kv
  end subroutine

  ! 最小ヒープから水位の最も低いものを取り出す
  subroutine heap_pop(lv, kv)
    real, intent(out) :: lv
    integer, intent(out) :: kv
    real :: ll
    integer :: kl, c, ch
    lv = hl(1); kv = hk(1)
    ll = hl(nheap); kl = hk(nheap)
    nheap = nheap - 1
    c = 1
    do
      ch = 2 * c
      if (ch > nheap) exit
      if (ch < nheap) then
        if (hl(ch + 1) < hl(ch)) ch = ch + 1
      end if
      if (ll <= hl(ch)) exit
      hl(c) = hl(ch); hk(c) = hk(ch)
      c = ch
    end do
    if (nheap > 0) then
      hl(c) = ll; hk(c) = kl
    end if
  end subroutine

  subroutine pit_push(kv)
    integer, intent(in) :: kv
    integer, allocatable :: w(:)
    if (npit == size(pk)) then
      allocate(w(2 * size(pk)))
      w(1:npit) = pk(1:npit)
      call move_alloc(w, pk)
    end if
    npit = npit + 1
    pk(npit) = kv
  end subroutine

  subroutine grow_heap()
    real, allocatable :: wl(:)
    integer, allocatable :: wk(:)
    allocate(wl(2 * size(hl)), wk(2 * size(hk)))
    wl(1:nheap) = hl(1:nheap)
    wk(1:nheap) = hk(1:nheap)
    call move_alloc(wl, hl)
    call move_alloc(wk, hk)
  end subroutine

end subroutine

!----------------------------------------------------------------------
! 河道部の初期水深を増やす
!----------------------------------------------------------------------
subroutine adjust_h0rw(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  do j = g%wy(1), g%wy(2)
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) > 0 .and. g%rw(i,j) > 0) then
        s%h(i,j) = s%h(i,j) + s%ini%h0_rw
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 初期流速をセット
!----------------------------------------------------------------------
subroutine set_uv(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  forall(i=g%iwh(1):g%iwh(2), j=g%jwh(1):g%jwh(2), g%x(i,j) > 0) s%u(i,j) = s%ini%u0
  forall(i=g%iwh(1):g%iwh(2), j=g%jwh(1):g%jwh(2), g%x(i,j) > 0) s%v(i,j) = s%ini%v0
end subroutine


!----------------------------------------------------------------------
! 初期標高をセット
!----------------------------------------------------------------------
subroutine set_z(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  if (p%initialized) continue      ! 引数未使用の警告を抑制
  s%z(:,:) = g%z(:,:)
end subroutine


!----------------------------------------------------------------------
! 時刻を文字列に変換(Log.txt・画面表示の時刻の欄と FILENUMBER.csv の 2 列目。幅 12 文字)
!   1000 時間未満:       'hhh:mm:ss.ss'(従来の書式のまま。短い計算の出力はバイト単位で変わらない)
!   1000〜100 万時間未満: 'hhhhhh:mm:ss'(秒の小数を落とす)
!   100 万〜10 億時間未満: 'hhhhhhhhh:mm'(秒を落とす。長期の地形計算の千年〜十万年)
!   それ以上:            'hhhhhhhhhhhh'(時だけ)
!   幅を変えないので、列の位置で読む後処理もずれない。長い側は 64 ビット整数で分解する
!   (従来の int(t) は 68 年を超えると既定の整数で桁あふれする)。developer.md §160
!----------------------------------------------------------------------
subroutine t2ctime(t, ctime)
  real, intent(in) :: t
  character(len=12), intent(out) :: ctime
  integer :: h, m, s, ss
  integer(int64) :: hl, ml, sl
  real(real64) :: th, rem
  th = real(t, real64) / 3600.0_real64
  if (th < 1000.0_real64) then
    h = int(t / 60. / 60.)
    m = int(t / 60.) - h * 60
    s = int(t) - h * 60 * 60 - m * 60
    ss = nint((t - int(t)) * 100)
    write(ctime, '(i3,a1,i2.2,a1,i2.2,a1,i2.2)') h, ":", m, ":", s, ".", ss
    return
  end if
  hl = int(th, int64)
  rem = max(real(t, real64) - real(hl, real64) * 3600.0_real64, 0.0_real64)   ! その時の中の秒
  ml = min(int(rem / 60.0_real64, int64), 59_int64)
  sl = min(int(rem - real(ml, real64) * 60.0_real64, int64), 59_int64)
  if (hl < 1000000_int64) then
    write(ctime, '(i6,a1,i2.2,a1,i2.2)') hl, ":", ml, ":", sl
  else if (hl < 1000000000_int64) then
    write(ctime, '(i9,a1,i2.2)') hl, ":", ml
  else
    write(ctime, '(i12)') hl
  end if
end subroutine


!----------------------------------------------------------------------
! 
!----------------------------------------------------------------------
subroutine save_state(p, s)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer :: un
  ! 帯配列を窓形に集約しながら rank0 が成分ごとにゼロ抑制 RLE で書く
  ! (海域・乾燥域のゼロを圧縮。§7。全域一時なし。§83)。
  ! 書き並びは h, z, hrs, hg, sd, hs(restore と同時に更新すること)。
  ! 運動量表現(uv/mn 等)はスキーム私有の保存(swflow_enc.dat)、
  ! u,v,m,n,vv,qq,e は復元時に再導出される導出量(§7 の線引き)
  call sysdep_mkdir(p%dir_save)
  if (is_root) open(newunit=un, file=trim(p%dir_save)//'/state.dat', form='unformatted', &
                    status='replace')
  call restart_write_cell(un, s%h)
  call restart_write_cell(un, s%z)
  call restart_write_cell(un, s%hrs)
  call restart_write_cell(un, s%hg)
  if (allocated(s%sd)) then
    call restart_write_cell(un, s%sd)
  else
    call restart_write_zero(un)              ! 未確保時は 0(形式不変)
  end if
  call restart_write_cell(un, s%hs)
  if (.not. is_root) return
  close(un)

  ! メタデータは最後に書く(save 一式の完成マーカーを兼ねる。
  ! m_state_dispose は dispose 列の最後の saver — この順序を崩さない)
  call write_save_info(p, s)
end subroutine


!----------------------------------------------------------------------
! 
!----------------------------------------------------------------------
subroutine restore_state(p, s)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(inout) :: s
  integer :: un, i1, j1
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  if (s%initialized) continue  ! 引数未使用の警告を抑制
  ! 門番: メタデータを検証してから読む(不一致は par_stop)。
  ! 時間軸の継続情報(it0, ifn)もここで s(呼び出し側の全域一時状態 ts)
  ! に取り込む(m_state_init が帯切り出し時に正準 s へ写す)
  call check_save_info(p, s)

  ! rank0 が読み、全ランクへ配布する。受け取る s は窓形の全域一時状態 ts
  ! (全ランク同形)なので Bcast が成立する。帯への切り出しは呼び出し側。
  ! 全域の RLE ストリームから窓の部分だけを ts に復号する(全域一時なし。§83)
  if (is_root) then
    i1 = lbound(s%h, 1)
    j1 = lbound(s%h, 2)
    open(newunit=un, file=trim(p%dir_save)//'/state.dat', form='unformatted', status='old')
    ! 読み並びは save_state の書き込み順(h, z, hrs, hg, sd, hs)と一致させること。
    ! 成分を足すときは save と restore を必ず同時に更新する
    call fileio_read_rle_win(un, s%h, dcp%nx_g, dcp%ny_g, i1, j1)
    call fileio_read_rle_win(un, s%z, dcp%nx_g, dcp%ny_g, i1, j1)
    call fileio_read_rle_win(un, s%hrs, dcp%nx_g, dcp%ny_g, i1, j1)
    call fileio_read_rle_win(un, s%hg, dcp%nx_g, dcp%ny_g, i1, j1)
    call fileio_read_rle_win(un, s%sd, dcp%nx_g, dcp%ny_g, i1, j1)
    call fileio_read_rle_win(un, s%hs, dcp%nx_g, dcp%ny_g, i1, j1)
    close(un)
  end if
  call par_bcast_cell(s%h)
  call par_bcast_cell(s%z)
  call par_bcast_cell(s%hrs)
  call par_bcast_cell(s%hg)
  call par_bcast_cell(s%sd)
  call par_bcast_cell(s%hs)
end subroutine


!----------------------------------------------------------------------
! save メタデータ(save_info.txt)を namelist 形式で書く(rank0 のみ)
!   全ファイルの書き込み完了後に呼ぶ(save 一式の完成マーカーを兼ねる)
!----------------------------------------------------------------------
subroutine write_save_info(p, s)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer :: un
  character(len=8) :: d
  character(len=10) :: tod
  character(len=16) :: save_version
  integer :: nx, ny, precision_bits, n_state, it, ifn
  real :: t, t0, dt
  namelist /save_info/ save_version, nx, ny, precision_bits, n_state, t, it, t0, dt, ifn

  if (.not. is_root) return
  save_version = save_version_cur
  nx = dcp%nx_g
  ny = dcp%ny_g
  precision_bits = storage_size(1.0)
  n_state = n_state_save
  t = s%t
  it = s%it
  ! 再開の継続に必要な時間軸情報(§7)。t0, dt は restore 時の一致検査用、
  ! it は時間ループの開始ステップ、ifn は出力ファイルの続き番号
  t0 = p%t0
  dt = p%dt
  ifn = s%ifn
  call date_and_time(date=d, time=tod)
  open(newunit=un, file=trim(p%dir_save)//'/save_info.txt', status='replace')
  write(un, '(11a)') "! ENCflow restart save (", d(1:4), "-", d(5:6), "-", d(7:8), &
                     " ", tod(1:2), ":", tod(3:4), ")"
  write(un, nml=save_info)
  close(un)
end subroutine


!----------------------------------------------------------------------
! save メタデータを検証する(restore の門番。全ランクが冗長に読む)
!   版・格子サイズ・実数精度・成分数の不一致は par_stop。
!   検証は全ランク同一 → par_stop の collective 条件を満たす。
!   後段のモジュール(swflow_enc、内部状態を持つ gwflow モデル等)は
!   ここで検証済みとして自ファイルの有無だけを確認すればよい(§7)。
!   再開の時間軸(§7): 時間軸は絶対時刻1本で、f_state_restore=1 の
!   restore は save 記録の it から時間ループを継続する(s%it0)。
!   namelist の t0 と dt は軸の同一性の条件なので save 記録との一致を
!   検査し、矛盾なら par_stop(無言でどちらかを優先しない)。tt は
!   絶対終了時刻のままで、保存時刻以前なら回すステップが無いので
!   エラーにする。f_state_restore=2 は場だけを引き継ぐ「初期条件と
!   して利用」モードで、時間軸は新規(検査対象は形式の門番のみ)
!----------------------------------------------------------------------
subroutine check_save_info(p, s)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(inout) :: s    ! it0(開始ステップ)と ifn(出力番号)を設定
  integer :: un, ios
  character(:), allocatable :: fname
  character(len=16) :: save_version
  integer :: nx, ny, precision_bits, n_state, it, ifn
  real :: t, t0, dt
  real, parameter :: rtol = 1.0e-6   ! t0, dt の一致判定の相対許容差
  namelist /save_info/ save_version, nx, ny, precision_bits, n_state, t, it, t0, dt, ifn

  fname = trim(p%dir_save)//'/save_info.txt'
  save_version = ""
  nx = -1; ny = -1; precision_bits = -1; n_state = -1
  t = 0.0; it = 0; ifn = 0
  t0 = 0.0; dt = 0.0

  open(newunit=un, file=fname, status='old', action='read', iostat=ios)
  if (ios /= 0) then
    call par_stop("save: save_info.txt not found (state file is missing or incomplete): "//fname)
  end if
  read(un, nml=save_info, iostat=ios)
  close(un)
  if (ios /= 0) call par_stop("save: cannot read save_info.txt: "//fname)

  if (trim(save_version) /= save_version_cur) then
    call par_stop("save: state file format version "//trim(save_version)//" does not match " &
                  //"the version this executable reads ("//save_version_cur//"): "//fname)
  end if
  if (nx /= dcp%nx_g .or. ny /= dcp%ny_g) then
    call par_stop("save: grid in state file ("//itoa(nx)//" x "//itoa(ny)//") does not match " &
                  //"the current grid ("//itoa(dcp%nx_g)//" x "//itoa(dcp%ny_g)//")")
  end if
  if (precision_bits /= storage_size(1.0)) then
    call par_stop("save: real precision in state file ("//itoa(precision_bits)//" bit) does " &
                  //"not match this run ("//itoa(storage_size(1.0))//" bit)")
  end if
  if (n_state /= n_state_save) then
    call par_stop("save: number of state components in state file ("//itoa(n_state)//") does " &
                  //"not match the expected ("//itoa(n_state_save)//")")
  end if

  ! 時間軸(§7): f_state_restore=1(再開)は同じ軸の続き — t0, dt の
  ! 一致を検査し、it・出力番号 ifn を継続する。=2(初期条件として利用)
  ! は場だけを引き継ぎ、新しい軸(新しい t0・暦。dt の変更も可)を
  ! it=0, ifn=0 から開始する。時系列強制(潮位・降雨等)は新しい軸で
  ! 頭から読まれるため、シナリオ先頭の強制値を保存状態と整合させるのは
  ! 利用者の責務(不整合だと初期に擾乱が走る)
  if (p%f_state_restore == 2) then
    s%it0 = 0
    s%ifn = 0
    call par_info("save: reading state at t="//rtoa(t)//" s as the initial condition and " &
                  //"starting a new time axis from t0="//rtoa(p%t0)//" s")
    return
  end if

  if (abs(p%t0 - t0) > rtol * max(1.0, abs(t0))) then
    call par_stop("list_sysparam: t0("//rtoa(p%t0)//") does not match t0 in state file (" &
                  //rtoa(t0)//"); use the same parameter file as when saved" &
                  //" (f_state_restore=2 starts a new time axis)")
  end if
  if (abs(p%dt - dt) > rtol * dt) then
    call par_stop("list_sysparam: dt("//rtoa(p%dt)//") does not match dt in state file (" &
                  //rtoa(dt)//"); restart cannot change dt" &
                  //" (f_state_restore=2 starts a new time axis with a new dt)")
  end if
  if (p%nt <= it) then
    call par_stop("list_sysparam: end time tt("//rtoa(p%tt)//" s) is not after the saved " &
                  //"time t1("//rtoa(t)//" s); increase tt to extend the run")
  end if

  s%it0 = it
  s%ifn = ifn

  call par_info("save: resuming from saved state at t="//rtoa(t)//" s (it="//itoa(it)//")")
end subroutine

!----------------------------------------------------------------------
! 地下の貯留(層1 hg・地下の塩水 hgs・管路連続体層 hgc)から地表水 h へ
! 水を移すときの水深の換算係数(§26.1・§148.7)。地下の水深はセルの面積あたり、
! 地表の水深は家屋のあいだの空隙の柱で、河道幅セルでは河道の平面に載る
! (体積 = h·gv·wfrac·A)ので、体積を保つ換算は 1/(gv·wfrac)。河道幅も
! 家屋の空隙率もなければ 1(fx × 1.0 = fx で従来とビット一致)。
! 逆向き(地表→地下)は、浸透で減った地表の体積をセルの面積で割った af 倍
! (σ 断面のセルは減った矩形換算水深の wfrac·gv 倍)。σ 断面のセルは
! 下の sect_* で体積のまま受け渡す(§26.2)
!----------------------------------------------------------------------
pure real function gw_to_h(s, i, j) result(f)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  f = 1.0
  if (allocated(s%wfr)) f = 1.0 / s%wfr(i,j)
  if (s%gv_gw) f = f / s%gv(i,j)       ! 家屋の空隙率: 地表の水深は空隙の柱(§148.7)
end function

!----------------------------------------------------------------------
! 浸透の換算(地表→地下。§26.1・§148.7)と、残容量を受け取れる地表の水深(§198.6)
!   gw_infil_fac: 浸透で地表から移した水深 fx が、地下の貯留(セルの面積あたり)を増やす
!     係数(fx·af。家屋の空隙率のない河道幅セルは af/gv)。σ 断面のセルには使わない
!     (減った矩形換算水深の wfrac·gv 倍。浸透モデル側で扱う)
!   gw_room_h: 地下の残容量 room(= cap − hg。地下の貯留の単位)をちょうど満たす地表の
!     水深 room/fac。地表の水深のまま比べると、fac < 1 のセルは 1 回の浸透で残容量の
!     fac 倍しか満たせず満杯に戻れない(§198.6)。fac = 1 のセルと σ 断面のセル(体積で
!     受け渡す。§26.2)は room のまま返す(従来とビット一致)
!----------------------------------------------------------------------
pure real function gw_infil_fac(s, i, j) result(f)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  if (s%gv_gw) then
    f = s%af(i,j)
  else
    f = s%af(i,j) / s%gv(i,j)
  end if
end function

pure real function gw_room_h(s, i, j, room) result(f)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: room
  real :: fac
  f = room
  if (sect_cell(s, i, j)) return
  fac = gw_infil_fac(s, i, j)
  if (fac > 0.0 .and. fac < 1.0) f = room / fac
end function


!----------------------------------------------------------------------
! 断面形 σ のセルの体積換算(§26.2)
!   σ のセル(遷移深さ D > 0)では、地表水 h は水位としての水深で、体積は
!   矩形換算水深 vh = v(h)(m_swflow_enc の sect_v と同じ式)に比例する。
!   浅水流の外のモジュールが h へ水を足し引きするときは、水深でなく vh で
!   足し引きしないと体積が保たれない(足すと σ(h) 倍しか増えず、引いた
!   水深から受け取り側の量を出すと引いた体積とずれる)。
!   呼び出し側は「sect_cell なら sect_* を使い、そうでなければ従来の式の
!   まま」の形で書く(σ を使わないセル・ランは従来とビット一致)。
!   式は m_swflow_enc の sect_v / sect_hinv と同じ(変えるときは両方)
!----------------------------------------------------------------------
pure logical function sect_cell(s, i, j) result(f)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  f = .false.
  if (.not. allocated(s%sdep)) return
  f = s%sdep(i,j) > 0.0
end function

! 水深 h の矩形換算水深 vh(sect_v と同じ式)
pure real function sect_vh(s, i, j, h) result(v)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: h
  real :: d, f
  d = s%sdep(i,j)
  f = s%sfl(i,j)
  if (d <= 0.0) then
    v = h
  else if (f > 0.0) then
    ! 階段形(§26.3。sect_v と同じ式)
    if (h >= d) then
      v = h - d * (1.0 - f)
    else if (h <= 0.0) then
      v = h
    else
      v = f * h
    end if
  else if (h >= d) then
    v = h - d * s%sect_mfac
  else if (h <= 0.0) then
    v = h
  else
    v = d * (h / d)**s%sect_mp1 * s%sect_rmp1
  end if
end function

! 矩形換算水深 vh に対応する水深(sect_hinv と同じ式)
pure real function sect_h_of(s, i, j, v) result(h)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: v
  real :: d, vd, f
  d = s%sdep(i,j)
  f = s%sfl(i,j)
  if (d <= 0.0) then
    h = v
  else if (f > 0.0) then
    ! 階段形(§26.3。sect_hinv と同じ式)
    if (v >= d * f) then
      h = v + d * (1.0 - f)
    else if (v <= 0.0) then
      h = v
    else
      h = v / f
    end if
  else
    vd = d * s%sect_rmp1
    if (v >= vd) then
      h = v + d * s%sect_mfac
    else if (v <= 0.0) then
      h = v
    else
      h = d * (v * s%sect_mp1 / d)**s%sect_rmp1
    end if
  end if
end function

! 地表水へ矩形換算水深で dv を足す(負なら引く。vh が負にならないよう
! 0 で止める)。h = v⁻¹(v(h) + dv) で体積が厳密に dv だけ変わる
subroutine sect_add_vh(s, i, j, dv)
  type(t_state), intent(inout) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: dv
  s%h(i,j) = sect_h_of(s, i, j, max(sect_vh(s, i, j, s%h(i,j)) + dv, 0.0))
end subroutine

! 水深 h での水面幅の率 σ(h)(m_swflow_enc の sect_sigma と同じ式・下限 0.01)。
! 体積の変化に対する水位の変化の線形化(管路層の等化上限)に使う
pure real function sect_sig(s, i, j, h) result(sg)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: h
  real, parameter :: sgmin = 0.01
  real :: d
  d = s%sdep(i,j)
  if (d <= 0.0 .or. h >= d) then
    sg = 1.0
  else if (s%sfl(i,j) > 0.0) then
    sg = s%sfl(i,j)                     ! 階段形(§26.3)
  else if (h <= 0.0) then
    sg = sgmin
  else
    sg = max((h / d)**s%sect_m, sgmin)
  end if
end function

! 河道幅の平面積率(河道幅が無効なら 1)。地表の矩形換算水深 × wfr_of =
! セルの平面の水深(地下の貯留と同じ単位)
pure real function wfr_of(s, i, j) result(f)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  f = 1.0
  if (allocated(s%wfr)) f = s%wfr(i,j)
end function

! 水深が hb から ha へ変わったときの矩形換算水深の差 v(hb) − v(ha)
! (地表から引いた水の体積。正 = 減った)
pure real function sect_dvh(s, i, j, hb, ha) result(dv)
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  real, intent(in) :: hb, ha
  dv = sect_vh(s, i, j, hb) - sect_vh(s, i, j, ha)
end function


end module
