# test/slide — Conservation in instantaneous fluidisation and the slope-stability test, and the safety factor against the formula

> English mirror of test/slide/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test covers the two triggering mechanisms of landslide-type mass flows: instantaneous fluidisation with a given
failure depth (`fn_dbinit`) and the slope-stability test with the infinite-slope safety factor (`f_slide`).
Configurations 1–4 include run-out and deposition and have no analytical solution, so they check the solid and water
ledgers (conservation), the co-moving update of elevation and soil thickness, and that failure and deposition happen
(activity). Configurations 5–8 use a plane of uniform gradient: they compare the output safety factor with the formula
and compare the soil thickness left by the options of the test with exact values and ranges. The formulas are in
§4 of [Mass flows](../../../docs/en/users_guide/massflow.md).

The solid ledger closes within 1.3e-12 m³ and the water ledger within 2.7e-12 m³, and the output safety factor agrees
with the formula within a relative 5.7e-8 in the 9 cases of configurations 5 and 6 (tolerance 2e-6; the output is
single precision). On the slope of configuration 2, infiltration of the rain makes 580 cells fail at once at 298 s,
just after the formula's 297.7 s; the failed mass stays in place, and from 377 s the failure moves upslope by one
column per second (a run with output added every second; a computation not in Run.sh).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: section and plan of configurations 1–4, plan of configurations 5–8 and a section of the lake cases](figs/setup.webp)

**Figure 1** Setup. (a) Section of configurations 1–4 (y = 10 m). A slope of gradient tanθ = 0.4 turns flat at the
slope break x = 30 m (`f_user_routine = "slope_break"`). The dashed line is the base of the mobile layer of
configurations 1 and 4 (5 m thick), the dotted line the base of the soil layer of configurations 2 and 3 (0.5 m).
(b) Plan of configurations 1–4. Configurations 1 and 4 give a failure depth D = 1 m to the 132 orange cells (i = 5–15,
j = 5–16) and fluidise it at t = 1 s. Configurations 2 and 3 give a constant rain of 500 mm/h over the whole domain.
(c) Plan of configurations 5–8. The plane of uniform gradient z = 30 − 0.30x − 0.25y has its steepest slope
(tanθ = 0.3905) in none of the eight grid directions (y is measured southward from the north edge). The lake cases
hold still water at the level 19 m (475 cells) on the downstream side. The test uses the cells inside the dashed line.
(d) Section of the lake cases of configuration 5 (row j = 19). `fs_m1` fluidises the orange 0.5 m (5 × 6 cells) under
the lake, and `fs_m0` digs the same shape from the start and fills it with clear water.

| Item | Configurations 1–4 | Configurations 5–8 |
|---|---|---|
| Domain, grid | 60 m × 20 m, Δx = 1 m, walls on all four edges | 40 m × 30 m, Δx = 1 m, walls on all four edges |
| Soil layer | configs 1, 4: 5 m thick, sy0 = 0.2; configs 2, 3: 0.5 m, sy0 = 0.3 | 1–2 m (per case), sy0 = 0.3 |
| Mixture | combined Coulomb–Manning resistance (`f_dbres = 1`, n = 0.03), low-speed stopping (`f_dbstop = 1`, `db_wstop = 0.05` m/s) | `f_dbres = 1`, `db_phi` = 35°, no stopping |
| Porosity, unit weight | λ = 0.4, γt = 19,000 N/m³ (configs 2, 3) | λ = 0.4, γt = 19,000 N/m³ |
| Time | configs 1, 4: dt 0.02 s, 10 s; configs 2, 3: dt 0.05 s, 400 s (terrain update every 1 s) | dt 0.05 s, 1–5 terrain updates at 1 s intervals |

