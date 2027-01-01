# embankment_flume — flow over a road embankment, compared with flume experiments

English mirror of [examples/embankment_flume/README.md](../README.md).

This example compares the discharge of a flood over a road embankment, and the water level upstream of it, with flume experiments.
The experiments were made at the Georgia Institute of Technology on 1:9 models of the embankment of a two-lane road and published in a
report of the U.S. Geological Survey (USGS); 360 of the tests are used here. The calculation is given the discharge and the tailwater
level of each test and predicts the upstream water level.

Flow over an embankment is either **free overflow**, where the upstream level alone sets the discharge, or **submerged overflow**,
where a high tailwater reduces the discharge. Both are compared. Erosion of the embankment, flow crossing it at an angle and floods
whose level changes with time are not covered.

Lengths are given at model scale. In the prototype, lengths and water levels are 9 times and the discharge per metre of width
27 times as large (Froude similarity).

**Summary of the results**:

- **With 9 cells across the roadway, the free-overflow discharge agrees with the experiments within −4 to +1 %** (means over ranges of the
  upstream level). For upstream levels above 60 mm (0.5 m in the prototype) the discharge becomes gradually too small, and the upstream level
  up to 7 mm (6 cm) too high. The cause is the steep-slope gravity correction, which acts on the upstream slope of the embankment.
- **With a gravity correction that varies with the slope of the water surface (`f_gravity_correction = 3`), deep free overflow agrees, too.** The
  discharge is then within about 1 % and the upstream level within about 1 mm. The depth of the water running down the downstream slope is almost the
  same as with the default correction, 0.95 to 0.99 times the measured one. Without any correction (`f_gravity_correction = 0`) the upstream level
  agrees as well, but the water on the slope is about 10 % shallower than in the experiments.
- **In submerged overflow, the discharge comes out too large and the upstream level too low.** At the same water levels, the discharge is 1.02 to
  1.23 times the measured one (means over ranges of the tailwater). At the same discharge, the upstream level is up to 6 mm (5 cm in the prototype)
  too low, and the difference between the levels upstream and downstream is 0.5 to 0.9 times the measured one. The calculation underestimates the head
  lost in the eddy downstream of the embankment.
- **For embankments of other heights or with rough surfaces, free overflow agrees equally well, but the error in submerged overflow changes.** It is
  smaller for low embankments (discharge 0.95 to 1.03 times the measured one at half the height or less) and larger for rough surfaces (up to 1.46
  times with wire mesh).
- **On a grid with 1 cell across the roadway, `f_overfall = 1` is needed.** With the default, the free-overflow discharge is 1.5 to 1.7 times the
  measured one, and the upstream level up to 50 mm (45 cm in the prototype) too low. With a tailwater below the roadway, the discharge rises to 1.5
  to 6.3 times the measured one. With `f_overfall = 1`, the discharge is 1.01 to 1.06 times, and the upstream level is within 2 mm (2 cm); a low
  tailwater hardly changes this.
- **On a finer grid, submerged overflow moves further from the experiments.** With 18 cells across the roadway, the discharge is 1.05 to 1.42 times
  the measured one. Grids with 2 to 3 cells come closer because the head they lose to their coarseness is about as large as the loss in the real
  eddy. They will not necessarily agree for embankments of other shapes.
