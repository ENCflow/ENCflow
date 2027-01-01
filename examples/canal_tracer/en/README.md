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
discharge. The spreading caused by the velocity difference over the depth (the dispersion) and the mixing across the canal
use coefficients from the literature. No coefficient was fitted to the concentrations.

The main results are as follows.

- **From 0.9 km on, the arrival and the peak come only 1-7 % later than measured.** At 0.30 km in test 9 the delay is about
  15 to 17 %.
- **At 0.9-2.7 km the peak concentration and the passage time come close to the measurement.** In test 8 the peaks are 0.98-1.11
  times and the passage times 0.93-1.00 times the measured ones, in test 9 1.03-1.22 and 0.78-0.95 times.
- **Nearer and farther the deviations grow.** At 0.3 km the peak of test 8 is low, 0.73 times the measured one. At 5.5 km
  the peaks are 1.26 and 1.38 times and the passage times 0.70 and 0.65 times, because the velocity near the
  banks does not match the measurement in the downstream sections.
- **Without the spreading by the velocity difference over the depth (the dispersion), the result does not fit.** The peaks at
  0.9-2.7 km become 1.59-1.88 times the measured ones.
- **The grid spacing changes the result by about 10 %.** On six grids, with cells of 2-8 m along the flow and 1-4 m across it, the peaks at
  0.9-2.7 km are 0.89-1.25 times the measured ones (within 13 % of the base grid).
- **If the substance is carried by the water's own discharges (`f_scalar_flux = 0`), the run without the dispersion looks closer to
  the measurement.** Its peaks are 0.94-1.20 times the measured ones, because the numerical diffusion of the grid stands in
  for the missing dispersion. At 5.5 km the peak is 1.80 times.
- **A substance that enters at the left bank keeps to that bank and has not spread evenly across the canal 2.7 km downstream.** Compared with the
  centre after a release on the line, its concentration at the left bank is 3.9 times at 0.30 km and 1.4 times at 0.91 km.
  From 1.8 km on it is lower than that at the centre.

**Contents**

