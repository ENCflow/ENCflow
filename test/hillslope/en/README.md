# test/hillslope — the treatment of the advection term in hillslope flow (the analytical kinematic-wave solution on a plane slope, a stepped slope, the grids of a V-shaped catchment)

> English mirror of test/hillslope/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Rain falls on three idealised terrains — a uniform plane slope, a stepped slope and a V-shaped catchment — and the
discharge through a transect just upstream of the outlet is compared between treatments of the advection term (scheme 1,
scheme 3 and no advection term). The plane slope is compared with the analytical kinematic-wave solution, and the
V-shaped catchment between computations on 100 m and 10 m grids. This is an investigation case that checks that the large
difference in runoff between schemes 1 and 3 on real terrain ([test/chichibu](../../chichibu/en/README.md)) does not come
from the discretisation of hillslope flow; it has no automatic pass/fail judgement
([Advection term](../../../docs/en/users_guide/advection.md),
[The shallow water equations and the dynamic, diffusion and kinematic waves](../../../docs/en/users_guide/shallow_water.md)).

The largest difference in discharge between schemes 3 and 1, relative to the equilibrium discharge, is
$`3.1\times10^{-5}`$ on the plane slopes, $`4.6\times10^{-4}`$ (100 m grid) and $`5.2\times10^{-3}`$ (10 m grid) in the
V-shaped catchment, and $`5.0\times10^{-3}`$ on the stepped slope: below 1 % in every case. The equilibrium discharge of the
plane slopes agrees with the analytical 211.1 m³/s, and the rise lags behind the analytical solution (90 % of equilibrium is
reached 5–6 minutes later, and at the corner where equilibrium is reached the discharge is 11–12 % of equilibrium short).
The peak of the V-shaped catchment on the 10 m grid is 1.18 times that on the 100 m grid, and 1.07 times once the difference
in the area upstream of the transect is removed.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and profile of the plane and stepped slopes, plan and cross-section of the V-shaped catchment](figs/setup.webp)

**Figure 1** Setup. (a) Plan of the plane and stepped slopes (20 × 20 cells; white lines are the cell boundaries). The
thick black line is the transect (the east face of column 19, x = 1900 m); the north, west and south edges are walls and
the east edge is a free outflow. (b) Longitudinal profile. The grey staircase is the stepped slope (a 10 m step every 2
cells), and the dashed line the cell-centre elevations of the plane slope of gradient 0.05. The plane slope of gradient 0.20
has the same shape. (c) Plan of the V-shaped catchment. The colour is the elevation on the 10 m grid (contours every 10 m),
the blue band the channel band, and the white lines the cell boundaries of the 100 m grid. The solid and dashed lines are
the transects of the 100 m and 10 m grids (x = 900 m and 990 m), and the grey arrows the downslope direction (toward the
channel band and also down to the east). (d) Cross-section of the V-shaped catchment (near x = 450 m). On the 100 m grid
the channel band is 1 cell and each slope 8 cells.

| Item | Plane slopes (p05, p20) and stepped slope (sp05) | V-shaped catchment (c100, f10) |
|---|---|---|
| Domain, grid | 2 km × 2 km, Δx = 100 m (20 × 20 cells) | 1 km × 1.7 km, Δx = 100 m (10 × 17) and 10 m (100 × 170) |
| Terrain | A uniform plane descending to the east (gradient 0.05, 0.20). The stepped slope has a 10 m step every 2 cells (mean gradient 0.05). The same in every row | Slopes 800 m wide on both sides descend at gradient 0.05 into a central channel band 100 m wide (gradient 0.02 to the east). The slopes also descend to the east at gradient 0.02 |
| Roughness | n = 0.15 (uniform) | Slopes n = 0.015, channel band n = 0.15 (`rn_*.txt`) |
| Boundaries | East edge free outflow (`f_bc_e = 1`), the other 3 edges walls | Same |
| Initial state | Dry | Same |
| Rain | 200 mm/h everywhere (throughout the 4 hours of the run) | 10.8 mm/h everywhere for 90 minutes |
| Duration, Δt | 4 hours, Δt = 5 s | 3 hours, Δt = 2 s (100 m), 0.25 s (10 m) |
| Shallow-water settings | Defaults except the equations and the advection term (table below; `f_hcap_upwind = 1` is also the default) | Same |
| Measurement | One transect: the discharge through the east face of column 19 (x = 1900 m) from the north wall to the south wall, every minute | East face of column 9 (100 m) or 99 (10 m) (x = 900, 990 m). Otherwise the same |
| Input generation | `Make_hillslope.py plane`, `stairplane` (terrain `z_*.txt` and param) | `Make_hillslope.py vcat` (terrain `z_*.txt`, roughness `rn_*.txt` and param) |

