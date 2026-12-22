# test/splashslide — whether dry-slope erosion grows valleys on a consolidated and on an unconsolidated cliff

> English mirror of test/splashslide/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A contrast test that compares, with two configurations of the same terrain, rain and coefficients, the hypothesis that
whether dry-slope erosion (`f_splash`) carves valleys into a cliff is decided by the consolidation of the cliff face
(whether hollows are kept). It corresponds to the field contrast that the Shiromama cliffs of Niijima, a cliff of
unconsolidated sand, have no valleys (docs/splash_plan.md §7). Configuration c (consolidated) uses f_splash only;
configuration l (unconsolidated) adds the slope stability test `f_slide` with zero cohesion and the debris flow
`f_debris`. `Check_contrast.py` judges the relief of the cliff-face zone in the y direction. The equations are in
[Sediment transport](../../../docs/en/users_guide/sediment.md) §6 and
[Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) §4.

The relief index of configuration c grows 1.24 times (check ≥ 1.15), and that of configuration l is 0.98 times and
does not grow (check ≤ 1.05). The index is taken on the columns of the initial cliff-face zone (11–13). In
configuration l the 1.3 m soil layer of the cliff fails and exposes the bedrock, whose surface keeps the shape of the
initial perturbation, so the relief hardly changes (the spread of the position of the cliff edge is also 1.00 times
the initial one).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and section of the initial ground and the perturbation of the cliff edge](figs/setup.webp)

**Figure 1** Setup. (a) Initial ground. The pale yellow band is the initial cliff-face zone of checks (1)(2)
(columns 11–13); left of the dashed line is the plateau interior of check (3) (columns 1–6). (b) Section with the
unperturbed cliff edge (x = 20 m). Below the 1.3 m soil layer is bedrock that is not eroded; the orange dashed line is
the slope $`\tan\phi_s`$ above which the soil layer fails in configuration l. (c) Perturbation of the position of the
cliff edge (the sum of two sines).

| Item | Value |
|---|---|
| Domain and grid | 80 m × 48 m (40 × 24 cells, Δx = 2 m) |
| Terrain | `make_terrain.py` writes `z.txt`. Plateau 9 m, cliff slope 1.5 (56°), flat 0 m. Cliff edge x_e = 20 + 0.8 sin(2πy/12) + 0.5 sin(2πy/5.7) m (y = (j + 0.5) × 2 m, j = row number in the file; 18.7–20.9 m over the rows) |
| Soil layer | sd₀ = 1.3 m (non-erodible bedrock below), porosity λ = 0.4, specific yield 0.2 |
| Rain and infiltration | 30 mm/h uniform, Green-Ampt infiltration capacity 72 mm/h (constant). Groundwater is vertical only (no lateral flow) |
| Boundaries and initial state | default walls on all 4 sides. Initially dry, with no water and no mixture. Roughness n = 0.03 |
| Dry-slope erosion (both configurations) | `spl_kr = 0.0005`, `spl_kt = 6`, `spl_cb = 40 m`, `spl_h = 1.5`, `spl_ca = 0`, curvature on the 9-point grid stencil (`spl_lc = 0`), cap per update `spl_dzmax = 0.02 m` |
| Time and output | dt = 0.05 s for 20 min. Terrain updated every 1 s, morfac 1. Z, Sd and H written at the start and the end |

| Configuration | File | Processes added | Checks |
|---|---|---|---|
| c (consolidated) | `param_c.txt` | none (f_splash only) | (1)(3)(4) |
| l (unconsolidated) | `param_l.txt` | `f_slide` (`slide_c = 0`, `slide_phi = 35°`, `slide_gamma = 18,000 N/m³`), `f_debris` (equivalent fluid without exchange `f_dbed = 0`, stop at low speed `f_dbstop = 1`, `db_phi = 35°`, Coulomb + Manning resistance `f_dbres = 1`) | (2)(3)(4) |

## Theory

**The positive feedback that grows valleys.** Dry-slope erosion acts only on dry (depth 1 mm or less) cells outside
channels, while it rains and the soil layer remains.

```math
E = P\left[k_r\,(1 + c_a\,\kappa) + k_t\,(1 + c_b\,\kappa)\,S^{h}\right],
\qquad
\kappa = \max(\nabla^2 z,\ 0)
```