| Config. | Settings, cases | Conditions | What it checks |
|---|---|---|---|
| 1 | `param.txt` | D = 1 m fluidised at t = 1 s (saturation of the released pore water 1, `db_phi` = 30°) | solids, co-moving, water, activity |
| 2 | `param_fs.txt` | rain, Green-Ampt (vertical saturated hydraulic conductivity 600 mm/h), `f_slide = 1` (φs = 25°, `db_phi` = 35°) | failure occurs, hazard outputs |
| 3 | `param_fs2.txt` | configuration 2 with `f_slide = 2` (test only) | unchanged, hazard detected |
| 4 | `param_wet.txt` | configuration 1 + groundwater (infiltration capacity nearly 0) + `f_dbwet = 3`, `gw_sat0` = 1 (saturated), 0 (dry) | water ledger and retained water |
| 5 | `u0`, `u1` | soil 1 m, saturation 0.6, `f_slide_seep` = 0, 1 | 0 and 1 equal on a uniform layer |
| 5 | `g0`, `g1` | soil 1 + 0.08x + 0.06y m, 0.5, c′ = 2 kPa | total-head gradient steeper than the terrain |
| 5 | `l0`, `l1`; `lq1`, `le1` | 1 m, 1 (`lq1`, `le1`: 1 − 2.5×10⁻⁴, 1 − 10⁻⁶), lake | under still water; connection of the surface-water head |
| 5 | `m1`, `m0`; `gdyn` | 0.5 m under the lake of `l1` fluidised / dug; `g1` with fluidisation for 5 s | total head read at the flow surface; ledgers |
| 6 | `d2`, `d1` | 2 m, 0.9, `slide_dmax = 0.5` m | only the top 0.5 m judged and fluidised |
| 7 | `w1`, `w0`, `w2` | 1 m, 1, `f_slide_wet` = 1, 0, 1, φs = 20° (`w2`: 25°) | only failures caused by pore pressure |
| 8 | `n1`, `n0`; `f1`, `f0`, `k1`, `k0` | 2 m, 0.9 with `d1` for 2 updates; 2 m, 0.8 with films of 0.1 and 0.3 m for 3 updates | `f_slide_noflow` = 1, 0 |
| 9 | `flat` | flat ground, 1 m, 1; size and duration as in configuration 5 | the run reaches its end when no cell is judged |

The cases of configuration 5 other than `gdyn`, and `d2`, only evaluate (`f_slide = 2`) and compare the safety factor
`Fs0001.bil` at the end of the run (the first update; the second for `m1`). The others fluidise (`f_slide = 1`).

## Theory

**Instantaneous fluidisation and the ledgers.** The failure depth $`D`$ of `fn_dbinit` is fluidised at once at time
`db_reltime` (left). The erosion and deposition that follow also move $`z`$ and $`s_d`$ by the same amount, and sediment
is exchanged only between the mixture and the bed, so in a domain closed by walls the solid ledger and the co-moving
update (right) always hold (sums over all cells; the cell area is 1 m²).

```math
h_s \mathrel{+}= (1-\lambda)D,\quad z \mathrel{-}= D,\quad s_d \mathrel{-}= D,\quad h \mathrel{+}= \lambda\,r_{sat}\,D;
\qquad
\sum h_s + (1-\lambda)\sum (z - z_0) = 0,\quad (s_d - s_{d0}) - (z - z_0) = 0
```

Configuration 1 does not use the groundwater computation, so the total water stays equal to the released pore water
$`\lambda r_{sat}\sum D = 52.8`$ m³. Instantaneous fluidisation happens only once, when the time crosses `db_reltime`,
and does not happen again after a restart (developer.md §28.1; not checked here).

**Exchange of retained water (configuration 4).** Besides the drainable water of the groundwater computation,
`f_dbwet = 3` releases the retained water $`w_r = \lambda - s_y`$ that moves with the soil to the surface water on failure
and erosion, and takes it from the surface water (or, if short, from the subsurface storage) on deposition (massflow §3).
Retained water has no state variable, so the total water is conserved in the following form (our own simplification).

```math
\sum h + \sum h_g + w_r \sum (z - z_0) = r_{g0}\, s_y \sum s_{d0} + S
```

$`S`$ is the shortfall of retained water that could not be taken on deposition, shown on screen at the end of the run as
`retained pore water shortfall`. When a saturated layer ($`r_{g0} = 1`$; initial subsurface storage 1200 m³) fails,
$`s_y D + w_r D = \lambda D`$ of water comes out and the mixture has concentration $`C_*`$; a dry layer ($`r_{g0} = 0`$)
becomes a dense mixture carrying only $`w_r D`$, and deposition can give $`S > 0`$.

**Infinite-slope safety factor.** The classical formula with effective stress and slope-parallel seepage.

```math
F_s = \frac{c' + (\gamma_t d - \gamma_w h_w)\cos^2\theta\,\tan\phi_s}{\gamma_t d\,\sin\theta\cos\theta},
\qquad
h_w = \min\!\left(\frac{h_g}{s_y},\ s_d\right)
```

