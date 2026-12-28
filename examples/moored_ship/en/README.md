# moored_ship — a ship moored in the flow of a tsunami, compared with a model test

> English mirror of [examples/moored_ship/README.md](../README.md). The Japanese file is the master copy.

A tsunami makes fast flows that change direction in a harbour. Ships moored at a quay are pushed by these flows, and start to drift when
their lines part. ENCflow itself does not follow ships one by one. A sample for the coupling through BMI,
[`drift_ships.py`](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships), solves the motion of the ship and the tension of the
mooring lines, and connects them with the flow computed by ENCflow. This example compares such a computation with a model test of the Port
and Airport Research Institute of Japan (Yoneyama et al. 2010)[^no1213].

The test was made in a channel at a scale of 1/50. A flow that goes back and forth, taken as a tsunami, was applied to a model of a
50,000-tonne class container ship moored to a pier with eight lines. The motion of the ship and the tensions were measured under 26
combinations of the direction, speed and period of the flow and the loading of the ship. In the computation, the forces on the ship follow
the formulas of U.S. design criteria, and nothing is fitted to the experiment.

**Summary of the results** (unless noted otherwise, computed with the design curve of stretch and tension of the lines):

- **Whether a tension exceeds the breaking load agrees in 25 of the 26 experiments.** It does in 14 experiments in the measurement and in 15
  in the computation. Experiment 3, which disagrees, is close to the limit: the measured tension is 0.96 times the breaking load. In some
  experiments the computed tension is also close to the limit, so a small difference changes the number that agree by one or two.
- **The tensions are too small.** In the 16 experiments with the flow oblique or at right angles to the ship, they are 0.47 to 0.93 times
  the measured ones (0.68 on average). They are not a conservative estimate. Do not use them as they are to choose lines or to judge safety.
- **The motion away from the pier is also too small**: 0.58 to 0.85 times the measured one (0.69 on average). When the design curve is
  replaced by the curve measured on the lines that were made, the average becomes 0.84. The tensions do not become larger.
