module m_fileio
  use, intrinsic :: iso_fortran_env, only: real32, int8, int16, int32, int64
  use, intrinsic :: ieee_arithmetic, only: ieee_is_nan
  use m_geotiff, only : gtif_read, gtif_read_window, gtif_write, gtif_write_window, t_gtif_info
  use m_georef, only : t_georef, t_esri_hdr, georef_hdr_name, georef_parse_hdr
  use m_util, only : itoa
  use m_parallel, only : par_abort, dcp

  implicit none
  private

  public :: fileio_read_matrix
  public :: fileio_read_window
  public :: fileio_write_matrix
  public :: fileio_write_window
  public :: fileio_write_rle
  public :: fileio_read_rle
  public :: fileio_write_rle_win
  public :: fileio_read_rle_win
  public :: fileio_write_rle_zero
  public :: fileio_skip_rle



  interface fileio_read_matrix
    procedure :: fileio_read_matrix_int
    procedure :: fileio_read_matrix_real
  end interface

  interface fileio_read_window
    procedure :: fileio_read_window_int
    procedure :: fileio_read_window_real
  end interface

  interface fileio_write_matrix
    procedure :: fileio_write_matrix_int
    procedure :: fileio_write_matrix_real
  end interface

  interface fileio_write_window
    procedure :: fileio_write_window_int
    procedure :: fileio_write_window_real
  end interface

  ! ゼロ抑制 RLE(save/restore 用。developer.md §7)
  interface fileio_write_rle
    procedure :: fileio_write_rle2
    procedure :: fileio_write_rle3
  end interface

  interface fileio_read_rle
    procedure :: fileio_read_rle2
    procedure :: fileio_read_rle3
  end interface

  ! 窓形バッファからの RLE 書き出し・窓形バッファへの復号(§83)
  interface fileio_write_rle_win
    procedure :: fileio_write_rle_win2
    procedure :: fileio_write_rle_win3
  end interface

  interface fileio_read_rle_win
    procedure :: fileio_read_rle_win2
    procedure :: fileio_read_rle_win3
  end interface

  ! RLE のゼロ判定に使う、既定 real と同サイズの整数 kind(PREC 連動)
  integer, parameter :: rle_ik = merge(int64, int32, storage_size(0.0) == 64)


  ! enumerator(値はビットフラグを兼ねる。f_output_mode はこのビット和)
  integer, parameter, public :: e_fmt_txt = 1
  integer, parameter, public :: e_fmt_bil = 2
  integer, parameter, public :: e_fmt_gtif = 4

contains

