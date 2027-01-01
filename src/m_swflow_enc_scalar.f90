submodule(m_swflow_enc) m_swflow_enc_scalar
  !--------------------------------------------------------------------
  ! スカラー輸送(柱状量の保存輸送)
  !   advect_scalar      : 柱状量スカラーの保存輸送の汎用カーネル(浮遊砂 s%hs・水質 s%cq・塩水層 s%hss・
  !                        流木 s%hd・建物の瓦礫 s%hbd)。連続式と同じエッジ流量 mn1 で運ぶ
  !   stage_scalar_reset : 水位規定セルの輸送物質を「系外の水」の値に戻す(§30.9)
  !   halo_solid_classes・advect_solid_classes・commit_solid_classes・stage_solid_classes:
  !                        粒径階ごとの土砂柱 s%hsk の輸送(geomorph の f_bedmix と f_debris。§139)
  !   sedsec_prepare     : 浮遊砂の二次流の輸送の速度 α_s r (−v, u) をステップの頭に求める(§182)
  !   disp_prepare       : 分散(流れの方向 D_L・横断 D_T)のセルごとの係数をステップの頭に求める(§243)
  !   scalar_flux        : スカラーを運ぶ流量を、隣の列と混ざらないように組み替える(f_scalar_flux = 1。§255)
  !   drift_prepare・drift_advect: 漂流物の見込みの数 s%dfn の輸送(群ごと。§267)
  !   呼ぶのは親 m_swflow_enc の m_swflow_enc_calc(ステップの中)と complete(コミット)。インターフェースは
  !   親に置く。私有の状態は持たない: 読むのは引数と、親の変数群 opt・geo・chn・sct・bcs
  !--------------------------------------------------------------------
  use, intrinsic :: iso_fortran_env, only : real64
  use m_sysparam, only : t_sysparam   ! 親経由のホスト結合は nvfortran バグ回避のため直接 use(§13)
  use m_geoinfo, only : t_geoinfo
  use m_boundary, only : t_boundary, e_bc_neumann, e_side_w, e_side_e, e_side_n, e_side_s
  use m_state, only : t_state
  use m_parallel, only : dcp, par_halo_cell, par_halo_edge, par_edge_merge, par_warn, par_image_row
  use m_secflow, only : secflow_susp   ! 浮遊砂の二次流の輸送の横断流速比 α_s r(§182)
  implicit none

  ! scalar_flux の、2 × 2 のセル(a = 左下・b = 右下・c = 左上・d = 右上)ごとの印 sx%sfk のビット。sf_a〜sf_d: 角の
  ! セルのそばの 3 つのセルと 3 本の辺が使える。sf_xp・sf_xm・sf_yp・sf_ym: 4 つのセルと 6 本の辺がすべて使え、x の正・
  ! 負、y の正・負の向きの 2 本の辺で、送り手の水面が受け手の地盤より高い
  integer, parameter :: sf_a = 1, sf_b = 2, sf_c = 4, sf_d = 8, sf_xp = 16, sf_xm = 32, sf_yp = 64, sf_ym = 128

contains

