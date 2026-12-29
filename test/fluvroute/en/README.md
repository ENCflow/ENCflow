# test/fluvroute — Two ways of distributing bed load (fluv_route): following the water flux carries the right amount of sand in the right direction where the depth varies, grows no checkerboard oscillation, conserves volume, and leaves no sand piled up at a free-outflow edge

> English mirror of test/fluvroute/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This case tests the two ways of distributing bed load over the edges of the 8 directions. `fluv_route = 1` distributes it
along the water flux of the shallow-water edges, and `fluv_route = 0` by the transport direction and the geometric passage
widths. The default is 1. The case compares the amount and the direction of the sand that the two ways carry in a uniform
flow, in a channel with a step and in a straight channel of parabolic cross-section, compares the 2-cell checkerboard
oscillation of the bed in a steep valley whose inflow is uneven across, and checks that a closed box conserves the
sediment volume. In steep straight channels it checks that the sand leaves through a free-outflow edge as it does in
uniform flow and does not pile up at the outlet. The rules are in "Distribution of the bed load over the 8 directions" in
[Sediment and landform change](../../../docs/en/users_guide/geomorph.md) and in §3 of
[the sediment transport supplement](../../../docs/en/users_guide/sediment.md).

In the uniform flow, the 60-minute bed changes differ by 1.0e-4 m in the stretch without the inlet and the downstream end
(the bed change itself is 1.2 mm on average). In the channel whose bed becomes 4 m deeper half-way, the amount of sand that
settles below the step differs by only 0.6 % between following the water flux and the geometric way. In the straight
channel of parabolic cross-section, following the water flux nearly keeps the shape of the cross-section (rms of the
lateral redistribution 0.0055 m), while the geometric way shifts sand to the deep side (0.0502 m). In the steep valley, the
rms of the 2nd difference of the valley floor after 2 hours, in the stretch without the inlet and the downstream end, is
0.0422 m with the geometric way and 0.0033 m when the water flux is followed. Near the two ends, the per-column rms reaches
0.14 m on the inlet side and 0.036 m on the downstream side even when the water flux is followed. The closed box conserves
the sediment volume to a relative 2.0e-13. The beds of four steep channels (slopes 1/50 to 1/143) move by less than 11 mm, up to
the outlet, during 20 hours of feeding the bed-load rate of uniform flow when the water flux is followed (for the one channel
narrower than a cell, the value of its downstream half). With the geometric way the outlet falls by 44 mm at most.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: channel with uniform flow, steep valley, valley cross-section and closed box](figs/setup.webp)

**Figure 1** Setup of the uniform flow, the steep valley and the closed box. (a) uni0 and uni1. A channel of slope 0.01
whose floor spans the full width. The north and south edges are lateral Neumann (the same channel continues outside), so the
flow is uniform across. The dashed frame marks the columns compared in check 1. (b) cross0 and cross1. A steep valley with a 7-cell floor and 31° walls; the inflow is
distributed by conveyance (it gathers towards the valley centre). The dashed frame marks the floor where check 2 takes the
rms. (c) Cross-section of cross. The floor falls towards the centre with a cross slope of 0.01, and the walls carry no
soil. (d) box1. A depth step collapses over a flat movable bed in a box with walls on all 4 edges.

![Setup: long profile of the channel whose bed becomes deeper half-way, and cross-section of the straight parabolic channel](figs/setup_depth.svg)

**Figure 2** Setup of the channels whose depth varies. (a) Long profile of step0 and step1. The bed of a channel that is
uniform across (walls on the north and south edges) becomes 4 m deeper at x = 400 m. (b) Cross-section of para0 and para1: a
parabola with a water surface 60 m wide and a depth of 2 m at the centre. The channel runs straight along the grid, and it is
deepened before the downstream end to hold the sand that leaves.

![Setup: plan of the four steep straight channels](figs/setup_steep.svg)

**Figure 3** Plan of the steep channels (steep0, steep1, steepm0 and steepm1). Four straight channels lie side by side: three are one cell
(10 m) wide and differ only in slope, and one is a river 4 m wide, narrower than a cell (`fn_width`). The depth is that of uniform
flow with the same bed shear stress in every channel. All four flows are fast enough to pass the free-outflow edge at their own
speed (see Theory).

