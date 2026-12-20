# breach_forest — Flume experiment on controlling a levee-breach flood flow with a flood-defence forest (Shigeeda et al. 2002) computed to compare the spread of the flooded area and the depths and velocities with the measurements

English mirror of [examples/breach_forest/README.md](../README.md).

This example compares the effect of a flood-defence forest that holds back the flood flow from a levee breach with a
flume experiment. Shigeeda et al. (2002) divided a flume with a horizontal floor by a partition into a reservoir and a
flood area, opened a 0.5 m wide gate in the partition almost instantaneously, and let the water stored 0.2 m deep flow
onto the dry flood area (a dam-break flow standing for the flood flow from a levee breach). They placed 10 model
houses in the flood area (Case 1), and in Case 2 added a model of a flood-defence forest of 42 cylinders 0.01 m in
diameter between the gate and the houses. The paper shows in figures the outlines of the flooded area (1.25, 1.50 and
1.75 s) and time series of the depth and the depth-averaged velocity at 5 measuring points (up to 30 s).

The example compares the measured values read from the figures of the paper with a shallow water computation on a
1 cm grid. The flood-defence forest is given as C_D·a (1 layer) of the
[drag of trees and forests](../../../docs/en/users_guide/vegetation.md) of ENCflow, with the value set from the drag
coefficient and the vegetation density of Table 1 of the paper and not fitted to the measurements. The model houses
are excluded with the domain mask. The example also compares computations on coarse grids that do not resolve the
houses (10 and 25 cm), with the houses represented by porosity and size.

**Summary of the results**:

- **Most of the effects of the forest come out in the same direction and with about the same size as measured.** With
  C_D·a of the forest kept at the value of Table 1 of the paper (1.49 /m; not fitted to the measurements), the
  computation gives the delay of the tip on the centre line at 1.25 s (measured 0.13 m, computed 0.13 m), the decrease
  of the velocity at point a (0.20 and 0.18 m/s), the increase of the southward velocity at the southern point e
  (0.12 and 0.10 m/s) and the decrease of the depth at point b behind the houses (3.7 and 4.8 mm). With the drag
  coefficient of a single cylinder, C_D = 1.0, the delay of the tip, the decrease of the velocity at point a and the
  decrease of the depth at point b are about 20 % smaller, and with C_D·a doubled they are 1.5–1.7 times as large,
  too large.
- **The spreading of the flow sideways near the gate caused by the forest does not come out.** In the measurements the
  forest widens the flooded area beside the partition by 0.26 m and raises the depth at point a by 11.6 mm, while the
  computation gives 0.02 m and 0.9 mm. The sensitivity runs with 4 neighbours, a threshold depth of movement of
  1e-5 m, a 0.5 cm grid and other drag of the forest do not give them either. The computation with houses only
  (Case 1) concentrates the flow too much on the gate axis and gives half the measured depth at point e (60 %
  on the 0.5 cm grid and with 4 neighbours; the computation of the paper is close to the measurements).
- **The front advancing over the dry floor lags behind the measurements.** The tip on the centre line at 1.25–1.75 s is
  0.6–0.8 m behind the measured one, and the flooded area is 73–76 % of the measured one. In a one-dimensional dam
  break on a horizontal floor too, the front advances only two thirds of the way of the theoretical solution, and
  this does not change with a finer grid. With 4 neighbours, which do not use the diagonal edges, the lag is about
  halved, about as large as the lag of the computation of the paper (about 0.4 m). Apart from the first 2 s, where
  the lag matters, the depths at the 5 points agree with an RMSE of 4–6 mm.