!----------------------------------------------------------------------
! 水位規定セルの輸送物質を「系外の水」の値に戻す(§30.9。2026-11-03)
!   水位規定セルは水深だけを規定水位で上書きするセルで、輸送物質の受け手のまま
!   にすると、流れ込んだ質量が溜まり続け(見かけの濃度が上がる)、逆流のときに
!   その質量が領域へ戻る(実バグ)。海セルと同じく系外の水とみなし、柱状量を
!   境界濃度 × 矩形換算水深に置き直す。境界濃度は use_cq なら群ごとの
!   b%stage(n)%cq(水質。m_wq が書く。既定 0)、そうでなければ 0(清水)。
!   置き直しで出入りした質量(c − c_new)× gv·wfrac·A は、xrow があれば
!   正を列 4(流出)、負を列 5(流入)へ自帯の行だけ積む(台帳。§30.9)。
!   hh は use 側の水深: h_is_vh = 真なら矩形換算水深(h1)、偽なら正準水深
!   (s%h。σ 適用セルは sect_v で換算 = advect_scalar の供給元濃度と同じ定義)。
!   行 jlo..jhi の規定セルだけを置き直す(ハロ行の冗長計算は呼び出し側が選ぶ)
!----------------------------------------------------------------------
module subroutine stage_scalar_reset(g, b, gv, c, hh, h_is_vh, jlo, jhi, use_cq, xrow)
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  real, intent(in) :: gv(dcp%ish:, dcp%jsh:)
  real, intent(inout) :: c(dcp%ish:, dcp%jsh:)
  real, intent(in) :: hh(dcp%ish:, dcp%jsh:)
  logical, intent(in) :: h_is_vh, use_cq
  integer, intent(in) :: jlo, jhi
  real(real64), intent(inout), optional :: xrow(dcp%js:, 1:)
  integer :: n, k, i, j, im
  real :: v, cb, cnew, wf
  real(real64) :: dm

  do n = 1, b%nstage
    cb = 0.0
    if (use_cq) cb = b%stage(n)%cq
    do k = 1, b%stage(n)%ncell
      i = b%stage(n)%cell(1,k)
      do im = -1, 1                           ! im /= 0 は周期境界の写しの行の同じセル(§272)
        j = par_image_row(b%stage(n)%cell(2,k), im)
        if (j < jlo .or. j > jhi) cycle
        v = max(hh(i,j), 0.0)
        if (.not. h_is_vh .and. sct%have_sect) v = sect_v(v, sct%sdep(i,j), sct%sfl(i,j))
        cnew = cb * v
        if (present(xrow)) then
          if (j >= dcp%js .and. j <= dcp%je) then
            wf = 1.0
            if (chn%have_width) wf = chn%wfrac(i,j)
            dm = real(c(i,j) - cnew, real64) * real(gv(i,j), real64) * real(wf, real64) &
                 * real(g%dx, real64) * real(g%dy, real64)
            if (dm > 0.0_real64) then
              xrow(j,4) = xrow(j,4) + dm
            else
              xrow(j,5) = xrow(j,5) - dm
            end if
          end if
        end if
        c(i,j) = cnew
      end do
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 柱状量スカラーの保存輸送(汎用カーネル。利用者第1号は浮遊砂 s%hs)
!   連続式(continuous)と同一のエッジ流量 mn1・通過幅係数 fw・
!   平面積率逆数 winv・空隙率 gv で風上輸送する。係数が完全に一致する
!   ため「一様濃度 c/h は一様のまま」が式の形で保証される。
!   契約(geomorph_plan.md §2.6):
!     - c は柱状量(セル平面積あたりの量。貯留の意味論は h と同一)。
!       単位は所有者が決める(線形輸送のため単位不問)。濃度 = c/h は導出量
!     - 読み: 時刻 n の s%h と c(ハロ行含む。ステップ頭交換が前提)、
!       sx%mn1(par_edge_merge・boundary_uvmn 適用後 = continuous と同一)。f_scalar_flux = 1 では、
!       代わりに、scalar_flux が組み替えた sx%mns で運ぶ(セルごとの収支は mn1 と同じなので、一様濃度は
!       丸めの範囲で一様のまま。壁かどうかと分散の流量は mn1 で判定する。§255)
!     - 書き: c1 の自帯 js..je(海・域外セルは書かない。コミットは所有者)
!     - 源泉・消滅・乾燥時の処遇は所有モジュールの責務(ここは純移流)
!     - 風上セルが領域外(開境界からの流入)の濃度は 0(清水流入)。ただし
!       側方 Neumann の辺は鏡像セルの濃度(勾配 0。§90)、cbin があればその値
!     - 乾燥エッジ条件(h<dd 両セル)は continuous と同一。水の流出は
!       f_exflux_reduction=1 でセルの水量を超えない(辺ごとの抑制とセルの合計の
!       抑制。§94)が、c1 の非負は保証しない(MUSCL の面の濃度は供給元のセルの
!       平均を超えうる)。強い乾燥化では c1 が僅かに負になり得る。水と違う流束で運ぶ eul・secd は、
!       下の制限(§265)で、持ち出しでは負にならない
!     - eul = 真(波浪場の浮遊砂。§90)は面流束から h (r u^S − u_a ê_θ) を引く。このときは
!       一様濃度でもその発散の分だけ濃度が変わる(水と違う速度で動く)
!     - secd = 真(浮遊砂の二次流の輸送。§182)は面流束に h α_s r (−v, u)(sx%sqx・sqy。両セルの
!       平均)を足す。eul と同じく、一様濃度でもその発散の分だけ濃度が変わる
!     - eul・secd の面流束は水の流束と違うので、水の過大な流出の抑制(§94)では、送り手のセルにある量を超える
!       持ち出しを防げない(深いセルに接したごく浅いセルでは、両セルの平均で決まる引く量が、浅いセルの水の量の何十倍にも
!       なる)。そこで、セルから出る量の合計がそのセルにある量 c を超えるときは、そのセルから出る流束をすべて同じ率
!       r = c/(合計)に縮める。出る量はセルにある量までになり、持ち出しで負にならない。率は送り手のセルの値で、面の両側が
!       同じ値を使うので質量は保存する。合計は 1 回目の走査で求め、縮めるセルが自帯か隣の行にあるときだけ、率を掛けて
!       走査し直す(なければ結果は変わらない)。分散(disp)が出す分は c から先に差し引く。合計が sed_trace に満たない
!       セルは縮めない。そこで生じるごくわずかな負の量も、同じ制限(出るのはセルにある分まで)で育たない。
!       側方 Neumann の辺の外のセル(辺に沿ったセルの写し)は計算しないので、出る量の合計がない。もとのセルの率を
!       掛けたうえで、面ごとに、もとのセルにある量までにする(移動限界 dd 未満なら、内部と同じく出さない)(§265)
!     - csea(任意。水質の海の濃度。§145)が正なら、海域マスクの海セルを供給元とする面の濃度を
!       その値にする(海セルは質量を持たないまま。1 次風上)。xrow があれば、海から入った量を
!       列 7 に積む。0・省略の呼び出しはビット不変
!     - dcoef(任意。水質の水平の混合係数 D。§145)が正なら、両方とも水のある陸のセルの間の
!       リンクに拡散の流束 D·h_e·ΔC/Δr を足す(海セル・領域外・乾いたセルとの間と、仮想壁面
!       (河道の堤防・海岸堤防・水田の畦畔と落水口)のエッジは移流だけ。§187)。側方 Neumann の辺の外は
!       鏡像のセルが続くとみなす(斜めの面で、辺に沿った隣のセルとの間に流束が出る。§240)。
!       0・省略の呼び出しはビット不変。安定条件は init_geometry の後で m_swflow_enc_init が検査する
!     - disp(任意。流れの向きに合わせた分散の表。§243)の w が確保されていれば、dcoef と同じリンクに、分散の流束
!       (disp_flux)を足す。w は disp_prepare がステップの頭に求めたセルごとの係数。確保していない表・省略の
!       呼び出しはビット不変
!     - xrow(任意。水質の台帳。§30.9)を渡すと、系外との出入りを自帯の行
!       部分和(g)に積む: 1 = 海セルへの流出、2 = 開いた辺から外への流出、
!       3 = 開いた辺から内への流入。数えるのは c1 の更新と同じ流束 × 供給元
!       濃度(× セル幾何面積)と、側方 Neumann の辺の面の混合の流束なので、
!       台帳が厳密に閉じる。c1 の更新は変えない
!       (渡さない呼び出しはビット不変)。行 j の書き手は 1 スレッド = 競合なし。
!       記録場が 7 列以上あれば、海セルから入った量を列 7 に分ける(水質の csea と、海セルが
!       量を持つ塩水層。§146)。7 列未満(浮遊砂)は列 1 に符号つきで積む
!     - draft(任意。漂流物の喫水。§267)を渡すと、境を越える水深が喫水より浅い辺を、移流も混合も通さない
!       (drift_pass。両側のセルが同じ判定をするので、量は保存する)。領域の外へは出るだけで、側方 Neumann の
!       辺でも外から入れない。漂流物は一部のセルにしかないので、両側とも 0 の辺は初めに飛ばす。
!       省略の呼び出しはビット不変
!     - box(任意。i1, i2, j1, j2。§267)を渡すと、その範囲のセルだけ c1 を書く(範囲の外は触らない)。
!       省略の呼び出しは自帯の全体。eul・secd と一緒には渡さない(縮める率 sx%srt を、範囲の外のセルで求めない)
!----------------------------------------------------------------------
module subroutine advect_scalar(p, g, s, sx, c, c1, cbin, share, eul, xrow, dcoef, csea, secd, disp, draft, box)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx           ! 書くのは出る率 sx%srt と、縮めた数 sx%nsrt だけ
  real, intent(in) :: c(dcp%ish:, dcp%jsh:)
  real, intent(inout) :: c1(dcp%ish:, dcp%jsh:)
  real, intent(in), optional :: cbin(dcp%ish:, dcp%jsh:)   ! 境界流入濃度(セル別)
  real, intent(in), optional :: share                ! 移流分担率(省略時 1.0。
                                                     !   底層スカラーの流速分担。§47)
  logical, intent(in), optional :: eul               ! 真なら Euler 平均流速 u^E = u^L − u^S と
                                                     !   岸向きの速度 u_a で運ぶ(波浪場の浮遊砂。
                                                     !   省略時は偽。§90)
  real(real64), intent(inout), optional :: xrow(dcp%js:, 1:)  ! 系外との出入りの行部分和
                                                     !   (g。上の契約。§30.9)
  real, intent(in), optional :: dcoef                ! 水平の混合係数 D (m2/s。水質だけ。省略時 0 =
                                                     !   混合なし。上の契約。§145)
  real, intent(in), optional :: csea                 ! 海域マスクの海セルから入る水の濃度(水質だけ。
                                                     !   省略時 0 = 海セルの c/h。上の契約。§145)
  logical, intent(in), optional :: secd              ! 真なら二次流の輸送 α_s r (−v, u) を足す(浮遊砂。
                                                     !   省略時は偽。上の契約。§182)
  type(t_disp), intent(in), optional :: disp         ! 流れの向きに合わせた分散の表(省略・w のない表は
                                                     !   分散なし。上の契約。§243)
  real, intent(in), optional :: draft                ! 漂流物の喫水 (m。省略時はどの辺も通す。上の契約。§267)
  integer, intent(in), optional :: box(1:4)          ! c1 を書くセルの範囲 (i1, i2, j1, j2。省略時は自帯の全体)
  integer :: i, j, k
  integer :: ib1, ib2, jb1, jb2         ! 書くセルの範囲(box。省略時は自帯の全体)
  integer :: in, jn, ie, je
  integer :: iu, ju, id, jd, iuu, juu   ! 風上・風下・さらに風上のセル(MUSCL。§78)
  integer :: im, jm, ing, jng           ! 側方 Neumann の辺の鏡像セル
  real :: mne, fw, winv, cdon, sh, cdn, cuu, rs, qsx, qsy, qdx, qdy
  real :: dco, vhc, vhn, amin, cse
  real :: qdf                           ! 混合の流束(中心 → 近傍が正。水深に直した量。§145)
  logical :: wl                         ! 混合を通さない仮想壁面のエッジか(§187)
  integer :: nxc                        ! xrow の列数(7 列以上なら海から入った量を列 7 に分ける)
  real(real64) :: acell8, dmx
  logical :: has_cbin, muscl, nmn, use_eul, okn, okuu, stk, asym, has_x
  logical :: use_sec, use_drift          ! 二次流の輸送を足す(secd)、水と違う流束で運ぶ(eul か secd)
  logical :: use_disp, use_mix           ! 分散を足す(disp の w がある)、勾配に比例する流束を足す(dcoef か disp)
  logical :: sfl                         ! 組み替えた流量 sx%mns で運ぶ(f_scalar_flux = 1。§255)
  logical :: lim                         ! 2 回目の走査(送り手のセルの率 sx%srt を掛ける。§265)
  real :: rt, outs, avl                  ! 送り手のセルの率、セルから出る量の合計と、出せる量(柱状量。§265)
  real :: amt, avn                       ! 側方 Neumann の辺の外から面を通って入る量と、もとのセルにある量(§265)
  integer :: nlim, nsd                   ! 出る流束を縮める自帯のセルの数、側方 Neumann の辺の外から入る量を抑えた面の数(§265)
  real, parameter :: sed_trace = 1.0e-15    ! 縮める判定で見ない、ごくわずかな量(固体の厚さ m。§265)
  real(real64), allocatable :: xrow0(:,:)   ! 走査し直すときに戻す台帳(§265)
  logical :: use_dr                      ! 漂流物の呼び出しか(draft を渡した。§267)
  real :: drf                            ! 漂流物の喫水 (m)
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]

  has_cbin = present(cbin)
  has_x = present(xrow)
  nxc = 0
  if (has_x) nxc = size(xrow, 2)
  dco = 0.0
  if (present(dcoef)) dco = dcoef
  use_disp = .false.
  if (present(disp)) use_disp = allocated(disp%w)
  use_mix = dco > 0.0 .or. use_disp
  cse = 0.0
  if (present(csea)) cse = csea
  acell8 = real(g%dx, real64) * real(g%dy, real64)
  sh = 1.0
  if (present(share)) sh = share
  muscl = opt%f_scalar_scheme == 3
  use_eul = .false.
  if (present(eul)) use_eul = eul
  rs = s%wv_ramp
  ! 波浪場の輸送の 2 つの成分は eul のときだけ使う(sed_drift へは eul と合わせて渡す)
  stk = use_eul .and. allocated(s%wvus)
  asym = use_eul .and. allocated(s%wvua)
  use_sec = .false.
  if (present(secd)) use_sec = secd
  use_drift = use_eul .or. use_sec
  sfl = allocated(sx%mns)
  if (use_drift .and. has_x) allocate(xrow0, source = xrow)
  use_dr = present(draft)
  drf = 0.0
  if (use_dr) drf = draft
  ib1 = 1
  ib2 = g%nx
  jb1 = dcp%js
  jb2 = dcp%je
  if (present(box)) then
    ib1 = box(1)
    ib2 = box(2)
    jb1 = max(jb1, box(3))
    jb2 = min(jb2, box(4))
  end if

  ! 水と違う流束で運ぶとき(use_drift)は、1 回目の走査でセルから出る率 sx%srt も求め、縮めるセルがあれば、率を掛けて
  ! もう 1 回走査する(§265)。ほかの呼び出しは 1 回だけ
  lim = .false.
  sweep: do
  nlim = 0
  nsd = 0
  !$omp parallel do schedule(dynamic) private(i, j, k, in, jn, ie, je, mne, fw, winv, cdon, &
  !$omp                                      iu, ju, id, jd, iuu, juu, cdn, cuu, im, jm, nmn, qsx, qsy, &
  !$omp                                      ing, jng, okn, okuu, qdx, qdy, dmx, vhc, vhn, amin, qdf, wl, rt, outs, &
  !$omp                                      avl, amt, avn) &
  !$omp   reduction(+: nlim, nsd) &
  !$omp   default(none) shared(dcp, g, c1, c, chn, s, p, bcs, dco, sct, geo, sx, use_drift, use_sec, cse, has_cbin, &
  !$omp                        cbin, muscl, has_x, sh, acell8, xrow, nxc, stk, asym, rs, use_disp, use_mix, sfl, &
  !$omp                        disp, lim, use_dr, drf, ib1, ib2, jb1, jb2)
  do j = jb1, jb2
    do i = max(g%wx(1,j), ib1), min(g%wx(2,j), ib2)
      if (g%sw(i,j) > 0) cycle
      if (g%x(i,j) <= 0) cycle
      c1(i,j) = c(i,j)
      ! 河道幅有効時のセル平面積率の逆数(無効時は 1.0 の乗算で厳密に不変)
      winv = 1.0
      if (chn%have_width) winv = 1.0 / chn%wfrac(i,j)
      outs = 0.0
      avl = c(i,j)
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) > 0) then
          ! 漂流物のない所(両側とも 0)は、流束も 0(§267)
          if (use_dr) then
            if (c(i,j) == 0.0 .and. c(in,jn) == 0.0) cycle
          end if
          ! 乾燥エッジ判定は時刻 n の h(continuous と同一の条件)
          if (s%h(i,j) < p%dd .and. s%h(in,jn) < p%dd) cycle
        else
          ! 開いた辺の境界面は取り込む(continuous と同一)
          if (.not. bcs%have_open_bc) cycle
          if (.not. bc_open_face(in, jn)) cycle
        end if
        ie = i + die(k)
        je = j + dje(k)
        ! 境を越える水深が喫水より浅い辺は、漂流物を通さない(越流する岸壁・堤防・仮想の壁、浅い岸。§267)
        if (use_dr) then
          if (.not. drift_pass(g, s, i, j, k, in, jn, drf)) cycle
        end if
        ! 水平の混合(dcoef > 0 の呼び出しだけ。§145): 両方とも水のある陸のセルの間のリンクに、
        ! 濃度の勾配に比例する拡散の流束 D·h_e·(C_i − C_n)/Δr を足す。界面の水深 h_e は浅い側
        ! (矩形換算水深)、通過幅係数は移流と同じ(閉じた開口は通さない)。家屋の空隙率と
        ! 河道の平面積率は小さい側を掛ける(リンクの開いている割合の目安。独自の簡略化)。
        ! 河道どうしのリンクは、通過幅係数がすでに川幅で頭打ち(build_channel_frw の幅キャップ)なので、
        ! 平面積率を掛けない(掛けると川幅を二重に数え、川に沿った混合が 川幅/格子幅 倍に弱まる。§237.10)。
        ! 流束は両側のセルから同じ値で数えるので質量を保存し、一様な濃度は一様のまま。
        ! 仮想壁面のエッジ(河道の堤防・海岸堤防・水田の畦畔と落水口。mixing_wall)は、
        ! 越流中も通さない(壁を越える水が運ぶ分は下の移流が数える。開いた破堤口は壁でない。§187)
        ! 側方 Neumann の辺の外の隣は、鏡像のセルにする(§240)。辺の法線方向の面と角の外の鏡像は自セルで、
        ! 濃度の差がない。斜めの面では、辺に沿った隣のセルとの間に流束が出る。系外との出入りなので台帳に数える
        ! 分散(disp。§243)は、同じ条件のリンクに、流れの向きに合わせた流束を足す(鏡像のセルの扱いも同じ)
        if (use_mix) then
          im = in
          jm = jn
          nmn = .false.
          if (g%x(in,jn) <= 0 .and. .not. use_dr) call bc_neumann_cell(in, jn, nmn, im, jm)
          if (g%x(in,jn) > 0 .or. (nmn .and. (im /= i .or. jm /= j))) then
            wl = .true.
            if (g%sw(im,jm) == 0 .and. s%h(i,j) >= p%dd .and. s%h(im,jm) >= p%dd) then
              wl = mixing_wall(g, s, i, j, k, im, jm)
            end if
            if (.not. wl) then
              if (sct%have_sect) then
                vhc = sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
                vhn = sect_v(s%h(im,jm), sct%sdep(im,jm), sct%sfl(im,jm))
              else
                vhc = s%h(i,j)
                vhn = s%h(im,jm)
              end if
              fw = 1.0
              if (chn%have_frw) fw = chn%frw(ke(k),ie,je)
              if (chn%have_fwd) fw = fw * chn%fwd(ke(k),ie,je)
              amin = min(s%gv(i,j), s%gv(im,jm))
              if (chn%have_width) then
                if (g%rw(i,j) <= 0 .or. g%rw(im,jm) <= 0) amin = amin * min(chn%wfrac(i,j), chn%wfrac(im,jm))
              end if
              qdf = 0.0
              if (dco > 0.0) then
                qdf = dco * min(vhc, vhn) * (c(i,j) / vhc - c(im,jm) / vhn) / geo%w8dr(k) &
                      * geo%mn2dh(k) * fw * amin
              end if
              if (use_disp) then
                qdf = qdf + amin * disp_flux(p, g, s, disp, c, i, j, k, im, jm, nmn, abs(sx%mn1(ke(k),ie,je)), fw, vhc, vhn)
              end if
              c1(i,j) = c1(i,j) - qdf * winv / s%gv(i,j)
              if (use_drift .and. qdf > 0.0) avl = avl - qdf * winv / s%gv(i,j)
              if (has_x .and. nmn) then
                dmx = real(qdf, real64) * acell8
                if (dmx > 0.0_real64) then
                  xrow(j,2) = xrow(j,2) + dmx
                else
                  xrow(j,3) = xrow(j,3) - dmx
                end if
              end if
            end if
          end if
        end if
        if (sfl) then
          ! 組み替えた流量(§255)。0 になった辺でも、水の流れる辺(mn1 /= 0 = 壁でない)なら、下の波・二次流の輸送は通す
          mne = sign_e(k) * sx%mns(ke(k),ie,je)
          if (mne == 0.0) then
            if (.not. use_drift .or. sx%mn1(ke(k),ie,je) == 0.0) cycle
          end if
        else
          mne = sign_e(k) * sx%mn1(ke(k),ie,je)
          if (mne == 0.0) cycle
        end if
        if (use_drift) then
          ! 水の流束(GLM の質量輸送 h u^L)から h (r u^S − u_a ê_θ)(両セルの平均。境界面は
          ! 自セル)を引いた h (u^E + u_a ê_θ) で運ぶ。Stokes 輸送は谷より上に集中し、浮遊砂は
          ! 底近くに多いので浮遊砂は Euler 平均流速で動き(Reniers ら 2004、XBeach と同じ)、
          ! 波の歪度・非対称の岸向きの速度 u_a が加わる(段 W5。§90)。
          ! 二次流の輸送(secd)は、河床近くの内向きの流れに乗る分 h α_s r (−v, u) を同じ形で足す(§182)。
          ! 水が通らない面(流量 0 = 壁・閉じた開口・堤防)は土砂も通さない(上の cycle)
          call sed_drift(s, sx, stk, asym, use_sec, rs, i, j, qsx, qsy)
          if (g%x(in,jn) > 0) then
            call sed_drift(s, sx, stk, asym, use_sec, rs, in, jn, qdx, qdy)
            qsx = (qsx + qdx) / 2
            qsy = (qsy + qdy) / 2
          else
            ! 側方 Neumann の面は内側へ平行移動した内部の面と同じく、自セルと鏡像セルの平均
            ! (斜めの面では鏡像が岸沖に隣のセル。自セルだけだと辺の行の岸沖の輸送が変わる)
            call bc_neumann_cell(in, jn, nmn, im, jm)
            if (nmn .and. g%x(im,jm) > 0) then
              call sed_drift(s, sx, stk, asym, use_sec, rs, im, jm, qdx, qdy)
              qsx = (qsx + qdx) / 2
              qsy = (qsy + qdy) / 2
            end if
          end if
          mne = mne - (qsx * geo%n8x(k) + qsy * geo%n8y(k))
          if (mne == 0.0) cycle
          ! 土砂の流束の風上が移動限界未満のセルなら土砂を出さない(Stokes 輸送を引いた流束は、
          ! 水の流出のないほぼ乾いたセルからも出うる。その濃度 c/h が桁あふれした)
          if (mne > 0.0) then
            if (s%h(i,j) < p%dd) cycle
          else if (g%x(in,jn) > 0) then
            if (s%h(in,jn) < p%dd) cycle
          else if (nmn) then
            if (s%h(im,jm) < p%dd) cycle        ! 側方 Neumann の辺の外は、もとのセルの水深で判定する(§265)
          end if
          ! 送り手のセルの率(2 回目の走査。§265)。側方 Neumann の辺の外は鏡像のセル
          if (lim) then
            if (mne > 0.0) then
              rt = sx%srt(i,j)
            else if (g%x(in,jn) > 0) then
              rt = sx%srt(in,jn)
            else
              rt = 1.0
              if (nmn) rt = sx%srt(im,jm)
            end if
            if (rt < 1.0) mne = mne * rt
          end if
        end if
        ! 風上(donor)セルの濃度。境界面からの流入は cbin(区間流入の
        ! 濃度時系列等)があればセル値、なければ清水 = 0
        ! 濃度は水の体積あたり = 柱状量 / 矩形換算水深 vh(σ 非適用セルは
        ! vh = h で従来と同値。面流束が u·vh なので、供給元濃度を c/vh に
        ! すると流束が u·c = 「スカラーは水と同じ速度で動く」になる。§26)
        cdon = 0.0
        if (mne > 0.0) then
          if (s%h(i,j) > 0.0) then
            if (sct%have_sect) then
              cdon = c(i,j) / sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
            else
              cdon = c(i,j) / s%h(i,j)
            end if
          end if
        else
          if (g%x(in,jn) > 0) then
            if (cse > 0.0 .and. g%sw(in,jn) > 0) then
              ! 海セルから入る水は、与えた海の濃度を持つ(csea > 0 の呼び出しだけ。§145)
              cdon = cse
            else if (s%h(in,jn) > 0.0) then
              if (sct%have_sect) then
                cdon = c(in,jn) / sect_v(s%h(in,jn), sct%sdep(in,jn), sct%sfl(in,jn))
              else
                cdon = c(in,jn) / s%h(in,jn)
              end if
            end if
          else if (.not. use_dr) then
            ! 側方 Neumann の辺(外に同じ海岸が続く。§90)は鏡像セルの濃度(勾配 0)。
            ! 鏡像が海セルなら、内部の海セルからの面と同じ(csea > 0 は与えた海の濃度。§238)。
            ! 計算しないセルの外への面は閉じていて、ここに来ない(§230)
            call bc_neumann_cell(in, jn, nmn, im, jm)
            if (nmn) then
              if (cse > 0.0 .and. g%sw(im,jm) > 0) then
                cdon = cse
              else if (s%h(im,jm) > 0.0) then
                cdon = conc(c(im,jm), s%h(im,jm), im, jm)
              end if
            else if (has_cbin) then
              cdon = cbin(i,j)
            end if
          end if
        end if
        if (cdon == 0.0) cycle
        ! リンクごとの MUSCL 面値再構成(f_scalar_scheme = 3。§78): 風上セル
        ! c_up・風下セル c_dn・リンク方向にさらに風上のセル c_uu の 3 点から
        !   c_face = c_up + ψ(r)/2·(c_dn − c_up)、r = (c_up − c_uu)/(c_dn − c_up)、
        !   ψ = van Leer (r + |r|)/(1 + |r|)
        ! 斜めリンクではリンク方向(斜め)に沿って再構成するため、横断に線形な
        ! 濃度場では面値がリンク中点の値になり、両斜めの供給元の平均が生む
        ! 横断の数値拡散(1 次では Dy = 0.293·u·Δy。test/tracer)も主要項が消える。
        ! 境界面からの流入(cbin)、風下が領域外・海セル・乾燥、さらに風上の
        ! セルが確保範囲外・無効・海・乾燥のときは 1 次風上のまま(壁・乾床・
        ! 規定境界は濃度勾配を供給しない。流れの移流項の far_ok と同じ理由)
        ! 境界面(近傍が領域外。流入は cbin、流出は風下セルがない)は 1 次のまま。
        ! 近傍が領域内のときだけ風上・風下を決め、風下が海・乾燥なら 1 次
        ! (領域外のセルを添字にしないこと: -fcheck=all の np=2 で検出した
        ! 実バグ。sw・h は全域+帯の範囲しか確保されていない)
        ! 側方 Neumann の辺(§90)の外のセルは鏡像セルで置き換える(幽霊セル = 勾配 0)。
        ! 境界面も内部と同じ再構成になる(辺の行だけ 1 次風上だと、岸沿いに一様な海浜でも
        ! 辺の行の輸送が変わった = W4 の海浜の検定で実検出)。ステンシルの位置は幾何の
        ! (in,jn) で決め、値だけ鏡像から読む
        if (muscl) then
          okn = (g%x(in,jn) > 0)
          ing = in
          jng = jn
          if (.not. okn .and. .not. use_dr) then
            call bc_neumann_cell(in, jn, okn, ing, jng)
            if (okn) okn = (g%x(ing,jng) > 0)
          end if
          ! 海セルから入る水(csea > 0)は、与えた濃度のまま 1 次風上(規定の濃度は勾配を供給しない)
          if (okn .and. cse > 0.0 .and. mne < 0.0) then
            if (g%sw(ing,jng) > 0) okn = .false.
          end if
          if (okn) then
            if (mne > 0.0) then
              iu = i;   ju = j;   id = ing; jd = jng
              iuu = 2 * i - in
              juu = 2 * j - jn
            else
              iu = ing; ju = jng; id = i;   jd = j
              iuu = 2 * in - i
              juu = 2 * jn - j
            end if
            if (g%sw(id,jd) == 0 .and. s%h(id,jd) >= p%dd) then
              okuu = (iuu >= 1 .and. iuu <= g%nx .and. juu >= dcp%jsh .and. juu <= dcp%jeh)
              if (iuu < 1 .or. iuu > g%nx .or. juu < 1 .or. juu > g%ny) then
                call bc_neumann_cell(iuu, juu, nmn, im, jm)
                if (nmn) then
                  iuu = im
                  juu = jm
                  okuu = (juu >= dcp%jsh .and. juu <= dcp%jeh)
                end if
              end if
              if (okuu) then
                if (g%x(iuu,juu) > 0 .and. g%sw(iuu,juu) == 0 .and. s%h(iuu,juu) >= p%dd) then
                  cdn = conc(c(id,jd), s%h(id,jd), id, jd)
                  cuu = conc(c(iuu,juu), s%h(iuu,juu), iuu, juu)
                  cdon = muscl_face(cdon, cdn, cuu)
                end if
              end if
            end if
          end if
        end if
        ! 通過幅係数(continuous と同一)
        fw = 1.0
        if (chn%have_frw) fw = chn%frw(ke(k),ie,je)
        if (chn%have_fwd) fw = fw * chn%fwd(ke(k),ie,je)
        ! 側方 Neumann の辺の外のセルから入る量を、もとのセル (im,jm) にある量までにする(§265)
        if (use_drift .and. mne < 0.0 .and. g%x(in,jn) <= 0) then
          call bc_neumann_cell(in, jn, nmn, im, jm)
          if (nmn) then
            amt = -mne * cdon * sh * geo%mn2dh(k) * fw / s%gv(im,jm)
            if (chn%have_width) amt = amt / chn%wfrac(im,jm)
            avn = c(im,jm)
            if (amt < 0.0) avn = -avn
            if (abs(amt) > max(avn, sed_trace)) then
              mne = mne * (max(avn, 0.0) / abs(amt))
              nsd = nsd + 1
            end if
          end if
        end if
        ! 系外との出入りの記録(xrow を渡した呼び出しだけ。§30.9): この面を
        ! 通る質量 = 下の c1 の変化 × セル内質量の基底 gv·wfrac·A(winv と gv が
        ! 約分されて mne·cdon·sh·mn2dh·fw·A)。海セルは受け手にならないので
        ! 海への流出はそのまま系外へ出る(海から入る量の数え方は下の分岐。水質では
        ! csea > 0 のときだけ生じる)。開いた辺は流出・流入を分けて数える。近傍が領域外
        ! (x <= 0)なら sw を読まない(sw・h は全域+帯の範囲しか確保されない)
        if (has_x) then
          dmx = real(mne * cdon * sh * geo%mn2dh(k) * fw, real64) * acell8
          if (g%x(in,jn) <= 0) then
            if (dmx > 0.0_real64) then
              xrow(j,2) = xrow(j,2) + dmx
            else
              xrow(j,3) = xrow(j,3) - dmx
            end if
          else if (g%sw(in,jn) > 0) then
            ! 海への流出は列 1。海から入った量は、記録場が 7 列以上あれば列 7(水質は
            ! csea > 0 の呼び出しだけに生じる。海セルが量を持つ塩水層は常に生じる。§146)。
            ! 7 列未満の記録場(浮遊砂)は従来どおり列 1 に符号つきで積む
            if (nxc >= 7 .and. dmx < 0.0_real64) then
              xrow(j,7) = xrow(j,7) - dmx
            else
              xrow(j,1) = xrow(j,1) + dmx
            end if
          end if
        end if
        c1(i,j) = c1(i,j) - mne * cdon * sh * geo%mn2dh(k) * fw * winv / s%gv(i,j)
        if (use_drift .and. mne > 0.0) outs = outs + mne * cdon * sh * geo%mn2dh(k) * fw * winv / s%gv(i,j)
      end do
      ! セルから出る量の合計が、セルにある量(分散が出す分を引いた残り)を超えれば、縮める率を置く(§265。16ε は、丸めで
      ! 負にしないための余裕)。負の量は、符号を替えて同じに扱う
      if (use_drift .and. .not. lim) then
        sx%srt(i,j) = 1.0
        if (outs < 0.0) avl = -avl
        if (abs(outs) > max(avl, sed_trace)) then
          sx%srt(i,j) = max(avl, 0.0) / abs(outs) * (1.0 - 16.0 * epsilon(1.0))
          nlim = nlim + 1
        end if
      end if
    end do
  end do
  !$omp end parallel do
  if (.not. use_drift) exit sweep
  if (.not. lim) then
    ! 帯の境界の面は送り手が隣のランクのことがあるので、率をハロ交換する(use_drift は全ランク同一 = collective 安全)。
    ! 走査し直すかどうかはランクごとに決めてよい(走査の中に通信はない)
    call par_halo_cell(sx%srt)
    sx%nsrt = sx%nsrt + nlim
    lim = nlim > 0
    if (.not. lim .and. dcp%js - 1 >= dcp%jsh) lim = any(sx%srt(:, dcp%js-1) < 1.0)
    if (.not. lim .and. dcp%je + 1 <= dcp%jeh) lim = any(sx%srt(:, dcp%je+1) < 1.0)
    if (lim) then
      if (has_x) xrow = xrow0
      cycle sweep
    end if
  end if
  sx%nsrt = sx%nsrt + nsd          ! 結果に使う走査の分だけを数える
  exit sweep
  end do sweep
