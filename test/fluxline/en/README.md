# test/fluxline — Angle sweep of flux transects: the discharge across transects in a uniform flow compared with theory

> English mirror of test/fluxline/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check tests whether the flux transects of recording (`fn_record`) read the right discharge at various angles to
the flow. A steady uniform flow runs along a long straight east–west channel, and the same flow is measured with
transects at angles from 0 to 85° in two ways, by cell indices (`flxytype = 0`) and by real coordinates
(`flxytype = 1`), and compared with the theoretical discharge of a uniform flow. How to specify transects and where to
put their ends is in the chapter [Recording](../../../docs/en/users_guide/record.md).

With real coordinates, the wall-to-wall transects match the inflow $`Q_{\mathrm{in}}`$ = 9.8604 m³/s to the 4 digits of
the CSV at every angle, and the interior segments match the theoretical values within a ratio of 1 ± 1.1e-4. With cell
indices, the transects that step along rows (φ < 45°) match $`Q_{\mathrm{in}}`$ from wall to wall, while the transects
that step along columns (φ ≥ 45°) read one wall row (4.8 %) less from wall to wall. Transects stepping along rows with
their ends in the flow read about 0.586 rows less. Both come from the conventions for the ends of a transect, and
neither matters when the ends are on dry cells.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the channel and transects, the staircase and counted edges of a cell-index transect, a real-coordinate segment](figs/setup.webp)

