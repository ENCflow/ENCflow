# test/wfshoal — coastal wave field on a beach profile: shoaling, refraction, breaking, unsteady propagation

> English mirror of test/wfshoal/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Waves enter a beach profile of slope 1/80 from offshore, and the wave height and direction of the wave field (`fn_wavefield`) are
compared with linear theory (shoaling, Snell's law) and with the discrete steady solutions and the energy balance integrated with a
fine step that `Check_wfshoal.py` builds independently. The case also checks the propagation of the unsteady front, the ledger (energy
budget), restarts, the interpolation of the offshore wave series, and that the wave field does not act on the flow. The method is described
in the chapter [Coastal wave field](../../../docs/en/users_guide/wavefield.md) and in the [explanation](../../../docs/en/users_guide/wavefield_models.md) §2–§5.

Shoaling and saturation of regular waves agree with the discrete solution and linear theory to a relative 5.72e-8 (the size of the
single-precision rounding of the output). Refraction deviates from Snell's law for depths of 1 m or more by at most 1.52° (40 directional bins)
and 0.63° (80), and the wave height by 0.50 % and 0.29 %. Breaking of random waves (Baldock et al., Janssen & Battjes with bottom friction)
agrees with the discrete solution to 5e-8, and the difference from the energy balance with a fine step is 0.93 % and 0.97 % of the offshore
wave height. The unsteady front is at 434.2 m against a group-velocity travel distance of 435.0 m.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, cross-shore section, cells near the shoreline, direction per configuration](figs/setup.webp)

**Figure 1** Setup. (a) Plan (vertical scale ×3). Waves enter through the west side; the north and south sides are lateral Neumann, so the
solution must be uniform alongshore (the 8 rows bit-identical). The checks use the northern row j = 1. (b) Cross-shore section. The slope is a
uniform 1/80 and the shoreline is at x = 1100 m. The dimension lines at the top are the cells where waves are solved (depth above 0.1 m,
i ≤ 109) and the range where refraction is compared with theory (depth 1 m or more, i ≤ 102). (c) Close-up near the shoreline. The
topography is constant within each cell (raster). (d) Offshore direction of travel per configuration (counterclockwise from east). In the
base configuration it changes from 340° to 20° during 0–20 min, the short way across 0°.

| Item | Value |
|---|---|
| Domain | 1200 m × 80 m (120 × 8 cells, Δx = Δy = 10 m). Rows j count from the north, cells i from the west ($`x_i = (i - 0.5)\Delta x`$) |
| Topography | Beach of uniform slope 1/80, $`z = (x - 1100)/80`$ (`make_z.py` writes `z.txt`). Depth 13.6875 m at cell 1, 0.0625 m at cell 110, land from cell 111 eastward |
| Water and flow | At rest with water level 0 (`f_htype = 2`). The wave field does not act on the flow (`wf_flow` at its default 0) |
| Wave boundaries | `wf_bc_side = 1, 0, 2, 2` (west incident, east absorbing, north and south lateral Neumann) |
| Wave cells | Cells i = 1–109 whose depth exceeds `wf_hmin` = 0.1 m (default) |
| Wave-field coefficients | $`N_\theta`$ = 40 directional bins (default; 9° wide), γ = 0.78, α = 1, $`\gamma_{max}`$ = 0.6, ρ = 1025 kg/m³ (all defaults), g = 9.8 m/s² |
| Time | dt = 0.5 s. The quasi-steady configurations run 1 s (base 1800 s), the unsteady one 900 s |
| Output | Text and bil (single precision). The checks use the bil files Wh (wave height), Wa (mean direction), Wb (breaking dissipation), Wu (bottom orbital velocity) and the ledger `wavefield.csv` |

There are 11 configurations (parameter files); the item numbers refer to the pass criteria.

