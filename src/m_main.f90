module m_main
  use, intrinsic :: iso_fortran_env, only : int64
  use m_sysparam, only : t_sysparam, m_sysparam_init, m_sysparam_dispose
  use m_geoinfo, only : t_geoinfo, m_geoinfo_init, m_geoinfo_dispose, m_geoinfo_scatter_coeffs, m_geoinfo_band_shrink, m_geoinfo_row_ncells
  use m_precip, only : t_precip, m_precip_init, m_precip_dispose, m_precip_makepre
  use m_tide, only : t_tide, m_tide_init, m_tide_calc, m_tide_dispose
  use m_saltwater, only : t_saltwater, m_saltwater_init, m_saltwater_calc, &
                          m_saltwater_record, m_saltwater_dispose
  use m_boundary, only : t_boundary, m_boundary_periodic, m_boundary_init, m_boundary_set_etaref, &
                         m_boundary_set_stage_start, &
                         m_boundary_dispose, m_boundary_makebdc, &
                         m_boundary_dam_seed, m_boundary_dam_record, m_boundary_struct_record, &
                         m_boundary_dam_gwcheck, m_boundary_dam_gwforce, &
                         m_boundary_dam_count, m_boundary_dam_has_ext, m_boundary_dam_get, &
                         m_boundary_dam_set_target, m_boundary_dam_cell
  use m_state, only : t_state, m_state_init, m_state_dispose, m_state_updatetime, m_state_calcstat, m_state_printstate
  use m_record, only : t_record, m_record_init, m_record_dispose, m_record_probe, m_record_flux, m_record_summary
  use m_geomorph, only : t_geomorph, m_geomorph_init, m_geomorph_calc, m_geomorph_dispose, &
                         m_geomorph_dissol_gwcheck
  use m_gwflow, only : t_gwflow, m_gwflow_init, m_gwflow_check_meteo, &
                       m_gwflow_calc_vert, m_gwflow_calc_lat, &
                       m_gwflow_dispose, m_gwflow_can_replace_hg
  use m_evap, only : t_evap, m_evap_init, m_evap_calc, m_evap_record, m_evap_dispose
  use m_meteo, only : t_meteo, m_meteo_init, m_meteo_dispose
  use m_wq, only : t_wq, m_wq_init, m_wq_infil, m_wq_calc, m_wq_derive, m_wq_record, m_wq_dispose
  use m_driftwood, only : t_driftwood, m_driftwood_init, m_driftwood_calc, &
                          m_driftwood_record, m_driftwood_dispose
  use m_vegloss, only : t_vegloss, m_vegloss_init, m_vegloss_calc, m_vegloss_record, m_vegloss_dispose
  use m_bldgdebris, only : t_bldgdebris, m_bldgdebris_init, m_bldgdebris_calc, &
                           m_bldgdebris_record, m_bldgdebris_dispose
  use m_drifters, only : t_drifters, m_drifters_init, m_drifters_start, m_drifters_calc, &
                         m_drifters_record, m_drifters_dispose
  use m_snow, only : t_snow, m_snow_init, m_snow_calc, m_snow_dispose
  use m_swi, only : t_swi, m_swi_init, m_swi_calc, m_swi_dispose
  use m_vzflow, only : t_vzflow, m_vzflow_init, m_vzflow_calc, m_vzflow_record, m_vzflow_outprof, &
                      m_vzflow_dispose
  use m_sfm, only : t_sfm, m_sfm_init, m_sfm_calc, m_sfm_evap, m_sfm_record, m_sfm_dispose
  use m_paddy, only : t_paddy, m_paddy_init, m_paddy_calc, m_paddy_record, m_paddy_dispose
  use m_wavefield, only : t_wavefield, m_wavefield_init, m_wavefield_calc, m_wavefield_record, &
                          m_wavefield_dispose
  use m_glacier, only : t_glacier, m_glacier_init, m_glacier_calc, m_glacier_dispose
  use m_lavaflow, only : t_lavaflow, m_lavaflow_init, m_lavaflow_calc, m_lavaflow_dispose
  use m_bedmotion, only : t_bedmotion, m_bedmotion_init, m_bedmotion_calc, m_bedmotion_dispose
  use m_intercept, only : t_intercept, m_intercept_init, m_intercept_calc, m_intercept_step, &
                        m_intercept_has_step, m_intercept_dispose
  use m_swflow, only : t_swflow, m_swflow_init, m_swflow_dispose, m_swflow_calc, m_swflow_post, &
                       m_swflow_sdep_update
  use m_swflow_enc, only : m_swflow_enc_ctx_alloc, m_swflow_enc_ctx_swap, m_swflow_enc_ctx_dispose
  use m_nest, only : t_nest, nest_read_list, nest_setup_child, nest_record_band, nest_capture, nest_prolong, &
                     nest_restrict, nest_reflux_parent, nest_reflux_child, nest_summary, nest_dispose
  use m_output, only : t_output, output_init, output_dispose, output_chk_geoinfo, output_state, output_summary
  use m_util, only : itoa
  use m_sysdep_util, only : sysdep_mkdir, sysdep_copy_to_dir, sysdep_show_cwd
  use m_parallel

  implicit none
  private

  public :: m_main_all
  public :: m_main_initialize
  public :: m_main_update
  public :: m_main_finished
  public :: m_main_finalize
  public :: m_main_get_timeinfo
  public :: m_main_get_gridinfo
  public :: m_main_get_ierror
  public :: m_main_has_value
  public :: m_main_get_value
  public :: m_main_set_value
  public :: m_main_dam_count, m_main_get_dam, m_main_set_dam, m_main_get_dam_xy   ! BMI のダムの量(§133)
  public :: m_main_instances_alloc
  public :: m_main_select
  public :: m_main_get_ngrids

  !----------------------------------------------------------------------
  ! ENCflow 全体を表す派生型(ライフサイクル API の内部状態)
  !   型もインスタンスも m_main の実装詳細として非公開。外部(将来の
  !   BMI アダプタ等)には m_main_* の公開手続きだけを見せる。
  !   複数インスタンス(ネスティング。docs/nesting_plan.md)は encs(:) に
  !   並べ、m_main_select(k) で「現在のインスタンス」enc を切り替える。
  !   型は公開せず、外部には番号 k だけを見せる(docs/bmi_plan.md §5)
  !----------------------------------------------------------------------
  type :: t_encflow
    type(t_sysparam) :: p
    type(t_geoinfo) :: g
    type(t_precip) :: pr
    type(t_tide) :: ti
    type(t_saltwater) :: sl
    type(t_boundary) :: b
    type(t_state) :: s
    type(t_record) :: r
    type(t_geomorph) :: gm
    type(t_gwflow) :: gw
    type(t_evap) :: ev
    type(t_meteo) :: mt
    type(t_wq) :: wq
    type(t_driftwood) :: dw
    type(t_vegloss) :: vl            ! 木の流出と倒伏(fn_vegloss。§208)
    type(t_bldgdebris) :: bd
    type(t_drifters) :: df           ! 漂流物の行き先の確率(fn_drifters。§267)
    type(t_snow) :: sn
    type(t_swi) :: si
    type(t_vzflow) :: vz             ! 鉛直不飽和浸透(VZ)流出(fn_vz。§87)
    type(t_sfm) :: sf                ! 貯留関数法の区画流出(fn_sfm。§106)
    type(t_paddy) :: pd              ! 水田貯留(水田のサブグリッドのタンク。fn_paddy。§127)
    type(t_wavefield) :: wf          ! 沿岸の波浪場(fn_wavefield。§90)
    type(t_glacier) :: gl
    type(t_lavaflow) :: lv
    type(t_bedmotion) :: bm
    type(t_intercept) :: ic
    type(t_swflow) :: sw
    type(t_output) :: ou             ! 分布出力の状態(集約バッファ・装置番号)
    integer :: ierror = 0            ! 累積エラー数(>0 で時間ループ終了)
    logical :: initialized = .false.
    ! BMI 外部強制のステージング(bmi_plan.md §4.2。降水が未設定
    ! (prtype=0)のときのみ有効化できる = 生産者は変数ごとに一人。
    ! set_value はここに格納するだけで、適用は次の update 冒頭で
    ! makepre の代わりに行う(run_step 参照))
    logical :: extpre_active = .false.  ! 外部降水供給モードか
    logical :: extpre_fresh = .false.   ! 未適用の新しい場があるか
    real, allocatable :: extpre(:,:)    ! ステージング場 (m/s。帯形状)
    ! BMI 外部状態(z, h)のステージング(§57)。強制(pre)と違い
    ! 「置換の一回適用」の意味論(z は準静的な共有状態の外部更新、
    ! h はデータ同化型の状態上書き)。適用は update 冒頭で z → h →
    ! e = z + h 一括回復 + z ハロ交換(m_geomorph と同一契約)
    logical :: extz_fresh = .false.     ! 未適用の z があるか
    real, allocatable :: extz(:,:)      ! ステージング場 (m。帯形状)
    logical :: exth_fresh = .false.     ! 未適用の h があるか
    real, allocatable :: exth(:,:)      ! ステージング場 (m。帯形状)
    ! BMI 外部状態(hg, swe)のステージング(§76。S 区分 = データ同化型の
    ! 置換。h と同じ一回適用で、所有モジュールの calc の前に適用する。
    ! 受理は所有モデルが置換に整合できるときのみ: hg は鉛直モデルが hg 以外に
    ! 私有の状態を持たないとき(m_gwflow_can_replace_hg。今のモデルはすべて)、
    ! swe は常時)
    logical :: exthg_fresh = .false.    ! 未適用の hg があるか
    real, allocatable :: exthg(:,:)     ! ステージング場 (m。帯形状)
    logical :: extswe_fresh = .false.   ! 未適用の swe があるか
    real, allocatable :: extswe(:,:)    ! ステージング場 (m。帯形状)
    ! BMI 外部パラメータ(rn)のステージング(§77。P 区分 = 物性係数の
    ! 外部上書き。一回適用で以後は次の set まで持続する(状態ではないので
    ! 保存則の再スケールも save もない)。適用先は g%rn の帯+ハロ)
    logical :: extrn_fresh = .false.    ! 未適用の rn があるか
    real, allocatable :: extrn(:,:)     ! ステージング場 (s m-1/3。帯形状)
  end type t_encflow

  ! インスタンスの格納と選択(developer.md §71)
  !   enc は常に encs(kcur) を指す。A 群(型の成分)はこのポインタの
  !   付け替えだけで切り替わり、B 群(m_swflow_enc 系・m_parallel の dcp)は
  !   各 *_ctx_swap で退避・復帰する。
  !   ninst == 1(従来の単一実行・BMI)では ctx の確保も swap も行わない
  type(t_encflow), allocatable, target, save :: encs(:)
  type(t_encflow), pointer, save :: enc => null()
  integer, save :: ninst = 0        ! 確保済みインスタンス数(0 = 未確保)
  integer, save :: kcur = 0         ! 選択中のインスタンス番号
  ! ネスト系(docs/nesting_plan.md)。ルートのパラメータに fn_nest があれば
  ! initialize が一覧を読み、格子 k をインスタンス k として並べる。
  ! ng = 1(fn_nest なし)なら従来の単一格子の経路と完全に同一
  type(t_nest), save :: nest

  ! 計算を途中で切り上げる合図のファイル(dir_result の中。developer.md §279)。見るのは m_main_all が回す計算だけ
  ! (BMI では、終わりを呼ぶ側が決める)
  character(len=*), parameter :: fn_stop = "stop.txt"
  logical, save :: watch_stop = .false.     ! 合図のファイルを見る計算か
  integer(int64), save :: stop_clock = 0    ! 最後に見た時刻(system_clock の刻み。rank 0)

contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! メインルーチン(従来どおりの一括実行)
!   initialize → update ループ → finalize の合成。main.f90 からの
!   呼び出しはこれまでと変わらない。合図のファイル(stop_requested)で
!   ループを抜けたときも、最後まで進んだときと同じ finalize を通る
!----------------------------------------------------------------------
subroutine m_main_all()

  watch_stop = .true.
  call m_main_initialize()

  do while (.not. m_main_finished())
    call m_main_update()
    if (stop_requested()) exit
  end do

  call m_main_finalize()

  ! エラーがあった場合は異常終了コードを返して停止
  ! (error stop でなく、dispose と par_finalize を通してから stop する)
  if (maxval(encs(1:ninst)%ierror) > 0) then
    stop 1
  end if

