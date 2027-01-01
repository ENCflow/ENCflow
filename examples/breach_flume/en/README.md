# breach_flume — a flume experiment in which a sand levee along a channel fails by overtopping (Rifai et al. 2019), computed with a virtual wall and with the levee as terrain, and the discharge through the breach compared with the measurements

> English mirror of examples/breach_flume/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This example compares the discharge through the breach of a levee along a channel with a laboratory experiment. Rifai et
al. (2019) built a sand levee 0.3 m high and 7 m long on the right bank of a channel 1.8 m wide and let it fail by
overtopping, starting from a notch in the crest. They measured the discharge through the breach, the water levels in the
channel and the shape of the failing levee, and published the data on Zenodo.

The example uses six tests: three pairs with similar inflow, one test of each pair with a fixed bottom and one with a sand
bottom. The levee is represented both as a [virtual wall](../../../docs/en/users_guide/channel_models.md#4-breach) (a
wall standing on cell edges) and as terrain (a levee in the bed elevation, lowered by
[prescribed bed motion](../../../docs/en/users_guide/bedmotion.md)), and both open with the same measured width. The widening
of the breach is input; the computation does not predict it. The comparison covers the discharge through the breach, the water
level of the channel and the level of the breach floor. Roughness, grain size and outlet conditions are those of the
experiment, and nothing is tuned to the discharge. Finally, the levee is also left to be eroded by the flow, to see how far
the computed width agrees.

**Summary of the results**:

- **Once the breach has widened, the discharge is 0–15 % larger than measured.** With only the measured width given, the
  discharge over 200–600 s is 1.00–1.07 times the measured one with the virtual wall and 1.02–1.15 times with the levee as terrain (six
  tests; the measurements are accurate to 6–7 %). The channel level is 1.3–4.7 cm lower (the measured depth is 10–15 cm).
- **With the measured terrain, the difference shrinks to 3 %.** The volume released in 0–600 s is 0.98–0.99 times the measured one, the
  discharge over 200–600 s 0.97 times, and the channel level is within 1 cm (tests 38 and 53). Most of the difference of the
  runs given only the width comes from how the shape of the breach is prescribed, not from the flow computation.
- **Just after the breach opens, the discharge is too large.** With only the width given, the discharge over 60–100 s is 1.7–2.4 times
  the measured one and the peak 1.2–1.9 times. In the experiment the floor of the breach is still 7–8 cm above the base of the levee
  50 s after the opening, whereas the computation lowers it to the base at once. Even with the measured terrain the ratio over
  60–100 s is 1.2, and the cause is not known.
- **In the tests with a sand bottom, the floor of the breach is scoured deeper than measured.** The mean floor level in test 53 is
  6–8 cm lower than measured at 240 s and 3–5 cm lower at 600 s, because the computation does not count the sand of the
  collapsing levee that falls into the breach.
