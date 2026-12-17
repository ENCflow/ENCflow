# test/nhbreak — run-up of a breaking solitary wave on a beach (breaking switch of the non-hydrostatic correction)

> English mirror of test/nhbreak/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A solitary wave of height $`a/H = 0.28`$ runs along a flat channel of depth 1 m onto a slope of 1:19.85. The test compares
the maximum run-up computed with the non-hydrostatic correction and the breaking switch (a switch that treats the breaking
part as a hydrostatic bore) with the breaking run-up law fitted to the experiments of Synolakis[^synolakis87]. A hydrostatic
run, a non-hydrostatic run with the switch off, and a small non-breaking wave ($`a/H = 0.0185`$) are shown alongside.
The pass criterion of `./Run.sh` is a regression of `Log.txt` against the reference; the run-up itself is not judged. The
method is in §6 of the [non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) chapter.

On this grid ($`\Delta x = H/4`$, $`\Delta t = 0.02`$ s) the maximum run-up of the non-hydrostatic run with the breaking switch
is $`0.555H`$ (from the outputs every 2 s; $`0.568H`$ from the maximum depth over all steps), 31 % (34 %) above the law's
$`0.424H`$. With the switch off it is $`0.707H`$, and the hydrostatic run gives $`0.392H`$. The small non-breaking wave reaches
75 % of the non-breaking run-up law. The record of the runs not in Run.sh (end of the Results section) shows that finer
time steps and grid, with friction and a breaking eddy viscosity, bring the run-up to +9 % of the law.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, longitudinal section and the shoreline](figs/setup.webp)

**Figure 1** Setup. (a) Plan (y stretched 10 times). Walls on all four sides; the slope starts at x = 150 m. P1–P3 are the
probes. (b) Longitudinal section (t = 0), with the formulas of the solitary wave's surface and velocity and the height of the
run-up law (dashed). (c) Near the shoreline. The run-up $`R`$ is the ground elevation of the wet front on the centre row
($`h > 1`$ cm) minus $`H`$.

| Item | Value |
|---|---|
| Domain | 260 m × 8 m (1040 × 32 cells, Δx = Δy = 0.25 m = H/4) |
| Topography | flat (z = 0) for x < 150 m, then a slope of 1:19.85 (user routine `beach_slope`). Still shoreline at x = 169.85 m. No friction |
| Boundaries | walls on all four sides |
| Initial state | depth H = 1 m with a solitary wave (a/H = 0.28, crest at x₀ = 50 m; user routine `wave_solitary28`) |
| Non-hydrostatic | 1-layer non-hydrostatic correction (`f_nonhydrostatic = 1`), CG (`nh_solver = 2`, `nh_tol = 1e-6`). Hydrostatic where the depth is below 0.05 m (`nh_hmin`) |
| Breaking switch | surface-slope detector (`f_nh_breaking = 1`, `nh_break_type = 3`). Cells with a slope above 0.2 and the 8 cells around them are hydrostatic |
| Edge depth | upwind depth (`f_hcap_upwind = 2`) |
| Wetting and drying | `f_exflux_reduction = 1` (protection of the wet/dry front), `f_dry_head_cap = 1` (caps only edges whose receiving cell is dry; set explicitly to 1 instead of the default 4) |
| Time step | Δt = 0.02 s (Courant number 0.26–0.35, Cn_max in `Log.txt`), adaptive Runge–Kutta |
| Duration | 60 s (the crest reaches the toe of the slope at about 28 s; the run-up peaks at 42 s) |
| Probes | x = 140, 160 and 170 m on the centre row (P1–P3, every 0.02 s) |
| Output | `Log.txt` every 1 s, depth maps every 2 s, the maximum depth over all steps (`H9999.txt`) |

There are four configurations. `./Run.sh` runs only `param.txt`; the other three are comparison runs (not judged).

| Configuration | Difference | Pass criterion |
|---|---|---|
| `param.txt` | non-hydrostatic with the breaking switch | `Log.txt` against the reference |
| `param_h.txt` | hydrostatic (`f_nonhydrostatic = 0`) | none (figure and table) |
| `python3 Diag.py --run base_ns` | non-hydrostatic, switch off (`f_nh_breaking = 0`; made from `param.txt`) | none (figure and table) |
| `param_nb.txt` | non-hydrostatic, switch off, a small non-breaking wave (a/H = 0.0185, `wave_solitary0185`), 70 s | none (figure and table) |

