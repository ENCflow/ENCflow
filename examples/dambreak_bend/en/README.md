# dambreak_bend — Dam-break flow experiment in a channel with a 90° bend (Soares Frazão and Zech 2002) computed to compare the front, the water level, the receding bore and the velocities with the measurements

English mirror of [examples/dambreak_bend/README.md](../README.md).

This example compares a dam-break flow that meets a right-angle bend with a flume experiment. Soares Frazão and Zech
(2002) suddenly raised the gate of a reservoir and let the water flow into a dry channel. At a 90° bend 3.9 m
downstream the flow hits the outer wall and piles up; part of it travels back towards the reservoir as a bore, and the
rest turns and goes downstream. The experiment isolates the effect of the bend, because one- and two-dimensional
computations had given very different arrival times for a dam break in a valley with many sharp bends. The paper shows
in figures the arrival times of the front (7 points), the water-level profiles along the outer wall (3, 5, 7 and 14 s)
and the surface velocities around the bend (7 s).

The example compares the measured values read from the figures of the paper with a shallow water computation that
divides the width of the channel into 24 cells (2.06 cm grid). The roughness is kept at the value the paper measured in
steady flow (Manning's n = 0.011), and no value is fitted to the measurements.

**Summary of the results**:

- **The arrival times of the front advancing in the dry channel agree with the measurements within 0.11 s at all 7
  points.** The bend delays the front (2.3 m downstream of the centre of the bend it is 0.53 s later than in the
  computation of a straight channel).
- **`f_overfall = 1` is needed, because the step up from the reservoir to the channel (0.33 m) is 16 times the grid
  spacing.** With the default 0 the flow out of the reservoir is throttled to 15 % of the critical flow, the front
  arrives at 2.2–2.7 times the measured times, and the water level in the channel is less than half the measured one.
  `f_front_velocity = 1`, which reduces the lag of the front, is also used (with the default 0 the front lags the
  measurements by about 0.3 s).
- **The bore reflected by the bend recedes later than measured.** Its positions at 5 and 7 s are 0.27 and 0.32 m
  downstream of the measured ones. The two-dimensional computation of the paper lags about as much, and the lag remains
  with cells of half the width. When the friction of the side walls (which ENCflow does not have) is represented by the
  roughness of the cells, the lag decreases to 0.15 and 0.11 m.
- **The water levels on the outer wall differ from the measurements by −30 to +28 mm as averages over each camera
  window** (the mean size of the differences is 12 mm, and the mean measured level is 120 mm). The level on the outer
  wall at the exit of the bend comes out 16–30 mm low at every time.
- **The slow zone downstream of the inner corner of the bend is about half as wide as measured.** The slow
  recirculation in the outer corner does not come out either. A finer grid makes the slow zone still narrower, and the
  diffusion term does not widen it.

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

![Layout of the channel: reservoir, gate and channel with a right-angle bend, and the positions where the water level, the front and the velocity were measured](figs/setup.svg)

This example drew the figure from the dimensions in Fig. 3 of the paper. The coordinates follow Fig. 10 of the paper: X
is the distance from the upstream wall of the reservoir, and Y the distance from its southern wall.

- **Channel**: a rectangular channel 0.495 m wide with glass side walls. A reach of 3.92 m from the gate, a 90° bend
  (a square of 0.495 m) and a reach of 2.92 m follow one another, and the end is a free fall. The bed is taken as
  horizontal (the paper gives a single value for its height).
- **Reservoir**: 2.39 m long and 2.44 m wide, with its bed 0.33 m below the bed of the channel, so there is a step at
  the entrance of the channel.
- **Flow**: water is stored in the reservoir up to 0.25 m above the bed of the channel, the channel is dry, and the
  gate is raised suddenly.
- **Roughness**: Manning's n that the paper measured in steady flow in the channel is 0.011.
- **Measurements** (as described in the paper):
  - Water-level profiles: high-speed cameras beside the channel (40 images per second) film through the glass wall, and
    the water surface is read from the images (Fig. 9). The horizontal axis of the figure is the distance x measured
    along the outer wall from the upstream end of the reservoir (the gate is at 2.39 m and the bend at 6.31–7.30 m).
    There are no values in the bend at 3 s, because splashing makes the water surface unclear.
  - Arrival times of the front: values at 7 points on the axis of the channel (Fig. 11; distances are measured along
    the axis from the gate). The arrival times of the bore receding upstream are also given at 4 points (Fig. 18). The
    paper does not say how the arrival was judged.
  - Velocity: wooden floaters about 10 mm in size on the water surface are filmed from above and tracked to give the
    surface velocity (PTV; Fig. 10 shows the distribution at 7 s). The experiment was repeated under the same
    conditions to accumulate data.
- **Measured values this example uses** (`data_soares2002/`; values the author of this example read from the figures
  of the paper; how they were read and their errors are in "Source of the data and conditions of use"):

  | File | Content |
  |---|---|
  | `profiles.csv` | water-level profiles of Fig. 9 (4 times × polylines of camera windows 1 to 6) |
  | `fronts.csv` | arrival times of the front in Figs. 11 and 18 (7 points) and of the bore in Fig. 18 (4 points) |
  | `velocity.csv` | size of the surface velocity at 7 s in Fig. 10 (ranges of the shading bands along 3 lines) |

The choices made in handling the data are as follows.

- **Horizontal axis of Fig. 9**: the bend is marked at 6.31–7.30 m, so the axis was read as the distance along the outer
  wall (along the axis of the channel it would be 6.31–6.805 m). Biscarini et al. (2010) also use the figure as a
  section along the outer wall.
- **Initial water level**: the paper gives 0.25 m above the bed of the channel, while Biscarini et al. (2010) use
  0.20 m in their computation of the same experiment. With 0.20 m the front arrives 0.2–0.4 s later than measured and
  the levels are lower ("Sensitivity"), so the 0.25 m of the paper is used.
- **Time**: time 0 of the figures of the paper is taken as the moment the gate opens.
- **Two measurements of the bore**: the arrival times in Fig. 18 are 0.9–1.4 s earlier than the positions of the bore in
  the profiles of Fig. 9 (5, 7 and 14 s), so the two measurements of the same bore do not agree. The reason is not
  given, so the computation is compared with both.

## How the input is made

`make_init.py` writes the input of each grid to `input_n24/` (and `input_n12/` and others for the sensitivity runs) and
the settings of each case to `param_<case>.txt` (`param.txt` is the annotated template of the base case bend, and the
other cases are made by replacing its lines).

- **Domain and grid**: X and Y of the paper are taken as east and north of the computation. The channel width of 0.495 m
  is divided into 24 cells, which gives a grid spacing of 2.0625 cm (22444 valid cells). The side walls and the plane of
  the gate lie on cell boundaries. The side walls and everything outside the reservoir are outside the domain (`fn_mask`).
- **Ground elevation**: the bed of the channel is 0 and the bed of the reservoir −0.33 m. The step at the entrance of the
  channel becomes a difference in elevation between adjacent cells.
- **Downstream end**: beyond the end of the channel, a low floor of the same width (elevation −0.30 m, 0.10 m long) is
  added, and the edge of the grid frame is a free outflow (`f_bc_n = 1` of `&list_bound_edge`). This form, with ordinary
  cells beyond the drop, is the one with which [test/brink](../../../test/brink/en/README.md) checks the critical flow at
  a drop.
- **Initial state**: the depth is 0.58 m in the reservoir (the water surface is 0.25 m above the bed of the channel) and
  0 in the channel (`fn_hinit`). The gate opens instantaneously at t = 0.
- **Roughness**: Manning's n = 0.011 in the reservoir and in the channel.
- **Probes**: placed every 0.05 m along the axis of the channel. A probe does not interpolate between cells, so probes are
  placed at the cell centres around each point, and `plot_results.py` averages them with bilinear weights
  (`input_n24/probes.csv`).

## Settings of the computation

| Item | Value |
|---|---|
| Time step | 0.004 s (at most 0.2 times the grid spacing Δx in m; the Courant number stays below 0.70) |
| Simulated time | 16 s |
| `f_overfall` | 1 (default 0) |
| `f_front_velocity` | 1 (default 0) |
| Diffusion term `f_diffusion_term` | off (default) |
| Output | distributions every 1 s, probes every 0.02 s |

Two settings of `&list_enc` differ from the defaults.

- **`f_overfall = 1`**: the step up from the bed of the reservoir to the bed of the channel (0.33 m) is 16 times the grid
  spacing. The default computation applies the gravity correction for steep slopes to the edges of steps as well, so where
  a step is higher than the grid spacing, the discharge over it is smaller than the critical flow. The
  [explanation of overflow and drops](../../../docs/en/users_guide/overflow.md#41-choosing-how-to-represent-a-levee-or-weir)
  recommends `f_overfall = 1` where the step in front is higher than the grid spacing.
- **`f_front_velocity = 1`**: reduces the lag of a front advancing over a dry bed. The number $`\Phi`$ of the explanation
  [lag of the front of inundation advancing onto dry ground](../../../docs/en/users_guide/front_lag.md) (the ratio of the
  distance the front advances to a friction length) is 0.05 in this experiment (depth 0.25 m, n = 0.011, distance
  6.5 m), in the range below 0.1 where the front of the default computation lags by 5 % or more.

The other cases are in "Sensitivity". `straight` is a straight channel of the same length without the bend.

## How to run

```bash
cd examples/dambreak_bend
make              # links to the executables, and input and settings of all cases (make_init.py)
make run          # computes the channel with the right-angle bend (bend) and the straight channel (straight)
make figs         # figures (Japanese and English) and tables (English)
make sens         # the 10 sensitivity cases ("Sensitivity"; optional)
```

`make run` and `make sens` can run cases side by side with `make -j`. On a 4-core computer with 4 cases at a time on
1 thread each (`OMP_NUM_THREADS=1 make -j4 run sens`), a case with 24 cells takes about 4 minutes. The case with 48 cells takes about 10 minutes on 3 threads.

The results are written to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the
finished cases in the figures and tables. `data_soares2002/` is included in the example, so there is no need to read the
paper again.

## Results

The numbers are copied from the tables of `plot_results.py` (printed in English on the screen). The measurements are values
read from the figures of the paper and contain the reading errors ("Source of the data and conditions of use").

![Distribution of the water level (3, 5, 7 and 14 s): the water piles up at the outer wall of the bend and a bore recedes towards the reservoir](figs/map.webp)

The flow reaches the bend at about 1.7 s, hits the outer wall and stops, and the water surface rises close to the level of
the stored water (0.25 m) (up to 0.24 m at 3 s in the computation; in the straight channel the depth at the same place stays
below 0.10 m). The piled-up water splits into a flow going downstream and a bore receding upstream, and the bore comes close
to the reservoir at 14 s.

### Front advancing in the dry channel

![Position and time of the front and the receding bore: measured and computed](figs/fronts.svg)

Table 1 Times when the front arrived at the points on the axis (s). The computed time is when the depth first reaches 5 mm. On
the axis the bend is at 3.92–4.42 m.

| Distance from the gate (m) | 0.39 | 1.85 | 3.34 | 3.81 | 4.48 | 4.96 | 6.49 |
|---|---|---|---|---|---|---|---|
| measured | 0.18 | 0.68 | 1.46 | 1.70 | 1.98 | 2.55 | 3.59 |
| base | 0.16 | 0.79 | 1.46 | 1.68 | 1.91 | 2.49 | 3.49 |
| `f_front_velocity = 0` | 0.17 | 0.93 | 1.69 | 1.93 | 2.23 | 2.86 | 3.90 |
| `f_overfall = 0` | 0.48 | 1.82 | 3.39 | 3.92 | 4.72 | 5.76 | 7.96 |
| straight channel | 0.16 | 0.79 | 1.46 | 1.68 | 1.99 | 2.21 | 2.96 |

- **The base computation agrees with the measurements within 0.11 s at all 7 points.** It is earlier than the measurements at
  most of the points, and 0.10 s earlier at the farthest one.
- **The bend delays the front.** Compared with the straight channel, the arrivals at the 2 points beyond the bend are 0.28 and
  0.53 s later, because the flow stops at the outer wall and is pushed out downstream again.
- **With `f_overfall = 0` the whole flow becomes late and thin.** The flow out of the reservoir over 2–8 s is 0.15 times the
  critical flow set by the water level of the reservoir (0.98 times in the base case). The front arrives at 2.2–2.7 times the
  measured times.
- **With `f_front_velocity = 0` the front is 0.23–0.31 s later than measured** (except at the first point). The flow out of the
  reservoir and the water surface after the front has passed are almost the same as in the base case ("Sensitivity").
- **The time at the 4.48 m point, at the exit of the bend, changes with small differences.** On the axis at 4.50–4.60 m, in the lee of
  the inner corner of the bend, the water arrives later (4.60 m is wetted later than 4.80 m), and the arrival jumps from 1.94 s to
  2.64 s. This point lies just before the jump. The paper does not say how the arrival was judged, so the threshold depth is a choice
  as well: with 2 mm the times at the 7 points change by at most 0.03 s, but with 10 mm this point alone becomes 2.23 s, 0.25 s later
  than measured.

### Water-level profiles

![Water-level profiles along the outer wall (3, 5, 7 and 14 s): measured and computed](figs/profiles.svg)

Table 2 Water level on the outer wall (measured mean / mean of computed − measured, mm). The values are for each camera window,
and the positions of the windows are in the layout figure (window 1 is x = 2.65–3.22 m, and window 5 is 6.91–7.25 m at the exit of
the bend). There are no measurements in windows 4 and 5 at 3 s.

| Time (s) | window 1 | window 2 | window 3 | window 4 | window 5 | window 6 |
|---|---|---|---|---|---|---|
| 3 | 112 / +13 | 87 / +9 | 88 / −5 | – | – | 81 / −15 |
| 5 | 105 / +13 | 98 / +7 | 108 / −12 | 165 / +28 | 196 / −16 | 98 / −3 |
| 7 | 97 / +10 | 89 / +15 | 150 / −14 | 171 / −3 | 188 / −30 | 97 / −8 |
| 14 | 114 / −12 | 121 / +3 | 122 / 0 | 131 / −8 | 138 / −19 | 76 / −10 |

- **In the upstream reach before the bore comes (windows 1 and 2 at 3–7 s) the levels are 7–15 mm high.** The measured water
  surface in window 1 dips at about x = 2.85 m and rises at 3.1 m. This looks like a flow that contracts at the entrance of the
  channel and then spreads, but the computed water surface is almost flat.
- **On the outer wall at the exit of the bend (window 5) the levels are 16–30 mm low at every time.** The measured water surface
  makes a hump along the wall, while the computed one keeps falling from inside the bend downstream.
- **The differences in window 3 and in window 1 at 14 s come from the position of the bore** (next section). In the upstream
  reach after the bore has passed (windows 2 and 3 at 14 s), the levels agree within 3 mm.

### Bore receding upstream

Table 3 Positions and arrival times of the bore. The position is x (the horizontal axis of Fig. 9) where the water surface on the
outer wall is at 0.11 m. The arrival time is when the depth at the point on the axis rises most steeply (set by the difference of
the means over 0.5 s before and after). The differences from the measurements are in brackets.

| | position 5 s (m) | position 7 s (m) | position 14 s (m) | arrival 3.86 m (s) | arrival 3.37 m (s) | arrival 1.81 m (s) | arrival 0.35 m (s) |
|---|---|---|---|---|---|---|---|
| measured | 5.84 | 5.40 | 2.80 | 2.44 | 4.48 | 9.29 | 12.78 |
| base | 6.11 (+0.27) | 5.72 (+0.32) | 3.00 (+0.20) | 4.07 (+1.63) | 6.93 (+2.45) | 11.41 (+2.12) | 14.49 (+1.71) |
| with side-wall friction | 5.99 (+0.15) | 5.51 (+0.11) | already at the gate | 4.01 (+1.57) | 6.39 (+1.91) | 10.33 (+1.04) | 13.21 (+0.43) |

- **The bore of the base computation is 0.2–0.3 m downstream of the measured one.** The two-dimensional computation of the paper
  (4 cm grid) read from Fig. 9 is at 6.12, 5.72 and 2.94 m at 5, 7 and 14 s, almost the same positions as in this example. The
  paper gives as the reason for the lag that the computation includes neither the friction of the side walls nor the contraction
  by the step at the entrance of the channel, and so overestimates the speed of the flow the bore travels against.
- **With the friction of the side walls represented by the roughness of the cells, the lag decreases.** The offsets at 5 and 7 s
  become 0.15 and 0.11 m, but at 14 s the bore has reached the gate earlier than measured. The lag of 1.6 s just after the
  reflection (the point at 3.86 m) does not change, so side-wall friction alone does not explain it.
- **The size of the lag depends on the measurement it is compared with.** The computed bore reaches the measured positions of
  Fig. 9 1.7, 1.1 and 0.4 s after the measurements at 5, 7 and 14 s, but compared with the arrival times of Fig. 18 it is
  1.6–2.5 s late. This is because the two measurements differ from each other by 0.9–1.4 s ("Experiment and data").
- **The computed bore is steep, and the measured one is gentle.** The paper identifies the toe of the measured bore at 7 s in the
  slow surface flow seen at about X = 5.5–5.8 m and writes that the bore is like a breaking wave.

### Velocities in the bend

![Size and direction of the velocity at 7 s: base case and with side-wall friction](figs/bend.webp)

![Size of the velocity at 7 s across the channel downstream of the bend and along the axis upstream: measured ranges and computed values](figs/velocity.svg)

The grey bands are the measured ranges (the shading bands of the figure of the paper), and the lines are the computed depth-averaged
velocities. The measurements are surface velocities, so the two are not strictly the same quantity.

- **The size of the fast flow roughly agrees with the measured ranges.** On the axis upstream of the bore (X = 5.13–5.45 m) it is
  1.24 m/s against the measured 1.10–1.47 m/s. In the outer half of the channel at Y = 1.4 m downstream of the bend it is
  1.27–1.31 m/s against the measured 1.22–1.47 m/s.
- **Inside the bend the velocity on the axis is lower than measured.** On the axis downstream of the bore (X = 5.79–6.30 m) it agrees,
  0.55–0.65 m/s against the measured 0.45–0.70 m/s, but inside the bend (X = 6.30–6.66 m) it is 0.33–0.59 m/s against the measured
  0.70–0.95 m/s. A finer grid does not change this.
- **The slow flow downstream of the inner wall is not wide enough.** The width of the zone slower than 0.7 m/s is 0.06 and 0.05 m at
  Y = 1.2 and 1.4 m against the measured 0.10 and 0.11 m. In the computation the flow leaves the wall at the inner corner and
  returns to it a short way downstream.
- **The recirculation in the outer corner does not come out.** The paper identifies slow recirculations in the outer corner and
  downstream of the inner wall, but in the outer corner of the computation the flow just turns along the walls. With side-wall
  friction, a reverse flow of about 0.2 m/s appears in the corner.

## Sensitivity

These are computations in which one setting, grid or orientation is changed at a time (`make sens`).

| Case | What is changed |
|---|---|
| `bend_ov0` | the treatment of flow over steps `f_overfall` set back to the default 0 |
| `bend_fv0` | the treatment of the front `f_front_velocity` set back to the default 0 |
| `bend_n3`, `bend_n6`, `bend_n12`, `bend_n48` | the width of the channel divided into 3, 6, 12 and 48 cells (16.5, 8.25, 4.12 and 1.03 cm grids) |
| `bend_r30` | the channel rotated by 30° from the axes of the grid (the side walls become staircases) |
| `bend_wall` | the friction of the side walls represented by the roughness of the cells next to them |
| `bend_nu` | the diffusion term of the momentum equation included (`f_diffusion_term = 2`, zero-equation model) |
| `bend_h20` | the initial water surface at 0.20 m above the bed of the channel |

For the friction of the side walls, friction with the same n is assumed on the faces of the side walls, and the roughness of the
cells next to the walls is set to the following value. It is a simplification of this example's own, derived from the friction force
of the bed being proportional to $`n^2`$ and the area subject to friction being the sum of the bed and the side walls.

```math
n' = n \sqrt{1 + m\,\frac{h_w}{\Delta x}}
```

$`m`$ is the number of side walls the cell touches, $`h_w`$ is a representative depth (0.10 m), and $`\Delta x`$ is the grid spacing.
The roughness of the cells next to a wall becomes 0.027.

![Sensitivity: water-level profiles along the outer wall at 7 s (grid, step and front settings, orientation and side-wall friction, diffusion term and initial level)](figs/sens.svg)

Table 4 Sensitivity. The arrival is that of the front at the point 6.49 m along the axis, the bore is its position on the outer wall, the
level difference is the mean size of the 22 differences of Table 2, the outflow is the ratio of the flow out of the reservoir to the
critical flow over 2–8 s, and the widths of the slow flow are the values at Y = 1.2 and 1.4 m at 7 s.

| Case | arrival of the front (s) | bore 7 s (m) | bore 14 s (m) | level difference (mm) | outflow ratio | width of the slow flow (m) |
|---|---|---|---|---|---|---|
| measured | 3.59 | 5.40 | 2.80 | – | – | 0.10, 0.11 |
| base (24 cells) | 3.49 | 5.72 | 3.00 | 12 | 0.98 | 0.06, 0.05 |
| `f_overfall = 0` | 7.96 | – | – | 84 | 0.15 | 0.13, 0.09 |
| `f_front_velocity = 0` | 3.90 | 5.68 | 2.89 | 11 | 0.98 | 0.06, 0.05 |
| 3 cells | 3.51 | 5.69 | 4.62 | 15 | 1.05 | 0.08, 0.08 |
| 6 cells | 3.49 | 5.87 | 4.03 | 14 | 1.01 | 0.04, 0.04 |
| 12 cells | 3.49 | 5.77 | 3.35 | 13 | 1.00 | 0.02, 0.05 |
| 48 cells | 3.47 | 5.69 | 2.81 | 11 | 0.97 | 0.01, 0.03 |
| rotated by 30° | 3.61 | 5.67 | 2.75 | 12 | 0.96 | 0.07, 0.07 |
| side-wall friction | 3.54 | 5.51 | already at the gate | 12 | 0.98 | 0.08, 0.05 |
| diffusion term | 3.49 | 5.73 | 3.02 | 12 | 0.98 | 0.06, 0.05 |
| initial level 0.20 m | 3.96 | 5.89 | – | 24 | 0.99 | 0.05, 0.04 |

- **Grid**: the arrival of the front at the point at 6.49 m hardly changes with the grid (3.47–3.51 s for 3 to 48 cells). The bore
  recedes more slowly on coarser grids (its position at 14 s is 4.62, 4.03, 3.35, 3.00 and 2.81 m for 3, 6, 12, 24 and 48 cells). With
  3 and 6 cells the water surface does not rise steeply, so the arrival cannot be set except just upstream of the bend. With 48 cells the
  position at 14 s agrees with the measurement (2.80 m), but the lag at 5 and 7 s (0.28 and 0.29 m) remains. The slow zone downstream of
  the bend becomes still narrower with 48 cells.
- **Settings of the step and the front**: with `f_overfall = 0` the water level in the channel is 84 mm lower on average, and the water
  surface on the outer wall never reaches 0.11 m. With `f_front_velocity = 0` hardly anything but the front changes.
- **Orientation relative to the grid**: even at 30°, where the side walls become staircases, the arrival of the front differs by at most
  0.12 s and the position of the bore by at most 0.25 m. The staircase makes the water surface along the wall wavy by about ±2 cm.
- **Side-wall friction**: the bore moves closer to the measurements ("Bore receding upstream"). The arrival of the front changes by only
  0.05 s.
- **Diffusion term**: the arrival of the front changes by only 0.01 s and the position of the bore by only 0.02 m, and the slow zone
  downstream of the bend does not widen.
- **Initial level 0.20 m**: the front is 0.01–0.37 s later than measured and the water level 24 mm lower on average. The 0.25 m of the
  paper agrees better with the measurements.

## What this model cannot represent, and the limits of accuracy

- **The receding bore lags behind the measurements.** It is 0.2–0.3 m behind the positions of Fig. 9 and 1.6–2.5 s behind the
  arrival times of Fig. 18 ("Bore receding upstream"). The lag at 5 and 7 s appears in the two-dimensional computation of the
  paper and in the computation with cells of half the width as well, so it is considered a limit common to shallow water
  computations. The position at 14 s changes with the grid and agrees with the measurement with 48 cells (with the 24 cells
  of the base case it still depends on the grid).
- **The friction of the side walls is not in the computation.** The friction of ENCflow acts only on the bed. In this experiment, where
  the ratio of the depth to the width of the channel is about 0.2, the area of the side walls is about 40 % of that of the bed, and its
  effect is visible. Representing it by the roughness is a simplification of this example and does not give the right distribution of
  the velocity near the walls.
- **Horizontal recirculations are not represented.** The slow flow downstream of the inner wall is about half as wide as measured, and
  the recirculation in the outer corner does not come out. The paper attributes this to the missing exchange of momentum by horizontal
  turbulence. Including the diffusion term of ENCflow (zero-equation model) does not change it, and a finer grid makes the slow zone
  still narrower.
- **The water level on the outer wall at the exit of the bend comes out 16–30 mm low.** The cause has not been examined.
- **The vertical structure is not represented.** The shallow water equations assume hydrostatic pressure, so the splash just after the flow
  hits the wall, the breaking front of the bore and the flow just above the step at the entrance of the channel are not represented.
- **The gate opens instantaneously.** The paper does not say how long the gate took to open. The arrival time at the first point (0.39 m)
  contains this uncertainty.
- **Errors of the measured values.** The measurements are values read from the figures of the paper and contain reading errors of about
  3 mm in water level, 0.01 m in position and 0.02 s in time. The paper does not say how the arrival of the front was judged, and the
  point at the exit of the bend changes by 0.3 s with the threshold depth. The velocities are ranges read from the shading bands. For
  the bore, the profiles of Fig. 9 and the arrival times of Fig. 18 differ by 0.9–1.4 s.
- **This is a comparison with one experiment.** The same accuracy is not guaranteed for channels with other bend angles, depths and
  widths. In a computation of a real valley, the resolution of the terrain and the uncertainty of the roughness matter more.

## Source of the data and conditions of use

The CSV files in `data_soares2002/` are values the author of this example read from the measurements drawn in the figures of the
following paper. The figures and text of the paper are not included.

- Soares Frazão, S. and Zech, Y. (2002): Dam break in channels with 90° bend. *Journal of Hydraulic Engineering*, 128(11),
  956–968. doi:10.1061/(ASCE)0733-9429(2002)128:11(956)

- **How the values were read**: the figures in the PDF of the paper are images, not vector graphics. The pixels were converted to
  coordinates with the tick marks of the axes.
  - Water-level profiles (Fig. 9): the centre line of the thick line of the measurements was found by image processing and thinned to a
    polyline. One pixel is 8 mm in x and 1 mm in z, and the errors are about 0.01 m in x and 3 mm in z. Fig. 17, which draws the same
    measurements, was read separately, and the RMS of the differences in z is 1 mm.
  - Front and bore (Figs. 11 and 18): the centres of the diamond markers were read. The front is the mean of the two figures, which
    differ by at most 0.011 m in x and 0.018 s in t.
  - Velocity (Fig. 10): the boundaries of the shading bands (8 levels) were read along the sections Y = 1.2 and 1.4 m downstream of the
    bend and along the axis Y = 0.69 m upstream. The errors are about 0.01 m in position and 0.03 m/s in the speed at the boundaries of
    the bands.
- **Use**: the values read are used to compare, with the source cited, with the experimental results shown in the figures of the paper.
  They are not reproductions of the figures. The figures and text of the paper can be seen on the page of the publisher (ASCE; the doi
  above). Their copyright belongs to ASCE, and the licence of this example does not cover them.

## References

- Biscarini, C., Di Francesco, S. and Manciola, P. (2010): CFD modelling approach for dam break flow studies. *Hydrology and Earth
  System Sciences*, 14, 705–718. doi:10.5194/hess-14-705-2010 (Compares shallow water and three-dimensional computations of the same
  experiment. Uses the measurements of Fig. 9 as a section along the outer wall.)

## Related documents

- [Overflow and drops](../../../docs/en/users_guide/overflow.md) (treatment of steps of the grid, the definition of `f_overfall` and where to use it)
- [Lag of the front of inundation advancing onto dry ground](../../../docs/en/users_guide/front_lag.md) (why the front lags, and how to use `f_front_velocity`)
- [Shallow water flow](../../../docs/en/users_guide/swflow.md) (list and defaults of the parameters of `&list_enc`)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (free outflow on the edges)
- [Verification case test/dryfront](../../../test/dryfront/en/README.md) (check of the front of a dam break on a dry bed)
- [Verification case test/brink](../../../test/brink/en/README.md) (the drop at the end of a channel)
- [Example breach_forest](../../breach_forest/en/README.md) (flume experiment of a flow spreading over a dry floor from a suddenly opened gate)
- [Example toce_urban](../../toce_urban/en/README.md) (hydraulic experiment of a sudden flood flowing through buildings)
- [Example tsunami_meander](../../tsunami_meander/en/README.md) (hydraulic experiment of a bore travelling up a meandering channel)
- [List of examples](../../README.en.md)