!----------------------------------------------------------------------
! open の入口(§4 の iostat 化)。失敗は整ったメッセージで止める。
!   m_fileio は rank0 単独の文脈でも呼ばれるため par_abort(非 collective)
!----------------------------------------------------------------------
function open_old_text(fname) result(un)
  character(len=*), intent(in) :: fname
  integer :: un, ios
  character(len=512) :: iom
  open(newunit=un, file=fname, status='old', iostat=ios, iomsg=iom)
  if (ios /= 0) call par_abort("fileio: cannot open text file "//trim(fname)//": "//trim(iom))
end function

! テキストの表を、大きさを確かめてから開く(先頭に位置づけて返す。§274.2)
function open_text_table(fname, nx, ny) result(un)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  integer :: un
  un = open_old_text(fname)
  call check_text_table(un, fname, nx, ny)
  rewind(un)
end function

function open_old_stream(fname) result(un)
  character(len=*), intent(in) :: fname
  integer :: un, ios
  character(len=512) :: iom
  open(newunit=un, file=fname, form='unformatted', status='old', access='stream', &
       iostat=ios, iomsg=iom)
  if (ios /= 0) call par_abort("fileio: cannot open binary file "//trim(fname)//": "//trim(iom))
end function

function open_new_text(fname) result(un)
  character(len=*), intent(in) :: fname
  integer :: un, ios
  character(len=512) :: iom
  open(newunit=un, file=fname, status='replace', iostat=ios, iomsg=iom)
  if (ios /= 0) call par_abort("fileio: cannot create text file "//trim(fname)//": "//trim(iom))
end function

function open_new_stream(fname) result(un)
  character(len=*), intent(in) :: fname
  integer :: un, ios
  character(len=512) :: iom
  open(newunit=un, file=fname, form='unformatted', status='replace', access='stream', &
       iostat=ios, iomsg=iom)
  if (ios /= 0) call par_abort("fileio: cannot create binary file "//trim(fname)//": "//trim(iom))
end function

!----------------------------------------------------------------------
! テキストの表が nx 列 × ny 行の数の並びかを、値を読む前に確かめる(developer.md §274.2)。
!   並びの読み(read(un,*))は、つぎの間違いを、どれも黙って通す:
!   - 1 行の値が nx より多い(余りを捨てる)・ny 行の後にも行がある(読まない)。表の北西の一部を読む
!   - 空のセル(コンマが続く所)。値を入れずに飛ばすので、1 行北の値が残る
!   - 「/」。そこで読みを打ち切るので、行の残りに 1 行北の値が残る
!   どれも違う表で計算が進むので、値の数を先に数えて止める。数の書きかたの間違いは、後の read が見つける。
!   格子の 1 行は、ファイルの何行に分けて書いてもよい(次の格子の行は、行の頭から始まる)。空行は飛ばす。
!   「2*0.5」(同じ値の繰り返し)は 2 つと数える。
!   rank0 単独の文脈でも呼ばれるので par_abort
!----------------------------------------------------------------------
subroutine check_text_table(un, fname, nx, ny)
  integer, intent(in) :: un                  ! 開いてあるファイル(終わりまで読む)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  integer, parameter :: lbuf = 65536
  character(len=3), parameter :: bom = char(239)//char(187)//char(191)   ! UTF-8 の印(Excel の「CSV UTF-8」など)
  character(:), allocatable :: buf
  integer :: ios, i, k
  integer :: nline, nrow                     ! 読み終えたファイルの行の数・そろった格子の行の数
  integer :: nv                              ! いまの格子の行の、これまでの値の数
  integer :: lfirst, nfirst                  ! いまの格子の行が始まったファイルの行と、その行の値の数
  integer :: nrep                            ! 数字だけが続いているときの、その値(繰り返しの数かもしれない)
  logical :: inside, digits, sep             ! 値の途中・その値がまだ数字だけ・直前が区切り(行の頭か、コンマ)
  logical :: midline, last                   ! 行の途中まで読んだ・ファイルの終わりに達した

  allocate(character(lbuf) :: buf)
  nline = 0; nrow = 0
  nv = 0; lfirst = 0; nfirst = 0; nrep = 0
  inside = .false.; digits = .false.; sep = .true.
  midline = .false.; last = .false.
  do while (.not. last)
    k = 0
    read(un, '(a)', advance='no', size=k, iostat=ios) buf      ! 長い行は lbuf 字ずつ
    last = (ios /= 0 .and. .not. is_iostat_eor(ios))           ! ファイルの終わり。改行のない最後の行が残っていれば、
    if (last .and. k == 0 .and. .not. midline) exit            ! ここをその行の終わりとして数える
    if (nline == 0 .and. nv == 0 .and. k >= 3) then
      if (buf(1:3) == bom) then
        call par_abort("fileio: "//trim(fname)//" starts with a byte order mark (BOM); save it as plain text " &
                       //"or CSV without the mark (in Excel, choose CSV, not CSV UTF-8)")
      end if
    end if
    do i = 1, k
      select case (buf(i:i))
        case (' ', achar(9), achar(13))      ! 空白・タブ・CR
          inside = .false.
        case (',', ';')
          if (sep .and. nv < nx) then
            call par_abort("fileio: line "//itoa(nline + 1)//" of "//trim(fname) &
                           //" has an empty cell at column "//itoa(nv + 1))
          end if
          inside = .false.
          sep = .true.
        case ('/')
          call par_abort("fileio: line "//itoa(nline + 1)//" of "//trim(fname) &
                         //" has a slash (/), which is not part of a number")
        case ('*')
          if (inside .and. digits) then      ! 繰り返しの数
            nv = nv - 1 + nrep
          else if (.not. inside) then        ! 「*****」(桁あふれの印)など。値と数え、後の read が止める
            nv = nv + 1
            inside = .true.; sep = .false.
          end if
          digits = .false.
        case default
          if (.not. inside) then
            nv = nv + 1
            inside = .true.; digits = .true.; sep = .false.
            nrep = 0
          end if
          if (digits) then
            if (buf(i:i) >= '0' .and. buf(i:i) <= '9') then
              nrep = min(nrep, 10000000) * 10 + iachar(buf(i:i)) - iachar('0')
            else
              digits = .false.
            end if
          end if
      end select
    end do
    midline = (ios == 0)
    if (midline) cycle
    nline = nline + 1
    inside = .false.
    if (nv > 0 .and. lfirst == 0) then
      lfirst = nline
      nfirst = nv
    end if
    if (nv > nx) call abort_ncol()
    if (nv == nx) then
      nrow = nrow + 1
      nv = 0; lfirst = 0; sep = .true.
    end if
  end do
  if (nv > 0) call abort_ncol()
  if (nrow /= ny) call par_abort("fileio: "//trim(fname)//" has "//itoa(nrow)//" rows, but ny = "//itoa(ny))

contains

  ! 値の数が nx と合わない格子の行を、それが始まったファイルの行で示す
  subroutine abort_ncol()
    call par_abort("fileio: line "//itoa(lfirst)//" of "//trim(fname)//" has "//itoa(nfirst) &
                   //" values, but nx = "//itoa(nx))
  end subroutine
end subroutine


!----------------------------------------------------------------------
! read の失敗(ファイル不足・書式不正)を整ったメッセージで止める
!----------------------------------------------------------------------
subroutine abort_read(un, iom, row)
  integer, intent(in) :: un
  character(len=*), intent(in) :: iom
  integer, intent(in), optional :: row
  character(len=1024) :: fname
  inquire(unit=un, name=fname)
  if (present(row)) then
    call par_abort("fileio: cannot read row "//itoa(row)//" of "//trim(fname) &
                   //" (file truncated or malformed): "//trim(iom))
  else
    call par_abort("fileio: file too short or unreadable: "//trim(fname)//": "//trim(iom))
  end if
end subroutine


!======================================================================
!======================================================================
!======================================================================
!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine fileio_read_matrix_int(fname, nx, ny, a, e_fmt)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  integer, intent(inout) :: a(1:nx,1:ny)
  integer, intent(in) :: e_fmt
  integer :: un

  select case (e_fmt)
    case (e_fmt_txt)
      un = open_text_table(fname, nx, ny)
      call read_textmatrix_int(un, nx, ny, a)
      close(un)
    case (e_fmt_bil)
      call read_bil_int_file(fname, nx, ny, a)
    case (e_fmt_gtif)
      call read_gtif_int(fname, nx, ny, a)
    case default
      un = open_text_table(fname, nx, ny)
      call read_textmatrix_int(un, nx, ny, a)
      close(un)
  end select
  if (dcp%nwrap > 0) call check_copied_rows_int(fname, ny, 1, a)

end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! 窓つき読み込み(全域 (nx, ny) の形式のファイルから、窓 (i1:i2, j1:j2) の
! 部分だけを a(i1:i2, j1:j2) に読む。a の確保範囲は窓以上なら何でもよい。
! メモリは 1 行分(text・bil)、または 1 ブロック分(GeoTIFF)。
! text は、表全体の大きさを確かめたあと(open_text_table)、窓の最終行 j2 までを
! 1 行ずつ読んで窓の列を写す。bil は窓の行だけを位置指定で読む。GeoTIFF は窓に重なる
! strip/tile だけを復号する。窓 = 全域なら fileio_read_matrix と同じ値。
! developer.md §82)
!----------------------------------------------------------------------
subroutine fileio_read_window_int(fname, nx, ny, i1, i2, j1, j2, a, e_fmt)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  integer, intent(inout) :: a(i1:, j1:)
  integer, intent(in) :: e_fmt
  integer :: un

  call check_window(fname, nx, ny, i1, i2, j1, j2)
  select case (e_fmt)
    case (e_fmt_bil)
      call read_bil_int_window(fname, nx, ny, i1, i2, j1, j2, a)
    case (e_fmt_gtif)
      call read_gtif_int_window(fname, nx, ny, i1, i2, j1, j2, a)
    case default
      un = open_text_table(fname, nx, ny)
      call read_textwindow_int(un, nx, i1, i2, j1, j2, a)
      close(un)
  end select
  if (dcp%nwrap > 0 .and. j1 == 1 .and. j2 == ny) call check_copied_rows_int(fname, ny, i1, a)
end subroutine


subroutine fileio_read_window_real(fname, nx, ny, i1, i2, j1, j2, a, e_fmt)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  real, intent(inout) :: a(i1:, j1:)
  integer, intent(in) :: e_fmt
  integer :: un

  call check_window(fname, nx, ny, i1, i2, j1, j2)
  select case (e_fmt)
    case (e_fmt_bil)
      call read_bil_real_window(fname, nx, ny, i1, i2, j1, j2, a)
    case (e_fmt_gtif)
      call read_gtif_real_window(fname, nx, ny, i1, i2, j1, j2, a)
    case default
      un = open_text_table(fname, nx, ny)
      call read_textwindow_real(un, nx, i1, i2, j1, j2, a)
      close(un)
  end select
  if (dcp%nwrap > 0 .and. j1 == 1 .and. j2 == ny) call check_copied_rows_real(fname, ny, i1, a)
end subroutine


!----------------------------------------------------------------------
! 周期境界(北と南の辺の組。developer.md §272)のとき、読んだ格子データ(全部の行)の両端の
! 写しの行(dcp%nwrap 行ずつ)が反対側の行と同じかを照合し、違えば止める(写しを付け忘れた入力を
! 黙って使わない)。値は厳密に比べ、欠測(NaN)どうしは同じとみなす。帯の行だけを読むデータ
! (降雨分布)は照合しない(写しの行の雨は、どのランクも使わない)
!----------------------------------------------------------------------
subroutine check_copied_rows_real(fname, ny, i1, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: ny, i1
  real, intent(in) :: a(i1:, 1:)
  integer :: k, i, jc, jo
  do k = 1, 2 * dcp%nwrap
    call copied_row_pair(ny, k, jc, jo)
    do i = i1, ubound(a, 1)
      if (a(i,jc) == a(i,jo)) cycle
      if (ieee_is_nan(a(i,jc)) .and. ieee_is_nan(a(i,jo))) cycle
      call abort_copied_row(fname, jc, jo, i)
    end do
  end do
end subroutine


subroutine check_copied_rows_int(fname, ny, i1, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: ny, i1
  integer, intent(in) :: a(i1:, 1:)
  integer :: k, i, jc, jo
  do k = 1, 2 * dcp%nwrap
    call copied_row_pair(ny, k, jc, jo)
    do i = i1, ubound(a, 1)
      if (a(i,jc) /= a(i,jo)) call abort_copied_row(fname, jc, jo, i)
    end do
  end do
end subroutine


! 写しの行 jc と、写しの元の行 jo の組(k = 1..nwrap は北の端、nwrap+1..2 nwrap は南の端)
subroutine copied_row_pair(ny, k, jc, jo)
  integer, intent(in) :: ny, k
  integer, intent(out) :: jc, jo
  if (k <= dcp%nwrap) then
    jc = k
    jo = jc + (ny - 2 * dcp%nwrap)
  else
    jc = ny - 2 * dcp%nwrap + k
    jo = jc - (ny - 2 * dcp%nwrap)
  end if
end subroutine


subroutine abort_copied_row(fname, jc, jo, i)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: jc, jo, i
  call par_abort("fileio: the periodic boundary (f_bc_n = f_bc_s = 4) needs copies of the opposite rows in the " &
                 //itoa(dcp%nwrap)//" rows at each end of the grid, but row "//itoa(jc)//" differs from row " &
                 //itoa(jo)//" at column "//itoa(i)//": "//trim(fname))
end subroutine


subroutine check_window(fname, nx, ny, i1, i2, j1, j2)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  if (i1 < 1 .or. i2 > nx .or. j1 < 1 .or. j2 > ny .or. i1 > i2 .or. j1 > j2) then
    call par_abort("fileio: window ("//itoa(i1)//":"//itoa(i2)//", "//itoa(j1)//":"//itoa(j2) &
                   //") is not inside the "//itoa(nx)//"x"//itoa(ny)//" grid: "//trim(fname))
  end if
end subroutine


! text の窓読み: 1 行バッファに行を読み、窓の列を写す。
! 行 j2 まで読めば足りるので、残りの行の値は読まない
subroutine read_textwindow_int(un, nx, i1, i2, j1, j2, a)
  integer, intent(in) :: un, nx, i1, i2, j1, j2
  integer, intent(inout) :: a(i1:, j1:)
  integer, allocatable :: row(:)        ! ヒープ(§40)
  integer :: j, ios
  character(len=512) :: iom
  allocate(row(1:nx))
  do j = 1, j2
    read(un, *, iostat=ios, iomsg=iom) row
    if (ios /= 0) call abort_read(un, iom, j)
    if (j >= j1) a(i1:i2, j) = row(i1:i2)
  end do
end subroutine


subroutine read_textwindow_real(un, nx, i1, i2, j1, j2, a)
  integer, intent(in) :: un, nx, i1, i2, j1, j2
  real, intent(inout) :: a(i1:, j1:)
  real, allocatable :: row(:)           ! ヒープ(§40)
  integer :: j, ios
  character(len=512) :: iom
  allocate(row(1:nx))
  do j = 1, j2
    read(un, *, iostat=ios, iomsg=iom) row
    if (ios /= 0) call abort_read(un, iom, j)
    if (j >= j1) a(i1:i2, j) = row(i1:i2)
  end do
end subroutine


! bil の窓読み(実数): hdr の型判定は read_bil_real_file と同じ。窓の行を
! 位置指定(stream の pos=)で 1 行ずつ読む
subroutine read_bil_real_window(fname, nx, ny, i1, i2, j1, j2, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  real, intent(inout) :: a(i1:, j1:)
  type(t_esri_hdr) :: h
  character(:), allocatable :: hname
  character(len=512) :: msg
  integer :: stat
  logical :: ex, is_float

  hname = georef_hdr_name(fname)
  inquire(file=hname, exist=ex)
  is_float = .true.
  if (ex) then
    call georef_parse_hdr(hname, h, stat, msg)
    if (stat /= 0) call par_abort(trim(msg))
    call check_bil_hdr(fname, h, nx, ny)
    is_float = trim(h%pixeltype) == "FLOAT" .or. &
               (len_trim(h%pixeltype) == 0 .and. h%nbits == 32)
    if (is_float .and. h%nbits /= 32) then
      call par_abort("fileio: bil real input supports NBITS=32 only (NBITS=" &
                     //itoa(h%nbits)//"; rewrite Float64 data as 32bit): "//trim(fname))
    end if
  end if

  if (is_float) then
    block
      real(real32), allocatable :: r(:)
      integer :: un, j, ios
      integer(int64) :: pos
      character(len=512) :: iom
      allocate(r(i1:i2))
      un = open_old_stream(fname)
      do j = j1, j2
        pos = (int(j - 1, int64) * nx + (i1 - 1)) * 4_int64 + 1_int64
        read(un, pos=pos, iostat=ios, iomsg=iom) r
        if (ios /= 0) call abort_read(un, iom, j)
        a(i1:i2, j) = r(i1:i2)
      end do
      close(un)
    end block
  else
    ! 整数型の bil → 実数へ変換(窓分の整数一時)
    block
      integer, allocatable :: b(:,:)
      allocate(b(i1:i2, j1:j2))
      call read_bil_int_typed_window(fname, h, nx, i1, i2, j1, j2, b)
      a(i1:i2, j1:j2) = real(b(i1:i2, j1:j2))
    end block
  end if
end subroutine


! bil の窓読み(整数): hdr があれば型対応、無ければ既定 integer の生読み
subroutine read_bil_int_window(fname, nx, ny, i1, i2, j1, j2, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  integer, intent(inout) :: a(i1:, j1:)
  type(t_esri_hdr) :: h
  character(:), allocatable :: hname
  character(len=512) :: msg
  integer :: stat
  logical :: ex

  hname = georef_hdr_name(fname)
  inquire(file=hname, exist=ex)
  if (.not. ex) then
    h%nbits = 32                            ! 従来動作: 既定 integer(32bit)の生読み
    h%pixeltype = ""
  else
    call georef_parse_hdr(hname, h, stat, msg)
    if (stat /= 0) call par_abort(trim(msg))
    call check_bil_hdr(fname, h, nx, ny)
    if (trim(h%pixeltype) == "FLOAT") then
      call par_abort("fileio: bil with PIXELTYPE=FLOAT cannot be used as integer input: " &
                     //trim(fname))
    end if
  end if
  call read_bil_int_typed_window(fname, h, nx, i1, i2, j1, j2, a)
end subroutine


! 整数 bil の窓読み(NBITS=8/16/32。read_bil_int_typed の行ストリーミング版)
subroutine read_bil_int_typed_window(fname, h, nx, i1, i2, j1, j2, a)
  character(len=*), intent(in) :: fname
  type(t_esri_hdr), intent(in) :: h
  integer, intent(in) :: nx, i1, i2, j1, j2
  integer, intent(inout) :: a(i1:, j1:)
  integer :: un, ios, j, bpb
  integer(int64) :: pos
  logical :: unsigned
  character(len=512) :: iom
  integer(int8), allocatable :: b1(:)
  integer(int16), allocatable :: b2(:)
  integer, allocatable :: b4(:)

  unsigned = bil_is_unsigned(h)
  select case (h%nbits)
    case (8)
      bpb = 1
      allocate(b1(i1:i2))
    case (16)
      bpb = 2
      allocate(b2(i1:i2))
    case (32)
      bpb = 4
      allocate(b4(i1:i2))
    case default
      call par_abort("fileio: bil integer input supports NBITS=8/16/32 only (NBITS=" &
                     //itoa(h%nbits)//"): "//trim(fname))
  end select
  un = open_old_stream(fname)
  do j = j1, j2
    pos = (int(j - 1, int64) * nx + (i1 - 1)) * bpb + 1_int64
    select case (bpb)
      case (1)
        read(un, pos=pos, iostat=ios, iomsg=iom) b1
        if (ios /= 0) call abort_read(un, iom, j)
        if (unsigned) then
          a(i1:i2, j) = iand(int(b1(i1:i2)), 255)
        else
          a(i1:i2, j) = int(b1(i1:i2))
        end if
      case (2)
        read(un, pos=pos, iostat=ios, iomsg=iom) b2
        if (ios /= 0) call abort_read(un, iom, j)
        if (unsigned) then
          a(i1:i2, j) = iand(int(b2(i1:i2)), 65535)
        else
          a(i1:i2, j) = int(b2(i1:i2))
        end if
      case default
        read(un, pos=pos, iostat=ios, iomsg=iom) b4
        if (ios /= 0) call abort_read(un, iom, j)
        if (unsigned .and. any(b4 < 0)) then
          call par_abort("fileio: unsigned 32bit bil value exceeds the default integer " &
                         //"range: "//trim(fname))
        end if
        a(i1:i2, j) = b4(i1:i2)
    end select
  end do
  close(un)
end subroutine


subroutine read_gtif_real_window(fname, nx, ny, i1, i2, j1, j2, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  real, intent(inout) :: a(i1:, j1:)
  integer :: stat
  character(len=512) :: msg
  call gtif_read_window(fname, nx, ny, i1, i2, j1, j2, a, stat, msg)
  if (stat /= 0) call par_abort("fileio: failed to read GeoTIFF as real: "//trim(msg))
end subroutine


subroutine read_gtif_int_window(fname, nx, ny, i1, i2, j1, j2, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  integer, intent(inout) :: a(i1:, j1:)
  integer :: stat
  character(len=512) :: msg
  call gtif_read_window(fname, nx, ny, i1, i2, j1, j2, a, stat, msg)
  if (stat /= 0) call par_abort("fileio: failed to read GeoTIFF as integer: "//trim(msg))
end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
!----------------------------------------------------------------------
! 窓つき書き出し(全域 (nx, ny) の形式のファイルを、窓 (i1:i2, j1:j2) の配列と
! 窓外の充填値 fill から行ストリーミングで書く。メモリは 1 行分。
! 窓 = 全域・fill = 0 なら fileio_write_matrix とバイト一致。developer.md §81)
!----------------------------------------------------------------------
subroutine fileio_write_window_int(fname, nx, ny, i1, i2, j1, j2, a, fill, e_fmt, gr)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  integer, intent(in) :: a(i1:, j1:)
  integer, intent(in) :: fill
  integer, intent(in) :: e_fmt
  type(t_georef), intent(in), optional :: gr   ! e_fmt_gtif で必須(座標管理)
  integer :: un, j
  integer, allocatable :: row(:)

  if (e_fmt == e_fmt_gtif) then
    call write_gtif_window_int(fname, nx, ny, i1, i2, j1, j2, a, fill, gr)
    return
  end if
  allocate(row(1:nx))
  if (e_fmt == e_fmt_bil) then
    un = open_new_stream(fname)
  else
    un = open_new_text(fname)
  end if
  do j = 1, ny
    row(:) = fill
    if (j >= j1 .and. j <= j2) row(i1:i2) = a(i1:i2, j)
    if (e_fmt == e_fmt_bil) then
      write(un) row
    else
      write(un,'(*(i8))') row
    end if
  end do
  close(un)
end subroutine

subroutine fileio_write_window_real(fname, nx, ny, i1, i2, j1, j2, a, fill, e_fmt, gr)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  real, intent(in) :: a(i1:, j1:)
  real, intent(in) :: fill
  integer, intent(in) :: e_fmt
  type(t_georef), intent(in), optional :: gr
  integer :: un, j
  real, allocatable :: row(:)
  real(real32), allocatable :: row32(:)

  select case (e_fmt)
    case (e_fmt_gtif)
      call write_gtif_window_real(fname, nx, ny, i1, i2, j1, j2, a, fill, gr)
    case (e_fmt_bil)
      un = open_new_stream(fname)
      allocate(row32(1:nx))
      do j = 1, ny
        row32(:) = real(fill, real32)
        if (j >= j1 .and. j <= j2) row32(i1:i2) = real(a(i1:i2, j), real32)
        write(un) row32
      end do
      close(un)
    case default
      un = open_new_text(fname)
      allocate(row(1:nx))
      do j = 1, ny
        row(:) = fill
        if (j >= j1 .and. j <= j2) row(i1:i2) = a(i1:i2, j)
        write(un,'(*(f12.4))') row
      end do
      close(un)
  end select
end subroutine

subroutine fileio_write_matrix_int(fname, nx, ny, a, e_fmt, gr)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  integer, intent(in) :: a(1:nx,1:ny)
  integer, intent(in) :: e_fmt
  type(t_georef), intent(in), optional :: gr   ! e_fmt_gtif で必須(座標管理)
  integer :: un

  select case (e_fmt)
    case (e_fmt_txt)
      un = open_new_text(fname)
      call write_textmatrix_int(un, nx, ny, a)
      close(un)
    case (e_fmt_bil)
      un = open_new_stream(fname)
      call write_bil_int(un, nx, ny, a)
      close(un)
    case (e_fmt_gtif)
      call write_gtif_int(fname, nx, ny, a, gr)
    case default
      un = open_new_text(fname)
      call write_textmatrix_int(un, nx, ny, a)
      close(un)
  end select

end subroutine

!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine fileio_read_matrix_real(fname, nx, ny, a, e_fmt)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  real, intent(inout) :: a(1:nx,1:ny)
  integer, intent(in) :: e_fmt
  integer :: un

  select case (e_fmt)
    case (e_fmt_txt)
      un = open_text_table(fname, nx, ny)
      call read_textmatrix_real(un, nx, ny, a)
      close(un)
    case (e_fmt_bil)
      call read_bil_real_file(fname, nx, ny, a)
    case (e_fmt_gtif)
      call read_gtif_real(fname, nx, ny, a)
    case default
      un = open_text_table(fname, nx, ny)
      call read_textmatrix_real(un, nx, ny, a)
      close(un)
  end select
  if (dcp%nwrap > 0) call check_copied_rows_real(fname, ny, 1, a)

end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine fileio_write_matrix_real(fname, nx, ny, a, e_fmt, gr)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  real, intent(in) :: a(1:nx,1:ny)
  integer, intent(in) :: e_fmt
  type(t_georef), intent(in), optional :: gr   ! e_fmt_gtif で必須(座標管理)
  integer :: un

  select case (e_fmt)
    case (e_fmt_txt)
      un = open_new_text(fname)
      call write_textmatrix_real(un, nx, ny, a)
      close(un)
    case (e_fmt_bil)
      un = open_new_stream(fname)
      call write_bil_real(un, nx, ny, a)
      close(un)
    case (e_fmt_gtif)
      call write_gtif_real(fname, nx, ny, a, gr)
    case default
      un = open_new_text(fname)
      call write_textmatrix_real(un, nx, ny, a)
      close(un)
  end select

end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine read_textmatrix_int(un, nx, ny, a)
  integer, intent(in) :: un
  integer, intent(in) :: nx, ny
  integer, intent(inout) :: a(1:nx,1:ny)
  integer :: j, ios
  character(len=512) :: iom
  do j = 1, ny
    read(un, *, iostat=ios, iomsg=iom) a(1:nx,j)
    if (ios /= 0) call abort_read(un, iom, j)
  enddo
end subroutine

!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine write_textmatrix_int(un, nx, ny, a)
  integer, intent(in) :: un
  integer, intent(in) :: nx, ny
  integer, intent(in) :: a(1:nx,1:ny)
  integer :: j
  do j = 1, ny
    write(un,'(*(i8))') a(1:nx,j)
  enddo
end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine read_textmatrix_real(un, nx, ny, a)
  integer, intent(in) :: un
  integer, intent(in) :: nx, ny
  real, intent(inout) :: a(1:nx,1:ny)
  integer :: j, ios
  character(len=512) :: iom
  do j = 1, ny
    read(un, *, iostat=ios, iomsg=iom) a(1:nx,j)
    if (ios /= 0) call abort_read(un, iom, j)
  enddo
end subroutine

!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine write_textmatrix_real(un, nx, ny, a)
  integer, intent(in) :: un
  integer, intent(in) :: nx, ny
  real, intent(in) :: a(1:nx,1:ny)
  integer :: j
  do j = 1, ny
    write(un,'(*(f12.4))') a(1:nx,j)
  enddo
end subroutine

!----------------------------------------------------------------------
! GeoTIFF 読み書き(m_geotiff の stat 返しをエラー停止に変換する層)
!   読みは全ランク冗長の場合と rank0 のみの場合があり、書きは rank0 のみ
!   なので、collective でない par_abort を使う(m_fileio の他のエラーと同じ)
!----------------------------------------------------------------------
subroutine read_gtif_real(fname, nx, ny, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  real, intent(inout) :: a(1:nx,1:ny)
  integer :: stat
  character(len=512) :: msg
  call gtif_read(fname, nx, ny, a, stat, msg)
  if (stat /= 0) call par_abort("fileio: failed to read GeoTIFF as real: "//trim(msg))
end subroutine

subroutine read_gtif_int(fname, nx, ny, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  integer, intent(inout) :: a(1:nx,1:ny)
  integer :: stat
  character(len=512) :: msg
  call gtif_read(fname, nx, ny, a, stat, msg)
  if (stat /= 0) call par_abort("fileio: failed to read GeoTIFF as integer: "//trim(msg))
end subroutine


!----------------------------------------------------------------------
! t_georef(座標管理)を m_geotiff のメタ情報に写して書く。
! 座標未管理での GeoTIFF 出力は初期化時に par_stop 済みのはずだが、
! 直接呼び出しに備えてここでも検査する
!----------------------------------------------------------------------
subroutine write_gtif_real(fname, nx, ny, a, gr)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  real, intent(in) :: a(1:nx,1:ny)
  type(t_georef), intent(in), optional :: gr
  type(t_gtif_info) :: info
  integer :: stat
  character(len=512) :: msg
  call gr2info(gr, info)
  call gtif_write(fname, nx, ny, a, info, stat, msg)
  if (stat /= 0) call par_abort("fileio: failed to write GeoTIFF as real: "//trim(msg))
end subroutine

subroutine write_gtif_int(fname, nx, ny, a, gr)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  integer, intent(in) :: a(1:nx,1:ny)
  type(t_georef), intent(in), optional :: gr
  type(t_gtif_info) :: info
  integer :: stat
  character(len=512) :: msg
  call gr2info(gr, info)
  call gtif_write(fname, nx, ny, a, info, stat, msg)
  if (stat /= 0) call par_abort("fileio: failed to write GeoTIFF as integer: "//trim(msg))
end subroutine

subroutine write_gtif_window_real(fname, nx, ny, i1, i2, j1, j2, a, fill, gr)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  real, intent(in) :: a(i1:, j1:)
  real, intent(in) :: fill
  type(t_georef), intent(in), optional :: gr
  type(t_gtif_info) :: info
  integer :: stat
  character(len=512) :: msg
  call gr2info(gr, info)
  call gtif_write_window(fname, nx, ny, i1, i2, j1, j2, a, fill, info, stat, msg)
  if (stat /= 0) call par_abort("fileio: failed to write GeoTIFF as real: "//trim(msg))
end subroutine

subroutine write_gtif_window_int(fname, nx, ny, i1, i2, j1, j2, a, fill, gr)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny, i1, i2, j1, j2
  integer, intent(in) :: a(i1:, j1:)
  integer, intent(in) :: fill
  type(t_georef), intent(in), optional :: gr
  type(t_gtif_info) :: info
  integer :: stat
  character(len=512) :: msg
  call gr2info(gr, info)
  call gtif_write_window(fname, nx, ny, i1, i2, j1, j2, a, fill, info, stat, msg)
  if (stat /= 0) call par_abort("fileio: failed to write GeoTIFF as integer: "//trim(msg))
end subroutine

subroutine gr2info(gr, info)
  type(t_georef), intent(in), optional :: gr
  type(t_gtif_info), intent(out) :: info
  if (.not. present(gr)) then
    call par_abort("fileio: GeoTIFF output requires georeferencing (georef not given)")
  end if
  if (.not. gr%active) then
    call par_abort("fileio: GeoTIFF output requires georeferencing" &
                   //" (give location info via bil+hdr or GeoTIFF input)")
  end if
  info%has_georef = .true.
  info%xul = gr%xul
  info%yul = gr%yul
  info%csx = gr%csx
  info%csy = gr%csy
  info%epsg = gr%epsg
  info%is_geog = gr%is_geog
end subroutine


!======================================================================
! bil 読み(sidecar hdr による型対応。docs/geotiff_plan.md §10)
!   bil と同じ場所の .hdr があれば NBITS/PIXELTYPE を見て読み分ける:
!   - 整数入力: 8/16/32bit × 符号付き/なし(既定 integer へ拡張)。
!     PIXELTYPE 未指定は 32bit=符号付き(従来互換)、8/16bit=符号なし
!     (ESRI の既定)とみなす
!   - 実数入力: 32bit FLOAT のみ。整数型の bil は実数へ変換して読める
!     (GeoTIFF と同じ扱い)。64bit は明示エラー
!   - 格子数(NCOLS/NROWS)が hdr にあれば照合する
!   hdr が無ければ従来どおりの生読み(整数=既定 integer、実数=real32)。
!   書き出しは従来どおり 32bit 固定
!======================================================================

!----------------------------------------------------------------------
! hdr の対応範囲と格子数の検査(bil 読み共通)
!----------------------------------------------------------------------
subroutine check_bil_hdr(fname, h, nx, ny)
  character(len=*), intent(in) :: fname
  type(t_esri_hdr), intent(in) :: h
  integer, intent(in) :: nx, ny

  if (trim(h%layout) /= "BIL") then
    call par_abort("fileio: bil LAYOUT="//trim(h%layout)//" is not supported (BIL only): " &
                   //trim(fname))
  end if
  if (trim(h%byteorder) /= "I") then
    call par_abort("fileio: bil BYTEORDER="//trim(h%byteorder)// &
                   " is not supported (only I = little endian): "//trim(fname))
  end if
  if (h%skipbytes /= 0) then
    call par_abort("fileio: bil SKIPBYTES="//itoa(h%skipbytes)//" is not supported: "//trim(fname))
  end if
  if (h%nbands /= 1) then
    call par_abort("fileio: bil NBANDS="//itoa(h%nbands)//" is not supported (single band " &
                   //"only): "//trim(fname))
  end if
  if (h%seen_grid) then
    if (h%ncols /= nx .or. h%nrows /= ny) then
      call par_abort("fileio: bil grid size mismatch (hdr "//itoa(h%ncols)//"x"//itoa(h%nrows) &
                     //" / requested "//itoa(nx)//"x"//itoa(ny)//"): "//trim(fname))
    end if
  end if
end subroutine


!----------------------------------------------------------------------
! hdr の型情報から符号なしかどうかを決める(整数系のみで呼ぶ)
!----------------------------------------------------------------------
function bil_is_unsigned(h) result(unsigned)
  type(t_esri_hdr), intent(in) :: h
  logical :: unsigned
  if (trim(h%pixeltype) == "SIGNEDINT") then
    unsigned = .false.
  else if (trim(h%pixeltype) == "UNSIGNEDINT") then
    unsigned = .true.
  else
    ! 未指定: 32bit は従来運用(符号付き)、8/16bit は ESRI の既定(符号なし)
    unsigned = (h%nbits /= 32)
  end if
end function


!----------------------------------------------------------------------
! 型対応の整数読み(コア)。hdr 検査済みの h に従って読む
!----------------------------------------------------------------------
subroutine read_bil_int_typed(fname, h, nx, ny, a)
  character(len=*), intent(in) :: fname
  type(t_esri_hdr), intent(in) :: h
  integer, intent(in) :: nx, ny
  integer, intent(inout) :: a(1:nx,1:ny)
  integer :: un, ios
  logical :: unsigned
  character(len=512) :: iom

  unsigned = bil_is_unsigned(h)
  un = open_old_stream(fname)
  select case (h%nbits)
    case (8)
      block
        ! 全域スケールの作業配列はヒープに置く(自動配列はスタック上限で
        ! 無言の Segmentation fault になる。developer.md §40)
        integer(int8), allocatable :: b(:,:)
        allocate(b(nx,ny))
        read(un, iostat=ios, iomsg=iom) b
        if (ios /= 0) call abort_read(un, iom)
        if (unsigned) then
          a(:,:) = iand(int(b(:,:)), 255)
        else
          a(:,:) = int(b(:,:))
        end if
      end block
    case (16)
      block
        integer(int16), allocatable :: b(:,:)  ! ヒープ(§40)
        allocate(b(nx,ny))
        read(un, iostat=ios, iomsg=iom) b
        if (ios /= 0) call abort_read(un, iom)
        if (unsigned) then
          a(:,:) = iand(int(b(:,:)), 65535)
        else
          a(:,:) = int(b(:,:))
        end if
      end block
    case (32)
      read(un, iostat=ios, iomsg=iom) a
      if (ios /= 0) call abort_read(un, iom)
      if (unsigned) then
        if (any(a < 0)) then
          call par_abort("fileio: unsigned 32bit bil value exceeds the default integer " &
                         //"range: "//trim(fname))
        end if
      end if
    case default
      call par_abort("fileio: bil integer input supports NBITS=8/16/32 only (NBITS=" &
                     //itoa(h%nbits)//"): "//trim(fname))
  end select
  close(un)
end subroutine


!----------------------------------------------------------------------
! 整数入力(hdr があれば型対応、無ければ従来の生読み)
!----------------------------------------------------------------------
subroutine read_bil_int_file(fname, nx, ny, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  integer, intent(inout) :: a(1:nx,1:ny)
  type(t_esri_hdr) :: h
  character(:), allocatable :: hname
  character(len=512) :: msg
  integer :: un, stat
  logical :: ex

  hname = georef_hdr_name(fname)
  inquire(file=hname, exist=ex)
  if (.not. ex) then
    ! 従来動作: 既定 integer(32bit)の生読み
    un = open_old_stream(fname)
    call read_bil_int(un, nx, ny, a)
    close(un)
    return
  end if

  call georef_parse_hdr(hname, h, stat, msg)
  if (stat /= 0) call par_abort(trim(msg))
  call check_bil_hdr(fname, h, nx, ny)
  if (trim(h%pixeltype) == "FLOAT") then
    call par_abort("fileio: bil with PIXELTYPE=FLOAT cannot be used as integer input: " &
                   //trim(fname))
  end if
  call read_bil_int_typed(fname, h, nx, ny, a)
end subroutine


!----------------------------------------------------------------------
! 実数入力(hdr があれば型検査、無ければ従来の real32 生読み)
!   整数型の bil は実数へ変換して読む(GeoTIFF と同じ扱い)
!----------------------------------------------------------------------
subroutine read_bil_real_file(fname, nx, ny, a)
  character(len=*), intent(in) :: fname
  integer, intent(in) :: nx, ny
  real, intent(inout) :: a(1:nx,1:ny)
  type(t_esri_hdr) :: h
  character(:), allocatable :: hname
  character(len=512) :: msg
  integer :: un, stat
  logical :: ex

  hname = georef_hdr_name(fname)
  inquire(file=hname, exist=ex)
  if (.not. ex) then
    ! 従来動作: real32 の生読み
    un = open_old_stream(fname)
    call read_bil_real(un, nx, ny, a)
    close(un)
    return
  end if

  call georef_parse_hdr(hname, h, stat, msg)
  if (stat /= 0) call par_abort(trim(msg))
  call check_bil_hdr(fname, h, nx, ny)

  if (trim(h%pixeltype) == "FLOAT" .or. &
      (len_trim(h%pixeltype) == 0 .and. h%nbits == 32)) then
    ! 実数: 32bit のみ(未指定+32bit は従来どおり FLOAT とみなす)
    if (h%nbits /= 32) then
      call par_abort("fileio: bil real input supports NBITS=32 only (NBITS=" &
                     //itoa(h%nbits)//"; rewrite Float64 data as 32bit): "//trim(fname))
    end if
    un = open_old_stream(fname)
    call read_bil_real(un, nx, ny, a)
    close(un)
  else
    ! 整数型の bil → 実数へ変換
    block
      integer, allocatable :: b(:,:)  ! ヒープ(§40)
      allocate(b(nx,ny))
      call read_bil_int_typed(fname, h, nx, ny, b)
      a(:,:) = real(b(:,:))
    end block
  end if
end subroutine


!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine read_bil_int(un, nx, ny, a)
  integer, intent(in) :: un
  integer, intent(in) :: nx, ny
  integer, intent(inout) :: a(1:nx,1:ny)
  integer :: ios
  character(len=512) :: iom
  read(un, iostat=ios, iomsg=iom) a
  if (ios /= 0) call abort_read(un, iom)
end subroutine

!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine write_bil_int(un, nx, ny, a)
  integer, intent(in) :: un
  integer, intent(in) :: nx, ny
  integer, intent(in) :: a(1:nx,1:ny)
  write(un) a
end subroutine

!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine read_bil_real(un, nx, ny, a)
  integer, intent(in) :: un
  integer, intent(in) :: nx, ny
  real, intent(inout) :: a(1:nx,1:ny)
  real(real32), allocatable :: r(:,:)  ! ヒープ(§40)
  integer :: ios
  character(len=512) :: iom
  allocate(r(1:nx,1:ny))
  read(un, iostat=ios, iomsg=iom) r
  if (ios /= 0) call abort_read(un, iom)
  a(:,:) = r(:,:)
end subroutine

!----------------------------------------------------------------------
!----------------------------------------------------------------------
subroutine write_bil_real(un, nx, ny, a)
  integer, intent(in) :: un
  integer, intent(in) :: nx, ny
  real, intent(in) :: a(1:nx,1:ny)
  real(real32), allocatable :: r(:,:)  ! ヒープ(§40)
  allocate(r(1:nx,1:ny))
  r(:,:) = real(a(:,:), kind=real32)
  write(un) r
end subroutine


!======================================================================
! ゼロ抑制 RLE(save/restore 用)
!   形式(1配列=1ストリーム、3レコード):
!     [n_total, nrun](int64)/ runs(2,nrun)(int64)/ packed(:)(real)
!   runs(1,r) = ゼロ連長、runs(2,r) = 続くリテラル連長。
!   圧縮対象は全ビット0(+0.0)のみ。-0.0 はリテラル側に落として
!   ビット保存を保証する(値比較 a==0.0 は -0.0 も真になるため
!   ビット比較で判定する。§7)。カウント類は 100m 全国級の要素数
!   (>2^31 に迫る)に備えて int64。
!   復元は rank0 のみが呼ぶため、整合エラーは par_abort(局所)を使う
!======================================================================

!----------------------------------------------------------------------
! 全ビット0(+0.0)か判定する(-0.0 は偽)
!----------------------------------------------------------------------
pure logical function rle_is_pzero(x)
  real, intent(in) :: x
  rle_is_pzero = (transfer(x, 0_rle_ik) == 0_rle_ik)
end function


!----------------------------------------------------------------------
! 1次元配列をゼロ抑制 RLE で書く(コア)
!----------------------------------------------------------------------
subroutine rle_encode_write(un, f)
  integer, intent(in) :: un
  real, intent(in) :: f(:)
  integer(int64) :: n, i, r, k, nrun, nd
  integer(int64), allocatable :: runs(:,:)
  real, allocatable :: packed(:)

  n = size(f, kind=int64)

  ! パス1: ラン数と非ゼロ総数を数える
  nrun = 0
  nd = 0
  i = 1
  do while (i <= n)
    nrun = nrun + 1
    do while (i <= n)                  ! ゼロ連
      if (.not. rle_is_pzero(f(i))) exit
      i = i + 1
    end do
    do while (i <= n)                  ! リテラル連
      if (rle_is_pzero(f(i))) exit
      nd = nd + 1
      i = i + 1
    end do
  end do

  ! パス2: ラン表と詰めデータを充填する
  allocate(runs(2, nrun))
  allocate(packed(nd))
  i = 1
  k = 0
  do r = 1, nrun
    runs(1, r) = 0
    do while (i <= n)                  ! ゼロ連
      if (.not. rle_is_pzero(f(i))) exit
      runs(1, r) = runs(1, r) + 1
      i = i + 1
    end do
    runs(2, r) = 0
    do while (i <= n)                  ! リテラル連
      if (rle_is_pzero(f(i))) exit
      k = k + 1
      packed(k) = f(i)
      runs(2, r) = runs(2, r) + 1
      i = i + 1
    end do
  end do

  write(un) n, nrun
  write(un) runs
  write(un) packed                     ! nd=0 でも空レコードを書く(read と対)
end subroutine


!----------------------------------------------------------------------
! ゼロ抑制 RLE を読んで1次元配列に展開する(コア)
!----------------------------------------------------------------------
subroutine rle_read_decode(un, f)
  integer, intent(in) :: un
  real, intent(out) :: f(:)
  integer(int64) :: n_total, nrun, r, i, k, nd
  integer(int64), allocatable :: runs(:,:)
  real, allocatable :: packed(:)

  read(un) n_total, nrun
  if (n_total /= size(f, kind=int64)) then
    call par_abort("fileio: RLE element count mismatch (in save: " &
                   //itoa64(n_total)//" / target: "//itoa64(size(f, kind=int64))//")")
  end if
  allocate(runs(2, nrun))
  read(un) runs
  nd = sum(runs(2, :))
  allocate(packed(nd))
  read(un) packed                      ! nd=0 でも空レコードを読む(write と対)

  f(:) = 0.0                           ! ゼロ部は +0.0 で埋める(圧縮対象は +0.0 のみ)
  i = 1
  k = 1
  do r = 1, nrun
    i = i + runs(1, r)
    if (runs(2, r) > 0) then
      f(i:i+runs(2,r)-1) = packed(k:k+runs(2,r)-1)
      i = i + runs(2, r)
      k = k + runs(2, r)
    end if
  end do
end subroutine


!----------------------------------------------------------------------
! int64 用の itoa(m_util の itoa は既定整数のためここに私有で持つ)
!----------------------------------------------------------------------
pure function itoa64(i) result(s)
  integer(int64), intent(in) :: i
  character(:), allocatable :: s
  character(len=32) :: buf
  write(buf, '(i0)') i
  s = trim(buf)
end function


!----------------------------------------------------------------------
! RLE 書き込み(2次元/3次元。内部で1次元に読み替える)
!----------------------------------------------------------------------
subroutine fileio_write_rle2(un, a)
  integer, intent(in) :: un
  real, intent(in), target, contiguous :: a(:,:)
  real, pointer :: f(:)
  f(1:size(a)) => a
  call rle_encode_write(un, f)
end subroutine

subroutine fileio_write_rle3(un, a)
  integer, intent(in) :: un
  real, intent(in), target, contiguous :: a(:,:,:)
  real, pointer :: f(:)
  f(1:size(a)) => a
  call rle_encode_write(un, f)
end subroutine


!----------------------------------------------------------------------
! RLE 読み込み(2次元/3次元。内部で1次元に読み替える)
!----------------------------------------------------------------------
subroutine fileio_read_rle2(un, a)
  integer, intent(in) :: un
  real, intent(out), target, contiguous :: a(:,:)
  real, pointer :: f(:)
  f(1:size(a)) => a
  call rle_read_decode(un, f)
end subroutine

subroutine fileio_read_rle3(un, a)
  integer, intent(in) :: un
  real, intent(out), target, contiguous :: a(:,:,:)
  real, pointer :: f(:)
  f(1:size(a)) => a
  call rle_read_decode(un, f)
end subroutine


!======================================================================
! 窓形バッファと全域 RLE ストリームの相互変換(save/restore 用。§83)
!   全域 (n1, n2, n3) の配列のフラット順(第 1 次元が最速。2 次元の場は
!   n1 = 1、エッジ配列は n1 = 方向数)のストリームを、窓 a(:,:,:)(全域での
!   位置が第 2 次元 o2..、第 3 次元 o3..)の値と窓外の値 fill から直接
!   符号化・復号する。全域配列を作って fileio_write_rle / fileio_read_rle
!   したものとバイト一致・値一致する(ファイル形式は不変)。
!   メモリは runs とリテラル(窓の非ゼロ数。fill が非ゼロなら窓外の要素数も)
!======================================================================

!----------------------------------------------------------------------
! 符号化(コア)。パス1で run 数とリテラル数を数え、パス2で詰める
!----------------------------------------------------------------------
subroutine rle_encode_win(un, a, n1, n2, n3, o2, o3, fill)
  integer, intent(in) :: un
  real, intent(in) :: a(:,:,:)
  integer, intent(in) :: n1, n2, n3, o2, o3
  real, intent(in) :: fill
  integer(int64) :: n, nrun, nd, r, k
  integer(int64), allocatable :: runs(:,:)
  real, allocatable :: packed(:)
  logical :: lit_open, fill_zero
  integer :: pass, m2, m3, j2, j3

  m2 = size(a, 2)
  m3 = size(a, 3)
  if (o2 < 1 .or. o2 + m2 - 1 > n2 .or. o3 < 1 .or. o3 + m3 - 1 > n3) then
    call par_abort("fileio: RLE window is not inside the global array")
  end if
  n = int(n1, int64) * n2 * n3
  fill_zero = rle_is_pzero(fill)
  nrun = 0
  nd = 0
  do pass = 1, 2
    r = 1
    k = 0
    lit_open = .false.
    if (pass == 2) then
      runs(1, 1) = 0
      runs(2, 1) = 0
    end if
    call feed_fill(int(n1, int64) * n2 * (o3 - 1))              ! 窓より前の面
    do j3 = 1, m3
      call feed_fill(int(n1, int64) * (o2 - 1))                 ! 窓より前の列
      do j2 = 1, m2
        call feed_vals(a(:, j2, j3))
      end do
      call feed_fill(int(n1, int64) * (n2 - (o2 - 1) - m2))     ! 窓より後の列
    end do
    call feed_fill(int(n1, int64) * n2 * (n3 - (o3 - 1) - m3))  ! 窓より後の面
    if (pass == 1) then
      nrun = r
      nd = k
      allocate(runs(2, nrun))
      allocate(packed(nd))
    end if
  end do

  write(un) n, nrun
  write(un) runs
  write(un) packed                     ! nd=0 でも空レコードを書く(read と対)

contains

  subroutine feed_zeros(nz)
    integer(int64), intent(in) :: nz
    if (nz <= 0) return
    if (lit_open) then                 ! リテラル連の後のゼロ = 新しい run
      r = r + 1
      lit_open = .false.
      if (pass == 2) then
        runs(1, r) = nz
        runs(2, r) = 0
      end if
    else
      if (pass == 2) runs(1, r) = runs(1, r) + nz
    end if
  end subroutine

  subroutine feed_lits(nl, v)          ! 値 v を nl 個
    integer(int64), intent(in) :: nl
    real, intent(in) :: v
    if (nl <= 0) return
    if (pass == 2) then
      packed(k+1:k+nl) = v
      runs(2, r) = runs(2, r) + nl
    end if
    k = k + nl
    lit_open = .true.
  end subroutine

  subroutine feed_fill(nf)
    integer(int64), intent(in) :: nf
    if (fill_zero) then
      call feed_zeros(nf)
    else
      call feed_lits(nf, fill)
    end if
  end subroutine

  subroutine feed_vals(v)
    real, intent(in) :: v(:)
    integer :: e
    do e = 1, size(v)
      if (rle_is_pzero(v(e))) then
        call feed_zeros(1_int64)
      else
        call feed_lits(1_int64, v(e))
      end if
    end do
  end subroutine

end subroutine


!----------------------------------------------------------------------
! 復号(コア)。窓に重なるリテラルだけを a に格納する(窓外は捨てる)
!----------------------------------------------------------------------
subroutine rle_decode_win(un, a, n1, n2, n3, o2, o3)
  integer, intent(in) :: un
  real, intent(out) :: a(:,:,:)
  integer, intent(in) :: n1, n2, n3, o2, o3
  integer(int64) :: n, n_total, nrun, nd, r, p, k, rem, q, cnt
  integer(int64), allocatable :: runs(:,:)
  real, allocatable :: packed(:)
  integer :: e1, e2, e3, m2, m3

  m2 = size(a, 2)
  m3 = size(a, 3)
  n = int(n1, int64) * n2 * n3
  read(un) n_total, nrun
  if (n_total /= n) then
    call par_abort("fileio: RLE element count mismatch (in save: " &
                   //itoa64(n_total)//" / target: "//itoa64(n)//")")
  end if
  allocate(runs(2, nrun))
  read(un) runs
  nd = sum(runs(2, :))
  allocate(packed(nd))
  read(un) packed                      ! nd=0 でも空レコードを読む(write と対)

  a = 0.0                              ! ゼロ部は +0.0(圧縮対象は +0.0 のみ)
  p = 1                                ! フラット位置(1 始まり)
  k = 1
  do r = 1, nrun
    p = p + runs(1, r)
    rem = runs(2, r)
    do while (rem > 0)
      q = p - 1
      e1 = int(mod(q, int(n1, int64))) + 1
      q = q / n1
      e2 = int(mod(q, int(n2, int64))) + 1
      e3 = int(q / n2) + 1
      cnt = min(rem, int(n1 - e1 + 1, int64))      ! 第 1 次元の残り
      if (e2 >= o2 .and. e2 <= o2 + m2 - 1 .and. e3 >= o3 .and. e3 <= o3 + m3 - 1) then
        a(e1:e1+int(cnt)-1, e2-o2+1, e3-o3+1) = packed(k:k+cnt-1)
      end if
      p = p + cnt
      k = k + cnt
      rem = rem - cnt
    end do
  end do
end subroutine


!----------------------------------------------------------------------
! 2 次元の場: 全域 (nx, ny)、窓 a の全域での左上 (i1, j1)。fill は窓外の値(既定 0)
!----------------------------------------------------------------------
subroutine fileio_write_rle_win2(un, a, nx, ny, i1, j1, fill)
  integer, intent(in) :: un, nx, ny, i1, j1
  real, intent(in), target, contiguous :: a(:,:)
  real, intent(in), optional :: fill
  real, pointer :: f3(:,:,:)
  real :: fv
  fv = 0.0
  if (present(fill)) fv = fill
  f3(1:1, 1:size(a, 1), 1:size(a, 2)) => a
  call rle_encode_win(un, f3, 1, nx, ny, i1, j1, fv)
end subroutine

subroutine fileio_read_rle_win2(un, a, nx, ny, i1, j1)
  integer, intent(in) :: un, nx, ny, i1, j1
  real, intent(out), target, contiguous :: a(:,:)
  real, pointer :: f3(:,:,:)
  f3(1:1, 1:size(a, 1), 1:size(a, 2)) => a
  call rle_decode_win(un, f3, 1, nx, ny, i1, j1)
end subroutine


!----------------------------------------------------------------------
! 3 次元(エッジ配列 (k, i, j)): 全域 (nk, nx1, ny1)、窓 a の全域での位置
! (第 2 次元 o2、第 3 次元 o3。いずれも 1 始まりのフラット添字)
!----------------------------------------------------------------------
subroutine fileio_write_rle_win3(un, a, nk, nx1, ny1, o2, o3, fill)
  integer, intent(in) :: un, nk, nx1, ny1, o2, o3
  real, intent(in) :: a(:,:,:)
  real, intent(in), optional :: fill
  real :: fv
  fv = 0.0
  if (present(fill)) fv = fill
  if (size(a, 1) /= nk) call par_abort("fileio: RLE window leading dimension mismatch")
  call rle_encode_win(un, a, nk, nx1, ny1, o2, o3, fv)
end subroutine

subroutine fileio_read_rle_win3(un, a, nk, nx1, ny1, o2, o3)
  integer, intent(in) :: un, nk, nx1, ny1, o2, o3
  real, intent(out) :: a(:,:,:)
  if (size(a, 1) /= nk) call par_abort("fileio: RLE window leading dimension mismatch")
  call rle_decode_win(un, a, nk, nx1, ny1, o2, o3)
end subroutine


!----------------------------------------------------------------------
! 全要素 0 の場(n 要素)を書く(「未使用成分はゼロを書いて形式を固定」用。
! 全域のゼロ配列を fileio_write_rle したものとバイト一致)
!----------------------------------------------------------------------
subroutine fileio_write_rle_zero(un, n)
  integer, intent(in) :: un
  integer(int64), intent(in) :: n
  integer(int64) :: runs(2, 1)
  real, allocatable :: packed(:)
  runs(1, 1) = n
  runs(2, 1) = 0
  allocate(packed(0))
  write(un) n, 1_int64
  write(un) runs
  write(un) packed
end subroutine


!----------------------------------------------------------------------
! 1 配列ぶんの RLE ストリーム(3 レコード)を読み飛ばす
!----------------------------------------------------------------------
subroutine fileio_skip_rle(un)
  integer, intent(in) :: un
  read(un)
  read(un)
  read(un)
end subroutine


end module
