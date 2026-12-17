# test/splash — Dry-slope erosion f_splash on a slope without surface flow, compared with the analytical form

> English mirror of test/splash/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case compares dry-slope erosion (`f_splash`; rain-splash erosion and sub-grid rill erosion), which acts only on
cells without surface water, with its analytical form when the concavity amplification is switched off. Rain of
30 mm/h falls on a slope with a slope break, and an infiltration capacity of 72 mm/h lets all of it soak in, so only
f_splash erodes. The equations are in [Sediment transport](../../../docs/en/users_guide/sediment.md) §6.

Pass or fail of `Run.sh` is decided by a regression test that compares Log.txt (the water ledger) with the reference and
by `Check_splash.py`, which compares the erosion depth of every cell with a 1-D recomputation that re-evaluates the slope
at each morphology update. The erosion depth agrees with the recomputation within 0.05 mm, the rounding of the printed
output (0.1 mm steps): 1.5 mm in the slope interior, 1.0 mm in the slope-break column (recomputation 0.974 mm) and 0.5 mm
in the flat part (recomputation 0.450 mm; exactly on a rounding boundary, so the difference is the full 0.05 mm of the
tolerance). The exported volume printed on the terminal at the end, 0.64168 m³, agrees to the 5 printed digits with the
prediction of the same recomputation, 0.641684 m³ (the exported volume is not checked).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: section, plan, slope around the slope break](figs/setup.webp)

**Figure 1** Setup. (a) Section along one row (all 12 rows are the same). A slope with gradient 0.4 meets the flat part
at x = 30 m. The lines at the top show how the columns are grouped by the slope S, and the dashed line is the base of the
soil layer. (b) Plan. (c) Cells around the slope break. The arrows show the steepest descent, and the two rows at the
bottom are S of each column and the analytical erosion depth.

| Item | Value |
|---|---|
| Domain and grid | 50 m × 12 m (50 × 12 cells, Δx = 1 m) |
| Ground | `slope_break`: z = 0.4 (30 − x) for x < 30 m and z = 0 for x ≥ 30 m; all 12 rows are the same |
| Rain | 30 mm/h, uniform over the domain, from t = 0 |
| Infiltration | Green-Ampt (`gw_ksv_mmh = 72`; the capillary pressure head `gw_psif` is the default 0, so the capacity is a constant 72 mm/h) |
| Soil | sd₀ = 5 m, porosity λ = 0 (`fluv_porosity = 0`) |
| Dry-slope erosion | `spl_kr = 0.003`, `spl_kt = 0.0175`, `spl_h = 1`, `spl_ca = spl_cb = 0` (no concavity amplification), slope by steepest descent (`spl_sgrad = 1`, default) |
| Time | 1 h with dt = 1 s; the morphology is updated every 10 s (`dt_geomorph`) × morfac 5, so T_geo = 18,000 s |
| Output | Z, Sd and H at 0 s and 1 h (printed in steps of 1e-4 m), Log.txt every 10 minutes |

## Theory

**Erosion law.** Dry-slope erosion acts on dry ($`h \le d_d`$) cells outside channels, only while rain falls.

```math
E = P\left[k_r\,(1 + c_a\,\kappa) + k_t\,(1 + c_b\,\kappa)\,S^{h}\right]
```

The first term is rain splash; the second is slope-dependent erosion by grain aggregates rolled by raindrops
[^trottet25] and by sub-grid rills. This erosion law is a formulation of ENCflow's own and is not published as a paper.
There is no water to carry the detached sediment, so it is exported out of the domain, and $`z`$ and $`s_d`$ are lowered
by the same amount. The exported volume is accumulated in a ledger and printed at the end.

**Analytical form.** With the concavity amplification switched off ($`c_a = c_b = 0`$) and $`h = 1`$, the erosion depth
while the slope does not change is

```math
\Delta z = \frac{P\,(k_r + k_t\,S)\,T_{\mathrm{geo}}}{1 - \lambda},
\qquad
T_{\mathrm{geo}} = t_{\mathrm{end}} \times \mathrm{morfac}
```

The slope $`S`$ is the steepest descent, the largest downhill gradient to the 8 neighbours (uphill neighbours and
neighbours outside the domain are not counted).

```math
S_i = \max_k \frac{\max(z_i - z_k,\ 0)}{d_k}
```

