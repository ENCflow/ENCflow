# test/wfswash — Swash-zone transport (f_wfswash): empirical cross-shore and longshore formulas on the shoreline faces, equilibrium slope, runup limit, conservation

> English mirror of test/wfswash/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The phase-averaged wave field (`fn_wavefield`) stops short of the shoreline, so `f_wfswash = 1` gives empirical formulas for the
net transport integrated over one swash cycle on the shoreline faces (between a wet cell and a dry cell on higher ground): the
cross-shore part is Eq. (8) of Larson et al. 2004, the longshore part Eq. (4) of Larson & Wamsley 2007, and the runup height the
swash part of Eq. (19) of Stockdon et al. 2006. This test compares the amount of one bed update on a north-south shoreline and on a
45° shoreline, in double precision, with values that `Check_wfswash.py` builds independently with the same formulas from the initial
bed and wave heights, and it checks the approach to the equilibrium slope, the runup limit, the longshore total, no change in front of
a cliff, sediment conservation in a closed basin, byte-identical restart and the stops on invalid settings. The case has no reference.
The mechanism is in the chapter [Coastal wave field](../../../docs/en/users_guide/wavefield.md#swash-zone-transport-f_wfswash) and
§9 of [its explanation](../../../docs/en/users_guide/wavefield_models.md#9-swash-zone-transport-f_wfswash).

The amount of one update agrees with the formula to a relative 4.9e-15 on the north-south shoreline and to 2.6e-7 per cell on the
45° shoreline (7.3e-15 or less except 6 cells near the corners), and the amount per unit length of the 45° shoreline agrees with the
formula value of an axis-aligned shoreline to a relative 5.57e-9. A foreshore milder than equilibrium (face slope 0.025) steepens to
0.0491 and a steeper one (0.15) flattens to 0.1240, both towards the equilibrium slope 0.1 without passing it, and the northward total
under oblique waves agrees with the formula $`Q_l T`$ to a relative 1.6e-6.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: section of the four foreshores and close-up of the shoreline, plan of obl and cliff, plan of diag, wave-height time series of flow](figs/setup.webp)

**Figure 1** Setup. (a) Section (row 0; uniform alongshore; land clipped). Four foreshores; the waves enter from the west side and the
shoreline is the face between column 44 (wet cell) and column 45 (dry cell). Rows and columns are numbered from 0 as in
`Check_wfswash.py` (row 0 is the north end). (b) Near the shoreline. The dashed line is the runup limit, the runup height R (exposure
E = 1) above the water level of the shoreline cell (η = 0). mild is milder than equilibrium, so the transport is onshore; eq is at
equilibrium, so it is 0; steep is steeper, so it is offshore; and cliff has no flux because the cliff top is above the runup limit.
(c) Plan of obl and cliff (16 rows). Under waves incident at 20°, the volume gained by the north half (rows 0-7) and the change of
the middle rows 6-9 are judged. (d) Plan of diag. The 1/40 beach is rotated by 45° and the waves come from the north-west. The yellow
cells are the window where the amount per unit length is judged (dry cells i + j = 65 with i = 10-49). (e) Offshore wave-height time
series of flow and the time at which the restart round trip (rt1 → rt2) is split.

| Item | Value |
|---|---|
| Domain | 60 columns × 8 rows (rate, eq, mild, steep, flow), 60 columns × 16 rows (obl, cliff), 60 × 60 (diag). Δx = Δy = 5 m. Offshore to the west, land to the east (diag: offshore to the north-west) |
| Bed | `z_*.txt` written by `make_z.py`. mild: uniform slope 1/40 ($`z_i = (i - 44.5)/8`$; shoreline cell −0.0625 m, dry cell +0.0625 m). eq: foreshore (i ≥ 41) at 0.1 (0.5 m per cell), 1/40 offshore. steep: foreshore at 0.15. cliff: the land side (i ≥ 45) of eq made a cliff (top 2.0 m, then 0.5 m per cell). diag: the 1/40 beach rotated by 45° |
| Water and flow | At rest at still water level 0 (`f_htype = 2`). Flow boundaries: long-wave radiation on the west, lateral Neumann on the north and south (diag: long-wave radiation on the west and north); flow has walls on all four sides |
| Waves | Random waves $`H_{m0}`$ = 1 m, T = 8 s, unidirectional (`wf_spread = 0`). Direction 0° (normal incidence), 20° for obl and cliff, 315° for diag. `wf_bc_side`: incident on the west, absorbing on the east, lateral Neumann on the north and south (diag: incident on the west and north, absorbing on the east and south). Except flow, `wf_flow = 0` (the waves do not act on the flow; the still water level stays) |
| Waves of flow | Wave-height time series 0.8 → 1.2 m (30 min; Figure 1 (e)), direction 20°, directional spread 20°, waves on the flow `wf_flow = 2`, with roller |
| Swash transport | `f_wfswash = 1`, `wfswash_tanbe = 0.1`. $`K_c`$ = 1.6e-3, $`K_l = K_c`$, $`\phi_m`$ = 30° (defaults) |
| Bed load, suspension | `f_wfsed = 1` (prerequisite). Bed load by MPM[^mpm48] (`f_qbform = 2`, grain size 0.2 mm, porosity 0.4). Except flow, `fluv_tausc = 100` stops the bed load so that only the swash transport acts. flow uses `fluv_tausc = 0.05` and suspension (`f_suspend = 1`, 0.2 mm) |
| Bed updates | `dt_geomorph = 5` s. morfac 10 for eq, mild and steep, 5 for flow, 1 otherwise |
| Time | dt = 0.25 s (Courant number 0.44 at the offshore depth of 7.9 m of steep, the deepest; with 0.5 s = 0.88 the small long waves that the bed updates make at the shoreline grow at the offshore boundary and stop the run; a computation not in Run.sh, developer.md §90.21). rate and diag 5 s (one update), eq, obl and cliff 600 s, mild, steep and flow 1800 s |
| Output | `save_*/state.dat` (final z, h and suspended volume $`h_s`$; double precision); initial wave height Wh, depth H and mean direction Wa in `result_*/` (single-precision bil) |

There are 8 configurations plus the restart round trip and the invalid settings (the item numbers are those of the pass criteria).

| Configuration | Bed, waves | Time | What it checks | Items |
|---|---|---|---|---|
| rate | mild, 0° | 5 s (one update) | The amount of one update agrees with the formula | 1 |
| diag | 1/40 rotated by 45°, 60 × 60, 315° | 5 s (one update) | Independence of the shoreline orientation | 2 |
| eq | eq (foreshore 0.1), 0° | 600 s × morfac 10 | No change at the equilibrium slope | 3 |
| mild | mild, 0° | 1800 s × morfac 10 | Onshore build-up (berm) and the runup limit | 4 |
| steep | steep (foreshore 0.15), 0° | 1800 s × morfac 10 | Offshore transport (the foreshore is cut back and flattens) | 5 |
| obl | eq, 20°, 16 rows | 600 s | The longshore total agrees with the formula | 6 |
| cliff | cliff, 20°, 16 rows | 600 s | No change on a shoreline without a swash zone (in front of a cliff) | 7 |
| flow | mild, closed basin, wave-height time series, waves on the flow, bed load and suspension | 1800 s × morfac 5 | Sediment conservation and the runup limit when coupled | 8 |
| rt1 → rt2 | flow saved at 930 s and restarted | 1800 s | Byte-identical with the straight run | 9 |
| bad1-bad4 | no `f_wfsed`, no `wfswash_tanbe`, `wfswash_tanbe = 0.6` (≥ tanφ_m), `f_wfswash = 2` | — | The run stops | 10 |

## Theory

**Runup height (swash part of Eq. (19) of Stockdon et al. 2006).** Of the 2 % exceedance runup $`R_2 = 1.1(\langle\eta\rangle + S/2)`$
of Stockdon et al.[^stockdon06], the setup $`\langle\eta\rangle`$ is resolved by the flow and is in the water level $`\eta_w`$ of the
shoreline cell, so only the swash part is measured from $`\eta_w`$.

```math
R = 1.1\,\frac{S}{2},\qquad S = \sqrt{H_0 L_0\left(0.563\,\beta^2 + 0.004\right)},\qquad H_0 = E\,H_{inc},\qquad L_0 = \frac{g T^2}{2\pi}
```

β is the magnitude of the central-difference slope of the shoreline cell (capped at 0.9 tanφ_m), $`H_{inc}`$ the incident wave height
at the offshore boundary (not converted back to deep water) and T the representative period. Here $`L_0`$ = 99.82 m, and R = 0.3625 m
for β = 0.025 of mild, 0.5392 m for 0.1 of eq, 0.7094 m for 0.15 of steep and 1.186 m for 0.275 of cliff.

**Exposure (original to ENCflow).** To reduce the runup on shorelines that waves hardly reach, $`H_0`$ is multiplied by the largest
ratio of the wave height to the saturated wave height over the wave cells within ±2 cells of the shoreline cell.

```math
E = \min\left[1,\ \max_{-2 \le a,\,b \le 2}\frac{H_{i+a,\,j+b}}{\min\left(H_{inc},\ \gamma_s\,h_{i+a,\,j+b}\right)}\right],\qquad \gamma_s = \sqrt{2}\,\gamma_{max}
```

On an open beach the wave height in the surf zone saturates at $`\gamma_s h`$, so E = 1 (E = 1 in every configuration of this test).

**Cross-shore (Eq. (8) of Larson et al. 2004).** The net transport over one swash cycle of a bed load proportional to the cube of the
velocity on a frictionless ballistic swash (Larson et al.[^larson04]; positive offshore, bulk volume per unit width).

```math
q_c = K_c\, 2\sqrt{2g}\, R^{3/2}\left(1 - \frac{z}{R}\right)^2 \frac{\tan\phi_m}{\tan^2\phi_m - \tan^2\beta}\,(\tan\beta - \tan\beta_e)
```

z is the height of the ground of the dry cell above the water level of the shoreline cell, $`z = \max(z_d - \eta_w, 0)`$, and there is
no flux if z ≥ R (deposits do not exceed $`\eta_w + R`$). tanβ is the magnitude of the mean G of the central-difference slopes of the
two cells across the face. A foreshore milder than equilibrium (tanβ < tanβ_e) gives onshore transport, a steeper one offshore, and
the equilibrium slope 0. At the shoreline of mild (z = 0.0625 m, tanβ = 0.025), $`q_c`$ = −2.756×10⁻⁴ m²/s. Larson et al. calibrated
$`K_c`$ with R from the formulas of Mayer & Kriebel (1994)[^mk94] and Hunt (1959)[^hunt59] (significant wave height); the combination
with the swash of Stockdon et al. is original to ENCflow.

**Mapping onto the grid (original to ENCflow).** A shoreline cell w is a wet cell that has a dry cell d on higher ground among its
four neighbours. The flux is put only on the four-neighbour faces k (w → d): the projection of $`\hat{n} = G/\lvert G\rvert`$
(landward) onto the face direction $`\hat{e}_k`$ times the side length $`\ell_k`$ of the cell (Δy for faces normal to x, Δx for faces
normal to y).

```math
F_k = -q_c\,(\hat{n}\cdot\hat{e}_k)\,\ell_k\quad(\hat{n}\cdot\hat{e}_k > 0),\qquad \Delta z_d = \frac{F_k\,\Delta t}{\Delta x\,\Delta y},\qquad \Delta z_w = -\Delta z_d
```

On a north-south shoreline $`\hat{n}\cdot\hat{e}_k = 1`$, so $`\Delta z_d = -q_c\,\Delta t/\Delta x`$ (item 1). On a 45° shoreline
(Δx = Δy) a dry cell touches wet cells on two faces, west and north, both with $`\hat{n}\cdot\hat{e}_k = 1/\sqrt{2}`$. One dry cell
covers a shoreline length of $`\sqrt{2}\,\Delta x`$, so the amount per unit length is the same as on an axis-aligned shoreline (item 2).

```math
\Delta z_d = 2\,\frac{-q_c\,(1/\sqrt{2})\,\Delta y\,\Delta t}{\Delta x\,\Delta y} = -\sqrt{2}\,\frac{q_c\,\Delta t}{\Delta x},\qquad
\frac{\Delta z_d\,\Delta x\,\Delta y}{\sqrt{2}\,\Delta x} = -q_c\,\Delta t
```

Using the diagonal faces as well would give, on a coarse grid, $`1/\sqrt{2}`$ of the axis-aligned value on a 45° shoreline, because some
of the diagonal faces (whose far cell is two steps up, above the runup) get 0 (developer.md §90.21). To prevent overshoot of the explicit
scheme, the model limits the deposit of one onshore face by the margin to the runup limit, and both directions by `fluv_dzmax` (at the
flux stage, so conservation holds).

**Longshore (Eq. (4) of Larson & Wamsley 2007).** An oblique swash has the alongshore initial velocity $`v_s = u_s\tan\theta`$ (θ is the
angle between the shoreline normal and the wave direction), with no gravitational deceleration alongshore. The local transport of
Larson & Wamsley[^lw07] is proportional to $`u_o^2 v_o\,t_o/T = u_s^2 v_s (1 - z/R)^{3/2}`$ with $`u_o = u_s\sqrt{1 - z/R}`$,
$`t_o/T = \sqrt{1 - z/R}`$ and $`v_o = v_s`$. With $`z = x\tan\beta`$, the total integrated over the width of the swash zone is carried
along the shoreline.

```math
Q_l = K_l\,\frac{\tan\phi_m}{\tan^2\phi_m - \tan^2\beta}\,\frac{u_s^2\,v_s}{g}\,\frac{2}{5}\,\frac{R}{\tan\beta}\left[1 - \left(1 - \frac{W_s\tan\beta}{R}\right)^{5/2}\right],\qquad
W_s = \min\left(\frac{R}{\tan\beta},\ \Delta\right),\qquad u_s = \sqrt{2gR}
```

Δ = min(Δx, Δy). θ is the angle between the shoreline normal and the $`H^2`$-weighted mean wave direction of the wave cells within
±2 cells of the shoreline cell; at 80° or more there is no longshore transport. The model puts the vector $`(Q_l/W)\,\hat{t}`$ on the
shoreline cell (W is the band width; original to ENCflow) and passes it to the faces in 8 directions by the projection of the mean of
the two cells. On a straight shoreline with uniform waves the amount through a section of the band is $`Q_l`$, and it stops at the
north and south ends, so the volume gained by the north half is $`-Q_l T`$ (item 6; $`Q_l < 0`$ is northward). The longshore vector is
put only on shoreline cells where one of the dry four-neighbours on higher ground is within the runup ($`z_d - \eta_w < R`$), so nothing
moves on a shoreline in front of a cliff (item 7).

**Equilibrium and conservation.** $`q_c`$ is proportional to tanβ − tanβ_e, so eq (tanβ = tanβ_e, and θ = 0 under normal incidence)
does not move (item 3). In mild and steep the foreshore moves towards the equilibrium slope; that it does not pass it is checked by the
criteria (items 4, 5). The gain and loss of the two cells of a face cancel, so the face fluxes conserve the total, and in flow, together
with the ledger of the suspension (water column in hydraulic time, bed × morfac), the following is conserved (item 8).

```math
\mathrm{morfac}\sum_{\mathrm{cells}} h_s + (1 - \lambda)\sum_{\mathrm{cells}}\Delta z = 0
```

| Symbol | Meaning | Unit |
|---|---|---|
| R, S | Runup height (swash part, from the water level of the shoreline cell), swash excursion | m |
| $`H_0`$, $`H_{inc}`$ | Wave height used for the runup, incident wave height at the offshore boundary (`wf_hm0`) | m |
| $`L_0`$, T | Deep-water wavelength $`gT^2/2\pi`$, representative period (`wf_trep`) | m, s |
| β, tanβ, tanβ_e | Slope of the shoreline cell, magnitude of the mean slope across the face, equilibrium foreshore slope (`wfswash_tanbe`) | — |
| E | Exposure (original to ENCflow) | — |
| $`\gamma_s`$, $`\gamma_{max}`$ | Saturation ratio ($`\sqrt{2}\gamma_{max}`$), breaking-limit ratio (`wf_gammax` = 0.6) | — |
| H, h | Significant wave height and depth of a wave cell | m |
| $`q_c`$ | Net cross-shore transport (bulk volume per unit width; positive offshore) | m²/s |
| $`K_c`$, $`K_l`$, $`\phi_m`$ | Cross-shore and longshore transport coefficients (`wfswash_kc`, `wfswash_kl`), friction angle of a moving grain (`wfswash_phim`) | —, —, ° |
| z, $`\eta_w`$ | Height of the ground of the dry cell above the water level of the shoreline cell, water level of the shoreline cell | m |
| $`\hat{n}`$, $`\hat{e}_k`$, $`\ell_k`$ | Landward unit normal, direction of face k, side length of face k | —, —, m |
| $`F_k`$ | Flux of face k (bulk volume; positive landward) | m³/s |
| $`\Delta z_d`$, $`\Delta z_w`$ | Bed change of the dry cell and of the wet cell (bulk) | m |
| Δt | Time of a bed update (`dt_geomorph` × morfac) | s |
| $`Q_l`$ | Longshore total of the swash zone (bulk; positive southward) | m³/s |
| $`u_s`$, $`v_s`$ | Cross-shore and alongshore initial velocity of the swash | m/s |
| θ | Angle between the shoreline normal and the mean wave direction | ° |
| $`W_s`$, Δ | Width of the swash zone integrated, shorter side of the cell | m |
| $`h_s`$ | Suspended volume (per cell area; solid) | m |
| λ, morfac | Porosity (`fluv_porosity` = 0.4), morphological acceleration factor | — |

## Pass criteria

Items 1-8 are judged by `Check_wfswash.py` and items 9 and 10 by `Run.sh`; if any of them fails, `Run.sh` stops (exit code 1). Δz is
the difference between z of the final `save_*/state.dat` and the initial `z_*.txt`, and $`\Delta z^p`$ is the change of one update
(bulk) built with the face rule above from the initial bed and the initial output (Wh and H of `result_*/`; single precision). The wet
cell of the shoreline is column 44 and the dry cell column 45.

**1. rate.** The prediction agrees with the 1-D formula ($`\lvert \Delta z^p_{3,45} + q_c\,\Delta t/\Delta x\rvert < 10^{-15}`$), the
direction is onshore ($`\Delta z^p_{3,45} > 0`$, $`\Delta z^p_{3,44} < 0`$), and the relative error of the cells with a non-zero
prediction and the change of the other cells satisfy the following. $`q_c`$ is taken at the shoreline of row 3, with E from the output
wave heights.

```math
\max_{\Delta z^p \ne 0}\frac{\lvert \Delta z - \Delta z^p\rvert}{\lvert \Delta z^p\rvert} < 10^{-6},\qquad \max_{\Delta z^p = 0}\lvert\Delta z\rvert = 0
```

**2. diag.** The same relative error below 1e-6, $`\max\lvert\Delta z\rvert`$ of the other cells below 1e-9 m (allowing the longshore
flux that appears near the absorbing corners, where the mean wave direction deviates from 315° at round-off level), and the amount per
unit length in the window (dry cells i + j = 65, the 40 cells with i = 10-49) satisfies the following. $`q_c`$ is taken with E = 1,
tanβ = 1/40 and z = $`z_{35,30}`$ = 0.0442 m.

```math
\left\lvert \frac{\sum_{\mathrm{window}}\Delta z\,\Delta x\,\Delta y}{40\sqrt{2}\,\Delta x\,(-q_c\,\Delta t)} - 1\right\rvert < 10^{-6}
```

**3. eq.** $`\max\lvert\Delta z\rvert`$ < 1e-12 m.

**4, 5. mild and steep (common).** Moved volume $`V = \tfrac{1}{2}\sum\lvert\Delta z\rvert\,\Delta x\,\Delta y`$ > 1 m³, conservation
$`\lvert\sum\Delta z\,\Delta x\,\Delta y\rvert < 10^{-9}\max(V, 1)`$ m³, $`\max\lvert\Delta z\rvert`$ outside the two shoreline
columns (44, 45) < 1e-8 m, row difference $`\max_{j}\lvert\Delta z_{j,i} - \Delta z_{3,i}\rvert`$ < 1e-8 m (i = 44, 45), the direction
(mild $`\Delta z_{3,45} > 0`$ and $`\Delta z_{3,44} < 0`$, steep the reverse), and the shoreline face slope s (magnitude of the mean
of the central-difference slopes of columns 44 and 45 in row 3; initial $`s_0`$, final $`s_1`$) moves towards the equilibrium slope
without passing it. The bound 1e-8 m is a regression bound with a margin over the present value, not a value derived from theory (a
limitation of the lateral Neumann boundary faces; §4.4 of [Advection schemes](../../../docs/en/users_guide/advection.md), developer.md
§113.9).

```math
\mathrm{mild}:\ s_0 < s_1 \le \tan\beta_e + 10^{-9},\qquad \mathrm{steep}:\ \tan\beta_e - 10^{-9} \le s_1 < s_0
```

In mild, in addition, the top of the deposit stays below the runup limit and above the next dry cell (a berm). $`\eta_w`$ is z + h of
(3, 44) at the end, and R is taken with E = 1 and the final slope of (3, 44).

```math
z_{3,45} \le \max(\eta_w,\ 0) + R,\qquad z_{3,45} > z^0_{3,46}
```

**6. obl.** With $`Q_l`$ from the initial Wh, H and Wa at the shoreline cell (7, 44) (T = 600 s) and the volume changes $`V_N`$ and
$`V_S`$ of the north half (rows 0-7) and the south half (rows 8-15),

```math
Q_l < 0,\quad V_N > 0,\qquad \left\lvert\frac{V_N}{-Q_l\,T} - 1\right\rvert < 10^{-4},\qquad \lvert V_N + V_S\rvert < 10^{-9}\ \mathrm{m^3},\qquad \max_{6 \le j \le 9}\lvert\Delta z\rvert < 10^{-5}\ \mathrm{m}
```

**7. cliff.** The height of the cliff top above the water level of the shoreline cell,
$`z_r = z^0_{7,45} - (z^0_{7,44} + H_{7,44})`$ (H is the output depth), is above R, and under oblique waves for which the same formula
would give $`\lvert Q_l\rvert T`$ > 1 m³, $`\max\lvert\Delta z\rvert`$ < 1e-12 m.

**8. flow.** All values are finite, $`\sum\lvert\Delta z\rvert`$ > 1e-2 m, the conservation below holds, and there is at least one dry
cell (h ≤ 0.001 m) with Δz > 1e-9 m, and in every such cell z is at most the largest $`\eta + R`$ (E = 1, $`H_{inc}`$ = 1.2 m = the
maximum of the time series) of the wet four-neighbours on lower ground.

```math
\left\lvert \mathrm{morfac}\sum h_s + (1 - \lambda)\sum \Delta z\right\rvert < 10^{-10}\sum\lvert\Delta z\rvert
```

**9. Restart.** `save_rt/state.dat`, `swflow_enc.dat`, `wavefield.dat` and `result_rt2/Z9998.bil`, `Hs9998.bil` of rt1 → rt2 are
byte-identical with the files of the straight run (flow) (`cmp`). The incident wave height is passed every step as a function of time,
so it is not saved.

**10. Invalid settings.** bad1-bad4 stop with a non-zero exit code, and the screen output contains "f_wfswash requires f_wfsed=1",
"f_wfswash requires wfswash_tanbe", "wfswash_tanbe must be in" and "f_wfswash must be 0 or 1", respectively.

`Run_MPI.sh` judges items 1-8 and 9 at the same number of ranks, and, if the number of ranks is not 1, checks that `save_*/state.dat`
and `result_*/Z9998.bil` of the 8 configurations are byte-identical with np = 1 of the same binary (item 10 is not run).

## Results

![Results: one update of rate, the 45° shoreline of diag, relative error per cell](figs/result_rate.webp)

**Figure 2** One bed update (items 1, 2). (a) Row 3 of rate. The gain of the dry cell (column 45) and the loss of the wet cell (column
44) coincide with the formula (circles), and the other cells are 0. (b) Cells along the shoreline of diag. A dry cell receives over two
faces, and so does a wet cell; the wet cells at the two ends have one face. (c) Relative error per cell between the model and the
formula. Gray is the tolerance (< 1e-6); all but 6 cells near the corners are below 1e-14, and the maximum is in the corner cells of
the domain.

![Results: sections of mild, steep and flow, and the change outside the shoreline cells](figs/result_profile.webp)

**Figure 3** Foreshore sections (items 4, 5, 8). (a) mild. A berm one cell wide forms on the dry cell (column 45), its top below the
runup limit (dashed). (b) steep. The dry cell (column 45) is cut down below the still water level, and the next dry cell (column 46)
is above the runup limit, so it stops. (c) flow. The setup raises the water level at the shoreline, column 45 is submerged and eroded,
and column 46 gains (the dashed line is the limit for $`H_{inc}`$ = 1.2 m). (d) Largest |Δz| per column (circles) and row difference
(triangles) of mild and steep. Outside the two shoreline columns and for the row difference the values are within the gray tolerance
(< 1e-8 m).

![Results: change per row and largest change of obl, longshore total of obl and cliff](figs/result_longshore.webp)

**Figure 4** Longshore transport (items 6, 7). (a) Volume change per row of obl. Sand accumulates in the north end row and the south
end row is eroded. (b) Largest |Δz| per row (log). The end changes spread inward, and the middle rows 6-9 are within the tolerance
(< 1e-5 m). (c) Gain of the north half and the formula $`-Q_l T`$. obl agrees, and cliff is 0 where the formula without the swash-zone
condition would move 7.23 m³.

| Item | Quantity | This run | Tolerance |
|---|---|---|---|
| 1. rate | Relative error of the shoreline cells (16 cells) | 4.9e-15 | < 1e-6 |
| 1. rate | $`\max\lvert\Delta z\rvert`$ of the other cells | 0 | = 0 |
| 2. diag | Relative error of the shoreline cells (109 cells) | 2.6e-7 | < 1e-6 |
| 2. diag | $`\max\lvert\Delta z\rvert`$ of the other cells | 2.4e-11 m | < 1e-9 m |
| 2. diag | Relative difference of the amount per unit length in the window | 5.57e-9 | < 1e-6 |
| 3. eq | $`\max\lvert\Delta z\rvert`$ | 0 | < 1e-12 m |
| 4. mild | Moved volume, conservation | 48.2393 m³, 1.6e-14 m³ | > 1 m³, < 4.8e-8 m³ |
| 4. mild | Outside the shoreline, row difference | 4.4e-10 m, 1.8e-9 m | < 1e-8 m |
| 4. mild | Face slope $`s_0 \to s_1`$ | 0.0250 → 0.0491 | at most 0.1 |
| 4. mild | Top, runup limit, next dry cell | 0.3037 m, 0.4022 m, 0.1875 m | top at most the limit and above the next cell |
| 5. steep | Moved volume, conservation | 51.9240 m³, 6.8e-14 m³ | > 1 m³, < 5.2e-8 m³ |
| 5. steep | Outside the shoreline, row difference | 1.4e-11 m, 2.0e-10 m | < 1e-8 m |
| 5. steep | Face slope $`s_0 \to s_1`$ | 0.1500 → 0.1240 | at least 0.1 |
| 6. obl | North half, $`-Q_l T`$ (relative difference) | 2.207459 m³, 2.207462 m³ (1.6e-6) | < 1e-4 |
| 6. obl | North + south, middle rows | 2.4e-14 m³, 1.5e-6 m | < 1e-9 m³, < 1e-5 m |
| 7. cliff | Height of the cliff top, R | 2.0000 m, 1.18594 m | height > R |
| 7. cliff | $`\lvert Q_l\rvert T`$, $`\max\lvert\Delta z\rvert`$ | 7.23 m³, 0 | > 1 m³, < 1e-12 m |
| 8. flow | Conservation residual ($`\sum\lvert\Delta z\rvert`$ = 11.3045 m) | 6.6e-14 | < 1.1e-9 |
| 8. flow | Deposits on dry cells, largest difference from the limit | 8 cells, −0.1819 m | at least one, at most 0 |
| 9. Restart | 5 files | byte-identical | identical |
| 10. Invalid settings | 4 kinds | all 4 stop | stop |

- **One update (Figure 2).** In rate the dry cell gains +2.756227e-4 m and the wet cell loses the same ($`q_c`$ = −2.756227e-4 m²/s,
  R = 0.362505 m, z = 0.0625 m, E = 1), in agreement with the formula at round-off level. In diag z = 0.0442 m, so
  $`q_c`$ = −3.102850e-4 m²/s; a dry cell gains +4.388e-4 m over two faces, a wet cell loses −4.388e-4 m, and the wet cells at the two
  ends −2.194e-4 m. Of the 109 cells, 103 are at 7.3e-15 or less, and the remaining 6 cells (3 near each of the corners
  (i, j) = (59, 5) and (5, 59)) are 5.4e-8 to 2.6e-7. At the corners, cells that are not shoreline cells also move by 2.4e-11 m, and the
  differences near a corner sum to 0 (at the 1e-17 level), so it is an exchange among a few cells. The cause is not isolated (the
  comment in `Check_wfswash.py` attributes it to the longshore flux that appears near the absorbing corners, where the mean wave
  direction deviates from 315° at round-off level).
- **Foreshore sections (Figure 3 (a)(b)).** In mild only the two shoreline cells move, by ±0.2412 m, and a berm with its top at
  0.3037 m forms below the runup limit 0.4022 m. As the top approaches the limit, $`(1 - z/R)^2`$ becomes small (0.06 at the end) and
  the transport slows down. In steep the dry cell moves by −0.2596 m and the wet cell by +0.2596 m; the dry cell falls below the still
  water level (−0.0096 m), the shoreline moves landward, and the next dry cell (1.0 m) is above the runup limit (0.62 m), so it stops.
  On this coarse grid both stop before reaching the equilibrium slope 0.1 (face slopes 0.0491 and 0.1240).
- **Uniformity alongshore (Figure 3 (d)).** The row difference of mild, 1.8e-9 m, is 1/5.5 of the tolerance 1e-8 m, the criterion with
  the smallest margin after the relative error of diag (2.6e-7; 1/3.8 of the tolerance). Rows j and 7 − j agree to 2e-12 m or less
  (symmetric about the middle alongshore), and developer.md §113.9, finding the same shape when the domain is extended alongshore,
  attributes it to a deterministic difference caused by the lateral Neumann boundary faces not using the four-value rules of the
  advection term, not to round-off growth. steep gives 2.0e-10 m.
- **Longshore (Figure 4).** In obl the wave direction at the shoreline is 9.677° from the normal (northward), E = 1, R = 0.53925 m and
  $`Q_l`$ = −3.679104e-3 m³/s. The north end row gains +1.736 m³ (Δz up to 0.047 m), the south end row loses the same, and the change
  spreads slowly inward from the ends (the middle rows 6-9 move by 1.5e-6 m). North + south = 2.4e-14 m³, so no sediment leaves through
  the north and south sides.
- **Cliff (Figure 4 (c)).** The runup height of cliff is 1.18594 m (slope 0.275 at the shoreline cell), which does not reach the cliff
  top at 2.0 m, so there is no swash zone and the bed does not change at all. The same waves and formula alone would give
  $`Q_l`$ = −1.206e-2 m³/s (7.23 m³ in 600 s).
- **Coupled (Figure 3 (c)).** In flow the setup raises the water level at the shoreline to 0.13 m (row 3); the original dry cell (column
  45) is submerged and eroded by 0.15-0.24 m, and the 8 cells of column 46 build up by 0.18-0.21 m (all at least 0.18 m below the limit).
  Offshore (up to column 44) the bed load and suspension move the bed by −0.12 to +0.05 m, and at the end $`\sum h_s`$ = 0.652 m (sum over
  the cells) is in the water column. The conservation residual is 6.6e-14. The limit uses the largest $`H_{inc}`$ = 1.2 m of the time
  series and E = 1, so the criterion is looser than the limit at each time.
- **Restart, invalid settings.** The 5 files of the restart round trip are byte-identical, and the 4 invalid settings stop, each for its
  own reason.

## Limitations

- `Check_wfswash.py` is an independent implementation of the same formulas as the model, so items 1, 2 and 6 check that the formulas and
  the mapping onto the grid are correctly coded. They do not check the physical accuracy of the empirical formulas (the coefficients
  $`K_c`$ and $`K_l`$ are calibrations against field observations of fine sand), and there is no comparison with laboratory or field data.
- The exposure E is 1 in every configuration, so this test does not check the reduction of the runup on shorelines that waves hardly
  reach (shadows, inside channels). The combination of the swash of Stockdon et al. with $`K_c`$ of Larson et al. is original, and the
  meaning of the value of $`K_c`$ may shift by the difference in the definition of R.
- Except flow, the waves do not act on the flow (`wf_flow = 0`), so the still water level stays at 0 with no setup (a warning is printed
  at start). The runup limit including the setup is checked only by flow.
- The cross-shore flux is put only on the shoreline face and the slope is a central difference over two cells, so on a coarse grid the
  deposition and erosion gather on the one cell next to the shoreline, and the foreshore stops before reaching the equilibrium slope (mild,
  steep). This test does not examine the dependence on the grid spacing.
- The longshore criteria use only a straight shoreline with uniform waves. The band width W on oblique shorelines, the 80° cut-off and
  curved shorelines are not checked (diag has normal incidence, so there is no longshore transport).
- The dependence on the time step (stopping with dt = 0.5 s) is not checked by Run.sh.
- `Run_MPI.sh` compares with np = 1 of the same MPI binary, not with the serial binary. Some configurations have 8 rows, so np ≤ 4 (at
  least 2 rows per rank).

## How to run

```
make
./Run.sh            # bed generation → 10 runs → items 1-10 (about 40 s or less on 1 thread)
./Run_MPI.sh 2      # MPI (np ≤ 4; items 1-9 and byte comparison with np = 1)
python3 Fig.py      # draws Figures 1-4 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

There is no reference; pass/fail is decided by the exit code of `Run.sh` (the 8 items of `Check_wfswash.py`, the byte comparison of the
5 restart files and the 4 stops on invalid settings). CI runs serial and MPI (np = 2) on every push. `Fig.py` reads `save_*/`,
`result_*/` and `z_*.txt` left by `Run.sh`.

| File | Content |
|---|---|
| `make_z.py` | Generates the beds `z_*.txt` (run first by `Run.sh`) |
| `param_rate.txt`-`param_flow.txt` | Parameters of the 8 configurations (rate, diag, eq, mild, steep, obl, cliff, flow) |
| `param_rt1.txt`, `param_rt2.txt` | Restart round trip (flow split at 930 s) |
| `param_bad1.txt`-`param_bad4.txt` | Invalid settings (to check the stops) |
| `Run.sh`, `Run_MPI.sh` | Runs and criteria (items 1-10; MPI: 1-9 and comparison with np = 1) |
| `Check_wfswash.py` | Criteria (items 1-8; standard library only) |
| `Fig.py` | Figures 1-4 (uses the runup, exposure, face-rule and longshore-total functions of `Check_wfswash.py`) |
| `result_*/`, `save_*/` | Results and final state (`state.dat`) |
| `Screen_*.log` | Screen output of each run |

## Related documents

- "Swash-zone transport (f_wfswash)" in [Coastal wave field](../../../docs/en/users_guide/wavefield.md#swash-zone-transport-f_wfswash) (usage and cautions)
- [Coastal wave field explained](../../../docs/en/users_guide/wavefield_models.md#9-swash-zone-transport-f_wfswash) §9 (formulas, exposure, mapping onto the grid) and §10 (basis of the parameters)
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 (limitation of the lateral Neumann boundary faces; the row difference of item 4)
- developer.md §90.21 (design and verification of the swash transport), developer.md §113.9 (cause and handling of the row difference of mild)
- [test/wfsed](../../wfsed/en/README.md) (stirring and transport by the wave field, `f_wfsed`), [test/wfshoal](../../wfshoal/en/README.md) (shoaling of the wave field)
- [examples/delta](../../../examples/delta/en/README.md) (an example of the swash transport)

## References

[^larson04]: Larson, M., Kubota, S. & Erikson, L. (2004) Swash-zone sediment transport and foreshore evolution: field experiments and mathematical modeling. Marine Geology 212, 61–79. doi:10.1016/j.margeo.2004.08.004 (Eqs. (5) and (8); the calibration of K_c in Sections 6 and 8)
[^lw07]: Larson, M. & Wamsley, T. V. (2007) A formula for longshore sediment transport in the swash. Proc. Coastal Sediments '07, ASCE, 1924–1937. doi:10.1061/40926(239)151 (Eqs. (3), (4), (6) and (7))
[^stockdon06]: Stockdon, H. F., Holman, R. A., Howd, P. A. & Sallenger, A. H. Jr. (2006) Empirical parameterization of setup, swash, and runup. Coastal Engineering 53, 573–588. doi:10.1016/j.coastaleng.2005.12.005 (Eqs. (9)–(12) and (19))
[^mk94]: Mayer, R. H. and Kriebel, D. L. (1994) Wave runup on composite-slope and concave beaches. Coastal Engineering 1994 (Proc. 24th Int. Conf. Coastal Eng.), ASCE, 2325–2339. doi:10.1061/9780784400890.169. Cited by Larson et al. (2004); the authors, the pages and the DOI checked in the Crossref record (the paper itself not checked)
[^hunt59]: Hunt, I. A. (1959) Design of seawalls and breakwaters. J. Waterways and Harbors Div. ASCE 85(3), 123–152. (Hunt's runup formula; cited by Larson et al. (2004); the paper itself not checked)
[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64.