| Configuration | Terrain | Equations, advection | Grid, Δt | Compared with |
|---|---|---|---|---|
| `param_p05_s1.txt`, `param_p05_s3.txt` | Plane slope 0.05 | Dynamic wave, schemes 1 and 3 | 100 m, 5 s | The analytical kinematic-wave solution, scheme difference |
| `param_p20_s1.txt`, `param_p20_s3.txt` | Plane slope 0.20 | Same | Same | Same |
| `param_sp05_noadv.txt`, `param_sp05_s1.txt`, `param_sp05_s3.txt` | Stepped slope | No advection term (`f_govequation = 1`), schemes 1 and 3 | Same | Differences among the three, arrival time against the plane slope |
| `param_c100_s1.txt`, `param_c100_s3.txt` | V-shaped catchment | Dynamic wave, schemes 1 and 3 | 100 m, 2 s | Grid ratio, scheme difference |
| `param_f10_s1.txt`, `param_f10_s3.txt` | Same | Same | 10 m, 0.25 s | Same |

The transect is given by cell numbers (`flxytype = 0`): it joins the cells of column ix from the north end to the south end
and sums the discharges of the edges crossing their east face ([Measurement](../../../docs/en/users_guide/record.md)). In
every configuration, the face of the transect is the face just upstream of the free-outflow column at the east end. The
free outflow is a boundary that lets the critical-flow drop discharge out of the east-end cells
([Boundary conditions](../../../docs/en/users_guide/boundary.md)).

## Theory

**Kinematic wave on a plane slope.** The kinematic wave on a plane slope under uniform rain $`P`$ is the approximation
that makes the unit-width discharge a function of the depth alone through Manning's formula[^ob73]:

```math
\frac{\partial h}{\partial t} + \frac{\partial q}{\partial x} = P,
\qquad
q = \alpha h^{5/3},\qquad \alpha = \frac{\sqrt{S_0}}{n}
```

Until the characteristic leaving the upstream end ($`x = 0`$) reaches the transect, the depth at the transect is $`P t`$,
and the discharge through the transect (over the whole width $`W`$) rises as follows and then reaches equilibrium.

```math
Q^{kw}(t) = W \alpha (P t)^{5/3}\ \ (t \le t_e),\qquad
Q^{kw}(t) = Q_e = P L W\ \ (t > t_e),\qquad
t_e = \left(\frac{L}{\alpha P^{2/3}}\right)^{3/5}
```

$`L`$ is the length from the upstream end to the face of the transect (1900 m), so that $`Q_e`$ = 211.1 m³/s, and $`t_e`$
is 61.3 minutes for gradient 0.05 and 40.4 minutes for 0.20. From $`Q^{kw}/Q_e = (t/t_e)^{5/3}`$, the time at which the
discharge reaches $`p`$ times equilibrium is as follows; $`t_{50}^{kw}`$ is 40.4 and 26.7 minutes and $`t_{90}^{kw}`$ is
57.5 and 37.9 minutes.

```math
t_p^{kw} = p^{3/5}\, t_e
```

**Rule of thumb for the approximation.** The kinematic wave takes the friction slope equal to the bed slope and drops the
depth gradient and inertia. A rule of thumb for whether this approximation holds for hillslope flow is the kinematic
flow number[^wl67].

