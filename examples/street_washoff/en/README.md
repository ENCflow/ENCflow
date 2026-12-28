# street_washoff — Washoff of street sediment and the turbid first flush in a full-scale street experiment (Naves et al. 2020), computed and compared with the measurements

English mirror of [examples/street_washoff/README.md](../README.md).

Sediment that has built up on a road is washed off by rain, and at the start of the rain highly turbid water enters the
gully pots (the first flush). This example compares the phenomenon with an experiment on a full-scale street.
Naves et al. (2020) placed sediment of known mass and grain size on a 36 m² model street with a sidewalk, a curb, a
roadway and 2 gully pots, and washed it off with 5 minutes of artificial rain. The terrain, the rain distribution, the
discharge into the gully pots, the depth and velocity, the suspended solids concentration at the inlets of the gully
pots and the mass of sediment left after the rain are published.

The example computes the experiment with the shallow water flow on a 10 cm grid and the washoff of the surface pool of
the [water-quality module](../../../docs/en/users_guide/wq.md). The washoff coefficient is set only from the mass of
sediment left in the 50 mm/h tests, and is checked against the 30 and 80 mm/h tests, the change of the concentration
over time and the distribution of the sediment left. It is also compared with the customary coefficient of the urban
drainage model SWMM.

**Summary of the results**:

- **The discharge into the gully pots agrees without fitting the roughness.** With Manning's n left at the ENCflow
  default of 0.015, the steady discharge of the 2 gully pots together is 1.04 to 1.11 times the measured one. The rise
  comes 0 to 10 s early.
- **One raindrop coefficient holds roughly for the total mass washed off in all 3 rains.** With the coefficient set at
  50 mm/h, the error of the mass left is within 6 % of the placed mass in 7 of the 10 conditions at 30 and 80 mm/h.
  The exception is the fine sands (D2 and D3): in the weak rain of 30 mm/h only about a tenth or less is washed off in
  the measurements, but the computation washes off about a quarter.
- **The coefficient differs by more than 3 times with the grain size of the sediment.** It is 200 /m for sediment with
  a median grain size of 30 µm and 60 /m for 274 µm. For the sediment of mixed grain sizes it is 88 /m, half the
  customary value of SWMM (181 /m). With the customary value, the washoff of the mixed sediment comes out 1.7 to
  2.4 times the measured one.
- **One coefficient does not give the high turbidity at the start of the rain.** For the fine sediment (D1) at 50
  and 80 mm/h, the concentration in the first 100 s is less than half the measured one, and in the later part it is
  instead 1.3 to 2.7 times. Splitting the sediment into two components, one washed off quickly and one slowly
  (`wq_pool_frac`), narrows this difference. For the mixed sediment at 50 and 80 mm/h, the concentration at the start is
  then 0.88 to 1.02 times the measured one. At 30 mm/h, both computations tend to give too high a concentration at the
  start.
- **The shear washoff gives the right places where sediment remains, but not the difference with the rain intensity.**
  The distribution with sediment remaining away from the curb agrees better than with the raindrop washoff. On the
  other hand, the measured washoff grows from 41 g to 70 g with the rain intensity, while the computed one only grows
  from 50 g to 56 g. The washoff also continues after the rain stops and the concentration rises, unlike the measurements.
