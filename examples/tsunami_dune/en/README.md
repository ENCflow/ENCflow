# tsunami_dune — Large-flume experiment of a tsunami eroding seabed sand and a dune and depositing them on land (Yoshii et al. 2017, 2018) computed to compare the erosion and the deposits with the measurements

English mirror of [examples/tsunami_dune/README.md](../README.md).

This example computes a flume experiment that measured how a tsunami picks up seabed sand and a sand dune and deposits
them on the land it runs up, and compares the results with the measurements. Yoshii et al. (2017, 2018) of the Central
Research Institute of Electric Power Industry built, in a 205 m long wave flume, a sandy seabed with a slope of 1/50, a
sand dune 0.2 m high and a land without sand (slopes of 0.02, 0.01 and 0), sent one tsunami at a time, and measured the
water levels, the velocities, the concentration of suspended sand, the bed before and after the tsunami and the sand
deposited on land (TSTLE, Tsunami Sand Transport Laboratory Experiment). The data are published under CC BY 4.0 and are
also used as a benchmark problem for computations of tsunami sediment transport.

The example computes nine of the published experiments (three land slopes, bores and peaked waves, with and without the
dune) with the shallow water equations on a grid one row wide with 10 cm cells, and with bedload (Ashida-Michiue) and
suspended load. No coefficient is calibrated. Three settings of the suspended load are shown side by side: the pickup law
of Itakura and Kishi with the default settling coefficient 1 (the concentration taken as vertically uniform), the same law
with the settling coefficient from the vertical profile of the concentration (`f_suspbeta = 1`), and the latter with the
van Rijn pickup function for fast flows (`f_esform = 3`) in place of the pickup law.

**Summary of the results**

- **The water levels and velocities agree with the measurements.** In the comparison with the fixed-bed channel the rms
  difference of the level (the depth on land) is 0.3 to 5.0 cm and that of the velocity 0.12 to 0.80 m/s. On land the
  front arrives up to 1.7 s earlier than measured, and the maximum velocity around the dune is 0.9 to 1.6 times the
  measured one.
- **The total sand carried inland is 0.6 to 1.1 times the measured one with the default setting, but it settles too far
  inland.** The centroid of the deposit on land lies 5.5 m farther inland on average over the nine experiments (15 m at
  most), and the sand overflowing the end of the channel is 2 to 9 times the measured one. At x = 50 to 60 m, where the
  measured deposit is thickest, the computed peaked waves deposit only 2 to 14 % of the measurement.
- **With the settling coefficient from the vertical profile, the place gets closer and the amount falls to 30 to 60 % of
  the measurement.** The error of the centroid is 2.9 m on average and the overflowing sand 0.8 to 3.8 times the measured
  one. For the small bores C1 and C2 almost no sand remains inland (0.03 to 0.05 times the measurement).
- **The pickup of the Itakura-Kishi law is too small.** After the front has passed, the concentration of suspended sand at
  x = 44 m is 1.8 to 2.9 % by volume in the measurement and 0.6 to 0.7 % (default) and 0.2 to 0.4 % (`f_suspbeta = 1`) in
  the computation. The scour just behind the dune is also 20 % of the measured one (250 to 350 kg/m) or less. The total of
  the default setting probably agrees because settling that is too slow makes up for the missing pickup.
- **With its published coefficient, the van Rijn pickup function brings the concentration (0.9 to 1.0 times the
  measurement) and the scour behind the dune (80 to 90 %) close to the measurements. In return it erodes and carries too
  much sand.** The sand carried inland is 1.5 to 2.6 times the measured one in the six experiments other than the small
  bores, and the sand overflowing the end of the channel 4 to 13 times.
- **The dune erosion** is 70 to 80 % of the measured one with the Itakura-Kishi law (1.1 times in C13 only) and 1.1 to 1.9
  times with the van Rijn pickup function.

