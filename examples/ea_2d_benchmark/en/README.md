# ea_2d_benchmark — the 2D flood model benchmark of the UK Environment Agency (ten tests compared with the range of the participating models)

> English mirror of examples/ea_2d_benchmark/README.md. The Japanese file is the master copy.

[日本語](../README.md)

To check whether two-dimensional software for flood computations is fit for its purposes, the UK Environment Agency set up ten tests, from
water that has passed an embankment to the failure of a dam and a cloudburst over a town (they are numbered 1 to 8; tests 6 and 8 have two
parts, A and B). The report of 2013 (Néelz and Pender 2013) contains the results of 19 software packages, and the tests have since been used
to check newer models (HEC-RAS: nine of them, Brunner 2018; SRH-2D: seven, Kramer 2021). This example computes **all ten tests** with
ENCflow and compares the results with **the range of the results of the participating models**, read from the figures of the report.

This page gives the contents and the main results of every test. The page of each test explains the setup, figures, sensitivity and limits
in detail. Each of them can be read as an example of its own and run in its own directory.

**Summary of the results**

- **In many tests the levels agree with the participating models.** In Tests 1, 4, 5 and 8A every point is inside the range for at least 99
  % of the time. In Test 2 the water reaches the same depressions, and nine of the eleven points are inside for at least 99 % of the time.
  In Test 7 the highest level of the flood is inside the range at 12 of 13 places.
- **The speeds agree less well than the levels.** The same is true among the participating models: at some points their highest speeds
  differ by more than a factor of 2.
- **There are four main places outside the range.** Slightly more water passes a hump by its momentum (Test 3), the discharge through a
  narrow gate is 1.15 times the measured one (Test 6), the level is too low where water collects that has barely overtopped an embankment
  (point 9 of Test 7), and the level on streets carrying water from a sewer is 1 to 1.5 cm lower (Test 8B). The pages of these tests look
  into the reasons.
- **All settings but one are defaults.** Nothing was adjusted to the results. The exception is Test 7, in which the advection term is left
  out in the cells of the river; with the default, the level of the river is about 1 m too high.