- **The sudden drop of the turbidity after the rain stops does not come out.** Over the 20 to 45 s across the end of
  the rain, the measured concentration falls to 0.06 to 0.38 times, but the computed one only to 0.28 to 0.71 times.
  With settling added the concentration drops suddenly, but then too little sediment is left on the street.

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Guide for use elsewhere](#guide-for-use-elsewhere)
- [What this model cannot represent, and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the data and conditions of use](#source-of-the-data-and-conditions-of-use)
- [Related documents](#related-documents)

## Experiment and data

![Layout of the street: elevation with the gully pots, the 7 areas and the depth sensors; measured rain; placed sediment](figs/setup.webp)

The experiment was done in an indoor facility of the University of A Coruña, Spain. The coordinates are those of the
experiment: x is the distance from the curb towards the roadway, and y the distance from the upstream edge towards the
downstream edge (the outflow channel). The blue frames in the figure are the 7 areas where the sediment was collected
after the rain.

- **Street**: a concrete roadway and a tiled sidewalk separated by a curb 0.15 m high. The roadway falls 2.0 % towards
  the curb and 0.3 % downstream (values obtained from the elevation measured by photogrammetry).
- **Drainage**: there are 2 gully pots 0.3 m square against the curb. Water that does not enter them leaves into the
  outflow channel at the downstream edge.
- **Rain**: drippers at a height of 2.6 m give rain of nominally 30, 50 and 80 mm/h for 5 minutes. A mesh below them
  adjusts the drop size and the uniformity. The rain distribution was measured with 144 vessels 0.5 m apart.
- **Sediment**: 4 classes (D1 to D4) sieved from sediment collected on roads, and D5, a mixture of them. The median
  grain sizes are 30, 99, 144, 274 and 165 µm in this order, and the density is 2557 kg/m³. 20 g per metre of curb
  (99.44 g in total) is placed in 4 bands, more of it nearer the curb.
- **Measurements**:

  | Quantity | Method | File of this example |
  |---|---|---|
  | rain intensity distribution | volume collected in 144 vessels | `rain.csv` |
  | elevation | photogrammetry (points 5 mm apart) | `elevation_dx10.csv`, `elevation_dx5.csv` |
  | discharge of the gully pots and the outflow channel | converted from the water level of the receiving tanks | `flow.csv` |
  | depth on the street (6 points) | ultrasonic distance sensors | `depth.csv` |
  | surface velocity | large-scale particle image velocimetry (LSPIV; in 2 ways, with fluorescent particles and with the bubbles made by the raindrops) | `velocity.csv` |
  | suspended solids concentration at the inlets of the gully pots | grab samples of about 180 mL | `tss.csv` |
  | sediment left after the rain | collected area by area with a vacuum cleaner (98 % recovered) | `mass_balance.csv` |
  | grain size distribution of the sediment | laser diffraction | `psd.csv` |

  The paper gives the error of the water balance as 1.6 % or less, and that of the sediment balance as at most 8 %
  (about 4 % root mean square).

The washoff tests were done for the combinations of the 5 sediments and the 3 rains. Besides the tests with sampling at
the inlets of the gully pots, tests without sampling were repeated under the same conditions, so there are 1 or 2
values of the mass left for each condition.

The judgements made in handling the data are as follows.

- **Water balance**: the total rain obtained from the gauges is about 0.03 L/s more than the total measured runoff in
  every rain. At 30 mm/h this is a little over a tenth of the rain. The paper does not explain the cause, so the
  computation makes no correction.
- **Discharge of the outflow channel at 30 mm/h**: the published time series gives 0.004 L/s, but Table 6 of the paper
  gives 0.0156 L/s. The value of Table 6 is the one that agrees with the total runoff measured in other tests, so the
  steady comparison uses Table 6.
- **Timing of the discharge of the outflow channel**: the values were measured at the outlet of a pipe, so they include
  the delay of the flow in the channel and the pipe. The rise is not compared.
- **Area where the sediment was placed**: read as y = 0.30 to 5.80 m from a figure in the documentation of the data. The
  total obtained from this area and the masses of the 4 bands is 99.53 g, which agrees with the 99.44 g of the
  experiment within 0.1 %.

## How the input is made

`make_init.py` writes the input for each grid to `input_dx10/` (and `input_dx5/` for the sensitivity) and the settings
of each case to `param_<case>.txt`. `param.txt` is the annotated setting for sediment D1 and rain of 50 mm/h.

- **Domain and grid**: the x and y of the experiment are taken as east and north of the computation, and an area of
  5.7 m × 5.8 m is covered with a 10 cm grid (57 × 58 cells). The sidewalk, the curb and the roadway are all
  represented by the elevation raster.
- **Elevation**: the median of the photogrammetry points in each cell. With the mean, the cells of the curb would get
  an intermediate height that does not exist.
- **Gully pots**: the cells of the 0.3 m squares are always-empty
  [prescribed water level cells](../../../docs/en/users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage)
  (`stage_eta = -999`). The water and sediment that enter them are removed there and recorded in the ledger. Their
  ground elevation is that of the lowest cell around them.
- **Outflow channel**: the downstream edge is free outflow. The other edges are walls.
- **Rain**: the distribution interpolated from the gauges is given constant for 5 minutes.
- **Initial loss**: the first 0.5 mm of rain is subtracted as the part used to wet the surface and fill its
  depressions (`&list_intercept`). The value was set from the rise of the runoff at 50 mm/h.
- **Sediment**: the masses of the 4 bands, weighted by the fraction of each cell covered by a band, are put into the
  initial pool `fn_wq_bd0`.

## Settings of the computation

The washoff moves the sediment from the surface pool B to the water at the following rate
([the water-quality models](../../../docs/en/users_guide/wq_models.md#5-surface-buildup-and-washoff)).

```math
\frac{dB}{dt} = -\left[k_r P + k_f \max\!\left(\frac{\tau}{\tau_c} - 1,\ 0\right)\right] B
```

$`P`$ is the rain intensity and $`\tau`$ the shear stress of the flow. The term of $`k_r`$ (`wq_wash_kr`) is the
raindrop washoff and that of $`k_f`$ (`wq_wash_kf`) the shear washoff; this example uses one of them at a time. The
raindrop washoff has the same form as the exponential washoff of SWMM (with an exponent of 1).

| Computation | Formula | Coefficient | Cases |
|---|---|---|---|
| flow only | a tracer of 1000 mg/L in the rain | — | `tr` |
| one coefficient | raindrop | D1 200, D2 135, D3 120, D4 60, D5 88 /m | `d1` to `d5` |
| two components (runs of each component added) | raindrop | fast component 500 /m, slow component 60 /m | `fast` and `d4` |
| two components (one run; D5 only) | raindrop, the pool split into two components | the same; fractions 0.12 and 0.88 | `d5two` |
| shear | shear (D1 only) | $`k_f`$ = 0.003 /s, $`\tau_c`$ = 0.1 N/m² | `shear` |

- **How the coefficients are set**: to match the mass left in the 50 mm/h tests. The 30 and 80 mm/h tests and the
  measured concentrations are not used. The exception is the coefficient of the fast component of the two components,
  described next.
- **Two components**: a fraction $`a`$ of the placed sediment is taken to be washed off quickly and the rest slowly.
  The 2 coefficients are common to the 5 sediments.
  - The coefficient of the slow component is the 60 /m of the coarsest sediment, D4. The 500 /m of the fast component
    is a round value chosen by looking at how the concentration of D1 falls. Computations with 250 /m and 1000 /m are
    given in "Sensitivity".
  - The fraction $`a`$ is set for each sediment from the mass left at 50 mm/h. The values are 0.51 for D1, 0.31 for
    D2, 0.26 for D3, 0 for D4 and 0.12 for D5.
- **Superposition**: the washoff formula is proportional to B, so results computed with the pool split into parts can be
  added. Every run places 99.44 g, and `plot_results.py` multiplies by the fractions after the computation. "Two
  components" in the figures and tables is this value. As the fractions can be changed without running again, this suits
  the search for them.
- **One run**: once the fractions are known, `wq_pool_frac` splits the pool into components and one run is enough.
  `d5two` computes D5 with `wq_pool_frac = 0.12, 0.88` and `wq_wash_kr = 500, 60`. Its difference from the superposition
  is given after Table 5.
- **Tracer**: the discharge written for transects has steps of 0.1 L/s, too coarse for this experiment. The discharge is
  therefore read from the load of a run with a tracer of 1000 mg/L in the rain (1 g/s corresponds to 1 L/s).
- **Mass entering the gully pots**: the total of the 2 gully pots is taken from `out_stage_g` of the ledger `wq.csv`,
  and it is divided between them by the ratio of the loads of the transects around each. The concentration is the ratio
  of the transect loads of the sediment run and the tracer run.

The time step is 0.1 s and the computed time 420 s (the rain lasts until 300 s). The moving-front depth limit `dd` and
the lower limit of the depth in the friction term `dv` are 1e-4 m, because with the default of 1e-3 m the flow about
1 mm deep on the street stops. The roughness is uniform at n = 0.015 and not fitted to the measurements.

## How to run

```bash
cd examples/street_washoff
make                                # links to the executables, and the input and settings (make_init.py)
OMP_NUM_THREADS=1 make -j4 run      # the 27 cases of the 3 rains (10 cm grid)
make figs                           # figures (Japanese and English) and the tables (English)
OMP_NUM_THREADS=1 make -j4 sens     # the 15 sensitivity cases (optional; "Sensitivity")
```

On a 4-core machine, `make run` takes about 6 minutes, `make sens` about 8 minutes and `make figs` about 20 seconds.

The results are written to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only
the finished cases for the figures and tables. The measured values `data_naves2020/` are included in the example, so the
published data need not be downloaded again.

## Results

The numbers are copied from the tables of `plot_results.py` (printed on the screen in English).

### Discharge, depth and velocity

![Time series of the discharge of gully pot 1, gully pot 2 and the outflow channel: measured and computed](figs/discharge.svg)

Table 1 Steady discharge (200 to 290 s) and the time when half of it is reached (measured / computed)

| Rain (mm/h) | Gully pot 1 (L/s) | Gully pot 2 (L/s) | Outflow channel (L/s) | Time, gully pot 1 (s) | Time, gully pot 2 (s) |
|---|---|---|---|---|---|
| 30 | 0.047 / 0.050 | 0.144 / 0.162 | 0.016 / 0.025 | 117 / 114 | 119 / 119 |
| 50 | 0.088 / 0.089 | 0.245 / 0.259 | 0.034 / 0.046 | 87 / 77 | 87 / 85 |
| 80 | 0.140 / 0.136 | 0.341 / 0.366 | 0.058 / 0.065 | 73 / 63 | 71 / 67 |

- The total of the 2 gully pots is 1.11, 1.05 and 1.04 times the measured one. Including the outflow channel, the
  computation is about 0.03 L/s more, the same as the difference between the rain of the gauges and the measured runoff.
- After the rain stops, the measured discharge falls later than the computed one.

Table 2 Steady depth (mm; measured / computed). S7 to S9 are 0.1 m from the curb and S10 to S12 1.0 m from it.

| Rain (mm/h) | S7 | S8 | S9 | S10 | S11 | S12 |
|---|---|---|---|---|---|---|
| 30 | 1.7 / 1.6 | 3.0 / 4.4 | 3.4 / 5.2 | 1.3 / 0.7 | 1.5 / 0.1 | 0.6 / 0.3 |
| 50 | 2.7 / 2.0 | 4.4 / 5.2 | 5.1 / 6.2 | 1.8 / 0.9 | 1.8 / 0.1 | 1.4 / 0.4 |
| 80 | 3.5 / 2.4 | 5.8 / 5.9 | 6.1 / 7.2 | 2.5 / 1.2 | 1.7 / 0.2 | 1.3 / 0.5 |

- Along the curb, the order of the depths increasing towards gully pot 2 agrees, but the difference at each point is −31
  to +53 %.
- The depth of the thin flow on the roadway is around half the measured one or less, and only about a tenth at S11. In a
  flow 1 to 2 mm deep, the value changes with where on the fine roughness of the surface the point lies, which the
  single elevation of a 10 cm cell cannot represent.

![Steady depth-averaged velocity at 50 mm/h: measured (particles and bubbles) and computed](figs/velocity.webp)

The measured surface velocity is multiplied by 0.85, as in the paper, to give the depth-averaged velocity. Velocities above
18 cm/s have the same color (the largest computed one is 28 cm/s, just before gully pot 2). On the roadway (beyond 0.3 m
from the curb), the 2 methods of measurement differ by about 2 times, and the computation lies between them. The flow
accelerating along the curb towards gully pot 2 and the streaky flow on the roadway also appear. In the 10 cm next to the
curb, the velocity comes out 1.3 to 1.9 times the measured one, too fast.

### Mass of sediment left

![Mass left for the 5 sediments and 3 rains, and the fraction left in the 7 areas for D1: measured and computed](figs/residual.svg)

Table 3 Sediment left on the street after the rain (g; the placed mass is 99.44 g). The measured values are those of each
test. The computations at 50 mm/h are the condition used to set the coefficients.

| Sediment | Rain (mm/h) | Measured | One coefficient | Two components | Other computations |
|---|---|---|---|---|---|
| D1 | 30 | 55.6, 61.9 | 64.3 | 60.1 | shear 49.5 |
| D1 | 50 | 50.5, 40.7 | 45.4 | 45.6 | shear 45.5 |
| D1 | 80 | 29.8, 28.9 | 30.1 | 36.5 | shear 43.3 |
| D2 | 30 | 89.1 | 74.0 | 70.7 | |
| D2 | 50 | 58.5 | 58.5 | 58.5 | |
| D2 | 80 | 47.8, 47.4 | 44.3 | 49.4 | |
| D3 | 30 | 95.0 | 76.4 | 73.6 | |
| D3 | 50 | 62.1 | 62.1 | 62.1 | |
| D3 | 80 | 64.5, 54.9 | 48.4 | 52.9 | |
| D4 | 30 | 84.7 | 87.1 | 87.1 | |
| D4 | 50 | 79.0 | 78.5 | 78.5 | |
| D4 | 80 | 69.5 | 69.3 | 69.3 | |
| D5 | 30 | 85.8, 85.9 | 81.9 | 80.5 | superposition 78.5 |
| D5 | 50 | 72.3, 68.7 | 70.4 | 70.5 | superposition 65.7 |
| D5 | 80 | 62.6, 62.2 | 58.6 | 61.4 | superposition 53.7 |

- **The raindrop washoff with one coefficient is within ±6 g in 7 conditions.** This is about the same as the difference
  between 2 tests under the same conditions (at most 10 g).
- **The fine sands in weak rain do not agree.** For D2 and D3 at 30 mm/h the measured mass left is 89 and 95 g, but the
  computed one 74 and 76 g. A threshold-like behaviour, with the sediment hardly moving in weak rain, cannot be
  represented by a formula proportional to the rainfall. For D3 at 80 mm/h, too, 11 g too much is washed off.
- **Adding the coefficients of each grain size washes off too much of the mixed sediment.** "Superposition" in the table
  is the sum of the computations of D1 to D4 with the fractions closest to the grain size distribution of D5 (D1 19 %,
  D2 17 %, D3 19 %, D4 45 %). It washes off 5 to 9 g more than measured. A possible reason is that fine grains remain in
  the shelter of coarse ones, but this experiment alone cannot confirm it.
- **The places where sediment remains do not agree with the raindrop washoff.** In the measurements, most of the sediment
  beyond 0.3 m from the curb (areas 6 and 7) remains. The raindrop washoff depends only on the rain intensity and washes
  off about the same fraction in every area. The shear washoff agrees because it washes only along the curb, where the
  flow gathers.
- **The shear washoff responds too weakly to the rain intensity.** The fraction of the sediment lying where the shear
  stress exceeds the critical value is 64 % at 30 mm/h and only 76 % at 80 mm/h. Sediment where it is exceeded is washed
  off well even in weak rain, and sediment where it is not does not move even in strong rain.
- **Using the 2 terms together gives results in between.** With half the raindrop coefficient and the rest matched by the
  shear coefficient (0.30 times), the mass left of D1 is 56, 46 and 37 g. The fraction left in areas 6 and 7 rises to 51
  to 81 %, closer to the measurements. These values were obtained from the fractions left in the 2 computations (the flow
  does not depend on the washoff, and the pool falls exponentially).

Some measured values in areas 6 and 7 exceed 100 %. The initial mass there is small, 5 to 8 g, so sediment moved from
other areas and errors of the collection probably have a large effect.

### Washoff coefficient and grain size

![Raindrop washoff coefficients obtained from the mass left in each test, against the median grain size of the sediment](figs/coefficient.svg)

The points in the figure are the raindrop coefficients that exactly match the mass left in each test. If the points of a
sediment are close to each other regardless of the rain intensity, the mass washed off is determined by the rainfall.

- The coefficients of D1, D4 and D5 are within ±25 % of their mean in every rain. In this range there is no need to change
  the power of the rain intensity (the exponent of SWMM) from 1.
- For D2 and D3, only the coefficients at 30 mm/h are small, 50 /m and 21 /m.
- The customary value of SWMM, 4.6 /in (181 /m), is close to that of D1 with a median grain size of 30 µm. The value comes
  from the assumption that 0.5 in of runoff in 1 hour washes off 90 % of the load, and the SWMM reference manual (Rossman
  and Huber 2016) says that it has no support from direct measurements.
- The same manual reports the values that Sonnen (1980) obtained from sediment transport theory, 0.052 to 6.6 /in (2 to
  260 /m). They are larger for smaller grains and for weaker rain, and mostly smaller than 4.6 /in. The values of this
  experiment agree with that range and with the trend with the grain size. They do not agree with the trend with the rain
  intensity: the coefficients of the fine sands (D2 and D3) become smaller in weak rain.

### Suspended solids concentration at the inlets of the gully pots

![Suspended solids concentration at the inlets of the gully pots for the fine sediment D1: measured, and computed with one coefficient, two components and the shear washoff](figs/tss_d1.svg)

Table 4 Ratio of the computed to the measured concentration for sediment D1 (gully pot 1 / gully pot 2). The start is the
mean of the samples until 100 s, and the later part that from 200 s to the end of the rain. The error is the root mean
square of the difference of the logarithms.

| Rain (mm/h) | Computation | Ratio at the start | Ratio in the later part | Log error |
|---|---|---|---|---|
| 30 | one coefficient | 1.56 / 0.71 | 1.18 / 1.00 | 0.33 / 0.34 |
| 30 | two components | 2.12 / 0.98 | 1.11 / 1.02 | 0.43 / 0.15 |
| 30 | shear | 3.97 / 2.12 | 0.71 / 0.87 | 0.81 / 0.49 |
| 50 | one coefficient | 0.44 / 0.43 | 1.28 / 1.52 | 0.65 / 0.60 |
| 50 | two components | 0.59 / 0.57 | 1.00 / 1.14 | 0.46 / 0.39 |
| 50 | shear | 0.73 / 0.52 | 0.72 / 0.90 | 0.44 / 0.47 |
| 80 | one coefficient | 0.42 / 0.46 | 2.70 / 1.98 | 0.86 / 0.64 |
| 80 | two components | 0.52 / 0.58 | 1.71 / 1.21 | 0.64 / 0.40 |
| 80 | shear | 0.44 / 0.43 | 1.47 / 1.10 | 0.77 / 0.59 |

- The measured concentration falls faster in stronger rain. At 80 mm/h, the 4000 to 5600 mg/L at the start become about
  100 mg/L at 270 s.
- With one coefficient, the computed concentration falls slowly, too low at the start and too high in the later part.
- With two components, the log error at 50 and 80 mm/h is 30 to 40 % smaller. The concentration at the start is still 0.52
  to 0.59 times the measured one.
- At gully pot 1 at 30 mm/h, every computation gives too high a concentration at the start.

![Suspended solids concentration at the inlets of the gully pots for the mixed sediment D5: measured, and computed with one coefficient, two components and the superposition of D1 to D4](figs/tss_d5.svg)

Table 5 Ratio of the computed to the measured concentration for sediment D5 (gully pot 1 / gully pot 2)

| Rain (mm/h) | Computation | Ratio at the start | Ratio in the later part | Log error |
|---|---|---|---|---|
| 30 | one coefficient | 2.12 / 1.25 | 1.52 / 1.37 | 0.54 / 0.76 |
| 30 | two components | 2.65 / 1.58 | 1.48 / 1.39 | 0.66 / 0.84 |
| 50 | one coefficient | 0.83 / 0.77 | 1.08 / 1.36 | 0.29 / 0.31 |
| 50 | two components | 1.02 / 0.94 | 0.95 / 1.18 | 0.25 / 0.22 |
| 80 | one coefficient | 0.78 / 0.74 | 0.96 / 2.14 | 0.31 / 0.52 |
| 80 | two components | 0.93 / 0.88 | 0.77 / 1.69 | 0.30 / 0.39 |

For D5, which is closer to real road sediment, the concentration at 50 and 80 mm/h starts at 0.74 to 0.83 times even with
one coefficient, and at 0.88 to 1.02 times with two components. At 30 mm/h, the difference in the mass left (4 g) is a large part of
the washoff, and the concentration is also too high, 1.2 to 2.7 times.

**Computing the two components in one run gives almost the same result.** With the same fractions (0.12 and 0.88), the one run
(`d5two`) and the superposition of the two runs, one for each component, agree to rounding (10⁻⁷ of the maximum) in the
distribution of the sediment left on the street and to within 0.1 % in the mass that entered the 2 gully pots. The
concentration at the pots differs by at most 0.2 % of the maximum from 100 s until the rain stops. While the flow into the
pots is very small, the difference grows to 1.4 to 3.3 % just after the runoff starts and to 0.8 to 1.7 % after the rain
stops. The difference appears because the scheme that carries the concentration is not proportional to the
concentration (see the limitations of [test/wqwash](../../../test/wqwash/en/README.md)).

**The samples of the coarse sediments do not agree with the mass washed off.** Table 6 is the load into the gully pots
obtained from the concentration of the samples and the discharge, divided by the washoff obtained from the mass left
(which includes the part that left through the outflow channel). In the computations it is 0.86 to 0.91 in every
condition.

Table 6 Load obtained from the samples at the gully pots / washoff obtained from the mass left (measured)

| Rain (mm/h) | D1 | D2 | D3 | D4 | D5 |
|---|---|---|---|---|---|
| 30 | 0.74 | 1.26 | 1.67 | 0.41 | 0.71 |
| 50 | 0.92 | 0.78 | 0.44 | 0.67 | 0.74 |
| 80 | 0.77 | 0.88 | 0.60 | 0.66 | 0.73 |

- The ratios of D3 and D4 are small, probably because coarse grains moved close to the bed and rarely entered the samples.
  The computations matched to the mass left give higher concentrations than measured for these 2 (1.1 to 8 times in the
  ratio at the start).
- For D2 and D3 at 30 mm/h, the washoff is as small as about 10 g or less, and the error of the collection makes the ratio
  exceed 1.

**After the rain stops, the measured concentration falls suddenly.** Over the 20 to 45 s across the end of the rain, it
falls to 0.06 to 0.13 times for D1 and to 0.10 to 0.38 times for D5. In the computations with one coefficient and
two components these are 0.28 to 0.60 times and 0.30 to 0.71 times. Without the impact of the raindrops the sediment
settles, but these computations do not include settling ("Sensitivity").

In the computation with the shear washoff (D1), the concentration hardly falls over the same time (0.91 to 1.07 times) and
then rises instead, to 3.3 to 14 times that at the end of the rain by 420 s. The washoff continues while the flow along the
curb exceeds the critical shear stress, whereas the water from the roadway that diluted it runs out first.

### Share carried by the first flush

![Share of the sediment that entered the gully pots against the runoff depth: measured, and computed with one coefficient and two components](figs/firstflush.svg)

The size of a facility that stores the first flush is decided by how much of the load the first few millimetres of runoff
carry. The runoff depth is the volume of water that entered the gully pots divided by the area receiving rain (29.7 m²).
The higher the measurements lie above the thin straight line (constant concentration), the more the load is concentrated at
the start.

Table 7 Share of the sediment entering the gully pots during the rain that the first 0.5 mm and 1 mm of runoff carry (%)

| Sediment | Rain (mm/h) | Runoff during the rain (mm) | Measured | One coefficient | Two components |
|---|---|---|---|---|---|
| D1 | 30 | 1.2 | 62, 93 | 51, 83 | 57, 86 |
| D1 | 50 | 2.3 | 51, 72 | 34, 54 | 42, 63 |
| D1 | 80 | 3.7 | 49, 68 | 28, 45 | 38, 56 |
| D5 | 30 | 1.2 | 55, 89 | 48, 82 | 52, 84 |
| D5 | 50 | 2.3 | 39, 60 | 30, 49 | 35, 55 |
| D5 | 80 | 3.7 | 32, 47 | 23, 37 | 28, 44 |

- For the mixed sediment D5, the first 1 mm carries 47 to 89 % of the load. 1 mm is 27 to 86 % of the whole runoff.
- The computations underestimate the share carried by the first runoff. For the 1 mm of D5, they are 7 to 10 percentage
  points lower with one coefficient and 3 to 5 lower with two components.

## Sensitivity

These are computations of sediment D1 at 50 mm/h with the grid, the roughness, the initial loss and the coefficient of the
fast component changed, and with settling added (`make sens`).

Table 8 Sensitivity. The rise is the time when the discharge of the gully pots reaches half the steady value, the ratios
and the error are as in Table 4, and the last column is the concentration at 315 s (15 s after the rain stops). The values
are gully pot 1 / gully pot 2.

| Computation | Rise (s) | Mass left (g) | Ratio at the start | Ratio in the later part | Log error | Concentration at 315 s (mg/L) |
|---|---|---|---|---|---|---|
| measured | 87 / 87 | 50.5, 40.7 | — | — | — | 20 / 31 |
| base (one coefficient) | 77 / 85 | 45.4 | 0.44 / 0.43 | 1.28 / 1.52 | 0.65 / 0.60 | 213 / 243 |
| two components | 77 / 85 | 45.6 | 0.59 / 0.57 | 1.00 / 1.14 | 0.46 / 0.39 | 157 / 162 |
| 5 cm grid | 77 / 85 | 45.9 | 0.51 / 0.50 | 1.34 / 1.54 | 0.58 / 0.50 | 199 / 240 |
| 5 cm grid, two components | 77 / 85 | 46.1 | 0.67 / 0.67 | 1.04 / 1.14 | 0.41 / 0.27 | 146 / 158 |
| n = 0.012 | 71 / 80 | 45.9 | 0.41 / 0.39 | 1.30 / 1.49 | 0.70 / 0.67 | 203 / 229 |
| n = 0.020 | 86 / 94 | 45.2 | 0.50 / 0.50 | 1.28 / 1.54 | 0.56 / 0.50 | 232 / 260 |
| initial loss 0 mm | 42 / 51 | 41.0 | 0.27 / 0.26 | 1.14 / 1.37 | 0.95 / 0.94 | 190 / 219 |
| initial loss 1.5 mm | 143 / 151 | 55.6 | — | 1.66 / 1.91 | 0.36 / 0.62 | 280 / 306 |
| two components (fast component 250 /m, fraction 0.80) | 77 / 85 | 45.6 | 0.46 / 0.45 | 1.23 / 1.45 | 0.62 / 0.56 | 201 / 226 |
| two components (fast component 1000 /m, fraction 0.43) | 77 / 85 | 45.6 | 0.84 / 0.81 | 0.66 / 0.73 | 0.37 / 0.23 | 101 / 99 |
| lifting and settling | 77 / 85 | 7.0 | 1.14 / 1.31 | 1.09 / 0.69 | 0.23 / 0.54 | 0 / 7 |
| lifting and settling × 0.58 | 77 / 85 | 45.6 | 0.66 / 0.77 | 0.63 / 0.40 | 0.39 / 0.50 | 0 / 4 |

- **Grid**: with 5 cm, the discharge and the mass left do not change. The concentration at the start is about 15 %
  higher.
- **Roughness**: the rise moves by 4 to 9 s, but the steady discharge and the mass left are hardly affected.
- **Initial loss**: it has the strongest effect on the rise. 0.5 mm is the value set from the measured runoff; without it the
  runoff starts about 40 s earlier. The rain used for the initial loss does not wash off sediment either, so the mass left
  also changes, to 41 to 56 g. With 1.5 mm there is no flow yet at the time of the first sample, and the ratio at the start
  cannot be computed.
- **Coefficient of the fast component**: with 250 /m the results hardly differ from those with one coefficient. With
  1000 /m the concentration at the start comes closer, to 0.81 to 0.84 times the measured one, but in the later part it is
  too low, 0.7 times. In both, the fraction is matched again to the mass left at 50 mm/h.
- **Lifting and settling**: a computation in which raindrops lift the sediment (`wq_wash_kr` = 10000 /m) and it returns to
  the street at the settling velocity of 30 µm grains, 64 m/day (0.74 mm/s) (`wq_vs` and `f_wq_settle = 1`).
  - The turbidity falls at once when the rain stops, and the concentration at the start also comes closer to the
    measurements.
  - During the rain, almost all the sediment is washed off, and the mass left is 7 g, 15 % of the measured one. To give the
    measured mass left, only 58 % of the placed sediment would have to be taken as available for washoff ("× 0.58" in the
    table). The concentration in the later part is then too low, 0.40 to 0.63 times the measured one.

## Guide for use elsewhere

What this experiment allows us to say is the following. The values were set from one street and 5 minutes of rain, so use
them as a starting point until they are set again from observations.

- **For the total load**, the raindrop washoff with one coefficient is enough. As a guide, `wq_wash_kr` is 90 /m for road
  sediment of mixed grain sizes and 200 /m for fine, silt-sized sediment. The customary value of SWMM (181 /m)
  overestimates the washoff of mixed sediment.
- **For the high concentration of the first flush**, use two components. With settings such as `wq_pool_frac = 0.12, 0.88`
  and `wq_wash_kr = 500, 60`, one run gives the concentration, the load and the ledger together. The fraction of the fast
  component is 0.12 for the mixed sediment of this experiment and 0.51 for the fine sediment. To search for the fractions
  that match observations, run each component once as a single component, then multiply by the fractions and add; no
  further run is needed.
- **For pollutants attached to fine sediment**, use the coefficient of the fine sediment, not that of the whole sediment.
  If the grain size carrying the pollutant is known, choose from the figure of "Washoff coefficient and grain size".
- **Match the initial loss first.** When the start of the runoff moves by some tens of seconds, the comparison of the
  concentration at the start changes greatly ("Sensitivity").
- Some report that a single rain can wash off only a part of the sediment on a road (Egodawatta et al. 2007, Muthusamy et
  al. 2018). When computing long or successive rains, note that the raindrop formula keeps reducing the pool towards 0.

## What this model cannot represent, and the limits of accuracy

- **The range checked is one facility.** These are results for a 36 m² concrete street, 5 minutes of constant rain and
  20 g of sediment per metre of curb. Asphalt surfaces, traffic, long rain, rain of changing intensity and repeated rain
  have not been checked.
- **The rain is artificial.** The drops fall from a device 2.6 m high, so they may hit the ground more slowly than natural
  rain.
- **The immobility of fine sand in weak rain cannot be represented.** The raindrop washoff has no threshold of motion (D2
  and D3 at 30 mm/h).
- **The raindrop washoff does not give the distribution of the sediment left.** The shear washoff gives the distribution
  but not the difference with the rain intensity. Using the 2 terms together leaves about half of both shortcomings.
- **The concentration at the start is 0.52 to 0.59 times the measured one for the fine sediment even with two components.**
  The two components are a simplification of ENCflow's own, and the 2 coefficients and the fraction have no physical
  basis. A larger coefficient of the fast component brings the concentration at the start closer, but makes the later part
  too low ("Sensitivity").
- **The sudden drop of the turbidity after the rain stops cannot be represented.** With the raindrop washoff the drop is too
  small, and with the shear washoff the concentration rises instead. With settling the drop appears, but too little sediment
  is left on the street ("Sensitivity").
- **Sediment is carried in the same way as a dissolved substance.** Coarse grains moving close to the bed and deposition in
  the gully pots and pipes are not computed. `wq_pool_frac` splits only the sediment lying on the street; the
  concentration in the water is the total of the components. For the concentration of each grain size, use separate runs.
- **The depth of the thin flow on the roadway is around half the measured one or less.** The depth along the curb also
  differs by −31 to +53 % at each point.
- **The difference between the rain gauges and the runoff is left as it is.** The total rain is about 0.03 L/s more than the
  measured runoff, and the computed discharge is higher by that amount.
- **The measurements have limits too.** The mass left differs by up to 10 g under the same conditions, and the samples of
  the coarse sediments give less than the mass washed off (Table 6).

## Source of the data and conditions of use

The CSV files in `data_naves2020/` are values made with `extract_naves2020.py` from the following 2 published datasets. Both
are published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

- Naves, J., Anta, J., Suárez, J. and Puertas, J. (2019): *WASHTREET - Hydraulic, wash-off and sediment transport experimental data
  obtained in an urban drainage physical model*. Zenodo. [doi:10.5281/zenodo.3935914](https://doi.org/10.5281/zenodo.3935914)
- Naves, J., Anta, J., Suárez, J. and Puertas, J. (2019): *WASHTREET. Runoff velocity data using different Particle Image Velocimetry
  (PIV) techniques in a full scale urban drainage physical model*. Zenodo.
  [doi:10.5281/zenodo.3239401](https://doi.org/10.5281/zenodo.3239401)

The changes made to the original data are as follows.

- The elevation is the median of the points 5 mm apart in each cell of 5 cm and 10 cm.
- The discharge and depth are the time series smoothed by the authors, taken every 5 s. The values are not changed.
- The velocity is the mean in each 10 cm cell. The columns at both ends (up to 0.05 m from the curb) have abnormal values
  and are not used.
- The concentration, the mass left, the grain size distribution and the values of the rain gauges are copied as they are.

To make the files again from the original data, download `2_Rain_intensity_maps.zip`, `3_Elevation_data.zip`,
`5_Hydraulic_tests.rar` and `7_Wash-off_tests.zip` (the first record) and `5_VelocityResults.zip` (the second record), extract
them into one directory, and run the following.

```bash
python3 -I extract_naves2020.py <directory of the extracted files>
```

## References

- Egodawatta, P., Thomas, E. and Goonetilleke, A. (2007): Mathematical interpretation of pollutant wash-off from urban road surfaces
  using simulated rainfall. *Water Research*, 41(13), 3025–3031. (A coefficient that limits the fraction washed off by one
  rain. The text of the paper has not been checked; this is based on its abstract and the citation in Muthusamy et al. 2018.)
- Muthusamy, M., Tait, S., Schellart, A., Beg, M. N. A., Carvalho, R. F. and de Lima, J. L. M. P. (2018): Improving understanding of the
  underlying physical process of sediment wash-off from urban road surfaces. *Journal of Hydrology*, 557, 426–433. (An
  experiment on 1 m² of road surface. The fraction that can be washed off changes with the rain intensity and the slope.)
- Naves, J., Anta, J., Suárez, J. and Puertas, J. (2020): Hydraulic, wash-off and sediment transport experiments in a full-scale urban
  drainage physical model. *Scientific Data*, 7, 44. [doi:10.1038/s41597-020-0384-z](https://doi.org/10.1038/s41597-020-0384-z)
  (the paper of the experiment)
- Rossman, L. A. and Huber, W. C. (2016): *Storm Water Management Model Reference Manual, Volume III – Water Quality*.
  EPA/600/R-16/093, U.S. Environmental Protection Agency. (the exponential washoff and the origin of the customary value
  4.6 /in)
- Sonnen, M. B. (1980): Urban runoff quality: information needs. *Journal of the Technical Councils, ASCE*, 106(TC1), 29–40.
  (cited after Rossman and Huber 2016)

## Related documents

- [Surface buildup and washoff in the water-quality chapter](../../../docs/en/users_guide/wq.md#surface-buildup--washoff-nonlinear-l-q)
  (how to use `wq_bd0`, `wq_pool_frac`, `wq_wash_kr` and `wq_wash_kf`)
- [Surface buildup and washoff in the water-quality models](../../../docs/en/users_guide/wq_models.md#5-surface-buildup-and-washoff)
  (the formulas, the sources of the coefficients and the values of this experiment)
- [test/wqwash](../../../test/wqwash/en/README.md) (check that the formulas of washoff and buildup are computed as their
  exact solutions, and of the runs split into components)
- [Prescribed water level cells in the chapter on boundary conditions](../../../docs/en/users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage)
  (how the gully pots are represented)
- [Example catchment_metal](../../catchment_metal/en/README.md) (heavy metals in a catchment; washoff and sorption to
  suspended sediment)
- [Example sewer_hybrid](../../sewer_hybrid/en/README.md) (sewer network and surface flooding)
- [List of the examples](../../README.en.md)