end subroutine


!----------------------------------------------------------------------
! 漂流物が、セル (i,j) から k の向きの近傍 (in,jn) へ通れるか(§267。ENCflow 独自)
!   境を越える水深 = 両側の水面の高いほう − 両側の地盤の高いほう。間に仮想の壁(河道の堤防・海岸堤防・水田の畦畔)が
!   あれば、その天端も地盤と同じに数える。これが喫水以上の辺だけを通す: 浅い岸の線の手前で止まり(浮いたまま岸に沿って
!   動ける)、水が薄く越える岸壁・堤防は越えない。越流の水深が天端の上で下がる分(限界水深)は数えない。
!   海域マスクの海セルの地盤は見かけの値(潮位 − 仮の水深)なので、陸の側の地盤だけを見る((i,j) は海セルでない)。
!   領域の外との面は、自分のセルの水深だけで判定する。水深は、流木・瓦礫と同じく土砂の分を含む h + hs。
!   両側のセルが同じ値を求めるので、流束は打ち消し合い、量は保存する
!----------------------------------------------------------------------
function drift_pass(g, s, i, j, k, in, jn, dr) result(ok)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, k, in, jn
  real, intent(in) :: dr
  logical :: ok
  real :: ec, en, zb                    ! 両側の水面の標高、越える地盤・天端の標高
  if (g%x(in,jn) <= 0) then
    ok = s%h(i,j) + max(s%hs(i,j), 0.0) >= dr
    return
  end if
  ec = s%z(i,j) + s%h(i,j) + max(s%hs(i,j), 0.0)
  en = s%z(in,jn) + s%h(in,jn) + max(s%hs(in,jn), 0.0)
  zb = s%z(i,j)
  if (g%sw(in,jn) <= 0) zb = max(zb, s%z(in,jn))
  if (chn%have_vwall .or. chn%have_pwall) zb = max(zb, vwall_top(g, s, i, j, k, in, jn))
  ok = max(ec, en) - zb >= dr
