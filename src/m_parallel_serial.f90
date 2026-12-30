module m_parallel
!=====================================================================
! 並列層: 逐次(OpenMP)版スタブ
!   m_parallel_mpi.f90 と同一のインターフェースを提供する。
!   両ファイルの公開手続きは常に一致させて保守すること。
!
! メッセージ出力の使い分け(MPI 版と共通のルール):
!   par_info(msg)  進捗・情報。標準出力に表示
!   par_warn(msg)  局所的な警告。標準エラーに表示(停止しない)
!   par_stop(msg)  決定的エラー(設定不正など)。表示して停止
!   par_abort(msg) 局所的な致命的エラー。表示して即時停止
!
! 領域分割情報 dcp(MPI 版と共通のルール):
!   - par_decomp_init(nx, ny, jw1, jw2[, rowwork]) で設定する(格子サイズ
!     確定後、m_geoinfo_init の直後に呼ぶこと)。逐次では常に全域を担当し、
!     rowwork(行重み)は受け取るが使用しない。
!   - 各モジュールは use m_parallel, only: dcp で直接参照してよい
!     (protected 属性により変更は本モジュール内に限定される)
!   - 計算カーネルには dcp を見せず、範囲(js, je 等)を引数で渡す
!   - js/je は「計算範囲(全域窓∩自ランク担当帯)」、jsh/jeh は
!     「配列確保範囲(担当帯±ハロ。全域端でクリップ。逐次は帯=全域窓)」、
!     jw1/jw2 は全域の有効窓(= g%wy。領域マスクの有効セルを含む行と
!     その上下 1 行の範囲。窓外の行は時間ループで走査も分割もしない。
!     developer.md §79)。全域窓の端で1行縮めるループは
!       do j = max(dcp%js, dcp%jw1+1), min(dcp%je, dcp%jw2-1)
!     と書くこと(dcp%js+1 と書くと分割後にランク境界まで縮んでしまう)
!
! 周期境界(北と南の辺の組。developer.md §271。MPI 版と共通のルール):
!   格子データの両端の dcp%nwrap 行は、反対側の行の写しである(入力の側で付ける)。この行は
!   どのランクの担当帯にも入れず、担当帯に接する nhalo 行を、反対側の端の帯のハロとして交換する。
!   計算の側から見ると、北と南の辺は「隣にもランクがある帯の端」になるので、カーネルは何も
!   変えなくてよい。総和は担当帯の行だけを足す(写しの行は数えない)。rank0 への集約では、写しの
!   行も反対側の行の値で埋める(出力と保存のファイルは、そのまま入力に使える)。
!   周期でないとき(nwrap = 0)は、これらの処理をすべて読み飛ばす
!=====================================================================
   use, intrinsic :: iso_fortran_env, only: output_unit, error_unit, real64
   implicit none
   private
   public :: par_init, par_finalize
   public :: par_set_wrap, par_copied_row, par_image_row
   public :: par_decomp_init
   public :: par_decomp_ctx_alloc, par_decomp_ctx_swap, par_decomp_ctx_dispose
   public :: par_info, par_warn, par_stop, par_abort
   public :: par_barrier
   public :: par_allreduce_min
   public :: par_halo_cell, par_halo_edge, par_edge_merge
   public :: par_allreduce_max, par_allreduce_sumi, par_allreduce_maxi
   public :: par_allreduce_sumr
   public :: par_sum_rows
   public :: par_gather_to, par_gather_to_i, par_gather_edge_to
   public :: par_gather_win, par_gather_win_i, par_gather_edge_win
   public :: par_scatter_cell, par_scatter_cell_i, par_scatter_edge
   public :: par_scatter_win, par_scatter_edge_win
   public :: par_reduce_points
   public :: par_bcast_cell, par_bcast_cell_i, par_bcast_edge
   public :: nrank, nproc, is_root
   public :: t_decomp, dcp

   integer, protected, save :: nrank  = 0        ! 自ランク番号(逐次では常に0)
   integer, protected, save :: nproc  = 1        ! 総ランク数(逐次では常に1)
   logical, protected, save :: is_root = .true.  ! 入出力担当ランクか

   ! 領域分割情報(逐次では常に全域。型定義は MPI 版と一致させること)
   type :: t_decomp
      integer :: nx_g = 0        ! 全領域サイズ x(参考保持)
      integer :: ny_g = 0        ! 全領域サイズ y(参考保持)
      integer :: jw1 = 1         ! 全域の有効窓の開始 j(= g%wy(1))
      integer :: jw2 = 0         ! 全域の有効窓の終了 j(= g%wy(2))
      integer :: js = 1          ! 自ランク計算範囲の開始 j(全域窓∩担当帯)
      integer :: je = 0          ! 自ランク計算範囲の終了 j
      integer :: jsh = 1         ! 配列確保範囲の開始 j(担当帯±ハロ。全域端でクリップ)
      integer :: jeh = 0         ! 配列確保範囲の終了 j
      integer :: ish = 1         ! 配列確保範囲の開始 i(全域の列窓±ハロ。全域端でクリップ。
                                 !   x は分割しないので全ランク同一。developer.md §80)
      integer :: ieh = 0         ! 配列確保範囲の終了 i
      integer :: jwh1 = 1        ! 全域の行窓±ハロの開始 j(= g%jwh(1)。rank0 の窓形配列の
                                 !   確保範囲。全ランクの jsh..jeh を含む。developer.md §82)
      integer :: jwh2 = 0        ! 同終了 j
      integer :: rank_n = -1     ! j+側の隣接ランク(なければ負)
      integer :: rank_s = -1     ! j-側の隣接ランク(なければ負)
      integer :: nhalo = 2       ! ハロ幅(セル行。移流項のステンシル幅2による)
      integer :: nwrap = 0       ! 周期境界で、格子の北と南の端に付けた写しの行の数(0 = 周期でない。
                                 !   par_set_wrap が決める。developer.md §271)
   end type t_decomp

   type(t_decomp), protected, save :: dcp

   ! 文脈の付け替え(複数インスタンス。developer.md §71)
   !   インスタンス k の分割情報を保持する枠。par_decomp_ctx_swap が
   !   モジュール変数(dcp)と枠の中身を入れ替える。
   !   単一インスタンスでは alloc も swap も呼ばれない(メモリ・CPU ゼロ追加)
   type :: t_decomp_ctx
      type(t_decomp) :: dcp
   end type t_decomp_ctx
   type(t_decomp_ctx), allocatable, save :: dcp_ctx(:)