**Figure 1** Setup. (a) Plan (y stretched). The top shows the 25 cell-index transects, the bottom the 23 real-coordinate
transects. Every transect has its south end at x = 99.5 m, and the angle φ varies. (b) An interior cell-index transect
stepping along rows (#13). The edges that go from side A in the west to side B in the east across the east face of the
tread cells are counted. The diagonal edges through the corners at the two ends (2 at each end; the midpoints of the 2
coincide at the corner) are not counted. (c) The north end of a wall-to-wall cell-index transect stepping along columns
(#6). The face is the south side of the tread cells, and the flow of the row along the north wall leaves eastward
without crossing the face. (d) An interior real-coordinate segment (#13). The segment is split at cell boundaries and
the pieces are summed.

| Item | Value |
|---|---|
| Channel | 500 m × 21 m (500 × 21 cells, Δx = Δy = 1 m). The north and south edges are walls of the domain |
| Terrain | slope S = 0.002 (higher in the west), roughness n = 0.03 |
| Inflow | constant $`Q_{\mathrm{in}}`$ = 9.860442 m³/s over the full width of the west edge (21 cells) |
| Downstream end | free outflow at the east edge |
| Initial state | depth 0.5 m (Manning's normal depth), water at rest |
| Computation | Δt = 0.2 s, 2400 s. Transect CSVs every 300 s; maps of depth and speed (bil, float32) at the end |
| Transects | south end aligned at column 100 (x = 99.5 m); the angle φ (tilt from the north–south direction normal to the flow) varies from 0 to 85° |

There are 2 configurations, which measure the same flow with transects specified in different ways.

| Configuration | Specification | Wall to wall | Interior | Parallel | Items judged |
|---|---|---|---|---|---|
| `param_stair.txt` | cell indices (`record_stair.txt`) | 11: row 21 → 1, end columns 100–329 | 13: 11 from row 16 → 6 (end columns 100–214), and the normal ones row 14 → 8 and row 18 → 4 | 51 cells of row 11 | 1–4, 6, 7 |
| `param_xy.txt` | real coordinates (`record_xy.txt`) | 11: y = 0 → 21 m, φ = 0, 10, 20, 30, 40, 45, 50, 60, 70, 80, 85° | 11: y = 5.3 → 15.8 m, same angles | 50 m at y = 10.3 m | 1, 5–7 |

The south end of the wall-to-wall real-coordinate transects is at y = 1e-6 m (exactly 0 would resolve to a row
outside the domain).

## Theory

**Inflow.** The inflow is Manning's normal-flow unit discharge times the width of the channel[^chow59].

```math
q_n = \frac{1}{n_m}\,h_n^{5/3}\,S^{1/2} = 0.469545\ \mathrm{m^2/s},
\qquad
Q_{\mathrm{in}} = q_n\,W = 9.860442\ \mathrm{m^3/s}
\quad (h_n = 0.5\ \mathrm{m},\ W = 21\ \mathrm{m})
```

**Discharge of a uniform flow.** When the flux vector $`\mathbf{F} = (q_x, q_y)`$ is uniform, the discharge crossing a
segment from the start R to the end L towards its right depends only on the end coordinates.

```math
Q = \int_R^L \mathbf{F}\cdot\hat{\mathbf{n}}\,\mathrm{d}s = q_x\,(y_L - y_R) - q_y\,(x_L - x_R)
```

For an eastward flow ($`q_x = q`$, $`q_y = 0`$), $`Q = q\,(y_L - y_R)`$, independent of the angle and the length. A
wall-to-wall transect gives $`Q = q\,W = Q_{\mathrm{in}}`$, an interior segment from y = 5.3 to 15.8 m gives $`10.5\,q`$,
and a segment parallel to the flow gives 0.

**Real coordinates.** The segment is split at cell boundaries, and each piece $`(\Delta x_c, \Delta y_c)`$ inside cell
$`c`$ is multiplied by the flux vector of that cell and summed (developer.md §36.2). For a uniform flux vector,
$`\sum_c \Delta y_c = y_L - y_R`$, so the sum equals the formula above exactly.

```math
Q_{\mathrm{xy}} = \sum_c \left( q_{x,c}\,\Delta y_c - q_{y,c}\,\Delta x_c \right)
```

**Staircase of a cell-index transect.** The straight line between the centres of the two end cells is followed one cell
at a time along the long axis (y when the row difference is larger, x when the column difference is larger, x when they
are equal), and the short-axis index is rounded to the cell nearest the centre line, giving a row of tread cells. The
measured face is the short-positive side of the treads (the east side when stepping along rows, the south side when
stepping along columns). With the treads and their short-negative side as side A and the short-positive side as side B,
the discharges of the 8-direction edges joining sides A and B are summed with sign. Cells outside the long range have no
side, and edges to them are not counted (developer.md §24, §24.2). This way of counting is ENCflow's own convention
([Recording](../../../docs/en/users_guide/record.md)).

**Edge discharges in a uniform flow.** The ENC grid divides each side shared with a neighbour into a middle part
$`(1-p_d)`$ for the axis edge and $`p_d/2`$ at each end for the diagonal edges[^tada26]. In a uniform eastward flow, the
discharge $`q\Delta`$ leaving a cell for the next column splits as follows (with the default $`p_d = d`$).

```math
Q_{\mathrm{axis}} = (1 - d)\,q\,\Delta,
\qquad
Q_{\mathrm{diag}} = \frac{d}{2}\,q\,\Delta,
\qquad
d = \frac{2}{2 + \sqrt{2}} = 0.5858
```

**Transects stepping along rows.** The face of n treads is crossed by n axis edges and by $`2(n-1)`$ diagonal edges
through the corners between rows. The diagonal edges to the rows beyond the two ends (2 at each end) are not counted
(Figure 1 (b)).

```math
Q_{\mathrm{stair}} = n\,(1-d)\,q\,\Delta + 2\,(n-1)\,\frac{d}{2}\,q\,\Delta = (n - d)\,q\,\Delta
```

At a step only the counted diagonal edges swap and their number does not change, so the result does not depend on the
angle. The end deficit $`\delta = n - Q/(q\Delta)`$ should equal $`d`$. From wall to wall the face divides the channel
completely into west and east, so in steady state conservation makes it equal $`Q_{\mathrm{in}}`$.

**Transects stepping along columns.** On the south face of the treads, the diagonal edges towards the south-east
(positive) and towards the north-east (negative) cancel, and only the steps carry the eastward flow. Each step carries
one row, so the transect reads only the row difference $`\lvert\Delta j\rvert`$ between the end centres.

```math
Q_{\mathrm{stair}} = q\,\lvert\Delta j\rvert\,\Delta
```

From wall to wall $`\lvert\Delta j\rvert = 20`$, one row of the 21-row channel is missing, and
$`Q_{\mathrm{stair}} = Q_{\mathrm{in}} - q_{\mathrm{end}}\Delta`$. This corresponds to not counting the discharge that
leaves the north-end tread cell (the row along the wall) beyond the long range (Figure 1 (c)).

Equivalently, under the convention that extends the staircase by half a cell at both ends only along the long axis
(developer.md §24 (2b)), the half cells at the two short-axis ends (half of each wall row) are not part of the face.
These end conventions are kept as they are (developer.md §24.3), and the chapter
[Recording](../../../docs/en/users_guide/record.md) advises putting the ends on dry cells.

**Uniformity of the flow.** The flow in the channel is not uniform everywhere. Near the inlet, less inflow enters the
wall rows and more the middle rows (h|V| in column 1 is 0.092 m²/s in the wall rows and 0.501 m²/s in the middle row),
and near the downstream end the depth falls towards the free outflow (0.490 m in column 400 and 0.429 m in column 500 in
the middle row). In columns 100–340, where the transects lie, the final h|V| is within −0.46 to +0.08 % of Manning's
$`q_n`$; the wall rows are slightly lower and approach $`q_n`$ downstream. The judgement therefore uses the unit
discharges $`\bar q`$ and $`q_{\mathrm{end}}`$ taken from the final h|V| of the cells the transect passes, not the
theoretical $`q_n`$.

| Symbol | Meaning | Unit |
|---|---|---|
| $`Q`$ | discharge of a transect (last line of the CSV, t = 2400 s) | m³/s |
| $`Q_{\mathrm{in}}`$ | inflow (9.860442) | m³/s |
| $`q_n`$ | Manning's normal-flow unit discharge (0.469545) | m²/s |
| $`h_n`$ | Manning's normal depth (0.5) | m |
| $`n_m`$ | Manning's roughness coefficient (0.03) | s/m^(1/3) |
| $`S`$ | bed slope (0.002) | — |
| $`W`$ | channel width (21) | m |
| $`\bar q`$ | mean unit discharge (depth × speed) of the cells the transect passes | m²/s |
| $`q_{\mathrm{end}}`$ | depth × speed of the north-end tread cell (row 1) of a wall-to-wall transect stepping along columns | m²/s |
| $`n`$ | number of treads of a transect stepping along rows | — |
| $`\Delta j`$ | row difference between the two end cells | — |
| $`d`$ | share given to the diagonal edges (default of `p_diagratio`, 0.5858) | — |
| $`\Delta`$ | cell side length (1) | m |
| φ | angle of a transect (tilt from the north–south direction normal to the flow) | ° |

## Pass criteria

For each configuration, `Check_fluxline.py` reads the discharge $`Q`$ in the last line of the transect CSVs
(t = 2400 s) and the final maps of depth and speed (H9998.bil, V9998.bil). $`\bar q`$ is the mean h|V| of the tread
cells for cell indices, and the mean h|V| of the cells containing 400 equally spaced points on the segment for real
coordinates (the flow is eastward, so |V| is taken as the eastward component). A transect whose end rows are 1 and 21
(a segment 21 m long from south to north for real coordinates) counts as wall to wall, and a transect whose row
difference is larger than its column difference counts as stepping along rows. If any item fails, `Run.sh` ends with
exit code 1.

**1. Wall-to-wall transects read the inflow** (5 cell-index transects stepping along rows, 11 real-coordinate ones).

```math
\left\lvert Q - Q_{\mathrm{in}} \right\rvert \le 5\times10^{-4}\ \mathrm{m^3/s}
```

**2. Wall-to-wall transects stepping along columns read one wall row less** (6 cell-index transects).

```math
\left\lvert \frac{Q_{\mathrm{in}} - Q}{q_{\mathrm{end}}\,\Delta} - 1 \right\rvert \le 0.01
```

**3. The end deficit of interior transects stepping along rows does not depend on angle or length** (7 cell-index
transects: n = 11 at 5 angles, and n = 7 and 15 at φ = 0).

```math
0.55 \le \delta \le 0.62,
\qquad
\delta = n - \frac{Q}{\bar q\,\Delta},
\qquad
\max \delta - \min \delta \le 0.005
```

**4. Interior transects stepping along columns read the row difference** (6 cell-index transects).

```math
\left\lvert \frac{Q}{\bar q\,\lvert\Delta j\rvert\,\Delta} - 1 \right\rvert \le 0.005
```

**5. Interior real-coordinate segments read the theoretical value** (11 segments).

```math
\left\lvert \frac{Q}{\bar q\,\lvert y_L - y_R \rvert} - 1 \right\rvert \le 2\times10^{-4}
```

**6. Transects parallel to the flow read 0.** $`\lvert Q \rvert \le 2\times10^{-3}`$ m³/s for cell indices and
$`\lvert Q \rvert \le 10^{-3}`$ m³/s for real coordinates.

**7. The flow is steady** (wall-to-wall transects of both configurations). The largest difference between the last two
lines of the CSVs (2100 s and 2400 s) is checked.

```math
\max \left\lvert Q(2400\ \mathrm{s}) - Q(2100\ \mathrm{s}) \right\rvert \le 2\times10^{-4}\ \mathrm{m^3/s}
```

## Results

![Results: wall-to-wall discharge, judged quantities and tolerances, discharge in time](figs/result.webp)

**Figure 2** (a) Discharge of the wall-to-wall transects. The solid line is the inflow, the dashed line the inflow minus
the discharge of the north-end tread cell. (b)–(e) The judged quantities. The grey bands are the tolerances. In (d),
n = 7 and 15 are transects at φ = 0, drawn shifted sideways for visibility. The cell-index tolerance in (e) (± 0.005)
is off the scale. (f) Discharge of the wall-to-wall transects in time (every 300 s). The pale range marks the last two
lines compared in item 7.

| Transects | Specification | Number | Judged quantity | Value | Tolerance |
|---|---|---|---|---|---|
| wall to wall, along rows (φ = 0–40.4°) | cell indices | 5 | Q | 9.8604 m³/s | inflow ± 0.0005 |
| wall to wall, along columns (φ = 45–85°) | cell indices | 6 | deficit from the inflow / discharge of the north end | 1.0000–1.0002 (Q = 9.3909–9.3918 m³/s) | 1 ± 0.01 |
| wall to wall (φ = 0–85°) | real coordinates | 11 | Q | 9.8604–9.8605 m³/s | inflow ± 0.0005 |
| interior, along rows (φ = 0–38.7°) | cell indices | 7 | δ | 0.5855–0.5859 (spread 0.0004) | 0.55–0.62 (spread at most 0.005) |
| interior, along columns (φ = 45–85°) | cell indices | 6 | Q / value for the row difference | 1.00001–1.00017 | 1 ± 0.005 |
| interior (φ = 0–85°) | real coordinates | 11 | Q / value for the south–north length | 0.999993–1.000105 | 1 ± 0.0002 |
| parallel | cell indices, real coordinates | 1, 1 | Q | 0.0001, −0.0000 m³/s | at most 0.002, 0.001 |
| steady (wall to wall) | both | 22 | difference of the last two lines | 0.0000 m³/s | at most 0.0002 |

- All 51 items (27 for cell indices, 24 for real coordinates) pass.
- The wall-to-wall discharge with real coordinates matches the inflow 9.860442 m³/s to the 4 digits of the CSV
  (9.8604–9.8605) at every angle.
- The wall-to-wall cell-index transects stepping along columns read 9.3909–9.3918 m³/s, 4.8 % less than the inflow. The
  deficit equals the discharge of the north-end tread cell (0.4685–0.4695 m²/s × 1 m) within 0.02 %, as counted in
  Figure 1 (c).
- The end deficit δ of the interior transects stepping along rows is 0.5855–0.5859, −0.05 to +0.02 % from
  $`d`$ = 0.5858. It does not depend on the length (n = 7, 11, 15) or the angle (0–38.7°).
- The interior ratios move away from 1 as the angle grows. With real coordinates they are 0.999993–1.000017 up to 70°,
  1.000068 at 80° and 1.000105 at 85° (about half of the tolerance 2e-4). The cell-index transects stepping along
  columns also rise from 1.00001 at 45° to 1.00017 at 85°. The cause is not isolated (the north–south component of the
  flow is not written out).
- At the first output, 300 s, the discharge is up to 2.8 % above the final value (real coordinates, 85°); from 1500 s
  on every transect is within 0.0001 m³/s of its final value. The difference of the last two lines is 0 in the 4
  printed digits.
- The parallel transects read 0.0001 m³/s with cell indices and −0.0000 m³/s with real coordinates.

## Limitations

- Only a nearly uniform steady eastward flow is used. Transect values in non-uniform flows such as bends or junctions,
  and in unsteady flows, are not checked here. All transects run from south (start R) to north (end L), and the
  parallel ones from west to east, so the sign for the opposite direction is not checked.
- The deficits due to the end conventions (about 0.586 rows for transects stepping along rows with ends in the flow,
  one wall row for wall-to-wall transects stepping along columns) are recorded, not corrected. In practice they do not
  matter when the ends of a transect are on dry cells (dry ground outside the channel)
  ([Recording](../../../docs/en/users_guide/record.md); developer.md §24.3).
- Only the ENC grid (`f_gridsystem = 0`) is used. The cell-centre method of STG (which, also for cell indices, sums the
  cell values of treads and risers) is not checked here.
- The resolution of the judgement is set by the printed discharge in the CSV (4 digits, 0.0001 m³/s) and by $`\bar q`$
  taken from the float32 maps.
- The tolerances assume a double-precision build. In a build with single-precision reals (`PREC=single`), only the
  steady judgement of configuration 1 (the wall-to-wall transects change by at most 2 × 10⁻⁴ m³/s between 2100 s and
  2400 s) fails: the discharge of the 85° transect 11 wobbles between 9.3903 and 9.3910 m³/s by rounding, and the last
  two records differ by 0.0004 m³/s (9.3909 throughout in double precision). The other items also pass in single
  precision, and the header coordinates are the same as in double precision (checked with gfortran in serial only).
- Transfers by structures (developer.md §22) are not carried by the flux vector, so transects do not measure them
  (developer.md §24 (3)).
- The header coordinates of the transect and probe CSVs are checked in [test/recordxy](../../recordxy/en/README.md).

## How to run

```
make
./Run.sh            # serial (2 configurations, about 7 minutes of CPU on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks, 2 by default; N ≤ 10 for 21 rows)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_fluxline.py` judges pass or fail, which becomes the exit code of
`Run.sh`. `Run.sh` also copies the results to `result_stair_serial/` and `result_xy_serial/`. `Run_MPI.sh N` makes the
same judgement on N ranks and compares the transect CSVs (`fluxes/flux*.csv`) and the final maps of depth and speed
(`H9998.bil`, `V9998.bil`) byte by byte with the serial copies (every transect crosses rank boundaries).
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).

| File | Contents |
|---|---|
| `make_init.py` | writes the terrain, the initial depth and the transects (`record_stair.txt`, `record_xy.txt`); called at the start of `Run.sh` and `Run_MPI.sh` |
| `param_stair.txt`, `param_xy.txt` | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | input generation, the 2 runs, judgement (`Run_MPI.sh` also compares byte by byte with the serial run) |
| `Check_fluxline.py` | judgement (items 1–7); argument `stair` or `xy` |
| `Fig.py` | Figures 1 and 2 |
| `result_stair/`, `result_xy/` | results (`fluxes/flux*.csv`, `H9998.bil`, `V9998.bil` and others) |
| `result_stair_serial/`, `result_xy_serial/` | copies of the `Run.sh` results (for the comparison in `Run_MPI.sh`) |

## Related documents

- [Recording](../../../docs/en/users_guide/record.md) — specifying transects, the cell-index staircase and the
  real-coordinate segment, advice on where to put the ends
- developer.md §24 (staircase face), §24.2 (edge-flux method), §24.3 (this check and the decision on the ends), §36.2
  (real-coordinate specification)
- [test/recordxy](../../recordxy/en/README.md) — header coordinates of the transect and probe CSVs

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (normal flow by Manning's formula)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: eight-neighbourhood connected collocated grid and the distribution of passage widths)