$`d_k`$ is the distance to the neighbour ($`\Delta`$ or $`\sqrt{2}\,\Delta`$). All rows have the same section, so the
diagonal drop is $`1/\sqrt{2}`$ of the drop to the east neighbour, and $`S`$ is the drop to the east neighbour. The
columns fall into three groups (Figure 1 (c)).

| Columns | x | S | Analytical Δz |
|---|---|---:|---:|
| slope interior (29 columns, including the top column) | 0.5–28.5 m | 0.4 | 1.500 mm |
| slope-break column | 29.5 m | 0.2 | 0.975 mm |
| flat part (20 columns) | 30.5–49.5 m | 0 | 0.450 mm |

The values follow from $`P`$ = 30 mm/h = 8.33e-6 m/s and $`T_{\mathrm{geo}}`$ = 3,600 s × 5 = 18,000 s.

**Exported volume.** The exported volume is $`V = (1 - \lambda)\sum \Delta z\,\Delta x^2`$; with the initial slopes it
is 12 × (29 × 1.5 + 0.975 + 20 × 0.45) mm × 1 m² = 0.641700 m³. In fact the slope of two columns changes slightly during
the run. The slope interior is lowered uniformly by 1.5 mm, so S stays 0.4, but the column at x = 28.5 m has an east
neighbour (the slope-break column) that is lowered by only 0.975 mm, so its S decreases a little, and the slope-break
column also has an east neighbour (the flat part) lowered by only 0.45 mm, so its S decreases a little. Re-evaluating the
slope at each of the 360 morphology updates gives erosion depths of 1.4993 mm and 0.9743 mm in these two columns and an
exported volume of 0.641684 m³ (the 1-D recomputation of `Check_splash.py`, which `Fig.py` also uses). The difference is
0.7 µm, smaller than the printing of the output.

**Water ledger.** All rain soaks in, so the storage in the ground is the cumulative rain
$`S_{\mathrm{grnd}} = P\,t`$ (5 mm in 10 minutes, 30 mm in 1 h), and the storage on the surface and the largest depth
are 0. Log.txt lists this water ledger.

| Symbol | Meaning | Unit |
|---|---|---|
| $`E`$ | erosion rate (volume of solids) | m/s |
| $`P`$ | intensity of the rain reaching the ground | m/s |
| $`k_r`$, $`k_t`$ | coefficients of rain-splash and rill erosion (`spl_kr`, `spl_kt`) | — |
| $`c_a`$, $`c_b`$ | lengths of the concavity amplification (`spl_ca`, `spl_cb`; 0 here) | m |
| $`\kappa`$ | curvature, positive where concave, $`\max(\nabla^2 z, 0)`$ | 1/m |
| $`S`$, $`h`$ | slope (steepest descent) and its exponent (`spl_h`) | —, — |
| $`\lambda`$ | porosity (`fluv_porosity`) | — |
| $`T_{\mathrm{geo}}`$ | morphological time (run time × morfac) | s |
| $`\Delta z`$ | erosion depth (Sd0000 − Sd9998) | m |
| $`V`$ | exported volume (volume of solids) | m³ |
| $`d_d`$ | depth below which a cell counts as dry (`dd`; default 1 mm) | m |

## Pass criteria

After the run, `Run.sh` (`../Scripts/Run_case.sh`) compares `result/Log.txt` with `reference/Log.txt` using
`Compare_ref.sh`. Every number in every row is compared in units of the quantum $`q`$, the last printed digit, and the
case passes when the difference is 0 quanta (ULP = 0). All columns are compared, including column 6 (the Runge column,
the share of recomputed edges), and if `param.txt` differs from `reference/param.txt` the comparison stops as
impossible.

```math
\mathrm{round}\!\left(\frac{\lvert a - a_{\mathrm{ref}} \rvert}{q}\right) \le \mathrm{ULP} = 0
```

Log.txt holds only the water ledger (`S_surf`, `S_grnd`, `S_total`, `ex_flux`, `Cn_max`, `h_max`, `V_max`) and the
Runge column. This regression test confirms the premise that no surface water appears and that the run completes.