- **A virtual wall (Honma's formula) gives too little discharge**: 5 to 10 % too little in free overflow and 15 to 29 % in submerged overflow,
  with too high an upstream level.

**Contents**

- [Experiments and data](#experiments-and-data)
- [Setup of the calculation](#setup-of-the-calculation)
- [How to run](#how-to-run)
- [Results](#results)
- [Choosing how to represent an embankment](#choosing-how-to-represent-an-embankment)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Sources and terms of use of the data](#sources-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## Experiments and data

![Section of the calculated flume with the definition of the quantities, and the embankment on three grids](figs/setup.svg)

In the experiments, a model of the embankment was placed in a steel flume 0.91 m wide and about 9 m long (Kindsvater 1964). The basic
shape is the embankment of a paved two-lane road. In prototype dimensions the roadway is 9.1 m wide (5.5 m of pavement and a shoulder
of 1.8 m on each side), the embankment is 3.2 m high and its side slopes are 1:2. Pavement and shoulders fall outwards, so that the
edge of the shoulder is 17 mm (15 cm in the prototype) below the crown, the centre of the pavement.

- **Discharge**: measured by weighing the water that falls from the end of the flume. The report gives an error of 0.5 % or less.
- **Upstream level h**: measured 0.53 m upstream of the toe of the embankment, through an opening in the bed connected to a gauge. The
  report gives an error of 0.3 mm or less.
- **Tailwater level t**: measured 2.74 m downstream of the crown. Both h and t are heights above the crown.
- **Profile of the water surface**: Figure 1 of the report shows the level of the water surface along a 1:6 model of the basic shape. Three
  tests with free overflow are used to compare the depth of the water running down the downstream slope.
- **State of flow**: in free overflow the flow becomes critical on the roadway and the tailwater does not affect the upstream level.
  When the tailwater is raised at a constant discharge, the upstream level starts to rise at some point (incipient submergence).
  Above it, the overflow is submerged.

The degree of submergence is expressed by t/H. H is the total head upstream, computed from the height of the embankment P and the
discharge per unit width q as follows.

```math
H = h + \frac{q^2}{2g(P + h)^2}
```

Table 1. Models and number of tests used. As in the report, the levels of the rough models AA and AC are measured from the middle of
the thickness of the wire mesh or the lead shot.

| Model | Height P (prototype) | Surface | Free | Incipient submergence | Submerged | Upstream level h |
|---|---|---|---|---|---|---|
| A (basic) | 0.356 m (3.2 m) | polished aluminium sheet and painted plywood | 46 | 20 | 39 | 15–218 mm |
| B | 0.267 m (2.4 m) | same | 10 | 6 | 27 | 43–230 mm |
| C | 0.178 m (1.6 m) | same | 7 | 5 | 17 | 49–208 mm |
| D | 0.089 m (0.8 m) | same | 14 | 12 | 29 | 31–206 mm |
| AA | 0.356 m (3.2 m) | wire mesh on the whole model (wire 0.3 mm thick) | 10 | 10 | 33 | 15–228 mm |
| AC | 0.356 m (3.2 m) | lead shot on the whole model (diameter 2.0 mm) | 14 | 13 | 48 | 16–243 mm |

The following measurements are not used.

- **Levels at which the shape of the downstream flow changes**: in free overflow the water either plunges down the downstream slope or
  runs along the surface. The report also gives the tailwater levels between these two shapes. A depth-averaged calculation does not
  distinguish them, so they are not compared.
- **Models with other slopes of the pavement and shoulders, rounded shoulders, or berms on the side slopes**: the report finds that the
  shape of the embankment has little effect on the discharge.

## Setup of the calculation

| Item | Value |
|---|---|
| Flume | 8.1 m long (from 3.6 m upstream to 4.6 m downstream of the crown) and 0.90 m wide. One flume is one test; one run contains 3 to 45 flumes side by side |
| Grid | cells of 0.113 m (1.0 m in the prototype): 9 cells across the roadway and 8 across the flume |
| Terrain of the embankment | roadway cells: the highest point in the cell; cells of the side slopes: the mean |
| Upstream end | the measured discharge (raised from 0 in 30 seconds) |
| Downstream end | the measured tailwater level |
| Start | still water at the tailwater level (if it is below the crown, the part upstream of the crown is filled up to the crown). The measured upstream level is not used |
| Time | time step 0.02 s, 160 seconds; the mean over the last 60 seconds is compared with the experiment |
| Roughness coefficient | 0.010 for smooth surfaces, 0.012 for the wire mesh, 0.017 for the lead shot |
| Settings | `f_overfall = 0` and `f_gravity_correction = 2` (both are the defaults) |

- **The roadway cells take the height of their highest point**, because the height of the crown sets the discharge. With the mean height,
  the crown would be 5.5 mm (5 cm in the prototype) lower on the grid with one cell across the roadway.
- **In free-overflow tests without a measured tailwater, the tailwater is set to half the upstream level.** With 9 cells across the
  roadway, a much lower tailwater does not change the upstream level. On coarser grids it does; Table 6 below compares them.
- **The three tests with a surface profile are calculated at the 1:9 scale of model A.** The roughness coefficient is 0.0093, the 0.010 of
  the smooth surfaces converted to this scale.
- **The roughness coefficients are not fitted to the experiments.** The value for the smooth surfaces is the standard one for glass and
  smooth brass (Chow 1959). Those for the wire mesh and the lead shot follow from the diameter d of the wire or the shot with
  $`k_s = 2.5\,d`$ and $`n = k_s^{1/6}/(7.66\sqrt{g})`$. A value of 0.010 in the model corresponds to 0.0144 in the prototype (the
  coefficient changes with the 1/6 power of the length scale). Changing the value for smooth surfaces to 0.008 or 0.012 changes the
  free-overflow discharge by ±1 % at an upstream level of 37 mm and by ±0.5 % or less from 75 mm on (from the one-dimensional theory
  below).
- **The start has almost no effect on the results.** When the tailwater is raised only after free overflow has formed, the upstream
  level changes by 1 mm or less (trials with 14 tests). With 12 or 24 cells across the flume, the discharge changes by 0.7 % or less
  (trials).
- **Halving the time step does not change the results.** With 0.01 s, the upstream level changes by less than 0.01 mm (trials with
  the 45 tests of Table 5).

## How to run

```bash
cd examples/embankment_flume
make              # link to the executable, input and settings (make_init.py)
make -j4 run      # basic runs (the 105 tests of model A; about 10 minutes)
make -j4 sens     # models with other heights and surfaces, other grids and settings (about 45 minutes)
make figs         # figures (Japanese and English) and tables (English)
```

Each run uses one thread, and `-j` runs several of them side by side. The times are for a computer with 4 cores. The results are written
to `result_<run>/`, the screen output to `Screen_<run>.log`. The water levels are read from `result_<run>/probes/`. `plot_results.py`
uses only the finished runs for the figures and tables. The names and contents of the runs are listed at the top of `make_init.py`.

## Results

The numbers are copied from the tables printed by `plot_results.py`.

- **Discharge ratio**: the discharge divided by the critical discharge at the same total head, $`(2/3)^{3/2}\sqrt{g}\,H^{3/2}`$. It is 1
  for a broad weir without losses.
- **Calculated ÷ measured**: compares the discharges at the same water levels: at the same upstream level in free overflow and at the
  same t/H in submerged overflow (interpolated between the runs with the same discharge).
- **Difference of the upstream level**: calculated minus measured, at the same discharge and tailwater.

### Free overflow

![Discharge ratio of free overflow, and the depth at the crown](figs/free.svg)

Table 2. Free overflow (model A, 46 tests). The one-dimensional theory assumes critical flow at the crown and a loss of head by bed
friction up to there.

| Upstream level h | Tests | Discharge ratio: measured | 1-D theory | Calculated | Calculated ÷ measured (range) | Difference of the upstream level |
|---|---|---|---|---|---|---|
| 0–30 mm | 5 | 0.962 | 0.961 | 0.971 | 1.01 (0.98–1.04) | −0.1 mm |
| 30–60 mm | 8 | 0.971 | 0.980 | 0.973 | 1.00 (0.99–1.03) | 0.0 mm |
| 60–100 mm | 9 | 0.981 | 0.987 | 0.970 | 0.99 (0.98–1.01) | +0.6 mm |
| 100–160 mm | 10 | 0.989 | 0.992 | 0.966 | 0.98 (0.97–0.99) | +2.2 mm |
| 160–220 mm | 14 | 1.003 | 0.995 | 0.963 | 0.96 (0.95–0.97) | +5.6 mm |

- **The measured discharge is close to the critical discharge.** It is slightly smaller for shallow flow because of bed friction, and
  slightly larger for deep flow because of the curvature of the streamlines. It agrees with the one-dimensional theory within −2.0 to
  +1.6 % for upstream levels of 45 mm or more.
- **The deeper the flow, the further the calculated discharge falls below the measured one.** The reason is given under "The gravity
  correction on the side slopes" below.
- **The depth at the crown is close to the critical depth in both.** The ratio is 0.98 to 1.06 in the experiments and 0.99 to 1.03 in the
  calculation.

### Submerged overflow

![Discharge ratio of submerged overflow, difference of the upstream level, and head loss](figs/submerged.svg)

Table 3. Submerged overflow (model A, 39 tests). The head loss is the difference of the total heads upstream and downstream, divided by
the velocity head at the crown. The report does not give the depth at the crown for submerged overflow; the velocity head there is computed
from the total head upstream, assuming no loss up to the crown.

| t/H | Tests | Discharge ratio: measured | Calculated | Calculated ÷ measured | Difference of the upstream level | Difference h − t: measured (calculated ÷ measured) | Head loss: measured | Calculated |
|---|---|---|---|---|---|---|---|---|
| 0.80–0.91 | 5 | 0.94 | 0.96 | 1.02 | −1.2 mm | 10.9 mm (0.88) | 0.45 | 0.39 |
| 0.91–0.93 | 4 | 0.89 | 0.95 | 1.06 | −4.2 mm | 10.7 mm (0.60) | 0.41 | 0.23 |
| 0.93–0.95 | 9 | 0.79 | 0.89 | 1.13 | −2.8 mm | 6.2 mm (0.54) | 0.43 | 0.24 |
| 0.95–0.97 | 8 | 0.68 | 0.81 | 1.21 | −2.3 mm | 4.3 mm (0.47) | 0.42 | 0.22 |
| 0.97–0.98 | 7 | 0.57 | 0.70 | 1.23 | −1.3 mm | 2.7 mm (0.51) | 0.41 | 0.22 |
| 0.98–1.00 | 6 | 0.51 | 0.56 | 1.11 | −0.4 mm | 1.3 mm (0.72) | 0.32 | 0.25 |

- **In the calculation, submergence takes effect later.** The discharge falls to 0.95 times the free overflow at t/H = 0.89 in the
  experiments and at 0.92 in the calculation. In the experiments, submergence starts at t/H = 0.81 to 0.88. The only exception is one
  test with an upstream level of 19 mm, at 0.30, which lies outside the figure. The upstream level changed by only 0.9 mm in it.
- **The deeper the submergence, the larger the difference looks when discharges are compared.** The levels upstream and downstream then
  differ by a few millimetres only, and a small change of level changes the discharge a lot. The difference of the upstream level itself is
  largest near t/H = 0.92 and becomes smaller beyond it.
- **In the experiments, about 0.4 times the velocity head at the crown is lost, almost whatever the degree of submergence.** This value was
  derived from the measurements for this example; it is not in the report. The water separates at the downstream shoulder and runs along the
  surface, with a large eddy below it. The head lost in the eddy is not part of the depth-averaged shallow water equations. The calculation
  also loses some head because the grid is coarse, but only about half as much.
- **More water passes in the experiments than in Honma's formula.** In the formula the discharge starts to fall at t/H = 2/3, in the
  experiments only at about 0.84.

### Embankments of other heights and with rough surfaces

![Discharge ratios of free and submerged overflow for other heights and rough surfaces](figs/models.svg)

Table 4. Comparison for embankments of other heights and with rough surfaces. Discharges are calculated ÷ measured at the same water
levels (means over each range; number of tests in parentheses); the differences of the upstream level are smallest to largest. The head loss
is defined as in Table 3 and averaged over the tests with h − t of 3 mm or more.

| Model | Free overflow, h below 60 mm | 60–130 mm | 130 mm or more | Submerged overflow, t/H below 0.93 | 0.93–0.96 | 0.96 or more | Difference of the level: free | Submerged | Head loss: measured | Calculated |
|---|---|---|---|---|---|---|---|---|---|---|
| A (height 0.36 m) | 1.00 (13) | 0.99 (13) | 0.96 (20) | 1.04 (9) | 1.13 (11) | 1.19 (19) | −0.7 to +7.2 mm | −5.7 to +1.3 mm | 0.43 | 0.24 |
| B (0.27 m) | 0.99 (2) | 0.98 (3) | 0.97 (5) | 1.01 (5) | 1.07 (9) | 1.14 (13) | +0.1 to +6.1 mm | −4.0 to +0.7 mm | 0.35 | 0.25 |
| C (0.18 m) | 1.00 (1) | 0.99 (3) | 0.97 (3) | 0.99 (3) | 1.03 (6) | 1.01 (8) | +0.1 to +4.6 mm | −1.1 to +0.6 mm | 0.25 | 0.22 |
| D (0.09 m) | 1.02 (3) | 1.00 (6) | 1.00 (5) | 1.01 (12) | 0.95 (10) | 0.99 (7) | −4.3 to +1.2 mm | −3.8 to +1.0 mm | 0.26 | 0.24 |
| AA (0.36 m, wire mesh) | 1.00 (3) | 1.00 (3) | 0.97 (4) | 1.05 (12) | 1.22 (10) | 1.46 (11) | −0.1 to +6.8 mm | −8.1 to +2.3 mm | 0.68 | 0.36 |
| AC (0.36 m, lead shot) | 0.98 (4) | 0.99 (3) | 0.97 (7) | 1.06 (20) | 1.20 (11) | 1.18 (17) | −0.1 to +4.8 mm | −7.0 to +0.5 mm | 0.67 | 0.42 |

- **Free overflow agrees about equally well for all heights and surfaces**: the means over the ranges are 0.96 to 1.02.
- **For low embankments, submerged overflow agrees better.** For C and D, at most half as high as A, the discharge is 0.95 to 1.03 times the
  measured one. The head lost in the experiments is only about 0.25 times the velocity head at the crown, close to the calculated value.
- **For rough surfaces, the difference is larger.** The head lost in the experiments rises to about 0.7 times the velocity head, but the
  calculation, even with its larger roughness coefficient, loses only about 0.4 times. The discharge is up to 1.46 times the measured one with
  wire mesh (AA) and up to 1.20 times with lead shot (AC), and the upstream level is up to 8 mm (7 cm in the prototype) too low.
- **On rough surfaces, submergence starts earlier.** In the experiments it starts at t/H = 0.61 to 0.80 for the rough models and at 0.81 to 0.91
  for the smooth ones (upstream levels of 45 mm or more). Five tests with thin flow (30 mm or less) gave 0.06 to 0.44 and lie outside the figures.
  The report states that the relative error of the measured t/H is large when the flow is thin.
- **Two sets of measurements do not line up with the others. Both are used as they stand in the table.** Test 6 of model D has 3.5 % less discharge than
  the other tests at the same level; the −4.3 mm in the table comes from it (−0.9 to +1.2 mm without it). In the submerged part of test 4 of model AA (4
  tests), about twice as much head is lost as in the others (without them, the discharges of AA are 1.04, 1.18 and 1.41 times).

### Grids and settings

![Calculations with 18 to 1 cells across the roadway, and with a virtual wall](figs/grid.svg)

The points on the left (t/H near 0.5) are free overflow; the tailwater was set to half the measured upstream level.

Table 5. Grids and settings (45 tests of model A). "9 cells" is the number of cells across the roadway. The discharges are calculated ÷ measured at
the same water levels (means over each range); the differences of the upstream level are smallest to largest.

| Run | Free overflow, h below 60 mm | 60–130 mm | 130 mm or more | Submerged overflow, t/H below 0.93 | 0.93–0.96 | 0.96 or more | Difference of the level: free | Submerged |
|---|---|---|---|---|---|---|---|---|
| 18 cells (`fine`) | 1.01 | 0.97 | 0.97 | 1.05 | 1.22 | 1.42 | −0.6 to +6.6 mm | −8.3 to +1.5 mm |
| 9 cells (`base`) | 1.02 | 0.98 | 0.97 | 1.04 | 1.16 | 1.23 | −0.7 to +6.1 mm | −5.7 to +1.3 mm |
| 9 cells, no gravity correction (`gc0`) | 1.04 | 1.01 | 1.01 | 1.06 | 1.16 | 1.21 | −1.0 to 0.0 mm | −5.4 to −0.1 mm |
| 9 cells, gravity correction 3 (`gc3`) | 1.04 | 1.01 | 1.01 | 1.06 | 1.16 | 1.21 | −1.0 to 0.0 mm | −5.4 to −0.1 mm |
| 3 cells (`g3`) | 1.08 | 1.00 | 0.97 | 0.95 | 0.97 | 0.97 | −2.0 to +6.3 mm | −1.3 to +4.2 mm |
| 3 cells, `f_overfall = 1` (`g3_ov`) | 1.09 | 1.00 | 0.98 | 0.97 | 0.98 | 0.98 | −2.1 to +5.4 mm | −1.6 to +3.9 mm |
| 3 cells, gravity correction 3 (`g3_gc3`) | 1.09 | 1.02 | 0.99 | 0.96 | 0.97 | 0.96 | −2.2 to +2.8 mm | −1.2 to +3.5 mm |
| 2 cells (`g2`) | 1.10 | 1.08 | 1.04 | 0.91 | 0.92 | 0.93 | −6.2 to −1.0 mm | −0.2 to +5.1 mm |
| 2 cells, `f_overfall = 1` (`g2_ov`) | 1.11 | 1.09 | 1.05 | 0.93 | 0.94 | 0.94 | −7.5 to −1.1 mm | −0.7 to +4.4 mm |
| 2 cells, gravity correction 3 (`g2_gc3`) | 1.12 | 1.10 | 1.06 | 0.92 | 0.93 | 0.93 | −8.0 to −1.1 mm | −0.3 to +4.4 mm |
| 1 cell (`g1`) | 1.67 | 1.60 | 1.47 | 1.10 | 1.06 | 1.03 | −49.6 to −5.2 mm | −6.0 to +0.5 mm |
| 1 cell, `f_overfall = 1` (`g1_ov`) | 1.06 | 1.02 | 1.01 | 1.04 | 1.08 | 1.05 | −1.7 to +0.5 mm | −3.9 to +0.3 mm |
| virtual wall (`g1_wall`) | 0.95 | 0.91 | 0.90 | 0.71 | 0.74 | 0.85 | +0.3 to +19.5 mm | +3.0 to +21.9 mm |
| virtual wall, `bank_cw = 0.385` (`g1_wall385`) | 1.05 | 1.00 | 0.98 | 0.77 | 0.78 | 0.86 | −1.3 to +5.0 mm | +2.3 to +15.6 mm |

- **On a finer grid, submerged overflow moves further from the experiments.** With 18 cells across the roadway, the submerged discharge is 1.05 to 1.42
  times the measured one, further off than with 9 cells (1.04 to 1.23 times). The head lost to the coarseness of the grid falls from 0.23 to 0.14 times
  the velocity head at the crown, against 0.43 times in the experiments. The eddy in which the head is lost in the experiments is not part of the
  depth-averaged equations, so a finer grid does not bring it out.
- **The grids with 2 and 3 cells agree with the experiments in submerged overflow only by chance.** Their coarseness costs 0.5 to 0.6 times the velocity
  head at the crown, close to the 0.4 times lost in the eddy in the experiments.
- **On the grid with 1 cell, `f_overfall` makes a large difference.** With the default, the flow has no place to become critical and the discharge comes
  out too large ([explanation §3.2](../../../docs/en/users_guide/overflow.md#32-the-default-treatment-of-terrain-steps)). `f_overfall = 1` limits the
  discharge over the embankment to the critical discharge. On the grids with 2 and 3 cells, `f_overfall` changes the results by 1 to 2 %.
- **What the gravity correction does depends on the grid.** With correction 3, the root-mean-square difference of the upstream level in free
  overflow falls from 2.9 to 0.7 mm with 9 cells and from 3.0 to 1.6 mm with 3 cells, but rises from 4.2 to 5.4 mm with 2 cells. The grid with 2
  cells gives too much discharge, and the shortfall caused by the default correction hides part of it.
- **With a virtual wall, the coefficient of Honma's formula is smaller than in the experiments, and submergence takes effect too early.** Expressed as a
  coefficient of the same form, the measured free overflow is 0.36 to 0.40; the formula uses 0.35. Raising the coefficient to 0.385, the value for
  critical flow (`g1_wall385`), brings free overflow to within −2 to +5 %, but submerged overflow stays 14 to 23 % too small.

Table 6. Free overflow with other tailwater levels (the 9 free-overflow tests of Table 5). The discharges are calculated ÷ measured at the same upstream
level, smallest to largest. In the experiments the tailwater does not affect the upstream level in free overflow, so all columns are compared with the
same measurements.

| Run | Tailwater at half the upstream level (Table 5) | At the crown | 0.18 m below the crown (half the height of the embankment) |
|---|---|---|---|
| 9 cells | 0.96–1.04 | 0.96–1.04 | 0.96–1.04 |
| 3 cells | 0.96–1.11 | 0.94–1.07 | 0.97–1.01 |
| 2 cells | 1.01–1.12 | 1.00–1.12 | 0.95–1.04 |
| 1 cell | 1.45–1.69 | 1.72–2.55 | 1.55–6.28 |
| 1 cell, `f_overfall = 1` | 1.00–1.08 | 0.99–1.08 | 1.00–1.07 |

- **With 1 cell and the default setting, the excess grows further when the tailwater is below the roadway.** It is largest for thin flow: 6.3 times the
  measured discharge at an upstream level of 18 mm (16 cm in the prototype). The upstream level is up to 69 mm (62 cm in the prototype) too low.
- **With `f_overfall = 1`, the discharge is 0.99 to 1.08 times the measured one whatever the tailwater.**
- **With 2 or more cells, the tailwater makes little difference.** With 9 cells there is almost none (less than 0.1 mm in the upstream level). With 2 and 3
  cells, the ratio of the discharges changes by up to 0.14 at an upstream level of 18 mm and by 0.10 or less in the other tests.

### The gravity correction on the side slopes

![Upstream level, and depth of the water running down the downstream slope, with different steep-slope gravity corrections](figs/slopes.svg)

The steep-slope gravity correction (`f_gravity_correction`) accounts for how gravity acts on water running down along a slope. It weakens the force by
which the slope of the water surface pushes the water, by a factor of 0.8 on a 1:2 slope. An embankment has a place that does not need the correction
right next to one that does. Over the upstream slope the water is deep, its surface is almost level, and it does not flow along the slope: no correction is
needed. On the downstream slope a thin sheet of water runs down along the slope: the correction is needed.

Table 7. The gravity correction and the agreement on the two sides of the embankment. The differences of the upstream level are for the 9 free-overflow tests
of Table 5 (9 cells across the roadway), smallest to largest. The depths on the downstream slope are for the three free-overflow tests of Figure 1 of the
report. They are compared with theory in all cells above the hydraulic jump, and with the measurements at the 4 points of the two larger discharges (mean;
range in parentheses). The one point of the smallest discharge is not used: the water is only 7 mm deep there, and in the calculation the point lies just
above the hydraulic jump.

| Correction | Difference of the upstream level | Depth on the slope ÷ theory: 18 cells | 9 cells | Depth on the slope ÷ measured: 18 cells | 9 cells |
|---|---|---|---|---|---|
| 0 (none) | −1.0 to 0.0 mm | 0.89 (0.84–0.96) | 0.83 (0.68–0.94) | 0.91 (0.88–0.94) | 0.94 (0.84–1.01) |
| 2 (default) | −0.7 to +6.1 mm | 0.94 (0.88–0.99) | 0.88 (0.73–0.99) | 0.96 (0.95–0.98) | 0.97 (0.87–1.06) |
| 3 | −1.0 to 0.0 mm | 0.94 (0.88–1.00) | 0.88 (0.72–1.00) | 0.97 (0.95–0.99) | 1.00 (0.87–1.12) |

The theory assumes that the water becomes critical at the crown and runs down along the slope while it loses head to Manning friction. The head is
$`z + d\cos\theta + V^2/2g`$, where d is the depth normal to the bed, V the velocity along the slope and θ the angle of the slope (Chow 1959).

- **On the upstream slope, the default correction reduces the discharge of deep free overflow.** At a discharge of 0.060 m²/s (upstream level 108 mm), the
  upstream level differs by 2.4 mm between runs with and without the correction, and all of this difference arises over the upstream slope. Correction 3
  removes the correction where the water surface is level, and applies the same correction as the default where the depth is uniform. The upstream level is
  therefore the same as without a correction (the discharges differ by 0.1 % or less), and for upstream levels of 85 mm or more the discharge is 1.00 to 1.01
  times the measured one.
- **On the downstream slope, the depths with corrections 2 and 3 are almost the same.** Without a correction the water runs down too fast, and its depth is 0.88
  to 0.94 times the measured one (18 cells). Corrections 2 and 3 are also closer to the theory. The measured depths were read from a figure of the report, with an
  error of a few per cent. The start of the hydraulic jump differs by about 4 cm or less between the corrections.
- **Near the shoulder the calculated flow is too deep with every correction.** At the 9 points on the roadway, the depth is 0.99 to 1.15 times the measured one (18
  cells). In the experiments the flow already becomes thinner where the water starts to bend downwards at the shoulder. This curvature of the streamlines is not
  part of a depth-averaged calculation.

## Choosing how to represent an embankment

To put the embankment of a road into the terrain, choose the representation by how many cells wide the roadway is.

Table 8. Representations and the error of the discharge in these experiments (from Table 5).

| Width of the roadway ÷ grid spacing | Representation | Free overflow | Submerged overflow |
|---|---|---|---|
| 1 or less | a line of single cells, with `f_overfall = 1` | +1 to +6 % | +4 to +8 % |
| 2 to 3 | terrain; `f_overfall` may be 0 or 1, and `f_gravity_correction` 2 or 3 | −3 to +12 % | −9 to −2 % |
| 9 or more (4 to 8 were not tried) | terrain, with `f_gravity_correction = 3` | +1 to +4 % (−3 to +2 % with the default, 2) | +4 to +42 % (larger on finer grids) |
| a levee along a channel or a seawall, represented by a virtual wall | set `bank_cw` to 0.385 | −2 to +5 % | −23 to −14 % |

- **Give the cells of the embankment the height of the crown.** The mean elevation of a cell lowers the crown, and too much water passes over. The example
  [teton_dam](../../teton_dam/en/README.md) shows how to keep the crowns of embankments from finer elevation data.
- **With 9 cells or more, correction 3 is recommended for the sake of the upstream level.** The errors of the discharge are about as large as with the default, but
  the upstream level of deep flow is no longer up to 7 mm (6 cm in the prototype) too high (Table 7). Correction 3 is an experimental setting that has not been
  verified together with non-hydrostatic pressure or debris flow
  ([explanation](../../../docs/en/users_guide/steep_slope.md#62-what-it-cannot-do-and-accuracy-limits) §6.2).
- **In terms of the upstream level, the errors are small.** Apart from the default run with 1 cell and the virtual walls, the upstream levels in Table 5
  are within 8 cm of the experiments in prototype dimensions.
- **Check deeply submerged embankments by water level rather than by discharge.** When the levels upstream and downstream are close, a small change of
  level changes the discharge a lot.

## What this model cannot represent, and the limits of accuracy

- **The separation and the eddy downstream of the embankment are not represented.** The head lost in submerged overflow comes out too small,
  the discharge too large and the upstream level too low.
- **The curvature of the streamlines is not represented either.** When the upstream level exceeds 0.15 times the width of the roadway, the
  measured discharge becomes slightly larger than the critical discharge. This does not appear in the calculation.
- **On the downstream slope, only depths read from a figure are compared.** There are no measurements of the velocity, the bed shear stress or the position of the
  hydraulic jump.
- **The velocities just downstream of the embankment are not compared.** In the calculation, the fast flow coming down the slope splits into
  fast and slow streaks across the flume. This does not affect the discharge over the embankment, but velocities and scour on the
  downstream side cannot be read from this calculation.
- **The comparison covers only steady flow on 1:9 models.** The report itself states that the model tests are not enough to define exactly how
  much bed friction matters on prototype embankments. Guard rails, roadside vegetation, railway ballast, trapped driftwood and erosion of the
  embankment are not included either.
- **Flow crossing at an angle, flow along the embankment and floods changing with time are not compared.** Oblique overflow is covered in
  [Overflow and free overfall](../../../docs/en/users_guide/overflow.md#43-flow-crossing-at-an-angle) §4.3 and §5.2.

## Sources and terms of use of the data

- `data_usgs/table3.csv`: 464 rows of Table 3 of the report for the six models above (three sets of measurements for A). Values and units are
  those of the table. The comparison uses 360 of them, without the tailwater levels at the change of the flow shape and without repetitions
  of the same condition.
- `data_usgs/crown.csv`: the depths at the crown in free overflow, from the same table.
- `data_usgs/figure1.csv`: levels of the water surface in three free-overflow tests with a tailwater below the crown, from Figure 1 of the report. The
  report has no table of these values, so the points were read from the figure. The numbers on the horizontal axis of the figure do not fit the dimensions in the
  text (the roadway would be 1.5 times as wide); they were converted to the dimensions in the text.

The first two were typed from the images of the report and checked with the relations between discharge, water level and discharge coefficient. Values
that look like misprints are listed at the top of each file. In the calculation, only one upstream level of model A-2 is corrected (0.647 ft to
0.674 ft). Discharge coefficients and total heads are not taken from the table but computed from the discharge and the water levels.

The report is a publication of the U.S. Geological Survey (USGS) and carries no copyright notice. The USGS considers the data and information
that it has authored or produced to be
[in the U.S. public domain](https://www.usgs.gov/faqs/are-usgs-reportspublications-copyrighted). Cite the source when you use them.

## References

- Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (standard values of the roughness coefficient; the head of flow along a slope)
- Kindsvater, C. E. (1964): Discharge characteristics of embankment-shaped weirs. *U.S. Geological Survey Water-Supply Paper* 1617-A.
  https://pubs.usgs.gov/publication/wsp1617a (full text: https://pubs.usgs.gov/wsp/1617a/report.pdf)

## Related documents

- [Overflow and free overfall](../../../docs/en/users_guide/overflow.md) (where formulas are used and where the shallow water equations are
  solved, how `f_overfall` works, how to choose the representation)
- [Steep-slope gravity correction](../../../docs/en/users_guide/steep_slope.md) (the equations of `f_gravity_correction` and where they apply)
- [Verification case test/overfall](../../../test/overfall/en/README.md) (compares the discharge over terrain steps with critical-flow theory)
- [Example culvert_flume](../../culvert_flume/en/README.md) (the discharge of a culvert through an embankment)
- [List of examples](../../README.en.md)
