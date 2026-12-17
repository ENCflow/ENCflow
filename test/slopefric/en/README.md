# test/slopefric — friction and sediment shear of thin flow on a steep slope (independent of slope direction and number of neighbours)

> English mirror of test/slopefric/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test compares the depth–discharge relation of a steady thin flow under constant rain on a uniform 30° slope with the
analytic solutions of 1 (the classical horizontally projected Manning formula) and of 2 and 3 (the along-slope formula) of
the steep-slope gravity correction `f_gravity_correction`, and compares the position where bedload erosion starts with the
analytic position where the dimensionless tractive force reaches its critical value. It checks that the same formulas hold
for every combination of the downslope direction (0°, 22.5° and 45° from the x axis of the grid) and eight or four
neighbours. The mechanism is described in [steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md)
§2.3 and §2.4.

In this run all of items 1–4 pass. For the 15 flow cases, $`h/h_{\mathrm{ana}}`$ has means of 1.0022–1.0040 (tolerance
±0.005) and cell values of 0.9994–1.0105 (tolerance ±0.015): regardless of the slope direction and the number of
neighbours, 1 matches the classical formula and 2 and 3 the along-slope formula. Measured with the formula of 1, the
depths of 2 are 1.2086–1.2104 times as deep (theory 1.2056), so the two formulas can be told apart. Erosion starts at
25.50 and 26.16 m with 1 (analytic 25.37 m) and at 31.50 and 30.41 m with 2 and 3 (analytic 30.00 m), for φ = 0° and 45°
in that order.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plans of the three directions, a section and the quantities of a layer on a slope](figs/setup.webp)

**Figure 1** Setup. (a)–(c) Plans (thin lines are contours, arrows the downslope direction). The upslope sides (west and
south) are walls, the downslope sides (east, and north when φ > 0°) free outflow. The pale yellow area holds the cells of
item 1 (at least 5 cells from the sides). The lines at φ = 0° and 45° are the analytic onsets of erosion ℓ_c (1 and
2) of the sediment configuration, and the grey band at 45° is the area near the streamline through the upper corner that
item 4 excludes. (d) Section at φ = 0°. (e) Quantities of a layer on a slope (schematic). The variables of ENCflow
are the horizontal speed $`V`$ and the vertical depth $`h`$.

| Item | Value |
|---|---|
| Terrain | Uniform slope 60 m square (inclination θ = 30°, gradient 0.5774). Downslope direction φ = 0°, 22.5° and 45° from the x axis of the grid |
| Grid | 60 × 60 cells (Δx = 1 m). Eight neighbours (default `p_diagratio`) and four neighbours (`p_diagratio = 0`) |
| Boundaries | Upslope sides (west and south) are walls. East is free outflow; north is free outflow for φ > 0° and a wall for φ = 0° |
| Flow | Constant rain of 300 mm/h over the whole dry slope, Manning roughness n = 0.1 |
| Run | dt = 0.1 s, 1200 s (about 10 times the travel time; steady). Output: H, u and v at 1200 s (and Z in the sediment configuration) |
| Sediment configuration | Bedload on the same flow (`f_fluvial = 1`, Ashida–Michiue formula[^ashida72], τ*c = 0.05, s = 1.65, porosity 0.4, grain size d = 0.0515 m, movable layer 1 m). The grain size puts the onset of erosion with 2 at ℓ = 30 m. `morfac = 0.02` keeps the bed change small |

There are 21 cases, named like `p22p5_n8_g2` (φ = 22.5°, eight neighbours, 2).

| Configuration | Downslope direction φ | Neighbours | `f_gravity_correction` | Cases | Items |
|---|---|---|---|---:|---|
| Flow | 0°, 22.5°, 45° | 8, 4 | 1, 2 | 12 | 1–3 |
| Flow | 0°, 22.5°, 45° | 8 | 3 | 3 | 1, 2 |
| Bedload (names end in `_sed`) | 0°, 45° | 8 | 1, 2, 3 | 6 | 4 |

## Theory

**Classical horizontally projected formula (1).** Setting 1 multiplies the slope, pressure and friction terms all by the
effective gravity $`g_e = g\cos^2\theta`$ ($`\theta`$ is the inclination of the ground, obtained from the magnitude of the
gradient $`\lvert\nabla z\rvert`$; developer.md §91, in Japanese). In the balance of uniform flow in the steepest direction
$`g_e`$ cancels, giving the classical horizontally projected Manning formula in the horizontal velocity $`u`$ and the
vertical depth $`h`$.