The bed goes down by $`E\,\Delta t/(1-\lambda)`$ per update, and the detached sediment is exported from the system.
Since concave places ($`\kappa > 0`$) erode faster, the hollows of the cliff edge deepen into valleys. This erosion law
is ENCflow's own formulation and is not published as a paper. With the curvature taken as the grid Laplacian
($`\ell = 0`$), the shortest wavelength grows fastest (the infinite-wavenumber problem of Smith & Bretherton[^smith72]).

**Failure of the unconsolidated cliff.** The slope stability test evaluates the safety factor of an infinite slope at
every terrain update, and fluidizes the whole soil layer of a cell with $`F_s < 1`$ into the debris-flow mixture (the
bed goes down by $`s_d`$ and the sediment of the mixture increases by $`(1-\lambda)s_d`$).

```math
F_s = \frac{c' + (\gamma_t s_d - \gamma_w h_w)\cos^2\theta\,\tan\phi_s}{\gamma_t s_d\sin\theta\cos\theta},
\qquad
h_w = \min\!\left(\frac{h_g}{s_y},\ s_d\right)
```

It is an approximation with independent cells and no lateral support, at the same level as distributed stability
analyses such as SHALSTAB[^montgomery94]. Cells under a dense mixture are not judged (`f_slide_noflow = 1`, the
default). With zero cohesion $`c' = 0`$ and no groundwater, $`F_s = \tan\phi_s/\tan\theta`$, which on the cliff is
0.700/1.5 = 0.47 < 1, so the soil layer of the cliff fails whatever its thickness.

**The condition that stops a chain.** When the whole soil layer of one cell fails, a step $`s_{d0}`$ forms against the
neighbouring cell. If the slope of the step $`s_{d0}/\Delta x`$ exceeds $`\tan\phi_s`$, the neighbour fails too, and the
failure propagates into the plateau interior. This case sets

```math
s_{d0} \le \Delta x\,\tan\phi_s = 2 \times 0.700 = 1.40\ \mathrm{m}
```

with $`s_{d0}`$ = 1.3 m (step slope 0.65) (docs/splash_plan.md §6.4; a condition on the setup, ENCflow's own
arrangement).

**Relief index.** The columns whose mean elevation in the initial terrain is 0.5–8.5 m form the cliff-face zone
$`C^0`$ (columns 11–13), and the mean of the standard deviations over y of those columns is the relief index $`R`$.
The final terrain is taken on the same columns (the columns are not changed when the cliff retreats). There is no
theoretical value, so the ratio to the initial value is judged.

```math
R = \frac{1}{N_C}\sum_{i \in C^0} \sigma_y(z_i),
\qquad
C^0 = \{\, i : 0.5\ \mathrm{m} < \bar{z}_i^{0} < 8.5\ \mathrm{m} \,\}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`E`$ | erosion rate (solid volume) | m/s |
| $`P`$ | rain intensity reaching the ground | m/s |
| $`k_r`$, $`k_t`$, $`h`$ | coefficients of raindrop and rill erosion, exponent of the slope | — |
| $`c_a`$, $`c_b`$ | lengths of the concavity amplification | m |
| $`\kappa`$, $`\ell`$ | curvature, positive where concave, and its smoothing length (`spl_lc`) | 1/m, m |
| $`S`$ | slope (steepest descent) | — |
| $`\Delta t`$, $`\lambda`$ | interval of terrain updates, porosity | s, — |
| $`F_s`$ | safety factor | — |
| $`c'`$, $`\phi_s`$ | cohesion and angle of shear resistance (`slide_c`, `slide_phi`) | Pa, ° |
| $`\gamma_t`$, $`\gamma_w`$ | unit weights of soil and water | N/m³ |
| $`s_d`$, $`h_w`$ | soil thickness and the saturated thickness within it | m |
| $`h_g`$, $`s_y`$ | groundwater storage (water thickness) and specific yield | m, — |
| $`\theta`$ | angle of the steepest slope of the ground | ° |
| $`R`$, $`\sigma_y`$, $`\bar{z}_i^{0}`$ | relief index, standard deviation over y, initial mean elevation of column $`i`$ | m |
| $`i`$, $`N_C`$ | column number (1, 2, … from the west), number of columns in the cliff-face zone | — |

