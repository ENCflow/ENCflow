# test/splashstrata — Analytical verification of horizontal strata (spl_strata) in dry-slope erosion

> English mirror of test/splashstrata/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Dry-slope erosion `f_splash` is given **erodibility factors of horizontal strata** `spl_strata`, set by the surface
elevation, and the erosion depth on a slope with a slope break is compared column by column with the analytical
solution. In all five column classes, which combine the three layers (factors 0, 0.5 and 1) with the slope, the slope
break and the flat part, the printed erosion depth equals the analytical solution. The equations and their use are in the
user's guide, [dry-slope erosion](../../../docs/en/users_guide/geomorph.md#dry-slope-erosion-f_splash) and
[its explanation](../../../docs/en/users_guide/sediment.md#6-dry-slope-erosion-f_splash).

The check uses the erosion-depth output (printed to 1e-4 m). At the layer contacts and the slope-break column, where the
slope changes slightly as erosion proceeds, the unrounded values deviate from the analytical solution by up to 0.9 μm
(Results).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: longitudinal section of the slope with a slope break and the horizontal strata, and the column classes in plan](figs/setup.webp)

**Figure 1** Setup. (a) Longitudinal section (uniform in y). The terrain is the user routine `slope_break` (a slope of 0.4
that joins a flat at x = 30 m), and the colour of the ground is the layer set by the surface elevation. The uniform rain is
weaker than the Green-Ampt infiltration capacity (72 mm/h), so all of it infiltrates and the surface stays dry (h = 0).
(b) Plan. The five column classes of the check; each column is judged by its mean over the 12 rows.

| Item | Value |
|---|---|
| Domain, grid | 50 m × 12 m, 50 × 12 cells (Δx = Δy = 1 m) |
| Terrain | `slope_break`: $`z = 0.4\,(30 - x)`$ (x < 30 m), z = 0 (x ≥ 30 m). z = 11.8 m in the top column x = 0.5 m |
| Strata | layer 1: z ≥ 0 m, factor 1 / layer 2: z ≥ 6 m, factor 0.5 / layer 3: z ≥ 10 m, factor 0 (`spl_strata`) |
| Rain, infiltration | 30 mm/h uniform, Green-Ampt `gw_ksv_mmh = 72` (2e-5 m/s). No surface flow (h = 0) |
| Erosion | `f_splash = 1`, `spl_kr = 0.004`, `spl_kt = 0.02`, `spl_h = 1`, no amplification (`spl_ca = spl_cb = 0`) |
| Soil | `sd0 = 5` m (much thicker than the erosion depth), `fluv_porosity = 0` (zero porosity) |
| Time | dt = 1 s, 1 hour. Landform update every 10 s × `morfac = 5` → $`T_{geo}`$ = 18,000 s (360 updates of 50 s) |
| Output | `result/Sd0000.txt`, `Sd9998.txt` (soil thickness, 4 decimals), `Z*.txt`, `Log.txt` (water ledger) |

| Column class | x (m) | Layer factor f | Slope S | Analytical Δz (mm) |
|---|---|---:|---:|---:|
| Hard layer | 0.5–4.5 | 0 | 0.4 | 0 |
| Factor-0.5 layer | 5.5–14.5 | 0.5 | 0.4 | 0.9 |
| Factor-1 slope | 15.5–28.5 | 1 | 0.4 | 1.8 |
| Slope-break column | 29.5 | 1 | 0.2 | 1.2 |
| Flat part | 30.5–49.5 | 1 | 0 | 0.6 |

## Theory

**Erosion rate and strata factor.** The dry-slope erosion rate (solid volume, m/s) is ENCflow's own formulation; with the
hollow amplification off it is the sum of the raindrop and rill terms. The strata factor $`f`$ multiplies both.

```math
E = f(z)\,P\left(k_r + k_t\,S^{h}\right),
\qquad
f(z) =
\begin{cases}
f_k & (z_k \le z < z_{k+1}) \\
1 & (z < z_1)
\end{cases}
```

$`z`$ is the current surface elevation of the cell; when erosion lowers the surface, the layer below appears.

**Slope.** $`S`$ is the largest downhill gradient to the 8 neighbours (steepest descent; the default `spl_sgrad = 1`).

```math
S = \max_{k}\ \frac{z_c - z_k}{L_k}
```

