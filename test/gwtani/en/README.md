# test/gwtani — Tani-type scenario: groundwater on a steep slope with a thin soil layer

> English mirror of test/gwtani/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A scenario check that compares the combination of vertical infiltration (Green-Ampt) and lateral groundwater flow (nonlinear
Boussinesq, `f_gwlateral = 1`) on a steep slope under constant rain with the predictions of kinematic groundwater flow on a
slope. It confirms that the mechanism Tani (1997) inferred from observations on a steep forested hillslope with a thin soil
layer[^tani97] — the distribution of the soil depth sets the vertical arrival time at each point, and the places with thin
soil saturate first and control the timing of the runoff — appears without any dedicated code. With a uniform soil depth the
extent that saturates is set by the balance between the upslope contributing recharge and the lateral transmissivity (lateral
flow dominates; TOPMODEL-like); with a soil that thins downslope, saturation spreads up from the toe in the order of the
vertical arrival times (vertical infiltration dominates). The settings are in the [groundwater chapter](../../../docs/en/users_guide/gwflow.md)
and the equations in [groundwater models explained](../../../docs/en/users_guide/gwflow_models.md) §3 and §4.

The judged cells saturate within 2.3 % of the vertical arrival time, the steady water table agrees with the prediction within
0.1 %, and the cells that saturate match the prediction in all four configurations. With lateral flow in layer 2 only, the same
prediction holds within 0.1 % (the transfer of blocked diagonal shares also applies to layer 2), and a restart round trip with
lateral flow enabled is byte-identical. There is no reference; `Check_gwtani.py` decides pass or fail.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: long section of the slope, true scale and the edges of one cell](figs/setup.webp)

**Figure 1** Setup. (a) Long section. The bedrock plane (gradient 0.5) is drawn level and the soil depth is stretched. The
three lines are the ground surfaces (soil depth $`s_d`$) of the configurations. The north end is the divide, and a stream cell
(cell 41) lies below the slope. Layer 2 (cases 5 and R0–R2) reaches 3 m below the bedrock plane. (b) The slope at true scale:
it drops 100 m over 200 m. (c) Plan. The slope is a strip one cell wide, so the diagonal and east–west edges point out of
the domain and are blocked.

| Item | Value |
|---|---|
| Domain | 1 × 41 cells (Δx = Δy = 5 m). Cells 1–40 form the slope (200 m long; north end = divide), cell 41 is the stream |
| Bedrock and surface | The bedrock (bottom of the soil) is a plane of uniform gradient $`S_b`$ = 0.5. Surface = bedrock + soil depth $`s_d`$ |
| Stream cell | Its surface lies on the extension of the bedrock plane. Its 2 m soil is filled in the first step by an initial depth of 0.5 m (outlet of the groundwater) |
| Boundaries | Free surface outflow at the south edge (`f_bc_s = 1`). No lateral groundwater flux on all four sides |
| Rain | Constant r = 10 mm/h for 66.7 h (240000 s) |
| Infiltration | Green-Ampt, $`K_{sv}`$ = 3.6e6 mm/h (1 m/s), $`\psi_f`$ = 0. All rain infiltrates until the soil is saturated |
| Groundwater | Lateral conductivity K = 3600 mm/h (1e-3 m/s), specific yield $`s_y`$ = 0.2. `gw_diagratio` and `f_gw_opening` at their defaults (1/3, 1) |
| Roughness | n = 0.1 |
| Time | dt = 2 s. Groundwater updated every step (R0–R2: `dt_gwflow` = 10 s) |
| Output | Subsurface-storage distributions (bil, float32) every 600 s (R0–R2: 3000 s), Log every hour |

The stream cell is there because, if the toe of the slope were the edge of the domain (no lateral flux), water would pile up
at the toe and back up, and the lower cells would saturate earlier than the vertical arrival time. With the stream cell, the
groundwater of the lowest slope cell drains to the level of the bedrock plane (seepage face).

There are eight configurations (R0–R2 form one set).

