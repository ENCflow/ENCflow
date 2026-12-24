# ea_2d_benchmark/test2 — a flood that fills sixteen depressions one after another (how far the water gets, and how much stays)

> English mirror of examples/ea_2d_benchmark/test2/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

A gentle slope of 2 km by 2 km has 4 × 4 depressions, each about 0.5 m deep. 97,200 m³ of water enter at the north-west corner, and the
example follows the water for 48 hours as it fills the depressions one after another and comes to rest. This is Test 2 of the benchmark
of two-dimensional flood models of the UK Environment Agency (Néelz and Pender 2013). On low ground with small undulations, flood water
travels from depression to depression over low sills. Where the water stays in the end, and how much of it, depends on the height of the
sills and on the flow while it passes over them. The test looks at whether this **final distribution** comes out right.

The conditions are those of the report (grid 20 m), and all shallow-water settings of ENCflow are at their defaults. The levels at the
centres of the depressions are compared with the range of the results of the 13 models in the report, and the amounts of water that
passed between the depressions are examined as well.

**What this example shows**

- **The water reaches the same places as in the participating models**: 11 of the 16 depressions (points 1 to 8 and 10 to 12).
- **The level in a full depression is set by the height of its sill.** Seven depressions fill up, and their levels settle 6 to 13 mm
  above the lowest sill of each. 90 % of the inflow stays in these seven.
- **How much water flows east depends on the height of the water surface during the inflow.** In every depression the eastern sill is
  only 2.7 cm higher than the southern one, and water that overflows slowly would go south only. During the inflow the surface stands
  about 20 cm above the sills, so that 37 % of the water which leaves the first depression goes east.
- **The levels are inside the range of the models for at least 99 % of the time at 9 of the 11 points.** The exceptions are points 6
  and 11, where the level is up to 3 mm and 13 mm below the range while the depression fills. The arrival times are on the late side of
  the participating models.
