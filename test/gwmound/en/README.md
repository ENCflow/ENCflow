# test/gwmound — Groundwater mound beneath a rectangular recharge area against the solution of Hantush (1967)

> English mirror of test/gwmound/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When water infiltrates in a concentrated way from a limited area, as from stormwater infiltration facilities or
infiltration basins, the water table beneath it rises locally (a groundwater mound). When the mound approaches the ground
surface or the bottom of the facility, less water can infiltrate. This test lets rain fall only on a rectangle in the middle
of a flat ground surface, infiltrates all of it, and compares the growth of the mound and its decay after the rain stops
with the analytical solution of Hantush (1967)[^hantush67]. The mound differs from the solution by at most 0.15 % of its
maximum at 9 points × 6 times, and the infiltrated volume agrees with the accumulated recharge to all printed digits of
Log.txt. Infiltration is described under
[Green-Ampt in the groundwater chapter](../../../docs/en/users_guide/gwflow.md#green-ampt-f_gwvertical2-list_gwflow_greenampt),
and the lateral flow under [Lateral flow](../../../docs/en/users_guide/gwflow.md#lateral-flow-f_gwlateral1-list_gwflow_lateral)
and in [models §4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1).

It checks the path by which water that enters the saturated zone through the vertical Green-Ampt infiltration spreads by
the lateral flow of the soil layer (nonlinear Boussinesq, `f_gwlateral = 1`). There is no reference; pass or fail is
decided by the check `Check_gwmound.py`. It underlies the process in the example
[detention_infiltration](../../../examples/detention_infiltration/en/README.md) by which infiltration facilities stop
working in ground with a shallow water table.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Set-up: plan of the domain, recharge area and the 9 check points, recharge in time, section in x](figs/setup.webp)

**Figure 1** Set-up. (a) Plan. The recharge area (blue) is in the middle of a flat domain 1200 m square, and all four
edges are no-flux. The dashed circle is the diffusion length at day 15. (b) Near the recharge area. The recharge area is
6 columns × 10 rows (60 m × 100 m, aligned with the cell edges), and the dots are the 9 check points (y is southward).
(c) The recharge on the area (all of the rain) and the check times (dotted lines). (d) Section through the centre of the
recharge area. The lower 20 m of the 25 m soil layer is saturated. The dashed line is the mound at day 5 (Hantush
solution) drawn 10 times higher.

| Item | Value |
|---|---|
| Domain, grid | 120 × 120 cells (1200 m square), Δx = Δy = 10 m |
| Topography, soil | Flat ground surface at 25 m (`z0`), soil depth 25 m (`sd0`; aquifer base 0 m), specific yield Sy = 0.2 (`sy0`) |
| Aquifer | Lateral hydraulic conductivity K = 1e-4 m/s (`gw_ksh_mmh = 360`). Initial water table 20 m (`gw_sat0 = 0.8`; saturated thickness h_i = 20 m) |
| Recharge area, rain | 48 mm/day (2 mm/h) from day 0 to 5, only on the central 6 columns × 10 rows (columns 58–63, rows 56–65; rows counted from the north). A `prtype = 2` distribution (data_gwmound/recharge.txt) × a time series of factors |
| Vertical infiltration | Constant Green-Ampt infiltration capacity of 10 mm/h (`gw_ksv_mmh = 10`, `gw_psif = 0`) > rain. All of the rain enters the saturated zone at that time, which amounts to a constant recharge w = 2 mm/h beneath the recharge area |
| Boundaries | The domain edges are no-flux |
| Time step, duration | dt = 900 s (0.75 of the 1200 s stability limit of the lateral flow, printed at start-up), 15 days (growth on days 0–5, decay on days 5–15) |
| Output | Maps of groundwater storage Hg (bil, float32) every 6 hours (61 maps), Log.txt (all significant digits of the S columns with `f_disp_debug = 1`) |

The 600 m to the domain edges is 2.6 times the diffusion length $`\sqrt{4vt}`$ = 228 m at day 15
($`v = K h_i/S_y`$ = 0.01 m²/s). A run on a 1600 m square gives the same results to the printed digits (a run not included
in Run.sh; developer.md §162.2).

## Theory

**Linearized Boussinesq equation.** The water table $`h`$ (measured from the aquifer base) of a uniform unconfined aquifer
follows the nonlinear Boussinesq equation where a recharge $`w`$ is given. Writing it for $`H = h^2`$ and replacing $`h`$ in
the diffusion coefficient $`Kh/S_y`$ by a weighted mean saturated thickness $`\bar b`$ gives a linear diffusion equation
(Hantush 1967).

```math
S_y\,\frac{\partial h}{\partial t} = \nabla\cdot\left(K\,h\,\nabla h\right) + w
\quad\Longrightarrow\quad
\frac{\partial H}{\partial t} = v\,\nabla^2 H + \frac{2\,\bar b\,w}{S_y},
\qquad
v = \frac{K\,\bar b}{S_y}
```

**Solution for a rectangular source.** For a constant $`w`$ given from time 0 on a rectangle of $`2l`$ in x by $`2a`$ in y (the
recharge area), integrating the source in time with the Green's function and replacing the integration variable by
$`\tau`$, its ratio to the time $`t`$, gives the following.

```math
h^2 - h_i^2 = F(x, y, t) = \frac{w\,v\,t}{2K} \sum S^*(\alpha n,\ \beta n),
\qquad
n = \frac{1}{\sqrt{4\,v\,t}},
\qquad
S^*(\alpha, \beta) = \int_0^1 \mathrm{erf}\left(\frac{\alpha}{\sqrt\tau}\right)\mathrm{erf}\left(\frac{\beta}{\sqrt\tau}\right)d\tau
```

The sum runs over the 4 combinations $`(\alpha, \beta) = (l \pm x,\ a \pm y)`$. The coefficient $`wvt/(2K)`$ was checked by
deriving it from the source strength $`2\bar b w/S_y`$ (developer.md §162.2). The Hantush solution is also used to estimate
the mound beneath stormwater infiltration basins[^carleton10].

**After the recharge stops.** The equation is linear, so after the recharge stops at time $`t_0`$ = 5 days, superposition
gives $`F(x, y, t) - F(x, y, t - t_0)`$. The height of the mound is as follows.

```math
s = h - h_i = \sqrt{h_i^2 + F(x, y, t) - F(x, y, t - t_0)} - h_i,
\qquad
F(x, y, t - t_0) = 0\ \ (t \le t_0)
```

**Mean saturated thickness.** As Hantush recommends, $`\bar b = (h_i + h_c(t))/2`$ ($`h_c`$ is the water table at the centre
of the recharge area), found by iteration with the mound at the centre ($`\bar b`$ = 20.17 m at day 5). $`S^*`$ is computed
with Simpson's rule (2000 intervals) after the substitution $`\tau = u^2`$, which removes the singularity at the end.

**Tolerance estimate.** The tolerance (2 % of the maximum of the solution) is set from estimates of the linearization
(varying $`\bar b`$ over $`h_i`$ to $`h_i + s_{\max}`$ changes the solution at the centre at day 5 by ±0.3 % from the solution
with the iterated $`\bar b`$), the spatial discretization (10 m cells for a 60 m × 100 m recharge area: 1 % or less) and the
time step (1 % or less).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_i`$, $`h_c`$ | Water table (from the aquifer base), its initial value (20), its value at the centre of the recharge area | m |
| $`s`$, $`s_{\max}`$ | Mound $`h - h_i`$, its maximum (0.342 at the centre at day 5) | m |
| $`K`$, $`S_y`$ | Lateral hydraulic conductivity (1e-4), specific yield (0.2) | m/s, — |
| $`w`$ | Recharge on the recharge area (2 mm/h) | m/s |
| $`l`$, $`a`$ | Half widths of the recharge area in x and y (30, 50) | m |
| $`x`$, $`y`$ | Distances from the centre of the recharge area | m |
| $`t_0`$ | Time at which the recharge stops (5 days) | s |
| $`\bar b`$, $`v`$ | Mean saturated thickness, diffusion coefficient $`K\bar b/S_y`$ (about 0.01) | m, m²/s |
| $`H`$, $`F`$ | $`h^2`$, and $`h^2 - h_i^2`$ when the recharge continues | m² |
| $`S^*`$, $`n`$ | Hantush function, $`1/\sqrt{4vt}`$ | —, 1/m |

## Pass criteria

`Check_gwmound.py` reads the outputs at t = 1, 2, 5, 7, 10 and 15 days of the maps of groundwater storage Hg*.bil
(float32), written every 6 hours, and Log.txt.

**1. Mound height.** At the 54 combinations of the cells at (x, y) = (5, 5), (25, 5), (55, 5), (105, 5), (205, 5), (5, 45),
(5, 95), (5, 195) and (55, 45) m from the centre of the recharge area (9 points) and t = 1, 2, 5, 7, 10 and 15 days
(6 times), the difference between the computed mound and the solution is within 2 % of the maximum of the solution
(0.3421 m at the centre at day 5).

```math
s^{\mathrm{num}} = \frac{H_g}{S_y} - h_i,
\qquad
\left\lvert s^{\mathrm{num}}(x, y, t) - s(x, y, t) \right\rvert \le 0.02\,s(0, 0, t_0) = 0.0068\ \mathrm{m}
```

**2. Infiltrated volume.** In every row of Log.txt (every 6 hours, except t = 0), the increase of the subsurface storage of
the domain agrees with the accumulated recharge to a relative 1e-9. $`\bar S_g`$ is S_grnd in Log.txt (the domain mean of
the subsurface storage depth), $`\bar S_{g0}`$ = 0.8 × 25 × 0.2 = 4 m is its initial value, and $`A`$ = 1200 m × 1200 m is the
area of the domain.

```math
V(t) = w\,(2l)(2a)\,\min(t, t_0),
\qquad
\left\lvert \left(\bar S_g(t) - \bar S_{g0}\right) A - V(t) \right\rvert \le 10^{-9}\,V(t)
```

For reference, the solution with $`\bar b = h_i`$ (no iteration) is also printed (not judged). There is no comparison with a
reference (regression).

## Results

![Results: sections in x and y, time series at the centre, the differences of criterion 1](figs/gwmound.webp)

**Figure 2** (a)(b) Sections in x and y through the centre of the recharge area (dots = computed, lines = solution;
colours are the 6 check times). The pale yellow band is the recharge area. The mound grows to 0.34 m at the centre in
5 days, and after the rain stops it becomes lower and wider and spreads outward. (c) Time series at the centre
(x = y = 5 m). The solution with the iterated $`\bar b`$ and the one with $`\bar b = h_i`$ (dashed) nearly coincide in this thick
aquifer. (d) The differences of criterion 1 at the 54 combinations (% of the maximum of the solution) and the tolerance
(grey band). The horizontal axis is the distance from the centre of the recharge area, and the marker shape is the line of
points (circles = in x, squares = in y, triangles = (55, 45)). (e) Close-up of (d).

| Quantity judged | Computed | Solution | Tolerance | Result |
|---|---:|---:|---:|---|
| 1. Largest difference of the mound | +0.00051 m = 0.15 % of the maximum of the solution (day 5, x = y = 5 m) | maximum 0.3421 m (centre, day 5) | 0.0068 m (2 %) | pass |
| 2. Largest relative difference of the infiltrated volume | 2.3e-12 (18 h) | 1440 m³ from day 5 on | 1e-9 | pass |
| Mound at x = y = 5 m at day 5 (info) | 0.33957 m | 0.33907 m (0.33803 m with $`\bar b = h_i`$) | — | — |
| Largest difference between the two solutions (info) | — | 0.0010 m = 0.30 % | — | — |

- **During growth the centre is higher and the flanks lower**: on days 0–5 the computation is higher than the solution
  near the centre of the recharge area (the row at x = 5 and 25 m, and (5, 45); at most +0.15 %) and lower on the flanks
  (x = 55 and 105 m, y = 95 m, (55, 45); at most −0.14 %), so the computed mound is slightly more peaked. After the recharge
  stops (days 7–15) the computation is at or below the solution at all 27 combinations, and the largest difference is
  0.00011 m (0.03 %).
- **Dependence on the time step**: with a time step of 300 s, the largest difference becomes 0.56 % (the computation is
  0.0019 m higher at the centre at day 5) (a run not included in Run.sh; developer.md §162.2). The time error of the
  explicit scheme (the FTCS $`r = v\,\Delta t/\Delta x^2`$ is 0.09 at 900 s and 0.03 at 300 s; the closer to 1/6, the more the
  leading terms cancel) works opposite to the error of the spatial discretization and partly cancels it, so the difference
  is smaller with 900 s. Both are within the tolerance, but 0.15 % includes this cancellation between the time and space
  errors and cannot be taken as the accuracy of this grid.
- **Range of the linearization**: the mound in this configuration (at most 0.34 m) is 1.7 % of the saturated thickness of
  20 m, and the choice of $`\bar b`$ changes the solution by 0.3 % at the centre. When the mound is large compared with the
  saturated thickness (a thin aquifer or strong recharge), the error of the linearized solution itself grows and this
  comparison cannot be used (the lateral flow of ENCflow solves the nonlinear equation).
- **Infiltrated volume**: in all 61 rows of Log.txt, S_grnd agrees with the expected value $`\bar S_{g0} + V(t)/A`$ to all
  printed digits (14 decimal places). The relative difference of 2.3e-12 is the size of the rounding when the decimal print
  is read in double precision. The print resolves a relative 2e-10 of the 6-hour increase (one fifth of the tolerance).
- Unfavourable points: the tolerance is a fixed width relative to the maximum of the solution (0.0068 m), so it is
  relatively loose at times and points where the mound is small (13 % of the 0.052 m mound at the centre at day 15; at the
  points at 195 and 205 m on days 1 and 2 the mound itself is 0.0003 m or less). The computed difference is small there too:
  0.00004 m at the centre at day 15 (0.08 % of the solution at that time).

## Limitations

- **Passage through the unsaturated zone**: infiltrated water enters the saturated zone at that time (the travel time
  through the unsaturated zone and water held there temporarily are not represented). Hantush (1967) also treats the
  reduction of the storage capacity by water in transit; this test compares only the case without transit.
- **When the mound reaches the ground surface**: when the mound reaches the top of the soil layer (the ground surface),
  the cell is full, infiltration stops and the excess seeps out to the surface. In this configuration the mound does not
  reach it (5 m to the surface). The behaviour when it does is shown in the example
  [detention_infiltration](../../../examples/detention_infiltration/en/README.md).
- **Shape of facilities**: the recharge area is a rectangle of whole cells; the shape of small facilities such as
  infiltration inlets and trenches, and the local mound around them (on scales smaller than a cell), are not represented.
- **Regional groundwater flow, anisotropy and layering**: the initial water table is uniform, and the aquifer is a single
  uniform, isotropic layer. The isotropy of the 8-neighbour lateral flow is checked in
  [test/gwlateral](../../gwlateral/en/README.md).

## How to run

```
make
./Run.sh            # serial (about 1 min or less)
./Run_MPI.sh 2      # MPI (N ranks, default 2; N ≤ 60 because there are 120 rows)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

There is no reference; pass or fail is decided by the checks of `Check_gwmound.py` (the exit code of Run.sh). `Run_MPI.sh`
runs the same checks and also compares the maps (Hg*.bil) and Log.txt (without the Runge column) byte by byte with np = 1
of the same binary (the strip boundaries cross the recharge area and the mound). CI runs the serial and MPI (np = 2)
versions on every push. `Check_gwmound.py` runs on the CI runners, so it is written with the standard library only.

| File | Contents |
|---|---|
| `make_input.py` | Writes the rainfall distribution (48 mm/day on the recharge area, 0 elsewhere) into data_gwmound/recharge.txt. Called at the start of Run.sh and Run_MPI.sh |
| `param_mound.txt` | Parameters (uniform ground elevation and soil depth) |
| `Run.sh`, `Run_MPI.sh` | Input generation, run, checks |
| `Check_gwmound.py` | Pass criteria (items 1, 2); also computes the Hantush solution |
| `Fig.py` | Figures 1 and 2 (computed with the same reading and solution as the checks) |
| `result_mound/` | Results (maps such as Hg*.bil, FILENUMBER.csv, Log.txt) |

## Related documents

- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md):
  [Green-Ampt](../../../docs/en/users_guide/gwflow.md#green-ampt-f_gwvertical2-list_gwflow_greenampt) and
  [Lateral flow](../../../docs/en/users_guide/gwflow.md#lateral-flow-f_gwlateral1-list_gwflow_lateral) — `gw_ksv_mmh`,
  `gw_psif`, `gw_ksh_mmh`, the stability limit
- [Groundwater models §3](../../../docs/en/users_guide/gwflow_models.md#3-green-ampt-f_gwvertical--2) and
  [§4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) — equations of the infiltration and the
  lateral flow
- developer.md §162 (record of this test and of the example detention_infiltration; the test is §162.2)
- [test/gwlateral](../../gwlateral/en/README.md) (spreading of a hump by the lateral flow; isotropy of the 8 neighbours),
  [test/gwbank](../../gwbank/en/README.md) (bank storage by raising and lowering the river stage, with the same lateral
  flow), [example detention_infiltration](../../../examples/detention_infiltration/en/README.md) (an example in which
  infiltration facilities stop working in ground with a shallow water table)

## References

[^hantush67]: Hantush, M. S. (1967): Growth and decay of groundwater-mounds in response to uniform percolation. *Water Resources Research*, 3(1), 227–234. doi:10.1029/WR003i001p00227 (bibliographic data and the presentation of the formula in secondary sources checked; the paper itself not checked. The formula was confirmed by deriving the solution of the linearized diffusion equation in H = h² for a uniform source on a rectangle)
[^carleton10]: Carleton, G. B. (2010): Simulation of groundwater mounding beneath hypothetical stormwater infiltration basins. U.S. Geological Survey Scientific Investigations Report 2010–5102. https://pubs.usgs.gov/sir/2010/5102 (bibliographic data only. An example of using the Hantush solution for the mound beneath stormwater infiltration basins)