```math
g_e\,h\tan\theta = g_e\,\frac{n^2 u^2}{h^{1/3}}
\quad\Longrightarrow\quad
h = \left(\frac{n^2 q^2}{\tan\theta}\right)^{3/10},
\qquad q = h\,\lvert\mathbf V\rvert
```

**Slope-parallel friction (2).** Setting 2 evaluates the bed shear with the Manning law in the slope-parallel speed
$`\lvert\mathbf V_s\rvert`$ and the bed-normal depth $`h\cos\theta`$,
$`\tau_b/\rho = g\,n^2\lvert\mathbf V_s\rvert^2/(h\cos\theta)^{1/3}`$ (developer.md §93). Converting the force per slope area to
the force per horizontal area, the factor relative to the friction of 1 is as below (derived for ENCflow), and uniform flow
follows the along-slope formula (Chow 1959[^chow59]; Van Emelen et al. 2014[^vanemelen14]).

```math
(1 + \lvert\nabla z\rvert^2)^{5/3}\sqrt{1 + (\hat{\mathbf V}\cdot\nabla z)^2}
\quad\Longrightarrow\quad
h\cos\theta = \left(\frac{n^2 q^2}{\sin\theta}\right)^{3/10}
```

For the same $`q`$, the vertical depth of 2 is $`\cos^{-13/10}\theta`$ times that of the formula of 1 (1.206 times at
30°). Item 3 uses this difference.

**Variable gravity of the water-surface gradient term (3).** In addition to 2, setting 3 replaces the effective gravity of
the water-surface gradient term with $`g' = g/(1 + \nabla z\cdot\nabla\eta)`$ (an experimental application of the
formula of Yuan et al. 2016[^yuan16] to water; developer.md §100). Friction and sediment shear are the same as with 2,
and in thin flow, whose depth gradient is much smaller than the ground gradient, $`g' \approx g_e`$, so uniform flow
follows the same formula as with 2.

**Discharge on a rained slope.** In the steady state, the unit discharge is the product of the rain $`r`$ and the
horizontal distance $`\ell`$ along the streamline to the upper end (the wall), $`q = r\,\ell`$. At φ = 0°,
$`\ell = x`$; on an oblique slope it is the shorter distance to the west or south wall,
$`\ell = \min(x/\cos\varphi,\ y/\sin\varphi)`$. The flow deepens downstream, but the depth gradient and advection are small
compared with the ground gradient, so the uniform-flow relation (the local balance) holds in each cell.

**Sediment shear and the onset of erosion.** The dimensionless tractive force is evaluated with the horizontal speed and
the vertical depth in 1, and with the same bed shear as the friction of the momentum equation in 2 and 3
(steep_slope.md §2.4). In uniform flow,

```math
\tau_* = \frac{h\tan\theta}{s\,d}\ (1),
\qquad
\tau_* = \frac{h\cos\theta\,\sin\theta}{s\,d}\ (2\cdot 3)
```

Downstream of where $`\tau_*`$ reaches the critical value $`\tau_{*c}`$, the bedload grows with the discharge and its
divergence lowers the bed. The onset position $`\ell_c`$ is obtained by converting the depth at which
$`\tau_* = \tau_{*c}`$ to a discharge with the uniform-flow formula and setting $`\ell_c = q_c/r`$ (`make_init.sed_lc`).
With the grain size chosen so that $`\ell_c = 30.00`$ m for 2, $`\ell_c = 25.37`$ m for 1.

| Symbol | Meaning | Unit |
|---|---|---|
| $`\theta`$, $`\varphi`$ | Inclination of the slope (30°), and angle of the downslope direction from the x axis of the grid | — |
| $`h`$ | Vertical depth (output H) | m |
| $`\mathbf V`$, $`\mathbf V_s`$ | Horizontal velocity (outputs u and v) and slope-parallel velocity | m/s |
| $`q`$ | Horizontal unit discharge $`h\lvert\mathbf V\rvert`$ | m²/s |
| $`n`$ | Manning roughness (0.1) | $`\mathrm{s\,m^{-1/3}}`$ |
| $`g`$, $`g_e`$, $`g'`$ | Gravitational acceleration, effective gravity $`g\cos^2\theta`$, variable gravity of 3 | m/s² |
| $`\nabla z`$, $`\eta`$ | Ground gradient and water level | —, m |
| $`r`$ | Rain (300 mm/h) | m/s |
| $`\ell`$, $`\ell_c`$ | Horizontal distance along the streamline from the upper end, and the onset position of erosion | m |
| $`\tau_*`$, $`\tau_{*c}`$ | Dimensionless tractive force and its critical value (0.05) | — |
| $`s`$, $`d`$ | Submerged specific gravity of sediment (1.65) and grain size (0.0515 m) | —, m |

