!=======================================================================
! 設定ファイル(namelist)を開く入口(developer.md §274.1)
!   list_* と、namelist を自分で読む物理モジュールは、open を直接書かずに
!   ここを通す。理由は 2 つ:
!   1. 最後が改行で終わらないファイル。gfortran は、最後のグループの値を
!      変数に入れたうえで、iostat に -1(End of file)を返す。任意のグループを
!      読む側は、これを「グループが書かれていない」とみなすので、書いた設定が
!      黙って無視される。最後に改行がないときだけ、改行を足した一時的な写し
!      (scratch)を作って、それを読ませる。元のファイルは変えない
!   2. 開けないときのメッセージ。どの読み手も同じ 1 行の ERROR で止まる
!   設定ファイルは全ランクが冗長に読むので、判定は全ランクで同じ(par_stop)
!=======================================================================
module m_nmlfile
  use m_parallel, only : par_stop
  implicit none
  private

  public :: nmlfile_open

contains

!----------------------------------------------------------------------
! 設定ファイル fname を開き、読むための装置番号 un を返す(先頭に位置づけて
! ある。閉じるのは呼び出し側。写しの scratch は、閉じれば消える)。
!   group: 読む namelist のグループ名(エラーの本文の先頭に付ける)
!----------------------------------------------------------------------
subroutine nmlfile_open(un, fname, group)
  integer, intent(out) :: un
  character(len=*), intent(in) :: fname
  character(len=*), intent(in) :: group
  character(len=1), parameter :: lf = achar(10)
  character(len=1) :: last
  character(len=512) :: iom
  integer :: n, ios
  logical :: ex

  inquire(file=trim(fname), exist=ex)
  if (.not. ex) call par_stop(group//": cannot open "//trim(fname)//": no such file")

  ! 最後の 1 文字を読む(空のファイルや、大きさの分からないものは、そのまま読む)
  open(newunit=un, file=trim(fname), status='old', action='read', access='stream', form='unformatted', &
       iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop(group//": cannot open "//trim(fname)//": "//trim(iom))
  last = lf
  inquire(unit=un, size=n)
  if (n > 0) then
    read(un, pos=n, iostat=ios) last
    if (ios /= 0) last = lf
  end if
  close(un)

  open(newunit=un, file=trim(fname), status='old', action='read', iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop(group//": cannot open "//trim(fname)//": "//trim(iom))
  if (last /= lf) call copy_with_newline(un, fname, group)
end subroutine


!----------------------------------------------------------------------
! 開いてある un の中身を、どの行も改行で終わる scratch に写し、un をその
! 装置番号に取り替える(元のファイルは閉じる)。長い行も切らない
!----------------------------------------------------------------------
subroutine copy_with_newline(un, fname, group)
  integer, intent(inout) :: un
  character(len=*), intent(in) :: fname
  character(len=*), intent(in) :: group
  character(len=4096) :: buf
  character(len=512) :: iom
  integer :: ut, n, ios

  open(newunit=ut, status='scratch', action='readwrite', iostat=ios, iomsg=iom)
  if (ios /= 0) then
    call par_stop(group//": the last line of "//trim(fname)//" does not end with a line break (press Enter " &
                  //"at the end of the file); a temporary copy could not be made: "//trim(iom))
  end if
  do
    n = 0
    read(un, '(a)', advance='no', size=n, iostat=ios) buf
    if (ios == 0) then                       ! 行の途中(長い行を buf の長さずつ読んでいる)
      write(ut, '(a)', advance='no') buf(1:n)
    else                                     ! 行の終わりか、ファイルの終わり(改行のない最後の行を終わらせる)
      write(ut, '(a)') buf(1:n)
      if (.not. is_iostat_eor(ios)) exit
    end if
  end do
  close(un)
  rewind(ut)
  un = ut
end subroutine

end module m_nmlfile
