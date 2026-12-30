submodule(m_swflow_enc) m_swflow_enc_channel
  ! 河道水理モデル(堤防・開口補正・サブグリッド河道幅)の構築・適用層
  ! (m_swflow_enc_adv / _bc と同じ「親の私有状態へのホスト結合を活かした
  !  コード分割」の submodule)。
  !   - build_channel_frw : エッジ別通過幅係数 frw(開口補正+幅キャップ)と
  !                         セル方向別通水率 cwx/cwy の構築(init で1回)
  !   - build_wfrac       : セルの河道平面積率 wfrac の構築(init で1回)
  !   - wall_length_init  : 仮想壁面のエッジが受け持つ壁の長さの重み wlw・wws と、閉じる斜めの辺
  !                         (f_wall_length = 1。init で1回。§203)
  !   - bank_wall         : 堤防(仮想壁面)エッジの uve1/mne1 上書き
  !                         (calc_kth_momentum から毎エッジ呼ばれるホット
  !                          コール。submodule 境界のインライン化は
  !                          nvfortran だけ効かない点は adv_edge と同じ。§3)。
  !                         全壊した破堤口の流れ(breach_flow。§226)も含む
  !   - breach_share      : 全壊した破堤口として開いている割合(掃流砂などが通す分。sblk も使う。§226)
  !   - release_breach_fwd: 全壊した破堤口のそばで、静的な開口補正 frw の振り替えを戻す(build_fwd の最後の段。§226)
  !   - opening_share     : 堤防壁の向こうの斜め先が、全壊した破堤口として開いている割合(sblk も使う。§226)
  !   - pwall_crest / pwall_kind / pwall_apply : 水田の区画の畦畔(仮想壁面)の判定と、
  !                         畦畔・落水口の装置則によるエッジの上書き(水田貯留の表現 B。登録は
  !                         m_swflow_enc_set_plot_walls。developer.md §127.8、
  !                         docs/paddy_plan.md §14)
  ! 設計の正本は developer.md §17(堤防)、§18(開口補正・河道幅)。
  ! bc と違い、状態(frw/wfrac/cwx/cwy と有効フラグ)は親モジュールに置く:
  ! ホスト結合は submodule→親の一方向で、これらを読むのは親カーネルの
  ! ホットパスだから(§18)。本 submodule はその構築者にすぎない。
  ! 親の重みシェア(lpx/lpy/ldx/ldy, l8x/l8y, w8dr)・方位定数(din/dje 等)は
  ! ホスト結合で参照する。dcp・zbank_min 等の use 経由の名前は nvfortran
  ! バグ回避のため submodule 側で直接 use する(§13)。
  ! 補助手続きは contained にせず引数渡しの submodule レベル手続きにする(§13)
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo, zbank_min, zbank_none
  use m_state, only : t_state
  use m_parallel, only : dcp, par_stop, par_info, par_allreduce_maxi, par_allreduce_sumi
  use m_util, only : itoa
  use list_channel, only : t_list_channel, nbrsmax, nbrvmax
  ! 時系列補間は m_boundary の公開手続きを共用する(以前あった同一実装の
  ! 複製は削除: nvfortran は submodule のホスト結合で祖先の use を
  ! only 制限なしに見せるため、複製の再宣言が 1254 エラーになる。§13)
  use m_boundary, only : interp_series
  use m_paddy_law, only : t_pddev, t_gtab, dev_q   ! 水田の落水口の装置則(表現 B。§127.8)
  implicit none

  ! エッジ格納スロットの k 成分(親の continuous と同じ写像)
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]

  ! 破堤の状態(t_breach 型・br/行バケット)は親モジュールに置く
  ! (frw/wfrac/cwx と同じ「状態は親、構築は本 submodule」の様式。
  ! submodule 内に置けない理由は §13 の classic flang 系不具合2件:
  ! submodule 内定義型は AOCC の LTO が型記述子を解決できず、親の
  ! private 型は submodule の宣言部から見えない)

contains