When the regression test passes, `Run.sh` goes on to run `Check_splash.py` (if the regression test fails, it stops with
that exit code). `Check_splash.py` compares the erosion depth $`\Delta z`$ = Sd0000 − Sd9998 and the lowering of the ground
Z0000 − Z9998 of all 600 cells with the 1-D recomputation $`\Delta z_{\mathrm{1D}}`$ that re-evaluates the slope at each
morphology update, and passes when, over all cells,

```math
\max \left\lvert \Delta z - \Delta z_{\mathrm{1D}} \right\rvert \le 0.05\ \mathrm{mm} + 10^{-9}\ \mathrm{m}
```

The 0.05 mm is the rounding of the printed Sd and Z (steps of 1e-4 m; half a quantum). The initial Sd (sd₀ = 5 m) and Z
(multiples of 0.2 m) are not rounded by the printing, so the error of the difference is a single rounding of the output
after 1 h (the check also confirms that Sd0000 and Z0000 match sd₀ and the initial ground to 1e-9 m). The 1e-9 m is a
margin for subtracting values read from text. All rows have the same section, so the north and south neighbours give no
drop, and a diagonal drop is $`1/\sqrt{2}`$ times the drop to the east or west neighbour and does not count. The slope is
decided by the east and west neighbours alone, and the 1-D recomputation holds for every cell, including the boundary
rows and columns. The exported volume is not checked; the check only prints its prediction (the value at the end of the
run goes to standard error only).

## Results

![Results: erosion depth along x, its distribution, water ledger](figs/splash.webp)

**Figure 2** After 1 h. (a) Erosion depth along x (row mean of the difference of the printed Sd). The dashed line is the
analytical form (slope from the initial ground), the grey band is the judged range (the 1-D recomputation ±0.05 mm, the
rounding of the printed output), and the largest difference of the check is written at the left. (b) Distribution of the
erosion depth. (c) Water ledger in Log.txt; the dashed line is the cumulative rain.

| Quantity | Computed | Theory | Check |
|---|---:|---:|---|
| Log.txt (water ledger) | prints the same as the reference | $`S_{\mathrm{grnd}} = P\,t`$; storage on the surface and largest depth 0 | pass |
| Δz in the slope interior (29 columns) | 1.5 mm | 1.500 mm (the recomputation gives 1.4993 mm only in the column at x = 28.5 m) | difference from the recomputation 0.0007 mm or less |
| Δz in the slope-break column | 1.0 mm | 0.975 mm (recomputation 0.9743 mm) | difference from the recomputation 0.0257 mm |
| Δz in the flat part (20 columns) | 0.5 mm | 0.450 mm (the recomputation is the same) | difference from the recomputation 0.0500 mm (on a rounding boundary) |
| largest difference of Check_splash.py (all 600 cells, Sd and Z) | 0.0500 mm | — | pass at 0.05 mm + 1e-9 m or less |
| largest difference between rows | 0.0 mm | 0 | included in the largest difference above |
| exported volume (solids) | 0.64168 m³ | 0.641700 m³ (initial slope), 0.641684 m³ (re-evaluated at each update) | none |

- The computed erosion depths agree with the recomputation rounded to the printed digits (0.1 mm). The 0.45 mm of the
  flat part lies exactly on a rounding boundary and prints as 0.5 mm; the difference is half a quantum (11 % of the
  value), the full tolerance. Summing the printed erosion depths gives 0.654 m³, 1.9 % more than the exported volume.
- The exported volume is what can be compared closely. The line printed on the terminal (standard error) at the end,
  "WARNING: geomorph: splash exported sediment volume = .64168 m3 (solid)", agrees to the 5 printed digits with the
  prediction 0.641684 m³ that re-evaluates the slope at each morphology update. It differs from the sum with the initial
  slopes, 0.641700 m³, by 1.6e-5 m³ (2.5e-5 relative), which is the effect of the two columns whose slope changes during
  the run. This line is kept neither in Log.txt nor in Screen.log.
- The top column of the slope (x = 0.5 m) also has S = 0.4 from the drop to its east neighbour, and erodes by the same
  1.5 mm as the interior. The erosion depths of the 12 rows are the same to the printed digits.
