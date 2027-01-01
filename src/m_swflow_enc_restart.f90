submodule(m_swflow_enc) m_swflow_enc_restart
  !--------------------------------------------------------------------
  ! 保存と復元(私有ファイル swflow_enc.dat)
  !   save_state    : エッジ流速 uv・流量 mn と、動的振り替えの表 fwd、動的通水率 cwxd・cwyd、時間中心と段波の
  !                   先頭の人工粘性の履歴、非静水圧の補正が次のステップへ持ち越す値を書く
  !   restore_state : 同じ並びで読む
  !   clear_closed_faces : 復元した値のうち、領域の枠の閉じた面の値を 0 にする(§230.5)
  !   restore_uvmn  : 復元した sx%uv・sx%mn から、セルの s%u・s%v・s%m・s%n・s%vv・s%qq を作り直す
  !   呼ぶのは親 m_swflow_enc の init_enc_status(復元)と m_swflow_enc_dispose(保存)。インターフェースは
  !   親に置く。save の write の並びと restore の read の並びは必ず同時に更新する(§7)
  !--------------------------------------------------------------------
  use m_sysparam, only : t_sysparam   ! 親経由のホスト結合は nvfortran バグ回避のため直接 use(§13)
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state
  use m_parallel, only : par_info, par_stop, dcp, is_root, par_edge_merge, par_allreduce_sumi
  use m_sysdep_util, only : sysdep_mkdir
  use m_restart, only : restart_write_cell, restart_read_cell, restart_write_edge, &
                        restart_read_edge, restart_skip
  implicit none

contains

!----------------------------------------------------------------------
! restoreしたsx%uv,sx%mnからs%u,s%v,s%m,s%n,s%vv,s%qq,s%eを復元する
!   (vv は摩擦項が complete より前に読む、qq は t=0 の出力・計測が読む)
!   セルループの範囲・スキップ・重み・総和順は continuous と完全に
!   一致させること(復元値が保存時の値とビット一致する条件)。
!   continuous にある乾燥エッジ条件(h<dd 両セル)の複製は不要:
!   momentum が同条件のエッジの uv/mn1 を 0 に零化しているため、
!   無条件に総和しても寄与が 0 でスキップと同値になる
!----------------------------------------------------------------------
module subroutine restore_uvmn(p, g, s, sx)
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j, k
  integer :: in, jn, ie, je
  real :: uve, mne
  real :: fw
  real :: cxv, cyv
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  real, parameter :: sign_e(1:8) = [1., 1., 1., 1., -1., -1., -1., -1.]
  if (p%initialized) continue  ! 引数未使用の警告を抑制

  !$omp parallel do schedule(dynamic) private(i, j, k, in, jn, ie, je, uve, mne, fw, cxv, cyv) &
  !$omp   default(none) shared(dcp, g, s, bcs, sx, chn, geo, sct)
  do j = dcp%js, dcp%je
    do i = g%wx(1,j), g%wx(2,j)
      if (g%sw(i,j) > 0) cycle   ! 海セルは continuous 同様に除外(u,v,m,n,vv,qq は 0 のまま)
      if (g%x(i,j) <= 0) cycle
      s%u(i,j) = 0.0
      s%v(i,j) = 0.0
      s%m(i,j) = 0.0
      s%n(i,j) = 0.0
      do k = 1, 8
        ! 中心セルi,jから見たk近傍セルのインデックス
        in = i + din(k)
        jn = j + djn(k)
        if (g%x(in,jn) <= 0) then
          ! 開いた辺の境界面は continuous と同様に取り込む
          ! (取り込み条件は continuous と常に同時に更新すること)
          if (.not. bcs%have_open_bc) cycle
          if (.not. bc_open_face(in, jn)) cycle
        end if
        ! 中心セルi,jから見たk近傍の境界フラックスのインデックス
        ie = i + die(k)
        je = j + dje(k)
        ! 境界での流速と流量を求める(中心から近傍に向かい正)
        !   近傍5~8は隣接するセルから見た(9-k)近傍に相当する(向きは逆)
        uve = sign_e(k) * sx%uv(ke(k),ie,je)
        mne = sign_e(k) * sx%mn1(ke(k),ie,je)
        ! 通過幅係数は continuous と完全に一致させる(復元ビット一致の条件)
        fw = 1.0
        if (chn%have_frw) fw = chn%frw(ke(k),ie,je)
        if (chn%have_fwd) fw = fw * chn%fwd(ke(k),ie,je)
        ! セル中心の平均流速・流量への寄与分を加算
        s%u(i,j) = s%u(i,j) + uve * (geo%w8mx(k) * fw)
        s%v(i,j) = s%v(i,j) + uve * (geo%w8my(k) * fw)
        s%m(i,j) = s%m(i,j) + mne * (geo%w8mx(k) * fw)
        s%n(i,j) = s%n(i,j) + mne * (geo%w8my(k) * fw)
      end do
      ! u,v の正規化は正規化の実施箇所と完全に一致させる(復元ビット一致の
      ! 条件): σ 無効時は continuous(静的 cw)、σ 有効時は complete が
      ! 確定水深 h(n+1) の σ で行う。保存された s%h は最終ステップの
      ! h(n+1) なので、ここでの σ(s%h) 再評価は保存時の正規化と厳密に
      ! 同一の式・同一の引数になる(§26)
      if (chn%have_width .and. chn%have_cwd) then
        s%u(i,j) = s%u(i,j) / chn%cwxd(i,j)
        s%v(i,j) = s%v(i,j) / chn%cwyd(i,j)
      else if (chn%have_width) then
        if (sct%have_sect) then
          if (sct%sdep(i,j) > 0.0 .and. sct%sfl(i,j) <= 0.0) then   ! 冪の形の σ(河道)のセル(§26.3)
            ! 2026-10-04(§68.28): 面流束を断面積ベース u·vh にしたため、
            ! エッジ流速 = 河道内流速で、正規化の通水率は静的 cw と同じ
            ! (cw_cell は sig を無視して静的 cwx/cwy と同値を返す)
            call cw_cell(g, i, j, sect_sigma(s%h(i,j), sct%sdep(i,j), sct%sfl(i,j)), cxv, cyv)
          else
            cxv = chn%cwx(i,j)
            cyv = chn%cwy(i,j)
          end if
          s%u(i,j) = s%u(i,j) / cxv
          s%v(i,j) = s%v(i,j) / cyv
        else
          s%u(i,j) = s%u(i,j) / chn%cwx(i,j)
          s%v(i,j) = s%v(i,j) / chn%cwy(i,j)
        end if
      end if
      s%e(i,j) = s%h(i,j) + s%z(i,j)
      s%vv(i,j) = sqrt(s%u(i,j)**2 + s%v(i,j)**2)
      s%qq(i,j) = sqrt(s%m(i,j)**2 + s%n(i,j)**2)
    end do
  end do
  !$omp end parallel do

