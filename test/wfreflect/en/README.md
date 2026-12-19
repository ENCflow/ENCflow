# test/wfreflect — reflecting sides of the coastal wave field: the image rule, a basin, a channel and a vertical wall, and half of a symmetric domain

> English mirror of test/wfreflect/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case checks the reflecting side type (`wf_bc_side = 3`) of the coastal wave field (`fn_wavefield`). A reflecting side takes the
value of a virtual sender outside the side from the cell at the position folded back across the side (its image), in the mirrored
directional bin (the method of images). For a basin, a channel and a vertical wall in a uniform depth of 10 m, the case compares the
model with an independent solution (the sweep solution) that `Check_wfreflect.py` obtains by solving the same discrete steady equations
directly with a sweep in the order of propagation, and with the analytical solution for the vertical wall (H = √2 H0, mean direction
along the wall), and checks that no energy is lost by reflection (inflow = outflow in the ledger). For a bathymetry symmetric about a
south-north middle line, it checks that the solution in the north half alone, with its south side reflecting, equals the north half of
the solution in the whole domain. The method is described in the chapter [Coastal wave field](../../../docs/en/users_guide/wavefield.md)
and its [explanation](../../../docs/en/users_guide/wavefield_models.md).

In the five uniform-depth configurations, the largest difference from the sweep solution is 6.3e-8 m (the size of the single-precision
rounding of the output; offshore wave height 1 m), the reflection in the ledger agrees with the sweep solution within a relative 2.3e-8,
and the vertical wall gives H = √2 H0 (difference 2.4e-8 m) and a mean direction of 90° in every cell. In the half of the symmetric
domain, the nine fields (wave height, direction, forcing and others) equal the north half of the whole domain exactly at the start in
still water (with the symmetry line made lateral Neumann instead, the wave height differs by 14.5 %). After 600 s of two-way coupling
with the flow, however, the velocities differ from the whole domain by 11 % (u) and 19 % (v) rms, because the wall of the flow is not a
mirror line.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: side types of the uniform-depth basin, channel and vertical wall, and the image rule on the north side](figs/setup_uniform.svg)

**Figure 1** Uniform-depth configurations and the image rule. (a) Basin (`param.txt`; east, north and south reflect), (b) channel
(`param_chan.txt`; north and south reflect, east absorbs), (c) vertical wall (`param_wall.txt`; east reflects, north and south lateral
Neumann). Thick grey lines are reflecting sides, blue lines incident sides, dashed lines lateral Neumann sides and thin lines absorbing
sides. Black lines are rays of geometric optics. (d) The image rule on the north side. What bin θ of cell A in the first row of the grid
sends out of the grid by the north-east diagonal (blue) returns as the inflow of bin −θ of the neighbouring cell B by the south-east
diagonal (orange). The two arrows cross at a point on the side: a specular reflection with equal angles of incidence and reflection.

![Setup: plan of the symmetric bathymetry and cross-shore sections](figs/setup_sym.webp)

**Figure 2** The symmetric bathymetry. (a) Plan. A shoal 1.2 m high sits in the south-north middle of a beach with a uniform slope of
1/50 (shoreline at x = 200 m); the bathymetry is symmetric about the dashed line (the symmetry line). The orange frame is the half domain
(`param_half.txt` and others; the north half of the whole), whose south side is the symmetry line. Depth contours every 1 m.
(b) Cross-shore sections: the row next to the symmetry line (across the top of the shoal) and the row at the north side (plane slope).

| Item | Uniform depth (basin, channel, vertical wall) | Symmetric bathymetry |
|---|---|---|
| Domain | 1200 m × 200 m (120 × 20 cells; the rotated channel 20 × 120), Δx = Δy = 10 m | 240 m × 240 m (48 × 48 cells); the half 48 × 24 cells; Δx = Δy = 5 m |
| Bathymetry | uniform depth of 10 m (z = −10 m) | $`z = -4 + x/50 + 1.2\,e^{-[(x - 60)^2 + (y_n - 120)^2]/25^2}`$ (m; $`y_n`$ is the distance from the north side); `make_z.py` writes `z_full.txt` and `z_half.txt` |
| Offshore waves | regular waves H0 = 1 m, T = 8 s, 30° (the rotated channel 120°, the mirrored wall 150°) | random waves $`H_{m0}`$ = 1 m, T = 8 s, eastward (0°), directional spreading 20° |
| Wave-field settings | $`N_\theta`$ = 48 directional bins (Δθ = 7.5°; 30° is a bin centre), quasi-steady (`wf_mode = 2`; default), `wf_tol` = 1e-8, iteration limit 4000 | $`N_\theta`$ = 40 (default), `wf_tol` = 1e-8, iteration limit 4000, forcing and Stokes transport (`wf_flow = 2`; the roller is on by default), extended output (`f_wf_outdiag = 1`) |
| Water and flow | still water at level 0; the wave field does not act on the flow | still water at level 0; in the coupled configurations the flow sides are long-wave radiation on the west (`f_bc_w = 2`) and walls on the north and south (default); dt = 0.25 s |
| Output | text and bil (single precision); the regression compares `Log.txt`, `wavefield.csv` and `Wh0001.txt` | bil (single precision) |

