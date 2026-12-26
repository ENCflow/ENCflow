# canal_tracer — Arrival time, peak concentration and passage time of a released substance, computed for a tracer experiment in the Coachella Canal (1960) and compared with the measurements

English mirror of [examples/canal_tracer/README.md](../README.md)

When oil or a chemical runs into a river, a water works downstream wants to know when it reaches the intake, at what
concentration and for how long. This example tests, with an experiment in a real canal, how well a two-dimensional
computation can answer these three questions.

In 1960 the U.S. Geological Survey (USGS) released a tracer for one minute on a line across the Coachella Canal in
California and measured the concentration over time 0.3 to 5.5 km downstream (Godfrey and Frederick 1970). The canal is
straight, about 24 m wide and about 1.6 m deep. The report tabulates the depths and velocities in six sections, the fall of
the water surface and the concentrations.

This example computes the experiment with the shallow-water flow and the transport of the
[water quality](../../../docs/en/users_guide/wq.md) module on cells of 4 m × 2 m. Only the roughness was fitted, to the
discharge. No coefficient was fitted to the concentrations.

The main results are as follows. The first four are from the computations without the spreading caused by the velocity
difference over the depth (the dispersion).

- **The arrival and the peak come 2-10 % later than measured.** Only at 0.30 km in test 9 is the delay about 20 %.
- **Down to 1.8 km the peak concentration is 0.79-1.19 times the measured one.** Farther downstream it is more and more too
  high: 1.2-1.4 times at 2.7 km, 1.6 times at 4.0 km and about twice at 5.5 km.
- **The passage time becomes too short downstream.** It is 0.78-1.21 times the measured one down to 0.9 km and less than half
  at 5.5 km.
- **The peak comes close partly because two deviations cancel.** Numerical diffusion of the grid supplies about half of the
  missing dispersion, and mixing across the canal that is too fast hides the rest. On cells of 1 m across, both kinds of
  numerical diffusion are smaller, and the peaks at 0.9-2.7 km rise to 1.3-1.4 times the measured ones.
- **With the dispersion, the peak depends less on the cell size.** This computation gives values from the literature to the
  [river dispersion](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t) (`wq_disp_l`, `wq_disp_t`). On
  three grids, the peaks at 0.9-2.7 km scatter over 0.94-1.75 times the measured ones without it and lie at 0.71-0.97 times
  with it. The arrival times agree within 5 %.
- **When the discharge that carries the substance is rearranged as well (`f_scalar_flux = 1`), the peak comes closer to the
  measurement.** The numerical diffusion across the canal disappears. On the same cells of 4 m × 2 m, the peaks at 0.9-2.7 km
  are 0.98-1.11 times the measured ones and the passage times 0.93-1.00 times. At 5.5 km the peak falls from 1.47 to 1.27
  times.
