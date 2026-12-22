!======================================================================
! m_geomorph の submodule: 崩落と崖錐(f_rockfall。§48.7)
!
!   キャップロックのメサ・ビュートの崖は、軟層の掘り込みでキャップが崩落し、
!   落下した岩屑が崖の脚部に崖錐として積もり、崖錐が軟層を保護することで
!   垂直な自由面を保ったまま後退する。ラスタ(セルごとに 1 つの z)では
!   オーバーハングを表せないので、次の 3 つで近似する:
!     (1) 崩落: 隣接セル間の高さ差(自由面の高さ)|z_c − z_n| が限界高さ H_c
!         (rf_hc)を超えた分 excess について、1 更新に relax·excess/2/8 の
!         高さを高い側から低い側へ移す(安息角崩落 calc_repose と同じ数値形。
!         8 方向同時でも合計は relax·excess_max/2 以下 = 行き過ぎなし)。
!         窓の半径 r_c(rf_rc)> 0 なら、自由面の高さは「半幅 n = nint(r_c/Δx) セル
!         ((2n + 1) × (2n + 1) セル)の正方形窓内の最低点との落差 H_w」で測り(3×3 の min フィルタを
!         ハロ交換しながら n 回反復 = MPI 安全。Δx に依らない限界高さ)、崖錐の安息角より急な
!         エッジで H_w > H_c の超過分(そのエッジの安息角超過を上限)を移す。
!         崖が何セルにもまたがる細かい格子でも、面全体が崩落の対象になる。
!         向きによらない測り方(rf_iso = 1・2。§197): 隣接版は限界高さをエッジの長さに比例させる
!         (H_c·d/min(Δx, Δy)。対角は H_c·√2)。窓版は、rf_iso = 2(既定。§197.11・§197.12)が
!         H_w を半径 r_c の円板の中の最大の落差にし(円板の中のセルと、円の上の 8·max(4, n) 点を
!         z の双一次補間で読む。window_iso と circle_points)、rf_iso = 1 が窓のセル m への落差に
!         min(1, r_c/d_m)(d_m = 中心間距離)を掛けた最大にする(window_iso)。凸の肩では、1 の
!         r_c より遠いセルの換算(勾配が一様とみなす)が落差を大きく見積もり、窓の隅まで届く
!         対角方向で大きく出る。rf_iso = 0(以前の版の既定。上の正方形の窓の最低点と隣接セルの
!         段差)では、対角方向に下る斜面で自由面の高さが √2 倍に出るので、限界勾配が軸方向と
!         対角方向で 41 % 違う(円錐の塔が四角錐に崩れる)。
!     (2) 崖錐: 低い側に移った体積は崖錐の厚さ ht(s%ht。出力 Ht)として積む。
!         崖錐に覆われたセル(ht > 0)が供給側のエッジは安息角 φ_t(rf_phi)
!         を超えた分も動く(1 エッジの移動高さは ht/8 まで = 崖錐の分だけ)。
!         移動先はやはり崖錐になる(ht の収支は z と同じ流量から求める)。
!     (3) 保護: 崖錐に覆われたセル(ht > 0)の乾式侵食 f_splash を rf_ftalus 倍
!         (> 0)に抑え、剥離分だけ ht を先に減らす(eval_splash / apply_splash)。
!         落下した岩屑は着地セルを覆うとみなす(部分被覆の線形則は、緩和形の崩落が
!         運ぶ薄い到着分が被覆厚に届く前に削られて崖錐が積もらないため採らない)。
!         rf_ftalus > 0 なので微量の崖錐は消耗して消え、永久の不侵食にはならない。
!         崖錐の安息角での移動は h_min(rf_hmin)以上の厚さだけ(微量の散らばり防止)。
!   崖錐の除去速度(rf_ftalus × 乾式侵食)が崖の後退速度を律する(崖錐に
!   律速される後退 = 実際のメサの崖)。崩落の規模は H_c で、崖錐の勾配は
!   φ_t で与える。
!
!   崖錐に支えられた面(rf_fface >= 0。窓版が前提。崖錐律速の後退):
!     (a) 支えられた面: 安息角より急な落差の先(脚部)が崖錐 ht >= h_min(または崩落中の
!         柱)に覆われたセル(sup = 1)。eval_splash はそのセルの E を rf_fface 倍にする
!         (前回更新のフラグ。1 更新の遅れ)。脚部が覆われている間、面は削れない(0 なら)。
!     (b) 柱の崩落: 窓版の規則(超過分を削って H_w を H_c まで下げる = 縁が段々に
!         丸まる)に代えて、面の頂(上に H_c より高い段がないセル)で H_w > H_c なら
!         その柱を崩落中(col = 1)にし、低い隣接と同じ高さになるまで落とす(excess =
!         落差そのもの。1 エッジ・1 更新の移動は tanφ_t·dist/32 まで = 受け手の崖錐が
!         捌ける量)。崩落中の柱を脚にする隣接は始まらないので、面は垂直のまま 1 柱ずつ
!         後退し、落ちた柱の岩盤は崖錐の上端の高さの棚として埋もれる。安息角より急な
!         落差が無くなった柱は終わる(フラグを外す)。フラグは更新をまたぐ状態なので
!         私有 save に含める(ht の後ろ。face のみ)。
!     脚部の崖錐が厚くなると H_w <= H_c で崩落が止まり、崖錐が乾式侵食(rf_ftalus)で
!     除かれて H_w が戻ると再開する(定常では 後退速度 × 崖高 ≈ 崖錐の除去率 × 崖錐幅)。
!   張り出しによる崩落(rf_uc > 0。支え方式が前提): 脚部(上に安息角より急な段がある
!   陸セル)の岩盤が、前回の埋没(崩落の岩屑の到着)以降に乾式侵食で削られた深さ u を
!   積み(崖錐の消耗分は数えない。脚部でなくなれば 0)、面の頂の柱は脚部の u >= u_c
!   でも始まる(H_w > H_c に加えて)。ただし脚部が柱より軟らかい(層理 spl_strata の
!   侵食性倍率が脚部 > 柱)ときだけ: 張り出しは硬いキャップが軟層の上に持ち出される
!   ことなので、同じ材料の斜面(倍率が等しい)では働かない(働かせると急な斜面の
!   全段が自分の脚部の侵食で崩れ続け、斜面全体が斜路になる = 試行の記録)。
!   実際のキャップは面の高さではなく下の軟層の削り込み(張り出し)で落ちるので、
!   H_c を面の高さに合わせる較正が要らなくなり、後退速度 ≈ 脚部の岩盤の侵食速度 ×
!   Δx/u_c が崖錐の除去に律速される。u は更新をまたぐ状態なので私有 save に含める
!   (col の後ろ)。
!   海セル(sw > 0)への崩落: 供給側が陸、受け手が海セルのエッジも対象にする
!   (海セルが供給側になることはない)。apply_edge_flux は海セルの z を更新しない
!   ので、落下分は系外へ出る(海食崖の崩落 = 崖錐が波で除去される極限。乾式侵食の
!   「splash exported」と同型)。排出量は台帳 vsea に積んで dispose で報告する。
!   窓版の最低点には海セルの z(海底)も入る(海底が深いと自由面の高さに水面下の
!   分が加わる。海面を自由面の下端にしたいなら海セルの z を海面に置く)。
!   流量は calc_repose と同じく独自の 2 ループで wrk%q に書き(全成分上書き、
!   x<=0 の近傍へ向く面スロットも 0)、apply_edge_flux(供給量制限 → 発散 →
!   z・sd の共動更新)で適用する。ht の収支は apply の発散と同じ式(風上の
!   fdon を乗じたエッジ流量)で求め、流出は ht から(0 でクランプ)、流入は
!   ht へ積む。1 エッジ・1 更新の変動は fluv_dzmax で頭打ち(流量段階 =
!   保存則を保つ)。状態 ht は帯±ハロ(更新は自帯、末尾で par_halo_cell)。
!   私有 save geomorph_rockfall.dat(契約 5。m_restart の restart_write_cell。§83)。
!   無効時は配列未確保・呼び出しなし(ゼロコスト)。
!======================================================================
submodule(m_geomorph) m_geomorph_rockfall
  use m_parallel, only : par_info, par_warn, par_stop, dcp, is_root, par_halo_cell
  use m_swflow_enc, only : chn
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  use m_util, only : itoa, rtoa
  implicit none

