# lava_lab — Laboratory experiments of a viscous flow running down a slope into an obstacle (Dietterich et al. 2015, 2017) computed to compare the advance of the front and the thickness upslope of the obstacle with the measurements

English mirror of [examples/lava_lab/README.md](../README.md).

This example compares the lava flow module (`fn_lavaflow`) with laboratory experiments. Dietterich et al. (2015) let a viscous
syrup out of a hole in a board tilted at 15° at a steady 1 mL per second, and measured how much the flow thickens upslope of an
obstacle placed in its path. This thickening decides whether a lava flow overtops a barrier built to divert it. Dietterich et al.
(2017) chose three of these experiments as benchmarks for lava flow models, and published the measurements together with the
results of five models.

The example computes the same three experiments (no obstacle, a 90° obstacle and a wall across the flow) and compares them both
with the measurements and with the five models. The viscosity and the extrusion rate are those of the paper; no value has been
fitted to the measurements. The syrup is a Newtonian fluid at a constant temperature, so what can be checked is the speed and the
thickness of a flow that spreads by gravity against its viscosity. Cooling, solidification and the yield stress cannot be checked
with these experiments.

**Summary of the results**:

- **The thickness on the slope without an obstacle agrees.** At 24.5 cm downslope of the vent it is 7.3 mm, 3 % more than measured
  (7.1 ± 0.2 mm), and within 0.1 % of the steady theory of a thin layer.
- **The thickening upslope of the obstacles comes out too small.** It is 9.6 mm for the 90° obstacle (measured 10.5 mm, −9 %) and
  11.8 mm for the wall across the flow (measured 15.2 mm, −22 %). The two depth-averaged models of the paper are also 17–20 % too
  thin upslope of the wall. If the height of a barrier against a lava flow is set to the computed thickness, the flow may overtop
  it.
- **The front is slower than measured, and the flow spreads wider.** In the experiment with the wall, after 160 seconds the advance
  is 14 % too short and the half width 12 % too large. The front just upslope of the obstacle is 9–16 % too slow in all three
  experiments. A larger viscosity brings the thickness closer to the measurement but the advance further away, so no choice of the
  viscosity fits both.
- **On a steep slope the result depends on how distance and thickness are taken.** This example computes with the distance along the
  slope and the thickness normal to it. With the horizontal distance and the vertical thickness, as in ordinary terrain data, the
  flow on the 15° slope is 4 % thinner and its front 6 % faster.

**Contents**

