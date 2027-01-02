# test/steepwave — variable gravity g′ of the water-surface gradient term (rest at a steep shore, long wave over a steep bed, wave speed on a layer on a slope)

> English mirror of test/steepwave/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks that the experimental option `f_gravity_correction = 3` (`&list_enc`) of the steep-slope gravity
correction returns to the shallow water equations without correction in deep water with a horizontal surface, and to the
thin-layer equations around a uniform thin layer along a slope. Three configurations, a lake at rest at a steep shore, a
small long wave crossing a steep lake bed and a small hump on a uniform layer on a frictionless slope, are compared with
rest (zero velocity), with the computation without correction and the linear long-wave travel time, and with the wave
speed of the thin-layer equations. The formula and its properties are described in
[steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.6.

In this run all of items 1–3 pass. The lake stays exactly at rest with both 2 and 3; in wave, 3 arrives within 0.04 % of
the computation without correction and within 0.2–1.0 % of the long-wave travel time; in bump, the humps of 3 separate at
1.0074 times the speed of the thin-layer equations. The default 2 takes up to 1.10 times the long-wave travel time over the
steep bed, and the humps of 0 (no correction) and 2 separate 35 % and 16 % faster than the thin-layer equations predict.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan of the lake at rest, section of the long wave, section of the layer on the slope and the hump](figs/setup.webp)

**Figure 1** Setup. (a) Plan of lake. A planar bed of gradient 1 (45°) is tilted so that the downslope direction is 30°
from the x axis of the grid, and includes a lake at level 0 (blue) and a dry shore. (b) Section of wave. The bed
rises from a flat lake bed 40 m deep along a slope of gradient 0.5 to a shelf 4 m deep. The initial hump of the water level
(2 cm high, drawn 200 times exaggerated vertically) splits into east- and west-going halves, and the east-going half passes
probes 1–6. (c) Section of bump (same horizontal and vertical scale). A layer 1 m thick normal to the bed covers a
frictionless 30° slope. (d) Shape of the hump of bump. In a frame moving with the layer, the initial hump (1 cm high) splits
into two halves travelling up and down the slope (dashed lines: the linear solution of the thin-layer equations).

| Item | lake | wave | bump |
|---|---|---|---|
| Domain | 40 m × 40 m (40 × 40 cells, Δx = 1 m) | 800 m × 32 m (400 × 16 cells, Δx = 2 m) | 700 m × 2 m (1400 × 4 cells, Δx = 0.5 m) |
| Grid | 8 neighbours | 8 neighbours | 4 neighbours (`p_diagratio = 0`) |
| Terrain | Plane of gradient 1 (45°). Downslope direction 30° from the x axis, bed elevation 0 at the centre | Depth 40 m (x < 400 m), gradient 0.5 (26.6°; x = 400–472 m), depth 4 m | Uniform slope of gradient tan 30° (descending eastward) |
| Boundaries | Walls all around | Walls all around | Free outflow on the east side (`f_bc_e = 1`), walls elsewhere |
| Initial | Water level 0 (`f_htype = 2`). The lake has 800 cells | A Gaussian hump 2 cm high and σ = 25 m wide on water level 0 (centre x = 250 m; `e0.txt`) | A Gaussian hump 1 cm high and σ = 4 m wide (along the slope) on a layer 1 m thick normal to the bed (centre x = 300 m; `h0.txt`) |
| Friction | Manning 0.03 | None | None |
| Run | dt = 0.02 s, 60 s | dt = 0.05 s, 40 s | dt = 0.005 s, 6 s |
| Output | H, Z, u and v at the start and the end | Depth every 0.05 s at 6 probes (x = 381, 421, 441, 461, 491 and 551 m, y = 15 m) | H at 3 s and 6 s |
| `f_gravity_correction` | 2, 3 | 0, 2, 3 | 0, 2, 3 |

The 8 cases are the pairs of configuration and `f_gravity_correction`, named like `wave_g3` (wave, 3). The initial depth
of `bump` is given as the vertical value $`h = h_n/\cos\theta`$ ($`h_n`$ is the thickness normal to the bed). The stop on
the CFL check is off (`f_check_cfl = 0`).

## Theory

