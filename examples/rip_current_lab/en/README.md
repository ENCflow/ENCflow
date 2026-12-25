# rip_current_lab — Rip currents compared with a basin experiment on a barred beach with channels (Haller et al. 2002)

English mirror of [examples/rip_current_lab/README.md](../README.md).

Haller, Dalrymple and Svendsen (2002)[^hal02] built a beach with a longshore bar cut by two channels in a wave basin and
measured, over a wide area, the rip currents driven by regular waves and the wave heights, mean water levels and flows
around them. This example computes five of the tests with normally incident waves, driving the shallow-water flow with
the wave forcing of the coastal wave field (`fn_wavefield`), and compares the results with the measured values in the
paper's table and figures. The wave–current coupling is computed both one-way (the waves drive the flow only) and two-way
(the flow also changes the waves; `f_wf_current = 1`). The example that shows the same mechanism at field scale is
[rip_current](../../rip_current/en/README.md).

**Summary of the results**

- **Rip velocity U_r**: two-way coupling gives 63–89 % of the measured value and one-way coupling 60–79 %. The order of
  the five tests by strength (D > C > G > E > B) is the same as measured with both couplings. Two-way coupling is faster
  than one-way coupling in every test (by 6–19 %) and closer to the measurement.
- **Wave height and mean water level**: the wave height offshore of the centre bar is 0.8–1.2 times the measurement.
  The maximum mean water level over the bar agrees with the measurement within 0.02 cm with one-way coupling except in
  test G, and is 0.65–1.0 times the measurement with two-way coupling. The wave height in the trough shoreward of the bar
  is estimated at 1.0–1.8 times the measurement, and in the channel at 0.9–2.2 times. Breaking of regular waves is
  represented by a saturation formula, "the wave height does not exceed γh", so neither the waves that broke as plungers
  over the bar going on breaking in the trough nor the waves steepened against the rip breaking in the channel are
  represented.
- **Waves offshore of the channel**: with two-way coupling, the waves offshore of the channel grow against the rip, and
  the maximum wave height on the transect through the centre of the channel is 1.04–1.39 times the measured maximum
  (8.2 and 6.8 cm in test C; one-way coupling gives 5.2 cm).
- **Flux and alongshore flow**: the onshore flux over the centre bar is smaller than measured: 3–34 % of the measurement
  with one-way coupling (reversed in test G), and with two-way coupling its time mean is offshore in tests C, D and G
  (the paper measures onshore flow entering along nearly the whole length of the bar). The alongshore flow toward the
  channel (feeder current) is 30–60 % of the measurement with one-way coupling and 50–80 % with two-way coupling.
- **Side wall and centre line**: the side wall and the line of symmetry between the two rips (the centre line of the
  centre bar) are reflecting sides for the wave field and walls for the flow. Computing the full width of the basin for
  test C with one-way coupling changes the velocities by only about 1 % rms from the half domain.
- **Sensitivity**: in test C with one-way coupling, a breaker index γ of 0.6 brings the wave height in the trough closer
  to the measurement (1.1–1.2 times), but U_r does not change. Changing the horizontal mixing by breaking or the
  roughness changes U_r by 4 % or less. On a 5 cm grid the jet becomes narrower and stronger, and U_r averaged across
  the channel drops by 15 %.
- Quantities that do not agree with the measurements are shown as they are in the figures and tables. This example
  checks within what range the rip velocity can be estimated with ENCflow's phase-averaged wave field and depth-averaged
  flow; nothing is calibrated.

**Contents**