$`d`$ is the judged thickness of the layer ($`s_d`$ by default), and $`\theta`$ is the steepest slope of the terrain, the
largest slope of eight triangular facets (D∞[^tarboton97]), which is exact on a plane whatever its direction. The
cell-by-cell (no lateral support), shallow approximation is at the level of SHALSTAB[^montgomery94]. `f_slide = 1`
fluidises the thickness $`d`$ of cells with $`F_s < 1`$, and `f_slide = 2` only evaluates. The safety factor is written to
`Fs0001…` and to its minimum over the run `Fs9999` (−1 for cells not evaluated: no gradient, bedrock $`s_d = 0`$;
developer.md §28.9).

**Time course of the safety factor in configurations 2 and 3.** The rain $`r`$ = 500 mm/h is below the Green-Ampt[^green11]
infiltration capacity (at least the vertical saturated hydraulic conductivity of 600 mm/h), so all of it infiltrates, and with no
lateral flow $`h_g = r t`$. With $`c' = 0`$:

```math
F_s(t) = \left(1 - \frac{\gamma_w}{\gamma_t}\,\frac{r\,t}{s_y\,s_d}\right)\frac{\tan\phi_s}{\tan\theta},
\qquad
t_1 = \left(1 - \frac{\tan\theta}{\tan\phi_s}\right)\frac{\gamma_t\, s_y\, s_d}{\gamma_w\, r}
```

The dry slope has $`F_s = 1.1658`$, $`F_s = 1`$ is reached at $`t_1`$ = 297.7 s, it is 0.94307 at 400 s, and 0.5645 when
saturated. The column at x = 29.5 m just before the slope break has a flat downstream neighbour, so $`\tan\theta = 0.2`$ and
the safety factor is twice as large.

**Seepage force from the total-head gradient (`f_slide_seep = 1`).** Our own arrangement of the standard infinite-slope
balance (massflow §4).

```math
F_s = \frac{c' + (\gamma_t d - \gamma_w h_w)\cos^2\theta\,\tan\phi_s}
           {\cos^2\theta\,\{(\gamma_t d - \gamma_w h_w)\tan\theta + \gamma_w h_w J\}},
\qquad
H = (z - s_d) + h_w + \kappa\,(h + h_s)
```

$`J`$ is the steepest descent of the total head $`H`$ (the same operation as for the terrain), and $`\kappa`$ is the
connection between the surface water and the saturated zone, ramped from 0 to 1 while the subsurface storage goes from
99.9 % to 100 % of its capacity (our own regularisation). With planar terrain, soil thickness and saturated thickness,
$`H`$ is also planar and $`J`$ follows analytically. On land without surface water $`H = z - (1 - r_{g0}) s_d`$, so a
uniform layer has $`J = \tan\theta`$ (the same value as the classical formula) and the layer of `g` has
$`J = \sqrt{0.34^2 + 0.28^2} = 0.4405`$. Under still water $`J = (1 - \kappa)\tan\theta`$; when saturated $`J = 0`$ and
$`F_s = \tan\phi_s/\tan\theta = 1.1941`$, and the classical formula gives $`(\gamma_t - \gamma_w)/\gamma_t = 0.48`$ times that.

**Options of the test.** `slide_dmax` judges only the top $`d = \min(s_d, d_{\max})`$ and takes the saturated thickness
within it as $`\max(0,\ h_w - (s_d - d))`$. `f_slide_wet = 1` does not fluidise cells with $`F_s < 1`$ even at $`h_w = 0`$.
`f_slide_noflow = 1` (the default when the stability test is used) does not judge a cell whose concentration
$`h_s/(h + h_s)`$ is at least `db_cmin` and whose load converted to deposit thickness, $`h_s/C_*`$, is at least half of
$`d`$ (the ratio 0.5 is our own constant).

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$, $`h_s`$, $`h_g`$ | water depth, sediment of the mixture as thickness, subsurface storage | m |
| $`z`$, $`s_d`$ (subscript 0) | bed elevation, soil thickness (their initial values) | m |
| $`D`$, $`d`$, $`h_w`$ | failure depth, judged thickness of the layer, saturated thickness | m |
| $`\lambda`$, $`C_*`$ | porosity (0.4), packing concentration $`1 - \lambda`$ | — |
| $`r_{sat}`$, $`r_{g0}`$ | saturation of the released pore water (`db_relsat`), initial saturation of layer 1 (`gw_sat0`) | — |
| $`s_y`$, $`w_r`$ | drainable porosity (`sy0`), retained water $`\lambda - s_y`$ | — |
| $`S`$ | shortfall of retained water on deposition | m³ |
| $`F_s`$, $`c'`$, $`\phi_s`$ | safety factor, effective cohesion (`slide_c`), angle of shearing resistance (`slide_phi`) | —, Pa, ° |
| $`\gamma_t`$, $`\gamma_w`$ | saturated unit weight (`slide_gamma`), unit weight of water (9,800) | N/m³ |
| $`\theta`$, $`H`$, $`J`$, $`\kappa`$ | angle of the steepest slope, total head, its steepest descent, connection of surface water and saturated zone | —, m, —, — |
| $`r`$, $`t_1`$ | rain intensity, time at which $`F_s = 1`$ | m/s, s |