| Configuration | Content | Items |
|---|---|---|
| base `param.txt` | Time series of random waves (0 min: $`H_{m0}`$ 1.0 m, T 8 s, 340°, spreading 20°; 20 and 40 min: 1.5 m, 9 s, 20°, 15°). The quasi-steady field is solved again every 600 s (until 1800 s). Baldock breaking, bottom friction $`f_w`$ = 0.02, Wu and Wb written | 1, 2 |
| shoal | Regular waves H = 1 m, T = 8 s, normal incidence (0°). `wf_tol` = 1e-8 | 3 |
| refr, refr80 | Regular waves H = 0.2 m, T = 8 s, 30°, `wf_tol` = 1e-8. 40 and 80 directional bins | 4 |
| brk | Random waves $`H_{m0}`$ = 1.5 m, T = 8 s, unidirectional at normal incidence (`wf_spread = 0`). Baldock et al. (1998), `wf_tol` = 1e-8 | 5, 6 |
| brkjb | brk with Janssen & Battjes (2007) and $`f_w`$ = 0.02 | 5 |
| unst | brk in the unsteady mode (`wf_mode = 1`) from calm (`f_wf_init = 0`) for 900 s. Saved to `save_all/` | 6, 7 |
| rt1 → rt2 | unst saved to `save_rt/` at 100 s (the front is in the middle of the domain), restored and continued to 900 s | 7 |
| nowf | base without `fn_wavefield` (the wave field not enabled) | 8 |
| bad | base with `wf_ntheta = 30` (not a multiple of 8) | 9 |

## Theory

**Energy balance.** For the energy density $`E_m`$ of directional bin m (centre direction $`\theta_m`$) the phase-averaged balance with
one representative period is solved. The group velocity follows from the linear dispersion relation[^dd91].

```math
\frac{\partial E_m}{\partial t} + \nabla\cdot\left(c_g\,\hat{\mathbf e}_m E_m\right)
+ \frac{\partial (c_\theta E_m)}{\partial \theta}
= -\left(D_w + D_f\right)\frac{E_m}{E},\qquad
\sigma^2 = g\,k\tanh(kh),\qquad
c_g = \frac{\sigma}{2k}\left(1 + \frac{2kh}{\sinh 2kh}\right)
```

The wave height is $`H_{rms} = (8E/\rho g)^{1/2}`$ for random waves, written as $`H_{m0} = \sqrt2\,H_{rms}`$, and $`H = (8E/\rho g)^{1/2}`$ for
regular waves. The bottom orbital velocity is $`u_{rms} = H_{rms}\sigma/(2\sqrt2\sinh kh)`$ (the XBeach definition[^xbeach]), and the offshore
wave energy is $`\rho gH_{m0}^2/16`$ for random waves and $`\rho gH^2/8`$ for regular waves.