end function


!----------------------------------------------------------------------
! 漂流物を運ぶ準備(ステップの頭で 1 回。§267)
!   動いている群ごとに、流れている分 s%dfn のハロを交換し、水位規定セルにある分を系外へ出し、このステップで値の変わりうる
!   範囲 s%df_box(流れている分のあるセルと、その 8 近傍。自帯の行)を求める。広がりの係数は、使う群の範囲を合わせた所だけ
!   求める(disp_prepare。continuous がセルの流速を自帯だけ書き換えるので、ステップの頭で求めて持つ)。
!   範囲は計算の量を減らすためのもので、範囲の外の流れている分は 0 なので、結果は変わらない。帯ごとに違ってよい。
!   運ぶ群の判定 s%df_on は全ランク同一 = ハロ交換は collective 安全
!----------------------------------------------------------------------
module subroutine drift_prepare(p, g, b, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: ig, n, i, j
  integer :: bx(1:4)
  integer, allocatable :: ub(:,:)       ! 表ごとの、使う群の範囲を合わせた範囲

  allocate(ub(1:4, 1:size(sx%dsd)))
  do n = 1, size(sx%dsd)
    ub(:,n) = [huge(1), -huge(1), huge(1), -huge(1)]
  end do
  do ig = 1, size(s%dfn, 3)
    if (.not. s%df_on(ig)) cycle
    call par_halo_cell(s%dfn(:,:,ig))
    if (b%nstage > 0) call stage_scalar_reset(g, b, s%gv, s%dfn(:,:,ig), s%h, .false., dcp%jsh, dcp%jeh, .false., &
                                              s%dfx(:,:,ig))
    ! 自帯の範囲(m_drifters が前のステップの終わりに求めた)に、隣の帯の 1 行ずつを足して、1 セル広げる
    bx = s%df_box(:,ig)
    do j = dcp%js - 1, dcp%je + 1, dcp%je - dcp%js + 2
      if (j < dcp%jsh .or. j > dcp%jeh) cycle
      do i = dcp%ish, dcp%ieh
        if (s%dfn(i,j,ig) /= 0.0) bx = [min(bx(1), i), max(bx(2), i), min(bx(3), j), max(bx(4), j)]
      end do
    end do
    if (bx(1) <= bx(2)) then
      bx = [max(bx(1) - 1, 1), min(bx(2) + 1, g%nx), max(bx(3) - 1, dcp%js), min(bx(4) + 1, dcp%je)]
      n = sx%kdsd(ig)
      if (n > 0) ub(:,n) = [min(ub(1,n), bx(1)), max(ub(2,n), bx(2)), min(ub(3,n), bx(3)), max(ub(4,n), bx(4))]
    end if
    s%df_box(:,ig) = bx
  end do
  do n = 1, size(sx%dsd)
    if (ub(1,n) <= ub(2,n)) call disp_prepare(p, g, s, sx%dsd(n), box=ub(:,n))
  end do
  deallocate(ub)
end subroutine


!----------------------------------------------------------------------
! 漂流物の見込みの数を運ぶ(連続式が使った流量で、ほかの物質と同じカーネル。§267)
!   ステップの中でほかに s%dfn を読むものがないので、群ごとに運んだ値をその場で s%dfn へ戻す(作業配列 sx%dfn1 は全群で
!   共用)。時刻 n の s%h・s%z を使うので complete より前に呼ぶ。水位規定セルへ流れ込んだ分は、系外へ出す(§30.9)
!----------------------------------------------------------------------
module subroutine drift_advect(p, g, b, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: ig, n, i, j
  integer :: bx(1:4)

  do ig = 1, size(s%dfn, 3)
    if (.not. s%df_on(ig)) cycle
    bx = s%df_box(:,ig)
    if (bx(1) > bx(2) .or. bx(3) > bx(4)) cycle        ! この帯には、流れている分がない
    n = sx%kdsd(ig)
    if (n > 0) then
      call advect_scalar(p, g, s, sx, s%dfn(:,:,ig), sx%dfn1, xrow=s%dfx(:,:,ig), dcoef=s%df_diff(ig), &
                         disp=sx%dsd(n), draft=s%df_draft(ig), box=bx)
    else
      call advect_scalar(p, g, s, sx, s%dfn(:,:,ig), sx%dfn1, xrow=s%dfx(:,:,ig), dcoef=s%df_diff(ig), &
                         draft=s%df_draft(ig), box=bx)
    end if
    !$omp parallel do schedule(static) private(i, j) default(none) shared(bx, g, s, sx, ig)
    do j = bx(3), bx(4)
      do i = max(g%wx(1,j), bx(1)), min(g%wx(2,j), bx(2))
        if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
        s%dfn(i,j,ig) = sx%dfn1(i,j)
      end do
    end do
    !$omp end parallel do
    if (b%nstage > 0) call stage_scalar_reset(g, b, s%gv, s%dfn(:,:,ig), s%h, .false., dcp%js, dcp%je, .false., &
                                              s%dfx(:,:,ig))
  end do
end subroutine


!----------------------------------------------------------------------
! スカラーを運ぶ流量の組み替え(f_scalar_flux = 1。developer.md §254・§255。ENCflow 独自)
!   ENC 格子は、軸に沿う一様な流れでも、流量の 0.586 を左右の斜めのリンクで隣の列へ送り、同じ量を隣の列から受け取る。
!   水の収支では打ち消し合うが、物質は隣の列と混ざる。ここでは、リンクの流量を、セルごとの水の収支(出る量 − 入る量)を
!   変えずに組み替えて、その行き来をなくす。2 × 2 のセルの組 (i,j): a = (i,j)・b = (i+1,j)・c = (i,j+1)・d = (i+1,j+1) で、
!     (1) 交差する 2 本の斜めの流量のうち、同じ向きに進む分(小さいほうの大きさ m)を、辺に沿う 2 本へ移す
!         (a → d と c → b なら、a → b と c → d。a → d と b → c なら、a → c と b → d)。移す先の 2 本とも、送り手の
!         水面が受け手の地盤より高いときだけ行う。川を斜めに並ぶ 1 セル幅の列で表すと、川より高い両岸の薄い水が、川を
!         またぐ斜めのリンクで対岸へ渡る。これを川の流れとの交差とみて解消すると、川の水が、届かない高さの岸へ
!         運ばれることになる
!     (2) 軸の辺から入って直角の軸の辺へ出る流れ(a → b → d など)の半分を、2 つの隣を直接結ぶ斜め(a → d)へ移す。
!         もう半分は、反対側の角のセルを通る流れ(a → c → d)が移す。流れの量は、入る量 × 出る量 ÷ max(その軸から入る
!         量の合計, 直角の軸へ出る量の合計)
!     (3) (2) で新しい交差ができるので、(1) をもう一度行う
!   一様な流れでは、8 本の配分が「軸の 1 本と斜めの 1 本」になる。数値解析の N スキームの配分で、値が負にならない線形の
!   スキームの中で、流れを横切る向きの数値拡散が最も小さい(Sidilkover・Roe 1995)。軸と 45° の向きで 0、1 次風上の
!   最大で 0.096 u Δ(21° の向き)。どの段もセルから出る量の合計を増やさないので、時間刻みの条件は厳しくならない。
!   組み替えるのは、水のあるセル(海のセルを含む)どうしで、仮想壁面と閉じた開口を含まない組だけ。(2) は、角のセルの
!   そばの 3 つのセルと 3 本の辺が使えれば行う(反対側の角のセルが乾いていれば、半分だけ移る)。
!   領域の外周の面は、側方 Neumann の辺(外に同じ流れが続く。§90)でだけ、外の行・列に 1 つ内側のセルとリンクの値を
!   置いた組で、内部と同じに組み替える(岸に沿って一様な流れで、辺の行だけ混ざり方が違わないように)。2 つの辺が交わる
!   領域の角の組と、ほかの型の辺の面は、そのまま(流入は規定の濃度、流出は自分の濃度で運ぶので、隣の列と混ざらない)。
!   量は、1 ステップに動く水の量(セルの平面積あたりの厚さ。連続式の mn1·mn2dh·frw·fwd と同じ)で数えるので、正方形でない
!   セル・サブグリッド河道幅・開口の補正があっても、水の収支を変えない。
!   辺ごとに、寄与する 2 つの組の分を決まった順に足す(組ごとに量を先に求める)ので、スレッド数・ランク数によらず
!   ビット単位で同じになる。
!   読む行: 自帯の行 js − 1 〜 je の流量を求めるのに、エッジ行 js − 2 〜 je + 1(幅 1 の交換)と、セル行 js − 2 〜 je + 2
!   (ステップの頭に交換した時刻 n の水深)を使う。東西の軸の辺(成分 4)は、読まれる行 js 〜 je だけを仕上げる
!----------------------------------------------------------------------
module subroutine scalar_flux(p, g, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j, k, i1, i2, j1, j2, kk
  integer :: jlo, jhi                    ! 組の行の範囲(1 〜 ny − 1。側方 Neumann の辺では 1 つ外側も)
  real :: ga, gb, gc, gd, fv
  logical, parameter :: own_s(1:4) = [.false., .false., .false., .true. ]    ! 行 js − 1 の、南の帯のセルの成分
  logical, parameter :: own_n(1:4) = .false.

  ! 開口の動的振り替えの表 fwd の、行 js − 2 の成分 4(build_fwd の冗長構築が作らない)を、隣のランクの値で埋める。
  ! 下の「閉じた開口」の判定が、帯の境でランクによらず同じになるために要る(adv_wide では幅 2 で交換ずみ)
  if (chn%have_fwd .and. .not. opt%adv_wide) call par_halo_edge(chn%fwd)

  ! 流量を、1 ステップに動く水の量に直す(確定したエッジ行 js − 1 〜 je)。隣のランクの行を受け取る
  !$omp parallel do schedule(static) private(i, j, k, i1, i2) default(none) shared(dcp, g, sx)
  do j = dcp%js - 1, dcp%je
    call edge_row_span(g, j, i1, i2)
    do i = i1, i2
      do k = 1, 4
        sx%mns(k,i,j) = sx%mn1(k,i,j) * flux_vol(k, i, j)
      end do
    end do
  end do
  !$omp end parallel do
  ! 隣の帯のセル行 js − 1 の、東西の軸の辺(成分 4)は、その行を持つランクの値にそろえる。格子の外周の面(流出の辺)の
  ! 値は、行の両側のランクがそれぞれ求めるが、帯の外のエッジの流速を読むので、同じにならないことがある(角の計算が読む)
  call par_edge_merge(sx%mns, own_s, own_n)
  call par_halo_edge(sx%mns)

  ! (1) 組ごとに、使えるかの印と、辺へ移す量を求めてから、辺ごとに足す
  jlo = 1
  jhi = g%ny - 1
  if (bcs%have_neumann) then
    if (bcs%f_bc_side(e_side_n) == e_bc_neumann) jlo = 0
    if (bcs%f_bc_side(e_side_s) == e_bc_neumann) jhi = g%ny
  end if
  j1 = max(dcp%js - 2, jlo)
  j2 = min(dcp%je + 1, jhi)
  !$omp parallel do schedule(static) private(i, j, i1, i2) default(none) shared(j1, j2, p, g, s, sx)
  do j = j1, j2
    call block_span(g, j, i1, i2)
    do i = i1, i2
      sx%sfk(i,j) = block_state(p, g, s, i, j)
      call cross_move(sx, i, j)
    end do
  end do
  !$omp end parallel do
  call cross_apply(g, sx, max(dcp%js - 2, 0), min(dcp%je + 1, g%ny))
  if (bcs%have_neumann) call ghost_links(g, sx)

  ! (2) 角を回り込む流れ: 組ごとに、4 つの角のセルを通る分(a: c → a → b が正、b: a → b → d が正、c: a → c → d が正、
  !     d: c → d → b が正)を求めてから、辺ごとに足す
  j1 = max(dcp%js - 1, jlo)
  j2 = min(dcp%je, jhi)
  !$omp parallel do schedule(static) private(i, j, i1, i2, kk) default(none) shared(j1, j2, g, sx)
  do j = j1, j2
    call block_span(g, j, i1, i2)
    do i = i1, i2
      sx%sfw(1:4,i,j) = 0.0
      kk = sx%sfk(i,j)
      if (kk == 0) cycle
      if (iand(kk, sf_a) /= 0) sx%sfw(1,i,j) = corner(sx, i, j, 1, 1)
      if (iand(kk, sf_b) /= 0) sx%sfw(2,i,j) = corner(sx, i+1, j, -1, 1)
      if (iand(kk, sf_c) /= 0) sx%sfw(3,i,j) = corner(sx, i, j+1, 1, -1)
      if (iand(kk, sf_d) /= 0) sx%sfw(4,i,j) = corner(sx, i+1, j+1, -1, -1)
    end do
  end do
  !$omp end parallel do
  !$omp parallel do schedule(static) private(i, j, i1, i2, ga, gb, gc, gd) default(none) shared(dcp, g, sx)
  do j = dcp%js - 1, dcp%je
    call edge_row_span(g, j, i1, i2)
    do i = i1, i2
      ga = sx%sfw(1,i,j)
      gb = sx%sfw(2,i,j)
      gc = sx%sfw(3,i,j)
      gd = sx%sfw(4,i,j)
      ! 正の向きは、成分 1: d → a、2: c → a、3: c → b、4: b → a
      sx%mns(1,i,j) = sx%mns(1,i,j) - (gb + gc)
      sx%mns(3,i,j) = sx%mns(3,i,j) + (ga + gd)
      if (i > dcp%ish - 1) sx%mns(2,i,j) = sx%mns(2,i,j) + ((gc - ga) + (sx%sfw(2,i-1,j) - sx%sfw(4,i-1,j)))
      if (j >= dcp%js) sx%mns(4,i,j) = sx%mns(4,i,j) + ((ga + gb) + (sx%sfw(3,i,j-1) + sx%sfw(4,i,j-1)))
    end do
  end do
  !$omp end parallel do

  ! (3) = (1) をもう一度
  !$omp parallel do schedule(static) private(i, j, i1, i2) default(none) shared(j1, j2, g, sx)
  do j = j1, j2
    call block_span(g, j, i1, i2)
    do i = i1, i2
      call cross_move(sx, i, j)
    end do
  end do
  !$omp end parallel do
  call cross_apply(g, sx, dcp%js - 1, dcp%je)

  ! 単位幅流量(mn1 と同じ単位)に戻す。閉じた開口の辺は元の値(組み替えていない)
  !$omp parallel do schedule(static) private(i, j, k, i1, i2, fv) default(none) shared(dcp, g, sx)
  do j = dcp%js - 1, dcp%je
    call edge_row_span(g, j, i1, i2)
    do i = i1, i2
      do k = 1, 4
        fv = flux_vol(k, i, j)
        if (fv > 0.0) then
          sx%mns(k,i,j) = sx%mns(k,i,j) / fv
        else
          sx%mns(k,i,j) = sx%mn1(k,i,j)
        end if
      end do
    end do
  end do
  !$omp end parallel do
end subroutine


! 単位幅流量から 1 ステップに動く水の量(セルの平面積あたりの厚さ)への換算(連続式と同じ: mn2dh × 通過幅係数)
pure function flux_vol(k, ie, je) result(fv)
  integer, intent(in) :: k, ie, je
  real :: fv
  fv = geo%mn2dh(k)
  if (chn%have_frw) fv = fv * chn%frw(k,ie,je)
  if (chn%have_fwd) fv = fv * chn%fwd(k,ie,je)
end function


! 組の行 j の、列の範囲(どちらかのセル行の x 窓に入る列。格子の外のセルを含む組は、側方 Neumann の辺だけ)
pure subroutine block_span(g, j, i1, i2)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: j
  integer, intent(out) :: i1, i2
  integer :: ilo, ihi
  ilo = 1
  ihi = g%nx - 1
  if (bcs%have_neumann) then
    if (bcs%f_bc_side(e_side_w) == e_bc_neumann) ilo = 0
    if (bcs%f_bc_side(e_side_e) == e_bc_neumann) ihi = g%nx
  end if
  i1 = g%nx + 1
  i2 = 0
  if (j >= 1) then
    i1 = g%wx(1,j) - 1
    i2 = g%wx(2,j)
  end if
  if (j + 1 <= g%ny) then
    i1 = min(i1, g%wx(1,j+1) - 1)
    i2 = max(i2, g%wx(2,j+1))
  end if
  i1 = max(i1, ilo)
  i2 = min(i2, ihi)
end subroutine


! 側方 Neumann の辺の外にある、辺に平行なリンクの量を、1 つ内側の行・列の値で埋める((2) の、外のセルの角が読む)。
! 行 0・列 0 の成分 4・2 は使われていない所、行 ny + 1・列 nx + 1 は mns に余分に確保した所
subroutine ghost_links(g, sx)
  type(t_geoinfo), intent(in) :: g
  type(t_enc_status), intent(inout) :: sx
  if (bcs%f_bc_side(e_side_w) == e_bc_neumann .and. dcp%ish == 1) sx%mns(2,0,:) = sx%mns(2,1,:)
  if (bcs%f_bc_side(e_side_e) == e_bc_neumann .and. dcp%ieh == g%nx) then
    sx%mns(2,g%nx+1,:) = sx%mns(2,g%nx,:)
    sx%mns(4,g%nx+1,:) = sx%mns(4,g%nx,:)
  end if
  if (bcs%f_bc_side(e_side_n) == e_bc_neumann .and. dcp%jsh == 1) sx%mns(4,:,0) = sx%mns(4,:,1)
  if (bcs%f_bc_side(e_side_s) == e_bc_neumann .and. dcp%jeh == g%ny) then
    sx%mns(2,:,g%ny+1) = sx%mns(2,:,g%ny)
    sx%mns(4,:,g%ny+1) = sx%mns(4,:,g%ny)
  end if
end subroutine


! 組 (i,j) の、組み替えてよい所の印(sf_* のビット和)。水のあるセル(海のセルを含む)どうしで、仮想壁面でなく、開口が
! 閉じていない辺だけを使う。交差の解消は、水を移す先の辺で、送り手の水面が受け手の地盤より高い向きだけ(ステップの頭に
! 交換した時刻 n の値)。側方 Neumann の辺の外のセルは、鏡像のセル(1 つ内側)で判定する
function block_state(p, g, s, i, j) result(kk)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j
  integer :: kk
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  integer, parameter :: ca = 1, cb = 2, cc = 3, cd = 4            ! 4 つのセルの番号
  integer, parameter :: cx(1:4) = [0, 1, 0, 1], cy(1:4) = [0, 0, 1, 1]
  integer :: mi(1:4), mj(1:4)                                     ! 4 つのセル(格子の外は鏡像)
  logical :: ot(1:4), wet(1:4)                                    ! 格子の外か、水があるか
  logical :: ab, ac, bd, cdd, ad, bc
  integer :: n
  kk = 0
  if ((i < 1 .or. i >= g%nx) .and. (j < 1 .or. j >= g%ny)) return  ! 2 つの辺が交わる領域の角
  do n = 1, 4
    mi(n) = i + cx(n)
    mj(n) = j + cy(n)
    ot(n) = mi(n) < 1 .or. mi(n) > g%nx .or. mj(n) < 1 .or. mj(n) > g%ny
    wet(n) = .true.
    if (ot(n)) call bc_neumann_cell(i + cx(n), j + cy(n), wet(n), mi(n), mj(n))
    if (wet(n)) wet(n) = g%x(mi(n),mj(n)) > 0
    if (wet(n)) wet(n) = s%h(mi(n),mj(n)) >= p%dd
  end do
  if (count(wet) < 3) return
  ab = open_link(ca, cb, 5)
  ac = open_link(ca, cc, 7)
  bd = open_link(cb, cd, 7)
  cdd = open_link(cc, cd, 5)
  ad = open_link(ca, cd, 8)
  bc = open_link(cb, cc, 6)
  if (ab .and. ac .and. bd .and. cdd .and. ad .and. bc) then
    if (above(ca, cb) .and. above(cc, cd)) kk = kk + sf_xp
    if (above(cb, ca) .and. above(cd, cc)) kk = kk + sf_xm
    if (above(ca, cc) .and. above(cb, cd)) kk = kk + sf_yp
    if (above(cc, ca) .and. above(cd, cb)) kk = kk + sf_ym
  end if
  if (ab .and. ac .and. bc) kk = kk + sf_a
  if (ab .and. bd .and. ad) kk = kk + sf_b
  if (ac .and. cdd .and. ad) kk = kk + sf_c
  if (bd .and. cdd .and. bc) kk = kk + sf_d
contains
  ! セル m から k の向きのセル n へのリンクが使えるか。両端とも格子の外のリンクは、鏡像どうしのリンクで判定する
  logical function open_link(m, n, k)
    integer, intent(in) :: m, n, k
    integer :: ie, je
    open_link = wet(m) .and. wet(n)
    if (.not. open_link) return
    open_link = .not. mixing_wall(g, s, mi(m), mj(m), k, mi(n), mj(n))
    if (.not. open_link) return
    ie = i + cx(m) + die(k)
    je = j + cy(m) + dje(k)
    if (ot(m) .and. ot(n)) then
      ie = mi(m) + die(k)
      je = mj(m) + dje(k)
    end if
    if (chn%have_frw) open_link = chn%frw(ke(k),ie,je) > 0.0
    if (open_link .and. chn%have_fwd) open_link = chn%fwd(ke(k),ie,je) > 0.0
  end function

  ! セル m の水面(土石流が有効なら、流れの表面 z + h + hs)が、セル n の地盤より高いか
  logical function above(m, n)
    integer, intent(in) :: m, n
    real :: es
    es = s%z(mi(m),mj(m)) + s%h(mi(m),mj(m))
    if (s%debris_active) es = es + max(s%hs(mi(m),mj(m)), 0.0)
    above = es > s%z(mi(n),mj(n))
  end function
end function


! (1) の移す量: 組 (i,j) の交差する斜めの流量の、同じ向きに進む分。sfw(1) = x の向きの 2 辺へ、sfw(2) = y の向きの 2 辺へ
pure subroutine cross_move(sx, i, j)
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: i, j
  integer :: kk
  real :: d1, d2, m
  sx%sfw(1:2,i,j) = 0.0
  kk = sx%sfk(i,j)
  if (iand(kk, sf_xp + sf_xm + sf_yp + sf_ym) == 0) return
  d1 = -sx%mns(1,i,j)                       ! a → d
  d2 = sx%mns(3,i,j)                        ! c → b
  m = sign(min(abs(d1), abs(d2)), d1)
  if (d1 > 0.0 .and. d2 > 0.0) then         ! a → b と c → d
    if (iand(kk, sf_xp) /= 0) sx%sfw(1,i,j) = m
  else if (d1 < 0.0 .and. d2 < 0.0) then    ! b → a と d → c
    if (iand(kk, sf_xm) /= 0) sx%sfw(1,i,j) = m
  else if (d1 > 0.0 .and. d2 < 0.0) then    ! a → c と b → d
    if (iand(kk, sf_yp) /= 0) sx%sfw(2,i,j) = m
  else if (d1 < 0.0 .and. d2 > 0.0) then    ! c → a と d → b
    if (iand(kk, sf_ym) /= 0) sx%sfw(2,i,j) = m
  end if
end subroutine


! (1) の適用: エッジ行 j1 〜 j2 の流量を、両側の組が移す量で書き換える。東西の軸の辺(成分 4)は、南北の両側の組が
! そろう行 j1 + 1 から
subroutine cross_apply(g, sx, j1, j2)
  type(t_geoinfo), intent(in) :: g
  type(t_enc_status), intent(inout) :: sx
  integer, intent(in) :: j1, j2
  integer :: i, j, i1, i2
  !$omp parallel do schedule(static) private(i, j, i1, i2) default(none) shared(j1, j2, g, sx, dcp)
  do j = j1, j2
    call edge_row_span(g, j, i1, i2)
    do i = i1, i2
      sx%mns(1,i,j) = sx%mns(1,i,j) + (sx%sfw(1,i,j) + sx%sfw(2,i,j))
      sx%mns(3,i,j) = sx%mns(3,i,j) - (sx%sfw(1,i,j) - sx%sfw(2,i,j))
      if (i > dcp%ish - 1) sx%mns(2,i,j) = sx%mns(2,i,j) - (sx%sfw(2,i,j) + sx%sfw(2,i-1,j))
      if (j > j1) sx%mns(4,i,j) = sx%mns(4,i,j) - (sx%sfw(1,i,j) + sx%sfw(1,i,j-1))
    end do
  end do
  !$omp end parallel do
end subroutine


! (2) の、角のセル (ci,cj) を回り込む流れの半分。mx = +1: x の隣は東、−1: 西。my = +1: y の隣は北、−1: 南。
!   符号は、x の正の向きに進む流れ(a: 北 → 東、b: 西 → 北、c: 南 → 東、d: 西 → 南)が正。側方 Neumann の辺の外の
!   セルでは、その外側のリンクも同じ値とみなす(添字の下限で止める。上限の側は ghost_links が埋める)
pure function corner(sx, ci, cj, mx, my) result(gq)
  type(t_enc_status), intent(in) :: sx
  integer, intent(in) :: ci, cj, mx, my
  real :: gq
  real :: ew, ee, ns, nn          ! 西から入る・東へ出る・南から入る・北へ出る量
  real :: ox, oy                  ! x の隣・y の隣へ出る量(負 = 入る量)
  real :: tin, tou
  gq = 0.0
  ew = -sx%mns(4,max(ci-1,dcp%ish-1),cj)
  ee = -sx%mns(4,ci,cj)
  ns = -sx%mns(2,ci,max(cj-1,dcp%jsh-1))
  nn = -sx%mns(2,ci,cj)
  ox = ee
  if (mx < 0) ox = -ew
  oy = nn
  if (my < 0) oy = -ns
  if (ox > 0.0 .and. oy < 0.0) then         ! y の隣から入り、x の隣へ出る
    tin = max(ns, 0.0) + max(-nn, 0.0)
    tou = max(ee, 0.0) + max(-ew, 0.0)
  else if (ox < 0.0 .and. oy > 0.0) then    ! x の隣から入り、y の隣へ出る
    tin = max(ew, 0.0) + max(-ee, 0.0)
    tou = max(nn, 0.0) + max(-ns, 0.0)
  else
    return
  end if
  gq = 0.5 * abs(ox) * (abs(oy) / max(tin, tou))
  if (real(mx) * ox < 0.0) gq = -gq
end function


!----------------------------------------------------------------------
! advect_scalar の補助手続き(引数渡しの submodule レベルの手続き。§13)
!----------------------------------------------------------------------
! 浮遊砂が水の質量輸送 h u^L から差し引く輸送 h (r u^S − u_a ê_θ − α_s r (−v, u))(eul・secd。§90・§182)
!   stk: Stokes ドリフトを引く(GLM)、asym: 波の歪度・非対称の岸向きの速度を足す、rs: 立ち上げの係数、
!   sec: 二次流の輸送の速度 sx%sqx・sqy(sedsec_prepare がステップの頭に求めた値)を足す
pure subroutine sed_drift(s, sx, stk, asym, sec, rs, ci, cj, qx, qy)
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  logical, intent(in) :: stk, asym, sec
  real, intent(in) :: rs
  integer, intent(in) :: ci, cj
  real, intent(out) :: qx, qy
  qx = 0.0
  qy = 0.0
  if (stk) then
    qx = rs * s%wvus(ci,cj)
    qy = rs * s%wvvs(ci,cj)
  end if
  if (asym) then
    qx = qx - s%wvua(ci,cj) * s%wvex(ci,cj)
    qy = qy - s%wvua(ci,cj) * s%wvey(ci,cj)
  end if
  if (sec) then
    qx = qx - sx%sqx(ci,cj)
    qy = qy - sx%sqy(ci,cj)
  end if
  qx = s%h(ci,cj) * qx
  qy = s%h(ci,cj) * qy
end subroutine


!----------------------------------------------------------------------
! 分散のセルごとの係数 ds%w をステップの頭に求める(§243)
!   分散のテンソル D = D_T I + (D_L − D_T) e eᵀ(e は流れの向き。D_L = α_L h u*、D_T = α_T h u*)を、
!   8 近傍のリンクの重みに分ける。斜めのリンクに S = |D_xy|/(Δx Δy)(D_xy の符号が合う斜めの組だけ)、
!   軸のリンクに D_xx/Δx² − S と D_yy/Δy² − S を置くと、一様な D で ∇·(D∇C) の 2 次精度の差分になる。
!   D_L/D_T が 5.83(= 3 + 2√2。Δx = Δy のとき)以下ならどの向きでも重みは 0 以上、それより大きいと、軸にも
!   45 度にも沿わない流れで軸の重みの片方が負になる(負の重みのリンクは disp_flux が勾配を抑える)。
!   h u* は運動量のゼロ方程式モデル(m_swflow_enc_diff の f_diffusion_term = 2)と同じ √g n |V| h^(5/6)(Manning 則の
!   摩擦速度 u* = √g n |V| h^(-1/6))。
!   陽解法の安定数(8 本のリンクの重みの絶対値の和)が ds%lim を超えるセルは、分散の全体(重み・D_T・分散の
!   長さ)を同じ割合で縮める。起きたら最初の 1 度だけ警告し、終了時(m_swflow_enc_dispose)に数をまとめる。
!   呼ぶのは m_swflow_enc_calc のステップの頭(ハロ交換の直後。この後の continuous がセルの流速を自帯だけ書き換える
!   ので、移流の直前では帯の境界で新旧の流速が混ざる)。advect_scalar がリンクの両側の値を読むので、自帯と隣の 1 行を、
!   交換ずみの h・u・v・vv から冗長に求める(追加の交換は不要)。毎ステップ求め直すので保存しない。
!   box(任意。漂流物。§267)を渡すと、その範囲とまわり 1 セルだけを求める(advect_scalar にも同じ範囲を渡す)
!----------------------------------------------------------------------
module subroutine disp_prepare(p, g, s, ds, box)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_disp), intent(inout) :: ds
  integer, intent(in), optional :: box(1:4)   ! 値を読むセルの範囲 (i1, i2, j1, j2。省略時は自帯の全体)
  integer :: i, j, nlim
  integer :: ib1, ib2, jb1, jb2
  real :: hus, dt, dd, ex, ey, sxy, snum, smax, vh, sg
  real, parameter :: r56 = 5.0 / 6.0
  character(len=400) :: msg

  sg = sqrt(p%gg)
  nlim = 0
  smax = 0.0
  ib1 = 1
  ib2 = g%nx
  jb1 = max(dcp%jw1, dcp%js - 1)
  jb2 = min(dcp%jw2, dcp%je + 1)
  if (present(box)) then
    ib1 = box(1) - 1
    ib2 = box(2) + 1
    jb1 = max(jb1, box(3) - 1)
    jb2 = min(jb2, box(4) + 1)
  end if
  !$omp parallel do schedule(dynamic) private(i, j, hus, dt, dd, ex, ey, sxy, snum, vh) &
  !$omp                               reduction(+:nlim) reduction(max:smax) &
  !$omp   default(none) shared(dcp, g, s, p, ds, sct, sg, ib1, ib2, jb1, jb2)
  do j = jb1, jb2
    do i = max(g%wx(1,j), ib1), min(g%wx(2,j), ib2)
      ! 乾湿の移り変わりで前のステップの値が残らないように、毎回消す
      ds%w(:,i,j) = 0.0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) < p%dd) cycle
      if (s%vv(i,j) <= 0.0) cycle
      hus = sg * g%rn(i,j) * s%vv(i,j) * s%h(i,j)**r56
      dt = ds%at * hus * p%dt                          ! D_T dt
      dd = (ds%al - ds%at) * hus * p%dt                ! (D_L − D_T) dt
      ex = s%u(i,j) / s%vv(i,j)
      ey = s%v(i,j) / s%vv(i,j)
      sxy = dd * ex * ey / (g%dx * g%dy)
      ds%w(1,i,j) = (dt + dd * ex * ex) / g%dx**2 - abs(sxy)
      ds%w(2,i,j) = (dt + dd * ey * ey) / g%dy**2 - abs(sxy)
      ds%w(3,i,j) = max(sxy, 0.0)
      ds%w(4,i,j) = max(-sxy, 0.0)
      ds%w(5,i,j) = dt
      ds%w(6,i,j) = dd / s%vv(i,j)
      vh = s%h(i,j)
      if (sct%have_sect) vh = sect_v(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j))
      ds%w(7,i,j) = s%vv(i,j) * vh
      snum = 2 * sum(abs(ds%w(1:4,i,j)))
      if (snum > ds%lim) then
        ds%w(1:6,i,j) = ds%w(1:6,i,j) * (ds%lim / snum)
        if (j >= dcp%js .and. j <= dcp%je) then
          nlim = nlim + 1
          smax = max(smax, snum)
        end if
      end if
    end do
  end do
  !$omp end parallel do

  if (nlim > 0) then
    if (ds%nst == 0) then
      write(msg, '(a,i0,3(a,g0.4),a)') &
        "swflow_enc: the dispersion of "//trim(ds%what)//" is too large for dt in ", nlim, &
        " cells at t = ", s%t, " s (stability number up to ", smax, ", limit ", ds%lim, &
        "); it is reduced there (reduce dt). Further steps are only counted"
      call par_warn(trim(msg))
    end if
    ds%nst = ds%nst + 1
    ds%smax = max(ds%smax, smax)
  end if
