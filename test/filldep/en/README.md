# test/filldep — Depression filling (f_fill_depres): the spill level and the outlets

> English mirror of test/filldep/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks depression filling, which fills depressions with water before the computation starts (`f_fill_depres`
in `&list_initial`;
[Depression filling and initial channel depth](../../../docs/en/users_guide/initial.md#depression-filling-and-initial-channel-depth)).
The filling sets the water level of each target cell to its spill level. The spill level is the highest ground on a path
that follows 8-neighbours to an outlet, made as low as possible by the choice of path. An outlet is a target cell next to a
cell outside the grid, a cell outside the computational area (0 in the domain mask) or a sea cell. The case runs three
idealized terrains (a slope with a pond that has a notch and with depressions touching the edges, a long channel 6900
cells from its outlet, and a river without sea) and four runs derived from them, and compares the depth and the ground at
the start with the levels of the same rule found by a different method.

The depths of the 551 cells of basin and the 540 cells of river agree with the values of the other method with a
difference of 0. Pond A fills up to the notch level 3.9 m and its island stays dry, no water stays in bowl B, which touches
the outside of the computational area, and bowl C, which touches the west grid edge, keeps water up to the ground of the
edge column. The hole of channel (6900 cells upstream of the outlet) fills up to the downstream neighbour (depth 0.99 m),
and the depths on the transposed grid of river are bit-identical to the transpose of river. Modes 2 and 3, which fill only
the channel, fill only the pit in the river, and a river that reaches no outlet stops the run at the start. There is no
reference; pass or fail is decided by the checks of `Check_filldep.py`.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Set-up: plan of the ground of basin, profile of the channel of channel, plan of the ground of river](figs/setup.webp)

**Figure 1** Set-up. (a) Ground of basin. A slope of 30 × 20 cells falling east at 1/100; the two east columns (light blue)
are sea. Pond A is a 5 × 5 depression (slope − 1 m) inside a ring wall (slope + 3 m); the west wall has a 1-cell notch
(▼, 3.9 m), and inside the depression are a deep hole (○, slope − 3 m) and an island higher than the water level (△,
4.5 m). Bowl B (2 m deep, 5 × 5) touches the outside of the computational area (hatched; 3 × 3 cells with 0 in the domain
mask) on its east side, and bowl C (2 m deep, 3 × 4) touches the west grid edge. (b) Profile of the channel of channel near
the hole. 3 × 7000 cells; a 1-cell-wide channel between walls (100 m) falls south at 1/1000, and the south row is sea. Row
100 from the north has a hole 1 m deep. (c) Ground of river. 60 × 9 cells, with neither sea nor outside cells. The river on
row 5 (dashed; channel mask) falls east at 1/100 and leaves through the east grid edge, and both banks are 2 m higher than
the river. Column 30 of the river has a pit 1 m deep (○), and columns 20–22 of row 3 on the north bank have a hollow 1.5 m
deep (dashed box).

| Item | Value |
|---|---|
| Configurations | basin (`param_basin.txt`), channel (`param_channel.txt`), river (`param_river.txt`). All three use `f_fill_depres = 1` (all valid cells except sea are targets) and an initial depth of 0 (`f_htype = 0`, `h0 = 0`) |
| Derived settings | `wrk_param_river_s.txt` (river on the transposed 9 × 60 grid; the river falls south along column 5 and leaves through the south edge), `wrk_param_river2.txt` and `wrk_param_river3.txt` (`f_fill_depres = 2` and `3`; only channel cells are targets, and 3 turns the filled water into ground; initial depth `h0 = 0.05` m), `wrk_param_noout.txt` (`f_fill_depres = 2` with the channel mask on columns 5–55 only; the river touches no outlet). make_input.py writes them by string replacement in `param_river.txt` |
| Grid | Δx = Δy = 10 m, ENC grid |
| Input | Text rasters of the ground, the domain mask, the sea mask and the channel mask (`data_filldep/`; ground with 4 decimals). make_input.py writes them |
| Time | dt = 0.5 s, 10 min (to see that no flow starts after the filling) |
| Output | Maps of the depth H and the ground Z at the start and of the depth H after 10 min (bil, float32). The screen shows the number of filled cells and the maximum depth, or the message when the run stops |

## Theory

**Spill level.** Let P be a path from a target cell c to an outlet o that follows target cells through 8-neighbours. The
water level L is the highest ground on the path, made as low as possible over all paths.

```math
L(c) = \min_{P:\ c \to o} \ \max_{q \in P} z_q ,
\qquad
h(c) = L(c) - z_c
```

Since c itself is on the path, L ≥ z. An outlet cell has L = z (depth 0), and so does a cell with a path on which the ground
keeps falling to an outlet. Water stays only on cells where every path climbs somewhere, and the water surface is level at
the spill level. On the target cells, h replaces the initial depth given by `f_htype`. Cells that are not targets (the sea in
mode 1, cells off the channel in modes 2 and 3) keep the initial depth.

**Outlets.** An outlet is a target cell that has a cell outside the grid, a cell outside the computational area or a sea
cell among its 8 neighbours. The grid edge and the outside of the computational area are treated as places where water
leaves to lower land beyond. The level of an outlet is its own ground, so a depression touching an edge fills only up to the
ground of the cell where it touches.

**Expected values.** On these terrains the levels can be found by hand (slope $`z_p(i) = 1 + 0.1\,(29 - i)`$ m).

| Place | Spill point | Expected depth |
|---|---|---|
| Pond A (basin) | The notch in the west wall, 3.9 m (the other walls are 5.8 m or higher) | 3.9 − z: 1.6–2.0 m in the depression, 3.8 m in the deep hole, 0 on the island (4.5 m) |
| Bowl B (basin) | The cells on its east side, which touch the outside, are outlets; the floor falls east | 0 everywhere |
| Bowl C (basin) | The west edge column (column 1, 1.8 m) is an outlet | z(1, j) − z: 0.1 m in column 2, 0.2 m in column 3 |
| Hole of channel (row 100, 69.0 m) | The downstream neighbour (row 101, 69.99 m), from which the ground keeps falling to the sea | 0.99 m; 0 on the other cells |
| Pit of river (column 30, 3.0 m) | The downstream neighbour (column 31, 3.9 m), from which the ground keeps falling to the east edge | 0.9 m |
| Hollow of river (columns 20–22 of row 3) | The lowest cell of its rim (column 23, 6.7 m) | 1.2, 1.3, 1.4 m |

In river2 and river3 only channel cells are targets, so the level of the pit is 3.9 m as in river, and the north-bank hollow
is not a target. river3 turns the filled water into ground (z ← z + h, h ← 0), so the ground of the pit becomes 3.9 m and
the depth of all channel cells is 0. The river of noout runs over columns 5–55; neither end reaches the grid edge, and there
is neither sea nor outside, so no channel cell can be an outlet.

**The other method.** `Check_filldep.py` finds the levels of the same rule by a method different from the model's. It sets
the level of the outlets to their ground and, with a first-in-first-out queue, keeps lowering the level of each neighbour to
max(z, the level of the current cell) until nothing changes (a method in which a cell can be updated many times). The model
uses priority-flood filling (Barnes et al., 2014[^blm14]), which settles the cells once each, in order of level from the
outlets. Both reach the unique value of L above, so their results should agree.

## Pass criteria

`Check_filldep.py` compares the maps at the start (`H0000.bil`, `Z0000.bil`; float32) with expected values found from the
input text rasters. The expected values are computed in double precision and rounded to float32; the tolerance
$`\varepsilon = 2\times10^{-5}`$ m covers the rounding of the float32 output and of the single-precision build (PREC=single).
The depth of cells with L = z is 0 whatever the rounding, so it is compared exactly with 0.

**1. All cells of basin.** On all 551 target cells,

```math
\lvert h - (L - z) \rvert \le \varepsilon
```

where L is the level of the other method. Cells with L = z have h = 0 (exactly), and no cell is unreached.

**2. The depressions built into basin.** On the 25 cells of the depression of pond A, h = 0 on the island and
$`\lvert h - (3.9 - z) \rvert \le \varepsilon`$ on the others. The maximum depth on the 25 cells of bowl B is 0. On the 12
cells of bowl C, $`\lvert h - (z(1, j) - z) \rvert \le \varepsilon`$.

**3. channel.** At the hole, $`\lvert h - (z(2, 101) - z(2, 100)) \rvert \le \varepsilon`$; the maximum depth on the other
20999 cells (including the walls and the sea row) is 0.

**4. river.** At the pit, $`\lvert h - (z(31, 5) - z(30, 5)) \rvert \le \varepsilon`$; on the 3 cells of the north-bank
hollow, $`\lvert h - (z(23, 3) - z) \rvert \le \varepsilon`$; on all 540 cells, the same comparison as criterion 1.

**5. river_s.** The depths on the transposed grid are bit-identical to the transpose of the depths of river (independence of
the scan direction and of the edge through which the river leaves).

**6. river2.** The depths of the channel cells are bit-identical to river, and the depths of the other cells equal the
initial depth h0 = 0.05 m (as float32) exactly (the north-bank hollow is not filled either).

**7. river3.** The depth is 0 on all channel cells and equals h0 exactly on the other cells. The ground at the pit satisfies
$`\lvert z - z(31, 5) \rvert \le \varepsilon`$ (raised to the downstream neighbour), and the ground of the other cells equals
the input exactly.

**8. noout.** The run stops with a nonzero exit status, and the screen gives the number of channel cells that cannot reach
an outlet (51) and the first such cell (5, 5).

**9. At rest.** For basin, channel and river, the depth after 10 min (`H0001.bil`) is byte-identical to the start. This
confirms that the filled water surface is a state of rest of the flow model.

## Results

![Plan of the initial depth of basin and three sections](figs/basin.webp)

**Figure 2** Initial depth of basin. (a) Plan (the numbers are the depths of the cells in m; hatched: outside the
computational area; dotted lines: the rows of sections (b)–(d)). Pond A has a level water surface at the notch level 3.9 m,
and the island cell is dry. Bowl B drains to the outside and keeps no water, and bowl C keeps water (0.1 and 0.2 m) up to
the ground of the west edge column, 1.8 m. (b) Row 6 (through the notch and the deep hole). (c) Row 14 (bowl B and the
outside). (d) Row 16 (bowl C).

![Sections of river and channel](figs/river.svg)

**Figure 3** (a) Profile of the river of river (row 5). The pit fills up to the downstream neighbour, 3.9 m (depth 0.9 m in
1 and 2), and 3 raises the ground to the same height (orange dashes). (b) The north-bank hollow of river (row 3). It fills up
to the east rim cell, 6.7 m (1; modes 2 and 3, which target only the channel, do not fill it). (c) Near the hole of channel.
Only the hole fills, up to the downstream neighbour (depth 0.99 m).

The checks of `./Run.sh` pass all 9 criteria.

| Criterion | Result |
|---|---|
| 1 | On the 551 cells of basin: max difference 0 m, nonzero cells where L = z: 0, unreached cells: 0 |
| 2 | Pond A: max difference 0 m (deep hole 3.8 m, island 0); bowl B: max depth 0; bowl C: max difference 0 m (depths 0, 0.1, 0.2 m) |
| 3 | Depth of the hole 0.9900 m; max depth on the other cells 0 |
| 4 | Pit 0.9000 m, hollow 1.2, 1.3, 1.4 m (max difference 0); max difference on all 540 cells 0 m |
| 5 | The depths of river_s are bit-identical to the transpose of river |
| 6 | Channel cells: difference from river 0; other cells: difference from h0 0 |
| 7 | Depth of the channel cells 0; other cells: difference from h0 0; ground of the pit 3.9000 m; other ground: difference from the input 0 |
| 8 | Stops with exit status 1, giving 51 cells and (5, 5) |
| 9 | The depths of basin, channel and river after 10 min are byte-identical to the start |

The screen shows "filled 32 cell(s), max depth 3.80000 m" for basin (24 cells of pond A and 8 cells of bowl C), "filled 1
cell(s), max depth .99000 m" for channel, and "filled 4 cell(s), max depth 1.40000 m" for river and river_s (the pit and the
3 cells of the hollow). The differences are 0 because the model and the checks subtract the same text values in double
precision and round to the same float32.

