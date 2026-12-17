# test/freshlens — Steady freshwater lenses of islands against the Dupuit–Ghyben–Herzberg exact solution

> English mirror of test/freshlens/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check compares the steady **freshwater lens** beneath an island, fresh water from rainfall recharge floating on
seawater, with the exact solution based on the Dupuit approximation and the Ghyben–Herzberg relation (the discharge
potential of Strack). With the subsurface salt zone (`f_salt_gw = 1`) and the sea boundary of the fresh/salt two-layer
model ([fresh/salt two-layer model](../../../docs/en/users_guide/salt.md), [model notes](../../../docs/en/users_guide/salt_models.md)
§1, §5), it runs a circular and an elliptical island with uniform recharge to the steady state. There is no reference;
pass or fail is decided by the checks of `Check_freshlens.py` and by a byte comparison of a restart round trip.

All criteria pass. On the circular island, where the interface stays above the aquifer base, the slope of the discharge
potential is 2.75 % smaller than the exact one (tolerance 4 %), and 5.76 % smaller on a grid twice as coarse (error
ratio 2.10, first-order convergence). On the elliptical island, where fresh water reaches the base in the middle, the
slope differs by +0.37 %, and the cells with fresh water down to the base are 4.0 % more than in the exact extent
(tolerance 5 %). The rise of the central water table, which is not judged, is 1.1 % (circle) and 2.6 % (ellipse) above
the exact solution, and the difference grows towards the coast.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plans of the circular and elliptical islands, section at the start, sketch of the steady lens](figs/setup.webp)

**Figure 1** Setup. (a)(b) Plans of the islands. Outside the islands is a sea mask, and only the sea 1 cell wide next to
land (8-neighbour) is computed. The land cells next to the sea (grey) are left out of the fit, and the remaining cells
(yellow) are used in the fit of criteria 1–3. The dashed line in (b) is the edge of fresh water down to the base (exact).
Case 1b represents the same circle as (a) with Δx = 0.2 m (15 × 15, 97 land cells). (c) East-west section of case 1 at
the start. The aquifer is salt water up to sea level, and the fresh water that the recharge brings into the ground pushes
the salt water down into the steady lens (the dashed line is the exact interface). (d) Sketch of the steady lens and the
discharge potential Φ (vertically exaggerated).

| Item | Value |
|---|---|
| Grid | ENC grid. Outside the islands is a sea mask (`fn_sw`); the domain is the land and the sea 1 cell wide next to land by 8-neighbour (`f_masktype = 2`) |
| Aquifer | surface 1.05 m, base 0 m (soil depth 1.05 m), effective porosity 0.4, K = 1.7×10⁻⁴ m/s (612 mm/h), nonlinear Boussinesq lateral flow (`f_gwlateral = 1`) |
| Salt | ρf = 1000 kg/m³, ρs = 1030 kg/m³ (γ = 0.03). At the start the whole aquifer is salt water up to sea level (`salt_hgs0 = 0.34`). `f_salt_gw = 1`, `f_salt_surf = 0` |
| Sea | sea level H = 0.85 m (fixed tide level) |
| Recharge | uniform, constant rain, put into the ground within the same step by Green-Ampt with a very large infiltration capacity (1 m/s) |
| Output | maps of Hg and Hgs (bil, float32) and the salt ledger `salt.csv` |
| Source of values | the aquifer, recharge and medium are those of the laboratory experiment of Ishida et al.[^ishida16] (an artificial aquifer of Toyoura sand; the example [freshlens_lab](../../../examples/freshlens_lab/en/README.md)). The recharge of case 1 is 1/10 of the experiment's rainfall, which the paper found necessary for a steady freshwater lens; case 2 uses the experiment's rainfall |

| Case | Settings | Island | Δx, grid | Recharge R | Lens | dt, duration | Criteria |
|---|---|---|---|---|---|---|---|
| 1 | `param_circle.txt` | circle, radius a = 1.1 m | 0.1 m, 27 × 27 (377 land cells) | 6.8 mm/h | the interface stays above the base | 3 s, 600 hours | 1, 2, 3, 4, 6 |
| 1b | `param_circle2.txt` | same as case 1 | 0.2 m, 15 × 15 (97 land cells) | 6.8 mm/h | same | 12 s, 600 hours | 2, 3, 6 |
| 2 | `param_ellipse.txt` | ellipse, semi-axes A = 2.2 m (east-west), B = 1.1 m (north-south) | 0.1 m, 49 × 27 (755 land cells) | 68 mm/h | fresh water reaches the base in the middle; salt water only in a wedge along the coast | 3 s, 60 hours | 1, 2, 3, 5 |
| 3 | `param_rt_full.txt`, `param_rt1.txt`, `param_rt2.txt` | same as case 2 | same as case 2 | 68 mm/h | — | 3 s, 12 hours (saved and resumed at 6 hours) | 7 |

