# test/wetlw — Lateral spreading of the detachment depth of wet erosion, wet_lw

> English mirror of test/wetlw/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A test of the option `wet_lw`, which distributes the detachment depth of wet erosion to the neighbouring cells with a
Gaussian kernel. The closed domain with rain and a bore of [test/wash](../../wash/en/README.md) is run without `wet_lw`
(configuration 0) and with `wet_lw = 3 m` (configuration l). The test checks that the total solid volume is kept in
both, and that in configuration l the grid-scale roughness of the erosion depth and the largest erosion depth become
smaller while the total erosion stays the same. The equations are in
[Sediment transport](../../../docs/en/users_guide/sediment.md) §5.

In configuration l the grid-scale roughness is 0.178 times that of configuration 0 (the limit is below 0.5 times), the
largest erosion depth 0.825 times, and the total erosion 1.002 times. Applying the same kernel afterwards to the erosion
depth of configuration 0 reproduces the erosion depth of configuration l to within 1.8 % of its largest value (a
comparison that is not part of the checks).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, section along the central row, kernel of configuration l](figs/setup.webp)

**Figure 1** Setup. (a) Plan. A closed domain with walls on all sides; a water mound sits at the centre of still water,
and uniform rain falls over the whole domain (the same as test/wash). (b) Section along the central row. A cosine-shaped
water mound 1 m high with a radius of 15 m sits on still water 0.5 m deep. (c) Kernel of configuration l. The share of
the detachment depth of one cell that goes to the surrounding cells, along the central row; the steps are the kernel of
the computation and the dashed line is a Gaussian kernel with standard deviation $`\ell_w`$.

| Item | Value |
|---|---|
| Domain and grid | 101 m × 101 m (101 × 101 cells, Δx = 1 m), flat (z₀ = 0), walls on all sides |
| Initial state | still water 0.5 m + water mound (`wave_hump`; +1 m at the centre, radius 15 m) |
| Rain | 50 mm/h, uniform over the domain, from t = 0 |
| Roughness n | 0.03 |
| Soil | erodible layer sd₀ = 10 m, porosity λ = 0.4 |
| Hillslope erosion | `wash_kr = 0.01`, `wash_kf = 1e-5 m/s`, `wash_tausc = 0.05` (default) |
| Suspended sediment | equilibrium-concentration formula 1 (`susp_esa = 1e-4`, τ*c = 0.05), d = 0.2 mm, β = 1, $`w_f`$ from Rubey's formula |
| morfac | 1 (updated every step) |
| Run time | dt = 0.1 s, 8 s; the last state is checked |

| Configuration | File | `wet_lw` | Checks |
|---|---|---|---|
| 0 | `param_0.txt` | 0 (none; the same as test/wash) | conservation (1)–(3) |
| l | `param_l.txt` | 3 m | conservation (1)–(3), comparison with configuration 0 (1)–(3) |

## Theory

**Positive feedback without a length scale.** Sheet erosion (`f_wash`) and entrainment (`f_suspend`) are both
proportional to the cell value of $`\tau_*`$. When the flow collects into a path one cell wide, only that cell erodes and
collects still more water. This feedback has no length scale, so the width and spacing of gullies are set by the grid
spacing and do not converge under grid refinement ([examples/badland_storm](../../../examples/badland_storm/en/README.md),
result 4).

**Distributing the detachment depth.** With `wet_lw` $`= \ell_w`$, the detachment depth $`e_j`$ evaluated in each cell
(detachment by sheet and rain-splash erosion, and entrainment of suspended sediment) is distributed with a Gaussian
kernel $`K`$ of standard deviation $`\ell_w`$ before it is applied to the bed and the soil layer.

```math
\Delta z_i = \Delta s_{d,i} = -\sum_j K_{ij}\,e_j,
\qquad
K_{ij} \approx \frac{\Delta^2}{2\pi\ell_w^2}\exp\!\left(-\frac{\lvert \mathbf{x}_i - \mathbf{x}_j \rvert^2}{2\ell_w^2}\right)
```

The detached sediment (suspended sediment $`h_s`$) enters the source cell $`j`$. Settling, and the transfer of suspended
sediment back to the bed when a cell dries, are not distributed but applied in that cell. $`\ell_w`$ is the width of a
rill (flow path); taking it as a fixed width independent of the discharge is an approximation of ENCflow's own
(developer.md §84.16).

**Discrete kernel.** The computation repeats a 5-point smoothing (weight $`1 - 4w`$ on the cell itself and $`w`$ on each
of the four neighbours) $`N`$ times. One pass adds $`2w\Delta^2`$ to the variance, so $`N`$ and $`w`$ are chosen so that
$`N`$ passes give $`\ell_w^2`$.

