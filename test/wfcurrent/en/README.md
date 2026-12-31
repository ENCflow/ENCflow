# test/wfcurrent — Action of the wave field on the flow: balances of set-up, longshore current and roller

> English mirror of test/wfcurrent/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Waves are sent onto a beach of slope 1/80, and the mean water level (set-down and set-up) and the longshore current
driven by the radiation stress of the wave field are compared with theoretical formulas and with the momentum balance of
each cell. The test also checks the roller, the GLM Stokes drift, wave-current bed friction, the lateral Neumann boundary,
a shore made of uncomputed cells that touches that boundary, the action of the current on the waves (two-way coupling), the
diffusion term and the horizontal mixing by wave breaking, the orientation of the grid and the restart. The mechanisms are
in "Action on the flow" of the
[coastal wave field](../../../docs/en/users_guide/wavefield.md) chapter and in §6 of its [notes](../../../docs/en/users_guide/wavefield_models.md).

The set-down agrees with the formula of Longuet-Higgins & Stewart within 0.081 mm (0.17 % of the set-down of 48.6 mm at
the breaker line), and the slope of the set-up in the surf zone is 0.95 to 0.99 times the value of Bowen et al. The
longshore current agrees with the per-cell closed form within 0.87 % of the maximum velocity on the uniform depth and
within 2.8 to 2.9 % on the beach, and the ratio of the integral momentum balance is 0.9863 to 1.0055.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-shore section and the grid rotated by 90°](figs/setup.webp)

**Figure 1** Setup. (a) Plan of the base case (vertical scale ×3). Random waves enter from the west travelling 20° north
of east and drive a northward longshore current. The north and south sides are lateral Neumann for both waves and flow and
represent a coast that continues indefinitely alongshore. The checks use the central row j = 4. (b) Cross-shore section.
A beach of uniform slope 1/80 with the shoreline at x = 1100 m. The dashed line is the flat bed of the flat configuration
(depth 5 m). (c) The configurations on the grid rotated by 90° (north is offshore, east and west are lateral Neumann).

| Item | Value |
|---|---|
| Domain | 1200 m × 80 m (120 × 8 cells, Δx = Δy = 10 m). Rows j are counted from the north |
| Topography | Beach of uniform slope 1/80, $`z = (x - 1100)/80`$ (`z.txt`). Depth of the offshore cell 13.6875 m |
| Flow boundaries | West: long-wave radiation (reference level 0). North and south: lateral Neumann (`f_bc_n = f_bc_s = 3`). East: land (dry) |
| Wave boundaries | `wf_bc_side = 1, 0, 2, 2` (incident in the west, absorbing in the east, lateral Neumann in the north and south) |
| Offshore waves | Random waves $`H_{m0}`$ = 1 m, T = 8 s, direction of travel 20°, spreading 20°, 40 direction bins |
| Wave field | Quasi-steady (default), solved again every `dt_wave` = 60 s. `wf_tol` = 1e-7, force ramp-up `wf_tramp` = 100 s |
| Flow | dt = 0.5 s, roughness n = 0.025, `f_opening_dynamic = 2` (the reason is in Limitations) |
| Wave action | `wf_flow = 2` (force, GLM, wave-current friction) with the roller (β = 0.1) |
| Duration | 3600 s. The checks use the central row of the final output (`*9998.bil`) |

There are 13 configurations (parameter files); the item numbers are those of Pass criteria.

| Configuration | Difference from the base | Items |
|---|---|---|
| base `param.txt` | — | 1, 4, 5, 9, 10 |
| setup | Regular waves H = 1 m at normal incidence. `wf_flow = 1` (force only), no roller, lower bound of the friction velocity vv = 0.2 m/s | 2 |
| flat | Flat bed 5 m deep with a wall in the east. $`H_{m0}`$ = 1.5 m at 30°, bottom friction $`f_w`$ = 0.05, no roller, n = 0.05, `f_opening_dynamic` default (3) | 3 |
| mask | flat with 3 uncomputed columns (outside the domain mask) added in the east (123 × 8). The shore is made of uncomputed cells instead of the wall at the edge of the grid | 12 |
| long | No roller | 4, 5 |
| cur | Action of the current on the waves `f_wf_current = 1` | 4, 6 |
| diff | Diffusion term with a constant eddy viscosity ν = 0.5 m²/s | 7, 9 |
| mix | Horizontal mixing by wave breaking `wf_break_visc = 1` (`&list_enc`) | 8 |
| rot, rotdiff | The base and diff on a grid rotated clockwise by 90° (8 × 120, `z_rot.txt`) | 9 |
| rt1 → rt2 | The base saved at 90 s, restored and continued to 3600 s | 10 |
| bad | `wf_flow = 3` | 11 |