- [Experiments and data](#experiments-and-data)
- [Making the input](#making-the-input)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the data and terms of use](#source-of-the-data-and-terms-of-use)
- [Related documents](#related-documents)

## Experiments and data

![Layout of the experiments: section of the board tilted at 15°, plan of the 90° obstacle and of the wall across the flow, and the place where the thickness is measured](figs/setup.svg)

The figure was drawn for this example from the dimensions given in the paper. X is the distance down the slope from the centre of
the vent (the hole in the board), Y the distance across the slope from the centre line, and the thickness is measured normal to the
slope.

- **Board and fluid**: golden syrup (density 1443 kg/m³) is extruded through a hole in a plastic board tilted at 15° at a steady
  1 mL per second by a piston pump. The syrup is a Newtonian fluid and the Reynolds number is 10⁻⁵–10⁻⁴. According to the
  supplement of the original paper, the effect of surface tension is negligible.
- **Obstacles**: plastic blocks 3 cm high, with their tip 25 cm downslope of the vent. The flow does not overtop them; it divides
  and goes round both sides.
- **Measurements** (from the supplement of the original paper): the plan shape of the flow is measured on video taken from above,
  and the thickness with a caliper mounted just upslope of the obstacle.

Table 1 The three experiments. The thickness is the value once it hardly changes any more (± is twice the standard deviation), and
the speed is that of the front just upslope of the obstacle (± is the standard error).

| Case | Obstacle | Viscosity (Pa·s) | Thickness at 24.5 cm (mm) | Speed of the front (cm/s) |
|---|---|---|---|---|
| `free` | None | 78.1 | 7.1 ± 0.2 | 0.086 ± 0.002 |
| `v90` | Triangle with its 90° tip pointing upslope, sides of 4 cm | 96.0 | 10.5 ± 0.4 | 0.078 ± 0.003 |
| `wall` | Wall 8 cm long across the flow (the "180° obstacle" of the paper) | 43.8 | 15.2 ± 0.1 | 0.118 ± 0.001 |

The values used here are in `data_dietterich2017/` (for the source see "Source of the data and terms of use"; the comments in the
files are in Japanese).

| File | Contents |
|---|---|
| `thickness_final.csv` | The values of Table 1 and the thickness computed by the five models of the paper |
| `thickness_series.csv` | Thickness at 24.5 cm against time in the experiment without an obstacle (10 points, 4–506 seconds after the front arrives) |
| `advance.csv` | Advance X and half width Y of the front (every 10 seconds up to 160 seconds) |
| `table2.csv` | Errors of the five models from Table 2 of the paper |

Decisions taken in handling the data:

- **The advance and the half width are treated as a record of the experiment with the wall.** The sheet of the additional data is
  titled "Benchmark A" (the benchmark without an obstacle), but the table of the advance of the models says "180 deg exp". The
  speed over the last 60 seconds of the record, 0.119 cm/s, also agrees with 0.118 cm/s of the experiment with the wall (0.086 cm/s
  without an obstacle). The record ends at 24.5 cm, just before the front reaches the wall, so the wall has hardly affected it.
- **The two papers give different viscosities for the experiment with the wall.** It is 43.8 Pa·s in the 2017 paper and 52.0 Pa·s in
  the table of the supplement of the 2015 paper. Nothing allows us to decide which is right, so the value of the 2017 paper is used
  and 52.0 Pa·s is computed too ("Sensitivity"). The viscosities of the other two experiments are the same in both.
- **The place where the thickness was measured differs too.** The 2017 paper says 0.5 cm upslope of the obstacle, the supplement of
  the 2015 paper about 2 mm. This example follows the 2017 paper and uses the value 0.5 cm upslope (X = 24.5 cm). Read 2 mm
  upslope, the computed thickness is 0.5–0.8 mm larger for the 90° obstacle and the wall.
- **Neither paper gives the size of the wall in the direction of the flow, so it is taken as 1 cm.** With 3 cm the thickness upslope
  changes by only 0.03 mm ("Sensitivity").

## Making the input

`make_init.py` writes the input of each layout in `input_<layout>/` and the settings of each case in `param_<case>.txt`
(`param.txt` is the annotated template for `free`, without an obstacle; the other cases are made by replacing lines in it).

- **Domain and grid**: from 9 cm upslope to 84 cm downslope of the vent and 18 cm on each side of the centre line, on the 0.5 cm grid
  that the models of the paper use (186 × 72 cells). The flow does not reach the edges of the domain during the run.
- **Bed level**: made with the distance along the slope; it falls with X at the rate tan 15° (the reason is given in "Settings of the
  computation").
- **Vent**: 1 mL per second in total enters 4 cells of 1 × 1 cm (the setting of the models of the paper).
- **Obstacles**: the bed is raised by 3 cm in the cells whose centre lies inside the obstacle. The oblique sides of the 90° obstacle
  become steps.

## Settings of the computation

| Item | Value |
|---|---|
| Time step | 0.5 s (the lava flow is computed in smaller steps within it) |
| Duration | 800 s |
| Viscosity `lv_visc` | The values of Table 1 |
| Density `lv_rho` | 1393.8 kg/m³ (1443 times cos 15°) |
| Yield stress `lv_tauy` | 0 (Newtonian fluid) |
| Neighbours of the flow `lv_diagratio` | Default (1/3, 8 neighbours) |
| Output | Map of the lava thickness every 2 s |

**The flow is computed in coordinates along the slope.** When a viscous flow spreads as a thin layer, the discharge per metre of width,
written with the thickness normal to the slope $`d`$ and the distance down the slope $`X`$, is as follows ($`\theta`$ is the angle of the
slope, $`\rho`$ the density and $`\eta`$ the viscosity).

```math
\mathbf{q} = -\frac{\rho g \cos\theta}{3\eta}\, d^3\, \nabla\left(d - X\tan\theta\right)
```

ENCflow solves the following equation for Newtonian lava, written with the bed level $`z`$ and the vertical thickness $`h`$.

```math
\mathbf{q} = -\frac{\rho g}{3\eta}\, h^3\, \nabla\left(z + h\right)
```

The two are the same if the grid is made with the distance along the slope, the bed level is $`-X\tan\theta`$ and the density is
$`\rho\cos\theta`$. The output lava thickness `Hl` is then the thickness normal to the slope and can be compared directly with the
measurements.

Ordinary input made from maps or DEMs uses the horizontal distance and the elevation. The vertical thickness then stands in for the
thickness normal to the slope, and the error grows with the steepness of the slope. In a uniform flow, the discharge at the same
thickness becomes $`1/\cos^4\theta`$ times as large, and the thickness normal to the slope at the same discharge
$`\cos^{4/3}\theta`$ times (derived from the two equations above; −4.5 % at 15° and −17.5 % at 30°). In this example, `_hor` in
"Sensitivity" is the computation set up in this way.

## How to run

```bash
cd examples/lava_lab
make              # links to the executables, and the input and settings of all cases (make_init.py)
make run          # compute the three experiments (free, v90, wall)
make figs         # figures (Japanese and English) and tables (English)
make sens         # the 16 cases of the sensitivity (see "Sensitivity"; optional)
```

`make run` and `make sens` can run cases side by side with `make -j`. With one thread per case on a computer with 4 cores
(`OMP_NUM_THREADS=1 make -j3 run`), the three experiments take about 1 minute. The 16 cases of the sensitivity take about 14 minutes
when run four at a time (mostly for the three cases on the 0.25 cm grid, 7–12 minutes each).

The results are written to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the cases that
have finished (the line for a viscosity of 52.0 Pa·s in the figure of the front is drawn only when `wall_v52` of `make sens` has been
computed). There is no probe output of the lava thickness, so the position of the front and the thickness at the measuring point are read
from the maps of the thickness every 2 s.

## Results

The numbers are copied from the tables printed by `plot_results.py`.

![Maps of the thickness of the flow at 800 s: no obstacle, 90° obstacle and wall across the flow](figs/maps.webp)

The grey cells are the obstacles, and + marks the place where the thickness is measured. The flow thickens upslope of the obstacle and
divides to both sides, and it stays thin behind the obstacle.

### The slope without an obstacle

![Thickness 24.5 cm downslope of the vent: against time without an obstacle, and for the three experiments (measurements, ENCflow and the five models of the paper)](figs/thickness.svg)

Table 2 Thickness at 24.5 cm in the flow without an obstacle (mm). The time is counted from the arrival of the front at this point.

| Time (s) | 4 | 16 | 27 | 44 | 62 | 80 | 104 | 187 | 384 | 506 |
|---|---|---|---|---|---|---|---|---|---|---|
| Measured | 5.24 | 6.25 | 6.81 | 7.00 | 6.92 | 7.07 | 7.14 | 7.02 | 7.12 | 7.22 |
| Computed | 3.97 | 6.37 | 6.77 | 7.02 | 7.15 | 7.21 | 7.25 | 7.31 | 7.33 | 7.33 |

- **At the 9 points from 16 seconds on, the thickness agrees within 0.3 mm.** At the first point (4 seconds) it is 1.3 mm too small.
  The front takes 6 seconds to cross one cell, so the value at this point depends on the size of the grid (4.64 mm on the 0.25 cm
  grid).
- **The computed thickness is almost the same as in the steady theory of a thin layer.** At X = 24.5 cm both are 7.34 mm, and the
  difference is within 0.3 % for X = 10–40 cm. The 3 % by which it exceeds the measurement is thus not an error of the computation but
  a difference between the theory of a thin layer and the experiment.

The steady theory is the similarity solution of a flow that leaves a point at a constant rate and runs down a slope (Smith 1973). The
thickness on the centre line is given by the following equation; its coefficient was derived for this example by putting the form of the
similarity solution into the equation for the slope in "Settings of the computation" ($`Q`$ is the extrusion rate).

```math
d = \left(\frac{35}{32}\,\frac{3\eta Q}{\rho g \sin\theta}\sqrt{\frac{3\tan\theta}{14}}\right)^{2/7} X^{-1/7}
```

### Advance of the front and spreading to the sides

![Advance and half width of the front in the experiment with the wall: measured and computed](figs/advance.svg)

Table 3 Advance X and half width Y in the experiment with the wall before the front reaches the wall (cm).

| Time (s) | 20 | 40 | 60 | 80 | 100 | 120 | 140 | 160 |
|---|---|---|---|---|---|---|---|---|
| X measured | 5.92 | 9.17 | 12.04 | 14.78 | 17.32 | 19.74 | 22.13 | 24.47 |
| X computed | 4.59 | 7.53 | 10.05 | 12.42 | 14.63 | 16.79 | 18.91 | 20.94 |
| Y measured | 2.69 | 3.83 | 4.58 | 5.23 | 5.62 | 5.97 | 6.42 | 6.77 |
| Y computed | 3.06 | 4.17 | 5.05 | 5.67 | 6.23 | 6.72 | 7.16 | 7.58 |

Table 4 Speed of the front just upslope of the obstacle (X = 17.3–24.5 cm, cm/s).

| | Measured | Computed | Difference |
|---|---|---|---|
| No obstacle | 0.086 ± 0.002 | 0.078 | −10 % |
| 90° obstacle | 0.078 ± 0.003 | 0.071 | −9 % |
| Wall across the flow | 0.118 ± 0.001 | 0.100 | −16 % |

- **The front advances more slowly than measured.** In the experiment with the wall, the advance after 160 seconds is 14 % too short,
  and the front reaches 24.5 cm 36 seconds later than measured.
- **The flow spreads wider than measured**, by 12 % after 160 seconds.
- **The lag of the front is not an error of the grid.** The speed changes by only 1 % between grids of 1, 0.5 and 0.25 cm.
- **With the viscosities of the paper, the equation of a thin layer cannot give the measured speeds.** The speed of a uniform flow with
  the thickness of the steady theory, $`\rho g d^2\sin\theta/(3\eta)`$, is 0.084, 0.077 and 0.108 cm/s for the viscosities of the three
  experiments. Just behind the front the flow is still thinner than this, so the computed front advances at 0.92 times this speed in
  all three experiments. The measured front advances 1–9 % faster than it. Whether the reason is an error in the measured viscosity or
  temperature, or something that the equation of a thin layer leaves out, has not been checked.
- **The spreading approaches the theory as time goes on.** Without an obstacle, the advance grows as time to the power 0.75 over 100–300
  seconds and 0.77 over 300–800 seconds, and the half width to the power 0.41 and 0.38. The theory for a flow after a sufficiently long
  time (Lister 1992) gives the powers 7/9 (0.78) and 1/3 (0.33).

### Thickening upslope of the obstacle

![Section of the thickness along the centre line: the thickening upslope of the obstacle, and the measurements](figs/profile.svg)

Table 5 Thickness on the centre line 0.5 cm upslope of the obstacle (X = 24.5 cm, mm). "Without an obstacle" is the steady theory for the
same viscosity.

| | Without an obstacle | Measured | Computed | Difference |
|---|---|---|---|---|
| No obstacle | 7.34 | 7.1 ± 0.2 | 7.34 | +3.3 % |
| 90° obstacle | 7.79 | 10.5 ± 0.4 | 9.56 | −8.9 % |
| Wall across the flow | 6.22 | 15.2 ± 0.1 | 11.84 | −22.1 % |

- **As measured, the flow upslope of the wall is 2.4 times as thick as without an obstacle**; as computed, 1.9 times. For the 90° obstacle
  the figures are 1.3 times measured and 1.2 times computed.
- **The thickness rises more and more steeply towards the obstacle.** Upslope of the wall the thickening begins 3–4 cm away, and over the
  1 cm from X = 23.5 to 24.5 cm the thickness grows by 2.3 mm. The value depends on the place of measurement, but even 2 mm upslope of the
  wall it does not reach the measured value (12.6 mm).
- **Why the thickening comes out too small has not been checked.** One possible reason is that the equation of a thin layer counts only the
  friction of the bed and leaves out the friction on the face of the obstacle. The flow that escapes to the sides along the face is then
  faster, and the thickness upslope smaller. The paper explains the small thicknesses of the two depth-averaged models by the poor
  approximation of depth-averaged equations at a vertical step such as an obstacle. Three-dimensional computations are too thin as well,
  however: OpenFOAM by 8 % and FLOW-3D by 18 % (the paper says that this may be related to the coarse vertical grid).

### Comparison with other models

Table 6 Comparison with the five models of the paper. The first three columns are the thickness upslope of the obstacle (mm), the other four
the errors against the experiments (NRMSE, %). "Final thickness" is the error of the first three columns.

| | No obstacle | 90° | Wall | Advance X | Half width Y | Thickness against time | Final thickness |
|---|---|---|---|---|---|---|---|
| Measured | 7.1 | 10.5 | 15.2 | – | – | – | – |
| **ENCflow** | 7.34 | 9.56 | 11.84 | 9.9 | 8.5 | 6.3 | 18.5 |
| COMSOL (depth-averaged, same thin-layer equation) | 7.32 | 10.01 | 12.20 | 7.1 | 14.1 | 4.6 | 16.1 |
| VolcFlow (depth-averaged) | 7.43 | 10.15 | 12.55 | 7.2 | 25.1 | 3.1 | 14.2 |
| FLOW-3D (three-dimensional) | 6.50 | 11.50 | 12.50 | 6.6 | 11.3 | 7.5 | 15.5 |
| OpenFOAM (three-dimensional) | 7.19 | 10.85 | 14.00 | 2.6 | 7.0 | 28.7 | 6.6 |
| MOLASSES (cellular automaton) | 7.79 | 12.52 | 15.72 | 8.3 | 4.0 | 8.6 | 11.6 |

- **The error of ENCflow is the largest of the six models for the advance and the final thickness, and the third smallest for the half width
  and the thickness against time.** The thickness agrees within 5 % with that of COMSOL, which solves the same equation.
- **Most of the error of the thickness against time comes from the first point (4 seconds).** Without this point it is 2.4 %; on the 0.25 cm
  grid it is 3.6 %.
- **The thickness of MOLASSES is not a prediction.** This model takes the thickness at which the flow starts to move as an input, and the
  paper uses the measured thickness for it.
- **Definition of the error**: the equation of the paper divides the root mean square error by the mean of the measurements. When the values
  for the advance and the half width in its Table 2 are recomputed from the series in the additional data, however, they are reproduced by
  dividing by the range of the measurements (maximum − minimum). The values of ENCflow in this table are computed in the same way. Divided
  by the mean, they are 17.1 % for the advance and 12.4 % for the half width.

## Sensitivity

Computations in which the settings, the grid and the orientation are changed one at a time (`make sens`).

Table 7 Sensitivity. The thickness and the speed are given in the order no obstacle, 90° obstacle, wall. The advance and the half width are
those of the experiment with the wall after 160 seconds (measured 24.47 and 6.77 cm).

| Case (end of the name) | Thickness (mm) | Speed of the front (cm/s) | Advance X (cm) | Half width Y (cm) |
|---|---|---|---|---|
| Measured | 7.1, 10.5, 15.2 | 0.086, 0.078, 0.118 | 24.47 | 6.77 |
| Base (0.5 cm grid) | 7.34, 9.56, 11.84 | 0.078, 0.071, 0.100 | 20.94 | 7.58 |
| 1 cm grid (`_d1`) | 7.34, 9.13, 12.32 | 0.078, 0.071, 0.100 | 20.73 | 7.58 |
| 0.25 cm grid (`_d025`) | 7.34, 9.32, 11.87 | 0.077, 0.071, 0.099 | 20.94 | 7.64 |
| Slope turned 45° from the axes of the grid (`_r45`) | 7.34, 9.52, 11.96 | 0.078, 0.071, 0.100 | 21.10 | 7.72 |
| 4 neighbours (`_diag0`, `lv_diagratio = 0`) | 7.34, 10.07, 12.05 | 0.077, 0.071, 0.099 | 20.83 | 7.57 |
| Horizontal distance and vertical thickness (`_hor`) | 7.05, –, 11.43 | 0.082, –, 0.106 | 21.92 | 7.59 |
| Viscosity 52.0 Pa·s in the experiment with the wall (`_v52`) | –, –, 12.28 | –, –, 0.092 | 19.78 | 7.55 |
| Wall 3 cm thick in the direction of the flow (`_t3`) | –, –, 11.87 | –, –, 0.100 | 20.94 | 7.58 |

- **Size of the grid**: the thickness on the slope without an obstacle and the speed of the front change by only 1 %. Upslope of the obstacles,
  where the thickness varies steeply, it changes by about 5 % with the grid: 9.1–9.6 mm for the 90° obstacle and 11.8–12.3 mm for the wall. It
  is smaller than measured on every grid.
- **Orientation of the grid**: turning the slope by 45° changes the thickness by only 1 %, and the advance and the half width by 2 %.
- **4 neighbours**: the thickness upslope of the 90° obstacle becomes 5 % larger and closer to the measurement. The likely reason is that the
  flow passes less easily where the oblique sides of the obstacle become steps, so the computation has not become better. For the wall the
  change is only 2 %.
- **Horizontal distance and vertical thickness**: without an obstacle the thickness is 3.9 % smaller and the front 6 % faster. In the theory of the
  steady flow from a point, this way of giving the terrain makes the thickness $`\cos^{8/7}\theta`$ times as large (−3.9 % at 15°), which agrees
  with the computation. The advance comes closer to the measurement, but the thickness goes further away.
- **Viscosity of the experiment with the wall**: with 52.0 Pa·s the thickness upslope comes closer to the measurement (−19 %), but the advance goes
  further away (−19 %). Changing the viscosity does not fit both.
- **Time step**: in trial runs with 0.05–1 s, the advance and the half width differed by 0.04 cm or less (these runs are not among the cases of the
  example).

## What this model cannot represent, and the limits of accuracy

- **The thickness upslope of an obstacle comes out too small**, by 9–13 % for the 90° obstacle and by 19–22 % for the wall across the flow (the
  ranges are differences between grids). The measured value divided by the computed one is 1.1–1.3, so when the height of a barrier against a lava
  flow is estimated by computation, add at least this margin. The difference is larger for a barrier across the flow. According to the paper, fully
  three-dimensional models may be more appropriate than depth-averaged ones to judge whether a flow overtops an obstacle.
- **The front is 9–16 % too slow.** A flow may arrive earlier than computed.
- **Cooling, solidification and the yield stress have not been checked.** The syrup neither solidifies by cooling nor has a yield stress. Where a real
  lava flow stops is decided by these. The temperature mode of ENCflow (`f_lvtemp = 1`) and the yield stress (`lv_tauy`) cannot be checked with
  these experiments.
- **These are only three experiments on a slope of 15°.** The original paper also gives values for other slopes, extrusion rates, and angles and sizes
  of the obstacle; they are not compared here.
- **When a steep slope is given by its elevations, the thickness comes out too small.** This example avoids the error by computing in coordinates along
  the slope. It is present in computations on real terrain.
- **The laboratory experiments and real lava flows differ in size.** In the equation of a thin layer, the size of flows on the same slope is
  proportional to $`(\eta Q/\rho g)^{1/4}`$. This length is 7.5 mm in the experiment with the wall, and 0.79 m, 106 times as long, for lava with a
  viscosity of 10³ Pa·s, an effusion rate of 10 m³/s and a density of 2600 kg/m³. The wall 8 cm long corresponds to a barrier 8.5 m long, and the
  thickness of 12–15 mm upslope of it to 1.3–1.6 m. Real lava flows also have cooling, a surface crust and uneven terrain, which this ratio does
  not cover.

## Source of the data and terms of use

The CSV files in `data_dietterich2017/` are values copied from the additional data (Additional file 1, Excel) of the following paper. The paper and the
additional data are published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The name of the source sheet and the meaning of the
columns are written at the top of each file.

- Dietterich, H. R., Lev, E., Chen, J., Richardson, J. A. and Cashman, K. V. (2017): Benchmarking computational fluid
  dynamics models of lava flow simulation for hazard assessment, forecasting, and risk management. *Journal of Applied
  Volcanology*, 6, 9. doi:10.1186/s13617-017-0061-x

The speeds of the front and the viscosity of 52.0 Pa·s for the experiment with the wall are quoted from Table 3 of the supplement of the original paper
on the experiments.

- Dietterich, H. R., Cashman, K. V., Rust, A. C. and Lev, E. (2015): Diverting lava flows in the lab. *Nature Geoscience*,
  8, 494–496. doi:10.1038/ngeo2470

The only changes are that the columns have been renamed and that columns not used here have been left out. The figures and the text of the papers are not
included.

## References

- Lister, J. R. (1992): Viscous flows down an inclined plane from point and line sources. *Journal of Fluid Mechanics*, 242,
  631–653. doi:10.1017/S0022112092002520 (Theory of the spreading of a viscous flow down a slope. The exponents are taken from Dietterich et al. 2017.)
- Smith, P. C. (1973): A similarity solution for slow viscous flow down an inclined plane. *Journal of Fluid Mechanics*, 58,
  275–288. doi:10.1017/S0022112073002594 (Similarity solution of the steady flow from a point.)

## Related documents

- [Lava flows](../../../docs/en/users_guide/lavaflow.md) (equations, settings, temperature mode, what it cannot do)
- [Verification case test/lava](../../../test/lava/en/README.md) (similarity solution of the spreading on a flat bed, thickness at which the flow stops, cooling)
- [Example shield_volcano](../../shield_volcano/en/README.md) (a shield volcano growing by repeated eruptions)
- [Example stratovolcano](../../stratovolcano/en/README.md) (a stratovolcano growing by lava flows, ashfall and erosion, and a lava flow in the temperature mode)
- [List of examples](../../README.en.md)