```math
N = \max\!\left(1,\ \mathrm{round}\!\left(4\,\frac{\ell_w^2}{\Delta^2}\right)\right),
\qquad
w = \min\!\left(\frac{1}{8},\ \frac{\ell_w^2}{2N\Delta^2}\right),
\qquad
2wN\Delta^2 = \ell_w^2
```

In configuration l, $`N`$ = 36 and $`w`$ = 1/8. The share at the centre is 0.01769 for the kernel of the computation and
0.01768 for the Gaussian kernel (Figure 1 (c)). Invalid neighbours (outside the domain, cells not computed, sea cells) are
mirrored with the value of the cell itself, so nothing is distributed in that direction and the kernel still sums to 1.

```math
\sum_i \Delta z_i = -\sum_j e_j
```

The total solid volume is the same as before the distribution, and the conservation of
[test/wash](../../wash/en/README.md) holds as it is. Where the soil layer of a receiving cell is too thin, the shortfall is
discarded as exposure of the bedrock and reported at the end as "wet_lw spreading: solid volume lost to bedrock floor".

**Grid-scale roughness.** The sum of squares of the 5-point Laplacian of the erosion depth $`\delta = z_0 - z`$ is used as
a measure of the grid-scale roughness.

```math
R = \sum_{i=2}^{100}\sum_{j=2}^{100}\left(4\delta_{i,j} - \delta_{i-1,j} - \delta_{i+1,j} - \delta_{i,j-1} - \delta_{i,j+1}\right)^2
```

The Gaussian kernel damps short wavelengths more strongly, so $`R`$ becomes smaller. There is no analytical value for the
ratio, so the check uses the ratio to configuration 0.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\ell_w`$ | correlation length of the distribution of the detachment depth (`wet_lw`) | m |
| $`e_j`$ | detachment depth evaluated in cell $`j`$ | m |
| $`K_{ij}`$ | share of the detachment depth of cell $`j`$ that goes to cell $`i`$ | — |
| $`N`$, $`w`$ | number of smoothing passes and weight | —, — |
| $`\Delta`$ | grid spacing (1) | m |
| $`\delta`$ | erosion depth $`z_0 - z`$ | m |
| $`R`$ | grid-scale roughness (sum of squares of the Laplacian) | m² |
| $`h_s`$, $`z`$, $`s_d`$ | column amount of suspended sediment, bed elevation, soil thickness | m |

## Pass criteria

`Run.sh` runs the two configurations, checks conservation in both with `../suspend/Check_suspend.py save_0` and
`save_l`, and the comparison with configuration 0 with `Check_spread.py save_0 save_l`. All checks use every cell of the
last state (`state.dat`, double precision). There is no comparison with a reference.

**Conservation** (both configurations). The inequalities are the same as configurations 1 and 2 of
[test/suspend](../../suspend/en/README.md).

```math
\text{(1)}\ \left|\sum h_s + (1-\lambda)\sum (z - z_0)\right| < 10^{-9},
\quad
\text{(2)}\ \max\left|(s_d - s_{d0}) - (z - z_0)\right| < 10^{-10},
\quad
\text{(3)}\ \max h_s > 10^{-7},\ \max\left|z - z_0\right| > 10^{-6}
```

**Comparison with configuration 0** (`Check_spread.py`). The subscripts 0 and l are the configurations; the sums run over
all cells.

```math
\text{(1)}\ R_l < 0.5\,R_0,
\qquad
\text{(2)}\ \max \delta_l < \max \delta_0,
\qquad
\text{(3)}\ 0.5 < \frac{\sum \delta_l}{\sum \delta_0} < 2
```

(3) is a loose check that the redistribution does not change the total. The flow changes slightly with the different
erosion, so the check uses a range instead of an equality.

## Results

![Results: erosion depth of the two configurations, central-row section, checked values](figs/wetlw.webp)

**Figure 2** After 8 s. (a) Erosion depth of configuration 0. (b) Erosion depth of configuration l (same colour scale).
(c) Erosion depth along the central row; the dashed line is the erosion depth of configuration 0 with the kernel of
configuration l applied afterwards. (d) Values checked by `Check_spread.py`. Grey marks the pass range, and × is the
roughness ratio of the erosion depth with the kernel applied afterwards.

| Quantity | Configuration 0 (no `wet_lw`) | Configuration l ($`\ell_w`$ = 3 m) | Ratio l / 0 | Check |
|---|---:|---:|---:|---|
| (1) total solids | 0.0 | −8.9e-16 m·cell | | pass |
| (2) co-moving update | 2.2e-14 m | 1.5e-14 m | | pass |
| (3) max $`h_s`$ | 2.42 mm | 2.42 mm | | pass |
| grid-scale roughness $`R`$ | 4.20e-5 m² | 7.46e-6 m² | 0.178 | pass (< 0.5) |
| largest erosion depth | 5.59 mm | 4.61 mm | 0.825 | pass (< 1) |
| total erosion $`\sum\delta`$ | | | 1.002 | pass (0.5–2) |

- The ring of erosion carved by the flow of the collapsing water mound is spread over a width of about $`\ell_w`$ in
  configuration l, so the crest is lower and the flanks are wider. The hole at the centre, which hardly erodes
  (1.6e-3 mm in configuration 0), is filled by the distribution from the surroundings and erodes by 1.85 mm.
- Applying the kernel afterwards to the erosion depth of configuration 0 reproduces the erosion depth of configuration l
  with a difference of at most 8.2e-5 m (1.8 % of the largest erosion depth of configuration l), and gives a roughness
  ratio of 0.183 (Figure 2 (c), (d); a comparison drawn by Fig.py, not part of the checks).
  - The agreement is not exact because the flow changes slightly with the different erosion (the water depth differs by
    up to 4 mm), and because settling is not distributed by the kernel.
  - The total erosion is 0.16 % larger also because of the different flow; the distribution itself does not change the
    total (the residual of the total solids is 0 and −8.9e-16 m·cell, within rounding).
- The volume discarded as bedrock exposure is 0 m³ (the erodible layer is 10 m thick; the `wet_lw spreading` line of the
  log).
- The ratio 0.178 in (1) is well below the limit 0.5, but the limit itself is a loose bound and does not check that the
  width of the kernel is right. The width of the kernel is confirmed by Figure 1 (c) and by the comparison with the kernel
  applied afterwards.

## Limitations

- There is only one grid (Δx = 1 m). This test does not check whether the gully spacing becomes independent of the grid
  for $`\Delta x \le \ell_w/2`$. A comparison across grids is in result 5 of
  [examples/badland_storm](../../../examples/badland_storm/en/README.md), and there too the convergence is only partial.
- The ground is flat and no gullies form. The effect of the distribution is seen in the shape of the ring of erosion
  carved by the bore.
- The ring of erosion stays away from the edges of the domain, so the mirroring of invalid neighbours is exercised only by
  the uniform detachment of rain-splash erosion. Boundaries with sea cells are not checked.
- The path that discards volume as bedrock exposure (a receiving cell with too thin a soil layer) does not act in this
  case.
- $`\ell_w`$ is a fixed width independent of the discharge. The width cannot change with the discharge (developer.md
  §84.16).

## How to run

```
make
./Run.sh            # configuration 0 → configuration l → checks (serial; a few seconds on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks, default 2); compares the two state.dat files byte for byte with the serial results
python3 Fig.py      # draws Figures 1 and 2 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

