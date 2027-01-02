submodule(m_swflow_enc) m_swflow_enc_diff
  use m_state, only : t_state
  use m_parallel, only : dcp, par_info   ! 親経由のホスト結合は nvfortran バグ回避のため直接 use
  implicit none

  ! 拡散項の設計(developer.md §20)
  !   セル中心の拡散項は「2点勾配のエッジフラックスをセル面積で発散」する
  !   有限体積形で評価する(変係数の保存形 ∇·(ν∇u)):
  !     ∇·(ν∇f)|(i,j) ≒ (1/(dx·dy)) Σ_k l8(k)·ν_e·(f_k − f_0)/w8dr(k)
  !     (ν_e = 両セルの ν の算術平均)
  !   既存の通過幅 l8 と距離 w8dr の組は、任意の p_diagratio・dx≠dy で
  !   fxx, fyy の係数が厳密に 1、fxy と奇数次が 0 になる(整合な9点
  !   ラプラシアン。証明は §20)。全重み非負なので離散最大値原理も成立。
  !   勾配(get_diff)と違い再正規化はしない: 欠けたエッジ=そのエッジの
  !   拡散フラックスがゼロ(no-flux 閉鎖)が物理的に正しい。欠けるのは、
  !   無効・移動限界未満の近傍へのエッジと、仮想壁面(河道の堤防・海岸堤防・
  !   水田の畦畔)のエッジ(mixing_wall。水位によらない。§224)。
  !   渦動粘性 ν のモデル(f_diffusion_term):
  !     1: 定数 ν = p_diffusion_nu(init で場を埋め、以後静的)
  !     2: ゼロ方程式 ν = ν0 + α·u*·h(毎ステップ更新。u* は Manning 則
  !        から u* = √g·n·|V|·h^(-1/6)、α = p_diffusion_alpha、
  !        ν0 = p_diffusion_nu はバックグラウンド粘性)。
  !        陽解法の安定上界 nu_max でセルごとにクランプする
  !   砕波域の渦粘性(nh_break_visc > 0。plan §15): 親の nh_nub(前ステップの
  !   nh_project が書いて halo 交換済み)を ν に加える。f_diffusion_term = 0
  !   でも nh_break_visc > 0 なら拡散項を計算する(have_diff)。
  !   沿岸の波浪場の砕波による水平混合(wf_break_visc > 0。§90): 波浪場が更新ごとに
  !   書く ν_w = M h (D/ρ)^(1/3)(s%wvnub。帯±ハロ)を diff_wave_visc が ν に加えて
  !   拡散を求め直す(diff_prepare の後に親が呼ぶ)。
  ! 私有状態 t_enc_diff / td_mod は親モジュールに置く(§13 の様式。文脈の付け替えの対象)
  !
  ! 段波の先頭だけに働く人工粘性(f_bore_visc = 1。§283)もここに置く(bore_visc・bore_edge)。上の拡散項とは独立で、
  ! f_diffusion_term = 0 でも働く。状態(Q と 1 つ前のステップの水深)は t_enc_status の成分

