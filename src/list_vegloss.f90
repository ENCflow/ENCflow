module list_vegloss
  ! 木の流出と倒伏の設定ファイル(fn_vegloss の namelist)の読み込み専任
  ! (層契約 §12)。生の値を t_list_vegloss に運ぶだけで、解釈・検証・既定値の適用・
  ! 導出は m_vegloss の init が行う(developer.md §208)。
  !   &list_vegloss : 有効化・木 1 本が倒れるモーメント(根の強さ)・本数密度・根の深さ(それぞれ一様か分布)と、
  !                   失われた木がその場に残す抵抗の割合
  ! 未指定の番兵は実数 −9999。グループ不在は全番兵のまま(init が判定)。
  use m_sysparam, only : t_sysparam
  use m_parallel, only : par_info, par_stop
  implicit none
  private
  public :: t_list_vegloss
  public :: list_vegloss_read

  integer, parameter :: maxpathlen = 256

  type t_list_vegloss
    integer :: f_vegloss = 1                        ! 0 で書いたまま一時無効化
    real :: vl_mcrit = -9999.0                      ! 木 1 本が倒れるモーメント M_c (N m)の一様値
    character(len=maxpathlen) :: fn_vl_mcrit = ""   ! 同じ量の分布(0 のセルは倒伏を判定しない。vl_mcrit と排他)
    real :: vl_ntree = -9999.0                      ! 1 m2 あたりの木の本数 N (1/m2)の一様値(M_c を与えるときに要る)
    character(len=maxpathlen) :: fn_vl_ntree = ""   ! 同じ量の分布(0 のセルは倒伏を判定しない。vl_ntree と排他)
    real :: vl_droot = -9999.0                      ! 根の深さ D_root (m)の一様値
    character(len=maxpathlen) :: fn_vl_droot = ""   ! 同じ量の分布(0 のセルは侵食を判定しない。vl_droot と排他)
    real :: vl_resid = -9999.0                      ! 失われた木がその場に残す抵抗の割合 r_b(0〜1。未指定 = 0.2)
  end type

contains


!----------------------------------------------------------------------
! 設定ファイルを読み込む(グループ不在可。構文エラーは停止)
!----------------------------------------------------------------------
subroutine list_vegloss_read(p, list)
  type(t_sysparam), intent(in) :: p
  type(t_list_vegloss), intent(out) :: list
  integer :: un, ios
  character(len=256) :: msg

  integer :: f_vegloss
  character(len=maxpathlen) :: fn_vl_mcrit, fn_vl_ntree, fn_vl_droot
  real :: vl_mcrit, vl_ntree, vl_droot, vl_resid

  namelist /list_vegloss/ f_vegloss, vl_mcrit, fn_vl_mcrit, vl_ntree, fn_vl_ntree, vl_droot, fn_vl_droot, vl_resid

  f_vegloss = list%f_vegloss
  vl_mcrit = list%vl_mcrit
  fn_vl_mcrit = list%fn_vl_mcrit
  vl_ntree = list%vl_ntree
  fn_vl_ntree = list%fn_vl_ntree
  vl_droot = list%vl_droot
  fn_vl_droot = list%fn_vl_droot
  vl_resid = list%vl_resid

  call par_info("reading list_vegloss in " // trim(p%fn_vegloss))
  open(newunit=un, file=trim(p%fn_vegloss), status='old', action='read', iostat=ios)
  if (ios /= 0) call par_stop("list_vegloss: cannot open " // trim(p%fn_vegloss))
  read(un, nml=list_vegloss, iostat=ios, iomsg=msg)
  if (ios > 0) call par_stop("list_vegloss: cannot read namelist: " // trim(msg))
  close(un)

  list%f_vegloss = f_vegloss
  list%vl_mcrit = vl_mcrit
  list%fn_vl_mcrit = fn_vl_mcrit
  list%vl_ntree = vl_ntree
  list%fn_vl_ntree = fn_vl_ntree
  list%vl_droot = vl_droot
  list%fn_vl_droot = fn_vl_droot
  list%vl_resid = vl_resid
end subroutine

end module