- **The number of neighbours and the governing equations do not change the distribution.** With four neighbours, or with the local
  inertial equations, which drop the advection term, the RMS difference of the levels is 3 mm or less.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Limits](#limits)
- [Related pages](#related-pages)

![Depth after 48 hours, and the levels at points 4, 6, 12 and 10](figs/overview.webp)

Left: depth after 48 hours (the grey shading shows the relief). Right: levels in four depressions; the grey bands are the range of the
participating models.

## Setup

![Inflow over time, and profiles along the northern row and the western column](figs/profiles.svg)

Left: inflow. Middle and right: profiles through the depressions nearest to the inflow corner; the solid blue line is the water surface
after 48 hours, the dotted line the highest level.

| Item | Value |
|---|---|
| Terrain | 2 km by 2 km. A slope that falls at 1/1500 to the south and 1/3000 to the east, with 4 × 4 depressions about 0.5 m deep, 500 m apart. The depressions are numbered from the south-west corner northwards, column by column (points 1 to 4 are the western column) |
| Roughness | Manning's n = 0.03 |
| Initial condition | dry ground |
| Inflow | at most 20 m³/s for about 85 minutes over 100 m southwards from the north-west corner, 97,200 m³ in all. All other sides are walls |
| Grid and time step | 20 m, 4 s (largest Courant number 0.52). The run covers 48 hours |
| Output points | 16 points at the centres of the depressions |
| Shallow-water settings | all defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours, momentum-conserving advection of second order) |

Two things are adapted to ENCflow.

- **Inflow**: a [segment inflow](../../../../docs/en/users_guide/boundary.md#segment-inflow-list_bound_inflow) gives the total discharge
  to five cells at the west end. The northernmost of them lies at the corner and would also take in water through its northern side, so
  one row outside the computational domain is added in the north.
- **Output points**: probes are placed in the four cells around a point and averaged with the weights of bilinear interpolation. In
  addition, 24 transects (`flxy`) on the borders between the depressions record the flow between them.

## What the results are compared with

**The range of the participating models** is the lower and the upper limit of the results of 13 models that solve the full
shallow-water equations (read from the figures of the report; see the
[entry page](../../en/README.md#what-the-results-are-compared-with)). It is not the right answer; it shows whether the result is the
same as that of other models which solve the same equations. The figures cover different times: 24 hours at points 3, 4, 7, 8, 11 and 12,
and 48 hours at points 1, 2, 5, 6, 9 and 10. There are no figures for points 13 to 16, which according to the report stay dry in all
models (point 13 in all but one).

**The height of the sills** gives an expectation, too. The level in a depression that has received enough water should fall to the height
of its lowest sill and stop there. The height is found by searching for the path out of the depression whose highest point is as low as
possible (`sills` in `plot_results.py`).

## Running

```bash
cd examples/ea_2d_benchmark/test2
make            # link to the program, input input*/, settings param_*.txt of the sensitivity cases
make run        # run (about 5 minutes)
make figs       # figures in figs/ and en/figs/
make tables     # the tables behind the numbers of this page
make sens       # the three sensitivity cases (optional; about 10 minutes)
```

The annotated settings are in `param.txt`. The run takes 4.3 minutes with 2 threads on a virtual machine with 4 cores (Xeon, 2.1 GHz);
the participating models took 6 seconds to 19 minutes.

`make figs` redraws the figure that also uses the results of the sensitivity cases (`sens.svg`) only when `make sens` has finished; otherwise the
figure supplied with the example stays as it is.

## Results

### How the water spreads

![Depth after 2 to 48 hours](figs/spread.webp)

During the inflow (until about 1.5 hours) the water spreads over the depressions, and after 2 hours one connected surface covers the
surroundings of points 2, 3, 4, 7 and 8. When the inflow stops, the water moves slowly south and east over the low sills, and after 12
hours almost all of it is inside the depressions. Water that spills from point 6 reaches point 5 after 13 hours, and the level there is
still rising after 48 hours.

### Water that passed between the depressions, and water that stayed

![Water that passed between the depressions in 48 hours (arrows), and water left in them (inside the circles)](figs/paths.svg)

Of the water that leaves the first depression (point 4), 53,472 m³ go south and 31,121 m³ east. The southern sill is at 9.533 m and the
eastern one at 9.560 m, a difference of only 2.7 cm. During the inflow the level at point 4 rises to 9.75 m, and water passes over both
sills (at most 11.7 m³/s to the south and 8.1 m³/s to the east). After the inflow has stopped and the level has fallen below the eastern
sill, water flows only south. The amount that goes east is therefore set by the height of the water surface during the inflow, that is,
by the computed flow.

The report also finds its differences here. All models that solve the full shallow-water equations, and those that drop only the
advection term, bring water to points 10, 11 and 12 in the east. In one of the models that also drop the acceleration term (ISIS Fast
Dynamic) and in a model that fills the depressions in turn without solving the flow (RFSM Direct), the water keeps to the steeper way
south, and these points stay dry.

### Levels

![Levels at points 1 to 12](figs/levels.svg)

"End of the figure" is the last time shown in the figure of the report (24 or 48 hours).

| Point | Lowest sill | Level after 48 h | Water left | Time inside the range | Level at the end of the figure (range of the models) |
|---|---|---|---|---|---|
| 1 | 8.579 m | 8.592 m | 13,469 m³ | 100 % | 8.592 m (8.575–8.595 m) |
| 2 | 8.867 m | 8.878 m | 12,617 m³ | 100 % | 8.878 m (8.869–8.880 m) |
| 3 | 9.200 m | 9.209 m | 12,391 m³ | 100 % | 9.215 m (9.204–9.217 m) |
| 4 | 9.533 m | 9.539 m | 12,152 m³ | 100 % | 9.543 m (9.536–9.545 m) |
| 5 | 8.329 m | 8.176 m | 4,103 m³ | 100 % | 8.176 m (8.156–8.246 m) |
| 6 | 8.617 m | 8.628 m | 12,663 m³ | 86 % | 8.628 m (8.619–8.630 m) |
| 7 | 8.950 m | 8.959 m | 12,433 m³ | 99 % | 8.965 m (8.955–8.967 m) |
| 8 | 9.283 m | 9.290 m | 12,144 m³ | 99.7 % | 9.294 m (9.285–9.294 m) |
| 10 | 8.367 m | 8.072 m | 159 m³ | 100 % | 8.072 m (8.036–8.103 m) |
| 11 | 8.700 m | 8.519 m | 2,144 m³ | 81 % | 8.519 m (8.514–8.573 m) |
| 12 | 9.033 m | 8.879 m | 2,927 m³ | 100 % | 8.879 m (8.858–8.895 m) |

- **Full depressions** (points 1 to 4 and 6 to 8): the level is above the sill during the inflow and approaches the height of the sill
  afterwards. The highest level is above the final one by 21 cm at point 4, 13 cm at point 3, 9 cm at point 8, 6 cm at point 7 and 4 cm
  at point 2; it decreases with the distance from the inflow corner. This is about the same as the report says of the models (about
  20 cm at point 4, 10 cm at points 3 and 8, 5 cm at points 2 and 7).
- **Depressions that do not fill** (points 5, 10, 11 and 12): the level depends on how much water arrives. They hold 9,333 m³ in all
  (10 % of the inflow).
- **Outside the range**: at points 6 and 11 the level is below the lower limit while the depression fills (by up to 3 mm and 13 mm).
- **Arrival times** (the time at which the level has risen by 3 cm) are on the late side of the models: 13.3 hours at point 5 (models 5.1
  to 13.0 hours), 3.8 hours at point 11 (2.0 to 3.6 hours) and 20 minutes at point 4 (11 to 17 minutes), 3 to 13 minutes later than the
  slowest model. The report explains that the flow between the depressions is very shallow, so that small differences change the time of
  overtopping considerably.

The error of the total volume of water is 4 × 10⁻¹⁰ of the inflow.

## Sensitivity

One thing at a time is changed from the default run, and the levels are compared up to 12 hours.

![Levels with another grid spacing, four neighbours and other governing equations](figs/sens.svg)

| Change | Time inside the range (mean of 11 points) | RMS difference of the levels | Largest difference |
|---|---|---|---|
| (default, up to 12 hours) | 93 % | — | — |
| Grid 10 m | 90 % | 1.7 mm | +27 mm |
| Four neighbours (`p_diagratio = 0`) | 91 % | 2.5 mm | +27 mm |
| Local inertial equations (`f_govequation = 1`) | 93 % | 1.6 mm | +20 mm |

- The depressions which the water reaches, and the amount left in each after 12 hours, hardly change (by at most 220 m³ in any depression,
  0.2 % of the 97,200 m³ that were put in). The differences are large only around the time of arrival.
- The local inertial equations give the same result because the flow over the sills is slow and the advection term small. In the report,
  too, the final distribution of the models that drop only the advection term agrees with that of the full models.
- The terrain is smooth, so the heights of the sills on the 10 m and the 20 m grid differ by only 1 mm. On real terrain a coarser grid
  changes the height of the sills, and this can change the result a lot.

## Limits

- **The heights of the sills decide the result.** The eastern and the southern sill differ by 2.7 cm. The error of real elevation data
  is usually larger (±15 cm RMSE is stated for the laser surveys of the Environment Agency;
  [description of the data](https://environment.data.gov.uk/dataset/ce8fe7e7-bed0-4889-8825-19b042e128d2)). To find out which way the
  water goes on real low ground, raise and lower the sills within this error and see how much the result changes.
- **Arrival times are less accurate.** The water that passes over the sills is a few centimetres deep or less. Among the participating
  models, too, the arrival times at points 5 and 10 differ by hours.
- **48 hours are not enough to reach the end.** The level at point 5 is still rising.
- **There is no infiltration, evaporation or drainage**, as the report prescribes. Where thin water stays for a long time, they cannot be
  ignored in reality ([infiltration](../../../../docs/en/users_guide/gwflow.md),
  [evapotranspiration](../../../../docs/en/users_guide/forcing.md)).
- **The range of the models is a guide.** It was read from figures with an error of about one pixel, and it holds the results of the
  versions of 2013.

## Related pages

- [Test 1](../../test1/en/README.md): flooding and draining of one depression, compared with a one-dimensional solution.
- [Test 4](../../test4/en/README.md): spreading over a flat plain without relief.
- [Filling of depressions](../../../../docs/en/users_guide/initial.md#depression-filling-and-initial-channel-depth): the setting that fills
  the depressions up to their sills before the run starts.
- The terrain was made from open data of the Environment Agency
  ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)).

## References

- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, and the results of the participating models)
