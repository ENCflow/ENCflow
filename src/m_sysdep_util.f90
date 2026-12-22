module m_sysdep_util
  use m_parallel, only : is_root, par_abort
  implicit none
  private

  public :: sysdep_mkdir
  public :: sysdep_copy_to_dir

contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! ディレクトリを作成
!   失敗したら理由を表示して止める(黙って終了コード 0 で終えない。rank 0 だけが
!   通る経路なので par_abort。§197.2)。コマンドは可変長(長いパスを切らない)
!----------------------------------------------------------------------
subroutine sysdep_mkdir(dirname)
  character(len=*), intent(in) :: dirname
  character(:), allocatable :: command
  integer :: i
  if (.not. is_root) return
  command = "mkdir -p "//trim(dirname)
  call execute_command_line(command, exitstat=i)
  if (i /= 0) call par_abort("sysdep: cannot create directory "//trim(dirname))
end subroutine


!----------------------------------------------------------------------
! ファイルをディレクトリにコピー(失敗時の停止とコマンドの長さは sysdep_mkdir と同じ)
!----------------------------------------------------------------------
subroutine sysdep_copy_to_dir(filename, dirname)
  character(len=*), intent(in) :: filename
  character(len=*), intent(in) :: dirname
  character(:), allocatable :: command
  integer :: i
  if (.not. is_root) return
  if (len_trim(filename) > 0) then
    command = "cp -f "//trim(filename)//" "//trim(dirname)
    call execute_command_line(command, exitstat=i)
    if (i /= 0) call par_abort("sysdep: cannot copy "//trim(filename)//" to "//trim(dirname)// &
                               "; check that the file exists")
  end if
end subroutine


end module