## Pass criteria

`Check_slide.py` reads the final `state.dat` of configurations 1–4, and `Check_slide_fs.py` reads `state.dat` and
`Fs0001.bil` of configurations 5–9; they apply the inequalities below. $`R`$ is the failure area (i = 5–15, j = 5–16).

**Configuration 1 (`release`) and configuration 4 (`wet`).** Configuration 4 replaces (3) with the ledger including
retained water and adds (5) ($`S > 0`$ only for the dry layer).

```math
\text{(1)}\ \Bigl\lvert \sum h_s + (1-\lambda)\sum (z - z_0) \Bigr\rvert < 10^{-9},
\quad
\text{(2)}\ \max \bigl\lvert (s_d - s_{d0}) - (z - z_0) \bigr\rvert < 10^{-10},
\quad
\text{(3)}\ \Bigl\lvert \sum h + \sum h_g - 52.8 \Bigr\rvert < 10^{-9},
\quad
\text{(4)}\ \min_{R}\,(z - z_0) < -0.5,\ \ \max_{i \ge 16}\,(z - z_0) > 10^{-3}
```

```math
\text{(3)}\ \Bigl\lvert \sum h + \sum h_g + w_r \sum (z - z_0) - r_{g0}\, s_y \sum s_{d0} - S \Bigr\rvert < 10^{-9},
\qquad
\text{(5)}\ \Bigl\lvert w_r \sum (z - z_0) \Bigr\rvert > 10^{-6},\quad S > 0
```

