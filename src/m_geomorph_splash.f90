!======================================================================
! m_geomorph の submodule: 乾式斜面侵食(f_splash。無流水の雨滴・
! サブグリッドリル侵食。developer.md §48)
!
!   表面流も地下水も存在しない高透水斜面(バッドランド・火砕丘の
!   海食崖など)で、雨滴の衝突とサブグリッドスケールのリル・転動
!   (DEM に表現されない微地形の集水)が谷を刻む過程の
!   パラメータ化。凹地形(谷)で侵食効率が増大する正のフィードバックが
!   核心で、「移流(表面流)なしの谷形成」を表す。
!
!   浸食レート(m/s。固体体積。P = 地表到達降雨強度 s%pre [m/s]):
!     E = P・[ spl_kr・(1 + spl_ca・κ) + spl_kt・(1 + spl_cb・κ)・S^spl_h ]
!       κ = max(∇²z, 0): 凹(谷)で正の曲率 (1/m)。既定は 9 点ラプラシアン
!         (spl_diagratio = 1/3。0 で 5 点。§96)
!       S: 勾配の大きさ。既定は最急降下 = 8 近傍への下り勾配の最大
!         (spl_sgrad = 1。0 で中央差分の |∇z|。§48.4)
!       第1項: 雨滴(スプラッシュ)侵食。S→0 の台地上でも生じる(加算)
!       第2項: サブグリッドリル・転動の集中。S→0 で消える(乗算構造)
!   適用範囲: 陸の乾燥セル(h <= dd)のみ = f_wash(湿潤セル)と相補で
!   二重計上しない。河道セル(rw > 0)は対象外(wash と同じ意味論)。
!   海セルの z は勾配・曲率の近傍としては読む(海食崖の縁がまさに対象)。
!
!   剥離土砂は**系外排出**(開いた系): hs に注入せず(無流水なので
!   移流できない)、体積を台帳 gm%spl%vout に積んで dispose で報告する。
!   z と sd は共動更新(帯水層底 z − sd 不変)+ gwflow 容量引き渡しは
!   wash と同一規約。sd=0 で岩盤露出・停止(風化 f_wthr と収支が閉じる)。
!
!   曲率の相関長 ℓ(spl_lc > 0。§48.3): κ を格子のラプラシアン(5 点・9 点とも)で取ると
!   最短波長(2Δ)が最速成長し(Smith & Bretherton の無限波数問題)、谷間隔と
!   V 字谷底の κ(∝ 1/Δ)が格子幅に張り付く。ℓ > 0 では z を標準偏差 ℓ の
!   ガウス核(核の反復。1 パスの各方向の分散は 5 点核 w = 1/8 で 2wΔ²、既定の 9 点の
!   z += τ∇²z で 2τ。パス数を掛けて ℓ²)で平滑化した zs から
!   κ を取る: 成長率 σ(k) = Da k² e^{−ℓ²k²/2} が有限波数 k* = √2/ℓ で極大を
!   持ち、谷間隔 λ* = 2πℓ/√2 ≈ 4.4 ℓ が ℓ で決まる物理量になり、Δ を細かく
!   しても収束する(拡散項は要らない。クリープは力学的モデルでないため併用しない)。
!   勾配 S は生の z から取る(位置依存の侵食率そのもの)。
!   侵食基準面(spl_zbase): 崖下が海なら海面以下は削らない(開いた系の
!   基準面。sd による岩盤露出と独立に与える)。
!   増幅の飽和(spl_ksat。§48.6): 増幅項 1 + c κ の κ を有効曲率
!   κ̃ = κ / (1 + κ/κ_s) に置き換える(κ ≪ κ_s で従来どおり、κ ≫ κ_s で
!   1 + c κ_s に飽和)。崖の基部(硬層の上面)のような強い凹部の増幅を有界にして
!   段(ベンチ)を残し、深い谷頭の暴走も抑える。0 = 飽和なし(既定・旧挙動)。
!   崖錐の保護(f_rockfall。§48.7): 崖錐 ht > 0 に覆われたセルは層理の倍率に
!   代えて rf_ftalus 倍で削れ、剥離分だけ ht を先に減らす(apply_splash)。
!   水平層理(spl_strata。§48.5): 層の下端標高 z_k と侵食性倍率 f_k の表
!   (昇順)。セルの地表標高 z が属する層の f_k を E に掛ける(硬軟互層の
!   縞・段・キャップロック)。最下層より下は 1。層は水平(標高だけの関数)で、
!   侵食が進んで z が下がると下の層が露出する。クリープには掛けない
!   (クリープは地形拡散率で材料の性質ではない)。
!
!   水田貯留(fn_paddy)の水田の部分(面積率 a = s%pdfr)の雨は田面の湛水(タンク)に落ちるので、
!   E に 1 − a を掛ける(雨滴・リルとも雨が駆動する。§127.5)。
!
!   2パス構造(MPI 規約): eval_splash が時刻 n の z(近傍参照)から
!   侵食深 gm%spl%fx を評価し(debris の適用より前に呼ぶ=全プロセスが
!   時刻 n の z を見る)、apply_splash が局所適用する(debris の後)。
!   これにより帯界面でランク数に依存しない。評価の頭打ち(土層厚・侵食基準面)は
!   適用時に debris の後の sd・z で取り直す(同じ更新で崩れたセルの岩盤を削らない。§48.9)。
!
!   積み残し(§48。Phase 2: 風向依存の雨滴項 Φ_A(θ_wind)、
!   Phase 3: 容量式の堆積 D = max(0, ΣQs − Qc)/δ²(D8 経路))
!======================================================================
submodule(m_geomorph) m_geomorph_splash
  use m_parallel, only : par_info, par_stop, dcp, par_halo_cell
  implicit none

