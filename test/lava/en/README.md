# test/lava — lava flow: Huppert similarity solution, Bingham stopping thickness, plastic dome, solidification at a wall and burial of the soil layer, temperature mode, conveyance of valleys

> English mirror of test/lava/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This is the test of the lava flow module (`fn_lavaflow`). It compares the flow of a Bingham fluid in the lubrication
approximation, stopping by the yield stress, solidification by a speed threshold, the temperature mode (cooling by radiation and
convection, advection of heat, a flow that stops as it cools) and the 8-neighbour 9-point stencil of the flow with analytic
solutions, conservation laws and control runs. The equations and inputs are in the
[lava flow chapter of the users guide](../../../docs/en/users_guide/lavaflow.md). There is no comparison with a reference.

Main results: +3.7 % in the radius of the Huppert similarity solution, +7.1 % in the stopping thickness on a slope, +1.3 % in
the centre thickness and −1.3 % in the radius of the plastic dome, and a ratio of 1.018 between the radii of the diagonal and
grid-axis sectors of the shape at rest. The ledgers of lava, heat and water close to machine precision. In the temperature mode,
the temperature of a layer at rest matches the backward Euler recurrence within 4.2e-5 °C, and the same volume erupted at four
times the effusion rate flows 2.07 times as far (1.00 times when isothermal). The crosswind numerical diffusion of the heat
matches the theory within 1 %, and the conveyance ratio of valleys is 1.0000 for one-cell-wide valleys at 0° and 45° and
1.0650 for a three-cell-wide valley at 45°.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Layout (isothermal configurations)](figs/setup.webp)

**Figure 1** Layout (isothermal configurations). (a) Flat bed of configurations 1, 4 and 4' with the vent at the centre (blue:
radius of the similarity solution of configuration 1; orange dashed: radius of the dome of configuration 4; yellow: the
diagonal sectors of check (2) of configuration 4), (b) line vent and test window on the slope of configurations 2 and 3,
(c) line vent in front of the step (wall) of configurations 5 and 6 (yellow: the checked column next to the wall; dotted band:
soil layer of configuration 6), (d)(e) valleys at 0° and 45° of configuration 11 (light colour: valley; yellow: checked range;
orange: vent), (f) the edges in eight directions of the cells of the one-cell-wide valley at 45° (×: edges into the wall).

| Config. | Input | Grid and terrain | Eruption | Lava | Run |
|---|---|---|---|---|---|
| 1 | `param.txt` | 61 × 61, Δx = 1 m, flat | 0.5 m³/s at the centre (31, 31) | η = 2e4 Pa s, τ_y = 0, no solidification | dt 0.5 s, 600 s |
| 2 | `param_ty.txt` | 100 × 8, Δx = 1 m, tanθ = 0.2 (`zinit.txt`) | 0.5 m³/s in total on the 8 cells of column i = 5 for 300 s | η = 2e3 Pa s, τ_y = 2000 Pa, w_sol = 0.005 m/s, v_sol = 5e-4 m/s | dt 0.5 s, 4800 s |
| 3 | `param_min.txt`, `param_minx.txt` | same as configuration 2 | same | `lv_visc` and `lv_vsol` omitted / the defaults 1e4 Pa s and 5e-4 m/s written | same |
| 4 | `param_dome.txt` | 61 × 61, Δx = 1 m, flat | 2 m³/s at the centre (31, 31) for 900 s (1798 m³) | η = 1e6 Pa s, τ_y = 1e4 Pa, no solidification | dt 1 s, 6000 s |
| 4' | `param_dome4.txt` | same as configuration 4 | same | same, with the flow on 4 neighbours (`lv_diagratio = 0`) | same |
| 5 | `param_wall.txt` | 40 × 8, Δx = 1 m, a step 10 m high for i ≥ 31 (`zwall.txt`) | 0.2 m³/s in total on the 8 cells of column i = 28 for 300 s | same as configuration 2 | dt 0.5 s, 4800 s |
| 6 | `param_bury.txt` | the terrain of configuration 5 with a soil layer of 1 m (specific yield 0.2), Green-Ampt infiltration, surface water 5 cm | 0.2 m³/s in total at the vent of configuration 5 for 15–20 min | same as configuration 2 | dt 0.5 s, 6000 s |
| 11 (0°) | `param_ch0w1.txt`, `param_ch0w3.txt` | 100 × 11, Δx = 5 m, gradient 0.1; outside the valley of row j = 6 / 5–7 raised by 20 m | 4.246667 / 12.74 m³/s on the valley cells of column i = 3 | η = 1e3 Pa s, τ_y = 0 | dt 1 s, 500 s |
| 11 (45°) | `param_ch45w1.txt`, `param_ch45w3.txt`, `param_ch45w3q.txt` | 72 × 72, Δx = 5 m, gradient 0.1 in the (1, 1) direction; outside the band \|i − j\| ≤ 0 / 1 raised by 20 m | 3.002847 / 9.008540 m³/s on the band cells of i + j = 8, 9 | same; `ch45w3q` is the 4-neighbour control | same |

![Layout (temperature-mode configurations)](figs/setup_temp.webp)

**Figure 2** Layout (temperature-mode configurations). (a) Layer at rest of configuration 7, (b) two vents with different
eruption temperatures of configuration 8, (c) uniform slope of configuration 9, (d)(e) sheet flows at 0° and 45° of
configuration 10 (orange: vents at 1150 °C; blue: vents at 1050 °C; yellow: checked columns and lines), (f) the two effusion
rates of configuration 9.