**Configuration 2 (`fslide`) and configuration 3 (`fsdiag`).** Configuration 2 checks (1) with the tolerance raised to
$`10^{-8}`$, (2), a failed cell on the slope (4), and the hazard outputs (5). Configuration 3 checks that nothing is
fluidised (1), that the hazard is detected (2), and that Fs9999 agrees with the formula's value at the end time of 400 s,
$`F_s(400\ \mathrm{s})`$ = 0.943069 (3) ($`N`$ is the number of evaluated cells and of sentinel −1 cells; the minimum of
Fs9999 is taken over evaluated cells). (3) is checked on the slope columns $`i \le 29`$ and on the column $`i = 30`$, whose
downstream neighbour is flat so that $`\tan\theta = 0.2`$ (twice the formula's value). Nothing is fluidised, so Fs keeps
falling with the rain and the period minimum is the value at the end time. Fs9999 is a text output (4 decimals), so the
tolerance is half the last printed digit.

```math
\text{(3)}\ \max_{i \le 29} \left\lvert F_s^{9999} - F_s(400\ \mathrm{s}) \right\rvert \le 5\times 10^{-5},
\qquad
\max_{i = 30} \left\lvert F_s^{9999} - 2F_s(400\ \mathrm{s}) \right\rvert \le 5\times 10^{-5}
```

```math
\text{(4)}\ \min_{i \le 29} s_d < 10^{-12},
\quad
\text{(5)}\ \min F_s^{9999} < 1,\ \ \min\,(D^{9999} - H^{9999}) \ge 0;
\qquad
\text{(1)}\ \max \lvert z - z_0 \rvert = \max \lvert s_d - s_{d0} \rvert = \max h_s = 0,
\quad
\text{(2)}\ N_{\mathrm{eval}} > 0,\ \min F_s^{9999} < 1,\ N_{\mathrm{sent}} > 0
```

**Configurations 5 and 6 (`fs`, `pair`, `twin`, `ledger`, `dmax1`).** On interior cells (the edge row of cells excluded;
in the lake cases, cells whose 3 × 3 neighbourhood is all lake or all land, with land and lake taken separately, at
least 50 cells each), the output safety factor is compared with the formula. The case pairs check that `u1` and `u0` are
equal and that `g1`/`g0` and `l1`/`l0` (cells under the lake) differ by at least 2 %.

```math
\max \left\lvert \frac{F_s}{F_s^{\mathrm{formula}}} - 1 \right\rvert \le 2\times 10^{-6},
\qquad
\max \left\lvert \frac{F_{s1}}{F_{s0}} - 1 \right\rvert \le 2\times 10^{-6}\ \ (\mathrm{same}),
\qquad
\min \left\lvert \frac{F_{s1}}{F_{s0}} - 1 \right\rvert \ge 0.02\ \ (\mathrm{differ})
```

`twin` (`m1`, `m0`) checks that in the fluidised cells $`h_s`$ and the lowering of the bed are within $`10^{-12}`$ m of
$`(1-\lambda)D`$ and $`D`$, that the flow surface $`z + h + h_s`$ is within $`10^{-9}`$ m of the lake level 19 m, and that the
two safety factors differ by a ratio of at most $`2\times 10^{-6}`$ (with the sentinels in the same places and at least 30
cells in or next to the fluidised cells). `ledger` (`gdyn`) checks the solid and water
($`\sum h + \sum h_g - \sum h_{g0} - \sum h_0`$) ledgers below $`10^{-9}`$ and a minimum interior $`z - z_0`$ below −0.5 m,
and `dmax1` (`d1`) checks that the interior lowering of the bed, $`s_d`$, $`h_s`$, $`h_g`$ and $`h`$ are within $`10^{-12}`$ m of
the exact values 0.5, 1.5, 0.3, 0.45 and 0.09 m, with the ledgers below $`10^{-9}`$.

**Configurations 7 and 8 (`wet`, `noflow`, `film`).** These check the soil thickness of interior cells. `w1` requires
$`\max\lvert z - z_0\rvert \le 10^{-12}`$ with $`s_d`$ still 1 m, and `w0` and `w2` require $`\max s_d = 0`$. Configuration 8
excludes two rows of edge cells: `n1` requires $`\min s_d > 1.4`$ and `n0` $`\max s_d < 1.2`$, and the film cases check the
number of fluidisations $`n`$ = 1 (`f1`), 2 (`f0`), 0 (`k1`), 2 (`k0`) through the range below
((1.2, 1.7), (0.7, 1.2), (1.6, 2.1), (0.6, 1.1) m).

```math
s_{d0} - \left(n + \tfrac{1}{2}\right) d_{\max} - \tfrac{1}{2} d_{\mathrm{film}} < s_d < s_{d0} - \left(n - \tfrac{1}{2}\right) d_{\max} - \tfrac{1}{2} d_{\mathrm{film}}
```

**Configuration 9 (`flat`).** The output safety factor is the sentinel −1 in every cell, $`z`$ and $`s_d`$ do not change, $`h_s`$ is 0, and
the message at the end gives the smallest safety factor as `none (no cell was judged)`.

When all items pass, Run.sh ends with `=== slide verification PASS ===`.

## Results

![Results: terrain change and ledgers of configurations 1 and 4](figs/release.webp)

**Figure 2** Configurations 1 and 4. (a) Terrain change $`z - z_0`$ of configuration 1 at 10 s. The failure area (dotted)
is lowered by up to 0.977 m, and the deposit outside it reaches 0.305 m at x = 30.5 m below the slope break. (b) Flow
depth $`h + h_s`$ of configuration 1 at 10 s. (c) Terrain change averaged over the 12 rows of the failure area.
(d) Judged values divided by their tolerances (grey band below 1 = pass).

| Config. | Solid ledger (m³) | Co-moving update (m) | Water | Activity |
|---|---|---|---|---|
| 1 | 1.1e-13 | 3.4e-14 | Σh + Σhg = 52.800000 (residual −7.1e-15 m³) | failure area min dz −0.977 m, outside max dz 0.305 m |
| 2 | 2.5e-13 | 1.5e-14 | — | slope min sd = 0, min Fs9999 0.459, min(D9999 − H9999) = 0 |
| 3 | dz, sd − sd₀ and hs all 0 | — | — | 600 cells evaluated, min Fs9999 0.943, 600 sentinel cells, difference from the formula 3.1e-5 and 3.7e-5 (tolerance 5e-5) |
| 4 saturated | 8.5e-14 | 3.2e-14 | residual 9.1e-13 m³ (initial subsurface storage 1200 m³, S = 0) | −0.974 m, 0.315 m, w_r Σdz −16.9 m³ |
| 4 dry | 1.3e-12 | 1.1e-13 | residual 2.7e-12 m³ (S = 0.0855 m³) | −0.825 m, 0.544 m, w_r Σdz −18.3 m³ |

- The water ledger of configuration 4 closes with the retained-water term $`w_r\sum(z - z_0)`$ (17–18 m³ in magnitude,
  10 orders of magnitude above the tolerance). The saturated layer flows out with the same amount of water as configuration 1, so
  the lowering of the failure area and the deposit outside it are close to configuration 1. The dry layer is lowered
  less (0.763 m on average), does not reach the slope break within 10 s, and deposits just below the failure area at
  x = 15.5 m.

![Results: safety factor and soil thickness of configurations 2 and 3](figs/fslide.webp)

**Figure 3** Configurations 2 and 3. (a) Minimum safety factor over the run, Fs9999, of configuration 2 (grey: flat
cells never evaluated). The red columns at x = 2.5–24.5 m (mostly 0.46–0.47) and x = 25.5 m (0.85–1.00) failed in the
retrogressive failure described below; the yellow columns at x = 0.5, 1.5 m and 26.5–28.5 m (0.9999) did not fail after
the simultaneous failure at 298 s; the blue cells below the slope break were evaluated once deposition gave them a
gradient. (b) Soil thickness at 400 s (dark grey: sd = 0). (c) Soil thickness and maximum flow depth D9999 averaged over
the 20 rows. (d) The formula for the slope's safety factor, Fs9999 of configuration 3 (median of the slope cells at
400 s, 0.9431) and the median of the time of maximum flow depth Dt9999 of configuration 2 (299 s).