| Case | Settings file | Soil depth $`s_d`$ | Other differences | Items judged |
|---|---|---|---|---|
| 1 | `param_uni_thin.txt` | 0.38 m uniform (thin) | — | 1, 2, 3 |
| 2 | `param_uni_thick.txt` | 2.0 m uniform (thick) | — | 1, 3, 4 |
| 3 | `param_thin_toe.txt` | thins linearly from 3.0 m at the divide to 0.3 m at the toe (Tani type; 2.97–0.33 m at the cell centres) | — | 1, 2, 3, 6 |
| 4 | `param_thin_toe_k2.txt` | as case 3 | K halved (1800 mm/h) | 1, 2, 3, 6 |
| 5 | `param_l2only.txt` | as case 2 | lateral flow in the soil switched off; only lateral flow in layer 2 (bottom 3 m below the bedrock, $`s_{y2}`$ = 0.2, $`K_2`$ = 3600 mm/h, infiltration capacity into layer 2 100 mm/h) | 5 |
| R0–R2 | `param_rt0.txt`, `rt1`, `rt2` | as case 3 | adds lateral flow in layer 2 ($`s_{y2}`$ = 0.05, $`K_2`$ = 360 mm/h, initial saturation 0.5), transport of water quality with the groundwater and `dt_gwflow` = 10 s. R0 is a straight run over 0–60000 s, R1 runs 0–30006 s and saves, R2 restores it and runs to 60000 s | 7 |

The split time of R1, 30006 s, falls in the middle of a `dt_gwflow` cycle (5 steps), which confirms that the step counter
continues after the restart.

## Theory

**Groundwater flow on the slope.** Lateral flow is Darcy flow driven by the difference in total head between cell
centres[^boussinesq04]. Cells $`i`$ are counted from the divide, and $`i+1`$ is the cell below.

```math
h_i = \frac{h_{g,i}}{s_y},
\qquad
H_i = z_{b,i} + h_i,
\qquad
q_{i+1/2} = K\,h_e\,\frac{H_i - H_{i+1}}{\Delta}\,\Delta
```

The interface saturated thickness $`h_e`$ is the mean of the two cells capped by the thickness of the upstream (higher-head)
cell. On this slope the bedrock drops $`S_b\Delta`$ = 2.5 m per cell, so the upstream side is always the upper cell $`i`$ and
$`h_e = h_i`$. The balance of the subsurface storage is

```math
s_y\,\frac{dh_i}{dt} = r + \frac{q_{i-1/2} - q_{i+1/2}}{\Delta^2},
\qquad
q_{i+1/2} = K\,h_i\,\bigl(S_b\,\Delta + h_i - h_{i+1}\bigr)
```

When the water-table gradient $`(h_{i+1} - h_i)/\Delta`$ is much smaller than the bedrock gradient, the discharge can be
approximated by $`K h S_b \Delta`$ (the kinematic approximation[^beven81]). The predictions below follow from the discrete
equations in this spirit; the derivation is this check's own.

**Early in the rain (vertical infiltration dominates).** If the saturated thickness does not vary in space, the inflow and
outflow of each cell balance, and the subsurface storage rises uniformly at the rate of the rain. The divide cell has no inflow
from above, so a change spreads downslope from there. It travels at the kinematic wave speed $`c`$, 2.5e-3 m/s (9 m/h) in
this check. A cell that fills before the change reaches it saturates at the vertical arrival time $`T_v`$.

```math
h_{g,i} = r\,t,
\qquad
c = \frac{K\,S_b}{s_y},
\qquad
T_v = \frac{s_d\,s_y}{r}
```

The infiltration capacity exceeds the rain, so $`T_v`$ is set by the rain intensity (when the rain exceeds the capacity it is
the $`T_v = s_d n_e / K_s`$ of §1 of the models page). $`T_v`$ does not depend on K.

**Steady state (lateral flow dominates).** At steady state the discharge through the lower edge of cell $`i`$ equals the total
rain $`r\,i\,\Delta^2`$ on cells 1 to $`i`$. Substituting $`h_i = g\,i\,\Delta`$ gives a quadratic equation in $`g`$.

```math
K\,g\,i\,\Delta\,(S_b - g)\,\Delta = r\,i\,\Delta^2
\quad\Longrightarrow\quad
g = \frac{S_b - \sqrt{S_b^2 - 4r/K}}{2}
```

With K = 1e-3 m/s, $`g`$ = 0.0056187; with K halved, 0.0113696. A correction for the water-table gradient of 1.1 % and 2.3 %
is added to the kinematic $`r/(K S_b)`$. Cells whose contributing recharge exceeds the lateral transmissivity
($`g\,i\,\Delta \ge s_d`$) saturate, and rain falling on them runs off over the surface.