**Variable gravity g′.** The water-surface gradient term of the edge momentum equation of ENCflow is
$`-\,g_e\,g_v\,(\eta_n - \eta_c)/\Delta s_k`$, and 2 (the default) obtains the effective gravity
$`g_e = g\cos^2\theta = g/(1 + |\nabla z|^2)`$ from the ground gradient. Setting 3 replaces this $`g_e`$ with the variable
gravity of eq. 42 of Yuan et al. (2016) (for water, without the term of the basal friction angle)[^yuan16].

```math
g' = \frac{g\cos^2\theta}{1 + \cos^2\theta\,\nabla h\cdot\nabla z}
   = \frac{g}{1 + |\nabla z|^2 + \nabla z\cdot\nabla h}
   = \frac{g}{1 + \nabla z\cdot\nabla\eta}
```

For a uniform depth ($`\nabla h = 0`$), $`g' = g_e`$ and the driving force of thin flows is the same as with 2. For a
horizontal water surface ($`\nabla\eta = 0`$), $`g'`$ returns to $`g`$, and waves in deep water travel at $`\sqrt{gh}`$, as
in the shallow water equations without correction. Because the force is proportional to $`\nabla\eta`$, a lake at rest
stays exactly in balance with both 2 and 3 (lake).

**Coefficient around a uniform layer.** In one dimension, regarding the force as a function of the water-surface gradient
$`\eta'`$, $`F(\eta') = -g\,\eta'/(1 + z'\eta')`$, its slope at a uniform layer ($`\eta' = z'`$) is

```math
\frac{dF}{d\eta'}\bigg|_{\eta' = z'} = -\frac{g}{(1 + z'^2)^2} = -\,g\cos^4\theta
```

so the coefficient on a small perturbation of the depth gradient is $`g\cos^4\theta`$ downslope (checked for ENCflow;
developer.md §100, in Japanese). This is exactly the coefficient of the thin-layer equations that assume a hydrostatic
pressure normal to the bed (Savage–Hutter type)[^savage89]. Written in the slope-parallel coordinate $`s`$, the thickness
normal to the bed $`h_n`$ and the downslope velocity $`u_s`$, the frictionless thin-layer equations are

```math
\frac{\partial h_n}{\partial t} + \frac{\partial (h_n u_s)}{\partial s} = 0,
\qquad
\frac{\partial u_s}{\partial t} + u_s\frac{\partial u_s}{\partial s}
= g\sin\theta - g\cos\theta\,\frac{\partial h_n}{\partial s}
```

and mapped to horizontal coordinates ($`h_n = h\cos\theta`$, $`u_s = u/\cos\theta`$,
$`\partial/\partial s = \cos\theta\,\partial/\partial x`$) the coefficient of the depth-gradient term becomes
$`g\cos^4\theta`$. Without correction (0) it is $`g`$ and with 2 it is $`g\cos^2\theta`$, so the downslope wave speed is
$`1/\cos^2\theta`$ times (0) and $`1/\cos\theta`$ times (2) that of the thin-layer equations (steep_slope.md §2.1). Across
the slope $`\nabla h\cdot\nabla z = 0`$, so 3 also has the same $`g\cos^2\theta`$ as 2.

**Long wave crossing a steep lake bed (wave).** In deep water with a nearly horizontal surface the vertical hydrostatic
pressure is correct, and the shallow water equations without correction apply as they are. A small wave travels at the
linear long-wave speed $`\sqrt{g\,h_0(x)}`$ ($`h_0`$ is the still-water depth), so the travel time from probe 1 to probe
$`k`$ is

```math
\Delta t_k^{\mathrm{ana}} = \int_{x_1}^{x_k} \frac{dx}{\sqrt{g\,h_0(x)}}
```

(`Check_steepwave.py` integrates it with the trapezoidal rule on 20001 points). With 3, $`\nabla\eta \approx 0`$ gives
$`g' \approx g`$, so the wave arrives at almost the same time as without correction; with 2, $`g_e = g\cos^2\theta = 0.8\,g`$
on the slope (gradient 0.5) slows the wave to $`\cos\theta = 0.894`$ times (1.118 times the travel time on the slope).

**Hump on a layer on a slope (bump).** A uniform layer on a frictionless slope accelerates as a whole at $`g\sin\theta`$.
In the frame moving with the layer, $`s' = s - \tfrac{1}{2}g\sin\theta\,t^2`$, the uniform acceleration disappears and the
thin-layer equations become the shallow water equations with gravity $`g\cos\theta`$. A small hump $`a\,f(s)`$, initially
at rest relative to the layer, splits in the linear range into two halves travelling up and down at the same speed
$`c`$.

