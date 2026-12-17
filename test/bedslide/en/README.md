# test/bedslide — moving bed layer (f_bedslide): analytic Voellmy speed, slope → lake plunge, hand-over from the mixture

> English mirror of test/bedslide/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A test of the moving bed layer for landslide tsunamis (`f_bedslide = 1` in `&list_geomorph`: the slide mass is carried
inside the ground elevation $`z`$ as an inertialess Voellmy layer $`h_b`$ that runs down under the water, and the rise and
fall of $`z`$ moves the water surface) with four configurations. The speed of a layer placed over a whole uniform slope is
compared with the analytic Voellmy value (on a grid-aligned slope and on a slope rotated by 45°); the plunge from a slope
into a lake and the hand-over from the debris-flow mixture are judged by conservation laws and by whether the mass reaches
the lake bed and raises waves. There is no comparison with a reference; `Check_bedslide.py` decides pass or fail. The
equations are in §5 of [debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) and the
settings in "Moving bed layer / landslide tsunami" of [sediment and landform change](../../../docs/en/users_guide/geomorph.md).

The speed of the interior cells matches the analytic 7.746 m/s to the printed digits on the grid-aligned slope and within
−0.14 % at 45°. The speed from the volume past a section is −2.9 % on the grid-aligned slope (the same as the −2.93 %
expected from the deficit of the wall rows) and −7.4 % at 45° (tolerance 10 %). From the slope into the lake, the layer
deposits 5.19 m on the flat lake bed, and the ledger sums close to 8.9e−12 m·cell or less. With the hand-over, 90.7 % of the
19,110 m³ released becomes the bed layer and deposits 5.07 m on the lake bed; without it (mixture only), the mass stays
within 30 m of the shoreline at 60 s.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: the grid-aligned slope and section of configuration 1, the slope rotated by 45° of configuration 2, and the profile and plan of the slope → lake of configurations 3 and 4](figs/setup.webp)

**Figure 1** Setup. (a) Configuration 1: a layer of thickness D = 1 m is placed over the whole of a uniform slope with
tanθ = 0.4 (100 m × 20 m) and set moving at t = 0. bench (2) looks at the speed of the 100 cells in the box, and bench (3) at
the volume that has passed downstream of the section x = 55 m. (b) Configuration 2: the same slope and layer rotated by 45°
against the grid (descending to the south-east). The check uses the 79 hatched cells and the section u = 45 m. (c)(d)
Configurations 3 and 4: the slide mass on the slope (19,110 m³) enters the lake at the shoreline x = 200 m and runs down the
underwater slope; the question is whether it reaches the flat lake bed (z = −40 m) at x ≥ 300 m. All four sides are walls.

| Item | Configurations 1 and 2 | Configurations 3, 4 and control |
|---|---|---|
| Domain and grid | 1: 100 m × 20 m, 2: 60 m × 60 m; Δx = 1 m | 600 m × 200 m, Δx = 5 m (120 × 40) |
| Terrain | Uniform slope with tanθ = 0.4; 1 descends along x, 2 to the south-east (`zbench.txt`, `zrot.txt`) | For x < 200 m a slope with tanθ = 0.4, continuing under water at the same gradient to the lake bed at −40 m at x = 300 m, flat beyond (`z.txt`) |
| Boundaries and initial state | Walls on all four sides; dry slope, soil layer sd0 = 3 m | Walls on all four sides (closed lake); still water at 0 m (`f_htype = 2`), soil layer sd0 = 12 m |
| Slide mass | D = 1 m everywhere (`dbbench.txt`, `dbrot.txt`), moves at t = 0 | Planar slide in x = 40–110 m, y = 70–130 m (slip plane slope 0.25, depth ≤ 10.1 m, thinned over 2 cells on each side; `db.txt`), t = 1 s |
| Bed layer | Voellmy μ = 0.1, ξ = 200 m/s², bulk density 2000 kg/m³, `bs_vstop` = 0.01 m/s | μ = 0.15, ξ = 500 m/s², 2000 kg/m³ (r = 0.5), `bs_vstop` = 0.05 m/s |
| Numerics | `bs_eps_s` = 0.02, `bs_cfl` = 0.4, `bs_diagratio` at its default 0.5858 | Same as left |
| Time | dt = 0.05 s, 1 s, output every 1 s | dt = 0.05 s, 60 s, output every 5 s (configuration 3) or 60 s (configuration 4 and the control) |

