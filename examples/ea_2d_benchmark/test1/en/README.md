# ea_2d_benchmark/test1 — flooding and draining of a depression behind a sill (disconnected water bodies)

> English mirror of examples/ea_2d_benchmark/test1/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

The water level at one end of a slope is raised and lowered again, and the example checks that the water which passed over a sill
halfway stays in the depression behind it. This is Test 1 of the benchmark of two-dimensional flood models of the UK Environment
Agency (Néelz and Pender 2013). The situation is the same as when water that has entered through a gap in a levee or a low spot of a
road stays on the protected side after the river has fallen. A model must handle one water surface splitting into two, and ground that
gets wet and dries again.

The conditions are those of the report, and all shallow-water settings of ENCflow are at their defaults. The water levels at two
points in the depression are compared with two things: the range of the results of the 13 models in the report, and an independent
one-dimensional solution.

**What this example shows**

- **The disconnected water stays where it should.** After the level at the end of the slope has fallen, about 10,000 m³ of water
  remain behind the sill, and the level after 20 hours is 10.256 m (the sill is at 10.25 m). The one-dimensional solution gives
  10.255 m, the participating models 10.250 to 10.260 m.
- **The answer is the same as that of the participating models.** The levels at both points are inside the range of the models at all
  times that can be compared. The difference from the one-dimensional solution is at most 8 mm while the depression fills, and below
  1 mm from 4 hours on.
- **The friction of the shallow flow over the sill sets the speed of filling.** It takes about 3 hours after the level at the end has
  reached its maximum until the level in the depression has caught up. The discharge over the sill is at most 1.6 m³/s, three tenths
  of the value for a sill that works as a weir (5.4 m³/s).