| Config. | Input | Grid and terrain | Eruption | Lava and cooling | Run |
|---|---|---|---|---|---|
| 7 | `param_cool.txt` | 4 × 8, Δx = 1 m, flat | on all cells (`cool_cells.txt`), 3.2 m³/s in total during the first update only (10 s) = a layer 1 m thick, 1100 °C | no flow. ε = 0.95, h_c = 70 W/m²/K, c_p = 1150 J/kg/K, air temperature 20 °C, solidification at 800 °C, cooling update 10 s | dt 1 s, 7200 s |
| 7m | `param_coolm.txt` | same | same | the air temperature read from `fn_meteo` (uniform 20 °C) | same |
| 8 | `param_adv.txt` | 41 × 21, Δx = 1 m, flat | 0.5 m³/s each at (11, 11) and (31, 11) for 600 s, 1150 °C and 1050 °C | η = 2e4 Pa s, τ_y = 0, temperature sensitivity 0, no cooling | dt 0.5 s, 900 s |
| 8' | `param_adv0.txt` | same | same | temperature not computed (`f_lvtemp = 0`) | same |
| 9 | `param_run.txt`, `param_run4.txt`, `param_runi.txt`, `param_runi4.txt` | 64 × 8, Δx = 5 m, tanθ = 0.1 (`zrun.txt`) | 1150 °C on the 8 cells of column i = 3, 2 m³/s in total × 40 min (Q) / 8 m³/s × 10 min (4Q) | temperature mode: η_r = 1e3 Pa s, τ_r = 100 Pa (1150 °C), temperature sensitivity 0.04 1/K, ε = 0.95, h_c = 70, solidification at 1000 °C. Isothermal control (runi): η = 1e3 Pa s, τ_y = 2500 Pa, w_sol = 0.005 m/s, v_sol = 5e-4 m/s | dt 1 s, 7200 s |
| 9n | `param_runnz.txt`, `param_run4nz.txt` | the slope of configuration 9 with a fixed perturbation of ±1 mm (`wrk_zrunnz.txt`) | Q and 4Q of configuration 9 | the temperature mode of configuration 9 | same |
| 9r | made by Run.sh from `param_run.txt` | configuration 9 | Q of configuration 9 | saved at 1800 s and restarted to 7200 s | same |
| 10 | `param_x0.txt`, `param_x0m.txt`, `param_x45.txt`, `param_x45m.txt` | 0°: 60 × 20, 45°: 60 × 60, Δx = 5 m, gradient 0.1 | 0°: 5 m³/s each on the north and south halves of column i = 3; 45°: 9.9 m³/s each on 14 cells each of i + j = 33. 1150 °C and 1050 °C | η = 2e4 Pa s, τ_y = 0, temperature sensitivity 0, no cooling. 4 neighbours. Heat advection by first-order upwind (x0, x45) and MUSCL (m) | dt 2 s, 3000 s |
| 10d | `param_x0d.txt`, `param_x0dm.txt`, `param_x45d.txt`, `param_x45dm.txt` | same as configuration 10 | same | the same, with the flow on the 8-neighbour 9-point stencil (d = 1/3) | same |

The values are for the test, not the defaults (ρ = 2600 kg/m³, g = 9.8 m/s²). The flow uses the default 8-neighbour 9-point
stencil (`lv_diagratio = 1/3`); configurations 4' and 10 and `ch45w3q` of configuration 11 state 4 neighbours (0) explicitly.
Heat advection uses the default MUSCL (`f_lvtemp_scheme = 3`); only x0, x45, x0d and x45d of configurations 10 and 10d state
first-order upwind (1) explicitly. The effusion rates of configuration 11 are the discharge $`W \rho g S/(3\eta)`$ of a
uniform flow 1 m thick.

## Theory

**Flow law.** The discharge per unit width at an edge follows the lubrication approximation of a Bingham fluid[^liu89][^balmforth00].

```math
q = \frac{\rho g S}{6\eta}\,(h - h_0)^2\,(2h + h_0), \qquad h_0 = \frac{\tau_y}{\rho g S}
```

