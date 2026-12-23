# ea_2d_benchmark — The benchmark of two-dimensional flood models of the UK Environment Agency (Néelz & Pender 2013), compared with the range of the results of the models that took part

English mirror of [examples/ea_2d_benchmark/README.md](../README.md)

The Environment Agency of the United Kingdom set up eight types of tests to check whether two-dimensional software for flood
computations is fit for its purposes. The report of 2013 (Néelz and Pender 2013) shows the results of 19 software packages, and
the tests have been used since then to check other models (HEC-RAS ran the nine cases other than 8B, Brunner 2018; SRH-2D ran
the seven cases other than 7, 8A and 8B, Kramer 2021). This example runs **all of the tests** (the ten cases 1 to 5, 6A, 6B, 7,
8A and 8B) with ENCflow and compares the time series of water level and speed with **the range of the results of the models that
took part**, read from the figures of the report.

Most of the tests have no exact solution. The report judges by whether the models agree with each other, and suggests that in
future an envelope of the results of all packages could be published, against which developers present their own results
(section 5.3). This example compares in that form. To be inside the range means "the same answer as other models that solve the
shallow-water equations", not "correct". For this reason, the three tests that can be solved independently (1, 3 and 4) are also
compared with separate one-dimensional solutions and Test 6A with the measurements of a laboratory experiment, and the places
outside the range are examined for their cause.

**Summary of the results** (the grid spacings are those of the report; apart from one setting in Test 7, ENCflow runs with its
default settings, and nothing was tuned to the results):

(The computation is still running; the results follow with the next update.)<!-- @SUMMARY@ -->

**Contents**

