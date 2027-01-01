# tsunami_debris — boxes carried by a tsunami, compared with a wave-basin experiment

English mirror of [examples/tsunami_debris/README.md](../README.md).

A tsunami carries away the timber of destroyed houses, cars, containers and so on. ENCflow does not follow such debris piece by piece. It
treats debris as a volume per unit area and carries it at the velocity of the water (`fn_bldgdebris`). This example compares that
calculation with an experiment at Oregon State University, in which the motion of boxes in a wave basin was filmed (Rueben et al. 2014).
A calculation that moves the boxes one by one, coupled from outside through BMI, is compared with the same experiment.

The experiment is a model of a coast at a scale of about 1:20. One, four or nine boxes with sides of 0.6 m stand on a flat section 1 m
above the basin floor, and a single wave representing a tsunami runs over them. Two things are compared: the flow without boxes (bore
front, depth and velocity) and the position of the boxes. For the position, the mean of the box centres is compared with the centroid of
the computed debris.

**Summary of the results**:

- **The flow without boxes agrees well.** On the flat section the bore front passes within 0.3 s of the measured times. The largest depth
  just seaward of the flat section is within 5 %.
- **The computed debris arrives before the boxes.** It passes the middle of the flat section (x = 39 m) 0.9, 1.6 and 2.5 s earlier than 1,
  4 and 9 boxes. In the experiment, more boxes lag more. In the calculation, the number of boxes makes no difference.
- **The main reason is that the calculation leaves out the inertia of the boxes.** Boxes take time to approach the velocity of the water.
  When the equation of motion of the group of boxes, taken as one body, is solved in the computed flow, the error of the position up to
  41 s falls from 1.3 to 2.5 m for the computed debris to 0.2 to 0.3 m. This error depends on how the bore front is computed, however: with
  another grid or another setting of the front it can reach 1.1 to 1.3 m.
- **On their way back to the sea, the boxes move at the velocity of the water.** The measured boxes and the computed water differ by at
  most 0.03 m/s on average. Carrying debris at the velocity of the water is adequate where the flow changes slowly.
- **A fixed box (an obstacle) shortens the distance travelled in the calculation, too.** The way boxes get caught on it is not represented,
  however, and the computed debris travels 1.5 times the measured distance.
- **The sideways spreading does not appear in the calculation.** Across the direction of the wave, 4 boxes spread to a standard deviation of
  1.5 m, whereas the computed debris stays at 0.4 m.
- **When the boxes are moved one by one, the shoreward motion agrees.** With the force of the boxes on the water included, the error of the
  mean position is 0.2 m in the three layouts without the fixed box (0.3 to 0.5 m in the flows computed with another grid or another setting
  of the front). The coefficients come from the literature and are not fitted to the experiment. The sideways spreading, however, is only
  40 to 70 % of the measured one, and the way back to the sea and the positions of the single boxes around the fixed box do not agree.