The vv of setup damps the start-up seiche within one hour (the steady balance does not depend on friction). In flat,
almost no waves break, only the dissipation of bottom friction makes the alongshore force, and the roughness sets the
spin-up time scale to about 10 minutes.

## Theory

**Radiation stress and force.** The radiation stress $`S_{ij}`$ is computed from the energy of the direction bins $`E_m`$
and the roller energy $`E_r`$, and the wave force is its divergence[^lhs64]. On each face of the shallow-water flow, the
mean of the forces of the two cells is projected on the direction of the face, divided by the mean depth $`h_f`$ of the two
cells and added as an acceleration (this projection is specific to ENCflow).

```math
F_i = -\frac{\partial S_{ij}}{\partial x_j},
\qquad S_{xy} = n\sum_m E_m\cos\theta_m\sin\theta_m\,\Delta\theta + E_r\cos\bar\theta\sin\bar\theta
```

**Set-up.** For waves at normal incidence and a flow at rest in the steady state, the water-level gradient balances the
force on each face. $`g_e`$ is the default steep-slope gravity correction of the shallow-water flow. Offshore of breaking,
the mean water level drops (set-down)[^lhs64]; in a surf zone of saturated breaking, where the wave height is proportional
to the depth, the water-level gradient in the shallow-water limit is proportional to the gradient of the still-water
depth[^bowen68].

```math
g_e\,\frac{\eta_{i+1} - \eta_i}{\Delta x} = \frac{F_i + F_{i+1}}{2\rho h_f},
\qquad \eta = -\frac{H^2 k}{8\sinh 2kh},
\qquad \frac{d\eta}{dx} = K\,\frac{dz}{dx},\quad K = \frac{1}{1 + 8/(3\gamma^2)} = 0.1858
```

$`K`$ follows from $`H = \gamma h`$ and the shallow-water $`S_{xx} = 3E/2`$. At a finite depth $`S_{xx}`$ is smaller
than in the shallow-water limit, so the $`K`$ of the model is slightly smaller than the value of Bowen et al. (the reason
the tolerance is the asymmetric −8 % to +4 %).

**GLM and wave-current friction.** The flow velocity is read as the Lagrangian mean $`\mathbf u^L`$, and the bed
friction acts on the Eulerian velocity $`\mathbf u^E = \mathbf u^L - \mathbf u^S`$[^am78][^walstra00]. The friction speed
includes the orbital velocity[^ruessink01]. On a beach closed in the cross-shore direction $`u^L \approx 0`$, and
$`u^E = -u^S`$ is the undertow.

```math
\mathbf u^S = \frac{\sum_m E_m\hat{\mathbf e}_m\,\Delta\theta + 2E_r\,\hat{\mathbf e}_{\bar\theta}}{\rho h c},
\qquad \frac{\boldsymbol\tau_b}{\rho} = \frac{g n^2}{h^{1/3}}\sqrt{\lvert\mathbf u^E\rvert^2 + (1.16\,u_{rms})^2}\;\mathbf u^E
```

**Closed form of the longshore current.** In a steady state uniform alongshore, the alongshore momentum is balanced by the
force and the friction alone. Solving for $`v_E = v - v_S`$ gives the per-cell closed form $`\hat v`$. With the diffusion
term the momentum is redistributed cross-shore, so the per-cell formula does not hold and only the row integral
$`\sum F_y = \sum \tau_y`$ remains.