```math
k = \frac{S_0 L}{h_e\, Fr^2} = \frac{g S_0 L}{u_e^2},\qquad u_e = \frac{P L}{h_e},\qquad h_e = \left(\frac{P L}{\alpha}\right)^{3/5}
```

$`h_e`$ and $`u_e`$ are the depth and velocity at the transect at equilibrium. For these two slopes $`k`$ = 3,484
(gradient 0.05) and 6,066 (0.20), far above the threshold of 20, so the solution of the shallow water equations is expected
to be close to the kinematic wave. In the difference from the analytical solution, the discretisation on the 100 m grid and
the position of the transect show up more than the error of the approximation (Results and Limitations).

**Stepped slope.** There is no analytical solution, and the three computations are compared with each other. Water dropping
over a step loses kinetic energy, in a hydraulic jump for example, and the momentum-conservative form (scheme 3) solves this
loss as a momentum balance. Without the advection term there is no such loss, and the bed friction takes the whole drop.
In a flow whose velocity head gained at a step is much smaller than the step, this loss is a small part of the drop and the
velocity is set almost entirely by friction, so the three treatments are expected to differ little (developer.md §68.20; an
ENCflow-specific analysis).

```math
\frac{u^2}{2g} \ll \Delta z_s
```

**V-shaped catchment.** This is the V-shaped catchment of the standard rainfall-runoff problem (Di Giammarco et al.[^dg96];
[test/vshaped](../../vshaped/en/README.md)) with its 20 m channel replaced by a channel band 100 m wide, one cell of the
100 m grid. No analytical solution is used for this shape, with its wide channel band and slopes that also descend to the
east; the computations on the two grids are compared with each other. Since the transect lies at different positions on
the two grids, the discharge and volume are divided by the equilibrium discharge and the rain set by the area upstream of
the transect.

```math
Q_e = P A_{up},\qquad A_{up} = x_t B,\qquad V_r = P A_{up}\, t_r
```

With $`x_t`$ = 900 m (100 m grid) and 990 m (10 m grid), $`A_{up}`$ = 1.530 and 1.683 km², $`Q_e`$ = 4.590 and
5.049 m³/s, and $`V_r`$ = 24,786 and 27,264 m³. The rain stops at 90 minutes, so the discharge reaches $`Q_e`$ only if the
catchment approaches equilibrium by then.

**Treatments of the advection term.** Scheme 1 is a non-conservative form using cell-centre gradients, scheme 3 (default)
is the momentum-conservative form with MUSCL, and `f_govequation = 1` is the local inertia equation without the advection
term (the local term remains; [Shallow-water flow](../../../docs/en/users_guide/swflow.md)). Mass is conserved in the same
way by every treatment, so the equilibrium discharge is $`Q_e`$ whatever the treatment, and the differences appear in the
shape of the rise and the recession.

| Symbol | Meaning | Unit |
|---|---|---|
| $`P`$, $`t_r`$ | Rain intensity (200 or 10.8 mm/h) and the time the rain stops (90 minutes for the V-shaped catchment) | m/s, s |
| $`S_0`$, $`n`$ | Gradient of the plane slope (0.05, 0.20) and Manning's roughness coefficient (0.15) | —, s/m^(1/3) |
| $`h`$, $`q`$, $`\alpha`$ | Depth, unit-width discharge, kinematic-wave coefficient | m, m²/s, m^(1/3)/s |
| $`L`$, $`W`$ | Length from the upstream end of the plane slope to the face of the transect (1900) and width (2000) | m |
| $`Q^{kw}`$, $`Q_e`$ | Kinematic-wave discharge through the transect and the equilibrium discharge | m³/s |
| $`t_e`$, $`t_p^{kw}`$ | Time to equilibrium, and the time to reach $`p`$ times equilibrium | s |
| $`k`$, $`h_e`$, $`u_e`$, $`Fr`$ | Kinematic flow number, depth and velocity at equilibrium, Froude number | —, m, m/s, — |
| $`u`$, $`\Delta z_s`$ | Velocity and the height of a step (10) | m/s, m |
| $`x_t`$, $`B`$, $`A_{up}`$ | Position of the face of the transect, width of the V-shaped catchment (1700), area upstream of the transect | m, m, m² |
| $`V_r`$ | Volume of rain falling upstream of the transect | m³ |