**Discrete steady solution.** Spatial transport uses the two-link decomposition (ENCflow's own): the propagation velocity is split
non-negatively into the axis and diagonal links that bracket its direction, and each link carries energy upwind. For normal incidence (θ = 0)
with uniformity alongshore only the x-axis link carries energy, so the steady discrete equation becomes a balance per cell. Upstream of the
boundary is a virtual donor that carries the offshore waves $`E_0`$ at the group velocity of cell 1.

```math
c_{g,i}E_i + \Delta x\,D(E_i) = c_{g,i-1}E_{i-1},\qquad E_i \le E_{max}(h_i),\qquad c_{g,0}E_0 \equiv c_{g,1}E_0
```

`Check_wfshoal.py` solves this for $`E_i`$ by bisection with dissipation D written independently from the forms in the literature, and
compares the model with it.

**Shoaling and saturation (shoal).** Regular waves have D = 0 and the saturation limit $`E_{max} = \rho g(\gamma h)^2/8`$. The recursion
conserves $`c_gE`$, so offshore of the saturated zone it is linear shoaling itself, and in the saturated zone it is capped at γh
($`c_{g,1}`$ is the group velocity of cell 1).

```math
H_i = \min\!\left(H_0\sqrt{\frac{c_{g,1}}{c_{g,i}}},\ \gamma h_i\right)
```

**Refraction (refr).** The speed $`c_\theta`$ of advection in direction space moves energy to the neighbouring bins. On parallel depth
contours the direction follows Snell's law and the wave height follows the shoaling coefficient $`K_s`$ and the refraction coefficient
$`K_r`$[^dd91] ($`\theta_0`$ = 30°; $`c_1`$ and $`c_{g,1}`$ are the values of cell 1).

```math
c_\theta = \frac{\sigma}{\sinh 2kh}\left(\sin\theta\,\frac{\partial h}{\partial x} - \cos\theta\,\frac{\partial h}{\partial y}\right),\qquad
\frac{\sin\theta}{c} = \frac{\sin\theta_0}{c_1},\qquad
H = H_0K_sK_r,\quad K_s = \sqrt{\frac{c_{g,1}}{c_g}},\quad K_r = \sqrt{\frac{\cos\theta_0}{\cos\theta}}
```

Direction space is solved with implicit first-order upwinding plus a deferred second-order correction with the van Leer limiter[^vanleer74]
(ENCflow's own combination). The error shrinks in proportion to the bin width (first-order convergence), so doubling the bins roughly halves
the error.

**Breaking and bottom friction (brk, brkjb).** Breaking of random waves follows Baldock et al. (1998)[^baldock98] or Janssen & Battjes
(2007)[^jb07], bottom friction the form with the coefficients of Guza & Thornton (1985)[^gt85], and the limit is $`H_{rms} \le \gamma_{max}h`$
($`E_{max} = \rho g(\gamma_{max}h)^2/8`$). The forms follow the XBeach manual.

```math
D_w^{\mathrm{B}} = \frac{\alpha}{4}\rho g f\,Q_b\left(H_b^2 + H_{rms}^2\right),\quad Q_b = e^{-R^2};\qquad
D_w^{\mathrm{JB}} = \frac{3\sqrt\pi}{16}\alpha\rho g f\,\frac{H_{rms}^3}{h}\,Q_b,\quad
Q_b = 1 + \frac{4}{3\sqrt\pi}\left(R^3 + \frac{3}{2}R\right)e^{-R^2} - \mathrm{erf}(R)
```

```math
R = \frac{H_b}{H_{rms}},\qquad H_b = \frac{0.88}{k}\tanh\frac{\gamma kh}{0.88},\qquad f = \frac{1}{T},\qquad
D_f = 0.28\,\rho f_w u_{orb}^3,\qquad u_{orb} = \frac{\pi H_{rms}}{T\sinh kh}
```

**Energy balance with a fine step.** To see the size of the first-order upwind discretisation error, the model is also compared with the
continuous energy balance integrated by the fourth-order Runge–Kutta method with Δx/100 (the limit $`E \le E_{max}`$ applied at each cell
centre). The difference is first order in Δx, and the tolerance is coarse.

```math
\frac{d(Ec_g)}{dx} = -D(E),\qquad h(x) = \frac{1100 - x}{80}
```

**Unsteady front (unst).** The energy front of waves entering calm water travels at the group velocity. The model front $`x_f`$ is the
position where $`E/E_{steady} = (H/H^{\mathrm{brk}})^2`$ drops below 0.5 (linear interpolation with the previous cell); it is compared with the
distance $`x_{cg}`$ travelled at the group velocity from the offshore edge x = 0 (the check integrates with Δt = 0.01 s). After a long enough
time the field reaches the same discrete steady solution as the quasi-steady configuration brk.

```math
\int_0^{x_{cg}(t)}\frac{dx}{c_g\bigl(h(x)\bigr)} = t
```

**Ledger.** `wavefield.csv` holds the converged rates (W) at each update in the quasi-steady mode and cumulative amounts (J) in the unsteady
mode. The residual I is, in the quasi-steady mode, the rate of change of storage in the last iteration (it approaches 0 as `wf_tol` is
reduced) and, in the unsteady mode, the difference between the change of storage and the net input (the size of rounding errors). S is the
storage $`\sum EA`$ and $`S_0`$ its value at the start.

```math
\begin{aligned}
I_{\mathrm{qs}} &= \mathrm{in} - \mathrm{out} - \mathrm{absorbed} - \mathrm{breaking} - \mathrm{friction} - \mathrm{limit} + \mathrm{trunc}\\
I_{\mathrm{un}} &= (S - S_0) - (\mathrm{in} - \mathrm{out} - \mathrm{absorbed} - \mathrm{breaking} - \mathrm{friction} - \mathrm{limit} - \mathrm{dry} + \mathrm{trunc})
\end{aligned}
```

**Offshore wave series (base).** Between rows k and k + 1 of the series the values are interpolated linearly; the direction is interpolated
by the short-way difference and wrapped into [0°, 360°) (340° → 20° is +40°). w is the fraction of the time between the rows.

```math
H(t) = H_k + w\,(H_{k+1} - H_k),\qquad \theta(t) = \theta_k + w\,\Delta\theta_k,\qquad
\Delta\theta_k = \mathrm{mod}(\theta_{k+1} - \theta_k + 540^\circ,\ 360^\circ) - 180^\circ
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`E_m`$, E | Energy density of directional bin m, total energy density $`\sum_m E_m\Delta\theta`$ | J/m²/rad, J/m² |
| θ, $`\theta_m`$, $`\theta_0`$ | Direction of travel (counterclockwise from east), centre of bin m, offshore direction | rad (° in figures and tables) |
| σ, T, f | Angular frequency 2π/T, representative period, representative frequency 1/T | rad/s, s, 1/s |
| k, h | Wavenumber, still-water depth | 1/m, m |
| c, $`c_g`$, $`c_\theta`$ | Phase speed σ/k, group velocity, speed of refraction in direction space | m/s, m/s, rad/s |
| $`c_1`$, $`c_{g,1}`$ | c and $`c_g`$ of cell 1 (h = 13.6875 m) | m/s |
| H, $`H_{rms}`$, $`H_{m0}`$ | Height of regular waves, root-mean-square height of random waves, significant wave height | m |
| $`H_0`$ | Offshore wave height (H for regular waves, $`H_{m0}`$ for random waves; $`H_{m0,0}`$ = 1.5 m) | m |
| $`H_b`$, R, $`Q_b`$ | Breaking wave height, $`H_b/H_{rms}`$, fraction of breaking waves | m, —, — |
| γ, $`\gamma_{max}`$, α | Breaking coefficient (also used for regular-wave saturation), limit coefficient, dissipation coefficient | — |
| $`D_w`$, $`D_f`$, D | Breaking and bottom-friction dissipation, and their sum | W/m² |
| $`f_w`$, $`u_{orb}`$, $`u_{rms}`$ | Bottom friction coefficient, orbital velocity of friction, bottom orbital velocity | —, m/s, m/s |
| $`E_{max}`$ | Upper limit of energy | J/m² |
| $`x_f`$, $`x_{cg}`$ | Model front, distance travelled at the group velocity | m |
| ρ, g, Δx | Density of sea water, gravitational acceleration, grid spacing | kg/m³, m/s², m |

## Pass criteria

`Run.sh` checks the following 9 items and passes when all hold. Items 2–7 are checked by `Check_wfshoal.py` on the wave cells i = 1–109 of
the northern row j = 1 of the bil files and on the ledger `wavefield.csv` (uniformity alongshore is bit-identity of all 8 rows). The
superscript d denotes the discrete steady solution and th theory.

**1. Agreement with the reference** (base; `../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in `Log.txt`, `wavefield.csv` and
`Wh0001.txt` of `result/` are compared with the numbers at the same positions in `reference/` (all columns, including column 4 of
`Log.txt`, Runge). $`a`$ is the model, $`b`$ the reference and $`q`$ the last printed digit; every printed digit must agree (ULP = 0).
If `param.txt` differs from `reference/param.txt`, the comparison stops as impossible.

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. Base** (`Check_wfshoal.py base`). The ledger times are exactly 0, 600, 1200 and 1800 s; the offshore waves of each row equal the
interpolation of the series, and each row has at least 1 iteration and a last residual < 1e-4 (the direction difference is wrapped into
−180° to 180°). The 8 rows of Wh and Wu of the output at 1800 s are bit-identical, and Wu equals the formula ($`H_{rms}`$ = Wh/√2, T = 9 s).

```math
\max_t\left(\lvert H_{bc} - H(t)\rvert,\ \lvert T_{bc} - T(t)\rvert,\ \lvert\theta_{bc} - \theta(t)\rvert\right) < 10^{-4},\qquad
\max_i\frac{\lvert \mathrm{Wu}_i - u_{rms,i}\rvert}{u_{rms,i}} < 10^{-5}
```

**3. Shoaling and saturation** (shoal). The 8 rows of Wh are bit-identical. H agrees with both the discrete solution and linear theory with
saturation (the $`H_i`$ of the theory section; $`n_{sat}`$ is the number of cells capped at γh); the wave height of i ≥ 110 (depth 0.1 m or less
and land) is 0; and the ledger residual of every row is below 1e-9 of the inflow.

```math
\max_i\frac{\lvert H_i - H_i^{\mathrm d}\rvert}{H_i^{\mathrm d}} < 2\times10^{-6},\qquad
\max_i\frac{\lvert H_i - H_i^{\mathrm{th}}\rvert}{H_i^{\mathrm{th}}} < 2\times10^{-6},\qquad
n_{sat} \ge 10,\qquad \max\frac{\lvert I_{\mathrm{qs}}\rvert}{\mathrm{in}} < 10^{-9}
```

**4. Refraction** (refr, refr80). In both, the 8 rows of Wh and Wa are bit-identical. For the cells with depth 1 m or more (i ≤ 102), the
maximum difference $`\Delta_\theta`$ between the mean direction Wa and Snell's law and the maximum relative difference $`\Delta_H`$ between
the wave height and $`H_0K_sK_r`$ satisfy the left two conditions with 40 bins and the right two as ratios with 80 bins. The ledger residual
(40 bins) is below 1e-6 of the inflow.

```math
\Delta_\theta^{(40)} < 2^\circ,\qquad \Delta_H^{(40)} < 0.01,\qquad
\frac{\Delta_\theta^{(80)}}{\Delta_\theta^{(40)}} < 0.65,\qquad \frac{\Delta_H^{(80)}}{\Delta_H^{(40)}} < 0.65
```

**5. Breaking** (brk, brkjb). The 8 rows of Wh are bit-identical. The model agrees with the $`H_{m0}`$ of the discrete solution
$`E_i^{\mathrm d}`$ (D is $`D_w^{\mathrm B}`$ for brk and $`D_w^{\mathrm{JB}} + D_f`$ for brkjb) and with the breaking dissipation $`D_w`$
(in cells with $`D_w`$ > 1 W/m²) and the bottom orbital velocity computed from it, and differs from the solution $`H_{m0}^{\mathrm{ode}}`$ of
the energy balance with a fine step by less than 2 % of the offshore wave height. The ledger residual is below 1e-8 of the inflow, and the
last row has out = 0 and limit > 0 (no energy leaves through the lateral sides, and the limit acts).

```math
\max_i\frac{\lvert H_{m0,i} - H_{m0,i}^{\mathrm d}\rvert}{H_{m0,i}^{\mathrm d}} < 10^{-5},\qquad
\max_{D_w > 1}\frac{\lvert \mathrm{Wb}_i - D_w(E_i^{\mathrm d})\rvert}{D_w(E_i^{\mathrm d})} < 10^{-5},\qquad
\max_i\frac{\lvert \mathrm{Wu}_i - u_{rms}(E_i^{\mathrm d})\rvert}{u_{rms}(E_i^{\mathrm d})} < 10^{-5}
```

```math
\max_i\frac{\lvert H_{m0,i} - H_{m0,i}^{\mathrm{ode}}\rvert}{H_{m0,0}} < 0.02
```

**6. Unsteady** (unst and brk). The front at t = 60 s (output 0001), the difference between the final output (900 s) and the quasi-steady
solution of brk, and the cumulative ledger:

```math
\lvert x_f - x_{cg}(60\,\mathrm s)\rvert < 2\Delta x = 20\ \mathrm m,\qquad
\max_i\frac{\lvert H_i(900\,\mathrm s) - H_i^{\mathrm{brk}}\rvert}{H_i^{\mathrm{brk}}} < 10^{-5},\qquad
\max_t\frac{\lvert I_{\mathrm{un}}\rvert}{\mathrm{in}} < 10^{-9}
```

**7. Restart** (`Check_wfshoal.py rt` and `Run.sh`). The ledger of rt2 has at least one row, the time of each row is in the straight run unst,
the maximum relative difference of all the cumulative ledger columns (in, out, absorbed, breaking, friction, limit, dry, trunc) and of storage
and storage0 (where the straight run is nonzero) is below 1e-12, and rt2 is 0 where the straight run is 0. `wavefield.dat` and `state.dat`
in `save_rt/` and `result_rt2/Wh9998.bil` are byte-identical to `save_all/` and `result_unst/` of the straight run.

**8. No action on the flow** (`Run.sh`). `Log.txt` of nowf is byte-identical to the base `Log.txt`.

**9. Invalid setting** (`Run.sh`). bad stops with a nonzero exit code, and `Screen_bad.log` contains "wf_ntheta must be a multiple of 8".

## Results

![Results: shoaling and saturation of regular waves, direction and height under refraction](figs/result_shoal.webp)

**Figure 2** Shoaling and refraction. (a) Wave height of shoal. It follows linear shoaling (dashed) and is capped at the saturation γh
(dotted) in the 13 cells shoreward of x = 960 m (yellow range). (d) Its relative differences (log scale; a difference of 0 is drawn at the
bottom). (b)(c) Direction and wave height of refr. The grey range (depth below 1 m) is not compared. (e)(f) Differences from theory. The
grey bands are the tolerances for 40 bins.

![Results: wave height under breaking, breaking dissipation, differences from the discrete solution and the energy balance](figs/result_brk.webp)

**Figure 3** Breaking of random waves. (a)(b) Significant wave height with the energy balance with a fine step (dashed) and the limit
$`\sqrt2\,\gamma_{max}h`$ (dotted). Open circles are the cells at the limit. (c) Breaking dissipation (dots are the formula evaluated with the
E of the discrete solution). (d)(e) Relative differences from the discrete solution and the formulas (tolerance 1e-5). (f) Difference from the
energy balance (% of the offshore wave height; tolerance ±2 %).

![Results: unsteady front, reaching the quasi-steady solution, cumulative ledger, offshore wave series](figs/result_time.webp)

**Figure 4** Time handling. (a) $`E/E_{steady}`$ of unst at t = 60 s and 120 s with the distances travelled at the group velocity (dashed).
The grey band is the tolerance of the check at 60 s, and the black dots are the model fronts. (b) Maximum difference from the quasi-steady
solution of brk (the dashed line is 199 s, when the group velocity reaches the last wave cell). (c) Residual of the cumulative ledger (rt2 is
the restart continuation). (d) Offshore direction of the base configuration and the values at the update times (the numbers are the wave
height and period).

| Item | Configuration | Quantity checked | Model | Tolerance |
|---|---|---|---|---|
| 1 | base | Comparison with the reference (3 files) | identical | all digits |
| 2 | base | Difference of offshore H, T and direction from the interpolation | 0 | < 1e-4 |
| 2 | base | Iterations per update (0, 600, 1200, 1800 s) and last residual | 151, 141, 127, 1; max 9.99e-5 | < 1e-4 |
| 2 | base | Relative difference of Wu from the formula | 8.0e-8 | < 1e-5 |
| 3 | shoal | Difference from the discrete solution, from linear theory and γh | 5.72e-8, 5.72e-8 | < 2e-6 |
| 3 | shoal | Saturated cells / ledger residual | 13 (i = 97–109) / 4.67e-16 | ≥ 10 / < 1e-9 |
| 4 | refr | Maximum direction difference (40, 80 bins) | 1.520°, 0.630° (i = 100, h = 1.31 m) | < 2° (40) |
| 4 | refr | Maximum relative height difference (40, 80 bins) | 0.0050, 0.0029 | < 0.01 (40) |
| 4 | refr | Ratio of 80 to 40 (direction, height) / ledger residual | 0.415, 0.574 / 2.35e-9 | < 0.65 / < 1e-6 |
| 5 | brk | Relative differences of $`H_{m0}`$, Wb, Wu | 5.06e-8, 4.54e-8, 5.72e-8 | < 1e-5 |
| 5 | brk | Difference from the energy balance / ledger residual | 0.0093 (i = 106, h = 0.56 m) / 1.63e-9 | < 0.02 / < 1e-8 |
| 5 | brkjb | Relative differences of $`H_{m0}`$, Wb, Wu | 4.52e-8, 7.48e-8, 5.78e-8 | < 1e-5 |
| 5 | brkjb | Difference from the energy balance / ledger residual | 0.0097 (i = 107, h = 0.44 m) / 7.05e-10 | < 0.02 / < 1e-8 |
| 5 | brk, brkjb | Cells at the limit | 3 (i = 107–109), 2 (i = 108, 109) | not checked |
| 6 | unst | Front at 60 s and group-velocity travel distance | 434.2 m and 435.0 m (difference 0.8 m) | < 20 m |
| 6 | unst | Difference from the quasi-steady solution at 900 s / cumulative ledger residual | 0 / 3.95e-14 | < 1e-5 / < 1e-9 |
| 7 | rt2 | Difference of the 14 ledger rows (120–900 s) / columns 0 in every row / 3 files | 0 / out, friction, dry, trunc, storage0 stay 0 / byte-identical | < 1e-12 / 0 / identical |
| 8 | nowf | `Log.txt` | byte-identical | identical |
| 9 | bad | Stop with the reason | stops | — |

- **Shoaling is linear theory itself.** For normal incidence the two-link decomposition uses only the x-axis link, so the discrete steady
  solution conserves $`c_gE`$ exactly, and the only difference from linear theory is the single-precision rounding of the output (a relative
  6e-8 or so). The wave height peaks at 1.368 m at i = 96 (depth 1.81 m) and is capped at γh in the 13 cells shoreward of it (depth
  1.69–0.19 m).
- **Refraction lags behind Snell's law.** The model direction is larger than theory, and the difference is largest near 1.3 m depth (i = 100,
  x = 995 m). The lag remains in the shallow cells that are not compared: at the last wave cell (depth 0.19 m) the direction is 5.55° with 40
  bins and 4.65° with 80, against 3.91° from Snell's law (not checked). This is a property of unidirectional waves with zero spreading (see
  Limitations). The maximum height difference is +0.50 % at i = 74 (depth 4.56 m) with 40 bins and +0.29 % at i = 57 (6.69 m) with 80.