end subroutine


!----------------------------------------------------------------------
! 水質の分散の流束: リンク k(セル (i,j) から近傍 (in,jn))を通って出ていく量(1 ステップ・セルの平面積あたり。§243)
!   両側とも水のある陸のセルで、仮想壁面でないリンクだけに呼ばれる。ua = リンクの単位幅流量の絶対値(時刻 n+1。
!   移流と同じ mn1)、fw = 通過幅係数(frw·fwd)、vhc・vhn = 両側の水深(矩形換算)。空隙率・平面積率は呼ぶ側が掛ける
!   ので、ここの流量は空隙の中の値で数える(家屋の空隙率がある計算の mn1 は辺の通過率を含む。§148)。
!   mir = 側方 Neumann の辺の斜めの面(§240)。(in,jn) は鏡像のセル(辺に沿った隣のセル)。リンクの脇の 2 つも、この
!   2 つのセルの鏡像で、水がある(塞がれない)ので、下の「開いた水面」の形だけで数える。
!   開いた水面の形と、両側が閉じた 1 本の流路(1 セル幅の川)の形を、横の開口が塞がれている割合で混ぜる(独自):
!     開いた水面: disp_prepare の 8 近傍の重み × 濃度の差(負の重みは disp_diff が差を抑える)
!     1 本の流路: 1 次元の分散の式。流れの方向の分 (D_L − D_T) h ΔC/Δr を、リンクを流れる流量で
!                 ((D_L − D_T)/|V|) |q| ΔC/Δr と書き、等方の分 D_T h ΔC/Δr を足す。流れの向きを使わないので、格子の
!                 向きと合わない川・曲がる川でも、川に沿った分散が D_L になる(8 近傍の重みでは、閉じたリンクに
!                 配った分が失われる)。流れのない行き止まりの支流には、流れの方向の分散が入らない
!   割合は、塞がれた開口を振り替えた通過幅の倍率 b = fw/qw(qw は川幅の頭打ち)から chg = (b − 1)/(b_max − 1)。
!   開いた水面の重みは (1 − chg) 倍にする。流れの方向の分は、リンクが流れに沿うときだけ補うように、b に単位幅流量の比
!   ua/|q|(|q| は両側のセルの平均)を掛けた (b ua/|q| − 1)/(c b_max − 1) と chg の小さいほうを掛ける: 1 セル幅の
!   流路では b = b_max・ua = |q| で 1、流れに横向きのリンクでは、片側の開口が塞がれていても 0(階段状の岸に沿う斜めの
!   流れで、横に広げない)。c = cos 22.5° は、曲がる川の河道セルの流速(リンクの流量の組み立て)が数 % ずれる分の余裕
!----------------------------------------------------------------------
function disp_flux(p, g, s, ds, c, i, j, k, in, jn, mir, ua, fw, vhc, vhn) result(fd)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_disp), intent(in) :: ds
  real, intent(in) :: c(dcp%ish:, dcp%jsh:)
  integer, intent(in) :: i, j, k, in, jn
  logical, intent(in) :: mir
  real, intent(in) :: ua, fw, vhc, vhn
  real :: fd, uq, qw, b, qc, num, den, chg, chf, he, dc, wk, rk
  integer, parameter :: kd(1:8) = [ 3, 2, 4, 1, 1, 4, 2, 3]   ! リンクの向き → 重みの番号(ds%w の 1〜4)
  real, parameter :: c225 = 0.9238795                         ! cos 22.5°

  fd = 0.0
  dc = c(i,j) / vhc - c(in,jn) / vhn
  he = min(vhc, vhn)
  uq = ua
  if (chn%have_gvw) uq = ua / gv_edge(s, i, j, in, jn)
  qw = chn_width_cap(g, i, j, in, jn)
  b = fw / qw
  chg = 0.0
  chf = 0.0
  if (b > 1.0 .and. geo%bcl(k) > 0.0 .and. .not. mir) then
    chg = min((b - 1.0) / geo%bcl(k), 1.0)
    qc = (ds%w(7,i,j) + ds%w(7,in,jn)) / 2
    num = b * uq - qc
    den = (c225 * (1.0 + geo%bcl(k)) - 1.0) * qc
    if (num >= chg * den) then
      chf = chg
    else if (num > 0.0) then
      chf = num / den
    end if
  end if
  if (chg < 1.0) then
    wk = (ds%w(kd(k),i,j) + ds%w(kd(k),in,jn)) / 2
    if (wk < 0.0) then
      fd = (1.0 - chg) * min(b, 1.0) * he * wk * disp_diff(p, g, s, c, i, j, k, in, jn, dc)
    else
      fd = (1.0 - chg) * min(b, 1.0) * he * wk * dc
    end if
  end if
  if (chg > 0.0) then
    ! 1 本のリンクで動かす量は、浅い側の水の 1/4 まで(流れが急に変わるステップの安全弁。ふつうは disp_prepare の
    ! 安定数の上限のほうが先に効く)
    rk = (chg * (ds%w(5,i,j) + ds%w(5,in,jn)) * he + chf * (ds%w(6,i,j) + ds%w(6,in,jn)) * uq) / (2 * geo%w8dr2(k))
    fd = fd + min(rk, 0.25 * he) * dc
  end if
  fd = qw * fd