end subroutine


!----------------------------------------------------------------------
! ライフサイクル: 初期化
!   MPI 初期化から時間ループ前の初期出力までを行う。
!   fn_sysparam 省略時はコマンドライン引数から取得する(従来動作)
!----------------------------------------------------------------------
subroutine m_main_initialize(fn_sysparam)
  character(len=*), intent(in), optional :: fn_sysparam
  character(len=256) :: fn_param
  integer :: k

  ! 単一インスタンス(従来動作): 明示の確保がなければここで 1 個確保する
  if (ninst == 0) call m_main_instances_alloc(1)

  ! システムパラメータファイル名を取得
  if (present(fn_sysparam)) then
    fn_param = fn_sysparam
  else
    call get_fn_param(fn_param)
  end if

  call init_instance(fn_param, 1)

  ! ネスト系(fn_nest。ルート = いま初期化したインスタンス)。外部ドライバが
  ! 複数インスタンスを確保している場合(twin 等)との併用は非対応
  if (kcur == 1 .and. len_trim(enc%p%fn_nest) > 0) then
    if (ninst > 1) call par_stop("m_main: fn_nest cannot be combined with externally allocated instances")
    call nest_read_list(enc%p%fn_nest, fn_param, nest)
    if (nest%ng > 1) then
      call grow_instances(nest%ng)
      call nest_record_band(nest, 1)
      do k = 2, nest%ng
        call m_main_select(k)
        call init_instance(nest%g(k)%fn_param, nest%g(k)%r)
        ! 幾何の確定と整合検査(子を select した状態で。親の p, g は A 群なので参照できる)
        call nest_setup_child(nest, k, encs(nest%g(k)%parent)%p, encs(nest%g(k)%parent)%g, &
                              encs(nest%g(k)%parent)%s, enc%p, enc%g, enc%s, enc%b)
      end do
      call m_main_select(nest%root)
    end if
  end if

end subroutine


!----------------------------------------------------------------------
! 1 インスタンスの初期化(従来の initialize 本体)。align は帯分割の整列
! (ネストの子格子では空間比 r。§3.7。1 = 従来どおり)
!----------------------------------------------------------------------
subroutine init_instance(fn_param, align)
  character(len=*), intent(in) :: fn_param
  integer, intent(in) :: align

  ! 再 initialize(同一プロセスでの finalize → initialize。bmi-tester が
  ! この使い方をする)対応: 前インスタンスの残留状態を消す(§59)。
  ! 各モジュールの配列は dispose が解放済み、スカラは各 init が設定する
  ! ため、ここで消すのは t_encflow 自身が持つ分だけでよい
  enc%ierror = 0
  enc%extpre_active = .false.
  enc%extpre_fresh = .false.
  enc%extz_fresh = .false.
  enc%exth_fresh = .false.
  enc%exthg_fresh = .false.
  enc%extswe_fresh = .false.
  enc%extrn_fresh = .false.
  if (allocated(enc%extpre)) deallocate(enc%extpre)  ! 格子サイズが変わり得る
  if (allocated(enc%extz)) deallocate(enc%extz)
  if (allocated(enc%exth)) deallocate(enc%exth)
  if (allocated(enc%exthg)) deallocate(enc%exthg)
  if (allocated(enc%extswe)) deallocate(enc%extswe)
  if (allocated(enc%extrn)) deallocate(enc%extrn)

  ! MPIを初期化(複数インスタンスでは 2 回目以降は何もしない)
  call par_init()

  ! 相対パスの起点を最初に示す(ネストの子格子では繰り返さない)
  if (kcur == 1) call sysdep_show_cwd()

  associate (p => enc%p, g => enc%g, pr => enc%pr, ti => enc%ti, &
             sl => enc%sl, b => enc%b, s => enc%s, r => enc%r, &
             gm => enc%gm, gw => enc%gw, ev => enc%ev, mt => enc%mt, &
             wq => enc%wq, dw => enc%dw, bd => enc%bd, sn => enc%sn, si => enc%si, &
             gl => enc%gl, lv => enc%lv, bm => enc%bm, ic => enc%ic, sw => enc%sw, &
             ou => enc%ou, vz => enc%vz, sf => enc%sf, pd => enc%pd, wf => enc%wf, vl => enc%vl)

    ! システムを初期化
    call m_sysparam_init(p, fn_param)       ! sysparam を初期化
    ! 複数インスタンスは ENC のみ(STG は凍結・モジュール変数を共有するため)
    if (ninst > 1 .and. p%f_gridsystem /= 0) then
      call par_stop("m_main: multiple instances require f_gridsystem=0 (ENC)")
    end if
    ! 結果を保存するディレクトリを作成してパラメータファイルを保存
    call init_resultdir(p)

    ! 周期境界(北と南の辺の組。§272)の有無を、格子データを読む前に決める(写しの行の照合と、
    ! 帯分割で写しの行を除くのに要る)
    call par_set_wrap(m_boundary_periodic(p, ninst > 1))

    ! モジュールを初期化
    ! ==== 初期化ゾーン1: マスク類(x,sw,rw)は全ランク全域、地形 z は全ランク
    !      窓形(窓±ハロ。§82)、物性係数(rn,gv,bb,lm,rscap)は rank0 のみ窓形
    !      (方式2)。係数を使うフック・前処理は rank0 実行(m_geoinfo_init 内) ====
    call m_geoinfo_init(g, p)               ! geoinfo を初期化
    ! 全域窓を帯分割(行ごとの有効セル数を重みとして帯幅を調整。
    ! 列島形状の行間偏りによるランク間不均衡の対策。§11)
    decomp: block
      integer, allocatable :: rowwork(:)
      allocate(rowwork(1:g%ny))
      call m_geoinfo_row_ncells(g, rowwork)
      call par_decomp_init(g%nx, g%ny, g%wy(1), g%wy(2), g%wxg(1), g%wxg(2), rowwork, align)
    end block decomp
    call m_geoinfo_scatter_coeffs(g)        ! 物性係数を rank0 から帯+ハロへ配布

    ! ==== 初期化ゾーン2: マスク類(x, sw, rw)のみ全域、z と ts は窓形
    !      (fill_depression, user_initial, record/boundary の検証はこの範囲) ====
    call m_boundary_init(b, p, g)           ! boundary を初期化(geoinfoより後に)
    call m_state_init(s, p, g)              ! state を初期化(geoinfo, boundaryより後に)
    call m_boundary_set_etaref(b, p, g, s)  ! 放射境界の基準水位を確定(stateより後に)
    call m_boundary_set_stage_start(b, p, s)  ! 規定水位を時間ループの開始の時刻で確定(stateより後・
                                            ! swflowより前に。再開では保存の時刻。§7.4)
    call m_boundary_dam_seed(b, p, g, s)    ! ダム初期貯留を hrs へ(フレッシュラン時のみ。§22)
    call m_wq_init(wq, p, g, b, s)          ! wq を初期化(fn_wq 指定時のみ有効。
                                            ! s%wq_active を立てるため swflow・record init
                                            ! より前、セル検証にゾーン2の全域マスクを使う)
    call m_record_init(r, p, g, s)          ! record を初期化(create_resultdirより後。
                                            ! wq の追加列判定に state を使う)
    call m_precip_init(pr, p, g)            ! precip を初期化
    call m_intercept_init(ic, p, g)         ! intercept を初期化(fn_intercept 指定時のみ有効)
    call m_geomorph_init(gm, p, g, s, b)    ! geomorph を初期化(fn_geomorph 指定時のみ有効。
                                            ! s%sed_active を設定するため swflow init より前)
    call m_vegloss_init(vl, p, g, s)        ! vegloss を初期化(fn_vegloss 指定時のみ有効。侵食を
                                            ! 測る基準に地盤高を写すため geomorph init より後、
                                            ! 流木へ渡す配列 s%vgl を用意するため driftwood init
                                            ! より前に。§208)
    call m_driftwood_init(dw, p, g, b, s)   ! driftwood を初期化(fn_driftwood 指定時のみ
                                            ! 有効。s%dw_active を立てるため swflow init
                                            ! より前、morfac 検査(s%geo_morfac)のため
                                            ! geomorph init より後に。§50)
    call m_bldgdebris_init(bd, p, g, b, s)  ! bldgdebris を初期化(fn_bldgdebris 指定時
                                            ! のみ有効。s%bd_active を立てるため swflow init
                                            ! より前、s%dw_active・s%dw_sg を読むため
                                            ! driftwood init より後に。§63)
    call m_drifters_init(enc%df, p, g, b, s, ninst > 1)  ! drifters を初期化(fn_drifters 指定時のみ
                                            ! 有効。s%df_active を立てるため swflow init より前、
                                            ! morfac 検査(s%geo_morfac)のため geomorph init より
                                            ! 後に。出発点の検査にゾーン2の全域マスクを使う。§267)
    call m_gwflow_init(gw, p, g, s)         ! gwflow を初期化(fn_gwflow 指定時のみ有効)
    call m_tide_init(ti, p, g, s)           ! tide を初期化(state より後・swflow より
                                            ! 前: 海セルの初期状態(z, h)をセットする。
                                            ! saltwater init より前: 海セルの hss = h を
                                            ! 潮位適用後の h = hsea0 で揃えるため。§47.4)
    call m_saltwater_init(sl, p, g, s, gw%lat, gw%lay1)  ! saltwater を初期化(fn_salt 指定時のみ
                                            ! 有効。s%salt_active を立てるため swflow init
                                            ! より前、層1側方の係数取得のため gwflow より後、
                                            ! 海セルの初期 hss のため tide init より後)
    call m_swflow_init(sw, p, g, b, s)      ! swflow を初期化
    call m_meteo_init(mt, p, g)             ! meteo を初期化(fn_meteo 指定時のみ有効)
    call m_gwflow_check_meteo(gw, mt)       ! 凍土(f_gwfrost)の気温入力検査(gwflow init は
                                            ! meteo より先に走るため、ここで検査する)
    call m_boundary_dam_gwcheck(b, gw%enabled .and. gw%lat_enabled)
                                            ! 湖水位の地下水頭強制(dam_gw)の前提検査
                                            ! (boundary init は gwflow より先に走るため、
                                            ! ここで検査する。§22 第3弾)
    call m_geomorph_dissol_gwcheck(gm, associated(gw%calc), &
                                   gw%c_enabled .and. gw%cond%leak_layer > 0, &
                                   gw%c_enabled .and. gw%cond%surf)
                                            ! 溶食(f_dissol)の水量の記録の書き手の検査:
                                            ! 浸透量は鉛直モデル(gw%calc の束縛)、岩への
                                            ! 涵養は管路層の層間交換、吸込穴流入は管路層の
                                            ! 枡が書く(geomorph init は gwflow より先に
                                            ! 走るため、ここで検査する。§177.5)
    call m_evap_init(ev, p, g, b, s, mt)    ! evap を初期化(fn_evap 指定時のみ有効。
                                            ! ダム湛水面積の登録に boundary、基準標高に
                                            ! state の z を使うため両者より後に)
    call m_snow_init(sn, p, g, s, mt)       ! snow を初期化(fn_snow 指定時のみ有効。
                                            ! 気温が必須のため meteo より後に)
    call m_glacier_init(gl, p, g, s, mt)    ! glacier を初期化(fn_glacier 指定時のみ有効。
                                            ! 気温と積雪(涵養源)が必須のため
                                            ! meteo・snow より後に。§45)
    call m_lavaflow_init(lv, p, g, s, mt)   ! lavaflow を初期化(fn_lavaflow 指定時のみ
                                            ! 有効。morfac 検査(s%geo_morfac)のため
                                            ! geomorph init より後に。温度モードの気温の
                                            ! ため meteo より後に。lava_plan.md)
    call m_bedmotion_init(bm, p, g, s)      ! bedmotion を初期化(fn_bedmotion 指定時のみ
                                            ! 有効。restore 時刻の変位を d_prev にするため
                                            ! state init より後に。bedmotion_plan.md)
    call m_swi_init(si, p, g, s)            ! swi を初期化(fn_swi 指定時のみ有効。
                                            ! 排他検査に他モジュールの fn_* を使う。§49)
    call m_vzflow_init(vz, p, g, b, s, ninst > 1)  ! VZ 流出を初期化(fn_vz 指定時のみ有効。
                                            ! 併用検査に他モジュールの fn_*、セル検査に
                                            ! ゾーン2の全域マスクと境界の一覧を使う。§87)
    call m_sfm_init(sf, p, g, b, s, ninst > 1, vz%zr, ev%enabled)  ! 貯留関数法を初期化(fn_sfm 指定時のみ
                                            ! 有効。VZ と同じ検査に加え、VZ との区画の
                                            ! 重なりを検査するため VZ init より後に。蒸発散を
                                            ! タンクから引くかを決めるため evap init より後に。§106)
    call m_paddy_init(pd, p, g, b, s, ninst > 1, vz%zr, sf%zr)  ! 水田貯留を初期化(fn_paddy 指定時のみ
                                            ! 有効。水田のセルの検査にゾーン2の全域マスク・境界の
                                            ! 一覧・空隙率 s%gv、VZ・貯留関数の区画との重なりの
                                            ! 検査のため両者の init より後に。§127)
    call m_wavefield_init(wf, p, g, s, ninst > 1)  ! 沿岸の波浪場を初期化(fn_wavefield 指定時のみ
                                            ! 有効。swflow init より後 = 河道の幅・断面形の
                                            ! 有無が確定、静的な波浪セルの判定にゾーン2の
                                            ! 全域マスク、地形時計に s%geo_morfac を使う。§90)
    call output_init(ou, p, g)              ! ファイル出力の準備(geoinfoより後に)

    ! 地理情報を各ランクに合わせて縮小
    call m_geoinfo_band_shrink(g)           ! マスク類(x,sw,rw)と z(rank0以外)を帯に縮小

    ! ==== 時間ループ: すべて帯確保(z のみ rank0 が全域を保持) ====
    ! ループ前の初期化・初期出力(従来 run_main の前半)
    call run_init(p, g, b, pr, ic, s, r, sl, ev, mt, wq, vl, dw, bd, enc%df, ou, enc%ierror)

  end associate

  enc%initialized = .true.