- **Position of breaking and breakdown of dissipation.** The breaking dissipation of brk exceeds 1 % of its maximum from i = 71 (depth 4.94 m)
  and peaks at 51.7 W/m² at i = 92 (2.31 m). The wave height peaks at i = 79 in both, 1.716 m for brk and 1.668 m for brkjb. In the last
  ledger row, of the inflow of 8.42e5 W (80 m wide), brk removes 99.3 % by breaking, 0.52 % by the limit and 0.20 % by absorption, and brkjb
  82.0 % by breaking, 17.5 % by friction, 0.29 % by the limit and 0.20 % by absorption.
- **The difference from the energy balance is largest near the shoreline.** It is −0.72 % in the middle of the surf zone (i = 86 for brk,
  depth 3.06 m) and +0.93–0.97 % near the shoreline (depth 0.4–0.6 m): the first-order upwind error appears where the gradients are steep. The
  margin to the 2 % tolerance is about a factor of 2.
- **Unsteady.** The front at t = 120 s is at 813.0 m, 4.9 m from the distance travelled at the group velocity, 808.1 m (not checked). The
  difference from the quasi-steady solution is 8.1e-4 at 180 s, and from 240 s the single-precision output is bit-identical; the storage stays
  at 1.2109e8 J from 240 s on.
