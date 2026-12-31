module m_sysdep_util
  use, intrinsic :: iso_fortran_env, only : output_unit
  use m_parallel, only : is_root, par_stop, par_abort, par_barrier
  implicit none
  private

  public :: sysdep_mkdir
  public :: sysdep_copy_to_dir
  public :: sysdep_show_cwd

contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! ディレクトリを作成
!   失敗したら理由を表示して止める(黙って終了コード 0 で終えない。rank 0 だけが
!   通る経路なので par_abort。§200.2)。コマンドは可変長(長いパスを切らない)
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
! 設定ファイルをディレクトリにコピー(失敗時の停止とコマンドの長さは sysdep_mkdir と同じ)
!   ないファイルは、読むとき(m_nmlfile)と同じ 1 行の ERROR で止める。設定ファイルは全ランクが読むので、判定は
!   全ランクで同じ(par_stop。developer.md §274.1)
!----------------------------------------------------------------------
subroutine sysdep_copy_to_dir(filename, dirname)
  character(len=*), intent(in) :: filename
  character(len=*), intent(in) :: dirname
  character(:), allocatable :: command
  integer :: i
  logical :: ex
  if (len_trim(filename) == 0) return
  inquire(file=trim(filename), exist=ex)
  if (.not. ex) call par_stop("sysdep: cannot open "//trim(filename)//": no such file")
  if (.not. is_root) return
  command = "cp -f "//trim(filename)//" "//trim(dirname)
  call execute_command_line(command, exitstat=i)
  if (i /= 0) call par_abort("sysdep: cannot copy "//trim(filename)//" to "//trim(dirname))
end subroutine


!----------------------------------------------------------------------
! いまいるディレクトリ(設定ファイル・データ・結果の相対パスの起点)を、標準出力に
! 1 行で示す(developer.md §274.3)
!   言語標準には、これを得る手続きがない。環境変数 PWD は、シェルを通さない起動
!   (Python の cwd=、make -C など)で実際の場所と違うので使わず、シェルの pwd に聞く。
!   表示だけなので、失敗しても止めない。
!   全ランクがそろって呼ぶ。rank0 が出し終わるまでほかのランクを待たせる(先に進んだランクが入力の間違いを
!   見つけて par_abort で全体を止めると、いちばん要るときに、この行が出ないまま終わる)
!----------------------------------------------------------------------
subroutine sysdep_show_cwd()
  integer :: i, j
  if (is_root) then
    flush(output_unit)               ! ここまでの出力を先に出す(シェルの出力と順を入れ替えない)
    call execute_command_line('printf ''main: working directory: %s\n'' "$(pwd)"', exitstat=i, cmdstat=j)
  end if
  call par_barrier()
end subroutine


end module
