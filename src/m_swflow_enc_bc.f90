submodule(m_swflow_enc) m_swflow_enc_bc
  ! 境界条件の適用層(m_swflow_enc_adv と同じ「親の私有状態への
  ! ホスト結合を活かしたコード分割」の submodule)。
  !   - bc_init      : 辺型・セル別面型 bt_cell・放射基準水位・流入区間の
  !                    開口幅を t_boundary から構築(init_weights の後に呼ぶ)
  !   - boundary_h   : 水深側の境界処理(ため池・降雨・湧き出し・水位規定)
  !   - boundary_uvmn: エッジ uv/mn1 への強制条件(辺境界・区間流入)
  !   - bc_open_face : continuous / restore_uvmn の枠外面の取り込み判定
  ! 設計の正本は developer.md §15。親の have_open_bc は bc_init が設定する。
  ! 親の重み(l8, mn2dh, n8x/y)・方位定数(din/dje 等)・t_enc_status は
  ! ホスト結合で参照する。dcp 等の use 経由の名前は nvfortran バグ回避の
  ! ため submodule 側で直接 use する(§13)
  use, intrinsic :: iso_fortran_env, only : r64 => real64
  use m_boundary, only : t_boundary, e_bc_wall, e_bc_outflow, e_bc_radiation, &
                         e_bc_neumann, e_bc_inflow, e_side_w, e_side_e, e_side_n, e_side_s, &
                         dam_operate, dam_sink, dam_draw, e_struct_dam
  use m_parallel, only : dcp, par_stop, par_allreduce_sumr, par_allreduce_maxi, par_image_row
  implicit none

  ! 境界条件の私有状態(f_bc_side, bt_cell, bc_eta_cell, infl_*)は親モジュールに置く
  ! (§13 の様式。文脈の付け替えの対象。構築は bc_init)
  ! 辺の法線方向の方位(W, E, N, S)
  integer, parameter :: kn_side(1:4) = [4, 5, 2, 7]
  ! 区間流入の配分に使う深さの上限(セルの水深の倍数。独自の設定値。§283.24)
  real, parameter :: infl_dcap = 1.5
  ! エッジ格納スロットの k 成分と符号(親の continuous と同じ写像)
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]

contains

