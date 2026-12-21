module m_gwflow_greenampt
  ! ========= 鉛直浸透モデル: Green-Ampt(ピストン近似) =========
  ! 谷(Tani)型の鉛直浸透支配機構の中核(handoff_gwflow_tani.md §3.1)。
  ! 土層厚 s%sd(i,j)(動的共有状態。初期値は入力係数 g%sd)と比湧水量
  ! g%sy0(= 有効間隙率 n_e。同 §6.1 の統一)
  ! からセルごとの貯留容量 cap = sd * sy0 を決め、Green-Ampt 浸透能
  !   f_v = K_sv * (1 + psi_f * n_e / F)     (F: 累積浸透深)
  ! で表面水を地下貯留 s%hg へ移す。水平流なし・鉛直交換のみ。
  ! s%hg = cap に達したセルは飽和(土層厚ぶん湛水)し、以後の浸透は
  ! 止まる(超過分は表面水 s%h に残り m_swflow が扱う)。
  ! 実装契約(反対称適用・水位回復・owner-compute・柱状換算・リスタート)
  ! は m_gwflow_bucket ヘッダの5箇条に従う。
  !
  ! 【K_sv・ψf の面的分布(2026-08-18。§16)】
  !   透水性舗装・浸透施設・土地利用別の浸透能を表すため、K_sv と ψf は
  !   マップ入力(fn_gw_ksv / fn_gw_psif。rank0 読み+scatter の方式2)に
  !   対応する。カーネルは g%sd と同じ流儀で**常に帯配列を参照**し、
  !   分布/一様の分岐を持たない(一様指定ならスカラー値で充填 =
  !   スカラー時代とビット一致)。マップの K_sv は 0 を許す
  !   (K_sv = 0 のセルは不浸透 = 完全舗装。除算保護のため浸透計算を
  !   スキップする)。一様スカラー指定は従来どおり > 0 を要求する。
  !
  ! 【F := s%hg の閉包(重要)】
  !   鉛直のみの構成では、累積浸透深 F は柱状換算の地下貯留 s%hg と
  !   恒等なので、F のモデル私有配列は持たず s%hg をそのまま使う
  !   (リスタートも m_state の hg 保存で自動的に整合。契約5の私有保存は
  !   不要)。側方流動(f_gwlateral=1)併用時は s%hg が側方でも変化する
  !   ため F は「累積浸透深」ではなく「現在の貯留量」になるが、これは
  !   意図的な閉包として採用する(2026-08-05 決定): 吸引項が現在の
  !   水分状態に依存する Green-Ampt 変種に相当し、側方排水で乾いた
  !   セルの浸透能が回復する(累積 F を保持する古典形はイベント間の
  !   再配分・乾燥を表現できず、むしろ非物理的)。私有状態が不要になる
  !   ため save/restore も s%hg だけで閉じる。厳密な累積 F が必要に
  !   なったら私有状態への昇格と契約5の保存を検討する。
  !
  ! 【F→0 の特異性】
  !   f_v は F→0 で発散する。F_eff = max(F, K_sv*dts) で正則化し、
  !   初回ステップの浸透量を ~ K_sv*dts + psi_f*n_e に抑える
  !   (ソープティビティ律速の古典的近似)。
  !
  ! 【河床交換能の漏水係数形(f_gwbed=2。§157)】
  !   河道セル(s%kbleak >= 0)では Green-Ampt の式を使わない。地下水面の
  !   河床からの深さ (cap − hg)/Δθ が M = K_b/λ 以下なら、浸透能で制限せず
  !   地表水で満たす(つながった河川。交換の抵抗は層1の側方の直列抵抗が担い、
  !   失水側で河床の抵抗が二重に効かない)。深ければ MODFLOW RIV の切り離された
  !   河川の式 K_b + λ·h で浸透させる。上限形(f_gwbed=1)は K_sv を k_bed で
  !   置き換えるだけ(§16.5)。
  ! ==============================================================
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state, sect_cell, sect_dvh, wfr_of, gw_room_h
  use m_fileio, only : fileio_read_matrix
  use m_parallel, only : par_info, par_stop, dcp, is_root, par_scatter_cell, par_allreduce_max
  use m_util, only : param_default
  implicit none
  private
  public :: gwflow_greenampt_init
  public :: gwflow_greenampt_calc
  public :: gwflow_greenampt_dispose
  public :: t_greenampt

  ! モデル私有の設定(実体は切替器 m_gwflow の t_gwflow が持ち、各手続きが引数で受ける(nesting_plan.md §3.2 A 群)。成分は本モジュール私有)
  type t_greenampt
    private
    real, allocatable :: ksv(:,:)    ! 鉛直飽和透水係数 (m/s。帯+ハロ。
                                     !   一様指定ならスカラー値で充填)
    real, allocatable :: psif(:,:)   ! 湿潤前線の毛管圧力水頭 (m。同上)
    real :: dtheta = 0.0             ! 水分不足量 Δθ(= g%sy0。init で転記)
    logical :: initialized = .false.
  end type