## Pass criteria

`Run.sh` generates the terrain and runs the two configurations, and `Check_contrast.py` judges the following on
`Z0000.txt` and `Z9998.txt` of both configurations (the printed output, in units of 1e-4 m). Superscript 0 is the
start, end is after 20 min, and $`i`$ and $`j`$ are the column and row numbers.

```math
\text{(1)}\ \frac{R_c^{\mathrm{end}}}{R_c^{0}} \ge 1.15,
\qquad
\text{(2)}\ \frac{R_l^{\mathrm{end}}}{R_l^{0}} \le 1.05
```

```math
\text{(3)}\ \max_{i \le 6,\ j} \left\lvert z_{ij}^{\mathrm{end}} - z_{ij}^{0} \right\rvert < 0.05\ \mathrm{m},
\qquad
\text{(4)}\ \min_{i,\ j} \left[ z_{ij}^{\mathrm{end}} - \left( z_{ij}^{0} - 1.3\ \mathrm{m} \right) \right] \ge -10^{-4}\ \mathrm{m}
```

(3) checks that the plateau interior (columns 1–6, x ≤ 12 m) stays intact and (4) that nothing is eroded below the
bedrock surface (1.3 m below the initial ground), in both configurations. The bedrock surface z − s_d does not move with
erosion, failure or deposition, so the right-hand side of (4) is only the rounding of the print (the difference is
rounded to an integer multiple of 1e-4 m before the comparison). The index of (1) and (2) is taken, at both the start
and the end, on the columns of the initial cliff-face zone $`C^0`$ (11–13). The threshold 1.15 is not a theoretical
value but an empirical value set with a margin from the computed values, and the 1.05 of (2) expresses "the relief does
not grow" as 1 plus a margin of 5 %. There is no comparison with a reference.

## Results

![Results: map of the terrain change, position of the cliff edge, standard deviation per column and relief ratios](figs/splashslide.webp)

**Figure 2** After 20 min. (a)(b) Terrain change z − z₀ (enlarged to x = 12–36 m). The dotted line is the initial
elevation 4.5 m; the solid line in (b) is the line of sediment in the flow $`h_s`$ = 0.5 m. (c) Position of the cliff
edge where it crosses the elevation 4.5 m. (d)(e) Standard deviation over y per column, and the initial and final
cliff-face zones. (f) Relief ratios. Grey is the pass range; open markers are views not in the checks.

| Quantity | Configuration c (consolidated) | Configuration l (unconsolidated) | Check |
|---|---:|---:|---|
| (1)(2) ratio of the relief index (columns 11–13 of the initial cliff-face zone) | 1.243 | 0.980 | pass (≥ 1.15, ≤ 1.05) |
| (3) $`\max\lvert\Delta z\rvert`$ in the plateau interior | 0.0000 m | 0.0000 m | pass |
| (4) minimum of $`z - (z_0 - 1.3\ \mathrm{m})`$ | 0.0000 m | −0.0001 m | pass (≥ −0.0001 m) |
| ratio on the zone columns of each time (final columns: c 11–13, l 10–12) | 1.243 | 0.774 | none |
| ratio of the spread of the edge position (elevations 2.0, 4.5, 7.0 m) | 1.38, 1.33, 1.13 | 0.99, 1.00, 1.05 | none |
| sediment exported from the system (f_splash, solid) | 97.73 m³ | 8.11 m³ | none |
| sediment left as mixture below the cliff (solid) | 0 | 342.54 m³ | none |

The ratios are computed by `Fig.py` with the same formula as `Check_contrast.py` (Check prints them with 2 digits,
×1.24 and ×0.98). The rows not in the checks are computed by `Fig.py` from the same output and `state.dat`; the
exported sediment is the report printed to standard error at the end of the run (kept neither in `Screen.log` nor in
`Log.txt`).

- **Configuration c.** The valleys deepen mainly in the hollows of the initial perturbation (rows where the cliff edge
  lies further west) and line up about 3 rows (6 m) apart. The standard deviation of columns 11 and 12 grows from
  1.007 m to 1.35 and 1.40 m, while column 13 hardly changes (0.93 → 0.91 m). In 20 min, 17 cells have eroded through
  the soil layer to the bedrock (an erosion depth of 1.3 m is the upper limit), and the deepening of the valleys stops
  there. The factor of 1.24 of the index is affected by this limit.
