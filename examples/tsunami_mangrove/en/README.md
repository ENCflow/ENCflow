# tsunami_mangrove — Flume experiment of model mangroves damping a tsunami (Tomiczek et al. 2020) computed to compare the depth behind the forest and the force on a building with the measurements

English mirror of [examples/tsunami_mangrove/README.md](../README.md).

This example computes a flume experiment that measured how a coastal forest damps a tsunami, and compares the results
with the measurements. Tomiczek et al. (2020) built a 1:16 model of a coast in a wave basin of Oregon State University.
On a platform about 1 m high, reached from 0.98 m of water offshore by a 1:20 slope, they set 100 model buildings
(cubes of 0.40 m), and at the seaward edge of the platform a forest of model Rhizophora mangroves (none, 4 rows of 50
trees, or 8 rows of 100 trees), and ran three long waves meant as tsunamis. The depths and velocities in front of the
forest, behind the forest and between the buildings, and the force on one building behind the forest, were measured,
and the data are published on DesignSafe.

The example gives the water level of the offshore gauges at the west edge and computes the 9 trials (3 forest layouts
× 3 waves) with shallow water on a 5 cm grid. The model trees are given with the
[drag of trees and forests](../../../docs/en/users_guide/vegetation.md) of ENCflow (C_D·a of two root layers and a trunk
layer). C_D·a is set from the dimensions of the model trees (Tables 1 and 2 of the paper) and is not calibrated to the
measurements. The model buildings are taken out with the domain mask, and the force on the building is estimated from
the difference of the depths in front of and behind it, as hydrostatic pressure.

**Summary of the results** (maxima of the first wave; the measured values are after a centred moving average of 0.1 s):

- **In the 6 trials with a forest, the time variation of the depths and velocities around the forest and the buildings
  agrees with the measurements.** The maximum depth behind the forest (USWG5) is 6 to 17 % smaller than measured, and
  the maximum force on the load-cell box is 3 to 36 % larger (the force is estimated from the difference of the depths
  in front of and behind the box, as hydrostatic pressure). C_D·a of the forest is set from the dimensions of the model
  trees and is not fitted to the measurements.
- **The 3 trials without trees do not agree.** The computation gives a depth behind the forest 2.1 to 2.6 times the
  measured one and a force on the box 1.1 to 1.8 times. In the computation, the fast flow up the slope is blocked in
  front of the first row of buildings, and a reflected bore travels back offshore and raises the depth, whereas in the
  experiment the flow stays supercritical, strikes the buildings and jets upward (the paper). The hydrostatic shallow
  water computation cannot represent this jet.
- **Hence the reductions from the trials without trees do not agree with the measurements.** In the measurements, the
  forest increases the depth behind it by 66 to 130 %, while the computation reduces it by 17 to 34 %. The reduction of
  the force on the box differs from the measured one by no more than 3 points in the 2 trials of ERF1 and with 8 rows
  in ERF2, is 12 points smaller with 4 rows in ERF2, and is 16 to 34 points larger in ERF3.
- **Halving or doubling C_D·a of the forest does not change the agreement much.** The maximum depth behind the forest
  and the maximum force on the box change by 10 to 30 %, but bringing the depth closer to the measurements moves the
  force away from them, and no C_D·a fits both. The computations on the 10 cm grid and with the platform 1.00 m high do
  not change the mismatch without trees either ("Sensitivity").