end subroutine


!----------------------------------------------------------------------
! 保存(私有ファイル swflow_enc.dat。書く並びは restore_state の読む並びと対。collective。§7)
!----------------------------------------------------------------------
module subroutine save_state(p, sx)
  type(t_sysparam), intent(in) :: p
  type(t_enc_status), intent(inout) :: sx     ! 時間中心の履歴 taep の界面の行を補完する(下)
  integer :: un, ifwd, icw, itc
  ! 帯配列を窓形に集約しながら rank0 がゼロ抑制 RLE で書く(乾燥エッジ・
  ! 海域エッジのゼロを圧縮。§7。全域一時なし。§83)。窓外の値は旧実装の
  ! 全域バッファの初期値(uv/mn は 0、fwd・cwxd/cwyd は 1.0)と同じにして
  ! 旧形式とバイト互換。有効判定は namelist 由来で全ランク同一 = collective 安全
  ifwd = 0
  if (chn%have_fwd) ifwd = 1
  icw = 0
  if (chn%have_cwd) icw = 1
  if (is_root) then
    ! swflow の dispose は m_state より先に走るため、save ディレクトリは
    ! ここでも作る(sysdep_mkdir は冪等・rank0 限定)
    call sysdep_mkdir(p%dir_save)
    open(newunit=un, file=trim(p%dir_save)//'/swflow_enc.dat', form='unformatted', status='replace')
  end if
  call restart_write_edge(un, sx%uv)
  call restart_write_edge(un, sx%mn)
  ! 動的振り替えの表 fwd(最終ステップの連続式が使ったステップ頭 h^n の表)の
  ! 有無(0/1)と表(2026-10-04 の形式。§7)。復元時の u,v,m,n 再導出を
  ! ビット一致にするために保存する(§68.14)
  if (is_root) write(un) ifwd
  if (ifwd == 1) call restart_write_edge(un, chn%fwd, fill = 1.0)
  ! 動的通水率 cwxd/cwyd の有無(0/1)と表(§68.32。2026-10-04b の形式)
  if (is_root) write(un) icw
  if (icw == 1) then
    call restart_write_cell(un, chn%cwxd, fill = 1.0)
    call restart_write_cell(un, chn%cwyd, fill = 1.0)
  end if
  ! ここから末尾の表: 1 つ前のステップの履歴(時間中心 §166・段波の先頭の人工粘性 §282)と、非静水圧の補正が次の
  ! ステップへ持ち越す値(§69.14)。どれも使わない計算のファイルには何も足さず(従来とバイト同一)、save_version は変えない
  ! (使わずに保存した状態を、使う計算で読むと印がなく、使って保存した状態を、使わない計算で読むと末尾の余りを読まない)。
  ! 有効判定は namelist 由来で全ランク同一。初めに、履歴の種類の印を書く(0: なし、1: 時間中心の移流項と水深、2: 人工粘性
  ! の水深だけ。時間中心も使うなら 1 で、水深は共有する。非静水圧の値だけがあるときも、読む側が並びをたどれるように書く)
  if (opt%f_time_center > 0 .or. opt%f_bore_visc > 0 .or. nhp%nh_active) then
    itc = 0
    if (opt%f_bore_visc > 0) itc = 2
    if (opt%f_time_center > 0) itc = 1
    if (is_root) write(un) itc
  end if
  ! 時間中心の履歴: 1 つ前のステップの移流項 taep と、ステップの頭の水深 hp。taep の界面の行(行 js-1 の
  ! 成分 4、行 je の成分 1〜3)は隣のランクが持つ値なので、書く前に補完する(集約は行 js..je を自ランクの値で
  ! 送る。uv・mn は毎ステップ par_edge_merge で補完済み)
  if (opt%f_time_center > 0) then
    call par_edge_merge(sx%taep, esync_s, esync_n)
    call restart_write_edge(un, sx%taep)
  end if
  if (opt%f_time_center > 0 .or. opt%f_bore_visc > 0) call restart_write_cell(un, sx%hp)
  if (nhp%nh_active) call nh_save(un)
  if (is_root) close(un)
end subroutine


!----------------------------------------------------------------------
! 復元(私有ファイル swflow_enc.dat。読む並びは save_state の書く並びと対。collective。§7)
!----------------------------------------------------------------------
module subroutine restore_state(p, sx)
  type(t_sysparam), intent(in) :: p
  type(t_enc_status), intent(inout) :: sx
  integer :: un, ios
  integer :: nfl(1), ncw(1), ntc(1)
  character(:), allocatable :: fname
  logical :: found, read_nh, read_hp

  ! 版・格子・精度の検証は m_state(check_save_info)が済ませている。
  ! ここでは自ファイルの有無のみ確認する(developer.md §7)。
  ! 無い場合は黙ってスキップせず停止(保存時の格子系が ENC でない疑い)
  fname = trim(p%dir_save)//'/swflow_enc.dat'
  inquire(file=fname, exist=found)
  if (.not. found) then
    call par_stop("swflow: state file not found " &
                  //"(was the state saved with the ENC grid system): "//fname)
  end if

  ! rank0 が全域の RLE ストリームから窓形に復号し、par_scatter_edge で
  ! 各ランクのエッジ確保範囲(jsh-1:jeh)へ配布する(m_restart。全域一時なし。
  ! developer.md §7・§83)
  nfl(1) = 0
  if (is_root) open(newunit=un, file=fname, form='unformatted', status='old')
  call restart_read_edge(un, sx%uv)
  call restart_read_edge(un, sx%mn)
  call clear_closed_faces(sx)
  if (is_root) then
    ! 動的振り替えの表の有無フラグ(2026-10-04 の形式。版検査済みのため
    ! 欠如はないはずだが、読めなければ「なし」として復元した h から作る)
    read(un, iostat=ios) nfl(1)
    if (ios /= 0) nfl(1) = 0
  end if
  sx%mn1(:,:,:) = sx%mn(:,:,:)   ! 書き込みバッファも正準状態で初期化する
  ! フラグを全ランクで共有する(rank0 以外は 0 を持ち寄るので和 = フラグ)。
  ! 表は復元側で動的振り替えが有効なときだけ読んで配布する(無効なら
  ! 読まずに捨てる = ファイル末尾の余りは無害)
  call par_allreduce_sumi(nfl)
  chn%fwd_restored = .false.
  if (chn%have_fwd .and. nfl(1) == 1) then
    call restart_read_edge(un, chn%fwd)
    chn%fwd_restored = .true.
  end if
  ! 動的通水率(§68.32)。fwd と同じ手順(rank0 が読み、フラグを和で共有、
  ! 有効時だけ配布)。fwd の表がファイルにあって復元側で無効なら読み飛ばす
  ! ために、フラグの前に表を読まずに済むよう順序は fwd → cw
  ncw(1) = 0
  if (is_root) then
    if (nfl(1) == 1 .and. .not. chn%have_fwd) call restart_skip(un)   ! 読み飛ばし
    read(un, iostat=ios) ncw(1)
    if (ios /= 0) ncw(1) = 0
  end if
  call par_allreduce_sumi(ncw)
  chn%cwd_restored = .false.
  if (chn%have_cwd .and. ncw(1) == 1) then
    call restart_read_cell(un, chn%cwxd)
    call restart_read_cell(un, chn%cwyd)
    chn%cwd_restored = .true.
  end if
  ! 末尾の表: 1 つ前のステップの履歴(時間中心 §166・段波の先頭の人工粘性 §282)と、非静水圧の補正が次のステップへ持ち越す
  ! 値(§69.14)。再開(f_state_restore = 1)では読んで、中断なしの計算と同じ値で続ける。表のない状態(使わずに保存した状態・
  ! 以前の版の状態)と、初期条件としての利用(f_state_restore = 2。時間軸も時間刻みも新しい)では読まず、初めからの計算と
  ! 同じに始める(最初のステップは、時間中心の外挿も人工粘性もない)。手順は fwd・cw と同じ(rank0 が読み、印を和で共有し、
  ! 有効時だけ配布)。nhp%nh_active は、この後の nh_init が決めるので、ここでは f_nonhydrostatic で判定する
  read_nh = (nhp%f_nonhydrostatic > 0 .and. p%f_state_restore == 1)
  read_hp = (opt%f_time_center > 0 .or. opt%f_bore_visc > 0)
  if (read_hp .or. read_nh) then
    ntc(1) = 0
    if (is_root) then
      if (ncw(1) == 1 .and. .not. chn%have_cwd) then   ! 使わない動的通水率の表を読み飛ばす
        call restart_skip(un)
        call restart_skip(un)
      end if
      read(un, iostat=ios) ntc(1)
      if (ios /= 0) ntc(1) = 0
    end if
    call par_allreduce_sumi(ntc)
    read_hp = (read_hp .and. p%f_state_restore == 1)
    if (ntc(1) == 1) then                         ! 時間中心の移流項
      if (opt%f_time_center > 0 .and. read_hp) then
        call restart_read_edge(un, sx%taep)
        sx%tc_hist = .true.
      else if (is_root) then
        call restart_skip(un)
      end if
    end if
    if (ntc(1) == 1 .or. ntc(1) == 2) then        ! 1 つ前のステップの水深(時間中心と人工粘性で共有)
      if (read_hp) then
        call restart_read_cell(un, sx%hp)
        sx%hp_ok = .true.
      else if (is_root) then
        call restart_skip(un)
      end if
    end if
    if (opt%f_time_center > 0 .and. .not. sx%tc_hist) then
      call par_info("swflow_enc: f_time_center = 1 starts without the values of the previous step " &
                    //"(the first step is not time-centered)")
    end if
    if (opt%f_bore_visc > 0 .and. .not. sx%hp_ok) then
      call par_info("swflow_enc: f_bore_visc = 1 starts without the depth of the previous step " &
                    //"(no artificial viscosity in the first step)")
    end if
  end if
  if (read_nh) call nh_restore(un)
  if (is_root) close(un)
end subroutine


!----------------------------------------------------------------------
! 復元した流速・流量のうち、領域の枠の閉じた面(bc_open_face が選ばない面)の値を 0 にする(§230.5)
!   計算中は、閉じた面に値を書かない(初めの 0 のまま)。移流項は、面が閉じているかを見ずに、隣の面の流量を側方面の流量として
!   読む。そこで、保存した計算では開いていて、再開した計算では閉じている面(側方 Neumann の辺に接する計算しないセルの外への
!   面を開いていた版の状態、辺の境界条件の型を変えた再開)に値が残ると、計算の終わりまで隣の流れに効き続ける。
!   同じ版・同じ型で再開するときは、閉じた面の値は 0 なので、結果は変わらない
!----------------------------------------------------------------------
subroutine clear_closed_faces(sx)
  type(t_enc_status), intent(inout) :: sx
  integer :: i, j, k
  integer :: in, jn
  integer, parameter :: ke(1:8) = [ 1, 2, 3, 4, 4, 3, 2, 1]
  do j = dcp%jsh, dcp%jeh
    do i = dcp%ish, dcp%ieh
      if (i > 1 .and. i < dcp%nx_g .and. j > 1 .and. j < dcp%ny_g) cycle      ! 枠に接するセルだけ
      do k = 1, 8
        in = i + din(k)
        jn = j + djn(k)
        if (in >= 1 .and. in <= dcp%nx_g .and. jn >= 1 .and. jn <= dcp%ny_g) cycle
        if (bc_open_face(in, jn)) cycle
        sx%uv(ke(k), i + die(k), j + dje(k)) = 0.0
        sx%mn(ke(k), i + die(k), j + dje(k)) = 0.0
      end do
    end do
  end do
end subroutine

end submodule