```math
h_n(s', t) - h_n^0 = \frac{a}{2}\Big[f(s' - c\,t) + f(s' + c\,t)\Big],
\qquad
f(s) = e^{-(s/\sigma)^2},
\qquad
c = \sqrt{g\cos\theta\,h_n^0}
```

The separation of the two humps grows as $`D(t) = 2ct`$, so the speed at which they separate,

```math
\frac{D(t_2) - D(t_1)}{t_2 - t_1} = 2\sqrt{g\cos\theta\,h_n^0} = 5.8265\ \mathrm{m/s}
```

is compared ($`\theta = 30°`$, $`h_n^0 = 1`$ m, $`g = 9.8`$ m/s²). Taking the difference of the separations cancels the
motion of the layer (88 m along the slope at $`t_2 = 6`$ s). The expected ratio is 1 for 3, $`1/\cos\theta = 1.1547`$ for
2 and $`1/\cos^2\theta = 1.3333`$ for 0. The split humps are $`a/2 = 0.005\,h_n^0`$ high, and the finite-amplitude
increase obtained by expanding the characteristic speed of a simple wave, $`u_s + \sqrt{g\cos\theta\,h_n}`$, in the
amplitude, $`\tfrac{3}{2}\,(a/2)/h_n^0`$, is 0.75 % (a difference from the linear solution; included in the 2 % tolerance
of the item).

| Symbol | Meaning | Unit |
|---|---|---|
| $`z`$, $`h`$, $`\eta`$ | Bed elevation, vertical depth, water level $`z + h`$ | m |
| $`\theta`$ | Inclination of the ground ($`\tan\theta = \lvert\nabla z\rvert`$) | — |
| $`g`$, $`g_e`$, $`g'`$ | Gravitational acceleration (9.8), effective gravity $`g\cos^2\theta`$, variable gravity | m/s² |
| $`g_v`$, $`\Delta s_k`$ | Porosity of houses (1 in this test), distance between the centres of the two cells of the edge | —, m |
| $`h_0`$ | Still-water depth of wave, $`-z`$ | m |
| $`x_k`$, $`\Delta t_k`$ | Position of probe $`k`$, and arrival time after probe 1 | m, s |
| $`s`$, $`h_n`$, $`u_s`$ | Slope-parallel coordinate (downslope positive), thickness normal to the bed, downslope velocity | m, m, m/s |
| $`h_n^0`$, $`a`$, $`\sigma`$ | Layer thickness of bump (1), height (0.01) and width (4) of the hump | m |
| $`c`$, $`D`$ | Wave speed of the thin-layer equations, separation of the two humps | m/s, m |

## Pass criteria

`Check_steepwave.py` checks three items. The values of 0 and 2 for wave and bump are only tabulated.

**1. lake stays at rest** (2, 3). From the start (H0000, Z0000) and final (H9998, u9998, v9998) outputs, the water level
of the cells wet at the end ($`h > 0`$), the change of depth of all cells and the velocities of all cells are checked.

```math
\max_{h > 0}\,\lvert h + z\rvert \le 10^{-12}\ \mathrm{m},
\qquad
\max\,\lvert h^{\mathrm{end}} - h^{0}\rvert \le 10^{-12}\ \mathrm{m},
\qquad
\max\big(\lvert u\rvert, \lvert v\rvert\big) \le 10^{-12}\ \mathrm{m/s}
```

**2. Arrival times of wave** (3). The peak time $`t_k`$ of the water level $`z + h`$ at probe $`k`$ is found as the maximum
within 3 s of the expected time (the long-wave travel time from the centre of the hump, x = 250 m) refined by a parabola
through the three points around it, and $`\Delta t_k = t_k - t_1`$. At each of probes 2–6 ($`k = 2, \dots, 6`$), 3 must
agree with the computation without correction (0) within 0.3 % and with the long-wave travel time within 2 %.

```math
\left|\frac{\Delta t_k^{(3)}}{\Delta t_k^{(0)}} - 1\right| \le 0.003,
\qquad
\left|\frac{\Delta t_k^{(3)}}{\Delta t_k^{\mathrm{ana}}} - 1\right| \le 0.02
```

