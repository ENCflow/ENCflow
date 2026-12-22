# test/glacier — glacier module: the Halfar dome similarity solution, isotropy of the avalanche redistribution and of valley flow, the erosion coupling length, a cirque-formation smoke test, and the restart round trip

> English mirror of test/glacier/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Verification case of the glacier module (`fn_glacier`; [the glacier chapter of the users guide](../../../docs/en/users_guide/glacier.md)).
It compares the ice flow of the shallow ice approximation (SIA) with the Halfar similarity solution on a flat bed[^halfar83], and
checks against analytical solutions, symmetry and runs on different grids that the avalanche redistribution and ice flow in valleys
do not depend on the grid orientation, and that the shape of erosion does not depend on the grid once the erosion coupling length
`gl_lc` is given. It also contains a cirque-formation smoke test with all processes on, a check of the equivalence of default
values, and a check that a run saved and restarted agrees with the run straight through. There is no comparison with a reference;
the five `Check_*.py`, the byte comparison inside `Run.sh` and `restart_check.sh` decide pass or fail.

The final ice thickness of the Halfar dome agrees with the similarity solution to 0.337 m on average (0.17 % of H₀ = 200 m) and
0.138 m at the centre, and the largest error, 12.2 m, appears in a cell at the ice margin. The ratio of the ice volume in the sectors
along the grid axes and along the diagonals differs from the analytical ratio by +0.41 % (+0.59 % for the 4-neighbour control), the
coefficient of variation of the avalanche redistribution around circles is 0.017–0.042 (tolerance 0.08), and ice in a valley turned
by 45° advances 1.001 times (one cell wide) and 1.019 times (three cells wide) as far as at 0°. The grid difference of the shape of
erosion across the valley is 0.0017 (relative) with gl_lc = 400 m and 0.194 with gl_lc = 0. The first and last values of the water
equivalent of ice and snow differ by a relative 1.81e-15 or less in the eight judged runs (configurations 1, 4, 6, 7). The cone
with all processes on, saved at 12 h (on the boundary of the glacier update) and at 12.5 h (between updates) and continued to 24 h,
agrees byte for byte with the run straight through in the saved state and in Log.txt (in the configuration without the elevation
factor of precipitation; with it, they do not agree).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: section and sectors of the Halfar dome, the cone and the judged circles, cross-section and plan of the V-shaped valley, valleys at 0° and 45°](figs/setup.webp)

**Figure 1** Setup. (a)(b) Configurations 1 and 6: an ice cap given by the similarity solution at t = t₀ (200 m at the centre, margin
at 600 m) is placed on a flat bed (z = 0) and flows until t₀ + 80 days. Check (4) compares the ice volume in the sectors within ±22.5°
of the grid axes (white) and within 45° ± 22.5° (coloured), by the azimuth of the cell centres. The dashed line is the margin of the
similarity solution at t_fin (637.7 m). (c) The cone of configurations 2, 3 and 4 (summit 900 m, slope 0.35; flat ground at z = 0
only in the four corners). The blue circles are the circles of the check of configuration 4 (solid 800–1600 m, dashed 400 m), and
the dotted line is the height where the air temperature of configurations 2 and 3 is 0 °C (z = 77 m). (d)(e) Configuration 5: a
V-shaped valley filled with ice 250 m deep at the valley axis. The check looks at the cross-section averaged over the columns
x = 2–4 km. (f) Configuration 7: a cos² mound of ice placed in a valley left in a slope of gradient 0.1 (the ground on both sides is a
wall 500 m higher) flows in the direction of the along-valley coordinate s. The one-cell-wide valley is the middle row at 0° and one
diagonal at 45°. In every configuration the four sides are closed boundaries, and ice and snow do not leave.

| Item | Halfar (configurations 1, 6) | Cone (configurations 2, 3, 4) | V-shaped valley (configuration 5) | Valleys (configuration 7) |
|---|---|---|---|---|
| Domain, grid | 1525 m × 1525 m, Δx = 25 m (61 × 61) | 4050 m × 4050 m, Δx = 50 m (81 × 81) | 6000 m × 4000 m, Δx = 200 m (30 × 20) and 100 m (60 × 40) | 0°: 3000 m × 550 m (60 × 11), 45°: 2200 m × 2200 m (44 × 44), Δx = 50 m |
| Topography | flat bed z = 0 | z = max(0, 900 − 0.35 r) (`data/zcone.txt`) | valley floor 1000 − 0.03 x, valley-wall slope 0.4 (`data/zv*.txt`) | slope of gradient 0.1, +500 m outside the valley (`data/zch*.txt`) |
| Initial state | similarity solution at t₀, H₀ = 200 m, R₀ = 600 m (`data/hi0.txt`) | 2, 3: no ice or snow. 4: uniform SWE 1000 mm | 250 m at the valley axis, ice surface flat across the valley (`data/hiv*.txt`) | cos² along the valley, centre 700 m, half-length 500 m, maximum 200 m (`data/hich*.txt`) |
| Weather | −30 °C, no precipitation | 2, 3: 0.5 °C, lapse rate 0.65 °C/100 m, precipitation 5 mm/h, elevation factor 5 %/100 m. 4: −30 °C, no precipitation | −30 °C, no precipitation | −30 °C, no precipitation |
| Processes | SIA flow (`gl_afl` = 1e-16 Pa⁻³ yr⁻¹) | 2, 3: avalanches, firnification (`gl_tfirn_yr` = 1e-3), SIA, sliding, erosion. 4: avalanches only (`gl_tfirn_yr` = 1e4 stops firnification) | SIA, sliding (`gl_as` = 1e-13), erosion (`gl_kg` = 1e-2, 100 times the default) | SIA only (`gl_afl` = 1e-15) |
| Time | dt = 60 s, 1 day, `gl_morfac` = 80 (80 days of topographic time) | dt = 30 s, 1 day. ×500 for 2, 3 (1.4 years), ×1 for 4 | dt = 60 s, 1 day × 3652.5 = 10 years | dt = 60 s, 2 days × 365 = 2 years |
| Glacier update | every hour (24 times) | every hour (24 times) | every hour (24 times; 0.42 years each) | every hour (48 times) |