There are 19 configurations (parameter files) (the item numbers refer to the section on the pass criteria):

| Configuration | File | Content | Items |
|---|---|---|---|
| Basin | `param.txt` | sides `1, 3, 3, 3` (west incident; east, north and south reflect); compared with the reference | 1, 2, 3, 4 |
| Channel | `param_chan.txt` | sides `1, 0, 3, 3` (east absorbs; north and south reflect) | 2, 3, 4, 5 |
| Channel (stage W3) | `param_chancur.txt` | the channel with the current acting on the waves (`f_wf_current = 1`; still water, so the solution should be the same) | 6 |
| Rotated channel | `param_chanr.txt` | the channel rotated by 90° counterclockwise (20 × 120 cells, sides `3, 3, 0, 1`, 120°); checks the mirror on the east and west sides | 2, 3, 4, 7 |
| Vertical wall | `param_wall.txt` | sides `1, 3, 2, 2` (east reflects; north and south lateral Neumann) | 2, 4, 8 |
| Mirrored wall | `param_wallw.txt` | the vertical wall with east and west swapped (sides `3, 1, 2, 2`, 150°) | 2, 4, 8 |
| Whole | `param_full.txt` | the whole symmetric bathymetry (sides `1, 0, 3, 3`); quasi-steady solution at the start | 9 |
| Half | `param_half.txt` | the north half (sides `1, 0, 3, 3`; the south side = the symmetry line reflects) | 9 |
| Half (Neumann) | `param_halfn.txt` | the north half with the south side lateral Neumann (`1, 0, 3, 2`), for comparison | (report) |
| Coupled (whole, half, half Neumann) | `param_fullf.txt`, `param_halff.txt`, `param_halffn.txt` | 600 s of two-way coupling with the flow (`f_wf_current = 1`, `dt_wave` = 30 s, forcing ramp 60 s) | 10 |
| Frozen forcing (whole, half) | `param_fullz.txt`, `param_halfz.txt` | 600 s of the flow alone under the wave forcing of the start (`f_wf_current = 0`, `dt_wave` = 1e5 s) | 11 |
| Unsteady, restart | `param_unst.txt`, `param_rt1.txt`, `param_rt2.txt` | the basin in the unsteady mode (`wf_mode = 1`, from calm) for 600 s; rt1 runs to 240 s and saves, rt2 restarts and runs to 600 s | 12 |
| Warning | `param_warn.txt` | the channel with the north flow side lateral Neumann (`f_bc_n = 3`) instead of a wall | 13 |
| Stop | `param_bad.txt` | `wf_bc_side = 1, 4, 3, 3` (4 is not a side type) | 14 |

## Theory

**Energy balance and the two-link decomposition.** The steady balance of the energy density $`E_m`$ of directional bin m (centre
$`\theta_m = (m - 1)\Delta\theta`$, counterclockwise from east) is solved with the two-link decomposition (ENCflow's own; explanation
§3), which splits the propagation velocity of a bin non-negatively onto two lattice directions (an axis a and a diagonal b). The discrete
equation of a receiver c is a weighted mean of the values of the senders a and b. In a uniform depth the group velocity $`c_g`$ cancels
and there is no refraction. The uniform-depth configurations have wave heights that do not break (H/h ≤ 0.15) and no bottom friction,
so the dissipation is 0.

```math
(q_a + q_b)\,E_{m,c} = q_a\,E_{m,a} + q_b\,E_{m,b},\qquad
q_a = \Bigl\lvert \lvert p_x\rvert - \lvert p_y\rvert \Bigr\rvert,\quad q_b = \min\bigl(\lvert p_x\rvert,\ \lvert p_y\rvert\bigr),\quad
p_x = \frac{\cos\theta_m}{\Delta x},\quad p_y = \frac{\sin\theta_m}{\Delta y}
```

