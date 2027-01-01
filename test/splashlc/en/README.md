# test/splashlc — Wavelength selection of valleys by the curvature correlation length spl_lc

> English mirror of test/splashlc/README.md. The Japanese file is the master copy.

[日本語](../README.md)

In dry-slope erosion f_splash, the concave-landform feedback makes shorter disturbances grow faster when the curvature κ is
taken from the grid Laplacian, so the valley spacing sticks to the grid spacing. `spl_lc` takes κ from the terrain smoothed
over a correlation length ℓ and moves the maximum of the growth rate to a wavelength of ≈ 4.4ℓ. This case superposes
disturbances of 4 m and 20 m wavelength on a cliff edge and checks that with grid κ (configuration g) the 4 m amplitude
grows ×6.91, faster than 20 m (×1.97), while with ℓ = 2 m (configuration l) 20 m grows ×2.59 and 4 m shrinks to ×0.67.
The formulas and their use are in the user's guide,
[dry-slope erosion](../../../docs/en/users_guide/geomorph.md#dry-slope-erosion-f_splash) and
[its explanation](../../../docs/en/users_guide/sediment.md#6-dry-slope-erosion-f_splash).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plateau, cliff and sea, and the two-wavelength perturbation of the cliff edge](figs/setup.webp)

**Figure 1** Setup. (a) Plan (initial z). A plateau 15 m high drops to the sea along a cliff of gradient 1.5 (56°). Cells
with z ≤ 0 are the sea mask (sw = 1). Pale yellow is the plateau interior of criterion 3 (x ≤ 12 m); between the blue
dashed lines is the initial cliff-face band (the columns where Check_select.py measures amplitudes). (b) Longitudinal
section along the row y = 19.5 m. All rain infiltrates, and the depth stays 0. (c) The perturbation of the cliff-edge
position $`x_e(y)`$.

| Item | Value |
|---|---|
| Domain, grid | 50 m × 40 m, 50 × 40 cells (Δx = 1 m). Run.sh builds the terrain with `make_terrain.py` (`z.txt`, `sw.txt`) |
| Terrain | plateau z = 15 m. Seaward of the cliff edge $`x_e(y) = 20 + 0.3\sin(2\pi y/4) + 0.3\sin(2\pi y/20)`$ m, $`z = \max(15 - 1.5(x - x_e),\ 0)`$. z ≤ 0 is the sea mask |
| Soil | `sd0 = 30` m, porosity 0.4 (default of `fluv_porosity`) |
| Rain, infiltration | uniform 10 mm/h. With a Green-Ampt saturated conductivity of 36 mm/h all rain infiltrates and h = 0 |
| Dry erosion | `spl_kr = 0.0002`, `spl_kt = 0.05`, `spl_cb = 32` m, `spl_h = 1.5`, `spl_dzmax = 0.2` m, `spl_zbase = 0` (sea level as the base level). `spl_ca = 0`, `spl_ksat = 0`, 9-point curvature and steepest-descent slope are defaults. No creep |
| Time | dt = 2 s, landform update every 10 s, `morfac = 500` |

| Configuration | File | `spl_lc` | Run time | Landform time $`T_{geo}`$ | Output |
|---|---|---|---|---|---|
| g | `param_g.txt` | 0 (grid κ) | 30 min | 9 × 10⁵ s | `result_g/`, `save_g/` |
| l | `param_l.txt` | 2 m (16 smoothing passes) | 1 hour | 1.8 × 10⁶ s | `result_l/`, `save_l/` |

Configuration g runs half as long because with grid κ a grid-scale erosion front reaches the plateau within one hour
(comment in `param_g.txt`).

## Theory

**Erosion rate.** The erosion rate of dry-slope erosion (ENCflow's own formulation; here `spl_ca = 0` and no saturation)
is

```math
E = P\left[k_r + k_t\,(1 + c_b\,\kappa)\,S^{h}\right],
\qquad
\kappa = \max\left(\nabla^2 z_\ell,\ 0\right),
\qquad
\Delta z = -\frac{E\,\Delta t_{geo}}{1 - \lambda_p}
```

$`S`$ is the steepest-descent slope to the 8 neighbours, taken from the unsmoothed $`z`$. Detached sediment leaves the
system. The erosion depth of one update is capped at `spl_dzmax`, and nothing below `spl_zbase` is eroded.

**Smoothing.** $`z_\ell`$ is $`z`$ after $`N`$ passes of 9-point Laplacian diffusion $`z \leftarrow z + \tau\,\nabla^2 z`$
($`z`$ itself for $`\ell = 0`$), with $`N = \mathrm{round}(4(\ell/\Delta)^2)`$ (at least 1) and
$`\tau = \min(\ell^2/(2N),\ \Delta^2/8)`$ (N = 16 and τ = 0.125 m² for ℓ = 2 m). For a mode of wavenumber $`k`$ that varies
only in y, the 9-point symbol is $`2(1-\cos k\Delta)/\Delta^2`$, so the transfer of the smoothing is

```math
T_N(k) = \left[1 - \frac{2\tau}{\Delta^2}\left(1 - \cos k\Delta\right)\right]^{N}
\;\longrightarrow\; e^{-\ell^2 k^2/2}\quad(\Delta \to 0)
```

**Linear growth rate.** The growth rate of a small disturbance of the cliff edge is the formula of the user's guide
explanation,

```math
\sigma(k) = D_a\,k^2\,e^{-\ell^2 k^2/2},
\qquad
D_a = P\,k_t\,c_b\,S^{h}
```

Without smoothing ($`\ell = 0`$) larger wavenumbers grow faster (the infinite-wavenumber problem of Smith and
Bretherton[^smith72]). Smoothing creates a maximum at $`\lambda^* = 2\pi\ell/\sqrt{2} \approx 4.4\,\ell`$; unlike the theory
of Perron et al.[^perron09], where the ratio of amplification to diffusion sets the spacing, here the smoothing scale itself
sets it. On the grid, $`k^2`$ is replaced by $`2(1-\cos k\Delta)/\Delta^2`$ and $`e^{-\ell^2 k^2/2}`$ by $`T_N(k)`$
(Figure 2 (c)).

| $`\sigma/D_a`$ (1/m²) | λ₁ = 4 m | λ₂ = 20 m | Ratio σ(λ₁)/σ(λ₂) |
|---|---:|---:|---:|
| grid κ (ℓ = 0) | 2.000 | 0.0979 | 20.4 |
| ℓ = 2 m, 16 smoothing passes | 0.0200 | 0.0804 | 0.249 |
| ℓ = 2 m, continuous Gaussian kernel | 0.0177 | 0.0810 | 0.219 |

With grid κ, 4 m grows 20 times as fast as 20 m; with ℓ = 2 m the order is reversed. The transfer of the smoothing is
0.0100 at 4 m (continuous 0.0072) and 0.821 at 20 m (continuous 0.821), and the maximum is at 8.97 m discrete and 8.89 m
continuous (same formulas as Fig.py; derived values).

**Uniform lowering of the plateau.** On the plateau $`S = 0`$ and $`\kappa = 0`$, so only the raindrop term acts and the
plateau lowers uniformly by $`\Delta z = P\,k_r\,T_{geo}/(1-\lambda_p)`$ = 0.83 mm (configuration g) and 1.67 mm
(configuration l).

| Symbol | Meaning | Unit |
|---|---|---|
| $`E,\ P`$ | erosion rate (solids), rainfall intensity | m/s |
| $`k_r,\ k_t`$ | coefficients of the raindrop and rill terms (`spl_kr`, `spl_kt`) | − |
| $`c_b`$ | concave amplification length of the rill term (`spl_cb`) | m |
| $`S,\ h`$ | steepest-descent slope, its exponent (`spl_h`) | − |
| $`\kappa,\ z_\ell`$ | curvature (positive when concave), smoothed ground elevation | 1/m, m |
| $`\ell,\ N,\ \tau`$ | correlation length (`spl_lc`), number of smoothing passes, coefficient of one pass | m, −, m² |
| $`k,\ \lambda`$ | wavenumber of the disturbance in y, wavelength $`2\pi/k`$ | 1/m, m |
| $`\sigma,\ D_a`$ | growth rate of the disturbance, amplification coefficient | 1/s, m²/s |
| $`\lambda_p`$ | porosity (`fluv_porosity`) | − |
| $`\Delta t_{geo},\ T_{geo}`$ | time of one landform update, landform time (tt × morfac) | s |

## Pass criteria

After running both configurations, ./Run.sh calls `Check_select.py` and exits with 0 if all four items below pass.

For each column of the cliff-face band (columns whose mean z is 0.5 m < z̄ < 14.5 m, selected separately for the initial
and final states), the discrete Fourier transform in y of z minus its mean is taken, and the amplitude of wavelength λ,
$`A_\lambda = 2\lvert \hat z_k \rvert / n_y`$ ($`k = n_y\Delta/\lambda`$, $`n_y = 40`$), is averaged over the columns. The
growth ratio is $`G_\lambda = A_\lambda(\mathrm{final}) / A_\lambda(\mathrm{init})`$, with `Z0000.txt` as the initial and
`Z9998.txt` as the final state.

1. **Grid κ (configuration g)**: $`G_4 > G_{20}`$
2. **ℓ = 2 m (configuration l)**: $`G_{20} \ge 1.5`$, $`G_4 \le 1.5`$, $`G_{20} \ge 3\,G_4`$
3. **Plateau interior (both)**: $`\lvert z - z_0 \rvert < 0.05`$ m in every cell with x ≤ 12 m
4. **Base level (both)**: $`z \ge 0`$ in every cell (including the sea-mask cells)

There is no comparison with a reference (Compare_ref.sh).

## Results

![Results: final terrain, theoretical growth rate, cliff-band spectra and growth ratios](figs/splashlc.webp)

**Figure 2** (a)(b) Final terrain (x = 10–40 m; light blue is the sea mask). (c) Linear growth rate $`\sigma/D_a`$ (theory,
modes in y). (d)(e) Spectra of the cliff-face band. Open circles are the two initial components; all other initial
components are 0.0005 m or less. (f) The growth ratios used in the check and the threshold 1.5 of configuration l.

| Quantity | Configuration g (grid κ, 30 min) | Configuration l (ℓ = 2 m, 1 hour) |
|---|---:|---:|
| Cliff-face band columns (initial → final) | 10 columns x = 20.5–29.5 m → 10 columns 19.5–28.5 m | same 10 columns → 8 columns 20.5–27.5 m |
| Amplitude $`A_4`$ (initial → final) | 0.450 → 3.109 m | 0.450 → 0.301 m |
| Amplitude $`A_{20}`$ (initial → final) | 0.450 → 0.885 m | 0.450 → 1.166 m |
| Growth ratios $`G_4`$, $`G_{20}`$ | ×6.91, ×1.97 (criterion 1: PASS) | ×0.67, ×2.59 (criterion 2: 2.59 ≥ 3 × 0.67 = 2.01, PASS) |
| Largest change in the plateau interior (criterion 3) | 0.0008 m (PASS) | 0.0017 m (PASS) |
| Lowest z (criterion 4) | 0.000 m (PASS) | 0.000 m (PASS) |
| Sediment leaving the system (solids, screen) | 1129.47586 m³ | 621.20538 m³ |
| `spl_dzmax` cap (screen) | 2408 times in total | none |

- In configuration g, incisions at 4 m spacing cut into the cliff face. In the column x = 21.5 m there are 10 minima in y
  over 40 m, and z ranges from 0.16 to 8.54 m. Components of short, unseeded wavelengths (2–3.6 m) also grow from 0.0005 m
  or less to 0.2–0.6 m (grid κ amplifies every short wavelength). The `spl_dzmax` cap acts 2408 times in total, so the
  fastest growth is held down by the cap; the value ×6.91 also depends on `spl_dzmax` (derived values and screen values).
- In configuration l, the cliff edge (the z = 7.5 m contour) retreats most at y ≈ 15 m (x = 21.5 m) and y ≈ 31–37 m
  (x = 22.5 m) and least at y ≈ 25 m (x = 24.5 m). The two embayments that grow are where the initial 20 m component was
  set back landward (y = 15 and 35 m). Components of 3.6 m and shorter stay below 0.04 m (derived values).
- By linear theory the 4 m component of configuration l should grow slowly (a quarter of the rate of 20 m), but in the
  computation it shrinks to ×0.67. A likely reason is that higher cells have larger steepest-descent slopes and erode more
  readily (the same mechanism as the decay of checkerboards in developer.md §48.4), but this case does not separate it.
  The $`G_4 \le 1.5`$ of criterion 2 accepts both growth and decay.
- Unseeded components of 10 m and 13.3 m also grow to 0.34 m and 0.25 m in configuration l. From the initial 0.0005 m,
  linear growth alone cannot reach this size; it is likely a nonlinear interaction of the two disturbances (derived values).
- The plateau interior lowers uniformly by 0.0008 m (g) and 0.0017 m (l), matching the theoretical 0.83 mm and 1.67 mm to
  the printed digits (1e-4 m). The lowest value 0.000 m of criterion 4 is that of the sea-mask cells (which stay at
  z = 0); the lowest land cell is 0.0056 m (g) and 0.0078 m (l) (derived values).
- The sediment leaving the system agrees, within the printed digits, with $`(1-\lambda_p)\sum(z_0 - z)`$ from the Z output,
  1129.46 m³ (g) and 621.22 m³ (l) (derived values).
- The size of the growth is not compared with linear theory. The ratio of the logarithms of the growth ratios of
  configuration g, $`\ln G_4 / \ln G_{20}`$, is 2.86, much smaller than the theoretical ratio of growth rates, 20.4 (finite
  amplitude, the `spl_dzmax` cap and the nonlinearity of the slope power $`S^h`$).
- For the 5-point curvature (`spl_diagratio = 0`), developer.md §48.4 records 4 m ×5.1 and 20 m ×2.6 for configuration g
  and 4 m ×0.67 and 20 m ×2.6 for configuration l (a record outside this case's Run.sh). The order is the same as with
  9 points.

## Limitations

- The check covers only the order and thresholds of the growth ratios of the two seeded wavelengths. The wavelength of the
  maximum, λ* ≈ 4.4ℓ, itself is not checked (with a period of 40 m only wavelengths 40/n m can be chosen). Valley spacing
  from white noise is examined in [examples/badland](../../../examples/badland/en/README.md).
- Only one grid, ℓ/Δx = 2, is used. The guideline for a grid-independent spacing is ℓ/Δx ≥ 2, and the growth speed after
  the valleys deepen depends on the grid (user's guide).
- The growth ratios of configuration g are affected by the `spl_dzmax` cap. Values without the cap or with another cap are
  not examined.
- MPI (./Run_MPI.sh) runs both configurations on N ranks and applies the same check and a byte comparison with the serial
  `save_*_serial/state.dat`. When the serial save is missing, the comparison is skipped with a WARNING. developer.md §48.3 and
  §48.4 record that with the configuration of that time (5-point curvature) the state.dat of np = 2 and 4 was
  byte-identical to the serial run (the values in this section do not depend on that record).

## How to run

```bash
make
./Run.sh          # terrain generation → configuration g → configuration l → Check_select.py (about 2 s elapsed)
./Run_MPI.sh 2    # MPI (N ranks): the same check and a byte comparison with the serial state.dat
python3 Fig.py    # figs/setup.webp, splashlc.webp (argument en: English version in en/figs/)
```

`Check_select.py` decides pass/fail, and ./Run.sh exits with 0 when all four items pass. At the end, Run.sh copies
`save_g/` and `save_l/` to `save_g_serial/` and `save_l_serial/` (for the comparison in Run_MPI.sh). Fig.py reads `z.txt`,
`sw.txt` and Z0000 and Z9998 in `result_g/` and `result_l/`, so run it after ./Run.sh.

| File | Contents |
|---|---|
| `make_terrain.py` | builds the initial terrain `z.txt`, `sw.txt` (run every time by Run.sh and Run_MPI.sh) |
| `param_g.txt` / `param_l.txt` | configuration g (grid κ) / configuration l (ℓ = 2 m) |
| `Run.sh` / `Run_MPI.sh` | run and check |
| `Check_select.py` | criteria 1–4 |
| `Fig.py` | draws Figures 1 and 2 |
| `result_g/`, `result_l/` | terrain and soil output (Z0000 initial, Z9998 final) and `Log.txt` |
| `save_g/`, `save_l/` | final state `state.dat` (`_serial` are the copies made by Run.sh) |
| `Screen.log` | screen output of both configurations |

## Related documents

- [Landform change: dry-slope erosion](../../../docs/en/users_guide/geomorph.md#dry-slope-erosion-f_splash) (table of
  `spl_lc`, `spl_zbase`, `spl_dzmax`), [explanation §6](../../../docs/en/users_guide/sediment.md#6-dry-slope-erosion-f_splash)
  (the growth-rate formula)
- developer.md §48.3 (implementation and verification records of `spl_lc` and `spl_zbase`), §48.4 (steepest-descent
  slope), §96 (9-point curvature), docs/splash_plan.md §6.6 (reconsidering how spacing is chosen) (in Japanese)
- [test/splash](../../splash/en/README.md) (analytic solution without amplification),
  [test/splashsat](../../splashsat/en/README.md) (saturation of the amplification),
  [test/stencil9](../../stencil9/en/README.md) (9-point curvature), [test/splashslide](../../splashslide/en/README.md),
  [examples/badland](../../../examples/badland/en/README.md) (valley formation from white noise and its spacing)

## References

The erosion-rate formula and the smoothing of the curvature are ENCflow's own formulation; the growth-rate formula follows
the explanation in the user's guide.

[^smith72]: Smith, T. R. and Bretherton, F. P. (1972): Stability and the conservation of mass in drainage basin evolution. *Water Resour. Res.*, 8, 1506–1529.
[^perron09]: Perron, J. T., Kirchner, J. W. and Dietrich, W. E. (2009): Formation of evenly spaced ridges and valleys. *Nature*, 460, 502–505.