contains
!----------------------------------------------------------------------
! 拡散項の内部場の確保と安定条件の検査
!----------------------------------------------------------------------
module subroutine diff_init(p, g)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  integer :: k
  character(len=256) :: msg

  if (.not. opt%have_diff) return
  allocate(td_mod%td(1:2, dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  allocate(td_mod%nu(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)
  forall(k=1:8) td_mod%wd8(k) = geo%l8(k) / (geo%w8dr(k) * g%dx * g%dy)

  ! 陽解法の安定上界(Gershgorin による目安): dt ≦ 1/(ν·Σ_k wd8(k))
  td_mod%nu_max = 1.0 / (p%dt * sum(td_mod%wd8(1:8)))
  td_mod%cnu = opt%p_diffusion_alpha * sqrt(p%gg)

  if (opt%f_diffusion_term == 1) then
    ! 定数モデル: ν 場は静的(ハロ行を含む全確保範囲を埋める)
    td_mod%nu(:,:) = opt%p_diffusion_nu
    if (opt%p_diffusion_nu > td_mod%nu_max) then
      write(msg, '(a,g0.4,a,g0.4,a)') &
        "list_enc: p_diffusion_nu=", opt%p_diffusion_nu, &
        " exceeds the diffusion stability limit ", td_mod%nu_max, " (m2/s)"
      call par_info(trim(msg))
    end if
  end if
end subroutine


!----------------------------------------------------------------------
! 拡散項の内部場を計算
!----------------------------------------------------------------------
module subroutine diff_prepare(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s

  integer :: i, j
  logical :: any_clamp, walls
  real, parameter :: r56 = 5.0 / 6.0
  character(len=256) :: msg

  if (.not. opt%have_diff) return

  ! ゼロ方程式モデル: ν 場を毎ステップ更新する
  !   td の計算はセル±1近傍の ν を読むため、ν はハロ幅2まで構築する
  !   (rn は帯+ハロ2、h/vv は交換幅2で手元にある=追加のハロ交換なし)
  if (opt%f_diffusion_term == 2) then
    any_clamp = .false.
    !$omp parallel do schedule(dynamic) private(i, j) reduction(.or.:any_clamp) &
    !$omp   default(none) shared(dcp, g, td_mod, s, p, opt)
    do j = max(dcp%jw1, dcp%js - 2), min(dcp%jw2, dcp%je + 2)
      do i = g%wx(1,j), g%wx(2,j)
        ! 乾湿遷移で前ステップの値が残らないよう毎回クリアする
        td_mod%nu(i,j) = 0
        if (g%x(i,j) <= 0) cycle
        if (g%sw(i,j) > 0) cycle
        if (s%h(i,j) < p%dd) cycle
        ! ν = ν0 + α·u*·h = ν0 + α·√g·n·|V|·h^(5/6)
        td_mod%nu(i,j) = opt%p_diffusion_nu &
                       + td_mod%cnu * g%rn(i,j) * s%vv(i,j) * s%h(i,j)**r56
        ! 陽解法の安定上界でクランプする(発動は極端な条件のみ)
        if (td_mod%nu(i,j) > td_mod%nu_max) then
          td_mod%nu(i,j) = td_mod%nu_max
          any_clamp = .true.
        end if
      end do
    end do
    !$omp end parallel do
  end if

  ! 砕波域の渦粘性 ν_b を加える(ν = ν_model + ν_b。定数モデルは静的な ν 場を
  ! 毎ステップ基底値から作り直す。範囲は td の近傍 ±1 が読むハロ 2 まで)
  if (nhp%nh_break_visc > 0.0) then
    if (opt%f_diffusion_term /= 2) any_clamp = .false.
    !$omp parallel do schedule(dynamic) private(i, j) reduction(.or.:any_clamp) &
    !$omp   default(none) shared(dcp, g, opt, td_mod, nhp)
    do j = max(dcp%jw1, dcp%js - 2), min(dcp%jw2, dcp%je + 2)
      do i = g%wx(1,j), g%wx(2,j)
        if (opt%f_diffusion_term == 1) td_mod%nu(i,j) = opt%p_diffusion_nu
        if (opt%f_diffusion_term == 0) td_mod%nu(i,j) = 0
        if (nhp%nh_nub(i,j) <= 0.0) cycle
        td_mod%nu(i,j) = td_mod%nu(i,j) + nhp%nh_nub(i,j)
        if (td_mod%nu(i,j) > td_mod%nu_max) then
          td_mod%nu(i,j) = td_mod%nu_max
          any_clamp = .true.
        end if
      end do
    end do
    !$omp end parallel do
  end if

  if (opt%f_diffusion_term == 2 .or. nhp%nh_break_visc > 0.0) then
    if (any_clamp .and. .not. td_mod%clamp_warned) then
      write(msg, '(a,g0.4,a)') &
        "swflow: diffusion eddy viscosity clamped to the stability limit ", td_mod%nu_max, &
        " (m2/s), further occurrences are not reported"
      call par_info(trim(msg))
      td_mod%clamp_warned = .true.
    end if
  end if

  walls = chn%have_vwall .or. chn%have_pwall      ! 仮想壁面のある計算か(§224)
  !$omp parallel do schedule(dynamic) private(i, j) &
  !$omp   default(none) shared(dcp, g, td_mod, s, p, walls)
  ! 全域窓の端でのみ1行縮める(dcp%js+1 とはしないこと)。
  ! td はハロ行 js-1/je+1 でも再計算する(taxy と同じ案A。ステンシル
  ! 幅1なので u,v の交換幅2の内側に収まり、追加のハロ交換は不要)
  do j = max(dcp%js - 1, dcp%jw1 + 1), min(dcp%je + 1, dcp%jw2 - 1)
    do i = g%wx(1,j)+1, g%wx(2,j)-1
      ! 乾湿遷移で前ステップの値が残らないよう毎回クリアする
      td_mod%td(1:2,i,j) = 0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) < p%dd) cycle
      call get_diffusion(g, s, td_mod%nu, p%dd, td_mod%wd8, walls, &
                         i, j, td_mod%td(1,i,j), td_mod%td(2,i,j))
    end do
  end do
  !$omp end parallel do

end subroutine


!----------------------------------------------------------------------
! 側方 Neumann の辺に接するセルの拡散項(§90。diff_prepare の後に親が呼ぶ)
!   diff_prepare の主ループは、窓の端を 1 行・1 列縮める定型(§11)のため格子の枠に接する
!   セルを計算しない(0 のまま)。側方 Neumann の辺は「外に同じ地形・流れが続く」扱いなので、
!   その辺に接するセルも、枠外の近傍を鏡像セル(bc_neumann_cell)に置き換えて get_diffusion と
!   同じ式で求める(勾配 0)。0 のままだと岸沿いに一様な沿岸流でも辺の行だけ拡散が欠けて
!   一様性が崩れ、流入側の辺から発散した(段 W2 の側方 Neumann と拡散項の併用。§90.12)。
!   側方 Neumann の辺に接しない枠のセル(他の境界型の辺)は従来どおり 0。主ループとは
!   扱うセルが重ならない。主ループと同じく帯±1 行を冗長に計算する(鏡像は帯±2 行の中)。
!   diff_prepare は変えずに別の手続きにしてある(reference が -Ofast のビルドの値だったときに、
!   diff_prepare の中で呼ぶと、側方 Neumann のない拡散項の計算(test/diffusion)が最終桁で
!   ずれたため。既定のビルドの reference(§169)では、この理由はもう当たらない。§171.4)
!----------------------------------------------------------------------
module subroutine diff_neumann(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, k, in, jn, im, jm
  logical :: ok, edge, walls
  real :: wnu, tdx, tdy
  walls = chn%have_vwall .or. chn%have_pwall      ! 仮想壁面のある計算か(§224)
  !$omp parallel do schedule(dynamic) private(i, j, k, in, jn, im, jm, ok, edge, wnu, tdx, tdy) &
  !$omp   default(none) shared(dcp, g, td_mod, s, p, walls)
  do j = max(dcp%js - 1, dcp%jw1), min(dcp%je + 1, dcp%jw2)
    do i = g%wx(1,j), g%wx(2,j)
      if (i > 1 .and. i < dcp%nx_g .and. j > 1 .and. j < dcp%ny_g) cycle   ! 格子の辺に接しない
      td_mod%td(1:2,i,j) = 0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) < p%dd) cycle
      edge = .false.
      tdx = 0
      tdy = 0
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        im = in
        jm = jn
        if (in < 1 .or. in > dcp%nx_g .or. jn < 1 .or. jn > dcp%ny_g) then
          call bc_neumann_cell(in, jn, ok, im, jm)
          if (.not. ok) cycle
          edge = .true.
        end if
        if (g%x(im,jm) <= 0) cycle
        if (s%h(im,jm) < p%dd) cycle
        ! 仮想壁面のエッジは欠落させる。辺を横切る壁は、辺の外へ直角に続く(鏡像のセルとの間の壁で判定。§220)
        if (walls) then
          if (mixing_wall(g, s, i, j, k, im, jm)) cycle
        end if
        wnu = td_mod%wd8(k) * (td_mod%nu(i,j) + td_mod%nu(im,jm)) / 2
        tdx = tdx + wnu * (s%u(im,jm) - s%u(i,j))
        tdy = tdy + wnu * (s%v(im,jm) - s%v(i,j))
      end do
      if (.not. edge) cycle
      td_mod%td(1,i,j) = tdx
      td_mod%td(2,i,j) = tdy
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 沿岸の波浪場の砕波による水平混合(wf_break_visc > 0。§90。diff_prepare の後に親が呼ぶ)
!   波浪場が更新ごとに書く ν_w = M h (D/ρ)^(1/3)(s%wvnub。帯±ハロ)を ν に足し、
!   diff_prepare の主ループと同じ範囲・同じ式でセルの拡散を求め直す。定数・なしのモデルの ν は
!   毎ステップ基底値から作り直してから足す(nh_break_visc の塊が作り直したときはその上に足す)。
!   範囲は td の近傍 ±1 が読むハロ 2 まで。diff_prepare を変えず、式も get_diffusion を呼ばずに
!   書く(reference が -Ofast のビルドの値だったときに選んだ形。拡散の手続きの命令列や展開の判断が
!   変わると、波を使わない拡散項の計算が最終桁でずれた。§90.12。既定のビルドの reference(§169)
!   では、この理由はもう当たらず、diff_prepare とまとめてよい。§171.4)
!----------------------------------------------------------------------
module subroutine diff_wave_visc(p, g, s)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  integer :: i, j, k, in, jn
  logical :: rebase, wclamp, walls
  real :: wnu, tdx, tdy
  character(len=256) :: msg

  rebase = (nhp%nh_break_visc <= 0.0)
  wclamp = .false.
  !$omp parallel do schedule(dynamic) private(i, j) reduction(.or.:wclamp) &
  !$omp   default(none) shared(dcp, g, rebase, opt, td_mod, s)
  do j = max(dcp%jw1, dcp%js - 2), min(dcp%jw2, dcp%je + 2)
    do i = g%wx(1,j), g%wx(2,j)
      if (rebase) then
        if (opt%f_diffusion_term == 1) td_mod%nu(i,j) = opt%p_diffusion_nu
        if (opt%f_diffusion_term == 0) td_mod%nu(i,j) = 0
      end if
      if (s%wvnub(i,j) <= 0.0) cycle
      td_mod%nu(i,j) = td_mod%nu(i,j) + s%wvnub(i,j)
      if (td_mod%nu(i,j) > td_mod%nu_max) then
        td_mod%nu(i,j) = td_mod%nu_max
        wclamp = .true.
      end if
    end do
  end do
  !$omp end parallel do
  if (wclamp .and. .not. td_mod%clamp_warned) then
    write(msg, '(a,g0.4,a)') &
      "swflow: diffusion eddy viscosity clamped to the stability limit ", td_mod%nu_max, &
      " (m2/s), further occurrences are not reported"
    call par_info(trim(msg))
    td_mod%clamp_warned = .true.
  end if

  ! セルの拡散を求め直す(diff_prepare の主ループと同じ範囲・同じ式)
  walls = chn%have_vwall .or. chn%have_pwall      ! 仮想壁面のある計算か(§224)
  !$omp parallel do schedule(dynamic) private(i, j, k, in, jn, wnu, tdx, tdy) &
  !$omp   default(none) shared(dcp, g, td_mod, s, p, walls)
  do j = max(dcp%js - 1, dcp%jw1 + 1), min(dcp%je + 1, dcp%jw2 - 1)
    do i = g%wx(1,j)+1, g%wx(2,j)-1
      td_mod%td(1:2,i,j) = 0
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      if (s%h(i,j) < p%dd) cycle
      tdx = 0
      tdy = 0
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) cycle
        if (s%h(in,jn) < p%dd) cycle
        if (walls) then
          if (mixing_wall(g, s, i, j, k, in, jn)) cycle
        end if
        wnu = td_mod%wd8(k) * (td_mod%nu(i,j) + td_mod%nu(in,jn)) / 2
        tdx = tdx + wnu * (s%u(in,jn) - s%u(i,j))
        tdy = tdy + wnu * (s%v(in,jn) - s%v(i,j))
      end do
      td_mod%td(1,i,j) = tdx
      td_mod%td(2,i,j) = tdy
    end do
  end do
  !$omp end parallel do