end function


! 負の重みのリンクで使う濃度の差(自セル − 近傍): リンクの線の上の、1 つ手前と 1 つ先の差の 2 倍までに抑え、どちらかと
! 符号が違えば 0 にする(minmod。§243)。濃度の低いセルから高いセルへ運ぶ流束なので、抑えないと負の濃度・新しい極大が
! できる。抑えた流束は「(手前の差か先の差)× 0〜2」と書けるので、8 本の重みの和が安定数の上限の中なら、濃度は周りの
! 最大・最小を超えない
function disp_diff(p, g, s, c, i, j, k, in, jn, dc) result(d)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real, intent(in) :: c(dcp%ish:, dcp%jsh:)
  integer, intent(in) :: i, j, k, in, jn
  real, intent(in) :: dc
  real :: d, sg, a, b
  sg = sign(1.0, dc)
  d = 0.0
  a = 2 * sg * disp_step(p, g, s, c, 2*i-in, 2*j-jn, k, i, j)
  if (a <= 0.0) return
  b = 2 * sg * disp_step(p, g, s, c, in, jn, k, 2*in-i, 2*jn-j)
  if (b <= 0.0) return
  d = sg * min(abs(dc), a, b)
end function


! 向き k に並ぶ 2 つのセルの濃度の差 C(ia,ja) − C(ib,jb)。どちらかが領域の外・海・乾いたセルか、間に仮想壁面があれば 0
! 負の重みになるのは軸のリンクだけ(斜めの重みは 0 以上)なので、2 つのセルは同じ行か同じ列に並び、仮想壁面の判定が読むのも
! この 2 つのセルの行だけ。隣のセルのさらに先でもハロの 2 行に収まり、帯の境で値がそろう
function disp_step(p, g, s, c, ia, ja, k, ib, jb) result(d)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  real, intent(in) :: c(dcp%ish:, dcp%jsh:)
  integer, intent(in) :: ia, ja, k, ib, jb
  real :: d
  d = 0.0
  if (min(ia, ib) < 1 .or. max(ia, ib) > g%nx) return
  if (min(ja, jb) < max(dcp%jsh, 1) .or. max(ja, jb) > min(dcp%jeh, g%ny)) return
  if (g%x(ia,ja) <= 0 .or. g%x(ib,jb) <= 0) return
  if (g%sw(ia,ja) > 0 .or. g%sw(ib,jb) > 0) return
  if (s%h(ia,ja) < p%dd .or. s%h(ib,jb) < p%dd) return
  if (mixing_wall(g, s, ia, ja, k, ib, jb)) return
  d = conc(c(ia,ja), s%h(ia,ja), ia, ja) - conc(c(ib,jb), s%h(ib,jb), ib, jb)