## Pass criteria

This case has no automatic pass/fail judgement. There is no Run.sh, no Check script and no reference, and CI does not
run it. The computations are run by hand (How to run), and `Fig.py` prints a table of the following quantities (the values
in Results). $`Q_k`$ is the discharge through the transect every minute ($`t_k`$ = 0, 1, 2, … minutes).

```math
\text{(1)}\quad r_e = \frac{Q(t_{end})}{P L W}
```

```math
\text{(2)}\quad t_p = \min\{\, t_k : Q_k \ge p\, Q_e \,\}\quad (p = 0.5,\ 0.9),\qquad t_p^{kw} = p^{3/5}\, t_e
```

```math
\text{(3)}\quad \varepsilon_{kw} = \frac{1}{Q_e}\max_k \left|Q_k - Q^{kw}(t_k)\right|
```

```math
\text{(4)}\quad \varepsilon_{ab} = \frac{1}{Q_{ref}}\max_k \left|Q^{(a)}_k - Q^{(b)}_k\right|
```

```math
\text{(5)}\quad \hat{Q} = \frac{\max_k Q_k}{P A_{up}},\qquad \hat{V} = \frac{1}{V_r}\int_0^{180\ \mathrm{min}} Q\, dt
```

(1) checks equilibrium at the end ($`t_{end}`$ = 240 minutes) on the plane and stepped slopes; it is 1 if mass is
conserved. $`t_p`$ in (2) is compared with the analytical $`t_p^{kw}`$ on the plane slopes, and with $`t_p`$ of the plane
slope on the stepped slope. (3) is for the plane slopes only. (4) is the difference between schemes 3 and 1, and between no
advection term and schemes 1 and 3; $`Q_{ref}`$ is $`P L W`$ on the plane and stepped slopes and $`P A_{up}`$ in the
V-shaped catchment. (5) is for the V-shaped catchment, and the integral uses the trapezoidal rule. The grid ratios divide
each of the peak $`\max_k Q_k`$, $`\hat{Q}`$ and $`\hat{V}`$ on the 10 m grid by that on the 100 m grid. That the
treatment of the advection term does not matter for hillslope flow is seen in small values of (4). The differences in (2)
and (3) contain both the kinematic-wave approximation and the discretisation.

## Results

![Results: outlet discharge of the plane slopes and its difference from the analytical kinematic-wave solution](figs/plane.webp)

**Figure 2** Plane slopes. (a)(b) Discharge through the transect. The black line is the analytical kinematic-wave
solution, and the solid blue and dashed orange lines are schemes 1 and 3 (they overlap). The dot is the computed $`t_{90}`$
and the vertical dashed line the analytical $`t_e`$. (c)(d) Difference from the analytical solution divided by the
equilibrium discharge.

![Results: outlet discharge of the stepped slope and its difference from scheme 1](figs/stair.webp)

**Figure 3** Stepped slope. (a) Discharge through the transect. The three lines for no advection term and schemes 1 and 3
overlap; the grey line is the plane slope (gradient 0.05, scheme 3) for reference. (b) Difference from scheme 1 divided
by the equilibrium discharge.

![Results: outlet discharge of the V-shaped catchment (100 m and 10 m grids, schemes 1 and 3)](figs/vcat.webp)

**Figure 4** V-shaped catchment. (a) Discharge through the transect. Blue is the 100 m grid and orange the 10 m grid;
solid and dashed lines are schemes 1 and 3 (they nearly overlap). The dotted lines are $`P A_{up}`$ of each grid, and the
shaded range is the 90 minutes of rain. (b) Discharge divided by $`P A_{up}`$. (c) Difference in discharge between schemes
3 and 1 divided by $`P A_{up}`$.