- **Grid spacing and governing equations hardly matter here.** With a grid of 20 m or 5 m, or with the local inertial equations, which
  drop the advection term, the RMS difference of the levels is 3 mm or less. The flow is slow, and inertia has almost no effect.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Limits](#limits)
- [Related pages](#related-pages)

![Longitudinal profile of the ground and the water surface, and the level at point 1](figs/overview.svg)

Left: longitudinal profile; the solid blue line is the water surface after 20 hours, the dotted line the highest level. Right: level at
point 1; grey is the range of the participating models, the dashed black line the one-dimensional solution.

## Setup

| Item | Value |
|---|---|
| Terrain | 700 m long, 100 m wide, uniform across the width. It rises at 1/500 from the west end (9.65 m) to the sill at x = 300 m (10.25 m), falls to the bottom of the depression at x = 500 m (9.75 m), and rises again to the east end (10.39 m) |
| Roughness | Manning's n = 0.03 |
| Initial condition | level 9.7 m (water only near the west end) |
| Boundary | the level at the west end rises from 9.7 m to 10.35 m at 1 hour, starts to fall at 11 hours and is back at 9.7 m at 12 hours. The other three sides are walls |
| Grid and time step | 10 m, 2 s (largest Courant number 0.54). The run covers 20 hours |
| Output points | point 1 (x = 400 m) and point 2 (x = 600 m), on the two slopes of the depression, where the ground is at about 10.0 m |
| Shallow-water settings | all defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours, momentum-conserving advection of second order) |

Two things are adapted to ENCflow.

- **Level boundary**: the report gives the level on the west side of the domain. The [level-controlled
  cells](../../../../docs/en/users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage) of ENCflow set the level of cells inside
  the domain, so one column is added outside the west end and the level is given to its cells.
- **Output points**: the points lie on cell borders, so probes are placed in the four cells around a point and averaged with the
  weights of bilinear interpolation.

## What the results are compared with

**The range of the participating models** is the lower and the upper limit of the results of 13 models that solve the full
shallow-water equations (read from the figures of the report). It is not the right answer; it shows whether the result is the same as
that of other models which solve the same equations. The time from 13.3 to 19.8 hours, hidden by the legend of the figure, is left out
and not counted. The names of the models and the method of reading are on the
[entry page](../../en/README.md#what-the-results-are-compared-with).

**The one-dimensional solution** comes from a finite-volume method written independently of ENCflow (grid 5 m;
[swe1d.py](../../swe1d.py)). The terrain and the boundary are uniform across the width, so the problem can be solved with the
one-dimensional shallow-water equations. It is a standard method, with the HLL flux (Toro 2001) and hydrostatic reconstruction, which
keeps still water still over uneven ground (Audusse et al. 2004). It has been checked against the exact solutions of a dam break
(Ritter 1892, Stoker 1957), still water and uniform flow (`python3 ../swe1d.py` prints the errors).

**The amount of water** gives an expectation, too. If the level at the end stays above the sill for long enough, the level in the
depression becomes the same as at the end, 10.35 m; when the level at the end falls, it should drop to the height of the sill, 10.25 m,
and stop there. From the profile, 9,887 m³ of water should then remain in the depression.

## Running

```bash
cd examples/ea_2d_benchmark/test1
make            # link to the program, input input*/, settings param_*.txt of the sensitivity cases
make run        # run (about 30 seconds)
make figs       # figures in figs/ and en/figs/; also computes the one-dimensional solution if it is missing (refs.py, about 20 seconds)
make tables     # the tables behind the numbers of this page
make sens       # the three sensitivity cases (optional; about 5 minutes in all)
```

The annotated settings are in `param.txt`. `make_inputs.py` writes the settings of the sensitivity cases by replacing values of this
file. The run takes 31 seconds with 2 threads on a virtual machine with 4 cores (Xeon, 2.1 GHz); the participating models took 1 to 205
seconds.

`make figs` redraws the figure that also uses the results of the sensitivity cases (`sens.svg`) only when `make sens` has finished; otherwise the
figure supplied with the example stays as it is.

## Results

### Levels over time

![Levels at points 1 and 2: the whole run, the rise and the time after the fall](figs/levels.svg)

| | ENCflow | One-dimensional solution | Range of the models |
|---|---|---|---|
| Time inside the range (point 1, point 2) | 100 %, 100 % | 100 %, 98 % | |
| Time at which the level at point 1 reaches 10.1 m | 2.09 h | 2.12 h | 1.78 to 2.20 h |
| Time at which the level at point 1 reaches 10.3 m | 3.25 h | 3.28 h | 2.73 to 3.39 h |
| Highest level (point 1, point 2) | 10.352 m, 10.352 m | 10.352 m, 10.352 m | 10.346–10.354 m, 10.350–10.355 m |
| Level after 20 hours (point 1, point 2) | 10.256 m, 10.256 m | 10.255 m, 10.255 m | 10.250–10.257 m, 10.250–10.260 m |

- **1 to 2 hours**: the water that has passed the sill first runs down the slope as a sheet about 5 cm thick and collects at the bottom
  of the depression. The level at point 1 seems to stand still at 10.05 m for about 45 minutes while this sheet passes the point. No
  water reaches point 2 until the surface of the pond has risen to the ground there.
- **2 to 4 hours**: the surface of the pond is level, and the levels at points 1 and 2 rise together.
- **From 11 hours on**: when the level at the end falls, the water of the depression flows back over the sill, and its level approaches
  the height of the sill.

### Shape of the water surface

![Longitudinal profiles at eight times; blue is ENCflow, the dashed black line the one-dimensional solution](figs/profiles.svg)

After 1 to 3 hours the surface is high on the side of the boundary and drops over the sill into the depression. After 4 hours there is
one level surface from the west end to the east bank. After 12 hours the level at the west end is back at 9.7 m, and the water of the
depression only runs down the slope west of the sill as a thin sheet. After that, the water at the west end and the water in the
depression are separated by the sill.

### Speed of filling, and the water left at the end

From the change of the volume in the depression, the discharge over the sill is at most 1.6 m³/s while it fills (after 2.8 hours) and at
most 1.0 m³/s while it drains (after 11.2 hours). The water above the sill is 10 cm deep; if the sill worked as a broad-crested weir
with critical flow, 1.705 × 100 m × 0.1¹·⁵ = 5.4 m³/s would pass. Only three tenths of this flows because friction uses up almost the
whole fall of the water surface along the 300 m of shallow flow between the west end and the sill. The time needed to fill the
depression therefore depends on the roughness coefficient as well as on the height of the sill.

The level after 20 hours is 6 mm above the sill because friction lets the last few millimetres of water run off only slowly (the level
then falls by 0.9 mm per hour). The one-dimensional solution also keeps 5 mm. The report says that final levels of the models up to
1 cm above the expected 10.25 m may come from the choice of the depth that separates wet from dry. In the calculations here, a
difference of similar size is already part of the solution of the equations. The water left is 10,093 m³, 2 % more than the 9,887 m³ for
a surface that stops exactly at the height of the sill.

## Sensitivity

One thing at a time is changed from the default run, and the levels are compared.

![Levels with other grid spacings and other governing equations](figs/sens.svg)

| Change | Time inside the range | RMS difference of the levels | Largest difference | Level after 20 hours |
|---|---|---|---|---|
| (default, grid 10 m) | 100 % | — | — | 10.256 m |
| Grid 20 m | 99 % | 2.1 mm | +14 mm | 10.254 m |
| Grid 5 m | 100 % | 0.6 mm | −6 mm | 10.256 m |
| Local inertial equations (`f_govequation = 1`) | 100 % | 2.5 mm | +10 mm | 10.256 m |

In every case the difference is largest when the depression begins to fill. The local inertial equations drop the advection term, so
the answer changes where the flow changes abruptly; here the speed is low and the slope of the water surface almost balances the
friction, so there is hardly any effect. Examples in which the advection term matters are [Test 3](../../test3/en/README.md) and
[Test 6](../../test6/en/README.md).

## Limits

- **The height of the sill must be right on the grid.** This sill is uniform across the width, and its top is nearly flat over several
  cells of the 10 m grid. Real levees and roads are often narrower than a cell. The mean ground elevation of the cell is then too low, so
  that overflow starts too early and less water is left. In that case give the crest elevation to the cell, or represent the levee on the
  edges of cells ([`fn_bank`](../../../../docs/en/users_guide/channel.md),
  [`fn_seawall`](../../../../docs/en/users_guide/geoinfo.md#seawall)).
- **The water that is left does not decrease in this run.** The report prescribes no infiltration, evaporation or drainage. To find out
  how long a real flood takes to disappear, [infiltration](../../../../docs/en/users_guide/gwflow.md) and
  [pumps and gates](../../../../docs/en/users_guide/structure.md) have to be added.
- **The flow has one direction only.** The terrain is uniform across the width, so flow oblique to the grid and flow that spreads in two
  dimensions are not tested here (see [Test 2](../../test2/en/README.md) and [Test 4](../../test4/en/README.md)).
- **The range of the models is a guide.** It was read from figures with an error of about one pixel, and it holds the results of the
  versions of 2013.

## Related pages

- [Test 2](../../test2/en/README.md): sixteen depressions that fill one after another, in two dimensions.
- [Boundary conditions](../../../../docs/en/users_guide/boundary.md): how to give levels and inflows.
- [test/dryfront](../../../../test/dryfront/en/README.md) and [test/filldep](../../../../test/filldep/en/README.md): verification of the
  speed of a front on a dry bed, and of the level at the spill point of a depression.
- The profile was made from open data of the Environment Agency
  ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)).

## References

- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, and the results of the participating models)
- Toro, E. F. (2001): *Shock-Capturing Methods for Free-Surface Shallow Flows*. John Wiley & Sons. (The HLL flux used in the one-dimensional solution)
- Audusse, E., Bouchut, F., Bristeau, M.-O., Klein, R. and Perthame, B. (2004): A fast and stable well-balanced scheme with hydrostatic
  reconstruction for shallow water flows. *SIAM Journal on Scientific Computing*, 25(6), 2050–2065. doi:10.1137/S1064827503431090.
  (Hydrostatic reconstruction)
- Ritter, A. (1892): Die Fortpflanzung der Wasserwellen. *Zeitschrift des Vereines Deutscher Ingenieure*, 36(33), 947–954. (Exact solution
  of a dam break on a dry bed)
- Stoker, J. J. (1957): *Water Waves*. Interscience Publishers. (Exact solution of a dam break on a wet bed)
