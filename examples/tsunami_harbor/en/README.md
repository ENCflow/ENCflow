# tsunami_harbor — Flume experiment of a tsunami entering a harbor (Fujii et al. 2009) computed to compare the water levels and velocities in the harbor and the bed changes around the breakwaters with the measurements

English mirror of [examples/tsunami_harbor/README.md](../README.md).

This example computes a flume experiment that measured the flow and the bed changes when a tsunami enters a harbor, and
compares the results with the measurements. Fujii et al. (2009) built a harbor (a model meant for a scale of 1/100) at the
end of a 58 m long, 20 m wide basin, enclosed by a seawall and two breakwaters that are not overtopped, and generated a
tsunami of half a period of a 60 s wave (amplitude 6 cm). On a shelf 0.08 m deep the tsunami becomes a bore, enters
through the harbor mouth, sheds eddies at the breakwater tips and drives a large circulation in the harbor. A fixed-bed
experiment measured the water levels and velocities at 9 points in the harbor, and a movable-bed experiment (run twice),
with sand of median diameter 0.08 mm laid 0.15 m thick over 8 m × 8 m around the harbor, measured the bed changes before
and after the tsunami. The measured data are published as a benchmark problem of the Tsunami Disaster Prevention Research
Portal.

The example gives the water level of the offshore gauge at the boundary and compares the water levels and velocities in
the harbor from a shallow water computation on a 10 cm grid, and the bed changes from bedload (Ashida-Michiue) and
suspended load, with the measurements. The pickup of suspended sand is computed in two ways: with Itakura-Kishi, which is
not calibrated, and with a simple law linear in the excess shear stress, whose coefficient is fitted to the measured
eroded volume. The pickup and settling laws differ from the computation in the paper (5 cm grid; the model of Ikeno et
al. (2009a), which gives the pickup rate by the square of the excess Shields number and evaluates settling with the bottom
concentration of a vertical concentration profile) ("Settings of the computation").

**Summary of the results** (bed changes are values at the survey points, and the measurement is the mean of the two
runs):

- **The water levels and the flow in the harbor agree in shape and come out somewhat small.** The bore arrives 0.5 to
  1 s earlier than measured at all 9 points, the maximum water level is 7.9 cm as the mean of the 9 points (measured
  9.0 cm), and the peaks of the strong flows are 50 to 80 % of the measured ones. The clockwise circulation in the harbor
  is the same as in the photographs and the computation of the paper. A 5 cm grid does not bring them closer to the
  measurement ("Sensitivity").
- **The eroded volume comes close to the measurement with Itakura-Kishi, which is not calibrated.** The eroded volume is
  68.1 L with Itakura-Kishi and 67.0 L with the linear law with the fitted coefficient, against the measured 66.5 L
  (80.6 L and 54.7 L in the two runs). The strip scoured along the inner side of the main breakwater and the area off the
  mouth scoured by the ebb agree in position and depth (the largest difference at a point is 0.4 cm).
- **The scour at the tips does not agree.** The measurement scours deepest around the tip of the main breakwater (4.9
  and 5.4 cm in the two runs) and about 1 cm around the tip of the sub breakwater, but the computation scours the tip of
  the sub breakwater deeper (main 1.4 cm, sub 2.1 to 2.3 cm). On a 5 cm grid the scour gathers into a few deeper cells
  at the ends of the tips, and the value of the sub breakwater compared at the survey points changes to 1.2 cm
  ("Sensitivity").
- **The deposited volume is half the measured one, and the deposition in the middle of the harbor is not
  represented.** The computed deposited volume is 24 to 26 L (measured 50.2 L), and where the measurement deposits about
  1 cm in the middle of the harbor (the centre of the eddy), the computation deposits 0.3 cm or less. In the computation,
  a little over 60 % of the eroded sand is carried out of the mouth by the ebb and settles outside the movable bed
  (outside the surveyed area, so this cannot be checked).
- **Changing the pickup or the settling coefficient, or the grid, does not remove the shortfall of deposition.**
  Doubling the coefficient of the linear law raises the deposited volume to 46.6 L, but the eroded volume becomes 1.8
  times the measured one (123.0 L), and the deposition in the middle of the harbor stays below 40 % of the measured one.
  With the bottom-concentration coefficient of settling at 2, the deposited volume grows only by 10 %. Evaluating the
  coefficient from the vertical profile of concentration as in the paper (with Itakura-Kishi) raises the deposited
  volume from 24.2 L to 30.5 L, closer to the measurement, but lowers the eroded volume from 68.1 L to 54.1 L. On a 5 cm
  grid the deposition in the harbor grows from 22.8 L to 27.8 L (measured 34.7 L), but the deposition in the middle of
  the harbor stays at about 0.2 cm (measured 0.7 cm; "Sensitivity").
- **With the pickup function of van Rijn the volumes come closer to the measurement without calibration.** With the
  settling coefficient from the vertical profile of concentration and the pickup coefficient of the literature, the eroded
  volume is 73.3 L (measured 66.5 L), the deposited volume 41.9 L (measured 50.2 L) and the deposition in the harbor
  34.8 L (measured 34.7 L). The scour at the tips still does not agree and the deposition in the middle of the harbor
  stays thin (0.19 cm; "Sensitivity").
-
  **The deposition at the centre of the eddy approaches the measurement when the saturation correction is added to the secondary-flow transport of the suspended load.**
  Adding the secondary-flow term to the direction of the bedload reduces the over-scour at the tip of the sub breakwater
  (from 2.3 cm to 1.4 cm; measured 1.0 cm), but hardly changes the deposition in the middle of the harbor (0.22 cm).
  Adding the equilibrium secondary-flow transport, which carries the suspended sand towards the inside of the eddy,
  gathers the sand where it was measured, but too much: about 54 L settles on about 1 m² at the centre of the eddy, the
  mean in the middle of the harbor is 2.28 cm (measured 0.73 cm), and the thickest cell, 29 cm, rises above the water
  surface. Adding the saturation correction, with which the secondary flow in sharp bends does not grow in proportion to
  the curvature, brings the mean in the middle of the harbor to 0.85 cm and the deposition in the harbor to 38.4 L
  (measured 34.7 L), and the correlation of the bed change rises to 0.73, the highest of the sensitivity cases. The
  eroded volume grows to 75.8 L (measured 66.5 L), and the scour at the tips does not change. The coefficients stay at
  their defaults, set from other phenomena, and whether this agreement holds for other eddies has not been checked
  ("Sensitivity").

The flow in the harbor and the erosion along the inner side of the main breakwater and off the mouth can be estimated
with the settings of this example. The local scour at the tips is not represented by the depth-averaged model; the base
cases do not represent the deposition at the centre of the eddy either, and the deposited volume comes out half the
measured one. The deposition at the centre of the eddy approaches the measurement in the sensitivity case with the
secondary-flow transport of the suspended load and the saturation correction, but this has been checked with this one
experiment only ("What this model cannot represent, and the limits of accuracy").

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

![Layout of the basin: plan, the gauges and the survey points of the bed change around the harbor, cross-section](figs/setup.svg)