end function


!----------------------------------------------------------------------
! 浮遊砂の二次流の輸送の速度 α_s r (−v, u) をステップの頭に求める(geomorph の susp_secflow。§182)
!   r = N* h κ と係数 α_s は m_secflow の secflow_susp が、ステップの頭に交換した時刻 n の h・u・v・vv
!   から求める。速度は湾曲の内側向き(r n̂ |V|。n̂ = (−v, u)/|V| は左法線で、κ n̂ が曲率中心を向く)。
!   advect_scalar の辺の流束が両側のセルの値を読むので、自帯を求めた後にハロを交換する。
!   呼ぶのは m_swflow_enc_calc のステップの頭(ハロ交換の直後。この後の continuous がセルの流速を
!   自帯だけ書き換えるので、移流の直前では帯の境界で新旧の流速が混ざる)。毎ステップ求め直すので保存しない
!----------------------------------------------------------------------
module subroutine sedsec_prepare(p, g, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j
  real :: rr

  ! 横断流速比 α_s r を sqx に置き、自帯で速度に直す
  call secflow_susp(opt%sec, opt%sec_ck, opt%sec_wf, p, g, s%h, s%u, s%v, s%vv, sx%sqx)
  !$omp parallel do schedule(static) private(i, j, rr) default(none) shared(dcp, g, s, sx)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      rr = sx%sqx(i,j)
      sx%sqx(i,j) = -rr * s%v(i,j)
      sx%sqy(i,j) = rr * s%u(i,j)
    end do
  end do
  !$omp end parallel do
  call par_halo_cell(sx%sqx)
  call par_halo_cell(sx%sqy)
end subroutine


! セルの体積濃度 c/vh(σ 非適用セルは vh = h。供給元と同じ定義)
!   cc・hh: セル (ci, cj) の積分量 c と水深 h(呼ぶ側が読んで値で渡す。配列を渡すと、呼び出しごとに配列の
!   記述子を組み直す命令が入る)
pure function conc(cc, hh, ci, cj) result(cv)
  real, intent(in) :: cc, hh
  integer, intent(in) :: ci, cj
  real :: cv
  if (sct%have_sect) then
    cv = cc / sect_v(hh, sct%sdep(ci,cj), sct%sfl(ci,cj))
  else
    cv = cc / hh
  end if
end function


! MUSCL + van Leer の面値(流れの移流項 face_value と同じ限定器。§68.6・§78)
!   ψ(r) = (r + |r|)/(1 + |r|)、r = a/d(a = c_up − c_uu、d = c_dn − c_up)を
!   比 r を作らずに書く: a·d > 0 なら ψ/2·d = a·d/(a + d)、そうでなければ 0。
!   d が極小のとき r が オーバーフローして SIGFPE になるのを避ける
!   (濃度は 1e-300 級の値を取りうる)。a·d > 0 なら |a + d| >= max(|a|, |d|) で
!   割り算は安全。c_dn = c_up なら面値 = c_up(一様濃度は一様のまま)
pure function muscl_face(cup, cdn, cuu) result(f)
  real, intent(in) :: cup, cdn, cuu
  real :: f, a, d
  a = cup - cuu
  d = cdn - cup
  if (a * d > 0.0) then
    f = cup + a * d / (a + d)
  else
    f = cup
  end if
end function


!----------------------------------------------------------------------
! 混合粒径と土石流の併用(geomorph の f_bedmix と f_debris。developer.md §139)の、粒径階ごとの土砂柱 s%hsk の
! 輸送。流れの土砂 hs を粒径階ごとの柱に分けて持ち、柱を 1 本ずつ既存のカーネル advect_scalar で運んで、
! hs をその和に置き換える(カーネルは変えない)。カーネルは柱状量について 1 次の同次式(1 次風上は線形、
! MUSCL の面値も c を定数倍すれば定数倍になる)なので、組成が空間に一様なら粒径階の和は hs を 1 本で運んだ
! 結果に丸めの範囲で一致する。組成が場所で変わる所では、制限関数が粒径階ごとに働く分だけ違う
! (粒径階ごとの保存は厳密)。s%hsk が確保されているときだけ呼ばれる(無効時は呼ばない)。
!   halo_solid_classes  : ステップ頭のハロ交換(collective。確保の判定は全ランク同一)
!   advect_solid_classes: 粒径階ごとの移流(系外との出入りは台帳 s%hskx へ。境界流入の濃度は
!                         b%csink = 流入濃度 × 粒径階の割合)と、hs1 = 粒径階の和
!   commit_solid_classes: hsk1 → hsk(complete から。範囲・スキップは hs と同じ)
!   stage_solid_classes : 水位規定セルの置き直し(粒径階ごと。台帳の列 4・5)
!----------------------------------------------------------------------
module subroutine halo_solid_classes(s)
  type(t_state), intent(inout) :: s
  integer :: kc
  do kc = 1, size(s%hsk, 3)
    call par_halo_cell(s%hsk(:,:,kc))
  end do
end subroutine


module subroutine advect_solid_classes(p, g, s, b, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_boundary), intent(in) :: b
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j, kc, nc
  real :: sm

  nc = size(s%hsk, 3)
  do kc = 1, nc
    if (allocated(b%csink)) then
      call advect_scalar(p, g, s, sx, s%hsk(:,:,kc), sx%hsk1(:,:,kc), cbin=b%csink(:,:,kc), &
                         xrow=s%hskx(:,:,kc))
    else
      call advect_scalar(p, g, s, sx, s%hsk(:,:,kc), sx%hsk1(:,:,kc), xrow=s%hskx(:,:,kc))
    end if
  end do
  ! hs1 = 粒径階の和(advect_scalar の書き込み集合と同じセル。和の順は粒径階の番号順で固定)
  !$omp parallel do schedule(static) private(i, j, kc, sm) &
  !$omp   default(none) shared(dcp, g, nc, sx)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%sw(i,j) > 0) cycle
      if (g%x(i,j) <= 0) cycle
      sm = 0.0
      do kc = 1, nc
        sm = sm + sx%hsk1(i,j,kc)
      end do
      sx%hs1(i,j) = sm
    end do
  end do
  !$omp end parallel do