| Configuration | param | Contents | Checks (`Check_bedslide.py`) |
|---|---|---|---|
| 1 | `param_bench.txt` | Layer over the whole grid-aligned slope | `bench`: (1) ledger, (2) interior speed, (3) volume past the section |
| 2 | `param_rot.txt` | Layer over the whole slope rotated by 45° | `bench`: the same three items |
| 3 | `param.txt` | The slide mass is set moving as the bed layer at t = 1 s (`fn_bsinit`) | `tsunami`: (1) ledger, (2) water volume, (3) deposit on the lake bed, (4) waves, (5) release ledger |
| 4 | `param_plunge.txt` | On land the debris-flow mixture (`f_debris = 1`, Voellmy μ = 0.15, ξ = 500, mobilized at t = 1 s by `fn_dbinit`, porosity 0.4, pseudo pore water `db_relsat` = 0.2). Handed over to the bed layer in cells with a still-water depth of 2 m or more (`bs_hplunge = 2`, `f_bsplunge = 1`, `f_bsvplunge = 1`, `bs_tstop = 10`) | `plunge`: (1) solid ledger, (2) water ledger, (3) hand-over and deposit on the lake bed |
| Control | `param_mix.txt` | The same mixture as configuration 4 without the bed layer (`f_bedslide = 0`) | `plunge`: (1), (2), (4) does not reach the lake bed |

The layer covers the whole domain because, with a finite band, the following material cannot climb the step between the
deposit and the hollow left behind and jams (a property of inertialess flow driven by the surface gradient; note in
`make_init.py`). Slip surfaces are given, as in configurations 3 and 4, as planes that emerge at the ground at the lower end.

## Theory

**Inertialess Voellmy bed layer.** From the horizontal gradient of the pressure $`p = \rho_w g h + \rho_s g (z - \zeta)`$ at
elevation $`\zeta`$ inside the layer, the driving force per unit mass is $`-g\nabla(z + r h)`$. Taking this as the driving
head $`\Phi`$, the layer moves on the spot at the speed at which it balances basal friction and turbulent resistance (the
Voellmy law[^voellmy55] written with the horizontal gradient and the vertical thickness).

```math
\Phi = z + r\,h,\qquad r = \frac{\rho_w}{\rho_s},\qquad b = 1 - r\,w,\qquad w = \min\!\left(1,\ \frac{h}{h_b}\right),\qquad s_y = S_c - \mu\,b
```

```math
V = \begin{cases} 0 & (s_y \le 0) \\ \sqrt{\xi\,h_b\,\varepsilon_S}\;s_y/\varepsilon_S & (0 < s_y < \varepsilon_S) \\ \sqrt{\xi\,h_b\,s_y} & (s_y \ge \varepsilon_S) \end{cases}
\qquad
q_k = h_b\,V\,\frac{\Delta\Phi_k/\Delta s_k}{S_c}\,L_k
```

The speed is fixed once from the steepest gradient $`S_c`$ of the cell and distributed to the downhill edges of the eight
directions as "projected speed × passage width", as in the ENC core. When the layer moves, $`z`$ and $`s_d`$ of the sender
and the receiver change by the same amount (the bedrock surface $`z - s_d`$ is unchanged) and the water depth $`h`$ is kept,
so the water surface $`z + h`$ moves (a moving-seabed tsunami source[^tinti06][^harbitz06]). The formulation of the layer
(one layer, no inertia, buoyancy factor $`b`$) is ENCflow's own simplification (docs/landslide_tsunami_plan.md §4). Under a
flat water surface $`\nabla\Phi = (1-r)\nabla z`$ and $`b = 1 - r`$, so the onset gradient is $`\mu`$ as on land and the
speed is $`\sqrt{1-r}`$ times that on land (0.71 times for r = 0.5).

**Analytic value on a uniform slope (configurations 1 and 2).** On a dry slope $`\Phi = z`$ and $`b = 1`$, and the steepest
gradient is $`S_c = \tan\theta`$ both grid-aligned and at 45° (at 45° it is the gradient to the diagonal neighbour). The
interior of a uniform layer of thickness $`D`$ translates at speed $`V`$ without changing its thickness, and the volume
passing a section of length $`L`$ in time $`t`$ is $`D V L t`$.