Panel (a) is the plan of the computational domain (from the end of the wavemaker section to the seawall), (b) the gauges
(○) and the survey points of the bed change around the harbor (the colour of a point is the region summed in "Eroded and
deposited volumes and the calibration"), and (c) the cross-section.

- **Basin**: 58 m long, 20 m wide, 1.6 m deep. Beyond the wavemaker section (17.1 m) come a flat part 0.78 m deep
  (8.6 m), a 1/10 slope (2.5 m), a 1/13 slope (6.0 m), a shelf 0.08 m deep (6.0 m) and the movable-bed section (8.0 m),
  ending at the seawall (a reflecting wall) (Fig. 1 of the data description). The guide walls on the north and the south
  are 18 m apart.
- **Harbor**: enclosed by the main breakwater (north) and the sub breakwater (south), both 0.15 m thick, and the seawall;
  the mouth between the two breakwater tips is 1.5 m in the cross-shore direction (panel (b)). The breakwaters and the
  seawall are high enough not to be overtopped by the tsunami.
- **Sand**: median diameter 0.08 mm, 0.15 m thick. The 8 m × 8 m that contain the harbor are the movable bed.
- **Tsunami**: half a period of a 60 s wave with an amplitude of 6 cm is generated.
- **Measurements**: in the fixed-bed experiment, the water level and velocity at the offshore gauge AA3 and the water
  levels and velocities (cross-shore u, alongshore v) at 9 points in the harbor (A04 to H07), every 0.1 s for 240 s. In
  the movable-bed experiment, the water level at the offshore gauge H2 (the same position as AA3) and the bed change
  before and after the tsunami. According to the paper, the bed was surveyed with a laser displacement meter along lines
  0.1 m apart in the alongshore direction (0.05 m near the mouth); the published data are the values at 15 × 15 points
  0.5 m apart. The movable-bed experiment was run twice.
- **Measured values this example uses** (`data_fujii/`; the processing of the original data is in "Source of the data
  and conditions of use"):

  | File | Original file | Contents |
  |---|---|---|
  | `offshore_fixed.csv.gz` | `BC_Unmovabe_AA3.dat` | water level eta (m) and velocity u (m/s) at the offshore AA3 in the fixed-bed experiment |
  | `offshore_movable.csv.gz` | `BC_Movable_H2.dat` | water level eta (m) at the offshore H2 in the movable-bed experiment |
  | `harbor_fixed.csv.gz` | `Unmovable_H.dat`, `Unmovable_UV.dat` | water levels eta_<point> and velocities u_<point>, v_<point> at the 9 points in the harbor |
  | `bedchange.csv` | `Movable_Bedchange_1.xlsx`, `Movable_Bedchange_2.xlsx` | bed changes dz1, dz2 (m) of the two runs |

The judgements made in handling the data are as follows.

- **The velocity at AA3 is not used**: the measured U-AA3 reaches −0.8 m/s (offshore) during the positive wave (water
  level above zero), and agrees in neither direction nor size with the +0.2 m/s expected from the relation η √(g/h) of
  a progressive long wave (panel (c) of the figure in "How the offshore water level is given").
- **End of the H2 record**: H2 is 0 from 236.7 s to the end (240 s). The boundary is given the record without the
  trailing run of zeros, and keeps the last value after it.
- **Missing values and coordinates of the bed change**: the missing values (999.9 and blanks in the original) are 12
  points in run 1 and 22 points in run 2 (in run 2 the whole column 0.5 m from the offshore end of the movable bed is
  missing). The orientation of the rows and columns of the sheets was checked against the position of the deepest erosion
  (at the tip of the main breakwater) in Fig. 2 of the data description. The value compared is the mean of the two runs;
  where one is missing, the other is used.
- **Survey points inside a breakwater**: the grid of survey points falls on the centre lines of the breakwaters, and 19
  points lie inside a breakwater (within 0.075 m of the centre line, not counting the points at the very tips; the × in
  panel (b) of the figure in "Experiment and data"). These points have values too (−0.4 to −1.0 cm along the oblique
  section of the main breakwater), which look like the values of the sand beside the breakwater, but the computation has
  no sand cells there, so they are left out of the eroded and deposited volumes and the other sums for both the
  measurement and the computation (they are drawn in the figures of the bed change). The measured eroded volume at the
  points left out is 8.1 L as the mean of the two runs.

## How the input is made

`make_init.py` writes the input of each grid to `input_dx10/` and `input_dx5/`, and the settings of each case to
`param_<case>.txt` (`param.txt` is the annotated template of mov_ik; the other cases are made by replacing its lines).

- **Coordinates and domain**: the origin is the south guide wall at the end of the wavemaker section; x points onshore
  (towards the seawall) and y north. The domain is x 0 to 31.1 m and y 0 to 18 m, 311 × 180 cells on the 10 cm grid. The
  east edge (seawall) and the north and south edges (guide walls) are walls.
- **Ground elevation**: the cross-section of Fig. 1, with the still water level at elevation 0. The second slope is made
  0.45 m / 6.0 m = 1/13.3 so that it meets the shelf 0.08 m deep of the figure (the figure gives 1/13).
- **Breakwaters**: cells whose centre is within 0.075 m of the centre line are removed with the domain mask (not
  overtopped). The oblique sections are staircases of the grid; `make_init.py` checks that the cells connect to their
  neighbours through edges (no cell touches another only at a corner). They are 271 cells on the 10 cm grid and 869 cells
  on the 5 cm grid.
- **Movable bed**: the cells in x 23.1 to 31.1 m, y 4 to 12 m get a soil depth of 0.15 m (`fn_sd`; the top is at the
  height of the shelf). The other cells are a fixed bed with zero soil depth; they cannot be eroded (sand can settle on
  them).
- **Offshore boundary**: the cells of the column at the west edge are prescribed water level cells (`&list_bound_stage`)
  given the time series of the water level at the offshore gauge (AA3 for the fixed-bed computation, H2 for the
  movable-bed computations). The gauge is 0.4 m onshore of the boundary cells (0.15 s at the long-wave speed); this
  offset is neglected. The oscillations with periods shorter than 1 s in the measured level (the grey lines in the
  figure of "How the offshore water level is given"; amplitudes of a few cm at 55 to 90 s) are close to deep-water waves
  with wavelengths of 1.6 m or less in the 0.78 m depth and do not travel at the right speed in a hydrostatic shallow
  water computation, so the level is given as a 1 s centred moving average (the run without smoothing is the sensitivity
  case fix_raw).
- **Gauges**: the gauge points lie on cell boundaries, so probes are put at the 4 cell centres around each point and
  averaged afterwards with bilinear weights (`input_dx<grid>/probes.csv`). They record every 0.1 s.

## Settings of the computation

| Case | Bed | Bedload | Pickup of suspended sand | Computed time |
|---|---|---|---|---|
| fix | fixed bed | — | — | 0 to 120 s |
| mov_ik | movable bed | Ashida-Michiue | Itakura-Kishi (not calibrated) | 0 to 240 s |
| mov_lin | movable bed | Ashida-Michiue | simple law linear in the excess shear stress (coefficient calibrated) | 0 to 240 s |

The grid is 10 cm, the time step 0.016 s and Manning's roughness coefficient 0.012 (the value of the paper). The flow is
the shallow water computation (hydrostatic) with the default settings of ENCflow. The sediment settings are as follows
(`&list_geomorph` of `param.txt`).

| Quantity | Value | Basis |
|---|---|---|
| Grain size | 0.08 mm | the paper |
| Submerged specific gravity of the sand | 1.65 | default (not given in the paper) |
| Porosity | 0.4 | default (not given in the paper) |
| Critical dimensionless shear stress (bedload, suspended load) | 0.12 | Iwagaki's formula (0.124 for 0.08 mm) |
| Direction of the bedload | bed-slope term (`fluv_slope = 1`) | used together with the default routing along the water discharge; default coefficients |
| Settling velocity | 5.5 mm/s | Rubey's formula (`susp_wf = 0`) |
| Bottom-concentration coefficient of settling β | 1 | default |
| Coefficient of the linear law `susp_esa` (mov_lin) | 0.0038 | fitted to the measured eroded volume ("Eroded and deposited volumes and the calibration") |

**Suspended-load equations**: the suspended load of ENCflow carries the depth-averaged volume concentration C with the
flow and exchanges it with the bed in each cell by the pickup E = w_f C_eq and the settling D = w_f β C (w_f is the
settling velocity; [notes §4](../../../docs/en/users_guide/sediment.md#4-suspended-sediment-f_suspend)). The equilibrium
concentration C_eq of mov_ik is the pickup formula of Itakura-Kishi, which has no coefficient to calibrate. mov_lin uses
C_eq = `susp_esa` (τ*/τ*c − 1) and fits `susp_esa` to the measured eroded volume. The bed change follows from the
balance of bedload and from E − D.

**Differences from the computation in the paper**: the paper (sections 3 and 4 of Fujii et al. 2009) obtains the water
level and velocity from the nonlinear long-wave equations and solves the continuity equation of bedload and the
advection-diffusion equation of suspended sand (the model of Ikeno et al. 2009a).

| Item | Paper | This example |
|---|---|---|
| Grid | 5 cm | 10 cm (5 cm in the sensitivity runs) |
| Roughness | n = 0.012 | the same |
| Bedload | Ashida-Michiue | the same (critical dimensionless shear stress from Iwagaki's formula), with the bed-slope term in its direction |
| Pickup | dimensionless pickup rate proportional to the square of (ψ − ψc), with the effect of the grain size in the coefficient (eq. (5) of the paper; eq. (13) of Ikeno et al. 2009b); the coefficient a was tried at 0.1, 0.15 and 0.2, and 0.15 fits best | E = w_f C_eq, where C_eq is Itakura-Kishi (not calibrated) or a law linear in (τ*/τ*c − 1) (coefficient calibrated) |
| Settling | w C_b, where C_b is the bottom concentration of an exponential vertical profile of concentration | w_f β C (β = 1; β = 2 and the bottom concentration of the paper in sensitivity runs) |
| Horizontal diffusion | diffusion terms in the flow and concentration equations (diffusion coefficient of the tsunami computation 1e-4 m²/s) | none (the diffusion term of the flow is the default 0; no horizontal diffusion of concentration) |

The ratio of the bottom concentration C_b of the paper to the depth-averaged concentration C̄ follows from the exponential
profile as C_b / C̄ = r / (1 − e^(−r)), r = w_f / (0.2 κ u*) (with the vertical diffusion coefficient 0.2 κ u* D, where D
is the total depth); for this sand it is 1.5, 2.1 and 3.6 at friction velocities u* of 0.08, 0.04 and 0.02 m/s. It
strengthens settling where the flow is slow, such as in the harbor. In the two basic cases β is a constant 1 and this effect
is not included. The sensitivity case mov_ik_beta evaluates β with the same formula as the paper (`f_suspbeta = 1`), and
mov_lin_b2 uses β = 2. ENCflow does not have the pickup law of the paper, so the example replaces it with the linear law and
fits the coefficient (the proposal to add the law of the paper is handoff 00bt). The sensitivity case mov_vr_beta combines
the β of the paper's formula with the pickup function of van Rijn (`f_esform = 3`;
[explanation in the sediment chapter](../../../docs/en/users_guide/sediment.md#pickup-in-fast-flows-f_esform--3)).

## How to run

```bash
cd examples/tsunami_harbor
make              # link the executables and build the inputs and settings of all cases (make_init.py)
make run          # compute fix, mov_ik and mov_lin in turn
make figs         # figures (Japanese and English) and tables (English)
make sens         # the 14 sensitivity cases ("Sensitivity"; optional)
```

On a computer with 4 threads, `make run` takes about 35 minutes (fix 5 min, mov_ik 15 min, mov_lin 14 min) and
`make sens` about 5 hours (on the 5 cm grid, fix_dx5 40 min and mov_lin_dx5 1 hour 45 min; the twelve 10 cm
cases 2 hours 35 minutes). The results are written to `result_<case>/` and the screen output to `Screen_<case>.log`.
`plot_results.py` uses only the cases whose computation has finished for the figures and tables. The warning
`geomorph: fluvial supply limiter (soil depth) fired in … cell-updates` at the end of the movable-bed cases counts the
cell updates in which the bedload outflow from sand thinly deposited on the fixed bed outside the movable bed was held to
the thickness of that sand; the volume of sand is conserved
(["Output and monitoring" in the chapter on sediment and bed change](../../../docs/en/users_guide/geomorph.md#output-and-monitoring)).

## Results

### How the offshore water level is given

![Water level at the offshore gauge, the values given at the boundary, and the velocity at AA3](figs/offshore.webp)

The water level at the offshore gauge (grey in panels (a) and (b)) reaches the crest of the positive wave around 29 s;
a sharp peak returns around 52 s, and oscillations with periods shorter than 1 s ride on it from 55 to 90 s. The sharp
peak is the bore reflected at the harbor and the seawall (it matches the time of a long wave travelling to the end of the
shelf and back, about 40 s). The boundary is given the 1 s centred moving average (black), and the computed water level at
the position of the gauge (blue dashed) follows it. The two experiments have the same shape of water level, but it is
higher in the movable-bed experiment (H2): as 1 s moving averages, the crest of the positive wave is 6.2 cm (5.3 cm at
AA3 of the fixed-bed experiment) and the reflected peak 9.5 cm (7.1 cm). The movable-bed computations are given H2, so the
flow in the harbor is stronger than in the fixed-bed computation. Panel (c) is the measured velocity at AA3; it reaches
−0.8 m/s (offshore) during the positive wave (15 to 40 s). It agrees in neither direction nor size with the roughly
+0.2 m/s expected from the relation η √(g/h) of a progressive long wave (red dashed); the cause has not been checked, and
the example does not use it.

### Water levels and velocities in the harbor

![Water levels and velocities at the 9 points in the harbor: measurement and the fixed-bed computation](figs/gauges.webp)

Table 1 Water levels and velocities at the 9 points in the harbor (fixed-bed experiment and fix; 25 to 100 s; the
measured maximum level is that of the 1 s moving average)

| Point | Max. water level, measured (cm) | computed (cm) | RMSE level (cm) | RMSE u (m/s) | RMSE v (m/s) |
|---|---|---|---|---|---|
| A04 | 10.2 | 9.1 | 1.13 | 0.064 | 0.086 |
| A07 | 8.4 | 7.2 | 0.96 | 0.049 | 0.102 |
| A12 | 9.8 | 8.5 | 0.99 | 0.063 | 0.135 |
| A15 | 10.9 | 8.8 | 1.18 | 0.078 | 0.067 |
| D04 | 9.2 | 7.6 | 1.09 | 0.148 | 0.092 |
| D07 | 4.8 | 4.8 | 0.89 | 0.182 | 0.163 |
| D12 | 7.4 | 7.6 | 0.77 | 0.104 | 0.089 |
| D15 | 10.7 | 8.5 | 1.18 | 0.074 | 0.059 |
| H07 | 9.3 | 8.7 | 1.16 | 0.161 | 0.163 |
| Mean | 9.0 | 7.9 | 1.04 | 0.103 | 0.106 |

- **Water level**: the bore arrives 0.5 to 1 s earlier than measured at all 9 points; the rise after it and the fall after
  60 s agree well. The maximum level is 1.1 cm (a little over 10 %) lower as the mean of the 9 points, and lower at all
  points but D07 and D12. D07, near the centre of the eddy, has a low water level, and its value (4.8 cm) is the same in the
  measurement and the computation.
- **Velocity**: the shapes of the time variation agree (southward flow in column A at the back of the harbor, onshore flow
  at D04 inside the main breakwater), but the peaks of the strong flows are weaker (against the 1 s moving average of the
  measurement, u at D04 is 0.64 m/s against 1.10, v at A12 −0.37 m/s against −0.67, u at D12 −0.43 m/s against −0.65).
  The computation in the paper also gives about half the measured value for the sudden rise of the velocity at the mouth.
  At D07, near the centre of the eddy, the way the direction of the flow changes from 45 to 60 s differs from the
  measurement (a small shift of the centre changes the direction).

### Flow around the harbor

![Distribution of the velocity around the harbor on the fixed bed (30, 40 and 50 s)](figs/flow.webp)

The bore reaches the mouth at 30 s and separates at the tip of the main breakwater to form an eddy. At 40 s the flow that
entered through the mouth advances along the inner side of the main breakwater, and at 50 s a large clockwise circulation
forms in the harbor (the centre of the eddy is near x 29 m, y 8.3 m). This is the same flow as in the photographs and the
computation of the paper (the eddy at the tip, the clockwise circulation in the harbor, and the outflow through the mouth
with the following ebb). Arrows are drawn only where the speed is 0.02 m/s or more.

### Bed change

![Bed change: the two measured runs and the computations with the two pickup laws](figs/bedchange.webp)

The two panels on the left are the measurements (points 0.5 m apart; the points inside the breakwaters are also drawn),
and the two on the right are the computations (10 cm cells; the sand still in suspension at the end is settled in place
and added). The bed changes of the two pickup laws have almost the same shape. The numbers are values at the survey
points.

- **Where they agree**: the strip scoured along the inner side of the main breakwater by the flow entering through the
  mouth (x 26 to 28 m, y 8 to 9.5 m) and the area scoured by the outflow through the mouth with the ebb (x 23.6 to 25 m,
  y 6 to 7 m) agree in position and depth (at the deepest point, 1.0 to 1.2 cm in the strip and 0.8 to 0.9 cm off the
  mouth), and the largest difference at a point is 0.4 cm.
- **Scour at the tips**: the measurement is deepest around the tip of the main breakwater (4.9 and 5.4 cm in the two
  runs at the points within 0.75 m of the tip) and about 1 cm (0.8 and 1.2 cm) around the tip of the sub breakwater. The
  computation scours the tip of the sub breakwater deeper (main 1.4 cm, sub 2.1 to 2.3 cm): the tip of the main
  breakwater is too shallow and that of the sub breakwater too deep.
- **Deposition in the middle of the harbor**: the measurement deposits about 1 cm (0.3 to 1.2 cm) in the middle of the
  harbor (x 28.1 to 29.6 m, y 8 to 9 m; the centre of the eddy), but the computation only spreads a layer of 0.3 cm or less
  over the harbor, with −0.3 to 0.3 cm at the points in the middle of the harbor.
- **Deposition outside the main breakwater**: the measurement deposits up to 0.6 cm outside the main breakwater
  (north-west; x 23.6 to 25.6 m, y 10 to 11.5 m), but the computation scours up to about 0.1 cm there.

![Bed change including the area outside the movable bed (colours saturate at ± 3 mm)](figs/bedchange_wide.webp)

With the colours saturated at ± 3 mm, the destination of the sand eroded in the computation becomes visible (the movable
bed is inside the green dashed line). Summed over the cells, of the sand eroded from the movable bed (77 to 80 L in bulk),
about a third (27 to 29 L) settles in the movable bed, and a little over 60 % (48 to 53 L) settles on the fixed bed outside
the movable bed in layers 2 mm thick or less. Most of it (45 to 49 L) is sand carried out of the mouth by the ebb that
settled on the shelf at x 15 to 23 m. The bed of the experiment was surveyed only over the movable bed, so this export
cannot be compared with the measurement.

### Suspended sand concentration

![Volume concentration of suspended sand (40, 50 and 60 s)](figs/concentration.webp)

Pickup starts at 30 s when the bore reaches the mouth, and at 40 s the sand picked up by the eddy at the tip of the main
breakwater enters the harbor as a spiral. At 50 s it spreads over the whole clockwise circulation in the harbor (the
volume concentration is at most 1.4 to 1.6 %), and from 60 s it is carried outside the movable bed by the outflow through
the mouth with the ebb. The suspended sand is largest around 70 s (58 to 63 L in bulk, about three quarters of the eroded
sand); the deposition in the harbor grows over 60 to 110 s and that outside the movable bed over 80 to 160 s. The
concentration at the centre of the circulation is lower than around it, and the two cases have no flow that gathers sand
to the centre (the sensitivity cases with it added are mov_lin_ssec and mov_lin_ssec_sat in "Sensitivity").

### Eroded and deposited volumes and the calibration

![Eroded and deposited volumes by region, and the coefficient of the linear law against the eroded and deposited volumes](figs/volumes.svg)

Table 2 Volumes of the bed change (summed at the survey points, without the 19 points inside the breakwaters;
L = 0.001 m³, bulk; the regions are those of panel (b) of the figure in "Experiment and data")

| Case | Erosion outside | inside | tips | total | Deposition outside | inside | tips | total |
|---|---|---|---|---|---|---|---|---|
| measured run 1 | 27.5 | 24.5 | 28.6 | 80.6 | 18.9 | 37.6 | 1.3 | 57.9 |
| measured run 2 | 10.1 | 20.4 | 24.2 | 54.7 | 12.4 | 32.8 | 1.0 | 46.3 |
| measured (mean of 2) | 19.0 | 21.7 | 25.8 | 66.5 | 15.0 | 34.7 | 0.6 | 50.2 |
| mov_ik | 20.8 | 24.8 | 22.4 | 68.1 | 3.2 | 20.5 | 0.6 | 24.2 |
| mov_lin | 17.6 | 26.7 | 22.7 | 67.0 | 3.0 | 22.8 | 0.4 | 26.2 |

Table 3 Indicators of the bed change at the survey points (the correlation and the RMSE are against the mean of the two
measured runs) and the destination of the computed sand (summed over the cells)

| Case | Max erosion (cm) | Max deposition (cm) | Correlation | RMSE (cm) | In suspension at the end (L) | Deposited outside the movable bed (L) |
|---|---|---|---|---|---|---|
| measured run 1 | -4.89 | 1.27 | — | — | — | — |
| measured run 2 | -5.37 | 1.08 | — | — | — | — |
| measured (mean of 2) | -3.72 | 1.18 | — | — | — | — |
| mov_ik | -2.11 | 0.32 | 0.66 | 0.35 | 0.8 | 52.6 |
| mov_lin | -2.31 | 0.33 | 0.66 | 0.35 | 0.6 | 48.0 |

The computed value at a survey point is the mean of the four cells around it, and the eroded and deposited volumes are the
sums of the negative and positive values at the survey points times 0.25 m² (the square of the point spacing), in bulk.
The regions are inside the harbor (enclosed by the centre lines of the two breakwaters, the seawall and the mouth), the
tips (within 1 m of the two tips, excluding the inside of the harbor) and outside (the rest); they are not the five
regions of Fig. 7 of the paper (the paper does not give the boundaries of the regions in numbers). The maximum erosion of
the measured mean is shallower than that of each run because the deepest point differs between the two runs.

- **Eroded volume**: 68.1 L with Itakura-Kishi, which is not calibrated, and 67.0 L with the linear law with the fitted
  coefficient, close to the measurement (66.5 L as the mean of the two runs). By region, the computation gives 3 to 5 L
  more inside the harbor and 3 L less at the tips. The two measured runs differ, 80.6 L and 54.7 L, mainly outside the
  harbor (27.5 L and 10.1 L).
- **Deposited volume**: the computation gives 24 to 26 L, half the measurement (50.2 L). It is less both inside the
  harbor (measured 34.7 L, computed 21 to 23 L) and outside it (15.0 L and 3 L), and in the computation a little over 60 %
  of the eroded sand is carried outside the movable bed (the deposition outside the movable bed in Table 3).
- **Correlation**: the correlation coefficient of the bed change at the survey points is 0.66 for both laws. Where they
  agree (the erosion along the inner side of the main breakwater and off the mouth) and where they do not (the depth at
  the tips, the deposition in the middle of the harbor) are as in "Bed change".
- **Calibration of the coefficient**: panel (b) of the figure is the coefficient `susp_esa` of the linear law against
  the eroded and deposited volumes (half and double are the sensitivity cases mov_lin_half and mov_lin_dbl). The eroded
  volume grows with the coefficient to the power of 0.8 to 0.9 (37.5 L at half, 123.0 L at double); 0.0038 is the value
  that matches the measured eroded volume, found from this relation and rounded to two digits (the procedure is in
  developer.md §181.4). The deposited volume also grows with the coefficient (15.3 L at half, 46.6 L at double), but
  when it approaches the measurement (50.2 L) at double, the eroded volume is 1.8 times the measured one: one
  coefficient cannot fit the eroded and the deposited volumes at the same time.

## Sensitivity

`make sens` computes 14 cases with changed settings. The values are copied from the tables of `plot_results.py`.

| Case | What is changed |
|---|---|
| `fix_raw` | fixed bed; the offshore water level is given without smoothing |
| `fix_corner` | fixed bed; the passage-width adjustment with the corner rule for walls (`f_opening_dynamic = 4` in `&list_enc`; the default is 3) |
| `fix_dx5` | fixed bed; 5 cm grid (time step 0.008 s) |
| `mov_bl` | movable bed; bedload only (suspended load not computed) |
| `mov_ik_nobl` | movable bed; suspended load (Itakura-Kishi) only (bedload not computed) |
| `mov_ik_beta` | the bottom-concentration coefficient of settling β of mov_ik evaluated from the same vertical profile of concentration as in the paper (`f_suspbeta = 1`) |
| `mov_vr_beta` | mov_ik_beta with the pickup function of van Rijn (`f_esform = 3`; the coefficient is the default 3.3e-4 and the critical dimensionless shear stress is 0.12, the same as for the bedload) |
| `mov_lin_half`, `mov_lin_dbl` | the coefficient `susp_esa` of mov_lin halved and doubled |
| `mov_lin_b2` | the bottom-concentration coefficient of settling β of mov_lin set to 2 |
| `mov_lin_sec` | mov_lin with the equilibrium secondary-flow term added to the bedload direction (`f_secflow = 1`) |
| `mov_lin_ssec` | mov_lin with the secondary-flow transport of the suspended load (`susp_secflow = 1`) |
| `mov_lin_ssec_sat` | mov_lin_ssec with the correction for the saturation of the secondary flow in sharp bends (`sec_sat = 1`) |
| `mov_lin_dx5` | mov_lin on a 5 cm grid (time step 0.008 s) |

![Water level at the 9 points in the harbor: the measurement and the fixed-bed sensitivity cases](figs/gauges_sens.webp)

Table 4 Sensitivity of the fixed bed (mean of the 9 points in the harbor; the measured maximum water level is the 1 s
moving average; the RMSE is over 25 to 100 s, except the last column over 90 to 120 s)

| Case | Max water level (cm) | RMSE water level (cm) | RMSE u (m/s) | RMSE v (m/s) | RMSE water level 90 to 120 s (cm) |
|---|---|---|---|---|---|
| measured | 9.0 | — | — | — | — |
| fix | 7.9 | 1.04 | 0.103 | 0.106 | 0.58 |
| fix_raw | 8.0 | 1.05 | 0.102 | 0.106 | 1.28 |
| fix_corner | 7.3 | 1.13 | 0.105 | 0.106 | 0.60 |
| fix_dx5 | 7.5 | 1.13 | 0.107 | 0.116 | 0.59 |

- **Smoothing the offshore water level** (fix_raw): the comparison over 25 to 100 s hardly changes when the water level
  is given without smoothing. After 90 s, bumps of 2 to 3 cm that the measured water level in the harbor does not have
  appear at the 9 points, and the RMSE of the water level over 90 to 120 s grows from 0.58 cm to 1.28 cm. They come from
  the oscillations with periods shorter than 1 s at the offshore gauge over 55 to 90 s, which reach the harbor in the
  computation (a shallow water computation does not represent the dispersion and breaking of short-period waves). This is
  why the boundary is given the 1 s moving average.
- **Grid** (fix_dx5): a 5 cm grid does not bring the computation closer to the measurement. The peaks of the strong
  flows become 5 to 7 % stronger (u at D04 from 0.64 to 0.68 m/s; measured 1.10 m/s), and the maximum level at D07, near
  the centre of the eddy, drops from 4.8 cm to 3.8 cm (measured 4.8 cm). The maximum level as the mean of the 9 points is
  7.5 cm (7.9 cm on the 10 cm grid) and the RMSE of the water level 1.13 cm (1.04 cm); the arrival of the bore hardly
  changes (within 0.2 s). The differences of the water levels and the flow in the harbor from the measurement are not
  explained by the grid spacing.
- **Corner rule for walls** (fix_corner): it moves the computation away from the measurement. Less water rounds the
  corners of the two breakwater tips at the mouth into the harbor, and the maximum level drops by 0.3 to 0.8 cm at all 9
  points (mean 7.3 cm; measured 9.0 cm). The peaks of the strong flows hardly change (u at D04 from 0.64 to 0.63 m/s, v
  at A12 from −0.37 to −0.41 m/s, u at D12 unchanged at −0.43 m/s). This setting brings the steady flow through an
  opening in a wall close to the fine-grid solution
  ([Passage width](../../../docs/en/users_guide/passage_width.md#corner-rule) §5.4), but here it only lowers the level in
  the same direction as the 5 cm grid does; it does not explain why the level is lower than the measured one.

![Bed change of the movable-bed sensitivity cases](figs/bedchange_sens.webp)

Table 5 Sensitivity of the movable bed (summed at the survey points, without the 19 points inside the breakwaters; L,
bulk; the deposition outside the movable bed is summed over the cells)

| Case | Eroded (L) | Deposited (L) | Deposited inside the harbor (L) | Max erosion (cm) | Max deposition (cm) | Middle of the harbor (cm) | Correlation | Deposited outside the movable bed (L) |
|---|---|---|---|---|---|---|---|---|
| measured (mean of 2) | 66.5 | 50.2 | 34.7 | -3.72 | 1.18 | 0.73 | — | — |
| mov_ik | 68.1 | 24.2 | 20.5 | -2.11 | 0.32 | 0.13 | 0.66 | 52.6 |
| mov_lin | 67.0 | 26.2 | 22.8 | -2.31 | 0.33 | 0.16 | 0.66 | 48.0 |
| mov_bl | 9.4 | 6.1 | 5.0 | -1.06 | 0.46 | 0.02 | 0.32 | 1.9 |
| mov_ik_nobl | 62.9 | 22.5 | 19.1 | -1.20 | 0.32 | 0.11 | 0.65 | 50.7 |
| mov_ik_beta | 54.1 | 30.5 | 24.2 | -1.65 | 0.44 | 0.13 | 0.64 | 31.7 |
| mov_vr_beta | 73.3 | 41.9 | 34.8 | -2.19 | 0.59 | 0.19 | 0.67 | 40.5 |
| mov_lin_half | 37.5 | 15.3 | 13.3 | -1.68 | 0.19 | 0.09 | 0.63 | 25.2 |
| mov_lin_dbl | 123.0 | 46.6 | 40.6 | -3.62 | 0.64 | 0.27 | 0.65 | 91.5 |
| mov_lin_b2 | 58.2 | 28.9 | 24.6 | -2.22 | 0.35 | 0.17 | 0.65 | 35.4 |
| mov_lin_sec | 65.3 | 28.6 | 25.0 | -1.72 | 0.33 | 0.22 | 0.70 | 47.3 |
| mov_lin_ssec | 93.6 | 75.2 | 70.3 | -2.13 | 14.18 | 2.28 | 0.44 | 42.4 |
| mov_lin_ssec_sat | 75.8 | 41.5 | 38.4 | -2.29 | 1.64 | 0.85 | 0.73 | 45.6 |
| mov_lin_dx5 | 65.9 | 31.9 | 27.8 | -1.48 | 0.41 | 0.19 | 0.70 | 50.0 |

The values at a tip are the deepest values at the survey points within 0.75 m of the tip. "Middle of the harbor" is the
mean bed change of the 12 points around the centre of the eddy (x 28.1 to 29.6 m, y 8 to 9 m).

- **Bedload and suspended load** (mov_bl, mov_ik_nobl): most of the eroded volume is due to suspended load: 62.9 L with
  suspended load only and 9.4 L with bedload only. Bedload, though small in volume, scours the tip of the sub breakwater.
  That tip is scoured 1.1 cm with suspended load only (measured 1.0 cm), 1.1 cm with bedload only and 2.1 cm with both
  (mov_ik): the over-scour of the computation appears when the bedload law (Ashida-Michiue) is added. The tip of the main
  breakwater is 1.4 cm or less in all three (measured 3.7 cm).
- **Pickup coefficient** (mov_lin_half, mov_lin_dbl): the eroded and deposited volumes are as in the calibration of the
  coefficient in "Eroded and deposited volumes and the calibration". Changing the coefficient hardly changes the pattern
  of the bed change (correlation 0.63 to 0.66); at double, the tip of the main breakwater deepens to 2.4 cm, but the tip
  of the sub breakwater also reaches 3.6 cm. The deposition in the middle of the harbor is 0.27 cm even at double (a little
  under 40 % of the measurement).
- **Bottom-concentration coefficient of settling** (mov_lin_b2): with β = 2, the picked-up sand settles back more readily
  where it was picked up; the eroded volume decreases by a little over 10 % (58.2 L) and the deposited volume increases by
  10 % (28.9 L). The sand carried outside the movable bed decreases from 48.0 L to 35.4 L, but the deposition in the
  middle of the harbor hardly changes (0.17 cm; mov_lin 0.16 cm). Strengthening settling uniformly does not represent the
  deposition at the centre of the eddy.
- **Settling coefficient from the vertical profile of concentration** (mov_ik_beta; the figure below): when β is evaluated
  in every cell from the friction velocity (`f_suspbeta = 1`;
  [explanation in the sediment chapter](../../../docs/en/users_guide/sediment.md#settling-coefficient-and-the-vertical-concentration-profile-f_suspbeta)),
  the sand settles faster the slower the flow. The deposited volume grows from the 24.2 L of mov_ik to 30.5 L and that in
  the harbor from 20.5 L to 24.2 L, closer to the measurement (50.2 L and 34.7 L), and the sand carried outside the
  movable bed decreases from 52.6 L to 31.7 L. The eroded volume, on the other hand, decreases from 68.1 L to 54.1 L and
  moves away from the measurement (66.5 L; it is about the 54.7 L of the smaller of the two runs). The over-scour at the
  tip of the sub breakwater falls from 2.1 cm to 1.7 cm (measured 1.0 cm), but the tip of the main breakwater (1.4 cm and
  1.3 cm; measured 3.7 cm) and the deposition in the middle of the harbor (0.13 cm) hardly change. The RMSE of the bed
  change stays at 0.35 cm, and the correlation falls from 0.66 to 0.64 (from 0.72 to 0.66 for the points in the harbor
  only). Using the settling law of the paper explains only part of the missing deposition; the deposition at the centre of
  the eddy needs the secondary flow of the second figure.
- **Pickup function of van Rijn** (mov_vr_beta; the figure below): replacing the pickup law of mov_ik_beta by one made
  from experiments in fast flows (`f_esform = 3`) raises the eroded volume from 54.1 L to 73.3 L (measured 66.5 L), the
  deposited volume from 30.5 L to 41.9 L (50.2 L) and the deposition in the harbor from 24.2 L to 34.8 L (34.7 L). The
  coefficient is that of the literature and is not fitted to this experiment. This case and mov_lin_ssec_sat, which adds
  the secondary-flow terms, are the only ones with both the eroded and the deposited volumes within 20 % of the
  measurement. Some disagreements remain. The tip of the sub breakwater deepens from 1.7 cm to 2.2 cm, away from the
  measurement (1.0 cm), the tip of the main breakwater deepens only from 1.3 cm to 1.8 cm (measured 3.7 cm), and the
  middle of the harbor rises only from 0.13 cm to 0.19 cm (0.73 cm). The correlation (0.67) and the RMSE (0.35 cm) are
  almost the same as those of mov_ik. The grain size of 0.08 mm is in the range of fine sand in which the original paper shows
  that this function gives about half the measured pickup, so the agreement of the volumes alone does not show that the
  function is right.
- **Grid** (mov_lin_dx5): a 5 cm grid changes the eroded volume (65.9 L; 67.0 L on the 10 cm grid, measured 66.5 L)
  and the pattern of the bed change (correlation 0.70; 0.66 on the 10 cm grid) only a little, so the coefficient of the
  linear law fitted on the 10 cm grid serves as it is. The deposition in the harbor grows to 27.8 L (22.8 L), but the
  deposition in the middle of the harbor is 0.19 cm (0.16 cm): a finer grid does not represent the deposition at the
  centre of the eddy. The scour at the tips gathers into a few deeper cells at the ends of the tips (as the deepest cell
  value within 0.75 m of the tip, main 3.0 cm and sub 3.7 cm; 2.6 and 2.5 cm on the 10 cm grid). These holes are narrower
  than the spacing of the survey points (0.5 m), so the values at the survey points do not become deeper: 1.5 cm for the
  main breakwater (1.4 cm on the 10 cm grid) and 1.2 cm for the sub breakwater (2.3 cm). The point at the end of the tip
  of the sub breakwater turns from 2.3 cm of scour to 0.30 cm of deposition (measured: 0.03 cm of deposition). The deepest
  measured point (in the mouth, 0.5 m from the tip of the main breakwater; 3.7 cm) is still only
  1.5 cm on the 5 cm grid.

![Sensitivity to the settling coefficient and the pickup law: the measured mean and the bed change of mov_ik, mov_ik_beta and mov_vr_beta (the dashed frame encloses the 12 points of "Middle of the harbor")](figs/bedchange_beta.webp)

![Sensitivity to the secondary-flow terms: the measured mean and the bed change of mov_lin, mov_lin_sec, mov_lin_ssec and mov_lin_ssec_sat (the dashed frame encloses the 12 points of "Middle of the harbor")](figs/bedchange_sec.webp)

- **Secondary-flow term of the bedload direction** (mov_lin_sec): adding the equilibrium secondary-flow term (`f_secflow = 1`)
  to the direction of the bedload (the base cases already include the bed-slope term) makes the scour at the tip of the
  sub breakwater shallower, from 2.3 cm to 1.4 cm (measured 1.0 cm), and that at the tip of the main breakwater slightly
  deeper, from 1.4 cm to 1.7 cm (the deepest values at the survey points within 0.75 m of the tip; measured 4.9 and 5.4
  cm in the two runs). At the sub breakwater, however, the scour moves more than it decreases: in the cells, 1.6 cm is
  deposited in the one cell at the end of the tip, and the deepest cell moves about 0.4 m away from the tip towards the
  mouth, with its depth changing only from 2.5 cm to 2.2 cm. The correlation of the bed change rises from 0.66 to 0.70,
  and the eroded (65.3 L) and deposited (28.6 L) volumes change little. Most of the sand carried into the harbor is
  suspended load (the deposition in the harbor of mov_bl, bedload only, is 5.0 L), so the deposition in the middle of
  the harbor hardly grows: 0.22 cm (mov_lin 0.16 cm).
- **Secondary-flow transport of the suspended load** (mov_lin_ssec): when the suspended sand is carried towards the
  inside of the eddy in addition to the depth-averaged velocity (`susp_secflow = 1` with the default coefficients;
  [supplement of the sediment chapter](../../../docs/en/users_guide/sediment.md#secondary-flow-transport-of-suspended-sediment-susp_secflow)),
  the sand suspended in the harbor gathers at the centre of the eddy over 40 to 80 s and settles where the measurement
  deposits (the dashed frame). But too much gathers: about 54 L settles on about 1 m² at the centre of the eddy, the mean
  in the middle of the harbor is 2.28 cm (measured 0.73 cm), the largest value at a survey point is 14.2 cm, and the
  thickest cell is 29 cm (more than the initial depth of 8 cm, so it rises above the water surface). Elsewhere in the
  harbor, the picked-up sand is carried to the centre instead of settling back where it was picked up, so the bed is
  scoured 0.1 to 0.4 cm deeper than in mov_lin; the eroded volume grows to 93.6 L and the correlation drops to 0.44.
  The streamlines in the eddy are strongly curved: the ratio of the secondary flow r = N* h κ reaches the upper limit 1.0
  (the default of `sec_rmax`) in a third of the cells of the harbor at 50 to 60 s, and the suspended sand moves towards the
  centre at about a third of the flow speed (median 0.13 to 0.15 m/s). r = N* h κ is an equilibrium relation for gently curved
  flows, so it may overestimate the secondary flow in this eddy. A closed eddy keeps gathering sand towards its centre,
  and the horizontal diffusion of the concentration is not computed, so the volume concentration in a few cells at the
  centre rises to 0.8 at 60 s (the maximum of mov_lin is 0.016; the model of suspended load assumes a dilute
  concentration), and at the end of the run a warning reports that the volume concentration exceeded 0.1 (the
  maximum in the warning is 0.96 at 58 s).
- **Correction for the saturation of the secondary flow** (mov_lin_ssec_sat): mov_lin_ssec with the correction for the
  saturation, with which the secondary flow in sharp bends does not grow in proportion to the curvature (`sec_sat = 1`;
  Blanckaert and de Vriend 2010;
  [supplement of the sediment chapter](../../../docs/en/users_guide/sediment.md#direction-of-transport-bend-correction)).
  At 50 to 60 s the eddy in the harbor is a sharp bend with a median bend parameter β of 1.4 to 1.5; the correction
  weakens the median r to about a fifth (the cells that reach the upper limit 1.0 are 4 to 7 % of the cells of the
  harbor), and the median speed at which the suspended sand moves towards the centre becomes about 0.03 m/s. The sand
  settles around the centre of the eddy over 60 to 100 s: the mean in the middle of the harbor is 0.85 cm (measured
  0.73 cm), the largest deposition at a survey point 1.64 cm (measured 1.18 cm), and the deposition in the harbor 38.4 L
  (measured 34.7 L). Compared at the survey points in the harbor only, the correlation of the bed change is 0.90 (mov_lin
  0.73) and the RMSE 0.25 cm (0.31 cm). The maximum volume concentration is 0.066 in the 10 s outputs (70 s) and stays
  below 0.1 throughout the computation. On the other hand, the erosion in the harbor grows from 26.7 L to 33.6 L
  (measured 21.7 L; the picked-up sand is carried to the centre instead of settling back), and the eroded volume becomes
  75.8 L (measured 66.5 L). The scour at the tips and the sand carried outside the movable bed (45.6 L) hardly differ
  from mov_lin. The coefficients ($`N_*`$ = 7.0, $`c_k`$ = 0.2, the correction curve) are the defaults, set from flows in
  curved channels and the concentration profile of Fujii et al. (2009), and are not fitted to this experiment. The
  agreement has been checked with the one eddy of this experiment only, and the base cases (mov_ik, mov_lin) do not
  include the secondary-flow terms.

## What this model cannot represent, and the limits of accuracy

- **Deposition at the centre of the eddy in the harbor**: the measurement shows about 1 cm of deposition in the middle
  of the harbor (near x 29 m, y 8 m; the centre of the eddy), but the computed deposition in the harbor is at most about
  0.3 cm at the survey points and spreads thinly towards the seawall. The computation in the paper also underestimates
  the deposition at the centre of the harbor and names as the cause that the secondary flow towards the centre of the eddy
  (Sakakiyama et al. 2008) is not considered. A depth-averaged model of shallow water flow and suspended load does not
  represent the flow towards the centre at the bottom of an eddy (the same secondary flow that gathers tea leaves at the
  centre of the bottom of a cup), so ENCflow shows the same tendency. Adding the secondary-flow transport of the
  suspended load (`susp_secflow`), which represents this flow with an equilibrium relation, gathers the sand where it was
  measured, but too much, up to above the water surface (mov_lin_ssec in "Sensitivity"). Adding also the correction for
  the saturation of the secondary flow in sharp bends (`sec_sat`) brings the deposition in the middle of the harbor close
  to the measurement (mov_lin_ssec_sat). This has been checked with this one experiment only, and neither the lag with
  which the secondary flow grows after the eddy forms nor the non-equilibrium of the vertical profile of the
  concentration is included.
- **Local scour at the tips**: the measurement scours about 5 cm around the tip of the main breakwater (−4.9 and −5.4
  cm in the two runs) and about 1 cm around the tip of the sub breakwater, but the computation scours the two tips
  about equally (as the deepest cell value within 0.75 m of the tip, main 2.4 to 2.6 cm and sub 2.2 to 2.5 cm; the
  range of the two pickup laws). The tip of the main breakwater is too shallow and that of the sub breakwater too
  deep. On the 10 cm grid, the over-scour at the tip of the sub breakwater appears when the bedload law is added, and
  adding the secondary-flow term to the direction of the bedload (the sensitivity case mov_lin_sec) makes it
  shallower, 1.4 cm at the survey points. On a 5 cm grid, the scour gathers into a few deeper cells at the ends of the
  tips (3.7 cm in a cell of the sub breakwater) while the value at the survey points becomes shallower (1.2 cm), so
  the values around the tips change much with the grid ("Sensitivity"). Three-dimensional flows around the tips, such
  as the downflow and the horseshoe vortex, are not in a depth-averaged model.
- **Export offshore**: in the computation, a little over 60 % of the eroded sand is carried, mainly out of the mouth by
  the ebb, to the fixed bed outside the movable bed (x 15 to 23 m) and settles there in layers 2 mm thick or less (the
  second figure of "Bed change"). The bed of the experiment was surveyed only over the movable bed, so this amount
  cannot be compared with the measurement. How much of the shortfall of the computed deposition is due to this export
  cannot be checked.
- **Pickup law and coefficient**: the coefficient of the linear law is fitted to the eroded volume of this experiment and
  cannot be used as it is for other grain sizes or tsunami sizes. Making the pickup proportional to the square of
  (ψ − ψc), as the law of the paper does, raises the pickup where the flow is strong and may change the distribution of
  the erosion (the proposal to add the law of the paper is handoff 00bt). Without calibration, Itakura-Kishi brought the
  eroded volume close to the measurement, and the pickup function of van Rijn (the sensitivity case mov_vr_beta) the eroded
  volume and the deposition in the harbor, but one experiment does not show that they fit in general.
- **Scatter of the measurement**: the eroded volumes of the two runs are 80.6 L and 54.7 L (without the points inside the
  breakwaters), ±20 % from the mean. The differences between the computation and the measurement should be read against
  this range.
- **Water level and flow in the harbor**: the maximum water level is a little over 10 % low and the peaks of the strong
  flows are 50 to 80 % of the measured ones. Neither a finer grid nor another treatment of the corners at the breakwater
  tips brings the water level closer to the measurement (fix_dx5 and fix_corner in "Sensitivity"). The weaker flow may
  also be part of why the erosion at the tips is shallow.
  The boundary is given the 1 s moving average of the water level at the offshore gauge, so the waves with periods shorter
  than 1 s and the 0.4 m offset between the gauge and the boundary have no effect. The measured velocity at AA3 is not
  used, so whether the discharge entering through the boundary is right has not been checked.
- **Single grain size, constant β, no diffusion of concentration**: the suspended load is a single grain size, and
  horizontal diffusion of concentration is not computed. The bottom-concentration coefficient of settling is constant in
  the basic cases (the runs that evaluate it from the vertical profile of concentration are the sensitivity cases
  mov_ik_beta and mov_vr_beta).

## Source of the data and conditions of use

The files in `data_fujii/` were made by processing the following data.

- Source: `WG4_003.zip` (SHA-256 25a58d719bd47680065fcbaae2cc191ae1cf167acdaee538bd74758682939552; it contains the data
  description PDF) of the "experiment on the flow and bed change in a harbor due to a tsunami"
  (<https://tsunami-portal.bosai.go.jp/benchmarkProblem4#1_3>) among the benchmark problems of the Tsunami Disaster
  Prevention Research Portal (by the "Subcommittee on the review and application of research on tsunami action,
  Coastal Engineering Committee, JSCE" and the "Network Center for Earthquake, Tsunami and Volcano, National Research
  Institute for Earth Science and Disaster Resilience").
- Conditions of use: the Government of Japan Standard Terms of Use (version 2.0). The data may be copied, processed and
  redistributed if the source is cited and the processing is stated. The portal asks for the following note (original
  in Japanese): "◇ This experiment was carried out as joint research of 11 electric power companies with the advice of the
  Tsunami Subcommittee of the Nuclear Civil Engineering Committee, JSCE. ◇ When submitting papers etc. that use the
  experimental results, add the above note and contact the Tsunami Subcommittee of the Nuclear Civil Engineering
  Committee, JSCE."
- Processing: the water levels and velocities were divided by 100 from cm and cm/s to m and m/s (keeping the digits of
  the original), and the water levels and velocities of the 9 points in the harbor were joined into one table by time and
  gzipped. The bed changes were converted from cm to m, the grid of the sheets (0.5 m apart) was written one point per
  row, and the missing values were set to nan. The data description PDF is not included. The procedure is
  `extract_fujii.py`, which makes the same files from the zip with `python3 extract_fujii.py WG4_003.zip`. The head of
  each file states the source, the note and the processing.

## References

- Fujii, N., Ikeno, M., Sakakiyama, T., Matsuyama, M., Takao, M. and Mukohara, T. (2009): Hydraulic experiment on flow
  and topography change in harbor due to tsunami and its numerical simulation. *J. JSCE, Ser. B2 (Coastal Eng.)*, 65(1),
  291–295 (in Japanese). doi:10.2208/kaigan.65.291
- Ikeno, M., Yoshii, T., Matsuyama, M. and Fujii, N. (2009a): Experiments on sand transport by tsunamis and a proposed
  formula for the pickup rate of suspended sand. CRIEPI Research Report V08064 (in Japanese). (Cited from Fujii et al.
  2009; the original was not checked.)
- Ikeno, M., Yoshii, T., Matsuyama, M. and Fujii, N. (2009b): Estimation of pickup rate of suspended sand by tsunami
  experiment and proposal of pickup rate formula. *J. JSCE, Ser. B2 (Coastal Eng.)*, 65(1), 506–510 (in Japanese).
  doi:10.2208/kaigan.65.506
- Ashida, K. and Michiue, M. (1972): Study on hydraulic resistance and bed-load transport rate in alluvial streams.
  *Proc. JSCE*, 206, 59–69 (in Japanese). doi:10.2208/jscej1969.1972.206_59
- Iwagaki, Y. (1956): Hydrodynamical study on critical tractive force. *Trans. JSCE*, 41, 1–21 (in Japanese).
- Itakura, T. and Kishi, T. (1980): Open channel flow with suspended sediments. *J. Hydraul. Div. ASCE*, 106(HY8),
  1325–1343.
- Rubey, W. W. (1933): Settling velocities of gravel, sand, and silt particles. *Am. J. Sci.*, 25, 325–338.
- Sakakiyama, T., Matsuyama, M. and Kihara, N. (2008): Effects of tsunami velocity field on bottom topography change in
  harbor. *Proc. Coastal Eng., JSCE*, 55, 256–260 (in Japanese). doi:10.2208/proce1989.55.256 (Cited from Fujii et al.
  2009; the original was not checked.)

## Related documents

- [Sediment on coasts and at river mouths](../../../docs/en/users_guide/coastal_sediment.md) (primer: how tsunamis carry sand)
- [Chapter on sediment and landform change](../../../docs/en/users_guide/geomorph.md) (settings of bedload and suspended load)
- [Sediment transport, hillslope and long-term processes §4](../../../docs/en/users_guide/sediment.md#4-suspended-sediment-f_suspend) (exchange of suspended sediment, Itakura-Kishi, Rubey's formula)
- [Applications of sediment and landform change §1](../../../docs/en/users_guide/geomorph_applications.md#1-tsunami-deposits-resuspension-by-tsunamis-and-storm-surges-and-deposition-in-the-run-up-zone) (how to set up pickup and deposition by tsunamis and storm surges)
- [Chapter on boundary conditions](../../../docs/en/users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage) (prescribed water level cells)
- [Example tsunami_meander](../../tsunami_meander/en/README.md) (flume experiments of bores in meandering channels)
- [List of examples](../../README.en.md)