## Pass criteria

`Check_slopefric.py` checks the following four items on the last output (1200 s) of each case.

**1. Uniform-flow relation** (the 15 flow cases). On cells at least 5 cells from all four sides (columns and rows 6–55)
and at least 8 mm deep, the analytic depth $`h_{\mathrm{ana}}(q)`$ (the classical formula for 1, the along-slope formula
for 2 and 3) is obtained from $`q = h\sqrt{u^2 + v^2}`$, and the ratio $`r_c = h/h_{\mathrm{ana}}`$ is taken. Its mean and
every cell must satisfy

```math
\left\lvert\overline{r_c} - 1\right\rvert \le 0.005,
\qquad
\max_c\left\lvert r_c - 1\right\rvert \le 0.015
```

Depths are printed with four decimals (0.1 mm), so cells at least 8 mm deep, where rounding is 0.6 % or less, are
compared.

**2. Independent of direction and number of neighbours.** Item 1 holds for all of φ = 0°, 22.5° and 45° and eight
and four neighbours.

**3. The two formulas can be told apart** (the 6 cases of 2). The mean ratio $`\overline{r_c^{(1)}}`$ of the depths
computed with 2, measured with the formula of 1, must match $`\cos^{-13/10}30° = 1.2056`$ within ±1 %.

```math
\left\lvert\frac{\overline{r_c^{(1)}}}{\cos^{-13/10}\theta} - 1\right\rvert \le 0.01
```

**4. Onset of erosion** (the 6 bedload cases). A cell whose bed has dropped by more than $`5\times10^{-5}`$ m from the
initial Z0000 counts as eroded, and within the same 5-cell margin as item 1 the following must hold for the distance
$`\ell`$ along the streamline. At 45°, cells near the streamline through the upper corner
($`\lvert x\sin\varphi - y\cos\varphi\rvert < 3`$ m) are excluded (the downslope distance bends there, and the sideways
spreading makes the flow shallow).

```math
\ell \le \ell_c - 1.5\ \mathrm{m}\ \text{no cell eroded},
\qquad
\ell_c + 2 \le \ell \le \ell_c + 6\ \mathrm{m}\ \text{all cells eroded}
```

$`\ell_c`$ is 25.37 m for 1 and 30.00 m for 2 and 3. Erosion is the divergence of the bedload, and the $`\tau_*`$ of an
edge is the mean of the two cells, so the onset varies by about one cell around $`\ell_c`$. The difference of the
$`\ell_c`$ of 1 and 2 (4.6 m) is larger than the range of this item, so mixing them up fails it.

There is no comparison with a reference.

## Results

![Results: ratio to the uniform-flow depth, depth and discharge, telling the two formulas apart, onset of erosion](figs/result.webp)

**Figure 2** (a) $`h/h_{\mathrm{ana}}`$ of the 15 flow cases (dots are the means, lines the minimum to maximum). The grey band
is the tolerance of the mean and the dashed lines the tolerance of each cell. (b) Depth and discharge of the evaluated cells
of 1 and 2 at φ = 45° with eight neighbours. The solid line is the formula of 2, the dashed line that of 1. (c) The depths
computed with 2, measured with the formula of 1. (d)(e) Fraction of eroded cells of the bedload configuration against
$`\ell - \ell_c`$ (means over 0.5 m bins). The two grey bands are the ranges of item 4; it passes with 0 in the left
band and 1 in the right band.

**Items 1 and 2 (the 15 flow cases)** The mean of $`h/h_{\mathrm{ana}}`$, with the minimum to maximum over the cells in
brackets. The evaluated cells number 1198–1350 with 1 and 1644–1706 with 2 and 3 (1 is shallower, so more cells are below
8 mm).