$`L_k`$ is Δ for an axis neighbour and $`\sqrt{2}\,\Delta`$ for a diagonal neighbour. Uphill neighbours and neighbours
outside the domain are not counted. A slope column has S = 0.4 from the difference to its downslope neighbour, the
slope-break column (x = 29.5 m, z = 0.2 m) has S = 0.2 from the difference to the flat neighbour, and the flat part has
S = 0.

**Analytical erosion depth.** The erosion depth (≤ 1.8 mm) is far smaller than the margin to the layer boundaries (0.2 m
in the columns x = 4.5, 5.5, 14.5 and 15.5 m), so every column stays in the same layer and the erosion rate can be taken
as constant in time. With porosity $`\lambda = 0`$,

```math
\Delta z = f\,P\,(k_r + k_t S)\,T_{geo}
```

Since $`P k_r T_{geo}`$ = 8.333e-6 × 0.004 × 18,000 = 0.6 mm and $`P k_t T_{geo}`$ = 3.0 mm, a slope column (S = 0.4)
erodes $`f \times (0.6 + 1.2)`$ mm, the slope-break column 0.6 + 0.6 = 1.2 mm and the flat part 0.6 mm (table in Setup).
The coefficients are chosen so that the analytical values are integer multiples of the printed digit of the output
(1e-4 m).

| Symbol | Meaning | Unit |
|---|---|---|
| $`P`$ | rainfall intensity reaching the surface (30 mm/h = 8.333e-6) | m/s |
| $`k_r,\ k_t`$ | raindrop erosion coefficient (`spl_kr`), rill erosion coefficient (`spl_kt`) | − |
| $`S,\ h`$ | slope (steepest descent), slope exponent (`spl_h`) | −, − |
| $`f(z),\ f_k,\ z_k`$ | strata factor, factor and bottom elevation of layer k (`spl_strata`) | −, −, m |
| $`L_k`$ | centre-to-centre distance to neighbour k | m |
| $`T_{geo}`$ | landform time (run time × `morfac`) | s |
| $`\lambda`$ | porosity (`fluv_porosity`) | − |

## Pass criteria

1. **Analytical solution** (`Check_analytic.py`; ./Run.sh and ./Run_MPI.sh run it after the regression): PASS if the
   12-row mean of the erosion depth of each column, $`\overline{\Delta z}_i = \overline{s_d^{0} - s_d^{end}}`$, satisfies
   over all 50 columns

   $`\max_i \lvert \overline{\Delta z}_i - f_i\,P\,(k_r + k_t S_i)\,T_{geo} \rvert \le 10^{-6}`$ m

   $`s_d^{0}`$ and $`s_d^{end}`$ are the soil thicknesses in `result/Sd0000.txt` and `Sd9998.txt`; erosion lowers $`z`$ and
   $`s_d`$ by the same amount. $`f_i`$ is the factor of the layer at the initial surface elevation and $`S_i`$ is 0.4
   (x < 29 m), 0.2 (slope-break column) or 0 (x ≥ 30 m). The soil thickness is printed with 4 decimals and the analytical
   values are integer multiples of that digit, so the check confirms that "the printed value equals the analytical value"
   and does not distinguish deviations smaller than ±0.05 mm.
2. **Regression** (./Run.sh): `Compare_ref.sh` compares `result/Log.txt` (water ledger: surface and subsurface storage and
   so on) with `reference/Log.txt`, and passes if every printed value, including column 6 (Runge), is identical (ULP = 0).
   If `result/param.txt` differs from the reference (ignoring comments and spaces) it does not compare and reports SKIP.
   Log.txt does not contain erosion, so erosion is outside this comparison. ./Run_MPI.sh compares with the same serial
   reference at ULP = 0.

## Results

![Results: erosion depth along x and the parts of the analytical value](figs/result.webp)

**Figure 2** (a) Erosion depth along x (printed 12-row means) and the analytical solution. The background colours are the
column classes of Figure 1 (b). The tolerance (±1e-6 m) is far smaller than the markers and is not drawn. (b) The
raindrop and rill parts of the analytical value and the computed mean of each column class.

| Column class | Analytical (mm) | Computed (mean of printed values, mm) | Maximum difference (m) |
|---|---:|---:|---:|
| Hard layer (factor 0) | 0 | 0.0000 | 0 |
| Factor-0.5 layer | 0.9 | 0.9000 | 3.2e-16 |
| Factor-1 slope | 1.8 | 1.8000 | 2.5e-16 |
| Slope-break column | 1.2 | 1.2000 | 1.3e-16 |
| Flat part | 0.6 | 0.6000 | 3.8e-16 |
| All columns (`Check_analytic.py`) | − | − | 3.780e-16 (PASS) |

