submodule (m_boundary) m_boundary_structure
  ! 内部水理構造物族(§22)の実装分離。
  !   - 共通骨格: 2つのセル集合(取水 cin → 吐口 cout または域外)+
  !     水理則 Q(基準値の純関数)+ 質量保存的な転送
  !   - 状態(t_structure)と公開経路(interface)は親 m_boundary が持つ
  !     (makebdc からの呼び出しと boundary_h の適用が親の型を読むため)
  !   - 本サブモジュール: namelist(fn_structure)の解釈・検証・格納
  !     (init_structure)と、毎ステップの水理則評価(structure_makebdc)
  !   - 適用(転送)は m_swflow_enc_bc の boundary_h の構造物節
  !   - 水理則は手続きポインタ成分 law で切り替える(排他切替の様式)。
  !     現在状態の純関数=履歴状態なし(save/restore 対象外)。内部状態を
  !     持つ種別(ダム貯留・ゲート開度・ヒステリシス)は save 対応と併せて
  !     第2弾(handoff)
  ! 親の private 手続き(interp_series, read_cell_file2)はホスト結合で使う
  ! (手続き本体レベルの単段参照は nvfortran でも解決できる。§13)。
  ! dcp 等の use 経由の名前は nvfortran バグ回避のため submodule 側で
  ! 直接 use する(§13)。補助手続きは contained にしない(§13)
  use, intrinsic :: iso_fortran_env, only : r64 => real64
  use m_parallel, only : par_stop, par_info, is_root, dcp, &
                         par_allreduce_sumr, par_allreduce_maxi, par_sum_rows
  use m_gwflow_conduit, only : t_gwcond, gwflow_conduit_ready, gwflow_conduit_head_of, &
                               gwflow_conduit_cap_of
  use m_util, only : itoa, rtoa, es_out, ftoa_fit
  use m_state, only : wfr_of
  use m_sysdep_util, only : sysdep_mkdir
  use m_fileio, only : fileio_read_matrix
  use list_structure, only : t_list_structure, list_structure_read, &
                             nstmax, nstccmax
  implicit none

  ! サーチャージ水位なしの湖沼(自動線形 HV で dam_hsur 省略、または
  ! 素通し)の Vmax・V_tad 番兵。ramp = (V-0.9vbig)/(0.1vbig) は常に負
  ! → 但し書き不発動、スピル判定 V-vbig も常に負 → 不発動(ゼロ除算や
  ! NaN を作らない有限値であることが要件。lake_plan.md §3.3)
  real, parameter :: vbig = 1.0e30

contains

!----------------------------------------------------------------------
! 内部水理構造物族の初期化(初期化ゾーン2: 全域マスク前提)。
! 有効化は fn_structure の指定の有無。型別グループごとに解釈し、
! b%struct に通し番号で格納する
!----------------------------------------------------------------------
module subroutine init_structure(b, p, g)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_structure) :: list
  integer :: npump, nculv, ndiv, ndam

  if (len_trim(p%fn_structure) <= 0) return

  call list_structure_read(p, list)

  !--- 型別に数えてから一括確保し、通し番号で格納する ---
  npump = count_pump(list)
  nculv = count_culvert(list)
  ndiv = count_diversion(list)
  ndam = count_dam(list)
  b%nstruct = npump + nculv + ndiv + ndam
  if (b%nstruct <= 0) return
  allocate(b%struct(1:b%nstruct))

  !--- 排水ポンプ(&list_struct_pump): 1..npump ---
  call init_pump(b, p, g, list, npump)

  !--- カルバート(&list_struct_culvert): npump+1..npump+nculv ---
  call init_culvert(b, p, g, list, npump, nculv)

  !--- 分水(&list_struct_diversion): npump+nculv+1.. ---
  call init_diversion(b, p, g, list, npump + nculv, ndiv)

  !--- ダム(&list_struct_dam): npump+nculv+ndiv+1.. ---
  call init_dam(b, p, g, list, npump + nculv + ndiv, ndam)

  !--- ポンプ・カルバート・分水の流量の台帳を開く(rank0 のみ。§156) ---
  call open_struct_ledger(b, p)

end subroutine