- Also in configuration c, rain does not infiltrate into cells with exposed bedrock (the storage capacity = soil
  thickness × specific yield is 0), so it flows to the cells just below them and water appears on the surface (2–4.7 mm
  at the end; h_max in Log.txt peaks at 6.6 mm at 10 min, and S_surf prints as 0.0000).
- **Configuration l.** The soil layer of the 56° cliff is steeper than $`\phi_s`$ = 35° and fails (the minimum safety
  factor over the run in the report at the end of the run is 0.17); column 12 in all rows but one, and columns 10, 11
  and 13 in some rows, go down by 1.3 m to the bedrock (the other rows of column 11 and the one row of column 12 carry
  up to 15 mm of failed sediment). The bedrock surface is parallel to the initial ground, so the standard deviation of
  columns 11 and 12 stays almost at the initial value, at 1.008 and 1.007 m, and since f_splash does not erode bedrock,
  no valleys grow. Most of the soil layer of the cliff fails at the first terrain update (1 s), so hardly any soil is
  left for f_splash to erode, and the export from the system is less than a tenth of that of configuration c.
- The index of configuration l on the columns of the initial cliff-face zone is 0.980 times: the relief does not grow
  (the decrease is that of column 13, 0.930 → 0.869 m). The spread of the position of the cliff edge is also 0.99–1.05
  times the initial one: the cliff does not become flat but retreats with the shape of the initial perturbation. The
  contrast "no valleys grow" holds, but "the relief decreases" cannot be claimed.
- On the zone columns of each time, the ratio of configuration l falls to 0.774. The soil layer fails and lowers the
  mean elevation of the columns by 1.2–1.3 m, which shifts the cliff-face zone by one column from 11–13 to 10–12 (column 13
  drops out when its mean falls below 0.5 m, and column 10 at the edge of the plateau comes in when its mean falls
  below 8.5 m); the relief does not decrease. The checks avoid this shift by taking the columns of the initial
  cliff-face zone.
- Most of the sediment that failed in configuration l is still left below the cliff as mixture at the end (cell centres
  x = 25–31 m; sediment in the flow $`h_s`$ up to 2.08 m). The deposition returned to the bed is 4.6 m³ (including
  pores) at x = 27–31 m. On the flat below the cliff, 3 cells have also lost their soil layer down to the bedrock (lowest
  elevation −1.30 m). The solid budget closes as bed loss 350.65 m³ = mixture 342.54 m³ + exported 8.11 m³
  (configuration c: bed loss 97.73 m³ = exported).
- In both configurations, no cell of the final state has a negative soil thickness or groundwater storage, and the
  bedrock surface z − s_d is unchanged (within 1e-12 m). In a cell whose soil layer a slope failure fluidized in the same
  terrain update, f_splash erodes only the soil that is left (developer.md §48.9).
- The change in the plateau interior is that of raindrop erosion (8.3e-6 m in double precision =
  $`P k_r`$ × 1200 s/(1 − λ)), which prints as 0. The cap `spl_dzmax` never acts (when it acts, a report is printed to
  standard error at the end, and there is none).

## Limitations

- There is no theoretical value for the growth of the relief, and the thresholds are empirical values matched to the
  computed values. The index depends on the choice of the columns of the cliff-face zone. The checks take the columns of
  the initial cliff-face zone, so changes outside them (in configuration l, the failure in some rows of column 10 at the
  edge of the plateau and the deposition in column 14 below the cliff) are not in the index.
- The unconsolidated cliff is represented as a 1.3 m soil layer on non-erodible 56° bedrock. After the soil layer fails,
  the cliff remains as bedrock and never relaxes to the angle of repose. Because of the condition
  $`s_{d0} \le \Delta x\tan\phi_s`$ that stops chain failures, a thick unconsolidated cliff cannot be handled with this
  setup.
