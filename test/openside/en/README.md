# test/openside — open sides and the frame of the grid

> English mirror of test/openside/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks the sides through which water can enter and leave (open sides) and the outermost columns and rows of the grid. It runs 19
small configurations whose answer is known: still water whose valid cells are away from the open side, a basin that reaches the open side
only through its mouth, a coast with sea cells, and an inflow into a grid of one row.

**Opening a side that no valid cell reaches has no effect.** When the catchment ends in the middle of the grid, making the eastern side a
free outflow leaves the water at rest and loses none of it, as long as no valid cell lies on that side. In the basin that reaches the side
with its mouth only, water leaves through the mouth alone, and the amount is the same whether the mouth faces east, west, north or south.
At the coast with sea cells and in the grid of one row, the results agree with the answers too and do not depend on the number of ranks.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Checks](#checks)
- [Results](#results)
- [Limitations](#limitations)
- [Run](#run)
- [Related documents](#related-documents)

## Setup

![Setup: still water away from the open side, basin with a mouth, coast with sea cells, grid of one row](figs/setup.svg)

**Figure 1** Setup. (a) `still`: only the western 15 columns are valid, 10 columns away from the open eastern side (orange). (b) `drain`: the
basin reaches the eastern side only through a mouth two cells wide. (c) `sea`: the eastern three columns are sea cells. The initial flow is
oblique to the coast and uniform along it. The broken line is the border between the bands when the test runs on 2 ranks. (d) `line_x`:
water enters the westernmost cell of a grid of one row.

| Item | Away from the side (`still`) | Basin with a mouth (`drain`) | Coast with sea cells (`sea`) | Grid of one row (`line`) |
|---|---|---|---|---|
| Grid (cells of 10 m) | 25 × 8 | 25 × 8 | 20 × 8 | 20 × 1 |
| Initial water | 1 m deep, at rest | 1 m deep, at rest | 1 m deep, 0.5 m/s eastward and 0.3 m/s southward | 0.5 m deep, at rest |
| Roughness | 0.030 | 0.030 | 0.030 | 0.030 |
| Boundaries | one open side, the others walls | one open side (free outflow), the others walls | lateral Neumann in the north and south, wall in the west, sea in the east (level 0 m) | section inflow of 5 m³/s, the others walls |
| Duration, time step | 20 s, 0.2 s | 60 s, 0.2 s | 60 s, 0.2 s | 20 s, 0.1 s |

| Name | Number | What changes |
|---|---:|---|
| `still_w1` to `still_s3` | 12 | The open side (west w, east e, north n, south s) and the type of the boundary (1: free outflow, 2: long-wave radiation, 3: lateral Neumann) |
| `drain_w`, `drain_e`, `drain_n`, `drain_s` | 4 | The side the mouth reaches. The grid is rotated; nothing else changes |
| `sea` | 1 | - |
| `line_x`, `line_y` | 2 | A grid of one row, and a grid of one column |

`sea` uses the rules `f_advection_donor = 3`, `f_advection_bend = 1`, `f_advection_lateral = 1` and `f_dry_head_cap = 3` for the advection
term. With this set, all rows have the same flow to the last digit; the difference from the default set is given under
[Limitations](#limitations). Everything else is the default.

## Theory

**Away from the side.** The boundary condition is placed on the outer faces of the valid cells that touch the side. Without such a cell there
is no face to place it on. The border between valid cells and cells that are not computed is a wall, so a level water surface stays at rest.

**Basin with a mouth.** At a face with free outflow, water of depth $`h`$ leaves at the critical flow. The four configurations differ only by
rotations of the grid by 90°, so the same amount of water is left at the same time.

**Coast with sea cells.** The initial depth, the velocity, the bed and the level of the sea are all constant along the coast (independent of
the row). With lateral Neumann in the north and south, the flow stays the same in every row.

**Grid of one row.** All sides except the inflow are walls, so a discharge $`Q`$ over a time $`t`$ increases the volume of water as follows.

```math
V(t) = V_0 + Q\,t
```

Three faces of the end cell touch the frame of the grid. The section inflow takes its direction from the neighbour on the side that does not
touch the frame, so in a grid of a single cell there is no direction. The right behaviour is then to stop before the run starts and to say why.

## Checks

`Check_openside.py` checks the following four points from the depth and the velocity at the end of the run. `Run.sh` then checks point 5.

1. `still`: in every valid cell, $`\lvert h - 1\ \mathrm{m} \rvert \le 10^{-6}`$ m, and both velocity components are at most $`10^{-6}`$ m/s.
2. `drain`: the water left over the initial water differs by at most $`10^{-6}`$ among the four configurations, and at least 5 % has left
   through the mouth.
3. `sea`: the difference between the rows is 0, for the depth and for both velocity components.
4. `line`: $`\lvert V / (V_0 + Q t) - 1 \rvert \le 10^{-6}`$.
5. A section inflow into a grid of a single cell stops with `list_bound_inflow: segment 1 has no cell with a valid neighbour`.

`Run_MPI.sh` applies the same checks (without `line_x`, which has a single row). It also checks that the output files and the saved states are
identical, byte by byte, to those of one rank and of the serial run.

## Results

![Results: water left in the basin, and velocity at the coast with sea cells](figs/result.svg)

**Figure 2** (a) Water left in the basin after 60 s. It is the same for all four sides. (b) Velocity of `sea` after 60 s. All eight rows are
drawn and fall on one line.

| Configuration | Quantity | Answer | Computed |
|---|---|---|---|
| `still` (12 configurations) | depth, largest velocity component | 1 m, 0 m/s | 1.000000 m, 0 m/s |
| `drain` (4 configurations) | water left over the initial water | the same in all four | 0.9329214 in all four |
| `sea` | difference between the rows (depth, two velocity components) | 0 | 0, 0, 0 |
| `line_x`, `line_y` | water over (initial water + discharge × time) | 1 | 1.0000000, 1.0000000 |

The grid of a single cell stops with the expected message. Parallel runs on 1, 2 and 4 ranks are identical to the serial run byte by byte.

## Limitations

- **The outflow itself is not compared with a theory.** `drain` only checks that the same amount leaves through each side. How the velocity at
  a free outflow is set is described in the [chapter on boundary conditions](../../../docs/en/users_guide/boundary.md).
- **With the default rules of the advection term, the rows of `sea` differ by up to 0.2 mm in depth.** The difference spreads from the corners
  where the sea cells touch the lateral Neumann sides, and does not depend on the number of ranks. In a model with a sea, keep the places
  where you read results away from the northern and southern sides.
- Only a flat bed and small grids are used. How valid cells away from a side are computed in a catchment with real terrain is not examined.

## Run

```bash
cd test/openside
make
./Run.sh          # serial: 19 configurations and the checks (a few seconds on one thread)
./Run_MPI.sh 2    # MPI (up to 4 ranks): the same checks, and byte-wise agreement with one rank and with the serial run
python3 Fig.py    # figures (needs matplotlib and numpy); python3 Fig.py en for the English ones
```

`make_openside.py` writes the input and the settings of the configurations (`data_*/`, `p_*.txt`) from `param_still.txt`, `param_drain.txt`,
`param_sea.txt` and `param_line.txt`. There is no reference.

## Related documents

- [Boundary conditions](../../../docs/en/users_guide/boundary.md): types of the sides, section inflow
- [Terrain](../../../docs/en/users_guide/geoinfo.md): mask of the valid cells, and sea cells
- [test/stageside](../../stageside/en/README.md): a channel in which columns of sea cells or of fixed-stage cells touch a lateral Neumann side
- [test/inflowadv](../../inflowadv/en/README.md): momentum of the section inflow
- [test/scalarflux](../../scalarflux/en/README.md): parallel agreement of a run in which a river with a width leaves through a side
- [developer.md §256](../../../docs/developer/256.md) (in Japanese): the corrections that this test checks, and the reasons
