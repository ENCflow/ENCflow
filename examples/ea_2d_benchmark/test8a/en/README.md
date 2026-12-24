# ea_2d_benchmark/test8a — a cloudburst over a town and water welling up at one point (shallow flow along streets)

> English mirror of examples/ea_2d_benchmark/test8a/README.md. The Japanese file is the master copy.

[日本語](../README.md) | [entry page of the benchmark](../../en/README.md)

Rain of 400 mm/h falls on a town for 3 minutes, and then up to 5 m³/s of water well up at one point beside a street. This is Test 8A of the
benchmark of two-dimensional flood models of the UK Environment Agency (Néelz and Pender 2013), computed on a 2 m grid of the real terrain
of 0.4 × 0.96 km of Glasgow in Scotland. The test shows how well a model can represent what is common in computations of surface water
flooding: flow a few centimetres to a few decimetres deep that follows the streets and collects in low places.

The conditions are those of the report, and all shallow-water settings of ENCflow are at their defaults. Levels and speeds are compared with
the range of the results of the 12 models in the report. The terrain data are large; they are not included here but downloaded from public
records when the example is run.

**What this example shows**

- **The levels agree with the participating models.** At the four points compared they are inside the range of the models for at least 99 %
  of the time (at most 3 mm outside).
- **The water follows the streets and collects in a few low places.** Only 14 % of the area is ever deeper than 0.1 m, and 36 % of this is on
  streets (streets and pavements cover 15 % of the area). After 5 hours, one third of the water lies around the lowest street.
- **Two peaks of different nature reach the same places.** The first comes from the rain that collects directly from the surroundings of
  each point (after 5 to 13 minutes), the second from the water that has welled up and run down the streets (after 40 to 50 minutes). Which
  of the two is higher, and how much water stays, differs from point to point.
- **On this grid the speeds are of little use for a comparison.** The highest speeds of the participating models at point 6 range from 0.5 to
  2.0 m/s, a factor of 4. The speed of a flow 3 to 6 cm deep changes with the way in which the terrain is turned into 2 m cells.

**Contents**