- In all five column classes the printed values equal the analytical solution, and the hard-layer columns do not erode.
  The maximum difference of 3.780e-16 m is the floating-point representation difference between the printed and
  analytical values. The 12 rows have exactly the same values across the slope (difference between rows 0), and the
  decreases of soil thickness and ground elevation differ by at most 1.8e-15 m.
- The exported sediment (`splash exported sediment volume` on screen at the end) is 0.56879 m³, 1.3e-5 m³ less than the
  sum of the analytical values of the column classes (10 × 0.9 + 14 × 1.8 + 1.2 + 20 × 0.6 = 47.4 mm over 12 rows of 1 m²
  cells), 0.5688 m³. As a check not included in Run.sh, a numpy replica of the same equations gives 0.568787 m³, matching
  the screen.
- In the same replica the unrounded erosion depth is 0.90 μm below the analytical value in the columns x = 28.5 and
  29.5 m and 0.67 μm above it in the column x = 14.5 m. The downslope neighbour erodes faster (or slower), so the
  steepest-descent slope changes in time; in the other columns the deviation is under 1 nm. All of these are far below
  the printed digit (0.1 mm) and also within the tolerance of 1e-6 m.
- The regression's Log.txt is the storage ledger: all of the rain infiltrates, subsurface storage grows by 5 mm every 10
  minutes and surface storage stays 0.

## Limitations

- The check works at the printed digit, so it does not catch deviations smaller than ±0.05 mm. The regression compares
  only the water ledger. Erosion is checked only by `Check_analytic.py` (check 1).
- The erosion depth is smaller than the margin to the layer boundaries, so this case does not check the process in which
  erosion takes the surface across a layer boundary and the layer below appears (formation of steps). That is seen in the
  examples [examples/badland_round](../../../examples/badland_round/en/README.md) (bands of alternating hard and soft
  beds) and [examples/mesa](../../../examples/mesa/en/README.md) (cap rock and cliff retreat).
- The combination of hollow amplification (`spl_ca`, `spl_cb`) with strata is not checked (the analytical verification of
  the amplification is [test/splashsat](../../splashsat/en/README.md)).
- The layers are horizontal (a function of elevation only); tilted layers or per-layer rasters cannot be represented. The
  factors are not applied to creep.

## How to run

```bash
make
./Run.sh                   # about 1 s of CPU on one thread; compares Log.txt with the reference, then with the analytical solution
./Run_MPI.sh 2             # MPI; compares with the serial reference at ULP = 0, then with the analytical solution
python3 Check_analytic.py  # reruns only the comparison with the analytical solution
python3 Fig.py             # figs/setup.webp, result.webp (argument en: English version in en/figs/)
```

./Run.sh and ./Run_MPI.sh run `Check_analytic.py` after the Log.txt regression passes, and it prints a table by
column class and PASS/FAIL. If either fails, the exit code is nonzero (when the regression fails, or cannot be made
because param.txt differs from the reference, the comparison with the analytical solution is not run).

| File | Contents |
|---|---|
| `param.txt` | run settings (terrain from the user routine `slope_break`, strata in `spl_strata`) |
| `Run.sh` / `Run_MPI.sh` | run, regression (ULP = 0, all columns), comparison with the analytical solution |
| `Check_analytic.py` | compares the erosion depth of each column with the analytical solution |
| `Fig.py` | draws Figures 1 and 2 |
| `result/Sd0000.txt`, `Sd9998.txt` | initial and final soil thickness (the difference is the erosion depth) |
| `result/Z0000.txt`, `Z9998.txt` | initial and final ground elevation |
| `result/Log.txt` | water ledger (compared in the regression) |
| `reference/Log.txt` | regression reference |

## Related documents

- [Sediment and landform change: dry-slope erosion](../../../docs/en/users_guide/geomorph.md#dry-slope-erosion-f_splash)
  (table of `spl_strata` and others), [explanation §6](../../../docs/en/users_guide/sediment.md#6-dry-slope-erosion-f_splash)
- developer.md §48.4 (steepest-descent slope), §48.5 (horizontal strata) (in Japanese)
- [test/splash](../../splash/en/README.md) (analytical verification on the same slope without strata),
  [test/splashsat](../../splashsat/en/README.md) (saturating amplification)
- Examples: [examples/badland_round](../../../examples/badland_round/en/README.md),
  [examples/mesa](../../../examples/mesa/en/README.md)

## References

The erosion law and the strata factors tested here are ENCflow's own formulation, not equations from the literature.
