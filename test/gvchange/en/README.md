# test/gvchange — Unit test of the void-ratio change procedure m_state_set_gv

> English mirror of test/gvchange/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This is a unit test of the procedure `m_state_set_gv`, which raises the building void ratio gv (the fraction of the cell
area available to water). The procedure is applied directly to a small state of 3 × 3 cells, and the test checks that
volumes are conserved and derived fields are updated. The time loop is not run; the test only calls the procedure in
`libencflow.a`. How building destruction raises the void ratio is described in the chapter
[Building destruction and debris](../../../docs/en/users_guide/bldgdebris.md).

After the void ratio of two cells is raised, the six column quantities × gv agree with their values before the calls
within a relative 1e-14 in all 9 cells, and the effective inertia coefficient lm, the water level e and the effective
plan-area ratio af are updated by their formulas. A call that sets gv to its current value leaves the cell state
bit-for-bit unchanged.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: void ratio of the 3 × 3 cells and a section of cell (2,2)](figs/setup.webp)

**Figure 1** Setup. (a) Initial void ratio gv of the 3 × 3 cells. The gv of the two shaded cells is raised (① to ③
give the order of the calls). (b) Section of cell (2,2). Buildings occupy 1 − gv of the cell area, and water fills the
voids. Raising gv from 0.64 to 0.95 spreads the same volume of water over a larger area, and the depth falls from
1.256 m to 0.846 m. The values in the figure are computed by `Fig.py`, which reads the initial-value formulas and the
calls from `test_setgv.f90`.

| Item | Value |
|---|---|
| State | a `t_state` of 3 × 3 cells built directly by the test program (no grid, band decomposition or time loop) |
| Ground and depth | z = 0.1 i − 0.05 j, h = 1.234 + 0.01 i + 0.001 j (m; i is the column, j the row) |
| Column quantities | hs = 0.0123 i, hrs = 0.5 j, hd = 0.02 + 0.001 i, cq = 12.5 j, hss = 0.3 |
| Void ratio | gv = 0.7 − 0.05 i + 0.02 j (0.57 to 0.71) |
| Initial derived fields | lm = gv + (1 − gv) cm (cm = 2), af = 0.8 gv (a provisional factor 0.8 for channel width and wetting), e = z + h |
| Arrays not allocated | hsk, wd, wj, hbd, wbd, and sdep of the σ cross-section |
| Calls | ① (2,2) with the same gv (no-op) → ② (2,2) to 0.95 → ③ (1,3) to 1.0 |
| Tolerance | relative difference 1e-14 |

## Theory

**Volume-preserving rescaling.** With cell area $`A`$ and void ratio $`g_v`$, water occupies the void area
$`g_v A`$. Column quantities $`X`$ such as the water depth $`h`$ or the volume of driftwood are amounts per unit void
area, and the volume in the cell is $`X g_v A`$ (a single, direction-free void ratio; a simplified version, built from
cell values, of the anisotropic model that gives a porosity to each edge[^sanders08]). So that the volume is kept when
the void ratio changes from $`g_v`$ to $`g_v'`$, all column quantities are rescaled by the same ratio.

```math
X' = r\,X,\qquad r = \frac{g_v}{g_v'}
\quad\Longrightarrow\quad
X'\,g_v'\,A = X\,g_v\,A
```

The factor $`r`$ is applied to every column quantity based on the void area (water depth h, suspended sediment hs and
its size classes hsk, reservoir depth hrs, moving, deposited and jammed driftwood hd, wd and wj, water-quality
substances cq, the saline layer hss, and moving and deposited debris hbd and wbd; only those allocated). Water,
sediment and driftwood all spread over a larger area with the same volume. The water level $`e = z + h`$ falls as
$`h`$ shrinks; this is how building destruction feeds back on the flow. In cells with the σ cross-section, $`h`$ is the
depth as a water level, so the volume (rectangular-equivalent depth) is multiplied by $`r`$ and converted back to a
depth. This rescaling procedure is ENCflow's own (developer.md §63.1, §26.2).

**Derived fields.** The effective plan-area ratio $`a_f`$ (the product of the void ratio, the plan-area ratio of the
channel width and the wetting ratio; $`h\,a_f`$ is the stored water per unit cell area) is multiplied by $`1/r`$ so that
$`h\,a_f`$ does not change, and the effective inertia coefficient $`\lambda_m`$ and the water level $`e`$ are recomputed
from the new values.