**3. Speed at which the humps of bump separate** (3). From the middle row of H at 3 s and 6 s (the third row from the
north of the 4-row file), $`h_n = h\cos\theta`$ and $`s = (x - 300)/\cos\theta`$ are formed, and the difference of the
positions of the two largest local maxima of the excess over the layer, $`h_n - 1`$, that exceed $`0.1a`$ (refined by a
parabola) is the separation $`D`$. If the hump has not split into two, the case fails.

```math
\left|\frac{D(6\ \mathrm{s}) - D(3\ \mathrm{s})}{3\ \mathrm{s}} \Big/ 2\sqrt{g\cos\theta\,h_n^0} - 1\right| \le 0.02
```

There is no comparison with a reference.

## Results

![Results: water level at the probes, ratio of arrival times, humps at 6 s, speed at which the humps separate](figs/result.webp)

**Figure 2** (a) Water level at probes 1, 4 and 6 of wave (colour is `f_gravity_correction`; 3 is dashed and overlaps 0).
The dotted lines are the peak time of 0 at probe 1 plus the long-wave travel time. The peaks at 32 s at probe 1 and at 37 s
at probe 4 are the west-going half reflected at the west wall. (b) Arrival time after probe 1
divided by the long-wave travel time. The grey band is the tolerance of item 2 (2 %). (c) The two humps of bump at 6 s
(origin at their midpoint) and the linear solution of the thin-layer equations. (d) Speed at which the humps separate
divided by that of the thin-layer equations, with the expected ratios (black bars). The grey band is the tolerance of
item 3 (2 %).

**Item 1 (lake)**

| Case | Wet cells | Largest water level | Largest change of depth | Largest velocity | Result |
|---|---|---|---|---|---|
| `lake_g2` | 800 | 0 m | 0 m | 0 m/s | pass |
| `lake_g3` | 800 | 0 m | 0 m | 0 m/s | pass |

All three quantities are exactly 0 with both 2 and 3 (tolerance $`10^{-12}`$).

**Item 2 (wave)** The arrival time after probe 1, $`\Delta t_k`$ (s), with the ratio to the long-wave travel time in
brackets.

| Quantity | Probe 2 | Probe 3 | Probe 4 | Probe 5 | Probe 6 |
|---|---|---|---|---|---|
| x (depth) | 421 m (29.5 m) | 441 m (19.5 m) | 461 m (9.5 m) | 491 m (4 m) | 551 m (4 m) |
| Long-wave travel time | 2.101 | 3.398 | 5.103 | 9.520 | 19.103 |
| 0 | 2.117 (1.0075) | 3.433 (1.0103) | 5.147 (1.0086) | 9.542 (1.0023) | 19.217 (1.0059) |
| 2 | 2.238 (1.0650) | 3.700 (1.0888) | 5.613 (1.1000) | 10.170 (1.0683) | 19.837 (1.0384) |
| 3 | 2.117 (1.0075) | 3.433 (1.0103) | 5.147 (1.0086) | 9.542 (1.0023) | 19.208 (1.0055) |
| Difference of 3 from 0 | 0.00 % | 0.00 % | 0.00 % | 0.00 % | −0.04 % |

Setting 3 satisfies both inequalities of item 2 at every probe (the difference from 0 is at most 0.04 % against a
tolerance of 0.3 %, and the difference from the long-wave travel time at most 1.0 % against 2 %).

**Item 3 (bump)** The separation $`D`$ of the two humps in the middle row and the speed at which it grows (the thin-layer
equations give $`2\sqrt{g\cos\theta\,h_n^0}`$ = 5.8265 m/s).

| `f_gravity_correction` | $`D`$ (3 s) | $`D`$ (6 s) | Separation speed | Ratio to the thin-layer equations | Expected ratio | Difference from expected |
|---|---|---|---|---|---|---|
| 0 | 23.479 m | 47.130 m | 7.8837 m/s | 1.3531 | $`1/\cos^2\theta`$ = 1.3333 | +1.5 % |
| 2 | 20.207 m | 40.415 m | 6.7358 m/s | 1.1561 | $`1/\cos\theta`$ = 1.1547 | +0.1 % |
| 3 | 17.417 m | 35.026 m | 5.8697 m/s | 1.0074 | 1 | +0.7 % (tolerance 2 %; pass) |

What this run shows:

- **In deep water, 3 is the same as no correction.** At probes 2–5 of wave the arrival times of 3 and 0 agree to four
  digits, and the only difference is 0.04 % at probe 6 on the shelf. Even over a bed with slope 0.5 the water surface is
  almost horizontal, so $`g' \approx g`$.
