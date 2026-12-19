# test/creep — Gaussian-hill benchmark of hillslope creep (linear diffusion)

> English mirror of test/creep/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test compares the hillslope creep of the landform module (`f_creep = 1` in `&list_geomorph`) with the analytical
solution of isotropic linear diffusion of a Gaussian hill. No water is placed (initial depth 0, no rain); only the
terrain moves. The largest absolute error at the four probes is 2.0e-4 m (0.02 % of the 1 m hill; tolerance 5e-3 m), and
its size and sign agree with an estimate from the leading terms of the modified equation. The model is described in the
[Sediment and landform change](../../../docs/en/users_guide/geomorph.md) chapter and in §2 of the
[sediment transport supplement](../../../docs/en/users_guide/sediment.md).

It also checks that, for the factor morfac that accelerates only the terrain update, morfac = 2 × 25 s gives the same
terrain as morfac = 1 × 50 s (equivalence of the MORFAC method[^roelvink06]), and that in four configurations of
depth-dependent creep (`creep_hstar`), where only the soil moves, the bedrock surface stays fixed, the total soil is
conserved and the soil thickness never goes negative. Nothing is compared with a reference; the analytical solution and
conservation laws decide.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, section through the centre row, depth-dependent creep, configurations](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A Gaussian hill sits in the middle of a 101 m square domain with walls (zero flux) on all
four sides. P1–P4 are the probes; the dashed circle is σ = 10 m. (b) Section through the centre row. Grey is the initial
ground; the dashed and dotted lines are the analytical solution at τ = 25 and 50 s. (c) Depth-dependent creep. Only the
soil $`s_d`$ moves; the bedrock surface $`z - s_d`$ stays fixed. (d) The six configurations.

| Item | Value |
|---|---|
| Domain and grid | 101 m × 101 m, 101 × 101 cells (Δx = Δy = 1 m), walls on all four sides |
| Initial terrain | Gaussian hill $`z_0 = A\exp(-r^2/2\sigma^2)`$, A = 1 m, σ = 10 m, centred on cell (51, 51) (x = y = 50.5 m). `f_user_routine = "gaussian_hill"` (src/user_geoinfo.f90) |
| Water | none (`h0 = 0`, no rain) |
| Creep | diffusivity D = `creep_d` = 1 m²/s; the default 9-point curvature (`creep_diagratio = 1/3`) |
| Update | every step (`dt_geomorph = 0`). Δt = 0.1 s; terrain time step $`\Delta t_s`$ = morfac × Δt = 0.1 s, 0.2 s |
| Stability | $`\Delta t_s \le 0.3\,\Delta x^2/D`$ = 0.3 s (checked at start-up; the log line `creep stability dt limit = 3.000E-01 s`) |
| Duration | geomorphic time τ = morfac × t = 50 s (50 s with morfac = 1, 25 s with morfac = 2) |
| Measurement | 4 probes (P1 at the centre; P2, P3 at r = 10, 20 m in x; P4 at r = 20 m in y); z written to CSV every 1 s (in steps of 1e-5 m) |
| Saved state | param.txt and param_hstar_*.txt write the final z and $`s_d`$ to save*/state.dat (double precision) |

| Configuration | Content | Criteria |
|---|---|---|
| `param.txt` | linear creep, morfac = 1, 50 s; saves the final state in save/ | 1 |
| `param_morfac2.txt` | linear creep, morfac = 2, 25 s | 1 |
| `param_hstar_thick.txt` | depth-dependent, thick soil: $`s_{d0}`$ = 10 m, $`H_c`$ = 0.05 m (initial availability 1) | 1, 2, 3 |
| `param_hstar_thin.txt` | depth-dependent, thin soil: $`s_{d0}`$ = 0.02 m, $`H_c`$ = 0.1 m (0.18) | 2, 4 |
| `param_hstar_lim.txt` | depth-dependent, supply limiter: $`s_{d0}`$ = $`H_c`$ = 0.002 m (0.63); on the mid-slope one update asks for more than the soil holds | 2, 4 |
| `param_hstar_bare.txt` | depth-dependent, bare rock: zero-soil map `sdzero.txt`, $`H_c`$ = 0.1 m (0) | 2, 5 |

A, σ, D and the centre cell are kept in step in `param*.txt`, `gaussian_hill` in `src/user_geoinfo.f90`,
`Check_analytic.py` and `Check_hstar.py`. Change them together.

## Theory

**Linear diffusion and the analytical solution.** Hillslope soil creep is modelled as linear diffusion with a flux
proportional to the slope[^culling60]. Written in the geomorphic time τ (morfac times the hydraulic time t), a Gaussian
hill on an infinite plane spreads as a Gaussian whose variance grows by 2Dτ[^carslaw59].

```math
\frac{\partial z}{\partial \tau} = D\,\nabla^2 z,
\qquad
z_a(r,\tau) = \frac{A\,\sigma^2}{s^2}\exp\!\left(-\frac{r^2}{2 s^2}\right),
\qquad
s^2 = \sigma^2 + 2D\tau
```

At τ = 50 s, $`s^2`$ = 200 m²: the hill drops from 1 m to 0.5 m and widens by a factor $`\sqrt 2`$.
morfac only sets the terrain time step to $`\Delta t_s = M\,\Delta t`$, so for linear diffusion morfac = 2 × 25 s and
morfac = 1 × 50 s solve the same equation over the same τ; they differ only by the time-discretisation error.

**Error estimate from the modified equation.** With $`d = 1/3`$ the leading discretisation error of the 9-point Laplacian
is the isotropic $`(\Delta x^2/12)\nabla^4 z`$[^patra06]. The time error of the explicit (forward Euler) scheme is
$`-(\Delta t_s/2)\,D^2\nabla^4 z`$ (the modified-equation method[^warming74]: the truncation error
$`(\Delta t_s/2)\,\partial^2 z/\partial\tau^2`$ is replaced by $`D^2\nabla^4 z`$ using the equation itself). Together, the
equation the computation actually solves has a fourth-order term.

```math
\frac{\partial z}{\partial \tau} = D\,\nabla^2 z + C\,\nabla^4 z,
\qquad
C = D\left(\frac{\Delta x^2}{12} - \frac{D\,\Delta t_s}{2}\right)
```

Since $`\nabla^4 z_a`$ also satisfies the diffusion equation, the leading part of the error $`\delta = z - z_a`$ is
$`C\tau\nabla^4 z_a`$. For a two-dimensional Gaussian it takes the form below; at the hill centre it peaks at
τ = σ²/4D = 25 s with $`(16/27)\,C A/(D\sigma^2)`$.

```math
\delta(r,\tau) \simeq C\,\tau\,\nabla^4 z_a
= \frac{C\,\tau\,z_a}{s^4}\left(\frac{r^4}{s^4} - \frac{8 r^2}{s^2} + 8\right),
\qquad
\delta(0,\tau) \simeq \frac{8\,C A\,\sigma^2\,\tau}{s^6}
```

With morfac = 1 (Δt_s = 0.1 s), C = +0.0333 m⁴/s (too little diffusion; the hill centre stays high) and the estimated
peak error at the centre is +1.975e-4 m. With morfac = 2 (0.2 s), C = −0.0167 m⁴/s (too much diffusion) and the estimate
is −0.988e-4 m. The morfac = 2 error is smaller because the space and time errors cancel more; a larger morfac does not
in general improve accuracy.
This estimate is ENCflow's own (derived from the two leading terms above).

**Wall images.** The walls on all four sides carry no flux, so the computation approaches the solution with mirror-image
hills added. On the centre row, the two hills mirrored beyond x = 0 and x = 101 m matter; at the wall cell
(x = 0.5 m, r = 50 m) they add 7.50e-4 m at τ = 50 s.
At the probes (r ≤ 20 m) they add less than 1e-7 m and do not affect the criteria.

**Depth-dependent creep.** With `creep_hstar` = $`H_c`$ > 0, transport proportional to both soil thickness and
slope[^johnstone15] is written in the same form as Landlab's DepthDependentDiffuser.

```math
\mathbf{q} = -D\left(1 - e^{-H/H_c}\right)\nabla z,
\qquad
\frac{\partial z}{\partial \tau} = \frac{\partial s_d}{\partial \tau} = -\nabla\cdot\mathbf{q}
```

$`H`$ is the soil thickness $`s_d`$ of the supplying (higher) cell of each edge. Evaluating $`H`$ on the supply side and
passing the flux, converted to solid volume, through the supply limiter shared with bed load (one update never takes more
than the cell's soil) are ENCflow's discretisation choices. Several properties follow. z and $`s_d`$ move by the same
amount, so the bedrock surface $`z - s_d`$ does not change. The fluxes are antisymmetric and the domain is walled, so the
total soil is conserved. The supply limiter keeps $`s_d \ge 0`$. For thick soil ($`s_{d0}/H_c`$ = 200),
$`e^{-200}`$ is zero in double precision, so the equation is the same as linear diffusion. Nothing moves from bare rock
($`s_d = 0`$). Thin soil has no analytical solution; the test checks that the soil is stripped from the top, collects at
the foot, and that the top stops lowering once the initial soil is gone.

| Symbol | Meaning | Unit |
|---|---|---|
| $`z`$, $`z_0`$ | ground elevation, initial ground elevation | m |
| $`z_a`$ | analytical solution | m |
| $`\tau`$, $`t`$ | geomorphic time (= M t), hydraulic time | s |
| $`M`$ | acceleration factor morfac | — |
| $`D`$ | diffusivity `creep_d` (1) | m²/s |
| $`A`$, $`\sigma`$ | hill height (1), width (10) | m |
| $`r`$ | distance from the hill centre (centre of cell (51, 51)) | m |
| $`\Delta x`$, $`\Delta t_s`$ | grid spacing (1), terrain time step (0.1, 0.2) | m, s |
| $`C`$ | coefficient of the fourth-order term of the modified equation | m⁴/s |
| $`\delta`$ | error $`z - z_a`$ | m |
| $`s_d`$, $`s_{d0}`$ | soil thickness, initial soil thickness | m |
| $`H`$, $`H_c`$ | $`s_d`$ of the supplying cell of an edge, decay depth `creep_hstar` | m |

## Pass criteria

`Run.sh` runs the six configurations and prints `=== creep verification PASS ===` when all of `Check_analytic.py`
(criterion 1) and `Check_hstar.py` (criteria 2–5) pass. The check scripts rebuild $`z_0`$ as $`z_a(r, 0)`$.

**1. The probe elevations follow the analytical solution** (param.txt, param_morfac2.txt, param_hstar_thick.txt). At
every time $`t_k`$ in the CSV of probe p (every 1 s from 0 to tt; the CSV's t(min) × 60). The tolerance is 0.5 % of the
hill height.

```math
\max_k \left| z_p(t_k) - z_a(r_p,\ M t_k) \right| < 5\times10^{-3}\ \mathrm{m}
```

$`M`$ is the configuration's morfac (1, 2, 1); $`r_p`$ is the distance from the centre of the probe cell to the centre of
cell (51, 51). This criterion also detects errors in the diagonal partition: a wrong normalisation of the 9-point weights
shifts the effective diffusivity away from D and the error grows at once (developer.md §19, §96).

**2. Only the soil moves** (the four depth-dependent configurations). Over all cells of z and $`s_d`$ in
save_hstar_<configuration>/state.dat: the bedrock surface is unchanged, the relative change of the total soil is small,
and the soil thickness is non-negative. For bare rock ($`s_{d0}`$ = 0) the second becomes $`\lvert\sum s_d\,\Delta x^2\rvert < 10^{-12}`$.

```math
\max_{i,j}\left|(z - s_d) - (z_0 - s_{d0})\right| < 10^{-12}\ \mathrm{m},
\qquad
\frac{\left|\sum s_d - s_{d0} N_x N_y\right|}{s_{d0} N_x N_y} < 10^{-12},
\qquad
\min_{i,j} s_d \ge 0
```

**3. Thick soil reproduces linear diffusion** (thick). $`z_{\mathrm{lin}}`$ is z in save/state.dat of param.txt.

```math
\max_{i,j}\left|z - z_{\mathrm{lin}}\right| < 10^{-12}\ \mathrm{m}
```

**4. Thin soil is stripped from the top and collects at the foot** (thin, lim). (51, 51) is the hilltop cell.

```math
s_d(51,51) < 0.1\,s_{d0},
\qquad
\max_{i,j} s_d > s_{d0},
\qquad
z(51,51) \ge z_0(51,51) - s_{d0}
```

**5. Bare rock does not move** (bare).

```math
\max_{i,j}\left|z - z_0\right| < 10^{-12}\ \mathrm{m},
\qquad
\max_{i,j}\left|s_d\right| = 0
```

## Results

![Results: probe elevations, centre error, error along the centre row, judged values](figs/profile.webp)

**Figure 2** Linear diffusion. (a) Probe elevations and the analytical solution (lines). ○ is morfac = 1 (odd seconds
only), × is morfac = 2 (plotted against the geomorphic time, twice the hydraulic time). (b) Error at the hill centre (P1)
and the modified-equation estimate (dashed). The probe z is written in steps of 1e-5 m, so the computed line is jagged at
that step. (c) Error along the centre row at τ = 50 s (save/state.dat; not judged).
(d) Judged values (largest absolute error per probe; log scale). The grey area is the tolerance; the open circle is the
largest error over all cells (not judged).

![Results: soil thickness and judged values of depth-dependent creep](figs/result_hstar.webp)

**Figure 3** Depth-dependent creep at τ = 50 s. (a) Soil thickness along the centre row divided by the initial thickness.
The grey band is the hilltop part of criterion 4. (b) Judged values (log scale). Zero values are drawn on the bottom line.

| Configuration | P1 r = 0 | P2 r = 10 m | P3 r = 20 m | P4 r = 20 m (y) | Verdict |
|---|---:|---:|---:|---:|---|
| morfac = 1 (param.txt) | 2.000e-4 m | 7.288e-5 m | 4.394e-5 m | 4.394e-5 m | pass |
| morfac = 2 | 1.009e-4 m | 3.646e-5 m | 2.450e-5 m | 2.450e-5 m | pass |
| depth-dependent, thick soil | 2.000e-4 m | 7.288e-5 m | 4.394e-5 m | 4.394e-5 m | pass |

| Configuration | Criterion 2: bedrock, total, minimum | Configuration-specific values | Verdict |
|---|---|---|---|
| thick soil | 4.09e-14 m, 0, 9.500 m | largest difference from linear diffusion 5.55e-17 m | pass |
| thin soil | 2.11e-15 m, 0, 9.743e-7 m | top $`s_d`$ = 9.743e-7 m, largest 0.0361 m, top lowering 0.0200 m | pass |
| supply limiter | 3.33e-16 m, 0, 0 | top $`s_d`$ = 0, largest 0.0043 m, top lowering 0.0020 m | pass |
| bare rock | 0, 0, 0 | largest $`z - z_0`$ 0, largest $`s_d`$ 0 | pass |

- The error agrees with the modified-equation estimate. The peak error at the hill centre is +2.000e-4 m with morfac = 1
  (at τ = 30 s; the estimate is +1.975e-4 m at τ = 25 s) and −1.009e-4 m with morfac = 2 (estimate −0.988e-4 m). The
  error along the centre row at the end agrees with the estimate (modified equation plus wall images) within 2.0e-6 m at
  every cell of the row (Figure 2 (c)).
- The r = 20 m probes in x and y (P3, P4) give the same values to the printed digits (isotropy).
- The largest error over all cells is not at a probe but at the wall cells (both ends of the row and column through the
  centre, r = 50 m): 7.54e-4 m. Almost all of it is the contribution of the mirror-image hills (7.50e-4 m); the
  modified-equation estimate of the discretisation error there is 2.6e-6 m. The criteria look at the probes only.
- The sediment volume is conserved to rounding by the antisymmetric flux sums (at the end $`\sum (z - z_0)\,\Delta x^2`$ =
  −6.0e-14 m³, including the rounding of rebuilding the initial terrain in Python; not judged).
- With depth-dependent thick soil, z agrees with linear diffusion to 5.55e-17 m and the soil at the top goes from 10 m to
  9.500 m (the same 0.50 m lowering as linear diffusion).
- With thin soil, the soil at the top is stripped to 9.743e-7 m ($`s_d < 0.1\,s_{d0}`$ out to r ≈ 19 m) and collects up to
  0.0361 m ($`1.8\,s_{d0}`$) at r ≈ 26 m. The top lowers by 0.0200 m and stops where the bedrock is exposed.
- In the supply-limiter configuration the run ends with the warning
  `fluvial supply limiter (soil depth) fired in 236043 cell-updates`.
  All soil is carried away out to r ≈ 24 m ($`s_d < 0.1\,s_{d0}`$ out to r ≈ 32 m), it collects up to 0.0043 m
  ($`2.1\,s_{d0}`$) at r ≈ 38 m, and even at the walls on the centre row it is $`1.4\,s_{d0}`$. Criterion 2 holds with the limiter active.
- Small margin: in the supply-limiter configuration the soil at the top becomes exactly 0, so the top lowering equals
  $`s_{d0}`$ up to rounding ($`z - (z_0 - s_{d0})`$ = 1.1e-16 m). The third inequality of criterion 4 has zero tolerance, so
  its margin is only the size of a rounding error.
- With the 5-point curvature of four neighbours (`creep_diagratio = 0`; a computation not in Run.sh), the leading term at
  the hill centre is 6/8 of $`\nabla^4`$ and the same estimate gives centre errors of +7.4e-5 m (morfac = 1) and
  −2.2e-4 m (morfac = 2). This agrees with the 5-point values recorded in developer.md §19
  (7.8e-5 m, 2.3e-4 m); with 5 points, morfac = 2 has the larger error.
- Computations not in Run.sh (records in developer.md §19 and §89.8; for the 5-point curvature): for depth-dependent creep,
  the probe error with thick soil is 7.76e-5 m, thin soil gives top $`s_d`$ = 9.6e-7 m and a largest 3.66 cm, and the supply
  limiter fires in 226300 cell-updates.

## Limitations

- Only linear diffusion with a constant D proportional to slope, and its depth-dependent form, are checked. D is uniform in
  space; creep under water and coupling with flow are not in this case (with bed load: [test/fluvial](../../fluvial/en/README.md)).
- The criteria look at four probes only. Errors over all cells (such as 7.54e-4 m at the walls) are not judged. The probe z
  is written in steps of 1e-5 m, so the probes cannot resolve differences below 5e-6 m.
- The analytical solution is for an infinite plane. The walls are 5σ from the hill centre; their effect at the probes is
  negligible, but at the walls it reaches 7.5e-4 m by τ = 50 s.
- The hill is well resolved (σ = 10Δx). Direction bias at wavelengths near the grid spacing (5-point versus 9-point) is
  checked in [test/stencil9](../../stencil9/en/README.md).
- morfac equivalence is checked for linear diffusion only. For processes coupled with flow, morfac changes only the speed
  of the terrain and this equivalence does not hold (it is the premise of reading one run as morfac repeats of the same event).
- The stability limit (0.3 s) is a start-up check; no run uses an unstable time step.
- Thin soil under depth-dependent creep has no analytical solution; stripping and accumulation are judged qualitatively.
  A steady hillslope with soil production (weathering) is checked in [test/hillsoil](../../hillsoil/en/README.md).

## How to run

```
make
./Run.sh            # serial (six configurations, about 1 minute or less)
./Run_MPI.sh 2      # MPI (N ranks, default 2; after Run.sh)
python3 Fig.py      # draws Figures 1–3 in figs/ (English: python3 Fig.py en, into en/figs/)
```

Nothing is compared with a reference. `Check_analytic.py` and `Check_hstar.py` decide pass or fail from the analytical
solution and conservation laws. `Run_MPI.sh` runs param.txt and the four depth-dependent configurations on N ranks,
applies the same checks, and compares byte by byte with the serial copies left by `Run.sh` (the probe CSVs with
result_serial/ and state.dat with save_hstar_*_serial).
The byte comparisons of thin soil and the supply limiter guard the halo exchange of $`s_d`$ at the band boundaries (developer.md §89.8).

| File | Content |
|---|---|
| `param.txt`, `param_morfac2.txt` | linear creep (morfac = 1, 2) |
| `param_hstar_*.txt`, `sdzero.txt` | the four depth-dependent configurations and the zero-soil map for bare rock |
| `Run.sh`, `Run_MPI.sh` | runs and checks; `Run.sh` copies result to result_serial and save_hstar_* to save_hstar_*_serial |
| `Check_analytic.py` | criterion 1 (probe CSVs against the analytical solution) |
| `Check_hstar.py` | criteria 2–5 (z and $`s_d`$ in save*/state.dat) |
| `Fig.py` | Figures 1–3 |
| `result*/probes/probe000N.csv` | probe time series (every 1 s) |
| `save/`, `save_hstar_*/` | final state state.dat (read by the checks and the figures) |

## Related documents

- "Hillslope creep (f_creep)" in [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — `f_creep`, `creep_d`,
  `creep_hstar`, `creep_diagratio`, `morfac`, `dt_geomorph`
- [Sediment transport supplement](../../../docs/en/users_guide/sediment.md) §2 — the creep equation, the 9-point curvature, depth-dependent creep
- [Choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) — the modified equation of the 9-point Laplacian
- developer.md §19 (implementation of the landform module: morfac and creep), §89.8 (depth-dependent creep), §96 (9-point creep curvature)
- [test/stencil9](../../stencil9/en/README.md), [test/hillsoil](../../hillsoil/en/README.md), [test/fluvial](../../fluvial/en/README.md)

## References

[^roelvink06]: Roelvink, J. A. (2006): Coastal morphodynamic evolution techniques. *Coastal Eng.*, 53, 277–287. (MORFAC)
[^culling60]: Culling, W. E. H. (1960): Analytical theory of erosion. *J. Geol.*, 68, 336–344. (linear diffusion of hillslopes)
[^carslaw59]: Carslaw, H. S. and Jaeger, J. C. (1959): *Conduction of Heat in Solids*, 2nd ed. Oxford University Press. (the fundamental solution of the one-dimensional diffusion equation; a Gaussian initial distribution spreads as a Gaussian whose variance grows by 2νt)
[^patra06]: Patra, M. and Karttunen, M. (2006): Stencils with isotropic discretization error for differential operators. *Numer. Methods Partial Differ. Equ.*, 22(4), 936–953. doi:10.1002/num.20129 (stencils whose lowest-order discretisation error is isotropic; checked against the bibliographic record and abstract. That the ENC partition rule gives d = 1/3 follows from the modified equation in developer.md §96)
[^warming74]: Warming, R. F. and Hyett, B. J. (1974): The modified equation approach to the stability and accuracy analysis of finite-difference methods. *J. Comput. Phys.*, 14(2), 159–179. doi:10.1016/0021-9991(74)90011-4 (the modified-equation method)
[^johnstone15]: Johnstone, S. A. and Hilley, G. E. (2015): Lithologic control on the form of soil-mantled hillslopes. *Geology*, 43(1), 83–86. doi:10.1130/G36052.1 (checked against the abstract: when transport scales with both slope and soil depth, rock type shows up in the form of soil-mantled hillslopes. The form of the equation and the doi follow the description of Landlab's DepthDependentDiffuser)