- [Tests and data](#tests-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Sources of the data and conditions of use](#sources-of-the-data-and-conditions-of-use)

![Terrain and computed water depth of the eight tests](figs/tests.webp)

## Tests and data

| Test | Content | Grid | Roughness n | Duration | What it checks |
|---|---|---|---|---|---|
| 1 | Filling and draining of a depression. The water level at the end of a 700 m long slope goes 9.7 → 10.35 → 9.7 m and leaves water behind a sill 10.25 m high | 10 m | 0.03 | 20 h | Connection and separation of water bodies, wetting and drying |
| 2 | Filling of floodplain depressions. 97,200 m³ (up to 20 m³/s) enter at the corner of a 2 km square with 4 × 4 depressions about 0.5 m deep | 20 m | 0.03 | 48 h | Extent reached by the water and the final levels |
| 3 | Flow over an obstruction. 1,310 m³ of water run down a 1/200 slope into a depression and over the rise behind it | 5 m | 0.01 | 15 min | Conservation of momentum |
| 4 | Flat floodplain. 285,000 m³ (up to 20 m³/s) enter at the middle of the edge of a flat 1 × 2 km area | 5 m | 0.05 | 5 h | Speed of the advancing front, depth and speed |
| 5 | Valley flooding. 9.45 million m³ (up to 3,000 m³/s), a hypothetical dam failure, run down a valley about 17 km long | 50 m | 0.04 | 30 h | Arrival time, peak level, speed |
| 6A | Dam break at laboratory scale. In a flume 3.6 m wide, water 0.4 m deep leaves through a gate 1 m wide and hits a building placed at an angle | 0.1 m | 0.01 | 2 min | Hydraulic jump and wake of the building; measurements of a laboratory experiment exist |
| 6B | Dam break at field scale. 6A enlarged 20 times | 2 m | 0.05 | 30 min | As above |
| 7 | River and floodplain. In about 19 km of the River Severn with three floodplains, a flood of 200 → 1,000 → 200 m³/s overtops embankments and banks | 20 m | 0.028 (river), 0.04 | 72 h | Exchange between river and floodplain by overtopping and through structures |
| 8A | Urban area (Glasgow). On 0.4 × 0.96 km of a town, rain of 400 mm/h for 3 minutes, followed by up to 5 m³/s at one point | 2 m | 0.02 (roads), 0.05 | 5 h | How shallow flow gathers |
| 8B | In the same town, water surcharges from a full trunk sewer through a manhole | 2 m | As above | 5 h | Link between pipe and surface |

**The range used for the comparison** (dark grey in the figures) is the lowest and the highest result of the participating models
that solve the shallow-water equations without dropping terms: 13 models in Tests 1 to 5 (ANUGA, Ceasg, Flowroute-i, InfoWorks
ICM, ISIS 2D, ISIS 2D GPU, JFLOW+, MIKE FLOOD, SOBEK, TUFLOW, TUFLOW GPU, TUFLOW FV and XPSTORM), 12 in Tests 6 and 8A, and 6 in
Tests 7 and 8B (few models handle the link to pipes or rivers). Ceasg solves the same conservation laws in another way, and the
report shows it together with the others. The participating models that drop the advection term or the inertia terms
(LISFLOOD-FP, RFSM, ISIS Fast, UIM) are not included. The following runs are left out, because the report gives a reason why they
differ from the others; they are shown in light grey.

- Test 3: Flowroute-i (the roughness was changed to 0.03 for stability) and ISIS 2D (a boundary condition that gives the inflow an
  initial speed).
- Test 5: ANUGA (the front arrives about 1.5 hours late) and the speeds of ISIS 2D GPU (abnormally fast in shallow water at the
  edge).

The data of this example are in `data_ea2013/` (sources and conditions of use at the end).

| File | Content | Origin |
|---|---|---|
| `profiles.csv` | Longitudinal profiles of Tests 1 and 3, cross-profile of the flume and cells of the building of Test 6 | Terrain of the official data |
| `test2_z20.csv.gz`, `test2_z10.csv.gz`, `test5_z.csv.gz` | Ground levels of the grids of Test 2 (20 m, 10 m) and Test 5 (50 m) | As above (values at the centres of the cells) |
| `test7_cells.csv.gz`, `test7_sections.csv.gz` | Cells of the 20 m grid of Test 7 (river or floodplain, ground level, share of the river, crest of the bank) and the cross-sections of the river | As above ("How the input is made") |
| `series.csv`, `points.csv` | Time series of the boundaries and rating curve of the downstream end; coordinates of the output points | Tables of the official data |
| `bands.csv.gz` | Range of the results of the participating models (74 series) | Values read from the figures of the report |
| `test6a_measured.csv` | Measurements of Test 6A (260 points) | As above |

The terrain and the other data of Test 8 are not bundled. `fetch_test8.py` fetches them from two public records.

**How the range was read**: the figures in the PDF of the report were separated into pixels by the colour of the lines, and for
every two pixels along the horizontal axis the lowest and the highest line centre were read. The resolution of the reading (one
pixel) is 0.2 to 8 mm for water levels and 0.0004 to 0.007 m/s for speeds (`px` in `bands.csv.gz`). Times hidden by a legend are
left empty.

## How the input is made

`make_init.py` makes the input of each case (`input_<case>/`) and its settings (`param_<case>.txt`) from `data_ea2013/`. Tests 1 to
6 follow the specification of the report; only the following points are adapted to ENCflow.

- **Output points**: a probe of ENCflow records the value of a cell, so probes are placed in the four cells around the point and
  averaged with the weights of bilinear interpolation. In the floodplains of Test 7 the value of the cell that contains the point is
  used. At the cross-sections of its river, the level is that of the lowest cell on the line of the section, and the speed is the
  discharge through a line across the river (`flxy`) divided by the area of the official cross-section below the computed level (the
  same definition as the section-mean speed of a one-dimensional river model).
- **Boundary water level of Test 1**: one column is added outside the western end, and the water level is prescribed in its cells.
- **Walls, gate and building of Test 6**: holes in the computed area. In the official terrain the building stands at an angle to
  the grid and becomes a staircase of cells of 2 m (0.1 m in 6A). The initial water surface is horizontal (the bed is higher beside
  the side walls than in the middle of the flume, so that a uniform depth would start waves).

### The river of Test 7

The report asks for a river of one-dimensional cross-sections and floodplains on a two-dimensional grid of 20 m, linked by the crest
of the banks and by structures. ENCflow uses a two-dimensional grid only, so the river also becomes cells of the 20 m grid.

- **Bed of the river**: the 42 cross-sections are interpolated along a smooth centre line through their positions, and the mean over
  each 20 m cell is taken. Cells with a share of the river of 5 % or more (5,240) are river, the others (16,519) floodplain.
- **Width of the river**: cells at the bank are given the width that the river occupies in the cell (`fn_width` of
  `&list_channel`).
- **Banks**: the level of the bank lines of the official data becomes the crest of the river cells (`fn_bank`). Flow over the crest
  is computed with a weir formula.
- **Embankments and roads**: in the floodplain, the ground level of the cells crossed by a line is raised to its crest (11.4 m in the
  opening 40 m wide under the A4104 road).
- **Structures**: the culvert of Pool Brook (circular, 5 m in diameter; represented by a rectangle of the same area, 3.927 m wide
  and 5 m high) and the opening 10 m wide in the embankment at the southern end of floodplain 1 (in reality it has a sluice, which
  the report assumes to stay open) are culverts (`&list_struct_culvert`).
- **Downstream end**: the discharge of the prescribed rating curve is taken out of the five low cells at the downstream end
  (`div_rule` of a diversion, `&list_struct_diversion`).
- **The advection term is dropped in the river**: only here a setting differs from the default (`f_channel_advection = 0`). The
  reason is given in "Sensitivity".

### The pipe of Test 8B

The report asks for a discharge into the upstream end of a pipe 1.4 m in diameter and 1,340 m long, which surcharges to the surface
through a manhole 467 m downstream (the length is that of the table in the official data; the text of the report gives about
1,070 m). The [conduit layer](../../../docs/en/users_guide/gwflow.md#conduit-continuum-layer-f_gwconduit1-list_gwflow_conduit)
of ENCflow represents an areal network of sewers on the grid, and flow governed by a single trunk pipe is outside its scope (with
this pipe on a grid of 2 m, stability would also need a time step of about 3×10⁻⁵ s). It is therefore represented as follows.

- The manhole is one cell dug down to the bottom of the pipe, and the discharge given to the pipe enters this cell (its area is
  that of the cell, 4 m², instead of the 1 m² given by the report; with a depth of 2 m it holds only 8 m³).
- The discharge through the 873 m of pipe downstream (roughness 0.017) is taken out by a rating curve on the water level of the cell
  (`div_rule` of a diversion). The curve is the smaller of two discharges: critical flow at the entrance of the pipe, and the
  discharge of the full pipe as limited by its friction loss.
- The rest spills over the rim of the manhole onto the surface. The storage of the pipe upstream and the waves in the pipe are
  missing.

## Settings of the computation

| Item | Value | Reason |
|---|---|---|
| Governing equations and scheme | Defaults (shallow-water equations, 8 neighbours, second-order advection term) | |
| Time step | Constant in each case (4 s in Test 2, 0.5 s in Test 4, 0.8 s in Test 7, 0.25 s in Test 8) | Largest Courant number of 0.3 to 0.6 |
| Initial condition | Water level 9.7 m in Test 1 and 9.8 m in Test 7, horizontal water surface in Test 6, dry ground elsewhere | Given by the report |
| Interval of the records at the output points | 0.1 s (Test 6A) to 5 min (Tests 2 and 7) | Given by the report; in Test 7, 5 min instead of 1 min |

`param.txt` (Test 2) carries the comments on the settings. For the other cases, `make_init.py` replaces its values.

## How to run

```bash
cd examples/ea_2d_benchmark
make              # link to the executable, input and settings of Tests 1 to 7
make run          # Tests 1 to 6
make run7         # Test 7
make run8         # Tests 8A and 8B (fetches about 23 MB of data the first time)
make figs         # figures (Japanese and English) and the one-dimensional solutions (refs.py)
make tables       # tables
make sens         # cases of the sensitivity (optional)
```

The run times are as follows. Those of this example were measured on a virtual machine with 4 cores (Xeon, 2.1 GHz) that ran two
computations with 2 threads each side by side; those of the participating models are the shortest and the longest among the
models of the range (tables of the report; the computers differ, and many of the models ran on a GPU).

| Test | 1 | 2 | 3 | 4 | 5 | 6A | 6B | 7 | 8A | 8B |
|---|---|---|---|---|---|---|---|---|---|---|
| This example | 39 s | 6 min | 2 s | 54 min | 8 min | 9 min | 38 min | 3.8 h | (running) | (running) |
| Participating models | 1–205 s | 6 s–19 min | 1–20 s | 18 s–61 min | 9 s–69 min | 3 s–12 min | 5 s–23 min | 3 min–3.2 h | 1–25 min | 0.6–19 min |

ENCflow takes longer than most of the participating models. It is explicit and keeps the time step constant during the whole
run, so that the time step is shorter than theirs (0.8 s in Test 7 against 1 to 15 s; 0.25 s in Test 8A against 0.3 to 2 s in
most of them). In total, `make run` takes about 2 hours, `make run7` about 4 hours, `make run8` is still running and `make sens`
about 2.7 hours. The number of threads is set with `OMP_NUM_THREADS`.

## Results

![Share of the time inside the range of the participating models](figs/summary.svg)

**How the results are judged**: for each output point, the share of the time during which the computed value lies inside the
"range of the models that solve the shallow-water equations" is counted. The range is widened by the resolution of the reading
only (one pixel in each direction). Times hidden by a legend and times before the water arrives are not counted. The "deviation"
is the largest distance from the edge of the range while the value is outside it. The shares in the table run from the lowest to
the highest of the series (median in brackets).

| Test | Level series | Time inside | Largest deviation | Speed series | Time inside | Largest deviation |
|---|---|---|---|---|---|---|
| 1 | 2 | 100 % | 0 | — | | |
| 2 | 11 | 81 to 100 % (100 %) | −13 mm | — | | |
| 3 | 2 | 9 to 54 % | +43 mm | 1 | 87 % | +0.49 m/s |
| 4 | 4 | 100 % | 0 | 4 | 94 to 98 % (96 %) | −0.002 m/s |
| 5 | 4 | 100 % | 0 | 4 | 42 to 98 % (93 %) | +0.08 m/s |
| 6A | 4 | 17 to 100 % (97 %) | −13 mm | 2 | 91 to 98 % | −0.03 m/s |
| 6B | 4 | 60 to 100 % (98 %) | −72 mm | 2 | 98 to 99 % | −0.01 m/s |
| 7 | 13 | 0 to 100 % (78 %) | −0.36 m | 5 | 25 to 87 % (57 %) | −0.61 m/s |

### Tests 1 to 3: depressions and an obstruction

![Water levels and speeds of Tests 1 to 3. Grey: range of the participating models; blue: ENCflow; black dashes: separate one-dimensional solution](figs/test123.svg)

- **Test 1**: both points stay inside the range at all times. The water that passed the sill into the depression stays there after
  the level at the end returns to 9.7 m, with a final level of 10.256 m (the sill is at 10.25 m; the one-dimensional solution gives
  10.255 m).
- **Test 2**: water reaches 11 of the 16 depressions (1 to 8 and 10 to 12), the same ones as in the participating models that solve
  the shallow-water equations. At 9 of the 11 points the level is inside the range for 99 % of the time or more. At the other two,
  points 6 (86 %) and 11 (81 %), it lies up to 3 mm and 13 mm below the lower edge while the depression is filling. The water
  arrives late compared with most of the participating models: at point 5 the depth exceeds 2 cm after 12.7 hours (4.6 to
  12.7 hours in the participating models).
- **Test 3**: the levels lie above the range. At point 2, beyond the obstruction, the final level is 9.832 m, 5 mm above the upper
  edge of the range (9.827 m): slightly more water passes the obstruction than in the participating models. The separate
  one-dimensional solution on a grid of 0.5 m, however, deviates in the same direction. The share of the time inside the range is
  54, 9 and 87 % in ENCflow and 70, 53 and 75 % in the one-dimensional solution (level at point 1, level at point 2, speed at
  point 1), and the one-dimensional solution ends at 9.828 m at point 2. The solution on a fine grid thus lies at the upper edge of
  the range of the participating models, which used a grid of 5 m. With first-order upwinding of the advection term the shares rise
  to 95, 100 and 90 %, but the final level at point 2 falls to 9.811 m, away from the solution on the fine grid ("Sensitivity"). In
  this test, being inside the range and being accurate are two different things. The largest deviation of the speed (+0.49 m/s)
  occurs during the few seconds after the front arrives at point 1; the one-dimensional solution also deviates there, by +0.37 m/s.

### Tests 4 and 5: flat floodplain and valley

![Depths, levels and speeds of Tests 4 and 5](figs/test45.svg)

- **Test 4**: the depths at all four points stay inside the range at all times. The speeds are inside for 94 to 98 % of the time
  and leave the range only around the arrival of the front (by 2 mm/s or less). The water spreads as a half circle around the
  inflow. After three hours the distance to the line of 0.15 m depth is 513 m along the grid and also at 22.5° and 45° to it,
  less than 0.3 % from the one-dimensional radial solution (515 m).
- **Test 5**: the levels at all four points stay inside the range at all times, including the arrival and the peak. The shares of
  the speeds are 96, 42, 91 and 98 % at points 1, 3, 4 and 7. At point 3 the flow is up to 0.08 m/s faster than the upper edge of
  the range between 1.0 and 2.0 hours, after the peak (2.10 m/s at 0.93 hours). The report also finds larger differences between
  the participating models in the speeds than in the levels, and rates the speeds as reliable to an order of magnitude only.

### Test 6: dam break

![Depths and speeds of Tests 6A and 6B. Black dots: measurements of the laboratory experiment of 6A](figs/test6.svg)

- **Around the building in 6A** (G2, G4, G5), the depths are inside the range for 94 to 100 % and the speeds for 91 to 98 % of the
  time. The difference from the measurements (RMS between 2 and 30 s) is 14, 18 and 18 mm in depth, where the depth is 30 to
  130 mm, and 0.22 m/s (G2) and 0.12 m/s (G4) in speed.
- **The reservoir of 6A empties faster than measured** (G6). It is inside the range for 17 % of the time, and after 17 s it is up to
  13 mm below the lower edge. The discharge coefficient C of the gate, obtained from the fall of the reservoir level
  ($`Q = 1.705\,C\,b\,H^{1.5}`$ with the width b of the gate and the depth H of the reservoir), is 0.92, against 0.80 in the
  measurements and slightly above the range of the participating models (0.79 to 0.90). The loss where the flow contracts abruptly
  at the corners, from the reservoir 3.6 m wide to the gate 1 m wide, is too small ("What this model cannot represent").
- **6B shows the same tendency.** Around the building the depths are inside the range for 96 to 100 % and the speeds for 98 to 99 %
  of the time. The reservoir is inside for 60 %; it is up to 7 cm below the lower edge (just under 1 % of the initial depth of 8 m),
  and the discharge coefficient of the gate is 0.93 (participating models: 0.81 to 0.91).

### Test 7: river and floodplain

![Levels and speeds at four cross-sections of the river and in the floodplains of Test 7](figs/test7.svg)

The flood passes the embankments and banks, spreads over three floodplains and drains when the river falls. The run covers the
72 hours asked for by the report, and the comparison covers the time shown in the figures of the report (72 hours at points 6
and 8, the first 40 hours elsewhere). The peak level is inside the range at 12 of the 13 places compared, all except point 9.
The error in the total amount of water is less than 10⁻⁸ of the inflow (87.67 million m³).

- **Levels of the river** (sections M015, M025, M035, M045): during the flood they are inside the range or up to 6 cm above it
  (only at M045, the section furthest downstream, up to 10 cm after 12 to 14 hours). They leave the range when the discharge has
  fallen back almost to the initial 200 m³/s (from 31 to 34 hours on), by up to 11 to 14 cm above the upper edge at all four
  sections. At low levels the coarse representation of the bed by cells of 20 m is thought to matter ("Sensitivity"). The shares
  of the time inside the range are 78, 78, 78 and 72 %, from the upstream section to the downstream one.
- **Speeds of the river**: at section M025 the flow is up to 0.17 m/s faster than the upper edge during the flood (from 7 to
  23 hours; 57 % of the time inside). Because the level there is inside the range, more water flows through this section than in
  the participating models (929 m³/s after 9 hours; the ranges of their levels and speeds give an estimate of 756 to 890 m³/s),
  which means that less water leaves the river for the floodplains further upstream. At section M035 the speed is inside for 87 %
  of the time. The largest deviation in the table (−0.61 m/s) is that at the start: the run starts from still water, as the report
  asks, while the curves of the participating models start from flowing water.
- **Levels on the floodplains**: at the eight points other than point 9 the level is inside the range from the arrival of the
  water until it starts to fall (only at point 14 it is 8 cm too high for a moment right after the arrival). The deviations come
  after 26 hours, while the water drains: points 2 and 6 are up to 3 cm and 11 cm above the range, points 12, 14 and 17 up to 4 cm
  above it, and point 11 up to 13 cm below it. At point 11 the water runs out to the river through the culvert when the river
  falls, and the point becomes almost dry, while in the participating models water stays at 11.3 to 12.0 m (0.1 to 0.8 m deep).
  The shares are 100 % at points 1 and 8, 93 and 92 % at points 2 and 6, and 55 to 60 % at points 11, 12, 14 and 17. The levels
  left after 72 hours, 12.18 m at point 1, 12.52 m at points 7 and 8 and 11.57 m at points 12 to 17, are close to those the report
  expects from the lowest places of the banks and embankments (12.13, 12.5 and 11.5 m).
- **Point 9 lies below the range all the time after the water arrives** (by up to 0.36 m). Water enters there only while the river
  around section M035 stands above the low place of the embankment (12.49 m). The peak in ENCflow is 12.57 m, so that the water
  passes the crest with a depth of only 8 cm (8 to 13 cm in the participating models, according to the report). Little water
  passes, and the level at point 9 stops at 11.19 m. In four of the six participating models the area fills to the level of the
  river, in the other two (SOBEK and XPSTORM) it does not. A difference of a few centimetres in the overtopping depth changes the
  depth of the flood here by more than 1 m.
- **Speeds on the floodplains** are inside the range for 25, 69 and 44 % of the time at points 2, 6 and 17. They are up to 0.07 to
  0.08 m/s below the lower edge at points 2 and 6, and up to 0.14 m/s above the upper edge at point 17 when the water arrives
  (differences of a few mm/s after the water has drained also count as deviations). The report, too, considers predictions of
  speed unlikely to be accurate in river and floodplain models of this kind.

### Test 8: urban area

![Levels and speeds of Tests 8A and 8B, and the discharge that surcharges from the manhole](figs/test8.svg)

(The computation is still running; the results follow with the next update.)<!-- @T8@ -->

## Sensitivity

One thing at a time is changed from the default run, to see how the share of the time inside the range and the levels change
(`make sens`; in Test 4 the number of neighbours and the governing equation are changed on a grid of 10 m, which runs faster). The
differences in level are taken between the time series at the output points and the default run.

![Differences when the grid spacing (orange), the numerical scheme (green) and the governing equation (purple) are changed](figs/sens.svg)

| Test | What is changed | Time the levels are inside (default → changed) | Time the speeds are inside (default → changed) | RMS of the level difference | Largest level difference |
|---|---|---|---|---|---|
| 1 | grid 5 m | 100 → 100 % | — | 0.6 mm | −6.3 mm |
| 2 | grid 10 m (up to 12 h) | 93 → 90 % | — | 1.7 mm | +27 mm |
| 3 | grid 2.5 m | 31 → 24 % | 87 → 80 % | 4.0 mm | +25 mm |
| 3 | first-order upwinding of the advection term | 31 → 97 % | 87 → 90 % | 22 mm | −0.15 m |
| 3 | local inertial equation | 31 → 35 % | 87 → 78 % | 23 mm | +0.25 m |
| 4 | grid 10 m | 100 → 100 % | 96 → 97 % | 0.4 mm | +6.6 mm |
| 4 | grid 10 m, 4 neighbours | 100 → 100 % | 96 → 97 % | 1.2 mm | +11 mm |
| 4 | grid 10 m, local inertial equation | 100 → 100 % | 96 → 97 % | 1.7 mm | −6.6 mm |
| 5 | 4 neighbours | 100 → 74 % | 82 → 90 % | 77 mm | −1.33 m |
| 5 | local inertial equation | 100 → 100 % | 82 → 93 % | 96 mm | +1.71 m |
| 6A | grid 0.05 m (up to 30 s) | 81 → 80 % | 92 → 90 % | 13 mm | +94 mm |
| 6B | local inertial equation (up to 10 min) | 89 → 12 % | 99 → 6 % | 0.60 m | −2.65 m |

<!-- @TABLE5_7@ -->

- **Grid spacing**: with half the spacing in Tests 1, 2, 3 and 6A and twice the spacing in Test 4, the RMS of the level difference
  is 0.4 to 13 mm. The places outside the range remain: points 6 and 11 of Test 2 lie below it on a grid of 10 m as well, point 2 of
  Test 3 above it on a grid of 2.5 m, and the discharge coefficient of the gate in Test 6A stays at 0.92 on a grid of 0.05 m
  (measured: 0.80).
- **Number of neighbours** (Tests 4 and 5): on the flat floodplain of Test 4 the shape of the spreading water does not change with
  4 neighbours (the line of 0.15 m depth is at 513 m in every direction). In the valley of Test 5, 4 neighbours delay the front by 1
  to 8 minutes, and the final level at point 5, at the lower end of the valley, falls by 4 cm, so that the level there is inside the
  range for only 7 % of the time.
- **Governing equation** (Tests 3 to 6): the local inertial equation drops the advection term, so the results change where the speed
  changes abruptly. In Test 6B the discharge through the gate doubles (coefficient 1.94), the depth in the reservoir falls up to
  2.6 m below the lower edge of the range, and the depth around the building rises up to 1.6 m above the upper edge. In Test 3 the
  water piles up in front of the obstruction, 0.13 m higher for a while, and reaches the far side 42 seconds later (nearly the same
  amount passes). In Tests 4 and 5, where the flow changes slowly, the levels stay inside the range at all times (and the speeds in
  Test 5 are inside for longer than in the default run).
- **Order of the advection scheme** (Test 3): with first-order upwinding less water passes the obstruction. The time inside the
  range increases, but the final level at point 2 (9.811 m) moves away from the one-dimensional solution on the fine grid (9.828 m).
- The largest level difference often comes from a shift in the arrival of the front. In Test 5 it is 1.3 to 1.7 m around the
  arrival, but 0.13 m or less after 5 hours.

### The advection term in the river of Test 7

By default the advection term is also computed between the cells of a channel. In the river of Test 7 it acts as an additional
resistance and raises the water level too much, so that this example uses `f_channel_advection = 0`. The levels (m) in a trial
with only the cells of the river and a constant discharge, run until the level no longer changes (24 hours), are as follows.
"One-dimensional" is a computation of gradually varied flow from the cross-sections (`refs.py`). ENCflow computes the friction
from the depth of each cell, which corresponds to the conveyance as a sum over the depths.

| Discharge | Computation | M015 | M025 | M035 | M045 |
|---|---|---|---|---|---|
| 200 m³/s | One-dimensional (conveyance from the hydraulic radius of the section) | 10.04 | 9.42 | 8.71 | 7.76 |
| | One-dimensional (conveyance as a sum over the depths) | 9.79 | 9.21 | 8.54 | 7.61 |
| | The same, with the bed averaged over every 20 m | 10.03 | 9.43 | 8.74 | 7.81 |
| | Default of ENCflow | 10.91 | 10.18 | 9.35 | 8.39 |
| | `f_channel_advection = 0` | 10.14 | 9.52 | 8.84 | 7.95 |
| 600 m³/s | One-dimensional (conveyance from the hydraulic radius of the section) | 13.90 | 13.20 | 12.32 | 11.59 |
| | One-dimensional (conveyance as a sum over the depths) | 13.19 | 12.58 | 11.98 | 11.34 |
| | The same, with the bed averaged over every 20 m | 13.31 | 12.69 | 12.07 | 11.41 |
| | Default of ENCflow | 14.52 | 13.89 | 13.19 | 12.33 |
| | `f_channel_advection = 0` | 13.55 | 12.89 | 12.22 | 11.59 |

- **With the default, the level is 0.6 to 0.9 m higher than in the one-dimensional computation.** The cause is that the depth
  changes across the river. The slow water in the shallow cells near the banks slows down the flow in the middle more than it
  should. In a trial with a bed that is flat across the river, the difference made by the advection term falls from 0.4–0.8 m to
  about 0.1 m. The effect is large when the river is only a few cells wide
  ([advection schemes](../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules) §4.4.5).
- **Without the advection term, the level at a low discharge is still 0.1 to 0.2 m higher than in the one-dimensional computation
  with the hydraulic radius.** One reason is that averaging the bed over cells of 20 m makes the deep part shallower: in the
  one-dimensional computation, too, averaging the bed over every 20 m alone raises the level at 200 m³/s by 0.2 m.
- **At 600 m³/s the one-dimensional computations differ from each other by 0.3 to 0.7 m**, depending on whether the conveyance is
  taken from the hydraulic radius of the cross-section or as a sum over the depths. The computation without the advection term lies
  between the two.
- **The specification of the report also ignores the losses caused by the meanders of the river.** Without the advection term the
  losses in the bends are not computed either, which agrees with the conditions of the comparison.
- **For the participating models, too, a grid of 20 m is considered coarse for this river.** Only SOBEK solved the river on a
  two-dimensional grid, and it used 10 m because 20 m is too coarse. The other five solved it with one-dimensional cross-sections.
<!-- @RIVADV@ -->

## What this model cannot represent, and the limits of accuracy

- **The loss where the width narrows abruptly is too small** (Test 6). The loss at the corners of the gate is underestimated, and the
  discharge out of the reservoir is 1.15 times the measured one (discharge coefficient 0.92 against 0.80). In a trial with only the
  surroundings of the gate, the coefficient was 0.98 on a grid of 0.1 m and 0.95 on 0.05 m, larger than the value of 0.88 from a
  separately written finite-volume solution of the same equations; a finer grid alone does not cure it. Where a gate or an opening
  controls the discharge, the level upstream falls too early and the level downstream rises too early.
- **A river only a few cells wide is represented coarsely** (Test 7). To obtain the right level, the advection term was dropped in
  the cells of the river ("Sensitivity"). Without it, the higher water surface on the outside of a bend and the losses at confluences
  and sudden expansions are not computed either.
- **A single pipe flowing full is not computed** (Test 8B). The conduit layer represents the sewers of a town as an areal network. This
  example prescribes the discharge into the pipe downstream by a rating curve, so the storage of the pipe upstream and the waves in
  the pipe are missing.
- **The time step is constant within a case.** It is set by the Courant number at the moment of the fastest flow and stays small
  after the flow has slowed down, which makes the runs longer.
- **The range is a guide only.** It was read from figures and carries an error of one pixel. Only the time series at the output points
  shown in the figures were compared, not the maps of peak depth and speed. The results of the participating models are those of the
  versions of 2013 and do not include later improvements.
- **No observed flood is reproduced.** Only Test 6A, with its laboratory experiment, can be compared with measurements.

## Sources of the data and conditions of use

- **Specification and results of the tests**: Néelz, S. and Pender, G. (2013) *Benchmarking the latest generation of 2D hydraulic
  modelling packages*. Environment Agency, Report SC120002, ISBN 978-1-84911-306-9.
  [Page of the report and the data](https://www.gov.uk/flood-and-coastal-erosion-risk-management-research-reports/2d-benchmarking-evaluating-the-latest-generation-of-the-hydraulic-models-for-fcrm).
- **Official data** (Tests 1 to 7): Benchmarking Model Data on the page above. Contains public sector information licensed under the
  [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). © Environment Agency.
  `data_ea2013/` holds them as the values of the grids used here and as tables, made by `extract_inputs.py`. To make it again, fetch
  `Benchmarking_Model_Data.zip` and run `python3 extract_inputs.py Benchmarking_Model_Data.zip data_ea2013` (needs `xlrd`).
- **Range of the participating models and measurements of Test 6A**: numbers read from the figures of the report above. This example
  does not reproduce the figures or the text of the report. The original experiment is that of Soares-Frazão and Zech (2002).
- **Terrain, roughness and the inflow of 8A of Test 8**: the data of LISFLOOD-FP 8.1 by Sharifian, M. K. et al. (2022)
  ([doi:10.5281/zenodo.6907286](https://doi.org/10.5281/zenodo.6907286); CC BY 4.0).
- **Extent of the buildings and inflow to the pipe of Test 8B**: a copy of the official data
  ([doi:10.5281/zenodo.15256842](https://doi.org/10.5281/zenodo.15256842)). The record states no conditions of use. This example
  does not bundle them and fetches them at run time.

## References

- Brunner, G. W. (2018) *Benchmarking of the HEC-RAS Two-Dimensional Hydraulic Modeling Capabilities*. US Army Corps of Engineers,
  Hydrologic Engineering Center, RD-51. [PDF](https://www.hec.usace.army.mil/software/hec-ras/documentation/RD-51_Benchmarking_2D.pdf)
- Kramer, C. (2021) *Benchmarking of SRH-2D*. Federal Highway Administration, FHWA-RC-21-0006.
  [ROSA P](https://rosap.ntl.bts.gov/view/dot/59940)
- Soares-Frazão, S. and Zech, Y. (2002) *Dambreak flow experiment: the isolated building test case*. Technical Report, WP3 Flood
  Propagation, IMPACT (Investigation of Extreme Flood Processes and Uncertainty), EC Research Project EVG1-CT2001-0037.