| Item | uni0, uni1 | cross0, cross1 | box1 |
|---|---|---|---|
| Domain | 1200 m × 180 m (60 × 9 cells, Δx = 20 m) | 2000 m × 300 m (100 × 15 cells, Δx = 20 m) | 400 m × 200 m (40 × 20 cells, Δx = 10 m) |
| Terrain | flat floor of slope 0.01 | slope 0.01; a 7-cell floor (rows 5–11, cross slope 0.01 towards the centre) and walls rising 12 m per cell (31°) | flat (z = 10 m) |
| Roughness | n = 0.035 | n = 0.035 | n = 0.025 |
| Soil thickness | 2 m | floor 2 m, walls 0 | 1 m |
| Boundaries | Q = 180 m³/s from all 9 cells of the west edge (split equally), free outflow on the east edge, lateral Neumann on the north and south edges | Q = 200 m³/s from the 7 floor cells of the west edge (by conveyance), free outflow on the east edge, walls on the north and south edges | walls on all 4 edges |
| Initial state | depth 0.66 m | depth 0.5 m (all cells) | 2 m in the west half, 0.5 m in the east half |
| Bed load | MPM (`f_qbform = 2`), d50 = 2 cm, τ*c = 0.047, capacity feed | as uni + bed-slope direction correction (`fluv_slope = 1`) | Ashida–Michiue (`f_qbform = 1`), d50 = 2 mm, bed-slope and secondary-flow direction corrections (`fluv_slope = 1`, `f_secflow = 1`) |
| Time | Δt = 0.5 s, morphology updated every 1 s, 60 min | Δt = 0.5 s, morphology updated every 1 s, 2 hours | Δt = 0.1 s, updated every step, 5 min |
| Output | depth and bed maps every 30 min | the same | at the end |

| Item | step0, step1 | para0, para1 |
|---|---|---|
| Domain | 800 m × 90 m (80 × 9 cells, Δx = 10 m) | 700 m × 110 m (140 × 22 cells, Δx = 5 m; only cells within 42 m of the channel axis are computed) |
| Terrain | flat channel of slope 0.001; from x = 400 m on, a flat bed 4 m deeper | slope 0.002, a parabolic cross-section with a half width of 30 m at the water surface and a depth of 2 m at the centre; deepened from x = 580 m on |
| Roughness | n = 0.03 | n = 0.03 |
| Soil thickness | 20 m | 5 m for x > 60 m |
| Boundaries | Q = 225 m³/s from the west edge (2.5 m²/s, split equally), the uniform-flow level prescribed on the east edge, walls on the north and south edges | Q = 161.5 m³/s from the west edge (by conveyance), level prescribed on the east edge, cells outside the channel are not computed |
| Initial state | uniform-flow depth (1.68 m above the step, 5.68 m below it) | uniform-flow depth |
| Bed load | MPM, d50 = 2 mm, τ*c = 0.05, capacity feed, bed-slope direction correction (`fluv_slope = 1`) | MPM, d50 = 2 mm, τ*c = 0.05, capacity feed; no direction correction |
| Time | Δt = 0.4 s, morphology updated every 2 s, 2 hours (40 hours of bed time with `morfac = 20`) | Δt = 0.25 s, morphology updated every 0.5 s, 1 hour (`morfac = 1`) |

| Item | steep0, steep1, steepm0, steepm1 |
|---|---|
| Domain | 1000 m × 90 m (100 × 9 cells, Δx = 10 m); only the four channels in rows 2, 4, 6 and 8 are computed |
| Terrain | channels of slope 1/50, 1/100, 1/143 and 1/100; the fourth is 4 m wide (the others 10 m) |
| Roughness | n = 0.04 |
| Soil thickness | 5 m |
| Boundaries | Q = 1.5, 3.4, 5.1 and 1.3 m³/s from the west end of each channel, free outflow on the east edge |
| Initial state | uniform-flow depths 0.15, 0.30, 0.43 and 0.30 m |
| Bed load | Ashida–Michiue, τ*c = 0.05, equilibrium feed, bed-slope direction correction (`fluv_slope = 1`); grain size 10 mm in steep0 and steep1, and an equal mixture of 5 mm and 20 mm in steepm0 and steepm1 (mixed sizes, `f_bedmix = 1`) |
| Time | Δt = 0.25 s, morphology updated every step, 1 hour (20 hours of bed time with `morfac = 20`) |

There are 13 configurations. The digit is the value of `fluv_route`; `cross0` refers to `param_cross0.txt` and
`result_cross0/`.

