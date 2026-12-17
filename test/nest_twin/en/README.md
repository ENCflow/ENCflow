# test/nest_twin — Alternating two cases in one process is byte-identical to the stand-alone runs

> English mirror of test/nest_twin/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test puts two ENCflow computations (instances) in one process, advances them one step at a time in turn, and checks
that the results are byte-identical to running each case alone with the product executable `encflow`. It does not compare
with an analytical solution. [Nesting](../../../docs/en/users_guide/nest.md) and the multi-grid interface of
[BMI](../../../bmi/README.en.md) switch between grids inside one process. They assume that the computation of one grid
never reads or writes the state of another, and this test checks that assumption directly with two cases without nesting.

A wave in wet water (wave, 8 s, 160 steps) and runoff from rain on a dry basin (chichibu 500 m, 1 hour, 288 steps) are
advanced in turn. The 26 files of wave (40,331,791 bytes) and the 21 files of chichibu (907,549 bytes), Log.txt included,
are all byte-identical.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: the domains of the two cases, and what is run and compared](figs/setup.webp)

**Figure 1** Setup and comparison. (a) wave: a closed tank of 100 m square (walls on all four sides) with still water 1 m
deep and a cosine-shaped mound of radius 15 m and height 1 m at the centre. (b) chichibu: a 500 m grid of the Chichibu
basin; only the 2,870 cells inside the basin mask are computed. The surface is dry at the start and the rain is uniform
over the basin. Blue marks the river cells (123 cells), P the probes and F the discharge lines. (c) What is run. The top
two bars are stand-alone runs of `encflow`; the bottom two are the two instances in one process (the driver `twin`). In one
round `twin` does "select instance 1 → one step → select instance 2 → one step" and skips an instance that has finished
(wave after 160 rounds). At the end the result directories of the same case are compared.

| Item | wave (`param_wave.txt`) | chichibu (`param_chichibu.txt`) |
|---|---|---|
| Origin | Same as `param.txt` of test/wave (only the output directory differs) | The 500 m setting of test/chichibu, shortened to 1 hour |
| Domain, grid | 100 m × 100 m, 385 × 385 cells (Δx = 0.260 m) | 112 × 60 cells (Δx = 500 m); 2,870 cells in the basin |
| Terrain, roughness | Flat (z = 0), n = 0 | Real terrain (`../chichibu/data_chichibu_500m`), n = 0.15, river cells n = 0.02 |
| Boundaries | Walls on all four sides | The basin edge is a wall |
| Initial state | Still water 1 m + mound (`f_user_routine = "wave_hump"`) | Dry surface (h = 0) |
| Forcing | None | Uniform rain 0 → 200 → 0 mm/h (polyline at 0, 30, 60 min; 100 mm in total) |
| Δt, duration | 0.05 s × 160 steps = 8 s | 12.5 s × 288 steps = 1 hour |
| Output | H and E every 1 s, Log.txt every 0.5 s | H and Log.txt every 10 min, 2 probes and 4 lines every 1 min |

Both are dynamic waves on the ENC grid with the default advection `f_advection_scheme = 3`. The thread count is 1 by
default (Run.sh sets `OMP_NUM_THREADS=1`).

## Theory

**What is compared.** Writing the state of instance k as $`S_k`$ and one step as $`\Phi_k`$, the stand-alone run and the
alternating run both compute the same sequence:

```math
S_k^{\,n+1} = \Phi_k\left(S_k^{\,n}\right), \qquad n = 0, 1, \dots, N_k - 1, \qquad N_1 = 160, \quad N_2 = 288
```

In the alternating run the calls to $`\Phi_1`$ and $`\Phi_2`$ are only interleaved; each sequence does the same operations
in the same order on the same values. So if the following three hold, $`S_k^{\,N_k}`$ and every output of the alternating
run are byte-identical to the stand-alone run.