```math
\hat v = v_S + \mathrm{sign}(R)\sqrt{a^2},
\qquad a^2 = \frac{-A + \sqrt{A^2 + 4R^2}}{2},
\qquad A = u_E^2 + (1.16\,u_{rms})^2,\quad R = \frac{F_y\,h^{1/3}}{\rho g n^2}
```

**Cross-shore balance (flat).** On each face the water-level gradient balances the sum of the force and the friction of
the undertow. $`\bar V_E`$ is the mean friction speed of the two cells.

```math
g\,\frac{\Delta\eta}{\Delta x} = \frac{\bar F_x}{\rho h_f} - \frac{g n^2\,\bar V_E\,(\bar u - \bar u_S)}{h_f^{4/3}}
```

**Roller.** The energy of broken waves passes into the roller before it is dissipated[^svendsen84][^rb97]. The roller is
carried in the mean wave direction at the phase speed $`c`$; in the steady state the breaking plus the cap removal of the
wave ledger equals the roller dissipation plus the outflow at the shoreline.

```math
\nabla\cdot(c\,\hat{\mathbf e}_{\bar\theta}E_r) = D_b - D_r,
\qquad D_r = \frac{2\beta g E_r}{c},
\qquad \sum (D_b + D_{lim})\,\Delta x = \sum D_r\,\Delta x + c\,E_r\cos\bar\theta\,\Big|_{\mathrm{shore}}
```

In cur, $`c`$ is the intrinsic phase speed of the Doppler-shifted dispersion relation $`(\omega - kU_\theta)^2 = gk\tanh kh`$,
and the breaking of the ledger, counted as action × ω, is turned into energy with $`\sigma/\omega`$ weighted by the
breaking distribution ([test/wfdoppler](../../wfdoppler/en/README.md)).

**Horizontal mixing by wave breaking.** With `wf_break_visc` = M, the eddy viscosity of wave breaking is added to ν of the
diffusion term[^battjes75]. The form of the formula is the same as nuhfac of XBeach[^xbeach]; adding it to the background
viscosity is a combination specific to ENCflow.

```math
\nu_w = M\,h\left(\frac{D_r}{\rho}\right)^{1/3}
```

**A shore made of uncomputed cells (mask).** Outside a lateral Neumann side lies the mirror image of the cells that touch
it. Where uncomputed cells touch the side, the outside is a continuation of them, and the shoreline runs straight on beyond
the side. The diagonal face that leads there from the cell next to the shore is closed, like a face towards an uncomputed
cell in the interior (Figure 4 (a)). flat and mask differ only in whether the shore is the wall at the edge of the grid or
the uncomputed cells, so they should have the same solution.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$, $`h`$, $`z`$ | Mean water level, depth, bed elevation | m |
| $`H`$, $`H_{m0}`$, $`u_{rms}`$ | Wave height (regular waves), significant wave height (output Wh), rms orbital velocity (Wu) | m, m, m/s |
| $`k`$, $`c`$, $`n`$ | Wavenumber, phase speed, ratio of group to phase speed | 1/m, m/s, — |
| $`F_x`$, $`F_y`$ | Wave force (Wfx, Wfy; y positive southward) | N/m² |
| $`u`$, $`v`$ | Flow velocity (Lagrangian mean; v positive southward) | m/s |
| $`u_S`$, $`v_S`$ | Stokes drift velocity (Wsx, Wsy) | m/s |
| $`E_r`$, $`D_b`$, $`D_{lim}`$, $`D_r`$ | Roller energy (Wr), breaking dissipation (Wb), removal by the cap, roller dissipation | J/m², W/m² |
| $`\omega`$, $`\sigma`$, $`U_\theta`$ | Angular frequency 2π/T, intrinsic angular frequency, current component in the mean wave direction | 1/s, 1/s, m/s |
| $`\gamma`$, $`\beta`$ | Breaker index (0.78), roller dissipation coefficient (0.1) | — |
| $`\rho`$, $`g`$ | Density of sea water (1025), gravitational acceleration (9.8) | kg/m³, m/s² |
| $`n`$ (friction formula) | Manning roughness | s/m^(1/3) |
| $`\nu_w`$, M | Eddy viscosity of wave breaking (Wnu), its coefficient | m²/s, — |