| Run | (1) $`r_e`$ | (2) $`t_{50}`$ (analytical) min | (2) $`t_{90}`$ (analytical) min | (3) $`\varepsilon_{kw}`$ (time) |
|---|---|---|---|---|
| p05_s1, p05_s3 | 1.00000 | 42 (40.4) | 63 (57.5) | 0.109 (61 min) |
| p20_s1, p20_s3 | 1.00000 | 28 (26.7) | 43 (37.9) | 0.120 (40 min) |
| sp05_noadv | 0.99836 | 105 | 149 | — |
| sp05_s1 | 0.99834 | 105 | 149 | — |
| sp05_s3 | 0.99844 | 104 | 149 | — |

| (4) Runs compared | $`Q_{ref}`$ (m³/s) | $`\varepsilon_{ab}`$ | Time of the maximum |
|---|---|---|---|
| p05: scheme 3 − 1 | 211.1 | $`3.1\times10^{-5}`$ | 78 min |
| p20: scheme 3 − 1 | 211.1 | $`6.2\times10^{-6}`$ | 62 min |
| sp05: scheme 3 − 1 | 211.1 | $`5.0\times10^{-3}`$ | 78 min |
| sp05: no advection term − scheme 1 | 211.1 | $`4.6\times10^{-4}`$ | 144 min |
| sp05: no advection term − scheme 3 | 211.1 | $`5.1\times10^{-3}`$ | 78 min |
| c100: scheme 3 − 1 | 4.590 | $`4.6\times10^{-4}`$ | 33 min |
| f10: scheme 3 − 1 | 5.049 | $`5.2\times10^{-3}`$ | 48 min |

| Run | Peak (time) | (5) $`\hat{Q}`$ | Runoff in 3 hours | (5) $`\hat{V}`$ |
|---|---|---|---|---|
| c100_s1 | 4.242 m³/s (91 min) | 0.924 | 22,586 m³ | 0.911 |
| c100_s3 | 4.242 m³/s (91 min) | 0.924 | 22,586 m³ | 0.911 |
| f10_s1 | 5.006 m³/s (91 min) | 0.992 | 25,192 m³ | 0.924 |
| f10_s3 | 5.007 m³/s (91 min) | 0.992 | 25,189 m³ | 0.924 |

**Equilibrium.** The discharge of the plane slopes at the end agrees with $`P L W`$ = 211.11 m³/s to 5 digits for both
gradients and both schemes (Figure 2). This also confirms that the application of rain, the free-outflow boundary and the
summation of discharge at the transect are consistent. The stepped slope is still rising slightly at 240 minutes, with
$`r_e`$ = 0.9983–0.9984.

**Lag of the rise (plane slopes).** The computed rise lags behind the analytical solution: $`t_{90}`$ is 63 and 43
minutes (analytical 57.5 and 37.9 minutes), and the difference from the analytical solution is largest at the corner where
equilibrium is reached, 10.9 % and 12.0 % of the equilibrium discharge short (Figure 2 (c)(d)). The computation rounds the
corner, and 99 % of equilibrium is reached at 81 and 55 minutes. At the start of the rise (up to 10 minutes) the discharge is
0.71–0.74 times the analytical (gradient 0.05) and 0.84–0.93 times (0.20). This is because the face of the transect
touches the free-outflow cell at the east end (column 20): the depth in the east-end cell drops, and the edge depth at the
face of the transect (with the default `f_hcap_upwind = 1`, the mean of the two depths capped by the upstream depth) becomes
small (it disappears when the transect is placed one column upstream; Limitations). At equilibrium the depth in column 19
rises (0.255 m for gradient 0.05, 1.27 times the kinematic-wave depth of 0.201 m at the cell centre) to pass the same
discharge.