- **The records of the ultrasonic gauges of the trials without trees do not agree in time.** They lag 0.5 to 2 s behind
  the records of the offshore gauges and of the force on the box, and their timing cannot be compared with the
  computation ("Experiment and data").

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the data and conditions of use](#source-of-the-data-and-conditions-of-use)
- [Related documents](#related-documents)

## Experiment and data

![Layout of the basin: plan, profile, around the forest and the buildings, and the frontal width of one model tree](figs/setup.svg)

Panel (a) of the figure is the plan of the computational domain, (b) the profile, (c) the area around the forest and the
buildings, and (d) the frontal width of one model tree against height. Positions are given in the basin coordinates (x
onshore from the neutral position of the wavemaker, y alongshore from the centreline of the basin, positive to the left
when facing the shore, z upward from the floor of the basin).

- **Basin and topography**: the Directional Wave Basin of the O.H. Hinsdale Wave Research Laboratory of Oregon State
  University (48.8 m × 26.5 m). From the flat part in front of the wavemaker, a 1:20 slope starts at x 11.66 m and
  reaches a platform about 1 m high (10 m × 10 m) at x 31.66 m. The slope and the platform are bounded by guide walls on
  both sides (y = ±5 m), and beyond the landward end of the platform (x 41.66 m) is a reservoir (Fig. 3 of the paper).
- **Model buildings**: 100 cubes of 0.40 m, set in 10 × 10 rows at about 0.8 m cross-shore and 1.0 m alongshore
  (x 33.46 to 40.60 m). One of the first row behind the forest (centre x 33.457 m, y −0.503 m; orange in the figure) is
  the box with the six-component load cell.
- **Model trees**: the shape of Rhizophora by Ohira et al. (2013) at 1:16, a trunk 0.013 m in diameter and 0.26 m high,
  with 22 roots (11 pairs) of wire 2.5 mm in diameter. Each pair of roots passes through a hole in the trunk and reaches
  the ground on both sides; the height H_R of the pairs is 0.025 to 0.152 m and the spread x_R from the trunk 0.021 to
  0.259 m. The 11 holes lie on a spiral turned by 45° each around the trunk (Tables 1 and 2 and Fig. 1 of the paper).
- **Layout of the forest**: the trunks are staggered at 0.17 m cross-shore and 0.19 m alongshore (13 and 12 trees in
  alternate rows). The 8-row forest (M8, 100 trees) spans 1.19 m cross-shore (trunk to trunk) from the top of the slope,
  and the 4-row forest (M4, 50 trees) is the landward 4 rows, 0.51 m. The alongshore width is 2.3 m (y −1.88 to
  0.41 m), and the landward trunks are 0.41 m from the first row of buildings. The density is 1/(0.17 × 0.19) = 31 trees
  per m² (the "43 trees per 1 m²" in the text of the paper does not agree with this spacing).
- **Waves**: three long waves (ERF; Thomas and Cox 2012) made by moving the wavemaker as an error function. In the order
  of the scale factor of the wavemaker, 400, 300 and 200, they are ERF1, ERF2 and ERF3; the amplitude at the offshore
  gauge WG2 is 0.13, 0.14 and 0.21 m, and the time above 10 % of the amplitude is 11.15, 8.30 and 5.71 s (Table 4 of the
  paper; mean of the three layouts). According to the paper, ERF3 breaks just before the top of the slope and becomes a
  bore, and the other waves also reach the buildings mostly as breaking or broken waves (section 3.1 of the paper).
- **Still water depth**: 0.98 m at the wavemaker (0.979 to 0.989 m in the records of the trials; the three 4-row trials
  are about 1 cm higher). The platform is 0.4 to 1.4 cm above the still water and is dry before the wave comes.
- **Measurements**: wire wave gauges offshore (WG), ultrasonic gauges in front of the forest, behind the forest and
  between the buildings (USWG; depth, zeroed on the dry ground), velocimeters at the same places (ADV; a point 2.5 cm
  above the platform), and the cross-shore force Fx of the six-component load cell. Water levels and velocities are
  recorded at 100 Hz and forces at 1000 Hz. Each combination of layout and wave was run once, without repetition.
- **Measurements used by this example** (`data_tomiczek/`; the processing of the original data is in "Source of the
  data and conditions of use"):

  | File | Contents |
  |---|---|
  | `trials.csv` | Names of the 9 trials, original folders, still water depths, start times of the records |
  | `gauges.csv` | Positions of the wave gauges, ultrasonic gauges, velocimeters and the load cell |
  | `mangroves.csv` | Positions of the trunks of the 100 model trees (with the height of the base) and the row number counted from offshore |
  | `structures.csv` | Centres of the 100 model buildings |
  | `<layout>_<wave>.csv.gz` | Time series of each trial (0 to 60 s from the start of the record, every 0.05 s; water levels, depths, velocities, force) |

The decisions taken in handling the data are as follows.

- **Records not used**: two records of USWG1 in front of the forest are not used. In m4_erf2 the value swings between
  −0.28 and +0.08 m before the wave comes and drops to −0.56 m, and in m8_erf1 it shows +3 to +10 cm on the dry ground
  (on the dry ground in the other trials the value is within ±2 mm). USWG5 behind the forest drifts slowly down to
  −2 cm before the wave comes in m4_erf1 and m8_erf2, but returns to within ±3 mm before the wave arrives, so it is used
  as it is.
- **Zeros of the velocimeters**: the velocimeter records have stretches where the value is exactly 0 (while the
  velocimeter is out of the water and while the signal drops out). These are removed as missing. Removing them does
  not change the maxima.
- **Zero and timing of the force**: Fx of the load cell is set to 0 by subtracting the median of the first 5 s of the
  record, and the offset of the start time of the load record (0.008 to 0.017 s) is corrected to align it with the water
  level records.
- **Smoothing**: as in the figures and tables of the paper, a centred moving average of 0.1 s is applied, and values are
  taken every 0.05 s. The first-wave maxima differ slightly from those of Tables 5 and 6 of the paper, taken from the
  original records (water levels 100 Hz, forces 1000 Hz): the depth behind the forest without trees is within 0.4 cm of
  the paper (given to the cm), and the force is 2 to 9 % smaller, the more so the sharper the peak. The reductions by
  the forest differ from the tables of the paper by no more than 3 points.
- **Timing of the trials without trees**: in the 3 trials without trees, the records of the ultrasonic gauges around
  the forest and the buildings lag behind those of the offshore gauges and the load cell. The bore reaches USWG1,
  seaward of the forest (the time the depth exceeds 5 mm), 1.15, 0.6 and 0.45 s later than in the trials with 4 and 8
  rows for ERF1, ERF2 and ERF3, while the records of the offshore WG1 to WG3, WG8 and WG9 agree in time within 0.2 s in
  the 3 layouts, and the force on the box starts to rise 0.05 to 0.3 s earlier than with 4 and 8 rows (without the
  forest the bore arrives earlier). USWG5, 8.5 cm seaward of the front of the first row of buildings, records water 0.5
  to 0.9 s after the force on the box starts to rise (within 0.1 s either way with 4 and 8 rows). The ultrasonic gauges
  and the offshore gauges are recorded by the same data logger, and the cause is unknown. This example uses the times as
  published, and for the trials without trees compares the maxima of the depth, not their timing (the table of onset
  times in "Results").

## How the input is made

`make_init.py` writes the input of each grid to `input_dx5/` and `input_dx10/`, and the settings of each case to
`param_<case>.txt` (`param.txt` is the annotated template of m8_erf2, and the other cases are made by replacing its
lines).

- **Domain**: between the guide walls (y −5 to +5 m), from the offshore gauges WG1 to WG3 (x 14.05 m) to the landward end
  of the platform (x 41.66 m). On the 5 cm grid this is 553 × 200 cells, and the north and south edges (the guide walls)
  are walls. The x and y of the computation are the x and y of the basin shifted in parallel, and the first row of the
  raster (the north edge) is the guide wall at y = +5 m (the v of the computed output is positive southward, that is, in
  the negative y of the basin).
- **Bed elevation**: the 1:20 slope (x 11.66 to 31.66 m) and the platform. The height of the platform is about 1 m in the
  text of the paper, 0.993 m at the base of the model buildings in Table 3, and 0.989 to 0.998 m (mean 0.993 m) in the
  survey of the bases of the model trees (z in `mangroves.csv`), so 0.993 m is used (1.00 m is the sensitivity case
  zp100).
- **Buildings**: cells whose centres lie within ±0.20 m of the centre of a model building are taken out with the domain
  mask (8 × 8 cells per building on the 5 cm grid).
- **Forest**: C_D·a of each layer is made from the dimensions of the model trees as follows.
  1. **Frontal area of one tree**: the trunk is a cylinder 0.013 m in diameter. A pair of roots is taken as a wire on the
     parabola z = H_R (1 − (s/x_R)²) (|s| ≤ x_R), with its apex at the trunk and reaching the ground on both sides; its
     length projected on the plane normal to the flow is multiplied by the diameter of the wire. As the 11 pairs are
     turned by 45° each on a spiral, the angle between the vertical plane of a pair and the flow is taken as uniformly
     distributed and averaged. The value with all the roots parallel to the flow (counting only the vertical extent, a
     lower bound) is tried in the sensitivity case vert. Overlaps between roots and the shadow of the trunk are not
     counted.
  2. **Layers**: three layers, the lower half of the roots 0 to 0.076 m, the upper half of the roots 0.076 to 0.152 m, and
     the trunk alone 0.152 to 0.26 m. The mean frontal width of one tree in the layers (the frontal area in the layer
     divided by its thickness) is 0.0738, 0.0502 and 0.0130 m (panel (d) of the figure). In the lower half of the roots,
     where the feet of the high pairs and the low pairs overlap, the frontal area is nearly 6 times that of the trunk
     alone.
  3. **Density**: the frontal area is spread evenly over the rectangle of 0.17 m cross-shore × 0.19 m alongshore that one
     tree covers (31 trees per m²), and with C_D = 1 the C_D·a in the rectangle is 2.29, 1.55 and 0.40 /m. The rectangle
     of each trunk position (`mangroves.csv`) is added to the cells in proportion to the area it overlaps. Cells at the
     edge of the forest get smaller values, and cells where rectangles overlap because of the irregular positions of the
     trunks get up to 1.46 times the value.
  4. **C_D = 1**: the value of a single cylinder at the Reynolds numbers of 3 × 10³ to 3 × 10⁴ of the diameters of the trunk and
     the roots (2.5 to 13 mm) and the velocities (1 to 2 m/s). The forest is sparse (the trunks take 0.4 % of the volume)
     and is not in the range where C_D grows in dense arrays of cylinders
     ([choosing C_D](../../../docs/en/users_guide/vegetation.md#4-choosing-the-drag-coefficient-c_d)). Computations with
     C_D·a halved and doubled are tried in the sensitivity cases.
  5. **Submergence**: the depth in the forest hardly exceeds the top of the trunks (0.26 m; the computed maximum is
     0.26 m with 4 rows in ERF3), and the model trees stand out of the water. The two root layers are under water in
     ERF2 and ERF3, and all three layers act. The formula for submerged vegetation (the default of Baptist et al.
     2007, `f_vegsub = 1`) is not tested by this example.
- **Roughness**: Manning's roughness coefficient 0.012 (a typical value for concrete; not given in the paper).
- **Offshore boundary**: the cells of the column at the west edge are prescribed water level cells
  (`&list_bound_stage`), given the still water depth of the trial plus the mean water level of WG1 to WG3. The east edge
  (the landward end of the platform) is a free outflow (`f_bc_e = 1`), and the water leaves to the reservoir.
- **Gauges**: probes are set at the 4 cell centres around each gauge and averaged in post-processing with bilinear
  weights (`input_dx<grid>/probes.csv`). Probes falling on building cells are dropped and the weights redistributed.
  Records are every 0.05 s.
- **Force on the building**: probes are set in the cells next to the front (offshore) and back faces of the load-cell
  box, as many as the width of the box alongshore (8 on the 5 cm grid), and the cross-shore force is estimated from the
  difference of hydrostatic pressure F = ρ g Δy Σ (h_front² − h_back²)/2 (ρ = 1000 kg/m³, g = 9.8 m/s², Δy the width of
  the grid). The dynamic pressure of the water striking the box is not included ("What this model cannot represent, and
  the limits of accuracy").

## Settings of the computation

| Case | Forest | Wave |
|---|---|---|
| m0_erf1, m0_erf2, m0_erf3 | none | ERF1, ERF2, ERF3 |
| m4_erf1, m4_erf2, m4_erf3 | 4 rows, 50 trees (the landward 4 rows) | ERF1, ERF2, ERF3 |
| m8_erf1, m8_erf2, m8_erf3 | 8 rows, 100 trees | ERF1, ERF2, ERF3 |

The grid is 5 cm, the time step 0.008 s, and the computed time 60 s from the start of the measured records. The flow is
the shallow water computation with the default settings of ENCflow (hydrostatic), and no feature is set other than the
drag of the forest. The drag of the forest is set in `input_dx5/geoinfo_m8.txt`, pointed to by `fn_geoinfo` of
`param.txt`, which gives for each layer the raster of C_D·a (`fn_vegdrag1-3`) and the height of the top
(`fn_vegtop1-3`; uniformly 0.076, 0.152 and 0.26 m). The bed roughness of the forest cells is the same 0.012 as outside
the forest.

## How to run

```bash
cd examples/tsunami_mangrove
make              # links to the executables, and the input and settings of all cases (make_init.py)
make run          # computes the 9 cases (3 forest layouts × 3 waves) in turn
make figs         # figures (Japanese and English) and tables (English)
make sens         # the 12 sensitivity cases ("Sensitivity"; optional)
```

On a computer with 4 threads, one case takes about 8 minutes on the 5 cm grid and about 1 minute on the 10 cm grid;
`make run` (9 cases on the 5 cm grid) takes about 70 minutes, and `make sens` (10 cases on the 5 cm grid and 2 on the
10 cm grid) about 1 hour 30 minutes.

Results are written to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the
cases whose computation has finished for the figures and tables. `data_tomiczek/` is included in the example, so the
original data need not be fetched.

## Results

The numbers are copied from the tables of `plot_results.py`. The first wave is 20 to 40 s from the start of the record
(until the bore reaches the forest and the buildings and draws back; the next wave comes from about 43 s).

### Offshore waves

![Water level given at the west edge, and the water levels at WG8 and WG9 midway up the slope (measured and computed)](figs/offshore.svg)

The water level given at the west edge (gray; mean of WG1 to WG3) is delayed by about 1.8 s and grows slightly higher
on its way up the slope, becoming the water level at WG8 and WG9 midway up the slope (x 19.3 m; black). The computation
(blue) follows it up to 60 s. The first-wave maxima differ by no more than 7 % in all 9 trials, and the RMSE over 15 to
60 s is 3 to 8 mm.

### Depths and velocities around the forest and the buildings

![ERF1: depths and velocities around the forest and the buildings](figs/gauges_erf1.webp)

![ERF2: depths and velocities around the forest and the buildings](figs/gauges_erf2.webp)

![ERF3: depths and velocities around the forest and the buildings](figs/gauges_erf3.webp)

The columns of the figures are no forest, 4 rows and 8 rows; from the top, the depths at USWG1 in front of the forest,
USWG5 behind the forest and USWG7 between the buildings, and the cross-shore velocities (positive onshore) at ADV5
behind the forest and ADV7 between the buildings.

Table 1 RMSE of the depths and velocities (25 to 55 s; depth in m, velocity in m/s; times without measurements are
excluded; - is a record not used)

| Case | USWG1 depth | USWG5 depth | USWG6 depth | USWG7 depth | ADV5 u | ADV7 u |
|---|---|---|---|---|---|---|
| m0_erf1 | 0.033 | 0.046 | 0.062 | 0.026 | 0.407 | 0.367 |
| m4_erf1 | 0.013 | 0.017 | 0.016 | 0.013 | 0.144 | 0.268 |
| m8_erf1 | - | 0.017 | 0.007 | 0.009 | 0.110 | 0.342 |
| m0_erf2 | 0.037 | 0.054 | 0.074 | 0.031 | 0.471 | 0.429 |
| m4_erf2 | - | 0.018 | 0.017 | 0.014 | 0.110 | 0.290 |
| m8_erf2 | 0.019 | 0.017 | 0.016 | 0.010 | 0.088 | 0.148 |
| m0_erf3 | 0.045 | 0.067 | 0.083 | 0.036 | 0.516 | 0.512 |
| m4_erf3 | 0.029 | 0.022 | 0.034 | 0.026 | 0.199 | 0.241 |
| m8_erf3 | 0.022 | 0.019 | 0.020 | 0.019 | 0.123 | 0.211 |

- **Trials with a forest**: from the arrival of the bore at the forest until the second wave draws back, the time
  variation of the depths and velocities agrees with the measurements (RMSE 0.7 to 3.4 cm in depth and 0.09 to
  0.34 m/s in velocity). At USWG5 behind the forest, the computation gives the maximum after the arrival of the bore
  10 to 20 % smaller. At USWG7 between the buildings in ERF3, the measurement shows a sharp value of 0.23 to 0.28 m
  just after the bore arrives (0.12 to 0.13 m computed), and agrees afterwards. The velocimeter records swing widely for
  a few seconds after the front of the bore, and the computation passes through the middle of them.
- **No forest**: in the computation, the depth at USWG5 behind the forest rises to 0.18 to 0.31 m about 1 s after the
  bore arrives, because of a bore travelling back offshore from the front of the first row of buildings. The
  measurement stays at 0.12 m or less, and ADV5 records a fast flow of 1.8 to 2.0 m/s (ERF2 and ERF3). The maximum at
  USWG7 between the buildings also comes out about 40 % larger in the computation. At USWG1 in front of the forest, the
  measured bore is higher (the computation is 16 to 45 % lower), and the measured onset is late (next table). The RMSE
  includes the part due to this offset in time.

### Onset times

Table 2 Onset times (s; the first time after 20 s that the depth exceeds 5 mm, or the force on the box 3 N; - is a
record not used)

| Case | USWG1 measured | computed | USWG5 measured | computed | Box force measured | computed |
|---|---|---|---|---|---|---|
| m0_erf1 | 31.45 | 30.14 | 32.40 | 31.39 | 31.50 | 31.49 |
| m4_erf1 | 30.30 | 29.76 | 31.55 | 31.63 | 31.65 | 31.78 |
| m8_erf1 | - | 30.19 | 31.70 | 31.78 | 31.80 | 31.97 |
| m0_erf2 | 28.55 | 27.84 | 29.20 | 28.51 | 28.60 | 28.56 |
| m4_erf2 | - | 27.89 | 28.65 | 28.75 | 28.65 | 28.85 |
| m8_erf2 | 27.95 | 27.89 | 28.75 | 28.94 | 28.80 | 29.04 |
| m0_erf3 | 25.40 | 24.82 | 25.85 | 25.39 | 25.35 | 25.44 |
| m4_erf3 | 24.95 | 24.91 | 25.45 | 25.54 | 25.40 | 25.63 |
| m8_erf3 | 24.95 | 24.91 | 25.55 | 25.73 | 25.45 | 25.82 |

- **Force on the box**: without trees, the computed and measured onsets agree within 0.1 s; with a forest, the
  computation is 0.1 to 0.4 s late (the bore travelling through the forest is slightly slower in the computation).
- **Depths in the trials with a forest**: the computed and measured onsets at USWG1 and USWG5 agree within 0.2 s (only
  at USWG1 with 4 rows in ERF1 is the computation 0.5 s early).
- **Depths in the trials without trees**: the computed onsets at USWG1 and USWG5 are 0.5 to 1.3 s earlier than
  measured, and agree with the onset of the force on the box. This is why the measured records of the ultrasonic
  gauges are thought to lag ("Experiment and data").

### First-wave maxima and reductions

![First-wave maxima (depth behind the forest, force on the box) and reductions from the trials without trees](figs/peaks.svg)

Table 3 First-wave maxima, and the reduction PD from the trials without trees (negative is an increase; the paper's
values are from its Tables 5 and 6)

| Wave | Forest | USWG5 depth measured (m) | computed (m) | PD measured (%) | PD paper (%) | PD computed (%) | Box force measured (N) | computed (N) | PD measured (%) | PD paper (%) | PD computed (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ERF1 | none | 0.087 | 0.180 | - | - | - | 46.0 | 60.1 | - | - | - |
| ERF1 | 4 rows | 0.161 | 0.140 | −84 | −83 | 22 | 34.5 | 43.3 | 25 | 23 | 28 |
| ERF1 | 8 rows | 0.145 | 0.120 | −67 | −65 | 34 | 25.5 | 31.6 | 45 | 44 | 47 |
| ERF2 | none | 0.114 | 0.242 | - | - | - | 99.7 | 113.1 | - | - | - |
| ERF2 | 4 rows | 0.229 | 0.197 | −101 | −100 | 19 | 59.6 | 81.3 | 40 | 43 | 28 |
| ERF2 | 8 rows | 0.190 | 0.163 | −66 | −66 | 33 | 45.8 | 55.7 | 54 | 57 | 51 |
| ERF3 | none | 0.119 | 0.307 | - | - | - | 163.9 | 290.9 | - | - | - |
| ERF3 | 4 rows | 0.274 | 0.256 | −130 | −128 | 17 | 130.6 | 134.7 | 20 | 22 | 54 |
| ERF3 | 8 rows | 0.233 | 0.218 | −95 | −95 | 29 | 84.3 | 100.9 | 49 | 46 | 65 |

- **Values in the trials with a forest**: the computed depth behind the forest is 6 to 17 % smaller than measured, and
  the force on the box 3 to 36 % larger.
- **Values without trees**: the computed depth behind the forest is 2.1 to 2.6 times the measured one, and the force on
  the box 1.1 to 1.8 times.
- **Reduction of the depth**: in the measurements, the forest increases the depth behind it (by 84 to 130 % with 4 rows
  and 66 to 95 % with 8 rows). The paper names the reflection between the forest and the buildings, and the forest
  removing the supercritical flow behind it. The computation, on the contrary, reduces it by 17 to 34 %, because the
  computed depth without trees is too large ("What this model cannot represent, and the limits of accuracy").
- **Reduction of the force**: against the measured 20 to 54 %, the computation gives 28 to 65 %. The 2 trials of ERF1
  and 8 rows in ERF2 agree within 3 points, 4 rows in ERF2 is 12 points smaller, and ERF3 is 16 to 34 points larger
  because the force without trees is overestimated. That 8 rows reduce the force more than 4 rows agrees with the
  measurements for all three waves.

### Force on the box

![Cross-shore force on the load-cell box (measured, and computed from the difference of hydrostatic pressure in front of and behind the box)](figs/force.svg)

The computed force agrees with the measurement in the shape of the rise, the maximum and the drawdown, and in the
second wave; at the end of the drawdown it returns to 0 slightly earlier. The measured maximum is a sharp peak just
after the bore strikes, while the computed maximum is the value after the water has piled up in front of the box.
Without trees in ERF3, the computation reaches 290 N just after the bore strikes (measured maximum 164 N), stays at
150 to 220 N, more than measured, for about 1 s after that, and then falls as the measurement does.

### Distribution of the maximum depth and the maximum velocity

![Maximum depth and maximum velocity on the platform in ERF2 (no forest, 8 rows, and their difference)](figs/maps.webp)

The maximum depth and the maximum velocity over 0 to 60 s computed in ERF2 without trees and with 8 rows (the right
column is 8 rows − no forest). The 8-row forest raises the maximum depth in front of it by 1 to 3 cm (reflection from
the forest), and lowers the maximum depth behind it (in front of the first row of buildings) by 6 to 9 cm. The maximum
velocity falls by 0.4 to 1.2 m/s in the forest (1.1 m/s in the median), and also between the rows of buildings behind
the forest (0.6 m/s in the median). In the computation without trees, a flow of about 2.7 m/s at the top of the slope
strikes the first row of buildings and makes a band of maximum depth 0.20 to 0.26 m in front of it (the reflected
bore; the measured maximum at USWG5 is 0.11 m).

## Sensitivity

`make sens` computes 12 cases of the ERF2 trials, each changing one setting. The numbers are copied from the tables of
`plot_results.py`.

| Case | What is changed |
|---|---|
| `m4_erf2_cd05`, `m4_erf2_cd2` | C_D·a of the 4-row forest halved and doubled |
| `m8_erf2_cd05`, `m8_erf2_cd2` | C_D·a of the 8-row forest halved and doubled |
| `m8_erf2_vert` | The frontal area of the roots of the 8-row forest estimated by the lower bound with all the roots parallel to the flow (C_D·a 1.85, 0.95 and 0.40 /m) |
| `m0_erf2_zp100`, `m8_erf2_zp100` | Platform 1.00 m high (0.993 m in the base cases) |
| `m0_erf2_dx10`, `m8_erf2_dx10` | 10 cm grid (time step 0.016 s) |
| `m0_erf2_corner`, `m4_erf2_corner`, `m8_erf2_corner` | The passage-width adjustment with the corner rule for walls (`f_opening_dynamic = 4` in `&list_enc`; the default is 3) |

![Depth behind the forest and force on the box in the sensitivity cases (ERF2)](figs/sens.svg)

The columns of the figure are, from the left, C_D·a and the frontal area of the roots for the 8-row forest, C_D·a for
the 4-row forest, the platform height and the grid with 8 rows, and the platform height and the grid without trees.

Table 4 Sensitivity (ERF2; first-wave maxima and the reduction PD from the trials without trees, RMSE over 25 to 55 s,
and the onset time of the force on the box; PD of the cases of the platform height, the grid and the corner rule is taken
from the case without trees with the same setting)

| Case | USWG5 depth (m) | Box force (N) | PD depth (%) | PD force (%) | RMSE USWG5 (m) | RMSE ADV5 u (m/s) | Force onset (s) |
|---|---|---|---|---|---|---|---|
| measured, none | 0.114 | 99.7 | - | - | - | - | 28.60 |
| measured, 4 rows | 0.229 | 59.6 | −101 | 40 | - | - | 28.65 |
| measured, 8 rows | 0.190 | 45.8 | −66 | 54 | - | - | 28.80 |
| m0_erf2 | 0.242 | 113.1 | - | - | 0.054 | 0.471 | 28.56 |
| m4_erf2 | 0.197 | 81.3 | 19 | 28 | 0.018 | 0.110 | 28.85 |
| m8_erf2 | 0.163 | 55.7 | 33 | 51 | 0.017 | 0.088 | 29.04 |
| m4_erf2_cd05 | 0.212 | 90.4 | 12 | 20 | 0.017 | 0.120 | 28.75 |
| m4_erf2_cd2 | 0.182 | 73.1 | 25 | 35 | 0.019 | 0.098 | 28.94 |
| m8_erf2_cd05 | 0.185 | 67.5 | 24 | 40 | 0.015 | 0.134 | 28.90 |
| m8_erf2_cd2 | 0.137 | 41.4 | 43 | 63 | 0.022 | 0.106 | 29.33 |
| m8_erf2_vert | 0.173 | 62.1 | 29 | 45 | 0.016 | 0.118 | 28.99 |
| m0_erf2_zp100 | 0.235 | 106.8 | - | - | 0.051 | 0.476 | 28.61 |
| m8_erf2_zp100 | 0.159 | 53.0 | 32 | 50 | 0.019 | 0.067 | 29.09 |
| m0_erf2_dx10 | 0.214 | 100.0 | - | - | 0.050 | 0.509 | 28.61 |
| m8_erf2_dx10 | 0.152 | 50.5 | 29 | 50 | 0.019 | 0.087 | 29.09 |
| m0_erf2_corner | 0.252 | 130.6 | - | - | 0.057 | 0.464 | 28.56 |
| m4_erf2_corner | 0.204 | 91.1 | 19 | 30 | 0.017 | 0.109 | 28.85 |
| m8_erf2_corner | 0.168 | 60.9 | 33 | 53 | 0.015 | 0.092 | 29.04 |

- **C_D·a** (cd05, cd2): with C_D·a halved and doubled, the maximum depth behind the forest is 0.212 and 0.182 m with
  4 rows (0.197 m in the base case) and 0.185 and 0.137 m with 8 rows (0.163 m), and the maximum force on the box is
  90.4 and 73.1 N with 4 rows (81.3 N) and 67.5 and 41.4 N with 8 rows (55.7 N). A smaller C_D·a brings the maximum
  depth and the onset time of the force closer to the measurements and the maximum force farther from them; a larger
  one does the opposite. No C_D·a brings both the maximum depth behind the forest and the maximum force on the box to
  the measurements. The reduction of the depth is 12 to 43 %, opposite in sign to the measurements (an increase of 66
  to 101 %) for every C_D·a. The RMSE over 25 to 55 s stays within 0.015 to 0.022 m for the depth behind the forest and
  0.088 to 0.134 m/s for the velocity.
- **Frontal area of the roots** (vert): with the lower bound, all the roots parallel to the flow, the maximum depth
  behind the 8-row forest and the maximum force on the box are 0.173 m and 62.1 N, between the base case and the case
  with C_D·a halved. The difference due to the assumption on the direction of the roots is smaller than the range of
  C_D from half to double.
- **Platform height** (zp100): raising the platform by 7 mm lowers the maximum depth behind the forest by 2 to 3 % and
  the maximum force on the box by 5 to 6 %, and changes the reductions by only 1 point.
- **Grid** (dx10): on the 10 cm grid, the maximum depth behind the forest falls by 12 % without trees and 7 % with
  8 rows, and the maximum force on the box by 12 % and 9 % (the force without trees is 100.0 N, close to the measured
  99.7 N). The depth without trees stays 1.9 times the measured one, and the blocking in front of the buildings remains
  on the coarser grid. The force starts to rise 0.05 s later.
- **Corner rule for walls** (corner): less water rounds the corners of the buildings into the gaps between them, and more
  piles up in front of them. The maximum force on the box rises to 130.6, 91.1 and 60.9 N without trees, with 4 rows
  and with 8 rows (113.1, 81.3 and 55.7 N with the default; measured 99.7, 59.6 and 45.8 N) and moves away from the
  measurement. The maximum depth behind the forest rises to 0.252, 0.204 and 0.168 m (0.242, 0.197 and 0.163 m with the
  default; measured 0.114, 0.229 and 0.190 m), farther from the measurement without trees and a little closer with trees.
  The reduction of the force is 30 % with 4 rows and 53 % with 8 rows (28 % and 51 % with the default; measured 40 % and
  54 %). This setting brings the steady flow through an opening in a wall close to the fine-grid solution
  ([Passage width](../../../docs/en/users_guide/passage_width.md#corner-rule) §5.4); it does not guarantee that the
  depth around buildings or the force on them agrees with a measurement.

## What this model cannot represent, and the limits of accuracy

- **Fast flow striking the buildings**: in the experiment without trees, the fast (supercritical) flow up the slope
  strikes the first row of buildings and jets upward, and the flow at USWG5 behind the forest stays fast and shallow
  (the paper). The hydrostatic shallow water computation has no vertical acceleration, so the flow that strikes the
  buildings piles up in front of them and a reflected bore travels back offshore. Hence the computation gives a depth
  behind the forest without trees 2.1 to 2.6 times the measured one, and even the sign of the change of the depth by the
  forest does not agree. The rows of buildings in this example block 40 % of the alongshore width, and on a coast
  without a forest, the depth and force where a fast flow strikes rows of buildings may likewise come out too large.
  With a forest, the flow slows down in the forest and becomes subcritical in front of the buildings (the Froude number
  behind the forest over the 5 s after the bore arrives is 0.44 to 0.48 computed and 0.37 to 0.41 measured), and the
  computation comes close to the measurements.
- **Force on the buildings**: the force is estimated from the depths of the cells in front of and behind the box, as the
  difference of hydrostatic pressure. The dynamic pressure of the striking water and the water running up the front
  face are not included. The maximum comes out 3 to 36 % larger with a forest, and 77 % larger without trees in ERF3.
  It is not a value usable as a design load.
- **Wave breaking and air entrainment**: the bore is computed as a discontinuity of the shallow water flow, and the
  dissipation of energy by breaking and the entrainment of air are not represented. The paper names the forest mixing
  air into the wave and dissipating energy.
- **C_D and the frontal area of the forest drag**: C_D = 1 is the value of a single cylinder, and the overlap and
  interference of the roots and the shadow of the trunk, and the fine shape of the roots, are not counted. The frontal
  area of the roots is an estimate that takes the directions of the vertical planes of the roots as uniformly
  distributed. Halving or doubling C_D·a changes the maximum depth behind the forest and the maximum force on the box
  by 10 to 30 % ("Sensitivity"). There are no measurements inside the forest, so the distribution of the depth and
  velocity inside the forest is not checked. C_D·a of a cell is the average of the rectangles spread around the trunk
  positions, and does not represent the flow around the roots of each tree.
- **Scale**: the model is 1:16; with Froude similarity the velocity is 1/4 and the Reynolds number 1/64 of the
  prototype. C_D for the flow around a real Rhizophora may differ, and what this example checks is how the drag is
  represented at the scale of the model.
- **Submergence**: the model trees stay out of the water, and the formula for submerged vegetation is not checked here
  (test/vegdrag checks the formula).
- **How the velocities are compared**: the velocimeter gives the velocity at a point 2.5 cm above the platform, and the
  computation the depth-averaged velocity. For a few seconds after the front of the bore, the velocimeter records swing
  widely and have many gaps.
- **One run of each measurement**: each combination of layout and wave was run once, and the scatter between
  repetitions is unknown. The cause of the mismatch in time of the ultrasonic gauges in the trials without trees is
  also unknown ("Experiment and data").

## Source of the data and conditions of use

The files in `data_tomiczek/` were made by processing the following data.

- Source: Tomiczek, T., Cox, D., Lomonaco, P., Wargula, A., Kennedy, A., Lynett, P. and Maddux, T. (2021): Transient
  Wave Transformation though Reduced-Scale Physical Model of Mangrove Forests of Moderate Cross-Shore Width.
  DesignSafe-CI (project PRJ-3218 "Experimental Investigation of Wave, Surge, and Tsunami Transformation Over Natural
  Shorelines: Reduced Scale Physical Model"). doi:10.17603/ds2-j0j1-5827 ("though" in the title is as in the original).
- Conditions of use: Open Data Commons Attribution License (ODC-By). The data may be copied, processed and
  redistributed with attribution.
- Processing: the columns used by the example were taken from the CSV files of the positions of the instruments, the
  model trees and the model buildings. From the records in the folders of the 9 trials of layout and wave
  (`Trial<number>_SF<factor>` in `0Rows_ERF`, `4Rows_ERF` and `8Rows_ERF`), the wave gauges WG1 to WG3, WG8 and WG9, the
  ultrasonic gauges USWG1 to USWG8, u and v of the velocimeters ADV1 to ADV7, and Fx of the load cell were taken, a
  centred moving average of 0.1 s was applied, and the values from 0 to 60 s after the start of the record were taken
  every 0.05 s. From Fx the median of the first 5 s was subtracted, and the start time of its record was aligned with the
  water level records. The units are as in the original (m, m/s, N). The source and the processing are written at the
  top of each file.
- How to remake them: from the DesignSafe project page (the doi above), put the three CSV files of the positions
  (`Instrumentation_Locations.csv`, `Mangrove_Locations_final.csv`, `Structure_Locations.csv`) and the text files of
  the records in the folders of the 9 trials into one folder, in the same arrangement as the published folders, and run
  `python3 extract_tomiczek.py <that folder>`; the same files are made (the list of the files needed is at the top of
  `extract_tomiczek.py`).

## References

- Tomiczek, T., Wargula, A., Lomonaco, P., Goodwin, S., Cox, D., Kennedy, A. and Lynett, P. (2020): Physical model
  investigation of mid-scale mangrove effects on flow hydrodynamics and pressures and loads in the built environment.
  *Coastal Engineering*, 162, 103791. doi:10.1016/j.coastaleng.2020.103791
- Ohira, W., Honda, K., Nagai, M. and Ratanasuwan, A. (2013): Mangrove stilt root morphology modelling for estimating
  hydraulic drag in tsunami inundation simulation. *Trees*, 27, 141–148. (Cited from Tomiczek et al. 2020; the original
  was not checked.)
- Thomas, S. and Cox, D. (2012): Influence of finite-length seawalls for tsunami loading on coastal structures.
  *J. Waterway, Port, Coastal, Ocean Eng.*, 138(3), 203–214. (Cited from Tomiczek et al. 2020; the original was not
  checked.)
- Baptist, M. J., Babovic, V., Rodríguez Uthurburu, J., Keijzer, M., Uittenbogaard, R. E., Mynett, A. and Verwey, A.
  (2007): On inducing equations for vegetation resistance. *J. Hydraul. Res.*, 45(4), 435–450.

## Related documents

- [How to set the drag of trees and forests](../../../docs/en/users_guide/vegetation.md) (making C_D·a from stand data, layer heights, choosing C_D)
- [Drag of trees and forests in the chapter on geographic information](../../../docs/en/users_guide/geoinfo.md#drag-of-trees-and-forests) (`fn_vegdrag1-3`, `fn_vegtop1-3`, `f_vegsub`)
- [Chapter on boundary conditions](../../../docs/en/users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage) (prescribed water level cells)
- [Verification case test/vegdrag](../../../test/vegdrag/en/README.md) (checks of the uniform flow and the submergence formula of forest drag)
- [Example tsunami_treeloss](../../tsunami_treeloss/en/README.md) (a tsunami overturns the trees of a coastal forest and washes them away)
- [Example tsunami_harbor](../../tsunami_harbor/en/README.md) (flume experiment of a tsunami entering a harbor)
- [List of examples](../../README.en.md)