## Pass criteria

`Run.sh` judges the following 12 items and passes when all hold. Items 2 to 9 are judged by `Check_wfcurrent.py` on the
wave cells deeper than 0.1 m in the central row (j = 4) of the final output (uniformity over all rows).

**1. Agreement with the reference** (base; `../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in `Log.txt`,
`E9998.txt`, `v9998.txt` and `wavefield.csv` of `result/` are compared with the numbers at the same positions in `reference/`
(all columns, including the Runge column, the fourth of `Log.txt`, and the iteration count `iter` and the budget residual
`imbalance_W` of `wavefield.csv`). $`a`$ is the run, $`b`$ the reference and $`q`$ the last printed
digit. If `param.txt` differs from `reference/param.txt`, the comparison stops as not comparable.

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. Set-up** (setup). Water-level difference between rows at most 1e-4 m. On the faces between two cells deeper than 0.1 m
(111 faces), the residual of the face balance is at most $`0.02\,\lvert\mathrm{rhs}\rvert + 5\times10^{-6}`$ m/s². The start
of breaking $`i_b`$ (the first cell with $`H \ge 0.98\,H_b`$, $`H_b = (0.88/k)\tanh(\gamma kh/0.88)`$) satisfies
$`i_b > 11`$. With $`s_i = -H_i^2 k_i/(8\sinh 2k_ih_i)`$,

```math
\max_{1 \le i \le i_b - 2}\left\lvert(\eta_i - \eta_1) - (s_i - s_1)\right\rvert \le 0.02\,\lvert s_{i_b-2} - s_1\rvert,
\qquad 0.92\,K \le \frac{\eta_{i+1} - \eta_{i-1}}{z_{i+1} - z_{i-1}} \le 1.04\,K
```

The right-hand condition applies to cells with $`i > i_b`$ and depths of 0.3 to 1.5 m (at least 5 cells).

**3. Longshore current on the uniform depth** (flat). Row differences at most 1e-5 m in the water level and 1e-4 m/s in v,
difference from the per-cell closed form $`\max\lvert v - \hat v\rvert \le 0.02\max\lvert v\rvert`$, integral ratio
$`\lvert\sum\tau_y/\sum F_y - 1\rvert \le 0.02`$, $`v < 0`$ (northward) in every cell, relative residual of the
cross-shore face balance (left minus right side of the formula in Theory, divided by the right side) at most 0.01, and
$`\max\lvert u\rvert \le 0.01\max\lvert u_S\rvert`$.

**4. Longshore current on the beach** (long, base, cur). Difference from the closed form at most $`0.05\max\lvert v\rvert`$,
integral ratio within ±2 %, row differences of v at most $`0.01\max\lvert v\rvert`$, $`D_b`$ at the cell of the maximum
(northward) v at least 50 % of the maximum $`D_b`$, $`\lvert v\rvert \le 0.01\max\lvert v\rvert`$ offshore of the first cell
with $`D_b > 10^{-3}\max D_b`$, and $`\max\lvert u\rvert \le 0.05\max\lvert u_S\rvert`$.

**5. Roller** (base and long). The cell of the maximum force $`F_y`$ is shoreward of that of long, and the centroid of the
longshore current $`\sum x\lvert v\rvert/\sum\lvert v\rvert`$ moves at least 3 m shoreward. The residual of the roller budget
in Theory is at most 1 % of the ledger (breaking_W + limit_W of the last row of `wavefield.csv` divided by the width of 80 m).
The roller energy offshore (the cells of item 4) is at most 1 % of its maximum.

**6. Two-way coupling** (cur). Besides items 4 and 5 (with the Doppler-shifted phase speed and the $`\sigma/\omega`$
weighting), the maximum relative change of the wave height from the base is between $`10^{-4}`$ and 0.05, and the residual
of the wave ledger (action × ω) is at most $`10^{-6}`$ of the inflow.

**7. Diffusion term** (diff). Row differences at most 1e-4 m in the water level and $`0.01\max\lvert v\rvert`$ in v,
integral ratio within ±2 %, reduction of the peak longshore current $`1 - \max\lvert v\rvert/\max\lvert v_{\mathrm{base}}\rvert`$
between 0.01 and 0.2, and spread (standard deviation of the position weighted by $`\lvert v\rvert`$) at least 1.02 times
that of the base.

**8. Horizontal mixing by wave breaking** (mix). The output Wnu differs from $`\nu_w`$ built from the output $`E_r`$ and
the depth by at most $`10^{-4}`$ of the maximum $`\nu_w`$, and $`D_b`$ at the cell of the maximum $`\nu_w`$ is at least 50 %
of its maximum. Row differences at most 1e-4 m in the water level, $`0.01\max\lvert v\rvert`$ in v and
$`10^{-3}\max\nu_w`$ in Wnu, integral ratio within ±2 %, reduction of the peak between 0.01 and 0.3, spread at least 1.02 times.

**9. Grid rotated by 90°** (rot against base, rotdiff against diff). Cells $`(i, j)`$ are mapped to $`(9 - j, i)`$, the
eastward components to southward and the southward components with the sign reversed to eastward; the maximum differences
of the mapped fields are at most 1e-4 m in the water level, $`10^{-3}`$ of $`\max\lvert v\rvert`$ of the original grid in u
and v, and $`10^{-3}`$ of the maximum of each field in Wh, Wr, Wfx, Wfy, Wsx and Wsy. This shows that the treatment of the
lateral Neumann sides (mirror cells; specific to ENCflow) gives the same solution on the east and west sides.

**10. Restart** (`Run.sh`). `state.dat`, `swflow_enc.dat` and `wavefield.dat` in `save_rt/` and `E9998.bil`,
`v9998.bil` and `Wr9998.bil` in `result_rt2/` of rt1 → rt2 are identical byte for byte to the straight run (`save_all/`, `result/`).
In addition, the distributions written at the time of the restart (90 s; the next update of the waves is at 120 s; number 0000 in
`result_rt2/`) are identical byte for byte to those written at the end of the first part (number 9998 in `result_rt1/`) for all 12
quantities of the water level, the velocities and the wave output (E, u, v, Wh, Wa, Wu, Wb, Wfx, Wfy, Wsx, Wsy, Wr).

**11. Invalid setting** (`Run.sh`). `wf_flow = 3` stops with the message "wf_flow must be 0".

**12. A shore made of uncomputed cells** (mask and flat; `Check_wfcurrent.py`, all rows). In columns 1 to 120 of the final
output, the differences of the water level and wave height (m) and of the velocities (m/s) are at most $`10^{-6}`$.

```math
\max_{i \le 120,\,j}\left|\phi^{\mathrm{mask}}_{i,j} - \phi^{\mathrm{flat}}_{i,j}\right| \le 10^{-6},
\qquad \phi = \eta,\ u,\ v,\ H_{m0}
```

## Results

![Results: wave height, set-up, set-down, slope in the surf zone](figs/result_setup.webp)

**Figure 2** Central row of setup. (a) Height of the regular waves and saturated breaking γh. (b) Set-up in the surf zone
and the slope of Bowen et al. (dashed). (c) Set-down offshore of breaking and the formula of Longuet-Higgins & Stewart.
(d) Slope ratio K in the surf zone. The grey bands are the tolerances (±0.97 mm, −8 % to +4 %).

![Results: longshore current and closed form, per-cell difference, horizontal mixing](figs/result_current.webp)

**Figure 3** Northward longshore current −v (central row). (a) flat and the closed form. (b) The base (roller) and long
(no roller) on the beach with their closed forms. (c) Difference from the closed form divided by the maximum velocity (band:
tolerance ±5 % on the beach; dashed: ±2 % for flat). (d) Longshore current of base, diff and mix.

| Configuration | Quantity | Value | Tolerance |
|---|---|---|---|
| setup | Residual of the face balance (111 faces) / tolerance | 0.00 | 1 |
| setup | Maximum set-down difference (i ≤ 94; breaking starts at i = 96) | 0.081 mm | 0.97 mm |
| setup | K in the surf zone (12 cells; Bowen 0.1858) | 0.1766 to 0.1834 | 0.1709 to 0.1932 |
| flat | Difference from the closed form / integral ratio | 0.87 % (i = 117) / 0.9863 | 2 % / ±2 % |
| flat | Relative cross-shore residual / max u ÷ max u_S | 2.77e-4 / 4.0e-7 ÷ 0.0336 | 1e-2 / 1 % |
| mask | Maximum difference from flat: water level / u / v / wave height | 3.7e-9 m / 2.3e-10 / 3.0e-8 m/s / 1.2e-7 m | 1e-6 |
| long | Maximum v / difference from the closed form / integral ratio | 0.2241 m/s / 2.89 % (i = 89) / 1.0020 | — / 5 % / ±2 % |
| base | Maximum v / difference from the closed form / integral ratio | 0.2289 m/s / 2.78 % (i = 90) / 1.0003 | — / 5 % / ±2 % |
| base | Shift of the force peak and centroid / residual of the roller budget | +1 cell, +7.0 m / 0.00 % | > 0, 3 m / 1 % |
| cur | Difference from the closed form / integral ratio / roller budget | 2.76 % / 1.0003 / 0.01 % | 5 % / ±2 % / 1 % |
| cur | Maximum relative change of the wave height / ledger residual ÷ inflow | 1.71e-3 / 1.8e-7 | 1e-4 to 0.05 / 1e-6 |
| diff | Integral ratio / peak reduction / spread | 0.9986 / 3.6 % / +5.5 % | ±2 % / 1 to 20 % / 2 % |
| mix | Wnu difference ÷ max ν_w / integral ratio / peak reduction / spread | 3.3e-7 / 1.0055 / 3.2 % / +3.7 % | 1e-4 / ±2 % / 1 to 30 % / 2 % |
| rot, rotdiff | Water-level difference / v difference | 2.07e-6, 1.1e-13 m / 4.66e-5, 4.6e-13 m/s | 1e-4 m / 2.29e-4, 2.21e-4 m/s |

- The four regression files agree with the reference in every digit, the six restart files and the 12 distributions at the
  time of the restart are identical byte for byte, and `wf_flow = 3` stops.
- The slope ratio K is 0.1766 at the offshore end (x = 985 m, h = 1.44 m) and 0.1834 at the shoreward end (x = 1095 m,
  h = 0.32 m); the shallower, the closer to the shallow-water limit 0.1858 of Bowen et al. (Figure 2 (d)).
- In flat the friction of the undertow carries 23 to 24 % of the set-up gradient. The GLM velocity $`u^L`$ is 4e-7 m/s and
  represents the zero net cross-shore flux of the closed basin.
- On the beach the difference from the closed form is largest at the outer edge of breaking (i = 89 to 90, x ≈ 890 m), where
  the model flows faster (Figure 3 (c)). The difference is attributed to the advection on the diagonal faces of ENC smoothing
  the longshore current sideways where the force rises sharply (numerical lateral mixing; developer.md §90.5); this run does not
  isolate it. The peak current is about 2 % lower than the peak of the closed form (ratio 0.979).
- The roller moves the force peak by 1 cell and the centroid of the longshore current by 7.0 m shoreward. The roller energy
  budget closes as 4104.5 W/m = dissipation 4099.5 + outflow at the shoreline 5.1 W/m.
- In cur the action of the current changes the wave height by up to 0.17 % and lowers the peak current by 0.08 %. The
  longshore current is almost perpendicular to the wave direction and much slower than the group velocity, so the action
  is weak in this configuration.
- The diffusion term (diff) and the breaking mixing (mix) lower the peak current by 3.6 % and 3.2 % and widen the profile
  by 5.5 % and 3.7 %. The maximum ν_w of mix is 0.54 m²/s in the surf zone (i = 94, $`D_b`$ 75 % of its maximum).
- The row differences on the beach are 0.06 % (long), 0.10 % (base) and 0.09 % (cur) of the maximum v (tolerance 1 %).
  Among the row differences and the rotated-grid differences, the smallest margin is the water-level row difference of diff,
  at 0.23 of its tolerance.

![Results: corner of the side where the shore is made of uncomputed cells, and the current next to the shore](figs/result_mask.svg)

**Figure 4** mask and flat. (a) The north-east corner of mask. Open faces (arrows) of column 120, next to the shore, and the
closed diagonal faces towards the uncomputed cells (×). The same shape continues outside the side (row 0). (b) Northward
longshore current in column 120.

- With a shore made of uncomputed cells, the longshore current is 0.0265 m/s in every row and agrees with flat, whose shore
  is the wall at the edge of the grid, to the digits of the single-precision output (Figure 4 (b)). If the diagonal face that
  leads outside the side is solved instead of closed, the flow next to the shore scatters between 0.017 and 0.059 m/s from row
  to row, and its mean changes too (trial; developer.md §230).

## Limitations

- The theoretical comparisons cover only a beach uniform alongshore and a flat bed. Topography that varies alongshore
  (groynes, rip-current circulations), flows not closed cross-shore and shallow bars are not checked.
- With the default reassignment of openings `f_opening_dynamic = 3`, the longshore current along a beach of uniform slope
  fails the criteria (in the comparison of developer.md §68.41, difference from the closed form 6.3 to 7.7 %, integral ratio
  0.947 to 0.953). Setting 3 opens all diagonal openings on a uniform slope, and their friction has a bias of first order in
  $`\Delta z/h`$; the integral ratio approaches 1 at first order in Δx, 0.899, 0.953 and 0.976 for Δx = 20, 10 and 5 m (0.993,
  1.000 and 0.999 with 2). For this reason all configurations except flat set 2 explicitly. The cause of the bias and a remedy
  are open.
- On the lateral Neumann boundary faces the default combination of the advection term (`f_advection_donor = 4`,
  `f_advection_lateral = 2`) does not act, so tiny alongshore differences spread from places where the flow changes sharply,
  such as the shoreline (row differences about 0.1 % of the maximum v;
  [advection term schemes](../../../docs/en/users_guide/advection.md) §4.4).
- The 3 % difference from the closed form is attributed to lateral mixing by the advection on the diagonal faces of ENC
  (developer.md §90.5) and should depend on the grid, but this test uses only Δx = 10 m and does not isolate it by changing the grid.
- The form of the eddy viscosity of wave breaking follows the XBeach implementation and has not been checked against the
  original paper of Battjes (1975). Only M = 1 is used.
- Only a weak action of the current on the waves is covered. Opposing and following currents and blocking are checked in
  [test/wfdoppler](../../wfdoppler/en/README.md).
- Uncomputed cells that touch a lateral Neumann side are checked only for a straight shore (mask). Places where sea cells
  (`fn_sw`) touch the side are not checked (the treatment of that border is in the limitations of
  [boundary conditions](../../../docs/en/users_guide/boundary.md)).

## How to run

```
make
./Run.sh            # serial + comparison with the reference + 12 items (about 3 minutes on one thread)
./Run_MPI.sh 2      # MPI (2 ranks; 8 rows, so np ≤ 4)
python3 Fig.py      # draws Figures 1 to 4 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

Pass or fail is decided by the comparison with the reference (item 1), by `Check_wfcurrent.py` (items 2 to 9 and 12) and by the
comparisons inside `Run.sh` (items 10 and 11). `Run_MPI.sh` runs long, rot, cur, diff, rotdiff, mix and the restart on N
ranks with the same criteria, and compares the distributions and `wavefield.csv` of rot, cur, diff, rotdiff, mix and mask
byte for byte with a 1-rank run of the same binary. The reference is rebuilt with `./Run.sh -u` only after a human has checked
the results (absolute rule 1 of CLAUDE.md). The nightly CI runs the case serially, with MPI (np = 1, 2, 4) and with a
`-fcheck=all` build (it is not in the CI on every push, because it takes long).

| File | Contents |
|---|---|
| `make_z.py` | Generates the topography `z.txt` and `z_rot.txt` and the domain mask `mask.txt` (the inputs are committed) |
| `param.txt` and `param_*.txt` | Parameters of each configuration (13 files) |
| `Run.sh`, `Run_MPI.sh` | Runs and criteria (items 1 to 12) |
| `Check_wfcurrent.py` | Criteria (items 2 to 9 and 12; standard library only) |
| `reference/` | `Log.txt`, `E9998.txt`, `v9998.txt`, `wavefield.csv` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1 to 4 (uses the reading and dispersion functions of `Check_wfcurrent.py`) |
| `result*/` | Results. The criteria use the final output (`*9998.bil`) |

## Related documents

- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) — action on the flow (`wf_flow`), roller, force ramp-up, horizontal mixing by wave breaking, lateral boundaries
- [Notes on the coastal wave field](../../../docs/en/users_guide/wavefield_models.md) §6 — formulas of the radiation stress, roller, GLM, horizontal mixing and lateral Neumann boundary
- [Advection term schemes](../../../docs/en/users_guide/advection.md) §4.4 — lateral Neumann boundary faces and the advection defaults
- developer.md §90.4 and §90.5 (implementation and verification of stage W2), §90.12 (diffusion term at lateral Neumann
  sides), §90.13 (horizontal mixing by wave breaking), §90.19 (advection term on lateral Neumann boundary faces), §230
  (uncomputed cells that touch a lateral Neumann side), §68.41 (`f_opening_dynamic = 3` and the longshore current on a beach)
  (Japanese)