**Which one controls.** Compare the time $`t_{ss}`$ at which cell $`i`$ reaches its steady state with $`T_v`$.

```math
t_{ss} = \frac{s_y\,g\,i\,\Delta}{r},
\qquad
\frac{t_{ss}}{T_v} = \frac{g\,i\,\Delta}{s_d}
```

A cell with $`t_{ss} > T_v`$ fills at $`T_v`$ before it reaches the steady state. With a uniform soil depth, all cells
downslope of the point where $`t_{ss} = T_v`$ saturate together at the same time $`T_v`$; with a soil that thins downslope,
saturation spreads up from the toe in the order of $`T_v(i)`$.

**When the steady output is taken.** Within a step the rain is added to the surface water, and then the groundwater is
computed in the order infiltration → lateral flow (the execution order of §1 of the models page). The lateral fluxes are set
from the state after infiltration (larger than the output by $`r\,\Delta t`$), and the output is the state after lateral flow.
At steady state the state after infiltration lies on the solution $`s_y g i \Delta`$ above, so the output storage is lower by
$`r\,\Delta t`$ = 5.6e-6 m.

```math
h_{g,i}^{\mathrm{out}} = s_y\,g\,i\,\Delta - r\,\Delta t,
\qquad
\frac{h_{g,i}^{\mathrm{out}}}{s_y\,g\,i\,\Delta} - 1 = -\frac{r\,\Delta t}{s_y\,g\,i\,\Delta}
```

This deviation is −9.9e-4 at the divide cell (−4.9e-4 with K halved, since $`g`$ doubles) and decreases downslope as
$`1/i`$. It is proportional to the time step.

**Lateral flow in layer 2 only (case 5).** The infiltration capacity into layer 2 (100 mm/h) exceeds the rain, so the rain
entering the soil moves entirely into layer 2 at every step. The same predictions (uniform rise early in the rain, steady
$`h_2 = g\,i\,\Delta`$) hold for the layer-2 storage $`h_{g2}`$. The slope is one cell wide and all its diagonal edges are
blocked (Figure 1 (c)). Without the transfer that gives the blocked diagonal width back to the axis edge
(`f_gw_opening = 1`), the axis passage width would be $`(1-d)\Delta`$ and the transmissivity $`1-d`$ times.

```math
g_{\mathrm{none}} = \frac{S_b - \sqrt{S_b^2 - 4r/\bigl((1-d)K\bigr)}}{2},
\qquad
\frac{g_{\mathrm{none}}}{g} = 1.509 \quad (d = 1/3)
```

If the transfer did not apply to layer 2, the steady saturated thickness would be 1.51 times. The transfer rule is ENCflow's
own (§4 of the models page).

**Restart round trip.** Lateral flow has no private state, and the transfer table is rebuilt at initialisation. Across a save
and restore, the results should be byte-identical to the straight run.

| Symbol | Meaning | Unit |
|---|---|---|
| $`r`$ | rain intensity (10 mm/h = 2.78e-6 m/s) | m/s |
| $`K`$ | lateral saturated conductivity (1e-3; case 4: 5e-4) | m/s |
| $`S_b`$ | bedrock gradient (0.5) | — |
| $`s_y`$ | specific yield (0.2) | — |
| $`s_d`$ | soil depth | m |
| $`h_g`$ | subsurface storage (water volume divided by the cell area, as an equivalent depth) | m |
| $`h`$ | saturated thickness $`h_g/s_y`$ | m |
| $`h_e`$ | interface saturated thickness | m |
| $`H`$, $`z_b`$ | total head and bedrock elevation | m |
| $`q`$ | groundwater discharge to the neighbouring cell | m³/s |
| $`\Delta`$, $`\Delta t`$ | grid spacing (5) and time step (2) | m, s |
| $`i`$ | cell number counted from the divide | — |
| $`g`$ | slope of the steady saturated thickness | — |
| $`c`$ | kinematic wave speed | m/s |
| $`T_v`$, $`t_{ss}`$ | vertical arrival time and time to reach the steady state | s |
| $`t_{\mathrm{sat}}`$ | computed time of saturation | s |
| $`d`$ | diagonal share `gw_diagratio` (1/3) | — |
| $`s_{y2}`$, $`K_2`$, $`d_2`$ | specific yield, lateral conductivity and thickness (3) of layer 2 | —, m/s, m |