- **The default 2 delays the long wave over the steep bed.** The ratio of 2 grows over the slope and reaches 1.100 at probe 4
  (x = 461 m; the theory for a stretch entirely on the slope is 1.118). On the shelf the delay behind 0 stays at
  0.62–0.63 s, and as the travel time grows the ratio falls to 1.068 and 1.038.
- **0 and 3 are also 0.2–1.0 % slower than the long-wave travel time.** This is about half of the 2 % tolerance. The
  difference combines numerical error and the upper limit of the edge depth on climbing edges (see Limitations); this test
  does not separate them.
- **Reflections fall outside the time windows of the check.** In Figure 2(a), the peaks at 32 s at probe 1 and at 37 s at
  probe 4 are the west-going half reflected at the west wall, and the gentle rise at probe 1 between 10 and 20 s (at most
  0.15 cm) is the wave reflected by the slope going back west; all lie outside ±3 s of the expected times.
- **In bump, the differences from the expected ratios are as large as the reading error.** The ratio 1.0074 of 3 is as
  large as the finite-amplitude estimate of 0.75 % in Theory, but 2, to which the same estimate should apply, differs from
  its expected ratio by 0.1 % and 0 by 1.5 %, so finite amplitude alone does not explain them. The peak positions are read
  from H written in steps of 0.1 mm, which leaves a reading error of 0.2–0.7 % in the separation speed (see Limitations).
- **The humps at 6 s are distorted.** With every setting the downslope side (right in Figure 2(c)) is steep and the upslope
  side trails a tail (the linear solution is symmetric). The heights are 0.50–0.52 cm for 3 and 0.52–0.53 cm for 2, close to
  the 0.5 cm of the linear solution, while 0 grows to 0.65–0.69 cm.
- **The heights of the humps change with the time step and the grid spacing (not judged).** The height of the humps of 3
  at 6 s falls to 0.38–0.40 cm and 0.34–0.37 cm when the time step is halved and quartered. With time centering
  (`f_time_center = 1`; [The ENC grid](../../../docs/en/users_guide/encgrid.md) §6) it is 0.32–0.34 cm whatever the time
  step, and 0.38–0.40 cm when the grid spacing is halved. The heights are close to the linear solution at the time
  step of the test because the time-step error of the default time integration (it amplifies waves that travel in the
  direction of the flow; on the supercritical layer both humps travel downslope) cancels the numerical diffusion of the
  advection and the edge depth. The separation speed of the humps stays within ±2 % of the thin-layer equations in
  these computations too (read from output without rounding; developer.md §166.6, in Japanese).

## Limitations

- Setting 3 is experimental and not the default (2). At steep fronts and bores the limit of $`\nabla z\cdot\nabla h`$ to
  $`[-\lvert\nabla z\rvert^2, \lvert\nabla z\rvert^2]`$ acts, and the result departs from both the thin-layer equations and
  the formula of Yuan et al. (a simplification of ENCflow). This test covers only smooth flows where the limit does not
  act (a lake at rest, small waves).
- Dam breaks on a frictionless slope (the analytic solution of Mangeney et al. (2000)[^mangeney00] for a dry slope, and the
  Stoker solution[^stoker57] moved to a frame moving with the layer for a wet slope) are not used. In a computation where the whole
  layer accelerates beyond 40 m/s, the numerical errors around the front and the bore are as large as the difference
  between 2 and 3 (15 % of the wave speed in theory), so they cannot be told apart (developer.md §100).
- No correction is added on boundary edges (walls, free outflow) or structures (they keep $`g_e`$). With
  `f_adaptive_runge = 1`, the change of depth between the stages is multiplied by $`g_e`$ ($`g'`$ is obtained once per edge from the quantities at time
  $`n`$; a simplification of ENCflow).
- There is no analytic test in combination with non-hydrostatic pressure (`fn_nh`) or debris flows (the normal stress of
  the yield of mixtures is evaluated with $`g'`$) (steep_slope.md §6.2).
- The peak positions of bump are read by parabolic interpolation from H written in steps of 0.1 mm (four decimals). The step
  of 0.087 mm in the excess thickness is 1.7 % of the 5 mm height of the separated humps; a trial that samples a Gaussian
  hump on the grid (0.58 m along the slope) and rounds it leaves a reading error of 0.2–0.7 % (root mean square) in the
  separation speed. The 2 % tolerance of item 3 is larger than this, but differences from the expected ratio below 1 %
  cannot be told apart.
