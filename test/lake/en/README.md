# test/lake — Lakes: lake-surface raster, linear HV, level-held lakes, groundwater-head forcing (dam_gw), and save and restart

> English mirror of test/lake/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks the features of the dams and lakes of the internal hydraulic structures (`&list_struct_dam`) that are
meant for lakes. It uses `fn_dam_map`, which paints the lake surfaces with a raster of lake numbers, the linear HV built from
the area of the lake surface (`dam_hmin`), level-held lakes that have no release cells, and `dam_gw`, which sets the
groundwater head of the lake-surface cells to the lake level
([Dams and lakes](../../../docs/en/users_guide/structure.md#dams-and-lakes-list_struct_dam),
[Forcing the groundwater head to the lake level](../../../docs/en/users_guide/structure.md#forcing-the-groundwater-head-to-the-lake-level-dam_gw)).
Three lakes, each a strip across the whole north–south extent, are placed in a flat aquifer and connected by the lateral
groundwater flow (nonlinear Boussinesq, `f_gwlateral = 1`). In configuration 1 the levels of the two outer lakes are fixed,
the storage lake between them rises to the level at which the seepage on its two sides balances, and the seepage, the lake
level and the groundwater head at 72 h are compared with the steady Dupuit solution. In configuration 2 (a closed system)
all three are storage lakes, and the case compares the conservation of the total water and the common level that the lakes
and the groundwater reach.

The seepage is 0.9450 m³/s (solution 0.94500 m³/s), the level of the middle lake is 15.2971 m (solution 15.29706 m), and
the groundwater head of the 378 aquifer cells is within 6.6×10⁻⁷ m of the parabola. The total water of configuration 2 is
kept within 9.8×10⁻¹⁵ m as a mean depth, and the levels of the three lakes and the groundwater head of all cells gather at
the common level 12.2778 m within 72 h. The run that gives the lake surfaces as lists of cells and the run saved at 6 h and
restarted are bit-identical to the straight run. There is no reference; pass or fail is decided by the checks of
`Check_lake.py` and byte comparisons between runs.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Set-up: plan of the lake-surface raster, west–east sections of configurations 1 and 2, the five runs](figs/setup.webp)

**Figure 1** Set-up. (a) Plan. In a flat domain of 24 × 21 cells, the raster of lake numbers `data_lake/lakes.txt` paints
three lakes (blue) as strips across the whole north–south extent. The black dot is the source of configuration 1 (the
cell on the east edge of lake 3), and □ is the release cell of lake 2. L1 and L2 are the distances between the centres of
the lake columns, and W is the north–south width of the lakes. (b) West–east section of configuration 1. The thick blue lines are the
lake levels, the black line is the steady groundwater head (the Dupuit parabola), and the dashed line is the initial water
table. Lakes 1 and 3 have fixed levels, and lake 2 rises to the level at which the inflow from one side and the outflow to
the other balance. (c) Section of configuration 2. The thick blue lines are the initial lake levels, the dotted lines are the
floor of the linear HV (`dam_hmin`), and the black dashed line is the common level fixed by the total water. (d) The five
runs of `./Run.sh`.

| Item | Value |
|---|---|
| Domain, grid | 24 × 21 cells (240 m × 210 m), Δx = Δy = 10 m. No-flux edges |
| Terrain, soil | Flat surface at 20 m (`z0`), soil depth 20 m (`sd0`; aquifer base b = 0 m), specific yield Sy = 0.2 (`sy0`) |
| Groundwater | Lateral flow only (`f_gwvertical = 0`, `f_gwlateral = 1`). Hydraulic conductivity K = 0.01 m/s (`gw_ksh_mmh = 36000`), initial water table 12 m (`gw_sat0 = 0.6`), computed every step (`dt_gwflow = 10`) |
| Lake surfaces | `fn_dam_map = 'lakes.txt'` (written by make_input.py): lake 1 = column 1 (21 cells), lake 2 = columns 11–13 (63 cells), lake 3 = columns 23–24 (42 cells). `dam_gw = 1` for all three |
| Lakes of configuration 1 | Lakes 1 and 3: level-held (no release cells and no operation are written; `dam_h_init` = 18 m and 12 m). Lake 2: storage (linear HV with `dam_hmin = 10`, the polyline of `f_dam_mode = 3` (20 m, 0), (21 m, 10 m³/s), 12 m at first). A source of 0.2 m³/s at the east edge cell (24, 11) of lake 3 (`&list_bound_source`) |
| Lakes of configuration 2 | All three store water (`dam_hmin = 10`, the same operation as lake 2 of configuration 1), initial levels 18, 12 and 10.5 m. No source |
| Time | dt = 10 s (stability limit of the lateral flow 15 s, printed at start), 72 h |
| Output | Lake records `dams/dam000n.csv` (every 10 min), maps of the groundwater storage Hg, the water depth H and the soil depth Sd (bil, every 6 h), Log.txt (all significant digits of the S columns with `f_disp_debug = 1`) |
| Derived settings | `wrk_param_list.txt` (gives the lake surfaces of configuration 1 as lists of cells `data_lake/cells_n.txt` of `fn_dam_in_cell`), `wrk_param_rt1.txt` (saves the state at 6 h) and `wrk_param_rt2.txt` (restores it and continues to 72 h). make_input.py writes them by string replacement in `param_chain.txt` |

All three lake levels are below the ground surface (20 m). The groundwater head that `dam_gw` imposes is capped at the
ground surface (see the theory below), so with a lake level above the surface the head beneath the lake would be the
surface elevation, not the lake level. This case checks the forcing, and the transfer of water between the lakes and the
ground, in the range where the lake level becomes the groundwater head as it is. The release polyline of lake 2 is 0 below
the surface, so no lake releases water.

## Theory

**Level-held lakes.** A lake with no release cells and no operation is a level-held lake: its level stays at
`dam_h_init` and its storage is 0. Water that reaches the lake-surface cells vanishes completely every step, and that
amount is recorded as the inflow Qin.

**Linear HV.** For a lake with `dam_hmin`, the lake area $`A`$ is the number of lake-surface cells $`N`$ times the cell
area, and the level and the storage are related by the following equation.

```math
V = A\,(H - h_{\min}),
\qquad
A = N\,\Delta x\,\Delta y
```

**Forcing the groundwater head (dam_gw).** At every groundwater period (every step here), the groundwater storage
$`H_g`$ of the lake-surface cells (the depth of water in the aquifer) is replaced by the value that corresponds to the lake
level $`H`$.

```math
H_g^{f} = \min\left(S_y\,s_d,\ \max\left(0,\ S_y\,(H - b)\right)\right),
\qquad
b = z - s_d
```

The water needed for the replacement, $`\sum (H_g^f - H_g)\,\Delta x\,\Delta y`$, is exchanged with the storage of a
storage lake (positive from the lake to the ground) and only recorded for a level-held lake. The corresponding rate is
Qgw in the CSV. When $`H`$ is above the ground surface $`z`$, the value is capped at $`H_g^f = S_y s_d`$ (a full soil
layer), and the groundwater head is $`z`$.

**Steady seepage (configuration 1).** For a flow that is uniform in the north–south direction over a flat aquifer base, the
discharge of the lateral flow under the Dupuit assumption is given by the following equation; in the steady state $`Q`$
does not depend on $`x`$, so $`h^2`$ is linear in $`x`$[^bear79]. $`h = H - b`$ is the saturated thickness.

```math
Q = -K\,h\,\frac{dh}{dx}\,W = -\frac{K W}{2}\,\frac{d(h^2)}{dx}
```

With $`L_1`$ from the centre of the column of lake 1 ($`h_1`$) to the centre of the west column of lake 2 ($`h_2`$), and
$`L_2`$ from the centre of the east column of lake 2 to the centre of the west column of lake 3 ($`h_3`$), the steady state
in which the inflow to lake 2 and the outflow from it balance is the following.

```math
Q = \frac{K W\,(h_1^2 - h_2^2)}{2 L_1} = \frac{K W\,(h_2^2 - h_3^2)}{2 L_2}
\quad\Longrightarrow\quad
h_2^2 = \frac{L_2\,h_1^2 + L_1\,h_3^2}{L_1 + L_2},
\qquad
Q = \frac{K W\,(h_1^2 - h_3^2)}{2\,(L_1 + L_2)}
```

With $`h_1`$ = 18 m, $`h_3`$ = 12 m, $`L_1 = L_2`$ = 100 m, $`W`$ = 210 m and $`K`$ = 0.01 m/s in this setup,
$`h_2 = \sqrt{234}`$ = 15.29706 m and $`Q`$ = 0.94500 m³/s. Qgw is $`+Q`$ for lake 1, $`-Q`$ for lake 3 and 0 for lake 2.
The groundwater head of the three columns of lake 2 is uniform at the level of lake 2.

**The difference equations give the same solution.** The lateral flux between neighbouring cells c and n, with the
interface thickness taken as the mean of the two cells, is
$`K (h_c + h_n)/2 \cdot (h_c - h_n)/\Delta s = K (h_c^2 - h_n^2)/(2\Delta s)`$ (flat base), proportional to the
difference of $`h^2`$. In a field that is uniform north–south, the net flux of each cell, including the diagonal edges, is
a sum of differences of $`h^2`$, so when $`h^2`$ is linear in the column number, the fluxes of every cell balance. The
discrete steady state also equals the parabola at the cell centres. The conductance of the edge rows of the domain equals
that of the interior with the reassignment of blocked diagonal shares (`f_gw_opening = 1`, the default), so the problem is
one-dimensional, uniform north–south. The tolerances (1×10⁻⁵ m for the head, 1×10⁻⁴ m³/s for the discharges) are set from
the float32 rounding of the map output (6×10⁻⁷ m in head) and from the transient left at 72 h (3×10⁻⁶ m in
configuration 2).

**Closed system (configuration 2).** There is no source, no release, no flow across the edges and no vertical exchange,
so the sum $`V_{\mathrm{tot}}`$ of the lake storage and the groundwater storage is conserved. The system comes to rest when
the levels of all lakes and the groundwater heads of all cells are the same $`H_{\mathrm{eq}}`$, which is fixed by the
following equation. The cells beneath the lakes are counted in the groundwater storage (the forcing gives them the same
head as the lake level).

```math
V_{\mathrm{tot}} = \sum_n A_n\,(H_{\mathrm{eq}} - h_{\min,n}) + S_y\,(H_{\mathrm{eq}} - b)\,A_{\mathrm{all}}
```

The initial water is the sum of 16800 + 12600 + 2100 m³ in the lakes and 0.2 × 12 m × 50400 m² in the ground, 152460 m³;
$`H_{\mathrm{eq}}`$ = 12.27778 m, and S_total of Log.txt (the total water divided by the domain area, as a depth) is
3.025 m.

**Specifying the lake surfaces, and save and restart.** The lake surfaces of the raster become a list of cells by scanning
from the north row, and from the west within a row. A list (`fn_dam_in_cell`) with the cells in the same order becomes the
same internal list, so the results should be bit-identical. The state of a lake is only the storage hrs of its surface
cells, which the state save carries as it is. The storage and the level are recomputed from hrs at the start of a restart,
and `dam_gw` keeps no history (it is evaluated from the current state every time). The restarted run should therefore be
bit-identical to the straight run after the save time.

| Symbol | Meaning | Unit |
|---|---|---|
| $`H`$, $`H_n`$ | Lake level (elevation), level of lake n | m |
| $`V`$, $`A`$, $`N`$ | Lake storage, lake area, number of lake-surface cells | m³, m², — |
| $`h_{\min}`$ | Floor of the linear HV (`dam_hmin`; 10) | m |
| $`H_g`$, $`H_g^f`$ | Groundwater storage (depth of water in the aquifer), forced value | m |
| $`z`$, $`s_d`$, $`b`$ | Ground surface (20), soil depth (20), aquifer base $`z - s_d`$ (0) | m |
| $`S_y`$, $`K`$ | Specific yield (0.2), lateral hydraulic conductivity (0.01) | —, m/s |
| $`h`$, $`h_1`$, $`h_2`$, $`h_3`$ | Saturated thickness (groundwater head − base), its values at lakes 1, 2 and 3 | m |
| $`L_1`$, $`L_2`$, $`W`$ | Distances between column centres (100, 100), north–south width of the lakes (210) | m |
| $`Q`$ | Steady seepage (lake 1 → lake 2 → lake 3) | m³/s |
| $`V_{\mathrm{tot}}`$, $`H_{\mathrm{eq}}`$, $`A_{\mathrm{all}}`$ | Total water of configuration 2, common level, domain area (50400) | m³, m, m² |

## Pass criteria

`Check_lake.py` reads the lake records (CSV; H with 4 decimals, V with 8 significant digits), Log.txt and the maps (bil,
float32). Criteria 1 and 6 are byte comparisons in Run.sh and Run_MPI.sh.

**1. Specifying the lake surfaces.** All files of the result of configuration 1L (lists of cells), except the parameter
files, are bit-identical to configuration 1 (raster).

**2. Every record row.** In all rows (433) of the CSV of each lake of configurations 1 and 2, a level-held lake keeps its
level at the fixed value $`H_{\mathrm{fix}}`$ with zero storage.

```math
\lvert H - H_{\mathrm{fix}} \rvert \le 6\times10^{-5}\ \mathrm{m},
\qquad
\lvert V \rvert \le 6\times10^{-5}\ \mathrm{m^3}
```

A storage lake satisfies the linear HV.

```math
\left\lvert H - \left(h_{\min} + \frac{V}{A}\right) \right\rvert \le 6\times10^{-5}\ \mathrm{m}
```

No lake releases water, and the inflow is only the source.

```math
\lvert Q_{\mathrm{out}} \rvert,\ \lvert Q_{\mathrm{spill}} \rvert \le 5\times10^{-5}\ \mathrm{m^3/s},
\qquad
\lvert Q_{\mathrm{in}} - q_{\mathrm{src}} \rvert \le 5\times10^{-5}\ \mathrm{m^3/s}
```

$`q_{\mathrm{src}}`$ is 0.2 m³/s in the rows with t > 0 of lake 3 of configuration 1 and 0 otherwise. The tolerances are
half of the last printed digit of the CSV (5×10⁻⁵) and the rounding of V.

**3. Steady seepage (configuration 1).** Qgw and the level of lake 2 in the 72-h row agree with the solution, and the
groundwater head of all aquifer cells of the last map (Hg9998; the 378 cells other than the lake surfaces) agrees with the
parabola $`h(x)`$ (at the column centres). As a premise, the check also confirms that the three lakes are strips of
columns across the whole north–south extent, with lakes 1 and 3 level-held and lake 2 storing water.

```math
\lvert Q_{gw,1} - Q \rvert,\ \lvert Q_{gw,3} + Q \rvert,\ \lvert Q_{gw,2} \rvert \le 10^{-4}\ \mathrm{m^3/s},
\qquad
\lvert H_2 - (b + h_2) \rvert \le 10^{-4}\ \mathrm{m},
\qquad
\left\lvert b + \frac{H_g}{S_y} - \left(b + h(x)\right) \right\rvert \le 10^{-5}\ \mathrm{m}
```

**4. Closed system (configuration 2).** The initial S_total of Log.txt agrees with the value computed from the configured
water, S_total of all rows (73) agrees with the initial value, and the lake levels and the groundwater heads of all 504
cells at 72 h agree with the common level.

```math
\left\lvert S_{\mathrm{total}}(0) - \frac{V_{\mathrm{tot}}}{A_{\mathrm{all}}} \right\rvert,\
\lvert S_{\mathrm{total}}(t) - S_{\mathrm{total}}(0) \rvert \le 10^{-11}\ \mathrm{m},
\qquad
\lvert H_n - H_{\mathrm{eq}} \rvert \le 10^{-4}\ \mathrm{m},
\qquad
\left\lvert b + \frac{H_g}{S_y} - H_{\mathrm{eq}} \right\rvert \le 10^{-5}\ \mathrm{m}
```

**5. Save and restart.** In the run restored from the state saved at 6 h (`wrk_param_rt2.txt`), all rows of the lake
records after 6 h (396 rows per lake) and all rows of Log.txt after 6 h (66 rows) are identical as text to the rows of the
straight run at the same times, and the maps (36 files, except 0000 and 9999) are bit-identical. The 0000 maps written at
the start of the restart (the state at the save time: H, Hg, Sd) are also bit-identical to the maps of the straight run at
6 h.

**6. MPI.** `./Run_MPI.sh N` runs the same five runs on N ranks, applies criteria 1–5, and confirms that the results of
configurations 1 and 2 (all files except the parameter files) are bit-identical to the results of the same executable on
1 rank. When the serial results that Run.sh leaves (`*_serial/`) exist, it also confirms that the results of
configurations 1 and 2 and of the restarted run are bit-identical to them (default build; in a fast build a mismatch
with the serial results is only a warning).

There is no comparison with a reference (regression).

## Results

![Configuration 1 and the restart: lake levels, lake–groundwater exchange, groundwater head, difference from the solution](figs/chain.svg)

**Figure 2** Configuration 1 and the restart. (a) Lake levels (lines: straight run; ○: the records every 3 h of the run
saved at 6 h and restarted). Lakes 1 and 3 keep their fixed levels, and lake 2 rises from 12 m and nearly reaches the
steady level (dashed) in 24 h. (b) Lake–groundwater exchange Qgw (positive: lake → ground). The outflow from lake 1 to the
ground and the inflow to lake 3 approach $`\pm Q`$ (dashed), and the exchange of lake 2 goes to 0. The large early values
of lake 1 are the transient that raises the groundwater head of the aquifer near lake 1 from 12 m. (c) Groundwater head
of the middle row (j = 11) at 6, 12, 24 and 72 h (dots) and the steady solution (line). Light yellow marks the lake
columns. (d) Difference between the groundwater head at 72 h and the solution (all 378 aquifer cells; the field is
uniform north–south, so the 21 cells of a column overlap) and the tolerance (grey band).

![Configuration 2: lake levels, difference from the linear HV, change of the total water](figs/closed.svg)

**Figure 3** Configuration 2 (closed system). (a) Lake levels. The three lakes gather at the common level
$`H_{\mathrm{eq}}`$ (dashed). Lake 1 drops from 18 m to 16.8 m in the first step (the lake gives 2520 m³ to raise the head
of the 21 cells beneath it from 12 m to 18 m), and lake 2 overshoots $`H_{\mathrm{eq}}`$ once and comes back. (b)
$`H - (h_{\min} + V/A)`$ in every record row. H has 4 decimals in the CSV, so the rounding of ±5×10⁻⁵ m appears. After
48 h the levels hardly change, so the rounding difference moves smoothly. (c) Change of the total water (S_total of
Log.txt) from its initial value.

| Quantity | Model | Solution or reference | Tolerance | Result |
|---|---:|---:|---:|---|
| 1. Results of configuration 1L and configuration 1 | all files bit-identical | — | identical | pass |
| 2. H − fixed level, and V, of level-held lakes (every row) | 0 | — | 6e-5 | pass |
| 2. Largest H − (h_min + V/A) of storage lakes (lake 2 of configuration 1, all three of configuration 2) | 5.0e-5 m | 0 | 6e-5 m | pass |
| 2. Qin of lake 3 (configuration 1, every row with t > 0) | 0.2000 m³/s | 0.2 m³/s | 5e-5 m³/s | pass |
| 3. Qgw at 72 h (lake 1, lake 3, lake 2) | 0.9450, −0.9450, −0.0000 m³/s | +Q, −Q, 0 (Q = 0.94500) | 1e-4 m³/s | pass |
| 3. Level of lake 2 at 72 h | 15.2971 m | 15.29706 m | 1e-4 m | pass |
| 3. Largest head difference of the 378 aquifer cells | 6.6e-7 m | parabola | 1e-5 m | pass |
| 4. Initial S_total | 3.025000000000 m | 3.025 m | 1e-11 m | pass |
| 4. Largest change of S_total from its initial value (73 rows) | 9.8e-15 m | 0 | 1e-11 m | pass |
| 4. Lake levels at 72 h (all three) | 12.2778 m | 12.27778 m | 1e-4 m | pass |
| 4. Largest head difference of all 504 cells | 3.0e-6 m | 12.27778 m | 1e-5 m | pass |
| 5. Records, Log.txt and maps after 6 h, and the 0000 maps at the start of the restart | 396 rows per lake, 66 rows, 36 maps, and H, Hg, Sd identical | — | identical | pass |
| 6. MPI (np = 1, 2, 4) | the three results bit-identical to serial, and configurations 1 and 2 to 1 rank | — | identical | pass |

- **Time to the steady state**: the level of lake 2 is 15.0296 m at 12 h, 15.2796 m at 24 h and 15.2970 m at 48 h. The
  difference between the level computed from the storage V (8 significant digits) and the solution shrinks by about 15
  times every 12 h (time constant about 4.4 h), and 2×10⁻⁷ m remains at 72 h. In configuration 2 the difference shrinks by
  about 9 times every 12 h (time constant about 5.5 h), and 3×10⁻⁶ m remains in the level of lake 1 at 72 h. The head
  difference of 3.0×10⁻⁶ m over all cells is this remaining transient. At the save time (6 h) the level of lake 2 is
  rising by about 0.22 m per hour, so the restart carries a state in the middle of the transient.
- **Transient of the first forcing**: `dam_gw` sets the groundwater head of the cells beneath a lake to the lake level in
  the first step, so a large volume of water moves between the lake and the ground in that step (the initial filling of
  the users guide). Lake 1 of configuration 2 gives 2520 m³ (1.2 m of lake level) to the ground, and lake 3, whose level of
  10.5 m is below the initial water table of 12 m, receives 1260 m³ (0.3 m) from the ground. Lake 1 of configuration 1 is
  level-held, so its level does not change and that volume is only recorded as Qgw.
- **Water of the source**: the water of the source of configuration 1 remains at the end of the step in which it is added
  as water depth in the edge cell of lake 3 (0.02 m; h_max of Log.txt), and lake 3 absorbs it at the start of the next
  step (the Qin of the lake lags by one step). The source is constant, so Qin in the record rows is 0.2000 m³/s in every
  row with t > 0.
- **Change of the total water**: S_total of configuration 2 changes only in rows where the last printed digit of Log.txt
  (10⁻¹⁴ m) moves by 1 (a difference of −9.8×10⁻¹⁵ m in the values read), a thousandth of the tolerance.
- Unfavourable point (1): the agreement of the groundwater head in criterion 3 (6.6×10⁻⁷ m) holds because, over a flat
  aquifer base, the flux of the difference equations has the same form as the Dupuit flux; it does not measure the
  spatial discretization error of the lateral flow (see [test/gwmound](../../gwmound/en/README.md) and
  [test/gwlateral](../../gwlateral/en/README.md) for that). What this case checks is the forcing by the lake level and the
  accounting of the water passed between the lakes and the ground.
- Unfavourable point (2): criterion 3 depends on the reassignment of the conductance along walls (`f_gw_opening = 1`, the
  default). With `f_gw_opening = 0`, the conductance of the 2 rows along the edges is 0.833 of the interior, the seepage is
  0.9300 m³/s (1.6 % below the solution), and Qgw of lakes 1 and 3 fails criterion 3. The level of lake 2 (15.2971 m) and
  the shape of the groundwater head (within 8.8×10⁻⁷ m of the parabola) do not change (the conductance is smaller by the
  same factor in every column). This run is not in Run.sh (developer.md §22.1).
- Unfavourable point (3): in the first row (6 h) of the lake records of the restarted run, the rate columns are 0 (the rule
  for the first row of a record), and the Runge column of the 6-h row of Log.txt is also 0.0 %. They differ from the rows of
  the straight run at the same time, so criterion 5 compares only the rows after 6 h.

## Limitations

- **Lakes with a level above the ground surface**: the groundwater head of `dam_gw` is capped at the ground surface and does
  not represent the pressure of the lake depth. In an ordinary lake, whose bed is below the water surface, the head beneath
  the lake is the elevation of the lake bed (the ground surface of the cell), not the lake level. This case puts the lake
  levels below the ground surface, so the capped range is not compared with an analytical solution. A way to represent the
  pressure of the water depth will be considered when the need arises (stage (ii) of
  [lake_plan.md](../../../docs/lake_plan.md) §7, in Japanese).
- **A lake running dry**: when the water to be given to the ground exceeds the storage of the lake, the forcing is weakened
  in proportion (until the lake runs dry). Every lake in this case keeps water (at least 4783 m³ in lake 1 of
  configuration 2), so this limit does not act.
- **Lakes and releases not covered**: pass-through lakes and additional release works (`dam_lake`) cannot have `dam_gw`
  and are not covered here (the save and restart of additional release works is in
  [test/damops](../../damops/en/README.md)). No lake releases water in this setup; the release rules are checked in
  test/damops.
- **Vertical exchange**: `f_gwvertical = 0` switches off the vertical exchange between the surface water and the groundwater.
  The source water that lake 3 absorbs does not enter the ground. Runs that use infiltration or exfiltration at the
  lake-surface cells together with the forcing are not checked.
- **Flow within a lake**: a lake is a bucket that collects the water of its surface cells, and the flow within the lake and
  the slope of its surface are not represented. Each lake has one level.
- **Shape of the lakes**: the lakes are strips across the whole north–south extent, and the flow is one-dimensional. Lakes
  with oblique or curved shores and two-dimensional flow around the ends of a lake are not compared with an analytical
  solution.

## How to run

```
make
./Run.sh            # serial (about 15 s for the five runs)
./Run_MPI.sh 2      # MPI (N ranks, default 2; N ≤ 10 because there are 21 rows)
python3 Fig.py      # draws Figures 1–3 in figs/ (python3 Fig.py en draws the English versions in en/figs/)
```

There is no reference; pass or fail is decided by the byte comparisons of criteria 1 and 6 and the checks of
`Check_lake.py` (the exit code of Run.sh and Run_MPI.sh). In `Run_MPI.sh` the strip boundaries cut the three lakes and the
aquifer from north to south. CI runs the serial and MPI (np = 2) versions on every push. The MPI job of CI has no serial
results, so criterion 6 there is the comparison with the results on 1 rank. `Check_lake.py` and `make_input.py` run on
the CI runners, so they are written with the standard library only.

| File | Contents |
|---|---|
| `make_input.py` | Writes the raster of lake numbers and the lists of cells (`data_lake/`) and the derived settings (`wrk_param_*.txt`). Called at the start of Run.sh and Run_MPI.sh |
| `param_chain.txt` | Configuration 1 (level-held, storage and level-held lakes, and the source) |
| `param_closed.txt` | Configuration 2 (all three are storage lakes; closed system) |
| `Run.sh`, `Run_MPI.sh` | Input generation, the five runs, byte comparisons of criteria 1 and 6, checks |
| `Check_lake.py` | Criteria 2–5 (`chain`, `closed`, `restart`); also computes the Dupuit solution and the common level |
| `Fig.py` | Figures 1–3 (drawn with the same reading and solutions as the checks) |
| `result_chain/`, `result_list/`, `result_rt1/`, `result_rt2/`, `result_closed/` | Results of the five runs (lake records `dams/`, maps, FILENUMBER.csv, Log.txt) |
| `*_serial/`, `wrk_save_rt/` | Copies of the serial results that Run.sh leaves (for the comparison in Run_MPI.sh), and the saved state |

## Related documents

- Dams and lakes in [Internal hydraulic structures](../../../docs/en/users_guide/structure.md#dams-and-lakes-list_struct_dam) —
  the three ways to give lake surfaces (`fn_dam_map`), level-held lakes, the linear HV (`dam_hmin`), and
  [Forcing the groundwater head to the lake level](../../../docs/en/users_guide/structure.md#forcing-the-groundwater-head-to-the-lake-level-dam_gw)
- [Lateral flow in the groundwater chapter](../../../docs/en/users_guide/gwflow.md#lateral-flow-f_gwlateral1-list_gwflow_lateral)
  and [groundwater models §4](../../../docs/en/users_guide/gwflow_models.md#4-lateral-flow-f_gwlateral--1) — equations of the lateral
  flow, the stability limit, `f_gw_opening`
- [Suspend and restart](../../../docs/en/users_guide/restart.md)
- developer.md §22 (generalization to dams and lakes; §22.1 is this case), [lake_plan.md](../../../docs/lake_plan.md)
  (in Japanese)
- [test/damops](../../damops/en/README.md) (operating rules, additional release works, and their save and restart),
  [test/gwmound](../../gwmound/en/README.md) (a mound of the lateral flow), [test/gwlateral](../../gwlateral/en/README.md)
  (isotropy of the lateral flow and the conductance along walls)

## References

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York. (Steady flow in an unconfined aquifer under the Dupuit assumption; the formulas are derived in this README)