## Pass criteria

`Check_gwtani.py` reads the subsurface storage of the distribution outputs (`Hg2` of layer 2 for case 5), leaving out the
initial (number 0) and statistics outputs. A cell counts as saturated when its storage reaches the capacity minus one step of
rain, because the cell at the top of the saturated zone hovers just below its capacity, its outflow being made up by the rain
of every step.

```math
h_{g,i} \ge s_{d,i}\,s_y - r\,\Delta t
```

**1. Uniform rise early in the rain** (cases 1–5). Taken in the middle cells, not yet reached by the influence of the divide
or the stream.

```math
\max_{25 \le i \le 34} \bigl| h_{g,i}(t) - r\,t \bigr| \le 10^{-8}\ \mathrm{m}
\qquad (t = 12000\ \mathrm{s})
```

**2. Time of saturation = vertical arrival time** (cases 1, 3, 4). The cells judged are those predicted to saturate
($`g\,i\,\Delta \ge s_d`$) with $`i \le 38`$ and $`t_{ss}/T_v \ge 1.4`$ (cells that fill well before the change from the
divide arrives). All of them must saturate and satisfy the following. $`t_k`$ is the time of the last output before saturation,
from which the time is extrapolated at rate $`r`$.

```math
\left| \frac{t_{\mathrm{sat},i}}{T_{v,i}} - 1 \right| \le 0.03,
\qquad
t_{\mathrm{sat},i} = \min\!\left( \max\!\left( t_k + \frac{s_{d,i}\,s_y - h_{g,i}(t_k)}{r},\ t_k \right),\ t_{k+1} \right)
```

**3. Steady water table and saturated extent** (cases 1–4). At the last output (240000 s), cells at least 4 cells upslope of
the top of the saturated zone and up to cell 33 are compared ($`i_0`$ is the uppermost cell predicted to saturate; in a
configuration with no saturated cell, $`i_{hi}`$ = 33).

```math
\max_{1 \le i \le i_{hi}} \left| \frac{h_{g,i}}{s_y\,g\,i\,\Delta} - 1 \right| \le 1.5 \times 10^{-3},
\qquad
i_{hi} = \min(i_0 - 4,\ 33)
```

In addition, the set of saturated cells among cells 1–39 must equal the prediction $`\{\, i \le 39 : g\,i\,\Delta \ge s_d \,\}`$.
Cell 40 is a seepage face draining into the stream and is not compared.

**4. The thick soil never saturates** (case 2). No cell among 1–39 is saturated at any output time.

**5. Lateral flow in layer 2 only** (case 5). Item 1 is judged with $`h_{g2}`$, and the last output is compared with the
full-width prediction. Layer 2 must not fill at any output time (right-hand condition).

```math
\max_{1 \le i \le 33} \left| \frac{h_{g2,i}}{s_{y2}\,g\,i\,\Delta} - 1 \right| \le 1.5 \times 10^{-3},
\qquad
h_{g2,i} < d_2\,s_{y2} - r\,\Delta t \quad (1 \le i \le 39)
```

**6. Halving K does not change the time of saturation** (cases 3 and 4). Compared at the cells judged by item 2 in both
(35–38).

```math
\max_i \left| \frac{t_{\mathrm{sat},i}^{(4)}}{t_{\mathrm{sat},i}^{(3)}} - 1 \right| \le 0.015
```

In addition, the sets of saturated cells at the last output, $`S_3`$ and $`S_4`$, must satisfy $`\#S_4 > \#S_3`$ and
$`S_3 \subseteq S_4`$ (the saturated extent is set by lateral flow).

**7. Restart round trip** (R0 vs R1 → R2). The saved-state files (for `save_info.txt`, without the line with the save date)
must be byte-identical, and so must the distribution outputs at common times (except number 9999, the statistics of the run
maximum). In Log.txt, the storage columns (S_surf, S_grnd, S_total) must agree as strings in all common rows, and all
columns from the second common row (the interval statistics in the first common row, Runge, ex_flux and the maxima, cover an
interval of a different length).