- [The experiment](#the-experiment)
- [Set-up of the computation](#set-up-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [What this model cannot represent and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the measured values and terms of use](#source-of-the-measured-values-and-terms-of-use)
- [Related documents](#related-documents)

## The experiment

The main points from section 2 of the paper. The coordinates are those of the paper: x is the distance from the
wavemaker toward the shore, and y is the distance from the side wall of the basin.

- **Basin**: the directional wave basin of the Center for Applied Coastal Research, University of Delaware, 17.2 m long
  and 18.2 m wide, with a wavemaker of 34 flap paddles. The beach is a fixed bed, with a 1:5 slope from 1.5 to 3 m from
  the wavemaker and a 1:30 slope beyond.
- **Longshore bar and channels**: the bar is made of high-density polyethylene sheets in three sections (7.32 m in the
  centre and 3.66 m attached to each side wall). The offshore edge of the bar is at x = 11.1 m, the crest at 12.0 m and
  the shoreward edge at 12.3 m. Rips stand in the two channels, 1.82 m wide, between the sections (at 1/4 and 3/4 of the
  basin width). The sections are arranged so that the side walls are lines of symmetry, and the rip spacing is 9.1 m.
  The ends of the bar at the edges of the channels are rounded with cement.
- **Waves**: regular waves of normal incidence (period 1 s; 0.8 s in test E). The waves break as plungers over the bar
  (11.8 m < x < 12.4 m in the paper), and in the channels they become steeper the stronger the rip.
- **Measurements**: 10 capacitance wave gauges and acoustic Doppler velocimeters (ADV) measuring at 3 cm above the bed.
  Every instrument records 16,384 points at 10 Hz, and the first 1024 points are dropped before averaging (an average
  over about 1500 s). The wave height is the mean height by zero up-crossing. The same condition was repeated with the
  instruments moved to cover the whole basin. The scatter between repetitions is under 4 % in wave height (mostly
  under 2 %) and under 0.02 cm in mean water level. The error in instrument position is under 1 cm (±0.04 cm in
  still-water depth).
- **Tests**: tests E, C and D change the wave strength (at the same still-water level), and tests B and G change the
  still-water level. Test F, with oblique incidence, is not computed.

| Test | H_bar (cm) | Period (s) | Depth over the bar crest h_c (cm) | Still-water shoreline x_swl (m) | Rip velocity U_r (cm/s) |
|---|---|---|---|---|---|
| E | 4.17 | 0.8 | 2.67 | 14.30 | 14.33 |
| C | 4.94 | 1.0 | 2.67 | 14.30 | 18.82 |
| D | 7.56 | 1.0 | 2.67 | 14.30 | 30.33 |
| B | 4.41 | 1.0 | 4.73 | 14.90 | 14.2 |
| G | 6.79 | 1.0 | 6.72 | 15.40 | 15.91 |

The values are copied from Table 1 of the paper. H_bar is the wave height measured near the offshore edge of the centre
bar (x = 10.92 m, y = 9.23 m), and U_r is the offshore velocity measured at the neck of the channel, averaged over time
and y.

According to the paper, scaling the experiment to the field with Froude similarity at a scale of 1/50 corresponds to a
rip spacing of 450 m, a channel width of 90 m, breaking wave heights of 1.3–3.8 m, periods of 5.7–7.1 s and rip neck
velocities of 1.0–2.1 m/s. The ratio of rip spacing to surf-zone width is 2.7–4.0, within the range of field
observations the paper cites (1.5–8).

## Set-up of the computation

![Set-up](figs/setup.webp)

(a) Plan of the basin (still-water depth of test C). The red frame is the computed area, ▲ the current meters with which
U_r is compared, the coloured lines the transects on which wave height and mean water level are compared (y' = 0.01 and
0.5), and the green dashed line the transect on which the alongshore distribution of the flux in test B is compared
(x' = 0.08). (b) Cross-shore sections over the centre bar and through the centre of the channel, and the still-water
level of each test.

- **Domain and boundaries**: half of the basin (from the centre line of the centre bar, y = 9.1 m, to the side wall,
  y = 18.2 m) over x = 3.0–16.5 m on a 10 cm grid (135 × 91). The centre line of the centre bar is the line of symmetry
  between the two rips, so, like the side wall, it is a wall for the flow and a reflecting side for the wave field
  (`wf_bc_side = 3`; the waves crossing the side return in the mirrored direction) (the paper also confirms that the two
  rips behave alike and independently, and concentrates the measurements in half of the basin). The offshore side
  (x = 3.0 m, above the toe of the 1:5 slope) radiates long waves and is the incident side of the wave field. The time
  step is 0.025 s. A wall of the flow stops the flow that crosses the line of symmetry obliquely, so it is not the same as
  the line of symmetry. The effect is checked with the case `C_1w_full`, which computes the full width of the basin
  ([sensitivity](#sensitivity)).
- **Bathymetry**: an idealized bathymetry chosen from the description in the paper, not surveyed values. The beach is a
  plane with a slope of 1/26.8 (the local slope near the shoreline in Appendix B of the paper), with z = 0 at x = 14.3 m.
  The bar is 6 cm high above the plane, with its offshore edge, crest and shoreward edge at the positions in the paper,
  and a section that rises as sin² and falls as cos². The channel is 1.82 m wide, centred at y = 13.65 m; the ends of the
  bar are rounded in plan by semicircles of radius 0.6 m and further smoothed over a width of 0.2 m (the rounding is
  chosen in this example).
- **Still-water level and offshore waves**: the still-water level is chosen so that the depth over the bar crest is h_c in
  Table 1 (0.09 cm in tests C, D and E, 2.15 cm in B and 4.14 cm in G; the still-water shoreline agrees with x_swl in
  Table 1 within 2 cm). The wave height on the offshore side is H_bar of Table 1 carried back to the offshore side with
  the linear shoaling coefficient (4.44, 4.87, 7.45, 4.45 and 6.94 cm in tests B, C, D, E and G). H0 in Table 1 (the
  equivalent deep-water wave height obtained from linear theory), carried forward to x = 10.92 m by linear shoaling,
  exceeds H_bar by 9 % in test B and 4 % in D, so the measured H_bar is used.
- **Wave field**: regular waves (`wf_wavetype = 2`), with breaking by the saturation formula that caps the wave height at
  γh (γ = 0.78). The roller is solved. The minimum depth at which waves are solved is 0.5 cm (the default 0.1 m is too
  deep for a basin), and the quasi-steady wave field is solved every 5 s.
- **Flow**: wave force, GLM Stokes transport and wave–current bottom friction (`wf_flow = 2`), with the forcing ramped up
  over 30 s. Horizontal mixing by breaking `wf_break_visc = 1` and a background viscosity of 1.4 × 10⁻⁴ m²/s (the 0.05
  m²/s recommended for the field, scaled down by Froude similarity at a scale of 1/50) are included. A Manning roughness
  of 0.02 corresponds to a friction coefficient c_f ≈ 0.008–0.011 at depths of 4–10 cm, within the range estimated for
  this basin that the paper cites (0.005–0.018).
- **Time and averaging**: one-way coupling becomes steady in about 200 s, so it is computed to 400 s and averaged over
  200–400 s. With two-way coupling the rip fluctuates, so it is computed to 1800 s and averaged over 300–1800 s. The
  fields are output every 20 s and averaged.

There are 15 cases. `param.txt` (test B, two-way coupling) is the annotated template, and `param_<case>.txt` for the
other cases are written by `make_init.py`, which replaces lines. The sensitivity cases change the settings of test C with
one-way coupling one at a time.

| Case | Test | Coupling | Setting changed |
|---|---|---|---|
| `B`, `C`, `D`, `E`, `G` | each test | two-way (`f_wf_current = 1`) | — |
| `B_1w`, `C_1w`, `D_1w`, `E_1w`, `G_1w` | each test | one-way (`f_wf_current = 0`) | — |
| `C_1w_gamma06` | C | one-way | breaker index γ = 0.6 (`wf_gamma`) |
| `C_1w_mix0` | C | one-way | no horizontal mixing by breaking (`wf_break_visc = 0`) |
| `C_1w_n014` | C | one-way | Manning roughness 0.014 (c_f ≈ 0.004–0.006; the lower end of the estimated range) |
| `C_1w_dx05` | C | one-way | 5 cm grid (270 × 182; time step 0.0125 s) |
| `C_1w_full` | C | one-way | full width of the basin (y = 0–18.2 m, two channels; 135 × 182; the south side is a side wall too) |

The comparison with the measurements is made as follows.

- **Rip velocity U_r**: the mean of the offshore component of the Eulerian mean velocity at the nine current meters at
  the neck of the channel (x = 11.5, 11.7 and 12.0 m and y = 13.0, 13.6 and 14.2 m, read from Figure 3 of the paper).
  With `wf_flow = 2` the output velocity u is the Lagrangian mean velocity (the speed of the mass transport of water),
  so the Stokes transport velocity Wsx is subtracted to get the Eulerian mean velocity u − Wsx. The current meters
  measure at 3 cm above the bed, while the computed flow is depth-averaged.
- **Wave height and mean water level**: the transect over the centre bar, y' = 0.01, and the transect through the
  centre of the channel, y' = 0.5 (Figures 13–17 of the paper). In x' = (x − 12 m)/(x_swl − 12 m), 0 is the bar crest
  and 1 the still-water shoreline; in y' = (y − 9.1 m)/9.1 m, 0 is the centre line of the centre bar and 0.5 the centre
  of the channel.
- **Cross-shore flux Uh**: the depth-integrated flux that the paper obtains from the current-meter values with the
  continuity equation (Figures 9 and 10) is compared with the product of the computed Lagrangian mean velocity and the
  depth.
- **Alongshore velocity V**: Figure 18 of the paper (current-meter values taken as uniform in the vertical) is compared
  with the alongshore component of the computed Eulerian mean velocity. Positive is from the centre bar toward the
  channel.

## How to run

```bash
cd examples/rip_current_lab
make                     # links, bathymetry and the settings of all cases (make_init.py)
make run                 # computes the 15 cases in turn (about 9 hours with one thread; mostly the five two-way cases and the 5 cm grid)
make run_1w              # only the ten one-way cases (about 2 hours)
python3 plot_results.py  # figures in figs/ and tables (with the argument en, English figures in en/figs/; setup.webp can be drawn before computing)
```

For a single case, `./encflow param.txt` (test B, two-way coupling; about an hour and a half with one thread) or
`./encflow param_C_1w.txt` (test C, one-way coupling; about 6 minutes).

## Results

### Rip velocity

![Rip velocity](figs/rip_speed.svg)

(a) Time-averaged U_r. The error bars of two-way coupling are the standard deviation of the 20 s values over the averaging
period. (b) Time history of U_r. (c) The wave energy returned by the side wall and the centre line (reflecting sides) as
a fraction of the energy entering through the offshore side (reflected_W / in_W in the ledger `wavefield.csv`).

| Test | Measured (cm/s) | Two-way coupling (cm/s) | One-way coupling (cm/s) |
|---|---|---|---|
| E | 14.33 | 12.6 (standard deviation 0.7) | 11.4 |
| C | 18.82 | 16.7 (0.5) | 14.1 |
| D | 30.33 | 25.7 (3.1) | 23.9 |
| B | 14.2 | 9.0 (0.6) | 8.5 |
| G | 15.91 | 13.4 (0.7) | 12.4 |

- One-way coupling becomes steady in about 200 s, and U_r is 60–79 % of the measurement. The order by strength is the
  same as measured, and test B is the farthest from the measurement (60 %).
- U_r of two-way coupling (averaged over 300–1800 s) is 63–89 % of the measurement and faster than one-way coupling in
  every test (by 6 % in test B and 19 % in C). The order by strength is the same as measured, and test B is again the
  farthest from the measurement (63 %).
- U_r of two-way coupling fluctuates: the standard deviation of the 20 s values is 0.5–3.1 cm/s, largest in test D.
  This is smaller than the fluctuation of the velocity in the channel in the paper (5–10 cm/s root mean square, with
  periods of 30–100 s). One-way coupling does not fluctuate.
- With two-way coupling, the side wall and the centre line return the waves that the flow refracts toward the sides
  (4–10 % of the incoming energy; 0.1–0.6 % with one-way coupling). The waves leaving the computed area are below
  0.01 % of the incoming energy with both couplings.

### Flow field

![Flow and wave height in test C](figs/flow.webp)

Time averages of test C. Top: speed and direction of the Eulerian mean velocity. Bottom: wave height. Left, two-way
coupling; right, one-way coupling.

- With one-way coupling, the feeder currents in the trough gather into the channel along both of its edges, and a narrow
  jet leaves the neck of the channel offshore (17 cm/s at x = 8 m). The jet spreads as it weakens offshore (13 cm/s at
  x = 5 m).
- With two-way coupling, the flow at the neck of the channel is wider (the width at half maximum of the offshore velocity
  is 1.2 m, against 0.8 m with one-way coupling), and although its maximum is slower than with one-way coupling (25
  against 31 cm/s), U_r averaged across the channel is faster. The jet fluctuates offshore of the channel, and in the
  time average it bends to one side as it goes offshore and weakens (5 cm/s at x = 8 m in test C). It bends toward the
  centre line in tests C and E and toward the side wall in D and G. The computed area is symmetric about the centre line
  of the channel, but the time-averaged flow of two-way coupling is not.
- With two-way coupling, the waves offshore of the channel grow against the rip (lower left of the figure).

### Wave height and mean water level

![Cross-shore distribution of wave height](figs/wave_height.svg)

![Cross-shore distribution of mean water level](figs/mwl.svg)

Left, over the centre bar (y' = 0.01); right, through the centre of the channel (y' = 0.5). Circles are the measurements
(Figures 13–17 of the paper).

| Test | Coupling | Offshore of the bar | Trough shoreward of the bar | Offshore of the channel | In the channel | Maximum mean water level (cm, computed / measured) |
|---|---|---|---|---|---|---|
| E | one-way | 0.99–1.05 | 1.53–1.69 | 0.84–1.05 | 1.71–1.84 | 0.47 / 0.46 |
| E | two-way | 1.09–1.20 | 1.61–1.78 | 1.03–1.18 | 1.74–2.09 | 0.43 / 0.46 |
| C | one-way | 0.97–1.02 | 1.41–1.50 | 0.72–0.80 | 1.41–1.66 | 0.71 / 0.72 |
| C | two-way | 1.07–1.11 | 1.51–1.57 | 0.89–1.20 | 1.48–1.63 | 0.63 / 0.72 |
| D | one-way | 0.84–1.00 | 1.15–1.23 | 0.79–1.52 | 1.98–2.22 | 1.34 / 1.36 |
| D | two-way | 0.81–0.98 | 0.98–1.04 | 0.93–1.83 | 1.91–2.15 | 1.36 / 1.36 |
| B | one-way | 0.97–1.10 | 1.33–1.70 | 0.85–1.04 | 0.92–1.67 | 0.28 / 0.30 |
| B | two-way | 1.01–1.20 | 1.31–1.74 | 1.07–1.17 | 1.24–1.64 | 0.23 / 0.30 |
| G | one-way | 0.91–1.01 | 1.32–1.42 | 0.86–1.05 | 1.08–1.39 | 0.26 / 0.43 |
| G | two-way | 0.90–0.99 | 1.30–1.41 | 0.95–1.05 | 1.23–1.40 | 0.28 / 0.43 |

The wave-height columns give the range of the ratio of computed to measured values over the measurement points.
"Offshore of the bar" and "trough shoreward of the bar" are x' < 0 and x' > 0 on the transect over the centre bar, and
"offshore of the channel" and "in the channel" are x' < 0 and x' > 0 on the transect through the centre of the channel.
The maximum mean water level is that on the transect over the centre bar.

- The wave height offshore of the bar is 0.8–1.2 times the measurement with both couplings. The maximum mean water level
  over the bar agrees with the measurement within 0.02 cm with one-way coupling except in test G (60 % of the
  measurement in test G), and is 0.65–1.0 times the measurement with two-way coupling. The lowering of the mean water
  level offshore of the bar (set-down) is 50–80 % of the measurement.
- In the trough shoreward of the bar, the wave height is estimated at 1.0–1.8 times the measurement (below 1.1 times only
  in test D with two-way coupling). The paper shows that the wave height in the trough is similar regardless of the test
  and correlates well with the total depth (the waves that broke over the bar go on breaking in the trough). Saturation
  breaking of regular waves does not break waves in the deepening trough, so the wave height after crossing the bar is
  nearly kept.
- In the channel, the wave height is estimated at 0.9–2.2 times the measurement, highest in test D with the strongest
  rip. In the measurements, the waves steepened against the rip break in the channel and become lower (the paper).
  Breaking of regular waves is determined only by the ratio of wave height to depth; waves do not break by their
  steepness.
- With two-way coupling, the waves offshore of the channel grow against the rip. The maximum wave height on the
  transect through the centre of the channel is 1.04–1.39 times the measured maximum (8.2 and 6.8 cm in test C;
  5.2 cm with one-way coupling). Its position is the same as measured in test C (x' = −0.3) and closer to shore than
  measured in the other tests (at the entrance of the channel, x' = −0.1 to 0.05, in tests B, E and G, against
  x' = −0.4 to −0.2 measured). In the measurements of test D, the wave height offshore of the channel peaks at
  x' = −0.9 and falls toward the channel; the computation does not represent this fall and gives 1.4–1.8 times the
  measurement at x' = −0.6 to −0.4.

### Cross-shore flux and alongshore flow

![Cross-shore flux](figs/flux.svg)

(a) Alongshore distribution just shoreward of the bar crest (x' = 0.08) in test B (Figure 10 of the paper). (b)–(f)
Cross-shore distributions over the centre bar (Figure 9 of the paper).

![Alongshore flow](figs/longshore.svg)

Cross-shore distributions of the alongshore velocity (Figure 18 of the paper). The line style is the transect (y' in the
legend).

- With one-way coupling, the onshore flux over the centre bar (the transects of Figure 9 of the paper) is 3–34 % of the
  measurement, and in test G its direction is reversed. The onshore flow gathers at both edges of the channel (in test B
  at x' = 0.08, around 100 cm²/s at the channel edges y' = 0.37 and 0.63, where the measurement is offshore at −22 to
  −21 cm²/s). The paper shows that the flow feeding the rip enters along nearly the whole length of the bar.
- With two-way coupling, the flux over the centre bar is 84 % of the measurement in test B on average over the
  measurement points, but its distribution peaks further offshore than measured (x' = −0.75, against −0.28). In tests
  C, D and G its time mean at the measurement points is offshore, and in E it is nearly zero.
- The alongshore flow toward the channel (feeder current), averaged over the measurement points, is 30–60 % of the
  measurement with one-way coupling and 50–80 % with two-way coupling (excluding test B, where the measured direction
  changes between transects). The maximum is about the same as measured in test C (11 cm/s measured, 11 cm/s with
  one-way coupling, 13 cm/s with two-way coupling) and slower than measured in D (21 cm/s measured, 10 cm/s with one-way
  coupling, 13 cm/s with two-way coupling).

### Sensitivity

![Sensitivity](figs/sensitivity.svg)

Test C, one-way coupling. (a)(b) Cross-shore distributions of wave height. (c) Rip velocity U_r.

- **Breaker index γ = 0.6**: the waves break earlier at the bar crest, and the wave height comes closer to the
  measurement, at 1.10–1.17 times in the trough and 1.16–1.29 times in the channel (1.41–1.50 and 1.41–1.66 times with
  γ = 0.78). U_r is 14.0 cm/s, nearly unchanged (the maximum at the neck of the channel drops from 31 to 27 cm/s and the
  jet spreads).
- **No horizontal mixing by breaking, roughness 0.014**: U_r is 13.7 and 13.5 cm/s (−3 % and −4 %).
- **5 cm grid**: the jet becomes narrower and stronger (maximum at the neck of the channel 34 cm/s, +8 %; width at half
  maximum 0.83 → 0.73 m), and U_r averaged over the three points across the channel drops to 12.0 cm/s (−15 %). The
  values on the 10 cm grid have not converged with respect to the grid.
- **Full width of the basin** (`C_1w_full`): the velocities differ from the half domain by 0.7 % rms in u and 1.2 % in v,
  the wave heights by less than 0.01 cm, and U_r is 14.1 cm/s in both channels. The effect of representing the centre
  line by a wall of the flow is negligible with one-way coupling.
- None of the settings brings U_r closer to the measurement (18.8 cm/s), and none changes the shortfall of the flux over
  the centre bar.

## What this model cannot represent and the limits of accuracy

- **Breaking of regular waves**: breaking of regular waves is only the saturation formula that caps the wave height at
  γh. The difference between plunging and spilling breakers, and the process by which waves that have started breaking
  go on breaking where the water is no longer shallow and decay to a stable height (the type of Dally et al.
  1985[^dal85]), are not represented. The wave height in the trough beyond the bar therefore comes out 1.0–1.8 times
  the measurement, and the distribution of the forcing in the trough is shifted. Breaking of the waves steepened against
  the rip in the channel is not represented either, so the wave height in the channel is overestimated by up to 2.2
  times the measurement. The paper shows that H_bar/h_c over the bar crest is as large as 0.93–2.83, and that the
  breaking of waves against a rip differs from breaking determined by an ordinary depth. The breaking wave height of
  irregular waves (`wf_wavetype = 1`) includes the wave steepness through the wavenumber, but irregular waves cannot be
  compared with the regular waves of this experiment.
- **Side wall and centre line**: a reflecting side returns all the waves that cross it in the mirrored direction. As the
  phases are not solved, the nodes and antinodes of the partial standing waves in front of the side wall are not
  represented. A wall of the flow is not the same as a line of symmetry: when a domain halved by symmetry couples waves
  and flow two-way, the velocities can differ from those of the whole domain by 10–20 % (test
  [test/wfreflect](../../../test/wfreflect/en/README.md)). In this example the difference from the full width is about
  1 % for test C with one-way coupling, but the full width with two-way coupling is not computed (it takes about 3 hours
  with one thread).
- **Waves in the channel**: two-way coupling represents the refraction and growth of waves by the rip with phase-averaged
  waves without diffraction.
- **Rip instability**: the paper attributes fluctuations of 5–10 cm/s (root mean square) with periods of 30–100 s of the
  velocity in the channel to rip current instability (Haller & Dalrymple 2001[^hd01]). The flow of one-way coupling
  becomes steady and does not fluctuate. The fluctuation with two-way coupling is 0.5–3.1 cm/s as the standard deviation
  of the 20 s values, smaller than measured.
- **Depth-averaged flow**: the current meters measure at 3 cm above the bed, while the computation is of depth-averaged
  flow. The undertow near the bed over the bar and the vertical structure of the rip are not represented.
- **Bathymetry and basin**: the bathymetry is an idealized shape chosen from the description in the paper, not surveyed
  values. The paper mentions a small alongshore difference in wave height caused by settlement of the concrete along the
  centre line of the basin, noise from the gaps between the wave paddles, and seiching of the basin. The computation
  sends uniform waves in from the offshore side and includes none of these. The computation covers only the area
  shoreward of x = 3 m, with long-wave radiation on the offshore side (in the basin the jet turns in front of the
  wavemaker). With a wall on the offshore side (`f_bc_w = 0`), U_r of test C with one-way coupling is only 3 % faster
  (a trial computation not included in the cases of this example).
- **Reading of the measured values**: the measured values are read from the figures of the paper and include reading
  errors of about the width of the lines in the figures (next section).

## Source of the measured values and terms of use

`data_haller2002/measured.csv` holds the measured values drawn in Figures 9, 10 and 13–18 of the paper (331 points), read
as numbers by `extract_figs.py`. It does not contain the figures or text of the paper. The values of Table 1 are copied
into `TESTS` in `make_init.py`.

- **How they are read**: the graphs of the figures are in the PDF of the paper as vector graphics. `pdftocairo -svg`
  turns the pages into SVG, the coordinates of the centres of the circles (Figures 10 and 13–17) and of the vertices of
  the polylines joining the measurement points (Figures 9 and 18) are extracted, and they are converted to values by a
  linear fit of the tick values to the positions of the frame and tick lines of each figure. They are not read by hand.
  A guide to the reading error (0.25 pt of the scale) is in the columns `coord_err` and `value_err` of the CSV.
- **Reproduction**: obtain the PDF of the paper from the publisher and run `python3 extract_figs.py <PDF of the paper>`
  to produce the same CSV (requires `pdftocairo` from poppler-utils).
- **Original data**: according to the paper, the full data of the experiment are made available by the Center for
  Applied Coastal Research (data report: Haller et al. 2000[^hal00]). This example holds only the time-averaged values
  read from the figures of the paper.
- **Terms of use**: when reusing the values, cite Haller et al. (2002) as the source.

## References

[^hal02]: Haller, M. C., R. A. Dalrymple and I. A. Svendsen (2002): Experimental study of nearshore dynamics on a barred beach with rip channels. *Journal of Geophysical Research*, 107(C6), 3061. doi:10.1029/2001JC000955 (method and conditions of the experiment, Table 1, and the measured values of Figures 3, 9, 10 and 13–18)
[^hal00]: Haller, M. C., R. A. Dalrymple and I. A. Svendsen (2000): Experiments on rip currents and nearshore circulation: Data report. Research Report CACR-00-04, Center for Applied Coastal Research, University of Delaware. (not used directly in this example)
[^hd01]: Haller, M. C. and R. A. Dalrymple (2001): Rip current instabilities. *Journal of Fluid Mechanics*, 433, 161–192.
[^dal85]: Dally, W. R., R. G. Dean and R. A. Dalrymple (1985): Wave height variation across beaches of arbitrary profile. *Journal of Geophysical Research*, 90, 11917–11927. (breaking decay of broken waves toward a stable wave height)

## Related documents

- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) (regular waves `wf_wavetype`, wave forcing `wf_flow`,
  change of waves by currents `f_wf_current`, background viscosity)
- [Coastal wave field explained](../../../docs/en/users_guide/wavefield_models.md) (sources of the formulas and defaults)
- Examples [rip_current](../../rip_current/en/README.md) (rips in a channel of a longshore bar and on a wavy shoreline
  at field scale) and [longshore_lab](../../longshore_lab/en/README.md) (large-basin experiments on longshore currents driven by
  oblique waves)
- Tests [test/wfcurrent](../../../test/wfcurrent/en/README.md) (setup, longshore current, return flow) and
  [test/wfdoppler](../../../test/wfdoppler/en/README.md) (change of waves by currents)