**Scheme difference.** On the plane slopes, the difference between schemes 3 and 1 is $`3.1\times10^{-5}`$ of the
equilibrium discharge or less and cannot be seen in the figure. On the 100 m grid of the V-shaped catchment it is also
$`4.6\times10^{-4}`$ or less, but on the 10 m grid scheme 3 is slightly faster in the rise (+0.52 % at 48 minutes) and also
faster in the recession (−0.42 % at 111 minutes) (Figure 4 (c)). On the stepped slope, the difference between no
advection term and scheme 1 is $`4.6\times10^{-4}`$ or less, but scheme 3 is slightly faster during the rise, and the
difference reaches 0.46 % around 120 minutes (Figure 3 (b)). At 77–80, 88–90 and 107–111 minutes the discharge of all three
computations has small steps (the step at 77–78 minutes is also visible in Figure 3 (a)), and their times differ by about a
minute, so the difference briefly reaches 0.50 %. All the differences are below 1 %, far smaller than the differences on
the channels of real terrain (with the default upwind index, scheme 1 gives a peak near the catchment outlet 10–30 % smaller
than scheme 3; the comparison table in [Advection term](../../../docs/en/users_guide/advection.md)).

**Lag of the stepped slope.** $`t_{50}`$ of the stepped slope is 104–105 minutes, more than 60 minutes later than the
42 minutes of the plane slope. Water collects on the landing of each step before dropping to the next one: the mean depth
over the domain at the end is 0.334 m, 2.4 times the 0.137 m of the plane slope (S in `Log.txt`). The largest velocity is
0.47 m/s, and its velocity head $`u^2/2g`$ = 0.011 m is far smaller than the 10 m step, so, as the theory expects, the
three treatments differ little.

**Grids of the V-shaped catchment.** The peak of 5.006 m³/s on the 10 m grid is 1.18 times the 4.242 m³/s on the 100 m
grid. Removing the ratio of the areas upstream of the transects, 1.10, the ratio of $`\hat{Q}`$ is 1.07 and that of
$`\hat{V}`$ is 1.01. The grids also differ in shape. The 100 m grid rises quickly to 0.67 times $`P A_{up}`$ by about 40
minutes, then grows slowly to 0.924 times at 91 minutes. The 10 m grid rises in an S shape and nearly reaches equilibrium,
0.992 times at 91 minutes (Figure 4 (b)). The difference in $`Q/(P A_{up})`$ is at most +0.24 (37 minutes; the 100 m grid
higher) and −0.10 (109 minutes). On both grids nothing flows for about the first 6 minutes of rain (until the depth reaches
the threshold depth of 1 mm, which takes 5.6 minutes at 10.8 mm/h).

## Limitations

- There is no automatic pass/fail judgement and no comparison with a reference, and CI does not run the case. A change of
  the results caused by a code change is not detected, so after a change touching the advection term or hillslope flow,
  run the case by hand and compare with the numbers in this README.
- The difference from the analytical solution on the plane slopes comes mainly from the discretisation and the position of
  the transect, not from the kinematic-wave approximation. In trial runs made for this README (not in the param files:
  the plane of slope 0.05 built on 40 × 40 and 100 × 100 cells (50 m and 20 m) with time steps of 2.5 and 1 s, and the
  transect at the same x = 1900 m), the difference at the corner is −7.7 % and −5.0 % and $`t_{90}`$ is 60 and 59 minutes,
  approaching the analytical solution. With the transect one column upstream (x = 1800 m), the ratio at the start of the
  rise becomes 0.99–1.00.
- Since the transect touches the free-outflow cell, it reads too little discharge at the start of the rise. The
  equilibrium discharge is not affected. General notes on the position of a transect are in
  [Measurement](../../../docs/en/users_guide/record.md).
- The V-shaped catchment is not compared with an analytical solution, and with only two grids, whether the 10 m grid has
  converged is not checked. The two grids also have different transect positions (area ratio 1.10). The comparison with
  the kinematic wave is in [test/vshaped](../../vshaped/en/README.md) and
  [examples/benchmark/v-shaped](../../../examples/benchmark/v-shaped/en/README.md).
- The cause of the small steps in the discharge of the stepped slope (at 77–78 minutes and others; common to the three
  computations) has not been investigated.
- Deep, fast channel flows (steps, hydraulic jumps, bores), whose runoff changes greatly with the treatment of the
  advection term, are not included. Those are covered by [test/bendloss](../../bendloss/en/README.md),
  [test/dambreak](../../dambreak/en/README.md) and [test/chichibu](../../chichibu/en/README.md). MPI and non-default
  settings such as `f_hcap_upwind = 2` are not checked either.