- **The runs take longer than those of most participating models** ([Running](#running)).

![Share of the time inside the range of the participating models; one dot is the level or the speed at one output point](figs/summary.svg)

| Test | Phenomenon | Time of the levels inside the range | Time of the speeds inside the range |
|---|---|---|---|
| [1](../test1/en/README.md) | Flooding and draining of a depression behind a sill | 100 % (2 points) | — |
| [2](../test2/en/README.md) | Water filling sixteen depressions one after the other | 81–100 % (11 points) | — |
| [3](../test3/en/README.md) | Water passing a hump by its momentum | 9, 54 % (2 points) | 87 % (1 point) |
| [4](../test4/en/README.md) | Water spreading over a flat floodplain | 100 % (4 points) | 94–98 % (4 points) |
| [5](../test5/en/README.md) | A flood running down a valley after a dam failure | 100 % (4 points) | 42–98 % (4 points) |
| [6A](../test6/en/README.md) | Dam-break flow hitting a building (laboratory experiment) | 17–100 % (4 points) | 91, 98 % (2 points) |
| [6B](../test6/en/README.md) | The same flow at full size | 60–100 % (4 points) | 98, 99 % (2 points) |
| [7](../test7/en/README.md) | A flood spilling from a river onto its floodplains and returning | 0–100 % (13 points) | 34–87 % (5 points) |
| [8A](../test8a/en/README.md) | A cloudburst over a town | 99–100 % (4 points) | 93, 100 % (2 points) |
| [8B](../test8b/en/README.md) | Water spilling from a surcharged sewer | 31–100 % (3 points) | 78 % (1 point) |

**Contents**

- [The tests and their results](#the-tests-and-their-results)
- [What the results are compared with](#what-the-results-are-compared-with)
- [Running](#running)
- [Limits](#limits)
- [Sources and terms of use of the data](#sources-and-terms-of-use-of-the-data)
- [Related pages](#related-pages)

## The tests and their results

In the figures grey is the range of the participating models and blue is ENCflow.

### Test 1: flooding and draining of a depression behind a sill

The level at the edge of a slope is raised and lowered (9.7 → 10.35 → 9.7 m), and the question is whether the water that has passed the sill
(10.25 m) stays in the depression behind it. The situation is that of water left behind an embankment after the river has fallen.

![Test 1: section and levels](../test1/en/figs/overview.svg)

- The levels at both points are inside the range of the participating models all the time.
- After 20 hours the level behind the sill is 10.256 m, only 1 mm from an independent one-dimensional solution (10.255 m).

More: [test1](../test1/en/README.md).

### Test 2: water filling sixteen depressions one after the other

At the corner of a gentle slope of 2 × 2 km with 4 × 4 depressions about 0.5 m deep, 97,200 m³ of water enter. The question is how far the
water gets and where it stays.

![Test 2: final depth and levels](../test2/en/figs/overview.webp)

- Water reaches 11 of the 16 depressions, the same ones as in the participating models. The final level of each is set by its lowest sill.
- At nine of the eleven points the level is inside the range for at least 99 % of the time. At the other two it is up to 3 mm and 13 mm
  below the range while the depressions fill.

More: [test2](../test2/en/README.md).

### Test 3: water passing a hump by its momentum

A body of 1,310 m³ of water runs down a slope of 1/200 and passes a hump 25 cm high behind a depression by its momentum. The test shows
whether a model carries the momentum of the flow correctly.

![Test 3: section and levels](../test3/en/figs/overview.svg)

- 173 m³ pass the hump, more than in the participating models (92 to 158 m³), and the level behind it is up to 4 cm above the range.
- An independent one-dimensional solution also ends above the range, at 167 m³, when its grid is refined. The range of the participating
  models, which use a 5 m grid, seems to be shifted to the low side. To be inside the range is not the same as to be right.
- With a finer grid ENCflow gives 190 m³, 14 % more than the fine one-dimensional solution. The reason has not been found.
- The amount is very sensitive to the roughness: 263 m³ pass the hump with Manning's n 10 % smaller, 105 m³ with n 10 % larger.

More: [test3](../test3/en/README.md).

### Test 4: water spreading over a flat floodplain

Through a breach in an embankment, up to 20 m³/s of water flow onto a flat floodplain for 5 hours. The test looks at the speed and the shape
of the advancing front.

![Test 4: depth after 3 hours, depths and speeds](../test4/en/figs/overview.webp)

- The water spreads equally fast in all directions. After 1 hour the front is 389 to 390 m from the inflow, within 1 m of an independent
  one-dimensional solution for spreading in half circles (390 m).
- Depths are inside the range of the participating models all the time at all four points, and behind the front within 1.3 mm of the
  one-dimensional solution. Speeds are inside the range for 94 to 98 % of the time.

More: [test4](../test4/en/README.md).

### Test 5: a flood running down a valley after a dam failure

From the supposed failure of a small dam, 9.45 million m³ of water run down a valley about 17 km long. The test looks at arrival times, peak
levels and speeds.

![Test 5: greatest depth, levels and speeds](../test5/en/figs/overview.webp)

- Arrival times and peak levels agree with the participating models. The front reaches the point 14.7 km downstream after 3.3 hours
  (participating models: 2.7 to 3.5 hours).
- At three of the four points the speed is inside the range for at least 91 % of the time. At the fourth, point 3, it is inside for 42 % and
  up to 0.08 m/s above the range. The highest speeds of the participating models are also scattered at this point, from 1.0 to 2.5 m/s.

More: [test5](../test5/en/README.md).

### Tests 6A and 6B: dam-break flow hitting a building

A narrow gate in a dam across a channel opens at once, and the water hits a building set at an angle. Test 6A has the size of a laboratory
experiment and is the only test in which the results can be compared with measurements. Test 6B is 20 times as large.

![Test 6: depth and comparison with the measurements](../test6/en/figs/overview.webp)

- Around the building, depth and speed agree with the measurements about as well as the participating models do. The RMS differences are 14
  to 18 mm for the depth and 0.12 to 0.22 m/s for the speed.
- The reservoir empties faster than measured: the discharge through the gate is 1.15 times the measured one. The abrupt contraction at the
  corners of the gate is represented too weakly, and a finer grid does not cure it. The non-default setting `f_opening_dynamic = 4`
  gives 1.08 times.

More: [test6](../test6/en/README.md).

### Test 7: a flood spilling from a river onto its floodplains and returning

A flood runs down about 19 km of the River Severn in England, spreads over embankments and banks onto three floodplains and returns to the
river when its level falls.

![Test 7: greatest depth, levels in the river and on the floodplains](../test7/en/figs/overview.webp)

- At 12 of the 13 places compared (4 river sections and 9 floodplain points) the highest level is inside the range.
- The remaining one, point 9, lies where water enters only because the river exceeds the lowest part of an embankment by 8 cm. Its highest
  level is 0.17 m below the range; the values of the participating models are spread over 1.4 m.
- The river is represented by 20 m cells, and with the default settings its level is about 1 m too high. When the advection term is left out
  in the cells of the river, the levels of the flood agree; at low flow the level is still about 0.1 m above the range.

More: [test7](../test7/en/README.md).

### Test 8A: a cloudburst over a town

Rain of 400 mm/h falls for 3 minutes on 0.4 × 0.96 km of Glasgow, and then up to 5 m³/s of water well up at one point beside a street.

![Test 8A: greatest depth, levels and speeds](../test8a/en/figs/overview.webp)

- At all four points the level is inside the range for at least 99 % of the time.
- The water follows the streets to the low places; only 14 % of the area is ever deeper than 0.1 m.
- The speeds at the two points are inside the range for 93 and 100 % of the time. The highest speeds of the participating models themselves
  differ by a factor of 4 at point 6.

More: [test8a](../test8a/en/README.md).

### Test 8B: water spilling from a surcharged sewer

More water enters a sewer main under the same town than it can carry, and it spills through a manhole onto the streets. This time the
buildings are taken into account.

![Test 8B: greatest depth, discharge, levels and speed](../test8b/en/figs/overview.webp)

- The spill is 2.15 m³/s at most and 5,573 m³ in all, within the values of the participating models (2.00 to 2.23 m³/s, 4,954 to 5,840 m³).
- On the lowest street, where the water finally collects, the level is inside the range all the time. If the buildings are ignored, this
  level is 6 cm lower.
- On the streets on the way the level is up to 1.5 cm below the range, which is only 2 to 3 cm wide. This is an error of the 2 m grid; with a
  1 m grid the deviation shrinks to 3 mm.

More: [test8b](../test8b/en/README.md).

## What the results are compared with

Most of the tests have no known solution. The report judges by the agreement among the models, and it suggests that in future the envelope
of the results of the participating models could be published so that developers can compare their own results with it (section 5.3). This
example makes that comparison. To be inside the range means "the same answer as other models that solve the shallow-water equations", not
"right". Therefore independent one-dimensional solutions are added in the three tests that allow one (1, 3 and 4) and the measurements of
the laboratory experiment in Test 6A, and the reasons for deviations from the range are examined.

**The range of the participating models** (dark grey in the figures) is the lower and the upper limit of the results of the participating
models that solve the full shallow-water equations.

| Test | Models |
|---|---|
| 1–5 | 13: ANUGA, Ceasg, Flowroute-i, InfoWorks ICM, ISIS 2D, ISIS 2D GPU, JFLOW+, MIKE FLOOD, SOBEK, TUFLOW, TUFLOW GPU, TUFLOW FV, XPSTORM |
| 6A, 6B | 12: the above without Flowroute-i |
| 8A | 12: the above without ANUGA |
| 7, 8B | 6: InfoWorks ICM, ISIS 2D, MIKE FLOOD, SOBEK, TUFLOW, XPSTORM (models that can link a river or a pipe) |

- Ceasg solves the same conservation laws with a different method; the report also shows it together with the others. Participating models
  that leave out the advection or inertia terms (LISFLOOD-FP, RFSM, ISIS Fast, UIM) are not included.
- Four runs for which the report states a reason for being different are left out of the range and shown in light grey: Flowroute-i and ISIS
  2D in Test 3, and ANUGA and ISIS 2D GPU (speeds only) in Test 5. The pages of these tests give the reasons.
- **Reading of the range**: the figures of the report were separated into pixels by the colours of the lines, and the lower and the upper
  limit of the line centres were read at every second pixel of the time axis. The resolution (one pixel) is 0.2 to 8 mm for levels and
  0.0004 to 0.007 m/s for speeds. Times hidden by a legend are left blank.

**Judgement**: for each output point, the share of the time is counted in which the computed value is inside the range. The range is widened
by the resolution of the reading (one pixel vertically and horizontally); times hidden by a legend and times at which the water has not yet
arrived are not counted. The "deviation" is the largest distance from the limit of the range while outside.

## Running

For a single test, run `make`, `make run` and `make figs` in its directory (see its page). To run them together:

```bash
cd examples/ea_2d_benchmark
make              # link to the program, inputs and settings of Tests 1 to 7
make run          # Tests 1 to 6 (about 1 hour 40 minutes)
make run7         # Test 7 (about 4 hours)
make run8         # Tests 8A and 8B (about 2 hours; the first time, about 23 MB of data are downloaded)
make figs         # figures of the tests that have been computed (Japanese and English), and the figure of this page
make tables       # tables of the tests that have been computed, and the numbers of the table of this page
make sens sens8   # sensitivity cases (optional; about 4.5 hours)
```

The figures that also use the results of the sensitivity cases, and the figure of this page, are redrawn only when all the runs they need have
finished; otherwise the figures supplied with the example stay as they are.

The runs take the following times. The values of this example were measured on a virtual machine with 4 cores (Xeon, 2.1 GHz) with two runs
of 2 threads side by side; those of the participating models are the shortest and the longest among the models of the range (tables of the
report; the machines differ, and many used a GPU).

| Test | 1 | 2 | 3 | 4 | 5 | 6A | 6B | 7 | 8A | 8B |
|---|---|---|---|---|---|---|---|---|---|---|
| This example | 31 s | 4 min | 2 s | 40 min | 7 min | 8 min | 38 min | 4 h | 82 min | 47 min |
| Participating models | 1–205 s | 6 s–19 min | 1–20 s | 18 s–61 min | 9 s–69 min | 3 s–12 min | 5 s–23 min | 3 min–3.2 h | 1–25 min | 0.6–19 min |

ENCflow takes longer than most participating models, and in Tests 6B, 7, 8A and 8B longer than all of them. It is an explicit scheme with a
time step that stays the same throughout a run, so the small step needed at the moment of the fastest flow is used until the end (0.8 s in
Test 7 against 1 to 15 s in the participating models, 0.25 s in Test 8A against 0.3 to 2 s in most of them). The number of threads is set by
the environment variable `OMP_NUM_THREADS`.

## Limits

These are the limits common to several tests; the page of each test gives its own.

- **The loss at an abrupt contraction, such as a narrow gate or opening, is too small** (Test 6). Where a gate or an opening controls the
  discharge, too much water flows out, and the level upstream falls too fast. `f_opening_dynamic = 4` ([passage-width
  adjustment](../../../docs/en/users_guide/passage_width.md#corner-rule) §5.4) reduces the excess but does not remove it.
- **A river only a few cells wide is represented coarsely** (Test 7). To match the level of the river, the advection term was left out in
  its cells.
- **On a 2 m grid of a town, the levels on the streets carry an error of 1 to 2 cm** (Test 8B). With the default 8 neighbours, water also
  passes between cells that touch only at a corner; on bumpy ground it passes more easily, and the levels on the way tend to be low.
- **A single pipe flowing full cannot be computed** (Test 8B). The flow into the pipe downstream is given as a function of the level.
- **The range is a guide.** It was read from figures, and only the time series at the output points shown there are compared, not the maps
  of the greatest depth or speed. The results of the participating models are those of the versions of 2013, without later improvements.
- **No observed flood is reproduced.** Only Test 6A, a laboratory experiment, can be compared with measurements.

## Sources and terms of use of the data

The figures and numbers of this example are made from the following data.

- **Specification and results of the tests**: the report of Néelz, S. and Pender, G. (2013). [Page of the report and the
  data](https://www.gov.uk/flood-and-coastal-erosion-risk-management-research-reports/2d-benchmarking-evaluating-the-latest-generation-of-the-hydraulic-models-for-fcrm).
- **Official data** (Tests 1 to 7): Benchmarking Model Data on the page above. Contains public sector information licensed under the [Open
  Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). © Environment Agency. `data_ea2013/`
  holds these data converted by `extract_inputs.py` to values on the grids of the runs and to tables. To make them again, download
  `Benchmarking_Model_Data.zip` and run `python3 extract_inputs.py Benchmarking_Model_Data.zip data_ea2013` (needs `xlrd`).
- **Range of the participating models and measurements of Test 6A**: numbers read from the figures of the report. No figure or text of the
  report is reproduced in this example. The original laboratory experiment is that of Soares-Frazão and Zech (2002).
- **Terrain, roughness and point inflow of Test 8**: open data of Sharifian et al. (2022)
  ([doi:10.5281/zenodo.6907286](https://doi.org/10.5281/zenodo.6907286), CC BY 4.0). They are not included here; `fetch_test8.py` downloads
  them when the example is run.
- **Buildings and pipe inflow of Test 8B**: a copy of the official data
  ([doi:10.5281/zenodo.15256842](https://doi.org/10.5281/zenodo.15256842)). This record states no terms of use. These data are not included
  either but downloaded when the example is run.

`data_ea2013/` contains the following files.

| File | Contents | Source |
|---|---|---|
| `profiles.csv` | sections of Tests 1 and 3, cross-section of the channel and cells of the building of Test 6 | terrain of the official data |
| `test2_z20.csv.gz`, `test2_z10.csv.gz`, `test5_z.csv.gz` | ground elevations on the grids of Test 2 (20 m, 10 m) and Test 5 (50 m) | the same (values at the cell centres) |
| `test7_cells.csv.gz`, `test7_sections.csv.gz` | cells of the 20 m grid of Test 7 (river or floodplain, ground elevation, share of the river, bank crest), and cross-sections of the river | the same (page of [Test 7](../test7/en/README.md)) |
| `series.csv`, `points.csv` | time series at the boundaries, rating curve at the downstream end, coordinates of the output points | tables of the official data |
| `bands.csv.gz` | range of the results of the participating models (74 series) | read from the figures of the report |
| `test6a_measured.csv` | measurements of Test 6A (260 points) | the same |

## Related pages

- [Example benchmark](../../benchmark/en/README.md): reference problems of rainfall runoff with a theoretical solution.
- [Example toce_urban](../../toce_urban/en/README.md): a flood entering a model town of rows of buildings, compared with measurements.
- [List of the verification cases](../../../test/README.en.md): dam breaks, bores, weir flow and others against exact solutions and theory.
- [The shallow water equations and the dynamic, diffusion and kinematic waves](../../../docs/en/users_guide/shallow_water.md) and
  [Advection schemes](../../../docs/en/users_guide/advection.md): the choice of the governing equations and numerical schemes.

## References

- Brunner, G. W. (2018): *Benchmarking of the HEC-RAS Two-Dimensional Hydraulic Modeling Capabilities*. US Army Corps of Engineers, Hydrologic Engineering Center, RD-51. [PDF](https://www.hec.usace.army.mil/software/hec-ras/documentation/RD-51_Benchmarking_2D.pdf) (nine tests, all but 8B, with HEC-RAS)
- Kramer, C. (2021): *Benchmarking of SRH-2D*. Federal Highway Administration, FHWA-RC-21-0006. [ROSA P](https://rosap.ntl.bts.gov/view/dot/59940) (seven tests, all but 7, 8A and 8B, with SRH-2D)
- Néelz, S. and Pender, G. (2013): *Benchmarking the latest generation of 2D hydraulic modelling packages*. Environment Agency, Report SC120002. ISBN 978-1-84911-306-9. (Specification of the tests, and results of the participating models)
- Sharifian, M. K., Kesserwani, G., Chowdhury, A. A., Neal, J. and Bates, P. (2022): *LISFLOOD-FP 8.1: New GPU accelerated solvers for faster fluvial/pluvial flood simulations - simulation results*. Zenodo. [doi:10.5281/zenodo.6907286](https://doi.org/10.5281/zenodo.6907286). (Data of terrain, roughness and point inflow of Test 8)
- Soares-Frazão, S. and Zech, Y. (2002): *Dambreak flow experiment: the isolated building test case*. Technical Report, WP3 Flood Propagation, IMPACT (Investigation of Extreme Flood Processes and Uncertainty), EC Research Project EVG1-CT2001-0037. (Laboratory experiment of Test 6A)