| `f_gravity_correction` | Neighbours | φ = 0° | φ = 22.5° | φ = 45° |
|---|---|---|---|---|
| 1 | 8 | 1.0033 (1.0007–1.0061) | 1.0033 (1.0007–1.0085) | 1.0033 (1.0007–1.0070) |
| 1 | 4 | 1.0033 (1.0007–1.0061) | 1.0026 (0.9994–1.0063) | 1.0022 (0.9998–1.0052) |
| 2 | 8 | 1.0035 (1.0011–1.0071) | 1.0040 (1.0009–1.0105) | 1.0040 (1.0008–1.0087) |
| 2 | 4 | 1.0035 (1.0011–1.0071) | 1.0030 (0.9998–1.0077) | 1.0025 (1.0001–1.0066) |
| 3 | 8 | 1.0035 (1.0011–1.0071) | 1.0039 (1.0009–1.0105) | 1.0040 (1.0007–1.0085) |

**Item 3 (the 6 cases of 2)** The mean ratio of the depths computed with 2 to the formula of 1 (theory
$`\cos^{-13/10}30° = 1.2056`$, tolerance ±1 %).

| φ, neighbours | 0°, 8 | 0°, 4 | 22.5°, 8 | 22.5°, 4 | 45°, 8 | 45°, 4 |
|---|---|---|---|---|---|---|
| Mean ratio | 1.2099 | 1.2099 | 1.2104 | 1.2092 | 1.2104 | 1.2086 |
| Difference from theory | +0.35 % | +0.35 % | +0.40 % | +0.30 % | +0.40 % | +0.25 % |

**Item 4 (the 6 bedload cases)** The onset of erosion is the most upstream $`\ell`$ among the eroded cells.

| Case | $`\ell_c`$ | Onset of erosion | Eroded cells upstream ($`\ell \le \ell_c - 1.5`$ m) | Cells not eroded downstream ($`\ell_c + 2 \le \ell \le \ell_c + 6`$ m) |
|---|---|---|---|---|
| `p0_n8_g1_sed` | 25.37 m | 25.50 m | 0 / 950 | 0 / 200 |
| `p45_n8_g1_sed` | 25.37 m | 26.16 m | 0 / 948 | 0 / 180 |
| `p0_n8_g2_sed` | 30.00 m | 31.50 m | 0 / 1200 | 0 / 200 |
| `p45_n8_g2_sed` | 30.00 m | 30.41 m | 0 / 1140 | 0 / 106 |
| `p0_n8_g3_sed` | 30.00 m | 31.50 m | 0 / 1200 | 0 / 200 |
| `p45_n8_g3_sed` | 30.00 m | 30.41 m | 0 / 1140 | 0 / 106 |

What this run shows:

- **Every mean leans slightly to the deep side of 1.** The 15 means are 1.0022–1.0040, 44–80 % of the ±0.005 tolerance.
  developer.md §93 attributes this +0.3 % to the departure from local balance caused by the depth gradient and advection,
  and to the rounding of the printed depth.
- **The differences due to direction and number of neighbours are small.** At φ = 0° the values with eight and four
  neighbours agree to four digits; in the oblique directions (22.5° and 45°) the mean with four neighbours is 0.07–0.15 %
  smaller than with eight. The largest cell value, 1.0105 (2 and 3 at φ = 22.5° with eight neighbours), is 70 % of the
  0.015 tolerance.
- **Item 3 is not independent of item 1.** The two analytic solutions of the same cell differ by exactly
  $`\cos^{-13/10}\theta`$, so the ratio of item 3 is $`\cos^{-13/10}\theta`$ times the item-1 mean of 2, and the
  +0.25–0.40 % above theory is the bias of item 1 itself. What item 3 confirms is that the depth of 2 differs by about
  21 % from the formula of 1, so the two formulas cannot be confused within the tolerance of item 1 (±0.5 %).
- **3 is almost the same as 2.** The flow values agree to four digits or differ by 1–2 in the last digit, and the onsets
  of erosion are the same. In thin flow $`g' \approx g_e`$ (see Theory).
- **The onset of erosion of 2 and 3 at φ = 0° is close to the edge of the tolerance.** At φ = 0° the cell centres lie at
  ℓ = 0.5, 1.5, … m; the onset of 1 at 25.50 m is the first cell after $`\ell_c`$ = 25.37 m, but the onset of 2 and 3 at
  31.50 m is the second cell after $`\ell_c`$ = 30.00 m (the cell at 30.50 m is not eroded). The range that requires every
  cell to be eroded starts at $`\ell_c`$ + 2 m, so the margin is 0.5 m (half a cell). At φ = 45° erosion starts 0.79 m (1)
  and 0.41 m (2 and 3) downstream of $`\ell_c`$.