Case 3 compares a continuous run with a run that saves its state at 6 hours and resumes on the same time axis with
`salt_hgs0` still in the parameter file (the restart does not place the initial salt water and uses the saved state;
developer.md §149.1).

## Theory

**Dupuit approximation and the Ghyben–Herzberg relation.** Neglecting vertical flow (the Dupuit approximation) and
keeping only the thicknesses of fresh and salt water, the fresh-water flux is $`q_f = -K\,b_f\,\nabla\eta`$. When the salt
water is at rest, the interface lies at a depth of $`1/\gamma`$ times the fresh-water head above sea level (the
Ghyben–Herzberg relation[^bear79]).

```math
\zeta = H - \frac{\eta - H}{\gamma},
\qquad
\gamma = \frac{\rho_s - \rho_f}{\rho_f}
```

**Discharge potential.** Strack[^strack76] joined the range where the interface is above the base (fresh-water thickness
$`b_f = (1+\gamma)(\eta - H)/\gamma`$) and the range where fresh water reaches the base ($`b_f = \eta - b`$) with one potential
$`\Phi`$, and wrote the fresh-water flux as $`q_f = -K\,\nabla\Phi`$.

```math
\Phi = \frac{(1+\gamma)(\eta - H)^2}{2\gamma}\quad(\zeta > b),
\qquad
\Phi = \frac{(\eta - b)^2 - (1+\gamma)(H - b)^2}{2}\quad(\zeta = b)
```

The two expressions agree where the interface reaches the base (the toe of the wedge), at $`\Phi_t = (1+\gamma)\gamma(H - b)^2/2`$.

**Exact solution for an elliptical island.** In the steady state with the salt water at rest, the continuity equation of
fresh water becomes a Poisson equation, with $`\Phi = 0`$ at the coast. For an elliptical island with semi-axes $`A`$ and
$`B`$ the solution is

```math
K\,\nabla^2\Phi = -R
\quad\Longrightarrow\quad
\Phi = C\,(1 - \rho^2),
\qquad
\rho^2 = \frac{x^2}{A^2} + \frac{y^2}{B^2},
\qquad
C = \frac{R}{2K\,(1/A^2 + 1/B^2)}
```

The same expression holds including the range where the interface reaches the base; only the definition of $`\Phi`$
switches. A circular island ($`A = B = a`$) gives the solution of Fetter[^fetter72], and a strip island ($`A \to \infty`$)
gives the equations of Inouchi et al.[^inouchi00] (§5.2 of Ishida et al.[^ishida16]). Fresh water reaches the base where
$`\Phi > \Phi_t`$, that is, inside the ellipse $`\rho^2 < 1 - \Phi_t/C`$. In case 1, $`C`$ = 3.36×10⁻³ m² is smaller than
$`\Phi_t`$ = 1.12×10⁻² m², so the interface is above the base everywhere (at the centre η − H = 0.0140 m, ζ = 0.384 m). In
case 2, $`C`$ = 5.38×10⁻² m² and fresh water reaches the base where $`\rho^2 < 0.792`$ (at the centre η − H = 0.0729 m).

**Why the slope is judged.** Fitting the $`\Phi`$ obtained from the computed $`\eta`$ and $`\zeta`$ with the line
$`\Phi = c_0 - c_1\rho^2`$, the slope $`c_1`$ expresses that the lateral fresh-water flux balances the recharge, and
$`c_1 = C`$ in the exact solution. The intercept shifts by the order of $`\Delta x`$ depending on where along the staircase
coastline the coast is taken, so it is judged by a range as the effective coast $`\rho_{\mathrm{eff}} = \sqrt{c_0/c_1}`$
(developer.md §149.3).