The edge depth is the upwind depth itself because an edge depth based on the average of the two sides becomes small at a
bore front and makes a one-cell-wide spike of depth. The switch between non-hydrostatic and hydrostatic can turn that spike
into a divergence, so §6 of the users guide makes this setting mandatory for non-hydrostatic runs with breaking waves or
bores (developer.md §68.7).

## Theory

**Solitary wave.** The initial surface and velocity are the classical solitary wave on a depth $`H`$[^dd91].

```math
\eta = a\,\mathrm{sech}^2\bigl(k(x - x_0)\bigr),
\qquad
k = \sqrt{\frac{3a}{4H^3}},
\qquad
u = \frac{c\,\eta}{H + \eta},
\qquad
c = \sqrt{g\,(H + a)}
```

For $`a/H = 0.28`$, $`k = 0.458`$ 1/m and $`c = 3.54`$ m/s, and the crest reaches the toe of the slope (x = 150 m) at about 28 s.

**Run-up laws.** Synolakis gave the run-up of a solitary wave moving from a flat bottom onto a uniform slope: from linear
long-wave theory for non-breaking waves, and from a fit to experiments for breaking waves[^synolakis87].

```math
\frac{R}{H} = 2.831\,\sqrt{\cot\beta}\,\left(\frac{a}{H}\right)^{5/4}
\quad\text{(non-breaking)},
\qquad
\frac{R}{H} = 0.918\,\left(\frac{a}{H}\right)^{0.606}
\quad\text{(breaking)}
```

With $`\cot\beta = 19.85`$, the non-breaking law gives 0.0861 for $`a/H = 0.0185`$ and the breaking law gives 0.424 for
$`a/H = 0.28`$. Applying the non-breaking law to $`a/H = 0.28`$ gives 2.57, so breaking lowers the run-up to one sixth.

**Breaking switch.** The 1-layer non-hydrostatic correction does not break waves. Setting the breaking part to hydrostatic
and leaving the dissipation to the jump of a bore is the same idea as in hybrid Boussinesq models[^tonelli09] and
SWASH[^smit13]. Type 3, used here, detects breaking from the largest surface slope towards the 8 neighbours.

```math
B_{i,j} = \max_{m}\,\frac{\lvert\eta_m - \eta_{i,j}\rvert}{d_m} > s
```

$`m`$ runs over the wet 8 neighbours, $`d_m`$ is the distance to their centres (Δx or $`\sqrt{2}`$Δx), and $`s`$ is
`nh_break_slope` (0.2). Cells within 8 cells (`nh_break_margin`) of a detected cell, counted through 8-neighbours, are also
hydrostatic, so that the non-hydrostatic pressure under the crest does not keep pushing the broken front. The detection is
stateless and made every step. The detected quantity and the width of the margin are ENCflow's own choice (users guide §6).

**Breaking eddy viscosity (record runs only).** A positive `nh_break_visc` gives the detected cells (margin included) an eddy
viscosity and dissipates through the diffusion term of the momentum equation. It is the $`\nu = B\,\delta_b^2\,h\,\partial\eta/\partial t`$
of Kennedy et al.[^kennedy00] made local with the kinematics of a progressive wave,
$`\partial\eta/\partial t \approx c\,\lvert\partial\eta/\partial x\rvert`$ (users guide §6). `param.txt` does not use it (0).

```math
\nu_b = \texttt{nh\_break\_visc}\;B\;h\sqrt{gh}\;\lvert\nabla\eta\rvert,
\qquad
B = \mathrm{clip}\!\left(\frac{\lvert\nabla\eta\rvert - s}{s},\,0,\,1\right)
```

**Measuring the run-up.** Take the centre $`x_f`$ of the landward-most cell on the centre row with $`h`$ above 1 cm (the
wet front), and subtract the still-water level from its ground elevation. The tongue of the small non-breaking wave is
millimetres thick, so it is measured with 1 mm.

```math
R(t) = z\bigl(x_f(t)\bigr) - H,
\qquad
z(x) = \frac{x - 150}{19.85}\quad(x \ge 150\ \mathrm{m})
```

