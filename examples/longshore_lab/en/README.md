# longshore_lab — Longshore currents driven by oblique waves, compared with experiments in a large basin (Hamilton and Ebersole 2001)

English mirror of [examples/longshore_lab/README.md](../README.md).

When waves approach a coast obliquely and break, they drive a flow along the shore, the longshore current: the alongshore part of the
momentum that the breaking waves lose pushes the water. The longshore current is one of the main flows that carry sand along a coast.

This example solves the waves with the coastal wave field of ENCflow (`fn_wavefield`), drives the shallow-water flow with the force of
those waves (`wf_flow = 2`), and compares the cross-shore distributions of the longshore current, wave height and mean water level with
experiments in a large basin of the U.S. Army Corps of Engineers[^ham01]. In the experiments, 20 pumps joined the two ends of the beach and
made a longshore current that was uniform alongshore, as on a long coast. The computation is made in two ways.

- **Beach strip**: a beach that is uniform alongshore and goes on without end. Only 4 cells are computed alongshore, between lateral Neumann
  sides. This is the usual set-up for a straight coast.
- **Whole basin**: the beach, 31 m long, together with the walls at its two ends, the baffles between the wavemakers and the flow of the 20 pumps.

**Summary of the results**:

- **The wave height and the mean water level agree broadly in both computations.** With irregular waves (test 8E) the wave height differs by at most
  1.4 cm, 6 % of the offshore wave height. With regular waves (test 6N) the growth of the waves just before they break is not represented, and the wave
  height there is up to 17 % too low.
- **In the computation of the whole basin, the flow rate of the longshore current in the surf zone is only 4 % (8E) and 8 % (6N) smaller than
  measured.** The velocity is 0.82–0.92 times the measured one in 8E and 0.89–1.06 times in 6N. The computation also reproduces the reversal of the
  current offshore. The pump settings, however, were chosen in the experiment to match the measured current, and the computation is given those
  settings, so part of this agreement is to be expected. With the same pumped flow but no waves, the velocity falls to 0.66 times (8E) and 0.67 times (6N)
  the measured one on average.
- **The flow in the basin changes greatly with details such as the baffles between the wavemakers.** Computed without the baffles, the water that turns
  offshore returns upstream along the wavemakers, and the flow rate in the surf zone becomes 1.2 times the measured one in 8E, 1.5 times in 6D, with
  too little pumping, and 2.3 times in the test without pumping.
- **Computed as a beach without end (the beach strip), the longshore current is stronger than measured and spreads farther offshore.** In 8E the maximum
  velocity is 1.03 times the measured one, but it lies more than 2 m farther offshore, and at the offshore edge of the surf zone (x = 13.9 m) the velocity
  is 2.4 times the measured one.
- **The two computations differ because the beach of the basin is short: the current reaches the downstream end before it balances the force of the
  waves.** In the whole-basin computation, bed friction takes up only 55–69 % of the force of the waves; a slight slope of the water surface (less than
  1 mm over 12 m) and the acceleration of the flow take up the rest. The distance the current travels before it comes close to that balance is estimated
  at 60–160 m except close to the shore, longer than the 31 m of the beach.
- **In the tests with other pump settings, the current in the surf zone strengthens with the pumped flow as measured, but the flow at which it becomes uniform
  alongshore differs.** With regular waves it is uniform at 465 L/s (6N) in the experiment and at 685 L/s (6J) in the computation, because the computed
  current is stronger than the measured one. Without pumping, the circulation through the offshore part of the basin is only 0.6 times the measured one.
- **The effect of the roughness differs greatly between the two computations.** Changing it from 0.012 to 0.010 or 0.014 changes the longshore current by
  about 20 % in the beach strip. In the whole basin the velocity changes mainly near the shore (by 10 % on average in the surf zone), and the flow rate in the
  surf zone changes by only 2 %. A roughness calibrated to an experiment in a basin therefore depends on the pump settings.

**Contents**