end subroutine


!----------------------------------------------------------------------
! ライフサイクル: 1時間ステップ進める
!   従来 run_main の時間ループ本体1回分。終了判定は m_main_finished
!----------------------------------------------------------------------
subroutine m_main_update()
  if (nest%ng > 1) then
    call nest_advance(nest%root)       ! ルートの 1 歩(子はその中で進む)
    call m_main_select(nest%root)      ! get/set_value はルートに対して働く
  else
    call step_instance()
  end if
end subroutine


!----------------------------------------------------------------------
! ネスト系の時間進行(§3.4 の再帰。Phase 1: r_t = 1、一方向)
!   親を 1 歩進める前に親の窓を t^n で、後に t^{n+1} で写し、各子を r_t 回の
!   サブステップで進める(各サブステップの開始時刻の帯は 2 枚の線形補間。
!   子の子は再帰の中で進む)。最後に子→親の置換
!----------------------------------------------------------------------
recursive subroutine nest_advance(k)
  integer, intent(in) :: k
  integer :: ic, c, kk
  call m_main_select(k)
  if (nest%g(k)%nchild > 0) call nest_capture(nest, k, enc%s, 0)   ! t^n の窓
  call step_instance()
  if (nest%g(k)%parent > 0) call nest_reflux_child(nest, k, enc%p%dt)   ! 保存修正: 子としての界面流束の累計
  if (nest%g(k)%nchild > 0) then
    call nest_capture(nest, k, enc%s, 1)                                ! t^{n+1} の窓(r_t > 1 の子だけ)
    call nest_reflux_parent(nest, k, enc%p%dt)                          ! 保存修正: 親としての界面流束
  end if
  do ic = 1, nest%g(k)%nchild
    c = nest%g(k)%child(ic)
    do kk = 1, nest%g(c)%rt
      call m_main_select(c)
      ! サブステップ開始時刻 t^n + (kk-1)·dt_c の帯(親の t^n と t^{n+1} の線形補間)
      call nest_prolong(nest, c, enc%g, enc%s, enc%b, real(kk - 1) / real(nest%g(c)%rt))
      call nest_advance(c)
    end do
    ! 子→親の置換(双方向。c の子は c の advance の中で c へ置換済み)。
    ! 親を select して呼ぶ(統計の par_sum_rows が親の帯を前提にする)
    call m_main_select(k)
    call nest_restrict(nest, c, encs(c)%s, encs(k)%s, encs(k)%g)
  end do
end subroutine


!----------------------------------------------------------------------
! 現在のインスタンスを 1 ステップ進める(従来の update 本体)
!----------------------------------------------------------------------
subroutine step_instance()

  associate (p => enc%p, g => enc%g, pr => enc%pr, ti => enc%ti, &
             sl => enc%sl, b => enc%b, s => enc%s, r => enc%r, &
             gm => enc%gm, gw => enc%gw, ev => enc%ev, mt => enc%mt, &
             wq => enc%wq, dw => enc%dw, bd => enc%bd, sn => enc%sn, si => enc%si, &
             gl => enc%gl, lv => enc%lv, bm => enc%bm, ic => enc%ic, sw => enc%sw, &
             ou => enc%ou, vz => enc%vz, sf => enc%sf, pd => enc%pd, wf => enc%wf, vl => enc%vl)

    call run_step(p, g, b, pr, ti, ic, s, r, sw, gm, gw, sl, ev, mt, &
                  wq, vl, dw, bd, enc%df, sn, gl, lv, bm, si, vz, sf, pd, wf, ou, &
                  enc%extpre_active, enc%extpre_fresh, enc%extpre, &
                  enc%extz_fresh, enc%extz, enc%exth_fresh, enc%exth, &
                  enc%exthg_fresh, enc%exthg, enc%extswe_fresh, enc%extswe, &
                  enc%extrn_fresh, enc%extrn, enc%ierror)

  end associate

end subroutine


!----------------------------------------------------------------------
! ライフサイクル: 終了判定
!   時間ループの継続条件の否定(全ステップ完了またはエラー)。
!   判定材料(s%it, ierror)は全ランクで同一なので collective 安全(§5)
!----------------------------------------------------------------------
logical function m_main_finished()
  if (ninst == 0) then
    m_main_finished = .true.   ! 未初期化(従来も it=0 >= nt=0 で真)
    return
  end if
  if (nest%ng > 1) then
    ! ネスト系: どの格子かのエラー、またはルートの全ステップ完了
    m_main_finished = (maxval(encs(1:ninst)%ierror) > 0 .or. &
                       encs(nest%root)%s%it >= encs(nest%root)%p%nt)
  else
    m_main_finished = (enc%ierror > 0 .or. enc%s%it >= enc%p%nt)
  end if
end function


