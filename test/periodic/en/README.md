# test/periodic — Periodic boundary (the pair of the north and south sides, f_bc_n = f_bc_s = 4): theory, row shift, conservation, comparison with lateral Neumann sides

> English mirror of test/periodic/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The periodic boundary is a type of side in which whatever leaves through the south side enters through the north side, and the
other way round. The grid data are given with copies of the 3 opposite rows at the north end and at the south end. This test
compares water flowing in the periodic direction with theory, and it checks that a run with the same grid data rotated 7 rows to
the south gives, once rotated back, the same bits (the seam is treated exactly like any other row). It does so for eight
configurations: flow, non-hydrostatic pressure, rain, boundary cells, sediment, the wave field and the sea surface. It also checks
the conservation of the water and sediment volumes, compares a coast with a run that uses lateral Neumann sides, and checks the
restart and the stops for settings that cannot be used. It has no reference. How to use the boundary is described in the
[boundary conditions chapter](../../../docs/en/users_guide/boundary.md#periodic-boundary-f_bc_n--f_bc_s--4).

**Contents**

- [Configuration](#configuration)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limits](#limits)
- [Running](#running)
- [Related documents](#related-documents)

## Configuration

![Setup: grid rows and copies, the arrangement rotated by 7 rows, initial level of the standing wave, section of the uniform coast](figs/setup.svg)

**Figure 1** Setup. (a) The grid rows of the original arrangement (s0). The numbers are those of the computed rows; the hatched rows
are copies. The 3 rows at the north end are copies of the 3 southern rows (14 to 16), and the 3 rows at the south end are copies of
the 3 northern rows (1 to 3). (b) The same rows rotated 7 rows to the south (s7). The original seam (between 16 and 1) moves to the
middle of the grid, and other rows form the new seam. (c) The initial level of wave. The seam is a node of the standing wave.
(d) The cross-shore section of strip (uniform along the shore).

| Configuration | Grid (computed rows), duration | Content | What is checked |
|---|---|---|---|
| chan | 6 columns × 12 rows, 10 m, 600 s | Flat channel, depth 2 m. Starts at 1.5 m/s (southward); only the roughness n = 0.03 acts | Exact solution |
| wave | 4 columns × 40 rows, 10 m, 81 s | Standing wave of length 400 m and amplitude 0.01 m in water 10 m deep, without friction | Linear long-wave solution |
| hump | 32 columns × 16 rows, 2 m, 60 s | A mound of water collapses across the seam in a pond with an uneven bed. The shore is dry at first. Zero-equation diffusion term | Row shift, water volume |
| nh | same | hump with deeper water. Non-hydrostatic (Jacobi, adaptive computation, breaking detection). The margin solved as hydrostatic (5 cells) around a segment inflow and a prescribed level reaches across the seam | Row shift |
| rain | 32 columns × 16 rows, 2 m, 200 s | Water flowing down a slope. Maps of rain, roughness, buildings and trees; a segment inflow, a prescribed level and a source that straddle the seam. Long-wave radiation in the west, free outflow in the east | Row shift |
| sand | 32 columns × 16 rows, 2 m, 60 s | Closed pond of sand. Bed load, suspended load, helical flow, angle of repose | Row shift, water and sediment volumes |
| mix | same | Slope. Bed load of 3 grain-size classes, sediment feed in the inflow segment | Row shift |
| debris | same | Slope of 0.45. A debris flow erodes the bed, and rain makes the slope fail | Row shift |
| coast | 32 columns × 16 rows, 5 m, 300 s | Coast that is not uniform along the shore. Oblique waves at 25° (1 m, 7 s), longshore current, change of the waves by the current, sand transport by the waves, swash-zone transport (bed acceleration 5) | Row shift, restart |
| sea | 32 columns × 16 rows, 5 m, 400 s | The tide in the sea cells rises by 1.6 m and overtops a seawall onto land with trees | Row shift |
| strip | 40 columns × 8 rows, 5 m, 600 s | Coast with a slope of 1/25, uniform along the shore. Longshore current by oblique waves at 30° (1 m, 7 s) | Identical rows, comparison with lateral Neumann sides |

The eight row-shift configurations are run twice: in the original arrangement (`data_<configuration>_s0`) and in the arrangement
rotated 7 rows to the south (`data_<configuration>_s7`). The maps of bed, depth, rain and so on, and the lists of boundary cells, are
all rotated by the same number of rows (`make_periodic.py`). In every configuration the place where water or sediment moves is put
across the seam. strip is also run with the north and south sides of the flow and of the waves changed to lateral Neumann (3 for the
flow, 2 for the waves).

## Theory

**chan**: In a flow that is uniform in the periodic direction, the surface slope and the advection term are zero, so only the bed
friction changes the velocity V.

```math
\frac{dV}{dt} = -\frac{g\,n^2}{h^{4/3}}\,V^2
\quad\Longrightarrow\quad
V(t) = \frac{V_0}{1 + g\,n^2\,V_0\,t/h^{4/3}}
```

The depth h does not change (g = 9.8 m/s², n is the Manning roughness, $`V_0`$ the initial velocity). A test that compares a run with
four lateral Neumann sides with the same solution is in [test/stageside](../../stageside/en/README.md).

**wave**: A long wave whose amplitude a is small compared with the depth h becomes a standing wave whose length is the length L of the
period.

```math
\eta = a\,\sin(ky)\,\cos(\omega t),\qquad k = \frac{2\pi}{L},\qquad \omega = k\sqrt{g h}
```

With L = 400 m and h = 10 m the wave period is 40.4 s. The seam is a node: the level does not move there and the velocity is largest.
The sin(ky) and cos(ky) components of the level are taken as sums over the 40 computed rows and compared. If the seam were treated
differently from the other rows, a cos(ky) component would appear.

**Row shift**: In a periodic computation the equations are the same whichever row is taken as the first. If the input is rotated by
7 rows, the result is rotated by 7 rows. Every cell goes through the same sequence of operations on the same numbers, so the results
should agree in every bit, rounding included. This comparison does not tell whether the equations themselves are right (that is the
job of the other test cases).

**Water and sediment volumes**: With walls in the west and east there is no side to flow through, so the sum of the depths over the
computed rows and the amount of sediment $`(1 - \lambda)\sum z + \sum h_s`$ (λ is the porosity, $`h_s`$ the suspended sediment in the
water column) do not change.

**strip**: On a coast that is uniform along the shore there is no gradient along the shore, so periodic sides and lateral Neumann
sides should give the same solution.

## Criteria

`Check_periodic.py` decides with the following inequalities. If any of them fails, `Run.sh` ends as failed.

| Item | Configuration | Criterion |
|---|---|---|
| 1 | chan | The velocity every 60 s is within 1e-6 (relative) of the exact solution in every cell. The depth changes by no more than 1e-6 m |
| 2 | wave | The sin(ky) component is within 0.01 a of a cos(ωt). The cos(ky) component is within 1e-3 a. The mean level changes by no more than 1e-6 m |
| 3 | The 8 row-shift configurations | All output maps (32 bit) and six maps of the final state, such as depth, bed level and suspended sediment (64 bit), agree in every bit after the rows are rotated back. The copied rows agree in every bit with the opposite rows |
| 4 | same | In the rows on both sides of the seam the north-south velocity is at least 0.2 in hump, 0.3 in nh, sand, mix and debris, and 0.1 m/s in rain, coast and sea. The bed changes by at least 1 mm in sand, mix and coast and 1 cm in debris (a run in which nothing moves does not pass) |
| 5 | hump, sand | The sum of the depths over the computed rows changes by no more than 1e-12 (relative). In sand the amount of sediment changes by no more than 1e-12 of the volume moved |
| 6 | strip | The 8 computed rows agree in every bit. The longshore current is at least 0.3 m/s. The difference from the run with lateral Neumann sides is within 1 % of the peak velocity and within 1 mm in the level |
| 7 | Kinds of settings | Every `fn_*` in `src/` is either one that this test covers or one that is refused together with the periodic boundary |
| 8 | coast | The final state of a run saved at 180 s and restarted agrees byte for byte with that of the straight run |
| 9 | Wrong settings | 13 of them, such as only one periodic side, a periodic west side, grid data without the copies, functions that cannot be used, a cell placed in the copied rows and a mismatch with the sides of the waves, stop with the expected message |

## Results

Values of the serial run.

| Item | Result |
|---|---|
| 1 chan | The velocity is within 3.1e-8 (relative; the size of the 32-bit rounding of the output). The depth does not change |
| 2 wave | The sin(ky) component is within 0.0061 a, the cos(ky) component is 1.3e-16 a, and the mean level changes by 2.4e-7 m |
| 3 Row shift | No map and no row differs in any of the 8 configurations. The copied rows do not differ either |
| 4 Velocity at the seam | hump 0.24, nh 0.64, rain 0.59, sand 0.86, mix 0.99, debris 0.73, coast 0.53, sea 0.18 m/s |
| 4 Bed change at the seam | sand 0.010, mix 0.22, debris 0.61, coast 0.11 m |
| 5 Conservation | The water volume does not change in hump and sand. The amount of sediment changes by 8.9e-15 of the volume moved |
| 6 strip | The 8 rows are identical. The longshore current reaches 0.62 m/s. The difference from lateral Neumann sides is 0.26 % in the velocity and 0.20 mm in the level |

![Flow slowed by friction and standing wave with its node on the seam, compared with theory](figs/result_theory.svg)

**Figure 2** Comparison with theory. (a) Velocity of chan. (b) The sin(ky) component of the level of wave (divided by the initial amplitude).

![Maps of depth and bed change in the original arrangement and in the arrangement rotated by 7 rows](figs/result_shift.webp)

**Figure 3** The two runs of the row shift. Hatching marks the copied rows, and the thick horizontal lines are the seams. (a), (b) Depth
of hump after 10 s. The mound of water collapses across the seam in (a) and in the middle of the grid in (b). (c), (d) Bed change of
coast after 300 s (red: lowered). In both pairs the maps agree in every bit after the rows are rotated back.

![Cross-shore profile of the longshore current, and the difference from the run with lateral Neumann sides row by row](figs/result_strip.svg)

**Figure 4** strip. (a) Longshore current after 600 s. (b) The largest difference in each row between the velocity of the run with
lateral Neumann sides and that of the periodic run. All rows of the periodic run are identical. In the run with lateral Neumann
sides small differences between the rows remain even on a coast that is uniform along the shore, and they are larger in the rows
next to the sides.

## Limits

- Only the two shallow-water configurations (chan, wave) are compared with theory. The others check that the seam is treated like any
  other row, not that the equations of the computation are right.
- The settings that solve the non-hydrostatic pressure with the conjugate gradient method or the BiCGStab method (the default
  `nh_solver = 3`, and 2) are not in this test. They use sums over all cells, so a different order of the rows changes the order of
  the additions, and the results of the row shift differ in the last digits (about 1e-15, relative).
- The effect of the length of the period (the number of computed rows) on results such as the spacing of bars or rip currents is not
  examined.
- Only cells of 2 to 10 m and small grids of 8 to 40 rows are checked.
- The functions and settings that cannot be used are listed in the
  [boundary conditions chapter](../../../docs/en/users_guide/boundary.md#periodic-boundary-f_bc_n--f_bc_s--4).

## Running

```bash
./Run.sh            # serial: runs and checks (about 50 s with 1 thread)
./Run_MPI.sh 2      # MPI: the same checks, and a byte comparison with np = 1 (np up to 4)
python3 Fig.py      # figures (drawn from the results of Run.sh; English figures: python3 Fig.py en)
```

Both use only the Python 3 standard library (the figures need matplotlib and numpy). In an MPI run the ranks at the two ends are
neighbours across the seam. strip has the fewest computed rows, 8, and one rank needs at least 2 rows, so np can be up to 4.

| File | Content |
|---|---|
| `make_periodic.py` | Writes the grid data and the cell lists (`data_<configuration>_s0`, `_s7`). An example of how to add the copied rows |
| `param_<configuration>.txt` | The 11 parameter files. Run.sh makes the files for s7 and for lateral Neumann sides by rewriting them |
| `Check_periodic.py` | The checks |
| `Fig.py` | The figures |

## Related documents

- [Boundary conditions chapter](../../../docs/en/users_guide/boundary.md#periodic-boundary-f_bc_n--f_bc_s--4): usage, how to prepare
  the grid data, functions that cannot be used
- [Hydraulics of structures and boundaries](../../../docs/en/users_guide/hydraulics.md#5-edge-boundaries) §5: idea and implementation
- [Coastal wave field chapter](../../../docs/en/users_guide/wavefield.md#making-the-lateral-sides-periodic-f_bc--4): how to choose the lateral sides of a coast
- [test/wfcurrent](../../wfcurrent/en/README.md) and [test/stageside](../../stageside/en/README.md): tests of lateral Neumann sides
- developer.md §272: record of the design and the checks