- [Experiment and data](#experiment-and-data)
- [How the input is made](#how-the-input-is-made)
- [Settings of the computation](#settings-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [Computations with other dispersion and transport](#computations-with-other-dispersion-and-transport)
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
([water-quality models](../../../docs/en/users_guide/wq_models.md#7-horizontal-mixing)). The mixing has different strengths
along and across the flow.

```math
\frac{\partial (hC)}{\partial t} + \nabla\!\cdot(\boldsymbol{q}\,C) = \nabla\!\cdot\left(h\,\mathbf{D}\,\nabla C\right),
\qquad
\mathbf{D} = h\,u_*\left[\alpha_T\,\mathbf{I} + (\alpha_L - \alpha_T)\,\boldsymbol{e}\,\boldsymbol{e}^{T}\right]
```

$`\boldsymbol{e}`$ is the direction of the flow, $`u_*`$ the shear velocity, and $`\alpha_L`$ and $`\alpha_T`$ are the
coefficients along and across the flow.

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
  With the default settings and the same roughness, the discharge fell from 26.1 to 22.0 m³/s over one and a half hours (a
  trial run down to 2.7 km).
- **Dispersion**: the coefficient along the flow is $`\alpha_L`$ = 5.93 (`wq_disp_l`). It is the theoretical value of the
  spreading that arises because the water near the surface moves faster than that near the bed, and it restores what a
  depth-averaged computation loses (Elder 1959).
- **Mixing across the canal**: the coefficient across the flow is $`\alpha_T`$ = 0.24 (`wq_disp_t`), measured in another
  straight sand-bed canal (Fischer 1967). The product of depth and shear velocity, $`h\,u_*`$, is about 0.064 m²/s from the
  measured depth and slope of the water surface, so the mixing across is about 0.015 m²/s.
- **Discharge that carries the substance**: the default rearrangement is used
  ([explanation](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-flux)). It leaves the water computation as it is and
  carries the substance without the discharges that only go back and forth between neighbouring rows, which suppresses the
  numerical diffusion across the canal. For comparison, the two cases whose names end in `_flux0` carry the substance by the
  discharges of the water as they are (`f_scalar_flux = 0` in `&list_enc`).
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
make run            # test 8, test 9, the release at the left bank and test 8 without the dispersion
make figs tables    # figures (Japanese and English) and tables (English)
make sens           # the 15 cases of the sensitivity study (optional; "Sensitivity" and "Computations with other dispersion and transport")
```

On a computer with 4 cores (Xeon 2.1 GHz, 4 threads), `make run` takes about 1.2 hours, `make sens` about 4 hours
(both estimated from runs with 1 thread) and `make tables` about 2 minutes. The results do not depend on the number of threads.

The results are written to `result_<case>/` and the screen output to `Screen_<case>.log`. `plot_results.py` uses only the
finished cases for the figures and tables. The measured values in `data_godfrey1970/` are part of the example, so the
reports need not be downloaded again.

## Results

The values in the tables are copied from the output of `plot_results.py tables`. Numbers in parentheses are ratios to the
measurement, and times are minutes from the start of the release.

### Flow

The discharge is 25.39 m³/s in test 8 (measured 25.49 m³/s; the roughness was fitted to it) and 26.85 m³/s in test 9
(measured 26.90 m³/s; not fitted). These are means from the release to the end of the run, during which the discharge falls
by about 1 %.

**Table 1. Flow of test 8** (measured / computed)

| Section | Distance (km) | Fall of the water surface (m) | Mean velocity (m/s) | Velocity at the centre (m/s) | Velocity near the banks / mean velocity |
|---|---|---|---|---|---|
| 1 | 0.30 | 0.037 / 0.032 | 0.67 / 0.66 | 0.68 / 0.71 | 0.77 / 0.76 |
| 2 | 0.91 | 0.113 / 0.095 | 0.67 / 0.66 | 0.69 / 0.69 | 0.82 / 0.75 |
| 3 | 1.83 | 0.232 / 0.213 | 0.72 / 0.71 | 0.72 / 0.74 | 0.76 / 0.78 |
| 4 | 2.74 | 0.296 / 0.329 | 0.66 / 0.67 | 0.70 / 0.70 | 0.66 / 0.78 |
| 5 | 3.96 | 0.448 / 0.454 | 0.61 / 0.61 | 0.64 / 0.63 | 0.62 / 0.75 |
| 6 | 5.49 | 0.613 / 0.613 | 0.70 / 0.71 | 0.73 / 0.74 | 0.81 / 0.64 |

- The mean velocity of the sections is 0.98-1.02 times the measured one.
- "Near the banks" is the mean over one tenth of the width at each bank. Averaged over the six sections, the ratio is 0.74 both
  measured and computed. Section by section the two do not agree: the measured banks are slowest in section 5 and fast in
  section 6, and the computed ones are slowest in section 6.
- The fall of the water surface differs by about 2 cm in sections 2 and 3, by 3.3 cm in section 4 (2.74 km) and by less than
  1 cm elsewhere. In section 4 the measured value may be a misreading ("Experiment and data").

### Concentration over time

![Concentration over time at the centre of five sections in tests 8 and 9: measured and computed](figs/curves.svg)

At 0.9-2.7 km the computed curves nearly coincide with the measured ones and arrive slightly later. At 0.3 km the computed peak is
lower, and at 5.5 km it is higher and shorter.

**Table 2. Time of arrival and of the peak** (min)

| Test | Distance (km) | Arrival, measured | Arrival, ENCflow | Peak, measured | Peak, ENCflow |
|---|---|---|---|---|---|
| 8 | 0.30 | 6.7 | 6.6 (0.98) | 7.2 | 7.7 (1.06) |
| 8 | 0.91 | 19.5 | 20.6 (1.06) | 21.2 | 22.3 (1.05) |
| 8 | 1.83 | 40.3 | 41.6 (1.03) | 43.4 | 44.0 (1.01) |
| 8 | 2.74 | 59.9 | 62.3 (1.04) | 63.5 | 65.2 (1.03) |
| 8 | 5.49 | 123.3 | 130.3 (1.06) | 130.0 | 135.4 (1.04) |
| 9 | 0.30 | 5.5 | 6.4 (1.17) | 6.5 | 7.5 (1.15) |
| 9 | 0.91 | 18.9 | 20.2 (1.07) | 20.5 | 21.8 (1.07) |
| 9 | 2.74 | 59.6 | 61.2 (1.03) | 63.5 | 64.2 (1.01) |
| 9 | 3.96 | 87.9 | 91.1 (1.04) | 93.0 | 94.9 (1.02) |
| 9 | 5.49 | 122.3 | 128.1 (1.05) | 129.0 | 133.2 (1.03) |

- From 0.9 km on, the delay is 1-7 %. Only at 0.30 km in test 9 is it about 15 to 17 %; the measured arrival is unusually early
  there.
- One likely reason for the delay is that the tracer was both released and measured near the surface (an inference). In this
  canal the water near the surface moves 12 % faster than the depth average. The computation treats the tracer as mixed over
  the depth from the start.

**Table 3. Peak concentration** (per kilogram released, µg/L)

| Test | Distance (km) | Measured | ENCflow | Auxiliary solution, without dispersion | Auxiliary solution, with dispersion |
|---|---|---|---|---|---|
| 8 | 0.30 | 633 | 462 (0.73) | 654 (1.03) | 461 (0.73) |
| 8 | 0.91 | 279 | 274 (0.98) | 534 (1.91) | 270 (0.97) |
| 8 | 1.83 | 157 | 174 (1.11) | 346 (2.20) | 173 (1.10) |
| 8 | 2.74 | 118 | 127 (1.07) | 237 (2.00) | 128 (1.08) |
| 8 | 5.49 | 54 | 68 (1.26) | 77 (1.43) | 57 (1.06) |
| 9 | 0.30 | 402 | 440 (1.09) | 619 (1.54) | 436 (1.09) |
| 9 | 0.91 | 251 | 259 (1.03) | 504 (2.01) | 255 (1.01) |
| 9 | 2.74 | 98 | 120 (1.22) | 222 (2.26) | 120 (1.22) |
| 9 | 3.96 | 70 | 87 (1.23) | 137 (1.95) | 83 (1.17) |
| 9 | 5.49 | 47 | 65 (1.38) | 71 (1.50) | 54 (1.13) |

**Table 4. Passage time** (min)

| Test | Distance (km) | Measured | ENCflow | Auxiliary solution, without dispersion | Auxiliary solution, with dispersion |
|---|---|---|---|---|---|
| 8 | 0.30 | 1.8 | 2.4 (1.33) | 1.3 (0.74) | 2.4 (1.36) |
| 8 | 0.91 | 4.1 | 4.1 (1.00) | 1.9 (0.46) | 4.2 (1.03) |
| 8 | 1.83 | 7.6 | 7.2 (0.95) | 4.3 (0.56) | 7.1 (0.93) |
| 8 | 2.74 | 10.8 | 10.1 (0.93) | 6.6 (0.61) | 9.6 (0.89) |
| 8 | 5.49 | 24.7 | 17.4 (0.70) | 17.3 (0.70) | 20.9 (0.85) |
| 9 | 0.30 | 2.7 | 2.4 (0.86) | 1.3 (0.48) | 2.4 (0.88) |
| 9 | 0.91 | 4.3 | 4.1 (0.95) | 1.9 (0.44) | 4.2 (0.97) |
| 9 | 2.74 | 12.9 | 10.1 (0.78) | 6.6 (0.51) | 9.7 (0.75) |
| 9 | 3.96 | 18.0 | 13.3 (0.74) | 10.4 (0.58) | 14.1 (0.78) |
| 9 | 5.49 | 26.1 | 17.0 (0.65) | 17.4 (0.67) | 21.0 (0.80) |

![Peak concentration and passage time along the canal: measured, computed, auxiliary solutions and the empirical relation for natural rivers](figs/decay.svg)

- At 0.9-2.7 km the peak is 0.98-1.11 times the measured one in test 8 and 1.03-1.22 times in test 9. It is 1.23 times at 4.0 km
  (test 9), and 1.26 times (test 8) and 1.38 times (test 9) at 5.5 km.
- At 0.9-2.7 km the passage time is 0.93-1.00 times the measured one in test 8 and 0.78-0.95 times in test 9. It becomes too short
  farther downstream, and is 0.70 and 0.65 times the measured time at 5.5 km.
- At 0.30 km the measured peaks of the two tests differ by a factor of 1.6. The computed values lie between them.
- The peak from the empirical relation for natural rivers (Jobson 1996) is 0.27-0.43 times the measured one. The relation
  does not apply to a straight canal.

### Where the difference comes from

The auxiliary solution (`streamtube.py`) solves only the spreading of the tracer in a given velocity distribution. It has no
numerical diffusion of a grid, and the mixing and the dispersion can be chosen freely. The auxiliary solutions in Tables 3
and 4 use the measured velocity distribution and a mixing across the canal of $`0.24\,h\,u_*`$. They are listed with and
without the dispersion caused by the velocity difference over the depth, $`5.93\,h\,u_*`$ = 0.37 m²/s. The computations of
ENCflow were given the same two values as the solution with the dispersion.

- **Without this dispersion the peak is about twice the measured one at 0.9-4.0 km.** With it, the ratio is 0.73-1.22. The
  peak of a substance released for a short time depends strongly on the velocity difference between the surface and the bed.
- **Down to 2.7 km, the peaks of ENCflow in test 8 agree with the auxiliary solution with the dispersion within 2 %.** At
  5.5 km that of ENCflow is 20 % higher.

How strongly ENCflow actually mixes was examined as well. The auxiliary solution was run with the velocity distribution and the
discharge of ENCflow, and the coefficients that come closest to the peaks and passage times of ENCflow were determined. They are the mixing
that the computation actually has, including the numerical diffusion of the grid: 0.39 m²/s along the flow (1.1 times the given
value) and $`0.19\,h\,u_*`$ across it (0.8 times), both close to the given values. Table 5 moves the auxiliary solution step by
step from the measured conditions to those of ENCflow.

**Table 5. Breakdown of the difference** (peak of test 8, ratio to the measurement)

| Velocity distribution | Mixing across / (h u*) | Dispersion along (m²/s) | 0.30 km | 0.91 km | 1.83 km | 2.74 km | 5.49 km |
|---|---|---|---|---|---|---|---|
| measured | 0.24 | 0.37 | 0.73 | 0.97 | 1.10 | 1.08 | 1.06 |
| ENCflow | 0.24 | 0.37 | 0.75 | 0.97 | 1.06 | 1.04 | 1.19 |
| ENCflow | 0.24 | 0.39 | 0.73 | 0.95 | 1.04 | 1.02 | 1.18 |
| ENCflow | 0.19 | 0.39 | 0.74 | 0.98 | 1.10 | 1.08 | 1.19 |
| ENCflow itself | - | - | 0.73 | 0.98 | 1.11 | 1.07 | 1.26 |

- **Down to 2.7 km, neither the different velocity distribution nor the numerical diffusion of the grid changes the peak much.**
  In every column the five rows differ by 0.07 at most.
- **The peak at 5.5 km is too high mainly because the velocity near the banks does not match the measurement in the downstream
  sections.** Replacing the measured velocity distribution by that of ENCflow changes 1.06 to 1.19 times (row 1 to row 2). Less
  tracer lags behind at the banks, and the curve spreads too little farther downstream. The remaining step from 1.19 to 1.26
  times cannot be explained by a pair of coefficients.
- **The peak at 0.30 km comes out 30 % low**, in the auxiliary solution too. Shortly after the release the substance is probably
  not yet mixed over the depth, so the spreading by the velocity difference has not yet taken the form of a dispersion (an
  inference).
- **The mixing across the canal is a little weaker than the given value mainly because, on the bank slopes, the mixing between two cells is
  computed with the shallower of the two depths.** When the auxiliary solution counts the mixing in the same way as ENCflow (the strength
  from the local depth and velocity, and the amount between two columns with the shallower depth), the given 0.24 becomes 0.21. The reason
  for the remaining 0.02 has not been investigated. With cells of 1 m across the canal (`dy1`), the mixing at work is 0.24.

### Release at the left bank only

![Release at the left bank: peak concentration across the canal, computed and auxiliary solution](figs/bank.svg)

![Concentration seen from above: release on the line across the canal and release at the left bank only](figs/cloud.webp)

This case represents a spill: the same 1 kg enters only the cell at the left bank, for 60 seconds. It was not part of the
experiment, so the result is compared with the auxiliary solution that includes the dispersion over the depth.

**Table 6. Peak concentration of the release at the left bank** (per kilogram released, µg/L; ENCflow / auxiliary solution)

| Distance (km) | Left bank | Centre | Right bank | Centre, release on the line |
|---|---|---|---|---|
| 0.30 | 1779 / 1298 | 27 / 21 | 0 / 0 | 462 / 461 |
| 0.91 | 377 / 376 | 112 / 125 | 3 / 5 | 274 / 270 |
| 1.83 | 170 / 191 | 116 / 129 | 26 / 28 | 174 / 173 |
| 2.74 | 109 / 122 | 94 / 110 | 42 / 41 | 127 / 128 |
| 5.49 | 58 / 53 | 62 / 56 | 45 / 45 | 68 / 57 |

- At 0.30 km the concentration at the left bank is 3.85 times that at the centre after a release on the line. The difference
  becomes smaller downstream: 0.98 times at 1.83 km, 0.86 times at 2.74 km and 0.85 times at 5.49 km.
- The tracer keeps to the left bank as it flows down. Even at 2.74 km the concentration at the right bank is only 0.39 times that
  at the left bank (0.34 times in the auxiliary solution).
- From 0.9 km on, the concentrations at the left bank and at the centre are 0.85-1.11 times those of the auxiliary solution.
  Only at the left bank at 0.30 km is the ratio 1.37. A factor of 1.16 comes from less spreading across the canal (the ratio of
  the concentrations integrated over time): on the grid, the shallow bank cell exchanges less with its neighbour. The other
  factor of 1.18 comes from the shorter passage.

## Sensitivity

![Peak concentration relative to the measurement for different grid spacings, mixing coefficients and transport schemes, without the momentum advection, and with another roughness of the bank cells](figs/grid.svg)

Each case changes one condition of test 8. All except `flat` cover only the short reach to 2.7 km.

All cases except `flat` keep the roughness of the reference. As it was not fitted again, the discharge changes too, by up to
7 % with the grid spacing or without the advection term. The differences in the concentration include this effect.

**Table 7. Sensitivity** (peak concentration and passage time as ratios to the measurement)

| Case | Change | Discharge (m³/s) | 0.30 km | 0.91 km | 1.83 km | 2.74 km | 5.49 km | Passage, 2.74 km | Mixing across / (h u*) | Mixing along (m²/s) |
|---|---|---|---|---|---|---|---|---|---|---|
| `t8` | base, to 5.5 km | 25.4 | 0.73 | 0.98 | 1.11 | 1.07 | 1.26 | 0.93 | 0.19 | 0.39 |
| `flat` | uniform roughness, to 5.5 km | 25.5 | 0.71 | 1.03 | 1.24 | 1.25 | 1.60 | 0.74 | 0.18 | 0.38 |
| `short` | base, to 2.7 km | 25.4 | 0.73 | 0.98 | 1.10 | 1.07 | - | 0.93 | 0.19 | 0.39 |
| `mix0` | no mixing across | 25.4 | 0.75 | 1.15 | 1.55 | 1.73 | - | 0.50 | < 0.02 | 0.35 |
| `mix06` | mixing across 0.6 h u* | 25.4 | 0.69 | 0.82 | 0.95 | 0.99 | - | 0.89 | 0.69 | 0.36 |
| `upwind` | first-order upwind transport | 25.4 | 0.42 | 0.53 | 0.61 | 0.63 | - | 1.43 | 0.24 | 1.61 |
| `noadv` | no momentum advection | 27.2 | 0.77 | 1.09 | 1.21 | 1.12 | - | 0.95 | 0.22 | 0.39 |
| `dx2` | cells of 2 m along the flow | 26.3 | 0.79 | 1.10 | 1.25 | 1.20 | - | 0.85 | 0.23 | 0.33 |
| `dx8` | cells of 8 m along the flow | 26.5 | 0.62 | 0.89 | 1.05 | 1.05 | - | 0.93 | 0.15 | 0.64 |
| `dy1` | cells of 1 m across | 26.8 | 0.74 | 0.96 | 1.06 | 1.03 | - | 0.96 | 0.24 | 0.45 |
| `dy4` | cells of 4 m across | 26.3 | 0.75 | 0.99 | 1.07 | 1.00 | - | 0.98 | 0.25 | 0.37 |
| `fine` | cells of 2 m along and 1 m across | 26.6 | 0.78 | 1.01 | 1.11 | 1.07 | - | 0.93 | 0.26 | 0.38 |

- **Grid spacing across the canal**: with 1 m (`dy1`), the mixing across that the computation actually has is $`0.24\,h\,u_*`$, the same
  as the given value ($`0.19\,h\,u_*`$ in the base case). The peaks at 0.9-2.7 km are 0.96-1.06 times the measured ones, close to
  the 0.98-1.10 times of the base case. With 4 m (`dy4`) the canal is only
  6 cells wide. The velocity differs less between the banks and the middle (0.85 times the mean near the banks, 0.77 times in
  the base case), but the slow water at the banks is spread over 4 m and takes longer to mix across, so the velocity difference
  spreads the tracer even more. The peak at 2.7 km falls to 1.00 times.
- **Cell length along the flow**: with 2, 4 and 8 m, the mixing along the flow is 0.33, 0.39 and 0.64 m²/s. The numerical
  diffusion of the grid, which grows with the length of the cells, is added to the given 0.37 m²/s, and the negative diffusion of the forward
  time integration, $`-u^2\Delta t/2`$ ([explanation](../../../docs/en/users_guide/wq_models.md#74-limits)), takes away 0.06-0.07 m²/s.
  With 8 m (`dx8`), the peak at 0.30 km, near the release, falls to 0.62 times the measured one (0.73 times in the base case).
  With 2 m (`dx2`), the peaks at 0.9-2.7 km are 1.10-1.25 times the measured ones, 12-13 % higher than in the base case. Separated with the
  auxiliary solution, the velocity, which is 2-4 % higher, raises them by 7-11 %, the weaker mixing along the flow raises them by 6-7 %, and
  the slightly stronger mixing across the canal lowers them by 2-5 %.
- **Mixing across**: without it (`mix0`), the peak at 2.7 km is 1.73 times the measured one, and with 0.6 h u* (`mix06`)
  0.99 times. Without the mixing, the substance that passes the centre is not exchanged with the slow water at the banks, so the
  spreading by the velocity difference does not reach the concentration at the centre (the passage time is 0.50 times the
  measured one).
- **Transport scheme**: with first-order upwind, the mixing along the flow rises to 1.61 m²/s and the peaks fall to
  0.42-0.63 times the measured ones. The passage time at 0.30 km is 2.35 times. It is not suitable for the peak of a
  short release.
- **Momentum advection**: without it the discharge is 7 % larger. The velocity at the centre is 7 to 9 % higher, and that in
  the bank cells changes by -6 to +3 %, so the banks and the middle differ more. The mixing along the flow is the same as in the
  base case, 0.39 m²/s. As the water is faster, the tracer passes in a shorter time, and the peaks at 0.9-2.7 km rise to
  1.09-1.21 times the measured ones.
- **Roughness of the bank cells**: with a uniform roughness, the velocity near the banks rises to 0.80 times the mean
  (measured 0.74), and less tracer lags behind at the banks. The peaks rise to 1.03-1.25 times the measured ones at 0.9-2.7 km and to
  1.60 times at 5.5 km (0.98-1.11 and 1.26 times in the base case), and the passage time at 2.7 km shortens to
  0.74 times (0.93 times in the base case). Much of the spreading along the canal comes from the slow water near the banks.

## Computations with other dispersion and transport

![Concentration over time without and with the dispersion, and peak concentration on three grids](figs/disp.svg)

These computations of test 8 combine three things: with or without the dispersion, the discharge that carries the substance, and
the grid spacing. The roughness is the same in all of them.

- **Without the dispersion** (cases whose names contain `_nodisp`): the two lines `wq_disp_l` and `wq_disp_t` are replaced by one
  line with the constant mixing coefficient `wq_diff`. Its value equals the mixing across the canal, about 0.015 m²/s, and the
  substance mixes along the flow only as strongly as that.
- **Carried by the water's own discharges** (cases whose names end in `_flux0`): `f_scalar_flux = 0` in `&list_enc`. The water that
  passes through the diagonal links takes the substance to the next row and mixes it additionally across the canal
  ([explanation](../../../docs/en/users_guide/diagonal_diffusion.md#scalar-mechanism)).

**Table 8. Other dispersion and other carrying discharge** (test 8; peak concentration and passage time as ratios to the measurement)

| Case | Cells (along × across) | Dispersion | Peak, 0.30 km | Peak, 0.91 km | Peak, 1.83 km | Peak, 2.74 km | Peak, 5.49 km | Passage, 0.91 km | Passage, 1.83 km | Passage, 2.74 km | Mixing across / (h u*) | Mixing along (m²/s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `t8_nodisp` | 4 m × 2 m | no | 0.96 | 1.59 | 1.88 | 1.80 | 1.62 | 0.57 | 0.62 | 0.64 | 0.18 | 0.08 |
| `t8` | 4 m × 2 m | yes | 0.73 | 0.98 | 1.11 | 1.07 | 1.26 | 1.00 | 0.95 | 0.93 | 0.19 | 0.39 |
| `dy1_nodisp` | 4 m × 1 m | no | 0.97 | 1.52 | 1.71 | 1.62 | - | 0.63 | 0.70 | 0.70 | 0.20 | 0.11 |
| `dy1` | 4 m × 1 m | yes | 0.74 | 0.96 | 1.06 | 1.03 | - | 1.04 | 1.00 | 0.96 | 0.24 | 0.45 |
| `fine_nodisp` | 2 m × 1 m | no | 1.03 | 1.89 | 2.25 | 2.14 | - | 0.50 | 0.56 | 0.59 | 0.22 | 0.03 |
| `fine` | 2 m × 1 m | yes | 0.78 | 1.01 | 1.11 | 1.07 | - | 0.99 | 0.97 | 0.93 | 0.26 | 0.38 |
| `t8_nodisp_flux0` | 4 m × 2 m (the water's own discharges) | no | 0.79 | 0.94 | 1.12 | 1.20 | 1.80 | 1.06 | 0.82 | 0.72 | 1.00 | 0.18 |
| `t8_flux0` | 4 m × 2 m (the water's own discharges) | yes | 0.61 | 0.71 | 0.89 | 0.96 | 1.45 | 1.38 | 1.05 | 0.91 | 0.91 | 0.52 |

- **Without the dispersion the peak is too high and the passage time too short on every grid.** At 0.9-2.7 km the peaks are 1.52-2.25
  times and the passage times 0.50-0.70 times the measured ones. Finer cells do not bring them closer to the measurement.
- **The numerical diffusion of the grid does not stand in for the dispersion.** Without the dispersion, the mixing along the flow that the
  computation actually has is 0.08-0.11 m²/s on the grids with cells of 4 m along the flow and 0.03 m²/s with cells of 2 m. The part above
  the given value of about 0.015 m²/s is the numerical diffusion. It is much smaller than the 0.37 m²/s by the velocity difference over the
  depth.
- **With the dispersion all three grids come close to the measurement.** The peaks are 0.96-1.11 times, the passage times 0.93-1.04
  times and the arrival times 0.97-1.06 times the measured ones.
- **Carried by the water's own discharges, the run with the dispersion mixes too much (`t8_flux0`).** The mixing that the computation
  actually has is $`0.91\,h\,u_*`$ across the canal, 3.8 times the given value, and 0.52 m²/s along the flow, 1.4 times. The peaks
  at 0.9-2.7 km fall to 0.71-0.96 times the measured ones. At 5.5 km, however, the peak rises to 1.45 times, because less tracer
  lags behind at the banks.
- **Carried by the water's own discharges and without the dispersion (`t8_nodisp_flux0`), the result looks close to the measurement.**
  The peaks at 0.9-2.7 km are 0.94-1.20 times the measured ones. The numerical diffusion of the grid supplies about half of
  the missing dispersion along the flow (0.18 m²/s), and the excessive mixing across the canal ($`1.00\,h\,u_*`$) hides the rest. The
  two do not keep cancelling: at 5.5 km the peak is 1.80 times and the passage time 0.46 times the measured one.
- **At 0.30 km the peak comes out low with the dispersion**, 0.73-0.78 times. Shortly after the release the substance is probably not
  yet mixed over the depth, so the spreading by the velocity difference has not yet taken the form of a dispersion (an
  inference).

The measured peaks of the two tests themselves differ by a factor of 1.1-1.2 (Table 3, without 0.30 km).

## Guidance for other sites

- **Arrival time**: first fit the roughness to the discharge and the depth (or the fall of the water surface). The arrival
  time follows from the velocity. In this example it was 1-7 % late (without 0.30 km).
- **Peak concentration**: when the release is shorter than about 10 minutes, turn on the dispersion (`wq_disp_l` and
  `wq_disp_t`). In this example, the peaks at 0.9-2.7 km were 1.52-2.25 times the measured ones without it, and finer cells did
  not help.
- **Long releases**: when the release lasts 10 minutes or more, this dispersion changes the peak by less than 10 %
  ([table in the explanation](../../../docs/en/users_guide/wq_models.md#71-how-a-substance-spreads-in-rivers-and-lakes)).
- **Position of the intake**: a substance that enters at one bank stays concentrated at that bank for several kilometres (in the
  auxiliary solution, the left bank still has 3 times the concentration of the right bank at 2.7 km). Read the result in the
  bank cell on the side of the intake. Where the river flows obliquely to the grid, keep the cells across the flow within 100 n
  times the depth (n is the Manning roughness; 2 times in this canal). On coarser cells the computation mixes too early
  ([explanation](../../../docs/en/users_guide/wq_models.md#73-how-to-use-it)).
- **Fit the roughness again when the grid changes.** In a channel with sloping banks, the discharge depends on the grid
  spacing even with the same roughness ("Sensitivity").
- **Unknown amount**: the concentration is proportional to the amount released. Compute 1 kg and multiply later.

## Limits of the model and of the accuracy

- **Without the dispersion, the peak comes out too high and the passage time too short.** The spreading by the velocity
  difference over the depth is not in the depth-averaged equations, so finer cells do not bring it back.
- **The numerical diffusion of the grid is added to the mixing.** In this canal, on cells of 4 m × 2 m, the mixing that the
  computation actually has is close to the given values: 1.1 times along the flow and 0.8 times across it, because the flow
  follows an axis of the grid. In a river that flows obliquely, a part of the numerical diffusion across the flow remains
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
  of the computation"). The rest is contained in the fitted roughness. Its size depends on the grid spacing, so the discharge
  depends on the grid spacing even with the same roughness (Table 7).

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