The critical slope of the avalanches is `gl_ava_tanc` = 0.30 in configurations 2, 3 and 4, so the cone slope of 0.35 is subject to
it. The snow line of configurations 2 and 3 (0 °C, above which all precipitation is snow) is at z = 77 m, so snow falls on the whole
cone except near the flat ground in the corners.

| Configuration | param | Content | Check |
|---|---|---|---|
| 1 | `param.txt` | Halfar dome. SIA flow with the default 8-neighbour 9-point stencil (`gl_diagratio` = 1/3) | `Check_halfar.py` (1)–(4) |
| 2 | `param_cirque.txt` | cirque-formation smoke test. All processes, erosion with the local τb (`gl_lc` = 0 given explicitly) | `Check_cirque.py` (1)–(4) |
| 3 | `param_min.txt`, `param_minx.txt` | configuration 2 with `snow_ddf`, `gl_ddfi`, `gl_as`, `gl_kg` and `gl_lc` left out (defaults), and the same with the defaults written out | `Run.sh`: byte equality of save and Log.txt, 5 "(default)" lines |
| 4 | `param_ava.txt` | uniform snow on the cone moved for one day by the avalanche redistribution alone | `Check_ava.py` (1)–(3) |
| 5 | `param_lc.txt`, `param_lc2.txt`, `param_lc0.txt`, `param_lc02.txt` | erosion in the V-shaped valley. `gl_lc` = 400 m (16 passes, 64 passes) and 0, Δx = 200 m and 100 m | `Check_lc.py` (1)–(6) |
| 6 | `param_d4.txt` | control: configuration 1 with 4 neighbours (`gl_diagratio` = 0) | `Check_halfar.py` (1)–(4) |
| 7 | `param_ch0w1.txt`, `param_ch45w1.txt`, `param_ch0w3.txt`, `param_ch45w3.txt`, `param_ch45w3q.txt` | valleys one and three cells wide at 0° and 45° (`gl_diagratio` = 1/3). `ch45w3q` is the 4-neighbour control | `Check_chan.py` (1)–(3) |
| 8 | copies of `param_min.txt` (made by `restart_check.sh`) | configuration 3 without the elevation factor of precipitation (`f_prec_lapse` = 0): a 24-hour run straight through, and runs saved at 12 h and 12.5 h and continued to 24 h | `restart_check.sh`: byte equality of the save and Log.txt |

The defaults of configuration 3 differ from configuration 2 in `snow_ddf` = 4 mm/°C/day (3 in configuration 2) and
`gl_lc` = max(500 m, 2Δx) = 500 m (0 in configuration 2), so its results also differ from those of configuration 2.

## Theory

**Shallow ice approximation (SIA).** Ice deforms under its own weight and flows towards the lower ice surface $`s = z + h`$. The
equation for the ice thickness $`h`$ is a nonlinear diffusion.

```math
\frac{\partial h}{\partial t} = \nabla\cdot\left(D\,\nabla s\right),\qquad
D = \frac{2A}{5}(\rho_i g)^3\,h^{5}\,\lvert\nabla s\rvert^2 + A_s(\rho_i g)^3\,h^{4}\,\lvert\nabla s\rvert^2
```

The first term is the deformation of the SIA[^hutter83], Glen's flow law[^glen55] (n = 3) integrated over the vertical; the second
term is Weertman sliding[^weertman57]. Stress transfer between ice columns (valley-wall drag, push and pull along the flow) is not
represented.

**Halfar similarity solution.** The SIA on a flat bed with zero mass balance and no sliding has an exact solution that spreads while
conserving volume[^halfar83].

```math
H(r,t) = H_0\left(\frac{t_0}{t}\right)^{1/9}\left[1 - \left(\left(\frac{t_0}{t}\right)^{1/18}\frac{r}{R_0}\right)^{4/3}\right]^{3/7},\qquad
t_0 = \frac{1}{18\,\Gamma}\left(\frac{7}{4}\right)^3\frac{R_0^4}{H_0^7},\qquad
\Gamma = \frac{2A(\rho_i g)^3}{n + 2},\qquad
R(t) = R_0\left(\frac{t}{t_0}\right)^{1/18}
```

With A = 1e-16 Pa⁻³ yr⁻¹ (1 year = 365.25 days), ρ_i = 900 kg/m³ and g = 9.8 m/s², t₀ = 40.12 days. Flowing from t₀ for 80 days of
topographic time (1440 steps × dt × `gl_morfac`) gives t_fin = 2.994 t₀; the centre goes from 200 to 177.057 m and the margin R from
600 to 637.7 m. At the margin ∂H/∂r is infinite, so a shift of the margin by only half a cell makes a thickness difference of tens of
metres.

