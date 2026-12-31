# Ranks, threads and core binding (setting up MPI and OpenMP runs)

> English mirror of docs/users_guide/parallel_run.md. The Japanese file is the master copy.

[Parallel execution chapter](parallel.md) | [User's guide index](../users_guide.md)

This page explains how to choose the number of ranks and the number of OpenMP threads, and how ranks are bound to
cores, when you run the MPI version `encflow_mpi` directly with `mpirun` or write a job script for a computing
centre. It also shows what happens when the settings are wrong, and how to tell the cause from the symptoms when
a run does not advance. Most of it is not specific to ENCflow and applies to any program that combines MPI and
OpenMP. How the domain is divided and how results stay reproducible are in [Parallel execution](parallel.md);
building the MPI version is in the [installation guide](../install.md#4-building-the-mpi-hybrid-version).

**Key points**

- Within one machine (node), keep ranks × threads at or below the number of cores (§1).
- Without `OMP_NUM_THREADS`, each rank starts as many threads as the cores it may use. That number depends on
  which cores mpirun binds the rank to, and it changes with the MPI implementation, its version and the number of
  ranks. Once you choose the number of ranks, set the number of threads explicitly as well (§2, §3).
- When ranks × threads exceeds the number of cores, the results do not change (they are bit-identical), but the
  computation slows down. With a small domain it becomes hundreds of times slower and looks stopped (§4).
- On a machine shared with other computations, when the ranks plus the other computations outnumber the cores, the
  waits for MPI communication slow the run down in the same way, even with 1 thread per rank. With Open MPI,
  `--mca mpi_yield_when_idle 1` prevents this (§4).
- Conversely, when a rank is bound to a single core, more threads do not make it faster (§3).
- When a run does not advance or is slow, checking in the order of §5 narrows down the cause.

**Contents**

1. [Ranks, threads and cores](#1-ranks-threads-and-cores)
2. [How the number of threads is set](#2-how-the-number-of-threads-is-set)
3. [Default binding by mpirun](#3-default-binding-by-mpirun)
4. [What happens with too many threads](#4-what-happens-with-too-many-threads)
5. [Telling the causes apart from the symptoms](#5-telling-the-causes-apart-from-the-symptoms)
6. [Example settings](#6-example-settings)
7. [Limitations](#7-limitations)
- [Related documents](#related-documents)

## 1. Ranks, threads and cores

![Ranks, threads and cores](../../figs/parallel_run_terms_en.svg)

**Figure 1:** Four ranks × two threads on a machine (node) with eight cores. An MPI rank is a process; in ENCflow
each rank owns a band of the domain (a block of rows). A thread is a worker that OpenMP starts inside a rank;
the threads share the loops over the rank's band. Every core runs one thread, so no core is idle and none is
contended.

The MPI version of ENCflow computes in parallel on two levels: ranks (MPI processes) and threads (OpenMP). The
usual layout splits the work between nodes by ranks and within a node by threads, but you may also place several
ranks on one node. You set two numbers.

| Number | How it is set |
|---|---|
| Ranks | `mpirun -np N` (`-n N` for MPICH's `mpiexec`), or the job scheduler's settings |
| Threads per rank | The environment variable `OMP_NUM_THREADS`. Without it, see §2 |

There is one rule: **on each node, keep ranks × threads at or below the number of cores of that node**.

`nproc` on Linux and `sysctl -n hw.ncpu` on macOS print the number of cores. However, GNU `nproc` prints the value
of the environment variables `OMP_NUM_THREADS` and `OMP_THREAD_LIMIT` when they are set, so run it with them
emptied, as in `OMP_NUM_THREADS= OMP_THREAD_LIMIT= nproc`. Both commands count logical CPUs, which on a CPU with
SMT (hyper-threading) can be twice the number of physical cores (on Linux, the number of physical cores is
Core(s) per socket × Socket(s) in the output of `lscpu`). If other computations run on the same machine,
subtract the cores they use.

With eight cores, 8 ranks × 1 thread, 4 × 2 and 2 × 4 all give the same results
([Parallel execution](parallel.md#reproducibility-and-build-conditions)), so you can pick the fastest
combination. More ranks mean more communication; more threads mean more synchronization. Which is faster depends
on the size of the domain and on the machine, so compare them with a short run.

## 2. How the number of threads is set

With `OMP_NUM_THREADS` set, each rank starts that many threads. On a single machine, the ranks receive the
environment variables of the shell that ran `mpirun`. Whether environment variables reach other nodes in a
multi-node run depends on the MPI implementation and the job scheduler (Open MPI's `mpirun` passes them with
`-x OMP_NUM_THREADS`).

Without `OMP_NUM_THREADS`, the OpenMP runtime decides the number of threads. The OpenMP runtime of gfortran
(libgomp) starts as many threads as the CPUs the process may use (its CPU affinity). Which CPUs a rank may use
depends on which cores mpirun or the job scheduler bound (pinned) it to. A rank bound to one core gets 1 thread;
an unbound rank gets as many threads as the machine has cores (§3). For the OpenMP of other compilers, check
their documentation for the default.

At start-up ENCflow prints the number of ranks and the number of threads of rank 0. The example below ran
`mpirun -np 3` on a 4-core machine without `OMP_NUM_THREADS`.

```
main: number of processes: 3
main: number of threads: 4
```

On a single machine, compare the product of the two with the number of cores (here 3 × 4 = 12, too many for 4
cores). On several nodes, compare the number of ranks placed on one node times the number of threads with the
number of cores of one node. The line shows the value for rank 0, so if ranks are bound differently, other ranks
can have a different number of threads.

## 3. Default binding by mpirun

![Binding and thread count](../../figs/parallel_run_binding_en.svg)

**Figure 2:** Three cases on a 4-core machine. (a) Two ranks × two threads: every core runs one thread. (b) With
Open MPI 4's defaults and two ranks, each rank is bound to one core, so even with `OMP_NUM_THREADS=2` the two
threads share that core. Two cores stay idle, and more threads do not make the run faster. (c) With three ranks and
no `OMP_NUM_THREADS`, each rank starts 4 threads, and 12 threads compete for 4 cores (§4).

`mpirun` may bind each rank to particular cores. Whether it binds, and to what unit, differs by MPI
implementation, version and number of ranks. The defaults within what was checked are as follows.

| How the run is started | Default binding | Threads per rank without `OMP_NUM_THREADS` |
|---|---|---|
| Open MPI 4 `mpirun`, 2 ranks or fewer | Each rank bound to one core | 1 |
| Open MPI 4 `mpirun`, 3 ranks or more | Bound per socket (CPU package) | The cores of one socket (all cores on a one-socket machine) |
| Open MPI `mpirun --bind-to none` | Not bound | All cores |
| MPICH 4 `mpiexec` | Not bound | All cores |

The defaults of Open MPI 4.1 are also stated in `mpirun --help binding`; with more ranks than cores it does not
bind.

Adding threads inside a bound rank only makes them share the bound core (Figure 2(b)). The run does not slow
down, but it does not speed up either (uni0 of [test/fluvroute](../../../test/fluvroute/en/README.md), 9 × 60
cells, with 2 ranks: 5.5 s with 1 thread and 6.6 s with 4 threads). To let each rank use several cores with
Open MPI, remove the binding with `--bind-to none`, or bind each rank to several cores (§6).

With Open MPI, `mpirun --report-bindings` shows the binding. Below is the default for two ranks; `B` marks the
cores a rank may use.

```
[host:12345] MCW rank 0 bound to socket 0[core 0[hwt 0]]: [B/././.]
[host:12345] MCW rank 1 bound to socket 0[core 1[hwt 0]]: [./B/./.]
```

An unbound rank is reported as `MCW rank 0 is not bound (or bound to all available processors)`. On Linux,
`taskset -cp <PID>` (where `<PID>` is the process ID) also shows the CPUs a running process may use.

## 4. What happens with too many threads

![Why too many threads look like a hang](../../figs/parallel_run_wait_en.svg)

**Figure 3:** (a) With enough cores. At the end of a parallel region (where OpenMP shares out a loop), threads
that finish first wait for the rest, but all arrive soon. (b) Three ranks × four threads sharing four cores.
Waiting threads keep using their cores, so a thread that has not computed yet waits for its turn on a core from
the OS.

At the end of an OpenMP parallel region, all threads of a rank wait until every one has arrived. With the default
wait policy of gfortran's OpenMP (libgomp), a waiting thread does not sleep at once but keeps using the CPU for a
while (spin waiting). With enough cores this makes the threads meet sooner (Figure 3(a)).

When there are more threads than cores, a thread that has not computed yet waits for its turn from the OS while
the waiting threads keep using the cores (Figure 3(b)). In a small domain, where one parallel region computes
for microseconds, every parallel region gains a wait of milliseconds, and the computation becomes hundreds of
times slower. It keeps advancing and its results do not change, but the display does not advance, so the run
looks stopped. The larger the domain, the longer each parallel region computes, and the smaller the slowdown in
proportion.

| Run (4-core machine, 3 ranks) | 1 thread per rank | 4 threads per rank (not set) | Ratio |
|---|---|---|---|
| 9 × 60 cells (uni0 of test/fluvroute) | 4.1–4.3 s | 1,584 s | about 380 |
| 385 × 385 cells ([test/wave](../../../test/wave/en/README.md)) | 14.8 s | 34.5 s | about 2.3 |

In both, the results with 4 threads were the same as with 1 thread (uni0 matched the serial result byte for byte;
wave matched its reference).

The same happens from two ranks when ranks are not bound (`--bind-to none`, or MPICH's default). uni0 run with
`--bind-to none` and 2 ranks × 4 threads advanced only about a quarter of the computation in 240 s (with 1
thread, the whole run takes 5.3 s).

In a single process (the serial `encflow` or a single rank) with more threads than cores, the slowdown is much
smaller. libgomp shortens its waits when it has more threads than the CPUs it may use (uni0 with the serial
version: 17.5 s with 12 threads on 4 cores, 3.6 s with 4 threads). With several ranks, the threads of each rank do
not exceed the CPUs that rank may use, so they keep the default wait policy even when other ranks use the same
cores.

When exceeding the cores cannot be avoided (for example on a machine shared with other computations), setting
`OMP_WAIT_POLICY=passive` makes waiting threads release their cores at once, so the slowdown shrinks (uni0 with 3
ranks × 4 threads: 23.3 s, about 5 times the 1-thread time). With enough cores, however, passive makes the run
slower, because every synchronization has to wake sleeping threads (uni0 with the serial version and 4 threads:
3.6 s becomes 8.3 s; 2 ranks × 2 threads with `--bind-to none`: 3.8 s becomes 6.2 s). Use passive only when
exceeding the cores cannot be avoided.

**Waits for MPI communication.** The same happens with ranks instead of threads. By default in Open MPI, a rank
waiting for communication from a neighbouring rank keeps checking whether it has arrived and keeps using its CPU.
Open MPI makes waiting ranks give up their cores only when the ranks outnumber the slots that mpirun counts (by
default the cores; see the description of `mpi_yield_when_idle` in `ompi_info --param mpi all --level 9`), and it
does not count the cores used by other processes. So on a machine shared with other computations, even with no
more ranks than cores and 1 thread per rank, once the ranks plus the other computations outnumber the cores, every
wait between ranks includes waiting for the OS's turn, and the run slows down until it looks stopped. With
`mpirun --mca mpi_yield_when_idle 1` (or the environment variable `OMPI_MCA_mpi_yield_when_idle=1`), waiting ranks
release their cores at once, so the slowdown shrinks. The results do not change (the 16 configurations of
[test/rockfall](../../../test/rockfall/en/README.md) run on 4 ranks gave states identical byte for byte to the
serial results).

| Run (4-core machine, alongside 2 other 1-thread computations; 1 thread per rank) | Default | `mpi_yield_when_idle 1` |
|---|---|---|
| uni0 on 2 ranks (ranks plus other computations: 4) | 5.9 s | 5.3 s |
| uni0 on 4 ranks (total 6) | 20 % of the run in 300 s | 7.8–9.7 s |

Under the same conditions uni0 took 8.8 s on 1 rank. How MPICH waits was not checked.

## 5. Telling the causes apart from the symptoms

![Steps for telling the causes apart](../../figs/parallel_run_diagnose_en.svg)

**Figure 4:** Steps to check from the top when a run does not advance or is slow. Each step needs only a short
trial run and what the screen, `top` and similar tools show.

How to check each step:

1. **Too many threads?** Compare the product of `main: number of processes` and `main: number of threads` on the
   screen with the number of cores (§1, §2). For a running process, the NLWP column of
   `ps -o pid,nlwp,pcpu -C encflow_mpi` also shows the number of threads. It counts the helper threads that the MPI
   library starts as well, so it is a little larger than the number of OpenMP threads (2 more with Open MPI 4.1).
2. **Something else using the cores?** Run with `OMP_NUM_THREADS=1` and the same number of ranks; if it advances
   much faster, the processes are competing for cores. Check other processes with `top`. If the run is slow even
   with 1 thread and the ranks plus the other computations outnumber the cores, the waits for MPI communication are
   competing for cores; with Open MPI, check whether `--mca mpi_yield_when_idle 1` makes it faster (§4). On a CPU
   with SMT, `nproc` may also count twice as many logical CPUs as there are physical cores.
3. **Squeezed onto one core?** In the default display of Linux `top`, the CPU usage of one process goes up to the
   number of cores it uses × 100 %. If each process stays near 100 % although it has two or more threads, it is
   bound to one core (uni0 with 2 ranks × 4 threads under Open MPI's defaults: 92 % each; with `--bind-to none`
   and 2 ranks × 2 threads: 180 % each). Check the binding with `mpirun --report-bindings` or `taskset -cp <PID>`
   (§3).
4. **Merely advancing slowly?** Setting the display interval `dt_disp` in `&list_sysparam` (default 60 s;
   [Time management](time.md#display-and-output-intervals)) to the time step `dt` or less prints a line every
   step. If the display advances in a short trial run, the computation advances, and its pace gives an estimate of
   the total time.
5. **Computing at all?** If `top` shows CPU usage near 0 %, the process is waiting for something. Check free disk
   space, the response of network file systems and waits in the job scheduler. Depending on the MPI settings, a
   process waiting for communication may also use no CPU, so check step 6 as well.
6. **Communication mismatch?** Take backtraces several times, a few minutes apart, as below.

**Taking backtraces.** Find the process ID of each rank (`pgrep encflow_mpi`), attach gdb to each, and take the
backtraces of all threads.

```bash
gdb -p <PID> -batch -ex "thread apply all bt"
```

Attaching gdb to another process may need administrator rights (`sudo`). Inside a job at a computing centre this
is often impossible; then reproduce a small configuration on your own machine and check there.

**Reading backtraces.**

- The thread whose frames include ENCflow routines (such as `m_main::run_step`) is the computing thread. The
  frames above them show where it is now.
  - Inside `libgomp.so` (names starting with `GOMP_`, or `?? () from .../libgomp.so.1` without debug information):
    an OpenMP parallel region or the wait at its end.
  - Names starting with `MPI_` or `PMPI_`, with `ompi_`, `opal_` or `mca_` in Open MPI, or with `MPIR_` or
    `MPIDI_` in MPICH: MPI communication.
  - The ENCflow routine name and the file line number below them show which part of the computation it is.
- Threads waiting in `poll` or `epoll_wait` (in `libevent`, `libpmix` and so on) are helper threads of the MPI
  library and are always waiting. You can ignore them.
- Take several backtraces a few minutes apart. If the ENCflow routines or line numbers change, the computation
  advances. If every rank waits each time in the same MPI function, called from the same place, as the time
  before, a communication mismatch (deadlock) is suspected. Report it on
  [Issues](https://github.com/ENCflow/ENCflow/issues) with the number of ranks and threads, the MPI implementation
  and version, and the input.

One backtrace may also be one moment of a run that advances slowly. Ranks waiting in different communication
functions do not by themselves prove a deadlock (docs/developer.md §152.5 records a slowly advancing run that a
single backtrace led to be taken for a deadlock).

## 6. Example settings

### On one machine (Open MPI)

Two ranks × two threads on a 4-core machine (Figure 2(a)):

```bash
export OMP_NUM_THREADS=2
mpirun -np 2 --bind-to none ./encflow_mpi param.txt
```

Instead of removing the binding, you may bind each rank to two cores (Open MPI 4.1 syntax). With
`--report-bindings` added, it shows `[B/B/./.]` and `[././B/B]`.

```bash
export OMP_NUM_THREADS=2
mpirun -np 2 --map-by slot:PE=2 --bind-to core ./encflow_mpi param.txt
```

With binding, the threads of a rank do not move to the cores of other ranks. Which is faster depends on the
machine, so compare them with a short run. On a machine shared with other computations, add
`--mca mpi_yield_when_idle 1` as well (§4). For a placement example on machines with several sockets, see
`--map-by l3cache:pe=...` in the [installation guide](../install.md#4-building-the-mpi-hybrid-version).

### On one machine (MPICH)

```bash
export OMP_NUM_THREADS=2
mpiexec -n 2 ./encflow_mpi param.txt                  # not bound (the default)
mpiexec -n 2 -bind-to core:2 ./encflow_mpi param.txt   # each rank bound to two cores
```

MPICH's `mpiexec` does not bind by default, so without `OMP_NUM_THREADS` there are too many threads from two
ranks. For the bug of the apt MPICH package on Ubuntu 24.04, see the
[installation guide](../install.md#4-building-the-mpi-hybrid-version).

### Deriving the thread count from the number of cores

```bash
NP=2
NCPU=$(OMP_NUM_THREADS= OMP_THREAD_LIMIT= nproc)    # logical CPUs this process may use
export OMP_NUM_THREADS=$(( NCPU / NP > 0 ? NCPU / NP : 1 ))
mpirun -np $NP --bind-to none ./encflow_mpi param.txt
```

With more ranks than cores, the ranks compete for cores even with one thread each. Open MPI's `mpirun` does not
start more ranks than cores unless `--oversubscribe` is given (it prints There are not enough slots available in
the system).

### At a computing centre (Slurm example)

```bash
#!/bin/bash
#SBATCH --nodes=2
#SBATCH --ntasks-per-node=4
#SBATCH --cpus-per-task=8
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
srun --cpus-per-task=$SLURM_CPUS_PER_TASK ./encflow_mpi param.txt
```

An example of how to run 4 ranks × 8 threads on each of two 32-core nodes. ENCflow development has not checked
it with Slurm or any other job scheduler. Each computing centre has its own required settings and recommended
style (queue names, time limits, loading modules and so on), so follow the centre's documentation. With any
scheduler the idea is the same: keep the ranks on a node × the cores per rank at or below the cores of the node,
and set `OMP_NUM_THREADS` to the cores per rank.

### Ending a run before the time limit

Jobs on a shared computer have a time limit. A run that is stopped at the limit leaves neither the distributions of the
maxima nor a state from which it can be continued. If the [signal file](io.md#ending-a-run-early) is placed before the limit,
the run ends early and both are kept. In the following example the limit is 24 hours and the signal is placed 23 hours and
30 minutes (84,600 seconds) after the start.

```bash
( sleep 84600; touch result/stop.txt ) &      # place the signal 30 minutes before the limit
timer=$!
srun --cpus-per-task=$SLURM_CPUS_PER_TASK ./encflow_mpi param.txt
status=$?
kill $timer 2>/dev/null                       # no signal if the run ended first
exit $status
```

With `f_state_save = 1` in the settings file, the next job can
[continue the run](restart.md#continuing-a-run-that-was-ended-early). Use the `dir_result` of the settings file in place of
`result`. The 30 minutes are a rough allowance for one step of the computation and for writing the last output and the
state. The script was checked in the shell of one computer with `mpirun` in place of `srun`. It has not been checked under a
job scheduler.

### The test scripts Run_MPI.sh

Before calling mpirun, the test scripts `./Run_MPI.sh N` read the shared settings `test/Scripts/mpi_env.sh`, which
decide the thread count and the core binding as follows. The values are shown in the `mpi_env:` line on the
screen.

- If `OMP_NUM_THREADS` is not set, it becomes the number of usable logical CPUs ÷ N (at least 1), as in "Deriving
  the thread count from the number of cores" above. If it is set, that value is used (the MPI checks in CI set
  it to 1).
- If `MPIRUN_OPTS` has no binding or mapping option (`--bind-to`, `PE=` in `--map-by`, and so on), `--bind-to none`
  is put in front. This is done for Open MPI and MPICH; nothing is added for an MPI that `mpirun --version` does
  not identify as either. Other options in `MPIRUN_OPTS` (such as `--oversubscribe`) are passed on as they are.
  The added `--bind-to none` overrides a binding given through Open MPI's environment variables (such as
  `OMPI_MCA_hwloc_base_binding_policy`) or configuration files, so put a binding of your own in `MPIRUN_OPTS`.

Many test cases have small domains, and those become slower with more threads because of the waits for
synchronization (with 2 ranks on a 4-core machine, the small groundwater cases take 2 to 3 times as long with 2
threads as with 1).

```bash
./Run_MPI.sh 4                        # 4 ranks x 1 thread on a 4-core machine
OMP_NUM_THREADS=1 ./Run_MPI.sh 2      # choose the thread count (1 is faster for small cases)
MPIRUN_OPTS="--map-by slot:PE=2 --bind-to core" ./Run_MPI.sh 2   # Open MPI: bind each rank to two cores
OMPI_MCA_mpi_yield_when_idle=1 ./Run_MPI.sh 4   # on a machine shared with other computations (Open MPI; §4)
```

## 7. Limitations

- Checked on a 4-core, one-socket Linux virtual machine with Open MPI 4.1.6 and the OpenMP of gfortran 13.3
  (libgomp). For MPICH 4.2 only the CPUs that `mpiexec` lets the started processes use (the binding) were checked;
  ENCflow itself was not run with MPICH. How MPICH waits for communication (§4) was not checked either.
- Open MPI 5, Intel MPI, vendors' MPI, the OpenMP of other compilers (Intel, LLVM and so on), machines with
  several sockets (NUMA), the effect of SMT, job schedulers such as Slurm, and multi-node runs were not checked.
  Check the default binding and thread count in their documentation.
- The slowdown factors depend on the size of the domain, the features used and the machine. The values in the
  table of §4 are indicative.
- The fastest combination of ranks and threads depends on the machine and the problem and cannot be settled by
  this page. Compare them with a short run.

## Related documents

- [Parallel execution](parallel.md) — band decomposition of the domain, reproducibility of results, build
  conditions
- [Installation guide](../install.md) — Sec. 4 building the MPI version, Sec. 7 troubleshooting
- [test/README.en.md](../../../test/README.en.md) — running the regression tests
- docs/developer.md §152.5 — record and measurements of the investigation of runs that looked stopped with three
  or more ranks
