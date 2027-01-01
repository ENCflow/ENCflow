# test/tidebasin — Tide in a small basin next to sea cells or prescribed-level cells

English mirror of `test/tidebasin/README.md`. [日本語](../README.md)

A small basin lies next to a column of cells whose water level is given (sea cells or prescribed-level cells), and the level is
raised and lowered slowly. The basin is almost uniform along the coast, so water should only move in and out, and no flow along the
coast should arise. This test checks that **no flow along the coast grows however often the level goes up and down, and that the
discharge in and out agrees with the theory**, in four configurations: two ways of giving the level and two types of north and south
sides.

ENCflow solves again only the edges (the lines that connect neighbouring cells) whose discharge changes abruptly, dividing one
time step into four stages (adaptive Runge–Kutta). The level of a cell with a given level does not change when water flows in
or out, so it must not be moved in the intermediate stages either. If it is, the edges that are solved again feel the force of
an extra difference in level, and a flow that differs from row to row grows with every tide. This test finds that error. There
is no reference.

**Contents**

- [Configurations](#configurations)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limitations](#limitations)
- [Running](#running)
- [Related documents](#related-documents)

## Configurations

![Layout: plan of the basin, bed undulation along the coast, given water level](figs/setup.svg)

**Figure 1** (a) Plan of the basin. The west side is a wall, and the column with the given level lies outside the east end. The
orange dashed lines are the north and south sides, whose type is varied. (b) Bed level along the coast, the same in every column.
(c) Given water level.

| Configuration | Column with the given level | North and south sides |
|---|---|---|
| `sea_n` | 3 columns of sea cells (`fn_sw`, `fn_tide`) | lateral Neumann (type 3) |
| `stage_n` | 1 column of prescribed-level cells (`&list_bound_stage`) | lateral Neumann (type 3) |
| `sea_p` | 3 columns of sea cells | periodic (type 4) |
| `stage_p` | 1 column of prescribed-level cells | periodic (type 4) |

| Item | Value |
|---|---|
| Basin | 150 m long and 40 m wide (30 columns × 8 rows of 5 m cells), mean depth 2 m |
| Bed undulation | One sine wave along the coast with an amplitude of 2 cm: the seed of differences between rows |
| Roughness | 0.025 |
| Water level | Cosine from 0 m down to −1 m and back, 2 cycles of 30 minutes |
| Time step | 0.4 s |
| Other settings | All defaults (rules of the advection terms, adaptive Runge–Kutta `f_adaptive_runge = 1`) |

The tidal period of 30 minutes is much shorter than that of real tides (about 12 hours), so that the test runs quickly.

## Theory

**Discharge in and out.** The basin is much shorter than the length of a long wave with this period (about 8 km), so the water
surface moves up and down while staying level. The discharge per unit width $`q`$ (positive to the east) through the section at the
distance $`x`$ from the western wall follows from the water balance alone.

```math
q(x, t) = -\,x\,\frac{d\eta}{dt}
```

$`\eta`$ is the given level. The bed level and the roughness do not matter. The largest value is 0.26 m²/s, in the column next to
the one with the given level (x = 147.5 m).

**Flow along the coast.** With a perfectly uniform bed the flow along the coast is 0. With the undulation of 2 cm the depth and the
friction differ slightly from row to row, which gives a weak flow along the coast. Its size is set by the undulation and the tide,
and it does not go on growing when the tide is repeated.

## Criteria

`Check_tidebasin.py` checks the following four points for every configuration, using the 40 outputs written every 90 seconds.
$`q_{max}`$ is the largest theoretical discharge.

1. **Flow along the coast**: the largest north–south component of the velocity is at most 3 mm/s.
2. **Difference between rows**: in the column next to the given one, the largest minus the smallest discharge of the 8 rows is at
   most $`0.12\,q_{max}`$.
3. **Difference from the theory**: in the second column from the given one, the row mean of the discharge differs from the theory by
   at most $`0.10\,q_{max}`$.
4. **The calculation of interest is used**: the share of edges solved again by the adaptive Runge–Kutta method (`Runge` in
   `Log.txt`) reaches at least 20 %.

`Run_MPI.sh` applies the same criteria and also checks that the output is byte-identical to the serial results (or, where there are
none, to a run with 1 rank).

## Results

![Results: flow along the coast, discharge through the second column from the sea and the theory, difference between rows](figs/result.svg)

**Figure 2** (a) Largest north–south component of the velocity. (b) Row mean of the discharge through the second column from the sea
(symbols) and the theory (line). The four configurations lie on top of each other. (c) Difference in discharge between the rows of
the column next to the given one. The grey bands are the limits.

| Configuration | Largest flow along the coast | Difference between rows | Difference from the theory | Share of edges solved again |
|---|---:|---:|---:|---:|
| `sea_n` | 0.55 mm/s | 3.2 % | 5.6 % | 45 % |
| `stage_n` | 0.64 mm/s | 6.3 % | 5.7 % | 42 % |
| `sea_p` | 0.40 mm/s | 3.2 % | 5.5 % | 50 % |
| `stage_p` | 0.46 mm/s | 5.5 % | 5.7 % | 51 % |

- **The difference from the theory is largest in the first few minutes.** It is the natural oscillation of the basin (period
  $`4L/\sqrt{gh}`$ = 135 seconds) set off when the level starts to move. Friction damps it, and in the second tide the difference is
  at most 2.4 %.
- **The differences do not go on growing with eight tides either.** When the same settings are run for 4 hours, the difference
  between rows stops changing from the fourth tide. It reaches 7.0 % in `stage_n`, where it is largest, and the flow along the coast
  stays below 0.7 mm/s (a trial that is not part of this test).
- **The remaining difference between rows comes from the bed undulation.** It stays the same to within 0.1 percentage points when
  the four-stage recomputation is switched off (`f_adaptive_runge = 0`) and when the time step is 0.2 s or 0.1 s (trials that are
  not part of this test).
- In parallel, runs with 2 and 4 ranks are byte-identical to the serial run.

## Limitations

- **Only a small, uniform basin.** There are no tidal flats (beaches that dry and flood), no terrain that varies along the coast and
  no waves. A beach with a moving tide is checked in [test/stageside](../../stageside/en/README.md).
- **Whether the difference between rows of 3 to 6 % has the right size is not checked.** There is no theoretical value to compare it
  with, so it is only known that it does not depend on the way of computing and does not grow.
- Whether a flow along the coast grows depends on the size of the undulation and on how fast the tide moves. Passing this test does
  not mean that a spurious flow along the coast can never arise on any coast.

## Running

```bash
cd test/tidebasin
make
./Run.sh          # serial: the four configurations and the check (about 20 seconds with 1 thread)
./Run_MPI.sh 2    # MPI (up to 4 ranks): the same check, and byte comparison with the serial results
python3 Fig.py    # figures (needs matplotlib and numpy); python3 Fig.py en for the English version
```

`make_tidebasin.py` writes the input files (`tb_*.txt`).

## Related documents

- [Tide chapter](../../../docs/en/users_guide/tide.md): giving the level of sea cells
- [Boundary conditions chapter](../../../docs/en/users_guide/boundary.md): prescribed-level cells, lateral Neumann and periodic sides
- [ENC grid and time integration](../../../docs/en/users_guide/encgrid.md#6-time-integration-and-the-adaptive-runge-kutta-scheme):
  the adaptive Runge–Kutta method
- [test/stageside](../../stageside/en/README.md): a channel whose column with a given level touches lateral Neumann sides, and a beach
  with a moving tide
- [test/openside](../../openside/en/README.md): uniform flow for a short time at a coast with sea cells
- [developer.md §283](../../../docs/developer/283.md) (Japanese): the correction checked by this test, and the reasons