1. Selecting an instance (`m_main_select(k)`) brings back the state of instance k without changing a value (assignments
   and re-pointing only, no arithmetic).
2. One step $`\Phi_k`$ reads and writes only the state of instance k (it reads nothing left behind by another instance).
3. Both runs use the same code (`libencflow.a`) built in the same floating-point environment.

**Where the state lives.** The state of one ENCflow instance is held either as components of types (group A: `t_encflow`
and the types of its components) or as module variables (group B: m_swflow_enc and its submodules, and the domain
decomposition `dcp` of m_parallel). `m_main_select(k)` re-points to the k-th `t_encflow` for group A, and for group B
saves the module variables into a per-instance frame (ctx) and restores them from the k-th frame (developer.md §71). If a
group-B variable were missing from the frame, a step of wave would read a value of chichibu, condition 2 would break, and
the results would change.

**Why these two cases.** wave is wet everywhere; chichibu is a basin whose dry surface is wetted by rain. The grid sizes
(385 × 385 and 112 × 60), the time steps (0.05 s and 12.5 s), the basin mask and river cells, and the presence of rain,
probes and lines all differ, so a value leaking from one case to the other would change the results through array sizes,
times or wet/dry states. The step counts differ too, and in the 128 rounds after wave has finished only chichibu advances.

There is no comparison with an analytical solution. The baseline is the stand-alone `encflow` run of the same build; there
is no reference.

## Pass criteria

Run.sh (`Run_twin.sh serial`) passes when all three of the following hold.

1. `encflow param_wave.txt`, `encflow param_chichibu.txt` and `twin param_wave.txt param_chichibu.txt` all end with exit
   code 0 (otherwise it prints `ERROR` and stops).
2. For each case c (wave and chichibu), `diff -rq single_c result_c` reports nothing. `diff -rq` walks the directories
   recursively and reports files present on one side only and files that differ in even one byte. Writing the byte
   sequence of file f as $`B(f)`$, the criterion is as follows.

**Definition of identity.** With the set of result files of the stand-alone run $`\mathcal{F}_c^{\mathrm{single}}`$ and
that of the alternating run $`\mathcal{F}_c^{\mathrm{twin}}`$,

```math
\mathcal{F}_c^{\mathrm{single}} = \mathcal{F}_c^{\mathrm{twin}}, \qquad
B\left(\mathrm{single}_c / f\right) = B\left(\mathrm{result}_c / f\right) \quad \text{for every } f \in \mathcal{F}_c^{\mathrm{single}}
```

There is no tolerance (ULP = 0). The files compared are Log.txt, H, E, X0000, Z0000, FILENUMBER.csv and the copied
parameter file, plus summary.csv, `fluxes/` and `probes/` for chichibu. On a pass it prints
`nest_twin (serial): verification PASS`.

## Results

![Results: overlaid time series of Log.txt and the byte comparison per group of files](figs/result.webp)

**Figure 2** What was compared. (a) The largest depth h_max of wave (rows of Log.txt every 0.5 s). The line is the
stand-alone run and the open circles the alternating run. (b) The domain-mean storage S of chichibu (every 10 min). (c) The
files of the result directories in groups (E and H gather the fields at different times); the bars show the bytes compared
and the text on the right the bytes that differed. The difference in the 8 columns of Log.txt (progress, S, Runge, ex_flux,
Cn_max, h_max, V_max, Q_max) and the byte difference of all files are 0.

| Case | Files compared | Bytes compared | Differing bytes | Output of Run.sh |
|---|---|---|---|---|
| wave | 26 | 40,331,791 | 0 | `nest_twin wave: IDENTICAL (26 files)` |
| chichibu | 21 (15 at the top + 4 in `fluxes/` + 2 in `probes/`) | 907,549 | 0 | `nest_twin chichibu: IDENTICAL (21 files)` |

