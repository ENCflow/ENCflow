!======================================================================
! test_bmi: BMI アダプタの検証ドライバ(逐次)
!
!   ENCflow のケースを BMI 経由で最後まで実行する。呼び出し列は
!   initialize → update×nt → finalize となり、既存 CLI(m_main_all)と
!   同一のため、result/Log.txt は既存 reference とビット一致するはず
!   (= BMI 経由の等価性検証。test/<case> ディレクトリで実行し、
!   Compare_ref.sh で比較する)。
!
!   併せて以下を検査する(不合格なら非零終了):
!   - 格子情報の整合(size = nx*ny、shape は [ny, nx] 順)。ネスト系
!     (fn_nest)では全格子(grid 0 = ルート、1.. = 一覧の順)について
!     検査し、各格子の変数(object 部に ~grid<id>)の get と nbytes も確認
!   - 時間情報(開始・終了・刻み。前半は update_until、後半は update で進める)と、
!     導出量の整合(終了時の max |ux| <= max 速さ)
!   - 誤用が BMI_FAILURE になること(未知変数・サイズ不一致・過去への
!     update_until・終了後の update・存在しない格子)
!
!   - ダム・湖沼の点の格子(§133。type "unstructured"): 節点数 = 大きさ、辺・面 0、
!     節点の x・y、ダムの量の get と nbytes。外部運転(f_dam_mode = 6)のダムが
!     あれば(目標放流量が入力表にある)、初めから 1 歩ずつ進め、各歩の前に
!     貯水量を初期値へ戻す決定的な制御(目標 = max(0, 流入 + (V − V0)/τ)、
!     τ = 1800 s)を set する(MPI の np によらず結果が一致することの検査用)
!
!   使い方:  ./test_encflow_bmi param.txt [set]
!     第2引数 set: 中間時点で get した h・z をそのまま set して継続する
!     (同値 set の不変性 = Log は set なしと一致するはず。z の set は
!     z 更新プロセスが無効なケースでのみ使えることに注意)。
!     MPI 版(test_encflow_bmi_mpi)は mpirun で全ランク起動する。
!======================================================================
program test_bmi
  use bmif_2_0
  use bmi_encflow, only : encflow_bmi
  implicit none

  type(encflow_bmi) :: model
  character(len=256) :: fn
  character(len=BMI_MAX_COMPONENT_NAME), pointer :: cname
  character(len=BMI_MAX_VAR_NAME), pointer :: onames(:)
  character(len=BMI_MAX_UNITS_NAME) :: units
  integer :: i, nx, ny, gsize, nstep, nhalf, icount, ocount
  integer :: g, ng, gid, nbytes, gsz
  character(len=BMI_MAX_TYPE_NAME) :: gtype
  ! ダム・湖沼(§133): 目標放流量の入力があれば各歩の前に制御を set する
  character(len=*), parameter :: v_dam_vol = "reservoir_water__volume"
  character(len=*), parameter :: v_dam_qin = "reservoir_water~incoming__volume_flow_rate"
  character(len=*), parameter :: v_dam_tgt = "reservoir_water~outgoing~target__volume_flow_rate"
  double precision, parameter :: tau_dam = 1800.0d0
  logical :: dam_ctl
  integer :: ndam, k
  double precision, allocatable :: dvol(:), dqin(:), dtgt(:), dvol0(:)
  logical :: do_set        ! 同値 set の不変性検査を行うか(第2引数 'set')
  integer :: shp(2)
  double precision :: t, t0, tend, dt
  double precision :: spacing(2), origin(2)
  double precision, allocatable :: h(:), z(:)
  double precision, allocatable :: hbad(:)

  if (command_argument_count() < 1) then
    write(*, '(a)') "usage: test_encflow_bmi parameterfile [set]"
    stop 2
  end if
  call get_command_argument(1, fn)
  do_set = .false.
  if (command_argument_count() >= 2) then
    getopt: block
      character(len=16) :: arg2
      call get_command_argument(2, arg2)
      do_set = (trim(arg2) == "set")
    end block getopt
  end if

  ! ---- initialize と基本情報 ----
  call chk(model%initialize(trim(fn)), "initialize")
  call chk(model%get_component_name(cname), "get_component_name")
  call chk(model%get_input_item_count(icount), "get_input_item_count")
  call chk(model%get_output_item_count(ocount), "get_output_item_count")
  call chk(model%get_output_var_names(onames), "get_output_var_names")
  write(*, '(a,a)') "bmi: component = ", trim(cname)
  write(*, '(a,i0,a,i0)') "bmi: input vars = ", icount, ", output vars = ", ocount
  ng = 0
  do i = 1, ocount
    call chk(model%get_var_units(trim(onames(i)), units), "get_var_units")
    call chk(model%get_var_grid(trim(onames(i)), gid), "get_var_grid")
    write(*, '(a,a,a,a,a,i0)') "bmi:   output: ", trim(onames(i)), " [", trim(units), "]  grid ", gid
    ng = max(ng, gid + 1)
  end do
  write(*, '(a,i0)') "bmi: grids = ", ng

  ! ---- 全格子の情報の整合(ネスト系では 2 格子以上) ----
  do g = 0, ng - 1
    call chk(model%get_grid_type(g, gtype), "get_grid_type")
    if (trim(gtype) == "unstructured") then
      call check_dam_grid(g)            ! ダム・湖沼の点の格子(§133)
      cycle
    end if
    call chk(model%get_grid_shape(g, shp), "get_grid_shape")
    call chk(model%get_grid_size(g, gsz), "get_grid_size")
    call chk(model%get_grid_spacing(g, spacing), "get_grid_spacing")
    call chk(model%get_grid_origin(g, origin), "get_grid_origin")
    write(*, '(a,i0,a,i0,a,i0,a,2f12.4,a,2f14.4)') "bmi: grid ", g, ": shape [ny, nx] = ", &
      shp(1), " x ", shp(2), ", spacing [dy, dx] =", spacing, ", origin [y0, x0] =", origin
    if (gsz /= shp(1) * shp(2)) call die("grid size /= nx*ny")
    ! その格子の h: nbytes = 8 byte × size、get が通る(非ルートは修飾名)
    varg: block
      character(len=BMI_MAX_VAR_NAME) :: vname
      double precision, allocatable :: hg(:)
      if (g == 0) then
        vname = "surface_water__depth"
      else
        vname = "surface_water~grid" // trim(adjustl(itoa_(g))) // "__depth"
      end if
      call chk(model%get_var_nbytes(trim(vname), nbytes), "get_var_nbytes")
      if (nbytes /= gsz * 8) call die("var nbytes /= 8*size")
      allocate(hg(gsz))
      call chk(model%get_value_double(trim(vname), hg), "get_value h on grid")
      write(*, '(a,i0,a,es13.6)') "bmi: grid ", g, ": initial max h = ", maxval(hg)
    end block varg
  end do
  ! 存在しない格子の問い合わせは FAILURE
  call chkf(model%get_grid_size(ng, gsz), "get_grid_size of a nonexistent grid")
  call chkf(model%get_var_grid("surface_water~grid" // trim(adjustl(itoa_(ng))) // "__depth", gid), &
            "get_var_grid of a nonexistent grid")

  ! ---- 格子情報の整合 ----
  call chk(model%get_grid_shape(0, shp), "get_grid_shape")
  call chk(model%get_grid_size(0, gsize), "get_grid_size")
  call chk(model%get_grid_spacing(0, spacing), "get_grid_spacing")
  call chk(model%get_grid_origin(0, origin), "get_grid_origin")
  ny = shp(1)
  nx = shp(2)
  write(*, '(a,i0,a,i0,a,i0)') "bmi: grid shape [ny, nx] = ", ny, " x ", nx, ", size = ", gsize
  write(*, '(a,2f12.3)') "bmi: grid spacing [dy, dx] = ", spacing
  write(*, '(a,2f14.3)') "bmi: grid origin  [y0, x0] = ", origin
  if (gsize /= nx * ny) call die("grid size /= nx*ny")

  ! ---- 時間情報 ----
  call chk(model%get_start_time(t0), "get_start_time")
  call chk(model%get_end_time(tend), "get_end_time")
  call chk(model%get_time_step(dt), "get_time_step")
  nstep = nint((tend - t0) / dt)
  write(*, '(a,f10.3,a,f12.3,a,f8.4,a,i0)') &
    "bmi: t0 = ", t0, ", tend = ", tend, ", dt = ", dt, ", nsteps = ", nstep

  allocate(h(gsize), z(gsize))
  ! ---- ダムの外部運転の制御(目標放流量が入力表にあるとき。§133) ----
  dam_ctl = .false.
  call chk(model%get_input_var_names(onames), "get_input_var_names")
  do i = 1, size(onames)
    if (trim(onames(i)) == v_dam_tgt) dam_ctl = .true.
  end do
  if (dam_ctl) then
    call chk(model%get_var_grid(v_dam_tgt, gid), "get_var_grid (dam target)")
    call chk(model%get_grid_size(gid, ndam), "get_grid_size (dams)")
    allocate(dvol(ndam), dqin(ndam), dtgt(ndam), dvol0(ndam))
    call chk(model%get_value_double(v_dam_vol, dvol0), "get_value dam volume (t0)")
    write(*, '(a,i0,a,f8.1,a)') "bmi: dam control: ", ndam, &
      " dams, target = max(0, Qin + (V - V0)/tau), tau = ", tau_dam, " s (external dams only)"
    ! 誤用: 負の目標は FAILURE
    dtgt = -1.0d0
    call chkf(model%set_value_double(v_dam_tgt, dtgt), "set negative dam target")
  end if

  ! ---- 誤用の検査(FAILURE が返ること。状態は変更されない) ----
  call chkf(model%get_value_double("no_such__variable", h), "get unknown name")
  allocate(hbad(gsize - 1))
  call chkf(model%get_value_double("surface_water__depth", hbad), "get with wrong size")
  call chkf(model%update_until(t0 - dt), "update_until into the past")
  call chkf(model%set_value_double("no_such__variable", h), "set unknown name")
  call chkf(model%set_value_double("surface_water__depth", hbad), "set h with wrong size")
  call chkf(model%set_value_double( &
    "atmosphere_water__precipitation_leq-volume_flux", hbad), "set pre with wrong size")

  ! ---- 前半は update_until、後半は update で最後まで進める ----
  nhalf = nstep / 2
  if (dam_ctl) then
    do
      call chk(model%get_current_time(t), "get_current_time")
      if (t >= t0 + dt * (dble(nhalf) - 0.5d0)) exit
      call dam_control()
      call chk(model%update(), "update (dam control)")
    end do
  else
    call chk(model%update_until(t0 + dt * dble(nhalf)), "update_until (half)")
  end if
  call chk(model%get_current_time(t), "get_current_time")
  call chk(model%get_value_double("surface_water__depth", h), "get_value h")
  write(*, '(a,f10.3,a,es13.6,a,i0)') &
    "bmi: t = ", t, "  max h = ", maxval(h), "  at flat index ", maxloc(h, dim=1)

  ! ---- 同値 set の不変性(第2引数 'set' 指定時のみ) ----
  ! いま get した h・z をそのまま set して継続する。結果(Log)は
  ! set なしの実行と一致するはず。MPI では get の有効値は rank0 のみ、
  ! set の scatter 元も rank0 なので、このまま全ランクで呼べばよい
  if (do_set) then
    call chk(model%get_value_double("land_surface__elevation", z), "get_value z (half)")
    call chk(model%set_value_double("land_surface__elevation", z), "set z (same value)")
    call chk(model%set_value_double("surface_water__depth", h), "set h (same value)")
    write(*, '(a)') "bmi: same-value set of h and z staged (invariance check)"
    ! 機能依存の入力変数(hg・swe。§76)が表にあれば同じく同値 set する
    ! (入力表に載る = 存在する。受理はバケツ・側方のみ = ga 構成では
    !  このドライバを set 付きで走らせない)。粗度 rn(P 区分。§77)も
    ! 同値 set する(ENC 格子系のみ受理 = STG ではこのドライバを set
    ! 付きで走らせない)
    call chk(model%get_input_var_names(onames), "get_input_var_names")
    do i = 1, size(onames)
      if (trim(onames(i)) == "soil_water__leq-depth" .or. &
          trim(onames(i)) == "snowpack__liquid-equivalent_depth" .or. &
          trim(onames(i)) == "land_surface_water_flow__manning_n_parameter") then
        call chk(model%get_value_double(trim(onames(i)), z), "get_value "//trim(onames(i)))
        call chk(model%set_value_double(trim(onames(i)), z), "set "//trim(onames(i))//" (same value)")
        write(*, '(a,a,a)') "bmi: same-value set of ", trim(onames(i)), " staged"
      end if
    end do
  end if

  do
    call chk(model%get_current_time(t), "get_current_time")
    if (t >= tend) exit
    if (dam_ctl) call dam_control()
    call chk(model%update(), "update")
  end do

  ! ---- 終了時刻到達後の update は FAILURE ----
  call chkf(model%update(), "update beyond end time")

  call chk(model%get_value_double("surface_water__depth", h), "get_value h (final)")
  call chk(model%get_value_double("land_surface__elevation", z), "get_value z")
  write(*, '(a,f10.3)') "bmi: final t = ", t
  write(*, '(a,es13.6,a,es13.6)') "bmi: final max h = ", maxval(h), &
    ",  max z = ", maxval(z)
  ! 速さと流速成分(導出量)の整合: max|(ux,uy)| <= max vv(+丸め)
  call chk(model%get_value_double("surface_water_flow__speed", z), "get_value speed")
  call chk(model%get_value_double("surface_water__x_component_of_velocity", h), &
           "get_value ux")
  write(*, '(a,es13.6,a,es13.6)') "bmi: final max speed = ", maxval(z), &
    ",  max |ux| = ", maxval(abs(h))
  if (maxval(abs(h)) > maxval(z) * (1.0d0 + 1.0d-12)) call die("|ux| exceeds speed")

  call chk(model%finalize(), "finalize")
  write(*, '(a)') "bmi: all checks passed"

contains

  subroutine check_dam_grid(gg)
    ! ダム・湖沼の点の格子(非構造。節点だけ)の整合と、ダムの量の get(§133)
    integer, intent(in) :: gg
    integer :: n, ne, nf, nb, j
    double precision, allocatable :: xx(:), yy(:), vv(:)
    character(len=BMI_MAX_VAR_NAME), parameter :: names(5) = [character(len=BMI_MAX_VAR_NAME) :: &
      "reservoir_water_surface__elevation", "reservoir_water__volume", &
      "reservoir_water~incoming__volume_flow_rate", "reservoir_water~outgoing__volume_flow_rate", &
      "reservoir_water~spilled__volume_flow_rate"]
    call chk(model%get_grid_size(gg, n), "get_grid_size (dams)")
    call chk(model%get_grid_node_count(gg, j), "get_grid_node_count (dams)")
    call chk(model%get_grid_edge_count(gg, ne), "get_grid_edge_count (dams)")
    call chk(model%get_grid_face_count(gg, nf), "get_grid_face_count (dams)")
    if (n < 1 .or. j /= n .or. ne /= 0 .or. nf /= 0) call die("dam grid: node/edge/face counts")
    allocate(xx(n), yy(n), vv(n))
    call chk(model%get_grid_x(gg, xx), "get_grid_x (dams)")
    call chk(model%get_grid_y(gg, yy), "get_grid_y (dams)")
    call chkf(model%get_grid_shape(gg, shp), "get_grid_shape of the dam grid")
    write(*, '(a,i0,a,i0,a,2f14.3)') "bmi: grid ", gg, ": unstructured (dams), nodes = ", n, &
      ", first dam at (x, y) =", xx(1), yy(1)
    do j = 1, size(names)
      call chk(model%get_var_nbytes(trim(names(j)), nb), "get_var_nbytes (dams)")
      if (nb /= n * 8) call die("dam var nbytes /= 8*ndam")
      call chk(model%get_value_double(trim(names(j)), vv), "get_value "//trim(names(j)))
    end do
    call chk(model%get_value_double("reservoir_water_surface__elevation", vv), "get dam level")
    write(*, '(a,es13.6)') "bmi: dams: initial level of dam 1 = ", vv(1)
  end subroutine check_dam_grid

  subroutine dam_control()
    ! 貯水量を初期値へ戻す決定的な制御。外部運転でないダムの要素は無視される(§133)
    call chk(model%get_value_double(v_dam_vol, dvol), "get_value dam volume")
    call chk(model%get_value_double(v_dam_qin, dqin), "get_value dam inflow")
    do k = 1, ndam
      dtgt(k) = max(0.0d0, dqin(k) + (dvol(k) - dvol0(k)) / tau_dam)
    end do
    call chk(model%set_value_double(v_dam_tgt, dtgt), "set dam target")
  end subroutine dam_control

  subroutine chk(status, what)
    integer, intent(in) :: status
    character(len=*), intent(in) :: what
    if (status /= BMI_SUCCESS) then
      write(*, '(a,a,a,i0,a)') "bmi: FAILED: ", what, " (status = ", status, ")"
      stop 1
    end if
  end subroutine chk

  subroutine chkf(status, what)
    ! 誤用が BMI_FAILURE になることの検査
    integer, intent(in) :: status
    character(len=*), intent(in) :: what
    if (status /= BMI_FAILURE) then
      write(*, '(a,a,a,i0,a)') "bmi: FAILED (expected failure): ", what, &
        " (status = ", status, ")"
      stop 1
    end if
  end subroutine chkf

  subroutine die(what)
    character(len=*), intent(in) :: what
    write(*, '(a,a)') "bmi: FAILED: ", what
    stop 1
  end subroutine die

  function itoa_(n) result(str)
    integer, intent(in) :: n
    character(len=12) :: str
    write(str, '(i0)') n
  end function itoa_

end program test_bmi