- **Size of the ledger residual.** In the configurations with `wf_tol` = 1e-8 it is 1e-16 to 1e-9 of the inflow. The residual of the base
  configuration (default `wf_tol` = 1e-4) is 4.4e-4 to 9.6e-4 of the inflow and is not checked.

## Limitations

- Only a beach that is uniform alongshore (one-dimensional) is covered. Plan-view effects such as shadows of structures and oblique walls are
  checked in [test/wfshadow](../../wfshadow/en/README.md).
- Refraction is compared with theory only for unidirectional regular waves and depths of 1 m or more. Because the flux in direction space takes
  $`c_\theta`$ as the mean of the centres of neighbouring bins, waves with zero spreading lag behind Snell's law, and a difference of about 1.5°
  with the default 40 bins remains up to near the shoreline (developer.md §90.5; when the alongshore force matters, give directional spreading
  or more bins; "Scope and restrictions on combinations" in [Coastal wave field](../../../docs/en/users_guide/wavefield.md)).
- Breaking is compared only with the model's own discrete solution and with dissipation formulas that `Check_wfshoal.py` writes independently
  from the forms in the literature. There is no comparison with experiments or observations, and this case does not assess the accuracy of the
  breaking models (the difference between Baldock and Janssen & Battjes, the values of γ and α).