!----------------------------------------------------------------------
! 計算を切り上げる合図のファイルが置かれたか(developer.md §279)
!   ファイルを見るのは rank 0 だけで、1 秒に 1 回(ディスクに負担を掛けない)。時計はランクごとに違うので、
!   見るかどうかを各ランクに任せず、答えを毎ステップ全ランクに配る(§5)。見つけたら消して、どこで終わるかと、
!   続きを計算できるかを画面に示す。ネスト系では、ルートの dir_result だけを見る
!----------------------------------------------------------------------
logical function stop_requested()
  integer(int64) :: now, rate
  integer :: ireq
  logical :: ex

  stop_requested = .false.
  if (m_main_finished()) return             ! 最後のステップとエラーの後は、見ずにそのまま終わる

  associate (p => encs(nest%root)%p, s => encs(nest%root)%s)
    ireq = 0
    if (is_root) then
      call system_clock(now, rate)
      if (now - stop_clock >= rate) then
        stop_clock = now
        inquire(file=stopfile(p), exist=ex)
        if (ex) ireq = 1
      end if
    end if
    call par_allreduce_maxi(ireq)
    if (ireq == 0) return

    stop_requested = .true.
    call remove_stopfile(p, stale=.false.)
    call par_info("main: found "//stopfile(p)//"; ending the run at "//trim(adjustl(s%ctime))// &
                  " (step "//itoa(s%it)//" of "//itoa(p%nt)//")")
    if (p%f_state_save > 0) then
      call par_info("main: saving the state in "//trim(p%dir_save)// &
                    "/; to continue later, set f_state_restore = 1 and another dir_result")
    else
      call par_info("main: the state is not saved (f_state_save = 0), so this run cannot be continued")
    end if
  end associate
end function


!----------------------------------------------------------------------
! 合図のファイルの名前(dir_result から)
!----------------------------------------------------------------------
function stopfile(p) result(fn)
  type(t_sysparam), intent(in) :: p
  character(:), allocatable :: fn
  fn = trim(p%dir_result)//"/"//fn_stop
end function


!----------------------------------------------------------------------
! 合図のファイルを消す(rank 0)
!   stale = .true.: 計算を始める前。前の計算への合図の残り(空のファイル)だけを消して、知らせる。中身のあるものは、
!   利用者のファイルかもしれないので消さない(init_resultdir の終わりで止まる)
!----------------------------------------------------------------------
subroutine remove_stopfile(p, stale)
  type(t_sysparam), intent(in) :: p
  logical, intent(in) :: stale
  integer :: un, ios, nbyte
  logical :: ex
  if (.not. is_root) return
  if (stale) then
    inquire(file=stopfile(p), exist=ex, size=nbyte)
    if (.not. ex .or. nbyte > 0) return
  end if
  open(newunit=un, file=stopfile(p), status='old', iostat=ios)
  if (ios == 0) close(un, status='delete', iostat=ios)
  if (stale .and. ios == 0) call par_info("main: removed "//stopfile(p)//", left from before this run")
end subroutine


!----------------------------------------------------------------------
! インスタンス枠を n 個に広げる(ネスト系: ルートの初期化後に格子数が
! 分かるため。ルートの状態は深いコピーで移す = 1 回限り)
!----------------------------------------------------------------------
subroutine grow_instances(n)
  integer, intent(in) :: n
  type(t_encflow), allocatable, target :: tmp(:)
  if (n <= ninst) return
  if (ninst /= 1) call par_stop("grow_instances: only from a single instance")
  allocate(tmp(n))
  tmp(1) = encs(1)
  call move_alloc(tmp, encs)
  ninst = n
  enc => encs(kcur)
  call par_decomp_ctx_alloc(n)
  call m_swflow_enc_ctx_alloc(n)
end subroutine


!----------------------------------------------------------------------
! 複数インスタンス: 確保と選択(developer.md §71。nesting_plan Phase 0c)
!   instances_alloc(n): インスタンス枠を n 個確保する。initialize より前に
!     1 回だけ呼ぶ(呼ばなければ initialize が 1 個確保する = 従来動作)。
!     n > 1 のときだけ B 群の文脈枠(dcp, swflow_enc)も確保する。
!   select(k): 「現在のインスタンス」を k にする。以後の initialize /
!     update / finalize / get・set_value は k に対して働く。
!     B 群のモジュール変数は kcur の枠へ退避し k の枠から復帰する。
!     全ランクで同じ順序で呼ぶこと(collective の整合。§5)
!----------------------------------------------------------------------
subroutine m_main_instances_alloc(n)
  integer, intent(in) :: n
  if (ninst > 0) call par_stop("m_main_instances_alloc: already allocated")
  if (n < 1) call par_stop("m_main_instances_alloc: n must be >= 1")
  allocate(encs(n))
  ninst = n
  if (n > 1) then
    call par_decomp_ctx_alloc(n)
    call m_swflow_enc_ctx_alloc(n)
  end if
  kcur = 1
  enc => encs(1)
end subroutine

subroutine m_main_select(k)
  integer, intent(in) :: k
  if (ninst == 0) call par_stop("m_main_select: call m_main_instances_alloc first")
  if (k < 1 .or. k > ninst) call par_stop("m_main_select: k out of range "//itoa(k))
  if (k == kcur) return
  call par_decomp_ctx_swap(kcur, k)
  call m_swflow_enc_ctx_swap(kcur, k)
  kcur = k
  enc => encs(k)
end subroutine


!----------------------------------------------------------------------
! ライフサイクル: 終了処理
!   最終出力(従来 run_main の後半)とモジュール破棄、MPI 終了。
!   エラー時の stop は行わない(呼び出し側 = m_main_all が行う)
!----------------------------------------------------------------------
subroutine m_main_finalize()
  integer :: k
  if (nest%ng > 1) then
    call nest_summary(nest)
    do k = nest%ng, 1, -1          ! 子から順に(ルートが最後 = MPI の終了もここ)
      call m_main_select(k)
      call finalize_instance()
    end do
    call nest_dispose(nest)
    call shrink_instances()
  else
    call finalize_instance()
  end if
end subroutine


!----------------------------------------------------------------------
! インスタンス枠を 1 個に戻す(grow_instances の逆。ネスト系の finalize の
! 後に呼び、同一プロセスでの再 initialize(別のケース・別の格子数。
! bmi-tester がこの使い方をする。§59)を可能にする。全インスタンスは
! dispose 済みなので、枠の中身は捨ててよい)
!----------------------------------------------------------------------
subroutine shrink_instances()
  if (ninst <= 1) return
  if (any(encs(:)%initialized)) call par_stop("shrink_instances: an instance is still initialized")
  call m_swflow_enc_ctx_dispose()
  call par_decomp_ctx_dispose()
  deallocate(encs)
  allocate(encs(1))
  ninst = 1
  kcur = 1
  enc => encs(1)
end subroutine


!----------------------------------------------------------------------
! 現在のインスタンスの終了処理(従来の finalize 本体)
!----------------------------------------------------------------------
subroutine finalize_instance()

  associate (p => enc%p, g => enc%g, pr => enc%pr, ti => enc%ti, &
             sl => enc%sl, b => enc%b, s => enc%s, r => enc%r, &
             gm => enc%gm, gw => enc%gw, ev => enc%ev, mt => enc%mt, &
             wq => enc%wq, dw => enc%dw, bd => enc%bd, sn => enc%sn, si => enc%si, &
             gl => enc%gl, lv => enc%lv, bm => enc%bm, ic => enc%ic, sw => enc%sw, &
             ou => enc%ou, vz => enc%vz, sf => enc%sf, pd => enc%pd, wf => enc%wf, vl => enc%vl)

    ! 最終出力(従来 run_main の末尾)
    call run_close(p, g, s, r, ou)

    ! モジュールを破棄
    call output_dispose(ou)
    call m_drifters_dispose(enc%df, p, g, s)  ! save は dispose で(契約5)。← swflow より前: 終わりのまとめが、
                                              ! 河道の平面積率(swflow の dispose が消す)を読む(§267)
    call m_swflow_dispose(sw, p)
    call m_tide_dispose(ti)
    call m_saltwater_dispose(sl, p, g, s)   ! save は dispose で(契約5)
    call m_precip_dispose(pr)
    call m_intercept_dispose(ic, p)
    call m_geomorph_dispose(gm, p, g, s)    ! 底層 hb の save は dispose で(契約5)
    call m_gwflow_dispose(gw, p, g, s)      ! 層2の save は dispose で(契約5)
    call m_evap_dispose(ev, p)
    call m_meteo_dispose(mt)
    call m_wq_dispose(wq, p, g, s)          ! save は dispose で(m_state より先に走る)
    call m_vegloss_dispose(vl, p, g, s)     ! save は dispose で(m_state より先に走る)
    call m_driftwood_dispose(dw, p, g, s)   ! save は dispose で(m_state より先に走る)
    call m_bldgdebris_dispose(bd, p, g, s)  ! save は dispose で(m_state より先に走る)
    call m_snow_dispose(sn, p, g, s)        ! save は dispose で(契約5)
    call m_glacier_dispose(gl, p, g, s)     ! save は dispose で(契約5)
    call m_lavaflow_dispose(lv, p, g, s)    ! save は dispose で(契約5)
    call m_bedmotion_dispose(bm, g)
    call m_swi_dispose(si, p, g)            ! save は dispose で(契約5。§49)
    call m_vzflow_dispose(vz, p, s)         ! save は dispose で(契約5。区間の途中なら残りを
                                            ! 同期して s%h へ移してから。m_state の save より先。§87)
    call m_sfm_dispose(sf, p, s)            ! save は dispose で(契約5。VZ と同じ扱い。§106)
    call m_paddy_dispose(pd, p, s)          ! save は dispose で(契約5。水田の湛水深。§127)
    call m_wavefield_dispose(wf, p, g, s)   ! save は dispose で(契約5。§90)
    call m_record_dispose(r)
    call m_state_dispose(s, p)
    call m_boundary_dispose(b)
    call m_geoinfo_dispose(g)
    call m_sysparam_dispose(p)

  end associate

  ! 終了メッセージ(画面のみ。Log には書かない = 回帰基準の Log.txt を
  ! 不変に保つ。最終の状態表示行で切れたように見えるのを防ぐ)
  if (enc%ierror > 0) then
    call par_info("main: program terminated with error(s)")
  else
    call par_info("main: program terminated normally")
  end if

  enc%initialized = .false.

  ! MPIを終了。複数インスタンスでは MPI はプロセスの資源なので、
  ! 最後に finalize されるインスタンスで終了する(他が生きている間は残す)
  if (.not. any(encs(:)%initialized)) call par_finalize()

end subroutine


!----------------------------------------------------------------------
! アクセサ: 時間情報
!   t = 現在時刻、t0 = 開始時刻、tend = 終了時刻(t0 + dt*nt)、
!   dt = 時間刻み(いずれも秒)。BMI アダプタ等の外部制御層向け
!----------------------------------------------------------------------
subroutine m_main_get_timeinfo(t, t0, tend, dt)
  double precision, intent(out) :: t, t0, tend, dt
  t = dble(enc%s%t)
  t0 = dble(enc%p%t0)
  tend = dble(enc%p%t0) + dble(enc%p%dt) * dble(enc%p%nt)
  dt = dble(enc%p%dt)
end subroutine


!----------------------------------------------------------------------
! アクセサ: 格子情報
!   論理全域格子(nx×ny、セル寸法 dx, dy)。x_ll, y_ll は左下隅セルの
!   外縁座標(georef 管理時はその値。ネストの子で georef がなければ親の
!   原点から導く = grid_origin。どちらもなければ 0)。MPI の帯分割・ハロは
!   内部実装であり、ここには現れない(bmi_plan.md §6)
!----------------------------------------------------------------------
subroutine m_main_get_gridinfo(nx, ny, dx, dy, x_ll, y_ll)
  integer, intent(out) :: nx, ny
  double precision, intent(out) :: dx, dy, x_ll, y_ll
  nx = enc%g%nx
  ny = enc%g%ny
  dx = dble(enc%g%dx)
  dy = dble(enc%g%dy)
  call grid_origin(kcur, x_ll, y_ll)
end subroutine


!----------------------------------------------------------------------
! インスタンス k の左下隅の外縁座標。georef 管理ならその値、ネストの子で
! georef がなければ親の原点と整列位置(i0, j0。子セル (1,1) が親セル
! (i0, j0) の北西角に整列)から再帰的に導く = ネスト系の全格子が同じ座標系
! (ルートの座標系。ルートに georef がなければ 0 原点)で自己記述される
! (BMI の get_grid_origin。docs/nesting_plan.md §3.9)
!----------------------------------------------------------------------
recursive subroutine grid_origin(k, x_ll, y_ll)
  integer, intent(in) :: k
  double precision, intent(out) :: x_ll, y_ll
  integer :: kp
  double precision :: xp, yp
  x_ll = 0d0
  y_ll = 0d0
  if (encs(k)%g%gr%active) then
    x_ll = encs(k)%g%gr%xul
    y_ll = encs(k)%g%gr%yul - dble(encs(k)%g%ny) * encs(k)%g%gr%csy
    return
  end if
  ! ネストなしでは nest%g は未確保。Fortran の .and. は短絡評価が保証されない
  ! ので、確保の判定と成分の参照は別の if に分ける(-fcheck で検出。§73)
  if (nest%ng <= 1) return
  if (nest%g(k)%parent <= 0) return
  kp = nest%g(k)%parent
  call grid_origin(kp, xp, yp)
  x_ll = xp + dble(nest%g(k)%i0 - 1) * dble(encs(kp)%g%dx)
  y_ll = yp + dble(encs(kp)%g%ny - (nest%g(k)%j0 - 1)) * dble(encs(kp)%g%dy) &
            - dble(encs(k)%g%ny) * dble(encs(k)%g%dy)
end subroutine


!----------------------------------------------------------------------
! アクセサ: 格子(インスタンス)の数。ネスト系では一覧の格子数(1 = ルート、
! k = 一覧の k 行目)。ネストなし・未初期化なら 1。BMI は grid id = k - 1
!----------------------------------------------------------------------
integer function m_main_get_ngrids()
  m_main_get_ngrids = max(nest%ng, 1)
end function


!----------------------------------------------------------------------
! アクセサ: 累積エラー数(update 失敗の検出用)
!----------------------------------------------------------------------
integer function m_main_get_ierror()
  m_main_get_ierror = enc%ierror
end function


!----------------------------------------------------------------------
! アクセサ: 変数の存在判定(BMI の動的変数表用。developer.md §76)
!   name は内部名。「存在する」= その量を生産するプロセスが有効であること
!   (確保の有無ではない: 常時確保でも無効ならゼロ場しかない hg・hs は
!   有効フラグで判定する)。無条件確保のセル量(h, z, e, pre, vv, qq,
!   ux, uy)は未初期化でも真(従来の固定表と同じ並びを維持するため)。
!   判定材料は全ランクで同一(param 由来)なので collective 安全(§5)。
!   ネスト系では現在選択中の格子について答える
!----------------------------------------------------------------------
logical function m_main_has_value(name)
  character(len=*), intent(in) :: name
  m_main_has_value = (var_state(name) == 0)
end function


!----------------------------------------------------------------------
! 変数の状態: 0 = 存在、1 = 未知の内部名、4 = 既知だが機能無効(存在しない)
!   get/set_value は冒頭でこれを ierr として返す(未知名と機能無効を
!   利用者へ区別して伝えるため)
!----------------------------------------------------------------------
integer function var_state(name)
  character(len=*), intent(in) :: name
  logical :: ready
  ! 機能依存の判定にはインスタンスが初期化済みであることが要る(未初期化・
  ! finalize 後は「存在しない」)。.and. の短絡評価は保証されないので分ける(§73)
  ready = (ninst > 0)
  if (ready) ready = associated(enc)
  if (ready) ready = enc%initialized
  select case (trim(name))
  case ('h', 'z', 'e', 'pre', 'vv', 'qq', 'ux', 'uy', 'hmax', 'vvmax', 'qqmax')
    var_state = 0                 ! 無条件確保のセル量(常に存在)
  case ('rn')                     ! 粗度係数(物性係数。常時確保 = 常に存在。§77)
    var_state = 0
  ! --- 機能依存(存在 = その量を生産するプロセスが有効。§76)---
  case ('hg')                     ! 地下貯留(層1): 配列は常時確保だが gwflow が無効ならゼロ場
    var_state = cond(ready, enc%gw%enabled)
  case ('swe')                    ! 積雪水量(fn_snow)
    var_state = cond(ready, allocated(enc%s%swe))
  case ('sd')                     ! 土層厚(m_output の Sd と同じ条件)
    var_state = cond(ready, allocated(enc%g%sd) .and. allocated(enc%s%sd))
  case ('hs')                     ! 浮遊砂柱状量: 配列は常時確保だが輸送が無効ならゼロ場
    var_state = cond(ready, enc%s%sed_active)
  case ('cqc')                    ! 輸送物質濃度(fn_wq)
    var_state = cond(ready, enc%s%wq_active)
  case ('hi')                     ! 氷厚(fn_glacier)
    var_state = cond(ready, allocated(enc%s%hi))
  case ('hl')                     ! 溶岩厚(fn_lavaflow)
    var_state = cond(ready, allocated(enc%s%hl))
  ! --- ダム・湖沼(&list_struct_dam。ルート格子のダムだけ = BMI のダムの点の格子。§133)---
  case ('dam_h', 'dam_v', 'dam_qin', 'dam_qout', 'dam_qsp')
    var_state = 4
    if (ready) var_state = cond(ready, kcur == 1 .and. m_boundary_dam_count(enc%b) > 0)
  case ('dam_qtgt')               ! 目標放流量: 外部運転(f_dam_mode = 6)のダムがあるとき
    var_state = 4
    if (ready) var_state = cond(ready, kcur == 1 .and. m_boundary_dam_has_ext(enc%b))
  case default
    var_state = 1
  end select
contains
  integer function cond(ready, enabled)
    logical, intent(in) :: ready, enabled
    cond = 4
    if (.not. ready) return
    if (enabled) cond = 0
  end function
end function


!----------------------------------------------------------------------
! アクセサ: 状態量の全域コピー取得
!   name は内部名('h', 'z', 'e', 'pre', … var_state の一覧)。CSDMS Standard Names への
!   対応付けは BMI アダプタ側の責務(m_main は BMI を知らない)。
!   dest は全域 (1:nx, 1:ny)。全域窓・担当帯の外は 0 で埋める。
!   MPI では全ランク collective に呼び、有効な値は rank0 のみ
!   (par_gather_to の契約)。ierr: 0 = 成功、1 = 未対応の変数名、
!   4 = 既知だが機能無効(var_state)
!----------------------------------------------------------------------
subroutine m_main_get_value(name, dest, ierr)
  character(len=*), intent(in) :: name
  real, intent(inout) :: dest(:,:)
  integer, intent(out) :: ierr
  dest = 0.
  ierr = var_state(name)          ! 1 = 未知名、4 = 機能無効(存在しない)
  if (ierr /= 0) return
  select case (trim(name))
  case ('h')
    call par_gather_to(dest, enc%s%h)
  case ('z')
    ! s%z は h 等と同じ帯確保の通常配列なので素直に gather できる
    ! (§11 の「z のみ rank0 が全域保持」は geoinfo の g%z の話で
    ! s%z ではない。§54 の帯下限の懸念は誤解だった — §58 に記録)
    call par_gather_to(dest, enc%s%z)
  case ('e')
    call par_gather_to(dest, enc%s%e)
  case ('pre')
    call par_gather_to(dest, enc%s%pre)
  case ('vv')
    call par_gather_to(dest, enc%s%vv)
  case ('qq')
    call par_gather_to(dest, enc%s%qq)
  case ('hmax')
    call par_gather_to(dest, enc%s%hmax)
  case ('vvmax')
    call par_gather_to(dest, enc%s%vvmax)
  case ('qqmax')
    call par_gather_to(dest, enc%s%qqmax)
  case ('rn')
    ! 物性係数(P 区分。§77)。g%rn は方式2の帯配列(scatter_coeffs 後は
    ! rank0 も帯)なので s の量と同じく gather できる。返すのは現に効いて
    ! いる場(rn0_rw の河道上書き・外部 set を含む)
    call par_gather_to(dest, enc%g%rn)
  ! --- 機能依存の状態量(存在は var_state が判定済み。§76)---
  case ('hg')
    call par_gather_to(dest, enc%s%hg)
  case ('swe')
    call par_gather_to(dest, enc%s%swe)
  case ('sd')
    call par_gather_to(dest, enc%s%sd)
  case ('hs')
    call par_gather_to(dest, enc%s%hs)
  case ('cqc')
    call par_gather_to(dest, enc%s%cqc)
  case ('hi')
    call par_gather_to(dest, enc%s%hi)
  case ('hl')
    call par_gather_to(dest, enc%s%hl)
  case ('ux', 'uy')
    ! 流速のセル中心成分(導出量。vv = 速さ、qdir = x 軸からの流向角
    ! から合成する。座標系は内部規約 = +x 東、+y は j 増加方向 = 南。
    ! 標準形(+y 北)への符号変換は BMI 層の責務。§60)
    derive: block
      real, allocatable :: wk(:,:)
      integer :: i, j
      allocate(wk(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      if (trim(name) == 'ux') then
        !$omp parallel do &
        !$omp   default(none) shared(dcp, enc, wk)
        do j = dcp%js, dcp%je
          do i = 1, enc%g%nx
            wk(i,j) = enc%s%vv(i,j) * cos(enc%s%qdir(i,j))
          end do
        end do
        !$omp end parallel do
      else
        !$omp parallel do &
        !$omp   default(none) shared(dcp, enc, wk)
        do j = dcp%js, dcp%je
          do i = 1, enc%g%nx
            wk(i,j) = enc%s%vv(i,j) * sin(enc%s%qdir(i,j))
          end do
        end do
        !$omp end parallel do
      end if
      call par_gather_to(dest, wk)
    end block derive
  case default
    ierr = 1
  end select
end subroutine


!----------------------------------------------------------------------
! アクセサ: 強制場・状態の設定(BMI set_value 用)
!   name は内部名('pre', 'z', 'h', 'hg', 'swe')。src は全域 (1:nx, 1:ny)・
!   内部行順(j=1 が北)。値はステージングに格納するだけで、適用は
!   次の update 冒頭で行う(bmi_plan.md §4.2、developer.md §56・§57)。
!   - 'pre': 強制。降水がファイル駆動(prtype /= 0)のときは受理しない
!     (生産者は変数ごとに一人)。次に set されるまで持続する。
!   - 'z':   準静的な共有状態の外部更新。ENCflow 側の z 更新プロセス
!     (geomorph・glacier・lavaflow)がすべて無効のときのみ受理。
!     海セルは適用除外(tide の水位表現 s%z と共存)。一回適用。
!   - 'h':   データ同化型の状態上書き(置換であり加算ではない。水を
!     足すなら 'pre' を使う)。常に受理。運動量(u,v,m,n)は触らない。
!     一回適用。
!   - 'hg':  地下貯留(層1)の置換(§76 の S 区分。h と同じ意味論)。
!     存在(gwflow 有効)かつ鉛直モデルが置換に整合できるとき
!     (m_gwflow_can_replace_hg: hg 以外に私有の状態を持たないモデル。
!     バケツ・Green-Ampt・鉛直なしのすべて。§76.2)のみ受理。一回適用、
!     陸セルのみ、適用後ハロ交換。
!   - 'swe': 積雪水量の置換(同上。fn_snow 有効時のみ存在)。一回適用、
!     陸セルのみ。
!   - 'rn':  粗度係数(Manning の n)の外部上書き(§77 の P 区分 =
!     パラメータ。状態ではないので保存則の再スケールも save もなく、
!     次の set まで持続する。利用側は initialize 後に再供給する)。
!     有効セル(x>0。海セルを含む = read_rn と同じマスク)に一回適用し、
!     g%rn のハロ交換まで行う(運動量項がエッジで隣接セルと平均する)。
!     STG 格子系(f_gridsystem=1)は init で rn を私有配列へ写すため
!     受理しない(ierr=2)。負値は ierr=3
!   ierr: 0 = 成功、1 = 未対応の変数名、2 = 許可されない(生産者が
!   既に存在)、3 = 不正値(負の降水強度・負の水深・負の粗度)、4 = 既知
!   だが機能無効(var_state)
!----------------------------------------------------------------------
subroutine m_main_set_value(name, src, ierr)
  ! MPI では全ランク collective に呼ぶこと。src は rank0 のみ有効
  ! (get と対称。rank0 以外はサイズ1のダミーでよい = par_scatter_cell
  ! の契約)。値検査は rank0 で行い、結果を全ランク集約してから
  ! 帯+ハロへ scatter する(§58)
  character(len=*), intent(in) :: name
  real, intent(in) :: src(:,:)
  integer, intent(out) :: ierr
  ierr = var_state(name)          ! 1 = 未知名、4 = 機能無効(存在しない)
  if (ierr /= 0) return
  select case (trim(name))
  case ('pre')
    if (enc%pr%prtype /= 0) then
      ierr = 2
      return
    end if
    if (is_root) then
      if (any(src < 0.)) ierr = 3
    end if
    call par_allreduce_maxi(ierr)   ! 判定を全ランク同一に(§5)
    if (ierr > 0) return
    if (.not. allocated(enc%extpre)) then
      allocate(enc%extpre(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
    call par_scatter_cell(src, enc%extpre)
    enc%extpre_active = .true.
    enc%extpre_fresh = .true.
  case ('z')
    if (enc%gm%enabled .or. enc%gl%enabled .or. enc%lv%enabled .or. enc%bm%enabled) then
      ierr = 2
      return
    end if
    if (.not. allocated(enc%extz)) then
      allocate(enc%extz(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
    call par_scatter_cell(src, enc%extz)
    enc%extz_fresh = .true.
  case ('h')
    if (is_root) then
      if (any(src < 0.)) ierr = 3
    end if
    call par_allreduce_maxi(ierr)   ! 判定を全ランク同一に(§5)
    if (ierr > 0) return
    if (.not. allocated(enc%exth)) then
      allocate(enc%exth(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
    call par_scatter_cell(src, enc%exth)
    enc%exth_fresh = .true.
  case ('hg')
    ! S 区分(§76): 所有モデルが置換に整合できるときのみ(hg 以外に私有の
    ! 状態を持つ鉛直モデルは拒否する。今のモデルはすべて受理。§76.2)。
    ! 判定材料は全ランク同一
    if (.not. m_gwflow_can_replace_hg(enc%gw)) then
      ierr = 2
      return
    end if
    if (is_root) then
      if (any(src < 0.)) ierr = 3
    end if
    call par_allreduce_maxi(ierr)   ! 判定を全ランク同一に(§5)
    if (ierr > 0) return
    if (.not. allocated(enc%exthg)) then
      allocate(enc%exthg(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
    call par_scatter_cell(src, enc%exthg)
    enc%exthg_fresh = .true.
  case ('swe')
    if (is_root) then
      if (any(src < 0.)) ierr = 3
    end if
    call par_allreduce_maxi(ierr)   ! 判定を全ランク同一に(§5)
    if (ierr > 0) return
    if (.not. allocated(enc%extswe)) then
      allocate(enc%extswe(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
    call par_scatter_cell(src, enc%extswe)
    enc%extswe_fresh = .true.
  case ('rn')
    ! P 区分(§77)。STG は m_swflow_stg_init が g%rn を私有 DN に写して
    ! 以後 g%rn を読まないため、更新が効かない set は受理しない
    if (enc%p%f_gridsystem /= 0) then
      ierr = 2
      return
    end if
    if (is_root) then
      if (any(src < 0.)) ierr = 3
    end if
    call par_allreduce_maxi(ierr)   ! 判定を全ランク同一に(§5)
    if (ierr > 0) return
    if (.not. allocated(enc%extrn)) then
      allocate(enc%extrn(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
    call par_scatter_cell(src, enc%extrn)
    enc%extrn_fresh = .true.
  case default
    ierr = 1
  end select
end subroutine


!----------------------------------------------------------------------
! アクセサ: ダム・湖沼の数(ルート格子。BMI のダムの点の格子の大きさ。§133)
!   未初期化・finalize 後は 0
!----------------------------------------------------------------------
integer function m_main_dam_count()
  m_main_dam_count = 0
  if (ninst <= 0) return
  if (.not. encs(1)%initialized) return
  m_main_dam_count = m_boundary_dam_count(encs(1)%b)
end function


!----------------------------------------------------------------------
! アクセサ: ダムの量を番号順に取り出す(ルート格子。§133)
!   name は内部名 'dam_h'(水位 m)・'dam_v'(貯水量 m3)・'dam_qin'・'dam_qout'・
!   'dam_qsp'(流入・放流・スピル m3/s)・'dam_qtgt'(目標放流量 m3/s。外部運転の
!   ダムは設定値、ほかはその運転則の放流)。値はこの歩の終わりの診断量で全ランク
!   同値(collective なし。MPI でも全ランクで呼んでよい)。dest の長さはダム数。
!   ierr: 0 = 成功、1 = 未対応の名前か長さの不一致、4 = 既知だが存在しない
!----------------------------------------------------------------------
subroutine m_main_get_dam(name, dest, ierr)
  character(len=*), intent(in) :: name
  real, intent(inout) :: dest(:)
  integer, intent(out) :: ierr
  ierr = var_state(name)
  if (ierr /= 0) return
  if (size(dest) /= m_boundary_dam_count(encs(1)%b)) then
    ierr = 1
    return
  end if
  call m_boundary_dam_get(encs(1)%b, trim(name(5:)), dest)
end subroutine


!----------------------------------------------------------------------
! アクセサ: 外部運転のダムの目標放流量を設定する(ルート格子。BMI の F 区分 =
! 次の set まで持続。§133)
!   name = 'dam_qtgt' のみ。src はダム数の長さで番号順。外部運転(f_dam_mode = 6)で
!   ないダムの要素は無視する。MPI では全ランク collective に呼び、src は rank0 の
!   値を使う(get・set_value と同じ規約。§58): 値検査を rank0 で行い、判定を
!   allreduce で揃えてから、rank0 の値を総和で全ランクへ配る(他ランクは 0 を
!   足すだけなので値は厳密に rank0 と同じ)。save しない(再開時は dam_q0)。
!   ierr: 0 = 成功、1 = 未対応の名前か長さの不一致、3 = 負の値、4 = 既知だが
!   存在しない(外部運転のダムがない)
!----------------------------------------------------------------------
subroutine m_main_set_dam(name, src, ierr)
  character(len=*), intent(in) :: name
  real, intent(in) :: src(:)
  integer, intent(out) :: ierr
  real, allocatable :: v(:)
  integer :: n, flag
  ierr = var_state(name)
  if (ierr /= 0) return
  if (trim(name) /= 'dam_qtgt') then
    ierr = 1
    return
  end if
  n = m_boundary_dam_count(encs(1)%b)
  allocate(v(n), source = 0.0)
  flag = 0
  if (is_root) then
    if (size(src) /= n) then
      flag = 1
    else
      v = src(1:n)
      if (any(v < 0.0)) flag = 3
    end if
  end if
  call par_allreduce_maxi(flag)
  if (flag /= 0) then
    ierr = flag
    return
  end if
  if (.not. is_root) v = 0.0
  call par_allreduce_sumr(v)
  call m_boundary_dam_set_target(encs(1)%b, v)
end subroutine


!----------------------------------------------------------------------
! アクセサ: ダムの代表点の座標(ルート格子。BMI のダムの点の格子の節点。§133)
!   代表セル(捕捉集合の先頭セル。捕捉集合を持たない追加の放流工は放流セルの
!   先頭)の中心。座標は BMI の格子と同じ(x 東・y 北。原点はルート格子の左下隅 =
!   get_grid_origin。行 j = 1 が北端なので y = y0 + (ny − j + 0.5) dy)
!----------------------------------------------------------------------
subroutine m_main_get_dam_xy(x, y)
  double precision, intent(out) :: x(:), y(:)
  double precision :: x_ll, y_ll
  integer :: k, i, j, n
  x = 0.0d0
  y = 0.0d0
  n = min(m_main_dam_count(), size(x), size(y))
  if (n <= 0) return
  call grid_origin(1, x_ll, y_ll)
  do k = 1, n
    call m_boundary_dam_cell(encs(1)%b, k, i, j)
    x(k) = x_ll + (dble(i) - 0.5d0) * dble(encs(1)%g%dx)
    y(k) = y_ll + (dble(encs(1)%g%ny - j) + 0.5d0) * dble(encs(1)%g%dy)
  end do
end subroutine


!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

!----------------------------------------------------------------------
! 時間ループ前の初期化・初期出力(従来 run_main の前半)
!----------------------------------------------------------------------
subroutine run_init(p, g, b, pr, ic, s, r, sl, ev, mt, wq, vl, dw, bd, df, ou, ierror)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(inout) :: b
  type(t_precip), intent(in) :: pr
  type(t_intercept), intent(inout) :: ic   ! 遮断(貯留型は calc/step/draw が状態を更新)
  type(t_state), intent(inout) :: s
  type(t_record), intent(inout) :: r
  type(t_saltwater), intent(inout) :: sl  ! 淡塩2層(台帳 salt.csv の初期の行。§146)
  type(t_evap), intent(inout) :: ev    ! 蒸発散(PET の日次更新・累積診断を保持)
  type(t_meteo), intent(inout) :: mt   ! 気象強制場(分布気温の読み進みを保持)
  type(t_wq), intent(inout) :: wq      ! 水質(発生源・台帳を保持)
  type(t_vegloss), intent(inout) :: vl    ! 木の流出と倒伏(根の強さ・深さと台帳を保持。§208)
  type(t_driftwood), intent(inout) :: dw  ! 流木(立木ストック・台帳を保持。§50)
  type(t_bldgdebris), intent(inout) :: bd ! 家屋瓦礫(家屋ストック・台帳を保持。§63)
  type(t_drifters), intent(inout) :: df   ! 漂流物(群の諸元・区域・台帳を保持。§267)
  type(t_output), intent(inout) :: ou     ! 分布出力(集約バッファ・装置番号)
  integer, intent(out) :: ierror
  logical :: pr_updated    ! このコールで降雨分布が実際に更新されたか
  integer :: it_pr         ! 降水分布を作る時刻のステップ(再開では最後の更新のステップ)

  call par_info("main: number of processes: "//itoa(nproc))
  call par_info("main: number of threads: "//itoa(p%num_threads))
  call par_info("main: real precision: "//itoa(storage_size(1.0))//" bit")
  call par_info("main: number of valid cells: "//itoa(s%n_valcells))
  if (watch_stop .and. kcur == nest%root) &    ! 切り上げかた(表のすぐ上。ネスト系ではルートだけ)
    call par_info("main: to end this run early and keep the maximum maps: touch "//stopfile(p))

  ! 諸情報を初期化
  !   時間軸は絶対時刻1本(s%t = t0 + dt*it)。フレッシュランは it=0 から、
  !   restore 時は save 記録の it(s%it0)から継続する(§7)。
  !   出力ファイル番号 s%ifn も restore 時は続き番号(m_state_init が設定済み)
  call m_state_updatetime(s, p, s%it0)    ! 時刻情報を初期化
  ! 初期降水分布を作成。降水は dt_prupdate ごとに作り、次の更新まで同じ値を持つ(prtype = 1・2)。
  ! 再開の時刻が更新の境目でなければ、中断なしランがいま持っている値(最後の更新の時刻で作った値)を
  ! その時刻で作り直す(降水は保存しない。§7.8)。prtype = 3 は idt_prupdate = 1 なので it_pr = it0。
  ! 標高勾配 f_prec_lapse の係数は、いまの z(氷河があれば z + hi)で掛かる
  it_pr = s%it0 - mod(s%it0, pr%idt_prupdate)
  if (it_pr /= s%it0) call m_state_updatetime(s, p, it_pr)
  call m_precip_makepre(pr, p, g, s, mt, pr_updated)
  if (it_pr /= s%it0) call m_state_updatetime(s, p, s%it0)
  if (pr_updated) call m_intercept_calc(ic, p, g, s, 0)  ! 遮断による有効雨量化(fn_intercept 未指定なら no-op)
  call m_state_calcstat(s, p, g)          ! 統計情報を計算
  call m_wq_derive(wq, p, g, s)           ! 初期濃度場の導出(初期出力・プローブより
                                          ! 前に。fn_wq 未指定なら no-op。§30)
  call m_drifters_start(df, p, g, s)      ! 計算の始めに浮いている漂流物を動ける状態にする
                                          ! (fn_drifters 未指定なら no-op。§267)

  ! 初期状態の出力(ファイルへの書き込みはランク0のみ。番号 0 は
  ! 「このランの開始状態」の固定スロット: restore 時は復元状態が書かれる)
  call m_state_printstate(p, s)         ! 途中経過を画面に出力
  call output_state(ou, p, g, s, 0)     ! 初期状態をファイル出力(集約は output_matrix 内)
  call m_record_probe(r, p, s)          ! プローブの値を出力
  call m_record_flux(r, p, s)           ! フラックスの値を出力
  call m_boundary_dam_record(b, p, s)   ! ダム CSV(ダムがなければ no-op)
  call m_boundary_struct_record(b, p, s) ! 構造物の流量の台帳(ポンプ・カルバート・分水がなければ no-op。§156)
  call m_evap_record(ev, p, s)          ! 蒸発散 CSV(fn_evap 未指定なら no-op)
  call m_wq_record(wq, p, g, s)         ! 水質 CSV(fn_wq 未指定なら no-op)
  call m_saltwater_record(sl, p, g, s)  ! 塩水の台帳 CSV(fn_salt 未指定なら no-op。§146)
  call m_vegloss_record(vl, g, s)       ! 木の流出と倒伏の CSV(fn_vegloss 未指定なら no-op)
  call m_driftwood_record(dw, p, g, s)  ! 流木 CSV(fn_driftwood 未指定なら no-op)
  call m_bldgdebris_record(bd, p, g, s) ! 瓦礫 CSV(fn_bldgdebris 未指定なら no-op)
  call m_drifters_record(df, g, s)      ! 漂流物 CSV(fn_drifters 未指定なら no-op。§267)
  ierror = 0                            ! エラー数をリセット

  ! デバッグ用データを出力
  call output_chk_geoinfo(g)

end subroutine


!----------------------------------------------------------------------
! 計算本体: 時間ステップ1回分(従来 run_main のループ本体)
!   進行位置は s%it が正本(m_state_updatetime が更新)。エラーは
!   ierror に累積し、継続判定は呼び出し側(m_main_finished)が行う
!----------------------------------------------------------------------
subroutine run_step(p, g, b, pr, ti, ic, s, r, sw, gm, gw, sl, ev, mt, wq, vl, dw, bd, df, sn, gl, lv, bm, si, vz, sf, pd, wf, &
                    ou, &
                    extpre_active, extpre_fresh, extpre, &
                    extz_fresh, extz, exth_fresh, exth, &
                    exthg_fresh, exthg, extswe_fresh, extswe, &
                    extrn_fresh, extrn, ierror)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(inout) :: g  ! 原則不変。例外は BMI の P 区分(rn の外部上書き。§77)
  type(t_boundary), intent(inout) :: b
  type(t_precip), intent(in) :: pr
  type(t_tide), intent(inout) :: ti    ! titype=4 の分布バッファを更新するため inout
  type(t_saltwater), intent(inout) :: sl
  type(t_intercept), intent(inout) :: ic   ! 遮断(貯留型は calc/step/draw が状態を更新)
  type(t_state), intent(inout) :: s
  type(t_record), intent(inout) :: r
  type(t_geomorph), intent(inout) :: gm
  type(t_gwflow), intent(inout) :: gw  ! 地下水(各モデルの私有状態を成分として持つ)
  type(t_swflow), intent(in) :: sw
  type(t_evap), intent(inout) :: ev    ! 蒸発散(PET の日次更新・累積診断を保持)
  type(t_meteo), intent(inout) :: mt   ! 気象強制場(分布気温の読み進みを保持)
  type(t_wq), intent(inout) :: wq      ! 水質(発生源・台帳を保持)
  type(t_vegloss), intent(inout) :: vl    ! 木の流出と倒伏(根の強さ・深さと台帳を保持。§208)
  type(t_driftwood), intent(inout) :: dw  ! 流木(立木ストック・台帳を保持。§50)
  type(t_bldgdebris), intent(inout) :: bd ! 家屋瓦礫(家屋ストック・台帳を保持。§63)
  type(t_drifters), intent(inout) :: df   ! 漂流物(群の諸元・区域・台帳を保持。§267)
  type(t_snow), intent(inout) :: sn    ! 積雪・融雪(SWE とスナップショットを保持)
  type(t_glacier), intent(inout) :: gl    ! 氷河(氷厚 s%hi と作業台帳を保持)
  type(t_lavaflow), intent(inout) :: lv   ! 溶岩流(溶岩厚 s%hl と作業台帳を保持)
  type(t_bedmotion), intent(inout) :: bm  ! 規定底面運動(スナップショットの読み進みを保持)
  type(t_swi), intent(inout) :: si     ! 土壌雨量指数(タンク貯留を保持。§49)
  type(t_vzflow), intent(inout) :: vz  ! VZ 流出(共有参照柱・区画・出口。§87)
  type(t_sfm), intent(inout) :: sf     ! 貯留関数法の区画流出(区画のタンク・出口。§106)
  type(t_paddy), intent(inout) :: pd   ! 水田貯留(水田のサブグリッドのタンク。§127)
  type(t_wavefield), intent(inout) :: wf  ! 沿岸の波浪場(ビン別エネルギー・台帳。§90)
  type(t_output), intent(inout) :: ou  ! 分布出力(集約バッファ・装置番号)
  logical, intent(in) :: extpre_active    ! BMI 外部降水供給モードか
  logical, intent(inout) :: extpre_fresh  ! 未適用の新しい場があるか(適用で消す)
  real, allocatable, intent(in) :: extpre(:,:)  ! ステージング場 (m/s。帯形状。
                                                ! active のときのみ確保・参照)
  logical, intent(inout) :: extz_fresh    ! 未適用の外部 z があるか(適用で消す)
  real, allocatable, intent(in) :: extz(:,:)    ! ステージング場 (m。帯形状)
  logical, intent(inout) :: exth_fresh    ! 未適用の外部 h があるか(適用で消す)
  real, allocatable, intent(in) :: exth(:,:)    ! ステージング場 (m。帯形状)
  logical, intent(inout) :: exthg_fresh   ! 未適用の外部 hg があるか(適用で消す。§76)
  real, allocatable, intent(in) :: exthg(:,:)   ! ステージング場 (m。帯形状)
  logical, intent(inout) :: extswe_fresh  ! 未適用の外部 swe があるか(適用で消す)
  real, allocatable, intent(in) :: extswe(:,:)  ! ステージング場 (m。帯形状)
  logical, intent(inout) :: extrn_fresh   ! 未適用の外部 rn があるか(適用で消す。§77)
  real, allocatable, intent(in) :: extrn(:,:)   ! ステージング場 (s m-1/3。帯形状)
  integer, intent(inout) :: ierror
  integer :: it            ! このステップの時間カウント(= s%it + 1)
  integer :: i, j          ! 外部降水の適用ループ用
  logical :: do_file       ! このステップでファイル出力するか
  logical :: do_recd       ! このステップでプローブ・フラックス出力するか
  logical :: pr_updated    ! このコールで降雨分布が実際に更新されたか
  logical :: pre_rewritten ! このステップで s%pre を書き直したか(雪の
                           ! 雨/雪分離のスナップショット契約 §31 に渡す)

  it = s%it + 1
  pr_updated = .false.     ! makepre 未実行ステップの参照を定義済みにする
                           ! (読むのは makepre 実行ステップのみ = 挙動不変)
  pre_rewritten = .false.

  ! 時刻情報を更新
  call m_state_updatetime(s, p, it)

  ! BMI 外部状態(z, h)の適用(§57。set_value された場の一回適用)。
  ! 契約は m_geomorph の z 更新と同一: 陸セルのみ(z は海セル除外 =
  ! tide の水位表現と共存)、h を保存する側の量から e = z + h を一括
  ! 回復し、z はハロ交換まで済ませる(h のハロは swflow のステップ頭
  ! 交換が運ぶ)。運動量(u,v,m,n)は触らない(§57 の契約)
  if (extz_fresh .or. exth_fresh) then
    if (extz_fresh) then
      !$omp parallel do &
      !$omp   default(none) shared(dcp, g, s, extz)
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
          s%z(i,j) = extz(i,j)
        end do
      end do
      !$omp end parallel do
    end if
    if (exth_fresh) then
      !$omp parallel do &
      !$omp   default(none) shared(dcp, g, s, exth)
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
          s%h(i,j) = exth(i,j)
        end do
      end do
      !$omp end parallel do
    end if
    ! e の整合回復(m_geomorph と同じ範囲 = x > 0 の全セル。海セルは
    ! z = η−hsea0, h = hsea0 のため e = η となり正しい)
    !$omp parallel do &
    !$omp   default(none) shared(dcp, g, s)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        s%e(i,j) = s%z(i,j) + s%h(i,j)
      end do
    end do
    !$omp end parallel do
    if (extz_fresh) call par_halo_cell(s%z)
    extz_fresh = .false.
    exth_fresh = .false.
  end if

  ! BMI 外部状態(hg, swe)の適用(§76。S 区分 = データ同化型の置換。h と
  ! 同じマスク = 陸セルのみ、一回適用、所有モジュール(gwflow・snow)の calc
  ! の前)。hg は近傍を読む側方モデルのためハロ交換まで済ませる(gwflow の
  ! 契約3 と同じ)。swe はセル局所量なので不要。受理条件(存在・所有モデル
  ! の整合・非負)は m_main_set_value が判定済み
  if (exthg_fresh) then
    !$omp parallel do &
    !$omp   default(none) shared(dcp, g, s, exthg)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
        s%hg(i,j) = exthg(i,j)
      end do
    end do
    !$omp end parallel do
    call par_halo_cell(s%hg)
    exthg_fresh = .false.
  end if
  if (extswe_fresh) then
    !$omp parallel do &
    !$omp   default(none) shared(dcp, g, s, extswe)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
        s%swe(i,j) = extswe(i,j)
      end do
    end do
    !$omp end parallel do
    extswe_fresh = .false.
  end if

  ! BMI 外部パラメータ(rn)の適用(§77。P 区分 = 物性係数の外部上書き)。
  ! マスクは read_rn と同じ有効セル全体(x>0。海セルも粗度を持つ)。
  ! 状態ではないので e の回復や柱状量の再スケールはなく、g%rn を書き換えて
  ! ハロ交換するだけ(運動量項が隣接セルとエッジ平均する。geomorph の
  ! 各過程・wq・拡散項も同じ g%rn を読むので自動的に追随する)。
  ! swflow の前であればよく、他の外部状態の適用と同じ位置に置く
  if (extrn_fresh) then
    !$omp parallel do &
    !$omp   default(none) shared(dcp, g, extrn)
    do j = dcp%js, dcp%je
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        g%rn(i,j) = extrn(i,j)
      end do
    end do
    !$omp end parallel do
    call par_halo_cell(g%rn)
    extrn_fresh = .false.
  end if

  ! 規定底面運動(fn_bedmotion 未指定なら no-op)。このステップ末尾の時刻の
  ! 地盤変位を補間し、増分を z に加える(h 不変・e 回復・z ハロ交換まで。
  ! 上の extz と同じ契約・同じ位置 = swflow の前。bedmotion_plan.md §4)
  call m_bedmotion_calc(bm, p, g, s, it)

  if (extpre_active) then
    ! BMI 外部供給(bmi_plan.md §4.2)。set_value された場を makepre の
    ! 代わりに適用する(新しい場が来た最初のステップのみ = pr_updated と
    ! 同じ意味論で、遮断の二重減衰を防ぐ。以降は次の set まで持続)。
    ! 適用マスクと prh 換算は makepre(prtype=1)と同一。runoff_rate 等の
    ! precip モジュール機能は通らない = 素の降水強度 (m/s) を与える契約
    if (extpre_fresh) then
      !$omp parallel do &
      !$omp   default(none) shared(dcp, g, s, extpre)
      do j = dcp%js, dcp%je
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
          s%pre(i,j) = extpre(i,j)
          s%prh(i,j) = s%pre(i,j) * 3600 * 1000
        end do
      end do
      !$omp end parallel do
      call m_intercept_calc(ic, p, g, s, it)
      extpre_fresh = .false.
      pre_rewritten = .true.
    end if
  else
    ! dt_prupdate 間隔で降水分布を更新し、更新時のみ遮断を適用する
    ! (prtype=3 は makepre が呼ばれても分布を更新しないステップがあり、
    !  そこで遮断を再適用すると二重減衰になる。updated が正本)
    if (mod(it, pr%idt_prupdate) == 0) then
      call m_precip_makepre(pr, p, g, s, mt, pr_updated)
      if (pr_updated) call m_intercept_calc(ic, p, g, s, it)
      pre_rewritten = pr_updated
    end if
  end if

  ! 貯留型遮断モデルの毎ステップ更新(swflow が s%pre を読む前に呼ぶ。
  ! step 口を持たないモデル(固定遮断率)や無効時は何もしない)
  call m_intercept_step(ic, p, g, s, it)

  ! 積雪・融雪(fn_snow 未指定なら no-op。遮断後降水の雨/雪分離で
  ! s%pre を液体分に減じ、融雪を h へ直接投入する。swflow より前。
  ! pre_rewritten = 上流が s%pre を書き直したステップ(スナップショット
  ! 契約。§31。ファイル駆動時は従来の mod∧updated と同値)
  call m_snow_calc(sn, p, g, s, mt, &
                   pre_rewritten .or. m_intercept_has_step(ic))

  ! 土壌雨量指数(fn_swi 未指定なら no-op。遮断適用後の地上雨量 s%pre を
  ! 読む純診断。どの物理場にも書かない。§49)
  call m_swi_calc(si, p, g, s)

  ! 氷河(fn_glacier 未指定なら no-op。氷面の度日融解を毎ステップ h へ
  ! 投入し、雪崩再配分・氷化・SIA 流動・氷河侵食を dt_glacier 間隔で
  ! 行う。侵食時は s%z / s%sd の更新と e 回復・ハロ交換まで済ませる。
  ! snow の後(SWE を受ける)・swflow の前(融解水を流す)。§45)
  call m_glacier_calc(gl, p, g, s, mt, it)

  ! 境界条件を準備
  call m_boundary_makebdc(b, p, g, s, gw%cond)

  ! 潮位を更新して海セルへ適用(fn_tide 未指定なら no-op。更新間隔は
  ! dt_tiupdate。s%z の変更はステップ頭のハロ交換が運ぶので swflow より前に)
  call m_tide_calc(ti, p, g, s)

  ! 沿岸の波浪場(fn_wavefield 未指定なら no-op。非定常は毎ステップ、準定常は
  ! dt_wave ごとに、前ステップ確定の水深を背景に更新する。tide の後 = 潮位を
  ! 反映した水深、swflow の前 = 段 W2 以降の外力・摩擦が同じステップの波浪場を
  ! 使う位置。W1 は流れ・地形に作用しない。§90)
  call m_wavefield_calc(wf, p, g, s, it)

  ! 地表水を計算
  call m_swflow_calc(sw, p, g, b, s, ierror)

  ! 発散検出はランク局所のため、判定に先立ち全ランク最大へ集約する
  call par_allreduce_maxi(ierror)

  ! 鉛直不飽和浸透(VZ)流出(fn_vz 未指定なら no-op。swflow が VZ セルに入れた
  ! 雨を s%h から回収し、同期時刻なら共有参照柱を進めて区画の排水を出口セルの
  ! s%h へ移す(e 回復まで)。地下水と同じ「swflow の後に s%h から取る」結合。§87)
  call m_vzflow_calc(vz, p, g, s, it)

  ! 貯留関数法の区画流出(fn_sfm 未指定なら no-op。VZ と同じ結合: swflow が区画セルに
  ! 入れた雨を s%h から回収し、同期時刻なら区画のタンクを進めて流出を出口セルの
  ! s%h へ移す。VZ とは区画が重ならないので順序は結果に影響しない。§106)
  call m_sfm_calc(sf, p, g, s, it)

  ! 水田貯留(fn_paddy 未指定なら no-op。VZ・貯留関数と同じ結合: swflow が水田の上に入れた雨を
  ! s%h から回収して水田のタンクに貯め、落水口の装置則と畦畔の越流で地表の s%h へ戻す(e 回復まで)。
  ! 水田のセルは VZ・貯留関数の区画セルと重ならないので順序は結果に影響しない。地下水の前。§127)
  call m_paddy_calc(pd, p, g, s)

  ! 湖水位の地下水頭強制(dam_gw 指定の湖沼のみ。gwflow と同周期で
  ! m_gwflow_calc_vert の直前に湖面セルの hg を規定し、交換量を湖の貯留と
  ! やり取りする。未指定なら実質 no-op。§22 第3弾)
  if (gw%enabled .and. gw%lat_enabled) then
    if (mod(it, gw%idt_gwflow) == 0) then
      call m_boundary_dam_gwforce(b, p, g, s, gw%dts)
    end if
  end if

  ! 地下水を計算(fn_gwflow 未指定なら no-op。流れ→水収支→地形の順)。
  ! 鉛直(セル内の浸透)→ 側方(近傍結合・湧出・層2・管路・揚水)の順
  call m_gwflow_calc_vert(gw, p, g, s, mt, it)
  ! 水質の雨の物質の投入と浸透の同伴(fn_wq 未指定なら no-op)。鉛直の段が記録した浸透量
  ! fxg を側方の段の前に消費する: 側方流が地下の濃度を出す貯留に、このステップにしみ込んだ
  ! 水とその物質の両方が入る。雨の物質は浸透より前に入れる(§30.13)
  call m_wq_infil(wq, p, g, s)
  call m_gwflow_calc_lat(gw, p, g, s, it)

  ! 淡塩2層を適用(fn_salt 未指定なら no-op。地表重力流・地下塩水 zone・
  ! 海側境界。合計 h/hg の確定後に塩水層厚を追随させる。§47)
  call m_saltwater_calc(sl, p, g, s, it)

  ! 水質過程を適用(fn_wq 未指定なら no-op。境界流入濃度の更新・
  ! 湧出還元・発生源投入・ダム捕捉。gwflow の側方の段が記録した湧出 fxs と
  ! 補充の浸透量 fxg を消費するため直後に置く。雨の物質の投入と鉛直の
  ! 浸透の同伴は m_wq_infil。§30)
  call m_wq_calc(wq, p, g, b, s, gw%cond, it)

  ! 蒸発散を適用(fn_evap 未指定なら no-op。樹冠→地表水→hrs→地下水の
  ! 優先順位減算とダム湛水面蒸発。浸透後の状態に作用させる。§27)
  call m_evap_calc(ev, p, g, b, s, ic, mt, it)

  ! 貯留関数法のタンクの蒸発散(fn_sfm と fn_evap の両方が有効なときのみ。evap が区画セルに
  ! 残した要求 s%sfe を区画ごとに集めてタンクから引く。遅れ時間の間の雨には作用しない。§106.7)
  call m_sfm_evap(sf, g, s)

  ! ステップ末尾パス: σ 有効時の u,v 正規化を最終確定 h で行う
  ! (gwflow・evap の後、geomorph・統計・出力の前。σ 無効・STG では
  ! no-op。§26)
  call m_swflow_post(sw, p, g, s)

  ! 導出濃度場の更新(確定 h に対する cqc。統計・出力より前。§30)
  call m_wq_derive(wq, p, g, s)

  ! 地形変化を計算(fn_geomorph 未指定なら no-op。s%z と s%e を更新し、
  ! 末尾で s%z のハロ交換まで済ませる)
  call m_geomorph_calc(gm, p, g, s, b, it)

  ! 木の流出と倒伏を判定(fn_vegloss 未指定なら no-op。geomorph の後 = 同一ステップの
  ! z 更新を見た侵食、driftwood の前 = 失われた木を同じステップで流木へ渡す。§208)
  call m_vegloss_calc(vl, p, g, s)

  ! 流木過程を適用(fn_driftwood 未指定なら no-op。発生・停止・再流動・
  ! ダム捕捉。geomorph の後 = 同一ステップの z 更新を見た侵食連行。
  ! セル局所のみでハロ交換なし。§50)
  call m_driftwood_calc(dw, p, g, s, b, it)

  ! 家屋破壊・瓦礫過程を適用(fn_bldgdebris 未指定なら no-op。破壊・停止・
  ! 再流動・ダム捕捉。driftwood の後 = 同一ステップの hd を荷重に見る。
  ! セル局所のみでハロ交換なし(空隙率帰還は B2)。§63)
  call m_bldgdebris_calc(bd, p, g, s, it)

  ! 漂流物の出発・座礁・到着を適用(fn_drifters 未指定なら no-op。移流と広がりは swflow_enc が
  ! ステップ内で済ませている。このステップの水深・流速・地盤が確定した後に判定する。§267)
  call m_drifters_calc(df, p, g, s, it)

  ! 溶岩流を計算(fn_lavaflow 未指定なら no-op。噴火口ソース →
  ! Bingham 拡散流動 →(温度モードは冷却)→ 固化。固化時は s%z の更新と
  ! e 回復・ハロ交換まで済ませる。z 更新プロセスの末尾 = geomorph・
  ! driftwood の後。温度モードは気温を meteo から読む。lava_plan.md)
  call m_lavaflow_calc(lv, p, g, s, mt, it)

  ! 河床が動くとき σ 断面の遷移深さ D を天端固定で更新する(§26。z を
  ! 更新するプロセスの後、統計・出力の前。σ 無効なら no-op。z が静的な
  ! 計算では呼ばない = ゼロ追加)
  if (gm%enabled .or. gl%enabled .or. lv%enabled .or. bm%enabled .or. allocated(extz)) then
    call m_swflow_sdep_update(sw, p, g, s)
  end if

  ! 統計情報を計算
  call m_state_calcstat(s, p, g)


  ! dt_disp 間隔で途中経過を画面に出力
  if (mod(it, p%idt_disp) == 0) then
    call m_state_printstate(p, s)
  end if

  ! 出力の判定(集約は output_matrix 内で行う。collective なので
  ! output の呼び出し自体を全ランクで同一に判定すること)
  do_file = (it >= p%ist_file .and. it <= p%iet_file .and. mod(it, p%idt_file) == 0)
  do_recd = (it >= p%ist_recd .and. it <= p%iet_recd .and. mod(it, p%idt_recd) == 0)

  ! dt_file 間隔で計算結果をファイルに出力(通し番号は s%ifn。
  ! save に記録され、restore 時は続き番号から再開する)
  if (do_file) then
    s%ifn = s%ifn + 1
    call output_state(ou, p, g, s, s%ifn)
    call m_vzflow_outprof(vz, p, s%ifn)   ! 柱の鉛直分布(f_vz_outprof=1 のときのみ。§87)
  end if

  ! dt_record 間隔でプローブとフラックスの値を出力
  if (do_recd) then
   call m_record_probe(r, p, s)
   call m_record_flux(r, p, s)
   call m_boundary_dam_record(b, p, s)
   call m_boundary_struct_record(b, p, s)
   call m_evap_record(ev, p, s)
   call m_wq_record(wq, p, g, s)
   call m_saltwater_record(sl, p, g, s)
   call m_vegloss_record(vl, g, s)
   call m_driftwood_record(dw, p, g, s)
   call m_bldgdebris_record(bd, p, g, s)
   call m_drifters_record(df, g, s)
   call m_vzflow_record(vz, s)
   call m_sfm_record(sf, s)
   call m_paddy_record(pd, p, g, s)
   call m_wavefield_record(wf, p, g, s)
  end if


  ! --- エラー判定(全ランクで同一の判定を行い、同時にループを抜ける) ---
  ! 注意: 判定は必ず全ランクで実行すること。ランク0だけが exit すると
  !       他ランクが回り続け、par_finalize で整合しなくなる。
  !       ierror は swflow_calc 直後に、cnmax は calcstat 内で全ランク
  !       集約済みなので、以下の判定は全ランクで同一になる。
  !       (ループ継続判定そのものは m_main_finished が行う)

  ! CFL条件のチェック
  if (p%f_check_cfl > 0 .and. s%cnmax > 1.) then
    call par_info("********************************************")
    call par_info("******** Courant number exceeds 1.0 ********")
    call par_info("********************************************")
    call m_state_printstate(p, s)
    ierror = ierror + 1
  end if

  ! オーバーフローを回避するためにチェック
  if (s%cnmax > 100.) then
    call par_info("**********************************************************************")
    call par_info("******** Unrealistic calculation (Courant number exceeds 100) ********")
    call par_info("**********************************************************************")
    ierror = ierror + 1
  end if

  ! サブルーチンからのエラーも含めてエラーがあれば時間ループを終了
  ! (m_main_finished が ierror > 0 を検出して止める)
  if (ierror > 0) then
    call m_state_printstate(p, s)
  end if

end subroutine


!----------------------------------------------------------------------
! 時間ループ後の最終出力(従来 run_main の末尾)
!----------------------------------------------------------------------
subroutine run_close(p, g, s, r, ou)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_record), intent(inout) :: r
  type(t_output), intent(inout) :: ou

  ! 最終状態を出力
  call output_state(ou, p, g, s, 9998)

  ! 統計量を出力
  call output_summary(ou, p, g, s, 9999)

  ! 最大流量の一覧を出力
  call m_record_summary(r, p)

  ! エラー処理は m_main_all 側で行う(dispose と par_finalize を通すため
  ! ここでは error stop しない)

end subroutine


!----------------------------------------------------------------------
! 計算結果保存ディレクトリを作成してパラメータファイルを保存する
!----------------------------------------------------------------------
subroutine init_resultdir(p)
  type(t_sysparam), intent(in) :: p
  integer :: itaken
  logical :: ex
  ! 設定ファイル一式を結果ディレクトリへ保存する(計算の再現記録)。
  ! t_sysparam に設定ファイルを追加したらここにも追加すること。
  ! "-"(fn_sysparam と同一)は読込前に正規化済みのため全て実在ファイル。
  call sysdep_mkdir(p%dir_result)                       ! 結果を保存するディレクトリを作成
  call remove_stopfile(p, stale=.true.)                 ! 前の計算への合図が残っていれば消す
  call sysdep_copy_to_dir(p%fn_sysparam, p%dir_result)  ! パラメータファイルを保存
  call sysdep_copy_to_dir(p%fn_geoinfo, p%dir_result)
  call sysdep_copy_to_dir(p%fn_initial, p%dir_result)
  call sysdep_copy_to_dir(p%fn_precip, p%dir_result)
  call sysdep_copy_to_dir(p%fn_tide, p%dir_result)
  call sysdep_copy_to_dir(p%fn_wave, p%dir_result)
  call sysdep_copy_to_dir(p%fn_boundary, p%dir_result)
  call sysdep_copy_to_dir(p%fn_structure, p%dir_result)
  call sysdep_copy_to_dir(p%fn_record, p%dir_result)
  call sysdep_copy_to_dir(p%fn_geomorph, p%dir_result)
  call sysdep_copy_to_dir(p%fn_gwflow, p%dir_result)
  call sysdep_copy_to_dir(p%fn_intercept, p%dir_result)
  call sysdep_copy_to_dir(p%fn_evap, p%dir_result)
  call sysdep_copy_to_dir(p%fn_meteo, p%dir_result)
  call sysdep_copy_to_dir(p%fn_wq, p%dir_result)
  call sysdep_copy_to_dir(p%fn_driftwood, p%dir_result)
  call sysdep_copy_to_dir(p%fn_vegloss, p%dir_result)
  call sysdep_copy_to_dir(p%fn_bldgdebris, p%dir_result)
  call sysdep_copy_to_dir(p%fn_drifters, p%dir_result)
  call sysdep_copy_to_dir(p%fn_vz, p%dir_result)
  call sysdep_copy_to_dir(p%fn_sfm, p%dir_result)
  call sysdep_copy_to_dir(p%fn_paddy, p%dir_result)
  call sysdep_copy_to_dir(p%fn_snow, p%dir_result)
  call sysdep_copy_to_dir(p%fn_glacier, p%dir_result)
  call sysdep_copy_to_dir(p%fn_lavaflow, p%dir_result)
  call sysdep_copy_to_dir(p%fn_bedmotion, p%dir_result)
  call sysdep_copy_to_dir(p%fn_salt, p%dir_result)
  call sysdep_copy_to_dir(p%fn_channel, p%dir_result)
  call sysdep_copy_to_dir(p%fn_enc, p%dir_result)
  call sysdep_copy_to_dir(p%fn_nest, p%dir_result)

  ! 合図のファイルの名前がふさがっていると、1 ステップ目で切り上げてしまうので、始める前に止める(写した設定ファイルか
  ! fn_log の名前が stop.txt のとき、中身のある stop.txt が残っているとき。§279)
  itaken = 0
  if (is_root) then
    inquire(file=stopfile(p), exist=ex)
    if (ex .or. p%fn_log == fn_stop) itaken = 1
  end if
  call par_allreduce_maxi(itaken)
  if (itaken > 0) &
    call par_stop("main: the name "//stopfile(p)//" is taken, but a file of this name ends the run; "// &
                  "delete the file, or rename the input file or the log (fn_log) called "//fn_stop)
end subroutine


!----------------------------------------------------------------------
! コマンドライン引数から設定ファイル名を取得する
!----------------------------------------------------------------------
subroutine get_fn_param(fn_param)
  character(len=*) :: fn_param

  ! コマンドライン引数の文字列を保存する構造体の宣言
  !  可変長文字列の配列が直接作れないため構造体の配列を利用
  type :: t_arguments
    character(:), allocatable :: v           ! 無指定文字長（可変長）文字列変数vを要素に持つ
  end type

  ! コマンドライン引数の数と文字列
  integer :: argc
  type(t_arguments), allocatable :: arg(:)


  !--- コマンドライン引数取得の準備 ---
  argc = command_argument_count()            ! 引数の数を取得
  allocate(arg(0:argc))                      ! 構造体のメモリを確保

  !--- コマンドライン引数を取得 ---
  get_arguments: block
    integer :: i, l
    do i = 0, argc
      call get_command_argument(number=i, length=l)         ! i番目の引数の長さを取得
      allocate(character(l) :: arg(i)%v)                    ! 構造体中の文字列用メモリを確保
      call get_command_argument(number=i, value=arg(i)%v)   ! 引数の文字列を取得
    end do
  end block get_arguments

  if (argc >= 1) then
    fn_param = arg(1)%v
  else
    call par_stop("usage: "//arg(0)%v//" parameterfile")
  end if
end subroutine


end module