!----------------------------------------------------------------------
! 境界条件の適用層の初期化(t_boundary からモジュール状態を構築)
!   開口幅の計算が親の l8 を使うため init_weights より後に呼ぶこと
!----------------------------------------------------------------------
module subroutine bc_init(p, g, b)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  integer :: ifl, ifl2, m, i, j, k, in, jn
  real :: cmax, ex, ey
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  ! 辺境界条件を写す(ホットループでの間接参照回避)
  bcs%f_bc_side = b%edge%btype
  bcs%have_open_bc = any(bcs%f_bc_side /= e_bc_wall) .or. (b%ninflow > 0)
  bcs%have_inflow = (b%ninflow > 0)
  bcs%have_neumann = any(bcs%f_bc_side == e_bc_neumann)
  bcs%adv_neumann = bcs%have_neumann .and. opt%f_advection_term > 0 .and. opt%f_advection_scheme >= 2
  if (any(bcs%f_bc_side == e_bc_radiation)) then
    ! 基準水位は m_boundary_set_etaref(m_state_init 直後)が確定済み
    if (.not. allocated(b%edge%eta_cell)) then
      call par_stop("swflow: reference water level for the radiation boundary is not set" &
                    //" (check the m_boundary_set_etaref wiring)")
    end if
    bcs%bc_eta_cell = b%edge%eta_cell
  end if

  ! 外縁面の型をセル別に構築する(辺の型を初期値とし、流入区間の
  ! 法線面を e_bc_inflow で上書き。bc_open_face が参照する)
  allocate(bcs%bt_cell(1:max(g%nx, g%ny), 1:4))
  bcs%bt_cell(:,e_side_w) = bcs%f_bc_side(e_side_w)
  bcs%bt_cell(:,e_side_e) = bcs%f_bc_side(e_side_e)
  bcs%bt_cell(:,e_side_n) = bcs%f_bc_side(e_side_n)
  bcs%bt_cell(:,e_side_s) = bcs%f_bc_side(e_side_s)
  if (bcs%have_neumann) call neumann_void_init(g)
  call river_exit_init(g)
  ! 外部データ付き放射境界(Flather)の添字表(登録済みなら。nesting_plan §15)
  call bc_ext_init(g, b)
  do ifl = 1, b%ninflow
    do m = 1, b%inflow(ifl)%ncell
      select case (b%inflow(ifl)%side(m))
        case (e_side_w, e_side_e)
          do k = -1, 1                        ! k /= 0 は周期境界の写しの行(§272)
            j = par_image_row(b%inflow(ifl)%cell(2,m), k)
            if (j >= 1) bcs%bt_cell(j, b%inflow(ifl)%side(m)) = e_bc_inflow
          end do
        case default
          bcs%bt_cell(b%inflow(ifl)%cell(1,m), b%inflow(ifl)%side(m)) = e_bc_inflow
      end select
    end do
  end do

  ! 各流入区間の開口幅(法線面の l8 の合計)を計算する
  ! (規定流量はこの幅で按分するため、総流入量は開口率によらず厳密)
  if (b%ninflow > 0) then
    allocate(bcs%infl_wseg(1:b%ninflow), source = 0.0)
    m = 0
    do ifl = 1, b%ninflow
      m = max(m, b%inflow(ifl)%ncell)
    end do
    allocate(bcs%infl_hseg(1:2*m), source = 0.0)
    allocate(bcs%infl_dseg(1:m), source = 0.0)
    ! 受け口係数: 各流入セルが流入方向(辺の内向き法線 e)へ水を渡せる
    ! 通過能力 Σ_k l8(k)·max(0, n8(k)·e)(有効な内部近傍 k だけ。確保範囲内・
    ! x > 0。枠外は数えない)を、所有ランクだけが埋めるゼロ初期化ベクトル+
    ! 全ランク実数和で全ランクに配り(1要素1寄与でビット決定的)、区間内の
    ! 最大値で正規化する。壁の角で終わる区間の角セル(直線部の E・NE・SE に
    ! 対し E・SE しかない。係数 ≈ 0.8)に直線部と同じ単位幅流量を押し込むと
    ! 渡しきれずに溜めて吐く振動が立って成長する(§69.9)。直線区間の内部は
    ! 係数 1.0 で従来と厳密に同じ
    allocate(bcs%infl_cfac(1:m, 1:b%ninflow), source = 0.0)
    do ifl = 1, b%ninflow
      do ifl2 = 1, b%inflow(ifl)%ncell
        i = b%inflow(ifl)%cell(1,ifl2)
        j = b%inflow(ifl)%cell(2,ifl2)
        if (j < dcp%js .or. j > dcp%je) cycle
        select case (b%inflow(ifl)%side(ifl2))     ! 辺の内向き法線 e
          case (e_side_w); ex = 1.0;  ey = 0.0
          case (e_side_e); ex = -1.0; ey = 0.0
          case (e_side_n); ex = 0.0;  ey = 1.0
          case default;    ex = 0.0;  ey = -1.0
        end select
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (in < 1 .or. in > g%nx .or. jn < 1 .or. jn > dcp%ny_g) cycle
          if (g%x(in,jn) <= 0) cycle
          bcs%infl_cfac(ifl2,ifl) = bcs%infl_cfac(ifl2,ifl) + geo%l8(k) * max(0.0, geo%n8x(k) * ex + geo%n8y(k) * ey)
        end do
      end do
      call par_allreduce_sumr(bcs%infl_cfac(1:b%inflow(ifl)%ncell, ifl))
      cmax = maxval(bcs%infl_cfac(1:b%inflow(ifl)%ncell, ifl))
      if (cmax <= 0.0) call par_stop("list_bound_inflow: segment "//itoa(ifl)//" has no cell with a valid neighbour")
      ! 通過能力が区間内の最大に満たないセル(壁の角・nodata に接する端)は
      ! 流入面を閉じる(係数 0。面型は e_bc_inflow のまま、流量 0 の開いた面)。
      ! 通過能力に比例した部分配分(エッジ数比 0.6、通過能力比 0.8)でも角から
      ! 10〜14 cm の膨らみが出て、閉じたとき(±3 cm)が最も静かだった(§69.9)
      do ifl2 = 1, b%inflow(ifl)%ncell
        if (bcs%infl_cfac(ifl2,ifl) >= cmax * (1.0 - 1.0e-6)) then
          bcs%infl_cfac(ifl2,ifl) = 1.0
        else
          bcs%infl_cfac(ifl2,ifl) = 0.0
        end if
        bcs%infl_wseg(ifl) = bcs%infl_wseg(ifl) + geo%l8(kn_side(b%inflow(ifl)%side(ifl2))) * bcs%infl_cfac(ifl2,ifl)
      end do
    end do
  end if

end subroutine


!----------------------------------------------------------------------
! 幅のある川(fn_width)が、西・東の自由流出の辺から出るかを調べる(§257)
!   流出の面の流速は、上流の川のエッジの、解いたばかりの流速から求める(put_bc_faces の uch)。帯の境の行の面は両側の
!   ランクが求めるので、隣の帯のエッジも要る。当てはまる計算だけ、時間ループで交換する。川幅は帯の分しか持たないので、
!   帯ごとに調べて、全ランクで同じ値にする(交換は全ランクがそろって呼ぶ)
!----------------------------------------------------------------------
subroutine river_exit_init(g)
  type(t_geoinfo), intent(in) :: g
  integer :: n, j
  n = 0
  if (chn%have_width) then
    do j = dcp%js, dcp%je
      if (bcs%f_bc_side(e_side_w) == e_bc_outflow .and. dcp%ish == 1) then
        if (g%rw(1,j) > 0 .and. g%wrw(1,j) > 0.0) n = 1
      end if
      if (bcs%f_bc_side(e_side_e) == e_bc_outflow .and. dcp%ieh == g%nx) then
        if (g%rw(g%nx,j) > 0 .and. g%wrw(g%nx,j) > 0.0) n = 1
      end if
    end do
  end if
  call par_allreduce_maxi(n)
  bcs%river_exit = n > 0
end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の辺に接する、計算しないセル(領域マスクの外・無効値。x = 0)の位置を記録する(§230)
!   辺の外は辺に接するセルの鏡像なので、計算しないセルの外も計算しない所の続きになる。隣のセルからそこへ向かう
!   斜めの面を、内部の、無効なセルへの面と同じく閉じるために、bc_open_face が読む。
!   全ランクで同じ値にするため、マスク x が全域のうち(初期化のゾーン 2)に一度だけ作る
!----------------------------------------------------------------------
subroutine neumann_void_init(g)
  type(t_geoinfo), intent(in) :: g
  allocate(bcs%nm_void(1:max(g%nx, g%ny), 1:4), source = .false.)
  if (bcs%f_bc_side(e_side_w) == e_bc_neumann) bcs%nm_void(1:g%ny, e_side_w) = g%x(1, 1:g%ny) <= 0
  if (bcs%f_bc_side(e_side_e) == e_bc_neumann) bcs%nm_void(1:g%ny, e_side_e) = g%x(g%nx, 1:g%ny) <= 0
  if (bcs%f_bc_side(e_side_n) == e_bc_neumann) bcs%nm_void(1:g%nx, e_side_n) = g%x(1:g%nx, 1) <= 0
  if (bcs%f_bc_side(e_side_s) == e_bc_neumann) bcs%nm_void(1:g%nx, e_side_s) = g%x(1:g%nx, g%ny) <= 0
  bcs%have_nm_void = any(bcs%nm_void)
  if (.not. bcs%have_nm_void) deallocate(bcs%nm_void)
end subroutine


!----------------------------------------------------------------------
! 境界条件の適用層の破棄
!----------------------------------------------------------------------
module subroutine bc_dispose()
  if (allocated(bcs%bc_eta_cell)) deallocate(bcs%bc_eta_cell)
  if (allocated(bcs%bt_cell)) deallocate(bcs%bt_cell)
  if (allocated(bcs%nm_void)) deallocate(bcs%nm_void)
  if (allocated(bcs%infl_wseg)) deallocate(bcs%infl_wseg)
  if (allocated(bcs%infl_cfac)) deallocate(bcs%infl_cfac)
  if (allocated(bcs%infl_hseg)) deallocate(bcs%infl_hseg)
  if (allocated(bcs%infl_dseg)) deallocate(bcs%infl_dseg)
end subroutine


!----------------------------------------------------------------------
! 水深の境界条件をセットする
!   このルーチンより前に実行されるcontinuous/init_enc_statusにおいて
!   水深はs%hからsx%h1に更新されているので、ここではsx%h1を更新する　
!     s%h：前ステップの水深
!     sx%h1：現ステップの連続式適用後の水深
!----------------------------------------------------------------------
module subroutine boundary_h(p, g, b, s, sx, vxfer)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  real(r64), intent(out), optional :: vxfer(:)   ! 構造物ごとの実際に送った体積(符号付き。§156)
  integer :: i, j, k, isrc, istage, ip, ncs, ncd, nb
  logical :: fwd, cqc, ssc
  real :: qcell, dht, dh, hb, w, mcell, dhd, scell
  real(r64) :: dm, dsv
  real, allocatable :: vst(:), mst(:), vbuf(:), sst(:)

  if (present(vxfer)) vxfer(:) = 0.0_r64

  ! 取水で水質の柱状量を水と一緒に運ぶか(§30.10。水質が有効で、次の時刻の
  ! 柱状量 cq1 と台帳の記録場 cqx が確保済み。浮遊砂・流木・瓦礫は運ばない =
  ! 取水側に残る。塩水層は下の ssc)
  cqc = s%wq_active .and. allocated(sx%cq1) .and. allocated(s%cqx)
  ! 取水で地表の塩水層を水と一緒に運ぶか(淡塩2層の f_salt_struct >= 1。§146。次の時刻の
  ! 塩水層厚 hss1 と台帳の記録場 hssx が確保済み)。0(既定)は運ばない = 取水側に残る
  ssc = s%salt_struct >= 1 .and. allocated(sx%hss1) .and. allocated(s%hssx)

  !$omp parallel do schedule(dynamic) private(i, j) &
  !$omp   default(none) shared(dcp, g, s, sx, chn, p)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%sw(i,j) > 0) cycle
      if (g%x(i,j) <= 0) cycle

      ! ため池の処理(吸収量は s%fxr へ記録 — m_wq が読んで質量を
      ! 同伴しゼロ戻しする契約。fxg と同型。未確保なら記録しない。§30.7)
      if (g%rscap(i,j) > 0.0 .and. g%rscap(i,j) > s%hrs(i,j)) then ! ため池に余力がある
        if (sx%h1(i,j) > (g%rscap(i,j) - s%hrs(i,j))) then         !   ため池があふれる
          if (allocated(s%fxr)) s%fxr(i,j) = s%fxr(i,j) + (g%rscap(i,j) - s%hrs(i,j))
          sx%h1(i,j) = sx%h1(i,j) - (g%rscap(i,j) - s%hrs(i,j))    !     場の水深がため池の余力分だけ減る
          s%hrs(i,j) = g%rscap(i,j)                                !     ため池が満水になる
        else                                                       !   ため池があふれない
          if (allocated(s%fxr)) s%fxr(i,j) = s%fxr(i,j) + sx%h1(i,j)
          s%hrs(i,j) = s%hrs(i,j) + sx%h1(i,j)                     !     ため池の水深が増加する
          sx%h1(i,j) = 0.0                                         !     場の水深がゼロになる
        end if
      end if

      ! 降雨を加えて次ステップの水深を初期化
      !   河道幅有効時は平面積率 wfrac でも除す(セル全面の雨が河道断面へ
      !   集中する。gv の建物集中と同じ意味論。§18)
      if (chn%have_width) then
        sx%h1(i,j) = sx%h1(i,j) + s%pre(i,j) * p%dt / s%gv(i,j) / chn%wfrac(i,j)
      else
        sx%h1(i,j) = sx%h1(i,j) + s%pre(i,j) * p%dt / s%gv(i,j)
      end if

    end do
  end do
  !$omp end parallel do

  ! 湧き出し・吸い込みを加える
  !   所有ランクのみ適用する(リストは全ランクが保持。developer.md §11)。
  !   空隙率 gv で割って水深に換算する(降雨と同じ扱い。これで各セルの
  !   受け取る体積が q·dx·dy で等しくなり、総量が厳密に Q になる)
  do isrc = 1, b%nsrc
    do k = 1, b%src(isrc)%ncell
      i = b%src(isrc)%cell(1,k)
      j = b%src(isrc)%cell(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      hb = sx%h1(i,j)
      ! 河道幅有効時は平面積率 wfrac でも除す(体積→水深換算の統一。§18)
      if (chn%have_width) then
        sx%h1(i,j) = sx%h1(i,j) + b%src(isrc)%q / s%gv(i,j) / chn%wfrac(i,j)
      else
        sx%h1(i,j) = sx%h1(i,j) + b%src(isrc)%q / s%gv(i,j)
      end if
      ! 吸い込み(負の流量)でセルを負水深にしない(不足分は汲めない)
      if (sx%h1(i,j) < 0) sx%h1(i,j) = 0
      ! 吸い込みは汲んだ水と同じ割合の水質を、取水セルの濃度で系外へ持ち出す
      ! (台帳 out_intake_g。湧き出しは清水のまま = 負荷は点源で与える。§30.10)
      if (cqc .and. b%src(isrc)%q < 0.0) then
        if (hb > sx%h1(i,j)) then
          call intake_cq(p, g, s, sx, i, j, hb, hb - sx%h1(i,j), dm)
          s%cqx(j,6) = s%cqx(j,6) + dm
        end if
      end if
      ! 吸い込みは地表の塩水層も系外へ持ち出す(f_salt_struct >= 1。台帳 out_struct_m3。§146)
      if (ssc .and. b%src(isrc)%q < 0.0) then
        if (hb > sx%h1(i,j)) then
          call intake_salt(g, s, sx, i, j, hb, hb - sx%h1(i,j), dsv)
          s%hssx(j,6) = s%hssx(j,6) + dsv
        end if
      end if
    end do
  end do

  ! 内部水理構造物(ポンプ・カルバート等。§22): 取水セル群から吐口
  ! セル群への質量保存的な強制転送。目標流量 q は makebdc がステップ
  ! 開始時状態の水理則から決定済み。q < 0 は逆向きの転送(cout→cin。
  ! カルバートの双方向)で、源側・先側のセル群が入れ替わるだけで
  ! 処理は同形。ここでは源側で「実在する水量まで」の吸い上げ制限を
  ! 適用し、実際に汲めた体積だけを先側へ与える(授受の体積が厳密に
  ! 一致)。源と先が別ランクでも、実体積の共有は「所有ランクのみ
  ! 非ゼロ+総和 allreduce」で決定的(§11)。
  ! 順方向で吐口なし(ncout=0)は域外排水(系から除去。吐口のないポンプと域外分水)。
  ! collective は全ランクが同数実行する(nstruct は namelist 由来で全ランク同一)
  ! 水質(cqc)は汲んだ水と同じ割合の柱状量を取水セルの濃度で運び、構造物ごとの
  ! 質量 mst を水の体積と一緒に集計して、水と同じセル数等分で送り先へ配る。
  ! 吐口のない構造物(域外)の分は取水セルの行で台帳 out_intake_g へ。ため池から
  ! 汲む分はため池プール crs から、管路から汲むポンプの水は管路の水(wq_gwc_conc の
  ! 濃度)とみなし、送り先の水深の増分を記録場 fxco に積む(§30.10)
  ! 地表の塩水層(ssc。淡塩2層の f_salt_struct >= 1。§146)も同じ形で運ぶ: 取水セルの塩水層から、
  ! 底層から先に(1)か混合比で(2)取り出した体積 sst を、水と同じセル数等分で送り先の塩水層へ
  ! 足す。吐口のない構造物(域外)の分は取水セルの行で台帳 out_struct_m3 へ。ため池・管路から
  ! 汲む水は塩水を持たない(塩水層は地表水 h の内数)
  if (b%nstruct > 0) then
    allocate(vst(1:b%nstruct), source = 0.0)
    allocate(sst(1:merge(b%nstruct, 0, ssc)), source = 0.0)
    ! 水質の質量の集計(cqc のときだけ構造物数ぶん。無効時は大きさ 0 で確保し、
    ! 触れない = 実質の確保なし。条件付き確保だとコンパイラが未確保の参照を
    ! 疑う警告を出すため、常に確保する形にした)
    allocate(mst(1:merge(b%nstruct, 0, cqc)), source = 0.0)
    do ip = 1, b%nstruct
      if (b%struct(ip)%q == 0.0) cycle
      fwd = b%struct(ip)%q > 0.0
      if (fwd) then
        ncs = b%struct(ip)%ncin
      else
        ncs = b%struct(ip)%ncout
      end if
      ! セルあたり目標水深(体積の等分配。gv・wfrac で水深に換算)
      qcell = abs(b%struct(ip)%q) * p%dt / (ncs * g%dx * g%dy)
      do k = 1, ncs
        if (fwd) then
          i = b%struct(ip)%cin(1,k)
          j = b%struct(ip)%cin(2,k)
        else
          i = b%struct(ip)%cout(1,k)
          j = b%struct(ip)%cout(2,k)
        end if
        if (j < dcp%js .or. j > dcp%je) cycle
        ! 管路取水ポンプ(src=1。機場。§46.5 (8a))は管路連続体層の
        ! 貯留 s%hgc から汲む。hgc は柱状換算水量(セル全面積基準)の
        ! ため gv・wfrac の換算はしない。src=1 はポンプのみ(init で
        ! 検証)= 常に順方向
        if (b%struct(ip)%src == 1) then
          dh = min(max(s%hgc(i,j), 0.0), qcell)
          s%hgc(i,j) = s%hgc(i,j) - dh
          vst(ip) = vst(ip) + dh * g%dx * g%dy
          cycle
        end if
        if (chn%have_width) then
          dht = qcell / s%gv(i,j) / chn%wfrac(i,j)
        else
          dht = qcell / s%gv(i,j)
        end if
        ! ため池セル(rscap>0)は場の水面でなく貯留 s%hrs から汲む
        ! (前池排水。§22)。汲んで空いた容量への地表水の再吸収は
        ! 次ステップのため池処理が行う(1ステップ遅れ)。
        ! カルバートはため池セル不許可(init で検証)のため、この分岐は
        ! 順方向(ポンプ)でのみ生きる
        dm = 0.0_r64
        if (g%rscap(i,j) > 0.0) then
          hb = s%hrs(i,j)
          dh = min(max(s%hrs(i,j), 0.0), dht)
          s%hrs(i,j) = s%hrs(i,j) - dh
          ! ため池から汲む水は、ため池プール crs(幾何面積基底)の同じ割合を運ぶ
          if (cqc .and. allocated(s%crs)) then
            if (hb > 0.0 .and. dh > 0.0 .and. s%crs(i,j) > 0.0) then
              w = s%crs(i,j) * min(dh / hb, 1.0)
              s%crs(i,j) = s%crs(i,j) - w
              dm = real(w, r64) * real(g%dx, r64) * real(g%dy, r64)
            end if
          end if
        else
          hb = sx%h1(i,j)
          dh = min(max(sx%h1(i,j), 0.0), dht)
          sx%h1(i,j) = sx%h1(i,j) - dh
          if (cqc) call intake_cq(p, g, s, sx, i, j, hb, dh, dm)
          if (ssc) then
            call intake_salt(g, s, sx, i, j, hb, dh, dsv)
            if (dsv > 0.0_r64) then
              if (fwd .and. b%struct(ip)%ncout <= 0) then
                s%hssx(j,6) = s%hssx(j,6) + dsv       ! 域外へ(台帳 out_struct_m3)
              else
                sst(ip) = sst(ip) + real(dsv)         ! 送り先へ配る分(後段)
              end if
            end if
          end if
        end if
        if (chn%have_width) then
          vst(ip) = vst(ip) + dh * s%gv(i,j) * chn%wfrac(i,j) * g%dx * g%dy
        else
          vst(ip) = vst(ip) + dh * s%gv(i,j) * g%dx * g%dy
        end if
        if (cqc) then
          if (dm > 0.0_r64) then
            if (fwd .and. b%struct(ip)%ncout <= 0) then
              s%cqx(j,6) = s%cqx(j,6) + dm          ! 域外へ(台帳 out_intake_g)
            else
              mst(ip) = mst(ip) + real(dm)          ! 送り先へ配る分(後段)
            end if
          end if
        end if
      end do
    end do
    ! 水の体積と水質の質量を 1 回の総和で全ランクに共有する(水質なしは従来の
    ! 呼び出しのまま。要素ごとの和なので水の体積は従来とビット同一)
    if (cqc .or. ssc) then
      ! 水の体積・水質の質量・塩水の体積を 1 回の総和で共有する(並びは 水・水質・塩水。
      ! 無効な量の分は持たない。要素ごとの和なので、水の体積と水質の質量は従来とビット同一)
      nb = b%nstruct
      allocate(vbuf(1:nb * (1 + merge(1, 0, cqc) + merge(1, 0, ssc))))
      vbuf(1:nb) = vst(:)
      if (cqc) vbuf(nb+1:2*nb) = mst(:)
      if (ssc) vbuf(size(vbuf)-nb+1:size(vbuf)) = sst(:)
      call par_allreduce_sumr(vbuf)
      vst(:) = vbuf(1:nb)
      if (cqc) mst(:) = vbuf(nb+1:2*nb)
      if (ssc) sst(:) = vbuf(size(vbuf)-nb+1:size(vbuf))
      deallocate(vbuf)
    else
      call par_allreduce_sumr(vst)
    end if
    ! 流量の台帳(§156)へ、実際に送った体積を符号付きで返す(汲めた体積 vst は全ランク同値。
    ! 域外排水は除去した体積)
    if (present(vxfer)) then
      vxfer(:) = 0.0_r64
      do ip = 1, b%nstruct
        if (vst(ip) <= 0.0) cycle
        if (b%struct(ip)%q > 0.0) then
          vxfer(ip) = real(vst(ip), r64)
        else
          vxfer(ip) = -real(vst(ip), r64)
        end if
      end do
    end if
    do ip = 1, b%nstruct
      if (vst(ip) <= 0.0) cycle
      fwd = b%struct(ip)%q > 0.0
      if (fwd) then
        ncd = b%struct(ip)%ncout
        if (ncd <= 0) cycle                      ! 域外排水は除去のみ
      else
        ncd = b%struct(ip)%ncin
      end if
      qcell = vst(ip) / (ncd * g%dx * g%dy)
      mcell = 0.0
      if (cqc) mcell = mst(ip) / real(ncd)
      scell = 0.0
      if (ssc) scell = sst(ip) / real(ncd)
      do k = 1, ncd
        if (fwd) then
          i = b%struct(ip)%cout(1,k)
          j = b%struct(ip)%cout(2,k)
        else
          i = b%struct(ip)%cin(1,k)
          j = b%struct(ip)%cin(2,k)
        end if
        if (j < dcp%js .or. j > dcp%je) cycle
        if (chn%have_width) then
          sx%h1(i,j) = sx%h1(i,j) + qcell / s%gv(i,j) / chn%wfrac(i,j)
        else
          sx%h1(i,j) = sx%h1(i,j) + qcell / s%gv(i,j)
        end if
        ! 運んだ塩水の体積を水と同じセル数等分で、送り先の塩水層(gv・wfrac 基底)へ足す(§146)
        if (scell > 0.0) then
          if (chn%have_width) then
            sx%hss1(i,j) = sx%hss1(i,j) + scell / (s%gv(i,j) * chn%wfrac(i,j) * g%dx * g%dy)
          else
            sx%hss1(i,j) = sx%hss1(i,j) + scell / (s%gv(i,j) * g%dx * g%dy)
          end if
        end if
        if (cqc) then
          ! 運んだ質量を水と同じセル数等分で、柱状量(gv・wfrac 基底)へ足す
          if (mcell > 0.0) then
            if (chn%have_width) then
              sx%cq1(i,j) = sx%cq1(i,j) + mcell / (s%gv(i,j) * chn%wfrac(i,j) * g%dx * g%dy)
            else
              sx%cq1(i,j) = sx%cq1(i,j) + mcell / (s%gv(i,j) * g%dx * g%dy)
            end if
          end if
          ! 管路から汲むポンプの水は管路の水(固定濃度 wq_gwc_conc)とみなす。
          ! 送り先の水深の増分を記録場 fxco に積み、m_wq が濃度を同伴させる
          ! (噴出・陸側吐口と同じ契約。台帳 in_gwc_g)
          if (b%struct(ip)%src == 1 .and. allocated(s%fxco)) then
            if (chn%have_width) then
              dhd = qcell / s%gv(i,j) / chn%wfrac(i,j)
            else
              dhd = qcell / s%gv(i,j)
            end if
            s%fxco(i,j) = s%fxco(i,j) + dhd
          end if
        end if
      end do
    end do
    deallocate(vst)
    deallocate(mst)
    deallocate(sst)
  end if

  ! 水位規定セル群(流域出口の流出境界、背水・感潮域等)
  !   指定水位 η に強制する(最後に適用=同一セルでは最優先)。
  !   周囲との面フラックスは momentum が通常計算するため、規定水位が
  !   作る勾配が流出入を駆動し、u,v,m,n・record にも自然に乗る。
  !   η が河床より低ければセルは常に空=完全排水口になる
  do istage = 1, b%nstage
    do k = 1, b%stage(istage)%ncell
      i = b%stage(istage)%cell(1,k)
      j = b%stage(istage)%cell(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      ! σ 有効時は規定水位の水深を矩形換算水深へ変換して格納する
      ! (h1 は vh 運用。非適用セルは sect_v が恒等。§26)
      if (sct%have_sect) then
        sx%h1(i,j) = sect_v(max(b%stage(istage)%eta - s%z(i,j), 0.0), sct%sdep(i,j), sct%sfl(i,j))
      else
        sx%h1(i,j) = max(b%stage(istage)%eta - s%z(i,j), 0.0)
      end if
    end do
  end do

end subroutine


!----------------------------------------------------------------------
! 取水(内部ソースの吸い込み・ポンプ・カルバート・分水)が水深 hb の
! セルから dh を汲むとき、同じ割合 dh/hb の水質の柱状量(次の時刻の値
! cq1)を取り出し、その質量 dm (g) を返す(取水セルの濃度で運ぶ。§30.10)。
! Kd 分配が有効なら溶存分 fd = 1/(1 + Kd·ρs·hs/vh) だけを運び、粒子態は
! 浮遊砂(取水では運ばない)と一緒に取水側に残す。h1・hs1 はどちらも
! 次の時刻の値(h1 は σ 有効時に矩形換算水深)で、m_wq の fd_of と同じ式
! (ρs = (s+1)·ρw。ρw は m_wq の rhow と同じ 1000 kg/m3)。
! 補助手続きは contained にしない(§13)
!----------------------------------------------------------------------
subroutine intake_cq(p, g, s, sx, i, j, hb, dh, dm)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: i, j
  real, intent(in) :: hb, dh
  real(r64), intent(out) :: dm
  real, parameter :: rhow = 1000.0
  real :: f, w

  dm = 0.0_r64
  if (hb <= 0.0 .or. dh <= 0.0) return
  if (sx%cq1(i,j) <= 0.0) return
  f = min(dh / hb, 1.0)
  if (s%cq_kd > 0.0 .and. allocated(sx%hs1)) then
    if (sx%hs1(i,j) > 0.0 .and. hb > p%dd) then
      f = f / (1.0 + s%cq_kd * (s%sed_sgrav + 1.0) * rhow * sx%hs1(i,j) / hb)
    end if
  end if
  w = sx%cq1(i,j) * f
  sx%cq1(i,j) = sx%cq1(i,j) - w
  if (chn%have_width) then
    dm = real(w, r64) * real(s%gv(i,j), r64) * real(chn%wfrac(i,j), r64) &
         * real(g%dx, r64) * real(g%dy, r64)
  else
    dm = real(w, r64) * real(s%gv(i,j), r64) * real(g%dx, r64) * real(g%dy, r64)
  end if
end subroutine


!----------------------------------------------------------------------
! 取水(内部ソースの吸い込み・ポンプ・カルバート・分水)が水深 hb のセルから dh を汲むとき、
! 地表の塩水層(次の時刻の値 hss1。h1 と同じ基底)から取り出す厚さを決めて引き、その体積
! dsv (m3) を返す(淡塩2層の f_salt_struct。§146)。
!   1: 底層から先に(取水口が底にある = ポンプ場の吸込槽・カルバートの呑口。鋭利界面で
!      底にあるのは塩水なので、汲んだ分は塩水から先に出る。地下の井戸の「淡水から
!      先に」と対)
!   2: 混合比で(汲んだ水のうち塩水層の割合 hss/h だけ。上下に分かれた水を混ぜて汲む場合の
!      感度ケース。f_salt_exch = 2 と同じ考え方)
! 補助手続きは contained にしない(§13)
!----------------------------------------------------------------------
subroutine intake_salt(g, s, sx, i, j, hb, dh, dsv)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: i, j
  real, intent(in) :: hb, dh
  real(r64), intent(out) :: dsv
  real :: w

  dsv = 0.0_r64
  if (hb <= 0.0 .or. dh <= 0.0) return
  if (sx%hss1(i,j) <= 0.0) return
  if (s%salt_struct == 2) then
    w = sx%hss1(i,j) * min(dh / hb, 1.0)
  else
    w = min(sx%hss1(i,j), dh)
  end if
  sx%hss1(i,j) = sx%hss1(i,j) - w
  if (chn%have_width) then
    dsv = real(w, r64) * real(s%gv(i,j), r64) * real(chn%wfrac(i,j), r64) &
          * real(g%dx, r64) * real(g%dy, r64)
  else
    dsv = real(w, r64) * real(s%gv(i,j), r64) * real(g%dx, r64) * real(g%dy, r64)
  end if
end subroutine


!----------------------------------------------------------------------
! ダム・湖沼の適用(§22): 捕捉集合セルの到達水を全量吸収して s%hrs に
! 貯留し(=バケツ。到達水は段落ち的に消える)、運転ルール(dam_operate)
! で引き落とし体積を決めて放流セルへ分配する。水位固定湖沼(dmode=0。
! 放流セルなし)は到達水を貯留せず全量消失させる(dam_sink。
! lake_plan.md §3.4)。
!   呼び出しは時間ループの boundary_h の直前のみ(init の boundary_h
!   適用には含めない: 含めると restore 時に最終ステップのダム操作が
!   二重適用され、往復ビット一致が破れる)。
!   位置は連続式適用後・boundary_h(降雨・湧き出し)より前
!   (この歩に流入した水を捕捉する。捕捉帯セルへの直接降雨・湧き出しは
!   次の歩に吸収される=1歩遅れ)。
!   collective(par_sum_rows×2/基)は全ランクがダムごとに同数実行する
!   (nstruct・kind は namelist 由来で全ランク同一)。
!   捕捉帯・放流セルは ため池・河道幅指定と併用不可(init で検証済み)
!   のため換算は /gv のみ
!----------------------------------------------------------------------
module subroutine dam_apply(p, g, b, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(inout) :: b    ! dam_operate が診断量を更新する
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j, k, ip
  real :: qcell, vola, vdraw
  real(r64) :: vabs_row(dcp%js:dcp%je), vrow(dcp%js:dcp%je)

  do ip = 1, b%nstruct
    if (b%struct(ip)%kind /= e_struct_dam) cycle
    vabs_row = 0.0_r64
    vrow = 0.0_r64
    !--- 湖沼参照構造物(lref>0): 参照先湖沼の貯留から自分の運転則で引き、
    !    自分の放流セルへ分配する(§22 第2弾)。参照先(小さい番号)の
    !    dam_operate はこのループで処理済み。collective なし ---
    if (b%struct(ip)%lref > 0) then
      call dam_draw(b, ip, p, g, s, vdraw)
      if (vdraw > 0.0) then
        qcell = vdraw / (b%struct(ip)%ncout * g%dx * g%dy)
        do k = 1, b%struct(ip)%ncout
          i = b%struct(ip)%cout(1,k)
          j = b%struct(ip)%cout(2,k)
          if (j < dcp%js .or. j > dcp%je) cycle
          sx%h1(i,j) = sx%h1(i,j) + qcell / s%gv(i,j)
        end do
      end if
      cycle
    end if
    !--- 水位固定湖沼(dmode=0): 到達水は全量消失(貯留しない)。
    !    hrs は常に 0 のまま。分岐は namelist 由来で全ランク同一 ---
    if (b%struct(ip)%dmode == 0) then
      do k = 1, b%struct(ip)%ncin
        i = b%struct(ip)%cin(1,k)
        j = b%struct(ip)%cin(2,k)
        if (j < dcp%js .or. j > dcp%je) cycle
        if (sx%h1(i,j) > 0.0) then
          vabs_row(j) = vabs_row(j) + real(sx%h1(i,j) * s%gv(i,j) * g%dx * g%dy, r64)
          sx%h1(i,j) = 0.0
        end if
      end do
      call dam_sink(b, ip, p, vabs_row)
      cycle
    end if
    do k = 1, b%struct(ip)%ncin
      i = b%struct(ip)%cin(1,k)
      j = b%struct(ip)%cin(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      if (sx%h1(i,j) > 0.0) then
        vola = sx%h1(i,j) * s%gv(i,j) * g%dx * g%dy
        s%hrs(i,j) = s%hrs(i,j) + sx%h1(i,j)
        sx%h1(i,j) = 0.0
        vabs_row(j) = vabs_row(j) + real(vola, r64)
      end if
      vrow(j) = vrow(j) + real(s%hrs(i,j) * s%gv(i,j) * g%dx * g%dy, r64)
    end do
    call dam_operate(b, ip, p, g, s, vabs_row, vrow, vdraw)
    if (vdraw > 0.0) then
      qcell = vdraw / (b%struct(ip)%ncout * g%dx * g%dy)
      do k = 1, b%struct(ip)%ncout
        i = b%struct(ip)%cout(1,k)
        j = b%struct(ip)%cout(2,k)
        if (j < dcp%js .or. j > dcp%je) cycle
        sx%h1(i,j) = sx%h1(i,j) + qcell / s%gv(i,j)
      end do
    end if
  end do

end subroutine


!----------------------------------------------------------------------
! 外部データ付き放射境界(Flather。nesting_plan §15.3)の添字表
!   b%ext の各エントリ(セル・辺)を bc_ext_idx(添字, 辺) に写す。辺の型は
!   放射でなければならない(供給者側の setup も検査するが、適用層でも確認)。
!   現時刻値の配列は boundary_uvmn が毎回 b%ext から写す(供給者が書いた
!   値を間接参照なしで put_bc_faces が読めるように)
!----------------------------------------------------------------------
module subroutine bc_ext_init(g, b)
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  integer :: m, idx
  bcs%have_ext = (b%ext%ncell > 0)
  if (allocated(bcs%bc_ext_idx)) deallocate(bcs%bc_ext_idx)
  if (allocated(bcs%bc_ext_eta)) deallocate(bcs%bc_ext_eta)
  if (allocated(bcs%bc_ext_une)) deallocate(bcs%bc_ext_une)
  if (allocated(bcs%bc_ext_act)) deallocate(bcs%bc_ext_act)
  if (.not. bcs%have_ext) return
  allocate(bcs%bc_ext_idx(1:max(g%nx, g%ny), 1:4), source = 0)
  allocate(bcs%bc_ext_eta(1:b%ext%ncell), source = 0.0)
  allocate(bcs%bc_ext_une(1:b%ext%ncell), source = 0.0)
  allocate(bcs%bc_ext_act(1:b%ext%ncell), source = .false.)
  do m = 1, b%ext%ncell
    if (bcs%f_bc_side(b%ext%side(m)) /= e_bc_radiation) then
      call par_stop("swflow: external-data radiation (Flather) cells must lie on a radiation side (f_bc_* = 2)")
    end if
    select case (b%ext%side(m))
    case (e_side_w, e_side_e)
      idx = b%ext%cell(2, m)
    case default
      idx = b%ext%cell(1, m)
    end select
    bcs%bc_ext_idx(idx, b%ext%side(m)) = m
  end do
end subroutine


!----------------------------------------------------------------------
! エッジの流速・流量(uv/mn1)への強制条件の適用点
!   momentum(内部面の計算)と continuous(h1 更新)の間、
!   par_edge_merge の後に毎ステップ無条件に呼ばれる。強制条件の族を
!   追加する場合はこのルーチンに節を足し、有効判定は節の内側で行う
!   (将来の候補: カルバート出入り口等)。
!   現在の節: 節1=外縁4辺の辺境界(自由流出/長波放射)、
!   節2=区間流入(外縁法線面の流量規定)。
!
! 辺境界の節: 開いた辺の境界面に段落ち式の流速・流量をセットする。
!   continuous / restore_uvmn 側は bc_open_face が真の面を
!   取り込むことで、流出が h1 と u,v,m,n に乗る。
!   - 境界面の書き手はこのルーチンだけ(momentum は x 番兵で触れない)。
!     開いた辺の面は乾燥時も 0 を毎ステップ書く(前ステップ値の残留防止)
!   - 面集合は辺を横切る法線+斜めの3方位(開口の合計=辺全長。
!     boundary_plan.md 案D)。角セルの斜め面は bc_open_face が
!     「両辺 open」を要求するため壁の水密性が保たれる
!   - 符号: スロットの正準向きは k=1..4 所有者基準なので、sign_e(k) を
!     乗じて格納する(continuous が読むと外向き正になる)
!   - MPI: 東西辺はスロット行 js-1..je を書く(mn コミット範囲と同一)。
!     共有行 js-1 / je のスロットは隣接する両ランクが同じ h(ハロ)から
!     冗長に計算して同値になる。界面補完(par_edge_merge)は境界面
!     スロットを運ばないため、この冗長書きが RK の他セル面参照の
!     ランク数不変性の条件になる。南北辺の面はスロット行 0 / ny で
!     端ランクの単独所有(冗長書き不要)
!   - 初期化の呼び出し(initial = 真)では、側方 Neumann の面にだけ、運動方程式を
!     解いた値でなく、初めの流速と、それに見合う流量を置く(init_neumann_face。§240)。
!     ほかの型の面は、初めの水深から決まる流量(時間ループの中と同じ式)
!----------------------------------------------------------------------
module subroutine boundary_uvmn(p, g, b, s, sx, initial)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  logical, intent(in), optional :: initial    ! 初期化の呼び出しか(省略時は偽)

  integer :: i, j
  integer :: ifl, m, k, sd, ie, je, im
  integer :: ncseg
  real :: qw, qwm, wsum, alpha, h, hc, he, uve1, mne1
  logical :: blend, ini
  ! 各辺を横切る面の方位(1番目が法線、2・3番目が斜め)
  integer, parameter :: kfw(1:3) = [4, 1, 6]   ! 西辺(セル (1,j))
  integer, parameter :: kfe(1:3) = [5, 3, 8]   ! 東辺(セル (nx,j))
  integer, parameter :: kfn(1:3) = [2, 1, 3]   ! 北辺(セル (i,1))
  integer, parameter :: kfs(1:3) = [7, 6, 8]   ! 南辺(セル (i,ny))

  ini = .false.
  if (present(initial)) ini = initial

  ! ==== 節1: 外縁4辺の辺境界(簡易流出) ====
  if (bcs%have_open_bc) then

    ! 外部データ付き放射(Flather)の現時刻値を供給者の配列から写す(全ランク同値。§15)
    if (bcs%have_ext) then
      bcs%bc_ext_eta = b%ext%eta
      bcs%bc_ext_une = b%ext%une
      bcs%bc_ext_act = b%ext%act
    end if

    ! 西辺・東辺(全ランクが自帯+共有行のセル js-1..je+1 を走査。
    ! ハロ行のセルは共有行スロットの冗長計算のため。put 側のスロット行
    ! フィルタが書き込み範囲を js-1..je に制限する)
    ! 側方 Neumann(型 3)の辺は put_neumann_faces が書く。従来の型の put_bc_faces の
    ! 命令列を変えないよう、振り分けは辺ごとにここで行う(§90)
    ! 確保した列(有効なセルのある列 ± 2。§80)が辺に届いていなければ、辺に接する有効なセルはない。
    ! 辺の列は配列の外なので読まない(読むと別の行のセルのマスクを見て、流域の中の面に流出の流速を書く。§257)
    if (bcs%f_bc_side(e_side_w) == e_bc_neumann .and. dcp%ish == 1) then
      do j = max(dcp%js - 1, 1), min(dcp%je + 1, dcp%ny_g)
        call put_neumann_faces(p, g, s, sx, 1, j, kfw, ini)
      end do
    else if (bcs%f_bc_side(e_side_w) /= e_bc_wall .and. dcp%ish == 1) then
      do j = max(dcp%js - 1, 1), min(dcp%je + 1, dcp%ny_g)
        call put_bc_faces(p, g, s, sx, 1, j, kfw, e_side_w)
      end do
    end if
    if (bcs%f_bc_side(e_side_e) == e_bc_neumann .and. dcp%ieh == dcp%nx_g) then
      do j = max(dcp%js - 1, 1), min(dcp%je + 1, dcp%ny_g)
        call put_neumann_faces(p, g, s, sx, dcp%nx_g, j, kfe, ini)
      end do
    else if (bcs%f_bc_side(e_side_e) /= e_bc_wall .and. dcp%ieh == dcp%nx_g) then
      do j = max(dcp%js - 1, 1), min(dcp%je + 1, dcp%ny_g)
        call put_bc_faces(p, g, s, sx, dcp%nx_g, j, kfe, e_side_e)
      end do
    end if

    ! 北辺・南辺(行の所有ランクのみ。判定は全ランクが同一コードで実行)
    ! 角の斜め面は複数辺のループが書く(idempotent: 辺の条件が同型なら
    ! 同値。異なる場合は後に処理される N/S 辺の式が有効になる)。側方 Neumann の
    ! 面は前の値から 1 ステップ進めるので、2 回書かない(put_neumann_faces。§240)
    if (bcs%f_bc_side(e_side_n) == e_bc_neumann .and. dcp%js <= 1 .and. 1 <= dcp%je) then
      do i = g%wx(1,1), g%wx(2,1)
        call put_neumann_faces(p, g, s, sx, i, 1, kfn, ini)
      end do
    else if (bcs%f_bc_side(e_side_n) /= e_bc_wall .and. dcp%js <= 1 .and. 1 <= dcp%je) then
      do i = g%wx(1,1), g%wx(2,1)
        call put_bc_faces(p, g, s, sx, i, 1, kfn, e_side_n)
      end do
    end if
    if (bcs%f_bc_side(e_side_s) == e_bc_neumann .and. dcp%js <= dcp%ny_g .and. dcp%ny_g <= dcp%je) then
      do i = g%wx(1,dcp%ny_g), g%wx(2,dcp%ny_g)
        call put_neumann_faces(p, g, s, sx, i, dcp%ny_g, kfs, ini)
      end do
    else if (bcs%f_bc_side(e_side_s) /= e_bc_wall .and. dcp%js <= dcp%ny_g .and. dcp%ny_g <= dcp%je) then
      do i = g%wx(1,dcp%ny_g), g%wx(2,dcp%ny_g)
        call put_bc_faces(p, g, s, sx, i, dcp%ny_g, kfs, e_side_s)
      end do
    end if

  end if

  ! ==== 節2: 区間流入(外縁の法線面に流量を規定) ====
  !   規定流量は区間内で按分して与える。按分は重みの正規化(Σ=Q)で
  !   行うため、どのモードでも総流入量は厳密。
  !     dist=0: 開口幅で均等按分(単位幅流量 qw = Q/W_seg が区間一様)
  !     dist=1: 水深按分(qw_m = Q·d_m/Σ(d·w)。wet セルで流入流速が一様)
  !     dist=2: 通水能按分(重み d^{5/3}。マニング則の等勾配断面と同じ
  !             配分で、深いセルほど流速も大きい)
  !   重みの深さ d は、セルの水深 h でなく、区間の平均の水位から測った深さ(inflow_share。§283.24)。
  !   セルの水深を重みにすると、水面が左右に傾いたとき、水位の高い側に多く入って傾きを強め、
  !   流入口の水面の横揺れが育つ(§236.6・§283.20)。
  !   dist=1,2 は均等按分と連続ブレンドして適用する:
  !     fr = q_max/(h_max·sqrt(g·h_max))(最深セルに全面按分したときの、流れのフルード数。
  !          q_max はセルの幅あたりの流量 = 面の通過幅あたりの流量 × 通過幅の割合。§283.29)
  !     α  = clamp(2·(1 − fr), 0, 1)(fr<=0.5 で 1、fr>=1 で 0、間は線形)
  !     qw_m = α·(重み按分) + (1−α)·(均等按分)
  !   配分が現在の h の連続関数になるため、モード切替の不連続・振動が
  !   原理的に存在せず、記憶する状態もない(リスタート往復も厳密)。
  !   乾いた断面・薄膜だけの断面・退水時は fr が大きく自動的に均等側に
  !   寄る(薄膜断面で最深セルへの流量集中がダム崩壊流を起こして発散
  !   する実挙動への安定化を兼ねる。α·fr = 2fr(1−fr) <= 1/2 なので、
  !   重み側から最深セルに入る流量は、常に限界流量の半分以下)。wet 率による切替は
  !   行わない(低水時に澪筋だけが wet の状態が本モードの主用途のため)。
  !   重みの h は前ステップの s%h(スキームの他項と同じ時刻レベル)。
  !   h < dd のセルへの重み側の配分はゼロ。
  !   節1の後に適用し、開いた辺上の流入区間では辺の式を上書きする。
  !   面の取り込みは bt_cell(e_bc_inflow)経由で bc_open_face が開く。
  !   MPI: 東西辺のスロット行=セル行なので、共有行 js-1 はハロの h から
  !   冗長計算する(節1と同じ規則)。南北辺は行の所有ランクのみ。
  !   水深と地盤高は「所有ランクだけが埋めるゼロ初期化ベクトル+全ランク
  !   実数和」で全ランクに同値を配る(1要素1寄与なので加算順に依存せず
  !   ビット決定的。par_allreduce_sumr の頭書き参照)。collective なので
  !   実行判定(dist, q)は全ランク同値の量だけで行う(§5)
  do ifl = 1, b%ninflow
    ncseg = b%inflow(ifl)%ncell

    ! 重み按分の準備(重みベクトルの共有とブレンド係数 α の決定)
    blend = (b%inflow(ifl)%dist > 0 .and. b%inflow(ifl)%q > 0.0)
    alpha = 0.0
    wsum = 0.0
    if (blend) then
      bcs%infl_hseg(1:2*ncseg) = 0.0                ! 前半が水深、後半が地盤高
      do m = 1, ncseg
        j = b%inflow(ifl)%cell(2,m)
        if (j < dcp%js .or. j > dcp%je) cycle       ! 所有ランクだけが埋める
        bcs%infl_hseg(m) = s%h(b%inflow(ifl)%cell(1,m), j)
        bcs%infl_hseg(ncseg + m) = s%z(b%inflow(ifl)%cell(1,m), j)
      end do
      call par_allreduce_sumr(bcs%infl_hseg(1:2*ncseg))
      call inflow_share(p, b, ifl, bcs%infl_hseg(1:ncseg), bcs%infl_hseg(ncseg+1:2*ncseg), &
                        bcs%infl_dseg(1:ncseg), wsum, alpha)
    end if

    if (b%inflow(ifl)%q <= 0.0) then
      qw = 0.0
    else
      qw = b%inflow(ifl)%q / bcs%infl_wseg(ifl)     ! 均等按分の単位幅流量 (m2/s)
    end if
    do m = 1, ncseg
      i = b%inflow(ifl)%cell(1,m)
      sd = b%inflow(ifl)%side(m)
      ! im /= 0 は、周期境界の写しの行の同じ面(§272)。共有行 js-1 が、継ぎ目の向こう側の流入セルの
      ! 行に当たるとき、その面も冗長計算する。周期でなければ im = 0 だけが残る
      do im = -1, 1
        j = par_image_row(b%inflow(ifl)%cell(2,m), im)
        select case (sd)
          case (e_side_w, e_side_e)
            if (j < dcp%js - 1 .or. j > dcp%je) cycle   ! スロット行=セル行
          case default
            if (j < dcp%js .or. j > dcp%je) cycle       ! 行の所有ランクのみ
        end select
        k = kn_side(sd)
        ie = i + die(k)
        je = j + dje(k)
        ! 面エントリの単位幅流量(重み側は dry 面ゼロ、均等側と α で
        ! ブレンド。α=0 なら qwm = qw に厳密に一致)と参照水深。
        ! ブレンド時の h は共有ベクトルから引く(共有行の冗長書きが両ランク
        ! でビット同値になる条件。dist=0 は従来どおりハロの s%h)
        if (blend) then
          h = bcs%infl_hseg(m)
          if (bcs%infl_dseg(m) > 0.0) then
            qwm = alpha * (b%inflow(ifl)%q * wgt_dist(bcs%infl_dseg(m), b%inflow(ifl)%dist) / wsum) &
                  + (1.0 - alpha) * qw
          else
            qwm = (1.0 - alpha) * qw
          end if
        else
          qwm = qw
          h = s%h(i,j)
        end if
        ! 受け口係数(直線区間の内部は 1.0 で従来と厳密に同じ)
        if (bcs%infl_cfac(m,ifl) /= 1.0) qwm = qwm * bcs%infl_cfac(m,ifl)
        ! エッジ水深: 内側セルの水深に、流入してくる流れの水深の床を敷く
        ! (乾床・薄い層への流入で uv1 = q/he が発散しないように。ネスティングが
        ! 水深も渡す事情の簡易代替。boundary_plan.md)。床は h_c(通過幅あたりの
        ! q の限界水深)と、内側の近傍への河床勾配の Manning の等流水深 h_n の
        ! 小さい方: 緩勾配(h_n >= h_c)では従来どおり h_c、それより急なら h_n
        ! (流れの水深を超えない)。h_c だけの床は流入の等流のフルード数が通過幅の
        ! 比(正方セルで 0.41)を超えると流れの水深を上回って流入セルの流速を抑え、
        ! 出水で流入セルが削れ残る段差の種になった(developer.md §89.23・§89.25)
        hc = (qwm**2 / p%gg)**(1.0 / 3.0)
        he = max(h, min(hc, inflow_hn(g, s, i, j, k, qwm)), p%dv)
        ! σ 有効時は断面積(矩形換算水深)で流速に換算する(§68.28)
        if (sct%have_sect) he = max(sect_v(he, sct%sdep(i,j), sct%sfl(i,j)), p%dv)
        uve1 = -qwm / he           ! 外向き正の負値=流入
        mne1 = -qwm
        sx%uv(ke(k), ie, je) = sign_e(k) * uve1
        sx%mn1(ke(k), ie, je) = sign_e(k) * mne1
      end do
    end do
  end do

end subroutine


!----------------------------------------------------------------------
! 区間流入の配分(dist = 1・2)の、重みに使う深さ d・重みの合計・均等按分とのブレンド係数(§283.24・§283.29)
!   d_m = min(max(η_s − z_m, 0), infl_dcap·h_m)。η_s は区間の平均の水位 Σ w_m (z_m + h_m) / Σ w_m、
!   w_m = (h_m か h_m^{5/3})× 開口幅 × 受け口係数。
!   ・川を横切る断面の水位を一様とみなすので(1 次元の水理と同じ近似)、水面が左右に傾いても配分が
!     変わらず、流入口の横揺れを育てない。水面が平らなら d = h で、セルの水深を重みにするのと同じ
!   ・平均を通水能(dist = 1 では水深)の重みで取るのは、川の水位より高い所の水たまりに引かれないため。
!     上限(infl_dcap)は、川の水位より低い所にある別の浅い水(堤防の裏の低い土地の雨水など)に、
!     川の水位から測った深さの分の流量を入れないため(どちらも ENCflow 独自)
!   ・h_m < dd のセルと、面を閉じたセル(受け口係数 0)は d = 0。それ以外で水位の最も低いセルは
!     η_s − z_m >= h_m なので、開いた濡れたセルが 1 つでもあれば wsum > 0
!   入力は全ランクで同じ値なので、結果も全ランクで同じ
!----------------------------------------------------------------------
subroutine inflow_share(p, b, ifl, h, z, d, wsum, alpha)
  type(t_sysparam), intent(in) :: p
  type(t_boundary), intent(in) :: b
  integer, intent(in) :: ifl          ! 流入区間の番号
  real, intent(in) :: h(:), z(:)      ! 区間のセルの水深と地盤高
  real, intent(out) :: d(:)           ! 重みに使う深さ(濡れていないセル・閉じたセルは 0)
  real, intent(out) :: wsum           ! 重みの合計 Σ w(d_m)·開口幅·受け口係数(開いた濡れたセルがなければ 0)
  real, intent(out) :: alpha          ! 重み按分の割合(残りは均等按分)
  integer :: m, mx, k
  real :: w, eta, hmx, frw

  d(:) = 0.0
  wsum = 0.0
  alpha = 0.0
  eta = 0.0
  hmx = 0.0
  do m = 1, size(h)
    if (h(m) < p%dd .or. bcs%infl_cfac(m,ifl) <= 0.0) cycle
    w = wgt_dist(h(m), b%inflow(ifl)%dist) * geo%l8(kn_side(b%inflow(ifl)%side(m))) * bcs%infl_cfac(m,ifl)
    eta = eta + w * (z(m) + h(m))
    wsum = wsum + w
    hmx = max(hmx, h(m))
  end do
  if (wsum <= 0.0) return
  eta = eta / wsum                    ! 区間の平均の水位 η_s
  wsum = 0.0
  do m = 1, size(h)
    if (h(m) < p%dd .or. bcs%infl_cfac(m,ifl) <= 0.0) cycle
    d(m) = min(max(eta - z(m), 0.0), infl_dcap * h(m))
    wsum = wsum + wgt_dist(d(m), b%inflow(ifl)%dist) * geo%l8(kn_side(b%inflow(ifl)%side(m))) * bcs%infl_cfac(m,ifl)
  end do
  if (wsum <= 0.0) return             ! 単精度で、水深が地盤高の丸めに埋もれるときだけ(均等按分)
  ! 最深セルに全面按分したときの、流れのフルード数 frw から α を決める。水深は区間の最大の水深。流量は、面の
  ! 通過幅あたりの値に、通過幅のセルの幅に対する割合(法線の面では l8y・l8x のどちらかが 0。正方セルで 0.41)を
  ! 掛けて、セルの幅あたりにする。通過幅あたりのままだと 2.4 倍になり、フルード数 0.41 の流れで均等按分に戻る
  ! (2027-01-02 に直した。§283.29)
  mx = maxloc(d, 1)
  k = kn_side(b%inflow(ifl)%side(mx))
  frw = b%inflow(ifl)%q * wgt_dist(d(mx), b%inflow(ifl)%dist) * bcs%infl_cfac(mx,ifl) / wsum &
        * (geo%l8y(k) + geo%l8x(k)) / (hmx * sqrt(p%gg * hmx))
  alpha = min(1.0, max(0.0, 2.0 * (1.0 - frw)))
end subroutine


!----------------------------------------------------------------------
! 区間流入の配分モード別の重み(dist=1: 水深、dist=2: 通水能 h^{5/3})
!----------------------------------------------------------------------
function wgt_dist(h, dist) result(w)
  real, intent(in) :: h
  integer, intent(in) :: dist
  real :: w
  if (dist >= 2) then
    w = h**(5.0 / 3.0)
  else
    w = h
  end if
end function


!----------------------------------------------------------------------
! 区間流入の面の水深の床に使う Manning の等流水深 h_n = (q_c n / √S)^{3/5}
! (developer.md §89.25)。q_c はセル幅あたりの流量 = 面の通過幅あたりの
! 流量 q × 通過幅 l8(k) / 格子幅(正方セルの法線面では q の 0.41 倍)。
! S は流入セルから内側の近傍(面 k の反対側)への河床勾配(下り正。有効
! 重力の勾配補正は入れないので、補正ありの等流水深をわずかに下回る)、
! n は摩擦項と同じ粗度(動的粗度があればそれ)。内側の近傍が領域外・海、
! S <= 0、n <= 0 なら huge を返す(床は従来の h_c のまま)。近傍マスクの
! 読みは x 番兵ガードの内側で(§12)
!----------------------------------------------------------------------
function inflow_hn(g, s, i, j, k, q) result(hn)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, k
  real, intent(in) :: q
  real :: hn
  integer :: ii, jj
  real :: sl, rn, qc

  hn = huge(1.0)
  ii = i - din(k)
  jj = j - djn(k)
  if (g%x(ii,jj) <= 0) return
  if (g%sw(ii,jj) > 0) return
  sl = (s%z(i,j) - s%z(ii,jj)) / geo%w8dr(k)
  if (allocated(s%rnv)) then
    rn = s%rnv(i,j)
  else
    rn = g%rn(i,j)
  end if
  if (sl <= 0.0 .or. rn <= 0.0) return
  ! 東西辺の法線面は辺長 dy、南北辺は dx
  if (djn(k) == 0) then
    qc = q * geo%l8(k) / g%dy
  else
    qc = q * geo%l8(k) / g%dx
  end if
  hn = (qc * rn / sqrt(sl))**0.6
end function
!----------------------------------------------------------------------
! セル (i,j) の、辺 sd を横切る面 kf(1:3) に辺境界の値を書く。
! エッジ水深は外縁内側セルの水深 h をそのまま使う(質量は mn1 だけで
! 決まり厳密。uv は診断・移流参照用の同階層近似)。
! boundary_uvmn の contained にせず引数渡しの submodule 手続きとする:
! nvfortran は module 手続きの contained 内側への親 private の
! 二段ホスト結合を解決できない(TPR #27323 系。din 等が未宣言エラーに
! なる実発生)。単段のホスト結合(adv と同形)は解決できる
!----------------------------------------------------------------------
subroutine put_bc_faces(p, g, s, sx, i, j, kf, sd)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: i, j
  integer, intent(in) :: kf(1:3)
  integer, intent(in) :: sd
  integer :: m, k, in, jn, ie, je
  real :: h, hv, un, uc, eta_r, uve1, mne1, dh, cor
  real :: spd, dx_, dy_, wn, uch, wsum, ex, ey, cs, nsx, nsy, rx, ry
  logical :: chan
  integer :: idx, iext

  if (g%x(i,j) <= 0) return
  if (g%sw(i,j) > 0) return    ! 海セルは continuous が更新しないため対象外
  h = s%h(i,j)

  ! 辺の外向き法線(kf の軸面の法線)
  nsx = 0.0
  nsy = 0.0
  do m = 1, 3
    k = kf(m)
    if (din(k) == 0 .or. djn(k) == 0) then
      nsx = geo%n8x(k)
      nsy = geo%n8y(k)
    end if
  end do

  ! 自由流出の流向 d̂ と、面に立てる速度の元(§68.30):
  !  - 幅河道の境界セル(幅情報あり): d̂ は河道マスクの流向(chan_dir。
  !    qb_bound と同じ)、速度は上流側の河道エッジの流速 u_ch(d̂ への射影
  !    重み平均)。出口合計 = max(u_ch, uc)·h·W で一様流が不動点になる。
  !    再構成したセル流速を使うと、終端セルの流速が開面側へ回転して流向に
  !    垂直な面にも流出が立ち、最終セルの水深が下がる(自己強化)
  !  - それ以外: d̂ はセル流速の向き(静止水は辺の外向き法線 = kf の軸面)。
  !    段落ち速度 uc を d̂ 向きのベクトルとして各面の法線に射影する
  chan = .false.
  uch = 0.0
  if (chn%have_width .and. g%rw(i,j) > 0) then
    if (g%wrw(i,j) > 0.0) chan = chan_dir(g, i, j, dx_, dy_)
  end if
  if (chan) then
    wsum = 0.0
    do k = 1, 8
      in = i + din(k)
      jn = j + djn(k)
      if (in < 1 .or. in > dcp%nx_g .or. jn < 1 .or. jn > dcp%ny_g) cycle
      if (g%x(in,jn) <= 0 .or. g%sw(in,jn) > 0 .or. g%rw(in,jn) <= 0) cycle
      ex = -geo%n8x(k)                        ! 近傍 → 自セルの向き
      ey = -geo%n8y(k)
      cs = ex * dx_ + ey * dy_
      if (cs <= 0.0) cycle                ! 上流側(流向に沿う近傍)だけ
      ie = i + die(k)
      je = j + dje(k)
      if (je < dcp%jsh - 1 .or. je > dcp%jeh) cycle
      ! エッジ流速(自セル → 近傍が正)の逆符号 = 近傍から自セルへの流速
      uch = uch - sign_e(k) * sx%uv(ke(k), ie, je) * cs
      wsum = wsum + cs
    end do
    if (wsum > 0.0) then
      uch = uch / wsum
    else
      chan = .false.
    end if
  end if
  if (.not. chan) then
    spd = sqrt(s%u(i,j)**2 + s%v(i,j)**2)
    if (spd > 0.0) then
      dx_ = s%u(i,j) / spd
      dy_ = s%v(i,j) / spd
    else
      dx_ = nsx
      dy_ = nsy
    end if
  end if
  ! 長波放射の向き: 辺の外向き法線(幅河道の境界セルは q_b と同じ河道の
  ! 流向 d̂)。3 面に同じ値を置くと自然幅の 1.24 倍で透過するため、自由
  ! 流出と同じく法線に射影する(§68.30)
  if (chan) then
    rx = dx_
    ry = dy_
  else
    rx = nsx
    ry = nsy
  end if


  do m = 1, 3
    k = kf(m)
    in = i + din(k)
    jn = j + djn(k)
    if (.not. bc_open_face(in, jn)) cycle  ! 角の斜め面は両辺 open が条件
    ie = i + die(k)
    je = j + dje(k)
    ! スロット行が自ランクの書き込み範囲(js-1..je)外ならスキップ
    if (je < dcp%js - 1 .or. je > dcp%je) cycle
    if (h < p%dd) then
      uve1 = 0
      mne1 = 0
    else
      select case (bcs%f_bc_side(sd))
      case (e_bc_outflow)
        ! 自由流出(洪水向け): 前進してきた流れは自速度のまま通過させ
        ! (段落ち式が射流を絞って堰き止めるのを防ぐ)、滞留水は
        ! 段落ち(自由越流。rivermouth_drop と同式)で抜く。
        ! max により流入は起きない(uc > 0)
        ! 段落ち速度 uc は流向 d̂ のベクトル uc·d̂ として面法線に射影する
        ! (max(n̂·d̂, 0)。流向に垂直・逆向きの面には段落ちを立てない)。
        ! ENC の配分 Σ l8·n̂ = dx により 3 面の合計が uc·h·dx(自然幅)になる
        ! (以前は 3 面すべてに uc を置き、軸方向の静止水で 1.24 dx、対角
        ! 河道の終端では流向に垂直な面の段落ちで最終セルの水深が下がって
        ! いた。§68.26 追補・§68.30)
        uc = ((2. / 3.)**(3. / 2)) * sqrt(p%gg * h)  ! 段落ち速度
        wn = max(geo%n8x(k) * dx_ + geo%n8y(k) * dy_, 0.0)
        if (chan) then
          uve1 = max(uch, uc) * wn               ! 幅河道の終端: 河道流速の射影
        else
          un = s%u(i,j) * geo%n8x(k) + s%v(i,j) * geo%n8y(k)   ! セル流速の面法線成分
          uve1 = max(un, uc * wn)
        end if
        mne1 = uve1 * h
        if (sct%have_sect) mne1 = uve1 * sect_v(h, sct%sdep(i,j), sct%sfl(i,j))   ! 断面積ベース(§68.28)
      case default   ! e_bc_radiation
        ! 長波放射(津波向け): 静水(η=η_ref)ではフラックスゼロ、
        ! 水位偏差に比例して透過。負値=流入(引き波)も許す。
        ! 乾いたセルは上の h<dd 分岐でゼロ(境界からの再湿潤はしない)。
        ! 基準水位は境界セルごと(W/E は j、N/S は i で引く)
        if (sd == e_side_w .or. sd == e_side_e) then
          idx = j
        else
          idx = i
        end if
        wn = max(geo%n8x(k) * rx + geo%n8y(k) * ry, 0.0)
        iext = 0
        if (bcs%have_ext) iext = bcs%bc_ext_idx(idx, sd)
        if (iext > 0) then
          ! 外部データ付き放射(Flather。nesting_plan §15.2): 外部の外向き法線流速
          ! u_n,e と水位 η_e を供給者(ネスト)から受け、u_n = u_n,e + √(g/h)(η − η_e)
          ! を面に射影する(括弧の内側で和をとってから射影。u_n,e = 0・η_e = 基準
          ! 水位なら従来式と同値)。供給側が無効(親が乾いている等)なら面を閉じる
          if (bcs%bc_ext_act(iext)) then
            uve1 = (bcs%bc_ext_une(iext) + sqrt(p%gg / max(h, p%dv)) * (s%z(i,j) + h - bcs%bc_ext_eta(iext))) * wn
          else
            uve1 = 0.0
          end if
        else
          eta_r = bcs%bc_eta_cell(idx, sd)
          uve1 = sqrt(p%gg / max(h, p%dv)) * (s%z(i,j) + h - eta_r) * wn
        end if
        mne1 = uve1 * h
        if (sct%have_sect) mne1 = uve1 * sect_v(h, sct%sdep(i,j), sct%sfl(i,j))   ! 断面積ベース(§68.28)
      end select
      ! 家屋の空隙率(fn_gv。§148): 自由流出・放射の面の流量も、空隙の中の流速 × 水深 × 通過率
      ! (枠の面の通過率は自セルの空隙率)。区間流入(与えた流量)には掛けない
      if (chn%have_gvw) mne1 = mne1 * s%gv(i,j)
      ! 過大な流出の抑制(流出方向のみ。momentum の抑制と同型で、
      ! 境界面ではフラグによらず適用。河道幅有効時は境界面の通過幅係数
      ! frw(§68.26。連続式が同じ係数を乗じる)と平面積率 wfrac で換算)
      dh = mne1 * geo%mn2dh(k) / s%gv(i,j)
      if (chn%have_frw) dh = dh * chn%frw(ke(k), ie, je)
      if (chn%have_width) dh = dh / chn%wfrac(i,j)
      ! σ 有効時は矩形換算水深(体積)で判定する(momentum の抑制と同じ。
      ! 真の水深 h で判定すると σ < 1 の分だけ抜きすぎて負の水深になり、
      ! 自由流出の終端セルが発散する。§68.27)
      hv = h
      if (sct%have_sect) hv = sect_v(h, sct%sdep(i,j), sct%sfl(i,j))
      if (dh > 0 .and. hv - dh <= 0) then
        cor = max(hv - p%dd, 0.0) / dh
        uve1 = uve1 * cor
        mne1 = mne1 * cor
      end if
    end if
    sx%uv(ke(k), ie, je) = sign_e(k) * uve1
    sx%mn1(ke(k), ie, je) = sign_e(k) * mne1
  end do
end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の辺のセル (i,j) の境界面(kf の 3 面)を put_neumann_face で書く。
! 面の選別は put_bc_faces と同じ(無効なセル、角の斜め面の両辺 open、スロット行の
! 書き込み範囲)。海セル(fn_sw)の面だけは、put_bc_faces と違って、ほかのセルと同じに書く: 内部の
! 面の運動方程式(momentum)が海セルの辺も解いていて、適応的ルンゲクッタの途中の段(calc_kth_flux)が、
! 相手の海セルに出入りする流量をすべて読むため(書かないと、海のとなりの辺の行だけ値が違う。§238)。
! 初期化の呼び出し(ini = 真)では、同じ面に、初めの流速と流量を置く(init_neumann_face。§240)。
! 角の斜めの面は、2 つの辺がどちらも型 3 のときだけ、西・東の辺の番で 1 回書く(北・南の辺の番でも書くと、1 ステップに
! 2 回進み、摩擦などが 2 倍にかかる)。もう一方が別の型なら、その型の式の値のままにする(辺に沿って、ほかの行・列の面と
! 同じ値になる。§240)。
! 従来の型の put_bc_faces とは呼び出し元(boundary_uvmn)で分ける(§90)
!----------------------------------------------------------------------
subroutine put_neumann_faces(p, g, s, sx, i, j, kf, ini)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: i, j
  integer, intent(in) :: kf(1:3)
  logical, intent(in) :: ini
  integer :: m, k, in, jn, ie, je, im, jm
  logical :: ok

  if (g%x(i,j) <= 0) return
  do m = 1, 3
    k = kf(m)
    in = i + din(k)
    jn = j + djn(k)
    if (.not. bc_open_face(in, jn)) cycle
    if ((in < 1 .or. in > dcp%nx_g) .and. (jn < 1 .or. jn > dcp%ny_g)) then
      call bc_neumann_cell(in, jn, ok, im, jm)     ! 角の斜めの面(ok = 2 つの辺がどちらも型 3)
      if (.not. ok .or. din(kf(1)) == 0) cycle
    end if
    ie = i + die(k)
    je = j + dje(k)
    if (je < dcp%js - 1 .or. je > dcp%je) cycle
    if (ini) then
      call init_neumann_face(p, s, sx, i, j, k, in, jn, ie, je)
    else
      call put_neumann_face(p, g, s, sx, i, j, k, in, jn, ie, je)
    end if
  end do
end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の境界面の、初めの流速と流量(put_neumann_faces が初期化のときに面ごとに呼ぶ。§240)
!   内部の面(init_enc_status)と同じ規則で、相手を鏡像セルにする: 流速は、自セルと鏡像セルの初めの流速の平均を
!   面の向きに射影した値、流量は uv·he(init_edge_mn)。運動方程式を静止から 1 ステップ解いた値を置くと、初めの流速
!   (u0・v0)を与えた計算で、辺の面だけが止まった状態から始まり、辺が壁のように働いて水位と流れが大きく変わる
!----------------------------------------------------------------------
subroutine init_neumann_face(p, s, sx, i, j, k, in, jn, ie, je)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: i, j, k, in, jn, ie, je
  integer :: im, jm                ! 鏡像セル
  real :: ue, ve, uve
  im = min(max(in, 1), dcp%nx_g)
  jm = min(max(jn, 1), dcp%ny_g)
  ue = (s%u(i,j) + s%u(im,jm)) / 2
  ve = (s%v(i,j) + s%v(im,jm)) / 2
  uve = ue * geo%n8x(k) + ve * geo%n8y(k)
  sx%uv(ke(k), ie, je) = sign_e(k) * uve
  sx%mn1(ke(k), ie, je) = sign_e(k) * init_edge_mn(p, s, i, j, k, im, jm, uve)
end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の境界面(型 3。put_neumann_faces から面ごとに呼ぶ。§90)
!   枠外の相手セルを、辺の法線方向に枠内へ寄せたセル(鏡像。角の外は両方向に寄せる)と
!   みなし、境界面の運動方程式を内部の面と同じ calc_kth_flux で解く。法線方向の水位・
!   地盤の勾配が 0 になり、圧力勾配は鏡像セルとの差 = 境界に沿う成分だけが残る。岸沿いに
!   一様な流れでは内部の面と同じ式になり、流入(負の流速)も許す。鏡像セルが海セル(fn_sw)でも、
!   内部の陸と海の境の面と同じく、海セルの水位・水深を相手に解く(§238。相手を自セルに替えて
!   勾配 0 で解くと、辺に接する行だけ海との水位差が足りず、海のとなりの流れが乱れる)。
!   鏡像セルが無効(領域マスクの外など)なら、内部の、無効なセルへの面と同じく閉じる
!   (bc_open_face が選ばない。§230。自セルに替えて解くと、圧力の勾配がないまま波の外力などで
!   流れ続け、岸に沿う流れが壁ぎわで乱れる)。
!   内部の面(calc_kth_momentum)に合わせる規則:
!   両側が乾いたときだけ閉じる、適応的ルンゲクッタの判定、河口の段落ち(rivermouth_drop)、
!   過大な流出の抑制(流出は自セル、流入は鏡像セルが送り手。通過幅係数と動的振り替えの係数 =
!   bc_neumann_fwd を掛ける)。移流の項は、運動量保存形(f_advection_scheme = 2, 3)なら、この面の検査体積を
!   枠外を鏡像で読んで求めた値(m_swflow_enc_adv の adv_neumann。§90.19。辺の法線方向に
!   一つ内側の内部の面の値を写していた 2026-10-28 までは、流入側で正帰還の発散があった。
!   §90.16。内部の面のステンシルの枠外も移流の側が鏡像を読む = mirror_cell)。
!   拡散項は、鏡像セルとの平均(diff_edge と同じ式。辺のセルの拡散は diff_neumann が鏡像で
!   求める)を足す(外に同じ流れが続く。持たないと岸沿いに一様な沿岸流で辺の行だけ拡散が
!   欠けて発散した。§90.12)。旧スキーム 1 の移流は枠の端のセルで 0 になる既存の規約のまま
!   持たない。
!   堤防・海岸堤防が辺を横切る所では、壁の両側のセルが辺に沿って並ぶので、斜めの面が自セルと、壁の向こうのセルの
!   鏡像を結ぶ。壁は辺の外へまっすぐ続くとみなして、内部の面と同じ手続き(bank_wall・seawall_wall)で上書きする
!   (§220。上書きしないと、水位が天端より低くても壁の向こうへ水が抜ける)。水田の区画は格子の外周のセルに置けない
!   (m_paddy が起動時に止める)ので、畦畔が辺を横切ることはない。
!   従来の型(put_bc_faces)とは別の手続きにして、振り分けも put_bc_faces の外
!   (boundary_uvmn)で行い、従来の経路の命令列を変えない(reference が -Ofast の
!   ビルドの値だったときに選んだ形。put_bc_faces の面のループの中で振り分けると、
!   -Ofast で波を使わない既存の reference が最終桁でずれた。§90。既定のビルドの
!   reference(§169)では、この理由はもう当たらず、put_bc_faces のループの中で
!   振り分けてよい。§171.4)。
!   境界面の流速・流量そのものを一つ内側の面から写す方式は、境界の行の水位と境界の
!   流量の正帰還で発散した(W2 の検証。§90)
!----------------------------------------------------------------------
subroutine put_neumann_face(p, g, s, sx, i, j, k, in, jn, ie, je)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: i, j, k, in, jn, ie, je
  integer :: im, jm                ! 鏡像セル
  logical :: other                 ! 鏡像が自セルでなく、面に通過幅がある(壁が間に立ちうる)
  logical :: bank                  ! 堤防の壁の面(内部の面と同じく、適応的ルンゲクッタの判定をしない)
  real :: h, hv, dh, cor, uve0, mne0, uve1, mne1, hee, maglim, tae0

  h = s%h(i,j)
  im = min(max(in, 1), dcp%nx_g)
  jm = min(max(jn, 1), dcp%ny_g)
  if (h < p%dd .and. s%h(im,jm) < p%dd) then
    uve1 = 0
    mne1 = 0
  else
    tae0 = 0.0
    if (bcs%adv_neumann) then
      ! 移流項はこの面の検査体積で adv_neumann が求めた値(§90.19)
      tae0 = sign_e(k) * tx_mod%tae(ke(k), ie, je)
      if (chn%adv_drop_rw) then
        if (g%rw(i,j) > 0 .or. g%rw(im,jm) > 0) tae0 = 0.0
      end if
    end if
    if (opt%have_diff) then
      ! 拡散項: 自セルと鏡像セルの平均の法線投影(diff_edge と同じ式を書く。reference が -Ofast の
      ! ビルドの値だったときは、diff_edge の呼び出しをここに増やすと、内部の面の拡散
      ! (calc_kth_momentum)の命令列が -Ofast・LTO で変わり、側方 Neumann のない拡散項の計算
      ! (test/diffusion)が最終桁でずれた。§90.12。既定のビルドの reference(§169)では、
      ! この理由はもう当たらない。§171.4)
      tae0 = tae0 + (td_mod%td(1,i,j) + td_mod%td(1,im,jm)) / 2 * geo%n8x(k) &
                  + (td_mod%td(2,i,j) + td_mod%td(2,im,jm)) / 2 * geo%n8y(k)
    end if
    ! 段波の先頭だけに働く人工粘性(f_bore_visc = 1。§283)。内部の面と同じ式で、相手は鏡像セル。ないと、岸に沿う向きの
    ! 一様な流れで、辺の面だけ力が欠けて一様でなくなる
    if (opt%f_bore_visc > 0) tae0 = tae0 + bore_edge(p, s, sx, i, j, k, im, jm)
    if (allocated(s%wvgx)) then
      ! 波の外力から、辺の法線方向の勾配による分を除く。この面では、その向きの水位の勾配を 0 とするので、残すと、
      ! 釣り合う相手のない力になって、辺を横切る流れを起こす(§271)
      tae0 = tae0 - s%wv_ramp * 0.5 * ((s%wvgx(i,j) + s%wvgx(im,jm)) * geo%n8x(k) &
                                       + (s%wvgy(i,j) + s%wvgy(im,jm)) * geo%n8y(k)) / s%wv_rho &
                    / max((h + s%h(im,jm)) / 2, p%dv)
    end if
    uve0 = sign_e(k) * sx%uv(ke(k), ie, je)
    mne0 = sign_e(k) * sx%mn(ke(k), ie, je)
    call calc_kth_flux(p, g, s, sx, uve0, tae0, i, j, k, im, jm, 0, uve1, mne1, hee)
    ! 自セルと鏡像セルの間の仮想壁面(内部の面 calc_kth_momentum と同じ判定・同じ順。§220)
    other = (im /= i .or. jm /= j) .and. .not. geo%skip8(k)
    bank = .false.
    if (other .and. chn%have_bank) bank = bank_edge(g, s, i, j, im, jm)
    if (opt%f_adaptive_runge > 0 .and. .not. bank) then
      maglim = opt%p_adprunge_thresh
      if ((mne0 >= 0 .and. (mne1 > mne0 * maglim .or. mne1 < mne0 / maglim)) .or. &
          (mne0 < 0  .and. (mne1 < mne0 * maglim .or. mne1 > mne0 / maglim))) then
        call calc_kth_flux(p, g, s, sx, uve0, tae0, i, j, k, im, jm, 1, uve1, mne1, hee)
      end if
    end if
    if (other) then
      if (opt%f_rivermouth_drop > 0) call rivermouth_drop(p, g, s, i, j, im, jm, uve1, mne1)
      if (chn%have_bank) call bank_wall(p, g, s, i, j, k, im, jm, uve1, mne1)
      if (chn%have_swall) call seawall_wall(p, g, s, i, j, k, im, jm, uve1, mne1)
    end if
    if (opt%f_exflux_reduction > 0 .and. mne1 < 0.0) then
      dh = -mne1 * geo%mn2dh(k) / s%gv(im,jm)
      if (chn%have_frw) dh = dh * chn%frw(ke(k), ie, je)
      if (chn%have_fwd) dh = dh * chn%fwd(ke(k), ie, je)
      if (chn%have_width) dh = dh / chn%wfrac(im,jm)
      hv = s%h(im,jm)
      if (sct%have_sect) hv = sect_v(hv, sct%sdep(im,jm), sct%sfl(im,jm))
      if (hv - dh <= 0) then
        cor = max(hv - p%dd, 0.0) / dh
        uve1 = uve1 * cor
        mne1 = mne1 * cor
      end if
    end if
  end if
  ! 過大な流出の抑制(流出方向。送り手は自セル。put_bc_faces の共通の抑制と同じ形に
  ! 動的振り替えの係数を加える)
  dh = mne1 * geo%mn2dh(k) / s%gv(i,j)
  if (chn%have_frw) dh = dh * chn%frw(ke(k), ie, je)
  if (chn%have_fwd) dh = dh * chn%fwd(ke(k), ie, je)
  if (chn%have_width) dh = dh / chn%wfrac(i,j)
  hv = h
  if (sct%have_sect) hv = sect_v(h, sct%sdep(i,j), sct%sfl(i,j))
  if (dh > 0 .and. hv - dh <= 0) then
    cor = max(hv - p%dd, 0.0) / dh
    uve1 = uve1 * cor
    mne1 = mne1 * cor
  end if
  sx%uv(ke(k), ie, je) = sign_e(k) * uve1
  sx%mn1(ke(k), ie, je) = sign_e(k) * mne1
end subroutine


!----------------------------------------------------------------------
! 近傍 (in,jn) が格子枠外で、その面が横切る辺が全て開いているか。
! 型はセル別(bt_cell)で引く: 法線面のゴースト(枠外座標が1軸のみ)は
! 対応するセルの面型を参照し、流入区間の上書き(e_bc_inflow)が効く。
! 角の斜め面はゴースト座標が両軸とも枠外になり、添字が範囲外の辺は
! 辺の型(f_bc_side)に落ちる=従来どおり両辺 open が条件(壁の水密性)。
! 枠内の x=0(無効セル)への面は常に閉(偽を返す)。
! 側方 Neumann の辺の外は鏡像なので、辺に接する無効なセルの外(鏡像が無効なセル)への
! 斜めの面も閉じる(nm_void。§230)。角の外の鏡像は自セルなので当たらない
!----------------------------------------------------------------------
pure module function bc_open_face(in, jn) result(op)
  integer, intent(in) :: in, jn
  logical :: op
  op = (in < 1 .or. in > dcp%nx_g .or. jn < 1 .or. jn > dcp%ny_g)
  if (.not. op) return
  if (in < 1        .and. bc_face_type(e_side_w, jn) == e_bc_wall) op = .false.
  if (in > dcp%nx_g .and. bc_face_type(e_side_e, jn) == e_bc_wall) op = .false.
  if (jn < 1        .and. bc_face_type(e_side_n, in) == e_bc_wall) op = .false.
  if (jn > dcp%ny_g .and. bc_face_type(e_side_s, in) == e_bc_wall) op = .false.
  if (.not. bcs%have_nm_void) return
  if (jn >= 1 .and. jn <= dcp%ny_g) then           ! 西・東の辺の外
    if (bcs%nm_void(jn, merge(e_side_w, e_side_e, in < 1))) op = .false.
  else if (in >= 1 .and. in <= dcp%nx_g) then      ! 北・南の辺の外
    if (bcs%nm_void(in, merge(e_side_n, e_side_s, jn < 1))) op = .false.
  end if
end function


!----------------------------------------------------------------------
! 枠外の位置 (id,jd) が側方 Neumann の辺だけの外か(ok)。真なら (im,jm) に鏡像セル
! (辺の法線方向に枠内へ寄せたセル。角の外は両方向に寄せる)を返す。法線面の外は
! セル別の面型、角の外は両辺の型で引く(bc_open_face と同じ)。境界面の運動方程式
! (put_neumann_face)と開口の動的振り替え(sblk)が同じ鏡像を使う(§90)
!----------------------------------------------------------------------
pure module subroutine bc_neumann_cell(id, jd, ok, im, jm)
  integer, intent(in) :: id, jd
  logical, intent(out) :: ok
  integer, intent(out) :: im, jm
  ok = .true.
  if (id < 1)        ok = ok .and. bc_face_type(e_side_w, jd) == e_bc_neumann
  if (id > dcp%nx_g) ok = ok .and. bc_face_type(e_side_e, jd) == e_bc_neumann
  if (jd < 1)        ok = ok .and. bc_face_type(e_side_n, id) == e_bc_neumann
  if (jd > dcp%ny_g) ok = ok .and. bc_face_type(e_side_s, id) == e_bc_neumann
  im = min(max(id, 1), dcp%nx_g)
  jm = min(max(jd, 1), dcp%ny_g)
end subroutine


!----------------------------------------------------------------------
! セル (i,j) から枠外の位置 (in,jn) への面が、側方 Neumann の辺の面で、別のセルの鏡像へ向かうか(ok)。真なら
! (im,jm) に鏡像のセルを返す(§220)
!   辺に沿って隣り合う 2 セルの間に仮想壁面(堤防・海岸堤防)があるとき、壁をまたぐ境界の面はこの面だけ。
!   壁の式で流量を決める面(put_neumann_face)と、壁の長さ・開口を数える面(m_swflow_enc_channel の
!   wall_length_init・bank_init・bound_opening など)を、同じ判定でそろえる。鏡像の規則は put_neumann_face と同じ:
!   鏡像か自セルが海セル(fn_sw)でも、内部の辺と同じに扱い(= 真。§238)、鏡像が無効なら閉じた面(= 偽。§230)。
!   辺の法線方向の面と、角の斜めの面は、鏡像が自セルなので偽。斜めの辺に通過幅のない計算(p_diagratio = 0)も
!   偽。面を put_neumann_face が書くのは辺の型(f_bc_side)が型 3 のときなので、セル別の面型(区間流入の上書き)
!   ではなく辺の型を見る
!----------------------------------------------------------------------
pure module subroutine bc_neumann_link(g, i, j, in, jn, ok, im, jm)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j, in, jn
  logical, intent(out) :: ok
  integer, intent(out) :: im, jm
  integer :: sd
  ok = .false.
  im = i
  jm = j
  if (.not. bcs%have_neumann .or. geo%skip8(1)) return
  if (in < 1) then
    sd = e_side_w
  else if (in > dcp%nx_g) then
    sd = e_side_e
  else if (jn < 1) then
    sd = e_side_n
  else if (jn > dcp%ny_g) then
    sd = e_side_s
  else
    return                                  ! 枠の中
  end if
  if (bcs%f_bc_side(sd) /= e_bc_neumann) return
  if (g%x(i,j) <= 0) return
  im = min(max(in, 1), dcp%nx_g)
  jm = min(max(jn, 1), dcp%ny_g)
  if (im == i .and. jm == j) return         ! 法線方向の面・角の斜めの面
  if (g%x(im,jm) <= 0) then
    im = i
    jm = j
    return
  end if
  ok = bc_open_face(in, jn)
end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の辺の境界面の動的振り替え係数 fwd(build_fwd の後に呼ぶ。§90)
!   境界面(枠外へ出る面)の係数に、辺の法線方向に一つ内側へ平行移動した内部の面の
!   係数を写す(岸沿いに一様な流れで境界の行の通過幅が内部の行と一致する)。
!   エッジの格納(build_fwd と同じ): 成分4 (a,b)-(a+1,b)、成分2 (a,b)-(a,b+1)、
!   成分1 (a,b)-(a+1,b+1)、成分3 (a,b+1)-(a+1,b)。
!     N 辺: 格納行 0 の成分 1〜3 ← 行 1     S 辺: 格納行 ny の成分 1〜3 ← 行 ny−1
!     W 辺: 格納列 0 の成分 1・3・4 ← 列 1  E 辺: 格納列 nx の成分 1・3・4 ← 列 nx−1
!   写すのは build_fwd がこのステップに構築した行 jlo..jhi(全ランクが同じ入力から
!   冗長に構築するので決定的)。W・E を先に、N・S を後に写す(角の斜め面は N・S の
!   写しが有効。境界面の流速の処理順と同じ)。区間流入のセルの面は写さない。
!   格納の列 0・nx が確保範囲(列窓 ± ハロ)の外なら、その辺に接する有効セルが
!   ないので何もしない
!   仮想壁面が絡む面は、この後で親の fwd_edge_walls が直す(f_wall_length = 1。§220)
!----------------------------------------------------------------------
module subroutine bc_neumann_fwd(jlo, jhi)
  integer, intent(in) :: jlo, jhi
  integer :: i, j, i1, i2
  integer :: nx, ny
  nx = dcp%nx_g
  ny = dcp%ny_g
  i1 = max(0, lbound(chn%fwd, 2))
  i2 = min(nx, ubound(chn%fwd, 2))
  if (bcs%f_bc_side(e_side_w) == e_bc_neumann .and. nx >= 2 .and. i1 == 0) then
    do j = jlo, jhi
      if (bc_face_type(e_side_w, j) /= e_bc_neumann) cycle
      chn%fwd(4, 0, j) = chn%fwd(4, 1, j)
      if (j < ny) chn%fwd(1, 0, j) = chn%fwd(1, 1, j)
      if (j < ny) chn%fwd(3, 0, j) = chn%fwd(3, 1, j)
    end do
  end if
  if (bcs%f_bc_side(e_side_e) == e_bc_neumann .and. nx >= 2 .and. i2 == nx) then
    do j = jlo, jhi
      if (bc_face_type(e_side_e, j) /= e_bc_neumann) cycle
      chn%fwd(4, nx, j) = chn%fwd(4, nx - 1, j)
      if (j < ny) chn%fwd(1, nx, j) = chn%fwd(1, nx - 1, j)
      if (j < ny) chn%fwd(3, nx, j) = chn%fwd(3, nx - 1, j)
    end do
  end if
  if (bcs%f_bc_side(e_side_n) == e_bc_neumann .and. ny >= 2 .and. jlo <= 1) then
    do i = i1, i2
      if (i >= 1 .and. bc_face_type(e_side_n, i) /= e_bc_neumann) cycle
      chn%fwd(1:3, i, 0) = chn%fwd(1:3, i, 1)
    end do
  end if
  if (bcs%f_bc_side(e_side_s) == e_bc_neumann .and. ny >= 2 .and. jhi >= ny) then
    do i = i1, i2
      if (i >= 1 .and. bc_face_type(e_side_s, i) /= e_bc_neumann) cycle
      chn%fwd(1:3, i, ny) = chn%fwd(1:3, i, ny - 1)
    end do
  end if
end subroutine


!----------------------------------------------------------------------
! 枠外近傍 (in,jn) への面が区間流入の法線面か(1 軸だけ枠外で、その辺の
! セル別面型が e_bc_inflow)。通過幅係数の構築が流入面を除外するため
! (規定流量は面幅で按分した mn1 のまま連続式が取り込む。§68.26)
!----------------------------------------------------------------------
module function bc_inflow_face(in, jn) result(r)
  integer, intent(in) :: in, jn
  logical :: r
  logical :: ox, oy
  r = .false.
  ox = (in < 1 .or. in > dcp%nx_g)
  oy = (jn < 1 .or. jn > dcp%ny_g)
  if (ox .eqv. oy) return                   ! 枠内、または角の斜め面
  if (ox) then
    if (in < 1) then
      r = bc_face_type(e_side_w, jn) == e_bc_inflow
    else
      r = bc_face_type(e_side_e, jn) == e_bc_inflow
    end if
  else
    if (jn < 1) then
      r = bc_face_type(e_side_n, in) == e_bc_inflow
    else
      r = bc_face_type(e_side_s, in) == e_bc_inflow
    end if
  end if
end function


!----------------------------------------------------------------------
! 枠内セル (i,j) から枠外近傍 (in,jn) への面が、区間流入が作った面で水が出ていけない
! 面か(m_geomorph の掃流砂の開境界面が、ここからは流出させない。developer.md §19.12):
!   - 区間流入の法線面(1 軸だけ枠外で、同じ行(列)のセル別面型が e_bc_inflow)。
!     水は節 2 の規定流量で入るだけ
!   - 壁の辺の斜め面で、流入区間の行(列)のゴーストに触れるために開いた面
!     (bc_open_face が真になるのは bt_cell の上書きのため)。壁の辺は節 1 が面を
!     書かないので、水の流束は 0
! 開いた辺(壁でない辺)の斜め面は節 1 の辺の式で水が出入りするので偽。角の斜め面
! (両軸とも枠外)は辺の型で決まるので偽。bt_cell と f_bc_side だけを読むので、
! 判定は全ランク同値
!----------------------------------------------------------------------
pure module function bc_inflow_nooutflow(i, j, in, jn) result(r)
  integer, intent(in) :: i, j, in, jn
  logical :: r
  logical :: ox, oy
  integer :: sd, idx
  r = .false.
  ox = (in < 1 .or. in > dcp%nx_g)
  oy = (jn < 1 .or. jn > dcp%ny_g)
  if (ox .eqv. oy) return                   ! 枠内、または角の斜め面
  if (ox) then
    sd = merge(e_side_w, e_side_e, in < 1)
    idx = jn
  else
    sd = merge(e_side_n, e_side_s, jn < 1)
    idx = in
  end if
  if (bc_face_type(sd, idx) /= e_bc_inflow) return
  if (in == i .or. jn == j) then
    r = .true.                              ! 法線面
  else
    r = (bcs%f_bc_side(sd) == e_bc_wall)    ! 斜め面: 壁の辺なら上書きだけで開いた面
  end if
end function


!----------------------------------------------------------------------
! 枠内セル (i, j) が区間流入の法線面を持つ外縁セルか(外縁の行・列にあり、
! その辺のセル別面型が e_bc_inflow。角セルは両辺を見る)。
! 運動量保存形移流(adv_prepare_mc)が、このセルから区間の内側へ向かうエッジ
! (bc_inflow_inward)を移流の対象から外すために使う(§68.40)。bt_cell は
! 全ランクが同じ list から構築するので判定は全ランク同値(ハロ行のセルも含む)。
! 閉じた流入面(受け口係数 0 の角セル)も面型は e_bc_inflow のまま=真
!----------------------------------------------------------------------
module function bc_inflow_cell(i, j) result(r)
  integer, intent(in) :: i, j
  logical :: r
  r = .false.
  if (i == 1        .and. bc_face_type(e_side_w, j) == e_bc_inflow) r = .true.
  if (i == dcp%nx_g .and. bc_face_type(e_side_e, j) == e_bc_inflow) r = .true.
  if (j == 1        .and. bc_face_type(e_side_n, i) == e_bc_inflow) r = .true.
  if (j == dcp%ny_g .and. bc_face_type(e_side_s, i) == e_bc_inflow) r = .true.
end function


!----------------------------------------------------------------------
! 枠内セル同士のエッジ (i, j)-(in, jn) が区間流入の外縁セルから区間の内側へ
! 向かうか(§68.40 の改定。2026-10-29)。片方だけが区間流入の外縁セル c で、
! c の流入面のどれかの辺について、もう片方 n をその辺へ射影した位置(西・
! 東辺なら n の行、北・南辺なら n の列)の面が流入面のとき真 = 流入面から
! 内側への法線エッジと、区間の幅の中の斜めエッジ。面に沿うエッジ(両端とも
! 流入セル)と、区間の両端から区間の外へ出る軸・斜めエッジは偽。
! 運動量保存形移流(adv_prepare_mc)がこのエッジだけ移流項を 0 にし、
! calc_kth_momentum がこのエッジの流速にエネルギー上限を掛ける(§68.40 の
! 改定 2)ために使う。bt_cell だけを読むので判定は全ランク同値(ハロ行の
! セルも含む)
!----------------------------------------------------------------------
module function bc_inflow_inward(i, j, in, jn) result(r)
  integer, intent(in) :: i, j, in, jn
  logical :: r
  integer :: ic, jc, kn, ln

  r = .false.
  if (bc_inflow_cell(i, j) .eqv. bc_inflow_cell(in, jn)) return
  if (bc_inflow_cell(i, j)) then
    ic = i;  jc = j;  kn = in; ln = jn
  else
    ic = in; jc = jn; kn = i;  ln = j
  end if
  if (ic == 1 .and. bc_face_type(e_side_w, jc) == e_bc_inflow) &
    r = r .or. bc_face_type(e_side_w, ln) == e_bc_inflow
  if (ic == dcp%nx_g .and. bc_face_type(e_side_e, jc) == e_bc_inflow) &
    r = r .or. bc_face_type(e_side_e, ln) == e_bc_inflow
  if (jc == 1 .and. bc_face_type(e_side_n, ic) == e_bc_inflow) &
    r = r .or. bc_face_type(e_side_n, kn) == e_bc_inflow
  if (jc == dcp%ny_g .and. bc_face_type(e_side_s, ic) == e_bc_inflow) &
    r = r .or. bc_face_type(e_side_s, kn) == e_bc_inflow
end function


!----------------------------------------------------------------------
! 区間流入の外縁セル (i, j) の供給流速 (m/s): 流入面から入る流量をセル幅
! あたりに直した q(前ステップの面流束 mn(通過幅あたり)× 通過幅の割合
! l8y(4)・l8x(2)。正方セルの法線面では通過幅あたりの q の 0.41 倍で、
! inflow_hn の qc と同じ換算)の、セルのすべての流入面の和を水深で割った値。
! ただし、どれかの流入面で、q の内側の近傍への河床勾配での等流が射流になる
! (急勾配。supercritical_face)セルだけで、緩勾配のセルは 0 を返す。
! 角セル(辺ごとに複製した 2 面から流入する。m_boundary)は 2 面の和を
! 数える。calc_kth_momentum の内側エッジのエネルギー上限が上流側の速さに
! 使う(§68.40 の改定 2)。
! 読む面の mn は、西・東面が流入セルと同じ行(コミット済みの行 js-1..je)、
! 北面が行 0、南面が行 ny で、どちらも行 1・ny の所有ランクだけが読む
! (内側へのエッジを流入セルの行で計算するランク)ので、常に有効
!----------------------------------------------------------------------
module function bc_inflow_supply_speed(p, g, s, sx, i, j) result(v)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  integer, intent(in) :: i, j
  real :: v
  real :: q
  logical :: inw, ine, inn, ins, steep

  inw = i == 1        .and. bc_face_type(e_side_w, j) == e_bc_inflow
  ine = i == dcp%nx_g .and. bc_face_type(e_side_e, j) == e_bc_inflow
  inn = j == 1        .and. bc_face_type(e_side_n, i) == e_bc_inflow
  ins = j == dcp%ny_g .and. bc_face_type(e_side_s, i) == e_bc_inflow
  q = 0.0
  if (inw) q = q + abs(sx%mn(4, 0, j)) * geo%l8y(4)
  if (ine) q = q + abs(sx%mn(4, i, j)) * geo%l8y(4)
  if (inn) q = q + abs(sx%mn(2, i, 0)) * geo%l8x(2)
  if (ins) q = q + abs(sx%mn(2, i, j)) * geo%l8x(2)
  v = 0.0
  if (q <= 0.0) return
  steep = .false.
  if (inw) steep = steep .or. supercritical_face(p, g, s, i, j, kn_side(e_side_w), q)
  if (ine) steep = steep .or. supercritical_face(p, g, s, i, j, kn_side(e_side_e), q)
  if (inn) steep = steep .or. supercritical_face(p, g, s, i, j, kn_side(e_side_n), q)
  if (ins) steep = steep .or. supercritical_face(p, g, s, i, j, kn_side(e_side_s), q)
  if (steep) v = q / max(s%h(i,j), p%dd)
end function


!----------------------------------------------------------------------
! セル幅あたりの流量 q の、流入面 k(外向きの方位)から内側の近傍への等流が
! 射流か: Manning の等流水深 h_n = (q n / √S)^{3/5} が限界水深 h_c = (q²/g)^{1/3}
! を下回る(等流のフルード数が 1 を超える急勾配)とき真(bc_inflow_supply_speed)。
! S・n の取り方は inflow_hn と同じ。流れの状態(今の水深・流速)は見ないので、
! 判定は流量・河床・粗度だけで決まる。判定は Manning 則で行う(土石流の
! 抵抗則の計算でも同じ判定を使う。独自の簡略化)。内側の近傍が領域外・海、
! S <= 0、n <= 0 なら偽(緩勾配と同じ扱い)。近傍マスクの読みは x 番兵
! ガードの内側で(§12)
!----------------------------------------------------------------------
function supercritical_face(p, g, s, i, j, k, q) result(r)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, k
  real, intent(in) :: q
  logical :: r
  integer :: ii, jj
  real :: sl, rn

  r = .false.
  ii = i - din(k)
  jj = j - djn(k)
  if (g%x(ii,jj) <= 0) return
  if (g%sw(ii,jj) > 0) return
  sl = (s%z(i,j) - s%z(ii,jj)) / geo%w8dr(k)
  if (allocated(s%rnv)) then
    rn = s%rnv(i,j)
  else
    rn = g%rn(i,j)
  end if
  if (sl <= 0.0 .or. rn <= 0.0) return
  r = (q * rn / sqrt(sl))**0.6 < (q**2 / p%gg)**(1.0 / 3.0)
end function


!----------------------------------------------------------------------
! 辺 sd の添字 idx における外縁面の型を返す
! (idx が範囲外=角のゴーストは辺の型に落とす)
!----------------------------------------------------------------------
pure function bc_face_type(sd, idx) result(t)
  integer, intent(in) :: sd, idx
  integer :: t
  if (allocated(bcs%bt_cell) .and. idx >= 1 .and. idx <= size(bcs%bt_cell, 1)) then
    t = bcs%bt_cell(idx, sd)
  else
    t = bcs%f_bc_side(sd)
  end if
end function

end submodule