- The curvature is taken as the grid Laplacian (`spl_lc = 0`), so the width and spacing of the valleys depend on the
  grid. The spacing of the valleys (3 rows ≈ 6 m) coincides both with the shorter wavelength 5.7 m of the given
  perturbation and with the tendency of the grid curvature to pin the valley spacing at 2–3Δx (sediment.md §6), and this
  test cannot tell them apart. The selection of the wavelength is in [test/splashlc](../../splashlc/en/README.md), and an
  example of valleys growing from white noise is [examples/badland](../../../examples/badland/en/README.md).
- In configuration c some cells reach the bedrock within 20 min, and the relief ratio depends on the soil thickness sd₀.
- The run stops at 20 min, so the mixture of configuration l is still below the cliff (V_max in Log.txt is 3.5 m/s at
  the end). The terrain after it settles is not examined.
- There is only one set of grid, rain and coefficients, and the coefficients are not calibrated. The slope stability
  test treats cells independently and does not count lateral support.
- For a run with the steep-slope gravity correction `f_gravity_correction` changed from the default 2 to 1 (a run not in
  Run.sh), there is a record that the values of the table were the same as with 2 and only the terrain of individual
  cells changed (developer.md §93). That comparison was made with the code before developer.md §101 changed the
  treatment of 2, and it has not been confirmed with the current code.
- The collapse and flow of configuration l are sensitive to rounding. With an `-Ofast` build (`OPT = fast` in
  `make.inc`), the sediment left as mixture below the cliff is 316.84 m³ (342.54 m³ with the default build), the sediment
  exported from the system 8.22 m³ (8.11 m³) and the deposition returned to the bed 16.6 m³ (4.6 m³). The criteria pass
  with both builds, and the values of configuration c in the table do not change.

## How to run

```
make
./Run.sh            # terrain generation → configuration c → configuration l → checks (serial; about 20 s or less on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2); besides the checks, compares the two state.dat files byte by byte with the serial results
python3 Fig.py      # draws Figures 1 and 2 into figs/ (the English version with python3 Fig.py en into en/figs/)
```

`Check_contrast.py` decides pass or fail (there is no comparison with a reference). `Run.sh` copies `save_c/` and
`save_l/` to `save_c_serial/` and `save_l_serial/`, and `Fig.py` reads the copies.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).
That state.dat with np = 2, 4 is byte-identical to the serial one was confirmed when this case found the band-interface
bug and it was fixed, when the slope evaluation was changed to steepest descent, and when the bug of eroding the bedrock
of failed cells was fixed (also np = 1) (developer.md §48.1, §48.4, §48.9).

| File | Contents |
|---|---|
| `make_terrain.py` | generates the terrain `z.txt` (formula of the perturbation of the cliff edge) |
| `param_c.txt`, `param_l.txt` | configurations c and l |
| `Run.sh`, `Run_MPI.sh` | terrain generation, the two runs and the checks (MPI also compares byte by byte with the serial results) |
| `Check_contrast.py` | checks (1)–(4) |
| `Fig.py` | Figures 1 and 2 |
| `result_c/`, `result_l/` | output such as Z, Sd and H at the start (0000) and the end (9998), and Log.txt |
| `save_c*/`, `save_l*/` | final state (`state.dat`) |

## Related documents

- [Sediment transport](../../../docs/en/users_guide/sediment.md) §6 — equations of dry-slope erosion and the valley spacing
- [Debris flow, slope failure and moving bed layer](../../../docs/en/users_guide/massflow.md) §4 — equations and selectors of the slope stability test
- "Dry-slope erosion (f_splash)" and "Debris flow / landslide (f_debris / fn_dbinit / f_slide)" in [Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md) — parameters
- developer.md §48.1 (the contrast test and the band-interface bug that this case found), §48.4, §48.9 (the bug of eroding the bedrock of failed cells), docs/splash_plan.md §6.4 (the condition on chain failures) and §7 (in Japanese)
- [test/splash](../../splash/en/README.md) (analytical form of dry-slope erosion), [test/slide](../../slide/en/README.md) (slope stability test)

## References

[^smith72]: Smith, T. R. and Bretherton, F. P. (1972): Stability and the conservation of mass in drainage basin evolution. *Water Resour. Res.*, 8, 1506–1529.
[^montgomery94]: Montgomery, D. R. and Dietrich, W. E. (1994): A physically based model for the topographic control on shallow landsliding. *Water Resour. Res.*, 30, 1153–1171. (SHALSTAB)
