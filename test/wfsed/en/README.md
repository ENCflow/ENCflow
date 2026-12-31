# test/wfsed — Stirring and transport of sediment by the wave field: equilibrium concentration, bed load, longshore transport and the onshore velocity

> English mirror of test/wfsed/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks how the coastal wave field moves sediment (`f_wfsed`: stirring by the wave–current bed shear stress, and
transport by the Eulerian mean velocity and by the onshore velocity of wave skewness and asymmetry) against formulas assembled
independently from the model output (the equilibrium concentration and bed load of Soulsby 1997, the onshore velocity of
Ruessink et al. 2012, the breaking turbulence), the conservation of sediment, and the CERC longshore transport. In a small sea
where a sand bluff collapses under waves, it also checks that no more suspended sand leaves a very shallow cell than the cell holds.
The mechanisms are in "Action on sediment" of the [coastal wave field](../../../docs/en/users_guide/wavefield.md#action-on-sediment-f_wfsed)
chapter and in §8 of the [explanation](../../../docs/en/users_guide/wavefield_models.md#8-action-on-sediment-f_wfsed).

The relative differences from the assembled formulas are 4.9e-7 for the equilibrium concentration, 1.3e-7 for the bed load,
5.8e-7 for the onshore velocity and 9.3e-6 for the near-bed turbulence (relative to the maximum), all at the rounding level of the
single-precision output. The longshore transport on the 1:80 beach is 4.31e-2 m³/s (northward; 96 % is suspended load), 1.56 times
CERC (Komar & Inman 1970). Under high waves the cross-shore transport is offshore, under low waves it is onshore offshore of the
surf zone, and the total sediment in a closed basin is conserved to 5.6e-13 of the total. In the two
configurations with a collapsing sand bluff the limit on the outgoing suspended load acts 459 and 221 times in all, and the suspended
load does not become negative.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Layout: plan and section of the beach, plans of the stirring and bed load configurations](figs/setup.webp)

**Figure 1** Layout. (a) Plan of the beach (vertical scale ×3). On the same beach as the base of test/wfcurrent, random waves
enter from the west heading 20° north of east and drive a northward longshore current that carries the sand north. The north and
south sides are lateral Neumann and represent a coast that continues alongshore. Most checks use the central row j = 4. (b)
Cross-shore section: a uniform 1:80 beach with the shoreline at x = 1100 m. The dashed lines are the flat beds of stir and bed. (c)
Plan of stir: waves alone enter normally over a bed at 5 m depth, raise no flow, and only the stirring of suspended load is seen. (d)
Plan of bed: a uniform current flows from a source in the westernmost column of a channel 2 m deep, and 30° waves are added to see
the bed load.

| Item | Value |
|---|---|
| Domain | 1200 m × 80 m (120 × 8 cells, Δx = Δy = 10 m). Rows j are counted from the north and cells i from the west ($`x = (i - 0.5)\Delta x`$) |
| Topography | uniform 1:80 beach $`z = (x - 1100)/80`$ (`z.txt`). Depth of the offshore end cell 13.6875 m |
| Flow boundaries | west: long-wave radiation (reference level 0). North and south: lateral Neumann (`f_bc_n = f_bc_s = 3`). East: land |
| Wave boundaries | `wf_bc_side = 1, 0, 2, 2` (incident at the west, absorbing at the east, lateral Neumann at the north and south) |
| Offshore waves | random waves $`H_{m0}`$ = 1 m, T = 8 s, direction 20°, directional spreading 20° (default), 40 direction bins |
| Wave field | quasi-steady (default), `dt_wave` = 60 s, `wf_tol` = 1e-7, `wf_flow = 2`, roller on, `f_wf_outdiag = 1` |
| Flow | dt = 0.5 s, roughness n = 0.025, opening reallocation at its default (`f_opening_dynamic = 3`) |
| Sediment | bed load by MPM (`f_qbform = 2`), suspended load by the simple formula (`f_esform = 1`, esa = 1e-4, β = 1). Grain size 0.2 mm, critical Shields number 0.05, porosity 0.4. Settling velocity 2.528e-2 m/s by the Rubey formula. Capacity feed for the bed load at the north and south sides (`fluv_bcfeed = 1`). Landform update `dt_geomorph` = 5 s |
| Wave action | `f_wfsed = 1`, coefficients of the onshore velocity $`f_{Sk} = f_{As}`$ = 0.1 (default), no breaking turbulence |
| Initial state | still water (level 0), no suspended load |
| Simulated time | 3600 s. The checks use the final output (`*9998.bil`) and the save (`state.dat`) |

There are 18 configurations (parameter files) (the item numbers are those of the pass criteria).

| Configuration | Difference from the base | Items |
|---|---|---|
| base `param.txt` | — | 1, 4, 6, 8, 9 |
| stir | flat bed at 5 m depth. $`H_{m0}`$ = 0.5 m at 0°, `wf_flow = 0` (no flow; the flow sides are walls by default), suspended load only, no $`u_a`$ (`wfsed_facsk = wfsed_facas = 0`). 1800 s | 2 |
| bed | flat channel 600 m × 40 m (Δx = 5 m), 2 m deep. Source of 40 m³/s in the western column i = 1 (ramped over 10 min), wall at the west, long-wave radiation at the east. n = 0.02. $`H_{m0}`$ = 0.5 m, T = 6 s, 30°, `wf_flow = 0`, `wf_itmax = 2000`, bed load only, no $`u_a`$. 1800 s | 3 |
| closed | walls on all four sides of the flow (the longshore current turns at the northern wall and circulates). 1800 s | 5 |
| storm | $`H_{m0}`$ = 2 m at 0° (normal incidence). 1800 s | 7 |
| calm | $`H_{m0}`$ = 0.6 m, T = 12 s, 0°. 1800 s | 7 |
| turb | stirring by breaking turbulence `f_wfsed_turb = 1` | 8 |
| bluff | closed sea of 200 m × 40 m (Δx = 5 m; walls on all four sides of the flow). East of a flat bed 4 m deep (x > 150 m) stands a sand bluff (`z_bluff.txt`; the height of its top is 0 m in the northern row and rises by 0.2 m per row southward to 1.4 m). $`H_{m0}`$ = 3 m, T = 10 s, 10°. Collapse at the angle of repose `f_repose = 1`, factor of the bed change `morfac` = 10, `dt_geomorph` = 1 s, dt = 0.2 s, `wf_tol` at its default. 300 s | 11 |
| bluffn | the waves and settings of bluff, with a bluff that continues beyond the north and south sides. The bluff is 0.8 m high in every row (`z_bluffn.txt`). Flow boundaries: long-wave radiation at the west, lateral Neumann at the north and south, a wall at the east. 300 s | 11 |
| rt1 → rt2 | the base saved at 1530 s (in the middle of the 60 s update interval of the wave field), restored and run to 3600 s | 9 |
| bad1–bad7 | invalid settings (pass criteria) | 10 |

## Theory

**Stirring: wave–current bed shear stress.** The wave shear stress follows from the amplitude $`u_w`$ of the near-bed orbital
velocity and the orbital excursion $`A`$, and is combined with the current shear stress by the formulas of Soulsby (1997)[^soulsby97].
The cap 0.3 of the friction factor is the value of Swart (1974) for small $`A`$[^swart74].

```math
u_w = \sqrt{2}\,u_{rms},\quad A = \frac{u_w}{\sigma},\quad f_w = \min\left(1.39\,(A/z_0)^{-0.52},\ 0.3\right),\quad z_0 = \frac{d}{12},\quad
\tau_{*w} = \frac{f_w u_w^2}{2 s g d},\quad \tau_{*c} = \frac{n^2\lvert\boldsymbol{u}^E\rvert^2}{s\,d\,h^{1/3}}
```

```math
\tau_{*m} = \tau_{*c}\left[1 + 1.2\left(\frac{\tau_{*w}}{\tau_{*c} + \tau_{*w}}\right)^{3.2}\right],\qquad
\tau_{*max} = \sqrt{\left(\tau_{*m} + \tau_{*w}\lvert\cos\varphi\rvert\right)^2 + \left(\tau_{*w}\sin\varphi\right)^2}
```

$`\tau_{*max}`$ is used as the Shields number of the bed load formula and of the equilibrium concentration formula of suspended load
(also for the threshold). Without waves $`\tau_{*max} = \tau_{*c}`$, the same formula as `f_wfsed = 0`. In this case the current does
not act on the waves, so $`\sigma = \omega = 2\pi/T`$.

**Equilibrium concentration and relaxation of suspended load.** The exchange with the bed at each landform update is
$`\Delta h_s = w_f(C_{eq} - \beta C)\Delta t`$, $`\Delta z = -\Delta h_s/(1 - \lambda)`$ (settling velocity $`w_f`$ by the Rubey
formula[^rubey33]). In stir, without flow, no sand is carried, and the concentration $`C = h_s/h`$ of each cell approaches the
equilibrium from 0 geometrically.

```math
C_{eq} = e_{sa}\left(\frac{\tau_{*max}}{\tau_{*cr}} - 1\right),\qquad
c_n = \frac{C_{eq}}{\beta}\left[1 - \left(1 - \frac{\beta w_f\Delta t}{h}\right)^n\right],\qquad n = \frac{1800\ \mathrm{s}}{5\ \mathrm{s}} = 360
```

**Bed load.** The amount of bed load that a current of $`\tau_{*max}`$ carries is moved at the speed of the transport velocity
$`\boldsymbol{u}_s`$ (**ENCflow's own combination**; without waves it reduces to the existing formula). $`q^*`$ is the MPM
formula[^mpm48].

```math
q_b = q^*(\tau_{*max})\sqrt{\frac{\tau_{*s}}{\tau_{*max}}}\sqrt{s g d^3},\qquad q^*(\tau_*) = 8\left(\tau_* - \tau_{*cr}\right)^{1.5},\qquad
\boldsymbol{u}_s = \boldsymbol{u}^E + u_a\hat{\boldsymbol{e}}_\theta
```

In bed, $`u_a = 0`$ and the waves drive no flow, so $`\boldsymbol{u}_s = \boldsymbol{u}`$ and $`\tau_{*s} = \tau_{*c}`$: the bed load moves
in the current direction and exceeds the current-only rate $`q_c = q^*(\tau_{*c})\sqrt{sgd^3}`$.

**Transport velocity.** The shallow-water velocity is the Lagrangian mean $`\boldsymbol{u}^L`$, and the Stokes transport
$`\boldsymbol{u}^S`$ is concentrated above the wave troughs. Sand, which is mostly near the bed, moves with the Eulerian mean velocity
$`\boldsymbol{u}^E = \boldsymbol{u}^L - \boldsymbol{u}^S`$ (Reniers et al. 2004[^reniers04], XBeach[^xbeach]). Suspended load is carried
by the shallow-water face flux minus $`h(\boldsymbol{u}^S - u_a\hat{\boldsymbol{e}}_\theta)`$, with no subtraction on faces where the
water discharge is 0 (walls). In the surf zone $`\boldsymbol{u}^E`$ becomes the offshore undertow.

**Limit on the outgoing suspended load.** The subtracted flux $`h(\boldsymbol{u}^S - u_a\hat{\boldsymbol{e}}_\theta)`$ above is the average
of the cells on the two sides of a face. Where a very shallow cell touches a deep one, half of the deep cell's value enters, and the
flux can take more sand out of the shallow cell in one step than the cell holds. The outflow of the water itself has its own limit,
but the flux that carries suspended load differs from the water flux and is not covered by it. So, when the sand leaving cell $`i`$ in
one step, $`O_i`$, exceeds the sand in the cell, $`h_{s,i}`$, all fluxes leaving that cell are reduced by the same rate $`r_i`$
(**our own**).

```math
r_i = \min\left(1,\ \frac{h_{s,i}}{O_i}\right),\qquad O_i = \frac{\Delta t_f}{\Delta x\,\Delta y}\sum_{e:\,q_e > 0} q_e\,C_e\,b_e
```

$`O_i`$ is the sand leaving the cell in one step, divided by the cell area to give a thickness ($`e`$ runs over the 8 faces of the
cell, and $`C_e`$ is the concentration on the face). The sand leaving a limited cell is at most what the cell holds, so the outflow
cannot make $`h_s`$ negative. The rate belongs to the giving cell and both sides of a face use the same value, so the total does not
change. Cells where $`O_i`$ is below 1e-15 m (hardly any sand) are not limited. If no cell is limited, the results are the same as
without the limit.

The cells beyond a lateral Neumann side are copies of the cells along the side and are not computed themselves. The sand entering
from a copy is multiplied by the rate $`r_i`$ of the original cell and is then limited, face by face, to what the original cell holds.
If the original cell is dry (shallower than the threshold depth of movement `dd`), its copy gives no sand, as on faces inside the grid.

**Onshore velocity.** In shallow water the wave crests are peaked (skewness $`S_k`$) and pitched forward (asymmetry $`A_s`$), so
sand moves onshore on balance. The form is that of van Thiel de Vries (2009)[^vtdv09], with $`S_k`$ and $`A_s`$ from the Ursell
number parameterization of Ruessink et al. (2012)[^ruessink12].

```math
u_a = \left(f_{Sk}S_k - f_{As}A_s\right)u_{rms},\quad S_k = B\cos\psi,\quad A_s = B\sin\psi,\quad
B = \frac{p_2}{1 + \exp\left[(p_3 - \log_{10}U_r)/p_4\right]},\quad \psi = -90^\circ + 90^\circ\tanh\left(\frac{p_5}{U_r^{p_6}}\right),\quad
U_r = \frac{3}{8}\,\frac{\sqrt{2}\,H_{rms}k}{(kh)^3}
```

The coefficients are the values $`p_2, \dots, p_6`$ = 0.7939, −0.6065, 0.3539, 0.6373, 0.5995 of the public XBeach source, which
differ from the best-fit values of the paper (explanation §8.3). Since $`\psi < 0`$, $`-f_{As}A_s > 0`$ and $`u_a`$ points along the
waves (onshore).

**Stirring by breaking turbulence.** The surface turbulence made by the roller dissipation (Battjes 1975[^battjes75]) decays
exponentially towards the bed over the roller thickness (Svendsen 1984[^svendsen84]; Roelvink & Stive 1989[^rs89]) and is added to the
stirring orbital velocity (the same form as XBeach `turb` = wave_averaged).

```math
k_s = \left(\frac{D_r}{\rho}\right)^{2/3},\quad D_r = \frac{2\beta_r g E_r}{c},\quad L_{mix} = \sqrt{\frac{2E_r T}{\rho c}},\quad
k_b = \frac{k_s}{\exp(h/L_{mix}) - 1},\quad u_{rms,2} = \sqrt{u_{rms}^2 + 1.45\,k_b}
```

Only $`u_w`$ becomes $`\sqrt{2}\,u_{rms,2}`$ (**our own simplification**; XBeach adds it to the velocity of the equilibrium
concentration formula); the orbital excursion, $`u_a`$ and the output Wu keep $`u_{rms} = H_{rms}\sigma/(2\sqrt{2}\sinh kh)`$
without turbulence.

**CERC and conservation of sediment.** As a measure of the longshore transport, the CERC formula (Komar & Inman 1970[^ki70]) is
assembled from the waves at the breaker. The CERC coefficient and the coefficients of the process-based transport ($`e_{sa}`$,
$`f_{Sk}`$, $`f_{As}`$) are calibration quantities, so the comparison is of the order of magnitude. Sediment is conserved through the
advection of bed load and suspended load and the exchange with the bed, and the total solid volume of a closed domain does not change.
In bluff, which speeds up only the bed change by a factor $`M`$ (`morfac`), $`h_s`$ enters the sum multiplied by $`M`$. The other
configurations have $`M = 1`$.

```math
Q_{CERC} = \frac{K\,(E c_g)_b\sin\alpha_b\cos\alpha_b}{s\rho g},\quad E = \frac{\rho g H_{rms}^2}{8},\quad K = 0.77,\qquad
M\sum h_s + (1 - \lambda)\sum\left(z - z_{ini}\right) = 0
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`u_{rms}`$, $`u_w`$, $`A`$ | root mean square of the near-bed orbital velocity (output Wu), its amplitude, the orbital excursion | m/s, m/s, m |
| $`\sigma`$, $`\omega`$, $`T`$ | intrinsic angular frequency, angular frequency, representative period | 1/s, 1/s, s |
| $`f_w`$, $`z_0`$ | wave friction factor, grain roughness | —, m |
| $`\tau_{*w}`$, $`\tau_{*c}`$, $`\tau_{*m}`$, $`\tau_{*max}`$, $`\varphi`$ | Shields numbers of the waves, the current alone, the mean and the maximum over a wave period; angle between the current and the mean wave direction | —, ° |
| $`\tau_{*cr}`$, $`\tau_{*s}`$ | critical Shields number 0.05, Manning shear stress at the transport speed $`\lvert\boldsymbol{u}_s\rvert`$ | — |
| $`s`$, $`d`$, $`g`$, $`\rho`$, $`n`$ | submerged specific gravity 1.65, grain size 0.2 mm, gravity 9.8, seawater density 1025, Manning roughness | —, m, m/s², kg/m³, $`\mathrm{s/m^{1/3}}`$ |
| $`h`$, $`h_s`$, $`C`$ | depth, suspended load (output Hs; solid volume ÷ area), concentration $`h_s/h`$ | m, m, — |
| $`C_{eq}`$, $`c_n`$ | equilibrium concentration, concentration of the formula after n updates | — |
| $`e_{sa}`$, $`\beta`$, $`w_f`$, $`\Delta t`$ | equilibrium concentration coefficient 1e-4, near-bed concentration factor 1, settling velocity, landform update interval 5 s | —, —, m/s, s |
| $`\lambda`$, $`z_{ini}`$ | porosity 0.4, initial bed elevation | —, m |
| $`r_i`$, $`O_i`$, $`h_{s,i}`$ | rate that reduces the outflow, sand leaving the cell in one step (as a thickness), suspended load in the cell | —, m, m |
| $`q_e`$, $`C_e`$, $`b_e`$, $`\Delta t_f`$ | flux per unit width leaving through face $`e`$ (the flux that carries suspended load), concentration on the face, face width, flow time step dt | m²/s, —, m, s |
| $`M`$ | factor of the bed change (`morfac`) | — |
| $`q_b`$, $`q_c`$, $`q^*`$ | bed load per unit width, current-only rate, MPM dimensionless rate | m²/s, m²/s, — |
| $`\boldsymbol{u}^L`$, $`\boldsymbol{u}^S`$, $`\boldsymbol{u}^E`$, $`\boldsymbol{u}_s`$ | Lagrangian mean (shallow water), Stokes transport, Eulerian mean, transport velocity | m/s |
| $`u_a`$, $`\hat{\boldsymbol{e}}_\theta`$ | onshore velocity (output Wua), unit vector of the mean wave direction | m/s, — |
| $`f_{Sk}`$, $`f_{As}`$ | skewness and asymmetry coefficients (`wfsed_facsk`, `wfsed_facas`) | — |
| $`U_r`$, $`H_{rms}`$, $`k`$, $`c`$, $`c_g`$ | Ursell number, root mean square wave height (output Wh ÷ √2), wavenumber, phase speed, group velocity | —, m, 1/m, m/s, m/s |
| $`E_r`$, $`D_r`$, $`\beta_r`$ | roller energy (output Wr), its dissipation, coefficient 0.1 (`wf_beta`) | J/m², W/m², — |
| $`k_s`$, $`k_b`$, $`L_{mix}`$ | surface and near-bed turbulence (output Wkb), roller thickness | m²/s², m²/s², m |
| $`K`$, $`\alpha_b`$, $`Q_{CERC}`$, $`D_b`$ | CERC coefficient, wave direction at the breaker (output Wa), longshore transport (solid volume), breaking dissipation (output Wb) | —, °, m³/s, W/m² |

## Pass criteria

`Run.sh` checks the following 11 items; the case passes when all hold. Items 2–8 and 11 are checked by `Check_wfsed.py` on the final
output (single-precision bil) and the save (double-precision `state.dat`). The y components (v, Qby, Qsy) are positive southward,
so northward transport is negative. Cell numbers i are written from 1 (the i printed by `Check_wfsed.py` is 0-based, one less, for
beach, asym and shore, and 1-based for turb).

**1. Agreement with the reference** (base; `../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in `Log.txt`, `Z9998.txt`,
`Hs9998.txt` and `wavefield.csv` of `result/` are compared with the numbers at the same positions in `reference/` (all columns,
including the 4th column of `Log.txt`, Runge, and the iteration count `iter` and the budget residual `imbalance_W` of
`wavefield.csv`). $`a`$ is the model, $`b`$ the reference, $`q`$ the last printed digit. If `param.txt` differs from
`reference/param.txt`, the comparison stops as impossible.

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. Stirring** (stir). In all cells (960), the relative difference between the model concentration and $`c_n`$ assembled from the
model Wu (no current, so $`\tau_{*c} = 0`$ and $`\tau_{*max} = \tau_{*w}`$; $`w_f`$ is read from the message in `Screen_stir.log`), and the
total solid volume in `save_stir/state.dat` ($`z_{ini} = -5`$ m), satisfy

```math
\max\frac{\lvert h_s/h - c_n\rvert}{c_n} < 10^{-5},\qquad
\frac{\left\lvert\sum h_s + (1 - \lambda)\sum(z - z_{ini})\right\rvert}{\sum h_s} < 10^{-10}
```

**3. Bed load** (bed). In i = 21–110 of all rows, the model $`q_m = \sqrt{Q_{bx}^2 + Q_{by}^2}`$ and $`q_b`$ assembled from the model
velocity, depth, Wu and mean wave direction Wa (n = 0.02, T = 6 s,
$`\cos\varphi = \lvert\boldsymbol{u}\cdot\hat{\boldsymbol{e}}_\theta\rvert/\lvert\boldsymbol{u}\rvert`$) satisfy

```math
\max\frac{\lvert q_m - q_b\rvert}{q_b} < 10^{-5},\qquad
\max\left\lvert\mathrm{atan2}(Q_{by}, Q_{bx}) - \mathrm{atan2}(v, u)\right\rvert < 10^{-5}\ \mathrm{rad},\qquad
\min_{q_c > 0}\frac{q_b}{q_c} > 1.5
```

**4. Longshore transport on the beach** (base). With $`q_i = Q_{by,i} + Q_{sy,i}`$ in the central row, the total of row j
$`Q_j = \sum_i q_i\,\Delta x`$, the surf zone $`S = \{i : D_{b,i} > 0.05\max D_b\}`$, the peak $`i_{pk} = \arg\min q_i`$ and $`i_0`$ the
first cell with $`D_b > 10^{-3}\max D_b`$: (a) $`Q_j < 0`$ (northward) in all rows. (b) $`\min S \le i_{pk} \le \max S`$. (c)
$`\max_{i < i_0}\lvert q_i\rvert \le 0.05\lvert q_{i_{pk}}\rvert`$. (d)–(h) are as follows (Δz is the bed change from the start; $`Q_{CERC}`$
takes the cell of maximum Wh as the breaker, with $`H_{rms}`$ = Wh/√2, the depth and Wa there and $`c_g`$ from linear theory). The
last two say that the cross-shore transport in the surf zone is offshore (undertow) and that the maximum deposition lies offshore of
the maximum erosion (how a bar forms).

```math
\frac{\max_j Q_j - \min_j Q_j}{\lvert Q_4\rvert} < 10^{-4},\quad
\max_i\left(\max_j\Delta z - \min_j\Delta z\right) < 10^{-5}\ \mathrm{m},\quad
0.2 \le \frac{\lvert Q_4\rvert}{Q_{CERC}} \le 5,\quad
\sum_{i\in S}\left(Q_{bx} + Q_{sx}\right)_i < 0,\quad
\arg\max_i\Delta z < \arg\min_i\Delta z
```

**5. Closed basin** (closed). In `save_closed/state.dat` the bed moves ($`\max\lvert z - z_{ini}\rvert > 10^{-3}`$ m,
$`z_{ini} = (x - 1100)/80`$) and the total solid volume is conserved to a relative difference below $`10^{-10}`$, as in the right formula
of item 2.

**6. Onshore velocity** (asym; base). In the cells of all rows with Wu > 1e-3 m/s and depth of at least 0.2 m, the relative
difference between the output Wua and $`u_a`$ assembled from Wh, the depth, Wu and T = 8 s is below $`2\times10^{-4}`$. Wua > 0
(onshore) in all cells with Wu > 1e-3 m/s.

**7. Erosion by high waves and recovery by low waves** (storm, calm; $`q_{x,i} = Q_{bx,i} + Q_{sx,i}`$ in the central row). storm:
$`q_x < 0`$ (offshore) in all cells with waves (Wh > 0) and i ≥ 21. calm: with $`i_0`$ the first cell with $`D_b > 0.05\max D_b`$, the
zone Z of cells with waves and $`i < i_0 - 4`$, and $`q_{ref} = \max_Z\lvert q_x\rvert`$, there are at least 10 cells with transport
$`\{i \in Z : \lvert q_{x,i}\rvert > 0.01\,q_{ref}\}`$ and $`q_x > 0`$ (onshore) in all of them. These are qualitative checks (deep cells
do not reach the critical shear stress and carry nothing, so only cells with transport count).

**8. Breaking turbulence** (turb and base). In the cells of the central row with Wh > 0 and depth of at least 0.1 m, for $`k_b`$
assembled from the output Wr, the depth and T ($`\beta_r`$ = 0.1) and for $`u_{rms}`$ from linear theory,

```math
\max\lvert W_{kb} - k_b\rvert \le 10^{-4}\max k_b,\quad
\max\lvert W_u - u_{rms}\rvert \le 10^{-4}\max u_{rms},\quad
i(\max k_b) > i(\max D_b),\quad
1 < \frac{Q_4^{turb}}{Q_4^{base}} \le 1.5,\quad
\frac{\max_j Q_j^{turb} - \min_j Q_j^{turb}}{\lvert Q_4^{turb}\rvert} < 10^{-4}
```

**9. Restart** (`Run.sh`). `state.dat`, `swflow_enc.dat` and `wavefield.dat` (including the export to sediment) in `save_rt/` of
rt1 → rt2 and `Z9998.bil`, `Hs9998.bil`, `Qby9998.bil`, `Qsy9998.bil` in `result_rt2/` are byte-identical with the straight run
(`save_all/`, `result/`).

**10. Invalid settings** (`Run.sh`). The following 7 stop with their messages: no `fn_wavefield` (bad1), together with the longshore
transport of fn_wave (bad2), `f_wfsed = 2` (bad3), `f_wavefield = 0` (bad4), `f_wfsed_turb = 1` with `f_wfsed = 0` (bad5),
`wf_flow = 2` together with the longshore transport of fn_wave (bad6), and together with the bedrock incision `f_rockinc = 1` (bad7).

**11. Collapsing sand bluff** (bluff, bluffn). In `state.dat` of `save_bluff/` and `save_bluffn/` the suspended load is not negative and
the bed change stays below the initial soil depth of 10 m. In bluff the total solid volume is also conserved ($`M`$ = 10). In bluffn sand
enters and leaves through the north, south and west sides, so the total is not checked. That the limit acted is checked by the warning
line at the end of the run (`Screen_bluff.log`, `Screen_bluffn.log`; `Run.sh`).

```math
\min h_s \ge -10^{-12}\ \mathrm{m},\qquad
\max\lvert z - z_{ini}\rvert < 10\ \mathrm{m},\qquad
\frac{\left\lvert M\sum h_s + (1 - \lambda)\sum(z - z_{ini})\right\rvert}{M\sum\lvert h_s\rvert} < 10^{-10}
```

## Results

![Results: stirred concentration, bed load, onshore velocity, near-bed turbulence and their differences from the assembled formulas](figs/result_formula.webp)

**Figure 2** Comparison with the assembled formulas (top) and the differences (bottom; log axis, grey band = tolerance). (a)(e)
Concentration of stir in time and the relative difference of the final concentration. (b)(f) Bed load of bed (dashed: MPM for the
current alone) and its relative difference. (c)(g) Onshore velocity of the base and its relative difference. (d)(h) Near-bed
turbulence of turb and the differences of Wkb and Wu (relative to the maximum; 0 drawn at the bottom).

![Results: cross-shore distribution of longshore transport, total against CERC, cross-shore transport, bed change](figs/result_beach.webp)

**Figure 3** Central row of the beach (base). (a) Cross-shore distribution of the northward longshore transport (pale yellow:
surf zone; grey band: offshore tolerance ±5 %). (b) Total longshore transport against CERC and the ratio with turbulence (grey
bands: tolerances). (c) Cross-shore transport (onshore positive). (d) Bed change in 1 h.

![Results: cross-shore transport and bed change under high and low waves](figs/result_shore.webp)

**Figure 4** Cross-shore transport of (a) storm and (b) calm (pale yellow: checked range; the vertical units differ). (c) Bed change
in 30 min (not checked).

![Results: bed level of the collapsing sand bluff at the start and after 300 s, and the section along row 5](figs/result_bluff.webp)

**Figure 5** Collapsing sand bluff (bluff). (a) Initial bed level, (b) after 300 s; the dashed line is the position of the section in
(c). (c) Section along the row j = 5. After 100 s the sand fallen from the bluff has raised the bed to near the water surface, and a cell
6 cm deep lies next to a cell 4.0 m deep. The limit acts in such cells.

| Configuration | Quantity | Value | Tolerance |
|---|---|---|---|
| base | comparison with the reference (4 files) | all digits identical | zero difference (ULP = 0, RTOL = 0) |
| stir | $`u_{rms}`$ / $`\tau_{*w}`$ / $`C_{eq}`$ / model C (middle cell) | 0.1565 m/s / 0.0666 / 3.3241e-5 / 3.3238e-5 | — |
| stir | max relative difference of the concentration / conservation of the total | 4.9e-7 / 3.2e-12 | 1e-5 / 1e-10 |
| bed | U / h / mean wave direction / $`q_b`$ (middle cell) | 0.4498 m/s / 2.223 m / 29.76° / 1.0505e-5 m²/s | — |
| bed | relative difference of the rate / direction difference / increase by the waves | 1.3e-7 / 0 rad / at least 2.24 times | 1e-5 / 1e-5 rad / > 1.5 times |
| base | total longshore transport (bed load + suspended) | −1.5563e-3 + −4.1559e-2 = −4.3115e-2 m³/s | all rows < 0 |
| base | surf zone / maximum of $`D_b`$ / peak | i = 87–110 / i = 98 / i = 96 | peak in the surf zone |
| base | maximum offshore (i < 82) ÷ peak | 2.66e-6 ÷ 3.75e-4 m²/s (0.71 %) | 5 % |
| base | difference of the row totals / row difference of the bed change | 7.8e-6 / 3.8e-6 m | 1e-4 / 1e-5 m |
| base | $`H_{rms}`$ / h / $`\alpha_b`$ at the breaker i = 90 → $`Q_{CERC}`$ / ratio | 0.835 m / 2.549 m / 8.56° → 2.7614e-2 m³/s / 1.56 | 0.2–5 |
| base | sum of the cross-shore transport in the surf zone / max deposition and erosion | −1.26e-3 m²/s / +0.0015 m (i = 92), −0.0058 m (i = 103) | < 0 / deposition offshore |
| closed | max bed change / conservation of the total | 0.0060 m / 5.6e-13 | > 1e-3 m / 1e-10 |
| asym | max relative difference (872 cells) / max $`u_a`$ | 5.8e-7 / 0.0609 m/s (i = 97, h = 1.690 m) | 2e-4 / — |
| storm | max $`q_x`$ in i = 21–111 | −4.12e-6 m²/s | < 0 |
| calm | min $`q_x`$ in i = 47–90 (44 cells) (surf zone from i = 95) | 8.38e-8 m²/s | > 0 |
| turb | difference of Wkb / of Wu (relative to the maximum) | 9.3e-6 / 1.2e-6 | 1e-4 / 1e-4 |
| turb | max $`k_b`$ / its position / max $`D_b`$ | 1.9157e-2 m²/s² / i = 109 (h = 0.30 m) / i = 98 | shoreward |
| turb | longshore transport / ratio to the base / row difference | −4.3937e-2 m³/s / 1.019 / 7.3e-6 | 1–1.5 / 1e-4 |
| bluff | min $`h_s`$ / bed change / conservation of the total | 0 m / −6.42 to +4.29 m / 2.2e-15 | −1e-12 m / 10 m / 1e-10 |
| bluff | number of times the limit acted (cells × steps) | 459 | at least 1 |
| bluffn | min $`h_s`$ / bed change / number of times the limit acted | 0 m / −4.77 to +5.24 m / 221 | −1e-12 m / 10 m / at least 1 |

- The 4 regression files agree with the reference in all digits, the 7 restart files are byte-identical, and the 7 invalid settings
  stop.
- The differences from the assembled formulas are at the rounding level of the single-precision output (bottom of Figure 2). stir
  checks only the wave shear stress (no current), and bed only the wave–current combination ($`u_a = 0`$). The dimensionless bed load
  $`q_b/\sqrt{sgd^3}`$ of bed is 0.924, against 0.978 by the wave–current bed load formula of Soulsby (1997) and 0.410 by MPM for the
  current alone (not checked; the comparison of explanation §8.4).
- 96 % of the longshore transport is suspended load, and the peak of the cross-shore distribution (i = 96, x = 955 m) lies 2 cells
  offshore of the maximum of $`D_b`$ (i = 98). The maximum longshore current is 0.222 m/s (x = 975 m), and 0.208 m/s in the peak
  cell.
- In the base the cross-shore transport is offshore everywhere, about 1e-5 m²/s even offshore of the surf zone (Figure 3 (c)). These
  are waves for which the undertow of $`\boldsymbol{u}^E`$ beats $`u_a`$; in calm this reverses offshore of the surf zone (Figure 4
  (b)).
- The uniform lowering of 2–3 mm offshore of the surf zone (Figure 3 (d)) is not transported sand but the sand held in suspension
  (at x = 595 m, Δz = −2.20 mm against $`-h_s/(1 - \lambda)`$ = −2.30 mm). The deposition and erosion in the surf zone are the
  convergence and divergence of the cross-shore transport.
- storm lowers the bed by 3–8 mm everywhere, mostly by the sand held in suspension (at i = 86, Δz = −8.4 mm against
  $`-h_s/(1 - \lambda)`$ = −6.4 mm). calm deposits 0.8 mm near the offshore edge of the surf zone (i = 98) but erodes 3.8 mm on the
  shoreline side (i = 106). The swash transport that returns sand onshore near the shoreline is not part of this case, and the check
  covers only the direction of transport offshore of the surf zone (Figure 4 (c)).
- The breaking turbulence raises the stirring speed by a factor of 1.100 in the cell of maximum $`k_b`$ (i = 109), 1.145 in the last
  wave cell (i = 110, h = 0.20 m) and 1.008 in the cell of maximum $`D_b`$, and increases the longshore transport by 1.9 %. The margin
  above the lower bound 1 of the ratio is small, reflecting the small effect of the turbulence.
- bluff without the limit stops at 111 s with a Courant number above 1. At that moment the minimum of $`h_s`$ is −1.1e4 m and the largest
  bed change 3.5e5 m. The total is conserved to 7.8e-15 even then, so the check of conservation alone does not find this
  breakdown. With the limit, the volume concentration still rises to 0.75 in cells whose depth falls quickly because of the fallen sand,
  and the run ends with the warning on the number of cell updates above a volume concentration of 0.1 (187 in all).
- bluffn without the limit stops at 89 s with a Courant number above 1. If the limit is applied only to the cells inside the grid and not
  to the copies beyond the sides, 2e16 m of sand enters at 120 s from the copy of a side cell that the fallen sand has left almost dry
  (2e-37 m deep, $`h_s`$ = 0.015 m), and the largest bed change becomes 2.9e17 m. With the limit on the copies as well, $`h_s`$ is
  at most 0.013 m (after 300 s).
- The smallest margin to a tolerance is the row difference of the bed change (0.37 of the tolerance). The row differences are taken
  to come from the lateral Neumann boundary faces of the Limitations section (developer.md §90.9 records that the row differences left
  after the fix of the sediment boundary are at the level of a computation on a fixed bed; this run does not isolate the cause).

## Limitations

- Most checks are agreement with formulas assembled from the model output (orbital velocity, mean wave direction, velocity, depth,
  roller energy) and confirm that the implementation follows the formulas. The correctness of the output waves and flow is checked
  in [test/wfshoal](../../wfshoal/en/README.md) and [test/wfcurrent](../../wfcurrent/en/README.md), and the validity of the formulas
  themselves (field transport rates) is not checked here.
- The comparison with CERC is of the order of magnitude only (0.2–5 times). The equilibrium concentration coefficient,
  $`f_{Sk}`$, $`f_{As}`$ and the CERC K are calibration quantities, and whether erosion or recovery of the beach wins is sensitive to
  $`f_{Sk}`$ and $`f_{As}`$.
- The coefficients $`p_2, \dots, p_6`$ of the onshore velocity are those of XBeach; with the best-fit values of Ruessink et al. (2012),
  $`u_a`$ becomes 0.6–0.8 times at $`U_r`$ ≈ 0.1–0.3 and about 1.1 times at $`U_r`$ ≈ 2–20 (explanation §8.3). $`U_r`$ in this case is
  0.023–16.6.
- For the breaking turbulence, only the implementation of the addition to $`u_w`$ (our own simplification) as written and the
  increase of the longshore transport are checked.
- The beach is a straight coast uniform alongshore only. Topography with groynes, rip currents or shoreline undulations, and the
  decay and growth of shoreline undulations, are not checked. storm and calm last 30 min, and the bed is far from equilibrium.
- bluff and bluffn confirm that the limit acts and that the computation does not break down. How the bluff collapses, and the bed it leaves, are
  compared with neither observations nor theory.
- There is no swash transport (the phase-averaged waves stop short of the shoreline). The swash zone is `f_wfswash`, checked by
  [test/wfswash](../../wfswash/en/README.md). There is no horizontal diffusion of suspended load, and bed load and suspended load have
  one representative grain size each.
- The default opening reallocation `f_opening_dynamic = 3` has a first-order friction bias for flow along a uniform slope, and the
  longshore transport on the beach is about 3 % less than with 2 (developer.md §68.41; the cause of the bias and a remedy are
  unresolved). This case runs with the default.
- On lateral Neumann boundary faces the default combination of values of the advection term does not apply, so quantities that
  should be uniform alongshore show tiny row differences (7.8e-6 in the row totals of longshore transport, 3.8e-6 m in the bed
  change; [advection scheme](../../../docs/en/users_guide/advection.md) §4.4).
- The checks of this test do not use `wavefield.csv`, so the correctness of its contents (the wave ledger) is not checked (the
  comparison with the reference only checks that the values do not change).

## How to run

```
make
./Run.sh            # serial + comparison with the reference + 11 checks (about 3 minutes or less on 1 thread)
./Run_MPI.sh 2      # MPI (2 ranks; 8 rows, so np ≤ 4)
python3 Fig.py      # draws Figures 1–5 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

Pass or fail is decided by the comparison with the reference (item 1), `Check_wfsed.py` (items 2–8 and 11) and the comparisons inside
`Run.sh` (items 9 and 10). `Run_MPI.sh` compares the base with the serial reference under the same rule, runs stir, bed, closed, storm,
calm, turb, bluff, bluffn and the restart on N ranks with the same checks, and compares the distributions of stir, bed, closed, turb,
bluff and bluffn (Z, H, u, Hs `*9998.bil`) byte for byte with a 1-rank run of the same binary. The reference is regenerated with `./Run.sh -u` only after a human
has checked the results (absolute rule 1 of CLAUDE.md). The nightly CI runs it serially, with MPI (np = 1, 2, 4) and with a
`-fcheck=all` build (it is not in the CI on every push, because it takes long).

| File | Content |
|---|---|
| `make_z.py` | generates the topographies `z.txt`, `z_bluff.txt` and `z_bluffn.txt` (originally a copy of test/wfcurrent's; it also writes `z_rot.txt`, which this case does not use; the input is committed) |
| `param.txt` and `param_*.txt` | parameters of each configuration (18 files) |
| `Run.sh`, `Run_MPI.sh` | runs and checks (items 1–11) |
| `Check_wfsed.py` | checks (items 2–8 and 11; standard library only) |
| `reference/` | the `Log.txt`, `Z9998.txt`, `Hs9998.txt`, `wavefield.csv` and `param.txt` compared against, and the build record (`env/`) |
| `Fig.py` | Figures 1–5 (uses the readers and formula functions of `Check_wfsed.py`) |
| `result*/`, `save_*/` | results and saves. The checks use the final output (`*9998.bil`) and `state.dat` |

## Related documents

- [Coastal wave field](../../../docs/en/users_guide/wavefield.md#action-on-sediment-f_wfsed) — action on sediment (`f_wfsed`), calibration of beach erosion and recovery, output of longshore transport and comparison with CERC
- [Explanation of the coastal wave field](../../../docs/en/users_guide/wavefield_models.md#8-action-on-sediment-f_wfsed) §8 — formulas of stirring, breaking turbulence, transport velocity, form of transport and the comparison with CERC
- [Explanation of sediment](../../../docs/en/users_guide/sediment.md#4-suspended-sediment-f_suspend) §4 — exchange and equilibrium concentration of suspended load, settling velocity
- [Advection scheme](../../../docs/en/users_guide/advection.md) §4.4 — lateral Neumann boundary faces and the defaults of the advection term
- developer.md §90.9 (sediment at lateral Neumann sides), §90.10 and §90.11 (implementation and verification of stages W4 and W5), §90.14
  (stirring by breaking turbulence), §90.23 (check against Ruessink et al. 2012), §265 (limit on the outgoing suspended load), §68.41 (`f_opening_dynamic = 3` and the longshore
  current on a beach) (Japanese)
- [test/wfcurrent](../../wfcurrent/en/README.md) (longshore current on the same beach), [test/wfswash](../../wfswash/en/README.md) (swash
  transport), [test/suspend](../../suspend/en/README.md) (equilibrium concentration and conservation of suspended load)

## References

[^soulsby97]: Soulsby, R. L. (1997) Dynamics of Marine Sands: A Manual for Practical Applications. Thomas Telford, London. Wave friction factor (eq. 62a), combination of wave and current shear stresses (eqs. 69 and 70).
[^swart74]: Swart, D. H. (1974) Offshore sediment transport and equilibrium beach profiles. Delft Hydraulics Laboratory, Publication No. 131.
[^rubey33]: Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64.
[^reniers04]: Reniers, A. J. H. M., Roelvink, J. A. & Thornton, E. B. (2004) Morphodynamic modeling of an embayed beach under wave group forcing. J. Geophys. Res. 109, C01030.
[^vtdv09]: van Thiel de Vries, J. S. M. (2009) Dune erosion during storm surges. PhD thesis, Delft University of Technology.
[^ruessink12]: Ruessink, B. G., Ramaekers, G. & van Rijn, L. C. (2012) On the parameterization of the free-stream non-linear wave orbital motion in nearshore morphodynamic models. Coastal Engineering 65, 56–63. (Eqs. (6)–(10); the best-fit coefficients on p. 58)
[^battjes75]: Battjes, J. A. (1975) Modeling of turbulence in the surf zone. Proc. Symposium on Modeling Techniques, ASCE, San Francisco, 1050–1061. (the original paper has not been checked)
[^svendsen84]: Svendsen, I. A. (1984) Wave heights and set-up in a surf zone. Coastal Engineering 8, 303–329.
[^rs89]: Roelvink, J. A. & Stive, M. J. F. (1989) Bar-generating cross-shore flow mechanisms on a beach. J. Geophys. Res. 94(C4), 4785–4800. (Exponential decay of breaking turbulence towards the bed; the form of the formula follows the turb implementation of XBeach)
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. & Lescinski, J. (2009) Modelling storm impacts on beaches, dunes and barrier islands. Coastal Engineering 56, 1133–1152. Formulations and defaults are from the XBeach manual (xbeach.readthedocs.io) and the public source code (params.F90).
[^ki70]: Komar, P. D. & Inman, D. L. (1970) Longshore sand transport on beaches. J. Geophys. Res. 75(30), 5914–5927.