- The heights of the humps of bump are not converged at this grid spacing and time step (see Results). Item 3 looks only
  at the separation speed of the humps. With time centering (`f_time_center = 1`) the humps become low and flat, and
  item 3, which picks the two highest local maxima from H written to four decimals, picks two maxima inside the same
  hump and fails (the same picking applied to output without rounding gives 1.006 times the expected ratio, within
  the tolerance).
- bump is a one-dimensional computation with 4 neighbours. With 8 neighbours, the diagonal edges are missing in the rows
  along the north and south walls, and fast flows develop sideways disturbances. lake and wave cover rest and waves with 8
  neighbours.
- The arrival times of wave also depend on the upper limit of the edge depth on climbing edges (`f_dry_head_cap`;
  [the cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md)). The default 4 takes the
  harmonic mean of the depths on the two sides as the limit on climbing edges over a submerged slope. The arrival times of 0
  and 3 differ by less than 1 % from those with `f_dry_head_cap = 2` (developer.md §110.32).
- On mild slopes the difference between 2 and 3 is very small, and situations where deep water over a steep bed and flow
  on a steep slope (where 3 matters) mix in one computation (such as landslide material entering a lake) are tested only as
  far as these three configurations go.

## How to run

```
make
./Run.sh            # serial (8 cases; CPU about 1 minute or less with 1 thread)
./Run_MPI.sh 2      # MPI (if Run.sh was run first, the save and state.dat of each case are compared byte by byte with the serial result)
python3 Fig.py      # draw Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_steepwave.py` decides pass or fail with items 1–3 (the argument
`table` also prints the values; `Run.sh` calls it with the table). For the byte comparison of `Run_MPI.sh`, `Run.sh` copies
`save_<case>/` to `save_<case>_serial/`. In the default build a difference in this comparison fails the run; in a
`make OPT=fast` build it only warns (developer.md §172.2). The screen output is collected in `Screen.log`.

| File | Content |
|---|---|
| `make_init.py` | Writes the terrain and initial water level of the 3 configurations (`d_<configuration>/`) and the settings `p_<case>.txt` (argument `list` prints the case names). Shares the constants with `Check_steepwave.py` and `Fig.py` |
| `Check_steepwave.py` | Items 1–3 |
| `Run.sh`, `Run_MPI.sh` | Input generation, the 8 runs and the checks |
| `Fig.py` | Figures 1 and 2 |
| `result_<case>/` | Results. wave uses the series `probes/probe0001.csv`–`probe0006.csv`, bump uses H0001 (3 s) and H0002 (6 s) |

## Related documents

- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) §2.1 (the thin-layer equations and the
  horizontal-coordinate equations), §2.6 (the formula and properties of 3) and §6.2 (limitations)
- developer.md §100 (design and verification of the variable gravity g′), §110.32 (the edge-depth cap and the arrival
  times of wave) and §166.6 (the dependence of the hump heights of bump on the time step and the grid spacing, and time
  centering), in Japanese
- [The ENC grid](../../../docs/en/users_guide/encgrid.md) §6 — time integration and time centering (`f_time_center`)
- [test/slopefric](../../slopefric/en/README.md) — friction and sediment shear of thin flow (3 also matches the same along-slope uniform flow as 2)
- [test/dbonset](../../dbonset/en/README.md) — rigid sliding on a slope ($`g' = g_e`$ for a uniform layer)
- [test/dbslope](../../dbslope/en/README.md) — uniform flow of the resistance laws of mixture flows

## References

[^yuan16]: Yuan, L., Liu, W., Zhai, J., Wu, S. F., Patra, A. K. and Pitman, E. B. (2016): Refinement on non-hydrostatic shallow granular flow model in a global Cartesian coordinate system. arXiv:1602.03299v2 [physics.geo-ph].
[^savage89]: Savage, S. B. and Hutter, K. (1989): The motion of a finite mass of granular material down a rough incline. *J. Fluid Mech.*, 199, 177–215.
[^mangeney00]: Mangeney, A., Heinrich, P. and Roche, R. (2000): Analytical solution for testing debris avalanche numerical models. *Pure Appl. Geophys.*, 157, 1081–1096.
[^stoker57]: Stoker, J. J. (1957): *Water Waves*. Interscience, New York. (analytical solution of the wet-bed dam break)