end subroutine


!----------------------------------------------------------------------
! 段波の先頭だけに働く人工粘性: セルの量 Q を作る(f_bore_visc = 1。§283)
!   移流項とエッジ水深の風上化が与える数値粘性は流速の大きさに比例し、圧力項と連続式は中央差分なので、段波の先頭で
!   流れの向きが変わると、そこに粘性がなく、計算上の尖りが立つ(§283.2)。そこで、衝撃波の計算の人工粘性(von Neumann &
!   Richtmyer 1950)にならい、セルに、圧力と同じ形の量 Q を置いて、隣のセルとの差でエッジの流れを押す(bore_edge):
!     Q = h ν (−∇·u)          水深が増えていて(∂h/∂t > 0)、流れが集まっている(∇·u < 0)セルだけ。ほかは 0
!     ν = c A (∂h/∂t)/h        A = Δx Δy、c = p_bore_visc
!   - 流れに乗って見ると、水深の増える割合 (1/h) Dh/Dt は −∇·u なので、段波の中では Q = c h A (∇·u)^2 に近く、人工粘性の
!     2 次の項と同じ大きさになる。∂h/∂t(格子に止まって見た増えかた)を掛けるので、定常の流れ(跳水・段落ち・合流)では 0。
!     この組み合わせは ENCflow 独自
!   - ∂h/∂t は、1 つ前のステップの頭の水深 sx%hp との差。流量の収支から求めると、幅のある河道の定常の流れで 0 にならず、
!     水深がずれる(§283.8)
!   - ∇·u は、時刻 n のエッジの流速から、連続式と同じ通過幅・開口の比・河道の平面積率で求める(家屋の空隙率は、流量の
!     通過率と打ち消し合うので掛けない)
!   - 乾いた低い隣へ進む前縁のセル(隣が dd 未満で、その地盤が自分の水面より低く、間に仮想壁面がない)には置かない。
!     前縁の進みは、乾いた床の規則(f_dry_head_cap など)が決める
!   - 陽解法の安定: 前進・後退の積分に粘性を足したときの条件 a + 2 b <= 4(a = Δt²(|V| + √(gh))² λ、b = ν Δt λ、
!     λ は離散化した −∇² の最大の固有値)の、半分までに ν を抑える(エッジの平均の水深は、セルの水深の半分まで小さく
!     なりうるため)。クーラン数が大きいほど ν の上限が下がり、尖りが残る。λ は、ENC の 8 近傍の重みでは、波数の 4 隅の
!     どれかで最大になり、max(4/Δx², 4/Δy², 4(c_x + c_y))(c_x・c_y は軸の向きのエッジの l8/(w8dr Δx Δy))
!   行 js−1..je+1 を各ランクが自分で計算する(読むのは、交換済みの h・z・vv・uv と、確保範囲の全行で持つ hp)ので、通信は
!   要らない。時間中心(time_center)が sx%hp を今の水深に書き換える前に呼ぶ
!----------------------------------------------------------------------
module subroutine bore_visc(p, g, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j, k, in, jn, ie, je
  real :: h, rate, conv, fw, nu, numax, area, lam
  logical :: front, walls
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]

  area = g%dx * g%dy
  lam = max(4.0 / g%dx**2, 4.0 / g%dy**2, 4.0 * (geo%l8(4) / geo%w8dr(4) + geo%l8(2) / geo%w8dr(2)) / area)
  walls = chn%have_vwall .or. chn%have_pwall      ! 仮想壁面のある計算か

  !$omp parallel do schedule(dynamic) private(i, j, k, in, jn, ie, je, h, rate, conv, fw, nu, numax, front) &
  !$omp   default(none) shared(dcp, g, s, sx, p, opt, geo, chn, bcs, area, lam, walls)
  do j = max(dcp%jw1, dcp%js - 1), min(dcp%jw2, dcp%je + 1)
    do i = g%wx(1,j), g%wx(2,j)
      sx%qbv(i,j) = 0.0
      if (.not. sx%hp_ok) cycle
      if (g%x(i,j) <= 0) cycle
      if (g%sw(i,j) > 0) cycle
      h = s%h(i,j)
      if (h < p%dd) cycle
      rate = (h - sx%hp(i,j)) / (h * p%dt)        ! 水深の増える割合 (∂h/∂t)/h (1/s)
      if (rate <= 0.0) cycle
      conv = 0.0
      front = .false.
      do k = 1, 8
        if (geo%skip8(k)) cycle
        in = i + din(k)
        jn = j + djn(k)
        ie = i + die(k)
        je = j + dje(k)
        if (g%x(in,jn) <= 0) then
          ! 開いた辺の境界面は連続式(continuous)と同様に数える
          if (.not. bcs%have_open_bc) cycle
          if (.not. bc_open_face(in, jn)) cycle
        end if
        fw = 1.0
        if (chn%have_frw) fw = chn%frw(ke(k),ie,je)
        if (chn%have_fwd) fw = fw * chn%fwd(ke(k),ie,je)
        if (fw <= 0.0) cycle                      ! 閉じた辺
        if (g%x(in,jn) > 0) then
          if (s%h(in,jn) < p%dd .and. s%z(in,jn) < s%z(i,j) + h) then
            front = .true.
            if (walls) front = .not. mixing_wall(g, s, i, j, k, in, jn)
            if (front) exit
          end if
        end if
        conv = conv - sign_e(k) * sx%uv(ke(k),ie,je) * geo%mn2dh(k) * fw
      end do
      if (front .or. conv <= 0.0) cycle
      if (chn%have_width) conv = conv / chn%wfrac(i,j)
      conv = conv / p%dt                          ! −∇·u (1/s)
      numax = max(1.0 - 0.25 * (p%dt * (s%vv(i,j) + sqrt(p%gg * h)))**2 * lam, 0.0) / (p%dt * lam)
      nu = min(opt%p_bore_visc * area * rate, numax)
      sx%qbv(i,j) = h * nu * conv
    end do
  end do
  !$omp end parallel do

  ! 今の水深を、次のステップのために控える(時間中心が有効なら、time_center が書き換える)
  if (opt%f_time_center == 0) then
    !$omp parallel do schedule(static) private(i, j) default(none) shared(dcp, s, sx)
    do j = dcp%jsh, dcp%jeh
      do i = dcp%ish, dcp%ieh
        sx%hp(i,j) = s%h(i,j)
      end do
    end do
    !$omp end parallel do
  end if
  sx%hp_ok = .true.