**Discretisation error.** The salt thickness passing an interior edge, when the total and the salt water flow in the
same direction, is set by the composition of the upstream (landward) cell ([model notes](../../../docs/en/users_guide/salt_models.md)
§2; a rule specific to ENCflow that keeps the salt volume at intrusion fronts and seepage faces, developer.md §47.7). In a
lens whose interface is above the base, the fresh-water conducting thickness becomes nearly the upstream fresh-water
thickness, and the slope of Φ acquires an error proportional to $`\Delta x`$ (−2.5 % for island width / Δx = 22 in a
one-dimensional discrete estimate; developer.md §149.2). Where fresh water reaches the base the cells hold only fresh
water and do not have this error. The conducting thickness of fresh water flowing out to the sea at the sea boundary is
the mean of the landward fresh-water thickness and 0 on the sea side ([model notes](../../../docs/en/users_guide/salt_models.md) §5).

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$, $`\zeta`$ | water table and interface (top of the salt water) | m |
| $`H`$, $`b`$ | sea level (0.85) and aquifer base (0) | m |
| $`\rho_f`$, $`\rho_s`$ | densities of fresh water and seawater (1000, 1030) | kg/m³ |
| $`\gamma`$ | relative density difference $`(\rho_s - \rho_f)/\rho_f`$ (0.03) | — |
| $`b_f`$ | fresh-water thickness | m |
| $`K`$ | hydraulic conductivity (1.7×10⁻⁴) | m/s |
| $`R`$ | recharge | m/s |
| $`S_y`$ | effective porosity (0.4) | — |
| $`\Phi`$, $`\Phi_t`$ | discharge potential, and its value at the toe of the wedge | m² |
| $`A`$, $`B`$, $`a`$ | semi-axes of the ellipse (east-west, north-south) and radius of the circle | m |
| $`\rho^2`$, $`C`$ | elliptical coordinate, and the central $`\Phi`$ of the exact solution | —, m² |
| $`c_0`$, $`c_1`$ | intercept and slope of the fit | m² |
| $`\rho_{\mathrm{eff}}`$ | effective coast from the fit | — |

## Pass criteria

`Check_freshlens.py` obtains $`\eta = b + h_g/S_y`$ and $`\zeta = b + h_{gs}/S_y`$ from Hg and Hgs of the last output (600 hours
for cases 1 and 1b, 60 hours for case 2) and computes $`\Phi`$ in each cell (with the expression for fresh water down to the
base in cells whose interface is within 2 mm of the base; 2 mm is twice the dry threshold of salt water, 1 mm). Land cells
next to the sea (any of the 8 neighbours is sea) are affected directly by the discretisation of the coast and are left
out; with the remaining $`n`$ cells, $`\Phi = c_0 - c_1\rho^2`$ is fitted by least squares.

**1. Slope** (cases 1 and 2). The lateral fresh-water flux balances the recharge. $`\delta_1`$ is 0.04 for case 1 and 0.02
for case 2.

```math
\left|\frac{c_1}{C} - 1\right| \le \delta_1
```

The 0.04 of case 1 is about 1.5 times the estimate in "Discretisation error" under Theory (2.5 % for island width /
Δx = 22). The interior of case 2, where fresh water reaches the base, does not have this error, so its tolerance is 0.02.

**2. Residual** (cases 1, 1b and 2). Independence of direction (isotropy of the 8-neighbour stencil).

```math
\frac{1}{C}\sqrt{\frac{1}{n}\sum_{k=1}^{n}\left(\Phi_k - c_0 + c_1\rho_k^2\right)^2} \le 0.01
```

**3. Position of the coast** (cases 1, 1b and 2). The effective coast lies between the centre of the outermost land cell
($`\rho_{\mathrm{land}}`$: the largest $`\rho`$ of the land cells) and one cell beyond the centre of the nearest sea cell
($`\rho_{\mathrm{sea}}`$: the smallest $`\rho`$ of the sea cells).

```math
\rho_{\mathrm{land}} \le \rho_{\mathrm{eff}} = \sqrt{c_0/c_1} \le \rho_{\mathrm{sea}} + \frac{\Delta x}{B}
```

**4. Ghyben–Herzberg** (case 1). In the fitted cells whose interface is above the base, the salt water is at rest.

```math
\max\left|\zeta - \left(H - \frac{\eta - H}{\gamma}\right)\right| \le 0.005\ \mathrm{m}
```