The front moves cell by cell, so $`R`$ moves in steps of $`\Delta x/19.85 = 0.0126`$ m. The maximum run-up $`R_{\max}`$ is
measured in two ways: from the depth outputs every 2 s, and from the maximum depth over all steps (`H9999.txt`). The latter
also catches maxima between outputs.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\eta`$ | surface elevation (from the still water level) | m |
| $`a`$ | height of the solitary wave (0.28; 0.0185 for the non-breaking wave) | m |
| $`H`$ | depth on the flat part (1) | m |
| $`x_0`$ | initial position of the crest (50) | m |
| $`k`$, $`c`$ | wavenumber and speed of the solitary wave | 1/m, m/s |
| $`u`$ | velocity in x | m/s |
| $`g`$ | gravitational acceleration (9.8) | m/s² |
| $`\beta`$ | slope angle ($`\cot\beta = 19.85`$) | — |
| $`R`$ | run-up (ground elevation of the wet front − H) | m |
| $`x_f`$, $`z`$ | position and ground elevation of the wet front | m |
| $`s`$ | breaking threshold (0.2) | — |
| $`d_m`$ | distance to the centre of a neighbouring cell | m |
| $`\nu_b`$, $`\delta_b`$ | breaking eddy viscosity and its literature constant | m²/s, — |

## Pass criteria

`Run.sh` compares each number of `result/Log.txt` with the number at the same position in `reference/Log.txt`. $`y`$ is the
run, $`y_{\mathrm{ref}}`$ the reference value, and $`q`$ the last printed digit of that number (the finer of the two prints;
$`10^{-14}`$ m for S, $`10^{-4}`$ m for h_max, and so on). The test passes when every number satisfies the condition below
(ULP = 0: all printed digits agree), and the non-numeric items such as the time and the numbers of rows and columns match. No
relative tolerance is used (RTOL = 0).

```math
\mathrm{round}\!\left(\frac{|y - y_{\mathrm{ref}}|}{q}\right) = 0
```

If `param.txt` differs from `reference/param.txt`, the comparison stops as not comparable. `Run_MPI.sh N` compares a run with
N ranks (2 by default) with the same serial reference under the same conditions. The comparison of the run-up with the laws
and the runs of `param_h.txt`, `param_nb.txt` and the switch-off configuration are not part of the pass criteria.

## Results

![Results: run-up history, maximum run-up against the laws, surface near the slope](figs/runup.webp)

**Figure 2** (a) Run-up $`R(t)/H`$ (outputs every 2 s, centre row). The dashed line is the breaking run-up law. (b) Maximum
run-up. Open symbols are from the outputs every 2 s, filled ones from the maximum depth over all steps on the centre row, the
grey bars show the range over the 32 rows, and the black vertical lines are the laws (the non-breaking law for
`param_nb.txt`). (c)–(e) Surface near the slope at t = 30, 34 and 42 s (centre row; colours as in (a)). In (d) the yellow
band marks the cells set hydrostatic by the breaking switch (detected cells and margin) and the black ticks the detected
cells, estimated by applying the switch's rule to the output surface.

| Configuration | $`R_{\max}/H`$ (every 2 s) | Time | $`R_{\max}/H`$ (all steps) | Range over 32 rows | Law | Ratio (every 2 s) |
|---|---:|---:|---:|---:|---:|---:|
| Non-hydrostatic with breaking switch (`param.txt`) | 0.555 | 42 s | 0.568 | 0.555–0.581 | 0.424 | 1.31 |
| Hydrostatic (`param_h.txt`) | 0.392 | 40 s | 0.404 | 0.404 | 0.424 | 0.92 |
| Non-hydrostatic, switch off (`base_ns`) | 0.707 | 42 s | 0.719 | 0.694–0.732 | 0.424 | 1.66 |
| Non-breaking wave a/H = 0.0185 (`param_nb.txt`) | 0.064 | 44 s | 0.064 | 0.064 | 0.0861 | 0.75 |

- The non-hydrostatic solitary wave keeps its shape along the flat part (its height falls by 8.5 % over the 100 m: h_max
  1.2791 m → 1.2553 m in Figure 3 (a)) and steepens on the slope. Applying the switch's rule to the output surface, breaking
  is detected at 32 s at x = 162.4–162.9 m (still-water depth 0.37 m) and moves just seaward of the shoreline by 34 s
  (Figure 2 (d)). It is also detected near the shoreline in the backwash, at 46–50 s.
- With the switch, the maximum run-up is 1.31 times the law (1.34 times over all steps). With the switch off the wave does
  not break, climbs as a thin tongue and reaches 1.66 times. The switch lowers the run-up, but on this grid not down to the law.
- The hydrostatic run is close to the law (0.92 times), but only because it turns into a bore early on the flat part and
  loses energy before reaching the slope (at 30 s in Figure 2 (c), only the hydrostatic run has a bore front). Placing the
  wave closer to the slope raises the hydrostatic run-up (record below).
- The run-up of the small non-breaking wave is 75 % of the non-breaking law. The Δx = H/4 grid cannot fully represent the
  millimetre-thin tongue at the front.
- Measured from the maximum depth over all steps, the maximum run-up of the two non-hydrostatic configurations differs from
  row to row by one cell (0.013 in $`R/H`$), symmetric about the centre row. It is a two-dimensional pattern that the
  computation produces in a problem uniform across the channel; its cause has not been investigated. In the hydrostatic and
  the non-breaking runs all 32 rows are the same.
- The non-hydrostatic solver takes 104 CG iterations on average (141 at most) over 3000 steps, with no unconverged step.
  On average 57 cells are breaking (screen output of `./Run.sh`).

![Results: the judged Log.txt values compared with the reference](figs/result_log.webp)

**Figure 3** The judged values of `Log.txt`. (a) Largest depth in the domain, h_max. (b) Largest velocity in the domain,
V_max. (c) Largest difference from the reference per column, Runge included (in last printed digits). The grey band is
the tolerance (a difference of 0 only).

| Item | Value |
|---|---|
| Rows compared | 61 rows (0–60 s, every 1 s). Numbers of rows and columns match the reference |
| Difference from the reference | 0 in all 7 columns (S, Runge, ex_flux, Cn_max, h_max, V_max, Q_max; every digit matches). `Run.sh` prints `PASS: result/Log.txt (identical)` and passes |
| S (mean depth of the domain) | 0.61979526267751 m at all times (the water volume is kept to every printed digit) |
| h_max, V_max | h_max falls to about 1.02 m at 30–32 s, when the crest moves onto the slope. V_max is 2.53 m/s at 36 s in the run-up and 3.63 m/s at 51 s in the backwash (a thin layer running down the slope) |

### Runs not in Run.sh (record)

`Diag.py` makes derived cases from `param.txt` and `param_h.txt`, runs them into result_x_<case name>/, and tabulates the maximum
run-up and the history of the total energy above the still surface,
$`E = \sum[\tfrac{1}{2}g((z + h - H)^2 - \max(z - H, 0)^2) + \tfrac{1}{2}h\lvert\mathbf{u}\rvert^2]\,\Delta x/n_y`$
(per unit width, $`\rho = 1`$, $`E_0`$ = 2.29 J/m). The values in this subsection are that record and have not been rerun with
the current code. The reading in detail is in developer.md §69.4–§69.7 (whose tables hold values of a slightly different code).

![Record: maximum run-up against the time step, and the energy history](figs/runup_diag.webp)

**Figure 4** Record runs. (Left) maximum run-up against the time step (solid: Δx = 0.25 m; open: 0.125 m). (Right) history of
the total energy above the still surface. Drawn by `python3 Diag.py --fig` (the values of table A).

The columns of table A are Courant numbers: dt 0.02, 0.01 and 0.005 for Δx = H/4, and dt 0.01 and 0.0025 for Δx = H/8.

| Configuration (table A) | Cr ≈ 0.28 | Cr ≈ 0.14 | Cr ≈ 0.07 | E/E0 at the shoreline (Cr ≈ 0.07) |
|---|---:|---:|---:|---:|
| Non-hydrostatic with breaking switch (`param.txt`) | 0.568 | 0.530 | 0.518 | 0.64 |
| Non-hydrostatic, switch off | 0.744 | 0.631 | 0.581 | 0.75 |
| Non-hydrostatic on the flat part only (`nh_hmin` 0.98; hydrostatic on the slope) | 0.555 | 0.518 | — | — |
| Hydrostatic (`param_h.txt`; wave 100 m before the toe) | 0.404 | 0.329 | 0.304 | 0.37 |
| Hydrostatic, wave placed 30 m before the toe | 0.467 | — | 0.404 | 0.51 |
| Switch on, Manning n = 0.01 | 0.467 | — | 0.442 | 0.61 |
| Switch on, n = 0.02 / switch off, n = 0.01 | 0.379 / 0.568 | — | — | — |
| Hydrostatic, n = 0.01 / before the toe + n = 0.01 | 0.366 / 0.417 | — | — | — |
| Δx = H/8: hydrostatic | 0.433 | — | 0.332 | 0.37 |
| Δx = H/8: switch on | 0.691 | — | 0.609 | 0.72 |
| Δx = H/8: switch on, n = 0.01 | 0.514 | — | — | — |
| Hydrostatic, wave placed 5 m before the toe (`wave_solitary28_x145`) | 0.530 | — | 0.492 | 0.65 |
| Switch on, same placement | — | — | 0.543 | 0.74 |

With the current code, the Cr ≈ 0.28 values of `param.txt`, the switch-off run and the hydrostatic run (`param_h.txt`) in
table A are 0.555, 0.707 and 0.392 (Figure 2). The other values have not been rerun.

![Record: effect of the eddy viscosity and the amplitude series](figs/runup_visc.webp)

**Figure 5** Record runs. (Left) run-up history at Δx = H/8 and Courant 0.07, (middle) energy history, (right) amplitude series.
Drawn by `python3 Diag.py --figvisc` (the values of tables B and C).

| Configuration (table B; eddy viscosity 1.44) | R/H | E/E0 at the shoreline |
|---|---:|---:|
| Switch on, Δx = H/4, dt 0.005 | 0.518 | 0.64 |
| Same + eddy viscosity | 0.492 | 0.60 |
| Same + friction n = 0.01 (no eddy viscosity) | 0.442 | 0.61 |
| Same + friction + eddy viscosity | 0.429 | 0.58 |
| Switch on, Δx = H/8, Cr 0.07, no friction | 0.609 | 0.72 |
| Same + friction n = 0.01 | 0.496 | 0.67 |
| Same + friction + eddy viscosity | 0.464 | 0.59 |

| a/H (table C; Δx = H/4, dt 0.005, n = 0.01, x₀ = 120 m) | Law | No eddy viscosity | Eddy viscosity 1.44 |
|---:|---:|---:|---:|
| 0.10 | 0.227 | 0.241 (+6 %) | 0.241 (+6 %) |
| 0.20 | 0.346 | 0.392 (+13 %) | 0.379 (+10 %) |
| 0.28 | 0.424 | 0.467 (+10 %) | 0.455 (+7 %) |
| 0.40 | 0.527 | 0.555 (+5 %) | 0.530 (+1 %) |

| Runs with other settings (table D; Δx = H/4, dt 0.02) | R/H |
|---|---:|
| Hydrostatic, edge depth = capped average (`f_hcap_upwind = 1`) | 0.455 |
| Non-hydrostatic, switch off, `f_hcap_upwind = 1` | 1.64 |
| Switch slope 0.15 / 0.3, margin 16, Froude-number detector (type 2) 0.5 | 0.62 / 0.64 / 0.63 / 0.64 |
| Surface-rise-rate detector (type 1; α 0.6 / 0.15 / 0.1, β = α/2, margin 8) | 0.66 / 0.61 / 0.39 |
| Non-hydrostatic depth threshold `nh_hmin` = 0.5 m (`f_hcap_upwind` 1 / 2) | 0.74 / 0.62 |
| Switch on, with / without the bottom-slope terms (`f_nh_slope = 1`) | 0.62 / 0.63 |
| Non-breaking wave a/H = 0.0185: hydrostatic, non-hydrostatic (without and with the bottom-slope terms) | 0.064 |

- **dt = 0.02 is not converged.** With smaller dt, the switch-on run falls from 0.57 to 0.52 and the hydrostatic run from 0.40
  to 0.30. The dependence does not lie in the non-hydrostatic terms (it falls by the same amount when the non-hydrostatic
  part is limited to the flat part), and the error is proportional to the Courant number.
- **With time centering the run-up of the switch-on run no longer changes with the time step; the hydrostatic run still
  changes (not judged).** With `f_time_center = 1` added to `&list_enc`
  ([The ENC grid](../../../docs/en/users_guide/encgrid.md) §6), the maximum run-up of the present code (the centre row of
  the maximum depth over all steps) is 0.492, 0.492 and 0.492 at dt 0.02, 0.01 and 0.005 for the switch-on run
  (0.568, 0.518 and 0.505 without it), and 0.379 and 0.316 at dt 0.02 and 0.005 for the hydrostatic run (0.404 and 0.316
  without it).
  - The 0.492 of the switch-on run equals the value extrapolated linearly to zero time step from the two finer time steps
    of the run without time centering (the run-up is resolved only in steps of one cell, 0.013). The crest arriving just
    before the toe (x = 148 m) at 28 s is 0.247 and 0.243 m at dt 0.01 and 0.005 without time centering, and
    0.239–0.240 m at every time step with it. The time-step dependence of the switch-on run is the error that time
    centering removes (the error proportional to the time step that comes from taking the advective terms and the edge
    depths of the continuity equation at the head of the step). Without this error the run-up on this grid is 16 %
    above the run-up law, and it rises further on a finer grid (next item).
  - The hydrostatic wave turns into a bore on the flat part. With time centering the height of the bore at 24 s, before
    the toe, hardly changes with the time step (0.166 and 0.163 m at dt 0.02 and 0.005; 0.182 and 0.163 m without
    it), but the bore at dt 0.02 is 2.0 m ahead (2.5 m without it) and the run-up remains 20 % higher. This is in
    line with the position and height of a bore not improving with time centering
    ([test/dambreak](../../dambreak/en/README.md)); where on the slope and at the wet/dry front the remaining dependence
    arises has not been separated.
- **Δx = H/4 is a coarse grid for the non-hydrostatic run.** At Δx = H/8 and Cr 0.07 the hydrostatic run gives 0.33 (within
  10 % of the coarse-grid converged 0.30) and the switch-on run 0.61 (coarse grid 0.52). The difference is the numerical
  dissipation of the solitary wave on the flat part (energy at the toe 0.84 E0 → 0.91 E0). The 0.57 of the test setting is
  the dt error (+10 %) and the numerical dissipation (−15 %) cancelling.
- **The hydrostatic 0.40 is a coincidence.** The wave turns into a bore early on the 100 m flat part and loses 30–50 % of its
  energy before reaching the toe. With the wave placed 5 m before the toe (the placement of Titov and Synolakis (1995); an
  intact wave reaches the toe), the hydrostatic run gives 0.49 and the switch-on run 0.54 (dt 0.005), so even the hydrostatic
  run needs added breaking dissipation.
- **The excess of the switch-on run on the converged grid (0.61, +45 %) is missing dissipation in the collapse of the
  breaker.** The energy left at the maximum run-up is 0.69 E0 (0.50 E0 for the hydrostatic wave placed before the toe).
  Friction n = 0.01 lowers it by 15–25 % (hydrostatic 10 %), and adding the eddy viscosity 1.44 gives +9 % of the law
  (0.464). The finer the grid, the steeper the front and the stronger the eddy viscosity (−3 to −5 % on the coarse grid).
- The amplitude series follows the power of the law, and the effect of the eddy viscosity grows with amplitude (at
  a/H = 0.10 no breaking is detected). The run-up is insensitive to the switch settings, and the bottom-slope terms are not
  the cause of the excess (table D). The 0.064 of the small non-breaking wave is a matter of representing the front.

## Limitations

- The pass criterion of `./Run.sh` is only the regression of `Log.txt` (the domain maxima and the mean depth); the comparison
  of the run-up with the law stays in the figure and the tables.
- The grid and time step of `param.txt` (Δx = H/4, Courant number about 0.3) are not converged, and the run-up is +31 % of
  the law. For a quantitative assessment, check convergence with Courant number ≲ 0.1 and Δx ≲ H/8, and use friction
  (n ≈ 0.01) together with the eddy viscosity 1.44 (users guide §6). Even then the run-up of breaking waves is uncertain by
  ±10–20 %. That time centering (`f_time_center = 1`) removes the time-step dependence was seen only in this one
  switch-on configuration; it does not remove it in the hydrostatic configuration (see Results).
- The switch alone gives only the dissipation of a bore's jump and cannot represent the energy lost by a plunging breaker.
  `param.txt` does not use the eddy viscosity.
- One slope (1:19.85) and mainly one wave height (a/H = 0.28); the amplitude series exists only in the record runs. The switch
  threshold 0.2 differs from the users guide default (0.3). This test has not been run with the default `f_dry_head_cap` (4).
- The run-up can only be measured in steps of one cell (0.0126 m), and outputs every 2 s miss maxima between outputs.

## How to run

```
make
./Run.sh                        # serial (about 4 min of CPU with one thread). Compares Log.txt with the reference (ULP = 0)
./Run_MPI.sh 2                  # MPI (2 ranks; 4 ranks with ./Run_MPI.sh 4)
./encflow param_h.txt           # hydrostatic (writes result_h/; about 2 min of CPU; not judged)
python3 Diag.py --run base_ns   # switch off (writes result_x_base_ns/; about 4 min of CPU; not judged)
./encflow param_nb.txt          # small non-breaking wave (writes result_nb/; about 4 min of CPU; not judged)
./Runup.py                      # table of R(t), maximum run-up and crest (result, result_h)
python3 Fig.py                  # Figures 1-3 into figs/ (English: python3 Fig.py en, into en/figs/)
```

A human rebuilds the reference with `./Run.sh -u` after checking the results (absolute rule 1 of CLAUDE.md). `Fig.py` leaves
out a series when `result_h/`, `result_x_base_ns/` or `result_nb/` is missing. The record's derived cases run with
`python3 Diag.py --run [case name ...]` (all 41 cases without arguments; the Δx = H/8 cases are long); `python3 Diag.py` prints
the table, and `python3 Diag.py --fig` and `--figvisc` draw Figures 4 and 5 (add `en` for the English figures in en/figs/).

| File | Content |
|---|---|
| `param.txt` | parameters of the regression case (non-hydrostatic with the breaking switch) |
| `param_h.txt`, `param_nb.txt` | comparison runs (hydrostatic, small non-breaking wave) |
| `Run.sh`, `Run_MPI.sh` | run and comparison with the reference |
| `reference/` | the `Log.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Runup.py` | tabulates R(t), the maximum run-up, and the height and position of the crest from the depth on the centre row |
| `Diag.py` | runs the derived cases, tables of run-up and energy, Figures 4 and 5 |
| `Fig.py` | Figures 1–3 (uses the slope formula of `Runup.py`) |
| `result/` | results (`Log.txt`, depth every 2 s, the maximum depth over all steps `H9999.txt`, `probes/`) |

## Related documents

- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) §6 — treatment of breaking (detector types,
  margin, eddy viscosity) and the run-up reached
- [Shallow water computation](../../../docs/en/users_guide/swflow.md) — list of `f_nonhydrostatic` and `f_hcap_upwind`
- [The diffusion term of the momentum equation](../../../docs/en/users_guide/diffusion.md) — the diffusion term that brings the eddy viscosity into the momentum equation
- [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) — the options of `f_dry_head_cap`
- developer.md §69.4 (this test and the breaking switch), §69.5 (bottom-slope terms), §69.6 (analysis of the excess run-up),
  §69.7 (eddy viscosity), §68.7 (the spike at a bore front and the upwind depth), §166.6 (the time-step series with time
  centering)
- [The ENC grid](../../../docs/en/users_guide/encgrid.md) §6 — time integration and time centering (`f_time_center`)
- [test/nhsolitary](../../nhsolitary/en/README.md), [test/nhshelf](../../nhshelf/en/README.md), [test/nhbore](../../nhbore/en/README.md),
  [test/dambreak](../../dambreak/en/README.md)

## References

[^synolakis87]: Synolakis, C. E. (1987): The runup of solitary waves. *J. Fluid Mech.*, 185, 523–545.
[^dd91]: Dean, R. G. and Dalrymple, R. A. (1991): *Water Wave Mechanics for Engineers and Scientists*. World Scientific, Singapore. (solitary-wave formulas)
[^tonelli09]: Tonelli, M. and Petti, M. (2009): Hybrid finite volume – finite difference scheme for 2DH improved Boussinesq equations. *Coastal Eng.*, 56, 609–620.
[^smit13]: Smit, P., Zijlema, M. and Stelling, G. (2013): Depth-induced wave breaking in a non-hydrostatic, near-shore wave model. *Coastal Eng.*, 76, 1–16.
[^kennedy00]: Kennedy, A. B., Chen, Q., Kirby, J. T. and Dalrymple, R. A. (2000): Boussinesq modeling of wave transformation, breaking, and runup. I: 1D. *J. Waterw. Port Coast. Ocean Eng.*, 126, 39–47.
