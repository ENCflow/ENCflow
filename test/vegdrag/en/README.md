# test/vegdrag — Uniform flow in a forested channel and backwater of a forest belt (drag of trees and forests)

> English mirror of test/vegdrag/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A constant discharge flows down a straight channel given the drag of trees and forests (`fn_vegdrag1` to `3`,
`fn_vegtop1` to `3` and `f_vegsub` of the geographic information). The depth and velocity of the uniform flow are
compared with the solution of the steady balance of the momentum equation (theoretical values), and the backwater
upstream of a forest belt placed partway along a channel is compared with the solution of the one-dimensional
gradually varied flow equation. The test checks the stacking of the drag over the layers and the layer tops, the two
formulas for fully submerged vegetation, the combination with the void ratio `fn_gv`, the agreement with the building
mechanism ([Choosing the drag of trees and forests](../../../docs/en/users_guide/vegetation.md)), and the resistance
on the margin edges of a forest belt (the mean of the cells on both sides).

There are six uniform-flow configurations and two forest-belt configurations (grid spacings of 10 m and 5 m). In the
six uniform-flow configurations, the depth and velocity of every row in the measurement window agree with the
theoretical values within 1e-4 (the tolerance is 0.5 %). The configuration that gives the same resistance through the
building mechanism yields exactly the same flow as the one that gives it as vegetation. In the forest-belt
configurations, the depth over the compared reach (from 1 km upstream to 400 m downstream of the belt) agrees with
the one-dimensional solution within 0.4 % of the backwater rise (the tolerance is 2 %). The uniform flows of formulas
that multiply the drag by the void ratio, that count the drag up to the layer tops regardless of the depth, or that do
not divide the resistance coefficient by the depth, among others, differ from the theoretical values by 9.6 % or more,
so this test separates them. Putting the same resistance as on the inner edges also on the margin edges of the belt
raises the backwater by 2.6 % on the 10 m grid, which item 10 detects (on the 5 m grid it is 1.3 %, which it does not).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: uniform-flow channel, forest-belt channel, layer structure, theoretical uniform depths and friction slopes](figs/setup.svg)

