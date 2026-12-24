# ea_2d_benchmark/test3 — water that passes a hump by its momentum (momentum conservation)

> English mirror of examples/ea_2d_benchmark/test3/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

A body of water that has run down a slope of 1/200 passes, by its momentum, a hump 25 cm high behind a depression and enters a second
depression. This is Test 3 of the benchmark of two-dimensional flood models of the UK Environment Agency (Néelz and Pender 2013). The
1,310 m³ of water are just enough to fill the first depression; if the water flowed in quietly, not a drop would enter the second one.
The amount that gets there shows whether a model carries the momentum of the flow correctly. In a town, this property matters for the
question of whether water that has spilled from a manhole or run down a steep street passes a rise in the road.

The conditions are those of the report (grid 5 m, Manning's n = 0.01), and all shallow-water settings of ENCflow are at their defaults.
Levels and speed are compared with the range of the results of the 13 models in the report. The result is outside this range, so an
independent one-dimensional solution is used to find out why.

**What this example shows**

- **The water passes the hump by its momentum.** Of the 1,310 m³, 173 m³ (13 %) enter the second depression and raise its level by 8 cm.
- **The result lies above the range of the participating models.** The level at point 2 (second depression) is inside the range for 9 %
  of the time and up to 4 cm too high. The water that passed the hump in the participating models, estimated from their levels, is 92 to
  158 m³.
- **Part of the reason is on the side of the models it is compared with.** In the one-dimensional solution 121 m³ pass the hump on a 5 m
  grid, inside the range, but the amount grows on finer grids and reaches 167 m³ at 0.5 m, above the range. All participating models use
  a grid of about 5 m. In this test, being inside the range and being right are two different things.
- **The rest of the difference is on the side of ENCflow.** With the grid refined to 1.25 m, 190 m³ pass the hump in ENCflow, about 14 %
  more than in the one-dimensional solution on a fine grid (1.8 % of the inflow). In terms of roughness this is a difference of about
  3 %. The reason has not been found.
- **The amount that passes the hump is very sensitive to the roughness.** With Manning's n 10 % smaller it is 263 m³, with n 10 % larger
  105 m³. The one-dimensional solution changes in the same way, so this is a property of the problem, not a habit of the model.
- **Whether water passes the hump does not tell whether a model has the advection term.** With the local inertial equations, which drop
  this term, 176 m³ still pass. The difference shows in the time of arrival and in the rise of the surface in front of the hump.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Limits](#limits)
- [Related pages](#related-pages)

![Longitudinal profile with water surfaces, and the level at point 2](figs/overview.svg)

Left: longitudinal profile; the blue lines are the water surface after 50, 80 and 120 seconds, light blue is the water left after 15
minutes. Right: level at point 2; dark grey is the range of the participating models, light grey the range with the two runs that the
report treats as exceptions, the dashed black line the one-dimensional solution.

## Setup

| Item | Value |
|---|---|
| Terrain | 300 m long, 100 m wide, uniform across the width. It falls at 1/200 from the west end (10.48 m) to the bottom of the first depression at x = 150 m (9.75 m), passes the crest of the hump at x = 200 m (10.0 m), falls to the bottom of the second depression at x = 250 m (9.75 m) and rises to the east end |
| Roughness | Manning's n = 0.01 |
| Initial condition | dry ground |
| Inflow | over the whole width at the west end, from 5 to 35 seconds, at most 65.5 m³/s (0.655 m²/s per metre of width), 1,310 m³ in all. All other sides are walls |
| Grid and time step | 5 m, 0.5 s (largest Courant number 0.52). The run covers 15 minutes |
| Output points | point 1 (x = 150 m, first depression) and point 2 (x = 250 m, second depression) |
| Shallow-water settings | all defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours, momentum-conserving advection of second order) |

Two things are adapted to ENCflow.

- **Inflow**: a [segment inflow](../../../../docs/en/users_guide/boundary.md#segment-inflow-list_bound_inflow) gives the total discharge
  to the 20 cells at the west end. The report prescribes only the discharge, not the speed with which the water enters. The water of a
  segment inflow has the speed that goes with its discharge.
- **Output points**: probes are placed in the four cells around a point and averaged with the weights of bilinear interpolation.

## What the results are compared with

**The range of the participating models** is the lower and the upper limit of the results of 13 models that solve the full
shallow-water equations (read from the figures of the report; see the
[entry page](../../en/README.md#what-the-results-are-compared-with)). Models that do not fully conserve momentum submitted no results
for this test. For two runs the report gives a reason why they differ from the others; they are left out of the range and shown in light
grey.

- Flowroute-i: the roughness coefficient was changed to 0.03 to keep the run stable.
- ISIS 2D: computed with two settings of the inflow boundary; the figure shows the one with the faster front and more water over the
  hump.

**The one-dimensional solution** comes from a finite-volume method written independently of ENCflow ([swe1d.py](../../swe1d.py); for the
method and its check against exact solutions see [Test 1](../../test1/en/README.md#what-the-results-are-compared-with)). The terrain and
the inflow are uniform across the width, so the problem can be solved with the one-dimensional shallow-water equations. It is solved on
grids of 5, 2.5, 1 and 0.5 m to see how much the answer depends on the grid.

## Running

```bash
cd examples/ea_2d_benchmark/test3
make            # link to the program, input input*/, settings param_*.txt of the sensitivity cases
make run        # run (2 seconds)
make figs       # figures in figs/ and en/figs/; also computes the one-dimensional solution if it is missing (refs.py, about 15 seconds)
make tables     # the tables behind the numbers of this page
make sens       # the eight sensitivity cases (optional; about 2.5 minutes)
```

The annotated settings are in `param.txt`. The run times are for 2 threads on a virtual machine with 4 cores (Xeon, 2.1 GHz); the
participating models took 1 to 20 seconds.

`make figs` redraws the figures that also use the results of the sensitivity cases (`volume.svg` and `sens.svg`) only when `make sens` has finished;
otherwise the figures supplied with the example stay as they are.

## Results

### The course of the flow

![Longitudinal profiles at eight times; blue is ENCflow, the dashed black line the one-dimensional solution](figs/profiles.svg)

- **30 to 60 seconds**: the body of water runs down the slope. It reaches point 1 after one minute with a speed of 2.7 m/s.
- **70 to 110 seconds**: the water climbs the hump. Its front passes the crest (10.0 m) and runs down into the second depression.
- **110 to 200 seconds**: the water that did not get over collects in the first depression, and a step in the water surface (a bore)
  travels back up the slope.
- **Later**: the water in the two depressions comes to rest with slow oscillations.

The water surfaces of ENCflow and of the one-dimensional solution almost coincide at all times.

### Levels and speed

![Levels at points 1 and 2, and the speed at point 1](figs/series.svg)

| | Level at point 1 | Level at point 2 | Speed at point 1 |
|---|---|---|---|
| Time inside the range: ENCflow (grid 5 m) | 54 % | 9 % | 87 % |
| Time inside the range: one-dimensional solution (grid 5 m) | 100 % | 100 % | 97 % |
| Time inside the range: one-dimensional solution (grid 0.5 m) | 70 % | 53 % | 75 % |
| Largest deviation: ENCflow | +36 mm | +43 mm | +0.49 m/s |
| After 10 minutes: ENCflow | 9.979 m | 9.832 m | |
| After 10 minutes: one-dimensional solution (grid 0.5 m) | 9.980 m | 9.828 m | |
| After 10 minutes: range of the models | 9.982–9.999 m | 9.804–9.827 m | |

- The level at **point 2** is above the range almost all the time after the water has arrived at 2 minutes. After 10 minutes it is 5 mm
  above the upper limit.
- The level at **point 1** is inside or slightly above the range while the body of water passes, and 3 mm below the lower limit after it
  has settled: more water has passed the hump, so less is left in front of it.
- The largest deviation of the **speed** occurs in the few seconds after the front has reached point 1. The one-dimensional solution
  (grid 0.5 m) deviates by 0.37 m/s at the same place.

### Water that passed the hump, and the grid spacing

![Water left beyond the hump: left, dependence on the grid; right, dependence on the conditions of ENCflow](figs/volume.svg)

The amount of water (m³) beyond the crest of the hump after 15 minutes. The grey area is the range computed from the final levels of the
participating models at point 2, the dashed black line the one-dimensional solution with the same roughness.

| Grid spacing | 5 m | 2.5 m | 1.25 m (one-dimensional solution: 1 m) | 0.5 m |
|---|---|---|---|---|
| ENCflow | 173 | 186 | 190 | — |
| One-dimensional solution | 121 | 147 | 163 | 167 |

- **The one-dimensional solution is in the middle of the range of the models on a 5 m grid, and moves above it on finer grids.** On a
  coarse grid the bore and the steep front are smeared and momentum is lost numerically, so that less water passes the hump. If the value
  on the fine grid is taken as a guide to the right answer, the range of the participating models as a whole is too low. Being inside the
  range with a 5 m grid does not mean that the problem has been solved correctly.
- **ENCflow gives more than the one-dimensional solution on every grid.** On the 5 m grid it is closer to the answer of the fine grid
  (167 m³) than the one-dimensional solution on the same grid. This is partly a coincidence: on finer grids it approaches 190 m³, and a
  difference of 23 m³ from the one-dimensional solution remains.

The remaining difference is 1.8 % of the inflow. It does not shrink when the inflow boundary is treated differently ("Sensitivity" below)
or when the advection term is of first order, and the reason has not been found. In the one-dimensional solution, a change of the
roughness by 10 % adds 84 m³ or takes away 62 m³ ("Sensitivity" below), so the 23 m³ correspond to a difference in roughness of about
3 %. The total volume of water is conserved (the error is 4 × 10⁻⁹ of the inflow).

## Sensitivity

One thing at a time is changed from the default run.

![Levels and speed with a 1.25 m grid, with non-conservative advection and without advection](figs/sens.svg)

| Change | Water beyond the hump | Time of the levels inside the range (mean of 2 points) | Time of the speed inside the range | RMS difference of the levels | Largest difference | Arrival of the front at points 1, 2 |
|---|---|---|---|---|---|---|
| (default, grid 5 m) | 173 m³ | 31 % | 87 % | — | — | 60, 132 s |
| Grid 2.5 m | 186 m³ | 24 % | 80 % | 4.0 mm | +25 mm | 60, 130 s |
| Grid 1.25 m | 190 m³ | 23 % | 72 % | 5.5 mm | −38 mm | 62, 128 s |
| Inflow without speed (`&list_bound_source`) | 177 m³ | 26 % | 87 % | 1.3 mm | −8 mm | 60, 130 s |
| Advection: first-order upwind (`f_advection_scheme = 2`) | 185 m³ | 22 % | 85 % | 2.9 mm | −27 mm | 60, 130 s |
| Advection: form that does not conserve momentum (`f_advection_scheme = 1`) | 114 m³ | 97 % | 90 % | 22 mm | −155 mm | 74, 168 s |
| No advection (local inertial equations, `f_govequation = 1`) | 176 m³ | 35 % | 79 % | 23 mm | +248 mm | 86, 172 s |
| Roughness n = 0.009 (10 % below the given value) | 263 m³ | 10 % | 76 % | 20 mm | +88 mm | 58, 114 s |
| Roughness n = 0.011 (10 % above the given value) | 105 m³ | 100 % | 93 % | 18 mm | −86 mm | 62, 158 s |
| (for reference) one-dimensional solution, grid 0.5 m | 167 m³ | 62 % | 75 % | — | — | 62, 136 s |

- **Form of the advection term**: with the form that does not conserve momentum (an old form that takes upwind differences of the speeds
  at the cell centres), the water beyond the hump drops to 114 m³, and the front arrives 14 seconds later. The time of the levels inside
  the range rises to 97 %, but the result moves away from the one-dimensional solution on the fine grid. Choosing settings only by the
  share inside the range would pick the worse one here. As long as the form conserves momentum, the water beyond the hump does not change
  much between first order (185 m³) and second order (173 m³).
- **No advection**: the water beyond the hump is almost the same as in the default run. The local inertial equations still contain the
  change of the speed with time (local acceleration), so moving water does not stop at once. But the front reaches point 1 26 seconds
  later, and the surface in the first depression rises to 10.11 m for a moment (default 9.98 m). The report regards this test as one that
  identifies models which conserve momentum; the level at point 1 and the time of arrival have to be looked at as well as the level at
  point 2.
- **Speed of the inflow**: if the water is added without speed, the water beyond the hump changes by only 4 m³, because the slope
  accelerates it at once.
- **Roughness**: with n 10 % smaller 263 m³ pass the hump, with n 10 % larger 105 m³, a change by four to five tenths. The
  one-dimensional solution gives 251 m³ and 105 m³. The momentum lost to friction on the way down the slope decides how much water gets
  over the hump. With n = 0.011 the levels are inside the range almost all the time. The roughness of real ground is hard to know to
  within 10 % (the tables of Chow 1959 give 0.011 to 0.015 even for concrete with a trowel finish), so for predictions of such an amount
  the uncertainty of the roughness matters as much as the differences between the models (92 to 158 m³), or more.

## Limits

- **The amount of water that passes the hump is larger than in the independent solution.** A difference of about 14 % remains on finer
  grids, and the reason has not been found. Allow for this much when a decision depends on water passing an obstacle by its momentum.
- **The uncertainty of the roughness matters more than that.** A difference of 10 % in n changes the water beyond the hump by four to five
  tenths. Compare with runs with other values of the roughness.
- **The grid spacing changes the answer.** Even with 5 m cells, 20 along a hump about 100 m long, three tenths less water passed the hump
  in the one-dimensional solution. Where it matters whether water gets over, compare with a run on half the grid spacing.
- **The flow is not perfectly uniform across the width.** In a segment inflow, the inflow faces of the two end cells that touch the
  corners of the walls are closed, and their discharge is shared by the other cells
  ([Boundary conditions](../../../../docs/en/users_guide/boundary.md#segment-inflow-list_bound_inflow)). Until 30 seconds, the water in
  the rows of cells therefore differs by up to ±20 %. In the run without inflow speed it is ±2 %, and the water beyond the hump is almost
  the same.
- **There is no exact solution.** The one-dimensional solution is numerical, too. The difference between its grids of 1 m and 0.5 m
  (4 m³) is a guide to its uncertainty.
- **The range of the models is a guide.** It was read from figures with an error of about one pixel, and it holds the results of the
  versions of 2013.

## Related pages

- [Test 6](../../test6/en/README.md): a dam break, in which the advection term matters much more.
- [Schemes of the advection term](../../../../docs/en/users_guide/advection.md): conservative and non-conservative forms, first and
  second order.
- [test/dambreak](../../../../test/dambreak/en/README.md): comparison with the exact solution of a dam break (speed of the bore).
- [Lag of flood fronts on dry ground](../../../../docs/en/users_guide/front_lag.md).
- The profile was made from open data of the Environment Agency
  ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)).

## References

- Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Tables of Manning's roughness coefficient)
- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, and the results of the participating models)