contains

   subroutine par_init()
      ! 何もしない
   end subroutine par_init

   subroutine par_set_wrap(on)
      ! 周期境界(北と南の辺の組)を使うかどうかを決める。格子データの読み込みより前
      ! (m_geoinfo_init の前)に、インスタンスの初期化ごとに必ず呼ぶこと(使わないときも
      ! 偽で呼び、前のインスタンスの値を消す)。
      ! 写しの行の数は、ハロ幅 + 1。領域マスク x と海マスク sw は、ハロよりさらに 1 行外まで
      ! 読むので(m_geoinfo_band_shrink)、ハロの分だけでは、計算が端の外を壁とみなす。
      ! 格子の側の条件(行の数 >= 3 nwrap、両端の行に有効なセルがある)は m_geoinfo_init が検査する
      logical, intent(in) :: on
      dcp%nwrap = 0
      if (on) dcp%nwrap = dcp%nhalo + 1
   end subroutine par_set_wrap

   pure logical function par_copied_row(j)
      ! 行 j が周期境界の写しの行か(周期でなければ常に偽)。格子のサイズが要るので、
      ! par_decomp_init より後に使う(境界・記録のセルの指定の検査用)
      integer, intent(in) :: j
      par_copied_row = dcp%nwrap > 0 .and. (j <= dcp%nwrap .or. j > dcp%ny_g - dcp%nwrap)
   end function par_copied_row

   pure integer function par_image_row(j, k)
      ! 行 j を 1 周期ぶん北(k = -1)・南(k = 1)へ移した行。k = 0 は j 自身。格子の外に出るときと
      ! 周期でないとき(k /= 0)は、どの行の範囲にも入らない負の値を返す。
      ! 境界条件のセルの一覧(流入・水位規定・湧き出し)から、隣の帯の行(ハロ)も含めて目印を付ける
      ! 所では、k = -1, 0, 1 の 3 つに付ける。ハロが写しの行に掛かるので、j だけでは継ぎ目の向こう側に
      ! 目印が付かない(§271)
      integer, intent(in) :: j, k
      par_image_row = j
      if (k == 0) return
      if (dcp%nwrap > 0) par_image_row = j + k * (dcp%ny_g - 2 * dcp%nwrap)
      if (dcp%nwrap == 0 .or. par_image_row < 1 .or. par_image_row > dcp%ny_g) par_image_row = -huge(1)
   end function par_image_row

   subroutine par_decomp_init(nx, ny, jw1, jw2, iw1, iw2, rowwork, align)
      ! 領域分割の決定。格子サイズと有効窓の確定後
      ! (m_geoinfo_init の直後)に呼ぶこと。
      ! 逐次では計算範囲=全域窓、確保範囲=全域窓±ハロ(全域端でクリップ。
      ! MPI 版 band_range_h と同じ規則 = np=1 の MPI と同じ形。窓の外の行は
      ! 確保しないので、全域格子に小さなマスクを置く運用の常駐メモリが
      ! 窓の行数に比例する。developer.md §79)。rowwork(行重み)は
      ! MPI 版とのインターフェース一致のために受け取るが使用しない。
      integer, intent(in) :: nx, ny
      integer, intent(in) :: jw1, jw2   ! 全域の有効窓(= g%wy(1:2))
      integer, intent(in) :: iw1, iw2   ! 全域の列窓(= g%wxg(1:2)。窓の行の wx の最小・最大)
      integer, intent(in), optional :: rowwork(:)
      integer, intent(in), optional :: align        ! 帯境界の整列(MPI 版と I/F 一致。逐次では無用)
      if (present(rowwork)) continue    ! 未使用引数警告の抑制
      if (present(align)) continue
      dcp%nx_g = nx
      dcp%ny_g = ny
      dcp%jw1 = jw1
      dcp%jw2 = jw2
      dcp%js  = jw1 + dcp%nwrap         ! 周期境界の写しの行(nwrap)は担当しない
      dcp%je  = jw2 - dcp%nwrap
      dcp%jsh = max(1, dcp%js - dcp%nhalo)
      dcp%jeh = min(ny, dcp%je + dcp%nhalo)
      dcp%ish = max(1, iw1 - dcp%nhalo)
      dcp%ieh = min(nx, iw2 + dcp%nhalo)
      dcp%jwh1 = max(1, jw1 - dcp%nhalo)
      dcp%jwh2 = min(ny, jw2 + dcp%nhalo)
      dcp%rank_n = -1
      dcp%rank_s = -1
   end subroutine par_decomp_init

   subroutine par_decomp_ctx_alloc(n)
      ! 複数インスタンス用の枠を n 個確保する(m_main_instances_alloc が
      ! n > 1 のときだけ呼ぶ)。par_decomp_init より前に 1 回だけ
      integer, intent(in) :: n
      if (allocated(dcp_ctx)) call par_stop("par_decomp_ctx_alloc: already allocated")
      if (n < 1) call par_stop("par_decomp_ctx_alloc: n must be >= 1")
      allocate(dcp_ctx(n))
   end subroutine par_decomp_ctx_alloc

   subroutine par_decomp_ctx_swap(kout, kin)
      ! 現在の分割情報を枠 kout に退避し、枠 kin の分割情報を現在にする。
      ! 未使用の枠は型の既定値(= 起動直後と同じ)を返す
      integer, intent(in) :: kout, kin
      if (.not. allocated(dcp_ctx)) call par_stop("par_decomp_ctx_swap: not allocated")
      if (kout == kin) return
      dcp_ctx(kout)%dcp = dcp
      dcp = dcp_ctx(kin)%dcp
   end subroutine par_decomp_ctx_swap

   subroutine par_decomp_ctx_dispose()
      ! 枠を解放する(全インスタンスの finalize 後に m_main が呼ぶ。
      ! 再 initialize に備えて alloc を再び可能にする)
      if (allocated(dcp_ctx)) deallocate(dcp_ctx)
   end subroutine par_decomp_ctx_dispose

   subroutine par_halo_cell(a)
      ! セル配列の行ハロ交換。逐次では、周期境界のときだけ、反対側の端の行を写す。
      real, intent(inout) :: a(dcp%ish:, dcp%jsh:)
      integer :: w
      if (dcp%nwrap == 0) return
      w = dcp%nhalo
      a(:, dcp%js-w:dcp%js-1) = a(:, dcp%je-w+1:dcp%je)
      a(:, dcp%je+1:dcp%je+w) = a(:, dcp%js:dcp%js+w-1)
   end subroutine par_halo_cell

   subroutine par_halo_edge(a, width)
      ! エッジ配列の行ハロ交換(幅 width。既定 1)。逐次では、周期境界のときだけ、反対側の
      ! 端の行を写す(行の対応は MPI 版と同じ: js-1 と je は同じエッジ行)。
      real, intent(inout) :: a(1:, dcp%ish-1:, dcp%jsh-1:)
      integer, intent(in), optional :: width
      integer :: w
      if (dcp%nwrap == 0) return
      w = 1
      if (present(width)) w = width
      a(:, :, dcp%js-1-w:dcp%js-2) = a(:, :, dcp%je-w:dcp%je-1)
      a(:, :, dcp%je+1:dcp%je+w)   = a(:, :, dcp%js:dcp%js+w-1)
   end subroutine par_halo_edge

   subroutine par_edge_merge(a, take_s, take_n)
      ! 界面エッジ行の成分補完。逐次では、周期境界のときだけ、同じエッジ行である js-1 と je の
      ! 間で、相手の側が書いた成分を写す。
      real, intent(inout) :: a(1:, dcp%ish-1:, dcp%jsh-1:)
      logical, intent(in) :: take_s(:)
      logical, intent(in) :: take_n(:)
      real, allocatable :: bs(:, :), bn(:, :)
      integer :: k
      if (dcp%nwrap == 0) return
      bs = a(:, :, dcp%je)               ! 南の隣(= 反対側の端の帯)が持つ、行 js-1 の値
      bn = a(:, :, dcp%js-1)             ! 北の隣が持つ、行 je の値
      do k = 1, size(a, 1)
         if (take_s(k)) a(k, :, dcp%js-1) = bs(k, :)
         if (take_n(k)) a(k, :, dcp%je)   = bn(k, :)
      end do
   end subroutine par_edge_merge

   subroutine par_allreduce_max(vals)
      ! 全ランク最大値。逐次では何もしない。
      real, intent(inout) :: vals(:)
      if (size(vals) > 0) continue
   end subroutine par_allreduce_max

   subroutine par_allreduce_sumi(ivals)
      ! 全ランク合計。逐次では何もしない。
      integer, intent(inout) :: ivals(:)
      if (size(ivals) > 0) continue
   end subroutine par_allreduce_sumi

   subroutine par_allreduce_maxi(ival)
      ! 全ランク最大値。逐次では何もしない。
      integer, intent(inout) :: ival
      if (ival == 0) continue
   end subroutine par_allreduce_maxi

   subroutine par_allreduce_sumr(vals)
      ! 全ランク合計。逐次では何もしない。
      real, intent(inout) :: vals(:)
      if (size(vals) > 0) continue
   end subroutine par_allreduce_sumr

   subroutine par_sum_rows(rowsum, total)
      ! 行部分和の総和。逐次では従来どおり一括総和する
      ! (MPI 版も rank0 が同じ「全窓行の一括総和」を行う)。
      ! 引数は PREC によらず real64 固定(診断集約の桁落ち防止。
      ! 倍精度ビルドでは real64=既定 real なので単一実装で済む。§1)
      real(real64), intent(in) :: rowsum(dcp%js:)
      real(real64), intent(out) :: total
      total = sum(rowsum)
   end subroutine par_sum_rows

   subroutine par_gather_win(buf, a)
      ! 窓形バッファ (ish:ieh, jw1:jw2) への集約(出力用。§81)。
      ! 逐次では帯(=全域窓)の行を複写する
      real, intent(inout) :: buf(dcp%ish:, dcp%jw1:)
      real, intent(in) :: a(dcp%ish:, dcp%jsh:)
      buf(:, dcp%js:dcp%je) = a(:, dcp%js:dcp%je)
      if (dcp%nwrap > 0) call wrap_rows(buf)
   end subroutine par_gather_win

   subroutine par_gather_win_i(buf, a)
      ! par_gather_win の整数版
      integer, intent(inout) :: buf(dcp%ish:, dcp%jw1:)
      integer, intent(in) :: a(dcp%ish:, dcp%jsh:)
      buf(:, dcp%js:dcp%je) = a(:, dcp%js:dcp%je)
      if (dcp%nwrap > 0) call wrap_rows_i(buf)
   end subroutine par_gather_win_i

   subroutine par_gather_to(buf, a)
      ! 全域バッファへの集約。逐次では帯(=全域窓)の行を複写する
      ! (窓外の行はバッファの確保時の値のまま。MPI 版と同じ)。
      real, intent(inout) :: buf(1:, 1:)
      real, intent(in) :: a(dcp%ish:, dcp%jsh:)
      buf(dcp%ish:dcp%ieh, dcp%js:dcp%je) = a(:, dcp%js:dcp%je)
      if (dcp%nwrap > 0) call wrap_rows(buf)
   end subroutine par_gather_to

   subroutine par_gather_to_i(buf, a)
      ! 全域バッファへの集約(整数版)
      integer, intent(inout) :: buf(1:, 1:)
      integer, intent(in) :: a(dcp%ish:, dcp%jsh:)
      buf(dcp%ish:dcp%ieh, dcp%js:dcp%je) = a(:, dcp%js:dcp%je)
      if (dcp%nwrap > 0) call wrap_rows_i(buf)
   end subroutine par_gather_to_i

   subroutine par_gather_edge_win(buf, a)
      ! エッジ配列の窓形バッファ (:, ish-1:ieh, jw1-1:jw2) への集約(§83。
      ! js-1 行を含めて複写)
      real, intent(inout) :: buf(1:, dcp%ish-1:, dcp%jw1-1:)
      real, intent(in) :: a(1:, dcp%ish-1:, dcp%jsh-1:)
      buf(:, :, dcp%js-1:dcp%je) = a(:, :, dcp%js-1:dcp%je)
      if (dcp%nwrap > 0) call wrap_edge_rows(buf)
   end subroutine par_gather_edge_win

   subroutine par_gather_edge_to(buf, a)
      ! エッジ配列の全域バッファへの集約(js-1 行を含めて複写)
      real, intent(inout) :: buf(1:, 0:, 0:)
      real, intent(in) :: a(1:, dcp%ish-1:, dcp%jsh-1:)
      buf(:, dcp%ish-1:dcp%ieh, dcp%js-1:dcp%je) = a(:, :, dcp%js-1:dcp%je)
      if (dcp%nwrap > 0) call wrap_edge_rows(buf)
   end subroutine par_gather_edge_to

   subroutine wrap_rows(buf)
      ! 周期境界: 集約したバッファ(列, 行 1..ny。周期境界では窓も全行)の、両端の写しの行を
      ! 反対側の行の値で埋める
      real, intent(inout) :: buf(:, :)
      integer :: k, nu
      nu = dcp%ny_g - 2 * dcp%nwrap                    ! 写しでない行の数(= 1 周期)
      do k = 1, dcp%nwrap
         buf(:, k) = buf(:, k + nu)
         buf(:, dcp%nwrap + nu + k) = buf(:, dcp%nwrap + k)
      end do
   end subroutine wrap_rows

   subroutine wrap_rows_i(buf)
      ! wrap_rows の整数版
      integer, intent(inout) :: buf(:, :)
      integer :: k, nu
      nu = dcp%ny_g - 2 * dcp%nwrap
      do k = 1, dcp%nwrap
         buf(:, k) = buf(:, k + nu)
         buf(:, dcp%nwrap + nu + k) = buf(:, dcp%nwrap + k)
      end do
   end subroutine wrap_rows_i

   subroutine wrap_edge_rows(buf)
      ! wrap_rows のエッジ版(エッジ行 0..ny。行 nwrap と行 ny-nwrap は同じエッジ行)
      real, intent(inout) :: buf(1:, 1:, 0:)
      integer :: k, nu
      nu = dcp%ny_g - 2 * dcp%nwrap
      do k = 1, dcp%nwrap
         buf(:, :, k - 1) = buf(:, :, k - 1 + nu)
         buf(:, :, dcp%nwrap + nu + k) = buf(:, :, dcp%nwrap + k)
      end do
   end subroutine wrap_edge_rows

   subroutine par_scatter_cell(buf, a)
      ! rank0 の全域バッファ buf(1:nx, 1:ny) からの帯配布(gather の逆向き)。
      ! 逐次では確保範囲(=全域窓±ハロ)を複写する。
      ! 窓形バッファ (ish:ieh, jwh1:jwh2) からの配布は par_scatter_win(§82)
      real, intent(in) :: buf(1:, 1:)
      real, intent(inout) :: a(dcp%ish:, dcp%jsh:)
      a(:, dcp%jsh:dcp%jeh) = buf(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
      if (dcp%nwrap > 0) call par_halo_cell(a)       ! 周期境界: ハロは反対側の担当行の値にそろえる
   end subroutine par_scatter_cell

   subroutine par_scatter_cell_i(buf, a)
      ! par_scatter_cell の整数版
      integer, intent(in) :: buf(1:, 1:)
      integer, intent(inout) :: a(dcp%ish:, dcp%jsh:)
      a(:, dcp%jsh:dcp%jeh) = buf(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
   end subroutine par_scatter_cell_i

   subroutine par_scatter_win(buf, a)
      ! rank0 の窓形バッファ buf(ish:ieh, jwh1:jwh2)(全域添字。窓±ハロ)からの
      ! 帯配布(§82)。全域形 (1:nx, 1:ny) のバッファには par_scatter_cell を使う
      ! (ダミーの下限が違うので取り違えると行・列がずれる)
      real, intent(in) :: buf(dcp%ish:, dcp%jwh1:)
      real, intent(inout) :: a(dcp%ish:, dcp%jsh:)
      a(:, dcp%jsh:dcp%jeh) = buf(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh)
      if (dcp%nwrap > 0) call par_halo_cell(a)       ! 周期境界(par_scatter_cell と同じ)
   end subroutine par_scatter_win

   subroutine par_scatter_edge(buf, a)
      ! rank0 全域エッジバッファ buf(1:4, 0:nx, 0:ny) からの帯配布(par_gather_edge_to
      ! の逆向き)。逐次では確保範囲(=全域窓±ハロ)を複写する。
      real, intent(in) :: buf(1:, 0:, 0:)
      real, intent(inout) :: a(1:, dcp%ish-1:, dcp%jsh-1:)
      a(:, :, dcp%jsh-1:dcp%jeh) = buf(:, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh)
   end subroutine par_scatter_edge

   subroutine par_scatter_edge_win(buf, a)
      ! rank0 の窓形エッジバッファ (:, ish-1:ieh, jwh1-1:jwh2) からの帯配布
      ! (par_gather_edge_win の逆向き)。逐次では確保範囲を複写する
      real, intent(in) :: buf(1:, dcp%ish-1:, dcp%jwh1-1:)
      real, intent(inout) :: a(1:, dcp%ish-1:, dcp%jsh-1:)
      a(:, :, dcp%jsh-1:dcp%jeh) = buf(:, dcp%ish-1:dcp%ieh, dcp%jsh-1:dcp%jeh)
   end subroutine par_scatter_edge_win

   subroutine par_reduce_points(vals)
      ! 点計測値の rank0 集約。逐次では何もしない
      ! (所有判定 js<=iy<=je は逐次で常に真なので、vals には全点の値が
      !  そのまま入っている)。
      real, intent(inout) :: vals(:, :)
      if (size(vals) > 0) continue
   end subroutine par_reduce_points

   subroutine par_bcast_cell(a)
      ! rank0 からの配布。逐次では何もしない。
      ! (全ランク同形の全域一時配列にのみ使うこと)
      real, intent(inout) :: a(1:, 1:)
      if (size(a) > 0) continue
   end subroutine par_bcast_cell

   subroutine par_bcast_cell_i(a)
      ! rank0 からの配布(整数版)。逐次では何もしない。
      integer, intent(inout) :: a(1:, 1:)
      if (size(a) > 0) continue
   end subroutine par_bcast_cell_i

   subroutine par_bcast_edge(a)
      ! rank0 からの配布。逐次では何もしない。
      ! (全ランク同形の全域一時配列にのみ使うこと)
      real, intent(inout) :: a(1:, 0:, 0:)
      if (size(a) > 0) continue
   end subroutine par_bcast_edge

   subroutine par_finalize()
      ! 何もしない
   end subroutine par_finalize

   subroutine par_info(msg)
      ! 進捗・情報メッセージ: 標準出力に表示
      character(*), intent(in) :: msg
      write(output_unit,'(a)') trim(msg)
      flush(output_unit)
   end subroutine par_info

   subroutine par_warn(msg)
      ! 局所的な警告: 標準エラーに表示(停止しない)
      character(*), intent(in) :: msg
      write(error_unit,'(2a)') 'WARNING: ', trim(msg)
      flush(error_unit)
   end subroutine par_warn

   subroutine par_stop(msg)
      ! 決定的エラー用: 表示して終了コード1で停止
      character(*), intent(in) :: msg
      write(error_unit,'(2a)') 'ERROR: ', trim(msg)
      flush(error_unit)
      stop 1
   end subroutine par_stop

   subroutine par_abort(msg)
      ! 局所エラー用: 表示して即時停止
      character(*), intent(in) :: msg
      write(error_unit,'(2a)') 'ABORT: ', trim(msg)
      flush(error_unit)
      error stop 1
   end subroutine par_abort

   subroutine par_barrier()
      ! 全ランク同期。逐次では何もしない。
   end subroutine par_barrier

   subroutine par_allreduce_min(val)
      ! 全ランク最小値(CFL の Δt 決定用)。逐次では何もしない。
      real, intent(inout) :: val
      if (val > 0.0) continue    ! 未使用引数警告の抑制
   end subroutine par_allreduce_min

end module m_parallel