## Limitations

- **A check of the rule**: The other method finds the levels with the same rule (paths through 8-neighbours; the grid edge,
  the outside of the computational area and the sea as outlets). The case confirms that the model computes the levels of
  this rule correctly; it does not test whether the rule represents the drainage of real terrain. A ridge whose cells are
  offset by one cell along a diagonal passes water diagonally, and the land beyond the grid edge and the outside of the
  computational area is taken as lower land whatever the real terrain
  ([What it cannot do, and the limits of accuracy](../../../docs/en/users_guide/initial.md#what-it-cannot-do-and-the-limits-of-accuracy)).
- **Depressions touching an edge**: A depression touching the grid edge or the outside, like bowl C, fills only up to the
  ground of the cell where it touches. Whether water leaves through the edge during the computation is decided by the
  boundary conditions, separately from the outlet rule of the filling (this case looks only at a state without flow).
- **Turning water into ground (3)**: The filled reach becomes level ground at the spill level, without a slope. The flow over
  a level reach is driven by differences of depth.
- **What is not checked**: The terrains are three idealized ones, and the results on real terrain are not compared with the
  filling of other tools. At initialization every rank does the same computation over the whole window (not split into
  strips), so the time and memory depend on the size of the whole grid. The largest grid of this case is the 21000 cells of
  channel; the time on large grids is not measured.

## How to run

```
make
./Run.sh            # serial (about 9 s for the seven runs)
./Run_MPI.sh 2      # MPI (N ranks, default 2; N ≤ 4 because river has 9 rows)
python3 Fig.py      # draws Figures 1–3 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

There is no reference; pass or fail is decided by the checks of `Check_filldep.py` (the exit code of Run.sh and
Run_MPI.sh). Unless N is 1, `Run_MPI.sh` also runs all configurations on 1 rank and compares the results byte by byte, and
also compares them byte by byte with the serial results that `Run.sh` left (`*_serial/`). Every rank does the same
filling, so the results do not depend on the number of ranks. CI runs the serial and MPI (np = 2) versions on every push.
`Check_filldep.py` and `make_input.py` run on the CI runners, so they are written with the standard library only.

| File | Contents |
|---|---|
| `make_input.py` | Writes the text rasters of the ground and the masks (`data_filldep/`) and the derived settings (`wrk_param_*.txt`). Called at the start of Run.sh and Run_MPI.sh |
| `param_basin.txt`, `param_channel.txt`, `param_river.txt` | The configurations of the three terrains (`f_fill_depres = 1`) |
| `Run.sh`, `Run_MPI.sh` | Input generation, the seven runs (noout is meant to stop), checks, and for MPI the byte comparisons with 1 rank and with the serial results |
| `Check_filldep.py` | Criteria 1–9; also computes the levels by the other method |
| `Fig.py` | Figures 1–3 (drawn with the same reading as the checks) |
| `result_basin/` etc. | Results of the six runs (H and Z at the start, H after 10 min, Log.txt). For noout, `Screen_noout.log` and `wrk_noout_rc.txt` (the exit status) |
| `*_serial/` | Copies of the serial results that Run.sh leaves (for the comparison in Run_MPI.sh) |

## Related documents

- [Depression filling and initial channel depth](../../../docs/en/users_guide/initial.md#depression-filling-and-initial-channel-depth) —
  modes 1, 2 and 3 of `f_fill_depres`, the rule for the spill level and the outlets, the order of processing, and
  [What it cannot do, and the limits of accuracy](../../../docs/en/users_guide/initial.md#what-it-cannot-do-and-the-limits-of-accuracy)
- [Sea mask and channel mask](../../../docs/en/users_guide/geoinfo.md#sea-mask-and-channel-mask) — `fn_sw`, `fn_rw`
- developer.md §199 (rewrite of the depression filling; this case)

## References

[^blm14]: Barnes, R., Lehman, C. and Mulla, D. (2014): Priority-flood: An optimal depression-filling and watershed-labeling algorithm for digital elevation models. *Computers & Geosciences*, 62, 117–127. https://doi.org/10.1016/j.cageo.2013.04.024 (checked against the abstract)