- **The shortfall seems to come from a lateral force that is larger than that of the formula.** With the flow at right angles, the lateral
  force derived from the measured tensions is 1.8 to 2.0 times that of the formula. Neither the narrow channel nor the heel of the ship
  explains it alone, and the reason has not been settled ([why the tensions are too small](#why-the-tensions-are-too-small)).
- **The fore-and-aft swing depends on the curve of the lines.** In the 10 experiments with the flow parallel to the ship, it is 1.8 times the
  measured one with the design curve and 0.85 times with the measured curve.
- **Weak lines part one after another, and the ship drifts away.** In a computation in which a line parts at 5.5 N, all eight lines part in
  the first drawdown. The lines of the experiment did not part, so there is nothing to compare this trial with.

**Contents**

- [Experiment](#experiment)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Why the tensions are too small](#why-the-tensions-are-too-small)
- [Sensitivity](#sensitivity)
- [Lines that part (a trial)](#lines-that-part-a-trial)
- [What the model does not represent, and its limits](#what-the-model-does-not-represent-and-its-limits)
- [Source of the data and terms of use](#source-of-the-data-and-terms-of-use)
- [Related documents](#related-documents)

## Experiment

![Computed reach, stretch curves of the lines, and arrangement of the ship and the lines](figs/setup.svg)

The experiment was made in a channel 7.5 m wide and 0.30 m deep, built in a basin of the Port and Airport Research Institute of
Japan[^no1213]. The scale is 1/50, and times and speeds are reduced by the Froude law (times and speeds are 7.1 times as large in the
field, and forces 125,000 times). Values are those of the model unless noted otherwise.

- **Ship**: a model of a container ship of 50,000 DWT, 4.33 m long overall and 0.63 m wide. It was measured with two weights, full
  load and half load (Table 1).
- **Pier**: a pier on piles, which lets the water through. Four fenders (cushions that receive the ship) stand between the ship and
  the pier.
- **Mooring lines**: eight lines to six bollards, two of them at each of B-2 and B-5. The lines of the model were made to follow the
  relation between stretch and tension of two nylon ropes of 100 mm in the field. The initial tension is 0.63 N.
- **Flow**: pumps at the two ends of the channel make a flow that goes back and forth, with a sinusoidal velocity. The water level
  hardly changes. One run has 5 periods.
- **Conditions**: 26 combinations of the angle between the flow and the heading of the ship (0, 30, 60 and 90 degrees), the period (85,
  170 and 254 s, or 10, 20 and 30 minutes in the field), the largest velocity (99, 152 and 255 mm/s, or 0.7, 1.07 and 1.8 m/s in the
  field), and full or half load. Each was run twice.
- **Drawdown first or surge first**: in some runs the first flow pulls the ship away from the pier (drawdown first), in others it pushes
  the ship to the pier (surge first). Drawdown first was run for all 26 combinations, surge first only for the largest velocity of
  255 mm/s.

Table 1 Dimensions of the ship (model).

| | Full load | Half load |
|---|---|---|
| Displacement (kN) | 3.76 | 2.20 |
| Length between perpendiculars (m) | 3.87 | 3.75 |
| Width (m) | 0.63 | 0.63 |
| Draft (m) | 0.22 | 0.15 |
| Draft / depth | 0.73 | 0.50 |

What is compared is the largest motion of the ship and the largest tensions, given in the tables of the report (the largest over the runs
with drawdown first and surge first and over the repeated runs).

- **Motion away from the pier**: the largest sideways motion (sway) of midship, in the direction away from the pier.
- **Fore-and-aft swing**: half of the difference between the largest and the smallest fore-and-aft motion (surge) of midship.
- **Tension of the lines**: the largest tension at each bollard. For B-2 and B-5 it is the sum of the two lines.
- **Above the breaking load or not**: the report assumes nylon ropes of 65 mm, takes 5.5 N for one line (11.1 N for two; 688 kN and
  1388 kN in the field) as the breaking load, and judges the safety of the mooring by whether a tension exceeds it. The lines of the
  experiment are stronger than this, and none of them parted.

## How the input is made

`make_init.py` makes the input of the flow, the ship, the pier and the lines of the 26 combinations from the conditions of the experiment
(`data_yoneyama/motion.csv`).

- **Flow**: only the flat reach in which the ship lies (10.5 m long) is computed. Water is added and removed in the two end columns so that
  the velocity in the middle is u = A sin(2πt/T). The velocity of a flow that goes back and forth becomes slightly smaller away from the
  middle. The discharge at the two ends follows from this theory (a symmetric standing wave of a long wave without friction). The water
  surface tilts by the amount needed to accelerate the flow, so the initial surface of the computation is tilted by the same theory.
- **Ship**: the length is the length between perpendiculars, and the mass is the displacement divided by 9.8 m/s². The midship section
  coefficient is 0.98, the default of the sample (an assumption, because the report does not give it).
- **Pier**: a rectangle 1.2 m long that does not move, with its face on the line through the tips of the fenders. Because the pier stands
  on piles, it is set to let the water through (column `open` = 1).
- **Mooring lines**: the positions of the bollards and of the fairleads on the ship were read from the arrangement drawing of the report.
  Two curves are used for the lines.
  - **Design curve** (`design`): the design line in the figure of the report.
  - **Tested curve** (`test`): the median of the points measured by pulling the eight lines that were made. At small stretch, these lines
    are stiffer than the design curve.
- **Direction of the first flow**: the computations start with the drawdown (the flow that pulls the ship away from the pier). Runs that
  start with the surge are not made.

Table 2 Input files.

| File | Contents |
|---|---|
| `data_yoneyama/motion.csv` | Conditions of the 26 combinations and the largest motions of the ship |
| `data_yoneyama/force.csv` | Largest tensions of the lines and largest reactions of the fenders |
| `data_yoneyama/line_design.csv`, `line_test.csv` | Stretch and tension of one line (design and tested) |
| `input/<case>/ship.csv`, `pier.csv`, `lines.csv` | Ship, pier and mooring lines, given to `drift_ships.py` |
| `input/T<period>_U<largest velocity>/` | Discharge at the two ends and initial water surface |
| `param_<case>.txt` | Settings of ENCflow, written by replacing lines of `param.txt` |

## Settings of the computation

ENCflow solves the flow, and [drift_ships.py](../../../bmi/python/drift_ships.py) solves the ship and the mooring lines. After each step of
ENCflow, the sample receives the depth and the velocity and moves the ship over the same time. The equations and the sources of the
coefficients are written at the top of the script.

- **Forces on the ship**: the lateral and longitudinal drag and the added mass follow the formulas of U.S. design criteria for moorings and
  piers[^ufc159] [^ufc152]. They depend on the length, width, draft and displacement of the ship and on the depth; no value is fitted to the
  experiment. The lateral drag coefficient becomes 2.02 at full load and 1.30 at half load.
- **Mooring lines**: the tension follows from the stretch curve. Beyond the end of the curve (a stretch of 51 % and 45.5 %) it is extended
  with the slope of the last segment.
- **Contact with the pier**: a hard wall without rebound, with a friction coefficient of 0.3 (assumed). The reaction of the fenders is not
  computed.
- **The flow is not changed by the ship**: the force with which the ship pushes back the flow is left out (the standard setting).
- **Grid and time step**: 0.5 m and 0.05 s. The flow is nearly uniform in space, so a fine grid is not needed.

## How to run

```sh
make                # link to the executable, and the input and settings of all cases
make -j4 run        # 26 combinations x 2 curves of the lines (52 cases)
make -j4 sens       # sensitivity, and a computation in which the lines part (31 cases)
make figs           # figures (Japanese and English) and tables (printed on the screen in English)
```

Python 3 with numpy, matplotlib and Pillow is needed. Each case runs on one thread.

## Results

Two sets of computations are compared. One uses the design curve of the lines, the other the curve measured on the lines that were made (the
"tested curve"). All other settings are the same.

### Change in time (experiment 16)

![Flow velocity, motion of the ship and tension of a line in experiment 16](figs/series.svg)

The first three periods of experiment 16 (flow at 60 degrees, full load, period 85 s, largest velocity 255 mm/s). The dashed lines are the
measured maxima (for the fore-and-aft motion, plus and minus half of the difference between the largest and the smallest value; the time
series in the figures of the report were not digitized).

- During the **drawdown** (flow that pulls the ship away from the pier), the ship leaves the pier and the lines tighten. While it is away, it
  is pulled back by the lines and also swings widely fore and aft.
- During the **surge**, the ship is pressed against the pier and stops. The fore-and-aft motion also stops because of the friction on the
  pier. The report also states that the ship in the experiment stops moving fore and aft during the surge because of the friction on the
  fenders.
- The lines that tighten strongly are those that hold the ship sideways (B-2 and B-5).

### Largest values in the 26 experiments

![Motion away from the pier, fore-and-aft swing and tension of the lines in the 26 experiments, measured and computed](figs/cases.svg)

The green triangles are computations with 1.6 times the lateral drag coefficient ([sensitivity](#sensitivity)). "The most loaded line" in the
bottom panel is the line with the largest ratio of the tension to its breaking load.

Table 3 Computed / measured. Geometric mean, with the range in parentheses.

| Quantity | Experiments | Design curve | Tested curve |
|---|---|---|---|
| Motion away from the pier | 11–26 (30–90 degrees) | 0.69 (0.58–0.85) | 0.84 (0.36–1.24) |
| Tension of the lines | 11–26 (30–90 degrees) | 0.68 (0.47–0.93) | 0.61 (0.44–0.84) |
| of these, 30 degrees, full load | 11–13 | 0.92 | 0.83 |
| of these, 60 degrees, full load | 14–20 | 0.69 | 0.58 |
| of these, 90 degrees, full load | 21–23 | 0.62 | 0.59 |
| of these, 90 degrees, half load | 24–26 | 0.54 | 0.51 |
| Tension of the lines | 1–10 (0 degrees) | 1.12 (0.63–1.94) | 0.83 (0.62–1.04) |
| Fore-and-aft swing | 1–10 (0 degrees) | 1.83 (1.11–3.00) | 0.85 (0.53–1.16) |
| Fore-and-aft swing | 11–26 (30–90 degrees) | 2.10 (0.73–3.65) | 0.97 (0.34–1.58) |

Table 4 Experiments in which a tension exceeds the breaking load.

| | Number that exceed | Number that agree with the measurement | Experiment that disagrees |
|---|---|---|---|
| Measured | 14 | — | — |
| Design curve | 15 | 25 of 26 | 3 (0.96 times the breaking load measured, 1.87 times computed) |
| Tested curve | 13 | 25 of 26 | 18 (1.52 times measured, 0.87 times computed) |

- **Whether the breaking load is exceeded agrees because the tension differs more between the conditions than the computation is in error.** The
  measured tensions range from 0.3 to 5.8 times the breaking load. Near the limit the computation can be wrong. As its tensions are too small,
  experiment 18, which is wrong with the tested curve, errs on the unsafe side (the limit is exceeded in the measurement but not in the
  computation).
- **A small difference changes the number that agree.** The computed tension is almost equal to the breaking load in one experiment with the
  design curve (experiment 18, 1.01 times) and in two with the tested curve (experiments 3 and 15, 1.00 times).
- **The shortfall of the tensions grows as the flow comes more from the side, and with a lighter load.**
- **In the experiments with the flow parallel to the ship** (1–10), the computed ship hardly leaves the pier (0 mm with the design curve, up to
  10 mm with the tested curve). In the measurement it moves away by 1 to 30 mm. The computed flow is exactly parallel to the ship.
- **The swing of the heading** can be larger than measured in oblique flow of 60 degrees (experiment 16: 0.9 degrees measured, 2.5 degrees
  computed).

`make figs` prints the values of all 26 experiments on the screen.

## Why the tensions are too small

When the flow changes slowly, the sum of the tensions balances the force of the flow on the ship. The lateral drag coefficient (force ÷ ½ ×
density × velocity² × area of the side of the ship, with the flow at right angles) was therefore derived from the measured tensions in the four
experiments with the longest period (254 s). The largest tensions of all bollards are assumed to occur at the same time, so this is an estimate
on the large side. The same derivation from the computed tensions shows the bias of the method.

Table 5 Lateral drag coefficient derived from the tensions.

| Experiment | Angle of the flow, load | From the measured tensions | From the computed tensions | Formula |
|---|---|---|---|---|
| 13 | 30 degrees, full load | 2.79 | 2.51 | 2.02 |
| 20 | 60 degrees, full load | 3.25 | 2.17 | 2.02 |
| 23 | 90 degrees, full load | 3.54 | 2.07 | 2.02 |
| 26 | 90 degrees, half load | 2.56 | 1.32 | 1.30 |

With the flow at right angles (experiments 23 and 26), the bias is small (the computed tensions give nearly the value of the formula back), and
the measured force is 1.8 to 2.0 times that of the formula. The curve of the lines is not the reason for the shortfall: another curve changes the
motion of the ship and the share of each line, but the sum of the tensions follows from the force of the flow.

The possible reasons are the following. How much each of them contributes has not been settled.

- **Blocking of a narrow channel.** The formula is for wide water. When a ship is moored broadside in a narrow channel, the section left for the
  water becomes smaller, the current becomes faster and the force becomes larger[^ufc159]. The ship of this experiment blocks 20 to 40 % of the
  section of the channel. However, with the flow at right angles, the shortfall is larger at half load, where 25 % is blocked, than at full load
  with 38 %, so this does not explain it alone.
- **Heel of the ship.** Model tests have shown that, above a current of 1.5 m/s, a ship lying broadside can heel strongly, which increases the
  force[^ufc159]. The largest velocity of this experiment is 1.8 m/s in the field, and the measured heel is 6 to 9 degrees with the flow at right
  angles. However, in the slow flows with a heel of about 1 degree (experiments 14 and 17), the tensions are still 0.6 to 0.8 times the measured
  ones, so this does not explain it alone either.
- **Different coefficients in different formulas.** To choose the lines and the fenders of the model, the report uses the formula of the Japanese
  technical standards for ports with a coefficient of 2.8[^no1213]. The formula used in this example gives a smaller value of 2.02.

## Sensitivity

Table 6 Computations with other settings (design curve). "Motion" is the motion away from the pier (mm), and "tension" the ratio of the tension
of the most loaded line to its breaking load.

| Computation | Experiment 16 (60 degrees, full load): motion | Tension | Experiment 21 (90 degrees, full load): motion | Tension | Experiment 24 (90 degrees, half load): motion | Tension |
|---|---|---|---|---|---|---|
| Measured | 291 | 4.78 | 374 | 5.78 | 245 | 2.57 |
| Standard computation | 204 | 3.29 | 221 | 3.14 | 143 | 1.20 |
| Half the time step (0.025 s) | 204 | 3.29 | — | — | — | — |
| 1.6 times the lateral drag coefficient | 278 | 4.70 | 290 | 4.36 | 172 | 1.86 |
| Drag returned to the flow (`--reaction`) | 288 | 4.64 | 339 | 5.03 | 164 | 1.61 |

- **With 1.6 times the lateral drag coefficient,** the tensions of the 16 experiments at 30 to 90 degrees become 1.03 times the measured ones (0.72
  to 1.47 times). The factor of 1.6 was chosen to fit the results of this experiment. The tensions become too large at 30 degrees (1.44 times) and
  remain too small at half load (0.85 times). It is not a value for other ships or harbours.
- **When the drag is returned to the flow,** the tensions come closer to the measured ones. This computation, however, counts part of the force
  twice: the returned drag makes a difference in water level between the two sides of the ship, and this difference pushes the ship once more as the
  force of the sloping surface (the drag coefficient already contains the force of such a difference). The agreement is therefore not taken as
  support for this setting. For moored ships, the computation without it is the standard.
- **The curve of the lines** affects the motion of the ship (Table 3). Compared with the lines that were made, the design curve is softer at small
  stretch and stiffer at large stretch. This is why the fore-and-aft swing, with its small tensions, is larger with the design curve, and the
  sideways motion, with its large tensions, is larger with the tested curve.

## Lines that part (a trial)

![Position of the ship and tension of the lines in the computation in which weak lines part and the ship drifts away](figs/break.svg)

The conditions are those of experiment 16, with a strength of 5.5 N for one line. This is the breaking load that the report uses to judge the
safety. The lines of the experiment are stronger, and they did not part. There is nothing to compare this computation with; it shows how to use
the sample and gives an example of how lines part.

- In the first drawdown, while the flow is still growing, the four lines that hold the ship sideways (B-2 and B-5) part one after another at
  4.5 to 4.9 s. Their share moves to the remaining lines, and all eight have parted by 13.8 s. In the field, this is about 1 minute 40 seconds
  after the start of the drawdown.
- The ship is carried in the direction of the flow and leaves the computed reach at 35 s. At the scale of the field, it has moved 260 m in about
  4 minutes.
- As the forces of this computation are on the small side, the times of parting are on the late side.

## What the model does not represent, and its limits

- **The tensions are not a conservative estimate.** To study a mooring, add computations with a larger value in the column `cd` (lateral drag
  coefficient) of `ships.csv`, and look at the spread. In this experiment, 1.6 to 2 times the value of the formula was needed.
- **The ship does not change the flow.** In the standard computation the flow passes through the ship. The eddies around the ship, the faster flow
  under it and the difference in water level across it are not represented.
- **The ship moves only in the horizontal plane** (fore and aft, sideways and heading). In the measurement, the ship heels by up to 9 degrees and
  moves up and down by up to 14 mm. The lines are taken as horizontal.
- **The fenders are treated as a hard wall.** Their reaction is not computed (the measured maxima are in `force.csv`). The friction coefficient of
  0.3 between the ship and the fenders is assumed.
- **The computations start with the drawdown.** The measured maxima are those over the runs that start with the drawdown and with the surge.
- **The pier stands on piles and lets the water through.** In front of a solid quay wall, both the direction of the flow and the forces are
  different.
- **The comparison is with a model at a scale of 1/50.** It has not been compared with the motion or the tensions of real ships. The change of the
  water level in a tsunami, wind and waves are not included either.

## Source of the data and terms of use

- The measured values come from a report of the Port and Airport Research Institute of Japan (Yoneyama et al. 2010)[^no1213], which is available on
  the site of the institute.
- The values in `data_yoneyama/` are those of the tables of the report and values read from its figures. The head of each file states the table or
  figure. The curves of the lines were read from a figure and contain reading errors.
- The imprint of the report states that reproducing or copying all or part of it requires the written consent of the president of the institute.
  This example contains neither figures nor text of the report. All figures were drawn anew from the values. When you use the values, cite the
  report.

## Related documents

- [How to use the sample for drifting and moored ships](../../../bmi/README.en.md#sample-for-drifting-and-moored-ships) (columns of the CSV files,
  formulas of the forces, what is not computed)
- [Checks of the sample against theory, test/bmi_drift](../../../test/bmi_drift/en/README.md)
- [A group of ships carried away by a tsunami, drifting_ships](../../drifting_ships/en/README.md) (where ships without moorings end)
- [Boxes carried by a tsunami, tsunami_debris](../../tsunami_debris/en/README.md) (drift of bodies that are not moored)
- [Use cases: drifting and moored ships](../../../docs/en/users_guide/usecases.md#uc-ships)
- [How fast debris is carried, and its lag behind the water](../../../docs/en/users_guide/bldgdebris_models.md#6-how-fast-debris-is-carried-and-its-lag-behind-the-water)

[^no1213]: Yoneyama, H., Ohgaki, K., Tsuda, M., Kurihara, A., Hiraishi, T. and Aono, T. (2010): Model experiments and numerical simulation on tsunami impact to a moored ship (in Japanese with an English synopsis). Technical Note of the Port and Airport Research Institute, No. 1213. <https://www.pari.go.jp/PDF/no1213.pdf>
[^ufc159]: U.S. Department of Defense (2020): *Design: Moorings*. Unified Facilities Criteria UFC 4-159-03. Superseded by a later edition. <https://www.wbdg.org/FFC/DOD/UFC/ufc_4_159_03_2020.pdf>
[^ufc152]: U.S. Department of Defense (2017): *Design: Piers and Wharves*. Unified Facilities Criteria UFC 4-152-01, Change 1. Superseded by a later edition. <https://wbdg.org/FFC/DOD/UFC/ufc_4_152_01_2017_c1.pdf>