- A pass of `Check_splash.py` means that the computed erosion depth agrees with the recomputation within one quantum
  (0.1 mm: the 0.05 mm rounding of the print plus the 0.05 mm tolerance). A deviation of 0.05–0.1 mm can be missed,
  depending on where the value falls between rounding steps. A run with the slope by central differences
  (`spl_sgrad = 0`, the old behaviour) fails in the top column (difference 0.5 mm), the slope-break column (0.23 mm) and
  the first column of the flat part (0.25 mm). The exported volume of that run is 0.64170 m³, differing from the steepest
  descent only by 2 in the fifth printed digit.
- [test/splashstrata](../../splashstrata/en/README.md) chooses coefficients so that the erosion depth is an integer multiple
  of the printed digit and compares it with the analytical form to 1e-6 m (on the same slope).

## Limitations

- The erosion depth is checked only to the printed digit, and a deviation from the recomputation smaller than one quantum
  (0.1 mm) can be missed (7 % of the slope interior, 22 % of the flat part; no state.dat is saved). The exported volume
  is not checked. The porosity is λ = 0, so an error in the treatment of $`1/(1 - \lambda)`$ is not caught.
- The concavity amplification (`spl_ca`, `spl_cb`), the correlation length of the curvature `spl_lc`, the saturation of
  the amplification `spl_ksat`, the horizontal strata `spl_strata`, the base level `spl_zbase` and slope exponents
  $`h \ne 1`$ do not act in this case. Valley wavelength selection is covered by
  [test/splashlc](../../splashlc/en/README.md), saturation by [test/splashsat](../../splashsat/en/README.md), strata by
  [test/splashstrata](../../splashstrata/en/README.md), and the 9-point curvature by
  [test/stencil9](../../stencil9/en/README.md).
- All detached sediment leaves the domain and does not settle below the slope. Capacity-based deposition remains to be
  done (developer.md §48.2).
- The coefficients $`k_r`$ and $`k_t`$ are empirical values; this case only checks the implementation of the equations.
  They are not calibrated.
- It does not act on wet cells, whose erosion is handled by `f_wash` ([test/wash](../../wash/en/README.md)). The sharing
  when cells switch between wet and dry is not checked in this case.

## How to run

```
make
./Run.sh            # serial (under 1 s); compares Log.txt with the reference (ULP = 0), then Check_splash.py checks the erosion depth
./Run_MPI.sh 2      # MPI (N ranks, default 2); the same comparison with the reference (ULP = 0) and Check_splash.py
python3 Fig.py      # draws Figures 1 and 2 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

The reference is regenerated with `./Run.sh -u` only after a person has checked the results (absolute rule 1 of
CLAUDE.md). This case runs in the nightly CI (REF_CASES of nightly.yml): serial, MPI with np = 1, 2, 4, and the
bit-identity of a -fcheck=all serial run and np = 2. All of them compare Log.txt and then run Check_splash.py on the erosion
depth (it needs only the Python standard library).

| File | Contents |
|---|---|
| `param.txt` | parameters |
| `Run.sh`, `Run_MPI.sh` | run and comparison with the reference (`../Scripts/Run_case.sh`), then `Check_splash.py` |
| `Check_splash.py` | check of the erosion depth (differences of Sd and Z in all cells against the 1-D recomputation; `Fig.py` also imports the recomputation) |
| `reference/` | `Log.txt` and `param.txt` to compare with, and a record of the build (`env/`) |
| `Fig.py` | Figures 1 and 2 |
| `result/` | results (Z, Sd and H at 0 s and 1 h, `Log.txt`) |

## Related documents

- [Sediment transport](../../../docs/en/users_guide/sediment.md) §6 — equations of dry-slope erosion, selection of the valley spacing, default coefficients
- "Dry-slope erosion (f_splash)" in [Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md) — parameters `f_splash` and `spl_*`
- developer.md §48 (implementation and verification) and §48.4 (steepest-descent slope), docs/splash_plan.md (design and remaining work) (in Japanese)
- [test/splashslide](../../splashslide/en/README.md) (contrast of a consolidated and an unconsolidated cliff), [examples/badland](../../../examples/badland/en/README.md) (schematic experiment of valley formation)

## References

[^trottet25]: Trottet, B., Noto, D., Jerolmack, D. J. and Ulloa, H. N. (2025): Sandball genesis from raindrops. *Proc. Natl. Acad. Sci. USA*, 122(52), e2519392122. (grain aggregates rolled by raindrops)