## Limitations

- The test covers only uniform flow on a uniform slope. The centrifugal acceleration of slopes with changing gradient
  (convex or concave), deep water over a steep bed and the coefficient of the pressure term (wave speed) are not covered
  (steep_slope.md §6; deep water and wave speed with 3 are checked by [test/steepwave](../../steepwave/en/README.md)).
- Only the friction of water flow and the bedload shear are checked. The factor of 2 on the resistance laws of mixture
  flows (debris flows etc.) is checked by [test/dbslope](../../dbslope/en/README.md). The drag of houses and the added
  terms of the wave–current friction are not multiplied by the factor (steep_slope.md §6.2).
- Flow down steps (walls, kerbs, steps of the DEM) is not covered. For a step on a single edge the field gradient (minmod)
  is nearly 0, so 2 treats it like 1 (developer.md §93).
- Item 4 checks only the position of the onset of erosion. Running 1200 s with `morfac = 1` changes the downstream
  bed by tens of times the depth, with headcut erosion and deposition, so the check would not work. The magnitude of the
  bedload and the speed of the bed change are not checked.
- The rain is uniform and constant over the slope, without infiltration. Only the steady state is evaluated.

## How to run

```
make
./Run.sh            # serial (21 cases; CPU about 24 minutes or less with 1 thread)
./Run_MPI.sh 2      # MPI (if Run.sh was run first, the state.dat of each case is compared byte by byte with the serial result)
python3 Fig.py      # draw Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_slopefric.py` decides pass or fail against the analytic solutions. For
the byte comparison of `Run_MPI.sh`, `Run.sh` copies `save_<case>/` to `save_<case>_serial/`. This byte comparison agrees
in all 21 cases when both the serial and the MPI executables are built with the default build (np = 2), and a difference
fails the run; with an `-Ofast` build (`make OPT=fast`), build differences can make the last digit of some cases (the
bedload cases of 2) differ, so it only warns (developer.md §28.3, §93 and §172.2).

| File | Content |
|---|---|
| `make_init.py` | Writes the terrain `d_<φ>/z.txt` and the settings `p_<case>.txt` of all cases (argument `list` prints the case names). Shares the constants and the analytic onset of erosion `sed_lc` with `Check_slopefric.py` and `Fig.py` |
| `Check_slopefric.py` | Items 1–4 (argument `table` also prints the values) |
| `Run.sh`, `Run_MPI.sh` | Input generation, the 21 runs and the checks |
| `Fig.py` | Figures 1 and 2 |
| `result_<case>/` | Results. The checks use H, u and v at 1200 s and Z of the bedload configuration |

## Related documents

- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.3 (uniform flow and friction), §2.4
  (shear of sediment transport and erosion), §3.4 (how the gradient of the factor is obtained) and §6 (limitations)
- [Sediment transport, hillslope and long-term processes](../../../docs/en/users_guide/sediment.md) §1
  (dimensionless tractive force) and §3 (bedload formulas)
- developer.md §91 (effective gravity from the magnitude of the gradient), §93 (slope-parallel friction and sediment shear;
  the record of this test), §100 (the variable gravity of 3) and §28.3 (build differences and bitwise agreement), in
  Japanese
- [test/dbonset](../../dbonset/en/README.md) — rigid sliding on a slope (independence of the effective gravity from the direction)
- [test/dbslope](../../dbslope/en/README.md) — the factor of 2 on the resistance laws of mixture flows
- [test/steepwave](../../steepwave/en/README.md) — the variable gravity of 3 (lake at rest, long wave, propagation of a small hump)

## References

[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (uniform flow in steep channels: Manning law with the bed-normal depth and the sine of the slope)
[^vanemelen14]: Van Emelen, S., Zech, Y. and Soares-Frazão, S. (2014): Limitations of the shallow water assumptions for problems involving steep slopes: Application to a dike overtopping test case. In: Schleiss et al. (Eds.), *River Flow 2014*, Taylor & Francis, London, 1669–1677. ISBN 978-1-138-02674-2.
[^yuan16]: Yuan, L., Liu, W., Zhai, J., Wu, S. F., Patra, A. K. and Pitman, E. B. (2016): Refinement on non-hydrostatic shallow granular flow model in a global Cartesian coordinate system. arXiv:1602.03299v2 [physics.geo-ph].