!----------------------------------------------------------------------
! ポンプ・カルバート・分水の流量の台帳 CSV を開く(rank0 のみ。§156)。
!   1 基 1 ファイルで、result/structures/ の pump0001.csv・culvert0001.csv・
!   diversion0001.csv(番号は namelist の型の中の番号 n)。ダムはダム CSV
!   (result/dams/)を持つので対象外。再開した計算では開き直して再開の時刻から
!   書く(ダム CSV と同じ)。列の意味は m_boundary_struct_record
!----------------------------------------------------------------------
subroutine open_struct_ledger(b, p)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  integer :: ist, un
  character(len=4) :: cun
  character(len=16) :: kname
  character(len=:), allocatable :: fn

  if (.not. is_root) return
  if (.not. any(b%struct(:)%kind /= e_struct_dam)) return
  call sysdep_mkdir(trim(p%dir_result)//"/structures")
  do ist = 1, b%nstruct
    select case (b%struct(ist)%kind)
      case (e_struct_pump)
        kname = "pump"
      case (e_struct_culvert)
        kname = "culvert"
      case (e_struct_diversion)
        kname = "diversion"
      case default
        cycle
    end select
    write(cun, '(i4.4)') b%struct(ist)%num
    fn = trim(p%dir_result)//"/structures/"//trim(kname)//cun//trim(p%outfn_suffix)//".csv"
    open(newunit=un, file=trim(fn), status='replace')
    write(un, '("# ",a," number =,",i3)') trim(kname), b%struct(ist)%num
    write(un, '("# cells in =,",i4,", cells out =,",i4)') b%struct(ist)%ncin, b%struct(ist)%ncout
    write(un, '("# Q = mean discharge since the previous line, V = cumulative volume since the start ", &
              &"of this run (both signed: + = in -> out), Qtarget = target discharge of the last step, ", &
              &"ref_in / ref_out = reference values of the representative cells")')
    write(un, '("# t(hour), t(min), Q(m3/s), V(m3), Qtarget(m3/s), ref_in(m), ref_out(m)")')
    b%struct(ist)%un = un
  end do

end subroutine


!----------------------------------------------------------------------
! 有効なダム数を数える(番号の連続性も検証)
!----------------------------------------------------------------------
function count_dam(list) result(ndam)
  type(t_list_structure), intent(in) :: list
  integer :: ndam
  logical :: active(1:nstmax)
  integer :: id

  ndam = 0
  if (.not. list%present_dam) return
  ! 湖面をラスタ(fn_dam_map)だけで与える湖沼も、運転・水位の
  ! パラメータのいずれかは必ず namelist に持つ(水位固定湖沼でも
  ! dam_h_init が必須)ため、ここの検出で数え漏れは生じない
  do id = 1, nstmax
    active(id) = (list%dam_in_cell(1,1,id) > -9999) &
                 .or. (list%dam_hv(1,1,id) > -9998.0) &
                 .or. (len_trim(list%fn_dam_in_cell(id)) > 0) &
                 .or. (list%f_dam_mode(id) > 0) &
                 .or. (list%dam_hmin(id) > -9998.0) &
                 .or. (list%dam_h_init(id) > -9998.0) &
                 .or. (list%dam_out_cell(1,1,id) > -9999) &
                 .or. (len_trim(list%fn_dam_out_cell(id)) > 0) &
                 .or. (list%dam_lake(id) > 0)
  end do
  ndam = count(active)
  if (ndam <= 0) return
  if (.not. all(active(1:ndam))) then
    call par_stop("list_struct_dam: dam numbers must be consecutive from 1")
  end if

end function


!----------------------------------------------------------------------
! 有効なポンプ数を数える(番号の連続性も検証)
!----------------------------------------------------------------------
function count_pump(list) result(npump)
  type(t_list_structure), intent(in) :: list
  integer :: npump
  logical :: active(1:nstmax)
  integer :: ip

  npump = 0
  if (.not. list%present_pump) return
  do ip = 1, nstmax
    active(ip) = (list%pump_in_cell(1,1,ip) > -9999) &
                 .or. (list%pump_q0(ip) > -9998.0) &
                 .or. (list%pump_rule(1,1,ip) > -9999) &
                 .or. (len_trim(list%fn_pump_in_cell(ip)) > 0)
  end do
  npump = count(active)
  if (npump <= 0) return
  if (.not. all(active(1:npump))) then
    call par_stop("list_struct_pump: pump numbers must be consecutive from 1")
  end if

end function


!----------------------------------------------------------------------
! 有効なカルバート数を数える(番号の連続性も検証)
!----------------------------------------------------------------------
function count_culvert(list) result(nculv)
  type(t_list_structure), intent(in) :: list
  integer :: nculv
  logical :: active(1:nstmax)
  integer :: ic

  nculv = 0
  if (.not. list%present_culvert) return
  do ic = 1, nstmax
    active(ic) = (list%culv_in_cell(1,1,ic) > -9999) &
                 .or. (list%culv_width(ic) > -9998.0) &
                 .or. (len_trim(list%fn_culv_in_cell(ic)) > 0)
  end do
  nculv = count(active)
  if (nculv <= 0) return
  if (.not. all(active(1:nculv))) then
    call par_stop("list_struct_culvert: culvert numbers must be consecutive from 1")
  end if

end function


!----------------------------------------------------------------------
! 有効な分水数を数える(番号の連続性も検証)
!----------------------------------------------------------------------
function count_diversion(list) result(ndiv)
  type(t_list_structure), intent(in) :: list
  integer :: ndiv
  logical :: active(1:nstmax)
  integer :: id

  ndiv = 0
  if (.not. list%present_diversion) return
  do id = 1, nstmax
    active(id) = (list%div_in_cell(1,1,id) > -9999) &
                 .or. (list%div_q0(id) > -9998.0) &
                 .or. (list%div_rule(1,1,id) > -9999) &
                 .or. (len_trim(list%fn_div_in_cell(id)) > 0)
  end do
  ndiv = count(active)
  if (ndiv <= 0) return
  if (.not. all(active(1:ndiv))) then
    call par_stop("list_struct_diversion: diversion numbers must be consecutive from 1")
  end if

end function


!----------------------------------------------------------------------
! 各内部水理構造物の現時刻の目標流量を水理則から決める(毎ステップ、
! makebdc から呼ばれる)。
!   基準値(代表セル=各セル群の先頭)は所有ランクだけが読めるため、
!   「所有ランクのみ非ゼロ+総和 allreduce」で全ランクに共有する(§11。
!   collective は nstruct が namelist 由来で全ランク同一のため安全)。
!   評価はステップ開始時点の状態(s%h)による(他族の時系列と同じ時相)。
!   流入口の集積流木(culv_jam = 1 のカルバート。§50.8): セル群の集積流木 s%wj の
!   実材積を、セルごとの値として同じ refs の末尾に載せて共有する(各セルの値は所有ランク
!   だけが非ゼロなので和は厳密。合計は全ランクが同じ並びで足す = ランク数によらない)。
!   水位の高い側のセル群の実材積 V_j から損失係数 C_A = 2 κ0 V_j/(B D) を作り、流量則に渡す。
!   集積の抵抗が無効(s%dw_jam = .false.)か culv_jam = 0 なら C_A = 0 で、従来と同じ
!----------------------------------------------------------------------
module subroutine structure_makebdc(b, p, g, s, gwc)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(in) :: s
  type(t_gwcond), intent(in) :: gwc
  real, allocatable :: refs(:)
  real :: deta, qcap, ca, vj
  integer :: ist, i, j, k, njc, ofs, ngt, kg

  ! 管路取水ポンプの遅延検査(f_gwconduit の有効性と取水セルの管路有無。
  ! boundary init は gwflow init より先のためここで 1 回だけ行う)
  if (.not. b%pump_src_checked) then
    call check_pump_src(b, gwc)
    b%pump_src_checked = .true.
  end if

  ! refs(2*ist-1) = 取水(上流)側代表セル、refs(2*ist) = 吐口(下流)側
  ! 代表セルの基準値。値の意味は種別ごと(ポンプ: f_ref に従う片側のみ、
  ! カルバート: 両側の水位η)
  !   末尾(2*nstruct+1 以降)は、流入口の集積流木を読むカルバートのセルごとの実材積
  !   (取水側のセル群、吐口側のセル群の順。該当がなければ長さは従来と同じ)
  njc = 0
  if (s%dw_jam) then
    do ist = 1, b%nstruct
      if (b%struct(ist)%jam == 1) njc = njc + b%struct(ist)%ncin + b%struct(ist)%ncout
    end do
  end if
  ! さらに末尾(2*nstruct+njc+1 以降)は、開度ルールの基準セルを指定したカルバート(culv_gate_ref = 2。§156.7)の
  ! 基準セルの水位η(構造物の順。該当がなければ長さは従来と同じ)
  ngt = 0
  do ist = 1, b%nstruct
    if (gate_at_cell(b%struct(ist))) ngt = ngt + 1
  end do
  allocate(refs(1:2*b%nstruct+njc+ngt), source = 0.0)
  if (njc > 0) then
    ofs = 2 * b%nstruct
    do ist = 1, b%nstruct
      if (b%struct(ist)%jam /= 1) cycle
      do k = 1, b%struct(ist)%ncin + b%struct(ist)%ncout
        if (k <= b%struct(ist)%ncin) then
          i = b%struct(ist)%cin(1,k)
          j = b%struct(ist)%cin(2,k)
        else
          i = b%struct(ist)%cout(1,k-b%struct(ist)%ncin)
          j = b%struct(ist)%cout(2,k-b%struct(ist)%ncin)
        end if
        if (j >= dcp%js .and. j <= dcp%je) then
          refs(ofs+k) = s%wj(i,j) * s%gv(i,j) * wfr_of(s, i, j) * g%dx * g%dy
        end if
      end do
      ofs = ofs + b%struct(ist)%ncin + b%struct(ist)%ncout
    end do
  end if
  do ist = 1, b%nstruct
    i = b%struct(ist)%cin(1,1)
    j = b%struct(ist)%cin(2,1)
    if (j >= dcp%js .and. j <= dcp%je) then
      select case (b%struct(ist)%kind)
        case (e_struct_pump)
          if (b%struct(ist)%src == 1) then
            ! 管路取水(§46.5 (8a)): f_ref=0 は管路水頭(折れ線水頭)、
            ! f_ref=1 は貯留量 hgc (m 柱状) を基準にする
            if (b%struct(ist)%f_ref == 1) then
              refs(2*ist-1) = max(s%hgc(i,j), 0.0)
            else
              refs(2*ist-1) = gwflow_conduit_head_of(gwc, s, i, j)
            end if
          else if (b%struct(ist)%f_ref == 1) then
            ! 水深基準: 代表セルがため池(rscap>0)なら貯留水深 hrs を読む
            ! (前池水深トリガー。地表 h は池が満杯になるまで 0 のため)
            if (g%rscap(i,j) > 0.0) then
              refs(2*ist-1) = max(s%hrs(i,j), 0.0)
            else
              refs(2*ist-1) = max(s%h(i,j), 0.0)
            end if
          else
            refs(2*ist-1) = s%z(i,j) + max(s%h(i,j), 0.0)
          end if
        case (e_struct_culvert, e_struct_diversion)
          refs(2*ist-1) = s%z(i,j) + max(s%h(i,j), 0.0)
      end select
    end if
    ! 下流(送水先)側の基準値: カルバートは常に、分水は送水先ありのみ
    ! (域外分水は refd 不要=0 のまま)
    if (b%struct(ist)%kind == e_struct_culvert &
        .or. (b%struct(ist)%kind == e_struct_diversion .and. b%struct(ist)%ncout > 0)) then
      i = b%struct(ist)%cout(1,1)
      j = b%struct(ist)%cout(2,1)
      if (j >= dcp%js .and. j <= dcp%je) then
        refs(2*ist) = s%z(i,j) + max(s%h(i,j), 0.0)
      end if
    end if
  end do
  if (ngt > 0) then
    kg = 2 * b%nstruct + njc
    do ist = 1, b%nstruct
      if (.not. gate_at_cell(b%struct(ist))) cycle
      kg = kg + 1
      i = b%struct(ist)%gcell(1)
      j = b%struct(ist)%gcell(2)
      if (j >= dcp%js .and. j <= dcp%je) refs(kg) = s%z(i,j) + max(s%h(i,j), 0.0)
    end do
  end if
  call par_allreduce_sumr(refs)
  ofs = 2 * b%nstruct
  kg = 2 * b%nstruct + njc
  do ist = 1, b%nstruct
    ! ダムは law 経路を使わない(評価は boundary_h のダム節 → dam_operate。
    ! q は 0 のままで汎用転送節も素通りする)
    if (b%struct(ist)%kind == e_struct_dam) cycle
    ! 流入口の集積流木の損失係数(§50.8)。水位の高い側のセル群の実材積を、セルの並びの順に足す
    ca = 0.0
    if (njc > 0 .and. b%struct(ist)%jam == 1) then
      vj = 0.0
      if (refs(2*ist-1) >= refs(2*ist)) then
        do k = 1, b%struct(ist)%ncin
          vj = vj + refs(ofs+k)
        end do
      else
        do k = b%struct(ist)%ncin + 1, b%struct(ist)%ncin + b%struct(ist)%ncout
          vj = vj + refs(ofs+k)
        end do
      end if
      ca = 2.0 * s%dw_jamk * vj / b%struct(ist)%geom(12)
      ofs = ofs + b%struct(ist)%ncin + b%struct(ist)%ncout
    end if
    b%struct(ist)%q = b%struct(ist)%law(b%struct(ist)%rule, b%struct(ist)%nrule, &
                                        b%struct(ist)%geom, refs(2*ist-1), refs(2*ist), ca)
    ! 基準セル指定の開度(culv_gate_ref = 2。§156.7): 基準セルの水位は law の引数にないので、law の後
    ! (3 レジーム → フラップの後)に掛ける。0・1 の開度は従来どおり law の中
    if (gate_at_cell(b%struct(ist))) then
      kg = kg + 1
      b%struct(ist)%q = b%struct(ist)%q * interp_series(b%struct(ist)%rule, b%struct(ist)%nrule, refs(kg))
    end if
    ! 流量の台帳に書く基準値(§156。全ランク同値)
    b%struct(ist)%refu = refs(2*ist-1)
    b%struct(ist)%refd = refs(2*ist)
    ! 双方向種別の均衡上限(§22): 1ステップの転送量を、代表水位差の
    ! 半分を埋める体積までに制限する(dt に依らず単調に平衡へ向かい、
    ! 粗い dt での往復振動を防ぐ)。geom(7) = A1 A2/(A1 + A2)(両側の有効平面積
    ! の調和平均の半分 = 水位をそろえる体積/水位差。代表水位と gv のみの近似。§22 の既知の妥協)
    if (b%struct(ist)%kind == e_struct_culvert) then
      deta = refs(2*ist-1) - refs(2*ist)
      qcap = 0.5 * b%struct(ist)%geom(7) * abs(deta) / p%dt
      b%struct(ist)%q = sign(min(abs(b%struct(ist)%q), qcap), b%struct(ist)%q)
    end if
  end do
  deallocate(refs)

end subroutine


!----------------------------------------------------------------------
! 開度ルールの基準をセルで指定したカルバートか(culv_gate_ref = 2 → geom(9) = 2、geom(10) = 1。§156.7)
!----------------------------------------------------------------------
pure logical function gate_at_cell(st)
  type(t_structure), intent(in) :: st
  gate_at_cell = st%kind == e_struct_culvert .and. st%geom(10) > 0.5 .and. st%geom(9) > 1.5
end function


!----------------------------------------------------------------------
! 管路取水ポンプ(f_pump_src=1)の整合検査(最初の makebdc で 1 回。
! f_gwconduit の有効性は全ランク同一の状態フラグで判定(par_stop も
! 全ランク同時)。取水セルの管路有無(cap>0)は帯配列のため所有帯のみ
! 検査する(データ不良の owner 側 par_stop は既存の入力検査と同じ流儀)
!----------------------------------------------------------------------
subroutine check_pump_src(b, gwc)
  type(t_boundary), intent(in) :: b
  type(t_gwcond), intent(in) :: gwc
  integer :: ist, k, i, j

  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_pump) cycle
    if (b%struct(ist)%src /= 1) cycle
    if (.not. gwflow_conduit_ready(gwc)) then
      call par_stop("struct_pump: f_pump_src=1 (conduit intake) requires f_gwconduit=1")
    end if
    do k = 1, b%struct(ist)%ncin
      i = b%struct(ist)%cin(1,k)
      j = b%struct(ist)%cin(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      if (gwflow_conduit_cap_of(gwc, i, j) <= 0.0) then
        call par_stop("struct_pump: conduit intake cell ("//itoa(i)//","//itoa(j) &
                      //") has no conduit (gwc cap=0)")
      end if
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! カルバートの水理則: 対称双方向(水位の高い側を上流として評価し
! 符号を付ける)。3レジーム:
!   無流       : 上流水深 h1 <= 0、または上流水位が下流側敷高以下
!                (登り勾配の管は出口敷高を越えないと通せない)
!   自由水面   : 本間公式(幅 B。堤防越流 §17 と同系)。下流水深比
!                h2/h1 = 2/3 で自由/潜り切替
!   管路(満管): 流入口が水没(h1 >= D)のとき、オリフィス式
!                Qp = cp√Δη' を上限にする。Δη' の下流側は
!                max(下流水位, 出口敷高 + (dc + D)/2)(FHWA HDS-5 の
!                出口制御と同じ。dc = 堰流量に対する矩形断面の限界水深、
!                D で上限)。Q = min(堰, 管路) で連続に接続(浅水では
!                堰支配、深い水没では dc → D で管頂基準に戻り管路容量が
!                上限)。2026-10-12 までは流入口の水没を問わず管頂基準で
!                評価していたため、水位が管頂を超えた直後に Qp が 0 から
!                立ち上がり流量が一時的に落ち込んだ(§22)
! 係数(cw_free/cw_sub/cp)は init_culvert が gg・形状・損失から前計算
! して geom に畳み込み済み(law の引数に p を持たないため)。
! 樋管・樋門のゲート(§22):
!   開度ルール(geom(10)=1): 基準側(geom(9): 0=in/1=out)代表水位の
!   折れ線 rule = (η, 開度0-1) を線形補間した乗率を掛ける(開度は
!   流量の線形乗率の妥協=オリフィス面積の非線形は非表現)。
!   geom(9)=2(culv_gate_ref = 2 = 基準セル指定。§156.7)はここでは掛けず、
!   structure_makebdc が law の後に基準セルの水位で掛ける(law の引数を変えないため)。
!   ゲート無しは乗算自体をスキップ(ゲート無しカルバートとビット同一)。
!   フラップ(geom(8)=1): 逆流(q<0 = out→in)を遮断(無動力の
!   逆流防止弁)。評価順: 3レジーム流量 → ×開度 → フラップ
! 流入口の集積流木(culv_jam = 1。§50.8): 損失係数 ca = C_A = 2 κ0 V_j/(B D) > 0 のとき、
!   堰の流量に (1 + C_A/3)^(−3/2) を掛け、管路の損失の和 Σ = 1 + ce + 2g n²L/R^(4/3)
!   (geom(13))に C_A を足す(culv_q1)。ca = 0 では乗算・加算そのものを飛ばす
!   (集積を読まないカルバートとビット同一)
!----------------------------------------------------------------------
function law_culvert(rule, nrule, geom, refu, refd, ca) result(q)
  real, intent(in) :: rule(:,:)
  integer, intent(in) :: nrule
  real, intent(in) :: geom(:)
  real, intent(in) :: refu, refd
  real, intent(in) :: ca
  real :: q, c

  if (refu >= refd) then
    q = culv_q1(geom(1), geom(2), geom(3), geom(4), geom(5), geom(6), geom(11), refu, refd, ca, geom(13))
  else
    q = -culv_q1(geom(2), geom(1), geom(3), geom(4), geom(5), geom(6), geom(11), refd, refu, ca, geom(13))
  end if
  if (geom(10) > 0.5 .and. geom(9) < 1.5) then
    if (geom(9) > 0.5) then
      c = interp_series(rule, nrule, refd)
    else
      c = interp_series(rule, nrule, refu)
    end if
    q = q * c
  end if
  if (geom(8) > 0.5 .and. q < 0.0) q = 0.0

end function


!----------------------------------------------------------------------
! カルバートの片方向流量(上流水位 eh >= 下流水位 el を仮定)
!   zh/zl: 流入側/流出側の敷高、d: 断面高、
!   cwf/cws: 本間公式の自由/潜り係数(×B×√2g 済)、cp: 管路係数、
!   gbb: g·B²(限界水深 dc = (Q²/gB²)^(1/3) 用)、
!   ca: 流入口の集積流木の損失係数 C_A(0 = なし)、sig: 管路の損失の和 Σ = 1 + ce + 摩擦
!   集積流木の損失(§50.8。導出は独自): 限界流の手前で損失 C_A u_c²/2g が出るとすると、
!   限界水深が H/(1.5 + C_A/2) になり、堰の流量は (1 + C_A/3)^(−3/2) 倍(潜り越流にも同じ
!   倍率を掛ける近似)。満管は損失の和に C_A を足すので、管路係数は √(Σ/(Σ + C_A)) 倍
!----------------------------------------------------------------------
function culv_q1(zh, zl, d, cwf, cws, cp, gbb, eh, el, ca, sig) result(q)
  real, intent(in) :: zh, zl, d, cwf, cws, cp, gbb, eh, el, ca, sig
  real :: q
  real :: h1, h2, detap, qw, dc

  q = 0.0
  h1 = eh - zh
  if (h1 <= 0.0) return
  if (eh <= zl) return             ! 出口敷高以下の水位は通せない(登り勾配)
  h2 = max(el - zh, 0.0)           ! 流入側敷高基準の下流水深
  if (h2 < h1 * (2.0 / 3.0)) then
    qw = cwf * h1 * sqrt(h1)                   ! 自由越流
  else
    qw = cws * h2 * sqrt(h1 - h2)              ! 潜り越流
  end if
  if (ca > 0.0) qw = qw * (1.0 + ca / 3.0)**(-1.5)   ! 流入口の集積流木の損失(§50.8)
  q = qw                                       ! 流入口が水没しなければ堰支配
  if (h1 >= d) then
    ! 流入口が水没: 満管容量を上限にする。出口非水没時の下流水頭は
    ! 出口敷高 + (dc + D)/2(FHWA HDS-5 の出口制御。dc は堰流量に対する
    ! 矩形断面の限界水深で D が上限。満管に近づくと管頂基準に一致)
    dc = min(d, (qw * qw / gbb)**(1.0 / 3.0))
    detap = eh - max(el, zl + 0.5 * (dc + d))
    if (detap > 0.0) then
      if (ca > 0.0) then
        q = min(qw, cp * sqrt(sig / (sig + ca)) * sqrt(detap))
      else
        q = min(qw, cp * sqrt(detap))
      end if
    end if
  end if

end function


!----------------------------------------------------------------------
! 排水ポンプの水理則: 取水側基準値の折れ線(線形補間・範囲外端値)。
! 常に非負(一方向。吐口→取水の逆流はない)
!----------------------------------------------------------------------
function law_pump(rule, nrule, geom, refu, refd, ca) result(q)
  real, intent(in) :: rule(:,:)
  integer, intent(in) :: nrule
  real, intent(in) :: geom(:)
  real, intent(in) :: refu, refd
  real, intent(in) :: ca
  real :: q
  if (size(geom) < 0 .or. refd > huge(refd) .or. ca > huge(ca)) continue  ! 引数未使用の警告を抑制

  q = max(interp_series(rule, nrule, refu), 0.0)

end function


!----------------------------------------------------------------------
! 排水ポンプの解釈・検証・格納(内部水理構造物族の第一号。§22)
!   取水セル群から吐口セル群(未指定なら域外)への強制転送。
!   運転ルールは「一定流量 pump_q0」か「基準水位—流量の折れ線
!   pump_rule」のどちらか一方(排他)。一定流量は1点折れ線に退化させ、
!   実行時は単一経路にする(stage の固定値と同じ流儀)。
!   折れ線は現在状態の純関数(線形補間・範囲外端値)で履歴状態なし。
!   起動/停止ヒステリシスは表現しない(必要なら急なランプで近似)。
!   位置の検証は全域マスク(ゾーン2)で全ランク冗長に行う
!----------------------------------------------------------------------
subroutine init_pump(b, p, g, list, npump)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_structure), intent(in) :: list
  integer, intent(in) :: npump          ! count_pump の結果(通し番号 1..npump)
  logical :: has_q0, has_rule
  integer :: ip, n, k, i, j

  if (npump <= 0) return

  do ip = 1, npump

    b%struct(ip)%kind = e_struct_pump
    b%struct(ip)%num = ip
    b%struct(ip)%law => law_pump

    !--- 取水セル集合(ファイル指定が優先) ---
    if (len_trim(list%fn_pump_in_cell(ip)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_pump_in_cell(ip)), &
                           b%struct(ip)%ncin, b%struct(ip)%cin)
    else
      n = 0
      do k = 1, nstccmax
        if (list%pump_in_cell(1,k,ip) <= -9999) exit   ! 番兵で終端
        n = n + 1
      end do
      allocate(b%struct(ip)%cin(1:2,1:max(n,1)))
      b%struct(ip)%cin(1:2,1:n) = list%pump_in_cell(1:2,1:n,ip)
      b%struct(ip)%ncin = n
    end if

    !--- 吐口セル集合(任意。なければ域外排水) ---
    if (len_trim(list%fn_pump_out_cell(ip)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_pump_out_cell(ip)), &
                           b%struct(ip)%ncout, b%struct(ip)%cout)
    else
      n = 0
      do k = 1, nstccmax
        if (list%pump_out_cell(1,k,ip) <= -9999) exit  ! 番兵で終端
        n = n + 1
      end do
      allocate(b%struct(ip)%cout(1:2,1:max(n,1)))
      b%struct(ip)%cout(1:2,1:n) = list%pump_out_cell(1:2,1:n,ip)
      b%struct(ip)%ncout = n
    end if

    !--- 運転ルール(pump_q0 と pump_rule は排他) ---
    has_q0 = list%pump_q0(ip) > -9998.0
    has_rule = list%pump_rule(1,1,ip) > -9999
    if (has_q0 .and. has_rule) then
      call par_stop("list_struct_pump: specify only one of pump_q0 and pump_rule" &
                    //" for pump "//itoa(ip))
    end if
    if (.not. (has_q0 .or. has_rule)) then
      call par_stop("list_struct_pump: pump "//itoa(ip) &
                    //" has no operating rule (specify pump_q0 or pump_rule)")
    end if
    if (has_q0) then
      if (list%pump_q0(ip) < 0.0) then
        call par_stop("list_struct_pump: pump_q0 of pump "//itoa(ip)//" must be >= 0")
      end if
      ! 一定流量は1点折れ線に退化(補間は常に固定値を返す)
      allocate(b%struct(ip)%rule(1:2,1:1))
      b%struct(ip)%rule(1,1) = 0.0
      b%struct(ip)%rule(2,1) = list%pump_q0(ip)
      b%struct(ip)%nrule = 1
    else
      n = 0
      do k = 1, size(list%pump_rule, 2)
        if (list%pump_rule(1,k,ip) <= -9999) exit      ! 番兵で終端
        n = n + 1
      end do
      ! 第1列は基準水位 (m)。時系列と違い分→秒換算はしない
      allocate(b%struct(ip)%rule(1:2,1:max(n,1)))
      b%struct(ip)%rule(1:2,1:n) = list%pump_rule(1:2,1:n,ip)
      b%struct(ip)%nrule = n
      do k = 1, n
        if (b%struct(ip)%rule(2,k) < 0.0) then
          call par_stop("list_struct_pump: rule discharge of pump "//itoa(ip)//" must be >= 0")
        end if
        if (k >= 2) then
          if (b%struct(ip)%rule(1,k) <= b%struct(ip)%rule(1,k-1)) then
            call par_stop("list_struct_pump: rule reference levels of pump "//itoa(ip) &
                          //" must be monotonically increasing")
          end if
        end if
      end do
    end if
    if (list%f_pump_ref(ip) < 0 .or. list%f_pump_ref(ip) > 1) then
      call par_stop("list_struct_pump: f_pump_ref must be 0(water level) or 1(depth): " &
                    //itoa(list%f_pump_ref(ip)))
    end if
    b%struct(ip)%f_ref = list%f_pump_ref(ip)
    ! 取水源(0:地表水(ため池自動), 1:管路連続体層。§46.5 (8a))。
    ! f_gwconduit の有効性は gwflow init が後のため最初の makebdc で検査
    if (list%f_pump_src(ip) < 0 .or. list%f_pump_src(ip) > 1) then
      call par_stop("list_struct_pump: f_pump_src must be 0(surface) or 1(conduit): " &
                    //itoa(list%f_pump_src(ip)))
    end if
    b%struct(ip)%src = list%f_pump_src(ip)

    !--- 検証(セルは有効な陸セルのみ) ---
    if (b%struct(ip)%ncin <= 0) then
      call par_stop("list_struct_pump: pump "//itoa(ip)//" has no intake cells")
    end if
    do k = 1, b%struct(ip)%ncin + b%struct(ip)%ncout
      if (k <= b%struct(ip)%ncin) then
        i = b%struct(ip)%cin(1,k)
        j = b%struct(ip)%cin(2,k)
      else
        i = b%struct(ip)%cout(1,k-b%struct(ip)%ncin)
        j = b%struct(ip)%cout(2,k-b%struct(ip)%ncin)
      end if
      if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
        call par_stop("list_struct_pump: pump "//itoa(ip)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain")
      end if
      if (g%x(i,j) <= 0) then
        call par_stop("list_struct_pump: pump "//itoa(ip)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain mask (x=0)")
      end if
      if (g%sw(i,j) /= 0) then
        call par_stop("list_struct_pump: pump "//itoa(ip)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is a sea cell")
      end if
    end do

  end do

  ! 代表セルがため池(rscap>0)のポンプは水位基準(η)を使えない
  ! (ため池水面の標高は未定義。取水は s%hrs から行われる)。
  ! rscap は帯配布済み(方式2)のため所有ランクが判定し、エラー番号を
  ! allreduce で共有してから collective に停止する(§11)
  n = 0
  do ip = 1, npump
    if (b%struct(ip)%f_ref /= 0) cycle
    i = b%struct(ip)%cin(1,1)
    j = b%struct(ip)%cin(2,1)
    if (j >= dcp%js .and. j <= dcp%je) then
      if (g%rscap(i,j) > 0.0) n = max(n, ip)
    end if
  end do
  call par_allreduce_maxi(n)
  if (n > 0) then
    call par_stop("list_struct_pump: representative cell of pump "//itoa(n)//" is a pond " &
                  //"(rscap>0), specify f_pump_ref=1 (pond depth) instead of 0 (water level)")
  end if

end subroutine


!----------------------------------------------------------------------
! カルバートの解釈・検証・格納(§22。2026-08-07)
!   上流側セル群と下流側セル群(両方必須)を結ぶ矩形断面 B×D の管。
!   水理則は law_culvert(対称双方向・3レジーム)。gg・形状・損失係数は
!   ここで係数に前計算して geom に畳み込む:
!     geom(1)=zin, (2)=zout, (3)=D,
!     (4)=cw_free = 0.35 B √(2g)         (本間・自由)
!     (5)=cw_sub  = 0.91 B √(2g)         (本間・潜り)
!     (6)=cp = BD √(2g / (1+ce+2g n²L/R^(4/3)))  (管路。R=BD/(2(B+D)))
!     (7)=Ah = A1 A2/(A1 + A2)(A1・A2 = 両側の有効平面積 Σgv·dx·dy。調和平均の半分。均衡上限用。§22)
!     (8)=フラップ (0/1)、(9)=ゲート基準側 (0:in/1:out)、
!     (10)=ゲート有無 (0/1。1 なら rule = 開度折れ線)
!     (11)=g B²(満管上限の限界水深 dc = (Q²/gB²)^(1/3) 用。2026-10-12)
!     (12)=B D(断面積。流入口の集積流木の損失係数 C_A = 2 κ0 V_j/(B D) 用。§50.8)
!     (13)=Σ = 1+ce+2g n²L/R^(4/3)(管路の損失の和。C_A を足すため。§50.8)
!   樋管・樋門はゲート付きカルバートとして表す(§22): フラップ
!   (culv_flap=1)は逆流 out→in の遮断、開度ルール(culv_gate_rule)は
!   基準側代表水位の折れ線 (η, 開度0-1) による流量乗率。基準は in 側・out 側の代表セルか、
!   culv_gate_cell で指定したセル(culv_gate_ref = 2。gcell に保存。§156.7)。
!   ため池(rscap>0)セルは不許可(転送則が hrs と絡むため。実務は
!   ポンプを使う)。域外(下流側なし)も不許可(逆流の定義がないため。
!   域外排水はポンプの一定流量で代替)
!----------------------------------------------------------------------
subroutine init_culvert(b, p, g, list, ofs, nculv)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_structure), intent(in) :: list
  integer, intent(in) :: ofs            ! 通し番号のオフセット(=ポンプ数)
  integer, intent(in) :: nculv          ! count_culvert の結果
  real :: bw, d, a, r, fric, area(1:2)
  integer :: ic, ist, n, k, i, j

  if (nculv <= 0) return

  do ic = 1, nculv
    ist = ofs + ic

    b%struct(ist)%kind = e_struct_culvert
    b%struct(ist)%num = ic
    b%struct(ist)%law => law_culvert
    b%struct(ist)%f_ref = 0

    !--- ゲート(樋管・樋門): フラップと開度ルール ---
    if (list%culv_flap(ic) < 0 .or. list%culv_flap(ic) > 1) then
      call par_stop("list_struct_culvert: culv_flap must be 0(none) or 1(block reverse flow): " &
                    //itoa(list%culv_flap(ic)))
    end if
    if (list%culv_gate_ref(ic) < 0 .or. list%culv_gate_ref(ic) > 2) then
      call par_stop("list_struct_culvert: culv_gate_ref must be 0(in side), 1(out side) or " &
                    //"2(the cell culv_gate_cell): "//itoa(list%culv_gate_ref(ic)))
    end if
    b%struct(ist)%geom(8) = real(list%culv_flap(ic))
    !--- 流入口の集積流木(§50.8。捕捉は m_driftwood、損失は structure_makebdc)---
    if (list%culv_jam(ic) < 0 .or. list%culv_jam(ic) > 1) then
      call par_stop("list_struct_culvert: culv_jam must be 0(none) or 1(driftwood jam at the " &
                    //"inlet): "//itoa(list%culv_jam(ic)))
    end if
    b%struct(ist)%jam = list%culv_jam(ic)
    n = 0
    do k = 1, size(list%culv_gate_rule, 2)
      if (list%culv_gate_rule(1,k,ic) <= -9999) exit   ! 番兵で終端
      n = n + 1
    end do
    if (n > 0) then
      ! 開度折れ線 (基準水位η m, 開度0-1)。第1列は水位(分→秒換算なし)
      allocate(b%struct(ist)%rule(1:2,1:n))
      b%struct(ist)%rule(1:2,1:n) = list%culv_gate_rule(1:2,1:n,ic)
      b%struct(ist)%nrule = n
      do k = 1, n
        if (b%struct(ist)%rule(2,k) < 0.0 .or. b%struct(ist)%rule(2,k) > 1.0) then
          call par_stop("list_struct_culvert: gate opening of culvert "//itoa(ic) &
                        //" must be in [0,1]")
        end if
        if (k >= 2) then
          if (b%struct(ist)%rule(1,k) <= b%struct(ist)%rule(1,k-1)) then
            call par_stop("list_struct_culvert: gate rule reference levels of culvert "//itoa(ic) &
                          //" must be monotonically increasing")
          end if
        end if
      end do
      b%struct(ist)%geom(9) = real(list%culv_gate_ref(ic))
      b%struct(ist)%geom(10) = 1.0
      if (list%culv_gate_ref(ic) == 2) then
        ! 基準セル指定(§156.7): 斜路の上端が出口で、下の階の天井で閉じたいときなど。
        ! 値は structure_makebdc が持ち主のランクで読み、総和 allreduce で全ランクにそろえる
        i = list%culv_gate_cell(1,ic)
        j = list%culv_gate_cell(2,ic)
        if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
          call par_stop("list_struct_culvert: culv_gate_cell of culvert "//itoa(ic) &
                        //" (culv_gate_ref = 2) must be a cell of the grid: "//itoa(i)//", "//itoa(j))
        end if
        if (g%x(i,j) <= 0) then
          call par_stop("list_struct_culvert: culv_gate_cell of culvert "//itoa(ic) &
                        //" (culv_gate_ref = 2) is outside the region mask: "//itoa(i)//", "//itoa(j))
        end if
        b%struct(ist)%gcell(1:2) = (/ i, j /)
      end if
    else
      if (list%culv_gate_ref(ic) == 2) then
        call par_stop("list_struct_culvert: culv_gate_ref = 2 of culvert "//itoa(ic) &
                      //" needs culv_gate_rule")
      end if
      ! ゲート無し: 折れ線は law へ渡す実引数のための1点ダミー
      allocate(b%struct(ist)%rule(1:2,1:1), source = 0.0)
      b%struct(ist)%nrule = 1
      b%struct(ist)%geom(9) = 0.0
      b%struct(ist)%geom(10) = 0.0
    end if

    !--- 上流側セル集合(ファイル指定が優先) ---
    if (len_trim(list%fn_culv_in_cell(ic)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_culv_in_cell(ic)), &
                           b%struct(ist)%ncin, b%struct(ist)%cin)
    else
      n = 0
      do k = 1, nstccmax
        if (list%culv_in_cell(1,k,ic) <= -9999) exit   ! 番兵で終端
        n = n + 1
      end do
      allocate(b%struct(ist)%cin(1:2,1:max(n,1)))
      b%struct(ist)%cin(1:2,1:n) = list%culv_in_cell(1:2,1:n,ic)
      b%struct(ist)%ncin = n
    end if

    !--- 下流側セル集合(必須) ---
    if (len_trim(list%fn_culv_out_cell(ic)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_culv_out_cell(ic)), &
                           b%struct(ist)%ncout, b%struct(ist)%cout)
    else
      n = 0
      do k = 1, nstccmax
        if (list%culv_out_cell(1,k,ic) <= -9999) exit  ! 番兵で終端
        n = n + 1
      end do
      allocate(b%struct(ist)%cout(1:2,1:max(n,1)))
      b%struct(ist)%cout(1:2,1:n) = list%culv_out_cell(1:2,1:n,ic)
      b%struct(ist)%ncout = n
    end if

    if (b%struct(ist)%ncin <= 0) then
      call par_stop("list_struct_culvert: culvert "//itoa(ic)//" has no upstream cells")
    end if
    if (b%struct(ist)%ncout <= 0) then
      call par_stop("list_struct_culvert: culvert "//itoa(ic)//" has no downstream cells" &
                    //" (both sides are required, use pump pump_q0 to drain out of the domain)")
    end if

    !--- 形状・損失の検証と係数の前計算 ---
    bw = list%culv_width(ic)
    d = list%culv_height(ic)
    if (bw <= 0.0 .or. d <= 0.0) then
      call par_stop("list_struct_culvert: culvert "//itoa(ic) &
                    //" requires a positive cross section (culv_width, culv_height)")
    end if
    if (list%culv_zin(ic) < -9998.0 .or. list%culv_zout(ic) < -9998.0) then
      call par_stop("list_struct_culvert: culvert "//itoa(ic) &
                    //" requires invert elevations (culv_zin, culv_zout)")
    end if
    if (list%culv_length(ic) < 0.0 .or. list%culv_manning(ic) < 0.0 &
        .or. list%culv_ce(ic) < 0.0) then
      call par_stop("list_struct_culvert: culv_length / culv_manning / culv_ce of culvert " &
                    //itoa(ic)//" must be >= 0")
    end if
    a = bw * d
    r = a / (2.0 * (bw + d))
    fric = 2.0 * p%gg * list%culv_manning(ic)**2 * list%culv_length(ic) / r**(4.0/3.0)
    b%struct(ist)%geom(1) = list%culv_zin(ic)
    b%struct(ist)%geom(2) = list%culv_zout(ic)
    b%struct(ist)%geom(3) = d
    ! 堰の係数(§156): 省略時は本間の 0.35・0.91 を従来と同じ式で置く(ビット同一)。
    ! culv_cw = C を与えると自由越流を C、潜り越流を C × 0.91/0.35 にする
    ! (切替点 h2/h1 = 2/3 で両式が連続のまま)
    if (list%culv_cw(ic) > -9998.0) then
      if (list%culv_cw(ic) <= 0.0 .or. list%culv_cw(ic) > 1.0) then
        call par_stop("list_struct_culvert: culv_cw of culvert "//itoa(ic) &
                      //" (free-overflow weir coefficient) must be in (0, 1]: "//rtoa(list%culv_cw(ic)))
      end if
      b%struct(ist)%geom(4) = list%culv_cw(ic) * bw * sqrt(2.0 * p%gg)
      b%struct(ist)%geom(5) = list%culv_cw(ic) * (0.91 / 0.35) * bw * sqrt(2.0 * p%gg)
    else
      b%struct(ist)%geom(4) = 0.35 * bw * sqrt(2.0 * p%gg)
      b%struct(ist)%geom(5) = 0.91 * bw * sqrt(2.0 * p%gg)
    end if
    b%struct(ist)%geom(6) = a * sqrt(2.0 * p%gg / (1.0 + list%culv_ce(ic) + fric))
    b%struct(ist)%geom(11) = p%gg * bw * bw     ! 限界水深 dc = (Q²/gB²)^(1/3) 用
    b%struct(ist)%geom(12) = a                  ! 断面積 B D(集積流木の損失係数用)
    b%struct(ist)%geom(13) = 1.0 + list%culv_ce(ic) + fric   ! 管路の損失の和 Σ

    !--- 位置の検証(全域マスク。ゾーン2で全ランク冗長) ---
    do k = 1, b%struct(ist)%ncin + b%struct(ist)%ncout
      if (k <= b%struct(ist)%ncin) then
        i = b%struct(ist)%cin(1,k)
        j = b%struct(ist)%cin(2,k)
      else
        i = b%struct(ist)%cout(1,k-b%struct(ist)%ncin)
        j = b%struct(ist)%cout(2,k-b%struct(ist)%ncin)
      end if
      if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
        call par_stop("list_struct_culvert: culvert "//itoa(ic)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain")
      end if
      if (g%x(i,j) <= 0) then
        call par_stop("list_struct_culvert: culvert "//itoa(ic)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain mask (x=0)")
      end if
      if (g%sw(i,j) /= 0) then
        call par_stop("list_struct_culvert: culvert "//itoa(ic)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is a sea cell")
      end if
    end do

    !--- 均衡上限用の面積 A1 A2/(A1 + A2)(両側の有効平面積の調和平均の半分)---
    !   gv は帯配布済み(方式2)のため所有ランクの部分和を allreduce で
    !   合算する(§11。collective は全ランク同数実行)。wfrac(河道幅)は
    !   m_swflow_enc の私有状態のため含めない近似(§22 の既知の妥協)
    area = 0.0
    do k = 1, b%struct(ist)%ncin
      i = b%struct(ist)%cin(1,k)
      j = b%struct(ist)%cin(2,k)
      if (j >= dcp%js .and. j <= dcp%je) area(1) = area(1) + g%gv(i,j) * g%dx * g%dy
    end do
    do k = 1, b%struct(ist)%ncout
      i = b%struct(ist)%cout(1,k)
      j = b%struct(ist)%cout(2,k)
      if (j >= dcp%js .and. j <= dcp%je) area(2) = area(2) + g%gv(i,j) * g%dx * g%dy
    end do
    call par_allreduce_sumr(area)
    if (area(1) <= 0.0 .or. area(2) <= 0.0) then
      call par_stop("list_struct_culvert: effective plan area (gv) of culvert "//itoa(ic) &
                    //" cell sets is zero")
    end if
    b%struct(ist)%geom(7) = area(1) * area(2) / (area(1) + area(2))

  end do

  ! ため池(rscap>0)セルは不許可(所有ランク判定+allreduce → collective 停止)
  n = 0
  do ic = 1, nculv
    ist = ofs + ic
    do k = 1, b%struct(ist)%ncin + b%struct(ist)%ncout
      if (k <= b%struct(ist)%ncin) then
        i = b%struct(ist)%cin(1,k)
        j = b%struct(ist)%cin(2,k)
      else
        i = b%struct(ist)%cout(1,k-b%struct(ist)%ncin)
        j = b%struct(ist)%cout(2,k-b%struct(ist)%ncin)
      end if
      if (j >= dcp%js .and. j <= dcp%je) then
        if (g%rscap(i,j) > 0.0) n = max(n, ic)
      end if
    end do
  end do
  call par_allreduce_maxi(n)
  if (n > 0) then
    call par_stop("list_struct_culvert: culvert "//itoa(n)//" has pond cells (rscap>0), " &
                  //"culverts cannot connect to pond cells (use a pump)")
  end if

end subroutine


!----------------------------------------------------------------------
! 分水の水理則: 取水側代表水位ηの rating 折れ線(線形補間・範囲外端値。
! 非負=一方向)。受動性ガード: 送水先あり(geom(1)=1)で下流側代表 η が
! 上流側以上なら 0(重力では登れない)。0/1 の粗い遮断で、背水が上流
! 水位に迫る状態の漸減は非表現(§22)。域外分水はガードなし
!----------------------------------------------------------------------
function law_diversion(rule, nrule, geom, refu, refd, ca) result(q)
  real, intent(in) :: rule(:,:)
  integer, intent(in) :: nrule
  real, intent(in) :: geom(:)
  real, intent(in) :: refu, refd
  real, intent(in) :: ca
  real :: q
  if (ca > huge(ca)) continue  ! 引数未使用の警告を抑制

  q = max(interp_series(rule, nrule, refu), 0.0)
  if (geom(1) > 0.5 .and. refd >= refu) q = 0.0

end function


!----------------------------------------------------------------------
! 分水の解釈・検証・格納(族の第三号。§22。2026-08-08)
!   取水セル群から域外(流域外分水=主用途)または送水先セル群への
!   一方向・受動的な取水。ルールは「一定流量 div_q0」か「取水代表セルの
!   水位η—流量の rating 折れ線 div_rule」のどちらか一方(排他。ポンプと
!   同じ流儀で一定流量は1点折れ線に退化)。基準は η のみ(f_ref なし。
!   受動性ガードとの基準統一のため)。ため池セルは不許可(η未定義。
!   ポンプで代替)。geom(1) = 送水先の有無(受動性ガード用)
!----------------------------------------------------------------------
subroutine init_diversion(b, p, g, list, ofs, ndiv)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_structure), intent(in) :: list
  integer, intent(in) :: ofs            ! 通し番号のオフセット(=ポンプ数+カルバート数)
  integer, intent(in) :: ndiv           ! count_diversion の結果
  logical :: has_q0, has_rule
  integer :: id, ist, n, k, i, j

  if (ndiv <= 0) return

  do id = 1, ndiv
    ist = ofs + id

    b%struct(ist)%kind = e_struct_diversion
    b%struct(ist)%num = id
    b%struct(ist)%law => law_diversion
    b%struct(ist)%f_ref = 0

    !--- 取水セル集合(ファイル指定が優先) ---
    if (len_trim(list%fn_div_in_cell(id)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_div_in_cell(id)), &
                           b%struct(ist)%ncin, b%struct(ist)%cin)
    else
      n = 0
      do k = 1, nstccmax
        if (list%div_in_cell(1,k,id) <= -9999) exit    ! 番兵で終端
        n = n + 1
      end do
      allocate(b%struct(ist)%cin(1:2,1:max(n,1)))
      b%struct(ist)%cin(1:2,1:n) = list%div_in_cell(1:2,1:n,id)
      b%struct(ist)%ncin = n
    end if

    !--- 送水先セル集合(任意。なければ域外分水) ---
    if (len_trim(list%fn_div_out_cell(id)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_div_out_cell(id)), &
                           b%struct(ist)%ncout, b%struct(ist)%cout)
    else
      n = 0
      do k = 1, nstccmax
        if (list%div_out_cell(1,k,id) <= -9999) exit   ! 番兵で終端
        n = n + 1
      end do
      allocate(b%struct(ist)%cout(1:2,1:max(n,1)))
      b%struct(ist)%cout(1:2,1:n) = list%div_out_cell(1:2,1:n,id)
      b%struct(ist)%ncout = n
    end if

    b%struct(ist)%geom(1) = merge(1.0, 0.0, b%struct(ist)%ncout > 0)

    !--- ルール(div_q0 と div_rule は排他) ---
    has_q0 = list%div_q0(id) > -9998.0
    has_rule = list%div_rule(1,1,id) > -9999
    if (has_q0 .and. has_rule) then
      call par_stop("list_struct_diversion: specify only one of div_q0 and div_rule" &
                    //" for diversion "//itoa(id))
    end if
    if (.not. (has_q0 .or. has_rule)) then
      call par_stop("list_struct_diversion: diversion "//itoa(id) &
                    //" has no rule (specify div_q0 or div_rule)")
    end if
    if (has_q0) then
      if (list%div_q0(id) < 0.0) then
        call par_stop("list_struct_diversion: div_q0 of diversion "//itoa(id)//" must be >= 0")
      end if
      ! 一定流量は1点折れ線に退化(補間は常に固定値を返す)
      allocate(b%struct(ist)%rule(1:2,1:1))
      b%struct(ist)%rule(1,1) = 0.0
      b%struct(ist)%rule(2,1) = list%div_q0(id)
      b%struct(ist)%nrule = 1
    else
      n = 0
      do k = 1, size(list%div_rule, 2)
        if (list%div_rule(1,k,id) <= -9999) exit       ! 番兵で終端
        n = n + 1
      end do
      ! 第1列は基準水位 (m)。時系列と違い分→秒換算はしない
      allocate(b%struct(ist)%rule(1:2,1:max(n,1)))
      b%struct(ist)%rule(1:2,1:n) = list%div_rule(1:2,1:n,id)
      b%struct(ist)%nrule = n
      do k = 1, n
        if (b%struct(ist)%rule(2,k) < 0.0) then
          call par_stop("list_struct_diversion: rule discharge of diversion "//itoa(id) &
                        //" must be >= 0")
        end if
        if (k >= 2) then
          if (b%struct(ist)%rule(1,k) <= b%struct(ist)%rule(1,k-1)) then
            call par_stop("list_struct_diversion: rule reference levels of diversion "//itoa(id) &
                          //" must be monotonically increasing")
          end if
        end if
      end do
    end if

    !--- 検証(セルは有効な陸セルのみ) ---
    if (b%struct(ist)%ncin <= 0) then
      call par_stop("list_struct_diversion: diversion "//itoa(id)//" has no intake cells")
    end if
    do k = 1, b%struct(ist)%ncin + b%struct(ist)%ncout
      if (k <= b%struct(ist)%ncin) then
        i = b%struct(ist)%cin(1,k)
        j = b%struct(ist)%cin(2,k)
      else
        i = b%struct(ist)%cout(1,k-b%struct(ist)%ncin)
        j = b%struct(ist)%cout(2,k-b%struct(ist)%ncin)
      end if
      if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
        call par_stop("list_struct_diversion: diversion "//itoa(id)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain")
      end if
      if (g%x(i,j) <= 0) then
        call par_stop("list_struct_diversion: diversion "//itoa(id)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain mask (x=0)")
      end if
      if (g%sw(i,j) /= 0) then
        call par_stop("list_struct_diversion: diversion "//itoa(id)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is a sea cell")
      end if
    end do

  end do

  ! ため池(rscap>0)セルは不許可(η未定義。所有ランク判定+allreduce →
  ! collective 停止)
  n = 0
  do id = 1, ndiv
    ist = ofs + id
    do k = 1, b%struct(ist)%ncin + b%struct(ist)%ncout
      if (k <= b%struct(ist)%ncin) then
        i = b%struct(ist)%cin(1,k)
        j = b%struct(ist)%cin(2,k)
      else
        i = b%struct(ist)%cout(1,k-b%struct(ist)%ncin)
        j = b%struct(ist)%cout(2,k-b%struct(ist)%ncin)
      end if
      if (j >= dcp%js .and. j <= dcp%je) then
        if (g%rscap(i,j) > 0.0) n = max(n, id)
      end if
    end do
  end do
  call par_allreduce_maxi(n)
  if (n > 0) then
    call par_stop("list_struct_diversion: diversion "//itoa(n)//" has pond cells (rscap>0), " &
                  //"diversions cannot connect to pond cells (use a pump)")
  end if

end subroutine


!----------------------------------------------------------------------
! ダム・湖沼の解釈・検証・格納(族の第四号。§22。2026-08-08。
! 湖沼への一般化は 2026-08-20 = lake_plan.md 第1弾)
!   捕捉集合(ダム: 堤体直上流を横断するセル群。湖沼: 湖面全体)が
!   到達水を毎ステップ全量吸収して s%hrs に貯留し(=バケツ。湛水面は
!   解かない)、運転ルールで放流セル群へ放流する。状態は s%hrs のみ
!   (save/restore は既存機構で閉じる)。
!   捕捉集合の指定(番号ごとに択一):
!     fn_dam_in_cell > dam_in_cell > fn_dam_map(湖沼番号ラスタ)の番号
!   HV(番号ごとに択一):
!     dam_hv 折れ線 / dam_hmin[+dam_hsur] の自動線形 HV
!     (V(H) = A×(H−hmin)、A = 捕捉セル数×セル面積)/
!     なし(素通し f_dam_mode=2, dam_rate=1.0 のみ受理)
!   運転ルール(f_dam_mode):
!     1: 一定量放流 dam_q0(+但し書き)
!     2: 一定率カット dam_rate(吸収スプリッタ: その歩の吸収×r を放流。
!        遅れゼロ・履歴状態ゼロ)(+但し書き)
!     3: 自然調節 = 水位—放流の rating。指定は3段階(優先順):
!        (a) dam_hq_rule 折れ線 / (b) オリフィス諸元 →係数前計算 /
!        (c) dam_qmax(計画最大放流量)1点アンカーの √則(要サーチャージ)
!     4: 放流量の時系列 dam_qout_val / fn_dam_qout_val(実績の再生。§132)
!     5: 貯水位の時系列 dam_h_val / fn_dam_h_val(各歩の終わりの貯水量を
!        目標水位の貯水量に合わせる放流。dam_h_init の省略時は時系列の
!        計算開始時刻 t0 の値。湖沼参照構造物からの参照は不可。§132)
!     6: 外部運転(BMI の目標放流量 qext。set は次の set まで持続 = F 区分。
!        初期値 dam_q0(省略時 0)。save しない。§133)
!   モード1,2 の制限水位 dam_hlim: 運転の放流はこの水位の貯水量 vfl より
!   下げない(省略時 vfl = Vmin = 従来の死水の下限)。モード2 の洪水調節
!   開始流量 dam_qon と放流量の上限 dam_qmax: 流入 ≤ Qon は Qon を目標
!   (床では流入をそのまま流し、床より上なら Qon で戻す)、流入 > Qon は
!   min(Qon + r(Qin − Qon), Qmax)= 一定率一定量放流方式のピークまでの形
!   (ピーク後の一定量は履歴が要るので持たない)。どちらも指定がなければ
!   従来の一定率カットの経路(ビット一致。§132)
!   放流セルなし(dam_out_cell / fn_dam_out_cell とも未指定)は
!   水位固定湖沼: 流入は全量消失、水位は dam_h_init(必須)で一定。
!   HV・運転モードの指定は矛盾としてエラー。dmode=0 で標識
!   (dam_apply が dam_sink へ分岐。dam_operate には到達しない)。
!   但し書き(モード1,2): V が開始水位相当を超えたら放流を流入へ漸増
!   (r_eff→1 ランプ)。サーチャージ超過分は強制スピル(自動)。
!   モード1,2はサーチャージ水位必須(dam_hv または dam_hsur。
!   例外: 素通し rate=1.0 は貯留が動かないため不要)。
!   geom の割当: (1)=Vmin, (2)=Vmax(サーチャージなしは vbig),
!   (3)=V_tadashigaki(同 0.9*vbig), (4)=q0, (5)=rate, (6)=√則係数,
!   (7)=√則敷高, (8)=V_init, (9)=自動線形 HV の湖面積 A (m2。折れ線
!   HV では 0), (10)=自動線形 HV の下限水位 hmin / 水位固定湖沼の固定水位
!   制約: 捕捉集合・放流セルとも ため池(rscap>0)・河道幅指定(wrw>0)
!   セルは不許可(hrs・体積換算の機構が競合するため)。
!   捕捉集合は4近傍連結で指定すること(斜め接続の角は対角リンクの
!   すり抜けを生む。検査はしない=利用者の責任。lake_plan.md §3.2)
!----------------------------------------------------------------------
subroutine init_dam(b, p, g, list, ofs, ndam)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_list_structure), intent(in) :: list
  integer, intent(in) :: ofs            ! 通し番号のオフセット
  integer, intent(in) :: ndam           ! count_dam の結果
  real :: hmin, hsur, htad, hini, ce, zb, bw, d, hlim
  logical :: have_sur, have_base, is_ref, have_qts, have_hts
  ! 全域スケールの作業配列はヒープに置く(§40)
  integer, allocatable :: lmap(:,:)     ! 湖沼番号ラスタ(指定時のみ確保)
  integer :: id, ist, n, k, i, j, un, nmap, itgt
  character(len=80) :: fn
  character(len=4) :: cun

  if (ndam <= 0) then
    if (len_trim(list%fn_dam_map) > 0) then
      call par_stop("list_struct_dam: fn_dam_map is given but no dam/lake is configured " &
                    //"in the namelist")
    end if
    return
  end if

  !--- 湖沼番号ラスタ(全湖沼共通1枚。ゾーン2の全域冗長読み込み)。
  !    0以下 = 湖沼なし(GIS の nodata 負値を許容)、1..ndam = その番号の
  !    湖面、ndam 超えは設定漏れとして停止 ---
  if (len_trim(list%fn_dam_map) > 0) then
    call par_info(" reading "//trim(p%dir_data)//"/"//trim(list%fn_dam_map))
    allocate(lmap(1:g%nx,1:g%ny))
    call fileio_read_matrix(trim(p%dir_data)//"/"//trim(list%fn_dam_map), &
                            g%nx, g%ny, lmap, p%f_input_mode)
    do j = 1, g%ny
      do i = 1, g%nx
        if (lmap(i,j) > ndam) then
          call par_stop("list_struct_dam: fn_dam_map contains number "//itoa(lmap(i,j)) &
                        //" but only "//itoa(ndam)//" dams/lakes are configured")
        end if
      end do
    end do
  end if

  do id = 1, ndam
    ist = ofs + id

    b%struct(ist)%kind = e_struct_dam
    b%struct(ist)%law => null()
    b%struct(ist)%f_ref = 0

    !--- セル群(両方必須。ファイル指定が優先) ---
    if (len_trim(list%fn_dam_in_cell(id)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_dam_in_cell(id)), &
                           b%struct(ist)%ncin, b%struct(ist)%cin)
    else
      n = 0
      do k = 1, nstccmax
        if (list%dam_in_cell(1,k,id) <= -9999) exit    ! 番兵で終端
        n = n + 1
      end do
      allocate(b%struct(ist)%cin(1:2,1:max(n,1)))
      b%struct(ist)%cin(1:2,1:n) = list%dam_in_cell(1:2,1:n,id)
      b%struct(ist)%ncin = n
    end if
    !--- 湖沼番号ラスタの番号 id のセル(セルリスト指定とは番号ごとに択一。
    !    走査順 = 北の行から i 昇順で決定的) ---
    if (allocated(lmap)) then
      nmap = count(lmap == id)
      if (nmap > 0) then
        if (b%struct(ist)%ncin > 0) then
          call par_stop("list_struct_dam: capture cells of dam/lake "//itoa(id) &
                        //" are given both in fn_dam_map and in the namelist - use one")
        end if
        deallocate(b%struct(ist)%cin)
        allocate(b%struct(ist)%cin(1:2,1:nmap))
        n = 0
        do j = 1, g%ny
          do i = 1, g%nx
            if (lmap(i,j) /= id) cycle
            n = n + 1
            b%struct(ist)%cin(1,n) = i
            b%struct(ist)%cin(2,n) = j
          end do
        end do
        b%struct(ist)%ncin = nmap
      end if
    end if
    if (len_trim(list%fn_dam_out_cell(id)) > 0) then
      call read_cell_file2(trim(p%dir_data)//"/"//trim(list%fn_dam_out_cell(id)), &
                           b%struct(ist)%ncout, b%struct(ist)%cout)
    else
      n = 0
      do k = 1, nstccmax
        if (list%dam_out_cell(1,k,id) <= -9999) exit   ! 番兵で終端
        n = n + 1
      end do
      allocate(b%struct(ist)%cout(1:2,1:max(n,1)))
      b%struct(ist)%cout(1:2,1:n) = list%dam_out_cell(1:2,1:n,id)
      b%struct(ist)%ncout = n
    end if
    if (list%dam_gw(id) /= 0 .and. list%dam_gw(id) /= 1) then
      call par_stop("list_struct_dam: dam_gw of dam/lake "//itoa(id)//" must be 0 or 1")
    end if
    is_ref = list%dam_lake(id) > 0     ! 湖沼参照構造物(自前の湖面を持たない)
    if (.not. is_ref .and. b%struct(ist)%ncin <= 0) then
      call par_stop("list_struct_dam: dam/lake "//itoa(id)//" has no capture cells (give " &
                    //"dam_in_cell, fn_dam_in_cell, or paint its number in fn_dam_map)")
    end if

    !--- 位置の検証(全域マスク。ゾーン2で全ランク冗長) ---
    do k = 1, b%struct(ist)%ncin + b%struct(ist)%ncout
      if (k <= b%struct(ist)%ncin) then
        i = b%struct(ist)%cin(1,k)
        j = b%struct(ist)%cin(2,k)
      else
        i = b%struct(ist)%cout(1,k-b%struct(ist)%ncin)
        j = b%struct(ist)%cout(2,k-b%struct(ist)%ncin)
      end if
      if (i < 1 .or. i > g%nx .or. j < 1 .or. j > g%ny) then
        call par_stop("list_struct_dam: dam "//itoa(id)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain")
      end if
      if (g%x(i,j) <= 0) then
        call par_stop("list_struct_dam: dam "//itoa(id)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is outside the domain mask (x=0)")
      end if
      if (g%sw(i,j) /= 0) then
        call par_stop("list_struct_dam: dam "//itoa(id)//" cell (" &
                      //itoa(i)//","//itoa(j)//") is a sea cell")
      end if
    end do

    !--- 湖沼参照(dam_lake > 0): 自前の湖面を持たず、参照先湖沼の貯留から
    !    自分の運転則・放流セル群で引く「追加の放流工」(§22 第2弾)。
    !    参照先は主放流を持つ小さい番号の湖沼に限る(番号順の逐次引き落とし
    !    =決定的。水位固定・素通し・参照構造物は参照不可)。
    !    貯留幾何(HV/線形/Vmin/Vmax)は参照先からコピーし、以降の
    !    運転モード・但し書きの検証は通常経路を共用する ---
    if (is_ref) then
      if (list%dam_lake(id) >= id) then
        call par_stop("list_struct_dam: dam_lake of structure "//itoa(id) &
                      //" must reference a lower-numbered lake")
      end if
      if (b%struct(ist)%ncin > 0) then
        call par_stop("list_struct_dam: referencing structure "//itoa(id)//" (dam_lake) " &
                      //"must not have its own capture cells")
      end if
      if (b%struct(ist)%ncout <= 0) then
        call par_stop("list_struct_dam: referencing structure "//itoa(id)//" (dam_lake) " &
                      //"requires release cells")
      end if
      if (list%dam_hv(1,1,id) > -9998.0 .or. list%dam_hmin(id) > -9998.0 &
          .or. list%dam_hsur(id) > -9998.0 .or. list%dam_h_init(id) > -9998.0) then
        call par_stop("list_struct_dam: do not specify dam_hv / dam_hmin / dam_hsur / " &
                      //"dam_h_init on referencing structure "//itoa(id) &
                      //" (lake "//itoa(list%dam_lake(id))//" owns the storage)")
      end if
      if (list%dam_gw(id) == 1) then
        call par_stop("list_struct_dam: specify dam_gw on lake "//itoa(list%dam_lake(id)) &
                      //" itself, not on referencing structure "//itoa(id))
      end if
      itgt = ofs + list%dam_lake(id)
      if (b%struct(itgt)%lref /= 0) then
        call par_stop("list_struct_dam: structure "//itoa(id)//" cannot reference " &
                      //"another referencing structure")
      end if
      if (b%struct(itgt)%dmode == 0) then
        call par_stop("list_struct_dam: structure "//itoa(id)//" cannot reference a " &
                      //"level-held lake (the referenced lake must have its own release)")
      end if
      ! 貯水位の時系列(モード5)は主放流が湖水位を決めるので、追加の放流工が
      ! 同じ湖から引くと水位が目標からずれる。2 つの運転が同じ水位を決め合う
      ! 組み合わせは止める(§132)
      if (b%struct(itgt)%dmode == 5) then
        call par_stop("list_struct_dam: structure "//itoa(id)//" cannot reference lake " &
                      //itoa(list%dam_lake(id))//" operated by a water-level time series " &
                      //"(f_dam_mode=5) - give the total release to the lake itself")
      end if
      if (list%f_dam_mode(id) == 5) then
        call par_stop("list_struct_dam: referencing structure "//itoa(id)//" (dam_lake) " &
                      //"cannot use f_dam_mode=5 (the lake's water level belongs to its main release)")
      end if
      if (b%struct(itgt)%nhv < 2 .and. b%struct(itgt)%geom(9) <= 0.0) then
        call par_stop("list_struct_dam: structure "//itoa(id)//" cannot reference a " &
                      //"pass-through lake (it holds no storage)")
      end if
      b%struct(ist)%lref = itgt
      ! 貯留幾何のコピー(HV 折れ線 / 自動線形の湖面積・下限水位 / Vmin/Vmax)
      b%struct(ist)%nhv = b%struct(itgt)%nhv
      if (b%struct(itgt)%nhv >= 2) then
        allocate(b%struct(ist)%hv(1:2,1:b%struct(itgt)%nhv))
        b%struct(ist)%hv(1:2,1:b%struct(itgt)%nhv) = b%struct(itgt)%hv(1:2,1:b%struct(itgt)%nhv)
        hmin = b%struct(ist)%hv(1,1)
        hsur = b%struct(ist)%hv(1,b%struct(ist)%nhv)
      else
        hmin = b%struct(itgt)%geom(10)
        hsur = 0.0
      end if
      b%struct(ist)%geom(1) = b%struct(itgt)%geom(1)
      b%struct(ist)%geom(2) = b%struct(itgt)%geom(2)
      b%struct(ist)%geom(9) = b%struct(itgt)%geom(9)
      b%struct(ist)%geom(10) = b%struct(itgt)%geom(10)
      have_sur = b%struct(ist)%geom(2) < 0.5 * vbig
      if (have_sur .and. b%struct(ist)%nhv < 2) then
        ! 線形 HV のサーチャージ水位を Vmax から復元(丸めは末桁のみ)
        hsur = hmin + b%struct(ist)%geom(2) / b%struct(ist)%geom(9)
      end if
      have_base = .true.
    end if

    !--- 時系列・制限水位・洪水調節開始流量とモードの対応(§132)。対応しない
    !    モード(水位固定湖沼の 0 を含む)への指定は黙って捨てずに止める ---
    have_qts = len_trim(list%fn_dam_qout_val(id)) > 0 .or. list%dam_qout_val(1,1,id) > -9998.0
    have_hts = len_trim(list%fn_dam_h_val(id)) > 0 .or. list%dam_h_val(1,1,id) > -9998.0
    if (have_qts .and. list%f_dam_mode(id) /= 4) then
      call par_stop("list_struct_dam: dam_qout_val / fn_dam_qout_val of dam "//itoa(id) &
                    //" requires f_dam_mode=4 (release time series)")
    end if
    if (have_hts .and. list%f_dam_mode(id) /= 5) then
      call par_stop("list_struct_dam: dam_h_val / fn_dam_h_val of dam "//itoa(id) &
                    //" requires f_dam_mode=5 (water-level time series)")
    end if
    if (list%dam_qon(id) > -9998.0 .and. list%f_dam_mode(id) /= 2) then
      call par_stop("list_struct_dam: dam_qon of dam "//itoa(id)//" applies to f_dam_mode=2 " &
                    //"(in mode 1, dam_q0 itself is the flow at which regulation starts)")
    end if
    if (list%dam_hlim(id) > -9998.0 .and. list%f_dam_mode(id) /= 1 &
        .and. list%f_dam_mode(id) /= 2) then
      call par_stop("list_struct_dam: dam_hlim of dam "//itoa(id)//" applies to f_dam_mode=1 or 2")
    end if
    if (list%dam_tadashigaki(id) > -9998.0 .and. (list%f_dam_mode(id) == 4 &
        .or. list%f_dam_mode(id) == 5)) then
      call par_stop("list_struct_dam: dam_tadashigaki of dam "//itoa(id)//" does not apply to " &
                    //"f_dam_mode=4 or 5 (the time series already contains the actual operation)")
    end if
    if (list%dam_tadashigaki(id) > -9998.0 .and. list%f_dam_mode(id) == 6) then
      call par_stop("list_struct_dam: dam_tadashigaki of dam "//itoa(id)//" does not apply to " &
                    //"f_dam_mode=6 (the release is given from outside)")
    end if

    !--- 放流セルなし = 水位固定湖沼(流入は全量消失、水位は dam_h_init で
    !    一定。HV・運転モードの指定は矛盾として停止。lake_plan.md §3.4) ---
    if (b%struct(ist)%ncout <= 0) then
      if (list%f_dam_mode(id) /= 0 .or. list%dam_hv(1,1,id) > -9998.0 &
          .or. list%dam_hmin(id) > -9998.0) then
        call par_stop("list_struct_dam: lake "//itoa(id)//" has no release cells (= a " &
                      //"level-held lake) - do not specify f_dam_mode / dam_hv / dam_hmin, " &
                      //"or add release cells")
      end if
      if (list%dam_h_init(id) <= -9998.0) then
        call par_stop("list_struct_dam: level-held lake "//itoa(id)//" (no release cells) " &
                      //"requires dam_h_init (the fixed water level)")
      end if
      b%struct(ist)%dmode = 0
      b%struct(ist)%geom(10) = list%dam_h_init(id)
      b%struct(ist)%gwf = list%dam_gw(id)   ! 水位固定湖沼の地下水頭強制(主用途)
      cycle
    end if

    if (.not. is_ref) then   ! 参照構造物は貯留幾何をコピー済み(上の分岐)
      !--- HV: dam_hv 折れ線 / dam_hmin[+dam_hsur] の自動線形 / なし(素通し
      !    のみ受理 = 後段で検証)。水位はいずれも絶対標高(lake_plan.md §3.3) ---
      n = 0
      do k = 1, size(list%dam_hv, 2)
        if (list%dam_hv(1,k,id) <= -9998.0) exit         ! 番兵で終端
        n = n + 1
      end do
      if (n >= 1 .and. list%dam_hmin(id) > -9998.0) then
        call par_stop("list_struct_dam: dam/lake "//itoa(id)//" has both dam_hv and " &
                      //"dam_hmin - give either the HV curve or the linear-HV anchor")
      end if
      if (n >= 2) then
        ! (a) HV 折れ線(水位・貯水量とも単調増加)
        allocate(b%struct(ist)%hv(1:2,1:n))
        b%struct(ist)%hv(1:2,1:n) = list%dam_hv(1:2,1:n,id)
        b%struct(ist)%nhv = n
        do k = 2, n
          if (b%struct(ist)%hv(1,k) <= b%struct(ist)%hv(1,k-1) &
              .or. b%struct(ist)%hv(2,k) <= b%struct(ist)%hv(2,k-1)) then
            call par_stop("list_struct_dam: HV curve of dam "//itoa(id)//" must be monotonically" &
                          //" increasing in both water level and storage")
          end if
        end do
        if (b%struct(ist)%hv(2,1) < 0.0) then
          call par_stop("list_struct_dam: storage at the minimum level of dam "//itoa(id) &
                        //" must be >= 0")
        end if
        hmin = b%struct(ist)%hv(1,1)
        hsur = b%struct(ist)%hv(1,n)
        have_sur = .true.
        b%struct(ist)%geom(1) = b%struct(ist)%hv(2,1)    ! Vmin
        b%struct(ist)%geom(2) = b%struct(ist)%hv(2,n)    ! Vmax
      else if (n == 1) then
        call par_stop("list_struct_dam: HV curve (dam_hv) of dam "//itoa(id)//" needs at least" &
                      //" 2 points (minimum level and surcharge)")
      else if (list%dam_hmin(id) > -9998.0) then
        ! (b) 自動線形 HV: V(H) = A×(H−hmin)、A = 捕捉セル数×セル面積。
        !     水位変化は A と H にのみ依存し hmin の値には無感度(定数シフト
        !     =死水床の位置を決めるだけ)なので、水深不明の湖沼は平常水位より
        !     確実に低い値を与えれば十分(lake_plan.md §3.3)
        hmin = list%dam_hmin(id)
        b%struct(ist)%nhv = 0
        b%struct(ist)%geom(9) = real(b%struct(ist)%ncin) * g%dx * g%dy   ! A (m2)
        b%struct(ist)%geom(10) = hmin
        b%struct(ist)%geom(1) = 0.0                      ! Vmin(hmin で 0)
        if (list%dam_hsur(id) > -9998.0) then
          hsur = list%dam_hsur(id)
          if (hsur <= hmin) then
            call par_stop("list_struct_dam: dam_hsur of dam/lake "//itoa(id) &
                          //" must be above dam_hmin")
          end if
          have_sur = .true.
          b%struct(ist)%geom(2) = b%struct(ist)%geom(9) * (hsur - hmin)  ! Vmax
        else
          hsur = 0.0                                     ! 不使用(have_sur が守る)
          have_sur = .false.
          b%struct(ist)%geom(2) = vbig                   ! 上限なし=スピルなし
        end if
      else
        ! (c) HV なし: 素通し(f_dam_mode=2, dam_rate=1.0)のみ受理(後段で
        !     検証)。貯留は動かないので水位・体積の基準を持たない
        if (list%dam_hsur(id) > -9998.0) then
          call par_stop("list_struct_dam: dam_hsur of dam/lake "//itoa(id) &
                        //" requires dam_hmin (the linear-HV anchor)")
        end if
        hmin = 0.0                                       ! 不使用
        hsur = 0.0                                       ! 不使用(have_sur が守る)
        have_sur = .false.
        b%struct(ist)%nhv = 0
        b%struct(ist)%geom(1) = 0.0
        b%struct(ist)%geom(2) = vbig
      end if
      have_base = (b%struct(ist)%nhv >= 2) .or. (b%struct(ist)%geom(9) > 0.0)
      if (.not. have_base) then
        ! HV なしは素通し(貯留を動かさない)のみ受理
        if (.not. (list%f_dam_mode(id) == 2 .and. list%dam_rate(id) == 1.0)) then
          call par_stop("list_struct_dam: dam/lake "//itoa(id)//" needs dam_hv or dam_hmin " &
                        //"(only a pass-through lake, f_dam_mode=2 with dam_rate=1.0, " &
                        //"works without)")
        end if
      end if
    end if

    !--- 運転モード ---
    b%struct(ist)%dmode = list%f_dam_mode(id)
    select case (list%f_dam_mode(id))
      case (1)      ! 一定量放流
        if (list%dam_q0(id) < 0.0) then
          call par_stop("list_struct_dam: dam "//itoa(id) &
                        //" (mode 1) requires dam_q0 >= 0")
        end if
        b%struct(ist)%geom(4) = list%dam_q0(id)
      case (2)      ! 一定率カット(+洪水調節開始流量・放流量の上限。§132)
        if (list%dam_rate(id) < 0.0 .or. list%dam_rate(id) > 1.0) then
          call par_stop("list_struct_dam: dam "//itoa(id) &
                        //" (mode 2) requires dam_rate (release ratio in [0,1])")
        end if
        b%struct(ist)%geom(5) = list%dam_rate(id)
        if (list%dam_qon(id) > -9998.0) then
          if (list%dam_qon(id) < 0.0) then
            call par_stop("list_struct_dam: dam_qon of dam "//itoa(id)//" must be >= 0")
          end if
          b%struct(ist)%qon = list%dam_qon(id)
        end if
        if (list%dam_qmax(id) > -9998.0) then
          if (list%dam_qmax(id) <= 0.0) then
            call par_stop("list_struct_dam: dam_qmax of dam "//itoa(id)//" must be > 0")
          end if
          b%struct(ist)%qcap = list%dam_qmax(id)
          if (b%struct(ist)%qon >= 0.0 .and. b%struct(ist)%qcap < b%struct(ist)%qon) then
            call par_stop("list_struct_dam: dam_qmax of dam "//itoa(id) &
                          //" (the maximum release) must be >= dam_qon")
          end if
        end if
        if (.not. have_base .and. (b%struct(ist)%qon >= 0.0 .or. b%struct(ist)%qcap >= 0.0)) then
          call par_stop("list_struct_dam: dam_qon / dam_qmax of pass-through lake "//itoa(id) &
                        //" need storage (give dam_hv or dam_hmin)")
        end if
      case (3)      ! 自然調節(rating の3段階指定)
        n = 0
        do k = 1, size(list%dam_hq_rule, 2)
          if (list%dam_hq_rule(1,k,id) <= -9998.0) exit
          n = n + 1
        end do
        if (n >= 2) then
          ! (a) H-Q 折れ線
          allocate(b%struct(ist)%rule(1:2,1:n))
          b%struct(ist)%rule(1:2,1:n) = list%dam_hq_rule(1:2,1:n,id)
          b%struct(ist)%nrule = n
          do k = 1, n
            if (b%struct(ist)%rule(2,k) < 0.0) then
              call par_stop("list_struct_dam: dam_hq_rule discharge of dam "//itoa(id) &
                            //" must be >= 0")
            end if
            if (k >= 2) then
              if (b%struct(ist)%rule(1,k) <= b%struct(ist)%rule(1,k-1)) then
                call par_stop("list_struct_dam: dam_hq_rule water levels of dam "//itoa(id) &
                              //" must be monotonically increasing")
              end if
            end if
          end do
        else if (list%dam_ori_width(id) > -9998.0 .or. list%dam_ori_height(id) > -9998.0) then
          ! (b) オリフィス諸元 → 満管オリフィス √則の係数に前計算
          bw = list%dam_ori_width(id)
          d = list%dam_ori_height(id)
          zb = list%dam_ori_zbase(id)
          ce = merge(0.5, list%dam_ori_ce(id), list%dam_ori_ce(id) < -9998.0)
          if (bw <= 0.0 .or. d <= 0.0 .or. zb < -9998.0 .or. ce < 0.0) then
            call par_stop("list_struct_dam: orifice parameters of dam "//itoa(id) &
                          //" (dam_ori_width/height/zbase, optional ce) are invalid")
          end if
          b%struct(ist)%geom(6) = bw * d * sqrt(2.0 * p%gg / (1.0 + ce))
          b%struct(ist)%geom(7) = zb
        else if (list%dam_qmax(id) > 0.0) then
          ! (c) 計画最大放流量アンカーの √則: Q(H) = Qmax·√((H−zb)/(Hsur−zb))
          if (.not. have_sur) then
            call par_stop("list_struct_dam: the sqrt law (dam_qmax) of dam "//itoa(id) &
                          //" requires a surcharge level (dam_hv or dam_hsur)")
          end if
          zb = merge(hmin, list%dam_zbase(id), list%dam_zbase(id) < -9998.0)
          if (zb >= hsur) then
            call par_stop("list_struct_dam: sqrt-law base elevation (dam_zbase) of dam " &
                          //itoa(id)//" must be below the surcharge level")
          end if
          b%struct(ist)%geom(6) = list%dam_qmax(id) / sqrt(hsur - zb)
          b%struct(ist)%geom(7) = zb
        else
          call par_stop("list_struct_dam: dam "//itoa(id)//" (mode 3 = natural regulation) " &
                        //"requires one of dam_hq_rule, orifice parameters, or dam_qmax")
        end if
      case (4)      ! 放流量の時系列(実績の再生。§132)
        call read_dam_series(p, list%fn_dam_qout_val(id), list%dam_qout_val, id, &
                             "dam_qout_val", b%struct(ist)%nts, b%struct(ist)%ts)
        do k = 1, b%struct(ist)%nts
          if (b%struct(ist)%ts(2,k) < 0.0) then
            call par_stop("list_struct_dam: release time series of dam "//itoa(id) &
                          //" must be >= 0")
          end if
        end do
      case (5)      ! 貯水位の時系列(実績の再生。§132)
        call read_dam_series(p, list%fn_dam_h_val(id), list%dam_h_val, id, &
                             "dam_h_val", b%struct(ist)%nts, b%struct(ist)%ts)
        do k = 1, b%struct(ist)%nts
          if (b%struct(ist)%ts(2,k) < hmin .or. &
              (have_sur .and. b%struct(ist)%ts(2,k) > hsur)) then
            call par_stop("list_struct_dam: water-level time series of dam "//itoa(id) &
                          //" must lie between the minimum and surcharge levels")
          end if
        end do
      case (6)      ! 外部運転(BMI の目標放流量。初期値 dam_q0、省略時 0。§133)
        if (list%dam_q0(id) > -9998.0) then
          if (list%dam_q0(id) < 0.0) then
            call par_stop("list_struct_dam: dam_q0 of dam "//itoa(id) &
                          //" (mode 6: the release until a target is set from outside) must be >= 0")
          end if
          b%struct(ist)%qext = list%dam_q0(id)
        else
          b%struct(ist)%qext = 0.0
        end if
        call par_info(" note: dam "//itoa(id)//" (f_dam_mode=6) is operated from outside (BMI); " &
                      //"until a target release is set, it releases "//rtoa(b%struct(ist)%qext) &
                      //" m3/s (dam_q0)")
      case default
        call par_stop("list_struct_dam: f_dam_mode of dam "//itoa(id)//" must be " &
                      //"1(constant release), 2(constant-ratio cut), 3(natural regulation), " &
                      //"4(release time series), 5(water-level time series) or " &
                      //"6(external operation via BMI): "//itoa(list%f_dam_mode(id)))
    end select

    ! モード1,2の但し書き・スピルはサーチャージ水位を要する(例外:
    ! 素通し rate=1.0 は貯留が動かないため不要。lake_plan.md §3.3)。
    ! モード2 の放流量の上限(dam_qmax)は上限を超えた流入を貯めるので、
    ! rate=1.0 でもサーチャージ水位を要する(§132)
    if (.not. have_sur) then
      if (b%struct(ist)%dmode == 1 .or. &
          (b%struct(ist)%dmode == 2 .and. b%struct(ist)%geom(5) < 1.0)) then
        call par_stop("list_struct_dam: dam/lake "//itoa(id)//" (f_dam_mode=1, or 2 with " &
                      //"dam_rate<1) requires a surcharge level (dam_hv or dam_hsur)")
      end if
      if (b%struct(ist)%dmode == 2 .and. b%struct(ist)%qcap >= 0.0) then
        call par_stop("list_struct_dam: dam/lake "//itoa(id)//" (f_dam_mode=2 with dam_qmax) " &
                      //"requires a surcharge level (dam_hv or dam_hsur)")
      end if
    end if

    ! 折れ線未確保の種別も law 実引数の形を保つ(ダムは law 不使用だが統一)
    if (.not. allocated(b%struct(ist)%rule)) then
      allocate(b%struct(ist)%rule(1:2,1:1), source = 0.0)
      b%struct(ist)%nrule = merge(b%struct(ist)%nrule, 1, b%struct(ist)%nrule > 0)
    end if

    !--- 但し書き開始水位(モード1,2。省略時=最低+0.9×(サーチャージ−最低)。
    !    サーチャージなしの湖沼は番兵(発動しない)---
    if (have_sur) then
      if (list%dam_tadashigaki(id) > -9998.0) then
        htad = list%dam_tadashigaki(id)
      else
        htad = hmin + 0.9 * (hsur - hmin)
      end if
      if (htad <= hmin .or. htad >= hsur) then
        call par_stop("list_struct_dam: emergency-release start level (dam_tadashigaki) of dam " &
                      //itoa(id)//" must be strictly between the minimum and surcharge levels")
      end if
      b%struct(ist)%geom(3) = struct_v_of_h(b%struct(ist), htad)
    else
      if (list%dam_tadashigaki(id) > -9998.0) then
        call par_stop("list_struct_dam: dam_tadashigaki of dam/lake "//itoa(id) &
                      //" requires a surcharge level (dam_hv or dam_hsur)")
      end if
      b%struct(ist)%geom(3) = 0.9 * vbig
    end if

    !--- 制限水位(モード1,2。運転の放流が下げない床。省略時は Vmin =
    !    従来の死水の下限で、clamp の式も値も従来と同じ = ビット一致。§132)。
    !    但し書きの開始水位より低いこと(床の上で但し書きが始まる順序) ---
    b%struct(ist)%vfl = b%struct(ist)%geom(1)
    if (list%dam_hlim(id) > -9998.0) then
      if (.not. have_base) then
        call par_stop("list_struct_dam: dam_hlim of pass-through lake "//itoa(id) &
                      //" needs storage (give dam_hv or dam_hmin)")
      end if
      hlim = list%dam_hlim(id)
      if (hlim < hmin) then
        call par_stop("list_struct_dam: restricted level (dam_hlim) of dam "//itoa(id) &
                      //" must not be below the minimum level")
      end if
      if (have_sur) then
        if (hlim >= htad) then
          call par_stop("list_struct_dam: restricted level (dam_hlim) of dam "//itoa(id) &
                        //" must be below the emergency-release start level (dam_tadashigaki)")
        end if
      end if
      b%struct(ist)%vfl = struct_v_of_h(b%struct(ist), hlim)
    end if

    !--- 初期水位(省略時=最低水位=空虚。貯水位の時系列(モード5)は時系列の
    !    計算開始時刻 t0 の値 = 記録の水位から立ち上がりなく追従する。§132。
    !    参照構造物は貯留を持たない) ---
    if (.not. is_ref) then
      if (list%dam_h_init(id) > -9998.0) then
        if (.not. have_base) then
          call par_stop("list_struct_dam: dam_h_init of pass-through lake "//itoa(id) &
                        //" requires dam_hv or dam_hmin (a pass-through lake holds no storage)")
        end if
        hini = list%dam_h_init(id)
      else if (b%struct(ist)%dmode == 5) then
        hini = interp_series(b%struct(ist)%ts, b%struct(ist)%nts, p%t0)
      else
        hini = hmin
      end if
      if (have_base) then
        if (hini < hmin .or. (have_sur .and. hini > hsur)) then
          call par_stop("list_struct_dam: initial water level (dam_h_init) of dam "//itoa(id) &
                        //" must be between the minimum and surcharge levels")
        end if
      end if
      b%struct(ist)%geom(8) = struct_v_of_h(b%struct(ist), hini)

      ! 設定の見落としの注意(表示だけで結果は変えない。§132):
      ! (1) 一定量放流(モード1)と洪水調節開始流量つきのモード2は、流入が
      !     少ない間も放流して床まで下げる。初期水位が最低水位より高いのに
      !     床(dam_hlim)がなければ、洪水の前に最低水位まで下げる
      ! (2) 放流量の時系列(モード4)で初期水位を省略すると空虚から始まる
      if (have_base .and. hini > hmin .and. list%dam_hlim(id) <= -9998.0 .and. &
          (b%struct(ist)%dmode == 1 .or. &
           (b%struct(ist)%dmode == 2 .and. b%struct(ist)%qon >= 0.0))) then
        call par_info(" note: dam "//itoa(id)//" starts above its minimum level but has no " &
                      //"dam_hlim; its rule releases can lower it to the minimum level " &
                      //"(give dam_hlim = the restricted level to keep the water above it)")
      end if
      if ((b%struct(ist)%dmode == 4 .or. b%struct(ist)%dmode == 6) &
          .and. list%dam_h_init(id) <= -9998.0) then
        call par_info(" note: dam "//itoa(id)//" (f_dam_mode="//itoa(b%struct(ist)%dmode) &
                      //") starts at the minimum level because dam_h_init is not given")
      end if
    end if

    !--- 湖水位の地下水頭強制(dam_gw。gwflow 側の前提は
    !    m_boundary_dam_gwcheck が gwflow init 後に検査する) ---
    if (list%dam_gw(id) == 1) then
      if (.not. have_base) then
        call par_stop("list_struct_dam: dam_gw of pass-through lake "//itoa(id) &
                      //" is not possible (it holds no water level)")
      end if
      b%struct(ist)%gwf = 1
    end if

  end do
  if (allocated(lmap)) deallocate(lmap)

  ! ため池(rscap>0)・河道幅(wrw>0)セルの不許可(hrs・体積換算の機構が
  ! 競合するため)。帯配布データの判定は所有ランク+allreduce → collective 停止
  n = 0
  do id = 1, ndam
    ist = ofs + id
    do k = 1, b%struct(ist)%ncin + b%struct(ist)%ncout
      if (k <= b%struct(ist)%ncin) then
        i = b%struct(ist)%cin(1,k)
        j = b%struct(ist)%cin(2,k)
      else
        i = b%struct(ist)%cout(1,k-b%struct(ist)%ncin)
        j = b%struct(ist)%cout(2,k-b%struct(ist)%ncin)
      end if
      if (j >= dcp%js .and. j <= dcp%je) then
        if (g%rscap(i,j) > 0.0) n = max(n, id)
        if (g%width_active) then
          if (g%wrw(i,j) > 0.0) n = max(n, id)
        end if
      end if
    end do
  end do
  call par_allreduce_maxi(n)
  if (n > 0) then
    call par_stop("list_struct_dam: dam "//itoa(n)//" has pond (rscap>0) or channel width " &
                  //"(wrw>0) cells, these cannot be combined with dam cell sets")
  end if

  !--- ダム CSV の初期化(rank0 のみ) ---
  if (.not. is_root) return
  call sysdep_mkdir(trim(p%dir_result)//"/dams")
  do id = 1, ndam
    ist = ofs + id
    write(cun, '(i4.4)') id
    fn = trim(p%dir_result)//"/dams/"//"dam"//cun//trim(p%outfn_suffix)//".csv"
    open(newunit=un, file=trim(fn), status='replace')
    write(un, '("# dam number =,",i3)') id
    write(un, '("# mode =,",i3)') b%struct(ist)%dmode
    if (b%struct(ist)%lref > 0) then
      write(un, '("# lake =,",i3)') b%struct(ist)%lref - ofs   ! 参照先湖沼の番号
    end if
    write(un, '("# Vmin(m3) =,",es14.6,", Vmax(m3) =,",es14.6)') &
          es_out(b%struct(ist)%geom(1)), es_out(b%struct(ist)%geom(2))
    write(un, '("# t(hour), t(min), H(m), V(m3), Qin(m3/s), Qout(m3/s), Qspill(m3/s), Qgw(m3/s)")')
    b%struct(ist)%un = un
  end do

end subroutine


!----------------------------------------------------------------------
! ダムの時系列(モード4: 放流量、モード5: 貯水位。§132)を読む。
!   ファイル指定(各行 "時刻(min) 値")が namelist より優先(境界条件の
!   時系列と同じ規約)。時刻は秒に換算する。補間は interp_series(線形。
!   範囲外は端の値)。同じ時刻の点を重ねると、その時刻で値が段に変わる
!   (interp_series は後ろの点から補間を始める)ので、時刻の減少だけを止める
!----------------------------------------------------------------------
subroutine read_dam_series(p, fname, val, id, what, nts, ts)
  type(t_sysparam), intent(in) :: p
  character(len=*), intent(in) :: fname     ! ファイル名(空 = namelist の値)
  real, intent(in) :: val(:,:,:)            ! namelist の時系列 (1:2, 点, 構造物番号)
  integer, intent(in) :: id                 ! ダム番号
  character(len=*), intent(in) :: what      ! パラメータ名(表示用)
  integer, intent(out) :: nts
  real, allocatable, intent(out) :: ts(:,:)
  integer :: n, k

  if (len_trim(fname) > 0) then
    call read_val_file2(trim(p%dir_data)//"/"//trim(fname), nts, ts)
  else
    n = 0
    do k = 1, size(val, 2)
      if (val(1,k,id) <= -9998.0) exit          ! 番兵で終端
      n = n + 1
    end do
    allocate(ts(1:2,1:max(n,1)))
    ts(1,1:n) = val(1,1:n,id) * 60              ! 分を秒に換算
    ts(2,1:n) = val(2,1:n,id)
    nts = n
  end if
  if (nts <= 0) then
    call par_stop("list_struct_dam: dam "//itoa(id)//" requires a time series ("//what &
                  //" or fn_"//what//")")
  end if
  do k = 2, nts
    if (ts(1,k) < ts(1,k-1)) then
      call par_stop("list_struct_dam: times of "//what//" of dam "//itoa(id) &
                    //" must not decrease")
    end if
  end do

end subroutine


!----------------------------------------------------------------------
! モード2 の洪水調節開始流量・放流量の上限つきの目標放流体積(§132)。
!   流入 Qin ≤ Qon: Qon(床では呼び出し側の clamp で流入をそのまま流す
!                   = 貯水位を保つ。床より上なら Qon で床まで戻す)
!   流入 Qin > Qon: min(Qon + r(Qin − Qon), Qmax)(一定率一定量放流方式の
!                   ピークまでの形。ピーク後の一定量は持たない)
!   Qon の指定なしは 0(純粋な一定率 r·Qin に上限だけを掛ける)、Qmax の
!   指定なしは上限なし。Qin = Qon で連続。履歴を持たない(V にも依らない
!   純関数。但し書きのランプは呼び出し側で重ねる)
!----------------------------------------------------------------------
function dam_rate_target(st, a, dt) result(vt)
  type(t_structure), intent(in) :: st
  real, intent(in) :: a                     ! この歩の吸収体積 (m3)
  real, intent(in) :: dt                    ! 時間刻み (s)
  real :: vt                                ! 目標放流体積 (m3)
  real :: qin, qon, q

  qin = a / dt
  qon = max(st%qon, 0.0)
  if (qin <= qon) then
    q = qon
  else
    q = qon + st%geom(5) * (qin - qon)
    if (st%qcap >= 0.0) q = min(q, st%qcap)
  end if
  vt = q * dt

end function


!----------------------------------------------------------------------
! HV 曲線の補間: 水位 → 貯水量(範囲外は端値。単調増加を init で検証済み)
!----------------------------------------------------------------------
function dam_v_of_h(hv, nhv, h) result(v)
  real, intent(in) :: hv(:,:)
  integer, intent(in) :: nhv
  real, intent(in) :: h
  real :: v
  v = interp_series(hv, nhv, h)
end function


!----------------------------------------------------------------------
! HV 曲線の逆補間: 貯水量 → 水位(範囲外は端値)
!----------------------------------------------------------------------
function dam_h_of_v(hv, nhv, v) result(h)
  real, intent(in) :: hv(:,:)
  integer, intent(in) :: nhv
  real, intent(in) :: v
  real :: h
  integer :: k

  if (v <= hv(2,1)) then
    h = hv(1,1)
  else if (v > hv(2,nhv)) then
    h = hv(1,nhv)
  else
    h = hv(1,nhv)
    do k = 2, nhv
      if (v < hv(2,k)) then
        h = hv(1,k-1) + (v - hv(2,k-1)) / (hv(2,k) - hv(2,k-1)) &
                        * (hv(1,k) - hv(1,k-1))
        exit
      end if
    end do
  end if

end function


!----------------------------------------------------------------------
! 構造物単位の HV 変換(折れ線 HV / 自動線形 HV / 基準なしを分岐)。
!   線形: V = A×(H−hmin)(hmin 未満は 0 = 死水床)、H = hmin + V/A。
!   A = geom(9)、hmin = geom(10)。基準なし(素通し)は 0 を返す
!   (素通しは貯留が動かないため診断値のみ。水位固定湖沼は dam_sink が
!   扱い、ここへは到達しない)
!----------------------------------------------------------------------
function struct_v_of_h(st, h) result(v)
  type(t_structure), intent(in) :: st
  real, intent(in) :: h
  real :: v
  if (st%nhv >= 2) then
    v = dam_v_of_h(st%hv, st%nhv, h)
  else if (st%geom(9) > 0.0) then
    v = st%geom(9) * max(h - st%geom(10), 0.0)
  else
    v = 0.0
  end if
end function


function struct_h_of_v(st, v) result(h)
  type(t_structure), intent(in) :: st
  real, intent(in) :: v
  real :: h
  if (st%nhv >= 2) then
    h = dam_h_of_v(st%hv, st%nhv, v)
  else if (st%geom(9) > 0.0) then
    h = st%geom(10) + max(v, 0.0) / st%geom(9)
  else
    h = 0.0
  end if
end function


!----------------------------------------------------------------------
! ダムの初期貯留を s%hrs に投入する(フレッシュラン時のみ。
! restore 時は復元された hrs をそのまま使う=状態は hrs で完結)。
! 初期貯水量 V_init を捕捉帯セルへ体積等分し、水深換算(/gv)で置く
!----------------------------------------------------------------------
module subroutine m_boundary_dam_seed(b, p, g, s)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real(r64) :: vrow(dcp%js:dcp%je), v8
  real :: vshare
  integer :: ist, k, i, j

  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_dam) cycle

    !--- 湖沼参照構造物: 貯留は参照先が持つ。診断は参照先の値を写す
    !    (参照先は小さい番号=このループで処理済み) ---
    if (b%struct(ist)%lref > 0) then
      b%struct(ist)%dv = b%struct(b%struct(ist)%lref)%dv
      b%struct(ist)%dh = b%struct(b%struct(ist)%lref)%dh
      cycle             ! lref は namelist 由来で全ランク同一 = collective 安全
    end if

    !--- 水位固定湖沼: 貯留なし(hrs は常に 0)。診断は固定水位のみ ---
    if (b%struct(ist)%dmode == 0) then
      b%struct(ist)%dv = 0.0
      b%struct(ist)%dh = b%struct(ist)%geom(10)
      cycle             ! dmode は namelist 由来で全ランク同一 = collective 安全
    end if

    !--- 初期貯留の投入(フレッシュランのみ。restore は復元 hrs を使う) ---
    if (p%f_state_restore <= 0 .and. b%struct(ist)%geom(8) > 0.0) then
      vshare = b%struct(ist)%geom(8) / b%struct(ist)%ncin
      do k = 1, b%struct(ist)%ncin
        i = b%struct(ist)%cin(1,k)
        j = b%struct(ist)%cin(2,k)
        if (j < dcp%js .or. j > dcp%je) cycle
        s%hrs(i,j) = vshare / (s%gv(i,j) * g%dx * g%dy)
      end do
    end if

    !--- 初期診断(V, H)を hrs から算定(CSV の初期行用。フレッシュ・
    !    restore とも。決定的総和=全ランク同値。§22)---
    vrow = 0.0_r64
    do k = 1, b%struct(ist)%ncin
      i = b%struct(ist)%cin(1,k)
      j = b%struct(ist)%cin(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      vrow(j) = vrow(j) + real(s%hrs(i,j) * s%gv(i,j) * g%dx * g%dy, r64)
    end do
    call par_sum_rows(vrow, v8)
    b%struct(ist)%dv = real(v8)
    b%struct(ist)%dh = struct_h_of_v(b%struct(ist), b%struct(ist)%dv)
  end do

end subroutine


!----------------------------------------------------------------------
! ダムの毎ステップ運転(boundary_h のダム節から呼ばれる。§22)
!   呼び出し側が構築した行部分和(vabs_row = この歩の吸収体積、
!   vrow = 吸収後の hrs 総体積)を決定的総和(par_sum_rows。np に依らず
!   ビット同一)し、運転ルールで引き落とし体積を決めて、担当帯の hrs を
!   比例縮小する(比率は全ランク同値 → 決定的)。
!   吸収スプリッタ(モード2): その歩の吸収 A に対し r_eff·A を放流。
!   遅れゼロ・履歴状態ゼロ(r_eff は V の純関数)。
!   但し書き(モード1,2): V_tad→Vmax の間で放流を流入へ線形漸増。
!   サーチャージ超過は強制スピル。引き落とし下限は床 vfl(制限水位
!   dam_hlim の貯水量。省略時は Vmin = 死水)。
!   時系列モード(§132): 4 = その時刻の放流量、5 = この歩の終わりの貯水量を
!   目標水位の貯水量に合わせる放流(流入が足りなければ 0)。時刻は s%t
!   (この歩の終わりの時刻。境界条件の時系列と同じ時相)。但し書きなし
!----------------------------------------------------------------------
module subroutine dam_operate(b, ist, p, g, s, vabs_row, vrow, vdraw)
  type(t_boundary), intent(inout) :: b
  integer, intent(in) :: ist
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real(r64), intent(in) :: vabs_row(dcp%js:)
  real(r64), intent(in) :: vrow(dcp%js:)
  real, intent(out) :: vdraw
  real(r64) :: vnow8, a8
  real :: vnow, a, vfl, vmax, vtad, ramp, reff, vt, vrel, vspill, ratio, hh
  integer :: k, i, j
  if (g%initialized) continue  ! 引数未使用の警告を抑制

  call par_sum_rows(vabs_row, a8)
  call par_sum_rows(vrow, vnow8)
  a = real(a8)
  vnow = real(vnow8)

  vfl = b%struct(ist)%vfl            ! 床(省略時 = Vmin = geom(1))
  vmax = b%struct(ist)%geom(2)
  vtad = b%struct(ist)%geom(3)

  ! 但し書きランプ(V_tad → Vmax で 0 → 1)
  ramp = min(max((vnow - vtad) / (vmax - vtad), 0.0), 1.0)

  select case (b%struct(ist)%dmode)
    case (1)      ! 一定量放流(+但し書き: 放流を流入へ漸増)
      vt = b%struct(ist)%geom(4) * p%dt
      vt = vt + ramp * max(a - vt, 0.0)
    case (2)
      if (b%struct(ist)%qon < 0.0 .and. b%struct(ist)%qcap < 0.0) then
        ! 一定率カット(吸収スプリッタ+但し書き。従来の経路)
        reff = b%struct(ist)%geom(5) + (1.0 - b%struct(ist)%geom(5)) * ramp
        vt = reff * a
      else
        ! 洪水調節開始流量・放流量の上限つき(一定率一定量放流方式のピークまでの形。
        ! §132)+但し書き
        vt = dam_rate_target(b%struct(ist), a, p%dt)
        vt = vt + ramp * max(a - vt, 0.0)
      end if
    case (4)      ! 放流量の時系列(実績の再生。§132)
      vt = max(interp_series(b%struct(ist)%ts, b%struct(ist)%nts, s%t), 0.0) * p%dt
    case (5)      ! 貯水位の時系列(この歩の終わりの貯水量 = 目標水位の貯水量。§132)
      vt = max(vnow - struct_v_of_h(b%struct(ist), &
               interp_series(b%struct(ist)%ts, b%struct(ist)%nts, s%t)), 0.0)
    case (6)      ! 外部運転: BMI の目標放流量(0 以上を set が保証。§133)
      vt = b%struct(ist)%qext * p%dt
    case default  ! 3: 自然調節 = rating(H(V))
      hh = struct_h_of_v(b%struct(ist), vnow)
      if (b%struct(ist)%nrule >= 2) then
        vt = interp_series(b%struct(ist)%rule, b%struct(ist)%nrule, hh) * p%dt
      else
        vt = b%struct(ist)%geom(6) * sqrt(max(hh - b%struct(ist)%geom(7), 0.0)) * p%dt
      end if
  end select

  ! 引き落とし下限(床 = 制限水位、省略時は死水)とサーチャージ超過の強制スピル
  vrel = min(vt, max(vnow - vfl, 0.0))
  vspill = max(vnow - vrel - vmax, 0.0)
  vdraw = vrel + vspill

  ! 担当帯の捕捉帯セル hrs を比例縮小(比率は全ランク同値 → 決定的。
  ! vdraw <= vnow が上の式で保証される)
  if (vdraw > 0.0 .and. vnow > 0.0) then
    ratio = 1.0 - vdraw / vnow
    do k = 1, b%struct(ist)%ncin
      i = b%struct(ist)%cin(1,k)
      j = b%struct(ist)%cin(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      s%hrs(i,j) = s%hrs(i,j) * ratio
    end do
  else
    vdraw = 0.0
  end if

  ! 診断量(CSV 用。全ランク同値)
  b%struct(ist)%dv = vnow - vdraw
  b%struct(ist)%dh = struct_h_of_v(b%struct(ist), b%struct(ist)%dv)
  b%struct(ist)%dqin = a / p%dt
  b%struct(ist)%dqout = vrel / p%dt
  b%struct(ist)%dqsp = vspill / p%dt

end subroutine


!----------------------------------------------------------------------
! 水位固定湖沼の毎ステップ処理(boundary_h のダム節から呼ばれる。
! lake_plan.md §3.4)。呼び出し側が捕捉集合の到達水を消去済み
! (vabs_row = 消失体積の行部分和)。ここでは決定的総和で診断量だけを
! 更新する(貯留なし・放流なし。水位は固定値 geom(10))
!----------------------------------------------------------------------
module subroutine dam_sink(b, ist, p, vabs_row)
  type(t_boundary), intent(inout) :: b
  integer, intent(in) :: ist
  type(t_sysparam), intent(in) :: p
  real(r64), intent(in) :: vabs_row(dcp%js:)
  real(r64) :: a8

  call par_sum_rows(vabs_row, a8)
  b%struct(ist)%dv = 0.0
  b%struct(ist)%dh = b%struct(ist)%geom(10)
  b%struct(ist)%dqin = real(a8) / p%dt
  b%struct(ist)%dqout = 0.0
  b%struct(ist)%dqsp = 0.0

end subroutine


!----------------------------------------------------------------------
! 湖沼参照構造物(lref>0)の毎ステップ運転(§22 第2弾)。
!   参照先湖沼のこの歩の流入 A(= dqin×dt)と現在貯水量 V(= dv。直前の
!   引き落とし後)は dam_operate / 先行する dam_draw が全ランク同値に
!   更新済みなので、collective なしで自分の運転則の引き落とし体積を決め、
!   湖沼の捕捉集合 hrs を比例縮小する(比率は全ランク同値=決定的)。
!   スピルは参照先(主放流)が処理済み(V ≤ Vmax が保証される)ため
!   ここでは生じない。診断: 自分 = 放流量のみ(dqin=0)、湖沼 = V/H を更新
!----------------------------------------------------------------------
module subroutine dam_draw(b, ist, p, g, s, vdraw)
  type(t_boundary), intent(inout) :: b
  integer, intent(in) :: ist
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(out) :: vdraw
  real :: a, vnow, vfl, vmax, vtad, ramp, reff, vt, vrel, ratio, hh
  integer :: lk, k, i, j
  if (g%initialized) continue  ! 引数未使用の警告を抑制

  lk = b%struct(ist)%lref
  a = b%struct(lk)%dqin * p%dt      ! 湖沼のこの歩の吸収体積 (m3。全ランク同値)
  vnow = b%struct(lk)%dv            ! 直前の引き落とし後の貯水量 (m3。同値)

  vfl = b%struct(ist)%vfl           ! 床(自分の dam_hlim。省略時 = 湖沼の Vmin)
  vmax = b%struct(ist)%geom(2)
  vtad = b%struct(ist)%geom(3)

  ! 但し書きランプ(V_tad → Vmax で 0 → 1。dam_operate と同型)
  ramp = min(max((vnow - vtad) / (vmax - vtad), 0.0), 1.0)

  select case (b%struct(ist)%dmode)
    case (1)      ! 一定量放流(+但し書き)
      vt = b%struct(ist)%geom(4) * p%dt
      vt = vt + ramp * max(a - vt, 0.0)
    case (2)
      if (b%struct(ist)%qon < 0.0 .and. b%struct(ist)%qcap < 0.0) then
        ! 一定率カット(湖沼の流入 A に対する吸収スプリッタ。従来の経路)
        reff = b%struct(ist)%geom(5) + (1.0 - b%struct(ist)%geom(5)) * ramp
        vt = reff * a
      else
        ! 洪水調節開始流量・放流量の上限つき(湖沼の流入 A に対して。§132)+但し書き
        vt = dam_rate_target(b%struct(ist), a, p%dt)
        vt = vt + ramp * max(a - vt, 0.0)
      end if
    case (4)      ! 放流量の時系列(取水量などの実績の再生。§132)
      vt = max(interp_series(b%struct(ist)%ts, b%struct(ist)%nts, s%t), 0.0) * p%dt
    case (6)      ! 外部運転: BMI の目標放流量(取水などを外から運転。§133)
      vt = b%struct(ist)%qext * p%dt
    case default  ! 3: 自然調節 = rating(H(V))(5 は init が止める)
      hh = struct_h_of_v(b%struct(ist), vnow)
      if (b%struct(ist)%nrule >= 2) then
        vt = interp_series(b%struct(ist)%rule, b%struct(ist)%nrule, hh) * p%dt
      else
        vt = b%struct(ist)%geom(6) * sqrt(max(hh - b%struct(ist)%geom(7), 0.0)) * p%dt
      end if
  end select

  ! 引き落とし下限(床 = 制限水位、省略時は死水)。スピルは参照先が処理済み
  vrel = min(vt, max(vnow - vfl, 0.0))
  vdraw = vrel

  ! 湖沼の捕捉集合 hrs を比例縮小(比率は全ランク同値 → 決定的)
  if (vdraw > 0.0 .and. vnow > 0.0) then
    ratio = 1.0 - vdraw / vnow
    do k = 1, b%struct(lk)%ncin
      i = b%struct(lk)%cin(1,k)
      j = b%struct(lk)%cin(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      s%hrs(i,j) = s%hrs(i,j) * ratio
    end do
  else
    vdraw = 0.0
  end if

  ! 診断量(CSV 用。全ランク同値)。湖沼の V/H も引き落とし後へ更新
  b%struct(lk)%dv = vnow - vdraw
  b%struct(lk)%dh = struct_h_of_v(b%struct(lk), b%struct(lk)%dv)
  b%struct(ist)%dv = b%struct(lk)%dv
  b%struct(ist)%dh = b%struct(lk)%dh
  b%struct(ist)%dqin = 0.0
  b%struct(ist)%dqout = vrel / p%dt
  b%struct(ist)%dqsp = 0.0

end subroutine


!----------------------------------------------------------------------
! ダム CSV の1行出力(記録間隔で m_main から呼ばれる。rank0 のみ。
! 値は dam_operate が決定的総和で全ランク同値に更新済み)
!----------------------------------------------------------------------
module subroutine m_boundary_dam_record(b, p, s)
  type(t_boundary), intent(in) :: b
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer :: ist, un
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  if (.not. is_root) return
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_dam) cycle
    un = b%struct(ist)%un
    if (un == 0) cycle           ! 0 = 未開設(newunit は負値を返す)
    ! 時刻の 2 列は、幅に収まらないとても長い時刻では最小幅で全桁を書く(ftoa_fit。§160.5)
    write(un, '(a,",",a,",",f13.4,",",es15.7,4(",",f13.4))') &
          ftoa_fit(s%t / 3600, 'f13.4'), ftoa_fit(s%t / 60, 'f13.4'), b%struct(ist)%dh, es_out(b%struct(ist)%dv), &
          b%struct(ist)%dqin, b%struct(ist)%dqout, b%struct(ist)%dqsp, &
          b%struct(ist)%dqgw
    flush(un)   ! 1 行ごとにディスクへ出す(途中で止めた計算でも、止める直前の記録まで残る。§277)
  end do

end subroutine


!----------------------------------------------------------------------
! ポンプ・カルバート・分水の流量の台帳の1行出力(記録間隔で m_main から全ランクが
! 呼ぶ。collective なし。書くのは rank0。§156)。列:
!   Q       前の行からの平均流量 (m3/s) = 実際に送った体積の差 / 経過時間
!           (取水側の吸い上げ制限の後の実体積。最初の行は 0)
!   V       実際に送った体積の累積 (m3。この計算の開始時刻から)
!   Qtarget 最後のステップの目標流量 (m3/s。水理則・開度・フラップ・均衡上限の後)
!   ref_in / ref_out  最後のステップの代表セルの基準値(カルバート・分水は水位 η、
!           ポンプは f_ref・f_pump_src に従う取水側の値で ref_out は 0。最初の行は 0)
! Q・V・Qtarget は符号付き(+ = 取水側 → 吐口側。カルバートの逆流は負)。
! 値は全ランク同値(転送体積・基準値は総和 allreduce の後の値)で、控え(vrec・
! st_trec)も全ランクで更新する
!----------------------------------------------------------------------
module subroutine m_boundary_struct_record(b, p, s)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(in) :: s
  integer :: ist
  real(r64) :: tnow, dtr
  real :: qm
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  if (b%nstruct <= 0) return
  tnow = real(s%t, r64)
  dtr = tnow - b%st_trec
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind == e_struct_dam) cycle
    qm = 0.0
    if (b%st_trec >= 0.0_r64 .and. dtr > 0.0_r64) then
      qm = real((b%struct(ist)%vsum - b%struct(ist)%vrec) / dtr)
    end if
    if (is_root .and. b%struct(ist)%un /= 0) then
      ! es_out: 指数が 3 桁になる微小値(|x| < 1e-99)を 0 にして CSV の書式を保つ。時刻の 2 列は、
      ! 幅に収まらないとても長い時刻では最小幅で全桁を書く(ftoa_fit。§160.5)
      write(b%struct(ist)%un, '(a,",",a,5(",",es15.7))') &
            ftoa_fit(s%t / 3600, 'f13.4'), ftoa_fit(s%t / 60, 'f13.4'), es_out(qm), es_out(real(b%struct(ist)%vsum)), &
            es_out(b%struct(ist)%q), es_out(b%struct(ist)%refu), es_out(b%struct(ist)%refd)
      flush(b%struct(ist)%un)   ! 1 行ごとにディスクへ出す(§277)
    end if
    b%struct(ist)%vrec = b%struct(ist)%vsum
  end do
  b%st_trec = tnow

end subroutine


!----------------------------------------------------------------------
! 湖水位の地下水頭強制(dam_gw)の前提検査(m_main が gwflow init 後に
! 呼ぶ。強制は側方 Boussinesq の水頭 H=(z−sd)+hg/sy を規定するため、
! fn_gwflow の側方流 f_gwlateral=1 が必須)
!----------------------------------------------------------------------
module subroutine m_boundary_dam_gwcheck(b, gw_ok)
  type(t_boundary), intent(in) :: b
  logical, intent(in) :: gw_ok
  integer :: ist

  if (gw_ok) return
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_dam) cycle
    if (b%struct(ist)%gwf > 0) then
      call par_stop("list_struct_dam: dam_gw requires groundwater flow with the lateral " &
                    //"model (fn_gwflow with f_gwlateral=1)")
    end if
  end do

end subroutine


!----------------------------------------------------------------------
! 湖水位の地下水頭強制の適用(§22 第3弾。lake_plan.md §7 段階(i))。
!   m_main が gwflow と同周期(mod(it, idt_gwflow)=0)で m_gwflow_calc_vert の
!   直前に呼ぶ。dam_gw=1 の湖沼の湖面セルで、層1の地下水量 hg を
!     hg_f = min(cap, max(0, sy0·(H_lake − (z − sd))))、cap = sd·sy0
!   に規定する(Dirichlet。hg ≤ cap の頭打ち=湖水深分の過圧は表現
!   しない近似。cap 内に収まるため側方流の安定条件の上界も不変)。
!   差分体積(需要 vdem = Σ(hg_f − hg)·セル面積。hg はセル面積あたり(§148.7)。
!   正 = 湖→地下水)は
!   行部分和+par_sum_rows で決定的に集計し、貯留湖沼は V と交換する:
!     湖→地下水: hrs を比例縮小(V 不足時は係数 f = V/vdem で強制を
!                比例縮小=枯渇まで)
!     地下水→湖: hrs へセル等分で加算
!   水位固定湖沼は計上のみ(消失/湧出。海域マスクと同じ意味論)。
!   湖水位はステップ開始側の診断値 dh(dam_apply 更新後=全ランク同値)。
!   履歴状態なし(毎回現在状態から評価)= save/restore 対象外
!----------------------------------------------------------------------
module subroutine m_boundary_dam_gwforce(b, p, g, s, dts)
  type(t_boundary), intent(inout) :: b
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  real, intent(in) :: dts
  real(r64) :: vrow(dcp%js:dcp%je), vdem8
  real :: hlake, cap, hf, vdem, f, vap, ratio, vshare, acell
  integer :: ist, k, i, j
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  acell = g%dx * g%dy
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_dam) cycle
    if (b%struct(ist)%gwf <= 0) cycle
    hlake = b%struct(ist)%dh

    !--- 需要(規定値との差分体積)の決定的集計 ---
    vrow = 0.0_r64
    do k = 1, b%struct(ist)%ncin
      i = b%struct(ist)%cin(1,k)
      j = b%struct(ist)%cin(2,k)
      if (j < dcp%js .or. j > dcp%je) cycle
      cap = s%sd(i,j) * g%sy0
      hf = min(max(g%sy0 * (hlake - (s%z(i,j) - s%sd(i,j))), 0.0), cap)
      vrow(j) = vrow(j) + real(hf - s%hg(i,j), r64) * real(acell, r64)   ! gv を掛けない(§192.3)
    end do
    call par_sum_rows(vrow, vdem8)
    vdem = real(vdem8)

    !--- 供給制限(貯留湖沼の湖→地下水は V まで。地下水→湖と水位固定は無制限) ---
    f = 1.0
    if (b%struct(ist)%dmode > 0 .and. vdem > 0.0) then
      if (b%struct(ist)%dv <= 0.0) then
        f = 0.0
      else if (vdem > b%struct(ist)%dv) then
        f = b%struct(ist)%dv / vdem
      end if
    end if
    vap = f * vdem                       ! 実適用量(全ランク同値)

    !--- hg の規定(係数 f で比例適用) ---
    if (f > 0.0) then
      do k = 1, b%struct(ist)%ncin
        i = b%struct(ist)%cin(1,k)
        j = b%struct(ist)%cin(2,k)
        if (j < dcp%js .or. j > dcp%je) cycle
        cap = s%sd(i,j) * g%sy0
        hf = min(max(g%sy0 * (hlake - (s%z(i,j) - s%sd(i,j))), 0.0), cap)
        s%hg(i,j) = s%hg(i,j) + f * (hf - s%hg(i,j))
      end do
    end if

    !--- 貯留湖沼の V との交換(hrs へ反映。水位固定湖沼は計上のみ) ---
    if (b%struct(ist)%dmode > 0 .and. vap /= 0.0) then
      if (vap > 0.0) then
        ratio = (b%struct(ist)%dv - vap) / b%struct(ist)%dv   ! f の定義より 0 <= ratio < 1
        do k = 1, b%struct(ist)%ncin
          i = b%struct(ist)%cin(1,k)
          j = b%struct(ist)%cin(2,k)
          if (j < dcp%js .or. j > dcp%je) cycle
          s%hrs(i,j) = s%hrs(i,j) * ratio
        end do
      else
        vshare = -vap / b%struct(ist)%ncin
        do k = 1, b%struct(ist)%ncin
          i = b%struct(ist)%cin(1,k)
          j = b%struct(ist)%cin(2,k)
          if (j < dcp%js .or. j > dcp%je) cycle
          s%hrs(i,j) = s%hrs(i,j) + vshare / (s%gv(i,j) * acell)
        end do
      end if
      b%struct(ist)%dv = b%struct(ist)%dv - vap
      b%struct(ist)%dh = struct_h_of_v(b%struct(ist), b%struct(ist)%dv)
    end if

    b%struct(ist)%dqgw = vap / dts
  end do

end subroutine

!======================================================================
! BMI 向けのダムの量の読み書き(§133。m_main_get_dam / m_main_set_dam が使う)
!   ダムの並びは &list_struct_dam の番号順(b%struct のダムの部分の並び)。
!   値はすべて全ランク同値の診断量・設定値なので collective を含まない
!======================================================================

module function m_boundary_dam_count(b) result(n)
  type(t_boundary), intent(in) :: b
  integer :: n
  integer :: ist
  n = 0
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind == e_struct_dam) n = n + 1
  end do
end function


module function m_boundary_dam_has_ext(b) result(yes)
  type(t_boundary), intent(in) :: b
  logical :: yes
  integer :: ist
  yes = .false.
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind == e_struct_dam .and. b%struct(ist)%dmode == 6) yes = .true.
  end do
end function


module subroutine m_boundary_dam_get(b, what, vals)
  type(t_boundary), intent(in) :: b
  character(len=*), intent(in) :: what
  real, intent(out) :: vals(:)
  integer :: ist, k
  vals = 0.0
  k = 0
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_dam) cycle
    k = k + 1
    if (k > size(vals)) exit
    select case (trim(what))
      case ('h')
        vals(k) = b%struct(ist)%dh
      case ('v')
        vals(k) = b%struct(ist)%dv
      case ('qin')
        vals(k) = b%struct(ist)%dqin
      case ('qout')
        vals(k) = b%struct(ist)%dqout
      case ('qsp')
        vals(k) = b%struct(ist)%dqsp
      case ('qtgt')            ! 外部運転は設定値、ほかはその運転則の放流
        if (b%struct(ist)%dmode == 6) then
          vals(k) = b%struct(ist)%qext
        else
          vals(k) = b%struct(ist)%dqout
        end if
    end select
  end do
end subroutine


module subroutine m_boundary_dam_set_target(b, vals)
  type(t_boundary), intent(inout) :: b
  real, intent(in) :: vals(:)
  integer :: ist, k
  k = 0
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_dam) cycle
    k = k + 1
    if (k > size(vals)) exit
    if (b%struct(ist)%dmode == 6) b%struct(ist)%qext = vals(k)
  end do
end subroutine


module subroutine m_boundary_dam_cell(b, k, i, j)
  type(t_boundary), intent(in) :: b
  integer, intent(in) :: k
  integer, intent(out) :: i, j
  integer :: ist, n
  i = 0
  j = 0
  n = 0
  do ist = 1, b%nstruct
    if (b%struct(ist)%kind /= e_struct_dam) cycle
    n = n + 1
    if (n /= k) cycle
    if (b%struct(ist)%ncin > 0) then
      i = b%struct(ist)%cin(1,1)
      j = b%struct(ist)%cin(2,1)
    else if (b%struct(ist)%ncout > 0) then
      i = b%struct(ist)%cout(1,1)
      j = b%struct(ist)%cout(2,1)
    end if
    return
  end do
end subroutine

end submodule