end subroutine


!----------------------------------------------------------------------
! k 番目のエッジに働く、段波の先頭の人工粘性の加速度 −(Q_n − Q_c)/(h̄ L_k)(中心セルから近傍セルに向かい正。§283)
!   側方 Neumann の境界面では、(in, jn) に鏡像セルを渡す
!----------------------------------------------------------------------
pure module function bore_edge(p, s, sx, i, j, k, in, jn) result(ab)
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  type(t_enc_status), intent(in) :: sx
  integer, intent(in) :: i, j, k, in, jn
  real :: ab
  ab = -(sx%qbv(in,jn) - sx%qbv(i,j)) / (max((s%h(i,j) + s%h(in,jn)) / 2, p%dd) * geo%w8dr(k))
end function


!----------------------------------------------------------------------
! k番目の境界上の拡散項を計算(両側セル平均の法線投影。移流項と同型)
!----------------------------------------------------------------------
module function diff_edge(i, j, k, in, jn) result(td_e)
  integer, intent(in) :: i, j, k, in, jn
  real :: td_e

  real :: tdxe, tdye

  tdxe = (td_mod%td(1,i,j) + td_mod%td(1,in,jn)) / 2  ! 拡散項(x方向, 符合は座標軸方向が正)
  tdye = (td_mod%td(2,i,j) + td_mod%td(2,in,jn)) / 2  ! 拡散項(y方向, 符合は座標軸方向が正)
  td_e = tdxe * geo%n8x(k) + tdye * geo%n8y(k)  ! 拡散項(符合は中心セルから近傍セルに向かい正)