The computation can be used for a rough estimate of how much sand is carried and how far, but the local thickness differs
by a factor of 3 to 5 on average. The default is closest for the total sand carried inland, and the van Rijn pickup
function for the process of pickup (concentration and scour) and for the distribution of the thickness; no setting fits
everything. Compute with different settings and read the spread as the uncertainty of the result.

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [What this model cannot represent and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source and terms of use of the data](#source-and-terms-of-use-of-the-data)
- [Related documents](#related-documents)

## Experiment and data

![Longitudinal section and gauges, the dune, and the water level at the offshore boundary](figs/setup.svg)

Panel (a) is the longitudinal section of the channel (vertical exaggeration) with the gauges, (b) the surroundings of the
shoreline and the dune, and (c) and (d) the water level given at the offshore boundary.

- **Flume**: at the end of a wave flume 205 m long and 3.4 m wide, two channels 0.6 m wide lie side by side, one with a
  movable sand bed and one with a fixed mortar bed. The water levels and velocities are mainly measured on the fixed-bed
  side.
- **Terrain**: the seabed has a slope of 1/50 and the shoreline is at x = 40 m (x is the distance from the entrance of
  the channel, and elevations are relative to the still water). The land slope is 0.02, 0.01 or 0, and the channel ends
  at x = 65 m for the slope 0.02 and at 90 m for the others.
- **Sand**: the thickness is 0.3 m on the seabed, decreases from 0.3 m to 0.1 m on land and ends at x = 50 m. Beyond it
  the bed is fixed, so all the sand found there has been carried in. The dune is 0.2 m high with a crest 0.2 m and a base
  0.8 m wide. The sand is a mixture of five sizes (2.0 mm 10 %, 0.5 mm 20 %, 0.2 mm 60 %, 0.1 mm 5 %, iron sand of
  0.12 mm 5 %) with a density of 2.84 g/cm³, a settling velocity of 2.75 cm/s and a critical Shields number of 0.07
  (values of the papers).
- **Tsunami**: one wave per experiment. The gate at the entrance of the channel is closed after the tsunami has passed to
  stop the following waves.

| Experiment | Land slope | Wave | Dune | Maximum level at x = 2 m / 40 m (m) |
|---|---|---|---|---|
| C1 | 0.02 | bore | no | 0.22 / 0.23 |
| C2 | 0.02 | bore | yes | 0.25 / 0.40 |
| C3 | 0.02 | peaked wave | yes | 0.51 / 0.63 |
| C6 | 0.01 | bore | no | 0.26 / 0.33 |
| C7 | 0.01 | bore | yes | 0.30 / 0.50 |
| C8 | 0.01 | peaked wave | yes | 0.52 / 0.63 |
| C11 | 0 | bore (small) | yes | 0.18 / 0.31 |
| C12 | 0 | bore | yes | 0.30 / 0.52 |
| C13 | 0 | peaked wave | yes | 0.51 / 0.67 |

The remaining C4, C5, C9 and C10 are experiments that stopped the return flow with a second gate or trapped the sand on
its way, and the example does not use them.

Measured values used by the example (`data_yoshii/`; the processing of the original data is described in "Source and terms
of use of the data"):

| File | Content |
|---|---|
| `stage_<experiment>.csv.gz` | water level at x = 2.0 m of the fixed-bed channel (0.05 s means), given at the offshore boundary |
| `gauges_<experiment>.csv.gz` | water level or depth and velocity in the fixed-bed channel (x = 20 to 80 m, 0.1 s medians) |
| `bed_<experiment>.csv.gz` | bed change of the movable-bed channel before and after the tsunami (0.05 m means) |
| `deposits.csv` | mass per unit area of the sand sampled on the fixed bed on land (x > 50 m, every 0.25 m) |
| `conc_x44.csv` | concentration of suspended sand at x = 44 m, 5 cm above the bed (0.5 s means) |

Decisions made in handling the data:

- **The deposit on land is compared by the mass of the samples.** The laser survey also covers the fixed bed beyond
  x = 50 m, but in some experiments it gives −1 to −3 mm where no sand is deposited, and its total is smaller than that
  of the samples (C8, x > 51 m: 111 kg/m from the laser, 168 kg/m from the samples, 180 kg/m in the text of the paper).
  The example uses the samples for x > 50 m and the bed change for x < 50 m. The sample values were read from the heights
  of the bars (vector graphics) in the figures of the supplementary information. The largest values agree within 4 % with
  those in the text (C1 2.61 against 2.70 g/cm², C2 4.87 against 4.92 g/cm²).
- **The sand overflowing the end of the channel** is the value of a figure caption of the paper for C8, C12 and C13, and
  read from a figure of the supplementary information for C3. The papers say nothing about it for the other experiments.
- **Concentration**: experiments with values above 100 % (C6, C7, C12) and one whose value does not move (C11) are not
  used.
- **Offshore water level**: the gauge at x = 2.0 m is used, not the one closest to the entrance at x = 0.5 m. In the
  published data the level at x = 0.5 m is flat-topped for the peaked waves (0.45 m in C8), lower than at the neighboring
  gauges (0.50 to 0.57 m at x = 2 to 20 m), and differs from the value in the figure of the paper (0.73 m). The reason
  is not known.

## How the input is made

`make_init.py` writes the input of each experiment into `input_dx10/<experiment>/` and the settings of each case into
`param_<case>.txt` (`param.txt` is the annotated template of C8, and the other cases are made by replacing its lines).

- **Domain**: from x = 2.0 m to the end of the channel, on a grid one row wide with 10 cm cells. The flow is taken as
  uniform across the channel.
- **Offshore boundary**: the cell at x = 2.0 m is a cell with a prescribed level (`&list_bound_stage`) that takes the
  measured level of the fixed-bed channel as a moving average over 0.25 s. The measured level includes the waves coming
  back from the shore.
- **Landward end**: beyond the end of the channel lie a fixed bed falling with a slope of 0.05 over 6 m and one column of
  prescribed-level cells that are always empty (`stage_eta = -999`). They receive and discard the water and sand passing
  the end. The falling bed keeps the drain from affecting the flow in front of the end.
- **Sand**: the thickness of the sand is given as the soil depth (`fn_sd`). The dune is all sand, and the value is 0 (not
  erodible) for x > 50 m.

## Settings of the computation

| Quantity | Value | Basis |
|---|---|---|
| Manning roughness | 0.012 | smooth sand and mortar beds; checked with the levels and velocities of the fixed-bed channel ("Results") |
| Grain size | 0.2 mm | the size that makes up 60 % of the mixture; the coarse sizes are not represented |
| Settling velocity | 2.75 cm/s | papers |
| Submerged specific gravity | 1.84 | papers (density 2.84 g/cm³) |
| Critical Shields number | 0.07 | papers |
| Porosity | 0.4 | default (not given in the papers) |
| Bedload | Ashida-Michiue, with the bed-slope correction `fluv_slope = 1` | default law, coefficient not calibrated |
| Pickup of suspended sand | Itakura-Kishi (`f_esform = 2`), or the van Rijn pickup function (`f_esform = 3`, coefficient 0.00033) | coefficients not calibrated (the one of the latter is the value of van Rijn et al. 2019) |
| Slopes | collapse at a repose angle of 34 degrees `f_repose = 1`, step cap `fluv_stepcap = 1` | to break down the steep sides of the dune smoothly |

The time step is 0.008 s and the computed time 100 s. The settling of suspended sand onto the bed is
$`D = w_f\,\beta\,C`$ (C is the depth-averaged concentration), and three settings that differ in the pickup law and in the
coefficient β are used. The formulas are in [Sediment transport](../../../docs/en/users_guide/sediment.md).

| Case | Pickup law | Settling coefficient β |
|---|---|---|
| `C1` to `C13` | Itakura-Kishi | 1 (default; vertically uniform concentration) |
| `C1_beta` to `C13_beta` | Itakura-Kishi | $`\beta = a/(1-e^{-a})`$, $`a = w_f/(0.2\,\kappa\,u_*)`$ (`f_suspbeta = 1`); larger where the flow is weak and the sand gathers at the bed |
| `C1_vr` to `C13_vr` | van Rijn pickup function (made from experiments at 1.5 to 6 m/s, with a damping in strong flows) | as in `_beta` |

The shear stress in the van Rijn pickup function is the one for the roughness of the grains, but the beds of the flume are
smooth sand and mortar, so the roughness of the flow, 0.012, is used as it is (`sed_rn` is not given).

## How to run

```bash
cd examples/tsunami_dune
make                # links to the executables, and the input and settings
make -j4 run        # 9 experiments x 3 settings (27 cases)
make -j4 sens       # sensitivity (25 cases)
make figs           # figures (Japanese and English) and tables
```

The grid is one row wide, so each case runs on one thread and `-j` sets how many run side by side. A case takes about 20
seconds (1 to 2 minutes with 5 cm cells) and writes 3 to 6 MB. A single case is run by `./encflow param.txt` (C8) or
`./encflow param_C8_beta.txt`. `make figs` needs numpy and matplotlib.

## Results

### Water levels and velocities

![Water level or depth and velocity in the fixed-bed channel](figs/hydro.svg)

This compares the measurements in the fixed-bed channel with computations on a fixed bed without sediment (`_fix`). The
height of the incoming wave, the flow running inland over the dune, and the time and strength of the return flow agree
with the measurements without fitting any coefficient.

- At the points x = 20 to 80 m of the five experiments, the rms difference over 20 to 100 s is 0.3 to 5.0 cm for the
  level (the depth on land) and 0.12 to 0.80 m/s for the velocity. At x = 50 to 80 m the maximum depth is 0.89 to 1.16
  times and the maximum velocity 0.78 to 1.29 times the measured one.
- On land the front arrives earlier than measured (0.5 to 0.9 s at x = 50 m, 1.3 to 1.7 s at x = 80 m for the peaked
  waves), because the velocity of the front comes out somewhat large. Only in C7 it arrives 0.7 to 1.5 s late at x = 72
  to 80 m.
- In front of the dune (x = 40 m) and just behind it (44 m) the maximum velocity is 0.9 to 1.6 times the measured one,
  mostly larger. At x = 44 m in C8 the measured depth stays at 0.28 to 0.30 m from 37 to 41 s, while the computed one
  falls from 0.25 m at 36 s to 0.13 m at 41 s. The hydraulic jump behind the dune is probably at a different place.

### Advance of the tsunami and the suspended sand

![Water surface, bed and concentration of suspended sand in C8](figs/evolution.webp)

This is the computation of C8. The tsunami reaches the shoreline at 33 s, passes the dune, and advances to x = 49 m at
35 s and 79 m at 45 s. The sand gathers at the front, and with the default setting the concentration at the front is
still 2 % at 45 s. With the settling coefficient from the vertical profile the sand behind the front settles first, and
the concentration at the front is 1 % or less at 45 s. With the van Rijn pickup function the concentration is several times
that of the default and reaches 11 to 13 % at the front at 35 to 38 s (the vertical axis of panel (b) ends at 6 %). A
concentration above 10 % by volume is outside the assumption of the model that the sand does not affect the flow.

### The bed around the dune

![Bed change around the dune](figs/bedchange.svg)

Gray and black are the measurement, the colored lines the computations (the dune is 20 cm high, so the change continues
below the panels). The loss of the dune and the thin deposit beyond it agree with every setting. The differences are:

- **Scour behind the dune**: the measurement scours the landward foot of the dune (x = 41.2 to 43 m) by 4 to 9 cm, and
  the computations with the Itakura-Kishi law hardly at all. The erosion at the time of the deepest scour during the
  experiment is given in the paper as 250, 280 and 350 kg/m for the peaked waves C3, C8 and C13. The computation gives 53,
  52 and 69 kg/m (default) and 27, 31 and 45 kg/m (`_beta`), 20 % or less. A 5 cm grid does not change this (54, 54 and
  66 kg/m). The van Rijn pickup function scours 199, 256 and 309 kg/m, 80 to 90 % of the measurement. The scoured stretch is
  longer than measured, and the scour shallower.
- **Offshore deposit**: at x = 20 to 40 m the measurement deposits 93, 66, 37 and 44 L/m in C2, C3, C7 and C8. The
  default computation gives 25, 25, 12 and 4 L/m, 40 % or less. The van Rijn pickup function gives 37, 14, −4 and −23 L/m:
  in C7 and C8 it erodes the stretch where sand should settle. On the land with the slope 0 (C12 and C13) the measurement
  also erodes this stretch (15 and 39 L/m), but the computation erodes 155 and 145 L/m.

### The sand deposited on land

![Mass of the sand deposited on land](figs/deposits.svg)

Mass of the sand deposited on the land without sand, x > 50 m (logarithmic vertical axis).

- **The measured deposit** is thickest at x = 50 to 55 m (17 kg/m², about 10 mm, on average in C8) and decreases inland.
  With the slope 0.01 it continues almost to the limit of the run-up, and in C12 and C13 with the slope 0 to the end of
  the channel.
- **The default setting** passes through the measured points farther inland (x > 60 m) but gives too little at x = 50 to
  60 m, where the peaked waves C3, C8 and C13 reach 14 %, 2 % and 11 % of the measurement. The sand does not settle while
  the flow is strong and settles farther inland where the flow weakens.
- **`_beta`** brings the decrease inland closer to the measurement and deposits more sand at x = 50 to 60 m in C3 and C8
  (31 % and 13 % of the measurement), but the whole deposit gets smaller.
- **`_vr`** brings the amount at x = 50 to 60 m closer to the measurement (132 %, 44 % and 44 % in C3, C8 and C13), but with
  the peaked waves it passes above the measured points farther inland: too much sand.
- For means over 5 m, the geometric mean of the ratio computed / measured is 0.58 (default), 0.33 (`_beta`) and 1.72
  (`_vr`), and the rms of its common logarithm 0.71, 0.66 and 0.49. The amount in a 5 m stretch differs by a factor of
  about 5 on average (about 3 with `_vr`).

### Comparison of the amounts

![Dune erosion, sand carried inland, overflowing sand and centroid of the deposit](figs/amounts.svg)

The values are measured / default / `_beta` / `_vr`. The sand carried inland is the sum of the sand deposited on land and
the sand that overflowed the end of the channel.

| Experiment | Dune erosion (L/m) | Sand carried inland (kg/m) | Overflowing sand (kg/m) | Centroid of the deposit on land x (m) |
|---|---|---|---|---|
| C1 | — | 7.2 / 4.6 / 0.2 / 1.6 | — / 0 / 0 / 0 | 52.0 / 52.9 / 53.8 / 51.3 |
| C2 | 117 / 80 / 80 / 125 | 8.5 / 9.4 / 0.4 / 6.2 | — / 0 / 0 / 0 | 52.0 / 52.4 / 52.1 / 51.1 |
| C3 | 110 / 89 / 88 / 125 | 114 / 98 / 67 / 294 | 24.4 / 65.6 / 29.6 / 122.6 | 56.7 / 61.3 / 59.2 / 59.6 |
| C6 | — | 46 / 41 / 19 / 104 | — / 0 / 0 / 0 | 58.3 / 64.8 / 58.8 / 60.7 |
| C7 | 102 / 84 / 82 / 115 | 85 / 55 / 26 / 131 | — / 0 / 0 / 0 | 55.9 / 61.5 / 57.3 / 58.5 |
| C8 | 103 / 81 / 79 / 113 | 181 / 108 / 82 / 351 | 1.0 / 8.8 / 3.8 / 13.0 | 60.9 / 76.2 / 69.1 / 69.6 |
| C11 | 43 / 36 / 36 / 54 | 14.9 / 8.9 / 4.9 / 15.0 | — / 0 / 0 / 0 | 53.7 / 55.6 / 56.9 / 56.2 |
| C12 | 70 / 57 / 56 / 98 | 158 / 134 / 80 / 360 | 9.4 / 32.3 / 15.6 / 90.8 | 64.5 / 67.7 / 62.9 / 64.5 |
| C13 | 45 / 52 / 51 / 86 | 261 / 190 / 140 / 568 | 48.0 / 88.3 / 38.0 / 182.2 | 65.7 / 76.2 / 71.9 / 72.6 |

- **The order of the experiments is right.** Every setting reproduces that more sand is carried inland on gentler land
  slopes and by larger waves (default: C2 < C7 < C12, C3 < C8 < C13).
- **The amount changes by a factor of 4 to 5 with the setting.** In C3, C6, C7, C8, C12 and C13 the ratio of the sand
  carried inland to the measurement is 0.60 to 0.89 (default), 0.30 to 0.59 (`_beta`) and 1.54 to 2.59 (`_vr`). The
  measurement lies between them.
- **Effect of the dune**: with the dune more sand is carried inland. For the slope 0.01 the ratio of C7 to C6 is 1.9 in
  the measurement and 1.4 (default) and 1.3 (`_beta` and `_vr`) in the computation. For the slope 0.02 the ratio of C2 to
  C1 is 1.2 in the measurement and 2 to 4 in the computation: the direction agrees and the size does not.

### Concentration of suspended sand

![Concentration of suspended sand at x = 44 m](figs/concentration.svg)

After the front has passed (mean of 38 to 46 s), the measurement of C2, C3, C8 and C13 is 1.8 to 2.9 %, and the
computation with the Itakura-Kishi law 0.6 to 0.7 % (default) and 0.2 to 0.4 % (`_beta`). The measurement is a point 5 cm
above the bed and the computation a depth average, but the depth in this period is 6 to 22 cm, and with the exponential
profile used by `f_suspbeta` the concentration at 5 cm is at most 1.6 times the depth average. The position of the sensor
cannot explain the difference, and the pickup of the Itakura-Kishi law is probably too small. The second hump of the
measurement in C2 and C3 (the return flow at 60 to 80 s) is also too low.

With the van Rijn pickup function the concentration is 1.7 to 2.8 %, 0.9 to 1.0 times the measurement (converted to the
height of 5 cm it becomes up to 1.6 times larger). The second hump in C2 and C3 also appears. The concentration and the
scour behind the dune agree and yet too much sand arrives inland, so the excess probably comes less from the pickup than
from too little settling on the way and from the simplification to one grain size (30 % of the sand of the experiment is
coarse, 0.5 mm and 2 mm); the causes have not been separated.

## Sensitivity

Results of changing one setting at a time in the five experiments C2, C3, C7, C8 and C13. The values are means over the
five experiments, or ratios computed / measured in the order C2 / C3 / C7 / C8 / C13.

![Sensitivity to the settling coefficient, the grain roughness and the grid](figs/sensitivity.svg)

| Setting | Ratio of the dune erosion (mean) | Ratio of the sand carried inland | Mean error of the centroid (m) |
|---|---:|---|---:|
| default | 0.85 | 1.11 / 0.87 / 0.65 / 0.60 / 0.73 | 7.3 |
| `_beta` (settling coefficient from the vertical profile) | 0.83 | 0.05 / 0.59 / 0.30 / 0.45 / 0.54 | 3.7 |
| `_vr` (the same with the van Rijn pickup function) | 1.26 | 0.73 / 2.59 / 1.54 / 1.94 / 2.18 | 4.4 |
| `_vrh` (`_vr` with half the coefficient) | 1.03 | 0.29 / 1.44 / 0.84 / 1.07 / 1.25 | 4.4 |
| `_b3` (Itakura-Kishi law with the constant settling coefficient 3) | 0.83 | 0.06 / 0.57 / 0.32 / 0.42 / 0.53 | 3.8 |
| `_rn` (shear stress on the sand from the grain roughness 0.0101) | 0.58 | 0.87 / 0.62 / 0.58 / 0.50 / 0.49 | 6.2 |
| `_dx5` (5 cm grid) | 0.89 | 1.31 / 0.93 / 0.69 / 0.62 / 0.74 | 7.5 |

- **Settling coefficient**: the constant value 3 gives almost the same result as `_beta`, because the coefficient from the
  vertical profile has a median of 2.9 to 4.1 on land, weighted by the suspended sand. Instead of searching for a constant
  value, the setting that derives it from the flow can be used.
- **Coefficient of the van Rijn pickup function**: with half the value (0.000165) the dune erosion and the amount of sand
  carried inland agree with the measurement, but the concentration at x = 44 m falls to 50 % and the scour behind the dune
  to 40 % of the measured ones (92, 120 and 152 kg/m in C3, C8 and C13). The range of the coefficient given in the paper is
  ±30 %, and half the value lies outside it. It is a value fitted to these measurements, and there is no basis for using it
  elsewhere.
- **Grain roughness** (`sed_rn`): the bed of the flume is smooth and the roughness of the flow, 0.012, is close to that of
  the grains, 0.0101. Using the grain roughness reduces the erosion and the transport and moves the result away from the
  measurement. At field scale, where the roughness of the flow is much larger than that of the grains, the situation is
  different ([tsunami_deposit](../../tsunami_deposit/en/README.md)).
- **Grid**: with 5 cm cells the dune erosion grows by 3 to 7 % and the sand carried inland by 2 to 18 %. The grid cannot
  explain the differences from the measurement.

## What this model cannot represent and the limits of accuracy

- **The local thickness differs by a factor of 3 to 5 on average.** Use the result for a rough estimate of the amount
  and the extent. It is not suited for inferring the size of a tsunami from the thickness at a point.
- **The choice of the pickup law and of the settling coefficient changes the amount of sand inland by a factor of 4 to
  5.** In the flows of this experiment (2 to 5 m/s) the Itakura-Kishi law gives smaller concentrations than measured. The
  van Rijn pickup function gives the right concentration but carries too much sand inland.
- **The scour behind the dune** is dug by the plunging flow behind the dune with its eddies and vertical motion. A
  depth-averaged flow does not have this process. Where the van Rijn pickup function gives the right amount, the sand is
  dug only by the bed shear stress of the fast flow after the plunge, and the scoured stretch is longer than measured.
  According to the paper, 14 to 30 % of the sand deposited on land by the peaked waves comes from offshore and the rest
  from the dune and the area behind it. The missing scour with the Itakura-Kishi law is one reason for the small computed
  deposit.
- **Mixture**: the computation uses one grain size (0.2 mm). The fining inland and the inverse grading seen in the
  measurement cannot be represented.
- **Floating mud**: in the experiment a foam of fine particles floats on the water surface to the limit of the run-up.
  This transport is not in the computation.
- **Ripples of the water surface at the front**: over about 10 m behind the front running on land, the computed water
  surface has ripples 2 to 8 cm high. Their spacing is proportional to the grid (1 m with 10 cm cells, 0.5 to 0.7 m with
  5 cm cells), so they are a product of the computation. They hardly affect the comparison of depths and velocities or the
  amount of sand (sensitivity to the grid).
- **Side walls**: the friction of the side walls of the 0.6 m wide channel is not included.

## Source and terms of use of the data

The experimental data are Yoshii, Tanaka and Matsuyama (2018) TSTLE (Mendeley Data, doi:10.17632/7348bmbbsx.1), published
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The mass of the deposit on land was read from the figures
of the supplementary information of the two papers (open access, CC BY 4.0). The header of each file in `data_yoshii/`
gives the source and the processing.

`extract_yoshii.py` does the processing: thinning in time (means or medians), 0.05 m means of the bed change, reading the
heights of the bars from the vector graphics, and handling of missing values. `data_yoshii/` is in the repository, so the
computation and the figures do not need the original data.

## References

- Yoshii, T., Tanaka, S. and Matsuyama, M. (2017): Tsunami deposits in a super-large wave flume, *Marine Geology*, 391,
  98–107. doi:[10.1016/j.margeo.2017.07.020](https://doi.org/10.1016/j.margeo.2017.07.020)
- Yoshii, T., Tanaka, S. and Matsuyama, M. (2018): Tsunami inundation, sediment transport, and deposition process of
  tsunami deposits on coastal lowland inferred from the Tsunami Sand Transport Laboratory Experiment (TSTLE), *Marine
  Geology*, 400, 107–118. doi:[10.1016/j.margeo.2018.03.007](https://doi.org/10.1016/j.margeo.2018.03.007)
- Yoshii, T., Tanaka, S. and Matsuyama, M. (2018): Tsunami Sediment Transport Laboratory Experiment (TSTLE), Mendeley
  Data, V1. doi:[10.17632/7348bmbbsx.1](https://doi.org/10.17632/7348bmbbsx.1)
- van Rijn, L. C., Bisschop, R. and van Rhee, C. (2019): Modified sediment pick-up function, *Journal of Hydraulic
  Engineering*, 145(1). doi:[10.1061/(ASCE)HY.1943-7900.0001549](https://doi.org/10.1061/%28ASCE%29HY.1943-7900.0001549)
- Benchmark problem 3 of tsunami sediment transport (TSTLE):
  [NTHMP Benchmark Problem #3](https://www1.udel.edu/kirby/tsunami_sediment/problems/benchmark_3.html)

## Related documents

- [Sediment on coasts and at river mouths](../../../docs/en/users_guide/coastal_sediment.md) (primer: how tsunamis carry sand)
- [Sediment and terrain change](../../../docs/en/users_guide/geomorph.md) (tables of the bedload and suspended-load
  settings)
- [Sediment transport](../../../docs/en/users_guide/sediment.md) (formulas of the pickup laws `f_esform`, the settling
  coefficient `f_suspbeta` and the grain roughness `sed_rn`)
- [Applications of sediment and terrain change](../../../docs/en/users_guide/geomorph_applications.md) (how to set up a
  computation of tsunami deposits)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (cells with a prescribed level `&list_bound_stage`)
- [test/suspbeta](../../../test/suspbeta/en/README.md) (verification of the settling coefficient, the pickup function and
  the grain roughness)
- [tsunami_deposit](../../tsunami_deposit/en/README.md) (a section at field scale: effects of a coastal levee and a
  coastal forest, and mud)
- [tsunami_harbor](../../tsunami_harbor/en/README.md) (flume experiment of a tsunami in a harbor and the bed changes)