**5. Extent of fresh water down to the base** (case 2). The number $`N`$ of land cells whose interface is within 2 mm of the
base agrees with the number $`N_{\mathrm{ex}}`$ of land cells whose centre lies inside the exact ellipse
$`\rho^2 < 1 - \Phi_t/C`$.

```math
\left|\frac{N}{N_{\mathrm{ex}}} - 1\right| \le 0.05
```

**6. Order of convergence** (cases 1 and 1b). The slope error is proportional to Δx with first-order convergence (the
ratio is close to 2).

```math
1.4 \le \frac{c_1/C - 1\ (\Delta x = 0.2\ \mathrm{m})}{c_1/C - 1\ (\Delta x = 0.1\ \mathrm{m})} \le 3
```

**7. Restart round trip** (case 3). `Run.sh` confirms that the maps of Hg, Hgs and H after 12 hours and the last line of
Log.txt are byte-identical to the continuous run, and that the screen of the restart reports that `salt_hgs0` is not used.

The differences of the central water table and interface from the exact solution, and the deviation of the wedge along
the coast in case 2 from Ghyben–Herzberg, are shown as values but not used for pass or fail (the central values depend on
both the slope and the position of the coast, and include the discretisation of the coast). `Run_MPI.sh N` confirms the
same checks and the restart round trip (maps) with N ranks, and reruns cases 2 and 3 with the same binary at np = 1 to
confirm that the maps of Hg, Hgs and H and Log.txt (except the 6th column, Runge) are byte-identical (cases 1 and 1b take
long and are not compared with np = 1).

## Results

![Results: fit of the discharge potential and east-west sections](figs/freshlens.webp)

**Figure 2** (a) Discharge potential Φ of each cell (divided by the exact central value C) against ρ². The black line is
the exact solution (common to both islands). (b) Difference of the fitted cells from the exact solution, and the fitted
lines (dashed). The difference of the slope of a line is the quantity of criterion 1, and the scatter around the line is
the quantity of criterion 2. (c)(d) East-west sections. The cell colours are the computed salt water (dark blue) and fresh
water (light blue); the black lines are the exact water table η and interface ζ.

![Results: water table, extent of fresh water down to the base, order of convergence, salt volume](figs/freshlens_detail.webp)

**Figure 3** (a) Rise of the water table η − H along the east-west section relative to the exact solution (not judged).
(b) Cells of case 2 with fresh water down to the base (light blue) and the edge of the exact extent (dashed). The black
dots are cells that reached the base outside the exact extent. (c) Slope error of the circle against grid size. The grey
areas are the tolerance of criterion 1 and the range of criterion 6. (d) Subsurface salt volume relative to the last
output (salt ledger `salt.csv`).

| Case | Criterion | Quantity | Computed | Tolerance | Result |
|---|---|---|---:|---|---|
| 1 | 1 | slope c1/C | 0.9725 (−2.75 %; 293 cells) | ±4 % | pass |
| 1 | 2 | RMS of the residual / C | 3.7×10⁻³ | 0.01 | pass |
| 1 | 3 | effective coast ρ_eff | 1.023 (outermost land 1.000, sea 1.004) | 1.000–1.095 | pass |
| 1 | 4 | deviation from Ghyben–Herzberg | max 2.0 mm (mean −1.8 mm; the interface is slightly deeper) | 5 mm | pass |
| 1b | 2 | RMS of the residual / C | 7.5×10⁻³ | 0.01 | pass |
| 1b | 3 | effective coast ρ_eff | 1.085 (outermost land 0.979, sea 1.029) | 0.979–1.210 | pass |
| 1, 1b | 6 | ratio of the slope errors | −5.76 % / −2.75 % = 2.10 | 1.4–3 | pass |
| 2 | 1 | slope c1/C | 1.0037 (+0.37 %; 627 cells) | ±2 % | pass |
| 2 | 2 | RMS of the residual / C | 7.4×10⁻³ | 0.01 | pass |
| 2 | 3 | effective coast ρ_eff | 1.015 (outermost land 1.000, sea 1.001) | 1.000–1.092 | pass |
| 2 | 5 | cells with fresh water down to the base | 621 (exact extent 597, +4.0 %) | ±5 % | pass |
| 3 | 7 | maps after 12 hours and the last line of the Log | byte-identical to the continuous run | identical | pass |
| 1, 1b, 2 | — | central η − H | +1.1 %, +5.7 %, +2.6 % (case 1: 0.01414 m, exact 0.01399 m) | — | value only |