end subroutine


module subroutine commit_solid_classes(g, s, sx)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(in) :: sx
  integer :: i, j, kc

  !$omp parallel do schedule(static) private(i, j, kc) &
  !$omp   default(none) shared(dcp, s, g, sx)
  do j = dcp%js, dcp%je
    do kc = 1, size(s%hsk, 3)
      do i = g%wx(1,j), g%wx(2,j)
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        s%hsk(i,j,kc) = sx%hsk1(i,j,kc)
      end do
    end do
  end do
  !$omp end parallel do
end subroutine


module subroutine stage_solid_classes(g, b, s, ck, hh, h_is_vh, jlo, jhi)
  type(t_geoinfo), intent(in) :: g
  type(t_boundary), intent(in) :: b
  type(t_state), intent(inout) :: s
  real, intent(inout) :: ck(dcp%ish:, dcp%jsh:, 1:)   ! s%hsk(ステップ頭)か書き込み先 hsk1(boundary_h の後)
  real, intent(in) :: hh(dcp%ish:, dcp%jsh:)
  logical, intent(in) :: h_is_vh
  integer, intent(in) :: jlo, jhi
  integer :: kc

  do kc = 1, size(ck, 3)
    call stage_scalar_reset(g, b, s%gv, ck(:,:,kc), hh, h_is_vh, jlo, jhi, .false., s%hskx(:,:,kc))
  end do
end subroutine

end submodule