end function


!----------------------------------------------------------------------
! 拡散項用の内部場の破棄
!----------------------------------------------------------------------
module subroutine diff_dispose()
  if (allocated(td_mod%td)) deallocate(td_mod%td)
  if (allocated(td_mod%nu)) deallocate(td_mod%nu)
  td_mod%clamp_warned = .false.
end subroutine


!----------------------------------------------------------------------
! 変数u, vの拡散項 ∇·(ν∇u)(エッジフラックス発散形。ν_e は両セル平均)
!----------------------------------------------------------------------
subroutine get_diffusion(g, s, nu, dd, wd, walls, i, j, tdx, tdy)
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  ! 帯確保の配列を渡すダミーは assumed-shape+下限指定(§12)
  real, intent(in) :: nu(dcp%ish:, dcp%jsh:)
  real, intent(in) :: dd
  real, intent(in) :: wd(1:8)
  logical, intent(in) :: walls                  ! 仮想壁面のある計算か
  integer, intent(in) :: i, j
  real, intent(out) :: tdx, tdy

  real :: wnu
  integer :: in, jn, k

  tdx = 0
  tdy = 0
  do k = 1, 8
    in = i + din(k)
    jn = j + djn(k)
    ! 無効セル・移動限界未満の近傍と、仮想壁面の向こうの近傍は、エッジごと欠落
    ! させる(no-flux 閉鎖。勾配計算と違い残りの重みで再正規化しないこと)
    if (g%x(in,jn) <= 0) cycle
    if (s%h(in,jn) < dd) cycle
    if (walls) then
      if (mixing_wall(g, s, i, j, k, in, jn)) cycle
    end if
    wnu = wd(k) * (nu(i,j) + nu(in,jn)) / 2
    tdx = tdx + wnu * (s%u(in,jn) - s%u(i,j))
    tdy = tdy + wnu * (s%v(in,jn) - s%v(i,j))
  end do

end subroutine


end submodule