**Reflecting sides (the image rule; the discretization is ENCflow's own).** When the sender d upstream along link l lies outside the
grid and the side it crosses is reflecting, the value of d is replaced by the value, in the mirrored bin $`m'`$, of the cell $`d^*`$ at
the position folded back across the side (the image), and the rate of the mirrored link $`l'`$ is used. A sender outside the grid lies
one cell from the side, so the image is the sender clamped into the grid.

```math
q_m(l)\,E_{m,d} \;\longrightarrow\; q_{m'}(l')\,E_{m',d^*},\qquad
m' = \begin{cases} \theta \to -\theta & \text{(north and south sides)}\\ \theta \to \pi - \theta & \text{(east and west sides)} \end{cases},\qquad
l' = \begin{cases} \mathrm{NE} \leftrightarrow \mathrm{SE},\ \mathrm{N} \leftrightarrow \mathrm{S},\ \mathrm{NW} \leftrightarrow \mathrm{SW} & \text{(north, south)}\\ \mathrm{E} \leftrightarrow \mathrm{W},\ \mathrm{NE} \leftrightarrow \mathrm{NW},\ \mathrm{SE} \leftrightarrow \mathrm{SW} & \text{(east, west)} \end{cases}
```

The right-hand side is exactly the flux that bin $`m'`$ of the image $`d^*`$ sends out of the grid along link $`l'`$. So the energy that
leaves across a reflecting side returns in full to the position folded back across the side, in the mirrored direction (specular
reflection with a reflection coefficient of 1), and no energy is lost on the side. $`N_\theta`$ is a multiple of 8, so the mirrored
directions are bin centres too. At the start the model checks that the decomposition of each bin is the mirror of the decomposition of
its mirrored bin (the links with a positive rate correspond) and stops if not. At a corner (a sender outside in both x and y) the sender
is folded back across each reflecting side; if no side remains, the image is used; if a side remains, its type (incident, lateral
Neumann, absorbing) is applied to the mirrored bin. The transport of the roller energy follows the same rule. The differences for
refraction (the depth gradient), the forcing (the gradient of the radiation stress) and the current acting on the waves (the velocity
gradient) also take the values outside a reflecting side from the image (depth, $`S_{xx}`$ and $`S_{yy}`$ even; $`S_{xy}`$ and the
velocity component normal to the side change sign).

**Ledger.** A flux leaving across reflecting sides (all sides it crosses reflect) is not counted as boundary outflow; the ledger shows it
in the column `reflected_W` (cumulative `reflected_J` in the unsteady mode). The inflow returning from the image is not counted as
boundary inflow either. Reflection moves energy within the domain, so it does not enter the residual (imbalance) of the ledger. The
diagonal flux at a corner that crosses a reflecting side and a non-reflecting side is treated by the type of the non-reflecting side
and counted as boundary outflow. The column `reflected_W` is written only when there is a reflecting side (without one the ledger is as
before).

**Sweep solution (implemented independently in `Check_wfreflect.py`).** For the five uniform-depth configurations, the discrete
equations above can be solved directly, bin by bin, with a sweep in the order in which the senders are determined (bins whose axis
lattice direction is east from the west column, north from the south row, and so on). Reflection moves energy to bins of other
directions, so the four sweeps are repeated until the values stop changing. The image positions are obtained by folding across the side
(i → 1 − i, i → 2 nx + 1 − i and so on) rather than by the model's "cell clamped into the grid", a different way of writing the same
rule. The model approaches the same solution by pseudo-time iteration (Jacobi type) and stops when the change in one iteration falls
below `wf_tol` × the offshore wave height. The agreement with the sweep solution checks that the rule is coded correctly, not the
physical accuracy of the rule.

**Analytical solution and conservation.** At the vertical wall (north and south lateral Neumann = the same sea continues), the incident
bin $`\theta_0`$ = 30° and the reflected bin 150° overlap uniformly over the whole domain:

```math
E = 2E_0,\qquad H = \sqrt{2}\,H_0,\qquad \bar\theta = \mathrm{atan2}\bigl(\sin 30^\circ + \sin 150^\circ,\ \cos 30^\circ + \cos 150^\circ\bigr) = 90^\circ,\qquad
F_{\mathrm{refl}} = c_g \cos\theta_0\,E_0\,W
```

(A sum of phase-averaged energy; the nodes and antinodes of the phase-resolved standing wave are not represented.) In the channel and
the basin, the reflecting north and south sides only exchange the bins ±30°, so the x flux of the eastward energy equals the incident
flux at every column, and the sum of the energy across each column is 1 times the incident in the channel and 2 times in the basin
(adding the westward energy returning from the east wall).

```math
\frac{1}{n_y}\sum_{j} H_{i,j}^2 = \kappa\,H_0^2,\qquad \kappa = 1\ \text{(channel)},\quad \kappa = 2\ \text{(basin)}
```

**Triangle wave of geometric optics (channel).** The field folded at the side walls unfolds into a strip of period 2W, and the incident
north-east bin (30°) averaged across the channel is a triangle wave in $`s = x\tan\theta_0`$ (W is the width of the channel). The
model's north-east bin is obtained by splitting the energy into the two bins with the wave height and the mean direction
($`E_+ = E\,(1 + \tan\bar\theta/\tan\theta_0)/2`$).

```math
\frac{\langle E_+\rangle(x)}{E_0} = \Bigl\lvert 1 - \frac{s \bmod 2W}{W} \Bigr\rvert,\qquad s = x\tan\theta_0
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`E_m`$, E, $`E_0`$ | energy density of bin m, total energy density, offshore wave energy $`\rho g H_0^2/8`$ (regular waves) | J/m²/rad, J/m², J/m² |
| θ, $`\theta_m`$, $`\theta_0`$, $`\bar\theta`$ | direction of travel, centre of bin m, offshore direction, mean direction (counterclockwise from east) | rad (° in figures and tables) |
| $`N_\theta`$, Δθ | number of directional bins, bin width | —, rad |
| $`p_x`$, $`p_y`$, $`q_a`$, $`q_b`$, $`q_m(l)`$ | direction components normalized by the grid, rates of the axis and diagonal links, rate of link l of bin m | 1/m |
| d, $`d^*`$, m′, l′ | sender outside the grid, its image, mirrored bin, mirrored link | — |
| $`c_g`$ | group velocity (7.17 m/s at a depth of 10 m and a period of 8 s) | m/s |
| H, $`H_0`$, $`H_{m0}`$ | wave height ($`\sqrt{8E/\rho g}`$ for regular waves), offshore wave height, significant wave height | m |
| $`F_{\mathrm{refl}}`$, W, $`n_y`$ | energy flux returned by the wall, width of the channel, number of rows | W, m, — |
| ρ, g, Δx, Δy | density of sea water 1025, gravitational acceleration 9.8, grid spacing | kg/m³, m/s², m |

## Pass criteria

`Run.sh` checks the following 14 items; the case passes when all hold. `Check_wfreflect.py` checks items 2 to 12 on the bil output
(single precision) and the last row of `wavefield.csv`. A failed run of any configuration also stops the case.

**1. Agreement with the reference** (basin; `../Scripts/Run_case.sh`, `Compare_ref.sh`). The numbers in `Log.txt`, `wavefield.csv` and
`Wh0001.txt` of `result/` are compared with those at the same positions in `reference/`, and every printed digit must agree ($`a`$ is the
run, $`b`$ the reference, $`q`$ the last printed digit).

```math
\mathrm{round}\!\left(\frac{\lvert a - b\rvert}{q}\right) = 0
```

**2. Agreement with the sweep solution** (basin, channel, rotated channel, vertical wall, mirrored wall). Over all cells,

```math
\max_{i,j}\ \bigl\lvert H_{i,j} - H_{i,j}^{\mathrm{sw}}\bigr\rvert < 10^{-5}\ \mathrm{m}
```

**3. The sum of the energy across the domain is conserved** (per column in the basin and the channel, per row in the rotated channel).

```math
\max_i\ \Bigl\lvert \frac{1}{n_y H_0^2}\sum_j H_{i,j}^2 - \kappa \Bigr\rvert < 10^{-5}
```

**4. The ledger agrees with the sweep solution and closes** (basin, channel, rotated channel; the vertical wall and the mirrored wall only
the residual). The inflow and the reflection are compared with the rates of the sweep solution times $`c_g\Delta x\Delta y\Delta\theta`$
($`F^{\mathrm{sw}}`$; the CSV has 8 digits). Absorption, breaking, bottom friction and the limit are 0.

```math
\Bigl\lvert \frac{F_{\mathrm{in}}}{F_{\mathrm{in}}^{\mathrm{sw}}} - 1 \Bigr\rvert < 10^{-7},\qquad
\Bigl\lvert \frac{F_{\mathrm{out}}}{F_{\mathrm{in}}} - 1 \Bigr\rvert < 10^{-6},\qquad
\Bigl\lvert \frac{F_{\mathrm{refl}}}{F_{\mathrm{refl}}^{\mathrm{sw}}} - 1 \Bigr\rvert < 10^{-6},\qquad
\frac{\lvert F_{\mathrm{imb}}\rvert}{F_{\mathrm{in}}} < 10^{-6}
```

**5. The triangle wave of geometric optics is followed** (channel). The rms difference (120 columns) between the north-east bin averaged
across the channel and the triangle wave is below 0.1.

```math
\sqrt{\frac{1}{n_x}\sum_i \Bigl(\frac{\langle E_+\rangle_i}{E_0} - \Bigl\lvert 1 - \frac{s_i \bmod 2W}{W}\Bigr\rvert\Bigr)^2} < 0.1
```

**6. The stage W3 path gives the same solution as stage W1** (channel (stage W3)). The wave height differs by less than 1e-5 m,
`reflected_W` by less than a relative 1e-5, the blocking by the current (`blocked_W`) is 0, and the residual of the ledger is below 1e-6
of the inflow.

**7. The rotated channel equals the channel rotated** (rotated channel). Cell (i, j) of the original channel is cell (j, nx + 1 − i) of
the rotated grid.

```math
\max_{i,j}\ \bigl\lvert H^{\mathrm{rot}}_{j,\,n_x + 1 - i} - H_{i,j}\bigr\rvert < 10^{-5}\ \mathrm{m}
```

**8. Analytical solution of the vertical wall** (vertical wall, mirrored wall). The flux returned by the wall is compared after adding the
diagonal flux $`c_g\sin\theta_0 E_0\Delta x`$ of the cell at the north corner (north-east for the vertical wall, north-west for the
mirrored wall), which crosses a reflecting side and a lateral Neumann side and is counted as boundary outflow.

```math
\max\ \bigl\lvert H - \sqrt2\,H_0\bigr\rvert < 10^{-5}\ \mathrm{m},\qquad
\max\ \lvert \bar\theta - 90^\circ\rvert < 10^{-3}\,{}^\circ,\qquad
\Bigl\lvert \frac{F_{\mathrm{refl}} + c_g\sin\theta_0 E_0\Delta x}{c_g\lvert\cos\theta_0\rvert E_0 W} - 1 \Bigr\rvert < 10^{-6}
```

**9. The half domain equals the north half of the whole domain** (whole, half; quasi-steady solution at the start). For the nine fields
wave height Wh, mean direction Wa, amplitude of the wave orbital velocity Wu, breaking dissipation Wb, roller energy Wr, forcing Wfx and
Wfy and Stokes transport Wsx and Wsy, the tolerance is 1e-5 m for Wh, 1e-3° for Wa (the difference wraps at 360°), and 1e-5 of the
largest absolute value in the north half of the whole domain for the others.

```math
\max_{j \le 24,\,i}\ \bigl\lvert \phi^{\mathrm{half}}_{i,j} - \phi^{\mathrm{full}}_{i,j}\bigr\rvert \le \varepsilon_\phi
```

**10. The coupled runs also agree at the start** (coupled whole, half). The same nine fields as in item 9 are compared at the start (still
water) of the configurations coupled with the flow. The differences after 600 s (wave height, direction, velocity, depth) are only
reported, not checked (the wall of the flow is not a mirror line; see the limitations).

**11. With the forcing frozen, the two runs have the same wave field and forcing** (frozen forcing whole, half). The differences of Wh,
Wfx and Wfy after 600 s are 0 (floating-point equality). The differences of the velocity and depth are only reported.

**12. The restart continuation equals the straight run** (unsteady, restart). The rows (6) of `wavefield.csv` of rt2 agree with the rows
of the straight run (unst) at the same times in `in_J`, `out_J`, `storage_J` and `reflected_J` within a relative 1e-12, and
`reflected_J` is positive. `Run.sh` also checks that the saved `state.dat` and `wavefield.dat` and `Wh9998.bil` at 600 s are
byte-identical.

**13. A warning when the flow side is not a wall** (warning). The screen shows
`WARNING: wavefield: the N side reflects the waves (wf_bc_side = 3) but its flow boundary is not a wall`, and the wave height
`Wh0001.bil` is byte-identical to the channel (the warning does not change the run).

**14. A value that is not a side type stops** (stop). The run stops with
`wf_bc_side must be 0 (absorbing), 1 (incident), 2 (lateral Neumann) or 3 (reflecting)`.

## Results

![Results: wave height and mean direction in the basin and the channel, and the north-east bin of the channel against the triangle wave of geometric optics](figs/result_uniform.webp)

**Figure 3** Uniform-depth results. (a) Significant wave height and mean direction (arrows) in the basin. The westward waves returned by
the east wall overlap, and the directions fold at the north and south walls. (b) The channel. The north and south walls swap ±30°, and the
waves leave through the east side. (c) The north-east bin of the channel averaged across. The model (blue) follows the triangle wave of
geometric optics (dashed); the corners of the folds are rounded by numerical diffusion.

![Results: wave height in the whole symmetric domain, the difference of the half domain (lateral Neumann), and south-north sections](figs/result_sym.webp)

**Figure 4** The wave field over the symmetric bathymetry (start, still water). (a) Significant wave height and mean direction in the
whole domain. Waves converge over the shoal and grow on the symmetry line. (b) Difference between the half domain with the symmetry line
made lateral Neumann and the north half of the whole domain (the half domain with the reflecting line differs by 0 in all nine fields, so
its map is omitted). (c)(d) Wave height and mean direction on the south-north section at column i = 19. The reflecting half (circles) and
its mirror overlie the whole domain (line); the lateral Neumann half (dashed) is 0.17 m lower near the symmetry line and its direction is
15° off.

![Results: velocity after 600 s of coupling with the flow, and the cross-shore velocity on the row next to the symmetry line](figs/result_coupled.webp)

**Figure 5** Coupling with the flow (after 600 s). (a)–(c) Speed and direction of the velocity with two-way coupling (north half of the
whole domain, reflecting half, lateral Neumann half). (d)(e) The flow alone under the wave forcing of the start (north half of the whole
domain, reflecting half). The numbers at the top right are the rms of the velocity difference from the north half of the whole domain
(cells deeper than 0.3 m) relative to the rms of the velocity of the whole. (f) Cross-shore velocity on row j = 24 next to the symmetry
line.

| Item | Configuration | Checked quantity | Run | Tolerance |
|---|---|---|---|---|
| 1 | Basin | comparison with the reference (3 files) | agree | all digits |
| 2 | Basin / channel / rotated channel | largest difference from the sweep solution | 6.3e-8 m / 6.0e-8 m / 6.0e-8 m | < 1e-5 m |
| 2 | Vertical wall / mirrored wall | largest difference from the sweep solution | 2.4e-8 m / 2.4e-8 m | < 1e-5 m |
| 3 | Basin (κ = 2) / channel / rotated channel (κ = 1) | largest relative deviation of the energy sum across | 3.3e-8 / 3.7e-8 / 3.7e-8 | < 1e-5 |
| 4 | Basin | inflow, outflow / inflow − 1, reflection, residual / inflow | 1.5600975e6 W (the sweep solution to all 8 digits), −6.4e-8, 1.2278698e7 W (relative 2.3e-8), 3.2e-8 | 1e-7, 1e-6, 1e-6, 1e-6 |
| 4 | Channel / rotated channel | inflow, outflow / inflow − 1, reflection, residual / inflow | 1.5600975e6 W, 0, 5.3593001e6 W (relative −2.1e-9), 1.4e-8 | 1e-7, 1e-6, 1e-6, 1e-6 |
| 5 | Channel | rms difference from the triangle wave (largest) | 0.061 (0.188) | < 0.1 |
| 6 | Channel (stage W3) | difference of the wave height, relative difference of the reflection, blocking | 0, 0, 0 | 1e-5 m, 1e-5, 0 |
| 7 | Rotated channel | difference of the wave height from the channel rotated | 0 | < 1e-5 m |
| 8 | Vertical wall / mirrored wall | $`\lvert H - \sqrt2\rvert`$, direction, (reflection + corner) / incident − 1 | 2.4e-8 m, 0°, 2.7e-8 | 1e-5 m, 1e-3°, 1e-6 |
| 9 | Half | difference of the nine fields (Wh, Wa, Wu, Wb, Wr, Wfx, Wfy, Wsx, Wsy) | all 0 | 1e-5 m, 1e-3°, 1e-5 of the largest |
| 10 | Coupled half (start) | difference of the same nine fields | all 0 | as above |
| 11 | Frozen-forcing half | difference of Wh, Wfx and Wfy after 600 s | 0 | 0 |
| 12 | Restart | relative difference of the ledger rows, `reflected_J` at 600 s | 0, 4.9955e9 J | < 1e-12, > 0 |
| 12 | Restart | `state.dat`, `wavefield.dat`, `Wh9998.bil` | byte-identical | byte-identical |
| 13 | Warning | warning shown, difference of the wave height from the channel | shown, byte-identical | — |
| 14 | Stop | reason of the stop | as expected | — |
| — | Half (Neumann) | difference of the nine fields from the north half of the whole | Wh 0.169 m (14.5 % of the largest), Wa 15.4°, Wu 13.2 %, Wb 40.4 %, Wr 54.7 %, Wfx 38.8 %, Wfy 56.1 %, Wsx 24.1 %, Wsy 80.5 % | not checked |
| — | Coupled half (600 s) | rms velocity difference from the north half of the whole (reflecting / lateral Neumann) | u 11 % / 64 %, v 19 % / 111 % | not checked |
| — | Frozen-forcing half (600 s) | rms velocity difference from the north half of the whole | u 19 %, v 32 % | not checked |
| — | Basin | difference of the reflected flux from geometric optics (east wall + north and south walls) | −0.7 % | not checked |
| — | Uniform depth | quasi-steady iterations (basin, channel, vertical wall) | 319, 171, 318 (residual < 1e-8) | `wf_tol` 1e-8 |

- **No energy is lost by reflection.** In every uniform-depth configuration, absorption, breaking and bottom friction are 0, the outflow
  equals the inflow within a relative 1e-7, and the sum of the energy across is constant within a relative 4e-8. The difference from the
  sweep solution (at most 6.3e-8 m) is the size of the single-precision rounding of the output (half of 1.2e-7 at a wave height of
  1.4 m). The channel and the rotated channel take the same number of iterations and give the same ledger, and their wave heights agree
  exactly on the rotated grid (the mirror on the east and west sides follows the same rule as on the north and south sides).
- **The vertical wall gives H = √2 H0 and a direction of 90° everywhere.** `reflected_W` in the ledger is 1.515061e6 W, 2.9 % below the
  incident flux of 1.560097e6 W. The difference is the diagonal flux of the cell at the north corner (4.5036e4 W), which crosses a
  reflecting side and a lateral Neumann side and is counted as boundary outflow (its image is outside the north side, where the same sea
  continues; the paired inflow enters through the south side). With the corner added, the agreement is a relative 2.7e-8. The inflow of
  1.2323734e7 W in the ledger includes what enters through the lateral Neumann south side.
- **The corners of the triangle wave in the channel are rounded by numerical diffusion.** The north-east bin is darkest at x = 335 m
  (mean across 0.115), whereas geometric optics gives 0 at x = W/tan θ0 = 346 m. The rms difference is 0.061 and the largest, at the
  corners of the folds, is 0.188. This comes from the crosswind numerical diffusion of the first-order upwind two-link decomposition (the
  diffusion coefficient at 30° from the nearest axis is $`0.079\,c_g\Delta`$, 80 % of the largest at φ ≈ 21°; explanation §3), not from
  the reflection rule (the model agrees with the sweep solution). The reflected flux in the basin being 0.7 % below geometric optics is
  probably due to the same rounding, but this has not been separated out.
- **The half domain equals the north half of the whole domain exactly.** In still water at the start, the nine fields agree exactly in
  the single-precision output (difference 0). With the symmetry line made lateral Neumann, no southward waves arrive near the line (the
  same sea is taken to continue beyond the line), so the convergence behind the shoal is weaker: the wave height is up to 0.169 m
  (14.5 %) lower, the direction is 15.4° off, and the forcing differs by 39 to 56 % of its largest value. The inflow in the ledger of the
  half domain is exactly half of the whole (3.8808455e5 W). `reflected_W` is larger than half of the whole (1.146e5 W against half of
  9.77e4 W); the difference is the flux across the symmetry line, which is a flow within the domain in the whole.
- **When coupled with the flow, the half does not equal the whole after 600 s (an unfavourable result).** With two-way coupling, the
  velocity of the reflecting half differs from the north half of the whole domain by u 11 % and v 19 % rms (64 % and 111 % with lateral
  Neumann). The wave height differs by at most 0.014 m (1.2 %) in cells deeper than 0.3 m; the reported largest difference of 0.087 m is
  at a shoreline cell (depth 2 cm or less). Solving the flow alone under the wave forcing of the start, the velocity still differs by
  19 % and 32 % rms (the wave field and the forcing are identical). The flow of the whole domain is symmetric about the line to within
  1e-8 m/s, so the difference comes from the flow boundary (wall) of the half domain. The main cause is probably that the wall of the ENC
  flow has no diagonal edges across the line (edge fluxes are not written, so this has not been confirmed). In the whole domain, the two
  diagonal edges crossing the symmetry line (north-east and south-east) carry onshore flow while their south-north components cancel, so
  the line is not a wall without flow. In the half domain this flow shifts to the axis edges of the row next to the line; in the
  frozen-forcing comparison of Figure 5 (f), the onshore velocity on that row is larger than in the whole for x > 130 m. This difference is
  a limitation of the flow computation, not of the reflecting side of the waves.

## Limitations

- **A wall of the flow is not a mirror line.** As above, a run coupled with the flow on a half domain does not equal the whole domain
  (velocity rms 11 to 32 %). Halving a domain by symmetry is limited to runs of the wave field alone (`wf_flow = 0` or the forcing of the
  start). Solve runs coupled with the flow on the whole domain, or estimate the difference of the half domain before using it. The flow
  has no mirror boundary type (whether to add one is on hold; [open item 00bs](../../../docs/handoff/00bs.md), in Japanese).
- Reflection is specular with a reflection coefficient of 1 only. Reflection coefficients (partial reflection), diffuse reflection and
  reflection at structures or at the edge of land are not handled (land, dry cells and structures inside the domain absorb waves).
  A reflecting side covers the whole length of an outer side of the grid (west, east, north or south).
- The model is phase-averaged, so incident and reflected waves are added as energy, and the nodes and antinodes of the standing wave
  (H from 0 to 2 H0 if phases were resolved) are not represented. H = √2 H0 in front of the vertical wall is that mean.
- The uniform-depth configurations are checked under conditions without breaking, bottom friction or refraction. The combination of
  these with reflecting sides is checked only by the agreement of the half and the whole of the symmetric bathymetry (with breaking,
  roller, refraction and forcing).
- The image of the velocity gradient for the current acting on the waves (stage W3) is checked only by the agreement at the start in
  still water (velocity 0). Comparing the half and the whole with a current, the difference of the flow wall (above) dominates, so the
  image of the gradient cannot be separated out.
- Only one grid spacing (10 m for the uniform depth, 5 m for the symmetric bathymetry) and 48 and 40 directional bins are used. The
  quasi-steady solutions are those stopped at `wf_tol` = 1e-8.

## How to run

```
make
./Run.sh            # serial + comparison with the reference + 14 checks (about 1 minute with 1 thread)
./Run_MPI.sh 2      # MPI (2 ranks; the images of the reflecting sides cross rank boundaries; np <= 10)
python3 Fig.py      # draws Figures 1-5 into figs/ (the English versions: python3 Fig.py en into en/figs/)
```

Pass or fail is decided by the comparison with the reference (item 1), `Check_wfreflect.py` (items 2 to 12) and the comparisons in
`Run.sh` (items 12 to 14). `Run_MPI.sh` checks the basin (items 1 to 4; ULP = 0 against the serial reference) and the other
configurations (items 2 to 12) on N ranks, and compares the restart round trip byte for byte with the straight run at the same number of
ranks. The north side is on the first rank and the south side on the last; the diagonal images on the east and west sides read the halo
rows above and below the band. A human checks the results before the reference is remade with `./Run.sh -u` (absolute rule 1 of
CLAUDE.md).

| File | Content |
|---|---|
| `make_z.py` | generates the symmetric bathymetry `z_full.txt` and `z_half.txt` (the inputs are committed) |
| `param*.txt` | parameters of each configuration (19 files) |
| `Run.sh`, `Run_MPI.sh` | runs and checks (items 1 to 14; MPI 1 to 12) |
| `Check_wfreflect.py` | checks (items 2 to 12; standard library only) and the sweep solution |
| `reference/` | `Log.txt`, `wavefield.csv`, `Wh0001.txt` and `param.txt` to compare with, and the build record (`env/`) |
| `Fig.py` | Figures 1 to 5 |
| `result*/`, `save_*/` | results and saved restart states |

## Related documents

- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) — side types (including reflection), ledger, scope and restrictions on combinations
- [Explanation of the coastal wave field](../../../docs/en/users_guide/wavefield_models.md) §3, §4.4 — two-link decomposition and numerical diffusion, boundaries and wave cells (the image rule of reflecting sides)
- developer.md §90.27 (design and implementation of reflecting sides)
- [test/wfshadow](../../wfshadow/en/README.md) (shadow of a breakwater and the sweep solution), [test/wfcurrent](../../wfcurrent/en/README.md) (coupling with the flow)
- [examples/rip_current_lab](../../../examples/rip_current_lab/en/README.md) (reproduction of a laboratory rip-current experiment; uses reflection on the lateral sides)