Fs9999 of configuration 2 is evaluated in 766 cells, with a minimum of 0.4585 and 580 cells below 1. The screen output
gives 1160 cell-fluidisations in total and 5934 cell-evaluations not judged under a dense mixture. At 400 s, 42 cells
have sd = 0, 40 in the columns at x = 2.5 m and 11.5 m and 2 at x = 21.5 m, and the soil on the other slope cells is
0.005–0.815 m thick. The maxima of D9999, H9999 and F9999 are 0.3415 m, 0.1133 m and 0.2226 m³/s² (not judged). Fs9999 of configuration 3 is
0.9431 in 580 cells (the formula gives 0.943069; the screen minimum is 0.94307) and 1.8861 in the 20 cells at x = 29.5 m (twice
the formula's value, 1.886138).

**Time course of configuration 2 (a computation not in Run.sh).** Running with `dt_file` of `param_fs.txt` set to 1 gives
frames of Fs, Sd, H and Hs every second (the final state is byte-identical to `save_fs/state.dat` of Run.sh). The values
below are read from those frames.

| Time | What happens on the slope |
|---|---|
| up to 297 s | all the rain infiltrates and Fs falls as the formula says (minimum 1.0004 at 297 s) |
| 298 s | the 580 cells except the column at x = 29.5 m reach Fs = 0.9999 together and the whole layer is fluidised; the mixture has h = 0.041 m, hs = 0.300 m, concentration C = 0.879 |
| 299–305 s | cells under the dense mixture are not judged; the Coulomb yield coefficient tanφ_db·sC/(1 + sC) = 0.414 exceeds the slope gradient 0.4, so the mixture stays in place and the soil returns to the bed by 0.05 m per second |
| 306–376 s | the test resumes; Fs falls with the rain from 1.064 to 1.0001 at 376 s |
| 377–400 s | from the column at x = 25.5 m, the column just upslope of a failed column fails at the next update (Fs 0.46–0.47), and the failure moves upslope by one column per second; at 396 s a second front starts at x = 15.5 m, and at 400 s the fronts are at x = 2.5 m and 11.5 m; at 400 s 2 cells at x = 21.5 m also fail |

- The 0.27 m of solids that left the flow during 298–307 s equals the solid part of the 0.45 m of soil returned in that
  time, so the failed mass stays on the slope.
- The Fs of 0.46–0.47 in the retrogressive failure is below the saturated value 0.5645 for tanθ = 0.4, so the steepest
  slope of the column just upslope of a failed column has steepened to at least 0.48 (from the formula with
  $`h_w \le s_d`$).
- The number of cells with sd = 0 changes with time (22 at 380 s, 20 at 390 s, 42 at 400 s) and does not represent the
  area that failed. The failed cells are read from the 580 cells with Fs9999 < 1 and from the 1160 fluidisations (580 at
  298 s and 580 from 377 s on).
- Configuration 2 with `f_slide_noflow = 0` added (a computation not in Run.sh) also fails the same 580 cells at 298 s;
  after that the thin layers returned to the bed repeatedly saturate (Fs 0.5645) and fluidise with a period of about 2 s,
  giving 25630 cell-fluidisations in total and 474 cells with sd = 0 at 400 s.

![Results: safety factor and soil thickness of configurations 5–8](figs/selectors.webp)

**Figure 4** Configurations 5–8. (a) Safety factor of the land cases of configuration 5 (row j = 15) and the formula.
`u0` and `u1` are equal. (b) Lake cases. Under the lake, `l1` gives tanφs/tanθ = 1.1941, `l0` 0.48 times that, `lq1`
0.9431 and `le1` 1.1928 (overlapping `l1`). The shoreline cells (band) are not compared. (c) Maximum relative difference
between the output safety factor and the formula (bottom two: ratio of two cases). (d) Soil thickness of the interior
cells of configurations 6–8 (minimum to maximum) and the accepted ranges.

| Case | Quantity | Formula, expected | Computed |
|---|---|---|---|
| `u0`, `u1`, `d2` | safety factor (1064 cells) | 0.8246 | relative 1.6e-9; ratio of `u1` to `u0` differs by 0 |
| `g0`, `g1` | same | 0.9398–1.1429, 0.9098–1.1064 | 5.7e-8, 5.5e-8; ratio differs by 0.032 |
| `l0`, `l1` | safety factor (598 land, 364 lake cells) | land 0.5782, lake 0.5782, 1.1941 | 2.8e-9 to 4.8e-9; ratio under the lake differs by 1.065 |
| `lq1`, `le1` | same | lake 0.9431 (κ = 0.75), 1.1928 (κ = 0.999) | land 3.1e-8, 3.7e-8; lake 3.0e-9, 2.9e-8 |
| `m1`, `m0` | safety factor (1064 cells; 56 fluidised or next to them) | the two equal | ratio differs by 0; errors of hs, lowering, flow surface 0, 3.6e-15, 3.6e-15 m |
| `gdyn` | ledgers | 0 | solids 0, water 1.1e-13 m³, min dz −5.789 m (1167 cell-fluidisations) |
| `d1` | lowering, sd, hs, hg, h | 0.5, 1.5, 0.3, 0.45, 0.09 m | at most 3.6e-15 m; ledgers solids 0, water 6.8e-13 m³ |
| `w1`, `w0`, `w2` | interior sd | 1, 0, 0 m | 1, 0, 0 m (dz of `w1` 3.6e-15 m) |
| `flat` | number of cells judged; change of z, sd and hs | 0; 0 m | 0; 0 m |
| `n1`, `n0`; `f1`, `f0`, `k1`, `k0` | interior sd (two edge rows excluded) | > 1.4, < 1.2 m; the ranges above | 1.500, 1.000; 1.500, 1.000, 2.000, 1.000 m |

- Under the lake `le1` is only 0.11 % below the still-water value. In computations with lateral groundwater flow the
  subsurface storage under a lake falls short of capacity by about 10⁻⁶ per step, so computations with ponded areas
  need the safety factor to stay almost unchanged by that shortfall. An implementation that connects by whether the
  capacity is reached or not lowers both `lq1` and `le1` to the classical value 0.578 (developer.md §28.20).
- `m1` and `m0` check that the head of a cell carrying moving sediment is read at the flow surface. Reading it from the
  water depth $`h`$ alone would lower the head of the fluidised cells by $`h_s`$ = 0.3 m and change the safety factor of
  their neighbours by up to 45 % (developer.md §28.21).
- Edge cells have a different steepest slope from the interior (neighbours outside the domain are left out) and are
  judged differently. The 68 cells fluidised in `w1` are all edge cells; their dry safety factor is at least 1 and they
  fail by pore pressure.
- `f1` (a film 0.2 times the judged thickness) is judged and fluidised at the second update (Fs 0.948) and not judged
  under its own mass at the third. `k1` (0.6 times) is not judged at the second update (1200 cell-evaluations) and is
  stable at the third (Fs 1.071) once the film has returned to the slope. The test only brackets the ratio 0.5 for
  leaving cells unjudged between 0.2 and 0.6.

## Limitations

- The run-out distance, the shape of the deposit and the failed area of configurations 1–4 are not judged (no
  analytical solution). Item (4) of configuration 2 passes if a single slope cell has sd = 0.
- The safety factor is the cell-by-cell infinite-slope formula without lateral support. The retrogressive failure
  advances one column per terrain update, so its speed (Δx/`dt_geomorph` = 1 m/s) is set by the grid spacing and the
  update interval, not by physics.
- Configuration 2 does not match the failure condition (φs = 25°) and the flow condition (`db_phi` = 35°), so the failed
  mass cannot move and returns in place. Computations that let the failed mass flow follow "Matching the failure
  condition and the flow condition" in massflow §4.
- The comparison of the safety factor reaches only a relative 2e-6, the rounding of the single-precision (bil) output.
  The text Fs9999 has 4 decimals.
- Configurations 5–8 cover only planar slopes. On curved slopes and breaks, the steepest slope and the total-head
  gradient are facet-wise planar approximations whose error is not examined here. The dependence of the safety factor on
  the slope direction (0°, 22.5°, 45°) is checked by [test/dbonset](../../dbonset/en/README.md).
- The retained water $`w_r`$ is our own simplification without a state variable; what cannot be taken on deposition is
  only counted as the shortfall $`S`$.
- The runout of the collapsed mass in configuration 4 (saturated) is sensitive to rounding. With an `-Ofast` build
  (`OPT = fast` in `make.inc`), the largest deposit outside the failure area is 0.288 m (0.315 m with the default
  build) and w_r Σdz is −17.1 m³ (−16.9 m³). The criteria pass with both builds.

## How to run

```
make
./Run.sh            # serial (configurations 1–4 and the 23 cases of 5–9, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks; default 2)
python3 Fig.py      # draws Figures 1–4 into figs/ (python3 Fig.py en draws the English ones into en/figs/)
```

There is no comparison with a reference. `Check_slide.py` and `Check_slide_fs.py` decide pass or fail. `Run.sh` copies
the final state of each configuration to `save*_serial/` (together with Fs9999, D9999 and F9999 of configuration 2,
Fs9999 of configuration 3 and `Fs0001.bil` of configurations 5–9), and `Run_MPI.sh` compares the MPI `state.dat` and these
outputs byte by byte with the serial results. The hazard outputs are not in `state.dat`, so the output files themselves
are compared (developer.md §28.9). In the default build a difference fails the run; in a `make OPT=fast` build it only
warns (developer.md §172.2).

| File | Contents |
|---|---|
| `param.txt`, `param_fs.txt`, `param_fs2.txt` | configurations 1, 2, 3 |
| `param_wet.txt` | configuration 4, saturated (Run.sh makes the dry `param_wetdry.txt` with sed) |
| `make_dbinit.py` | failure-depth distribution `dbinit.txt` (configurations 1, 4) |
| `make_fs.py` | inputs `d_fs/` and settings `p_fs_*.txt` of configurations 5–9 (23 cases; the argument `list` prints the names) |
| `Check_slide.py`, `Check_slide_fs.py` | criteria of configurations 1–4 and 5–9 (the latter keeps its constants paired with `make_fs.py`) |
| `Run.sh`, `Run_MPI.sh` | input generation, runs, checks |
| `Fig.py` | Figures 1–4 (uses functions of `Check_slide_fs.py`) |
| `save*/`, `result*/` | final states and outputs; configurations 1 and 2 both write `result/`, so the outputs of configuration 2 remain |
| `Screen*.log` | screen output (the Check reads the shortfall of retained water of configuration 4 from it) |

## Related documents

- [Mass flows](../../../docs/en/users_guide/massflow.md) §4 (instantaneous fluidisation, slope-stability test, options) and §3 (exchange of retained water, `f_dbwet = 3`)
- The section "Debris flow / landslide" of [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — `fn_dbinit`, `f_slide`, hazard output `f_out_fs`
- The Green-Ampt section of [Groundwater](../../../docs/en/users_guide/gwflow.md) — infiltration and initial saturation `gw_sat0`
- developer.md §28.1 (structure), §28.9 (hazard outputs), §28.17 (retained water and initial groundwater), §28.19 (options), §28.20 and §28.21 (head under a lake), §28.24, §136 (`f_slide_noflow`)
  and §256.5 (the final message when no cell is judged)
- [test/debris](../../debris/en/README.md) (retained water in configuration 8), [test/dbonset](../../dbonset/en/README.md) (slope direction and safety factor), [examples/debris_dam](../../../examples/debris_dam/en/README.md) (landslide dam)

## References

[^montgomery94]: Montgomery, D. R. and Dietrich, W. E. (1994): A physically based model for the topographic control on shallow landsliding. *Water Resour. Res.*, 30, 1153–1171. (SHALSTAB)
[^tarboton97]: Tarboton, D. G. (1997): A new method for the determination of flow directions and upslope areas in grid digital elevation models. *Water Resour. Res.*, 33(2), 309–319. (D∞)
[^green11]: Green, W. H. and Ampt, G. A. (1911): Studies on soil physics, 1. The flow of air and water through soils. *J. Agric. Sci.*, 4, 1–24.