**Figure 1** Setup and theoretical values. (a) Plan of the channel of the six uniform-flow configurations. Dry ground
12 m above the bed lines a 2000 m long channel. Vegetation is placed uniformly over the whole channel (the green dots
are schematic); the discharge enters at the west end and flows out freely at the east end. (b) Longitudinal section of
the channel of the two forest-belt configurations. The forest belt occupies only x = 2000 to 2300 m of a channel with a
slope of 0.001. The water surface is the theoretical solution of one-dimensional gradually varied flow. (c) Layers of
the five uniform-flow configurations (the width of each band is proportional to $`C_D a`$, and the number is its value)
and the theoretical uniform depth $`h_u`$ (blue line). Layers without a top are cut off at the top of the panel. (d)
Uniform depth without the resistance $`h_0`$ and with it $`h_u`$ for the six configurations. (e) Friction slope against
depth at a fixed discharge per unit width (theoretical values). The depth where a curve crosses the line of the bed
slope S is a uniform-flow depth. For the layers of the layers configuration there is one crossing (1.76 m), while for
layers with crowns 10 times the trunks (trunks 0.05 and crowns 0.5 /m with the same tops, q = 1.5 m²/s; not computed)
there are three: 0.90, 1.09 and 1.64 m ([Theory](#theory)).

| Item | Six uniform-flow configurations | Two forest-belt configurations (belt, beltfine) |
|---|---|---|
| Domain | 2000 m × 60 m (400 × 12 cells, Δx = Δy = 5 m) | 4000 m × 120 m (belt: 400 × 12 cells, Δx = 10 m; beltfine: 800 × 24 cells, Δx = 5 m) |
| Channel | 20 m wide (4 cells), rows 5 to 8 | 40 m wide; rows 5 to 8 for belt, rows 9 to 16 for beltfine |
| Bed slope S | 0.01 (higher in the west) | 0.001 (higher in the west) |
| Roughness n | 0.03 | 0.03 |
| Banks | dry ground 12 m above the channel bed (no vegetation) | the same (40 m on each side) |
| Vegetation | the whole channel; values in the table below | $`C_D a`$ = 0.05 /m in the channel cells at x = 2000 to 2300 m (1 layer, no top) |
| Discharge | section inflow at the west end, Q = q × 20 m (table below) | section inflow at the west end, Q = 40 m³/s (q = 1 m²/s) |
| Downstream end | free outflow at the east edge | free outflow at the east edge |
| Initial depth | 1 m over the whole channel | 1 m over the whole channel |
| Simulated time | 120 min (Δt = 0.2 s; outputs every 40 min, judged on the outputs at 80 and 120 min) | 4 hours (Δt = 0.5 s; judged on the outputs at 2 and 4 hours) |
| Compared reach | x = 300 to 900 m (away from the inflow and from the drawdown at the downstream end) | x = 1000 to 2700 m |

| Configuration | layer $`C_D a`$ (1/m), top (m) | `f_vegsub` | gv | q (m²/s) | $`h_u`$ (m) | $`V_u`$ (m/s) | $`h_0`$ (m) | resistance / friction | What it checks |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| emergent | 0.05, none | 1 | 1 | 1 | 0.645 | 1.550 | 0.486 | 1.6 | one layer without a top (an emergent forest) |
| layers | 0.1, 1; 0.2, 3 | 1 | 1 | 2 | 1.758 | 1.138 | 0.736 | 17 | stacking of two layers (water surface within the crowns) |
| baptist | 0.2, 1 | 1 | 1 | 4 | 1.952 | 2.050 | 1.116 | 5.4 | all layers submerged (formula of Baptist et al.; default) |
| s1 | 0.2, 1 | 0 | 1 | 4 | 2.590 | 1.544 | 1.116 | 16 | all layers submerged (drag up to the vegetation top) |
| porous | 0.1, none | 1 | 0.8 | 2 | 2.050 | 1.220 | 0.842 | 18 | combination with the void ratio `fn_gv` |
| house | buildings gv = 0.8, B = 2 m | — | 0.8 | 2 | 2.050 | 1.220 | 0.842 | 18 | the same resistance as porous through the building mechanism |

"resistance / friction" is the ratio of the vegetation resistance coefficient $`R`$ to the bed-friction coefficient
$`g_v g n^2/h^{4/3}`$ at the uniform depth. baptist and s1 have the same vegetation and the same discharge and differ
only in the formula for fully submerged vegetation. house gives no vegetation; the building void ratio gv = 0.8 and mean
size B = 2 m (`cd` = `kk` = 1) give the same resistance coefficient $`(1 - g_v)/(2B)`$ = 0.05 /m as porous (the
substitution of [Porosity](../../../docs/en/users_guide/vegetation.md#7-porosity), §7 of the guide: fraction occupied
by trees φ = 1 − gv, B = φ/a and $`C_D`$ = 1). The crowns of layers have twice the $`C_D a`$ of the trunks, and there is
a single uniform depth (Figure 1 (e)).

## Theory

**Vegetation resistance coefficient.** With $`(C_D a)_k`$ the $`C_D a`$ of layer k and $`z_k`$ its top
($`z_0 = 0`$), the drag accumulated up to the depth $`h`$ is

```math
D(h) = \sum_k (C_D a)_k \max\left(0,\ \min(h, z_k) - z_{k-1}\right)
```

([Choosing the drag of trees and forests](../../../docs/en/users_guide/vegetation.md) §1). With $`z_\mathrm{top}`$ the
top of the highest layer with drag, the resistance coefficient of a cell when the water surface is below it, or when
`f_vegsub` = 0, is

```math
R = \frac{D\left(\min(h,\ z_\mathrm{top})\right)}{2h}
```

When all layers are submerged and `f_vegsub` = 1, it follows the formula of Baptist et al. (2007)[^baptist07]:

```math
\frac{1}{C_b^2} = \frac{n^2}{h^{1/3}},\qquad
C_r = \frac{1}{\sqrt{1/C_b^2 + D(z_\mathrm{top})/(2g)}} + \frac{\sqrt{g}}{\kappa}\ln\frac{h}{z_\mathrm{top}},\qquad
R = \frac{\max\left(0,\ g/C_r^2 - g/C_b^2\right)}{h}
```

($`\kappa`$ = 0.41. Making the Chézy coefficient of the bed $`C_b`$ from Manning's n is this model's choice; guide §6.)

**Velocity equation.** The equation of the edge-normal velocity $`u`$ receives the resistance obtained by evaluating
the coefficients of the cells on both sides at the edge depth and averaging them. As with the building drag, the
resistance term is not multiplied by the void ratio.

```math
\lambda_m\frac{\partial u}{\partial t}
 = -\,g_v\,g\,\frac{\partial \eta}{\partial s}
   - \left[\,g_v\,\frac{g\,n^2}{h^{4/3}} + \frac{R_c(h) + R_n(h)}{2}\right]\lvert\mathbf{V}\rvert\,u
```

**Balance of uniform flow.** In uniform flow in a uniform channel of slope $`S`$, with the discharge per unit width
over the full width $`q = g_v V h`$,

```math
g_v\,g\,S = \left[\,g_v\,\frac{g\,n^2}{h^{4/3}} + R(h)\right]V^2,
\qquad
V = \frac{q}{g_v\,h}
```

is solved for the theoretical uniform depth $`h_u`$ and velocity $`V_u`$ (`uniform_depth` in `make_init.py`;
bisection; $`R`$ is `veg_coef`, the same formula as `src/m_vegdrag.f90`). Without the resistance it becomes Manning's
formula, and the uniform depth is

```math
h_0 = \left(\frac{q\,n}{g_v\,\sqrt{S}}\right)^{3/5}
```

(`nodrag_depth`). Friction in the two-dimensional shallow-water equations acts only on the bed, so the depth is used in
place of the hydraulic radius.

At a fixed discharge per unit width $`q`$, the friction slope $`S_f = n^2 V^2/h^{4/3} + R(h) V^2/g`$ usually decreases
with depth, and there is one depth with $`S_f = S`$. At depths where the water surface is within the crowns of two
layers ($`z_1 < h < z_2`$), the drag part is $`q^2 D(h)/(2 g h^3)`$ with $`D(h) = c_1 z_1 + c_2 (h - z_1)`$ ($`c_1`$ and
$`c_2`$ are the $`C_D a`$ of the trunks and crowns), and the sign of its derivative with depth just above $`h = z_1`$
is the sign of $`c_2 - 3c_1`$. When the crowns are more than 3 times as dense as the trunks, there is a range where
the friction slope increases with depth (the condition without the bed friction), and the same discharge can have
three uniform depths (the orange curve in Figure 1 (e)). The computation settles on one of them, so layers uses crowns
twice the trunks.

**Backwater of a forest belt.** For the forest-belt configurations, the one-dimensional gradually varied flow
equation[^chow59] with $`R = C_D a/2`$ only inside the belt,

```math
\frac{dh}{dx} = \frac{S - S_f}{1 - F_r^2},\qquad
S_f = \frac{n^2 V^2}{h^{4/3}} + \frac{R\,V^2}{g},\qquad
V = \frac{q}{h},\qquad
F_r^2 = \frac{V^2}{g\,h}
```

is integrated upstream with 4th-order Runge–Kutta from the computed depth of the cell just upstream of x = 2700 m, and
the solution $`h_\mathrm{1D}`$ is compared (`gvf_profile`; steps of 0.5 m or less, split at the belt boundaries). The
uniform depth is 0.969 m outside the belt and 1.728 m inside it, and the flow is subcritical (Fr ≈ 0.33). The water
level rises upstream of the belt (M1 backwater), and downstream of the belt the depth has returned to the uniform depth
at x = 2700 m.

On the grid, $`C_D a`$ is given to the cells whose centres lie in x = 2000 to 2300 m. The coefficient on the margin
edges (x = 2000 m and 2300 m) is the mean of the cells on both sides, half that of a forest cell, so the total
resistance of the belt equals that of a continuous belt 300 m long. Putting the same coefficient as on the inner edges
also on the margin edges is the same as making the belt Δx longer.

| Symbol | Meaning | Unit |
|---|---|---|
| $`u`$, $`V`$ | edge-normal velocity, speed | m/s |
| $`h`$, $`\eta`$ | depth, water level | m |
| $`h_u`$, $`V_u`$ | theoretical uniform depth and velocity | m, m/s |
| $`h_0`$ | uniform depth without the resistance (void ratio only) | m |
| $`h_\mathrm{1D}`$ | depth of the one-dimensional gradually varied flow solution | m |
| $`q`$ | discharge per unit width over the full width | m²/s |
| $`(C_D a)_k`$, $`z_k`$ | product of the drag coefficient and the frontal area per unit volume of layer k (`fn_vegdragK`), top of the layer (`fn_vegtopK`) | 1/m, m |
| $`D(h)`$ | drag accumulated up to the depth h | — |
| $`R`$ | vegetation resistance coefficient of a cell ($`R_c`$, $`R_n`$ are the values of the cells on both sides of an edge) | 1/m |
| $`C_b`$, $`C_r`$ | Chézy coefficient of the bed, Chézy coefficient including the vegetation | m^(1/2)/s |
| $`S_f`$, $`F_r`$ | friction slope, Froude number | — |
| $`g_v`$ | void ratio (`fn_gv`) | — |
| $`\lambda_m`$ | effective inertia coefficient (no effect in steady flow) | — |
| $`S`$, $`n`$, $`g`$, $`\kappa`$ | bed slope, Manning's roughness coefficient (0.03), gravitational acceleration (9.8), Kármán constant (0.41) | —, s/m^(1/3), m/s², — |

## Pass criteria

For the uniform-flow configurations, `Check_vegdrag.py` reads the last two outputs (`H0002` at 80 min and `H0003`,
`V0003` at 120 min) and forms the means $`\bar h_j`$ and $`\bar V_j`$ of each channel row $`j`$ (5 to 8) over the 120
columns of the measurement window (x = 300 to 900 m).

**1. Steady.** In every channel cell of the measurement window, the depths of the last two outputs differ by less than
1 mm (outputs are in units of 0.1 mm).

```math
\max_{i,j}\left\lvert h^{(2)}_{i,j} - h^{(1)}_{i,j}\right\rvert < 10^{-3}\ \mathrm{m}
```

**2. Uniform.** The water-surface slope from the difference between the first and last columns of the window (water
surface = bed + row-mean depth) matches the bed slope.

```math
\left\lvert\frac{S_w}{S} - 1\right\rvert < 0.02,
\qquad
S_w = \frac{\eta_{\mathrm{first}} - \eta_{\mathrm{last}}}{119\,\Delta x}
```

**3. Cross-section discharge.** The sum of $`g_v\,\bar V_j\,\bar h_j`$ over the rows matches the inflow.

```math
\left\lvert\frac{\sum_j g_v\,\bar V_j\,\bar h_j\,\Delta y}{q\,W} - 1\right\rvert < 10^{-3}
```

($`W`$ = 20 m is the channel width.)

**4. Matches the theoretical uniform flow.** In every row, the depth and velocity match the theoretical values within
0.5 %.

```math
\max_j\left\lvert\frac{\bar h_j}{h_u} - 1\right\rvert < 0.005,
\qquad
\max_j\left\lvert\frac{\bar V_j}{V_u} - 1\right\rvert < 0.005
```

**5. The vegetation resistance acts.** The mean depth of the four rows $`\bar h`$ is deeper than the uniform depth
without the resistance $`h_0`$ by at least half of the theoretical increase $`h_u - h_0`$. Without the resistance the
left-hand side is 0.

```math
\frac{\bar h - h_0}{h_u - h_0} > 0.5
```

**6. The same flow through the building mechanism (house).** In every cell of the measurement window, the depth and
velocity of house and porous agree within a relative 1e-6.

```math
\max_{i,j}\left\lvert\frac{h^\mathrm{house}_{i,j}}{h^\mathrm{porous}_{i,j}} - 1\right\rvert < 10^{-6},
\qquad
\max_{i,j}\left\lvert\frac{V^\mathrm{house}_{i,j}}{V^\mathrm{porous}_{i,j}} - 1\right\rvert < 10^{-6}
```

For the forest-belt configurations, the checks read the last two outputs (`H0001` at 2 hours and `H0002`, `V0002` at
4 hours) and form the depth $`\bar h_i`$ of each column $`i`$, averaged over the channel rows. The compared reach is
the columns whose centres run from x = 1000 m to the cell $`i_d`$ just upstream of 2700 m.

**7. Steady.** In every column of the compared reach, the depths of the last two outputs differ by less than 1 mm.

```math
\max_i\left\lvert \bar h^{(2)}_i - \bar h^{(1)}_i\right\rvert < 10^{-3}\ \mathrm{m}
```

**8. Cross-section discharge.** In every column of the uniform reach downstream of the belt (x = 2400 to 2700 m), the
sum of $`V h`$ over the column matches the inflow.

```math
\max_i\left\lvert\frac{\sum_j V_{i,j}\,h_{i,j}\,\Delta y}{Q} - 1\right\rvert < 10^{-3}
```

In the backwater reach the cell-centre $`V h`$ departs from the edge flux in proportion to the water-surface slope (see
the results), so it is not used for the judgement.

**9. Matches the one-dimensional solution.** In every column of the compared reach, the difference between the depth
and the one-dimensional solution is less than 2 % of the backwater rise caused by the belt,
$`\Delta h_\mathrm{1D} = h_\mathrm{1D}(x_a) - \bar h_{i_d}`$ ($`x_a`$ is the centre of the cell just upstream of the
belt).

```math
\frac{\max_i\left\lvert \bar h_i - h_\mathrm{1D}(x_i)\right\rvert}{\Delta h_\mathrm{1D}} < 0.02
```

**10. Backwater rise.** The depth difference between the cell just upstream of the belt and $`i_d`$,
$`\Delta h = \bar h(x_a) - \bar h_{i_d}`$, matches $`\Delta h_\mathrm{1D}`$ within 2 %.

```math
\left\lvert\frac{\Delta h}{\Delta h_\mathrm{1D}} - 1\right\rvert < 0.02
```

If every item of the eight configurations passes, `=== vegdrag checks PASS ===` is printed and `Run.sh` ends with exit
code 0.

## Results

![Results: per-row deviations of the uniform flows, depth profiles of the forest belt and differences from the 1D solution](figs/result.svg)

**Figure 2** Last output. (a) Deviations from the theoretical values of the row-mean depth and velocity in the
measurement window for the six uniform-flow configurations (the four rows are offset sideways). The grey band is the
tolerance of item 4. (b) Longitudinal profiles of the depth averaged over the channel rows for the two forest-belt
configurations, and the one-dimensional gradually varied flow solution (that of the 10 m configuration; it overlaps
that of the 5 m configuration in the figure). The green band is the forest belt. (c) Difference from the
one-dimensional solution divided by the backwater rise $`\Delta h_\mathrm{1D}`$. The grey band is the tolerance of
item 9.

| Configuration | steady difference (m) | $`S_w/S`$ | discharge / Q | $`\bar h/h_u`$ | $`\bar V/V_u`$ | largest row deviation (h, V) | $`(\bar h - h_0)/(h_u - h_0)`$ | Result |
|---|---:|---:|---:|---:|---:|---|---:|---|
| emergent | 0 | 1.000 | 0.99998 | 1.00007 | 0.99991 | 0.00007, 0.00009 | 1.000 | pass |
| layers | 1.0e-4 | 1.000 | 1.00001 | 1.00008 | 0.99993 | 0.00008, 0.00007 | 1.000 | pass |
| baptist | 0 | 1.000 | 1.00000 | 1.00005 | 0.99995 | 0.00005, 0.00005 | 1.000 | pass |
| s1 | 0 | 1.000 | 0.99997 | 1.00002 | 0.99996 | 0.00002, 0.00004 | 1.000 | pass |
| porous | 0 | 1.000 | 0.99999 | 1.00006 | 0.99993 | 0.00006, 0.00007 | 1.000 | pass |
| house | 0 | 1.000 | 0.99999 | 1.00006 | 0.99993 | 0.00006, 0.00007 | 1.000 | pass (item 6 difference 0) |

| Configuration | steady difference (m) | discharge deviation (x = 2400 to 2700 m) | the same over the backwater (x = 1000 to 2700 m; reference) | $`\max\lvert\bar h - h_\mathrm{1D}\rvert/\Delta h_\mathrm{1D}`$ | $`\Delta h_\mathrm{1D}`$ (m) | $`\Delta h/\Delta h_\mathrm{1D}`$ | 1D solution with full resistance on the margin edges (reference) | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| belt (Δx = 10 m) | 1.0e-4 | 8.0e-5 | 3.7e-3 | 0.0035 | 0.4023 | 0.9980 | 1.0258 | pass |
| beltfine (Δx = 5 m) | 1.0e-4 | 7.3e-5 | 1.9e-3 | 0.0017 | 0.4040 | 0.9989 | 1.0129 | pass |

- In all six uniform-flow configurations, the depth and velocity of every row in the measurement window agree with the
  theoretical values within 1e-4 (1/50 of the tolerance 0.005). The cross-section discharge agrees with the inflow
  within 3e-5. The flows of house and porous are identical in every output digit (item 6 difference 0).
- The water surface falls toward the free outflow at the downstream end. The drop exceeds 0.1 % from x ≈ 1980 m in
  emergent, 1840 m in baptist, 1610 m in s1, 1540 m in porous and house, and 1490 m in layers, and the last cell is
  1.002, 0.910, 0.686, 0.634 and 0.637 times $`h_u`$ (only in emergent is the last cell 0.2 % deeper). In no
  configuration does it reach the measurement window (up to 900 m). Near the inflow, the first cell is 0.9989 to
  1.0003 times the theoretical depth and returns within 0.1 % by the second cell.
- At the 40 min output, the depth in the measurement window of layers is up to 1 cm lower than at 80 min (1.6 mm in
  porous) and still rising. It takes time to fill the channel from the initial 1 m to the uniform depth, so steadiness
  is checked on the outputs at 80 and 120 min.
- Uniform depths of the formulas compared (theoretical values solved with the constants of `make_init.py`; not
  computed in Run.sh):
  - A formula that multiplies the drag by the void ratio gives 0.904 times $`h_u`$ in porous.
  - A formula that counts the drag up to the layer tops regardless of the depth gives 1.245 times in layers and 1.327
    times in baptist (= the formula of s1).
  - A formula that does not divide the resistance coefficient by the depth (the same kind of error as the dimension
    error of the building drag coefficient, developer.md §107) gives 0.896, 1.758, 1.206, 1.571 and 1.955 times in
    emergent, layers, baptist, s1 and porous.
  - Not reading the second layer (layer 1 only) gives 0.702 times in layers; swapping the formulas for submerged
    vegetation gives 1.327 times in baptist and 0.753 times in s1.
  - All of them are far outside the tolerance of item 4. The uniform depth without the resistance $`h_0`$ is 0.41 to
    0.75 times $`h_u`$ and fails both items 4 and 5.
- The depth over the compared reach agrees with the one-dimensional solution within 0.35 % of the backwater rise at
  Δx = 10 m and within 0.17 % at Δx = 5 m; the difference decreases in proportion to the grid spacing (Figure 2 (c)).
  The backwater rise is 0.998 and 0.999 times the theoretical one.
- With the same resistance as on the inner edges also on the margin edges, the backwater rise of the one-dimensional
  solution is 2.6 % larger at Δx = 10 m and 1.3 % larger at 5 m (the same as a belt Δx longer). With the 2 % tolerance
  of item 10, it is detected only at Δx = 10 m.
- In the backwater reach, the sum of the cell-centre $`V h`$ over a column departs from the inflow. At Δx = 10 m it is
  +0.26 % in the cell just upstream of the belt and −0.37 % in the cell just downstream (+0.13 % and −0.19 % at
  Δx = 5 m). The departure is proportional to the grid spacing and the water-surface slope and comes from the outputs
  being cell-centre values. Upstream of the belt, where the depth increases downstream, the edge depth is capped at the
  depth of the upstream cell (`f_hcap_upwind` = 1), and the departure equals $`(\bar h_i/\bar h_{i-1} - 1)/2`$. It is
  not an error in mass conservation measured by the edge fluxes. In the uniform reach downstream of the belt it is
  below 1e-4.

## Limitations

- Only the balance of steady uniform and gradually varied flow is checked. Accelerating and decelerating flows, where
  the effective inertia coefficient (added mass) matters, and fast unsteady flows such as tsunamis are not checked.
- The theoretical values use the same formula as `src/m_vegdrag.f90` (`veg_coef` in `make_init.py`). This test checks
  that the formula enters the momentum equation correctly (stacking of the layers, layer tops, the two formulas for
  submerged vegetation, the relation to the void ratio, the averaging on the margin edges); the validity of the
  formula itself (how well the formula of Baptist et al. fits real flows over submerged vegetation, how to choose the
  values of $`C_D a`$) is out of scope. How to compare with experiments and field data, and the accuracy, are in
  [Choosing the drag of trees and forests](../../../docs/en/users_guide/vegetation.md) §6 and §11.
- The vegetation is uniform across the channel and the flow runs only along the x axis. Flow with a forest beside a
  main channel (mixing at the margin) is not checked (guide §11).
- When the crowns are more than 3 times as dense as the trunks and there are several uniform depths, which depth the
  computation settles on is not checked (a property of the equations; the answer depends on the history of discharge
  and depth).
- On the 5 m grid, item 10 does not separate the treatment of the margin edges (results above).
- Overturning and washout of trees (`fn_vegloss`) are not used here ([test/vegloss](../../vegloss/en/README.md)). The drag of trees cannot be used with STG (`f_gridsystem = 1`; the run stops at
  startup).

## How to run

```
make
./Run.sh            # serial (8 configurations; about 25 minutes on 1 thread)
./Run_MPI.sh 2      # MPI (N ranks; default 2); judged by the same Check_vegdrag.py, and state.dat compared byte for byte with the serial run
python3 Fig.py      # draws Figures 1 and 2 in figs/ (English version: python3 Fig.py en, in en/figs/)
```

There is no comparison with a reference. `Check_vegdrag.py` judges pass or fail against the theoretical values. When
`Run.sh` has been run first in the same place, `Run_MPI.sh` compares `save_<configuration>/state.dat` of the eight
configurations byte for byte with the serial results (`save_<configuration>_serial/`).

| File | Contents |
|---|---|
| `make_init.py` | generates the ground, initial depth, vegetation, void ratio and building size, and the theoretical values (`veg_coef`, `uniform_depth`, `nodrag_depth`, `gvf_profile`); shares the configuration constants with `Check_vegdrag.py` and `Fig.py` |
| `param_<configuration>.txt` | parameters of each configuration (emergent, layers, baptist, s1, porous, house, belt, beltfine) |
| `Run.sh`, `Run_MPI.sh` | input generation, runs of the 8 configurations, checks |
| `Check_vegdrag.py` | checks (items 1 to 10) |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | results; the checks use `H0002`, `H0003` and `V0003` for the uniform flows and `H0001`, `H0002` and `V0002` for the forest belts |

## Related documents

- [Choosing the drag of trees and forests](../../../docs/en/users_guide/vegetation.md) — making $`C_D a`$ from stand data, the formulas for submerged vegetation, porosity, limitations
- [Geographic information](../../../docs/en/users_guide/geoinfo.md#drag-of-trees-and-forests) — how to give `fn_vegdrag1` to `3`, `fn_vegtop1` to `3` and `f_vegsub`
- developer.md §188 (implementation of the drag of trees and forests, and the design of this test)
- [test/bldgdrag](../../bldgdrag/en/README.md) (uniform flow with building drag), [test/uniflow](../../uniflow/en/README.md) (uniform flow in a channel of the same shape without vegetation or buildings)

## References

[^baptist07]: Baptist, M. J., Babovic, V., Rodríguez Uthurburu, J., Keijzer, M., Uittenbogaard, R. E., Mynett, A. and Verwey, A. (2007): On inducing equations for vegetation resistance. *Journal of Hydraulic Research*, 45(4), 435–450. (Not read in full; the formula was checked against the Delft3D-FLOW manual and Vargas-Luna 2016.)
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Uniform flow by Manning's law and the gradually varied flow equation)
