# Parallel Execution

> English mirror of docs/users_guide/parallel.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

ENCflow is designed to run from a laptop to a supercomputer from a
single source. Parallelization comes in two layers.

**Contents**

- [OpenMP (threads within a rank)](#openmp-threads-within-a-rank)
- [MPI (multiple nodes, large-scale computation)](#mpi-multiple-nodes-large-scale-computation)
- [Reproducibility and build conditions](#reproducibility-and-build-conditions)
- [Real-number precision](#real-number-precision)
- [Tests and examples](#tests-and-examples)

## OpenMP (threads within a rank)

Both the normally built `encflow` and the MPI executable `encflow_mpi`
have OpenMP thread parallelism enabled. Without an explicit thread count,
the OpenMP runtime defaults apply; available CPUs also depend on job
allocation and binding. Use the environment variable to specify the count.

```bash
OMP_NUM_THREADS=8 ./encflow param.txt
```

## MPI (multiple nodes, large-scale computation)

Switching one line in `src/make.inc` and building produces
`encflow_mpi` with OpenMP x MPI hybrid parallelism.

```
MODE	= mpi        # make.inc (default is serial)
```

```bash
cd src && make install
mpirun -np 4 ./encflow_mpi param.txt
```

- **The parameter file is exactly the same as for the serial
  version.** Domain decomposition (band decomposition in the j
  direction), communication, and output aggregation are all
  automatic.
- The basic layout is threads within a node and MPI across nodes (the
  assignment of ranks x threads follows the job scheduler and mpirun
  settings). Keep ranks x threads on a node at or below its number of
  cores. For how to choose them, mpirun's default binding, and the
  symptoms of exceeding the cores and how to tell them apart, see
  [Ranks, threads and core binding](parallel_run.md); for
  environment-specific build notes, see the
  [installation guide](../install.md).
- `encflow` and `encflow_mpi` can coexist (both are placed in bin/,
  and each case's Makefile links to both).

![MPI ownership and halos, OpenMP work sharing, and row-sum aggregation](../../figs/parallel_bands_en.svg)

**(a) MPI ownership and halos.** The example splits 10 columns × 12 rows across
three ranks. With the same active-cell count in each row, rank 0 owns rows 1–4,
rank 1 owns 5–8, and rank 2 owns 9–12. Actual band boundaries use the number of
cells inside the domain mask per row of the active window (including the sea
cells of the sea mask) as the weight, retaining at least two rows
per rank. Child nests align band boundaries with row blocks corresponding to
parent cells. The row and rank counts in the figure are not recommendations.

The right view is the cell array on rank 1. Its owned rows `js..je = 5..8` have
two halo rows on each side, giving allocation bounds `jsh..jeh = 3..10`.
Rows 3–4 are copies from rank 0 and rows 9–10 from rank 2; their ownership does
not change. In the opposite direction rank 1 sends rows 5–6 to rank 0 and rows
7–8 to rank 2. Allocation is clipped to `1..ny` at domain edges. Cell halos are
refreshed at the beginning of a time step and before processes need updated
neighbor values. Edge arrays have separate exchange procedures; the figure
shows cell arrays only. `j` increases north to south and `i` west to east
([Coordinates](coordinates.md)).

**(b) OpenMP within a rank.** Threads share the rank's memory and divide loop
iterations, such as rows. One row per thread is illustrative, not permanent
ownership as in the MPI bands. Assignment follows each loop's scheduling.
`OMP_NUM_THREADS` specifies the thread count used by each MPI rank.

**(c) Deterministic sums and output.** Totals such as stored water volume first
form one partial sum `S_j` per owned row. `par_sum_rows` assembles these on
rank 0 in increasing `j` and evaluates `sum(buf)` once, then broadcasts the
total to all ranks. This preserves the same row array when rank counts change,
instead of adding per-rank totals in an arbitrary order. The partial sums and
aggregation buffer use `real64` regardless of `PREC`. Field-file output also
gathers owned rows to rank 0 for writing; halo copies are not included again.
Maximum values and integer counts use separate aggregation procedures.

## Reproducibility and build conditions

ENCflow's parallelization rule is **bitwise identical numerical results when
thread / MPI rank counts change, with the same executable, real precision,
input and computing environment**. Comparing one rank with multiple ranks of
the same `encflow_mpi` is an example. This does not mean that entire screen
logs are identical: execution information such as rank and thread counts
changes. The runs for which this did not hold in earlier versions are listed in
the tables of the chapters (runs with the bottom-slope terms `f_nh_slope = 1` of the
non-hydrostatic correction in §9 of [Non-hydrostatic correction](nonhydrostatic.md), runs
that combine levees with a channel width, a section shape or building collapse in §7 of the
[channel models page](channel_models.md), and runs that combine creep or debris flows with bed
load and the like in §10 of [sediment transport](sediment.md)).

`encflow` and `encflow_mpi` are separate builds. With the default build
(`OPT = strict` in `make.inc`, which uses no optimization that changes
floating-point values), their results also agree when the compiler, real
precision and computing environment are the same (the regression tests compare
the MPI results with the serial reference in every printed digit). In a build
with `OPT = fast` (`-Ofast` with gfortran), fast-math optimization can cause
last-bit (ULP-level) differences between them. Distinguish rank-count
invariance within one `OPT = fast` build from these differences across builds.
See `developer.md` §11, §28.5 and §169 for the rationale and validation history.

The build stamp detects a change of `OPT`, `MODE` or `PREC` and rebuilds
everything, but it does not detect `FFLAGS` given on the command line. Run
`make clean` when changing `FFLAGS` for a comparison. Bitwise agreement is not unconditional
across compilers, precisions or optimization settings. Agreement after a
[restart](restart.md) also requires the supported save / restore conditions.

## Real-number precision

The default is double precision. A single-precision build exists for
memory-constrained environments (`PREC = single` in `make.inc`).
Single precision changes the result values themselves, so do not mix
it with double precision in comparisons. The build system detects
mode and precision switches and prevents inconsistencies.

In single precision, small changes per step are lost or biased by rounding. Examples found by running the
test cases in single precision:

- Groundwater: the groundwater head stops in the last 6 × 10⁻⁴ m of its approach to the steady state
  ([test/lake](../../../test/lake/en/README.md)). A tide propagating underground does not go beyond the
  point where its amplitude falls below about 1 mm ([test/gwtide](../../../test/gwtide/en/README.md)).
- Dams: at the floor level the release differs from the inflow by the order of 10⁻⁴ m³/s, in the mode that
  follows a water-level series the release is off by the order of 10⁻² m³/s, and the total water decreased
  by 0.013 % in 5.5 hours ([test/damops](../../../test/damops/en/README.md)).
- Water quality: the smaller the time step, the larger the error of the mass that builds up in the surface pool.
  After 6 hours at 5 kg/ha/day, the difference from the exact solution was 0.2 % with a time step of 10 s, 0.7 %
  with 1 s and 16 % with 0.1 s (the setup `buildlin` of [test/wqwash](../../../test/wqwash/en/README.md) with other
  time steps).
- Ledgers (structure discharges, water-quality masses) close only to the order of 10⁻⁶ to 10⁻⁴ (relative).

Run calculations that use groundwater, dams or lakes, and calculations that look at balances over long
periods, in double precision. The tolerances of the test-case checks (`Check_*.py`) assume double
precision, and the checks that read save files cannot read single-precision saves.

## Tests and examples

- [test/wave](../../../test/wave/en/README.md): minimal serial and MPI regression case, with `Run.sh` and `Run_MPI.sh N` examples.
- [test/chichibu](../../../test/chichibu/en/README.md): serial and MPI runs using real terrain, a catchment mask and a channel mask.
- [test/tide](../../../test/tide/en/README.md): serial and MPI runs with a sea mask and a tide boundary (np = 1, 2, 4 are bit-identical to the serial run; each rank applies the tide to the sea cells of its own band, with no communication).
- [test/README.en.md](../../../test/README.en.md): common execution and comparison procedures. Consult each case's README and scripts for the quantities compared and tolerances.