```math
a_f' = \frac{a_f}{r},\qquad
\lambda_m' = g_v' + (1 - g_v')\,c_m,\qquad
e' = z + h'
```

$`c_m`$ is the added-mass coefficient of the buildings, the inertia coefficient $`C_M`$ of the Morison
equation[^morison50] minus 1 ([ENC grid](../../../docs/en/users_guide/encgrid.md) §5). The void ratio may only
increase ($`g_v \le g_v' \le 1`$); other values stop the run. The same value does nothing.

| Symbol | Meaning | Unit |
|---|---|---|
| $`g_v`$, $`g_v'`$ | void ratio before and after the change (gv in the code) | — |
| $`r`$ | rescaling ratio $`g_v/g_v'`$ | — |
| $`X`$ | column quantity based on the void area (h, hs, hrs, hd, cq, hss, etc.) | m (cq in g/m²) |
| $`A`$ | cell area | m² |
| $`h`$, $`z`$, $`e`$ | water depth, ground elevation, water level | m |
| $`a_f`$ | effective plan-area ratio (af in the code) | — |
| $`\lambda_m`$ | effective inertia coefficient (lm in the code) | — |
| $`c_m`$ | added-mass coefficient of the buildings (`cm`; 2 in this test) | — |

## Pass criteria

The test program `test_setgv` (`test_setgv.f90`) judges the result. Two values $`a`$ and $`b`$ agree when

```math
\lvert a - b\rvert \le \varepsilon\,\max\left(\lvert a\rvert,\ \lvert b\rvert,\ 10^{-30}\right),
\qquad \varepsilon = 10^{-14}
```

The items, in the order they run:

