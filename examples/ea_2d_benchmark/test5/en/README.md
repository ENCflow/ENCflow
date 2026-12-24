# ea_2d_benchmark/test5 — a dam-break flood running down a valley (arrival time, peak level, speed)

> English mirror of examples/ea_2d_benchmark/test5/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

The 9.45 million m³ of water released by the failure of a small dam run down a valley about 17 km long. This is Test 5 of the benchmark
of two-dimensional flood models of the UK Environment Agency (Néelz and Pender 2013). Inundation maps for dam failure estimate, for the
places downstream, when the water arrives, how high it rises and how fast it flows. This test compares these three on terrain that
resembles a real valley. The upper part of the valley is steep (about 1/100), the lower part flatter (down to about 1/1000), so that
both fast (supercritical) and slow (subcritical) flow occur.

The conditions are those of the report (grid 50 m, Manning's n = 0.04, 30 hours), and all shallow-water settings of ENCflow are at their
defaults. Levels and speeds are compared with the range of the results of the 13 models in the report.

**What this example shows**

- **Arrival times and peak levels agree with the participating models.** At the four points where levels are compared, the result is
  inside the range of the models all the time. The front reaches point 5, 14.7 km downstream, after 3.3 hours (participating models: 2.7
  to 3.5 hours).
- **The greatest depths along the valley are 3 to 5.5 m.** The highest speeds at the output points are about 2 m/s, but 7 m/s is reached
  on steep stretches.
- **Speeds are less certain than levels.** The highest speeds of the participating models at point 3 range from 1.0 to 2.5 m/s, a factor
  of more than two. The speed of ENCflow is inside the range for at least 91 % of the time at three of the four points and for 42 % at
  the remaining point 3 (by at most 0.08 m/s outside).
- **Four tenths of the water end up at the lower end of the valley.** The rest stays in hollows on the way. The final level at the lower
  end depends on how much is left on the way.
- **In a valley that runs diagonally to the grid, eight and four neighbours give different results.** With four neighbours the front
  arrives at the lower end 8 minutes later, and the final level there is below the range of the participating models.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Limits](#limits)
- [Related pages](#related-pages)

![Greatest depth, levels at points 1 and 5, speeds at points 4 and 3](figs/overview.webp)

Left: greatest depth (grey is the terrain of the domain, orange the inflow line). Right: levels and speeds. Dark grey is the range of the
participating models, light grey the range with the runs that the report treats as exceptions.

## Setup

| Item | Value |
|---|---|
| Terrain | valley about 0.8 km wide and 17 km long (domain 19.1 km²), slope about 1/100 in the upper and about 1/1000 in the lower part |
| Roughness | Manning's n = 0.04 |
| Initial condition | dry ground |
| Inflow | along a line of 263 m at the upper end. It rises to 3,000 m³/s between 5 and 10 minutes, stays there for 10 minutes and falls to zero at 100 minutes; 9.45 million m³ in all |
| Boundaries | all other sides are walls (no outflow at the lower end either) |
| Grid and time step | 50 m (7,644 cells), 2 s (largest Courant number 0.51). The run covers 30 hours |
| Output points | seven points along the valley (points 1 to 5 in its lowest part, points 6 and 7 near its edge) |
| Shallow-water settings | all defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours, momentum-conserving advection of second order) |

Two things are adapted to ENCflow.

- **Inflow**: the inflow line lies at 45° to the grid and does not follow an outer edge of the domain. The discharge is therefore shared
  equally by the four cells that touch the line
  ([internal source](../../../../docs/en/users_guide/boundary.md#internal-sources-list_bound_source)). The added water has no initial
  speed, but the slope accelerates it at once.
- **Output points**: probes are placed in the four cells around a point and averaged with the weights of bilinear interpolation.

## What the results are compared with

**The range of the participating models** is the lower and the upper limit of the results of 13 models that solve the full shallow-water
equations (read from the figures of the report; see the [entry page](../../en/README.md#what-the-results-are-compared-with)). It is not
the right answer; it shows whether ENCflow gives the same answer as other models that solve the same equations. The figures show levels
at points 1, 3, 5 and 7, and speeds at points 1, 3, 4 and 7. For two models the report describes why they differ from the others; they
are left out of the range and shown in light grey.

- ANUGA: the front reaches point 5 about 1.5 hours later, and the final level is about 0.5 m lower.
- Speeds of ISIS 2D GPU: unusually high in shallow water at the edge of the flood.

## Running

```bash
cd examples/ea_2d_benchmark/test5
make            # link to the program, input input/, settings param_*.txt of the sensitivity cases
make run        # run (about 7 minutes)
make figs       # figures in figs/ and en/figs/
make tables     # the tables behind the numbers of this page
make sens       # the two sensitivity cases (optional; about 10 minutes)
```

The annotated settings are in `param.txt`. The run takes 6.9 minutes with 2 threads on a virtual machine with 4 cores (Xeon, 2.1 GHz);
the participating models took 9 seconds to 69 minutes.

`make figs` redraws the figures that also use the results of the sensitivity cases (`profile.svg` and `sens.svg`) only when `make sens` has finished;
otherwise the figures supplied with the example stay as they are.

## Results

### The flood in the valley

![Greatest depth, highest speed and arrival of the water](figs/maps.webp)

![Peak level and highest speed along the valley](figs/profile.svg)

The water advances 7.6 km in one hour and 12.5 km in two hours, and reaches point 5, 14.7 km downstream, after 3.3 hours. The flooded
area is 9.1 km², on average about 600 m wide (12 cells). In the first 2.5 km the greatest depth is about 3 m and the highest speed 3 to
7 m/s. Between 9 and 12 km, where the valley is flatter, the depth grows to about 5 m and the speed drops to about 2 m/s (both along the
line of the valley). The highest speed exceeds 3 m/s on 1.2 km². The water surface in the longitudinal section looks like a staircase:
low rises across the valley hold the water back, and it speeds up after passing them.

After 30 hours, 44 % of the water is in the pond around point 5 (within a radius of 1.5 km); the rest is left in hollows on the way.

### Values at the points

![Levels and speeds at the output points](figs/series.svg)

| Point | Distance from the inflow | Arrival (participating models) | Greatest depth | Peak level (participating models) | Highest speed (participating models) |
|---|---|---|---|---|---|
| 1 | 3.3 km | 0.43 h (0.37–0.45) | 3.4 m | 174.76 m (174.53–174.92) | 2.3 m/s (1.8–2.7) |
| 6 | 3.8 km | 0.52 h | 1.4 m | 173.71 m | 2.5 m/s |
| 2 | 5.4 km | 0.72 h | 3.5 m | 166.13 m | 1.9 m/s |
| 3 | 7.1 km | 0.92 h (0.80–0.88) | 5.2 m | 155.86 m (155.64–156.00) | 2.1 m/s (1.0–2.5) |
| 7 | 7.5 km | 1.00 h (0.88–1.05) | 2.8 m | 155.68 m (155.26–155.83) | 1.5 m/s (1.2–1.7) |
| 4 | 10.5 km | 1.50 h | 5.5 m | 152.12 m | 1.9 m/s (1.0–2.2) |
| 5 | 14.7 km | 3.27 h (2.74–3.45) | 4.1 m | 148.57 m (148.57–148.85) | 0.9 m/s |

Arrival is the time at which the level exceeds the ground by 0.1 m.

- **Levels** (points 1, 3, 5, 7): inside the range all the time at every point. The peak levels of the participating models differ by 0.3
  to 0.6 m, which gives an idea of how certain a peak level is with this grid and terrain.
- **Arrival at point 3** is 2 minutes later than in the slowest participating model. At the other three points it is within the range of
  the models.
- **Speeds** are inside the range for 96, 42, 91 and 98 % of the time at points 1, 3, 4 and 7. At point 3 the flow is up to 0.08 m/s
  faster than the upper limit between 1.0 and 2.0 hours, after the front has passed. The highest speeds are inside the range at all four
  points.
- The level at point 5 is still rising slowly after 30 hours, because water drains slowly from the hollows on the way.

The error of the total volume of water is 2 × 10⁻¹⁰ of the inflow.

## Sensitivity

One thing at a time is changed from the default run, and levels and speeds are compared.

![Levels and speeds with four neighbours and with the local inertial equations](figs/sens.svg)

| Change | Time of the levels inside the range (mean of 4 points) | Time of the speeds inside the range (mean of 4 points) | RMS difference of the levels | Largest difference of the levels |
|---|---|---|---|---|
| (default) | 100 % | 82 % | — | — |
| Four neighbours (`p_diagratio = 0`) | 74 % | 90 % | 77 mm | −1.33 m |
| Local inertial equations (`f_govequation = 1`) | 100 % | 93 % | 96 mm | +1.71 m |

- **Four neighbours**: the front arrives 1 to 8 minutes later (more so further downstream), and the final level at point 5 is 4 cm lower,
  below the range of the participating models. The valley runs diagonally to the grid, and with four neighbours the water has to follow
  a staircase. The example shows how the difference between
  [eight and four neighbours](../../../../docs/en/users_guide/connectivity.md) adds up over a long distance. The time of the speeds inside
  the range is longer than in the default run at point 3.
- **Local inertial equations**: the front arrives at almost the same time upstream and earlier further downstream, 11 minutes earlier
  at point 5. The peak levels are 4 to 25 cm lower except at point 5. Both changes stay within the range of the participating models. The
  final levels are the same. In the report, too, one of the models without the advection term (RFSM EDA) reaches point 5 about 0.5 hours
  earlier.
- The largest differences of the levels occur around the arrival of the front. Ten minutes after the front has arrived, they are at most
  0.25 m at points 1, 3 and 7, and at most 0.7 m at point 5, where the level rises steeply.

## Limits

- **Speeds are a guide only.** Even among the participating models the highest speeds differ by a factor of 1.4 to 2.5. A 50 m grid
  averages the relief inside a cell, and the speed at a point changes with the size and position of the cells. When speeds are used to
  judge the hazard, look at the values of the surroundings and not of one point.
- **The failure of the dam is not computed.** The discharge over time is the value assumed in the report. To compute a discharge from the
  growth of a breach, see [Dams and lakes](../../../../docs/en/users_guide/structure.md#dams-and-lakes-list_struct_dam) and the example
  [debris_dam](../../../debris_dam/en/README.md).
- **Sediment and driftwood are not included.** In a real failure the valley floor can be eroded and the flow can carry much sediment
  ([Sediment and bed change](../../../../docs/en/users_guide/geomorph.md)).
- **No water leaves the valley.** The lower end is a wall as well, so the water always collects there. This is a condition of the report.
- **The range of the models is a guide.** It was read from figures with an error of about one pixel, and it holds the results of the
  versions of 2013. Only the time series shown in the report are compared, not its maps of the peak depth.

## Related pages

- [Test 4](../../test4/en/README.md): speed of the front on a flat plain (compared with a one-dimensional radial solution).
- [Test 6](../../test6/en/README.md): a dam-break flow measured in the laboratory.
- [Eight and four neighbours](../../../../docs/en/users_guide/connectivity.md) and
  [lag of flood fronts on dry ground](../../../../docs/en/users_guide/front_lag.md).
- The terrain was made from open data of the Environment Agency
  ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)).

## References

- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, and the results of the participating models)