| Configuration | `fluv_route` | Check |
|---|---|---|
| uni0, uni1 | 0, 1 | 1 |
| cross0, cross1 | 0, 1 | 2 |
| box1 | not written (the default, which becomes 1) | 3 |
| step0, step1 | 0, 1 | 4 |
| para0, para1 | 0, 1 | 5 |
| steep0, steep1 | 0, 1 | 6 |
| steepm0, steepm1 (mixed sizes) | 0, 1 | 6 |

## Theory

**The two ways of distributing.** The bed-load flux $`G_k`$ of edge $`k`$ is the bed-load rate per unit width $`q_b`$ (the
MPM formula[^mpm48] or the Ashida–Michiue formula[^ashida72]), computed from the hydraulics averaged over the two cells and
distributed over the 8 directions. `fluv_route = 0` multiplies the projection $`\hat d_k`$ of the transport direction
(including the direction corrections) on the edge normal by the geometric passage width $`w_k`$. `fluv_route = 1` makes
the advective part proportional to the shallow-water edge water flux $`Q_k`$ (the flux the continuity equation used) and
distributes only the direction-correction part by the geometric passage widths (specific to ENCflow; developer.md §152.3 and
§152.8).

```math
G_k^{(0)} = q_b\,\hat d_k\,w_k,
\qquad
G_k^{(1)} = \frac{q_b}{q_w}\,Q_k + q_b\left(\hat d_k - \frac{u_e}{|\mathbf{V}|_e}\right) w_k
```

$`q_w`$ is the mean of the sizes of the discharges per unit width of the cells $`i`$ and $`j`$ on the two sides. Its lower
bound is the discharge per unit width that a cell has when water passes that edge alone ($`w_{x,k}`$, $`w_{y,k}`$ and
$`\ell_k`$ are the weights with which the edge fluxes are combined into the cell flux, and the length of the edge).

```math
q_w = \max\left(\frac{|\mathbf{q}|_i + |\mathbf{q}|_j}{2},\ |Q_k|\,\frac{\sqrt{w_{x,k}^2 + w_{y,k}^2}}{\ell_k}\right)
```

In both cases the bed moves by the Exner equation[^exner25] $`(1 - \lambda)\,A\,\Delta z = -\Delta t \sum_k G_k`$.

**Agreement in uniform flow.** In a uniform flow (depth and velocity the same everywhere), the discharges per unit width of
the two sides are equal, so $`q_w = q`$, and the edge water flux is proportional to the projection of the flow direction and
the passage width (when the diagonal passage width of the shallow-water flow `p_diagratio` and that of the bed load
`fluv_diagratio` have the same default value). The two ways then give the same flux, and the bed change should agree
(check 1).

```math
Q_k = q_w\,\frac{u_e}{|\mathbf{V}|_e}\,w_k
\quad\Longrightarrow\quad
G_k^{(1)} = q_b\,\frac{u_e}{|\mathbf{V}|_e}\,w_k + q_b\left(\hat d_k - \frac{u_e}{|\mathbf{V}|_e}\right) w_k = G_k^{(0)}
```

The uni flow is Manning uniform flow[^chow59] with discharge per unit width $`q`$ = 1 m²/s, depth $`h_n`$ = 0.53 m and
Froude number 0.82.

**A channel whose depth changes along the flow.** In a steady flow that is uniform across, the discharge per unit width
$`q`$ is the same everywhere even where the depth changes. Because $`q_w`$ is the mean of the discharges per unit width of the
two sides, $`q_w = q`$ still holds, $`\sum_k Q_k / q_w`$ is the width that the water passes, and either way carries sand of
$`q_b`$ × width downstream. In step, the shear stress falls below the critical value below the step, where the depth grows
from 1.7 m to 5.7 m, so all the sand that comes from upstream settles below the step. The amount follows from the bed-load
rate $`q_{b0}`$ of the uniform flow above the step (check 4).

```math
V_\mathrm{th} = \frac{q_{b0}\,T_g}{1 - \lambda} = 214.6\ \mathrm{m^2}
```

**A straight channel.** In a straight channel along the grid the flow does not turn, so the sand should not move sideways,
and the shape of the cross-section should be kept (check 5). The geometric way takes the direction of the sand from the cell
velocity $`(u, v)`$. Where the depth varies across the flow, this velocity leans to the deep side compared with the direction
of the discharge: the depth of an edge from a shallow cell to a deep cell is capped by the depth of the shallow side
(`f_hcap_upwind = 1`), so the same discharge gives a larger velocity, and a component to the deep side remains when the
velocities of the 8 directions are combined. Following the water flux uses the discharge itself and is not affected by this
lean.