- **The lens approaches the exact solution at first order**: the slope error of case 1 is proportional to Δx (−5.76 %
  at Δx = 0.2 m, −2.75 % at 0.1 m; Figure 3 (c)). The cause is the rule in "Discretisation error" under Theory: the
  fresh-water transmissivity comes out slightly large and the curvature of the middle of the lens slightly small. On a
  grid with island width / Δx of about 20, allow an error of a few percent in the lens thickness. The slope of case 2,
  where fresh water reaches the base, differs by +0.37 %.
- **The central water table includes the treatment of the coast**: the central η − H is above the exact solution by
  1.1 % in case 1, 2.6 % in case 2 and 5.7 % in case 1b, and the difference grows towards the coast (+8 % in case 1 and
  +9 % in case 2 in the second cell from the coast; Figure 3 (a)). The central Φ is close to the intercept c0 of the fit,
  and c0 is larger than C by 1.8 % (case 1) and 3.5 % (case 2) (because the effective coast ρ_eff lies outside the
  outermost land cells). The central interface of case 1 is 6.8 mm deeper than the exact one (0.377 m against 0.384 m).
- **Extent of fresh water down to the base**: the 621 cells of case 2 that reach the base include all 597 cells of the
  exact extent, and the 24 extra cells all lie just outside its edge (ρ² = 0.80–0.84; the edge is 0.79; Figure 3 (b)).
  Even the cells that reach the base keep salt water of the order of the dry threshold (0.7–1.0 mm).
- **The wedge lies below Ghyben–Herzberg**: in the 14 fitted cells of case 2 whose interface is above the base, the
  interface is on average 1.2 cm (at most 1.4 cm) below the Ghyben–Herzberg position. These cells are near the coast,
  and the salt water there appears not to be at rest because it moves in and out at the sea boundary.
- **Time to reach the steady state**: the subsurface salt volume of case 1 falls from 1.28 m³ to 0.817 m³ in 50 hours,
  then slowly by another 0.036 m³ (4.4 %), and its change over the last 50 hours up to 600 hours is 4×10⁻⁷ of the volume
  (Figure 3 (d)). Case 2 goes from 2.57 m³ to 0.0828 m³ in 60 hours and still loses 5×10⁻⁴ of the volume in the last
  6 hours, so it has not fully settled (the effect on the judged quantities is not examined).
- **Salt water moves in and out at the sea boundary even in the steady state**: in the last 50 hours of case 1, the salt
  water entering from the sea and leaving to the sea are both 0.0187 m³, 1.5 % of the recharge (= fresh-water outflow)
  of 1.28 m³ in the same time. The sea boundary and the lateral flow of the salt zone evaluate the head of a boundary cell
  at different moments, and the net is zero. The long time for the salt volume to settle comes from the slow mode that
  goes with this exchange (developer.md §149.2, §149.6).
- **Restart round trip**: the maps after 12 hours and the last line of the Log are byte-identical to the continuous run,
  and the restart reports on the screen that it does not use `salt_hgs0`.

## Limitations

- **Sharp interface**: a transition zone by mixing is not represented. When comparing with real islands or laboratory
  experiments, the result depends on which part of the salinity distribution (such as the isochlor of about 50 %
  seawater) is taken as the interface (the examples [freshlens_island](../../../examples/freshlens_island/en/README.md)
  and [freshlens_lab](../../../examples/freshlens_lab/en/README.md)).
- **Dupuit approximation**: vertical flow is neglected. The exact solution uses the same approximation, so this check
  does not test the error of the Dupuit approximation itself (such as near the coast, where vertical flow becomes strong).
- **Grid error**: a lens whose interface is above the base comes out thin with a first-order error (slope −2.75 % for
  island width / Δx = 22; [model notes](../../../docs/en/users_guide/salt_models.md) §10,
  [open item 00au](../../../docs/handoff/00au.md)).