- **A treatment that uses only a weir formula in the breach (`f_br_flow = 0`) comes slightly closer to the released volume and the
  channel level of this experiment.** In the three tests with a sand bottom, the volume is 1.01–1.02 times the measured one (default
  `= 1`: 1.08–1.12 times). The discharge over 200–600 s is within the accuracy of the measurements with both. The reason is that the
  sand of the collapsing levee keeps the floor of the breach, on average, at the level of the initial ground in this experiment. In
  the conditions of a large river whose sediment flows into the breach, the discharge with `= 0` drops to 0.7 times the observed one
  ([channel models page](../../../docs/en/users_guide/channel_models.md#4-breach)).
- **When the flow also erodes the levee, the width after 10 min is 1.1 times the measured one.** The width, however, depends strongly
  on the angle of collapse (33°), and the breach widens in another direction than measured, so the agreement is not predictive skill
  ("[When the flow also erodes the levee](#when-the-flow-also-erodes-the-levee)").

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent and limits of accuracy](#what-this-model-cannot-represent-and-limits-of-accuracy)
- [Source and licence of the data](#source-and-licence-of-the-data)
- [Related documents](#related-documents)

## Experiment and data

![Layout of the channel, levee and floodplain (plan), the two ways to represent the levee (section), and the measured breach width over time](figs/setup.svg)

Panel (a) is the plan of the computational domain, (b) the section of the levee and its two representations, and (c) the
measured breach width. The coordinates follow the paper: x points downstream from the upstream end of the levee, and y points
towards the channel from the toe on the floodplain side.

- **Channel and levee**: the channel is 1.8 m wide and 15.5 m long (a flume in the laboratory of Électricité de France, EDF).
  7 m of its right bank are a sand levee, 0.3 m high, with a crest 0.1 m wide, slopes of 1:2 and a base of 1.3 m; upstream and
  downstream of it the slope is fixed.
- **Floodplain**: a flat platform 1.7 m wide behind the levee, where the water falls off the edge. No water accumulates.
- **Sand**: median grain size 1.03 mm, density 2470 kg/m³, porosity 0.37. In tests 36, 38 and 39 the bottom of the channel and of
  the floodplain is fixed; in tests 52–54 it is covered with 0.1 m of the same sand.
- **Breach**: a notch in the crest, 2 cm deep and 10 cm wide, lies at x = 2.55 m, and time 0 is the start of the overtopping
  there. The inflow is constant. The breach opens at 50–64 s (by the definition of the breach width below) and widens mainly
  downstream.

| Test | Bottom | Inflow (L/s) | Seepage (L/s) | Initial level (cm) | Breach width after 10 min (m) | Breach discharge, 200–600 s (L/s) |
|---:|---|---:|---:|---:|---:|---:|
| 36 | fixed | 72 | 8.7 | 27.7 | 1.28 | 54.3 |
| 38 | fixed | 99 | 8.9 | 27.7 | 1.52 | 72.3 |
| 39 | fixed | 125 | 9.4 | 28.8 | 1.75 | 89.6 |
| 52 | sand | 72 | 7.0 | 26.5 | 1.52 | 60.9 |
| 53 | sand | 100 | 7.0 | 27.2 | 1.95 | 81.5 |
| 54 | sand | 120 | 7.0 | 27.5 | 2.19 | 92.4 |

- **Measurements**: the water level is measured at three gauges in the channel (G1–G3). The breach discharge is obtained from the
  balance of the inflow, the seepage, the outflow at the end of the channel and the water stored in the channel. The shape of the
  breach is a terrain model with 1 cm spacing, assembled from laser profiles.
- **Accuracy of the measurements**: according to the authors, the inflow is accurate to ±4 % and the water levels to ±1 %, and the
  outflow at the end of the channel deviates by 3.5 % of the inflow in the root mean square (10 % at most). The breach discharge is
  what remains of the balance, so the errors of the inflow and outflow together amount to 6–7 % of it (our estimate from the root
  sum of squares). The seepage was measured once before the overtopping and is taken as constant. The terrain has errors of about
  1 cm above the water and larger ones below it, and test 54 is less accurate because of disturbances of the water surface.
- **Breach width** (as defined in this example): the range of columns in which the highest point of the section across the levee is
  below 0.15 m, half the height. It is evaluated in columns of 1 cm, and a column that has opened stays open.

From 200 to 600 s, the breach discharge is 80–90 % of the flow that enters the channel (inflow minus seepage). The inflow limits the
discharge, so a difference in how easily water passes the breach shows more in the channel level than in the discharge. Both are
compared.

## How the input is made

`make_init.py` writes the input of all cases. The grid spacing is 0.2 m (96 × 18 cells); the base of the levee is 6.5 cells wide and the
breach 4–11 cells.

| Item | How it is given |
|---|---|
| Domain | x = −6.6 to 12.6 m, y = −1.1 to 2.5 m. The part x < −2.8 m extends the channel by the water surface of the inlet basin (about 1.2 × 5.8 m) |
| Inflow | the inflow minus the seepage at the upstream end, constant in time (seepage through the levee is not computed) |
| Outlet of the channel | water is withdrawn from the cells with a flat bottom at the downstream end by the authors' relation between level and discharge of the perforated plane (using the [pump](../../../docs/en/users_guide/structure.md#drainage-pumps-list_struct_pump) function) |
| Edge of the floodplain | free outflow, standing for the fall off the platform |
| Initial state | the run starts 60 s before the overtopping. In the experiment the inflow exceeds the outflow and the level is rising when the overtopping starts, so the channel is filled to the level 60 s earlier, obtained from the measured initial level and the water balance, and a uniform velocity is given |
| Sand | only in the tests with a sand bottom: 0.1 m of movable sand in the channel, on the floodplain and under the part of the levee that becomes the breach, moved as bed load. The levee that does not breach cannot move |

The levee is represented in four ways. The cases are named `<representation>_<test number>`.

| Representation | Levee | How the breach opens |
|---|---|---|
| wall | virtual wall on the cell edges at the channel-side shoulder of the crest (y = 0.7 m) | measured width; the crest ratio of each cell along the levee is given over time (`&list_channel_breach`) |
| terr | levee as terrain: the section is given by the bed elevation | measured width; the section is lowered by the same ratios as in wall (prescribed bed motion) |
| dem | levee as terrain: the measured elevation itself | the measured terrain over time; the sand of the bottom does not move (tests 38 and 53 only) |
| ero | levee as terrain; the levee is also movable sand. Grid spacing 0.1 m | only the notch is given, and bed load and the collapse of slopes steeper than 33° erode the levee (tests 38 and 53 only) |

In wall and terr, a measured edge can lie inside a cell. The crest of such a cell is set from its opened share p. Because the overflow
is proportional to the depth to the power 1.5, a crest at the height $`h(1 - p^{2/3})`$ (h: measured water level) passes the same
overflow as a cell of which the share p of the width is fully open. A crest that has gone down does not rise again. This rule is an
assumption of this example.

Giving only the width corresponds to the breach scenarios used in practice: there, too, the width and the time are assumed, and the
shape inside the breach is unknown.

## Settings of the computation

`param.txt` is the annotated template for the virtual wall in test 53 (wall_53). `make_init.py` replaces some of its lines to write
`param_<case>.txt` of the other cases.

| Setting | Value |
|---|---|
| Governing equation, advection, diffusion | defaults (dynamic wave, advection scheme 3) |
| Time step | 0.04 s (0.02 s in ero) |
| Roughness | 0.013 on the fixed bottom, 0.015 on sand |
| Treatment of the breach | default (`f_br_flow = 1`: fully breached edges are solved by the shallow-water equations, limited to the discharge of a free overflow, and let sediment pass). `f_br_flow = 0` only in the `_f0` cases |
| Bed load | Ashida–Michiue formula; grain size, submerged specific gravity and porosity of the sand of the experiment; critical Shields number 0.05. The default routing along the water discharge is combined with the bed-slope term (`fluv_slope = 1`) |
| Collapse in ero | slopes steeper than 33° collapse (close to the angle of repose of dry sand) |

## How to run

```bash
cd examples/breach_flume
make              # link to the executable, input and settings of all cases (make_init.py)
make run          # tests 38 and 53 with dem, terr and wall (6 cases)
make figs         # figures (Japanese and English) and tables (English)
make sens         # the other tests, f_br_flow = 0 and ero: 16 cases (optional)
```

A case takes 1–2 min on one thread (ero: about 10 min). The grids are small, so running several single-thread cases side by side is
faster than giving more threads to one case. On a computer with four cores, `OMP_NUM_THREADS=1 make -j 4 run` takes about 3 min and
`sens` about 11 min.

Results are written to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the cases that have
finished. `data_rifai/` is part of the example, so the original data need not be downloaded.

## Results

### Discharge and channel level (tests 38 and 53)

![Breach discharge and channel water level over time in tests 38 and 53: measurements and computations with the measured terrain, the levee as terrain and the virtual wall](figs/discharge.svg)

Ratios to the measurements. "Volume" is the water released in 0–600 s, the other ratios are mean discharges of the periods, and
"level" is the computed minus the measured water level of the channel over 200–600 s.

| Case | Volume | 60–100 s | 100–200 s | 200–600 s | Level (cm) | Peak discharge (L/s; measured in parentheses) |
|---|---:|---:|---:|---:|---:|---:|
| Test 38, measured terrain (dem) | 0.99 | 1.25 | 0.96 | 0.97 | +0.7 | 73 (74) |
| Test 38, levee as terrain (terr) | 1.09 | 1.89 | 1.17 | 1.03 | −1.7 | 106 (74) |
| Test 38, virtual wall (wall) | 1.11 | 1.89 | 1.19 | 1.04 | −2.0 | 103 (74) |
| Test 53, measured terrain (dem) | 0.98 | 1.20 | 0.94 | 0.97 | +0.4 | 81 (82) |
| Test 53, levee as terrain (terr) | 1.16 | 2.26 | 1.15 | 1.09 | −4.2 | 152 (82) |
| Test 53, virtual wall (wall) | 1.10 | 1.93 | 1.16 | 1.03 | −2.3 | 127 (82) |

- **With the measured terrain, the discharge after 100 s is 0.94–0.97 times the measured one.** This is about the error of the
  measurements (6–7 %), and the channel level agrees within 1 cm.
- **With only the width given, the discharge is larger and the channel level lower.** The floor of the breach goes down to the base of
  the levee at once, so the breach passes water more easily than in the experiment. In the measured levee, the lowest part of the
  ridge in the breach stands 7–8 cm above the base at 100 s and 2–4 cm at 200 s. The difference in discharge concentrates in the first
  100 s and is 3–9 % after 200 s.
- **With only the width given, the peak discharge is 1.4–1.8 times the measured one.** It occurs just after the breach opens, when the
  water stored in the channel leaves at once. The experiment has no such peak because the floor goes down gradually. When the peak
  discharge of a breach scenario matters, lower the crest over a period of time.
- **The virtual wall and the levee as terrain differ by no more than 2 % in test 38 with a fixed bottom.** In test 53 with a sand bottom,
  the terrain levee is scoured sooner and deeper ("Floor of the breach" below), so the discharge is 5 % larger and the level 2 cm lower.

### The six tests

![Volume released through the breach and discharge over 200–600 s in the six tests, relative to the measurements](figs/tests.svg)

Runs with the measured width. Volume and discharge are ratios to the measurements, and the level is the computed minus the measured
water level over 200–600 s. Each cell lists the levee as terrain (terr) / the virtual wall (wall) / the virtual wall with
`f_br_flow = 0`.

| Test | Bottom | Volume, 0–600 s | Discharge, 200–600 s | Channel level (cm) |
|---:|---|---:|---:|---:|
| 36 | fixed | 1.09 / 1.09 / 1.08 | 1.02 / 1.03 / 1.02 | −2.7 / −2.6 / −2.2 |
| 38 | fixed | 1.09 / 1.11 / 1.09 | 1.03 / 1.04 / 1.03 | −1.7 / −2.0 / −1.5 |
| 39 | fixed | 1.08 / 1.10 / 1.08 | 1.02 / 1.04 / 1.03 | −1.3 / −2.1 / −1.7 |
| 52 | sand | 1.13 / 1.08 / 1.01 | 1.03 / 1.00 / 0.95 | −4.2 / −2.6 / 0.0 |
| 53 | sand | 1.16 / 1.10 / 1.01 | 1.09 / 1.03 / 0.96 | −4.2 / −2.3 / +0.1 |
| 54 | sand | 1.20 / 1.12 / 1.02 | 1.15 / 1.07 / 0.99 | −4.7 / −2.4 / −0.1 |

- **In the three tests with a fixed bottom, the three runs differ by about 2 %.** The volume is 1.08–1.11 times and the discharge over
  200–600 s 1.02–1.04 times the measured one.
- **In the three tests with a sand bottom, the levee as terrain passes the most water.** The discharge over 200–600 s is 1.03–1.15 times
  the measured one and the channel level 4–5 cm lower, because the breach that was lowered to the base is scoured soon and deeply
  (next section).
- For the comparison with `f_br_flow = 0` see "[Treatment of the breach](#treatment-of-the-breach-f_br_flow)".

### Floor of the breach (test 53)

![Bed level after 10 min in test 53 with a sand bottom: measurement, levee as terrain, virtual wall, and the run in which the levee is eroded](figs/bed.webp)

Bed level of the base of the levee (y = 0–1.3 m) between the measured edges of the breach (cm; the initial bottom of the channel and
floodplain is 0).

| | Mean at 240 s | Lowest at 240 s | Mean at 600 s | Lowest at 600 s |
|---|---:|---:|---:|---:|
| Measured | +1.6 | −3.1 | −0.2 | −6.9 |
| Levee as terrain (terr) | −6.0 | −9.6 | −5.0 | −9.6 |
| Virtual wall (wall) | −4.8 | −10.0 | −3.3 | −7.7 |

- **The computed floor is 3–8 cm lower than measured.** In the experiment, the sides of the widening breach keep collapsing and
  their sand settles on the floor. The computations remove the levee over the measured width and do not leave the collapsed sand in the
  breach (a virtual wall has no levee volume, and prescribed bed motion removes the soil by which it lowers the bed). At 240 s the
  lowest cells are scoured nearly to the bottom of the movable sand (−10 cm).
- **The place of the scour also differs.** The experiment is scoured most on the downstream side (x = 3.7–4.1 m), and 2–5 cm of sand
  remain on the upstream side at x = 2.7–3.1 m. Both computations scour the upstream side too, most of all near the
  upstream edge at x = 2.6–2.8 m.
- Panel (d) shows the run in which the levee is eroded as well. Its breach lies at another place than measured, so it is not in the
  table.

### Treatment of the breach (f_br_flow)

The default `f_br_flow = 1` of the virtual wall is compared with `= 0`, which uses only a weir formula over the initial ground. The values
are the second and third entries in the cells of the table in "[The six tests](#the-six-tests)".

- **In the tests with a fixed bottom, the two are nearly the same.** The volume with `= 0` is only 1–2 % smaller than with `= 1`.
- **In the tests with a sand bottom, `f_br_flow = 0` comes closer to the measured volume and channel level.** The volume is 1.01–1.02
  times the measured one (`= 1`: 1.08–1.12 times), and the level is within 0.1 cm (`= 1`: −2.3 to −2.6 cm). The discharge over 200–600 s is
  0.95–0.99 times (`= 0`) and 1.00–1.07 times (`= 1`) the measured one, both within the accuracy of the measurements (6–7 %). With `= 1`
  more water passes because the floor is scoured deeper than measured. `= 0` keeps the floor at the level of the initial ground, which
  happens to be close to the breach of this experiment, where the sand of the collapsing levee refills the floor (its mean level after
  10 min is about that of the initial ground).
- **In the conditions of a large river whose sediment flows into the breach, the opposite holds.** In those of a full-scale experiment,
  `f_br_flow = 0` lets the sediment pile up in front of the breach and the discharge falls to 0.67 times the observation within an hour,
  while `= 1` agrees with it ([channel models page, section 4](../../../docs/en/users_guide/channel_models.md#4-breach)). Submerged
  breaches and breaches with a low river bed are checked in the
  [verification case breachflow](../../../test/breachflow/en/README.md).

### When the flow also erodes the levee

![Breach width and discharge of the runs in which the flow also erodes the levee: measured and computed in tests 38 and 53](figs/erosion.svg)

Only the notch is given, and the widening is computed too. Widths and peak discharges are computed values (measured in parentheses); the
other columns are ratios to the measurements.

| Test | Width at 120 s (m) | Width at 300 s (m) | Width at 600 s (m) | Volume | 60–100 s | 100–200 s | 200–600 s | Peak discharge (L/s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 38 | 0.6 (0.8) | 1.3 (1.2) | 1.7 (1.5) | 1.00 | 0.42 | 1.05 | 1.05 | 80 (74) |
| 53 | 1.0 (1.0) | 1.7 (1.4) | 2.2 (1.9) | 1.09 | 0.71 | 1.20 | 1.12 | 104 (82) |

- **The width after 10 min is 1.1 times and the released volume 1.00–1.09 times the measured one.** Nothing was tuned to the discharge or the width.
- **The breach starts late and then releases the water at once.** The discharge is 0.4–0.7 times the measured one over 60–100 s and
  1.05–1.2 times over 100–200 s, and the peak is 1.1–1.3 times the measured one.
- **The breach widens in another direction.** In test 53 the measured breach reaches from x = 2.5 to 4.4 m at 600 s: it widened downstream
  from the notch (2.55 m). The computed breach reaches from 1.7 to 3.9 m, so it widens upstream as well.
- **With a sand bottom, the computed breach also becomes wider.** With nearly the same inflow, the breach of test 53 with a sand bottom
  became 0.4 m wider than that of test 38; the computed difference is 0.5 m (2.2 m and 1.7 m). In test 53, however, the computed breach
  passes water too easily: the channel level is 5 cm lower than measured and the discharge over 200–600 s is 1.12 times the measured one.
  The floor is scoured too deeply as well: on the floodplain side of the breach, 70 % of the cells lie below −9 cm at 600 s, close to the
  bottom of the movable sand (−10 cm), whereas the measured mean on that side is +1 cm (panel (d) of the figure in
  "[Floor of the breach](#floor-of-the-breach-test-53)").
- **The angle of collapse sets the width.** In a trial with an angle of 60°, the width after 10 min stopped at 0.3–0.5 times the measured
  one. The sides of the breach in the experiment stand at 41–59° above the water (apparent cohesion of moist sand) and collapse in blocks
  when the flow undercuts them. The computation has no such process, and the gentle angle of 33° stands in for it. That 33° works holds
  for the sand and size of this experiment and need not hold for other levees.
- The method cannot predict the time and width of breaches of real levees with cohesive or compacted soil or vegetation.

## What this model cannot represent and limits of accuracy

- **The widening of the breach is input.** There is no formula that derives the time and width of a breach from the water level or the
  overtopping. In practice, the error of the assumed width is larger than the differences in discharge shown here.
- **The first tens of seconds of the breach do not agree.** With only the width given, the discharge over 60–100 s is about twice the
  measured one. With the measured terrain it is still 1.2 times, and the cause is not known: halving the time
  step or the grid spacing hardly changes it (trials with test 38: 1.25 and 1.22 times).
- **The sand of the collapsing levee is not counted.** In the tests with a sand bottom, the floor of the breach is scoured deeper than
  measured.
- **Seepage, pore pressure in the levee and the strength of moist sand are not computed.** The measured seepage is subtracted from the
  inflow.
- **The flow is hydrostatic shallow water.** The strongly curved flow over the breach and the internal flow of the falling water are not
  resolved.
- In this experiment no water accumulates on the floodplain, and the channel bed and floodplain are at the same level. Breaches in which the
  rising water behind the levee holds back the flow cannot be checked here (the verification case
  [breachflow](../../../test/breachflow/en/README.md) checks them against theory and against runs with the levee as terrain). The example
  [breach_mississippi](../../breach_mississippi/en/README.md) compares a breach of a river whose bed is lower than the land with field
  measurements.
- The levee is 0.3 m high and made of cohesionless sand. The depth of scour and the way of collapse do not carry over to cohesive or large
  levees.

## Source and licence of the data

The files in `data_rifai/` were derived from the following data.

- Source: Rifai, I., El kadi Abderrezzak, K., Erpicum, S., Archambeau, P., Violeau, D., Pirotton, M. and Dewals, B. (2018):
  Accompanying dataset for "Flow and detailed 3D morphodynamic data from laboratory experiments of fluvial dike breaching". Zenodo,
  doi:[10.5281/zenodo.1494800](https://doi.org/10.5281/zenodo.1494800)
- Licence: Creative Commons Attribution 3.0 (CC BY 3.0): copying, adapting and redistributing are allowed with attribution.
- Changes made: from the HDF5 files of six tests, discharges and water levels were averaged over 5 s, the relations between level and
  discharge of the perforated planes were thinned out, and the terrain (tests 38 and 53) was averaged over 0.2 m cells and thinned out in
  time. The positions of the edges of the breach (`breach.csv`) were derived by this example from the terrain with 1 cm spacing; they are
  not values given by the authors. The head of each file states the source and the changes.
- To recreate the files: download and unpack the Zenodo record, put `Test_36.h5` and the others into one directory, and run
  `python3 -I extract_rifai.py <that directory>` (needs h5py).

## References

- Rifai, I., El kadi Abderrezzak, K., Erpicum, S., Archambeau, P., Violeau, D., Pirotton, M. and Dewals, B. (2019): Flow and detailed 3D
  morphodynamic data from laboratory experiments of fluvial dike breaching. *Scientific Data*, 6, 53.
  doi:[10.1038/s41597-019-0057-y](https://doi.org/10.1038/s41597-019-0057-y) (facility, methods and accuracy of the measurements)
- Rifai, I., Erpicum, S., Archambeau, P., Violeau, D., Pirotton, M., El kadi Abderrezzak, K. and Dewals, B. (2017): Overtopping induced
  failure of noncohesive, homogeneous fluvial dikes. *Water Resources Research*, 53, 3373–3386.
  doi:[10.1002/2016WR020053](https://doi.org/10.1002/2016WR020053) (progress of the breach and collapse of its sides)

## Related documents

- [Bars, meanders, banks and levees](../../../docs/en/users_guide/river_banks.md) (primer: how levees breach, and the scour and deposits around the opening)
- Breaches in the [channel chapter](../../../docs/en/users_guide/channel.md) (settings of `&list_channel_breach`) and the
  [channel models page](../../../docs/en/users_guide/channel_models.md#4-breach) (formulas and choice of the representation)
- [Prescribed bed motion](../../../docs/en/users_guide/bedmotion.md) (breach of a levee given as terrain)
- [Sediment and landform change](../../../docs/en/users_guide/geomorph.md) (bed load and slope collapse)
- [Verification case test/breachflow](../../../test/breachflow/en/README.md) (flow and sediment through a fully breached levee compared
  with theory)
- [Example breach_forest](../../breach_forest/en/README.md) (experiment in which the water from a breach meets a forest in front of
  houses), [example levee_breach](../../levee_breach/en/README.md) (breach of a river levee and the inundation)
- [List of examples](../../README.en.md)