- There is only one grid, Δx = 10 m. Grid convergence of the difference from the energy balance with a fine step (the first-order upwind error,
  about 1 %) is not checked.
- The arrival of the front is checked at one time, t = 60 s. The offshore directional distribution (the cos^s distribution with spreading of
  20° and 15°) is not compared with theory.
- The restart configuration (unst) has no outflow, bottom friction, drying or truncation, so for the ledger columns out, friction, dry and
  trunc the check only confirms that they stay 0 after the restart. A save and restart while these columns have values is not checked.
- The model is phase-averaged with one representative period, so diffraction, reflection, frequency spreading and wind growth are not
  represented.
- In this case the wave field does not act on the flow. The action on the flow is checked in [test/wfcurrent](../../wfcurrent/en/README.md),
  changes of waves by currents in [test/wfdoppler](../../wfdoppler/en/README.md), the action on sediment in [test/wfsed](../../wfsed/en/README.md),
  and the swash zone in [test/wfswash](../../wfswash/en/README.md).

## How to run

```
make
./Run.sh            # serial + reference comparison + 9 checks (about 20 s or less on 1 thread)
./Run_MPI.sh 2      # MPI (2 ranks; 8 rows, so np ≤ 4)
python3 Fig.py      # draws Figures 1–4 into figs/ (English: python3 Fig.py en into en/figs/)
```