- **Shape of the island**: only islands surrounded by sea are judged. In corner cells where a side wall of the domain
  meets the sea, the conductance of the exchange with the sea becomes 5/6; for a strip island 3 columns wide with walls
  on both sides and the interface on the base, the central η − H is 3.6 % above the exact solution, and 1.0 % above it
  with 12 columns (developer.md §149.2, [open item 00au](../../../docs/handoff/00au.md)).
- **Steady state only**: the change in time while the lens forms, tides and changes of the recharge are not judged (the
  tidal response is in [test/gwtide](../../gwtide/en/README.md)). The aquifer is homogeneous and isotropic, and the
  recharge is uniform and constant.
- **Not judged**: the central water table and interface, the position of the wedge in case 2, the slope of case 1b (used
  only for the ratio of criterion 6), and the surface salt layer (`f_salt_surf = 0`).

## How to run

```
make
./Run.sh            # inputs → 6 runs → Check_freshlens.py and the restart comparison (about 8 minutes or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; N ≤ 7 because of the 15-row grid). Cases 2 and 3 are compared byte by byte with np = 1
python3 Fig.py      # Figures 1–3 into figs/ (English version: python3 Fig.py en → en/figs/)
```

`Check_freshlens.py` and the restart comparison in `Run.sh` decide pass or fail (no comparison with a reference). The
nightly CI runs this case serially and with MPI (np = 2) (it is not in the CI on every push).

| File | Contents |
|---|---|
| `make_input.py` | writes the sea masks (sea outside the islands) into `data_freshlens/` (called first by `Run.sh` and `Run_MPI.sh`) |
| `param_circle.txt`, `param_circle2.txt`, `param_ellipse.txt` | cases 1, 1b and 2 |
| `param_rt_full.txt`, `param_rt1.txt`, `param_rt2.txt` | case 3 (continuous, first half with save, second half resumed) |
| `Run.sh`, `Run_MPI.sh` | input generation, 6 runs, checks |
| `Check_freshlens.py` | criteria 1–6 |
| `Fig.py` | Figures 1–3 |
| `result_<case>/`, `save_rt/` | results (maps of Hg and Hgs, `salt.csv`) and the saved state of case 3 |

## Related documents

- [Fresh/salt two-layer model](../../../docs/en/users_guide/salt.md) (settings and accuracy limits), [model notes](../../../docs/en/users_guide/salt_models.md) §1 (basic equations), §2 (the upstream-composition rule), §5 (sea boundary), §10 (accuracy and limits)
- Examples [freshlens_lab](../../../examples/freshlens_lab/en/README.md) (comparison with a laboratory experiment), [freshlens_island](../../../examples/freshlens_island/en/README.md) (comparison with observations of an island and sea-level rise)
- [test/gwtide](../../gwtide/en/README.md) (tidal response of a coastal aquifer), [test/gwsill](../../gwsill/en/README.md) (salt water on the inland side of a cutoff wall)
- developer.md §149 (§149.1 initial salt water on restart, §149.2 fresh-water thickness at the sea boundary and the corner conductance, §149.3 this check, §149.6 head of coastal cells), §47.7 (the upstream rule at interior edges)
- [Open item 00au](../../../docs/handoff/00au.md) (corner conductance, salt water moving in and out at the sea boundary, first-order error at interior edges)

## References

[^bear79]: Bear, J. (1979): *Hydraulics of Groundwater*. McGraw-Hill, New York. (sharp-interface approximation and the Ghyben–Herzberg relation)
[^strack76]: Strack, O. D. L. (1976): A single-potential solution for regional interface problems in coastal aquifers. *Water Resources Research*, 12(6), 1165–1174.
[^fetter72]: Fetter, C. W. (1972): Position of the saline water interface beneath oceanic islands. *Water Resources Research*, 8(5), 1307–1315.
[^inouchi00]: Inouchi, K., Sakamoto, H. and Kakinuma, T. (2000): Steady behavior of coastal and island groundwater in sand model experiments. *Japanese Journal of Limnology*, 61, 1–10 (in Japanese). https://doi.org/10.3739/rikusui.61.1
[^ishida16]: Ishida, S., Arita, T., Cao, Y., Tang, C., Shirahata, K., Tsuchihara, T. and Yoshimoto, S. (2016): Laboratory experiment for reproducing freshwater lens in artificial aquifers. *Technical Report of the National Institute for Rural Engineering*, 218, 89–97 (in Japanese). https://doi.org/10.24514/0002001736
