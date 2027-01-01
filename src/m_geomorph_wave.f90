!======================================================================
! m_geomorph の submodule: 波浪による沿岸漂砂(f_wave_long。fn_wave)
!   設計は docs/wave_plan.md 案 A、決定は developer.md §84.15。
!   沖の波(有義波高 H0・周期 T・進行方向 φ0。固定値または時系列)を与件とし、
!   砕波帯のセル(湿潤で h <= h_b/γ)で局所の汀線方位を平滑化した水深の勾配から
!   取り、沖波で書いた CERC 式(Ashton & Murray 2006 式 (2))
!     Q_s = K2 H0^{12/5} T^{1/5} cos^{6/5}(α) sin(α)   [m3/s かさ]
!   (α = 波の進行方向と岸向き法線のなす角)を単位岸沖幅の流束 q = Q_s/W_b
!   (W_b = max(h_b/S, Δx)。S = 局所の海底勾配)に直し、岸平行の流束ベクトル
!   q⃗ = q t̂ を両セル平均で 8 方向のエッジへ射影して掃流砂と同じエッジ流束
!   (gm%wrk%q → apply_edge_flux: 供給量制限・保存則)に乗せる。掃流砂の 1 エッジ・
!   1 更新の変動の上限 fluv_dzmax は掛けない(§177.4)。wave_lsm > 0 では、平滑化の
!   長さより小さい凹凸を均す局所勾配項 |q| β ∇(h − h_s) を加える(§84.15・§264)。
!   波は解かない: 伝播・屈折・砕波は「岸平行等深線」の仮定で沖波の式に内包。
!
!   露出度(遮蔽の簡易扱い): 砕波帯より深い湿潤セル(h > h_b/γ)を源とし、波の
!   風上(進行方向の逆)の 8 近傍から Jacobi 更新で 1 更新 1 セルずつ伝える
!   (乾いたセルで途切れる)。デルタの陰・入り江・河道の内部に波が入らない。
!   Jacobi(前回値から更新 + ハロ交換)なので掃引順に依らずランク数不変。
!   回折は扱わない。1 更新に 1 セルしか進まないので、波の向きが変わった後は、砕波帯の
!   幅(セル数)ほどの更新の間、前の向きの露出度が残る。
!
!   保存・復元: 露出度 ex は前の更新の値から決まる状態なので、私有ファイル
!   geomorph_wave.dat に保存し、再開で続きの値にする(契約5。§84.27)。ほかの場(hs・hm・
!   qx・qy)は更新のたびに与件と地形から作り直すので保存しない。露出度のない保存(波なしの
!   助走、この機能より前の版)からは、知らせて、新しい計算と同じ 0 から始める。
!
!   規則(掃流砂 §84.2 と同じ): 供給側が乾いていれば運ばない(R1)、受け手の
!   地盤が供給側の水面以上なら運ばない(R2 = 土砂は水面より上へ登らない。
!   乾いた浜の後退は安息角崩落が担う)、堤防エッジは遮断、河道幅の係数は水と同じ。
!   定着の τ*c は効かせない(砕波帯は常時湿潤で a = 0)。
!
!   河口の規則(wave_vmax ≥ 0 で有効): 流速 |V| > wave_vmax のセルは波の源にも砕波帯にも
!   しない(露出度は 0 = 陰)。河川の流下水深が h_b を超える河道が源になって波が河道を
!   遡り、河道内の砂州に沿岸漂砂が働いて発散するのを防ぐ。しきい値は河川の流下流速と
!   汀線帯の流速の間(利用者が直接与える。§84.15)。自セルの vv だけ読む = ハロ不要。
!
!   時計(wave_clock): 時系列の時刻は 1 = 地形時間(s%t × morfac。波候。既定)、
!   0 = 水理時間(嵐の継続時間を水理時間で与える)。流束は dts(地形時間)で適用。
!
!   MPI: 平滑化・流束ベクトル・露出度は自帯 js..je で計算してハロ交換(3+1 回)、
!   エッジ流束は calc_repose と同じ 2 ループ(書き手一意、je+1 行の冗長計算)。
!   時間ループの中は、ハロ交換だけで collective はない。
!   近傍参照の範囲: 平滑化は h を ±wave_smooth(≤ ハロ幅 2)読むので呼び出し側が
!   h のハロを最新化する(ステップ頭の交換は ±1 行しか現ステップの値でない)。
!   全域の端は別問題: g%x の余白は 1 行、sw・h は余白なし(jsh = max(1, ·))なので、
!   核・風上参照・中央差分の 3 箇所は 1..nx, 1..ny を明示的に判定する(§84.15。
!   範囲外読みは未定義値 = 逐次と MPI で不一致になった実バグ)。
!   無効時は配列未確保・呼び出しなし(ゼロコスト)。
!======================================================================
submodule(m_geomorph) m_geomorph_wave
  use m_parallel, only : par_info, par_warn, par_stop, dcp, par_halo_cell, is_root, par_allreduce_maxi
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  use m_swflow_enc, only : chn, gv_edge   ! gv_edge: 家屋の空隙率の辺の通過率(§148.4)
  use m_swflow_enc, only : swall_edge   ! 海岸堤防のエッジ(§207)
  use m_swflow_enc, only : breach_share   ! 全壊した破堤口として開いている割合(§226)
  use m_util, only : rtoa, itoa
  implicit none
  real, parameter :: deg = acos(-1.0) / 180.0

