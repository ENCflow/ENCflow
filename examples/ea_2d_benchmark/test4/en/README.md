# ea_2d_benchmark/test4 — water spreading over a flat floodplain from a breached embankment (speed and shape of the front)

> English mirror of examples/ea_2d_benchmark/test4/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

Part of an embankment fails, and up to 20 m³/s of water flow into a horizontal floodplain for five hours. This is Test 4 of the benchmark
of two-dimensional flood models of the UK Environment Agency (Néelz and Pender 2013). The ground has neither slope nor relief, so how far
and how fast the water spreads is decided by the inflow and by friction alone. On flat ground the water should spread from the inflow in
half circles. The test therefore also shows whether the grid makes a model spread faster along its axes or along its diagonals.

The conditions are those of the report (grid 5 m, Manning's n = 0.05), and all shallow-water settings of ENCflow are at their defaults.
Depths and speeds are compared with the range of the results of the 13 models in the report, and with an independent one-dimensional
solution in the radial direction.

**What this example shows**

- **The water spreads equally fast in all directions.** After 1 hour the front is 389 to 390 m from the centre of the inflow, whatever the
  direction. The 0.15 m depth contour after 3 hours is at 513 m in every direction; the one-dimensional solution gives 515 m.
- **Depths are inside the range of the participating models all the time at all four points.** Behind the front they differ from the
  one-dimensional solution by at most 1.3 mm. Speeds are inside the range for 94 to 98 % of the time.
- **The arrival of the front agrees with the one-dimensional solution within 1 minute.** It takes 61 minutes to reach the point 400 m
  away; the participating models take 53 to 62 minutes.
- **Close to the inflow the models do not agree on the speed.** At the point 50 m away, their highest speeds range from 0.35 to 0.52 m/s,
  a factor of 1.5. At 200 m the factor is down to 1.2.
- **A coarser grid of 10 m, four neighbours or leaving out the advection term hardly change the result.** Water spreading slowly over flat
  ground is a problem in which models differ little.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Limits](#limits)
- [Related pages](#related-pages)

![Depth after 3 hours, and depths and speeds at points 1 and 5](figs/overview.webp)

Left: depth after 3 hours (the dashed line is the 0.15 m contour of the one-dimensional solution). Right: depths and speeds at the points
50 m and 400 m from the inflow. Grey is the range of the participating models, the dashed line the one-dimensional solution.

## Setup

| Item | Value |
|---|---|
| Terrain | a horizontal plane at 0 m, 1,000 m from west to east and 2,000 m from south to north |
| Roughness | Manning's n = 0.05 |
| Initial condition | dry ground |
| Inflow | along 20 m in the middle of the western side. It rises to 20 m³/s between 5 minutes and 1 hour, stays there until 4 hours and falls to zero at 5 hours; 285,000 m³ in all |
| Boundaries | all other sides are walls |
| Grid and time step | 5 m (80,000 cells), 0.5 s (largest Courant number 0.38). The run covers 5 hours |
| Output points | points 1 to 5 lie 50, 100, 200, 300 and 400 m east of the inflow, point 6 at 424 m in a diagonal direction. The figures of the report show points 1, 3, 5 and 6 |
| Shallow-water settings | all defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours, momentum-conserving advection of second order) |

Two things are adapted to ENCflow.

- **Inflow**: the total discharge is given to four cells on the western side by a
  [segment inflow](../../../../docs/en/users_guide/boundary.md#segment-inflow-list_bound_inflow).
- **Output points**: probes are placed in the four cells around a point and averaged with the weights of bilinear interpolation.

## What the results are compared with

**The range of the participating models** is the lower and the upper limit of the results of 13 models that solve the full shallow-water
equations (read from the figures of the report; see the [entry page](../../en/README.md#what-the-results-are-compared-with)).

**The one-dimensional radial solution** assumes that the water spreads in half circles around the inflow, and solves the shallow-water
equations with the distance from the centre as the only variable. A finite-volume method written independently of ENCflow is used
([swe1d.py](../../swe1d.py); for the method and its check against an exact solution see
[Test 1](../../test1/en/README.md#what-the-results-are-compared-with); grid 2.5 m). The inflow of 20 m is replaced by a half circle of
the same length (radius 6.4 m). The comparison covers the first 3 hours, before the water reaches the opposite side 1,000 m away.

## Running

```bash
cd examples/ea_2d_benchmark/test4
make            # link to the program, inputs input*/, settings param_*.txt of the sensitivity cases
make run        # run (about 40 minutes)
make figs       # figures in figs/ and en/figs/; also computes the one-dimensional solution if it is missing (refs.py, about 10 seconds)
make tables     # the tables behind the numbers of this page
make sens       # the three sensitivity cases (optional; about 13 minutes)
```

The annotated settings are in `param.txt`. The run takes 40 minutes with 2 threads on a virtual machine with 4 cores (Xeon, 2.1 GHz);
the participating models took 18 seconds to 61 minutes.

`make figs` redraws the figure that also uses the results of the sensitivity cases (`isotropy.svg`) only when `make sens` has finished; otherwise the
figure supplied with the example stays as it is.

## Results

### Spreading of the water

![Depth and speed after 1, 3 and 5 hours](figs/spread.webp)

The water spreads in half circles. The front (the 1 cm depth contour) is 197 m from the centre of the inflow after 30 minutes, 390 m
after 1 hour and 714 m after 2 hours, and it reaches the opposite side (1,000 m) a little after 3 hours. The depth rises steeply behind
the front: after 1 hour it is 0.05 m at 15 m behind the front and 0.1 m at 70 m. Next to the inflow the depth reaches 0.52 m and the
speed 1.6 m/s. The width through which the water flows grows in proportion to the distance, so the speed drops quickly; at point 3, 200 m
away, it does not exceed 0.16 m/s. After 5 hours, when the inflow has ended, the water covers all 200 ha and has levelled out to depths
of 0.10 to 0.16 m (spread evenly, all the water would be 0.14 m deep).

![Distance to the 0.15 m depth contour by direction](figs/isotropy.svg)

The figure shows the distance at which the depth is 0.15 m, for each direction seen from the inflow (0° is east, along the grid; 90° is
north, along the western side; mean of the northern and the southern half). The vertical axis covers 6 m, little more than one cell of the 5
m grid; the other three lines belong to the [sensitivity](#sensitivity) runs. The distance is 243 m after 1 hour and 513 m after 3 hours,
and differs by less than 0.3 m between the directions. The one-dimensional solution gives 243.5 m and 514.6 m. The front itself (depth 1 cm)
after 1 hour lies at 389 to 390 m in every direction, within 1 m of the one-dimensional solution (390 m).

On a grid, the spreading over flat ground can deviate from a circle. In the report, the developer of Ceasg, a model with simplified
equations, explains that it tends to spread faster along the diagonals on perfectly flat ground, and the developers of LISFLOOD-FP write
that they removed the same tendency of an earlier version by computing friction from the speed of both directions together. ENCflow also
computes friction from the speed of both directions together
([ENC grid and time integration](../../../../docs/en/users_guide/encgrid.md#52-friction-and-building-drag)), and it gives the same width
to all eight passages of a cell, along the axes and along the diagonals
([diagonal share](../../../../docs/en/users_guide/diagratio.md)).

### Depths and speeds at the points

![Depths and speeds at points 1, 3, 5 and 6](figs/series.svg)

| Point | Distance from the inflow | Arrival (participating models; one-dimensional solution) | Greatest depth (participating models) | Highest speed (participating models) |
|---|---|---|---|---|
| 1 | 50 m | 10 min (6–13 min; 10 min) | 0.327 m (0.307–0.333) | 0.41 m/s (0.35–0.52) |
| 3 | 200 m | 30 min (25–34 min; 31 min) | 0.229 m (0.212–0.230) | 0.16 m/s (0.14–0.17) |
| 5 | 400 m | 61 min (53–62 min; 62 min) | 0.181 m (0.169–0.183) | 0.11 m/s (0.09–0.14) |
| 6 | 424 m (diagonal) | 65 min (54–67 min; 66 min) | 0.177 m (0.164–0.178) | 0.11 m/s (0.10–0.12) |

Arrival is the time at which the speed exceeds 0.02 m/s. The one-dimensional solution was stored once per minute.

- **Depths** are inside the range of the participating models all the time at all four points. Behind the front they differ from the
  one-dimensional solution by at most 1.3 mm up to 3 hours. They lie in the upper part of the range.
- **Speeds** are inside the range for 94 to 98 % of the time. They leave it only at the moment when the water arrives, by at most
  0.002 m/s.
- **Arrival** agrees with the one-dimensional solution within 1 minute and lies in the late part of the range of the models. In the
  earliest of the models the speed rises gradually over about 5 minutes (the front is smeared) and exceeds 0.02 m/s at points 5 and 6
  about 10 minutes earlier than in the one-dimensional solution. The report puts the differences in arrival at no more than about
  5 minutes, for a travel time of almost 1 hour.
- **The speed at point 1** differs by a factor of 1.5 between the participating models. The report suggests that the way of imposing the
  inflow is the reason. ENCflow is near the middle of the range and within 0.005 m/s of the one-dimensional solution.

### Depth and speed along the distance from the inflow

![Depth and speed along the distance from the inflow, after 1 and 3 hours](figs/radial.svg)

More than 50 m from the inflow, depth and speed coincide with the one-dimensional solution in every direction. Closer than that, the speed
at 45° is higher, by about 0.1 m/s at a distance of 20 m: the real inflow is a straight line of 20 m through which the water enters
eastwards, so the flow next to it is not radial.

The error of the total volume of water is 2 × 10⁻¹⁰ of the inflow.

## Sensitivity

The grid spacing, the number of neighbours and the governing equations are changed. The number of neighbours and the equations are
compared on a 10 m grid, which is faster to run.

| Run | Time inside the range (depths, speeds; mean of 4 points) | Difference of the depths from the default (RMS, largest) | Distance to the 0.15 m depth contour (3 hours) |
|---|---|---|---|
| Default (5 m grid) | 100 %, 96 % | — | 513.3–513.4 m |
| 10 m grid | 100 %, 97 % | 0.4 mm, +7 mm | 513.3–513.5 m |
| 10 m grid, four neighbours (`p_diagratio = 0`) | 100 %, 97 % | 1.2 mm, +11 mm | 513.4–513.5 m |
| 10 m grid, local inertial equations (`f_govequation = 1`) | 100 %, 97 % | 1.7 mm, −7 mm | 513.5 m |

- The largest differences occur only at the moment when the front arrives. Five minutes after the front has passed, every run is within
  4 mm of the default.
- **10 m grid**: the run takes 5 minutes and gives the same result, because flat ground has no relief that needs a fine grid.
- **With four neighbours** the water still spreads in circles. If friction is computed from the speed of both directions together, the
  spreading over flat ground is circular without diagonal edges as well. In [Test 5](../../test5/en/README.md#sensitivity), where a valley
  runs diagonally to the grid, four neighbours do make a difference.
- **The local inertial equations** (without the advection term) give the same result, because except close to the front this is a slow flow
  in which friction balances the slope of the water surface. In the report, too, the models without the advection term gave mostly the same
  results as the full models. The report adds that this test is about spreading, and that the differences are likely to be larger for a
  rapidly advancing wave. [Test 6](../../test6/en/README.md#sensitivity) is an example.

## Limits

- **Without terrain this is an easier problem than a real flood.** On a real floodplain, slight relief, channels and roads decide where the
  water goes, and their influence is larger than the differences between the models (the report concludes the same).
- **The inflow is given.** The growth of the breach and its relation to the level of the river are not computed. For the breaching itself
  see [Breach](../../../../docs/en/users_guide/channel.md#breach-list_channel_breach) and the example
  [levee_breach](../../../levee_breach/en/README.md).
- **There is no exact solution.** The one-dimensional solution is numerical, too, and replaces the inflow by a half circle, which matters
  close to the inflow.
- **The range of the participating models was read from figures.** It has an error of about one pixel, and it holds the results of the
  versions of 2013.

## Related pages

- [Test 5](../../test5/en/README.md): a flood running down a valley. [Test 2](../../test2/en/README.md): a slow flood that fills one
  hollow after the other.
- [Lag of flood fronts on dry ground](../../../../docs/en/users_guide/front_lag.md): when inertia and when friction decides the speed of
  the front.
- [Eight and four neighbours](../../../../docs/en/users_guide/connectivity.md) and the
  [diagonal share](../../../../docs/en/users_guide/diagratio.md): influence of the direction of the grid.

## References

- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, and the results of the participating models)