contains


!----------------------------------------------------------------------
! Green-Ampt モデルの初期化(固有グループ &list_gwflow_greenampt を
! 自分で読む)。g%sd は m_gwflow_init が m_geoinfo_require_sd で確保済み
!----------------------------------------------------------------------
subroutine gwflow_greenampt_init(ga, p, g, s)
  type(t_greenampt), intent(inout) :: ga
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: un, ios, i, j
  real :: gw_ksv_mmh, gw_psif
  real :: nseal(1)
  character(len=1024) :: fn_gw_ksv, fn_gw_psif
  namelist /list_gwflow_greenampt/ gw_ksv_mmh, gw_psif, fn_gw_ksv, fn_gw_psif

  if (s%initialized) continue  ! 引数未使用の警告を抑制

  gw_ksv_mmh = 0.0
  gw_psif = 0.0
  fn_gw_ksv = ""
  fn_gw_psif = ""

  call par_info("reading list_gwflow_greenampt in " // trim(p%fn_gwflow))
  open(newunit=un, file=trim(p%fn_gwflow), status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("list_gwflow_greenampt: cannot open " // trim(p%fn_gwflow))
  read(un, nml=list_gwflow_greenampt, iostat=ios)
  if (ios /= 0) call par_stop("list_gwflow_greenampt: cannot read namelist")
  close(un)

  ! 一様スカラーは未指定(0)なら既定を採用し(developer.md §64)、
  ! 明示値は従来どおり > 0 を要求(マップ指定時は 0 = 不浸透を
  ! 許すため、マップ側の検査は read_map_scatter の非負検査のみ)。
  ! gw_psif の 0 は「一定浸透能に退化」の明示なので既定を置かない
  if (len_trim(fn_gw_ksv) == 0) then
    gw_ksv_mmh = param_default("gwflow", "gw_ksv_mmh", gw_ksv_mmh, 10.0, " mm/h")
    if (gw_ksv_mmh <= 0.0) then
      call par_stop("list_gwflow_greenampt: gw_ksv_mmh must be > 0 (or give fn_gw_ksv)")
    end if
  end if
  if (gw_psif < 0.0) call par_stop("list_gwflow_greenampt: gw_psif must be >= 0")
  if (g%sy0 <= 0.0 .or. g%sy0 > 1.0) then
    call par_stop("list_geoinfo: sy0 must be in (0,1] for gwflow greenampt")
  end if
  ! 遅延確保口の呼び忘れ(m_gwflow_init の needs_sd)をここで検出する
  if (.not. allocated(g%sd)) call par_stop("gwflow_greenampt: g%sd (soil depth) is not allocated")

  ! 係数の帯配列(ヘッダ【K_sv・ψf の面的分布】。一様なら充填、
  ! マップなら rank0 読み+scatter で上書き)
  allocate(ga%ksv(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = gw_ksv_mmh / 1000.0 / 3600.0)
  allocate(ga%psif(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = gw_psif)
  if (len_trim(fn_gw_ksv) > 0) then
    call read_map_scatter(p, g, fn_gw_ksv, ga%ksv, "gw_ksv")
    ga%ksv(:,:) = ga%ksv(:,:) / 1000.0 / 3600.0   ! mm/h -> m/s
  end if
  if (len_trim(fn_gw_psif) > 0) then
    call read_map_scatter(p, g, fn_gw_psif, ga%psif, "gw_psif")
  end if

  ! 側方流の満ちたセルの補充(§178): 鉛直が Green-Ampt なら、層1の側方流が満ちていた湛水の
  ! セルの欠けを同じステップで湛水から補う。K_sv = 0(マップで指定した不浸透)のセルは補わない
  ! ので、マップに 0 があるときだけ印の配列を確保する(確保の判定は全ランクで同じ)
  s%gw_refill = .true.
  nseal(1) = 0.0
  do j = dcp%js, dcp%je
    do i = dcp%ish, dcp%ieh
      if (g%x(i,j) > 0 .and. ga%ksv(i,j) <= 0.0) nseal(1) = 1.0
    end do
  end do
  call par_allreduce_max(nseal)
  if (nseal(1) > 0.0) then
    if (allocated(s%gwseal)) deallocate(s%gwseal)
    allocate(s%gwseal(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = .false.)
    s%gwseal(:,:) = ga%ksv(:,:) <= 0.0
  end if

  ga%dtheta = g%sy0
  ga%initialized = .true.
end subroutine


!----------------------------------------------------------------------
! rank0 が全域マップを読み par_scatter_cell で帯+ハロへ配布する(方式2)。
! 負値はデータ不良として停止(判定は全ランク同一 = 配布後の帯で検査)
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
        write(msg,'(a,2i7,es12.4)') "gwflow_greenampt: negative " // label // " at", &
                                    i, j, a(i,j)
        call par_stop(trim(msg))
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! Green-Ampt モデルの計算(1回の呼び出しで実効時間刻み dts ぶんの
! 鉛直交換)
!----------------------------------------------------------------------
subroutine gwflow_greenampt_calc(ga, p, g, s, it, dts)
  type(t_greenampt), intent(in) :: ga
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer, intent(in) :: it
  real, intent(in) :: dts
  integer :: i, j
  real :: kv, cap, fv, fx, hb, lk, fr
  logical :: leak_cell

  if (it < 0) continue  ! 引数未使用の警告を抑制(独自周期を持つモデル用に供給)
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  !$omp parallel do schedule(static) private(i, j, kv, cap, fv, fx, hb, lk, fr, leak_cell) &
  !$omp   default(none) shared(dcp, g, s, ga, dts)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      ! 漏水係数形(f_gwbed=2。§157)の河道セル(s%kbleak >= 0。非河道セルは負の番兵)
      leak_cell = .false.
      if (allocated(s%kbleak)) leak_cell = (s%kbleak(i,j) >= 0.0)
      if (leak_cell) then
        ! 河道セルの鉛直交換を Green-Ampt の式に代えて決める。地下水面が河床から
        ! M = K_b/λ 以内((cap − hg)/Δθ <= M)なら河川と地下水がつながっているとみなし、
        ! 浸透能で制限せずに地表水で満たす(交換の抵抗は側方の直列抵抗が担う)。それより
        ! 深ければ切り離された河川で、MODFLOW RIV の式 K_b + λ·h(= λ(h + M))で浸透させる。
        ! 凍土の低減係数は浸透の速さに掛ける(つながった河川では 0 のときだけ止める)
        lk = s%kbleak(i,j)
        if (lk <= 0.0) cycle                ! λ = 0(= K_b = 0)は不透
        fr = 1.0
        if (allocated(s%frofac)) fr = s%frofac(i,j)
        if (fr <= 0.0) cycle
        cap = s%sd(i,j) * ga%dtheta
        if ((cap - s%hg(i,j)) * lk <= s%kbed(i,j) * ga%dtheta) then
          fx = min(s%h(i,j), gw_room_h(s, i, j, cap - s%hg(i,j)))
        else
          fx = min((s%kbed(i,j) + lk * s%h(i,j)) * fr * dts, s%h(i,j), gw_room_h(s, i, j, cap - s%hg(i,j)))
        end if
      else
        ! 実効透水係数: 凍土有効時は低減係数を乗じる(§16.4。
        ! 無効時は kv = ksv でスカラー時代とビット一致)
        kv = ga%ksv(i,j)
        ! 河床交換能(§16.5): 河道セルは K_sv を k_bed で置き換える
        ! (非河道セルは負の番兵 = 置き換えなし。無効時は配列未確保でビット一致)
        if (allocated(s%kbed)) then
          if (s%kbed(i,j) >= 0.0) kv = s%kbed(i,j)
        end if
        if (allocated(s%frofac)) kv = kv * s%frofac(i,j)
        ! kv = 0(マップ指定の不浸透セル・完全凍結)は浸透なし
        ! (正則化 F_eff の除算保護を兼ねる)
        if (kv <= 0.0) cycle
        ! 貯留容量(土層厚×水分不足量)。F ≡ s%hg(ヘッダ参照)
        cap = s%sd(i,j) * ga%dtheta
        ! Green-Ampt 浸透能(F_eff = max(F, kv*dts) で F→0 を正則化)
        fv = kv * (1.0 + ga%psif(i,j) * ga%dtheta &
                         / max(s%hg(i,j), kv * dts))
        ! 浸透フラックス: 浸透能・表面水量・残容量の最小。残容量は、地下の増分(fx に下の
        ! 係数を掛けた量)がちょうど cap − hg になる地表の水深で比べる(河道幅・家屋の空隙率の
        ! セル。地表の水深のまま比べると満杯に戻れない。§178.6)
        fx = min(fv * dts, s%h(i,j), gw_room_h(s, i, j, cap - s%hg(i,j)))
      end if
      fx = max(fx, 0.0)
      ! 反対称適用(契約1)と水位の回復(契約2)
      hb = s%h(i,j)
      s%h(i,j) = s%h(i,j) - fx
      ! 断面形 σ のセルは、水位を fx 下げて実際に減った体積(矩形換算水深の差)を
      ! 地下へ渡し、記録もその体積で積む(§26.2)。浸透の量そのもの(水位の低下
      ! = 濡れた幅での浸透)は変えない
      if (sect_cell(s, i, j)) fx = sect_dvh(s, i, j, hb, s%h(i,j))
      ! 地下側は実効平面積率で体積整合させる(§26。河道幅の有効セルのみ
      ! af/gv < 1。無効時は af=gv で係数 1.0 =従来とビット一致)。地下の貯留はセルの
      ! 面積あたりなので、家屋の空隙率(fn_gv)のセルは減った地表の体積をセルの面積で
      ! 割る(af。σ のセルは wfrac·gv 倍。§148.7)
      if (s%gv_gw) then
        if (sect_cell(s, i, j)) then
          s%hg(i,j) = s%hg(i,j) + fx * wfr_of(s, i, j) * s%gv(i,j)
        else
          s%hg(i,j) = s%hg(i,j) + fx * s%af(i,j)
        end if
      else if (sect_cell(s, i, j)) then
        s%hg(i,j) = s%hg(i,j) + fx * wfr_of(s, i, j)
      else
        s%hg(i,j) = s%hg(i,j) + fx * (s%af(i,j) / s%gv(i,j))
      end if
      ! 浸透フラックスの記録(水質の濃度同伴用。m_wq が読んでゼロ戻し。§30)
      if (allocated(s%fxg)) s%fxg(i,j) = s%fxg(i,j) + fx
      ! 溶食(geomorph f_dissol)用の涵養量の積算(同じ契約。§86)
      if (allocated(s%fxd)) s%fxd(i,j) = s%fxd(i,j) + fx
      ! 淡塩2層の配分用の記録(m_saltwater が読んでゼロ戻し。§47.5)
      if (allocated(s%fxsli)) s%fxsli(i,j) = s%fxsli(i,j) + fx
      s%e(i,j) = s%z(i,j) + s%h(i,j)
    end do
  end do
  !$omp end parallel do

  ! 鉛直交換のみのためハロ交換は不要(契約3)

end subroutine


!----------------------------------------------------------------------
! Green-Ampt モデルの破棄(現段階は F ≡ s%hg のため私有保存なし。
! 契約5とヘッダの昇格条件を参照)
!----------------------------------------------------------------------
subroutine gwflow_greenampt_dispose(ga, p)
  type(t_greenampt), intent(inout) :: ga
  type(t_sysparam), intent(in) :: p
  if (p%initialized) continue  ! 引数未使用の警告を抑制
  if (allocated(ga%ksv)) deallocate(ga%ksv)
  if (allocated(ga%psif)) deallocate(ga%psif)
  ga%initialized = .false.
end subroutine

end module
