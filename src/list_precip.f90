module list_precip
  use m_sysparam, only : t_sysparam
  use m_parallel, only : par_info, par_stop
  implicit none
  private

  public :: t_list_precip
  public :: list_precip_read

  integer, parameter :: maxpathlen = 256
  integer, parameter :: nprmax = 999


  type t_list_precip
    ! 降雨タイプ(0:降雨なし, 1:一様時系列, 2:分布×割合時系列, 3:分布時ファイルリスト)
    integer :: prtype = 0
    real :: dt_prupdate = 1                        ! 降雨分布更新時間間隔 (min)
    real :: prval(1:2,1:nprmax) = -9999            ! 降水量時系列 (無意味な値で初期化しておく)
    character(len=maxpathlen) :: fn_prmap = ""     ! 降雨分布ファイル名
    real :: dt_maplist = 60                        ! 降雨分布ファイル時間間隔 (min)
    real :: dt_mapunit = 0                         ! 降雨分布ファイルの値の積算時間 (min)
                                                   ! (0 なら prtype=2 は1日、prtype=3 は dt_maplist)
    character(len=80) :: dt_maplist_c = ""         ! 降雨分布ファイル時間間隔 (d, h, m, s。単位なしは分)
    character(len=80) :: dt_mapunit_c = ""         ! 降雨分布ファイルの値の積算時間 (d, h, m, s。単位なしは分)
    character(len=maxpathlen) :: fn_maplist = ""   ! 降雨分布ファイル名リスト名
    real :: runoff_rate = 1.0                      ! 流出率
  end type

contains

!======================================================================
!========================== PUBLIC ROUTINES ===========================
!======================================================================

!----------------------------------------------------------------------
! 降水設定ファイルを読み込む
!----------------------------------------------------------------------
subroutine list_precip_read(p, list)
  type(t_sysparam), intent(in) :: p
  type(t_list_precip), intent(inout) :: list
  integer :: prtype
  real :: dt_prupdate
  real :: prval(1:2,1:nprmax)
  character(:), allocatable :: fn_prmap
  real :: dt_maplist
  real :: dt_mapunit
  character(:), allocatable :: dt_maplist_c
  character(:), allocatable :: dt_mapunit_c
  character(:), allocatable :: fn_maplist
  real :: runoff_rate
  integer :: un
  integer :: ios
  character(len=1024) :: iom
  namelist /list_precip/ prtype, dt_prupdate, prval, fn_prmap, &
          dt_maplist, dt_maplist_c, fn_maplist, dt_mapunit, dt_mapunit_c, &
          runoff_rate


  fn_prmap = list%fn_prmap
  dt_prupdate = list%dt_prupdate
  prtype = list%prtype
  prval = list%prval
  fn_prmap = list%fn_prmap
  dt_maplist = list%dt_maplist
  dt_mapunit = list%dt_mapunit
  dt_maplist_c = list%dt_maplist_c
  dt_mapunit_c = list%dt_mapunit_c
  fn_maplist = list%fn_maplist
  runoff_rate = list%runoff_rate

  !---- 設定ファイルを読み込む ----
  call par_info("reading list_precip in "//trim(p%fn_precip))
  open(newunit=un, file=trim(p%fn_precip), status='old', iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_precip: cannot open fn_precip ("//trim(p%fn_precip)//"): "//trim(iom))
  read(un, nml=list_precip, iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_precip: failed to read namelist: "//trim(iom))
  close(un)

  list%prtype = prtype
  list%dt_prupdate = dt_prupdate
  list%prval = prval
  list%fn_prmap = fn_prmap
  list%dt_maplist = dt_maplist
  list%dt_mapunit = dt_mapunit
  list%dt_maplist_c = dt_maplist_c
  list%dt_mapunit_c = dt_mapunit_c
  list%fn_maplist = fn_maplist
  list%runoff_rate = runoff_rate


end subroutine


!======================================================================
!========================== PRIVATE ROUTINES ==========================
!======================================================================

end module