- [The experiment](#the-experiment)
- [Set-up of the computation](#set-up-of-the-computation)
- [How to run](#how-to-run)
- [Results](#results)
- [Sensitivity](#sensitivity)
- [What this model cannot represent and the limits of accuracy](#what-this-model-cannot-represent-and-the-limits-of-accuracy)
- [Source of the measured values and terms of use](#source-of-the-measured-values-and-terms-of-use)
- [Related documents](#related-documents)

## The experiment

The main points from the paper[^ham01] and from a report on the same experiments[^tr0122]. The coordinates are those of the paper: x is the
distance offshore from the top of the concrete beach, and y the distance upstream from the downstream end of the basin. The longshore current
flows in the direction of decreasing y. This direction is called downstream here, and velocities are positive in it.

- **Basin**: a plan basin 30 m cross-shore × 50 m alongshore × 1.4 m deep. The beach is a fixed concrete bed, 31 m alongshore × 21 m
  cross-shore, with a slope of 1/30 (1/18 at the toe). The water in front of the wavemakers is 0.667 m deep.
- **Waves**: four wavemakers (7.62 m wide each) generate long-crested waves at 10° to the shore normal. The period is 2.5 s. Between the wavemakers,
  baffles extend a little more than 2 m toward the shore along the direction of the waves; they keep the ends of the boards from disturbing the waves.
- **Channels and pumps at the two ends**: at each end of the beach there is a wave guide set along the direction of the waves, and the longshore
  current passes through the gap below it. At the downstream end, 20 channels 0.75 m wide (x = 3–18 m) take in the flow, and 20 pumps return it
  outside the basin to the channel at the same position at the upstream end. The flow rate of each channel can be changed.
- **How the flow rates of the pumps were chosen**: with too little pumping, the longshore current returns upstream through the offshore part of
  the basin and does not become the flow of a long coast. The authors changed the 20 flow rates again and again to match the longshore current
  they measured (15 tests with regular waves, 5 with irregular waves). Tests 6N and 8E are the settings with a small return flow offshore and
  the best uniformity alongshore.
- **Measurements**: a bridge with 10 wave gauges and 10 velocimeters (ADV) is moved in turn to transects every 4 m from y = 15 to 39 m
  (Y15–Y39). From 10 minutes after the start of the waves, each transect is measured for 500 s. The velocimeters are at 1/3 of the depth above
  the bed (the velocity is almost uniform over the depth). The tables of the paper give the values at the most uniform transects, Y19, Y23, Y27
  and Y31, and their mean.
- **Scatter of the measurements**: the mean longshore current varies by only 0.002 m/s in time and 0.0015 m/s between repeated runs (standard
  deviations). The mean water level varies alongshore by ±1.5 mm, and the height of the regular waves by ±8 % near the breaker point.

Table 1. Tests computed in this example. The flow rates are those at transect Y27, and Q_s = Q_p + Q_r.

| Test | Waves | Wave height in front of the wavemakers (m) | Pumped flow rate Q_p (L/s) | Flow rate in the surf zone Q_s (L/s) | Return flow offshore Q_r (L/s) | Pump setting |
|---|---|---|---|---|---|---|
| 8E | irregular | 0.225 (significant wave height) | 478 | 545 | 67 | matched to the longshore current |
| 6N | regular | 0.182 | 465 | 505 | 40 | matched to the longshore current |
| 6D | regular | 0.182 | 280 | 362 | 83 | 40 % less than 6N |
| 6J | regular | 0.182 | 682 | 785 | 102 | 47 % more than 6N |
| 2 | regular | 0.182 | 0 | 268 | 268 | no pumping |

The authors regard the flows of 6N and 8E, with the pumps matched, as the longshore current of a beach that goes on without end. They also
write that the return flow offshore hardly increases when the total pumped flow rate differs by about 20 %.

## Set-up of the computation

![Plan and section of the basin and the pump settings](figs/setup.svg)

**Figure 1:** (a) Plan of the basin. The orange frame is the domain of the whole-basin computation and the blue frame that of the beach strip
(its position alongshore does not matter). The four thick lines offshore are the wavemakers, and the three short orange lines the baffles between them.
The four transects drawn as solid lines are compared with the measurements. The dashed lines are the wave guides, which the computation
represents by walls normal to the shore along the orange frame. (b) Cross-shore section and the gauges of test 8E. Vertical lines mark where the
wave height was measured, circles where the velocity was measured (1/3 of the depth above the bed). (c) Velocity settings of the pumps in the
20 channels (read from figures of the report).

- **Bed**: the formulas of Appendix A of the paper: the still-water depth is x/30 − 0.1 for x = 3–18 m, x/18 − 0.5 for 18–21 m, and 0.667 m
  offshore of 21 m. The grid of 25 cm covers the basin from the wavemakers (x = 23.25 m) to the top of the beach.
- **Beach strip**: 93 cells cross-shore × 4 alongshore. The two sides that cross the shore are lateral Neumann for both the waves and the flow
  (the same beach continues outside). The offshore side is the incident side of the wave field and long-wave radiation for the flow.
- **Whole basin**: 93 cells cross-shore × 124 alongshore (y = 11.5–42.5 m). The offshore side (the wavemakers) and both ends are walls for the
  flow. The wave guides are at 10° to the shore normal, but they are represented by walls normal to the shore, placed where the guides are at
  x = 8.5 m, where the longshore current is fast. The waves enter from the offshore side, and both ends are lateral Neumann for them.
- **Baffles between the wavemakers**: the three baffles are included with the seawall option (`fn_seawall`, `fn_seaside`), as walls normal to the
  shore and without thickness on the edges between cells ([geographic information](../../../docs/en/users_guide/geoinfo.md#seawall)). Their positions
  (y = 21.75, 29.5 and 37.25 m, from x = 21 m to the wavemakers) were read from Figure 56 of the report. The wave field does not see seawalls, so
  the walls stop only the flow. The baffles of the experiment run along the direction of the waves and do not block them either.
- **Flow of the pumps**: for each of the 20 channels, a segment inflow in the row of cells at the upstream end and a negative internal source
  (extraction) in the row at the downstream end are given the same flow rate: the velocity in Figure 1 (c) × the width 0.75 m × the still-water
  depth (the total agrees with the flow rate in the report within 2 %).
- **Wave field**: a single direction (zero directional spreading). The irregular waves have a significant wave height of 0.225 m and a
  representative period of 2.27 s (peak period 2.5 s ÷ 1.1), with the breaking formula of Baldock et al. (the default). The regular waves have
  a height of 0.182 m and a period of 2.5 s, with breaking that keeps the wave height below γh (γ = 0.78). The smallest depth in which waves are
  computed is 1 cm (the default 0.1 m is too deep for a basin).
- **Direction bins**: 240 (1.5° each). With waves of a single direction and the default of 40 bins, refraction lags behind, and an alongshore
  force that does not exist appears where the waves do not break. In the test with regular waves it amounts to 11 % of the whole force in the
  surf zone (2.4 % with 240 bins).
- **Flow**: the force of the waves, the Stokes transport and the wave–current bed friction (`wf_flow = 2`), with the roller. The horizontal
  mixing is that by breaking, `wf_break_visc = 1` (the same strength as the default of XBeach), and a zero-equation eddy viscosity
  (`f_diffusion_term = 2`). Because the flow runs along a uniform slope, `f_opening_dynamic` is set to 2 (the default 3 gives a somewhat weaker
  longshore current; [Sensitivity](#sensitivity)).
- **Roughness**: Manning's n = 0.012, chosen from the tabulated values for smoothly finished concrete[^chow59] (0.011–0.014 in pipes, 0.011–0.015
  in trowel-finished channels). It was not fitted to the longshore current. The friction coefficient c_f = g n²/h^(1/3) is 0.0030–0.0019 for
  depths of 0.1–0.4 m.
- **Time**: the beach strip is run for 3600 s, until the flow offshore is steady, and its last values are used. The whole basin is run to
  1200 s, and the mean over 600–1200 s is used, starting 10 minutes after the start of the waves as in the experiments.

Table 2. The cases (35). `param.txt` (test 8E, beach strip) is the annotated template; `make_init.py` writes the other `param_<case>.txt` by
replacing lines of it.

| Case | Computation | Setting changed |
|---|---|---|
| `8E`, `6N` | beach strip | — |
| `8E_basin`, `6N_basin`, `6D_basin`, `6J_basin`, `2_basin` | whole basin | — |
| `*_basin_nobaffle` | whole basin (the five tests) | no baffles between the wavemakers (`fn_seawall` and `fn_seaside` left empty) |
| `*_basin_nowave` | whole basin (8E, 6N) | no waves (`fn_wavefield` left empty); a control with only the flow of the pumps |
| `*_n010`, `*_n014` | beach strip (8E, 6N), whole basin (8E) | roughness 0.010, 0.014 |
| `*_mix0` | beach strip (8E, 6N) | no mixing by breaking (`wf_break_visc = 0`) |
| `*_beta05` | beach strip (8E, 6N) | roller dissipation coefficient 0.05 (default 0.1; the roller lasts closer to the shore) |
| `8E_noroller` | beach strip | no roller |
| `8E_jb07` | beach strip | breaking formula of Janssen & Battjes (`wf_break = 2`) |
| `8E_flow1` | beach strip | force of the waves only (`wf_flow = 1`; no Stokes transport and no friction enhanced by the waves) |
| `*_dyn3` | beach strip (8E, 6N) | `f_opening_dynamic = 3` (default) |
| `*_nt40` | beach strip (8E, 6N) | 40 direction bins (default) |
| `*_dx125` | beach strip (8E, 6N) | grid of 12.5 cm |
| `*_noadv` | beach strip (8E, 6N) | no advection term (`f_govequation = 1`), to see the size of the numerical diffusion of the grid |

**How the results are compared with the measurements**

- **Longshore current V**: with `wf_flow = 2` the velocity in the output is that of the mass transport of the water (Lagrangian mean). A
  velocimeter measures the mean at a fixed point, so the value with the speed of the Stokes transport, Wsy, subtracted (Eulerian mean) is compared.
- **Transects**: the measurement is the mean of Y19, Y23, Y27 and Y31. The whole-basin computation is averaged over the same four transects.
- **Ratio of the velocities in the surf zone**: the range of the computed value divided by the measured one at the five points with x < 11 m. The value
  called "on average" is the ratio of the velocities averaged over the five points.
- **Mean water level**: the offshore side of the beach strip is open, so its reference level differs from that of the basin. The computed level is
  shifted as a whole to match the measurement at x = 18 m (the whole-basin computation is not shifted).

## How to run

```bash
cd examples/longshore_lab
make                       # links, bed, baffles and the settings of all cases (make_init.py)
make run_beach             # the 21 cases of the beach strip (about 1.5 hours on one thread)
make run                   # all 35 cases (about 11 hours on one thread)
python3 plot_results.py en # figures in en/figs/ and tables (without the argument, the Japanese figures in figs/)
```

A single case is run with `./encflow param.txt` (test 8E, beach strip; about 2.5 minutes on one thread) or `./encflow param_8E_basin.txt` (test
8E, whole basin; about 40 minutes on one thread).

## Results

The values are those of the tables printed by `python3 plot_results.py`. No setting was changed to match the measurements.

### Cross-shore distributions of the longshore current, wave height and mean water level

![Cross-shore distributions of the longshore current, wave height and mean water level](figs/profiles.svg)

**Figure 2:** Cross-shore distributions of the longshore current V (top), wave height H (middle) and mean water level η (bottom). Test 8E on the
left, 6N on the right. Circles are the measurements (mean of the four transects; the vertical lines show the range among the transects; open
circles were read from a figure or measured at one transect only), blue is the beach strip and orange the whole basin. The broken orange line is the
control without waves (only the flow of the pumps).

Table 3. Longshore current V (m/s, positive downstream). "—" marks points without a measurement.

| x (m) | Still-water depth (m) | 8E measured | 8E beach strip | 8E whole basin | 6N measured | 6N beach strip | 6N whole basin |
|---|---|---|---|---|---|---|---|
| 4.12 | 0.037 | 0.194 | 0.207 | 0.177 | 0.281 | 0.293 | 0.259 |
| 5.72 | 0.091 | 0.313 | 0.290 | 0.255 | 0.403 | 0.406 | 0.361 |
| 7.12 | 0.137 | 0.337 | 0.325 | 0.279 | 0.424 | 0.469 | 0.405 |
| 8.62 | 0.187 | 0.304 | 0.345 | 0.276 | 0.373 | 0.492 | 0.396 |
| 10.12 | 0.237 | 0.270 | 0.346 | 0.248 | 0.310 | 0.469 | 0.330 |
| 11.52 | 0.284 | 0.227 | 0.334 | 0.207 | 0.160 | 0.328 | 0.226 |
| 13.12 | 0.337 | — | 0.310 | 0.150 | 0.071 | −0.007 | −0.014 |
| 13.88 | 0.363 | 0.124 | 0.297 | 0.121 | — | −0.013 | −0.015 |
| 14.62 | 0.387 | — | 0.283 | 0.094 | 0.022 | −0.017 | −0.016 |
| 15.62 | 0.421 | — | 0.264 | 0.059 | −0.007 | −0.021 | −0.016 |
| 16.12 | 0.437 | 0.023 | 0.254 | 0.043 | — | −0.021 | −0.016 |
| 18.62 | 0.534 | — | 0.210 | −0.021 | −0.024 | −0.038 | −0.017 |
| 19.95 | 0.608 | −0.077 | 0.191 | −0.035 | — | −0.047 | −0.011 |

- **Velocity in the surf zone (x < 11 m)**: the whole-basin computation gives 0.82–0.92 times the measurement in 8E (0.87 on average) and 0.89–1.06
  times in 6N (0.98 on average). The beach strip gives 0.93–1.28 times in 8E (1.07 on average) and 1.01–1.51 times in 6N (1.19 on average).
- **Position of the maximum**: measured at x = 7.1 m (still-water depth 14 cm) in both tests. All computations put it farther offshore: at x = 7.6 m
  in the whole basin (both tests), and at 9.4 m (8E) and 8.6 m (6N) in the beach strip.
- **Seaward of the surf zone in 8E**: the measured current weakens quickly offshore of x = 11.5 m and reverses at about x = 17 m. In the
  whole-basin computation, too, it weakens to 0.121 m/s at x = 13.9 m (0.124 m/s measured) and reverses at about x = 18 m. The flow there, however, is
  set by the pumps, so this agreement does not support the computation of the waves ("Flow in the basin" below). In the beach strip the current spreads
  far offshore: 2.4 times the measurement at x = 13.9 m and 11 times at 16.1 m.
- **Seaward of the breaker point in 6N**: here it is the computed current that vanishes sooner. The measured one is still 0.071 m/s at x = 13.1 m and
  continues to about x = 15 m. In both the beach strip and the whole basin it is almost zero just offshore of the breaker point (x = 11.5 m).
- **Wave height**: in 8E the difference is 0.6 cm rms and +1.4 cm at most (x = 7.1 m). In 6N the measured waves grow to 25.4 cm at x = 11.5 m,
  just before they break, but the computed height there is 21.2 cm. Breaking is represented only by "the wave height does not exceed γh", and the
  growth of the waves into high, steep crests before they break (nonlinear shoaling) is not represented.
- **Mean water level**: the shape, with a fall seaward of the surf zone and a rise at the shore, agrees. The largest difference is 3.5 mm
  in the beach strip and 3.8 mm in the whole basin in 8E, and 6.5 mm and 7.7 mm in 6N (the latter at x = 4.1 m, closest to the shore). Most of the
  difference in 6N arises before the waves break. From x = 18 m to 11.5 m the computed level falls by 5 mm, but the measured one does not (+1 mm). The
  formula of linear wave theory ([test/wfcurrent](../../../test/wfcurrent/en/README.md)) gives a fall of 9 mm even with the measured wave heights; the
  likely reason is that this theory does not fit the high, steep waves just before breaking. The rise from there toward the shore (to x = 5.7 m) is
  30 mm in the measurements, 32 mm in the beach strip and 34 mm in the whole basin.

### Flow in the basin

![Flow in the whole-basin computations](figs/flow.webp)

**Figure 3:** Mean flow over 600–1200 s in the whole-basin computations (velocity of the mass transport of the water). From the left: test 2 without
pumping, test 6N and test 8E. Decreasing y (down in the figure) is downstream. The dashed lines are the four transects compared with the
measurements, and the three short lines at the right edge are the baffles between the wavemakers.

In test 2, without pumping, the water that flows downstream in the surf zone turns offshore at the downstream end and returns upstream, and a large
circulation forms. The baffle farthest downstream (y = 21.75 m) turns the returning water toward the shore, and upstream of it the water flows just
offshore of the breaker point. In 6N and 8E, where the pumps recirculate the flow, the current becomes nearly uniform alongshore and the return flow
offshore is weak. The computations differ from the measurements in two ways.

- **In 8E the return flow offshore is too weak.** The upstream-directed flow rate at transect Y27 is 78 L/s, 0.6 times the value from the
  velocimeters (135 L/s).
- **In 6N the current in the surf zone keeps growing downstream.** The flow rate from the shore to x = 14.6 m increases by 8 %, from 444 to 478 L/s,
  over the 12 m from Y31 (upstream) to Y19 (downstream). The measured velocities (table of the paper) integrated over the same range give 501–515 L/s at
  all four transects. In the computation about 80 L/s, which the pumps do not take in, runs offshore along the wall at the downstream end and
  returns slowly to the surf zone. In 8E the increase is 2 %.

One of the authors' criteria for choosing the pump settings is that the flow rate in the surf zone increases downstream when the pumping is too weak and
decreases when it is too strong. By this criterion the pump setting of 6N is too weak for the computed beach, which is consistent with the longshore
current of the beach strip being stronger than measured.

**In the control without waves, with the same pumped flow** (`8E_basin_nowave`, `6N_basin_nowave`; broken lines in Figure 2), the
velocity in the surf zone falls to 0.40–0.86 times the measured one in 8E (0.66 on average) and 0.36–0.95 times in 6N (0.67 on average). The shortfall is larger
closer to the shore. About 70 % of the velocity computed with waves remains without them. In the computation of the whole basin the pumped flow thus sets
much of the velocity, and the force of the waves matters mainly near the shore. At x = 11.5–13.9 m in 8E the velocity is 0.9–1.1 times the measured one
even without waves, so the agreement there does not support the computation of the waves. Offshore of the breaker point in 6N (x = 13.1 m) a flow of
0.124 m/s, more than measured (0.071 m/s), remains without waves and vanishes with them: with waves, the current of the surf zone, which strengthens
downstream, draws in the water offshore of it near the upstream end (34 L/s between y = 36 and 42.5 m).

### What balances the force of the waves

Table 4. Momentum budget in the downstream direction (from the shore to x = 18 m, per metre alongshore, N/m). For the whole basin it is the mean over
the 12 m from Y19 to Y31. The last column is the difference in water level over 12 m that corresponds to the slope term; positive means higher
downstream (the slope pushes the flow back).

| Case | Force of the waves | = bed friction | + water-surface slope | + acceleration of the flow | + rest | Level difference over 12 m (mm) |
|---|---|---|---|---|---|---|
| 8E strip | 4.56 | 4.34 (95 %) | 0.00 | 0.08 | 0.15 | — |
| 6N strip | 6.23 | 5.94 (95 %) | 0.00 | −0.01 | 0.29 | — |
| 8E whole basin | 4.55 | 2.49 (55 %) | 1.71 | 0.12 | 0.22 | 0.54 |
| 6N whole basin | 6.25 | 4.33 (69 %) | −0.07 | 1.56 | 0.43 | −0.02 |

In the beach strip, bed friction takes up almost all of the force of the waves: on a beach without end there is nothing else to balance it. In the
whole basin, friction takes up 55 % (8E) and 69 % (6N). In 8E most of the rest is the push of the water surface, which is higher downstream, against the
flow; in 6N most of it is spent on speeding up the flow downstream (acceleration). The slope amounts to less than 1 mm over 12 m, but it matters because
it pushes all the water between the shore and x = 18 m: a slope of 1 mm over 12 m gives a force of 3.2 N/m, which is 50–70 % of the force of the waves.

The distance the flow travels before friction alone balances the force can be estimated as V h/(c_f U), where U is the speed of the current and the
orbital velocity of the waves combined (derivation in the
[explanation](../../../docs/en/users_guide/wavefield_models.md#67-time-and-distance-for-a-longshore-current-to-balance-the-wave-force)). With the values
of the beach strip it is 27–30 m at x = 5.7 m, 60 m at 8.6 m, 70–100 m at 11.5 m and 160 m at 16.1 m (8E). Except close to the shore this is longer than
the 31 m of the beach, so the velocity in the basin is not set by the balance of wave force and friction alone: it inherits the flow that enters at the
upstream end, that is, the pump settings.

**Whether the same happened in the experiment cannot be decided from the measurements alone.** The friction obtained from the measured velocity with the
friction formula of this example (n = 0.012) is 60 % (8E) and 65 % (6N) of the force of the waves, about the same as in the whole-basin computation. The
force spent on accelerating the flow, on the other hand, is estimated from the velocities at the four transects as 0.1 ± 0.7 N/m (8E) and 0.8 ± 0.6 N/m
(6N) (slope of a fitted line and its standard error), which is not enough to fill the remaining 40 % or so (1.8 and 2.1 N/m). The rest can be explained
by either of the following (values with the acceleration taken as zero).

- A slope of the water surface of 0.6–0.7 mm over 12 m (0.54 mm in the whole-basin computation of 8E). The measured mean water level scatters by
  ±1.5 mm alongshore, so the measurements cannot confirm it (the paper[^ham01] concludes that the mean water level has no measurable alongshore slope in
  this reach).
- A friction coefficient 1.5–1.7 times larger. A report that computed the same two tests with a model of alongshore-uniform flow (NMLong-CW)[^tr0222]
  fitted the friction coefficient to the measurements and obtained 0.005, about twice the value in the surf zone in this example (0.0019–0.0030).

Stronger friction does not correct the shape of the distribution. In the computations of that report, too, the offshore tail decreases more gently than
measured, and in test 6N, with regular waves, the maximum lies offshore of the measured one and the wave height just before breaking is lower than
measured. All of these are also seen in the beach strip of this example.

### Tests with different pump settings

![Tests with different pump settings](figs/pumps.svg)

**Figure 4:** (a) Flow rate in the surf zone Q_s and return flow offshore Q_r = Q_s − Q_p at transect Y27. Circles are the measurements (15 tests with
regular waves), squares the computations (tests 2, 6D, 6N and 6J) and diamonds Q_s computed without the baffles between the wavemakers. (b)–(d) Longshore
current at transect Y27 in tests 6D (too little pumping), 6N (the chosen setting) and 6J (too much pumping). Circles are the measurements, orange is the
whole-basin computation, green the computation without the baffles, and dashed lines are the pump settings.

Table 5. Flow rates at transect Y27 (L/s) and the point x_0 where the current reverses (m). Q_s is the flow rate from the shore to x_0; the computed
Q_r is Q_s less the pumped flow given to the computation (0, 284, 464, 685 and 479 L/s).

| Test | Q_p measured | Q_s measured | Q_r measured | Q_s computed | Q_r computed | x_0 computed | Q_s computed without baffles | Q_r without baffles | x_0 without baffles |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 0 | 268 | 268 | 159 | 159 | 10.9 | 612 | 612 | 17.6 |
| 6D | 280 | 362 | 83 | 339 | 55 | 11.9 | 550 | 266 | 18.4 |
| 6N | 465 | 505 | 40 | 463 | −1 | 12.4 | 465 | 1 | 12.6 |
| 6J | 682 | 785 | 102 | 652 | −33 | 19.4 | 649 | −36 | 17.4 |
| 8E | 478 | 545 | 67 | 522 | 43 | 17.6 | 663 | 184 | 19.1 |

- **The response to the pumped flow is close to the measured one.** The flow rate Q_s in the surf zone at transect Y27 is, for 6D, 6N and 6J in this order,
  362, 505 and 785 L/s in the measurements and 339, 463 and 652 L/s in the computation (0.94, 0.92 and 0.83 times the measured value). For x < 11 m the
  velocity is 0.76–1.03 times the measured one in 6D and 0.91–0.97 times in 6J.
- **The pumped flow at which the current becomes uniform alongshore differs.** In the experiment the flow rate in the surf zone is uniform alongshore with
  the setting of 6N (465 L/s); in the computation it is uniform with the larger pumped flow of 6J (685 L/s). From Y31 to Y19 the flow rate between the
  shore and x = 14.6 m increases by 8 % in 6N and does not change in 6J. The flow rate of the beach strip (640 L/s, or 701 L/s with the 61 L/s carried by
  the waves) is also close to the pumped flow of 6J. With the settings of this example, the longshore current computed for regular waves is thus about 1.3
  times the measured one (505 L/s) in terms of flow rate.
- **In 6D, with too little pumping, the return flow offshore lies closer to the shore than measured.** The current reverses at about x = 12 m in both the
  measurement and the computation, but the return flow is strongest at x = 16.1 m (0.09 m/s) in the measurement and at 12.4 m (0.11 m/s) in the
  computation.
- **Without pumping (test 2) the circulation is weaker than measured.** The computed Q_s is 159 L/s, 0.6 times the measured one (268 L/s). In the
  computation much of the returning water joins the current of the surf zone before it reaches transect Y27, so the flow rate in the surf zone grows
  downstream, from 139 L/s at transect Y35 to 384 L/s at Y19. The report[^tr0122], too, describes the longshore current of test 2 as very nonuniform
  alongshore in both magnitude and distribution. In this test the flow rate at a single transect depends strongly on where the flow turns.
- **The baffles between the wavemakers set the path of the return flow.** Without them the return flow gathers along the wavemakers, and Q_s in the surf
  zone increases to 612 L/s in test 2 (2.3 times the measured one), 550 L/s in 6D (1.5 times) and 663 L/s in 8E (1.2 times). In 6N, where the return flow
  offshore is weak, it hardly changes (463 and 465 L/s).
- **Q_r of 6J is negative in the computation** (102 L/s in the measurements). Q_s is obtained from the Eulerian mean velocity, as with the velocimeters, so it
  does not include the water carried by the waves (Stokes transport; 61 L/s with regular waves and 39 L/s in 8E). With it added, Q_r of 6J is 28 L/s.

## Sensitivity

![Distribution of the longshore current with other settings](figs/sensitivity.svg)

**Figure 5:** Differences in the longshore current of test 8E caused by the settings. (a) Roughness in the beach strip, (b) horizontal mixing and roller
in the beach strip, (c) numerical settings in the beach strip, (d) roughness and baffles in the whole basin. Circles are the measurements.

Table 6. Longshore current of the cases with other settings (test 8E; the measured maximum is 0.337 m/s at x = 7.1 m, and the two points offshore are 0.124
and 0.023 m/s).

| Case | Setting changed | Maximum velocity (m/s) and its position x (m) | Ratio to the measurement for x < 11 m (mean) | Velocity at x = 13.9 m (m/s) | Velocity at 16.1 m (m/s) |
|---|---|---|---|---|---|
| `8E` | beach strip (base) | 0.347 (x = 9.4) | 0.93–1.28 (1.07) | 0.297 | 0.254 |
| `8E_n010` | strip, roughness 0.010 | 0.427 (x = 9.4) | 1.16–1.58 (1.33) | 0.372 | 0.326 |
| `8E_n014` | strip, roughness 0.014 | 0.288 (x = 9.4) | 0.75–1.06 (0.87) | 0.241 | 0.202 |
| `8E_mix0` | strip, no breaking-induced mixing | 0.382 (x = 10.1) | 0.95–1.42 (1.12) | 0.316 | 0.208 |
| `8E_beta05` | strip, roller dissipation coefficient 0.05 | 0.348 (x = 8.4) | 1.01–1.25 (1.12) | 0.267 | 0.221 |
| `8E_noroller` | strip, no roller | 0.338 (x = 10.9) | 0.82–1.24 (0.97) | 0.319 | 0.289 |
| `8E_jb07` | strip, breaking formula of Janssen & Battjes | 0.351 (x = 9.1) | 0.94–1.29 (1.08) | 0.291 | 0.245 |
| `8E_flow1` | strip, wave force only (`wf_flow = 1`) | 0.400 (x = 9.6) | 1.08–1.48 (1.24) | 0.350 | 0.306 |
| `8E_dyn3` | strip, `f_opening_dynamic = 3` | 0.343 (x = 9.6) | 0.90–1.27 (1.04) | 0.294 | 0.251 |
| `8E_nt40` | strip, 40 direction bins | 0.353 (x = 8.6) | 1.01–1.28 (1.13) | 0.280 | 0.231 |
| `8E_dx125` | strip, 12.5 cm grid | 0.352 (x = 9.4) | 0.92–1.30 (1.07) | 0.299 | 0.254 |
| `8E_noadv` | strip, no advection term | 0.353 (x = 9.6) | 0.92–1.30 (1.06) | 0.301 | 0.257 |
| `8E_basin` | whole basin (base) | 0.281 (x = 7.6) | 0.82–0.92 (0.87) | 0.121 | 0.043 |
| `8E_basin_nobaffle` | whole basin, no baffles | 0.301 (x = 7.9) | 0.87–1.01 (0.94) | 0.159 | 0.091 |
| `8E_basin_n010` | whole basin, roughness 0.010 | 0.306 (x = 7.1) | 0.91–1.10 (0.96) | 0.117 | 0.036 |
| `8E_basin_n014` | whole basin, roughness 0.014 | 0.257 (x = 8.1) | 0.71–0.88 (0.78) | 0.126 | 0.051 |
| `8E_basin_nowave` | whole basin, no waves (pumped flow only) | 0.242 (x = 8.9) | 0.40–0.86 (0.66) | 0.132 | 0.049 |

- **Roughness**: in the beach strip the velocity increases by 20–30 % with 0.010 and decreases by about 20 % with 0.014 at all depths (the mean ratio to
  the measurements in the surf zone is 1.33 and 0.87). In the whole basin the velocity in the surf zone changes by 10 % on average (the same ratio is 0.96
  and 0.78). It changes mainly near the shore (+21 % and −18 % at x = 4.1 m, +3 % and −5 % at 10.1 m) and by 3–4 % the other way at x = 13.9 m, and the
  flow rate at transect Y27 changes by only 2 %. The pumps almost fix the flow rate, and the current reaches the downstream end before it balances the
  force of the waves.
- **Horizontal mixing by breaking**: without it, the maximum velocity is 10 % larger and shifts offshore to x = 10.1 m. The mixing smooths the peak of
  the velocity and spreads it both toward the shore and offshore. Without it the current offshore of x = 19 m vanishes, but the velocity at x = 13.9 m is even
  larger (0.32 m/s).
- **Roller**: without it, the maximum shifts offshore to x = 10.9 m and the velocity near the shore falls below the measurements. The roller moves the
  place where the momentum lost by breaking is handed to the water toward the shore. With a dissipation coefficient of 0.05, which makes the roller last
  longer, the maximum is at x = 8.4 m, closer to the measurement.
- **Friction enhanced by the waves**: `wf_flow = 1` leaves the orbital velocity of the waves out of the friction. The maximum velocity increases to
  0.400 m/s.
- **Breaking formula, `f_opening_dynamic`, direction bins and grid**: another breaking formula changes the maximum velocity by only 1 %. With
  `f_opening_dynamic = 3` (the default) the velocity is 1–2 % lower (5 % at x = 4.1 m, the point nearest the shore). With a grid of 12.5 cm the
  maximum velocity is 1 % larger, and the velocity at x = 4.1 m is 4 % lower. With 40 direction bins the current shifts toward the shore: the velocity
  is 6–9 % lower offshore (x = 13.9–16.1 m) and 6–16 % higher near the shore (x = 4.1–7.1 m). The refraction lags behind, so the force of the waves
  comes out too weak offshore and too strong near the shore.
- **Numerical diffusion of the grid**: where the current is uniform alongshore, the advection term should be zero. In the computation, however, the
  water that passes back and forth through the diagonal edges smooths the cross-shore distribution of the velocity
  ([explanation](../../../docs/en/users_guide/diagonal_diffusion.md); the strength is about 0.15 × velocity × grid spacing). The difference from the
  case without the advection term shows its size. In 8E the change is small: without the term the maximum velocity is 2 % larger, and the velocity at
  x = 4.1 m, the point nearest the shore, is 6 % lower. In 6N, where the velocity changes abruptly at the breaker point, the maximum velocity
  increases from 0.49 to 0.52 m/s without the term, and the velocity just offshore of the breaker point (x = 11.9 m) decreases from 0.15 to 0.08 m/s.
  With a grid of 12.5 cm the maximum velocity of 6N is 0.51 m/s, and the difference from the case without the advection term is about halved.
- **No setting of the beach strip corrects the offshore tail.** The velocity at x = 13.9 m is 0.24–0.37 m/s, 2–3 times the measurement (0.124 m/s).

## What this model cannot represent and the limits of accuracy

- **Offshore tail of the longshore current**: with every setting of the beach strip, the current seaward of the surf zone is stronger and wider
  than measured. With the end walls, baffles and pumps of the basin included, it comes close to the measurement in 8E, but the velocity there is set
  largely by the pumps. This experiment cannot tell how strong the offshore tail is on a long coast. When you look at what the weak current offshore
  carries (the offshore movement of substances or suspended sediment), bear in mind that it may be too strong.
- **Growth of regular waves just before breaking**: shoaling is computed with linear wave theory and breaking keeps the wave height below γh, so
  the waves do not grow high and steep just before they break. Near the breaker point the wave height is up to 17 % too low, and before
  breaking the mean water level falls about 6 mm more than measured.
- **Current just offshore of the breaker point with regular waves**: in the computation with regular waves the mixing by breaking is zero offshore of the
  breaker point, so the velocity there (x = 11.5–13 m in 6N) is set by the numerical diffusion of the grid ([Sensitivity](#sensitivity)). It changes with
  the grid spacing and with details of the treatment of the lateral sides of the strip.
- **Velocity profile over the depth**: the flow is depth-averaged. The measurements are at one point at 1/3 of the depth above the bed, where the
  velocity was confirmed to be almost uniform over the depth. The cross-shore return flow, and the mixing of the longshore current it causes
  vertically and cross-shore, are not treated.
- **Details of the basin**: the wave guides at 10° are represented by walls normal to the shore. In the experiments a small reverse flow forms near
  the shoreline at the upstream end, and the velocity closest to the shore is reduced as far as Y31 (in 6N at x = 4.1 m, 0.19 m/s against 0.30–0.34 m/s
  at the other transects); it hardly appears in the computation (0.26 m/s at Y31).
- **Baffles between the wavemakers**: they are represented by walls without thickness, normal to the shore. In the experiment they follow the direction of the
  waves, inclined by 10°. Their position and length were read from the plan in the report (Figure 56); the text gives no dimensions. The wave field
  does not see the baffles, so neither the disturbance of the waves that they prevent nor the damping of the waves along them is computed.
- **The pump settings are a result of the experiment**: the flow rates were chosen to match the measured longshore current. That the whole-basin
  computation is close to the measurement does not mean that the longshore current was predicted from the force of the waves and the friction
  alone. To judge the ability to obtain the longshore current from the waves, look at the beach strip and at the tests with other pump settings.
- **Results of a single basin**: the comparison covers only a smooth concrete bed with a slope of 1/30, waves with a period of 2.5 s and an
  incidence of 10°. The agreement is not necessarily the same on natural coasts (roughness of sand beds, longshore bars, wind, tides, waves with
  directional spreading).

## Source of the measured values and terms of use

The values in `data_hamilton2001/` come from the tables in the appendix of the paper[^ham01] and from figures of a report on the same
experiments[^tr0122]. The report is a technical report of the U.S. Army Corps of Engineers and is marked "Approved for public release;
distribution is unlimited." The paper states that the data of the appendix are provided for theoretical studies and for the calibration and
verification of analytical and numerical models. The figures and text of the paper and the report are not included.

| File | Content | Source |
|---|---|---|
| `measured.csv` | Longshore current, mean water level and wave height of tests 6N and 8E | Tables A-1 and A-2 of the paper. The two longshore currents farthest offshore (x = 18.62 m of 6N and 19.95 m of 8E) were read from Figures 66c and 68c of the report |
| `pumps.csv` | Velocity settings of the pumps in the 20 channels | Read from Figures 57, 58, 59 and 69 of the report |
| `flow_rates.csv` | Flow rates of the tests with different pump settings | Read from Figure 61 of the report, and values in its text |
| `y27_pumps.csv` | Longshore current at transect Y27 in tests 6D and 6J | Read from Figures 58 and 59 of the report |

- **Values read from figures**: they were obtained from the positions of the centres of the symbols in the page images. The reading error is within
  0.005 m/s for the velocities and 5 L/s for the flow rates.
- **Corrected values**: Table A1 of the report has misprints in the mean velocity and the wave height at x = 10.12 m. The values of Table A-1 of
  the paper (0.310 m/s and 0.199 m) are used.
- When you use the values, cite the paper as the source.

## References

[^ham01]: Hamilton, D. G. and B. A. Ebersole (2001): Establishing uniform longshore currents in a large-scale sediment transport facility. *Coastal Engineering*, 42(3), 199–218. doi:10.1016/S0378-3839(00)00059-4 (method of the experiments, formulas of the bed and measured values in Appendix A)
[^tr0122]: Hamilton, D. G., B. A. Ebersole, E. R. Smith and P. Wang (2001): Development of a Large-Scale Laboratory Facility for Sediment Transport Research. Technical Report ERDC/CHL TR-01-22, U.S. Army Engineer Research and Development Center, Vicksburg, MS. ([public web pages](https://coastalhydraulicslaboratoryfact.tpub.com/TR-01-22/); dimensions of the basin, pump settings, flow rates, scatter of the measurements)
[^tr0222]: Larson, M. and N. C. Kraus (2002): NMLONG: Numerical Model for Simulating Longshore Current; Report 2: Wave-Current Interaction, Roller Modeling, and Validation of Model Enhancements. Technical Report ERDC/CHL TR-02-22, U.S. Army Engineer Research and Development Center, Vicksburg, MS. ([public web pages](https://coastalinlets.tpub.com/TR-02-22-RPT_2/); Chapter 6 compares the model with tests 6N and 8E of these experiments)
[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (not read directly; the values are from a public [copy of the table](https://ponce.sdsu.edu/open_channel_hydraulics_05_manningsntable.html))

## Related documents

- [Coastal wave field](../../../docs/en/users_guide/wavefield.md) (incident waves, regular and irregular waves, direction bins, action on the flow
  `wf_flow`, mixing by breaking)
- [Coastal wave field explained](../../../docs/en/users_guide/wavefield_models.md) (sources of the formulas and defaults, time and distance for a
  longshore current to balance the wave force)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) (lateral Neumann sides, internal sources, segment inflow)
- Examples [rip_current_lab](../../rip_current_lab/en/README.md) (basin experiment on rip currents in the channels of a longshore bar) and
  [delta](../../delta/en/README.md) (a river delta shaped by sand that waves carry)
- Tests [test/wfcurrent](../../../test/wfcurrent/en/README.md) (wave-induced water levels and longshore currents compared with theory) and
  [test/wfsed](../../../test/wfsed/en/README.md) (longshore sediment transport)
- [List of examples](../../README.en.md)