`../suspend/Check_suspend.py` and `Check_spread.py` decide pass or fail (there is no comparison with a reference).
`Run.sh` copies `save_0/` and `save_l/` to `save_0_serial/` and `save_l_serial/`, and `Fig.py` reads the copies.
The nightly CI (rest-serial in `nightly.yml`) runs `Run.sh` (not `Run_MPI.sh`).
The smoothing exchanges the halo after each pass, and the state.dat files for np = 2, 4 were confirmed byte-identical to
the serial ones when the feature was implemented (developer.md §84.16).

| File | Contents |
|---|---|
| `param_0.txt`, `param_l.txt` | configurations 0 and l (they differ only in `wet_lw` and the output folders) |
| `Run.sh`, `Run_MPI.sh` | the two runs and the checks (MPI also compares with the serial results byte for byte) |
| `../suspend/Check_suspend.py` | conservation checks (items (1)–(3); shared with test/suspend) |
| `Check_spread.py` | comparison with configuration 0 (items (1)–(3)) |
| `Fig.py` | Figures 1 and 2 |
| `save_0*/`, `save_l*/` | last state (`state.dat`) |
| `result_0/`, `result_l/` | text output of the water depth H, soil thickness Sd and others (0 and 8 s) and Log.txt |

## Related documents

- [Sediment transport](../../../docs/en/users_guide/sediment.md) §5 — the hillslope erosion equations and the width scale `wet_lw`
- "Hillslope erosion (f_wash)" in [Sediment and Landform Change](../../../docs/en/users_guide/geomorph.md) — the parameters of `wet_lw` and a figure of the kernel
- developer.md §84.16 (method, conservation and MPI of `wet_lw`), docs/splash_plan.md §6.9 (study of the width scale) (in Japanese)
- [examples/badland_storm](../../../examples/badland_storm/en/README.md) results 4 and 5 (grid convergence of the gully spacing)
- [test/wash](../../wash/en/README.md) (conservation in the same setting as configuration 0), [test/suspend](../../suspend/en/README.md)