At prototype scale the lag is a smaller share of the distance. For a body 5 m long, the estimated lag is 44 m (9 %) while the water
advances 500 m ([estimate of the lag](../../../docs/en/users_guide/bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water)).

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [Setup of the calculation](#setup-of-the-calculation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Moving the boxes one by one (BMI)](#moving-the-boxes-one-by-one-bmi)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Sources and terms of use of the data](#sources-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## Experiment and data

![Plan and section of the basin, positions of the instruments and layouts of the boxes](figs/setup.svg)

The experiment was made in a wave basin at Oregon State University (48.8 m long, 26.5 m wide and 2.1 m deep). Positions are given by the
distance x from the neutral position of the wavemaker towards the shore, and the distance y from the centreline of the basin.

- **Shape of the coast**: the floor offshore is flat, with a water depth of 0.906 m. It rises at 1:15 from x = 10 m and at 1:30 from 17.5 m
  to a flat section 1 m high from 32.5 m onwards. The flat section is dry at first. The floor is smooth concrete.
- **Width**: shoreward of x = 17.5 m the basin is divided by walls. The boxes stand in a section 8.4 m wide.
- **Wave**: the wavemaker is pushed forward once, by 2 m at up to 0.81 m/s. The wave breaks on the slope into a bore and reaches the boxes
  at about 33.7 s. Times are those of the records of the experiment.
- **Boxes**: plywood 12.7 mm thick, sides of 0.6 m, 0.4 m high and 14.5 kg. They float with a draft of 4.0 cm. They simply stand on the
  floor and are not fastened.
- **Rubble at the far end**: to reduce the reflection, rubble about 5 cm in diameter is piled up from x = 42.2 m to the end wall (43.75 m).

Table 1. Layouts of the boxes. Their positions are in the lower part of the figure.

| Case | Configuration in the paper | Boxes free to move | Fixed box | Number of trials |
|---|---|---|---|---|
| `box1` | 1 | 1 | none | 1 |
| `box4` | 3 | 4 (2 × 2) | none | 1 |
| `box9` | 7 | 9 (3 × 3) | none | 1 |
| `box4f` | 4 | 4 (2 × 2) | 1, touching a shoreward corner | 6 |

The boxes stand side by side without gaps. `box4f` was repeated 6 times under the same conditions, which gives a measure of the scatter of
the experiment.

Table 2. Measurements used for the comparison.

| Measurement | Position | Content |
|---|---|---|
| Wave gauges WG2, WG4 and WG6 | x = 2.26, 9.55 and 19.22 m | Water level up to the slope. WG2 is the seaward boundary of the calculation |
| Ultrasonic depth gauges USWG3 and USWG4 | x = 30.68 and 31.89 m | Depth just seaward of the flat section |
| Velocity meter ADV2 | x = 31.89 m | Velocity. Air bubbles prevent measurements at the bore front |
| Video from above (without boxes) | the flat section and just seaward of it | Position of the bore front (mean of 5 trials), and surface velocity at x = 31.89 m |
| Video from above (with boxes) | the flat section | Position of the box centres (every 0.5 s, in steps of 0.02 m) |

The levels, depths and velocities are those of a single trial without boxes.

**Unit of the wave gauges**: the header of the published values of WG2, WG4 and WG6 says m, but their maxima are 1.1 to 1.7, which is too
large for water levels in a basin with 0.9 m of water. This example takes them as voltages before conversion and multiplies them by
0.232 m/V. With this factor the record of WG2 agrees best with the wave calculated from the motion of the wavemaker (root mean square error
0.5 cm). The same comparison at WG4 gives 0.251 m/V, so the factor is uncertain by nearly 10 % (±5 % is tried under
[Sensitivity](#sensitivity)).

The wave is calculated from the motion of the wavemaker with the theory of a long wave entering still water (a simple wave). The velocity
$`U`$ of the water at the wavemaker sets the wave celerity $`c = \sqrt{g h_0} + U/2`$ and the depth $`c^2/g`$, and this state travels
shoreward at the speed $`\sqrt{g h_0} + 3U/2`$ ($`h_0`$ is the still-water depth).

## How the input is made

`make_init.py` makes the input.

- **Offshore wave**: the calculated area extends from the position of WG2 (x = 2.26 m) to the end wall. The water level of WG2 is given to
  the westernmost cells. Seaward of x = 17.5 m, too, only a strip 8.4 m wide is calculated, and the wave is taken as uniform across it.
- **Boxes**: the volume of the boxes per unit area (0.4 m³/m² where there are boxes) is given as the source of the debris (building stock).
  Once the depth exceeds the draft of 4.0 cm, all of it in that cell starts to move.
- **Fixed box**: it is taken out of the calculated area. Neither water nor debris can pass.
- **Rubble at the far end**: it is represented by a porosity of 0.4 (assumed) and a resistance proportional to the square of the velocity.
  The coefficient is chosen to equal the term with the square of the velocity in the formula for flow through packed beds of Ergun (1952):
  $`C_D a = 3.5\,(1 - p)/d = 42\ \mathrm{m^{-1}}`$, where $`p`$ is the porosity and $`d`$ the diameter of 0.05 m.
- **Boxes moved one by one**: a list of the position, size and mass of the boxes (`bodies_<layout>.csv`) and a list of the rectangles that stop
  them (`fixed_<layout>.csv`: the fixed box, the rubble at the far end and the two side walls). Only the
  [calculation that moves the boxes one by one](#moving-the-boxes-one-by-one-bmi) uses them.

## Setup of the calculation

Table 3. Setup of the calculation. The annotated settings are in [param.txt](../param.txt) (comments in Japanese).

| Item | Value |
|---|---|
| Grid | 10 cm (415 × 84 cells) |
| Time step | 0.0125 s (Courant number up to 0.59) |
| Calculated times | 20 to 60 s |
| Roughness coefficient | 0.010 (0.008 to 0.010 from a concrete roughness of 0.1 to 0.3 mm) |
| Setting for a front advancing over dry ground | default (`f_front_velocity = 0`). The result with 1 is under [Sensitivity](#sensitivity) |
| Debris starts to move when | the depth exceeds the draft (4.0 cm). All of it moves at once |
| Debris stops when | the depth is less than the draft. It stops at once |
| Stopped debris moves again when | the depth exceeds 1.05 times the draft. It moves at once |
| Effect of the debris on the flow | none |

The settings of the debris express directly that a box floats and moves at the velocity of the water. None of the values was fitted to the
experiment.

## How to run

numpy and matplotlib are needed (and Pillow for saving the figures).

```bash
cd examples/tsunami_debris
```

```bash
make            # make the input and the settings
```

```bash
make run        # the 4 cases of Table 1 (about 1.5 minutes each with 4 threads)
```

```bash
make sens       # the 10 sensitivity cases (about 12 minutes for the 5 cm grid)
```

```bash
make bmi        # the 14 cases that move the boxes one by one (about 2 minutes each; the 2 cases on the 5 cm grid about 12 minutes each)
```

```bash
make figs       # figures (Japanese and English) and tables (printed in English)
```

`make bmi` builds the shared library of BMI before the calculation. The figures of the boxes moved one by one are drawn only when the results of
`make bmi` exist.

## Results

### The flow without boxes

![Conversion of the offshore wave gauge, and computed and measured level, depth and velocity](figs/wave.svg)

Table 4. Largest level or depth and time of arrival (measured / computed).

| Instrument | Position | Maximum (m) | Time of arrival (s) |
|---|---|---|---|
| WG4 | x = 9.55 m | 0.259 / 0.271 | 24.7 / 24.8 |
| WG6 | x = 19.22 m | 0.397 / 0.301 | 28.1 / 28.3 |
| USWG3 | x = 30.68 m | 0.158 / 0.151 | 32.4 / 32.3 |
| USWG4 | x = 31.89 m | 0.131 / 0.126 | 32.7 / 32.6 |

The time of arrival is when the level exceeds 2 cm at the wave gauges, and when the depth exceeds 5 mm at the depth gauges.

- **The depth just seaward of the flat section agrees well.** The root mean square error from 24 to 45 s is 1.2 cm at USWG3 and 0.7 cm at
  USWG4.
- **The velocity agrees, too.** The mean velocity at x = 31.89 m is 0.50 m/s measured and 0.59 m/s computed while the water moves shoreward
  (33.5 to 42 s), and −0.94 and −1.05 m/s while it returns to the sea (49 to 56 s). The surface velocity read from the video is 1.78 m/s,
  averaged over 33.4 to 35.2 s; the computed velocity is 1.69 m/s.
- **The crest of the breaking wave comes out too low.** At WG6, halfway up the slope, it is 0.30 m instead of the measured 0.40 m. The
  shallow-water equations of this calculation cannot represent a steep crest.

Table 5. Time at which the bore front passes (s).

| x (m) | 31 | 33 | 35 | 37 | 39 | 41 |
|---|---|---|---|---|---|---|
| Measured | 32.5 | 33.1 | 33.9 | 34.7 | 35.6 | 36.5 |
| Computed (reference) | 32.5 | 33.1 | 33.9 | 34.8 | 35.8 | 36.8 |
| Computed (setting that reduces the lag of the front, `box4_front`) | 32.4 | 33.0 | 33.8 | 34.5 | 35.3 | 36.2 |

The mean speed of the front from x = 33 to 41 m is 2.4 m/s measured and 2.2 m/s in the reference calculation, which falls behind little by
little. The lag of a thin front advancing over dry ground is a property of this calculation
([lag of an advancing front](../../../docs/en/users_guide/front_lag.md)). With the setting that reduces the lag (`f_front_velocity = 1`), the
front becomes too fast instead (2.5 m/s).

### Positions of the boxes and the debris

![Bore front and cross-shore position of the boxes and the debris over time](figs/track.svg)

Table 6. Position x (m) of the mean of the boxes (measured) and of the centroid of the debris (computed).

| Case | Start | | 36 s | 38 s | 40 s | 57 s | Farthest | Passes x = 39 m at (s) |
|---|---|---|---|---|---|---|---|---|
| 1 box | 34.64 | measured | 37.4 | 40.5 | 41.6 | 38.9 | 41.6 | 36.9 |
| | | computed | 38.9 | 42.2 | 42.5 | 42.4 | 43.0 | 36.0 |
| 4 boxes | 34.94 | measured | 36.9 | 39.5 | 41.3 | 38.4 | 41.4 | 37.6 |
| | | computed | 38.9 | 42.2 | 42.5 | 42.4 | 42.9 | 36.0 |
| 9 boxes | 35.24 | measured | 36.3 | 38.4 | 40.5 | 37.9 | 40.8 | 38.6 |
| | | computed | 39.0 | 42.1 | 42.5 | 42.4 | 42.9 | 36.0 |
| 4 boxes and a fixed box | 34.94 | measured | 36.1 | 37.9 | 39.1 | 34.9 | 39.4 | 39.8 |
| | | computed | 38.4 | 41.2 | 41.5 | 40.5 | 41.6 | 36.4 |

- **The computed debris travels just behind the bore front.** It passes x = 39 m 0.3 s after the computed front. The boxes of the experiment
  pass it 1.4 to 3.0 s after the front.
- **The effect of the number of boxes does not appear in the calculation.** In the experiment 1, 4 and 9 boxes are slower in this order and
  their farthest position is less far. In the calculation they are all the same.
- **The computed debris enters the rubble.** Its centroid reaches 42.9 to 43.0 m. Real boxes cannot enter the rubble.
- **The computed debris returns over a shorter distance.** It stays in and in front of the rubble and returns only 0.5 m by 57 s. The boxes of
  the experiment return 2.7 to 2.9 m (4.5 m with the fixed box).

![Distribution of the debris and the measured box centres](figs/maps.webp)

- **The computed debris gathers in a narrow band.** Just behind the front, the volume per unit area exceeds 40 cm, the height of the boxes. A
  distribution of volume has no size as a real box does, and can pile up in one place.
- **The boxes spread sideways, but the computed debris does not.** At 40 s the standard deviation of y is 1.5 m for 4 boxes and 1.8 m for 9. In
  the calculation it is 0.4 and 0.5 m, almost the same as at the start. Seen from the starting points, the farthest positions of all 4 and
  all 9 boxes of the experiment lie within ±22.5° of the shoreward direction. This is as large as the fan proposed from surveys of containers
  and ships that drifted from ports in the 2011 tsunami
  ([explanation](../../../docs/en/users_guide/bldgdebris_models.md#61-a-body-pushed-by-water-lags-behind-the-water)).

### Velocities of the boxes and of the water

Table 7. Velocity of the measured boxes / velocity of the computed water at the same time and place (m/s). Means of the values of each box
every 0.5 s.

| Time (s) | 1 box | 4 boxes | 9 boxes |
|---|---|---|---|
| 33.5 to 35 | 1.02 / 2.36 | 0.78 / 2.31 | 0.34 / 2.34 |
| 35 to 37 | 1.64 / 1.95 | 1.23 / 1.95 | 0.81 / 2.00 |
| 37 to 39 | 1.25 / 1.54 | 1.33 / 1.48 | 1.10 / 1.60 |
| 41 to 48 | −0.15 / −0.12 | −0.17 / −0.14 | −0.16 / −0.18 |
| 48 to 54 | −0.22 / −0.22 | −0.25 / −0.24 | −0.26 / −0.28 |

For a few seconds after the bore hits them, the boxes move much more slowly than the water. The measurements alone show this, too: at about
the same time, the surface velocity a little further seaward (x = 31.89 m) is 1.8 m/s and that of the boxes 0.3 to 1.0 m/s. On the way back
to the sea, the boxes and the water have almost the same velocity, whatever the number of boxes. The flow changes slowly during this time, and
the boxes keep up with the water.

### Why the boxes lag

![Position and velocity of the boxes: measured, equation of motion, and computed debris](figs/inertia.svg)

The lag can be explained by taking the group of boxes as one body and moving it with the forces of the water. The equation used is the
Morison equation for a moving body.

```math
\bigl(m + (C_M - 1)\,m_w\bigr)\,\frac{dV}{dt}
= \frac{1}{2}\,\rho\,C_D B d\,\lvert u - V\rvert\,(u - V)
- C_M\,m_w\,g\,\frac{\partial h}{\partial x}
- \mu\,(m - m_w)\,g\,\frac{V}{\lvert V\rvert}
```

$`V`$ is the velocity of the boxes, $`m`$ their mass, $`m_w`$ the mass of the water they displace, $`B`$ the width of the group, $`d`$ the
submerged depth, and $`u`$ and $`h`$ the velocity and depth of the water around the boxes. The right-hand side consists of the push of the
water (drag), the push of the slope of the water surface, and the friction with the floor. For $`u`$ and $`h`$, values of this calculation
every 0.05 s are used.

The coefficients are values used in models of tsunami debris (drag coefficient $`C_D = 1.5`$, inertia coefficient $`C_M = 1.75`$, friction
coefficient $`\mu = 0.3`$; Takabatake et al. 2021). They were not fitted to the experiment.

Table 8. Time at which the mean position passes x = 39 m (s). In brackets, the root mean square error of the position from 33.5 to 41 s (m).
"—" means not calculated.

| Flow | | 1 box | 4 boxes | 9 boxes |
|---|---|---|---|---|
| — | measured | 36.9 | 37.6 | 38.6 |
| Reference (10 cm grid) | computed debris | 36.0 (1.3) | 36.0 (1.8) | 36.0 (2.5) |
| | equation of motion of the boxes | 37.2 (0.3) | 37.6 (0.2) | 38.1 (0.3) |
| 5 cm grid | computed debris | — | 36.2 (1.7) | — |
| | equation of motion of the boxes | 36.2 (1.1) | 37.4 (0.3) | 38.7 (0.1) |
| 20 cm grid | computed debris | — | 35.6 (2.3) | — |
| | equation of motion of the boxes | 36.2 (1.1) | 36.7 (1.1) | 37.1 (1.2) |
| Setting with a faster front | computed debris | — | 35.6 (2.1) | — |
| | equation of motion of the boxes | 36.1 (1.2) | 36.6 (1.2) | 37.0 (1.3) |

- **In the reference flow, the shoreward motion agrees well.** More boxes are slower here, too. The longer the group is in the cross-shore
  direction, the heavier it is for the area on which the water pushes.
- **The result depends on how the bore front is computed.** In the flows whose front arrives 0.2 to 0.3 s earlier than measured (20 cm grid, and
  the setting with a faster front, `f_front_velocity = 1`), the error is 1.1 to 1.3 m. The boxes pass x = 39 m 0.8 to 1.5 s earlier than
  measured, and just seaward of the rubble the reflected water pushes them back. The front of the reference calculation, on the other hand, is
  0.2 s late, so it cannot be said which flow is closer to the experiment.
- **A single box also depends on the shape of the front.** In the flow on the 5 cm grid, only the single box has an error of 1.1 m. The steep
  water surface at the front pushes it, so that it speeds up and catches up with the front. On the reference grid the water surface at the front
  is gentler, and this does not happen. The good agreement of the single box in the reference flow is partly due to this difference.
- **In every flow, the error for 4 boxes is smaller than that of the computed debris.** With another roughness, another factor of the offshore
  level or another representation of the rubble, it is 0.1 to 0.6 m whatever the number of boxes. The order, more boxes being slower, is right
  in all flows.
- **The way back does not agree.** The position at 57 s is 2 to 3 m away from the measured one. The paper, too, reports that the way back
  varies from trial to trial.
- **With other coefficients, the error in the reference flow ranges from 0.1 to 0.7 m** (drag coefficient 1.2 to 2, inertia coefficient 1.5 to
  2.75, friction coefficient 0.2 to 0.4). No single set is the best for all three cases.

The debris calculation of ENCflow does not include this inertia. The formula for how far a body lags behind water that flows at a constant
velocity, and estimates at prototype scale, are in the
[explanation](../../../docs/en/users_guide/bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water). The results of moving
the boxes one by one with the same equation of motion are in [a later section](#moving-the-boxes-one-by-one-bmi).

### With a fixed box

In the experiment, the 2 boxes seaward of the fixed box are caught on it and start to move about 1.5 s later than the other 2. The mean of the
farthest positions is 39.4 m, 1.9 m less than without the fixed box.

In the calculation, too, the farthest position of the centroid is 1.3 m less far. The direction is right, but the reason is different. The
computed debris is hardly caught on the fixed box; 14 % of it stops and stays in shallow water within 3 m behind the box. The rest advances as
fast as without the fixed box, and the centroid travels 1.5 times the measured distance.

The 6 trials differ by 0.5 m in the farthest position (39.1 to 39.6 m) and by 1.4 m at 57 s (34.2 to 35.6 m). The differences between the
calculation and the measurements (2.2 and 5.6 m) are much larger than this scatter, so they are not a matter of chance.

## Sensitivity

![Position of the centroid of the debris in the sensitivity cases](figs/sens.svg)

Table 9. Sensitivity (4 boxes). Apart from the time of the front, the values are positions x of the centroid of the debris (m).

| Case | What is changed | Front reaches x = 39 m at (s) | 36 s | 38 s | Farthest | 57 s |
|---|---|---|---|---|---|---|
| (measured) | — | 35.6 | 36.9 | 39.5 | 41.4 | 38.4 |
| `box4` | reference calculation | 35.8 | 38.9 | 42.2 | 42.9 | 42.4 |
| `box4_dx20` | 20 cm grid | 35.4 | 39.9 | 42.3 | 43.1 | 42.6 |
| `box4_dx5` | 5 cm grid | 36.0 | 38.7 | 42.1 | 43.2 | 42.9 |
| `box4_front` | setting with a faster bore front (`f_front_velocity = 1`) | 35.3 | 39.8 | 42.2 | 42.6 | 41.9 |
| `box4_n012` | roughness coefficient 0.012 | 35.9 | 39.0 | 42.2 | 43.2 | 42.9 |
| `box4_wave95` | conversion factor of the offshore wave gauge × 0.95 | 36.0 | 38.6 | 41.8 | 42.8 | 42.3 |
| `box4_wave105` | the same × 1.05 | 35.5 | 39.4 | 42.3 | 43.1 | 42.5 |
| `box4_wall` | a wall at the front of the rubble instead of the rubble | 35.8 | 38.9 | 42.1 | 42.1 | 40.9 |
| `box4_crit10` | debris starts to move at a depth of 0.10 m | 35.8 | 34.9 | 34.9 | 34.9 | 34.9 |
| `box4_nofloat` | stopped debris does not move again | 35.8 | 35.7 | 35.8 | 35.8 | 35.8 |
| `box4_slowstop` | rates of stopping and moving again as in the defaults of ENCflow | 35.8 | 38.9 | 41.5 | 42.4 | 42.2 |

- **Whatever is changed in the flow, the debris is ahead of the boxes.** At 36 s the centroid is 1.7 to 3.0 m further shoreward than the mean of
  the boxes in every case.
- **The bore front is slower on a finer grid.** It reaches x = 39 m at 35.4, 35.8 and 36.0 s on grids of 20, 10 and 5 cm (measured: 35.6 s). The
  reference grid is close to the measurement partly because the lag over dry ground and the error of a coarse grid, which advances the front,
  cancel out.
- **A wall instead of the rubble makes the return flow arrive early.** The return flow reaches x = 31.89 m (the depth exceeds 1.2 cm again) at
  48.7 s in the measurements, at 48.3 s with the rubble represented by porosity and resistance, and at 47.5 s with a wall. On the other hand,
  the debris returns 1.1 m with the wall and 0.5 m with the rubble; the measured 2.9 m is closer to the former. With a wall, the debris cannot
  enter the rubble, as is true of real boxes.
- **The settings of the debris cannot remove the difference.** The depth at the boxes rises to about 7 cm as soon as the front arrives, and
  stays below 8 to 9 cm after that. If the depth at which debris starts to move is raised to 7 cm, it therefore starts only about 0.04 s later,
  and with 10 cm it does not move at all.
- **Whether stopped debris can move again matters a great deal.** The depth in the cells at the front is less than the draft, so debris carried
  there stops. If it stops quickly and cannot move again (`box4_nofloat`), all of it has stopped for good within 1 m. With the default rate of
  0.01 m/s (`box4_slowstop`), the water becomes deeper before the debris has stopped, and debris that cannot move again still travels to the
  far end.

## Moving the boxes one by one (BMI)

The calculation in [Why the boxes lag](#why-the-boxes-lag) takes the group of boxes as one body, so it does not give the position of each box,
the collisions, the rotation or the sideways spreading. When these are needed, the boxes are moved outside ENCflow and coupled with the flow
through BMI (an interface for coupling with other programs). Here the sample for drifting bodies
[bmi/python/drift_bodies.py](../../../bmi/README.en.md#sample-for-drifting-bodies) is used. The verification case
[test/bmi_drift](../../../test/bmi_drift/en/README.md) checks that the sample solves its equations correctly.

- **Forces on a box**: drag, the push of the slope of the water surface, and the friction with the floor. They are computed for each box from the
  flow under it, and the translation and the rotation are solved.
- **Contact**: the boxes hit each other without rebound. The fixed box, the rubble at the far end and the two side walls are rectangles that do
  not move. The boxes do not enter the rubble.
- **Reaction**: the drag on the boxes is returned to the flow by increasing the roughness under them. The calculation is made both without and
  with it.
- **Coefficients**: the values from the literature of the section above, not fitted to the experiment. The friction coefficient between boxes
  (0.3), the assumption that no drag acts on a face shadowed by another box, and the way the reaction is returned are assumptions of the sample.

![Mean position and sideways spreading of the boxes: measured, boxes moved one by one, and computed debris](figs/bmi_track.svg)

Table 10. Boxes moved one by one, compared with the measurements.

| Layout | | Passes x = 39 m at (s) | Error of the mean x (m) | Error per box (m) | Sideways spreading (m) | Mean x at 57 s (m) |
|---|---|---|---|---|---|---|
| 1 box | measured | 36.9 | — | — | — | 38.9 |
| | without reaction | 37.1 | 0.29 | 0.30 | — | 40.8 |
| | with reaction | 36.9 | 0.24 | 0.24 | — | 39.8 |
| 4 boxes | measured | 37.6 | — | — | 1.5 | 38.4 |
| | without reaction | 37.5 | 0.24 | 0.91 | 0.3 | 34.4 |
| | with reaction | 37.6 | 0.18 | 0.49 | 1.0 | 40.6 |
| 9 boxes | measured | 38.6 | — | — | 1.9 | 37.9 |
| | without reaction | 38.0 | 0.48 | 1.02 | 0.5 | 36.4 |
| | with reaction | 38.4 | 0.18 | 0.61 | 1.1 | 37.1 |
| 4 boxes and a fixed box | measured | 39.8 | — | 0.26 | 0.7 | 34.9 |
| | without reaction | 38.9 | 0.37 | 1.50 | 1.6 | 39.0 |
| | with reaction | 40.3 | 0.24 | 1.89 | 1.3 | 37.5 |

"Error of the mean x" is the root mean square error of the mean x of the boxes from 33.5 to 41 s. "Error per box" is the root mean square of the
horizontal distance of each box from its measured position over the same time (in the row "measured" of the layout with the fixed box, the scatter
among the 6 trials). "Sideways spreading" is the standard deviation of y of the boxes at 41 s.

- **The shoreward motion agrees well.** With the reaction, the time of passing x = 39 m differs by at most 0.2 s in the three layouts without the
  fixed box, and the error of the mean x is 0.2 m (1.3 to 2.5 m for the computed debris). The order, more boxes being slower, is right, too.
  Without the reaction, the 9 boxes pass 0.6 s early.
- **The sideways spreading appears when the reaction is included.** In the layouts without the fixed box, the boxes advance in their original
  arrangement if there is no reaction. With it, the water under the boxes becomes slower and deeper, and the water that flows out to both sides of
  the group carries the outer boxes sideways. When 4 boxes start to move (34.5 s, in a test calculation on the 20 cm grid), the velocity under the
  boxes falls from 2.5 to 2.0 m/s, the depth increases from 5.6 to 7.5 cm, and the water on both sides moves outwards at 0.1 m/s.
- **The spreading is still too small.** At 41 s it is 60 to 70 % of the measured one, and on a 5 cm grid it falls to 40 % (Table 11). In a study that
  compared several numerical models with another basin experiment, too, the debris of none of the models moved at right angles to the flow where
  there was no structure (Morita et al. 2022).
- **The way back to the sea does not agree.** At 57 s the mean x is off by −4.0 to +4.1 m without the reaction and by −0.8 to +2.6 m with it. The
  returning water is slower the closer it is to the rubble (at 47 s in the calculation, 0.15 m/s at x = 40.5 m and 0.42 m/s at 37.9 m), so a small
  difference in where the boxes turn back becomes a large one later. In addition, the measured boxes stop at about 55 s, whereas the computed depth
  there is still larger (4.1 to 4.7 cm) than the draft (4.0 cm), and the computed boxes keep moving.

![Change of the arrangement of the boxes: measured, and computed with the reaction](figs/bmi_maps.svg)

The colours show the row in which a box stood at the start (blue: seaward, orange: shoreward, green: between them).

- **The delay of the boxes caught on the fixed box agrees.** The 2 boxes caught on it start to move later than the other 2, by 1.6 s in the
  measurements and by 1.2 s (without the reaction) and 1.4 s (with it) in the calculation.
- **The motion of the single boxes after that does not agree.** The 2 boxes that are not caught advance only to x = 39.1 m on average in the
  experiment, but up to the rubble (41.8 m) in the calculation. In the calculation, too, streaks of shallow water form downstream of the fixed box.
  When the 2 measured boxes stopped (38.0 s and 39.5 s), they were inside these streaks: the computed depth there is 3.8 to 4.0 cm, not more than the
  draft (4.0 cm), against 5.3 to 5.6 cm in the calculation without the fixed box. The measured boxes probably touched the floor there and stopped.
  The 2 computed boxes pass a little outside the streaks while the depth is still 4.9 cm or more, and do not touch the floor.
- **The error of the mean x is small because the deviations cancel out.** The 2 boxes that were caught advance to 40.0 m in the experiment, but only to
  38.0 m in the calculation with the reaction. The error per box is 1.5 to 1.9 m, much larger than the scatter of the trials (0.3 m).

### Effect of the setting of the flow

Table 11. The calculation with other settings of the flow (4 boxes). In the measurements, the boxes pass x = 39 m at 37.6 s and the sideways
spreading is 1.5 m.

| Flow | | Passes x = 39 m at (s) | Error of the mean x (m) | Error per box (m) | Sideways spreading (m) |
|---|---|---|---|---|---|
| Reference (10 cm grid) | without reaction | 37.5 | 0.24 | 0.91 | 0.3 |
| | with reaction | 37.6 | 0.18 | 0.49 | 1.0 |
| 5 cm grid | without reaction | 36.9 | 0.66 | 1.18 | 0.3 |
| | with reaction | 37.9 | 0.28 | 0.74 | 0.6 |
| 20 cm grid | without reaction | 36.6 | 1.00 | 1.34 | 0.4 |
| | with reaction | 37.2 | 0.44 | 0.68 | 1.0 |
| Setting with a faster front | without reaction | 36.6 | 1.06 | 1.38 | 0.3 |
| | with reaction | 37.3 | 0.46 | 0.64 | 0.9 |

- **With the reaction, the result depends less on the setting of the flow.** Without it, the error of the mean x is 0.24 m in the reference flow and
  0.66 to 1.06 m in the other three. With it, the errors are 0.18 m and 0.28 to 0.46 m. The speed of the boxes also varies less from setting to
  setting (at 36.5 s, 1.2 to 1.9 m/s without the reaction and 1.3 to 1.5 m/s with it).
- **In the flow on the 5 cm grid, the boxes move faster than the water if there is no reaction.** At 36.5 s the boxes move at 1.9 m/s and the water
  under them at 1.8 m/s, because the steep water surface at the front pushes them, as it does the single box in Table 8. With the reaction, the
  boxes stay slower than the water (1.3 and 1.6 m/s).
- **The sideways spreading depends on the grid.** It is 1.0 m on the 20 and 10 cm grids, but 0.6 m on the 5 cm grid. There the water under the boxes
  moves outwards more slowly (0.02 m/s at 36 s, against 0.07 m/s on the 10 cm grid). A finer grid does not bring the spreading closer to the
  measured 1.5 m.

## What this model cannot represent, and the limits of accuracy

- **Inertia of the boxes**: the debris of ENCflow always moves at the velocity of the water. Where water arrives suddenly, it is carried earlier
  and further than in reality. The settings in `&list_bldgdebris` cannot introduce this lag.
- **Size, number, collisions and rotation of the boxes**: a distribution of volume knows neither the size nor the direction of a single piece.
  That pieces drifting as a group are slower, and that they collide and spread sideways, is not calculated.
- **Boxes moved one by one**: this calculation includes the inertia, the collisions and the rotation, but only the shoreward motion agrees. The
  sideways spreading is too small and depends on the grid spacing. The way back to the sea and the positions of the single boxes around the fixed
  box do not agree. That the volume occupied by the boxes hinders the flow is not included.
- **Getting caught**: in the debris calculation, debris that is caught on rubble or on rows of buildings and stops is not included. Places that
  debris cannot pass must be taken out of the calculated area or made into walls.
- **Range of the comparison**: only one type of wave and one type of box in one basin. Except for `box4f` there is a single trial, so the scatter
  is not known. Debris from destroyed houses, with all shapes and sizes, is not compared.
- **Assumed values**: the conversion factor of the wave gauge, the porosity of the rubble and the roughness coefficient were chosen in this
  example. Their effect on the flow until it reaches the boxes is small. The return flow depends on how the rubble is represented
  ([Sensitivity](#sensitivity)).
- **Effect of the boxes on the flow**: not included in the debris calculation and in the equation of motion of the group taken as one body (both use
  the flow without boxes). The reaction in the calculation that moves the boxes one by one is also an approximation: only the drag is replaced by
  roughness. For a box that is stopped by a fixed box, part of the force is counted twice, because the surface slope made by the returned drag also
  pushes the box.
- **Depth and velocity at the bore front**: the position of the front can be compared with measurements, but the depth and velocity where it hits
  the boxes were not measured. The result of the equation of motion of the boxes depends strongly on the flow there (Tables 8 and 11).

## Sources and terms of use of the data

- **Data**: Cox, D. and Amini, M. (2022): Experimental Investigation of Tsunami Inundation and Debris Movement in a Large-Scale Wave
  Basin. DesignSafe-CI. [doi:10.17603/ds2-40x3-ne17](https://doi.org/10.17603/ds2-40x3-ne17) (project PRJ-3389). The terms are those of the
  [Open Data Commons Attribution License](https://opendatacommons.org/licenses/by/1-0/) (ODC-By): the data can be used if the source is given.
- **Paper**: Rueben, M., Cox, D., Holman, R., Shin, S. and Stanley, J. (2014): Optical Measurements of Tsunami Inundation and Debris Movement
  in a Large-Scale Wave Basin. *Journal of Waterway, Port, Coastal, and Ocean Engineering*, 04014029.
  [doi:10.1061/(ASCE)WW.1943-5460.0000267](https://doi.org/10.1061/(ASCE)WW.1943-5460.0000267). The conditions of the experiment are taken from
  this paper and from the documents published with the data. No figures are copied.

The 4 files in `data_rueben/` were extracted from the published data with `extract_rueben.py` (the time series are means over every 0.1 s and the
positions of the bore front are means of 5 trials; the units of the values are unchanged).

Other references:

- Ergun, S. (1952): Fluid flow through packed columns. *Chemical Engineering Progress*, 48(2), 89–94.
- Morita, R., Nojima, K., Chida, Y. and Arikawa, T. (2022): Tsunami-Induced Drift Motion and Numerical Simulation Using Various Models. *Journal
  of Disaster Research*, 17(4), 532–540. [doi:10.20965/jdr.2022.p0532](https://doi.org/10.20965/jdr.2022.p0532)
- Takabatake, T., Stolle, J., Hiraishi, K., Kihara, N., Nojima, K., Shigihara, Y., Arikawa, T. and Nistor, I. (2021): Inter-Model Comparison
  for Tsunami Debris Simulation. *Journal of Disaster Research*, 16(7), 1030–1044.
  [doi:10.20965/jdr.2021.p1030](https://doi.org/10.20965/jdr.2021.p1030)

## Related documents

- [Building destruction and debris](../../../docs/en/users_guide/bldgdebris.md) — settings and how to read the output
- [Models of building destruction and debris](../../../docs/en/users_guide/bldgdebris_models.md) — equations, and estimates of the lag behind the water
- [Where drifting objects go, explained](../../../docs/en/users_guide/drift_prediction.md) — why the destinations scatter, and how to estimate them as a distribution of shares
- [Sample for drifting bodies](../../../bmi/README.en.md#sample-for-drifting-bodies) — use and input of the script that moves the boxes one by one
- [test/bmi_drift](../../../test/bmi_drift/en/README.md) — the verification case that compares the sample with theory
- [tsunami_town](../../tsunami_town/en/README.md) — an example that calculates houses destroyed by a tsunami and where the debris goes, at the scale of a town
- [Lag of an advancing front](../../../docs/en/users_guide/front_lag.md) — accuracy of the front of water advancing over dry ground