There is no comparison with a reference. The exit code of `Run.sh` is the pass or fail of items 1–7. `Run_MPI.sh N` runs the
same checks on N ranks and compares the distribution outputs (`*.bil`) and Log.txt of cases 1–5 and
R0 byte by byte with np = 1 of the same binary.

## Results

![Results: time of saturation, its deviation, steady saturated thickness, its deviation](figs/gwtani.webp)

**Figure 2** (a) Time of saturation of each cell (markers) and the vertical arrival time $`T_v`$ (lines). Filled markers are
the cells judged by item 2; open markers are cells not judged. (b) The judged value $`t_{\mathrm{sat}}/T_v - 1`$. The grey
band is the tolerance ±3 %; off-scale values are written at the top. (c) Saturated thickness at the last output (66.7 h) with
the prediction $`h = g\,i\,\Delta`$ (solid: K, dashed: K/2) and the soil depth (dotted). (d) The judged value
$`h_g/(s_y g i \Delta) - 1`$ and the output-timing difference $`-r\Delta t/(s_y g i \Delta)`$ (black lines). Cells predicted
to saturate are not drawn; open markers are outside the judged range, and ▲▼ are off-scale values.

| Item | Case | Judged value | Tolerance | Result |
|---|---|---|---|---|
| 1 | 1–5 | largest deviation 1.7e-9 m ($`rt`$ = 0.03333333 m) | 1e-8 m | pass |
| 2 | 1 (cells 19–38) | largest +1.46 % (cell 19) | ±3 % | pass |
| 2 | 3 (cells 35–38) | largest −2.22 % (cell 38) | ±3 % | pass |
| 2 | 4 (cells 29–38) | largest −1.77 % (cell 38) | ±3 % | pass |
| 3 | 1 (cells 1–10), 2 (1–33), 3 (1–28) | largest −9.9e-4 (cell 1) | ±1.5e-3 | pass |
| 3 | 4 (cells 1–21) | largest −8.7e-4 (cell 21) | ±1.5e-3 | pass |
| 3 | 1, 2, 3, 4 | saturated cells 14–39, none, 32–39, 25–39 (match the prediction) | match | pass |
| 4 | 2 | never saturates | — | pass |
| 5 | 5 | rise deviation 1.7e-9 m, steady −9.9e-4 (cell 1), layer 2 does not fill | 1e-8 m, ±1.5e-3 | pass |
| 6 | 3 and 4 (cells 35–38) | largest +0.79 % (cell 37); saturated extent 8 → 15 cells | ±1.5 % | pass |
| 7 | R0 and R2 | 5 saved-state files, 66 distribution outputs and 8 Log rows agree | byte-identical | pass |

- With the uniformly thin soil (case 1), cells 14–39 saturate. Of the 20 judged cells, the 14 cells 24–37 saturate within
  0.1 % of $`T_v`$ = 27360 s (7.6 h) (Figure 2 (a)(b)).
- With the soil that thins downslope (cases 3 and 4), cells saturate one after another from the toe along the $`T_v`$ line. The
  largest deviation among the judged cells is −2.22 % and −1.77 % at cell 38, a small margin against the 3 % tolerance. The
  saturated cells downslope are thin, so the interface saturated thickness (arithmetic mean) is smaller and the outflow of the
  cell above is reduced, which makes it saturate slightly early.
- The deviations of the cells not judged are large.
  - Cells near the top of the saturated zone are reached first by the change spreading from the divide and saturate later
    than $`T_v`$ (+34 % at cell 14 of case 1, +26 % at cell 25 of case 4, +18 % at cell 32 of case 3).
  - Cell 39 next to the stream deviates by −3.7 to −4.6 % (cases 1, 3, 4), and cell 40 by +3.1 % (case 1) and +11 to +12 % (cases 3 and 4).
- The deviation of the steady water table decreases from −9.9e-4 at the divide cell as $`1/i`$ downslope (Figure 2 (d)). This
  is the output-timing difference of the theory: the output storage in cells 1–9 agrees with $`s_y g i \Delta - r\Delta t`$
  within a relative 1e-6 (within 5e-8 except in case 1, the level of float32 rounding). With K halved (case 4) it is −4.9e-4.
- Near the saturated zone the water table departs from the prediction.
  - The largest judged value of case 4 is −8.7e-4 at cell 21; at cell 22, just outside the judged range, it is −2.5e-3.
  - The thick soil (case 2) is higher than the prediction in the cells near the stream (+1.6e-3 at cell 37 and +1.7e-2 at
    cell 39, outside the judged range).