Pass or fail is decided by the reference comparison (item 1), `Check_wfshoal.py` (items 2–7) and the comparisons inside `Run.sh`
(items 7–9). `Run_MPI.sh` checks, with N ranks, base (items 1 and 2; ULP = 0 against the serial reference), brk (item 5), unst (item 6), the
restart byte comparisons (item 7) and nowf (item 8); for N ≠ 1 it compares `Wh0001.bil`, `Wh9998.bil` and `wavefield.csv` of brk and unst
byte for byte with a 1-rank run of the same binary (shoal, refr, brkjb, bad and `Check_wfshoal.py rt` are not run). The reference is
regenerated with `./Run.sh -u` only after a human has checked the results (absolute rule 1 of CLAUDE.md). CI runs the case on every push
serially and with MPI (np = 2), and nightly serially, with MPI (np = 1, 2, 4) and with a `-fcheck=all` build.

| File | Content |
|---|---|
| `make_z.py` | Generates the topography `z.txt` (the input is committed) |
| `param.txt` and `param_*.txt` | Parameters per configuration (11 files) |
| `Run.sh`, `Run_MPI.sh` | Runs and checks (items 1–9) |
| `Check_wfshoal.py` | Checks (items 2–7; standard library only) |
| `reference/` | `Log.txt`, `wavefield.csv`, `Wh0001.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1–4 (uses the dispersion relation, dissipation formulas and recursion of `Check_wfshoal.py`) |
| `result*/`, `save_all/`, `save_rt/` | Model results and saved states |

## Related documents

- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) — quasi-steady and unsteady modes, number of directional bins and accuracy, choice of breaking and bottom friction, ledger, scope
- [Explanation of the coastal wave field](../../../docs/en/users_guide/wavefield_models.md) §2–§5 — governing equations, two-link decomposition, refraction in direction space, boundaries, breaking and friction formulas
- developer.md §90.2, §90.3 (implementation and verification of stage W1), §90.5 (refraction lag of narrow-direction waves)
- [test/wfshadow](../../wfshadow/en/README.md) (shadows), [test/wfcurrent](../../wfcurrent/en/README.md) (action on the flow), [test/wfdoppler](../../wfdoppler/en/README.md) (changes of waves by currents)

## References

[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore.
[^vanleer74]: van Leer, B. (1974) Towards the ultimate conservative difference scheme. II. Monotonicity and conservation combined in a second-order scheme. J. Comput. Phys. 14, 361–370.
[^baldock98]: Baldock, T. E., Holmes, P., Bunker, S. & Van Weert, P. (1998) Cross-shore hydrodynamics within an unsaturated surf zone. Coastal Engineering 34, 173–196.
[^jb07]: Janssen, T. T. & Battjes, J. A. (2007) A note on wave energy dissipation over steep beaches. Coastal Engineering 54, 711–716. The form of the breaking wave height H_b is the Miche type of Battjes, J. A. & Janssen, J. P. F. M. (1978) Energy loss and set-up due to breaking of random waves. Proc. 16th ICCE, 569–587 (the same as the XBeach formulation).
[^gt85]: Guza, R. T. & Thornton, E. B. (1985) Velocity moments in nearshore. J. Waterway, Port, Coastal, Ocean Eng. 111(2), 235–256.
[^xbeach]: Roelvink, D., Reniers, A., van Dongeren, A., van Thiel de Vries, J., McCall, R. & Lescinski, J. (2009) Modelling storm impacts on beaches, dunes and barrier islands. Coastal Engineering 56, 1133–1152. Formulations and defaults are from the XBeach manual (xbeach.readthedocs.io) and the public source code (params.F90).