**Grid orientation.** A dome on a flat bed is axisymmetric, so the ratio of the ice volume in the sector along the grid axes (azimuth
±22.5°) and in the sector along the diagonals (45° ± 22.5°) should equal the ratio of the similarity solution split in the same way
(0.9973; not 1 because the split is by cells). If $`\lvert\nabla s\rvert^2`$ in D is evaluated from the gradient normal to the edge
alone, D looks halved on an ice surface tilted at 45°, and ice is biased towards the grid axes. ENCflow uses the sum of the squares of
the normal and tangential gradients on axis edges and the corner gradient on diagonal edges (the tangential gradient is taken only
from cells with ice; ENCflow's own choice; developer.md §45.1, §99).

**8-neighbour 9-point stencil (`gl_diagratio`).** The ice flux through edge k is set by the diffusion coefficient, the passage width
$`w_k`$ and the centre-to-centre distance $`\ell_k`$; on square cells the weight $`w_k/\ell_k`$ is 1 − d on the axis edges
(k = 1–4) and d/2 on the diagonal edges (k = 5–8) ([Choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) §2.1).

```math
F_k = D_k\,\frac{w_k}{\ell_k}\,(s_c - s_k),\qquad
\frac{w_k}{\ell_k} = 1 - d\quad(k = 1..4),\qquad
\frac{w_k}{\ell_k} = \frac{d}{2}\quad(k = 5..8)
```

The leading error term of the discretisation is $`(\Delta^2/12)(f_{xxxx} + 6d\,f_{xxyy} + f_{yyyy})`$, which becomes independent of
direction at d = 1/3 (ibid. §2.3). Where the ground of the diagonal cell is higher than the ice surface and blocks the diagonal share,
the share is reassigned to the axis edges crossing the same boundary according to the ice thickness, and in a diagonal valley whose
axis neighbours are both blocked, to the diagonal edge (the same rule as `f_opening_dynamic = 3` for surface water; ENCflow's own;
developer.md §99). d = 0 is the 4-neighbour scheme, in which the cells of a one-cell-wide diagonal valley touch only at corners and
the ice does not flow.

**Valley orientation.** The SIA flux per unit width $`-D\nabla s`$ is set only by the ice thickness and the surface gradient, and
valley-wall drag is not in the model, so ice of the same cross-section should advance the same distance whatever the orientation of
the valley. The centre of mass of the ice volume $`\bar s`$ is computed in the along-valley coordinate s, and the ratio R of its
displacements is examined.

```math
\bar s = \frac{\sum h\,s}{\sum h},\qquad
s = \left(i - \tfrac12\right)\Delta x\ \ (0^\circ),\qquad
s = (i + j - 1)\frac{\Delta x}{\sqrt2}\ \ (45^\circ),\qquad
R = \frac{\Delta\bar s(45^\circ)}{\Delta\bar s(0^\circ)} = 1
```

i and j are cell numbers starting from 1 (j in the order of the output rows). In a 45° valley the spacing of the cells along the
valley is √2 times larger, so the resolution along the valley is coarser.

**Avalanche redistribution (D∞).** In cells where the steepest slope of the ice surface $`\tan\theta`$ exceeds the critical slope
$`\tan\theta_c`$, the fraction of snow $`f = \min\left(1, (\tan\theta - \tan\theta_c)/\tan\theta_c\right)`$ is moved to the two
neighbours bracketing the steepest downslope direction, split by the ratio of angles[^tarboton97]. The direction and the slope come
from the triangular facets of the cell and two neighbours, so on a plane slope they do not depend on the grid orientation. On the
cone slope one redistribution gives f = 0.167, and the SWE around a circle at the same distance from the summit should not depend on
the azimuth (coefficient of variation 0). In one redistribution snow advances only to the neighbouring cell.

**Erosion and the coupling length.** The sliding speed and the erosion rate follow power laws[^humphrey94].

```math
u_s = A_s\,\tau_b^{\,3},\qquad
\dot e = K_g\,u_s^{\,l},\qquad
\tau_b = \rho_i g\,h\,\lvert\nabla s\rvert\ \ (\ell = 0),\qquad
\tau_b = \frac{\lvert\langle \boldsymbol{\tau} m\rangle_\ell\rvert}{\langle m\rangle_\ell}\ \ (\ell > 0)
```

$`\langle\cdot\rangle_\ell`$ is the average with a Gaussian kernel of standard deviation ℓ = `gl_lc` (an iterated 5-point kernel; the
number of passes is $`N = 4(\ell/\Delta)^2`$, which for ℓ = 400 m is 16 at Δx = 200 m and 64 at 100 m), $`\boldsymbol{\tau} = \rho_i g h \nabla s`$
is the driving-stress vector, and m is 1 in cells with ice and 0 elsewhere. With the local τb, erosion ∝ $`(h\lvert\nabla s\rvert)^{3l}`$
concentrates where the ice is thickest, and there is no length to stop the concentration, so the shape of erosion changes with the
grid (developer.md §45.3). The coupling length is the length of stress averaging along the flow of Kamb & Echelmeyer[^kamb86].
Applying it also across the valley and using a Gaussian kernel and a vector average are ENCflow's own simplifications. Eroded rock
is removed from the system.

**Conservation.** The ice flux and the snow transfer are added and subtracted antisymmetrically at the edges, so the water equivalent
S_total of the closed domain (the S_total column on screen; it includes the water equivalent of the snow cover and the ice) does not
change beyond rounding.

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$ (H) | ice thickness | m |
| $`z`$, $`s`$ | ground elevation, ice surface $`z + h`$ | m |
| $`D`$ | SIA diffusion coefficient | m²/s |
| $`A`$ | coefficient of Glen's flow law (`gl_afl`) | Pa⁻³ yr⁻¹ |
| $`A_s`$ | Weertman sliding coefficient (`gl_as`) | m yr⁻¹ Pa⁻³ |
| $`\rho_i`$, $`g`$ | ice density 900, gravitational acceleration 9.8 | kg/m³, m/s² |
| $`H_0`$, $`R_0`$, $`t_0`$ | centre thickness, margin radius and time of the similarity solution (at t₀) | m, m, s |
| $`d`$ | diagonal share (`gl_diagratio`) | − |
| $`F_k`$, $`w_k`$, $`\ell_k`$ | flux, passage width and centre-to-centre distance of edge k | m³/s, m, m |
| $`\tan\theta_c`$ | critical slope of avalanches (`gl_ava_tanc`) | − |
| $`K_g`$, $`l`$ | erosion coefficient (`gl_kg`), exponent (`gl_lexp`) | −, − |
| $`\tau_b`$ | basal driving stress | Pa |
| $`\ell`$ | erosion coupling length (`gl_lc`) | m |
| $`u_s`$, $`\dot e`$ | sliding speed, erosion rate | m/yr |
| $`\bar s`$, $`R`$ | along-valley centre of mass of the volume, ratio of its displacements | m, − |

## Pass criteria

**Configurations 1 and 6 (`Check_halfar.py`; the same checks).** For every cell of the 61 × 61 grid,
$`e = \mathrm{Hi9998} - H(r, t_{fin})`$ (r is the distance from the centre cell (31, 31)) is computed, and the checks look at (1)
the mean and the maximum, (2) the centre cell, (3) the relative difference between the first and last S_total on screen, and (4) the
sector volume ratio. Cells whose azimuth θ modulo 90° is below 22.5° or above 67.5° are axis cells and the others diagonal cells (the
centre cell is excluded), and $`\rho = \sum_{\mathrm{diag}} h / \sum_{\mathrm{axis}} h`$ is computed for the run (c) and for the
similarity solution (a).

```math
\frac{1}{3721}\sum\lvert e\rvert < 4\ \mathrm{m},\qquad
\max\lvert e\rvert < 45\ \mathrm{m},\qquad
\lvert e_c\rvert < 6\ \mathrm{m},\qquad
\frac{\lvert S_{end} - S_0\rvert}{\lvert S_0\rvert} < 10^{-7},\qquad
\left\lvert\frac{\rho_c}{\rho_a} - 1\right\rvert < 0.02
```

The maximum tolerance of 45 m is an estimate of the thickness difference for a margin shifted by 1.5 cells, and the centre tolerance
of 6 m is a width that tells "no flow" (centre error 23 m) apart (notes in `Check_halfar.py`).

**Configuration 2 (`Check_cirque.py`).** From the final ice thickness and the topographic change
$`\Delta z = \mathrm{Z9998} - \mathrm{Z0000}`$, the checks look at whether (1) a glacier has formed, (2) erosion has occurred, (3)
there is no uplift, and (4) Z0000, Z9998 and Hi9998 contain no NaN.

```math
\max \mathrm{Hi} > 1\ \mathrm{m},\qquad
\min \Delta z < -0.01\ \mathrm{m},\qquad
\max \Delta z \le 10^{-9}\ \mathrm{m}
```

**Configuration 4 (`Check_ava.py`).** Sw9998 is read at 720 points (every 0.5°, bilinear interpolation) on circles centred on the
summit cell (41, 41), and the checks look at (1) the coefficient of variation CV (standard deviation / mean) on each of the circles
r = 800, 1000, 1200, 1400 and 1600 m, (2) the mean on the circle r = 400 m (because (1) passes trivially if nothing moves), and (3)
the relative difference of S_total on screen.

```math
\mathrm{CV}(r) < 0.08,\qquad
\overline{\mathrm{SWE}}(400\ \mathrm{m}) < 0.9 \times 1000\ \mathrm{mm},\qquad
\frac{\lvert S_{end} - S_0\rvert}{\lvert S_0\rvert} < 10^{-12}
```

**Configuration 5 (`Check_lc.py`).** The cross-section p(y) is $`\Delta z`$ averaged over the columns 2000 ≤ x ≤ 4000 m. The
Δx = 100 m profile is averaged over pairs of rows to 200 m and compared with the relative L1
$`L_1(a, b) = \sum\lvert a - b\rvert / \sum\lvert a\rvert`$. The checks look at (1) the grid difference with gl_lc = 400 m, (4) the
grid difference with gl_lc = 0 (confirming that the test can detect grid dependence), (2) the spread of erosion, (3) that
$`\lvert p\rvert`$ does not increase from the valley axis (the boundary between the two middle rows) towards the ice margin (to
1e-6 m, including the zeros of ice-free rows, in both `lc` and `lc2`), (5) that no cell whose final ice thickness (all digits in
`save_<case>/glacier.dat`) and initial ice thickness are both 0 has $`\Delta z < -10^{-9}`$ m, and (6) no uplift and no NaN. W is the
number of rows where p is deeper than min(p)/2, times Δx, and φ is the mean of p over the rows whose final ice thickness (column mean)
exceeds 1 m, divided by min(p).

```math
L_1(\mathrm{lc}, \mathrm{lc2}) < 0.05,\qquad
L_1(\mathrm{lc0}, \mathrm{lc02}) > 0.05,\qquad
W_{\mathrm{lc}} \ge 2\,W_{\mathrm{lc0}},\qquad
\varphi_{\mathrm{lc}} \ge \varphi_{\mathrm{lc0}} + 0.15,\qquad
\max\Delta z \le 10^{-9}\ \mathrm{m}
```

(5) reads the save because the gridded output Hi has four decimals, and with the 9-point stencil it would read as 0 the ice of the
order of 1e-7 m that enters the cells at the edge of the valley walls (the erosion beneath it is correct) (developer.md §99).

**Configuration 7 (`Check_chan.py`).** $`\Delta\bar s`$ is found from the centres of mass of Hi0000 and Hi9998, and with
$`R_1`$ = ch45w1 / ch0w1, $`R_3`$ = ch45w3 / ch0w3 and $`R_q`$ = ch45w3q / ch0w3 the checks look at (1) the relative difference of
S_total in the five runs, (2) one cell wide, and (3) three cells wide and the 4-neighbour control (that the test can detect this
difference).

```math
\frac{\lvert S_{end} - S_0\rvert}{\lvert S_0\rvert} < 10^{-12},\qquad
\lvert R_1 - 1\rvert < 0.03,\qquad
\lvert R_3 - 1\rvert < 0.05,\qquad
R_q < 0.92
```

**Configuration 3 (`Run.sh`).** `diff -r -I '^! ENCflow restart save' save_min save_minx` reports no difference (all files of the
save agree, except the lines that begin with "! ENCflow restart save"), `cmp result_min/Log.txt result_minx/Log.txt` reports
equality, and `Screen_min.log` has five "(default)" lines.

**Configuration 8 (`restart_check.sh`).** A 24-hour run straight through is compared with runs saved (`f_state_save` = 1) at 43200 s
(12 h) and 45000 s (12.5 h) and continued to 24 h (`f_state_restore` = 1): (1) `state.dat`, `swflow_enc.dat`, `snow.dat` and
`glacier.dat` saved at the end agree under `cmp` (`save_info.txt` contains the date and is not compared), and (2) the 12 rows of
`Log.txt` of the restarted run after its first row agree with the rows of the run straight through at the same times. The Runge column
(the share of steps within the display interval that used the adaptive Runge-Kutta) of the first row after the restart is not
compared, because it is counted again from the start of the restart. 12 h is on the boundary of the glacier update (every hour) and of
the precipitation update (every 60 minutes), and the updates have been done in the step of the save. 12.5 h is on neither boundary;
since the last update, only the melt of the ice surface in every step has advanced. When everything passes, `Run.sh` prints "=== glacier verification
PASS ===".

## Results

![Results: ice thickness of the Halfar dome and the similarity solution, distribution of the error and radius, sector volume ratio](figs/halfar.webp)

**Figure 2** Halfar dome (configurations 1 and 6). (a) The ice thickness of the cells along the grid axis (middle row) and along the
diagonal both lie on the similarity solution at t_fin. (b) Error of configuration 1 (colours clipped at ±2 m). Inside two cells from
the ice margin it is −0.66 to +0.57 m, and the large errors gather in the one-cell-wide band at the margin. (c) Error of all cells
against the distance from the centre. (d) The difference of the sector volume ratio of check (4) from the ratio of the similarity
solution, and the tolerance ±2 %.

![Results: ice thickness and topographic change of the cirque-formation smoke test](figs/cirque.webp)

**Figure 3** Cirque formation (configuration 2). (a)(b) Ice thickness and topographic change after one day (1.4 years of
topographic time). Ice covers the whole cone, and the topography only goes down. (c)(d) Relation to the distance from the summit.
The cells of the axis sectors (blue) and of the diagonal sectors (orange) overlap, and there are no streaks along the grid
directions. At the edge of the domain (beyond 2 km from the summit), ice and avalanche snow pile up against the closed boundary, so
the ice is thicker and the erosion shallower.

![Results: SWE after one day of avalanche redistribution, SWE around circles, coefficient of variation](figs/avalanche.webp)

**Figure 4** Avalanche redistribution (configuration 4). (a) SWE after one day (colours clipped at 2000 mm). Snow moves down the
slopes, decreases near the summit and accumulates where the cone is cut by the edge of the domain. The flat ground at z = 0 in the
four corners keeps the initial 1000 mm. (b) SWE around circles at the same distance from the summit. (c) The coefficient of
variation of check (1) and the tolerance 0.08.

![Results: cross-section of the V-shaped valley, shape of erosion across the valley, difference between grids](figs/lc.webp)

**Figure 5** Erosion coupling length (configuration 5). (b) With gl_lc = 400 m (blue) erosion spreads over the width of the ice,
and Δx = 200 m (dashed) and 100 m (solid) nearly coincide. With the local τb (gl_lc = 0; orange) erosion concentrates at the valley
axis, and the axis gets deeper as the grid is refined. (c) The relative L1 of checks (1) and (4).

![Results: final ice thickness in the 45° valleys, ice thickness along the valley, ratio of the centre-of-mass displacements](figs/chan.webp)

**Figure 6** Ice flow in valleys (configuration 7). (a) Ice thickness in the three-cell-wide valley at 45° after two years. (b) Mean
ice thickness of the valley cells (the vertical dashed lines are the centres of mass of the volume, the dotted line is the initial
centre of mass at 700 m). 0° and 45° (9-point) nearly coincide, and the front of the 4-neighbour control lags. (c) The ratios R of
checks (2) and (3) and the tolerance ranges.

| Configuration | Check | Computed | Tolerance |
|---|---|---|---|
| 1 | (1) mean / maximum error | 0.337 m / 12.21 m | < 4 m / < 45 m |
| 1 | (2) centre error | 0.138 m (similarity solution 177.057 m, computed 177.195 m) | < 6 m |
| 1 | (3) relative difference of S_total | 1.81e-15 | < 1e-7 |
| 1 | (4) difference of the sector ratio | +0.41 % (1.0014; similarity solution 0.9973) | ±2 % |
| 6 | (1)–(4) | 0.316 m / 12.47 m, 0.128 m, 1.81e-15, +0.59 % (1.0032) | as for configuration 1 |
| 2 | (1) max Hi | 92.694 m | > 1 m |
| 2 | (2)(3) min, max Δz | −0.0121 m, 0 | < −0.01 m, ≤ 1e-9 m |
| 2 | (4) NaN | 0 cells | 0 |
| 4 | (1) coefficient of variation (r = 800, 1000, 1200, 1400, 1600 m) | 0.042, 0.034, 0.027, 0.021, 0.017 | < 0.08 |
| 4 | (2) mean SWE at r = 400 m | 408.3 mm | < 900 mm |
| 4 | (3) relative difference of S_total | 0.00e+00 | < 1e-12 |
| 5 | (1) relative L1 with gl_lc = 400 m | 0.0017 | < 0.05 |
| 5 | (4) relative L1 with gl_lc = 0 | 0.1942 | > 0.05 |
| 5 | (2) width W / flatness φ | 1200 m vs 400 m / 0.824 vs 0.516 | at least twice / at least 0.15 larger |
| 5 | (3) decreasing from the axis to the margin | holds for `lc` and `lc2` (does not hold for gl_lc = 0 with Δx = 200 m) | holds |
| 5 | (5)(6) erosion of ice-free cells, uplift, NaN | 0 cells in all four runs, max Δz = 0, 0 cells | none |
| 7 | (1) relative difference of S_total | 1.3e-15 in `ch0w3`, 0.0e+00 in the other four runs | < 1e-12 |
| 7 | (2) R₁ | 1.001 (0° 142.34 m, 45° 142.45 m) | 1 ± 0.03 |
| 7 | (3) R₃ / R_q | 1.019 (145.00 m) / 0.871 (124.00 m) | 1 ± 0.05 / < 0.92 |
| 3 | byte comparison | save and Log.txt agree, 5 "(default)" lines | agree, 5 lines |

- **The Halfar errors appear at the margin.** The largest error is in the cell at r = 632.5 m: 13.3 m computed against 25.6 m of the
  similarity solution. The mean of check (1) is over all 3721 cells including the 1520 ice-free cells (error 0); over the cells with
  ice alone it is 0.570 m. Thin ice also appears beyond the margin of the similarity solution at 637.7 m (up to 4.8 m, 0.05 % of the
  volume; 4.9 m and 0.04 % for configuration 6). Inside two cells from the margin, the error of the 4-neighbour run (configuration 6)
  is −0.82 to +0.43 m.
- **The check with the smallest margin is cirque erosion.** The largest erosion, 0.0121 m, is 1.2 times the tolerance of 0.01 m. The
  largest ice thickness, 92.7 m, is in a cell at the edge of the domain (2000 m from the summit); the ice thickness on the circles
  800–1600 m from the summit is 47–50 m, and 23.5 m at the summit. The coefficient of variation with azimuth on the circles is
  0.0012–0.0040 for the ice thickness and 0.0064–0.0171 for the topographic change; these are not checked. The rock eroded and
  removed from the system is 1.598 × 10⁵ m³ (WARNING line on the standard error of the screen).
- **Shape around the circles of the avalanche.** There are narrow peaks in the grid-axis directions (0°, 90°, …) and the diagonal
  directions (45°, 135°, …), and between them the SWE rises towards the diagonal (at r = 800 m: 834 mm in the axis direction, a
  minimum of 636 mm just beside it, 729 mm just before the diagonal and 794 mm in the diagonal direction). The SWE after one day is
  asymmetric by up to 37 mm under mirroring and 90° rotation. On a perfectly symmetric cone, facets with equal slopes occur side by
  side on the symmetry axes and at the summit cell, and the rule that takes the first facet breaks the symmetry, but the cause of the
  remaining variation has not been isolated (developer.md §45.2). Snow turns into ice by firnification (time constant 1e4 years) at a
  rate of only 2.7e-7 per day (the SWE of the flat ground in the corners is 999.9997 mm).
- **Cross-section of erosion.** With gl_lc = 400 m the Δx = 200 m profile is −0.537, −0.452 and −0.337 m from the axis to the margin.
  With gl_lc = 0 the axis is at −1.534 m (−1.989 m at Δx = 100 m), and there is a step where the margin cell at −0.470 m is deeper than
  the next cell inwards at −0.369 m. This is because the central-difference gradient of the margin cell includes the ground elevation
  of the ice-free neighbour (an ice cliff) (developer.md §45.3). In every run the largest erosion is at the valley axis, and the
  10-year test does not tell whether the cross-section becomes U-shaped.
- **Valley flow.** The 0° valley advances the same distance (142.34 m) whether one or three cells wide. The ice front (h > 0.01 m) is
  at s = 1525 m at 0°, 1556 m in the three-cell-wide valley at 45° and 1485 m in the 4-neighbour control.
- **Equivalence of defaults.** The erosion of configuration 3 is at most 0.0087 m with the default gl_lc = 500 m, and the rock removed
  from the system is 1.127 × 10⁵ m³. This does not reach the tolerance of 0.01 m of check (2) of configuration 2, but configuration 3
  is judged only by the byte comparison (developer.md §45.4).
- **Restart round trip.** Whether saved at 12 h or at 12.5 h, the restarted run agrees with the run straight through in the four
  files of the save at 24 h and in the 12 rows of Log.txt (serially and with MPI on 2 and 4 ranks). In the restart at 12.5 h, the
  Runge column of the row at 13 h is 1.9 % (2.0 % in the run straight through), and the other columns are the same. With the
  elevation factor of precipitation left on (`f_prec_lapse = 1`, the setting of configurations 2 and 3), `state.dat` differs for the
  save at 12 h and the check fails. The elevation factor is applied at the height of the ice surface when the precipitation is made,
  and the precipitation made again at the start of the restart differs from an uninterrupted run
  (the exception in [Suspend and Restart](../../../docs/en/users_guide/restart.md#agreement-with-an-uninterrupted-run); a run not
  included in Run.sh).

Runs not included in Run.sh (controls with the SIA flow on 4 neighbours, `gl_diagratio = 0`; the param was copied and run serially):

| Configuration | Quantity | 9-point (Run.sh) | 4 neighbours |
|---|---|---|---|
| 2 | max Hi / coefficient of variation of the topographic change around circles | 92.694 m / 0.0064–0.0171 | 92.683 m / 0.0078–0.0175 |
| 5 | relative L1 with gl_lc = 400 m | 0.0017 | 0.0026 |
| 7 | centre-of-mass displacement in the one-cell-wide valley at 45° | 142.45 m | 0.000 m (no flow) |

With the avalanche scheme that sends snow to the single cell of steepest descent (D8), the coefficient of variation of configuration
4 becomes 0.23–0.35, and with the scheme that evaluates D from the normal gradient alone (4 neighbours), the difference of the sector
ratio of configuration 1 becomes −5.49 %; both fail the checks (computations in developer.md §45.1 and §45.2; not included in
Run.sh). A slab of ice with cliffs flowing in a 45° valley gives R = 1.10, and agrees within ±1 % when the spacing along the valley is
made equal (prototype in developer.md §99; not included in Run.sh). Configuration 7 uses a smooth mound to keep this difference of
resolution small.

## Limitations

- The SIA has no longitudinal stresses and no valley-wall drag. The Halfar test checks only the deformation on a flat bed; sliding
  and erosion have no comparison with analytical solutions (configuration 2 checks that the run goes through and the signs,
  configuration 5 compares grids).
- The similarity solution has an infinite gradient at the margin, so the error in the one or two margin cells does not decrease
  unless the grid is refined. Thin ice runs ahead beyond the margin.
- The avalanche redistribution moves snow one cell at a time and does not represent the run-out distance or the speed of avalanches.
  Even on a perfect cone, a coefficient of variation of 0.02–0.04 remains.
- A 45° valley has a √2 times coarser resolution along the valley, and at the edges of a three-cell-wide band the reassignment rule
  gives a slightly larger conveyance (R₃ = 1.019; +6.5 % in the three-cell bands of lava flow;
  [Choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) §5).
- The default gl_lc = 500 m is meant for valley glaciers 200–300 m thick; for thin glaciers such as cirque glaciers, lower it to
  about twice the ice thickness ("Erosion coupling length" in the users guide). Running more than a thousand years of erosion with
  the local τb grows grooves in the valley floor and single-cell holes until the computation stops (trial runs in developer.md
  §45.3; not included in Run.sh).
- The largest ice thickness of the cirque run appears at the closed edge of the domain and is not the shape of a cirque glacier.
  Cirque formation on a 10⁴-year scale is not checked.
- The restart round trip is checked without the elevation factor of precipitation, at two save times only. With `f_prec_lapse = 1`
  the runs do not agree (results above).
- Ice temperature and polythermal structure, calving, subglacial hydrology and moraines (eroded rock is removed from the system) are
  not represented. With `gl_morfac` > 1 the exchange between ice and water is the MORFAC approximation
  ([docs/glacier_plan.md](../../../docs/glacier_plan.md) §7, in Japanese).

## How to run

```bash
make
./Run.sh          # builds the inputs, runs configurations 1, 2, 4, 5, 6, 7 and the five Checks, then the byte comparison of configuration 3 and the restart round trip of configuration 8 (about 2 minutes or less with 1 thread)
./Run_MPI.sh 2    # runs configurations 1, 2, 4, 5, 6, 7 with MPI (N ranks; default 2) with the same checks, compares the gridded output with result*_serial/ left by Run.sh, and runs configuration 8
python3 Fig.py    # figures in figs/ (python3 Fig.py en for the English versions in en/figs/)
```

Pass or fail is decided by the five `Check_*.py`, the byte comparison of configuration 3 and `restart_check.sh` of configuration
8; there is no comparison with a reference. `Run_MPI.sh` does not run configuration 3, and runs configuration 8 with the same number of
ranks (both the run straight through and the restart with MPI). `Run.sh` also copies the `result*/` of configurations 1, 2, 4, 5, 6 and 7 to
`result*_serial/`, and `Run_MPI.sh` compares each `result*/*.txt` with them using `cmp`, and prints MISMATCH and fails when they
differ (if `Run.sh` has not been run first, it prints a WARNING and does not compare).

| File | Content |
|---|---|
| `param.txt`, `param_d4.txt` | configurations 1 and 6 (Halfar dome, 9-point and 4 neighbours) |
| `param_cirque.txt`, `param_min.txt`, `param_minx.txt` | configurations 2 and 3 (cirque formation, equivalence of defaults) |
| `param_ava.txt` | configuration 4 (avalanche redistribution) |
| `param_lc.txt`, `param_lc2.txt`, `param_lc0.txt`, `param_lc02.txt` | configuration 5 (erosion coupling length) |
| `param_ch*.txt` | configuration 7 (ice flow in valleys) |
| `Make_input.py` | builds the inputs in `data/` (initial ice thickness of the similarity solution, cone, V-shaped valley and ice, valleys and ice mounds) |
| `Check_halfar.py`, `Check_cirque.py`, `Check_ava.py`, `Check_lc.py`, `Check_chan.py` | checks |
| `restart_check.sh` | configuration 8 (makes copies of `param_min.txt`, runs them and compares the save and Log.txt; called by `Run.sh` and `Run_MPI.sh`) |
| `Run.sh`, `Run_MPI.sh` | execution (serial, MPI) |
| `Fig.py` | figures (setup.webp, halfar.webp, cirque.webp, avalanche.webp, lc.webp, chan.webp) |
| `result*/` | gridded output (Hi, Sw, Z and others) and Log.txt |
| `result*_serial/` | copies of the serial results of configurations 1, 2, 4, 5, 6 and 7 left by `Run.sh` (`Run_MPI.sh` compares the gridded output) |
| `save_lc*/`, `save_min*/`, `save_rs_*/` | saves of configurations 5, 3 and 8 (`glacier.dat` and others; for configuration 8, the run straight through `_all` and the restarts at 12 h and 12.5 h `_b12`, `_m12`) |
| `Screen*.log` | screen output (the checks read the S_total column) |

## Related documents

- [Glacier chapter of the users guide](../../../docs/en/users_guide/glacier.md) — equations and parameters of "Ice flow", "Basal
  sliding and glacial erosion", "Erosion coupling length" and "Avalanche redistribution", and the basis of the defaults
- [Choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) — the 9-point weights (§2.1), isotropy at d = 1/3
  (§2.3), d for glaciers and lava flows (§3)
- [docs/glacier_plan.md](../../../docs/glacier_plan.md) (in Japanese) — design and the known compromises in §7
- [Suspend and Restart](../../../docs/en/users_guide/restart.md) — "Agreement with an uninterrupted run" and the exception of the
  elevation factor of precipitation (configuration 8)
- developer.md §45 (glacier module; §45.1 SIA diffusion coefficient, §45.2 D∞ avalanches, §45.3 erosion coupling length, §45.4
  default of gl_lc), §65 (defaults of snow and glacier), §99 (8-neighbour 9-point stencil for the SIA and lava flow), §7.8 and §7.9
  (precipitation at the start of a restart, and the restart round trip of configuration 8)
- [test/lava](../../lava/en/README.md) — test of lava flow using the same 8-neighbour components
- [examples/glacier_valley](../../../examples/glacier_valley/en/README.md) — example of a valley glacier

## References

[^halfar83]: Halfar, P. (1983): On the dynamics of the ice sheets 2. *J. Geophys. Res.*, 88(C10), 6043–6051. doi:10.1029/JC088iC10p06043.
[^glen55]: Glen, J. W. (1955): The creep of polycrystalline ice. *Proc. R. Soc. Lond. A*, 228, 519–538.
[^hutter83]: Hutter, K. (1983): *Theoretical Glaciology*. Reidel, Dordrecht. (shallow ice approximation)
[^weertman57]: Weertman, J. (1957): On the sliding of glaciers. *J. Glaciol.*, 3, 33–38.
[^tarboton97]: Tarboton, D. G. (1997): A new method for the determination of flow directions and upslope areas in grid digital elevation models. *Water Resour. Res.*, 33, 309–319. (D∞; destinations of the avalanche redistribution)
[^humphrey94]: Humphrey, N. F. and Raymond, C. F. (1994): Hydrology, erosion and sediment production in a surging glacier: Variegated Glacier, Alaska, 1982–83. *J. Glaciol.*, 40, 539–552.
[^kamb86]: Kamb, B. and Echelmeyer, K. A. (1986): Stress-gradient coupling in glacier flow: I. Longitudinal averaging of the influence of ice thickness and surface slope. *J. Glaciol.*, 32, 267–284. (coupling length; guide for the erosion coupling length gl_lc)