```math
V = \sqrt{\xi\,D\,(\tan\theta - \mu)} = \sqrt{200 \times 1 \times (0.4 - 0.1)} = 7.746\ \mathrm{m/s}
```

**Deficit of the wall rows (configuration 1).** In grid-aligned flow, $`1 - d`$ of a cell's outflow goes through the edge
straight downstream and $`d/2`$ through each of the two diagonal edges ($`d`$ = `bs_diagratio`). A row next to a wall
parallel to the flow lacks the diagonal partner on the wall side, so its outflow drops to $`1 - d/2`$ (the inflow drops by the
same amount, so the thickness stays uniform), and the volume past the section is the following fraction (ENCflow's own
estimate; developer.md §61.2).

```math
\frac{v_{sec}}{V} = \frac{(n_y - 2) + 2\,(1 - d/2)}{n_y} = 1 - \frac{d}{n_y} = 1 - \frac{0.5858}{20} = 0.9707
```

In configuration 2 the walls lie at 45° to the flow; the cells along them lack diagonal partners and pass less, so a band in
which thickness and surface gradient change spreads about 20 cells inward in 1 s (developer.md §61.2). The section also cuts
the cells in a staircase, so there is no formula for the expected volume past the section. With the eight-direction
distribution, the total outflow on a uniform gradient is $`h_b V \Delta y`$ grid-aligned and $`h_b V \Delta x`$ at 45°, both
giving a flux of $`h_b V`$ per unit width in the flow direction. Setting the total outflow by the projected width would
transport √2 times too much at 45° (the error configuration 2 catches).

**Slope → lake and hand-over (configurations 3 and 4).** There is no analytic solution. What is compared is the
conservation laws and whether the mass reaches the lake bed and raises waves. The bed layer only moves inside $`z`$ and
$`s_d`$ and does not change $`h`$. The mixture of configuration 4 puts the solid $`h_s = (1-\lambda)D`$ and pseudo pore water
$`\lambda s_r D`$ into the flow at mobilization, returns $`h_s/(1-\lambda)`$ to the ground when it stops, and at the
hand-over moves $`h_s`$ into the bed layer as the bulk $`h_s/(1-\lambda)`$ (with `f_dbwet = 0`, $`h`$ is not changed).

The three on the left below are the conservation laws of configuration 3, the two on the right those of configuration 4 and
the control.

