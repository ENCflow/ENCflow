# monai_valley — Scale-model experiment of the tsunami that ran up the Monai valley on Okushiri Island (Matsuyama and Tanaka 2001) computed to compare the water levels and the run-up with the measurements

English mirror of [examples/monai_valley/README.md](../README.md).

The tsunami of the 1993 Hokkaido Nansei-oki earthquake ran up to 31.7 m in a narrow valley near Monai on Okushiri Island,
Japan. Matsuyama and Tanaka (2001) of the Central Research Institute of Electric Power Industry built a 1/400 scale model
of the valley and the sea floor in front of it and reproduced the tsunami in a wave flume 205 m long. The experiment is one
of the benchmark problems with which the U.S. National Tsunami Hazard Mitigation Program (NTHMP) checks inundation models,
and many models have been compared with the same data.

This example gives the offshore water level of the experiment with prescribed water level cells, computes the wave passing a
small island and running up to the end of the valley, and compares the result with the levels at three wave gauges and with
the run-up in six trials. The roughness is a value from the literature for painted plywood (Manning n = 0.012), and no value
has been fitted to the measurements.

**Summary of results**:

- **The highest run-up, at the end of the valley, depends strongly on the grid.** The measurement is 8.0 to 10.0 cm in six trials,
  9.0 cm on average. The computation gives 7.2 cm with a 2.8 cm grid, 8.2 cm with a 1.4 cm grid (the spacing of the distributed
  terrain), and 8.9 and 9.3 cm with 0.7 and 0.35 cm around the valley. With 1.4 cm or finer it is inside the range of the six trials,
  but it is still rising at 0.35 cm. Without the error of the grid it would be 10 to 20 % above the mean (an estimate).
- **The highest levels at the gauges are 0.95 to 1.03 times the measured ones.** The main wave arrives within 0.2 s of the
  measurement; the first rise after the drawdown is 0.2 to 0.3 s late.
- **The run-up on the two lines beside the valley is too low.** It is 16 % (y = 2.2062 m) and 8 % (y = 2.32 m) below the mean with
  the 1.4 cm grid and still 7 % and 10 % below with 0.35 cm. With the offshore boundary farther away (1.4 cm grid) it is 7 % and
  3 % below.
- **The train of short waves behind the main wave (crests 0.3 to 0.9 s apart) hardly appears in the computation.** Dispersion
  makes these waves, so a shallow water computation does not have them. The non-hydrostatic correction brings out a part of
  the train, but the treatment of breaking removes it again.
- **The offshore boundary does not let the waves reflected by the shore pass.** It holds the level at the experimental value.
  With the boundary 4.2 m farther away the highest run-up rises from 8.2 to 8.8 cm, about as much as when the grid is refined
  from 1.4 to 0.7 cm.

**Contents**