contains

!----------------------------------------------------------------------
module subroutine init_wave(gm, p, g, list)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_wave), intent(in) :: list
  integer :: k, n

  if (g%initialized) continue  ! 引数未使用の警告を抑制
  ! --- 与件(固定値または時系列)---
  n = 0
  do k = 1, ubound(list%wave_val, 2)
    if (list%wave_val(1,k) < 0.0) exit        ! 時刻列の番兵(-9999)で終端
    n = k
  end do
  if (n > 0) then
    allocate(gm%wav%val(1:4, 1:n))
    gm%wav%val(1, 1:n) = list%wave_val(1, 1:n) * 60.0    ! 分 → 秒
    gm%wav%val(2:4, 1:n) = list%wave_val(2:4, 1:n)
    do k = 1, n
      if (gm%wav%val(2,k) < 0.0) call par_stop("list_wave: wave_val H0 must be >= 0")
      if (gm%wav%val(2,k) > 0.0 .and. gm%wav%val(3,k) <= 0.0) then
        call par_stop("list_wave: wave_val T must be > 0 when H0 > 0")
      end if
      if (k > 1) then
        if (gm%wav%val(1,k) < gm%wav%val(1,k-1)) call par_stop("list_wave: wave_val times must be non-decreasing")
      end if
    end do
    call par_info("geomorph: wave series with " // itoa(n) // " entries")
  else
    if (list%wave_h0 <= 0.0) call par_stop("list_wave: wave_h0 must be > 0 (or give a wave_val series)")
    if (list%wave_t <= 0.0) call par_stop("list_wave: wave_t must be > 0")
    gm%wav%h0 = list%wave_h0
    gm%wav%tp = list%wave_t
    gm%wav%dir = list%wave_dir
  end if
  if (list%f_wave_shadow < 0 .or. list%f_wave_shadow > 1) call par_stop("list_wave: f_wave_shadow must be 0 or 1")
  gm%wav%shadow = list%f_wave_shadow
  if (gm%wav%shadow > 0) call par_info("geomorph: wave partial shadowing by submerged bars on (exposure = transmitted height ratio)")
  if (list%wave_clock < 0 .or. list%wave_clock > 1) call par_stop("list_wave: wave_clock must be 0 or 1")
  gm%wav%clock = list%wave_clock
  if (list%wave_k2 <= 0.0) call par_stop("list_wave: wave_k2 must be > 0")
  gm%wav%k2 = list%wave_k2
  if (list%wave_gamma <= 0.0 .or. list%wave_gamma > 1.0) call par_stop("list_wave: wave_gamma must be in (0,1]")
  gm%wav%gamma = list%wave_gamma
  if (list%wave_smooth < 1 .or. list%wave_smooth > 2) then
    call par_stop("list_wave: wave_smooth must be 1 or 2 (inside the halo width)")
  end if
  gm%wav%smooth = list%wave_smooth
  if (list%wave_smin <= 0.0) call par_stop("list_wave: wave_smin must be > 0")
  gm%wav%smin = list%wave_smin
  if (list%wave_lsm < 0.0) call par_stop("list_wave: wave_lsm must be >= 0 (0 = cell-radius kernel wave_smooth)")
  gm%wav%lsm = list%wave_lsm
  if (gm%wav%lsm > 0.0) then                              ! 多パス核(§84.16 wet_lw と同じ導出)
    gm%wav%nsm = max(1, nint(4.0 * (gm%wav%lsm / min(g%dx, g%dy))**2))
    gm%wav%wsx = min(0.125, gm%wav%lsm**2 / (2.0 * gm%wav%nsm * g%dx**2))
    gm%wav%wsy = min(0.125, gm%wav%lsm**2 / (2.0 * gm%wav%nsm * g%dy**2))
    call par_info("geomorph: wave shoreline smoothing length wave_lsm = " // rtoa(gm%wav%lsm) &
                  // " m (" // itoa(gm%wav%nsm) // " smoothing passes)")
  end if
  if (list%wave_bslp < 0.0) call par_stop("list_wave: wave_bslp must be >= 0")
  gm%wav%bslp = list%wave_bslp
  gm%wav%vmax = list%wave_vmax                            ! 負 = 無効(比較しない)
  if (gm%wav%vmax >= 0.0) then
    call par_info("geomorph: wave river-mouth rule on (cells with |V| > " // rtoa(gm%wav%vmax) &
                  // " m/s are neither a wave source nor surf zone)")
  end if

  ! --- 作業配列(有効時のみ確保 = 無効時ゼロコスト)---
  allocate(gm%wav%hs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(gm%wav%qx(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(gm%wav%qy(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(gm%wav%ex(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(gm%wav%ex2(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
  if (gm%wav%nsm > 0) then
    allocate(gm%wav%hs2(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
    allocate(gm%wav%hm(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(gm%wav%hm2(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
  end if

  if (allocated(gm%wav%val)) then
    call par_info("geomorph: wave-driven longshore transport on (K2 = " // rtoa(gm%wav%k2) &
                  // ", gamma = " // rtoa(gm%wav%gamma) // ", clock = " // itoa(gm%wav%clock) // ")")
  else
    call par_info("geomorph: wave-driven longshore transport on (H0 = " // rtoa(gm%wav%h0) &
                  // " m, T = " // rtoa(gm%wav%tp) // " s, dir = " // rtoa(gm%wav%dir) &
                  // " deg, K2 = " // rtoa(gm%wav%k2) // ", gamma = " // rtoa(gm%wav%gamma) // ")")
  end if

  if (p%f_state_restore > 0) call restore_wave(gm, p)     ! 露出度は保存した値から続ける(§84.27)
end subroutine


!----------------------------------------------------------------------
! 時系列の現在値(線形補間。範囲外は端値)
!----------------------------------------------------------------------
subroutine eval_series(gm, tw)
  type(t_geomorph), intent(inout) :: gm
  real, intent(in) :: tw
  integer :: n, k
  real :: f
  n = ubound(gm%wav%val, 2)
  if (tw <= gm%wav%val(1,1)) then
    gm%wav%h0 = gm%wav%val(2,1); gm%wav%tp = gm%wav%val(3,1); gm%wav%dir = gm%wav%val(4,1)
    return
  end if
  if (tw >= gm%wav%val(1,n)) then
    gm%wav%h0 = gm%wav%val(2,n); gm%wav%tp = gm%wav%val(3,n); gm%wav%dir = gm%wav%val(4,n)
    return
  end if
  do k = 2, n
    if (tw < gm%wav%val(1,k)) then
      f = (tw - gm%wav%val(1,k-1)) / max(gm%wav%val(1,k) - gm%wav%val(1,k-1), tiny(1.0))
      gm%wav%h0 = gm%wav%val(2,k-1) + f * (gm%wav%val(2,k) - gm%wav%val(2,k-1))
      gm%wav%tp = gm%wav%val(3,k-1) + f * (gm%wav%val(3,k) - gm%wav%val(3,k-1))
      gm%wav%dir = gm%wav%val(4,k-1) + f * (gm%wav%val(4,k) - gm%wav%val(4,k-1))
      return
    end if
  end do
end subroutine


!----------------------------------------------------------------------
! 沿岸漂砂のエッジ流束(calc_fluvial の後、calc_repose の前。z・sd・h のハロは
! 呼び出し側が最新化済み)
!----------------------------------------------------------------------
module subroutine calc_wave_longshore(gm, p, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt, a, b, r, ui, uj, nact, im, ip, jm, jp, n
  real :: tw, hb, hbd, dx, dy, dxv, dyv, wsum, sig2, w, hh, vmax
  real :: wsx, wsy, w0, hc, he, hw, hn, hsv, bslp, ax, ay, fsh
  integer :: is, js
  logical :: useb, useshd
  logical :: usev
  real :: gx, gy, sl, nx, ny, tx, ty, cosa, sina, qs, wb, q
  real :: qe, gq, vlong
  real :: wbr                     ! 堤防エッジのうち、全壊した破堤口として開いている割合(§226。堤防エッジでなければ 1)
  logical :: okc, okbank

  ! --- 与件の現在値 ---
  if (allocated(gm%wav%val)) then
    tw = s%t
    if (gm%wav%clock == 1) tw = s%t * gm%morfac
    call eval_series(gm, tw)
  end if
  if (gm%wav%h0 <= 0.0 .or. gm%wav%tp <= 0.0) return     ! 凪: 何もしない
  ! 砕波波高(Komar & Gaughan 1972)と砕波水深
  hb = 0.39 * p%gg**0.2 * (gm%wav%tp * gm%wav%h0**2)**0.4
  hbd = hb / gm%wav%gamma
  gm%wav%hbd = hbd
  vmax = gm%wav%vmax
  usev = (vmax >= 0.0)                                   ! 河口の規則(wave_vmax。自セルの vv のみ参照)
  bslp = gm%wav%bslp
  useshd = (gm%wav%shadow > 0)                           ! 水没砂州の部分遮蔽(段 3 (b))
  useb = (gm%wav%nsm > 0 .and. bslp > 0.0)               ! 局所勾配項(多パス核のときのみ)
  ! 進行方向の単位ベクトル(格子の i, j 成分。j は南向き正なので y 成分は −sin)
  dxv = cos(gm%wav%dir * deg)
  dyv = -sin(gm%wav%dir * deg)
  gm%wav%dvec(1) = dxv
  gm%wav%dvec(2) = dyv
  dx = g%dx
  dy = g%dy


  ! --- 平滑化した水深(乾いたセル・域外・海域マスクは深さ 0 = 陸)---
  if (gm%wav%nsm > 0) then
    ! 多パスの 5 点核(§84.16 wet_lw と同じ。σ = wave_lsm)を正規化畳み込みで掛ける:
    ! 湿潤セルの水深 h·m とマスク m(湿潤 1、乾燥・域外・海域 0)を同じ核で平滑化し、
    ! h_s = Σ(h m)/Σm とする。乾いた浜を「水深 0 の陸」として混ぜない = 汀線近くでも
    ! 勾配の大きさが海浜勾配のままで、向きは湿潤側の等深線に従う(§84.15 段 3 (a))。
    ! 場は帯で作り各パスの後にハロ交換(パス数は namelist 由来で全ランク同一 =
    ! collective 安全)。全域の端は自セル値で鏡像
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, gm, g, s, p)
    do j = dcp%js, dcp%je
      gm%wav%hs(:, j) = 0.0
      gm%wav%hm(:, j) = 0.0
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        if (s%h(i,j) <= p%dd) cycle
        gm%wav%hs(i,j) = s%h(i,j)
        gm%wav%hm(i,j) = 1.0
      end do
    end do
    !$omp end parallel do
    call par_halo_cell(gm%wav%hs)
    call par_halo_cell(gm%wav%hm)
    wsx = gm%wav%wsx
    wsy = gm%wav%wsy
    w0 = 1.0 - 2.0 * (wsx + wsy)
    do n = 1, gm%wav%nsm
      !$omp parallel do schedule(static) private(i, j, hc, he, hw, hn, hsv) &
      !$omp   default(none) shared(dcp, gm, g, w0, wsx, wsy)
      do j = dcp%js, dcp%je
        gm%wav%hs2(:, j) = gm%wav%hs(:, j)
        gm%wav%hm2(:, j) = gm%wav%hm(:, j)
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0) cycle
          hc = gm%wav%hs(i,j)
          he = hc; hw = hc; hn = hc; hsv = hc
          if (i < g%nx) he = gm%wav%hs(i+1,j)
          if (i > 1) hw = gm%wav%hs(i-1,j)
          if (j < g%ny) hn = gm%wav%hs(i,j+1)
          if (j > 1) hsv = gm%wav%hs(i,j-1)
          gm%wav%hs2(i,j) = w0 * hc + wsx * (he + hw) + wsy * (hn + hsv)
          hc = gm%wav%hm(i,j)
          he = hc; hw = hc; hn = hc; hsv = hc
          if (i < g%nx) he = gm%wav%hm(i+1,j)
          if (i > 1) hw = gm%wav%hm(i-1,j)
          if (j < g%ny) hn = gm%wav%hm(i,j+1)
          if (j > 1) hsv = gm%wav%hm(i,j-1)
          gm%wav%hm2(i,j) = w0 * hc + wsx * (he + hw) + wsy * (hn + hsv)
        end do
      end do
      !$omp end parallel do
      gm%wav%hs(:, dcp%js:dcp%je) = gm%wav%hs2(:, dcp%js:dcp%je)
      gm%wav%hm(:, dcp%js:dcp%je) = gm%wav%hm2(:, dcp%js:dcp%je)
      call par_halo_cell(gm%wav%hs)
      call par_halo_cell(gm%wav%hm)
    end do
    ! 正規化(マスクの平滑化値が小さい孤立した水たまりは 0 = 平坦扱いで対象外)。
    ! 勾配は隣接セルを読むのでハロ行まで含めて割る
    !$omp parallel do schedule(static) private(i, j) &
    !$omp   default(none) shared(dcp, gm)
    do j = dcp%jsh, dcp%jeh
      do i = dcp%ish, dcp%ieh
        if (gm%wav%hm(i,j) > 1.0e-3) then
          gm%wav%hs(i,j) = gm%wav%hs(i,j) / gm%wav%hm(i,j)
        else
          gm%wav%hs(i,j) = 0.0
        end if
      end do
    end do
    !$omp end parallel do
  else
  r = gm%wav%smooth
  sig2 = 0.5 * r
  wsum = 0.0
  do b = -r, r
    do a = -r, r
      wsum = wsum + exp(-(a * a + b * b) / (2.0 * sig2))
    end do
  end do
  !$omp parallel do schedule(static) private(i, j, a, b, w, hh) &
  !$omp   default(none) shared(dcp, g, gm, r, s, p, sig2, wsum)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%wav%hs(i,j) = 0.0
      if (g%x(i,j) <= 0) cycle
      hh = 0.0
      do b = -r, r
        if (j+b < 1 .or. j+b > g%ny) cycle          ! 全域の外(x の余白は 1 行、sw・h は余白なし)
        do a = -r, r
          if (i+a < 1 .or. i+a > g%nx) cycle
          if (g%x(i+a, j+b) <= 0) cycle
          if (g%sw(i+a, j+b) > 0) cycle
          if (s%h(i+a, j+b) <= p%dd) cycle
          w = exp(-(a * a + b * b) / (2.0 * sig2))
          hh = hh + w * s%h(i+a, j+b)
        end do
      end do
      gm%wav%hs(i,j) = hh / wsum
    end do
  end do
  !$omp end parallel do
  call par_halo_cell(gm%wav%hs)
  end if

  ! --- 露出度(Jacobi。風上 = 進行方向の逆を 8 方向に量子化)---
  ui = nint(-dxv / max(abs(dxv), abs(dyv)))
  uj = nint(-dyv / max(abs(dxv), abs(dyv)))
  !$omp parallel do schedule(static) private(i, j, fsh, is, js) &
  !$omp   default(none) shared(dcp, g, gm, s, p, usev, vmax, hbd, ui, uj, useshd)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%wav%ex2(i,j) = 0.0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) <= p%dd) cycle
      if (usev) then
        if (s%vv(i,j) > vmax) cycle                ! 河口の規則: 河川流のセルは源にならず陰(0)
      end if
      if (s%h(i,j) > hbd) then
        gm%wav%ex2(i,j) = 1.0                      ! 砕波帯より深い = 源
      else if (i+ui < 1 .or. i+ui > g%nx .or. j+uj < 1 .or. j+uj > g%ny) then
        gm%wav%ex2(i,j) = 1.0                      ! 風上が全域の外 = 開境界の沖(露出)
      else if (useshd) then
        ! 部分遮蔽(一線式の透過): このセルを通った波は γh までになるので、岸側の隣が
        ! このセルより深ければ、そこへ届く波のエネルギーは乱れのない場合の (h/h_岸側)^{5/2} 倍。
        ! 風上から伝わる透過率にこの因子を掛けて伝える(しきい値なし)。単調に浅くなる浜では
        ! 因子が 1 = 従来と同じ。砂州を越えると因子の積が (h_天端/h_トラフ)^{5/2} に縮約し、
        ! 岸側の列全体(内側の浜も)に効く。複数の砂州は積で重なる
        fsh = gm%wav%ex(i+ui, j+uj)
        is = i - ui
        js = j - uj
        if (is >= 1 .and. is <= g%nx .and. js >= 1 .and. js <= g%ny) then
          if (s%h(is,js) > s%h(i,j)) fsh = fsh * (s%h(i,j) / s%h(is,js))**2.5
        end if
        gm%wav%ex2(i,j) = fsh
      else
        gm%wav%ex2(i,j) = gm%wav%ex(i+ui, j+uj)    ! 風上の前回値(ハロ込み。域外 x<=0 は 0 = 陰)
      end if
    end do
  end do
  !$omp end parallel do
  !$omp parallel do schedule(static) private(i, j) &
  !$omp   default(none) shared(dcp, g, gm)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%wav%ex(i,j) = gm%wav%ex2(i,j)
    end do
  end do
  !$omp end parallel do
  call par_halo_cell(gm%wav%ex)

  ! --- 砕波帯セルの流束ベクトル ---
  nact = 0
  !$omp parallel do schedule(static) reduction(+: nact) &
  !$omp   private(i, j, im, ip, jm, jp, gx, gy, sl, nx, ny, tx, ty, cosa, sina, qs, wb, q, ax, ay) &
  !$omp   default(none) shared(dcp, g, gm, s, p, hbd, useshd, usev, vmax, dx, dy, dxv, dyv, useb, bslp)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      gm%wav%qx(i,j) = 0.0
      gm%wav%qy(i,j) = 0.0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) <= p%dd .or. s%h(i,j) > hbd) cycle
      if (useshd) then
        if (gm%wav%ex(i,j) <= 0.0) cycle                ! 陰(到達波高 0)
      else
        if (gm%wav%ex(i,j) < 0.5) cycle                 ! 陰・入り江・河道の内部
      end if
      if (usev) then
        if (s%vv(i,j) > vmax) cycle                     ! 河口の規則: 河川流のセルは砕波帯にしない
      end if
      im = max(i - 1, 1); ip = min(i + 1, g%nx)      ! 全域端は片側差分
      jm = max(j - 1, 1); jp = min(j + 1, g%ny)
      gx = (gm%wav%hs(ip,j) - gm%wav%hs(im,j)) / (real(ip - im) * dx)
      gy = (gm%wav%hs(i,jp) - gm%wav%hs(i,jm)) / (real(jp - jm) * dy)
      sl = sqrt(gx * gx + gy * gy)
      if (sl < gm%wav%smin) cycle                       ! 平坦 = 汀線方位が定義できない
      nx = gx / sl                                       ! 岸沖法線(沖向き = 深くなる向き)
      ny = gy / sl
      tx = -ny                                           ! 岸平行(法線を +90° 回す)
      ty = nx
      cosa = -(dxv * nx + dyv * ny)                      ! 岸向きの入射成分
      if (cosa <= 0.0) cycle                             ! 岸から離れる波 = 陰
      sina = dxv * tx + dyv * ty                         ! 岸平行成分(符号 = 漂砂の向き)
      qs = gm%wav%k2 * gm%wav%h0**2.4 * gm%wav%tp**0.2 * cosa**1.2 * sina   ! m3/s かさ
      wb = max(hbd / sl, dx)                             ! 砕波帯の幅
      q = qs / wb / gm%poroi                             ! 単位岸沖幅の固体流束 (m2/s)
      if (useshd) q = q * gm%wav%ex(i,j)                 ! 部分遮蔽: 透過率(峰が無ければ 1 = 従来どおり)
      ax = 0.0
      ay = 0.0
      if (useb) then                                     ! 局所勾配項: 平滑化からの偏差 a = h − h_s の勾配
        ax = ((s%h(ip,j) - gm%wav%hs(ip,j)) - (s%h(im,j) - gm%wav%hs(im,j))) / (real(ip - im) * dx)
        ay = ((s%h(i,jp) - gm%wav%hs(i,jp)) - (s%h(i,jm) - gm%wav%hs(i,jm))) / (real(jp - jm) * dy)
      end if
      ! 局所勾配項は漂砂の向き(q の符号)によらず穴へ押すので |q| に比例させる: q t̂ + |q| β ∇a(§264)
      gm%wav%qx(i,j) = q * (tx + sign(bslp, q) * ax)
      gm%wav%qy(i,j) = q * (ty + sign(bslp, q) * ay)
      nact = nact + 1
    end do
  end do
  !$omp end parallel do
  gm%wav%nact = gm%wav%nact + nact
  call par_halo_cell(gm%wav%qx)
  call par_halo_cell(gm%wav%qy)

  ! --- エッジ流束(書き手一意。calc_repose と同じ 2 ループ)---
  vlong = 0.0
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) reduction(+: vlong) &
  !$omp   private(i, j, k, in, jn, okc, okbank, wbr, qe, gq) &
  !$omp   default(none) shared(dcp, jt, g, gm, s, p, chn, dts)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      okc = (g%sw(i,j) <= 0)
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        gq = 0.0                                   ! 必ず上書き(書き手の契約)
        if (okc .and. g%x(in,jn) > 0) then
          if (g%sw(in,jn) <= 0) then
            okbank = .true.
            wbr = 1.0
            if (g%bank_active) okbank = ((g%rw(i,j) > 0) .eqv. (g%rw(in,jn) > 0))
            ! 全壊した破堤口のエッジは、開いた割合だけ通す(掃流砂と同じ。§226)
            if (.not. okbank) then
              wbr = breach_share(g, s, i, j, in, jn)
              okbank = (wbr > 0.0)
            end if
            if (g%swall_active .and. okbank) okbank = .not. swall_edge(g, i, j, in, jn)
            if (okbank) then
              qe = 0.5 * (gm%wav%qx(i,j) + gm%wav%qx(in,jn)) * gm%flv%ex(k) &
                 + 0.5 * (gm%wav%qy(i,j) + gm%wav%qy(in,jn)) * gm%flv%ey(k)
              gq = qe * gm%flv%wl(k)
              ! 掃流砂と同じ規則(§84.2 R1・R2)
              if (gq > 0.0) then
                if (s%h(i,j) <= p%dd .or. s%z(in,jn) >= s%z(i,j) + s%h(i,j)) gq = 0.0
              else if (gq < 0.0) then
                if (s%h(in,jn) <= p%dd .or. s%z(i,j) >= s%z(in,jn) + s%h(in,jn)) gq = 0.0
              end if
              if (gq /= 0.0) then
                if (chn%have_frw) gq = gq * chn%frw(k, i+die(k), j+dje(k))
                if (chn%have_fwd) gq = gq * chn%fwd(k, i+die(k), j+dje(k))
                if (chn%have_gvw) gq = gq * gv_edge(s, i, j, in, jn)   ! 家屋の空隙率の辺の通過率 φ(§148.4)
                if (wbr < 1.0) gq = gq * wbr
                if (j <= dcp%je) vlong = vlong + abs(gq) * dts
              end if
            end if
          end if
        end if
        gm%wrk%q(k, i+die(k), j+dje(k)) = gq
      end do
      ! 域外(x<=0)に向く面スロットは 0
      do k = 5, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) gm%wrk%q(ke(k), i+die(k), j+dje(k)) = 0.0
      end do
    end do
  end do
  !$omp end parallel do
  gm%wav%vlong = gm%wav%vlong + vlong

  if (gm%f_bedmix > 0) then
    ! 混合粒径(段 2b。§123): 供給側の交換層の組成で粒径階に分けて適用する(等移動度。安息角崩落と同じ)
    call apply_edge_flux_bmix(gm, g, s, dts, .false.)
  else
    call apply_edge_flux(gm, g, s, dts)
  end if
end subroutine


!----------------------------------------------------------------------
! 露出度の私有 save と台帳の報告(契約5)。沿岸漂砂のない計算からも呼ばれる
!----------------------------------------------------------------------
module subroutine dispose_wave(gm, p)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  if (gm%f_wave_long <= 0) then
    if (p%f_state_save > 0) call drop_saved_wave(p)
    return
  end if
  if (p%f_state_save > 0) call save_wave(gm, p)
  call par_warn("geomorph: wave-driven longshore transport moved " // rtoa(gm%wav%vlong) &
                // " m3 (solid) through edges over " // itoa(gm%wav%nact) // " surf-zone cell-updates")
end subroutine


!----------------------------------------------------------------------
! 内部状態の保存・復元(私有ファイル geomorph_wave.dat。露出度 ex の 1 面。契約5。§7・§84.27)
!----------------------------------------------------------------------
subroutine save_wave(gm, p)
  type(t_geomorph), intent(in) :: gm
  type(t_sysparam), intent(in) :: p
  integer :: un
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/geomorph_wave.dat', form='unformatted', status='replace')
  end if
  call restart_write_cell(un, gm%wav%ex)
  if (is_root) close(un)
end subroutine


subroutine restore_wave(gm, p)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  character(:), allocatable :: fname
  logical :: found
  integer :: un, nfound

  ! 版・格子・精度の検証は m_state(check_save_info)が済ませている。ほかの過程と違って、ファイルがなくても
  ! 止めない: 波のない助走から波のある計算を始める使い方と、この機能より前の版の保存を、これまでどおり読む
  fname = trim(p%dir_save)//'/geomorph_wave.dat'
  nfound = 0
  if (is_root) then
    inquire(file=fname, exist=found)
    if (found) nfound = 1
  end if
  call par_allreduce_maxi(nfound)        ! 判定を全ランク同一に(§5)
  if (nfound == 0) then
    call par_info("geomorph: the saved state has no wave exposure (" // fname // "); it starts from 0, as in a new run")
    return
  end if
  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_cell(un, gm%wav%ex)
  if (is_root) close(un)
end subroutine


! 沿岸漂砂のない計算が状態を保存するとき、同じ場所に残っている前の計算の geomorph_wave.dat を消す。残すと、後で
! fn_wave を足して再開したときに、別の計算の露出度(格子が違えば読めない)から、黙って始まってしまう
subroutine drop_saved_wave(p)
  type(t_sysparam), intent(in) :: p
  character(:), allocatable :: fname
  logical :: found
  integer :: un
  if (.not. is_root) return
  fname = trim(p%dir_save)//'/geomorph_wave.dat'
  inquire(file=fname, exist=found)
  if (.not. found) return
  open(newunit=un, file=fname, form='unformatted', status='old')
  close(un, status='delete')
  call par_info("geomorph: deleted " // fname // " of an earlier run (this run saves a state without the " &
                // "longshore transport by waves)")
end subroutine

end submodule
