# ea_2d_benchmark/test8b — water spilling through a manhole from a surcharged sewer main

> English mirror of examples/ea_2d_benchmark/test8b/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

More water enters a sewer main under a town than it can carry, and it spills through a manhole onto the streets. This is Test 8B of the
benchmark of two-dimensional flood models of the UK Environment Agency (Néelz and Pender 2013). It is computed on the same 2 m grid of a
part of Glasgow as [Test 8A](../../test8a/en/README.md), this time with the buildings. The problem combines two questions: how much water
spills from the pipe to the surface, and where the spilled water goes.

The conditions are those of the report, and all shallow-water settings of ENCflow are at their defaults. The discharge from the manhole and
the levels and speeds in the town are compared with the range of the results of the six models in the report. The participating models solve
the main as a one-dimensional pipe. ENCflow cannot solve a single pipe, so a simple representation is used, in which the flow into the pipe
downstream is a function of the level ([representation of the pipe](#representation-of-the-pipe)).

**What this example shows**

- **Even with the simple representation, the discharge from the manhole agrees with the participating models.** It is 2.1 m³/s at most and
  5,573 m³ in all, within the values of the participating models (2.0 to 2.2 m³/s, 4,954 to 5,840 m³). Most of the spill is decided by the
  difference between the water that enters and the water that a full pipe can carry.
- **Where the water finally collects, the level agrees with the participating models.** Point 3 is inside the range all the time.
- **On the streets on the way, the levels are 1 to 1.5 cm lower than in the participating models.** The range itself is only 2 to 3 cm wide,
  and points 1 and 2 are inside it for 31 and 57 % of the time. This is an error of the 2 m grid: with a 1 m grid, or without the diagonal
  connections, the levels lie almost entirely inside the range ([why](#why-the-levels-at-points-1-and-2-are-low)).
- **The buildings matter for the level where the water finally collects.** If they are ignored, the water also spreads over their sites and
  the level at point 3 is 6 cm lower. On the streets on the way the difference is only 2 cm.
- **The water runs down the streets and reaches the other side of the town in 40 minutes.** It arrives at the lowest street (point 3), 600 m
  from the manhole in a straight line, where it is 0.62 m deep after 5 hours.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Limits](#limits)
- [Related pages](#related-pages)

![Greatest depth, discharge from the manhole, levels and speed at points 1, 2 and 3](figs/overview.webp)

The map shows the greatest depth (▲: manhole, grey: buildings), the graphs show discharge, levels and speed. The grey bands are the range of
the participating models.

## Setup

| Item | Value |
|---|---|
| Terrain and roughness | as in Test 8A (0.96 × 0.4 km, 2 m grid; n = 0.02 on roads and pavements, 0.05 elsewhere) |
| Buildings | the 8,580 cells of which at least half is building are holes in the domain (87,820 cells remain) |
| Initial condition | dry ground; a base flow of 1.6 m³/s in the pipe |
| Sewer main | circular pipe, 1.4 m in diameter and 1,340 m long (roughness coefficient 0.017), with one manhole 2 m deep 467 m from the upstream end |
| Inflow to the pipe | at the upstream end, growing from 1.6 m³/s to 6.3 m³/s after 118 minutes and falling back |
| Boundaries | the edges of the surface are all walls. No infiltration |
| Time step | 0.25 s (largest Courant number 0.67). The run covers 5 hours |
| Output points | the manhole and nine points, most of them on streets. The figures of the report show the discharge of the manhole and points 1, 2 and 3 |
| Shallow-water settings | all defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours, momentum-conserving advection of second order) |

The report leaves the representation of the buildings to the participants. In ENCflow the simplest way is to treat them as walls.

### Representation of the pipe

The [conduit continuum layer](../../../../docs/en/users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit) of ENCflow
represents the areal network of a sewer system on the grid; flow dominated by a single main is outside its range of application. The pipe is
therefore represented as follows.

- **The manhole** is one cell dug down to the bottom of the pipe, and the discharge given to the pipe is added to this cell
  ([internal source](../../../../docs/en/users_guide/boundary.md#internal-sources-list_bound_source)). Its area is the 4 m² of a cell and not
  the specified 1 m², but it stores only 8 m³ of water.
- **The flow into the 873 m of pipe downstream** is taken out as a function of the level in the cell (`div_rule` of a
  [diversion](../../../../docs/en/users_guide/structure.md)). The function is the smaller of the discharge that enters the pipe at critical
  flow and the discharge of the full pipe that is limited by friction.
- **The rest** rises over the rim of the manhole and spills onto the surface. When the level falls, water flows back into the manhole.

![Ground elevation and buildings, the discharge given to the pipe and where it goes, the flow into the pipe downstream](figs/setup.webp)

In the upper right graph, orange is the discharge given to the pipe, green the flow into the pipe downstream and blue the spill to the
surface. The lower right graph shows how the flow into the pipe downstream depends on the level in the manhole. When the level reaches the
ground, the pipe carries about 3.8 m³/s. What exceeds this spills; the spilled water ponds around the manhole, and as the level rises
further, the flow in the pipe grows to 4.1 m³/s.

The water stored in the pipe upstream and the waves in the pipe are not represented.

## What the results are compared with

**The range of the participating models** is the lower and the upper limit of the results of the six models that took part in this test and
solve the full shallow-water equations (InfoWorks ICM, ISIS 2D, MIKE FLOOD, SOBEK, TUFLOW, XPSTORM), read from the figures of the report
(see the [entry page](../../en/README.md#what-the-results-are-compared-with)). All of them solve the pipe in one dimension and link it to
the two-dimensional surface at the manhole.

## Running

```bash
cd examples/ea_2d_benchmark/test8b
make            # download of the data (first time only, into ../data_test8/), link to the program, inputs input/ etc., settings of the sensitivity cases
make run        # run (about 50 minutes)
make figs       # figures in figs/ and en/figs/
make tables     # the tables behind the numbers of this page
make sens       # the three sensitivity cases (optional; about 1 hour in all)
```

The download is shared with [Test 8A](../../test8a/en/README.md#running). The annotated settings are in `param.txt`. The run takes 47
minutes with 2 threads on a virtual machine with 4 cores (Xeon, 2.1 GHz); the participating models took 34 seconds to 19 minutes.

`make figs` redraws the figures that also use the results of the sensitivity cases (`buildings.webp` and `sens.svg`) only when `make sens` has finished;
otherwise the figures supplied with the example stay as they are.

## Results

### Discharge from the manhole

![Discharge of the manhole, levels at points 1, 2 and 3, speed at point 3](figs/series.svg)

| | ENCflow | Participating models |
|---|---|---|
| Beginning and end of the spill | 81 min, 155 min | — |
| Highest discharge | 2.15 m³/s (118 min) | 2.00–2.23 m³/s |
| Total volume spilled | 5,573 m³ | 4,954–5,840 m³ |
| Time of the discharge inside the range | 83 % | — |

The discharge is outside the range while water begins to flow back into the manhole (152 to 161 minutes) and when the discharge is almost
zero, by at most 0.02 m³/s. Of the water spilled, 83 m³ flow back into the manhole after the end of the spill, and 5,490 m³ remain on the
surface.

### Where the water goes

![Depth after 100, 120, 160 and 300 minutes](figs/spread.webp)

| Point | Arrival of the water | Greatest depth | Highest speed | Depth after 5 hours |
|---|---|---|---|---|
| 7 (street, near the manhole) | 96 min | 0.19 m (123 min) | 1.15 m/s | 0 |
| 2 (same street, middle) | 102 min | 0.16 m (126 min) | 0.69 m/s | 0 |
| 8 (same street, west) | 108 min | 0.08 m (129 min) | 0.85 m/s | 0 |
| 9 (western street) | 111 min | 0.12 m (133 min) | 0.85 m/s | 0.02 m |
| 4 (western street, south) | 113 min | 0.17 m (134 min) | 0.63 m/s | 0.01 m |
| 6 (sloping street in the middle) | 104 min | 0.04 m (133 min) | 0.90 m/s | 0 |
| 1 (low place at the end of a street) | 107 min | 0.51 m (142 min) | 0.31 m/s | 0.41 m |
| 5 (street just north of point 3) | 119 min | 0.17 m (139 min) | 0.13 m/s | 0.14 m |
| 3 (lowest street) | 121 min | 0.62 m (5 h) | 0.53 m/s | 0.62 m |

Arrival is the time at which the depth exceeds 2 cm. The manhole lies in a small hollow; the water has to pass its rim before it runs down
the streets. It reaches point 7 after 15 minutes and point 3 after 40 minutes from the beginning of the spill. The depth exceeds 0.1 m on
2.5 ha, 57 % of which are streets (36 % in Test 8A, where rain falls on the whole area).

### Comparison with the participating models

| | Level at point 1 | Level at point 2 | Level at point 3 | Speed at point 3 |
|---|---|---|---|---|
| Time inside the range | 31 % | 57 % | 100 % | 78 % |
| Largest deviation | −15 mm | −14 mm | 0 | −0.04 m/s |
| Highest value: ENCflow | 27.609 m | 28.727 m | 24.274 m | 0.53 m/s |
| Highest value: range of the models | 27.613–27.647 m | 28.737–28.753 m | 24.211–24.279 m | 0.24–0.75 m/s |

- **The levels at points 1 and 2** are up to 1.5 cm below the range: at point 2 around the peak (116 to 158 minutes), at point 1 after the
  peak (from 143 minutes). The peaks of the participating models differ by only 3.4 cm at point 1 and 1.6 cm at point 2. The 1.5 cm are 3 %
  and 9 % of the depths at the peak (0.51 m and 0.16 m). It is an error of the 2 m grid
  ([why](#why-the-levels-at-points-1-and-2-are-low)).
- **The speed at point 3** is up to 0.04 m/s below the range 10 to 30 minutes after the water has arrived.

The error of the total volume of water is 4 × 10⁻¹⁰ of the volume given to the pipe.

## Sensitivity

One thing at a time is changed from the default run, and the results are compared until 200 minutes, when the water has passed through the
town. The buildings are represented in two other ways: ignored (the terrain of Test 8A), and with holes in all cells of which at least a
quarter is building. The third case has 4 neighbours, i.e. no diagonal edges.

![Greatest depth with other representations of the buildings, and the difference of the highest levels](figs/buildings.webp)

![Levels and speeds with other representations of the buildings and with 4 neighbours](figs/sens.svg)

| Run | Level at point 1 | Level at point 2 | Level at point 3 | Speed at point 3 | Difference of the levels from the default (RMS) |
|---|---|---|---|---|---|
| Default (hole if at least half building) | 38 % | 52 % | 100 % | 78 % | — |
| Buildings ignored | 30 % | 52 % | 100 % | 99 % | 19 mm |
| Hole if at least a quarter building | 39 % | 52 % | 85 % | 77 % | 4 mm |
| 4 neighbours (`p_diagratio = 0`) | 70 % | 100 % | 100 % | 97 % | 8 mm |

The percentages are the time inside the range of the participating models until 200 minutes.

- **Even if the buildings are ignored, the levels change by only 2 cm, except at point 3 and at point 5 just north of it.** Almost all the
  water flows on the streets. What changes is the place where the water finally collects: it also spreads over the sites of the buildings
  (890 m³ after 200 minutes, 16 % of the water on the ground), and the level at point 3 is 6 cm lower. The final levels at point 3 of the
  participating models differ by 7 cm as well.
- **The rule for choosing the holes** matters even less. With holes from a quarter building, point 3 is 1 cm higher and the other points
  change by less than 1 cm.
- **4 neighbours**: the highest levels at points 1 and 2 are 0.9 and 1.6 cm higher and lie almost entirely inside the range. The water arrives
  up to 1.5 minutes later, and the level at point 3, where it finally collects, is 0.7 cm lower.

### Why the levels at points 1 and 2 are low

Two effects add up: the 2 m grid is coarse, and water passes more easily through the diagonal connections. The table shows the highest levels
of a trial in which an area of 500 × 360 m from the manhole to points 1 and 2 is cut out, the discharge from the manhole is prescribed, and
the grid and the number of neighbours are changed (the trial is not part of the scripts of this example; on the 2 m grid it gives the same
levels as the run for the whole town).

| | 2 m, 8 neighbours (default) | 2 m, 4 neighbours | 1 m, 8 neighbours | 1 m, 4 neighbours | Range of the models (2 m grid) |
|---|---|---|---|---|---|
| Point 1 | 27.609 m | 27.618 m | 27.620 m | 27.630 m | 27.613–27.647 m |
| Point 2 | 28.727 m | 28.743 m | 28.743 m | 28.751 m | 28.737–28.753 m |

- **Coarse grid**: with a 1 m grid and the default 8 neighbours, the highest levels rise by 1.1 cm (point 1) and 1.6 cm (point 2), and the
  largest deviation from the range is 3 mm. With 4 neighbours they rise as well, by 1.2 and 0.8 cm. On all streets of the cut-out area
  together, the highest levels on the 2 m grid are 0.6 to 0.7 cm lower on average than on the 1 m grid, with either number of neighbours.
- **Diagonal connections**: on the same grid, the highest levels with 8 neighbours are 0.8 to 1.6 cm lower than with 4. Water also passes
  between cells that touch only at a corner, so on the bumpy ground given by the mean elevations of the cells it finds the low places more
  easily. The level from which the pond at point 1 begins to drain, for example, is 27.52 m on the original 0.5 m terrain; on the 2 m grid it
  is 27.52 m with 4 neighbours and 27.50 m with 8.

Each effect is about 1 cm. Differences of 1 to 2 cm in the level cannot be discussed with a 2 m grid.

## Limits

- **The pipe itself is not solved.** The flow downstream is a function of the level, so the water stored in the pipe upstream and the
  pressure waves in the pipe are missing. This representation cannot be used for a network with several manholes. To represent the sewers of
  a town as an areal network, use the [conduit continuum
  layer](../../../../docs/en/users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit) (example
  [sewer_hybrid](../../../sewer_hybrid/en/README.md)); if individual pipes matter, a model of pipe networks is needed.
- **Buildings neither let water in nor store it.** In reality, water above the floor level enters them.
- **A 2 m grid represents neither kerbs nor gutters**, the same limit as in Test 8A. The levels also carry an error of 1 to 2 cm
  ([why](#why-the-levels-at-points-1-and-2-are-low)).
- **The range of the models was read from figures.** It has an error of about one pixel and holds the results of the versions of 2013. The
  result is not compared with observations.

## Related pages

- [Test 8A](../../test8a/en/README.md): a cloudburst over the same town.
- [Example sewer_hybrid](../../../sewer_hybrid/en/README.md): a schematic experiment that represents a sewer main and a network of branches
  in one layer.
- [Example underground_mall](../../../underground_mall/en/README.md): flooding of an underground shopping mall.
- The data of terrain, buildings and pipe inflow are downloaded from two records on Zenodo. The record of the buildings and the pipe inflow
  states no terms of use ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)).

## References

- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, and the results of the participating models)
- Pender, G. and Néelz, S. (2010): *Benchmarking of 2D Hydraulic Modelling Packages: files*. Zenodo. [doi:10.5281/zenodo.15256842](https://doi.org/10.5281/zenodo.15256842). (Data of the buildings and of the inflow to the pipe)
- Sharifian, M. K., Kesserwani, G., Chowdhury, A. A., Neal, J. and Bates, P. (2022): *LISFLOOD-FP 8.1: New GPU accelerated solvers for faster fluvial/pluvial flood simulations - simulation results*. Zenodo. [doi:10.5281/zenodo.6907286](https://doi.org/10.5281/zenodo.6907286). (Data of terrain and roughness)