## How to run

```
make
python3 Make_hillslope.py plane && python3 Make_hillslope.py stairplane && python3 Make_hillslope.py vcat
for p in param_*.txt; do OMP_NUM_THREADS=1 ./encflow $p; done    # 11 runs (serial)
python3 Fig.py    # draw Figures 1-4 in figs/ and print the table (python3 Fig.py en draws the English version in en/figs/)
```

`make` creates links to the executables (building them in src if they do not exist). The serial run times are about 6
minutes with scheme 1 and about 15 minutes with scheme 3 for the two runs on the 10 m grid, and 0.5–2 seconds each for
the other 9 runs. There is no pass/fail judgement (Pass criteria) and no comparison with a reference.

| File | Contents |
|---|---|
| `Make_hillslope.py` | Creates the inputs: `plane` the plane slopes, `stairplane` the stepped slope (run after `plane`), `vcat` the terrain, roughness and param of the V-shaped catchment |
| `param_*_s1.txt`, `param_sp05_noadv.txt` | Configurations kept in the repository (`Make_hillslope.py` rewrites them with the same contents) |
| `param_*_s3.txt`, `z_*.txt`, `rn_*.txt` | The scheme-3 configurations, terrain and roughness created by `Make_hillslope.py` (.gitignore) |
| `Fig.py` | Figures 1–4 (the setup figure from the inputs and param, the result figures from `result_*/fluxes/flux0001.csv`) and the table of the quantities in Pass criteria |
| `result_*/` | Results (`fluxes/flux0001.csv` is the discharge through the transect; `Log.txt`; the depth at the end `H9998.txt`) |

## Related documents

- [Advection term](../../../docs/en/users_guide/advection.md) — the differences between schemes 1, 2 and 3 and how to choose
- [Shallow-water flow](../../../docs/en/users_guide/swflow.md) — `f_advection_scheme`, `f_govequation`, `f_hcap_upwind`, `dd`
- [The shallow water equations and the dynamic, diffusion and kinematic waves](../../../docs/en/users_guide/shallow_water.md) — how the kinematic wave, local inertia and the dynamic wave differ, and the rules of thumb for the approximations
- [Measurement](../../../docs/en/users_guide/record.md), [Boundary conditions](../../../docs/en/users_guide/boundary.md) — the position of the face of a transect, the free outflow
- developer.md §68.18 (diagnosis of the scheme difference in chichibu; most of it comes from edges that include a channel
  cell), §68.20 (mechanism of the dissipation and the momentum exchange at steps; the stepped-slope follow-up), §102
  (removal of value 1 of the upwind donor)
- [test/vshaped](../../vshaped/en/README.md) — V-shaped catchment (20 m channel) and the theoretical kinematic-wave solution,
  [test/bendloss](../../bendloss/en/README.md) — stepped one-cell channel, [test/dambreak](../../dambreak/en/README.md) —
  bore, [test/chichibu](../../chichibu/en/README.md) — real terrain

## References

[^ob73]: Overton, D. E. and Brakensiek, D. L. (1973): A kinematic model of surface runoff response. *Proc. Symp. on the Results of Research on Representative and Experimental Basins*, IAHS Publ. 96. (The closed-form kinematic wave on a slope.)
[^wl67]: Woolhiser, D. A. and Liggett, J. A. (1967): Unsteady, one-dimensional flow over a plane — the rising hydrograph. *Water Resources Research*, 3(3), 753–771. (Kinematic flow number for hillslope flow. The threshold of 20 is as cited in later literature; the original paper has not been checked.)
[^dg96]: Di Giammarco, P., Todini, E. and Lamberti, P. (1996): A conservative finite elements approach to overland flow: the control volume finite element formulation. *Journal of Hydrology*, 175, 267–291. doi:10.1016/S0022-1694(96)80014-X. (The V-shaped catchment problem and the kinematic-wave solution.)
