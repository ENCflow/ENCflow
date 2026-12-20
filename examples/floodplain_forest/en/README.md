# floodplain_forest — Field-scale compound channel with a forest of cylinders on the floodplain (Ji et al. 2026) computed to compare the water levels and the lateral distributions of velocity with the measurements

English mirror of [examples/floodplain_forest/README.md](../README.md).

This example compares the effect of a forest in a river channel on flood flow with a field-scale flume experiment.
Ji et al. (2026) set 1407 cylinders of 5 cm diameter in a staggered arrangement over a 60 m long stretch of the
floodplain of a straight compound channel at the River Experiment Center (Andong) of the Korea Institute of Civil
Engineering and Building Technology (KICT), and ran a steady discharge of 1.67 m³/s. They measured the velocity at 84
points each in section A, 20 m upstream of the forest, and in section B inside the forest (40 m from the upstream edge
of the forest), and published them on Zenodo together with the water levels of 4 gauges.

The example builds the topography of the channel from the surveys of sections A and B, and in a shallow water
computation on a 20 cm grid gives the forest of cylinders as C_D·a (1 layer) of the
[drag of trees and forests](../../../docs/en/users_guide/vegetation.md). C_D·a is set from the dimensions of the
cylinders with C_D = 1 and is not fitted to the measurements. The roughness of the bed, which the data do not give, is
set by two Manning's n of the main channel and the floodplain, fitted to two measurements: the share of the discharge
on the floodplain in section A upstream of the forest, and the fall of the water level between the gauges. The
velocities in section B inside the forest and the distribution of the fall between the gauges are comparisons that
were not fitted.

**Summary of the results**:

- **The water levels at the gauges and the distribution of the discharge upstream of the forest agree.** Dividing the
  roughness of the bed, which the data do not give, into 0.051 for the main channel and 0.031 for the floodplain, and
  fitting the share of the discharge on the floodplain in section A upstream of the forest (computed 0.215, measured
  0.213) and the fall of the water level from C1 to C4 (25.9 mm, measured 26.0 mm), the water levels at the gauges
  agree within 3 mm. In the distribution of the fall, which is not fitted, the computation is 3 mm larger from C1 to
  C2, which contains the entrance of the forest, and 1 to 2 mm smaller in the second half of the forest and downstream
  of it.
- **The velocity in the forest does not agree.** With C_D·a = 0.278 /m set from the dimensions of the cylinders with
  C_D = 1, the velocity in the forest (on the floodplain in section B) is 0.14 m/s, 3 times the measured 0.04 m/s, and
  the share of the discharge on the floodplain is 0.148, 3 times the measured 0.049. The velocity in the main channel
  agrees on average. Over the range of the estimates of C_D in the data (0.74 to 1.28), the velocity in the forest
  only changes within 0.13 to 0.15 m/s.
- **Fitting the measured water surface slope and velocity in the forest needs C_D = 2.6 to 15, and this example
  cannot decide the cause.** The balances of momentum in the forest and of the discharge through the section show that
  it cannot be decided whether the cause is resistance of the forest not in the data, the position of the measurements
  in the forest or a bias of the main-channel measurements ("Mismatch of the velocity in the forest"). Multiplying
  C_D·a by 5 lowers the velocity in the forest to 0.077 m/s, but the fall becomes 5 mm larger than measured, and the
  increase is concentrated at the entrance of the forest.
- **The shape of the lateral distribution of velocity in the main channel of section A does not agree either.** The
  computation is 0.05 m/s (18 %) larger than measured in the middle of the main channel (y = 2 to 3 m) and dips near
  the edge of the floodplain. Stronger lateral mixing (eddy-viscosity coefficient α = 0.3) brings the shape closer to
  the measurements, but makes the velocity in the forest even larger.