- [Setup](#setup)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Limits](#limits)
- [Related pages](#related-pages)

![Greatest depth, levels at points 1, 2 and 3, speeds at points 2 and 6](figs/overview.webp)

The map shows the greatest depth (▲: point inflow), the graphs show levels and speeds. Grey is the range of the participating models.

## Setup

| Item | Value |
|---|---|
| Terrain | 0.96 × 0.4 km of Glasgow (around Cockenzie Street), 21 to 37 m above datum. Laser-scan terrain of 0.5 m (without buildings and vegetation), averaged over each 2 m cell. Buildings are ignored (as the report prescribes) |
| Roughness | Manning's n = 0.02 (roads and pavements), 0.05 (elsewhere) |
| Initial condition | dry ground |
| Rain | 400 mm/h from 1 to 4 minutes (20 mm or 7,712 m³ in all), uniform over the area |
| Point inflow | one point in the north-east, from 20 to 55 minutes, at most 5 m³/s (37 to 39 minutes), 4,292 m³ in all |
| Boundaries | all walls. No infiltration, no drains |
| Grid and time step | 2 m (96,400 cells), 0.25 s (largest Courant number 0.61). The run covers 5 hours |
| Output points | nine points, most of them on streets. The figures of the report show points 1, 2, 3 and 6 |
| Shallow-water settings | all defaults ([dynamic wave](../../../../docs/en/users_guide/shallow_water.md), eight neighbours, momentum-conserving advection of second order) |

![Ground elevation and streets, rain and point inflow over time](figs/setup.webp)

Two things are adapted to ENCflow.

- **Roughness**: cells of which at least half is road or pavement in the 0.5 m data get 0.02, the others 0.05.
- **Point inflow and output points**: the inflow is added to the one cell that contains the point
  ([internal source](../../../../docs/en/users_guide/boundary.md#internal-sources-list_bound_source)). The values at the output points are
  averages of probes in the four cells around a point with the weights of bilinear interpolation.

The rain is given as uniform rain ([Rain and weather](../../../../docs/en/users_guide/forcing.md)).

## What the results are compared with

**The range of the participating models** is the lower and the upper limit of the results of 12 models that solve the full shallow-water
equations (read from the figures of the report; see the [entry page](../../en/README.md#what-the-results-are-compared-with)).

One reason for the width of the range is the terrain. The models derive the elevation of a 2 m cell from the same 0.5 m terrain in different
ways, so that the ground elevations at the output points differ by 0.05 to 0.1 m. At points 6, 8 and 9 this is as much as the depth at the
peak. The report concludes that a grid of 2 m is probably not fine enough to look at shallow flow in a town in detail.

## Running

```bash
cd examples/ea_2d_benchmark/test8a
make            # download of the terrain (first time only, into ../data_test8/), link to the program, input input/, settings of the sensitivity cases
make run        # run (about 80 minutes)
make figs       # figures in figs/ and en/figs/
make tables     # the tables behind the numbers of this page
make sens       # the three sensitivity cases (optional; about 17 minutes in all)
```

The first `make` downloads the data of Tests 8A and 8B (about 23 MB) from two records on Zenodo, checks their contents and stores them in
`../data_test8/` ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)). The annotated settings
are in `param.txt`. The run takes 82 minutes with 2 threads on a virtual machine with 4 cores (Xeon, 2.1 GHz); the participating models took 1
to 25 minutes.

`make figs` redraws the figures that also use the results of the sensitivity cases (`grid.webp` and `sens.svg`) only when `make sens` has finished;
otherwise the figures supplied with the example stay as they are.

## Results

### Where the water collects

![Depth after 20, 40, 60 and 300 minutes](figs/spread.webp)

- **1 to 4 minutes (rain)**: the whole area becomes wet, and the water runs at once to the streets and low places. After 12 minutes the depth
  at point 1, a low place at the end of a street, reaches 0.52 m.
- **20 to 55 minutes (point inflow)**: the water that wells up in the north-east runs down the street from east to west (points 7, 2, 8),
  turns south along the western street (points 9, 4) and collects on the lowest street (point 3). The inflow peaks after 38 minutes; the
  depth peaks after 41 minutes at point 7, 45 minutes at point 8 and 49 minutes at point 9.
- **Later**: water keeps collecting slowly in the low area around point 3. After 5 hours it is 0.74 m deep there, and 34 % of the water lies
  within a radius of 60 m.

The greatest depth exceeds 0.1 m on 5.4 ha and 0.3 m on 1.8 ha of the 38.6 ha.

![Highest speed](figs/speed.webp)

Fast flow is confined to the streets. Where the water gets deeper than 5 cm, the highest speed exceeds 1 m/s on 1.0 ha, and 96 % of this area
lies on the streets. The fastest place, 2.8 m/s, is on the street that leads down from the inflow point, upstream of point 7.

### Peaks at the points

![Levels at points 1, 2, 3 and 6, speeds at points 2 and 6](figs/series.svg)

| Point | Peak depth of the rain (first 15 minutes) | Peak depth of the point inflow (after 15 minutes) | Highest speed | Depth after 5 hours |
|---|---|---|---|---|
| 7 (street, near the point inflow) | 0.15 m (6 min) | 0.29 m (41 min) | 1.40 m/s | 0 |
| 2 (same street, middle) | 0.15 m (9 min) | 0.22 m (43 min) | 0.92 m/s | 0 |
| 8 (same street, west) | 0.06 m (11 min) | 0.10 m (45 min) | 0.94 m/s | 0 |
| 9 (western street) | 0.11 m (13 min) | 0.13 m (49 min) | 0.91 m/s | 0.02 m |
| 4 (western street, south) | 0.15 m (15 min) | 0.18 m (50 min) | 0.67 m/s | 0.02 m |
| 6 (sloping street in the middle) | 0.03 m (10 min) | 0.06 m (46 min) | 1.17 m/s | 0 |
| 1 (low place at the end of a street) | 0.52 m (12 min) | 0.56 m (49 min) | 0.22 m/s | 0.41 m |
| 5 (street just north of point 3) | 0.18 m (7 min) | 0.26 m (5 h) | 0.34 m/s | 0.26 m |
| 3 (lowest street) | 0.35 m (still rising) | 0.74 m (5 h) | 0.32 m/s | 0.74 m |

- On the sloping street (point 6) the water is only 6 cm deep but runs at 1.2 m/s. In the low places (points 1 and 3) it is deep but hardly
  moves. The kind of hazard changes within a few hundred metres.
- Points 1, 5 and 3 have no outlet, so water is left there after 5 hours.

### Comparison with the participating models

| | Level at point 1 | Level at point 2 | Level at point 3 | Level at point 6 | Speed at point 2 | Speed at point 6 |
|---|---|---|---|---|---|---|
| Time inside the range | 99 % | 100 % | 100 % | 100 % | 93 % | 100 % |
| Largest deviation | −3 mm | 0 | 0 | 0 | +0.02 m/s | 0 |
| Peak: ENCflow | 27.657 m | 28.790 m | 24.394 m | 27.024 m | 0.92 m/s | 1.17 m/s |
| Peak: range of the models | 27.656–27.694 m | 28.760–28.819 m | 24.363–24.402 m | 26.946–27.081 m | 0.61–1.00 m/s | 0.49–1.99 m/s |

- **Levels**: the peak at point 1 is almost exactly at the lower limit of the range.
- **Speeds**: at point 2 the speed is up to 0.02 m/s above the range around the peak of the point inflow (41 to 45 minutes).

The error of the total volume of water is 4 × 10⁻¹⁰ of the sum of rain and point inflow.

## Sensitivity

The grid is coarsened to 4 m, and on this 4 m grid the number of neighbours and the governing equation are changed one at a time. The graphs
and the table cover the first 90 minutes, the map of the highest levels all 5 hours. The report considers even the prescribed 2 m grid
possibly too coarse.

![Levels and speeds with a 4 m grid, four neighbours and the local inertial equations](figs/sens.svg)

| Run | Time inside the range (mean of the levels at 4 points, speeds at 2 points) | Difference of the levels (RMS, largest) |
|---|---|---|
| Default (2 m grid) | 100 %, 96 % | — |
| 4 m grid | 86 %, 77 % | from the default: 12 mm, +34 mm |
| 4 m grid, 4 neighbours (`p_diagratio = 0`) | 100 %, 69 % | from the 4 m grid: 11 mm, −25 mm |
| 4 m grid, local inertial equations (`f_govequation = 1`) | 60 %, 75 % | from the 4 m grid: 11 mm, +37 mm |

![Difference of the highest level on a 4 m grid](figs/grid.webp)

- **Whatever is changed, the levels differ by about 1 cm (RMS), and the water collects in the same places.** This is less than the range of
  the participating models (4 to 14 cm, depending on the point). The time inside the range nevertheless changes a lot, because the level at
  point 1 lies close to the lower limit of the range and that at point 3 close to the upper limit, where 1 cm decides between inside and
  outside. The deviations stay within 8 mm on the 4 m grid and within 22 mm with the local inertial equations.
- **4 m grid**: at 95 % of the places wet on both grids the highest levels differ by less than 3 cm, and the area deeper than 0.1 m changes
  only from 5.4 to 5.2 ha. On the street from point 8 to point 9 the level is about 3 cm lower. The computational work falls to 1/8 (number
  of cells and time step). This is enough to see where the water goes and how deep it is, but too coarse to compare differences of a few
  centimetres.
- **4 neighbours** (no diagonal edges): more water stays on the streets; the peak at point 2 is 2 cm higher, and the level at the lowest
  point 3 is 2 cm lower. The difference from the 2 m grid is smaller than that of the 4 m grid with 8 neighbours, the default (RMS 6 mm).
  With 8 neighbours water also passes between cells that touch only at a corner, and on the bumpy ground of a coarse grid it passes too
  easily (compared with a 1 m grid in [Test 8B](../../test8b/en/README.md#why-the-levels-at-points-1-and-2-are-low)).
- **Local inertial equations** (without the advection term): the levels differ by 4 cm at most. The front of the water from the inflow point
  arrives about 1 minute earlier; the highest speed rises from 1.04 to 1.23 m/s at point 6 on the slope and hardly changes at point 2.

## Limits

- **A 2 m grid represents neither kerbs nor gutters.** The height of kerbs and the crossfall of streets, which steer the flow, disappear from
  the mean elevation of 2 m. The paths and speeds of flow a few centimetres deep are uncertain to this extent.
- **Buildings, infiltration and sewers are not included.** The report prescribes this. [Test 8B](../../test8b/en/README.md) deals with
  buildings, [Groundwater](../../../../docs/en/users_guide/gwflow.md) with infiltration, and the example
  [sewer_hybrid](../../../sewer_hybrid/en/README.md) with sewers.
- **The rain is hypothetical**: 400 mm/h for 3 minutes, uniform over the town. The result is not compared with observations.
- **The range of the models was read from figures.** It has an error of about one pixel and holds the results of the versions of 2013. The
  maps of the peak depth are not compared.

## Related pages

- [Test 8B](../../test8b/en/README.md): water spilling from a sewer main in the same town, and the influence of the buildings.
- [Example toce_urban](../../../toce_urban/en/README.md): a flood entering a model town of rows of buildings, compared with a laboratory
  experiment.
- The data of terrain, roughness and point inflow are open data of Sharifian et al. (2022)
  ([sources and terms of use of the data](../../en/README.md#sources-and-terms-of-use-of-the-data)).

## References

- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of this test, and the results of the participating models)
- Sharifian, M. K., Kesserwani, G., Chowdhury, A. A., Neal, J. and Bates, P. (2022): *LISFLOOD-FP 8.1: New GPU accelerated solvers for faster fluvial/pluvial flood simulations - simulation results*. Zenodo. [doi:10.5281/zenodo.6907286](https://doi.org/10.5281/zenodo.6907286). (Data of terrain, roughness and point inflow)