- The steady state of layer 2 in case 5 agrees with the full-width prediction to −9.9e-4, as in case 2. Without the transfer it
  would be 1.51 times, so the difference is clear. The layer-2 saturated thickness reaches 1.08 m at most (cell 39), short of
  the 3 m thickness.
- Halving K widens the saturated zone from 8 to 15 cells (lateral flow dominates), while the time of saturation of the common
  cells 35–38 stays within 0.79 % (vertical infiltration dominates).

## Limitations

- The comparison is with the kinematic approximation and the steady solution of its discrete equations. Neither the model nor
  the prediction includes moisture movement in the unsaturated zone (Richards equation) or capillary effects. Infiltration is a
  constant capacity with $`\psi_f`$ = 0, set well above the rain.
- There is no comparison with Tani's (1997) observations. The check shows that the mechanism is reproduced, not how accurately
  the runoff of a real slope is predicted.
- The slope is a strip one cell wide with a single bedrock gradient of 0.5. Convergent flow in hollows and the isotropy of
  lateral flow are checked in [test/gwlateral](../../gwlateral/en/README.md).
- Cells 39 and 40 next to the stream (seepage face) are not compared. The seepage face is treated crudely, and the water table
  of cell 40 drops.
- The flow of water emerging from saturated cells over the surface is not checked.
- The time of saturation is extrapolated from outputs every 600 s.
- The steady tolerance 1.5e-3 is set for dt = 2 s and this $`g`$. The output-timing difference $`r\Delta t/(s_y g i \Delta)`$
  is proportional to the time step (the effective step when `dt_gwflow` is used) and inversely proportional to $`g`$.
- The restart round trip covers only the one combination of R0–R2 (layer-2 lateral flow, water quality, thinned updates).

## How to run

```
make
./Run.sh            # serial (8 runs, about 15 s or less)
./Run_MPI.sh 2      # MPI (N ranks, default 2; the slope has 41 rows, so N ≤ 20)
python3 Fig.py      # Figures 1 and 2 into figs/ (python3 Fig.py en writes the English versions into en/figs/)
```

There is no comparison with a reference. `Check_gwtani.py` decides pass or fail against the predictions. The CI on every push
runs the serial check (`Run.sh`) and np = 2 (`Run_MPI.sh 2`).

| File | Content |
|---|---|
| `make_data.py` | Writes the terrain, soil depth and initial depth of the stream (`data_gwtani/`); `Run.sh` and `Run_MPI.sh` call it first |
| `param_*.txt` (8 files) | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | the 8 runs and the checks (MPI also compares byte by byte with np = 1) |
| `Check_gwtani.py` | the checks (items 1–7) |
| `Fig.py` | Figures 1 and 2 |
| `result_<case>/` | results (subsurface-storage distributions `Hg*.bil`, `Hg2*.bil`, and `Log.txt`) |
| `save_rt0/`, `save_rt/` | saved states of R0 and R1 |

## Related documents

- [Groundwater chapter](../../../docs/en/users_guide/gwflow.md) — settings of Green-Ampt, lateral flow and the weathered-bedrock layer
- [Groundwater models explained](../../../docs/en/users_guide/gwflow_models.md) §1, §3, §4, §5 — execution order, infiltration and lateral-flow equations, the transfer, layer 2
- developer.md §16.7 (this check), §16.6 (analytical checks of lateral flow and the transfer), §16.2 (weathered-bedrock layer)
- [test/gwlateral](../../gwlateral/en/README.md) — lateral flow against analytical solutions of the linearised Boussinesq equation

## References

[^tani97]: Tani, M. (1997): Runoff generation processes estimated from hydrological observations on a steep forested hillslope with a thin soil layer. *J. Hydrol.*, 200, 84–109.
[^beven81]: Beven, K. (1981): Kinematic subsurface stormflow. *Water Resour. Res.*, 17(5), 1419–1424. (bibliographic data confirmed by search; the text has not been checked)
[^boussinesq04]: Boussinesq, J. (1904): Recherches théoriques sur l'écoulement des nappes d'eau infiltrées dans le sol et sur le débit des sources. *J. Math. Pures Appl.*, 10, 5–78.