```math
\sum (z - z_0) = 0,\qquad \sum (s_d - s_{d0}) = 0,\qquad \sum h = \sum h_0;\qquad
\sum h_s + (1-\lambda)\sum (z - z_0) = 0,\qquad \sum h - \sum h_0 = \lambda\,s_r \sum D
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`z,\ z_0`$ | Ground elevation (including the moving layer), its initial value | m |
| $`s_d,\ s_{d0}`$ | Soil-layer thickness (including the layer), its initial value | m |
| $`h_b`$ | Thickness of the moving bed layer (bulk, including pores; output Hb) | m |
| $`h,\ h_0`$ | Water depth, its initial value | m |
| $`\rho_w,\ \rho_s`$ | Water density 1000, bulk density of the slide mass (`bs_rho`) | kg/m³ |
| $`r`$ | Buoyancy ratio $`\rho_w/\rho_s`$ | — |
| $`w,\ b`$ | Submerged fraction, buoyancy factor | — |
| $`S_c`$ | Steepest 8-neighbour gradient of $`\Phi`$ (divided by the horizontal distance) | — |
| $`\mu,\ \xi`$ | Voellmy friction coefficient (`bs_mu`), turbulence coefficient (`bs_xi`) | —, m/s² |
| $`\varepsilon_S`$ | Width over which the speed is linearized near onset (`bs_eps_s`) | — |
| $`V`$ | Speed of the bed layer (output Vb) | m/s |
| $`\Delta\Phi_k,\ \Delta s_k,\ L_k`$ | Difference of $`\Phi`$ to the neighbour in direction $`k`$, centre distance, passage width | m |
| $`d,\ n_y`$ | Diagonal distribution ratio (`bs_diagratio` = 0.5858), number of rows across the section (20) | — |
| $`D`$ | Release depth (initial thickness of the layer) | m |
| $`\lambda,\ s_r`$ | Porosity (`fluv_porosity` = 0.4), saturation of the pseudo pore water (`db_relsat` = 0.2) | — |
| $`h_s`$ | Solid thickness of the mixture | m |

## Pass criteria

`Run.sh` calls `Check_bedslide.py` with the arguments `bench`, `tsunami` and `plunge`, and exits with code 1 if any of them
fails (the numbers are those of its output). The ledgers and the deposits of configuration 4 and the control are read from
the double-precision save, the rest from the last distribution output. Sums run over all cells, in m·cell.

**bench (1) and tsunami (1) ledger** (`state.dat` of save_bench, save_rot and save; $`s_{d0}`$ is 3 m and 12 m):

```math
\left|\sum (z - z_0)\right| < 10^{-9},\qquad \left|\sum (s_d - s_{d0})\right| < 10^{-9},\qquad \max \bigl\lvert (z - s_d) - (z_0 - s_{d0}) \bigr\rvert < 10^{-9}
```

**bench (2) interior speed** (`Vb0001.txt` at t = 1 s). Cells at least 5 cells (configuration 1) or 25 cells
(configuration 2) away from the walls and near the section (45 ≤ x ≤ 55 m for configuration 1, 40 ≤ u ≤ 50 m for
configuration 2), with $`u = (x + y)/\sqrt{2}`$ and $`y`$ measured southward from the northern edge.

```math
\frac{\max \lvert V_b - V \rvert}{V} < 0.005
```

**bench (3) volume past the section.** The sum of $`z - z_0`$ over the cells downstream (ds) of the section (x = 55 m for
configuration 1, u = 45 m for configuration 2; Δx = Δy = 1 m), divided by the layer thickness, the section length $`L`$
(20 m, 79.7 m) and the time $`t`$ = 1 s:

```math
v_{sec} = \frac{\sum_{\mathrm{ds}} (z - z_0)\,\Delta x\,\Delta y}{D\,L\,t},\qquad \frac{\lvert v_{sec} - V \rvert}{V} < 0.10
```

**tsunami (2) water volume**, from the sums of the output H0000 and the last H output (60 s):

```math
\left|\sum h - \sum h_0\right| < 10^{-6}\sum h_0
```

**tsunami (3) and (4) underwater run and waves.** The rise of the ground on the flat lake bed (x ≥ 300 m) and the maximum
water level $`e`$ over the wet cells ($`h`$ > 0.01 m). The water level is searched over all output times (13 outputs
every 5 s from 0 to 60 s; `dt_file` = 5).

```math
\max_{x \ge 300\ \mathrm{m}} (z - z_0) > 0.05\ \mathrm{m},\qquad \max_{t}\ \max_{x \ge 300\ \mathrm{m},\ h > 0.01\ \mathrm{m}} e > 0.2\ \mathrm{m}
```

**tsunami (5) release ledger.** The released $`V_{rel}`$, stopped $`V_{stop}`$ and still-moving $`V_{move}`$ volumes in the
last line of `Screen_tsunami.log`, and the volume of `db.txt`, $`V_D = \sum D\,\Delta x\,\Delta y`$ (the screen prints five
digits, so the comparison is relative 2e−4):

```math
\lvert V_{rel} - V_D \rvert < 2\times10^{-4}\,V_D,\qquad \lvert V_{rel} - V_{stop} - V_{move} \rvert < 2\times10^{-4}\,V_D
```

**plunge (1) and (2) solid and water ledgers** (save_plunge, save_mix; $`s_{d0}`$ = 12 m, $`h_0 = \max(-z_0, 0)`$):

```math
\left|\sum h_s + (1-\lambda)\sum (z - z_0)\right| < 10^{-9},\qquad \max \bigl\lvert (z - s_d) - (z_0 - s_{d0}) \bigr\rvert < 10^{-9},\qquad \left|\sum h - \sum h_0 - \lambda s_r \sum D\right| < 10^{-6}
```

**plunge (3) and (4) hand-over and control.** The hand-over volume $`V_{pl}`$ in `Screen_plunge.log` and the rise of the
ground on the flat lake bed ($`z`$ of the save). (3) is the two on the left for configuration 4, (4) the one on the right for
the control.

```math
0 < V_{pl} \le 1.001\,V_D,\qquad \max_{x \ge 300\ \mathrm{m}} (z - z_0) > 0.05\ \mathrm{m};\qquad \max_{x \ge 300\ \mathrm{m}} (z - z_0) < 0.05\ \mathrm{m}
```

## Results

![Results: speed of the bed layer in configurations 1 and 2, and the interior speed and section volume against the analytic value](figs/bench.webp)

**Figure 2** Configurations 1 and 2. (a)(b) Speed at t = 1 s. At the upstream end the layer thins and slows; in front of
the downstream wall it piles up and stops. At 45° the same happens at the corners, and a band of changed speed spreads
along the walls at 45° to the flow. (c) Deviation of the speed of the cells in the check window from the analytic value
(grey: tolerance ±0.5 %). (d) Speed from the volume past the section (grey: tolerance ±10 %; dotted: the expectation with
the wall-row deficit).

| Check (`bench`) | Configuration 1 (grid-aligned) | Configuration 2 (45°) | Tolerance |
|---|---|---|---|
| (1) Σ(z − z0), Σ(sd − sd0), max Δ(z − sd) | −1.69e−12, 2.15e−12, 3.27e−13 | −1.63e−13, 1.16e−12, 3.20e−13 | 1e−9 |
| (2) Interior Vb | 7.7460 to 7.7460 m/s (100 cells, 0.00 %) | 7.7355 to 7.7458 m/s (79 cells, −0.14 %) | 0.5 % |
| (3) Section passage speed | 150.38 m³ / 20 m → 7.519 m/s (−2.93 %) | 571.85 m³ / 79.7 m → 7.175 m/s (−7.38 %) | 10 % |

- The section passage speed of configuration 1 equals, to the three printed digits, the 7.519 m/s expected from the
  wall-row deficit. The interior rows are within 0.5 % of the analytic speed for x = 25.5–87.5 m: the thinning from the
  upstream end has reached about 25 m in 1 s and the pile-up at the downstream wall about 12 m, neither reaching the section
  or the check window (values computed from `result_bench/Vb0001.txt`).
- The section passage speed of configuration 2 is −7.4 %, a margin of 2.6 points to the 10 % tolerance, the smallest in this
  case. The sharper check is the interior speed (−0.14 %). The 4.6 % difference of the passage speeds between 45° and
  grid-aligned is printed for reference only and not checked.

![Results: profile, terrain change and water level of configuration 3](figs/tsunami.webp)

**Figure 3** Configuration 3 (at 60 s except the blue line in (c)). (a) Profile of the centre row. The slide mass enters
the lake, runs down the underwater slope and deposits at the entrance of the flat lake bed. Even at 60 s a layer a few cm
thick is still flowing down the slope. (b) Terrain change. (c) Water level, maximum over the rows at each x (blue: maximum
over the 13 outputs; orange: 60 s). The dot is the value of check (4). (d) Change of the water level in the cells that were
wet from the start.

| Check (`tsunami`) | Value | Tolerance |
|---|---|---|
| (1) Σ(z − z0), Σ(sd − sd0), max Δ(z − sd) | −8.81e−12, −7.10e−12, 8.31e−13 | 1e−9 |
| (2) Σh − Σh0 | 2.70e−3 m·cell (2.4e−8 of Σh0 = 112,000) | relative 1e−6 |
| (3) max(z − z0) on the flat lake bed | 5.189 m (x = 302.5 m) | > 0.05 m |
| (4) Maximum water level on the flat lake bed | 1.934 m (30 s, far wall x = 597.5 m) | > 0.2 m |
| (5) Release ledger | released 19,110.0 (given 19,110.0) = stopped 16,678.0 + moving 2,432.5 m³ | relative 2e−4 |

- The deposit front ($`z - z_0`$ > 0.05 m) is at x = 332.5 m, and the deposit on the flat lake bed is 10,222 m³. In the
  centre row, the 2,432 m³ still moving is a layer 0.001–0.12 m thick left on the slope and a part up to 0.5 m thick in front
  of the deposit (computed from Z and Hb in `result/`).
- Over the 13 outputs, the maxima of quantities outside the checks are a rise of 2.83 m of the water level in cells wet
  from the start, at the corner of the shoreline and a side wall (x = 202.5 m, 55 s), and a water level of 3.92 m on the
  dry slope near a side wall (x = 197.5 m, 2.90 m deep, 55 s). At 60 s they are 0.98 m (x = 207.5 m) and 3.16 m (0.16 m
  deep). These are not checked.

Running configuration 4 and the control with only the output interval changed to 5 s as well (a computation not in Run.sh:
`dt_file` set to 5 in param_plunge.txt and param_mix.txt; the computation does not change and the 60 s values are the same as
in Run.sh), the maximum over the period of the quantity of check (4) is 2.8–4.2 times the 60 s value.

| Maximum water level (outputs every 5 s) | Configuration 3 | Configuration 4 | Control |
|---|---|---|---|
| Flat lake bed, maximum over the 13 outputs (the quantity of check (4)) | 1.934 m (30 s, far wall x = 597.5 m) | 1.695 m (40 s) | 0.883 m (40 s) |
| Flat lake bed, 60 s | 0.561 m | 0.404 m | 0.311 m |
| First wave in the two centre rows, x = 250–350 m | 1.56 m (10 s) | 1.20 m (20 s) | 1.14 m (20 s) |

![Results: comparison of the deposits of configurations 3 and 4 and the control](figs/plunge.webp)

**Figure 4** Deposits at 60 s. (a) Maximum rise of the ground over the rows at each x (the quantity of tsunami (3) and
plunge (3)(4); dotted: threshold 0.05 m). (b) Change of the bulk solid summed across the domain (the solid $`h_s`$ of the
mixture still in the flow is added as bulk; the negative part in the source area is the same for all three). (c)(d)
Distributions for configuration 4 and the control.

| Check (`plunge`) | Configuration 4 | Control | Tolerance |
|---|---|---|---|
| (1) Solid ledger, max Δ(z − sd) | −3.38e−12, 1.08e−12 | −5.12e−13, 5.76e−13 | 1e−9 |
| (2) Water ledger | 1.85e−12 m·cell | 1.85e−12 m·cell | 1e−6 |
| (3) Hand-over volume | 17,333 m³ (90.7 % of the released bulk 19,110 m³) | — | > 0, ≤ 1.001 V_D |
| (3) and (4) max(z − z0) on the flat lake bed | 5.065 m | 0.000 m | > 0.05 m / < 0.05 m |

- At the hand-over the volume-weighted mean speed of the mixture is 2.85 m/s and that of the bed layer it becomes is
  7.27 m/s (`Screen_plunge.log`). With `f_bsvplunge = 1` the mixture is handed over only after it has become slower than the
  terminal speed of the layer, so the hand-over never slows it down (developer.md §61.8).
- In configuration 4 at 60 s, 1,566 m³ (bulk) of solid is still mixture at the shoreline (x ≤ 202.5 m) and 161 m³ is
  deposited on land. In the control, 15,989 m³ (bulk) is still mixture at 60 s within 30 m of the shoreline
  (x ≤ 227.5 m), and the deposit front is also at x = 227.5 m (computed from $`h_s`$ of save_plunge and save_mix and from Z in
  result). The control is judged at 60 s.
- The sub-cycles of the bed layer number 2,653, 4,697, 16,322 and 21,155 for configurations 1–4 ("bedslide subcycles total" on the screen; developer.md §61.10).

## Limitations

- The layer has no inertia and moves at the terminal speed right after release (the 10–20 s of acceleration are skipped).
  Water drag and added mass are included in ξ, and the waves are solved with the hydrostatic shallow-water equations, so
  there is no dispersion. Near-field waves are biased high for submarine slides released under water and low for fast
  entries from land ("Properties to be aware of" in [sediment and landform change](../../../docs/en/users_guide/geomorph.md)). No
  comparison with experiments or real events is made.
- The terminal speed of the layer is written with the horizontal gradient and the vertical thickness, and
  `f_gravity_correction` does not act on it. It is $`1/\cos^2\theta`$ times the slope-parallel form (the form of RAMMS),
  1.16 times at a gradient of 0.4, and μ and ξ are values calibrated in this form (developer.md §101).
- Configurations 3 and 4 have no analytic solution; tsunami (3)(4) and plunge (3)(4) only test with one-sided thresholds
  whether the mass arrives and waves are raised, and do not check the accuracy of the deposit volume or the wave height. The
  waves are searched only at the output times every 5 s, so a maximum between outputs is missed. The change of the wave height
  with the time step and the restart round trip are not in Run.sh either.
- bench (3) on the volume past the section is a coarse check that catches a √2 error; the sharp check is the interior speed
  in bench (2). The eight-direction distribution creates bands of reduced passage along walls, so when measuring the volume
  past a section in a narrow idealized channel, mind the positions of the section and the walls.
- The Bingham type (`f_bsres = 2`) is reserved and not covered here. The resistance law and entrainment of the mixture are
  checked in [test/dbslope](../../dbslope/en/README.md) and [test/avalanche](../../avalanche/en/README.md). The non-hydrostatic
  moving bottom is in [test/nhbottom](../../nhbottom/en/README.md).

## How to run

```bash
make
./Run.sh          # makes the inputs; configs 1, 2 → Check bench, config 3 → Check tsunami, config 4 and control → Check plunge (about 1 min or less on 1 thread)
./Run_MPI.sh 2    # runs the same five with MPI (N ranks, default 2), applies the same checks and compares the saves with the serial save_*_serial
python3 Fig.py    # figures in figs/ (python3 Fig.py en writes the English versions to en/figs/)
```

Pass or fail is decided by the three checks of `Check_bedslide.py`; there is no comparison with a reference. `Run.sh`
copies the saves (configurations 1–4) to `save_*_serial`. `Run_MPI.sh` compares `state.dat` and `geomorph_bedslide.dat` of
configurations 1–4 with `save_*_serial` using `cmp`. In the default build a difference fails the run; in a
`make OPT=fast` build it only warns, because -Ofast builds can differ by fast-math (developer.md §28.5, §172.2).

| File | Contents |
|---|---|
| `param_bench.txt`, `param_rot.txt` | Configurations 1 and 2 |
| `param.txt` | Configuration 3 |
| `param_plunge.txt`, `param_mix.txt` | Configuration 4 and the control |
| `make_init.py` | Makes the terrain and release-depth inputs (`zbench`, `dbbench`, `zrot`, `dbrot`, `z`, `db`; constants paired with the check) |
| `Check_bedslide.py` | Checks (`bench`, `tsunami`, `plunge`) |
| `Run.sh`, `Run_MPI.sh` | Running (serial, MPI) |
| `Fig.py` | Figures (setup.webp, bench.webp, tsunami.webp, plunge.webp) |
| `result_bench/`, `result_rot/`, `result/`, `result_plunge/`, `result_mix/` | Distribution outputs (Vb, Hb, Z, Sd, H, E) |
| `save*/` | State (`state.dat`) and the private file of the bed layer (`geomorph_bedslide.dat`) |
| `Screen*.log` | Screen output (the checks read the release and hand-over ledger lines) |

## Related documents

- [Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) §5 — equations of the layer (driving head, buoyancy, speed, distribution) and the basis of the defaults
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — "Moving bed layer / landslide tsunami": settings, how to give the slip surface, properties to be aware of, hand-over from the mixture
- [Choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) — `bs_diagratio`
- [docs/landslide_tsunami_plan.md](../../../docs/landslide_tsunami_plan.md) (in Japanese) — design (§4 formulation, §4.7 hand-over, §6 verification plan)
- developer.md §61 — decisions on the moving bed layer (§61.1), properties found by the tests (§61.2), hand-over (§61.5–§61.8), sub-cycles (§61.10)
- developer.md §101 — the terminal speed of the layer stays in the horizontal form
- [examples/landslide_tsunami](../../../examples/landslide_tsunami/en/README.md) — comparison of debris avalanche, hand-over, mixture only and submarine slide
- [test/nhbottom](../../nhbottom/en/README.md) — acceleration term of the moving bottom in the non-hydrostatic model

## References

[^voellmy55]: Voellmy, A. (1955): Über die Zerstörungskraft von Lawinen. *Schweizerische Bauzeitung*, 73, 159–165, 212–217, 246–249, 280–285.
[^tinti06]: Tinti, S., Pagnoni, G. and Zaniboni, F. (2006): The landslides and tsunamis of the 30th of December 2002 in Stromboli analysed through numerical simulations. *Bull. Volcanol.*, 68, 462–479.
[^harbitz06]: Harbitz, C. B., Løvholt, F., Pedersen, G. and Masson, D. G. (2006): Mechanisms of tsunami generation by submarine landslides: a short review. *Norw. J. Geol.*, 86, 255–264.