- **A substance that enters at the left bank stays concentrated there for the first 1-2 km.** At 0.3 km the concentration at
  the left bank is about twice that at the centre after a release on a line across the canal. At 1.8 km the difference is
  about 10 %. The computation mixes too fast across the canal, so in reality the left bank is likely to stay concentrated
  farther downstream.

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Computations with the dispersion](#computations-with-the-dispersion)
- [Guidance for other sites](#guidance-for-other-sites)
- [Limits of the model and of the accuracy](#limits-of-the-model-and-of-the-accuracy)
- [Data sources and terms of use](#data-sources-and-terms-of-use)
- [Related documents](#related-documents)

## Experiment and data

![Long profile of the water surface and the bed, and depth and depth-averaged velocity in the six sections: measured and computed](figs/setup.svg)

- **Canal**: a straight irrigation canal near Holtville, California. The six sections are 22-27 m wide, with a mean depth of
  1.45-1.65 m and a mean velocity of 0.61-0.71 m/s. The water surface falls by 0.61 m over 5.5 km.
- **Tests**: carried out on two consecutive days.

  | Test | Date | Discharge | Released amount | Sections with concentration measurements (from the release line) |
  |---|---|---|---|---|
  | 8 | 11 May 1960 | 900 cfs (25.5 m³/s) | 1.58 Ci | 0.30, 0.91, 1.83, 2.74 and 5.49 km |
  | 9 | 12 May 1960 | 950 cfs (26.9 m³/s) | 1.21 Ci | 0.30, 0.91, 2.74, 3.96, 5.49 and 19.4 km |

- **Release**: the tracer was a solution of radioactive gold-198. It was released at a constant rate for one minute, about
  15 cm below the water surface, on a line from a few feet off one bank to just short of the other.
- **Concentration**: a detector at or near the centre of the canal, 15 cm below the surface, counted the radiation over
  15-180 seconds at a time.
- **Survey of the sections**: the depths, and the velocities at several depths, were measured in the six sections on the day
  before the tests (10 May).

`data_godfrey1970/` holds the values copied from the tables of the report.

| File | Contents |
|---|---|
| `sections.csv` | depths, and velocities at six depths, in the six sections |
| `reach.csv` | discharge, mean velocity, area, width, mean depth and hydraulic radius of each section, and the fall of the water surface |
| `concentration.csv` | time series of the concentration (165 points in the two tests) |
| `analysis.csv` | values the report derived from the concentration curves (time of the peak, amount that passed and so on; for comparison only, not used in the computation) |

The following choices were made about the data.

- **Concentrations are compared per kilogram released.** The amount that passed a section, from the concentration and the
  discharge, is 0.77-1.51 times the released amount. Errors in the calibration and the position of the detector are the
  likely cause. Both the measured and the computed curves are therefore scaled so that the time integral of the
  concentration times the discharge is 1 kg.
- **The section at 19.4 km of test 9 is not used,** because the survey of the sections ends at 5.5 km.
- **The fall at 2.74 km is used as it is.** It is about 3 cm smaller than the neighbouring sections suggest and may be a
  misreading. The bed is the water surface minus the depth, so the bed of this section may be too high by the same amount.
- **The curves at 0.30 km are for reference only.** The peaks of the two tests differ by a factor of 1.6 there, and the
  amounts that passed, 0.88 and 1.51 times the release, disagree.
- **One misprint is corrected.** The time printed as 1109.8 in the table of test 8 in the 1970 report is 11:09.1 in the
  open-file report of 1963.

## How the input is made

`make_init.py` writes the input of each grid to `input_<grid and reach>/` and the settings of each case to
`param_<case>.txt`. `param.txt` holds the annotated settings of test 8.

- **Domain and grid**: the flow runs east. The domain reaches from 120 m upstream of the release line to 200 m downstream
  of the last section, on cells of 4 m along the flow × 2 m across (1452 × 14 cells). The canal is straight, so no bends
  are considered.
- **Shape of the canal**: the depths of the six sections are interpolated linearly along the flow, at equal distances from
  the left bank relative to the width. The bed is the measured water surface minus the depth. A bank cell belongs to the
  canal when at least 40 % of it is covered, and the area of the cross-section is preserved. (With 50 %, the bank cells
  disappear just upstream of the last section, and the velocity near its banks comes out too high.)
- **Upstream and downstream ends**: the canal cells at both ends are
  [prescribed water level cells](../../../docs/en/users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage). Their level is the measured
  fall extended to the ends. No discharge is given; it follows from the roughness.
- **Tracer**: 1 kg is released at a constant rate for 60 seconds, spread over the cells of the release line more than
  1.5 m from the banks (`wq_pt_series`).
- **Measurements**: probes are placed in the two central cells and in all canal cells of each section. The discharge is
  read on lines across the canal.

## Settings of the computation

The transport is the advection of the depth-averaged concentration C and horizontal mixing
([water-quality models](../../../docs/en/users_guide/wq_models.md#7-horizontal-mixing)).

```math
\frac{\partial (hC)}{\partial t} + \nabla\!\cdot(\boldsymbol{q}\,C) = \nabla\!\cdot\left(D\,h\,\nabla C\right)
```

- **Roughness**: Manning's n = 0.0201, fitted to the discharge of test 8. It is close to the 0.0205 that Manning's formula
  gives from the measured areas, hydraulic radii and fall of the water surface. The same value is used for test 9. Only the
  bank cells are changed, as in the next item.
- **Roughness of the bank cells**: a depth-averaged computation uses the depth as the hydraulic radius, so the friction of
  the bank slope is missing. The roughness of the bank cells is therefore multiplied by $`(P/b)^{2/3}`$. $`P`$ is the
  length of the bed and the slope within the cell and $`b`$ the width of the cell (2 m). The factor follows from the
  surveyed sections and is 0.7-1.4 on this grid. It is below 1 in cells that the canal covers only partly. The result with
  a uniform roughness is in "Sensitivity".
- **Edge depth on the bank slopes**: `f_hcap_upwind = 3` and `f_dry_head_cap = 5` are used together. This setting reduces the
  extra resistance near the banks
  ([the cap on the edge depth, §4.2](../../../docs/en/users_guide/dry_head_cap.md#42-5-the-same-edge-depth-in-both-directions-on-a-deeply-submerged-slope)).
  With the default settings and the same roughness, the discharge fell from 26.1 to 22.2 m³/s over one and a half hours (a
  trial run down to 2.7 km). On the other hand, a substance in the bank cells mixes faster into the next cells. In the same
  trial, the mixing across the canal that the computation actually has ("[Where the difference comes
  from](#where-the-difference-comes-from)") was $`0.60\,h\,u_*`$ with the default settings and is $`1.0\,h\,u_*`$ with this
  setting.
- **Mixing coefficient**: D = 0.0153 m²/s (`wq_diff`). This is a coefficient of mixing across the canal of
  $`0.24\,h\,u_*`$, measured in another straight sand-bed canal (Fischer 1967). The product of depth and shear velocity,
  $`h\,u_*`$ = 0.064 m²/s, comes from the measured depth and slope of the water surface.
- **Dispersion**: the three cases whose names end in `_disp` use `wq_disp_l` and `wq_disp_t` in place of `wq_diff`
  ("[Computations with the dispersion](#computations-with-the-dispersion)").
- **Transport scheme**: the default link-by-link MUSCL scheme (`f_scalar_scheme = 3`).
- **Time**: the time step is 0.3 s. The flow settles for 3600 s before the release, and the 9600 s after it are computed.
- **Water level of test 9**: the levels at both ends are 6 cm higher than in test 8, assuming that the normal depth is
  proportional to the discharge to the power 0.6.

The compared quantities are defined as follows.

| Quantity | Definition |
|---|---|
| Arrival | from the start of the release until the concentration first reaches 1/10 of the peak |
| Time and concentration of the peak | maximum of the concentration, per kilogram released |
| Passage time | time during which the concentration exceeds 1/10 of the peak |

## How to run

```bash
cd examples/canal_tracer
make                # link to the executable, input and settings (make_init.py)
make run            # test 8, test 9, the release at the left bank and test 8 with the dispersion
make figs tables    # figures (Japanese and English) and tables (English)
make sens           # the 15 cases of the sensitivity study (optional; "Sensitivity" and "Computations with the dispersion")
```

On a computer with 4 cores (Xeon 2.1 GHz, 4 threads), `make run` takes about 1.2 hours, `make sens` about 3.5 hours
(estimated from short runs) and `make tables` about 2 minutes. The results do not depend on the number of threads.

The results are written to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the
finished cases for the figures and tables. The measured values in `data_godfrey1970/` are part of the example, so the
reports need not be downloaded again.

## Results

The values in the tables are copied from the output of `plot_results.py tables`. Numbers in parentheses are ratios to the
measurement, and times are minutes from the start of the release.

### Flow

The discharge is 25.43 m³/s in test 8 (measured 25.49 m³/s; the roughness was fitted to it) and 26.92 m³/s in test 9
(measured 26.90 m³/s; not fitted). These are means from the release to the end of the run, during which the discharge falls
by about 1 %.

**Table 1. Flow of test 8** (measured / computed)

| Section | Distance (km) | Fall of the water surface (m) | Mean velocity (m/s) | Velocity at the centre (m/s) | Velocity near the banks / mean velocity |
|---|---|---|---|---|---|
| 1 | 0.30 | 0.037 / 0.032 | 0.67 / 0.66 | 0.68 / 0.71 | 0.77 / 0.76 |
| 2 | 0.91 | 0.113 / 0.095 | 0.67 / 0.66 | 0.69 / 0.70 | 0.82 / 0.75 |
| 3 | 1.83 | 0.232 / 0.213 | 0.72 / 0.71 | 0.72 / 0.74 | 0.76 / 0.78 |
| 4 | 2.74 | 0.296 / 0.331 | 0.66 / 0.67 | 0.70 / 0.70 | 0.66 / 0.78 |
| 5 | 3.96 | 0.448 / 0.454 | 0.61 / 0.61 | 0.64 / 0.63 | 0.62 / 0.80 |
| 6 | 5.49 | 0.613 / 0.612 | 0.70 / 0.71 | 0.73 / 0.74 | 0.81 / 0.67 |

- The mean velocity of the sections is 0.98-1.02 times the measured one.
- "Near the banks" is the mean over one tenth of the width at each bank. Averaged over the six sections, the ratio is 0.74
  measured and 0.76 computed. Section by section the two do not agree: the measured banks are slowest in section 5 and
  fast in section 6, and the computed ones the other way round.
- The fall of the water surface differs by about 2 cm in sections 2 and 3, by 3.5 cm in section 4 (2.74 km) and by less than
  1 cm elsewhere. In section 4 the measured value may be a misreading ("Experiment and data").

### Concentration over time

![Concentration over time at the centre of five sections in tests 8 and 9: measured and computed](figs/curves.svg)

In every section the computed curve arrives a little later than the measured one. The height of the peak is close down to
1.8 km. Farther downstream the computed curve is higher and shorter.

**Table 2. Time of arrival and of the peak** (min)

| Test | Distance (km) | Arrival, measured | Arrival, ENCflow | Peak, measured | Peak, ENCflow |
|---|---|---|---|---|---|
| 8 | 0.30 | 6.7 | 6.8 (1.02) | 7.2 | 7.8 (1.09) |
| 8 | 0.91 | 19.5 | 21.2 (1.09) | 21.2 | 22.5 (1.06) |
| 8 | 1.83 | 40.3 | 42.6 (1.06) | 43.4 | 44.8 (1.03) |
| 8 | 2.74 | 59.9 | 63.7 (1.06) | 63.5 | 66.7 (1.05) |
| 8 | 5.49 | 123.3 | 133.1 (1.08) | 130.0 | 137.7 (1.06) |
| 9 | 0.30 | 5.5 | 6.7 (1.21) | 6.5 | 7.7 (1.18) |
| 9 | 0.91 | 18.9 | 20.7 (1.10) | 20.5 | 22.2 (1.08) |
| 9 | 2.74 | 59.6 | 62.5 (1.05) | 63.5 | 65.6 (1.03) |
| 9 | 3.96 | 87.9 | 92.9 (1.06) | 93.0 | 96.8 (1.04) |
| 9 | 5.49 | 122.3 | 130.7 (1.07) | 129.0 | 135.2 (1.05) |

- The delay is 2-10 %. Only at 0.30 km in test 9 is it about 20 %; the measured arrival is unusually early there.
- One likely reason for the delay is that the tracer was both released and measured near the surface (an inference). In this
  canal the water near the surface moves 12 % faster than the depth average. The computation treats the tracer as mixed over
  the depth from the start.

**Table 3. Peak concentration** (per kilogram released, µg/L)

| Test | Distance (km) | Measured | ENCflow | Auxiliary solution, without dispersion | Auxiliary solution, with dispersion |
|---|---|---|---|---|---|
| 8 | 0.30 | 633 | 500 (0.79) | 654 (1.03) | 461 (0.73) |
| 8 | 0.91 | 279 | 263 (0.94) | 534 (1.91) | 270 (0.97) |
| 8 | 1.83 | 157 | 176 (1.12) | 346 (2.20) | 173 (1.10) |
| 8 | 2.74 | 118 | 142 (1.20) | 237 (2.00) | 128 (1.08) |
| 8 | 5.49 | 54 | 100 (1.84) | 77 (1.43) | 57 (1.06) |
| 9 | 0.30 | 402 | 479 (1.19) | 619 (1.54) | 436 (1.09) |
| 9 | 0.91 | 251 | 252 (1.00) | 504 (2.01) | 255 (1.01) |
| 9 | 2.74 | 98 | 137 (1.40) | 222 (2.26) | 120 (1.22) |
| 9 | 3.96 | 70 | 113 (1.61) | 137 (1.95) | 83 (1.17) |
| 9 | 5.49 | 47 | 97 (2.05) | 71 (1.50) | 54 (1.13) |

**Table 4. Passage time** (min)

| Test | Distance (km) | Measured | ENCflow | Auxiliary solution, without dispersion | Auxiliary solution, with dispersion |
|---|---|---|---|---|---|
| 8 | 0.30 | 1.8 | 2.1 (1.21) | 1.3 (0.74) | 2.4 (1.36) |
| 8 | 0.91 | 4.1 | 4.3 (1.05) | 1.9 (0.46) | 4.2 (1.03) |
| 8 | 1.83 | 7.6 | 6.2 (0.82) | 4.3 (0.56) | 7.1 (0.93) |
| 8 | 2.74 | 10.8 | 7.7 (0.71) | 6.6 (0.61) | 9.6 (0.89) |
| 8 | 5.49 | 24.7 | 11.2 (0.45) | 17.3 (0.70) | 20.9 (0.85) |
| 9 | 0.30 | 2.7 | 2.1 (0.78) | 1.3 (0.48) | 2.4 (0.88) |
| 9 | 0.91 | 4.3 | 4.3 (0.98) | 1.9 (0.44) | 4.2 (0.97) |
| 9 | 2.74 | 12.9 | 7.6 (0.58) | 6.6 (0.51) | 9.7 (0.75) |
| 9 | 3.96 | 18.0 | 9.2 (0.51) | 10.4 (0.58) | 14.1 (0.78) |
| 9 | 5.49 | 26.1 | 10.8 (0.42) | 17.4 (0.67) | 21.0 (0.80) |

![Peak concentration and passage time along the canal: measured, computed, auxiliary solutions and the empirical relation for natural rivers](figs/decay.svg)

- Down to 1.8 km the peak is 0.79-1.19 times the measured one. It is 1.2-1.4 times at 2.7 km, 1.61 times at 4.0 km and about
  twice at 5.5 km (1.84 times in test 8 and 2.05 times in test 9).
- Down to 0.9 km the passage time is 0.78-1.21 times the measured one. It becomes too short farther downstream, and is
  0.42-0.45 times the measured time at 5.5 km.
- At 0.30 km the measured peaks of the two tests differ by a factor of 1.6. The computed values lie between them.
- The peak from the empirical relation for natural rivers (Jobson 1996) is 0.27-0.43 times the measured one. The relation
  does not apply to a straight canal.

### Where the difference comes from

The auxiliary solution (`streamtube.py`) solves only the spreading of the tracer in a given velocity distribution. It has no
numerical diffusion of a grid, and the mixing and the dispersion can be chosen freely. The auxiliary solutions in Tables 3
and 4 use the measured velocity distribution and a mixing across the canal of $`0.24\,h\,u_*`$. They are listed with and
without the dispersion caused by the velocity difference over the depth, $`5.93\,h\,u_*`$ = 0.37 m²/s (Elder 1959).

- **Without this dispersion the peak is about twice the measured one at 0.9-4.0 km.** With it, the ratio is 0.73-1.22. The
  peak of a substance released for a short time depends strongly on the velocity difference between the surface and the bed.
- **The computations of tests 8 and 9 do not include this dispersion.** Still, the peak of ENCflow is close to the
  measurement down to 1.8 km.

To find out why, the auxiliary solution was run in the velocity distribution of ENCflow, and the coefficients that come
closest to the peaks and passage times of ENCflow were determined. They are the mixing that the computation actually has,
including the numerical diffusion of the grid: 0.18 m²/s along the flow (the input mixing coefficient is 0.015 m²/s) and
$`1.01\,h\,u_*`$ across it (the input is $`0.24\,h\,u_*`$). Table 5 moves the auxiliary solution step by step from the measured
conditions to those of ENCflow.

**Table 5. Breakdown of the difference** (peak of test 8, ratio to the measurement)

| Velocity distribution | Mixing across / (h u*) | Dispersion along (m²/s) | 0.30 km | 0.91 km | 1.83 km | 2.74 km | 5.49 km |
|---|---|---|---|---|---|---|---|
| measured | 0.24 | 0.37 | 0.73 | 0.97 | 1.10 | 1.08 | 1.06 |
| ENCflow | 0.24 | 0.37 | 0.75 | 0.97 | 1.07 | 1.04 | 1.23 |
| ENCflow | 0.24 | 0.18 | 0.91 | 1.26 | 1.36 | 1.28 | 1.36 |
| ENCflow | 1.01 | 0.18 | 0.81 | 0.93 | 1.15 | 1.22 | 1.96 |
| ENCflow itself | - | - | 0.79 | 0.94 | 1.12 | 1.20 | 1.84 |

- **About half of the dispersion along the flow is supplied by numerical diffusion.** The missing half raises the peak at
  0.9-2.7 km by a factor of 1.2-1.3 (row 2 to row 3).
- **Across the canal, the tracer mixes about 4 times faster than the input.** It mixes with $`0.70\,h\,u_*`$ even without a mixing
  coefficient (`mix0` in Table 7), so most of this is numerical diffusion of the grid. At 0.9-2.7 km the high concentration at
  the centre escapes faster towards the banks, which lowers the peak to 0.74-0.95 times (row 3 to row 4). The values in this
  reach are close to the measurement because the two deviations cancel. Computations on finer cells and with the
  dispersion are in "[Sensitivity](#sensitivity)" and
  "[Computations with the dispersion](#computations-with-the-dispersion)".
- **At 5.5 km three deviations add up.** They are the velocity near the banks, which does not match in the downstream sections
  (1.2 times), the missing dispersion (1.1 times) and the mixing across that is too fast (1.4 times). With mixing that is too
  fast, less tracer lags behind at the banks and the curve spreads too little farther downstream.

### Release at the left bank only

![Release at the left bank: peak concentration across the canal, computed and auxiliary solution](figs/bank.svg)

![Concentration seen from above: release on the line across the canal and release at the left bank only](figs/cloud.webp)

This case represents a spill: the same 1 kg enters only the cell at the left bank, for 60 seconds. It was not part of the
experiment, so the result is compared with the auxiliary solution that includes the dispersion over the depth.

**Table 6. Peak concentration of the release at the left bank** (per kilogram released, µg/L; ENCflow / auxiliary solution)

| Distance (km) | Left bank | Centre | Right bank | Centre, release on the line |
|---|---|---|---|---|
| 0.30 | 955 / 1298 | 350 / 21 | 5 / 0 | 500 / 461 |
| 0.91 | 364 / 376 | 257 / 125 | 86 / 5 | 263 / 270 |
| 1.83 | 195 / 191 | 178 / 129 | 129 / 28 | 176 / 173 |
| 2.74 | 139 / 122 | 139 / 110 | 123 / 41 | 142 / 128 |
| 5.49 | 99 / 53 | 98 / 56 | 94 / 45 | 100 / 57 |

- At 0.30 km the concentration at the left bank is about twice that at the centre after a release on the line. It is about 10 %
  higher at 1.8 km, and from 2.7 km on the two differ by less than 2 %.
- In the auxiliary solution the concentration at the right bank is still one third of that at the left bank at 2.7 km. The
  mixing across is too strong in ENCflow, so the tracer reaches the right bank early, and the ratio is 0.9 there. The effect
  on an intake at the opposite bank is overestimated, and that on an intake at the left bank underestimated.

## Sensitivity

![Peak concentration relative to the measurement for different cell sizes, mixing coefficients and transport schemes, without the momentum advection, and with another roughness of the bank cells](figs/grid.svg)

Each case changes one condition of test 8. All except `flat` cover only the short reach to 2.7 km.

All cases except `flat` keep the roughness of the reference. As it was not fitted again, the discharge changes too, by up to
7 % with the cell size or without the advection term. The differences in the concentration include this effect.

**Table 7. Sensitivity** (peak concentration and passage time as ratios to the measurement)

| Case | Change | Discharge (m³/s) | 0.30 km | 0.91 km | 1.83 km | 2.74 km | 5.49 km | Passage, 2.74 km | Mixing across / (h u*) | Mixing along (m²/s) |
|---|---|---|---|---|---|---|---|---|---|---|
| `t8` | base, to 5.5 km | 25.4 | 0.79 | 0.94 | 1.12 | 1.20 | 1.84 | 0.71 | 1.01 | 0.18 |
| `flat` | uniform roughness, to 5.5 km | 25.5 | 0.87 | 1.28 | 1.57 | 1.69 | 2.48 | 0.51 | 1.07 | 0.13 |
| `short` | base, to 2.7 km | 25.5 | 0.79 | 0.94 | 1.12 | 1.20 | - | 0.71 | 1.00 | 0.17 |
| `mix0` | no mixing coefficient | 25.5 | 0.82 | 1.02 | 1.09 | 1.10 | - | 0.77 | 0.70 | 0.16 |
| `mix06` | mixing coefficient 0.6 h u* | 25.5 | 0.75 | 0.93 | 1.22 | 1.34 | - | 0.65 | 1.50 | 0.19 |
| `upwind` | first-order upwind transport | 25.5 | 0.43 | 0.58 | 0.75 | 0.83 | - | 1.06 | 2.84 | 1.20 |
| `noadv` | no momentum advection | 27.2 | 0.84 | 1.02 | 1.04 | 1.04 | - | 0.82 | 0.99 | 0.10 |
| `dx2` | cells of 2 m along the flow | 26.3 | 0.92 | 1.23 | 1.54 | 1.64 | - | 0.53 | 1.49 | 0.03 |
| `dx8` | cells of 8 m along the flow | 26.5 | 0.65 | 0.84 | 0.98 | 1.01 | - | 0.86 | 0.94 | 0.36 |
| `dy1` | cells of 1 m across | 26.9 | 0.93 | 1.32 | 1.44 | 1.31 | - | 0.76 | 0.56 | 0.02 |
| `dy4` | cells of 4 m across | 26.3 | 0.78 | 1.22 | 1.69 | 1.91 | - | 0.45 | - | - |
| `fine` | cells of 2 m along and 1 m across | 26.6 | 1.01 | 1.60 | 1.75 | 1.51 | - | 0.69 | - | - |

- **Cell width across the canal**: with 1 m, the mixing across falls to $`0.56\,h\,u_*`$ and that along the flow to 0.02 m²/s,
  and the peaks at 0.9-2.7 km rise to 1.3-1.4 times the measured ones. With 4 m the canal is only 6 cells wide. The velocity
  differs less between the banks and the middle (0.85 times the mean near the banks), and the tracer also mixes fast across the
  canal. The velocity differences then spread it less, and the peak at 2.7 km rises to 1.91 times.
- **Cell length along the flow**: with 2, 4 and 8 m, the mixing along the flow is 0.03, 0.17 and 0.36 m²/s; it grows with the
  length of the cells. With 8 m it is about as large as the missing dispersion (0.37 m²/s). The peak at 2.7 km is 1.64, 1.20 and
  1.01 times the measured one. The mixing across the canal, in contrast, is stronger on shorter cells (1.49, 1.00 and
  0.94 $`h\,u_*`$). Part of the flow moves to the next row through the diagonal links, and the likely reason is that on shorter
  cells this happens more often over the same distance
  ([explanation](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-mechanism)).
- **The peak does not change in one direction with the cell size.** At 2.7 km it is 1.91, 1.20 and 1.31 times the measured one
  with cells of 4, 2 and 1 m across. Similar values on two grids do not show that the result is close to the right one.
- **The table leaves out the mixing of `dy4` and `fine`**, because no single pair of coefficients across and along the flow
  reproduces the peaks and passage times of ENCflow within 20 %.
- **Mixing coefficient**: without it, the peaks at 0.9-2.7 km are 1.02-1.10 times the measured ones, not much different from
  the base (0.94-1.20 times). On this grid, numerical diffusion alone mixes with $`0.70\,h\,u_*`$. Raising the coefficient
  to $`0.6\,h\,u_*`$ gives 1.34 times at 2.7 km.
- **Transport scheme**: with first-order upwind, the mixing along the flow rises to 1.2 m²/s and the peaks fall to 0.43-0.83
  times the measured ones. The passage time at 0.30 km is 2.3 times. It is not suitable for the peak of a short release.
- **Momentum advection**: without it the discharge is 7 % larger. The velocity at the centre is 3-11 % higher, and that in the
  bank cells changes little (−5 to +3 %), so the banks and the middle differ more. The peak at 2.7 km falls from 1.20 to 1.04
  times. The peak is sensitive to small differences of the velocity across the canal.
- **Roughness of the bank cells**: with a uniform roughness, the velocity near the banks rises to 0.81 times the mean
  (measured 0.74), and less tracer lags behind at the banks. The peak at 5.5 km changes from 1.84 to 2.48 times the measured
  one.

## Computations with the dispersion

![Concentration over time and peak concentration on three grids, without and with the dispersion](figs/disp.svg)

These computations add the spreading by the velocity difference over the depth, which a depth-averaged computation loses, with
the settings of the [river dispersion](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t). Two lines
replace the line of the mixing coefficient `wq_diff`. Both values are from the literature. Neither was fitted to the
concentrations.

```
  wq_disp_l = 5.93          ! dispersion along the flow (multiple of h u*; from the velocity difference over the depth, Elder 1959)
  wq_disp_t = 0.24          ! mixing across the flow (multiple of h u*; Fischer 1967)
```

Only these two lines differ between the runs on the three grids of `t8`, `dy1` and `fine` and those with the dispersion
(`t8_disp`, `dy1_disp`, `fine_disp`). The two cases whose names end in `_flux` are `t8` and `t8_disp` with the discharge that
carries the substance rearranged (`f_scalar_flux = 1` in `&list_enc`;
[explanation](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)). This setting leaves the water computation as it
is and carries the substance without the discharges that only go back and forth between neighbouring rows.

**Table 8. Without and with the dispersion** (test 8; peak concentration and passage time as ratios to the measurement)

| Case | Cells (along × across) | Dispersion | 0.30 km | 0.91 km | 1.83 km | 2.74 km | 5.49 km | Passage, 0.91 km | Passage, 1.83 km | Passage, 2.74 km | Mixing across ÷ (h u*) | Mixing along (m²/s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `t8` | 4 m × 2 m | no | 0.79 | 0.94 | 1.12 | 1.20 | 1.84 | 1.05 | 0.82 | 0.71 | 1.01 | 0.18 |
| `t8_disp` | 4 m × 2 m | yes | 0.61 | 0.71 | 0.89 | 0.97 | 1.47 | 1.38 | 1.05 | 0.91 | 0.92 | 0.53 |
| `dy1` | 4 m × 1 m | no | 0.93 | 1.32 | 1.44 | 1.31 | - | 0.81 | 0.79 | 0.76 | 0.56 | 0.02 |
| `dy1_disp` | 4 m × 1 m | yes | 0.72 | 0.87 | 0.95 | 0.93 | - | 1.19 | 1.07 | 0.98 | 0.32 | 0.41 |
| `fine` | 2 m × 1 m | no | 1.01 | 1.60 | 1.75 | 1.51 | - | 0.72 | 0.70 | 0.69 | - | - |
| `fine_disp` | 2 m × 1 m | yes | 0.75 | 0.90 | 0.97 | 0.95 | - | 1.17 | 1.04 | 0.95 | 0.35 | 0.38 |
| `t8_flux` | 4 m × 2 m (rearranged) | no | 0.96 | 1.59 | 1.89 | 1.81 | 1.64 | 0.57 | 0.62 | 0.64 | - | - |
| `t8_disp_flux` | 4 m × 2 m (rearranged) | yes | 0.73 | 0.98 | 1.11 | 1.07 | 1.27 | 1.00 | 0.95 | 0.93 | 0.19 | 0.39 |

- **With the dispersion, the peak depends less on the cell size.** On the three grids whose discharge is not rearranged, the
  peaks at 0.9-2.7 km scatter over 0.94-1.75 times the measured ones without the dispersion and lie at 0.71-0.97 times with it.
  The spread of the three grids is 19 % of the measured peak at 0.9 km and 4 % at 2.7 km.
- **The rise of the concentration comes closer to the measured shape.** Without the dispersion the front of the substance
  arrives abruptly (top row of the figure). On the same three grids, the passage times at 0.9-2.7 km are 0.69-1.05
  times the measured ones without it and 0.91-1.38 times with it.
- **These peaks come out 3-29 % low mainly because the numerical diffusion of the grid is added to the given mixing.** Compared
  with the given values ($`0.24\,h\,u_*`$ across and 0.37 m²/s along the flow), the mixing that the computation actually has is
  3.8 times across and 1.4 times along the flow on cells of 4 m × 2 m, 1.3 and 1.1 times on cells of 4 m × 1 m, and 1.5 and 1.0
  times on cells of 2 m × 1 m. The auxiliary solution in the velocity distribution of `fine`, mixed only with the two
  coefficients from the literature, gives peaks of 0.98-1.07 times.
- **When the discharge that carries the substance is rearranged as well (`t8_disp_flux`), the coarse grid comes close to the
  measurement.** The peaks at 0.9-2.7 km are 0.98-1.11 times the measured ones and the passage times 0.93-1.00 times. The canal
  follows an axis of the grid, so the numerical diffusion across it disappears. The mixing that the computation actually has is
  0.8 times the given value across the canal and 1.1 times along the flow.
- **Rearranging without the dispersion (`t8_flux`) moves the result away from the measurement.** The peaks at 0.9-2.7 km are
  1.59-1.89 times and the passage times 0.57-0.64 times. The peaks of `t8`, without the rearrangement, are close to the measurement
  because the numerical diffusion of the grid stands in for the missing dispersion. Turn on the dispersion, too, whenever you
  rearrange.
- **At 0.30 km the peak becomes too low with the dispersion**, 0.61-0.75 times. Shortly after the release the substance is
  probably not yet mixed over the depth, so the spreading by the velocity difference has not yet taken the form of a dispersion
  (an assumption).
- **At 5.5 km the peak is 1.47 times the measured one even with the dispersion.** The velocity near the banks does not match in
  the downstream sections (row 2 of Table 5; 1.2 times on its own), and the mixing across that is too fast adds to it.
  Rearranging the carrying discharge removes the excess mixing, and the peak becomes 1.27 times.

The measured peaks of the two tests themselves differ by a factor of 1.1-1.2 (Table 3, without 0.30 km). Test 9 and the release at
the left bank are computed without the dispersion.

## Guidance for other sites

- **Arrival time**: first fit the roughness to the discharge and the depth (or the fall of the water surface). The arrival
  time follows from the velocity. Its error in this example was 3-10 % (without 0.30 km).
- **Peak concentration**: when the release is shorter than about 10 minutes, turn on the dispersion and either make the cells
  across the flow finer than the depth or rearrange the discharge that carries the substance (`f_scalar_flux = 1`;
  "Computations with the dispersion"). Without the dispersion the result depends on the cell size. In this example, the cell
  size alone changed the peaks at 0.9-2.7 km between 0.84 and 1.91 times the measured ones.
- **Long releases**: when the release lasts 10 minutes or more, this dispersion changes the peak by less than 10 %
  ([table in the explanation](../../../docs/en/users_guide/wq_models.md#71-how-a-substance-spreads-in-rivers-and-lakes)).
- **Position of the intake**: a substance that enters at one bank stays concentrated at that bank for several kilometres (in the
  auxiliary solution, the left bank still has 3 times the concentration of the right bank at 2.7 km). Read the result in the
  bank cell on the side of the intake. On cells that are coarse across the flow, the computation mixes too early.
- **Fit the roughness again when the grid changes.** In a channel with sloping banks, the discharge depends on the cell
  size even with the same roughness ("Sensitivity").
- **Unknown amount**: the concentration is proportional to the amount released. Compute 1 kg and multiply later.

## Limits of the model and of the accuracy

- **Without the dispersion, the peak concentration and the passage time depend on the cell size**, because the numerical
  diffusion of the grid supplies part of the missing dispersion. This is also one reason why the peaks of tests 8 and 9 are
  close to the measurement.
- **With the dispersion, the numerical diffusion of the grid is still added.** In this canal, 1.6 m deep, the mixing across is
  3.8 times the given value on cells of 2 m across and 1.3-1.5 times on cells of 1 m, and the peaks come out low. Rearranging
  the discharge that carries the substance removes the part across the canal, because the flow follows an axis of the grid. In a
  river that flows obliquely, a part remains
  ([limits in the explanation](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)).
- **Only a straight canal was tested.** In natural rivers, bends, pools and stagnant zones hold the substance back and
  lengthen the passage time. The peak from the empirical relation for natural rivers (Jobson 1996) is only 0.27-0.43 times
  the value measured in this canal. The accuracy found here does not carry over to natural rivers.
- **The velocity near the banks does not match section by section.** The mean over the sections agrees, but local
  differences in the shape of the banks are not represented.
- **The absolute concentration was not tested.** The recovered amount varies between 0.77 and 1.51 times the release, so the
  curves are compared per kilogram. Losses by adsorption or settling were not tested either.
- **The reach before the tracer is mixed over the depth is not represented.** The experiment released and measured near the
  surface. Over about 100 water depths (some 160 m in this canal) the concentration differs from the depth average.
- **The flow has extra resistance in a channel with sloping banks.** It is an error of the computation on the diagonal links
  between the bank and the middle: the edge depth differs between the two directions, and the momentum of the water that
  reaches the bank is lost ([explanation, §4.4.5](../../../docs/en/users_guide/advection.md#445-limits-of-the-default-rules)).
  This example reduces the first part with the setting that gives the edge depth the same value in both directions ("Settings
  of the computation"). The rest is contained in the fitted roughness. Its size depends on the cell size, so the discharge
  depends on the cell size even with the same roughness (Table 7).

## Data sources and terms of use

The CSV files in `data_godfrey1970/` hold values copied from the tables of the following two reports. Both are
publications of the U.S. Geological Survey (USGS) and are
[not subject to copyright](https://www.usgs.gov/faqs/are-usgs-reportspublications-copyrighted). Give the source when you use
them.

- Godfrey, R. G. and Frederick, B. J. (1970): *Stream dispersion at selected sites*. U.S. Geological Survey Professional
  Paper 433-K. <https://pubs.usgs.gov/pp/0433k/report.pdf> (depths and velocities in the sections; table 12)
- Godfrey, R. G. and Frederick, B. J. (1963): *Dispersion in natural streams*. U.S. Geological Survey open-file report.
  <https://pubs.usgs.gov/unnumbered/1686/report.pdf> (concentrations, flow data and the values of the report's own
  analysis; tests 3-60 and 4-60 of this report are tests 8 and 9 of the 1970 report)

The values are kept in the original units (feet, cubic feet per second, µCi/ft³); `make_init.py` and `plot_results.py`
convert them.

## References

- Elder, J. W. (1959): The dispersion of marked fluid in turbulent shear flow. *Journal of Fluid Mechanics*, 5, 544–560.
  (theoretical dispersion by the velocity differences over the depth; as cited in Fischer 1968)
- Fischer, H. B. (1967): Transverse mixing in a sand-bed channel. *U.S. Geological Survey Professional Paper*, 575-D,
  D267–D272. <https://pubs.usgs.gov/pp/0575d/report.pdf> (measured coefficient 0.24 h u* of mixing across a canal)
- Fischer, H. B. (1968): Methods for predicting dispersion coefficients in natural streams, with applications to lower
  reaches of the Green and Duwamish Rivers, Washington. *U.S. Geological Survey Professional Paper*, 582-A.
  <https://pubs.usgs.gov/pp/0582a/report.pdf> (dispersion coefficient 5.93 h u*, and the initial period before complete
  mixing)
- Jobson, H. E. (1996): *Prediction of traveltime and longitudinal dispersion in rivers and streams*. U.S. Geological Survey
  Water-Resources Investigations Report 96-4013. <https://pubs.usgs.gov/publication/wri964013> (empirical relation for the
  peak in natural rivers)
- Yotsukura, N. and Sayre, W. W. (1976): Transverse mixing in natural channels. *Water Resources Research*, 12(4), 695–704.
  (coordinate of cumulative discharge used in the auxiliary solution; the paper itself was not checked)

## Related documents

- [The advection-dispersion equation: advection, diffusion and dispersion](../../../docs/en/users_guide/advection_dispersion.md)
  (primer: the kinds of spreading and the three stages of mixing)
- [Horizontal mixing in the water quality chapter](../../../docs/en/users_guide/wq.md#horizontal-mixing-wq_diff) (use of
  `wq_diff`)
- [River dispersion in the water quality chapter](../../../docs/en/users_guide/wq.md#river-dispersion-wq_disp_l-wq_disp_t)
  (use of `wq_disp_l` and `wq_disp_t`, and guide values)
- [Horizontal mixing in the water-quality models](../../../docs/en/users_guide/wq_models.md#7-horizontal-mixing) (mechanisms of
  mixing and dispersion, sources of the coefficients, limits)
- [Roughness in the terrain chapter](../../../docs/en/users_guide/geoinfo.md#roughness-manning-coefficient) (roughness of
  cells with a bank slope)
- [Prescribed water level cells in the boundary chapter](../../../docs/en/users_guide/boundary.md#prescribed-water-level-cells-list_bound_stage)
  (levels at both ends)
- [Example street_washoff](../../street_washoff/en/README.md) (washoff of street sediment; the other example that compares
  the water quality computation with measurements)
- [List of examples](../../README.en.md)