- Both cases pass, and Run.sh prints `nest_twin (serial): verification PASS`.
- S of wave stays at 1.02101897412350 m (a closed tank; the volume is kept to all printed digits). h_max falls from
  2.0000 m to 1.2094 m in 8 s. S of chichibu at 60 min is 0.09998070987654 m (99.98 mm of the 100 mm of rain).
- The screen output `Screen_twin.log` shows the 0.5 s rows of wave and the 10 min rows of chichibu interleaved; after wave
  ends at 8 s (160 rounds) only the 40, 50 and 60 min rows of chichibu follow.

## Limitations

- The test checks only that two ways of running the same build give the same results. It does not check accuracy
  (agreement with theory); see [test/wave](../../wave/en/README.md) and [test/chichibu](../../chichibu/en/README.md) for
  that.
- The two cases exercise surface flow, rain and recording. A leak of the state of other modules (groundwater, morphology,
  non-hydrostatic pressure, structures, ...) would not be found here. Whether the group-B variables are in the frame swap is
  checked statically by `test/Scripts/Check_modstate.py --check` (developer.md §71; run by the CI workflow i18n.yml).
- Multiple instances are for the ENC grid only (STG stops at initialization). The test uses two instances and one OpenMP
  thread.
- `twin` links `libencflow.a` through the test-side Makefile with the settings of `make.inc`. Rebuilding only src with
  a command-line setting (for example `make OPT=fast`) can give `twin` and `encflow` different floating-point handling
  (such as the FTZ/DAZ set by the `-ffast-math` of `-Ofast`) and a mismatch in the last digits. In that case change
  `make.inc` and rebuild both (the pitfall in developer.md §72).
- The consistency of nested parents and children (band and replacement) is checked in
  [test/nest_identity](../../nest_identity/en/README.md), and handling several grids from BMI in
  [test/bmi_nest](../../bmi_nest/en/README.md).

## How to run

```
make                # build twin and link encflow (Run.sh also calls make)
./Run.sh            # serial (two stand-alone runs and one alternating run; about 2 minutes or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draw Figures 1 and 2 into figs/ (English: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. The baseline is the stand-alone `encflow` run of the same build, and the
`diff -rq` in Run.sh decides pass or fail. `./Run_MPI.sh N` runs the two stand-alone runs and `twin` all with the same N
ranks and makes the same comparison (it does not compare with the serial results). The test is run neither in the
per-push CI (ci.yml) nor in the nightly CI (nightly.yml).

| File | Contents |
|---|---|
| `twin.f90` | Driver of the alternating run; calls `m_main_instances_alloc`, `m_main_select`, `m_main_update` |
| `Makefile` | Builds `twin` (`twin_mpi` with MPI) from `libencflow.a` and links `../../bin/encflow` |
| `param_wave.txt`, `param_chichibu.txt` | Parameters of the two cases (chichibu reads `../chichibu/data_chichibu_500m`) |
| `Run.sh`, `Run_MPI.sh`, `Run_twin.sh` | Runs and comparison (the body is `Run_twin.sh`) |
| `Fig.py` | Figures 1 and 2 |
| `single_wave/`, `single_chichibu/` | Results of the stand-alone `encflow` runs |
| `result_wave/`, `result_chichibu/` | Results of the alternating `twin` run |
| `Screen_single_*.log`, `Screen_twin.log` | Screen output |

## Related documents

- [Nesting](../../../docs/en/users_guide/nest.md) — holding parent and child grids in one process
- [BMI](../../../bmi/README.en.md) — the multi-grid interface (variables and grids of a nested system)
- developer.md §71 (multiple instances: groups A and B, the frame swap, and this acceptance test) and §72 (the pitfall of
  building the driver and the library with different flags)
- [test/nest_identity](../../nest_identity/en/README.md), [test/bmi_nest](../../bmi_nest/en/README.md),
  [test/wave](../../wave/en/README.md), [test/chichibu](../../chichibu/en/README.md)
