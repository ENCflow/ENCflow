# Program structure (reading the source code, and adding a process)

> English mirror of docs/users_guide/program_structure.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md) | [Overview of ENCflow](overview.md) | [Parallel execution](parallel.md) | [Glossary](../glossary.md)

This page is for people who read the source code of ENCflow, who want to add a process of their own, or who are thinking
about how to put together a numerical model of their own. Each of the things that change quantities, such as rain, flow,
groundwater and sediment, is called a **process** here. The idea of coupling many processes is explained in the
[Overview of ENCflow](overview.md); this page deals with how it is written as a Fortran program. If you only run
computations, you can do without it.

**Key points**

- In a program with many processes, it pays to decide the following before the equations: how to divide the parts, who
  owns each quantity, the order of computation, the cost of unused features, and the agreement of answers in parallel
  runs. Then it is easier to extend and harder to break ([section 1](#problems)).
- ENCflow makes a module for each process, collects the shared quantities in one type, and writes the order of
  computation in one procedure. What a process may change shows in the way its arguments are written
  ([sections 2](#layers) to [4](#state)).
- To add a process, you write two files and add about 20 lines in fixed places. There is an example that was actually
  run ([section 8](#example)).
- The domain is divided in one direction only, input and output pass through one rank, and GPUs cannot be used. These
  are the limits of the present structure ([section 11](#limits)).

**Contents**

1. [The problems of a program with many processes](#1-the-problems-of-a-program-with-many-processes)
2. [How ENCflow is put together](#2-how-encflow-is-put-together)
3. [Following one time step](#3-following-one-time-step)
4. [The state, and who owns each quantity](#4-the-state-and-who-owns-each-quantity)
5. [How selectable methods are built](#5-how-selectable-methods-are-built)
6. [The life of a process: from reading the settings to cleaning up](#6-the-life-of-a-process-from-reading-the-settings-to-cleaning-up)
7. [Keeping the parallelization in one place](#7-keeping-the-parallelization-in-one-place)
8. [Example: adding a process](#8-example-adding-a-process)
9. [Three ways to add a feature](#9-three-ways-to-add-a-feature)
10. [Checking that a change has broken nothing](#10-checking-that-a-change-has-broken-nothing)
11. [Limits and compromises](#11-limits-and-compromises)
12. [Summary](#12-summary)

<a id="problems"></a>

## 1. The problems of a program with many processes

The shape of a program that solves a single process is more or less settled once you have decided the equations and the
method of solution. As the number of processes grows to 10 or 20, the difficulty moves outside the equations. Any model
has to find answers to the following six questions.

### How to divide the parts

The division that comes to mind most easily follows the procedure: "read the settings", "compute", "write the results".
With this division, however, a single change in the arrangement of the data forces you to change many parts. In a paper
of 1972, Parnas advised writing down not the steps but **the difficult decisions and the decisions that are likely to
change later**, and dividing the program so that each of them is hidden in one part[^parnas72]. Then the inside of a
part can change without touching the others. In a numerical model, the candidates are the equations of a process, the
way the work is divided, the format of the files, and so on.

### How to connect the parts

Alexander and Easterbrook, who examined the source code of eight climate models, distinguished two broad
shapes[^alexander15].

- **Keep the parts apart.** The atmosphere, the ocean, the land and so on remain separate programs and are connected to
  a go-between that passes values (a coupler). Parts are easy to replace, but the coupler becomes complex because it has
  to pass values between any two of them.
- **Build the parts in.** Parts that use the same grid are put inside a larger part. Passing values and dividing the
  work become simple, but the parts are harder to replace.

Which is better depends on whether the grids are the same, whether a part is also used on its own, and whether different
people build the parts.

### Who owns each quantity

The water depth is changed by the rain, by the flow and by the groundwater. If it can be rewritten from anywhere, you
cannot trace where it changed when a value goes wrong. So decide, for each quantity, where it is kept and which parts
may rewrite it. When two processes exchange water, you also need a way of writing in which the amount taken from one
side always equals the amount added to the other. If the two are computed separately, water vanishes or appears.

### How to hold selectable methods and unused features

Even in a program with many features, one computation uses only some of them. Unused features must not add memory or
computing time. And if branches of the kind "with this setting, use this equation" are scattered over the repeated part
of the computation, the program becomes hard to read and easy to get wrong. Think about where the choice is made once.

### Does the answer stay the same when the work is divided?

In a computer, the last digits of a sum of floating-point numbers can change when the order of addition changes. If the
grid is divided into several parts that are summed separately and then combined, the last digits of the total depend on
the way it was divided. Computations of the atmosphere and the ocean are sensitive to the slightest difference, and a
difference in the last digit soon grows large. This is why methods for totals that do not depend on the order of
addition have been devised[^hallberg14]. If the answer changes with the way the work is divided, you can no longer tell
whether a difference comes from a mistake in the program or from the division.

### Can you change the program without changing the results?

If adding a feature changes the results of a computation that does not use it, something has been broken. Easterbrook
and Johns, who studied the development of climate models at the UK Met Office, report that every change is built so that
a setting can switch it off, and that nightly tests check that, when it is off, the results are the same as before to
the last digit[^easterbrook09]. The same method checks that a run on one processor and a run divided among several give
the same results. The report also names a drawback: rewriting that changes the last digits becomes harder to do.

### The tools that Fortran provides

Fortran tends to be thought of as an old language, but the following tools have been added one after another since the
standard of 1990. Decyk and others showed that even within the 1990 standard you can express the main ideas of C++
classes, such as hiding the inside and keeping data and procedures together[^decyk97].

| Tool | What it does | Standard |
|---|---|---|
| Module | Puts procedures, types and variables together, and separates what can be used from outside from what is used only inside | Fortran 90 |
| Derived type | Puts several values and arrays together and makes them a named type | Fortran 90 |
| `intent` | States whether an argument is only read (`in`) or rewritten (`inout`). The compiler finds violations | Fortran 90 |
| Allocatable array | Its size is set during the run, and it takes memory only when needed. It can also be placed in a derived type | Fortran 90 (2003 inside types) |
| Procedure pointer | Decides once, during the run, which procedure is to be called | Fortran 2003 |
| Submodule | The contents of a module are written in separate files | Fortran 2008 |

<a id="layers"></a>

## 2. How ENCflow is put together

ENCflow answers the questions of [section 1](#problems) as follows.

| Question | Answer of ENCflow | Details |
|---|---|---|
| Dividing the parts | A module for each process. The way the work is divided, the format of the files and the way settings are read are each hidden in a module of their own, too | This section |
| Connecting them | All processes are built into one grid and coupled through the shared quantities. The order is written in one place | [Section 3](#step) |
| Owners of quantities | Shared quantities are placed in one type. Quantities that only one process uses are placed in the type of that process. An exchange subtracts and adds the same amount | [Section 4](#state) |
| Selectable methods, unused features | Decided once, during the preparation. An unused process allocates no arrays, and returns at once when it is called | [Section 5](#choice), [section 6](#life) |
| Answers when the work is divided | The same to the last digit, however it is divided | [Section 7](#parallel) |
| Changing without changing results | Comparison with saved results, to the last digit | [Section 10](#test) |

![Sizes of the modules, and which uses which](../../figs/program_modules_en.svg)

**Fig. 1:** Map of the source code. The area of a rectangle is proportional to the number of lines (about 90,000 in
all). An arrow points from the user to the used, and the number is the number of module pairs in which one declares that
it uses the other. Both were drawn by counting the lines and the `use` statements of the source. To keep the figure
readable, the arrows from the driver to the two lower layers, and those inside the layers other than the processes, are
left out.

The source is in `src/`, and the names of the files tell their roles.

| Name | Role |
|---|---|
| `main.f90`, `m_main.f90` | Driver. Calls the preparation, the computation step by step, and the clean-up |
| `m_<process>.f90` | Processes: `m_snow` (snow), `m_gwflow` (groundwater), `m_geomorph` (sediment) and so on |
| `m_<process>_<part>.f90` | Parts of a process: `m_gwflow_bucket`, `m_geomorph_debris` and so on |
| `list_<name>.f90` | Reads one group of the settings file |
| `m_state.f90`, `m_geoinfo.f90`, `m_sysparam.f90` | The shared state, information such as the terrain, the settings |
| `m_parallel_serial.f90`, `m_parallel_mpi.f90` | Dividing the work. One of the two is used ([section 7](#parallel)) |
| `m_fileio.f90`, `m_restart.f90`, `m_nmlfile.f90` and so on | Reading and writing files, saving and restarting, checking the settings file |
| `user_geoinfo.f90`, `user_initial.f90` | Where users write the terrain and the initial conditions as formulas ([section 9](#extend)) |

Almost all arrows point downwards. The processes use the shared state, but the shared state does not know the processes.
You can add a process without changing any computation on the side of the state. There are two exceptions that point
upwards: `m_output`, which writes distributions, and `m_record`, which records time series, read the channel area
fraction (the share of a cell that the channel takes up) and the discharge on the edges from the flow module.

**A process does not call the one-step computation of another process.** Even when snow melts and a river rises, the
snow module only adds to the water depth; it does not call the flow module. Only the driver decides the order of the
calls. In a process made of several parts, such as `m_gwflow` for groundwater or `m_geomorph` for sediment, an
organising module calls its own parts, and only those. Most of the arrows "among processes" in Fig. 1 are these links
between an organiser and its parts, or serve to read the information held by the following three modules.

- `m_meteo`: values of the weather, such as the air temperature corrected for elevation. Rain, snow, glaciers,
  evapotranspiration, frozen ground and lava use it. When a process asks for the air temperature at a given time, this
  module brings its values up to that time.
- `m_boundary`: the edges of the computed area, and the places where water is given to enter or leave. Many processes
  use it.
- `m_swflow_enc`: information on shapes held by the flow computation, such as the channel area fraction, the correction
  for steep slopes and the position of walls. Sediment, snow, glaciers, driftwood, water quality and others use it.

In addition, some pairs, such as lava and glaciers, share the same kind of computation by placing it in a common part
(`m_flow8`).

Apart from the air temperature of `m_meteo`, there are only three places in which a process, in the middle of its
computation, changes values held by another. Evapotranspiration calls the interception module so that the rain held on
the leaves evaporates first. The flow computation calls the boundary module to decide the release from a dam, and adds
the water that passed each structure to the record kept by the boundary module. Water quality writes the concentration
of the water that comes in from outside into the data of the boundary module.

<a id="step"></a>

## 3. Following one time step

The order in which the processes are coupled is in `run_step` of `src/m_main.f90`. The following is its skeleton (some
of the arguments, several stages and detailed conditions are left out).

```fortran
subroutine run_step(p, g, b, pr, ti, ic, s, ...)
  it = s%it + 1
  call m_state_updatetime(s, p, it)               ! advance the time by one step
  call m_bedmotion_calc(bm, p, g, s, it)          ! displacement of the ground
  if (mod(it, pr%idt_prupdate) == 0) then         ! at chosen intervals,
    call m_precip_makepre(pr, p, g, s, mt, pr_updated) ! make the distribution of the rain
  end if
  call m_intercept_step(ic, p, g, s, it)          ! interception by trees
  call m_snow_calc(sn, p, g, s, mt, pr_updated)   ! snow cover and melt
  call m_glacier_calc(gl, p, g, s, mt, it)        ! glaciers
  call m_boundary_makebdc(b, p, g, s, gw%cond)    ! water levels at the edges, and inflow
  call m_wavefield_calc(wf, p, g, s, it)          ! waves on the coast
  call m_swflow_calc(sw, p, g, b, s, ierror)      ! surface flow
  call m_gwflow_calc_vert(gw, p, g, s, mt, it)    ! infiltration
  call m_wq_infil(wq, p, g, s)                    ! substances carried by the infiltrated water
  call m_gwflow_calc_lat(gw, p, g, s, it)         ! lateral flow of groundwater
  call m_wq_calc(wq, p, g, b, s, gw%cond, it)     ! water quality
  call m_evap_calc(ev, p, g, b, s, ic, mt, it)    ! evapotranspiration
  call m_geomorph_calc(gm, p, g, s, b, it)        ! sediment and ground elevation
  call m_driftwood_calc(dw, p, g, s, b, it)       ! driftwood
  call m_state_calcstat(s, p, g)                  ! maxima and totals
  ...                                             ! screen and result files
end subroutine
```

All stages, and the reasons for this order, are in [section 4 of the Overview of ENCflow](overview.md#encflow). Here we
look at the way it is written.

**The arguments show what is read and what is rewritten.** Every process receives its own type, the settings `p` and
information such as the terrain `g`, in this order, followed by the shared state `s` and, only when needed, the types of
other processes.

| Argument | Type | Rewritten? | Contents |
|---|---|---|---|
| First (`sn`, `gw` and so on) | The type of the process | Yes (`intent(inout)`) | Quantities that only this process uses, and whether it is switched on |
| `p` | `t_sysparam` | No (`intent(in)`) | Settings |
| `g` | `t_geoinfo` | No (`intent(in)`) | Information read at the start: terrain, roughness, masks and so on |
| `s` | `t_state` | Yes (`intent(inout)`) | The shared state |
| The rest | Types of the boundaries, the weather, the interception and so on | Depends on the process | Only when information of other processes is needed |

Code in a process that rewrites the settings or the terrain information violates `intent(in)` and does not compile. That
"a process does not change the settings" is watched not by the care of a reader but by the compiler. The only exception
is the roughness: when an outside program hands over values during the run (the BMI of [section 9](#extend)), the driver
replaces them at the beginning of `run_step`.

**Unused processes are called, too.** For example, `m_snow_calc` is called even in a computation without snow, but it
returns at once at its first statement, `if (.not. sn%enabled) return`. Because `run_step` contains no branches of the
kind "if snow is used", the order can be read at a glance.

**What is moved is handed over with a record.** Water that infiltrates into the ground carries solutes with it.
`m_gwflow_calc_vert`, which computes the infiltration, adds the infiltrated amount to `s%fxg` of the shared state. The
following `m_wq_infil` reads it, moves the substance into the ground, and sets `s%fxg` back to 0. In a computation that
does not use water quality, the array `s%fxg` does not exist at all.

<a id="state"></a>

## 4. The state, and who owns each quantity

### Everything one computation needs is put in one type

The data of one computation are in a single type, `t_encflow`. Its components are the settings, the terrain information,
the shared state and the type of each process.

![Contents of the type that holds one computation, and its repetition for every grid](../../figs/program_types_en.svg)

**Fig. 2:** The containers of the data. (a) Everything that the computation of one grid needs is in `t_encflow`. (b) In
nesting, there are as many `t_encflow` as there are grids.

In computations that place a fine grid inside a coarse one (**nesting**), there are as many `t_encflow` as grids, and
the grid to be advanced is switched in turn. The module of a process looks only at the type it receives, so it does not
know which grid it is computing. Values are passed between the grids by `m_nest`, and the driver does the switching. The
exception is a part that keeps variables inside a module; when the grids are switched, those variables are swapped as
well ([section 11](#limits)).

### The shared state

`t_state` is where the quantities shared among the processes are kept. The following are its main components, taken from
`src/m_state.f90` with shortened comments.

```fortran
type t_state
  real :: t                           ! current time (s)
  integer :: it                       ! number of the step
  real, allocatable :: h(:,:)         ! water depth (m)
  real, allocatable :: u(:,:), v(:,:) ! velocity (m/s)
  real, allocatable :: e(:,:)         ! water level (m)  e = z + h
  real, allocatable :: z(:,:)         ! ground elevation (m)
  real, allocatable :: hg(:,:)        ! storage in the ground (m)
  real, allocatable :: swe(:,:)       ! snow water equivalent (m); only when snow is used
  real, allocatable :: hi(:,:)        ! ice thickness (m); only when glaciers are used
  ...
end type
```

There are four rules for where things are kept.

1. **A quantity that changes is kept in one place only.** The ground elevation that changes during the computation is
   `s%z` and nothing else: it changes when sediment moves, and it changes when the ground sinks. What remains in
   `t_geoinfo` is the ground elevation read at the start, which is not rewritten any more. There is never a doubt about
   which one is newer.
2. **Arrays of quantities that only some processes use are allocated only when needed.** `s%swe` is allocated by the
   snow module during the preparation. Other modules find out with `allocated(s%swe)` whether snow is being computed.
   Besides depth and velocity, quantities that are read in many places, such as the rain and the storage in the ground,
   are allocated even when they are not used.
3. **Quantities that only one process uses are kept in the type of that process.** For example, the water in the three
   tanks of the soil water index is in `t_swi` and cannot be seen by other processes. Only the value of the index is
   written to the shared state.
4. **A quantity that follows from others is updated by the process that changed them.** A process that has changed the
   water depth or the ground elevation also updates the water level, `s%e = s%z + s%h`, in the same loop.

### An exchange subtracts and adds the same amount

To move water between two places, the amount to be moved is computed in one variable, subtracted from one side, and the
same variable is added to the other. The following is the centre of `m_gwflow_bucket`, which computes the infiltration.
The treatment of the channel area fraction, the share of a cell covered by houses, the shape of the cross-section,
frozen ground and infiltration from the river bed is left out.

```fortran
do j = dcp%js, dcp%je
  do i = g%wx(1,j), g%wx(2,j)
    if (g%x(i,j) <= 0) cycle                 ! cell that is not computed
    if (g%sw(i,j) > 0) cycle                 ! sea
    ! amount to move: the smallest of what can infiltrate,
    ! the surface water and the free space in the soil
    fx = min(rt*dts, s%h(i,j), gwb%cap - s%hg(i,j))
    fx = max(fx, 0.0)
    s%h(i,j)  = s%h(i,j)  - fx               ! subtract it from the surface,
    s%hg(i,j) = s%hg(i,j) + fx               ! and add the same amount to the ground
    if (allocated(s%fxg)) s%fxg(i,j) = s%fxg(i,j) + fx
    s%e(i,j)  = s%z(i,j)  + s%h(i,j)         ! the water level is updated here, too
  end do
end do
```

Because `fx` is limited by the amount of surface water, the water depth cannot become negative either. The rules to
follow when adding another method of infiltration are collected, as a contract of six items, at the head of this file.

<a id="choice"></a>

## 5. How selectable methods are built

ENCflow has many places where you can choose. They are built in three ways, according to the kind of choice.

![Use of procedure pointers, a flag for each part, and submodules](../../figs/program_choice_en.svg)

**Fig. 3:** How selectable places are built. (a) When one of several is chosen, a procedure pointer settles during the
preparation which procedure is called. (b) When parts are used together, a flag for each part (a mark that says whether
it is used) decides. (c) When one process is large, its contents are divided into submodules.

### Choosing one of several

For infiltration there are a method with a constant infiltration capacity and the Green–Ampt method, and only one of
them is used. Places like this are built with a **procedure pointer**, a variable that holds "which procedure is to be
called". The following is `m_swflow`, the interface to the flow computation (some of the components are left out).

```fortran
type t_swflow
  procedure(procedure_swflow_init),    pointer, nopass :: init    => null()
  procedure(procedure_swflow_calc),    pointer, nopass :: calc    => null()
  procedure(procedure_swflow_dispose), pointer, nopass :: dispose => null()
end type

! during the preparation, choose once
if (p%f_gridsystem == 0) then
  sw%calc => m_swflow_enc_calc             ! ENC grid
else if (p%f_gridsystem == 1) then
  sw%calc => m_swflow_stg_calc             ! STG grid
else
  call par_stop("list_sysparam: f_gridsystem must be 0(ENC) or 1(STG)")
end if

! in every step, just call the chosen one
call sw%calc(p, g, b, s, ierror)
```

`procedure_swflow_calc` is a template (an abstract interface) that fixes the order and the types of the arguments. Write
a new method to fit this template, and it can join the choices. If it does not fit, the compilation stops.

### Using several together

The groundwater has parts such as lateral flow, a weathered bedrock layer, a conduit continuum layer (sewers and the
like), pumping and frozen ground, and they can be used in combination. In places like this, each part has a flag that
says whether it is used (`lat_enabled`, `pump_enabled` and so on) and a type of its own. Parts that are not used add
neither arrays nor computation. Combinations that are not possible (for example, two parts that would both set the
capacity) are detected during the preparation, and the program stops. Combinations of processes are built in the same
way.

### Dividing a large module

The flow module `m_swflow_enc` has about 19,000 lines in all. Because this is hard to handle in one file, parts such as
advection, channels, boundaries and the non-hydrostatic correction are divided into **submodules**. A submodule sees the
quantities that are private to its parent module as they are. `m_geomorph` for sediment is divided into 16 submodules,
too, such as debris flow, bank erosion and collapse.

When the contents of a submodule change, other files that use the parent module do not have to be recompiled, because
the agreement with the outside (the order and the types of the arguments) stays on the side of the parent.

Inheritance of types (`extends`) and polymorphism, in which the type decides the behaviour (`class`), are not used in
the core of the computation. Switching is written with the three ways above.

<a id="life"></a>

## 6. The life of a process: from reading the settings to cleaning up

The modules of the processes have procedures named in the same way, and the driver calls them at fixed times.

![How procedures, arrays and files behave during the preparation, the repetition and the clean-up](../../figs/program_life_en.svg)

**Fig. 4:** The life of a process. The upper row shows the procedures that are called, the middle row the extent of the
arrays held in memory, and the lower row the files that are read and written.

### Reading the settings

The group `&list_snow` of the settings file is read by a module called `list_snow`. Modules that begin with `list_`
**only read the values** and do not examine their meaning. The range of the values and their combination with other
settings are checked by `m_snow_init`. This keeps the way of reading (the format of the file) apart from the meaning
(the rules of the model).

Typing errors are found before reading. With the standard way of reading in Fortran, a misspelt group name cannot be
told apart from a group that is not written. If you misspell the name of a group that may be left out, it is silently
ignored, and the computation goes on with the default values. When ENCflow opens a file, it checks the names of all
groups, and stops with a message if it finds a name it does not know.

### Preparing

`m_snow_init` proceeds in the following order.

1. If the settings file is not specified (`fn_snow`), it returns without allocating arrays. The components of the type
   keep the values for "not used".
2. It reads the settings and checks for contradictions. For example, if the setting of the air temperature, which the
   snow computation needs (`fn_meteo`), is missing, it shows the reason and stops.
3. It allocates the arrays and puts in the initial values. If the computation continues an earlier one, it reads the
   saved values.
4. It sets the mark "used" (`sn%enabled`).

The order of the preparation has a meaning as well. A process that uses the arrays of another process is prepared after
it. This order, too, is written in one place, in the driver.

### Cleaning up, saving and restarting

When a computation is divided in time, the state is saved in files. The shared state is written by `m_state`, and
quantities of a single process by the `_dispose` of that process, each to its own file. Adding a process does not change
the format of the files saved by the others. On a restart, the program stops if a file it needs is missing. It also
stops when you try to restart after removing a process that stores water, such as snow, rice paddies or the storage
function method, so that the stored water does not vanish silently. How to save and restart, and the conditions under
which the results are the same as those of an uninterrupted run, are in [Suspend and Restart](restart.md).

<a id="parallel"></a>

## 7. Keeping the parallelization in one place

ENCflow divides the work by two methods, one on top of the other. Within one computer, **threads** (OpenMP), which use
the same memory, share the loop over the rows. To divide the work among several computers, the grid is cut into bands
that extend from side to side. Several copies of the same program run at the same time, and each takes charge of one
band. Each running copy is called a **rank** (MPI) and has its own memory.

![Bands and halos, the share of the threads, and how totals are collected](../../figs/parallel_bands_en.svg)

**Fig. 5:** How the work is divided (the same figure as in [Parallel execution](parallel.md)).

### Two modules with the same name

Only one module, `m_parallel`, communicates. There are two files with different contents. Both are named `m_parallel` as
modules, and both have the same procedures.

- `m_parallel_serial.f90`: the version for a single rank. The exchange with neighbours does nothing (only with a
  periodic boundary does it copy the rows of the opposite side). It can also be used on a computer without MPI.
- `m_parallel_mpi.f90`: the version that communicates with MPI. Of all the source files, only this one calls MPI
  procedures.

Which of them is used is chosen in the settings of the compilation (`MODE` in `make.inc`). Not one character of the
other source files differs between the two. `#ifdef`, which switches source code by conditions, is not used either.

### The standard form of a loop

The loop over the cells has the same form in every process.

```fortran
!$omp parallel do schedule(static) private(i, j, w) default(none) shared(dcp, g, s, p)
do j = dcp%js, dcp%je                 ! only the rows of the band in our charge
  do i = g%wx(1,j), g%wx(2,j)         ! the range of columns with cells to compute in this row
    if (g%x(i,j) <= 0) cycle          ! skip cells that are not computed
    ...
  end do
end do
!$omp end parallel do
```

- **Only the rows of our own band are rewritten.** Rows of a neighbouring band may be read but are never written.
- **When values of a neighbour are needed, a copy is fetched first.** Outside the band there is a copy of two rows (the
  **halo**), and the single line `call par_halo_cell(s%h)` replaces it with the new values of the neighbouring ranks.
- **The range of columns to compute is held for each row.** Even for a long and narrow area such as a catchment, the
  empty parts of the rectangular grid are passed over.
- **All shared variables are written down.** With `default(none)`, the compiler finds variables that were forgotten. The
  mistake in which threads write over each other shows up as results that change now and then and is hard to find later,
  so it is prevented when the code is written.

### Totals that do not depend on how the work is divided

For a total such as the amount of water, each rank first adds up each of its rows. Next, the subtotals of the rows are
collected on one rank and added in order from the northernmost row. Whichever rank is in charge of a row, the order of
addition is the same, so the total is the same to the last digit. Only as many values as there are rows are collected,
so there is little communication. However, one rank performs as many additions as there are rows, so in a computation
with very many rows this remains as a part that does not become faster with more ranks. There are other methods for
totals that do not depend on the division (the reference in [section 1](#problems)).

### Arrays are made wide and held narrow

Reading the terrain involves computations that look over the whole area (filling depressions, tracing how channels
connect, and so on). Once the computation has started, each rank's own band is enough. So the extent of the arrays
changes in three periods (the middle row of Fig. 4).

1. During reading and preprocessing, all ranks hold the masks over the wide extent. Coefficients such as the roughness
   are held by one rank only.
2. The division into bands is decided. The number of rows in charge is varied so that the ranks have similar numbers of
   cells to compute.
3. When the preparation is finished, every array is reduced to the rank's own band and its halo.

<a id="example"></a>

## 8. Example: adding a process

Let us add a process that counts, for each cell, how long the inundation lasted. It is a simple computation that only
adds up the time during which the water depth was above a chosen value. **This example is not part of ENCflow.** It was
added to a copy of the source, compiled and run.

### The module that reads the settings

This is `src/list_floodtime.f90`.

```fortran
module list_floodtime
  use m_sysparam, only : t_sysparam
  use m_nmlfile, only : nmlfile_open
  use m_parallel, only : par_info, par_stop
  implicit none
  private
  public :: t_list_floodtime, list_floodtime_read

  type t_list_floodtime
    real :: ft_hmin = 0.05                ! time above this depth counts as inundation (m)
  end type

contains

subroutine list_floodtime_read(p, list)
  type(t_sysparam), intent(in) :: p
  type(t_list_floodtime), intent(inout) :: list
  real :: ft_hmin
  integer :: un, ios
  character(len=1024) :: iom
  namelist /list_floodtime/ ft_hmin

  ft_hmin = list%ft_hmin                  ! items not written in the file keep the default of the type
  call par_info("reading list_floodtime in "//trim(p%fn_floodtime))
  call nmlfile_open(un, p%fn_floodtime, "list_floodtime")
  read(un, nml=list_floodtime, iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop("list_floodtime: cannot read namelist: "//trim(iom))
  close(un)
  list%ft_hmin = ft_hmin
end subroutine

end module
```

### The module of the process

This is `src/m_floodtime.f90`. Only its three procedures, for preparation, computation and clean-up, can be seen from
outside.

```fortran
module m_floodtime
  use m_sysparam, only : t_sysparam
  use m_geoinfo, only : t_geoinfo
  use m_state, only : t_state
  use list_floodtime, only : t_list_floodtime, list_floodtime_read
  use m_parallel, only : dcp, is_root, par_info, par_stop
  use m_restart, only : restart_write_cell, restart_read_cell
  use m_sysdep_util, only : sysdep_mkdir
  implicit none
  private
  public :: t_floodtime, m_floodtime_init, m_floodtime_calc, m_floodtime_dispose

  type t_floodtime                        ! what only this process uses
    logical :: enabled = .false.
    real :: hmin = 0.0                    ! depth regarded as inundation (m)
  end type

contains

! preparation: without the setting, return without allocating anything
subroutine m_floodtime_init(ft, p, s)
  type(t_floodtime), intent(out) :: ft
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(inout) :: s
  type(t_list_floodtime) :: list
  logical :: found
  integer :: un

  if (len_trim(p%fn_floodtime) == 0) return
  call list_floodtime_read(p, list)
  if (list%ft_hmin < 0.0) call par_stop("list_floodtime: ft_hmin must be >= 0")
  ft%hmin = list%ft_hmin
  allocate(s%tfl(dcp%ish:dcp%ieh, dcp%jsh:dcp%jeh), source = 0.0)

  if (p%f_state_restore > 0) then         ! when continuing an earlier run, read its values
    inquire(file=trim(p%dir_save)//"/floodtime.dat", exist=found)
    if (.not. found) call par_stop("floodtime: state file not found: "//trim(p%dir_save)//"/floodtime.dat")
    if (is_root) open(newunit=un, file=trim(p%dir_save)//"/floodtime.dat", form="unformatted", status="old")
    call restart_read_cell(un, s%tfl)
    if (is_root) close(un)
  end if
  ft%enabled = .true.
  call par_info("flood duration enabled")
end subroutine

! computation of one step
subroutine m_floodtime_calc(ft, p, g, s)
  type(t_floodtime), intent(in) :: ft
  type(t_sysparam), intent(in) :: p
  type(t_geoinfo), intent(in) :: g
  type(t_state), intent(inout) :: s
  integer :: i, j

  if (.not. ft%enabled) return
  !$omp parallel do schedule(static) private(i, j) default(none) shared(dcp, ft, p, g, s)
  do j = dcp%js, dcp%je                   ! only the rows of the band in our charge
    do i = g%wx(1,j), g%wx(2,j)           ! the range of columns with cells to compute in this row
      if (g%x(i,j) <= 0) cycle            ! cell that is not computed
      if (g%sw(i,j) > 0) cycle            ! sea
      if (s%h(i,j) > ft%hmin) s%tfl(i,j) = s%tfl(i,j) + p%dt
    end do
  end do
  !$omp end parallel do
end subroutine

! clean-up: if the state is to be saved, write it here
subroutine m_floodtime_dispose(ft, p, s)
  type(t_floodtime), intent(inout) :: ft
  type(t_sysparam), intent(in) :: p
  type(t_state), intent(inout) :: s
  integer :: un

  if (.not. ft%enabled) return
  if (p%f_state_save > 0) then
    if (is_root) then
      call sysdep_mkdir(p%dir_save)
      open(newunit=un, file=trim(p%dir_save)//"/floodtime.dat", form="unformatted", status="replace")
    end if
    call restart_write_cell(un, s%tfl)    ! called by all ranks (collects the bands; rank 0 writes)
    if (is_root) close(un)
  end if
  deallocate(s%tfl)
  ft%enabled = .false.
end subroutine

end module
```

Four things are worth noticing.

- **No words of MPI appear.** As long as you use the range of the band, `dcp%js` to `dcp%je`, and call the saving
  procedure on all ranks, the process also works when the work is divided. It does not read neighbouring cells, so the
  halo does not have to be exchanged either.
- **When it is not used, no array is allocated.** The procedure of the computation, too, returns at its first line.
- **The result is kept in the shared state.** Writing it out is left to `m_output`, so this module does not know the
  format of the files.
- **Nothing is given back to the flow.** The process only reads, so adding it should not change any other result. This
  is checked below.

### Registering it

In seven existing files, 21 lines in all are added (or changed).

| File | What is added | Lines |
|---|---|---|
| `src/list_sysparam.f90` | The setting name `fn_floodtime`, in the type, the variables used for reading, and the list of the `namelist` statement | 6 |
| `src/m_sysparam.f90` | The same name, in the type of the settings | 2 |
| `src/m_nmlfile.f90` | `t_group("list_floodtime", "fn_floodtime")` in the table of known groups | 1 |
| `src/m_state.f90` | `real, allocatable :: tfl(:,:)` in the shared state | 1 |
| `src/m_output.f90` | `if (allocated(s%tfl)) call output_matrix(o, p, g, "Tf", s%tfl, k)` | 1 |
| `src/m_main.f90` | The `use` statement, the component of `t_encflow`, the calls for preparation, computation and clean-up, the copy of the settings file | 6 |
| `src/Makefile` | The names of the two files, and which modules they use | 4 |

The call of the computation, `call m_floodtime_calc(ft, p, g, s)`, is placed in `run_step` after all processes have
finished, just before `m_state_calcstat`, which obtains the maxima. In this way the time is counted after the water
depth has taken its final value of the step.

To use it, add the following to the settings file.

```text
&list_sysparam
  ...
  fn_floodtime = "-"        ! read &list_floodtime in the same file
/

&list_floodtime
  ft_hmin = 0.3             ! count the time above 0.3 m
/
```

### Checking it

An added process is checked in the following order. The example passed all five.

| What is checked | Method | Result of the example |
|---|---|---|
| It does not change other computations when it is not used | Compare verification cases with their saved results | test/wave agreed to the last digit |
| It does not change the flow when it is used | Compare the water depths and the records of runs with and without it | In a run of two simulated hours with rain on the Chichibu catchment (grid spacing 100 m), the contents of the files were the same |
| The answer is the same when the work is divided | Compare one rank with two ranks | The distribution of the duration and the records were the same |
| The answer is the same when the run is stopped and continued | Save after one hour and compute the rest as a continuation | The distribution of the duration was the same as in the uninterrupted run |
| Nothing outside the arrays is read or written | Build with the option that checks array bounds (`-fcheck=all` of gfortran) and compute with two ranks | It finished without stopping, and the results were the same as with one rank (10 simulated minutes) |

Whether the process itself is right is checked with a problem whose answer is known. In this example, if you compute a
box in which the water level rises at a constant rate, you can work out the time of inundation by hand.

<a id="extend"></a>

## 9. Three ways to add a feature

Writing a module is one of three ways. The other two are easier.

| Way | What it suits | What you write |
|---|---|---|
| [User routines](user_routines.md) | Giving the terrain or the initial conditions by formulas | One procedure in `src/user_geoinfo.f90` or `src/user_initial.f90` |
| [BMI](../../../bmi/README.en.md) | Reading values, giving rain or ground elevation, or deciding the release of a dam, during the computation. Coupling with other models | A program on the calling side, in Python or another language |
| A process module | A new process that works on all cells in every step | The two files and the registration of [section 8](#example) |

The **BMI** (Basic Model Interface) is an agreement to use numerical models through common calls: prepare, advance one
step, read and hand over values, clean up[^hutton20]. In ENCflow, a thin layer placed outside the core (`bmi/`)
translates the public procedures of the driver (`m_main_initialize`, `m_main_update`, `m_main_get_value` and so on) into
the names of the BMI. The types inside the core are not shown to the outside. Outside programs can be used as they are
even when the inside is rebuilt.

If you are not sure which to use, ask whether it computes on all cells in every step. If it does, writing it as a module
is faster and can be used as it is when the work is divided (computations called from Python through the BMI run on one
rank only at present). If it does not, writing it outside with the BMI leaves you less to change when you move to a new
version of ENCflow.

You may freely copy and modify ENCflow (Apache License 2.0). Pull requests with code for the core are not accepted at
present. Proposals for features are welcome ([contributing](../../../CONTRIBUTING.en.md)). The rules for adding to the
core and the history of the design are in the [map of the architecture](../../architecture.md) and the
[development record](../../developer.md) for developers (both in Japanese only).

<a id="test"></a>

## 10. Checking that a change has broken nothing

### Comparing to the last digit

Some of the verification cases come with results that were checked and saved (the reference). After changing the
program, the same computation is run and the result files are compared. No difference is tolerated.

- Rewriting that only makes the program faster should leave **all results the same**.
- When a feature has been added, **the results of computations that do not use it** should be the same.
- When the part that divides the work has been changed, the results should be **the same with one, two and four ranks**.

This is possible because the default of the compilation (`OPT = strict`) holds back optimisations that change the last
digits. With the setting that gives priority to speed (`OPT = fast`) the last digits change, and this comparison cannot
be used. The conditions are explained in detail in
[Parallel execution](parallel.md#reproducibility-and-build-conditions).

Agreement to the last digit is **no evidence that the results are right**. It only says that they are the same as
before. Whether they are right is checked with problems whose answer is known and by comparison with experiments. Most
verification cases are judged as passed or failed by comparison with theoretical values or with conditions that have to
hold ([Verification and validation](../validation.md)).

### Machines check what people overlook

Each time a change is merged, the following checks run automatically on GitHub.

| Check | What it finds |
|---|---|
| Computing the verification cases (with one rank and with two) | Changes of the results, disagreement with theory |
| Checking the syntax with another compiler (flang) | Code that only one compiler accepts |
| Comparing the `use` statements with the Makefile | Dependencies that were forgotten |
| Checking the OpenMP directives | A missing `default(none)`, shared variables that were not written down |
| Comparing the variables kept in modules with a registered list | Variables that would be mixed between grids in nesting |
| Comparing the names of the settings in the documents and the source | Settings without an explanation, explanations of settings that no longer exist |

Every night, the remaining verification cases, computations with other numbers of ranks, computations that check reading
and writing outside arrays, and computations with other versions of the compiler are run as well.

<a id="limits"></a>

## 11. Limits and compromises

- **The grid is divided by rows only.** A rank takes charge of at least two rows, so the number of ranks is at most half
  the number of rows. The more ranks there are, the thinner the bands, and the larger the share of the halo exchange
  compared with the computation.
- **Input and output pass through one rank.** When whole distributions are written, the memory and the speed of that
  rank set the limit.
- **It does not run on GPUs.** The parallelization uses only MPI and OpenMP threads on CPUs.
- **The order of the processes cannot be changed in the settings.** It is the order written in `run_step`. To change the
  order and study its effect, you edit the source.
- **The variables of the flow module `m_swflow_enc` and the band ranges are outside `t_encflow`.** Both are variables
  kept inside a module. The variables of the flow module, such as the discharge on the edges, are grouped into several
  types, but the procedures of the flow module, and the other processes that use values such as the channel area
  fraction, read them directly by name instead of receiving them as arguments. The same holds for `dcp`, which holds the
  band ranges and related values. In nesting, both are swapped each time the grid is switched. Making them components of
  `t_encflow` and passing them as arguments would give them the same form as the other quantities, but this is how it is
  at present.
- **There are large files.** The parent of the flow module has about 7,000 lines, and the next largest, the wave module,
  about 4,000.
- **There are few tests of single parts.** Most of the verification examines the results of a whole computation.
  Programs that take out and test a single procedure exist only for some parts, such as the reading and writing of
  files.
- **The check by comparison to the last digit has drawbacks, too** ([section 1](#problems)). An improvement that changes
  the last digits is not finished until a person has reviewed the new results and regenerated the saved ones.
- **The comments in the source are in Japanese.** The messages on the screen are in English.

<a id="summary"></a>

## 12. Summary

- A module for each process, one type for the shared quantities, one procedure for the order. Once these three are
  settled, where to read stays the same however many processes there are.
- What is rewritten is stated in the types of the arguments and their `intent`, and the compiler keeps watch.
- An unused process uses neither memory nor time. Adding one does not change other computations, and this is checked by
  comparing the results to the last digit.
- The way the work is divided is hidden in one module. A person who writes a process thinks only of the range of the
  band and the exchange of the halo.

If you start reading the source, the following order is an easy path.

1. `m_main_all` and `run_step` in `m_main.f90`: the flow of the whole.
2. `t_state` in `m_state.f90`: the list of shared quantities, each with an explanation.
3. `list_snow.f90` and `m_snow.f90`: a small process that has everything from preparation to saving.
4. `m_gwflow_bucket.f90`: the contract of a process that exchanges water.
5. `m_parallel_serial.f90`: the interface of the parallelization. This version does not communicate, so it is short to
   read.
6. `m_swflow_enc_calc` in `m_swflow_enc.f90`: the order of the flow computation. Read it side by side with the equations
   in [ENC grid and time integration](encgrid.md).

## References

[^parnas72]: Parnas, D. L. (1972): On the criteria to be used in decomposing systems into modules. *Communications of the ACM*, 15(12), 1053–1058. doi:10.1145/361598.361623 (compares, for one example, a division along the steps of the procedure with a division that hides decisions)
[^alexander15]: Alexander, K. and Easterbrook, S. M. (2015): The software architecture of climate models: a graphical comparison of CMIP5 and EMICAR5 configurations. *Geoscientific Model Development*, 8, 1221–1232. doi:10.5194/gmd-8-1221-2015 (compares in diagrams the sizes of the parts of eight climate models and how they are connected)
[^hallberg14]: Hallberg, R. and Adcroft, A. (2014): An order-invariant real-to-integer conversion sum. *Parallel Computing*, 40(5–6), 140–143. doi:10.1016/j.parco.2014.04.007 (a method that converts numbers into sets of integers before adding, to obtain a total that does not depend on the order)
[^easterbrook09]: Easterbrook, S. M. and Johns, T. C. (2009): Engineering the software for understanding climate change. *Computing in Science & Engineering*, 11(6), 65–74. doi:10.1109/MCSE.2009.193 (a study of the way of development at the Met Office Hadley Centre)
[^decyk97]: Decyk, V. K., Norton, C. D. and Szymanski, B. K. (1997): How to express C++ concepts in Fortran90. *Scientific Programming*, 6(4), 363–390. doi:10.1155/1997/570746 (from the abstract)
[^hutton20]: Hutton, E. W. H., Piper, M. D. and Tucker, G. E. (2020): The Basic Model Interface 2.0: A standard interface for coupling numerical models in the geosciences. *Journal of Open Source Software*, 5(51), 2317. doi:10.21105/joss.02317