**The outlet of a steep channel.** When the bed-load rate of uniform flow is fed into a channel of uniform slope, depth and
width, every section carries the same amount, so the bed does not move. The bed-slope term only multiplies the bed load of every
edge that descends downstream by the same factor $`1 + \gamma S`$, so adding it changes nothing.

```math
G = q_b\,B\,(1 + \gamma S),
\qquad
\gamma = \sqrt{\frac{\tau_{*c}}{\mu_s\,\mu_k\,\tau_*}}
```

A free-outflow edge has no cell outside, so the slope at its face is taken from the edge one cell inside in the direction normal
to the boundary (the same bed is assumed to continue outside; specific to ENCflow). Without this term at the face, only
$`1/(1 + \gamma S)`$ of the sand leaves at the outlet, and the missing part settles in the last cell. Where the velocity of the
uniform flow is higher than that of a drop over a free-outflow edge, $`(2/3)^{3/2}\sqrt{g h}`$ (Froude number 0.544), the water
passes the edge at its own speed and does not fix the height of the bed, so even a small difference keeps piling up. The Froude
numbers of the four channels of steep are 0.82, 0.65, 0.58 and 0.65 (check 6). With mixed sizes the same holds for the bed load of
each size ($`\tau_{*c}`$ and $`\tau_*`$ are the values of that size).

**Checkerboard oscillation.** On the ENC grid the diagonal edges join cells of the same parity. The 8-direction flow can
gather water into a chain of deep cells joined diagonally, but the geometric way does not look at which edge the water
passes, so it sends the bed load of the flow gathered in the chain through the axial edges to the shallow cells beside
it, where it deposits. The deep chain grows deeper in a positive feedback, and a 2-cell oscillation of the bed grows
(developer.md §152.3). When the water flux is followed, the sand passes the edges the water passes, so this
feedback should not occur. There is no analytical solution, so check 2 compares the results of the two ways and looks at
the reproduction of this property. The size of the oscillation is measured by the rms of the 2nd difference
$`a_{i,j}`$ along the flow. A 2-cell component of amplitude $`\delta`$ gives $`a = \pm 2\delta`$, and a smooth (straight)
long profile gives $`a = 0`$.

```math
a_{i,j} = z_{i,j} - \frac{z_{i-1,j} + z_{i+1,j}}{2},
\qquad
r = \sqrt{\frac{1}{N}\sum_{i,j} a_{i,j}^2}
```

**Volume conservation.** No sediment enters or leaves the closed box, so the sum of the bed heights does not change (the
cell area is constant).