- **On 10 and 25 cm grids that do not resolve the houses, with the houses represented by porosity and size, the delay
  of the tip and the decrease of the velocity at point a by the forest come out, but the effects away from the forest,
  at points e and b, hardly do.** The lag of the front is about the same as on the 1 cm grid. The depth at point b
  downstream of the houses is 5–9 mm lower than measured with the default drag coefficient of the houses, and
  2.5–5.5 mm lower with the coefficient set to the value of a square prism (2.0).

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Lag of the front](#lag-of-the-front)
- [Sensitivity](#sensitivity)
- [Coarse grids that do not resolve the houses](#coarse-grids-that-do-not-resolve-the-houses)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the data and conditions of use](#source-of-the-data-and-conditions-of-use)
- [Related documents](#related-documents)

## Experiment and data

![Layout of the flume: reservoir, partition and gate, platform of the flood area, houses, flood-defence forest and measuring points](figs/setup.svg)

The figure is the plan of the flume that this example drew from the dimensions in Figs. 1 and 2 of the paper. The
coordinates are those of the paper: x is the downstream distance from the upstream face of the partition, and y is the
lateral distance from the centre line of the gate (positive upward in the figure).

- **Flume**: a horizontal flume is divided by a partition 0.085 m thick into the upstream reservoir (1.93 m long,
  2.98 m wide) and the downstream flood area. A movable gate 0.50 m wide is in the middle of the partition. The flood
  area is a platform 2.79 m long and 2.60 m wide, and its edges other than the partition (north, south and east) are
  drops. All the floors are acrylic.
- **Flow**: water is stored 0.2 m deep in the reservoir, and the gate is opened almost instantaneously (in about
  0.1 s) to let it flow onto the dry platform.
- **Houses** (Cases 1 and 2): 10 square prisms 0.06 m on a side and 0.2 m high stand downstream of the gate in 2 rows
  of 5 (centre spacing 0.15 m, upstream faces at x = 0.96 m and 1.11 m; the houses occupy 16 % of the area).
- **Flood-defence forest** (Case 2): 42 cylinders 0.01 m in diameter and 0.15 m high stand downstream of the
  partition, staggered with a centre spacing S = 0.10 m in 4 rows (alternately 11 and 10 cylinders) over
  y = −0.5 to 0.5 m. The fraction of the cylinder cross-section per unit area is λ = πD²n'/4 = 0.0091 (n' is the
  number of cylinders per unit area). Citing a survey of flood-defence forests compiled by the former Public Works
  Research Institute of the Ministry of Construction (Hamaguchi et al. 1987), the paper puts λ of real forests at
  0.0004 to 0.01.
- **Measurements** (as described in the paper):
  - Outlines of the flooded area: the water surface dyed with uranine was filmed from above the flume with a CCD
    camera, and the images were analysed (Fig. 3).
  - Depth: the water surface lit with a laser light sheet was filmed from the side of the flume, and the images were
    analysed (measuring points a to e; Fig. 4).
  - Velocity: polystyrene foam beads about 5 mm in diameter were released to obtain the surface velocity by PTV,
    converted to the depth-averaged velocity with the relation $`U_a = 0.92\,U_s`$ obtained from experiments on a
    one-dimensional dam-break flow (Akiyama et al. 2002) (Fig. 5). Point b behind the houses has no velocity because
    the beads could not be told apart from air bubbles.
  - Each condition was measured 4 times. The paper does not say whether the values in the figures are the averages
    of the 4 runs or the values of one run.
- **Measured values this example uses** (`data_shigeeda/`; values the author of this example read from the figures of
  the paper; for how they were read and their errors see "Source of the data and conditions of use"):

  | File | Contents |
  |---|---|
  | `fronts.csv` | outlines of the flooded area in the experiment in Fig. 3 (polylines for 2 cases × 3 times) |
  | `depth.csv` | time series of the depth at measuring points a to e in Fig. 4 (0.4 to 30 s) |
  | `velocity.csv` | time series of the depth-averaged velocities u and v at measuring points a, c, d and e in Fig. 5 (1 to 30 s) |

The judgements made in handling the data are as follows.

- **Dimensions**: the 0.75 m and 2.25 m in Fig. 1 (from the centre line of the gate to the north and south walls of
  the reservoir) are read as dimensions to the lines of the walls, and the inner width of the reservoir is taken as
  2.98 m. The 2.60 m width of the platform is placed with a margin of 0.19 m from the walls of the flume on the north
  and south (y = −2.05 to 0.55 m). The positions of the rows of cylinders (the first row at x = 0.10 m) were read
  from Fig. 2.
- **Time**: time 0 of the figures of the paper is taken as the time when the gate starts to open.
- **Directions of the velocity**: u is positive in the x (downstream) direction, and v in the y (upward in the
  figure) direction. The computed v is positive southward, so its sign is reversed for the comparison.

## How the input is made

`make_init.py` writes the input for each grid to `input_dx1/` (and `input_dx0p5/` for the sensitivity) and the
settings of each case to `param_<case>.txt` (`param.txt` is the annotated template of veg, and the other cases are made
from it by replacing lines).

- **Domain and grid**: the x and y of the paper are taken as east and north of the computation, with 484 × 300 cells on
  a 1 cm grid (141904 valid cells). The partition, the houses and the outside of the reservoir are outside the domain
  (walls; `fn_mask`). The partition is the cells whose centres lie at x = 0 to 0.085 m, which is 0.09 m thick on the
  1 cm grid. The ends of the gate and the sides of the houses lie on cell boundaries.
- **Ground elevation**: the floors of the reservoir, the gate and the platform are horizontal at height 0.
- **Drops**: outside the north, south and east edges of the platform (up to the frame of the grid; 0.2 m wide on the
  north and south and 0.02 m on the east) is a low floor at a ground elevation of −0.10 m, and the north, south and
  east sides of the frame of the grid are free outflow (`f_bc_n`, `f_bc_s` and `f_bc_e` = 1 of `&list_bound_edge`).
  Water passing over the edges of the platform falls onto the low floor and leaves through the frame. This form, with
  ordinary cells below the drop, is the one in which [test/brink](../../../test/brink/en/README.md) checks the
  critical flow at a drop. Always-empty prescribed-level cells (level −999 m) below the drop are not used, because
  they throttle the flux down the drop to about 40 % of the critical flow and water collects at the edges of the
  platform ([prescribed-level cells in the chapter on boundary conditions](../../../docs/en/users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage)).
- **Houses**: the cells of the 10 houses (6 × 6 cells per house on the 1 cm grid) are outside the domain. The houses
  are never overtopped.
- **Forest**: C_D·a = C_D n' D of the array of cylinders is given as 1 layer
  ([making C_D·a](../../../docs/en/users_guide/vegetation.md#2-making-c_da-from-stand-data)).
  With n' = 2/(√3 S²) = 115.5 cylinders/m² and D = 0.01 m, a = n' D = 1.155 /m (the vegetation density 1.15 /m of
  Table 1 of the paper), and with C_D = 1.29 (Table 1 of the paper; the value the paper set from the relation between
  the drag coefficient of an array of cylinders and λ of Hayashi et al. 2001), **C_D·a = 1.49 /m**. The drag formula
  has the same form as the model of the paper's computation. The extent is the part downstream of the partition
  (x = 0.09 to 0.40 m, y = −0.55 to 0.55 m) of the rectangle enclosing the 4 rows (with margins of half the spacing of
  the rows and of the cylinders from the outer cylinders), and each cell is weighted by the fraction of its area inside
  the extent. The upstream margin of the first row overlaps the partition, so the extent of 0.344 m² holds 39.8
  cylinders, 95 % of the 42. The height of the cylinders, 0.15 m, is the top of the layer (above the water surface).
  The volume the cylinders occupy (λ = 0.9 %) is not included.
- **Roughness**: Manning's n = 0.01 is given uniformly (Table 1 of the paper; acrylic floor).
- **Initial state**: the reservoir holds water 0.2 m deep, and the rest is dry. The gate opens instantaneously at
  t = 0 (the experiment opened it in about 0.1 s).
- **Probes**: measuring points a to e are at the positions in Fig. 1 of the paper. Probes do not interpolate cell
  values, so probes are placed at the cell centres surrounding each point (2 per point on the 1 cm grid), and
  `plot_results.py` averages them with bilinear weights (`input_dx1/probes.csv`).

## Settings of the computation

| Case | Experiment | Forest |
|---|---|---|
| veg (reference) | Case 2 | forest of cylinders (C_D·a = 1.49 /m) |
| noveg | Case 1 | none |

The grid is 1 cm, the time step 0.002 s (dt = 0.2 Δx), and the computed time 30 s. The Courant number stays at or
below 1 (the default monitoring `f_check_cfl = 1` stops the run above 1, and with 0.004 s it goes above 1 and the run
stops). Distributions are written every 0.25 s up to 10 s, and the probes every 0.05 s. No diffusion term is included
(default). The threshold depth of movement `dd` (the depth at which water starts to move) is the default 1 mm, and the
computed flooded area is counted as the cells with this depth or more ("Results"). The settings are `param.txt` (veg)
and `param_noveg.txt`, and the drag of the forest is `fn_vegdrag1` (raster of C_D·a) and `fn_vegtop1` (top of the layer)
in `input_dx1/geoinfo_veg.txt`, which `fn_geoinfo` points to. The sensitivity cases are in "Sensitivity", and the
cases on coarse grids in "Coarse grids that do not resolve the houses".

## How to run

```bash
cd examples/breach_forest
make              # link to the executable, and the input and settings of all cases (make_init.py)
make run          # compute houses and flood-defence forest (veg) and houses only (noveg) on the 1 cm grid
make figs         # figures (Japanese and English) and tables (English)
make sens         # the 16 cases of the sensitivity and the coarse grids ("Sensitivity", "Coarse grids that do not resolve the houses"; optional)
```

`make run` and `make sens` can compute cases side by side with `make -j`. On a 4-core computer, computing 2 cases at a
time with 2 threads each (`OMP_NUM_THREADS=2 make -j2 run`), `make run` takes about 45 minutes. `make sens` takes
a little over 3 hours in all: the 2 cases with other drag of the forest on the 1 cm grid 45 minutes, the 2 cases with
4 neighbours 20 minutes, the 2 cases on the 0.5 cm grid (up to 10 s) 1 hour 50 minutes, the 2 cases with `dd` = 1e-5 m
(up to 10 s) about 15 minutes, and the 8 cases on the coarse grids less than a minute in all.

The results are written to `result_<case>/`, and the screen output to `Screen_<case>.log`. `plot_results.py` uses only
the cases whose computation has finished for the figures and tables. `data_shigeeda/` is included in the example, so
there is no need to read the paper again.

## Results

The numbers are copied from the tables of `plot_results.py` (printed on the screen in English). The measured values
are read from the figures of the paper and contain the reading errors ("Source of the data and conditions of use").

### Spread of the flooded area

![Outlines of the flooded area at the times of Fig. 3 of the paper: measured and computed (houses only, houses and flood-defence forest)](figs/fronts.webp)

The black lines are the measurements (outlines of the flooded area in the experiment), and the coloured lines are the
1 mm depth contours of the computation (the same value as the threshold depth of movement `dd`). Houses and cells in
the lee of houses enclosed by the computed flooded area are included in the flooded area when the lines are drawn (the
measured outlines are the outer edges of the flooded area). The dashed lines are the sensitivity with 4 neighbours, and
the dotted lines that with `dd` = 1e-5 m (the 1e-5 m depth contours) ("Sensitivity").

Table 1 Spread of the flooded area (measured / computed). The tip is the downstream end of the flooded area on the
centre line of the gate (y = 0), the southern end is the smallest y of the flooded area, the area is the area of the
flooded part of the platform (including enclosed houses), and the side width is the width of the flooded area just
downstream of the partition (x = 0.10 m; the first row of the forest).

| Case | Time (s) | Tip (m) | Southern end (m) | Area (m²) | Side width (m) |
|---|---|---|---|---|---|
| Case 1 | 1.25 | 2.49 / 1.80 | −1.04 / −0.99 | 2.84 / 2.13 | 0.63 / 0.63 |
| Case 1 | 1.50 | 2.86 / 2.05 | −1.40 / −1.22 | 3.70 / 2.76 | 0.62 / 0.59 |
| Case 1 | 1.75 | 2.88 / 2.27 | −1.78 / −1.45 | 4.60 / 3.44 | 0.58 / 0.62 |
| Case 2 | 1.25 | 2.36 / 1.67 | −1.09 / −0.98 | 2.75 / 2.05 | 0.89 / 0.65 |
| Case 2 | 1.50 | 2.68 / 1.92 | −1.40 / −1.19 | 3.54 / 2.68 | 0.80 / 0.60 |
| Case 2 | 1.75 | 2.88 / 2.14 | −1.73 / −1.39 | 4.60 / 3.36 | 0.78 / 0.60 |

- **The computed front lags behind the measurement.** The tip on the centre line is 0.61 to 0.81 m behind the
  measurement at every time (the measured tip at 1.75 s is the east edge of the platform, x = 2.875 m), the southern
  end also lags by 0.05 to 0.34 m, and the flooded area is 73 to 76 % of the measured one. This is a property of the
  shallow water computation, in which a front advancing over a dry bed lags behind ("Lag of the front").
- **The flow spreading sideways past the partition is not reproduced.** In the measurements the forest widens the
  flooded area just downstream of the partition from 0.63 m to 0.89 m (1.25 s) (the photographs of the paper also show
  the forest enlarging the lateral spread near the gate). The computed widths are 0.63 m and 0.65 m, almost unchanged.
  The paper also writes that its computation differs a little from the measurement in the lateral spread near the
  gate.
- The measured areas at 1.75 s happen to have the same value (4.60 m²) in the two cases (the shapes of the outlines
  differ).

### Depths and velocities at the measuring points

![Time series of the depth at measuring points a to e: measured and computed](figs/depth.svg)

![Time series of the depth-averaged velocity at measuring points a, c, d and e: measured and computed](figs/velocity.svg)

Table 2 Errors of the depth at the measuring points (computed − measured; RMSE / mean bias, mm; compared at the
measured times; the ends of the periods are widened by ±0.1 s for the reading errors)

| Case | Period | a | b | c | d | e | All |
|---|---|---|---|---|---|---|---|
| Case 1 | 0–30 s | 11.2 / +0.9 | 17.4 / −10.3 | 3.1 / +1.8 | 1.7 / +0.1 | 9.5 / −8.1 | 10.9 / −3.6 |
| Case 1 | 2–30 s | 5.9 / +5.7 | 2.5 / −1.0 | 2.9 / +1.6 | 1.8 / +0.1 | 10.0 / −8.3 | 5.5 / −0.4 |
| Case 2 | 0–30 s | 13.6 / −10.0 | 14.7 / −9.5 | 3.9 / −1.2 | 3.7 / +2.8 | 4.1 / +2.9 | 10.4 / −4.2 |
| Case 2 | 2–30 s | 4.9 / −3.5 | 3.2 / −1.5 | 3.4 / −0.9 | 3.8 / +3.1 | 4.2 / +3.2 | 4.0 / +0.1 |

Table 3 Errors of the velocity at the measuring points (computed − measured; RMSE / mean bias, m/s; 1–30 s)

| Case | Component | a | c | d | e | All |
|---|---|---|---|---|---|---|
| Case 1 | u | 0.10 / +0.09 | 0.08 / +0.00 | 0.06 / +0.02 | 0.10 / +0.04 | 0.09 / +0.04 |
| Case 1 | v | 0.02 / −0.01 | 0.05 / −0.02 | 0.10 / +0.09 | 0.26 / +0.24 | 0.14 / +0.07 |
| Case 2 | u | 0.12 / +0.11 | 0.05 / −0.02 | 0.08 / +0.01 | 0.13 / −0.11 | 0.10 / −0.00 |
| Case 2 | v | 0.05 / −0.00 | 0.03 / +0.00 | 0.10 / +0.09 | 0.29 / +0.28 | 0.15 / +0.09 |

- **Most of the depth error is the late arrival in the first 2 s.** A depth of 5 mm arrives at point b at 0.90 and
  1.00 s in the computation against 0.62 and 0.74 s measured (Cases 1 and 2). From 2 s on, the depth over all 5 points
  has an RMSE of 5.5 mm (Case 1) and 4.0 mm (Case 2), with biases of −0.4 and +0.1 mm.
- **In the computation with houses only (Case 1), the flow gathers too much on the axis of the gate.** As averages
  over 2 to 10 s, the depth at point a on the axis is 37.8 mm against 31.7 mm measured and the velocity u 1.47 m/s
  against 1.36 m/s, both larger, while at point e to the south the depth is 8.2 mm against 19.3 mm measured, half, and
  the southward velocity v is −0.75 m/s against −1.03 m/s, weaker. The depth at point e agrees from 15 s on. The
  computation of the paper (Fig. 4 of the paper) gives a depth at point e (Case 1) close to the measurement.
- **In the computation with the forest (Case 2), points a and e both come close to the measurements** (as averages
  over 2 to 10 s, the depth at point e is 13.2 mm measured and 15.8 mm computed). The depth at point a is 5 to 10 mm
  lower than measured in the first few seconds (as averages over 2 to 10 s, 43.3 mm measured and 38.8 mm computed),
  and the computation of the paper deviates in the same direction.
- **The velocity u agrees with an RMSE of 0.05 to 0.13 m/s.** The southward v at point e is 0.24 to 0.28 m/s weaker
  than measured in both cases, and v at point d is also 0.09 m/s weaker.

### Effect of the forest

Table 4 Effect of the forest (Case 2 − Case 1). The point values are averages over the measured times from 2 to 10 s
(for the computation, the average of the values interpolated to the measured times).

| Item | Measured Case 1 | Measured Case 2 | Measured difference | Computed Case 1 | Computed Case 2 | Computed difference |
|---|---|---|---|---|---|---|
| Tip on the centre line 1.25 s (m) | 2.485 | 2.359 | −0.126 | 1.800 | 1.670 | −0.130 |
| Southern end 1.25 s (m) | −1.039 | −1.086 | −0.047 | −0.990 | −0.980 | +0.010 |
| Area 1.25 s (m²) | 2.843 | 2.746 | −0.097 | 2.131 | 2.054 | −0.078 |
| Side width 1.25 s (m) | 0.633 | 0.890 | +0.257 | 0.630 | 0.650 | +0.020 |
| Side width 1.50 s (m) | 0.617 | 0.803 | +0.186 | 0.590 | 0.600 | +0.010 |
| Depth at point a (mm) | 31.7 | 43.3 | +11.6 | 37.8 | 38.8 | +0.9 |
| u at point a (m/s) | 1.360 | 1.156 | −0.204 | 1.474 | 1.290 | −0.183 |
| v at point c (m/s) | −0.884 | −0.852 | +0.032 | −0.914 | −0.864 | +0.050 |
| v at point e (m/s) | −1.028 | −1.151 | −0.123 | −0.753 | −0.853 | −0.100 |
| Depth at point b (mm) | 36.2 | 32.5 | −3.7 | 34.8 | 30.0 | −4.8 |

- **The lag of the tip, the reduction of the area, the reduction of the velocity at point a, the increase of the
  southward velocity at point e and the reduction of the depth at point b come out in the same direction and with
  about the same size as measured.** C_D·a of the forest is the value of the paper, not fitted to the measurements.
- **The increase of the depth at point a (measured +11.6 mm) does not come out (computed +0.9 mm).** Taking the
  product of the mean depth and the mean velocity, the unit discharge at point a increases with the forest from 43 to
  50 L/s/m (16 %) in the measurements and decreases from 56 to 50 L/s/m (10 %) in the computation. The computed value
  with the forest agrees with the measurement, and the difference comes from the computation with houses only
  gathering too much flow on the axis (the section above).
- **The widening of the side width (measured +0.26 m) does not come out (computed +0.02 m).** Nor does the spread of
  the southern end (measured −0.05 m).

### The flow in plan

![Depth and velocity at t = 5 s (houses only, houses and flood-defence forest) and the difference of speed due to the forest](figs/map.webp)

- The flow out of the gate hits the rows of houses and splits into flow passing between the houses and flow going
  around the north and south of the rows (as in the photographs of the paper).
- The forest lowers the velocity in the forest and near the axis downstream of it (blue in the right panel) and
  speeds up the flow going around the southern end of the forest (the red band). The flow around the southern end runs
  south-east past the south of the rows of houses and increases the southward velocity at point e.

## Lag of the front

The computed flooded area spreads later than in the experiment ("Results"). To tell whether this lag comes from how the
example is built or from a property of the shallow water computation, a one-dimensional dam break over a horizontal
dry bed was compared with the theoretical solution (Ritter 1892). The channel is 0.2 m wide and 5 m long, the grid
1 cm, the reservoir 1 m long with a depth h0 = 0.2 m, and dt = 0.002 s, and the front after 1 s (the tip with a depth
of 1 mm or more) is compared (the steps and all the numbers are in developer.md §187.5). For the setting that changes
`dd`, the front is counted as the tip with a depth of that `dd` or more and compared with the theoretical position at
the same depth.

| Setting | Front after 1 s (m) |
|---|---|
| Theory (no friction; position of 1 mm depth) | 2.50 |
| Default (no friction) | 1.66 |
| Grid 0.5 cm, 2 cm (no friction) | 1.665, 1.66 |
| 4 neighbours `p_diagratio = 0` (no friction) | 2.23 |
| Threshold depth of movement `dd` = 1e-5 m (no friction; tip with a depth of 1e-5 m or more) | 1.86 (theory at the same depth 2.77) |
| n = 0.01 (the roughness of this example) | 1.56 |
| n = 0.01, 4 neighbours | 1.83 |

- **The lag does not change with a finer grid.** The computed front takes the form of a bore (depth 1.1 to 1.6 cm and
  velocity 1.6 to 1.9 m/s just behind the front) and does not become thinner and faster toward the tip as in theory
  (velocity → $`2\sqrt{g h_0}`$ = 2.8 m/s). In the two-dimensional computation of this example too, the tip at 1.25 s
  on the 0.5 cm grid is only 0.02 m ahead of that on the 1 cm grid ("Sensitivity").
- **It depends strongly on the weight of the diagonal edges `p_diagratio`.** With 4 neighbours (0), the front reaches
  about 90 % of the theory. The choices of the advection term, the cap of the edge depth for dry cells and the outflow
  reduction hardly change the front.
- **Lowering the threshold depth of movement `dd` moves the front forward, but not its ratio to the theoretical
  position at the same depth.** With `dd` = 1e-5 m, the front (the tip with a depth of 1e-5 m or more) moves from
  1.66 m to 1.86 m. The theoretical position at a depth of 1e-5 m also moves from 2.50 m to 2.77 m, so the ratio to the
  theory goes from 0.66 to 0.67.
- **The computation of the paper also lags.** The tip of the paper's computation (finite volume method; a depth of
  1e-5 m or more counted as flooded) at 1.25 s is about 0.4 m behind the measurement. The authors give as reasons
  that in the computation the state never becomes a dry bed however small the threshold, and that the gate in the
  experiment does not open strictly instantaneously. The lag of the 4-neighbour computation of this example (0.36 to
  0.39 m) is about the same as that of the paper's computation ("Sensitivity"). The lag of this example (0.7 m) appears
  to be the lag common to shallow water computations plus a part due to the 8 neighbours.
- **It hardly depends on the depth from which a cell is counted as flooded.** The computed front of this example
  (`dd` = 1 mm) has the form of a bore, so changing that depth from 1e-5 m to 5 mm moves the tip at 1.25 s by only
  0.01 m. Setting `dd` itself to 1e-5 m, the threshold of the paper, lets the thin water move, and the tip advances by
  0.17 to 0.20 m ("Sensitivity").

## Sensitivity

These computations change the drag of the forest, the neighbours of the grid, the grid size and the threshold depth
of movement (`make sens`). The 0.5 cm grid and `dd` = 1e-5 m are computed only up to 10 s to save computing time, and
the point values of all cases are compared over 2 to 10 s.

| Case | What is changed |
|---|---|
| `veg_cd1` | Drag coefficient of the cylinders C_D = 1.0 (the value for a single cylinder; C_D·a = 1.155 /m) |
| `veg_x2` | C_D·a doubled (2.98 /m) |
| `noveg_4nb`, `veg_4nb` | 4 neighbours (`p_diagratio = 0` in `&list_enc`; the diagonal edges are not used) |
| `noveg_dx05`, `veg_dx05` | Grid 0.5 cm (dt = 0.001 s). Up to 10 s |
| `noveg_dd5`, `veg_dd5` | The threshold depth of movement `dd` and the lower bound of the depth in the friction term `dv` set to 1e-5 m (the same as the wet/dry threshold of the paper's computation; the flooded area is also counted from a depth of 1e-5 m). Up to 10 s |

![Sensitivity: time variation of the tip on the axis, and the depth and velocity at point a (drag, neighbours and grid, threshold depth of movement, coarse grids)](figs/sens.svg)

Table 5 Spread of the flooded area (1.25 s) and arrival times in the sensitivity cases (Case 1 / Case 2). The reference
is 8 neighbours, `dd` 1 mm and the 1 cm grid. The cases with other drag of the forest are compared by the effect of the
forest in Table 7.

| Setting | Tip (m) | Southern end (m) | Area (m²) | Side width (m) | Arrival at point b (s) |
|---|---|---|---|---|---|
| Measured | 2.49 / 2.36 | −1.04 / −1.09 | 2.84 / 2.75 | 0.63 / 0.89 | 0.62 / 0.74 |
| Reference | 1.80 / 1.67 | −0.99 / −0.98 | 2.13 / 2.05 | 0.63 / 0.65 | 0.90 / 1.00 |
| 4 neighbours | 2.13 / 1.97 | −0.98 / −1.00 | 2.41 / 2.30 | 0.54 / 0.56 | 0.80 / 0.85 |
| Grid 0.5 cm | 1.82 / 1.69 | −1.01 / −1.01 | 2.14 / 2.05 | 0.56 / 0.57 | 0.90 / 1.00 |
| `dd` = 1e-5 m | 1.97 / 1.87 | −1.00 / −1.02 | 2.39 / 2.34 | 0.80 / 0.80 | 0.80 / 0.85 |

Table 6 Sensitivity of the errors at the measuring points (2 to 10 s; RMSE / bias of computed − measured; the depth
over the 5 points and the velocity over the 4 points)

| Setting | Case | Depth (mm) | u (m/s) | v (m/s) | Depth at point e (mm) |
|---|---|---|---|---|---|
| Reference | Case 1 | 6.2 / −0.9 | 0.09 / +0.06 | 0.15 / +0.08 | 11.6 / −11.1 |
| Reference | Case 2 | 4.2 / −0.5 | 0.10 / +0.01 | 0.16 / +0.09 | 3.9 / +2.6 |
| C_D = 1.0 | Case 2 | 4.3 / −0.8 | 0.11 / +0.03 | 0.16 / +0.09 | 4.3 / +1.4 |
| C_D·a doubled | Case 2 | 4.7 / −0.5 | 0.11 / −0.07 | 0.19 / +0.14 | 3.4 / +3.1 |
| 4 neighbours | Case 1 | 5.3 / +0.2 | 0.08 / +0.04 | 0.12 / +0.06 | 8.7 / −7.5 |
| 4 neighbours | Case 2 | 3.9 / +0.1 | 0.10 / +0.01 | 0.14 / +0.08 | 3.3 / +2.9 |
| Grid 0.5 cm | Case 1 | 5.3 / −0.8 | 0.10 / +0.05 | 0.12 / +0.05 | 9.8 / −8.3 |
| Grid 0.5 cm | Case 2 | 4.3 / −0.6 | 0.10 / +0.01 | 0.14 / +0.08 | 3.4 / +3.0 |
| `dd` = 1e-5 m | Case 1 | 6.2 / −1.0 | 0.09 / +0.06 | 0.15 / +0.08 | 11.6 / −11.1 |
| `dd` = 1e-5 m | Case 2 | 4.2 / −0.5 | 0.10 / +0.01 | 0.16 / +0.09 | 4.0 / +2.4 |

Table 7 Sensitivity of the effect of the forest (Case 2 − Case 1). Case 1 for C_D = 1.0 and C_D·a doubled is the
reference Case 1.

| Item | Measured | Reference | C_D = 1.0 | C_D·a doubled | 4 neighbours | Grid 0.5 cm | `dd` = 1e-5 m |
|---|---|---|---|---|---|---|---|
| Tip 1.25 s (m) | −0.126 | −0.130 | −0.100 | −0.220 | −0.160 | −0.130 | −0.100 |
| Area 1.25 s (m²) | −0.097 | −0.078 | −0.063 | −0.131 | −0.116 | −0.090 | −0.055 |
| Side width 1.25 s (m) | +0.257 | +0.020 | +0.020 | +0.000 | +0.020 | +0.015 | +0.000 |
| Depth at point a (mm) | +11.6 | +0.9 | +0.9 | +0.4 | +0.6 | +1.0 | +0.9 |
| u at point a (m/s) | −0.204 | −0.183 | −0.149 | −0.289 | −0.180 | −0.188 | −0.183 |
| v at point e (m/s) | −0.123 | −0.100 | −0.090 | −0.068 | −0.059 | −0.077 | −0.098 |
| Depth at point b (mm) | −3.7 | −4.8 | −4.1 | −7.3 | −4.4 | −3.8 | −4.8 |

- **The effect of the forest grows with C_D·a.** With the value for a single cylinder, C_D = 1.0 (C_D·a 0.78 times
  the reference), the delay of the tip, the decrease of the velocity at point a and the decrease of the depth at
  point b are about 20 % smaller than in the reference (0.10 m, 0.15 m/s and 4.1 mm), and with C_D·a doubled they are
  1.5 to 1.7 times the reference (0.22 m, 0.29 m/s and 7.3 mm). The closest to the measurements (0.13 m, 0.20 m/s and
  3.7 mm) is the reference with the value of the paper for the tip and the velocity at point a, and C_D = 1.0 for the
  depth at point b. The increase of the southward velocity at point e becomes smaller with the doubled value,
  0.07 m/s (reference 0.10 m/s, measured 0.12 m/s). The widening beside the partition and the rise of the depth at
  point a do not appear with either.
- **With C_D·a doubled, the velocity u at point a in Case 2 itself comes closer to the measurement** (the bias over 2 to
  10 s goes from +0.13 to +0.03 m/s). However, u at point a is 0.11 m/s larger than measured in the computation with
  houses only (Case 1) too, and the effect of the doubled forest (−0.29 m/s) is too large compared with the measured
  one (−0.20 m/s). The bias of v over the 4 points also grows from +0.09 to +0.14 m/s.
- **With 4 neighbours, the lag of the front is about halved.** The tip on the axis at 1.25 s is 0.36 to 0.39 m behind
  the measurement (0.69 m in the reference), about the same as the lag of the paper's computation (about 0.4 m). The
  area becomes 84 to 85 % of the measured one, and the arrival at point b comes earlier. The error of the depth at
  point e with houses only (Case 1) also becomes smaller (RMSE 11.6 → 8.7 mm). The widening beside the partition and
  the rise of the depth at point a caused by the forest do not appear with 4 neighbours either.
- **Refining the grid to 0.5 cm does not change the lag of the front.** The tip on the axis at 1.25 s is at 1.82 and
  1.69 m (1.80 and 1.67 m in the reference), and the area and the arrival at point b are almost the same as in the
  reference (as in the one-dimensional computation in "Lag of the front"). The depth at point e with houses only
  (Case 1) rises to about 60 % of the measurement as an average over 2 to 10 s (11.1 mm; reference 8.2 mm, measured
  19.3 mm), about the same as with 4 neighbours. Of the effects of the forest, the delay of the tip and the decrease
  of the velocity at point a are almost the same as in the reference, the decreases of the area (0.090 m²) and of the
  depth at point b (3.8 mm) come closer to the measurement (0.097 m² and 3.7 mm), and the increase of the southward
  velocity at point e (0.08 m/s) moves away from the measurement (0.12 m/s). The widening beside the partition and
  the rise of the depth at point a do not appear.
- **Setting `dd` to 1e-5 m, the threshold of the paper, advances the tip by 0.17 to 0.20 m** (0.49 to 0.52 m behind the
  measurement at 1.25 s). Thin water less than 1 mm deep spreads beside the partition, and the side width becomes
  0.80 m in both cases (measured 0.63 and 0.89 m). No difference in the side width due to the forest appears. The point
  values from 2 s on hardly differ from the reference (the depths at the measuring points are 1 cm or more).

## Coarse grids that do not resolve the houses

In real flood computations the grid is often larger than the houses, and the houses cannot be represented as holes in
the domain mask. On grids of 10 cm and 25 cm, larger than the side of a house (0.06 m), the houses are represented by
the porosity and size of the
[drag of building clusters](../../../docs/en/users_guide/geoinfo.md#drag-of-building-clusters-urban-inundation), the
forest is given by the same C_D·a as on the 1 cm grid, and the results are compared with the measurements and with the
1 cm computation (`make sens`). On the 25 cm grid, the gate is 2 cells, the group of houses 2 × 4 cells and the forest
1.3 cells along the flow.

- **Layout**: The cell boundaries are placed on the upstream edge of the platform (the downstream face of the partition,
  x = 0.085 m) and on the edges of the gate (y = ±0.25 m). The partition is one column of cells (Δx thick; thicker on
  the side of the reservoir). The reservoir has its north and south walls moved to the nearest cell boundaries
  (y = −2.25 and 0.75 m) and takes the number of columns whose area comes closest to the experiment (5.75 m²): 5.70 m²
  on the 10 cm grid and 6.00 m² on the 25 cm grid. The edges of the platform move to the nearest cell boundaries (on the
  25 cm grid, the north and south edges to y = −2.0 and 0.5 m and the east edge to x = 2.835 m).
- **Houses**: The porosity `fn_gv` (building void fraction) is the fraction of the cell area not covered by houses,
  obtained from the area of the overlap of the house squares with the cell (0.64 to 0.93 in 21 cells on the 10 cm
  grid; 0.91 and 0.94 in 8 cells on the 25 cm grid). The mean building size `fn_bb` is the side of a house, 0.06 m, and
  the cells without houses are filled with the same value. The drag coefficients are compared between the defaults
  (the drag coefficient of a single house `cd` = 1.0 and the group correction `kk` = 1.0) and a computation with `cd`
  set to 2.0, the value for a square prism (Hoerner 1965; `_dg2`).
- **Forest**: C_D·a is weighted by the fraction of the cell area within the extent of the forest (as on the 1 cm grid).
  On the 25 cm grid the north edge of the platform moves 5 cm south, so the forest area is 0.334 m² (0.344 m² on the
  1 cm grid).
- **Time step**: 0.025 s on the 10 cm grid (0.25 Δx; with 0.02 s = 0.2 Δx the output times are not multiples of the
  step) and 0.05 s on the 25 cm grid (0.2 Δx); the maximum Courant numbers are 0.67 and 0.53. The numbers of cells are
  1,503 and 266 (141,904 on the 1 cm grid), and a case takes about 1 to 6 seconds (1 thread).

| Case | Grid | Drag coefficient of a house `cd` |
|---|---|---|
| `noveg_dx10`, `veg_dx10` | 10 cm | 1.0 (default) |
| `noveg_dx25`, `veg_dx25` | 25 cm | 1.0 (default) |
| `noveg_dx10_dg2`, `veg_dx10_dg2` | 10 cm | 2.0 |
| `noveg_dx25_dg2`, `veg_dx25_dg2` | 25 cm | 2.0 |

![Depth distributions at t = 1.50 s on the coarse grids and the 1 cm grid, and the measured outline of the flooded area](figs/coarse.webp)

The time variations of the tip on the axis and of the depth and velocity at point a are in the right column of the
figure in "Sensitivity".

Table 8 Spread of the flooded area (1.25 s) and arrival time at point b on the coarse grids (Case 1 / Case 2). On the
coarse grids the side width is the width of the flooded area in the first column of cells next to the partition
(x = 0.085 to 0.185 m and 0.085 to 0.335 m).

| Grid (representation of the houses) | Tip (m) | Southern end (m) | Area (m²) | Side width (m) | Arrival at point b (s) |
|---|---|---|---|---|---|
| Measured | 2.49 / 2.36 | −1.04 / −1.09 | 2.84 / 2.75 | 0.63 / 0.89 | 0.62 / 0.74 |
| 1 cm (holes; reference) | 1.80 / 1.67 | −0.99 / −0.98 | 2.13 / 2.05 | 0.63 / 0.65 | 0.90 / 1.00 |
| 10 cm (porosity) | 1.78 / 1.69 | −1.05 / −1.05 | 2.48 / 2.32 | 1.40 / 1.40 | 0.90 / 0.95 |
| 25 cm (porosity) | 1.83 / 1.58 | −1.25 / −1.25 | 2.56 / 2.31 | 1.50 / 1.50 | 1.00 / 1.05 |
| 10 cm (porosity, `cd` 2.0) | 1.78 / 1.69 | −1.05 / −1.05 | 2.41 / 2.27 | 1.40 / 1.40 | 0.95 / 1.00 |
| 25 cm (porosity, `cd` 2.0) | 1.58 / 1.58 | −1.25 / −1.25 | 2.44 / 2.31 | 1.50 / 1.50 | 1.00 / 1.05 |

Table 9 Errors at the measuring points on the coarse grids (2 to 30 s; RMSE / bias of model − measured; depth over the 5
points and velocity over the 4 points)

| Grid (representation of the houses) | Case | Depth (mm) | Depth at point b (mm) | u (m/s) | v (m/s) |
|---|---|---|---|---|---|
| 1 cm (holes; reference) | Case 1 | 5.5 / −0.4 | 2.5 / −1.0 | 0.09 / +0.04 | 0.14 / +0.08 |
| 1 cm (holes; reference) | Case 2 | 4.0 / +0.1 | 3.2 / −1.5 | 0.10 / −0.00 | 0.16 / +0.09 |
| 10 cm (porosity) | Case 1 | 7.4 / −0.2 | 9.5 / −8.7 | 0.08 / −0.00 | 0.24 / +0.20 |
| 10 cm (porosity) | Case 2 | 4.6 / +0.2 | 6.8 / −5.7 | 0.08 / −0.03 | 0.28 / +0.23 |
| 25 cm (porosity) | Case 1 | 7.7 / +2.0 | 8.7 / −8.0 | 0.10 / +0.02 | 0.34 / +0.30 |
| 25 cm (porosity) | Case 2 | 7.0 / +3.3 | 6.1 / −5.1 | 0.08 / −0.02 | 0.42 / +0.36 |
| 10 cm (porosity, `cd` 2.0) | Case 1 | 6.5 / +0.6 | 6.1 / −5.5 | 0.08 / −0.01 | 0.23 / +0.19 |
| 10 cm (porosity, `cd` 2.0) | Case 2 | 4.0 / +0.8 | 4.9 / −3.9 | 0.09 / −0.04 | 0.27 / +0.22 |
| 25 cm (porosity, `cd` 2.0) | Case 1 | 7.3 / +3.4 | 5.1 / −4.4 | 0.09 / +0.00 | 0.34 / +0.30 |
| 25 cm (porosity, `cd` 2.0) | Case 2 | 7.4 / +4.6 | 3.7 / −2.5 | 0.08 / −0.04 | 0.40 / +0.35 |

Table 10 Effect of the forest on the coarse grids (Case 2 − Case 1, between the same grid and representation of the
houses; point values are averages over 2 to 10 s)

| Item | Measured | 1 cm (holes) | 10 cm (porosity) | 25 cm (porosity) | 10 cm (`cd` 2.0) | 25 cm (`cd` 2.0) |
|---|---|---|---|---|---|---|
| Tip at 1.25 s (m) | −0.126 | −0.130 | −0.100 | −0.250 | −0.100 | 0.000 |
| Area at 1.25 s (m²) | −0.097 | −0.078 | −0.160 | −0.250 | −0.140 | −0.125 |
| Depth at point a (mm) | +11.6 | +0.9 | +1.3 | +4.8 | +1.2 | +4.7 |
| u at point a (m/s) | −0.204 | −0.183 | −0.189 | −0.245 | −0.189 | −0.243 |
| v at point e (m/s) | −0.123 | −0.100 | −0.020 | +0.033 | −0.028 | +0.024 |
| Depth at point b (mm) | −3.7 | −4.8 | −0.6 | −0.6 | −2.2 | −1.8 |

- **The lag of the front does not depend on the grid size.** The tip on the axis at 1.25 s is 1.78 and 1.69 m on the
  10 cm grid and 1.83 and 1.58 m on the 25 cm grid (Case 1 and Case 2), about as far behind the measurement as on the
  1 cm grid (1.80 and 1.67 m). In the one-dimensional test in "Lag of the front" too, the lag does not change with a
  finer grid.
- **The flow spreading sideways just outside the gate is not represented, and the area comes out larger.** The water
  leaving the gate spreads sideways within the first column of cells next to the partition (10 and 25 cm wide), and the
  width of the flooded area in this column is 1.4 to 1.5 m, about twice the measured side width at the partition (0.63
  to 0.89 m). The area at 1.25 s is 84 to 90 % of the measured one, larger than on the 1 cm grid (75 %). The widening of
  the side width by the forest (+0.26 m in the measurements) cannot be compared on these grids.
- **The depth downstream of the houses (point b) comes out low, and a larger house drag brings it closer.** The depth
  at point b over 2 to 30 s is 5 to 9 mm below the measurement (1 to 1.5 mm on the 1 cm grid), and with `cd` set to 2.0
  it is 2.5 to 5.5 mm below. The flow is supercritical (Froude number 2.4 at point a), so the larger the resistance of
  the houses, the more the depth downstream of the houses increases. The default coefficients underestimate the
  resistance of this group, in which the houses block 40 % of the width of the streets (the same direction as for the
  dense buildings of [toce_urban](../../toce_urban/en/README.md#coarse-grids-with-the-buildings-as-porosity)).
- **The errors of the depth at the points grow, and the southward flow comes out weak.** The RMSE of the depth over 2
  to 30 s is 7.4 and 4.6 mm on the 10 cm grid and 7.7 and 7.0 mm on the 25 cm grid (5.5 and 4.0 mm on the 1 cm grid).
  On the 25 cm grid the depths at points c and d, south of the axis, come out 6 to 11 mm high. The southward velocities
  at points c, d and e are weak: the bias of v over the 4 points is +0.19 to +0.23 m/s on the 10 cm grid and +0.30 to
  +0.36 m/s on the 25 cm grid (+0.08 to +0.09 m/s on the 1 cm grid).
- **The delay of the tip by the forest and the reduction of the velocity at point a also appear on the 10 cm grid**
  (−0.10 m and −0.19 m/s; measured −0.13 m and −0.20 m/s). On the 25 cm grid the difference of the tip is one cell
  (0.25 m) or 0, rounded to the size of a cell. The effects of the forest on v at point e and on the depth at point b
  (measured −0.12 m/s and −3.7 mm; −0.10 m/s and −4.8 mm on the 1 cm grid) hardly appear on the coarse grids (−0.03 to
  +0.03 m/s and −0.6 mm; with `cd` 2.0, −2.2 and −1.8 mm at point b).
- **On the 25 cm grid the increase of the depth at point a comes out large** (+4.8 mm; measured +11.6 mm, +0.9 mm on
  the 1 cm grid). This is because the backwater of the forest spreads to the cells downstream. The value at point a is
  the average of 4 cells, and the difference of the depth averaged over 2 to 10 s is +6.2 mm in the cells of the column
  containing the downstream end of the forest (x = 0.335 to 0.585 m, |y| < 0.25 m) and +3.4 mm in the next column
  downstream. Averaged over the same areas on the 1 cm grid, it is +4.1 and +0.3 mm, so the backwater is confined to
  just downstream of the forest.

## What this model cannot represent, and the limits of accuracy

- **The front advancing over the dry bed lags behind the measurements.** The tip on the axis at 1.25 to 1.75 s is 0.6
  to 0.8 m behind the measurement, and the flooded area is 73 to 76 % of the measured one. This comes from a property of
  the 8-neighbour ENC grid, in which a front advancing over a dry bed lags behind the theoretical solution ("Lag of the
  front" and "Sensitivity"). The arrival times and depths in the first 2 s also differ from the measurements by this
  lag.
- **The forest's action of spreading the flow sideways near the gate is not represented.** In the measurements the
  forest widens the flooded area beside the partition and raises the depth at point a, but in the computation neither
  changes much ("Effect of the forest"). The forest is represented by a uniform drag (C_D·a), so the rise of the water
  surface and the wake around each cylinder and the detailed shape of the water surface at the front edge of the forest
  are not represented.
- **The computation with houses only (Case 1) gathers the flow too much on the axis of the gate.** As an average over
  2 to 10 s, the depth at the southern point e is half the measurement (60 % on the 0.5 cm grid and with
  4 neighbours). The cause is not known. The computation of the paper gives a depth at point e close to the
  measurement.
- **The southward velocities at points e and d come out weak in both cases** (by 0.24 to 0.28 m/s at point e and by
  0.09 m/s at point d).
- **On coarse grids that do not resolve the houses, the effects of the forest away from it and the flow just outside the
  gate do not appear.** With the houses represented by porosity on the 10 and 25 cm grids, the delay of the tip by the
  forest and the reduction of the velocity downstream of the forest appear, but the effects of the forest on the
  velocity at point e and on the depth at point b hardly appear. The depth downstream of the houses comes out 5 to 9 mm
  low with the default drag coefficients ("Coarse grids that do not resolve the houses").
- **The vertical structure is not represented.** The shallow water equations assume hydrostatic pressure, so the dam
  break flow just after the gate opens, the water surface rising in front of the houses and the three-dimensional flow
  around the cylinders are not represented. The surface tension of the thin water at the front and the wetting of the
  acrylic floor are not included either.
- **The gate opens instantaneously.** The experiment opens it in about 0.1 s, and time 0 of the paper's figures is taken
  as the moment the gate starts to open. The difference in the flow in the first 0.1 to 0.2 s leaves an uncertainty of
  about 0.1 s in the position of the front and the arrival times.
- **A cell below a drop that is always empty throttles the flux over the drop.** If the cell below the drop stays empty,
  the flux over the drop is about 40 % of the critical flow
  ([ENC grid](../../../docs/en/users_guide/encgrid.md#53-flux-and-wetdry-rules)). This example avoids it by making the
  ground below the drop a low floor with free outflow at the frame ("How the input is made").
- **Extent and volume of the forest.** C_D·a is given uniformly over the rectangle enclosing the 4 rows, and the margin
  upstream of the first row overlaps the partition, so the number of cylinders in the extent is 95 % of the 42. The
  volume occupied by the cylinders (0.9 %) is not included. The drag takes the values of the paper as they are and is
  not fitted to the measurements.
- **Errors of the measured values.** The measurements are values read from the figures of the paper and contain the
  reading errors (0.3 to 1 mm in depth, 0.02 to 0.03 m/s in velocity, 0.02 m in the outlines and 0.05 s in time).
  Whether the values in the figures are averages of the 4 repetitions or values of a single run is not known. The
  depth-averaged velocities are converted from the surface velocities with a relation from one-dimensional dam break
  flows, and the error of this conversion in the flow around the houses is not known.
- **The computed point values are averages over the size of a cell.** The values of the cells around a point are
  averaged with bilinear weights, so they are averages over 1 cm with the 1 cm grid and over 10 or 25 cm with the coarse
  grids (on the 25 cm grid every point is an average of 4 cells).

## Source of the data and conditions of use

The CSV files in `data_shigeeda/` are values the author of this example read from the experimental values drawn in
the figures of the following paper. The figures and text of the paper are not included.

- Shigeeda, M., Akiyama, J. and Kobayashi, T. (2002): Control of flood flows by placing flood retarding plantations.
  Advances in River Engineering (河川技術論文集), 8, 133–138. doi:10.11532/river.8.0_133 (In Japanese.)

- **How the values were read**: the PDF of the paper is an image scan of printed pages, and the figures are not
  vector graphics. The pages were turned into images (about 15 pixels to 0.1 m in Fig. 3 and 19 pixels to 1 s in
  Figs. 4 and 5) and read as follows.
  - Outlines (Fig. 3): on enlargements of the panels overlaid with a 0.1 m grid, the outer edge of the thick line of
    the experimental outline was read by hand as the vertices of a polyline (42 to 56 points per line). The reading
    error is about 0.02 m.
  - Depth (Fig. 4) and velocity (Fig. 5): the centres of the markers were found by matching templates of the marker
    shapes (filled and open circles) (fit in the read column). The depth markers of the first 1.5 s or so, which
    overlap each other, were read one by one from the visible edges of the circles (overlap). The 7 velocity points
    where template matching was not settled were read by hand (hand). Markers hidden by the lines of the computation
    or by annotations could not be read and are missing. The errors are roughly 0.3 mm (fit) to 1 mm (overlap) in
    depth, 0.02 to 0.03 m/s in velocity, and 0.05 s in time.
- **Use**: the values read are used to compare, with the source cited, with the experimental results shown in the
  figures of the paper. They are not reproductions of the figures. The figures and text of the paper can be seen on the
  J-STAGE page of the paper (the doi above).

## References

- Akiyama, J., Shigeeda, M., Kobayashi, T. and Ota, K. (2002): Fluid forces acting on a square prism in unsteady
  free-surface flows. Annual Journal of Hydraulic Engineering, JSCE, 46, 827–832 (in Japanese). (The relation
  $`U_a = 0.92\,U_s`$ between the surface velocity and the depth-averaged velocity.)
- Hamaguchi, T., Homma, H., Ide, Y., Takahashi, K., Matsuura, S., Shimatani, Y., Oguri, Y. and Fujita, K. (1987):
  Survey of flood-defence forests. Technical Memorandum of PWRI, 2479 (in Japanese). (The range of λ of real
  flood-defence forests.)
- Hayashi, K., Fujii, M. and Shigemura, T. (2001): Fluid forces acting on a group of circular cylinders in an open
  channel. Annual Journal of Hydraulic Engineering, JSCE, 45, 475–480 (in Japanese). (The relation between the drag
  coefficient of an array of cylinders and λ from which the paper set C_D.)
- Hoerner, S. F. (1965): *Fluid-Dynamic Drag*. Published by the author, Midland Park, NJ. (Cited as the source of the
  typical drag coefficient C_D ≈ 2 of a square prism; the table in the book was not checked.)
- Ritter, A. (1892): Die Fortpflanzung der Wasserwellen. *Zeitschrift des Vereines Deutscher Ingenieure*, 36(33),
  947–954. (Theoretical solution of a dam break over a dry bed.)

## Related documents

- [How to set the drag of trees and forests](../../../docs/en/users_guide/vegetation.md) (the steps for making C_D·a
  from the dimensions, the choice of C_D)
- [Drag of trees and forests in the chapter on geographic information](../../../docs/en/users_guide/geoinfo.md#drag-of-trees-and-forests)
  (`fn_vegdrag1–3`, `fn_vegtop1–3`)
- [Chapter on boundary conditions](../../../docs/en/users_guide/boundary.md) (free outflow of edge boundaries, the
  caution about prescribed-level cells below a drop)
- [ENC grid](../../../docs/en/users_guide/encgrid.md#53-flux-and-wetdry-rules) (lag of a front advancing over a dry
  bed and the flux into an empty cell below a drop; diagonal edges and `p_diagratio`)
- [Verification case test/vegdrag](../../../test/vegdrag/en/README.md) (checks of uniform flow with forest drag and
  of the backwater of a forest band of finite length)
- [Example tsunami_mangrove](../../tsunami_mangrove/en/README.md) (flume experiment on a model mangrove forest and a
  tsunami)
- [Example floodplain_forest](../../floodplain_forest/en/README.md) (forest of cylinders on the floodplain of a
  compound channel)
- [List of examples](../../README.en.md)