contains

!----------------------------------------------------------------------
module subroutine init_rockfall(gm, p, g, s, list)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_list_geomorph), intent(in) :: list
  real :: phi, tr, lc
  real, parameter :: deg = acos(-1.0) / 180.0
  integer :: n, t, di
  character(len=40) :: cl

  ! 限界高さは構造的な量(岩体の強度)で既定を置かない
  if (list%rf_hc <= 0.0) then
    call par_stop("list_geomorph: f_rockfall=1 requires rf_hc > 0 (critical free-face height, m)")
  end if
  gm%rf%hc = list%rf_hc
  ! 崖錐の安息角の既定 35°(岩屑の崖錐 30〜40° の中央)
  phi = gm_param("rf_phi", list%rf_phi, 35.0, " deg")
  if (phi <= 0.0 .or. phi >= 90.0) call par_stop("list_geomorph: rf_phi must be in (0,90) deg")
  gm%rf%tanphi = tan(phi * deg)
  if (list%rf_relax <= 0.0 .or. list%rf_relax > 1.0) call par_stop("list_geomorph: rf_relax must be in (0,1]")
  gm%rf%relax = list%rf_relax
  ! 崖錐の侵食性の倍率(既定 0.3)。0 は許さない: 微量の崖錐が乗ったセルが永久に
  ! 不侵食になり、崖錐の再移動で散らばった微量が斜面全体を止める(試行で検出)
  if (list%rf_ftalus < 0.0) call par_stop("list_geomorph: rf_ftalus must be >= 0 (0 = default 0.3)")
  gm%rf%ftalus = gm_param("rf_ftalus", list%rf_ftalus, 0.3, "")
  ! 崖錐が動く最小厚さの既定 0.01 m(これより薄い崖錐はその場に留まる)
  gm%rf%hmin = gm_param("rf_hmin", list%rf_hmin, 0.01, " m")
  ! 自由面の高さを斜面の向きによらず測る(rf_iso。§197): 2(既定)= 窓版は半径 r_c の円板の中の
  ! 落差(円板の中のセルと、円の上を補間で読んだ点。§197.11)、隣接版は限界高さをエッジの長さに
  ! 比例させる。1 = 窓版は窓のセルへの落差を min(1, r_c/d) で重み付け、隣接版は 2 と同じ。
  ! 0 = 従来(正方形の窓・隣接セルの段差)
  if (list%rf_iso < 0 .or. list%rf_iso > 2) call par_stop("list_geomorph: rf_iso must be 0, 1 or 2")
  gm%rf%iso = (list%rf_iso > 0)
  gm%rf%circ = (list%rf_iso == 2)
  ! 自由面の高さの窓(0 = 隣接セル間の段差)
  if (list%rf_rc < 0.0) call par_stop("list_geomorph: rf_rc must be >= 0")
  gm%rf%npass = 0
  if (list%rf_rc > 0.0) then
    if (gm%rf%iso) then
      ! 等方の窓は半幅を切り上げる: 軸方向にも距離 r_c 以上のセルが窓に入るように
      ! (四捨五入では r_c = 1.4 Δx の半幅 1 の窓で軸方向の落差が Δx までしか測れず、
      ! 向きの偏りが戻る。§197.3)
      gm%rf%npass = max(1, ceiling(list%rf_rc / min(g%dx, g%dy) - 1.0e-6))
    else
      gm%rf%npass = max(1, nint(list%rf_rc / min(g%dx, g%dy)))
    end if
    allocate(gm%rf%zmin(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(gm%rf%zt(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
    if (gm%rf%iso) then
      ! 等方の窓: 行送りの作業面 2 枚と重みの表(列のずれ di、行のずれ t)
      n = gm%rf%npass
      allocate(gm%rf%up(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      allocate(gm%rf%dn(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
      allocate(gm%rf%wtab(-n:n, 0:n), source = 0.0)
      allocate(gm%rf%nw(0:n), source = n)
      if (gm%rf%circ) then
        ! 円板: 中のセル(距離 r_c 以下)の落差はそのまま(重み 1)、外のセルは読まない
        do t = 0, n
          gm%rf%nw(t) = -1
          do di = 0, n
            if ((di * g%dx)**2 + (t * g%dy)**2 <= (list%rf_rc * (1.0 + 1.0e-6))**2) gm%rf%nw(t) = di
          end do
          do di = -gm%rf%nw(t), gm%rf%nw(t)
            gm%rf%wtab(di,t) = 1.0
          end do
        end do
        gm%rf%wtab(0,0) = 0.0
        call circle_points(gm, g, list%rf_rc, n)
        allocate(gm%rf%upp(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
        allocate(gm%rf%dnp(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
        call par_info("geomorph: rockfall free-face height within r_c = " // rtoa(list%rf_rc) &
                      // " m, isotropic disc (drops to the cells within r_c and to " // itoa(size(gm%rf%cs_s)) &
                      // " points on the circle of radius r_c, bilinearly interpolated)")
      else
        do t = 0, n
          do di = -n, n
            if (di == 0 .and. t == 0) cycle
            gm%rf%wtab(di,t) = min(1.0, list%rf_rc / sqrt((di * g%dx)**2 + (t * g%dy)**2))
          end do
        end do
        call par_info("geomorph: rockfall free-face height within r_c = " // rtoa(list%rf_rc) &
                      // " m, isotropic (drops to the cells of a " // itoa(2*n + 1) // " x " // itoa(2*n + 1) &
                      // " window weighted by min(1, r_c/d))")
      end if
    else
      call par_info("geomorph: rockfall free-face height over a window of " // itoa(2*gm%rf%npass + 1) &
                    // " x " // itoa(2*gm%rf%npass + 1) // " cells (half-width " // itoa(gm%rf%npass) &
                    // ", rf_rc = " // rtoa(list%rf_rc) // " m)")
    end if
  end if
  ! 崖錐に支えられた面(rf_fface >= 0。窓版が前提)
  gm%rf%face = (list%rf_fface >= 0.0)
  if (gm%rf%face) then
    if (gm%rf%npass <= 0) call par_stop("list_geomorph: rf_fface >= 0 requires rf_rc > 0 (window)")
    gm%rf%fface = list%rf_fface
    allocate(gm%rf%col(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(gm%rf%colt(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
    allocate(gm%rf%sup(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    call par_info("geomorph: rockfall talus-supported faces on (face erodibility x" // rtoa(gm%rf%fface) &
                  // "; column collapse at the top of the face)")
  end if
  ! 張り出しによる崩落(rf_uc > 0。支え方式が前提)
  if (list%rf_uc > 0.0) then
    if (.not. gm%rf%face) call par_stop("list_geomorph: rf_uc > 0 requires rf_fface >= 0 (supported faces)")
    if (gm%snst <= 0) call par_stop("list_geomorph: rf_uc > 0 requires spl_strata (the undercut needs a softer foot)")
    gm%rf%uc = list%rf_uc
    allocate(gm%rf%u(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
    allocate(gm%rf%ftf(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 0.0)
    call par_info("geomorph: rockfall undercut collapse on (critical undercut u_c = " // rtoa(gm%rf%uc) // " m)")
  end if
  ! 基岩の崩落(rf_bedrock = 1): 供給側に sd <= 0 の基岩も許し、供給量制限を使わない専用の
  ! 適用(apply_bedrock)で移す。0 = 従来(sd > 0 のセルだけが崩れる。§84.14 の規約)
  if (list%rf_bedrock < 0 .or. list%rf_bedrock > 1) call par_stop("list_geomorph: rf_bedrock must be 0 or 1")
  gm%rf%bedrock = (list%rf_bedrock > 0)
  if (gm%rf%bedrock) then
    call par_info("geomorph: rockfall of bedrock on (cells with sd <= 0 collapse too; no supply limit)")
  end if
  ! 河岸モード(rf_bank = 1。§84.17): 水面下の段は崩落の対象外、崖錐は掃流砂・側岸侵食・
  ! 安息角崩落の流出でも減る(崩落土塊の搬出)、定着で H_c を上げる
  if (list%rf_bank < 0 .or. list%rf_bank > 1) call par_stop("list_geomorph: rf_bank must be 0 or 1")
  gm%rf%bank = (list%rf_bank > 0)
  if (gm%rf%bank) then
    call par_info("geomorph: rockfall bank mode on (subaerial faces only; talus removed by bed load" &
                  // trim(merge("; H_c raised by fixation)", ")                        ", gm%f_fixation > 0)))
  end if
  ! fluvial・repose なしでも動けるように dzmax・共有スクラッチ・供給量制限係数を整える
  if (gm%dzmax <= 0.0) then
    if (list%fluv_dzmax <= 0.0) call par_stop("list_geomorph: fluv_dzmax must be > 0")
    gm%dzmax = list%fluv_dzmax
  end if
  call require_work(gm, g)
  if (.not. allocated(gm%flv%fdon)) then
    allocate(gm%flv%fdon(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)
  end if
  gm%rf%dist(1) = sqrt(g%dx**2 + g%dy**2)
  gm%rf%dist(2) = g%dy
  gm%rf%dist(3) = gm%rf%dist(1)
  gm%rf%dist(4) = g%dx
  gm%rf%area = g%dx * g%dy
  ! 限界高さのエッジの倍率: rf_iso = 1・2 ではエッジの長さに比例(隣接版の限界勾配 H_c/min(Δx,Δy) が
  ! 軸方向と対角方向で一致する。支え方式の面の頂の判定も同じ倍率)。従来は 1
  gm%rf%wd(:) = 1.0
  if (gm%rf%iso) then
    gm%rf%wd(:) = gm%rf%dist(:) / min(g%dx, g%dy)
    if (gm%rf%npass <= 0) then
      call par_info("geomorph: rockfall critical height scaled by the edge length, isotropic (diagonal H_c x " &
                    // rtoa(gm%rf%wd(1)) // ")")
    end if
  end if
  call par_info("geomorph: rockfall on (H_c = " // rtoa(list%rf_hc) // " m, talus phi = " // rtoa(phi) &
                // " deg, relax = " // rtoa(list%rf_relax) // ", talus erodibility x" // rtoa(gm%rf%ftalus) // ")")
  ! 安息角崩落と組むときの注意(§197.10): 安息角崩落(f_repose)は、土層のある斜面(供給側 sd > 0)の
  ! 隣のセルとの段差を tanφ_r·d より大きく保たないので、崩落の限界勾配が tanφ_r 以上だと、そこでは
  ! 崩落がほとんど起きない(始めから限界を超えている段と、安息角崩落が緩めるより速く削られる段を除く)。
  ! 限界勾配は隣接版で H_c/min(Δx, Δy)(従来の測り方では対角の段差を H_c と比べるので H_c/√(Δx² + Δy²))、
  ! 窓版で H_c/r_c(従来の測り方では正方形の窓の隅までの距離)。窓版と支え方式は崖錐の安息角より急な
  ! エッジしか動かさないので、φ_r ≤ φ_t なら H_c によらない。張り出し(rf_uc)は脚部の削り込みでも、
  ! 基岩の崩落(rf_bedrock)は安息角崩落が動かさない基岩(sd <= 0)と薄い土層の下の段でも起きるので
  ! 調べない。設定の警告なので rank 0 だけが出す(結果は変えない)
  if (gm%f_repose > 0 .and. gm%rf%uc <= 0.0 .and. .not. gm%rf%bedrock) then
    tr = gm%bnk%tanphi
    if (gm%rf%npass > 0) then
      if (gm%rf%iso) then
        lc = list%rf_rc; cl = "rf_rc"
      else
        lc = gm%rf%npass * sqrt(g%dx**2 + g%dy**2); cl = "the distance to the window corner"
      end if
    else if (gm%rf%iso) then
      lc = min(g%dx, g%dy); cl = "min(dx, dy)"
    else
      lc = sqrt(g%dx**2 + g%dy**2); cl = "the cell diagonal"
    end if
    if (gm%rf%npass > 0 .and. tr <= gm%rf%tanphi) then
      if (is_root) call par_warn("geomorph: rockfall with a window (rf_rc > 0) moves only edges steeper than " &
                                 // "the talus angle rf_phi = " // rtoa(phi) // " deg, but avalanching (f_repose) " &
                                 // "keeps slopes with soil at repose_phi = " // rtoa(atan(tr) / deg) // " deg or " &
                                 // "gentler, so rockfall hardly occurs on them (only at steps steeper from the " &
                                 // "start or cut faster than avalanching relaxes them; see developer.md sec.197.10)")
    else if (gm%rf%hc >= tr * lc) then
      if (is_root) call par_warn("geomorph: rf_hc = " // rtoa(gm%rf%hc) // " m is not below tan(repose_phi) x " &
                                 // trim(cl) // " = " // rtoa(tr * lc) // " m, the largest drop that avalanching " &
                                 // "(f_repose, repose_phi = " // rtoa(atan(tr) / deg) // " deg) leaves on slopes " &
                                 // "with soil, so rockfall hardly occurs on them (only at steps higher from the " &
                                 // "start or cut faster than avalanching relaxes them; see developer.md sec.197.10)")
    end if
  end if

  ! --- 状態(有効時のみ確保 = 無効時ゼロコスト) ---
  if (.not. allocated(s%ht)) allocate(s%ht(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  if (p%f_state_restore > 0) call restore_rockfall(gm, p, g, s)
end subroutine


!----------------------------------------------------------------------
! 窓内の最低標高(npass 回の 3×3 min フィルタ。各パスの後にハロ交換 = パス数は
!   namelist 由来の静的量で全ランク同一 = collective 安全。無効な近傍は飛ばす)
!----------------------------------------------------------------------
subroutine window_min(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, k, in, jn, n
  real :: zm

  gm%rf%zmin(:, dcp%jsh:dcp%jeh) = s%z(:, dcp%jsh:dcp%jeh)
  do n = 1, gm%rf%npass
    !$omp parallel do schedule(static) private(i, j, k, in, jn, zm) &
    !$omp   default(none) shared(dcp, gm, g)
    do j = dcp%js, dcp%je
      gm%rf%zt(:, j) = gm%rf%zmin(:, j)
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        zm = gm%rf%zmin(i,j)
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (in < 1 .or. in > g%nx) cycle
          if (g%x(in,jn) <= 0) cycle
          zm = min(zm, gm%rf%zmin(in,jn))
        end do
        gm%rf%zt(i,j) = zm
      end do
    end do
    !$omp end parallel do
    gm%rf%zmin(:, dcp%js:dcp%je) = gm%rf%zt(:, dcp%js:dcp%je)
    call par_halo_cell(gm%rf%zmin)
  end do
end subroutine


!----------------------------------------------------------------------
! 円の上の読み点の表(rf_iso = 2。§197.11。init で 1 回): 半径 r_c の円の上に等間隔の向きで
!   N = 8·max(4, n) 点(n = 窓の半幅。円の上の間隔は約 0.79 min(Δx, Δy) 以下、平面の斜面で測り落とす
!   落差は 1 − cos(π/N) ≤ 0.5 %)を置き、双一次補間の列・行と重みを、読む行送りの回数 t の順に表にする。
!   向きは 8 分円の対称を厳密に保つ(45° より先は余角の sin・cos を入れ替え、象限へは符号と入れ替えで
!   回す)。軸の向きの点は cos = 1・sin = 0 で、格子点に乗れば補間なしでその点を読む
!----------------------------------------------------------------------
subroutine circle_points(gm, g, rc, n)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: rc                           ! 円の半径 r_c (m)
  integer, intent(in) :: n                         ! 窓の半幅(行送りの回数の上限)
  real, parameter :: pi = acos(-1.0)
  integer :: np, nq, k, q, m, t, c, i0
  real :: cs, sn, ox, oy, a, f
  integer, allocatable :: kt(:), ks(:), ki(:)
  real, allocatable :: kfx(:), kfy(:)

  np = 8 * max(4, n)
  nq = np / 4
  allocate(kt(np), ks(np), ki(np), kfx(np), kfy(np))
  do k = 0, np - 1
    q = k / nq
    m = mod(k, nq)
    if (2 * m == nq) then
      cs = sqrt(0.5)
      sn = cs
    else if (2 * m < nq) then
      cs = cos(2.0 * pi * m / np)
      sn = sin(2.0 * pi * m / np)
    else
      cs = sin(2.0 * pi * (nq - m) / np)
      sn = cos(2.0 * pi * (nq - m) / np)
    end if
    select case (q)
    case (1)
      ox = -sn
      oy = cs
    case (2)
      ox = -cs
      oy = -sn
    case (3)
      ox = sn
      oy = -cs
    case default
      ox = cs
      oy = sn
    end select
    ! セル単位のずれ(格子点の近くは格子点に寄せる = 丸めの端数で隣のセルを読まない)
    ox = rc * ox / g%dx
    oy = rc * oy / g%dy
    if (abs(ox - nint(ox)) < 1.0e-5) ox = real(nint(ox))
    if (abs(oy - nint(oy)) < 1.0e-5) oy = real(nint(oy))
    ! 列: 左の列 i0 と右の列の重み(0 なら左の列だけ)
    i0 = floor(ox)
    ki(k+1) = i0
    kfx(k+1) = ox - i0
    ! 行: 中心の行(oy = 0。t = 0)、行 t だけ(|oy| = t)、行 t − 1 と t(t − 1 < |oy| < t。近い行の
    ! 重みは t − |oy|)
    a = abs(oy)
    t = floor(a)
    f = a - t
    if (a == 0.0) then
      ks(k+1) = 0
      kt(k+1) = 0
      kfy(k+1) = 0.0
    else
      ks(k+1) = merge(1, -1, oy > 0.0)
      if (f == 0.0) then
        kt(k+1) = t
        kfy(k+1) = 0.0
      else
        kt(k+1) = t + 1
        kfy(k+1) = 1.0 - f
      end if
    end if
    if (kt(k+1) > n) call par_stop("geomorph: rockfall circle point beyond the window (internal error)")
  end do
  allocate(gm%rf%cs_k(-1:n), gm%rf%cs_s(np), gm%rf%cs_i(np), gm%rf%cs_fx(np), gm%rf%cs_fy(np))
  gm%rf%cs_k(-1) = 0
  c = 0
  do t = 0, n
    do k = 1, np
      if (kt(k) /= t) cycle
      c = c + 1
      gm%rf%cs_s(c) = ks(k)
      gm%rf%cs_i(c) = ki(k)
      gm%rf%cs_fx(c) = kfx(k)
      gm%rf%cs_fy(c) = kfy(k)
    end do
    gm%rf%cs_k(t) = c
  end do
end subroutine


!----------------------------------------------------------------------
! 等方の窓(rf_iso = 1・2 の窓版。§197): rf_iso = 1 は自由面の高さ H_w を、(2n + 1) × (2n + 1) セルの窓
!   (n = ⌈r_c/min(Δx, Δy)⌉)のセル m について (z_c − z_m)·min(1, r_c/d_m) の最大で測る
!   (d_m = 中心間距離)。r_c より遠いセルは、そのセルまでの勾配で距離 r_c に換算した
!   落差になる(= 半径 r_c の円の上での落差を窓のセルの方向で測る)。平面の斜面では
!   H_w = 勾配 × r_c × h(θ)(h ≤ 1)で、限界勾配の向きによる違い(1/h − 1 の最大。
!   軸と対角の間の向き)は n = 1 で 8.2 %、n = 2 で 2.7 %、n = 3 で 1.3 %、n ≥ 4 で
!   1 % 未満(従来の窓の最低点では軸と対角で 41 %)。
!   行のずれ t = 1..n は、行送りの作業面 up(行 j に z(j − t))・dn(z(j + t))を 1 行ずつ送って
!   読む(送りの前にハロ交換。回数は namelist 由来の静的量で全ランク同一 = collective 安全。
!   ハロ 2 行のまま任意の n に届く)。無効なセルと域外は番兵(大きな正の値)で落差が負になり、
!   最大に入らない。結果は zmin = z − H_w として返す(呼び出し側の判定は従来版と共通)
!   円板(rf_iso = 2。§197.11): H_w を半径 r_c の円板の中の最大の落差にする。円板の中のセル(d ≤ r_c)の
!   落差はそのまま(nw(t) が行ごとの列の半幅、wtab = 1)、外のセルは読まず、円の上の N 点(circle_points)の
!   落差を、z の双一次補間で読む(格子点を結ぶ双一次の面の円板の中の最低点は、格子点か円の上にある)。
!   行 t − 1 と t にまたがる点は、行送りの前の作業面(upp・dnp)と送った後の作業面から読む。補間に使う
!   セルのどれかが無効・域外なら番兵で落差が負になり、その点は最大に入らない
!----------------------------------------------------------------------
subroutine window_iso(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real, parameter :: big = 1.0e30                  ! 無効なセル・域外の番兵
  integer :: i, j, t, di, n, i1, i2, j1, j2, m, k, ia, ib
  real :: zc, h, fx, fy, v
  logical :: circ

  n = gm%rf%npass
  circ = gm%rf%circ
  i1 = max(1, dcp%ish)                             ! 窓が読む列(確保範囲と域の内側)
  i2 = min(g%nx, dcp%ieh)
  ! 行送りの作業面: 自帯の有効セルは z、それ以外(無効・域外・ハロ)は番兵
  gm%rf%up(:, :) = big
  !$omp parallel do schedule(static) private(i, j) default(none) shared(dcp, gm, g, s, i1, i2)
  do j = dcp%js, dcp%je
    do i = i1, i2
      if (g%x(i,j) > 0) gm%rf%up(i,j) = s%z(i,j)
    end do
  end do
  !$omp end parallel do
  gm%rf%dn(:, :) = gm%rf%up(:, :)
  ! 行のずれ 0。H_w は zmin の帯に積み、末尾で z − H_w に直す(無効なセルは 0 = zmin は z)
  !$omp parallel do schedule(static) private(i, j, di, zc, h, m, k, ia, ib, fx, v) &
  !$omp   default(none) shared(dcp, gm, g, s, i1, i2, circ)
  do j = dcp%js, dcp%je
    gm%rf%zmin(:, j) = 0.0
    m = gm%rf%nw(0)
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      zc = s%z(i,j)
      h = 0.0
      do di = max(-m, i1 - i), min(m, i2 - i)
        h = max(h, (zc - gm%rf%up(i+di,j)) * gm%rf%wtab(di,0))
      end do
      if (circ) then
        ! 円の上の点(中心の行。列の補間だけ)
        do k = 1, gm%rf%cs_k(0)
          ia = i + gm%rf%cs_i(k)
          fx = gm%rf%cs_fx(k)
          ib = ia
          if (fx > 0.0) ib = ia + 1
          if (ia < i1 .or. ib > i2) cycle
          v = gm%rf%up(ia,j) * (1.0 - fx) + gm%rf%up(ib,j) * fx
          h = max(h, zc - v)
        end do
      end if
      gm%rf%zmin(i,j) = h
    end do
  end do
  !$omp end parallel do
  do t = 1, n
    call par_halo_cell(gm%rf%up)
    call par_halo_cell(gm%rf%dn)
    if (circ) then
      ! 送る前の行(行 j に z(j ∓ (t − 1)))を、行 t − 1 と t にまたがる円の上の点のために残す
      gm%rf%upp(:, dcp%js:dcp%je) = gm%rf%up(:, dcp%js:dcp%je)
      gm%rf%dnp(:, dcp%js:dcp%je) = gm%rf%dn(:, dcp%js:dcp%je)
    end if
    ! 1 行送る: up(:, j) ← up(:, j − 1)(= z(j − t))、dn(:, j) ← dn(:, j + 1)(= z(j + t))。
    ! 確保範囲の端(= 全域の端。js = jsh は js = 1、je = jeh は je = ny)では、
    ! 域外から送り込む行を番兵にする
    if (dcp%js <= dcp%je) then
      j1 = max(dcp%js, dcp%jsh + 1)
      gm%rf%up(:, j1:dcp%je) = gm%rf%up(:, j1-1:dcp%je-1)
      if (j1 > dcp%js) gm%rf%up(:, dcp%js) = big
      j2 = min(dcp%je, dcp%jeh - 1)
      gm%rf%dn(:, dcp%js:j2) = gm%rf%dn(:, dcp%js+1:j2+1)
      if (j2 < dcp%je) gm%rf%dn(:, dcp%je) = big
    end if
    !$omp parallel do schedule(static) private(i, j, di, zc, h, m, k, ia, ib, fx, fy, v) &
    !$omp   default(none) shared(dcp, gm, g, s, t, i1, i2, circ)
    do j = dcp%js, dcp%je
      m = gm%rf%nw(t)
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        zc = s%z(i,j)
        h = gm%rf%zmin(i,j)
        do di = max(-m, i1 - i), min(m, i2 - i)
          h = max(h, (zc - gm%rf%up(i+di,j)) * gm%rf%wtab(di,t), &
                     (zc - gm%rf%dn(i+di,j)) * gm%rf%wtab(di,t))
        end do
        if (circ) then
          ! 円の上の点で、行 t だけ(cs_fy = 0)か行 t − 1 と t にまたがるもの(上の側は up・upp、下の側は dn・dnp)
          do k = gm%rf%cs_k(t-1) + 1, gm%rf%cs_k(t)
            ia = i + gm%rf%cs_i(k)
            fx = gm%rf%cs_fx(k)
            ib = ia
            if (fx > 0.0) ib = ia + 1
            if (ia < i1 .or. ib > i2) cycle
            fy = gm%rf%cs_fy(k)
            if (gm%rf%cs_s(k) < 0) then
              v = (gm%rf%up(ia,j) * (1.0 - fx) + gm%rf%up(ib,j) * fx) * (1.0 - fy) &
                + (gm%rf%upp(ia,j) * (1.0 - fx) + gm%rf%upp(ib,j) * fx) * fy
            else
              v = (gm%rf%dn(ia,j) * (1.0 - fx) + gm%rf%dn(ib,j) * fx) * (1.0 - fy) &
                + (gm%rf%dnp(ia,j) * (1.0 - fx) + gm%rf%dnp(ib,j) * fx) * fy
            end if
            h = max(h, zc - v)
          end do
        end if
        gm%rf%zmin(i,j) = h
      end do
    end do
    !$omp end parallel do
  end do
  !$omp parallel do schedule(static) private(j) default(none) shared(dcp, gm, s)
  do j = dcp%js, dcp%je
    gm%rf%zmin(:, j) = s%z(:, j) - gm%rf%zmin(:, j)
  end do
  !$omp end parallel do
  call par_halo_cell(gm%rf%zmin)
end subroutine


!----------------------------------------------------------------------
! 支えられた面のフラグ sup(0/1): 安息角より急な落差の先(脚部)が崖錐 ht >= h_min に
!   覆われた(または崩落中の柱である)陸セル。calc_rockfall の末尾(と restore)で更新し、次の更新の eval_splash
!   が読む(1 更新の遅れ)。判定は全ランク同一 = ハロ交換は collective 安全
!----------------------------------------------------------------------
subroutine face_support(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, k, in, jn
  real :: dz, lim
  logical :: und

  und = (gm%rf%uc > 0.0)
  !$omp parallel do schedule(static) private(i, j, k, in, jn, dz, lim) &
  !$omp   default(none) shared(dcp, gm, und, g, s)
  do j = dcp%js, dcp%je
    gm%rf%sup(:, j) = 0.0
    if (und) gm%rf%ftf(:, j) = 0.0
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (in < 1 .or. in > g%nx) cycle
        if (g%x(in,jn) <= 0) cycle
        dz = s%z(i,j) - s%z(in,jn)
        lim = gm%rf%tanphi * gm%rf%dist(ke(k))
        if (dz > lim) then
          ! 脚部 = 崖錐に覆われたセル、または崩落中の柱(通過中の岩屑)
          if (s%ht(in,jn) >= gm%rf%hmin .or. gm%rf%col(in,jn) > 0.5) gm%rf%sup(i,j) = 1.0
        else if (-dz > lim) then
          ! 自身が脚部(上に安息角より急な段がある)= 張り出し量 u を積む対象
          if (und) gm%rf%ftf(i,j) = 1.0
        end if
      end do
    end do
  end do
  !$omp end parallel do
  call par_halo_cell(gm%rf%sup)
end subroutine


!----------------------------------------------------------------------
! 崩落中の柱のフラグ col(0/1)の更新(calc_rockfall の冒頭。z・ht・zmin は時刻 n):
!   継続: 崩落中の柱は、安息角より急な落差がまだあれば続け、なければ終わる。
!   開始: 面の頂(上に H_c より高い段がない陸セル。乾式侵食で丸まった肩も含む)で、
!         窓内落差 H_w > H_c、かつ安息角より急な落差の先に崩落中でないセルがあるもの
!         (前回のフラグで判定 = 評価順に依存しない。崩落中の柱を脚にする柱は待つ =
!         面は 1 柱ずつ後退し、柱の連鎖で斜路にならない)。
!   判定は全ランク同一 = ハロ交換は collective 安全
!----------------------------------------------------------------------
subroutine face_start(gm, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, k, in, jn, nund
  real :: dz, lim, umax, fc
  logical :: steep, top, foot, und

  und = (gm%rf%uc > 0.0)
  if (und) call par_halo_cell(gm%rf%u)        ! apply_splash が帯で更新した u を近傍参照する
  nund = 0
  !$omp parallel do schedule(static) reduction(+: nund) &
  !$omp   private(i, j, k, in, jn, dz, lim, umax, fc, steep, top, foot) &
  !$omp   default(none) shared(dcp, gm, g, s, und)
  do j = dcp%js, dcp%je
    gm%rf%colt(:, j) = 0.0
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (.not. gm%rf%bedrock .and. s%sd(i,j) <= 0.0) cycle
      steep = .false.
      top = .true.
      foot = .false.
      umax = 0.0
      fc = 0.0
      if (und) fc = strata_factor(gm, s%z(i,j))
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (in < 1 .or. in > g%nx) cycle
        if (g%x(in,jn) <= 0) cycle
        dz = s%z(i,j) - s%z(in,jn)
        lim = gm%rf%tanphi * gm%rf%dist(ke(k))
        if (dz > lim) then
          steep = .true.
          if (gm%rf%col(in,jn) < 0.5) then
            foot = .true.
            ! 張り出し: 脚部が柱より軟らかい(倍率が大きい)ときだけ数える
            if (und) then
              if (strata_factor(gm, s%z(in,jn)) > fc) umax = max(umax, gm%rf%u(in,jn))
            end if
          end if
        else if (-dz > gm%rf%hc * gm%rf%wd(ke(k))) then
          top = .false.                           ! H_c より高い段の脚(埋もれた棚)は始めない
                                                  ! (rf_iso = 1・2 では限界をエッジの長さに比例)
        end if
      end do
      if (gm%rf%col(i,j) > 0.5) then
        if (steep) gm%rf%colt(i,j) = 1.0      ! 安息角以内に収まったら終わる
      else if (top .and. foot) then
        if (s%z(i,j) - gm%rf%zmin(i,j) > gm%rf%hc) then
          gm%rf%colt(i,j) = 1.0
        else if (und) then
          ! 張り出し: 脚部(崩落中でない)の岩盤が u_c 以上削られていれば落ちる
          if (umax >= gm%rf%uc) then
            gm%rf%colt(i,j) = 1.0
            nund = nund + 1
          end if
        end if
      end if
    end do
  end do
  !$omp end parallel do
  gm%rf%nund = gm%rf%nund + nund
  gm%rf%col(:, dcp%js:dcp%je) = gm%rf%colt(:, dcp%js:dcp%je)
  call par_halo_cell(gm%rf%col)
end subroutine


!----------------------------------------------------------------------
! 地表標高 zc が属する層の侵食性倍率(eval_splash と同じ表引き。§48.5)
!----------------------------------------------------------------------
pure function strata_factor(gm, zc) result(fs)
  type(t_geomorph), intent(in) :: gm
  real, intent(in) :: zc
  real :: fs
  integer :: k
  fs = 1.0
  do k = 1, gm%snst
    if (zc >= gm%sstz(k)) fs = gm%sstf(k)
  end do
end function


!----------------------------------------------------------------------
! 崩落と崖錐の移動(独立の 2 ループ。z・sd・ht のハロは呼び出し側が最新化済み)
!----------------------------------------------------------------------
module subroutine calc_rockfall(gm, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k, in, jn, jt, id, jd, ir, jr, nrock, ntal, nclip
  real :: gq, dzc, drop, lim, exc, exct, dzm, vmove, vsea, qfac, hfac, hw, hc
  real :: qk, fd, dvi, dvo, winv
  logical :: okc, window, okn, tosea, ok

  window = (gm%rf%npass > 0)
  if (window) then
    if (gm%rf%iso) then
      call window_iso(gm, g, s)
    else
      call window_min(gm, g, s)
    end if
  end if
  if (gm%rf%face) call face_start(gm, g, s)
  nrock = 0
  ntal = 0
  nclip = 0
  vmove = 0.0
  vsea = 0.0
  ! 高さ差 → 固体流量の換算: 1 更新・1 エッジで relax·excess/2/8 の高さ
  qfac = gm%rf%relax * 0.5 / 8.0 * gm%rf%area / (dts * gm%poroi)
  hfac = gm%rf%relax * 0.5 / 8.0                 ! excess → 1 エッジの移動高さ
  ! je + 1 の行は帯の上の境のエッジ(隣のランクも自分の js の行として作る)のためにも回る。台帳は体積も数も
  ! 自帯の行(j <= je)だけで数え、ランクごとの値の和が逐次の値と一致するようにする(§84.22)
  jt = min(dcp%je + 1, dcp%jeh)
  !$omp parallel do schedule(static) reduction(+: nrock, ntal, nclip, vmove, vsea) &
  !$omp   private(i, j, k, in, jn, id, jd, ir, jr, okc, okn, tosea, ok, gq, dzc, drop, lim, exc, exct, dzm, hw, hc) &
  !$omp   default(none) shared(dcp, jt, g, s, gm, hfac, window, qfac)
  do j = dcp%js, jt
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      okc = (g%sw(i,j) <= 0)
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        gq = 0.0                                   ! 必ず上書き(書き手の契約)
        if (g%x(in,jn) > 0) then
          okn = (g%sw(in,jn) <= 0)
          ! 陸どうし、または供給側(高い側)が陸で受け手が海セル(海セルが供給側に
          ! なることはない)
          dzc = s%z(i,j) - s%z(in,jn)
          if (dzc > 0.0) then
            id = i; jd = j; ir = in; jr = jn
            ok = okc
          else
            id = in; jd = jn; ir = i; jr = j
            ok = okn
          end if
          tosea = ok .and. .not. (okc .and. okn)
          hc = gm%rf%hc
          if (ok .and. gm%rf%bank) then
            ! 河岸モード (a): 供給側の地盤が受け手の水面より低い(水面下の段 = 淵の壁)は
            ! 対象外。河岸面(受け手の水面より高い段)と乾いた段だけが崩れる
            if (s%z(id,jd) < s%z(ir,jr) + s%h(ir,jr)) ok = .false.
            ! (c) 定着(§84.6、§84.13): 供給側の定着度で限界高さを H_c (1 + c_τ,b a) に上げる
            if (gm%f_fixation > 0) then
              if (s%fx(id,jd) > 0.0) hc = hc * (1.0 + gm%fix%ctaub * s%fx(id,jd))
            end if
          end if
          if (ok) then
            drop = abs(dzc)
            ! 高い側(供給側)が非侵食(sd <= 0)なら動かない(§84.14 と同じ扱い)。
            ! 基岩の崩落(rf_bedrock)では基岩も供給側になる
            if (drop > 0.0 .and. (gm%rf%bedrock .or. s%sd(id,jd) > 0.0)) then
              exc = 0.0
              lim = gm%rf%tanphi * gm%rf%dist(k)
              if (gm%rf%face) then
                ! (1'') 柱の崩落(支え方式): 崩落中の柱(face_start)は、低い隣接のどれとも
                !       同じ高さになるまで落ちる(落差そのもの。最も低い隣接の高さ = 崖錐の
                !       上端の下まで)。1 エッジ・1 更新の移動高さは tanφ_t·dist/32 まで =
                !       受け手(崖錐の上端)が安息角で捌ける量に抑え、受け手の上に一時的な
                !       山ができて柱の残りが高止まりする(岩盤の斜路が残る)のを防ぐ
                if (gm%rf%col(id,jd) > 0.5) then
                  exc = min(drop, lim / (32.0 * hfac))
                  if (j <= dcp%je) nrock = nrock + 1
                end if
              else if (window) then
                ! (1') 崩落(窓): 供給側の窓内最低点との落差 H_w が限界 H_c を超え、かつこの
                !      エッジが崖錐の安息角より急なら、超過分(安息角超過を上限)
                if (drop > lim) then
                  hw = s%z(id,jd) - gm%rf%zmin(id,jd)
                  if (hw > hc) then
                    exc = min(hw - hc, drop - lim)
                    if (j <= dcp%je) nrock = nrock + 1
                  end if
                end if
              else
                ! (1) 崩落: 隣接セル間の段差(自由面の高さ)が限界 H_c·wd を超えた分(rf_iso = 1・2 では
                !     wd がエッジの長さに比例 = 限界勾配が軸方向と対角方向で一致。従来は wd = 1)
                if (drop > hc * gm%rf%wd(k)) then
                  exc = drop - hc * gm%rf%wd(k)
                  if (j <= dcp%je) nrock = nrock + 1
                end if
              end if
              ! (2) 崖錐の安息角: 供給側に h_min 以上の崖錐があれば tanφ_t·dist を超えた分
              !     (1 エッジの移動高さは崖錐の厚さの 1/8 まで = 崖錐の分だけ動く)
              if (s%ht(id,jd) >= gm%rf%hmin) then
                if (drop > lim) then
                  exct = min(drop - lim, s%ht(id,jd) / (8.0 * hfac))
                  if (exct > exc) then
                    exc = exct
                    if (j <= dcp%je) ntal = ntal + 1
                  end if
                end if
              end if
              if (exc > 0.0) then
                gq = sign(qfac * exc, dzc)         ! 高い側 → 低い側(c→n 正)
                dzm = hfac * exc
                if (dzm > gm%dzmax) then
                  gq = gq * (gm%dzmax / dzm)
                  dzm = gm%dzmax
                  if (j <= dcp%je) nclip = nclip + 1
                end if
                if (j <= dcp%je) then
                  vmove = vmove + dzm * gm%rf%area
                  if (tosea) vsea = vsea + dzm * gm%rf%area
                end if
              end if
            end if
          end if
        end if
        gm%wrk%q(k, i+die(k), j+dje(k)) = gq
      end do
      ! 域外(x<=0)に向く面スロットは 0(fluvial の開境界書き込みの残りを消す)
      do k = 5, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) gm%wrk%q(ke(k), i+die(k), j+dje(k)) = 0.0
      end do
    end do
  end do
  !$omp end parallel do
  gm%rf%nrock = gm%rf%nrock + nrock
  gm%rf%ntal = gm%rf%ntal + ntal
  gm%rf%nclip = gm%rf%nclip + nclip
  gm%rf%vmove = gm%rf%vmove + vmove
  gm%rf%vsea = gm%rf%vsea + vsea

  gm%rf%own = .true.                                   ! 自身の適用: 崖錐の収支は下で行う
  if (gm%f_bedmix > 0) then
    ! 混合粒径(段 2b。§123): 柱の上から取り去った組成で運び、z・sd・ht・組成・u をまとめて更新する
    call apply_rockfall_bmix(gm, g, s, dts)
  else if (gm%rf%bedrock) then
    ! 基岩の崩落: 供給量制限・岩盤床クリップのない専用の適用(z・sd・ht をまとめて更新)
    call apply_bedrock(gm, g, s, dts)
  else
    call apply_edge_flux(gm, g, s, dts)
  end if
  gm%rf%own = .false.

  ! --- 崖錐の収支: 発散と同じ式(風上の fdon を乗じたエッジ流量)で流出・流入を
  !     分けて集計し、流出は ht から(0 でクランプ)、流入は ht へ積む
  !     (基岩の崩落では apply_bedrock、混合粒径では apply_rockfall_bmix が済ませている)---
  if (.not. gm%rf%bedrock .and. gm%f_bedmix <= 0) then
  !$omp parallel do schedule(static) private(i, j, k, in, jn, qk, fd, dvi, dvo, winv) &
  !$omp   default(none) shared(dcp, g, gm, chn, s, dts)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dvi = 0.0
      dvo = 0.0
      do k = 1, 8
        qk = gm%wrk%q(ke(k), i+die(k), j+dje(k))
        fd = 1.0
        if (sign_e(k) * qk > 0.0) then
          fd = gm%flv%fdon(i,j)
          dvo = dvo + sign_e(k) * (qk * fd)
        else if (sign_e(k) * qk < 0.0) then
          in = i + din(k)
          jn = j + djn(k)
          if (g%x(in,jn) > 0) fd = gm%flv%fdon(in,jn)
          dvi = dvi - sign_e(k) * (qk * fd)
        end if
      end do
      if (dvi > 0.0 .or. dvo > 0.0) then
        winv = 1.0
        if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
        s%ht(i,j) = max(s%ht(i,j) - dvo * dts * gm%wrk%ainv * winv * gm%poroi, 0.0) &
                    + dvi * dts * gm%wrk%ainv * winv * gm%poroi
      end if
      ! 張り出し量 u は、岩屑が到着した(埋没)か、自身が崩落中の柱なら 0 に戻す
      if (gm%rf%uc > 0.0) then
        if (dvi > 0.0 .or. gm%rf%col(i,j) > 0.5) gm%rf%u(i,j) = 0.0
      end if
    end do
  end do
  !$omp end parallel do
  end if
  call par_halo_cell(s%ht)
  if (gm%rf%face) then
    ! 支え・脚部のフラグは近傍の z を読む: apply_edge_flux が自帯で更新した z のハロを
    ! 先に最新化する(怠ると帯界面のフラグがランク数に依存する。張り出し版 np = 4 の実バグ)
    call par_halo_cell(s%z)
    call face_support(gm, g, s)
  end if
end subroutine


!----------------------------------------------------------------------
! 基岩の崩落の適用(rf_bedrock = 1。apply_edge_flux の代わり):
!   発散 dv8 は apply_edge_flux のループ 2 と同じ式(fdon = 1 なので q*1.0 = q。
!   供給量制限が発動しない構成では z がビット一致する = test/rockfall 基岩版の検定)。
!   供給側は z を下げ、土層 sd と崖錐 ht は上から先に減る(0 でクランプ = 残りは基岩
!   z − sd から出る)。受け手は z・sd・ht を同じ量だけ積む(落下物は可動 = 以後は
!   崖錐の安息角・乾式侵食・掃流で動ける)。岩の体積は保存(かさは poroi 倍で、
!   apply_edge_flux と同じ換算)。海セルは受け手として更新しない(系外 = vsea)。
!   浸食で地下水容量が貯留を下回ったら超過分を地表水へ(apply_edge_flux と同じ)。
!----------------------------------------------------------------------
subroutine apply_bedrock(gm, g, s, dts)
  type(t_geomorph), intent(inout) :: gm
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  integer :: i, j, k
  real :: qk, dv8, dvi, dvo, winv, dz, hout, hin, cap, fx

  !$omp parallel do schedule(static) private(i, j, k, qk, dv8, dvi, dvo, winv, dz, hout, hin, cap, fx) &
  !$omp   default(none) shared(dcp, g, gm, chn, dts, s)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      dv8 = 0.0
      dvi = 0.0
      dvo = 0.0
      do k = 1, 8
        qk = gm%wrk%q(ke(k), i+die(k), j+dje(k))
        dv8 = dv8 + sign_e(k) * qk
        if (sign_e(k) * qk > 0.0) then
          dvo = dvo + sign_e(k) * qk
        else if (sign_e(k) * qk < 0.0) then
          dvi = dvi - sign_e(k) * qk
        end if
      end do
      if (dvi > 0.0 .or. dvo > 0.0) then
        winv = 1.0
        if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
        dz = -dv8 * dts * gm%wrk%ainv * winv * gm%poroi
        hout = dvo * dts * gm%wrk%ainv * winv * gm%poroi
        hin = dvi * dts * gm%wrk%ainv * winv * gm%poroi
        s%z(i,j) = s%z(i,j) + dz
        s%sd(i,j) = max(s%sd(i,j) - hout, 0.0) + hin
        s%ht(i,j) = max(s%ht(i,j) - hout, 0.0) + hin
        ! 細粒分の帳簿: 岩屑は粗粒として運ぶ(受け手の sf は増やさず、供給側は崩れた後の sd を
        ! 超える分だけ sf を減らす = その分も粗粒として運ばれる。§177.4)
        if (allocated(s%sf)) s%sf(i,j) = min(s%sf(i,j), s%sd(i,j))
        if (s%gw_active) then
          cap = s%sd(i,j) * g%sy0
          if (s%hg(i,j) > cap) then
            fx = s%hg(i,j) - cap
            s%hg(i,j) = cap
            if (sect_cell(s, i, j)) then
              call sect_add_vh(s, i, j, fx * gw_to_h(s, i, j))   ! σ は体積で(§26.2)
            else
              s%h(i,j) = s%h(i,j) + fx * gw_to_h(s, i, j)   ! 河道の平面へ(§26.1)
            end if
          end if
        end if
      end if
      ! 張り出し量 u は、岩屑が到着した(埋没)か、自身が崩落中の柱なら 0 に戻す
      if (gm%rf%uc > 0.0) then
        if (dvi > 0.0 .or. gm%rf%col(i,j) > 0.5) gm%rf%u(i,j) = 0.0
      end if
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
module subroutine dispose_rockfall(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  if (p%f_state_save > 0) call save_rockfall(gm, p, g, s)
  ! ランク局所の台帳
  call par_warn("geomorph: rockfall moved " // rtoa(gm%rf%vmove) // " m3 (bulk) over " &
                // itoa(gm%rf%nrock) // " free-face edge-updates and " // itoa(gm%rf%ntal) &
                // " talus edge-updates (dzmax clip " // itoa(gm%rf%nclip) // ")")
  if (gm%rf%vsea > 0.0) then
    call par_warn("geomorph: rockfall exported to sea cells = " // rtoa(gm%rf%vsea) // " m3 (bulk)")
  end if
  if (gm%rf%uc > 0.0) then
    call par_warn("geomorph: rockfall columns started by undercut = " // itoa(gm%rf%nund))
  end if
end subroutine


!----------------------------------------------------------------------
! 内部状態の保存・復元(モデル私有ファイル geomorph_rockfall.dat。契約5。§7)
!----------------------------------------------------------------------
subroutine save_rockfall(gm, p, g, s)
  type(t_geomorph), intent(in) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制
  if (gm%enabled) continue
  if (is_root) then
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/geomorph_rockfall.dat', form='unformatted', &
         status='replace')
  end if
  call restart_write_cell(un, s%ht)
  if (gm%rf%face) call restart_write_cell(un, gm%rf%col)   ! 崩落中の柱(支え方式のみ)
  if (gm%rf%uc > 0.0) call restart_write_cell(un, gm%rf%u)  ! 張り出し量(rf_uc > 0 のみ)
  if (is_root) close(un)
end subroutine


subroutine restore_rockfall(gm, p, g, s)
  type(t_geomorph), intent(inout) :: gm
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  character(:), allocatable :: fname
  logical :: found
  integer :: un
  if (g%initialized) continue  ! 引数未使用の警告を抑制
  if (gm%enabled) continue

  fname = trim(p%dir_save)//'/geomorph_rockfall.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("geomorph: rockfall state file not found (was f_rockfall enabled when saving): " &
                  // fname)
  end if
  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_cell(un, s%ht)
  if (gm%rf%face) call restart_read_cell(un, gm%rf%col)
  if (gm%rf%uc > 0.0) call restart_read_cell(un, gm%rf%u)
  if (is_root) close(un)
  call par_halo_cell(s%ht)
  ! 支え方式: 崩落中の柱と張り出し量は save から、支えられた面・脚部のフラグは
  ! 状態(z, ht)から再構成する(連続計算と同じ 1 更新遅れの値)
  if (gm%rf%face) then
    call par_halo_cell(gm%rf%col)
    if (gm%rf%uc > 0.0) call par_halo_cell(gm%rf%u)
    call face_support(gm, g, s)
  end if
end subroutine

end submodule