```math
\sum_{\mathrm{cells}} (z - z_0) = 0
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`G_k^{(0)}`$, $`G_k^{(1)}`$ | bed-load flux of edge $`k`$ (`fluv_route` = 0, 1) | m³/s |
| $`q_b`$, $`q_w`$ | bed-load rate per unit width at the edge (solid volume), water flux per unit width at the edge | m²/s |
| $`\lvert\mathbf{q}\rvert_i`$ | size of the discharge per unit width of cell $`i`$ | m²/s |
| $`w_{x,k}`$, $`w_{y,k}`$, $`\ell_k`$ | weights with which the edge fluxes are combined into the cell flux $`(m, n)`$, length of the edge | m |
| $`Q_k`$ | shallow-water flux of edge $`k`$ | m³/s |
| $`\hat d_k`$ | projection of the transport direction (with the direction corrections) on the edge normal | — |
| $`u_e`$, $`\mathbf{V}_e`$ | normal velocity and velocity vector at the edge | m/s |
| $`w_k`$ | geometric passage width of edge $`k`$ | m |
| $`\lambda`$, $`A`$, $`\Delta t`$ | bed porosity (0.4), cell area, morphological time step | —, m², s |
| $`q`$, $`h_n`$ | discharge per unit width of uni (1), uniform-flow depth | m²/s, m |
| $`z`$, $`z_0`$ | bed elevation, initial elevation | m |
| $`a_{i,j}`$, $`r`$, $`N`$ | 2nd difference along the flow, its rms, number of cells in the rms | m, m, — |
| $`\delta`$ | amplitude of the 2-cell component | m |
| $`q_{b0}`$, $`T_g`$, $`V_\mathrm{th}`$ | bed-load rate of the uniform flow above the step of step, bed time (40 hours), amount of sand that settles below the step (per metre of width) | m²/s, s, m² |
| $`V^{(r)}`$, $`s^{(r)}`$ | computed amount of sand below the step (step), rms of the lateral redistribution (para) | m², m |
| $`G`$, $`B`$, $`S`$, $`h`$, $`g`$ | bed load through a channel of steep, channel width, slope, water depth, gravity | m³/s, m, —, m, m/s² |
| $`\gamma`$, $`\mu_s`$, $`\mu_k`$ | coefficient of the bed-slope term, static and dynamic friction coefficients of the sand (`fluv_mus` and `fluv_muk`; default 1.0 and 0.45) | — |
| $`\tau_*`$, $`\tau_{*c}`$ | dimensionless bed shear stress and its critical value | — |

## Pass criteria

$`\Delta z^{(r)}`$ is the 60-minute bed change of configuration uni*r* (`Z0002.txt` − `Z0000.txt`; the output has 4
decimals), and $`z`$ is the bed output (for cross the 2-hour `Z0004.txt`; for box1, step, para and steep the end save
`state.dat`).

**1. In uniform flow the bed changes of the two ways agree** (uni0, uni1). Over columns 21–55 (without the inlet
transient and the downstream end) and all 9 rows, the largest difference and the mean size of either bed change (near
equilibrium) must be small.

```math
\max_{i = 21..55,\ j = 1..9} \left|\Delta z^{(1)}_{i,j} - \Delta z^{(0)}_{i,j}\right| < 10^{-3}\ \mathrm{m},
\qquad
\max_{r = 0, 1}\ \frac{1}{9 \times 35}\sum_{i = 21}^{55}\sum_{j = 1}^{9} \left|\Delta z^{(r)}_{i,j}\right| < 5 \times 10^{-3}\ \mathrm{m}
```

**2. In the steep valley the oscillation does not grow when the water flux is followed and grows with the geometric way**
(cross0, cross1). $`r`$ is the rms of the 2nd difference over floor rows 5–11 and columns 5–89. The two
thresholds are regression bounds for reproducing the property.

```math
r^{(1)} < 0.005\ \mathrm{m},
\qquad
r^{(0)} > 0.02\ \mathrm{m}
```

**3. The closed box conserves the sediment volume, and the sediment moves** (box1). The screen output at the start must also
show that a run without `fluv_route` uses 1.

```math
\left|\sum (z - z_0)\right| < 10^{-10}\sum \left|z - z_0\right|,
\qquad
\max \left|z - z_0\right| > 10^{-3}\ \mathrm{m}
```

**4. In a channel that becomes deeper along the flow, the amount of sand that reaches the bed below the step agrees between
the two ways** (step0, step1). $`V^{(r)}`$ is the amount of sand settled at x > 400 m (per metre of width). It must also agree
with the theoretical amount $`V_\mathrm{th}`$ within 10 %. Near the inlet the flow is not uniform across and the sand that
enters is more than the uniform-flow value, so the amount below the step is slightly more than the theory.

```math
\left|\frac{V^{(1)}}{V^{(0)}} - 1\right| < 0.02,
\qquad
\max_{r = 0, 1} \left|\frac{V^{(r)}}{V_\mathrm{th}} - 1\right| < 0.10
```

**5. In a straight channel, following the water flux keeps the shape of the cross-section** (para0, para1). The stretch
x = 150–450 m is divided every 10 m; $`s^{(r)}`$ is the rms of the bed change over the width of the water surface (12 rows)
after the mean of each division is subtracted. The threshold for 0 is a bound for reproducing the property.

```math
s^{(1)} < 0.01\ \mathrm{m},
\qquad
s^{(0)} > 0.03\ \mathrm{m}
```

**6. In steep straight channels the bed does not move up to the free-outflow edge** (steep0, steep1, steepm0, steepm1). The bed
change of the four channels must be small. In the channel 4 m wide, the bed near the inlet is scoured (see Results), so only its
downstream half (columns 51–100) is checked. With the geometric way (0) the outlet falls a little at the start of the run,
while the flow accelerates from rest (see Results), so the tolerance is wider.

```math
\max \left|z^{(1)} - z_0\right| < 0.02\ \mathrm{m},
\qquad
\max \left|z^{(0)} - z_0\right| < 0.10\ \mathrm{m}
```

## Results

![Results: bed change in the steep valley and rms of the 2nd difference](figs/result_cross.webp)

**Figure 4** Steep valley (cross). (a)(b) Bed change after 2 hours. The check-2 rms window lies between the dashed lines.
With the geometric way (a), a checkerboard pattern grows downstream of the inlet and just upstream of the downstream end.
(c) rms of the 2nd difference per column (7 floor rows; log scale). The yellow band is the check-2 window; the two ends
outside it are drawn too. (d) Window rms in time. The check uses the 2-hour value.

![Results: bed change in uniform flow, difference between the two ways, and bed change in the closed box](figs/result_uni_box.webp)

**Figure 5** (a) 60-minute bed change of uni (mean of the 9 rows). The yellow band is the check-1 window. (b) Difference
between the two ways (largest of the 9 rows per column; log scale). The grey band is the check-1 tolerance. Differences
smaller than the output rounding (1e-4 m) become 0 and are drawn at the bottom. (c) Bed change of box1 after 5 minutes.

![Results: long profile of the bed in the channel with a step, and bed change across the straight channel](figs/result_depth.svg)

**Figure 6** Channels whose depth varies. (a) Long profile of the bed of step after 40 hours of bed time (mean of the 9
rows). (b) Lateral redistribution across para after 1 hour (what remains of the bed change after the mean change of the
cross-section is subtracted; mean of x = 150–450 m). The geometric way digs the columns just inside the banks and piles that
sand up around the middle.

![Results: bed change of the four steep channels](figs/result_steep.svg)

**Figure 7** Bed change of the steep channels after 20 hours of bed time, with the bed load following the water flux. (a) steep1 (10 mm). (b) steepm1 (mixed sizes). The grey
band is the check-6 tolerance. The dotted part of the channel 4 m wide is its upstream half, which is not checked (the values near
the inlet lie outside the frame).

| Check | Configurations | Value | Result |
|---|---|---|---|
| 1 | uni0, uni1 | largest difference 1.0e-4 m (columns 21–55), mean size of the bed change 0.0012, 0.0012 m | pass |
| 2 | cross0, cross1 | rms 0.0422 m (0), 0.0033 m (1) | pass |
| 3 | box1 | $`\sum (z - z_0)`$ = 2.3e-13 m (relative 2.0e-13 to the sum of absolute values, 1.184 m), largest change 0.0042 m | pass |
| 4 | step0, step1 | sand below the step 222.0 m² (0) and 220.6 m² (1), ratio 0.994; ratios to the theory of 214.6 m² 1.035 and 1.028 | pass |
| 5 | para0, para1 | rms of the lateral redistribution 0.0502 m (0) and 0.0055 m (1) | pass |
| 6 | steep1 | largest bed change 0.0038, 0.0029 and 0.0010 m (slopes 1/50, 1/100 and 1/143), 0.0093 m (1/100, 4 m wide) | pass |
| 6 | steepm1 | 0.0024, 0.0009 and 0.0024 m, and 0.0102 m, in the same order | pass |
| 6 | steep0 | 0.0035, 0.0126 and 0.0198 m, and 0.0444 m, in the same order | pass |
| 6 | steepm0 | 0.0028, 0.0102 and 0.0160 m, and 0.0351 m, in the same order | pass |

- Near the inlet of uni (columns 2–5), the difference between the two ways reaches 1.2e-2 m (Figure 5 (b)). At the
  downstream end (column 60) it is 1.0e-4 m. Near the inlet there is the transient of the capacity feed; the bed rises by up
  to 0.019 m in the mean of the 9 rows (column 4) and by 0.063 m (0) and 0.075 m (1) in single cells. Inside the
  window, both fall by 0.0012 m on average.
- The capacity feed of uni supplies 2798.30 and 2778.14 m³, and the net outflow through the open boundaries
  (out − in) is −104.93 and −109.76 m³ (screen output; negative means deposited in the domain).
- The oscillation of the geometric way (cross0) lies in about 220 m from the inlet (columns 2–11; per-column rms
  0.03–0.22 m) and in about 120 m before the downstream end (columns 95–99; 0.03–0.25 m); the floor between them is smooth
  (Figure 4 (c)). Columns 5–11 give 99.9 % of the sum of squares of the window rms. The window rms keeps growing:
  0.0015, 0.0085, 0.0228 and 0.0422 m every 30 minutes.
- When the water flux is followed (cross1), the 2nd difference is also larger at the two ends outside the window:
  0.06–0.14 m in columns 2–4 just below the inlet and up to 0.036 m in columns 92–99 before the downstream end. The window rms
  also grows slowly: 0.0008, 0.0015, 0.0023 and 0.0033 m. The check looks only at the 2-hour window value.
- Besides the oscillation, the two ways change the cross shape of the floor and the sediment budget (not checked). At
  x = 390 m (column 20), the centre row rises by 0.18 m with 0 and 0.05 m with 1, and the two edge rows of the floor fall by
  0.16 m and 0.11 m. The net outflow through the open boundaries is 1003.22 m³ and 1722.24 m³ (capacity feed 5545.45 m³ and
  5476.93 m³; screen output), and the mean change of the floor is −0.0060 m and −0.0103 m.
- The front of the sand of step advances to 54–58 m from the step, and the rows differ by 3 m (0) and 5 m (1). Without the
  bed-slope direction correction (`fluv_slope = 0`), the front does not advance uniformly across when the water flux is
  followed: on a 5 m grid the rows differ by 47 m (4 m with the geometric way; developer.md §152.8). Use `fluv_route = 1`
  together with the bed-slope correction.
- In the 5 columns just upstream of the front of step, the bed goes up and down every 1–2 columns within a range of 0.9 m with
  either way (Figure 6 (a); the initial step is 4 m high). It does not affect the amount that reaches the bed below the step
  (check 4), so the reason is not examined here.
- With the geometric way, para is dug by 4.8 and 9.8 cm in the 2 columns just inside the banks and rises by 1.8–4.1 cm around
  the middle. When the water flux is followed, every column falls by 0.1–1.4 cm (the mean of the cross-section falls by 0.6 cm
  with either way). Refining the grid to 2.5 m does not remove the scour of the 2 columns just inside the banks (6.4 and 9.2 cm;
  developer.md §152.8).
- The bed change of steep grows slowly from the middle of the channel towards the outlet (Figure 7). Without the bed-slope term at
  the free-outflow face, the same runs pile up 0.13 to 0.61 m in the last cell (developer.md §152.14).
- In the channel 4 m wide of steep, the bed just below the inlet is scoured by 0.45 m (0.49 m in steepm1). The face of an
  inflow segment opens over the full width of the cell, not over the river width, so the velocity in the inflow cell (0.67
  m/s) is lower than that of uniform flow (1.12 m/s), and too little sand passes from it to the next cell. The scour
  spreads slowly downstream; after 20 hours it is 1.0 cm in column 50, half-way along the channel (0.6 cm in steepm1).
- With the geometric way (steep0 and steepm0) the last cell falls by 0.3 to 4.4 cm. It falls at the start of the run. The depth starts
  from its uniform-flow value and the velocity from 0, so during the 1 to 3 minutes in which the flow accelerates, the last cell is
  shallower and faster than uniform flow and too much sand leaves. A free-outflow edge does not fix the bed level, so about three
  quarters of the fall remain after the flow has settled (2.0 of 2.6 cm in the channel with slope 1/143). In trial runs that start from
  the settled flow, the three channels one cell wide do not move by even 0.1 mm, and the outlet of the channel 4 m wide falls by 1.2 mm
  (developer.md §152.15).
- Without the factor of the river width on the sand that passes the outlet, the geometric way digs the outlet of the channel 4 m wide
  down to the bottom of the soil layer (5 m; same section).
- The depth in the uni window is 0.506 m (0) and 0.505 m (1), 5 % shallower than the Manning uniform depth of 0.53 m.
  This case looks only at the difference between the two ways, so this is not checked (the uniform-flow depth is
  checked by [test/uniflow](../../uniflow/en/README.md)).

## Limitations

- With `fluv_route = 1` only the advective part follows the water flux; the bed-slope and secondary-flow direction corrections
  are distributed by the geometric passage widths.
- Agreement in uniform flow holds only when `fluv_diagratio` and `p_diagratio` have the same value. With different values,
  the advective part of `fluv_route = 1` follows the water split (`p_diagratio`).
- In a channel oblique to the grid, a redistribution of 1–3 cm remains in the columns at the staircase banks even when the
  water flux is followed (50–60 % of that of the geometric way; developer.md §152.8). This case looks only at a channel along
  the grid.
- Following the water flux cannot be combined with wave-driven bed load (`f_wfsed = 1`), because bed load carried by waves does
  not follow the water flux. When `fluv_route` is not written it becomes 0 automatically, and when 1 is written the run stops at
  initialisation.
- Check 2 looks at the reproduction of a property, not at a comparison with a theoretical solution. The thresholds are
  regression bounds for one grid, discharge and grain size, and runs longer than 2 hours are not examined.
- The check-2 window leaves out 4 columns on the inlet side and 11 columns on the downstream side. Even with
  `fluv_route = 1`, the per-column rms at these two ends reaches 42 times (column 2 on the inlet side) and 11 times (column 99
  on the downstream side) the window value (see Results). The suppression of the oscillation by `fluv_route = 1` is confirmed
  only in the window without the two ends.
- Check 6 looks only at steep channels, whose flow passes the free-outflow edge at its own speed. In milder channels, with
  a Froude number below 0.544, the water leaves over a drop, so the flow speeds up before the outlet and the bed is
  scoured and falls (by 0.5 to 2.6 m in 8 days in trials with the same gravel and slopes of 1/200 to 1/1000; developer.md
  §152.12). Do not read the bed near the outlet.
- MPI: `./Run_MPI.sh 2` compares the state.dat of the 13 configurations with the serial run byte by byte. On 1 and 4 ranks the
  13 configurations also agree with the serial run (developer.md §152.15; not included in `Run.sh`). When ranks × threads exceeds
  the number of cores, the run becomes so slow that it seems to hang (see
  [Troubleshooting in the installation guide](../../../docs/en/install.md#7-troubleshooting)).
- box1 uses only the way that follows the water flux. Volume conservation of the geometric way is checked by fluv of
  [test/wallsed](../../wallsed/en/README.md), on each side of a beach divided by a wall.

## How to run

```
make
./Run.sh            # serial (13 runs; about 6 minutes on 1 thread)
./Run_MPI.sh 2      # MPI (the same checks and bit-identity with the serial save; keep ranks x OMP_NUM_THREADS <= cores)
python3 Fig.py      # draws Figures 1–7 into figs/ (python3 Fig.py en draws the English version into en/figs/)
```

There is no comparison with a reference. `Check_fluvroute.py` decides pass or fail. `Run.sh` copies the saves to
`save_<configuration>_serial/`, and `Run_MPI.sh` checks that the MPI `save_<configuration>/state.dat` is byte-identical
to it. The nightly CI (.github/workflows/nightly.yml) runs `./Run.sh` and `./Run_MPI.sh 2` in separate jobs. The MPI job
has no serial saves, so it looks only at the checks.

| File | Contents |
|---|---|
| `make_init.py` | generates the terrain, soil thickness, initial depth, computed cells, inflow cells and boundary conditions; shares its constants with `Check_fluvroute.py` and `Fig.py` |
| `param_<configuration>.txt` | parameters of each configuration (13) |
| `Run.sh`, `Run_MPI.sh` | input generation, the 13 runs, checks |
| `Check_fluvroute.py` | checks 1–6 |
| `Fig.py` | Figures 1–7 |
| `Screen_<configuration>.log` | screen output of each configuration (the lines of the capacity feed and of the net outflow through the open boundaries) |
| `result_<configuration>/`, `save_<configuration>/` | results and the end save |

## Related documents

- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) — the `fluv_route` parameter and "Distribution of the bed load over the 8 directions"
- [The sediment transport supplement](../../../docs/en/users_guide/sediment.md) §3 — transport formulas, edge fluxes, the Exner equation
- developer.md §152.3 (formula, implementation, tests), §152.8 (what the flux is divided by, and the survey of the biases of the two ways), and §152.12 and §152.14 (the faces of a free-outflow edge)
- [test/fluvial](../../fluvial/en/README.md), [test/bedmix](../../bedmix/en/README.md) (mixed-size bed load), [test/uniflow](../../uniflow/en/README.md)

## References

[^mpm48]: Meyer-Peter, E. and Müller, R. (1948): Formulas for bed-load transport. *Proc. 2nd Meeting IAHSR*, Stockholm, 39–64.
[^ashida72]: Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams. *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
[^exner25]: Exner, F. M. (1925): Über die Wechselwirkung zwischen Wasser und Geschiebe in Flüssen. *Sitzungsber. Akad. Wiss. Wien, Math.-Naturwiss. Kl.*, 134, 165–204.
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning uniform flow, and subcritical and supercritical flow by the Froude number)