- Example [longshore_lab](../../../examples/longshore_lab/en/README.md) — longshore currents driven by oblique waves, compared with experiments in a large basin
- [test/wfshoal](../../wfshoal/en/README.md) (wave transformation), [test/wfdoppler](../../wfdoppler/en/README.md) (action of the current on the waves), [test/wfsed](../../wfsed/en/README.md) (longshore sediment transport)

## References

[^lhs64]: Longuet-Higgins, M. S. & Stewart, R. W. (1964) Radiation stresses in water waves; a physical discussion, with applications. Deep-Sea Research 11, 529–562. The set-down offshore is from Longuet-Higgins, M. S. & Stewart, R. W. (1962) Radiation stress and mass transport in gravity waves, with application to 'surf beats'. J. Fluid Mech. 13, 481–504.
[^bowen68]: Bowen, A. J., Inman, D. L. & Simmons, V. P. (1968) Wave 'set-down' and set-up. J. Geophys. Res. 73(8), 2569–2577.
[^am78]: Andrews, D. G. & McIntyre, M. E. (1978) An exact theory of nonlinear waves on a Lagrangian-mean flow. J. Fluid Mech. 89, 609–646.
[^walstra00]: Walstra, D. J. R., Roelvink, J. A. & Groeneweg, J. (2000) Calculation of wave-driven currents in a 3D mean flow model. Proc. 27th ICCE, 1050–1063.
[^ruessink01]: Ruessink, B. G., Miles, J. R., Feddersen, F., Guza, R. T. & Elgar, S. (2001) Modeling the alongshore current on barred beaches. J. Geophys. Res. 106(C10), 22451–22463.
[^svendsen84]: Svendsen, I. A. (1984) Wave heights and set-up in a surf zone. Coastal Engineering 8, 303–329.
[^rb97]: Reniers, A. J. H. M. & Battjes, J. A. (1997) A laboratory study of longshore currents over barred and non-barred beaches. Coastal Engineering 30, 1–22.
[^battjes75]: Battjes, J. A. (1975) Modeling of turbulence in the surf zone. Proc. Symposium on Modeling Techniques, ASCE, San Francisco, 1050–1061. (Eddy viscosity of wave breaking ν = M h (D/ρ)^{1/3}; the form of the formula follows the nuhfac implementation of XBeach; the original paper has not been checked)
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. & Lescinski, J. (2009) Modelling storm impacts on beaches, dunes and barrier islands. Coastal Engineering 56, 1133–1152. Formulations and defaults are from the XBeach manual (xbeach.readthedocs.io) and the public source code (params.F90).