contains

!----------------------------------------------------------------------
! 乾式斜面侵食の初期化(検証・係数コピー・評価配列の確保)
!----------------------------------------------------------------------
module subroutine init_splash(gm, g, list)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_list_geomorph), intent(in) :: list
  real :: kr, kt                       ! 既定適用後の有効値(§62)
  real :: dmin
  integer :: k, n
  character(len=256) :: msg

  ! どちらも未指定なら両方に既定(経験係数。校正前提。§62)。片方だけ指定なら
  ! 他方の 0 は「その項なし」の明示として尊重する
  kr = list%spl_kr
  kt = list%spl_kt
  if (kr < 0.0) call par_stop("list_geomorph: spl_kr must be >= 0")
  if (kt < 0.0) call par_stop("list_geomorph: spl_kt must be >= 0")
  if (kr == 0.0 .and. kt == 0.0) then
    kr = gm_param("spl_kr", kr, 0.0005, "")
    kt = gm_param("spl_kt", kt, 0.05, "")
  end if
  if (list%spl_ca < 0.0) call par_stop("list_geomorph: spl_ca must be >= 0")
  if (list%spl_cb < 0.0) call par_stop("list_geomorph: spl_cb must be >= 0")
  if (list%spl_h <= 0.0) call par_stop("list_geomorph: spl_h must be > 0")
  if (list%spl_dzmax < 0.0) call par_stop("list_geomorph: spl_dzmax must be >= 0")

  gm%skr = kr
  gm%sca = list%spl_ca
  gm%skt = kt
  gm%scb = list%spl_cb
  gm%shexp = list%spl_h
  gm%sdzmax = list%spl_dzmax
  if (list%spl_lc < 0.0) call par_stop("list_geomorph: spl_lc must be >= 0")
  gm%slc = list%spl_lc
  gm%szbase = list%spl_zbase
  if (list%spl_sgrad < 0 .or. list%spl_sgrad > 1) call par_stop("list_geomorph: spl_sgrad must be 0 or 1")
  gm%ssgrad = list%spl_sgrad
  if (list%spl_ksat < 0.0) call par_stop("list_geomorph: spl_ksat must be >= 0")
  gm%sksat = list%spl_ksat
  ! 曲率のラプラシアンと平滑化の核の 9 点化(spl_diagratio = d > 0。§96)
  if (list%spl_diagratio < 0.0 .or. list%spl_diagratio > 1.0) then
    call par_stop("list_geomorph: spl_diagratio must be in [0, 1]")
  end if
  gm%spl%diag = list%spl_diagratio
  if (gm%spl%diag > 0.0) then
    call splash_w8(gm, g)
    write(msg, '(a,f6.4,a)') "geomorph: splash curvature on the 9-point stencil (spl_diagratio = ", &
                            gm%spl%diag, ")"
    call par_info(trim(msg))
  end if
  if (gm%sksat > 0.0) then
    write(msg, '(a,es10.3,a,f8.2,a,f8.2)') "geomorph: splash curvature saturation spl_ksat = ", gm%sksat, &
      " 1/m (max amplification: splash ", 1.0 + gm%sca * gm%sksat, ", rill ", 1.0 + gm%scb * gm%sksat
    call par_info(trim(msg) // ")")
  end if

  ! 水平層理の表(spl_strata(1:2,k) = 層の下端標高, 侵食性倍率。先頭から番兵
  ! (標高 <= -9000)の手前まで)。標高は昇順、倍率は 0 以上。未指定なら
  ! 何も確保しない(無効時ゼロ追加)
  n = 0
  do k = 1, size(list%spl_strata, 2)
    if (list%spl_strata(1,k) <= -9000.0) exit
    n = k
  end do
  gm%snst = n
  if (n > 0) then
    allocate(gm%sstz(n), gm%sstf(n))
    do k = 1, n
      gm%sstz(k) = list%spl_strata(1,k)
      gm%sstf(k) = list%spl_strata(2,k)
      if (gm%sstf(k) < 0.0) call par_stop("list_geomorph: spl_strata factor must be >= 0 (every layer needs z_bottom, factor)")
      if (k > 1) then
        if (gm%sstz(k) <= gm%sstz(k-1)) call par_stop("list_geomorph: spl_strata z_bottom must increase with k")
      end if
    end do
    write(msg, '(a,i0,a)') "geomorph: splash strata: ", n, " layers (z_bottom [m], erodibility factor)"
    call par_info(trim(msg))
    do k = 1, n
      write(msg, '(a,i3,a,f12.3,a,f10.4)') "geomorph:   layer ", k, ": z >= ", gm%sstz(k), "  factor ", gm%sstf(k)
      call par_info(trim(msg))
    end do
  end if

  if (.not. allocated(gm%spl%fx)) then
    allocate(gm%spl%fx(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
  end if
  ! 曲率の相関長: パス数 N = 4(ℓ/Δmin)²(5 点核 1 パスの各方向の分散は
  ! 2wΔ²。w = ℓ²/(2NΔ²) で N パス後の分散が両方向とも ℓ² になる。Δx = Δy
  ! なら w = 1/8)。核の伝達関数 1 − 2wx(1−cos kxΔx) − 2wy(1−cos kyΔy) が
  ! 市松モード(格子の角)で非負であるには wx + wy ≤ 1/4 が必要(w = 1/4 の
  ! 中心重み 0 の核は市松を符号反転で保存し、平滑化が市松を消さない —
  ! 実検出 2026-10-19)。ℓ < Δ/2 は N = 1・w < 1/8 の弱い平滑化になる
  if (gm%slc > 0.0) then
    dmin = min(g%dx, g%dy)
    gm%spl%nsm = max(1, nint(4.0 * (gm%slc / dmin)**2))
    gm%spl%wsx = min(0.125, gm%slc**2 / (2.0 * gm%spl%nsm * g%dx**2))
    gm%spl%wsy = min(0.125, gm%slc**2 / (2.0 * gm%spl%nsm * g%dy**2))
    ! 9 点(d > 0): 1 パス z += τ ∇²z(9 点)。各方向の分散は 5 点と同じ 2τ。τ ≤ Δmin²/8 なら
    ! 自セルの係数が正で、伝達関数がすべての波数で非負(市松を符号反転で残さない)
    gm%spl%tsm = min(0.125 * dmin**2, gm%slc**2 / (2.0 * gm%spl%nsm))
    write(msg, '(a,es10.3,a,i0,a)') "geomorph: splash curvature length spl_lc = ", gm%slc, &
                                   " m (", gm%spl%nsm, " smoothing passes)"
    call par_info(trim(msg))
    if (.not. allocated(gm%spl%zs)) then
      allocate(gm%spl%zs(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      allocate(gm%spl%zt(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    end if
  end if
end subroutine


!----------------------------------------------------------------------
! z の平滑化(spl_lc > 0): 5 点核(自セル 1−2wx−2wy、x 近傍 wx、y 近傍 wy)を
!   nsm 回反復し gm%spl%zs に置く。無効な近傍(範囲外・領域外 x=0)は自セル値
!   で鏡像(κ の評価と同じ規約)、海セルの z は実地形として読む。
!   各パスの後に zs のハロを交換する(パス数は namelist 由来の静的量で
!   全ランク同一 = collective 安全)
!----------------------------------------------------------------------
subroutine smooth_z(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, n
  real :: zc, ze, zw, zn, zsn, wx, wy, w0

  wx = gm%spl%wsx
  wy = gm%spl%wsy
  w0 = 1.0 - 2.0 * (wx + wy)
  gm%spl%zs(:, dcp%jsh:dcp%jeh) = s%z(:, dcp%jsh:dcp%jeh)
  if (gm%spl%diag > 0.0) then
    ! 9 点の核(§96): zs += τ ∇²zs(無効な近傍は自セル値で鏡像 = 寄与 0。5 点と同じ規約)
    do n = 1, gm%spl%nsm
      !$omp parallel do schedule(static) private(i, j) &
      !$omp   default(none) shared(dcp, gm, g)
      do j = dcp%js, dcp%je
        gm%spl%zt(:, j) = gm%spl%zs(:, j)
        do i = g%wx(1,j), g%wx(2,j)
          if (g%x(i,j) <= 0) cycle
          gm%spl%zt(i,j) = gm%spl%zs(i,j) + gm%spl%tsm * lap9(gm, g, gm%spl%zs, i, j)
        end do
      end do
      !$omp end parallel do
      gm%spl%zs(:, dcp%js:dcp%je) = gm%spl%zt(:, dcp%js:dcp%je)
      call par_halo_cell(gm%spl%zs)
    end do
    return
  end if
  do n = 1, gm%spl%nsm
    !$omp parallel do schedule(static) private(i, j, zc, ze, zw, zn, zsn) &
    !$omp   default(none) shared(dcp, gm, g, w0, wx, wy)
    do j = dcp%js, dcp%je
      gm%spl%zt(:, j) = gm%spl%zs(:, j)
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        zc = gm%spl%zs(i,j)
        ze = zc; zw = zc; zn = zc; zsn = zc
        if (i < g%nx) then
          if (g%x(i+1,j) > 0) ze = gm%spl%zs(i+1,j)
        end if
        if (i > 1) then
          if (g%x(i-1,j) > 0) zw = gm%spl%zs(i-1,j)
        end if
        if (g%x(i,j+1) > 0) zn = gm%spl%zs(i,j+1)
        if (g%x(i,j-1) > 0) zsn = gm%spl%zs(i,j-1)
        gm%spl%zt(i,j) = w0 * zc + wx * (ze + zw) + wy * (zn + zsn)
      end do
    end do
    !$omp end parallel do
    gm%spl%zs(:, dcp%js:dcp%je) = gm%spl%zt(:, dcp%js:dcp%je)
    call par_halo_cell(gm%spl%zs)
  end do
end subroutine


!----------------------------------------------------------------------
! 侵食深の評価(時刻 n の z から。書き込みは gm%spl%fx のみ)
!   帯の全セルの fx を 0 を含めて必ず上書きする(gm%wrk%q と同じ契約)。
!   近傍 z の読み: x 方向は配列範囲と x>0 を検査(範囲外・領域外は
!   自セル値で鏡像=寄与ゼロ)、y 方向はハロ行(常に確保済み)。
!   海セル(sw>0)の z は実地形として読む(海食崖の縁の勾配が対象)
!----------------------------------------------------------------------
module subroutine eval_splash(gm, p, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real, intent(in) :: dts       ! 実効時間刻み(morfac 込み)
  integer :: i, j, nclip
  real :: zc, ze, zw, zn, zs, kap, sx, sy, ss, er, er0, fx, fs
  real :: kc, ke, kw, kn, ks
  real :: dxi, dyi, dx2i, dy2i, ddi
  real :: zn8(8), dd8(8)
  integer :: k, in, jn
  logical :: smooth
  logical :: pdx                ! 水田の部分を外す(fn_paddy と併用。§127.5)

  dxi = 0.5 / g%dx
  dyi = 0.5 / g%dy
  dx2i = 1.0 / (g%dx * g%dx)
  dy2i = 1.0 / (g%dy * g%dy)
  ddi = 1.0 / sqrt(g%dx * g%dx + g%dy * g%dy)
  dd8 = [ddi, 1.0 / g%dy, ddi, 1.0 / g%dx, 1.0 / g%dx, ddi, 1.0 / g%dy, ddi]
  nclip = 0
  smooth = (gm%spl%nsm > 0)
  if (smooth) call smooth_z(gm, g, s)
  pdx = allocated(s%pdfr)

  !$omp parallel do schedule(static) reduction(+:nclip) &
  !$omp   private(i, j, zc, ze, zw, zn, zs, kap, sx, sy, ss, er, er0, fx, fs, kc, ke, kw, kn, ks, k, in, jn, zn8) &
  !$omp   default(none) shared(dcp, gm, g, s, p, smooth, dx2i, dy2i, dd8, dxi, dyi, pdx, dts)
  do j = dcp%js, dcp%je
    gm%spl%fx(:,j) = 0.0
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (g%rw(i,j) > 0) cycle          ! 河道セルは対象外(wash と同じ意味論)
      if (s%h(i,j) > p%dd) cycle        ! 湿潤セルは f_wash の管轄(相補)
      if (s%pre(i,j) <= 0.0) cycle      ! 侵食は降雨イベント駆動
      if (s%sd(i,j) <= 0.0) cycle       ! 岩盤露出セルは停止
      zc = s%z(i,j)
      if (gm%szbase > -9000.0) then
        if (zc <= gm%szbase) cycle      ! 侵食基準面(海面)以下は削らない
      end if
      ! 近傍 z(範囲外・領域外は鏡像 = 寄与ゼロ)
      ze = zc; zw = zc; zn = zc; zs = zc
      if (i < g%nx) then
        if (g%x(i+1,j) > 0) ze = s%z(i+1,j)
      end if
      if (i > 1) then
        if (g%x(i-1,j) > 0) zw = s%z(i-1,j)
      end if
      if (g%x(i,j+1) > 0) zn = s%z(i,j+1)
      if (g%x(i,j-1) > 0) zs = s%z(i,j-1)
      ! 曲率(凹で正。spl_lc > 0 なら平滑化した zs から、同じ鏡像規約で)と勾配
      if (smooth) then
        kc = gm%spl%zs(i,j)
        ke = kc; kw = kc; kn = kc; ks = kc
        if (i < g%nx) then
          if (g%x(i+1,j) > 0) ke = gm%spl%zs(i+1,j)
        end if
        if (i > 1) then
          if (g%x(i-1,j) > 0) kw = gm%spl%zs(i-1,j)
        end if
        if (g%x(i,j+1) > 0) kn = gm%spl%zs(i,j+1)
        if (g%x(i,j-1) > 0) ks = gm%spl%zs(i,j-1)
        kap = max((ke + kw - 2.0 * kc) * dx2i + (kn + ks - 2.0 * kc) * dy2i, 0.0)
      else
        kap = max((ze + zw - 2.0 * zc) * dx2i + (zn + zs - 2.0 * zc) * dy2i, 0.0)
      end if
      ! 9 点(spl_diagratio > 0。§96): 同じ鏡像規約の 9 点ラプラシアンで置き換える
      if (gm%spl%diag > 0.0) then
        if (smooth) then
          kap = max(lap9(gm, g, gm%spl%zs, i, j), 0.0)
        else
          kap = max(lap9(gm, g, s%z, i, j), 0.0)
        end if
      end if
      ! 増幅の飽和(§48.6): 有効曲率 κ̃ = κ/(1 + κ/κ_s)
      if (gm%sksat > 0.0) kap = kap / (1.0 + kap / gm%sksat)
      if (gm%ssgrad == 1) then
        ! 最急降下(既定): 8 近傍への下り勾配 (zc − zn)/距離 の最大(無効な近傍・
        ! 上り = 0)。中央差分(spl_sgrad = 0。旧挙動)は稜線の頂で左右が打ち消して
        ! S ≈ 0 になり 1 セル幅の尾根が削れない(§48.4)。最急降下なら頂のセルも
        ! 両面の勾配で削れ、市松(高いセルだけ S > 0)も減衰する
        ss = 0.0
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (in < 1 .or. in > g%nx) cycle
          if (g%x(in,jn) <= 0) cycle
          ss = max(ss, (zc - s%z(in,jn)) * dd8(k))
        end do
      else
        sx = (ze - zw) * dxi
        sy = (zn - zs) * dyi
        ss = sqrt(sx * sx + sy * sy)
      end if
      ! 浸食レート(固体体積 m/s)
      er = gm%skr * (1.0 + gm%sca * kap)
      if (gm%skt > 0.0 .and. ss > 0.0) then
        er = er + gm%skt * (1.0 + gm%scb * kap) * ss**gm%shexp
      end if
      ! 水平層理: 地表標高 zc が属する層(z_k <= zc < z_{k+1})の侵食性倍率。
      ! 最下層より下は 1(§48.5)
      er0 = er
      fs = 1.0
      if (gm%snst > 0) then
        do k = 1, gm%snst
          if (zc >= gm%sstz(k)) fs = gm%sstf(k)
        end do
        er = er * fs
      end if
      ! 崖錐の保護(§48.7): 崖錐に覆われたセルは露出材料が崖錐なので、層理の倍率に
      ! 代えて rf_ftalus 倍を(倍率適用前の er0 に)掛ける
      if (gm%f_rockfall > 0) then
        if (s%ht(i,j) > 0.0) then
          er = er0 * gm%rf%ftalus
        else if (gm%rf%face) then
          ! 崖錐に支えられた面(脚部が崖錐に覆われた急なセル。前回更新のフラグ)
          if (gm%rf%sup(i,j) > 0.5) er = er0 * gm%rf%fface
        end if
      end if
      er = er * s%pre(i,j)
      if (pdx) er = er * (1.0 - s%pdfr(i,j))   ! 水田の部分の雨は田面の湛水へ(§127.5)
      if (er <= 0.0) cycle
      ! 河床変化量へ換算し、可動層(sd)と侵食上限でクランプ
      fx = er * dts * gm%poroi
      if (gm%sdzmax > 0.0 .and. fx > gm%sdzmax) then
        fx = gm%sdzmax
        nclip = nclip + 1
      end if
      fx = min(fx, s%sd(i,j))
      if (gm%szbase > -9000.0) fx = min(fx, zc - gm%szbase)
      gm%spl%fx(i,j) = fx
    end do
  end do
  !$omp end parallel do
  gm%spl%nclip = gm%spl%nclip + nclip
end subroutine


!----------------------------------------------------------------------
! 侵食の適用(局所。z・sd の共動更新+系外排出台帳+gwflow 引き渡し)
!   排出体積の集計は行別部分和 → 逐次総和(スレッド数によらず決定的)
!----------------------------------------------------------------------
module subroutine apply_splash(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j
  real :: fx, cap, fxg, fht
  real :: rsum(dcp%js:dcp%je)

  !$omp parallel do schedule(static) private(i, j, fx, cap, fxg, fht) &
  !$omp   default(none) shared(dcp, rsum, g, gm, s)
  do j = dcp%js, dcp%je
    rsum(j) = 0.0
    do i = g%wx(1,j), g%wx(2,j)
      ! 評価(eval_splash)の頭打ちは時刻 n の sd・z で取っている。同じ更新の debris
      ! (斜面崩壊の流動化・土石流の侵食)が土層や地表を下げたセルでは、適用時の状態で
      ! 取り直す: 残った土層まで(岩盤は削らない)、侵食基準面まで(§48.9)。debris が
      ! なければ評価の値のまま(fx <= sd、fx <= z − spl_zbase)
      fx = min(gm%spl%fx(i,j), max(s%sd(i,j), 0.0))
      if (gm%szbase > -9000.0) fx = min(fx, max(s%z(i,j) - gm%szbase, 0.0))
      ! 張り出し量(rf_uc): 脚部(前回更新のフラグ)でなければ 0 に戻す(侵食の有無によらず)
      if (gm%rf%uc > 0.0) then
        if (gm%rf%ftf(i,j) <= 0.5) gm%rf%u(i,j) = 0.0
      end if
      if (fx <= 0.0) cycle
      ! 共動更新(z と sd が同じ Δz で動く → 帯水層底 z − sd 不変)
      s%z(i,j) = s%z(i,j) - fx
      s%sd(i,j) = s%sd(i,j) - fx
      ! 河床の細粒分の帳簿(§84.10)との併用: 粗粒として扱い sf <= sd だけ保つ
      if (allocated(s%sf)) s%sf(i,j) = min(s%sf(i,j), s%sd(i,j))
      ! 崖錐(§48.7)は先に消耗する(露出材料が崖錐 → 下の材料)
      if (gm%f_rockfall > 0) then
        fht = min(s%ht(i,j), fx)
        s%ht(i,j) = s%ht(i,j) - fht
        ! 張り出し量(rf_uc): 脚部の岩盤の剥離分(崖錐の消耗分を除く)を積む
        if (gm%rf%uc > 0.0) then
          if (gm%rf%ftf(i,j) > 0.5) gm%rf%u(i,j) = gm%rf%u(i,j) + (fx - fht)
        end if
      end if
      rsum(j) = rsum(j) + fx
      ! 浸食で地下水容量が現在の貯留を下回ったら、超過分を地表水へ渡す
      ! (calc_wash と同じ整合)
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
    end do
  end do
  !$omp end parallel do

  ! 系外排出の台帳(固体体積 = 河床変化 × (1−λ) × セル面積)
  do j = dcp%js, dcp%je
    gm%spl%vout = gm%spl%vout + rsum(j) * g%dx * g%dy / gm%poroi
  end do
end subroutine

!----------------------------------------------------------------------
! 9 点ラプラシアンの近傍重み(spl_diagratio = d > 0。§96)
!   通過幅の配分は m_swflow_enc の init_weights・クリープの 9 点(init_creep_diag)と同じ
!   規則で、重み = 通過幅 / 中心間距離 / セル面積。任意の d・Δx ≠ Δy で f_xx・f_yy の係数が
!   厳密に 1 の整合な 9 点ラプラシアンになり、d = 1/3(正方セル)で離散化誤差の主要項が等方
!----------------------------------------------------------------------
subroutine splash_w8(gm, g)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  real :: d, lpx, lpy, ldx, ldy, dr, wd, ainv
  d = gm%spl%diag
  dr = sqrt(g%dx**2 + g%dy**2)
  if (g%dy > g%dx) then
    lpy = 1 - (g%dx / g%dy)**2 * d
    ldy = d / 2 * (g%dx / g%dy)**2
    lpx = 1 - d
    ldx = d / 2
  else
    lpy = 1 - d
    ldy = d / 2
    lpx = 1 - (g%dy / g%dx)**2 * d
    ldx = d / 2 * (g%dy / g%dx)**2
  end if
  wd = sqrt((ldy * g%dy)**2 + (ldx * g%dx)**2)
  ainv = 1.0 / (g%dx * g%dy)
  ! k = 1..8 の近傍(din/djn の順: 北西・北・北東・西・東・南西・南・南東)
  gm%spl%w8(1:8) = [ wd / dr, lpx * g%dx / g%dy, wd / dr, lpy * g%dy / g%dx, &
                     lpy * g%dy / g%dx, wd / dr, lpx * g%dx / g%dy, wd / dr ] * ainv
end subroutine


!----------------------------------------------------------------------
! セル (i, j) の 9 点ラプラシアン Σ_k w_k (f_k − f_c)(§96)。近傍が範囲外(列 1..nx の外)か
! 領域外(x <= 0)なら自セル値で鏡像(寄与 0)= 5 点の κ の評価・平滑化と同じ規約。行方向は
! ハロ行と x の枠(常に確保済み)を読む。f は帯確保の配列(s%z・gm%spl%zs と同形)
!----------------------------------------------------------------------
pure function lap9(gm, g, f, i, j) result(lap)
  type(t_geomorph), intent(in) :: gm
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: f(dcp%ish:, dcp%jsh:)
  integer, intent(in) :: i, j
  real :: lap
  integer :: k, in, jn
  lap = 0.0
  do k = 1, 8
    in = i + din(k)
    jn = j + djn(k)
    if (in < 1 .or. in > g%nx) cycle
    if (g%x(in,jn) <= 0) cycle
    lap = lap + gm%spl%w8(k) * (f(in,jn) - f(i,j))
  end do
end function

end submodule