!----------------------------------------------------------------------
! エッジ別通過幅係数テーブル frw の構築(developer.md §18)
!
! [開口補正(have_bopen)]
!   河道—河道の法線エッジ(成分4: x横断、成分2: y横断)について、
!   同じ横断方向の斜め開口のうち堤防壁で恒久的に塞がれた本数
!   (エッジ両側セルの平均)のシェアを法線エッジへ振り替える:
!     成分4: frw = (lpy + nb·ldy) / lpy    (nb = 塞がり本数の平均 0〜2)
!     成分2: frw = (lpx + nb·ldx) / lpx
!   斜めエッジ(成分1, 3)と壁エッジ(越流の敷幅)は 1 のまま。
!   「塞がれた」= その側の河道セルが天端を持ち(zbank 有効)、斜め先が
!   堤内地(x>0, sw=0, rw<=0)。bank_wall の発動条件と同一に保つこと。
!   領域外(x<=0)は従来どおり無フラックスのままで振り替え対象にしない。
!   斜めエッジ(成分1,3)には対称に、両端セルが共有する側方 2 セルの塞がれた
!   軸開口シェア(d̂ 投影)を振り替える(diag_reassign。§68.11)。
!
! [幅キャップ(have_width)]
!   河道—河道の全成分エッジについて、両セルの河道幅の最小値 W_e
!   (正の値のみ。両方幅情報なしなら対象外)から
!     q = min(W_e / 面長, 1)   面長: 成分4=dy, 成分2=dx,
!                              成分1,3=dx·dy/dr(斜めの自然幅。§68.11)
!   を frw に重畳する。直線河道では法線エッジが幅 W_e を担い、蛇行の
!   屈曲では法線+斜めショートカットへ横断合計 W_e が按分される。
!   W_e ≥ 面長では q = 1 で解像河道の表現と厳密一致(退化性)。
!
! MPI: 入力(rw/sw/x は全域、zbank / wrw は帯+ハロ)から各ランクが
!   自分のエッジ行 jsh..jeh-1 を決定的演算で冗長構築する(通信不要。
!   §11「冗長計算=配布機構」)。行 jsh-1, jeh は参照されないため 1 のまま
!----------------------------------------------------------------------
module subroutine build_channel_frw(g)
  type(t_geoinfo), intent(in) :: g
  integer :: i, j, jlo, jhi, k, in, jn, ie, je
  real :: nb, capd, qb, f0
  logical :: wall

  allocate(chn%frw(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 1.0)

  jlo = max(dcp%jsh, 1)
  jhi = min(dcp%jeh, g%ny)
  ! 斜めエッジの幅キャップの分母 = 斜めの自然幅 dx·dy/dr(セル面積/対角
  ! 路長。dx=dy で 0.707·dx)。旧 √(dx·dy) から変更(§68.11): 対角 1 セル
  ! 河道で W = 自然幅のとき係数がちょうど 1 になり、貯留 wfrac = 1・流速
  ! 正規化 1 と整合する。W がこれを超える対角河道は「解像」扱い(自然幅で
  ! 頭打ち。より広い河道は 2 セル厚の階段で表す)
  capd = g%dx * g%dy / sqrt(g%dx**2 + g%dy**2)

  ! x法線エッジ(成分4): セル (i,j)-(i+1,j) の間
  do j = jlo, jhi
    do i = dcp%ish, dcp%ieh - 1
      if (.not. is_channel(g, i, j) .or. .not. is_channel(g, i+1, j)) cycle
      if (chn%have_bopen) then
        nb = (real(nblk(g, i, j, i+1)) + real(nblk(g, i+1, j, i))) / 2
        if (nb > 0) chn%frw(4,i,j) = (geo%lpy + nb * geo%ldy) / geo%lpy
      end if
    end do
  end do

  ! y法線エッジ(成分2): セル (i,j)-(i,j+1) の間
  !   両セルの zbank / wrw(帯確保 jsh:jeh)を読むため上限は jeh-1
  !   (時間ループが参照するエッジ行は je+1 = jeh-1 まで。§11)
  do j = jlo, min(dcp%jeh - 1, g%ny - 1)
    do i = dcp%ish, dcp%ieh
      if (.not. is_channel(g, i, j) .or. .not. is_channel(g, i, j+1)) cycle
      if (chn%have_bopen) then
        nb = (real(nblk_y(g, i, j, j+1)) + real(nblk_y(g, i, j+1, j))) / 2
        if (nb > 0) chn%frw(2,i,j) = (geo%lpx + nb * geo%ldx) / geo%lpx
      end if
    end do
  end do

  ! 斜めエッジ(成分1: (i,j)-(i+1,j+1)、成分3: (i,j+1)-(i+1,j))への対称な
  ! 振り替え(developer.md §68.11)。両端セルが共有する 2 つの側方セル
  ! (成分1 なら (i+1,j) と (i,j+1))が堤防壁で塞がれた分を斜めエッジへ
  ! 振り替え、2 つとも塞がれた直線の対角 1 セル河道で通過幅が斜めの自然幅
  ! dx·dy/dr(dx=dy で 0.707·dx。4.14 → 7.07)になるようにする。軸の規則が
  ! 直線の軸 1 セル河道で lpy·dy → dy(自然幅)にするのと対称。塞がり判定は
  ! 両端セルから見た平均(軸の規則と同形)。屈曲部では開いた軸エッジと
  ! 斜めエッジの両方が増強されるため横断合計が自然幅を超える
  ! (channel_model.md §3)。4 近傍(p_diagratio = 0)は斜めの辺に幅がないので、振り替え先がない
  if (chn%have_bopen .and. geo%l8(1) > 0) then
    do j = jlo, min(dcp%jeh - 1, g%ny - 1)
      do i = dcp%ish, dcp%ieh - 1
        if (is_channel(g, i, j) .and. is_channel(g, i+1, j+1)) then
          chn%frw(1,i,j) = 1.0 + diag_reassign(g, i, j, i+1, j+1) / geo%l8(1)
        end if
        if (is_channel(g, i, j+1) .and. is_channel(g, i+1, j)) then
          chn%frw(3,i,j) = 1.0 + diag_reassign(g, i, j+1, i+1, j) / geo%l8(3)
        end if
      end do
    end do
  end if

  ! 側方 Neumann の辺を、河道が堤防ごと横切る所の境界の面(§220)。辺の外は鏡像なので、堤防に塞がれた斜めの面の
  ! シェアを、内部の河道—河道の辺と同じ規則で、辺の法線方向の面へ振り替える
  if (chn%have_bopen .and. bcs%have_neumann) then
    do j = jlo, jhi
      do i = max(dcp%ish, 1), min(dcp%ieh, g%nx)
        if (i /= 1 .and. i /= g%nx .and. j /= 1 .and. j /= g%ny) cycle
        if (.not. is_channel(g, i, j)) cycle
        do k = 1, 8
          in = i + din(k)
          jn = j + djn(k)
          if (in >= 1 .and. in <= g%nx .and. jn >= 1 .and. jn <= g%ny) cycle
          call bound_opening(g, i, j, k, in, jn, f0, wall)
          if (f0 /= 1.0) chn%frw(ke(k), i+die(k), j+dje(k)) = f0
        end do
      end do
    end do
  end if

  if (chn%have_width) then
    ! セルの方向別通水率 cwx/cwy(u,v 正規化係数)を、幅キャップを
    ! frw に乗せる「前」に構築する: 分子=キャップ後の開口和、
    ! 分母=キャップ前(振り替えのみ)の開口和。比の形にすることで
    ! W ≥ 面長のセルでは分子=分母となり厳密に 1.0(退化性)。
    ! 対象は自帯セル js..je のみ(ハロ行の u,v は交換で得るため不要)。
    ! 壁エッジ(zbank 有効な河道セル↔堤内地)は u,v に寄与しないため
    ! 和から除外する(含めると比が 1 に希釈され正規化が失われる)
    call build_cw(g, capd)

    ! σ 有効時と動的通水率(壁なし幅モード。§68.32)はキャップ前の frw を
    ! 保存する(cw_cell / build_cwd が build_cw と同じ分母・分子を再構成する
    ! ため。§26)
    if (sct%have_sect .or. chn%have_cwd) then
      allocate(sct%frw0, source = chn%frw)
    end if

    ! 幅キャップ q を全成分の河道—河道エッジへ重畳する
    ! (q の計算は build_cw と同じ wcap = 決定的に同値)
    ! 河道—海セル(fn_sw)の面も対象(2026-10-22。§18): 幅河道の河口は
    ! 「同じ幅の河道が海へ続く」として開いた辺境界の面と同じ幅キャップを
    ! 与える(自然幅のままだと狭い河道の貯留を速く抜き、流速正規化が薄まる)
    do j = jlo, jhi
      do i = dcp%ish, dcp%ieh - 1
        if (.not. width_face(g, i, j, i+1, j)) cycle
        chn%frw(4,i,j) = chn%frw(4,i,j) * wcap(g, i, j, i+1, j, g%dy)
      end do
    end do
    do j = jlo, min(dcp%jeh - 1, g%ny - 1)
      do i = dcp%ish, dcp%ieh
        if (.not. width_face(g, i, j, i, j+1)) cycle
        chn%frw(2,i,j) = chn%frw(2,i,j) * wcap(g, i, j, i, j+1, g%dx)
      end do
    end do
    ! 斜めエッジ: 成分1 は添字 (a,b) でセル (a,b)-(a+1,b+1) を、
    !   成分3 はセル (a,b+1)-(a+1,b) を繋ぐ(die/dje の正準)。
    !   幅キャップのみ(開口補正は法線へ振り替える設計のため対象外)
    do j = jlo, min(dcp%jeh - 1, g%ny - 1)
      do i = dcp%ish, dcp%ieh - 1
        if (width_face(g, i, j, i+1, j+1)) then
          chn%frw(1,i,j) = chn%frw(1,i,j) * wcap(g, i, j, i+1, j+1, capd)
        end if
        if (width_face(g, i, j+1, i+1, j)) then
          chn%frw(3,i,j) = chn%frw(3,i,j) * wcap(g, i, j+1, i+1, j, capd)
        end if
      end do
    end do
    ! 開いた辺境界の面(developer.md §68.26): 幅情報を持つ河道セルの
    ! 枠外近傍への面は「同じ幅の河道が外側へ続く」として、内部の
    ! 河道—河道エッジと同じ幅キャップ q = min(W/面長, 1) を与える。
    ! 係数なし(=1)のままだと、連続式の流出が自然幅あたりになって狭い
    ! 河道の貯留を抜き切るうえ、セル流速の再構成(Σ uve·w·frw / cwx)で
    ! 境界面の流速だけが 1/cwx 倍に増幅される正帰還になり発散する
    ! (対角 W=4 の東辺終端で毎ステップ ×1.26)。build_cw / cw_cell も
    ! 同じ面を同じ q で開口和に含める(境界セルの cwx が内部と同じ比に
    ! なる条件)。閉じた辺(壁)は無フラックスで対象外。区間流入の法線面
    ! (bc_inflow_face)は係数 1 のまま: 規定流量は面幅で按分した mn1 を
    ! 連続式がそのまま取り込む(質量厳密)。build_cw も同じ面を q=1 で
    ! 数えるので整合する
    if (bcs%have_open_bc) then
      do j = max(dcp%jsh, 1), min(dcp%jeh, g%ny)
        do i = dcp%ish, dcp%ieh
          if (i /= 1 .and. i /= g%nx .and. j /= 1 .and. j /= g%ny) cycle
          if (.not. is_channel(g, i, j)) cycle
          if (g%wrw(i,j) <= 0.0) cycle
          ! 開面に共通の係数 q_b(流向への投影幅で正規化。合計流出 = W·u·h。
          ! 2026-10-04 に面ごとの min(W/面長, 1) から変更: 軸終端で 1.24 W、
          ! 対角終端で 0.88 W になり終端セルの水深が下がる/盛り上がった)
          qb = qb_bound(g, i, j)
          do k = 1, 8
            in = i + din(k)
            jn = j + djn(k)
            if (in >= 1 .and. in <= g%nx .and. jn >= 1 .and. jn <= g%ny) cycle
            if (.not. bc_open_face(in, jn)) cycle
            if (bc_inflow_face(in, jn)) cycle
            ie = i + die(k)
            je = j + dje(k)
            if (je < dcp%jsh - 1 .or. je > dcp%jeh) cycle
            ! 側方 Neumann の辺では、堤防の壁の面は 1(内部の壁の辺と同じ)、ほかの面は開口補正を重ねる(§220)
            call bound_opening(g, i, j, k, in, jn, f0, wall)
            chn%frw(ke(k), ie, je) = qb * f0
            if (wall) chn%frw(ke(k), ie, je) = 1.0
          end do
        end do
      end do
    end if
  end if
end subroutine


!----------------------------------------------------------------------
! 境界セルの開面に共通の幅係数 q_b = min(W / Wn, 1)(§68.26)
!   Wn = Σ_open l8_k·max(n̂_k·d̂, 0) は開面(流入面を除く)の河道流向 d̂ への
!   投影幅(軸河道の終端で dx、対角河道で dx·dy/dr = 斜めの自然幅)。d̂ は
!   河道マスク上の河道近傍セルから自セルへ向かうベクトルの和(終端セルでは
!   上流側近傍 1 つ = 流下方向)。河道近傍がない孤立セルは辺の外向き法線。
!   開面すべてに同じ q_b を与えると、流向 d̂ の流れに対する合計流出が
!   ちょうど W·u·h になる(ENC の配分 Σ l8·n̂ が自然幅になる性質)。
!   静的(マスク幾何のみ)なので cwx との整合が保てる。build_cw / cw_cell
!   も同じ値を使う。側方 Neumann の辺で堤防が塞ぐ面は開面に数えず、残りの面は
!   開口補正 f0 を掛けた幅で数える(bound_opening。§220)
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! 境界河道セルの流向 d̂(河道マスク上の河道近傍から自セルへのベクトル和の
! 向き。終端セルでは上流側近傍 = 流下方向)。近傍なし・対称なら辺の
! 外向き法線(角は合成)。それも無ければ偽。qb_bound と put_bc_faces
! (幅河道の終端セルの出口流束。§68.30)が同じ d̂ を使う
!----------------------------------------------------------------------
module function chan_dir(g, i, j, ux, uy) result(ok)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  real, intent(out) :: ux, uy
  logical :: ok
  integer :: k, in, jn
  real :: vn
  ok = .true.
  ux = 0.0
  uy = 0.0
  do k = 1, 8
    in = i + din(k)
    jn = j + djn(k)
    if (in < 1 .or. in > g%nx .or. jn < 1 .or. jn > g%ny) cycle
    if (is_channel(g, in, jn)) then
      ux = ux - real(din(k)) * g%dx
      uy = uy - real(djn(k)) * g%dy
    end if
  end do
  vn = sqrt(ux**2 + uy**2)
  if (vn > 0.0) then
    ux = ux / vn
    uy = uy / vn
  else
    ! 河道近傍なし(孤立セル)または対称: 辺の外向き法線(角は合成)
    ux = 0.0
    uy = 0.0
    if (i == 1) ux = -1.0
    if (i == g%nx) ux = 1.0
    if (j == 1) uy = -1.0
    if (j == g%ny) uy = 1.0
    vn = sqrt(ux**2 + uy**2)
    if (vn <= 0.0) then
      ok = .false.
      return
    end if
    ux = ux / vn
    uy = uy / vn
  end if
end function


function qb_bound(g, i, j) result(q)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  real :: q
  integer :: k, in, jn
  real :: ux, uy, wn, f0
  logical :: wall
  q = 1.0
  if (.not. chan_dir(g, i, j, ux, uy)) return
  wn = 0.0
  do k = 1, 8
    in = i + din(k)
    jn = j + djn(k)
    if (in >= 1 .and. in <= g%nx .and. jn >= 1 .and. jn <= g%ny) cycle
    if (.not. bc_open_face(in, jn)) cycle
    if (bc_inflow_face(in, jn)) cycle
    call bound_opening(g, i, j, k, in, jn, f0, wall)
    if (wall) cycle
    wn = wn + geo%l8(k) * f0 * max(geo%n8x(k) * ux + geo%n8y(k) * uy, 0.0)
  end do
  if (wn > 0.0) q = min(g%wrw(i,j) / wn, 1.0)
end function


!----------------------------------------------------------------------
! 河道のセル (ic,jc) から枠外の位置 (in,jn) への面(向き k)の、静的な開口補正 f0 と、堤防の壁か(wall)。§220
!   側方 Neumann の辺の外は鏡像なので、辺に届く堤防は、辺に直角に外へ続く。鏡像のセルが堤内地の斜めの面は壁で、
!   内部の壁の辺と同じく開口和に入れない。辺の法線方向の面(鏡像は自セル = 同じ河道の続き)は、塞がれた斜めの面の
!   シェアを、内部の河道—河道の辺と同じ規則で受け取る: f0 = (lp + nb·ld) / lp(nb は塞がれた斜めの面の数。鏡像の
!   セルから見た数も同じなので、両端の平均もこの値)。斜めの面どうしの振り替え(diag_reassign)は、鏡像では側方の
!   2 セルが両端の河道のセル自身になるので起きない。
!   型 3 でない辺と、堤防のない計算では、f0 = 1・wall = .false.(辺の外に相手のセルがない)。
!   状態 s を与えると、全壊した破堤口として開いている斜めの面を、塞がれた面に数えない(release_breach_fwd。§226)
!----------------------------------------------------------------------
subroutine bound_opening(g, ic, jc, k, in, jn, f0, wall, s)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ic, jc, k, in, jn
  real, intent(out) :: f0
  logical, intent(out) :: wall
  type(t_state), intent(in), optional :: s
  integer :: m, nb, im, jm
  real :: rel                     ! 塞がれた面のうち、開いている分
  logical :: ok
  f0 = 1.0
  wall = .false.
  if (.not. (bcs%have_neumann .and. g%bank_active)) return
  if (din(k) /= 0 .and. djn(k) /= 0) then
    call bc_neumann_link(g, ic, jc, in, jn, ok, im, jm)
    if (ok) wall = blocked(g, ic, jc, im, jm)
    return
  end if
  if (.not. chn%have_bopen) return
  nb = 0
  rel = 0.0
  do m = -1, 1, 2
    if (din(k) == 0) then
      call bc_neumann_link(g, ic, jc, ic + m, jn, ok, im, jm)    ! 南北の辺の斜めの面
    else
      call bc_neumann_link(g, ic, jc, in, jc + m, ok, im, jm)    ! 東西の辺の斜めの面
    end if
    if (ok) then
      if (blocked(g, ic, jc, im, jm)) then
        nb = nb + 1
        if (present(s)) rel = rel + opening_share(g, s, ic, jc, im, jm, .true.)
      end if
    end if
  end do
  if (nb == 0) return
  if (din(k) == 0) then
    f0 = (geo%lpx + (nb - rel) * geo%ldx) / geo%lpx
  else
    f0 = (geo%lpy + (nb - rel) * geo%ldy) / geo%lpy
  end if
end subroutine


!----------------------------------------------------------------------
! セルの河道平面積率 wfrac の構築(developer.md §18)
!   wfrac = min(W · L_ch / (dx·dy), 1)。
!   L_ch は河道長のセル内通過長の近似で、河道隣接8近傍(x>0, sw=0,
!   rw>0)への半距離 w8dr(k)/2 の総和(直線 x 河道で dx、屈曲・合流・
!   異方格子が1つの定義で閉じる)。河道隣接ゼロの孤立河道セルは
!   L_ch = min(dx, dy) とみなす。下限は g%min_gv(gv と同じ理由の
!   数値ガード)。非河道セル・幅情報なし(W<=0)セルは 1。
!   蛇行によるセル内河道長の延長(蛇行係数)は表現しない(§18)。
!   MPI: 各ランクが帯 jsh..jeh を冗長構築(rw/sw/x 全域、wrw 帯+ハロ)
!----------------------------------------------------------------------
module subroutine build_wfrac(g)
  type(t_geoinfo), intent(in) :: g
  integer :: i, j, k, in, jn
  real :: w, lch

  allocate(chn%wfrac(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 1.0)

  do j = max(dcp%jsh, 1), min(dcp%jeh, g%ny)
    do i = dcp%ish, dcp%ieh
      if (g%x(i,j) <= 0 .or. g%sw(i,j) /= 0 .or. g%rw(i,j) <= 0) cycle
      w = g%wrw(i,j)
      if (w <= 0.0) cycle                     ! 幅情報なし: 解像扱い
      lch = lch_cell(g, i, j)
      chn%wfrac(i,j) = min(w * lch / (g%dx * g%dy), 1.0)
      chn%wfrac(i,j) = max(chn%wfrac(i,j), g%min_gv)
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 仮想壁面のエッジが受け持つ壁の長さ(f_wall_length = 1。developer.md §203。ENCflow 独自)
!
!   8 方向の辺は、軸の辺も斜めの辺も通過幅 l8 を持つ(正方セルの既定で 0.414Δ)。まっすぐな壁(格子の軸に平行)を
!   またぐ辺は、1 セルあたり軸の辺 1 本と斜めの辺 2 本で、斜めの辺が壁に沿って受け持つ長さは ldy·dy(0.293Δ)なのに、
!   通過幅 0.414Δ をそのまま使うと合計が 1.243Δ になり、越流の式の流量が壁の長さあたり 1.24 倍になる。
!   辺ごとの重み w = 受け持つ壁の長さ / 通過幅 を、越流の式が決めた流速・流量に掛ける。
!
!   - 斜めの辺(2 × 2 のセルの対角): 2 × 2 のセルの水・陸が
!       列でそろう(壁は y 方向に走る): ldy·dy / l8(1)
!       行でそろう(壁は x 方向に走る): ldx·dx / l8(1)
!       どちらでもない(壁の角)       : 2 つの平均
!     正方セルではどれも 1/√2。まっすぐな壁では、壁に直角な単位ベクトルの、辺の向きの成分に等しい
!     (壁を直角に越える流れの、斜めの辺の成分)
!   - 角でつながる川(2 × 2 のセルの対角 2 つが川、もう 2 つが陸)に壁があるとき: 陸どうしの斜めの辺が川をまたいで
!     両岸をつないでいる。川がつながっているのだから陸は切れていると見なして、この辺を閉じ(frw = 0)、
!     この角で消えた「陸—川の斜めの辺」の分(左右の岸に 1 本ずつ)を、角に接する軸の辺 4 本に等分して足す
!     (1 本あたり (ldx·dx + ldy·dy)/4)。海岸堤防では海側のセルを川と同じに数える
!   - 壁が計算領域の端(領域の外・無効のセル)で終わる軸の辺: 端の先に斜めの辺がないので、端の分(ldy·dy か ldx·dx)を
!     その辺に足す(壁でない辺では、開口の動的な振り替え fwd が同じ量を足している)
!   - 側方 Neumann(型 3)の辺を横切る壁: 辺の外は鏡像なので、壁は辺に直角に外へ続き、辺の境界の斜めの面
!     (bc_neumann_link。put_neumann_face が壁の式で解く)が端の分を受け持つ。軸の辺には足さない(wall_end。§220)
!   - p_diagratio = 0(4 近傍)では斜めの辺に幅がないので、重みは 1 のまま、閉じる辺もない(軸の辺の合計は階段の長さ)
!
!   この重みで、まっすぐな壁を越える幅の合計は、壁の長さの cosθ + 0.414 sinθ 倍(θ は壁と格子の軸の角度 0〜45°。
!   0°・45° で 1、最大 1.082)になる。向きによらず 1 にする配分は、通過幅を使うかぎり作れない。
!
!   wws は、セルに接する壁の辺の mn2dh × w の合計(全部の壁の辺が同じ単位幅流量で流れたときの、水位の変化の係数)。
!   1 ステップで水位差を追い越さない上限(wall_cap)の分母。水位を与える海のセル(sw)は流量で水位が変わらないので 0
!
!   MPI: 行 jsh..jeh のセルだけから、各ランクが冗長に作る。正しい値になるのは、2 × 2 のセルと 8 近傍がこの範囲に
!   収まる行で、読み手(js-1..je+1 のセルに接する辺)をすべて含む。壁の判定は bank_init と同じく初期の地盤 g%z。
!   河床が動いて後から壁になった辺のために、天端を持つセルの辺には、壁でなくても重みを入れておく
!----------------------------------------------------------------------
module subroutine wall_length_init(g)
  type(t_geoinfo), intent(in) :: g
  integer :: i, j, k, in, jn, ie, je, jlo, jhi, ilo, ihi, kc
  integer :: nc(1)                          ! 閉じた辺の数(全域)
  integer, allocatable :: ic(:,:)           ! 角 (i+1/2, j+1/2): 閉じる斜めの辺の成分 1・3(なければ 0)
  logical :: ok, bnd

  jlo = max(dcp%jsh, 1)
  jhi = min(dcp%jeh, g%ny)
  ilo = max(dcp%ish, 1)
  ihi = min(dcp%ieh, g%nx)
  allocate(chn%wlw(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 1.0)
  allocate(chn%wws(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)

  ! --- 閉じる斜めの辺 ---
  allocate(ic(dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0)
  nc(1) = 0
  if (geo%l8(1) > 0.0) then
    do j = jlo, jhi - 1
      do i = ilo, ihi - 1
        kc = closed_corner(g, i, j)
        if (kc == 0) cycle
        ic(i,j) = kc
        if (j >= dcp%js .and. j <= dcp%je) nc(1) = nc(1) + 1
      end do
    end do
  end if
  call par_allreduce_sumi(nc)
  chn%have_wclose = nc(1) > 0
  if (chn%have_wclose) then
    if (.not. chn%have_frw) then            ! 開口補正も河道幅もない計算(f_bank_opening = 0・海岸堤防だけ)
      allocate(chn%frw(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 1.0)
      chn%have_frw = .true.
    end if
    do j = jlo, jhi - 1
      do i = ilo, ihi - 1
        if (ic(i,j) > 0) chn%frw(ic(i,j),i,j) = 0.0
      end do
    end do
  end if

  ! --- 辺の重み ---
  do j = jlo, jhi
    do i = ilo, ihi
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        if (in < ilo .or. in > ihi .or. jn < jlo) cycle
        if (static_wall(g, i, j, in, jn) == 0) cycle
        ie = i + die(k)
        je = j + dje(k)
        select case (k)
          case (4)
            chn%wlw(k,ie,je) = axis_wall_weight(g, k, ie, je, min(ic(ie,je-1), 1) + min(ic(ie,je), 1))
          case (2)
            chn%wlw(k,ie,je) = axis_wall_weight(g, k, ie, je, min(ic(ie-1,je), 1) + min(ic(ie,je), 1))
          case default
            if (geo%skip8(k)) cycle
            chn%wlw(k,ie,je) = diag_wall_weight(wall_water(g, ie, je), wall_water(g, ie+1, je), &
                                                wall_water(g, ie, je+1), wall_water(g, ie+1, je+1), g%dx, g%dy)
        end select
      end do
      ! 側方 Neumann の辺の斜めの面(§220)
      do k = 1, 8
        call wall_neighbor(g, i, j, k, ilo, ihi, jlo, jhi, ok, bnd, in, jn)
        if (.not. (ok .and. bnd)) cycle
        if (static_wall(g, i, j, in, jn) > 0) chn%wlw(ke(k), i+die(k), j+dje(k)) = edge_wall_weight(g, j, jn)
      end do
    end do
  end do

  ! --- セルに接する壁の辺の合計 ---
  do j = jlo, jhi
    do i = ilo, ihi
      if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
      do k = 1, 8
        call wall_neighbor(g, i, j, k, ilo, ihi, jlo, jhi, ok, bnd, in, jn)
        if (.not. ok) cycle
        if (static_wall(g, i, j, in, jn) < 2) cycle
        chn%wws(i,j) = chn%wws(i,j) + geo%mn2dh(k) * chn%wlw(ke(k), i+die(k), j+dje(k))
      end do
    end do
  end do

  call par_info("swflow_enc: overflow of levees and seawalls per length of the wall (f_wall_length = 1); " // &
                itoa(nc(1)) // " diagonal land link(s) across walled channels closed")
end subroutine


!----------------------------------------------------------------------
! セル (i,j) の向き k の辺で、仮想壁面をはさんで向き合う相手のセル (in,jn)(ok = 相手がいる)
!   領域の中ならそのセル。側方 Neumann の辺の境界の面(bnd = .true.)なら、壁が辺を横切る所の斜めの面の、鏡像の
!   セル(bc_neumann_link。§220)。ilo..ihi, jlo..jhi は読んでよいセルの範囲(確保範囲と領域の重なり)
!----------------------------------------------------------------------
subroutine wall_neighbor(g, i, j, k, ilo, ihi, jlo, jhi, ok, bnd, in, jn)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j, k, ilo, ihi, jlo, jhi
  logical, intent(out) :: ok, bnd
  integer, intent(out) :: in, jn
  integer :: im, jm
  in = i + din(k)
  jn = j + djn(k)
  bnd = in < 1 .or. in > g%nx .or. jn < 1 .or. jn > g%ny
  if (bnd) then
    call bc_neumann_link(g, i, j, in, jn, ok, im, jm)
    in = im
    jn = jm
    if (.not. ok) return
  end if
  ok = in >= ilo .and. in <= ihi .and. jn >= jlo .and. jn <= jhi
end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の辺を横切る壁の、境界の斜めの面が受け持つ壁の長さ / 通過幅(§220)
!   j・jm: 面の自セルと鏡像のセルの行。辺の外は鏡像なので、壁は辺に直角に走る: 南北の辺(鏡像が同じ行)では y 方向、
!   東西の辺では x 方向(2 × 2 のセルが列・行でそろう。diag_wall_weight の場合分けと同じ値)
!----------------------------------------------------------------------
function edge_wall_weight(g, j, jm) result(w)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: j, jm
  real :: w
  if (jm == j) then
    w = geo%ldy * g%dy / geo%l8(1)
  else
    w = geo%ldx * g%dx / geo%l8(1)
  end if
end function


!----------------------------------------------------------------------
! 2 × 2 のセル (i,j)・(i+1,j)・(i,j+1)・(i+1,j+1) の角で閉じる斜めの辺の成分(1・3)。なければ 0
!   対角 2 つが水(川・海側)、もう 2 つが陸で、角に接する軸の辺 4 本のどれかが壁のとき、陸どうしの辺を閉じる
!----------------------------------------------------------------------
function closed_corner(g, i, j) result(kc)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  integer :: kc
  integer :: la, lb, lc, ld
  kc = 0
  if (min(g%x(i,j), g%x(i+1,j), g%x(i,j+1), g%x(i+1,j+1)) <= 0) return
  la = wall_water(g, i, j)
  lb = wall_water(g, i+1, j)
  lc = wall_water(g, i, j+1)
  ld = wall_water(g, i+1, j+1)
  if (la /= ld .or. lb /= lc .or. la == lb) return
  if (max(static_wall(g, i, j, i+1, j), static_wall(g, i, j, i, j+1), &
          static_wall(g, i+1, j, i+1, j+1), static_wall(g, i, j+1, i+1, j+1)) < 2) return
  kc = 1                          ! (i,j)-(i+1,j+1) が陸どうし
  if (la > 0) kc = 3              ! (i,j+1)-(i+1,j) が陸どうし
end function


!----------------------------------------------------------------------
! 仮想壁面の水の側のセルか(1: 川・海、0: 陸・無効のセル)
!----------------------------------------------------------------------
function wall_water(g, i, j) result(n)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  integer :: n
  n = 0
  if (g%x(i,j) <= 0) return
  if (g%rw(i,j) > 0 .or. g%sw(i,j) > 0) n = 1
  if (chn%have_swall) then
    if (g%ssw(i,j) > 0) n = 1
  end if
end function


!----------------------------------------------------------------------
! 2 セルの間の仮想壁面(河道の堤防・海岸堤防)の、初期の地盤での判定
!   0: 天端が与えられていない、1: 天端はあるが両側の地盤より高くない(壁でない)、2: 壁
!   bank_edge(時刻の地盤)・swall_edge と同じセルの組。水田の畦畔は含まない
!----------------------------------------------------------------------
function static_wall(g, ia, ja, ib, jb) result(n)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ia, ja, ib, jb
  integer :: n
  n = 0
  if (g%x(ia,ja) <= 0 .or. g%x(ib,jb) <= 0) return
  if (chn%have_swall) then
    if (swall_edge(g, ia, ja, ib, jb)) then
      n = 2
      return
    end if
  end if
  if (.not. chn%have_bank) return
  if (g%sw(ia,ja) > 0 .or. g%sw(ib,jb) > 0) return
  if (g%rw(ia,ja) > 0 .and. g%rw(ib,jb) <= 0) then
    if (g%zbank(ia,ja) <= zbank_min) return
    n = 1
    if (is_wall(g%zbank(ia,ja), g%z(ia,ja), g%z(ib,jb))) n = 2
  else if (g%rw(ib,jb) > 0 .and. g%rw(ia,ja) <= 0) then
    if (g%zbank(ib,jb) <= zbank_min) return
    n = 1
    if (is_wall(g%zbank(ib,jb), g%z(ib,jb), g%z(ia,ja))) n = 2
  end if
end function


!----------------------------------------------------------------------
! 軸の辺(成分 4: (ie,je)-(ie+1,je)、成分 2: (ie,je)-(ie,je+1))が受け持つ壁の長さ / 通過幅
!   nc: 辺の両端の角のうち、斜めの辺を閉じた(水田では重みを 0 にした)角の数
!----------------------------------------------------------------------
function axis_wall_weight(g, k, ie, je, nc) result(w)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: k, ie, je, nc
  real :: w
  w = geo%l8(k) + nc * (geo%ldy * g%dy + geo%ldx * g%dx) / 4
  if (k == 4) then
    if (wall_end(g, ie, je, ie+1, je, 0, -1)) w = w + geo%ldy * g%dy
    if (wall_end(g, ie, je, ie+1, je, 0, 1)) w = w + geo%ldy * g%dy
  else
    if (wall_end(g, ie, je, ie, je+1, -1, 0)) w = w + geo%ldx * g%dx
    if (wall_end(g, ie, je, ie, je+1, 1, 0)) w = w + geo%ldx * g%dx
  end if
  w = w / geo%l8(k)
end function


! 軸の辺 (ia,ja)-(ib,jb) の壁が、(di,dj) の側で終わるか: 先の 2 セルがどちらも領域の外か無効で、壁を受け持つ斜めの辺が
! 先にない。側方 Neumann の辺の外は、鏡像への斜めの面が壁を受け持つので終わらない(§220)
function wall_end(g, ia, ja, ib, jb, di, dj) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ia, ja, ib, jb, di, dj
  logical :: res, ok
  integer :: im, jm
  res = off_cell(g, ia+di, ja+dj) .and. off_cell(g, ib+di, jb+dj)
  if (.not. res) return
  call bc_neumann_link(g, ia, ja, ib+di, jb+dj, ok, im, jm)
  if (ok) res = .false.
end function


! 計算領域の外か、無効のセルか
function off_cell(g, i, j) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  logical :: res
  res = .true.
  if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) return
  res = g%x(i,j) <= 0
end function


!----------------------------------------------------------------------
! 斜めの辺が受け持つ壁の長さ / 通過幅。2 × 2 のセルの札(水・陸、または区画の番号)が壁の向きを決める
!   la: (i,j)、lb: (i+1,j)、lc: (i,j+1)、ld: (i+1,j+1)。斜めの辺に幅があるときだけ呼ぶ
!----------------------------------------------------------------------
function diag_wall_weight(la, lb, lc, ld, dx, dy) result(w)
  integer, intent(in) :: la, lb, lc, ld
  real, intent(in) :: dx, dy
  real :: w
  if (la == lb .and. lc == ld) then             ! 行でそろう(壁は x 方向に走る)
    w = geo%ldx * dx / geo%l8(1)
  else if (la == lc .and. lb == ld) then        ! 列でそろう(壁は y 方向に走る)
    w = geo%ldy * dy / geo%l8(1)
  else
    w = (geo%ldx * dx + geo%ldy * dy) / 2 / geo%l8(1)
  end if
end function


!----------------------------------------------------------------------
! 越流の式の流速・流量に、辺が受け持つ壁の長さの重みを掛ける(f_wall_length = 1。k は辺の向き(内部の辺は 1〜4、
! 側方 Neumann の辺の境界の面は 1〜8)、(ie,je) は辺のスロット)
!   流量: 重みを掛ける。連続式が後で掛ける動的な振り替えの係数 fwd は割っておく(重みが 1 を超える軸の辺で 1 と違う。
!     fwd_wall)
!   流速: 式の流速は壁に直角なので、辺の向きの成分にする。まっすぐな壁の斜めの辺では成分が重みに等しい
!     (正方セルで 1/√2)。これで、壁の両側のセルの流速が、斜めの辺のない 4 近傍の計算と合う(掛けないと
!     1.1〜1.2 倍になる。§203)。壁の端と閉じた角に接する軸の辺の重みは 1 を超えるが、辺の流速は式の流速を超えない。
!     超える分は fwd が持ち、セルの平均の流速を求めるときに掛かる(§211。fwd のない f_opening_dynamic = 0 では掛からない)
!----------------------------------------------------------------------
subroutine wall_weight(k, ie, je, uve1, mne1)
  integer, intent(in) :: k, ie, je
  real, intent(inout) :: uve1, mne1
  real :: w
  w = chn%wlw(ke(k),ie,je)
  uve1 = uve1 * min(w, 1.0)
  if (chn%have_fwd) w = w / chn%fwd(ke(k),ie,je)
  mne1 = mne1 * w
end subroutine


!----------------------------------------------------------------------
! 越流の式の流量が、1 ステップで両側の水位差を追い越さない上限(f_wall_length = 1。§68.29 (C') の改定。§203)
!   堰公式は慣性のない代数則で、天端が水面より十分下(深い湛水)では、1 ステップで移る水量が水位差を追い越して
!   2Δt 振動になる。両側のセルの壁の辺がすべてこの単位幅流量で流れたとき、水位差がちょうどなくなる流量を上限にする:
!     q ≤ |Δws| / (Σ_1(mn2dh·w)/af_1 + Σ_2(mn2dh·w)/af_2)
!   水位の応答は実効平面積率 af(gv·wfrac·σ 比)で換算する。水位を与える海のセル(sw)は流量で変わらない。上限が
!   効くのは追い越し域だけで、天端近くの本来の堰流れでは恒等。w は呼び出しの辺の重み(初期化の後に壁になった辺は
!   合計に入っていないので、少なくとも自分の分は数える)。重みを掛ける前の流量に掛ける
!----------------------------------------------------------------------
subroutine wall_cap(g, s, k, w, ia, ja, ib, jb, dws, uve1, mne1)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: k                  ! 近傍方向(mn2dh の添字)
  real, intent(in) :: w                     ! この辺の重み
  integer, intent(in) :: ia, ja, ib, jb     ! 辺の両側のセル
  real, intent(in) :: dws                   ! 両側の水位の差
  real, intent(inout) :: uve1, mne1
  real :: own, a, qcap, cor
  own = geo%mn2dh(k) * w
  a = 0.0
  if (g%sw(ia,ja) <= 0) a = a + max(chn%wws(ia,ja), own) / s%af(ia,ja)
  if (g%sw(ib,jb) <= 0) a = a + max(chn%wws(ib,jb), own) / s%af(ib,jb)
  if (abs(mne1) * a > abs(dws)) then
    qcap = abs(dws) / a
    cor = qcap / abs(mne1)
    mne1 = mne1 * cor
    uve1 = uve1 * cor
  end if
end subroutine


!----------------------------------------------------------------------
! 堤防(仮想壁面)エッジの処理(developer.md §17)
!   河道セル(rw>0)と堤内地セル(rw=0 の陸)の間の全エッジ(対角含む)に
!   セル天端標高 g%zbank(河道セル持ち)の仮想壁を立て、f_bank_mode に
!   応じて計算済みの uve1, mne1 を上書きする。天端は絶対標高
!   (静的。geomorph による z の変化には追従しない)。
!   海(sw)が絡むエッジは rivermouth_drop の管轄なので対象外。
!   calc_kth_momentum から対象エッジ判定込みで毎エッジ呼ばれる
!----------------------------------------------------------------------
module subroutine seawall_wall(p, g, s, i, j, k, in, jn, uve1, mne1)
  ! 海岸堤防(仮想壁面の海岸応用。§17.1・handoff 1o 改訂設計)。
  ! 「天端を持つ陸側セル」と「海側セル(ssw = fn_seaside ∪ sw)」の間の
  ! 全エッジ(対角含む)に仮想壁を立てる。天端は陸側(保護側)セルの
  ! g%zswall。sw を使わない津波ケース(境界入射の伝搬計算)でも
  ! fn_seaside の向き付けで機能し、海側水位には伝搬してきた波の動的
  ! 水位がそのまま効く。河道セルには setup が天端を置かないため河口は
  ! 開口。水理モード f_swall_mode は f_bank_mode と同義(0:越流のみ,
  ! 1:フラップ=陸閘・水門相当(陸→海の排水のみ通し海→陸は天端まで
  ! 遮断), 2:強制排水=排水機場相当)。越流は本間公式(bank_weir_flux
  ! を共用)。f_wall_length = 1 では、式の流量に、1 ステップで水位差を
  ! 追い越さない上限と、辺が受け持つ壁の長さの重みを掛ける(§203。
  ! 0 では河道の堤防にある上限もない)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j     ! 中心セルのインデックス
  integer, intent(in) :: k        ! 近傍方向(mn2dh の添字。境界の面では 1〜8。§220)
  integer, intent(in) :: in, jn   ! 近傍セルのインデックス
  real, intent(inout) :: uve1, mne1  ! エッジの流速・流量(中心→近傍が正)
  integer :: ic, jc               ! 海側セルのインデックス
  integer :: il, jl               ! 陸側セルのインデックス
  integer :: ie, je               ! エッジのスロット
  integer :: nf                   ! 流量を決めた式(0: なし(閉じた壁・逆止弁を通る流れ)、1: 越流、2: 強制排水)
  real :: sgn                     ! 陸→海向きの符号(中心→近傍が正)
  real :: zc                      ! 天端標高
  real :: wsr, wsl                ! 海側・陸側の水位
  real :: h, u

  ! 対象エッジの判定(片側が海側マスク・他側が陸。swall_edge と同一に保つこと)
  if (g%ssw(i,j) > 0 .and. g%ssw(in,jn) <= 0) then
    ic = i;  jc = j;  il = in; jl = jn
    sgn = -1.0
  else if (g%ssw(in,jn) > 0 .and. g%ssw(i,j) <= 0) then
    ic = in; jc = jn; il = i;  jl = j
    sgn = 1.0
  else
    return
  end if
  zc = g%zswall(il,jl)
  if (zc <= zbank_min) return     ! この陸側セルは堤防なし(通常計算のまま)

  wsr = s%z(ic,jc) + max(s%h(ic,jc), 0.0)
  wsl = s%z(il,jl) + max(s%h(il,jl), 0.0)

  nf = 0
  select case (chn%f_swall_mode)
  case (e_bank_pump)
    ! 強制排水(排水機場): 天端以下では海側水位によらず陸側の全水深で
    ! 段落ち排水。どちらかの水位が天端を超えたら双方向の堰越流に切替
    if (max(wsr, wsl) > zc) then
      call bank_weir_flux(p%gg, wsr, wsl, zc, sgn, uve1, mne1)
      nf = 1
    else
      h = max(s%h(il,jl), 0.0)
      u = ((2. / 3.)**(3. / 2)) * sqrt(p%gg * h)
      uve1 = sgn * u
      mne1 = sgn * u * h
      nf = 2
    end if
  case (e_bank_oneway)
    ! フラップ(陸閘・水門): 陸側水位が高い間は壁なしの通常計算のまま
    ! 通す(海→陸成分は 0 にクリップ)。海側水位が高いときは天端まで
    ! 不透過、天端を超えたら海→陸の堰越流
    if (wsl >= wsr) then
      if (sgn * uve1 < 0) then
        uve1 = 0
        mne1 = 0
      end if
    else if (wsr > zc) then
      call bank_weir_flux(p%gg, wsr, wsl, zc, sgn, uve1, mne1)
      nf = 1
    else
      uve1 = 0
      mne1 = 0
    end if
  case default    ! e_bank_weir
    ! 越流のみ(単純堤防): 双方向とも天端までは不透過、超えたら堰越流
    if (max(wsr, wsl) > zc) then
      call bank_weir_flux(p%gg, wsr, wsl, zc, sgn, uve1, mne1)
      nf = 1
    else
      uve1 = 0
      mne1 = 0
    end if
  end select

  ! 式が決めた流量の上限と、辺が受け持つ壁の長さ(§203)
  if (opt%f_wall_length > 0 .and. nf > 0) then
    ie = i + die(k)
    je = j + dje(k)
    if (nf == 1) call wall_cap(g, s, k, chn%wlw(ke(k),ie,je), ic, jc, il, jl, wsr - wsl, uve1, mne1)
    call wall_weight(k, ie, je, uve1, mne1)
  end if
end subroutine


!----------------------------------------------------------------------
! エッジ (i,j)-(in,jn) が堤防壁エッジか(bank_wall が流速・流量を上書き
! するエッジ。bank_wall の対象判定と同一に保つこと)
!----------------------------------------------------------------------
pure module function bank_edge(g, s, i, j, in, jn) result(res)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, in, jn
  logical :: res
  res = .false.
  if (g%sw(i,j) > 0 .or. g%sw(in,jn) > 0) return
  if (g%rw(i,j) > 0 .and. g%rw(in,jn) <= 0) then
    res = is_wall(g%zbank(i,j), s%z(i,j), s%z(in,jn))
  else if (g%rw(in,jn) > 0 .and. g%rw(i,j) <= 0) then
    res = is_wall(g%zbank(in,jn), s%z(in,jn), s%z(i,j))
  end if
end function


!----------------------------------------------------------------------
! エッジ (i,j)-(in,jn) が海岸堤防の壁エッジか(seawall_wall が流速・流量を上書きする
! エッジ = 海側マスクのセルと、天端を持つ陸側セルの間。seawall_wall の対象判定と
! 同一に保つこと)。移流項の近傍の判定(vwall_between)と、開口の動的な振り替えの
! 塞がり率(sblk)が使う(§134.9)。非静水圧補正の NH エッジからも外す(§186.1)
!----------------------------------------------------------------------
pure module function swall_edge(g, i, j, in, jn) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j, in, jn
  logical :: res
  res = .false.
  if (g%ssw(i,j) > 0 .and. g%ssw(in,jn) <= 0) then
    res = g%zswall(in,jn) > zbank_min
  else if (g%ssw(in,jn) > 0 .and. g%ssw(i,j) <= 0) then
    res = g%zswall(i,j) > zbank_min
  end if
end function


!----------------------------------------------------------------------
! エッジ (i,j)-(in,jn)(k は中心から近傍への向き 1〜8)に立つ仮想壁面の天端の標高(漂流物が越えられるかの判定
! drift_pass が使う。§267)
!   壁の種類は mixing_wall と同じ: 河道の堤防(破堤サイトは実効天端。半分だけ下がったエッジは低いほう)、海岸堤防、
!   水田の畦畔と落水口、壁のある川を角でまたぐ陸どうしの閉じた斜めの辺(水も通らないので huge)。壁がなければ zbank_none
!----------------------------------------------------------------------
module function vwall_top(g, s, i, j, k, in, jn) result(zt)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, k, in, jn
  real :: zt
  real :: z1, z2
  zt = zbank_none
  if (chn%have_swall) then
    if (swall_edge(g, i, j, in, jn)) then
      if (g%ssw(i,j) > 0) then
        zt = g%zswall(in,jn)
      else
        zt = g%zswall(i,j)
      end if
    end if
  end if
  if (chn%have_wclose) then
    if (wall_closed(i, j, in, jn)) zt = huge(zt)
  end if
  if (chn%have_bank) then
    if (bank_edge(g, s, i, j, in, jn)) then
      if (g%rw(i,j) > 0) then
        z1 = g%zbank(i,j)
        z2 = z1
        if (chn%have_breach) call breach_crests(i, j, in, jn, z1, z2)
      else
        z1 = g%zbank(in,jn)
        z2 = z1
        if (chn%have_breach) call breach_crests(in, jn, i, j, z1, z2)
      end if
      zt = max(zt, min(z1, z2))
    end if
  end if
  if (chn%have_pwall) then
    if (pwall_kind(g, i, j, k, in, jn, z1) > 0) zt = max(zt, z1)
  end if
end function


!----------------------------------------------------------------------
! エッジ (ic,jc)-(il,jl) が破堤サイトなら実効天端を返す(それ以外は zc)。
! bank_wall と、移流項の近傍の仮想壁面の判定(m_swflow_enc_adv。§134)が使う
!----------------------------------------------------------------------
pure module function breach_crest(ic, jc, il, jl, zc) result(z)
  integer, intent(in) :: ic, jc, il, jl
  real, intent(in) :: zc
  real :: z
  integer :: n, isite, jr
  z = zc
  if (jc < lbound(chn%ibr0,1) .or. jc > ubound(chn%ibr0,1)) return
  do n = chn%ibr0(jc), chn%ibr1(jc)         ! この行のサイトだけ照合
    isite = chn%ibrs(n)
    if (chn%br(isite)%ic == ic .and. chn%br(isite)%il == il .and. chn%br(isite)%jl == jl) then
      z = chn%br(isite)%zeff
      if (chn%br_diag == 0) return
      exit
    end if
  end do
  if (chn%br_diag == 0) return

  ! 斜めエッジの連動(f_br_diag = 1。§18): 斜めエッジ (ic,jc)-(il,jl) は、
  ! 河道セルが同じで堤内地セルが (il,jl) の 4 近傍にあるサイト(同じ行)、
  ! または堤内地セルが同じで河道セルが (ic,jc) の 4 近傍にあるサイト
  ! (行 jc−1..jc+1)の実効天端のうち最小値まで下がる。法線サイトの
  ! 両側の斜め(破堤口の両端の外側へ向かう斜めを含む)が対象で、明示した
  ! 斜めサイトからは派生しない(その斜めに 4 近傍で接する斜めエッジはない)。
  ! 参照する行は jc±1 まで = 帯+ハロ 2 の内側(bank_wall は js−1..je+1 の
  ! セルのエッジまでしか触れない)。サイトの zeff は両セルを jsh..jeh に
  ! 持つランクが評価済み(同じ理由で十分)
  if (abs(ic - il) /= 1 .or. abs(jc - jl) /= 1) return
  do jr = max(jc - 1, lbound(chn%ibr0,1)), min(jc + 1, ubound(chn%ibr0,1))
    do n = chn%ibr0(jr), chn%ibr1(jr)
      isite = chn%ibrs(n)
      if (chn%br(isite)%ic == ic .and. chn%br(isite)%jc == jc) then
        if (abs(chn%br(isite)%il - il) + abs(chn%br(isite)%jl - jl) == 1) z = min(z, chn%br(isite)%zeff)
      else if (chn%br(isite)%il == il .and. chn%br(isite)%jl == jl) then
        if (abs(chn%br(isite)%ic - ic) + abs(chn%br(isite)%jc - jc) == 1) z = min(z, chn%br(isite)%zeff)
      end if
    end do
  end do
end function


!----------------------------------------------------------------------
! 堤防の壁のエッジ (ic,jc)-(il,jl) を、壁に沿う 2 つの半分に分けた、破堤後の天端(f_wall_length = 1。§203)
!   斜めのエッジは、2 × 2 のセルを通る壁の、となり合う 2 つの面の半分ずつを受け持つ。半分 1 は横のセル (il,jc) に
!   接する面((il,jc) が陸なら (ic,jc)-(il,jc)、川なら (il,jc)-(il,jl))、半分 2 は横のセル (ic,jl) に接する面。
!   破堤サイト(軸のエッジ)は、自分の面の側の半分だけを下げる。破堤口の端の斜めのエッジは、半分が破堤口、半分が
!   残った堤防になる。斜めのエッジを直に指定したサイトと、軸のエッジのサイトは、エッジの全部を下げる。
!   f_br_diag = 0 では、指定したエッジだけが下がる
!   照合する行は breach_crest と同じ(河道セルの行 jc−1..jc+1)
!----------------------------------------------------------------------
pure subroutine breach_crest_halves(ic, jc, il, jl, z1, z2)
  integer, intent(in) :: ic, jc, il, jl
  real, intent(inout) :: z1, z2             ! 半分 1・2 の天端(入り: 堤防の天端、出: 破堤後の天端)
  integer :: n, isite, jr
  if (jc < lbound(chn%ibr0,1) .or. jc > ubound(chn%ibr0,1)) return
  do n = chn%ibr0(jc), chn%ibr1(jc)         ! この行のサイトだけ照合
    isite = chn%ibrs(n)
    if (chn%br(isite)%ic == ic .and. chn%br(isite)%il == il .and. chn%br(isite)%jl == jl) then
      z1 = chn%br(isite)%zeff
      z2 = z1
      exit
    end if
  end do
  if (chn%br_diag == 0) return
  if (abs(ic - il) /= 1 .or. abs(jc - jl) /= 1) return
  do jr = max(jc - 1, lbound(chn%ibr0,1)), min(jc + 1, ubound(chn%ibr0,1))
    do n = chn%ibr0(jr), chn%ibr1(jr)
      isite = chn%ibrs(n)
      if (chn%br(isite)%ic == ic .and. chn%br(isite)%jc == jc) then
        ! 同じ河道セルの軸の面: (ic,jc)-(il,jc) は半分 1、(ic,jc)-(ic,jl) は半分 2
        if (chn%br(isite)%il == il .and. chn%br(isite)%jl == jc) z1 = min(z1, chn%br(isite)%zeff)
        if (chn%br(isite)%il == ic .and. chn%br(isite)%jl == jl) z2 = min(z2, chn%br(isite)%zeff)
      else if (chn%br(isite)%il == il .and. chn%br(isite)%jl == jl) then
        ! 同じ堤内地セルの軸の面: (il,jc)-(il,jl) は半分 1、(ic,jl)-(il,jl) は半分 2
        if (chn%br(isite)%ic == il .and. chn%br(isite)%jc == jc) z1 = min(z1, chn%br(isite)%zeff)
        if (chn%br(isite)%ic == ic .and. chn%br(isite)%jc == jl) z2 = min(z2, chn%br(isite)%zeff)
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 破堤サイトを照合した後の、エッジの 2 つの半分の天端(入り: 堤防の天端)。f_wall_length = 0 では半分に分けない
!----------------------------------------------------------------------
pure subroutine breach_crests(ic, jc, il, jl, z1, z2)
  integer, intent(in) :: ic, jc, il, jl
  real, intent(inout) :: z1, z2
  if (opt%f_wall_length > 0) then
    call breach_crest_halves(ic, jc, il, jl, z1, z2)
  else
    z1 = breach_crest(ic, jc, il, jl, z1)
    z2 = z1
  end if
end subroutine


!----------------------------------------------------------------------
! 河道と堤内地の間のエッジ (i,j)-(in,jn) のうち、全壊した破堤口として開いている割合(0・1/2・1。f_br_flow = 1。§226)
!   河床に沿って動く土砂(m_geomorph の掃流砂など)が、開いた分だけエッジを通るためと、破堤口の辺の駆動力の下限
!   (calc_kth_flux)に使う。土砂は、河道と堤内地の境を、堤防の天端が与えられていない所でも通らない(§17)ので、
!   破堤で天端が下がったエッジだけを数える。河道と堤内地の間でないエッジでは 0。
!   開いたかどうかは bank_wall と同じ判定(下がった天端が、両側のその時刻の地盤の高い方以下)。
!   bnd は、側方 Neumann の辺の境界の斜めの面((in,jn) は、辺に沿って隣のセルの鏡像)。軸の辺のサイトの続きとして開き、
!   斜めのエッジを連動させない設定(f_br_diag = 0)では開かない(bank_wall と同じ。§220)
!----------------------------------------------------------------------
pure module function breach_share(g, s, i, j, in, jn, bnd) result(w)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, in, jn
  logical, intent(in), optional :: bnd
  real :: w
  real :: zb, zg, z1, z2
  w = 0.0
  if (.not. chn%have_breach .or. chn%br_flow <= 0) return
  if (present(bnd)) then
    if (bnd .and. chn%br_diag == 0) return
  end if
  if ((g%rw(i,j) > 0) .eqv. (g%rw(in,jn) > 0)) return
  if (g%rw(i,j) > 0) then
    zb = g%zbank(i,j)
    z1 = zb
    z2 = zb
    call breach_crests(i, j, in, jn, z1, z2)
  else
    zb = g%zbank(in,jn)
    z1 = zb
    z2 = zb
    call breach_crests(in, jn, i, j, z1, z2)
  end if
  zg = max(s%z(i,j), s%z(in,jn))
  if (z1 < zb .and. z1 <= zg) w = w + 0.5
  if (z2 < zb .and. z2 <= zg) w = w + 0.5
end function


!----------------------------------------------------------------------
! セルごとの堤防壁エッジ本数 nwall(帯+ハロ)。bank_wall が参照するのは
! 自帯セルとその近傍(js-1..je+1)で、その 8 近傍は jsh..jeh に収まる
! (ハロ 2)。壁判定は静的(g%z)。§68.29 (C')。f_wall_length = 0 だけが使う
!----------------------------------------------------------------------
module subroutine bank_init(g)
  type(t_geoinfo), intent(in) :: g
  integer :: i, j, k, in, jn, jlo, jhi
  logical :: ok, bnd
  if (allocated(chn%nwall)) deallocate(chn%nwall)
  allocate(chn%nwall(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)
  jlo = max(dcp%jsh, 1)
  jhi = min(dcp%jeh, g%ny)
  do j = jlo, jhi
    do i = dcp%ish, dcp%ieh
      if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
      do k = 1, 8
        call wall_neighbor(g, i, j, k, 1, g%nx, jlo, jhi, ok, bnd, in, jn)   ! 側方 Neumann の辺の面を含む(§220)
        if (.not. ok) cycle
        if (g%x(in,jn) <= 0 .or. g%sw(in,jn) > 0) cycle
        if (g%rw(i,j) > 0 .and. g%rw(in,jn) <= 0) then
          if (is_wall(g%zbank(i,j), g%z(i,j), g%z(in,jn))) chn%nwall(i,j) = chn%nwall(i,j) + 1
        else if (g%rw(in,jn) > 0 .and. g%rw(i,j) <= 0) then
          if (is_wall(g%zbank(in,jn), g%z(in,jn), g%z(i,j))) chn%nwall(i,j) = chn%nwall(i,j) + 1
        end if
      end do
    end do
  end do
end subroutine

module subroutine bank_wall(p, g, s, i, j, k, in, jn, uve1, mne1)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j     ! 中心セルのインデックス
  integer, intent(in) :: k        ! 近傍方向(mn2dh の添字)
  integer, intent(in) :: in, jn   ! 近傍セルのインデックス
  real, intent(inout) :: uve1, mne1  ! エッジの流速・流量(中心→近傍が正)
  integer :: ic, jc               ! 河道側セルのインデックス
  integer :: il, jl               ! 堤内地側セルのインデックス
  integer :: ie, je               ! エッジのスロット
  real :: sgn                     ! 堤内地→河道向きの符号(中心→近傍が正)
  real :: z1, z2                  ! エッジの 2 つの半分の天端標高(破堤口の端の斜めのエッジだけ違う。§203)
  real :: zc                      ! 天端標高(2 つの半分の低い方)
  real :: zp                      ! 水田の区画の畦畔の天端標高
  real :: wsr, wsl                ! 河道側・堤内地側の水位
  real :: h, u
  logical :: brk                  ! 破堤のサイトを照合するか

  ! 対象エッジの判定
  if (g%sw(i,j) > 0 .or. g%sw(in,jn) > 0) return
  if (g%rw(i,j) > 0 .and. g%rw(in,jn) <= 0) then
    ic = i;  jc = j;  il = in; jl = jn
    sgn = -1.0
  else if (g%rw(in,jn) > 0 .and. g%rw(i,j) <= 0) then
    ic = in; jc = jn; il = i;  jl = j
    sgn = 1.0
  else
    return
  end if
  z1 = g%zbank(ic,jc)
  ! 天端が両側地盤より高いエッジだけが壁(§68.29 (B)。天端なし、または
  ! 天端が河床・堤内地地盤以下のエッジは通常計算のまま = 地盤が段差)
  if (.not. is_wall(z1, s%z(ic,jc), s%z(il,jl))) return
  ie = i + die(k)
  je = j + dje(k)

  ! 破堤サイトのエッジなら実効天端に差し替える(行バケットで
  ! サイトのない行は整数比較1回で素通り。§18)。f_wall_length = 1 では、破堤口の
  ! 端の斜めのエッジは破堤口の側の半分だけを下げる(§203)
  ! 側方 Neumann の辺の境界の面(斜めの向きの相手が、辺に沿って隣のセルの鏡像)は、軸の辺のサイトの続き。斜めの
  ! エッジを連動させない設定(f_br_diag = 0)では下げない(§220)
  z2 = z1
  brk = chn%have_breach
  if (brk .and. chn%br_diag == 0) then
    if (din(k) /= 0 .and. djn(k) /= 0 .and. (in == i .or. jn == j)) brk = .false.
  end if
  if (brk) call breach_crests(ic, jc, il, jl, z1, z2)

  ! エッジごとの実効天端: 天端は堤内地側の地盤と河道側の河床を下回れない
  ! (セル 1 値の天端が堤内地地盤を下回るエッジでは、越流水深 h1 に地盤差が
  ! 乗って斜面側の水量を超える落差流が立つ。§68.12 の発散機構。河床を
  ! 下回る天端も同様に河道側で落差が乗るため河床で下限する。天端が両地盤
  ! 以上のエッジでは恒等。§68.25)
  z1 = max(z1, s%z(il,jl), s%z(ic,jc))
  z2 = max(z2, s%z(il,jl), s%z(ic,jc))

  ! 水田の区画の畦畔と重なるエッジ(区画のセルが堤防のある河道セルに接する)は天端の大きい方
  ! (破堤で堤防の天端が下がっても畦畔は残る。表現 B。§127.8)
  if (chn%have_pwall) then
    if (pwall_kind(g, i, j, k, in, jn, zp) > 0) then
      z1 = max(z1, zp)
      z2 = max(z2, zp)
    end if
  end if
  zc = min(z1, z2)

  wsr = s%z(ic,jc) + max(s%h(ic,jc), 0.0)
  wsl = s%z(il,jl) + max(s%h(il,jl), 0.0)

  ! 全壊した破堤口(天端が両側の地盤の高い方まで下がったエッジ。f_br_flow = 1。§226)。壁がないので、
  ! 堤防の水理モード f_bank_mode によらず同じ流れになる
  if (chn%have_breach .and. chn%br_flow > 0) then
    if (zc <= max(s%z(ic,jc), s%z(il,jl))) then
      call breach_flow
      return
    end if
  end if

  select case (opt%f_bank_mode)
  case (e_bank_pump)
    ! 強制排水: 天端以下では河道水位によらず堤内地の全水深で段落ち
    ! (rivermouth_drop と同式)。どちらかの水位が天端を超えたら
    ! 単純堤防と同じ双方向の堰越流に切り替わる(ポンプの理想化は
    ! 堤防が機能している水位域でのみ意味を持つため)
    if (max(wsr, wsl) > zc) then
      call levee_weir
      call cap_overshoot
    else
      h = max(s%h(il,jl), 0.0)
      u = ((2. / 3.)**(3. / 2)) * sqrt(p%gg * h)
      uve1 = sgn * u
      mne1 = sgn * u * h
      if (opt%f_wall_length > 0) call wall_weight(k, ie, je, uve1, mne1)
    end if
  case (e_bank_oneway)
    ! 樋門(逆止弁): 堤内水位が高い間は壁なしの通常計算のまま通す
    ! (逆向き成分は 0 にクリップ)。河道水位が高いときは天端まで
    ! 不透過、天端を超えたら河道→堤内の堰越流
    if (wsl >= wsr) then
      if (sgn * uve1 < 0) then
        uve1 = 0
        mne1 = 0
      end if
    else if (wsr > zc) then
      call levee_weir
      call cap_overshoot
    else
      uve1 = 0
      mne1 = 0
    end if
  case default    ! e_bank_weir
    ! 越流のみ(単純堤防): 双方向とも天端までは不透過、超えたら堰越流
    if (max(wsr, wsl) > zc) then
      call levee_weir
      call cap_overshoot
    else
      uve1 = 0
      mne1 = 0
    end if
  end select

contains
  !--------------------------------------------------------------------
  ! 全壊した破堤口の流れ(f_br_flow = 1。§226。組み合わせ方は ENCflow 独自)
  !   入りの uve1・mne1 は、このエッジを壁のないエッジとして解いた浅水流の解(段の縁として、駆動力に静水圧の下限を
  !   置く。calc_kth_flux の brf)。それをそのまま使い、流量だけを、送り手の全水頭で決まる自由越流の流量で頭打ちにする:
  !     |q| ≤ C √(2g) H^(3/2)、  H = 送り手の水位 + u_a²/2g − 底(両側の地盤の高い方)
  !   C は堤防の越流と同じ(本間の 0.35、または bank_cw)。u_a は送り手のセルの平均の流速の、エッジへ向かう成分。
  !   落ちる流れでは堰の式、沈んだ流れでは浅水流の解になるので、潜りの判定も、1 ステップで水位差を追い越さない上限
  !   (wall_cap)も要らない。流速は流量と同じ比で縮める(流速を別に頭打ちにすると、次のステップの運動量まで減って、
  !   流量が 3〜9 % 小さくなる)。
  !   壁の長さ(f_wall_length = 1): 上限の流量には、エッジが受け持つ壁の長さの重みを掛ける(wall_weight と同じ)。
  !   浅水流の解は通過幅の全部で流れ、まっすぐな壁では、軸のエッジと斜めのエッジの合計が壁の長さになる。壁の端と
  !   閉じた角に接する軸のエッジは、重みの 1 を超える分も流す。
  !   破堤口の端の斜めのエッジ(半分だけが開く。§203): 浅水流の流量の半分と、残った堤防の側の半分の流量を足す。
  !   残った堤防の側は、天端を越える越流だけ(強制排水 f_bank_mode = 2 の排水は、この半分には数えない)。樋門(1)で
  !   堤内地の水位が高い間は、開いた樋門として浅水流の解で川へ流す
  !--------------------------------------------------------------------
  subroutine breach_flow
    real :: us, qs                ! 入りの流速・流量(浅水流の解)
    real :: uo, qo                ! 開いた分の流速・流量
    real :: wq, wm                ! 浅水流の流量・上限の流量に掛ける重み
    real :: hm, qm                ! 送り手の全水頭(底から)、流量の上限
    us = uve1
    qs = mne1
    wq = 1.0
    wm = 1.0
    if (opt%f_wall_length > 0) then
      wm = chn%wlw(ke(k),ie,je)
      wq = max(wm, 1.0)
      if (chn%have_fwd) then
        wm = wm / chn%fwd(ke(k),ie,je)
        wq = wq / chn%fwd(ke(k),ie,je)
      end if
    end if
    if (sgn * qs > 0.0) then      ! 堤内地 → 河道
      hm = wsl - zc + approach_speed(il, jl, sgn)**2 / (2 * p%gg)
    else
      hm = wsr - zc + approach_speed(ic, jc, -sgn)**2 / (2 * p%gg)
    end if
    hm = max(hm, 0.0)
    if (opt%bank_cw > -9998.0) then
      qm = opt%bank_cw * sqrt(2 * p%gg * hm) * hm * wm
    else
      qm = 0.35 * sqrt(2 * p%gg * hm) * hm * wm
    end if
    uo = us
    qo = qs * wq
    if (abs(qo) > qm) then
      uo = uo * (qm / abs(qo))
      qo = sign(qm, qo)
    end if
    uve1 = uo
    mne1 = qo
    if (max(z1, z2) <= zc) return

    ! 残った堤防の側の半分
    uve1 = 0.0
    mne1 = 0.0
    if (opt%f_bank_mode == e_bank_oneway .and. wsl >= wsr) then
      if (sgn * qs > 0.0) then
        uve1 = us
        mne1 = qs
      end if
    else if (max(wsr, wsl) > max(z1, z2)) then
      call weir_at(max(z1, z2), uve1, mne1)
      call cap_overshoot
    end if
    if (abs(qo) + abs(mne1) > 0.0) uve1 = (abs(qo) * uo + abs(mne1) * uve1) / (abs(qo) + abs(mne1))
    mne1 = (qo + mne1) / 2
  end subroutine

  !--------------------------------------------------------------------
  ! 送り手のセル (ia,ja) の平均の流速の、エッジへ向かう成分(0 以上。dir は中心 → 近傍の向きに流れ出るとき +1)。
  ! セルの平均の単位幅流量 ÷ 水深(cap_approach の opt%cap_cellmean と同じ取り方。m, n はステップの頭に交換済み)
  !--------------------------------------------------------------------
  function approach_speed(ia, ja, dir) result(ua)
    integer, intent(in) :: ia, ja
    real, intent(in) :: dir
    real :: ua, hv
    hv = s%h(ia,ja)
    if (sct%have_sect) hv = sect_v(hv, sct%sdep(ia,ja), sct%sfl(ia,ja))
    if (chn%have_gvw) hv = hv * s%gv(ia,ja)
    ua = max(dir * (s%m(ia,ja) * geo%n8x(k) + s%n(ia,ja) * geo%n8y(k)), 0.0) / max(hv, p%dd)
  end function

  !--------------------------------------------------------------------
  ! 堤防の天端の堰越流(本間公式)。係数 bank_cw を与えたときだけ係数を変える(省略時は従来の
  ! 式のまま = 0.35・0.91 の定数の式。C × (0.91/0.35) の形で既定を計算すると 0.91 と最終桁が
  ! 違い得るため、経路を分ける。§162)。2 つの半分の天端が違うエッジ(破堤口の端の斜めのエッジ。
  ! f_wall_length = 1 だけ。§203)は、流量が半分ずつの流量の平均、流速が流量で重み付けした平均
  ! (通っている水の流速。閉じた半分では薄まらない)
  !--------------------------------------------------------------------
  subroutine levee_weir
    real :: u2, q2
    call weir_at(z1, uve1, mne1)
    if (z2 /= z1) then
      call weir_at(z2, u2, q2)
      if (mne1 + q2 /= 0.0) uve1 = (uve1 * mne1 + u2 * q2) / (mne1 + q2)
      mne1 = (mne1 + q2) / 2
    end if
  end subroutine

  subroutine weir_at(z, ue, qe)
    real, intent(in) :: z
    real, intent(out) :: ue, qe
    if (opt%bank_cw > -9998.0) then
      call bank_weir_flux(p%gg, wsr, wsl, z, sgn, ue, qe, opt%bank_cw)
    else
      call bank_weir_flux(p%gg, wsr, wsl, z, sgn, ue, qe)
    end if
  end subroutine

  !--------------------------------------------------------------------
  ! 堰流量の追い越し禁止(§68.29 (C')): 堰公式は慣性のない代数則で、潜り
  ! 越流の流量が天端上水深 h2 に比例するため、天端が水面より十分下
  ! (深い湛水)では 1 ステップで移る水量が水位差を追い越して 2Δt 振動に
  ! なる(追い越し条件 Δws < 0.01·h2²)。両セルの水位差の半分までしか
  ! 1 ステップで縮めないよう流量に上限を掛ける。セルの壁エッジ本数 nwall
  ! で按分する(全壁エッジが同時に同じ上限まで流しても追い越さない)。
  ! 水位の応答は実効平面積率 af(gv·wfrac·σ 比)で換算する。上限が効くのは
  ! 追い越し域だけで、天端近くの本来の堰流れでは恒等。
  ! f_wall_length = 1 では、辺が受け持つ壁の長さで数えた、水位差までの上限
  ! (wall_cap)と、その長さの重み(wall_weight)に替わる(§203)
  !--------------------------------------------------------------------
  subroutine cap_overshoot
    real :: qcap, cor
    if (opt%f_wall_length > 0) then
      call wall_cap(g, s, k, chn%wlw(ke(k),ie,je), ic, jc, il, jl, wsr - wsl, uve1, mne1)
      call wall_weight(k, ie, je, uve1, mne1)
      return
    end if
    qcap = 0.5 * abs(wsr - wsl) / (geo%mn2dh(k) * (real(chn%nwall(ic,jc)) / s%af(ic,jc) &
                                              + real(chn%nwall(il,jl)) / s%af(il,jl)))
    if (abs(mne1) > qcap) then
      cor = qcap / abs(mne1)
      mne1 = mne1 * cor
      uve1 = uve1 * cor
    end if
  end subroutine
end subroutine


!----------------------------------------------------------------------
! 水田の区画の畦畔(仮想壁面)と落水口の登録(水田貯留の表現 B。m_paddy の init が呼ぶ。
! developer.md §127.8、docs/paddy_plan.md §14)
!   pid・pod・pcl: 区画番号・落水口の向き・装置の種類(帯 + ハロ。rank0 が全域で検査して
!   配った値)。畦畔の天端を決めるセルの高さ pzl(初期の地盤 + 畦畔高(区画のセル)、初期の
!   地盤(ほか))を作り、落水口のエッジを帯で検査し(通過幅ゼロの対角・堤防の壁・天端より
!   高い先は停止。collective)、セルの壁エッジの本数 nwall に畦畔・落水口のエッジを足す
!   (堤防の壁と重なるエッジは bank_init が数えているので足さない)。静的(初期の地盤
!   g%z)。nwall は bank_init と同じく行 jsh..jeh の
!   範囲で数える(使うのは js-1..je+1)。f_wall_length = 1 では、nwall の代わりに、エッジが受け持つ
!   壁の長さの重み wlw と、その合計 wws を作る(plot_wall_length。§203)
!----------------------------------------------------------------------
module subroutine m_swflow_enc_set_plot_walls(g, pid, pod, pcl, hlev, dev, gt)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: pid(dcp%ish:, dcp%jsh:), pod(dcp%ish:, dcp%jsh:), pcl(dcp%ish:, dcp%jsh:)
  real, intent(in) :: hlev
  type(t_pddev), intent(in) :: dev(1:)
  type(t_gtab), intent(in) :: gt
  integer :: i, j, k, in, jn, jlo, jhi, ilo, ihi, nbad, ib, jb, key, kk
  real :: zc
  character(len=256) :: msg

  allocate(chn%pid(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), chn%pod(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), &
           chn%pcl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh))
  allocate(chn%pzl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  chn%pid(:,:) = pid(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  chn%pod(:,:) = pod(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  chn%pcl(:,:) = pcl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
  chn%pdev(1:2) = dev(1:2)
  chn%pgt = gt
  jlo = max(dcp%jsh, 1)
  jhi = min(dcp%jeh, g%ny)
  ilo = max(dcp%ish, 1)
  ihi = min(dcp%ieh, g%nx)
  do j = jlo, jhi
    do i = ilo, ihi
      if (g%x(i,j) <= 0) cycle
      chn%pzl(i,j) = g%z(i,j)
      if (chn%pid(i,j) > 0) chn%pzl(i,j) = g%z(i,j) + hlev
    end do
  end do
  chn%have_pwall = .true.
  if (opt%f_wall_length > 0) chn%have_vwall = .true.   ! 移流項の近傍の判定と開口の振り替えも畦畔を壁と数える(§229)

  ! --- 落水口のエッジの検査(帯。誤りの種類と例のセルを 1 つの整数にまとめて
  !     全ランクの最大) ---
  nbad = 0
  ib = 0
  jb = 0
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      kk = chn%pod(i,j)
      if (kk <= 0) cycle
      in = i + din(kk)
      jn = j + djn(kk)
      k = 0
      if (geo%skip8(kk)) then
        k = 1
      else if (chn%have_bank) then
        if (g%rw(in,jn) > 0) then
          if (is_wall(g%zbank(in,jn), g%z(in,jn), g%z(i,j))) k = 2
        end if
      end if
      if (k == 0) then
        if (pwall_kind(g, i, j, kk, in, jn, zc) /= 2) k = 3
      end if
      if (k > nbad) then
        nbad = k
        ib = i
        jb = j
      end if
    end do
  end do
  key = 0
  if (nbad > 0) key = nbad * (g%nx * g%ny) + (jb - 1) * g%nx + (ib - 1)
  call par_allreduce_maxi(key)
  if (key > 0) then
    nbad = key / (g%nx * g%ny)
    ib = mod(key, g%nx * g%ny)
    jb = ib / g%nx + 1
    ib = mod(ib, g%nx) + 1
    select case (nbad)
      case (1)
        msg = "paddy: an outlet points along a diagonal edge of zero width (p_diagratio = 0)"
      case (2)
        msg = "paddy: an outlet points into a channel cell through a river bank wall"
      case default
        msg = "paddy: an outlet points to a cell whose ground is not below the levee crest"
    end select
    call par_stop(trim(msg)//" (outlet cell ("//itoa(ib)//","//itoa(jb)//"))")
  end if

  ! --- エッジが受け持つ壁の長さ(f_wall_length = 1。§203) ---
  if (opt%f_wall_length > 0) then
    call plot_wall_length(g, ilo, ihi, jlo, jhi)
    return
  end if

  ! --- セルの壁エッジの本数(堰流量の追い越しの上限の分母)に畦畔・落水口のエッジを足す ---
  if (.not. allocated(chn%nwall)) then
    allocate(chn%nwall(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0)
  end if
  do j = jlo, jhi
    do i = ilo, ihi
      if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (in < 1 .or. in > g%nx .or. jn < jlo .or. jn > jhi) cycle
        if (g%x(in,jn) <= 0 .or. g%sw(in,jn) > 0) cycle
        if (chn%have_bank) then
          if (g%rw(i,j) > 0 .and. g%rw(in,jn) <= 0) then
            if (is_wall(g%zbank(i,j), g%z(i,j), g%z(in,jn))) cycle     ! bank_init が数えた
          else if (g%rw(in,jn) > 0 .and. g%rw(i,j) <= 0) then
            if (is_wall(g%zbank(in,jn), g%z(in,jn), g%z(i,j))) cycle
          end if
        end if
        if (pwall_kind(g, i, j, k, in, jn, zc) > 0) chn%nwall(i,j) = chn%nwall(i,j) + 1
      end do
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 水田の区画の畦畔のエッジが受け持つ壁の長さの重み wlw と、セルの合計 wws(f_wall_length = 1。§203)
!   考え方は wall_length_init と同じで、水・陸の代わりに区画番号 pid(0 = 水田でない)で 2 × 2 のセルを見る。
!   2 × 2 の対角 2 つが同じ番号で、もう 2 つがどちらもそれと違う角では、畦畔が角を挟んで 2 本走っている。この角の
!   斜めの畦畔のエッジは重みを 0 にし(角の点でしか接しない)、その分を、角に接する軸の畦畔のエッジに足す。
!   堤防の壁と重なるエッジは wall_length_init の値のまま(bank_wall が扱う)。落水口のエッジの合計は、装置の流量に
!   重みを掛けないので 1 で数える
!----------------------------------------------------------------------
subroutine plot_wall_length(g, ilo, ihi, jlo, jhi)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ilo, ihi, jlo, jhi
  integer :: i, j, k, in, jn, ie, je, kd
  integer :: la, lb, lc, ld
  integer, allocatable :: ic(:,:)           ! 畦畔が角を挟んで 2 本走る角 (i+1/2, j+1/2): 1
  real :: zc

  if (.not. allocated(chn%wlw)) then
    allocate(chn%wlw(1:4, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 1.0)
    allocate(chn%wws(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  end if
  allocate(ic(dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh), source = 0)
  if (geo%l8(1) > 0.0) then
    do j = jlo, jhi - 1
      do i = ilo, ihi - 1
        if (min(g%x(i,j), g%x(i+1,j), g%x(i,j+1), g%x(i+1,j+1)) <= 0) cycle
        la = chn%pid(i,j)
        lb = chn%pid(i+1,j)
        lc = chn%pid(i,j+1)
        ld = chn%pid(i+1,j+1)
        if (la == ld .and. lb /= la .and. lc /= la) ic(i,j) = 1
        if (lb == lc .and. la /= lb .and. ld /= lb) ic(i,j) = 1
      end do
    end do
  end if
  do j = jlo, jhi
    do i = ilo, ihi
      if (g%x(i,j) <= 0) cycle
      do k = 1, 4
        in = i + din(k)
        jn = j + djn(k)
        if (in < ilo .or. in > ihi .or. jn < jlo) cycle
        if (g%x(in,jn) <= 0) cycle
        if (static_wall(g, i, j, in, jn) == 2) cycle           ! 堤防の壁
        if (pwall_kind(g, i, j, k, in, jn, zc) <= 0) cycle
        ie = i + die(k)
        je = j + dje(k)
        select case (k)
          case (4)
            chn%wlw(k,ie,je) = axis_wall_weight(g, k, ie, je, ic(ie,je-1) + ic(ie,je))
          case (2)
            chn%wlw(k,ie,je) = axis_wall_weight(g, k, ie, je, ic(ie-1,je) + ic(ie,je))
          case default
            if (geo%skip8(k)) cycle
            chn%wlw(k,ie,je) = 0.0
            if (ic(ie,je) == 0) chn%wlw(k,ie,je) = &
              diag_wall_weight(chn%pid(ie,je), chn%pid(ie+1,je), chn%pid(ie,je+1), chn%pid(ie+1,je+1), g%dx, g%dy)
        end select
      end do
    end do
  end do
  do j = jlo, jhi
    do i = ilo, ihi
      if (g%x(i,j) <= 0 .or. g%sw(i,j) > 0) cycle
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (in < ilo .or. in > ihi .or. jn < jlo .or. jn > jhi) cycle
        if (g%x(in,jn) <= 0) cycle
        if (static_wall(g, i, j, in, jn) == 2) cycle           ! wall_length_init が数えた
        kd = pwall_kind(g, i, j, k, in, jn, zc)
        if (kd == 1) chn%wws(i,j) = chn%wws(i,j) + geo%mn2dh(k) * chn%wlw(ke(k), i+die(k), j+dje(k))
        if (kd == 2) chn%wws(i,j) = chn%wws(i,j) + geo%mn2dh(k)
      end do
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 隣り合う 2 セル (i,j)-(in,jn) の間に、水田の区画の畦畔が立っているか(wall。落水口のあるエッジを含む)と、
! その天端 zc
!   区画番号が違う 2 セルの間の全エッジ(対角を含む)が畦畔。区画番号が同じ 2 セルの
!   対角エッジでも、両脇の 2 セルが同じ別の区画(番号 > 0)なら畦畔(市松の角。区画の
!   くびれを横切らせない)。天端は pzl のエッジの両端(市松の角は 4 セル)の最大。天端が
!   両側の初期の地盤以下なら壁でない(地盤の段差として通常の計算。堤防の is_wall と
!   同じ考え方)。静的(pid・pzl・g%z)
!----------------------------------------------------------------------
pure module subroutine pwall_crest(g, i, j, in, jn, wall, zc)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j, in, jn
  logical, intent(out) :: wall
  real, intent(out) :: zc
  integer :: ip, ir

  wall = .false.
  zc = 0.0
  ip = chn%pid(i,j)
  if (ip /= chn%pid(in,jn)) then
    zc = max(chn%pzl(i,j), chn%pzl(in,jn))
  else if (in /= i .and. jn /= j) then
    ir = chn%pid(in,j)
    if (ir <= 0 .or. ir == ip) return
    if (chn%pid(i,jn) /= ir) return
    zc = max(chn%pzl(i,j), chn%pzl(in,jn), chn%pzl(in,j), chn%pzl(i,jn))
  else
    return
  end if
  wall = zc > max(g%z(i,j), g%z(in,jn))
end subroutine


!----------------------------------------------------------------------
! エッジ (i,j)-(in,jn)(k は中心から近傍への向き 1〜8)の水田の区画の畦畔・落水口の種類
!   0: なし、1: 畦畔(天端 zc)、2: 落水口(天端 zc の畦畔に装置がある)。畦畔が立つエッジは pwall_crest が
!   決める。落水口は m_swflow_enc_set_plot_walls が天端より低い先だけを許す。静的
!----------------------------------------------------------------------
module function pwall_kind(g, i, j, k, in, jn, zc) result(kind)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j, k, in, jn
  real, intent(out) :: zc
  integer :: kind
  logical :: wall

  kind = 0
  call pwall_crest(g, i, j, in, jn, wall, zc)
  if (.not. wall) return
  kind = 1
  if (chn%pid(i,j) /= chn%pid(in,jn)) then
    if (chn%pod(i,j) == k .or. chn%pod(in,jn) == 9 - k) kind = 2
  end if
end function


!----------------------------------------------------------------------
! 水田の区画の畦畔・落水口のエッジの流速・流量の上書き(calc_kth_momentum から、pwall_kind > 0 の
! エッジだけ呼ばれる。k は 1〜4、(ie, je) はエッジのスロット)
!   畦畔: 天端より下は不透過、超えたら本間公式を両向きに(bank_weir_flux を共用)。
!   落水口: 畦畔の越流に装置則(docs/paddy_plan.md §5)の流量 Q を足す。基準は出口セルの
!     初期の地盤(田面)、水位の高い側を上流として H = 上流の水位 − 田面、
!     h_D = 下流の水位 − 田面(装置の向きによらず同じ式。独自の簡略化)。
!     単位幅流量 Q/(l_k × 通過幅係数)(連続式で Q がちょうど移る)、
!     流速 = 単位幅流量/上流の水深。
!   上限: 堤防の cap_overshoot と同じ式(水位差の半分まで。セルの壁エッジの本数 nwall は
!     堤防・畦畔・落水口の和)
!   f_wall_length = 1 では、畦畔の越流に辺が受け持つ壁の長さの重みを掛け、上限は wall_cap(§203)。装置の流量は
!     管・堰の流量そのもので、壁の長さによらないので、重みを掛けない
!----------------------------------------------------------------------
module subroutine pwall_apply(p, g, s, i, j, k, in, jn, ie, je, kind, zc, uve1, mne1)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: i, j, k, in, jn, ie, je, kind
  real, intent(in) :: zc
  real, intent(inout) :: uve1, mne1
  integer :: io, jo, c
  real :: wsc, wsn, zo, q, fw, md, hup, qcap, cor

  wsc = s%z(i,j) + max(s%h(i,j), 0.0)
  wsn = s%z(in,jn) + max(s%h(in,jn), 0.0)
  ! 畦畔の越流(中心を堤内地側の引数に渡す。向きの符号は中心→近傍が正)
  if (max(wsc, wsn) > zc) then
    call bank_weir_flux(p%gg, wsn, wsc, zc, 1.0, uve1, mne1)
  else
    uve1 = 0
    mne1 = 0
  end if
  if (opt%f_wall_length > 0) then
    if (kind /= 2) call wall_cap(g, s, k, chn%wlw(k,ie,je), i, j, in, jn, wsc - wsn, uve1, mne1)
    call wall_weight(k, ie, je, uve1, mne1)
    if (kind /= 2) return
  end if
  ! 落水口の装置則
  if (kind == 2) then
    if (chn%pod(i,j) == k) then
      io = i
      jo = j
    else
      io = in
      jo = jn
    end if
    zo = g%z(io,jo)
    c = chn%pcl(io,jo)
    if (wsc >= wsn) then
      q = dev_q(chn%pdev(c), chn%pgt, wsc - zo, wsn - zo)
      hup = s%h(i,j)
    else
      q = -dev_q(chn%pdev(c), chn%pgt, wsn - zo, wsc - zo)
      hup = s%h(in,jn)
    end if
    if (q /= 0.0) then
      fw = geo%l8(k)
      if (chn%have_frw) fw = fw * chn%frw(k,ie,je)
      if (chn%have_fwd) fw = fw * chn%fwd(k,ie,je)
      if (fw > 0.0) then
        md = q / fw
        mne1 = mne1 + md
        uve1 = uve1 + md / max(hup, p%dd)
      end if
    end if
  end if
  if (opt%f_wall_length > 0) then          ! 落水口: 畦畔の越流と装置の流量の和の上限(重み 1 で数えてある)
    call wall_cap(g, s, k, 1.0, i, j, in, jn, wsc - wsn, uve1, mne1)
    return
  end if
  ! 追い越しの上限(堤防の cap_overshoot と同じ式)
  if (mne1 /= 0.0) then
    qcap = 0.5 * abs(wsc - wsn) / (geo%mn2dh(k) * (real(chn%nwall(i,j)) / s%af(i,j) &
                                              + real(chn%nwall(in,jn)) / s%af(in,jn)))
    if (abs(mne1) > qcap) then
      cor = qcap / abs(mne1)
      mne1 = mne1 * cor
      uve1 = uve1 * cor
    end if
  end if
end subroutine


!----------------------------------------------------------------------
! 破堤サイトの解釈・検証・行バケット構築(developer.md §18)
!   検証は全ランク冗長(隣接性・マスクは全域データ)。zbank の有効性と
!   zcrest0/zgnd0 の取得は帯を持つランクのみが行い、エラーは
!   par_allreduce_maxi で全ランク共有してから collective に par_stop(§11)。
!   セル対を帯内(jsh..jeh)に持たないランクの zcrest0/zgnd0 は 0 の
!   ままだが、そのランクの bank_wall は当該エッジに触れないため無害。
!   基準地盤 zgnd0 は、天端・壁の有無と同じく入力の地盤 g%z から読む。s%z から読むと、
!   地盤の動く計算を再開したときだけ、保存した時点の地盤に変わる(実バグ。§7.10)
!----------------------------------------------------------------------
module subroutine breach_init(p, g, ch)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_channel), intent(in) :: ch
  integer :: isite, k, n, ierr
  integer :: ic, jc, il, jl
  integer, allocatable :: nrow(:)
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  chn%have_breach = .false.
  if (.not. ch%present_breach) return

  ! サイト数(br_cell の第1成分が埋まっている数。先頭からの連続充填を要求)
  chn%nbr = 0
  do isite = 1, nbrsmax
    if (ch%br_cell(1,isite) == -9999) exit
    chn%nbr = chn%nbr + 1
  end do
  if (chn%nbr <= 0) then
    call par_stop("list_channel_breach: br_cell is not specified")
  end if
  if (.not. chn%have_bank) then
    call par_stop("list_channel_breach: breach requires a levee (fn_bank / bank0)")
  end if
  if (ch%f_br_diag < 0 .or. ch%f_br_diag > 1) then
    call par_stop("list_channel_breach: f_br_diag must be 0 or 1: "//itoa(ch%f_br_diag))
  end if
  chn%br_diag = ch%f_br_diag
  if (ch%f_br_flow < 0 .or. ch%f_br_flow > 1) then
    call par_stop("list_channel_breach: f_br_flow must be 0 (weir formula over the initial ground) or 1 (shallow-water " // &
                  "flow capped by the free overflow): "//itoa(ch%f_br_flow))
  end if
  chn%br_flow = ch%f_br_flow
  if (chn%br_flow > 0) then
    call par_info("swflow_enc: fully breached levee edges are solved by the shallow-water equations, capped by the " // &
                  "free overflow, and let bed sediment pass (f_br_flow = 1)")
  else
    call par_info("swflow_enc: fully breached levee edges use the weir formula over the initial ground and stop bed " // &
                  "sediment (f_br_flow = 0)")
  end if

  allocate(chn%br(chn%nbr))
  do isite = 1, chn%nbr
    ic = ch%br_cell(1,isite)
    jc = ch%br_cell(2,isite)
    il = ch%br_cell(3,isite)
    jl = ch%br_cell(4,isite)
    ! --- 全域データによる検証(全ランク冗長・同一判定 = par_stop 安全)---
    if (min(ic, il) < 1 .or. max(ic, il) > g%nx .or. &
        min(jc, jl) < 1 .or. max(jc, jl) > g%ny) then
      call par_stop("list_channel_breach: cell coordinates of site "//itoa(isite)// &
                    " are outside the domain")
    end if
    if (max(abs(ic - il), abs(jc - jl)) /= 1) then
      call par_stop("list_channel_breach: cell pair of site "//itoa(isite)// &
                    " is not adjacent within the 8 neighbors")
    end if
    if (.not. (g%x(ic,jc) > 0 .and. g%sw(ic,jc) == 0 .and. g%rw(ic,jc) > 0)) then
      call par_stop("list_channel_breach: (ic,jc) of site "//itoa(isite)// &
                    " is not a channel cell")
    end if
    if (.not. (g%x(il,jl) > 0 .and. g%sw(il,jl) == 0 .and. g%rw(il,jl) <= 0)) then
      call par_stop("list_channel_breach: (il,jl) of site "//itoa(isite)// &
                    " is not a landside (non-channel) cell")
    end if
    chn%br(isite)%ic = ic
    chn%br(isite)%jc = jc
    chn%br(isite)%il = il
    chn%br(isite)%jl = jl
    ! --- 時系列(分→秒、単調増加、割合 0〜1)---
    n = 0
    do k = 1, nbrvmax
      if (ch%br_series(1,k,isite) <= -9998.0) exit
      n = n + 1
    end do
    if (n <= 0) then
      call par_stop("list_channel_breach: br_series of site "//itoa(isite)//" is missing")
    end if
    chn%br(isite)%nval = n
    allocate(chn%br(isite)%val(1:2, 1:n))
    do k = 1, n
      chn%br(isite)%val(1,k) = ch%br_series(1,k,isite) * 60   ! 分を秒に換算
      chn%br(isite)%val(2,k) = ch%br_series(2,k,isite)
      if (chn%br(isite)%val(2,k) < 0.0 .or. chn%br(isite)%val(2,k) > 1.0) then
        call par_stop("list_channel_breach: breach fraction of site "//itoa(isite)// &
                      " must be in [0, 1]")
      end if
      if (k >= 2) then
        if (chn%br(isite)%val(1,k) <= chn%br(isite)%val(1,k-1)) then
          call par_stop("list_channel_breach: br_series times of site "//itoa(isite)// &
                        " must be strictly increasing")
        end if
      end if
    end do
  end do

  ! --- zbank の有効性検査と基準値の取得(帯を持つランクのみ)---
  ierr = 0
  do isite = 1, chn%nbr
    ic = chn%br(isite)%ic
    jc = chn%br(isite)%jc
    if (jc >= dcp%jsh .and. jc <= dcp%jeh) then
      if (g%zbank(ic,jc) <= zbank_min) ierr = max(ierr, isite)
    end if
    if (jc >= dcp%jsh .and. jc <= dcp%jeh .and. &
        chn%br(isite)%jl >= dcp%jsh .and. chn%br(isite)%jl <= dcp%jeh) then
      chn%br(isite)%zcrest0 = g%zbank(ic,jc)
      chn%br(isite)%zgnd0 = g%z(chn%br(isite)%il, chn%br(isite)%jl)
      chn%br(isite)%zeff = chn%br(isite)%zcrest0
    end if
  end do
  call par_allreduce_maxi(ierr)
  if (ierr > 0) then
    call par_stop("list_channel_breach: channel cell of site "//itoa(ierr)// &
                  " has no levee crest (zbank is invalid there)")
  end if

  ! --- 行バケットの構築(行 jc 順の安定整列。§18)---
  allocate(nrow(dcp%jsh:dcp%jeh), source = 0)
  allocate(chn%ibr0(dcp%jsh:dcp%jeh), source = 1)
  allocate(chn%ibr1(dcp%jsh:dcp%jeh), source = 0)
  allocate(chn%ibrs(1:chn%nbr), source = 0)
  do isite = 1, chn%nbr
    jc = chn%br(isite)%jc
    if (jc >= dcp%jsh .and. jc <= dcp%jeh) nrow(jc) = nrow(jc) + 1
  end do
  n = 0
  do jc = dcp%jsh, dcp%jeh
    chn%ibr0(jc) = n + 1
    chn%ibr1(jc) = n + nrow(jc)
    n = n + nrow(jc)
  end do
  nrow(:) = 0
  do isite = 1, chn%nbr
    jc = chn%br(isite)%jc
    if (jc >= dcp%jsh .and. jc <= dcp%jeh) then
      chn%ibrs(chn%ibr0(jc) + nrow(jc)) = isite
      nrow(jc) = nrow(jc) + 1
    end if
  end do
  deallocate(nrow)

  chn%have_breach = .true.
end subroutine


!----------------------------------------------------------------------
! 破堤サイトの現時刻の実効天端 zeff の更新(毎ステップ。t の純関数で
! 全ランクが同値を冗長計算。f>=1 / f<=0 は端値に厳密固定=無破堤・
! 全破堤とのビット一致条件)。全壊(f<=0)は、f_br_flow = 1 では「壁なし」(番兵 zbank_none)にする:
! 底は bank_wall がその時刻の両側の地盤から取るので、河床変動に追従し、再開しても変わらない(§226)
!----------------------------------------------------------------------
module subroutine breach_update(t)
  real, intent(in) :: t
  integer :: isite
  real :: f
  do isite = 1, chn%nbr
    f = interp_series(chn%br(isite)%val, chn%br(isite)%nval, t)
    if (f >= 1.0) then
      chn%br(isite)%zeff = chn%br(isite)%zcrest0
    else if (f <= 0.0) then
      chn%br(isite)%zeff = chn%br(isite)%zgnd0
      if (chn%br_flow > 0) chn%br(isite)%zeff = zbank_none
    else
      chn%br(isite)%zeff = chn%br(isite)%zgnd0 + f * (chn%br(isite)%zcrest0 - chn%br(isite)%zgnd0)
    end if
  end do
end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
module subroutine breach_dispose()
  integer :: isite
  if (allocated(chn%br)) then
    do isite = 1, chn%nbr
      if (allocated(chn%br(isite)%val)) deallocate(chn%br(isite)%val)
    end do
    deallocate(chn%br)
  end if
  if (allocated(chn%ibr0)) deallocate(chn%ibr0)
  if (allocated(chn%ibr1)) deallocate(chn%ibr1)
  if (allocated(chn%ibrs)) deallocate(chn%ibrs)
  chn%nbr = 0
  chn%have_breach = .false.
end subroutine


!======================================================================
!============= SUBMODULE 内の補助手続き(引数渡し。§13)==============
!======================================================================


!----------------------------------------------------------------------
! 堤防天端の堰越流流束(本間公式。自由/潜りを自動切替)
!   水位の高い側を上流として流向を決める。h2/h1 = 2/3 で両式は連続
!----------------------------------------------------------------------
subroutine bank_weir_flux(gg, wsr, wsl, zc, sgn, uve1, mne1, cw)
  real, intent(in) :: gg          ! 重力加速度
  real, intent(in) :: wsr, wsl    ! 河道側・堤内地側の水位
  real, intent(in) :: zc          ! 天端標高
  real, intent(in) :: sgn         ! 堤内地→河道向きの符号(中心→近傍が正)
  real, intent(out) :: uve1, mne1
  real, intent(in), optional :: cw  ! 自由越流の係数 C(河道の堤防の bank_cw。省略 = 本間の 0.35、潜り越流 0.91。
                                    !   与えると潜り越流は C × 0.91/0.35 で、切替点 h2/h1 = 2/3 の連続を保つ。§162)
  real :: h1, h2                  ! 天端上の上流側・下流側の越流水深
  real :: dir                     ! 流向の符号(中心→近傍が正)
  real :: u

  if (wsl >= wsr) then            ! 堤内地→河道の越流
    h1 = max(wsl - zc, 0.0)
    h2 = max(wsr - zc, 0.0)
    dir = sgn
  else                            ! 河道→堤内地の越流
    h1 = max(wsr - zc, 0.0)
    h2 = max(wsl - zc, 0.0)
    dir = -sgn
  end if
  if (h1 <= 0) then
    uve1 = 0
    mne1 = 0
    return
  end if
  if (h2 < h1 * (2. / 3.)) then   ! 自由越流
    if (present(cw)) then
      u = cw * sqrt(2 * gg * h1)
    else
      u = 0.35 * sqrt(2 * gg * h1)
    end if
    uve1 = dir * u
    mne1 = dir * u * h1
  else                            ! 潜り越流
    if (present(cw)) then
      u = cw * (0.91 / 0.35) * sqrt(2 * gg * (h1 - h2))
    else
      u = 0.91 * sqrt(2 * gg * (h1 - h2))
    end if
    uve1 = dir * u
    mne1 = dir * u * h2
  end if
end subroutine


!----------------------------------------------------------------------
! セルの方向別通水率 cwx/cwy の構築(自帯セル js..je)。
! 呼び出し時点の frw は振り替えのみ(幅キャップ前)であること
!----------------------------------------------------------------------
subroutine build_cw(g, capd)
  type(t_geoinfo), intent(in) :: g
  real, intent(in) :: capd        ! 斜めエッジの幅キャップの分母 √(dx·dy)
  integer :: ic, jc, k, in, jn
  real :: f0, q, sx_, sy_
  real :: numx, denx, numy, deny
  real :: cap8(1:8)
  logical :: wall

  ! 流速正規化のキャップ分母はセルの自然幅 dx·dy/L_ch(軸 1 セル河道で
  ! dy = 通過幅キャップの面長と同値、対角 1 セル河道で dx²/dr)。セル平均
  ! 流量 (m, n) は自然幅に塗り広げた量なので、河道内流速 = (|q|/h)/(W/自然幅)。
  ! 通過幅キャップ(frw)の分母 面長(成分別 cap8)とは別物(§68.11)。
  ! 河道の端のセル(河道隣接 1 つ)は L_ch = dx/2 で自然幅が 2 倍になるため
  ! L_ch の下限を min(dx,dy) にする(直線軸河道の全セルで dy に一致)
  if (capd > 0.0) continue                  ! 引数未使用の警告を抑制(互換のため残す)

  allocate(chn%cwx(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 1.0)
  allocate(chn%cwy(dcp%ish:dcp%ieh, dcp%js:dcp%je), source = 1.0)

  do jc = dcp%js, dcp%je
    do ic = 1, g%nx
      if (.not. is_channel(g, ic, jc)) cycle
      if (g%wrw(ic,jc) <= 0.0) cycle        ! 幅情報なし: 正規化しない
      cap8(1:8) = g%dx * g%dy / max(lch_cell(g, ic, jc), min(g%dx, g%dy))
      numx = 0.0
      denx = 0.0
      numy = 0.0
      deny = 0.0
      do k = 1, 8
        in = ic + din(k)
        jn = jc + djn(k)
        if (in < 1 .or. in > g%nx .or. jn < 1 .or. jn > g%ny) then
          ! 枠外近傍: 開いた辺境界の面は「同じ幅の河道の続き」として
          ! 内部の河道—河道エッジと同じ q で開口和に含める(§68.26)。
          ! 閉じた辺は無フラックス
          if (.not. bcs%have_open_bc) cycle
          if (.not. bc_open_face(in, jn)) cycle
          call bound_opening(g, ic, jc, k, in, jn, f0, wall)   ! 型 3 の辺の堤防(§220。ほかは f0 = 1)
          if (wall) cycle
          if (bc_inflow_face(in, jn)) then
            q = 1.0                         ! 流入面は係数なし(frw も 1)
          else
            q = qb_bound(g, ic, jc)         ! 境界面の frw と同じ係数
          end if
        else
          if (g%x(in,jn) <= 0) cycle        ! 無効セル(x 番兵)
          ! 壁エッジ(自セルが天端を持ち、相手が堤内地)は除外
          ! (zbank は堤防有効時だけ確保される。壁なし幅モードでは壁エッジなし)
          if (g%bank_active) then
            if (g%sw(in,jn) == 0 .and. g%rw(in,jn) <= 0 .and. &
                is_wall(g%zbank(ic,jc), g%z(ic,jc), g%z(in,jn))) cycle
          end if
          ! 幅の極端に狭い河道の隣は、壁の辺と同じく開口和から外す(§137)
          if (narrow_nb(g, ic, jc, in, jn, k)) cycle
          f0 = chn%frw(ke(k), ic+die(k), jc+dje(k))
          if (is_channel(g, in, jn) .or. g%sw(in,jn) > 0) then
            q = wcap(g, ic, jc, in, jn, cap8(k))   ! 河道—河道と河道—海(§18。frw と同じ q)
          else
            q = 1.0                         ! 河道—堤内地はキャップなし
          end if
        end if
        sx_ = geo%l8y(k) / 2
        sy_ = geo%l8x(k) / 2
        numx = numx + sx_ * f0 * q
        denx = denx + sx_ * f0
        numy = numy + sy_ * f0 * q
        deny = deny + sy_ * f0
      end do
      if (denx > 0.0) chn%cwx(ic,jc) = numx / denx
      if (deny > 0.0) chn%cwy(ic,jc) = numy / deny
    end do
  end do
end subroutine



!----------------------------------------------------------------------
! 動的な通水率 cwxd/cwyd(§68.32。壁なし幅モード = 幅 + 動的開口)。
!   build_cw と同じ巡回・同じ式で、非河道の近傍エッジに塞がり率 s(sblk。
!   fwd と同じ定義)の重み (1 − s) を掛けて開口和に入れる。壁エッジは除外
!   (build_cw と同じ)。重みが 1 のエッジ(河道—河道、開いた辺境界)と
!   除外エッジだけのセルでは静的 cwx とビット同値(1.0 の乗算と 0 の加算)。
!   ステップ頭(h, z はハロ交換済み)に自帯セルについて構築する
!----------------------------------------------------------------------
module subroutine build_cwd(g, s)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: ic, jc, k, in, jn
  real :: f0, q, wgt, sx_, sy_
  real :: numx, denx, numy, deny
  real :: cap8(1:8)
  logical :: wall

  !$omp parallel do schedule(dynamic) private(ic, jc, k, in, jn, f0, q, wgt, sx_, sy_, numx, denx, numy, deny, cap8, wall) &
  !$omp   default(none) shared(dcp, g, bcs, sct, s, geo, chn)
  do jc = dcp%js, dcp%je
    do ic = g%wx(1,jc), g%wx(2,jc)   ! 河道セルは x 窓の中にしかない(§79)
      if (.not. is_channel(g, ic, jc)) cycle
      if (g%wrw(ic,jc) <= 0.0) cycle
      cap8(1:8) = g%dx * g%dy / max(lch_cell(g, ic, jc), min(g%dx, g%dy))
      numx = 0.0
      denx = 0.0
      numy = 0.0
      deny = 0.0
      do k = 1, 8
        in = ic + din(k)
        jn = jc + djn(k)
        wgt = 1.0
        if (in < 1 .or. in > g%nx .or. jn < 1 .or. jn > g%ny) then
          if (.not. bcs%have_open_bc) cycle
          if (.not. bc_open_face(in, jn)) cycle
          call bound_opening(g, ic, jc, k, in, jn, f0, wall)   ! build_cw と同じ(§220)
          if (wall) cycle
          if (bc_inflow_face(in, jn)) then
            q = 1.0
          else
            q = qb_bound(g, ic, jc)
          end if
        else
          if (g%x(in,jn) <= 0) cycle
          if (g%bank_active) then
            if (g%sw(in,jn) == 0 .and. g%rw(in,jn) <= 0 .and. &
                is_wall(g%zbank(ic,jc), g%z(ic,jc), g%z(in,jn))) cycle
          end if
          if (narrow_nb(g, ic, jc, in, jn, k)) cycle   ! build_cw と同じ(§137)
          f0 = sct%frw0(ke(k), ic+die(k), jc+dje(k))   ! キャップ前(build_cw と同じ)
          if (is_channel(g, in, jn)) then
            q = wcap(g, ic, jc, in, jn, cap8(k))
          else
            q = 1.0
            wgt = 1.0 - sblk(g, s, ic, jc, in, jn)   ! 乾いて高い側方 = 0、開いた氾濫原 = 1
          end if
        end if
        sx_ = geo%l8y(k) / 2
        sy_ = geo%l8x(k) / 2
        numx = numx + sx_ * f0 * q * wgt
        denx = denx + sx_ * f0 * wgt
        numy = numy + sy_ * f0 * q * wgt
        deny = deny + sy_ * f0 * wgt
      end do
      chn%cwxd(ic,jc) = 1.0
      chn%cwyd(ic,jc) = 1.0
      if (denx > 0.0) chn%cwxd(ic,jc) = numx / denx
      if (deny > 0.0) chn%cwyd(ic,jc) = numy / deny
    end do
  end do
  !$omp end parallel do
end subroutine

!----------------------------------------------------------------------
! 幅キャップ係数 q = min(W_e / cap, 1)。W_e は両セルの正の幅の最小値。
! 両セルとも幅情報なし(W<=0)なら 1(解像扱い)
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! 辺の幅キャップ(公開。淡塩2層の重力流が使う。§148.9)
!   build_channel_frw が frw に重ねる q と同じ: 面長は x 法線の辺が dy、y 法線の辺が dx、
!   斜めの辺が dx·dy/√(dx² + dy²)。河道—河道・河道—海の辺(width_face)だけ。河道幅が
!   無効なとき・ほかの辺は 1
!----------------------------------------------------------------------
module function chn_width_cap(g, i1, j1, i2, j2) result(q)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i1, j1, i2, j2
  real :: q
  q = 1.0
  if (.not. chn%have_width) return
  if (.not. width_face(g, i1, j1, i2, j2)) return
  if (i1 /= i2 .and. j1 /= j2) then
    q = wcap(g, i1, j1, i2, j2, g%dx * g%dy / sqrt(g%dx**2 + g%dy**2))
  else if (i1 /= i2) then
    q = wcap(g, i1, j1, i2, j2, g%dy)
  else
    q = wcap(g, i1, j1, i2, j2, g%dx)
  end if
end function


function wcap(g, i1, j1, i2, j2, cap) result(q)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i1, j1, i2, j2
  real, intent(in) :: cap
  real :: q, w1, w2, we
  q = 1.0
  w1 = g%wrw(i1,j1)
  w2 = g%wrw(i2,j2)
  if (w1 > 0.0 .and. w2 > 0.0) then
    we = min(w1, w2)
  else if (w1 > 0.0) then
    we = w1
  else if (w2 > 0.0) then
    we = w2
  else
    return
  end if
  q = min(we / cap, 1.0)
end function


!----------------------------------------------------------------------
! 通水率の開口和から外す、幅の極端に狭い隣か(developer.md §137)
!   隣 (in,jn) が幅を持つ河道のセルで、その幅が自セル (ic,jc) の幅(辺の面長で頭打ち)の
!   p_wclose 未満(width_closed)。その辺は隣の幅キャップでほぼ閉じているので、壁の辺と
!   同じく開口和に入れない(幅 0 に近い隣が自セルの通水率を下げ、流速の正規化で流速を
!   過大にして摩擦を増やさない)。build_cw・cw_cell・build_cwd が同じ判定を使う
!   (3 つの開口和を同じ式に保つ条件)。一様な幅の河道の隣は閉じない
!----------------------------------------------------------------------
function narrow_nb(g, ic, jc, in, jn, k) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ic, jc, in, jn, k
  logical :: res
  real :: face, wc
  res = .false.
  if (g%wrw(in,jn) <= 0.0) return             ! 幅を持つ河道のセルでない
  if (din(k) /= 0 .and. djn(k) /= 0) then
    face = g%dx * g%dy / sqrt(g%dx**2 + g%dy**2)
  else if (din(k) /= 0) then
    face = g%dy
  else
    face = g%dx
  end if
  wc = g%wrw(ic,jc)
  if (wc <= 0.0) wc = huge(1.0)
  res = width_closed(g%wrw(in,jn), wc, face)
end function




!----------------------------------------------------------------------
! セル方向別通水率をスケール sig 付きで計算する(§26)。
! build_cw の1セル分と同一の式・同一の巡回順で、frw はキャップ前の
! 保存値 frw0 を使う(sig=1 で静的 cwx/cwy と厳密同値)。
! 親の continuous / restore_uvmn から σ(h) 付きで呼ばれる
!----------------------------------------------------------------------
module subroutine cw_cell(g, i, j, sig, cx, cy)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  real, intent(in) :: sig
  real, intent(out) :: cx, cy
  integer :: k, in, jn
  real :: f0, q, sx_, sy_
  real :: numx, denx, numy, deny
  real :: cap8(1:8), capd
  logical :: wall

  cx = 1.0
  cy = 1.0
  ! 2026-10-04(§68.28): 面流束を断面積ベース u·vh に統一したため、エッジ
  ! 流速はそのまま河道内流速であり、通水率の σ 縮尺(q = W·σ/面長)は
  ! 行わない(sig は互換のため受け取るが無視。静的 cwx/cwy と厳密同値)
  if (sig > 0.0) continue
  if (.not. is_channel(g, i, j)) return
  if (g%wrw(i,j) <= 0.0) return
  capd = g%dx * g%dy / max(lch_cell(g, i, j), min(g%dx, g%dy))   ! 自然幅(build_cw と同じ)
  cap8(1:8) = capd
  numx = 0.0
  denx = 0.0
  numy = 0.0
  deny = 0.0
  do k = 1, 8
    in = i + din(k)
    jn = j + djn(k)
    if (in < 1 .or. in > g%nx .or. jn < 1 .or. jn > g%ny) then
      ! 枠外近傍: build_cw と同じ扱い(開いた辺境界の面は同じ幅の続き。
      ! sig=1 で build_cw とビット同値)
      if (.not. bcs%have_open_bc) cycle
      if (.not. bc_open_face(in, jn)) cycle
      call bound_opening(g, i, j, k, in, jn, f0, wall)   ! build_cw と同じ(§220)
      if (wall) cycle
      if (bc_inflow_face(in, jn)) then
        q = 1.0
      else
        q = qb_bound(g, i, j)               ! 境界面の frw と同じ係数
      end if
    else
      if (g%x(in,jn) <= 0) cycle
      if (g%bank_active) then
        if (g%sw(in,jn) == 0 .and. g%rw(in,jn) <= 0 .and. &
            is_wall(g%zbank(i,j), g%z(i,j), g%z(in,jn))) cycle
      end if
      if (narrow_nb(g, i, j, in, jn, k)) cycle   ! build_cw と同じ(§137)
      f0 = sct%frw0(ke(k), i+die(k), j+dje(k))
      if (is_channel(g, in, jn) .or. g%sw(in,jn) > 0) then
        q = wcap(g, i, j, in, jn, cap8(k))   ! 河道—河道と河道—海(build_cw と同じ。§18)
      else
        q = 1.0
      end if
    end if
    sx_ = geo%l8y(k) / 2
    sy_ = geo%l8x(k) / 2
    numx = numx + sx_ * f0 * q
    denx = denx + sx_ * f0
    numy = numy + sy_ * f0 * q
    deny = deny + sy_ * f0
  end do
  if (denx > 0.0) cx = numx / denx
  if (deny > 0.0) cy = numy / deny

end subroutine


!----------------------------------------------------------------------
! 河道セル(陸)か
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! 斜めエッジ A(ia,ja)–B(ib,jb) へ振り替える塞がりシェアの合計(通過幅 m)
!   側方セルは S1=(ib,ja)、S2=(ia,jb)。A から S1 は x 法線(ib = ia±1)、
!   A から S2 は y 法線、B からはその逆。塞がり判定は各端セルの天端の
!   有無を要する(nblk と同じ)。両端からの平均
!----------------------------------------------------------------------
function diag_reassign(g, ia, ja, ib, jb) result(sh)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ia, ja, ib, jb
  real :: sh, s1, ld
  ! 側方 2 セルとも塞がれたとき通過幅が斜めの自然幅 dx·dy/dr(セル面積/
  ! 対角路長)になるよう、塞がり 1 件あたり (dx·dy/dr − l8_d)/2 を振り替える
  ! (dx=dy: 4.14 → 7.07 = 0.707·dx。軸の規則が lpy·dy → dy にするのと同じ
  ! 「自然幅まで」の目標。W = 自然幅 ⇔ wfrac = 1 ⇔ 流速正規化 1 と整合)
  ld = geo%l8(1)
  s1 = (g%dx * g%dy / sqrt(g%dx**2 + g%dy**2) - ld) / 2
  sh = 0.0
  if (blocked(g, ia, ja, ib, ja)) sh = sh + s1
  if (blocked(g, ia, ja, ia, jb)) sh = sh + s1
  if (blocked(g, ib, jb, ib, ja)) sh = sh + s1
  if (blocked(g, ib, jb, ia, jb)) sh = sh + s1
  sh = sh / 2                         ! 両端セルから見た塞がりの平均
end function

!----------------------------------------------------------------------
! 河道セルのセル内河道長 L_ch(河道隣接 8 近傍への半距離 w8dr/2 の総和。
!   直線 x 河道で dx、対角 1 セル河道で dr、孤立セルは min(dx,dy))。
!   wfrac = W·L_ch/(dx·dy) の L_ch であり、dx·dy/L_ch はセルの「自然幅」
!   (セル面積/路長。軸 1 セル河道で dy、対角で dx²/dr)。§18・§68.11
!----------------------------------------------------------------------
function lch_cell(g, i, j) result(lch)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i, j
  real :: lch
  integer :: k, in, jn
  lch = 0.0
  do k = 1, 8
    in = i + din(k)
    jn = j + djn(k)
    if (g%x(in,jn) <= 0) cycle            ! x 番兵が領域外を弾く
    if (g%sw(in,jn) /= 0 .or. g%rw(in,jn) <= 0) cycle
    lch = lch + geo%w8dr(k) / 2
  end do
  if (lch <= 0.0) lch = min(g%dx, g%dy)   ! 孤立河道セル
end function

pure function is_channel(g, ic, jc) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ic, jc
  logical :: res
  res = g%x(ic,jc) > 0 .and. g%sw(ic,jc) == 0 .and. g%rw(ic,jc) > 0
end function


!----------------------------------------------------------------------
! エッジ (i1,j1)-(i2,j2) が幅キャップの対象か: 河道—河道、または
! 河道—海セル(領域内の sw>0。幅河道の河口 = 同じ幅の河道が海へ続く。§18)
!----------------------------------------------------------------------
function width_face(g, i1, j1, i2, j2) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: i1, j1, i2, j2
  logical :: res, c1, c2, s1, s2
  c1 = is_channel(g, i1, j1)
  c2 = is_channel(g, i2, j2)
  s1 = g%x(i1,j1) > 0 .and. g%sw(i1,j1) > 0
  s2 = g%x(i2,j2) > 0 .and. g%sw(i2,j2) > 0
  res = (c1 .and. c2) .or. (c1 .and. s2) .or. (s1 .and. c2)
end function


!----------------------------------------------------------------------
! 河道セル (ic,jc) の x横断側(斜め先の列 id)の塞がり本数(0〜2)
!----------------------------------------------------------------------
function nblk(g, ic, jc, id) result(n)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ic, jc, id
  integer :: n, jd
  n = 0
  do jd = jc - 1, jc + 1, 2
    if (blocked(g, ic, jc, id, jd)) n = n + 1
  end do
end function


!----------------------------------------------------------------------
! 河道セル (ic,jc) の y横断側(斜め先の行 jd)の塞がり本数(0〜2)
!----------------------------------------------------------------------
function nblk_y(g, ic, jc, jd) result(n)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ic, jc, jd
  integer :: n, id
  n = 0
  do id = ic - 1, ic + 1, 2
    if (blocked(g, ic, jc, id, jd)) n = n + 1
  end do
end function


!----------------------------------------------------------------------
! 河道セル (ic,jc) から見た斜め先セル (id,jd) が堤防壁で塞がれているか
! (相手が堤内地で、天端が両側地盤より高い。is_wall = bank_wall と同じ
! 述語。静的表なので g%z)。x 番兵が領域外を弾くため sw/rw の添字は
! 番兵通過後のみ触る
!----------------------------------------------------------------------
pure function blocked(g, ic, jc, id, jd) result(res)
  type(t_geoinfo), intent(in) :: g
  integer, intent(in) :: ic, jc, id, jd
  logical :: res
  res = .false.
  if (g%x(id,jd) <= 0) return               ! 領域外・無効: 元々無フラックス
  if (g%sw(id,jd) /= 0 .or. g%rw(id,jd) > 0) return
  res = is_wall(g%zbank(ic,jc), g%z(ic,jc), g%z(id,jd))
end function


!----------------------------------------------------------------------
! 全壊した破堤口のそばの河道どうしの辺で、静的な開口補正 frw の振り替えを、壁が開いた割合だけ戻す(f_br_flow = 1。§226)
!   build_fwd が作った動的な係数 fwd に、opening_release の比を掛ける。破堤のある計算だけが、build_fwd の最後に呼ぶ。
!   走査する行と辺、書き手の分担(行 j のループが (k,i,j) を書く)は、build_fwd と同じ。
!   側方 Neumann の辺の、法線方向の境界の面も戻す。この面の静的な開口補正は bound_opening が決めるので、同じ手続きで、
!   開いている分を除いた値との比を掛ける
!----------------------------------------------------------------------
module subroutine release_breach_fwd(g, s, jlo, jhi)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: jlo, jhi
  integer :: i, j, k, in, jn, ist
  real :: f0, f1
  logical :: wall
  !$omp parallel do schedule(dynamic) private(i, j) &
  !$omp   default(none) shared(jlo, jhi, g, s, chn, dcp)
  do j = jlo, jhi
    if (.not. breach_near(j)) cycle
    do i = g%wx(1,j), g%wx(2,j)
      if (i < g%nx .and. j >= dcp%js - 1) chn%fwd(4,i,j) = chn%fwd(4,i,j) * opening_release(g, s, i, j, i+1, j)
      if (j >= g%ny) cycle
      chn%fwd(2,i,j) = chn%fwd(2,i,j) * opening_release(g, s, i, j, i, j+1)
      if (i >= g%nx) cycle
      chn%fwd(1,i,j) = chn%fwd(1,i,j) * opening_release(g, s, i, j, i+1, j+1)
      chn%fwd(3,i,j) = chn%fwd(3,i,j) * opening_release(g, s, i, j+1, i+1, j)
    end do
  end do
  !$omp end parallel do

  if (.not. bcs%have_neumann) return
  do j = jlo, jhi
    if (.not. breach_near(j)) cycle
    ist = 1
    if (j /= 1 .and. j /= g%ny) ist = max(g%nx - 1, 1)     ! 南北の辺の行のほかは、東西の端のセルだけ
    do i = 1, g%nx, ist
      if (.not. is_channel(g, i, j)) cycle
      do k = 2, 7                                           ! 軸の向き(2・4・5・7)だけ
        if (din(k) /= 0 .and. djn(k) /= 0) cycle
        if (din(k) /= 0 .and. j < dcp%js - 1) cycle         ! 成分 4 は行 js−1 から(build_fwd と同じ)
        in = i + din(k)
        jn = j + djn(k)
        if (in >= 1 .and. in <= g%nx .and. jn >= 1 .and. jn <= g%ny) cycle
        call bound_opening(g, i, j, k, in, jn, f0, wall)
        if (f0 <= 1.0) cycle
        call bound_opening(g, i, j, k, in, jn, f1, wall, s)
        chn%fwd(ke(k),i+die(k),j+dje(k)) = chn%fwd(ke(k),i+die(k),j+dje(k)) * (f1 / f0)
      end do
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! エッジの行 j の近くに破堤サイトがあって、河道どうしのエッジの開口補正を戻しうるか(release_breach_fwd が行ごとに呼ぶ。§226)
!   行 j のエッジの両端は行 j・j+1 で、斜め先は行 j−1〜j+2。サイトの河道セルは、そのどれかの行にある
!----------------------------------------------------------------------
pure function breach_near(j) result(res)
  integer, intent(in) :: j
  logical :: res
  integer :: jr
  res = .false.
  if (.not. chn%have_breach .or. chn%br_flow <= 0 .or. .not. chn%have_bopen) return
  do jr = max(j - 1, lbound(chn%ibr0,1)), min(j + 2, ubound(chn%ibr0,1))
    if (chn%ibr1(jr) >= chn%ibr0(jr)) res = .true.
  end do
end function


!----------------------------------------------------------------------
! 河道セル (ic,jc) から見て堤防壁の向こうの斜め先 (il,jl) への通り道のうち、全壊した破堤口として開いた割合(0〜1)。
! 静的な開口補正を戻す割合(opening_release)と、斜め先の地盤による塞がりを数える割合(sblk)に使う。§226
!   河道幅のセル(wfrac < 1)では 0: 河道に沿う流れはセル内の河道の幅で流れ、破堤しても広がらないので、戻さない。
!   bnd は、(il,jl) が枠外の斜め先の鏡像のとき真(breach_share と同じ)
!----------------------------------------------------------------------
pure module function opening_share(g, s, ic, jc, il, jl, bnd) result(w)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: ic, jc, il, jl
  logical, intent(in), optional :: bnd
  real :: w
  w = 0.0
  if (chn%have_width) then
    if (chn%wfrac(ic,jc) < 1.0) return
  end if
  w = breach_share(g, s, ic, jc, il, jl, bnd)
end function


!----------------------------------------------------------------------
! 全壊した破堤口のそばで、静的な開口補正 frw(build_channel_frw)を戻す係数(f_br_flow = 1。§226)
!   frw は、初期化時の壁の有無で、塞がれた斜めの通過幅を、河道どうしのエッジ (ia,ja)-(ib,jb) へ振り替えてある。壁が
!   全壊すると斜めのエッジも水を通すので、そのままでは同じ通過幅を二重に数える。振り替えの件数(両端のセルから見た
!   塞がりの平均)から、開いた割合(opening_share)を引いた振り替えとの比を返す。動的な係数 fwd に掛ける
!   ので、水の流量・セルの平均の流速・土砂の流束のどれにも同じに効く。振り替えの量は nblk・nblk_y・diag_reassign と
!   同じ。全部開けば、堤防のない計算と同じ通過幅になる
!----------------------------------------------------------------------
pure function opening_release(g, s, ia, ja, ib, jb) result(w)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer, intent(in) :: ia, ja, ib, jb
  real :: w
  real :: a, b                    ! 振り替えのないときの通過幅、塞がり 1 件あたりに振り替える幅
  real :: nst, rel                ! 振り替えた件数(両端の平均)、そのうち開いた分
  integer :: n, ic, jc
  integer :: id(4), jd(4)         ! 斜め先(エッジの向きの、横のセル): 1・2 は (ia,ja) から、3・4 は (ib,jb) から見る
  w = 1.0
  if (.not. is_channel(g, ia, ja) .or. .not. is_channel(g, ib, jb)) return
  if (ja == jb) then
    a = geo%lpy
    b = geo%ldy
    id = [ib, ib, ia, ia]
    jd = [ja-1, ja+1, ja-1, ja+1]
  else if (ia == ib) then
    a = geo%lpx
    b = geo%ldx
    id = [ia-1, ia+1, ia-1, ia+1]
    jd = [jb, jb, ja, ja]
  else
    a = geo%l8(1)
    if (a <= 0.0) return          ! 4 近傍(p_diagratio = 0)
    b = (g%dx * g%dy / sqrt(g%dx**2 + g%dy**2) - a) / 2
    id = [ib, ia, ib, ia]
    jd = [ja, jb, ja, jb]
  end if
  nst = 0.0
  rel = 0.0
  do n = 1, 4
    ic = merge(ia, ib, n <= 2)
    jc = merge(ja, jb, n <= 2)
    if (.not. blocked(g, ic, jc, id(n), jd(n))) cycle
    nst = nst + 0.5
    rel = rel + 0.5 * opening_share(g, s, ic, jc, id(n), jd(n))
  end do
  if (rel > 0.0) w = (a + (nst - rel) * b) / (a + nst * b)
end function

end submodule