An edge with $`h \le h_0`$ does not flow, and with $`\tau_y = 0`$ the law is the Newtonian $`q = \rho g S h^3/(3\eta)`$. $`S`$ is
the magnitude of the gradient of the lava surface, and the discharge across an edge is $`q`$ times $`S_n/S`$. The gradient along
the edge is taken from cells with lava only (ENCflow's own; developer.md §51.4). The flow uses the 8-neighbour 9-point stencil:
it gives $`1 - d`$ to the axis edges and $`d/2`$ to each diagonal edge, and reassigns the share of a diagonal blocked by the
ground to the axis edges according to the lava thickness, or to the diagonal edges where both sides of the axis are blocked (the
same rule as surface water; ENCflow's own; developer.md §99).

**Huppert similarity solution (configuration 1).** The radius of a viscous gravity current of a Newtonian fluid spreading from
one point of a flat bed at a constant discharge $`Q`$ is given by the following expression[^huppert82] ($`\nu = \eta/\rho`$).
$`r_N`$(600 s) = 12.13 m and $`r_N(600)/r_N(300) = \sqrt2`$.

```math
r_N(t) = 0.715 \left(\frac{g Q^3}{3\nu}\right)^{1/8} t^{1/2}
```

**Stopping thickness (configurations 2 and 3).** When the lava surface is parallel to a slope of gradient $`\tan\theta`$, lava
thinner than $`h_\infty`$ does not flow. Solidification moves the lava of a cell whose largest edge speed falls below
`lv_vsol` = $`v_{sol}`$ into the ground z at the rate `lv_wsol` = $`w_{sol}`$. The thickness at which the mean speed $`q/h`$ equals
$`v_{sol}`$ (the right-hand expression; the estimate of developer.md §51.3) is 0.4124 m, 5.1 % thicker than $`h_\infty`$ =
0.3925 m (the value that Fig.py draws in Figure 3 (c)).

```math
h_\infty = \frac{\tau_y}{\rho g \tan\theta}, \qquad h = h_\infty + \sqrt{\frac{6\eta\, v_{sol}\, h}{\rho g \tan\theta\,(2h + h_\infty)}}
```

**Plastic dome (configurations 4 and 4').** The shape of lava that has stopped on a flat bed, held by its yield stress, is given
by the following expression[^blake90]. From the volume $`V = (8\pi/15)\sqrt{a}\,R^{5/2}`$ = 1798 m³ and $`a`$ = 0.7849 m,
$`R`$ = 17.11 m and the centre thickness $`H = \sqrt{aR}`$ = 3.665 m. Since yielding is judged with the magnitude of the
gradient, the shape should be the same in the grid-axis and diagonal directions.

```math
h(r)^2 = a\,(R - r), \qquad a = \frac{2\tau_y}{\rho g}
```

**Solidification at a wall and burial of the soil layer (configurations 5 and 6).** The stopping test does not count inflow edges
whose sender has no lava (zero discharge) (developer.md §51.5). The soil layer of a solidified cell is set to sd = 0 and buried
under the lava, and the groundwater of the soil layer is moved to the surface (the total water is conserved; developer.md §51.6).

**Cooling (configuration 7).** In the temperature mode (`f_lvtemp = 1`), the lava column cools by the surface heat flux $`F`$.
The equation is solved by backward Euler at every update interval `dt_lavaflow_c` (10 s), and the lava of a cell whose
depth-mean temperature is at or below the solidification temperature is moved into z as a whole column. The cooling time
constant $`\rho c_p h_l/(dF/dT)`$ is 79 min at 1100 °C.

```math
\rho c_p h_l \frac{dT_l}{dt} = -F, \qquad F = \varepsilon \sigma_{SB} \left(T_{l,K}^4 - T_{a,K}^4\right) + h_c (T_l - T_a)
```

**Heat advection (configuration 8).** The heat $`h_l T_l`$ is carried with the edge discharges, so without cooling the total heat
stays at the erupted $`\sum_k V_k T_k`$ and the temperature stays between the two eruption temperatures. With zero temperature
sensitivity the flow is the same as in the isothermal run.

**A flow that stops as it cools (configurations 9, 9n and 9r).** In the temperature mode the viscosity and the yield stress are
exponential functions of temperature[^costa05] (using the same form for the yield stress is a simplification of ENCflow).
Observations show that, for the same volume, a flow with a higher effusion rate is longer[^walker73]. When isothermal, the length
is set by the volume and the stopping thickness and does not depend on the effusion rate (about 122 m for a stopping thickness
of 0.98 m, a width of 40 m and 4800 m³).

```math
\eta(T) = \eta_r\, e^{-\beta (T - T_r)}, \qquad \tau_y(T) = \tau_r\, e^{-\beta (T - T_r)}
```

**Crosswind numerical diffusion of the heat (configurations 10 and 10d).** When heat is carried by first-order upwind, a
temperature front in a flow oblique to the grid smears across the flow[^dvdm76]. The crosswind diffusion coefficient
$`D_\perp`$ of the modified equation on 4 neighbours depends on the flow direction $`\theta`$: 0 at 0° and
$`(\sqrt2/4)\,u\Delta x`$ = 0.354 $`u\Delta x`$ at 45°. On the 9-point stencil,
$`D_\perp/(u\Delta x) = (1-d)F(\theta) + d\sqrt2\,F(\theta - 45°)`$ ($`F`$ is the 4-neighbour value), which gives 0.1667 at
0° and 0.2357 at 45° for d = 1/3 (the expression is ENCflow's derivation; developer.md §97 and §99). The width $`\sigma`$ of a
front of error-function shape grows as $`\sigma^2 = 2D_\perp s/u`$.

```math
\frac{D_\perp}{u\Delta x} = \frac{1}{2}\left(\lvert\cos\theta\rvert \sin^2\theta + \lvert\sin\theta\rvert \cos^2\theta\right), \qquad \sigma = \sqrt{\pi}\int \theta_T (1 - \theta_T)\, dn
```

**Conveyance of valleys (configuration 11).** The conveyance ratio $`k`$ is obtained from the thickness $`h`$ of a uniform
flow. $`W`$ is the number of valley cells × Δx at 0° and the number of lines × Δx/√2 at 45°. The model has no side-wall
resistance, so $`k = 1`$ is the correct value. On 4 neighbours, the three-cell-wide valley at 45° flows only through the zigzag
of axis edges, giving $`k = 2/3`$, and the one-cell-wide valley is connected only at corners and does not flow. With the
reassignment of the 9-point stencil, the axis edges on the margins of the three-cell-wide band receive shares directed across
the valley, and for a uniform thickness $`k = 1 + d/6`$ (+5.6 %) (the derivation of developer.md §99).

```math
k = \frac{Q}{W\,(\rho g/3\eta)\,h^3 S}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`h`$ ($`h_l`$) | lava thickness (output hl) | m |
| $`h_0`$ | minimum thickness for yielding | m |
| $`S`$ | magnitude of the gradient of the lava surface | − |
| $`\rho`$ | density of the lava (2600) | kg/m³ |
| $`\eta`$, $`\nu`$ | viscosity, kinematic viscosity $`\eta/\rho`$ | Pa s, m²/s |
| $`\tau_y`$ | yield stress | Pa |
| $`Q`$ | effusion rate | m³/s |
| $`v_{sol}`$, $`w_{sol}`$ | speed threshold of the stopping test, solidification rate | m/s |
| $`a`$, $`R`$, $`H`$ | shape coefficient, radius and centre thickness of the dome | m |
| $`T_l`$, $`T_a`$ | depth-mean temperature of the lava, air temperature (subscript K: absolute temperature) | °C |
| $`\varepsilon`$, $`\sigma_{SB}`$ | effective emissivity, Stefan–Boltzmann constant | −, W/m²/K⁴ |
| $`h_c`$, $`c_p`$ | convective heat transfer coefficient, specific heat | W/m²/K, J/kg/K |
| $`\eta_r`$, $`\tau_r`$, $`T_r`$, $`\beta`$ | viscosity and yield stress at the reference temperature, reference temperature, temperature sensitivity | Pa s, Pa, °C, 1/K |
| $`D_\perp`$ | crosswind numerical diffusion coefficient | m²/s |
| $`u`$, $`\theta`$ | flow speed $`q/h`$, flow direction | m/s, ° |
| $`d`$ | diagonal share of the flow (`lv_diagratio`) | − |
| $`\sigma`$, $`\theta_T`$ | width of the temperature front, normalized temperature $`(T - 1050)/(1150 - 1050)`$ | m, − |
| $`s`$, $`n`$ | distance along the flow from the vent, crosswind coordinate | m |
| $`k`$, $`W`$ | conveyance ratio, width of the valley | −, m |

## Pass criteria

`Check_lava.py` judges with the following inequalities. The lava ledger is checked in configurations 1, 2, 4, 4', 5, 6, 8, 9,
9n, 10, 10d and 11 as the difference between the injected volume $`V_{in}`$ (the sum of $`Q\,dt`$ over the ticks) and the
volume of lava and solidified lava.

```math
\left\lvert \textstyle\sum (h_l + \Delta z)\,A - V_{in} \right\rvert < 10^{-8}\, V_{in}
```

**Configuration 1 (huppert).** $`r_A = \sqrt{NA/\pi}`$ ($`N`$ is the number of cells with hl > 0.01 m) is compared with the
similarity solution, and the growth law is checked with the ratio between 600 s and 300 s (distribution output Hl0002).

```math
\frac{\lvert r_A - r_N \rvert}{r_N} < 0.10, \qquad \frac{\lvert r_A(600)/r_A(300) - \sqrt2 \rvert}{\sqrt2} < 0.05
```

**Configuration 2 (bingham) and configuration 3.** The mean and the coefficient of variation CV of hl + dz over all cells of the
test window i = 15–35, the solidified fraction and the largest dz are checked. For configuration 3, Run.sh confirms that
`save_min` and `save_minx` agree except for the lines starting with `! ENCflow restart save`, that `Log.txt` agrees, and that
`Screen_min.log` has two "(default)" lines.

```math
\frac{\lvert \langle h_l + \Delta z\rangle - h_\infty \rvert}{h_\infty} < 0.20, \qquad \mathrm{CV} < 0.15, \qquad \frac{\sum \Delta z\, A}{V_{in}} > 0.7, \qquad \max \Delta z > 0.2\ \mathrm{m}
```

**Configurations 4 and 4' (dome).** In the sectors whose bearing from the vent is within 22.5° of a grid axis and in the diagonal
sectors, the area-equivalent radius $`\sqrt{2NA/\pi}`$ is obtained from the number of cells with hl > 0.01 m and compared; the
centre thickness, the overall area-equivalent radius $`r_A`$ and the RMS error over the cells with r < R are compared with the
analytic solution.

```math
\left\lvert \frac{r_{diag}}{r_{axis}} - 1 \right\rvert < 0.05, \qquad \frac{\lvert h_c - H\rvert}{H} < 0.05, \qquad \frac{\lvert r_A - R\rvert}{R} < 0.05, \qquad \mathrm{RMS} < 0.05\,H
```

**Configuration 5 (wall) and configuration 6 (bury).** Configuration 5 checks the solidified fraction and hl and dz in all rows of
the column i = 30 next to the wall. Configuration 6 checks that sd = 0 and hg = 0 in all cells with dz > 0, that sd stays at
1 m in all other cells, and that the total water $`W = \sum (h + h_{rs} + h_g) A`$ stays at the initial 16 m³.

```math
\frac{\sum \Delta z\, A}{V_{in}} > 0.999, \qquad \max_{i=30} h_l \le 0, \qquad \min_{i=30} \Delta z > 0.5 \max \Delta z, \qquad \lvert W - W_0 \rvert < 10^{-9} W_0
```

**Configuration 7 (cool) and 7m.** In the distribution outputs before the update $`n_{sol}`$ at which the recurrence reaches the
solidification temperature, Tl must be uniform and match the recurrence value $`T_n`$, the temperature drop must match the exact
solution $`T_{ex}`$ (RK4, step 0.5 s), and hl must be 1 m; in the later outputs and the final save, hl = 0, Tl = 0 and dz = 1 m.
For the heat ledger, the residual in the screen output (relative to the erupted heat) is checked, and the erupted, radiated,
convected and solidified heat must be within a relative 2e-4 of the recurrence values. For configuration 7m, Run.sh confirms
that the three save files agree with configuration 7.

```math
\max T_l - \min T_l \le 2\times10^{-4}\ {}^\circ\mathrm{C}, \qquad \lvert T_l - T_n \rvert \le 2\times10^{-4}\ {}^\circ\mathrm{C}, \qquad \frac{\lvert (T_v - T_n) - (T_v - T_{ex}) \rvert}{T_v - T_{ex}} < 0.01, \qquad \lvert r_{heat} \rvert < 10^{-12}
```

**Configuration 8 (adv) and 8'.** Heat conservation, the residual in the screen output, the temperature range of all cells with
lava, Tl = 0 in cells without lava, and at least one mixed cell (1051 < Tl < 1149 °C) are checked. For configuration 8',
Run.sh confirms that lavaflow.dat and state.dat agree with configuration 8.

```math
\frac{\lvert \sum h_l T_l A - \sum_k V_k T_k \rvert}{\sum_k V_k T_k} < 10^{-9}, \qquad \lvert r_{heat}\rvert < 10^{-12}, \qquad 1050\,(1 - 10^{-12}) \le T_l \le 1150\,(1 + 10^{-12})
```

**Configuration 9 (run), 9n (runnz) and 9r (heat).** The ledgers of the four runs (two for 9n), solidification of the whole
volume (max hl = 0 in the temperature mode; solidified fraction above 0.999 when isothermal) and the heat residual of the
temperature mode are checked. The flow length is $`L = (i_f - 3)\,\Delta x`$ ($`i_f`$ is the most downstream column where the
row mean of the deposit exceeds 0.05 m). For configuration 9r, Run.sh confirms that the three save files agree with
configuration 9, and the heat residual of the restarted run is checked.

```math
\frac{L(4Q)}{L(Q)} > 1.5\ (\text{temperature}), \qquad \left\lvert \frac{L(4Q)}{L(Q)} - 1 \right\rvert \le 0.1\ (\text{isothermal}), \qquad \lvert r_{heat}\rvert < 10^{-12}
```

**Configuration 10 (xdiff) and 10d (xdiff8).** The ledgers, heat conservation (relative 1e-9) and residuals of the four runs of
each are checked. On 4 neighbours at 0°, all 60 cells of the columns i = 10, 20 and 30 must have lava, with temperatures within
1e-9 °C of the eruption temperature of their own side. At 45° (and at 0° in 10d), $`\sigma`$ is obtained on the check lines
(at 45° the antidiagonals i + j = 37, 43, 53 and 63 with |n| ≤ 70 m; at 0° the columns i = 10, 20 and 30), and
$`D_\perp = u\,\Delta(\sigma^2)/(2\Delta s)`$ ($`u = q/\bar h`$, where $`\bar h`$ is the mean thickness of the cells on both
sides of the front) is derived from the first and last lines and compared with the theoretical value $`D_{th}`$ (√2/4 at 45°
in 10; the 9-point expression above in 10d). MUSCL must be below 0.25 times first-order upwind, and the temperatures of all
cells with lava must be 1050–1150 °C.

```math
\lvert D_\perp/(u\Delta x) - D_{th} \rvert \le 0.15\, D_{th}, \qquad D_\perp^{MUSCL} < 0.25\, D_\perp^{upwind}
```

**Configuration 11 (chan).** $`k`$ is obtained from the mean thickness over the checked range (the valley cells of the columns
i = 40–60 at 0°, the band cells of i + j = 64–80 at 45°).

```math
\lvert k - 1 \rvert < 0.01\ (0°), \qquad \lvert k - 1 \rvert < 0.02\ (45°,\ 1), \qquad \lvert k - 1 \rvert < 0.10\ (45°,\ 3), \qquad k < 0.80\ (\text{ch45w3q})
```

## Results

![Results of the isothermal configurations](figs/lava.webp)

**Figure 3** Results of the isothermal configurations. (a) Lava thickness of configuration 1 at 600 s with the radius of the
similarity solution (dashed) and the computed area-equivalent radius (blue), (b) time series of the spreading radius (grey: the
tolerance of the check; ◇: the radius counted with thickness ≥ 1e-6 m), (c) row mean of the final hl + dz of configuration 2
(yellow: test window; dashed: the estimate with the speed threshold), (d) grid-axis and diagonal sections of the shape at rest
of configurations 4 and 4', (e) shape at rest of configuration 4 (dotted: the sector boundaries of check (2)), (f) row mean of
the solidified lava of configuration 5.

![Results of the temperature mode](figs/temp.webp)

**Figure 4** Results of the temperature mode. (a) Temperature of the layer of configuration 7 with the recurrence and the exact
solution, (b) final deposit thickness (row mean) of configurations 9 and 9n, (c) square of the width of the temperature front
of configurations 10 and 10d (dotted: slope from the modified equation), (d) crosswind diffusion coefficient (grey: tolerance
±15 %; dashed: the upper limit for MUSCL).

![Conveyance of valleys](figs/chan.webp)

**Figure 5** Conveyance of valleys in configuration 11. (a) Lava thickness at 500 s in the three-cell-wide valley at 45°, (b) mean
lava thickness of the valley cells along the valley, (c) conveyance ratio $`k`$ and the tolerance.

| Check | Computed | Result |
|---|---|---|
| Configuration 1 (1) ledger | −1.1e-13 m³ (V_in = 300 m³) | PASS |
| Configuration 1 (2) radius | r_A = 12.58 m (r_N = 12.13 m, +3.7 %; tolerance 10 %) | PASS |
| Configuration 1 (3) growth law | r(600 s)/r(300 s) = 1.413 (0.1 % from √2; tolerance 5 %) | PASS |
| Configuration 2 (1)–(3) | ledger 1.2e-11 m³ (V_in = 149.75 m³), hl + dz = 0.4202 m (h∞ = 0.3925 m, +7.1 %; tolerance 20 %), CV 0.001, solidified fraction 1.000, max dz 0.430 m | PASS |
| Configuration 3 | the save and Log.txt agree, two "(default)" lines | PASS |
| Configuration 4 (1) ledger | 0 m³ (V_in = 1798 m³) | PASS |
| Configuration 4 (2) sector ratio | diagonal 17.04 m / grid axis 16.74 m = 1.018 (tolerance 1 ± 0.05) | PASS |
| Configuration 4 (3) plastic dome | centre thickness 3.714 m (+1.3 %), r_A = 16.90 m (−1.3 %), RMS 0.076 m (2.1 % of H) | PASS |
| Configuration 4' (4 neighbours) | ledger 0 m³, 16.96 m / 16.74 m = 1.014, centre thickness 3.710 m (+1.2 %), r_A = 16.86 m (−1.5 %), RMS 0.076 m | PASS |
| Configuration 5 | ledger −2.1e-13 m³ (V_in = 59.9 m³), solidified fraction 1.0000, hl = 0 in column i = 30, min dz = 0.966 m (max dz 1.084 m) | PASS |
| Configuration 6 | ledger −2.0e-13 m³ (V_in = 60 m³), sd = 0 and hg = 0 in the 80 cells under the lava, sd = 1.000 m elsewhere, difference of the 16 m³ of water −4.1e-13 m³ | PASS |
| Configuration 7 (1)(2) | largest difference between the output and the recurrence 4.2e-5 °C, largest relative difference of the temperature drop from the exact solution 9.4e-4 (tolerance 0.01) | PASS |
| Configuration 7 (3)(4) | all cells solidify at update 499 (4990 s, 799.60 °C), dz = 1.0000 m. Heat residual −2.9e-16; erupted 1.0525e11 J = radiation 1.8562e10 + convection 1.0180e10 + solidification 7.6505e10 J | PASS |
| Configuration 7m | the three save files agree with configuration 7 | PASS |
| Configuration 8 | ledger −1.1e-13 m³ (V_in = 599.5 m³), relative heat difference −3.5e-16, residual −8.7e-16, Tl = 1050.000000–1150.000000 °C in 861 cells, 53 mixed cells | PASS |
| Configuration 8' | lavaflow.dat and state.dat agree with configuration 8 | PASS |
| Configuration 9 (1)(2) | ledger differences within 9.5e-10 m³ in all four runs (V_in = 4798 and 4792 m³), the whole volume solidified, heat residuals −2.4e-16 and 0 | PASS |
| Configuration 9 (3)(4) | temperature mode L = 75 m → 155 m (ratio 2.07; tolerance > 1.5), isothermal 120 m → 120 m (ratio 1.00; tolerance 1 ± 0.1) | PASS |
| Configuration 9r | the three save files agree with configuration 9, heat residual −1.26e-16 | PASS |
| Configuration 9n | ledger differences within 6.4e-12 m³, the whole volume solidified, heat residuals 0 and 3.6e-16, L = 75 m → 155 m (ratio 2.07) | PASS |
| Configuration 10 (1)(2) | ledger differences within 8.0e-11 m³ in all four runs (V_in = 30000 and 59400 m³), relative heat differences within 9.1e-16, residuals within 3.8e-13. Differences from the eruption temperatures in the 60 cells at 0° within 6.8e-13 °C | PASS |
| Configuration 10 (3)(4) | first-order upwind at 45° D⊥/(uΔx) = 0.357 (theory 0.354, +1.0 %; tolerance 15 %), MUSCL 0.034 (0.09 times first order) | PASS |
| Configuration 10d | ledger differences within 8.0e-11 m³, relative heat differences within 1.0e-15, residuals within 3.8e-13. First-order upwind 0° 0.1667 (theory 0.1667) and 45° 0.2376 (theory 0.2357, +0.8 %), MUSCL 0° 0.0252 (0.15 times) and 45° 0.0282 (0.12 times) | PASS |
| Configuration 11 | ledger differences within 2.7e-12 m³. k = 1.0000 (0°, 1 cell), 1.0000 (0°, 3 cells), 1.0000 (45°, 1 cell), 1.0650 (45°, 3 cells), control 0.6667 | PASS |

- The radius of configuration 1, counted with thickness ≥ 1 cm, is +8.8 % at 150 s, close to the tolerance of 10 %, and
  +3.7 to +3.8 % from 300 s on. Counting down to a thickness of 1e-6 m gives 13.46 m (+10.9 %) at 600 s, beyond the tolerance.
  This is because thin lava that the similarity solution does not have spreads ahead of the computed front; the check counts at
  1 cm, which corresponds to the tip of the similarity solution.
- hl + dz of configuration 2 forms a plateau of 0.42 m at x = 4–45 m (within 5 % of the mean), and the whole volume solidifies.
  Of the difference of +7.1 % from the stopping thickness, +5.1 % is explained by the estimate with the speed threshold (dashed
  line in Figure 3 (c)); the cause of the remaining 2 % has not been isolated.
- The shape at rest of configuration 4 is still sinking slightly at 6000 s (the centre thickness goes from 3.7715 m at 3000 s
  to 3.7140 m at 6000 s, −1.5 %). The check uses the shape at 6000 s; the difference from the fully stopped shape has not been
  checked. The largest difference in lava thickness between configurations 4 and 4' is 0.091 m.
- The lava of configuration 5 collects at x = 20–30 m; dz is largest, 1.084 m, in the vent column (i = 28), and 0.966 m in the
  column next to the wall. In configuration 6, the buried soil layer is 80 m³ and the groundwater moved to the surface is
  5.65 m³ (screen output `Screen.log`).
- The backward Euler of configuration 7 gives temperatures higher than the exact solution (1049.6583 °C at 600 s against the
  exact 1049.6110 °C). It is first-order accurate; the step of 10 s is 0.2 % of the time constant of 79 min, and the largest
  error in the temperature drop is 9.4e-4.
- In the temperature mode of configuration 9, the flow with the lower effusion rate cools and stops from its front, and lava
  piles up behind it and thickens (largest row mean 2.51 m for Q, 1.33 m for 4Q). The isothermal control is a uniform deposit
  of about 1.0 m, close to the stopping thickness. Even configuration 9 without the perturbation has deposit thicknesses that
  differ between rows (at most +37 % and at least −41 % of the row mean in the columns with a row mean above 0.3 m), and its
  lengths equal those of configuration 9n with the perturbation. The lengths come in steps of Δx = 5 m.
- MUSCL in configuration 10 has 0.09 to 0.15 times the crosswind diffusion of first-order upwind, nearly the same at 0° and
  45°. On 4 neighbours at 0° the front does not widen with either first-order upwind or MUSCL, and the three save files are
  identical.
- In the three-cell-wide valley at 45° of configuration 11, the mean thickness on the lines of the centre cells of the band is
  0.9837 m and on the lines of the side cells 0.9767 m. Lines with even i + j contain only the centre cell and lines with odd
  i + j only the two side cells, so the mean along the valley in Figure 5 (b) alternates. The +6.5 % exceeds the derived value
  of +5.6 % for a uniform thickness; developer.md §99 attributes the difference to the crosswind non-uniformity of the
  thickness (the size of this part has not been checked).

**Runs not in Run.sh.** Controls with the flow on 4 neighbours. The param files were copied with `lv_diagratio = 0.0` (added to
`&list_lavaflow`, or replacing the value written there), only the output directories were changed, and the runs were made
serially.

| Config. | Quantity | 9-point (Run.sh) | 4 neighbours |
|---|---|---|---|
| 1 | r_A (thickness ≥ 1 cm) | 12.58 m (+3.7 %) | 12.48 m (+2.8 %) |
| 1 | r_A (thickness ≥ 1e-6 m) | 13.46 m (+10.9 %) | 13.17 m (+8.5 %) |
| 1 | r(600 s)/r(300 s) | 1.413 | 1.424 |
| 8 | mixed cells | 53 | 21 |
| 9 | L(Q), L(4Q), ratio | 75 m, 155 m, 2.07 | 50 m, 145 m, 2.90 |
| 9 | largest row-mean thickness for Q | 2.51 m (2.46–2.56 m between rows) | 3.54 m (the same in all rows) |
| 9n | L(Q), L(4Q), ratio | 75 m, 155 m, 2.07 | 85 m, 150 m, 1.76 |
| 11 | 45° one-cell-wide valley | k = 1.0000 (981 subcycles) | no flow; 19.7 m piles up at the vent (1221517 subcycles) |

Configuration 9 on 4 neighbours is perfectly uniform across the slope, and the ±1 mm perturbation changes its length from 50 m
to 85 m. The ratio of the lengths exceeds the 1.5 of the check in every run. In the records of developer.md §97 (not in Run.sh),
the lengths of the perturbed solutions are 75–85 m for MUSCL (4 neighbours and 9 points) at grid spacings of 5–1.25 m and for
first-order upwind (4 neighbours) at 2.5 m, and the deposit thickness varies between rows by ±15–25 % of the row mean. The
records in developer.md also show that the checks can detect the differences (not in Run.sh): judging yielding with the gradient
normal to the edge only gives a sector ratio of 0.860, a centre thickness of +9.5 %, an area-equivalent radius of −5.1 % and an
RMS of 12.5 % of H in configuration 4 (§51.4); counting inflow edges in the stopping test gives a solidified fraction of 0.869
and hl 0.978 m at the wall in configuration 5 (§51.5); without burying the soil layer, sd = 1 m and hg ≤ 0.059 m remain under
the lava in configuration 6 (§51.6); all of these FAIL. A five-cell-wide band on the 9-point stencil (a trial) gives k = 1.040,
a smaller excess than the three-cell-wide band (§99). Made in the same way as configuration 9r, the saves (state.dat,
lavaflow.dat, swflow_enc.dat) of configuration 1 saved at 300 s and configuration 4 saved at 3000 s and then restarted are
byte-identical to those of the straight runs.

## Limitations

- There is one grid (Δx = 1 m or 5 m), and convergence with the grid spacing is not checked in Run.sh.
- Configuration 1 compares only the area-equivalent radius, not the thickness distribution. The radius depends on the thickness
  used to count (1 cm and 1e-6 m above).
- The stopping thickness comes out thicker by the speed threshold `lv_vsol`, and the speed of approach to stopping depends on
  the viscosity. The test is set up with a viscosity at which the drainage gets close to h∞ by 4800 s (developer.md §51.3 records
  +29 % at 900 s with η = 1e4 Pa s). The tolerance of 20 % is generous.
- The plastic dome is the shape at rest only; growth from inside the dome and collapse are not treated. Configuration 4 has not
  fully stopped even at 6000 s.
- The temperature mode has a single depth-mean temperature and does not represent the difference between the surface crust and
  the interior. Solidification takes whole columns. The values of configuration 9 are for the test; only the direction of
  Walker's trend is checked, not observed lengths.
- A laterally uniform flow that stops as it cools is unstable, and its length depends on the presence of perturbations and on
  the flow stencil (50 m and 85 m on 4 neighbours above).
- The numerical diffusion of configuration 10 is the value for a uniform sheet flow without cooling and with zero temperature
  sensitivity. Configuration 11 is a uniform Newtonian flow only; the conveyance of valleys for a Bingham fluid or for a flow of
  varying thickness is not checked. The three-cell-wide valley at 45° comes out 6.5 % too high.
- MPI results are not shown in this README.

## How to run

```bash
./Run.sh          # runs configurations 1–11 serially; Check_lava.py and the agreement of configurations 3, 7m, 8' and 9r
./Run_MPI.sh 2    # runs the same configurations with MPI (N ranks; default 2), the same checks and a comparison with the serial save
python3 Fig.py    # the five figures in figs/ (python3 Fig.py en for the English versions in en/figs/)
```

`./Run.sh` takes about 2 minutes or less with 1 thread. `./Run_MPI.sh N` runs the configurations other than 3, 7m and 9r with
`mpirun -np N`, makes the same `Check_lava.py` checks and, if the `save*_serial` left by Run.sh exist, compares state.dat and
lavaflow.dat (and lavaflow_temp.dat in the temperature mode) with `cmp`. In the default build a mismatch in this
comparison fails the run; in a `make OPT=fast` build it is only a warning (developer.md §172.2; the agreement of
configuration 8' counts in both builds).

| File | Contents |
|---|---|
| `param*.txt` | inputs of each configuration (the tables above) |
| `make_init.py` | makes the terrain and vent files (`zinit.txt`, `zwall.txt`, `cool_cells.txt`, `zrun.txt`, `wrk_*.txt`; Run.sh and Run_MPI.sh run it) |
| `Check_lava.py` | checks (`huppert`, `bingham`, `dome`, `wall`, `bury`, `cool`, `adv`, `run`, `runnz`, `heat`, `xdiff`, `xdiff8`, `chan`) |
| `Fig.py` | Figures 1–5 (`figs/setup.webp`, `setup_temp.webp`, `lava.webp`, `temp.webp`, `chan.webp`) |
| `save*/`, `result*/` | save and distribution output of each configuration |
| `Screen*.log` | screen output (`Check_lava.py` reads the heat ledger from it) |

## Related documents

- [Lava flow chapter of the users guide](../../../docs/en/users_guide/lavaflow.md) — flow law, temperature mode, numerical
  diffusion of heat advection, direction of valleys, parameters and the basis of the defaults
- [Choosing the diagonal share d](../../../docs/en/users_guide/diagratio.md) — 9-point weights, crosswind numerical diffusion of
  first-order upwind (§2.5), d for lava flows (§3)
- [Numerical diffusion by diagonal-edge fluxes](../../../docs/en/users_guide/diagonal_diffusion.md) — crosswind diffusion of
  first-order upwind scalars and MUSCL (§3)
- [docs/lava_plan.md](../../../docs/lava_plan.md) (in Japanese) — design of the lava flow module
- developer.md §51 (lava flow module; §51.3 verification, §51.4 yield test, §51.5 stopping test, §51.6 burial of the soil
  layer, §51.7 temperature mode), §66 (defaults), §97 (MUSCL for heat advection), §99 (8-neighbour 9-point stencil of the flow)
- [test/glacier](../../glacier/en/README.md) — test of glaciers using the same 8-neighbour components
- [examples/shield_volcano](../../../examples/shield_volcano/en/README.md) and
  [examples/stratovolcano](../../../examples/stratovolcano/en/README.md) — examples of lava flows

## References

[^liu89]: Liu, K. F. and Mei, C. C. (1989): Slow spreading of a sheet of Bingham fluid on an inclined plane. *J. Fluid Mech.*, 207, 505–529. (lubrication approximation of a Bingham fluid)
[^balmforth00]: Balmforth, N. J., Burbidge, A. S., Craster, R. V., Salzig, J. and Shen, A. (2000): Visco-plastic models of isothermal lava domes. *J. Fluid Mech.*, 403, 37–65. (isothermal visco-plastic lava models)
[^huppert82]: Huppert, H. E. (1982): The propagation of two-dimensional and axisymmetric viscous gravity currents over a rigid horizontal surface. *J. Fluid Mech.*, 121, 43–58. (similarity solution of the Newtonian limit; the check of test/lava)
[^blake90]: Blake, S. (1990): Viscoplastic models of lava domes. In: Fink, J. H. (ed.), *Lava Flows and Domes: Emplacement Mechanisms and Hazard Implications*, IAVCEI Proceedings in Volcanology 2, Springer, Berlin. (shape at rest of a lava dome held by its yield stress; the analytic solution of test/lava configuration 4)
[^costa05]: Costa, A. and Macedonio, G. (2005): Numerical simulation of lava flows based on depth-averaged equations. *Geophys. Res. Lett.*, 32, L05304. (a depth-averaged lava flow model with the viscosity an exponential function of temperature)
[^walker73]: Walker, G. P. L. (1973): Lengths of lava flows. *Phil. Trans. R. Soc. Lond. A*, 274, 107–118. (the relation between the length of lava flows and the effusion rate)
[^dvdm76]: de Vahl Davis, G. and Mallinson, G. D. (1976): An evaluation of upwind and central difference approximations by a study of recirculating flow. *Computers & Fluids*, 4, 29–43. doi:10.1016/0045-7930(76)90010-4 (the false diffusion of first-order upwind in a flow oblique to the grid)