- [Experiment](#experiment)
- [Model setup](#model-setup)
- [How to run](#how-to-run)
- [Results](#results)
- [Where the differences come from](#where-the-differences-come-from)
- [Limitations](#limitations)
- [Data source and terms of use](#data-source-and-terms-of-use)
- [Related documents](#related-documents)

## Experiment

![Model terrain, positions of the gauges and lines, and the level at the offshore end](figs/setup.webp)

- **Model**: the scale is 1/400 both horizontally and vertically. The distributed terrain is a set of points 1.4 cm apart
  covering 5.488 m in x (from offshore to the shore) and 3.402 m in y (across the tank); 1.4 cm is 5.6 m in reality. Both
  sides and the back are impermeable walls. The water at the offshore end is 13.5 cm deep (54 m in reality).
- **Wave**: the level at the offshore end falls by 0.3 cm, rises to 1.6 cm and then falls to −1.2 cm, a wave led by a
  drawdown. The distributed record is 22.5 s long.
- **Water levels**: gauges 5, 7 and 9 stand in front of the shore (x = 4.521 m; y = 1.196, 1.696 and 2.196 m). The interval is
  0.05 s.
- **Run-up**: the highest elevation reached at the end of the valley (x = 5.1575 m, y = 1.88 m) and on two lines (y = 2.2062 m
  and 2.32 m). Table 7-3 of the NTHMP report (2012) lists the values of six repetitions of the same wave.
- **Scatter of the measurement**: the highest run-up in the six trials is 8.0 to 10.0 cm, −11 to +12 % of the mean. The
  differences of the computation are read against this range. The criterion for this problem is an error of the highest
  run-up within 10 % (Synolakis et al. 2007).

The gauge records are used as distributed. In the 10 s before the wave arrives they are not constant but vary by up to 0.5 cm.
The NTHMP report attributes this to motion left in the tank, which a computation cannot reproduce.

## Model setup

| Item | Value |
|---|---|
| Grid | 1.4 cm, 393 × 244 cells (the distributed points are the elevations of the cell centers) |
| Time step | 0.004 s (Courant number 0.33 for a long wave in 13.5 cm of water) |
| Computed time | 22.5 s (to the end of the offshore record) |
| Initial state | still water (level 0) |
| Offshore boundary | the western column is prescribed water level cells with the level of the experiment (`&list_bound_stage`) |
| Other three sides | walls (as in the experiment) |
| Roughness | n = 0.012 |

Three settings differ from the defaults.

- **`dd = dv = 0.0002` m** (default 1 mm): the depth below which water does not move and the lower limit of the depth used
  for the friction. The default 1 mm is 40 cm in reality, so it was reduced to the scale of the model. With the default the
  highest run-up is 8.25 cm (8.18 cm in base), almost the same.
- **`f_gravity_correction = 0`** (default 2): the correction for steep slopes is not used, because it slows waves in deep water
  over steep terrain, which is the situation of a tsunami
  ([gravity correction on steep slopes](../../../docs/en/users_guide/steep_slope.md)). With the default the highest run-up is
  8.35 cm.
- **`fn_enc = '-'`**: makes the program read `&list_enc`. Without it the values in that group are not used.

The other options of `&list_enc` are written in `param.txt` with their default values.

The cases are the following. `make_init.py` replaces lines of `param.txt` (base) and writes `param_<case>.txt`.

| Case | Change from base |
|---|---|
| base | (basic case, shallow water) |
| nhbr | one-layer non-hydrostatic correction and the breaking treatment (`f_nonhydrostatic = 1`, `f_nh_slope = 1`, `nh_hmin = 0.01`, `f_nh_breaking = 1`, `nh_break_visc = 1.44`, `f_hcap_upwind = 2`) |
| dx28 | 2.8 cm grid, time step 0.008 s (terrain averaged over 2 × 2 points) |
| nh28 | dx28 with the non-hydrostatic correction only (the settings of nhbr without the breaking treatment and `f_hcap_upwind = 2`) |
| dx7, dx35 | 0.7 cm and 0.35 cm in a nested child grid around the valley only (1.2 m × 1.6 m, two-way) |
| n000, n010, n014, n030 | roughness 0, 0.010, 0.014, 0.030 |
| long | offshore end extended by 4.2 m with a constant depth |
| cap2 | edge depth taken from the upstream side (`f_hcap_upwind = 2`, as in nhbr) |
| dthalf, grav2, dd1 | half the time step, steep-slope correction on, `dd = dv = 1` mm |

The terrain of the child grids is a bilinear interpolation of the points 1.4 cm apart. It does not make the shape of the
valley any finer.

**How the run-up is read**: the highest sum of the elevation and the maximum depth (the height of the water surface) among the
land cells whose depth reached 0.5 mm during the computation. The tables of results give the elevation alone in parentheses.

## How to run

```bash
cd examples/monai_valley
make              # link the executable, download the data (NOAA, about 5 MB), make the inputs and settings
make run          # base and nhbr
make sens         # the other cases
make figs         # figures (Japanese and English) and the table of comparison (English)
```

The data are not part of the example. The first `make` downloads them from the NOAA page with `fetch_data.py`, checks them with
SHA-256 and writes them to `data_noaa/` (a network connection is needed).

With four single-thread runs side by side (`OMP_NUM_THREADS=1 make -j4 run sens`) on a computer with 4 cores, base takes 19
minutes and nhbr about 27 minutes. dx35 takes about 1 hour with 2 threads. The results are written to `result_<case>/` and the
screen output to `Screen_<case>.log`. `python3 compare.py` prints only the table of comparison.

## Results

### Motion of the wave

![Water level around the valley (14.5 to 17.5 s) and the largest wetted area](figs/maps.webp)

At 14.5 s the drawdown has dried the sea floor in front of the shore. The waves that passed both sides of the island climb the
shore on both sides of the valley (around y = 1.8 m and 2.1 m) at 16.0 s and run up to the end of the valley at 16.5 s. The
highest point is at x = 5.14 m, y = 1.89 m, within 2 cells of the position in the report (5.1575 m, 1.88 m).

### Water levels at the gauges

![Time series of the levels at gauges 5, 7 and 9 (measured, shallow water, non-hydrostatic with breaking)](figs/gauges.svg)

| | Gauge 5 | Gauge 7 | Gauge 9 |
|---|---|---|---|
| Highest level, measured (cm) | 3.69 | 3.90 | 4.54 |
| Highest level, base (cm) | 3.50 | 3.99 | 4.37 |
| Highest level, nhbr (cm) | 3.66 | 3.86 | 4.19 |
| Time of the highest level, measured / base (s) | 18.35 / 18.52 | 17.00 / 16.94 | 16.85 / 16.84 |
| Time when 0.2 cm is exceeded after the drawdown, measured / base (s) | 14.38 / 14.68 | 14.63 / 14.91 | 14.77 / 14.95 |
| RMS difference over 0 to 22.5 s, base (cm) | 0.39 | 0.32 | 0.34 |

- **What agrees**: the arrival and the height of the main wave.
- **What does not**: the first rise is 0.2 to 0.3 s late. The drawdown is too shallow at gauge 7 (measured −0.7 cm, computed
  −0.3 cm) and too deep at gauge 9 (−0.3 cm and −0.6 cm). After the highest level the computed level at gauge 9 stays 0.5 cm too
  high on average (17.5 to 20 s). The two crests at gauge 5 at 17.5 and 18.4 s are in the computation as well, but of the four crests
  that follow until 20.4 s only one appears. The crest at gauge 7 at 19.1 s is computed 0.2 s later and 0.6 cm lower.

### Run-up

![Measured (six trials) and computed run-up, and the highest run-up of other models](figs/runup.svg)

Values are in cm. Those in parentheses are the elevation alone, without the depth.

| | Highest (end of the valley) | y = 2.2062 m | y = 2.32 m |
|---|---|---|---|
| Measured mean (range of six trials) | 8.96 (8.00–10.00) | 6.04 (5.25–6.75) | 5.58 (5.25–5.75) |
| base (1.4 cm) | 8.18 (7.85) | 5.09 (5.01) | 5.13 (4.87) |
| dx7 (0.7 cm) | 8.90 (8.59) | 5.12 (4.75) | 5.06 (5.00) |
| dx35 (0.35 cm) | 9.34 (9.24) | 5.61 (5.55) | 5.05 (4.88) |
| nhbr | 7.58 (6.99) | 5.18 (5.01) | 5.14 (4.87) |

- Compared with the mean, the highest run-up is 9 % lower in base, 1 % lower in dx7 and 4 % higher in dx35, all inside the range of
  the six trials and the criterion of 10 %. That of nhbr is 15 % lower, outside the criterion.
- On the two lines the run-up is below the lower end of the six trials, except on y = 2.2062 m in dx35 (7 % below the mean). The line
  y = 2.2062 m lies where the run-up changes a lot over a sideways shift of only 1.4 cm: in dx35 it is 5.2 to 5.9 cm within 1.4 cm on
  either side.
- Panel (b) of the figure shows the highest run-up of other models given in the NTHMP report: FUNWAVE-TVD 7.4 cm, SELFE 9 cm,
  GeoClaw 8 to 10 cm (the report says it depends on the depth used to judge) and MOST 10.4 cm, a spread of 3 cm among the models.
  The grid, the roughness and the treatment of the offshore boundary differ from model to model, so this is not a ranking.

## Where the differences come from

![Highest run-up and the ratio of the highest gauge levels when a setting is changed](figs/sens.svg)

| Change | Highest run-up (cm) | Highest level at gauges 5, 7 and 9 (ratio to the measurement) |
|---|---|---|
| base | 8.18 | 0.95, 1.03, 0.96 |
| 2.8 cm grid (dx28) | 7.23 | 0.96, 1.06, 0.94 |
| 0.7 cm around the valley (dx7) | 8.90 | 0.94, 0.98, 0.94 |
| 0.35 cm around the valley (dx35) | 9.34 | 0.95, 0.99, 0.94 |
| roughness 0 (n000) | 9.28 | 1.02, 1.24, 1.02 |
| roughness 0.010 (n010) | 8.41 | 1.00, 1.08, 0.99 |
| roughness 0.014 (n014) | 8.02 | 0.94, 0.99, 0.94 |
| roughness 0.030 (n030) | 5.68 | 0.82, 0.81, 0.73 |
| 4.2 m longer offshore (long) | 8.79 | 1.01, 1.11, 0.99 |
| non-hydrostatic + breaking (nhbr) | 7.58 | 0.99, 0.99, 0.92 |
| non-hydrostatic only, on the 2.8 cm grid (nh28) | 7.63 | 1.07, 1.19, 1.01 |
| upstream edge depth (cap2) | 7.76 | 0.94, 0.99, 0.95 |
| half the time step (dthalf) | 8.14 | 0.95, 1.01, 0.97 |
| steep-slope correction on (grav2) | 8.35 | 0.95, 1.02, 0.97 |
| `dd = dv = 1` mm (dd1) | 8.25 | 0.95, 1.03, 0.96 |

- **The grid decides the run-up at the end of the valley.** The floor of the valley is only 2 cells wide (1.4 cm grid) in its last
  10 cm, and at its very end neighbouring cells along the valley differ by 1 to 2 cm in elevation. The height reached is cut into
  steps of one cell, so on a coarse grid the front stops short of a step. Each time the spacing is halved the run-up rises by 1.0,
  0.7 and 0.4 cm; the steps become smaller, but it has not settled at 0.35 cm. A trial with 0.175 cm in the valley only (not part
  of this example) gives 9.7 cm. If the steps keep shrinking at the present rate (each 0.6 to 0.75 times the one before), the run-up
  ends up at 10.2 to 10.7 cm (an estimate of this example). Without the error of the grid, the computation with these settings would
  therefore be 10 to 20 % above the measured mean and above the upper end of the six trials (10.0 cm). The value with 0.7 cm agrees
  with the mean only because the rising values happen to pass it there; it does not mean that 0.7 cm is the right grid. The highest
  levels at the gauges change by no more than 0.1 times the measured ones with the grid.
- **Within the range of the literature (0.010 to 0.014) the roughness matters by only ±0.2 cm.** Using a value common for real
  coasts, 0.025 to 0.030, directly in the model lowers the run-up a lot (5.7 cm with 0.030). By the similarity law the roughness of
  the model is $`400^{-1/6} = 0.37`$ times that of the prototype, so 0.012 corresponds to 0.033 in reality.
- **The offshore boundary does not let the returning waves pass.** Prescribed water level cells hold the level at the experimental
  value, so a wave reflected by the shore is reflected there again. In long, the level at the position of the original offshore end
  contains a reflected wave of 0.1 to 0.3 cm at 12 to 15 s (the difference from a trial computation of the extended part alone with a
  constant depth). In long the highest run-up rises by 0.6 cm and the run-up on the two lines by 0.5 and 0.3 cm. However, the
  front of the wave steepens while it travels through the extended part, and the main wave arrives about 0.3 s earlier. The case
  does not remove the reflection alone, so it does not replace base.
- **The late first rise after the drawdown (0.2 to 0.3 s)** hardly changes with the grid, the time step or the numerical options.
  With the longer offshore part it shrinks to 0 to 0.2 s, but only because the front of the wave steepens there, so this does not
  isolate the cause.
- **The later level at gauge 9** stays 0.4 to 0.5 cm too high on average (17.5 to 20 s) in every case. The motion left in the tank
  (up to 0.5 cm) is as large as the RMS difference (0.3 to 0.4 cm), but the distributed data do not show whether it is the cause.
- **The train of short waves** is made by dispersion. The steep front of the wave splits into shorter waves that line up behind
  it; the shallow water equations, which take the pressure as hydrostatic, cannot represent this. In nh28, with the
  non-hydrostatic correction only, a part of the train appears (figure below). At gauges 7 and 9 a second crest forms right behind
  the main one (17.3 and 17.4 s), in agreement with the measured 17.3 s, and the crests at gauge 5 increase from three to five.
  However, nothing is lost by breaking, so the first crest is too high (4.64 cm at gauge 7, 3.90 cm measured), and only one of the
  five crests that follow from 19.1 s at gauge 7 appears. In nhbr the steep front is judged to be breaking and solved
  hydrostatically, so the train does not grow. Another one-layer non-hydrostatic model, NEOWAVE, is reported to reproduce these
  small waves generated by the reflection from the coast (chapter 7 of NTHMP 2012).
- **On the 1.4 cm grid the non-hydrostatic computation without the breaking treatment does not reach the end.** At 16.2 to 16.5 s
  the water surface diverges in a corner of the tank (x = 5.49 m, y = 0 to 0.24 m, 0.8 cm deep at rest), and the check of the
  Courant number stops the run. It happens when the front of the wave reaches the cells next to the wall, where the drawdown has
  left only about 0.1 cm of water. Neither changing the edge depth (`f_hcap_upwind` = 1 or 2) nor halving the time step (the run
  then stops at 17.0 s) prevents it. The iteration for the pressure converges at every step until the run stops, and the run
  diverges at the same place with either iterative method (`nh_solver` = 2 and 3), so the iteration is not the cause. No other
  cause has been isolated. The check of the train was therefore made on the 2.8 cm grid.
- **The time step, the steep-slope correction and `dd`** matter by 0.2 cm or less.

![Train of waves behind the main wave (measured, shallow water and non-hydrostatic, 2.8 cm grid)](figs/train.svg)

## Limitations

- **This is a comparison with a model, not with the real tsunami.** The highest run-up in the field was 31.7 m (7.9 cm in the model),
  lower than the mean of the experiment, 9.0 cm (36 m in reality). The real valley has vegetation, sediment and small irregularities
  of the terrain. The example [okushiri_tsunami](../../okushiri_tsunami/en/README.md) computes the real tsunami from its source and
  compares it with the run-up measured in the field.
- **The offshore wave is given only by the water level of the experiment.** The velocity is not given, so the computation decides
  it at the offshore end. Nothing after the end of the record (22.5 s) is compared.
- **There is only one wave.** The same accuracy cannot be expected for other wave heights and periods or other valley shapes.
- **The run-up in a narrow valley comes out too low unless several cells span the valley.** In an inundation computation with
  valleys one cell wide, do not use the value at the end of the valley as it is; check its dependence on the grid, for example with
  a nested child grid.
- **The non-hydrostatic correction does not bring this problem closer to the measurement.** With the breaking treatment (nhbr) the
  train of short waves does not appear, and the highest run-up falls. About two thirds of the fall come from `f_hcap_upwind = 2`,
  which the breaking treatment needs (cap2). Without the breaking treatment a part of the train appears, but the first crest is
  too high and the computation stops on a finer grid.

## Data source and terms of use

- Source: three files (terrain, offshore level, wave gauges) of the benchmark page of the NOAA Center for Tsunami Research, Pacific
  Marine Environmental Laboratory, <https://nctr.pmel.noaa.gov/benchmark/Laboratory/Laboratory_MonaiValley/>. Retrieved in December
  2026.
- Terms of use: neither the page nor the disclaimer page of NOAA says whether these data may be redistributed. Therefore the data are
  not included in this example, only the script `fetch_data.py` that downloads them. The license of ENCflow does not cover them.
- The run-up in the six trials is taken from Table 7-3 of the NTHMP report (2012) and written in `compare.py` with its source.
- The measured lines in the figures are drawn from the distributed data.

**References**

- Matsuyama, M. and Tanaka, H. (2001): An experimental study of the highest run-up height in the 1993 Hokkaido Nansei-oki
  earthquake tsunami. *Proc. International Tsunami Symposium 2001*, Seattle, 879–889 (the original was not available; cited through
  the NTHMP report)
- National Tsunami Hazard Mitigation Program (2012): *Proceedings and Results of the 2011 NTHMP Model Benchmarking Workshop*.
  NOAA Special Report (description of the experiment, table of the run-up, values of other models, run-up in the field)
- Synolakis, C. E., Bernard, E. N., Titov, V. V., Kânoğlu, U. and González, F. I. (2007): Standards, criteria, and
  procedures for NOAA evaluation of tsunami numerical models. NOAA Tech. Memo. OAR PMEL-135 (benchmark problems and criteria)
- Chaudhry, M. H. (1993): *Open-Channel Flow*. Prentice-Hall (roughness of painted plywood; cited through the NTHMP report)

## Related documents

- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (prescribed water level cells and the reflection of waves from inside)
- [Nesting](../../../docs/en/users_guide/nest.md) (a nested grid that refines only the area around the valley)
- [Non-hydrostatic correction](../../../docs/en/users_guide/nonhydrostatic.md) (treatment of breaking and `f_hcap_upwind`)
- [Gravity correction on steep slopes](../../../docs/en/users_guide/steep_slope.md) (why it is switched off for tsunamis on steep coasts)
- [Test case test/nhbreak](../../../test/nhbreak/en/README.md) (run-up of breaking solitary waves)
- [Example okushiri_tsunami](../../okushiri_tsunami/en/README.md) (the same tsunami computed from its source and compared with the run-up in the field and the tide gauge records)
- [Example tsunami_harbor](../../tsunami_harbor/en/README.md) and [example tsunami_mangrove](../../tsunami_mangrove/en/README.md) (comparisons with flume experiments of tsunamis)
- [Example tsunami_fault](../../tsunami_fault/en/README.md) (tsunami generated by a fault)
- [List of examples](../../README.en.md)
