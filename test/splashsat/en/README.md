# test/splashsat — Analytical verification of the saturating hollow amplification (spl_ksat)

> English mirror of test/splashsat/README.md. The Japanese file is the master copy.

[日本語](../README.md)

The **saturating form** `spl_ksat` replaces the curvature $`\kappa`$ in the hollow amplification $`1 + c_a\kappa`$ of
dry-slope erosion `f_splash` by the effective curvature $`\tilde\kappa = \kappa/(1 + \kappa/\kappa_s)`$. This case compares it
with the analytical solution in a parabolic trough whose curvature is the same in every cell. The printed erosion depth
of the interior rows equals the analytical 0.9 mm in every cell and is clearly distinct from the 1.2 mm it would be
without saturation. The equations and their use are in the user's guide,
[dry-slope erosion](../../../docs/en/users_guide/geomorph.md#dry-slope-erosion-f_splash) and
[its explanation](../../../docs/en/users_guide/sediment.md#6-dry-slope-erosion-f_splash).

The check uses the erosion-depth output (printed to 1e-4 m), so it resolves only ±0.05 mm. In the two edge columns of the
domain the 9-point curvature is 5/6 of the interior value and the erosion depth is 0.873 mm (−3.0 %), but it prints as
0.9 mm and the check does not see it (Results).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: cross-section and plan of the parabolic trough, and the 9-point neighbours of an edge-column cell](figs/setup.webp)

**Figure 1** Setup. (a) Cross-section (uniform in x). The terrain is $`z = a\,y'^2`$ from the user routine
`parabolic_trough`; the uniform rain is weaker than the Green-Ampt infiltration capacity (72 mm/h), so all of it
infiltrates and the surface stays dry (h = 0). The two orange rows are the boundary rows. (b) Plan. The check covers
every cell of the interior rows (j = 2–39), including the edge columns (green). (c) The 9-point neighbours of an
edge-column cell. Neighbours outside the domain (×) add nothing, so the curvature is smaller than in the interior even
in a trough that is uniform in x.

| Item | Value |
|---|---|
| Domain, grid | 20 m × 40 m, 20 × 40 cells (Δx = Δy = 1 m) |
| Terrain | `parabolic_trough`: $`z = a\,y'^2`$, a = 0.05 1/m, $`y' = y - 20`$ m (uniform in x). Curvature $`\kappa = 2a`$ = 0.1 1/m |
| Rain, infiltration | 30 mm/h uniform, Green-Ampt `gw_ksv_mmh = 72` (2e-5 m/s). No surface flow (h = 0) |
| Erosion | `f_splash = 1`, `spl_kr = 0.004`, `spl_kt = 0` (no rill term), `spl_ca = 10` m, `spl_ksat = 0.1` 1/m, `spl_diagratio` at its default 1/3 (9-point) |
| Soil | `sd0 = 5` m (much thicker than the erosion depth), `fluv_porosity = 0` (zero porosity) |
| Time | dt = 1 s, 1 hour. Landform update every 10 s × `morfac = 5` → $`T_{geo}`$ = 18,000 s (360 updates of 50 s) |
| Output | `result/Sd0000.txt`, `Sd9998.txt` (soil thickness, 4 decimals), `Z*.txt`, `Log.txt` (water ledger) |

## Theory

**Erosion rate.** The dry-slope erosion rate (solid volume, m/s) is ENCflow's own formulation:

```math
E = P\left[k_r\,(1 + c_a\,\tilde\kappa) + k_t\,(1 + c_b\,\tilde\kappa)\,S^{h}\right],
\qquad
\tilde\kappa = \frac{\kappa}{1 + \kappa/\kappa_s},
\qquad
\kappa = \max\!\left(\nabla^2 z,\ 0\right)
```

$`\tilde\kappa`$ tends to $`\kappa`$ for $`\kappa \ll \kappa_s`$ and to $`\kappa_s`$ for $`\kappa \gg \kappa_s`$, so the
amplification never exceeds $`1 + c_a\kappa_s`$. The detached sediment is not transported but leaves the system.

**Curvature of the parabolic trough.** The curvature is evaluated with the 9-point Laplacian.

```math
\kappa_c = \sum_{k=1}^{8} w_k\,(z_k - z_c),
\qquad
w_a = \frac{1-d}{\Delta^2} = \frac{2}{3}\ \mathrm{m^{-2}},
\qquad
w_d = \frac{d}{2\Delta^2} = \frac{1}{6}\ \mathrm{m^{-2}}
```

For $`z = a\,y'^2`$, the differences to the north and south neighbours sum to $`2a\Delta^2`$, those to the four diagonal
neighbours sum to $`4a\Delta^2`$, and those to the east and west are 0. The 9-point stencil is exact for a quadratic, and

```math
\kappa = w_a\,(2a) + w_d\,(4a) = 2a = 0.1\ \mathrm{m^{-1}}
```

holds in every cell. The erosion is uniform in the interior, so the curvature of the terrain does not change in time.

**Analytical erosion depth.** With the rill term off ($`k_t = 0`$) the erosion rate is constant, and the erosion depth
for porosity $`\lambda = 0`$ is

```math
\Delta z = P\,k_r\,\Phi_A\,T_{geo},
\qquad
\Phi_A = 1 + c_a\,\frac{\kappa}{1 + \kappa/\kappa_s} = 1 + 10 \times \frac{0.1}{1 + 0.1/0.1} = 1.5
```

Since $`P k_r T_{geo}`$ = 8.333e-6 × 0.004 × 18,000 = 0.6 mm, $`\Delta z`$ = 0.9 mm; without saturation
$`\Phi_A = 1 + c_a\kappa = 2.0`$ and the depth is 1.2 mm. The coefficients are chosen so that both are integer multiples
of the printed digit of the output (1e-4 m).

**Boundary rows and edge columns.** A neighbour outside the domain is taken to have the cell's own value, so it adds
nothing (the code comments call this a mirror). In the boundary rows (j = 1, 40) only the three inward neighbours remain,
and their difference is $`a(2y'+1)`$ = −1.9 m (j = 1, $`y'`$ = −19.5 m; the same for j = 40), so

```math
\kappa_{row} = \max\!\left[(w_a + 2w_d)\,a\,(2y'+1),\ 0\right] = 0,
\qquad
\Delta z_{row} = P\,k_r\,T_{geo} = 0.6\ \mathrm{mm}
```

In the edge columns of the interior rows (i = 1, 20) the two diagonal neighbours outside the domain drop out:

```math
\kappa_{edge} = w_a\,(2a) + w_d\,(2a) = \frac{5a}{3} = 0.0833\ \mathrm{m^{-1}},
\qquad
\Phi_A = 1.4545,
\qquad
\Delta z_{edge} = 0.873\ \mathrm{mm}
```

The 9-point creep reassigns the diagonal shares blocked by a wall to the axis edges (developer.md §96), but the
9-point curvature does not.

| Symbol | Meaning | Unit |
|---|---|---|
| $`P`$ | rainfall intensity reaching the surface (30 mm/h = 8.333e-6) | m/s |
| $`k_r,\ k_t`$ | raindrop erosion coefficient (`spl_kr`), rill erosion coefficient (`spl_kt`) | − |
| $`c_a,\ c_b`$ | hollow amplification lengths of the raindrop and rill terms (`spl_ca`, `spl_cb`) | m |
| $`\kappa,\ \tilde\kappa`$ | curvature (positive when concave), effective curvature | 1/m |
| $`\kappa_s`$ | saturation curvature (`spl_ksat`) | 1/m |
| $`\Phi_A`$ | amplification of the raindrop term $`1 + c_a\tilde\kappa`$ | − |
| $`a,\ y'`$ | coefficient of the parabola, distance from the trough axis | 1/m, m |
| $`w_a,\ w_d,\ d`$ | 9-point axis and diagonal weights, diagonal share (`spl_diagratio`) | 1/m², 1/m², − |
| $`T_{geo}`$ | landform time (run time × `morfac`) | s |
| $`\lambda`$ | porosity (`fluv_porosity`) | − |

## Pass criteria

1. **Analytical solution** (`Check_analytic.py`; ./Run.sh and ./Run_MPI.sh run it after the regression): PASS if every
   cell of the interior rows (j = 2–39, i = 1–20) satisfies

   $`\max \lvert (s_d^{0} - s_d^{end}) - \Delta z_{th} \rvert \le 10^{-6}`$ m, $`\Delta z_{th} = P k_r \Phi_A T_{geo}`$ = 0.9e-3 m

   $`s_d^{0}`$ and $`s_d^{end}`$ are the soil thicknesses in `result/Sd0000.txt` and `Sd9998.txt`; erosion lowers $`z`$ and
   $`s_d`$ by the same amount. The soil thickness is printed with 4 decimals and the analytical value is an integer
   multiple of that digit, so the check confirms that "the printed value equals 0.9 mm" and does not distinguish
   deviations smaller than ±0.05 mm.
2. **Regression** (./Run.sh): `Compare_ref.sh` compares `result/Log.txt` (water ledger: surface and subsurface storage and
   so on) with `reference/Log.txt`, and passes if every printed value, including column 6 (Runge), is identical (ULP = 0).
   If `result/param.txt` differs from the reference (ignoring comments and spaces) it does not compare and reports SKIP.
   Log.txt does not contain erosion, so erosion is outside this comparison. ./Run_MPI.sh compares with the same serial
   reference at ULP = 0.

## Results

![Results: erosion depth across the trough, amplification vs curvature, and along x enlarged](figs/result.webp)

**Figure 2** (a) Erosion depth across the trough in the middle column (i = 10). The interior rows are at the analytical
0.9 mm and the boundary rows at 0.6 mm without amplification; without saturation the depth would be 1.2 mm (dashed).
(b) Amplification $`\Phi_A`$ against curvature. The computed points are the erosion depth divided by $`P k_r T_{geo}`$ and
lie on the saturation curve. The open diamond is the theoretical value of the edge columns. (c) Along x in the middle row
(j = 20), enlarged. The grey band is the print rounding (±0.05 mm) and the thin dark band is the tolerance (±1e-6 m). The
theoretical value of the edge columns, 0.873 mm, lies inside the rounding band and prints as 0.9 mm.

| Quantity | Computed | Theory |
|---|---:|---:|
| Erosion depth of the interior rows (printed values of 760 cells) | 0.9000 mm in every cell | 0.9 mm |
| Maximum difference in `Check_analytic.py` | 3.211e-16 m (PASS) | ≤ 1e-6 m |
| Erosion depth of the boundary rows (printed values of 40 cells) | 0.6000 mm | 0.6 mm (κ = 0) |
| Erosion depth without saturation | − | 1.2 mm |
| Exported sediment (`splash exported sediment volume` on screen at the end) | 0.70594 m³ | 0.705936 m³ (replica below) |
| Regression (Log.txt) | identical (PASS) | − |

- The printed values of the interior rows equal 0.9 mm in every cell, 0.3 mm away from the 1.2 mm without saturation, so
  the effect of the saturating form is clearly distinguished. The maximum difference of 3.211e-16 m is the floating-point
  representation difference between the printed value and 0.9e-3, not a measure of the accuracy of the computation.
- The unrounded erosion depth of the edge columns is 0.873 mm (Figure 2 (b), (c)). The exported sediment, 0.70594 m³, is
  0.29 % less than the 0.708 m³ it would be if every cell of the interior rows were at 0.9 mm (760 × 0.9 mm + 40 × 0.6 mm
  on 1 m² cells), and the difference is this edge-column share. As a check not included in Run.sh, a numpy replica of the
  same equations gives an exported volume of 0.705936 m³, matching the screen, and the same replica with the 5-point
  stencil (`spl_diagratio = 0`) gives 0.708009 m³, matching the 5-point value of 0.70801 m³ recorded in developer.md §96.
- In the same replica, rows 2 and 39 erode by 0.90022 mm (+0.22 μm above the analytical value). The boundary row erodes
  more slowly and the curvature of row 2 increases slightly; the amount is far below the printed digit.
- The regression's Log.txt is the storage ledger: all of the 30 mm/h rain infiltrates, subsurface storage grows by 5 mm
  every 10 minutes and surface storage stays 0 (confirming the no-surface-flow premise).

## Limitations

- The check works at the printed digit, so it does not catch deviations smaller than ±0.05 mm (5.6 % of the analytical
  value). The −3.0 % of the edge columns is within that width.
- The regression compares only the water ledger. Erosion is checked only by `Check_analytic.py` (check 1).
- Only one point of the raindrop-term amplification is checked, with constant curvature and $`\kappa = \kappa_s`$. This
  case does not check the saturation of the rill-term amplification $`c_b`$, the approach to the limit
  $`1 + c_a\kappa_s`$ for $`\kappa \gg \kappa_s`$, curvature that changes with the terrain, or that saturation leaves the
  selection of valley spacing (linear stage) unchanged.
- The 9-point curvature gives zero weight to diagonal neighbours at the domain edge and next to invalid cells, so even a
  hollow that is uniform along the edge gets 5/6 of its curvature there (with 5 points the curvature of terrain uniform
  along the edge is unchanged).
- The detached sediment only leaves the system; deposition is not represented. A worked example using saturation is
  [examples/mesa](../../../examples/mesa/en/README.md) (keeps the bench at the foot of the cliff).

## How to run

```bash
make
./Run.sh                   # about 1 s of CPU on one thread; compares Log.txt with the reference, then with the analytical solution
./Run_MPI.sh 2             # MPI; compares with the serial reference at ULP = 0, then with the analytical solution
python3 Check_analytic.py  # reruns only the comparison with the analytical solution
python3 Fig.py             # figs/setup.webp, result.webp (argument en: English version in en/figs/)
```

./Run.sh and ./Run_MPI.sh run `Check_analytic.py` after the Log.txt regression passes, and it prints PASS/FAIL. If
either fails, the exit code is nonzero (when the regression fails, or cannot be made because param.txt differs from the
reference, the comparison with the analytical solution is not run).

| File | Contents |
|---|---|
| `param.txt` | run settings (terrain from the user routine `parabolic_trough`) |
| `Run.sh` / `Run_MPI.sh` | run, regression (ULP = 0, all columns), comparison with the analytical solution |
| `Check_analytic.py` | compares the erosion depth of the interior rows with the analytical solution |
| `Fig.py` | draws Figures 1 and 2 |
| `result/Sd0000.txt`, `Sd9998.txt` | initial and final soil thickness (the difference is the erosion depth) |
| `result/Z0000.txt`, `Z9998.txt` | initial and final ground elevation |
| `result/Log.txt` | water ledger (compared in the regression) |
| `reference/Log.txt` | regression reference |

## Related documents

- [Sediment and landform change: dry-slope erosion](../../../docs/en/users_guide/geomorph.md#dry-slope-erosion-f_splash)
  (table of `spl_ksat` and others), [explanation §6](../../../docs/en/users_guide/sediment.md#6-dry-slope-erosion-f_splash)
- developer.md §48.6 (saturating amplification), §96 (9-point curvature) (in Japanese)
- [test/splash](../../splash/en/README.md) (analytical verification without amplification),
  [test/splashstrata](../../splashstrata/en/README.md) (horizontal strata),
  [test/splashlc](../../splashlc/en/README.md) (valley wavelength selection),
  [test/stencil9](../../stencil9/en/README.md) (isotropy of the 9-point stencil)
- Example: [examples/mesa](../../../examples/mesa/en/README.md)

## References

The erosion law tested here is ENCflow's own formulation, not an equation from the literature. The 9-point diagonal share
$`d = 1/3`$ is the value at which the leading discretisation error is isotropic[^patra06].

[^patra06]: Patra, M. and Karttunen, M. (2006): Stencils with isotropic discretization error for differential operators. *Numer. Methods Partial Differ. Equ.*, 22(4), 936–953. doi:10.1002/num.20129