**(3) No-op.** After call ①, h, gv, lm, af and e of cell (2,2) are bit-for-bit the same as before the call (compared
with Fortran's `/=`).

**(1) Volume conservation.** After calls ② and ③, $`a = X' g_v'`$ and $`b = X g_v`$ (the values before the calls)
satisfy the inequality above in all 9 cells and for the six column quantities $`X \in`$ {h, hs, hrs, hd, cq, hss}. In
cells that are not changed gv is the same, so this checks that their column quantities do not change beyond the
tolerance. In addition, gv(2,2) = 0.95, gv(1,3) = 1.0 and gv(3,1) = 0.7 − 0.15 + 0.02 (a cell not changed) hold exactly.

**(2) Derived fields.** In all 9 cells, lm, e and af satisfy the inequality above against gv + (1 − gv) cm, z + h and
0.8 gv computed from the current gv, z and h.

**(4) Arrays not allocated.** The procedure is called while hsk, wd, wj, hbd, wbd and sdep are not allocated. There is
no line for this item; the check is that the program runs to the end (that the procedure skips these arrays through
its allocated tests).

**Pass or fail.** With no failure, the program prints the last line `== gvchange test: PASS ==` and ends with exit
code 0; with any failure it stops with `error stop 1`. The exit code of `Run.sh` is that of test_setgv (2 if the build
fails).

## Results

![Results: values of the changed cells before and after, and the checked quantities](figs/result.webp)

**Figure 2** (a)(b) Values of the two cells whose gv is raised, before and after. The depth h, the water level e and
the effective inertia coefficient lm fall, af rises, and h·gv (the water volume per unit cell area) does not change.
(c) Checked quantities (relative differences). The grey band is the tolerance. The test program does not print the
differences, so all panels show values that `Fig.py` computes by following the same initial values and the same steps
as `test_setgv.f90` in Python (double precision); they are not the output of the program.

Output of the test program (all four items pass):

```
(3) no-op          : PASS
(1) volume balance : 0 failure(s) so far (0 = PASS)
(2) derived fields : 0 failure(s) so far (0 = PASS)
== gvchange test: PASS ==
```

Values of the two changed cells (computed by `Fig.py`):

| Cell | gv | r | h (m) | h·gv (m) | e (m) | af | lm |
|---|---|---:|---|---:|---|---|---|
| (2,2) | 0.64 → 0.95 | 0.6737 | 1.256 → 0.8461 | 0.8038 | 1.356 → 0.9461 | 0.512 → 0.760 | 1.36 → 1.05 |
| (1,3) | 0.71 → 1.00 | 0.7100 | 1.247 → 0.8854 | 0.8854 | 1.197 → 0.8354 | 0.568 → 0.800 | 1.29 → 1.00 |

- Cell (1,3) is set to gv = 1, the state with no buildings left. lm becomes 1 (no added mass), and af keeps only the
  factor 0.8 for channel width and wetting.
- In the double-precision computation of `Fig.py`, 77 of the 81 comparisons differ by 0, and the remaining 4 (h·gv and
  hd·gv of (2,2), and af of both cells) differ by 1.2 to 1.5e-16, 1/68 of the tolerance. The test program does not print
  its differences, so this margin is a guide (if compiler optimisation changes the order of operations, the rounding
  differences can change too).
- The no-op is checked with a single call on cell (2,2).

## Limitations

- The time loop is not run, so the paths by which a change of the void ratio returns to the flow (the update of af in
  the shallow-water solver, the halo exchange of gv and lm, saving and restarting) are outside this test. The case that
  changes gv within the flow and checks the conservation of storage is the void-ratio feedback (`f_bdgv = 1`)
  configuration of [test/bldgdebris](../../bldgdebris/en/README.md).
- The path for cells with the σ cross-section and the paths that stop the run when gv is lowered or exceeds 1 are not
  exercised.
- For the arrays not allocated (hsk, wd, wj, hbd, wbd), only skipping them is checked. That they are multiplied by
  $`r`$ when allocated is not checked.
- The tolerance 1e-14 assumes double-precision rounding (about 1e-16). In a `PREC = single` build the rounding
  differences are about 1e-7, beyond this tolerance, so the test should not pass (not checked).
- There are only 3 × 3 cells in a single band, with no MPI band decomposition (there is no `Run_MPI.sh`).

## How to run

```
./Run.sh            # make (builds test_setgv) → ./test_setgv. A few seconds or less including the build
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

There is no comparison with a reference. test_setgv judges pass or fail, which shows in the exit code and the last
line. Even when built with `MODE = mpi` in `make.inc`, this test calls no collective and runs without mpirun. When
the public interface of the procedure (`m_state_set_gv(p, s, i, j, gv_new)`) changes, check this test and the
follow-up of utils/ with a top-level `make` (developer.md §10). `Fig.py` reads no result files, so it can draw before
`./Run.sh`.

| File | Contents |
|---|---|
| `test_setgv.f90` | the test program (builds the state, makes the three calls, comparisons of items (1) to (3)) |
| `Makefile` | builds test_setgv, linking `libencflow.a` with the compiler settings of `../../make.inc` |
| `Run.sh` | builds and runs; the exit code is the result |
| `Fig.py` | Figures 1 and 2 (reads the initial-value formulas and the calls from `test_setgv.f90` and follows the same steps in Python) |

## Related documents

- [Building destruction and debris](../../../docs/en/users_guide/bldgdebris.md) — how to use the void-ratio feedback (`f_bdgv`)
- [Building destruction and debris models](../../../docs/en/users_guide/bldgdebris_models.md) §2 — the feedback formula and the rescaling of column quantities
- [ENC grid](../../../docs/en/users_guide/encgrid.md) §3 and §5 — void ratio and effective inertia coefficient
- developer.md §63.1 (void ratio as a state), §63.13 (the current contract of this procedure and the form of this test), §26.2
  (volume conversion in σ cells), §10 (follow-up of utils)
- [test/bldgdebris](../../bldgdebris/en/README.md) (configurations that change the void ratio within the flow), [test/gtif](../../gtif/en/README.md) (a unit test of the same style)

## References

[^sanders08]: Sanders, B. F., Schubert, J. E. and Gallegos, H. A. (2008): Integral formulation of shallow-water equations with anisotropic porosity for urban flood modeling. *J. Hydrol.*, 362, 19–38. doi:10.1016/j.jhydrol.2008.08.009
[^morison50]: Morison, J. R., O'Brien, M. P., Johnson, J. W. and Schaaf, S. A. (1950): The force exerted by surface waves on piles. *Petroleum Transactions, AIME*, 189, 149–154. (The force on piles expressed with an inertia coefficient $`C_M`$ and a drag coefficient.)