- **The fineness of the grid hardly changes the results.** The results on the 40 cm and 10 cm grids differ from those
  on the 20 cm grid by 0.006 or less in the shares of the discharge, 0.007 m/s or less in the velocity in the forest
  and 0.1 mm in the fall, so the mismatch of the velocity in the forest does not depend on the grid. The large
  horizontal eddies at the edge of the floodplain reported in vegetation experiments in the same flume appear on none
  of the grids (on the 10 cm grid only weak oscillations, with velocity swings up to ±0.006 m/s, appear along the edge
  upstream of the forest).

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [How the roughness is set](#how-the-roughness-is-set)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the data and conditions of use](#source-of-the-data-and-conditions-of-use)
- [Related documents](#related-documents)

## Experiment and data

![Layout of the channel: plan, and the cross sections, water levels and velocity measuring points of sections A and B](figs/setup.svg)

The top of the figure is the plan of the computational domain (the lateral scale is exaggerated 4 times), and the
bottom shows the cross sections of sections A and B and the velocity measuring points. Positions are written in the
experiment's x along the channel (the distance from the section at the upstream end of the experimental reach; x of the
data), the survey's Y across the channel in the plan (larger on the left-bank side), and the measurement's y across the
channel in the sections (positive from the edge of the floodplain toward the main channel; "Handling of the data"
below).

- **Channel**: the experimental reach is a straight compound channel 150 m long. The left-bank side is the floodplain
  (4.2 m wide in section A) and the right-bank side is the main channel (bed width 2.6 m); from the edge of the
  floodplain to the bed of the main channel the bank drops 0.74 m on a 1:2 slope (survey of the sections; consistent
  with the description of the flume by Truong et al. 2024). Both banks are slopes of about 1:1. The bed slope is
  0.00151 (table of the data).
- **Forest**: 1407 cylinders of 0.05 m diameter stand in a staggered arrangement on the floodplain at x = 60 to 120 m
  (4.34 m wide and 60 m long; centre spacing 0.42 m, 5.56 cylinders/m², volume fraction 0.0109). The cylinders emerge
  from the water surface. Section A is 20 m upstream of the forest, and section B is 40 m from the upstream edge of the
  forest.
- **Flow**: a steady flow of 1.67 m³/s (measured with an ADCP upstream, repeatedly, to confirm that it was constant).
  The depths are 1.05 m in the main channel and 0.32 m on the floodplain in section A, and 1.11 m and 0.41 m in
  section B (table of the data).
- **Measurements**:
  - Water levels: values recorded every 10 s by the pressure gauges C1 to C4 (x = 50, 90, 110 and 130 m; accuracy
    ±0.05 %). The water levels of sections A and B are linear interpolations by the authors from the gauges on either
    side.
  - Velocities: 84 points each in sections A and B (3 to 7 points on 18 verticals) measured with 3-component ADVs at
    25 Hz for 600 to 900 s; the time-mean velocities and turbulence statistics are published.
  - Topography: sections A and B were surveyed with a total station (the sections of C1 to C4 are interpolated by the
    authors).
- **Drag coefficient**: the spreadsheet of the data estimates C_D of the array of cylinders with 8 formulas (one formula
  in two ways; the 9 values are 0.74 to 1.28, median 1.02; 1.0 with the isolated cylinder of Schlichting and Gersten
  1982; values using the mean velocity of 0.04 m/s on the floodplain in section B).
- **Measurements used by the example** (`data_ji/`; how the original data were processed is in "Source of the data and
  conditions of use"):

  | File | Contents |
  |---|---|
  | `hydraulics.csv` | positions, water levels, bed elevations, depths and mean velocities of 6 sections (for A and B also by main channel and floodplain), and the slope and roughness of the reach |
  | `sections.csv` | 8 points of the survey of the sections (A and B surveyed, C1 to C4 interpolated by the authors) |
  | `velocity.csv` | time means of the velocity and turbulence statistics at the 84 points of sections A and B |
  | `vegetation.csv` | dimensions of the array of cylinders and C_D estimated with 8 formulas |

The judgements made in handling the data are as follows.

- **Coordinates of the velocity measuring points**: the data do not state the origins of the lateral position y and the
  height z of the measuring points. Taking y = 0 at the edge of the floodplain (point 4 of the survey), positive toward
  the main channel, and z as the height above the bed elevation of the main channel in the table, the lowest point of
  each vertical lies 1.4 to 6.4 cm above the bed (19 to 21 cm for the vertical at y = 4.5 m on the slope of the right
  bank) and the top points lie at one elevation in each section (9.6 cm and 15.9 cm below the water surface), so these
  origins are used (points at the bottom of the figure).
- **Depth-averaged velocity**: for each vertical, the velocity is integrated with a 1/6 power law from the bed to the
  lowest point, with trapezoids between the points, and with the value of the top point from the top point to the water
  surface, and divided by the depth. The verticals on the floodplain have 3 points, and the 10 to 16 cm near the water
  surface are filled with the value of the top point.
- **Discharge**: integrating the depth-averaged velocities by the mid-section method (each vertical covers up to the
  midpoints to its neighbours, and the verticals at both ends up to the water's edge) gives 1.60 m³/s in section A and
  1.57 m³/s in section B, 4 % and 6 % less than the 1.67 m³/s of the ADCP. The distributions of the discharge in the
  measurements and the computation are compared as shares of the discharge of the section.
- **Share of the discharge on the floodplain**: the share of the discharge on the left-bank side of the edge of the
  floodplain (y < 0) in the discharge of the section. The part covered by the vertical on the edge (y = 0) is divided
  at the edge. The measurement is 0.213 in section A and 0.049 in section B (0.201 and 0.041 when the vertical on the
  edge is counted in the main channel). The computation is divided at the same edge (a cell over the edge is divided by
  width).

## How the input is made

`make_init.py` writes the input of each grid to `input_dx20/` (and to `input_dx10/` and `input_dx40/` for the
sensitivity) and the settings of each case to `param_<case>.txt` (`param.txt` is the annotated template of veg, and the
other cases are made by replacing its lines).

- **Domain**: x = −40 to 150 m, which adds a 40 m approach reach upstream of the experimental reach (x = 0 to 150 m),
  and Y = 87.95 to 99.45 m, beyond the crests of both banks. The 20 cm grid has 950 × 58 cells. Since how the flow
  entered in the experiment is unknown, the flow settles in the approach reach before it reaches x = 0. The x and y of
  the computation are the experiment's x and the survey's Y shifted in parallel, and the first row of the raster (the
  north frame) is on the left-bank side (v in the output is southward, that is, positive toward the right bank).
- **Ground elevation**: a cross section interpolated linearly in x, point by point, between the 8 points of the surveys
  of section A (x = 40 m) and section B (x = 100 m) (straight lines between the points). Upstream of A the shape of A,
  and downstream of B the shape of B, is raised or lowered with the bed slope 0.00151. The authors' sections at C1 to C4
  are also interpolations of A and B.
- **Forest**: on the floodplain at x = 60 to 120 m (from the edge to the toe of the left bank), C_D·a = C_D m d =
  1 × 5.56 × 0.05 = 0.278 /m of the array of cylinders is given in 1 layer
  ([making C_D·a](../../../docs/en/users_guide/vegetation.md#2-making-c_da-from-stand-data)). Each cell is weighted by
  the fraction of its area inside the forest. The floodplain of the survey is 4.1 m wide, narrower than the 4.34 m of the
  forest in the data, and keeping the density gives 1374 cylinders in the forest (98 % of the data). Since the height of
  the cylinders is not in the data, the top of the layer is set to 1 m, above the water surface. The roughness of the
  floodplain inside the forest is the same as on the floodplain outside it.
- **C_D = 1**: the value of an isolated cylinder, in the middle of the estimates of the data (0.74 to 1.28, median
  1.02). The Reynolds number of the cylinders is 2000 to 7000 for velocities of 0.04 to 0.14 m/s in the forest. 0.74,
  1.28 and C_D·a multiplied by 5 are tried in the sensitivity.
- **Roughness**: two Manning's n divided at the edge of the floodplain. n_fp is given to the floodplain (including the
  slope of the left bank) and n_mc to the main channel (the slope at the edge, the bed and the slope of the right bank).
  The values are set in the next section.
- **Boundaries**: a discharge of 1.67 m³/s is given as segment inflow (`&list_bound_inflow`; raised from 0 over the
  first 5 minutes and distributed with weights h^(5/3)) to the wet cells (46 cells) of the column on the west frame,
  and the column on the east frame (50 cells) is made prescribed water level cells (`&list_bound_stage`) with a water
  level of 99.190 m. The downstream water level was set so that the computed water level at gauge C4 agrees with the
  measured one (99.193 m) within 1 mm.
- **Initial**: still water at a level of 99.21 m.
- **Diffusion term**: the zero-equation eddy viscosity ν = α u* h (`f_diffusion_term = 2`; α is the default 0.068) is
  included ([diffusion term](../../../docs/en/users_guide/diffusion.md#2-eddy-viscosity-models-f_diffusion_term)).
- **Probes**: probes are placed in all the wet cells across sections A and B, at the centres of the main channel and
  the floodplain at C1 to C4, and every 2 m along the centre of the main channel (`input_dx<grid>/probes.csv`).
  Full-width flux lines (`flxy`) are also placed on the columns of sections A and B to check the discharge. Records are
  taken every 5 s from 10 minutes.

## How the roughness is set

The data do not give the roughness of the bed (the roughness n = 0.047 of the reach in the table is a value obtained
from the water surface slope and the whole section, and it includes the drag of the forest). So the two values, n_mc
of the main channel and n_fp of the floodplain, were set by fitting the following two measurements at once.

1. **Share of the discharge on the floodplain in section A upstream of the forest** (measured 0.213): sets the ratio of
   the roughness of the main channel to that of the floodplain outside the forest.
2. **Fall of the water level from C1 to C4** (measured 26.0 mm): sets the magnitude of the resistance of the reach.

After several rounds of computations on the 20 cm and 40 cm grids, **n_mc = 0.051 and n_fp = 0.031** were chosen (on
the 20 cm grid, share 0.215 and fall 25.9 mm). With a uniform roughness, n = 0.050, which fits the fall, gives a share
of 0.149 in section A, which is too small, and the lateral distribution of the discharge outside the forest does
not agree (nuni of the sensitivity).

- **What was fitted and what was not**: the share in section A and the fall from C1 to C4 are fitted results and do not
  check the computation. What checks it are the lateral distribution of velocity and the share of the discharge in
  section B inside the forest, the shape of the lateral distribution of velocity in section A, and the distribution of
  the fall between the gauges.
- **Meaning of the roughness**: 0.051 of the main channel lumps the resistances that the computation does not represent
  (bed forms, secondary flows and so on) and is not the roughness of the bed material itself. 0.031 of the floodplain
  is within the usual range for a surface of soil or short grass.
- **Separation from the drag of the forest**: the reach of the fall (x = 50 to 130 m) includes the forest (60 to
  120 m), so if C_D·a of the forest is smaller than in reality, the roughness of the main channel makes up for the
  shortfall. The sensitivity cases do not reset the roughness (changing C_D also changes the fall).

## Settings of the computation

| Case | Forest | Comparison with the measurements |
|---|---|---|
| veg (base) | forest of cylinders (C_D·a = 0.278 /m) | water levels, velocities of sections A and B |
| noveg | none (roughness as in veg) | no measurements (a comparison to see the effect of the forest) |

The grid is 20 cm, the time step 0.04 s (Courant number up to 0.75), and the computed time 20 minutes. The flow becomes
steady by 15 minutes, and the time mean of the last 5 minutes (15 to 20 minutes) is compared with the measurements (it
differs from the mean of the previous 5 minutes by less than 0.1 mm in water level and 0.001 m/s in velocity). The
settings are `param.txt` (veg) and `param_noveg.txt`, and the drag of the forest is given by `fn_vegdrag1` (the raster
of C_D·a) and `fn_vegtop1` (the top of the layer; 1 m everywhere) in `input_dx20/geoinfo_veg.txt`, to which
`fn_geoinfo` points. The sensitivity cases are in "Sensitivity".

## How to run

```bash
cd examples/floodplain_forest
make              # links to the executable, and the input and settings of all cases (make_init.py)
make run          # computes with the forest (veg) and without it (noveg) on the 20 cm grid
make figs         # figures (Japanese and English) and tables (English)
make sens         # the 7 sensitivity cases ("Sensitivity"; optional)
```

On a computer with 4 threads, one case takes 15 to 17 minutes on the 20 cm grid, 2 minutes on the 40 cm grid and about
2 hours on the 10 cm grid; `make run` (2 cases on the 20 cm grid) takes about 35 minutes, and `make sens` (5 cases on
the 20 cm grid and one each on the 40 cm and 10 cm grids) takes about 3.5 hours.

Results are written to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the
cases whose computation has finished for the figures and tables. `data_ji/` is included in the example, so the original
data need not be fetched.

## Results

The numbers are copied from the tables of `plot_results.py`. The computed values are time means over the last
5 minutes (15 to 20 minutes).

### Water levels

![Water level along the centre of the main channel: computation (with and without the forest) and measurements](figs/levels.svg)

Table 1 Water levels (El. m; computation at the centre of the main channel; the measurements at A and B are
interpolations by the authors)

| Position | x (m) | Measured | veg | noveg | veg − measured (mm) | noveg − measured (mm) |
|---|---|---|---|---|---|---|
| A | 40 | 99.225 | 99.2225 | 99.2162 | −2.5 | −8.8 |
| C1 | 50 | 99.219 | 99.2193 | 99.2130 | +0.3 | −6.0 |
| C2 | 90 | 99.207 | 99.2044 | 99.2021 | −2.6 | −4.9 |
| B | 100 | 99.203 | 99.2011 | 99.1998 | −1.9 | −3.2 |
| C3 | 110 | 99.199 | 99.1980 | 99.1976 | −1.0 | −1.4 |
| C4 | 130 | 99.193 | 99.1935 | 99.1936 | +0.5 | +0.6 |

Table 2 Fall of the water level between the gauges (mm)

| Reach | Measured | veg | noveg |
|---|---|---|---|
| C1 to C2 | 12.0 | 15.0 | 10.9 |
| C2 to C3 | 8.0 | 6.3 | 4.5 |
| C3 to C4 | 6.0 | 4.6 | 4.0 |
| C1 to C4 | 26.0 | 25.9 | 19.4 |

- **The water levels at the gauges agree within 3 mm** (veg). The fall from C1 to C4 is a result of fitting the
  roughness.
- **The distribution of the fall does not agree**: the computed fall is 3.0 mm larger than measured from C1 to C2
  (x = 50 to 90 m), which contains the entrance of the forest, and 1.7 mm and 1.4 mm smaller from C2 to C3 and from C3
  to C4, in the second half of the forest and downstream of it. In the computation, the fall added by the forest
  (veg − noveg) is 4.1 mm from C1 to C2, 1.8 mm from C2 to C3 and 0.6 mm from C3 to C4: it gathers at the entrance of
  the forest, where the flow on the floodplain moves into the main channel ("The flow in plan").
- **Backwater of the forest**: without the forest, the water level at C1 upstream of the forest falls by 6.3 mm, and
  the fall from C1 to C4 becomes 19.4 mm (same roughness; a comparison between computations).
- **The measured water level of section A**, 99.225 m, is 3 mm higher than the 99.222 m extrapolated linearly from the
  levels at C1 and C2, and how it was interpolated cannot be told from the data. The 99.203 m of section B agrees with
  the linear interpolation between C2 and C3.

### Lateral distributions of velocity

![Lateral distributions of the depth-averaged velocity in sections A and B: computation (with and without the forest) and measurements](figs/profiles.svg)

Table 3 Differences of the depth-averaged velocity at the measured verticals (computed − measured, m/s; the
floodplain is the 7 verticals with y < 0, the main channel the 11 with y ≥ 0)

| Section | Case | Floodplain RMSE | Floodplain bias | Main channel RMSE | Main channel bias |
|---|---|---|---|---|---|
| A | veg | 0.029 | +0.020 | 0.045 | +0.004 |
| A | noveg | 0.030 | +0.021 | 0.046 | +0.007 |
| B | veg | 0.102 | +0.101 | 0.048 | +0.000 |
| B | noveg | 0.216 | +0.215 | 0.071 | −0.034 |

- **Section A (20 m upstream of the forest)**: on the floodplain the measurements slow down toward the left bank
  (0.217 m/s at y = −4.05 m), while the computation is nearly uniform at 0.26 to 0.27 m/s and is 0.02 m/s (8 %) larger
  on average. In the main channel the shape differs: the computation gives 0.34 to 0.36 m/s in the middle (y = 1.6 to
  3.5 m), more than the measured 0.30 to 0.32 m/s, and smaller values near the edge of the floodplain (y = 0 to 0.8 m)
  and on the slope of the right bank (y = 4.5 m). The measurements are nearly flat across the main channel. The dip of
  the computation just on the main-channel side of the edge (0.22 m/s at y = 0) comes from the roughness 0.051 of the
  main channel given to the shallow slope, and is absent from the measurements. The velocities in section A hardly
  change with the forest (by 0.005 m/s at most).
- **Section B (in the forest)**: the velocity in the main channel agrees with the measurements on average (bias 0.000),
  but the computation is 0.03 to 0.07 m/s larger on the side of the edge (y = 0 to 1.2 m) and 0.06 to 0.10 m/s smaller
  on the side of the right bank (y = 4.0 to 4.5 m). In the forest on the floodplain (y = −4.05 to −1.05 m) the computed
  0.136 to 0.149 m/s is 3 to 6 times the measured 0.024 to 0.047 m/s.
- In the computation, the forest lowers the velocity on the floodplain in section B from 0.25 m/s to 0.14 m/s and
  raises the velocity in the main channel from 0.27 m/s to 0.31 m/s.

### Distribution of the discharge

Table 4 Discharge of the sections and share on the floodplain (measurements: mid-section integration of the
depth-averaged velocities; computation: the cells of the column of the section and the flux line; the mean velocities
are the discharges divided by the areas)

| Section | Source | Discharge (m³/s) | Floodplain share | Floodplain mean velocity (m/s) | Main channel mean velocity (m/s) |
|---|---|---|---|---|---|
| A | measured | 1.603 (ADCP 1.67) | 0.213 | 0.247 | 0.298 |
| A | authors' table | - | - | 0.24 | 0.30 |
| A | veg | 1.670 | 0.215 | 0.261 | 0.310 |
| A | noveg | 1.670 | 0.211 | 0.262 | 0.314 |
| B | measured | 1.568 (ADCP 1.67) | 0.049 | 0.043 | 0.325 |
| B | authors' table | - | - | 0.04 | 0.33 |
| B | veg | 1.670 | 0.148 | 0.139 | 0.311 |
| B | noveg | 1.670 | 0.262 | 0.248 | 0.269 |

- The share in section A is a fitted value. Without the forest it is 0.211, so the forest hardly changes the
  distribution of the discharge 20 m upstream of it (computation).
- The share on the floodplain in section B is 0.148 in the computation against 0.049 measured. In the computation the
  forest reduces the share from 0.262 to 0.148, by a little over 40 %, whereas the measured share is a fifth of the
  computation without the forest (there is no measurement without the forest).
- The mean velocities of the authors' table agree with the integrals of this example within 0.01 m/s.

### The flow in plan

![Speed at the end of the computation: with and without the forest, and the difference](figs/map.webp)

- In the computation, the velocity at the centre of the floodplain starts to fall about 5 m upstream of the forest,
  drops from 0.27 m/s to 0.15 m/s within 15 m of the entrance of the forest (x = 75 m), and stays nearly constant at
  0.13 to 0.14 m/s in the second half of the forest. With the flow moved from the floodplain, the velocity at the centre
  of the main channel reaches 0.375 m/s 15 m from the entrance of the forest, 14 % more than without the forest.
- Behind the forest the velocity on the floodplain recovers slowly, and 30 m from the downstream end of the forest (the
  downstream end of the computational domain) it is still 8 % smaller than without the forest.
- The computation becomes steady, and the standard deviation of the velocities over the last 5 minutes is 0.0002 m/s
  or less. The large horizontal eddies at the edge of the floodplain (Truong et al. 2024 report eddies up to 15 m long
  with a period of about 45 s in vegetation experiments in the same flume) do not appear in the computation on the
  20 cm grid, nor on the 10 cm grid ("Sensitivity").

### Mismatch of the velocity in the forest

The factor of 3 between the computed and measured velocities in the forest (on the floodplain in section B) cannot be
explained by the range of the estimates of C_D of the cylinders (0.74 to 1.28 in the data). In the forest, apart from
the lateral exchange of momentum, the force of the water surface slope S balances the drag of the forest and the
friction of the bed.

```math
g S = \left( \frac{C_D a}{2} + \frac{g n^2}{h^{4/3}} \right) U^2
```

The computed velocity on the floodplain in section B, 0.139 m/s, agrees with the 0.135 m/s that this equation gives
for the computed slope from C2 to C3, 0.000315, with C_D·a = 0.278 /m, n = 0.031 and h = 0.41 m, so the computed flow
in the forest is set by this balance (the drag is 4.5 times the friction of the bed). To obtain the measured
0.043 m/s with the measured slope from C2 to C3, 0.0004, C_D·a = 4.2 /m (C_D = 15) is needed.

The discharge balance of the measurements also leaves a range. The integrated discharge of the measurements in section
B, 1.568 m³/s, is 0.10 m³/s less than the 1.67 m³/s of the ADCP, and depending on where the missing part flows, the
mean velocity on the floodplain changes as follows (the flow area of the floodplain is 1.78 m²).

Table 5 Mean velocity on the floodplain from the discharge balance of section B, and C_D that fits it with the
measured slope 0.0004

| Assumption | Floodplain mean velocity (m/s) | Fitting C_D |
|---|---|---|
| The floodplain measurements are right (they agree with the ADCP if the main-channel measurements are 6 % low) | 0.043 | 15 |
| The main-channel measurements are 4 % low, like the whole of section A | 0.066 | 6.3 |
| The main-channel measurements are right | 0.100 | 2.6 |

Under every assumption the velocity is lower than the computed 0.139 m/s, and fitting the measured slope and velocity
needs a resistance 2.6 to 15 times that of the estimates of C_D of the cylinders. The following causes are possible,
and this example cannot decide among them.

1. **Resistance of the forest not in the data**: the supports of the cylinders and the state of the bed in the forest
   are not described in the data.
2. **Position of the measurements in the forest**: the number, centre spacing and density of the cylinders in the data
   fit rows 0.3 m apart of 7 cylinders 0.6 m apart in a staggered arrangement (an inference of this example), and the
   velocity verticals on the floodplain are also 0.6 m apart. If the inference is right, all the verticals in the
   forest are at the same position relative to the cylinders, and if they are in the wakes behind cylinders, they
   measure less than the average between the cylinders (the velocity of the computation). The positions of the
   cylinders are not in the data, so this cannot be checked.
3. **Bias of the main-channel measurements**: if the main-channel measurements are low, the velocity on the floodplain
   is larger, as in Table 5.

C_D is kept at 1 from the dimensions of the cylinders, and a computation with C_D·a multiplied by 5 is shown in
"Sensitivity".

## Sensitivity

Table 6 Sensitivity cases (the roughness is as in veg and is not reset)

| Case | What is changed |
|---|---|
| veg_cd074, veg_cd128 | C_D = 0.74 and 1.28 (the smallest and largest estimates of the data) |
| veg_cd5 | C_D·a multiplied by 5, 1.39 /m (a guide to the resistance needed to bring the velocity in the forest close to the measurements) |
| veg_a03 | eddy-viscosity coefficient α = 0.3 (4.4 times the default 0.068; stronger lateral mixing) |
| veg_nuni | uniform roughness n = 0.050 (the value that fits the fall from C1 to C4) |
| veg_dx40, veg_dx10 | 40 cm and 10 cm grids (time step proportional to the grid) |

![Sensitivity: lateral distributions of velocity in sections A and B, and the water level along the centre of the main channel](figs/sens.svg)

Table 7 Results of the sensitivity cases (measured: fall from C1 to C4 26.0 mm, share of the discharge on the floodplain
0.213 in section A and 0.049 in section B, mean velocity on the floodplain in section B 0.043 m/s; the RMSE are of the
depth-averaged velocities at the measured verticals (m/s))

| Case | Fall (mm) | C4 − measured (mm) | Share A | Share B | Floodplain velocity B (m/s) | RMSE A main channel | RMSE B floodplain | RMSE B main channel |
|---|---|---|---|---|---|---|---|---|
| veg | 25.9 | +0.5 | 0.215 | 0.148 | 0.139 | 0.045 | 0.102 | 0.048 |
| noveg | 19.4 | +0.6 | 0.211 | 0.262 | 0.248 | 0.046 | 0.216 | 0.071 |
| veg_cd074 | 24.9 | +0.5 | 0.214 | 0.162 | 0.153 | 0.045 | 0.116 | 0.050 |
| veg_cd128 | 26.7 | +0.4 | 0.215 | 0.136 | 0.129 | 0.044 | 0.091 | 0.047 |
| veg_cd5 | 30.9 | +0.3 | 0.218 | 0.082 | 0.077 | 0.043 | 0.041 | 0.048 |
| veg_a03 | 28.4 | +1.2 | 0.225 | 0.157 | 0.148 | 0.032 | 0.109 | 0.054 |
| veg_nuni | 26.2 | +1.2 | 0.149 | 0.130 | 0.122 | 0.060 | 0.085 | 0.048 |
| veg_dx40 | 25.8 | +0.3 | 0.213 | 0.154 | 0.146 | 0.041 | 0.107 | 0.047 |
| veg_dx10 | 25.8 | +0.5 | 0.214 | 0.146 | 0.138 | 0.048 | 0.101 | 0.053 |

- **Range of C_D**: over the range of the estimates of the data (0.74 to 1.28), the velocity on the floodplain in
  section B is 0.129 to 0.153 m/s and stays at 3 times the measured one. The fall moves by about 1 mm, from 24.9 to
  26.7 mm.
- **C_D·a multiplied by 5**: the velocity on the floodplain in section B becomes 0.077 m/s and the share 0.082, and the
  RMSE on the floodplain falls to 0.041 m/s (measured 0.043 m/s and 0.049). In exchange, the fall becomes 30.9 mm,
  5 mm more than measured, and the water level at C1 upstream of the forest rises by 5.2 mm. The added fall gathers
  from C1 to C2, which contains the entrance of the forest (18.6 mm; measured 12.0 mm), the opposite of the measured
  distribution, whose slope is larger from C2 to C3 in the second half of the forest. The velocity in the main channel
  of section B stays 0.04 to 0.07 m/s above the measurements on the side of the edge (y = 0.4 to 1.6 m).
- **Eddy viscosity (a03)**: with stronger lateral mixing, the lateral distribution in the main channel of section A
  becomes flatter (RMSE 0.045 → 0.032 m/s), and the dip on the main-channel side of the edge becomes smaller. On the
  other hand, more momentum is carried into the forest, so the velocity on the floodplain in section B, 0.148 m/s,
  moves further from the measurements, and the fall grows by 2.5 mm to 28.4 mm.
- **Uniform roughness (nuni)**: the fall, 26.2 mm, fits, but the share on the floodplain in section A is 0.149, smaller
  than the measured 0.213; the velocity on the floodplain of section A is 0.06 m/s smaller on average and that in the
  main channel larger (RMSE in the main channel 0.060 m/s). This is why the roughness is divided between the main
  channel and the floodplain.
- **Grid**: the 40 cm and 20 cm grids differ by 0.006 or less in the shares of the discharge, 0.007 m/s in the velocity
  on the floodplain and 0.1 mm in the fall. The 10 cm and 20 cm grids differ even less: by 0.002 or less in the shares
  of the discharge, 0.001 m/s in the velocity on the floodplain and 0.1 mm in the fall (the velocities at the measured
  verticals differ by 0.01 to 0.02 m/s on the slope of the right bank at y = 4.5 m and by 0.007 m/s or less
  elsewhere). The mismatch of the velocity in the forest does not depend on the fineness of the grid. On the 10 cm
  grid, weak oscillations with a wavelength of about 7 m and a period of about 27 s appear along the edge of the
  floodplain upstream of the forest (standard deviation of the velocity 0.002 m/s at the edge in section A, swings up
  to ±0.006 m/s). There are no oscillations in the forest (section B).

## What this model cannot represent, and the limits of accuracy

- **Velocity in the forest**: with C_D·a set from the dimensions of the cylinders with C_D = 1, the computation gives
  3 times the measured velocity in the forest and 3 times the measured share of the discharge on the floodplain.
  C_D that fits the measured water surface slope and velocity in the forest is 2.6 to 15, and whether this comes from
  resistance not in the data, the position of the measurements or a bias of the main-channel measurements cannot be
  decided in this example ("Mismatch of the velocity in the forest"). In this experiment, the resistance set from the
  dimensions gives a flow through the forest larger than measured.
- **Lateral mixing**: the eddy viscosity of the computation (zero-equation) is set by the friction of the bed and does
  not represent the exchange of momentum by the large horizontal eddies at the edge of the floodplain. A computation
  with stronger mixing (a03 of the sensitivity) brings the shape of the lateral distribution in the main channel of
  section A closer to the measurements, but increases the velocity in the forest and the fall. The large horizontal
  eddies themselves do not appear even when the grid is refined to 10 cm (on the 10 cm grid, only weak oscillations
  with a wavelength of about 7 m and velocity swings up to ±0.006 m/s appear along the edge upstream of the forest).
- **Roughness making up for other resistance**: n = 0.051 of the main channel is fitted to the fall and lumps the
  resistances that the computation does not represent (bed forms, secondary flows, eddies at the edge). If the
  resistance of the forest is too small, it includes that part too (with a larger C_D, the roughness of the main
  channel that fits the fall becomes smaller, and the distribution of the discharge in section A changes too).
- **Depth averaging**: the computation handles only depth-averaged velocities and does not represent the vertical
  distribution of velocity or secondary flows. The measured depth averages fill the parts without measuring points
  near the water surface (10 to 16 cm) and near the bed with the value of the top point and a 1/6 power law.
- **Topography and arrangement of the forest**: the survey has only 8 points in each of sections A and B, and between
  and beyond them the shape is interpolated and shifted. The height and positions of the cylinders are not in the data
  (the staggered arrangement is an inference of this example), and the forest is represented by C_D·a weighted by the
  fraction of the area of each cell.
- **Uncertainty of the measurements**: the integrated discharges of the measurements are 4 to 6 % less than the ADCP,
  and the measured water level of section A disagrees by 3 mm with the extrapolation of the gauges. The differences in
  the distribution of the fall between the gauges (1.4 to 3.0 mm) are 20 to 30 % of the falls of the reaches (6 to
  12 mm).

## Source of the data and conditions of use

The files in `data_ji/` were made by processing the following data.

- Source: Ji, U., Ryu, J., Marini, G. and Maio, M. (2026): Dataset associated to Ji et al. Field-scale Analysis of
  Flow Dynamics and Turbulent Structures in a Compound Channel with Emergent Rigid Floodplain Vegetation. Zenodo,
  doi:10.5281/zenodo.19063367
- Conditions of use: Creative Commons Attribution 4.0 International (CC BY 4.0). The data may be copied, processed and
  redistributed with attribution.
- Processing: the columns used by the example were copied to CSV from 3 sheets of the spreadsheet
  `Hydraulic experimental dataset.xlsx` (hydraulic conditions, survey of the sections, estimates of the drag
  coefficient) and from the sheets of sections A and B (time means of the velocity and turbulence statistics) of
  `Velocity_dataset/Analyzed_data.xlsx` in `Velocity_dataset.rar`. The values are copied as they are in the
  spreadsheets, with only the units written in the column names; no value is changed. The time series of velocity (the
  .dat files in `ADV_filtered/`) are not used. The source and the meaning of the columns are written at the top of each
  file. The content of the paper that the description of the data refers to is not used (the example uses only the
  spreadsheets and the description of the data). The origins of the coordinates of the measuring points ("Experiment and
  data") were inferred by this example from the survey and are not written in the data.
- How to remake them: fetch the two files from the Zenodo record (the doi above), extract `Velocity_dataset.rar` (RAR5)
  (for example `bsdtar -xf Velocity_dataset.rar`), and run `python3 -I extract_ji.py "Hydraulic experimental dataset.xlsx"
  Velocity_dataset/Analyzed_data.xlsx`; the same files are made (openpyxl is needed).

## References

- Truong, S. H., Nguyen, T. V., Ji, U. and Uijttewaal, W. (2024): Flow exchange in vegetated environments:
  integrating experimental insights into practical engineering. *Proceedings of the 9th International Conference on
  Physical Modelling in Coastal Engineering (Coastlab24)*, Extended Abstract. doi:10.59490/coastlab.2024.727
  (an outline of the vegetation experiments in the same flume; the length, period and penetration into the forest of
  the large horizontal eddies)

## Related documents

- [How to set the drag of trees and forests](../../../docs/en/users_guide/vegetation.md) (making C_D·a from stand data, choosing C_D, roughness of the forest floor)
- [Drag of trees and forests in the chapter on geographic information](../../../docs/en/users_guide/geoinfo.md#drag-of-trees-and-forests) (`fn_vegdrag1-3`, `fn_vegtop1-3`)
- [Chapter on boundary conditions](../../../docs/en/users_guide/boundary.md#segment-inflow-list_bound_inflow) (segment inflow, prescribed water level cells)
- [Diffusion term](../../../docs/en/users_guide/diffusion.md) (zero-equation eddy viscosity) and [numerical diffusion by the fluxes on diagonal edges](../../../docs/en/users_guide/diagonal_diffusion.md#41-magnitude----comparison-with-the-eddy-viscosity)
- [Verification case test/vegdrag](../../../test/vegdrag/en/README.md) (checks of the uniform flow with forest drag and of the backwater of a forest strip of finite length)
- [Example tsunami_mangrove](../../tsunami_mangrove/en/README.md) (flume experiment of model mangroves and a tsunami)
- [List of examples](../../README.en.md)
